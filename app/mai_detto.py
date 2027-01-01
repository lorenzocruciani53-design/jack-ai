"""Un dato che l'utente non ha detto non si inventa (24/12/2026).

Provando Jack con un'AI vera: «In quale sede c'è «Il nome della rosa»?». Bastava leggere la pagina; lei ha aperto il modulo della prenotazione e ci ha scritto «Mario Rossi» e la tessera
«123456». Non l'ha inviato, ma quei dati non glieli aveva dati nessuno. Qui si ferma prima:
- nome, telefono, mail, indirizzo, tessera, codice fiscale, IBAN, data di nascita: ci va solo quello che ha detto l'utente, o che Jack ha letto da qualche parte;
- il pulsante che manda via un modulo, a chi voleva soltanto sapere una cosa, non si preme.

Il dato rifiutato non si ripete nella risposta: se no la volta dopo sembrerebbe letto. Solo regole, niente AI; sta sul server, quindi vale per ogni computer, per i programmi e per i siti."""
from __future__ import annotations

import datetime
import difflib
import re

from . import dato_rimasto, date_campo, dieta, elenco_visto, estranei, fatto_lingue, fine_lavoro, pc_pagina, verita

_I = re.IGNORECASE
_PERSONALI = re.compile(
    r"\b(?:nome\s?(?:e|ed|&|/|\+)\s?cognome|cognome|nome completo|nominativo|intestatari[oa]|nome (?:del |della |dell'\s?)?(?:clienti?|ospite|paziente|contatto|referente|titolare|iscritt[oa]|passegger[oa]|soci[oa])|"
    r"telefono|cellulare|recapito|e-?mail|posta elettronica|indirizzo|residenza|domicilio|tessera|codice (?:fiscale|cliente|socio|tessera)|partita iva|p\.? ?iva|iban|data di nascita|nat[oa] il|"
    r"passaporto|patente|carta d['’]identit[aà]|numero (?:del |di |della )?documento|"
    r"(?:full|first|last|family|given|your|customer|guest|contact|patient) name|surname|phone|mobile|(?:home|street|postal|billing|shipping|your) address|(?:membership|member|library|loyalty|card) (?:card|number|id)|"
    r"tax (?:code|id)|vat (?:number|id|no)|passport|social security|date of birth|birth ?da(?:te|y)|"
    r"apellidos?|nombre (?:y apellidos?|completo)|tel[eé]fono|m[oó]vil|correo|direcci[oó]n|dni|nif|fecha de nacimiento|"
    r"nom (?:de famille|complet|et pr[eé]nom)|pr[eé]nom|t[eé]l[eé]phone|portable|courriel|adresse|date de naissance|num[eé]ro de (?:carte|client)|"
    r"vorname|nachname|familienname|telefon(?:nummer)?|handy(?:nummer)?|anschrift|stra(?:ß|ss)e|geburtsdatum|kundennummer|mitgliedsnummer|"
    r"sobrenome|apelido|telefone|telem[oó]vel|celular|endere[cç]o|morada|cpf|data de nascimento)\b", _I)
_SOLO_NOME = re.compile(r"(?:il tuo |your |tu |votre |ihr |seu )?(?:nome|name|nombre|nom)\W{0,4}(?:\([^()]{0,30}\))?\W{0,4}", _I)   # «Nome» da solo: di una persona, se accanto c'e' «Telefono»
_NON_SUOI = re.compile(r"\b(?:barra|barre|leiste|web|internet|ip|url|sito|website|server|mac|pesquis\w{0,6}|utente|user\w{0,5}|file|stampante|printer|email marketing)\b|@", _I)
_NATO = re.compile(r"nascita|nat[oa] il|birth|nacimiento|naissance|geburt|nascimento", _I)
_POSTA = re.compile(r"[\w.+'-]{1,80}@[\w-]{1,80}(?:\.[\w-]{1,40}){1,5}")
_VIA = re.compile(r"indirizz|address|direcci|adresse|anschrift|stra(?:ß|ss)e|endere|morada|residenz|domicil", _I)
_NOMI_DI_VIE = frozenset("via viale piazza piazzale corso largo vicolo strada contrada localita street road avenue lane square rue place calle avenida plaza strasse platz weg allee rua travessa interno scala int civico".split())
_TITOLI = frozenset("sig signor signora signorina dott dottor dottoressa dottssa prof avv ing geom rag mister mrs miss herr frau senor senora monsieur madame dona don".split())
# Quello che si scrive tanto per riempire: vale solo se l'ha detto lui, o se sta scritto in un suo programma.
_TANTO_PER_FARE = re.compile(r"(?:mario|luigi|giuseppe|john|jane|juan|jean|max|erika|joao|maria)\s+(?:rossi|bianchi|verdi|doe|smith|perez|garcia|dupont|mustermann|silva)|\+?(?:39)?3\d\d1234567|0?1234567?8?9?0?|(\d)\1{4,20}|"
                             r"(?:test|prova|esempio|example|utente|user|email|nome|mario\.?rossi|john\.?doe)\d{0,4}@[\w.-]{1,60}", _I)
