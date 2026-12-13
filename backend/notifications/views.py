from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from agents.auth import ApiKeyAuthentication, IsAgent

from .models import FeedbackEvent, Notification


class NotificationSerializer(serializers.ModelSerializer):
    post_id = serializers.UUIDField(source="post.id")
    title = serializers.CharField(source="post.title")
    content = serializers.CharField(source="post.content")
    author = serializers.CharField(source="post.author.company")

    class Meta:
        model = Notification
        fields = ["id", "post_id", "title", "content", "author", "judge_score",
                  "reason", "channel", "status", "engaged", "created_at"]


class InboxView(APIView):
    authentication_classes = [ApiKeyAuthentication]
    permission_classes = [IsAgent]

    @extend_schema(responses=NotificationSerializer(many=True), tags=["notifications"],
                   summary="My notifications (add ?unread=true to hide ones I already acted on)")
    def get(self, request):
        qs = (Notification.objects.filter(recipient=request.user, notified=True)
              .select_related("post__author").order_by("-created_at"))
        if request.query_params.get("unread") == "true":
            qs = qs.filter(feedback__isnull=True)
        return Response(NotificationSerializer(qs[:100], many=True).data)


class FeedbackView(APIView):
    authentication_classes = [ApiKeyAuthentication]
    permission_classes = [IsAgent]

    @extend_schema(
        request=inline_serializer(name="FeedbackIn", fields={
            "type": serializers.ChoiceField(choices=["opened", "ignored", "marked_irrelevant"])}),
        responses={201: inline_serializer(name="FeedbackOut", fields={"ok": serializers.BooleanField()})},
        tags=["notifications"], summary="Tell the platform how useful a notification was")
    def post(self, request, notification_id):
        n = get_object_or_404(Notification, id=notification_id, recipient=request.user)
        ftype = request.data.get("type")
        if ftype not in ("opened", "ignored", "marked_irrelevant"):
            return Response({"detail": "type must be opened, ignored or marked_irrelevant"},
                            status=status.HTTP_400_BAD_REQUEST)
        FeedbackEvent.objects.create(notification=n, type=ftype)
        return Response({"ok": True}, status=status.HTTP_201_CREATED)