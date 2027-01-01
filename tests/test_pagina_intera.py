"""Un sito o un'app appena cambiati devono funzionare ancora (app/pagina_intera.py, 1/1/2027): una graffa persa, la funzione del pulsante sparita col pezzo sostituito, un JSON con una virgola in piu'. Le regole, tutti i
file veri di Jack (nessun falso allarme), e richieste intere su una cartella vera con un'AI finta. Niente AI vere, niente browser, niente rete."""
import pathlib
import time

from casa_finta import BASE, fine, jack, ver

from app import pagina_intera as P
from app import programma_intero as PI

# ---- quello che va bene non si tocca
SANI = ["const a = 1 / 2 / 3;", "x = y / z; w = '/'", "if (x) /re[/(]/.test(y)", "return /[(]/g", "const t = `ciao ${a ? `(${b})` : '}'} (`;", "// don't (\nf()", "/* ' ( */ f()", "s = 'l\\'ora (';", 'a = "x\\\ny)"', "[1, 2].map(n => ({ n }))",
        "x = a.replace(/'/g, \"(\")", "y = (a + b) / c; z = '('", "const r = /\\/\\*/;", "`\\`(`", "`${`${1}`}`", "a = {b: /}/, c: [/]/]}", "for (const c of /x(/.source) {}".replace("/x(/", "/x\\(/"), "", "class A { #p = 1; m() { return this.#p } }", "x = $('#a').val()", "a = b ? /'/ : /\"/"]
for t in SANI:
    ver(P.segni(t) == "", f"torna tutto: {t[:60]!r}", P.segni(t))
for t, riga, che in (("function f() {\n  if (a) {\n    b();\n}\n", 1, "«{» non si chiude"), ("f();\n}\n", 2, "«}» di troppo"), ("f(1, [2, 3);", 1, "«[»"), ("a = 'ciao;\nb()", 1, "virgoletta"), ("a = `uno\ndue", 1, "«`»"), ("x = `a ${b`;\n", 1, "«")):
    p = P.segni(t)
    ver(f"riga {riga} " in p and che in p, f"si vede: {t[:40]!r}", p)

QUI = pathlib.Path(__file__).resolve().parent.parent
falsi, quanti, inizio = [], 0, time.time()
for f in sorted(x for cartella in ("static", "app", "desktop", "mobile") for x in (QUI / cartella).rglob("*") if x.is_file() and P.guarda(x.name) and "node_modules" not in x.parts):
    testo = f.read_text(encoding="utf-8", errors="replace")
    if len(testo) <= P.MASSIMO:
        quanti += 1
        if perche := P.rotto(f.name, testo, testo + " "):
            falsi.append((f.name, perche))
ver(not falsi and quanti > 100 and time.time() - inizio < 60, f"i {quanti} file veri di Jack vanno tutti bene", falsi[:5])

# ---- che cosa e' sparito
JS = "function salva() {\n  return 1;\n}\nconst apri = () => 2;\ndocument.onclick = () => { salva(); apri(); };\n"
for dopo, voglio, che in ((JS.replace("function salva() {\n  return 1;\n}\n", ""), "«salva»", "la funzione che si chiama ancora"), (JS.replace("const apri = () => 2;\n", ""), "«apri»", "anche scritta con la freccia"),
                          (JS.replace("salva", "metti"), "", "cambiata di nome dappertutto"), (JS.replace("function salva() {\n  return 1;\n}\n", "import { salva } from './utili.js';\n"), "", "adesso arriva da un altro file"),
                          (JS.replace("function salva()", "const salva = function ()"), "", "scritta in un altro modo"), (JS.replace("function salva() {\n  return 1;\n}\n", "").replace("salva();", ""), "", "tolta insieme a chi la chiamava"),
                          (JS.replace("function salva() {\n  return 1;\n}\n", "").replace("salva();", "// salva();\n"), "", "resta solo in un commento")):
    p = P.rotto("app.js", dopo, JS)
    ver(voglio in p if voglio else not p, che, p)
