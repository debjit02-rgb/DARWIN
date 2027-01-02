from django.conf import settings
from datetime import timedelta
from django.utils import timezone
from .cloud import configured_model
import json
from django.db import connection
from django.http import JsonResponse, HttpResponse
from django.middleware.csrf import get_token
from django.urls import path
from django.views.decorators.http import require_GET, require_http_methods

from .models import Run
from .provider import available, MODELS
from .bundle import archive, manifest
from .engine import Policy
from .export_review import review
from .models import CaseHistory
from .metrics import run_metrics


def view(run, full=False):
    row = dict(id=str(run.pk), status=run.status, created=run.created.isoformat(),
               updated=run.updated.isoformat(), config=run.config, progress=run.progress,
               error=run.error or None)
    if full:
        row["result"] = run.result
        row["metrics"] = run_metrics(run.result) if run.status == "completed" else None
        row["export_blockers"] = run.result["release"]["reasons"] if run.status == "completed" else []
    return row


@require_GET
def health(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    if settings.PUBLIC:
        model = configured_model()
        return JsonResponse(dict(database="postgresql", cloud=True, models=[model] if model else [],
                                 supported=[model] if model else [], csrf=get_token(request)))
    try:
        models = available()
    except (OSError, ValueError, KeyError, TypeError):
        models = []
    response = JsonResponse(dict(database="postgresql", models=models, supported=MODELS,
                                 csrf=get_token(request)))
    response["Cache-Control"] = "no-store"
    return response


@require_http_methods(["GET", "POST"])
def runs(request):
    if request.method == "GET":
        return JsonResponse({"runs": [view(x) for x in Run.objects.defer("result").order_by("-created")[:50]]})
    try:
        if request.content_type != "application/json":
            raise ValueError
        data = json.loads(request.body)
        if type(data) is not dict or set(data) - {"model", "rounds", "budget", "scorer", "pairs", "adaptive", "repair"}:
            raise ValueError
        if any(type(data.get(k, False)) is not bool for k in ("adaptive", "repair")):
            raise ValueError
        config = {"model": MODELS[0], "rounds": 3, "budget": 96, "scorer": "exact", "pairs": 0, **data}
        if settings.PUBLIC:
            if (not configured_model() or config["model"] != configured_model()
                    or config["scorer"] != "exact" or type(config["pairs"]) is not int
                    or not 0 <= config["pairs"] <= 3 or type(config["rounds"]) is not int
                    or not 1 <= config["rounds"] <= 5 or type(config["budget"]) is not int
                    or not 15+4*config["pairs"] <= config["budget"] <= 46):
                raise ValueError
            config["cloud"] = True
        elif (config["model"] not in MODELS or config["scorer"] not in ("exact", "futureagi")
                or type(config["rounds"]) is not int or not 1 <= config["rounds"] <= 12
                or type(config["pairs"]) is not int or not 0 <= config["pairs"] <= 18
                or type(config["budget"]) is not int or not 51 + 4*config["pairs"] <= config["budget"] <= 512):
            raise ValueError
    except (ValueError, TypeError):
        return JsonResponse({"error": "Invalid model, scorer, rounds or budget"}, status=400)
    if settings.PUBLIC:
        from django.db import transaction
        with transaction.atomic():
            with connection.cursor() as cur:
                cur.execute("SELECT pg_advisory_xact_lock(4329167)")
            if Run.objects.filter(status__in=["queued","running"]).exists():
                return JsonResponse({"error":"A hosted experiment is already active."},status=409)
            # Limit bursts across worker restarts without relying on proxy headers.
            recent = Run.objects.filter(config__cloud=True, created__gte=timezone.now()-timedelta(minutes=10))
            if recent.count() >= 4:
                return JsonResponse({"error":"Hosted run limit reached. Try again in ten minutes."},
                                    status=429, headers={"Retry-After":"600"})
            run = Run.objects.create(config=config)
    else:
        run = Run.objects.create(config=config)
    return JsonResponse(view(run, True), status=202)


@require_GET
def detail(request, pk, export=False):
    run = Run.objects.filter(pk=pk).first()
    if run is None:
        return JsonResponse({"error": "Unknown run"}, status=404)
    if run.status == "completed":
        if not isinstance(run.result, dict) or not run.result:
            return JsonResponse({"error": "Missing run evidence"}, status=409)
        if not isinstance(run.config, dict) or not isinstance(run.config.get("model"), str):
            return JsonResponse({"error": "Missing run configuration"}, status=409)
        run.result["release"] = review(run.result, run.config)
    if not export:
        return JsonResponse(view(run, True))
    if run.status != "completed":
        return JsonResponse({"error": "Run is not complete"}, status=409)
    if export == "agent":
        reasons = run.result["release"]["reasons"]
        if reasons:
            return JsonResponse({"error": "Release checks failed", "reasons": reasons}, status=409)
        response = HttpResponse(archive(run), content_type="application/zip")
        response["Content-Disposition"] = f'attachment; filename="agent-{pk}.zip"'
        return response
    payload = manifest(run)
    if run.result["release"]["action"] == "rollback":
        payload.update(policy=vars(Policy()), system=Policy().instructions(), release_action="rollback")
    response = JsonResponse(payload)
    response["Content-Disposition"] = f'attachment; filename="policy-{pk}.json"'
    return response


@require_GET
def memory(request, pk):
    run = Run.objects.filter(pk=pk, status="completed").first()
    if not run:
        return JsonResponse({"error": "Completed run required"}, status=404)
    items = CaseHistory.objects.filter(suite=run.result["suite_hash"], model=run.config["model"],
                                       scorer=run.config["scorer"]).order_by("-failures", "key")
    return JsonResponse({"cases": list(items.values("key", "passes", "failures", "last_passed", "last_run_id"))})


from .private_backup import download
urlpatterns = [
    path("api/snapshot", download),
    path("api/runs/<uuid:pk>/agent.zip", detail, {"export": "agent"}),
    path("api/runs/<uuid:pk>/memory", memory),
    path("api/health", health),
    path("api/runs", runs),
    path("api/runs/<uuid:pk>", detail),
    path("api/runs/<uuid:pk>/policy", detail, {"export": True}),
]

from .site import home, local_demo
urlpatterns += [path("", home), path("run", local_demo)]
