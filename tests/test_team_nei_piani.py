"""Jack Team si trova solo tra i piani, in un browser vero (Lorenzo, 24/12/2026: «non la devo vedere nelle impostazioni, devo vederla sui piani»).
- Il menu delle Impostazioni non ha la voce Team, nemmeno con Max; in «Piano» c'e' la carta di Jack Team coi prezzi.
- Chi e' in un Team legge «Jack Team» come suo piano, e chi lo paga non puo' prenderne un secondo.
- Chi e' invitato trova l'invito nella carta. Chi paga gia' un piano suo, scegliendo una fascia, conferma che quello non si rinnova piu'.
Server vero su una porta libera, dati finti, Stripe mai chiamato. Uso: python tests/test_team_nei_piani.py   (FOTO=cartella: salva le schermate)"""
import os
import pathlib
import socket
import sys

RADICE = pathlib.Path(__file__).resolve().parents[1]
for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="",
                  CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="", RENDER_EXTERNAL_URL="",
                  STRIPE_SECRET_KEY="sk_test_finta", STRIPE_WEBHOOK_SECRET="whsec_prova", STRIPE_PROVA_PER="*",
                  SITE_URL="", JACK_PERSONALE="", AMMINISTRATORI="", PIANI_ASSEGNATI="", SECRET_KEY="prova-team-piani")
import asyncio  # noqa: E402
import base64  # noqa: E402
import json  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402

import httpx  # noqa: E402

sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
import pilota  # noqa: E402
import uvicorn  # noqa: E402

from app import auth, config, main, pagamenti, preferenze, team, users  # noqa: E402
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702

ko = fatti = 0


def ver(cond, cosa, extra=""):
    global ko, fatti
    fatti += 1
    ko += not cond
    print("OK  " if cond else "FAIL", cosa, "" if cond else str(extra)[:900], flush=True)


if not pilota.si_puo():
    print("OK   qui non c'e' un browser da guidare: prova saltata")
    sys.exit(0)
assert not config.SUPABASE_URL and not config.DATI_LOCALI, "mai i dati veri"
pagamenti._trasporto = httpx.MockTransport(lambda r: httpx.Response(500, json={"error": {"message": "finto"}}))
with socket.socket() as _s:
    _s.bind(("127.0.0.1", 0))
    PORTA = _s.getsockname()[1]
B = f"http://127.0.0.1:{PORTA}"
FINITA = {"piano": "plus", "fino": "2020-01-08T00:00:00+00:00", "iniziata": "2020-01-01T00:00:00+00:00"}
for _u in ("lia", "capo", "ugo", "eva"):
    users.registra(_u, f"{_u}@prova.it", "UnaPasswordLunga5", confermata=True)
    preferenze.aggiorna_interni(_u, lambda d: d.update(_prova=dict(FINITA)))
VIVO = {"stato": "active", "fine": "2099-01-10T00:00:00+00:00", "inizio": "2026-12-10T00:00:00+00:00", "disdetto": False, "creato": 1, "controllato": time.time() + 9e8}
preferenze.aggiorna_interni("lia", lambda d: d.update(_abbonamento={"id": "sub_lia", "piano": "max", "voce": "si_1", "prezzo": 20000, **VIVO}))
rossi = team.crea("capo", "Rossi Impianti", "azienda", "caldaie")
team._aggiungi_membro(rossi["id"], "ugo", "dipendente")
team.cambia(rossi["id"], lambda t: t.update(abbonamento={"id": "sub_t", "piano": "plus", "chi": "capo", "persone": 5, "periodo": "mese", "voce": "si_2", "prezzo": 4900, **VIVO}))
team.invita("capo", "eva@prova.it", "dipendente")
server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=PORTA, log_level="error", lifespan="off"))
threading.Thread(target=server.run, daemon=True).start()
while not server.started:
    time.sleep(0.05)
FOTO = os.environ.get("FOTO", "")


