"""«I lavori di novembre li ho segnati in «appunti novembre»: riportali nel programma» (25/12/2026).

Misura sui lavori mai visti, con un'AI vera. Prima di leggere gli appunti ha riempito il modulo coi dati della prima riga che nel programma c'era gia', e l'ha aggiunta un'altra volta. Poi li ha letti e ha messo i
cinque lavori giusti, tutti col 01/12/2026: la data il programma ce la mette da solo, il campo sta in fondo all'elenco, e negli appunti c'e' scritto «mar 3», col mese nel titolo.
Quando quello che va nel modulo sta in un documento dell'utente:
- da_leggere():        sta per scrivere nel modulo e quel documento non l'ha ancora aperto: prima si legge (lo legge l'app);
- prima_di_premere():  quello che c'e' nei campi e' gia' una riga dell'elenco: ci si ferma. La data del modulo non e' quella della riga da cui vengono i dati: si mette quella giusta, se e' sicura;
- restano():           alla fine, le righe di quel documento che non ha riportato.
Le date si leggono come le scrive la gente negli appunti: «mar 3», «3/11», «3 nov», col mese e l'anno del titolo. Solo regole, niente AI. Sta sul server: vale per i programmi e per i siti."""
from __future__ import annotations

import datetime
import re

from . import conti_giusti, dato_rimasto, date_campo, elenco_visto, fine_lavoro, pc_pagina
from .quale_riga import liscio

_I = re.IGNORECASE
_PREME, _SCRIVE = ("pc_browser_clicca", "pc_clicca_elemento"), ("pc_browser_scrivi", "pc_scrivi_testo")
_CAMPO_DATA = re.compile(r"\b(?:data|giorno|quando|date|day|when|datum|tag|fecha|dia|jour)\b")
_ALTRA_DATA = re.compile(r"\b(?:nascita|scadenz\w*|consegna|fine|termine|entro|pagament\w*|ritorno|partenza|fino|al|birth|due|end|expir\w*|return|geburt\w*|ende|vencimiento|nacimiento|fin|naissance|echeance|nascimento)\b")
_GIORNI = [r"lun\w*|mon(?:day)?|mo|montag|lunes|seg\w*", r"mar(?:tedi|di|tes)?|tue\w*|di|dienstag|ter(?:ca)?", r"mer\w*|wed\w*|mi|mittwoch|mie\w*|qua(?:rta)?", r"gio\w*|thu\w*|do|donnerstag|jeu\w*|jue\w*|qui(?:nta)?",
           r"ven\w*|fri\w*|fr|freitag|vie\w*|sex(?:ta)?", r"sab\w*|sat\w*|sa|samstag|sonnabend|sam(?:edi)?", r"dom\w*|sun\w*|so|sonntag|dim\w*"]
_COMINCIA = re.compile(r"^[\W_]{0,6}(?:(?P<g>" + "|".join(f"(?:{g})" for g in _GIORNI) + r")\.?,?\s{1,3})?(?P<n>\d{1,2})(?!\d|[:,]\d|\.\d(?!\d?\.))(?P<dopo>.{0,60})")
_MESE_DOPO = re.compile(r"^\s{0,2}(?:di |de |of |do |d'|\.\s?)?(?P<m>[a-z]{3,10})\b\.?,?\s{0,2}(?:(?:del |de |of )?(?P<a>(?:19|20)\d{2}))?")
_BARRA_DOPO = re.compile(r"^\s?[/.\-]\s?(?P<m>\d{1,2})(?!\d)(?:\s?[/.\-]\s?(?P<a>\d{4}|\d{2})(?!\d))?")
_ANNO = re.compile(r"\b((?:19|20)\d{2})\b")
_NON_FATTO = re.compile(r"\b(?:non (?:e |sono |si e |l'abbiamo |l'ho |li abbiamo |abbiamo |ho )?(?:stat[oaie] )?(?:fatt[oaie]|andat[oaie]|piu|riuscit[oaie]|serv(?:e|ono|iva|ito|ita)(?= *(?:piu|$|[,.;:)(–-]))|valid[oaie])|annullat\w*|saltat[oaie](?! (?:la|il|lo|le|i|gli) |  ?l')|rimandat\w*|rinviat\w*|disdett\w*|cancellat\w*|sospes[oaie](?= *(?:$|[,.;:)]|per |fino |causa ))|not done|cancell?ed|skipped|postponed|didn't"
                       r"|nicht gemacht|abgesagt|verschoben|ausgefallen|pas fait|annule\w*|reporte\w*|no hecho|no se hizo|cancelad\w*|aplazad\w*|nao feito|adiad\w*)\b")
