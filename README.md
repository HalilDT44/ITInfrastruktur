# Zendo – Projektmanagement auf Kubernetes

## Anwendungskonzept

Zendo hilft kleinen Projektteams, Projekte und Aufgaben zu planen, auf einem Kanban-Board zu bearbeiten und ihren Fortschritt als PDF zu dokumentieren. Ohne Anmeldung existiert ein gemeinsamer Workspace. Diese Demo gehört in ein vertrauenswürdiges Labornetz; alle Besucher können Daten bearbeiten.

Die drei fachlichen Schichten sind getrennt deploybar: Das **Frontend** (HTML/CSS/JavaScript, Nginx) stellt Dashboard, Board, Listen, Filter und Formulare bereit. Das **Backend** (Python/FastAPI, asyncpg) validiert Eingaben, koordiniert konkurrierende Änderungen über Versionsnummern, nimmt Lasttestdaten an und erzeugt PDF-Berichte. **PostgreSQL** persistiert Workspace und Eingangsdatensätze. Die Trennung erlaubt unabhängiges Skalieren der zustandslosen Web-/API-Schichten; die Datenbank liegt auf einem PVC. Asynchrones I/O und Streaming verhindern, dass jeder 5-MiB-Request vollständig im API-Speicher gehalten werden muss.

Funktionale Anforderungen: Projekte/Aufgaben inklusive Teilaufgaben verwalten; Status per Drag-and-drop ändern; nach Priorität und Text filtern; Berichte nach Projekt/Fälligkeit filtern und als echtes PDF herunterladen. Nichtfunktionale Anforderungen: persistente Daten über Pod-Neustarts; Fehlermeldungen bei DB-/API-Ausfall; horizontale Skalierung; TLS und Netzwerktrennung; messbare Betriebszustände.

Der langlaufende Endpunkt `POST /api/reports/generate` liest den gespeicherten Workspace und erzeugt ein PDF. Eine asynchrone Wartephase von standardmäßig **2 Sekunden** simuliert eine aufwendige Aggregation. Die PDF-Erzeugung läuft in einem Thread. Pro API-Pod werden höchstens 16 Berichte gleichzeitig verarbeitet, darüber folgt HTTP 429 mit Retry-After. Dies macht Skalierungsunterschiede messbar, statt unter Last unbeschränkt Arbeit anzunehmen. Normale Dateneingänge verwenden den separaten Streaming-Endpunkt `/api/submissions` ohne künstliche Verzögerung.

## Lokal mit Docker starten

Voraussetzungen: Docker Desktop (Linux-Container), Python 3.10+.

```powershell
python scripts/setup.py
docker compose up -d --build
python tests/integration.py
```

Aufruf: **http://localhost:8080**. Zuerst ein Projekt und dann Aufgaben erstellen. Karten anklicken zum Bearbeiten oder zwischen Statusspalten ziehen. Unter **Berichte & PDF** Filter setzen und **Als PDF speichern** wählen. Die Anwendung verwendet jetzt die Datenbank, nicht mehr den Browser als Hauptspeicher. Vorhandene Daten der bisherigen Browser-Version werden bei einem noch leeren Server-Workspace automatisch übernommen; die lokale Kopie bleibt bestehen.

`docker compose down` stoppt die Anwendung; das DB-Volume bleibt bestehen. `docker compose down -v` würde es löschen. Compose ist die lokale Funktionsumgebung; TLS, WAF und Monitoring werden im vollständigen Kubernetes-Stack betrieben.

## Kubernetes starten

Voraussetzungen: k3s mit Traefik (`IngressClass traefik`), funktionierender Standard-StorageClass, Metrics Server, CNI mit NetworkPolicy-Unterstützung, Docker und kubectl. Der Namespace `monitoring` muss frei sein bzw. für diese Abgabe bereitstehen. Der Stack verwendet dort eigene Deployments; kein Helm-Operator ist erforderlich. Pro Cluster für diese Demo mindestens etwa 4 CPU / 6 GiB verfügbaren Speicher einplanen, für die großen Lasttests deutlich mehr. HPA benötigt die Metrics API.

Die Manifeste liegen nach Komponenten getrennt unter `k8s/`:

