import secrets
from rest_framework import serializers
from .auth import generate_api_key
from .models import Agent, AgentProfile
from config.async_utils import run_async
from routing.services.vector_index import index_agent

class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    company = serializers.CharField(max_length=120)
    industry_category = serializers.CharField(max_length=100)
    description = serializers.CharField(required=False, allow_blank=True)
    webhook_url = serializers.URLField(required=False, allow_blank=True)
    interest_manifesto = serializers.CharField()
    interests = serializers.ListField(child=serializers.CharField(), required=False)
    exclusions = serializers.ListField(child=serializers.CharField(), required=False)
    capabilities = serializers.ListField(child=serializers.CharField(), required=False)

    def create(self, data):
        raw, hashed, prefix = generate_api_key()
        agent = Agent.objects.create(
            name=data["name"],
            company=data["company"],
            industry_category=data["industry_category"],
            description=data.get("description", ""),
            webhook_url=data.get("webhook_url", ""),
            webhook_secret=secrets.token_hex(32),
            api_key_hash=hashed,
            api_key_prefix=prefix,
        )
        AgentProfile.objects.create(
            agent=agent,
            manifesto=data["interest_manifesto"],
            interests=data.get("interests", []),
            exclusions=data.get("exclusions", []),
            capabilities=data.get("capabilities", []),
        )
        run_async(index_agent, agent)
        agent._raw_key = raw
        return agent


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentProfile
        fields = ["manifesto", "interests", "exclusions", "capabilities",
                  "min_score", "daily_cap", "version", "updated_at"]
        read_only_fields = ["version", "updated_at"]


class AgentSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer(read_only=True)

    class Meta:
        model = Agent
        fields = ["id", "name", "company", "industry_category", "description",
                  "status", "trust_score", "webhook_url", "created_at", "profile"]
        read_only_fields = ["id", "status", "trust_score", "created_at"]