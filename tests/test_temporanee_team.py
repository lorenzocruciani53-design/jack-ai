"""Le chat private con Jack nel Team (app/team.py, app/temporanee.py): ognuno la sua, il titolare la spegne ma non la legge.

Un Jack vero con i dati in una cartella di prova e un modello finto: niente AI, niente Supabase."""
import os
import pathlib
import sys
import tempfile

_ENV = pathlib.Path(__file__).resolve().parents[1] / ".env"
if _ENV.exists():
    for _riga in _ENV.read_text(encoding="utf-8").splitlines():
        if "=" in _riga and not _riga.lstrip().startswith("#"):
            os.environ[_riga.split("=", 1)[0].strip()] = ""
DATI = pathlib.Path(tempfile.mkdtemp(prefix="jack_tmp_team_"))
os.environ.update(DATI_LOCALI="1", DATI_LOCALI_DIR=str(DATI), SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="",
                  GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="",
                  ANTHROPIC_API_KEY="", MISTRAL_API_KEY="", OPENAI_API_KEY="", XAI_API_KEY="", BREVO_API_KEY="",
                  JACK_SENZA_CORNICE="1", SECRET_KEY="t")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import io  # noqa: E402
import json  # noqa: E402
import socket  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import uuid  # noqa: E402
import zipfile  # noqa: E402

import httpx  # noqa: E402
import uvicorn  # noqa: E402

from app import ai_router, auth, config, piani, push, team, team_jack, team_schede, temporanee, users  # noqa: E402
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702
from app.main import app as sito  # noqa: E402

assert not config.SUPABASE_URL, "le prove non devono mai toccare il database vero"
ok = True


def chk(nome, vero, extra=""):
    global ok
    print(("OK   " if vero else "FAIL ") + nome, "" if vero else extra, flush=True)
    ok &= bool(vero)


SEGRETA, CLIENTE = "zirfolanda", "Verdolini Marmi"
VISTI = []


async def modello_finto(messages, model, tools=None, **k):
    VISTI.append({"testo": json.dumps(messages, ensure_ascii=False, default=str), "strumenti": {t["function"]["name"] for t in tools or []}})
    ai_router._evento("testo", f"Va bene, {SEGRETA}.")
    return {"choices": [{"message": {"content": f"Va bene, {SEGRETA}."}}]}


ai_router._chiama_con_riserve = modello_finto
push.manda = lambda *a, **k: 1
CAPO, LEI = "capo_team", "lei_team"
for u in (CAPO, LEI):
    users.registra(u, f"{u}@esempio.it", "Prova-" + uuid.uuid4().hex, confermata=True)
T = team.crea(CAPO, "Prova", "azienda", "elettricisti")
team._aggiungi_membro(T["id"], LEI, "dipendente")
r = team_jack.esegui("team_schede", {"azione": "aggiungi", "modulo": "clienti", "scheda": "clienti", "valori": {"nome": CLIENTE}}, CAPO)
chk("un cliente nel Team", CLIENTE in str(team_schede.scelte_rif(LEI, "clienti.clienti")), r)

with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    PORTA = s.getsockname()[1]
threading.Thread(target=uvicorn.Server(uvicorn.Config(sito, host="127.0.0.1", port=PORTA, log_level="error", access_log=False)).run, daemon=True).start()
B = f"http://127.0.0.1:{PORTA}"
for _ in range(200):
    try:
        if httpx.get(B + "/salute", timeout=1).status_code < 500:
            break
    except httpx.HTTPError:
        time.sleep(0.05)
capo, lei = (httpx.Client(base_url=B, cookies={auth.COOKIE_NAME: auth.create_session_token(u)}, timeout=60) for u in (CAPO, LEI))


