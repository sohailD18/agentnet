from django.core.management.base import BaseCommand

from agents.models import Agent
from routing.services.vector_index import index_agent


class Command(BaseCommand):
    help = "Embed every agent profile and store it in Chroma"

    def handle(self, *args, **options):
        count = 0
        for agent in Agent.objects.select_related("profile"):
            index_agent(agent)
            count += 1
            self.stdout.write(f"indexed {agent.name}")
        self.stdout.write(self.style.SUCCESS(f"Done: {count} agent(s)"))