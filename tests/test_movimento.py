"""Il movimento dell'interfaccia (22/12/2026): invio, pensiero, scrittura, cambio chat, passaggio Chat <-> Code.
Qui si controlla quello che si legge dai file e dal server: gli script nell'ordine giusto (il primo disegno della pagina
aspetta solo quello che serve), quanto ha ragionato Jack salvato col messaggio, la pagina di la' tenuta pronta, e le regole
che facevano scattare la chat e non devono tornare. Quello che succede a schermo e' provato sulla pagina vera, in
tests/test_fix_chat_pagina_vera.py («movimento»). Nessuna AI."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="",
                             SECRET_KEY="k", OPENROUTER_API_KEY="", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="", JACK_PERSONALE="")
import pathlib, re, sys, time, warnings
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from app import main, rotte_chat
import in_prova; in_prova.account_registrati()  # chi si registra qui ha ancora la prova di Plus in corso  # noqa: E402,E702

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

leggi = lambda p: (RADICE / p).read_text(encoding="utf-8")

# --- L'ordine degli script: prima quello che serve per vedere la chat, poi il resto -------------------------------------
c = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
c.post("/registrati", data={"accetto": "1", "email": "movimento@prova.it", "password": "segreta123"})
chat, code = c.get("/chat").text, c.get("/code").text
def ordine(pagina):
    """Gli script prima e dopo il punto in cui la pagina si disegna (#prima-vista)."""
    prima, _, dopo = pagina.partition('<i id="prima-vista"')
    nomi = lambda x: re.findall(r'<script src="/static/([\w-]+)\.js[^"]*"([^>]*)></script>', x)
    return [n for n, _ in nomi(prima)], nomi(dopo)
prima, dopo = ordine(chat)
serve = ["chat-base", "moto", "chat-menu", "chat-messaggi", "chat-invio", "passaggio", "chat-avvio", "diretta"]
chk("chat: i file della chat in ordine, prima del primo disegno", [n for n in prima if n in serve] == serve, prima)
chk("chat: tutto il resto dopo, senza fermare la pagina", {"impostazioni", "voce", "novita", "jackcode"} <= {n for n, _ in dopo} and all("defer" in a for _, a in dopo), dopo)
prima_c, dopo_c = ordine(code)
chk("Code: la sua schermata e' pronta al primo disegno", prima_c[-4:] == ["editor", "code", "pannello-browser", "jackcode"] and [n for n in prima_c if n in serve] == serve, prima_c)
chk("Code: nessuno script perso o doppio", sorted(prima_c + [n for n, _ in dopo_c]) == sorted(prima + [n for n, _ in dopo]))
chk("Code: quelli spostati non aspettano la fine della pagina", not re.search(r'jackcode\.js[^"]*" defer', code))
chk("lo stile del movimento viene dopo quello della chat", chat.index("stile-chat.css") < chat.index("moto.css"))

# --- Quanto ha ragionato Jack ----------------------------------------------------------------------------------------------
t = time.perf_counter()
conto = rotte_chat._conto_ragionamento({"arrivo": t, "prima_parola": t + 7.24, "passi_visti": [("Penso a come procedere…", t + 0.3), ("Cerco sul web…", t + 1.5), ("Rileggo…", t + 6)]})
chk("i passaggi, il tempo di ognuno e quello di tutto", conto == {"passi": ["Penso a come procedere…", "Cerco sul web…", "Rileggo…"], "tempi": [1.2, 4.5, 1.2], "pensato": 7.2}, conto)
chk("senza passaggi non si salva niente", rotte_chat._conto_ragionamento({"arrivo": t}) == {} and rotte_chat._conto_ragionamento({}, ["Cerco…"]) == {"passi": ["Cerco…"]})
fermata = rotte_chat._conto_ragionamento({"arrivo": t - 3, "passi_visti": [("Penso…", t - 2)]})
chk("fermata prima di scrivere: il tempo arriva fino a li'", 2.5 < fermata["pensato"] < 6 and len(fermata["tempi"]) == 1, fermata)

# --- La pagina di la' gia' pronta (sw.js) ------------------------------------------------------------------------------------
sw, passaggio = leggi("static/sw.js"), leggi("static/passaggio.js")
for tipo in ("prepara", "usa", "dimentica"):
    chk(f"«{tipo}»: la pagina lo chiede e sw.js lo sa fare", f'"{tipo}"' in sw and f'tipo: "{tipo}"' in passaggio + leggi("static/pulizia.js"))
chk("la copia pronta vale solo per il passaggio, una volta e per poco", "Date.now() < daUsare.finoA" in sw and "daUsare = null" in sw and "cache.delete(PRONTA + pagina)" in sw)
chk("aprendo o ricaricando Jack resta sempre prima la rete", "pronta ? giaPronta(req, url.pathname) : primaLaRete(req)" in sw)
chk("uscendo dall'account spariscono nome, foto e pagine pronte (test_pulizia_dispositivo.py)", "window.pulisciDispositivo?.();" in leggi("static/chat-messaggi.js")
    and not any(k in leggi("static/pulizia.js") for k in ("jack-saluto", "jack-foto", "jack-facciata-code")) and '"dimentica"' in leggi("static/pulizia.js"))

# --- Quello che faceva scattare la chat ---------------------------------------------------------------------------------------
stili = {f: re.sub(r"/\*.*?\*/", "", leggi(f"static/{f}"), flags=re.S) for f in ("stile-chat.css", "moto.css", "stile-piani-code.css")}
colpevoli = [r.strip()[:90] for css in stili.values() for r in re.findall(r"[^{}]*:has\([^{}]*\{", css) if re.search(r"#messaggi|\.riga|barra-inferiore|input-messaggio|\.msg", r)]
chk("nessun :has() sui messaggi o sulla casella: ogni lettera e ogni invio ricalcolavano tutta la chat", not colpevoli, colpevoli)

# --- Quello che non si vede non gira: a menu chiuso la cometa teneva il telefono al lavoro 60 volte al secondo (24/12/2026) -----------------
da_soli = [f"{f.name}: {t[m.start() - 60:m.end()]!r}" for f in (RADICE / "static").glob("*.js") if "iterations" in (t := f.read_text(encoding="utf-8"))
           for m in re.finditer(r"iterations:\s*Infinity", t) if "giraSeSiVede(" not in t[max(0, m.start() - 600):m.start()]]
chk("ogni animazione senza fine del codice passa da giraSeSiVede", not da_soli, da_soli)
moto, segni = leggi("static/moto.js"), re.sub(r"/\*.*?\*/", "", leggi("static/stato-chat.css"), flags=re.S)
chk("che la ferma quando non si vede, o non e' piu' nella pagina", "OCCHIO_MOTO?.observe(el)" in moto and "a?.pause()" in moto and "OCCHIO_MOTO?.unobserve(el)" in moto)
chk("a menu chiuso il segno arancione dell'elenco non bussa", ".sidebar.chiusa:not(.anteprima) .sc :is(b, u) { animation: none; }" in segni)
moto = leggi("static/moto.js")
chk("chi ha «riduci movimento» o un telefono debole non aspetta nessuna animazione", "prefers-reduced-motion: reduce" in moto and 'dataset.animazioni === "off"' in moto)
chk("le parole affiorano per lo stesso tempo in moto.css e in chat-invio.js", re.search(r"const AFFIORA = (\d+)", leggi("static/chat-invio.js")).group(1) + "ms" in re.search(r"parola-affiora (\d+ms)", stili["moto.css"]).group(0))
chk("mai il colore dell'app mentre Jack pensa e scrive: solo grigi", not re.search(r"--(oro|accento|arancio|viola)", stili["moto.css"]))

# --- I passaggi di Jack nelle altre lingue ---------------------------------------------------------------------------------------
# Il server li manda in italiano; scrittaPasso (moto.js) li traduce col dizionario della pagina.
import json
PASSI = ("Cerco sul web «{}»", "Leggo la pagina di {}", "Guardo lo schermo", "Leggo la mail", "Preparo il percorso", "Volume su {}", "Luminosità: {}",
         "Eseguo {} su {}", "Segnale mandato da {}: aspetto che {} si accenda")
frasi = set(json.loads(leggi("static/lingue/_frasi.json")))
chk("i passaggi sono tra le frasi da tradurre", set(PASSI) <= frasi, set(PASSI) - frasi)
senza = {}
for f in sorted((RADICE / "static" / "lingue").glob("*.js")):
    t = f.read_text(encoding="utf-8")
    voci = json.loads(t[t.index("{"):t.rindex("}") + 1])
    if manca := [x for x in PASSI if not voci.get(x) or voci[x].count("{") != x.count("{}")]:
        senza[f.stem] = manca
chk("tradotti in tutte le 49 lingue, con i nomi al loro posto", not senza and len(list((RADICE / "static" / "lingue").glob("*.js"))) == 49, senza)
# Accanto a «Cerco Verdolini» (su WhatsApp) c'era il mappamondo: e' solo per chi va davvero sul web.
regole = re.findall(r"^  \[/(.+)/i, '(.+)'\],$", moto[moto.index("const ICONE_PASSI = ["):moto.index("const iconaPasso")], re.M)
icona = lambda frase: next((disegno for r, disegno in regole if re.search(r, re.sub(r"«[^»]*»?", "", frase), re.I)), "")  # noqa: E731
chk("il mappamondo solo per il web, la lente per tutto il resto che cerca", len(regole) == 14 and icona("Cerco sul web «meteo»") == icona("Leggo più fonti su «Lisbona»")
    and len({icona(f) for f in ("Cerco Verdolini", "Cerco nei file «web»", "Cerco nelle mail")}) == 1 and icona("Cerco Verdolini") not in ("", icona("Cerco sul web «x»")), len(regole))
chk("contano le parole di Jack, non quelle tra virgolette", icona("Scrivo «guarda lo schermo»") == icona("Scrivo la pagina") and icona("Aspetto «apro il mouse»") == "")
lingua = leggi("static/lingua.js")
chk("un nome in fondo tra virgolette resta com'e' («Preparo il percorso «stazione»»)", "esatte.get(pezzi[1])" in lingua and "b.lunga - a.lunga" in lingua)
chk("una scritta gia' tradotta non si traduce di nuovo («New chat» diventava «New chats»)", "tradotte.has(pulita)" in lingua)

# --- Una funzione che si richiama da sola -------------------------------------------------------------------------------------------
# In uno script normale «function nome()» in cima al file E' window.nome: «window.nome = (x) => { nome(x); ... }» la sostituisce con
# una che chiama se stessa all'infinito. Il 22/12/2026 la pagina Account restava vuota e l'avvio si fermava a meta', senza un errore
# visibile (c'era un try attorno).
in_cima = {}
for f in (RADICE / "static").glob("*.js"):
    for nome in re.findall(r"^(?:async )?function (\w+)\(", f.read_text(encoding="utf-8"), re.M):
        in_cima.setdefault(nome, f.name)
da_sole = []
for f in (RADICE / "static").glob("*.js"):
    t = f.read_text(encoding="utf-8")
    for m in re.finditer(r"window\.(\w+) = (?:async )?(?:function\b[^{]*|\([^)]*\) => |\w+ => )(.{0,400})", t, re.S):
        if m[1] in in_cima and re.search(rf"(?<![\w.]){m[1]}\(", m[2].split("\n};")[0]):
            da_sole.append(f"{f.name}: {m[1]}")
chk("nessuna funzione sostituita con una che richiama se stessa", not da_sole, da_sole)

print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
