from django.urls import path
from .views import FeedbackView, InboxView

urlpatterns = [
    path("agents/me/notifications", InboxView.as_view()),
    path("notifications/<uuid:notification_id>/feedback", FeedbackView.as_view()),
]