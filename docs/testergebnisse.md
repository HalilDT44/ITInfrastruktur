# Testergebnisse – neuer Aufbau (k8s/app, monitoring, backup, security)

Stand: **29.11.2026**. Erneute Abnahme nach der Aufteilung der Manifeste in `k8s/app/`, `k8s/monitoring/`, `k8s/backup/` und `k8s/security/`. Die historischen Ergebnisse vom 14.11.2026 (alter Einzeldatei-Aufbau `k8s/stack.yaml`) stehen weiterhin in [PRUEFUNG.md](PRUEFUNG.md).

## Umgebung

Lokaler, isolierter k3d-Cluster `zendo-validation` (k3d v5.9.0, ein Server, ein Agent), Docker Desktop mit 16 CPUs und ca. 7,5 GiB RAM, kubectl v1.34.1, Windows 11. Ingress per Loadbalancer auf `https://zendo.local:8443`, selbstsigniertes Zertifikat. Images lokal gebaut und importiert (`zendo-web:1.0.0`, `zendo-api:1.0.0` und `zendo-api:1.0.1`). Secrets nach README, Abschnitt „Kubernetes starten“ → „2. Secrets anlegen“.

Die Messwerte gelten für diese Umgebung. Am 30.11.2026 lief der Stack zusätzlich auf dem Gruppencluster mit den öffentlichen Images aus `ghcr.io/halildt44` (Aufruf über https://zendo.local).

## Ergebnisse

Nachweise unter `docs/evidence/2026-11-29/` bzw. `docs/evidence/`.

| Prüfung | Ergebnis | Nachweis |
|---|---|---|
| Offline-Prüfung der Manifeste | `validate_manifests.py`: PASS, 64 Ressourcen | Ausgabe des Skripts |
| Deklarativer Start `kubectl apply -R -f k8s/` | alle Pods in `zendo` und `monitoring` Running/Ready (db, api ×2, web ×2, waf ×2, prometheus, kube-state-metrics, grafana, alertmanager, notifier) | `kubectl get pods -A` |
| Health-URL `/api/health` | `{"status":"ready","database":"up"}` | curl |
| Webseite `/` | HTTP 200 | curl |
| WAF blockiert XSS-Muster `/?q=<script>alert(1)</script>` | HTTP 403 | curl |
| Integrationstest `tests/integration.py` | PASS: Web, Liveness/Readiness, Workspace lesen/schreiben, Optimistic Locking, 10 parallele 5-MiB-Uploads, echte PDF ≥ 1 s (erneut PASS nach Wechsel des Web-Images auf nginx 1.31.7) | Ausgabe des Skripts |
| Sicherheitsscan eigene Images (`scripts/scan.ps1`, Trivy, Schweregrad CRITICAL) | Web (`zendo-web:1.0.0`, Alpine 3.24, nginx 1.31.7): 0 kritisch. API (`zendo-api:1.0.0`, Debian 13.8): 0 kritisch. Erster Scan des Web-Images: 5 kritisch, s. u. | scan-web.json, scan-api.json, scan-web-before-fix.json |
| API-Ausfall (API auf 0 Replikate) | Health 502, Webseite weiterhin 200; Alarm `BackendUnavailable` (firing, danach resolved) zugestellt | resilience.json, notifications.log |
| DB-Ausfall (DB auf 0 Replikate) | Health 503, Webseite weiterhin 200; Alarm `DatabaseUnavailable` (firing) zugestellt | resilience.json, notifications.log |
| Frontend-Fehlermeldung bei API-/DB-Ausfall | Banner „Datenbank oder Backend nicht verfügbar. Bitte erneut versuchen.“ mit Button „Erneut versuchen“, Status „Nicht verbunden“; nach Wiederanlauf „Mit Server verbunden“, Daten erhalten | `docs/evidence/frontend-api-down.png`, `frontend-db-down.png`, `frontend-api-up.png` |
| DB-Persistenz | Workspace nach Löschen und Neustart von `db-0` unverändert | resilience.json |
| Ausfall eines Frontend-Pods | 168 Anfragen während Pod-Löschung, 0 Fehler | resilience.json |
| Rolling Update API 1.0.0 → 1.0.1 + Rollback | 92 PDF-Anfragen während Update, **0 Fehler**; `rollout undo` erfolgreich | rolling-update.json |
| Containerabsturz wird erkannt | Alarm `ContainerRestart` zugestellt (beim ersten Start stürzten API/DB wegen leerem Secret ab; Kubernetes startete sie automatisch neu) | notifications.log |
| NetworkPolicy | Verbindung aus nicht berechtigtem Pod zur DB gesperrt | network-denial-validation.log |
| Backup + Restore | CronJob `backup` manuell ausgelöst; Dump in separate Datenbank eingespielt | restore-validation.log |
| Lasttests (Fälle 1–12) | siehe nächster Abschnitt | `docs/evidence/2026-11-29/load/` |

## Lasttests

Ausgeführt mit `scripts/load_docker.py` aus dem Docker-Netz des Clusters (`--network k3d-zendo-validation --loadbalancer k3d-zendo-validation-serverlb`); k6 für Web- und normale Requests, `tests/load/large_load.py` (Streaming, SHA-256-Prüfung) für 5-MiB-Bodies. Das Hochlastprofil `infrastructure/high-load.yaml` war **nicht** angewendet; die WAF lief mit dem regulären HPA (2–8 Replikate).

| Fall | Endpunkt / Last | Anfragen | Fehler | p95 | Ergebnis |
|---|---|---|---|---|---|
| 1 | Web, 10 parallel, 0 s Ramp-up | 10 | 0 | 58 ms | ✅ |
| 2 | Web, 100 parallel, 1 s | 100 | 0 | 14 ms | ✅ |
| 3 | Web, 1000 parallel, 5 s | 1000 | 0 | 17 ms | ✅ (nach LB-Anpassung, s. u.) |
| 4 | Web, 1000 parallel, 1 s | 1000 | 0 | 1270 ms | ✅ |
| 5 | Web, 1000/min über 10 min | 10001 | 0 | 7 ms | ✅ auch mit WAF-Scale-Down 8 → 2 während des Laufs (3. Lauf, nach Fix); 1. Lauf 19 Fehler, s. u. |
| 6 | Daten, 10 parallel, 0 s | 10 | 0 | 298 ms | ✅ |
| 7 | Daten, 100 parallel, 1 s | 100 | 0 | 15 ms | ✅ |
| 8 | Daten, 1000 parallel, 5 s | 1000 | 0 | 458 ms | ✅ (nach LB-Anpassung, s. u.) |
| 9 | 5 MiB, 10 parallel, 0 s | 10 | 0 | 0,89 s | ✅ |
| 10 | 5 MiB, 100 parallel, 1 s | 100 | 0 | 8,7 s | ✅ |
| 11 | 5 MiB, 1000 parallel, 5 s, 429 erlaubt | 1000 | 0 (0 abgewiesen) | 96 s | ✅ |
| 12 | 5 MiB, 1000 parallel, 5 s, alle korrekt beantwortet | 1000 | 0 | 87 s | ✅ |

Bei den 5-MiB-Fällen wurde jede Antwort per Länge und SHA-256 geprüft. Durchsatz jeweils ca. 10 Uploads/s (ca. 50 MiB/s).

**k3d-Loadbalancer-Grenze (Fälle 3 und 8):** Im ersten Lauf scheiterten 180 bzw. 262 von 1000 Anfragen mit `connection reset by peer` bzw. `EOF` am k3d-Loadbalancer, ohne einen einzigen HTTP-Fehlercode der Anwendung. Ursache ist `worker_connections 1024` im nginx des k3d-Loadbalancers, also eine Grenze der lokalen Testumgebung. Nach Anheben auf 8192 bestanden beide Fälle mit 0 Fehlern. Befehl:

```powershell
docker exec k3d-zendo-validation-serverlb sh -ec "sed -i 's@worker_connections .*;@worker_connections 8192;@' /etc/confd/templates/nginx.tmpl /etc/nginx/nginx.conf; nginx -t; nginx -s reload"
```

Rohdaten beider Läufe: `*-limit1024.json` und `*-limit8192.json`.

**Dauerlast (Fall 5) und WAF-Scale-Down – gefunden und behoben:** Der erste Lauf direkt nach den 5-MiB-Fällen ergab 19 von 10001 Fehlern (0,19 %; p95 8 ms, max. 27,7 s). Laut Cluster-Events skalierte der HPA die WAF während des Laufs von 8 über 6 und 3 auf 2 Replikate herunter. Die beendeten WAF-Pods brachen laufende Anfragen ab. Ursache: Der WAF-Container in `k8s/security/waf.yaml` hat im Gegensatz zur API (`k8s/app/03-backend.yaml`, `preStop` mit 10 s Wartezeit) keinen `preStop`-Hook; der Pod beendet sich, bevor er aus dem Service-Routing genommen ist. Der zweite Lauf mit stabil 2 WAF-Replikaten (kein Scale-Down) ergab 10000 Anfragen, 0 Fehler, p95 7 ms. **Fix:** `preStop`-Hook mit 10 s Wartezeit für den WAF-Container in `k8s/security/waf.yaml`, analog zur API. Das Image beendet nginx danach per `SIGQUIT` (STOPSIGNAL des Images) geordnet; `terminationGracePeriodSeconds: 75` war bereits gesetzt.

**Nachtest (3. Lauf, 20:44–20:54):** WAF vorab per `infrastructure/high-load.yaml` auf 8 Replikate skaliert, Dauerlast gestartet, dann das HPA-Minimum per `kubectl -n zendo patch hpa waf` auf 2 zurückgesetzt. Der HPA skalierte um ca. 20:50 während der Last von 8 auf 2 herunter (6 Pods beendet). Ergebnis: 10001 Anfragen, **0 Fehler**, p95 7 ms, max. 19 ms. Rohdaten: `web-soak-run1-scaledown.json` (vorher), `web-soak-run2.json` (stabil 2 Replikate), `web-soak-run3-prestop-scaledown.json` und `web-soak-run3-waf-events.txt` (nachher).

**Nebenbefund (behoben am 30.11.2026):** `k8s/security/waf.yaml` und `k8s/app/03-backend.yaml` setzen `replicas: 2` im Deployment, obwohl ein HPA die Replikatzahl verwaltet. Jedes `kubectl apply` der Datei setzt die Replikate daher sofort auf 2 zurück und umgeht die 180-s-Stabilisierung des HPA (beobachtet: 8 → 2 in derselben Minute). Unter Last kann ein Redeploy so abrupt Kapazität entfernen. Behebung: `replicas` aus beiden Deployments entfernt, die Replikatzahl verwaltet jetzt allein der HPA (2–8). `tests/validate_manifests.py` prüft, dass das Feld fehlt und das HPA-Minimum mindestens 2 ist. Auf Clustern mit den alten Manifesten einmalig `kubectl apply set-last-applied` ausführen (README, „Betrieb, Updates und Backups“). Nachtest im k3d-Labor am 30.11.2026: Nach `set-last-applied` + `apply` blieben API und WAF bei 2 Pods (kein Einbruch auf 1). Danach WAF per HPA auf 4 Pods gebracht und `k8s/security/waf.yaml` erneut angewendet: 5 s später weiterhin 4/4 bereit, der HPA wieder auf 2–8 gesetzt (vorher sofort 8 → 2). Ein Nachtest unter Last steht noch aus.

**Scale-Out:** Während der 5-MiB-Fälle skalierte der HPA die WAF von 2 auf 8 Replikate (`kubectl -n zendo get hpa waf`: 8 aktuelle Replikate). Fall 12 lief direkt nach Fall 11; die WAF war daher vermutlich schon hochskaliert (der genaue Replikatstand zu Beginn von Fall 12 wurde nicht protokolliert). Ohne vorherige Last bzw. ohne `high-load.yaml` ist ein kalter Start mit 2 WAF-Pods für Fall 12 nicht geprüft.

## Beobachtungen und Bedingungen

- **Sicherheitsscan – Regression gefunden und behoben:** Der erste Scan am 29.11. fand 5 kritische Schwachstellen im Web-Image: CVE-2026-111497 (brotli-libs 1.2.0-r1) sowie CVE-2026-113425, -121810, -123007 und -123633 (nginx 1.30.6). Ursachen:
  - Beim Umbau war `RUN apk upgrade --no-cache` aus dem Frontend-Dockerfile verloren gegangen. Diese Zeile hatte die brotli-Lücke bereits am 14.11. behoben (`PRUEFUNG.md`). Sie ist in `frontend/Dockerfile` wieder ergänzt.
  - nginx stammt im Basisimage aus dem nginx.org-Repository und wird von `apk upgrade` nicht aktualisiert. Das aktuelle `nginx-unprivileged:stable-alpine` (Build vom 19.10.2026) liefert noch nginx 1.30.6; die Korrektur kommt erst mit 1.30.7, wofür es noch kein Image gibt. Das Web-Image basiert deshalb jetzt auf `nginxinc/nginx-unprivileged:1.31-alpine` (Mainline, nginx 1.31.7), das keine kritischen nginx-Befunde hat. Sobald ein stable-Image ≥ 1.30.7 existiert, ist ein Wechsel zurück möglich.

  Danach: 0 kritische Befunde in beiden Images; Integrationstest mit dem neuen Web-Image PASS. Scans gelten für den Datenbankstand vom 29.11.2026; vor der Abgabe erneut ausführen.

- **Alarm-Laufzeit:** `resilience.py` liest das Notifier-Log 60 s nach dem Ausfall. Für den API-Ausfall kam `BackendUnavailable` erst danach an und steht deshalb im Log der DB-Phase. Der Alarm wird also zugestellt, braucht aber länger als 60 s (Regel-Haltezeit 30 s + Scrape-Intervall + Alertmanager-Gruppenwartezeit).
- **Leere Secrets beim ersten Versuch:** Zwei `create secret`-Befehle liefen ohne `--from-file` und erzeugten leere Secrets (`DATA 0`). Die API brach mit `FileNotFoundError: /run/secrets/db_password` ab. Nach dem Neuanlegen und `rollout restart` lief alles. Kontrolle nach dem Anlegen: `kubectl get secret` muss in der Spalte `DATA` den Wert 1 (bzw. 2 bei TLS) zeigen.
- **Kein initContainer `wait-for-db`:** `k8s/app/03-backend.yaml` enthält keinen. Stattdessen wiederholt die API den Verbindungsaufbau zur DB bis zu 60-mal im Abstand von 2 s (`backend/main.py`, `lifespan`) und wird erst danach ready; die Startup-Probe erlaubt bis zu 300 s.
- **Windows-Hinweise:** Wenn k3d `host.docker.internal` als API-Server einträgt, ist der Cluster unter Umständen nicht erreichbar → `kubectl config set-cluster k3d-zendo-validation --server=https://127.0.0.1:<port>`. Ohne Admin-Rechte für die hosts-Datei: `curl --resolve zendo.local:8443:127.0.0.1`, `ZENDO_RESOLVE_LOCAL=1` für `tests/integration.py`, Browser mit `--host-resolver-rules="MAP zendo.local 127.0.0.1"`.
- **Manueller Alarmtest:** `test-alert.json` per Port-Forward an Alertmanager gesendet (HTTP 200); `ZendoTestAlarm` erschien im Notifier-Log (Befehle im README, „Monitoring und Alarmierung“).

## Änderungen nach der Abnahme (29.11.2026, abends)

- `imagePullPolicy` von API, Web und Notifier von `Never` auf `IfNotPresent` geändert. Mit `Never` hätte der Gruppencluster die Images aus ghcr nicht ziehen können (`ErrImageNeverPull`); lokal verwendet k3d weiterhin die importierten Images.
- WAF-Image von `owasp/modsecurity-crs:nginx` (wandernder Tag) auf `owasp/modsecurity-crs:4.31.0-nginx-202611280911` fixiert. Beide Tags zeigten am 29.11. auf denselben Digest (`sha256:74f1f18c…`), also genau auf das getestete Image.
- Beide Änderungen sind offline (`validate_manifests.py`: PASS) und per `kubectl apply --dry-run=server` geprüft; das Laufzeitverhalten ändert sich dadurch nicht.

## Offene Punkte

- **Nachtest `replicas`-Behebung unter Last:** ohne Last im k3d-Labor bestätigt (siehe Nebenbefund oben); Redeploy während eines Lasttests noch nicht gemessen.
- **WAF-Fremdimage:** Trivy meldet im OWASP-Image eine kritische libxml2-Lücke (CVE-2026-6653) ohne verfügbaren Fix. Das Kriterium betrifft die eigenen Images (0 kritisch); für die WAF ist ein neueres Upstream-Image abzuwarten und vor der Abgabe erneut zu prüfen.
- Sicherheitsscan der eigenen Images vor der Abgabe wiederholen (`./scripts/scan.ps1`).
