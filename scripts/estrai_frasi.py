"""Raccoglie le frasi italiane che l'utente vede (pagine, script dell'interfaccia, messaggi d'errore del server) e le
scrive in static/lingue/_frasi.json: e' l'elenco da tradurre con scripts/traduci_lingue.py.

Le parti che cambiano (${...} nei template, {x} nelle f-string) diventano «{}»: in app la frase si riconosce lo
stesso («300 crediti a settimana» -> «{} crediti a settimana»). Le frasi con HTML dentro si spezzano nei pezzi di
testo, perche' sullo schermo diventano nodi di testo separati.

Uso:  python scripts/estrai_frasi.py
"""
from __future__ import annotations

import json
import pathlib
import re

RADICE = pathlib.Path(__file__).resolve().parent.parent
STATIC = RADICE / "static"
USCITA = STATIC / "lingue" / "_frasi.json"
SALTA_JS = {"sw.js", "markdown.js", "lingua.js"}

_LETTERE = re.compile(r"[A-Za-zÀ-ÿ]{2}")
_IDENTIFICATORE = re.compile(r"^[a-z0-9_\-.:/@#\[\]=*>+~,()|^$?!%&]+$")  # classi, chiavi, selettori, percorsi
_CODICE = re.compile(r"(=>|\bfunction\b|querySelector|getElementById|\breturn\b|;\s*$|^\s*(?!\{\} ?[A-Za-zÀ-ÿ])[{}\[\]]|\.(js|css|png|svg|mp3|json)\b|^\w+\(|^--|^@|^\$)")
_LIT = re.compile(r'"((?:[^"\\\n]|\\.)*)"|\'((?:[^\'\\\n]|\\.)*)\'|`((?:[^`\\]|\\.)*)`', re.S)
_ATTR = re.compile(r'(?:placeholder|aria-label|title|alt|data-tip)\s*=\s*"([^"]*)"')


def _template(s: str) -> str:
    """`ciao ${nome}!` -> «ciao {}!» (anche con graffe annidate dentro ${...})."""
    fuori, i, prof = [], 0, 0
    while i < len(s):
        if s.startswith("${", i) and prof == 0:
            prof, i = 1, i + 2
            while i < len(s) and prof:
                prof += {"{": 1, "}": -1}.get(s[i], 0)
                i += 1
            fuori.append("{}")
            continue
        fuori.append(s[i])
        i += 1
    return "".join(fuori)


def _pulita(s: str) -> str:
    s = s.replace("\\n", " ").replace('\\"', '"').replace("\\'", "'").replace("\\\\", "\\")
    return " ".join(s.split())


def _buona(s: str) -> bool:
    if len(s) < 2 or len(s) > 1500 or not _LETTERE.search(s):
        return False
    senza = s.replace("{}", "").strip(" .,:;!?·…–-()«»\"'")
    if not _LETTERE.search(senza):
        return False
    if _IDENTIFICATORE.match(s) or _CODICE.search(s):
        return False
    if " " not in s and not (s[:1].isupper() or re.search(r"[À-ÿ«»…]", s)):
        return False  # una parola minuscola senza spazi: quasi sempre un nome nel codice
    parole = s.split()
    if all(re.match(r"^[a-z0-9_{}-]+$", w) for w in parole) and any("-" in w for w in parole):
        return False  # «imp-riga imp-tocca»: classi CSS
    if re.match(r"^[A-Z][a-z]+[A-Z]", s) or re.match(r"^[A-Z_]{3,}$", s):
        return False  # camelCase, COSTANTI
    if re.search(r"\b(px|rem|em|rgba?|var\(--)\b", s) and ":" in s:
        return False  # stile
    return True


def _pezzi(s: str) -> list[str]:
    """Le parti di testo visibili di una stringa (che puo' contenere HTML)."""
    if "<" in s and re.search(r"</?[a-zA-Z][^>]*>", s):
        attr = _ATTR.findall(s)
        testo = re.split(r"<[^>]*>", s)
        return [_pulita(t) for t in testo + attr]
    return [_pulita(s)]


def frasi() -> list[str]:
    trovate: set[str] = set()

    def aggiungi(s: str) -> None:
        for p in _pezzi(s):
            if _buona(p):
                trovate.add(p)

    for f in sorted(STATIC.glob("*.js")):
        if f.name in SALTA_JS:
            continue
        t = re.sub(r"^\s*//.*$", "", f.read_text(encoding="utf-8"), flags=re.M)
        t = re.sub(r"/\*.*?\*/", "", t, flags=re.S)
        for m in _LIT.finditer(t):
            s = next(g for g in m.groups() if g is not None)
            aggiungi(_template(s) if m.group(3) is not None else s)
    for f in sorted(STATIC.glob("*.html")):
        t = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", "", f.read_text(encoding="utf-8"), flags=re.S)
        for s in re.findall(r">([^<>]+)<", t) + _ATTR.findall(t):
            aggiungi(s)
        aggiungi((re.search(r"<title>([^<]*)</title>", t) or [None, ""])[1])
    # Messaggi del server che finiscono sullo schermo (errori, passi «sto facendo…»).
    srv = re.compile(r'(?:"error"\s*:\s*|Error\(\s*|Errore\w*\(\s*|_passo\(\s*\w+\s*,\s*|"messaggio"\s*:\s*|\btr\(\s*\w+\s*,\s*)f?"((?:[^"\\\n]|\\.)*)"')
    for f in sorted((RADICE / "app").glob("*.py")):
        for s in srv.findall(f.read_text(encoding="utf-8")):
            aggiungi(re.sub(r"\{[^{}]*\}", "{}", s))
    return sorted(trovate)


if __name__ == "__main__":
    elenco = frasi()
    USCITA.parent.mkdir(exist_ok=True)
    USCITA.write_text(json.dumps(elenco, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(f"{len(elenco)} frasi, {sum(map(len, elenco))} caratteri -> {USCITA.relative_to(RADICE)}")