| Ordner | Inhalt |
|---|---|
| `k8s/app/` | Namespaces `zendo` + `monitoring`, ConfigMaps, PostgreSQL-StatefulSet, API, Web, Ingress, NetworkPolicies, HPA |
| `k8s/security/` | WAF (OWASP ModSecurity CRS) |
| `k8s/monitoring/` | Prometheus, kube-state-metrics, Grafana (+ Ingress, NetworkPolicy), Alertmanager, Notifier |
| `k8s/backup/` | Backup-PVC und CronJob |
| `infrastructure/` | optional: Traefik-Timeouts (k3s), Hochlastprofil für die 5-MiB-Tests |

`python tests/validate_manifests.py` prüft die Manifeste offline (Labels, Selektoren, Ports, Probes, Ressourcen, Non-Root, WAF-Routing, Secret-Vertrag).

### 1. Images bereitstellen

**Gruppencluster:** Images unter einem unveränderlichen Versions-Tag in die für alle Nodes erreichbare Registry `ghcr.io/halildt44` laden:

```powershell
docker build -t ghcr.io/halildt44/zendo-web:1.0.0 frontend
docker build -t ghcr.io/halildt44/zendo-api:1.0.1 backend
docker push ghcr.io/halildt44/zendo-web:1.0.0
docker push ghcr.io/halildt44/zendo-api:1.0.1
```

Die `image:`-Felder in `k8s/app/03-backend.yaml`, `k8s/app/04-frontend.yaml` und `k8s/monitoring/alerting.yaml` (Notifier) verweisen bereits auf `ghcr.io/halildt44/…`. Die Registry muss öffentlich lesbar sein (ghcr: Package-Sichtbarkeit auf *Public*) oder clusterseitig ImagePullSecrets erhalten. Alle Container verwenden `imagePullPolicy: IfNotPresent`: Mit Registry wird das Image einmal gezogen, im lokalen k3d werden die importierten Images direkt verwendet.

**Lokaler k3d-Testcluster ohne Registry:**

```powershell
k3d cluster create zendo-validation --agents 1 -p "8443:443@loadbalancer"
kubectl config current-context
docker build -t zendo-web:1.0.0 frontend
docker build -t zendo-api:1.0.0 backend
docker tag zendo-api:1.0.0 zendo-api:1.0.1
docker tag zendo-web:1.0.0 ghcr.io/halildt44/zendo-web:1.0.0
docker tag zendo-api:1.0.0 ghcr.io/halildt44/zendo-api:1.0.1
k3d image import zendo-web:1.0.0 zendo-api:1.0.0 zendo-api:1.0.1 ghcr.io/halildt44/zendo-web:1.0.0 ghcr.io/halildt44/zendo-api:1.0.1 -c zendo-validation
docker exec k3d-zendo-validation-serverlb sh -ec "sed -i 's@worker_connections .*;@worker_connections 8192;@' /etc/confd/templates/nginx.tmpl /etc/nginx/nginx.conf; nginx -t; nginx -s reload"
```

- Der Clustername `zendo-validation` ist Pflicht: Die Ausfall- und Skalierungsskripte unter `tests/availability/` und `scripts/scale_test.py` laufen nur im Kontext `k3d-zendo-validation`.
- Beide API-Tags werden gebraucht: Die Manifeste nutzen `1.0.1`, `tests/availability/operations.py` nutzt `1.0.0`, `rolling_update.py` wechselt zwischen beiden.
- Die letzte Zeile hebt die Verbindungsgrenze des k3d-Loadbalancers von 1024 auf 8192 an. Ohne sie scheitern die Lastfälle mit 1000 Anfragen in 5 s teilweise mit `connection reset`/`EOF`, obwohl die Anwendung keinen Fehler liefert.
- Zeigt `kubectl` einen Timeout zu `host.docker.internal:<port>`, den API-Server direkt eintragen: `kubectl config set-cluster k3d-zendo-validation --server=https://127.0.0.1:<port>` (Port aus `docker ps`, Zeile `serverlb`, `->6443`).

### 2. Secrets anlegen (einmalig)

Geheimnisse stehen in keinem Manifest. `scripts/setup.py` erzeugt zufällige Passwörter in `.secrets/` (nicht versioniert, bestehende Dateien bleiben erhalten); daraus und aus einem selbstsignierten Zertifikat werden die vier erwarteten Secrets erzeugt. Vorher `kubectl config current-context` prüfen.

