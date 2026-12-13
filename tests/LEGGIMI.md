# Test di Jack

Scritti per l'ambiente Linux di sviluppo (percorsi come `/home/user/jack-ai`, `/tmp/...`); servono `.venv` di Jack e
Playwright (`NODE_PATH=$(npm root -g) node test_xxx.js`). Se cambi cartella, correggi i percorsi in cima ai file.

**Server finti** (avviali in background con `.venv/bin/python tests/<nome>.py`):
- `server_stub.py` (8124), `server_stub_b.py` (8125), `server_stub_pc.py` (8126, cartella `/tmp/jackpc`): Jack con un'AI finta.
- `fake_or.py` (8130): finto OpenRouter con streaming SSE; `server_stream.py` (8131) è Jack collegato a lui.
- `server_lan.py` (8132): Jack in ascolto sulla rete come con «Usa Jack dal telefono».

**Regola importante:** riavvia il server prima di ogni test UI (le password e le chat restano tra un test e l'altro).

| Test | Server | Cosa prova |
|---|---|---|
| test_fase_a.py / _ui.js | 8124 | progetti, fissate, PIN |
| test_fase_b.py / _ui.js | 8125 | impostazioni |
| test_ui_pulizia.js | 8125 | interfaccia minimale |
| test_pc.py, test_pc_api.py, test_pc_ui.js | 8126 | controllo del PC |
| test_aggiorna.py, test_diag.py, test_app_jack.py | — | aggiornamento automatico, finestra |
| test_stream.py, test_stream_ui.js, test_nuove_ui.js, test_esporta_ui.js | 8130+8131 | streaming, Stop, ripiego modelli, strumenti, suggerimenti, esporta |
| test_telefono.py, test_telefono_ui.js | 8132 | telefono, blocco login, intestazioni |
| test_strumenti.py | — | calcolatrice (anche tentativi di abuso), data/ora, meteo simulato |

**Da aggiornare (13/12/2026):** `test_pc.py` e `test_pc_api.py` si aspettano ancora le regole di prima (file riservati vietati, conferma per ogni modifica): ora i file si aprono con i valori nascosti e in automatico si chiede solo per le azioni delicate.
