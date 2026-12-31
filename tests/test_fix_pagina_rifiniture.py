"""Correzioni piccole del 20/12/2026 nella pagina della chat:
- la lavagna (static/lavagna.js) teneva sul dispositivo le modifiche di ogni documento, per sempre: ora solo quelle
  delle ultime 12 lavagne cambiate, niente copia se il testo e' tornato com'era, e si buttano se entra un altro account;
- la pagina che si ricarica da sola quando esce un Jack nuovo (static/app-nuova.js) non lo fa piu' se hai file gia'
  scelti da allegare, messaggi in coda, la lavagna aperta, un messaggio che stai correggendo o una chat che rinomini;
- le risposte (static/markdown.js) mostrano il testo ~~barrato~~, i titoli fino al sesto livello e gli elenchi dentro
  altri elenchi (prima i sotto-punti finivano tutti allo stesso livello);
- il colore della barra dell'app installata (static/manifest.json) e' lo stesso della pagina;
- nessun nome di altre AI nei file della pagina, nemmeno nei commenti (chiunque puo' aprirli dal browser).
Niente browser: si leggono i file; la regola degli elenchi e' ricopiata in python e provata su qualche testo."""
import os, pathlib, sys
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
# Vuote, non tolte: tolte, il file .env le rimetterebbe (qui non si importa l'app, ma la regola e' la stessa per tutti).
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="")
import json, re

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


STATIC = RADICE / "static"
leggi = lambda nome: (STATIC / nome).read_text(encoding="utf-8")  # noqa: E731

# ---------------------------------------------------------------- la lavagna
lav = leggi("lavagna.js")
ver("const MAX_SALVATE = 12;" in lav
    and "for (const k of chiavi.splice(0, Math.max(0, chiavi.length - MAX_SALVATE))) localStorage.removeItem(k);" in lav,
    "lavagna: sul dispositivo restano solo le ultime 12 lavagne cambiate (le piu' vecchie si tolgono)")
ver("return [...trovate.filter((k) => !ordine.includes(k)), ...ordine.filter((k) => trovate.includes(k))];" in lav,
    "lavagna: quelle salvate prima di questa correzione contano come le piu' vecchie (escono per prime)")
ver("if (area.value === attuale.originale) { localStorage.removeItem(attuale.chiave); attuale.inOrdine = false; return; }" in lav
    and "originale: testo, inOrdine: false };" in lav, "lavagna: se il testo torna com'era all'inizio la copia si toglie")
ver("if (!attuale.inOrdine) { attuale.inOrdine = true; tieniLeUltime(attuale.chiave); }" in lav,
    "lavagna: l'elenco delle salvate si riscrive una volta per lavagna aperta, non a ogni tasto (resta fluida)")
proprietario = lav[lav.index('window.addEventListener("jack-account", (e) => {'):lav.index("function costruisci() {")]
ver("if (prima && prima !== chi) svuota();" in proprietario and "const chi = chiaveDi(String(nome)).slice(PREFISSO.length);" in proprietario
    and "localStorage.setItem(CHIAVE_DI, chi);" in proprietario and "if (!nome) return;" in proprietario,
    "lavagna: se sul dispositivo entra un altro account le modifiche salvate si buttano (si ricorda un'impronta, non il nome)")
ver("window.svuotaLavagne = svuota;" in lav and "window.apriLavagna = apri;" in lav and "window.chiudiLavagna = chiudi;" in lav,
    "lavagna: chi fa uscire dall'account puo' svuotarla (window.svuotaLavagne); apri e chiudi sono quelli di prima")
avvio = leggi("chat-avvio.js")
ver('window.dispatchEvent(new CustomEvent("jack-account", { detail: statoAccount }));' in avvio and "statoAccount = await r.json();" in avvio,
    "lavagna: la pagina dice davvero di chi e' l'account quando si apre")
pagina = leggi("chat.html")
ver(0 < pagina.find('src="/static/lavagna.js"') < pagina.find('src="/static/chat-avvio.js"'), "lavagna: e' gia' in ascolto quando la pagina lo dice")
ver(len(re.findall(r"localStorage\.setItem\(", lav)) == 3, "lavagna: si scrive sul dispositivo solo in tre punti (testo, ordine, di chi e')",
    re.findall(r"localStorage\.setItem\([^,]*", lav))