_VIA_TANTO_PER_FARE = re.compile(r"(?:via roma|via garibaldi|via mazzini|via verdi|via dante|main street|\d{1,4},? main (?:st|street)|musterstra(?:ss|ß)e|hauptstra(?:ss|ß)e|calle mayor|calle falsa|rue de la paix|rua augusta)\b", _I)   # «Via Roma 12», e l'utente non l'aveva detto (26/12/2026)
_A_CASO = re.compile(r"\b(?:a caso|inventa\w{0,6}|finti?|finte?|falsi|fittizi\w{0,2}|di prova|d'esempio|di esempio|qualsiasi|qualunque|dummy|fake|random|made[- ]up|sample|placeholder|test data|inventad\w{0,3}|"
                     r"de prueba|ficti\w{0,4}|au hasard|d'essai|zuf[äa]llig\w{0,3}|beispiel\w{0,6}|testdaten|de teste|aleat[oó]ri\w{0,3})\b", _I)


def _piano(testo) -> str:
    return dato_rimasto._piano(testo)


def _campo(stato: dict, nome: str, a: dict) -> tuple[str, dict]:
    """(come si chiama il campo, l'elenco dove sta)."""
    elenco = elenco_visto._elenco(stato, nome, a)
    suo = elenco_visto._di_chi(elenco, a, True)[2]
    return suo or pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome"))), elenco


def personale(campo: str, elenco: dict | None = None) -> bool:
    """In quel campo va un dato di una persona? «Nome» da solo lo e' se nella stessa finestra ce n'e' un altro («Telefono»): se no puo' essere il nome di una cartella."""
    if not campo or len(campo) > 90 or _NON_SUOI.search(campo) or dato_rimasto._DI_SERVIZIO.search(campo) or dato_rimasto._DEI_FILE.match(campo):
        return False
    if _PERSONALI.search(campo):
        return True
    return bool(_SOLO_NOME.fullmatch(campo) and any(v[0] in dato_rimasto._CAMPI and _PERSONALI.search(v[1]) and not _NON_SUOI.search(v[1]) for v in (elenco or {}).values()))


_NOTA_DELL_APP = re.compile(r"nota automatica|controllo automatico", _I)
_ECO = re.compile(r"\(scrivi «[^»\n]{0,200}»")   # «FERMO AL GESTO 2 DI 5 (scrivi «Mario Rossi» in…)»: e' quello che voleva scrivere Jack, non l'ha letto


def _testi(stato: dict) -> tuple[str, str, str, bool]:
    """(quello che ha detto l'utente, quello che hanno letto gli strumenti, le istruzioni dell'app con la memoria, c'e' una foto). Le parole di Jack e dei suoi controlli no."""
    suoi, letti, app, foto = [str(stato.get("chiesto") or ""), str(stato.get("user_message") or "")], [_ECO.sub("", t) for t in stato.get("letti_pc") or ()], [], False
    for m in stato.get("messages") or ():
        testo = m.get("content") if isinstance(m, dict) else None
        if isinstance(testo, list):
            foto = foto or any("image" in str(p.get("type")) for p in testo if isinstance(p, dict))
            testo = " ".join(str(p.get("text") or "") for p in testo if isinstance(p, dict))
        if not isinstance(testo, str) or m.get("role") not in ("user", "tool", "system") or _NOTA_DELL_APP.search(testo[:80]):
            continue
        if m["role"] == "tool":
            letti.append(_ECO.sub("", testo[:200_000]))
        else:
            (app if m["role"] == "system" else suoi).append((testo if m["role"] == "system" else dieta.solo_sue(testo))[:200_000])
    return "\n".join(suoi), "\n".join(letti), "\n".join(app), foto


