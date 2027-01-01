"""Un file JavaScript, una pagina, un CSS o un JSON appena cambiato dall'AI deve poter ancora funzionare (1/1/2027).

Con i programmi Python lo fa gia' programma_intero.py. Ma i siti e le app che chiede la gente sono in HTML e JavaScript: una graffa in meno e la pagina resta bianca; la funzione «salva» sparita insieme al pezzo
sostituito, e il pulsante non fa piu' niente; una virgola in piu' in un JSON, e il programma non si apre. Chi ha scritto il file non se ne accorge, e dice «puoi provarlo».
- guarda(): e' uno di questi file?
- rotto():  perche' non va. Solo quello che e' sicuro leggendo il file; se era gia' cosi' prima, non l'ha rotto lui. "" = da qui non si vede niente.
Nessun motore e nessun browser: si leggono i segni. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import json
import re

_JS = (".js", ".mjs", ".cjs")
_HTML = (".html", ".htm")
# questi hanno spesso i commenti dentro, e vanno bene cosi'
_JSON_COI_COMMENTI = re.compile(r"(?:^|[\\/])(?:[tj]sconfig[\w.-]*|\.eslintrc|\.babelrc|devcontainer|launch|settings|tasks|extensions|keybindings)\.json$", re.IGNORECASE)
MASSIMO = 200_000
_ERRORE = "c'e' un errore di scrittura"

_PEZZO = re.compile(r"""(?P<via>//[^\n]*|/\*(?:[^*]|\*(?!/))*\*/|<!--[^\n]*)|(?P<testo>"(?:\\[\s\S]|[^"\\\n])*"|'(?:\\[\s\S]|[^'\\\n])*')|(?P<apice>["'])|(?P<storto>`)|(?P<nome>[^\W\d][\w$]*|\$[\w$]*)|(?P<numero>\d[\w.]*)"""
                    r"""|(?P<apre>[(\[{])|(?P<chiude>[)\]}])|(?P<barra>/)|(?P<riga>\n)|(?P<bianco>[ \t\r]+)|(?P<altro>[\s\S])""")
_REGOLA = re.compile(r"/(?![*/])(?:\\[^\n]|\[(?:\\[^\n]|[^\]\\\n])*\]|[^/\\\[\n])+/[a-z]*")
_MODELLO = re.compile(r"(?:\\[\s\S]|[^`\\$]|\$(?!\{))*")
_CHIUDE = {")": "(", "]": "[", "}": "{"}
_PRIMA_DI_UNA_REGOLA = frozenset("return typeof case in of delete void throw new else do instanceof yield await".split())
_CON_LA_CONDIZIONE = frozenset(("if", "while", "for", "with"))


def _nome(percorso) -> str:
    return str(percorso or "").lower()


def guarda(percorso) -> bool:
    n = _nome(percorso)
    return n.endswith((*_JS, *_HTML, ".css")) or n.endswith(".json") and not _JSON_COI_COMMENTI.search(n)


