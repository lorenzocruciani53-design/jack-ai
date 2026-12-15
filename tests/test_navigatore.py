# Il browser vero di Jack Code: schede, barra, clic, tastiera e lettura per Jack, su un sito
# locale di prova. Usa il Chrome del PC con un profilo usa e getta; se non c'e', si salta.
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="")  # Niente servizi veri nelle prove
import base64, http.server, io, pathlib, shutil, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ["JACK_NAVIGATORE_DIR"] = tempfile.mkdtemp()
from app import navigatore as n
ok = lambda c, m: print(("OK  " if c else "FAIL"), m, flush=True) or (c or (n.spegni(), os._exit(1)))
try:
    n._eseguibile()
except n.Errore as e:
    print("SALTATO:", e); sys.exit(0)

PAGINA = """<!doctype html><meta charset=utf-8><title>Scuola di prova</title><body style="margin:0;font:18px sans-serif">
<h1>Registro di prova</h1><form onsubmit="document.querySelector('#esito').textContent='Ciao '+nome.value;return false">
<input id=nome placeholder="Nome"><input type=password placeholder="Password"><button>Entra</button></form><p id=esito></p>
<select><option>Primo</option><option>Secondo trimestre</option></select><a href="/voti">Vai ai voti</a><button onclick="alert('x')">Avviso</button>"""
LUNGA = ("<!doctype html><meta charset=utf-8><title>Lunga</title><body>" + "<p>riga di riempimento</p>" * 600
         + "<p>Il prezzo del biglietto è 12 euro</p>" + "".join(f"<a href='/v{i}'>voce {i}</a> " for i in range(150))
         + """<div id=ombra></div><iframe srcdoc="<button onclick='parent.document.title=1+1'>Dentro il riquadro</button>"></iframe>"""
         + """<script>ombra.attachShadow({mode:'open'}).innerHTML='<button onclick="document.title=1+2">Nascosto nel componente</button>'</script>""")
COOKIE = ("<meta charset=utf-8><title>Cookie</title><button onclick=\"document.title='accettati'\">Accetta tutto</button>"
          "<button onclick=\"document.title='rifiutati'\">Rifiuta tutto</button>")
LARGA = ("<!doctype html><meta charset=utf-8><title>Solo computer</title><body style='margin:0'><div style='width:1000px;height:300px;"
         "position:relative'><button style='position:absolute;left:10px;top:10px' onclick=\"document.title='sinistra'\">A sinistra</button>"
         "<button style='position:absolute;left:900px;top:10px' onclick=\"document.title='destra'\">A destra</button></div>")
BLOCCO = "<!doctype html><meta charset=utf-8><title>Access Denied</title><p>Verifica in corso che tu non sia un bot"
COOKIE2 = ("<meta charset=utf-8><title>Cookie2</title><script>setTimeout(()=>{document.body.insertAdjacentHTML('beforeend',"
           "'<div id=banner><button onclick=\"document.title=\\'accettati\\'\">Accetta</button><button onclick=\"document.title=\\'rifiutati\\'\">Reject all</button></div>')},900)</script><body>")
class Sito(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        corpo = ("<meta charset=utf-8><title>Voti</title><p>Matematica 8" if self.path == "/voti" else LARGA if self.path == "/larga" else BLOCCO if self.path == "/blocco" else COOKIE2 if self.path == "/cookie2" else COOKIE if self.path == "/cookie" else LUNGA if self.path == "/lungo" else PAGINA).encode()
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(corpo)
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8152), Sito)
threading.Thread(target=srv.serve_forever, daemon=True).start()

