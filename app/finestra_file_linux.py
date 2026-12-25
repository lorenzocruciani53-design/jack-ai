"""Le finestre «Apri» e «Salva con nome» di Linux (25/12/2026). Le chiama finestra_file, che ha le parti uguali per tutti.

Ogni famiglia di programmi ha la sua, e si riconoscono da come sono fatte, non dal titolo: vale in ogni lingua.
- GTK 3, e il suo portale: una «scelta di un file», con la cartella nella fila di pulsanti in alto;
- GTK 4, e il portale di GNOME: un dialogo col riquadro dei file, che ha comandi tutti suoi («item.visit»);
- Qt: un dialogo con una tendina che si chiama come la cartella («/home/marta/Documenti»), o che ha lei per valore;
- KDE, nei suoi programmi, in quelli Qt e nel suo portale: le cartelle stanno in una fila di pulsanti, e accanto, nascosta, c'e' la casella dove si potrebbe scrivere la strada.
In tutte, al posto del nome, si puo' scrivere il percorso intero. Per aprire un file quelle di GTK il campo non ce l'hanno: lo fanno comparire «Show location» (GTK 3) o ctrl+L (GTK 4),
e finche' non c'e' Jack ne vede uno lo stesso, che si chiama «Nome file»."""
from __future__ import annotations

import re
import time
from pathlib import Path

from . import linux_voci as V

_DOMANDA, _DIALOGO, _SCELTA, _FINESTRA, _DIVISO, _TENDINA = 2, 16, 19, 23, 53, 11
_ELENCHI = (31, 34, 48, 55, 65, 66, 98)   # dentro ci sono i file, uno per uno
_PULSANTI, _SCRITTE, _ICONA = (43, 129), (29, 116, 61, 73, 81, 83), 26


def _tutti(genitori: list[tuple]) -> list[list[tuple]]:
    """I figli di ognuno."""
    r = V._chiedi([(*g, V._I + "Accessible", "GetChildren", "", ()) for g in genitori])
    return [[tuple(f) for f in (x[0] if x else [])[:80] if f[1] != "/org/a11y/atspi/null"] for x in r]


def _pezzi(chi: tuple, secondi: float = 1.0) -> list[dict]:
    """Quello che si vede nella finestra, senza scendere negli elenchi dei file: {"chi", "nome", "ruolo", "stati", "padre"}."""
    piano, fuori, fine = [{"chi": chi, "padre": None}], [], time.monotonic() + secondi
    while piano and len(fuori) < 600 and time.monotonic() < fine:
        r = V._chiedi([d for v in piano for d in (V._prop(v["chi"], "Accessible", "Name"), (*v["chi"], V._I + "Accessible", "GetRole", "", ()),
                                                  (*v["chi"], V._I + "Accessible", "GetState", "", ()))])
        for i, v in enumerate(piano):
            v.update(nome=V._pulito(V._valore(r[i * 3])), ruolo=int(r[i * 3 + 1][0]) if r[i * 3 + 1] else 0, stati=V._stati(r[i * 3 + 2]))
        vivi = [v for v in piano if v["ruolo"] and (v["padre"] is None or V._ha(v["stati"], V._SI_VEDE))]
        fuori += vivi
        padri = [v for v in vivi if v["ruolo"] not in _ELENCHI]
        piano = [{"chi": f, "padre": v} for v, figli in zip(padri, _tutti([v["chi"] for v in padri])) for f in figli]
    return fuori


def _sopra(v: dict):
    """Chi lo contiene, dal piu' vicino."""
    while (v := v.get("padre")) is not None:
        yield v


def _dentro_a(v: dict, chi: dict | None) -> bool:
    return chi is not None and any(p is chi for p in _sopra(v))