# ---------------------------------------------------------------- la pagina che si ricarica da sola
nuova = leggi("app-nuova.js")
libera = nuova[nuova.index("function libera() {"):nuova.index("const imp = document.getElementById(\"imp\");")]
for riga, cosa in [('if (typeof fileInAttesa !== "undefined" && fileInAttesa.length) return false;', "file gia' scelti da allegare"),
                   ('if (typeof codaMessaggi !== "undefined" && codaMessaggi.length) return false;', "messaggi in coda"),
                   ("if (window.PannelloCode?.aspetta?.()) return false;", "comandi in fila nel Terminale di Jack Code"),
                   ('if (b.contains("lavagna-aperta") || document.querySelector("#messaggi .in-modifica, .input-rinomina")) return false;',
                    "lavagna aperta, messaggio in correzione, chat che stai rinominando"),
                   ('if (typeof inviandoOra !== "undefined" && inviandoOra) return false;', "Jack che sta rispondendo (come prima)"),
                   ('if (document.getElementById("input-messaggio")?.value.trim()) return false;', "testo nella casella (come prima)")]:
    ver(riga in libera, "non si ricarica con: " + cosa)
# I nomi che guarda esistono davvero negli altri script della pagina.
ver(re.search(r"^let fileInAttesa = \[\];", leggi("chat-base.js"), re.M) is not None and re.search(r"^let codaMessaggi = \[\];", leggi("chat-invio.js"), re.M) is not None
    and re.search(r"^let inviandoOra = ", leggi("chat-invio.js"), re.M) is not None, "i file in attesa, la coda e «sta rispondendo» si chiamano ancora cosi'")
ver('riga.classList.add("in-modifica");' in leggi("chat-messaggi.js") and 'input.className = "input-rinomina";' in leggi("chat-menu.js")
    and 'document.body.classList.add("lavagna-aperta");' in lav and '<main id="messaggi">' in pagina,
    "anche il messaggio in correzione, la chat che rinomini e la lavagna aperta si riconoscono ancora cosi'")

# ---------------------------------------------------------------- le risposte: barrato, titoli, elenchi dentro elenchi
md = leggi("markdown.js")
ver('"(~~(?![\\\\s~])[^~\\\\n]*?[^~\\\\s]~~)", // 7: barrato (~~così~~)' in md and 'const d = document.createElement("del");' in md and "} else if (m[7]) {" in md,
    "risposte: il testo ~~barrato~~ si vede barrato")
ver("const RE_TITOLO = /^(#{1,6})\\s+(.*)$/;" in md and 'h.className = "md-titolo md-titolo-" + Math.min(titolo[1].length, 4);' in md,
    "risposte: i titoli arrivano al sesto livello (quinto e sesto si vedono come il quarto)")
REGOLE_ELENCO = ["function leggiElenco(righe, da, livello) {", "const MAX_LIVELLI = 5;",
                 'const rientro = (riga) => /^[ \\t]*/.exec(riga)[0].replace(/\\t/g, "    ").length;',
                 "if (ultima && r >= base + 2 && livello < MAX_LIVELLI) {", "const [sotto, dopo] = leggiElenco(righe, i, livello + 1);",
                 "if (livello > 0 && r < base) break;", "if (/\\d/.test(m[1]) !== numerato) break;", "const [lista, dopo] = leggiElenco(righe, i, 0);"]
ver(all(r in md for r in REGOLE_ELENCO), "risposte: la regola degli elenchi e' quella provata qui sotto", [r for r in REGOLE_ELENCO if r not in md])
RE_ELENCO = re.compile(r"^\s*([-*+]|\d+[.)])\s+(.*)$")
ver("const RE_ELENCO = /^\\s*([-*+]|\\d+[.)])\\s+(.*)$/;" in md, "risposte: una voce d'elenco si riconosce come prima")
MAX_LIVELLI = 5
rientro = lambda riga: len(re.match(r"[ \t]*", riga).group(0).replace("\t", "    "))  # noqa: E731


