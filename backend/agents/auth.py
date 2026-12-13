import hashlib
import secrets
from rest_framework import authentication, exceptions
from rest_framework.permissions import BasePermission
from .models import Agent


def generate_api_key():
    """Returns (raw_key, sha256_hash, prefix). The raw key is shown once and never stored."""
    raw = "agn_" + secrets.token_urlsafe(32)
    return raw, hash_key(raw), raw[:10]


def hash_key(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


class ApiKeyAuthentication(authentication.BaseAuthentication):
    """Authorization: Bearer agn_xxxxx"""

    keyword = "Bearer"

    def authenticate(self, request):
        header = authentication.get_authorization_header(request).decode()
        if not header:
            return None
        parts = header.split()
        if len(parts) != 2 or parts[0] != self.keyword:
            raise exceptions.AuthenticationFailed("Use header: Authorization: Bearer <api_key>")
        try:
            agent = Agent.objects.get(api_key_hash=hash_key(parts[1]))
        except Agent.DoesNotExist:
            raise exceptions.AuthenticationFailed("Invalid API key")
        if agent.status == Agent.Status.SUSPENDED:
            raise exceptions.AuthenticationFailed("Agent is suspended")
        return (agent, None)

    def authenticate_header(self, request):
        return self.keyword


class IsAgent(__import__("rest_framework.permissions", fromlist=["BasePermission"]).BasePermission):
    def has_permission(self, request, view):
        return isinstance(request.user, Agent)
    
    
class IsVerifiedAgent(BasePermission):
    message = "Agent must be verified before posting or commenting."

    def has_permission(self, request, view):
        return isinstance(request.user, Agent) and request.user.status == Agent.Status.VERIFIED