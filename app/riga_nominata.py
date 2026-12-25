"""Con «togli» se ne va la riga che ha detto l'utente, e nessun'altra (25/12/2026).

«Marco sabato non viene a giocare, ha la febbre. Toglilo dal foglio del campo»: di Marco, sabato, ce n'erano due, e l'AI ne ha preso uno senza chiedere. Poi ha continuato: ha tolto anche Marco Grassi di lunedi', e
Paolo Neri di venerdi', che non c'entrava niente. Adesso, prima di togliere, il PC dice che cosa sparirebbe («prova») e qui lo si confronta con le parole dell'utente: i nomi, i giorni, le ore («quello delle cinque» = 17:00),
i numeri. Quattro casi:

- un'altra riga dice di piu' quello che ha detto lui: non si toglie, e si scrive qual e' quella giusta;
- quella che aveva chiesto se n'e' gia' andata, e ne aveva chiesta una: non si toglie altro, e si risponde all'utente;
- due righe vanno bene uguale, e non ha detto quale: si chiede (la domanda la scrive l'app: quale_dei_due.py);
- la riga non dice niente di quello che ha detto lui: la vede nella domanda di permesso, prima che sparisca.

E se voleva togliere una casella sola («togli il telefono di Rossi»), la riga di Rossi resta.

«Tutte le prenotazioni di Marco Grassi», «chi non ha pagato», «svuota la settimana» restano permesse. Gira sul server, con ogni versione del PC."""
from __future__ import annotations

import datetime
import difflib
import re

from . import conti_detti, estranei, promemoria, pronti_fogli, quale_dei_due
from .quale_riga import liscio

_I = re.IGNORECASE
_GIORNI = {n: i % 7 for i, n in enumerate(("lunedi martedi mercoledi giovedi venerdi sabato domenica monday tuesday wednesday thursday friday saturday sunday montag dienstag mittwoch donnerstag freitag samstag sonntag "
                                          "lundi mardi mercredi jeudi vendredi samedi dimanche lunes martes miercoles jueves viernes sabado domingo").split())}
_MESI = {n: i % 12 + 1 for i, n in enumerate(("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre january february march april - june july august september october november december "
                                              "januar februar marz - mai juni juli - - oktober - dezember janvier fevrier mars avril - juin juillet aout septembre octobre novembre decembre "
                                              "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre").split()) if n != "-"}
_CORTI = {n: i % 12 + 1 for i, n in enumerate("gen feb mar apr mag giu lug ago set ott nov dic jan - - - may jun jul aug sep oct - dec".split()) if n != "-"}   # come li scrive Excel: «09-gen-26»
_ORDINALI = {"prim": 0, "first": 0, "second": 1, "terz": 2, "third": 2, "quart": 3, "fourth": 3, "quint": 4, "fifth": 4, "ultim": -1, "last": -1}
_INGLESI = {n: str(i) for i, n in enumerate("one two three four five six seven eight nine ten eleven twelve".split(), 1)}
_VERBO = r"(?:togli|tolg|elimin|cancell|rimuov|lev(?:a|are|al)|butta|depenn|sbarr|svuot|pulisc|azzer|delet|remov|eras|clear|drop|strike|losch|entfern|streich|supprim|enlev|effac|borr|quit|apag)"
_TOGLI = re.compile(rf"\b{_VERBO}\w*")
_ALTRO = re.compile(r"\b(?:aggiungi|metti|inserisci|segna|scrivi|cambia|aggiorna|sposta|copia|crea|manda|invia|ordina|stampa|salva|rinomina|correggi|riporta|compila)(?:mi|ci|lo|la|li|le|ne|gli|glielo|gliela)?\b|"
                    r"\b(?:add|put|insert|update|change|move|send|write|create|print|save|sort)\b")
_TAGLI = re.compile(rf"(?:[;!?\n]|\.(?!\d))+\s*|,?\s{{1,3}}(?:e\s{{1,3}}|and\s{{1,3}})?(?:poi|infine|then)\s{{1,3}}|(?:,|\s(?:e|ed|and))\s{{1,3}}(?={_ALTRO.pattern})")
# Quante ne vuole tolte. «Toglile», «le prenotazioni di», «chi non ha pagato», «svuota la settimana»: tante. «Toglilo», «la prenotazione di», «Marco Grassi»: una.
_TANTE = re.compile(rf"\b(?:tutt[ie]|tutt[ie] e (?:due|tre|quattro)|ogni|ognun\w|ciascun\w|entramb[ie]|qualsiasi|qualunque|all(?!')|every\w*|each|both|jede\w*|tous|toutes|chaque|tod[oa]s|cada|amb[oa]s)\b|"
                    rf"\b{_VERBO}\w*(?:l[ei]|line|glieli|gliele)\b|\b(?:svuot|azzer|pulisc|clear|wipe|empt)\w*|\bchi\b|\bquell[ie]\b|\bcoloro\b|\bquanti\b|\b(?:those|everyone|anyone|whoever|them|diejenigen|ceux|quienes)\b|"
                    rf"\b{_VERBO}\w*\s{{1,3}}(?:(?:via|fuori|anche|pure|poi|mi|out|dal\w*|dall'\w{{1,20}}|dai|nel\w*)\s{{1,3}}){{0,3}}(?:le|i|gli|questi|queste|certe|alcuni|alcune|delle|dei|degli|the \w{{1,20}}s\b|these|die|les|los|las)\s{{1,3}}"
                    r"(?!dati\b|recapiti\b|contatti\b|informazioni\b)|\b(?:[2-9]|\d\d)\s{1,3}(?:righe|voci|prenotazion|appuntament|client|soc|rows|entr|people|booking)\w*|\b(?:le|delle|the|queste|quelle|sue|my|his|her)\s{1,3}(?:sue\s|mie\s)?(?:righe|voci|prenotazioni|appuntamenti|iscrizioni|rows|entries|bookings)\b")
# Una riga detta con gli occhi, o con una regola: quella giusta la sa chi guarda il foglio.
_A_OCCHIO = re.compile(r"\b(?:doppi\w*|duplicat\w*|ripetut\w*|vuot[aeio]|senza|scadut\w*|vecch\w*|ultim[oaie]|prim[ao] (?:riga|voce|della|del)|in (?:fondo|cima|basso|alto)|mancant\w*|sbagliat\w*|errat\w*|di prova|esempi\w*|fint[aeio]|"
                       r"annullat\w*|disdett[aeio]|finit[aeio]|chius[aeio]|(?:il|la|quell[oa]) piu \w+|(?:il|la) (?:maggior|minor|peggior|miglior)\w*|empty|blank|last|oldest|newest|expired|wrong|sample|dummy|without|leer\w*|letzte\w*|vide\w*|vaci\w*)\b")
