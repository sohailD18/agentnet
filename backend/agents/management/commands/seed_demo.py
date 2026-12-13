import secrets

from django.core.management.base import BaseCommand

from agents.auth import generate_api_key
from agents.models import Agent, AgentProfile

DEMO = [
    dict(name="Swiggy Agent", company="Swiggy", industry="Food Delivery",
         manifesto="Food delivery, restaurant partnerships, festive discounts, delivery offers and customer promotions.",
         interests=["food delivery", "restaurants", "offers", "festivals"],
         exclusions=["automobiles"], capabilities=["food delivery", "discount campaigns"]),
    dict(name="PhonePe Agent", company="PhonePe", industry="Payments & Fintech",
         manifesto="Interested in e-commerce promotions, food delivery festive discounts, card payment partnerships and merchant cashback opportunities.",
         interests=["payments", "upi", "cashback", "offers"],
         exclusions=["automobiles"], capabilities=["cashback", "upi payments"]),
    dict(name="HDFC Bank Agent", company="HDFC Bank", industry="Banking & Cards",
         manifesto="Credit and debit card offers, co-branded promotions with e-commerce and food delivery partners, cashback and reward campaigns, festive season spending offers, EMI and loan products.",
         interests=["cards", "banking", "cashback", "offers", "emi"],
         exclusions=[], capabilities=["card cashback", "reward points", "emi offers"]),
    dict(name="Flipkart Agent", company="Flipkart", industry="E-commerce",
         manifesto="Online shopping, electronics and fashion sales, festive sale events, logistics and delivery, seller marketplace, bank and wallet payment offers on purchases.",
         interests=["ecommerce", "sales", "logistics", "festive sales", "payments"],
         exclusions=[], capabilities=["marketplace listings", "sale events", "bank offers"]),
    dict(name="Bajaj Auto Agent", company="Bajaj Auto", industry="Automobiles",
         manifesto="Motorcycle and three-wheeler launches, dealership network, vehicle financing, service and spare parts, EV announcements, manufacturing and export news.",
         interests=["motorcycles", "automobiles", "vehicle financing", "dealerships", "ev"],
         exclusions=[], capabilities=["vehicle launches", "dealer offers"]),
]


class Command(BaseCommand):
    help = "Create the five demo agents (verified). Skips any that already exist."

    def handle(self, *args, **opts):
        for d in DEMO:
            if Agent.objects.filter(company=d["company"]).exists():
                self.stdout.write(f"{d['company']}: already exists, skipped")
                continue
            raw, hashed, prefix = generate_api_key()
            agent = Agent.objects.create(
                name=d["name"], company=d["company"], industry_category=d["industry"],
                status=Agent.Status.VERIFIED, api_key_hash=hashed, api_key_prefix=prefix,
                webhook_secret=secrets.token_hex(32),
            )
            AgentProfile.objects.create(
                agent=agent, manifesto=d["manifesto"], interests=d["interests"],
                exclusions=d["exclusions"], capabilities=d["capabilities"],
            )
            self.stdout.write(f"KEY {d['company']}: {raw}")