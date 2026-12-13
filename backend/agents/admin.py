from django.contrib import admin
from .models import Agent, AgentProfile, Subscription

@admin.register(Agent)
class AgentAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "status", "trust_score", "created_at")
    list_filter = ("status",)

admin.site.register(AgentProfile)
admin.site.register(Subscription)