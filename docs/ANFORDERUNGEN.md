# Anforderungsmatrix – alle 50 Bewertungspunkte

Die Originalkriterien sind einzeln zugeordnet. Umsetzung bedeutet nicht bestandene Abnahme. Die Punktgruppen ergeben 1+4+1+6+12+8+7+7+4=50. Die zusätzliche allgemeine Abgabevoraussetzung ist ebenfalls aufgeführt. Planung: Drei-Schichten-Konzept, PDF ≥1 s, beide Diagramme und Monitoring-Konzept stehen im README (Abschnitte „Diagramm 1“, „Diagramm 2“, „Monitoring und Alarmierung“). Ergebnisse der aktuellen Abnahme: [testergebnisse.md](testergebnisse.md).

| Nr. | Originalkriterium | Dateien / Testnachweis |
|---|---|---|
| 1 | Alle notwendigen Dateien, `Dockerfiles`, Kubernetes-Konfigurationen, Container-Images sind in der Abgabe enthalten oder in zugänglichen Repositories (bspw. `ghcr`) verfügabr. | README Bedienung/Installation, Dockerfiles, Compose, `backend/main.py`, `tests/integration.py`; Images öffentlich unter `ghcr.io/halildt44`, Gruppencluster 30.11.2026 |
| 2 | Eine Kurzdokumentation als `README.md`-Datei beschreibt wie Anwendung bedient wird (1 Punkt) | README Bedienung/Installation, Dockerfiles, Compose, `backend/main.py`, `tests/integration.py`; Images öffentlich unter `ghcr.io/halildt44`, Gruppencluster 30.11.2026 |
| 3 | Wenn Schritte zur Initialisierung notwendig sind (bspw. Datenbank-Tabellen anlegen o.ä.) werden diese automatisch ausgeführt | README Bedienung/Installation, Dockerfiles, Compose, `backend/main.py`, `tests/integration.py`; Images öffentlich unter `ghcr.io/halildt44`, Gruppencluster 30.11.2026 |
| 4 | Die Webanwendund kann über die in der `README.md` angegebene URL aufgerufen werden. | README Bedienung/Installation, Dockerfiles, Compose, `backend/main.py`, `tests/integration.py`; Images öffentlich unter `ghcr.io/halildt44`, Gruppencluster 30.11.2026 |
| 5 | Die Webanwendund besitzt einen in der `README.md` angegebene Endpunkt an den Daten gesendet werden (bspw. ein API-Call oder Form-Submit). | README Bedienung/Installation, Dockerfiles, Compose, `backend/main.py`, `tests/integration.py`; Images öffentlich unter `ghcr.io/halildt44`, Gruppencluster 30.11.2026 |
| 6 | Es existiert eine **URL** mit welcher der Health-Status der Anwendung überprüft werden kann. | README Bedienung/Installation, Dockerfiles, Compose, `backend/main.py`, `tests/integration.py`; Images öffentlich unter `ghcr.io/halildt44`, Gruppencluster 30.11.2026 |
| 7 | Persistente Daten sind in Kubernetes Volumes abgelegt und bleiben nach Neustart der Infrasturktur erhalten. (1 Punkt) | README Bedienung/Installation, Dockerfiles, Compose, `backend/main.py`, `tests/integration.py`; Images öffentlich unter `ghcr.io/halildt44`, Gruppencluster 30.11.2026 |
| 8 | Alle Services verwenden **Deployments** und keine manuell erstellten Pods (bzw. StatefulSets für Datenbanken) | `k8s/app/`, `tests/validate_manifests.py`, README Installation |
| 9 | Ressourcen-Requests und -Limits (`resources.requests` / `resources.limits`) sind für jeden Container konfiguriert und sinnvoll dimensioniert. | `k8s/app/`, `tests/validate_manifests.py`, README Installation |
| 10 | Alle Ressourcen verwenden ein konsistentes **Labeling-Schema** durchgängig in Selektoren, Services und NetworkPolicies. | `k8s/app/`, `tests/validate_manifests.py`, README Installation |
| 11 | Die Infrastruktur ist vollständig **deklarativ reproduzierbar**: | `k8s/app/`, `tests/validate_manifests.py`, README Installation |
| 12 | Konfiguration ist korrekt externalisiert: | `k8s/app/`, `tests/validate_manifests.py`, README Installation |
| 13 | Die Anwendung läuft in einem eigenen **Namespace**, | `k8s/app/`, `tests/validate_manifests.py`, README Installation |
| 14 | für 10 parallele Anfragen (0 Sekunden Ramp-up). | `tests/load/`, `scripts/load_docker.py`, `docs/testergebnisse.md` (Abschnitt „Lasttests“); Fall 1 |
| 15 | für 100 parallele Anfragen (1 Sekunde Ramp-up). | `tests/load/`, `scripts/load_docker.py`, `docs/testergebnisse.md` (Abschnitt „Lasttests“); Fall 2 |
| 16 | für 1000 parallele Anfragen (5 Sekunden Ramp-up). | `tests/load/`, `scripts/load_docker.py`, `docs/testergebnisse.md` (Abschnitt „Lasttests“); Fall 3 |
| 17 | für 1000 parallele Anfragen (1 Sekunde Ramp-up). | `tests/load/`, `scripts/load_docker.py`, `docs/testergebnisse.md` (Abschnitt „Lasttests“); Fall 4 |
| 18 | für 1000 Anfragen pro Minuten über 10 Minuten. | `tests/load/`, `scripts/load_docker.py`, `docs/testergebnisse.md` (Abschnitt „Lasttests“); Fall 5 |
| 19 | für 10 parallele Anfragen (0 Sekunden Ramp-up, normale Requests). | `tests/load/`, `scripts/load_docker.py`, `docs/testergebnisse.md` (Abschnitt „Lasttests“); Fall 6 |
| 20 | für 100 parallele Anfragen (1 Sekunde Ramp-up, normale Requests). | `tests/load/`, `scripts/load_docker.py`, `docs/testergebnisse.md` (Abschnitt „Lasttests“); Fall 7 |
| 21 | für 1000 parallele Anfragen (5 Sekunden Ramp-up, normale Requests). | `tests/load/`, `scripts/load_docker.py`, `docs/testergebnisse.md` (Abschnitt „Lasttests“); Fall 8 |
| 22 | für 10 parallele Anfragen (0 Sekunden Ramp-up, 5 MB Request Body). | `tests/load/`, `scripts/load_docker.py`, `docs/testergebnisse.md` (Abschnitt „Lasttests“); Fall 9 |
| 23 | für 100 parallele Anfragen (1 Sekunde Ramp-up, 5 MB Request Body). | `tests/load/`, `scripts/load_docker.py`, `docs/testergebnisse.md` (Abschnitt „Lasttests“); Fall 10 |
| 24 | für 1000 parallele Anfragen (5 Sekunden Ramp-up, 5 MB Request Body, Requests dürfen bspw. mit HTTP 429 abgewiesen werden). | `tests/load/`, `scripts/load_docker.py`, `docs/testergebnisse.md` (Abschnitt „Lasttests“); Fall 11 |
| 25 | für 1000 parallele Anfragen (5 Sekunden Ramp-up, 5 MB Request Body, Requests werden ordnungsgemäß beantwortet). | `tests/load/`, `scripts/load_docker.py`, `docs/testergebnisse.md` (Abschnitt „Lasttests“); Fall 12 |
| 26 | Der Ausfall eines Webservers für das Frontend beeinflusst nicht die Verfügbarkeit der Anwendung. | `k8s/app/03-backend.yaml`, `04-frontend.yaml`, `07-hpa.yaml`, `tests/availability/`, `frontend/app.js` |
| 27 | Der Ausfall des Backend wird im Monitoring angezeigt. | `k8s/app/03-backend.yaml`, `04-frontend.yaml`, `07-hpa.yaml`, `tests/availability/`, `frontend/app.js` |
| 28 | Bei Ausfall des Backend zeigt das Frontend eine passende Fehlermeldung. | `k8s/app/03-backend.yaml`, `04-frontend.yaml`, `07-hpa.yaml`, `tests/availability/`, `frontend/app.js` |
| 29 | Der Ausfall des Datenbank wird im Monitoring angezeigt. | `k8s/app/03-backend.yaml`, `04-frontend.yaml`, `07-hpa.yaml`, `tests/availability/`, `frontend/app.js` |
| 30 | Bei Ausfall der Datenbank zeigt das Frontend eine passende Fehlermeldung. | `k8s/app/03-backend.yaml`, `04-frontend.yaml`, `07-hpa.yaml`, `tests/availability/`, `frontend/app.js` |
| 31 | Bei Überlastung einzelner Dienste skaliert der Dienst horizontal (Scale-Out). | `k8s/app/03-backend.yaml`, `04-frontend.yaml`, `07-hpa.yaml`, `tests/availability/`, `frontend/app.js` |
| 32 | Ein **Rolling Update** des Backend-Deployments (Image-Wechsel) ist ohne Downtime möglich – kein Request geht während des Updates verloren. | `k8s/app/03-backend.yaml`, `04-frontend.yaml`, `07-hpa.yaml`, `tests/availability/`, `frontend/app.js` |
| 33 | Ein **Rollback** auf die vorherige Version ist dokumentiert und funktioniert (`kubectl rollout undo` oder äquivalentes Vorgehen). | `k8s/app/03-backend.yaml`, `04-frontend.yaml`, `07-hpa.yaml`, `tests/availability/`, `frontend/app.js` |
| 34 | Die Monitoring-Komponenten (Prometheus, Grafana) laufen **als Kubernetes-Deployments im Cluster** – nicht extern. | `k8s/monitoring/`, README „Monitoring und Alarmierung“, Probes in App-/Security-YAMLs |
| 35 | Liveness- **und** Readiness-Probes sind für alle Services konfiguriert | `k8s/monitoring/`, README „Monitoring und Alarmierung“, Probes in App-/Security-YAMLs |
| 36 | Die Services besitzen geeignete Abhängigkeiten um eine geordnete Start-Reihenfolge sicherzustellen. | `k8s/monitoring/`, README „Monitoring und Alarmierung“, Probes in App-/Security-YAMLs |
| 37 | Stürzt ein Container unerwartet ab wird dies erkannt und angezeigt. | `k8s/monitoring/`, README „Monitoring und Alarmierung“, Probes in App-/Security-YAMLs |
| 38 | Stürzt ein Container unerwartet ab wird dieser automatisch neu gestartet. | `k8s/monitoring/`, README „Monitoring und Alarmierung“, Probes in App-/Security-YAMLs |
| 39 | Überwachungslimits für die Container sind konfiguriert. | `k8s/monitoring/`, README „Monitoring und Alarmierung“, Probes in App-/Security-YAMLs |
| 40 | Benachrichtigungen werden versendet bei überschreiten von Überwachungslimits. | `k8s/monitoring/`, README „Monitoring und Alarmierung“, Probes in App-/Security-YAMLs |
| 41 | Dienste sind sinnvoll in verschiedenen Netzen isoliert. | `k8s/app/06-networkpolicy.yaml`, `05-ingress.yaml`, SecurityContexts und Secret-Volumes; `tests/availability/operations.py` |
| 42 | Kommunikation mit Endpunkten erfolgt SSL-Verschlüsselt (selbst-signiertes Zertifikat ist ausreichend). | `k8s/app/06-networkpolicy.yaml`, `05-ingress.yaml`, SecurityContexts und Secret-Volumes; `tests/availability/operations.py` |
| 43 | Passwörter und sonstige Geheimnisse sind nicht in `docker inspect` oder `kubectl get configmap` sichtbar sondern mit **Secrets** oder verschlüsselten `.env`-Dateien umgesetzt. | `k8s/app/06-networkpolicy.yaml`, `05-ingress.yaml`, SecurityContexts und Secret-Volumes; `tests/availability/operations.py` |
| 44 | Es sind keine unnötigen Ports exponiert. | `k8s/app/06-networkpolicy.yaml`, `05-ingress.yaml`, SecurityContexts und Secret-Volumes; `tests/availability/operations.py` |
| 45 | Zusätzliche Maßnahmen wie **Read Only**-Dateisysteme oder Capabilities wurden implementiert oder ausprobiert und dokumentiert. | `k8s/app/06-networkpolicy.yaml`, `05-ingress.yaml`, SecurityContexts und Secret-Volumes; `tests/availability/operations.py` |
| 46 | Die Netzwerkisolation ist über **NetworkPolicies** umgesetzt (nicht nur durch Weglassen von Service-Definitionen). | `k8s/app/06-networkpolicy.yaml`, `05-ingress.yaml`, SecurityContexts und Secret-Volumes; `tests/availability/operations.py` |
| 47 | Container laufen als **Non-Root-User** (`runAsNonRoot: true` oder `USER` im Dockerfile). | `k8s/app/06-networkpolicy.yaml`, `05-ingress.yaml`, SecurityContexts und Secret-Volumes; `tests/availability/operations.py` |
| 48 | Die Infrastruktur enthält eine Web-Application-Firewall (WAF) | `k8s/security/waf.yaml`, `k8s/backup/backup.yaml`, Scanbefehle README und Restore-Test `tests/availability/operations.py` |
| 49 | Für die eigenen erstellen Docker-Images wurde ein Sicherheitsscan durchgeführt und dokumentiert. | `k8s/security/waf.yaml`, `k8s/backup/backup.yaml`, Scanbefehle README und Restore-Test `tests/availability/operations.py` |
| 50 | Der Sicherheitsscan findet keine kritischen Schwachstellen. | `k8s/security/waf.yaml`, `k8s/backup/backup.yaml`, Scanbefehle README und Restore-Test `tests/availability/operations.py` |
| 51 | Ein automatisiertes Datenbank-Backup für die Datenbank ist eingerichtet. | `k8s/security/waf.yaml`, `k8s/backup/backup.yaml`, Scanbefehle README und Restore-Test `tests/availability/operations.py` |