_NON_QUELLA = re.compile(r"\b(?:non|not|nicht|pas)\s{1,3}(?:quell[oaie]|the ones?|celui|celle)\s{1,3}([^,.;:!?\n]{1,60})|"
                         r"\b(?:tranne|eccetto|esclus[oaie]|a parte|mica|except(?: for)?|but not|excluding|sauf|excepto|menos)\s{1,3}(?:quell[oaie]\s{1,3}|(?:il|la|lo|i|gli|le|the|di|del|della|delle|dei|degli)\s{1,3}){0,3}([^,.;:!?\n]{1,60})")
_NON_LUI = re.compile(r"\b[Nn]on\s{1,3}((?:[A-ZÀ-Ý][^\W\d_]{1,30}\s?){1,3})")
_NEGATE = re.compile(r"\b(?:non|senza|mai|not|without)\s{1,3}(?:(?:ha|hanno|e'|e|sono|era|mi|ci|si|lo|la|gli|piu|ancora|mai|has|have|is|are|yet)\s{1,3}){0,3}([^\W\d_]{2,30})")   # «Rossi non ha pagato»: non e' quello dove c'e' scritto «Pagato»
_LIMITE = re.compile(r"\b(?:prima (?:del|dell'|di|delle)|dopo|entro|fino (?:a|al|all'|alle)|dal|dalle|dalla|dall'|da|al|before|after|until|till|from|since)\s{0,3}(?:il |lo |la |l'|the |del |dell'|le )?$")
_ORA_DETTA = re.compile(r"\b(alle|delle|dalle|per le|verso le|verso l'|ore|le|all'|dell'|at|um|a las|a les|h\.?)\s{0,3}(una|sei|\d{1,2})(?:[:.h]([0-5]\d))?(?:\s{1,3}(?:e\s{1,3})?(mezza|mezzo|un quarto|quarto|half|tre quarti)\b)?"
                        r"(\s{0,3}(?:del pomeriggio|di pomeriggio|di sera|della sera|di notte|p\.?m\b\.?|in the (?:afternoon|evening)|(?:del|di) mattin\w{1,3}|a\.?m\b\.?|in the morning))?(?![\w/%€$]|[.,:]\d)")
_ORA_SCRITTA = re.compile(r"(?<![\d:.,/-])([01]?\d|2[0-3]):([0-5]\d)(?![\d:/])")
_ORA_COL_PUNTO = re.compile(r"(?<![\d:.,/-])([01]?\d|2[0-3])\.([0-5]\d)(?![\d:/.,]|\s?(?:€|euro|%))")
_DATA_SCRITTA = re.compile(r"(?<![\w/.-])(\d{1,4})[/.-](\d{1,2})(?:[/.-](\d{2,4}))?(?![\w/]|[.-]\d)")
_NOMI_MESI = "|".join(sorted(_MESI, key=len, reverse=True))
_DATA_A_PAROLE = re.compile(rf"(?<![\w/.,-])(\d{{1,2}})(?:°|º|st|nd|rd|th|\.)?\s{{1,3}}(?:di\s{{1,3}}|of\s{{1,3}}|de\s{{1,3}})?({_NOMI_MESI})\b(?:\s{{1,3}}(?:del\s{{1,3}})?(\d{{4}}))?|\b({_NOMI_MESI})\s{{1,3}}(\d{{1,2}})(?:st|nd|rd|th)?(?![\w:/]|[.,]\d)")
_DATA_CORTA = re.compile(rf"(?<!\w)(\d{{1,2}})[ -]({'|'.join(_CORTI)})\b\.?(?:[ -](\d{{2,4}})\b)?")
_GIORNO_SOLO = re.compile(rf"\b(?:il|del|al|dell'|l'|giorno|the|on the|{'|'.join(_GIORNI)})\s{{0,3}}(\d{{1,2}})(?:°|º|st|nd|rd|th)?(?![\w/%€$]|[.,:]\d|\s{{1,3}}(?:euro|persone|volte|righe|ore))")
_RIGHE_N = re.compile(r"\b(?:rig(?:a|he)|rows?|lines?)\s{1,3}(?:n\.?\s?|numero\s|dalla\s|da\s)?(\d{1,6})((?:\s{0,3}(?:,|e|ed|and)\s{0,3}(?:la\s|the\s)?\d{1,6}){0,20})(?:\s{1,3}(?:alla|fino alla|a|to|-)\s{1,3}(\d{1,6}))?")
_NUMERO = re.compile(r"(?<![\w/:.,-])(\d{1,9}(?:[.,]\d{1,2})?)(?![\w/:]|[.,]\d)")
_QUI_CONTA = re.compile(r"\b(?:numero|n\.?|nr\.?|num\.?|codice|cod\.?|no\.?|number|#|fattura|ordine|protocollo|tessera|pratica|ricevuta|preventivo|bolla|lotto|scontrino|stanza|camera|tavolo|campo|posto|interno|articolo|art\.?|invoice|order|room|card)\s{0,2}$")
_CODICE = re.compile(r"(?<![\w/.,-])(?=[a-z/-]{0,15}\d)(?=[\d/-]{0,15}[a-z/-])[a-z0-9]{1,15}(?:[/-][a-z0-9]{1,15}){0,4}(?![\w/]|[.,-]\d)")   # «A-101», «45/2026», «AB123CD»
_PAROLA = re.compile(r"[^\W\d_]{2,}")
_GENERICHE = frozenset("""righe foglio fogli file excel tabella prenotazione prenotazioni appuntamento appuntamenti voce voci nomi colonna colonne casella caselle cella celle desktop documenti documento cartella download scrivania xlsx xls xlsm
                       persona persone viene vengono venire giocare gioca giorno giorni ore mattina mattino pomeriggio sera notte febbre malato malata dice detto chiamato chiamata telefonato disdice annulla annullare
                       lavoro lezione visita quota rata fattura fatture ordine ordini soci riguarda sheet spreadsheet row rows list table entry entries booking bookings please jack grazie ciao favore puoi potresti voglio vorrei
                       devo deve scusa ecco allora quindi quello quella quelli quelle questo questa subito cosi altro altra altri altre primo prima secondo seconda terzo terza ultimo ultima
                       una sei due tre quattro cinque sette otto nove dieci undici dodici venti trenta cento mille mezza mezzo quarto stasera tutto tutta tutti tutte entrambi entrambe ogni settimana mese anno
                       one two three four five six seven eight nine ten eleven twelve all everyone tomorrow today sheet domattina dopodomani resto lascia lasciare uguale com
                       mezzogiorno mezzanotte noon midnight half past quarter meno prossimo prossima prossimi scorso scorsa entrante next coming""".split())
