"""Impostazioni › Privacy e sicurezza, in un browser vero.
- «Scollega» toglie subito il dispositivo dall'elenco, anche dopo aver chiuso e riaperto le Impostazioni: prima restava li' e sembrava non funzionare.
- Riaprendo si vede subito la pagina, coi dati di adesso. Quello che si stava scrivendo resta.
- I codici di riserva: quanti ne restano, e averne di nuovi.
- La Gestione da un dispositivo nuovo: perche' non si apre si legge una volta sola, e dopo il «Sì, sono io» basta «Riprova».
Server vero su una porta libera, dati finti, niente servizi veri, e mai gli appunti del computer. Uso: python tests/test_impostazioni_sicurezza.py"""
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
                  SITE_URL="", JACK_PERSONALE="", AMMINISTRATORI="capo", SECRET_KEY="prova-impostazioni")
import asyncio  # noqa: E402
import json  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402

sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
import pilota  # noqa: E402
import uvicorn  # noqa: E402

from app import auth, config, dispositivi, due_passaggi, main, preferenze, users  # noqa: E402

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
with socket.socket() as _s:
    _s.bind(("127.0.0.1", 0))
    PORTA = _s.getsockname()[1]
B, PASSWORD = f"http://127.0.0.1:{PORTA}", "UnaPasswordLunga5"
users.registra("lia", "lia@prova.it", PASSWORD, confermata=True)
ALTRI = {"telefono": ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1", "iPhone"),
         "tavoletta": ("Mozilla/5.0 (Linux; Android 14; SM-X700) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36", "Android"),
         "ufficio": ("Mozilla/5.0 (X11; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0", "Firefox"),
         "nuovo": ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15", "Mac")}
for _sid in ("telefono", "tavoletta", "ufficio"):
    dispositivi.segna("lia", _sid, ALTRI[_sid][0])
server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=PORTA, log_level="error", lifespan="off"))
threading.Thread(target=server.run, daemon=True).start()
while not server.started:
    time.sleep(0.05)

GRUPPO = "[...document.querySelectorAll('#imp .imp-gruppo')].find((g) => g.innerText.includes('Dove sei collegato'))"
RIGHE = f"[...({GRUPPO}?.querySelectorAll('.imp-riga:not(.imp-tocca)') || [])]"
FOGLIO = "[...document.querySelectorAll('.imp-foglio')].pop()"
# La risposta dell'elenco che arriva in ritardo, e gli appunti finti: quelli veri sono di chi usa questo computer.
FINTI = """(() => { const vera = window.fetch; window.__aperte = 0;
  window.fetch = async (u, o) => { window.__aperte++; let r; try { r = await vera(u, o); } finally { setTimeout(() => window.__aperte--, 50); }
  if (window.__ritardo && String(u).endsWith("/api/dispositivi") && (o?.method || "GET") === "GET") { const n = window.__ritardo; window.__ritardo = 0; await new Promise((f) => setTimeout(f, n)); }
  return r; }; Object.defineProperty(navigator, "clipboard", { value: { writeText: async (t) => { window.__copiato = t; } } }); })()"""


