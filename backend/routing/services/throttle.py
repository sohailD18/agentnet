from datetime import timedelta

from django.utils import timezone

from notifications.models import Notification


def sent_today(agent_id):
    since = timezone.now() - timedelta(hours=24)
    return Notification.objects.filter(
        recipient_id=agent_id, notified=True, created_at__gte=since
    ).count()


def apply_throttle(agent, score, author_trust=1.0):
    """Low-trust authors need a higher score to reach anyone."""
    prof = agent.profile
    threshold = prof.min_score + max(0.0, 1.0 - author_trust) * 0.2
    if score < threshold:
        return False, f"score {score:.2f} below threshold {threshold:.2f}"
    if sent_today(agent.id) >= prof.daily_cap:
        return False, f"daily cap {prof.daily_cap} reached"
    return True, ""