_AFFERMA = re.compile(r"^\W*(?:s[iì]+|ok(?:ay)?|va bene|certo|esatto|giusto|vai|procedi|perfetto|d'accordo|entramb[ie]|tutt[ie] e (?:due|tre)|yes|yep|sure|both|ja|oui|sim|claro)\b", _I)


# «Togli il telefono di Rossi»: una casella, non la riga. Come si chiama la cosa → come si puo' chiamare la sua colonna.
_CASELLE = {n: tuple(v.split()) for k, v in {"telefono telefoni cellulare cell tel telefonino recapito phone mobile": "telefon tel cell recapit contatt phone mobile numero", "mail email e-mail pec posta": "mail email pec posta",
                                              "indirizzo residenza domicilio address": "indirizz residenz domicil address via", "nota note commento commenti osservazione osservazioni notes note comment comments": "not comment osservazion annotazion",
                                              "sconto discount": "scont discount", "acconto caparra anticipo deposit": "accont caparr anticip deposit", "iban": "iban", "prezzo costo price": "prezz cost price", "importo cifra amount": "import cifr amount euro",
                                              "numero number": "telefon tel cell phone mobile", "allergia allergie intolleranza intolleranze": "allerg intolleran", "taglia misura size": "tagli misur size", "nascita birthday": "nascit nat birth", "fiscale": "fiscal cf"}.items() for n in k.split()}
_SOLO_COL_DI = frozenset("numero number prezzo costo price importo cifra amount taglia misura size posta cell tel".split())   # «togli il prezzo della piega» si'; «togli la taglia 42» sono le righe
_LO_STESSO = re.compile(r"\b(?:(?:numero|n\.)\s{1,3}di\s{1,3}(?=tel|cell)|indirizzo\s{1,3}(?=(?:e-?)?mail|di posta)|(?:data|codice)\s{1,3}(?:di\s{1,3})?(?=nascita|fiscale))|(?<=mail)\s{1,3}address\b|(?<=phone)\s{1,3}number\b")   # «numero di telefono» e' il telefono
_CASELLA = re.compile(rf"\b{_VERBO}\w*\s{{1,3}}(?:(?:via|pure|anche|solo|soltanto|only|just)\s{{1,3}})?(?:(?:il|lo|la|le|i|gli|the)\s{{1,3}}|l')?(?:(?:suo|sua|sue|suoi|vecchio|vecchia|solo|sola|old)\s{{1,3}})?(?!not[ae]\s{{1,3}}(?:spes|di (?:cred|deb)))([a-z-]{{3,20}})"
                      r"((?:(?:\s{0,3},|\s{1,3}(?:e|and))\s{1,3}(?:(?:il|lo|la|le|i|gli|the)\s{1,3}|l')?[a-z-]{3,20}\b(?!'s)){0,4})(?:\s{1,3}(di|del|dello|della|dell'|dei|a|al|allo|alla|all'|da|dal|dalla|of|from|for)\b)?")
_CASELLA_DI_LUI = re.compile(rf"\b{_VERBO}\w*\s{{1,3}}[^\W\d_]{{2,30}}(?:\s[^\W\d_]{{2,30}})?'s\s{{1,3}}(?:old\s{{1,3}})?([a-z-]{{3,20}})")   # «remove Rossi's phone number»


def _solo_caselle(q: Chiesto, via: list[Riga]) -> list[str]:
    """Le colonne da svuotare, se l'utente ha chiesto di togliere quelle e non la riga: «togli il telefono di Rossi», «cancella la mail e l'indirizzo a Bianchi»."""
    t = _LO_STESSO.sub("", q.testo)
    if (m := _CASELLA.search(t)) and m[1] in _CASELLE:
        dette = [(x, bool(m[3])) for x in [m[1], *(x for x in re.findall(r"[a-z-]{3,20}", m[2]) if x in _CASELLE)]]
    else:
        dette = [(m[1], True)] if (m := _CASELLA_DI_LUI.search(t)) else []
    fuori = []
    for nome, col_di in dette:
        radici = _CASELLE.get(nome)
        if not radici or nome in _SOLO_COL_DI and not col_di or any(nome in r.parole for r in via):   # «Telefono di Rossi» e' una voce dell'inventario
            return []
        titolo = next((n for radice in radici for n, _v in via[0].celle if any(p.startswith(radice) for p in _PAROLA.findall(liscio(n)))), "")
        if titolo and titolo not in fuori:
            fuori.append(titolo)
    return fuori


def _in_cifre(r: str) -> str:
    """Le ore e i numeri detti a parole, in cifre: «le sei meno un quarto» → «5:45», «half past five» → «5:30», «the one at 5pm» non e' il giorno 1."""
    r = re.sub(r"\b(the|this|that|which)\s{1,3}ones?\b", r"\1", r)
    r = " ".join(conti_detti.cifre(re.sub(r"\b[a-z]{3,6}\b", lambda m: _INGLESI.get(m[0], m[0]), r)).split())
    r = re.sub(r"\b(?:mezzanotte|midnight)\b", "alle 24", re.sub(r"\b(?:mezzogiorno|noon)\b", "alle 12", r))
    r = re.sub(r"\b(half|(?:a )?quarter) (past|to) (\d{1,2})\b", lambda m: f"{m[3]}:{30 if m[1] == 'half' else 15}" if m[2] == "past" else f"{(int(m[3]) - 1) % 24}:45", r)
    r = re.sub(r"\b(sei|\d{1,2}) meno (un quarto|[1-5]?\d)\b", lambda m: f"{(int(m[1].replace('sei', '6')) - 1) % 24}:{60 - (15 if m[2] == 'un quarto' else int(m[2]) or 60):02d}", r)
    r = re.sub(r"\b((?:alle|delle|dalle|ore|per le|verso le) (?:[01]?\d|2[0-3])) e (2[5-9]|[3-5]\d)\b(?! ?(?:euro|€))", r"\1:\2", r)
    r = re.sub(r"\b((?:alle|delle|dalle|ore|per le|verso le) (?:[01]?\d|2[0-3])),([0-5]\d)\b(?! ?(?:euro|€|%))", r"\1:\2", r)
    return re.sub(rf"\bprimo (?=(?:di )?(?:{_NOMI_MESI})\b)", "1 ", r)


