"""Un accesso gia' chiuso non torna buono se il database non risponde proprio mentre lo si controlla (app/dispositivi.py, app/users.py).
- Di un account gia' visto vale l'ultima risposta nota: chi e' dentro resta dentro.
- Di uno di cui non si sa ancora niente (server appena ripartito) non si decide: «riprova», mai «entra».
Uso: python tests/test_accessi_database_fermo.py"""
import os
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", BREVO_API_KEY="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="", NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="")
from fastapi.testclient import TestClient

from app import auth, dispositivi, main, preferenze, users

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra), flush=True)
    ok &= bool(c)


def riparte():
    """Un server appena acceso: di nessuno si ricorda niente."""
    dispositivi._revocati.clear()
    dispositivi._chiuse.clear()
    users._BLOCCATI.clear()
    dispositivi._eliminati[:] = [0.0, set()]


letture = {"n": 0, "ferme": ()}
vere = (preferenze.interni, users.ottieni_utente)


def zoppa(vera):
    def leggi(username):
        letture["n"] += 1
        if letture["ferme"] == "tutte" or letture["n"] in letture["ferme"]:
            raise ConnectionError("il database non risponde")
        return vera(username)
    return leggi


preferenze.interni, users.ottieni_utente = zoppa(vere[0]), zoppa(vere[1])


def col_database(ferme, cosa):
    """Le letture del database con quel numero (o tutte) non riescono."""
    letture.update(n=0, ferme=ferme)
    try:
        return cosa()
    except ConnectionError:
        return "riprova"
    finally:
        letture.update(ferme=())


def scade():
    """Un minuto dopo: le risposte ricordate vanno rilette, ma si sanno ancora."""
    for cache in (dispositivi._revocati, dispositivi._chiuse, users._BLOCCATI):
        for chi, voce in list(cache.items()):
            cache[chi] = (-1.0, *voce[1:])
    dispositivi._eliminati[0] = min(dispositivi._eliminati[0], 0.001)


for nome in ("rosa", "dino", "ugo"):
    users.registra(nome, f"{nome}@esempio.it", "password-123", confermata=True)
fuori = main.app
sito = TestClient(fuori, raise_server_exceptions=False)
mia = lambda gettone: auth.read_session(gettone)
chi = lambda gettone: sito.get("/api/whoami", headers={"cookie": f"{auth.COOKIE_NAME}={gettone}"})

# ---------------------------------------------------------------- «Esci da tutti»: il cookie di prima
rubato, sid = auth.create_session_token("rosa", "d-rubato"), dispositivi.nuovo_id()
ver((mia(rubato) or {}).get("u") == "rosa" and chi(rubato).status_code == 200, "prima di «Esci da tutti» quell'accesso vale")
dispositivi.chiudi_tutte("rosa", sid, "d-mio")
buono = auth.create_session_token("rosa", sid)
riparte()
ver(mia(rubato) is None and (mia(buono) or {}).get("u") == "rosa", "dopo, vale solo quello nuovo")
esiti = []
for quale in (1, 2, 3, 4, 5, 6):
    riparte()
    esiti.append(col_database((quale,), lambda: mia(rubato)))
ver(all(e in (None, "riprova") for e in esiti) and "riprova" in esiti, "server appena acceso e una lettura che non riesce: l'accesso chiuso non torna buono", esiti)
riparte()
ver(col_database("tutte", lambda: mia(rubato)) == "riprova", "e nemmeno col database tutto fermo")
riparte()
r = col_database("tutte", lambda: chi(rubato))
ver(r.status_code == 500 and "rosa" not in r.text, "la pagina dice di riprovare, senza dire altro", (r.status_code, r.text[:80]))

# ---------------------------------------------------------------- chi e' dentro resta dentro
riparte()
ver((mia(buono) or {}).get("u") == "rosa", "accesso buono, database acceso")
scade()
ver((col_database("tutte", lambda: mia(buono)) or {}) != "riprova" and col_database("tutte", lambda: mia(buono)).get("u") == "rosa",
    "poi il database si ferma: chi era dentro resta dentro")
ver(col_database("tutte", lambda: mia(rubato)) is None, "e chi era fuori resta fuori")

# ---------------------------------------------------------------- un dispositivo solo, un account sospeso, uno eliminato
di_dino = auth.create_session_token("dino", "d-dino")
dispositivi.rimuovi("dino", "d-dino")
esiti = []
for quale in (1, 2, 3, 4):
    riparte()
    esiti.append(col_database((quale,), lambda: mia(di_dino)))
ver(all(e in (None, "riprova") for e in esiti), "un dispositivo scollegato: lo stesso", esiti)
di_ugo = auth.create_session_token("ugo", "d-ugo")
users.imposta_stato("ugo", "bloccato")
esiti = []
for quale in (1, 2, 3, 4):
    riparte()
    esiti.append(col_database((quale,), lambda: mia(di_ugo)))
ver(all(e in (None, "riprova") for e in esiti), "un account sospeso: lo stesso", esiti)
riparte()
ver(col_database("tutte", lambda: users.bloccato_da_poco("ugo")) is False, "le pagine pubbliche invece si vedono anche col database fermo")
dispositivi.segna_eliminato("vecchio-nome")
di_prima = auth.create_session_token("vecchio-nome", "d-1")
esiti = []
for quale in (1, 2, 3, 4):
    riparte()
    esiti.append(col_database((quale,), lambda: mia(di_prima)))
ver(all(e in (None, "riprova") for e in esiti), "un account eliminato: lo stesso", esiti)

preferenze.interni, users.ottieni_utente = vere
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
