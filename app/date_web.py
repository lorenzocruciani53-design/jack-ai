"""I campi data dei siti, nel browser dell'utente (Chrome, Edge, Firefox) (25/12/2026).

Per Windows il campo data di una pagina e' una scatola con dentro dei contatori: giorno, mese, anno, ore, minuti, nell'ordine della lingua del browser. Jack ci scriveva «15/01/2027» tutto
insieme, dopo un clic nel mezzo: restava vuoto o a meta', e lui diceva «Scritto». E degli orari diceva che non erano campi. Qui:
- al_loro_posto(): i contatori della stessa scatola diventano un campo solo, col suo nome e quello che contiene («15/01/2027»), e si capisce che cos'e' ognuno;
- scrivi(): la data capita (come nei campi data dei programmi, campi_data.py) si batte un contatore alla volta, poi si rilegge. Se non e' entrata lo si dice, e torna com'era.

Chiedere al browser di cambiare il numero di un contatore non basta: risponde di si' e non fa niente. Percio' il cursore lo mette Windows, e le cifre le batte la tastiera: serve la finestra
davanti."""
from __future__ import annotations

import datetime
import math
import os
import re
import time

ATTESA = 0.8   # secondi perche' il cursore entri in un pezzo del campo, e perche' la pagina mostri le cifre battute
_BROWSER = re.compile(r"(?i)^chrome_widgetwin_\d|^mozilla(?:dialog)?windowclass")
# Il nome di un contatore comincia con quello che e': «Giorno Data di arrivo» (Chrome, Edge), «Day» (Firefox). Nelle altre lingue lo dicono i suoi limiti (da 1 a 31, da 0 a 59).
_NOMI = [(q, re.compile(rf"(?i)(?:{nomi})(?![^\W\d_])")) for q, nomi in (
    ("p", r"am/pm|a\.?m\.?/p\.?m\.?|mattina/pomeriggio"), ("k", "milli[^\\W\\d_]*+"), ("g", "giorno|day|jour|tag|d[ií]a|dag"), ("m", "mese|month|mois|monat|m[eê]s|maand"),
    ("a", "anno|year|ann[ée]e|jahr|a[ñn]o|jaar"), ("h", "orario|or[ae]|hours?|heures?|stunden?|horas?|uur|uren"), ("n", "minut[^\\W\\d_]*+"), ("s", "se[cgk][ou]nd[^\\W\\d_]*+"),
    ("w", "settimana|week|semaine|woche|semana"))]
# «dal 15 al 20 gennaio», «15/01/2027 - 20/01/2027»: sono due giorni, e nel campo ce ne sta uno. Quale, lo sa chi scrive.
_DUE_GIORNI = re.compile(r"(?i)\b(?:dal|from)\s?\d{1,2}\b.{0,25}?\b(?:al|to)\s?\d|\d[/.]\d{1,2}[/.]\d{2,4}(?!\d)[^\d:]{1,6}\d{1,2}[/.]\d{1,2}[/.]\d{2,4}")
_DUE_DELLO_STESSO_MESE = re.compile(r"(?i)(?<!\d)\d{1,2}\s?(?:[-–]|o|e|oppure|or|and)\s?\d{1,2}\s+(?:di\s+)?([^\W\d_]{3,})")
_UN_GIORNO = re.compile(r"\d{1,4}\s?[/.-]\s?\d{1,2}\s?[/.-]\s?\d{1,4}")
_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
_CAMPO = {"date": "una data", "time": "un orario", "datetime-local": "data e ora", "month": "un mese", "week": "una settimana"}
_ESEMPIO = {"date": "una data come 25/12/2026", "time": "un orario come 14:30", "datetime-local": "data e ora insieme, come 25/12/2026 14:30", "month": "un mese come 01/2027",
            "week": "una settimana come «settimana 3 del 2027»"}


def di_un_browser(finestra) -> bool:
    from .elenchi_grandi import _classe
    return os.name == "nt" and bool(finestra) and bool(_BROWSER.search(_classe(int(finestra))))


# ------------------------------------------------------------------ leggere

def _numero(v) -> float | None:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None