def _codici(t: str) -> dict[str, str]:
    """{«a101»: «a-101»}"""
    return {re.sub(r"[/-]", "", m[0]): m[0] for m in _CODICE.finditer(t)}


def _numero(x: str) -> float | None:
    try:
        return round(float(x.replace(",", ".")), 2)
    except ValueError:
        return None


def _frasi(t: str) -> str:
    """I pezzi della richiesta che parlano di togliere, e quelli che raccontano il perche'. «Togli Rossi e segna che Bianchi ha pagato»: Bianchi non c'entra."""
    pezzi = [p for p in _TAGLI.split(t) if p and p.strip()]
    suoi = [p for p in pezzi if _TOGLI.search(p) or not _ALTRO.search(p)]
    return " . ".join(suoi) if any(_TOGLI.search(p) for p in suoi) else t


class Chiesto:
    """Quello che dicono le parole dell'utente di una riga: nomi, giorni, ore, numeri. «no»: quello che ha detto di lasciare."""

    def __init__(self, testo: str, titoli=(), oggi: datetime.date | None = None, dentro: bool = True, dove: str = ""):
        testo = testo[:6000].replace("’", "'")
        for nome in re.findall(r"[^/\\«»]+(?=\.\w{3,4}\b|»)", dove):   # «prenotazioni tennis.xlsx», foglio «Gennaio»: dicono dove, non quale riga
            testo = testo if liscio(nome).strip() in _MESI else re.sub(rf"(?i)(?<!\w){re.escape(nome.strip())}(?:\.\w{{3,4}})?(?!\w)", " foglio ", testo)
        testo = re.sub(r"(?i)\b[\w-]{1,60}\.(?:xlsx?|xlsm|csv|ods)\b", " foglio ", testo)
        self.no = Chiesto(m[1], titoli, oggi, False) if dentro and (m := _NON_LUI.search(testo)) else None   # «Marco, non Marco Testa»
        t = "\n".join(" ".join(liscio(r).split()) for r in (testo[:m.start()] + " " + testo[m.end():] if self.no else testo).splitlines())
        t = _frasi(t) if dentro else t
        if dentro and not self.no and (m := _NON_QUELLA.search(t)):   # «Rossi, non quello di Milano»: Milano e' quello da lasciare
            self.no = Chiesto(m[1] or m[2] or "", titoli, oggi, False)
            t = t[:m.start()] + " " + t[m.end():]
        self.testo = " ".join(t.split())
        cc = "\n".join(map(_in_cifre, t.splitlines()))
        self.righe, self.ore, self.date, self.soli, self.giorni, self.mesi, self.numeri = set(), [], set(), set(), set(), set(), set()
        self.limiti = False
        colonne = {p for x in titoli for p in _PAROLA.findall(liscio(str(x)))}
        if oggi and dentro:
            for m in re.finditer(r"\b(di oggi|per oggi|stasera|di stamattina|dopodomani|domani|domattina|di ieri|today's|tomorrow)\b", cc):
                g = oggi + datetime.timedelta({"dopodomani": 2, "domani": 1, "domattina": 1, "tomorrow": 1, "di ieri": -1}.get(m[1], 0))
                self.date.add((g.day, g.month))
        for cerca, metti in ((_RIGHE_N, self._riga), (_ORA_DETTA, self._ora), (_ORA_SCRITTA, self._ora_scritta), (_DATA_SCRITTA, self._data), (_DATA_A_PAROLE, self._data_a_parole), (_GIORNO_SOLO, self._giorno)):
            cc = cerca.sub(metti, cc)
        self.codici = _codici(cc)
        for m in re.finditer(r"[^\W\d_]{4,}", cc):
            if (g := _GIORNI.get(m[0])) is not None or m[0] in _MESI:
                if _LIMITE.search(cc[max(0, m.start() - 30):m.start()]):
                    self.limiti = True
                elif g is not None:
                    self.giorni.add(g)
                else:
                    self.mesi.add(_MESI[m[0]])
        for m in _NUMERO.finditer(cc):   # un numero piccolo da solo («siamo in 3») non dice quale riga; «campo 2», «numero 7» si'
            davanti = cc[max(0, m.start() - 30):m.start()]
            if (n := _numero(m[1])) is not None and (n >= 10 or _QUI_CONTA.search(davanti) or (p := _PAROLA.findall(davanti)) and p[-1] in colonne):
                self.numeri.add(n)
        negate = {m[1] for m in _NEGATE.finditer(t)}
        self.nomi = {p for p in _PAROLA.findall(t) if len(p) >= 3 and p not in quale_dei_due._COMUNI and p not in _GENERICHE and p not in _GIORNI and p not in _MESI and p not in colonne and p not in negate and not _TOGLI.fullmatch(p)
                     and not any(p in c for c in self.codici.values()) and not conti_detti.cifre(p).strip().isdigit()}
        frasi = [f for f in re.split(r"[;!?\n]|\.(?!\d)", t) if _TOGLI.search(f)] or [t]
        self.tante = any(_TANTE.search(f) for f in frasi)
        self.a_occhio = self.limiti or any(_A_OCCHIO.search(f) for f in frasi)
        self.quante = sum(len(_TOGLI.findall(f)) + len(re.findall(r"(?:,|\be|\bed|\band)\s{1,3}(?:anche\s{1,3}|pure\s{1,3})?(?:la|il|lo|l'|quell[ao]|una|un|uno|the|that)\b", f)) for f in frasi) or 1

    def _riga(self, m: re.Match) -> str:
        self.righe |= {int(x) for x in re.findall(r"\d+", m[1] + " " + (m[2] or ""))}
        if m[3] and int(m[1]) < int(m[3]) <= int(m[1]) + 5000:
            self.righe |= set(range(int(m[1]), int(m[3]) + 1))
        return " "

    def _ora(self, m: re.Match) -> str:
        if m[1] == "le" and not m[4] and not m[3] and re.match(r"\s{1,3}(?!del|di\b|e\b|o\b|che\b|non\b|in\b|al|ma\b|per\b|sul|dal|nel|dop|ogg|dom)[^\W\d_]{4,}", m.string[m.end():m.end() + 24]):
            return m[0]   # «le 5 prenotazioni di»: quante sono, non a che ora
        n = {"una": 1, "sei": 6}.get(m[2]) or int(m[2])
        if n > 24:
            return m[0]
        if _LIMITE.search(m.string[max(0, m.start() - 20):m.start()]) or m[1] == "dalle":
            self.limiti = True
            return " "
        minuti = int(m[3]) if m[3] else {"mezza": 30, "mezzo": 30, "half": 30, "un quarto": 15, "quarto": 15, "tre quarti": 45}.get(m[4] or "")
        dopo, mattina = bool(re.search(r"pomer|sera|notte|p\.?m|afternoon|evening", m[5] or "")), bool(re.search(r"mattin|a\.?m|morning", m[5] or ""))
        self.ore.append((frozenset({n % 24} if n > 12 or mattina else {n % 12 + 12} if dopo else {n, n + 12} if n < 12 else {12, 0}), minuti))
        return " "

    def _ora_scritta(self, m: re.Match) -> str:
        n = int(m[1])
        self.ore.append((frozenset({n, n + 12} if 0 < n < 8 else {n}), int(m[2])))   # «alle 5:30» del pomeriggio
        return " "

    def _messa(self, m: re.Match, g: int, me: int) -> str:
        if not 1 <= g <= 31 or not 1 <= me <= 12:
            return m[0]
        if _LIMITE.search(m.string[max(0, m.start() - 30):m.start()]) or re.match(r"\s{0,3}(?:-|–|al|to)\s{0,3}\d", m.string[m.end():m.end() + 12]):
            self.limiti = True
        else:
            self.date.add((g, me))
        return " "

    def _data(self, m: re.Match) -> str:
        return m[0] if len(m[1]) == 3 or len(m[1]) == 4 and not m[3] else self._messa(m, *((int(m[3]), int(m[2])) if len(m[1]) == 4 else (int(m[1]), int(m[2]))))

    def _data_a_parole(self, m: re.Match) -> str:
        return self._messa(m, int(m[1] or m[5]), _MESI[m[2] or m[4]])

    def _giorno(self, m: re.Match) -> str:
        n = int(m[1])
        if not 1 <= n <= 31:
            return m[0]
        if _LIMITE.search(m.string[max(0, m.start() - 30):m.start(1)]) or re.match(r"\s{0,3}(?:-|–|al)\s{0,3}\d", m.string[m.end():m.end() + 12]):
            self.limiti = True
        else:
            self.soli.add(n)
        return m[0][:m.start(1) - m.start()]   # «sabato 9»: sabato resta

    def __bool__(self) -> bool:
        return bool(self.nomi or self.giorni or self.date or self.soli or self.mesi or self.ore or self.numeri or self.codici)


