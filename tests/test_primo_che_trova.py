"""Una casella nuova in cima alla pagina, e lo script del sito che cercava «il primo input» prende lei (app/primo_che_trova.py, 2/1/2027)."""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for nome in list(os.environ):
    if nome.endswith(("KEY", "TOKEN", "SECRET", "URL", "ACCOUNT", "PASSWORD")):
        os.environ[nome] = ""
from app import primo_che_trova as T, programma_intero as I  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("PASS" if ok else "FAIL", nome, "" if ok else str(extra)[:400])


PIEDE = '<footer><form id="notizie" novalidate><label for="posta">La tua email</label><input id="posta" type="email"><button>Iscrivimi</button></form><p id="esito"></p></footer>'
PAGINA = f'<!DOCTYPE html>\n<html><body><header><button id="apri-menu" type="button">Menu</button></header>\n<main><h1>Le piante</h1>\n<p>In vaso da 14.</p>\n<div class="elenco"><article class="scheda"><h3>Felce</h3></article><article class="scheda"><h3>Salvia</h3></article></div></main>\n{PIEDE}<script src="sito.js"></script></body></html>'
JS = '// il menu\nconst menu = document.getElementById("apri-menu");\nconst notizie = document.querySelector("form");\nconst posta = document.querySelector("input");\nnotizie.addEventListener("submit", function (e) { e.preventDefault(); posta.value = ""; });\n'


def dopo(*cambi, da=PAGINA):
    for vecchio, nuovo in cambi:
        assert vecchio in da, vecchio
        da = da.replace(vecchio, nuovo, 1)
    return da


def r(pagina, js=JS, js_dopo=None, prima=PAGINA, nome="piante.html"):
    return T.rubati(nome, prima, pagina, {"sito.js": js}, {"sito.js": js_dopo if js_dopo is not None else js})


IN_CIMA = ("<h1>Le piante</h1>\n", '<h1>Le piante</h1>\n<div class="cerca"><input type="text" id="filtro"></div>\n')
# --- quello che se ne deve accorgere
x = r(dopo(IN_CIMA))
ver("riga 4 di «sito.js»" in x and 'id="filtro"' in x and "'#posta'" in x, "la ricerca in cima prende il posto dell'email", x)
ver(r(dopo(("<h1>Le piante</h1>\n", '<h1>Le piante</h1>\n<form id="cerca"><input type="search" name="q"></form>\n'))).startswith('document.querySelector("form")'), "un modulo nuovo prima di quello delle notizie")
ver("button" in r(dopo(('<header>', '<header><button id="chiaro">Chiaro</button>')), 'document.querySelector("button").addEventListener("click", apri);'), "un pulsante nuovo prima di quello del menu")
ver(r(dopo(IN_CIMA), 'let a = document.getElementsByTagName("input")[0];'), "«getElementsByTagName(…)[0]» è lo stesso")
ver(r(dopo(IN_CIMA), "let a = document.querySelectorAll('input')[0];"), "anche «querySelectorAll(…)[0]»")
ver(r(dopo(("<h1>Le piante</h1>\n", "<h1>Le piante</h1>\n<p>Scrivi qui sotto.</p>\n")), 'document.querySelector("main p").textContent = "Chiuso";'), "un paragrafo nuovo prima di quello che lo script riscrive")
ver("nel suo script" in T.rubati("a.html", PAGINA.replace('<script src="sito.js"></script>', f"<script>{JS}</script>"), dopo(IN_CIMA).replace('<script src="sito.js"></script>', f"<script>{JS}</script>"), {}, {}), "lo script scritto dentro alla pagina")
ver(r(dopo(IN_CIMA), nome="en/plants.html") == "" and T.rubati("en/plants.html", PAGINA.replace("sito.js", "../sito.js"), dopo(IN_CIMA).replace("sito.js", "../sito.js"), {"sito.js": JS}, {"sito.js": JS}), "una pagina in una sottocartella, con lo script di sopra")
ver("input[name=\"mail\"]" in T.rubati("a.html", PAGINA.replace('id="posta" type="email"', 'name="mail"'), dopo(IN_CIMA).replace('id="posta" type="email"', 'name="mail"'), {"sito.js": JS}, {"sito.js": JS}), "senza id dice il nome della casella")
# --- quello che va bene com'è
for nome, pagina, prima_js, dopo_js in (
        ("la casella messa in fondo", dopo(("</footer>", '<input id="filtro"></footer>')), JS, None),
        ("lo script sistemato", dopo(IN_CIMA), JS, JS.replace('querySelector("input")', 'querySelector("#posta")')),
        ("lo script che cerca dentro al modulo", dopo(IN_CIMA), JS.replace('document.querySelector("input")', 'notizie.querySelector("input")'), None),
        ("una scheda nuova uguale alle altre, per prima", dopo(('<div class="elenco">', '<div class="elenco"><article class="scheda"><h3>Aloe</h3></article>')), 'const una = document.querySelector(".scheda");', None),
        ("la casella di prima tolta, e una nuova al suo posto", dopo(('<input id="posta" type="email">', '<input id="email" type="email">')), JS, None),
        ("solo il testo cambiato", dopo(("vaso da 14", "vaso da 16")), JS, None),
        ("la riga è un commento", dopo(IN_CIMA), '// const posta = document.querySelector("input");\n', None),
        ("un selettore che prende solo l'email", dopo(IN_CIMA), 'const p = document.querySelector("footer input");', None),
        ("un selettore difficile si lascia stare", dopo(IN_CIMA), 'const p = document.querySelector("input:not([type=search])");', None),
        ("lo script nuovo lo scrive adesso", dopo(IN_CIMA), 'let a = 1;', 'let a = 1;\nconst f = document.querySelector("input");'),
        ("per id", dopo(IN_CIMA), 'const p = document.querySelector("#posta");', None),
        ("tutti, non il primo", dopo(IN_CIMA), 'document.querySelectorAll("input").forEach(pulisci);', None)):
    ver(r(pagina, prima_js, dopo_js) == "", f"zitto: {nome}", r(pagina, prima_js, dopo_js))
