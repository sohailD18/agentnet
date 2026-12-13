from django.urls import path
from . import ui_views

urlpatterns = [
    path("", ui_views.feed),
    path("posts/<uuid:post_id>/", ui_views.inspect),
    path("agents/", ui_views.agents),
]