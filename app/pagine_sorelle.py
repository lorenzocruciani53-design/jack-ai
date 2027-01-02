"""Uno script per tutte le pagine del sito, e una casella nuova che sta in una pagina sola (2/1/2027).

«document.getElementById("cerca").addEventListener(…)» va benissimo in piante.html, che la ricerca ce l'ha. In contatti.html quell'elemento non c'è: lì lo script si ferma a quella riga, e non partono più nemmeno il menu e
il modulo che vengono dopo. Chi prova guarda la pagina nuova, che funziona, e le altre restano rotte.
- fermate(): gli elementi cercati per nome da uno script, usati subito e senza guardare se ci sono, che prima non cercava;
- guasti():  le pagine che usano quello script e non hanno quell'elemento, se un'altra invece ce l'ha.
Solo il codice che parte da solo: quello dentro a una funzione chiamata da un clic si lascia stare."""
from __future__ import annotations

import re

from . import primo_che_trova

PAGINE, VOLTE = 30, 2   # pagine lette, e quante volte si torna indietro
_SCRITTE = re.compile(r""""(?:[^"\\\n]|\\.)*+"|'(?:[^'\\\n]|\\.)*+'|`(?:[^`\\]|\\.)*+`|//[^\n]*+|/\*(?:[^*]|\*(?!/))*+\*/""", re.S)
_PRENDE = re.compile(r"""(?<![\w$.])document\s{0,3}\.\s{0,3}(?:getElementById\(\s{0,3}(["'`])(?P<a>[\w-]{1,80})\1|querySelector\(\s{0,3}(["'`])#(?P<b>[\w-]{1,80})\3)\s{0,3}\)""")
_NOME = re.compile(r"(?:\b(?:const|let|var)\s{1,5}|[;,{}\n]\s{0,12})([A-Za-z_$][\w$]{0,60})\s{0,3}=\s{0,3}\Z")
_FUNZIONE = r"(?:async\s{1,3})?(?:function\s{0,3}[\w$]{0,40}\s{0,3}\([^()\n]{0,60}\)|(?:\([^()\n]{0,60}\)|[\w$]{1,40})\s{0,3}=>)\s{0,5}"
_PARTE_SUBITO = re.compile(rf"(?:addEventListener\(\s{{0,5}}[\"'](?:DOMContentLoaded|load|pageshow)[\"']\s{{0,3}},\s{{0,5}}{_FUNZIONE}|\bonload\s{{0,3}}=\s{{0,3}}{_FUNZIONE}|(?:\A|[;}}\n])\s{{0,12}}[(!]\s{{0,3}}{_FUNZIONE}"
                           rf"|(?:\$|jQuery)\(\s{{0,3}}{_FUNZIONE}|\.ready\(\s{{0,3}}{_FUNZIONE}|\btry\s{{0,3}})\Z")
_DI_NOME = re.compile(r"(?:\bfunction\s{1,3}([\w$]{1,60})\s{0,3}\([^()\n]{0,80}\)|\b(?:const|let|var)\s{1,3}([\w$]{1,60})\s{0,3}=\s{0,3}(?:async\s{1,3})?(?:function\s{0,3})?\([^()\n]{0,80}\)\s{0,3}(?:=>)?)\s{0,5}\Z")
_CHIAMATE = re.compile(r"(?m)^([\w$]{1,60})\(\s{0,3}\)\s{0,3};?\s{0,3}$|[\"'](?:DOMContentLoaded|load)[\"']\s{0,3},\s{0,3}([\w$]{1,60})\s{0,3}[,)]|\bonload\s{0,3}=\s{0,3}([\w$]{1,60})\s{0,3};")


def _graffe(nudo: str) -> list[tuple[int, int]]:
    aperte, fuori = [], []
    for m in re.finditer(r"[{}]", nudo):
        if m[0] == "{":
            aperte.append(m.start())
        elif aperte:
            fuori.append((aperte.pop(), m.start()))
    return fuori + [(dove, len(nudo)) for dove in aperte]