def _riquadro(sua: dict, voci: list[dict]) -> tuple[str, dict | None]:
    """(di che famiglia e', il pezzo con le cartelle e i file). "" = non e' una di quelle finestre."""
    scelte = [v for v in voci if v["ruolo"] == _SCELTA]
    if scelte or sua["ruolo"] == _SCELTA:
        return "gtk3", next((v for v in scelte if v["padre"] is not None), None)
    if sua["ruolo"] != _DIALOGO:
        return "", None
    if (nome := _campo_kde(voci)) and (strada := _strada_kde(voci, nome["padre"]["chi"])):
        return "kde", strada
    campi = [v for v in voci if v["ruolo"] in (61, 79) and V._ha(v["stati"], V._SI_SCRIVE)]
    if campi and any(_strada_qt(v) for v in voci):
        return "qt", None
    alti = [v for v in voci if v["ruolo"] in (39, 20, 99) and sum(1 for _ in _sopra(v)) <= 7][:24]
    for v, r in zip(alti, V._chiedi([(*v["chi"], V._I + "Action", "GetActions", "", ()) for v in alti])):
        if any(str(a[0]) == "item.visit" for a in (r[0] if r else [])):
            return "gtk4", v
    return "", None


def _strada_qt(v: dict) -> str:
    """La cartella che dice questa tendina; "" = parla d'altro. Se l'elenco le ha gia' dato il nome che ha accanto («Cerca in»), la cartella e' il valore."""
    return next((t for t in (v["nome"], v.get("valore") or "") if t.startswith("/")), "") if v["ruolo"] == _TENDINA else ""


def _campo_kde(voci: list[dict]) -> dict | None:
    """Il campo del nome di KDE: sta dentro una tendina dove si puo' scrivere. Dopo c'e' il tipo di file, che e' fatto uguale, e la strada, quando la si vede, sta piu' in fondo."""
    return next((v for v in voci if v["ruolo"] == 61 and V._ha(v["stati"], V._SI_SCRIVE) and (p := v["padre"]) and p["ruolo"] == _TENDINA and V._ha(p["stati"], V._SI_SCRIVE)), None)


_INDIRIZZO = re.compile(r"/|[a-z][a-z0-9+.-]{0,30}:/")


def _strada_kde(voci: list[dict], nome: tuple) -> dict | None:
    """La casella con la strada della cartella: quasi sempre nascosta, insieme ai pulsanti delle cartelle. Non quella del nome, che col percorso intero scritto dentro le somiglia."""
    padri = list({v["padre"]["chi"]: v["padre"] for v in voci if v["ruolo"] in (7, 43) and v["padre"] and v["padre"]["ruolo"] != 63}.values())[:16]
    figli = [f for tutti in _tutti([p["chi"] for p in padri]) for f in tutti]
    r = V._chiedi([(*f, V._I + "Accessible", "GetRole", "", ()) for f in figli])
    tendine = [f for f, x in zip(figli, r) if x and int(x[0]) == _TENDINA and f != nome]
    r = V._chiedi([d for f in tendine for d in (V._prop(f, "Accessible", "Name"), (*f, V._I + "Accessible", "GetState", "", ()))])
    return next(({"chi": f, "nome": n} for i, f in enumerate(tendine) if _INDIRIZZO.match(n := V._pulito(V._valore(r[i * 2]))) and V._ha(V._stati(r[i * 2 + 1]), V._SI_SCRIVE)), None)


def _nella_parte_divisa(v: dict, che: str) -> bool:
    """Sta fra le cartelle e i file: e' la casella della strada o quella della ricerca, non quella del nome."""
    su = list(_sopra(v))
    if che == "gtk3":
        return any(p["ruolo"] == _DIVISO for p in su)
    r = V._chiedi([(*p["chi"], V._I + "Accessible", "GetInterfaces", "", ()) for p in su])   # GTK 4 non dice «diviso», ma si sposta come un cursore
    return any(x and V._I + "Value" in x[0] for x in r)


