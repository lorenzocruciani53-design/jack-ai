"""Jack Code, sessione temporanea, in un Chrome vero: si apre dalla casella «Temporanea», lavora su una copia, «Applica» e «Butta via».
Il progetto e' online (nessun PC) e il modello e' finto."""
import asyncio
import os
import pathlib
import sys

for _n in ("SUPABASE_URL", "SUPABASE_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "GOOGLE_API_KEY", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN",
           "OPENROUTER_API_KEY", "ANTHROPIC_API_KEY", "MISTRAL_API_KEY", "OPENAI_API_KEY", "XAI_API_KEY", "BREVO_API_KEY", "RENDER_EXTERNAL_URL"):
    os.environ[_n] = ""
_ENV = pathlib.Path(__file__).resolve().parents[1] / ".env"
if _ENV.exists():
    for _r in _ENV.read_text(encoding="utf-8").splitlines():
        if "=" in _r and not _r.lstrip().startswith("#"):
            os.environ[_r.split("=", 1)[0].strip()] = ""
os.environ.update(DATI_LOCALI="", JACK_SENZA_CORNICE="1", SECRET_KEY="t")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import base64  # noqa: E402
import json  # noqa: E402
import socket  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import uuid  # noqa: E402

import pilota  # noqa: E402

if not pilota.si_puo():
    print("SALTATA: qui non c'e' un browser")
    sys.exit(0)
import httpx  # noqa: E402
import uvicorn  # noqa: E402

from app import codice, collegamento_pc, piani, ai_router, auth, config, preferenze, storage, temporanee, users  # noqa: E402
from app.main import app as sito  # noqa: E402

assert not config.SUPABASE_URL
ok = True


def chk(nome, vero, extra=""):
    global ok
    print(("OK   " if vero else "FAIL ") + nome, "" if vero else extra, flush=True)
    ok &= bool(vero)


SEGRETA = "zirfolanda"
VISTI = []


async def modello_finto(messages, model, tools=None, **k):
    VISTI.append(json.dumps(messages, ensure_ascii=False, default=str))
    testo = f"Capito: {SEGRETA} numero {len(VISTI)}."
    if "piano piano" in VISTI[-1][-400:]:
        await asyncio.sleep(3)
    ai_router._evento("testo", testo)
    return {"choices": [{"message": {"content": testo}}]}


ai_router._chiama_con_riserve = modello_finto
U = "prova_code_pagina"
users.registra(U, "prova_code_pagina@esempio.it", "Prova-" + uuid.uuid4().hex, confermata=True)
storage_normale = storage.crea_conversazione(U)["id"]
storage.salva_messaggio(storage_normale, "user", "Parliamo della gita a Bosa")
storage.salva_messaggio(storage_normale, "assistant", "Volentieri: quando parti?")
storage.aggiorna_titolo_automatico(storage_normale, "Gita a Bosa")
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
FOTO = os.environ.get("FOTO_TEMPORANEE")
PRONTA = "typeof statoAccount !== 'undefined' && statoAccount.username && window.JackTemporanee"
RISPOSTE = "document.querySelectorAll('#messaggi > .riga.jack .azioni-risposta').length"


def nel_server(parola=SEGRETA):
    b = storage._ottieni_backend()
    return parola in json.dumps([getattr(b, "_messaggi", {}), getattr(b, "_conversazioni", {})], default=str)


piani.ammette = lambda *a, **k: True
_base = storage.crea_progetto(U, "Sito", "", "codice")["id"]
from app import rotte_conversazioni  # noqa: E402

rotte_conversazioni._segna_codice(U, _base)
codice.scrivi(U, _base, "index.html", "vero")
VERA = storage.crea_conversazione(U, _base)["id"]
storage.salva_messaggio(VERA, "user", "Facciamo un sito")
storage.salva_messaggio(VERA, "assistant", "Eccolo")
storage.aggiorna_titolo_automatico(VERA, "Sito della trattoria")
# Nella pagina ce ne sono altri, dentro finestre chiuse: quello che si vede, con quella scritta.
OK_FINESTRA = "[...document.querySelectorAll('.btn-confermo')].find((x) => x.offsetParent && x.textContent.trim() === '%s')"


def copie():
    return preferenze.interni(U).get(collegamento_pc.TEMPORANEE) or {}