```powershell
python scripts/setup.py
kubectl apply -f k8s/app/00-namespace.yaml
kubectl -n zendo create secret generic db-secret --from-file=db_password=.secrets/db_password
kubectl -n monitoring create secret generic grafana-secret --from-file=admin_password=.secrets/admin_password
openssl req -x509 -newkey rsa:2048 -nodes -days 365 -subj "/CN=zendo.local" -addext "subjectAltName=DNS:zendo.local" -keyout .secrets/zendo.key -out .secrets/zendo.crt
openssl req -x509 -newkey rsa:2048 -nodes -days 365 -subj "/CN=grafana.zendo.local" -addext "subjectAltName=DNS:grafana.zendo.local" -keyout .secrets/grafana.key -out .secrets/grafana.crt
kubectl -n zendo create secret tls zendo-tls --cert=.secrets/zendo.crt --key=.secrets/zendo.key
kubectl -n monitoring create secret tls grafana-tls --cert=.secrets/grafana.crt --key=.secrets/grafana.key
```

Kontrolle: `kubectl -n zendo get secrets` und `kubectl -n monitoring get secrets` müssen in der Spalte `DATA` bei `db-secret`/`grafana-secret` den Wert 1 und bei den TLS-Secrets 2 zeigen. Ein leeres Secret (`DATA 0`) lässt API und DB beim Start abstürzen (`FileNotFoundError: /run/secrets/db_password`). Dann Secret löschen, neu anlegen und `kubectl -n zendo rollout restart deployment/api` ausführen.

Unter Windows ist `openssl` meist nur mit Git installiert und in PowerShell nicht im Pfad: `& "C:\Program Files\Git\ucrt64\bin\openssl.exe" req …` verwenden (oder die Zeilen in Git Bash ausführen).

Bei Wiederherstellung einer vorhandenen DB muss ihr bisheriges Passwort verwendet werden: `.secrets/db_password` nicht unabhängig von den Daten neu generieren.

### 3. Stack starten

```powershell
kubectl apply -R -f k8s/
kubectl apply -f infrastructure/traefik-k3s.yaml   # nur k3s/k3d: 300-s-Timeouts für große Uploads
kubectl -n zendo rollout status deployment/api --timeout=300s
kubectl -n zendo get pods
```

`kubectl apply -R -f k8s/` ist idempotent und startet den gesamten Stack deklarativ. Die Namespaces stehen in `k8s/app/00-namespace.yaml` und werden zuerst angewendet. Tabellen legt das Backend beim Start automatisch und wiederholbar an; ist die DB noch nicht erreichbar, versucht es die Verbindung bis zu 60-mal im Abstand von 2 s, und die Startup-Probe gewährt bis zu 300 s.

### 4. Aufrufen

DNS bzw. hosts-Datei: `zendo.local` und `grafana.zendo.local` auf die erreichbare Ingress-IP setzen (lokal 127.0.0.1). **Gruppencluster: https://zendo.local**, lokaler k3d-Port: **https://zendo.local:8443**. Das selbstsignierte Zertifikat im Browser akzeptieren oder der lokalen CA-Vertrauensliste hinzufügen. Ingress ist ausschließlich am TLS-EntryPoint erreichbar; interne Dienste verwenden ClusterIP. Health-URL: **https://zendo.local/api/health** (lokal Port 8443). Grafana: **https://grafana.zendo.local** (lokal Port 8443).

**Labeling-Schema:** Jede Ressource trägt `app.kubernetes.io/part-of=zendo`, `app.kubernetes.io/name=<komponente>`, `app.kubernetes.io/version` und `tier` ∈ {`edge` (WAF, Ingress, TLS), `frontend`, `backend`, `data` (DB, Backup, PVCs), `monitoring`, `platform` (Namespace, Default-Deny)}. Services, PodDisruptionBudgets und NetworkPolicies selektieren einheitlich über `app.kubernetes.io/name` + `tier`. Die Deployment-Selektoren bleiben bei `app.kubernetes.io/name`, weil Kubernetes sie nachträglich nicht ändern lässt. Konfigurationen liegen in ConfigMaps; Kennwörter und TLS-Keys in Secrets. `.secrets/` wird nicht versioniert.

## Endpunkte

