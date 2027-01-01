"""«Gli ho prestato 1.900 euro, me ne ridà 150 al mese, ad agosto niente, l'ultima volta quello che resta: fammi il foglio con tutte le rate» (1/1/2027).

Provando Jack con un'AI vera: dodici rate invece di tredici, e l'ultima sbagliata. A mente. Qui i dati non stanno in un file, sono tutti nella richiesta; il resto e' come in conti_a_programma.py: l'AI scrive il programma, lo fa girare
il computer, e le righe finiscono nel file cosi' come sono venute, senza che nessuno le ricopi.
- serve():   rate, interessi, risparmi, turni a rotazione, un tanto in piu' ogni settimana: righe da calcolare, e un posto dove metterle;
- domanda(), fai():  il programma, e i controlli su quello che ha dato (un debito non va sotto zero, le date vanno avanti);
- nota():    le righe, e la chiamata gia' pronta con "righe": "PRONTE";
- metti():   al posto di «PRONTE» le righe vere;
- fermo():   un foglio con una data in meno o un importo diverso da quello del programma si ferma una volta sola.
Sta sul server."""
from __future__ import annotations

import datetime
import json
import re

from . import conti_a_programma, conti_fatti, programmino
from .giorno_nel_nome import MESI
from .quale_riga import liscio

TEMPO, GETTONI, PENSA, MOSTRA = 60, 1800, 1500, 130
PRONTE = "PRONTE"
_OGNI = (r"(?:(?:al|per|ogni|ciascun|a) (?:\w+ )?(?:mes[ei]|settiman[ae]|giorn[oi]|ann[oi]|bimestre|trimestre|semestre|quindicin\w|weekend|week-end|domenic\w|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|turno|volta)|ogni (?:\d+|due|tre|quattro|sei|dieci|quindici) \w+|"
         r"all'anno|alla settimana|(?:mensil|settimanal|annual|trimestral|bimestral|semestral|quotidian|giornalier)\w*|(?:il|l') ?\d{1,2} di ogni mese|(?:a|per|every|each|monthly|weekly) (?:month|week|day|year)|monthly|weekly)")
_A_RATE = (r"(?:rat[ae]|rateal\w+|ratizz\w+|rateizz\w+|ridar\w*|ridà|rida|ridann\w+|mi da|mi danno|gli do|le do|restitu\w+|rimbors\w+|prestit\w+|prestat\w+|mutu[oi]|finanziament\w+|ammortament\w+|piano di rientro|debit\w+|interess\w+|risparmi\w*|mett\w+ (?:via|da parte)|"
           r"accanton\w+|salvadanaio|scal(?:a|are|ando) (?:dal|da)|instal?lments?|loan|repay\w*|pay(?:s|ing)? (?:me )?back|savings?|mortgage)")