def chiedi(chi, testo, conv=None):
    """Quello che arriva all'AI in una chat temporanea nuova."""
    VISTI.clear()
    conv = conv or "tmp-" + uuid.uuid4().hex
    r = chi.post("/api/chat", data={"message": testo, "conversation_id": conv, "temporanea": "{}"},
                 files=[("storia", ("storia.json", b"[]", "application/json"))])
    return r.status_code, "".join(v["testo"] for v in VISTI), {n for v in VISTI for n in v["strumenti"]}, conv


DOMANDA = f"Dimmi che cosa sappiamo del cliente {CLIENTE} e preparami due idee, {SEGRETA}"
stato, testo, strumenti, conv = chiedi(lei, DOMANDA)
chk("acceso: Jack ha gli strumenti del Team", stato == 200 and strumenti & team_jack.NOMI, (stato, strumenti))
chk("la voce c'e' tra le chat", lei.get("/api/team/chat").json()["jack_in_privato"] is True)

# il titolare non la trova da nessuna parte
visto = "".join(capo.get(u).text for u in ("/api/team", "/api/team/chat", "/api/team/chat/tutti", "/api/team/chat/bacheca", "/api/team/oggi",
                                           "/api/team/resoconto", "/api/team/storico", "/api/conversations"))
chk("il titolare non la legge", SEGRETA not in visto)
chk("nemmeno col suo numero", SEGRETA not in capo.get(f"/api/conversations/{conv}/messages").text and SEGRETA not in capo.get(f"/api/team/chat/{conv}").text)
z = zipfile.ZipFile(io.BytesIO(capo.get("/api/team/esporta").content))
chk("nemmeno esportando tutto il Team", z.namelist() and not any(SEGRETA.encode() in z.read(n) for n in z.namelist()))
temporanee.dimentica(LEI, conv)
chk("e sul disco non resta niente", not [f.name for f in DATI.rglob("*") if f.is_file() and SEGRETA.encode() in f.read_bytes()])

# spenta
chk("un dipendente non la puo' cambiare", lei.post("/api/team", json={"azione": "impostazioni", "impostazioni": {"jack_in_privato": False}}).status_code >= 400
    and team.jack_in_privato(team.di(LEI)))
r = capo.post("/api/team", json={"azione": "impostazioni", "impostazioni": {"jack_in_privato": False}})
chk("il titolare la spegne", r.status_code == 200 and r.json()["team"]["impostazioni"]["jack_in_privato"] is False, r.text[:300])
chk("la voce sparisce", lei.get("/api/team/chat").json()["jack_in_privato"] is False)
stato, testo, strumenti, _ = chiedi(lei, "Quali clienti abbiamo nel Team? Elencameli tutti")
chk("spenta: niente strumenti del Team", stato == 200 and not strumenti & team_jack.NOMI, strumenti & team_jack.NOMI)
chk("spenta: niente dati del Team", CLIENTE not in testo and "Team «Prova»" not in testo, testo[-1500:])
chk("spenta: Jack sa spiegare perche'", "l'ha scelto chi lo gestisce" in testo or not testo)
gettone = temporanee.ADESSO.set({"chat": "tmp-x"})
chk("spenta: nemmeno se l'AI chiama lo strumento lo stesso", "non è in un Team" in team_jack.esegui("team_schede", {"azione": "leggi", "modulo": "clienti", "scheda": "clienti"}, LEI))
chk("il piano della persona non cambia", team.di(LEI) is not None and piani.ammette(LEI, "jack_code") == piani.ammette(CAPO, "jack_code"))
temporanee.ADESSO.reset(gettone)
chk("nelle chat normali il Team c'e' sempre", team_jack.per_jack(LEI) != "")
capo.post("/api/team", json={"azione": "impostazioni", "impostazioni": {"jack_in_privato": True}})
chk("riaccesa, torna", bool(chiedi(lei, DOMANDA)[2] & team_jack.NOMI))

print("TUTTO OK" if ok else "CI SONO ERRORI", flush=True)
os._exit(0 if ok else 1)