| Methode / Pfad | Verhalten |
|---|---|
| `GET /` | Projekt-Webanwendung |
| `GET /api/live` | Prozess lebt, ohne DB-Abhängigkeit |
| `GET /api/ready`, `/api/health` | DB-Abfrage, 503 bei Ausfall |
| `GET /api/workspace` | Projekte, Aufgaben und Versionsnummer |
| `PUT /api/workspace` | Workspace inkl. `version` speichern, 409 bei Änderungskonflikt |
| `POST /api/submissions` | Streaming-Eingang bis 6 MiB; persistiert Größe, SHA-256 und Zeit, antwortet mit ID |
| `POST /api/reports/generate` | JSON `{"project":"all","from":"","to":""}`, PDF nach mindestens 2 s |
| `GET /metrics` | interne Prometheus-Metriken; nicht per Web-Proxy exponiert |

```powershell
curl.exe -k -X POST https://zendo.local/api/submissions -H "Content-Type: application/octet-stream" --data-binary "Belegarbeit"
curl.exe -k -X POST https://zendo.local/api/reports/generate -H "Content-Type: application/json" -d '{}' -o bericht.pdf
```

## Diagramm 1: Architektur und Datenfluss

```mermaid
flowchart TB
  Client["Client HTTPS\nzendo.local / grafana.zendo.local"] --> T["kube-system: Traefik / websecure"]
  REG[("ghcr.io/halildt44\nzendo-web, zendo-api")]
  subgraph app[Namespace zendo]
    I["Ingress zendo: / → waf:8080\nSecret zendo-tls"] --> WS["ClusterIP waf:8080"]
    WS --> W["Deployment waf ×2–8 (HPA)\nowasp/modsecurity-crs:4.31.0-nginx-202611280911"]
    W --> FS["ClusterIP web:8080"]
    FS --> F["Deployment web ×2\nghcr.io/halildt44/zendo-web:1.0.0"]
    F --> AS["ClusterIP api:8000"] --> A["Deployment api ×2–8 (HPA)\nghcr.io/halildt44/zendo-api:1.0.1"]
    A --> DS["ClusterIP db:5432"] --> D["StatefulSet db ×1\npostgres:17-alpine"]
    D --> PVC[(PVC db-data)]
    B["CronJob backup\npostgres:17-alpine"] --> DS
    B --> BP[(PVC backups)]
    WC["ConfigMap waf-config"] -.-> W
    C["ConfigMaps app-config, web-config"] -.-> A
    C -.-> F
    S[Secret db-secret] -.-> A
    S -.-> D
    S -.-> B
    NP["Default-deny Ingress + Egress-Regeln\nTraefik→WAF→Web→API→DB; Backup→DB\nAndere DB-Verbindungen blockiert"]
  end
  T --> I
  subgraph mon[Namespace monitoring]
    GI["Ingress grafana.zendo.local → grafana:3000\nSecret grafana-tls"] --> G
    P["Deployment prometheus\nprom/prometheus:v3.7.3\nClusterIP :9090 + PVC prometheus-data"]
    G["Deployment grafana\ngrafana/grafana:12.2.1\nClusterIP :3000 + PVC grafana-data"] --> P
    K["Deployment kube-state-metrics\nregistry.k8s.io/kube-state-metrics/kube-state-metrics:v2.17.0\nClusterIP :8080"]
    P --> K
    P --> AM["Deployment alertmanager\nprom/alertmanager:v0.28.1\nClusterIP :9093 + PVC alertmanager-data"]
    AM --> N["Deployment notifier\nghcr.io/halildt44/zendo-api:1.0.1 / notify.py\nClusterIP :8080"]
    MC["ConfigMaps prometheus-config, grafana-config,\ngrafana-dashboard, notifier-code\nSecret grafana-secret"] -.-> P
    MC -.-> G
    MC -.-> AM
    MC -.-> N
    MNP["Default-deny Ingress\nTraefik→Grafana, Grafana→Prometheus→KSM/Alertmanager\nAlertmanager→Notifier erlaubt"]
  end
  T --> GI
  REG -.->|Image-Pull| F
  REG -.->|Image-Pull| A
  REG -.->|Image-Pull| N
  P -->|NetworkPolicy erlaubt :8000| A
  P --> Kubelet[Kubernetes API / Kubelet cAdvisor]
  P -->|Scrape| T
```