def segni(testo: str, prima_riga: int = 1) -> str:
    """Parentesi e virgolette di un pezzo di JavaScript: la prima che non torna. "" = tornano tutte."""
    pila: list[tuple[str, int, bool]] = []   # (che cosa e' aperto, a che riga, dopo la chiusa puo' venire una regola /…/)
    i, riga, valore, ultimo = 0, prima_riga, False, ""   # valore: quello appena letto si puo' dividere, e allora «/» e' un diviso
    while i < len(testo):
        m = _PEZZO.match(testo, i)
        che, t = m.lastgroup, m[0]
        if che == "riga":
            riga += 1
        elif che in ("bianco", "via"):
            riga += t.count("\n")
        elif che == "testo":
            riga, valore = riga + t.count("\n"), True
        elif che == "apice":
            return f"alla riga {riga} {_ERRORE}: una virgoletta {t} che non si chiude"
        elif che == "storto":
            pila.append(("`", riga, False))
            fine = _MODELLO.match(testo, i + 1).end()
            riga += testo.count("\n", i, fine)
            i = fine
            if i >= len(testo):
                break
            if testo[i] == "`":
                pila.pop()
                i, valore = i + 1, True
            else:   # ${
                pila.append(("${", riga, False))
                i, valore = i + 2, False
            continue
        elif che == "nome":
            valore, ultimo = t not in _PRIMA_DI_UNA_REGOLA, t
            i = m.end()
            continue
        elif che == "numero":
            valore = True
        elif che == "apre":
            pila.append((t, riga, t == "(" and ultimo in _CON_LA_CONDIZIONE))
            valore = False
        elif che == "chiude":
            if not pila:
                return f"alla riga {riga} {_ERRORE}: una «{t}» di troppo"
            aperto, dove, poi_regola = pila.pop()
            if t == "}" and aperto == "${":   # torna nel testo fra gli apici storti
                fine = _MODELLO.match(testo, m.end()).end()
                riga += testo.count("\n", i, fine)
                i = fine
                if i >= len(testo):
                    break
                if testo[i] == "`":
                    pila.pop()
                    i, valore = i + 1, True
                else:
                    pila.append(("${", riga, False))
                    i, valore = i + 2, False
                continue
            if aperto != _CHIUDE[t]:
                return f"alla riga {riga} {_ERRORE}: una «{t}» dove doveva chiudersi la «{aperto}» della riga {dove}"
            valore = not poi_regola and t != "}"
        elif che == "barra":
            if not valore and (r := _REGOLA.match(testo, i)):
                i, valore, ultimo = r.end(), True, ""
                continue
            valore = False
        else:
            valore = False
        ultimo = "" if che not in ("riga", "bianco", "via") else ultimo
        i = m.end()
    if pila:
        aperto, dove, _r = pila[-1]
        return f"alla riga {dove} {_ERRORE}: la «{aperto}» non si chiude mai"
    return ""


# ---- le funzioni sparite, che qualcuno chiama ancora

_DEFINITA = re.compile(r"(?<![\w$.])(?:async\s{1,3})?function\s{0,3}\*?\s{1,3}([A-Za-z_$][\w$]{1,60})\s{0,3}\(|(?<![\w$.])(?:const|let|var)\s{1,3}([A-Za-z_$][\w$]{1,60})\s{0,3}=\s{0,3}(?:async\s{0,3})?(?:function\b|\([^()]{0,200}\)\s{0,3}=>|[A-Za-z_$][\w$]{0,40}\s{0,3}=>)")


def _senza_testi(js: str) -> str:
    return re.sub(r"""//[^\n]*|/\*(?:[^*]|\*(?!/))*\*/|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'""", lambda m: "\n" * m[0].count("\n") if m[0][0] == "/" else '""', js)


def _definite(js: str) -> set[str]:
    return {m[1] or m[2] for m in _DEFINITA.finditer(js)}


def _nasce_altrove(js: str, nome: str) -> bool:
    """Quel nome nel file c'e' ancora in un altro modo: una variabile, un parametro, un import, «window.salva = …»."""
    n = re.escape(nome)
    return bool(re.search(rf"(?<![\w$.]){n}\s{{0,3}}(?:=(?![=])|:\s)|\bimport\b[^;\n]{{0,300}}(?<![\w$]){n}(?![\w$])|[({{\[,]\s{{0,3}}{n}\s{{0,3}}(?:[,}}\]=]|\)\s{{0,3}}(?:=>|\{{))|(?<![\w$.]){n}\s{{0,3}}=>|\b(?:class|const|let|var)\s{{1,3}}{n}(?![\w$])|\b(?:window|globalThis|self)\.{n}\s{{0,3}}=", js))


def _spariti(prima: str, dopo: str, attributi: str = "") -> list[tuple[str, int]]:
    """[(funzione, riga dove si chiama ancora)]: prima c'era, adesso no. attributi: gli «onclick» della pagina."""
    vecchio, nuovo = _senza_testi(prima), _senza_testi(dopo)
    fuori = []
    for n in sorted(_definite(vecchio) - _definite(nuovo))[:60]:
        if _nasce_altrove(nuovo, n):
            continue
        chiamata = rf"(?<![\w$.]){re.escape(n)}\s{{0,3}}\("
        if m := re.search(chiamata, nuovo):
            fuori.append((n, nuovo.count("\n", 0, m.start()) + 1))
        elif re.search(chiamata, attributi):
            fuori.append((n, 0))
    return fuori


def _a_parole(spariti: list[tuple[str, int]]) -> str:
    return "; ".join((f"alla riga {r} chiama" if r else "un pulsante della pagina chiama") + f" la funzione «{n}», che prima c'era e adesso non c'e' piu'" for n, r in spariti[:4])


# ---- le pagine