_CRESCE = (r"(?:(?:aument|cresc|sal|scal|diminu|ridu|cal|aggiung)\w+ (?:\w+ ){0,5}?(?:di|del|a) (?:\w+ ){0,2}(?:\d+|mezz\w|un[oa]?|due|tre|quattro|cinque|dieci|venti|cento)|\d+(?:[.,]\d+)? ?(?:%|\w+)? in (?:piu|meno) (?:ogni|al|alla|a|per)|ogni volta (?:\w+ )?\d+ (?:\w+ )?(?:in piu|in meno)|(?:increase|add|reduce)\w* (?:\w+ ){0,3}\d+)")
_FINO_A = r"\d+ \w+ (?:al|ogni|per|a|each|every|per) (?:giorno|settimana|mese|volta|day|week|month)\b.*\b(?:fin(?:ire|isco|ito|che|o a)|arriv\w+|until)|\b(?:fin(?:ire|isco)|arriv\w+|finish)\b.*\b\d+ \w+ (?:al|ogni|a|each|every|per) (?:giorno|settimana|mese|volta|day|week|month)"
_A_TURNO = r"(?:a (?:turno|rotazione|giro|settimane alterne|giorni alterni|mesi alterni)|un(?:a|o)? (?:\w+ )?(?:ciascun[oa]|per uno|a testa|ognuno)|si alternan\w+|alternand\w+|a (?:settimane|giorni|domeniche|weekend) altern\w|uno alla volta|taking turns|rotat\w+)"
_DOVE_VA = re.compile(r"\b(?:excel|fogli\w*|tabell\w+|file|pdf|word|document\w+|elenc\w+|calendari\w+|pian\w*|programma|prospett\w+|schem\w+|una per riga|riga per riga|list\w|stamp\w+|spreadsheet|sheet|table|schedule|plan)\b")
_FA = re.compile(r"\b(?:fammi|fam+e\w+|preparam\w+|fai|farmi|fare|fa|mi (?:fai|fate|prepari|crei|calcoli|metti|scrivi|serve|servirebbe|butti)|me l[oa] (?:fai|prepari|metti|scrivi)|prepar\w+|crea\w*|calcol\w+|scriv\w+|mett\w+|vorrei|voglio|serve|make|create|build|prepare|need|want)\b")
_UN_SUO_FILE = re.compile(r"\b(?:c'e|ci sono|ho|guarda|apri|leggi|usa|allegat\w) (?:gia )?(?:il|l'|un|lo|la|i|le|gli) ?(?:mio |mia )?(?:modell\w|excel|file|foglio|tabella|elenco|pdf|word|documento)\b|\b[\w-]{2,40}\.(?:xlsx?|csv|docx?|pdf|txt|ods|odt)\b|\b(?:nel|dal|sul|nell'|dall') (?:file|foglio|documento|excel|pdf|word)\b(?! nuovo)|\b(?:aggiung|aggiorn|modific|corregg|cambia)\w* (?:\w+ ){0,2}(?:file|foglio|tabella|excel)\b")
_SOLO_SEGNARE = re.compile(r"\b(?:ricordami|promemoria|avvisami|avvertimi|sveglia|svegliami|remind me|bonifico (?:automatico|ricorrente))\b")
_CALA = re.compile(r"\b(?:rest\w+|riman\w+|rimast\w+|residu\w+|debito|manca\w*|da (?:dare|pagare|restituire|ridare|versare)|balance|remaining|left)\b")
_GIORNI = re.compile(r"\b(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|lunedi|martedi|mercoledi|giovedi|venerdi|sabat[oi]|domenic(?:a|he)|weekend|20[23]\d)\b")
_NUMERO = re.compile(r"\d|\b(?:cento|duecento|trecento|cinquecento|mille|duemila|cinquemila|diecimila)\w*\b")


def serve(stato: dict, chiesto) -> bool:
    """Righe da calcolare con numeri che ha detto lui. Solo quando e' chiaro: rate, interessi, risparmi, turni, una cosa che cresce ogni volta."""
    if "conti_dalla_richiesta" in stato or not isinstance(chiesto, str) or not 30 <= len(chiesto) <= 4000:
        return False
    piano = liscio(chiesto).replace("’", "'")
    if not (_DOVE_VA.search(piano) and _FA.search(piano)) or _UN_SUO_FILE.search(piano) or _SOLO_SEGNARE.search(piano):
        return False
    quanti = len(_NUMERO.findall(re.sub(r"\d+", "1", piano)))
    ogni = bool(re.search(rf"\b{_OGNI}\b", piano))
    if not ogni and not (_GIORNI.search(piano) and re.search(rf"\b{_A_TURNO}\b", piano)):
        return False
    return quanti >= 2 and bool(re.search(rf"\b(?:{_A_RATE}|{_CRESCE}|{_FINO_A})(?!\w)", piano)) or (quanti >= 1 or bool(_GIORNI.search(piano))) and bool(re.search(rf"\b{_A_TURNO}\b", piano))


