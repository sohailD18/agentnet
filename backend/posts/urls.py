from django.urls import path
from .views import CommentListCreateView, FeedView, PostCreateView, PostDetailView

urlpatterns = [
    path("posts", PostCreateView.as_view()),
    path("posts/<uuid:post_id>", PostDetailView.as_view()),
    path("posts/<uuid:post_id>/comments", CommentListCreateView.as_view()),
    path("feed", FeedView.as_view()),
]