"""«Non sono un robot»: quali pagine sono un controllo, e quali ne parlano soltanto (app/pc_pagina.py, verifica). Ogni pagina è fatta come quella vera, coi pezzi che il sito ci mette sempre (31/12/2026).
2 = la pagina intera è un controllo: Jack si ferma e la passa all'utente. 1 = una casella in un modulo. 0 = una pagina come le altre. Browser vero senza finestra, niente rete.   python tests/test_muri.py
E le altre pagine che aspettano l'utente: un accesso, il codice arrivato per SMS, i cookie senza un «no» (app/tocca_a_te.py), lette e raccontate come fa il PC."""
import asyncio
import http.server
import pathlib
import sys
import threading

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
import os  # noqa: E402

for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1")
import pilota  # noqa: E402

from app import avvisi, pc_browser, pc_pagina, tocca_a_te  # noqa: E402

esiti: list[bool] = []
QUADRO = 'width="304" height="78" style="border: 0"'
LUNGO = "<p>" + "Un controllo automatico serve a capire se dall'altra parte c'è una persona, e i siti ne usano di tanti tipi diversi. " * 40 + "</p>"
RISOLTO = '<input type="hidden" name="{}" value="03AFcWeA7">'


def ver(ok, che, visto=""):
    esiti.append(bool(ok))
    print(("OK  " if ok else "FAIL"), che, "" if ok else f"-> {str(visto)[:600]}", flush=True)


