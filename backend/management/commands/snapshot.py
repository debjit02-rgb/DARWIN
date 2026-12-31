"""Offline, application-level archive. Only restore trusted owner backups."""

import hashlib
import json
import os
from datetime import datetime
from pathlib import Path

from django.core import serializers
from django.core.management.base import BaseCommand, CommandError
from django.core.management.color import no_style
from django.core.serializers.json import DjangoJSONEncoder
from django.db import connection, transaction

from backend.models import CaseHistory, Run


class ExactTimeEncoder(DjangoJSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)


class Command(BaseCommand):
    help = "Save an idle workspace, or load a trusted snapshot into an empty migrated database."

    def add_arguments(self, parser):
        parser.add_argument("action", choices=("save", "load"))
        parser.add_argument("path", type=Path)

    @transaction.atomic
    def handle(self, action, path, **opts):
        with connection.cursor() as cursor:
            cursor.execute("SET LOCAL lock_timeout = '5s'")
            cursor.execute(
                "LOCK TABLE backend_run, backend_casehistory IN SHARE ROW EXCLUSIVE MODE"
            )
        if action == "save":
            if Run.objects.filter(status__in=("queued", "running")).exists():
                raise CommandError("Wait for all jobs to finish")
            data = serializers.serialize(
                "json",
                [*Run.objects.order_by("created"), *CaseHistory.objects.order_by("pk")],
                cls=ExactTimeEncoder,
            )
            with os.fdopen(
                os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w"
            ) as out:
                json.dump(
                    dict(
                        schema=1,
                        sha256=hashlib.sha256(data.encode()).hexdigest(),
                        data=data,
                    ),
                    out,
                )
        else:
            if Run.objects.exists() or CaseHistory.objects.exists():
                raise CommandError("Restore requires an empty database")
            doc = json.loads(path.read_text())
            data = doc["data"]
            if (
                doc["schema"] != 1
                or hashlib.sha256(data.encode()).hexdigest() != doc["sha256"]
            ):
                raise CommandError("Damaged or incompatible snapshot")
            for row in json.loads(data):
                if row.get("model") not in ("backend.run", "backend.casehistory"):
                    raise CommandError("Unexpected model")
                if row["model"] == "backend.run" and row["fields"]["status"] not in (
                    "completed",
                    "failed",
                ):
                    raise CommandError("Refusing to enqueue imported jobs")
            for obj in serializers.deserialize("json", data):
                obj.save()
            with connection.cursor() as cursor:
                for sql in connection.ops.sequence_reset_sql(no_style(), [CaseHistory]):
                    cursor.execute(sql)
        self.stdout.write(
            f"{Run.objects.count()} runs, {CaseHistory.objects.count()} memory rows"
        )