Alle Services sind ClusterIP. Die eigenen Images (Web, API, Notifier) liegen unter `ghcr.io/halildt44/…` und sind in den Manifesten eingetragen (Abschnitt „1. Images bereitstellen“). Das WAF-Image ist auf den getesteten Tag `4.31.0-nginx-202611280911` fixiert, damit ein neuer Pull keine ungetestete Version bringt. Zusätzlich referenziert die WAF die ConfigMap waf-config für Streaming und die gezielte Ingestion-Ausnahme. Externe Webhooks verlassen ausschließlich die Monitoring-Schicht. Monitoring hat Zugriff auf Cluster-Metriken über ein lesendes ServiceAccount/RBAC.

## Diagramm 2: Abhängigkeiten und Resilienz

```mermaid
flowchart LR
  W[WAF ×2 / HPA bis 8] --> F[Frontend ×2 fest]
  F --> A[API ×2 / HPA bis 8]
  A -->|Readiness: SELECT 1| D[PostgreSQL ×1 / PVC]
  D -->|Ausfall| E[API not ready; UI zeigt Fehler]
  A -->|Ausfall| E
  F -->|ein Pod fällt aus| R[Service routet an verbleibenden Pod]
  L[Liveness-Probe + kubelet] -->|Neustart| A
  L -->|Neustart| D
  DC[Deployment-/StatefulSet-Controller] -->|ersetzt verlorene Pods| R
  P[Prometheus + kube-state-metrics] -->|Ausfall / Restart / Limits| AM[Alertmanager → Notifier oder externer Webhook]
  REG[(ghcr.io)] -.->|Image-Pull bei Neustart/Rollout| DC
```

Start-Reihenfolge DB → API → Web → WAF: Die API versucht beim Start bis zu 60-mal im Abstand von 2 s, PostgreSQL zu erreichen (`backend/main.py`, `lifespan`); die Startup-Probe gewährt bis zu 300 s. Danach legt die API die Tabellen an und wird erst nach erfolgreicher Initialisierung *ready*. Web und WAF erhalten über ihre Services nur bereite Pods. Spätere DB-Neustarts fängt die Wiederholungsschleife im Backend ab. Nginx behält bei API-Ausfall die statische Oberfläche erreichbar; fehlgeschlagene API-Requests werden sichtbar gemeldet. Startup-Probe gewährt der API Initialisierungszeit. Readiness nimmt einen Pod aus dem Load Balancing; Liveness startet einen hängenden Prozess neu. DB-Liveness prüft den Prozess mit pg_isready, DB-Readiness führt authentifiziert SQL aus. Web-Liveness liefert einen Prozessstatus, Readiness prüft index.html. Monitoring nutzt jeweils Health- und Ready-Endpunkte; Grafana TCP vs. DB-Health.

## Monitoring und Alarmierung

```powershell
kubectl -n monitoring port-forward svc/grafana 3000:3000
# http://localhost:3000 – Benutzer admin, Passwort aus .secrets/admin_password
kubectl -n monitoring port-forward svc/prometheus 9090:9090
kubectl -n monitoring logs -f deployment/notifier
```

Das Dashboard **Zendo Infrastruktur** und der Prometheus-Datasource werden automatisch provisioniert. Prometheus erfasst alle API-Pods dynamisch, Kubernetes-Zustände über kube-state-metrics und CPU/RAM über den authentifizierten Kubelet-Proxy. Traefik muss Prometheus-Metriken am benannten Container-Port `metrics` anbieten (bei k3s standardmäßig prüfen; ggf. über die clusterverwaltete Traefik HelmChartConfig aktivieren). Fehlende Scrape-Targets dürfen bei der Abnahme nicht als Null-Auslastung interpretiert werden.

| Metrik | Quelle | Schwellwert / Aktion |
|---|---|---|
| Backend / DB verfügbar | up / zendo_database_up | 30 s ausgefallen → kritisch |
| Pod Ready | kube-state-metrics | laufender Pod 1 min nicht bereit → Warnung (abgeschlossene Job-Pods ausgenommen) |
| Container-Neustarts | kube-state-metrics | Zunahme innerhalb 5 min → Warnung |
| Verfügbare vs. Soll-Replicas | kube-state-metrics | Differenz 1 min → kritisch |
| API CPU | cAdvisor | > 1,4 Kerne für 2 min → Warnung; HPA ab 65 % des Requests |
| API RAM | cAdvisor | > 450 MB für 2 min → Warnung, Limit 512 MiB |
| Berichtslatenz p95 | API Histogramm | > 5 s für 2 min → Warnung |
| Ingress 5xx | Traefik | > 5 % für 1 min → kritisch |
| Container-RAM nahe Limit | cAdvisor + kube-state-metrics | > 90 % des Memory-Limits für 1 min → kritisch (alle Container in `zendo`/`monitoring`) |
| Backup-Job fehlgeschlagen | kube-state-metrics | > 0 für 1 min → kritisch |

