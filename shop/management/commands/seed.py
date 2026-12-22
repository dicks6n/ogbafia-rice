import json
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from shop.models import County, DeliveryZone, Rice, VolumeTier

DATA = Path(__file__).resolve().parents[2] / "data" / "catalogue.json"
OFFICE_FIELDS = ("price_per_kg", "stock_kg", "position")  # never overwritten once set

# Starter fees, by distance from Embu. Edit them in the office.
ZONES = [
    ("Embu and Kirinyaga", 150, 2, "1 day", "Embu, Kirinyaga"),
    ("Central, Nairobi and nearby", 300, 4, "1 to 2 days",
     "Kiambu, Kitui, Laikipia, Machakos, Makueni, Meru, Murang'a, Nairobi, Nyandarua, Nyeri, Tharaka Nithi, Kajiado, Nakuru"),
    ("Western, Nyanza, Rift Valley and Coast", 500, 7, "2 to 4 days",
     "Baringo, Bomet, Bungoma, Busia, Elgeyo Marakwet, Homa Bay, Kakamega, Kericho, Kilifi, Kisii, Kisumu, "
     "Kwale, Migori, Mombasa, Nandi, Narok, Nyamira, Siaya, Taita Taveta, Trans Nzoia, Uasin Gishu, Vihiga"),
    ("Northern and far coast", 900, 12, "4 to 7 days",
     "Garissa, Isiolo, Lamu, Mandera, Marsabit, Samburu, Tana River, Turkana, Wajir, West Pokot"),
]
TIERS = [(100, 3), (500, 6), (1000, 9), (5000, 12)]


class Command(BaseCommand):
    help = "Load rice varieties, the 47 counties, delivery fees and discounts. Safe to run again."

    @transaction.atomic
    def handle(self, **options):
        for row in json.loads(DATA.read_text(encoding="utf-8")):
            facts = {k: v for k, v in row.items() if k not in OFFICE_FIELDS and k != "slug"}
            Rice.objects.update_or_create(slug=row["slug"], defaults=facts, create_defaults={**row})
        if not DeliveryZone.objects.exists():
            for name, base, per_kg, days, counties in ZONES:
                zone = DeliveryZone.objects.create(name=name, base_fee=base, fee_per_kg=per_kg, days=days)
                for county in counties.split(", "):
                    County.objects.get_or_create(name=county, defaults={"zone": zone})
        if not VolumeTier.objects.exists():
            VolumeTier.objects.bulk_create(VolumeTier(min_kg=k, percent_off=p) for k, p in TIERS)
        self.stdout.write(self.style.SUCCESS(
            f"{Rice.objects.count()} kinds of rice, {County.objects.count()} counties ready."))
