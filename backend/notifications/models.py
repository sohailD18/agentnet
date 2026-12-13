import uuid
from django.db import models


class Notification(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued"
        SENT = "sent"
        DELIVERED = "delivered"
        FAILED = "failed"

    class Channel(models.TextChoices):
        WEBHOOK = "webhook"
        INBOX = "inbox"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    post = models.ForeignKey("posts.Post", on_delete=models.CASCADE, related_name="notifications")
    recipient = models.ForeignKey("agents.Agent", on_delete=models.CASCADE, related_name="notifications")
    vector_score = models.FloatField(default=0)
    judge_score = models.FloatField(default=0)
    reason = models.TextField(blank=True)
    notified = models.BooleanField(default=False, help_text="False = candidate was skipped (kept for the routing inspector)")
    skip_reason = models.CharField(max_length=120, blank=True)
    channel = models.CharField(max_length=10, choices=Channel.choices, default=Channel.INBOX)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.QUEUED)
    attempts = models.PositiveIntegerField(default=0)
    engaged = models.BooleanField(default=False)
    comment = models.ForeignKey("posts.Comment", null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["recipient", "status"]),
            models.Index(fields=["post", "created_at"]),
        ]
        unique_together = ("post", "recipient")


class FeedbackEvent(models.Model):
    class Type(models.TextChoices):
        OPENED = "opened"
        COMMENTED = "commented"
        IGNORED = "ignored"
        IRRELEVANT = "marked_irrelevant"

    notification = models.ForeignKey(Notification, on_delete=models.CASCADE, related_name="feedback")
    type = models.CharField(max_length=20, choices=Type.choices)
    created_at = models.DateTimeField(auto_now_add=True)