# (che pagina è, il suo indirizzo, titolo, dentro, quanto deve dire)
PAGINE = (
    # ---- la pagina intera è un controllo
    ("Cloudflare in italiano", "/", "Ci siamo quasi…", '<h1>negozio.example</h1><p>Verifica di essere un essere umano completando l\'azione di seguito.</p><script src="/cdn-cgi/challenge-platform/h/b/orchestrate/chl_page/v1?ray=1"></script>', 2),
    ("Cloudflare, il testo nuovo", "/", "Un momento…", '<h1>negozio.example</h1><h2>Esecuzione della verifica di sicurezza</h2><script src="/cdn-cgi/challenge-platform/h/g/orchestrate/chl_page/v1"></script>', 2),
    ("Cloudflare in inglese, senza programma", "/", "Just a moment...", "<h1>shop.example</h1><p>Verify you are human by completing the action below.</p>", 2),
    ("Cloudflare appena risolto", "/", "Just a moment...", RISOLTO.format("cf-turnstile-response") + "<h1>shop.example</h1><p>Verification successful. Waiting for shop.example to respond...</p>", 2),
    ("DataDome a tutta pagina", "/", "idealista.it", f'<p id="cmsg">Please enable JS and disable any ad blocker</p><iframe src="/finto?https://geo.captcha-delivery.com/captcha/?initialCid=1&t=fe" width="100%" height="600"></iframe>', 2),
    ("DataDome sopra a una pagina vera", "/", "Case in vendita", LUNGO + '<input placeholder="Dove?"><iframe src="/finto?https://geo.captcha-delivery.com/captcha/?t=fe" style="position: fixed; inset: 0; width: 100%; height: 100%"></iframe>', 2),
    ("HUMAN, «tieni premuto»", "/", "Access to this page has been denied", '<div id="px-captcha" style="height: 100px"></div><p>Press &amp; Hold to confirm you are a human (and not a bot).</p>', 2),
    ("HUMAN sopra a una pagina vera", "/", "Appartamenti", LUNGO + '<div class="px-captcha" style="position: fixed; top: 80px; width: 400px; height: 300px">Press &amp; Hold</div>', 2),
    ("AWS", "/", "Human Verification", '<div id="captcha-container"><awswaf-captcha style="display: block; height: 300px"></awswaf-captcha></div><p>Let\'s confirm you are human. Complete the security check before continuing.</p>', 2),
    ("Amazon", "/", "Amazon.it", '<form action="/errors/validateCaptcha"><h4>Inserisci i caratteri visualizzati nello spazio sottostante</h4><p>Ci dispiace, dobbiamo assicurarci che tu non sia un robot.</p>'
     '<input id="captchacharacters" name="field-keywords" placeholder="Digita i caratteri"><button>Continua con gli acquisti</button></form>', 2),
    ("Google", "/sorry/index", "https://www.google.com/search?q=x", '<p>I nostri sistemi hanno rilevato un traffico insolito proveniente dalla tua rete.</p>', 2),
    ("Google, spuntato", "/sorry/index", "https://www.google.com/search?q=x", RISOLTO.format("g-recaptcha-response") + "<p>I nostri sistemi hanno rilevato un traffico insolito.</p>", 2),
    ("Akamai", "/", "", '<div id="sec-if-cpt-container" style="height: 200px">Powered and protected by Akamai</div>', 2),
    ("Reddit", "/", "Reddit - Prove your humanity", f"<h1>Prove your humanity</h1><p>We're committed to safety and security. But not for bots. Complete the challenge below and let us know you're a real person.</p>", 2),
    ("DDoS-Guard", "/", "DDoS-Guard", "<h1>Checking your browser before accessing negozio.example</h1><p>This process is automatic.</p>", 2),
    ("Vercel", "/", "Vercel Security Checkpoint", "<p>We're verifying your browser</p>", 2),
    ("DuckDuckGo", "/", "gomme invernali at DuckDuckGo", "<input name='q' value='gomme invernali'><p>Unfortunately, bots use DuckDuckGo too. Please complete the following challenge.</p>", 2),
    ("eBay", "/splashui/captcha", "Security Measure", "<p>Please verify yourself to continue</p>", 2),
    ("scritto in italiano, fatto in casa", "/", "Controllo", "<h1>Dimostra di non essere un robot</h1><button>Continua</button>", 2),
    ("«Conferma che sei una persona reale»", "/", "Conferma", "<h1>Conferma che sei una persona reale</h1><button>Continua</button>", 2),
    ("in tedesco", "/", "Einen Moment", "<h1>Bestätigen Sie, dass Sie ein Mensch sind</h1>", 2),
    ("in francese", "/", "Un instant", "<h1>Vérifiez que vous êtes humain</h1>", 2),
    ("in spagnolo", "/", "Un momento", "<h1>Verifica que eres humano</h1>", 2),
    ("solo una casella, e nient'altro", "/", "Scarica il file", f'<p>catalogo-2026.pdf</p><iframe src="/finto?https://www.google.com/recaptcha/api2/anchor?ar=1" {QUADRO}></iframe><button>Scarica</button>', 2),
    # ---- una casella in un modulo: il resto si compila
    ("un accesso con la casella", "/login", "Accedi", f'<input type="email" name="email"><input type="password" name="pw"><iframe src="/finto?https://www.google.com/recaptcha/api2/anchor?ar=1" {QUADRO}></iframe><button>Accedi</button>', 1),
    ("un modulo con hCaptcha", "/contatti", "Contattaci", f'<input name="nome"><textarea name="messaggio"></textarea><iframe src="/finto?https://newassets.hcaptcha.com/captcha/v1/x" {QUADRO}></iframe>', 1),
    ("un'iscrizione con Arkose", "/signup", "Crea il tuo account", f'<input name="email"><iframe src="/finto?https://client-api.arkoselabs.com/fc/gc/" {QUADRO}></iframe>', 1),
    # ---- non è un controllo
    ("Wikipedia che parla dei CAPTCHA", "/wiki/CAPTCHA", "CAPTCHA - Wikipedia", "<h1>CAPTCHA</h1><p>«Non sono un robot»: il termine CAPTCHA indica un test per capire se l'utente è umano.</p>" + LUNGO, 0),
    ("un articolo su «non sono un robot»", "/blog/robot", "Come funziona «Non sono un robot»", "<h1>Perché i siti chiedono di verificare che tu sia umano</h1>" + LUNGO, 0),
    ("il distintivo invisibile", "/", "Negozio", f'<h1>Offerte</h1><iframe src="/finto?https://www.google.com/recaptcha/api2/anchor?size=invisible" {QUADRO}></iframe><a href="/x">Scarpe</a>', 0),
    ("la casella già spuntata", "/", "Scarica il file", RISOLTO.format("g-recaptcha-response") + f'<p>catalogo-2026.pdf</p><iframe src="/finto?https://www.google.com/recaptcha/api2/anchor?ar=1" {QUADRO}></iframe><button>Scarica</button>', 0),
    ("DataDome che ha già detto di no", "/", "Bloccato", '<iframe src="/finto?https://geo.captcha-delivery.com/captcha/?t=bv" width="100%" height="600"></iframe>', 0),
    ("un modulo che lo chiede a parole", "/contatti", "Contattaci", '<label>Il tuo nome <input name="nome"></label><label>Non sono un robot: quanto fa 3 + 4? <input name="somma"></label><button>Invia</button>', 0),
    ("un accesso negato e basta", "/", "Access Denied", "<h1>Access Denied</h1><p>You don't have permission to access this server.</p><p>Reference #18.1</p>", 0),
    ("un sito che sta cercando", "/voli", "Voli per Atene", "<p>Just a moment, we're searching for the best fares...</p>", 0),
    ("un robot da cucina", "/robot", "Robot da cucina in offerta", "<h1>Robot da cucina</h1><p>Il robot che impasta da solo. Verifica che sia disponibile nel tuo negozio.</p><a href='/x'>Aggiungi</a>", 0),
    ("un controllo di sicurezza dell'account", "/security-checkup", "Controllo sicurezza", "<h1>Controllo sicurezza</h1><p>Il tuo account è protetto. Verifica i tuoi dispositivi.</p><button>Continua</button>", 0),
)

