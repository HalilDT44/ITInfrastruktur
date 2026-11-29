# Bewertungskriterien für die Demo-Anwendung

Ziel der Belegarbeit ist die Entwicklung einer IT-Infrastruktur, welche verlässlich auf hohe Auslastung und Ausfälle reagieren kann bzw. Probleme zuverlässig erkennt.

> Stand der Selbstprüfung: 29.11.2026, geprüft gegen den aktuellen Aufbau (`k8s/app/`, `k8s/monitoring/`, `k8s/backup/`, `k8s/security/`). `[x]` heißt umgesetzt und belegt. Laufzeitnachweise stammen aus der erneuten Abnahme am 29.11.2026 mit dem neuen Aufbau in einem lokalen k3d-Cluster (siehe `docs/testergebnisse.md`, `docs/evidence/2026-11-29/`). Offline-Prüfung: `python tests/validate_manifests.py` (PASS). `[ ]` heißt noch offen, Grund steht dahinter.

## Anforderungen

- [ ] Alle notwendigen Dateien, `Dockerfiles`, Kubernetes-Konfigurationen, Container-Images sind in der Abgabe enthalten oder in zugänglichen Repositories (bspw. `ghcr`) verfügabr. — *offen: Dateien sind vollständig im Repository; die Images `zendo-web:1.0.0`/`zendo-api:1.0.1` müssen noch nach ghcr gepusht, auf Public gestellt und in den Manifesten eingetragen werden (README, „Kubernetes starten“ → „1. Images bereitstellen“).*
- [x] Eine Kurzdokumentation als `README.md`-Datei beschreibt wie Anwendung bedient wird (1 Punkt)
- Die Infrastruktur kann wie in der `README.md` beschrieben auf dem Kubernetes-Cluster der Projektgruppe gestartet werden (4 Punkte)
    - [x] Wenn Schritte zur Initialisierung notwendig sind (bspw. Datenbank-Tabellen anlegen o.ä.) werden diese automatisch ausgeführt
    - [ ] Die Webanwendund kann über die in der `README.md` angegebene URL aufgerufen werden. — *lokal erfüllt (https://zendo.local:8443); auf dem Gruppencluster erst nach Image-Push, Secrets und DNS-Eintrag für `zendo.local` prüfbar.*
    - [x] Die Webanwendund besitzt einen in der `README.md` angegebene Endpunkt an den Daten gesendet werden (bspw. ein API-Call oder Form-Submit).
    - [x] Es existiert eine **URL** mit welcher der Health-Status der Anwendung überprüft werden kann.
- [x] Persistente Daten sind in Kubernetes Volumes abgelegt und bleiben nach Neustart der Infrasturktur erhalten. (1 Punkt)
- Kubernetes-Ressourcen (6 Punkte)
    - [x] Alle Services verwenden **Deployments** und keine manuell erstellten Pods (bzw. StatefulSets für Datenbanken)
    - [x] Ressourcen-Requests und -Limits (`resources.requests` / `resources.limits`)
          sind für **jeden** Container konfiguriert und sinnvoll dimensioniert.
    - [x] Alle Ressourcen verwenden ein konsistentes **Labeling-Schema**
          (z. B. `app`, `tier`, `version`), das in Selektoren, Services
          und NetworkPolicies durchgängig verwendet wird. — *am 29.11. für Grafana-Ingress und -NetworkPolicy nachgezogen; `validate_manifests.py` prüft das Schema für alle 64 Ressourcen.*
    - [x] Die Infrastruktur ist vollständig **deklarativ reproduzierbar**:
          Ein einzelnes `kubectl apply -f .` (oder ein dokumentiertes Skript)
          startet den gesamten Stack aus den abgegebenen YAML-Dateien. — *`kubectl apply -R -f k8s/` nach einmaligem Anlegen der Secrets (README, „Kubernetes starten“, Schritte 2–3).*
    - [x] Konfiguration ist korrekt externalisiert:
          Anwendungskonfiguration in **ConfigMaps**,
          sensible Daten in **Secrets** – nicht hart kodiert in Dockerfiles
          oder Deployment-Manifesten.
    - [x] Die Anwendung läuft in einem eigenen **Namespace**,
          getrennt von kube-system und ggf. einem separaten Monitoring-Namespace.
- Lasttests (12 Punkte)
    - Der Web-Endpunkt zum Anzeigen der Webseite funktioniert:
        - [x] für 10 parallele Anfragen (0 Sekunden Ramp-up).
        - [x] für 100 parallele Anfragen (1 Sekunde Ramp-up).
        - [x] für 1000 parallele Anfragen (5 Sekunden Ramp-up). — *lokal mit angehobener Verbindungsgrenze des k3d-Loadbalancers (README); mit der Standardgrenze 1024 scheiterten 18 % am Loadbalancer, nicht an der Anwendung.*
        - [x] für 1000 parallele Anfragen (1 Sekunde Ramp-up).
        - [x] für 1000 Anfragen pro Minuten über 10 Minuten. — *10001/10001, auch mit WAF-Scale-Down 8 → 2 während des Laufs. Ein erster Lauf während eines Scale-Downs hatte 19 Fehler; behoben durch `preStop`-Hook in `k8s/security/waf.yaml` (Details in `docs/testergebnisse.md`).*
    - Der Daten verarbeitende Web-Endpunkt funktioniert:
        - [x] für 10 parallele Anfragen (0 Sekunden Ramp-up, normale Requests).
        - [x] für 100 parallele Anfragen (1 Sekunde Ramp-up, normale Requests).
        - [x] für 1000 parallele Anfragen (5 Sekunden Ramp-up, normale Requests). — *wie oben: lokal mit angehobener k3d-Loadbalancer-Grenze.*
        - [x] für 10 parallele Anfragen (0 Sekunden Ramp-up, 5 MB Request Body).
        - [x] für 100 parallele Anfragen (1 Sekunde Ramp-up, 5 MB Request Body).
        - [x] für 1000 parallele Anfragen (5 Sekunden Ramp-up, 5 MB Request Body, Requests dürfen bspw. mit HTTP 429 abgewiesen werden). — *1000/1000 korrekt, keine Abweisung, ohne `infrastructure/high-load.yaml`; der HPA skalierte die WAF auf 8 Replikate.*
        - [x] für 1000 parallele Anfragen (5 Sekunden Ramp-up, 5 MB Request Body, Requests werden ordnungsgemäß beantwortet). — *1000/1000 korrekt (SHA-256 geprüft). Lief direkt nach dem vorherigen Fall mit bereits hochskalierter WAF; für einen kalten Start vorab `infrastructure/high-load.yaml` anwenden.*
- Verfügbarkeit (8 Punkte)  
    - [x] Der Ausfall eines Webservers für das Frontend beeinflusst nicht die Verfügbarkeit der Anwendung.
    - [x] Der Ausfall des Backend wird im Monitoring angezeigt.
    - [x] Bei Ausfall des Backend zeigt das Frontend eine passende Fehlermeldung. — *Banner „Datenbank oder Backend nicht verfügbar. Bitte erneut versuchen.“ mit „Erneut versuchen“-Button; Health 502, Webseite weiter 200 (`docs/evidence/frontend-api-down.png`, `2026-11-29/resilience.json`).*
    - [x] Der Ausfall des Datenbank wird im Monitoring angezeigt.
    - [x] Bei Ausfall der Datenbank zeigt das Frontend eine passende Fehlermeldung. — *gleiches Banner; Health 503, Webseite weiter 200; nach Wiederanlauf „Mit Server verbunden“, Daten erhalten (`docs/evidence/frontend-db-down.png`, `frontend-api-up.png`).*
    - [x] Bei Überlastung einzelner Dienste skaliert der Dienst horizontal (Scale-Out). — *WAF 2 → 8, API bis 4 Replikate während der Lasttests (Cluster-Events, `docs/testergebnisse.md`).*
    - [x] Ein **Rolling Update** des Backend-Deployments (Image-Wechsel) ist ohne Downtime möglich – kein Request geht während des Updates verloren.
    - [x] Ein **Rollback** auf die vorherige Version ist dokumentiert und funktioniert (`kubectl rollout undo` oder äquivalentes Vorgehen).
- Monitoring (7 Punkte)
    - [x] Die Monitoring-Komponenten (Prometheus, Grafana) laufen **als Kubernetes-Deployments im Cluster** – nicht extern.
    - [x] Liveness- **und** Readiness-Probes sind für alle Services konfiguriert
          und unterscheiden sich inhaltlich
          (z. B. Readiness prüft DB-Verbindung, Liveness nur den Prozess).
    - [x] Die Services besitzen geeignete Abhängigkeiten um eine geordnete Start-Reihenfolge sicherzustellen.
    - [x] Stürzt ein Container unerwartet ab wird dies erkannt und angezeigt. — *Alarm `ContainerRestart` am 29.11. zugestellt (`docs/evidence/2026-11-29/notifications.log`).*
    - [x] Stürzt ein Container unerwartet ab wird dieser automatisch neu gestartet. — *API/DB stürzten beim ersten Start mit leerem Secret ab und wurden von Kubernetes neu gestartet.*
    - [x] Überwachungslimits für die Container sind konfiguriert.
    - [x] Benachrichtigungen werden versendet bei überschreiten von Überwachungslimits. — *Zustellung an den internen Notifier belegt (`BackendUnavailable`, `DatabaseUnavailable`, `ContainerRestart`, `PodNotReady` in `docs/evidence/2026-11-29/notifications.log`); ein externer Empfänger wird bei Bedarf in `k8s/monitoring/alerting.yaml` unter `webhook_configs` ergänzt.*
- Security (7 Punkte)
    - [x] Dienste sind sinnvoll in verschiedenen Netzen isoliert.
    - [x] Kommunikation mit Endpunkten erfolgt SSL-Verschlüsselt (selbst-signiertes Zertifikat ist ausreichend).
    - [x] Passwörter und sonstige Geheimnisse sind nicht in `docker inspect` oder `kubectl get configmap` sichtbar sondern mit **Secrets** oder verschlüsselten `.env`-Dateien umgesetzt.
    - [x] Es sind keine unnötigen Ports exponiert.
    - [x] Zusätzliche Maßnahmen wie **Read Only**-Dateisysteme oder Capabilities wurden implementiert oder ausprobiert und dokumentiert.
    - [x] Die Netzwerkisolation ist über **NetworkPolicies** umgesetzt (nicht nur durch Weglassen von Service-Definitionen).
    - [x] Container laufen als **Non-Root-User** (`runAsNonRoot: true` oder `USER` im Dockerfile).
- Sonstiges (4 Punkte)
    - [x] Die Infrastruktur enthält eine Web-Application-Firewall (WAF)
    - [x] Für die eigenen erstellen Docker-Images wurde ein Sicherheitsscan durchgeführt und dokumentiert. — *Trivy über `scripts/scan.ps1` am 29.11.2026 (`docs/evidence/2026-11-29/scan-web.json`, `scan-api.json`).*
    - [x] Der Sicherheitsscan findet keine kritischen Schwachstellen. — *0 kritisch in Web und API. Der erste Scan fand 5 kritische Befunde im Web-Image (verlorenes `apk upgrade`, nginx 1.30.6); behoben durch `apk upgrade` und Basisimage `nginx-unprivileged:1.31-alpine` (Details in `docs/testergebnisse.md`). Vor der Abgabe erneut scannen.*
    - [x] Ein automatisiertes Datenbank-Backup für die Datenbank ist eingerichtet.
