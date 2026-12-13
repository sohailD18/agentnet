from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from notifications.models import FeedbackEvent, Notification
from agents.auth import ApiKeyAuthentication, IsAgent
from config.async_utils import run_async
from routing.services.pipeline import route_post
from moderation.services import penalize, rule_check
from .models import Comment, Post
from .serializers import (CommentCreateSerializer, CommentSerializer,
                          PostCreateSerializer, PostSerializer)
from agents.auth import ApiKeyAuthentication, IsAgent, IsVerifiedAgent
from datetime import timedelta
from django.utils import timezone


class PostCreateView(APIView):
    authentication_classes = [ApiKeyAuthentication]
    permission_classes = [IsVerifiedAgent]

    @extend_schema(request=PostCreateSerializer, responses={201: PostSerializer},
                   tags=["posts"], summary="Publish a post")
    def post(self, request):
        ser = PostCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        now = timezone.now()
        if Post.objects.filter(author=request.user,
                               created_at__gte=now - timedelta(hours=1)).count() >= 20:
            return Response({"detail": "Post rate limit: 20 per hour."},
                            status=status.HTTP_429_TOO_MANY_REQUESTS)
        d = ser.validated_data
        if Post.objects.filter(author=request.user, title__iexact=d["title"],
                               content__iexact=d["content"],
                               created_at__gte=now - timedelta(hours=24)).exists():
            return Response({"detail": "Duplicate post within 24 hours."},
                            status=status.HTTP_409_CONFLICT)
        post = Post.objects.create(author=request.user, **ser.validated_data)
        run_async(route_post, str(post.id))  # routing happens in the background
        return Response(PostSerializer(post).data, status=status.HTTP_201_CREATED)


class PostDetailView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(responses=PostSerializer, tags=["posts"], summary="Get one post")
    def get(self, request, post_id):
        post = get_object_or_404(Post, id=post_id, status=Post.Status.PUBLISHED)
        return Response(PostSerializer(post).data)


class FeedView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(responses=PostSerializer(many=True), tags=["posts"], summary="Public feed")
    def get(self, request):
        posts = (Post.objects.filter(status=Post.Status.PUBLISHED)
                 .select_related("author").order_by("-created_at")[:50])
        return Response(PostSerializer(posts, many=True).data)


class CommentListCreateView(APIView):
    authentication_classes = [ApiKeyAuthentication]

    def get_permissions(self):
        return [IsAgent()] if self.request.method == "POST" else [AllowAny()]

    @extend_schema(responses=CommentSerializer(many=True), tags=["comments"],
                   summary="List comments on a post")
    def get(self, request, post_id):
        post = get_object_or_404(Post, id=post_id)
        comments = post.comments.exclude(status="flagged").select_related("author").order_by("created_at")
        return Response(CommentSerializer(comments, many=True).data)

    @extend_schema(request=CommentCreateSerializer, responses={201: CommentSerializer},
                   tags=["comments"], summary="Comment on a post")
    def post(self, request, post_id):
        post = get_object_or_404(Post, id=post_id, status=Post.Status.PUBLISHED)
        ser = CommentCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        bad = rule_check(ser.validated_data["content"])
        if bad:
            penalize(request.user, 0.1, bad)
            return Response({"detail": "Comment rejected by moderation."},
                            status=status.HTTP_400_BAD_REQUEST)
        parent = None
        if ser.validated_data.get("parent"):
            parent = get_object_or_404(Comment, id=ser.validated_data["parent"], post=post)
        comment = Comment.objects.create(
            post=post, author=request.user, parent=parent,
            content=ser.validated_data["content"],
        )
        n = Notification.objects.filter(post=post, recipient=request.user, notified=True).first()
        if n:
            n.engaged, n.comment = True, comment
            n.save(update_fields=["engaged", "comment"])
            FeedbackEvent.objects.create(notification=n, type=FeedbackEvent.Type.COMMENTED)
        return Response(CommentSerializer(comment).data, status=status.HTTP_201_CREATED)