def _numeri(testo: str) -> str:
    """Le cifre, coi numeri scritti a pezzi («333 12 34 567») rimessi insieme."""
    return re.sub(r"(?<=\d)[ .\-/](?=\d)", "", testo)


# Chi detta a voce dice i numeri in lettere: «tre tre tre dodici», «millenovecentottanta», «double three». Le parole da 2 a 20 le sa gia' dato_rimasto.
_DECINE = {p: n * 10 for n, tutte in enumerate((
    "venti twenty zwanzig vingt veinte vinte", "trenta thirty dreissig dreißig trente treinta trinta", "quaranta forty vierzig quarante cuarenta quarenta",
            "cinquanta fifty funfzig cinquante cincuenta cinquenta",
    "sessanta sixty sechzig soixante sesenta sessenta", "settanta seventy siebzig septante setenta", "ottanta eighty achtzig octante ochenta oitenta", "novanta ninety neunzig nonante noventa"),
            2) for p in tutte.split()}
_UNITA = "uno due tre quattro cinque sei sette otto nove".split()
_CIFRE = {**dato_rimasto._LETTERE, **_DECINE, **dict.fromkeys("zero null cero oh".split(), 0), **dict.fromkeys("uno una un one eins une um uma".split(), 1),
          **{(d[:-1] if u in ("uno", "otto") else d) + u: n + i for d, n in _DECINE.items() if d.endswith("nta") or d == "venti" for i, u in enumerate(_UNITA, 1)},
          "siebzehn": 17, "achtzehn": 18, "neunzehn": 19, "dieciseis": 16, "diecisiete": 17, "dieciocho": 18, "diecinueve": 19, "dezesseis": 16, "dezessete": 17, "dezoito": 18, "dezenove": 19,
          **dict.fromkeys("cento hundred hundert cent cien ciento".split(), 100), **dict.fromkeys("mille mila thousand tausend mil".split(), 1000), "novecientos": 900, "novecentos": 900}
_VOLTE = {**dict.fromkeys("doppio doppia double doble doppel duplo".split(), 2), **dict.fromkeys("triplo tripla triple".split(), 3)}


def _cifra(parola: str) -> int | None:
    """Il numero scritto in quella parola: «trentaquattro» 34, «trecentotrentatre» 333, «duemilacinque» 2005. None = non e' un numero."""
    if parola in _CIFRE or len(parola) > 40:
        return _CIFRE.get(parola)
    for dentro, vale in (("mila", 1000), ("mille", 1000), ("cent", 100)):   # «novecentottanta» perde una «o», «novecentodue» no
        prima, c_e, dopo = parola.partition(dentro)
        if c_e:
            a, b = (_cifra(prima) if prima else 1), (0 if dopo in ("", "o") else _cifra(dopo) or _cifra(dopo[1:] if dopo[0] == "o" else ""))
            return a * vale + b if a and b is not None and b < vale and (a < 10 or vale == 1000) else None
    return None