# «segnati in «appunti novembre»», «li trovi nel file X», «dagli appunti»: quello che va messo sta li'
_STA_LI = re.compile(r"\b(?:segnat\w*|scritt\w*|annotat\w*|appuntat\w*|elencat\w*|mess[oaie]|stanno|sono|trov\w*|ci sono|c'e|pres\w*|copia\w*|ricopia\w*|riporta\w*|trascriv\w*|leggi\w*|prendi\w*|guarda\w*|usa\w*|listed|written|noted|found|are|take\w*|copy|read|stehen|stehts?|notiert|geschrieben|nimm|"
                     r"kopier\w*|estan|anotad\w*|escrit\w*|toma\w*|lee|copia|sont|not[ée]s?|[ée]crits?|prends|copie|lis|est[aã]o|anotad\w*|pega|leia)\b[^.!?;\n«\"“]{0,60}?\b(?:in|nel|nello|nella|nell'|negli|nelle|su|sul|sulla|sull'|da|dal|dalla|dallo|dall'|dai|dagli|il|the|from|on|im|auf|aus|vom|von|der|den|en|del|de|dans|sur|du|no|na|do|da)"
                     r"\s{0,2}(?:(?:il|lo|la|mio|mia|miei|un|una|the|my|a|dem|der|den|el|le|o|a)\s)?(?:(?:file|foglio|documento|elenco|lista|quaderno|appunti|nota|sheet|document|list|note|datei|liste|archivo|fichier|arquivo)\s(?:di testo\s|chiamat[oa]\s|che si chiama\s|called\s|named\s)?)?[«\"“'](?P<nome>[^«»\"“”\n]{3,60})[»\"”']", _I)
_NEL_PROGRAMMA = re.compile(r"\b(?:riporta\w*|inseri\w*|metti\w*|mettere|registra\w*|aggiungi\w*|aggiungere|segna\w*|carica\w*|compila\w*|copia\w*|ricopia\w*|trascriv\w*|scrivi\w*|enter|add|put|insert|register|copy|fill|eintrag\w*|trag\w*|f[üu]g\w*|a[ñn]ad\w*|pon\w*|introduc\w*|ajout\w*|saisi\w*|mets|adicion\w*|coloc\w*|insir\w*)\b", _I)
_DOVE = re.compile(r"\b(desktop|scrivania|documenti|download|scaricati)\b", _I)


def _piano(t) -> str:
    return re.sub(r"\s+", " ", liscio(str(t or "")))


# ------------------------------------------------------------------ prima si legge

_SCRITTO_LI = r"(?:segnat|scritt|annotat|appuntat|elencat|mess[oaie]|stanno|sono|trov|c'e|c'è|listed|written|noted|found|are|steh|notiert|geschrieben|estan|están|anotad|escrit|sont|not[ée]|[ée]crit|est[aã]o)"
_COPIA_IN = re.compile(r"^(?:copi|ricopi|riport|trascriv|copy|kopier|copie)\w*", _I)
_POSTO_IN = re.compile(r"\b(?:in|nel|nello|nella|nell'|negli|nelle|su|sul|sulla|sull'|on|im|auf|en|dans|sur|no|na)\s[^«\"“']{0,40}[«\"“']?$", _I)
# lo stesso senza virgolette, ma con l'estensione: «le iscrizioni sono nel file iscritti.xlsx», «prendile da soci 2027.csv»
_CON_TIPO = re.compile(rf"\b(?:{_SCRITTO_LI}\w*\b[^.!?;\n]{{0,40}}?\b(?:in|nel|nello|nella|nell'|su|sul|sulla|sull'|on|im|auf|en|dans|sur|no|na)|(?:prend|copi|ricopi|riport|trascriv|legg|guard|us|take|copy|read|nimm|kopier|toma|lee|prends|lis|pega|leia)\w*\b"
                       r"[^.!?;\n]{0,40}?\b(?:da|dal|dallo|dalla|dall'|dai|from|aus|vom|von|de|del|du|do))(?:\s|(?<='))(?:(?:il|lo|la|mio|mia|un|una|the|my|dem|der|el|le|o|a)\s|l')?(?:(?:file|foglio|documento|elenco|lista|excel|tabella|sheet|document|datei|liste|archivo|"
                       r"fichier|arquivo)\s(?:excel\s|word\s|di testo\s|chiamat[oa]\s|che si chiama\s)?)?(?P<nome>(?:[\w'()-]{1,30} ){0,4}?[\w'()-]{1,40}\.(?:txt|md|rtf|docx?|odt|pdf|xlsx?|xlsm|ods|csv))\b", _I)


