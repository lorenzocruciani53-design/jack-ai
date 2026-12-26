"""Piu' chat aperte insieme sul computer, una accanto all'altra (static/finestre.js, rifatto il 22/12/2026): nella chat, in
Jack Code e nel Team. La pagina che sta dentro un riquadro ha la chat vera ma non gli script che riguardano tutta l'app,
quella normale resta com'e', e le due parti si capiscono. Niente AI: si aprono le pagine dal server di prova e si leggono i file."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="", PIANI_ASSEGNATI="",
                             SECRET_KEY="k", OPENROUTER_API_KEY="", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="", JACK_PERSONALE="")
import pathlib, re, sys, warnings
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from app import main

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

leggi = lambda p: (RADICE / p).read_text(encoding="utf-8")
script = lambda h: set(re.findall(r'<script src="/static/([\w-]+)\.js', h))

# ---------------------------------------------------------------- le pagine
c = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
chk("senza accesso il riquadro non si apre", c.get("/chat?finestra=1").status_code in (302, 303, 307))
c.post("/registrati", data={"accetto": "1", "email": "finestre@prova.it", "password": "segreta123"})
from app import piani
ammette, piani.ammette = piani.ammette, lambda utente, cosa: cosa != "jack_code" and ammette(utente, cosa)
r = c.get("/code?finestra=1")
piani.ammette = ammette
chk("senza Jack Code nel piano: al suo posto una chat, sempre nel riquadro", r.is_redirect and r.headers["location"] == "/chat?finestra=1", r.headers)
os.environ["PIANI_ASSEGNATI"] = "finestre:max,finestre@prova.it:max"
chat, code = c.get("/chat"), c.get("/code")
chat_r, code_r = c.get("/chat?finestra=1&c=abc"), c.get("/code?finestra=1")
chk("le quattro pagine si aprono", [p.status_code for p in (chat, code, chat_r, code_r)] == [200] * 4)
# Chi esce da un'altra scheda mentre la pagina si apre: la sessione c'e' al primo sguardo e un attimo dopo no.
from app import rotte_accesso
prima, rotte_accesso._require_user = rotte_accesso._require_user, lambda richiesta: "finestre"
uscito = TestClient(main.app, follow_redirects=False, base_url="https://testserver", raise_server_exceptions=False)
chk("uscito mentre la pagina si apre: nessun errore del server, e nessun accesso regalato",
    [(r.status_code, "set-cookie" in r.headers) for r in (uscito.get("/chat"), uscito.get("/chat?finestra=1"))] == [(200, False)] * 2)
rotte_accesso._require_user = prima
# Un promemoria, una chiamata o una novita' non devono comparire una volta per ogni riquadro aperto.
SOLO_PAGINA = {"apertura", "app-nuova", "configurazione", "impostazioni", "uso", "puntini-voce", "voce", "quotidiano", "riassunto", "fianco", "schermo", "novita", "lavori"}
s_chat, s_code, s_chat_r, s_code_r = map(script, (chat.text, code.text, chat_r.text, code_r.text))
chk("la pagina normale ha tutto", SOLO_PAGINA | {"editor", "code", "jackcode", "finestre"} <= s_chat and s_chat == s_code, SOLO_PAGINA - s_chat)
chk("nel riquadro di una chat solo la chat", s_chat - s_chat_r == SOLO_PAGINA | {"editor", "code"}, (s_chat - s_chat_r) ^ SOLO_PAGINA)
chk("...e chi chiede «Consenti?» prima di mandare un messaggio", "jackcode" in s_chat_r)
chk("nel riquadro di una sessione anche l'editor", s_code - s_code_r == SOLO_PAGINA, (s_code - s_code_r) ^ SOLO_PAGINA)
chk("c'e' la chat vera", {"chat-base", "chat-messaggi", "chat-invio", "chat-avvio", "diretta", "interattivi", "finestre"} <= s_chat_r & s_code_r)
chk("il riquadro si riconosce, la pagina normale resta com'era", all('<html class="finestra rq"' in p.text for p in (chat_r, code_r))
    and not any('class="finestra' in p.text for p in (chat, code)))
chk("Code nel riquadro e' Code", '<body class="app-code">' in code_r.text and '<body class="app-code">' not in chat_r.text)
for nome, p in (("chat", chat_r), ("Code", code_r)):
    chk(f"si puo' mostrare dentro la nostra pagina, e solo li' ({nome})", p.headers.get("X-Frame-Options") == "SAMEORIGIN"
        and "frame-ancestors 'self'" in p.headers.get("Content-Security-Policy", ""))
chk("un link seguito dentro un riquadro non ci mette la pagina intera", 'class="finestra rq"' in c.get("/chat?c=abc", headers={"Sec-Fetch-Dest": "iframe"}).text)
chk("nessun riquadro nella cache del browser", all(p.headers.get("Cache-Control") == "no-cache" for p in (chat_r, code_r)))
squadra = c.get("/team").text
chk("anche il Team puo' avere le chat accanto", "finestre" in script(squadra) and "/static/finestre.css" in squadra
    and squadra.index("/static/team-resoconto.js") < squadra.index("/static/finestre.js"))

# ---------------------------------------------------------------- le due parti si capiscono
fin = leggi("static/finestre.js")
tutti = {p.name: p.read_text(encoding="utf-8") for p in (RADICE / "static").glob("*.js")}
offre = fin[fin.index("window.JackFinestre = {"):fin.index("const prese = new Map()")]
sa = lambda nome: re.search(rf"^\s{{6}}{nome}\s*(?::|\(|,)", offre, re.M)
chiesti = set(re.findall(r"\b(?:madre|M)\.(\w+)\(", fin)) | {n for t in tutti.values() for n in re.findall(r"(?:JackFinestre|riquadri\(\))\??\.(\w+)", t)}
chk("quello che i riquadri e gli altri file chiedono c'e'", len(chiesti) > 15 and all(map(sa, chiesti)), {n for n in chiesti if not sa(n)})
chk("e quello che c'e' lo usa qualcuno", all(n in chiesti or re.search(rf"\b{n}\b", fin.replace(offre, "")) for n in re.findall(r"^ {6}(\w+)\s*(?::|\(|,)", offre, re.M)))
chk("parte per ultimo: prima di aprire i riquadri di ieri tutto il file c'e'", re.search(
    r'if \(radice\.classList\.contains\("finestra"\)\) dentro\(\);\s+else if \(radice\.classList\.contains\("computer"\)\) fuori\(\);\s+\}\)\(\);\s*$', fin))
testa = leggi("static/chat.html")
chk("i riquadri ci sono gia' quando la chat si apre", testa.index("/static/finestre.js") < testa.index("/static/chat-avvio.js"))

# «La multi scheda si apre solo sul PC» (22/12/2026): su telefoni e tablet niente pulsante, voce di menu o linguette.
menu, messaggi, avvio = (leggi(f"static/chat-{n}.js") for n in ("menu", "messaggi", "avvio"))
chk("solo sul computer", fin.count("fuori()") == 2 and fin.index("function fuori()") < fin.index("window.JackFinestre = {")
    and not any("JackFinestre = " in t for n, t in tutti.items() if n != "finestre.js"))
chk("la voce di menu e il Ctrl+clic ci sono solo se ci sono i riquadri", "if (window.JackFinestre && !conv.protetta && !conv.locked" in menu
    and "(e.ctrlKey || e.metaKey) && window.JackFinestre && !c.nascosta && !c.protetta" in menu)
chk("le chat col PIN restano nell'area protetta", "c.locked || c.protetta || c.nascosta" in fin and "stato.privata) { madre.chiudi(window, true)" in fin)

# Quello che riguarda tutta l'app lo fa la pagina principale, una volta sola.
chk("i promemoria li mostra solo la pagina principale", re.search(
    r'async function controllaPromemoria\(\) \{\s+if \(document\.documentElement\.classList\.contains\("finestra"\)\) return;', avvio))
chk("un riquadro non chiude l'area protetta della pagina", 'if (!RIQUADRO) fetch("/api/pin/blocca"' in messaggi)
chk("un riquadro vuoto non lascia chat vuote nell'elenco", "const senzaCrearla = RIQUADRO &&" in messaggi)
chk("«Ehi Jack» ascolta solo nella pagina principale", '!document.documentElement.classList.contains("finestra") && localStorage.getItem(CH_CHIAMA)' in leggi("static/voce.js"))
chk("un Jack nuovo non ricarica la pagina mentre si scrive in un riquadro", "window.JackFinestre?.liberi() === false" in leggi("static/app-nuova.js"))
# Finito il limite, accanto uso.js non c'e': senza la scheda il messaggio tornerebbe nella casella senza dire perche' (23/12/2026).
limite, uso = leggi("static/limite.js"), leggi("static/uso.js")
chk("finito il limite, la scheda c'e' anche nel riquadro accanto", {"limite", "sistema"} <= s_chat_r & s_code_r and "fermo && window.JackUso" not in limite
    and re.search(r'classList\.contains\("finestra"\)\) addEventListener\("jack-account", \(e\) => aggiorna\(', limite))
chk("...e i conti nuovi li passa la pagina principale", "window.JackFinestre?.limite(d.crediti, d.piano)" in uso and ".JackLimite?.aggiorna(crediti, piano)" in offre)
chk("una connessione sola per tutti", "madre.figli.add(io)" in leggi("static/diretta.js"))
chk("una pagina lasciata non tiene occupata la connessione", 'addEventListener("pagehide", chiudi)' in leggi("static/diretta.js"))
chk("ricaricando, la pagina riapre la chat che aveva e non la piu' recente", "if (tornando && !s.id) return;" in fin
    and "tornando = !TEAM && !!qui.id;" in fin and fin.count("Object.assign(qui, statoOra())") == 0)
chk("un riquadro che non arriva lo dice, invece di restare in attesa", all(x in leggi("static/finestre.js") for x in ("p.pazienza = setTimeout(", "nonArriva(p); }, 12000)")))
fianco, css_fianco = leggi("static/fianco.js"), leggi("static/fianco.css")
chk("avanti e indietro fra le stesse chat: propone di affiancarle, solo sul computer", "window.JackFianco?.passata(convId)" in messaggi
    and "if (!window.JackFinestre) return null;" in fianco and "window.JackFinestre.accanto(c)" in fianco)
chk("...mai con le chat col PIN, mai coi riquadri gia' aperti, e dopo tre no non insiste", all(x in fianco for x in ("!c.nascosta && !c.protetta && !c.locked", "JackFinestre.aperti()) return", "(r.no || 0) >= 3")))
chk("...i titoli delle chat sono testo, e chi non vuole movimento non ne vede", "innerHTML" not in fianco and "prefers-reduced-motion" in css_fianco)
ripete = {n for n in s_chat_r | s_code_r if "setInterval(" in tutti.get(n + ".js", "")}
SA_DI_ESSERCI = {"ascolto", "attese", "chat-avvio", "chat-invio", "chat-messaggi", "diretta", "fotocamera", "jackcode", "moto", "opera", "pannello-browser", "temporanee", "vista", "voce"}
chk("uno script nuovo che lavora da solo non gira in ogni riquadro (se no va in _RE_SOLO_PAGINA, o qui se serve anche li')",
    ripete <= SA_DI_ESSERCI, ripete - SA_DI_ESSERCI)

sw = leggi("static/sw.js")
chk("un indirizzo per chat non riempie la cache del dispositivo", '!url.searchParams.has("finestra") && req.destination !== "iframe"' in sw)
chk("una notifica apre la pagina di Jack, non un riquadro", sw.count("clients.matchAll(") == 1 and 'c.frameType !== "nested"' in sw)
chk("la novita' indica un pulsante che c'e'", re.search(r'id: "chat-accanto-ovunque", dove: "#btn-accanto"', leggi("static/novita.js")) and 'b.id = "btn-accanto"' in fin)
chk("in Jack Code quel pulsante non c'e'", 'conTasti = APP !== "code"' in fin and "const b = conTasti && tasto(" in fin and "else if (conTasti)" in fin)

print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
