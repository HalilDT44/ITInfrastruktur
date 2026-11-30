# Bewertungskriterien für die Demo-Anwendung

Ziel der Belegarbeit ist die Entwicklung einer IT-Infrastruktur, welche verlässlich auf hohe Auslastung und Ausfälle reagieren kann bzw. Probleme zuverlässig erkennt.

> Stand der Selbstprüfung: 29.11.2026, geprüft gegen den aktuellen Aufbau (`k8s/app/`, `k8s/monitoring/`, `k8s/backup/`, `k8s/security/`). `[x]` heißt umgesetzt und belegt. Laufzeitnachweise stammen aus der erneuten Abnahme am 29.11.2026 mit dem neuen Aufbau in einem lokalen k3d-Cluster (siehe `docs/testergebnisse.md`, `docs/evidence/2026-11-29/`). Offline-Prüfung: `python tests/validate_manifests.py` (PASS). `[ ]` heißt noch offen, Grund steht dahinter. Am 30.11.2026 wurde der Stack mit den öffentlichen ghcr-Images auf dem Gruppencluster gestartet. **Stand: 51 von 51 Kriterien erfüllt.**

## Anforderungen

- [x] Alle notwendigen Dateien, `Dockerfiles`, Kubernetes-Konfigurationen, Container-Images sind in der Abgabe enthalten oder in zugänglichen Repositories (bspw. `ghcr`) verfügabr. — *Dateien vollständig im Repository; Images öffentlich unter `ghcr.io/halildt44/zendo-web:1.0.0` und `ghcr.io/halildt44/zendo-api:1.0.1` (Package-Sichtbarkeit Public), in `k8s/app/03-backend.yaml`, `k8s/app/04-frontend.yaml` und `k8s/monitoring/alerting.yaml` eingetragen; vom Gruppencluster am 30.11.2026 gezogen.*
- [x] Eine Kurzdokumentation als `README.md`-Datei beschreibt wie Anwendung bedient wird (1 Punkt) — *README: Bedienung, Start mit Docker und Kubernetes, Endpunkte, Monitoring, Betrieb, Tests.*
- Die Infrastruktur kann wie in der `README.md` beschrieben auf dem Kubernetes-Cluster der Projektgruppe gestartet werden (4 Punkte)
    - [x] Wenn Schritte zur Initialisierung notwendig sind (bspw. Datenbank-Tabellen anlegen o.ä.) werden diese automatisch ausgeführt — *Backend legt Tabellen beim Start an (`backend/main.py`, `lifespan`); im frischen Cluster ohne manuellen Schritt belegt.*
    - [x] Die Webanwendund kann über die in der `README.md` angegebene URL aufgerufen werden. — *Gruppencluster: https://zendo.local (30.11.2026); lokal: https://zendo.local:8443.*
    - [x] Die Webanwendund besitzt einen in der `README.md` angegebene Endpunkt an den Daten gesendet werden (bspw. ein API-Call oder Form-Submit). — *`POST /api/submissions`, `PUT /api/workspace`, `POST /api/reports/generate`; im Integrationstest geprüft.*
    - [x] Es existiert eine **URL** mit welcher der Health-Status der Anwendung überprüft werden kann. — *`https://zendo.local/api/health` → `{"status":"ready","database":"up"}`; bei API-/DB-Ausfall 502/503.*
