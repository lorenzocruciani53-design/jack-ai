# Test di Jack

Scritti per l'ambiente Linux di sviluppo (percorsi come `/home/user/jack-ai`, `/tmp/...`); servono `.venv` di Jack e
Playwright (`NODE_PATH=$(npm root -g) node test_xxx.js`). Se cambi cartella, correggi i percorsi in cima ai file.

**Server finti** (avviali in background con `.venv/bin/python tests/<nome>.py`):
- `server_stub.py` (8124), `server_stub_b.py` (8125): Jack con un'AI finta.
- `fake_or.py` (8130): finto OpenRouter con streaming SSE; `server_stream.py` (8131) è Jack collegato a lui.

**Regola importante:** riavvia il server prima di ogni test UI (le password e le chat restano tra un test e l'altro).

**Mai i dati veri:** ogni test e server finto mette `DATI_LOCALI=""` (o una cartella temporanea) prima di importare `app`. Senza, il file `.env` del PC attiva i dati locali e le prove scrivono in `dati_locali/`, cioè negli account e nelle chat vere.

| Test | Server | Cosa prova |
|---|---|---|
| test_fase_a.py / _ui.js | 8124 | progetti, fissate, PIN |
| test_fase_b.py / _ui.js | 8125 | impostazioni |
| test_ui_pulizia.js | 8125 | interfaccia minimale |
| test_aggiorna.py, test_diag.py, test_app_jack.py | — | aggiornamento automatico, finestra |
| test_stream.py, test_stream_ui.js, test_nuove_ui.js, test_esporta_ui.js | 8130+8131 | streaming, Stop, ripiego modelli, strumenti, suggerimenti, esporta |
| test_strumenti.py | — | calcolatrice (anche tentativi di abuso), data/ora, meteo simulato |


**Prova di carico** (`carico_utenti.py`, non fa parte di `esegui_tutti.py`): quante persone insieme regge Jack con un
processo solo. Database finto con l'attesa di Supabase (30-80 ms a viaggio) e AI finta, porta 8771. Uso:
`python tests/carico_utenti.py --utenti 50,150,300 --cpu 1` (prima vuota le variabili del `.env`). Con `--radice`
prova un'altra copia di Jack, per confrontare prima e dopo una modifica.