# «nei Documenti c'è il foglio con le guide, si chiama guide gennaio.docx: inseriscile tutte nel programma» (26/12/2026)
_SI_CHIAMA = re.compile(r"\b(?:si chiama(?:no)?|chiamat[oa]|intitolat[oa]|(?:is |it's )?(?:called|named)|heisst|heißt|s'appelle|se llama|chama-se|se chama)\s[«\"“']?(?P<nome>(?:[\w'()-]{1,30} ){0,5}?[\w'()-]{1,40}\.(?:txt|md|rtf|docx?|odt|pdf|xlsx?|xlsm|ods|csv))\b", _I)
_NE_VUOLE_UNO = re.compile(r"\b(?:crea\w*|fa(?:i|mmi|re|mmene)|prepara\w*|salva\w*|scrivi(?:mi|lo|la)?|nuov[oa]|create|make|save|new|erstell\w*|speicher\w*|neue\w?|cr[ée]e\w*|enregistr\w*|nouveau|haz\w*|guarda\w*|nuevo|cria\w*|guarde|novo)\b[^.!?;\n]*$", _I)


def _si_chiama(chiesto: str):
    """Uno solo, che c'e' gia' («si chiama», non «creane uno che si chiama»), e quello che c'e' dentro va in un programma."""
    detti = [m for m in _SI_CHIAMA.finditer(chiesto) if not _NE_VUOLE_UNO.search(chiesto[max(0, m.start() - 200):m.start()])]
    return detti[0] if len(detti) == 1 and _ALTROVE.search(chiesto[detti[0].end():]) else None


def fonte(chiesto) -> str:
    """Il documento dove l'utente ha scritto quello che va riportato: «appunti novembre». "" = non lo dice."""
    chiesto = chiesto[:4000] if isinstance(chiesto, str) else ""
    m = _STA_LI.search(chiesto)
    if m and _COPIA_IN.match(m[0]) and _POSTO_IN.search(prima := m[0][:m.start("nome") - m.start()]) and not re.search(rf"\b{_SCRITTO_LI}", prima, _I):   # «copiali in «soci»»: li' ci vanno, non ci stanno
        m = None
    m = m or _CON_TIPO.search(chiesto) or _si_chiama(chiesto)
    return " ".join(m["nome"].split()) if m and _NEL_PROGRAMMA.search(chiesto) else ""


# «inseriscili nel gestionale», «mettile nel programma della palestra», «nel quaderno, che è già aperto»: quello che si riempie non e' il documento
_ALTROVE = re.compile(r"\b(?:nel|nello|nella|nell'|sul|sullo|sulla|sull'|al|allo|alla|in|into|to|on|ins|im|dans|en|al|no|na)\s(?:[\w']{1,20}\s){0,3}?(?:programm\w*|gestional\w*|sito|modulo|pagina|app|applicazion\w*|software|finestr\w*|portal\w*|program|"
                      r"website|site|form|formular\w*|webseite|programme|formulaire|programa|sitio)\b|\bche (?:è|e'|sta|ho) (?:già )?apert[oa]\b", _I)


def e_la_fonte(chiesto, documento: str = "") -> bool:
    """I dati si prendono da li' e vanno da un'altra parte: quel foglio non si tocca."""
    suo = fonte(chiesto)
    return bool(suo) and bool(_ALTROVE.search(chiesto[:4000])) and (not documento or _senza_tipo(suo) == _senza_tipo(documento))


def _senza_tipo(nome: str) -> str:
    return re.sub(r"\.[a-z]{2,4}$", "", _piano(re.split(r"[\\/]", nome)[-1]).strip())


def _letto(stato: dict, nome: str) -> bool:
    voluto = _senza_tipo(nome)
    return any(voluto == _senza_tipo(d) or voluto in _senza_tipo(d) for d in stato.get("documenti_letti") or {}) or any(voluto in _piano(t[:300]) for t in (stato.get("letti_pc") or [])[-60:] if isinstance(t, str) and "Testo scritto da altri" in t)


