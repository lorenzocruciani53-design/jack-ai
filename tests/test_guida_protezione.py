"""La guida «Proteggi il tuo account» in un browser vero (static/impostazioni.js, guidaProtezione; a chi compare: tests/test_protezione.py).
- Si apre da sola, ma non mentre stai scrivendo, non insieme al giro delle novita' e non in un riquadro affiancato.
- Password nuova, codice via email, quadrato da inquadrare (dal telefono il pulsante), codice, codici di riserva. Sbagliando si resta li'.
- «Più tardi» la chiude; un tocco fuori no. Se la pagina si ricarica mentre si e' nell'app dei codici, si riprende con la stessa chiave.
- Chi gestisce Jack la ritrova nella Gestione, che senza la verifica accesa non si apre; finita la guida, si apre da sola.
Server vero su una porta libera, dati finti, niente servizi veri, e mai gli appunti del computer. Uso: python tests/test_guida_protezione.py"""
import os
import pathlib
import socket
import sys

RADICE = pathlib.Path(__file__).resolve().parents[1]
for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="",
                  CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="", STRIPE_SECRET_KEY="", RENDER_EXTERNAL_URL="",
                  SITE_URL="", JACK_PERSONALE="", AMMINISTRATORI="", SECRET_KEY="prova-guida")
import asyncio  # noqa: E402
import json  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
from datetime import timedelta  # noqa: E402

sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
import pilota  # noqa: E402
import uvicorn  # noqa: E402

from app import auth, config, due_passaggi, email_sender, main, preferenze, protezione, users  # noqa: E402

ko = fatti = 0


def ver(cond, cosa, extra=""):
    global ko, fatti
    fatti += 1
    ko += not cond
    print("OK  " if cond else "FAIL", cosa, "" if cond else str(extra)[:700], flush=True)


if not pilota.si_puo():
    print("OK   qui non c'e' un browser da guidare: prova saltata")
    sys.exit(0)
assert not config.SUPABASE_URL and not config.DATI_LOCALI, "mai i dati veri"
codici = []


async def codice_finto(email, cosa, codice, minuti):
    codici.append(codice)


async def avviso_finto(*a, **k):
    pass
email_sender.servizio_configurato = lambda: "prova"
email_sender.invia_codice, email_sender.invia_avviso = codice_finto, avviso_finto
with socket.socket() as _s:
    _s.bind(("127.0.0.1", 0))
    PORTA = _s.getsockname()[1]
B, PASSWORD, NUOVA = f"http://127.0.0.1:{PORTA}", "UnaPasswordLunga5", "Nuovissima-77"
server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=PORTA, log_level="error", lifespan="off"))
threading.Thread(target=server.run, daemon=True).start()
while not server.started:
    time.sleep(0.05)

GUIDA = "document.querySelector('.imp-guida')"
FINTI = """Object.defineProperty(navigator, "clipboard", { value: { writeText: async (t) => { window.__copiato = t; } } });
  window.__insieme = 0; setInterval(() => { if (document.querySelector(".imp-guida") && document.querySelector("#novita")) window.__insieme++; }, 40);"""


def nasce(nome: str) -> str:
    users.registra(nome, f"{nome}@prova.it", PASSWORD, confermata=True)
    users._ottieni_backend().aggiorna(nome, {"created_at": (protezione.DAL - timedelta(days=30)).isoformat()})
    return nome