def _che_pezzo(nome: str, da, a) -> str:
    """g giorno, m mese, a anno, h ore, n minuti, s secondi, k millesimi, p mattina o sera, w settimana. "" = non si sa ancora."""
    for q, come in _NOMI:
        if come.match(str(nome or "").strip()):
            return q
    da, a = _numero(da), _numero(a)
    if a is None or a <= 0:
        return ""
    return "a" if a >= 1000 else "k" if a == 999 else "n" if a == 59 else "w" if a in (52, 53) else "h" if da == 0 and a in (11, 23) or a == 24 else "g" if 28 <= a <= 31 else "p" if a == 2 else "12" if a == 12 else ""


def _pezzi(contatori: list[dict]) -> list[str]:
    """Che cos'e' ognuno, guardandoli insieme: il «da 1 a 12» accanto ai minuti sono le ore, se no e' il mese; i secondi «da 0 a 59» sono quelli dopo i minuti."""
    fuori = [_che_pezzo(c["n"], c["da"], c["a"]) for c in contatori]
    for i, q in enumerate(fuori):
        if q == "12":
            fuori[i] = "h" if fuori[i + 1:i + 2] == ["n"] or "m" in fuori else "m"
        elif q == "n" and "n" in fuori[:i]:
            fuori[i] = "s"
    return fuori


def _specie(pezzi: list[str]) -> str:
    c = set(pezzi)
    if "" in c or len(c) != len(pezzi):
        return ""
    if {"g", "m", "a"} <= c:
        return "datetime-local" if {"h", "n"} <= c else "date"
    return "time" if {"h", "n"} <= c else "month" if c == {"m", "a"} else "week" if c == {"w", "a"} else ""


def _quanto(c: dict, q: str) -> int | None:
    """Il numero di un contatore com'e' scritto (le ore fino a dodici, se fa cosi'). None = vuoto: dice «0», mentre lo zero vero (mezzanotte) dice «00»."""
    testo, n = str(c.get("v") or "").strip(), _numero(c.get("quanto"))
    if not testo or testo == "0":
        return None
    if q == "p":
        return 2 if n == 2 or re.match(r"(?i)p", testo) else 1
    return int(n) if n is not None else int(testo) if testo.isdigit() else None


def _valori(contatori: list[dict], pezzi: list[str]) -> dict:
    """I numeri che ci sono adesso; dove e' vuoto non c'e' niente. Le ore da 0 a 23."""
    fuori = {q: n for c, q in zip(contatori, pezzi) if (n := _quanto(c, q)) is not None}
    if "p" in pezzi and "h" in fuori:
        if "p" in fuori:
            fuori["h"] = fuori["h"] % 12 + (12 if fuori["p"] == 2 else 0)
        else:
            del fuori["h"]
    return fuori


def _iso(specie: str, v: dict) -> str:
    """Come lo dice la pagina: «2027-01-15T10:30». "" = manca un pezzo."""
    try:
        giorno = f"{v['a']:04d}-{v['m']:02d}-{v['g']:02d}" if specie in ("date", "datetime-local") else ""
        ora = f"{v['h']:02d}:{v['n']:02d}" if specie in ("time", "datetime-local") else ""
        return f"{v['a']:04d}-{v['m']:02d}" if specie == "month" else f"{v['a']:04d}-W{v['w']:02d}" if specie == "week" else "T".join(filter(None, (giorno, ora)))
    except KeyError:
        return ""


def _da_iso(testo: str) -> dict:
    """«2027-01-15T10:30» -> i pezzi."""
    t = str(testo or "").strip()
    if m := re.fullmatch(r"(\d{4,6})-W(\d{2})", t):
        return {"a": int(m[1]), "w": int(m[2])}
    if m := re.fullmatch(r"(?:(\d{4,6})-(\d{2})(?:-(\d{2}))?)?T?(?:(\d{2}):(\d{2})(?::(\d{2})(?:\.\d{1,3})?)?)?", t):
        return {q: int(x) for q, x in zip("amghns", m.groups()) if x}
    return {}