def da_leggere(stato: dict, nome: str, a: dict, chiesto) -> dict | None:
    """Sta per riempire un modulo con dati che non ha detto l'utente, e il documento dove ha detto che stanno non e' ancora stato letto: la chiamata che lo legge. Una volta sola."""
    if nome not in _SCRIVE or not isinstance(a, dict) or stato.get("fonte_letta") or not isinstance(chiesto, str) or not (suo := fonte(chiesto)):
        return None
    elenco, testo = elenco_visto._elenco(stato, nome, a), _piano(a.get("testo"))
    if not testo or testo in _piano(chiesto) or _letto(stato, suo) or not _modulo(elenco):
        return None
    stato["fonte_letta"] = True
    return {"azione": "leggi", "file": suo, **({"cartella": m[1].capitalize()} if (m := _DOVE.search(chiesto)) else {})}


def letto(a: dict, fonte_: dict, testo: str) -> str:
    return (f"NON SCRITTO: «{str(a.get('testo'))[:60]}» l'utente non l'ha detto. Quello che va messo qui sta in «{fonte_['file']}», e non l'avevi ancora letto. "
            + (f"L'ho letto io adesso, usa questo:\n{testo}" if not testo.startswith(("Errore", "NON ")) else f"Prima trovalo e leggilo ({testo[:200]})."))


def _modulo(elenco: dict) -> bool:
    return sum(1 for v in elenco.values() if v[0] in dato_rimasto._CAMPI and v[1] and not dato_rimasto._DI_SERVIZIO.search(v[1])) >= 2


# ------------------------------------------------------------------ da che riga vengono i dati

def _valori(stato: dict, chi: str, elenco: dict) -> dict[str, str]:
    """{campo: che cosa c'e' dentro}, senza le date: quello che si vede, e quello che ha appena scritto."""
    fuori = {v[1]: v[2] for v in elenco.values() if v[0] in dato_rimasto._CAMPI and v[1] and v[2] and not dato_rimasto._DI_SERVIZIO.search(v[1])}
    fuori.update((stato.get("nel_modulo") or {}).get(chi) or {})
    return {n: " ".join(v.split())[:80] for n, v in fuori.items() if v.strip() and not dato_rimasto._UNA_DATA.fullmatch(v)}


def _numeri(testo: str) -> set[float]:
    return {n for m in re.findall(r"(?<![\w.,])\d{1,9}(?:[.,]\d{1,3})*(?![\w])", testo) if (n := conti_giusti.numero(m)) is not None}


def _ci_sta(valore: str, parole: set[str], numeri: set[float]) -> bool:
    """«Raccolta» in «raccolta delle olive», «Concimazione» in «concimata», «3,5» in «3,5 kg»."""
    v = _piano(valore)
    if re.fullmatch(r"\d{1,9}(?:[.,]\d{1,3})*", v):
        return conti_giusti.numero(v) in numeri
    sue = [p for p in re.findall(r"[a-z0-9]{3,}", v) if p not in dato_rimasto._COLLEGA]
    return bool(sue) and all(any(q == p or len(p) >= 5 and q[:5] == p[:5] or len(p) == 4 and q[:4] == p for q in parole) for p in sue)


def _riga_di(stato: dict, valori: dict[str, str]) -> tuple[str, int, list[str]] | None:
    """(il documento, quale riga, tutte le righe) da cui vengono quei dati: almeno tre, e nessun'altra riga ne ha altrettanti."""
    voti = []
    for nome, testo in list((stato.get("documenti_letti") or {}).items())[-6:]:
        righe = str(testo).splitlines()[:400]
        for i, r in enumerate(righe):
            if len(r) >= 8:
                piana = _piano(r[:400])
                parole, numeri = set(re.findall(r"[a-z0-9]{3,}", piana)), _numeri(piana)
                voti.append((sum(_ci_sta(v, parole, numeri) for v in valori.values()), nome, i, righe))
    if not voti:
        return None
    alto = max(v[0] for v in voti)
    primi = [v for v in voti if v[0] == alto]
    return primi[0][1:] if alto >= 3 and alto * 5 >= len(valori) * 3 and len(primi) == 1 else None


