# Mainline 1.31.x statt stable-alpine: stable lieferte am 29.11.2026 nginx 1.30.6 mit vier
# kritischen CVEs (behoben erst in 1.30.7, noch kein Image verfügbar). Siehe docs/testergebnisse.md.
FROM nginxinc/nginx-unprivileged:1.31-alpine

USER root
# Sicherheitsupdates des Basisimages einspielen (u. a. brotli, nginx); ohne diese Zeile meldet Trivy CRITICAL.
RUN apk upgrade --no-cache
USER 101

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY index.html styles.css app.js /usr/share/nginx/html/

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -q -O /dev/null http://127.0.0.1:8080/ready || exit 1
