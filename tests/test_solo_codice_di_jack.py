"""Nelle pagine di Jack gira solo il codice di Jack (app/regole_pagine.py): un testo cattivo finito in una pagina non parte e non manda niente
fuori. E le regole non fermano niente di quello che serve: qui si aprono davvero tutte le pagine, in un browser senza finestra, e si provano
le funzioni che caricano cose particolari (foto, PDF, programmi di Code, chat affiancate, caratteri, lettura della mano).

Se una pagina nuova si ferma, qui c'e' scritto quale regola manca. Un gestore scritto nel tag (onclick="…") non gira piu': si usa
addEventListener. Un pezzo di codice dentro una pagina di static/ va bene cosi' com'e': l'impronta si calcola da sola.
Uso: python tests/test_solo_codice_di_jack.py"""
import os
import pathlib

RADICE = pathlib.Path(__file__).resolve().parents[1]
for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="",
                  CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", BREVO_API_KEY="", INDIRIZZO_APP_PUBBLICATE="", RENDER_EXTERNAL_URL="", SITE_URL="",
                  SECRET_KEY="prova-regole", AMMINISTRATORI="lia@prova.it", JACK_PERSONALE="", R2_ACCESS_KEY_ID="", R2_SECRET_ACCESS_KEY="", R2_ACCOUNT_ID="")
import asyncio
import base64
import fnmatch
import html
import http.server
import json
import re
import socket
import struct
import sys
import threading
import time
import zlib

sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
import pilota  # noqa: E402
import uvicorn  # noqa: E402
from fastapi.responses import HTMLResponse, Response  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import auth, codice, collegamento_pc, config, main, media, pubblicate, regole_pagine, rotte_accesso, rotte_code, siti, storage, users, web_comune  # noqa: E402

ko = fatti = 0


def ver(cond, cosa, extra=""):
    global ko, fatti
    fatti += 1
    if not cond:
        ko += 1
        print("FAIL", cosa, str(extra)[:900], flush=True)


def regola(regole: str, nome: str) -> str:
    return next((r.strip()[len(nome) + 1:] for r in regole.split(";") if r.strip().startswith(nome + " ")), "")


users.registra("lia", "lia@prova.it", "UnaPasswordLunga5", confermata=True)
STATICI = RADICE / "static"

# ------------------------------------------------------------------ le regole, sulla carta
pezzi = regole_pagine._pezzi()
quanti = {codice_ for f in STATICI.rglob("*.html") for cosa, codice_ in re.findall(r"<script(?![^>]*\bsrc=)([^>]*)>(.*?)</script>", f.read_text(encoding="utf-8"), re.S) if "json" not in cosa}
ver(len(pezzi["impronte"].split()) == len(quanti) + 1, "un'impronta per ogni pezzo di codice nelle pagine, piu' quello di lingua.js", (len(quanti), pezzi["impronte"]))
ver(all(pezzi[k].startswith("https://") for k in ("mani", "modello", "python")) and pezzi["mani"].endswith("/") and "@" in pezzi["mani"],
    "gli indirizzi dei servizi si leggono dai file che li usano (vista.js, code.js), con la versione", pezzi)
for f in [*STATICI.rglob("*.html"), *STATICI.glob("*.js")]:
    testo = f.read_text(encoding="utf-8")
    scritti = re.findall(r"""<[a-z][^<>]{0,400}?\son[a-z]{3,20}\s*=\s*\\?["'][^"']{0,60}""", testo) + re.findall(r"""(?:href|src|action)\s*=\s*\\?["']\s*javascript:""", testo, re.I)
    ver(not scritti, f"{f.name}: niente codice dentro un tag (li' non gira piu': addEventListener)", scritti[:3])

c = TestClient(main.app)
regole = c.get("/").headers["content-security-policy"]
codici = regola(regole, "script-src")
ver(codici.startswith("testserver/static/ ") and "unsafe-inline" not in codici and "'self'" not in codici and not re.search(r"(^| )(\*|https:|data:|blob:)( |$)", codici),
    "codice: solo i file di /static/ e i pezzi riconosciuti dall'impronta", codici)
ver([x for x in codici.split() if x.startswith("https:")] == [pezzi["mani"]], "e, di fuori, solo la lettura della mano in quella versione precisa", codici)
ver(regola(regole, "default-src") == "'self'" and regola(regole, "object-src") == "'none'" and regola(regole, "base-uri") == "'self'" and regola(regole, "form-action") == "'self'"
    and regola(regole, "frame-ancestors") == "'self'", "il resto e' chiuso", regole)
