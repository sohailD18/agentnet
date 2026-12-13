from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/agents/", include("agents.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema")),
    path("api/v1/", include("posts.urls")),
    path("api/v1/", include("notifications.urls")),
    path("api/v1/", include("moderation.urls")),
    path("ui/", include("routing.ui_urls")),
    path("", RedirectView.as_view(url="/ui/")),
]