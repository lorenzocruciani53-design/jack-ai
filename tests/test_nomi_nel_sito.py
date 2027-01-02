"""«Dal mio computer si vede tutto, da internet mancano le foto»: i nomi di file del sito contro i file che ci sono davvero. python tests/test_nomi_nel_sito.py"""
import asyncio
import time

from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi
from app import nomi_nel_sito as N

CHIEDE = "Ho caricato il sito sul server nuovo, copiato pari pari da questa cartella. Se lo apro dal mio computer si vede tutto, invece da internet mancano delle foto e la pagina delle camere è tutta bianca, senza colori. Me lo metti a posto?"
# ---- quando guarda
for frase, si in ((CHIEDE, True), ("Il sito online non carica le immagini", True), ("nella pagina web il link al menu non funziona", True), ("Il mio sito dà 404 sulla pagina contatti", True), ("sul sito non si vede lo sfondo", True), ("My website is online but the photos are missing: broken images", True),
                  ("Nel sito cambia il numero di telefono", False), ("Fammi una pagina web per la pizzeria con tre foto", False), ("Mancano le foto nell'album del matrimonio", False), ("aggiungi al sito una sezione orari", False), ("", False), (None, False)):
    ver(N.vuole(frase) is si, f"{'guarda' if si else 'zitto'}: {str(frase)[:60]}")

# ---- quali nomi
ELENCO = ["index.html", "camere.html", "dintorni.html", "stile.css", "galleria.js", "foto/alba.jpg", "foto/neve.jpg", "foto/stanza doppia.jpg", "foto/DSC_0412.JPG", "foto/sfondo-legno.jpg", "foto/lago.jpg", "css/menu.css", "font/Titoli.woff2", "documenti/Listino 2027.pdf"]
def guasti(nome, testo, altri=None):  # noqa: E302
    return [(g["scritto"], g["giusto"]) for g in N.controlla({"index.html": "", nome: testo, **(altri or {})}, ELENCO)]
for nome, testo, giusto in (
        ("camere.html", '<link rel="stylesheet" href="Stile.css">', [("Stile.css", "stile.css")]),
        ("camere.html", '<img src="foto/Alba.JPG"><img src="foto/neve.jpg"><img src="foto/DSC_0412.JPG">', [("foto/Alba.JPG", "foto/alba.jpg")]),
        ("camere.html", "<img src='foto/stanza%20doppia.jpg'><img src=\"foto/stanza doppia.jpg\">", []),
        ("camere.html", "<img src='foto/Stanza%20Doppia.jpg'>", [("foto/Stanza%20Doppia.jpg", "foto/stanza%20doppia.jpg")]),
        ("camere.html", '<a href="Dintorni.html#lago">Lago</a> <a href="dintorni.html?x=1">ok</a> <a href="#su">su</a> <a href="index.html">casa</a>', [("Dintorni.html#lago", "dintorni.html#lago")]),
        ("camere.html", '<img src="file:///C:/Users/ada/Documents/sito/foto/lago.jpg">', [("file:///C:/Users/ada/Documents/sito/foto/lago.jpg", "foto/lago.jpg")]),
        ("camere.html", r'<img src="C:\Users\ada\sito\foto\lago.jpg">', [(r"C:\Users\ada\sito\foto\lago.jpg", "foto/lago.jpg")]),
        ("camere.html", '<img src="lago.jpg">', [("lago.jpg", "foto/lago.jpg")]),
        ("camere.html", '<img src="foto/marmotta.jpg">', [("foto/marmotta.jpg", "")]),
        ("camere.html", '<a href="https://esempio.test/Foto.JPG">x</a><a href="mailto:a@b.test">y</a><a href="tel:+39">z</a><img src="data:image/png;base64,AA.png"><script src="//cdn.test/Lib.js"></script>', []),
        ("camere.html", '<a href="/prezzi">senza estensione</a><a href="foto/">cartella</a><a href="{{ url }}/a.jpg">modello</a><img src="<?= $x ?>.jpg">', []),
        ("camere.html", '<img src="/foto/Lago.jpg">', [("/foto/Lago.jpg", "/foto/lago.jpg")]),
        ("camere.html", '<!-- <img src="foto/Alba.jpg"> --><p>foto/Alba.jpg</p>', []),
        ("camere.html", '<img srcset="foto/Neve.jpg 1x, foto/alba.jpg 2x" src="foto/neve.jpg">', [("foto/Neve.jpg", "foto/neve.jpg")]),
        ("camere.html", '<div style="background:url(foto/Lago.jpg)">', [("foto/Lago.jpg", "foto/lago.jpg")]),
        ("stile.css", 'body { background: #f4ead9 url("Foto/sfondo-legno.jpg") repeat-x; }', [("Foto/sfondo-legno.jpg", "foto/sfondo-legno.jpg")]),
        ("stile.css", "@font-face { src: url(font/titoli.woff2) format('woff2'); } /* url(foto/Alba.jpg) */ a { background: url(data:image/gif;base64,R0) }", [("font/titoli.woff2", "font/Titoli.woff2")]),
        ("stile.css", '@import "CSS/menu.css";', [("CSS/menu.css", "css/menu.css")]),
        ("css/menu.css", "nav { background: url(../foto/Neve.jpg) } a { background: url('../foto/alba.jpg') }", [("../foto/Neve.jpg", "../foto/neve.jpg")]),
        ("galleria.js", 'const foto = ["foto/neve.jpg", "foto/Alba.jpg"];\n// "foto/Lago.jpg"\nconst altra = "foto/" + n + ".jpg"; const k = `foto/${n}.jpg`;', [("foto/Alba.jpg", "foto/alba.jpg")]),
        ("camere.html", '<script src="galleria.js"></script><p>"foto/Alba.jpg"</p><script>let f = "foto/Neve.jpg";</script><p>"foto/Lago.jpg"</p>', [("foto/Neve.jpg", "foto/neve.jpg")]),
        ("galleria.js", 'fetch("dati.json"); nome = "relazione.pdf"; x = "Node.js";', []),
        ("camere.html", '<a href="documenti/listino 2027.pdf">Listino</a>', [("documenti/listino 2027.pdf", "documenti/Listino 2027.pdf")]),
        ("camere.html", '<a href="documenti/listino%202027.pdf">Listino</a>', [("documenti/listino%202027.pdf", "documenti/Listino%202027.pdf")])):
    ver(guasti(nome, testo) == giusto, f"{nome}: {testo[:80]}", guasti(nome, testo))