def leggi_elenco(righe, da, livello=0):
    """La regola qui sopra, in python: (elenco come testo, prima riga dopo l'elenco). «ul[a[ul[b]],c]»."""
    numerato = bool(re.search(r"\d", RE_ELENCO.match(righe[da]).group(1)))
    base, voci, i = rientro(righe[da]), [], da
    while i < len(righe):
        m = RE_ELENCO.match(righe[i])
        if not m:
            break
        r = rientro(righe[i])
        if voci and r >= base + 2 and livello < MAX_LIVELLI:
            sotto, i = leggi_elenco(righe, i, livello + 1)
            voci[-1] += "[" + sotto + "]"
            continue
        if livello > 0 and r < base:
            break
        if bool(re.search(r"\d", m.group(1))) != numerato:
            break
        voci.append(m.group(2))
        i += 1
    return ("ol" if numerato else "ul") + "[" + ",".join(voci) + "]", i


def elenchi(testo: str) -> str:
    righe, fuori, i = testo.split("\n"), [], 0
    while i < len(righe):
        if RE_ELENCO.match(righe[i]):
            lista, i = leggi_elenco(righe, i)
            fuori.append(lista)
        else:
            if righe[i].strip():
                fuori.append("p")
            i += 1
    return " ".join(fuori)


for testo, atteso, cosa in [
        ("- a\n  - b\n  - c\n- d", "ul[a[ul[b,c]],d]", "i sotto-punti stanno dentro la loro voce"),
        ("1. Primo\n   - dettaglio\n   - altro\n2. Secondo", "ol[Primo[ul[dettaglio,altro]],Secondo]", "puntini dentro un elenco numerato (e la numerazione continua)"),
        ("- a\n  - b\n    - c\n  - d\n- e", "ul[a[ul[b[ul[c]],d]],e]", "tre livelli"),
        ("- a\n\t- b", "ul[a[ul[b]]]", "rientro con la tabulazione"),
        ("- a\n - b\n- c", "ul[a,b,c]", "uno spazio solo non e' un sotto-punto"),
        ("- a\n- b\n- c", "ul[a,b,c]", "elenco semplice: come prima"),
        ("1. a\n2. b\n- c", "ol[a,b] ul[c]", "numeri e puntini allo stesso livello: due elenchi, come prima"),
        ("  - a\n  - b\n- c", "ul[a,b,c]", "un elenco che comincia rientrato resta un elenco solo"),
        ("- a\n  - b\ntesto", "ul[a[ul[b]]] p", "dopo l'elenco il testo normale"),
        ("- 1\n  - 2\n    - 3\n      - 4\n        - 5\n          - 6\n            - 7", "ul[1[ul[2[ul[3[ul[4[ul[5[ul[6,7]]]]]]]]]]]", "oltre il sesto livello non si scende piu'")]:
    ver(elenchi(testo) == atteso, "elenchi: " + cosa, elenchi(testo))

# ---------------------------------------------------------------- il manifest dell'app installata
manifest = json.loads(leggi("manifest.json"))
colore = re.search(r'<meta name="theme-color" content="(#[0-9a-fA-F]{6})" />', pagina)
ver(colore is not None and manifest["theme_color"].lower() == colore.group(1).lower() == manifest["background_color"].lower(),
    "manifest: la barra dell'app installata ha lo stesso colore della pagina (non cambia tinta all'apertura)", manifest.get("theme_color"))
# Le barre del telefono (sopra e sotto) seguono lo sfondo: nel browser theme-color, nell'app Android il guscio (22/12).
aspetto = leggi("aspetto.js")
base = leggi("stile-base.css")
sfondi, cieli = re.findall(r"--bg: (#[0-9a-f]{6});", base)[:2], re.findall(r"--bg-lato: (#[0-9a-f]{6});", base)[:2]
ver(re.search(r'const sfondo = cielo \? \(scuro \? "(#\w{6})" : "(#\w{6})"\) : scuro \? "(#\w{6})" : "(#\w{6})"', aspetto).groups()
    == (cieli[1], cieli[0], sfondi[1], sfondi[0]) and colore.group(1) == sfondi[0],
    "le barre del telefono hanno lo stesso colore dello sfondo, chiaro e scuro; al computer quello del cielo dietro i fogli", (sfondi, cieli))