def _leggibile(specie: str, v: dict) -> str:
    """«15/01/2027 10:30»: sempre il giorno prima del mese, come nelle risposte di Jack, qualunque sia l'ordine del browser."""
    if not _iso(specie, v):
        return ""
    ora = f"{v['h']:02d}:{v['n']:02d}" if specie in ("time", "datetime-local") else ""
    if specie == "month":
        return f"{v['m']:02d}/{v['a']}"
    if specie == "week":
        return f"settimana {v['w']} del {v['a']}"
    return " ".join(filter(None, (f"{v['g']:02d}/{v['m']:02d}/{v['a']}" if specie != "time" else "", ora)))


def _contatore(U, e, adesso: bool = False) -> dict:
    """Quello che dice un contatore. «adesso»: chiesto di nuovo, non quello letto con la finestra."""
    vale = (lambda p: e.GetCurrentPropertyValueEx(p, True)) if adesso else (lambda p: e.GetCachedPropertyValueEx(p, True))  # noqa: E731
    v = vale(U.UIA_ValueValuePropertyId)
    r = e.CurrentBoundingRectangle if adesso else e.CachedBoundingRectangle
    return {"n": " ".join(str((e.CurrentName if adesso else e.CachedName) or "").split()), "v": v if isinstance(v, str) else "", "quanto": vale(U.UIA_RangeValueValuePropertyId),
            "da": vale(U.UIA_RangeValueMinimumPropertyId), "a": vale(U.UIA_RangeValueMaximumPropertyId), "z": (r.left, r.top, r.right, r.bottom), "e": e,
            "c": bool(e.CurrentHasKeyboardFocus if adesso else e.CachedHasKeyboardFocus)}


def _dentro(z: tuple, q: tuple) -> bool:
    return z[0] >= q[0] - 3 and z[1] >= q[1] - 3 and z[2] <= q[2] + 3 and z[3] <= q[3] + 3


def _scatole(U, auto, contatori: list[dict]) -> list[tuple]:
    """[(la scatola, i suoi contatori)] nell'ordine della pagina. Un contatore da solo («Persone») ha per scatola None."""
    fuori: list[tuple] = []
    for c in contatori:
        if fuori and fuori[-1][0] is not None and _dentro(c["z"], fuori[-1][0]["z"]):
            fuori[-1][1].append(c)
            continue
        try:
            p = auto.ControlViewWalker.GetParentElement(c["e"])
            r = p.CurrentBoundingRectangle
            z = (r.left, r.top, r.right, r.bottom)
        except Exception:  # noqa: BLE001 - la pagina e' cambiata proprio adesso
            p, z = None, (0, 0, 0, 0)
        fuori.append(({"e": p, "z": z}, [c]) if p and _dentro(c["z"], z) and z[3] - z[1] <= 3 * (c["z"][3] - c["z"][1]) + 24 else (None, [c]))
    return [(s if len(sue) > 1 else None, sue) for s, sue in fuori]


def _campo(U, scatola: dict | None, sue: list[dict]) -> dict | None:
    """Il campo data fatto da quei contatori, con quello che contiene. None = sono contatori qualunque."""
    pezzi = _pezzi(sue)
    if not scatola or not (specie := _specie(pezzi)):
        return None
    chi = scatola["e"]
    # Anche la scatola direbbe la sua data, ma Chrome ed Edge la lasciano indietro: dopo che e' cambiata dice ancora quella di prima. Contano i contatori.
    return {"specie": specie, "pezzi": pezzi, "valori": _valori(sue, pezzi), "n": " ".join(str(chi.CurrentName or "").split()), "acceso": bool(chi.CurrentIsEnabled),
            "numeri": [tuple(c["e"].GetRuntimeId() or ()) for c in sue]}


