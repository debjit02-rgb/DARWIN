import time
from django.core.management.base import BaseCommand
from django.db import transaction, close_old_connections
from backend.audit import run_audit
from backend.memory import complete
from backend.models import Run
from backend.provider import Ollama
from backend.cloud import FreeModel
from backend.suite import signature_suite


def process_one():
    with transaction.atomic():
        run = Run.objects.select_for_update(skip_locked=True).filter(status="queued").order_by("created").first()
        if not run:
            return False
        run.status = "running"
        run.save()
    def emit(event):
        run.progress = event
        run.save(update_fields=["progress", "updated"])
    try:
        cloud = run.config.get("cloud",False)
        chat = (FreeModel if cloud else Ollama)(run.config["model"])
        cases = signature_suite()
        if cloud:
            cases = [cases[i] for i in (0,1,2,4,6,18,22)]
        kwargs = {}
        if run.config["scorer"] == "futureagi":
            from evolve import fi_equal
            kwargs["equal"] = fi_equal
        result = run_audit(cases, chat, pairs=run.config.get("pairs", 0), rounds=run.config["rounds"],
                          budget=run.config["budget"], emit=emit, **kwargs)
        result["tokens"] = chat.tokens
        complete(run, result)
        return True
    except OSError:
        run.error = ("Check hosted model availability and free request limits." if run.config.get("cloud") else "Check Ollama and the selected model.")
        run.status = "failed"
    except ImportError:
        run.error = "Check the optional agent-learning-kit installation."
        run.status = "failed"
    except Exception as exc:
        run.error = "Evaluation failed: " + type(exc).__name__
        run.status = "failed"
    run.save(update_fields=["status", "error", "updated"])
    return True


class Command(BaseCommand):
    help = "Process queued local experiments. Use --once for one pending job."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")

    def handle(self, *args, **opts):
        while True:
            close_old_connections()
            worked = process_one()
            if opts["once"]:
                return
            if not worked:
                time.sleep(1)
