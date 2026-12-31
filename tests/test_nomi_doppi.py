"""Un nome definito due volte nello stesso file: il secondo cancella il primo senza dire niente, e chi chiamava il primo si trova un'altra cosa. Il 26/12/2026 una funzione nuova con lo
stesso nome di una vecchia fermava con un errore certi messaggi normali della chat. Nella pagina e' peggio: due «let» uguali nello stesso posto fermano tutto il file (31/12/2026: il
pannello di Jack Code non si apriva piu'). Lanciare: python tests/test_nomi_doppi.py"""
import ast
import re
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
rotti = 0


def nomi(n) -> list[str]:
    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [] if any(isinstance(d, ast.Call) for d in n.decorator_list) else [n.name]   # @router.get(…): quella vive nel suo indirizzo, non nel nome
    if isinstance(n, ast.Assign):
        return [t.id for t in n.targets if isinstance(t, ast.Name)]
    return [n.target.id] if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name) else []


def doppi(testo: str) -> list[tuple]:
    """(nome, riga del primo, riga del secondo). «_PAROLE = compila(_PAROLE)» parte dal primo e va bene."""
    visti, fuori = {}, []
    for n in ast.parse(testo).body:
        for x in nomi(n):
            dal_primo = not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.value is not None and any(isinstance(y, ast.Name) and y.id == x for y in ast.walk(n.value))
            if x in visti and not dal_primo:
                fuori.append((x, visti[x], n.lineno))
            visti[x] = n.lineno
    return fuori


# ------------------------------------------------------------------ la pagina: qui non c'e' un motore JavaScript, e i pezzi del file si leggono a mano
_PEZZO = re.compile(r"""(?P<via>//[^\n]*|/\*.*?\*/|\s+)|(?P<testo>"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*')|(?P<nome>[A-Za-z_$][\w$]*)|(?P<numero>\d[\w.]*)|(?P<segno>=>|\.\.\.|\?\.|[^\w\s])""", re.S)
_REGOLA = re.compile(r"/(?:[^/\\\[\n]|\\.|\[(?:[^\]\\\n]|\\.)*\])+/[a-z]*")
_POI_UNA_REGOLA = {"return", "typeof", "case", "in", "of", "delete", "void", "throw", "new", "else", "do", "await", "yield", "instanceof"}


def pezzi_js(s: str):
    """(che cos'e', testo, dove): parole e segni di un file js. Commenti, stringhe e regole sono saltati interi; di un testo fra ` conta solo quello che sta in ${…}."""
    i, prima, aperte = 0, "", []
    while i < len(s):
        if s[i] == "`" or (s[i] == "}" and aperte and not aperte[-1]):
            if s[i] == "}":
                aperte.pop()
            i += 1
            while i < len(s) and s[i] != "`" and s[i:i + 2] != "${":
                i += 2 if s[i] == "\\" else 1
            if s[i:i + 1] == "`":
                prima, i = "`", i + 1
                yield "testo", "`", i
            else:
                prima, i = "${", i + 2
                aperte.append(0)
            continue
        if s[i] == "/" and s[i + 1:i + 2] not in ("/", "*") and (not prima or prima in _POI_UNA_REGOLA or not re.match(r"[\w$)\]}`\"']", prima[-1])) and (m := _REGOLA.match(s, i)):
            yield "testo", m[0], i
            i, prima = m.end(), "0"
            continue
        m = _PEZZO.match(s, i)
        if m.lastgroup != "via":
            if aperte and m[0] in "{}":
                aperte[-1] += 1 if m[0] == "{" else -1
            yield m.lastgroup, m[0], i
            prima = m[0]
        i = m.end()


def _nel_modello(t: list[tuple]) -> list[tuple]:
    """I nomi di «const { a, b: c, ...d } = x» e di «const [a, b] = x»."""
    fuori, giu, uno = [], 0, []
    for x in [*t[1:-1], ("segno", ",", 0)]:
        if x[1] != "," or giu:
            giu += (x[1] in "([{") - (x[1] in ")]}") if x[0] == "segno" else 0
            uno.append(x)
            continue
        detti = [y[1] for y in uno]
        uno = uno[:detti.index("=")] if "=" in detti else uno
        uno = uno[detti.index(":") + 1:] if ":" in detti[:len(uno)] and t[0][1] == "{" else uno
        uno = [y for y in uno if y[1] != "..."]
        if len(uno) == 1 and uno[0][0] == "nome":
            fuori.append(uno[0])
        uno = []
    return fuori