Alertmanager sendet standardmäßig an einen **unabhängigen internen Notifier**, der Benachrichtigungen als JSON in seine Logs schreibt. Für echte externe Zustellung in `k8s/monitoring/alerting.yaml` unter `webhook_configs` einen zusätzlichen Empfänger eintragen (Alertmanager-Webhookformat, nicht automatisch Slack-Format); enthält die URL ein Token, gehört sie in ein Secret und wird per `url_file` eingebunden. Zuständigkeit: Betriebsteam/Projektgruppe prüft Warnungen, kritische Ausfälle sofort; anhaltende DB-/PVC-/ImagePull-Probleme erfordern manuellen Eingriff. Externer Empfänger und Rufbereitschaft müssen von der Gruppe konkret benannt werden. Konfigurationsänderungen: `kubectl rollout restart deployment/NAME -n monitoring`.

Manueller Alarmtest mit `test-alert.json` (löst `ZendoTestAlarm` aus, erscheint danach im Notifier-Log):

```powershell
kubectl -n monitoring port-forward svc/alertmanager 9093:9093
curl.exe -X POST -H "Content-Type: application/json" --data "@test-alert.json" http://localhost:9093/api/v2/alerts
kubectl -n monitoring logs deployment/notifier --tail=20
```

## Betrieb, Updates und Backups

Das Web-Frontend (statische Dateien) läuft fest mit zwei Replikaten (`replicas: 2`). API und WAF haben kein `replicas`-Feld: Ihre Replikatzahl verwaltet allein je ein HPA, CPU-basiert (Ziel 65 % des Requests) zwischen zwei und acht Replikaten. Ressourcenrequests und -limits sind für jeden Container gesetzt. PDBs für Web, API und WAF schützen gegen gleichzeitige freiwillige Ausfälle, ersetzen jedoch keine Ausfallsicherheit bei zu wenigen Nodes. API und WAF warten vor dem Beenden 10 s (`preStop`), damit beim Herunterskalieren und bei Updates keine laufenden Requests verloren gehen.

Weil API und WAF kein `replicas`-Feld haben, ändert ein erneutes `kubectl apply` ihre aktuelle Replikatzahl nicht; der HPA skaliert unter Last ungestört weiter. Bei einer Neuinstallation startet das Deployment zunächst mit einem Pod, der HPA erhöht innerhalb von etwa 15 s auf zwei. **Einmalig auf einem Cluster, auf dem die alten Manifeste (mit `replicas: 2`) bereits angewendet wurden:** vor dem nächsten `apply` die gespeicherte Konfiguration aktualisieren, sonst entfernt `kubectl apply` das Feld und setzt die Deployments kurzzeitig auf einen Pod:

```powershell
kubectl apply set-last-applied -f k8s/app/03-backend.yaml
kubectl apply set-last-applied -f k8s/security/waf.yaml
kubectl apply -R -f k8s/
```

Image-Update und Rollback der API:

```powershell
kubectl -n zendo set image deployment/api api=ghcr.io/halildt44/zendo-api:1.0.1
kubectl -n zendo rollout status deployment/api --timeout=300s
kubectl -n zendo rollout history deployment/api
kubectl -n zendo rollout undo deployment/api
kubectl -n zendo rollout status deployment/api
```

RollingUpdate verwendet maxUnavailable=0, maxSurge=1, minReadySeconds=5, eine 10-s-Drainphase und 75 s Terminierungsfrist. Uvicorn wartet bis 45 s auf laufende Requests. Kein DB-Migrationsschritt darf die vorherige Version inkompatibel machen. Null verlorene Requests ist als Testziel unter realer Last zu prüfen, keine Garantie bei Netzwerkausfällen oder Kill -9.

