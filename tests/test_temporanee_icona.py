"""L'icona della chat temporanea (static/temporanee.js): si vede solo dove la chat deve ancora cominciare.

Iniziata una conversazione normale non c'e' piu', dal primo messaggio e senza lampi; da una temporanea ancora vuota si torna a una normale
premendola di nuovo o con «Nuova chat»; in Jack Code c'e' solo la casella «Temporanea». Su telefono e su computer."""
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

from app import ai_router, auth, config, preferenze, storage, temporanee, users  # noqa: E402
import in_prova; in_prova.account_registrati()  # chi si registra qui ha ancora la prova di Plus in corso  # noqa: E402,E702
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
U = "prova_icona"
users.registra(U, "prova_icona@esempio.it", "Prova-" + uuid.uuid4().hex, confermata=True)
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


VEDE = "(() => { const b = document.getElementById('btn-temporanea'); return !!b && b.getClientRects().length > 0 && getComputedStyle(b).visibility !== 'hidden'; })()"
# Conta i fotogrammi in cui si vede l'icona mentre sotto c'e' una conversazione.
SPIA = """window.__lampi = 0; window.__quadri = 0; (function giro() { window.__quadri++;
  if (document.querySelector('#messaggi > .riga') && %s) window.__lampi++; requestAnimationFrame(giro); })(); 1""" % VEDE
ULTIMA = "[...document.querySelectorAll('#messaggi > .riga')].at(-1)?.querySelector('.azioni-risposta')"
E_TMP = "JackTemporanee.e(conversazioneAttivaId)"
PULITA = "for (const x of document.querySelectorAll('dialog, .novita, .overlay-conferma')) x.remove(); 1"


async def giro(b, dove, largo, alto, telefono):
    s = await b.scheda()
    await s.manda("Emulation.setDeviceMetricsOverride", width=largo, height=alto, deviceScaleFactor=1, mobile=telefono)
    d = dove + ": "

    async def foto(nome):
        if FOTO:
            await asyncio.sleep(0.4)
            r = await s.manda("Page.captureScreenshot", format="png")
            pathlib.Path(FOTO, f"icona-{dove}-{nome}.png").write_bytes(base64.b64decode(r["data"]))

    async def scrivi(testo):
        await s.valuta(f"inviaMessaggio({json.dumps(testo)}, []); 1")
        return await s.finche(f"!inviandoOra && {ULTIMA}", 25)

    await s.apri(B + "/chat", {auth.COOKIE_NAME: auth.create_session_token(U)}, 1.0, PRONTA)
    await s.valuta(PULITA)
    if not telefono:
        await s.valuta("document.querySelector('.sidebar').classList.contains('chiusa') || document.getElementById('btn-chiudi-sidebar')?.click() || document.querySelector('.sidebar').classList.add('chiusa'); 1")
    await s.valuta(SPIA)
    await s.valuta("nuovaConversazione(null); 1")  # Jack si apre sull'ultima chat
    chk(d + "chat nuova e vuota: l'icona c'e'", await s.finche(VEDE))
    await foto("1-vuota")
    chk(d + "il primo messaggio la toglie", await scrivi("Ciao, come va?") and not await s.valuta(VEDE))
    await foto("2-iniziata")
    await s.valuta("nuovaConversazione(null); 1")
    chk(d + "in una chat nuova torna", await s.finche(VEDE))
    await s.valuta(f"apriConversazione('{storage_normale}'); 1")
    chk(d + "aprendo una chat di prima non c'e'", await s.finche("document.querySelectorAll('#messaggi > .riga').length > 1") and not await s.valuta(VEDE))
    await s.valuta("document.getElementById('btn-allega').click()")
    chk(d + "nel «+» resta la parentesi privata", await s.valuta("!document.getElementById('piu-parentesi').hidden"))
    await s.valuta("document.getElementById('btn-allega').click(); nuovaConversazione(null); 1")
    await s.finche(VEDE)
    await s.valuta("document.getElementById('btn-temporanea').click()")
    chk(d + "premuta: chat temporanea, e l'icona resta accesa", await s.finche(f"{E_TMP} && {VEDE} && document.getElementById('btn-temporanea').getAttribute('aria-pressed') === 'true'"))
    await foto("3-temporanea-vuota")
    await s.valuta("document.getElementById('btn-temporanea').click()")
    chk(d + "premuta di nuovo: si torna a una chat normale", await s.finche(f"!{E_TMP} && !document.body.classList.contains('in-temporanea') && document.getElementById('btn-temporanea').getAttribute('aria-pressed') === 'false'"))
    chk(d + "e di quella vuota non resta niente", await s.finche("[...JackTemporanee.voci.values()].every((v) => v.messaggi.length)"))
    await foto("4-tornata")
    # Con la rete lenta la chat normale di un attimo prima sta ancora nascendo: «Nuova chat», premuto da una temporanea, non faceva niente.
    await s.valuta("window.__rete = window.fetch; window.fetch = (u, o) => /conversations$/.test(u) && o?.method === 'POST' ? new Promise((r) => setTimeout(r, 2500)).then(() => __rete(u, o)) : __rete(u, o); 1")
    for resta in (E_TMP, f"!{E_TMP}", E_TMP):
        await s.valuta("document.getElementById('btn-temporanea').click()")
        await s.finche(resta)
    await s.valuta("nuovaConversazione(null); 1")
    chk(d + "con la rete lenta «Nuova chat» riporta subito a una normale", await s.finche(f"!{E_TMP} && !document.body.classList.contains('in-temporanea')", 1.5))
    await s.valuta("window.fetch = __rete; 1")
    await s.finche("!chatNascente && !!conversazioneAttivaId")
    await s.valuta("document.getElementById('btn-temporanea').click()")
    await s.finche(E_TMP)
    await s.valuta("nuovaConversazione(null); 1")
    chk(d + "anche «Nuova chat» riporta a una normale", await s.finche(f"!{E_TMP} && !document.body.classList.contains('in-temporanea')"))
    await s.valuta("document.getElementById('btn-temporanea').click()")
    await s.finche(E_TMP)
    chk(d + "in una temporanea iniziata resta solo quanto manca", await scrivi("Una cosa privata") and not await s.valuta(VEDE)
        and await s.valuta("document.getElementById('pill-temporanea').getClientRects().length > 0"))
    # Scritto subito dopo averla aperta: «Rigenera» stava sopra alla risposta.
    chk(d + "i pulsanti stanno sotto alla risposta, tutti in fila", await s.valuta("[...document.querySelectorAll('#messaggi > .riga.jack')].at(-1).querySelectorAll('.azioni-risposta').length === 1"))
    await foto("5-temporanea-iniziata")
    await s.valuta("nuovaConversazione(null); 1")
    chk(d + "da li' «Nuova chat» e' normale", await s.finche(f"!{E_TMP} && {VEDE} && !document.body.classList.contains('in-temporanea')"))
    await s.valuta("document.body.classList.add('modo-protetto')")
    chk(d + "nell'area protetta non c'e'", not await s.valuta(VEDE))
    await s.valuta("document.body.classList.remove('modo-protetto')")
    lampi, quadri = await s.valuta("[window.__lampi, window.__quadri]")
    chk(d + "mai un lampo sopra una conversazione", lampi == 0 and quadri > 5, (lampi, quadri))
    chk(d + "niente allarga la pagina", await s.valuta("document.documentElement.scrollWidth <= innerWidth"))
    # Ricaricando con una chat gia' iniziata
    await s.valuta(f"apriConversazione('{storage_normale}'); 1")
    await s.finche("document.querySelectorAll('#messaggi > .riga').length > 1")
    await s.valuta("location.reload(); 1")
    await asyncio.sleep(0.5)
    await s.finche(PRONTA)
    if await s.finche("document.querySelectorAll('#messaggi > .riga').length > 1", 6):
        chk(d + "ricaricata la pagina non ricompare", not await s.valuta(VEDE))
    return s


