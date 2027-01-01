"""I file che si aprono con un'altra app: gli eventi per il calendario (.ics), i contatti per la rubrica (.vcf) e le tabelle per gli altri programmi (.csv) (31/12/2026).

Prima Jack sapeva fare solo Word, Excel, PDF e testo: i turni o le partite del mese li scriveva in chat, e l'utente li ricopiava uno per uno nel calendario. Un file .ics si tocca
e gli eventi entrano tutti insieme, anche senza collegare nessun account; un .vcf fa lo stesso con la rubrica.
L'AI scrive solo una tabella (documenti.crea, «tabella»), con i nomi delle colonne nella prima riga; date, ore e ripetizioni le mette in regola il programma. Quello che non si capisce
non si inventa: ValueError con la riga da correggere, che torna all'AI."""
from __future__ import annotations

import csv as _csv
import datetime
import io
import re
import unicodedata
import uuid

MASSIMO = 500   # eventi o contatti in un file

_MESI = {m: i for i, nomi in enumerate(("gennaio gen january jan", "febbraio feb february", "marzo mar march", "aprile apr april", "maggio mag may", "giugno giu june jun", "luglio lug july jul",
                                       "agosto ago august aug", "settembre set sett september sep", "ottobre ott october oct", "novembre nov november", "dicembre dic december dec"), 1) for m in nomi.split()}
_GIORNI = {"lun": "MO", "mar": "TU", "mer": "WE", "gio": "TH", "ven": "FR", "sab": "SA", "dom": "SU", "mon": "MO", "tue": "TU", "wed": "WE", "thu": "TH", "fri": "FR", "sat": "SA", "sun": "SU"}
_ORDINE = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")
_COLONNE_EVENTI = {
    "titolo": "titolo evento nome cosa oggetto attivita impegno descrizione title event summary name what", "data": "data giorno quando date day datainizio startdate",
    "inizio": "inizio ora orario oradiinizio orainizio dalle alle start time starttime", "fine": "fine orafine oradifine finoalle end endtime", "datafine": "datafine finoal al enddate",
    "luogo": "luogo dove posto indirizzo sede location where place", "note": "note nota dettagli notes details", "ripeti": "ripeti ripetizione ripete siripete frequenza repeat recurrence",
    "avviso": "avviso promemoria avvisa reminder alert alarm"}
_COLONNE_CONTATTI = {
    "nome": "nome nomeecognome nomecompleto contatto persona cliente name fullname nominativo", "cognome": "cognome surname lastname", "telefono": "telefono cellulare numero tel cell telefono1 mobile phone numeroditelefono",
    "telefono2": "telefono2 altrotelefono fisso casa telefonofisso ufficio homephone workphone", "email": "email mail posta indirizzoemail postaelettronica", "azienda": "azienda ditta societa organizzazione company",
    "ruolo": "ruolo mansione lavoro role job title", "indirizzo": "indirizzo via residenza address", "compleanno": "compleanno datadinascita nascita natoil birthday", "sito": "sito sitoweb web website url",
    "note": "note nota notes"}


def _nudo(testo) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", str(testo or "").lower()) if c.isalnum())


def _voci(righe: list[list], colonne: dict[str, str], serve: str) -> list[dict]:
    """Le righe della tabella come {campo: testo}. La prima riga sono i nomi delle colonne."""
    campo_di = {n: campo for campo, nomi in colonne.items() for n in nomi.split()}
    testa, visti = [], set()
    for c in righe[0] if righe else []:
        detta = re.sub(r"\(.*?\)|\b(?:gg|dd|g{1,2}|mm|hh)\s?[/.:-]\s?[a-zA-Z]{1,4}(?:\s?[/.:-]\s?[a-zA-Z]{1,4})?\b", "", str(c), flags=re.I)   # «Data gg/mm/aaaa», com'e' scritto nella descrizione dello strumento (1/1/2027)
        campo = campo_di.get(_nudo(detta.split("(")[0]), "")
        testa.append(campo if campo not in visti else "")
        visti.add(campo)
    if serve not in testa:
        raise ValueError(f"nella «tabella» la prima riga sono i nomi delle colonne, e ci vuole «{serve.capitalize()}». Le colonne che valgono: {', '.join(k.capitalize() for k in colonne)}.")
    voci = []
    for r in righe[1:]:
        v = {campo: re.sub(r"[ \t]+", " ", str(c if c is not None else "")[:2000 if campo == "note" else 250]).strip() for campo, c in zip(testa, r) if campo}
        # «[da definire]», «-»: una casella che non si sa resta vuota, non finisce nel calendario.
        v = {k: x for k, x in v.items() if x and not re.fullmatch(r"\[[^\]]*\]|[-–—./?]+|n\.?d\.?|n/a", x, re.I)}
        if v:
            voci.append(v)
    if not voci:
        raise ValueError("sotto i nomi delle colonne non c'è nessuna riga: scrivile, una per ogni voce.")
    if len(voci) > MASSIMO:
        raise ValueError(f"sono {len(voci)} righe e in un file ce ne stanno {MASSIMO}: dividile in più file.")
    return voci


