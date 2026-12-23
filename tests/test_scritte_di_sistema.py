"""Come parla Jack (23/12/2026, Lorenzo: «stile applicazione, non devono fare schifo»). Avvisi, errori e domande hanno la forma
dell'app (static/sistema.js): qui si controlla che nelle pagine non tornino le finestre del browser, le scritte «Errore…» e
«Caricamento…», «Sto svegliando Jack» e le frasi d'attesa coi puntini in fondo. Se c'e' da aspettare si muove qualcosa, non si legge.
Il sito pubblico (sito*.js, sito*.html) racconta una giornata e fa storia a se'. Niente AI, niente server: si leggono i file."""
import pathlib, re, sys
STATIC = pathlib.Path(__file__).resolve().parent.parent / "static"

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

TESTI = re.compile(r"\"((?:\\.|[^\"\\\n])*)\"|'((?:\\.|[^'\\\n])*)'|`((?:\\.|[^`\\])*)`")
PUNTINI = re.compile(r"[a-zàèéìòù]{3}[^<>]*(?:…|\.\.\.)\s*(?:</\w+>\s*)*$", re.I)
NON_SI_LEGGE = re.compile(r"placeholder|segnaposto|aria-label|\.mp3")  # il suggerimento in una casella, chi usa un lettore di schermo, la voce
NATIVE = re.compile(r"(?<![\w.$])(?:window\.)?(?:alert|confirm|prompt)\(")


def senza_commenti(js: str) -> str:
    return re.sub(r"/\*.*?\*/", "", re.sub(r"(?m)(^|\s)//.*$", r"\1", js), flags=re.S)


def scritte(js: str):
    """Ogni testo di uno script: (quello che c'e' subito prima, il testo)."""
    for m in TESTI.finditer(js):
        yield js[max(0, m.start() - 80):m.start()], next(g for g in m.groups() if g is not None)


def visibili(html: str):
    html = re.sub(r"<!--.*?-->|<script.*?</script>|<style.*?</style>", "", html, flags=re.S)
    return [t.strip() for t in re.findall(r">([^<>]+)<", html) if t.strip()]


# A limite finito si aspetta che riparta, con qualunque piano: Jack non rinfaccia la prova finita ne' «ora sei su Gratis».
RINFACCIA = re.compile(r"prova (?:di Plus )?(?:è |e' )?finita|(?:ora|adesso) sei su Gratis", re.I)


def brutta(testo: str) -> bool:
    return bool(re.search(r"(?:^|>)\s*(?:Errore\b|Caricamento\b)|svegliando", testo) or RINFACCIA.search(testo) or PUNTINI.search(testo) and len(testo) < 300)


# La ricerca riconosce quello che deve riconoscere (se no direbbe sempre di si').
chk("le scritte di prima si riconoscono", all(map(brutta, ("Sto svegliando Jack", "Errore: riprova", "Caricamento", "<p>Un attimo…</p>", "Carico le chat...", "La prova di Plus è finita", "Ora sei su Gratis"))))
chk("...e quelle di adesso no", not any(map(brutta, ("Non è andata: riprova.", "Non c'è rete: riprova tra poco.", ".caricamento-conversazione", "Riparte a mezzanotte"))))

trovate, native, letti = [], [], 0
for f in sorted(STATIC.glob("*.js")):
    if f.name.startswith("sito"):
        continue
    js, letti = senza_commenti(f.read_text(encoding="utf-8")), letti + 1
    tutte = list(scritte(js))
    suggerimenti = {t for prima, t in tutte if NON_SI_LEGGE.search(prima)}
    trovate += [f"{f.name}: {t[:80]}" for _, t in tutte if t not in suggerimenti and brutta(t)]
    native += [f"{f.name}: {js[m.start():m.start() + 50]}" for m in NATIVE.finditer(js)]
for f in sorted(STATIC.glob("*.html")):
    if f.name.startswith(("sito", "scarica")):
        continue
    letti += 1
    trovate += [f"{f.name}: {t[:80]}" for t in visibili(f.read_text(encoding="utf-8")) if brutta(t)]
chk("tutti i file letti", letti > 45, letti)
chk("niente «Errore…», «Caricamento…», attese coi puntini o «Ora sei su Gratis» nelle pagine", not trovate, trovate[:8])
chk("niente finestre del browser: si usano chiediConferma, chiediTesto e avviso (sistema.js)", not native, native[:8])

for pagina in ("chat", "team", "condiviso"):
    html = (STATIC / f"{pagina}.html").read_text(encoding="utf-8")
    chk(f"sistema.js e sistema.css ci sono ({pagina})", "/static/sistema.js" in html and "/static/sistema.css" in html)
chk("la pagina che diceva «Sto svegliando Jack» non c'e' piu'", not (STATIC / "rete.js").exists())

print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
