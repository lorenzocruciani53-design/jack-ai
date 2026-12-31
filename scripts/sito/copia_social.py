"""La copia ferma del sito pubblico che sta nei profili social (config.SITO_SOCIAL, Firebase Hosting gratuito).

    python scripts/sito/copia_social.py CARTELLA     # scarica le pagine vere e le prepara
    python scripts/sito/pubblica_social.py CARTELLA CHIAVE.json     # la mette online

Le pagine arrivano dal server vero, quindi si rifa' solo dopo la pubblicazione. Si ferma se manca qualcosa o se resta l'indirizzo vero.
"""
import concurrent.futures as cf
import json
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

VERO, NUOVO = "https://jack-ai-eu.onrender.com", "https://jackspace-app.web.app"
RADICE = pathlib.Path(__file__).resolve().parents[2]
PAGINE = ["/scopri", "/privacy", "/termini", "/vendita", "/note-legali", "/condizioni-team", "/stato"]
FORME = {"text/html": ".html"}


def prendi(p: str):
    r = urllib.request.Request(VERO + p, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "it"})
    for volta in range(4):
        try:
            risposta = urllib.request.urlopen(r, timeout=60)
            break
        except urllib.error.HTTPError as errore:   # 502 e simili: il server sta ripartendo
            if errore.code < 500 or volta == 3:
                raise SystemExit(f"{p}: il server risponde {errore.code}") from None
            time.sleep(5)
    with risposta:
        assert urllib.parse.urlsplit(risposta.url).path == p, f"{p} porta a {risposta.url}"
        return p, risposta.read(), risposta.headers.get_content_type()


def main() -> None:
    fuori = pathlib.Path(sys.argv[1]).resolve()
    pubblica = fuori / "public"
    da_prendere, presi = set(PAGINE), set()
    # I file che il codice chiama componendo il nome (lingue, foto): si prendono tutti.
    elenco = subprocess.run(["git", "ls-files", "static/lingue/*.js", "static/sito-img/*"], cwd=RADICE, capture_output=True, text=True, check=True)
    da_prendere |= {"/" + f for f in elenco.stdout.split()}
    with cf.ThreadPoolExecutor(3) as insieme:
        while da_prendere:
            giro, da_prendere = da_prendere, set()
            presi |= giro
            for p, dati, tipo in insieme.map(prendi, giro):
                if tipo.startswith("text/") or "javascript" in tipo:
                    testo = dati.decode("utf-8")
                    for u in re.findall(r"""(?:href|src|action)=["']([^"'\s]+)|url\(["']?([^"')]+)|["'`](/static/[^"'`\s$?]+\.\w+)""", testo):
                        q = urllib.parse.urlsplit(urllib.parse.urljoin(VERO + p, next(filter(None, u))))
                        if f"{q.scheme}://{q.netloc}" == VERO and "$" not in q.path and re.match(r"/(static/.+\.\w+|scopri(/[\w-]+)?)$", q.path) and q.path not in presi:
                            da_prendere.add(q.path)
                    testo = testo.replace(VERO, NUOVO).replace("https://jackspace.onrender.com", NUOVO)
                    assert "onrender" not in testo, f"{p}: c'è ancora l'indirizzo vero"
                    if p in ("/static/sito-assistenza.js", "/static/sito-avvisami.js"):   # una pagina ferma non riceve messaggi: vanno al server vero (testo semplice: niente domanda prima)
                        testo = testo.replace('fetch("/api/', f'fetch("{VERO}/api/').replace('"Content-Type": "application/json"', '"Content-Type": "text/plain"')
                        assert testo.count(f"{VERO}/api/") == testo.count("text/plain") == 1
                    dati = testo.encode("utf-8")
                f = pubblica / (p[1:] + FORME.get(tipo, ""))
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(dati)
    # All'indirizzo nudo c'e' la presentazione (sul server vero li' c'e' l'entrata, che dai social non si mostra), anche per chi sbaglia pagina.
    for nome in ("index.html", "404.html"):
        (pubblica / nome).write_bytes((pubblica / "scopri.html").read_bytes())
    regole = [{"source": "**", "headers": [{"key": "X-Content-Type-Options", "value": "nosniff"}, {"key": "X-Frame-Options", "value": "DENY"},
                                           {"key": "Referrer-Policy", "value": "strict-origin-when-cross-origin"}]},
              {"source": "/static/**", "headers": [{"key": "Cache-Control", "value": "public, max-age=3600"}]}]
    (fuori / "firebase.json").write_text(json.dumps({"hosting": {"public": "public", "cleanUrls": True, "trailingSlash": False, "headers": regole}}, indent=2), encoding="utf-8")
    print(len(presi), "file pronti in", fuori)


if __name__ == "__main__":
    main()