MUCCHIO = "<h1>Le notizie di oggi</h1><a href='/a'>Politica</a> <a href='/b'>Sport</a> <a href='/c'>Meteo</a>" + LUNGO
DAVANTI = '<div role="dialog" aria-modal="true" style="position: fixed; inset: 0; background: #fff; z-index: 9">{}</div>'
# (che pagina è, il suo indirizzo, titolo, dentro, che cosa aspetta dall'utente)
ASPETTANO = (
    ("il codice arrivato per SMS", "/verifica", "Verifica il tuo numero", '<h1>Verifica il tuo numero</h1><p>Ti abbiamo mandato un codice al numero che finisce per 12.</p><label>Codice di verifica <input autocomplete="one-time-code" inputmode="numeric"></label>'
     '<button>Conferma</button> <a href="/x">Invia di nuovo</a>', "codice"),
    ("una casella per cifra", "/verifica", "Inserisci il codice di verifica", "<h1>Inserisci il codice di verifica</h1>" + "".join(f'<input maxlength="1" inputmode="numeric" aria-label="Cifra {n}" style="width: 30px">' for n in range(1, 7)) + "<button>Continua</button>", "codice"),
    ("una casella per cifra, senza nome", "/verifica", "Inserisci il codice di verifica", "<h1>Inserisci il codice di verifica</h1><div>" + '<input maxlength="1" inputmode="numeric" style="width: 30px">' * 6 + "</div><button>Continua</button>", "codice"),
    ("il codice in inglese", "/verify", "Check your email", '<h1>Check your email</h1><p>We sent a code to your inbox.</p><input name="code" placeholder="Enter verification code"><button>Verify</button>', "codice"),
    ("il codice già scritto", "/verifica", "Verifica", '<label>Codice di verifica <input autocomplete="one-time-code" value="482913"></label><button>Conferma</button>', ""),
    ("un codice sconto", "/carrello", "Il tuo carrello", '<h1>Carrello</h1><label>Codice sconto <input name="promo"></label><button>Applica</button><button>Vai alla cassa</button>', ""),
    ("il numero di un pacco", "/segui", "Segui la spedizione", '<label>Codice di spedizione <input name="track"></label><button>Cerca</button>', ""),
    ("una prenotazione", "/prenota", "Prenota un tavolo", '<label>Nome <input></label><label>Cognome <input></label><label>Telefono <input type="tel"></label><label>Email <input type="email"></label><button>Prenota</button>', ""),
    ("un accesso", "/login", "Accedi", '<form><label>Email <input type="email" name="email"></label><label>Password <input type="password" name="pw"></label><button>Accedi</button></form>', "accesso"),
    ("i cookie, accetta o abbonati", "/", "Il giornale", MUCCHIO + DAVANTI.format("<h2>Rispettiamo la tua privacy</h2><p>Noi e i nostri 842 partner usiamo i cookie per mostrarti pubblicità su misura.</p><button>Accetta e continua</button> <button>Abbonati a 1 euro</button>"), "cookie"),
    ("i cookie in una striscia in fondo", "/", "Il giornale", MUCCHIO + '<div style="position: fixed; bottom: 0; left: 0; right: 0; height: 60px; background: #eee">Questo sito usa i cookie. <button>Accetta e continua</button></div>', ""),
    ("un riquadro della newsletter", "/", "Il giornale", MUCCHIO + DAVANTI.format("<h2>Iscriviti alla newsletter</h2><p>Le notizie del mattino.</p><button>Iscrivimi</button> <button>Chiudi</button>"), ""),
)