ver(N.controlla({"index.html": '<img src="foto/a.jpg">'}, ["index.html", "foto/A.jpg", "foto/a.JPG"])[0]["giusto"] == "", "due file che cambiano solo per le maiuscole: quale dei due non si sa")
ver(N.riferimenti("a.html", "\n\n<img src='x.jpg'>") == [(3, "x.jpg")], "la riga giusta")

# ---- gli elenchi scritti dal PC
ver(N.voci("Documenti/sito (C:\\x): 1 cartella, 2 file.\n- foto/ (6 file)\n- alba.jpg — 12 KB, 2/1/2027\n- a — b.jpg.txt — 1 KB, 2/1/2027\nIl piu' grande: alba.jpg") == (["alba.jpg", "a — b.jpg.txt"], ["foto"]), "dal PC", N.voci("x\n- foto/ (6 file)\n- alba.jpg — 12 KB, 2/1/2027"))
ver(N.voci("./\nfoto/\nnode_modules/ (ignorata nelle ricerche)\nalba.jpg  12 KB\nstanza doppia.jpg  3 KB") == (["alba.jpg", "stanza doppia.jpg"], ["foto", "node_modules"]), "in Jack Code")
ver(N.voci("x\n- a.jpg — 1 KB, 1/1/2027\n… altri 40: restringi con «cerca».") is None, "un elenco a metà non vale")

