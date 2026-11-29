"""Zufällige Passwörter in .secrets/ anlegen (db_password, admin_password).

Docker Compose liest die Dateien direkt; für Kubernetes werden daraus mit kubectl die
Secrets db-secret und grafana-secret erzeugt (README, „Kubernetes starten“ → „2. Secrets anlegen“).
Bestehende Dateien bleiben erhalten, damit eine vorhandene Datenbank ihr Passwort behält.
"""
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
