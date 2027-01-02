"""Una casella nuova in cima alla pagina, e l'iscrizione alle notizie smette di funzionare (2/1/2027).

Provando Jack Code con un'AI vera: la ricerca delle piante aggiunta sopra alla lista andava benissimo. Ma nello script del sito c'era gia' «document.querySelector("input")», cioe' «il primo che trovi»: prima era la casella
dell'email, da quel momento era la ricerca. Nessun errore da leggere, e una cosa dell'utente che non va piu'.
- rubati(): gli elementi nuovi che si sono messi davanti a quello che uno script che c'era gia' voleva. Le due pagine, prima e dopo, si leggono e si confrontano: solo dove il primo era un altro, e l'altro c'e' ancora.
Solo selettori semplici («input», «.scheda», «form button»): gli altri si lasciano stare. Nessun motore e nessun browser, sta sul server."""
from __future__ import annotations

import functools
import posixpath
import re
from html.parser import HTMLParser
from urllib.parse import unquote

MASSIMO, ELEMENTI = 400_000, 6_000
_VUOTI = frozenset("area base br col embed hr img input link meta param source track wbr".split())
_SI_CHIUDE_DA_SE = {"p": {"p"}, "li": {"li"}, "option": {"option"}, "tr": {"tr", "td", "th"}, "td": {"td", "th"}, "th": {"td", "th"}, "dt": {"dt", "dd"}, "dd": {"dt", "dd"}}
_CERCA = re.compile(r"""(?<![\w$.])document\s{0,3}\.\s{0,3}(?:querySelector\(\s{0,3}(["'`])(?P<s>[^"'`\n]{1,120})\1\s{0,3}\)|querySelectorAll\(\s{0,3}(["'`])(?P<a>[^"'`\n]{1,120})\3\s{0,3}\)\s{0,3}\[\s{0,3}0\s{0,3}\]|"""
                    r"""getElementsBy(?P<che>TagName|ClassName)\(\s{0,3}(["'`])(?P<g>[\w-]{1,60})\6\s{0,3}\)\s{0,3}\[\s{0,3}0\s{0,3}\])""")
_UNO = re.compile(r"""(?P<tag>[a-zA-Z][\w-]{0,40}|\*)?(?P<resto>(?:[#.][\w-]{1,80}|\[[\w-]{1,40}(?:=(?:"[^"\]]{0,80}"|'[^'\]]{0,80}'|[\w-]{1,80}))?\])*)""")
_PARTE = re.compile(r"""([#.])([\w-]{1,80})|\[([\w-]{1,40})(?:=(?:"([^"\]]{0,80})"|'([^'\]]{0,80})'|([\w-]{1,80})))?\]""")


class Elemento:
    __slots__ = ("tag", "attributi", "padre", "riga", "testo", "firma")

    def __init__(self, tag, attributi, padre, riga):
        self.tag, self.attributi, self.padre, self.riga, self.testo, self.firma = tag, attributi, padre, riga, [], ()