def domanda(chiesto: str, oggi: datetime.date, errore: str = "", prima: str = "") -> list[dict]:
    sistema = "Scrivi programmini Python che fanno conti. I conti li fa il computer: tu scrivi come si calcolano, mai i risultati. Rispondi solo col codice."
    testo = f"""LA RICHIESTA DELL'UTENTE: «{chiesto[:4000]}»
Oggi e' il {oggi.day:02}/{oggi.month:02}/{oggi.year}.

Scrivi il programmino che calcola tutte le righe della tabella che chiede. I numeri, le date e i nomi sono quelli scritti nella richiesta: mettili all'inizio, in variabili. Il file lo fa un altro: qui solo le righe.
Niente import, niente file, niente classi, niente print. Ci sono len, sum, min, max, round, sorted, abs, divmod, next, enumerate, zip, range, any, all, int, float, str, i cicli «for» e «while», i metodi normali dei testi, delle liste e dei dizionari, e queste:
- data(anno, mese, giorno): una data, con .year .month .day .weekday() (0 = lunedi', 6 = domenica); timedelta(days=7) si somma a una data; (a - b).days sono i giorni fra due date. Il mese dopo si fa contando i mesi: m = m + 1, e dopo il 12 si torna a 1 con l'anno dopo;
- festivo(x): True se quella data e' domenica o una festa italiana. I giorni di festa si saltano solo se l'ha detto l'utente;
- round(x, 2): arrotonda ai centesimi.
Alla fine devono esistere:
- righe = una lista di dizionari, uno per ogni riga della tabella, nell'ordine giusto. Le chiavi sono i nomi delle colonne chieste, con parole corte e con la maiuscola (per esempio "Data", "Rata", "Resta"), uguali in tutte le righe. Le date lasciale date, i numeri numeri;
- totali = un dizionario coi numeri che l'utente vuole sapere o che servono a controllare (quante righe, la somma, l'ultima data);
- note = una lista di frasi corte: le regole che hai seguito, e quello che l'utente non ha detto e hai deciso tu.
Segui ogni regola detta: i periodi saltati, l'ultima volta diversa, da quando si comincia e quando si finisce. In un periodo saltato non c'e' nessuna riga, a meno che l'utente la voglia. Con un ciclo «while» fermati quando non resta piu' niente, e non scrivere mai righe dopo.
Se la richiesta non ha bisogno di calcolare delle righe, o manca un numero senza il quale non si puo' fare, rispondi soltanto: NIENTE"""
    messaggi = [{"role": "system", "content": sistema}, {"role": "user", "content": testo}]
    if errore:
        messaggi += [{"role": "assistant", "content": prima[:8000]}, {"role": "user", "content": f"Non va: {errore}. Riscrivilo tutto, corretto. Solo il codice."}]
    return messaggi


def codice(risposta) -> str:
    return prog if "righe" in (prog := conti_a_programma.codice(risposta)) else ""