Backups laufen alle 6 Stunden als CronJob mit pg_dump -Fc, atomarem Umbenennen und 7 Tagen Aufbewahrung auf dem Backup-PVC. DB-Daten und Backups sind nicht im Image. Restore in eine leere Testdatenbank mit `pg_restore --clean --if-exists --no-owner`; Beispiel im Backup-Pod mit gemountetem Secret: `PGPASSWORD=$(cat /run/secrets/db_password) pg_restore -h db -U zendo -d zendo --clean --if-exists /backups/DATEI.dump`. Vor Restore API stoppen und vorhandene Daten sichern. Backups sind lokal zum Cluster; gegen kompletten Node-/Clusterverlust auf getrennten Storage exportieren.

## Last-, Ausfall- und Sicherheitstests

Integrationstest: `python tests/integration.py https://zendo.local` (lokal mit :8443). Zeigt `zendo.local` in der hosts-Datei nicht auf 127.0.0.1 (z. B. ohne Admin-Rechte), vorher `$env:ZENDO_RESOLVE_LOCAL='1'` setzen; das Skript löst `zendo.local` dann selbst auf 127.0.0.1 auf. Für curl: `--resolve zendo.local:8443:127.0.0.1`, für den Browser: Edge/Chrome mit `--host-resolver-rules="MAP zendo.local 127.0.0.1, MAP grafana.zendo.local 127.0.0.1"` starten. Er schreibt normale Dateneingänge, erhält vorhandene Workspace-Inhalte und prüft Konflikte, 10 parallele 5-MiB-Requests und echte PDF-Antworten mit Mindestlaufzeit.

Mit Docker: `./scripts/load-matrix.ps1 -BaseUrl https://zendo.local`. Die großen Bodies werden von einem speichersparenden Python-Streaming-Generator gesendet, die übrigen Fälle mit k6. Die Matrix deckt alle Web-/Daten-Endpunkte aus der Bewertung ab: 10/0 s, 100/1 s, 1000/5 s, Web zusätzlich 1000/1 s und 1000/min für 10 min. Große Bodies sind jeweils 5 MiB; der strenge Test verlangt HTTP 200 auch bei 1000 Requests (damit zugleich strenger als der Fall, der 429 erlaubt). Rohdaten stehen unter artifacts/load. Host, Netzwerk und Lastgenerator müssen >5 GiB pro großem Test übertragen können; Timeouts und Ressourcen entsprechend auf Basis von Messungen dimensionieren.

> **Wichtig vor den 1000 × 5-MiB-Tests:** Ohne diesen Schritt können die zwei Standard-WAF-Pods beim Kaltstart an ihr Speicherlimit stoßen.

Für den strengen 1000 × 5-MiB-Test zuerst `kubectl apply -f infrastructure/high-load.yaml` ausführen und acht bereite WAF-Pods abwarten (`kubectl -n zendo rollout status deployment/waf`). HPA reagiert nicht innerhalb eines 5-Sekunden-Bursts; ohne vorbereitete Kapazität kann der Kaltstart die WAF-Speicherlimits überschreiten. Nach dem Test die normalen HPA-Grenzen wiederherstellen: `kubectl -n zendo patch hpa waf -p '{\"spec\":{\"minReplicas\":2}}'` (der HPA skaliert dann schrittweise herunter; alternativ `kubectl apply -f k8s/security/waf.yaml`, das den HPA wieder auf 2–8 setzt, ohne die laufenden Pods sofort zu kürzen). Das binäre, ausschließlich gehashte Ingestion-Format wird auf `/api/submissions` von der WAF nur anhand der Header geprüft; Request-Body-Prüfung ist dort zur Streaming-Unterstützung gezielt deaktiviert. Die vollständigen CRS-Inhaltsregeln bleiben auf Workspace, Berichten und übrigen Routen aktiv.

Lokale vollständige Matrix ohne Windows-Portforward als zusätzlichen Engpass:

```powershell
python scripts/load_docker.py --base-url https://zendo.local --network k3d-zendo-validation --loadbalancer k3d-zendo-validation-serverlb
```

Für lokale Lasttests muss die Verbindungsgrenze des k3d-Loadbalancers auf 8192 angehoben sein (Befehl unter „1. Images bereitstellen“). `infrastructure/traefik-k3s.yaml` konfiguriert 300-s-Timeouts für große Uploads. Bei eigenen k3s-Clustern vorab mit dem Betriebsteam abstimmen und per `kubectl apply -f infrastructure/traefik-k3s.yaml` anwenden; bestehende Traefik HelmChartConfig-Werte zusammenführen. Dies ist eine clusterweite Infrastrukturkonfiguration, kein App-Deployment.

