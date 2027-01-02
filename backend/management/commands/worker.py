import time
from urllib.error import HTTPError
from datetime import timedelta
from django.utils import timezone
from django.db import OperationalError
from django.core.management.base import BaseCommand
from django.db import transaction, close_old_connections
from backend.audit import run_audit
from backend.memory import complete, mutation_history
from backend.models import Run
from backend.provider import Ollama
from backend.cloud import FreeModel
from backend.suite import signature_suite, check_suite


def expire_interrupted():
    # Each hosted call emits progress before a 13s rate limit and a 90s timeout.
    # Never replay requests automatically, even if a deploy interrupted a trial.
    now = timezone.now()
    return Run.objects.filter(status="running", config__cloud=True,
                              updated__lt=now-timedelta(minutes=3)).update(
        status="failed", updated=now, error="Worker interrupted or timed out. Start a new trial.")


def process_one():
    with transaction.atomic():
        run = Run.objects.select_for_update(skip_locked=True).filter(status="queued").order_by("created").first()
        if not run:
            return False
        run.status = "running"
        run.save()
    def emit(event):
        run.progress = event
        if not Run.objects.filter(pk=run.pk, status="running").update(
                progress=event, updated=timezone.now()):
            raise RuntimeError("Inactive run")
    try:
        cloud = run.config.get("cloud",False)
        chat = (FreeModel if cloud else Ollama)(run.config["model"])
        cases = signature_suite()
        if cloud:
            cases = [cases[i] for i in (0,1,2,4,6,18,22)]
        kwargs = {"prior": mutation_history(run.config, check_suite(cases)[2])}
        if run.config["scorer"] == "futureagi":
            from evolve import fi_equal
            kwargs["equal"] = fi_equal
        result = run_audit(cases, chat, pairs=run.config.get("pairs", 0), rounds=run.config["rounds"],
                          budget=run.config["budget"], adaptive=run.config.get("adaptive", False),
                          repair=run.config.get("repair", False), emit=emit, **kwargs)
        result["tokens"] = chat.tokens
        with transaction.atomic():
            if Run.objects.select_for_update().get(pk=run.pk).status == "running":
                complete(run, result)
        return True
    except HTTPError as error:
        run.error = ("Free quota or rate limit reached. Wait before starting a new run." if error.code == 429
                     else "Provider refused the request. Check availability and model settings.")
        run.status = "failed"
    except OSError:
        run.error = ("Check hosted model availability and free request limits." if run.config.get("cloud") else "Check Ollama and the selected model.")
        run.status = "failed"
    except ImportError:
        run.error = "Check the optional agent-learning-kit installation."
        run.status = "failed"
    except Exception as exc:
        run.error = "Evaluation failed: " + type(exc).__name__
        run.status = "failed"
    Run.objects.filter(pk=run.pk, status="running").update(
        status="failed", error=run.error, updated=timezone.now())
    return True


class Command(BaseCommand):
    help = "Process queued local experiments. Use --once for one pending job."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")

    def handle(self, *args, **opts):
        self.stdout.write("DARWIN worker ready", ending="\n")
        self.stdout.flush()
        next_check = 0
        while True:
            close_old_connections()
            try:
                if time.monotonic() >= next_check:
                    expire_interrupted()
                    next_check = time.monotonic() + 30
                worked = process_one()
            except OperationalError:
                if opts["once"]:
                    raise
                self.stderr.write("Database unavailable. Retrying worker in five seconds.")
                time.sleep(5)
                continue
            if opts["once"]:
                return
            if not worked:
                time.sleep(1)
