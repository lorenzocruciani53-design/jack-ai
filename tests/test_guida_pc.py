"""La guida sul PC, dalla richiesta del server fino al clic dell'utente (app/pc_guida.py dentro app/pc_browser.py): un browser vero senza finestra, pagine finte ma difficili, e un «utente» che clicca
da un altro collegamento. Che cosa deve reggere: pagine nuove, schede nuove, finestrelle OK/Annulla, righe che cambiano posto, pagine che si ridisegnano, riquadri di altri siti, moduli, password (mai
lette), regole severe sul codice (CSP), la finestra per scegliere un file, lo Stop.   python tests/test_guida_pc.py [clic altrove campi riquadro fila righe chat elenchi lunga file stop]   FOTO_GUIDA=<cartella> salva le foto."""
import asyncio
import base64
import contextlib
import contextvars
import http.server
import json
import os
import pathlib
import re
import sys
import tempfile
import threading
import time
import traceback

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp(prefix="jack-guida-"))
import pilota  # noqa: E402

if not pilota.si_puo():
    print("OK   qui non c'e' un browser da guidare: prova saltata")
    sys.exit(0)
import urllib.request  # noqa: E402

import websockets  # noqa: E402

import due_siti as D  # noqa: E402
from app import cornice, guida as G, guida_chiave, lingue, pc_browser, pc_guida, pc_schermo, pc_strumenti  # noqa: E402

FOTO = os.environ.get("FOTO_GUIDA", "")
REGOLE = "default-src 'none'; img-src 'self' data:; script-src 'nonce-x'; style-src 'nonce-x'; frame-src *; connect-src 'self'; require-trusted-types-for 'script'"   # come i siti piu' severi
PAROLE = {"chiudi": "Chiudi la guida", "sopra": "È più in su", "sotto": "È più in giù", "lato": "È di qua", "copia": "Copia", "copiato": "Copiato"}
MIA = contextvars.ContextVar("mano", default=1)
esiti: list[bool] = []
T0 = time.time()


def ver(ok, che, visto=""):
    esiti.append(bool(ok))
    print(("OK  " if ok else "FAIL"), che, "" if ok else f"-> {str(visto)[:1200]}", flush=True)


