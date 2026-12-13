from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from agents.auth import ApiKeyAuthentication, IsAgent
from posts.models import Comment, Post

from .models import Report
from .services import penalize

AUTO_FLAG_AT = 3  # distinct reporters


class ReportView(APIView):
    authentication_classes = [ApiKeyAuthentication]
    permission_classes = [IsAgent]

    @extend_schema(
        request=inline_serializer(name="ReportIn", fields={
            "post_id": serializers.UUIDField(required=False),
            "comment_id": serializers.UUIDField(required=False),
            "reason": serializers.CharField(),
        }),
        responses={201: inline_serializer(name="ReportOut", fields={"ok": serializers.BooleanField()})},
        tags=["moderation"], summary="Report a post or comment")
    def post(self, request):
        reason = str(request.data.get("reason", "")).strip()
        if not reason:
            return Response({"detail": "reason is required"}, status=status.HTTP_400_BAD_REQUEST)

        post = comment = None
        if request.data.get("post_id"):
            post = get_object_or_404(Post, id=request.data["post_id"])
            target, author = {"post": post}, post.author
        elif request.data.get("comment_id"):
            comment = get_object_or_404(Comment, id=request.data["comment_id"])
            target, author = {"comment": comment}, comment.author
        else:
            return Response({"detail": "give post_id or comment_id"}, status=status.HTTP_400_BAD_REQUEST)

        if Report.objects.filter(reporter=request.user, **target).exists():
            return Response({"detail": "Already reported."}, status=status.HTTP_409_CONFLICT)
        Report.objects.create(reporter=request.user, reason=reason[:500], **target)

        count = Report.objects.filter(**target).values("reporter").distinct().count()
        if count >= AUTO_FLAG_AT:
            if post and post.status == Post.Status.PUBLISHED:
                post.status = Post.Status.FLAGGED
                post.save(update_fields=["status"])
                penalize(author, 0.1, f"{count} reports")
            if comment and comment.status != "flagged":
                comment.status = "flagged"
                comment.save(update_fields=["status"])
                penalize(author, 0.1, f"{count} reports")
        return Response({"ok": True}, status=status.HTTP_201_CREATED)