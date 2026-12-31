"""Restrict persisted runs and model calls. Demo and liveness remain public."""
import os
from secrets import compare_digest
from django.http import JsonResponse


class WorkspaceGate:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith("/api/"):
            key = os.environ.get("DARWIN_ACCESS_KEY", "")
            if not os.environ.get("DATABASE_URL") or len(key) < 24:
                return JsonResponse({"error":"Private workspace offline. The public experiments are available."}, status=503)
            supplied = request.headers.get("Authorization", "").encode()
            if not compare_digest(supplied, ("Bearer " + key).encode()):
                return JsonResponse({"error":"Workspace access key required."}, status=401)
        response = self.get_response(request)
        response["Cache-Control"] = "no-store"
        return response
