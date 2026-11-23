"""Nur lokale Compose-Secrets anlegen; Kubernetes wird direkt mit kubectl verwaltet."""
import os
import secrets
from pathlib import Path

directory = Path(__file__).resolve().parents[1] / '.secrets'
directory.mkdir(exist_ok=True)
for name in ['db_password', 'admin_password']:
    path = directory / name
    if not path.exists():
        with path.open('x', encoding='utf-8') as handle:
            handle.write(secrets.token_urlsafe(32))
        os.chmod(path, 0o600)
print('Lokale Secret-Dateien bereit. Bestehende Dateien wurden beibehalten.')
print('Start: docker compose up -d --build; Kubernetes: siehe README.md.')
