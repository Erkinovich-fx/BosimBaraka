#!/usr/bin/env bash
# Bosim Baraka — GitHub'dagi oxirgi versiyaga yangilash:  sudo bash /opt/bosimbaraka/deploy/update.sh
set -euo pipefail
APP_DIR=/opt/bosimbaraka
DATA_DIR=/var/lib/bosimbaraka
# yangilashdan oldin bazaning zaxira nusxasi
sqlite3 "$DATA_DIR/bosim.db" ".backup '$DATA_DIR/backups/pre-update-$(date +%F-%H%M).db'" 2>/dev/null || true
git -c safe.directory="$APP_DIR" -C "$APP_DIR" pull --ff-only
chown -R bosim:bosim "$APP_DIR"
systemctl restart bosimbaraka
sleep 2
curl -fsS http://127.0.0.1:8000/api/stats >/dev/null && echo "Yangilandi va ishlayapti." || { echo "Xato! journalctl -u bosimbaraka -n 50"; exit 1; }
