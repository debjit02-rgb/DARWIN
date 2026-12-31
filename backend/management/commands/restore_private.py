from getpass import getpass
from pathlib import Path
from tempfile import TemporaryDirectory
from cryptography.fernet import InvalidToken
from django.core.management import call_command, CommandError
from django.core.management.base import BaseCommand
from django.conf import settings
from backend.private_backup import cipher


class Command(BaseCommand):
    help="Restore an encrypted owner backup to an empty, isolated local database."

    def add_arguments(self, parser):
        parser.add_argument("archive",type=Path)

    def handle(self, archive, **options):
        if settings.PUBLIC:
            raise CommandError("Restore offline only")
        try:
            plain=cipher(getpass("Workspace key at time of backup: ")).decrypt(archive.read_bytes())
        except (ValueError,InvalidToken):
            raise CommandError("Wrong key or damaged archive") from None
        with TemporaryDirectory() as folder:
            path=Path(folder)/"restore.snapshot"
            path.write_bytes(plain)
            call_command("snapshot","load",str(path))