async def tutto():
    async with pilota.Browser() as b:
        aperte = []

        async def entra(chi: str, novita_viste: bool = True, telefono: bool = False):
            """Una scheda nuova, gia' dentro l'account, senza aver ancora aperto la chat. Quella di prima si chiude: ognuna tiene una
            connessione aperta, e qui il browser ne ha sei in tutto."""
            for prima in aperte:
                await prima.manda("Page.navigate", url="about:blank")
            aperte[:] = [s := await b.scheda()]
            await s.manda("Page.addScriptToEvaluateOnNewDocument", source=FINTI)
            if telefono:
                await s.manda("Emulation.setDeviceMetricsOverride", width=390, height=844, deviceScaleFactor=1, mobile=True)
                await s.manda("Emulation.setTouchEmulationEnabled", enabled=True)
            await s.apri(B + "/salute", {auth.COOKIE_NAME: auth.create_session_token(chi, "di-casa")}, attesa=0)
            await s.valuta(f"""(async () => {{ sessionStorage.clear(); localStorage.clear(); localStorage.setItem("jack-lingua-app", "it"); const t = await (await fetch("/static/novita.js")).text();
                if ({json.dumps(novita_viste)}) localStorage.setItem("jack_novita_viste", JSON.stringify([...t.matchAll(/id: "([\\w-]+)"/g)].map((m) => m[1]))); }})()""")
            return s

        async def chat(s, dove: str = "/chat"):
            await s.apri(B + dove, quando="typeof statoAccount !== 'undefined' && !!statoAccount.username", attesa=0)

        async def compila(s, *valori) -> None:
            """Scrive nei campi che si vedono (None: lascia com'e') e tocca il pulsante a destra."""
            await s.valuta(f"""(() => {{ const v = {json.dumps(valori)}; [...{GUIDA}.querySelectorAll("input")].filter((c) => c.offsetParent).forEach((c, i) => {{ if (v[i] !== null) c.value = v[i]; }});
                [...{GUIDA}.querySelectorAll(".imp-azioni .imp-btn")].pop().click(); }})()""")

        tocca = lambda s, nome: s.valuta(f"[...{GUIDA}.querySelectorAll('.imp-azioni .imp-btn')].find((x) => x.innerText === {json.dumps(nome)}).click()")  # noqa: E731
        testo = lambda s: s.valuta(f"{GUIDA}?.innerText")  # noqa: E731
        si_vede = lambda s, cosa: s.valuta(f"{GUIDA}.querySelector('{cosa}').getBoundingClientRect().height > 0")  # noqa: E731
        chiave = lambda s: s.valuta(f"{GUIDA}.querySelector('.imp-chiave').textContent.replace(/\\s/g, '')")  # noqa: E731
        adesso = lambda segreto: due_passaggi._codice(segreto, int(time.time() // 30))  # noqa: E731

        # ---------------------------------------------------------------- dal computer, tutto il giro
        s = await entra(nasce("lia"))
        await chat(s)
        ver(await s.finche(GUIDA, 8) and "Proteggi il tuo account" in await testo(s), "aprendo Jack la guida si apre da sola", await testo(s))
        ver(await s.valuta(f"{GUIDA}.querySelector('input') === document.activeElement"), "dal computer si puo' scrivere subito")
        await s.valuta(f"{GUIDA}.dispatchEvent(new MouseEvent('mousedown', {{ bubbles: true }})); {GUIDA}.querySelector('input').dispatchEvent(new KeyboardEvent('keydown', {{ key: 'Escape', bubbles: true }}))")
        ver(await s.valuta(f"!!{GUIDA}"), "un tocco fuori non la chiude: si perderebbe quello che hai scritto")
        await compila(s, "sbagliata-123", NUOVA)
        ver(await s.finche(f"{GUIDA}.querySelector('.imp-errore:not([hidden])')?.innerText", 8) and not codici, "password attuale sbagliata: lo dice, e resta li'", await testo(s))
        await compila(s, PASSWORD, NUOVA)
        ver(await s.finche(f"{GUIDA}.querySelector('.imp-codice:not([hidden])')", 8) and len(codici) == 1, "giusta: parte il codice via email", await testo(s))
        await compila(s, None, None, codici[-1])
        ver(await s.finche(f"{GUIDA}.querySelector('.imp-qr')", 10) and "Un codice dal telefono" in await testo(s) and users.verifica_password("lia", NUOVA), "password cambiata: si passa al codice, senza richiederla", await testo(s))
        ver(await si_vede(s, ".imp-qr") and not await si_vede(s, ".imp-app-telefono"), "dal computer c'e' il quadrato da inquadrare")
        prima = await chiave(s)
        await compila(s, "000000")
        ver(await s.finche(f"{GUIDA}.querySelector('.imp-errore:not([hidden])')?.innerText", 6) and await chiave(s) == prima, "codice sbagliato: si riprova con la stessa chiave", await testo(s))

        # la pagina si ricarica mentre si e' nell'app dei codici
        await chat(s)
        ver(await s.finche(GUIDA, 8) and "Un codice dal telefono" in await testo(s) and "Nuova password" not in await testo(s), "ricaricata la pagina: la password non si cambia due volte", await testo(s))
        await compila(s, NUOVA)
        ver(await s.finche(f"{GUIDA}.querySelector('.imp-qr')", 8) and await chiave(s) == prima, "...e la chiave e' quella gia' aggiunta")
        await compila(s, adesso(prima))
        await s.finche(f"{GUIDA}.querySelectorAll('.imp-riserve li').length", 8)
        riserve = await s.valuta(f"[...{GUIDA}.querySelectorAll('.imp-riserve li')].map((x) => x.innerText)")
        ver(len(set(riserve)) == 8 and due_passaggi.attivo("lia"), "codice giusto: accesa, con gli otto codici di riserva", riserve)
        await tocca(s, "Copia")
        ver(await s.valuta("window.__copiato") == "\n".join(riserve), "«Copia» li prende tutti")
        await tocca(s, "Li ho salvati")
        ver(await s.finche(f"!{GUIDA} && document.body.innerText.includes('ora il tuo account è più protetto')", 5), "«Li ho salvati»: finito")
        ver(not s.errori and not await s.fermati(), "nessun errore nella pagina", (s.errori, await s.fermati()))
        await chat(s)
        await asyncio.sleep(2.5)
        ver(not await s.valuta(f"!!{GUIDA}"), "riaprendo Jack non torna piu'")

        # ---------------------------------------------------------------- dal telefono, e «Più tardi»
        t = await entra(nasce("rosa"), telefono=True)
        await chat(t)
        ver(await t.finche(GUIDA, 8) and not await t.valuta(f"{GUIDA}.contains(document.activeElement)"), "dal telefono si apre senza la tastiera davanti")
        await tocca(t, "Più tardi")
        ver(await t.finche(f"!{GUIDA}", 3) and await t.finche("true", 1), "«Più tardi»: si chiude")
        await asyncio.sleep(0.5)
        ver(preferenze.interni("rosa")["_protezione"]["volte"] == 1, "...e il server lo sa", preferenze.interni("rosa"))
        await chat(t)
        await asyncio.sleep(2.5)
        ver(not await t.valuta(f"!!{GUIDA}"), "riaprendo subito non torna")
        preferenze.aggiorna_interni("rosa", lambda d: (d["_protezione"].update(fino=1), d.update(_password_dal=1)))
        await chat(t)
        ver(await t.finche(GUIDA, 8) and "La tua password" in await testo(t), "il giorno dopo si'; la password l'aveva gia' cambiata: resta il codice", await testo(t))
        await compila(t, PASSWORD)
        await t.finche(f"{GUIDA}.querySelector('.imp-app-telefono')", 8)
        link = await t.valuta(f"{GUIDA}.querySelector('.imp-app-telefono .imp-btn').getAttribute('href')")
        ver(await si_vede(t, ".imp-app-telefono") and not await si_vede(t, ".imp-qr") and link.startswith("otpauth://totp/Jack:rosa?secret="), "dal telefono si tocca: niente da inquadrare", link.split("secret")[0])
        await compila(t, adesso(await chiave(t)))
        ver(await t.finche(f"{GUIDA}.querySelectorAll('.imp-riserve li').length === 8", 8) and due_passaggi.attivo("rosa"), "accesa anche da li'", await testo(t))
        ver(await t.valuta("document.documentElement.scrollWidth") == 390 and not t.errori and not await t.fermati(), "niente fuori dallo schermo, e nessun errore", (t.errori, await t.fermati()))

        # ---------------------------------------------------------------- quando non si deve mettere davanti
        s = await entra(nasce("nina"))
        await s.valuta("sessionStorage.setItem('jack-bozza', 'Domani devo')")
        await chat(s)
        await asyncio.sleep(3.5)
        ver(not await s.valuta(f"!!{GUIDA}") and await s.valuta("inputEl.value") == "Domani devo", "mentre scrivi non si mette davanti", await s.valuta("inputEl.value"))
        await s.valuta("inputEl.value = ''")
        ver(await s.finche(GUIDA, 7), "...quando hai finito si'")
        s = await entra(nasce("mara"))
        await s.valuta(f"""(() => {{ const q = document.createElement("iframe"); q.src = "{B}/chat?finestra=1"; q.style.cssText = "width:600px;height:600px"; document.body.replaceChildren(q); }})()""")
        dentro = "document.querySelector('iframe').contentDocument"
        ver(await s.finche(f"{dentro}.querySelector('#input-messaggio') && {dentro}.documentElement.classList.contains('finestra')", 12), "(un riquadro affiancato)")
        await asyncio.sleep(2.5)
        ver(not await s.valuta(f"!!{dentro}.querySelector('.imp-guida')"), "in un riquadro affiancato no: c'e' gia' nella pagina")
        s = await entra(nasce("dora"), novita_viste=False)
        await chat(s)
        ver(await s.finche(GUIDA, 12), "con delle novita' da vedere arriva lo stesso")
        await asyncio.sleep(2)
        ver(await s.valuta("window.__insieme") == 0, "mai insieme al giro delle novita'", await s.valuta("window.__insieme"))

        # accesa dalle Impostazioni mentre la guida aspettava
        s = await entra(nasce("olga"))
        await s.valuta("sessionStorage.setItem('jack-bozza', 'aspetta')")
        await chat(s)
        await s.valuta("window.apriImpostazioni('privacy')")
        riga = "[...document.querySelectorAll('#imp .imp-riga')].find((r) => r.querySelector('.imp-titolo')?.innerText === 'Verifica in due passaggi')"
        await s.finche(f"{riga}?.querySelector('button').innerText === 'Attiva'", 6)
        segreto, _ = due_passaggi.inizia("olga")
        due_passaggi.conferma("olga", adesso(segreto))
        await s.valuta("document.querySelector('#imp [data-imp-chiudi]').click()")
        await s.finche("document.querySelector('#imp').hidden", 5)
        await s.valuta("window.apriImpostazioni('privacy')")
        await s.finche(f"{riga}?.querySelector('button').innerText === 'Spegni'", 6)
        await s.valuta("document.querySelector('#imp [data-imp-chiudi]').click(); inputEl.value = ''")
        await asyncio.sleep(3.5)
        ver(not await s.valuta(f"!!{GUIDA}"), "accesa intanto dalle Impostazioni: la guida non viene piu'")

        # ---------------------------------------------------------------- la Gestione si apre solo con la verifica accesa
        os.environ["AMMINISTRATORI"] = "vera, gina"
        gestione = "document.querySelector('#imp-contenuto')"
        attiva = f"[...{gestione}.querySelectorAll('button')].find((x) => x.innerText === 'Attiva')"
        aperta = f"{gestione}.querySelectorAll('.gest-cifra').length > 2"
        s = await entra(nasce("vera"))
        await chat(s)
        await s.finche(GUIDA, 8)
        await tocca(s, "Più tardi")
        await s.finche(f"!{GUIDA}", 3)
        await s.valuta("window.apriImpostazioni('gestione')")
        ver(await s.finche(attiva, 8) and "La Gestione si apre solo" in await s.valuta(f"{gestione}.innerText") and not await s.valuta(aperta),
            "chi gestisce Jack e rimanda: la Gestione resta chiusa, e dice perche'", await s.valuta(f"{gestione}.innerText"))
        await s.valuta(f"{attiva}.click()")
        ver(await s.finche(GUIDA, 3) and "Proteggi il tuo account" in await testo(s), "«Attiva» apre la guida subito, sopra le impostazioni", await testo(s))
        await tocca(s, "Più tardi")
        ver(await s.finche(f"!{GUIDA}", 3) and await s.valuta(f"!!({attiva}) && !({aperta})"), "rimandandola si resta li', chiusa")
        await s.valuta(f"{attiva}.click()")
        await s.finche(GUIDA, 3)
        prima = len(codici)
        await compila(s, PASSWORD, NUOVA)
        await s.finche(f"{GUIDA}.querySelector('.imp-codice:not([hidden])')", 8)
        await compila(s, None, None, codici[-1] if len(codici) > prima else "")
        await s.finche(f"{GUIDA}.querySelector('.imp-qr')", 10)
        await compila(s, adesso(await chiave(s)))
        await s.finche(f"{GUIDA}.querySelectorAll('.imp-riserve li').length === 8", 8)
        await tocca(s, "Li ho salvati")
        ver(await s.finche(aperta, 8) and "vera" in await s.valuta(f"{gestione}.innerText") and not await s.valuta(f"!!({attiva})"), "finita la guida, la Gestione si apre da sola",
            await s.valuta(f"{gestione}.innerText"))
        ver(not s.errori and not await s.fermati(), "nessun errore nella pagina", (s.errori, await s.fermati()))
        # chi entra solo con Google non ha una password da cambiare: la accende dalle impostazioni
        users.registra("gina", "gina@prova.it", None, confermata=True)
        s = await entra("gina")
        await chat(s)
        await s.valuta("window.apriImpostazioni('gestione')")
        await s.finche(attiva, 8)
        await s.valuta(f"{attiva}.click()")
        ver(await s.finche("document.querySelector('#imp-pagina-titolo').innerText === 'Privacy e sicurezza'", 4) and not await s.valuta(f"!!{GUIDA}"), "senza una password «Attiva» porta dove si accende",
            await s.valuta("document.querySelector('#imp').innerText"))


asyncio.run(tutto())
print(f"{fatti - ko} ok, {ko} fail", flush=True)
os._exit(1 if ko else 0)
