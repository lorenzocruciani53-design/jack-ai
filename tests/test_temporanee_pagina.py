"""Le chat temporanee come le vede chi le usa (static/temporanee.js): un browser vero su un Jack vero, con un'AI finta.

Aprirne una, scriverci, ricaricare la pagina, riprenderla quando il server l'ha gia' dimenticata, tenere un pezzo, la parentesi privata,
la scadenza, la ricevuta. E nella memoria del browser la parola segreta non si legge: sta li' cifrata."""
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
U = "prova_pagina"
users.registra(U, "prova_pagina@esempio.it", "Prova-" + uuid.uuid4().hex, confermata=True)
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


async def main():
    async with pilota.Browser() as b:
        s = await b.scheda()
        await s.apri(B + "/chat", {auth.COOKIE_NAME: auth.create_session_token(U)}, 1.0, PRONTA)
        await s.valuta("for (const x of document.querySelectorAll('dialog')) x.remove(); document.querySelectorAll('.novita,.overlay-conferma').forEach((x) => x.remove())")

        async def foto(nome):
            if FOTO:
                await asyncio.sleep(0.5)
                r = await s.manda("Page.captureScreenshot", format="png")
                pathlib.Path(FOTO, nome + ".png").write_bytes(base64.b64decode(r["data"]))

        async def scrivi(testo):
            prima = len(VISTI)
            await s.valuta(f"inviaMessaggio({json.dumps(testo)}, []); 1")
            fatto = await s.finche(f"!inviandoOra && [...document.querySelectorAll('#messaggi > .riga')].at(-1).querySelector('.azioni-risposta')", 25) and len(VISTI) > prima
            await asyncio.sleep(0.4)
            return fatto

        chk("il pulsante c'e'", await s.valuta("!document.getElementById('btn-temporanea').hidden"))
        await foto("1-normale")
        await s.valuta("document.getElementById('btn-temporanea').click()")
        chk("si apre vuota, con le scelte", await s.finche("document.body.classList.contains('chat-vuota') && !document.querySelector('.tmp-scelte').hidden && JackTemporanee.e(conversazioneAttivaId)"))
        chk("di partenza 24 ore", "24 ore" in str(await s.valuta("document.getElementById('pill-temporanea').textContent")))
        await foto("2-vuota")
        chk("senza chiedere niente al server", not any(k.startswith("tmp-") for k in temporanee._CHAT))
        chk("Jack risponde", await scrivi(f"Ti dico una cosa: {SEGRETA}"))
        tid = await s.valuta("conversazioneAttivaId")
        await foto("3-scritta")
        chk("sta nel menu, tra le temporanee", await s.valuta(f"!!document.querySelector('.sezione-lista.temporanee [data-id=\"{tid}\"] .tmp-resta')"))
        chk("non nel database", not nel_server())
        dentro = await s.valuta("""(async () => { const b = await new Promise((ok) => { const r = indexedDB.open('jack-temporanee'); r.onsuccess = () => ok(r.result); });
            const x = await new Promise((ok) => { const r = b.transaction('chat').objectStore('chat').getAll(); r.onsuccess = () => ok(r.result); }); b.close();
            return x.map((y) => new TextDecoder('latin1').decode(y.dati)).join('') + JSON.stringify(localStorage) + JSON.stringify(sessionStorage); })()""")
        chk("sul dispositivo e' cifrata", isinstance(dentro, str) and len(dentro) > 100 and SEGRETA not in dentro, dentro if not isinstance(dentro, str) else "si legge")

        # ricaricata, col server che nel frattempo e' ripartito
        temporanee._CHAT.clear()
        await s.apri(B + "/chat", None, 1.0, PRONTA)
        chk("ricaricando la pagina si ritrova", await s.finche(f"conversazioneAttivaId === '{tid}' && {RISPOSTE} === 1"), await s.valuta("[conversazioneAttivaId, document.getElementById('messaggi').innerText]"))
        chk("e si va avanti da dove si era", await scrivi("E poi?") and VISTI[-1].count(SEGRETA) >= 2, VISTI[-1][-300:])

        # lasciata mentre Jack scrive: la risposta si ritrova
        await s.valuta("inviaMessaggio('Vai piano piano', []); 1")
        await asyncio.sleep(1)
        await s.valuta(f"apriConversazione('{storage_normale}'); 1")
        chk("la risposta arriva anche se guardi un'altra chat", await s.finche(f"JackTemporanee.voci.get('{tid}').messaggi.length === 6", 20), await s.valuta(f"[JackTemporanee.voci.get('{tid}').messaggi.length, JackTemporanee.voci.get('{tid}').inVolo, Date.now(), inviandoOra, document.hidden]"))
        chk("la chat normale non se ne accorge", len(storage.tutti_messaggi(storage_normale)) == 2)
        await s.valuta(f"apriConversazione('{tid}')")

        # un file
        await s.valuta(f"inviaMessaggio('Leggi il file', [new File(['dentro c e {SEGRETA}'], 'nota.txt', {{ type: 'text/plain' }})]); 1")
        chk("un file allegato si puo' riaprire dal dispositivo", await s.finche("document.querySelector('#messaggi a.allegato-file[href^=\"blob:\"]') && !inviandoOra", 20) or
            await s.finche("[...JackTemporanee.voci.values()].some((v) => v.messaggi.length === 8)", 5) and await s.valuta(f"apriConversazione('{tid}').then(() => !!document.querySelector('#messaggi a.allegato-file[href^=\"blob:\"]'))"),
            await s.valuta("document.getElementById('messaggi').innerHTML.slice(-1500)"))
        # Il link c'e' gia' dall'anteprima di chi scrive: prima di farlo dimenticare al server si aspetta la copia salvata qui.
        copia = f"""(async () => {{ const b = await new Promise((ok) => {{ const r = indexedDB.open('jack-temporanee'); r.onsuccess = () => ok(r.result); }});
            const n = await new Promise((ok) => {{ const r = b.transaction('file').objectStore('file').index('chat').count('{tid}'); r.onsuccess = () => ok(r.result); }}); b.close(); return n === 1; }})()"""
        fine = time.monotonic() + 20
        while not (salvato := await s.valuta(copia)) and time.monotonic() < fine:   # finche() non aspetta le risposte che arrivano dopo
            await asyncio.sleep(0.05)
        chk("il file si salva sul dispositivo", salvato is True, salvato)
        temporanee._FILE.clear()
        chk("e Jack lo rilegge anche dopo che il server l'ha dimenticato", await scrivi("Rileggilo") and len(temporanee._FILE) == 1, len(temporanee._FILE))

        # tenere una risposta
        await s.valuta("[...document.querySelectorAll('#messaggi > .riga.jack .azioni-risposta button')].find((x) => /Tieni/.test(x.title + x.ariaLabel)).click()")
        chk("«Tieni» su una risposta: resta solo quella", await s.finche("conversazioni.filter((c) => !c.temporanea).length === 2", 10), await s.valuta("conversazioni.map((c) => c.title)"))
        tenuta = await s.valuta(f"JackTemporanee.voci.get('{tid}').tenuta")
        chk("un messaggio solo nella chat tenuta", tenuta and len(storage.tutti_messaggi(tenuta)) == 1, tenuta)

        # la ricevuta
        await s.valuta(f"JackTemporanee.chiudi('{tid}')")
        testo = await s.valuta("document.querySelector('.tmp-ricevuta')?.innerText")
        chk("chiusa: la ricevuta dice cosa se n'e' andato e cosa resta", testo and "10 messaggi" in testo and "1 file" in testo and "scelto di tenere" in testo, testo)
        await foto("4-ricevuta")
        chk("e sul dispositivo non c'e' piu'", await s.valuta(f"!JackTemporanee.voci.has('{tid}') && !JSON.stringify(localStorage).includes('{tid}') && !conversazioni.some((c) => c.id === '{tid}')"))
        await s.valuta("document.querySelector('.tmp-ricevuta .btn-confermo').click()")

        # la parentesi privata
        await s.valuta(f"apriConversazione('{storage_normale}')")
        chk("«questo non ricordarlo: …» apre la parentesi", await scrivi(f"Questo non ricordarlo: {SEGRETA} e basta") and await s.valuta("!!document.querySelector('.tmp-divisorio') && JackTemporanee.e(conversazioneAttivaId)"), await s.valuta("document.getElementById('messaggi').innerText"))
        chk("Jack sa di cosa si parlava", "gita a Bosa" in VISTI[-1])
        await foto("5-parentesi")
        await s.apri(B + "/chat", None, 1.2, PRONTA)
        chk("ricaricata, sopra c'e' ancora la chat di prima", await s.finche("document.querySelector('.tmp-prima')?.textContent.includes('Bosa') && document.querySelectorAll('#messaggi > .riga').length === 2"), await s.valuta("document.getElementById('messaggi').innerText"))
        await s.valuta("[...document.querySelectorAll('.tmp-divisorio button')][0].click()")
        chk("chiusa la parentesi si torna alla chat normale", await s.finche(f"conversazioneAttivaId === '{storage_normale}' && !document.querySelector('.tmp-divisorio') && document.querySelectorAll('#messaggi > .riga').length === 2"))
        chk("che e' rimasta com'era", len(storage.tutti_messaggi(storage_normale)) == 2)
        await s.valuta("document.querySelector('.tmp-ricevuta .btn-confermo')?.click()")
        chk("una frase qualunque non la apre", await s.valuta("[JackTemporanee.sente('Non ricordo dove ho messo le chiavi'), JackTemporanee.sente('Ricordami di comprare il latte'), conversazioneAttivaId.startsWith('tmp-')].join()") == "false,false,false")

        # tieni tutta
        await s.valuta("JackTemporanee.nuova()")
        await scrivi("Tieni il quercibello")
        await s.valuta("JackTemporanee.menu(conversazioni.find((c) => c.id === conversazioneAttivaId), 300, 200)")
        await foto("6-menu")
        await s.valuta("[...document.querySelectorAll('.voce-menu')].find((x) => /Tieni tutta/.test(x.textContent)).click()")
        chk("«Tieni tutta»: diventa una chat normale, e resta aperta", await s.finche("conversazioneAttivaId && !JackTemporanee.e(conversazioneAttivaId) && document.getElementById('messaggi').textContent.includes('quercibello')", 10), await s.valuta("conversazioneAttivaId"))
        chk("adesso e' nel database", nel_server("quercibello"))

        # scadenza e chiusura
        await s.valuta("JackTemporanee.nuova()")
        await scrivi(f"Ancora {SEGRETA}")
        x = await s.valuta("conversazioneAttivaId")
        await s.valuta(f"""(() => {{ const k = JSON.parse(localStorage['jack-tmp-chiavi-tempo']); k['{x}'].scade = Date.now() - 5; localStorage['jack-tmp-chiavi-tempo'] = JSON.stringify(k); }})()""")
        await s.apri(B + "/chat", None, 1.0, PRONTA)
        chk("scaduta: non si ritrova", await s.valuta(f"!JackTemporanee.voci.has('{x}') && !JSON.stringify(localStorage).includes('{x}') && !document.getElementById('messaggi').textContent.includes('Ancora')"), await s.valuta("[conversazioneAttivaId, document.getElementById('messaggi').innerText]"))
        await s.valuta("JackTemporanee.nuova()")
        await s.valuta("document.querySelector('.tmp-gruppo button[data-k=chiusura]').click()")
        await scrivi(f"Alla chiusura {SEGRETA}")
        y = await s.valuta("conversazioneAttivaId")
        await s.apri(B + "/chat", None, 1.0, PRONTA)
        chk("«alla chiusura»: ricaricando resta", await s.valuta(f"JackTemporanee.voci.has('{y}')"))
        s2 = await b.scheda()
        await s2.apri(B + "/chat", None, 1.0, PRONTA)
        chk("in un'altra scheda non si vede", await s2.valuta(f"!JackTemporanee.voci.has('{y}')"))
        await s.valuta("sessionStorage.setItem('jack-tmp-via', String(Date.now() - 3600e3)); 1")
        await s.manda("Page.addScriptToEvaluateOnNewDocument", source="if (!window.__una) { window.__una = 1; try { sessionStorage.setItem('jack-tmp-via', String(Date.now() - 3600e3)); } catch {} }")
        await s.apri(B + "/chat", None, 1.0, PRONTA)
        chk("riaperta dopo un'ora: sparita", await s.valuta(f"!JackTemporanee.voci.has('{y}')"))
        chk("alla fine la parola non e' nel database fuori da cio' che si e' tenuto", len([m for c in storage.elenca_conversazioni(U) for m in storage.tutti_messaggi(c["id"]) if SEGRETA in m["content"]]) == 2,
            [m["content"] for c in storage.elenca_conversazioni(U) for m in storage.tutti_messaggi(c["id"])])
        await s.valuta("pulisciDispositivo(); 1")
        await asyncio.sleep(0.5)
        chk("uscendo dall'account se ne vanno tutte", await s.valuta("(async () => !(await indexedDB.databases()).some((d) => d.name === 'jack-temporanee') && !Object.keys(localStorage).some((k) => k.startsWith('jack-tmp')))()"))
        chk("nessun errore nella pagina", not s.errori and not await s.fermati(), [s.errori, await s.fermati()])


asyncio.run(main())
print("TUTTO OK" if ok else "CI SONO ERRORI", flush=True)
os._exit(0 if ok else 1)