def _nomi(pulsanti: list[tuple]) -> list[str]:
    """Come si chiamano; quelli di GTK 4 il nome ce l'hanno nella scritta che hanno dentro."""
    detti = [V._pulito(V._valore(r)) for r in V._chiedi([V._prop(p, "Accessible", "Name") for p in pulsanti])]
    muti = {p: [p] for p, n in zip(pulsanti, detti) if not n}
    trovati: dict = {}
    for _ in range(3):
        coda = [(p, f) for p, figli in zip(muti, _tutti([x[0] for x in muti.values()])) for f in figli if p not in trovati]
        for (p, _f), r in zip(coda, V._chiedi([V._prop(f, "Accessible", "Name") for _p, f in coda])):
            if n := V._pulito(V._valore(r)):
                trovati.setdefault(p, n)
        muti = {p: [f for q, f in coda if q == p] for p in muti if p not in trovati and any(q == p for q, _f in coda)}
        if not muti:
            break
    return [n or trovati.get(p, "") for p, n in zip(pulsanti, detti)]


def _strada(voci: list[dict], che: str) -> list[str]:
    """I nomi delle cartelle nella fila di pulsanti in alto, dalla prima a quella che si vede adesso."""
    for v in voci:
        if v["ruolo"] != V._TOGLIE or v["padre"] is None or not (V._ha(v["stati"], V._SPUNTATO) or V._ha(v["stati"], V._PREMUTO)):
            continue
        fila = _tutti([v["padre"]["chi"]])[0]   # anche quelli che non si vedono: «home» e il disco
        ruoli = [int(r[0]) if r else 0 for r in V._chiedi([(*f, V._I + "Accessible", "GetRole", "", ()) for f in fila])]
        if any(r not in (V._TOGLIE, *_PULSANTI) for r in ruoli):   # «cerca» accanto a «Salva»: non e' la fila delle cartelle
            continue
        cartelle = [f for f, r in zip(fila, ruoli) if r == V._TOGLIE]
        if che == "gtk3":
            cartelle.reverse()
        return _nomi(cartelle[:cartelle.index(v["chi"]) + 1])
    return []


def _percorso(nomi: list[str]) -> str:
    """Dai nomi della fila alla cartella vera; "" se non e' chiaro quale sia. Il primo e' il disco (nella lingua del computer), la cartella dell'utente o una delle sue."""
    from . import file_pc
    if not nomi or not all(nomi):
        return ""
    strade = [c.joinpath(*nomi[1:]) for c in (Path.home(), *file_pc.cartelle().values()) if c.name == nomi[0]]
    return next((v for s in (*strade, Path("/", *nomi), *([Path("/", *nomi[1:])] if len(nomi) > 1 else [])) if (v := _vera(s))), "")


def _vera(cartella) -> str:
    """La cartella che c'e' davvero, com'e' scritta sul disco (i Documenti possono essere un collegamento); "" = non c'e'."""
    try:
        return str(Path(cartella).resolve()) if Path(cartella).is_dir() else ""
    except (OSError, ValueError):
        return ""


def _zone(chi: list[tuple]) -> list[tuple]:
    return [r[0] if r else (0, 0, 0, 0) for r in V._chiedi([(*c, V._I + "Component", "GetExtents", "u", (1,)) for c in chi])]


def _testo(chi: tuple) -> str:
    quanti = V._valore(V._chiedi([V._prop(chi, "Text", "CharacterCount")])[0])
    r = V._chiedi([(*chi, V._I + "Text", "GetText", "ii", (0, min(quanti, 4000)))])[0] if isinstance(quanti, int) else None
    return str(r[0]) if r else ""