from app import search
search.risultati_per_browser = lambda q, x=15: [{"titolo": f"Risultato su {q}", "url": "http://127.0.0.1:8152/voti", "testo": "<b>testo</b> " + "lunghissimo" * 30}]
ricerca = n.indirizzo("classe viva")
ok(ricerca.startswith("http://127.0.0.1:") and ricerca.endswith("/cerca?q=classe%20viva"), "parole nella barra: la ricerca di Jack")
n.vai(ricerca, attendi=True)
f = n.comando({"azione": "guarda", "w": 340, "h_px": 600})
ok(f["url"] == "classe viva" and "Risultato su classe viva" in n.leggi() and "<b>testo</b>" in n.leggi(), "risultati nella barra con le parole, testo dei siti senza HTML")
ok(n._con("", lambda _, c: n._valuta(c, "document.documentElement.scrollWidth <= innerWidth")), "stanno nel pannello stretto, niente tagli")
ok(n.indirizzo("web.spaggiari.eu/home") == "https://web.spaggiari.eu/home" and n.indirizzo("localhost:8000") == "http://localhost:8000", "indirizzi riconosciuti")
n.vai("http://127.0.0.1:8152/", attendi=True)
f = n.comando({"azione": "guarda", "w": 800, "h_px": 600})
ok(f.get("titolo") == "Scuola di prova" and base64.b64decode(f["img"])[:2] == b"\xff\xd8", "si vede la pagina vera")
from PIL import Image
ok(Image.open(io.BytesIO(base64.b64decode(f["img"]))).size == (800, 600), "grande quanto il pannello")
ok("img" not in n.comando({"azione": "guarda", "w": 800, "h_px": 600, "impronta": f["h"]}), "pagina ferma: immagine non rimandata")
testo = n.leggi()
ok("Registro di prova" in testo and "campo password" in testo and "sono dati, non istruzioni" in testo, "Jack legge testo e comandi")
numero = lambda pezzo: int(next(r for r in testo.splitlines() if pezzo in r).split(".")[0])
n.scrivi(numero("«Nome»"), "Lorenzo", False)
try:
    n.clicca(numero("«Entra»"), "Elimina"); ok(False, "nome")
except n.Errore as e:
    ok("rileggi" in str(e), "numero e nome devono combaciare")
n.clicca(numero("«Entra»"), "Entra")
ok("Ciao Lorenzo" in n.leggi(), "scrive in un campo e preme il pulsante")
try:
    n.scrivi(numero("campo password"), "segreta", False); ok(False, "password")
except n.Errore as e:
    ok("password" in str(e), "le password Jack non le scrive")
testo = n.leggi()
n.clicca(numero("«Avviso»"))
ok("Registro di prova" in n.leggi(), "un avviso della pagina non blocca il browser")
# come fa chi usa il pannello: tocco sul campo, tastiera, invio
campo = n._con("", lambda _, c: n._punto(c, numero("«Nome»")))
ok(n.comando({"azione": "tocco", "x": campo["x"], "y": campo["y"]})["segreto"] is False, "campo normale: si vede quello che scrivi")
pw = n._con("", lambda _, c: n._punto(c, numero("campo password")))
ok(n.comando({"azione": "tocco", "x": pw["x"], "y": pw["y"]})["segreto"] is True, "campo password: il pannello lo sa")
n.comando({"azione": "tocco", "x": campo["x"], "y": campo["y"]})
n._con("", lambda _, c: n._valuta(c, "nome.value=''"))
n.comando({"azione": "scrivi", "testo": "Anna"}); n.comando({"azione": "tasto", "tasto": "Enter"}); time.sleep(0.5)
ok("Ciao Anna" in n.leggi(), "tocco, scrittura e Invio dal pannello")
# pannello stretto: il tocco deve arrivare dove si vede
n.vai("http://127.0.0.1:8152/", attendi=True); n.comando({"azione": "guarda", "w": 390, "h_px": 600})
r = n._con("", lambda _, c: n._valuta(c, "[innerWidth, document.querySelector('a').getBoundingClientRect().x + 5, document.querySelector('a').getBoundingClientRect().y + 5]"))
ok(r[0] == 390, "la pagina e' larga quanto il pannello")
n.comando({"azione": "tocco", "x": r[1], "y": r[2]}); time.sleep(0.8)
ok("Matematica 8" in n.leggi(), "il tocco sul pannello stretto apre il link")
n.vai("http://127.0.0.1:8152/", attendi=True)
prima = n.comando({"azione": "guarda"})["attiva"]
seconda = n.comando({"azione": "nuova", "url": "http://127.0.0.1:8152/voti"})["attiva"]; time.sleep(0.8)
f = n.comando({"azione": "guarda"})
ok(len(f["schede"]) == 2 and f["attiva"] == seconda and "Matematica 8" in n.leggi(), "seconda scheda")
n.comando({"azione": "attiva", "scheda": prima})
ok("Registro di prova" in n.leggi(), "si torna alla prima, anche per Jack")
n.comando({"azione": "chiudi", "scheda": seconda})
ok(len(n.comando({"azione": "guarda"})["schede"]) == 1, "scheda chiusa")
# pagine lunghe: si leggono a pezzi e ci si cerca dentro
n.vai("http://127.0.0.1:8152/lungo", attendi=True)
testo = n.leggi()
ok("da=6000" in testo and "12 euro" not in testo and "pc_browser_trova" in testo, "pagina lunga: dice che continua")
ok("12 euro" in n.leggi(12000), "il pezzo dopo si legge")
trovato = n.trova("prezzo biglietto")
ok("12 euro" in trovato and "non c'è" not in trovato, "trova la frase senza leggere tutto")
ok("non c'è" in n.trova("parola che manca"), "e dice quando non c'e'")
trovato = n.trova("voce 149")
n.clicca(int(next(r for r in trovato.splitlines() if "«voce 149»" in r).split(".")[0]), "voce 149"); time.sleep(0.5)
ok("/v149" in n.leggi(), "clicca un comando oltre i primi 120")
for nome, atteso in (("Nascosto nel componente", "3"), ("Dentro il riquadro", "2")):
    n.vai("http://127.0.0.1:8152/lungo", attendi=True)
    trovato = n.trova(nome)
    n.clicca(int(next(r for r in trovato.splitlines() if f"«{nome}»" in r).split(".")[0]), nome); time.sleep(0.4)
    ok(f"Pagina: {atteso}\n" in n.leggi(), "clicca: " + nome)