def _parte_subito(js: str, graffa: int, chiamate: set[str]) -> bool:
    """Quello che sta fra queste graffe gira appena si apre la pagina."""
    davanti = js[max(0, graffa - 260):graffa]
    return bool(_PARTE_SUBITO.search(davanti)) or bool(m := _DI_NOME.search(davanti)) and (m[1] or m[2]) in chiamate


def fermate(prima: str, dopo: str) -> list[tuple[str, int]]:
    """[(il nome dell'elemento, la riga dove si ferma se non c'è)], solo di quelli che lo script di prima non cercava."""
    js, cercava = str(dopo or "")[:primo_che_trova.MASSIMO], {m["a"] or m["b"] for m in _PRENDE.finditer(str(prima or "")[:primo_che_trova.MASSIMO])}
    trovati = [m for m in _PRENDE.finditer(js) if (m["a"] or m["b"]) not in cercava][:60]
    if not trovati:
        return []
    nudo = _SCRITTE.sub(lambda m: re.sub(r"[^\n]", " ", m[0]), js)
    chiamate = {n for m in _CHIAMATE.finditer(js) for n in m.groups() if n}
    graffe, viste, fuori = _graffe(nudo), {}, {}
    se, se_scritti = ("\n".join(m[1] for m in re.finditer(r"\bif\s{0,3}\(([^\n]{0,200})", t)) for t in (nudo, js))

    def da_solo(dove: int) -> bool:
        for a, b in graffe:
            if a < dove < b:
                if a not in viste:
                    viste[a] = _parte_subito(js, a, chiamate)
                if not viste[a]:
                    return False
        return True
    for m in trovati:
        nome, coda = m["a"] or m["b"], nudo[m.end():m.end() + 40]
        if nome in fuori or not nudo[m.start():m.start() + 8].strip() or not da_solo(m.start()):   # in un commento, o dentro a una funzione che parte dopo
            continue
        if re.match(r"\s{0,20}\.\s{0,3}[\w$]", coda):
            riga = js[js.rfind("\n", 0, m.start()) + 1:m.start()]
            if not re.search(r"&&|\?|\bif\s{0,3}\(", riga[-300:]) and not re.search(rf"[\"'`]#?{re.escape(nome)}[\"'`]", se_scritti):
                fuori[nome] = m.start()
        elif re.match(r"\s{0,3}(?:;|,|\n|\Z)", coda) and (v := _NOME.search(js[max(0, m.start() - 120):m.start()])):
            suo = re.escape(v[1])
            if re.search(rf"(?<![\w$.]){suo}(?![\w$])", se) or re.search(rf"(?<![\w$.]){suo}\s{{0,3}}(?:&&|\?)", nudo):
                continue
            uso = next((u for u in re.finditer(rf"(?<![\w$.]){suo}\s{{0,3}}\.\s{{0,3}}[\w$]", nudo[m.end():]) if da_solo(m.end() + u.start())), None)
            if uso:
                fuori[nome] = m.end() + uso.start()
    return [(n, js.count("\n", 0, dove) + 1) for n, dove in fuori.items()]


def _c_e(nome: str, testo: str) -> bool:
    """L'elemento è scritto nella pagina, o lo crea uno script."""
    return bool(re.search(rf"\bid[\"']?\s{{0,3}}[=:,]\s{{0,3}}\\?[\"'`]?{re.escape(nome)}(?![\w-])", testo, re.I))


def script_cambiati(stato: dict) -> dict[str, list[tuple[str, int]]]:
    """Gli script scritti o cambiati in questa richiesta che cercano qualcosa di nuovo senza guardare se c'è."""
    erano = stato.get("programmi_com_erano") or {}
    return {p: f for p, t in (stato.get("pagine_adesso") or {}).items() if str(p).lower().endswith((".js", ".mjs")) and (f := fermate(erano.get(p) or "", t or ""))}