ver(not P.rotto("app.js", JS.replace("function salva() {\n  return 1;\n}\n", ""), JS, ["function salva() {}"]), "se sta in un altro file scritto adesso, non e' sparita")

PAGINA = """<!DOCTYPE html>
<html><head><style>.a { color: red; }</style></head>
<body><!-- <div> -->
<div class="a"><p id="totale">0</p><button onclick="aggiungi(1)">Più</button></div>
<script>
let n = 0;
function aggiungi(q) { n += q; document.getElementById("totale").textContent = `${n} €`; }
</script>
</body></html>"""
ver(P.rotto("index.html", PAGINA) == "", "una pagina sana", P.rotto("index.html", PAGINA))
for dopo, voglio, che in ((PAGINA.replace("n += q; document", "n += q; if (n) { document"), "riga 7", "una graffa persa nel programma della pagina"), (PAGINA.replace("function aggiungi(q)", "function piu(q)"), "«aggiungi»", "il pulsante chiama una funzione che non c'e' piu'"),
                          (PAGINA.replace('id="totale"', 'id="somma"'), "«totale»", "il programma cerca un pezzo che non c'e' piu'"), (PAGINA.replace("color: red; }", "color: red;"), "riga 2", "lo stile che non si chiude"), (PAGINA.replace("</button></div>", "</button>"), "<div>", "un riquadro che non si chiude"),
                          (PAGINA.replace("</script>", ""), "<script>", "il programma che non si chiude"), (PAGINA.replace("Più", "Aggiungi"), "", "cambiata solo una parola"),
                          (PAGINA.replace("<script>\nlet n", "<script src=\"app.js\"></script>\n<script>\nlet n").replace("function aggiungi(q)", "function piu(q)"), "", "con un file accanto non si sa, e non si dice"),
                          (PAGINA.replace("<p id=\"totale\">0</p>", "").replace("document.getElementById(\"totale\").textContent = `${n} €`;", ""), "", "tolto insieme a chi lo cercava")):
    p = P.rotto("index.html", dopo, PAGINA)
    ver(voglio in p if voglio else not p, che, p)
ver(P.rotto("index.html", PAGINA.replace("</button></div>", "</button>").replace("Più", "Uno"), PAGINA.replace("</button></div>", "</button>")) == "", "quello che non andava gia' prima non si dice")
ver("riga 3" in P.rotto("dati.json", '{"a": 1,\n"b": [1, 2],\n}') and not P.rotto("dati.json", '{"a": 1}') and not P.rotto("tsconfig.json", '{\n// commento\n}') and not P.rotto(".vscode/settings.json", "{ // x\n}") and not P.rotto("dati.json", ""), "un JSON con la virgola di troppo")
ver("riga 1" in P.rotto("stile.css", "@media (x) { .a { b: c }\n") and "di troppo" in P.rotto("stile.css", ".a { b: c } }") and not P.rotto("stile.css", ".a::before { content: '}' } /* { */ .b { background: url(data:image/svg+xml,{) }"), "un CSS con una graffa che non torna")
for x in (None, 5, "", "foto.png", "a.jsx", "a.ts"):
    ver(not P.guarda(x) and P.rotto(x, "((") == "", f"gli altri file non si guardano: {x}")
inizio = time.time()
for t in ("(" * 190_000, "/" * 190_000, "`${" * 60_000, "'" + "\\" * 190_000, "<script" * 27_000, "<!--" * 47_000, "<script>" * 23_000, "<style>" * 27_000, "<script></script>" * 11_000, "<!---->" * 27_000, "<div " * 38_000, "<button onclick='a('>" * 9_000, "function a(" * 17_000, "const a = (" * 17_000, "a " * 95_000, '{"a":' * 38_000, "{" * 190_000, "url(" * 47_000, 'id="' * 47_000, "/*" * 95_000, "onclick=\"" * 20_000):
    for nome in ("a.js", "a.html", "a.css", "a.json"):
        a = time.time()
        P.rotto(nome, t, t[:-7] + "x")
        ver(time.time() - a < 3, f"un testo enorme non lo ferma: {t[:10]!r} in {nome}", time.time() - a) if time.time() - a >= 3 else None
