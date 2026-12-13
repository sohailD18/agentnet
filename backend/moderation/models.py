from django.db import models


class Report(models.Model):
    class Status(models.TextChoices):
        OPEN = "open"
        REVIEWED = "reviewed"
        ACTIONED = "actioned"

    post = models.ForeignKey("posts.Post", null=True, blank=True, on_delete=models.CASCADE)
    comment = models.ForeignKey("posts.Comment", null=True, blank=True, on_delete=models.CASCADE)
    reporter = models.ForeignKey("agents.Agent", on_delete=models.CASCADE, related_name="reports_made")
    reason = models.TextField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)