for nome in ("default-src", "script-src", "style-src", "font-src", "img-src", "media-src", "connect-src", "frame-src", "worker-src"):
    fuori = {x for x in regola(regole, nome).split() if x.startswith(("http", "*", "ws"))}
    ver(fuori <= {pezzi["mani"], pezzi["modello"], pezzi["python"], "https://fonts.bunny.net"}, f"{nome}: nessun altro sito", fuori)
corte = "object-src 'none'; base-uri 'self'; frame-ancestors 'self'"
for percorso in ("/sw.js", "/static/lingua.js", "/salute"):
    ver(c.get(percorso).headers["content-security-policy"] == corte, f"{percorso}: non e' una pagina, le regole sono quelle corte", c.get(percorso).headers["content-security-policy"])
r = c.get("/p/non-esiste")
ver(r.status_code == 404 and regola(r.headers["content-security-policy"], "frame-ancestors") == "'none'" and "script-src" in r.headers["content-security-policy"], "una pagina che non va in cornice lo dice anche qui", r.headers)
piccola = web_comune.pagina_piccola("Ciao", "").headers["content-security-policy"]
ver(regola(piccola, "frame-ancestors") == "'none'" and regola(piccola, "form-action") == "'self'" and "unsafe-inline" not in regola(piccola, "script-src"), "le pagine di passaggio hanno le stesse regole", piccola)
ver("form-action" not in web_comune.pagina_piccola("Alexa", "", esce=True).headers["content-security-policy"], "dopo «Consenti» si torna da Amazon")
for sito, atteso in {"jack.esempio.it": "jack.esempio.it/static/", "127.0.0.1:8000": "127.0.0.1:8000/static/", "localhost:8000": "localhost:8000/static/", "192.168.1.20:8000": "'self'",
                     "[::1]:8000": "'self'", "": "'self'", "a.it; script-src *": "'self'", "a.it 'unsafe-inline'": "'self'", "a.it/": "'self'"}.items():
    ver(regola(regole_pagine.pagina(sito), "script-src").split()[0] == atteso and regole_pagine.pagina(sito).count(";") == regole.count(";"), f"indirizzo «{sito}»", regole_pagine.pagina(sito)[:200])
# L'indirizzo pulito dei social ripete le sole pagine pubbliche: i loro file si prendono anche da li', in ogni altra pagina no.
vetrina_prima, config.VETRINA = config.VETRINA, "https://vetrina.esempio.it"
ver(all(" vetrina.esempio.it/static/ " in regola(c.get(p).headers["content-security-policy"], "script-src") for p in ("/scopri", "/scopri/piani", "/privacy"))
    and not any("vetrina" in c.get(p).headers["content-security-policy"] for p in ("/", "/stato", "/login", "/p/non-esiste", "/code/riquadro?v=2")), "l'indirizzo pulito vale solo per le pagine pubbliche")
config.VETRINA = vetrina_prima
prima = {k: getattr(config, k) for k in ("R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_ACCOUNT_ID", "HOST_APP", "SITE_URL")}
config.R2_ACCESS_KEY_ID = config.R2_SECRET_ACCESS_KEY = "x"
config.R2_ACCOUNT_ID = "conto"
con_archivio = regole_pagine.pagina("jack.it")
ver(all("https://conto.r2.cloudflarestorage.com" in regola(con_archivio, x) for x in ("img-src", "media-src", "connect-src", "frame-src")) and "cloudflarestorage" not in regola(con_archivio, "script-src"),
    "coi file nell'archivio, foto, video e PDF si vedono anche da li'", con_archivio)
config.HOST_APP, config.SITE_URL = "app.jack.it", "https://jack.it"
ver(regola(regole_pagine.pagina("app.jack.it"), "script-src").startswith("app.jack.it/static/ jack.it/static/ "), "sul dominio delle app «non c'è più» prende i file da quello di Jack")
for k, v in prima.items():
    setattr(config, k, v)
ver("intent://entra" in (t := rotte_accesso._pagina_torna_app("abc").body.decode()) and "/static/torna.js" in t and "<script>" not in t, "«torna nell'app» non ha piu' codice scritto dentro", t[-400:])
r = c.get("/code/riquadro?v=2")
ver(r.headers["content-security-policy"].startswith("sandbox allow-scripts") and "allow-same-origin" not in r.headers["content-security-policy"] and "script-src" not in r.headers["content-security-policy"]
    and r.headers["x-frame-options"] == "SAMEORIGIN" and "immutable" in r.headers["cache-control"], "la pagina dove girano i programmi e' isolata, e solo Jack la mette in cornice", r.headers)