def al_loro_posto(U, auto, finestra: int, elementi: list[dict], letti: list[tuple]) -> list[dict]:
    """Gli elementi della finestra coi campi data al posto dei loro pezzi. «letti»: i contatori trovati leggendola, [(dopo quanti elementi, il contatore)]; quelli da soli (quante persone)
    diventano campi di testo."""
    elementi = list(elementi)
    for scatola, sue in reversed(_scatole(U, auto, [{**_contatore(U, e), "dove": i} for i, e in letti])):   # dal fondo: chi sta prima non si sposta
        d = _campo(U, scatola, sue)
        for c in [] if d else reversed(sue):
            z = c["z"]
            elementi.insert(c["dove"], {"n": c["n"], "t": "Edit", "x": (z[0] + z[2]) // 2, "y": (z[1] + z[3]) // 2, "z": z, "p": False, "v": " ".join(c["v"].split()), "c": c["c"],
                                        "s": "", "l": True, "tipo_vero": "Spinner"})
        if not d:
            continue
        z = scatola["z"]
        voce = {"n": d["n"], "t": "Edit", "x": (z[0] + z[2]) // 2, "y": (z[1] + z[3]) // 2, "z": z, "p": False, "v": _leggibile(d["specie"], d["valori"]), "c": any(c["c"] for c in sue),
                "s": _CAMPO[d["specie"]] + ("" if d["acceso"] else ", spento"), "l": True, "data": {"web": finestra, "numeri": d["numeri"]}}
        suoi = [i for i, e in enumerate(elementi) if e.get("z") and _dentro(e["z"], z) and (e["t"] == "Text" or abs(e["z"][0] - z[0]) + abs(e["z"][2] - z[2]) <= 6)]
        dove = sue[0]["dove"] - sum(i < sue[0]["dove"] for i in suoi)
        elementi = [e for i, e in enumerate(elementi) if i not in suoi]
        elementi.insert(dove, voce)
    return elementi


def sotto_il_cursore(finestra: int) -> dict | None:
    """Il campo data che ha il cursore adesso, se ce n'e' uno."""
    from . import elementi
    U, auto, _u = elementi._uia()
    e = auto.GetFocusedElement()
    if not e or e.CurrentControlType != U.UIA_SpinnerControlTypeId:
        return None
    numero = tuple(e.GetRuntimeId() or ())
    return next(({"web": finestra, "numeri": d["numeri"]} for s, sue in _scatole(U, auto, _tutti(U, auto, finestra)) if (d := _campo(U, s, sue)) and numero in d["numeri"]), None)


# ------------------------------------------------------------------ scrivere

def _tutti(U, auto, finestra: int) -> list[dict]:
    trovati = auto.ElementFromHandle(finestra).FindAll(U.TreeScope_Descendants, auto.CreateAndCondition(
        auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, U.UIA_SpinnerControlTypeId), auto.CreatePropertyCondition(U.UIA_IsOffscreenPropertyId, False)))
    return [_contatore(U, trovati.GetElement(i), adesso=True) for i in range(trovati.Length)]


def _settimana(testo: str, oggi: datetime.date) -> dict | None:
    """«2027-W03», «settimana 3 del 2027», o un giorno: la settimana in cui cade."""
    from . import date_campo
    t = str(testo or "").lower()
    if m := re.search(r"(\d{4})-?w(\d{1,2})", t):
        return {"a": int(m[1]), "w": int(m[2])}
    if m := re.search(r"(?:settimana|week|semaine|woche|semana)(?: n\.?| numero)?\s?(\d{1,2})(?!\d)(?:\D{1,6}(\d{4}))?", t):
        return {"a": int(m[2]) if m[2] else oggi.isocalendar()[0] + (int(m[1]) < oggi.isocalendar()[1]), "w": int(m[1])}
    g, _nota = date_campo.giorno(testo, "", "", oggi)
    return {"a": g.isocalendar()[0], "w": g.isocalendar()[1]} if g else None