def _mese_sopra(righe: list[str], i: int, nome: str) -> tuple[int, int | None]:
    """(mese, anno o None) dal titolo piu' vicino, o dal nome del file: «Lavori di novembre 2026»."""
    for r in [*reversed(righe[max(0, i - 60):i]), re.sub(r"\.\w{2,4}$", "", re.split(r"[\\/]", nome)[-1])]:
        t = _piano(r[:120])
        if _COMINCIA.match(t) and not _ANNO.match(t.strip(" -*•.")):
            continue   # e' un'altra riga di appunti, non un titolo
        mesi = {m for p in re.findall(r"[a-z]{3,10}", t) if p not in ("mar", "marca", "marco", "sett", "set", "may", "mai", "dec") and (m := date_campo._che_mese(p))}
        if len(mesi) == 1:
            return mesi.pop(), int(a[1]) if (a := _ANNO.search(t)) else None
    return 0, None


def data_della_riga(righe: list[str], i: int, nome: str = "", oggi: datetime.date | None = None) -> tuple[datetime.date | None, bool]:
    """(il giorno di quella riga, se e' sicuro). «mar 3» sotto a «Lavori di novembre 2026» -> 3 novembre 2026, e che sia martedi' lo conferma."""
    oggi, t = oggi or datetime.date.today(), _piano(righe[i][:300])
    m = _COMINCIA.match(t)
    if not m or not 1 <= int(m["n"]) <= 31:
        if not (n := re.search(r"(?<![\d/.])\d{1,2}[/.]\d{1,2}[/.]\d{4}(?!\d)|(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)|\b\d{1,2} [a-z]{3,10} \d{4}\b", t)):
            return None, False
        trovate = date_campo._giorni(n[0], None)
        return (date_campo._data(*trovate[0]), True) if trovate and trovate[0][0] else (None, False)
    quale, giorno = next((k for k, g in enumerate(_GIORNI) if m["g"] and re.fullmatch(g, m["g"])), None), int(m["n"])
    mese, anno, in_riga = 0, None, True
    if (d := _MESE_DOPO.match(m["dopo"])) and d["m"] not in ("mar", "marca", "marco") and (mese := date_campo._che_mese(d["m"])):
        anno = int(d["a"]) if d["a"] else None
    elif d := _BARRA_DOPO.match(m["dopo"]):
        mese, anno = int(d["m"]), date_campo._anno(d["a"] or "")
        if mese > 12:
            giorno, mese = mese, giorno
    else:
        in_riga = False
        mese, anno = _mese_sopra(righe, i, nome)
        if not m["g"] and not _in_fila_coi_giorni(righe):
            return None, False   # «2. comprare il pane»: e' un numero d'elenco
    if not 1 <= mese <= 12:
        return None, False
    if in_riga and not anno:   # «mar 3/11» sotto a «2026»
        anno = next((int(a[1]) for r in righe[max(0, i - 60):i][::-1] if not _COMINCIA.match(_piano(r[:60])) and (a := _ANNO.search(r[:120]))), None)
    prove = [g for a in ([anno] if anno else (oggi.year - 1, oggi.year, oggi.year + 1)) if (g := date_campo._data(a, mese, giorno))]
    if quale is not None:
        giuste = [g for g in prove if g.weekday() == quale]
        return (giuste[0], True) if len(giuste) == 1 else (prove[0], False) if len(prove) == 1 else (None, False)
    if not prove:
        return None, False
    vicina = min(prove, key=lambda g: abs((g - oggi).days))
    return vicina, bool(anno) or abs((vicina - oggi).days) <= 150


def _in_fila_coi_giorni(righe: list[str]) -> bool:
    """I numeri davanti alle righe sono giorni, e non 1, 2, 3 di un elenco."""
    numeri = [int(m["n"]) for r in righe if (m := _COMINCIA.match(_piano(r[:80])))]
    return len(numeri) >= 2 and numeri != list(range(numeri[0], numeri[0] + len(numeri))) and all(1 <= n <= 31 for n in numeri)


def _campo_della_data(elenco: dict) -> tuple[int, str, str] | None:
    """(numero, nome, che cosa c'e' dentro) dell'unico campo che dice di che giorno e' la riga."""
    suoi = [(n, v[1], v[2]) for n, v in elenco.items() if v[0] in dato_rimasto._CAMPI and v[1] and (dato_rimasto._UNA_DATA.fullmatch(v[2] or "") or "una data" in v[1].lower() or _CAMPO_DATA.search(_piano(v[1])))]
    if len(suoi) > 1:
        suoi = [s for s in suoi if _CAMPO_DATA.search(_piano(s[1])) and not _ALTRA_DATA.search(_piano(s[1]))]
    return suoi[0] if len(suoi) == 1 and not _ALTRA_DATA.search(_piano(suoi[0][1])) else None


