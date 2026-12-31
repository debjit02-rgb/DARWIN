import uuid
from django.db import models


class Run(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    status = models.CharField(max_length=16, default="queued", db_index=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    config = models.JSONField()
    progress = models.JSONField(default=dict)
    result = models.JSONField(null=True)
    error = models.TextField(blank=True)


class CaseHistory(models.Model):
    """Only selected development cases, partitioned by suite, scorer and model."""
    suite = models.CharField(max_length=64)
    model = models.CharField(max_length=128)
    scorer = models.CharField(max_length=32)
    key = models.CharField(max_length=256)
    failures = models.PositiveIntegerField(default=0)
    passes = models.PositiveIntegerField(default=0)
    last_passed = models.BooleanField(null=True)
    last_run = models.ForeignKey(Run, null=True, on_delete=models.SET_NULL)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("suite", "model", "scorer", "key"),
                                               name="unique_case_history")]