ver("/" + "|".join(x.decode() for x in pubblicate._RICORDA) + "/i" in (STATICI / "code.js").read_text(encoding="utf-8"), "«Avvia» riconosce chi usa la memoria dalle stesse parole di pubblicate.py")

# ------------------------------------------------------------------ col browser vero
bussate: list[str] = []


class Altrove(http.server.BaseHTTPRequestHandler):
    """Il sito di un altro: segna chi arriva, e a chi chiede del codice ne da'."""

    def _segna(self):
        bussate.append(self.path)
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        testo = b"(top.__preso = top.__preso || []).push('codice da fuori')" if self.path.endswith(".js") else b"ok"
        self.send_response(200)
        self.send_header("Content-Type", "text/javascript" if self.path.endswith(".js") else "text/css" if self.path.endswith(".css") else "text/plain")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(testo)))
        self.end_headers()
        self.wfile.write(testo)

    do_GET = do_POST = do_HEAD = do_OPTIONS = _segna

    def log_message(self, *a):
        pass


altro = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Altrove)
threading.Thread(target=altro.serve_forever, daemon=True).start()
FUORI = f"http://127.0.0.1:{altro.server_address[1]}"


def gira(nome):  # il codice cattivo: se gira, si segna
    return f"(top.__preso=top.__preso||[]).push('{nome}')"


VELENO = f"""<script>{gira('script')}</script><script type="module">{gira('modulo')}</script><script src="{FUORI}/a.js"></script><script type="module" src="{FUORI}/b.js"></script>
<script src="/code/anteprima-di-prova/x.js"></script><script src="data:text/javascript,{gira('data')}"></script>
<img src="/niente.png" onerror="{gira('immagine')}"><svg onload="{gira('svg')}"></svg><details open ontoggle="{gira('dettagli')}"></details><video onerror="{gira('video')}"><source src="/niente"></video>
<iframe srcdoc="<script>{gira('cornice scritta')}</script>"></iframe><iframe src="javascript:{gira('cornice javascript')}"></iframe><style onload="{gira('stile')}"></style>
<a id="link" href="javascript:{gira('link')}">link</a><button id="bottone" onclick="{gira('bottone')}">vai</button><a id="ping" href="#x" ping="{FUORI}/ping?d=segreto">ping</a>
<img src="{FUORI}/immagine?d=segreto"><link rel="stylesheet" href="{FUORI}/stile.css"><style>@import url("{FUORI}/importa.css"); .v{{background:url({FUORI}/sfondo?d=segreto)}}@font-face{{font-family:f;src:url({FUORI}/carattere)}}</style>
<p class="v" style="font-family:f">x</p><video src="{FUORI}/video" poster="{FUORI}/copertina"></video><audio src="{FUORI}/audio" preload="auto"></audio><object data="{FUORI}/oggetto"></object><embed src="{FUORI}/embed">
<iframe src="{FUORI}/cornice"></iframe><input type="image" src="{FUORI}/bottone"><svg><image href="{FUORI}/svg"/></svg><link rel="preload" as="script" href="{FUORI}/precarica.js"><link rel="prefetch" href="{FUORI}/dopo">
<form id="modulo" action="{FUORI}/modulo?d=segreto" method="post" target="_blank"><input name="x" value="segreto"></form><picture><source srcset="{FUORI}/scelta"><img src="/x.png"></picture>"""
DOPO = f"""for (const id of ["link", "bottone", "ping"]) document.getElementById(id).click();
modulo.target = "_self"; modulo.submit();
fetch("{FUORI}/chiama?d=segreto", {{ mode: "no-cors" }}).catch(() => {{}}); navigator.sendBeacon("{FUORI}/faro?d=segreto", "x");"""


@main.app.get("/prova-veleno", include_in_schema=False)
def _prova_veleno():
    # Una pagina di Jack in cui, per un errore, e' finito dentro il testo di un altro.
    pagina = web_comune._pagina("non-trovata.html").body.decode()
    return HTMLResponse(pagina.replace("</body>", VELENO + "</body>"))


@main.app.get("/code/anteprima-di-prova/x.js", include_in_schema=False)
def _prova_progetto():
    return Response(gira("file di un progetto"), media_type="text/javascript")  # come /code/anteprima/<gettone>/x.js: allo stesso indirizzo di Jack