_APRE = {"script": re.compile(r"<script\b([^<>]{0,600})>", re.IGNORECASE), "style": re.compile(r"<style\b([^<>]{0,300})>", re.IGNORECASE)}
_CHIUSO = {"script": re.compile(r"</script\s{0,3}>", re.IGNORECASE), "style": re.compile(r"</style\s{0,3}>", re.IGNORECASE)}
_ATTRIBUTO = re.compile(r"""\bon[a-z]{3,20}\s{0,2}=\s{0,2}(?:"([^"]{1,600})"|'([^']{1,600})')""", re.IGNORECASE)
_ID = re.compile(r"""\bid\s{0,2}=\s{0,2}["']?([\w-]{1,80})""", re.IGNORECASE)
_CERCA_ID = re.compile(r"""getElementById\(\s{0,3}["'`]([\w-]{1,80})["'`]\s{0,3}\)|querySelector\(\s{0,3}["'`]#([\w-]{1,80})["'`]\s{0,3}\)""")
_SI_CHIUDONO = "div section main header footer nav article aside form table ul ol button select dialog".split()


def _pezzi(pagina: str) -> tuple[str, list[tuple[str, str, int, str]], str]:
    """(la pagina senza commenti, programmi e stili; [(«script» o «style», i suoi attributi, a che riga comincia, che cosa c'e' dentro)]; quello che si apre e non si chiude mai). Un passaggio solo, dall'inizio alla fine."""
    nuda, dentro, i, riga, aperto = [], [], 0, 1, ""
    for m in re.finditer(r"<!--|<script\b|<style\b", pagina, re.IGNORECASE):
        if m.start() < i:
            continue
        riga += pagina.count("\n", i, m.start())
        nuda.append(pagina[i:m.start()])
        i, che = m.start(), m[0].lower()[1:]
        if che == "!--":
            fine = pagina.find("-->", m.end())
            if fine < 0:   # un commento che non si chiude: da li' in giu' non c'e' piu' niente da vedere
                return "".join(nuda), dentro, aperto
            fine += 3
        else:
            testa = _APRE[che].match(pagina, i)
            if not testa:
                fine = m.end()
            elif not (chiude := _CHIUSO[che].search(pagina, testa.end())):
                return "".join(nuda), dentro, che
            else:
                fine = chiude.end()
                dentro.append((che, testa[1], riga + testa[0].count("\n"), pagina[testa.end():chiude.start()]))
        riga += pagina.count("\n", i, fine)
        nuda.append(" ")
        i = fine
    nuda.append(pagina[i:])
    return "".join(nuda), dentro, aperto


def _programmi(pagina: str) -> list[tuple[int, str]]:
    """[(a che riga comincia, il JavaScript)] di quelli scritti nella pagina."""
    fuori = []
    for che, come, riga, js in _pezzi(pagina)[1]:
        tipo = re.search(r"""\btype\s{0,2}=\s{0,2}["']?([^"'\s>]{1,60})""", come, re.IGNORECASE)
        if che == "script" and js.strip() and not re.search(r"\bsrc\s{0,2}=", come, re.IGNORECASE) and (not tipo or re.fullmatch(r"(?i)module|(?:text|application)/(?:java|ecma)script", tipo[1])):
            fuori.append((riga, js))
    return fuori


def _nuda(pagina: str) -> str:
    """La pagina senza commenti, programmi e stili."""
    return _pezzi(pagina)[0]


def _sbilanciati(pagina: str) -> dict[str, int]:
    nuda = _nuda(pagina).lower()
    return {t: d for t in _SI_CHIUDONO if (d := len(re.findall(rf"<{t}(?=[\s>/])", nuda)) - len(re.findall(rf"</{t}\s{{0,3}}>", nuda)))}