# --- cinque allarmi non veri, e le pagine rotte che fermavano tutto (un revisore, 2/1/2027)
SOLO = 'const i = document.querySelector("input");'
ver(r(dopo(IN_CIMA), SOLO, 'const q = document.querySelector("input"); const i = document.querySelector("#posta");') == "", "l'email la prende gia' con un altro nome", r(dopo(IN_CIMA), SOLO, 'const q = document.querySelector("input"); const i = document.querySelector("#posta");'))
ver(r(dopo(IN_CIMA), SOLO) != "", "senza correzione lo dice ancora")
for chiuso in ("template", "noscript"):
    ver(r(dopo(("<h1>Le piante</h1>\n", f'<h1>Le piante</h1>\n<{chiuso}><input type="text" id="filtro"></{chiuso}>\n')), SOLO) == "", f"dentro a <{chiuso}> non conta")
ver(r(dopo(IN_CIMA), '/* prima era\n const i = document.querySelector("input");\n*/\nlet a = 1;') == "", "dentro a un commento su piu' righe")
ver(r(dopo(IN_CIMA), 'const tipi = "image/*"; const i = document.querySelector("input"); /* fine */') != "", "«image/*» non apre un commento")
SCHEDE = PAGINA.replace('<div class="elenco">', '<div class="elenco"><div class="avviso">uno</div>')
ver(T.rubati("piante.html", SCHEDE, SCHEDE.replace('<div class="avviso">uno', '<div class="avviso nuovo">due</div><div class="avviso">uno'), {"sito.js": 'document.querySelector(".avviso");'}, {"sito.js": 'document.querySelector(".avviso");'}) == "", "una scheda uguale con una classe in piu'")
import time  # noqa: E402
t0 = time.monotonic()
for brutta in ("<a " * 100_000, "<a " * 100_000 + ">", "<script" * 50_000, "<a b='" * 50_000, "<a b='" * 50_000 + ">", "<!--" * 90_000 + ">", "<a b=\"" * 50_000 + "\">", "<p>" * 90_000, "<" * 300_000 + ">", "<a b=c " * 40_000 + ">", "</a " * 90_000 + ">", "<![" * 90_000 + ">", "&" * 300_000, "<?" * 90_000 + ">", "<script>" * 40_000, "<a " + "b=c " * 90_000 + ">"):
    T.suoi_script("a.html", brutta)
    T.rubati("a.html", brutta, "<p class=n>x</p>" + brutta, {}, {})
T.rubati("a.html", '<input name=a><script src="a.js"></script>', '<input id=z><input name=a><script src="a.js"></script>', {"a.js": 'document.querySelector("a");' * 12_000}, {"a.js": 'document.querySelector("a");' * 12_000})
T._cercati("/*" * 150_000 + "*/"), T._cercati('"' * 300_001 + "*/"), T._cercati("`" * 300_001 + "*/")
ver(time.monotonic() - t0 < 8, "pagine rotte: nessuna ferma il server", round(time.monotonic() - t0, 2))
ver(T.rubati("a.html", None, PAGINA, {}, {}) == "" and T.rubati("a.html", PAGINA, None, {}, {}) == "" and T.rubati("a.html", PAGINA, dopo(IN_CIMA), {}, {}) == "", "una pagina nuova, tolta, o uno script mai visto")
ver(T.suoi_script("en/a.html", '<script src="../js/sito.js?v=3"></script><script src="https://cdn.example/x.js"></script><script src="/app.js"></script><script src="../../fuori.js"></script>') == ["js/sito.js", "app.js"], "gli script della cartella, e non quelli di fuori")
ver([T._catena(s) is not None for s in ("form input", ".a.b > li", "input[type=email]", 'a[href="x"]', "li:first-child", "a, b", "> a", "a + b", "")] == [True, True, True, True, False, False, False, False, False], "quali selettori capisce")

# --- dentro a Jack: la riga sotto alla modifica, e prima di rispondere
file = {"piante.html": PAGINA, "sito.js": JS}
letti = []


async def leggi(quale="piante.html"):
    letti.append(quale)
    testo = file.get(quale)
    return "" if testo is None else f"{quale} ({testo.count(chr(10)) + 1} righe; i numeri a sinistra NON fanno parte del file):\n" + "\n".join(f"{n:5}| {t}" for n, t in enumerate(testo.split("\n"), 1))


async def prova():
    stato = {"messages": []}
    await I.ricorda(stato, "piante.html", leggi)
    file["piante.html"] = dopo(IN_CIMA)
    sotto = await I.dopo(stato, "piante.html", leggi, leggi)
    ver("ATTENZIONE" in sotto and "'#posta'" in sotto and letti.count("sito.js") == 1, "dopo la modifica lo sa subito, anche se lo script nessuno l'ha letto", (sotto, letti))
    ver("«piante.html»" in I.manca(dict(stato)) and "sito.js" in I.manca(dict(stato)), "e non risponde «fatto» così", I.manca(dict(stato)))
    await I.ricorda(stato, "sito.js", lambda: leggi("sito.js"))
    file["sito.js"] = JS.replace('querySelector("input")', "querySelector('#posta')")
    ver(await I.dopo(stato, "sito.js", lambda: leggi("sito.js"), leggi) == "" and I.manca(stato) == "", "sistemato lo script non manca più niente", stato.get(I.ROTTI))

asyncio.run(prova())
print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "CI SONO FAIL")
sys.exit(0 if all(esiti) else 1)