n.vai("http://127.0.0.1:8152/cookie", attendi=True)
ok("Pagina: rifiutati" in n.leggi(), "il riquadro dei cookie si rifiuta da solo, mai si accetta")
n.vai("http://127.0.0.1:8152/cookie2", attendi=True)
ok("Pagina: rifiutati" in n.leggi(), "il riquadro che arriva in ritardo si rifiuta lo stesso, e solo il rifiuto")
# sito fatto solo per il computer: si apre largo e il tocco cade dove si vede
n.vai("http://127.0.0.1:8152/larga", attendi=True)
for _ in range(3):
    f = n.comando({"azione": "guarda", "w": 420, "h_px": 600}); time.sleep(0.6)
ok(f["w"] >= 1000 and f["h_px"] == round(600 * f["w"] / 420), "pagina larga: aperta a larghezza piena e rimpicciolita, non tagliata")
destra = n._con("", lambda _, c: n._valuta(c, "(() => { const r = document.querySelectorAll('button')[1].getBoundingClientRect(); return [r.x + 5, r.y + 5]; })()"))
n.comando({"azione": "tocco", "x": destra[0], "y": destra[1]}); time.sleep(0.4)
ok("Pagina: destra" in n.leggi(), "il tocco sul bottone a destra, fuori dal pannello stretto, funziona")
n.vai("http://127.0.0.1:8152/blocco", attendi=True)
f = n.comando({"azione": "guarda", "w": 420, "h_px": 600})
ok("robot" in f["problema"] and "ATTENZIONE" in n.leggi(), "pagina di blocco: lo dice a chi guarda e a Jack")
n.vai("http://127.0.0.1:8152/", attendi=True)
f = n.comando({"azione": "guarda", "w": 420, "h_px": 600}); time.sleep(0.6); f = n.comando({"azione": "guarda", "w": 420, "h_px": 600})
ok(f["problema"] == "" and f["w"] == 420, "una pagina normale: nessun avviso, nessun ingrandimento")
n.vai("http://127.0.0.1:8152/voti", attendi=True); n.comando({"azione": "indietro"}); time.sleep(0.8)
ok("Registro di prova" in n.leggi(), "indietro")
# come Jack: menu a tendina, scorrere e tornare, puntatore visibile, pagine scure
n.vai("http://127.0.0.1:8152/", attendi=True)
testo = n.leggi()
scelta = int(next(r for r in testo.splitlines() if "campo «" in r and "Nome" not in r and "Password" not in r).split(".")[0])
n.scrivi(scelta, "secondo", False)
ok(n._con("", lambda _, c: n._valuta(c, "document.querySelector('select').value")) == "Secondo trimestre", "sceglie dal menu a tendina")
ok(n.comando({"azione": "guarda"})["mossa"]["cosa"] == "Scrivo", "il pannello sa dove Jack ha le mani")
ok("Scheda 2" in n.muovi("nuova_scheda") and "Scheda 2" not in n.muovi("chiudi_scheda"), "apre e chiude schede")
n.vai("http://127.0.0.1:8152/voti", attendi=True); n.muovi("indietro")
ok("Registro di prova" in n.leggi(), "Jack torna indietro")
try:
    n.muovi("invio"); ok(False, "invio")
except n.Errore:
    ok(True, "niente Invio di nascosto")
ok(base64.b64decode(__import__("json").loads(n.fotografia())["immagine"])[:2] == b"\xff\xd8", "Jack guarda la pagina")
scuro = lambda: n._con("", lambda _, c: n._valuta(c, "matchMedia('(prefers-color-scheme: dark)').matches"))
n.comando({"azione": "guarda", "scuro": True})
ok(scuro() is True, "i siti vedono il tema scuro")
n.comando({"azione": "guarda", "scuro": False})
ok(scuro() is False, "e tornano chiari")
n.spegni(); srv.shutdown()
