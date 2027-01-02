"""Le app e i giochi che scrive Jack, aperti in un browser vero e usati: il tocco arriva alla casella giusta, le carte sono mischiate,
un gestionale segna un ordine. E la prova che Jack fa da solo si accorge di quello che non va. (31/12/2026: un memory uscito rotto.)"""
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
for riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else []:
    if m := re.match(r"\s*([A-Z0-9_]+)\s*=", riga):
        os.environ[m[1]] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")

import pagina_vera  # noqa: E402
from app import opere, rotte_opere, siti  # noqa: E402

male = 0


def ok(cosa, vero, extra=""):
    global male
    male += not vero
    print("OK  " if vero else "FAIL", cosa, "" if vero else str(extra)[:400])


BROWSER = pagina_vera.trova_browser()


def usa(corpo: str, js: str, prova: str, css: str = "") -> dict:
    """Apre l'app com'e' per l'utente e ci gira dentro `prova` (che ritorna un oggetto)."""
    c = siti.pulisci({"titolo": "Prova", "nome": "Prova", "stili": ["studio"], "sezioni": [{"t": "testo", "testo": "Prova."}]}, "app", {"sezioni": []})
    pagina = siti.pagina_app(c, "studio", {"nome": "", "motto": "", "css": css, "corpo": corpo, "js": js})
    coda = ("<script>window.__e=[];addEventListener('error',e=>__e.push(e.message));addEventListener('load',()=>setTimeout(async()=>{let r;try{r=await(async()=>{" + prova +
            "})()}catch(x){r={rotto:String(x)}}const p=document.createElement('pre');p.id='esito';p.textContent=JSON.stringify({...r,errori:__e});document.body.append(p)},400))</script>")
    testa = pagina.lower().find("<head>") + 6
    cartella = pathlib.Path(tempfile.mkdtemp(prefix="jack-app-"))
    try:
        (cartella / "p.html").write_text(pagina[:testa] + coda + pagina[testa:], encoding="utf-8")
        r = subprocess.run([BROWSER, "--headless=new", "--force-prefers-no-reduced-motion", "--disable-gpu", "--no-sandbox", "--no-first-run", "--disable-extensions", f"--user-data-dir={cartella / 'profilo'}", "--window-size=500,900",
                            "--virtual-time-budget=6000", "--dump-dom", (cartella / "p.html").as_uri()], capture_output=True, timeout=60)
        m = re.search(r'<pre id="esito">(.*?)</pre>', r.stdout.decode("utf-8", "replace"), re.S)
        return json.loads(html.unescape(m[1])) if m else {"rotto": "nessun esito"}
    finally:
        shutil.rmtree(cartella, ignore_errors=True)


GIOCO = """const t = J.tela(4, 4, disegna); let carte = []; window.toccate = [];
function disegna() { t.pulisci(); for (let i = 0; i < carte.length; i++) t.cerchio(i % 4 + 0.5, Math.floor(i / 4) + 0.5, 0.35, "a"); }
function tocco(x, y) { toccate.push([x, y]); }
function via() { const tipi = Array.from({ length: 40 }, (_, i) => i); J.mischia(tipi); carte = tipi; window.tipi = tipi; disegna(); }
J.cartello("Pronto?", "Trova le coppie", "Inizia", via);
J.tocco(tocco);"""
TOCCA = """document.querySelector('.cartello button').click(); const s = document.querySelector('.gioco canvas'), r = s.getBoundingClientRect();
for (const [x, y] of [[0.05, 0.05], [0.95, 0.3], [0.4, 0.9]]) s.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, clientX: r.left + r.width * x, clientY: r.top + r.height * y }));
return { toccate, mischiate: tipi.some((v, i) => v !== i), tutte: new Set(tipi).size };"""
CONTROLLA = "const c = " + rotte_opere._CONTROLLA.replace("\n", "") + "; const prima = document.getElementById('app').innerText; const v = c(); await new Promise(f => setTimeout(f, 50)); return { v, prima, dopo: document.getElementById('app').innerText };"

if not BROWSER:
    print("SALTATA: qui non c'e' un browser")
    sys.exit(0)

r = usa("", GIOCO, TOCCA)
ok("il tocco arriva alla casella toccata", r.get("toccate") == [[0, 0], [3, 1], [1, 3]] and not r.get("errori"), r)
ok("le carte sono mischiate anche senza usare quello che torna, e ci sono tutte", r.get("mischiate") and r.get("tutte") == 40, r)
ok("la prova di Jack su un gioco sano non dice niente", (r := usa("", GIOCO, CONTROLLA)).get("v") == "" and not r.get("errori"), r)
r = usa("", GIOCO.replace("toccate.push([x, y])", "carte[y * 4 + x].girata.su = 1"), CONTROLLA)
ok("la prova di Jack si accorge di un gioco che si rompe al primo tocco", r.get("errori"), r)

esempio = siti.pezzi_app(opere._ESEMPIO_APP)
r = usa(esempio["corpo"], esempio["js"], CONTROLLA)
ok("la prova di Jack sull'app d'esempio non dice niente", r.get("v") == "" and not r.get("errori"), r)
r = usa(esempio["corpo"], esempio["js"], "document.getElementById('cosa').value = 'Latte'; document.getElementById('quanto').value = '1.5'; document.querySelector('#nuova button').click(); return { dopo: document.getElementById('app').innerText };")
ok("nell'app d'esempio si aggiunge una spesa e il totale cambia", "Latte" in r.get("dopo", "") and "10,00" in r["dopo"] and not r.get("errori"), r)
r = usa(esempio["corpo"], esempio["js"].replace("spese.push({ cosa, quanto });", ""), CONTROLLA)
ok("un comando che non fa niente torna indietro", "non cambia niente" in r.get("v", ""), r)
r = usa('<form id="f"><input id="chi"></form>', "window.inviati = 0; const f = document.getElementById('f'); f.addEventListener('submit', (e) => { e.preventDefault(); inviati++; }); f.append(J.nuovo('button', '', 'Margherita'));",
        "document.querySelector('#f button').click(); return { inviati };")
r2 = usa("", "window.g = J.giorno(new Date(2027, 0, 5, 0, 20));", "return { g };")
ok("dopo mezzanotte e' gia' il giorno nuovo", r2.get("g") == "2027-01-05", r2)
ok("un bottone aggiunto dentro un modulo non lo invia", r.get("inviati") == 0, r)
esempio = siti.pezzi_app(opere._ESEMPIO_GIOCO)
r = usa(esempio["corpo"], esempio["js"], CONTROLLA)
ok("il gioco d'esempio va", r.get("v") == "" and not r.get("errori"), r)

ok("un indirizzo mai detto non resta, il suo posto si'", opere._senza_recapiti_inventati('<p class="nota" id="dove">📍 Via Roma 12, 20100 Milano — Tel. 02 1234567</p><p>Via libera</p>', "un gestionale per la pizzeria") == '<p class="nota" id="dove"></p><p>Via libera</p>')
ok("quello che ha detto lui resta", "Via Roma 12" in opere._senza_recapiti_inventati("<p>Via Roma 12, Pisa</p>", "sono in via Roma 12 a Pisa"))
ok("un listino senza prezzi non si taglia", siti.pulisci_sezione({"t": "elenco", "titolo": "Servizi", "voci": [["Tagliando", "controllo e revisione completa dell'auto"], ["Pizza", "7 €", "pomodoro"]]})["voci"]
   == [["Tagliando", "", "controllo e revisione completa dell'auto"], ["Pizza", "7 €", "pomodoro"]])
print("TUTTO OK" if not male else f"FAIL {male}")
sys.exit(bool(male))
