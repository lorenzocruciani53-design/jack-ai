"""I campi data e ora dei programmi del Mac (25/12/2026): a caselle, con le freccine, e il calendario aperto.

Per il Mac sono un comando solo, e Jack non lo vedeva: non e' un campo di testo, e le lettere battute li' dentro si perdono. A chi glielo chiede come fa VoiceOver pero' da' la sua
data intera, e se la lascia cambiare tutta insieme: niente cursore, niente tasti, funziona anche se la finestra e' dietro, e il programma se ne accorge come se l'avesse
scritta una persona (visto su due Mac il 25/12/2026). La data intera ha dentro anche quello che il campo non fa vedere, l'ora in un campo col solo giorno: quella resta com'era.
I campi data dei siti, in Safari, si leggono uguale ma si scrivono in un altro modo: vedi NellaPagina.
"""
from __future__ import annotations

import datetime
import time

from . import campi_data, mac

RUOLI = ("AXDateTimeArea", "AXDateField", "AXTimeField")
_ORE, _GIORNI = 0x000C, 0x00C0   # le parti che il campo fa vedere (AXDateTimeComponents)
SOLO_DAVANTI = "in un sito la data si scrive coi tasti, e il cursore deve stare in quel campo: porta davanti la finestra del browser (pc_finestre), rileggila e riprova."


def _quando(valore, londra: bool = False) -> datetime.datetime | None:
    """La data del Mac nell'ora di questo computer. None = quel campo non da' una data (certi siti danno una scritta). «londra»: le date dei siti sono dette senza fuso."""
    try:
        secondi = round(float(valore.timeIntervalSince1970()))
        return datetime.datetime.fromtimestamp(secondi, datetime.timezone.utc).replace(tzinfo=None) if londra else datetime.datetime.fromtimestamp(secondi)
    except Exception:  # noqa: BLE001 - non e' una data, o e' di prima di Cristo
        return None


def _specie(parti, ruolo: str) -> str:
    giorni, ore = (parti & _GIORNI, parti & _ORE) if isinstance(parti, int) and parti else (ruolo != "AXTimeField", ruolo != "AXDateField")
    return "data e ora" if giorni and ore else "un orario" if ore else "una data"


class Campo:
    def __init__(self, el):
        self.AS, self.el = mac._ax(), el

    def quando(self) -> datetime.datetime | None:
        return _quando(mac._attributo(self.AS, self.el, "AXValue"))

    def specie(self) -> str:
        return _specie(mac._attributo(self.AS, self.el, "AXDateTimeComponents"), mac._testo(mac._attributo(self.AS, self.el, "AXRole")))

    def acceso(self) -> bool:
        return mac._attributo(self.AS, self.el, "AXEnabled") not in (False, 0)

    def metti(self, quando: datetime.datetime) -> None:
        from Foundation import NSDate
        self.AS.AXUIElementSetAttributeValue(self.el, "AXValue", NSDate.dateWithTimeIntervalSince1970_(quando.timestamp()))