def _giorno(testo: str) -> datetime.date | None:
    t = str(testo or "").lower()
    if m := re.search(r"\b(\d{4})-(\d{1,2})-(\d{1,2})", t):
        a, me, g = map(int, m.groups())
    elif m := re.search(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})\b", t):
        g, me, a = map(int, m.groups())
        a += 2000 if a < 100 else 0
    elif (m := re.search(r"\b(\d{1,2})[°º]?\s+([a-z]{3,9})\.?\s+(\d{4})\b", t)) and m[2] in _MESI:
        g, me, a = int(m[1]), _MESI[m[2]], int(m[3])
    else:
        return None
    try:
        return datetime.date(a, me, g) if 1900 <= a <= 2100 else None
    except ValueError:
        return None


def _ora(testo: str) -> datetime.time | None:
    t = str(testo or "").lower().strip()
    m = re.search(r"(?:^|[t\s])([01]?\d|2[0-4])[:.,h]([0-5]\d)(?!\d|[./-]\d)", t) or re.fullmatch(r"(?:alle |dalle |ore |h )?\s*([01]?\d|2[0-4])(?:\s*h)?()", t)
    if not m:
        return None
    return datetime.time(int(m[1]) % 24, int(m[2] or 0))


def _pulito(testo: str) -> str:
    return re.sub(r"\r\n?|\n", "\\\\n", str(testo).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,"))


def _righe(righe: list[str]) -> bytes:
    """Ogni riga al massimo 75 byte, come vogliono i due formati: quella dopo comincia con uno spazio. Mai a meta' di una lettera accentata."""
    fuori = []
    for r in righe:
        pezzo, lungo = "", 0
        for c in r:
            n = len(c.encode("utf-8"))
            if lungo + n > 73:
                fuori.append(pezzo)
                pezzo, lungo = " ", 1
            pezzo, lungo = pezzo + c, lungo + n
        fuori.append(pezzo)
    return ("\r\n".join(fuori) + "\r\n").encode("utf-8")


def _regola(testo: str, giorno: datetime.date, con_ora: bool) -> tuple[str, datetime.date]:
    """(«FREQ=WEEKLY;BYDAY=MO,TH», il primo giorno). «ogni lunedì e giovedì» che parte di martedì comincia dal primo giovedì."""
    t = "".join(c for c in unicodedata.normalize("NFKD", testo.lower()) if not unicodedata.combining(c))
    if re.fullmatch(r"\W*(?:no|mai|non si ripete|una volta(?: sola)?|never|once)\W*", t):
        return "", giorno
    fine = _giorno(t)
    volte = re.search(r"\b(\d{1,3})\s*(?:volte|times|incontri|lezioni)", t)
    prima = re.split(r"\b(?:fino|until|per \d)", t)[0]
    ogni = re.search(r"\bogni (\d{1,2}|due|tre|quattro)\s", prima)
    passo = {"due": 2, "tre": 3, "quattro": 4}.get(ogni[1]) or int(ogni[1]) if ogni else 1
    giorni = sorted({_GIORNI[g[:3]] for g in re.findall(r"\b(lun\w*|mar(?:t\w*)?\b|mer\w*|gio(?:v\w*)?\b|ven\w*|sab\w*|dom\w*|(?:mon|tues|wednes|thurs|fri|satur|sun)days?)", prima)}, key=_ORDINE.index)
    if re.search(r"\bferial|\bweekday|lun\w* ?(?:-|–|al|a) ?ven", prima):
        giorni = list(_ORDINE[:5])
    if giorni:
        regola = "FREQ=WEEKLY" + (f";INTERVAL={passo}" if passo > 1 else "") + ";BYDAY=" + ",".join(giorni)
        while _ORDINE[giorno.weekday()] not in giorni:
            giorno += datetime.timedelta(days=1)
    elif m := re.search(r"giorn|quotidian|dail|day|settiman|week|mes[ei]|mensil|month|ann[oi]|annual|year", prima):
        come = "DAILY" if m[0] in ("giorn", "quotidian", "dail", "day") else "WEEKLY" if m[0] in ("settiman", "week") else "MONTHLY" if m[0] in ("mese", "mesi", "mensil", "month") else "YEARLY"
        regola = f"FREQ={come}" + (f";INTERVAL={passo}" if passo > 1 else "")
    else:
        raise ValueError(f"«Ripeti»: «{testo[:60]}» non si capisce. Scrivi per esempio «ogni settimana», «ogni lunedì e giovedì fino al 30/06/2027», «ogni mese per 10 volte».")
    if fine and fine < giorno:
        raise ValueError(f"«Ripeti»: «{testo[:60]}» finisce prima di cominciare.")
    return regola + (f";UNTIL={fine:%Y%m%d}" + ("T235959" if con_ora else "") if fine else f";COUNT={int(volte[1])}" if volte and int(volte[1]) else ""), giorno


def _avviso(testo: str) -> str:
    m = re.search(r"(\d{1,3}|un'?|una|mezz['’ ]?)\s*(min|or|h\b|giorn|day|settiman|week)", testo.lower())
    if not m:
        return "PT30M" if re.match(r"\W*s[iì]", testo.lower()) else ""
    n, che = int(m[1]) if m[1].isdigit() else 0 if m[1].startswith("mezz") else 1, m[2]
    if not n:
        return "PT30M"
    return f"PT{n}M" if che == "min" else f"PT{n}H" if che in ("or", "h") else f"P{n}D" if che in ("giorn", "day") else f"P{n}W"


def calendario(righe: list[list], titolo: str = "") -> bytes:
    """Un file .ics. Le ore restano quelle scritte, in qualunque posto si apra il calendario: «alle 18:30» e' alle 18:30 di chi lo apre."""
    adesso = datetime.datetime.now(datetime.timezone.utc)
    fuori = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Jack//Calendario//IT", "CALSCALE:GREGORIAN", "METHOD:PUBLISH"] + ([f"X-WR-CALNAME:{_pulito(titolo)}"] if titolo else [])
    for n, v in enumerate(_voci(righe, _COLONNE_EVENTI, "data"), 1):
        nome = v.get("titolo") or titolo
        if not nome:
            raise ValueError(f"riga {n}: manca il titolo dell'evento.")
        giorno = _giorno(v.get("data", ""))
        if not giorno:
            raise ValueError(f"riga {n} («{nome[:40]}»): la data «{v.get('data', '')[:30]}» non si capisce. Scrivila col giorno, il mese e l'anno: 12/01/2027.")
        dalle, alle = v.get("inizio", ""), v.get("fine", "")
        if not alle and (m := re.match(r"([^-–—]{1,20}?) ?(?:-|–|—|\balle\b|\ba\b) ?(\d[^\n]{0,20})$", re.sub(r"^dalle ", "", " ".join(dalle.split()), flags=re.I))) and _ora(m[1]) and _ora(m[2]):   # «18:30-20:00»
            dalle, alle = m[1], m[2]
        ora = _ora(dalle) if dalle else _ora(v["data"])
        if dalle and not ora and not re.search(r"tutto il giorno|all day|giornata", dalle, re.I):
            raise ValueError(f"riga {n} («{nome[:40]}»): l'ora «{dalle[:20]}» non si capisce. Scrivila così: 18:30.")
        regola, partenza = _regola(v["ripeti"], giorno, bool(ora)) if v.get("ripeti") else ("", giorno)
        ultimo = _giorno(v.get("datafine", "")) or _giorno(alle)
        if ultimo and ultimo < giorno:
            raise ValueError(f"riga {n} («{nome[:40]}»): finisce prima di cominciare.")
        dura = (ultimo - giorno).days if ultimo else 0
        fuori += ["BEGIN:VEVENT", f"UID:{uuid.uuid4().hex}@jack", f"DTSTAMP:{adesso:%Y%m%dT%H%M%SZ}"]
        if ora:
            da = datetime.datetime.combine(partenza, ora)
            fino_a = _ora(alle) if alle else None
            if alle and not fino_a and not _giorno(alle):
                raise ValueError(f"riga {n} («{nome[:40]}»): l'ora di fine «{alle[:20]}» non si capisce. Scrivila così: 20:00.")
            a = datetime.datetime.combine(partenza + datetime.timedelta(days=dura), fino_a) if fino_a else da + datetime.timedelta(days=dura, hours=1)
            a += datetime.timedelta(days=1) if a <= da else datetime.timedelta()   # un turno di notte, 22:00-06:00
            fuori += [f"DTSTART:{da:%Y%m%dT%H%M%S}", f"DTEND:{a:%Y%m%dT%H%M%S}"]
        else:
            fuori += [f"DTSTART;VALUE=DATE:{partenza:%Y%m%d}", f"DTEND;VALUE=DATE:{partenza + datetime.timedelta(days=dura + 1):%Y%m%d}"]
        fuori += [f"RRULE:{regola}"] if regola else []
        fuori += [f"SUMMARY:{_pulito(nome)}"] + [f"{campo}:{_pulito(v[k])}" for k, campo in (("luogo", "LOCATION"), ("note", "DESCRIPTION")) if v.get(k)]
        if prima := _avviso(v.get("avviso", "")):
            fuori += ["BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_pulito(nome)}", f"TRIGGER:-{prima}", "END:VALARM"]
        fuori.append("END:VEVENT")
    return _righe(fuori + ["END:VCALENDAR"])


def contatti(righe: list[list]) -> bytes:
    """Un file .vcf: la rubrica del telefono e quella del computer li prendono tutti insieme."""
    fuori = []
    for n, v in enumerate(_voci(righe, _COLONNE_CONTATTI, "nome"), 1):
        nome, cognome = v.get("nome", ""), v.get("cognome", "")
        intero = f"{nome} {cognome}".strip() or v.get("azienda", "")
        if not intero:
            raise ValueError(f"riga {n}: manca il nome.")
        fuori += ["BEGIN:VCARD", "VERSION:3.0", f"N:{_pulito(cognome)};{_pulito(nome or intero)};;;", f"FN:{_pulito(intero)}"]
        numeri = [(x.strip(), tipo) for k, tipo in (("telefono", "CELL"), ("telefono2", "VOICE")) for x in re.split(r"\s*[/;,]\s*|\s+(?:e|o)\s+", v.get(k, ""))]
        for numero, tipo in numeri:
            if not numero:
                continue
            if len(re.sub(r"\D", "", numero)) < 3 or re.search(r"[xX]{3}|[A-Za-z]{4}", numero):
                raise ValueError(f"riga {n} («{intero[:40]}»): «{numero[:30]}» non è un numero di telefono. Se non lo sai, lascia la casella vuota.")
            fuori.append(f"TEL;TYPE={tipo}:{re.sub(r'[^0-9+*#]', '', numero)}")
        for posta in re.split(r"[\s;,]+", v.get("email", "")):
            if posta and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", posta):
                raise ValueError(f"riga {n} («{intero[:40]}»): «{posta[:40]}» non è un indirizzo email. Se non lo sai, lascia la casella vuota.")
            fuori += [f"EMAIL;TYPE=INTERNET:{posta}"] if posta else []
        fuori += [f"ORG:{_pulito(v['azienda'])}"] if v.get("azienda") else []
        fuori += [f"TITLE:{_pulito(v['ruolo'])}"] if v.get("ruolo") else []
        fuori += [f"ADR;TYPE=HOME:;;{_pulito(v['indirizzo'])};;;;"] if v.get("indirizzo") else []
        fuori += [f"BDAY:{nato:%Y-%m-%d}"] if (nato := _giorno(v.get("compleanno", ""))) else []
        fuori += [f"URL:{_pulito(v['sito'])}"] if v.get("sito") else []
        fuori += [f"NOTE:{_pulito(v['note'])}"] if v.get("note") else []
        fuori.append("END:VCARD")
    return _righe(fuori)


def csv(righe: list[list], separatore: str = ";") -> bytes:
    """Una tabella per gli altri programmi. Col punto e virgola: e' quello che Excel in italiano apre gia' diviso in colonne."""
    def casella(c):
        # Col punto e virgola i decimali vanno con la virgola: «3.5» in Excel italiano diventa il 3 maggio.
        return "" if c is None else f"{c!r}".replace(".", ",") if isinstance(c, float) and separatore == ";" else c
    fuori = io.StringIO()
    _csv.writer(fuori, delimiter=separatore, lineterminator="\r\n").writerows([[casella(c) for c in r] for r in righe])
    return fuori.getvalue().encode("utf-8-sig")
