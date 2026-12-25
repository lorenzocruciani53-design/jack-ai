"""Un dato che l'utente non ha detto non si inventa (24/12/2026).

Provando Jack con un'AI vera: «In quale sede c'è «Il nome della rosa»?». Bastava leggere la pagina; lei ha aperto il modulo della prenotazione e ci ha scritto «Mario Rossi» e la tessera
«123456». Non l'ha inviato, ma quei dati non glieli aveva dati nessuno. Qui si ferma prima:
- nome, telefono, mail, indirizzo, tessera, codice fiscale, IBAN, data di nascita: ci va solo quello che ha detto l'utente, o che Jack ha letto da qualche parte;
- il pulsante che manda via un modulo, a chi voleva soltanto sapere una cosa, non si preme.

Il dato rifiutato non si ripete nella risposta: se no la volta dopo sembrerebbe letto. Solo regole, niente AI; sta sul server, quindi vale per ogni computer, per i programmi e per i siti."""
from __future__ import annotations

import difflib
import re

from . import dato_rimasto, dieta, elenco_visto, fine_lavoro, pc_pagina, verita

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


def noto(valore: str, campo: str, suoi: str, letti: str = "", app: str = "") -> bool:
    """Quel dato c'e' in quello che ha detto l'utente, in quello che Jack ha letto, o in quello che si ricorda di lui?"""
    valore = " ".join(str(valore or "").split())
    if _TANTO_PER_FARE.fullmatch(valore) or _TANTO_PER_FARE.fullmatch(re.sub(r"[ .\-/]", "", valore)):
        app = ""
    tutto = f"{suoi}\n{letti}\n{app}"
    if m := _POSTA.search(valore):
        return m[0].lower() in tutto.lower()
    if _NATO.search(campo) or dato_rimasto._UNA_DATA.fullmatch(valore):
        numeri = set(re.findall(r"\d+", tutto)) | {n.lstrip("0") for n in re.findall(r"\d+", tutto)}
        suoi = [n.lstrip("0") for n in re.findall(r"\d+", valore)]
        return bool(suoi) and all(n in numeri for n in suoi if len(n) == 4) and (len(suoi) < 3 or sum(n in numeri for n in suoi) >= 2)
    if re.search(r"\d", valore) and not _VIA.search(campo):   # telefoni, tessere, codici, IBAN
        suo = re.sub(r"[\W_]", "", valore).lower()
        if suo.isdigit():
            suo = re.sub(r"^(?:00)?39(?=\d{8})", "", suo)
            return suo[-9:] in _numeri(tutto)
        return suo in re.sub(r"[\W_]", "", tutto).lower()
    parole = [p for p in re.findall(r"[^\W\d_]{3,}", _piano(valore)) if p not in _TITOLI and p not in _NOMI_DI_VIE and p not in dato_rimasto._COLLEGA]
    if not parole:
        return True
    piatto = _piano(tutto)
    sa, sue = set(re.findall(r"[^\W\d_]{3,}", piatto)), sorted(set(re.findall(r"[^\W\d_]{3,}", _piano(suoi[-6000:]))))
    # «Annę» e «Anna», «Verdolin» e «Verdolini»: le sue parole valgono anche con la fine cambiata. Dove le parole non si staccano (cinese) si guarda se c'e' dentro.
    c_e = lambda p: p in sa or not p.isascii() and p in piatto or any(s[:3] == p[:3] and difflib.SequenceMatcher(None, s, p).ratio() >= 0.75 for s in sue)  # noqa: E731
    if _VIA.search(campo):   # la via l'ha detta lui; il CAP e la provincia li puo' aggiungere Jack
        return c_e(parole[0]) and sum(map(c_e, parole)) * 2 >= len(parole)
    return all(map(c_e, parole))


# Un verbo che chiede di fare qualcosa: basta questo, e la richiesta non e' piu' solo una domanda («mi prenoti un tavolo?»).
_DA_FARE = re.compile(r"\b(?:prenot|iscriv|registr|compil|riemp|inser|aggiung|mett|salv|mand|invi|sped|ordin|compr|acquist|rinnov|disdi|disdett|cancell|elimin|modific|cambi|conferm|pag(?:a|h)|rispond|pubblic|fiss|riserv|scriv|"
                      r"book|reserv|order|buy|sign|register|submit|send|fill|add\b|cancel|renew|change|confirm|apply|write|reply|post\b|compr|inscrib|env[ií]|rellen|solicit|pide|pedir|achet|envo|rempli|inscri|command|command|"
                      r"buch|kauf|bestell|schick|ausf[üu]ll|anmeld|reservier|envie|preench|inscrev|marca)\w{0,10}", _I)
_DOMANDA = re.compile(r"\?|？|\b(?:qual[ei]?|quant[oaie]|dove|quando|chi|cosa|c'[eè]|ci sono|what|which|when|where|who|how|qu[eé]|cu[aá]l|cu[aá]ndo|d[oó]nde|quel(?:le)?|quand|combien|o[ùu]|wann|welche[rsnm]?|wieviel|onde|quanto)\b", _I)
_TRA_VIRGOLETTE = re.compile(r"[«\"“„][^«»\"“”„\n]{0,200}[»\"”“]")


def _vuole_sapere(chiesto: str) -> bool:
    """Ha chiesto soltanto un'informazione: niente da prenotare, da riempire o da mandare. I titoli tra virgolette non contano («Le parole che non ti ho mandato»)."""
    testo = _TRA_VIRGOLETTE.sub(" ", chiesto)
    return bool(_DOMANDA.search(testo) or _GUARDA.match(testo)) and not _DA_FARE.search(testo) and not verita.ordina(chiesto)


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
    if chi not in inventati and noto(valore, campo, suoi, letti, app) or chi in inventati and chi in _piano(chiesto):
        return ""
    inventati.add(chi)
    stato["domanda_lecita"] = True   # «mi serve il numero di tessera»: qui chiedere serve
    return (f"NON SCRITTO: in «{campo[:60] or 'quel campo'}» va un dato dell'utente, e quello che volevi metterci non te l'ha detto lui e non l'hai letto da nessuna parte. Un dato non si inventa, nemmeno per provare. "
            + ("Lui ha chiesto solo di sapere una cosa: questo modulo non serve, rispondigli adesso con quello che hai letto." if _vuole_sapere(chiesto) else
               "Scrivi i dati che ti ha dato lui; quelli che mancano chiediglieli in una domanda sola, dicendo quali, e non premere il pulsante che manda via il modulo."))


def _non_mandare(stato: dict, nome: str, a: dict, chiesto: str) -> str:
    bottone = pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))
    if not fine_lavoro._CHIUDE.search(bottone) or dato_rimasto._NON_UN_MODULO.search(bottone) or not _vuole_sapere(chiesto):
        return ""
    elenco = elenco_visto._elenco(stato, nome, a)
    if not any(v[0] in dato_rimasto._CAMPI and personale(v[1], elenco) for v in elenco.values()):
        return ""   # «Prenota» che apre la pagina: li' si puo' ancora solo guardare
    return (f"NON PREMUTO: «{bottone[:60]}» manda via un modulo coi dati dell'utente, e lui ha chiesto solo di sapere una cosa. Rispondigli adesso con quello che hai letto; se vuole anche questo te lo dira' lui.")
