"""I campi data e ora dei programmi di Linux (25/12/2026): quelli di Qt, i numeri con le freccine (ore, minuti, quantita') e i calendari di GTK e di Qt.

Qui un campo data non e' una cosa sola, e ogni famiglia di programmi ha il suo modo (visto con GTK 3 e 4, Qt 5 e 6, sullo schermo di sempre e su Wayland):
- quello di Qt («24/12/2026 09:05») si presenta come un numero che va da zero a zero, con la data scritta dentro. Si riscrive tutto insieme, nello stesso formato. Una scritta che
  il programma non accetta pero' resta li' lo stesso, e sembra presa: la data vera torna fuori quando il cursore passa in un'altra parte, e solo allora si rilegge;
- le ore e i minuti di GTK sono numeri: le lettere battute il programma le vede quando si esce dal campo, il numero messo da dentro subito;
- i calendari si sfogliano coi loro pulsanti, o coi loro tasti, e il giorno si clicca: in un altro modo non lo lasciano scegliere. Quello di GTK 4 non dice che giorno e' scelto, e
  quello di GTK 3 non dice niente: si guardano nella loro immagine, come fa una persona.
"""
from __future__ import annotations

import collections
import datetime
import functools
import os
import re
import subprocess
import time

from . import campi_data, date_campo, linux_voci as V

_NUMERO, _CALENDARIO, _PAGINA = 52, 5, 95
_ANNO = re.compile(r"(\d{4})\s*[年년]?")
_MESE_IN_CIFRE = re.compile(r"(\d{1,2})\s*[月월]")


# ------------------------------------------------------------------ riconoscerli, mentre si legge una finestra

def segna(voci: list[dict], f: dict, davanti: bool) -> list[dict]:
    """Le voci di una finestra (linux_voci.interroga) coi loro campi data: che cosa vogliono, e come ci si scrive. Un calendario diventa una voce sola, con la sua data: cinquanta
    numeri uno per uno non dicono a nessuno che cosa farne. «davanti»: la finestra «f» si vede, e il mouse si puo' usare."""
    numeri = [v for v in voci if v["ruolo"] == _NUMERO and not _in_una_pagina(v)]
    r = V._chiedi([V._prop(v["chi"], "Value", n) for v in numeri for n in ("MinimumValue", "MaximumValue", "CurrentValue")])
    for i, v in enumerate(numeri):
        _segna_numero(v, *(V._valore(x) for x in r[i * 3:i * 3 + 3]))
    for v in voci:
        if v["ruolo"] == _CALENDARIO:
            _segna_calendario(v, {"che": "gtk3", "chi": v["chi"], "finestra": f["numero"], "z": v["zona"], "davanti": davanti}, _nell_immagine(v["zona"]) if davanti else None)
    return _calendari(voci, f, davanti)


def _in_una_pagina(v: dict) -> bool:
    p = v.get("padre")
    while p is not None and p.get("ruolo") != _PAGINA:
        p = p.get("padre")
    return p is not None


def _numero(testo) -> float | None:
    t = str(testo or "").strip().replace(",", ".")
    return float(t) if re.fullmatch(r"-?\d{1,12}(?:\.\d{1,6})?", t) else None


def _e_una_data(testo: str) -> bool:
    quali = [q for _i, q in campi_data._parti(testo)]
    return "h" in quali or sum(q in "amg?" for q in quali) >= 2


def _segna_numero(v: dict, da, a, adesso) -> None:
    scritto = v.get("valore") or ""
    if not all(isinstance(n, (int, float)) for n in (da, a, adesso)):
        return
    if da == a:
        if _e_una_data(scritto):
            v["data"], v["specie"] = {"che": "campo", "chi": v["chi"]}, campi_data._specie(scritto, 0)
    elif da < a and _numero(scritto) == adesso:   # se fa vedere altro («9:30», «12 euro») il numero non basta a capire che cosa vuole
        v["data"] = {"che": "numero", "chi": v["chi"], "da": da, "a": a}
        v["specie"] = f"da {da:g} a {a:g}" if max(abs(da), abs(a)) < 1e9 else "un numero"


