#!/usr/bin/env bash
# ============================================================
# Bosim Baraka — Ubuntu 22.04/24.04/26.04 serverga bir buyruq bilan o'rnatish
#
#   curl -fsSL https://raw.githubusercontent.com/Erkinovich-fx/BosimBaraka/main/deploy/install.sh -o install.sh
#   sudo bash install.sh bosimbaraka.uz siz@pochta.uz
#
# Nima qiladi: Python, nginx, SSL (Let's Encrypt), systemd xizmati, firewall, kunlik zaxira.
# Qayta ishga tushirish xavfsiz (idempotent).
# ============================================================
set -euo pipefail

DOMAIN="${1:-}"
EMAIL="${2:-}"
REPO="${REPO:-https://github.com/Erkinovich-fx/BosimBaraka.git}"
APP_DIR=/opt/bosimbaraka
DATA_DIR=/var/lib/bosimbaraka
ENV_FILE=/etc/bosimbaraka.env
APP_USER=bosim

if [[ -z "$DOMAIN" || -z "$EMAIL" ]]; then
  echo "Ishlatish: sudo bash install.sh <domen> <email>   (masalan: sudo bash install.sh bosimbaraka.uz admin@bosimbaraka.uz)"
  exit 1
fi
[[ $EUID -eq 0 ]] || { echo "root sifatida ishga tushiring (sudo)"; exit 1; }

echo "==> Paketlar"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q python3 git nginx certbot python3-certbot-nginx sqlite3 ufw curl

echo "==> Foydalanuvchi va papkalar"
id -u "$APP_USER" >/dev/null 2>&1 || useradd --system --home "$APP_DIR" --shell /usr/sbin/nologin "$APP_USER"
mkdir -p "$DATA_DIR"
if [[ -d "$APP_DIR/.git" ]]; then
  git -c safe.directory="$APP_DIR" -C "$APP_DIR" pull --ff-only
else
  git clone --depth 1 "$REPO" "$APP_DIR"
fi
chown -R "$APP_USER:$APP_USER" "$APP_DIR" "$DATA_DIR"

echo "==> Sozlamalar ($ENV_FILE)"
if [[ ! -f "$ENV_FILE" ]]; then
  cp "$APP_DIR/.env.example" "$ENV_FILE"
  sed -i "s#^SITE_URL=.*#SITE_URL=https://$DOMAIN#" "$ENV_FILE"
  echo "   Yangi $ENV_FILE yaratildi — kalitlarni to'ldiring: sudo nano $ENV_FILE"
fi
chown root:"$APP_USER" "$ENV_FILE"
chmod 640 "$ENV_FILE"

echo "==> systemd xizmati"
cat > /etc/systemd/system/bosimbaraka.service <<UNIT
[Unit]
Description=Bosim Baraka (chorva bozori)
After=network-online.target
Wants=network-online.target

[Service]
User=$APP_USER
Group=$APP_USER
WorkingDirectory=$APP_DIR
EnvironmentFile=$ENV_FILE
ExecStart=/usr/bin/python3 $APP_DIR/server.py
Restart=always
RestartSec=3
# xavfsizlik
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
ReadWritePaths=$DATA_DIR

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable --now bosimbaraka
systemctl restart bosimbaraka

echo "==> nginx"
cat > /etc/nginx/sites-available/bosimbaraka <<NGINX
server {
    listen 80;
    listen [::]:80;
    server_name $DOMAIN www.$DOMAIN;

    client_max_body_size 40m;
    gzip on;
    gzip_types text/css application/javascript application/json image/svg+xml application/xml;

    # foydalanuvchi rasmlari — to'g'ridan-to'g'ri diskdan
    location /uploads/ {
        alias $DATA_DIR/uploads/;
        expires 1y;
        add_header Cache-Control "public, immutable";
        add_header X-Content-Type-Options nosniff;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_read_timeout 60s;
    }
}
NGINX
ln -sf /etc/nginx/sites-available/bosimbaraka /etc/nginx/sites-enabled/bosimbaraka
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl reload nginx

echo "==> Firewall"
ufw allow OpenSSH >/dev/null
ufw allow 'Nginx Full' >/dev/null
ufw --force enable >/dev/null

echo "==> SSL sertifikat (Let's Encrypt)"
DOMAINS="-d $DOMAIN"
if getent hosts "www.$DOMAIN" >/dev/null; then DOMAINS="$DOMAINS -d www.$DOMAIN"; fi
if certbot --nginx $DOMAINS --non-interactive --agree-tos -m "$EMAIL" --redirect; then
  echo "   SSL tayyor"
else
  echo "   SSL olinmadi: domen DNS'i shu server IP manziliga yo'naltirilganini tekshiring va qayta ishga tushiring."
fi

echo "==> Kunlik zaxira nusxani boshqa papkaga ko'chirish (cron)"
cat > /etc/cron.daily/bosimbaraka-backup <<CRON
#!/bin/sh
# Server ichki zaxira qiladi ($DATA_DIR/backups). Rasmlarni ham arxivlaymiz:
tar -czf $DATA_DIR/backups/uploads-\$(date +%F).tar.gz -C $DATA_DIR uploads 2>/dev/null
find $DATA_DIR/backups -name 'uploads-*.tar.gz' -mtime +7 -delete
CRON
chmod +x /etc/cron.daily/bosimbaraka-backup

sleep 2
if curl -fsS http://127.0.0.1:8000/api/stats >/dev/null; then
  echo
  echo "============================================================"
  echo " Tayyor:  https://$DOMAIN"
  echo " Admin:   https://$DOMAIN/admin"
  echo " Sozlamalar: sudo nano $ENV_FILE  →  sudo systemctl restart bosimbaraka"
  echo " Loglar:  sudo journalctl -u bosimbaraka -f"
  echo " Yangilash: sudo bash $APP_DIR/deploy/update.sh"
  echo "============================================================"
else
  echo "Server javob bermadi. Loglar: journalctl -u bosimbaraka -n 50"
  exit 1
fi