async def main():
    async with pilota.Browser() as b:
        s = await b.scheda()
        await s.apri(B + "/code", {auth.COOKIE_NAME: auth.create_session_token(U)}, 1.0, PRONTA)
        await s.valuta("for (const x of document.querySelectorAll('dialog')) x.remove(); document.querySelectorAll('.novita,.overlay-conferma').forEach((x) => x.remove())")

        async def foto(nome):
            if FOTO:
                await asyncio.sleep(0.5)
                r = await s.manda("Page.captureScreenshot", format="png")
                pathlib.Path(FOTO, nome + ".png").write_bytes(base64.b64decode(r["data"]))

        async def scrivi(testo):
            prima = len(VISTI)
            await s.valuta(f"inviaMessaggio({json.dumps(testo)}, []); 1")
            return await s.finche("!inviandoOra && document.querySelectorAll('#messaggi > .riga').length && [...document.querySelectorAll('#messaggi > .riga')].at(-1).querySelector('.azioni-risposta')", 25) and len(VISTI) > prima

        CHIP = "[...document.querySelectorAll('.code-chip')].find((x) => x.textContent.includes('Temporanea'))"
        chk("la casella «Temporanea» c'e' nella schermata iniziale", await s.finche(f"!!{CHIP}"))
        await s.valuta(f"{CHIP}.click()")
        chk("si accende", await s.finche(f"{CHIP}.getAttribute('aria-pressed') === 'true'"))
        await foto("code-1-home")

        chk("il pulsante c'e' anche accanto a «Nuova sessione»", await s.valuta("!document.getElementById('btn-temporanea-menu').hidden"))

        # su una copia del progetto aperto
        await s.valuta(f"apriConversazione('{VERA}'); 1")
        await s.finche(f"conversazioneAttivaId === '{VERA}' && document.querySelectorAll('#messaggi > .riga').length === 2")
        await s.valuta("JackTemporanee.nuova(); 1")
        chk("dalla sessione aperta nasce la sua copia", await s.finche("JackTemporanee.e(conversazioneAttivaId)", 15) and len(copie()) == 1, copie())
        pid = next(iter(copie()), "")
        chk("con gli stessi file", codice.tutti(U, pid) == {"index.html": "vero"})
        await foto("code-2-vuota")
        chk("Jack risponde", await scrivi(f"Cambia il titolo in {SEGRETA}"))
        chk("e sa di lavorare su una copia", "COPIA del progetto" in VISTI[-1])
        chk("la chat non sta nel database", not nel_server())
        chk("sta tra le temporanee del menu", await s.finche("!!document.querySelector('.sezione-lista.temporanee [data-id]')"))
        chk("il progetto della copia non compare come un altro", "Sito" in str(await s.valuta("document.getElementById('lista-conversazioni')?.innerText || document.getElementById('sidebar').innerText"))
            and await s.valuta("(document.getElementById('sidebar').innerText.match(/^Sito$/gm) || []).length") <= 1)
        await foto("code-3-scritta")
        codice.scrivi(U, pid, "index.html", "dalla copia")
        VOCE = "[...document.querySelectorAll('.menu-contestuale button, .menu button, [role=menuitem], .tmp-menu button')].find((x) => x.textContent.trim() === '%s')"
        await s.valuta("document.getElementById('pill-temporanea').click()")
        chk("nel menu ci sono Applica e Butta via", await s.finche(f"{VOCE % 'Applica al progetto'} && {VOCE % 'Butta via'}"), await s.valuta("document.body.innerText.slice(-500)"))
        await foto("code-4-menu")
        await s.valuta(f"{VOCE % 'Applica al progetto'}.click()")
        chk("prima di applicare dice quali file", await s.finche("document.querySelector('.overlay-conferma, .finestra-app, dialog')?.innerText.includes('index.html')"), await s.valuta("document.body.innerText.slice(-600)"))
        await foto("code-4-applica")
        chk("e intanto non ha toccato niente", codice.leggi(U, _base, "index.html") == "vero")
        await s.valuta(OK_FINESTRA % "Applica" + ".click()")
        chk("ricevuta", await s.finche("document.body.innerText.includes('1 file cambiato nel progetto')", 15), await s.valuta("document.body.innerText.slice(-600)"))
        chk("con la copia cancellata", await s.valuta("document.body.innerText.includes('La copia del progetto')"))
        await foto("code-5-ricevuta")
        chk("il progetto vero e' cambiato, la copia non c'e' piu'", codice.leggi(U, _base, "index.html") == "dalla copia" and not copie())

        # butta via
        await s.apri(B + f"/code?c={VERA}", None, 1.0, PRONTA)
        await s.finche(f"conversazioneAttivaId === '{VERA}'")
        await s.valuta("JackTemporanee.nuova(); 1")
        await s.finche("JackTemporanee.e(conversazioneAttivaId)", 15)
        await scrivi("Rovina tutto")
        codice.scrivi(U, next(iter(copie())), "index.html", "rovinato")
        await s.valuta("JackTemporanee.chiudi(conversazioneAttivaId); 1")
        chk("prima di buttare chiede", await s.finche("document.body.innerText.includes('Butto via tutto?')"))
        await s.valuta(OK_FINESTRA % "Butta via" + ".click()")
        for _ in range(40):
            if not copie():
                break
            await asyncio.sleep(0.25)
        chk("buttata: il progetto resta com'era", not copie() and codice.leggi(U, _base, "index.html") == "dalla copia", copie())
        chk("nessun errore nella pagina", not s.errori and not await s.fermati(), [s.errori, await s.fermati()])


asyncio.run(main())
print("TUTTO OK" if ok else "CI SONO ERRORI", flush=True)
os._exit(0 if ok else 1)