class NellaPagina(Campo):
    """Il campo data di un sito, in Safari. La sua data la dice, ma non se la lascia cambiare: risponde di si' e resta com'e'; e le sue freccine la cambiano senza che il sito se ne accorga.
    Una persona ci scrive un pezzo alla volta, e cosi' si fa: il cursore su ogni pezzo lo mette il Mac, le cifre vanno a chi sta davanti."""

    def __init__(self, el):
        super().__init__(el)
        self.pezzi = _pezzi(self.AS, el, self.specie())

    def _dice(self, chi: str) -> int:
        try:
            return round(float(mac._attributo(self.AS, self.pezzi[chi], "AXValue")))
        except (TypeError, ValueError):
            return -1

    def quando(self) -> datetime.datetime | None:
        """None = e' vuoto: il campo dice la data di oggi, ma i suoi pezzi dicono zero."""
        q = _quando(mac._attributo(self.AS, self.el, "AXValue"), londra=True)
        vere = {"anno": (q.year,), "mese": (q.month,), "giorno": (q.day,), "ore": (q.hour, _da_dodici(q.hour)), "minuti": (q.minute,)} if q else {}
        return q if q and all(self._dice(chi) in vere[chi] for chi in self.pezzi if chi in vere) else None

    def _col_cursore(self, chi: str) -> None:
        voluto = _riconosci(self.AS, self.pezzi[chi])
        self.AS.AXUIElementSetAttributeValue(self.pezzi[chi], "AXFocused", True)
        if not _aspetta(lambda: _riconosci(self.AS, mac._attributo(self.AS, mac._app_davanti(self.AS)[0], "AXFocusedUIElement")) == voluto, 0.6):
            raise ValueError(SOLO_DAVANTI)

    def metti(self, quando: datetime.datetime) -> None:
        """Un pezzo alla volta, e il cursore passa al prossimo solo quando la pagina ha preso quello di prima: le cifre viaggiano piu' piano di lui. Al primo tasto Safari a volte resta
        fermo anche tre secondi."""
        from . import mano
        if not self.pezzi:
            raise ValueError("questo campo data e' fatto in un modo che non conosco, e non ci ho scritto niente: cliccalo e scegli il giorno dal calendario che si apre.")
        davanti, suo = (mac.finestre() or [{}])[0].get("pid"), _di_chi(self.AS, self.el)
        if suo and davanti != suo:   # dando il cursore a un suo pezzo il browser passerebbe davanti a quello che sta facendo l'utente
            raise ValueError(SOLO_DAVANTI)
        if davanti:
            mac.attivo(davanti)
        vuoto, dodici = self.quando() is None, "mezza" in self.pezzi

        def premi(tasto: str) -> None:
            mac.premi_scritto(tasto)
            mano.mio()
            time.sleep(0.03)
        for chi, cifre in (("anno", f"{quando.year:04d}"), ("mese", f"{quando.month:02d}"), ("giorno", f"{quando.day:02d}"),
                           ("ore", f"{_da_dodici(quando.hour) if dodici else quando.hour:02d}"), ("minuti", f"{quando.minute:02d}")):
            if chi in self.pezzi and (vuoto or self._dice(chi) != int(cifre)):
                self._col_cursore(chi)
                for c in cifre:
                    premi(c)
                if not _aspetta(lambda: self._dice(chi) == int(cifre), 4.0):   # noqa: B023 - si chiede subito
                    return   # chi rilegge lo dice
        voluta = int(quando.hour >= 12)
        for giro in range(2):   # mattina o pomeriggio, dove l'orologio fa dodici ore: la freccia passa dall'una all'altro, e una di troppo rimette com'era
            if not dodici or self._dice("mezza") == voluta and (giro or not vuoto):
                break
            self._col_cursore("mezza")   # la pagina risponde solo dopo aver finito con la freccia di prima
            if giro and self._dice("mezza") == voluta:
                break
            era = self._mezza()
            premi("up")
            _aspetta(lambda: self._mezza() != era, 4.0)   # noqa: B023

    def _mezza(self) -> tuple:
        return self._dice("mezza"), str(mac._attributo(self.AS, self.pezzi["mezza"], "AXValueDescription") or "")


def _di_chi(AS, el) -> int:
    """Il programma della finestra dove sta: i pezzi di un sito per il Mac sono di un altro, che non ha finestre. 0 = non si sa."""
    for _ in range(80):
        if el is None or mac._testo(mac._attributo(AS, el, "AXRole")) in ("AXWindow", "AXSheet"):
            break
        el = mac._attributo(AS, el, "AXParent")
    errore, pid = AS.AXUIElementGetPid(el, None) if el is not None else (1, 0)
    return 0 if errore else int(pid)


def _aspetta(vero, secondi: float) -> bool:
    fine = time.monotonic() + secondi
    while not vero():
        if time.monotonic() >= fine:
            return False
        time.sleep(0.03)
    return True


def _riconosci(AS, el) -> tuple:
    """Che pezzo e', e dove sta. I pezzi di un sito, chiesti due volte, possono non risultare lo stesso oggetto."""
    if el is None:
        return ()
    return (*(mac._testo(mac._attributo(AS, el, che)) for che in ("AXRole", "AXTitle")), mac._coppia(AS, mac._attributo(AS, el, "AXPosition"), "punto"))


def _da_dodici(ora: int) -> int:
    return (ora + 11) % 12 + 1


def _pezzi(AS, el, specie: str) -> dict:
    """Giorno, mese, anno, ore e minuti di un campo data di un sito: ognuno e' un comando a parte. L'ordine e i nomi cambiano con la lingua. {} = non si capisce qual e' quale."""
    trovati, piano = [], [el]
    for _ in range(4):
        sotto, piano = [f for x in piano for f in list(mac._attributo(AS, x, "AXChildren") or [])[:12]], []
        for f in sotto:
            if mac._testo(mac._attributo(AS, f, "AXRole")) != "AXIncrementor":
                piano.append(f)
                continue
            dove, largo = mac._coppia(AS, mac._attributo(AS, f, "AXPosition"), "punto") or (0, 0), mac._coppia(AS, mac._attributo(AS, f, "AXSize"), "misura") or (0, 0)
            trovati.append((dove[0], largo[0], f, str(mac._attributo(AS, f, "AXValueDescription") or "").strip().isdigit()))
    trovati.sort(key=lambda p: p[0])
    fuori, ore = {}, [f for _x, _l, f, cifre in trovati if cifre]
    if specie != "un orario":
        data, ore = [(largo, f) for _x, largo, f, cifre in trovati if cifre][:3], ore[3:]
        lunghi = sorted((largo for largo, _f in data), reverse=True)
        if len(data) < 3 or lunghi[0] <= lunghi[1]:
            return {}
        resto = [f for largo, f in data if largo < lunghi[0]]
        mesi = [f for f in resto if mac._testo(mac._attributo(AS, f, "AXTitle"))[:1].lower() in tuple("mмμ月")]   # month, mese, mois, Monat…: il giorno in nessuna lingua comincia cosi'
        mese = mesi[0] if len(mesi) == 1 else resto[0 if prima_il_mese() else 1]
        fuori = {"anno": next(f for largo, f in data if largo == lunghi[0]), "mese": mese, "giorno": resto[1] if mese == resto[0] else resto[0]}
    if specie != "una data":
        if len(ore) < 2:
            return {}
        fuori.update(ore=ore[0], minuti=ore[1], **{"mezza": f for _x, _l, f, cifre in trovati if not cifre})
    return fuori


