from collections import Counter
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from agents.models import AgentProfile
from notifications.models import FeedbackEvent, Notification


class Command(BaseCommand):
    help = "Adjust each agent's threshold and exclusions from its notification outcomes"

    def add_arguments(self, parser):
        parser.add_argument("--min", type=int, default=10, help="min notifications needed")
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **opts):
        since = timezone.now() - timedelta(days=30)
        for prof in AgentProfile.objects.select_related("agent"):
            name = prof.agent.company
            ns = list(Notification.objects.filter(
                recipient=prof.agent, notified=True, created_at__gte=since).select_related("post"))
            if len(ns) < opts["min"]:
                self.stdout.write(f"{name}: {len(ns)} notifications, skipped (need {opts['min']})")
                continue

            rate = sum(n.engaged for n in ns) / len(ns)
            irrelevant = FeedbackEvent.objects.filter(
                notification__in=ns, type="marked_irrelevant").count()

            old = prof.min_score
            new = old
            if rate < 0.1 or irrelevant >= 3:
                new = min(0.95, old + 0.03)   # too much noise: be stricter
            elif rate > 0.6:
                new = max(0.60, old - 0.02)   # reliably useful: allow more

            ignored, engaged = Counter(), Counter()
            for n in ns:
                for t in n.post.tags:
                    (engaged if n.engaged else ignored)[t] += 1
            new_ex = [t for t, c in ignored.items()
                      if c >= 5 and engaged[t] == 0 and t not in prof.exclusions]

            self.stdout.write(
                f"{name}: rate {rate:.0%}, irrelevant {irrelevant}, "
                f"threshold {old:.2f} -> {new:.2f}, new exclusions {new_ex}")
            if not opts["dry_run"]:
                prof.min_score = round(new, 2)
                prof.exclusions = prof.exclusions + new_ex
                prof.save(update_fields=["min_score", "exclusions"])