def dentro(numero: int, sua: dict, voci: list[dict]) -> dict | None:
    """Come finestra_file.guarda, da quello che si e' letto di quella finestra. None = non e' una di quelle."""
    from . import file_pc, finestra_file
    che, riquadro = _riquadro(sua, voci)
    if not che:
        return None
    campi, di_qt = [v for v in voci if v["ruolo"] in (61, 79) and V._ha(v["stati"], V._SI_SCRIVE)], che in ("qt", "kde")
    nomi = [_campo_kde(voci)] if che == "kde" else campi if di_qt else [v for v in campi if not _nella_parte_divisa(v, che)]
    # GTK 4 chiama «entry» (79) la casella della ricerca: li' un percorso si cercherebbe e basta.
    campo = next(iter(nomi or [v for v in campi if che == "gtk3" or v["ruolo"] == 61]), None)
    pulsanti = [v for v in voci if v["ruolo"] in _PULSANTI and v["nome"] and not _dentro_a(v, riquadro)]
    zone = {id(v): z for v, z in zip([*pulsanti, campo or {}], _zone([v["chi"] for v in pulsanti] + ([campo["chi"]] if campo else [])))}
    if di_qt:   # in alto ci sono «indietro», «avanti» e gli altri: quelli che contano stanno accanto al nome, o piu' giu'
        pulsanti = [v for v in pulsanti if zone[id(v)][1] >= zone[id(campo)][1] - 6 and not _dentro_a(v, campo)]
    no = next((v for v in pulsanti if finestra_file.INDIETRO.match(v["nome"])), None)
    altri = [v for v in pulsanti if v is not no]
    ok = next((v for v in altri if finestra_file.AVANTI.match(v["nome"])), None) or (altri[0] if di_qt else max(altri, key=lambda v: zone[id(v)][0])) if altri else None
    if di_qt:
        strada = [riquadro["nome"] if che == "kde" else next(filter(None, map(_strada_qt, voci)))]
        cartella, apre = _vera(strada[0]) if strada[0].startswith("/") else "", bool(ok and finestra_file.APRE.match(ok["nome"]))
        salva = bool(ok and finestra_file.SALVA.match(ok["nome"]))
    else:
        strada, apre = _strada(voci, che), not nomi
        cartella, salva = _percorso(strada), not apre
    detta = file_pc.bella(Path(cartella)) if cartella else strada[-1] if strada else ""
    return {"h": numero, "campo": {"numero": numero, "che": che, "chi": campo and campo["chi"], "riquadro": riquadro and riquadro["chi"], "strada": not di_qt and apre}, "z": (0, 0, 0, 0),
            "nome": _testo(campo["chi"]) if campo else "", "cartella": cartella, "detta": detta, "ok": ok["nome"] if ok else "", "no": no["nome"] if no else "", "apre": apre, "salva": salva,
            "domanda": False, "premi": ok and ok["chi"], "spento": bool(ok) and not V._ha(ok["stati"], V._ACCESO) and not V._ha(ok["stati"], V._SENSIBILE)}


def _vista(numero: int) -> tuple[dict | None, dict | None]:
    from . import linux
    f = next((w for w in linux.finestre() if w["numero"] == numero), None)
    return f, V._la_finestra(f) if f else None


def guarda(numero: int) -> dict | None:
    _f, sua = _vista(numero)
    if sua is None or sua["ruolo"] not in (_SCELTA, _DIALOGO):   # una finestra qualunque: non costa niente
        return None
    return dentro(numero, sua, _pezzi(sua["chi"]))


def sotto(numero: int) -> dict | None:
    """La finestra dei file coperta da «Il file esiste gia': sostituirlo?», che e' una finestra sua."""
    f, sua = _vista(numero)
    return guarda(f["di"]) if f and f.get("di") and sua and sua["ruolo"] in (_DOMANDA, _DIALOGO) else None


def ancora_li(numero: int) -> bool:
    from . import linux
    return any(w["numero"] == numero for w in linux.finestre())


def col_cursore(numero: int):
    """Il campo del nome, se e' li' che si sta per scrivere (None = no). Anche quando un campo non c'e': aprendo un file, scrivere vuol dire dire quale."""
    d = guarda(numero)
    if not d:
        return None
    chi = d["campo"]["chi"]
    r = V._chiedi([(*chi, V._I + "Accessible", "GetState", "", ())])[0] if chi else None
    return d["campo"] if not chi or V._ha(V._stati(r), V._CURSORE) else None