- [x] Persistente Daten sind in Kubernetes Volumes abgelegt und bleiben nach Neustart der Infrasturktur erhalten. (1 Punkt) — *PVC `db-data` (StatefulSet) und `backups`; Workspace nach Löschen von `db-0` unverändert (`2026-11-29/resilience.json`).*
- Kubernetes-Ressourcen (6 Punkte)
    - [x] Alle Services verwenden **Deployments** und keine manuell erstellten Pods (bzw. StatefulSets für Datenbanken) — *Deployments für web, api, waf und Monitoring; StatefulSet `db`; Backup als CronJob.*
    - [x] Ressourcen-Requests und -Limits (`resources.requests` / `resources.limits`)
          sind für **jeden** Container konfiguriert und sinnvoll dimensioniert. — *von `validate_manifests.py` für jeden Container geprüft; unter Last keine OOM-Kills.*
    - [x] Alle Ressourcen verwenden ein konsistentes **Labeling-Schema**
          (z. B. `app`, `tier`, `version`), das in Selektoren, Services
          und NetworkPolicies durchgängig verwendet wird. — *am 29.11. für Grafana-Ingress und -NetworkPolicy nachgezogen; `validate_manifests.py` prüft das Schema für alle 64 Ressourcen.*
    - [x] Die Infrastruktur ist vollständig **deklarativ reproduzierbar**:
          Ein einzelnes `kubectl apply -f .` (oder ein dokumentiertes Skript)
          startet den gesamten Stack aus den abgegebenen YAML-Dateien. — *`kubectl apply -R -f k8s/` nach einmaligem Anlegen der Secrets (README, „Kubernetes starten“, Schritte 2–3); im frischen k3d-Cluster belegt.*
    - [x] Konfiguration ist korrekt externalisiert:
          Anwendungskonfiguration in **ConfigMaps**,
          sensible Daten in **Secrets** – nicht hart kodiert in Dockerfiles
          oder Deployment-Manifesten. — *ConfigMaps `app-config`, `web-config`, `waf-config`, Monitoring-Konfiguration; Passwörter und TLS-Keys in Secrets, im Cluster geprüft: kein Passwort in ConfigMaps oder Env-Variablen.*
    - [x] Die Anwendung läuft in einem eigenen **Namespace**,
          getrennt von kube-system und ggf. einem separaten Monitoring-Namespace. — *`zendo` für die Anwendung, `monitoring` für Prometheus, Grafana, Alertmanager.*
- Lasttests (12 Punkte) — *alle Fälle am 29.11. mit `scripts/load_docker.py`, Rohdaten in `docs/evidence/2026-11-29/load/`*
    - Der Web-Endpunkt zum Anzeigen der Webseite funktioniert:
        - [x] für 10 parallele Anfragen (0 Sekunden Ramp-up). — *10/10, p95 58 ms.*
        - [x] für 100 parallele Anfragen (1 Sekunde Ramp-up). — *100/100, p95 14 ms.*
        - [x] für 1000 parallele Anfragen (5 Sekunden Ramp-up). — *1000/1000, p95 17 ms; lokal mit angehobener Verbindungsgrenze des k3d-Loadbalancers (README); mit der Standardgrenze 1024 scheiterten 18 % am Loadbalancer, nicht an der Anwendung.*
        - [x] für 1000 parallele Anfragen (1 Sekunde Ramp-up). — *1000/1000, p95 1,27 s.*
        - [x] für 1000 Anfragen pro Minuten über 10 Minuten. — *10001/10001, auch mit WAF-Scale-Down 8 → 2 während des Laufs. Ein erster Lauf während eines Scale-Downs hatte 19 Fehler; behoben durch `preStop`-Hook in `k8s/security/waf.yaml` (Details in `docs/testergebnisse.md`).*
    - Der Daten verarbeitende Web-Endpunkt funktioniert:
        - [x] für 10 parallele Anfragen (0 Sekunden Ramp-up, normale Requests). — *10/10.*
        - [x] für 100 parallele Anfragen (1 Sekunde Ramp-up, normale Requests). — *100/100.*
        - [x] für 1000 parallele Anfragen (5 Sekunden Ramp-up, normale Requests). — *1000/1000; wie oben: lokal mit angehobener k3d-Loadbalancer-Grenze.*
        - [x] für 10 parallele Anfragen (0 Sekunden Ramp-up, 5 MB Request Body). — *10/10, SHA-256 geprüft.*
        - [x] für 100 parallele Anfragen (1 Sekunde Ramp-up, 5 MB Request Body). — *100/100, SHA-256 geprüft.*
        - [x] für 1000 parallele Anfragen (5 Sekunden Ramp-up, 5 MB Request Body, Requests dürfen bspw. mit HTTP 429 abgewiesen werden). — *1000/1000 korrekt, keine Abweisung, ohne `infrastructure/high-load.yaml`; der HPA skalierte die WAF auf 8 Replikate.*
        - [x] für 1000 parallele Anfragen (5 Sekunden Ramp-up, 5 MB Request Body, Requests werden ordnungsgemäß beantwortet). — *1000/1000 korrekt (SHA-256 geprüft). Lief direkt nach dem vorherigen Fall mit bereits hochskalierter WAF; für einen kalten Start vorab `infrastructure/high-load.yaml` anwenden.*