# ---- manca
G = [{"file": "stile.css", "riga": 1, "scritto": "Foto/a.jpg", "giusto": "foto/a.jpg", "perche": ""}, {"file": "index.html", "riga": 9, "scritto": "foto/B.jpg", "giusto": "foto/b.jpg", "perche": ""}, {"file": "index.html", "riga": 12, "scritto": "foto/c.jpg", "giusto": "", "perche": ""}]
uno = ("modifica_file", {"percorso": "index.html", "vecchio": "B.jpg", "nuovo": "b.jpg"}, "Modificato index.html")
due = ("pc_file_cambia", {"azione": "cambia_testo", "file": ["Documenti/sito/stile.css"], "cerca": "Foto/a.jpg", "testo": "foto/a.jpg"}, "Fatto")
ver("«stile.css»" in N.manca({"nomi_nel_sito": {"guasti": G, "dette": 0}}, [uno]) and "index.html" not in N.manca({"nomi_nel_sito": {"guasti": G, "dette": 0}}, [uno]), "ne resta uno")
ver(N.manca({"nomi_nel_sito": {"guasti": G, "dette": 0}}, [uno, due]) == "" == N.manca({"nomi_nel_sito": {"guasti": G, "dette": 0}}, []) == N.manca({}, [uno]) == N.manca({"nomi_nel_sito": {"guasti": G, "dette": 2}}, [uno]), "finito, o voleva solo sapere")

# ---- dentro Jack
def sito(nome):  # noqa: E302
    pulita()
    d = DOC / nome
    (d / "foto").mkdir(parents=True, exist_ok=True)
    for f in ("alba.jpg", "neve.jpg", "sfondo.jpg"):
        (d / "foto" / f).write_bytes(b"\xff\xd8x")
    (d / "index.html").write_text('<html><head><link rel="stylesheet" href="Stile.css"></head><body><img src="foto/Alba.jpg"><img src="foto/neve.jpg"></body></html>', encoding="utf-8")
    (d / "stile.css").write_text('body { background: url("Foto/sfondo.jpg"); }', encoding="utf-8")
    return d


d = sito("sito prova")
CAMBIA = lambda f, v, n: ("modifica_file", {"percorso": f, "vecchio": v, "nuovo": n})  # noqa: E731
r, volte = jack(CHIEDE, [("leggi_file", {"percorso": "index.html"})], [CAMBIA("index.html", "Stile.css", "stile.css"), CAMBIA("index.html", "foto/Alba.jpg", "foto/alba.jpg")], "Ho messo a posto il sito.", [CAMBIA("stile.css", "Foto/sfondo.jpg", "foto/sfondo.jpg")], "Ho corretto tre nomi: il foglio di stile, la foto dell'alba e lo sfondo.", cartella=str(d))
tutto = "\n".join(str(m.get("content")) for v in volte for m in v if isinstance(m, dict))
ver("«Foto/sfondo.jpg» → «foto/sfondo.jpg»" in tutto and "«Stile.css» → «stile.css»" in tutto, "in Jack Code l'elenco lo fa l'app, anche dei file che non ha aperto", tutto[-900:])
ver("online non si vedono" in tutto and "tre nomi" in r["reply"] and "foto/sfondo" in (d / "stile.css").read_text("utf-8"), "ne restava uno: torna indietro", r["reply"][:300])
d = sito("sito rifugio")
r, volte = jack(CHIEDE.replace("questa cartella", "Documenti/sito rifugio"), [("pc_file_leggi", {"azione": "leggi", "file": "Documenti/sito rifugio/index.html"})], "Guardo.", "I nomi sbagliati sono tre.")
tutto = "\n".join(str(m.get("content")) for v in volte for m in v if isinstance(m, dict))
ver("«Foto/sfondo.jpg» → «foto/sfondo.jpg»" in tutto and "pc_file_cambia" in tutto, "sul PC, fuori da Jack Code", tutto[-1200:])

# ---- i dieci errori di un revisore (2/1/2027)
def esce(testi, elenco, **k):  # noqa: E302
    return [(g["scritto"], g["giusto"], bool(g.get("forse"))) for g in N.controlla(testi, [*testi, *elenco], **k)]
