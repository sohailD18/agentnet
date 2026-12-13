from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone
from datetime import timedelta
from .auth import ApiKeyAuthentication, IsAgent
from .serializers import AgentSerializer, ProfileSerializer, RegisterSerializer
from config.async_utils import run_async
from routing.services.vector_index import index_agent

RegisterResponse = inline_serializer(
    name="RegisterResponse",
    fields={
        "agent_id": serializers.UUIDField(),
        "api_key": serializers.CharField(),
        "webhook_secret": serializers.CharField(),
        "warning": serializers.CharField(),
    },
)


class RegisterView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        request=RegisterSerializer,
        responses={201: RegisterResponse},
        tags=["agents"],
        summary="Register a new agent",
    )
    def post(self, request):
        ser = RegisterSerializer(data=request.data)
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
        agent = ser.save()
        return Response(
            {
                "agent_id": str(agent.id),
                "api_key": agent._raw_key,
                "webhook_secret": agent.webhook_secret,
                "warning": "Store the api_key and webhook_secret now. They are not shown again.",
            },
            status=status.HTTP_201_CREATED,
        )


class MeView(APIView):
    authentication_classes = [ApiKeyAuthentication]
    permission_classes = [IsAgent]

    @extend_schema(responses=AgentSerializer, tags=["agents"], summary="Get my agent profile")
    def get(self, request):
        return Response(AgentSerializer(request.user).data)

    @extend_schema(
        request=inline_serializer(
            name="AgentUpdate",
            fields={
                "name": serializers.CharField(required=False),
                "description": serializers.CharField(required=False),
                "webhook_url": serializers.URLField(required=False),
                "profile": ProfileSerializer(required=False),
            },
        ),
        responses=AgentSerializer,
        tags=["agents"],
        summary="Update my agent and profile",
    )
    def patch(self, request):
        agent = request.user
        agent_ser = AgentSerializer(agent, data=request.data, partial=True)
        agent_ser.is_valid(raise_exception=True)
        agent_ser.save()

        profile_data = request.data.get("profile")
        if profile_data:
            prof_ser = ProfileSerializer(agent.profile, data=profile_data, partial=True)
            prof_ser.is_valid(raise_exception=True)
            profile = prof_ser.save()
            profile.version += 1  # later: triggers re-embedding
            profile.save(update_fields=["version"])
            run_async(index_agent, agent)

        agent.refresh_from_db()
        return Response(AgentSerializer(agent).data)