def metti(campo: dict, testo: str) -> bool:
    """Il nome, o il percorso, tutto insieme al posto di quello che c'e'."""
    chi = _dove_va_la_strada(campo) if campo["strada"] else campo["chi"]
    if not chi:
        return False
    V._chiedi([(*chi, V._I + "EditableText", "SetTextContents", "s", (testo,))])
    fine = time.monotonic() + 1.0
    while _testo(chi) != testo:
        if time.monotonic() > fine:
            return False
        time.sleep(0.04)
    return True


def _dove_va_la_strada(campo: dict) -> tuple | None:
    """Il campo dove si scrive quale file aprire: di suo non c'e', e lo si fa comparire."""
    from . import linux, mano
    if campo["che"] == "gtk3" and campo["riquadro"]:
        V._agisci(campo["riquadro"])   # «Show location»: se c'e' gia' ci mette solo il cursore
    elif not campo["chi"]:
        if not (davanti := linux.finestre()) or davanti[0]["numero"] != campo["numero"]:   # i tasti vanno a chi sta davanti
            return None
        linux.Mano().hotkey("ctrl", "l")
        mano.mio()
    fine = time.monotonic() + 2.0
    while time.monotonic() < fine:
        if (d := guarda(campo["numero"])) and d["campo"]["chi"]:
            return d["campo"]["chi"]
        time.sleep(0.08)
    return None


def ripremi(d: dict) -> bool:
    """Il pulsante che conferma, da dentro, una volta. True = la finestra si e' chiusa, o sopra c'e' una domanda."""
    from . import linux
    if not d.get("premi") or d["spento"] or not V._agisci(d["premi"]):
        return False
    fine = time.monotonic() + 3.0
    while time.monotonic() < fine:
        tutte = linux.finestre()
        if not any(w["numero"] == d["h"] for w in tutte) or tutte[0].get("di") == d["h"]:
            return True
        time.sleep(0.05)
    return False


def rispondi_si(numero: int, file: Path) -> bool:
    """«Sostituire?» si': il pulsante che non e' ne' «Annulla» ne' «No», e solo se la domanda parla proprio di quel file."""
    from . import finestra_file
    _f, sua = _vista(numero)
    voci = _pezzi(sua["chi"]) if sua else []
    detto = " ".join(v["nome"] for v in voci if v["ruolo"] in _SCRITTE)
    pulsanti = [v for v in voci if v["ruolo"] in _PULSANTI and v["nome"]]
    avanti = [v for v in pulsanti if not finestra_file.INDIETRO.match(v["nome"]) and not finestra_file.NO.match(v["nome"])]
    if file.name not in detto or len(pulsanti) != 2 or len(avanti) != 1 or not V._agisci(avanti[0]["chi"]):
        return False
    fine = time.monotonic() + 2.0
    while time.monotonic() < fine:
        if not ancora_li(numero):
            return True
        time.sleep(0.05)
    return False


# ------------------------------------------------------------------ i messaggi («Seleziona prima un iscritto.», OK)