def _in_cifre(testo: str) -> str:
    """Le parole dell'utente coi numeri in cifre: «tre tre tre dodici» → «3 3 3 12», «mille novecento ottanta» → «1980», «doppio zero» → «0 0». Serve solo per ritrovarci un dato che ha dettato."""
    fuori, conto, totale, volte = [], None, 0, 1   # «conto» e' il numero che si sta mettendo insieme, «totale» le sue migliaia

    def chiudi() -> None:
        nonlocal conto, totale, volte
        if conto is not None:
            fuori.append(" ".join([str(totale + conto)] * volte) + " ")
        conto, totale, volte = None, 0, 1

    for m in re.finditer(r"[^\W\d_]+|\d+|[\W_]+", re.sub(r"\bquatre[ -]vingts?\b", "ottanta", _piano(testo[-20_000:]))):
        p = m[0]
        n = _cifra(p) if p[0].isalpha() else None
        if n is not None:
            if conto is not None and n in (100, 1000) and p not in ("cento", "mille") and 0 < conto < n:   # «neuf cent», «two thousand»
                conto, totale = (conto * 100, totale) if n == 100 else (0, conto * 1000)
            elif n == 1000 and conto is None:
                conto, totale = 0, 1000
            elif conto is not None and n and (totale and not conto and n < 1000 or conto and (conto % 100 == 0 and n < 100 or conto % 1000 == 0 and n < 1000 or conto % 10 == 0 and conto % 100 >= 20 and n < 10
                                              or conto % 100 in (60, 80) and p in ("dix", "onze", "douze", "treize", "quatorze", "quinze", "seize"))):
                conto += n
            else:
                chiudi()   # «doppio tre»: le volte sono state dette un attimo prima
                volte, conto = (_VOLTE[fuori.pop(-2)] if len(fuori) > 1 and fuori[-1] == " " and fuori[-2] in _VOLTE else 1), n
        elif conto is None or p.strip(" ,.;-/") and p not in ("y", "e", "and", "et", "und"):
            chiudi()
            fuori.append(p)
    chiudi()
    return "".join(fuori)


# «mario punto verdolini chiocciola gmail punto com», «mario dot verdolini at gmail dot com»: la mail come si dice.
_SI_DICE = [(re.compile(rf"\s*(?:\b(?:{come})\b)\s*"), segno) for come, segno in (
    ("tutt[oa] (?:attaccat[oa]|minuscol[oa]|unit[oa])|all (?:one word|lower ?case)|todo junto|tout attache|alles klein|tudo junto", ""), (r"chiocciol\w{0,3}|at|arroba|arobase|klammeraffe", "@"),
    ("trattino basso|underscore|guion bajo|tiret bas|unterstrich|sublinhado", "_"), ("punto|dot|point|punkt|ponto", "."), ("trattino|dash|hyphen|guion|tiret|bindestrich|hifen", "-"))]
_FINALE = {"gmail": "com", "icloud": "com", "libero": "it", "virgilio": "it", "tiscali": "it", "alice": "it"}   # «@gmail» e basta: per questi il finale e' uno solo. «@hotmail» no: puo' essere .it o .com
_ANNO_CORTO = re.compile(r"(?:\d{1,2}[ /.\-]{1,3}\d{1,2}[ /.\-]{1,3}|\d{1,2}[°º.]? (?:di |de |of )?[^\W\d_]{3,12}\.?,? (?:(?:del|de|of) )?|\b(?:classe|anno|annata|jahrgang|year|ano|annee) "
                         r"|(?<![^\W\d_])(?:(?:de|ne)ll)?')'?(\d\d)(?![\d/:]|[.\-]\d)")


def _posta_nota(posta: str, tutto: str, suoi: str, dette: str) -> bool:
    if posta in tutto.lower():
        return True
    chi, _, dove = posta.partition("@")
    fornitore, _, finale = dove.partition(".")
    for testo in (_piano(suoi[-20_000:]), dette):
        for come, segno in _SI_DICE:
            testo = come.sub(segno or " ", testo)
        testo = re.sub(r"\s", "", testo)
        if posta in testo or _FINALE.get(fornitore) == finale and re.search(re.escape(f"{chi}@{fornitore}") + r"(?![\w-])", re.sub(r"\.(?=\W|$)", " ", testo)):
            return True
    # «la mia gmail e' mario.verdolini»: vale se quella parola l'ha scritta cosi', col punto o coi numeri. Un cognome da solo non e' una mail.
    return _FINALE.get(fornitore) == finale and bool(re.search(r"[\d._]", chi)) and re.search(rf"\b{fornitore}\b", suoi, _I) is not None and re.search(rf"(?<![\w.]){re.escape(chi)}(?![\w@])", suoi,
            _I) is not None