- Verfügbarkeit (8 Punkte)  
    - [x] Der Ausfall eines Webservers für das Frontend beeinflusst nicht die Verfügbarkeit der Anwendung. — *Web-Pod während Last gelöscht: 168 Anfragen, 0 Fehler (`2026-11-29/resilience.json`).*
    - [x] Der Ausfall des Backend wird im Monitoring angezeigt. — *Alarm `BackendUnavailable` (firing/resolved) zugestellt (`2026-11-29/notifications.log`).*
    - [x] Bei Ausfall des Backend zeigt das Frontend eine passende Fehlermeldung. — *Banner „Datenbank oder Backend nicht verfügbar. Bitte erneut versuchen.“ mit „Erneut versuchen“-Button; Health 502, Webseite weiter 200 (`docs/evidence/frontend-api-down.png`, `2026-11-29/resilience.json`).*
    - [x] Der Ausfall des Datenbank wird im Monitoring angezeigt. — *Alarm `DatabaseUnavailable` zugestellt (`2026-11-29/notifications.log`).*
    - [x] Bei Ausfall der Datenbank zeigt das Frontend eine passende Fehlermeldung. — *gleiches Banner; Health 503, Webseite weiter 200; nach Wiederanlauf „Mit Server verbunden“, Daten erhalten (`docs/evidence/frontend-db-down.png`, `frontend-api-up.png`).*
    - [x] Bei Überlastung einzelner Dienste skaliert der Dienst horizontal (Scale-Out). — *HPA: WAF 2 → 8, API auf mehr als 4 Replikate während der Lasttests (Cluster-Events, `docs/testergebnisse.md`).*
    - [x] Ein **Rolling Update** des Backend-Deployments (Image-Wechsel) ist ohne Downtime möglich – kein Request geht während des Updates verloren. — *Update 1.0.0 → 1.0.1 unter Last: 92 Anfragen, 0 Fehler (`2026-11-29/rolling-update.json`).*
    - [x] Ein **Rollback** auf die vorherige Version ist dokumentiert und funktioniert (`kubectl rollout undo` oder äquivalentes Vorgehen). — *README „Betrieb, Updates und Backups“; `rollout undo` im selben Test erfolgreich.*
- Monitoring (7 Punkte)
    - [x] Die Monitoring-Komponenten (Prometheus, Grafana) laufen **als Kubernetes-Deployments im Cluster** – nicht extern. — *Deployments `prometheus`, `grafana`, `alertmanager`, `kube-state-metrics`, `notifier` im Namespace `monitoring`.*
    - [x] Liveness- **und** Readiness-Probes sind für alle Services konfiguriert
          und unterscheiden sich inhaltlich
          (z. B. Readiness prüft DB-Verbindung, Liveness nur den Prozess). — *z. B. API: `/api/live` vs. `/api/ready` (DB-Abfrage); `validate_manifests.py` prüft, dass beide existieren und verschieden sind.*
    - [x] Die Services besitzen geeignete Abhängigkeiten um eine geordnete Start-Reihenfolge sicherzustellen. — *API wiederholt den DB-Verbindungsaufbau (60 × 2 s) und wird erst danach ready; Startup-Probe bis 300 s; Web/WAF erhalten nur bereite Pods.*
    - [x] Stürzt ein Container unerwartet ab wird dies erkannt und angezeigt. — *Alarm `ContainerRestart` am 29.11. zugestellt (`docs/evidence/2026-11-29/notifications.log`).*
    - [x] Stürzt ein Container unerwartet ab wird dieser automatisch neu gestartet. — *API/DB stürzten beim ersten Start mit leerem Secret ab und wurden von Kubernetes neu gestartet.*
    - [x] Überwachungslimits für die Container sind konfiguriert. — *Alarmregeln für Verfügbarkeit, Pod-Readiness, Neustarts, Replikate, CPU, RAM, Latenz, 5xx-Rate und Backup (README, Tabelle „Monitoring und Alarmierung“).*
    - [x] Benachrichtigungen werden versendet bei überschreiten von Überwachungslimits. — *Zustellung an den internen Notifier belegt (`BackendUnavailable`, `DatabaseUnavailable`, `ContainerRestart`, `PodNotReady` in `docs/evidence/2026-11-29/notifications.log`); ein externer Empfänger wird bei Bedarf in `k8s/monitoring/alerting.yaml` unter `webhook_configs` ergänzt.*
