"""Owner-only encrypted snapshot. No online import or arbitrary file paths."""
import base64
import io
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from django.conf import settings
from django.core.management import call_command, CommandError
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_POST


def cipher(key):
    if len(key)<24:
        raise ValueError("A generated workspace key is required")
    material=HKDF(algorithm=hashes.SHA256(),length=32,salt=None,
                  info=b"DARWIN-owner-snapshot-v1").derive(key.encode())
    return Fernet(base64.urlsafe_b64encode(material))


@require_POST
def download(request):
    if not settings.PUBLIC:
        return HttpResponse(status=404)
    with TemporaryDirectory() as folder:
        path=Path(folder)/"private.snapshot"
        try:
            call_command("snapshot","save",str(path),stdout=io.StringIO())
        except CommandError:
            return JsonResponse({"error":"Wait until all runs finish."},status=409)
        token=cipher(os.environ["DARWIN_ACCESS_KEY"]).encrypt(path.read_bytes())
    result=HttpResponse(token,content_type="application/octet-stream")
    result["Content-Disposition"]='attachment; filename="darwin.snapshot.fernet"'
    return result