def celle(riga: str) -> list[tuple[str, str]]:
    """«Giorno: sabato 9 gennaio | Ora: 17:00» → [("Giorno", "sabato 9 gennaio"), ("Ora", "17:00")]."""
    fuori = []
    for pezzo in str(riga or "").split(" | "):
        nome, segno, valore = pezzo.partition(": ")
        fuori.append((nome.strip(), valore.strip()) if segno else ("", pezzo.strip()))
    return fuori


class Riga:
    """Una riga del foglio, com'e' scritta, e che cosa dice."""

    def __init__(self, n: int, testo: str, dove: str = ""):
        self.n, self.testo, self.dove = n, " ".join(str(testo or "").split()), dove
        self.celle = celle(self.testo)
        self.date, self.giorni, self.ore, self.numeri, self.parole, self.codici = set(), set(), set(), set(), set(), set()
        for nome, v in self.celle:
            t = liscio(v)
            self.parole |= set(_PAROLA.findall(t))
            self.codici |= set(_codici(t))
            self.giorni |= {_GIORNI[p] for p in _PAROLA.findall(t) if p in _GIORNI}
            date = [(int(m[3]), int(m[2]), int(m[1])) if len(m[1]) == 4 and m[3] else (int(m[1]), int(m[2]), int(m[3] or 0)) for m in _DATA_SCRITTA.finditer(t) if len(m[1]) != 3]
            date += [(int(m[1] or m[5]), _MESI[m[2] or m[4]], int(m[3] or 0)) for m in _DATA_A_PAROLE.finditer(t)] + [(int(m[1]), _CORTI[m[2]], int(m[3] or 0)) for m in _DATA_CORTA.finditer(t)]
            date = [(g, me, a) for g, me, a in date if 1 <= g <= 31 and 1 <= me <= 12]
            for g, me, a in date:
                self.date.add((g, me))
                if a:
                    try:
                        self.giorni.add(datetime.date(a if a > 99 else 2000 + a, me, g).weekday())
                    except ValueError:
                        pass
            ore = {(int(m[1]), int(m[2])) for m in _ORA_SCRITTA.finditer(t)} | ({(int(m[1]), int(m[2])) for m in _ORA_COL_PUNTO.finditer(t)} if not date and re.search(r"\bor[ae]\b|orari|\btime\b|inizi|dalle|hour|start", liscio(nome)) else set())
            if not ore and re.fullmatch(r"\d{1,2}", t) and re.search(r"\bor[ae]\b|orari|\btime\b|inizi|dalle|hour|start", liscio(nome)) and int(t) < 24:
                ore = {(int(t), 0)}
            self.ore |= ore
            if not date and not ore:
                self.numeri |= {n for x in re.findall(r"\d{1,9}(?:[.,]\d{1,3}){0,4}", v) if (n := _numero(re.sub(r"[.,](?=\d{3}(?:\D|$))", "", x))) is not None}

    def dice(self, q: Chiesto) -> frozenset:
        """Quali delle cose dette dall'utente ci sono in questa riga."""
        fuori = {("nome", p) for p in q.nomi if p in self.parole} | {("circa", p) for p in q.nomi if p not in self.parole and len(p) >= 5 and any(_quasi(w, p) for w in self.parole)}
        fuori |= {("giorno", g) for g in q.giorni & self.giorni} | {("data", d) for d in q.date & self.date} | {("sola", n) for n in q.soli if any(g == n for g, _m in self.date)}
        fuori |= {("mese", me) for me in q.mesi if any(m == me for _g, m in self.date)} | {("numero", n) for n in q.numeri & self.numeri} | {("codice", x) for x in q.codici if x in self.codici}
        for i, (ore, minuti) in enumerate(q.ore):
            if any(h % 24 in {o % 24 for o in ore} and (minuti is None or m == minuti) for h, m in self.ore):
                fuori.add(("ora", i))
                if any(m == (minuti or 0) for h, m in self.ore if h % 24 in {o % 24 for o in ore}):
                    fuori.add(("in punto", i))
        return frozenset(fuori)

    def corta(self) -> str:
        return " | ".join(v for _n, v in self.celle if v)[:200]


