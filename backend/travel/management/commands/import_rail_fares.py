import csv
from decimal import Decimal, InvalidOperation

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from travel.models import RailFare


class Command(BaseCommand):
    help = ("Import UK rail fares from a CSV with columns: origin,destination,ticket_type,price[,railcard]. "
            "Origin/destination are CRS codes (MAN, EUS…). Build it from the Rail Data Marketplace fares feed.")

    def add_arguments(self, parser):
        parser.add_argument("csv_path")
        parser.add_argument("--replace", action="store_true", help="Delete existing fares first.")

    def handle(self, csv_path, replace=False, **options):
        rows, skipped = [], 0
        try:
            with open(csv_path, newline="", encoding="utf-8-sig") as fh:
                for row in csv.DictReader(fh):
                    try:
                        rows.append(RailFare(
                            origin=row["origin"].strip().upper()[:3], destination=row["destination"].strip().upper()[:3],
                            ticket_type=(row.get("ticket_type") or "").strip()[:60],
                            price=Decimal(row["price"].strip().lstrip("£")), railcard=(row.get("railcard") or "").strip()[:40]))
                    except (KeyError, InvalidOperation, AttributeError):
                        skipped += 1
        except FileNotFoundError:
            raise CommandError(f"No such file: {csv_path}")
        with transaction.atomic():
            if replace:
                RailFare.objects.all().delete()
            RailFare.objects.bulk_create(rows, batch_size=5000)
        self.stdout.write(self.style.SUCCESS(f"Imported {len(rows)} fares ({skipped} rows skipped)."))
