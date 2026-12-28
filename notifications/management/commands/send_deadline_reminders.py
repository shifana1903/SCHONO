"""Idempotent deadline reminder command (no scheduler is configured by default).

Example (run from an external cron/Celery scheduler if desired):
    python manage.py send_deadline_reminders --days 7
"""

from django.core.management.base import BaseCommand

from notifications.services import send_deadline_reminders


class Command(BaseCommand):
    help = "Create idempotent deadline reminder notifications for eligible students."

    def add_arguments(self, parser):
        parser.add_argument(
            "--days",
            type=int,
            default=7,
            help="Number of days ahead to include deadlines (default: 7).",
        )

    def handle(self, *args, **options):
        created = send_deadline_reminders(days=options["days"])
        self.stdout.write(self.style.SUCCESS(f"Created {created} deadline reminder notification(s)."))