def _quasi(w: str, p: str) -> bool:
    return len(w) >= 4 and w[0] == p[0] and abs(len(w) - len(p)) <= 1 and difflib.SequenceMatcher(None, w, p).ratio() >= 0.86


def _confronta(righe: list[Riga], q: Chiesto) -> dict[Riga, frozenset]:
    """Quello che dice ogni riga. Un nome quasi uguale vale solo se quello uguale non c'e': «Grasi» e' Grassi, ma «Rossi» non e' Rosso se Rossi c'e'."""
    dette = {r: r.dice(q) for r in righe}
    esatti = {p for d in dette.values() for che, p in d if che == "nome"}
    return {r: frozenset(("nome", p) if che == "circa" else (che, p) for che, p in d if che != "circa" or p not in esatti) for r, d in dette.items()}


def righe_dette(testo, dove: str = "") -> list[Riga]:
    """Le righe che il PC dice di togliere, o di aver tolto: «- riga 7: Giorno: sabato 9 gennaio | Ora: 17:00…»."""
    return [Riga(int(m[1]), m[2], dove) for m in re.finditer(r"(?m)^- riga (\d{1,7}): (.*)$", str(testo or ""))]


def _dove(testo) -> str:
    """«Desktop/prenotazioni tennis.xlsx, foglio «Gennaio»»: il foglio di cui parla il PC."""
    m = re.search(r" in ([^\n]{1,300}?, foglio «[^»\n]{0,80}»)", str(testo or "")[:700])
    return m[1] if m else ""


# ------------------------------------------------------------------ che cosa ha detto l'utente

def _scelta(detto: str, domanda: str) -> str:
    """«Il secondo», «la 2», «l'ultimo»: la voce della domanda di cui parla. "" = nessuna."""
    voci, t = [v.strip() for v in re.findall(r"(?m)^\s{0,6}(?:[-•*]|\d{1,2}[.)])\s{1,3}(\S.{1,200})$", domanda[-3000:])], liscio(detto)
    if not voci or len(t.split()) > 6:
        return ""
    if (m := re.fullmatch(r"\W*(?:il|la|numero|opzione|scelta|n\.?|the)?\s{0,3}(\d{1,2})\W*", t)) and 0 < int(m[1]) <= len(voci):
        return voci[int(m[1]) - 1]
    return next((voci[i] for radice, i in _ORDINALI.items() if re.search(rf"\b{radice}\w*", t) and -len(voci) <= i < len(voci)), "")


def parole(stato: dict) -> tuple[str, str]:
    """(la risposta alla domanda di Jack, tutto quello che dice quale riga). «Marco sabato non viene, toglilo» … «Marco Grassi, quello delle cinque»: conta l'una e l'altra, e la risposta di piu'."""
    if stato.get("richiesta_intera"):
        return "", str(stato["richiesta_intera"])
    detto = estranei._richiesta(stato)
    prima = [(chi, t) for chi, t in (stato.get("detti_prima") or [])[-6:] if isinstance(t, str)]
    domanda = prima[-1][1][-2500:] if prima and prima[-1][0] == "assistant" else ""
    if "?" not in domanda:
        return "", detto
    nomi = {p for p in _PAROLA.findall(liscio(detto)) if len(p) >= 3 and p not in quale_dei_due._COMUNI and p not in _GENERICHE and not _TOGLI.fullmatch(p)}
    if _TOGLI.search(liscio(detto)) and nomi and not nomi & set(_PAROLA.findall(liscio(domanda))):   # «Fatto. Altro?» «Togli Bianchi»: e' una richiesta nuova
        return "", detto
    sue = [t[-1500:] for chi, t in prima if chi == "user"][-2:]
    risposta = f"{detto}\n{domanda if _AFFERMA.match(liscio(detto)) else _scelta(detto, domanda)}"   # «si'»: a quello che gli aveva chiesto Jack
    return risposta, "\n".join([*sue, risposta])


# ------------------------------------------------------------------ prima di togliere

def _originale(n: int, tolte: list[int]) -> int:
    """Il numero che aveva la riga n prima che ne sparissero altre: tolta la 7, la 8 e' diventata la 7."""
    for x in sorted(tolte):
        n += x <= n
    return n


def _adesso(n: int, tolte: list[int]) -> int:
    """Il numero di oggi della riga che era la n, dopo che ne sono sparite altre."""
    return n - sum(1 for x in tolte if x < n)


def _pronta(a: dict, n: int) -> str:
    file = a.get("file") if isinstance(a.get("file"), list) else [str(a.get("file") or "")]
    return pronti_fogli._json({"file": file, **({"cartella": a["cartella"]} if a.get("cartella") else {}), **({"foglio": a["foglio"]} if a.get("foglio") else {}), "che": "togli", "quale": f"riga {n}"})


def _gia_tolta(r: Riga, tolte: list[Riga]) -> str:
    return (f"NON FATTO: quello che ha chiesto l'utente e' gia' fatto, ho tolto {'; '.join(f'«{t.corta()}»' for t in tolte[-3:])}. Questa («{r.corta()}») non l'ha chiesta: lasciala dov'e'. "
            "Adesso rispondi all'utente: che cosa hai tolto, e che il resto del foglio e' com'era.")


class _Giudizio:
    """Le righe a confronto con le parole dell'utente. La risposta alla domanda di Jack conta piu' della prima richiesta: «No, quello di domenica»."""

    def __init__(self, righe: list[Riga], tutto: Chiesto, risposta: Chiesto):
        self.t, self.r = _confronta(righe, tutto), _confronta(righe, risposta)

    def meglio(self, x: Riga, r: Riga) -> bool:
        return self.r[x] > self.r[r] or self.r[x] >= self.r[r] and self.t[x] > self.t[r]

    def pari(self, x: Riga, r: Riga) -> bool:
        return self.r[x] == self.r[r] and self.t[x] == self.t[r]

    def niente(self, r: Riga) -> bool:
        return not self.t[r] and not self.r[r]