Automatisierter Skalierungsvergleich im lokalen Testcluster: `python scripts/scale_test.py`. Er verwendet 16 virtuelle Nutzer über 30 Sekunden, vier gleichzeitige Berichte pro Pod und wertet erfolgreiche Berichte separat von kontrollierten 429-Antworten aus. Währenddessen keine zusätzlichen Großlasttests starten.

Manuelle Variante:

```powershell
kubectl -n zendo delete hpa api
kubectl -n zendo scale deployment/api --replicas=1
kubectl -n zendo rollout status deployment/api
k6 run -e BASE_URL=https://zendo.local -e MODE=report -e VUS=16 -e OUTPUT=artifacts/report-1.json tests/load/load.js
kubectl -n zendo scale deployment/api --replicas=3
kubectl -n zendo rollout status deployment/api
k6 run -e BASE_URL=https://zendo.local -e MODE=report -e VUS=16 -e OUTPUT=artifacts/report-3.json tests/load/load.js
```

Der belastbare Vergleich verwendet `tests/load/report_scale.js`, nicht den einmaligen Burst. Gemessene Ergebnisse (1 vs. 3 Replikate) stehen in docs/PRUEFUNG.md (14.11.2026); am 29.11. nicht erneut gemessen.

Ausfall-, Rolling-Update- und Betriebsskripte liegen unter `tests/availability/` (`resilience.py`, `rolling_update.py`, `operations.py`). Für Ausfalltests während Dauerlast einen Web-Pod löschen; API bzw. DB separat auf 0 skalieren, Health/Frontend/Alerts prüfen und danach auf API=2 / DB=1 zurücksetzen. Persistenz: Aufgabe anlegen, DB-Pod löschen, Aufgabe nach Wiederanlauf erneut abrufen. WAF: `curl.exe -k "https://zendo.local/?q=<script>alert(1)</script>"` muss blockiert werden. NetworkPolicy: DB-Verbindung aus einem nicht berechtigten Test-Pod muss scheitern; von API/Backup muss sie funktionieren. Ingress-TLS überprüfen. Kritische Scans: `./scripts/scan.ps1`, Ergebnisse in artifacts/scans; Exitcode ungleich 0 verlangt Behebung/erneute Prüfung. Der Scan umfasst die eigenen Images; das Fremd-Image der WAF (OWASP) meldete am 29.11. eine kritische libxml2-Lücke ohne verfügbaren Fix, die erst mit einem neuen Upstream-Image behoben werden kann.

Die Images laufen Non-Root; die eigenen App-Container und Monitoring verwenden read-only Root-Filesystem, temporäre tmp-Volumes und entfernte Capabilities. WAF ist eine dokumentierte Ausnahme zum read-only Root-Filesystem, weil das offizielle Image Konfiguration beim Start schreibt. In Kubernetes blockieren NetworkPolicies direkte DB-Zugriffe sowie unnötige App-Egress-Verbindungen. Geheimnisse werden als Dateien gemountet und stehen nicht als Klartext-Umgebungsvariablen in docker inspect/ConfigMaps. Kubernetes-Secrets sind ohne zusätzliche Cluster-Verschlüsselung lediglich base64-kodiert; RBAC und Secret-Encryption liegen beim Clusterbetrieb.

## Abgabe und Nachweise

[Bewertungskriterien mit Selbstprüfung](docs/bewertungskriterien.md) · [Anforderungsmatrix](docs/ANFORDERUNGEN.md) · [Aktuelle Testergebnisse 29.11.2026](docs/testergebnisse.md) · [Historische Prüfergebnisse 14.11.2026](docs/PRUEFUNG.md)

Quellen: [Kubernetes Probes](https://kubernetes.io/docs/concepts/workloads/pods/probes/), [Rolling Updates](https://kubernetes.io/docs/tasks/run-application/update-deployment-rolling/), [Prometheus Konfiguration](https://prometheus.io/docs/prometheus/latest/configuration/configuration/), [Alertmanager](https://prometheus.io/docs/alerting/latest/configuration/), [OWASP CRS Container](https://github.com/coreruleset/modsecurity-crs-docker).