def png(lato=8):
    def pezzo(tipo, dati):
        return struct.pack(">I", len(dati)) + tipo + dati + struct.pack(">I", zlib.crc32(tipo + dati))
    return (b"\x89PNG\r\n\x1a\n" + pezzo(b"IHDR", struct.pack(">IIBBBBB", lato, lato, 8, 2, 0, 0, 0))
            + pezzo(b"IDAT", zlib.compress((b"\0" + b"\x20\x80\xf0" * lato) * lato)) + pezzo(b"IEND", b""))


FOTO = media.salva_media("lia", "image/png", png())
PDF = media.salva_media("lia", "application/pdf", b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF")
FOTO, PDF = (x if x.startswith("/") else f"/media/{x}" for x in (FOTO, PDF))
CHAT, ALTRA = (storage.crea_conversazione("lia")["id"] for _ in range(2))
storage.salva_messaggio(CHAT, "user", f"guarda ![foto.png]({FOTO}) ![giro.pdf]({PDF})")
storage.salva_messaggio(CHAT, "assistant", 'Ecco <img src=x onerror="top.__preso=[1]"> **fatto** [link](https://esempio.it)')
storage.salva_messaggio(ALTRA, "user", "ciao")
storage.salva_messaggio(ALTRA, "assistant", "eccomi")
PROGETTO = storage.crea_progetto("lia", "Prova", tipo="codice")["id"]
for nome, testo in {
    "index.html": "<html><head><link rel='stylesheet' href='stile.css'></head><body><h1>Ciao</h1><script src='app.js'></script></body></html>", "stile.css": "h1{color:rgb(1, 2, 3)}",
    "app.js": """const e = [document.compatMode, getComputedStyle(document.querySelector('h1')).color, eval('6*7'), origin];
for (const f of [() => document.cookie, () => parent.document.title]) { try { f(); e.push('SI'); } catch { e.push('no'); } }
localStorage.volte = Number(localStorage.volte || 0) + 1; e.push(...Object.entries(localStorage), ...Object.keys(sessionStorage));
fetch('/api/whoami', { credentials: 'include' }).then((r) => r.text(), () => 'chiuso').then((t) => console.log('conto:', t));
addEventListener('load', () => { console.log('caricata', ...e); if (!location.hash) { location.hash = 'x'; location.reload(); } });""",
    "solo.js": "console.log('da solo', 1 + 1); setTimeout(() => { throw new Error('ahi'); }, 30);", "conti.py": "print(1)"}.items():
    codice.scrivi("lia", PROGETTO, nome, testo)

# Pagine che ricordano quante volte sono state aperte, e dicono che cosa trovano: in un file solo, a pezzi, e una che chiede i dati di un altro.
CONTA = """localStorage.setItem('n', Number(localStorage.getItem('n') || 0) + 1);
const prova = (f) => { try { return f(); } catch (x) { return x.name; } };
addEventListener('load', () => parent.postMessage({ dice: [localStorage.n, Object.keys(localStorage), Object.keys(sessionStorage).length, origin, prova(() => parent.document.title), getComputedStyle(document.body).color].join(' ') }, '*'));"""
INTERA = {"index.html": f"<!DOCTYPE html><title>Conta</title><style>body{{color:rgb(1, 2, 3)}}</style><body><script>{CONTA}</script>"}
A_PEZZI = {"index.html": "<!DOCTYPE html><title>Conta</title><link rel='stylesheet' href='css/stile.css'><body><script src='js/app.js'></script>", "css/stile.css": "body{color:rgb(1, 2, 3)}", "js/app.js": CONTA}
CURIOSA = {"index.html": """<!DOCTYPE html><title>Curiosa</title><script>
addEventListener("message", (e) => { if (e.data.scrivi) parent.postMessage({ ricorda: ["suo", "prima di chiedere"] }, "*"); if (e.data.chiedi) parent.postMessage({ ricordi: e.data.chiedi }, "*"); if (e.data.ricordi) parent.postMessage({ dice: "avuti " + JSON.stringify(e.data.ricordi) }, "*"); });
parent.postMessage({ dice: "curiosa" }, "*");</script>"""}
SALVA = {"index.html": "<!DOCTYPE html><title>Salva</title><script>let x = 0; setInterval(() => localStorage.setItem('suo', ++x), 5); parent.postMessage({ dice: 'salva' }, '*');</script>"}  # di continuo, come un gioco
SUL_PC = {"Intera": INTERA, "A pezzi": A_PEZZI, "Curiosa": CURIOSA, "Salva": SALVA}


async def _pc_finto(utente, pc, azione, argomenti=None, attesa=0):
    file, p = SUL_PC.get((argomenti or {}).get("cartella"), {}), (argomenti or {}).get("percorso")
    if azione == "cerca_file":
        return {"ok": True, "testo": "\n".join(f for f in file if fnmatch.fnmatch(f, argomenti["nome"]))}
    if azione == "grezzo":
        await asyncio.sleep(0.3 if file is CURIOSA else 0)  # un PC lento: intanto nel riquadro c'e' ancora la pagina di prima
        return {"ok": True, "percorso": p, "b64": base64.b64encode(file[p].encode()).decode()} if p in file else {"ok": False, "errore": "Non c'e'."}
    return {"ok": True, "file": [], "voci": []}


collegamento_pc.chiedi = _pc_finto

with socket.socket() as s_:
    s_.bind(("127.0.0.1", 0))
    porta = s_.getsockname()[1]
servitore = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=porta, log_level="error", lifespan="off"))
threading.Thread(target=servitore.run, daemon=True).start()
for _ in range(200):
    if servitore.started:
        break
    time.sleep(0.05)