async def tutto():
    async with pilota.Browser() as b:
        s = await b.scheda()
        testo = lambda q: s.valuta(f"document.querySelector({json.dumps(q)})?.innerText || ''")  # noqa: E731

        async def foto(nome: str) -> None:
            if FOTO:
                dati = (await s.manda("Page.captureScreenshot", format="png"))["data"]
                pathlib.Path(FOTO, nome + ".png").write_bytes(base64.b64decode(dati))

        async def entra(u: str, pagina: str = "/chat", quando: str = "!!window.apriImpostazioni") -> None:
            await s.apri(B + "/salute", {auth.COOKIE_NAME: auth.create_session_token(u)}, attesa=0)
            await s.valuta("""(async () => { const t = await (await fetch("/static/novita.js")).text(); localStorage.clear();
                localStorage.setItem("jack_novita_viste", JSON.stringify([...t.matchAll(/id: "([\\w-]+)"/g)].map((m) => m[1]))); })()""")
            await s.apri(B + pagina, quando=quando)

        async def piani(u: str) -> None:
            await entra(u)
            await s.valuta("window.apriImpostazioni('abbonamento')")
            ver(await s.finche("document.querySelector('#imp .piani-team footer .imp-btn')", 8), f"{u}: in Piano c'è la carta di Jack Team")
            await asyncio.sleep(0.5)

        async def carta(nome: str) -> None:
            await s.valuta("document.querySelector('#imp .piani-team').scrollIntoView({block: 'center'})")
            await asyncio.sleep(0.4)
            await foto(nome)

        # ---------------------------------------------------------------- con Max: niente Team, solo la carta
        await piani("lia")
        menu = await s.valuta("[...document.querySelectorAll('#imp-nav .imp-voce')].map((v) => v.dataset.sezione).join(' ')")
        ver("abbonamento" in menu and "team" not in menu.split(), "nel menu delle Impostazioni non c'è Team, nemmeno con Max", menu)
        ver(await s.valuta("document.querySelector('#cambia-app a[data-team]').hidden") is True, "né in alto, accanto a Chat e Code")
        c = await testo("#imp .piani-team")
        ver(all(x in c for x in ("Preventivi e fatture", "consiglia", "49", "99", "199", "due abbonamenti insieme non si possono avere", "Scopri Jack Team")), "la carta dice cosa fa, quanto costa e che è a parte", c)
        ver("Il tuo piano" in await testo("#imp .piani-carta.attuale") and "Max" in await testo("#imp .piani-carta.attuale header"), "il suo piano è Max")
        await carta("1-max")
        await s.valuta("window.apriImpostazioni('team')")
        ver(await s.finche("document.querySelector('#imp-pagina-titolo').innerText === 'Piano'", 4), "un link vecchio a «Team» porta alla pagina dei piani")

        # ---------------------------------------------------------------- chi paga il Team: è quello il suo piano, e uno basta
        await piani("capo")
        ver("Jack Team" in await testo("#imp .piani-testa") and "un abbonamento solo" in await testo("#imp .piani-testa"), "chi paga il Team: il suo piano è Jack Team", await testo("#imp .piani-testa"))
        bottoni = await s.valuta("[...document.querySelectorAll('#imp .piani-carte .piani-carta footer')].map((f) => f.innerText.trim()).join('')")
        ver(bottoni == "", "e nessun altro piano si può prendere", bottoni)
        c = await testo("#imp .piani-team footer")
        ver("Il tuo piano" in c and "Apri il Team" in c, "la carta di Jack Team è la sua", c)
        await foto("2-capo")
        await carta("2-capo-carta")

        # ---------------------------------------------------------------- chi è nel Team senza pagarlo
        await piani("ugo")
        ver("non paghi niente" in await testo("#imp .piani-testa"), "il dipendente legge che non paga niente", await testo("#imp .piani-testa"))
        ver("Il tuo piano" not in await testo("#imp .piani-carte"), "e Plus non risulta un suo abbonamento")

        # ---------------------------------------------------------------- l'invito
        await s.manda("Emulation.setDeviceMetricsOverride", width=390, height=844, deviceScaleFactor=1, mobile=True)
        await piani("eva")
        ver(await s.finche("document.querySelector('#imp .piani-team').innerText.includes('Rossi Impianti')", 6), "chi è invitato trova l'invito nella carta", await testo("#imp .piani-team"))
        ver("Vedi l'invito" in await testo("#imp .piani-team footer"), "col pulsante per vederlo")
        await carta("3-invito-telefono")
        ver(await s.valuta("(() => { const c = document.querySelector('#imp-contenuto'), t = document.querySelector('#imp .piani-team'); return t.offsetWidth > 200 && c.scrollWidth <= c.clientWidth + 1; })()"), "sul telefono la pagina non è più larga dello schermo")
        await s.manda("Emulation.clearDeviceMetricsOverride")

        # ---------------------------------------------------------------- ha Max e sceglie la fascia del Team: lo conferma prima
        team.crea("lia", "Studio Lia", "azienda", "caldaie")
        await entra("lia", "/team#impostazioni", "document.querySelector('.tm-fasce button.tm-bottone')")
        await s.valuta("document.querySelector('.tm-spunta input').click()")
        await s.valuta("document.querySelector('.tm-fasce button.tm-bottone').click()")
        ver(await s.finche("document.body.innerText.includes('Hai già Max')", 5) and "10 gennaio" in await testo("body"), "prima di pagare legge che Max non si rinnova più, e fino a quando c'è", (await testo("body"))[-600:])
        await asyncio.sleep(0.4)
        await foto("4-conferma")
        ver(not s.errori and not await s.fermati(), "nessun errore nella pagina", (s.errori, await s.fermati()))


asyncio.run(tutto())
print(f"{fatti - ko} ok, {ko} fail", flush=True)
os._exit(1 if ko else 0)