def doppi_js(s: str) -> tuple[list[tuple], dict, int]:
    """([(nome, riga del primo, riga del secondo)], {nome: come} di quelli fuori da ogni blocco, parentesi rimaste aperte)."""
    t, blocchi, giu, fuori, aperta, i = list(pezzi_js(s)), [{}], 0, [], None, 0
    fondi = [0]   # a che profondita' comincia ogni blocco

    def segna(p, come):
        if p[1] in blocchi[-1]:
            fuori.append((p[1], s.count("\n", 0, blocchi[-1][p[1]][0]) + 1, s.count("\n", 0, p[2]) + 1))
        blocchi[-1][p[1]] = (p[2], come)
    while i < len(t):
        che, x, _dove = t[i]
        prima = t[i - 1][1] if i else ";"
        if che == "nome" and x in ("function", "class") and (prima in ";{}" or prima == "async" and (i < 2 or t[i - 2][1] in ";{}")) and i + 2 < len(t):
            p = t[i + 1 + (t[i + 1][1] == "*")]
            if p[0] == "nome":
                segna(p, x)
        vuole = che == "nome" and x in ("let", "const") and prima != "." and giu == fondi[-1]
        if vuole:
            aperta = giu
        elif che == "segno" and aperta == giu and x in ",;":
            vuole, aperta = x == ",", aperta if x == "," else None
        if vuole and i + 1 < len(t):
            if t[i + 1][0] == "nome":
                segna(t[i + 1], "let")
            elif t[i + 1][1] in "{[":
                k, f = i + 1, 0
                while k < len(t) and (f := f + ((t[k][1] in "([{") - (t[k][1] in ")]}") if t[k][0] == "segno" else 0)):
                    k += 1
                for p in _nel_modello(t[i + 1:k + 1]):
                    segna(p, "let")
                i = k + 1
                continue
        if che == "segno" and x in "([{":
            giu += 1
            if x == "{":
                blocchi.append({})
                fondi.append(giu)
        elif che == "segno" and x in ")]}":
            if x == "}" and len(blocchi) > 1:
                blocchi.pop()
                fondi.pop()
            giu -= 1
            aperta = None if aperta is not None and giu < aperta else aperta
        i += 1
    return fuori, {n: come for n, (_d, come) in blocchi[0].items()}, giu


def ver(c, nome, extra=""):
    global rotti
    rotti += not c
    print("OK  " if c else "FAIL", nome, "" if c else extra)


ver(doppi("def a(x):\n    return 1\n\n\ndef a(y, z):\n    return 2\n") == [("a", 1, 5)], "due funzioni con lo stesso nome si vedono")
ver(doppi("X = 'a b'\nX = X.split()\n") == [], "un nome che riparte dal suo valore di prima va bene")
for f in sorted((RADICE / "app").rglob("*.py")):
    trovati = doppi(f.read_text(encoding="utf-8"))
    if trovati:
        ver(False, f"{f.name}: ogni nome e' definito una volta sola", [f"«{n}» alla riga {a} e alla riga {b}" for n, a, b in trovati])
ver(not rotti, "nessun nome si cancella da solo in tutta l'app")

ver([d[0] for d in doppi_js("let a = 1, b = [2, 3], c;\nfunction a() {}\nconst { x, y: z, ...w } = q; { const x = 1; let z = /a\\/b[/]{/g, k = `a ${ {x: 1}.x } b`; } const z = 2;")[0]] == ["a", "z"], "due «let» uguali nello stesso posto si vedono, uno dentro un blocco no")
per_file = {}
for f in sorted((RADICE / "static").glob("*.js")):
    trovati, per_file[f.name], aperte = doppi_js(f.read_text(encoding="utf-8"))
    if trovati or aperte:
        ver(False, f"{f.name}: ogni nome e' dichiarato una volta sola, e le parentesi tornano", ([f"«{n}» alla riga {a} e alla riga {b}" for n, a, b in trovati], aperte))
ver(len(per_file) > 30 and sum(map(len, per_file.values())) > 200, "i file della pagina si leggono", (len(per_file), sum(map(len, per_file.values()))))
for pagina in sorted((RADICE / "static").glob("*.html")):   # gli script di una pagina stanno tutti nello stesso posto
    visti = {}
    for tag, nome in re.findall(r"<script\b([^>]*\bsrc=\"[^\"]*?([\w-]+\.js)[^\"]*\"[^>]*)>", pagina.read_text(encoding="utf-8")):
        if "module" in tag or nome not in per_file:
            continue
        for n, come in per_file[nome].items():
            if n in visti and visti[n][0] != nome and "function" not in (come, visti[n][1]) or n in visti and visti[n][0] != nome and come != visti[n][1]:
                ver(False, f"{pagina.name}: «{n}» sta sia in {visti[n][0]} sia in {nome}, e il secondo file non parte")
            visti[n] = (nome, come)
ver(not rotti, "nessun nome doppio ferma un file della pagina")
print("\nTUTTO OK" if not rotti else f"\nNON VA: {rotti}")
sys.exit(bool(rotti))