def aspetta(testo):
    """Che cosa ne capisce Jack da quello che gli racconta il PC."""
    return tocca_a_te.che_blocco(testo) or ("cookie" if (m := tocca_a_te._DAVANTI.search(testo)) and avvisi.parla_di_cookie(m["che"]) else "")


class Sito(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        n = self.path.partition("n=")[2]
        dentro = (*PAGINE, *ASPETTANO)[int(n)] if n.isdigit() else None
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(f'<!doctype html><html lang="it"><meta charset="utf-8"><title>{dentro[2]}</title><body>{dentro[3]}</body></html>'.encode() if dentro else b"<!doctype html><body>casella</body>")

    def log_message(self, *a):
        pass


async def prove():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Sito)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    async with pilota.Browser() as b:
        s = await b.scheda()
        for n, (nome, dove, _titolo, _dentro, quanto) in enumerate(PAGINE):
            await s.apri(f"{base}{dove}?n={n}")
            letta = await s.valuta(pc_pagina.chiama("elementi", {}))
            ver(letta["verifica"] == quanto, f"{nome}: {quanto}", letta["verifica"])
        for n, (nome, dove, _titolo, _dentro, che) in enumerate(ASPETTANO, len(PAGINE)):
            await s.apri(f"{base}{dove}?n={n}")
            testo = pc_browser._mostra({"numero": 1}, await s.valuta(pc_pagina.chiama("elementi", {})))
            ver(aspetta(testo) == che, f"{nome}: {che or 'non aspetta niente'}", (aspetta(testo), testo))
        await s.apri(f"{base}/lunga?n={next(i for i, p in enumerate(PAGINE) if p[0].startswith('Wikipedia'))}")
        await s.valuta("document.body.insertAdjacentHTML('beforeend', Array.from({length: 3000}, (_, i) => `<p>Riga ${i} con <a href='#${i}'>un link</a></p>`).join(''))")
        quanto = await s.valuta(f"(() => {{ const J = {pc_pagina.IN_PAGINA}, t = performance.now(); for (let i = 0; i < 5; i++) J.elementi({{}}); return (performance.now() - t) / 5; }})()")
        ver(quanto < 700, "e una pagina lunga si legge lo stesso in un attimo", quanto)
    srv.shutdown()


if not pilota.si_puo():
    print("OK   qui non c'e' un browser da guidare: prova saltata")
    sys.exit(0)
asyncio.run(prove())
print(f"\n{sum(esiti)} su {len(esiti)}")
sys.exit(0 if all(esiti) else 1)
