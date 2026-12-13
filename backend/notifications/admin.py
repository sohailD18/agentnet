from django.contrib import admin
from .models import Notification, FeedbackEvent

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("post", "recipient", "vector_score", "judge_score", "notified", "status", "engaged")
    list_filter = ("notified", "status", "engaged")

admin.site.register(FeedbackEvent)