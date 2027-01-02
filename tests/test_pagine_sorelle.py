"""Lo script è di tutte le pagine, la casella nuova sta in una sola: nelle altre si ferma. python tests/test_pagine_sorelle.py"""
import time

from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi
from app import pagine_sorelle as P

CERCA = 'document.getElementById("cerca").addEventListener("input", filtra);\n'
for nome, js, atteso in (
        ("subito", CERCA, [("cerca", 1)]),
        ("con querySelector", "let a;\ndocument.querySelector('#cerca').oninput = filtra;", [("cerca", 2)]),
        ("in una costante", 'const c = document.getElementById("cerca");\nconst d = 1;\nc.addEventListener("input", f);', [("cerca", 3)]),
        ("quando la pagina è pronta", 'document.addEventListener("DOMContentLoaded", () => {\n  const c = document.getElementById("cerca");\n  c.focus();\n});', [("cerca", 3)]),
        ("con function", 'window.addEventListener("load", function () {\n  document.getElementById("cerca").focus();\n});', [("cerca", 2)]),
        ("dentro a (function () {", '(function () {\n  document.getElementById("cerca").focus();\n})();', [("cerca", 2)]),
        ("in una funzione chiamata in fondo", 'function avvia() {\n  document.getElementById("cerca").focus();\n}\navvia();', [("cerca", 2)]),
        ("due", CERCA + 'document.getElementById("conta").textContent = "3";', [("cerca", 1), ("conta", 2)]),
        ("in una funzione chiamata da un clic", 'function filtra() {\n  document.getElementById("cerca").value = "";\n}\n', []),
        ("dentro al clic", 'bottone.addEventListener("click", () => {\n  document.getElementById("cerca").value = "";\n});', []),
        ("guarda se c'è", 'const c = document.getElementById("cerca");\nif (c) {\n  c.addEventListener("input", f);\n}', []),
        ("se non c'è esce", 'const c = document.getElementById("cerca");\nif (!c) throw 1;\nc.focus();', []),
        ("con &&", 'const c = document.getElementById("cerca");\nc && c.focus();', []),
        ("con ?.", 'document.getElementById("cerca")?.addEventListener("input", f);', []),
        ("c?.", 'const c = document.getElementById("cerca");\nc?.focus();', []),
        ("if sullo stesso elemento", 'if (document.getElementById("cerca")) document.getElementById("cerca").focus();', []),
        ("preso e basta", 'const c = document.getElementById("cerca");\nconsole.log("c.focus()");', []),
        ("in un commento", "// " + CERCA + "/* " + CERCA + " */", []),
        ("in una scritta", "const t = `" + CERCA.strip() + "`;", []),
        ("niente", "", [])):
    ver(P.fermate("", js) == atteso, f"fermate: {nome}", P.fermate("", js))
ver(P.fermate(CERCA, "\n" + CERCA) == [], "lo cercava già prima")

PAG = '<!doctype html><html><body><button id="menu">Menu</button>{}<script src="js/sito.js"></script></body></html>'
PIANTE, ORARI, SOLA = PAG.format('<input id="cerca">'), PAG.format("<p>9-18</p>"), "<html><body>ciao</body></html>"
G = lambda pagine, script=None, c=None: P.guasti(pagine, script or {}, c or {"js/sito.js": [("cerca", 4)]})  # noqa: E731
ver(G({"piante.html": PIANTE, "orari.html": ORARI, "sola.html": SOLA}) == [("js/sito.js", 4, "cerca", ["orari.html"], "piante.html")], "in orari.html non c'è")
ver(G({"piante.html": PIANTE, "sola.html": SOLA}) == [] and G({"a.html": ORARI, "b.html": ORARI}) == [], "una pagina sola lo usa; o l'elemento non c'è ancora da nessuna parte")
ver(G({"piante.html": PIANTE, "orari.html": ORARI}, {"js/sito.js": "casella.id = 'cerca';"}) == [], "lo crea lo script")
ver(G({"piante.html": PAG.format('<input id="cerca-tutto"><input id="cerca">'), "orari.html": PAG.format('<input id="cerca-tutto">')})[0][3] == ["orari.html"], "«cerca-tutto» non è «cerca»")

# ---- dentro Jack Code
pulita()
qui = DOC / "vivaio"
(qui / "js").mkdir(parents=True, exist_ok=True)
VECCHIO = 'document.getElementById("menu").addEventListener("click", () => document.body.classList.toggle("aperto"));\n'
def rimetti():  # noqa: E302
    for n in ("piante", "orari", "contatti"):
        (qui / f"{n}.html").write_text(ORARI, encoding="utf-8")
    (qui / "js" / "sito.js").write_text(VECCHIO, encoding="utf-8")
rimetti()
HTML = ("modifica_file", {"percorso": "piante.html", "vecchio": "<p>9-18</p>", "nuovo": '<input id="cerca"><p>9-18</p>'})
JS = ("scrivi_file", {"percorso": "js/sito.js", "contenuto": CERCA.replace("filtra", "() => {}") + VECCHIO})
GIUSTO = ("scrivi_file", {"percorso": "js/sito.js", "contenuto": 'const c = document.getElementById("cerca");\nif (c) c.addEventListener("input", () => {});\n' + VECCHIO})
CHIEDE = "Nel mio sito aggiungi una casella per cercare in piante.html, lo script è js/sito.js."
def tutto(volte):  # noqa: E302
    return "\n".join(str(m.get("content")) for v in volte for m in v if isinstance(m, dict))
for nome, mosse in (("prima la pagina e poi lo script", [[HTML], [JS]]), ("prima lo script e poi la pagina", [[JS], [HTML]])):
    rimetti()
    r, volte = jack(CHIEDE, [("leggi_file", {"percorso": "piante.html"}), ("leggi_file", {"percorso": "js/sito.js"})], *mosse, [GIUSTO], "Ho aggiunto la casella.", cartella=str(qui))
    t = tutto(volte)
    ver("ATTENZIONE: «js/sito.js» lo usano anche" in t and "«orari.html»" in t and "«contatti.html»" in t, f"lo sa subito: {nome}", t[-1500:])
    ver(r["reply"].startswith("Ho aggiunto") and "Il lavoro non è finito: «js" not in t, f"corretto, non insiste: {nome}", (r["reply"], t[-700:]))
rimetti()
r, volte = jack(CHIEDE, [("leggi_file", {"percorso": "piante.html"}), ("leggi_file", {"percorso": "js/sito.js"})], [HTML], [JS], "Ho aggiunto la casella.", [GIUSTO], "Adesso va.", cartella=str(qui))
ver("Il lavoro non è finito: «js/sito.js»" in tutto(volte), "voleva finire lo stesso: torna indietro", tutto(volte)[-900:])

t0 = time.monotonic()
for js in (CERCA + "{" * 300_000, CERCA + "if(" * 100_000, CERCA * 4000, "function a(){" * 20_000 + CERCA, CERCA + "'" * 300_000, CERCA + "`" * 300_001, CERCA + "/*" * 150_000, "(" * 200_000 + CERCA, 'const c = document.getElementById("x");\n' * 6000):
    P.fermate("", js)
ver(time.monotonic() - t0 < 6, "testi enormi", round(time.monotonic() - t0, 2))
fine()