def _voluti(specie: str, testo: str, nome: str, adesso: dict, oggi: datetime.date) -> tuple[dict, str]:
    """(i pezzi da scrivere, che cosa si e' capito). ValueError = cosi' non si puo', col perche'."""
    from . import campi_data, date_campo
    capito = ValueError(f"«{nome}» vuole {_ESEMPIO[specie]}: «{str(testo)[:40]}» non si capisce. Non ho scritto niente.")
    if specie == "week":
        if not (v := _settimana(testo, oggi)) or not 1 <= v["w"] <= 99:
            raise capito
        ultima = datetime.date(min(max(v["a"], 1), 9999), 12, 28).isocalendar()[1]
        if v["w"] > ultima:   # il campo la prende lo stesso, ma per la pagina resta vuoto
            raise ValueError(f"Il {v['a']} ha {ultima} settimane, la {v['w']} non c'e'. Non ho scritto niente.")
        return v, ""
    if specie == "month":
        iso, _perche = date_campo.nel_campo("month", testo, "", "", oggi)
        if not iso:
            raise capito
        return _da_iso(iso), ""
    if specie != "time" and (_DUE_GIORNI.search(str(testo)) or (m := _DUE_DELLO_STESSO_MESE.search(str(testo))) and date_campo._che_mese(date_campo._piano(m[1]))):
        raise ValueError(f"In «{nome}» ci sta un giorno solo, e «{str(testo)[:40]}» ne dice due: scrivi quello di questo campo. Non ho scritto niente.")
    giorno, ora, nota = campi_data._quando(testo, _CAMPO[specie] if specie != "datetime-local" else "", nome, oggi)
    if not giorno and not ora:
        raise capito
    v = {**({"a": giorno.year, "m": giorno.month, "g": giorno.day} if giorno else {}), **({"h": int(ora[:2]), "n": int(ora[3:])} if ora else {})}
    if specie == "datetime-local":
        # un giorno o un orario che non esiste (il 29 febbraio, le 25:00) non e' «non detto»: tenere quello di prima metterebbe la data sbagliata
        if not giorno and (_UN_GIORNO.search(str(testo)) or any(date_campo._che_mese(p) for p in re.findall(r"[^\W\d_]{3,}", date_campo._piano(testo)))) or not ora and re.search(r"\d:\d\d", str(testo)):
            raise capito
        # un pezzo solo cambia quello, l'altro resta; ma con l'altro vuoto il campo per la pagina e' ancora vuoto
        v = {**{q: n for q, n in adesso.items() if q in "amghn"}, **v}
        if not _iso(specie, v):
            raise ValueError(f"«{nome}» vuole {_ESEMPIO[specie]}: qui manca {'l’ora' if giorno else 'il giorno'}. Chiedilo all'utente se non l'ha detto. Non ho scritto niente.")
    return v, nota


def scrivi(e: dict, testo: str, oggi: datetime.date | None = None) -> str:
    """Mette quella data nel campo e dice com'e' rimasto. ValueError = non si puo', o non e' entrata: col perche'."""
    from . import elementi
    nome = str(e.get("n") or "data")[:60]
    try:
        U, auto, u = elementi._uia()
        finestra = int(e["data"]["web"])
        if int(u.GetForegroundWindow() or 0) != finestra:
            raise ValueError("Nel campo data di un sito si scrive solo con la tastiera: porta davanti la finestra (pc_finestre) e usa pc_scrivi_testo.")
        return _riempi(_Vero(U, auto, u, finestra, e["data"]["numeri"], nome), testo, nome, oggi or datetime.date.today())
    except ValueError:
        raise
    except Exception as exc:  # noqa: BLE001 - la pagina e' cambiata, il browser non risponde
        print(f"[date_web] {type(exc).__name__}: {exc}")
        raise ValueError(f"«{nome}» non si e' lasciato scrivere: la pagina sta cambiando. Rileggila con pc_elementi e guarda che cosa contiene.") from exc