def guasti(pagine: dict[str, str], script: dict[str, str], cercano: dict[str, list[tuple[str, int]]]) -> list[tuple[str, int, str, list[str], str]]:
    """[(script, riga, elemento, le pagine dove non c'è, una dove c'è)]."""
    fuori = []
    usa = {p: primo_che_trova.suoi_script(p, t) for p, t in pagine.items()}
    for js, cose in cercano.items():
        loro = [p for p, s in usa.items() if js.replace("\\", "/") in s]
        for nome, riga in cose:
            con = [p for p in loro if _c_e(nome, pagine[p])]
            senza = [p for p in loro if p not in con]
            if con and senza and not any(_c_e(nome, t) for t in script.values()):
                fuori.append((js, riga, nome, senza, con[0]))
    return fuori


def _detto(quali) -> str:
    js, riga, nome, senza, dove = quali[0]
    altri = [f"«{n}» (riga {r})" for j, r, n, s, _d in quali[1:5] if j == js and s == senza]
    return (f"«{js}» lo usano anche {', '.join(f'«{p}»' for p in senza[:6])}{' e altre' if len(senza) > 6 else ''}, dove l'elemento «{nome}» non c'è (c'è in «{dove}»): lì lo script si ferma alla riga {riga}, e tutto quello che viene dopo in quello "
            f"script non parte più" + (f". Lo stesso per {', '.join(altri)}" if altri else "") + ". Prima di usarlo guarda se c'è: const x = document.getElementById(…); if (x) { … }")


def adesso(stato: dict) -> str:
    """Com'è messo ora, con le pagine lette e quelle appena cambiate."""
    if not isinstance(pagine := stato.get("pagine_sorelle"), dict) or not pagine or not (cercano := script_cambiati(stato)):
        return ""
    cambiate = {str(p).replace("\\", "/"): t for p, t in (stato.get("pagine_adesso") or {}).items() if t}
    html = {**pagine, **{p: t for p, t in cambiate.items() if p.lower().endswith((".html", ".htm"))}}
    quali = guasti(html, {p: t for p, t in {**(stato.get("script_visti") or {}), **cambiate}.items() if t and p.lower().endswith((".js", ".mjs"))}, cercano)
    return _detto(quali) if quali else ""


def nota(stato: dict) -> str:
    """Sotto alla modifica."""
    detto = adesso(stato)
    if not detto or detto == stato.get("sorelle_detto"):
        return ""
    stato["sorelle_detto"] = detto
    return f"\nATTENZIONE: {detto}. Sistemalo prima di andare avanti."


def manca(stato: dict) -> str:
    """Sta per rispondere, e le altre pagine si fermano."""
    if stato.get("sorelle_volte", 0) >= VOLTE or not (detto := adesso(stato)):
        return ""
    stato["sorelle_volte"] = stato.get("sorelle_volte", 0) + 1
    return f"Il lavoro non è finito: {detto}. Correggilo adesso, poi racconta tutto quello che hai fatto. La risposta di prima l'utente non l'ha vista, e di questo controllo non parlare."


async def leggi_le_altre(stato: dict, elenca, leggi) -> None:
    """Le pagine del sito, una volta sola e solo se uno script cambiato cerca qualcosa di nuovo."""
    from . import nomi_nel_sito
    if "pagine_sorelle" in stato or not script_cambiati(stato):
        return
    stato["pagine_sorelle"] = {}
    da_vedere, trovate = [""], []
    for _ in range(nomi_nel_sito.CARTELLE):
        if not da_vedere:
            break
        qui = da_vedere.pop(0)
        file, sotto = nomi_nel_sito.voci(await elenca(qui)) or ([], [])
        trovate += [f"{qui}/{f}".lstrip("/") for f in file if f.lower().endswith((".html", ".htm"))]
        da_vedere += [c for s in sotto if not nomi_nel_sito._DA_SALTARE.search(c := f"{qui}/{s}".strip("/")) and c.count("/") < 3]
    if 1 < len(trovate) <= PAGINE:
        stato["pagine_sorelle"] = {p: t for p in trovate if (t := await leggi(p))}