def fai(prog: str) -> dict:
    """{"righe", "totali", "note"}. programmino.Fermo = non va, col perche'."""
    fatti = conti_a_programma.fai(prog, {})
    righe = fatti["righe"]
    if not 2 <= len(righe) <= 1000:
        raise programmino.Fermo(f"le righe sono {len(righe)}")
    if any(list(r) != list(righe[0]) for r in righe):
        raise programmino.Fermo("le righe non hanno tutte le stesse colonne, nello stesso ordine")
    for k in righe[0]:
        valori = [r[k] for r in righe]
        date = [v for v in valori if isinstance(v, datetime.date)]
        if len(date) == len(righe) and any(a > b for a, b in zip(date, date[1:])):
            raise programmino.Fermo(f"le date di «{k}» tornano indietro")
        numeri = [v for v in valori if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if len(numeri) == len(righe) and _CALA.search(liscio(k)):
            if min(numeri) < -0.005:
                raise programmino.Fermo(f"«{k}» va sotto zero: l'ultima volta si da' solo quello che resta")
            if abs(numeri[-1]) < 0.005 and sum(abs(v) < 0.005 for v in numeri) > 1:
                raise programmino.Fermo(f"«{k}» e' gia' zero prima dell'ultima riga: le righe dopo non servono")
    for r in righe:
        for k, v in r.items():
            if isinstance(v, float):
                r[k] = int(v) if v == int(v) else programmino.tondo(v, 2) if not re.search(r"\btass|\btaeg|\btan\b|percent|%|\bsconto\b", liscio(k)) and (abs(v) >= 1 or re.search(r"rat|rest|import|quot|interess|total|euro", liscio(k))) else round(v, 4)
    return fatti


def _tabella(fatti: dict) -> list[list]:
    """La testata e le righe, come le vuole crea_file."""
    nomi = [str(k) for k in fatti["righe"][0]]
    return [nomi, *([conti_a_programma._bello(v) if isinstance(v, (datetime.date, bool)) else "" if v is None else v for v in r.values()] for r in fatti["righe"])]


def _le_date(fatti: dict) -> list[datetime.date]:
    """Le date delle righe, una per riga e in fila. [] = non ci sono, o sono due per riga."""
    giuste = [[v for v in r.values() if isinstance(v, datetime.date)] for r in fatti["righe"]]
    return [d[0] for d in giuste] if len(giuste) >= 3 and all(len(d) == 1 for d in giuste) else []


# «Ha finito il 5 febbraio 2028», e il 5 febbraio c'era la penultima: fra «finito» e la data non c'e' niente che parli d'altro (la rata intera, l'anno, un nome)
_SECCA = re.compile(r"(?i)(?:\W|\b(?:di|pagare|pagarti|restituire|ridarti|darti|il|la|l|con|rat[ae]|pagamento|versamento|quota|e|è|ed|sarà|era|cade|arriva|viene|scade|prestito|debito|tutto|del|ti|paga|dà|da|a|ad|nel|lo|ha|avrà|avra|sarà|sara|euro|sarebbe|giorno|data|last|payment|is|on|the|of))*\Z")

_a_parole = lambda d: f"{d.day} {MESI[d.month - 1]} {d.year}"  # noqa: E731
_FINE = r"(?:ultim[oaie]|finisc\w+|finit\w|finir\w+|finiamo|fine|estint\w|saldat\w|conclud\w+|conclus\w|termin\w+|last|ends?|finish\w*)"
_LA_FINE = re.compile(rf"(?i)\b{_FINE}\b(?:(?![.;:!?\n](?:\s|$))[^\n]|(?<=rata):|(?<=pagamento):){{0,60}}?(?<![\d/.-])(?:(?P<g>[0-3]?\d)(?:°|º)?[ ](?:di )?(?P<m>{'|'.join(MESI)})[ ](?:del )?(?P<a>20\d\d)|(?P<g2>[0-3]?\d)/(?P<m2>[01]?\d)/(?P<a2>20\d\d)|(?P<p>\b(?:a|ad|di|nel) )?\b(?P<m3>{'|'.join(MESI)}) (?P<a3>20\d\d))\b")


# Di che cosa parla la frase: delle rate che ha contato il programma, o non lo dice («Ha finito il…», «Finisce ad…»)
_DELLE_RATE = re.compile(r"(?i)\b(?:rat[ae]|pagament\w|pagar\w*|versament\w|prestit\w|debit\w|restitu\w+|salda\w*|estin\w+|turn[oi]|one|payment|instal\w+)\b")
_D_ALTRO = re.compile(r"(?i)\b(?:contratt\w|disdett\w|abbonament\w|garanzi\w|scuol\w|cors[oi]|vacanz\w|lavor[oi]|assicurazion\w|polizz\w|affitt\w|offert\w|promozion\w|iscrizion\w|se (?:vuoi|ogni|paghi|versi|aggiungi|preferisci)|prima del(?:la)? scadenza|in anticipo|if you)\b")


# «Con 100 euro al mese invece l'ultima rata sarebbe il 5 agosto 2028», «se saltasse un mese slitterebbe al 5 marzo»: e' un altro conto, non questo (1/1/2027: gli si metteva la data di questo)
_SE_FOSSE = re.compile(r"(?i)\b(?:invece|altrimenti|diversamente|ipotesi|instead|otherwise)\b|\b(?:slitt|finir|arriv|dur|divent|cambi|allung|accorc|spost|termin|conclud)[a-z]{0,6}ebbe(?:ro)?\b|\bse (?:[^\W\d_]{1,12} ){0,3}[^\W\d_]{2,12}(?:asse|esse|isse|assi|essi|issi|assero|essero|issero|assimo|essimo|issimo)\b|\bse (?:salt|aument|diminu|alz|abbass|raddopp|dimezz|dai|date|paghi|pagate|versi)[a-z]*\b|\bwould\b")
_CON_QUANTO = re.compile(r"(?i)\b(?:con|a|with) (\d[\d.,]*) ?(?:€|euro)|\b(?:con|with) € ?(\d[\d.,]*)")


def _e_un_altro_conto(frase: str, fatti: dict) -> bool:
    if _SE_FOSSE.search(frase):
        return True
    suoi = {round(float(v), 2) for r in fatti["righe"] for v in r.values() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    dette = [n for m in _CON_QUANTO.finditer(frase) for n in conti_fatti._numeri((m[1] or m[2]).strip(".,"))]
    return bool(dette) and not any(round(float(n), 2) in suoi for n in dette)


def _detta(chiesto: str, g: int, me: int, a: int) -> bool:
    """La data, o il mese, l'ha detto l'utente: «il contratto scade a fine giugno del 2028», «30/06/2028»."""
    nome = MESI[me - 1]
    return bool(re.search(rf"\b{nome}\b(?:\s+(?:del\s+)?{a}\b)", chiesto) or re.search(rf"(?<!\d)0?{g}[/.-]0?{me}[/.-](?:20)?{a % 100:02d}(?!\d)", chiesto) if g else re.search(rf"\b{nome}\b\s+(?:del\s+)?{a}\b", chiesto))


def la_fine(stato: dict, risposta):
    """Il foglio finiva il 5 marzo 2028 e la risposta diceva «ultimo il 5 agosto 2028» (1/1/2027): la data dell'ultima riga la dice il programma. Solo se le righe nel file sono le sue."""
    fatti = stato.get("conti_dalla_richiesta")
    if not fatti or not stato.get("righe_pronte_usate") or not isinstance(risposta, str) or not (date := _le_date(fatti)):
        return risposta
    ultima, ci_sono = date[-1], {(d.day, d.month, d.year) for d in date}
    della_fine = {round(float(v), 4) for v in fatti["righe"][-1].values() if isinstance(v, (int, float)) and not isinstance(v, bool)}   # «ultima rata: 100 € il…»
    detti = liscio(str(stato.get("chiesto") or ""))

    def giusta(m) -> str:
        mese = m["m"] or m["m3"]
        g, me, a = int(m["g"] or m["g2"] or 0), MESI.index(mese.lower()) + 1 if mese else int(m["m2"]), int(m["a"] or m["a2"] or m["a3"])
        inizio = max(risposta.rfind(x, 0, m.start()) for x in ("\n", ". ", "; ", ": ", "! ", "? ")) + 1
        frase = risposta[inizio:m.end()]
        if not 1 <= me <= 12 or _detta(detti, g, me, a) or _D_ALTRO.search(frase) or _e_un_altro_conto(frase, fatti) or not _DELLE_RATE.search(frase) and len(re.findall(r"[^\W\d_]{3,}", risposta[inizio:m.start()])) > 1:   # «il contratto finisce il 30/06/2028»: non sono le rate
            return m[0]
        if g and (g, me, a) in ci_sono and (g, me, a) != (ultima.day, ultima.month, ultima.year) and len(ci_sono) == len(date):
            in_mezzo = re.sub(r"\d[\d.,]*", lambda n: " " if conti_fatti._numeri(n[0].strip(".,")) & della_fine else n[0], m[0][:m.start("g" if m["g"] else "g2") - m.start()])
            if not _SECCA.match(re.sub(rf"(?i)^{_FINE}", "", in_mezzo)) or re.search(r"(?i)(?:\b(?:non|quasi|ancora|prima (?:di|della)|(?:pien|inter|normal|uguali|regolar)\w{0,2}|\d[\d.,]* ?(?:€|euro))\W{0,3}|\bpen)$", risposta[max(0, m.start() - 24):m.start()]):
                return m[0]
        elif (g, me, a) in ci_sono or not g and any(d.month == me and d.year == a for d in date):
            return m[0]
        if m["g"]:
            nuova, da = _a_parole(ultima), m.start("g")
        elif m["g2"]:
            nuova, da = f"{ultima:%d/%m/%Y}", m.start("g2")
        else:
            p, nome = (m["p"] or "").strip(), MESI[ultima.month - 1]
            nuova, da = ((("ad " if nome[0] == "a" else "a ") if p.lower() in ("a", "ad") else p + " ") if p else "") + f"{nome} {ultima.year}", m.start("p") if p else m.start("m3")
        return risposta[m.start():da] + nuova
    return _LA_FINE.sub(giusta, risposta)


def come_letti(stato: dict) -> str:
    """Le righe calcolate valgono come lette: «5 marzo 2028, l'ultima rata di 100 euro» era giusto, e i nostri controlli gliel'hanno fatto togliere perche' non stava scritto da nessuna parte (AI vera, 1/1/2027)."""
    fatti = stato.get("conti_dalla_richiesta")
    if not fatti:
        return ""
    righe, date = _tabella(fatti), _le_date(fatti)
    return ("CONTI GIA' FATTI da Jack con un programma:\n" + "\n".join("- " + " | ".join(conti_a_programma._bello(x) if not isinstance(x, str) else x for x in r) for r in righe[:400])
            + (f"\n- dal {_a_parole(date[0])} al {_a_parole(date[-1])}" + "".join(f"\n- {_a_parole(d)}" for d in date[:400]) if date else "") + f"\n- {len(righe) - 1} righe"
            + ("\nTotali: " + ", ".join(f"{k} {conti_a_programma._bello(v)}" for k, v in list(fatti["totali"].items())[:12]) if fatti.get("totali") else "") + "\n")


def nota(fatti: dict) -> str:
    righe = _tabella(fatti)
    mostra = righe if len(righe) <= MOSTRA else [*righe[:60], ["…"], *righe[-20:]]
    return ("\n\n(Dall'app, non dall'utente) RIGHE GIA' CALCOLATE da Jack con un programma, seguendo la richiesta qui sopra: usa queste, senza rifarle a mente e senza ricontrollarle una per una.\n" + "\n".join(" | ".join(conti_a_programma._bello(x) if not isinstance(x, str) else x for x in r) for r in mostra)
            + (f"\nSono {len(righe) - 1} righe." if len(righe) > 21 else "") + (f"\nSi comincia il {_a_parole(date[0])} e si finisce il {_a_parole(date[-1])}." if (date := _le_date(fatti)) else "")
            + ("\nTotali: " + ", ".join(f"{k} {conti_a_programma._bello(v)}" for k, v in list(fatti["totali"].items())[:12]) if fatti.get("totali") else "") + ("\nCome sono state fatte: " + "; ".join(fatti["note"]) if fatti.get("note") else "")
            + f"\nPer metterle nel file non ricopiarle: scrivi \"righe\": \"{PRONTE}\", e l'app ci mette la testata e tutte le righe. Un foglio Excel: crea_file con " + json.dumps({"formato": "excel", "titolo": "…", "fogli": [{"nome": "…", "righe": PRONTE}]}, ensure_ascii=False)
            + f"; un Word o un PDF: \"tabella\": \"{PRONTE}\". Nella risposta di' in una o due frasi quello che voleva sapere, coi numeri di qui. Se una regola non e' quella che ha detto l'utente, scrivi tu le righe giuste.)")


def _sotto_la_testata(v) -> bool:
    """[["Data", "Rata", "Resta"], ["PRONTE"]], e anche {"Data": "PRONTE"}: la testata e' gia' nelle righe vere."""
    if not isinstance(v, list) or not 1 <= len(v) <= 3:
        return False
    vale = lambda r: [str(x).strip(" \"'«».…").upper() for x in (r.values() if isinstance(r, dict) else r if isinstance(r, (list, tuple)) else [r]) if str(x if x is not None else "").strip()]  # noqa: E731
    ultima = vale(v[-1])
    return bool(ultima) and set(ultima) == {PRONTE} and all(PRONTE not in vale(r) for r in v[:-1])


def _nel_testo(testo: str, fatti: dict, tipo: str) -> str:
    """Un .csv col suo separatore, un testo semplice con le righe allineate a « | », una sezione di Word con la tabella."""
    righe = re.split(r"\r?\n", testo)
    i = next((i for i, r in enumerate(righe) if r.strip(" \"'«».…-|*").upper() == PRONTE), None)
    if i is None:
        return testo
    tab = [["" if x is None else str(x).replace(".", ",") if isinstance(x, float) else str(x) for x in r] for r in _tabella(fatti)]
    prima = next((r for r in reversed(righe[:i]) if r.strip()), "")
    segno = (next((s for s in (";", "\t", ",") if s in prima), ";") if tipo == ".csv" else " | ")
    testata = len(re.split(r"\s*[;,\t|]\s*", prima.strip(" |"))) == len(tab[0]) and len(tab[0]) > 1
    pezzi = [segno.join(f'"{x}"' if tipo == ".csv" and (segno in x or '"' in x) else x for x in r) for r in tab[1 if testata else 0:]]
    return "\n".join([*righe[:i], *pezzi, *righe[i + 1:]])


def metti(stato: dict, a: dict) -> dict:
    """Le righe vere al posto di «PRONTE», da sola o sotto a una testata scritta dall'AI; e in un testo («spese.csv», «rate.txt») le stesse righe coi loro separatori."""
    fatti = stato.get("conti_dalla_richiesta")
    if not fatti or not isinstance(a, dict):
        return a
    e_lei = lambda v: _sotto_la_testata(v) or isinstance(v, str) and v.strip(" \"'«».…").upper() == PRONTE or isinstance(v, list) and len(v) == 1 and (isinstance(v[0], str) and v[0].strip().upper() == PRONTE or isinstance(v[0], list) and len(v[0]) == 1 and str(v[0][0]).strip().upper() == PRONTE)  # noqa: E731
    fuori = dict(a)
    for k in ("righe", "tabella", "fogli"):
        if e_lei(fuori.get(k)):
            fuori[k] = [{"nome": "Foglio 1", "righe": _tabella(fatti)}] if k == "fogli" else _tabella(fatti)
            stato["righe_pronte_usate"] = True
    for k in ("fogli", "sezioni"):
        if isinstance(fuori.get(k), str) and PRONTE in fuori[k][:20_000]:   # l'elenco scritto come testo
            try:
                fuori[k] = json.loads(fuori[k])
            except ValueError:
                return fuori
    for k in ("fogli", "sezioni"):
        if isinstance(fuori.get(k), list):
            stato["righe_pronte_usate"] = stato.get("righe_pronte_usate") or any(isinstance(f, dict) and any(e_lei(f.get(q)) for q in ("righe", "tabella")) for f in fuori[k])
            fuori[k] = [{**f, **{q: _tabella(fatti) for q in ("righe", "tabella") if e_lei(f.get(q))}} if isinstance(f, dict) else f for f in fuori[k]]
            for f in fuori[k]:   # «PRONTE» scritto come testo della sezione: diventa la sua tabella
                if isinstance(f, dict) and not f.get("tabella") and not f.get("righe") and isinstance(f.get("testo"), str) and re.search(rf"(?m)^\W*{PRONTE}\W*$", f["testo"]):
                    f["testo"], f["tabella"] = re.sub(rf"(?m)^\W*{PRONTE}\W*$\n?", "", f["testo"]).strip(), _tabella(fatti)
                    stato["righe_pronte_usate"] = True
    for k in ("testo", "contenuto"):
        if isinstance(fuori.get(k), str) and PRONTE in fuori[k][:20_000]:
            nome = fuori.get("file")
            nome = str(nome[0] if isinstance(nome, list) and nome else nome or fuori.get("percorso") or "")
            if (nuovo := _nel_testo(fuori[k], fatti, ".csv" if nome.lower().endswith(".csv") or str(fuori.get("formato") or "").lower().strip(".") == "csv" else "")) != fuori[k]:
                fuori[k], stato["righe_pronte_usate"] = nuovo, True
    return fuori


def rimasta(stato: dict, a: dict) -> str:
    """«PRONTE» e' ancora li', in un posto dove le righe non si sanno mettere: il file non si scrive cosi'. "" = a posto."""
    if not stato.get("conti_dalla_richiesta") or not isinstance(a, dict):
        return ""
    return (f"NON SCRITTO ANCORA: la parola {PRONTE} finirebbe cosi' com'e' nel file. Mettila da sola al posto di tutte le righe: «righe»: \"{PRONTE}\" (o «tabella»: \"{PRONTE}\" in una sezione), senza testata e senza altre righe accanto; le mette l'app."
            if any(_c_e(a.get(k)) for k in ("righe", "tabella", "fogli", "sezioni", "testo", "contenuto", "valori", "valore")) else "")


def _c_e(v) -> bool:
    """La parola da sola, in una casella o in una riga: «PIZZE PRONTE» e' un'altra cosa."""
    if isinstance(v, str):
        if v.lstrip()[:1] in "[{" and PRONTE in v:
            try:
                return _c_e(json.loads(v))
            except ValueError:
                pass
        return any(r.strip(" \"'«».…-|*") == PRONTE for r in v[:40_000].split("\n"))
    return any(map(_c_e, v.values() if isinstance(v, dict) else v)) if isinstance(v, (dict, list, tuple)) else False


def _date_e_numeri(r) -> tuple[datetime.date | None, list[float]]:
    quando, numeri = None, []
    for x in (r.values() if isinstance(r, dict) else r if isinstance(r, (list, tuple)) else ()):
        if isinstance(x, bool) or x is None:
            continue
        if isinstance(x, str) and re.search(r"\d[/.-]\d{1,2}[/.-]\d|\d [a-z]{3,9} \d{4}", x.lower()) and (d := programmino.data(x[:40])):
            quando = quando or d
        elif isinstance(x, datetime.date):
            quando = quando or x
        elif (n := programmino.numero(x)) is not None:
            numeri.append(n)
    return quando, numeri


def fermo(stato: dict, a: dict) -> str:
    """Una tabella con le stesse date, ma una riga in meno o un importo diverso: una volta sola. "" = va bene, o e' un'altra cosa."""
    fatti = stato.get("conti_dalla_richiesta")
    if not fatti or stato.get("conti_dalla_richiesta_detto") or not isinstance(a, dict):
        return ""
    giuste = [_date_e_numeri(r) for r in fatti["righe"]]
    if any(q is None for q, _n in giuste) or len({q for q, _n in giuste}) != len(giuste):
        return ""
    for righe in [a.get("righe"), a.get("tabella"), *((f.get("righe") for f in a["fogli"][:12] if isinstance(f, dict)) if isinstance(a.get("fogli"), list) else ())]:
        if not isinstance(righe, list):
            continue
        sue = {q: n for q, n in map(_date_e_numeri, righe[:1200]) if q}
        if len(sue.keys() & {q for q, _n in giuste}) * 2 < len(giuste):
            continue
        male = [f"il {q:%d/%m/%Y} manca" if q not in sue else f"il {q:%d/%m/%Y} il programma ha {', '.join(conti_a_programma._bello(x) for x in n)} e qui c'e' {', '.join(conti_a_programma._bello(x) for x in sue[q][:6]) or 'niente'}"
                for q, n in giuste if q not in sue or sue[q] and not any(abs(abs(x) - abs(y)) < 0.011 for x in n for y in sue[q]) or q in sue and len(sue[q]) >= len(n) and not all(any(abs(abs(x) - abs(y)) < 0.011 for y in sue[q]) for x in n)]
        ultima = max(q for q, _n in giuste)
        male += [f"il {q:%d/%m/%Y} non c'e' nel conto del programma" for q in sorted(sue) if q > ultima][:3]
        if male:
            stato["conti_dalla_richiesta_detto"] = True
            return f"NON CREATO ANCORA: queste righe non sono quelle calcolate dal programma. {'; '.join(male[:6])}. Mettici le sue: \"righe\": \"{PRONTE}\", e l'app le scrive tutte. Se invece le tue seguono meglio quello che ha detto l'utente, ripeti la stessa chiamata."
    return ""