def _campo(el) -> Campo:
    return (Campo if mac._attributo(mac._ax(), el, "AXDOMIdentifier") is None else NellaPagina)(el)   # quel nome ce l'ha solo cio' che sta in una pagina


def leggi(AS, el, cose: dict) -> dict | None:
    """Quello che l'elenco dice di un campo data. None = non e' uno di questi. Il nome solo se e' un nome: il calendario di macOS 26 al suo posto ha la spiegazione dei tasti."""
    if _quando(cose["AXValue"]) is None:
        return None
    campo = _campo(el)
    quando, specie = campo.quando(), campo.specie()
    return {"n": mac._testo(cose["AXTitle"]) or mac._testo(cose["AXDescription"]), "v": campi_data.come_si_legge(quando, specie) if quando else "", "s": specie + (", spento" if cose["AXEnabled"] in (False, 0) else ""),
            "l": True, "data": el}


def _come_si_vede(quando: datetime.datetime, specie: str) -> tuple:
    return tuple(([quando.date()] if specie != "un orario" else []) + ([(quando.hour, quando.minute)] if specie != "una data" else []))


def riempi(campo, testo: str, nome: str, oggi: datetime.date | None = None, attesa: float = 0.6) -> str:
    """Mette quella data (e quell'ora) e rilegge. ValueError = non si puo', col perche'."""
    if not campo.acceso():
        raise ValueError(campi_data.spento(nome))
    specie = campo.specie()
    giorno, ora, nota = campi_data.chiesto(testo, specie, nome, oggi)
    era = campo.quando()
    if not era and specie == "data e ora" and not (giorno and ora):
        raise ValueError(f"«{nome}» e' vuoto, e vuole giorno e ora insieme: «12/01/2027 14:30».")
    voluto = era or datetime.datetime.now().replace(second=0, microsecond=0)
    if giorno:
        voluto = voluto.replace(year=giorno.year, month=giorno.month, day=giorno.day)
    if ora:
        voluto = voluto.replace(hour=int(ora[:2]), minute=int(ora[3:]), second=0)
    campo.metti(voluto)
    if not _aspetta(lambda: (q := campo.quando()) is not None and _come_si_vede(q, specie) == _come_si_vede(voluto, specie), attesa):
        adesso = campo.quando()
        fermo_a = campi_data.come_si_legge(adesso, specie) if adesso else ""
        if era:
            campo.metti(era)   # non resta li' una data che nessuno ha chiesto
        torna = campo.quando()
        raise ValueError(campi_data.non_preso(nome, giorno, ora, fermo_a, campi_data.come_si_legge(torna, specie) if torna else ""))
    adesso = campo.quando() or voluto
    return f"Messo «{campi_data.come_si_legge(adesso, specie)}» in «{nome}»{nota}"


def scrivi(e: dict, testo: str) -> str:
    campo = _campo(e["data"])
    if isinstance(campo, NellaPagina) and e.get("nella") and e["nella"] != (mac.finestre() or [{}])[0].get("numero"):   # letto in una finestra che sta dietro, magari a un'altra dello stesso browser
        raise ValueError(SOLO_DAVANTI)
    return riempi(campo, testo, e.get("n") or "data")


def sotto_il_cursore():
    try:
        AS = mac._ax()
        el = mac._attributo(AS, mac._app_davanti(AS)[0], "AXFocusedUIElement")
        for _ in range(4):   # in un sito il cursore sta su un pezzo del campo
            if el is None or mac._testo(mac._attributo(AS, el, "AXRole")) not in ("AXIncrementor", "AXGroup"):
                break
            el = mac._attributo(AS, el, "AXParent")
        return el if el is not None and mac._testo(mac._attributo(AS, el, "AXRole")) in RUOLI and _quando(mac._attributo(AS, el, "AXValue")) else None
    except Exception:  # noqa: BLE001 - non si sa: si batte come sempre
        return None


def prima_il_mese() -> bool:
    """Come scrive le date questo Mac."""
    try:
        from Foundation import NSDateFormatter, NSLocale
        return str(NSDateFormatter.dateFormatFromTemplate_options_locale_("dM", 0, NSLocale.currentLocale())).strip().startswith("M")
    except Exception:  # noqa: BLE001
        return False
