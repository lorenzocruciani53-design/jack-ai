"""«Guarda se c'è qualche giorno che in magazzino restano in meno di due» (1/1/2027).

Provando Jack con un'AI vera: nel foglio delle ferie di gennaio ha messo le ferie giuste, e poi ha detto «restano sempre due persone», e il 21 ne restava una. Contare trentuno colonne per dieci righe a mente non si fa: lo fa il programma.
Il foglio arriva gia' letto («Bruno Sala | Magazzino | 4: F | 5: F», ufficio.py). Qui, giorno per giorno e reparto per reparto: quanti ci sono, chi manca, quali giorni stanno sotto al numero che ha detto l'utente.
- nota(): sotto alla lettura del foglio;
- dopo(): sotto a ogni cambiamento riuscito, sul foglio riletto: i conti di prima non valgono piu'.
Che cosa vuol dire ogni sigla lo dice la legenda («F = ferie»); senza, il titolo del foglio. Se non si capisce, qui si sta zitti. Solo regole, niente AI. Sta sul server."""
from __future__ import annotations

import datetime
import re

from . import foglio
from .quale_riga import liscio

_NUMERI = {n: i for i, n in enumerate("zero uno due tre quattro cinque sei sette otto nove dieci".split())} | {"un": 1, "una": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
_N = r"(\d{1,2}|" + "|".join(_NUMERI) + r")\b"
_VUOLE = re.compile(r"\b(?:(?:ne |ci |vi )?(?:rest|riman)(?:a|ano|gono|e|i|iamo|eremo|erebbe\w*|erann\w)\b|resta\w*\b|in meno di\b|almeno\b|minimo\b|meno di\b|(?:chi|quanti|quante|quando) (?:non )?(?:manc\w+|c'e|ci sono|ci siamo|siamo|sono|e)\b"
                    r"|scopert\w+|copert\w+|copertura|manca(?:no)? (?:la )?(?:gente|personale|persone|qualcuno)\b|sotto ?organico|assent[ei]\b|da sol[oaie]\b|nessuno\b|stess[oi] giorn[oi]\b|insieme\b|sovrappo\w+|accavall\w+|quanti (?:siamo|saremo|ne)\b|in servizio\b"
                    r"|how many|understaff\w+|fewer than|less than|at least|who(?:'s| is) (?:off|missing|away|out)|uncovered|wie viele|mindestens|weniger als|combien|au moins|moins de|cuant[oa]s|al menos|menos de|quant[oa]s|pelo menos)")
# «Almeno tre giorni di ferie», «meno di due turni»: quel numero non sono persone (1/1/2027). «Almeno due assenti»: sono quelli che mancano, non quelli che restano
_COSE = (r"(?: o \w{1,8})?(?: inter[ie]| altr[ie]| sol[ie])? (?:giorn(?:o(?! per)|i|at[ae])|gg|ferie|turn[oi]|or[ae]|mezz[ae]|minut[oi]|volt[ae]|settiman[ae]|mes[ei]|permess[oi]|ripos[oi]|assenz[ae]|festiv(?:[io]|ita)|domeniche|sabati|weekend|mattine|pomeriggi|sere|notti|"
         r"(?:full |whole )?(?:days?|hours?|shifts?|weeks?|times|nights)|tagen?|stunden|schichten|wochen|jours?|heures?|semaines?|conges|dias?|horas?|turnos?|vacaciones|semanas?|veces|vezes)\b")
_NON_PERSONE = re.compile(rf"\b(?:(?:in )?meno di|almeno(?: in| per)?|(?:un )?minimo(?: di)?|sotto (?:i|le|a|ai|alle)|fewer than|less than|at least|mindestens|weniger als|au moins|moins de|al menos|menos de|pelo menos) {_N}{_COSE}")
_NON_CHI_RESTA = rf"(?!{_COSE}|(?: persone| dipendenti| collegh?i)?(?: assent[ei]\b| in (?:ferie|malattia|permesso)\b| a casa\b| malat[ie]\b))"
_SOTTO = re.compile(rf"\b(?:(?:in )?meno di|almeno(?: in)?|(?:un )?minimo(?: di| in)?|sotto (?:i|le|a|ai|alle)|fewer than|less than|at least|mindestens|weniger als|au moins|moins de|al menos|menos de|pelo menos) {_N}{_NON_CHI_RESTA}")
_TROPPI = re.compile(rf"\b(?:piu di|oltre|more than) {_N} (?:persone )?(?:in ferie|assenti|via|a casa|mancano|che mancano|off|away)")
_DA_SOLO = re.compile(rf"\b(?:da sol[oaie]|(?:uno solo|una sola|un solo|solo un[oa]|just one|only one){_NON_CHI_RESTA}|alone)\b")
_NESSUNO = re.compile(r"\b(?:nessuno(?! (?:\S{1,12} ){0,3}(?:ferie|assent[ei]|malattia|permesso|a casa)\b)|scopert\w+|uncovered|nobody|no one)\b")
_LEGENDA = re.compile(r"(?<![\w=])([A-Za-z]{1,4}|\d{1,2})\s{0,6}[=:]\s{0,6}([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ' ]{2,40}?)(?=\s{2,}|\s*[|;,.)\n]|\s{0,6}[A-Za-z]{1,4}\s{0,6}[=:]|$)")
_MANCA = re.compile(r"ferie|malatt|assen|ripos|conged|matern|patern|infortun|aspettativ|\b104\b|lutto|festiv|chius|non (?:c'e|viene|disponibil|lavora)|a casa|holiday|vacation|sick|\boff\b|leave|absen|urlaub|krank|\bfrei|vacaciones|\bbaja|folga|doente")
_PERMESSO = re.compile(r"permess|\brol\b|ritard|visita|permit|\bore\b")
_LAVORA = re.compile(r"present|mattin|pomerig|\bsera|notte|nottur|turno|giornat|lavor|smart|remoto|trasfert|\bcorso|servizio|apertur|straordin|diurn|morning|afternoon|evening|night|shift|work|dienst|fruh|spat|matin|apres|soir|nuit|manana|tarde|noche|manha|noite")
_SOLO_NUMERO = re.compile(r"\d{1,2}(?:[.,]\d{1,2})?")
_TITOLO = {"turni": {"m": "mattina", "p": "pomeriggio", "n": "notte", "s": "sera", "r": "riposo", "f": "ferie", "g": "giornata"},
           "presenze": {"p": "presente", "x": "presente", "a": "assente", "f": "ferie", "m": "malattia", "r": "riposo"},
           "ferie": {"f": "ferie", "fe": "ferie", "m": "malattia", "mal": "malattia", "p": "permesso", "a": "assente", "x": "assente", "r": "riposo"}}
_NON_E_UNO = re.compile(r"(?:tot(?:ale|ali)?|present[ei]|assent[ei]|somma|media|copertura|in servizio|organico|legenda|nota|note|n\.?b\.?|minimo)\b")
_E_IL_REPARTO = re.compile(r"repart|squadr|uffici|settor|mansion|ruol|sede|grupp|area|team|depart|categor|livell|qualific|abteil|service|equipe")
_ALTRA_COLONNA = re.compile(r"tel|cell|matricol|codic|\bcod|mail|contratt|\bore\b|\bnot[ae]\b|data|nascit|assunzion|\bid\b|\bn[.°]?$|numero|residu|saldo")
_E_IL_NOME = re.compile(r"nom[ei]|nominativ|cognom|dipendent|volontari|operator|collaborat|person|addett|lavorator|name|employee|mitarbeiter")
_SETTIMANA = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
_UN_MESE = re.compile(r"\b(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\b")
# «La mattina restano in meno di due?»: in un foglio di turni si contano solo quelli di mattina (1/1/2027)
_FASCE = {"la mattina": re.compile(r"(?<!buona )\bmattin|\bmattut|\bmornings?\b|vormittag|\bmatin\b|\bmanha\b|\b(?:la|de|por) manana\b"), "il pomeriggio": re.compile(r"(?<!buon )\bpomerig|\bafternoons?\b|nachmittag|apres.midi|\bla tarde\b|\b(?:a|de|da) tarde\b"),
          "la sera": re.compile(r"(?<!buona )(?<!questa )(?<!entro )\bser(?:a|e|ale|ali|ata|ate)\b|\bevenings?\b|\babends?\b|\bsoir(?:ee)?\b|\bnoite\b"), "la notte": re.compile(r"(?<!buona )\bnott(?:e|i|urn[oiae])\b|\bnights?\b|\bnachts?\b|\bnuits?\b|\bnoches?\b")}
# I numeri nelle caselle: le ore fatte, o un segno sui giorni di ferie? Lo dice il titolo
_E_DI_FERIE, _E_DI_TURNI, _E_DI_ORE = re.compile(r"ferie|assenz|permess|malatt|holiday|urlaub|conges|vacacion"), re.compile(r"presenz|\bturn[oi]\b|\borari[o]?\b|lavor|timesheet|arbeitszeit"), re.compile(r"\bor[ae]\b|\bhours\b|\bstunden|\bheures\b|\bhoras\b")
# Il titolo di una delle tabelle del foglio: «CUCINA» e' il reparto, «Turni di febbraio 2027» no
_GENERICO = re.compile(r"\b(?:ferie|assenz[ae]|permess[oi]|malatti[ae]|turn[oi]|presenz[ae]|orari\w?|ore|foglio|tabella|elenco|piano|calendario|prospetto|personale|mese|anno|di|del\w*|in|al\w*|dal\w*|per|il|la|lo|i|gli|le|e|\d+)\b|[^\w\s'&/]")
_UN_TITOLO = re.compile(r"\b(?:ferie|assenz[ae]|permess[oi]|turn[oi]|presenz[ae]|orari\w?|20\d\d|contatti|telefon[oi]|recapit[oi]|rubrica|numeri|indirizz[oi]|riepilogo|totali|legenda|note|responsabil[ei]|referent[ei]|repart[oi]|squadr[ae]|settor[ei]|turnazione)\b|:\s*$")
_MESI = {m: i for i, m in enumerate("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split(), 1)}


def _quanti(t: str) -> int:
    return int(t) if t.isdigit() else _NUMERI.get(t, 0)


def _richiesta(stato: dict, chiesto) -> str:
    """Quello che ha chiesto, anche nei messaggi di prima: «Bruno Sala» risponde a una domanda, e la richiesta dei giorni sta sopra."""
    sue = [str(t)[-1500:] for chi, t in (stato.get("detti_prima") or [])[-6:] if chi == "user"]
    return liscio(" \n ".join([*sue, str(chiesto or "")[:6000]]))


def _lo_chiede(t: str) -> bool:
    return bool(_VUOLE.search(_NON_PERSONE.sub(" ", t)))


def _quando(stato: dict, chiesto) -> tuple[str, str]:
    """(la frase dove lo chiede, il resto di quel messaggio e di quelli dopo): «la mattina restano in meno di due?» parla di un turno, «domani mattina lo dico al capo» chissa'. Quello che ha detto prima non conta. «E la mattina?», dopo, si'."""
    pezzi = _richiesta(stato, chiesto).split(" \n ")
    da = max((i for i, t in enumerate(pezzi) if _lo_chiede(t)), default=0)
    frasi = [(f, _lo_chiede(f)) for f in re.split(r"[.?!;\n]+", pezzi[da])] + [(t, len(t.split()) < 5) for t in pezzi[da + 1:]]
    return " . ".join(f for f, e_qui in frasi if e_qui), " . ".join(f for f, e_qui in frasi if not e_qui)


def serve(stato: dict, chiesto) -> bool:
    return _lo_chiede(_richiesta(stato, chiesto))


def _di_che_giorno(giorni: list[tuple], iniziali: list[str], prima: str) -> list[int]:
    """Per ogni colonna il giorno della settimana, 0 = lunedi' (-1 = non si sa). Dalla riga «v s d l», dalle date, o da «gennaio 2027» nel titolo."""
    if sum(1 for x in iniziali if x) * 2 >= len(giorni):   # sabato e domenica vicini si riconoscono anche dalle lettere sole
        corte = [liscio(x).strip(" .")[:3] for x in iniziali]
        quali = {"lun": 0, "mar": 1, "mer": 2, "gio": 3, "ven": 4, "sab": 5, "dom": 6, "mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}
        if all(x in quali for x in corte if x):
            return [quali.get(x, -1) for x in corte]
        da = next((k for k in range(7) if all(not x or x == "lmmgvsd"[(i + k) % 7] for i, x in enumerate(corte))), None)
        return [-1 if da is None else (i + da) % 7 for i in range(len(giorni))]
    prima = foglio.senza_altre_date(prima)   # «Aggiornato al 28 dicembre 2026» non e' il mese del foglio
    mesi, anni = {_MESI[m] for m in re.findall(r"[a-z]+", prima) if m in _MESI}, {int(a) for a in re.findall(r"(?<!\d)(20\d\d)(?!\d)", prima)}
    fuori = []
    for g, m, a in giorni:
        m, a = m or (next(iter(mesi)) if len(mesi) == 1 else 0), a or (next(iter(anni)) if len(anni) == 1 else 0)
        try:
            fuori.append(datetime.date(a, m, g).weekday() if a and m else -1)
        except ValueError:
            fuori.append(-1)
    return fuori if giorni[0][0] < giorni[-1][0] or any(m for _g, m, _a in giorni) else [-1] * len(giorni)   # dal 21 al 20: il mese cambia a meta'


def _chi_e_dove(cima: list[str], sinistra: list[str]) -> tuple[str, str]:
    """(nome, reparto) di una riga: di solito nell'ordine, ma c'e' chi mette prima il reparto, o cognome e nome in due colonne."""
    if len(cima) != len(sinistra):
        return sinistra[0], sinistra[1] if len(sinistra) > 1 else ""
    come = [liscio(x) for x in cima]
    dove = next((i for i, x in enumerate(come) if _E_IL_REPARTO.search(x) and not _E_IL_NOME.search(x)), None)
    nomi = [i for i, x in enumerate(come) if _E_IL_NOME.search(x) and i != dove][:2] or [next((i for i in range(len(come)) if i != dove), 0)]
    if dove is None:   # senza un titolo che lo dica: la colonna subito dopo il nome
        dove = next((i for i in range(nomi[-1] + 1, len(come)) if not _ALTRA_COLONNA.search(come[i])), None)
    return " ".join(sinistra[i] for i in nomi if sinistra[i]), sinistra[dove] if dove is not None else ""


_COL_SUO_GIORNO = re.compile(r"\S{1,8}: ")


def _testa(riga: str, campi: list[str]):
    """(da che posto, i giorni) se e' la riga coi giorni in cima; True se sono i titoli di un'altra tabella («Nome | Ruolo | Telefono»); None se non e' ne' l'una ne' l'altra."""
    if len(campi) > 7 and not re.search(r"(?:^| )\S{1,8}: ", riga) and (trovati := foglio.giorni_in_fila(campi)):
        return trovati
    return True if 1 < len(campi) < 40 and foglio.altri_titoli([_COL_SUO_GIORNO.sub("", x, count=1) for x in campi]) else None


def _e_un_titolo(riga: str, primo: str, gente: list[tuple]) -> bool:
    """Una casella sola, subito sopra a un'altra tabella: «SALA», «Febbraio», «Contatti»; o una parola qualunque, se anche la prima tabella ne aveva una cosi' («Cucina») o se gli altri hanno tutti nome e cognome. Se no puo' essere uno senza nemmeno un segno."""
    t = liscio(riga)
    return len(riga) <= 60 and bool(riga.isupper() and len(riga) > 2 or _UN_MESE.search(t) or _UN_TITOLO.search(t) or _nome_di(primo) or " " not in riga and len(gente) > 1 and all(" " in chi for chi, _r, _d in gente))


def _del_primo(x: str, sopra: str) -> bool:
    """La riga sopra alla prima tabella che non vale per la seconda: «Gennaio» quando questa e' «Febbraio», «Turni cucina» quando questa e' «Ferie sala». La legenda vale per tutte."""
    a, b = liscio(x), liscio(sopra)
    tipo = lambda t: _E_DI_FERIE.search(t) or _E_DI_TURNI.search(t)  # noqa: E731
    return not _LEGENDA.search(x) and bool(_UN_MESE.search(a) and _UN_MESE.search(b) or tipo(a) and tipo(b))


def _titolo_vero(riga: str) -> str:
    """«Aggiornato al 28 dicembre 2026», «Roma, 28/12/2026» non sono il titolo di una tabella."""
    return "" if " | " in riga or foglio.senza_altre_date(liscio(riga)) != liscio(riga) else " ".join(riga.split())[:60]


def _nome_di(titolo: str) -> str:
    """Il reparto detto dal titolo di una tabella: «CUCINA», «Turni cucina gennaio 2027» → Cucina. "" = «Ferie gennaio 2027»."""
    t = " ".join(_UN_MESE.sub(" ", _GENERICO.sub(" ", _UN_MESE.sub(" ", liscio(titolo)))).split())
    return t.capitalize() if 2 < len(t) <= 40 and len(t.split()) < 4 and re.search(r"[a-z]{3}", t) else ""


def griglie(testo) -> list[dict]:
    """I fogli a giorni dentro a un Excel letto: {foglio, titolo, prima, giorni, settimana, gente: [(nome, reparto, {posto: sigla})], legenda}."""
    fuori, testo = [], str(testo or "")
    if len(testo) > 400_000:   # un conto fatto a meta' e detto esatto e' peggio di nessun conto
        return []
    for pezzo in re.split(r"(?m)^\[Foglio: ", testo)[:40]:
        nome, _a_capo, corpo = pezzo.partition("]\n")
        righe, adesso = corpo.splitlines(), None
        if len(righe) > 600:
            continue
        prima, sopra, primo, chiusa = [nome], "", "", ""
        tutti = [[x.strip() for x in riga.split(" | ")] for riga in righe]
        teste = [_testa(riga, campi) for riga, campi in zip(righe, tutti)]
        for k, (riga, campi) in enumerate(zip(righe, tutti)):
            if isinstance(teste[k], tuple):
                da, giorni = teste[k]
                if adesso is None:
                    sopra = primo = _titolo_vero(prima[-1]) if len(prima) > 1 else ""
                    davanti = prima[-12:]
                else:   # la seconda tabella dello stesso foglio: il titolo di tutte, e il suo. «Gennaio» sopra alla prima non e' il mese di questa
                    davanti = [x for x in prima[-12:] if not _del_primo(x, sopra)] + [sopra]
                chiusa = ""
                adesso = {"foglio": nome.strip(), "titolo": _titolo_vero(sopra), "prima": liscio(" \n ".join(davanti)), "giorni": giorni, "nomi": campi[da:da + len(giorni)], "a_sinistra": campi[:da], "iniziali": [""] * len(giorni), "gente": [], "altro": [], "forse": []}
                fuori.append(adesso)
                titolo = sopra = ""
                continue
            if adesso is None:
                prima.append(riga)
                continue
            if teste[k] and not adesso["gente"] and not chiusa:   # i nomi delle colonne sotto ai giorni
                adesso["a_sinistra"] = campi
                continue
            if teste[k] and campi == [x for x in adesso["a_sinistra"] if x]:   # «Nome | Reparto» un'altra volta
                continue
            if teste[k]:   # un'altra tabella, coi telefoni: quelle persone le ho gia' contate
                chiusa, sopra = chiusa or ("larga" if len(campi) > len(adesso["a_sinistra"]) else "stretta"), ""
                continue
            if len(campi) == 1 and campi[0] and "=" not in riga and k + 1 < len(righe) and teste[k + 1]:
                if chiusa or _e_un_titolo(riga, primo, adesso["gente"]):
                    sopra = riga
                    continue
                adesso["dubbio"] = adesso.get("dubbio") or len(adesso["a_sinistra"]) < 2   # «Ugo», senza nemmeno un segno, o il titolo di quella sotto?
            posti = {n: i for i, n in enumerate(adesso["nomi"])}
            sinistra, dentro = [], {}
            for x in campi:
                n, due, v = x.partition(": ")
                if due and n in posti:
                    dentro[posti[n]] = v.strip()
                elif not dentro and not (due and n not in posti and len(sinistra) >= max(1, len(adesso["a_sinistra"]))):
                    sinistra.append("" if x == "(vuota)" else x)
            if sinistra[:1] == ["(giorni della settimana)"]:
                adesso["iniziali"] = [dentro.get(i, "") for i in range(len(posti))]
                continue
            if chiusa and not re.search(r"\w\s{0,6}=\s{0,6}\w", riga):
                adesso["dubbio"] = adesso.get("dubbio") or bool(dentro) and chiusa == "stretta"   # coi titoli cambiati, ma ancora i giorni: non si sa di chi sono
                continue
            chi, suo = _chi_e_dove(adesso["a_sinistra"], sinistra) if sinistra else ("", "")
            if re.search(r"\w\s{0,6}=\s{0,6}\w", riga) and not dentro:
                adesso["altro"].append(riga)
            elif dentro and not re.search(r"[^\W\d]", chi) and not any(x for x in sinistra) and any(re.search(r"[^\W\d]", v) for v in dentro.values()):
                adesso["dubbio"] = True   # una seconda riga della stessa persona: non si sa come contarla
            elif not re.search(r"[^\W\d]", chi) or _NON_E_UNO.match(liscio(chi)) or len(chi) > 60 or not dentro and next(iter(liscio(chi).split()), "") in _MESI:
                adesso["altro"].append(riga)
            elif len(sinistra) == 1 and not dentro and chi.isupper() and len(chi) > 2:   # «MAGAZZINO», e sotto i suoi
                titolo = chi.capitalize()
            elif len(sinistra) == 1 and not dentro and len(adesso["a_sinistra"]) > 1:
                adesso["forse"].append(len(adesso["gente"]))   # una nota, o uno senza il reparto e senza nemmeno un segno
                adesso["gente"].append((chi, "", {}))
            else:
                adesso["gente"].append((chi, suo or titolo, dentro))
    for g in fuori:
        scritti = [r for _c, r, _d in g["gente"] if r]
        if scritti and g["gente"][0][1] and len(scritti) == len(set(scritti)) < len(g["gente"]):   # «Magazzino» scritto una volta sola, e sotto vuoto: le caselle unite
            ultimo = ""
            g["gente"] = [(c, ultimo := r or ultimo, d) for c, r, d in g["gente"]]
        else:
            g["non_contati"] = [g["gente"][i][0] for i in g["forse"]]
            g["gente"] = [x for i, x in enumerate(g["gente"]) if i not in g["forse"]]
        g["settimana"] = _di_che_giorno(g["giorni"], g["iniziali"], g["prima"])
        g["legenda"] = {liscio(m[1]): liscio(m[2]).strip() for x in [*g["prima"].splitlines(), *g["altro"]] for m in _LEGENDA.finditer(x)}
        if g["a_sinistra"][1:] and not any(_E_IL_REPARTO.search(liscio(x)) for x in g["a_sinistra"]) and len({r for _c, r, _d in g["gente"]}) == len(g["gente"]) > 2:   # «Telefono», «Matricola»: diverso per ognuno, non e' un reparto
            g["gente"] = [(c, "", d) for c, _r, d in g["gente"]]
        insieme = [x for x in fuori if x["foglio"] == g["foglio"]]
        if len(insieme) > 1:   # «CUCINA» e «SALA», una tabella sotto all'altra (1/1/2027): i due conti dicevano tutti e due «In tutto»
            g["tabella"] = f", tabella «{g['titolo']}»" if g["titolo"] else f", {[x is g for x in insieme].index(True) + 1}a tabella"
            if (reparto := _nome_di(g["titolo"])) and not any(r for _c, r, _d in g["gente"]):
                g["gente"] = [(c, reparto, d) for c, _r, d in g["gente"]]
    return [g for g in fuori if len(g["gente"]) > 1 and not g.get("dubbio")]


def _i_numeri(g: dict) -> str:
    """Un numero in una casella: «lavora» = le ore che ha fatto, «manca» = un 1, un 8 o un 4 segnati sui giorni di ferie (1/1/2027: gli altri giorni «non c'era nessuno»), "" = non si sa."""
    titolo = _LEGENDA.sub(" ", g["prima"])
    pieno = 2 * sum(bool(_SOLO_NUMERO.fullmatch(v)) for _c, _r, d in g["gente"] for v in d.values()) >= len(g["gente"]) * len(g["giorni"])
    ferie, turni = _E_DI_FERIE.search(titolo), _E_DI_TURNI.search(titolo)
    if ferie and not turni:
        return "" if pieno else "manca"
    return "lavora" if pieno or not ferie and (turni or _E_DI_ORE.search(titolo)) else ""


def _sigle(g: dict, chiesto: str) -> tuple[dict[str, str], dict[str, str]] | None:
    """({sigla: «manca», «permesso» o «lavora»}, {sigla: con le parole}). None = ce n'e' una che non si sa che cosa vuol dire."""
    titolo = next((t for t, parole in (("turni", r"\bturn[oi]\b"), ("ferie", r"ferie|assenz|permess|malatt|holiday|urlaub|conges"), ("presenze", r"presenz")) if re.search(parole, g["prima"])), "")
    if titolo == "ferie" and "presenz" in g["prima"]:
        titolo = "ferie" if g["legenda"] else ""
    titolo = titolo or ("ferie" if re.search(r"\bferie\b|\bassen", chiesto) and not re.search(r"\bturn[oi]\b", chiesto) else "")
    fuori, parole, tutte = {}, {}, {liscio(v) for _c, _r, d in g["gente"] for v in d.values()}
    numeri = {s: float(s.replace(",", ".")) for s in tutte if _SOLO_NUMERO.fullmatch(s) and s not in g["legenda"]}
    come = _i_numeri(g) if numeri else ""
    if numeri and (not come or come == "manca" and min(numeri.values()) == 0):
        return None
    for s in tutte:
        if s in numeri:
            fuori[s] = "lavora" if come == "lavora" and numeri[s] else "manca" if come == "lavora" or numeri[s] >= 6 or numeri[s] == max(numeri.values()) == 1 else "permesso"
            if come == "manca":
                parole[s] = "assente" if fuori[s] == "manca" else "assente, forse solo per qualche ora"
            continue
        detto = g["legenda"].get(s) or (s if len(s) > 3 else _TITOLO.get(titolo, {}).get(s, "") if not g["legenda"] else "")
        if "chiusur" in detto and any("apertur" in x for x in g["legenda"].values()):   # «A = apertura, C = chiusura»: il turno di chi chiude, non il giorno chiuso
            fuori[s], parole[s] = "lavora", detto
            continue
        che = "permesso" if _PERMESSO.search(detto) else "manca" if _MANCA.search(detto) else "lavora" if _LAVORA.search(detto) else ""
        if not che:
            return None
        fuori[s], parole[s] = che, detto
    return None if come == "manca" and "lavora" in fuori.values() else (fuori, parole)   # chi non ha niente c'e' o non c'e'?


def _di_che_turno(g: dict, quando: tuple[str, str], sigle: dict, parole: dict) -> list[tuple[str, set]] | None:
    """[(«la mattina», {«m»})]: ha chiesto di un turno solo, e si contano solo quelle sigle. [] = non ne ha parlato, o il foglio non ha turni. None = non si sa quali sono."""
    chieste, altrove = ([f for f, m in _FASCE.items() if m.search(t)] for t in quando)
    dette = {s: {f for f, m in _FASCE.items() if m.search(d)} for s, d in parole.items()}
    if not chieste and not altrove or "lavora" not in sigle.values() and not any(dette.values()):
        return []
    if not chieste:
        return None
    fuori = [(f, {s for s, sue in dette.items() if f in sue}) for f in chieste]
    if any(bool(dette.get(s)) != (che == "lavora") for s, che in sigle.items()) or not all(s for _f, s in fuori):   # «G = giornata», «FM = ferie di mattina»
        return None
    return None if "la sera" in chieste and not g["legenda"] and "n" in sigle else fuori   # M, P, N e S senza legenda: la S puo' essere lo smonto


def _giorno(g: dict, i: int) -> str:
    return (f"{_SETTIMANA[g['settimana'][i]]} " if g["settimana"][i] >= 0 else "") + g["nomi"][i].split(" ")[-1]


def _nominato(reparto: str, chiesto: str) -> bool:
    return bool(reparto) and bool(re.search(rf"\b{re.escape(liscio(reparto)[:-1] if len(reparto) > 4 else liscio(reparto))}\w{{0,2}}\b", chiesto))


def _di_uno(g: dict, chiesto: str, quando: tuple[str, str]) -> str:
    """Le righe della nota per un foglio. "" = non si capisce."""
    if not (capite := _sigle(g, chiesto)) or (turni := _di_che_turno(g, quando, *capite)) is None:
        return ""
    conti = [_contati(g, chiesto, *capite, *t) for t in turni or [("", set())]]
    return "\n".join(conti) if all(conti) else ""


def _contati(g: dict, chiesto: str, sigle: dict, parole: dict, turno: str, suoi: set) -> str:
    """I giorni contati. «turno», «suoi»: solo chi ha una di quelle sigle; chi ne ha un'altra, in quel turno non c'e'."""
    a_turni = "lavora" in sigle.values()   # se chi c'e' ha una sigla, il vuoto vuol dire che non c'e'
    reparti = {}
    for chi, reparto, d in g["gente"]:
        reparti.setdefault(reparto, []).append((chi, d))
    senza = [chi for chi, _d in reparti.get("", [])] if len(reparti) > 1 else []   # di questi non c'e' scritto il reparto
    nominati = [r for r in reparti if _nominato(r, chiesto)]
    if not nominati and len(reparti) > 8:
        return ""
    troppi = max([_quanti(m[1]) for m in _TROPPI.finditer(chiesto)], default=0)
    sotto = max([_quanti(m[1]) for m in _SOTTO.finditer(chiesto)], default=0) or (2 if _DA_SOLO.search(chiesto) else 1 if _NESSUNO.search(chiesto) else 0)
    righe, permessi = [], False
    festa = [s >= 5 for s in g["settimana"]]
    if a_turni and any(festa[i] and sigle[liscio(v)] == "lavora" for _c, _r, d in g["gente"] for i, v in d.items()):   # si lavora anche la domenica
        festa = [False] * len(festa)
    if not nominati and len(reparti) > 1:
        reparti = {"": [q for gente in reparti.values() for q in gente], **{r: gente for r, gente in reparti.items() if r and len(gente) >= sotto}}
    for reparto in nominati or reparti:
        gente, per_giorno = reparti[reparto], []
        for i in range(len(g["giorni"])):
            manca = [(liscio(d[i]) not in suoi if turno else sigle[liscio(d[i])] != "lavora") if d.get(i) else a_turni for _chi, d in gente]
            via = [(chi, d.get(i, "")) for (chi, d), no in zip(gente, manca) if no]
            incerti = [chi for chi, v in via if v and sigle[liscio(v)] == "permesso"]
            per_giorno.append((i, [chi for (chi, _d), no in zip(gente, manca) if not no], via, incerti))
        def dice(x) -> str:
            i, ci_sono, via, incerti = x
            detti = [f"{chi} ({v})" if v else chi for chi, v in via if v or not a_turni]
            t = f"{_giorno(g, i)} " + (f"{'ne resta 1' if len(ci_sono) == 1 else f'ne restano {len(ci_sono)}'}" + (f" ({', '.join(ci_sono)})" if len(ci_sono) < 13 else "") if ci_sono else "non c'e' nessuno")
            t += (", non ci sono " if turno else ", manca " if len(detti) == 1 else ", mancano ") + ", ".join(detti[:20]) if detti else ""
            return t + (f" [solo se il permesso di {', '.join(incerti)} e' per tutto il giorno: se e' di poche ore, c'e']" if incerti and sotto and len(ci_sono) + len(incerti) >= sotto else "")
        testa = f"{reparto or 'In tutto'}{turno and ', ' + turno}, {len(gente)} persone ({', '.join(chi for chi, _d in gente[:12])}{'…' if len(gente) > 12 else ''})"
        permessi = permessi or any(x[3] for x in per_giorno)
        if sotto and len(gente) < sotto:
            righe.append(f"- {testa}: sono meno di {sotto} anche quando ci sono tutti.")
            continue
        cerca = (lambda x: len(x[2]) > troppi) if troppi else (lambda x: len(x[1]) < sotto) if sotto else None  # noqa: E731
        feriali, di_festa = [x for x in per_giorno if not festa[x[0]]], [x for x in per_giorno if festa[x[0]]]
        quale = f"piu' di {troppi} assenti" if troppi else "nessuno" if sotto == 1 else f"meno di {sotto}"
        if cerca:
            trovati = [x for x in feriali if cerca(x)]
            righe.append(f"- {testa}. Giorni con {quale}: " + ((f"sono {len(trovati)}. " if len(trovati) > 1 else "uno solo. ") + "; ".join(map(dice, trovati[:16])) + "." if trovati else "nessun giorno" + (", neanche uno." if feriali else ".")))
            if (nelle_feste := [x for x in di_festa if cerca(x) and x[2]]) and not a_turni:
                righe.append(f"  Di sabato e domenica (di solito non contano): {'; '.join(map(dice, nelle_feste[:6]))}.")
        poche = min((len(x[1]) for x in feriali), default=len(gente))
        if not cerca or not trovati:
            i_meno = [x for x in feriali if len(x[1]) == poche]
            righe.append((f"- {testa}. " if not cerca else "  ") + (f"Ne restano sempre {poche}." if len(i_meno) == len(feriali) else f"Il minimo e' {poche}: " + "; ".join(map(dice, i_meno[:10])) + ("…" if len(i_meno) > 10 else "") + "."))
        if not cerca:
            con_assenti = [x for x in feriali if x[2]]
            righe.append("  Chi manca, giorno per giorno: " + "; ".join(f"{_giorno(g, i)} " + ", ".join(f"{chi} ({v})" if v else chi for chi, v in via) for i, _c, via, _p in con_assenti[:31]) + "." if con_assenti and not a_turni else "")
    come = ", ".join(f"{s.upper()} = {d}" for s, d in sorted(parole.items()) if s != d)
    spiega = f"Foglio «{g['foglio']}»{g.get('tabella', '')}" + (f" ({come})" if come else "") + "." + (f" Contata solo {turno}: chi fa un altro turno lì non c'e'." if turno else "") + (" Il permesso l'ho contato come un'assenza." if permessi else "") + (" Sabati e domeniche a parte." if any(festa) else "") + (f" Senza reparto scritto: {', '.join(senza[:8])}." if senza else "")
    spiega += f" Non ho contato queste righe, senza reparto e senza segni: {', '.join(g['non_contati'][:6])}." if g.get("non_contati") else ""
    return spiega + "\n" + "\n".join(r for r in righe if r.strip())


def _nota(stato: dict, detto, testi, testa: str) -> str:
    fatte, chiesto, quando = [], _richiesta(stato, detto), _quando(stato, detto)
    for testo in testi:
        fogli = griglie(testo)
        detti = [g for g in fogli if any(m in (liscio(g["titolo"]) if _UN_MESE.search(liscio(g["titolo"])) else liscio(g["foglio"])) and m in chiesto for m in _MESI)] or fogli
        suoi = {g["foglio"] for g in detti if "tabella" in g and any(_nominato(r, chiesto) for _c, r, _d in g["gente"])}   # «in cucina»: la tabella della cucina, e non quella della sala che le sta sotto
        detti = [g for g in detti if g["foglio"] not in suoi or any(_nominato(r, chiesto) for _c, r, _d in g["gente"])]
        fatte += [x for g in detti if (x := _di_uno(g, chiesto, quando))] if len(detti) < 4 else []   # dodici mesi, e non ha detto quale
    return f"\n\n(Dall'app, non dall'utente: {testa}\n" + "\n".join(fatte)[:3500] + "\nQuesti conti sono esatti: di' all'utente questi giorni, e non ricontarli a mente.)" if fatte else ""


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    """Il foglio appena letto, gia' contato. "" = non l'ha chiesto, o non e' un foglio a giorni."""
    if not testi or not serve(stato, chiesto):
        return ""
    return _nota(stato, chiesto, testi.values(), "chi c'e' e chi manca, contato giorno per giorno sul foglio com'e' adesso. Se ci cambi qualcosa lo riconto io, e te lo scrivo sotto.")


def dopo(stato: dict, chiesto, testo: str) -> str:
    """Il foglio e' cambiato, ed e' stato riletto: i conti di prima non valgono piu'."""
    return _nota(stato, chiesto, [testo], "il foglio e' cambiato, e l'ho riletto: chi c'e' e chi manca, ricontato adesso. Vale questo, non quello di prima.") if testo and serve(stato, chiesto) else ""
