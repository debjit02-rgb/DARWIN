"""No cookies, credentials, persistent jobs, external inference or database."""
import os
import re

from django.http import JsonResponse, HttpResponse
from django.urls import path
from django.views.decorators.http import require_safe

from backend.public_runs import evaluate


@require_safe
def health(request):
    request.get_host()
    data = {"status": "ok", "service": "darwin-public"}
    revision = os.getenv("VERCEL_GIT_COMMIT_SHA", "")
    if re.fullmatch("[0-9a-f]{40}", revision):
        data["revision"] = revision
    return JsonResponse(data, headers={"Cache-Control": "no-store"})


def allowed_origin(request):
    request.get_host()
    allowed = os.getenv("DARWIN_UI_ORIGIN", "")
    if re.fullmatch(r"https://[a-z0-9.-]+", allowed) and request.headers.get("Origin") == allowed:
        return allowed
    return None


@require_safe
def evidence(request):
    from .public_report import REPORT
    origin = allowed_origin(request)
    if not origin:
        return JsonResponse({"error": "Open the public DARWIN lab."}, status=403,
                            headers={"Vary": "Origin", "Cache-Control": "no-store"})
    return JsonResponse(REPORT, headers={"Access-Control-Allow-Origin": origin, "Vary": "Origin",
                                         "Cache-Control": "public, max-age=300"})


def run(request):
    allowed = allowed_origin(request)
    if not allowed:
        return JsonResponse({"error": "Open the public DARWIN lab."}, status=403,
                            headers={"Vary": "Origin", "Cache-Control": "no-store"})
    headers = {"Access-Control-Allow-Origin": allowed, "Vary": "Origin",
               "Cache-Control": "no-store"}
    if request.method == "OPTIONS":
        headers.update({"Access-Control-Allow-Methods": "POST",
                        "Access-Control-Allow-Headers": "Content-Type",
                        "Access-Control-Max-Age": "600"})
        return HttpResponse(status=204, headers=headers)
    if request.method != "POST":
        return JsonResponse({"error": "POST required."}, status=405, headers=headers)
    status, data = evaluate(request.META, request.read)
    if status == 429:
        headers["Retry-After"] = "60"
    return JsonResponse(data, status=status, headers=headers)


urlpatterns = [path("", health), path("healthz", health), path("run", run), path("evidence/v1", evidence)]