async def tutto():
    async with pilota.Browser() as b:
        s = await b.scheda()
        await s.manda("Page.addScriptToEvaluateOnNewDocument", source=FINTI)
        await s.apri(B + "/salute", {auth.COOKIE_NAME: auth.create_session_token("lia", "questo")}, attesa=0)
        await s.valuta("""(async () => { const t = await (await fetch("/static/novita.js")).text();
            localStorage.setItem("jack_novita_viste", JSON.stringify([...t.matchAll(/id: "([\\w-]+)"/g)].map((m) => m[1]))); })()""")

        async def apri(sezione: str = "") -> None:
            await s.valuta(f"window.apriImpostazioni({json.dumps(sezione) if sezione else ''})")

        async def chiudi() -> None:
            await s.valuta("document.querySelector('#imp [data-imp-chiudi]').click()")
            assert await s.finche("document.querySelector('#imp').hidden", 5), "le Impostazioni non si chiudono"

        async def elenco() -> str:
            return " | ".join(await s.valuta(f"{RIGHE}.map((r) => r.innerText.replace(/\\s+/g, ' '))") or [])

        async def ci_sono(*nomi, secondi: float = 6) -> bool:
            """Nell'elenco ci sono questo dispositivo e solo quelli."""
            prova = " && ".join([f"{RIGHE}.length === {len(nomi) + 1}", *(f"{RIGHE}.some((r) => r.innerText.includes('{ALTRI[n][1]}'))" for n in nomi)])
            return await s.finche(prova, secondi)

        async def scollega(quale: str) -> None:
            await s.valuta(f"{RIGHE}.find((r) => r.innerText.includes('{ALTRI[quale][1]}')).querySelector('button').click()")

        async def compila(*valori: str) -> None:
            """Scrive nei campi del foglio aperto e tocca il pulsante in fondo."""
            await s.finche(f"{FOGLIO}?.querySelectorAll('input').length === {len(valori)}", 6)
            await s.valuta(f"""(() => {{ const f = {FOGLIO}, v = {json.dumps(valori)}; f.querySelectorAll("input").forEach((c, i) => {{ c.value = v[i];
                c.dispatchEvent(new Event("input", {{ bubbles: true }})); }}); [...f.querySelectorAll(".imp-azioni .imp-btn")].pop().click(); }})()""")

        async def codici() -> list[str]:
            await s.finche(f"{FOGLIO}?.querySelectorAll('.imp-riserve li').length", 8)
            return await s.valuta(f"[...{FOGLIO}.querySelectorAll('.imp-riserve li')].map((x) => x.innerText)")

        riga = lambda titolo: f"[...document.querySelectorAll('#imp .imp-riga')].find((r) => r.querySelector('.imp-titolo')?.innerText === '{titolo}')"  # noqa: E731
        VERIFICA, RISERVA = riga("Verifica in due passaggi"), riga("Codici di riserva")

        # ---------------------------------------------------------------- dove sei collegato
        await s.apri(B + "/chat", quando="!!window.apriImpostazioni")
        await apri("privacy")
        ver(await ci_sono("telefono", "tavoletta", "ufficio") and "Questo dispositivo" in await elenco(), "l'elenco: questo dispositivo e gli altri tre", await elenco())
        await scollega("telefono")
        ver(await ci_sono("tavoletta", "ufficio"), "«Scollega»: sparisce", await elenco())
        ver(dispositivi.revocato("lia", "telefono"), "...ed e' fuori davvero")
        await chiudi()
        dispositivi.segna("lia", "nuovo", ALTRI["nuovo"][0])
        await apri()
        ver(await s.valuta(f"{RIGHE}.length") >= 3, "riaprendo le Impostazioni l'elenco c'e' subito, senza aspettare", await elenco())
        ver(await ci_sono("tavoletta", "ufficio", "nuovo"), "...e si aggiorna: chi e' entrato nel frattempo si vede", await elenco())
        await scollega("tavoletta")
        ver(await ci_sono("ufficio", "nuovo"), "«Scollega» dopo aver chiuso e riaperto: sparisce anche allora", await elenco())
        await chiudi()
        await s.valuta("window.__ritardo = 1200")  # la richiesta partita riaprendo, con dentro l'elenco di prima, arriva dopo «Scollega»
        await apri()
        await asyncio.sleep(0.3)
        await scollega("ufficio")
        sparito = await ci_sono("nuovo", secondi=1)
        await asyncio.sleep(1.4)
        ver(sparito and await ci_sono("nuovo", secondi=0.2), "una risposta vecchia arrivata in ritardo non rimette quello appena tolto", await elenco())
        await s.valuta(f"{GRUPPO}.querySelector('.imp-tocca').click()")
        ver(await ci_sono(), "«Esci da tutti gli altri dispositivi»: resta solo questo", await elenco())

        # ---------------------------------------------------------------- i codici di riserva
        ver(await s.finche(f"{VERIFICA}?.querySelector('button').innerText === 'Attiva'", 5) and await s.valuta(f"{RISERVA}.getBoundingClientRect().height") == 0,
            "verifica spenta: dei codici di riserva non si parla")
        await s.valuta(f"{VERIFICA}.querySelector('button').click()")
        await compila(PASSWORD)
        await s.finche(f"{FOGLIO}?.querySelector('.imp-chiave')", 8)
        segreto = (await s.valuta(f"{FOGLIO}.querySelector('.imp-chiave').textContent")).replace(" ", "")
        await compila(due_passaggi._codice(segreto, int(time.time() // 30)))
        primi = await codici()
        ver(len(set(primi)) == 8 and due_passaggi.attivo("lia"), "accesa: otto codici di riserva, uno per riga", primi)
        await s.valuta(f"{FOGLIO}.querySelector('.imp-azioni .imp-btn').click()")
        ver(await s.valuta("window.__copiato") == "\n".join(primi) and await s.valuta(f"{FOGLIO}.querySelector('.imp-azioni .imp-btn').innerText") == "Copiato", "«Copia» li prende tutti")
        await s.valuta(f"[...{FOGLIO}.querySelectorAll('.imp-azioni .imp-btn')].pop().click()")
        ver(await s.valuta(f"!{FOGLIO} && {RISERVA}.innerText.includes('Te ne restano 8') && {VERIFICA}.querySelector('button').innerText === 'Spegni'"), "poi si legge quanti ne restano",
            await s.valuta(f"{RISERVA}.innerText"))

        await s.finche("!window.__aperte", 20)   # su un computer lento la lettura di prima e' ancora per strada, e direbbe otto
        for c in primi[:6]:
            assert due_passaggi.verifica("lia", c)
        await chiudi()
        await apri("privacy")
        ver(await s.finche(f"{RISERVA}?.innerText.includes('Te ne restano 2')", 5), "usati sei: ne restano due", await s.valuta(f"{RISERVA}?.innerText"))
        await s.valuta(f"{RISERVA}.querySelector('button').click()")
        await compila("sbagliata-123", primi[6])
        ver(await s.finche(f"{FOGLIO}?.querySelector('.imp-errore:not([hidden])')?.innerText", 6) and due_passaggi.riserve("lia") == 2, "codici nuovi con la password sbagliata: no, e non se ne consuma nessuno",
            due_passaggi.riserve("lia"))
        await compila(PASSWORD, primi[6])
        nuovi = await codici()
        ver(len(set(nuovi)) == 8 and not set(nuovi) & set(primi), "con password e codice: otto nuovi", nuovi)
        ver(not due_passaggi.verifica("lia", primi[7]) and due_passaggi.riserve("lia") == 8, "...e quelli di prima non valgono piu'")
        await s.valuta(f"[...{FOGLIO}.querySelectorAll('.imp-azioni .imp-btn')].pop().click()")
        ver(await s.valuta(f"!{FOGLIO} && {RISERVA}.innerText.includes('Te ne restano 8')"), "si legge che ne restano otto", await s.valuta(f"{RISERVA}.innerText"))
        for usati, frase in ((nuovi[:7], "Te ne resta 1:"), (nuovi[7:], "Li hai usati tutti")):
            await s.finche("!window.__aperte", 20)
            for c in usati:
                assert due_passaggi.verifica("lia", c)
            await chiudi()
            await apri("privacy")
            ver(await s.finche(f"{RISERVA}?.innerText.includes({json.dumps(frase)})", 5), f"«{frase}»", await s.valuta(f"{RISERVA}?.innerText"))
        await s.valuta(f"{VERIFICA}.querySelector('button').click()")
        await compila(PASSWORD, due_passaggi._codice(segreto, int(time.time() // 30) + 1))
        ver(await s.finche(f"{VERIFICA}.querySelector('button').innerText === 'Attiva' && {RISERVA}.getBoundingClientRect().height === 0", 6) and not due_passaggi.attivo("lia"), "spenta: la riga dei codici se ne va")

        # ---------------------------------------------------------------- quello che si stava scrivendo
        await apri("personalizza")
        campo = "document.querySelector('#imp textarea')"
        await s.finche(campo, 6)
        await s.valuta(f"{campo}.focus()")
        await s.manda("Input.insertText", text="Rispondimi breve")
        await s.valuta(f"window.__campo = {campo}")
        await chiudi()
        await apri()
        ver(await s.valuta(f"{campo} === window.__campo && {campo}.value") == "Rispondimi breve", "chiudendo e riaprendo, il testo che stavi scrivendo e' ancora li'", await s.valuta(f"{campo}?.value"))

        # ---------------------------------------------------------------- la Gestione, da un dispositivo mai visto
        users.registra("capo", "capo@prova.it", PASSWORD, confermata=True)
        await s.apri(B + "/salute", {auth.COOKIE_NAME: auth.create_session_token("capo", "mai-visto", nuovo=True)}, attesa=0)
        await s.apri(B + "/chat", quando="!!window.apriImpostazioni")
        await apri("gestione")
        testo = "document.querySelector('#imp').innerText"
        ver(await s.finche(f"{testo}.includes('È la prima volta')", 8) and await s.valuta(f"{testo}.split('È la prima volta').length") == 2, "Gestione: il motivo si legge, una volta sola", await s.valuta(testo))
        due_passaggi.conferma("capo", due_passaggi._codice(due_passaggi.inizia("capo")[0], int(time.time() // 30)))  # senza, la Gestione non si apre
        preferenze.aggiorna_interni("capo", lambda d: d.update(_confermati=["mai-visto"]))
        await s.valuta("[...document.querySelectorAll('#imp button')].find((x) => x.innerText === 'Riprova').click()")
        ver(await s.finche("document.querySelectorAll('#imp .gest-cifra').length > 2 && document.querySelector('#imp .gest-utenti').innerText.includes('lia')", 8), "dopo il si' basta «Riprova»", await s.valuta(testo))
        ver(not s.errori and not await s.fermati(), "nessun errore nella pagina", (s.errori, await s.fermati()))


asyncio.run(tutto())
print(f"{fatti - ko} ok, {ko} fail", flush=True)
os._exit(1 if ko else 0)
