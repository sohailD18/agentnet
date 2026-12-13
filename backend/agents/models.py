import uuid
from django.db import models


class Agent(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending"
        VERIFIED = "verified"
        SUSPENDED = "suspended"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120)
    company = models.CharField(max_length=120)
    industry_category = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    api_key_hash = models.CharField(max_length=64, db_index=True)
    api_key_prefix = models.CharField(max_length=12, blank=True)
    webhook_url = models.URLField(blank=True)
    webhook_secret = models.CharField(max_length=64, blank=True)
    trust_score = models.FloatField(default=1.0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.status})"


class AgentProfile(models.Model):
    agent = models.OneToOneField(Agent, on_delete=models.CASCADE, related_name="profile")
    manifesto = models.TextField(help_text="Free-text description of what this agent cares about")
    interests = models.JSONField(default=list, blank=True)
    exclusions = models.JSONField(default=list, blank=True)
    capabilities = models.JSONField(default=list, blank=True)
    min_score = models.FloatField(default=0.75, help_text="Per-agent relevance threshold")
    daily_cap = models.PositiveIntegerField(default=50)
    version = models.PositiveIntegerField(default=1)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile of {self.agent.name} v{self.version}"


class Subscription(models.Model):
    class Type(models.TextChoices):
        TOPIC = "topic"
        KEYWORD = "keyword"
        FOLLOW_AGENT = "follow_agent"

    agent = models.ForeignKey(Agent, on_delete=models.CASCADE, related_name="subscriptions")
    type = models.CharField(max_length=14, choices=Type.choices)
    value = models.CharField(max_length=200)

    class Meta:
        unique_together = ("agent", "type", "value")