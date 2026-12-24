#!/usr/bin/env bash
# Installa Jack sul mini PC Linux (Ubuntu) come servizio sempre acceso.
# Si lancia DAL PC con server/pubblica_sul_server.ps1, che copia anche il file .env.
# Rilanciarlo e' sicuro: rifa' solo quello che manca.
set -euo pipefail

CARTELLA=/opt/jack
REPO=https://github.com/lorenzocruciani53-design/jack-ai
UTENTE=$(id -un)
PORTA=8000

echo "== 1/5 Pacchetti di sistema"
sudo apt-get update -qq
# avahi: il mini PC si raggiunge anche come jack-server.local
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq git curl ca-certificates avahi-daemon >/dev/null

echo "== 2/5 Codice di Jack"
if [ ! -d "$CARTELLA/.git" ]; then
  sudo mkdir -p "$CARTELLA"
  sudo chown "$UTENTE:" "$CARTELLA"
  git clone -q "$REPO" "$CARTELLA"
else
  git -C "$CARTELLA" pull -q --ff-only || true
fi
if [ -f "$HOME/jack.env" ]; then
  mv "$HOME/jack.env" "$CARTELLA/.env"
  chmod 600 "$CARTELLA/.env"
fi
[ -f "$CARTELLA/.env" ] || { echo "Manca $CARTELLA/.env: rilancia pubblica_sul_server.ps1 dal PC."; exit 1; }

echo "== 3/5 Python 3.12 e componenti"
export PATH="$HOME/.local/bin:$PATH"
# uv: versione scelta da noi e installatore controllato (e lui controlla il programma che scarica). Per aggiornarlo si cambiano le due righe.
UV=0.14.0
UV_IMPRONTA=1cf969be5fcc047c827961e3d01261692caa370a456a3c422cdb1e8baed247f3
if ! command -v uv >/dev/null; then
  curl -LsSf "https://astral.sh/uv/$UV/install.sh" -o "$HOME/uv-installa.sh"
  echo "$UV_IMPRONTA  $HOME/uv-installa.sh" | sha256sum -c - >/dev/null || { echo "L'installatore di uv non e' quello atteso: mi fermo."; exit 1; }
  sh "$HOME/uv-installa.sh" >/dev/null && rm -f "$HOME/uv-installa.sh"
fi
cd "$CARTELLA"
[ -x .venv/bin/python ] || uv venv -q --python 3.12 .venv
uv pip install -q --python .venv/bin/python --require-hashes -r requirements.txt

echo "== 4/5 Servizio sempre acceso"
sudo tee /etc/systemd/system/jack.service >/dev/null <<EOF
[Unit]
Description=Jack
After=network-online.target
Wants=network-online.target

[Service]
User=$UTENTE
WorkingDirectory=$CARTELLA
ExecStart=$CARTELLA/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port $PORTA --proxy-headers
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

# Aggiornamento automatico: ogni 30 minuti scarica le novita' da GitHub.
sudo tee /etc/systemd/system/jack-aggiorna.service >/dev/null <<EOF
[Unit]
Description=Aggiorna Jack da GitHub

[Service]
Type=oneshot
User=$UTENTE
ExecStart=/bin/bash $CARTELLA/server/aggiorna_server.sh
EOF
sudo tee /etc/systemd/system/jack-aggiorna.timer >/dev/null <<EOF
[Unit]
Description=Aggiorna Jack ogni 30 minuti

[Timer]
OnBootSec=5min
OnUnitActiveSec=30min

[Install]
WantedBy=timers.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable -q --now jack.service jack-aggiorna.timer
sudo systemctl restart jack.service

echo "== 5/5 Controllo"
for _ in $(seq 1 30); do
  if curl -fs -o /dev/null "http://127.0.0.1:$PORTA/"; then
    echo "Jack e' acceso: http://$(hostname -I | awk '{print $1}'):$PORTA  (oppure http://$(hostname).local:$PORTA)"
    exit 0
  fi
  sleep 1
done
echo "Jack non risponde: ecco gli ultimi messaggi"
sudo journalctl -u jack -n 40 --no-pager
exit 1
