#!/usr/bin/env bash
# Lanciato ogni 30 minuti da jack-aggiorna.timer: se su GitHub c'e' una versione
# nuova la scarica, aggiorna i componenti solo se servono, e riavvia Jack.
set -euo pipefail
cd /opt/jack
export PATH="$HOME/.local/bin:$PATH"

git fetch -q origin main
[ "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)" ] && exit 0

PRIMA=$(git rev-parse HEAD)
git reset -q --hard origin/main   # .env e dati_locali/ non sono nel repo: restano intatti
if ! git diff --quiet "$PRIMA" HEAD -- requirements.txt; then
  uv pip install -q --python .venv/bin/python --require-hashes -r requirements.txt
fi
sudo systemctl restart jack.service
echo "Jack aggiornato a $(git rev-parse --short HEAD)"
