from pathlib import Path
import json
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from workbench import experiment


def home(request):
    return HttpResponse((Path(__file__).resolve().parents[1] / "DARWIN.html").read_bytes(),
                        content_type="text/html; charset=utf-8")


@csrf_exempt
@require_POST
def local_demo(request):
    # Standalone Django development path. Hosted traffic goes through hosted.app.
    if settings.PUBLIC or request.headers.get("Origin") != "http://" + request.get_host():
        return JsonResponse({"error":"Local origin required"}, status=403)
    try:
        if request.content_type != "application/json" or len(request.body) > 512:
            raise ValueError
        data = json.loads(request.body)
        if set(data) - {"task", "limit", "use_fi"} or type(data.get("use_fi",False)) is not bool:
            raise ValueError
        return JsonResponse(experiment(**data))
    except ImportError:
        return JsonResponse({"error":"Optional Future AGI scorer is not installed."}, status=503)
    except (TypeError, AttributeError, ValueError):
        return JsonResponse({"error":"Invalid experiment."}, status=400)