def _segna_calendario(v: dict, d: dict, letto: dict | None) -> None:
    """«letto»: {"anno", "mese", "giorno" (None: non si sa, o e' in un altro mese), "giorni": dove sta ognuno}. Il centro della voce e' la sua testata: cliccato in mezzo sceglierebbe
    un giorno a caso."""
    x, y = campi_data.testata(v["zona"])
    v.update(tipo="Edit", x=x, y=y, specie="una data, calendario", data={**d, **(letto or {})}, valore="")
    if letto and letto.get("giorno"):
        v["valore"], v["legge"] = campi_data.come_si_legge(datetime.datetime(letto["anno"], letto["mese"], letto["giorno"]), "una data"), True
    elif letto:
        v["specie"] += f" aperto su {letto['mese']:02d}/{letto['anno']}"


def _dentro(v: dict, chi: dict) -> bool:
    p = v.get("padre")
    while p is not None and p is not chi:
        p = p.get("padre")
    return p is chi


def _calendari(voci: list[dict], f: dict, davanti: bool) -> list[dict]:
    per_padre = collections.defaultdict(list)
    for v in voci:
        if v["tipo"] in ("Text", "DataItem") and v.get("padre") and re.fullmatch(r"\d{1,2}", v["nome"]):
            per_padre[id(v["padre"])].append(v)
    for giorni in per_padre.values():
        griglia = giorni[0]["padre"]
        tutto = griglia.get("padre")
        if len(giorni) < 42 or tutto is None:
            continue
        suoi = [v for v in voci if _dentro(v, tutto)]
        testa = sorted((v for v in suoi if not _dentro(v, griglia)), key=lambda v: v["via"])
        mese, anno = next((m for v in testa if (m := _mese(v["nome"]))), 0), next((int(m[1]) for v in testa if (m := _ANNO.fullmatch(v["nome"]))), 0)
        fila = _in_fila(giorni, mese, anno)
        pulsanti = [v["chi"] for v in testa if v["tipo"] == "Button" and not _mese(v["nome"]) and not _ANNO.fullmatch(v["nome"])]
        if not fila or len(pulsanti) not in (2, 4):
            continue
        zone = [v["zona"] for v in suoi]
        zona = (min(z[0] for z in zone), min(z[1] for z in zone), max(z[2] for z in zone), max(z[3] for z in zone))
        if len(pulsanti) == 4:   # GTK 4: mese prima, mese dopo, anno prima, anno dopo
            scelto = _colorato(zona, [v["zona"] for v in fila]) if davanti else None
        else:                    # Qt: mese prima, mese dopo. Sfoglia soltanto: la data cambia quando si clicca un giorno
            scelto = next((i for i, v in enumerate(fila) if V._ha(v["stati"], V._SCELTO)), None)
        c = {"chi": tutto["chi"], "ruolo": tutto["ruolo"], "nome": "", "via": tutto["via"], "padre": tutto.get("padre"), "su": tutto.get("su", False), "zona": zona,
             "stati": tutto["stati"] | max((v["stati"] & 1 << V._CURSORE for v in suoi), default=0)}
        _segna_calendario(c, {"che": "gtk4" if len(pulsanti) == 4 else "qt", "chi": tutto["chi"], "finestra": f["numero"], "z": zona, "davanti": davanti, "pulsanti": pulsanti},
                          {"anno": anno, "mese": mese, "giorno": scelto + 1 if scelto is not None else None, "giorni": [(v["x"], v["y"]) for v in fila]})
        voci = [v for v in voci if not _dentro(v, tutto) and v is not tutto] + [c]
    return voci


def _mese(nome: str) -> int:
    m = _MESE_IN_CIFRE.fullmatch(nome)
    return int(m[1]) if m and int(m[1]) <= 12 else 0 if re.search(r"\d", nome) else date_campo._che_mese(date_campo._piano(nome))