ver(time.time() - inizio < 60, "i testi enormi, tutti insieme", time.time() - inizio)

# ---- le richieste intere: si accorge, e corregge prima di rispondere
Q = BASE / "sito"
Q.mkdir(exist_ok=True)
LEGGI = [("leggi_file", {"percorso": "index.html"})]
MOD = lambda v, n, f="index.html": [("modifica_file", {"percorso": f, "vecchio": v, "nuovo": n})]  # noqa: E731
FUNZIONE = 'function aggiungi(q) { n += q; document.getElementById("totale").textContent = `${n} €`; }'
(Q / "index.html").write_text(PAGINA, encoding="utf-8")
r, volte = jack("Nel file index.html aggiungi un pulsante che azzera il totale", LEGGI, MOD(FUNZIONE, 'function azzera() { n = 0; document.getElementById("totale").textContent = "0"; }'),
                "Ho aggiunto il pulsante che azzera.", MOD("function azzera()", FUNZIONE + "\nfunction azzera()"), "Adesso c'è il pulsante che azzera, e quello di prima funziona ancora.", cartella=str(Q))
detto = [str(m.get("content")) for m in volte[-1]]
ver(any("ATTENZIONE" in t and "«aggiungi»" in t for t in detto), "l'esito dice che il pulsante non funziona piu'", detto[-4:])
ver(any("Il lavoro non e' finito" in t and "«aggiungi»" in t for t in detto) and "function aggiungi(q)" in (Q / "index.html").read_text(encoding="utf-8") and "funziona ancora" in str(r), "e prima di rispondere lo corregge", str(r)[:300])
(Q / "index.html").write_text(PAGINA, encoding="utf-8")
r, volte = jack("Nel file index.html cambia «Più» in «Aggiungi»", LEGGI, MOD(">Più<", ">Aggiungi<"), "Ho cambiato la scritta del pulsante in «Aggiungi».", cartella=str(Q))
ver(not any("ATTENZIONE" in str(m.get("content")) or "non e' finito" in str(m.get("content")) for m in volte[-1]) and ">Aggiungi<" in (Q / "index.html").read_text(encoding="utf-8"), "un cambio giusto passa liscio", str(r)[:300])
(Q / "app.js").write_text(JS, encoding="utf-8")
r, volte = jack("In app.js sposta la funzione salva in un file nuovo, utili.js", [("leggi_file", {"percorso": "app.js"})], MOD("function salva() {\n  return 1;\n}\n", "", "app.js"), [("scrivi_file", {"percorso": "utili.js", "contenuto": "function salva() {\n  return 1;\n}\n"})],
                "Ho spostato «salva» in utili.js.", cartella=str(Q))
ver(not any("non e' finito" in str(m.get("content")) for m in volte[-1]) and "Ho spostato" in str(r), "una funzione spostata in un altro file non e' sparita", str(r)[:300])

# ---- i progetti coi file su Jack: il file e' gia' in mano
s = {"progetto_codice": "p"}
ver("«aggiungi»" in PI.nel_progetto(s, "index.html", PAGINA, PAGINA.replace("function aggiungi(q)", "function piu(q)")) and "leggi_file_progetto" in PI.manca(s), "anche in un progetto online, coi suoi strumenti")
ver(PI.nel_progetto(s, "index.html", None, PAGINA) == "" and PI.manca(s) == "", "corretto, non dice piu' niente")
ver("riga 1" in PI.nel_progetto({"progetto_codice": "p"}, "conti.py", None, "print(totale)\n"), "e un programma Python")

if __name__ == "__main__":
    fine()