class _Pagina(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tutti, self.aperti, self.script = [], [], []

    def handle_starttag(self, tag, attrs):
        if len(self.tutti) >= ELEMENTI:
            return
        while self.aperti and self.aperti[-1].tag in _SI_CHIUDE_DA_SE.get(tag, ()):
            self.aperti.pop()
        e = Elemento(tag, {k: " ".join((v or "").split()) for k, v in attrs}, self.aperti[-1] if self.aperti else None, self.getpos()[0])
        if not any(a.tag in ("template", "noscript") for a in self.aperti[-60:]):   # quello che sta lì dentro document.querySelector non lo trova
            self.tutti.append(e)
        if tag not in _VUOTI:
            self.aperti.append(e)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if self.aperti and tag not in _VUOTI and self.aperti[-1].tag == tag:
            self.aperti.pop()

    def handle_endtag(self, tag):
        for i in range(len(self.aperti) - 1, max(-1, len(self.aperti) - 40), -1):
            if self.aperti[i].tag == tag:
                del self.aperti[i:]
                return

    def handle_data(self, data):
        if self.aperti and self.aperti[-1].tag in ("script", "style"):
            if self.aperti[-1].tag == "script" and "src" not in self.aperti[-1].attributi:
                self.script.append((self.getpos()[0], data))
            return
        if testo := " ".join(data.split())[:60]:
            for e in self.aperti[-12:]:
                if len(e.testo) < 6:
                    e.testo.append(testo)


def _si_legge(pagina: str) -> str:
    """Fino all'ultimo «>»; "" se e' rotta: «<a <a <a …» senza mai chiudere faceva lavorare il lettore 23 secondi (un revisore, 2/1/2027)."""
    pagina = pagina[:pagina.rfind(">") + 1]
    return "" if any(x.count("<") > 200 and not re.search(r"(?i)<(?:script|style)\b", x[:400]) for x in pagina.split(">")) or len(re.findall(r"<!--", pagina)) > 3000 else pagina


@functools.lru_cache(maxsize=32)
def _letta(pagina: str) -> tuple[tuple[Elemento, ...], tuple[tuple[int, str], ...]]:
    p = _Pagina()
    try:
        p.feed(_si_legge(pagina[:MASSIMO]))
        p.close()
    except (ValueError, AssertionError, RecursionError):   # una pagina che non si legge: nessun controllo
        return (), ()
    for e in p.tutti:
        e.firma = (e.tag, tuple(sorted(e.attributi.items())), " ".join(e.testo)[:200])
    return tuple(p.tutti), tuple(p.script)


@functools.lru_cache(maxsize=256)
def _catena(selettore: str) -> tuple | None:
    """«form .riga > input» -> ((tag, prove), figlio diretto?)… None = non e' semplice."""
    pezzi, diretto, fuori = re.sub(r"\s{0,9}>\s{0,9}", " > ", selettore.strip()[:200]).split(), False, []
    for p in pezzi:
        if p == ">":
            if diretto or not fuori:
                return None
            diretto = True
            continue
        if not (m := _UNO.fullmatch(p)) or not p:
            return None
        prove = []
        for x in _PARTE.finditer(m["resto"] or ""):
            if x[1]:
                prove.append(("id" if x[1] == "#" else "class", x[2]))
            else:
                prove.append((x[3].lower(), next((v for v in (x[4], x[5], x[6]) if v is not None), None)))
        fuori.append(((m["tag"] or "*").lower(), tuple(prove), diretto))
        diretto = False
    return tuple(fuori) if fuori and not diretto else None


def _va(e: Elemento, pezzo: tuple) -> bool:
    tag, prove, _diretto = pezzo
    if tag not in ("*", e.tag):
        return False
    for nome, valore in prove:
        c_e = e.attributi.get(nome)
        if c_e is None or valore is not None and (valore not in c_e.split() if nome == "class" else valore != c_e):
            return False
    return True


def _prende(e: Elemento, catena: tuple) -> bool:
    if not _va(e, catena[-1]):
        return False
    sopra, i = e.padre, len(catena) - 2
    diretto = catena[-1][2]
    while i >= 0:
        while sopra is not None and not _va(sopra, catena[i]):
            if diretto:
                return False
            sopra = sopra.padre
        if sopra is None:
            return False
        diretto, sopra, i = catena[i][2], sopra.padre, i - 1
    return True


def _primo(elementi, catena: tuple) -> Elemento | None:
    return next((e for e in elementi if _prende(e, catena)), None)


_COMMENTI = re.compile(r"""(?P<s>"(?:[^"\\\n]|\\.)*+"|'(?:[^'\\\n]|\\.)*+'|`(?:[^`\\]|\\.)*+`)|/\*.*?\*/""", re.S)
_A_CHI = re.compile(r"([\w$.]{1,60})\s{0,3}=\s{0,3}\Z")


def _cercati(js: str) -> dict[str, tuple[str, int, str]]:
    """{selettore: (com'e' scritto, la riga, in quale nome lo mette)} di quelli che prendono «il primo che trovano»."""
    fuori: dict[str, tuple[str, int, str]] = {}
    js = js[:MASSIMO]
    if "*/" in js:
        js = _COMMENTI.sub(lambda m: m[0] if m["s"] else re.sub(r"[^\n]", " ", m[0]), js)
    for m in _CERCA.finditer(js[:MASSIMO]):
        s = m["s"] or m["a"] or ("." if m["che"] == "ClassName" else "") + m["g"]
        davanti = js[max(0, m.start() - 2000, js.rfind("\n", max(0, m.start() - 2000), m.start()) + 1):m.start()]
        if "//" in re.sub(r"https?://", "", davanti) or davanti.lstrip().startswith("*") or re.fullmatch(r"\s{0,3}#[\w-]+\s{0,3}", s):
            continue
        if s not in fuori:
            fuori[s] = (m[0], js.count("\n", 0, m.start()) + 1, (_A_CHI.search(davanti[-80:]) or [""] * 2)[1])
        if len(fuori) >= 60:
            break
    return fuori


def _a_parole(e: Elemento) -> str:
    dentro = "".join(f' {k}="{e.attributi[k][:40]}"' for k in ("id", "name", "type", "class") if e.attributi.get(k))
    testo = " ".join(e.testo)[:40] if not dentro else ""
    return f"<{e.tag}{dentro}>{f' («{testo}»)' if testo else ''}"


def _per_prenderlo(elementi, e: Elemento) -> str:
    """Un selettore che prende proprio quello."""
    prove = [f"#{e.attributi['id']}" if re.fullmatch(r"[\w-]+", e.attributi.get("id") or "") else "",
             *(f'{e.tag}[{k}="{e.attributi[k]}"]' for k in ("name", "type") if e.attributi.get(k) and re.fullmatch(r"[\w -]{1,60}", e.attributi[k])),
             *(f"{e.tag}.{c}" for c in (e.attributi.get("class") or "").split()[:3] if re.fullmatch(r"[\w-]+", c))]
    sopra = e.padre
    while sopra is not None and sopra.tag not in ("body", "html"):
        if re.fullmatch(r"[\w-]+", sopra.attributi.get("id") or ""):
            prove.append(f"#{sopra.attributi['id']} {e.tag}")
        sopra = sopra.padre
    return next((s for s in prove if s and (c := _catena(s)) and _primo(elementi, c) is e), "")


def suoi_script(percorso: str, pagina: str) -> list[str]:
    """Gli script della cartella che quella pagina usa, come percorsi della sessione."""
    fuori = []
    for e in _letta(pagina)[0]:
        src = unquote((e.attributi.get("src") or "").split("?")[0].split("#")[0]) if e.tag == "script" else ""
        if not src or re.match(r"(?i)[a-z][a-z0-9+.-]*:|//", src) or not src.lower().endswith((".js", ".mjs")):
            continue
        p = src.lstrip("/") if src.startswith("/") else posixpath.normpath(posixpath.join(posixpath.dirname(str(percorso).replace("\\", "/")), src))
        if not p.startswith("..") and p not in fuori:
            fuori.append(p)
    return fuori[:8]


def rubati(percorso: str, prima: str | None, dopo: str | None, script_prima: dict[str, str], script_dopo: dict[str, str]) -> str:
    """Che cosa prende adesso uno script che c'era gia', al posto di quello che prendeva. "" = niente, o non si sa. script_*: {percorso: testo}; uno che non si e' visto non si guarda."""
    if not isinstance(prima, str) or not isinstance(dopo, str) or prima == dopo or max(len(prima), len(dopo)) > MASSIMO:
        return ""
    (com_erano, dentro_prima), (adesso, dentro_dopo) = _letta(prima), _letta(dopo)
    if not com_erano or not adesso:
        return ""
    gia = {e.firma for e in com_erano}
    suoi = suoi_script(percorso, dopo)
    da_guardare = [(p, _cercati(script_prima[p]), _cercati(script_dopo[p]), 0) for p in suoi if script_prima.get(p) and script_dopo.get(p)]
    if dentro_prima and dentro_dopo:
        da_guardare.append((percorso, _cercati("\n".join(t for _r, t in dentro_prima)), _cercati("\n".join(t for _r, t in dentro_dopo)), -1))
    for p, c_erano, ci_sono, riga in da_guardare:
        nuovi = [x for s in ci_sono if s not in c_erano and (k := _catena(s)) and (x := _primo(adesso, k))]
        for s, (scritto, quale, a_chi) in ci_sono.items():
            if s not in c_erano or c_erano[s][2] and a_chi and c_erano[s][2] != a_chi or not (catena := _catena(s)) or not (vecchio := _primo(com_erano, catena)) or not (nuovo := _primo(adesso, catena)):
                continue
            if nuovo.firma == vecchio.firma or nuovo.firma in gia or not (resta := next((e for e in adesso if e.firma == vecchio.firma), None)) or resta in nuovi:   # lo prende gia' con un altro selettore: l'ha sistemato
                continue
            if vecchio.attributi.get("class") and nuovo.tag == vecchio.tag and nuovo.attributi.get("type") == vecchio.attributi.get("type") and set(vecchio.attributi["class"].split()) <= set((nuovo.attributi.get("class") or "").split()):   # un'altra scheda uguale alle altre, messa per prima
                continue
            come = _per_prenderlo(adesso, resta)
            return (f"{scritto}, {f'alla riga {quale} di «{p}»' if not riga else 'nel suo script'}, vuol dire «il primo che trovi»: prima prendeva {_a_parole(vecchio)}, adesso prende {_a_parole(nuovo)}, che e' nuovo e sta piu' in alto. "
                    f"Quello che faceva con {_a_parole(vecchio)} non va piu'" + (f". Li' scrivi document.querySelector({come!r})" if come else ". Li' fagli prendere proprio quello di prima"))
    return ""
