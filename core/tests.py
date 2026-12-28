import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase


class BackupDbCommandTests(TestCase):
    def _make_sqlite_fixture(self, temp_dir):
        source = Path(temp_dir) / "fixture.sqlite3"
        conn = sqlite3.connect(str(source))
        try:
            conn.execute("CREATE TABLE sample (id INTEGER PRIMARY KEY, note TEXT)")
            conn.execute("INSERT INTO sample (note) VALUES ('backup-check')")
            conn.commit()
        finally:
            conn.close()
        return source

    def test_backup_creates_valid_sqlite_file_without_overwriting(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            source = self._make_sqlite_fixture(temp_dir)
            output = Path(temp_dir) / "custom_backup.sqlite3"
            with patch.dict(settings.DATABASES, {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": str(source)}}):
                call_command("backup_db", output=str(output))
            self.assertTrue(output.is_file())
            conn = sqlite3.connect(str(output))
            try:
                self.assertEqual(conn.execute("PRAGMA quick_check").fetchone()[0], "ok")
                self.assertEqual(conn.execute("SELECT note FROM sample").fetchone()[0], "backup-check")
            finally:
                conn.close()
            with patch.dict(settings.DATABASES, {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": str(source)}}):
                with self.assertRaises(CommandError):
                    call_command("backup_db", output=str(output))

    def test_backup_directory_uses_timestamped_filename(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            source = self._make_sqlite_fixture(temp_dir)
            backup_dir = Path(temp_dir) / "backups"
            backup_dir.mkdir()
            with patch.dict(settings.DATABASES, {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": str(source)}}):
                call_command("backup_db", output=str(backup_dir))
            backups = list(backup_dir.glob("schono_db_backup_*.sqlite3"))
            self.assertEqual(len(backups), 1)
            conn = sqlite3.connect(str(backups[0]))
            try:
                self.assertEqual(conn.execute("PRAGMA quick_check").fetchone()[0], "ok")
            finally:
                conn.close()


class LoggingConfigurationTests(TestCase):
    def test_console_logging_configured(self):
        self.assertEqual(settings.LOGGING["handlers"]["console"]["class"], "logging.StreamHandler")
        self.assertIn("students", settings.LOGGING["loggers"])
        self.assertIn("documents", settings.LOGGING["loggers"])