async def _altre(a: dict, chiedi, r: Riga, dice: frozenset, q: Chiesto) -> list[Riga]:
    """Le altre righe del foglio che possono essere quella detta: con gli stessi nomi, lo stesso giorno, lo stesso numero. Se questa non dice niente, quelle coi nomi che ha detto lui."""
    async def cerca(testo: str) -> list[Riga]:
        esito = await chiedi({**{k: v for k, v in a.items() if k not in ("tranne", "quale")}, "quale": testo, "tutte": True, "prova": True})
        return righe_dette(esito.get("testo")) if esito.get("ok") and esito.get("prova") else []
    nomi = {p for che, p in dice if che == "nome"}
    if nomi:
        giuste = " ".join(dict.fromkeys(w for _n, v in r.celle for w in re.findall(r"[^\W\d_]+", v) if liscio(w) in nomi or any(len(p) >= 5 and _quasi(liscio(w), p) for p in nomi)))[:200]
        if isinstance(a.get("quale"), str) and a.get("tutte") is not True and set(liscio(a["quale"]).split()) <= set(liscio(giuste).split()):   # l'ha appena cercata con quelle parole, e ce n'e' una: un giro in meno verso il PC
            return []
        trovate = await cerca(giuste)
        if len(trovate) >= 8 and (giorno := next((n for n, g in _GIORNI.items() if g in q.giorni), "")):   # il PC ne racconta otto: si stringe col giorno
            trovate += await cerca(f"{giuste} {giorno}")
        return trovate
    if any(che in ("giorno", "data", "sola", "mese", "ora", "in punto", "numero", "codice") for che, _x in dice):
        cella = next((v for n, v in r.celle if Riga(0, f"{n}: {v}").dice(q)), "")
        return await cerca(cella[:200]) if cella else []
    numeri = [str(int(n)) if n == int(n) else f"{n:.2f}".replace(".", ",") for n in sorted(q.numeri)]
    codici = [p for x, scritto in q.codici.items() for p in dict.fromkeys((scritto, re.sub(r"(?<=[a-z])(?=\d)|(?<=\d)(?=[a-z])", "-", x)))]   # «a102» nel foglio e' «A-102»
    for p in (codici + sorted(q.nomi, key=len, reverse=True) + numeri + [f"{h:02d}:{m or 0:02d}" for ore, m in q.ore for h in sorted(ore, reverse=True)])[:4]:
        if trovate := await cerca(p):
            return trovate
    return []


async def prima(stato: dict, a: dict, chiedi) -> tuple[str, bool]:
    """(il motivo per non togliere, se prima l'utente deve vedere quale riga sparirebbe). chiedi(argomenti): il PC, che con «prova» dice soltanto."""
    risposta, tutto = parole(stato)
    esito = await chiedi({**a, "prova": True}) if tutto.strip() else {}
    if not esito.get("ok") or not esito.get("prova") or not (via := righe_dette(esito.get("testo"), dove := _dove(esito.get("testo")))):
        return "", False   # il motivo lo dice il PC, quando ci prova
    oggi = datetime.datetime.now(promemoria.fuso_da_preferenze(stato.get("prefs") or {})).date()
    titoli = {n for r in via for n, _v in r.celle if n}
    q, u = Chiesto(tutto, titoli, oggi, dove=dove), Chiesto(risposta, titoli, oggi, dove=dove)
    if vuote := _solo_caselle(q, via):
        quale = [f"riga {r.n}" for r in via]
        pronta = pronti_fogli._json({**{k: v for k, v in a.items() if k in ("file", "cartella", "foglio") and v}, "che": "scrivi", "quale": quale[0] if len(quale) == 1 else quale, "colonna": vuote[0], "valore": ""})
        return (f"NON FATTO: l'utente vuole togliere solo {' e '.join(f'«{c}»' for c in vuote)}, non la riga («{via[0].corta()}»), che deve restare. Svuota la casella: pc_foglio con {pronta}" +
                (f", poi lo stesso con {' e '.join(f'«{c}»' for c in vuote[1:])}" if vuote[1:] else "")), False
    if risposta and u:
        q.tante, q.a_occhio = u.tante or q.tante and not (u.nomi or u.ore or u.giorni or u.date), u.a_occhio or q.a_occhio
    file, _f, foglio = dove.partition(", foglio «")
    tolte = [t for t in stato.get("righe_tolte") or [] if t.dove == dove or t.dove.partition(", foglio «")[0] == file and liscio(foglio.rstrip("»")).strip() not in liscio(tutto)]   # tolto da «Gennaio», e adesso da «Febbraio», che nessuno ha nominato
    numeri = [t.n for t in tolte if t.dove == dove]
    if q.righe and not q.nomi:   # «la riga 12», «le righe 12 e 14»
        if {_originale(r.n, numeri) for r in via} <= q.righe or any(q.righe & r.numeri for r in via):
            return "", False
        if not (mancano := sorted(q.righe - set(numeri))):
            return _gia_tolta(via[0], tolte), False
        return (f"NON FATTO: l'utente ha detto {'la riga ' if len(q.righe) == 1 else 'le righe '}{', '.join(map(str, sorted(q.righe)[:12]))}, e questa e' «{via[0].corta()}»." +
                (f" Togliendone altre i numeri sono scalati: la {mancano[0]} adesso e' la {_adesso(mancano[0], numeri)}." if numeri else "") + f" Quella giusta: {_pronta(a, _adesso(mancano[0], numeri))}"), False
    g, altre = _Giudizio([*via, *tolte], q, u), []
    if not (g.niente(via[0]) and q.tante) and not q.a_occhio:
        for r in via[:2]:
            altre += [x for x in await _altre(a, chiedi, r, g.t[r] | g.r[r], q) if x.testo not in {y.testo for y in (*via, *altre)}]
        g = _Giudizio([*via, *tolte, *altre], q, u)
    if q.no and (no := next((r for r in via if _e_quella(r, q.no)), None)):   # «non quello di Milano»: e' proprio lei
        giuste = [x for x in altre if not _e_quella(x, q.no) and g.t[x] >= g.t[no]]
        return (f"NON FATTO: la riga {no.n} («{no.corta()}») e' quella che l'utente ha detto di lasciare («{q.no.testo[:60]}»)." +
                (f" Quella giusta e' la riga {giuste[0].n}, «{giuste[0].corta()}»: {_pronta(a, giuste[0].n)}" if len(giuste) == 1 else " Guarda le altre; se non e' chiaro quale vuole, chiediglielo.")), False
    ancora = [x for x in (*via, *altre) if not (q.no and _e_quella(x, q.no))]
    scelte: list[Riga] = []
    for r in via:
        migliori = [x for x in (*ancora, *tolte) if x is not r and g.meglio(x, r) and (not q.tante or any(che in ("giorno", "data", "sola", "ora", "mese") for che, _x in (g.t[x] | g.r[x]) - g.t[r] - g.r[r]))]
        migliori = [x for x in migliori if not any(g.meglio(y, x) for y in migliori)]
        if migliori and any(x in tolte for x in migliori):
            return _gia_tolta(r, tolte), False
        if len(migliori) == 1 or migliori and q.tante:
            x = migliori[0]
            return f"NON FATTO: la riga {r.n} («{r.corta()}») non e' quella che ha detto l'utente. E' la riga {x.n}, «{x.corta()}»: {_pronta(a, x.n)}", False
        if migliori:
            scelte = migliori
            break
    if tolte and not q.tante:
        for r in via:
            if g.niente(r) and len(tolte) >= q.quante or not g.niente(r) and any(g.t[r] <= g.t[t] and g.r[r] <= g.r[t] for t in tolte):
                return _gia_tolta(r, tolte), False
    if not q.tante and not q.a_occhio and not quale_dei_due._NON_IMPORTA.search(liscio(tutto)):
        for r in () if scelte else via:
            if not g.niente(r) and len(uguali := [x for x in ancora if g.pari(x, r) and (x is r or x.testo != r.testo)]) > 1 and not _lo_sa(stato, r, uguali):
                scelte = uguali
                break
        if scelte and (no := _quale(stato, tutto, scelte, g)):
            return no, False
    if q.a_occhio or q.righe and {_originale(r.n, numeri) for r in via} <= q.righe:
        return "", False
    mute = [g.niente(r) for r in via]
    if q.tante:   # «chi non ha pagato», «svuota la settimana»: chi sono lo sa il foglio. Ma se due le ha nominate e una no, la terza la vede lui
        return "", any(mute) and not all(mute)
    return "", any(mute) and not _nominate_prima(stato, via, titoli) or any(_contro(r, q, g) for r in via)