B = f"http://127.0.0.1:{porta}"
FUORI_CASA = ["/", "/?modo=registrati", "/password-dimenticata", "/scopri", *(f"/scopri/{x}" for x in ("funzioni", "team", "artigiani", "professionisti", "studenti", "attivita", "piani", "novita", "sicurezza", "aiuto")),
              "/scarica", "/privacy", "/termini", "/vendita", "/note-legali", "/condizioni-team", "/non-esiste", "/condiviso/non-esiste"]
DENTRO = ["/chat", "/chat?finestra=1", "/code", "/code?finestra=1", "/team", f"/chat?c={CHAT}"]


async def tutto():
    async with pilota.Browser("--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream") as b:
        schede = [await b.scheda() for _ in range(4)]
        s = schede[0]
        conto = {auth.COOKIE_NAME: auth.create_session_token("lia")}

        async def pulita(scheda, cosa):
            fermati = await scheda.fermati()
            ver(not fermati and not scheda.errori, f"{cosa}: le regole non fermano niente", (fermati, scheda.errori))
            await scheda.valuta("window.__fermati = []")
            scheda.errori.clear()

        async def apri_tutte(percorsi, lingua, biscotti=None):
            await s.apri(B + "/salute", attesa=0)
            await s.valuta(f"localStorage.setItem('jack-lingua-app', '{lingua}')")
            da_fare = list(percorsi)

            async def una(scheda):
                while da_fare:
                    percorso = da_fare.pop(0)
                    await scheda.apri(B + percorso, biscotti)
                    await pulita(scheda, f"{percorso} ({lingua})")
                    ver(len(await scheda.valuta("document.body.innerText") or "") > 40, f"{percorso} ({lingua}): la pagina c'e'")
                    if lingua != "it" and not percorso.startswith(("/privacy",)):
                        ver(await scheda.valuta("document.documentElement.lang") == lingua and await scheda.valuta("!!window.JACK_LINGUA && traduciTesto('Annulla') !== 'Annulla'"), f"{percorso}: tradotta in «{lingua}»")
            await asyncio.gather(*map(una, schede))

        # Senza accesso, poi dentro; anche in un'altra lingua (li' lingua.js scrive un pezzo di codice nella pagina).
        await apri_tutte(FUORI_CASA, "it")
        await apri_tutte(["/", "/scopri", "/scarica", "/non-esiste"], "en")
        await apri_tutte(DENTRO, "it", conto)
        await apri_tutte(["/chat", "/code", "/team"], "ar", conto)
        await s.apri(B + "/salute", attesa=0)
        await s.valuta("localStorage.setItem('jack-lingua-app', 'it')")
        await s.manda("Page.bringToFront")

        # Senza i suoi file il sito si vede lo stesso, fermo (prima lo decideva un «onerror» scritto nel tag).
        await s.manda("Network.setBlockedURLs", urls=["*/static/sito.js*", "*/static/sito-giornata.js*"])
        await s.apri(B + "/scopri")
        ver(await s.valuta("document.documentElement.className.match(/\\b(js|viva)\\b/)") is None, "senza i suoi file il sito resta fermo ma intero", await s.valuta("document.documentElement.className"))
        await s.manda("Network.setBlockedURLs", urls=[])

        # --- la chat: foto, PDF, impostazioni, e quello che arriva da fuori
        await s.apri(f"{B}/chat?c={CHAT}", conto, quando="document.querySelector('.riga img.media-generato')?.naturalWidth")
        ver(await s.valuta("document.querySelector('.riga img.media-generato')?.naturalWidth") == 8 and await s.valuta("window.__preso === undefined && !document.querySelector('.riga.jack img')"),
            "la foto si vede, e un testo che sembra codice resta un testo")
        await s.valuta(f"apriOverlayMedia('giro.pdf', '{PDF}', 'pdf')")
        await s.finche("document.querySelector('#overlay-media-contenuto iframe')?.contentDocument?.contentType === 'application/pdf'", 5)
        ver(await s.valuta("document.querySelector('#overlay-media-contenuto iframe').contentDocument?.contentType") == "application/pdf", "il PDF si apre dentro la chat")
        await s.valuta("chiudiOverlayMedia()")
        await pulita(s, "foto e PDF")
        for sezione in ("account", "aspetto", "voce", "connettori", "team", "notifiche", "privacy", "abbonamento", "credito", "gestione"):
            await s.valuta(f"apriImpostazioni('{sezione}')")
            await asyncio.sleep(0.15)
        await s.finche("document.querySelector('#imp-contenuto')", 3)
        await s.valuta("apriImpostazioni('connettori')")
        await s.finche("document.querySelectorAll('.conn-icona img').length > 5")
        await pulita(s, "impostazioni")
        await s.valuta("document.querySelectorAll('.conn-icona img').forEach((i) => { i.loading = 'eager'; })")
        ver(await s.finche("[...document.querySelectorAll('.conn-icona img')].every((i) => i.naturalWidth)"), "le icone delle app si vedono")
        await s.valuta("JackVista.apri()")
        await asyncio.sleep(1)
        await s.valuta("JackVista.chiudi()")
        await pulita(s, "fotocamera")
        ver(await s.valuta("eval('6*7')", come_la_pagina=True) == 42, "il programma per computer puo' ancora parlare con la pagina (pywebview usa eval)")
        ver(await s.valuta("navigator.serviceWorker.ready.then((r) => !!r.active)"), "il file che tiene Jack anche senza rete parte")
        # Quello che arriva da fuori: qui la rete non c'e' (non rispondono), ma le regole devono lasciarli passare.
        await s.valuta(f"""(async () => {{ await import("{pezzi['mani']}vision_bundle.mjs").catch(() => {{}}); for (const u of ["{pezzi['mani']}wasm/x.wasm", "{pezzi['modello']}", "{pezzi['python']}pyodide.js"]) await fetch(u).catch(() => {{}});
            await new Promise((ok) => {{ const l = document.createElement("link"); l.rel = "stylesheet"; l.href = "{siti.CARATTERI.format('inter')}"; l.onload = l.onerror = ok; document.head.append(l); }}); }})()""")
        await pulita(s, "mano, Python e caratteri delle bozze")
        # Le chat affiancate sono pagine di Jack in una cornice.
        await s.valuta(f"JackFinestre.accanto({{ id: '{ALTRA}', title: 'Altra' }})")
        accanto = await s.finche("[...document.querySelectorAll('iframe.rq-telaio')].some((f) => f.contentDocument?.querySelector('.riga.jack'))", 15)
        ver(accanto, "una chat si apre accanto all'altra", "" if accanto else (await s.valuta("""JSON.stringify([innerWidth, innerHeight, document.body.innerText.slice(-200),
            ...[...document.querySelectorAll("iframe")].map((f) => [f.className, f.src, f.contentDocument?.readyState, f.contentDocument?.body?.innerText.slice(0, 300)])])"""), s.errori, s.console[-6:]))
        await pulita(s, "chat affiancate")

        # --- Code: i programmi girano nella loro pagina
        await s.apri(f"{B}/code", conto)
        await s.valuta(f"dispatchEvent(new CustomEvent('jack-progetto', {{ detail: {{ id: '{PROGETTO}', nome: 'Prova', tipo: 'codice' }} }}))")
        await s.finche("document.querySelectorAll('#pc-file button').length > 4")
        consolle = "document.getElementById('pc-console').textContent"
        await s.valuta("document.getElementById('pc-avvia').click()")
        await s.finche(f"({consolle}.match(/caricata/g) || []).length === 2 && {consolle}.includes('conto:')")
        uscito = await s.valuta(consolle)
        ver(uscito.count("caricata CSS1Compat rgb(1, 2, 3) 42 null") == 2, "Code: la pagina gira, col suo stile e i suoi file, anche se si ricarica da sola", uscito)
        ver('no no ["volte","1"]' in uscito and "SI" not in uscito and "conto: chiuso" in uscito and "lia" not in uscito and "jack" not in uscito, "e non vede niente di Jack: ne' i biscotti, ne' la pagina, ne' l'account, ne' i suoi dati", uscito)
        ver('no no ["volte","2"]' in uscito, "ma i suoi, di dati, li ritrova", uscito)
        for nome, atteso in (("solo.js", "ahi"), ("conti.py", "Non riesco a caricare Python")):
            await s.valuta(f"[...document.querySelectorAll('#pc-file *')].filter((e) => e.textContent.trim() === '{nome}').pop().click()")
            await s.valuta("document.getElementById('pc-avvia').click()")
            ver(await s.finche(f"{consolle}.includes('{atteso}')", 20), f"Code: {nome}", await s.valuta(consolle))
        await pulita(s, "Code")
        vera, rotte_code._RIQUADRO = rotte_code._RIQUADRO, "<p>la pagina d'errore del browser</p>"
        await s.manda("Network.clearBrowserCache")
        await s.valuta("[...document.querySelectorAll('#pc-file *')].filter((e) => e.textContent.trim() === 'solo.js').pop().click()")
        await s.valuta("document.getElementById('pc-avvia').click()")
        ver(await s.finche(f"{consolle}.includes('Connessione assente')", 8), "senza rete lo dice, invece di restare vuota", await s.valuta(consolle))
        rotte_code._RIQUADRO = vera
        await s.manda("Network.clearBrowserCache")
        await s.valuta("document.getElementById('pc-avvia').click()")
        ver(await s.finche(f"{consolle}.includes('ahi')", 8) and "Connessione assente" not in await s.valuta(consolle), "e quando torna si riparte", await s.valuta(consolle))
        await s.apri(f"{B}/code/riquadro?v=2", attesa=0.2)
        await s.valuta("window.postMessage({ riquadro: '<b>preso</b>' }, '*')")
        await asyncio.sleep(0.3)
        ver(await s.valuta("document.body ? document.body.innerText : ''") == "", "aperta da sola, la pagina dei programmi resta vuota", await s.valuta("document.documentElement.outerHTML"))

        # --- le pagine in prova ricordano, con «Avvia» e nel pannello accanto alla chat: ogni progetto i suoi dati, finche' la scheda di Jack resta aperta
        p = await b.scheda()
        await p.manda("Page.addScriptToEvaluateOnNewDocument", source='window.__dice = []; addEventListener("message", (e) => { if (e.data && e.data.dice) __dice.push(e.data.dice); });')
        su_jack, sul_pc = {}, {}
        for nome, file in SUL_PC.items():
            su_jack[nome], sul_pc[nome] = (storage.crea_progetto("lia", nome, tipo="codice")["id"] for _ in range(2))
            collegamento_pc.imposta_luogo("lia", sul_pc[nome], "pc-finto", nome)
            for k, v in file.items():
                codice.scrivi("lia", su_jack[nome], k, v)

        async def detto(cosa: str = "1") -> str:
            await p.valuta(cosa)
            await p.finche("__dice.length")
            return " | ".join(await p.valuta("__dice.splice(0)"))

        async def entra(nome: str, pc: bool = False):
            luogo = f", luogo: {{ pc: 'pc-finto', cartella: '{nome}', pc_nome: 'PC1' }}" if pc else ""
            await p.valuta(f"dispatchEvent(new CustomEvent('jack-progetto', {{ detail: {{ id: '{(sul_pc if pc else su_jack)[nome]}', nome: '{nome}', tipo: 'codice'{luogo} }} }}))")
            if not pc:
                await p.finche(f"document.querySelectorAll('#pc-file button').length > {len(SUL_PC[nome])}")
        AVVIA, RICARICA = "document.getElementById('pc-avvia').click()", "document.querySelector('#pannello-pc .pp-ricarica').click()"
        APRI = "if (document.getElementById('pannello-pc').hidden) { document.getElementById('btn-pannello-pc').click(); [...document.querySelectorAll('#menu-contestuale .voce-menu')].find((b) => b.textContent.trim() === 'Browser').click(); }"
        visto = "{} n 0 null SecurityError rgb(1, 2, 3)".format  # la volta, i suoi dati e basta, isolata, col suo stile
        await p.apri(f"{B}/code", conto)
        for nome in ("Intera", "A pezzi"):
            await entra(nome)
            volte = [await detto(AVVIA) for _ in range(2)]
            ver(volte == [visto(1), visto(2)], f"«Avvia», {nome}: premuto di nuovo ritrova i suoi dati, e quelli di nessun altro", volte)
        await p.apri(f"{B}/code", conto)
        await entra("Intera")
        ver((volta := await detto(AVVIA)) == visto(3), "e anche se Jack si ricarica", volta)
        for nome in ("Intera", "A pezzi"):
            await entra(nome, pc=True)
            volte = [await detto(APRI), await detto(RICARICA)]
            ver(volte == [visto(1), visto(2)], f"l'anteprima nel pannello, {nome}: ricaricata ritrova i suoi dati, e quelli di nessun altro", volte)
        await p.valuta("postMessage({ ricorda: ['n', '900'] }, '*')")
        ver((volta := await detto(RICARICA)) == visto(3), "chi non e' nel riquadro non ci scrive niente", volta)
        await entra("Salva", pc=True)
        await detto()
        await asyncio.sleep(0.1)
        await entra("Curiosa", pc=True)
        await detto()
        chiedi = "document.querySelector('#pannello-pc iframe').contentWindow.postMessage({{ chiedi: {} }}, '*')".format
        suo = "document.querySelector('#pannello-pc iframe').src.replace(location.origin, '')"
        di_un_altro = suo + f".replace('{sul_pc['Curiosa']}', '{sul_pc['Intera']}')"
        avuti = await detto("document.querySelector('#pannello-pc iframe').contentWindow.postMessage({ scrivi: 1 }, '*'); " + "; ".join(map(chiedi, (di_un_altro, "'/code/riquadro'", suo))))
        ver(avuti == "avuti []", "chi c'e' non si fa dare i dati di un altro progetto, e quelli che la pagina di prima salvava intanto non finiscono tra i suoi", avuti)
        ver(sorted(await p.valuta("Object.keys(sessionStorage).filter((k) => k.startsWith('jack-prova:'))")) == sorted(f"jack-prova:{x}" for x in (su_jack["Intera"], su_jack["A pezzi"], sul_pc["Intera"], sul_pc["A pezzi"], sul_pc["Salva"]))
            and await p.valuta("[...document.querySelectorAll('#pc-cornice, #pannello-pc iframe')].map((f) => f.sandbox.contains('allow-scripts') && !f.sandbox.contains('allow-same-origin')).join()") == "true,true",
            "una voce per progetto, e i riquadri restano isolati", await p.valuta("Object.keys(sessionStorage)"))
        await pulita(p, "le pagine in prova")

        # --- la pagina avvelenata: non gira niente e non esce niente. E la controprova: senza le regole girerebbe eccome.
        async def avvelenata():
            bussate.clear()
            await s.apri(f"{B}/prova-veleno", attesa=1)
            await s.valuta(DOPO)
            await asyncio.sleep(1)
            return await s.valuta("window.__preso || []") if "prova-veleno" in (await s.valuta("location.pathname") or "") else []
        presi = await avvelenata()
        ver(presi == [] and not bussate, "un testo cattivo finito in una pagina di Jack non gira e non manda niente fuori", (presi, bussate))
        ver(len(await s.fermati()) > 25, "(lo ferma il browser, pezzo per pezzo)", await s.fermati())
        vere, regole_pagine.pagina = regole_pagine.pagina, lambda *a, **k: corte
        try:
            bussate.clear()
            await s.apri(f"{B}/prova-veleno", attesa=1.5)
            presi = set(await s.valuta("window.__preso || []"))
            await s.valuta(DOPO.replace("modulo.submit();", ""))
            await asyncio.sleep(1)
            ver(len(presi) >= 11 and "file di un progetto" in presi and len({x.split("?")[0] for x in bussate}) >= 14, "(la controprova: senza le regole il codice gira e i dati escono)", (sorted(presi), bussate))
        finally:
            regole_pagine.pagina = vere


if pilota.si_puo():
    asyncio.run(asyncio.wait_for(tutto(), 170))
else:
    print("(qui un browser non parte: la parte col browser vero e' saltata)")
print(f"{fatti - ko} su {fatti}" + (" - TUTTO OK" if not ko else " - QUALCOSA NON VA"), flush=True)
os._exit(1 if ko else 0)  # il server gira in un thread: uscire normalmente lo aspetterebbe