def _come_quella(giorno: datetime.date, dentro: str, elenco: dict) -> str:
    """La data scritta come la scrive quel programma: «03/11/2026», «2026-11-03», e all'americana solo se le altre righe sono cosi'."""
    if re.match(r"\s*\d{4}\D", dentro):
        return giorno.isoformat()
    separa = m[1] if (m := re.match(r"\s*\d{1,2}([/.\- ])\d{1,2}\1\d{2,4}", dentro)) else "/"
    viste = [(int(x), int(y)) for v in elenco.values() for x, y in re.findall(r"(?<!\d)(\d{1,2})[/.\-](\d{1,2})[/.\-]\d{4}(?!\d)", f"{v[1]} {v[2]}"[:400])]
    americana = any(y > 12 for _x, y in viste) and not any(x > 12 for x, _y in viste)
    primo, secondo = (giorno.month, giorno.day) if americana else (giorno.day, giorno.month)
    corto = not re.search(r"\b0\d\D", dentro) and bool(re.match(r"\s*\d\D", dentro))
    return separa.join([f"{primo}" if corto else f"{primo:02d}", f"{secondo}" if corto else f"{secondo:02d}", f"{giorno.year}"])


# ------------------------------------------------------------------ prima di «Aggiungi»

def _chi(nome: str, a: dict) -> str:
    return f"b{a.get('mano') or 1}" if nome.startswith("pc_browser_") else "s"


def _uguale_a_una_riga(elenco: dict, valori: dict[str, str]) -> str:
    """Nell'elenco c'e' gia' una riga con tutto quello che sta nei campi."""
    voluti = {_piano(v) for v in valori.values()}
    for tipo, nome, _dentro in elenco.values():
        if tipo in ("voce di elenco", "riga", "voce") and "|" in nome and voluti <= {_piano(c).strip() for c in nome.split("|")}:
            return nome[:160]
    return ""


def prima_di_premere(stato: dict, nome: str, a: dict, chiesto) -> str | tuple[str, dict, str]:
    """Sta per premere «Aggiungi», «Salva». "" = si preme; un testo = ci si ferma; (strumento, argomenti, che cosa dire) = prima si scrive la data giusta."""
    if nome not in _PREME or not isinstance(a, dict) or not isinstance(chiesto, str):
        return ""
    bottone = pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))
    elenco, chi = elenco_visto._elenco(stato, nome, a), _chi(nome, a)
    if not elenco or not fine_lavoro._CHIUDE.search(bottone) or dato_rimasto._NON_UN_MODULO.search(bottone):
        return ""
    valori = _valori(stato, chi, elenco)
    if len(valori) < 3:
        return ""
    visti, detto = stato.setdefault("appunti_visti", set()), _piano(chiesto)
    da_dove = _riga_di(stato, valori)
    if not da_dove and re.match(r"(?i)aggiung|add|registr|inseri|hinzuf|eintrag|ajout|a[ñn]ad|adicion|nuov|new", bottone):
        gia, sue = _uguale_a_una_riga(elenco, valori), sum(1 for v in valori.values() if len(_piano(v)) >= 3 and _piano(v) in detto)
        if gia and sue < 2 and gia not in visti:
            visti.add(gia)
            suo = fonte(chiesto)
            return (f"NON PREMUTO: nei campi c'e' quello che nell'elenco c'e' gia': «{gia}». Cosi' lo metteresti due volte, e l'utente non l'ha chiesto. "
                    + (f"Le cose da mettere stanno in «{suo}»: leggilo (pc_file_leggi) e scrivi quelle." if suo and not _letto(stato, suo) else "Scrivi nei campi quello che ha chiesto lui."))
    if not da_dove:
        return ""
    documento, i, righe = da_dove
    campo, (giorno, sicuro) = _campo_della_data(elenco), data_della_riga(righe, i, documento)
    if not campo or not giorno:
        return ""
    messa = (((stato.get("nel_modulo") or {}).get(chi) or {}).get(campo[1])) or campo[2]
    adesso = date_campo._giorni(messa, None) or date_campo._giorni(messa, giorno - datetime.timedelta(1)) * bool(re.search(r"\d", messa)) if messa else []   # «lunedì 18», come nel foglio: il primo lunedi' 18 da li' in poi e' proprio quello?
    if any(x[1:] == (giorno.month, giorno.day) and x[0] in (None, giorno.year) for x in adesso) or messa and _piano(messa) in detto:
        return ""
    chiave, scritta = (documento, i), _come_quella(giorno, messa or "", elenco)
    riga = " ".join(righe[i].split())[:90]
    a_mano = campo[1] in ((stato.get("nel_modulo") or {}).get(chi) or {})   # una data l'ha scritta lei: magari ha ragione
    if not sicuro or a_mano or chiave in visti:
        if chiave in visti:
            return ""
        visti.add(chiave)
        return (f"NON PREMUTO: in «{campo[1][:40]}» c'e' «{messa or 'niente'}», e la riga da cui vengono questi dati e' «{riga}»" + (f", cioe' {scritta}" if sicuro else "")
                + f". Metti li' il giorno giusto, poi premi di nuovo «{bottone[:40]}».")
    visti.add(chiave)
    scrive = "pc_browser_scrivi" if nome.startswith("pc_browser_") else "pc_scrivi_testo"
    return (scrive, {"numero": campo[0], "nome": campo[1], "testo": scritta, "sostituisci": True, **{k: a[k] for k in ("mano", "pc", "serie") if a.get(k)}},
            f"\n(La data l'ho messa io: in «{campo[1][:40]}» c'era «{messa or 'niente'}», e la riga «{riga}» e' del {scritta}. Per le prossime scrivila insieme al resto.)")