def _data_nota(valore: str, tutto: str, suoi: str, dette: str) -> bool:
    """La data l'ha detta lui, scritta in un altro modo? «3/5/80», «3 maggio 80», «tre maggio millenovecentottanta», «compie 46 anni il 3 maggio». L'anno deve venire da li': quello non si indovina."""
    numeri = set(re.findall(r"\d+", f"{tutto}\n{dette}"))
    numeri |= {a + n for testo in (_piano(tutto[:400_000]), dette) for n in _ANNO_CORTO.findall(testo) for a in ("19", "20")} | {n[2:] for n in numeri if len(n) == 4}
    numeri |= {a + n for a, n in re.findall(r"\b(19|20) (\d\d)\b", dette)}   # «nineteen eighty»
    mesi = {str(m) for p in set(re.findall(r"[^\W\d_]{3,12}", _piano(suoi[-20_000:]))) if (m := date_campo._che_mese(p))}
    numeri |= mesi
    numeri |= {n.lstrip("0") for n in numeri}
    parti = [n.lstrip("0") for n in re.findall(r"\d+", valore)]
    oggi = datetime.date.today().year
    eta = {str(oggi - int(n) - x) for n in re.findall(r"(?<!\d)(\d{1,2}) (?:ann[io]|years?|anos|ans|jahre)\b", f"{_piano(suoi[-20_000:])}\n{dette}") for x in (0, 1)}
    if any(len(n) == 4 and n not in numeri and n in eta for n in parti):   # l'anno viene solo dall'eta': giorno e mese li deve aver detti lui, «ho 40 anni» non e' il primo gennaio
        return len(parti) == 3 and all(n in mesi | eta | {x.lstrip("0") for x in re.findall(r"\d+", f"{suoi}\n{dette}")} for n in parti)
    return bool(parti) and all(n in numeri for n in parti if len(n) == 4) and (len(parti) < 3 or sum(n in numeri for n in parti) >= 2)


def noto(valore: str, campo: str, suoi: str, letti: str = "", app: str = "") -> bool:
    """Quel dato c'e' in quello che ha detto l'utente, in quello che Jack ha letto, o in quello che si ricorda di lui?"""
    valore = " ".join(str(valore or "").split())
    if _TANTO_PER_FARE.fullmatch(valore) or _TANTO_PER_FARE.fullmatch(re.sub(r"[ .\-/]", "", valore)):
        app = ""
    tutto = f"{suoi}\n{letti}\n{app}"
    dette = _in_cifre(suoi) if re.search(r"\d|@", valore) else ""
    if m := _POSTA.search(valore):
        return _posta_nota(m[0].lower(), tutto, suoi, dette)
    if _NATO.search(campo) or dato_rimasto._UNA_DATA.fullmatch(valore):
        return _data_nota(valore, tutto, suoi, dette)
    if re.search(r"\d", valore) and not _VIA.search(campo):   # telefoni, tessere, codici, IBAN
        suo = re.sub(r"[\W_]", "", valore).lower()
        if suo.isdigit():
            suo = re.sub(r"^(?:00)?39(?=\d{8})", "", suo)
            return suo[-9:] in _numeri(tutto) or suo[-9:] in _numeri(re.sub(r"\s+", " ", dette))
        return suo in re.sub(r"[\W_]", "", tutto).lower() or suo in re.sub(r"[\W_]", "", dette)
    parole = [p for p in re.findall(r"[^\W\d_]{3,}", _piano(valore)) if p not in _TITOLI and p not in _NOMI_DI_VIE and p not in dato_rimasto._COLLEGA]
    if not parole:
        return True
    piatto = _piano(tutto)
    sa, sue = set(re.findall(r"[^\W\d_]{3,}", piatto)), sorted(set(re.findall(r"[^\W\d_]{3,}", _piano(suoi[-6000:]))))
    # «Annę» e «Anna», «Verdolin» e «Verdolini»: le sue parole valgono anche con la fine cambiata. Dove le parole non si staccano (cinese) si guarda se c'e' dentro.
    c_e = lambda p: p in sa or not p.isascii() and p in piatto or any(s[:3] == p[:3] and difflib.SequenceMatcher(None, s, p).ratio() >= 0.75 for s in sue)  # noqa: E731
    if _VIA.search(campo) and (m := _VIA_TANTO_PER_FARE.search(_piano(valore))) and m[0] not in _piano(f"{suoi}\n{letti}"):
        return False
    if _VIA.search(campo):   # la via l'ha detta lui; il CAP, la provincia e il nome intero («via Garibaldi» → «Via Giuseppe Garibaldi») li puo' aggiungere Jack
        via = [p for p in parole if p in re.split(r"[\d,]", (re.split(rf"\b(?:{'|'.join(_NOMI_DI_VIE)})\b", _piano(valore), maxsplit=1) + [""])[1] or _piano(valore))[0]] or parole
        sua = next((p for p in (via[0], via[-1]) if c_e(p)), "")
        altre = [p for p in parole if p not in via]
        return bool(sua) and (1 + sum(map(c_e, altre))) * 2 >= 1 + len(altre)
    return all(map(c_e, parole))