def _e_quella(r: Riga, no: Chiesto) -> bool:
    """La riga dice tutto quello che l'utente ha detto di lasciare."""
    dice = _confronta([r], no)[r]
    che = {c for c, _x in dice}
    return bool(dice) and {p for c, p in dice if c == "nome"} >= no.nomi and (not no.giorni or "giorno" in che) and (not no.ore or "ora" in che) and (not (no.date or no.soli) or bool(che & {"data", "sola"})) and (not no.numeri or "numero" in che)


def _contro(r: Riga, q: Chiesto, g: _Giudizio) -> bool:
    """Ha detto sabato, e questa e' di lunedi'; ha detto alle cinque, e questa e' delle dieci."""
    che = {c for c, _x in g.t[r] | g.r[r]}
    return bool(q.giorni and r.giorni and "giorno" not in che and not q.date or (q.date or q.soli) and r.date and not che & {"data", "sola"} or q.ore and r.ore and "ora" not in che)


def _lo_sa(stato: dict, r: Riga, uguali: list[Riga]) -> bool:
    """L'aveva detto prima nella chat: «Marco Grassi viene sabato alle cinque»."""
    q = Chiesto("\n".join(t[-2000:] for chi, t in (stato.get("detti_prima") or [])[-8:] if chi == "user" and isinstance(t, str)), dentro=False)
    g = _confronta(uguali, q)
    return all(g[r] > g[x] for x in uguali if x is not r)


def _nominate_prima(stato: dict, via: list[Riga], titoli) -> bool:
    """«Chi c'e' sabato alle cinque?» «Marco Grassi.» «Ok, toglilo»: la riga l'hanno nominata un momento prima, lui o Jack."""
    q = Chiesto("\n".join(t[-2000:] for _chi, t in (stato.get("detti_prima") or [])[-3:] if isinstance(t, str)), titoli, dentro=False)
    g = _confronta(via, q)
    return all(any(che == "nome" for che, _x in g[r]) for r in via)


def _quale(stato: dict, tutto: str, scelte: list[Riga], g: _Giudizio) -> str:
    """Le righe che vanno bene uguale: la domanda per l'utente."""
    detti = g.t[scelte[0]] | g.r[scelte[0]]
    chi = {p for che, p in detti if che == "nome"} or {p for p in _PAROLA.findall(liscio(tutto)) if p in _GIORNI and any(che == "giorno" and x == _GIORNI[p] for che, x in detti)}
    if not chi:
        return ""
    belle = [quale_dei_due._descritta([v for _n, v in x.celle], [[v for _n, v in y.celle] for y in scelte if y is not x], [n for n, _v in x.celle], chi) for x in scelte]
    if len(scelte) <= 6 and len(set(belle)) == len(belle) and (no := quale_dei_due._chiedi(stato, tutto, chi, belle, frozenset(belle))):
        return no
    return (f"NON FATTO: quello che ha detto l'utente sta in {len(scelte)} righe, e non ha detto quale: " + "; ".join(f"riga {x.n}, «{x.corta()}»" for x in scelte[:8]) + ". Non scegliere tu: chiediglielo, e intanto non togliere niente.")


# ------------------------------------------------------------------ dopo

def segna(stato: dict, azione: str, a: dict, esito: dict) -> None:
    """Le righe tolte in questa richiesta; con «annulla» sono tornate."""
    if azione == "annulla":
        stato.pop("righe_tolte", None)
    elif azione == "foglio" and a.get("che") == "togli":
        testo = str(esito.get("testo") or "")
        dove, tolte = _dove(testo), stato.setdefault("righe_tolte", [])
        numeri = [t.n for t in tolte if t.dove == dove]
        nuove = righe_dette(testo, dove)
        for r in nuove:
            r.n = _originale(r.n, numeri)
        tolte += nuove