async def main():
    async with pilota.Browser() as b:
        s = await giro(b, "telefono", 390, 844, True)
        giuste = True
        si = ["Questo non ricordarlo: il codice e' 12", "Non ricordare questo", "Jack, non salvare quello che ti dico adesso: ho paura", "Don't remember this", "non ricordartelo"]
        no = ["Non salvare questo file", "non salvarlo in PDF", "Non salvarlo", "Don't save this file", "non memorizzare questo numero in rubrica", "Non ricordo dove ho messo le chiavi",
              "Non ricordarmi questo appuntamento", "don't store this in the list"]
        # Le frasi si provano dove la parentesi si puo' aprire: in una chat iniziata.
        for frase, attesa in [(x, True) for x in si] + [(x, False) for x in no]:
            await s.valuta(f"apriConversazione('{storage_normale}'); 1")
            await s.finche(f"conversazioneAttivaId === '{storage_normale}' && document.querySelectorAll('#messaggi > .riga').length > 1 && !document.querySelector('.tmp-divisorio')")
            await s.valuta(f"JackTemporanee.sente({json.dumps(frase)}); 1")
            aperta = await s.valuta(E_TMP)
            giuste &= aperta == attesa
            if aperta != attesa:
                chk(f"«{frase}» {'apre' if attesa else 'non apre'} la parentesi", False)
        chk("la parentesi si apre solo quando lo si chiede davvero", giuste)
        await giro(b, "computer", 1280, 800, False)
        c = await b.scheda()
        await c.manda("Emulation.setDeviceMetricsOverride", width=390, height=844, deviceScaleFactor=1, mobile=True)
        await c.apri(B + "/code", {auth.COOKIE_NAME: auth.create_session_token(U)}, 1.0, PRONTA)
        chk("Jack Code: c'e' la casella «Temporanea»", await c.finche("[...document.querySelectorAll('.code-chip')].some((x) => x.textContent.includes('Temporanea') && x.offsetParent)"))
        chk("Jack Code: e non anche l'icona in alto", not await c.valuta(VEDE))


asyncio.run(main())
print("TUTTO OK" if ok else "CI SONO ERRORI", flush=True)
sys.stdout.flush()
os._exit(0 if ok else 1)