def _quanti(anno: int, mese: int) -> int:
    return (datetime.date(anno + mese // 12, mese % 12 + 1, 1) - datetime.timedelta(1)).day


def _in_fila(celle: list[dict], mese: int, anno: int) -> list[dict]:
    """Le caselle dei giorni di quel mese, dal primo all'ultimo, senza quelle del mese prima e di quello dopo, e senza i numeri delle settimane. [] = non e' un calendario."""
    if not mese or not 1 <= anno < 9999:
        return []
    quanti, colonne = _quanti(anno, mese), sorted({v["zona"][0] for v in celle})
    for sue in (celle, [v for v in celle if v["zona"][0] != colonne[0]], [v for v in celle if v["zona"][0] != colonne[-1]]):
        for verso in (1, -1):   # dove si legge da destra a sinistra il primo giorno sta a destra
            fila = sorted(sue, key=lambda v: (v["zona"][1], verso * v["zona"][0]))
            for i in range(8):
                if [int(v["nome"]) for v in fila[i:i + quanti]] == list(range(1, quanti + 1)):
                    return fila[i:i + quanti]
    return []


# ------------------------------------------------------------------ guardarli nell'immagine

def _colorato(zona: tuple, celle: list[tuple], img=None) -> int | None:
    """Quale di queste caselle ha uno sfondo suo: e' il giorno scelto. None = non si vede."""
    from . import foto
    try:
        img = (img or foto.prendi(zona[0], zona[1], zona[2] - zona[0], zona[3] - zona[1])).convert("RGB")
    except Exception:  # noqa: BLE001 - lo schermo non si lascia fotografare
        return None
    k, colori = img.width / max(1, zona[2] - zona[0]), []
    for a, b, c, d in celle:
        largo, alto = (c - a) * 0.12, (d - b) * 0.12
        suo = img.crop((round((a + largo - zona[0]) * k), round((b + alto - zona[1]) * k), round((c - largo - zona[0]) * k), round((d - alto - zona[1]) * k)))
        conto = suo.getcolors(suo.width * suo.height + 1) if suo.width > 0 and suo.height > 0 else None
        if not conto:
            return None
        colori.append(max(conto)[1])
    sfondo = collections.Counter(colori).most_common(1)[0][0]
    lontani = [sum(abs(x - y) for x, y in zip(colore, sfondo)) for colore in colori]
    diversi = [i for i, quanto in enumerate(lontani) if quanto > 60]
    return diversi[0] if len(diversi) == 1 else None


_GUARDATI: dict = {}   # l'immagine di un calendario di GTK 3 -> che cosa dice: finche' non cambia non si rilegge


def _nell_immagine(zona: tuple) -> dict | None:
    """Il calendario di GTK 3, letto come lo leggerebbe una persona: mese e anno in alto, poi i numeri. None = non si legge."""
    from . import foto
    try:
        img = foto.prendi(zona[0], zona[1], zona[2] - zona[0], zona[3] - zona[1])
        chiave = (zona, img.size, hash(img.tobytes()))
        if chiave not in _GUARDATI:
            if len(_GUARDATI) > 12:
                _GUARDATI.clear()
            _GUARDATI[chiave] = _capito(img, zona)
        return _GUARDATI[chiave]
    except Exception:  # noqa: BLE001 - senza foto, o senza lettore di scritte
        return None


def _capito(img, zona: tuple) -> dict | None:
    from . import linux
    k = img.width / max(1, zona[2] - zona[0])
    parole = [p for riga in linux.parole(img.convert("L").tobytes(), img.width, img.height) for p in riga]
    testa = [str(p[0]).strip("<>|‹›«» ") for p in parole if p[2] < img.height * 0.2]
    mese, anno = next((m for t in testa if (m := _mese(t))), 0), next((int(m[1]) for t in testa if (m := _ANNO.fullmatch(t))), 0)
    if not mese or not anno:
        return None
    letti = [(int(t), x + w / 2, y + h / 2) for t, x, y, w, h in parole if y > img.height * 0.22 and re.fullmatch(r"\d{1,2}", str(t)) and 1 <= int(t) <= 31]
    quanti, primo = _quanti(anno, mese), datetime.date(anno, mese, 1).weekday()
    migliore = None
    for comincia in (0, 6, 5):   # la settimana comincia di lunedi', di domenica o di sabato
        salto = (primo - comincia) % 7
        dove = _griglia([(divmod(salto + n - 1, 7), x, y) for n, x, y in letti if 42 - salto - quanti < n <= quanti], img.width)
        if dove and (migliore is None or dove[0] > migliore[0]):
            migliore = (*dove, salto)
    if not migliore:
        return None
    _bene, x0, largo, y0, alto, salto = migliore
    centri = [(x0 + largo * c, y0 + alto * r) for r, c in (divmod(salto + n, 7) for n in range(quanti))]
    zone = [(x - largo * 0.45, y - alto * 0.45, x + largo * 0.45, y + alto * 0.45) for x, y in centri]
    scelto = _colorato((0, 0, img.width, img.height), zone, img)
    return {"anno": anno, "mese": mese, "giorno": scelto + 1 if scelto is not None else None,
            "giorni": [(round(zona[0] + x / k), round(zona[1] + y / k)) for x, y in centri]}


def _mediana(numeri: list[float]) -> float:
    return sorted(numeri)[len(numeri) // 2]


def _griglia(punti: list[tuple], largo_tutto: int) -> tuple | None:
    """Da qualche numero letto al suo posto, dove stanno tutti: (quanti tornano, x della prima colonna, quanto e' larga, y della prima riga, quanto e' alta). Il lettore ogni tanto
    sbaglia un numero: contano le distanze di mezzo, e almeno tre su quattro devono tornare. Le sette colonne devono starci: contando i giorni dal giorno sbagliato della settimana
    tornano quasi tutti lo stesso, ma una colonna cade fuori (marzo 2026, che comincia di domenica)."""
    x = [(b[1] - a[1]) / (b[0][1] - a[0][1]) for i, a in enumerate(punti) for b in punti[i + 1:] if a[0][1] != b[0][1]]
    y = [(b[2] - a[2]) / (b[0][0] - a[0][0]) for i, a in enumerate(punti) for b in punti[i + 1:] if a[0][0] != b[0][0]]
    if len(punti) < 5 or not x or not y:
        return None
    largo, alto = _mediana(x), _mediana(y)
    if abs(largo) < 8 or alto < 8:
        return None
    x0, y0 = _mediana([p[1] - largo * p[0][1] for p in punti]), _mediana([p[2] - alto * p[0][0] for p in punti])
    bene = sum(abs(p[1] - x0 - largo * p[0][1]) < abs(largo) * 0.3 and abs(p[2] - y0 - alto * p[0][0]) < alto * 0.3 for p in punti)
    ci_sta = all(0 < x < largo_tutto for x in (x0, x0 + 6 * largo))
    return (bene, x0, largo, y0, alto) if ci_sta and bene >= max(5, len(punti) * 0.75) else None


# ------------------------------------------------------------------ scriverci

def scrivi(e: dict, testo: str) -> str:
    """Mette quella data, quell'ora o quel numero e rilegge. ValueError = non si puo', col perche'."""
    d, nome = e["data"], e.get("n") or "data"
    if "spento" in str(e.get("s") or "").split(", "):
        raise ValueError(campi_data.spento(nome))
    if d["che"] == "numero":
        return _metti_numero(d, testo, nome)
    return _riscrivi(d["chi"], testo, nome) if d["che"] == "campo" else _scegli(d, testo, nome)


def _metti_numero(d: dict, testo: str, nome: str) -> str:
    voluto = _numero(testo)
    if voluto is None or not d["da"] <= voluto <= d["a"]:
        limiti = f" da {d['da']:g} a {d['a']:g}" if max(abs(d["da"]), abs(d["a"])) < 1e9 else ""
        raise ValueError(f"«{nome}» vuole un numero{limiti}: «{str(testo)[:40]}» non va bene. Non ho scritto niente.")
    V._chiedi([(*d["chi"], V._PROP, "Set", "ssv", (V._I + "Value", "CurrentValue", ("d", voluto)))])
    fine = time.monotonic() + 0.6
    while (adesso := V._valore(V._chiedi([V._prop(d["chi"], "Value", "CurrentValue")])[0])) is None or abs(adesso - voluto) > 1e-6:
        if time.monotonic() >= fine:
            raise ValueError(f"«{nome}» non ha preso {voluto:g}: " + (f"adesso dice «{adesso:g}»." if adesso is not None else "non risponde. Riguardalo con pc_elementi."))
        time.sleep(0.04)
    return f"Messo «{adesso:g}» in «{nome}»"


def _testo(chi: tuple) -> str:
    """Che data ha davvero un campo di Qt: il cursore passa dalla prima all'ultima parte, e se quello che c'e' scritto non andava bene torna la data vera."""
    quanti = V._valore(V._chiedi([V._prop(chi, "Text", "CharacterCount")])[0])
    r = V._chiedi([*((*chi, V._I + "Text", "SetCaretOffset", "i", (posto,)) for posto in (0, quanti if isinstance(quanti, int) else 0)),
                   (*chi, V._I + "Text", "GetText", "ii", (0, 80))])[-1]
    return V._pulito(r[0]) if r else ""


def _scritto(chi: tuple, testo: str) -> str:
    """Lo scrive e dice che data ha il campo adesso."""
    V._chiedi([(*chi, V._I + "EditableText", "SetTextContents", "s", (testo,))])
    return _testo(chi)


@functools.lru_cache(maxsize=1)
def _nomi() -> list[list[str]]:
    """I mesi e i giorni della settimana, corti e lunghi, nella lingua di questo computer e in inglese."""
    from .linux_programmi import ambiente
    fuori: list[list[str]] = []
    for lingua in ({}, {"LC_ALL": "C"}):
        try:
            r = subprocess.run(["locale", "abmon", "mon", "abday", "day"], capture_output=True, text=True, timeout=3, stdin=subprocess.DEVNULL, env={**ambiente(), **lingua})
            fuori += [riga.split(";") for riga in r.stdout.splitlines() if riga.count(";") in (6, 11)]
        except (OSError, subprocess.SubprocessError, ValueError):
            pass
    return fuori


def _altro_nome(era: str, quale: int, nuovo: int, quanti: int) -> list[str]:
    """«Dec», che e' il nome numero 11 di dodici, col nome numero «nuovo»: i modi in cui il programma potrebbe scriverlo, il piu' probabile per primo."""
    nudo, fuori = era.rstrip(".").lower(), []
    suoi = [n for n in _nomi() if len(n) == quanti and n[quale].rstrip(".").lower()[:3] == nudo[:3]]
    for n in sorted(suoi, key=lambda n: n[quale].rstrip(".").lower() != nudo):
        intero = n[nuovo].rstrip(".")
        fuori += [intero] if len(nudo) > 5 or n[quale].rstrip(".").lower() == nudo else [intero, intero[:4], intero[:3]]
    fuori = [x.upper() if era.isupper() else x.lower() if era.islower() else x[:1].upper() + x[1:] for x in fuori]
    return list(dict.fromkeys(y for x in fuori for y in ((x + ".", x) if era.endswith(".") else (x, x + "."))))


_META = {"am": "pm", "vorm": "nachm", "πμ": "μμ", "上午": "下午", "午前": "午後", "오전": "오후", "ص": "م"}
_META.update({b: a for a, b in list(_META.items())})


def _scritte(era: str, parti: list, voluti: dict):
    """La stessa scritta con dentro i valori voluti, formato e tutto. Piu' d'una se c'e' un mese a parole, e il programma lo potrebbe scrivere in piu' modi."""
    chi, pezzi, prima = dict(parti), campi_data._pezzi(era), campi_data._valori(era, parti)
    tutti = {**prima, **voluti}
    mesi, sere, settimana = [""], "", {}
    for i, p in enumerate(pezzi):
        if chi.get(i) == "m" and not p.isdigit():
            mesi = [p] if tutti["m"] == prima["m"] else _altro_nome(p, prima["m"] - 1, tutti["m"] - 1, 12)
        elif chi.get(i) == "p":
            nudo = p.rstrip(".").lower()
            altra = p if (prima["h"] < 12) == (tutti["h"] < 12) else _META.get(nudo, p)
            sere = altra.upper() if p.isupper() else altra
        elif i not in chi and not p.isdigit() and {"a", "m", "g"} <= prima.keys() and (g := date_campo._data(*(prima[q] + (2000 if q == "a" and prima[q] < 100 else 0) for q in "amg"))):
            suoi = _altro_nome(p, g.isoweekday() % 7, datetime.date(tutti["a"] + (2000 if tutti["a"] < 100 else 0), tutti["m"], tutti["g"]).isoweekday() % 7, 7)
            settimana[i] = suoi[0] if suoi else p   # «gio 24 dic»: anche il nome del giorno deve tornare
    for mese in mesi:
        posto = iter(range(len(pezzi)))

        def nuovo(m, posto=posto, mese=mese) -> str:
            i = next(posto)
            q = chi.get(i)
            if q == "p":
                return sere
            if not m[0].isdigit():
                return mese if q == "m" else settimana.get(i, m[0])
            if q not in tutti:
                return m[0]
            n = tutti[q] % 12 or 12 if q == "h" and "p" in chi.values() else tutti[q]
            return f"{n:04d}" if q == "a" and len(m[0]) > 2 else f"{n % 100:02d}" if len(m[0]) > 1 or q == "a" else str(n)
        yield re.sub(r"\d+|[^\W\d_]+\.?", nuovo, era)


def _provato(chi: tuple, era: str, parti: list, valori: dict) -> bool:
    """Il campo accetta quella data scritta in quell'ordine, cosi' com'e'?"""
    voluta = next(_scritte(era, parti, valori))
    return any(_scritto(chi, voluta) == voluta for _ in range(2))   # Qt 5 la prima volta puo' tenere un pezzo della data di prima


def _in_ordine(chi: tuple, era: str, parti: list, giorno: datetime.date | None, nome: str) -> list:
    """Che cos'e' ogni numero di «05/06/2026», o di «24/12/26», chiesto al campo: il 25 lo accetta solo dove va il giorno, e il 45 solo dove va l'anno. Indovinare no: scambiati giorno e mese,
    la data sbagliata sembrerebbe giusta."""
    dubbie = [i for i, q in parti if q == "?"]
    con = lambda nomi: [(i, dict(zip(dubbie, nomi)).get(i, q)) for i, q in parti]  # noqa: E731
    if not dubbie or giorno is None:
        return parti
    if len(dubbie) == 1:
        return con("m" if any(q == "g" for _i, q in parti) else "g")
    if len(dubbie) == 2:
        if giorno.day == giorno.month:
            return con("gm")
        anno = campi_data._valori(era, parti).get("a", giorno.year)
        quella = [{"g": giorno.day, "m": giorno.month, "a": giorno.year}] if giorno.day > 12 else []
        prove = [(nomi, valori) for valori in (*quella, *({"g": 25, "m": 12, "a": a} for a in (anno, anno + 1, anno - 1))) for nomi in ("gm", "mg")]
    else:
        prove = [(nomi, {"g": 25, "m": 12, "a": a}) for a in (45, 60) for nomi in ("gma", "mga", "amg")]
    for nomi, valori in prove:
        if _provato(chi, era, con(nomi), valori):
            return con(nomi)
    _scritto(chi, era)
    raise ValueError(f"in «{nome}» c'e' scritto «{era}», e non si capisce quale numero e' il giorno e quale il mese: non ho cambiato niente. Clicca nel campo sul numero da cambiare e usa i "
                     "tasti su e giu', guardando che cosa cambia.")


def _riscrivi(chi: tuple, testo: str, nome: str, oggi: datetime.date | None = None) -> str:
    era = _testo(chi)
    giorno, ora, nota = campi_data.chiesto(testo, campi_data._specie(era, 0), nome, oggi)
    voluti = {**({"a": giorno.year, "m": giorno.month, "g": giorno.day} if giorno else {}), **({"h": int(ora[:2]), "n": int(ora[3:]), "s": 0} if ora else {})}
    parti = _in_ordine(chi, era, campi_data._parti(era), giorno, nome)
    adesso = era
    for scritta in _scritte(era, parti, voluti):
        for _ in range(2):   # come in _provato
            adesso = _scritto(chi, scritta)
            if not campi_data._diverse(adesso, voluti, parti) and {q for _i, q in parti if q in "amghn"} <= campi_data._valori(adesso, parti).keys():
                if giorno and not 2000 <= giorno.year < 2100 and str(giorno.year) not in adesso:
                    nota += f" (dell'anno si vedono solo le ultime due cifre: guarda nel programma che sia il {giorno.year})"
                return f"Messo «{adesso}» in «{nome}»{nota}"
    torna = _scritto(chi, era)   # non resta li' una data che nessuno ha chiesto
    raise ValueError(campi_data.non_preso(nome, giorno, ora, adesso, torna))


# ------------------------------------------------------------------ i calendari

_DA_DIETRO = ("«{nome}» e' un calendario: il giorno si sceglie solo cliccandolo, e per farlo serve la finestra davanti. Portala davanti con pc_finestre (porta_davanti), poi usa "
              "pc_scrivi_testo con quel nome.")


def _finestra_di(d: dict) -> dict | None:
    from . import linux
    tutte = linux.finestre()
    return tutte[0] if tutte and tutte[0]["numero"] == d["finestra"] else None


def _di_nuovo(d: dict) -> dict | None:
    """Quel calendario com'e' adesso. None = non si vede piu', o non si legge."""
    f = _finestra_di(d)
    if f is None:
        return None
    letti = (V.interroga(f, davanti=True, solo=d["chi"]) or {}).get("elementi") or []
    return next((e["data"] for e in letti if (e.get("data") or {}).get("chi") == d["chi"] and e["data"].get("mese")), None)


def _sfoglia(d: dict, mesi: int) -> None:
    """Di tanti mesi avanti, o indietro."""
    from . import linux, mano
    if d["che"] == "gtk3":   # coi suoi tasti: ctrl e una freccia, di lato i mesi e in verticale gli anni
        V._chiedi([(*d["chi"], V._I + "Component", "GrabFocus", "", ())])
        for tasto, volte in (("down" if mesi > 0 else "up", abs(mesi) // 12), ("right" if mesi > 0 else "left", abs(mesi) % 12)):
            for _ in range(volte):
                linux.Mano().hotkey("ctrl", tasto)
                mano.mio()
        return
    preme = lambda quali: V._chiedi([(*chi, V._I + "Action", "DoAction", "i", (0,)) for chi in quali], 5.0)  # noqa: E731
    if d["che"] == "qt":
        preme([d["pulsanti"][1 if mesi > 0 else 0]] * abs(mesi))
    else:   # GTK 4: un pulsante premuto da dentro resta giu' un quarto di secondo, e intanto non sente. I mesi e gli anni insieme, per la strada piu' corta
        anni = round(mesi / 12)
        mesi -= anni * 12
        for i in range(max(abs(anni), abs(mesi))):
            if i:
                time.sleep(0.29)
            preme([d["pulsanti"][3 if anni > 0 else 2]] * (i < abs(anni)) + [d["pulsanti"][1 if mesi > 0 else 0]] * (i < abs(mesi)))
    mano.mio()


def _porta_a(d: dict, giorno: datetime.date) -> dict | None:
    """Sfoglia fino a quel mese e clicca il giorno; ritorna com'e' il calendario dopo."""
    from . import linux, mano
    for _ in range(3):
        mesi = (giorno.year - d["anno"]) * 12 + giorno.month - d["mese"]
        if not mesi:
            break
        _sfoglia(d, mesi)
        fine = time.monotonic() + 1.0   # GTK 4 fa scorrere il nome del mese: per un attimo ci sono tutti e due
        while (letto := _di_nuovo(d)) is None or (letto["anno"], letto["mese"]) != (giorno.year, giorno.month):
            if time.monotonic() >= fine:
                break
            time.sleep(0.08)
        if letto is None or (letto["anno"], letto["mese"]) == (d["anno"], d["mese"]):
            return letto   # non si muove: oltre non si va
        d = _di_nuovo(d) or letto if d["che"] == "gtk4" else letto   # cambiando mentre lo si leggeva, i giorni potevano essere ancora quelli del mese prima
    if (d["anno"], d["mese"]) != (giorno.year, giorno.month):
        return d
    if d.get("giorno") != giorno.day:
        x, y = d["giorni"][giorno.day - 1]
        if not mano.vai(x, y, 0.2):
            raise ValueError("l'utente ha preso il mouse mentre sceglievo il giorno nel calendario: guarda com'e' adesso con pc_elementi, e riprova.")
        linux.Mano().click(x, y)
        mano.mio()
        fine = time.monotonic() + 0.8
        while (d := _di_nuovo(d) or d).get("giorno") != giorno.day and time.monotonic() < fine:
            time.sleep(0.06)
        d = _di_nuovo(d) or d if d["che"] == "gtk4" else d
    return d


def _scegli(d: dict, testo: str, nome: str, oggi: datetime.date | None = None) -> str:
    giorno, _ora, nota = campi_data.chiesto(testo, "una data", nome, oggi)
    if not d["davanti"] or _finestra_di(d) is None:
        raise ValueError(_DA_DIETRO.format(nome=nome))
    d = _di_nuovo(d)
    if d is None:
        raise ValueError(f"il calendario «{nome}» non si lascia leggere (mese, anno e giorni): guardalo con pc_guarda_schermo, sfoglialo con le sue frecce e clicca il giorno.")
    era = datetime.date(d["anno"], d["mese"], d["giorno"]) if d.get("giorno") else None
    dopo = _porta_a(d, giorno)
    if dopo and (dopo["anno"], dopo["mese"], dopo.get("giorno")) == (giorno.year, giorno.month, giorno.day):
        return f"Messo «{campi_data.come_si_legge(datetime.datetime(giorno.year, giorno.month, giorno.day), 'una data')}» in «{nome}»{nota}"
    leggi = lambda x: campi_data.come_si_legge(datetime.datetime(x["anno"], x["mese"], x["giorno"]), "una data") if x and x.get("giorno") else f"{x['mese']:02d}/{x['anno']}" if x else "?"  # noqa: E731
    fermo_a, torna = leggi(dopo), _porta_a(dopo, era) if dopo and era else dopo
    raise ValueError(campi_data.non_preso(nome, giorno, None, fermo_a, leggi(torna)))


# ------------------------------------------------------------------ quello che serve a campi_data

def sotto_il_cursore() -> dict | None:
    """Il campo data dove sta il cursore, se ce n'e' uno: le lettere battute li' dentro finirebbero in mezzo alla data di prima."""
    from . import linux
    try:
        _sua, v = V._col_cursore(linux._quella_davanti())
        if v is None or v["ruolo"] != _NUMERO or _in_una_pagina(v):
            return None
        v["tipo"], v["valore"] = "Edit", ""
        V._dettagli([v])
        v.pop("data", None)
        _segna_numero(v, *(V._valore(x) for x in V._chiedi([V._prop(v["chi"], "Value", n) for n in ("MinimumValue", "MaximumValue", "CurrentValue")])))
        return v["data"] if (v.get("data") or {}).get("che") == "campo" else None
    except Exception:  # noqa: BLE001 - non si sa: si batte come sempre
        return None


def prima_il_mese() -> bool:
    """Come scrive le date questo computer: negli Stati Uniti (e in pochi altri posti) prima il mese."""
    lingua = os.environ.get("LC_ALL") or os.environ.get("LC_TIME") or os.environ.get("LANG") or ""
    return lingua.split(".")[0] in ("en_US", "en_PH", "es_PA", "es_PR", "en_PR", "sw_KE")