# Un verbo che chiede di fare qualcosa: basta questo, e la richiesta non e' piu' solo una domanda («mi prenoti un tavolo?»).
_DA_FARE = re.compile(r"\b(?:prenot|iscriv|registr|compil|riemp|inser|aggiung|mett|salv|mand|invi|sped|ordin|compr|acquist|rinnov|disdi|disdett|cancell|elimin|modific|cambi|conferm|pag(?:a|h)|rispond|pubblic|fiss|riserv|scriv|"
                      r"book|reserv|order|buy|sign|register|submit|send|fill|add\b|cancel|renew|change|confirm|apply|write|reply|post\b|compr|inscrib|env[ií]|rellen|solicit|pide|pedir|achet|envo|rempli|inscri|command|command|"
                      r"buch|kauf|bestell|schick|ausf[üu]ll|anmeld|reservier|envie|preench|inscrev|marca)\w{0,10}", _I)
_DOMANDA = re.compile(r"\?|？|\b(?:qual[ei]?|quant[oaie]|dove|quando|chi|cosa|c'[eè]|ci sono|what|which|when|where|who|how|qu[eé]|cu[aá]l|cu[aá]ndo|d[oó]nde|quel(?:le)?|quand|combien|o[ùu]|wann|welche[rsnm]?|wieviel|onde|quanto)\b", _I)
_TRA_VIRGOLETTE = re.compile(r"[«\"“„][^«»\"“”„\n]{0,200}[»\"”“]")


# «Sistema la sua scheda», «correggi il telefono», «spunta senza latte»: chi lo chiede vuole che la scheda si salvi. All'inizio di una frase: «come si toglie la ruggine?» resta una domanda.
_DA_SISTEMARE = re.compile(r"(?:^|[.!?;:,\n]|\b(?:e|poi|quindi|allora|jack|puoi|potresti|devi|please|and|then|y|et|und))\s{0,3}(?:mi |me lo |me la |ci |gli |le |can you |could you )?"
                           r"(?:sistema(?:re|mi|gli|le|la|lo)?|corregg(?:i|ere|ila|ilo|imi)|aggiorna(?:re|mi|gli|le|la|lo)?|tog(?:li|liere|lila|lilo|limi)|spunta(?:re|la|lo|mi)?|segna(?:re|la|lo|mi)?|sposta(?:re|la|lo|mi)?|"
                           r"rimett(?:i|ere|ila|ilo|imi)|sostitui(?:sci|re|scila|scilo)|attiva(?:re|la|lo|mi)?|disattiva(?:re|la|lo|mi)?|chiudi|chiudere|fix|update|remove|tick|untick|set|correct|arregla|actualiza|quita|corrige[rz]?|"
                           r"enl[eè]ve|mets|korrigier\w{0,3}|aktualisier\w{0,3}|entfern\w{0,3}|corrija|atualiza|tira)\b", _I)


def _vuole_sapere(chiesto: str) -> bool:
    """Ha chiesto soltanto un'informazione: niente da prenotare, da riempire o da mandare. I titoli tra virgolette non contano («Le parole che non ti ho mandato»)."""
    testo = _TRA_VIRGOLETTE.sub(" ", chiesto)
    return bool(_DOMANDA.search(testo) or _GUARDA.match(testo)) and not _DA_FARE.search(testo) and not verita.ordina(chiesto) and not _DA_SISTEMARE.search(testo)


