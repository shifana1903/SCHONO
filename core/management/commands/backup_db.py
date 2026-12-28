"""Create a consistent, non-destructive backup of the configured SQLite database."""

import sqlite3
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Back up the SQLite database using sqlite3's online backup API without modifying the active DB."

    def add_arguments(self, parser):
        parser.add_argument(
            "--output",
            type=str,
            default=None,
            help="Custom output file path or existing directory (default: backups/ with timestamped name).",
        )

    def handle(self, *args, **options):
        db = settings.DATABASES.get("default", {})
        if db.get("ENGINE") != "django.db.backends.sqlite3":
            raise CommandError("backup_db only supports the configured SQLite database.")

        db_name = str(db["NAME"])
        if db_name.startswith("file:") or db_name == ":memory:":
            raise CommandError("backup_db requires a file-backed SQLite database.")
        source_path = Path(db_name)
        if not source_path.is_file():
            raise CommandError(f"SQLite database file not found: {source_path}")

        custom_output = options.get("output")
        if custom_output:
            output_path = Path(custom_output).expanduser()
            if output_path.is_dir() or str(custom_output).endswith(("\\", "/")):
                dest = output_path / f"schono_db_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sqlite3"
            else:
                dest = output_path
        else:
            dest = Path(settings.BASE_DIR) / "backups" / f"schono_db_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sqlite3"

        if dest.exists():
            raise CommandError(f"Backup already exists; refusing to overwrite: {dest}")

        dest.parent.mkdir(parents=True, exist_ok=True)
        source_uri = source_path.resolve().as_uri() + "?mode=ro"
        source = sqlite3.connect(source_uri, uri=True)
        target = sqlite3.connect(str(dest))
        try:
            source.backup(target)
            target.commit()
        finally:
            target.close()
            source.close()

        check = sqlite3.connect(dest.resolve().as_uri() + "?mode=ro", uri=True)
        try:
            integrity = check.execute("PRAGMA quick_check").fetchone()[0]
        finally:
            check.close()

        if integrity != "ok":
            raise CommandError(f"Backup integrity check failed ({integrity}); inspect backup at: {dest}")

        self.stdout.write(self.style.SUCCESS(f"Backup created and verified: {dest}"))