def segna(stato: dict, nome: str, a: dict, esito: str) -> None:
    """Dopo ogni gesto riuscito: che cosa c'e' nel modulo, e da che riga degli appunti veniva quello che e' partito."""
    if nome not in (*_PREME, *_SCRIVE) or not isinstance(a, dict) or str(esito).startswith(("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON")):
        return
    chi, tutti = _chi(nome, a), stato.setdefault("nel_modulo", {})
    if nome in _SCRIVE:
        if suo := pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome"))):
            tutti.setdefault(chi, {})[suo] = str(a.get("testo") or "")[:200]
        return
    if not fine_lavoro._CHIUDE.search(pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))):
        return
    valori = {n: v for n, v in (tutti.pop(chi, None) or {}).items() if v.strip() and not dato_rimasto._UNA_DATA.fullmatch(v)}
    if len(valori) >= 3 and (da_dove := _riga_di(stato, valori)):
        stato.setdefault("righe_riportate", {}).setdefault(da_dove[0], set()).add(da_dove[1])


# ------------------------------------------------------------------ alla fine

def restano(stato: dict, risposta: str, chiesto) -> str:
    """Ne ha riportate tre di cinque: le righe rimaste, dette a Jack. Quelle segnate «non fatto» no, se l'utente non le vuole."""
    fatte = stato.get("righe_riportate") or {}
    if not isinstance(chiesto, str) or not fatte:
        return ""
    documento, messe = max(fatte.items(), key=lambda x: len(x[1]))
    righe = str((stato.get("documenti_letti") or {}).get(documento) or "").splitlines()[:400]
    if len(messe) < 2 or max(messe) >= len(righe):
        return ""
    forma = [bool(_COMINCIA.match(_piano(righe[i][:80]))) for i in messe]
    if not all(forma):   # non hanno tutte la stessa forma: quali sono da riportare non si sa
        return ""
    mancano = [" ".join(r.split())[:90] for i, r in enumerate(righe) if i not in messe and len(r) >= 8 and _COMINCIA.match(_piano(r[:80])) and not _NON_FATTO.search(_piano(r))]
    mancano = [r for r in mancano if _piano(r)[:30] not in _piano(risposta)]
    if not mancano or len(mancano) > 40:
        return ""
    return (f"In «{re.split(r'[/]', documento.replace(chr(92), '/'))[-1]}» ci sono altre righe come quelle che hai riportato, e queste non le hai messe: " + "; ".join(f"«{r}»" for r in mancano[:12])
            + ". Se l'utente le voleva mettile adesso, tutte; se le ha escluse lui, rispondi dicendo quali non hai messo e perche'.")