guscio = (RADICE / "mobile" / "android-extra" / "IconaAppPlugin.java").read_text(encoding="utf-8")
ver("IconaApp?.barre?.({ scuro, colore: sfondo })" in aspetto and "public void barre(PluginCall call)" in guscio and "setNavigationBarColor(c)" in guscio
    and "IconaAppPlugin.coloraDaMemoria(this)" in (RADICE / "mobile" / "prepara_android.py").read_text(encoding="utf-8"),
    "app Android: la barra in basso prende il colore di Jack, dall'avvio")
icone = [i for i in manifest["icons"] if "maskable" in i.get("purpose", "")]
ver(len(icone) >= 2 and all((RADICE / i["src"].lstrip("/")).is_file() for i in manifest["icons"]), "manifest: le icone dichiarate esistono tutte")
try:
    from PIL import Image  # c'e' sul PC e sul server; se manca, questo controllo si salta
except ImportError:
    Image = None
if Image is None:
    print("OK   (manca Pillow: salto la misura delle icone)")
else:
    import math
    fuori_zona = []
    for icona in icone:
        im = Image.open(RADICE / icona["src"].lstrip("/")).convert("RGBA")
        lato, sfondo, punti = im.size[0], im.getpixel((2, 2)), im.load()
        lontano = 0.0
        for y in range(0, lato, max(1, lato // 128)):
            for x in range(0, lato, max(1, lato // 128)):
                p = punti[x, y]
                if sum(abs(p[k] - sfondo[k]) for k in range(3)) > 60 and p[3] > 40:
                    lontano = max(lontano, math.hypot(x - lato / 2, y - lato / 2) / (lato / 2))
        if lontano > 0.8 or sfondo[3] < 255:
            fuori_zona.append((icona["src"], round(lontano, 2), sfondo))
    ver(not fuori_zona, "manifest: nelle icone «maskable» il disegno sta dentro la zona sicura (il cerchio di Android non lo taglia) e lo sfondo e' pieno",
        fuori_zona)

# ---------------------------------------------------------------- nessun nome di altre AI nei file della pagina
MARCHE = re.compile(r"\b(claude|chatgpt|gpt|gemini|grok|openai|anthropic|copilot|mistral|deepseek)\b", re.I)
trovati = []
for nome in ("markdown.js", "quotidiano.js", "lavori.js", "lavagna.js", "app-nuova.js", "manifest.json", "configurazione.js", "voce.js", "ascolto.js",
             "vista.js", "stile-base.css"):
    for n, riga in enumerate(leggi(nome).splitlines(), 1):
        if MARCHE.search(riga):
            trovati.append(f"{nome}:{n}")
ver(not trovati, "nessun nome di altre AI in questi file, nemmeno nei commenti", trovati)

# ---------------------------------------------------------------- niente che i browser di qualche anno fa non leggono
# «(?<!…)» e «(?<=…)»: Safari prima del 16.4 non li conosce, e non carica tutto il file.
indietro = [f"{p.name}:{n}" for p in sorted(STATIC.glob("*.js")) for n, riga in enumerate(leggi(p.name).splitlines(), 1) if re.search(r"\(\?<[!=]", riga.split("// ")[0])]
ver(not indietro, "nessuno script della pagina guarda indietro in una regola: con un Safari di qualche anno fa non partirebbe", indietro)

# ---------------------------------------------------------------- l'indirizzo ripulito dopo una notifica
quot = leggi("quotidiano.js")
ver('const resto = p.toString();' in quot and 'location.pathname + (resto ? "?" + resto : "")' in quot and "p.size" not in quot.replace("// non «p.size»", ""),
    "notifiche: tolti i parametri usati, gli altri restano nell'indirizzo anche sui browser di qualche anno fa")

print("\nTUTTO OK" if ok else "\nQUALCOSA NON VA")
sys.exit(0 if ok else 1)