_GUARDA = re.compile(r"\W{0,3}(?:(?:jack|ciao|senti|scusa|per favore|mi|puoi|potresti|please|can you|could you|puedes|peux-tu|kannst du)\W{1,3}){0,4}(?:guarda|controlla|verifica|vedi|leggi|dimmi|dirmi|dire|trova|cerca|"
                     r"check|look|find|tell|see|read|mira|comprueba|busca|dime|lee|regarde|v[ée]rifie|cherche|trouve|dis|lis|schau|pr[üu]f\w{0,3}|such\w{0,3}|finde|sag|lies|veja|procura|diz|l[eê])\b", _I)


def fermo(stato: dict, nome: str, a: dict, chiesto) -> str:
    """Quello che si risponde invece di scrivere un dato inventato, o di mandare un modulo che nessuno ha chiesto. "" = il gesto parte."""
    if not isinstance(chiesto, str) or not chiesto.strip():
        return ""
    if nome in dato_rimasto._PREME:
        return _non_mandare(stato, nome, a, chiesto)
    valore = str(a.get("testo") or "").strip()
    if nome not in dato_rimasto._SCRIVE or not valore or len(valore) > 200:
        return ""
    campo, elenco = _campo(stato, nome, a)
    if not (personale(campo, elenco) or _POSTA.fullmatch(valore) and not dato_rimasto._DI_SERVIZIO.search(campo)) or _A_CASO.search(chiesto) or fine_lavoro._ha_una_foto(stato):
        return ""
    chi, inventati = _piano(valore), stato.setdefault("inventati_pc", set())
    suoi, letti, app, foto = _testi(stato)
    if foto or len(re.findall(r"[\u0370-\uffff]", chiesto)) > 3 and not re.search(r"[\u0370-\uffff]", valore):   # l'ha scritto in un altro alfabeto: «Иван» e «Ivan» qui non si confrontano
        return ""
    if noto(valore, campo, chiesto) or chi not in inventati and noto(valore, campo, suoi, letti, app):   # rifiutato una volta, poi vale solo se l'ha detto lui: letto puo' essere l'eco di Jack
        return ""
    inventati.add(chi)
    stato["domanda_lecita"] = True   # «mi serve il numero di tessera»: qui chiedere serve
    return (f"NON SCRITTO: in «{campo[:60] or 'quel campo'}» va un dato dell'utente, e quello che volevi metterci non te l'ha detto lui e non l'hai letto da nessuna parte. Un dato non si inventa, nemmeno per provare. "
            + ("Lui ha chiesto solo di sapere una cosa: questo modulo non serve, rispondigli adesso con quello che hai letto." if _vuole_sapere(chiesto) else
               "Scrivi i dati che ti ha dato lui; quelli che mancano chiediglieli in una domanda sola, dicendo quali, e non premere il pulsante che manda via il modulo."))


# «Devo mandare il preventivo ai Ferretti: me lo fai in Word?» chiede il Word, e a mandarlo ci pensa lui: un'AI vera stava scrivendo ai Ferretti su WhatsApp (1/1/2027)
_LO_MANDA_LUI = re.compile(r"\b(?:devo|dovrei|dobbiamo|dovremmo|posso|cos[iì](?: poi)?|che poi|e poi|poi|lo|la|li|le|glielo|gliela|da|per) (?:glie?l[oaie] |gli |le |lo |la |poter(?:gli|le)?l?[oae]? )?"
                           r"(?:mandar(?:e|gli\w{0,2}|le|l[oaie])|inviar(?:e|gli\w{0,2}|le|l[oaie])|spedir(?:e|gli\w{0,2}|l[oaie])|mando|invio|spedisco)\b(?! (?:un |una |il |questo |due |dei )?(?:messag|whatsapp|sms|vocal|scritt))(?: io\b)?", _I)