ver(esce({"en/index.html": '<base href="/"><a href="en/menu.html">m</a><img src="foto/a.jpg">'}, ["en/menu.html", "foto/a.jpg"]) == [], "«<base href=/>»: si conta dalla cima")
ver(esce({"en/index.html": '<base href="../"><img src="foto/a.jpg"><img src="foto/B.jpg">'}, ["foto/a.jpg", "foto/b.jpg"]) == [("foto/B.jpg", "foto/b.jpg", False)], "«<base href=../>»", esce({"en/index.html": '<base href="../"><img src="foto/a.jpg"><img src="foto/B.jpg">'}, ["foto/a.jpg", "foto/b.jpg"]))
ver(esce({"index.html": '<base href="https://cdn.test/"><img src="foto/a.jpg">'}, []) == [], "la base è un altro sito")
ver(esce({"index.html": '<a href="contatti.html">Contatti</a><img src="foto/logo.png">'}, ["en/contatti.html", "admin/vecchio/logo.png"]) == [("contatti.html", "en/contatti.html", True), ("foto/logo.png", "admin/vecchio/logo.png", True)], "stesso nome in un altro posto: è un forse")
ver(esce({"pagine/x.html": '<img src="foto/a.jpg">'}, ["foto/a.jpg"]) == [("foto/a.jpg", "../foto/a.jpg", False)], "manca un «../»: è sicuro")
ver(esce({"index.html": "<script>h += '<img src=\"foto/' + n + '.jpg\">'; g = \"foto/\" + n + \"_grande.jpg\"; a.download = \"ordine.csv\"; a.setAttribute('download', 'x.csv');</script>"}, []) == [], "nomi costruiti dal programma, e file che nascono")
ver(esce({"index.html": '<img srcset="https://cdn.x.test/w_400,h_300/foto.jpg 1x, foto/a.jpg 2x,foto/B.jpg 3x">'}, ["foto/a.jpg", "foto/b.jpg"]) == [("foto/B.jpg", "foto/b.jpg", False)], "la virgola dentro a un indirizzo")
ver(esce({"index.html": '<a href="www.esempio.test">x</a>'}, []) == [("www.esempio.test", "https://www.esempio.test", False)], "«www.» senza https")
ver(esce({"index.html": '<img src="foto/caff\u00e8.jpg">'}, ["foto/caffe\u0300.jpg"]) == [("foto/caff\u00e8.jpg", "", False)] and "senza accenti" in N.nota({}, N.controlla({"index.html": '<img src="foto/caff\u00e8.jpg">'}, ["foto/caffe\u0300.jpg"]), "modifica_file", 1), "l'accento scritto in due modi")
ver(N.voci("./\nfoto/\nmare  blu.jpg  12 KB")[0] == ["mare  blu.jpg"], "due spazi nel nome")
CARTELLE = {"": "./\nvendor/\na/\nindex.html  1 KB", "a": "a/\nb/", "a/b": "b/\nc/", "a/b/c": "c/\nd/", "a/b/c/d": "d/\ne/"}
async def _elenca(c): return CARTELLE[c]  # noqa: E302, E704
async def _leggi(p): return '<link rel="stylesheet" href="vendor/stile.css"><img src="a/b/c/d/e/f.jpg"><img src="manca.jpg">'  # noqa: E302, E704
ver([g["scritto"] for g in asyncio.run(N.guarda(_elenca, _leggi))[0]] == ["manca.jpg"], "dove non si è guardato non si dice che manca", asyncio.run(N.guarda(_elenca, _leggi)))
G2 = [{"file": "index.html", "riga": 1, "scritto": "Foto/Alba.JPG", "giusto": "foto/alba.jpg", "perche": ""}]
M_ = lambda v, n: ("modifica_file", {"percorso": "index.html", "vecchio": v, "nuovo": n}, "Modificato")  # noqa: E731
RESTA = lambda *p, g=G2: N.manca({"nomi_nel_sito": {"guasti": g, "dette": 0}}, list(p))  # noqa: E731
ver(RESTA(M_("Foto/", "foto/"), M_("Alba.JPG", "alba.jpg")) == "" != RESTA(M_("Foto/", "foto/")), "corretto in due volte")
ver(RESTA(M_("a%20b.jpg", "A b.jpg"), g=[{**G2[0], "scritto": "foto/a%20b.jpg", "giusto": "foto/A%20b.jpg"}]) == "", "«%20» diventato uno spazio vero")
ver(RESTA(M_("x", "y"), g=[{**G2[0], "forse": True}]) == "", "un forse non si pretende")

t0 = time.monotonic()
N.riferimenti("a.html", "<img src=" * 40_000), N.riferimenti("a.css", "url(" * 90_000), N.riferimenti("a.js", "'a.jpg" * 60_000), N.riferimenti("a.html", "<script>" * 40_000), N.vuole("sito non " * 4000), N.voci("- a" * 90_000)
ver(time.monotonic() - t0 < 4, "testi enormi", round(time.monotonic() - t0, 2))
fine()