class _Vero:
    """Il campo aperto davanti: si legge e ci si batte dentro."""

    def __init__(self, U, auto, u, finestra: int, numeri: list, nome: str) -> None:
        self.U, self.auto, self.u, self.finestra = U, auto, u, finestra
        for scatola, sue in _scatole(U, auto, _tutti(U, auto, finestra)):
            d = _campo(U, scatola, sue)
            if d and (d["numeri"] == [tuple(n) for n in numeri] or not numeri):
                self.sue, self.pezzi, self.specie, self.acceso = sue, d["pezzi"], d["specie"], d["acceso"]
                return
        raise ValueError(f"«{nome}» non c'e' piu': la pagina e' cambiata. Rileggila con pc_elementi.")

    def limiti(self, q: str) -> tuple:
        c = self.sue[self.pezzi.index(q)]
        return _numero(c["da"]), _numero(c["a"])

    def valori(self) -> dict:
        return _valori([_contatore(self.U, c["e"], adesso=True) for c in self.sue], self.pezzi)

    def batti(self, q: str, testo: str, voluto: int | None, da_capo: bool) -> bool:
        """Le cifre in un contatore ("" = lo svuota). True = adesso dice «voluto»."""
        from . import mano, tastiera
        e, fine = self.sue[self.pezzi.index(q)]["e"], time.time() + ATTESA
        if int(self.u.GetForegroundWindow() or 0) != self.finestra or mano.toccato():
            raise ValueError("L'utente ha usato il PC mentre scrivevo la data: mi sono fermato. Rileggi la finestra con pc_elementi, guarda che cosa contiene il campo e riscrivila.")
        if e.CurrentHasKeyboardFocus:   # ha gia' il cursore: le cifre nuove si attaccherebbero a quelle battute prima («22027»)
            da_capo = True
        else:
            e.SetFocus()
        while not e.CurrentHasKeyboardFocus:
            if time.time() > fine:
                raise ValueError("Il cursore non entra in quel campo: guarda se davanti c'e' un avviso da chiudere, poi rileggi la finestra con pc_elementi per vedere che cosa contiene.")
            time.sleep(0.01)
        if da_capo or not testo:
            tastiera._manda([("t", 0x2E, 1), ("t", 0x2E, 1 | 2)])   # Canc
        if testo:
            tastiera.batti(testo)
        mano.mio()
        # Le cifre arrivano un attimo dopo, e all'ultima il cursore passa da solo al contatore seguente: andarci prima di loro le manderebbe la'.
        fine = time.time() + ATTESA
        while _quanto(_contatore(self.U, e, adesso=True), q) != voluto:
            if time.time() > fine:
                return False
            time.sleep(0.01)
        return True


def _riempi(campo, testo: str, nome: str, oggi: datetime.date) -> str:
    if not campo.acceso:
        raise ValueError(f"«{nome}» adesso e' spento (grigio): prima va scelto o riempito qualcos'altro.")
    prima = campo.valori()
    voluti, nota = _voluti(campo.specie, testo, nome, prima, oggi)
    if "a" in voluti:
        da, a = campo.limiti("a")
        if a and not (da or 0) <= voluti["a"] <= a:
            raise ValueError(f"«{nome}» accetta solo gli anni dal {da or 1:.0f}" + (f" al {a:.0f}" if a < 9999 else " in poi") + f": {voluti['a']} no. Non ho scritto niente.")
    voluti.update({q: 0 for q in campo.pezzi if q in "sk"})   # coi secondi vuoti per la pagina e' vuoto tutto il campo
    if _porta(campo, voluti):
        if campo.pezzi[0] == "m" and "g" in campo.pezzi and voluti["g"] <= 12 and voluti["g"] != voluti["m"]:   # campo all'americana: «01/02» si puo' leggere in due modi
            nota = f", cioe' il {voluti['g']} {_MESI[voluti['m'] - 1]} {voluti['a']}" + nota
        return f"Messo «{_leggibile(campo.specie, voluti)}» in «{nome}»{nota}"
    adesso = _leggibile(campo.specie, campo.valori()) or "a meta'"
    tornato = _porta(campo, prima, 1)   # non resta li' una data a meta'
    raise ValueError(f"«{nome}» non ha preso {_leggibile(campo.specie, voluti)}: e' rimasto {adesso}" + (", e l'ho rimesso com'era" if tornato else "")
                     + ". Puo' darsi che accetti solo certe date. Rileggi la finestra con pc_elementi.")


def _porta(campo, voluti: dict, giri: int = 3) -> bool:
    """Un contatore alla volta, nell'ordine in cui stanno. Dopo il primo giro si ribatte solo quello che non e' venuto: il 31 entra quando il mese e' gia' il suo."""
    dodici = "p" in campo.pezzi
    for giro in range(giri + 1):
        adesso = campo.valori()
        if all(adesso.get(q) == voluti.get(q) for q in campo.pezzi if q != "p"):
            return True
        if giro == giri:
            break
        for q in campo.pezzi:
            n = voluti.get(q) if q != "p" else 1 + (voluti["h"] >= 12) if "h" in voluti else None
            if n is None:
                if q in adesso or dodici and q in "ph":   # prima era vuoto: torna vuoto
                    campo.batti(q, "", None, True)
            elif adesso.get(q) != n:
                n = (n % 12 or 12) if q == "h" and dodici else n
                campo.batti(q, "ap"[n - 1] if q == "p" else f"{n:04d}" if q == "a" else f"{n:03d}" if q == "k" else f"{n:02d}", n, giro > 0)
    return False