def _della_pagina(dopo: str, prima: str | None, altri=()) -> str:
    _n, dentro, aperto = _pezzi(dopo)
    if aperto:
        return f"{_ERRORE}: un <{aperto}> che non si chiude, e il resto della pagina non si vede"
    for riga, js in _programmi(dopo):
        if perche := segni(js, riga):
            return perche
    for che, _come, riga, css in dentro:
        if che == "style" and (perche := _del_css(css, riga)):
            return perche
    if not prima:
        return ""
    js_prima, js_dopo = ("\n".join(x for _r, x in _programmi(p)) for p in (prima, dopo))
    attributi = " ; ".join(a or b for a, b in _ATTRIBUTO.findall(_nuda(dopo)))
    if not re.search(r"<script\b[^>]{0,600}\bsrc\s{0,2}=\s{0,2}[\"']?(?!https?:|//)", dopo, re.IGNORECASE) and (spariti := _solo_in_giro(_spariti(js_prima, js_dopo, attributi), altri)):   # con un file suo accanto la funzione puo' essere andata li'
        return _a_parole([(n, next((riga + js[:m.start()].count("\n") for riga, js in _programmi(dopo) if (m := re.search(rf"(?<![\w$.]){re.escape(n)}\s{{0,3}}\(", js))), 0)) for n, _r in spariti])
    c_erano, ci_sono = set(_ID.findall(_nuda(prima))), set(_ID.findall(dopo))
    cercati = {a or b for a, b in _CERCA_ID.findall(js_dopo)}
    persi = sorted(x for x in cercati & c_erano - ci_sono if not re.search(rf"""\.id\s{{0,3}}=\s{{0,3}}["'`]{re.escape(x)}["'`]|setAttribute\(\s{{0,3}}["']id["'],\s{{0,3}}["']{re.escape(x)}""", js_dopo))
    if persi:
        return "; ".join(f"il programma della pagina cerca «{x}» (id), che prima nella pagina c'era e adesso non c'e' piu'" for x in persi[:4])
    if not _sbilanciati(prima) and (male := _sbilanciati(dopo)):
        t, d = next(iter(male.items()))
        return f"{_ERRORE}: {'un <' + t + '> che non si chiude' if d > 0 else 'un </' + t + '> di troppo'}"
    return ""


def _del_css(testo: str, prima_riga: int = 1) -> str:
    """Una graffa che non torna: da li' in giu' lo stile non vale."""
    pulito = re.sub(r"""/\*(?:[^*]|\*(?!/))*\*/|"(?:\\[\s\S]|[^"\\\n])*"|'(?:\\[\s\S]|[^'\\\n])*'|url\([^()\n]{0,4000}\)""", lambda m: "\n" * m[0].count("\n"), testo)
    aperte: list[int] = []
    for m in re.finditer(r"[{}]|\n", pulito):
        if m[0] == "\n":
            prima_riga += 1
        elif m[0] == "{":
            aperte.append(prima_riga)
        elif not aperte:
            return f"alla riga {prima_riga} {_ERRORE}: una «}}» di troppo"
        else:
            aperte.pop()
    return f"alla riga {aperte[-1]} {_ERRORE}: la «{{» non si chiude mai" if aperte else ""


def _del_json(testo: str) -> str:
    if not testo.strip():
        return ""
    try:
        json.loads(testo.removeprefix("\ufeff"))
        return ""
    except json.JSONDecodeError as exc:
        righe = testo.split("\n")
        return f"alla riga {exc.lineno} {_ERRORE} ({exc.msg}): {righe[exc.lineno - 1].strip()[:120] if exc.lineno <= len(righe) else ''}"
    except (ValueError, RecursionError):
        return ""


def _solo_in_giro(spariti: list[tuple[str, int]], altri) -> list[tuple[str, int]]:
    """Tolte quelle che stanno in un altro file scritto adesso."""
    la = set().union(*(_definite(_senza_testi(t)) for t in altri or () if isinstance(t, str) and len(t) <= MASSIMO))
    return [x for x in spariti if x[0] not in la]


def rotto(percorso, dopo, prima: str | None = None, altri=()) -> str:
    """Perche' quel file non va piu'. prima: com'era, se si sa: quello che non andava gia' allora non si dice. altri: gli altri file scritti nella stessa richiesta."""
    n = _nome(percorso)
    if not guarda(n) or not isinstance(dopo, str) or len(dopo) > MASSIMO:
        return ""
    if prima is not None and prima == dopo:
        return ""
    if n.endswith(".json"):
        perche = _del_json(dopo)
        return perche if not (perche and prima and _del_json(prima)) else ""
    if n.endswith(".css"):
        perche = _del_css(dopo)
        return perche if not (perche and prima and _del_css(prima)) else ""
    if n.endswith(_JS):
        if perche := segni(dopo):
            return perche if not (prima and segni(prima)) else ""
        return _a_parole(_solo_in_giro(_spariti(prima, dopo), altri)) if prima else ""
    perche = _della_pagina(dopo, prima, altri)
    return perche if not (perche and prima and _ERRORE in perche and _ERRORE in _della_pagina(prima, None)) else ""