def messaggio(numero: int) -> dict | None:
    """Un messaggio fatto da GTK o da Qt: scritte e pulsanti, nient'altro. {"testi", "pulsanti": [(nome, chi e', acceso, ha il cursore)]}; None = non lo e'."""
    f, sua = _vista(numero)
    if sua is None:
        return None
    lo_dice = sua["ruolo"] == _DOMANDA   # le finestre fatte dal programma dicono d'essere dialoghi, i messaggi d'essere avvisi; con GTK 4 dicono tutti la stessa cosa
    if not lo_dice and not (sua["ruolo"] in (_DIALOGO, _FINESTRA) and f.get("di") and f.get("blocca") and V.famiglia(sua["app"]) in ("gtk4", "gtk5")):
        return None
    voci = _pezzi(sua["chi"])[1:]
    if any(v["ruolo"] in _ELENCHI or v["ruolo"] != _ICONA and V._tipo(v) not in ("", "Text", "Button") for v in voci):
        return None
    pulsanti = [v for v in voci if v["ruolo"] in _PULSANTI]
    for v, nome in zip(pulsanti, _nomi([v["chi"] for v in pulsanti])):
        v["nome"] = nome
    testi = [v["nome"] for v in voci if v["ruolo"] in _SCRITTE and v["nome"] and not any(p["ruolo"] in _PULSANTI for p in _sopra(v))]
    # Un messaggio di GTK 4 non ha titolo (a una finestra del programma che non ce l'ha GTK mette il nome del programma); quelli nuovi di GNOME per titolo hanno la loro prima riga.
    if not lo_dice and (not testi or V._pulito(f["titolo"]) not in ("", testi[0])):
        return None
    return {"testi": list(dict.fromkeys(testi)), "pulsanti": [(v["nome"], v["chi"], V._ha(v["stati"], V._ACCESO) or V._ha(v["stati"], V._SENSIBILE), V._ha(v["stati"], V._CURSORE)) for v in pulsanti]} \
        if pulsanti else None


def nel_messaggio(numero: int, nome: str):
    """Il pulsante di un messaggio che ne ha uno solo, se si chiama cosi' e si puo' premere (None = no). Con piu' d'uno niente: di un «Mostra dettagli», da fuori, non si sa che non lo chiude."""
    m = messaggio(numero)
    if not m or len(m["pulsanti"]) != 1:
        return None
    suo, chi, acceso, _cursore = m["pulsanti"][0]
    return chi if acceso and suo and suo.casefold() == V._pulito(nome).casefold() else None


def premi_nel_messaggio(numero: int, nome: str) -> bool:
    """Da dentro, una volta. True = premuto; se e' ancora li' lo dice l'elenco che si rilegge dopo."""
    chi = nel_messaggio(numero, nome)
    if not chi or not V._agisci(chi):
        return False
    fine = time.monotonic() + 2.0
    while ancora_li(numero) and time.monotonic() < fine:
        time.sleep(0.05)
    return True


def avviso() -> dict | None:
    """Davanti c'e' un messaggio col cursore sul suo pulsante: li' lo spazio lo preme (vedi elementi.avviso_col_cursore)."""
    from . import linux
    numero = (linux.finestre() or [{}])[0].get("numero") or 0
    m = messaggio(numero)
    suo = next((p for p in m["pulsanti"] if p[3]), None) if m else None
    if not suo:
        return None
    x, y, w, h = _zone([suo[1]])[0]
    return {"testi": m["testi"], "pulsanti": [p[0] for p in m["pulsanti"]], "campi": [], "su": suo[0], "x": round(x + w / 2), "y": round(y + h / 2), "dentro": False,
            "premi": lambda: V._agisci(suo[1])}


def segna(f: dict, sua: dict, tutte: list[dict], elementi: list[dict], letti: dict) -> dict | None:
    """Nell'elenco appena letto: qual e' il campo del nome (o se ne aggiunge uno, che non c'e' ancora). Ritorna la finestra, come guarda()."""
    if sua["ruolo"] not in (_SCELTA, _DIALOGO) or not (d := dentro(f["numero"], sua, tutte)):
        return None
    chi = d["campo"]["chi"]
    suo = next((e for e in elementi if chi and letti.get((e["t"], e["n"], e["x"], e["y"])) == chi), None)
    if suo is None:
        x, y = round(f["x"] + f["w"] / 2), round(f["y"] + 18)
        suo = {"n": "Nome file", "t": "Edit", "x": x, "y": y, "z": (x - 60, y - 10, x + 60, y + 10), "p": False, "v": "", "c": False, "s": "", "l": True}
        elementi.insert(0, suo)
    suo["nome_file"] = d["campo"]
    return d
