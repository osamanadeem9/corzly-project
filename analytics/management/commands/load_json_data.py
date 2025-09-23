import json
from pathlib import Path

from dateutil import parser
from django.conf import settings
from django.core.management.base import BaseCommand

from analytics.models import MaintenanceBlock, Property, Reservation, Review


class Command(BaseCommand):
    help = "Load STR JSON into DB. Usage: python manage.py load_str_json /path/to/str_dummy_data_with_booking_date.json"

    def add_arguments(self, parser_arg):
        parser_arg.add_argument(
            "json_path", nargs="?", type=str, help="Path to JSON file"
        )

    def handle(self, *args, **options):
        path = (
            options.get("json_path")
            or Path(settings.BASE_DIR) / "data/str_dummy_data_with_booking_date.json"
        )
        path = Path(path)
        if not path.exists():
            self.stderr.write(self.style.ERROR(f"File not found: {path}"))
            return

        data = json.loads(path.read_text())
        self.stdout.write("Clearing existing data...")
        Reservation.objects.all().delete()
        Review.objects.all().delete()
        MaintenanceBlock.objects.all().delete()
        Property.objects.all().delete()

        self.stdout.write("Loading properties...")
        for p in data.get("properties", []):
            Property.objects.create(
                property_id=p["property_id"],
                property_name=p["property_name"],
                reviews_count=p.get("reviews_count"),
                average_review_score=p.get("average_review_score"),
            )

        # prop_map = {p.property_id: p for p in Property.objects.all()}

        self.stdout.write("Loading reservations...")
        for r in data.get("reservations", []):
            pid = r["property_id"]
            prop = Property.objects.filter(property_id=pid).first()
            if not prop:
                continue
            Reservation.objects.create(
                reservation_id=r["reservation_id"],
                property=prop,
                guest_name=r.get("guest_name", ""),
                reservation_date=parser.parse(r["reservation_date"]).date(),
                check_in=parser.parse(r["check_in"]).date(),
                check_out=parser.parse(r["check_out"]).date(),
                reservation_revenue=r.get("reservation_revenue") or 0.0,
            )
        self.stdout.write("Loading reviews...")
        for rv in data.get("reviews", []):
            prop = Property.objects.filter(property_id=rv["property_id"]).first()
            if not prop:
                continue
            Review.objects.create(
                review_id=rv["review_id"],
                property=prop,
                review_date=parser.parse(rv["review_date"]).date(),
                rating=rv.get("rating") or 0.0,
            )
        self.stdout.write("Loading maintenance blocks...")
        for m in data.get("maintenance_blocks", []):
            prop = Property.objects.filter(property_id=m["property_id"]).first()
            if not prop:
                continue
            MaintenanceBlock.objects.create(
                maintenance_id=m["maintenance_id"],
                property=prop,
                start_date=parser.parse(m["start_date"]).date(),
                end_date=parser.parse(m["end_date"]).date(),
                blocked_days=m.get("blocked_days")
                or (
                    parser.parse(m["end_date"]).date()
                    - parser.parse(m["start_date"]).date()
                ).days
                + 1,
            )
        self.stdout.write(self.style.SUCCESS("Data load complete."))