- Security (7 Punkte)
    - [x] Dienste sind sinnvoll in verschiedenen Netzen isoliert. — *Namespaces `zendo`/`monitoring`, Default-Deny plus 16 NetworkPolicies; DB nur von API und Backup erreichbar.*
    - [x] Kommunikation mit Endpunkten erfolgt SSL-Verschlüsselt (selbst-signiertes Zertifikat ist ausreichend). — *Ingress nur am TLS-EntryPoint (`websecure`), Secrets `zendo-tls`/`grafana-tls`; unverschlüsseltes HTTP liefert 404.*
    - [x] Passwörter und sonstige Geheimnisse sind nicht in `docker inspect` oder `kubectl get configmap` sichtbar sondern mit **Secrets** oder verschlüsselten `.env`-Dateien umgesetzt. — *Secrets als Dateien gemountet (`/run/secrets`); im Cluster geprüft: kein Passwort in ConfigMaps oder Env-Variablen.*
    - [x] Es sind keine unnötigen Ports exponiert. — *alle Services `ClusterIP`; von außen nur der Ingress (443).*
    - [x] Zusätzliche Maßnahmen wie **Read Only**-Dateisysteme oder Capabilities wurden implementiert oder ausprobiert und dokumentiert. — *`readOnlyRootFilesystem`, `capabilities.drop: ALL`, `allowPrivilegeEscalation: false`; dokumentierte Ausnahme: WAF ohne Read-Only-Root (Image schreibt Konfiguration beim Start).*
    - [x] Die Netzwerkisolation ist über **NetworkPolicies** umgesetzt (nicht nur durch Weglassen von Service-Definitionen). — *nicht berechtigter Pod erreicht die DB nicht (`2026-11-29/network-denial-validation.log`).*
    - [x] Container laufen als **Non-Root-User** (`runAsNonRoot: true` oder `USER` im Dockerfile). — *`runAsNonRoot: true` in allen Pods, von `validate_manifests.py` geprüft; `USER` in beiden Dockerfiles.*
- Sonstiges (4 Punkte)
    - [x] Die Infrastruktur enthält eine Web-Application-Firewall (WAF) — *OWASP ModSecurity CRS (`k8s/security/waf.yaml`); XSS-Muster → HTTP 403.*
    - [x] Für die eigenen erstellen Docker-Images wurde ein Sicherheitsscan durchgeführt und dokumentiert. — *Trivy über `scripts/scan.ps1` am 29.11.2026 (`docs/evidence/2026-11-29/scan-web.json`, `scan-api.json`).*
    - [x] Der Sicherheitsscan findet keine kritischen Schwachstellen. — *0 kritisch in Web und API (zuletzt erneut geprüft am 29.11., 21:32). Der erste Scan fand 5 kritische Befunde im Web-Image (verlorenes `apk upgrade`, nginx 1.30.6); behoben durch `apk upgrade` und Basisimage `nginx-unprivileged:1.31-alpine` (Details in `docs/testergebnisse.md`). Vor der Abgabe erneut scannen.*
    - [x] Ein automatisiertes Datenbank-Backup für die Datenbank ist eingerichtet. — *CronJob `backup` alle 6 Stunden (`pg_dump`, 7 Tage Aufbewahrung); Restore in separate DB erfolgreich (`2026-11-29/restore-validation.log`).*
