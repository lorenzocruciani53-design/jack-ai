"""Sul telefono quello che si apre DAL menu laterale (il foglio col nome utente, i puntini delle chat, Cerca) deve stare
sopra il menu. Il 22/12/2026 il menu era salito a 80 per le finestre del computer e i fogli erano rimasti a 40: le
Impostazioni si aprivano dietro e non si potevano toccare. E una funzione globale non deve richiamare se stessa
(window.nome = (x) => { nome(x) } con «function nome» nello stesso script): la pagina Account restava vuota."""
import pathlib, re, sys

STATICI = pathlib.Path(__file__).resolve().parents[1] / "static"
ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


leggi = lambda nome: re.sub(r"/\*.*?\*/", "", (STATICI / nome).read_text(encoding="utf-8"), flags=re.S)  # noqa: E731


def livello(css, selettore):
    """Lo z-index piu' basso tra le regole che hanno proprio quel selettore."""
    trovati = [int(z[1]) for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css)
               if selettore in [s.strip() for s in m[1].split(",")] and (z := re.search(r"z-index:\s*(\d+)", m[2]))]
    return min(trovati) if trovati else None


tutto = "\n".join(leggi(f.name) for f in STATICI.glob("*.css") if not f.name.startswith("sito"))
menu = max(int(m[1]) for m in re.finditer(r"(?:#sidebar|\.sidebar)[^{},]*\{[^{}]*?z-index:\s*(\d+)", tutto))
for nome in (".menu-popup", ".menu-popup.foglio", ".menu-velo", ".overlay-cerca"):
    z = livello(tutto, nome)
    ver(z is not None and z > menu, f"{nome} sta sopra il menu laterale ({menu})", z)
ver(livello(tutto, ".menu-popup.foglio") > livello(tutto, ".menu-velo"), "il foglio sta sopra il suo velo")

for f in sorted(STATICI.glob("*.js")):
    s = f.read_text(encoding="utf-8")
    for m in re.finditer(r"^window\.(\w+) = (?:async )?(?:function\b[^{]*|\([^)]*\) =>|\w+ =>)(.*?)^\};?|^window\.(\w+) = ([^\n]*=>[^\n]*;)$", s, re.M | re.S):
        n, corpo = m[1] or m[3], m[2] or m[4]
        if re.search(rf"^(?:async )?function {n}\b", s, re.M):
            ver(not re.search(rf"(?<![\w.]){n}\(", corpo), f"{f.name}: window.{n} non richiama se stessa")
ver("window.impostaAvatarGlobale =" not in leggi("chat-avvio.js"), "la foto del profilo ha una funzione sola")

print("\nTUTTO OK" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