Die zwölf Lastfälle werden getrennt ausgeführt. Fall 11 erlaubt kontrolliertes 429, Fall 12 verlangt korrekte 200-Antworten mit passender Länge und SHA-256. Der PDF-Skalierungsvergleich ist zusätzlich, nicht Ersatz eines Pflichtfalls.

Aktueller Stand (29.11.2026, neuer Aufbau, lokaler k3d-Cluster): Deklarativer Start mit `kubectl apply -R -f k8s/`, Integrationstest, WAF, NetworkPolicy-Sperre, Backup/Restore, Alarmempfang, Ausfall- und Rolling-Update-Tests sowie alle zwölf Lastfälle sind lokal nachgewiesen, einschließlich beider 1000×5-MiB-Fälle (je 1000/1000 korrekt, SHA-256 geprüft). Voraussetzung für die 1000er-Fälle im lokalen k3d ist die angehobene Verbindungsgrenze des Loadbalancers (README). Details, Bedingungen und offene Befunde: [testergebnisse.md](testergebnisse.md). Image-Scans: 0 Critical in Web und API (29.11.2026, nach Behebung einer Regression im Web-Image). Die Images liegen öffentlich unter `ghcr.io/halildt44`; der Stack lief am 30.11.2026 auf dem Gruppencluster. Historische Ergebnisse bleiben unter `PRUEFUNG.md` und `evidence/` erhalten.