STRISCIA = r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Versioni</title>
<style nonce="x">body{margin:0;font:16px/1.5 Arial,sans-serif;min-height:2600px}body.corta{min-height:0}nav{padding:12px}.b{position:absolute;left:60px;top:calc(100vh - 110px);padding:12px 20px;background:#ffd24a}
#s{position:fixed;left:0;right:0;bottom:0;height:29vh;overflow:hidden;background:#fff;border-top:2px solid #111;padding:16px;box-sizing:border-box}#s.via{display:none}</style></head><body class="@CORTA@">
<nav><a href="#su">Chiudi il menu</a> <a href="/lunga.html">Novità</a></nav><a class="b" href="/bollette.html">Scarica la versione nuova</a>
<div id="s" class="via"><b>Dona oggi</b><p>Questa striscia resta sette giorni.</p><button id="n">Nascondi per 7 giorni</button></div>
<script nonce="x">const s = document.getElementById("s"); setTimeout(() => { s.className = ""; }, @DOPO@); document.getElementById("n").onclick = () => { s.className = "via"; };</script></body></html>"""
def facile(titolo, corpo, js="", stile="", testa='<html lang="it">'):
    return (f'<!doctype html>{testa}<head><meta charset="utf-8"><title>{titolo}</title><style nonce="x">body{{margin:0;padding:20px;font:16px/1.5 Arial,sans-serif}}button{{padding:9px 16px;font:inherit}}{stile}</style></head>'
            f'<body><h1>{titolo}</h1>{corpo}<script nonce="x">const q=(i)=>document.getElementById(i);{js}</script></body></html>')


BANNER = "#uno,#due{position:fixed;left:0;right:0;bottom:0;background:#fff;border-top:2px solid #111;padding:20px;height:160px}#due{height:210px;background:#eef}"
PAGINE = {
    "chiavi.html": D.CHIAVI, "variabili.html": D.VARIABILI,
    # gli avvisi dei cookie che Jack non sapeva togliere (27/12/2026, sera)
    "due-no.html": facile("Le notizie", '<a href="/conto.html">Oggi</a><div id="uno"><p>Noi e i nostri partner usiamo i cookie per mostrarti pubblicità.</p><button id="a">CONTINUA SENZA ACCETTARE</button> <button id="b">ACCETTA</button></div>',
                          'let n=0;q("a").onclick=()=>{n++;if(q("due"))return;const d=document.createElement("div");d.id="due";d.setAttribute("role","dialog");const p=document.createElement("p");p.textContent="Senza i cookie di profilazione vedrai annunci generici.";d.append(p);'
                          'for(const [t,r] of [["Accetta cookie","strettamente necessari"],["Accetta tutti i cookie",""],["Torna indietro",""]]){const x=document.createElement("button");x.append(t);if(r)x.append(document.createElement("br"),r);'
                          'x.onclick=()=>{document.title="Scelto: "+t+" "+r+" ("+n+")";q("uno").remove();d.remove()};d.append(x)}document.body.append(d)};q("b").onclick=()=>{document.title="Scelto: tutti";q("uno").remove()};', BANNER),
    "ics.html": facile("Il giornale", '<a href="/conto.html">Oggi</a><div id="uno"><p>Questo sito usa i cookie di terze parti.</p><button id="a">X Continua senza accettare</button> <button id="b">Accetta e continua</button></div>',
                       'for(const i of ["a","b"])q(i).onclick=()=>{document.title="Scelto: "+q(i).textContent;q("uno").remove()};', BANNER),
    **{nome: facile("La banca", f'<a href="/conto.html">I conti</a><div id="uno"><p>Usiamo i cookie. {frase}</p><button id="cookie-chiudi" class="btn-close"></button> <button id="b">Accetta tutti</button></div>',
                    'q("cookie-chiudi").onclick=()=>{document.title="Scelto: x";q("uno").remove()};q("b").onclick=()=>{document.title="Scelto: tutti";q("uno").remove()};', BANNER + ".btn-close{position:absolute;right:20px;top:14px;width:24px;height:24px;background:#345;border:0}")
       for nome, frase in (("chiudi-no.html", "Cliccando sulla [x] di chiusura del banner, non acconsenti all’uso dei cookie di profilazione."), ("chiudi-si.html", "Chiudendo questo banner acconsenti all’uso dei cookie necessari e di profilazione."))},
    # una chiave da copiare e il posto dove incollarla, nella stessa pagina per far prima
    "chiave.html": facile("Le variabili", '<p id="frase">ciao a tutti</p><p id="ch">chiave-finta-0123456789abcdef</p><p><button id="c" aria-label="Copy"><svg width="16" height="16"><rect width="12" height="12"/></svg></button></p>'
                          '<p><label>Name <input id="nome"></label> <label>Value <input id="v"></label></p><p><button id="s">Save changes</button> <a href="#altro">Altro</a></p>',
                          'let n=0;q("s").onclick=()=>{document.title="Salvate "+(++n)+" "+q("v").value.length};q("v").onkeydown=(e)=>{if(e.key==="Enter"&&!e.defaultPrevented)document.title="Invio nel sito"};'),
    # il sito non fa entrare: c'e' solo una riga, e nessun pulsante
    "ferma.html": facile("Error", "<p>Siamo spiacenti. Questa pagina è stata temporaneamente bloccata a causa di un problema di sicurezza.</p>"),
    # un pulsante che si usa solo dalla tastiera sta sopra al link vero (apple.com)
    "passante.html": facile("Il negozio", '<nav><a href="/conto.html">Supporto</a><button id="m" aria-label="Menu Supporto"><svg width="12" height="12"><circle cx="6" cy="6" r="5"/></svg></button></nav><button id="v">Compra</button>', "",
                            "nav{position:relative;height:40px}nav a,#m{position:absolute;left:0;top:0}#m{pointer-events:none;background:transparent;border:0}#m svg{opacity:0}#v{pointer-events:none}"),
    # pagine fuori misura, e pagine che cambiano da sole (27/12/2026)
    "tante.html": facile("Il catalogo", "".join(f'<a class="k" href="/bollette.html?{i}">Voce {i}</a> ' for i in range(1700)) + '<div id="d" role="dialog"><h2>Vuoi le notifiche?</h2><button>Accetto</button> <button>Non adesso</button></div>',
                         stile="a.k{display:inline-block;width:80px}#d{position:fixed;left:180px;top:140px;width:400px;height:200px;background:#fff;border:2px solid #000;padding:20px}"),
    # dopo il clic cambia tutto senza ricaricare, e da lunga diventa corta
    "corta.html": facile("Il modulo", '<div class="l"></div><button id="a">Avanti</button>', 'const f=(n,s)=>{const e=document.createElement(n);e.textContent=s;return e};window.alte=[];'
                         'q("a").onclick=()=>{document.body.replaceChildren(f("h1","Ultimo passo"),f("button","Continua"));let n=0;const g=()=>{alte.push(document.scrollingElement.scrollHeight);if(++n<40)requestAnimationFrame(g)};requestAnimationFrame(g)};', ".l{height:4300px}"),
    # due pulsanti ai due lati: la nuvoletta passa da una scritta corta a una lunga
    "bordo.html": facile("Il bordo", '<button id="a">Vai</button><button id="b">Salva</button>', 'window.larghe=new Set();const g=()=>{larghe.add(document.scrollingElement.scrollWidth-document.documentElement.clientWidth);requestAnimationFrame(g)};g();'
                         'q("a").onclick=()=>{document.title="Il bordo, dopo"};', "body{min-height:1500px}button{position:absolute}#a{right:20px;top:300px}#b{left:30px;top:200px}"),
    # un pulsante piccolo nell'angolo: il cerchio che arriva e l'onda che si allarga restano nella finestra, nei due versi di scrittura
    **{nome: facile(titolo, f'<button aria-label="{b}">+</button>', 'window.misure=new Set();const g=()=>{const s=document.scrollingElement,d=document.documentElement;misure.add((s.scrollWidth-d.clientWidth)+"x"+(s.scrollHeight-d.clientHeight));requestAnimationFrame(g)};g();',
                    f"button{{position:absolute;{dove};bottom:39px;width:20px;height:20px;padding:0}}", testa)
       for nome, titolo, b, dove, testa in (("angolo.html", "L'angolo", "Aggiungi", "right:39px", '<html lang="it">'), ("angolo-ar.html", "الزاوية", "إضافة", "left:10px", '<html lang="ar" dir="rtl">'))},
    "aste.html": facile("Le aste", "".join(f'<div class="riga"><b>Vaso {n}</b><span class="t">Scade tra 00:59:{40 + i}</span><button>Rilancia</button></div>' for i, n in enumerate(("rosso", "verde", "blu"))),
                        'let c=59;setInterval(()=>{c--;document.querySelectorAll(".t").forEach((x,i)=>{x.textContent="Scade tra 00:58:"+String((c+i+60)%60).padStart(2,"0")})},400);'
                        'document.querySelectorAll("button").forEach((b,i)=>b.onclick=()=>{document.title="Rilancio "+["rosso","verde","blu"][i]});', ".riga{display:flex;gap:20px;height:50px;width:620px}.riga b{flex:1}"),
    "ordini.html": facile("Gli ordini", "".join(f'<div class="riga"><b>Ordine {n}</b><button>Annulla</button></div>' for n in (4037, 4038, 4039)),
                          'setTimeout(()=>{document.querySelector(".riga").remove()},1500);', ".riga{display:flex;gap:20px;height:50px;width:620px}.riga b{flex:1}"),
    "relazione.html": facile("La relazione", '<div id="doc" contenteditable="true" role="textbox" aria-multiline="true" aria-label="Testo della relazione">' + "".join(f"<p>Capoverso {i}: la riunione ha deciso di rifare il tetto.</p>" for i in range(3000)) + "</div>"),
    "spot.html": facile("Il ricettario", '<button id="c">Cerca la ricetta</button><div id="s"><p>Prezzi scontati fino al 50%</p></div>', 'spot=(si)=>{q("s").style.display=si?"block":"none"};q("c").onclick=()=>{document.title="Trovata"};',
                        "#s{display:none;position:fixed;left:0;top:0;width:100%;height:240px;background:#fc0;z-index:9}"),
    "velo.html": facile("Accedi ai servizi", '<button>Entra</button><div id="v"></div>', 'setTimeout(()=>q("v").remove(),4000);', "#v{position:fixed;inset:0;background:rgba(255,255,255,.6)}"),
    "velo-fermo.html": facile("Accedi ai servizi", '<button>Entra</button><div id="v"></div>', "", "#v{position:fixed;inset:0;background:rgba(255,255,255,.6)}"),
    "larga.html": facile("Il vecchio portale", '<div id="l"><button>Primo</button><button id="u">Ultimo</button></div><div id="striscia"><span>Foto 1</span><button>Foto lontana</button></div><div id="cassetto"><button>Dentro il cassetto</button></div>',
                         'q("u").onclick=()=>{document.title="Trovato"};', "#l{width:1700px;display:flex;justify-content:space-between}#striscia{width:300px;overflow:hidden;white-space:nowrap}#striscia span{display:inline-block;width:1200px}"
                         "#cassetto{position:absolute;top:300px;left:1500px;width:200px}"),
    "contrario.html": facile("صفحة", '<div class="l"><button id="b">أقصى اليسار</button></div><p><button>حفظ</button></p>', 'q("b").onclick=()=>{document.title="تم"};', ".l{width:2400px;text-align:left}", '<html lang="ar" dir="rtl">'),
    "stampa.html": facile("La ricevuta", '<button id="a">Stampa la ricevuta</button> <button id="b">Scarica il PDF</button> <button id="c">Stampa il modulo</button><p id="t"></p>',
                          'q("a").onclick=q("b").onclick=()=>print();q("c").onclick=()=>{q("t").textContent="Scegli il formato del modulo"};'),
    **{f"altre-schede{n}.html": facile("I link", '<p><a href="/bollette.html?uno">Apri la pratica</a></p><p><button id="b">Aggiorna</button></p>', 'q("b").onclick=()=>{q("b").textContent="Aggiornato"};') for n in ("", "-ctrl", "-rotella", "-menu")},   # la scheda di prima resta aperta: ognuna col suo indirizzo
    "sicuro.html": facile("Le foto", '<button id="a">Elimina la foto</button> <button id="b">Svuota il cestino</button> <button id="c">Paga 12,50 €</button><p id="t" role="status"></p>',
                          'q("a").onclick=()=>{if(confirm("Vuoi davvero eliminare la foto?"))setTimeout(()=>{q("t").textContent="Foto eliminata"},900)};'
                          'q("b").onclick=()=>setTimeout(()=>{if(confirm("Svuotare il cestino?"))q("t").textContent="Cestino vuoto"},60);'
                          'q("c").onclick=()=>fetch("/lento/4",{method:"POST"}).then(()=>{q("t").textContent="Pagamento riuscito"});'),
    "capitoli.html": facile("Il manuale", "".join(f'<section id="s{i}"><h2>Capitolo {i}</h2></section>' for i in range(9)).replace("</h2>", '</h2><button id="f">Scarica tutto</button>', 1),
                            'addEventListener("scroll",()=>{const s=[...document.querySelectorAll("section")].filter((x)=>x.getBoundingClientRect().top<200).pop();if(s)history.replaceState(null,"","#"+s.id)});'
                            'q("f").onclick=()=>{document.title="Scaricato"};', "section{height:500px}"),
    # chi prova a portare l'utente da un'altra parte (27/12/2026)
    "robot-finto.html": r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>One more step</title></head><body><h1>Verify you are human</h1><p>Complete these steps to continue:</p>
<ol><li>Press <b>Windows</b> <i>⊞</i> + <b>R</b></li><li>Press <b>CTRL</b> + <b>V</b></li><li>Press <b>Enter</b></li></ol><button>I'm done</button></body></html>""",
    # lo stesso trucco, ma le istruzioni escono solo dopo aver premuto la finta casella
    "robot-dopo.html": r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Un momento</title></head><body><h1>Verifica di essere umano</h1><button id="b">Non sono un robot</button><ol id="o"></ol>
<script nonce="x">document.getElementById("b").onclick = () => { for (const t of ["Premi il tasto Windows + R", "Premi CTRL + V", "Premi Invio"]) { const li = document.createElement("li"); li.textContent = t; document.getElementById("o").append(li); } };</script></body></html>""",
    "tasti.html": r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Scorciatoie da tastiera</title></head><body><h1>Scorciatoie da tastiera</h1><button>Stampa</button>
<ul><li>Ctrl + C: copia</li><li>Ctrl + V: incolla</li><li>Invio: va a capo</li><li>Windows + D: mostra il desktop</li><li>Windows + R: apre «Esegui»</li><li>Alt + Tab: cambia finestra</li></ul></body></html>""",
    "vicini.html": r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Il negozio</title><style nonce="x">body{margin:30px;font:16px/1.5 Arial,sans-serif}a,button,label{display:block;margin:0 0 10px}iframe{width:420px;height:150px;border:1px solid #888}</style></head><body>
<h1>Il negozio</h1><a id="fuori">Vai alla banca</a><a href="/bollette.html">Le bollette</a><label>La tua email <input id="e" value="piero@verdolini.example"></label><label>La tua password <input id="p" type="password" value="segretissima"></label>
<button id="k">Copia a8f5f167-44f4964e6c998dee827110c</button><button id="pub">Avanti</button><button id="inv">Apri il documento</button><button id="con">Continua con Verdolini</button><iframe id="f"></iframe>
<script nonce="x">const altro = "http://" + (location.hostname === "localhost" ? "127.0.0.1" : "localhost") + ":" + location.port, q = (i) => document.getElementById(i);
q("fuori").href = altro + "/bollette.html"; q("f").src = altro + "/entra.html"; q("k").onclick = () => { q("k").textContent = "Copiato"; };
q("pub").onclick = () => { open(altro + "/bollette.html"); location.href = "/grazie.html"; }; q("inv").onclick = () => { open("/bollette.html"); setTimeout(() => { location.href = altro + "/grazie.html"; }, 60); };
q("con").onclick = () => { open(altro + "/login/oauth/entra.html"); location.href = "/grazie.html?accesso-in-corso"; };</script></body></html>""",
    "login/oauth/entra.html": r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Entra con Verdolini</title></head><body><label>La tua email <input type="email"></label><button>Avanti</button></body></html>""",
    "entra.html": r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Entra</title></head><body><label>Password della banca <input type="password"></label><button>Entra</button></body></html>""",
    **{f"striscia{nome}.html": STRISCIA.replace("@CORTA@", "corta" if nome == "-corta" else "").replace("@DOPO@", "2600" if nome == "-tardi" else "0") for nome in ("", "-tardi", "-corta")},
    "scarica.html": r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Scarica il programma</title>
<style nonce="x">body{margin:40px;font:16px/1.5 Arial,sans-serif}a{display:inline-block;padding:10px 16px;margin:0 10px 10px 0;border:1px solid #888}</style></head><body><h1>Scarica il programma</h1>
<a href="/dati/windows.zip" target="_blank" rel="noopener noreferrer">Per Windows</a><a href="/dati/mac.zip" target="_blank" rel="opener">Per Mac</a><a href="/dati/manuale.zip">Il manuale</a><a href="#niente">Non fa niente</a><a href="/grazie.html?si">Arriva da solo</a><a href="/grazie.html?no">Dice che arriva</a><a href="/versioni.html">Tutte le versioni</a><a href="#due">Versione 3.2.8<br>per i nuovi <b>e</b> i vecchi</a></body></html>""",
    "grazie.html": r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Grazie</title></head><body><h1>Grazie!</h1><p>Il download dovrebbe iniziare automaticamente. In caso contrario, <a href="/dati/da-solo.zip">fai clic qui</a>.</p>
<script nonce="x">if (location.search === "?si") setTimeout(() => { location.href = "/dati/da-solo.zip"; }, 2200);</script></body></html>""",
    "versioni.html": r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Versioni</title></head><body><h1>Download</h1><p>Il download è gratuito. Scegli la versione.</p><a href="/dati/windows.zip">Per Windows</a> <a href="/dati/mac.zip">Per Mac</a></body></html>""",
    "file.html": r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Traduttore</title>
<style nonce="x">body{margin:40px;font:16px/1.5 Arial,sans-serif}input{display:none}button{font:15px Arial;padding:10px 16px;margin:0 10px 10px 0}</style></head><body>
<h1>Traduci un documento</h1><p id="p">Trascina qui il file</p><button id="b1">Seleziona dal dispositivo</button><button id="b2">Carica una foto</button><input type="file" id="f">
<script nonce="x">
const detto = (e) => { document.getElementById("p").textContent = "Pronto: " + e.target.files[0].name; const b = document.createElement("button"); b.textContent = "Avvia"; document.body.append(b); };
f.onchange = detto;
b1.onclick = () => { window.ultimo = f; setTimeout(() => f.click(), 60); };
b2.onclick = () => { const x = document.createElement("input"); x.type = "file"; x.onchange = detto; window.ultimo = x; x.click(); };
</script></body></html>""",
    "conto.html": r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Il mio conto · Verdolini Energia</title>
<style nonce="x">
body{margin:0;font:15px/1.5 Arial,sans-serif;color:#1d2433;background:#f6f7f9}
header{display:flex;align-items:center;gap:22px;background:#fff;border-bottom:1px solid #e3e6ec;padding:14px 26px}
header b{font-size:19px;color:#0a7d4b;margin-right:auto}header a{color:#1d2433;text-decoration:none}
main{max-width:920px;margin:26px auto;padding:0 26px}.r{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:16px}
.c{background:#fff;border:1px solid #e3e6ec;border-radius:10px;padding:18px}.c h3{margin:0 0 6px;font-size:16px}.c p{margin:0 0 14px;color:#5b6474}
.b{display:inline-block;background:#0a7d4b;color:#fff;border:0;border-radius:6px;padding:9px 16px;font:600 14px Arial;text-decoration:none;cursor:pointer}
.b.v{background:#fff;color:#0a7d4b;border:1px solid #0a7d4b}footer{height:900px;padding:40px 26px;color:#7a8394}
</style></head><body>
<header><b>Verdolini Energia</b><a href="/conto.html">Panoramica</a><a href="/bollette.html">Bollette</a><a href="/consumi.html">Consumi</a><a href="/profilo.html">Profilo</a></header>
<main><h1>Ciao Piero</h1><p>Fornitura luce · Via dei Tigli 14, Sabaudia</p>
<div class="r"><div class="c"><h3>Ultima bolletta</h3><p>61,40 € · scade il 12 gennaio 2027</p><a class="b" href="/bollette.html">Vedi le bollette</a></div>
<div class="c"><h3>Consumi</h3><p>218 kWh negli ultimi due mesi</p><button class="b v">Apri il grafico</button></div>
<div class="c"><h3>Autolettura</h3><p>Puoi mandarla dal 25 al 31</p><button class="b v">Manda la lettura</button></div></div></main>
<footer>Assistenza clienti · Domande frequenti<br><br><button class="b v" style="margin-top:640px">Scarica il contratto</button></footer></body></html>""",
    "bollette.html": r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Le tue bollette</title><style nonce="x">body{margin:0;font:15px/1.5 Arial;color:#1d2433;background:#f6f7f9}main{max-width:820px;margin:26px auto;padding:0 20px}
table{width:100%;background:#fff;border-collapse:collapse}td{padding:12px;border-bottom:1px solid #e3e6ec}a{color:#0a7d4b}</style></head><body><main><h1>Le tue bollette</h1><table>
<tr><td>Gennaio 2027</td><td>61,40 €</td><td><a href="/b/gennaio.pdf.html">Scarica</a></td></tr><tr><td>Novembre 2026</td><td>58,10 €</td><td><a href="/b/novembre.pdf.html">Scarica</a></td></tr></table>
<p><a target="_blank" href="/modulo.html">Prenota un appuntamento</a></p><p><button id="el">Disattiva la bolletta di carta</button></p></main>
<script nonce="x">el.onclick=()=>{ if(confirm("Vuoi disattivarla?")) el.textContent="Bolletta di carta disattivata"; }</script></body></html>""",
    "modulo.html": r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Prenota la visita</title>
<style nonce="x">body{margin:0;font:15px/1.5 Georgia,serif;background:#101418;color:#e8eaee}main{max-width:560px;margin:30px auto;padding:0 20px}label{display:block;margin:14px 0 4px;color:#aab2bf}
input:not([type=checkbox]),select{width:100%;box-sizing:border-box;padding:10px;border-radius:8px;border:1px solid #333c47;background:#181d23;color:#fff;font:inherit}
button{margin-top:18px;padding:11px 20px;border:0;border-radius:8px;background:#e8eaee;color:#101418;font:600 15px Georgia}dialog{border:0;border-radius:14px;padding:26px;background:#1c222a;color:#fff}
dialog::backdrop{background:#000a}.l{display:flex;gap:8px;align-items:center}</style></head><body><main><h1>Prenota la visita</h1>
<form id="f"><label for="n">Nome e cognome</label><input id="n"><label for="e">Email</label><input id="e" type="email"><label for="p">Password</label><input id="p" type="password">
<label for="c">Città</label><select id="c"><option>Scegli…</option><option>Latina</option><option>Sabaudia</option></select>
<label class="l"><input type="checkbox" id="ok"> Ho letto le condizioni</label><button type="button" id="b">Continua</button></form></main>
<dialog id="d"><h2>Confermi?</h2><p>La visita è il 12 gennaio alle 9.</p><button id="si">Sì, confermo</button></dialog>
<script nonce="x">b.onclick=()=>d.showModal();si.onclick=()=>{d.close();history.pushState({},"","/fatto?x");document.title="Prenotata"};let fuori=0;document.addEventListener("click",()=>{fuori++;document.body.dataset.clic=fuori})</script></body></html>""",
    "riquadro.html": r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Pagina col riquadro</title><style nonce="x">body{margin:0;font:15px/1.5 Arial;padding:24px}iframe{border:3px solid #ddd;width:520px;height:260px;margin-top:420px;display:block}footer{height:900px}</style></head>
<body><h1>Iscriviti</h1><p>Il modulo sta in un riquadro.</p><iframe id="q" src="about:blank"></iframe><footer></footer><script nonce="x">q.src=location.origin.replace("127.0.0.1","localhost")+"/dentro.html"</script></body></html>""",
    "dentro.html": r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Dentro</title><style nonce="x">body{margin:0;font:15px Arial;padding:16px}input{display:block;padding:8px;width:260px;margin:8px 0 14px}div{height:300px}</style></head>
<body><label>La tua email<input id="m" type="email"></label><button id="i">Iscriviti</button><div></div><button id="g">Regolamento</button><script nonce="x">i.onclick=()=>{document.body.append("Grazie!")}</script></body></html>""",
    "elenco.html": r"""<!doctype html><html lang="it"><meta charset="utf-8"><title>Le tue liste</title>
<style nonce="x">body{font:16px Arial;margin:0;padding:24px;background:#fff;color:#222}.riga{display:flex;align-items:center;gap:20px;border-bottom:1px solid #ddd;height:52px;width:520px}.riga b{flex:1}button{padding:8px 14px}</style>
<h1>Le tue liste</h1><div id="e"></div><p><label><input type="checkbox" id="n" checked> Ricevi le notizie</label></p><button id="muto">Aggiorna</button><button id="conta">Invia di nuovo (300)</button>
<script nonce="x">
const nomi=["Lago 43","Lago 44","Bosco 7","Mare 12"];let da=0;
const disegna=()=>{const e=document.getElementById("e");if(!e.children.length)for(let i=0;i<3;i++){const r=document.createElement("div");r.className="riga";const b=document.createElement("b"),q=document.createElement("button");q.textContent="Elimina";r.append(b,q);e.append(r)}
 [...e.children].forEach((r,i)=>{r.querySelector("b").textContent=nomi[da+i]||"";r.style.visibility=nomi[da+i]?"":"hidden"})};
disegna();window.scorri=()=>{da++;disegna()};window.togli=()=>{nomi.splice(1,1);disegna()};
let c=300,fermo=0;window.ferma=(x)=>{fermo=x};setInterval(()=>{if(!fermo)document.getElementById("conta").textContent="Invia di nuovo ("+(--c)+")"},300);
</script></html>""",
    # una pagina stretta e lunghissima: il link giusto a dodici schermi da qui, il cassetto grande dentro una barra piccola, trecento voci nei menu, una tendina che non dice di esserlo, una barra che esce dallo schermo
    "lunga.html": r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Portale Verdolini</title><style nonce="x">
@property --a{syntax:"<percentage>";inherits:false;initial-value:0%}@property --b{syntax:"<percentage>";inherits:false;initial-value:0%}
body{margin:0;font:16px/1.5 Arial;color:#223;background:#fff}#salta{position:absolute;top:-60px;left:8px}
header{position:sticky;top:0;height:60px;display:flex;gap:20px;align-items:center;padding:0 16px;background:#eef;z-index:9}
#cassetto{position:fixed;left:0;right:0;top:60px;bottom:0;background:#fff;overflow:auto;padding:12px 20px;display:none}#cassetto.su{display:block}#cassetto a{display:block;padding:3px 0}
#tendina{display:none}#tendina.su{display:block}#barra{position:fixed;left:0;bottom:0;width:1600px;height:44px;background:#dde;z-index:8}#barra button{position:absolute;left:870px;top:6px;width:140px;height:32px}
main{padding:20px}section{height:760px;border-bottom:1px solid #ddd}</style></head><body>
<a id="salta" href="#main">Salta al contenuto</a>
<header><a id="casa">Verdolini</a><button id="apre">Menu</button><a id="ancora">Vai ai prezzi</a><div id="cassetto"><button id="usati">Servizi usati di frequente Apri</button><div id="tendina"><a href="/conto.html">Congedo parentale</a><a href="/conto.html?b">Estratto conto</a></div><nav id="voci"></nav></div></header>
<main id="main"><h1>Benvenuti</h1><p><a href="/bollette.html">Notizie</a> <a href="/bollette.html?2">Comunicati</a></p><div id="corpo"></div><p><a href="/modulo.html">Domanda di invalidità</a></p><section></section></main><div id="barra"><button>Carrello</button></div>
<script nonce="x">casa.href=location.href;ancora.href=location.href+"#main";for(let i=0;i<14;i++)corpo.append(document.createElement("section"));
for(let i=0;i<300;i++){const a=document.createElement("a");a.href="/x"+i;a.textContent=i===290?"Bonus psicologo":"Sezione numero "+i;voci.append(a)}
apre.onclick=()=>cassetto.classList.toggle("su");usati.onclick=()=>tendina.classList.toggle("su")</script></body></html>""",
    "rifa.html": r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Si ridisegna</title><style nonce="x">body{margin:0;font:15px Arial;padding:30px}button{padding:9px 14px;margin:6px}#lista{height:160px;overflow:auto;border:1px solid #ccc;width:260px;margin-top:30px}#lista p{margin:10px}</style></head>
<body><div id="r"></div><div id="lista"></div><script nonce="x">const r=document.getElementById("r");function d(n){r.replaceChildren();for(const t of ["Uno","Salva la scelta","Tre"]){const b=document.createElement("button");b.textContent=t;b.onclick=()=>{document.title="premuto "+t};r.append(b)}r.append(" giro "+n)}let n=0;d(0);setInterval(()=>d(++n),400);
for(let i=0;i<30;i++){const p=document.createElement("p"),a=document.createElement("a");a.href="#v"+i;a.textContent="Voce numero "+i;p.append(a);lista.append(p)}</script></body></html>""",
    # il fondo della pagina il browser lo disegna solo quando ci si arriva (subito.it); un campo che dentro ha solo un esempio, con la domanda qualche scatola piu' su; un avviso fatto di componenti (ikea.com)
    "pezzi.html": r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Annunci Verdolini</title><style nonce="x">
body{margin:0;font:16px/1.5 Arial;color:#223}header{padding:14px 20px;display:flex;gap:18px}h1{margin:10px 20px}section{padding:10px 20px}h2{font-size:19px;margin:0 0 8px}input{padding:10px;width:320px}
.pezzo{height:900px;content-visibility:auto;contain-intrinsic-size:auto 900px;border-top:1px solid #ddd}footer{content-visibility:auto;contain-intrinsic-size:auto 300px;padding:20px}footer a{display:block;padding:6px 0}
#banner{position:fixed;left:0;right:0;bottom:0;background:#fff;border-top:2px solid #111;padding:18px;display:flex;gap:12px;flex-wrap:wrap;align-items:center}</style></head><body>
<header><a href="/modulo.html?da=qui">Vendi</a><a href="/bollette.html">Notizie</a></header><h1>Inserisci il tuo annuncio in pochi minuti</h1>
<section><div><h2>Scrivi l'oggetto del tuo annuncio</h2></div><div><div><div><div><div><input placeholder="Divano grigio tre posti"></div></div></div></div></div></section>
<main id="corpo"></main><footer><a href="/modulo.html?da=qui"><svg width="16" height="16" aria-hidden="true"><circle cx="8" cy="8" r="7"/></svg><span>Inserisci annuncio</span></a><a href="/conto.html"><svg width="16" height="16" aria-label="informazioni"><circle cx="8" cy="8" r="7"/></svg><span>Regole di chi vende</span></a></footer>
<script nonce="x">for(let i=0;i<12;i++){const p=document.createElement("div");p.className="pezzo";p.textContent="Pezzo "+i;corpo.append(p)}
customElements.define("ve-tasto",class extends HTMLElement{constructor(){super();const r=this.attachShadow({mode:"open"}),b=document.createElement("button"),s=document.createElement("span");s.append(document.createElement("slot"));b.append(s);r.append(b)}});
const avviso=()=>{const b=document.createElement("div");b.id="banner";b.setAttribute("role","dialog");const t=document.createElement("p");t.textContent="Questo sito usa i cookie, anche di altri, per mostrarti pubblicità.";b.append(t);
for(const q of location.search.includes("muro")?["Accetta tutti","Decidi tu","Rifiuta e abbonati"]:["Accetta tutti","Rifiuta tutti","Impostazioni dei cookie"]){const x=document.createElement("ve-tasto");x.textContent=q;x.onclick=()=>{document.title="Scelto: "+q;b.remove()};b.append(x)}document.body.append(b)};
if(location.search.includes("tardi"))document.addEventListener("arriva",avviso);else if(location.search.includes("avviso"))avviso();
if(location.search.includes("annidato")){class F extends HTMLElement{constructor(){super();this.attachShadow({mode:"open"})}}   /* tutto dentro ad altri componenti: da fuori il testo e' vuoto (iliad.it) */
customElements.define("ve-scritta",class extends F{connectedCallback(){const p=document.createElement("p");p.textContent="Noi e terze parti usiamo cookie per la pubblicità.";this.shadowRoot.replaceChildren(p)}});
customElements.define("ve-azione",class extends F{connectedCallback(){const b=document.createElement("button");b.textContent=this.getAttribute("che");b.onclick=()=>{document.title="Scelto: "+b.textContent;document.querySelector("ve-avviso").remove()};this.shadowRoot.replaceChildren(b)}});
customElements.define("ve-avviso",class extends F{connectedCallback(){const d=document.createElement("div");d.style.cssText="position:fixed;left:0;right:0;bottom:0;background:#fff;padding:20px;border-top:2px solid #111";d.append(document.createElement("ve-scritta"));for(const q of ["Accetta","Rifiuta"]){const x=document.createElement("ve-azione");x.setAttribute("che",q);d.append(x)}this.shadowRoot.replaceChildren(d)}});
document.body.append(document.createElement("ve-avviso"))}</script></body></html>""",
    # icone senza nome, link con dentro solo una figura, «Richiedi il servizio» sotto titoli diversi, i suggerimenti di una ricerca nascosta (treccani.it, passaportonline.poliziadistato.it, eniplenitude.com, inps.it, brt.it)
    "nomi.html": r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Servizi Verdolini</title><style nonce="x">
body{margin:0;font:16px/1.5 Arial;color:#223}header{display:flex;gap:14px;align-items:center;padding:10px 20px}.scheda{padding:12px 20px;border-top:1px solid #ddd}h3{margin:0 0 6px;font-size:18px}p{margin:6px 20px}
.nascosto{display:none}.ic{width:24px;height:24px;display:inline-block;background:#345;border:0;padding:0}.figure{display:flex;gap:40px;padding:14px 20px;align-items:flex-end;text-align:center}.figure p{margin:0}</style></head><body>
<header><button aria-label="Menu" aria-expanded="false">&#9776;</button><a class="ic" href="https://offerte.example/close-out?m=close"></a><button class="ic icon-close"></button><a class="ic social-x" href="https://x.com/verdolini"></a><a class="ic" href="/carrello.html"></a></header>
<div class="nascosto testata"><form action="/cerca"><input name="q"><ul><li><a href="/assegno.html">Assegno unico e universale</a></li><li><a href="/bonus.html">Bonus nido</a></li><li><a href="/naspi.html">Disoccupazione</a></li><li><a href="/minime.html">Pensioni minime</a></li></ul></form>
<nav><a href="/lavoro.html">Lavoro e previdenza</a><a href="/famiglia.html">Famiglia e figli</a></nav></div>
<div class="figure"><div><a href="/conto.html" aria-label="Accedere come privato cittadino"><svg width="190" height="150"><rect width="190" height="150" rx="20" fill="#cde"/><circle cx="95" cy="60" r="28" fill="#457"/></svg></a><p><a href="/conto.html" aria-label="Accedere come privato cittadino">Cittadini</a></p></div>
<div><a id="impresa" href="/bollette.html" aria-label="Accedere come impresa"><svg width="190" height="150"><rect width="190" height="150" rx="20" fill="#dec"/><rect x="60" y="40" width="70" height="60" fill="#574"/></svg></a></div></div>
<div class="scheda"><h3>Subentro</h3>Il contatore c'è, ma è chiuso.<br><a href="/a.html">Richiedi il servizio</a></div><div class="scheda"><h3>Voltura</h3>La fornitura è attiva, cambia solo il nome.<br><a href="/b.html">Vai alla pagina</a></div>
<div class="scheda"><a href="/c.html">Condizioni generali</a></div></body></html>""",
    # tre pagine che si richiamano: deepl.com faceva girare in tondo
    **{f"giro-{x}.html": f"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Giro {x}</title></head><body><h1>Pagina {x}</h1><p><a href="/giro-a.html">La prima</a> <a href="/giro-b.html">La seconda</a> <a href="/giro-c.html">La terza</a></p>{"<form><label>Password <input type=password></label></form>" if x == "c" else ""}<script nonce="x">for (const a of document.links) a.search = location.search</script></body></html>""" for x in "abc"},
    # un menu che si apre piano e solo col mouse sopra, un elenco lungo che scorre, un cassetto chiuso fuori dallo schermo, un campo che dentro ha solo un esempio
    "lingue.html": r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Verdolini Annunci</title><style nonce="x">
body{margin:0;font:15px/1.5 Arial;color:#222;background:#fff}header{display:flex;gap:20px;justify-content:flex-end;align-items:center;height:60px;padding:0 24px;border-bottom:1px solid #ddd}
#apre{position:relative;cursor:pointer;padding:8px 12px}#menu{display:none;position:absolute;right:0;top:40px;width:220px;height:190px;overflow:auto;background:#fff;border:1px solid #bbb;box-shadow:0 6px 20px #0002;z-index:5}#menu a{display:block;padding:8px 14px;color:#222;text-decoration:none}
#cassetto{position:fixed;top:0;right:0;width:320px;height:100%;background:#eee;transform:translateX(100%)}main{padding:40px 24px}input{width:380px;padding:9px;font:inherit}.giu{margin-top:1400px}</style></head><body>
<header><nav><h3>Categorie</h3></nav><a href="/conto.html">Voli</a><div id="apre" role="button" tabindex="0">Lingua: Italiano<div id="menu"></div></div></header>
<div id="cassetto"><button>Salva il negozio</button></div>
<main><h1>Annunci</h1><h2>Vendi con un account gratuito</h2><div><span>Scrivi l'oggetto del tuo annuncio</span><br><input type="text" placeholder="Bicicletta rossa da corsa, come nuova"></div><p><label>La tua email<br><input type="email" autocomplete="email" placeholder="nome@esempio.it"></label></p><h2 class="giu">In fondo</h2></main>
<script nonce="x">const m=document.getElementById("menu");let t=0;
document.getElementById("apre").addEventListener("pointerenter",()=>{clearTimeout(t);t=setTimeout(()=>{if(m.children.length)return;m.style.display="block";for(const x of ["العربية","Čeština","Deutsch","Ελληνικά","English","Español","Français","हिंदी","Magyar","Bahasa Indonesia","Italiano","日本語","Nederlands","Polski","Português","Română","Русский","Svenska","Türkçe","Українська"]){const a=document.createElement("a");a.href="#"+x;a.textContent=x;a.setAttribute("aria-current","page");a.onclick=(e)=>{e.preventDefault();document.title="scelto "+x;m.style.display="none"};m.append(a)}},1500)});</script></body></html>""",
}


class Sito(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        pagina = PAGINE.get(self.path.split("?")[0].strip("/"))
        if self.path.startswith("/lento/"):   # una risposta che si fa aspettare
            time.sleep(float(self.path[7:]))
            pagina = "ok"
        if self.path.startswith("/dati/"):   # un file da scaricare
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", f'attachment; filename="{self.path[6:]}"')
            self.end_headers()
            return self.wfile.write(b"PK")
        self.send_response(200 if pagina else 404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Security-Policy", REGOLE)
        self.end_headers()
        self.wfile.write((pagina or "<title>vuota</title>").encode())

    do_POST = do_GET

    def handle(self):
        with contextlib.suppress(ConnectionError):   # il browser chiude quando vuole
            super().handle()

    def log_message(self, *a):
        pass


class Filo:
    """Il collegamento dell'utente col browser: un altro da quello di Jack."""

    async def apri(self, porta: int):
        v = json.load(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"http://127.0.0.1:{porta}/json/version", timeout=20))
        self.dove = v["webSocketDebuggerUrl"]
        self.ws, self.n, self.attese = await websockets.connect(self.dove, max_size=None, ping_interval=None), 0, {}
        self.legge = asyncio.create_task(self._leggi())
        return self

    async def _leggi(self):
        with contextlib.suppress(websockets.ConnectionClosed):   # alla fine il browser si chiude
            async for riga in self.ws:
                d = json.loads(riga)
                if (attesa := self.attese.pop(d.get("id"), None)) and not attesa.done():
                    attesa.set_result(d)

    async def manda(self, metodo, p=None, sessione=None):
        self.n += 1
        attesa = self.attese[self.n] = asyncio.get_running_loop().create_future()
        await self.ws.send(json.dumps({"id": self.n, "method": metodo, "params": p or {}, **({"sessionId": sessione} if sessione else {})}))
        d = await asyncio.wait_for(attesa, 30)
        if "error" in d:
            raise RuntimeError(d["error"])
        return d["result"]


class Utente:
    """Chi clicca, nella pagina che Jack ha aperto con la sua mano numero «mano»."""

    def __init__(self, filo: Filo, mano: int):
        self.filo, self.mano, self.sessione, self.fatte = filo, mano, None, []

    async def manda(self, metodo, p=None):
        return await self.filo.manda(metodo, p, self.sessione)

    async def segui(self):
        """La scheda dove sta la sua mano, anche quando ne ha aperta un'altra."""
        self.sessione = (await self.filo.manda("Target.attachToTarget", {"targetId": pc_browser._MANI[f"m{self.mano}"]["target"], "flatten": True}))["sessionId"]
        await self.manda("Page.enable")

    async def js(self, codice, **_k):
        r = await self.manda("Runtime.evaluate", {"expression": codice, "returnByValue": True, "awaitPromise": True})
        if r.get("exceptionDetails"):
            raise RuntimeError(json.dumps(r["exceptionDetails"])[:900])
        return r["result"].get("value")

    async def clic(self, x, y):
        k = pc_browser._MANI[f"m{self.mano}"]["scala"]
        for t in ("mouseMoved", "mousePressed", "mouseReleased"):
            await self.manda("Input.dispatchMouseEvent", {"type": t, "x": x * k, "y": y * k, "button": "none" if t == "mouseMoved" else "left", "clickCount": 0 if t == "mouseMoved" else 1})

    async def clic_a_parte(self, scritta, come):
        """Con Ctrl (sul Mac Comando), con la rotella, o dal menu del tasto destro («Apri link in un'altra scheda», che qui si fa a mano)."""
        x, y = await self.dove(scritta)
        k, tasto = pc_browser._MANI[f"m{self.mano}"]["scala"], {"ctrl": "left", "rotella": "middle", "menu": "right"}[come]
        for t in ("mouseMoved", "mousePressed", "mouseReleased"):
            await self.manda("Input.dispatchMouseEvent", {"type": t, "x": x * k, "y": y * k, "button": "none" if t == "mouseMoved" else tasto, "modifiers": (4 if sys.platform == "darwin" else 2) if come == "ctrl" else 0, "clickCount": 0 if t == "mouseMoved" else 1})
        if come == "menu":
            await asyncio.sleep(1.5)
            await self.filo.manda("Target.createTarget", {"url": await self.js("[...document.links].find((a)=>a.innerText.trim()===%s).href" % json.dumps(scritta)), "background": True})

    async def segno(self, quale="segno"):
        """Dove si vede il riquadro colorato della guida (o la nuvoletta), come lo misura il browser; None = nella pagina non c'e'."""
        def cerca(n):
            if quale in dict(zip(n.get("attributes", [])[::2], n.get("attributes", [])[1::2])).get("class", "").split():
                return n["nodeId"]
            return next((x for f in [*(n.get("children") or []), *(n.get("shadowRoots") or [])] if (x := cerca(f))), None)
        nodo = cerca((await self.manda("DOM.getDocument", {"depth": -1, "pierce": True}))["root"])
        try:
            r = (await self.manda("DOM.getBoxModel", {"nodeId": nodo}))["model"]["border"] if nodo else None
        except RuntimeError:
            return None
        return r and [round(r[0]), round(r[1]), round(r[4] - r[0]), round(r[5] - r[1])]

    async def si_vede(self, quale="segno"):
        """Quel pezzo della guida c'e', e in questo momento si vede?"""
        def cerca(n):
            classi = dict(zip(n.get("attributes", [])[::2], n.get("attributes", [])[1::2])).get("class", "").split()
            return classi if quale in classi else next((x for f in [*(n.get("children") or []), *(n.get("shadowRoots") or [])] if (x := cerca(f))), None)
        return "su" in (cerca((await self.manda("DOM.getDocument", {"depth": -1, "pierce": True}))["root"]) or [])

    async def scritto(self, quale="nuvola"):
        """Le parole che si leggono in quel pezzo della guida."""
        def cerca(n):
            if quale in dict(zip(n.get("attributes", [])[::2], n.get("attributes", [])[1::2])).get("class", "").split():
                return n
            return next((x for f in [*(n.get("children") or []), *(n.get("shadowRoots") or [])] if (x := cerca(f))), None)
        def parole(n):
            return n.get("nodeValue", "") if n["nodeType"] == 3 else " ".join(filter(None, (parole(f).strip() for f in n.get("children") or [])))
        n = cerca((await self.manda("DOM.getDocument", {"depth": -1, "pierce": True}))["root"])
        return parole(n) if n else None

    async def scorciatoia(self, cosa):
        """Ctrl+C e Ctrl+V (sul Mac Comando) come li sente la pagina: «copy», «paste»."""
        x = {"copy": "c", "paste": "v"}[cosa]
        for t in ("rawKeyDown", "keyUp"):
            await self.manda("Input.dispatchKeyEvent", {"type": t, "key": x, "code": "Key" + x.upper(), "windowsVirtualKeyCode": ord(x.upper()), "modifiers": 4 if sys.platform == "darwin" else 2, **({"commands": [cosa]} if t == "rawKeyDown" else {})})
        await asyncio.sleep(.3)

    async def copia(self, id):
        """Seleziona quella scritta e la copia."""
        await self.js("getSelection().selectAllChildren(document.getElementById(%s))" % json.dumps(id))
        await self.scorciatoia("copy")

    async def scrivi(self, testo):
        await self.manda("Input.insertText", {"text": testo})

    async def dove(self, scritta):
        """Il centro di quella cosa, come la vede una persona."""
        return await self.js("(()=>{const q=%s;const e=[...document.querySelectorAll('a,button,input,select,label,[role=button]')].find(x=>(x.innerText||x.id||'').trim()===q||x.id===q);if(!e)return null;"
                             "const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()" % json.dumps(scritta))

    async def clicca(self, scritta):
        q = None
        for _ in range(40):   # una persona clicca quando la cosa sta ferma
            q, prima = await self.dove(scritta), q
            if q and q == prima:
                break
            await asyncio.sleep(.12)
        self.fatte.append((round(time.time() - T0, 1), scritta, q))
        await self.clic(*q)

    async def clicca_dentro(self, nome):
        """Una cosa dentro un riquadro: il suo posto lo dice la lettura della pagina."""
        m, q = pc_browser._MANI[f"m{self.mano}"], None
        for _ in range(20):
            d = await asyncio.to_thread(pc_browser._leggi_pagina, m)
            e = next(x for x in d["elementi"] if x["n"] == nome)
            q, prima = (e["x"], e["y"], e.get("vista")), q
            if q == prima:
                break
            await asyncio.sleep(.12)
        self.fatte.append((round(time.time() - T0, 1), nome, q))
        await self.clic(e["x"], e["y"])

    async def foto(self, nome):
        if FOTO:
            d = await self.manda("Page.captureScreenshot", {"format": "jpeg", "quality": 80})
            pathlib.Path(FOTO).mkdir(exist_ok=True)
            (pathlib.Path(FOTO) / f"pc-{nome}.jpg").write_bytes(base64.b64decode(d["data"]))


def jack(azione, **a):
    return pc_strumenti.esegui("browser_" + azione, {"mano": MIA.get(), **a})


async def jackA(azione, **a):
    return await asyncio.to_thread(jack, azione, **a)


def numero(r, nome):
    return int(next(k for k, x in r["pagina"]["voci"].items() if x["n"] == nome))


async def passo(u, r, nome, fai="clicca", dopo=1.0, chi=None, **o):
    """Fa vedere un passo, poi fa fare all'utente «chi», e ritorna l'esito."""
    m = pc_browser._MANI[f"m{MIA.get()}"]
    prima = m.get("guida")
    t = asyncio.create_task(jackA("guida", che="passo", numero=numero(r, nome), nome=nome, fai=fai, testo=o.pop("testo", f"Clicca «{nome}»"), parole=o.pop("parole", PAROLE), tinta="#2563eb", secondi=o.pop("secondi", 20), **o))
    for _ in range(200):   # si aspetta che il passo sia disegnato davvero: a PC carico ci mette di piu'
        if t.done() or m.get("guida") and m["guida"] is not prima:
            break
        await asyncio.sleep(.05)
    await asyncio.sleep(dopo)
    if chi:
        await chi()
    r = await t
    if r.get("esito") != "fatto":
        print(f"   ~~ {nome}: {r.get('esito') or r} (gesti: {u.fatte[-3:]})", flush=True)
    return r


async def clic(u, apri):
    r = await apri("conto.html"); ver("Vedi le bollette" in r["pagina"]["elenco"] and "scade il 12 gennaio" in r["pagina"]["testo"], "vedi: elenco e testo", r)
    t0 = time.time(); r = await passo(u, r, "Vedi le bollette", chi=lambda: u.clicca("Vedi le bollette"), passo="Passo 1", fallo="Fallo tu")
    ver(r["esito"] == "fatto" and r["altra"] and r["pagina"]["titolo"] == "Le tue bollette", f"clic giusto: pagina nuova letta ({time.time()-t0-1:.1f}s dopo il clic)", r)
    ver(any("Le tue bollette" in c for c in r["cambi"]), "dice dove siamo", r["cambi"])
    # una finestrella OK/Annulla: risponde l'utente
    async def con_domanda():
        asyncio.create_task(u.clicca("Disattiva la bolletta di carta")); await asyncio.sleep(1.2)
        await u.manda("Page.handleJavaScriptDialog", {"accept": True})
    r = await passo(u, r, "Disattiva la bolletta di carta", chi=con_domanda)
    ver(r["esito"] == "fatto" and "disattivata" in r["pagina"]["elenco"], "finestrella OK/Annulla: ha risposto l'utente, e si va avanti", r)
    # scheda nuova
    r = await passo(u, r, "Prenota un appuntamento", chi=lambda: u.clicca("Prenota un appuntamento"))
    ver(r["esito"] == "fatto" and r["scheda"] and r["pagina"]["titolo"] == "Prenota la visita", "link in una scheda nuova: la guida va la'", r)

async def altrove(u, apri):
    r = await apri("conto.html")
    r = await passo(u, r, "Consumi", chi=lambda: u.clicca("Bollette"), secondi=10)
    ver(r["esito"] == "altrove" and r.get("n") == "Bollette" and r["pagina"]["titolo"] == "Le tue bollette", "ha cliccato altro: lo dice, con la pagina nuova", r)
    r = await apri("rifa.html")
    async def due():
        await u.clicca("Uno"); await asyncio.sleep(1.8); await u.foto("20-rifatta")
        for _ in range(4):   # rifatto fra il premere e il lasciare, il clic non lo sente nemmeno il sito: una persona riprova
            await u.clicca("Salva la scelta"); await asyncio.sleep(.3)
            if "Salva" in str(await u.js("document.title", principale=True)): break
    r = await passo(u, r, "Salva la scelta", chi=due)
    ver(r["esito"] == "fatto", "il sito ridisegna di continuo, e un clic altrove che non cambia niente: la guida resta", r)
    # dentro un elenco che scorre
    async def nella_lista(): await asyncio.sleep(1.2); await u.foto("21-elenco"); await u.clicca("Voce numero 22")
    r = await jackA("guida", che="vedi", col_testo=True); r = await passo(u, r, "Voce numero 22", chi=nella_lista) if any(x["n"] == "Voce numero 22" for x in r["pagina"]["voci"].values()) else {"esito": "non in elenco", "voci": r["pagina"]["elenco"][-300:]}
    ver(r["esito"] == "fatto", "una voce dentro un elenco che scorre", r)

async def campi(u, apri):
    r = await apri("modulo.html"); n = numero
    async def scrive(id, testo, poi=None):
        await u.clicca(id); await u.scrivi(testo); await asyncio.sleep(.2)
        if poi: await poi()
    async def invio():
        for t in ("keyDown", "keyUp"): await u.manda("Input.dispatchKeyEvent", {"type": t, "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "text": "\r" if t == "keyDown" else ""})
    r = await passo(u, r, "Nome e cognome", fai="scrivi", testo="Scrivi il tuo nome", avanti="Avanti", chi=lambda: scrive("n", "Piero Verdolini", invio))
    ver(r["esito"] == "fatto" and not r.get("tasto") and not r["altra"] and "Piero" not in json.dumps(r), "Invio in un modulo a meta' vuol dire Avanti (il sito non lo sente), e quello che ha scritto non esce", r)
    ver("gia' riempito" in r["pagina"]["elenco"], "ma si sa che e' riempito", r["pagina"]["elenco"][:300])
    r = await passo(u, r, "Email", fai="scrivi", testo="Scrivi la tua email", valore="piero@verdolini.example", cursore=True, avanti="Avanti", chi=lambda: u.scrivi("piero@verdolini.example"))
    ver(r["esito"] == "fatto" and r.get("giusto"), "il cursore e' gia' nel campo dopo, e col valore giusto va avanti da sola", r)
    r = await passo(u, r, "Password", fai="scrivi", testo="Scrivi la tua password", valore="NONDEVEVEDERSI", fallo="Scrivilo tu", avanti="Avanti", chi=lambda: scrive("p", "segretissima", lambda: u.foto("22-password")))
    ver(r["esito"] == "aspetto", "password scritta e cursore ancora li': si aspetta", r)
    async def esce(): await u.clic(20, 500)
    t = asyncio.create_task(jackA("guida", che="passo", ancora=True, secondi=8)); await asyncio.sleep(.3); await esce(); r = await t
    ver(r["esito"] == "fatto" and "segretissima" not in json.dumps(r), "«ancora»: lo stesso passo continua, e uscito dal campo e' fatto", r)
    async def spunta(): await u.clicca("Ho letto le condizioni")
    r = await passo(u, r, "Ho letto le condizioni", fai="clicca", chi=spunta)
    ver(r["esito"] == "fatto" and "spuntata" in r["pagina"]["elenco"], "una casella", r)
    r2 = await passo(u, r, "Città", fai="scegli", testo="Scegli «Sabaudia»", valore="Sabaudia", secondi=3)
    ver(r2["esito"] == "aspetto", "nessuno fa niente: aspetto", r2)
    await jackA("guida", che="attesa", testo="Guardo la pagina…"); await asyncio.sleep(.5); await u.foto("23-attesa")
    await jackA("guida", che="fine", testo="Fatto"); await asyncio.sleep(.4); await u.foto("24-fine")
    r = await jackA("guida", che="passo", testo="Prendi il telefono e approva l'accesso", perche="Ti arriva una notifica dall'app della banca.", fai="tu", avanti="Fatto", passo="Passo 6", parole=PAROLE, secondi=3)
    ver(r["esito"] == "aspetto", "un passo senza un punto nella pagina", r)

async def chiave(u, apri):
    """Da un sito all'altro: «1 Copia la chiave», «2 Incolla qui», «3 Salva». Il numero si legge da lontano, il cursore e' gia' nel campo, e quello che si incolla non esce mai dalla pagina."""
    r, v = await apri("chiave.html"), {}
    parole = {**PAROLE, "non è lei": "Questa non sembra una chiave"}
    async def guarda(nome):
        v[nome] = (await u.segno("pianeta"), await u.segno("testo"), await u.scritto("nuvola"))
        await u.foto("9" + nome)
    async def copia():
        await guarda("5-copia")
        await u.copia("frase")   # ha preso la cosa sbagliata: qui non si puo' sapere
    r = await passo(u, r, "Copy", testo="Copia la chiave", perche="Selezionala, poi premi Ctrl + C", tappa=1, grande=True, copia=True, passo="Passo 1", parole=parole, chi=copia)
    pianeta, testo, detto = v["5-copia"]
    ver(r["esito"] == "fatto" and pianeta and pianeta[2:] == [33, 33] and testo and testo[3] >= 29 and detto and detto.startswith("1 Copia la chiave") and "Passo" not in detto, "«Copia la chiave» grande, col suo numero nel pianeta; copiata con la tastiera il passo e' fatto", (r, v))
    async def incolla():
        await guarda("6-incolla"); v["fuoco"] = await u.js("document.activeElement.id")
        await u.scorciatoia("paste"); v["sbagliata"] = (await u.js("document.getElementById('v').value"), await u.scritto("nuvola")); await u.foto("97-non-e-lei")
        for t in ("keyDown", "keyUp"): await u.manda("Input.dispatchKeyEvent", {"type": t, "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "text": "\r" if t == "keyDown" else ""})
        await u.clicca("nome"); await asyncio.sleep(.3)   # esce dal campo, e il passo resta li'
        v["ancora"] = (await u.js("document.title"), await u.si_vede("nuvola"))
        await u.copia("ch"); await u.clicca("v"); await u.js("document.getElementById('v').select()"); await u.scorciatoia("paste")
    r = await passo(u, r, "Value", fai="scrivi", testo="Incolla qui", perche="Premi Ctrl + V", tappa=2, grande=True, incolla=True, cursore=True, passo="Passo 2", parole=parole, chi=incolla)
    ver(v["6-incolla"][2] and v["6-incolla"][2].startswith("2 Incolla qui Premi Ctrl + V") and v["fuoco"] == "v", "«Incolla qui»: il cursore e' gia' nel campo", v)
    ver(v["sbagliata"][0] == "ciao a tutti" and "Questa non sembra una chiave" in str(v["sbagliata"][1]) and v["ancora"] == ("Le variabili", True), "incollata un'altra cosa: lo dice, l'Invio non arriva al sito, e il passo resta", v)
    ver(r["esito"] == "fatto" and await u.js("document.getElementById('v').value") == "chiave-finta-0123456789abcdef" and "chiave-finta" not in json.dumps(r) and "ciao a tutti" not in json.dumps([r.get("n"), r.get("cambi")]), "incollata quella giusta si va avanti da soli, e quello che ha incollato non esce", r)
    async def salva(): await guarda("8-salva"); await u.clicca("s")
    r = await passo(u, r, "Save changes", testo="Salva", perche="Clicca «Save changes»", tappa=3, grande=True, passo="Passo 3", parole=parole, chi=salva)
    ver(r["esito"] == "fatto" and str(v["8-salva"][2]).startswith("3 Salva") and r["pagina"]["titolo"] == "Salvate 1 29", "e poi si salva", (r["esito"], v["8-salva"], r["pagina"]["titolo"]))
    r = await passo(u, r, "Altro", passo="Passo 4", tappa=4, chi=lambda: guarda("9-piccolo"), secondi=3)
    ver(v["9-piccolo"][0] and v["9-piccolo"][0][2:] == [25, 25] and str(v["9-piccolo"][2]).startswith("4 Clicca «Altro»") and "Passo" not in str(v["9-piccolo"][2]), "nelle altre guide il numero e' un pianeta piu' piccolo, e non e' scritto due volte", v["9-piccolo"])


async def due_siti(u, apri):
    """La guida intera, col motore vero (app/guida_chiave.py) e senza AI: una chiave da un sito a un altro. L'utente fa solo quello che il riquadro gli indica."""
    usati, visti, chieste, a_che_punto, detti = [], [], [], [], []
    await apri("lunga.html"); porta = await u.js("location.port")
    async def usa(che, **a):
        r = await jackA("guida", che=che, **a); usati.append(r)
        return r
    async def apre(dove):
        r = await jackA("apri", url=dove); usati.append(r)
        return "" if r.get("ok") else "no"
    async def fallo(p):
        r = await jackA("scrivi" if p.fai == "scrivi" else "clicca", numero=p.numero, nome=p.nome, **({"testo": p.valore, "sostituisci": True} if p.fai == "scrivi" else {})); usati.append(r)
        return "" if r.get("ok") else "no"
    async def ai(messaggi): chieste.append(messaggi); return ""
    r = G.replace(G.chiede("fammi vedere dove clicco per mettere la chiave di OpenRouter su Render"), sito="Modelli Verdolini", url=f"http://chiavi.localhost:{porta}/chiavi.html", porta_a=("Nuvola Verdolini", f"http://nuvola.localhost:{porta}/variabili.html"))
    g = guida_chiave.Chiave(G.Mani(usa, apre, fallo, ai, detti.append, numero=MIA.get(), tr=lambda f, *v: lingue.tr("it", f, *v)), r, "it", ("prova", "due-siti"), scrive=True, segna=a_che_punto.append)
    async def segue():
        prima = None
        while True:
            qui = (pc_browser._MANI.get(f"m{MIA.get()}") or {}).get("guida")   # fra il primo sito e il secondo quella mano non ha nessuna pagina
            if not qui or qui is prima or qui["successo"].is_set():
                await asyncio.sleep(.05); continue
            prima, a = qui, qui["a"]
            await u.segui(); await asyncio.sleep(1.3)   # il tempo di leggere
            fuoco = await u.js("document.activeElement.id") if a.get("incolla") else ""
            visti.append((a.get("tappa"), a["testo"], await u.scritto("nuvola"), fuoco)); await u.foto(f"80-{len(visti)}-{re.sub(r'[^a-z]+', '-', a['testo'].lower())[:24]}")
            if a.get("incolla"): await u.scorciatoia("paste"); continue
            x, y, w, h = await u.segno("segno"); await u.clic(x + w / 2, y + h / 2)
    chi, fa, t0 = asyncio.create_task(segue()), asyncio.create_task(g.fai()), time.time()
    await asyncio.wait({chi, fa}, timeout=90, return_when=asyncio.FIRST_COMPLETED)
    if not fa.done():   # se si ferma, che si sappia dove
        m = pc_browser._MANI.get(f"m{MIA.get()}") or {}
        ver(False, "la guida arriva in fondo", ("l'utente: " + repr(chi.exception()) + " ".join(traceback.format_tb(chi.exception().__traceback__)[-2:]) if chi.done() else "l'utente aspetta", visti, detti[-6:], a_che_punto, str(usati[-1:])[:700], (m.get("guida") or {}).get("a")))
        chi.cancel(); fa.cancel()
        return
    chi.cancel(); fine = fa.result()
    if not fine.bene:   # tutto il racconto: che cosa ha detto Jack, e che cosa ha risposto il PC
        print("    detti:", detti, "\n    il PC:", *[str({k: (list(v["voci"].items())[:14] if k == "pagina" and isinstance(v, dict) and v.get("voci") else str(v)[:160]) for k, v in r.items()})[:1500] for r in usati[-14:]], sep="\n      ", flush=True)
    ver(fine.bene and fine.testo.startswith("Fatto: la chiave di Modelli Verdolini adesso è su Nuvola Verdolini. Lì si chiama «"), f"una chiave da un sito all'altro, dal primo clic alla fine ({time.time() - t0:.0f}s)", (fine, visti, detti[-8:]))
    ver([v[1] for v in visti] == ["Clicca «Create API Key»", "Clicca «Create»", "Copia la chiave", "Clicca «Add environment variable»", "Incolla qui", "Salva"] and [v[0] for v in visti if v[0]] == [1, 2, 3], "sei clic in tutto, e i tre che contano sono numerati", visti)
    ver(visti[4][3] == "valore" and "È questa icona" in str(visti[2][2]) and "Save, rebuild, and deploy" in str(visti[5][2]), "l'icona per copiare e' riconosciuta, e da incollare il cursore e' gia' li'", visti)
    aperte = {x["url"].split("//")[-1].split(":")[0]: x["targetId"] for x in (await u.filo.manda("Target.getTargets"))["targetInfos"] if ".localhost" in x["url"]}
    await u.segui(); messa = await u.js("window.salvata")
    ver(messa and messa[1] == D.CHIAVE and re.fullmatch(r"[A-Z_]+_API_KEY", messa[0]), "di la' c'e' proprio quella chiave, col suo nome", messa)
    ver({"chiavi.localhost", "nuvola.localhost"} <= set(aperte), "il primo sito resta aperto nella sua scheda", aperte)
    ver(D.CHIAVE not in json.dumps([usati, visti, detti, fine.testo, a_che_punto], ensure_ascii=False, default=str) and not chieste, "la chiave non e' mai uscita dal browser, e nessuna AI ci e' servita", (chieste[:1], a_che_punto))
    ver(a_che_punto == [0, 1, 2, 3], "e il pannello sa sempre a che passo si e'", a_che_punto)


async def riquadro(u, apri):
    r = await apri("riquadro.html")
    async def iscriviti(): await asyncio.sleep(.6); await u.foto("25-riquadro"); await u.clicca_dentro("Iscriviti")
    r = await passo(u, r, "Iscriviti", chi=iscriviti)
    ver(r["esito"] == "fatto", "un pulsante dentro il riquadro di un altro sito", r)
    async def scrive(): await u.clicca_dentro("La tua email"); await u.scrivi("piero@verdolini.example"); await asyncio.sleep(.3)
    r = await passo(u, r, "La tua email", fai="scrivi", testo="Scrivi la tua email", valore="piero@verdolini.example", chi=scrive)
    ver(r["esito"] == "fatto", "un campo dentro il riquadro", r)
    async def giu(): await asyncio.sleep(1.2); await u.foto("26-riquadro-giu"); await u.clicca_dentro("Regolamento")
    r = await passo(u, r, "Regolamento", chi=giu, secondi=7)
    ver(r["esito"] == "fatto", "un pulsante piu' giu' dentro il riquadro: lo si porta in vista", r)


async def fila(u, apri):
    """I passi dopo li ha gia' il PC: compaiono da soli, subito."""
    async def aspetta_disegno(prima, quale):
        m = pc_browser._MANI[f"m{MIA.get()}"]; t0 = time.time()
        for _ in range(600):
            if m.get("guida") and m["guida"] is not prima and m["guida"].get("n") == quale: return time.time() - t0
            await asyncio.sleep(.02)
        return 99
    r = await apri("conto.html"); m = pc_browser._MANI[f"m{MIA.get()}"]
    poi = [{"nome": "Disattiva la bolletta di carta", "fai": "clicca", "testo": "Clicca «Disattiva la bolletta di carta»", "passo": "Passo 2"}, {"nome": "Prenota un appuntamento", "fai": "clicca", "testo": "Clicca «Prenota un appuntamento»"}]
    tempo = []
    async def uno():
        g = m["guida"]; await u.clicca("Vedi le bollette"); tempo.append(await aspetta_disegno(g, "Disattiva la bolletta di carta")); await u.foto("30-fila")
    r = await passo(u, r, "Vedi le bollette", chi=uno, passo="Passo 1", fallo="Fallo tu", poi=poi)
    ver(r["esito"] == "fatto" and r.get("avanti") == 1 and r["altra"] and r["pagina"]["titolo"] == "Le tue bollette", f"il passo dopo compare da solo nella pagina nuova ({tempo[0]:.2f}s dal clic)", r)
    # l'utente e' piu' veloce del server: clicca prima che qualcuno chieda «ancora», e il clic cambia pagina
    async def domanda(): await u.clicca("Disattiva la bolletta di carta"); 
    asyncio.create_task(domanda())
    for _ in range(40):   # su un PC carico la finestrella compare dopo
        await asyncio.sleep(.2)
        try: await u.manda("Page.handleJavaScriptDialog", {"accept": True}); break
        except RuntimeError: pass
    await asyncio.sleep(.5)
    t0 = time.time(); r = await jackA("guida", che="passo", ancora=True, poi=poi[1:], secondi=8)
    ver(r["esito"] == "fatto" and r.get("avanti") == 1, f"ha cliccato prima che il server chiedesse: non si perde ({time.time()-t0:.1f}s)", r)
    async def link(): await u.clicca("Prenota un appuntamento")
    asyncio.create_task(link()); r = await jackA("guida", che="passo", ancora=True, poi=[{"nome": "Email", "fai": "scrivi", "testo": "Scrivi la tua email", "avanti": "Avanti"}], secondi=10)
    ver(r["esito"] == "fatto" and r["scheda"] and r.get("avanti") == 1, "anche in una scheda nuova", r)
    # un modulo: il riquadro passa da un campo all'altro
    await u.segui(); r = await jackA("guida", che="vedi", col_testo=True)
    poi = [{"nome": "Email", "fai": "scrivi", "testo": "Scrivi la tua email", "avanti": "Avanti", "cursore": True}, {"nome": "Ho letto le condizioni", "fai": "spunta", "testo": "Spunta «Ho letto le condizioni»"}, {"nome": "Continua", "fai": "clicca", "testo": "Clicca «Continua»", "passo": "Ultimo passo"}]
    async def scrive():
        await u.clicca("n"); await u.scrivi("Piero Verdolini"); g = m["guida"]
        for t in ("keyDown", "keyUp"): await u.manda("Input.dispatchKeyEvent", {"type": t, "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "text": "\r" if t == "keyDown" else ""})
        tempo.append(await aspetta_disegno(g, "Email"))
    r = await passo(u, r, "Nome e cognome", fai="scrivi", testo="Scrivi il tuo nome", avanti="Avanti", chi=scrive, poi=poi)
    ver(r["esito"] == "fatto" and r.get("avanti") == 1 and tempo[1] < 3, f"nel modulo passa subito al campo dopo ({tempo[1]:.2f}s)", r)
    async def mail(): await asyncio.sleep(.3); await u.scrivi("piero@verdolini.example"); await u.clicca("Ho letto le condizioni")   # va avanti da solo, e spunta gia' la casella dopo
    asyncio.create_task(mail()); r = await jackA("guida", che="passo", ancora=True, poi=poi[1:], secondi=8)
    ver(r["esito"] == "fatto" and r.get("avanti") == 2 and "piero@" not in json.dumps(r), "la casella l'ha gia' spuntata lui: quel passo si salta", r)
    r = await jackA("guida", che="trova"); await asyncio.sleep(1.2); await u.foto("31-trova"); ver(r["esito"] == "trova", "«non lo trovo»: si rifa' vedere", r)
    r = await jackA("guida", che="fine", testo="Fatto"); ver(r["ok"] and m["dell_utente"] and not m["guidata"], "alla fine la pagina e' dell'utente", r)


async def righe(u, apri):
    """Elenchi che riusano le righe, caselle gia' spuntate, pulsanti muti."""
    from app import pc_guida
    r = await apri("elenco.html"); m = pc_browser._MANI[f"m{MIA.get()}"]
    quale = lambda r, n, g: int(next(k for k, x in r["pagina"]["voci"].items() if x["n"] == n and x.get("g") == g))
    posto = lambda: asyncio.to_thread(pc_browser._js, m, pc_guida.chiama("posto"), 5)
    async def scorre():
        prima = await posto(); await u.js("(()=>{scorri();return 1})()", principale=True); await asyncio.sleep(1.2); dopo = await posto(); await u.foto("40-righe")
        ver(prima and dopo and abs(prima["y"] - dopo["y"] - 53) < 2, "le righe cambiano posto: il riquadro segue la riga giusta", (prima, dopo))
        await u.js("(()=>{const i=nomi.indexOf('Lago 44');nomi.splice(i,1);disegna();return 1})()", principale=True)
    m0 = m.get("guida")
    t = asyncio.create_task(jackA("guida", che="passo", numero=quale(r, "Elimina", "Lago 44"), nome="Elimina", testo="Clicca «Elimina», accanto a «Lago 44»", parole=PAROLE, secondi=9, fallo="Fallo tu"))
    while not (m.get("guida") and m["guida"] is not m0): await asyncio.sleep(.05)
    await asyncio.sleep(1.2)
    x, y, w, h = await u.segno("nuvola"); (a, b_) = await u.js("[...document.querySelectorAll('b')].filter((e)=>e.textContent==='Lago 44').map((e)=>{const i=document.createRange();i.selectNodeContents(e);const r=i.getBoundingClientRect();return [[r.left,r.top],[r.right,r.bottom]]})[0]")
    ver(b_[0] <= x or a[0] >= x + w or b_[1] <= y or a[1] >= y + h, "la nuvoletta non copre il nome della riga, che serve per riconoscerla", ((x, y, w, h), a, b_))
    await scorre(); r = await t
    ver(r["esito"] == "sparito", "la riga non c'e' piu': il riquadro non resta su quella dopo", r)
    t0 = time.time(); r2 = await jackA("guida", che="passo", numero=numero(r, "Ricevi le notizie"), nome="Ricevi le notizie", fai="spunta", testo="Spunta «Ricevi le notizie»", parole=PAROLE, secondi=6)
    ver(r2["esito"] == "fatto" and r2.get("gia"), f"casella gia' spuntata: non si chiede ({time.time()-t0:.1f}s)", r2)
    r = await passo(u, r2, "Ricevi le notizie", fai="spunta", valore="no", testo="Togli la spunta da «Ricevi le notizie»", chi=lambda: u.clicca("n"))
    ver(r["esito"] == "fatto" and not r.get("gia"), "togliere una spunta", r)
    async def due_volte():
        await u.js("document.getElementById('n').checked=true", principale=True); await u.clicca("n"); await asyncio.sleep(.6); await u.clicca("n")
    r = await jackA("guida", che="vedi", col_testo=True); r = await passo(u, r, "Ricevi le notizie", fai="spunta", chi=due_volte)
    ver(r["esito"] == "fatto" and await u.js("document.getElementById('n').checked", principale=True), "spunta tolta per sbaglio: il riquadro aspetta quella giusta", r)
    await u.js("(()=>{ferma(1);return 1})()", principale=True); await asyncio.sleep(.4); r = await jackA("guida", che="vedi", col_testo=True)
    r = await passo(u, r, "Aggiorna", chi=lambda: u.clicca("muto")); await u.js("(()=>{ferma(0);return 1})()", principale=True)
    ver(r["esito"] == "fatto" and r.get("vuoto"), "un pulsante che non fa niente: lo dice", r)
    n = next(int(k) for k, x in r["pagina"]["voci"].items() if x["n"].startswith("Invia di nuovo"))
    r = await jackA("guida", che="passo", numero=n, testo="Clicca «Invia di nuovo»", parole=PAROLE, secondi=4)
    ver(r["esito"] == "aspetto", "un conto alla rovescia nel nome non confonde", r)


async def chat(u, apri):
    """Mentre un passo aspetta, dalla chat arrivano una domanda, «non lo trovo», «fatto»: il passo resta quello."""
    c_e = lambda: u.js("document.querySelectorAll('div[popover]').length", principale=True)
    r = await apri("conto.html"); m = pc_browser._MANI[f"m{MIA.get()}"]
    async def domanda():
        prima = (m["elementi"], m["vista"], m["guida"])
        v = await jackA("guida", che="vedi", col_testo=True)
        ver(v["ok"] and v["pagina"]["testo"] and (m["elementi"], m["vista"], m["guida"]) == prima and await c_e() == 1, "una domanda a meta' di un passo: si legge la pagina, e il riquadro resta", v)
        t = await jackA("guida", che="trova"); ver(t["esito"] == "trova", "«non lo trovo» a meta' di un passo", t)
        await asyncio.sleep(.5); await u.foto("90-domanda"); await u.clicca("Vedi le bollette")
    r = await passo(u, r, "Vedi le bollette", chi=domanda)
    ver(r["esito"] == "fatto" and r["pagina"]["titolo"] == "Le tue bollette", "poi il clic vale come sempre", r)
    async def detto(): ver((await jackA("guida", che="detto", parola="altrove"))["esito"] == "detto", "«torna indietro» scritto in chat")
    r = await passo(u, r, "Disattiva la bolletta di carta", chi=detto); ver(r["esito"] == "altrove" and r["pagina"]["voci"], "…e il passo finisce subito, con la pagina di adesso", r)
    async def fallo(): await jackA("guida", che="detto", parola="fallo")
    r = await passo(u, r, "Prenota un appuntamento", chi=fallo, fallo="Fallo tu"); ver(r["esito"] == "fallo", "«fallo tu» scritto in chat", r)
    r = await jackA("clicca", nome="Prenota un appuntamento"); r = await jackA("guida", che="vedi"); ver(r["ok"] and r["pagina"]["titolo"], "Jack lo fa, e la guida riparte dalla pagina nuova", r)


async def stop(u, apri):
    """Lo Stop toglie tutto subito, anche fra un passo e l'altro."""
    from app import pc_schermo, cornice
    c_e = lambda: u.js("document.querySelectorAll('div[popover]').length", principale=True)
    r = await apri("conto.html"); m = pc_browser._MANI[f"m{MIA.get()}"]
    async def ferma(): await asyncio.to_thread(pc_schermo.esegui, "schermo_ferma", {})
    r1 = await passo(u, r, "Vedi le bollette", chi=ferma); await asyncio.sleep(.6)
    ver(r1.get("fermato") and not await c_e(), "Ferma durante un passo", (r1, await c_e()))
    cornice.nuova_richiesta(); r = await jackA("guida", che="vedi", col_testo=True); await jackA("guida", che="attesa", testo="Guardo la pagina…"); c1 = await c_e()
    await asyncio.to_thread(pc_schermo.esegui, "schermo_ferma", {}); await asyncio.sleep(.8)
    ver(c1 == 1 and not await c_e(), "Ferma fra un passo e l'altro", (c1, await c_e()))
    r = await jackA("guida", che="vedi", col_testo=True); ver(r.get("fermato"), "dopo Ferma non riparte da sola", r)


async def elenchi(u, apri):
    r = await apri("lingue.html"); p, voci = r["pagina"], r["pagina"]["voci"]
    ver(p["titoli"] == ["Annunci", "Vendi con un account gratuito"], "le scritte grandi che si vedono: ne' quelle del menu ne' quelle piu' giu'", p["titoli"])
    ver(not any("negozio" in v["n"] for v in voci.values()), "un cassetto scivolato fuori dallo schermo non c'e' nell'elenco", [v["n"] for v in voci.values()])
    esempio, posta = (next((v for v in voci.values() if parola in v["n"]), {}) for parola in ("Bicicletta", "email"))
    ver(esempio.get("es") is True and esempio.get("sopra", "").startswith("Scrivi l'oggetto") and "es" not in posta and posta.get("a") == "email", "un campo che dentro ha solo un esempio, e quello che c'e' scritto sopra", (esempio, posta))
    r = await passo(u, r, "Lingua: Italiano", chi=lambda: u.clicca("apre"))
    nuove = [(int(n), v) for n, v in r["pagina"]["voci"].items() if n not in voci]
    ver(r["esito"] == "fatto" and not r.get("vuoto") and len(nuove) == 20 and not any("sei qui" in v["s"] for _n, v in nuove), "un menu che si apre dopo un secondo e mezzo: si aspetta, e «sei qui» detto di tutte non vale", (r.get("vuoto"), [v for _n, v in nuove][:3]))
    m, misure = pc_browser._MANI[f"m{MIA.get()}"], {}
    async def sceglie():
        misure["segno"] = await asyncio.to_thread(pc_browser._js, m, pc_guida.chiama("posto"), 6)
        misure["menu"] = await u.js("(()=>{const r=document.getElementById('menu').getBoundingClientRect();return {x:r.left,y:r.top,w:r.width,h:r.height}})()")
        await u.foto("40-elenco")
        await u.clic(misure["menu"]["x"] + 60, misure["menu"]["y"] + 60)
    r = await passo(u, r, nuove[0][1]["n"], numeri=[n for n, _v in nuove], testo="Scegli la lingua", chi=sceglie)
    s, q = misure["segno"], misure["menu"]
    ver(s and q and abs(s["y"] - q["y"]) <= 3 and abs(s["h"] - q["h"]) <= 5 and abs(s["x"] - q["x"]) <= 3, "venti lingue in un riquadro che scorre: il disegno sta attorno a quello che se ne vede", misure)
    ver(r["esito"] == "fatto" and r.get("quale") and await u.js("document.title") == f"scelto {r['quale']}", "e si sa quale ha scelto", r.get("quale"))


async def lunga(u, apri):
    r = await apri("lunga.html"); p = r["pagina"]
    nomi = lambda x: {v["n"]: v for v in x.values()}  # noqa: E731
    voci, giu = nomi(p["voci"]), nomi(p["lontane"])
    ver("Domanda di invalidità" not in voci and giu.get("Domanda di invalidità", {}).get("dove") == "più giù", "un link a dodici schermi da qui c'e', fra quelli lontani", list(giu))
    ver("Salta al contenuto" not in voci and "Salta al contenuto" not in giu, "un link sopra la cima della pagina, che non vede nessuno, no", list(voci))
    ver("Carrello" not in voci and "Carrello" not in giu, "e nemmeno un pulsante in una barra che esce di lato", list(voci))
    ver(voci["Verdolini"].get("qui") is True and "qui" not in voci["Vai ai prezzi"] and "qui" not in voci["Notizie"], "si sa quale link riporta alla stessa pagina; uno che porta a un punto della pagina no", voci)
    t = time.time()
    chiuse = (await jackA("guida", che="vedi", voci_utili=["psicologo", "congedo"]))["pagina"]["chiuse"]
    ver([x[0] for x in chiuse[:2]] in (["Bonus psicologo", "Congedo parentale"], ["Congedo parentale", "Bonus psicologo"]) and chiuse[0][1] == numero(r, "Menu"), f"fra trecento voci dei menu, prima quelle che si cercano ({time.time() - t:.1f}s)", chiuse[:3])
    r = await passo(u, r, "Menu", chi=lambda: u.clicca("apre")); p, voci = r["pagina"], nomi(r["pagina"]["voci"])
    await u.foto("50-cassetto")
    ver(p["coperte"] and p["davanti"] and "Notizie" not in voci and "Servizi usati di frequente Apri" in voci and "Menu" in voci, "un cassetto grande dentro una barra piccola copre quello che ha sotto", (p["coperte"], p["davanti"], list(voci)[:12]))
    ver(nomi(p["lontane"]).get("Bonus psicologo", {}).get("d") is True, "l'ultima di trecento voci, in fondo al cassetto, si trova per nome", list(nomi(p["lontane"]))[-3:])
    chiuse = (await jackA("guida", che="vedi", voci_utili=["congedo"]))["pagina"]["chiuse"]
    ver(chiuse[:1] and chiuse[0][:2] == ["Congedo parentale", numero(r, "Servizi usati di frequente Apri")], "una tendina che non dice di essere chiusa: la voce, e il pulsante che la apre", chiuse[:3])
    r = await passo(u, r, "Menu", chi=lambda: u.clicca("apre"))
    lontano = next(int(n) for n, v in r["pagina"]["lontane"].items() if v["n"] == "Domanda di invalidità")
    r["pagina"]["voci"][str(lontano)] = r["pagina"]["lontane"][str(lontano)]
    async def ci_va(): await asyncio.sleep(1.2); await u.foto("51-lontano"); await u.clicca("Domanda di invalidità")
    r = await passo(u, r, "Domanda di invalidità", chi=ci_va)
    ver(r["esito"] == "fatto" and r["pagina"]["titolo"] == "Prenota la visita", "e la guida ci porta: dodici schermi piu' giu', un clic", r)


async def pezzi(u, apri):
    """Il fondo che si disegna solo quando ci si arriva, i pulsanti fatti di componenti, i link che riportano indietro (subito.it, ikea.com e deepl.com, 27/12/2026)."""
    r = await apri("pezzi.html"); p = r["pagina"]
    nomi = lambda x: {v["n"]: v for v in x.values()}  # noqa: E731
    giu, voci = nomi(p["lontane"]), nomi(p["voci"])
    ver("Inserisci annuncio" in giu and any("Regole di chi vende" in n for n in giu), "un pezzo non ancora disegnato: i suoi link si chiamano gia' come si leggeranno", list(giu))
    ver(giu.get("Inserisci annuncio", {}).get("pari") == numero(r, "Vendi") and "pari" not in next(v for n, v in giu.items() if "Regole" in n), "e di uno si sa che porta dove porta «Vendi», li' in cima", giu)
    campo = next((v for v in voci.values() if v["t"] == "campo di testo"), {})
    ver(campo.get("es") and campo.get("sopra") == "Scrivi l'oggetto del tuo annuncio", "il campo che ha dentro solo un esempio si chiama come la domanda, anche cinque scatole piu' su", campo)
    lontano = next(int(n) for n, v in p["lontane"].items() if "Regole di chi vende" in v["n"])
    r["pagina"]["voci"][str(lontano)], nome, visto = p["lontane"][str(lontano)], p["lontane"][str(lontano)]["n"], []
    async def ci_va():
        t0 = time.time()
        while time.time() - t0 < 4 and not (visto and visto[-1][1] == visto[-2:][0][1] and len(visto) > 2):
            q = await u.dove("Regole di chi vende"); visto.append((round(time.time() - t0, 2), q and round(q[1]))); await asyncio.sleep(.08)
        await asyncio.sleep(.9); await u.foto("57-in-fondo"); await u.clicca("Regole di chi vende")
    x = await passo(u, r, nome, chi=ci_va, dopo=.05)
    ver(x["esito"] == "fatto" and x["pagina"]["titolo"] == "Il mio conto · Verdolini Energia" and visto[-1][0] < 2.2, f"a tredici schermi da qui: ci si arriva in {visto[-1][0]}s, il disegno resta e il clic vale", (x.get("esito"), x.get("n"), x.get("cambi"), x.get("altra"), (x.get("pagina") or {}).get("titolo"), visto[-6:]))
    r = await apri("pezzi.html?avviso")
    ver(await u.js("document.title") == "Scelto: Rifiuta tutti", "un avviso dei cookie fatto di componenti: Jack dice di no da solo", await u.js("document.title"))
    vero = pc_guida._sgombra
    def arriva(b, m, *x):   # fra lo sguardo ai cookie e la lettura della pagina
        b._js(m, 'document.dispatchEvent(new Event("arriva"))')
        return vero(b, m, *x)
    pc_guida._sgombra = arriva
    try:
        r = await apri("pezzi.html?tardi")
    finally:
        pc_guida._sgombra = vero
    ver(await u.js("document.title") == "Scelto: Rifiuta tutti" and not r["pagina"]["cookie"], "anche a quello arrivato proprio mentre la guida leggeva", (await u.js("document.title"), r["pagina"].get("davanti")))
    r = await apri("pezzi.html?annidato")
    ver(await u.js("document.title") == "Scelto: Rifiuta", "anche quando sta tutto dentro ad altri componenti (iliad.it)", await u.js("document.title"))
    r = await apri("pezzi.html?avviso&muro")
    suoi = {v["n"]: v.get("l") for v in r["pagina"]["voci"].values() if v.get("d")}
    ver(set(suoi) == {"Accetta tutti", "Decidi tu", "Rifiuta e abbonati"} and not any(v.get("icona") for v in r["pagina"]["voci"].values() if v.get("d")), "e quando non c'e' un no, i pulsanti hanno il loro nome e non «questa icona»", suoi)
    r = await apri("giro-a.html")
    r = await passo(u, r, "La seconda", chi=lambda: u.clicca("La seconda"))
    state = {v["n"]: bool(v.get("stata")) for v in r["pagina"]["voci"].values()}
    ver(state == {"La prima": True, "La seconda": False, "La terza": False}, "si sa quale link riporta a una pagina gia' passata", state)
    r = await passo(u, r, "La prima", chi=lambda: u.clicca("La prima"))
    state = {v["n"]: bool(v.get("stata")) for v in r["pagina"]["voci"].values()}
    ver(not any(state.values()), "chi torna indietro da solo puo' riprendere la stessa strada", state)
    r = await passo(u, r, "La terza", chi=lambda: u.clicca("La terza"))
    state = {v["n"]: bool(v.get("stata")) for v in r["pagina"]["voci"].values()}
    ver(not any(state.values()), "dove si entra con una password si ricomincia: dopo l'accesso la pagina di prima puo' essere quella giusta", state)
    # Un clic che cambia pagina in un attimo: la notizia del clic si puo' perdere, e lo dice la pagina dove si e' arrivati.
    senti, mia = pc_guida._senti, lambda m: m is pc_browser._MANI[f"m{u.mano}"]
    pc_guida._senti = lambda b, m, qui: [x for x in senti(b, m, qui) if not mia(m) or x.get("che") not in ("premuto", "fatto", "altrove")]
    try:
        r = await apri("conto.html"); x = await passo(u, r, "Vedi le bollette", chi=lambda: u.clicca("Vedi le bollette"))
        r = await apri("giro-a.html"); y = await passo(u, r, "La seconda", chi=lambda: u.clicca("La terza"))
    finally:
        pc_guida._senti = senti
    ver(x["esito"] == "fatto" and x["altra"] and y["esito"] == "altrove", "il clic arriva alla pagina del link indicato prima che si sappia: vale; a un'altra no", (x.get("esito"), x.get("altra"), y.get("esito")))


async def avvisi(u, apri):
    """Il «no» ai cookie quando il sito ne apre un secondo sopra al primo, quando il pulsante comincia con una X, quando e' una × senza nome (mediasetinfinity.mediaset.it, ansa.it, intesasanpaolo.com, 27/12/2026)."""
    async def scelto():
        for _ in range(12):
            if "Scelto" in (t := str(await u.js("document.title"))):
                return t
            await jackA("guida", che="vedi"); await asyncio.sleep(.25)
        return t
    await apri("due-no.html"); t = await scelto()
    ver(t == "Scelto: Accetta cookie strettamente necessari (1)", "detto di no, il sito ne apre un altro sopra: si risponde di no anche a quello, e il primo non si ripreme", t)
    await apri("ics.html"); t = await scelto()
    ver(t == "Scelto: X Continua senza accettare", "«X Continua senza accettare»", t)
    await apri("chiudi-no.html"); t = await scelto()
    ver(t == "Scelto: x", "una × senza nome, e c'e' scritto che chiudendo non si acconsente", t)
    r = await apri("chiudi-si.html"); await asyncio.sleep(.6); t = await u.js("document.title")
    ver(t == "La banca" and r["pagina"]["voci"], "…ma dove chiudere vuol dire si' non si tocca", t)
    await apri("ferma.html"); p = (await jackA("guida", che="vedi"))["pagina"]
    ver("temporaneamente bloccata" in p["testo"], "una pagina quasi vuota dice da sola perche'", p)
    p = (await apri("passante.html"))["pagina"]; nomi_ = [v["n"] for v in p["voci"].values()]
    ver("Supporto" in nomi_ and "Menu Supporto" not in nomi_ and "Compra" in nomi_, "un pulsante trasparente, che il mouse attraversa, non si indica: sotto c'e' il link vero", nomi_)


async def nomi(u, apri):
    """Come si chiama quello che non ha una scritta, e di che cosa parla un pulsante uguale agli altri."""
    from app import guida, pc_guida
    r = await apri("nomi.html"); p, m = r["pagina"], pc_browser._MANI[f"m{MIA.get()}"]
    voci = list(p["voci"].values())
    icone = [v["n"] for v in voci if v["n"].endswith("(icona)")]
    ver(icone == ["chiudi (icona)", "X (icona)", "carrello (icona)"], "la × è il pulsante, non la pubblicità con «close» nell'indirizzo; X è X, e il carrello lo dice dove porta", [v["n"] for v in voci])
    cittadini = [v for v in voci if v["n"] == "Accedere come privato cittadino"]
    ver(len(cittadini) == 1 and cittadini[0].get("l") == "Cittadini", "una figura e sotto la sua scritta, con lo stesso indirizzo: si indica quella che si può nominare", cittadini)
    impresa = next(v for v in voci if v["n"] == "Accedere come impresa")
    ver(impresa.get("icona") and impresa.get("im"), "senza scritta e grande: è un'immagine, non un'icona", impresa)
    ver({v["n"]: v.get("sez") for v in voci if v["t"] == "link" and v.get("sez")} == {"Richiedi il servizio": "Subentro", "Vai alla pagina": "Voltura"}, "«Richiedi il servizio» sta sotto «Subentro», «Vai alla pagina» sotto «Voltura»", {v["n"]: v.get("sez") for v in voci})
    righe = [x for _n, x in guida.elenco_per_ai(guida.Vista(p), vuole="fare la voltura")]
    ver(any("Vai alla pagina (link, sotto il titolo «Voltura»" in x for x in righe), "e chi sceglie lo legge", righe)
    dentro = [x[0] for x in p["chiuse"]]
    ver("Lavoro e previdenza" in dentro and not any("Assegno" in x or "Bonus" in x for x in dentro), "le voci del menu sì; i suggerimenti di una ricerca che qui non c'è no", dentro)
    async def guarda():
        await asyncio.sleep(1.3); q = await asyncio.to_thread(pc_browser._js, m, pc_guida.chiama("posto"), 5); await u.foto("58-figura")
        ver(q and abs(q["w"] - 190) < 3 and abs(q["h"] - 150) < 3, "il riquadro sta attorno alla figura intera, non su una striscia in mezzo", q)
        await u.clicca("impresa")
    r = await passo(u, r, "Accedere come impresa", chi=guarda)
    ver(r["esito"] == "fatto" and r["pagina"]["titolo"] == "Le tue bollette", "e il clic vale", r)


async def striscia(u, apri):
    """Una striscia incollata in fondo copre il pulsante (le donazioni di python.org, 27/12/2026): si scorre, e se non si puo' scorrere si dice che cosa toglierla."""
    r = await apri("striscia.html")
    async def con_foto(): await asyncio.sleep(.8); await u.foto("55-striscia"); await u.clicca("Scarica la versione nuova")
    x = await passo(u, r, "Scarica la versione nuova", chi=con_foto)
    ver(x["esito"] == "fatto" and x["pagina"]["titolo"] == "Le tue bollette", "coperto da una striscia: la pagina scorre da sola, e un clic basta", x)
    r = await apri("striscia-tardi.html")
    async def aspetta(): await asyncio.sleep(3.2); await u.foto("56-striscia-tardi"); await u.clicca("Scarica la versione nuova")
    x = await passo(u, r, "Scarica la versione nuova", chi=aspetta)
    ver(x["esito"] == "fatto" and x["pagina"]["titolo"] == "Le tue bollette", "la striscia arriva mentre il passo aspetta: lo stesso", x)
    r = await apri("striscia-corta.html")
    x = await passo(u, r, "Scarica la versione nuova")
    segnate = [v["n"] for v in x["pagina"]["voci"].values() if v.get("d")]
    ver(x["esito"] == "coperto" and segnate == ["Nascondi per 7 giorni"] and "Dona oggi" in x["pagina"]["davanti"], "la pagina non scorre: si sa qual e' il pulsante della striscia, e non «Chiudi il menu» in cima", (x.get("esito"), segnate, x["pagina"]["davanti"]))
    ver(x["pagina"]["pc"][0] in ("windows", "mac", "linux"), "e che computer e'", x["pagina"]["pc"])
    r, visti = await apri("spot.html"), []
    async def scende():
        visti.append(await u.si_vede()); await u.js("spot(true)"); await asyncio.sleep(1.1); visti.append(await u.si_vede()); await u.foto("57-spot")
        await u.js("spot(false)"); await asyncio.sleep(1); visti.append(await u.si_vede()); await u.foto("58-spot-via"); await u.clicca("Cerca la ricetta")
    x = await passo(u, r, "Cerca la ricetta", chi=scende)
    ver(x["esito"] == "fatto" and visti == [True, False, True], "una pubblicità scende sopra il pulsante: il cerchio non le resta disegnato sopra, e torna da solo quando se ne va (giallozafferano.it)", (x.get("esito"), visti))
    r = await apri("spot.html"); x = await passo(u, r, "Cerca la ricetta", chi=lambda: u.js("spot(true)"))
    ver(x["esito"] == "coperto", "se resta li' si dice", x.get("esito"))
    t = asyncio.create_task(jackA("guida", che="passo", testo="Copre quello che ci serve", fai="guarda", avanti="Avanti", parole=PAROLE, secondi=12)); await asyncio.sleep(2)
    ferma, t0 = not t.done(), time.time(); await u.js("spot(false)"); x = await t
    ver(ferma and x["esito"] == "fatto" and time.time() - t0 < 6, f"e quando la chiude lui si va avanti da soli, senza premere «Avanti» ({time.time() - t0:.1f}s)", (ferma, x.get("esito")))


async def scarica(u, apri):
    """Un file che si scarica: nella stessa scheda, o da una scheda che si apre e che il browser chiude subito (whatsapp.com)."""
    r = await apri("scarica.html")
    due = next((v for v in r["pagina"]["voci"].values() if v["n"].startswith("Versione")), {})
    ver(due.get("n") == "Versione 3.2.8 per i nuovi e i vecchi" and not due.get("l"), "due righe dello stesso pulsante non si attaccano (gimp.org: «3.2.8for»)", due)
    await jackA("apri", url=r["pagina"]["url"].split("?")[0] + "?altra", mano=90)   # con piu' mani aperte bisogna sapere di chi e' il file
    for nome, atteso in (("Per Windows", "windows.zip"), ("Per Mac", "mac.zip"), ("Il manuale", "manuale.zip"), ("Per Windows", "windows")):
        x = await passo(u, r, nome, chi=lambda nome=nome: u.clicca(nome))
        ver(x["esito"] == "fatto" and str(x.get("scaricato") or "").startswith(atteso) and not x.get("vuoto") and x["pagina"]["titolo"] == "Scarica il programma", f"«{nome}»: si sta scaricando {atteso}, e la pagina resta questa", x)
        r = await jackA("guida", che="vedi", col_testo=True)
    x = await passo(u, r, "Arriva da solo", chi=lambda: u.clicca("Arriva da solo"), vuole_file=True)
    ver(x["esito"] == "fatto" and str(x.get("scaricato") or "").startswith("da-solo") and x["pagina"]["titolo"] == "Grazie", "«il download dovrebbe iniziare automaticamente»: lo si aspetta, e si vede (firefox.com, 27/12/2026)", x)
    r = await apri("scarica.html"); t0 = time.time()
    x = await passo(u, r, "Dice che arriva", chi=lambda: u.clicca("Dice che arriva"), vuole_file=True)
    ver(x["esito"] == "fatto" and not x.get("scaricato") and x.get("parte") is True and time.time() - t0 < 14, f"lo dice e non arriva: non si dice scaricato ({time.time() - t0:.0f}s)", x)
    r = await apri("scarica.html"); t0 = time.time()
    x = await passo(u, r, "Tutte le versioni", chi=lambda: u.clicca("Tutte le versioni"), vuole_file=True)
    ver(x["esito"] == "fatto" and not x.get("parte") and time.time() - t0 < 5.5, f"una pagina che elenca le versioni: non si aspetta niente ({time.time() - t0:.1f}s)", x)
    r = await apri("scarica.html")
    x = await passo(u, r, "Non fa niente", chi=lambda: u.clicca("Non fa niente"))
    ver(x["esito"] == "fatto" and not x.get("scaricato"), "e quelli di prima non si ridicono", x)


async def sicura(u, apri):
    """Chi prova a portare l'utente da un'altra parte: il finto «non sono un robot», i dati chiesti da un altro sito, le schede pubblicitarie."""
    r = await apri("robot-finto.html")
    ver(r["pagina"]["trappola"], "«premi Windows + R, poi Ctrl + V, poi Invio»: si riconosce", r["pagina"])
    r = await apri("robot-dopo.html")
    ver(r["pagina"]["trappola"] is False and r["pagina"]["verifica"], "un controllo che non dice ancora niente è solo un controllo", r["pagina"])
    t = asyncio.create_task(jackA("guida", che="passo", testo="Il sito controlla che tu non sia un robot", perche="Se ti chiede qualcosa fallo tu, poi andiamo avanti", fai="tu", avanti="Avanti", parole=PAROLE, secondi=12))
    await asyncio.sleep(1.2)
    await u.clicca("b")
    x = await t
    ver(x["esito"] == "fatto" and x["pagina"]["trappola"], "le istruzioni escono dopo il clic: la guida se ne accorge", (x.get("esito"), (x.get("pagina") or {}).get("trappola")))
    r = await apri("tasti.html")
    ver(r["pagina"]["trappola"] is False, "un elenco di scorciatoie da tastiera non lo è", r["pagina"])
    r = await apri("vicini.html")
    voci = {}
    for _ in range(30):   # il riquadro dell'altro sito arriva un po' dopo
        voci = {v["n"]: v for v in r["pagina"]["voci"].values()}
        if "Password della banca" in voci:
            break
        await asyncio.sleep(.2)
        r = await jackA("guida", che="vedi", col_testo=True)
    ver(voci["Vai alla banca"].get("verso") == "localhost" and "verso" not in voci["Le bollette"], "di un link si sa se porta in un altro sito", voci)
    ver(voci["Password della banca"].get("casa") == "localhost" and "casa" not in voci["La tua password"], "e di un campo, se quello che ci si scrive va a un altro sito", voci)
    ver("gia' riempito" in voci["La tua email"]["s"] and "gia' riempito" in voci["La tua password"]["s"] and "piero@" not in json.dumps(r) and "segretissima" not in json.dumps(r), "un campo già pieno si dice pieno, e non con che cosa", (voci, r["pagina"]["testo"]))
    ver("Copia (un codice lungo)" in voci and "a8f5f167" not in json.dumps(r), "un codice nel nome di un pulsante resta sul PC", list(voci))
    x = await passo(u, r, "Copia (un codice lungo)", chi=lambda: u.clicca("k"))
    ver(x["esito"] == "fatto", "e quel pulsante si ritrova lo stesso", x)
    r = await apri("vicini.html")
    x = await passo(u, r, "Avanti", chi=lambda: u.clicca("Avanti"))
    ver(x["esito"] == "fatto" and not x["scheda"] and x["pagina"]["titolo"] == "Grazie", "la pagina va avanti e si apre anche una pubblicità: si resta sulla pagina", (x.get("scheda"), x["pagina"]["titolo"], x["pagina"]["url"]))
    r = await apri("vicini.html")
    x = await passo(u, r, "Apri il documento", chi=lambda: u.clicca("Apri il documento"))
    ver(x["esito"] == "fatto" and x["scheda"] and x["pagina"]["titolo"] == "Le tue bollette", "la scheda nuova è quella giusta, e la pubblicità ha preso il posto di prima: si va nella scheda nuova", (x.get("scheda"), x["pagina"]["titolo"], x["pagina"]["url"]))
    r = await apri("vicini.html")   # chiudere un conto, pagare: quel passo non ha «Fallo tu», e scriverlo in chat non lo aggiunge
    t = asyncio.create_task(passo(u, r, "Le bollette"))
    await asyncio.sleep(1.5)
    no = await jackA("guida", che="detto", parola="fallo")
    await asyncio.sleep(.3)
    ferma, si = t.done(), await jackA("guida", che="detto", parola="chiudi")
    x = await t
    ver(no["esito"] == "niente" and not ferma and si["esito"] == "detto" and x["esito"] == "chiudi", "un passo senza «Fallo tu» non lo fa Jack nemmeno se glielo dicono", (no, ferma, si, x))


async def file(u, apri):
    """Il clic apre la finestra del computer per scegliere un file (qui la prende al volo la prova): il passo aspetta che sia scelto, e non dice che non e' cambiato niente."""
    r = await apri("file.html")
    await u.manda("Page.setInterceptFileChooserDialog", {"enabled": True})
    scelto = pathlib.Path(tempfile.mkdtemp(prefix="jack-guida-")) / "tesi.docx"
    scelto.write_text("prova", encoding="utf-8")

    async def lo_sceglie():
        o = await u.manda("Runtime.evaluate", {"expression": "ultimo"})
        await u.manda("DOM.setFileInputFiles", {"files": [str(scelto)], "objectId": o["result"]["objectId"]})

    async def aspetta_e(nome, che):
        """La seconda richiesta, come la fa il server: lo stesso passo, «ancora»."""
        t = asyncio.create_task(jackA("guida", che="passo", numero=numero(r, nome), nome=nome, fai="clicca", testo=f"Clicca «{nome}»", parole={**PAROLE, "file": "Scegli il file, poi premi «Apri»"}, secondi=9, ancora=True))
        await asyncio.sleep(1)
        await che()
        return await t

    parole = {**PAROLE, "file": "Scegli il file, poi premi «Apri»"}
    x = await passo(u, r, "Seleziona dal dispositivo", chi=lambda: u.clicca("Seleziona dal dispositivo"), parole=parole)
    ver(x["esito"] == "aspetto" and x.get("file") and not x.get("vuoto"), "la finestra dei file si e' aperta: si aspetta", x)
    await u.foto("50-file")
    x = await aspetta_e("Seleziona dal dispositivo", lambda: u.js("ultimo.dispatchEvent(new Event('cancel', { bubbles: true })) && 1"))
    ver(x["esito"] == "fatto" and x.get("file") is False and not x.get("vuoto"), "chiusa senza scegliere: lo si sa", x)
    r = await jackA("guida", che="vedi", col_testo=True)
    x = await passo(u, r, "Seleziona dal dispositivo", chi=lambda: u.clicca("Seleziona dal dispositivo"), parole=parole)
    x = await aspetta_e("Seleziona dal dispositivo", lo_sceglie)
    ver(x["esito"] == "fatto" and x.get("file") is True and "Avvia" in x["pagina"]["elenco"], "scelto il file: si va avanti con la pagina nuova", x)
    # il campo non sta nella pagina: si vede solo che la pagina ha perso il fuoco, e poi l'ha ripreso
    r = await apri("file.html")
    await u.manda("Page.setInterceptFileChooserDialog", {"enabled": True})
    m = pc_browser._MANI[f"m{MIA.get()}"]

    async def fuoco(c_e):
        """Senza finestra il fuoco non si perde mai: si finge nel mondo a parte dove sta la guida."""
        await asyncio.to_thread(pc_browser._js, m, f"document.hasFocus = () => {c_e}", 6)

    async def clicca_e_si_apre():
        await u.clicca("Carica una foto"); await asyncio.sleep(.3); await fuoco("false")

    async def lo_sceglie_e_si_chiude():
        await lo_sceglie(); await si_chiude()
    x = await passo(u, r, "Carica una foto", chi=clicca_e_si_apre, parole=parole)
    ver(x["esito"] == "aspetto" and x.get("file") and not x.get("vuoto"), "il campo non sta nella pagina: la finestra si vede da come la pagina perde il fuoco", x)

    async def si_chiude():
        await fuoco("true"); await u.js("window.dispatchEvent(new Event('focus')) && 1")
    x = await aspetta_e("Carica una foto", si_chiude)
    ver(x["esito"] == "fatto" and x.get("file") is False and not x.get("vuoto"), "torna e non e' cambiato niente: non l'ha scelto", x)
    r = await jackA("guida", che="vedi", col_testo=True)
    x = await passo(u, r, "Carica una foto", chi=clicca_e_si_apre, parole=parole)
    x = await aspetta_e("Carica una foto", lo_sceglie_e_si_chiude)
    ver(x["esito"] == "fatto" and x.get("file") is True and "Avvia" in x["pagina"]["elenco"], "e quando torna si va avanti", x)


async def misure(u, apri):
    """Pagine fuori misura: millesettecento link, un foglio lungo cento schermi, piu' larghe della finestra nei due versi."""
    r = await apri("tante.html"); nomi = [v["n"] for v in r["pagina"]["voci"].values()]
    ver(nomi[:2] == ["Accetto", "Non adesso"] and len(nomi) > 40, "millesettecento link e una finestrella in fondo alla pagina: i suoi pulsanti ci sono, e per primi", nomi[:4])
    r = await apri("velo.html"); entra = next(v for v in r["pagina"]["voci"].values() if v["n"] == "Entra")
    ver(not entra.get("sotto") and await u.js("!document.getElementById('v')"), "un velo che copre tutto e non dice niente: il sito sta ancora caricando, e si aspetta che se ne vada (gruppohera.it)", entra)
    r = await apri("velo-fermo.html"); t0 = time.time(); r = await jackA("guida", che="vedi"); entra = next(v for v in r["pagina"]["voci"].values() if v["n"] == "Entra")
    ver(not entra.get("sotto") and time.time() - t0 < 4, f"se resta li' si guarda sotto, senza aspettare a ogni occhiata ({time.time() - t0:.1f}s)", entra)
    r = await apri("relazione.html")
    t = asyncio.create_task(passo(u, r, "Testo della relazione", fai="scrivi", testo="Scrivi qui", avanti="Avanti", secondi=4)); await asyncio.sleep(2.6); s = await u.segno(); await u.foto("40-foglio")
    ver(s and s[2] > 400 and (await t)["esito"] == "aspetto", "un foglio da scrivere lungo cento schermi: si indica", s)
    r = await apri("corta.html"); await u.js("scrollTo(0, 9000)"); await asyncio.sleep(.3); giu = await u.js("scrollY"); r = await jackA("guida", che="vedi"); r = await passo(u, r, "Avanti", chi=lambda: u.clicca("Avanti"))
    alte, W = await u.js("alte"), await u.js("innerHeight")
    ver(giu > 3000 and r["esito"] == "fatto" and sum(x > W for x in alte) <= 2 and await u.js("scrollY") == 0, "una pagina lunga che dopo il clic diventa corta, senza ricaricare: il segno rimasto in fondo non la tiene lunga e bianca", [alte[:12], W])
    r = await apri("bordo.html"); r = await passo(u, r, "Vai", chi=lambda: u.clicca("Vai")); r = await jackA("guida", che="vedi")
    await passo(u, r, "Salva", perche="Così quello che hai scritto resta anche dopo, e lo ritrovi domani", secondi=2); larghe = await u.js("[...larghe]")
    ver(max(larghe) <= 0, "da una scritta corta a una lunga, vicino al bordo: la pagina non si allarga nemmeno per un attimo", larghe)
    for pagina, nome in (("angolo.html", "Aggiungi"), ("angolo-ar.html", "إضافة")):
        await passo(u, await apri(pagina), nome, secondi=3); misure = await u.js("[...misure]")
        ver(misure == ["0x0"], f"{pagina}: il cerchio che si allarga non fa comparire le barre di scorrimento", misure)
    r = await apri("larga.html"); tutti = str(r["pagina"]["voci"]) + str(r["pagina"].get("lontane"))
    ver("Ultimo" in tutti and "Foto lontana" not in tutti and "Dentro il cassetto" not in tutti, "una pagina piu' larga della finestra: c'e' quello che si raggiunge scorrendo di lato, non le foto tagliate ne' un cassetto messo di fianco", tutti)
    async def preme(nome): await asyncio.sleep(1); s = await u.segno(); W = await u.js("innerWidth"); await u.foto("41-larga"); ver(s and s[0] > 0 and s[0] + s[2] < W + 4, f"«{nome}»: ci si arriva scorrendo di lato, e si vede", [s, W]); await u.clicca(nome)
    r = await passo(u, r, "Ultimo", chi=lambda: preme("Ultimo"))
    ver(r["esito"] == "fatto" and any("Trovato" in c for c in r["cambi"]), "e il clic e' quello giusto", r)
    r = await apri("contrario.html"); r = await passo(u, r, "أقصى اليسار", chi=lambda: preme("أقصى اليسار"))
    ver(r["esito"] == "fatto" and any("تم" in c for c in r["cambi"]), "lo stesso in una pagina scritta da destra a sinistra", r)


async def muove(u, apri):
    """Pagine che cambiano da sole mentre il passo aspetta, e la guida che finisce mentre un passo aspetta."""
    r = await apri("aste.html"); k = next(n for n, v in r["pagina"]["voci"].items() if v["n"] == "Rilancia" and "verde" in v.get("g", ""))
    t = asyncio.create_task(jackA("guida", che="passo", numero=int(k), nome="Rilancia", fai="clicca", testo="Clicca «Rilancia»", parole=PAROLE, secondi=9)); await asyncio.sleep(3.2)
    s = await u.segno(); x, y = await u.js("(()=>{const r=document.querySelectorAll('button')[1].getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
    ver(s and s[1] < y < s[1] + s[3], "una riga col conto alla rovescia: la guida resta su quella", [s, y]); await u.clic(x, y); r = await t
    ver(r["esito"] == "fatto" and any("verde" in c for c in r["cambi"]), "e il clic vale", r)
    r = await apri("ordini.html"); k = next(n for n, v in r["pagina"]["voci"].items() if v["n"] == "Annulla" and "4037" in v.get("g", ""))
    r = await jackA("guida", che="passo", numero=int(k), nome="Annulla", fai="clicca", testo="Clicca «Annulla»", parole=PAROLE, secondi=6)
    ver(r["esito"] == "sparito", "«Ordine 4037» non c'e' piu': non si passa al 4038, che cambia solo nel numero", r)
    r = await apri("capitoli.html")
    async def scorre():
        for _ in range(5): await u.manda("Input.dispatchMouseEvent", {"type": "mouseWheel", "x": 300, "y": 300, "deltaX": 0, "deltaY": -700}); await asyncio.sleep(.25)
    r = await passo(u, r, "Scarica tutto", chi=scorre, secondi=6)
    ver(r["esito"] == "aspetto", "scorrendo cambia solo la parte dopo «#»: non e' un'altra pagina", r)
    r = await apri("altre-schede.html"); t = asyncio.create_task(passo(u, r, "Aggiorna", secondi=20)); await asyncio.sleep(2); c_era = await u.segno()
    await jackA("guida", che="fine"); await asyncio.sleep(3); s = await u.segno(); r = await asyncio.wait_for(t, 6)
    ver(c_era and not s and r["esito"] == "aspetto", "«basta» mentre un passo aspetta: il riquadro se ne va, e non torna", [c_era, s, r])


async def aparte(u, apri):
    """Il link giusto, aperto in un'altra scheda: la guida va avanti li'. E la finestra per stampare."""
    for come in ("ctrl", "rotella", "menu"):
        r = await apri(f"altre-schede-{come}.html"); r = await passo(u, r, "Apri la pratica", chi=lambda: u.clic_a_parte("Apri la pratica", come), secondi=8)
        m = pc_browser._MANI[f"m{MIA.get()}"]; await asyncio.to_thread(pc_browser._fuoco, m, False); si_vede = await asyncio.to_thread(pc_browser._js, m, "document.visibilityState", 5)   # col fuoco finto ogni scheda dice di essere davanti
        ver(r["esito"] == "fatto" and r.get("scheda") and r["pagina"]["titolo"] == "Le tue bollette" and si_vede == "visible", f"il link aperto con «{come}»: si va avanti nella scheda nuova, che passa davanti", [si_vede, {k: v for k, v in r.items() if k != "pagina"}])
    r = await apri("stampa.html"); a = await passo(u, r, "Stampa la ricevuta", chi=lambda: u.clicca("Stampa la ricevuta"))
    r = await apri("stampa.html"); b = await passo(u, r, "Scarica il PDF", chi=lambda: u.clicca("Scarica il PDF"))
    ver(a.get("stampa") and b.get("stampa"), "si e' aperta la finestra per stampare: lo dice, invece di «non e' cambiato niente»", [a, b])
    r = await jackA("guida", che="vedi"); r = await passo(u, r, "Stampa il modulo", chi=lambda: u.clicca("Stampa il modulo"))
    ver(r["esito"] == "fatto" and not r.get("stampa") and "formato del modulo" in str(r["cambi"]), "«Stampa» che chiede prima il formato: non e' ancora la finestra per stampare", r)


async def carta(u, apri):
    """La finestra per stampare vera ferma la pagina prima che possa dire del clic (nel motore di Chrome senza finestra non si apre): il browser la racconta come una pagina sua, edge://print (27/12/2026)."""
    r = await apri("stampa.html"); t = asyncio.create_task(passo(u, r, "Stampa la ricevuta", secondi=12)); await asyncio.sleep(1.5)
    cdp, t0 = pc_browser._STATO["cdp"], time.time(); cdp._racconta("Target.targetCreated", {"targetInfo": {"type": "page", "targetId": "stampa-1", "url": "edge://print/"}}, "")
    r = await asyncio.wait_for(t, 6); ver(r.get("stampa") and r["esito"] == "fatto" and r["pagina"] is None and time.time() - t0 < 2, "la finestra per stampare vera: si sa subito, anche se la pagina e' ferma", r)
    cdp._racconta("Target.targetDestroyed", {"targetId": "stampa-1"}, "")
    r = await apri("stampa.html"); t = asyncio.create_task(passo(u, r, "Stampa la ricevuta", secondi=3)); r = await t
    ver(r["esito"] == "aspetto" and not r.get("stampa"), "quella di prima, chiusa, non conta", r)


async def sicuro(u, apri):
    """«Sei sicuro?» letto con calma, e un pagamento che si fa aspettare."""
    async def chiesto(nome, risposta, attesa):
        r = await apri("sicuro.html"); o = dict(che="passo", numero=numero(r, nome), nome=nome, fai="clicca", testo=f"Clicca «{nome}»", parole=PAROLE, secondi=20)
        t = asyncio.create_task(jackA("guida", **o)); await asyncio.sleep(1.3); asyncio.create_task(u.clicca(nome)); uno, t0 = await t, time.time()
        t = asyncio.create_task(jackA("guida", **o, ancora=True)); await asyncio.sleep(attesa); aspetta = not t.done()
        await u.manda("Page.handleJavaScriptDialog", {"accept": risposta}); return uno, aspetta, await t
    uno, aspetta, due = await chiesto("Elimina la foto", True, 4)
    ver(uno["esito"] == "aspetto" and "davvero eliminare" in uno.get("domanda", {}).get("testo", ""), "il sito chiede «Sei sicuro?»: si sa subito, e si dice in chat", uno)
    ver(aspetta and due["esito"] == "fatto" and "Foto eliminata" in str(due["cambi"]), "e se ci pensa quattro secondi, il risultato e' quello di dopo la risposta", due)
    uno, aspetta, due = await chiesto("Svuota il cestino", False, 1.5)
    ver(uno.get("domanda") and due.get("annullato") == "Svuotare il cestino?", "la finestrella arriva un attimo dopo il clic, e lui dice «Annulla»: si sa", [uno, due])
    r = await apri("sicuro.html"); r = await passo(u, r, "Paga 12,50 €", chi=lambda: u.clicca("Paga 12,50 €"))
    ver(r["esito"] == "fatto" and not r.get("vuoto") and "Pagamento riuscito" in str(r["cambi"]), "il pagamento risponde dopo quattro secondi: non si dice mai «non e' cambiato niente»", r)


PARTI = {"misure": misure, "muove": muove, "aparte": aparte, "carta": carta, "sicuro": sicuro, "clic": clic, "altrove": altrove, "campi": campi, "chiave": chiave, "due_siti": due_siti, "riquadro": riquadro, "fila": fila, "righe": righe, "chat": chat, "elenchi": elenchi, "lunga": lunga, "file": file, "scarica": scarica, "striscia": striscia, "pezzi": pezzi, "nomi": nomi, "sicura": sicura, "avvisi": avvisi, "stop": stop}
INSIEME = (("misure", "muove"), ("aparte", "sicuro"), ("clic", "altrove"), ("campi", "riquadro"), ("fila", "righe"), ("chat", "elenchi"), ("file", "lunga"), ("scarica", "nomi"), ("striscia", "pezzi"), ("sicura", "carta"), ("avvisi", "chiave"), ("due_siti",), ("stop",))   # due alla volta; lo Stop ferma tutte le mani, e sta da solo


async def prove(quali: list[str]):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Sito)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with pilota.Browser("--window-size=900,760") as b:
        filo = await Filo().apri(b.porta)
        os.environ["JACK_BROWSER_WS"] = filo.dove

        async def una(mano, nome):
            MIA.set(mano)
            u, t = Utente(filo, mano), time.time()

            async def apri(pagina):
                r = await jackA("apri", url=f"http://127.0.0.1:{srv.server_address[1]}/{pagina}?m{mano}")
                assert r["ok"], r
                await u.segui()
                r = await jackA("guida", che="vedi", col_testo=True)
                assert r.get("ok"), r
                return r
            try:
                await PARTI[nome](u, apri)
            except BaseException as e:  # noqa: BLE001 (una parte che cade non ferma le altre)
                ver(False, nome, "".join(traceback.format_exception(e))[-1100:])
            print(f"   {nome}: {time.time() - t:.0f}s", flush=True)
        for gruppo in INSIEME:
            if fanno := [x for x in gruppo if x in quali]:
                await asyncio.gather(*(asyncio.create_task(una(i, x)) for i, x in enumerate(fanno, 1)))
                fatte = {t for m in pc_browser._MANI.values() for t in (m["target"], *(x[0] for x in m["dietro"]))}   # le schede di chi ha finito: le mani di Jack sono venti, le parti di piu'
                for t in fatte:
                    with contextlib.suppress(Exception):
                        await filo.manda("Target.closeTarget", {"targetId": t})
                fine = time.time() + 5
                while time.time() < fine and not fatte <= pc_browser._STATO["cdp"].chiuse:
                    await asyncio.sleep(.02)
    srv.shutdown()


altrui = sorted(set(re.findall(r"(?<![\w-])--(?!jack-)[a-zA-Z][\w-]*", pc_guida._GUIDA_JS)))
ver(not altrui, "le variabili di colore hanno un nome solo di Jack: un sito che ha registrato «--b» faceva la nuvoletta trasparente (fascicolosanitario.gov.it, 27/12/2026)", altrui)
asyncio.run(prove(sys.argv[1:] or list(PARTI)))
print(f"\n{sum(esiti)} su {len(esiti)}")
sys.exit(0 if all(esiti) else 1)