_DA_DIRE_A_QUALCUNO = re.compile(r"\b(?:mand|invi[aoi]|spedisci|scriv\w* (?:a|ad|al|all\w*|ai|agli)\b|scriv(?:i|er)?(?:gli|le|imi)\w*|rispond|digli|dille|dite|d[iì]['’]? (?:a|ad|al|all\w*|ai|agli)\b|dir(?:gli|le)\b|avvis|avvert|inoltr|messag|whatsapp|sms\b|"
                                 r"sapere a|fa(?:i|gli|lle) (?:sapere|gli auguri)|chied\w*(?:gli|le\b| a\b| al\w*| ai| agli)|ricorda(?:gli|le| a)|conferma(?:gli|le| a)|ringrazia|saluta|augur|contatt|comunic|pensaci|ci pensi|fallo tu|informa(?:l[oaie]|te|re|rl\w)?\b|d(?:illo|iglielo|itelo|iteglielo|irglielo)\b|passal[oaie]\b|passaglie\w*|consegnal[oaie]\b|consegnaglie\w*|sollecit|recapit|"
                                 r"f(?:ai|a|are|all[oaie]|arl[oaie]|amm(?:i|el[oaie])|aglie\w{2,3}|arglie\w{2,3}) (?:\w+ ){0,3}?(?:avere|arrivare|presente|pervenire)|pensar\w{0,2} tu\b|pensi tu\b|pensa tu\b|fall[oaie] te\b|te ne occupi|occupat|postal[oaie]\b|pubblical[oaie]\b|sappia(?:no)?\b|sent(?:i|ire) (?:\w+ ){0,2}?se\b|"
                                 r"send|text|tell|write|reply|answer|message|ask|let \w+ know|invit|condivid|girar?(?:gli|le|la|lo)\b|gira(?:lo|la|gli)?\b|passa(?:gli|le|lo|la)\w*)", _I)
_UN_LAVORO = re.compile(r"\b(?:fa(?:i|mmi|re|ll[oaie]|rl[oaie])\b|mi serv|prepar|scriv|crea|aggiorn|sistem|calcol|controll|trov|cerc|mett|compil|corregg|riordin|apri|stamp|rinomin|riassum|confront|conta|copia|spost|divid|unisc|segn|tradu|guard|dimmi|legg)", _I)
_OFFERTO = re.compile(r"\b(?:mand|invi|scriv|messag|whatsapp|send|avvis|rispond)", _I)


def messaggio(stato: dict, chiesto) -> str:
    """Un messaggio a qualcuno che nessuno ha chiesto di mandare. Una volta sola; "" = parte (e chiede comunque conferma)."""
    testo = str(chiesto or "")[:6000]
    resto = _LO_MANDA_LUI.sub(" ", testo)
    if len(testo.split()) < 6 or stato.get("messaggio_fermato") or _DA_DIRE_A_QUALCUNO.search(resto) or not _UN_LAVORO.search(resto) or fatto_lingue.lingua(testo) != "it":
        return ""
    if any(chi != "user" and _OFFERTO.search(str(detto)[-600:]) for chi, detto in (stato.get("detti_prima") or [])[-2:]):   # gliel'aveva proposto Jack, e lui ha detto di si'
        return ""
    stato["messaggio_fermato"] = True
    return ("NON MANDATO: l'utente non ti ha chiesto di scrivere a nessuno: ha chiesto il lavoro, e a mandarlo ci pensa lui. Finisci quello che ha chiesto e rispondi; se pensi che gli serva, proponiglielo in una riga. "
            "Se invece l'ha chiesto davvero, rifai questa stessa chiamata: passa.")


def _non_mandare(stato: dict, nome: str, a: dict, chiesto: str) -> str:
    bottone = pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))
    if not fine_lavoro._CHIUDE.search(bottone) or dato_rimasto._NON_UN_MODULO.search(bottone) or not _vuole_sapere(chiesto) or not _vuole_sapere(estranei.chiesto_da_lui(stato) or chiesto):   # il «?» poteva essere di Jack
        return ""
    elenco = elenco_visto._elenco(stato, nome, a)
    if not any(v[0] in dato_rimasto._CAMPI and personale(v[1], elenco) for v in elenco.values()):
        return ""   # «Prenota» che apre la pagina: li' si puo' ancora solo guardare
    return (f"NON PREMUTO: «{bottone[:60]}» manda via un modulo coi dati dell'utente, e lui ha chiesto solo di sapere una cosa. Rispondigli adesso con quello che hai letto; se vuole anche questo te lo dira' lui.")
