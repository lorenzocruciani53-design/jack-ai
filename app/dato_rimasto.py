"""Prima di «Salva»: quello che ha detto l'utente e' finito tutto nella finestra? (24/12/2026)

Provando Jack con un'AI vera: «inserisci Mario Verdolini, Via del Lago 12, Sabaudia, telefono…». Ha riempito sette campi giusti, ha saltato «Città» e ha premuto «Salva»: il programma
l'ha accettato, e il cliente e' rimasto senza citta'. Il campo vuoto si vede, e la parola che manca pure: lo guarda il codice, prima che il pulsante parta.
- un campo ancora vuoto, e un dato detto dall'utente (un nome, un numero, una mail) che non e' stato scritto da nessuna parte;
- un campo ancora vuoto di cui l'utente ha parlato («nelle note scrivi…»);
- una data detta e mai scritta, con un campo che ha ancora la sua («cliente dal 3 novembre», e nella scheda e' rimasto oggi);
- un menu a tendina rimasto su un'altra voce: «ritiro nella sede di Latina», nel modulo c'era gia' «Sabaudia», e il libro andava li' (all'utente poi diceva «a Latina»);
- una casella da spuntare, o una scelta, di cui ha parlato («è un'azienda», «iscrivilo alla newsletter»);
- un numero di telefono nel campo «Nome», e in «Telefono» ancora quello di prima (25/12/2026: una rubrica salvata cosi', e detto fatto).

Ferma una volta sola: se lo si ripreme parte, perche' puo' aver ragione lei. Solo regole, niente AI. Sta sul server: vale per ogni computer e per ogni programma."""
from __future__ import annotations

import re

from . import elenco_visto, fine_lavoro, pc_pagina, quando_detto

PRIMA = "NON PREMUTO: prima controlla."   # ragionamento.Quaderno: la seconda volta lo stesso gesto e' quello giusto
_PREME = ("pc_browser_clicca", "pc_clicca_elemento")
_SCRIVE = ("pc_browser_scrivi", "pc_scrivi_testo")
_CAMPI = ("campo di testo", "area di testo", "menu a tendina")
_NON_UN_MODULO = re.compile(r"(?i)\b(?:carrello|cart|basket|carrito|panier|warenkorb|preferiti|wishlist|come|as|con nome|tutto|all)\b")
_DI_SERVIZIO = re.compile(r"(?i)\b(?:cerca|ricerca|trova|filtr\w*|search|find|filter|busca\w*|such\w*|recherch\w*|procura\w*|address and|barra degli|url|captcha|password|coupon|sconto|promo\w*)\b")
_DEI_FILE = re.compile(r"(?i)^(?:nome (?:del )?file|file name|salva come|save as|dateiname|nombre de archivo|nom du fichier)\b")
_COLLEGA = frozenset("di del dello della dei degli delle dell da dal de la le el van von den der d al y du des do dos san".split())
_NON_UN_DATO = frozenset("pdf pc windows mac macos linux word excel paint wifi internet google chrome edge firefox whatsapp email mail sms iva ok jack".split())
# parole che stanno nel nome di tanti campi e non dicono di quale si parla
_GENERICHE = frozenset("campo testo inserisci scrivi della dello delle degli tuoi tuo tua vostro your the enter type numero dati altro altra qui questo questa cliente".split())
# voci di un menu che sono anche parole di tutte le frasi
_NON_UNA_SCELTA = frozenset("si no non altro altra altri altre tutti tutte tutto nessuno nessuna niente scegli seleziona uno una select choose other none all any yes und oder".split())
_DELLA_PAGINA = re.compile(r"(?i)\b(?:ordina\w*|ordine per|sort\w*|mostra\w*|per pagina|per page|lingua|language|sprache|langue|idioma|valuta|currency|tema|theme|zoom|vista|view)\b")
_NEGATO = r"\b(?:non|senza|niente|nessun[ao]?|no|not|without|don't|sin|sans|pas|kein\w{0,3}|ohne|nicht|sem|nao)\b[^.;\n]{0,24}"


def _piano(testo) -> str:
    return pc_pagina.piano(testo).replace("’", "'")


def dati(chiesto) -> list[str]:
    """I dati che ha detto l'utente: nomi propri, numeri, codici, indirizzi di posta. Non le parole della richiesta, ne' le date e i numeri piccoli (che si scrivono in tanti modi)."""
    fuori, comincia = [], True
    chiesto = _DATA_DETTA.sub(lambda m: "," if _giorni(m[0]) else m[0], str(chiesto or "")[:4000])   # le date si guardano a parte
    for pezzo in re.split(r"([,;()«»\"\n]|[.:!?](?=\s|$))", chiesto):
        if re.fullmatch(r"[,;()«»\"\n]|[.:!?]", pezzo or ","):
            comincia = pezzo in (".", "!", "?", "\n") or comincia and not pezzo
            continue
        parole, fila = pezzo.split(), []
        nude = [re.sub(r"^(?:l|d|un|dell|all|dall|nell|sull|c|s)['’](?=\w)", "", p.strip("'’`.-–—_/\\*")) for p in parole]   # «l'Hotel», ma non «D'Amico»
        buone = [bool(n) and (n[0].isupper() or any(c.isdigit() for c in n) or "@" in n) for n in nude]
        if comincia and buone and not any(c.isdigit() or c == "@" for c in nude[0]):
            buone[0] = False   # «Apri», «Nel», «Prenota»: la maiuscola e' dell'inizio della frase
        for i, n in enumerate([*nude, ""]):
            if i < len(buone) and buone[i]:
                fila.append(n)
            elif fila and n.lower() in _COLLEGA and i + 1 < len(buone) and buone[i + 1]:
                fila.append(n)
            elif fila:
                fuori.append(" ".join(fila))
                fila = []
        comincia = False
    return [d for d in dict.fromkeys(fuori) if not (d.lower() in _NON_UN_DATO or re.fullmatch(r"[\d\s]{1,2}|(?:19|20)\d\d", d))]


_DATA_DETTA, _giorni = quando_detto.DATA_DETTA, quando_detto.giorni_di
_UNA_DATA = re.compile(r"\s*(?:\d{1,2}[/. -]\d{1,2}[/. -]\d{2,4}|\d{4}[/. -]\d{1,2}[/. -]\d{1,2})\s*(?:\d{1,2}[:.]\d{2}(?:[:.]\d{2})?)?\s*")


def _date(chiesto) -> list[str]:
    """Le date dette dall'utente: «3 novembre 2026», «9 gennaio», «12/05/2027». «4 persone» non lo e'."""
    return [d for d in dict.fromkeys(m[0] for m in _DATA_DETTA.finditer(str(chiesto or "")[:4000])) if _giorni(d)]


def _scritto(dato: str, parole: set, cifre: str) -> bool:
    """Quel dato c'e' gia'? Basta meta' delle sue parole: «Viale» si abbrevia, e nome e cognome stanno in due campi."""
    pezzi = [p in parole for p in re.findall(r"[a-z]{3,}", _piano(dato))]
    if numero := "".join(re.findall(r"\d+", dato)):
        pezzi.append(numero in cifre)
    return not pezzi or sum(pezzi) * 2 >= len(pezzi)


def _c_e(dato: str, scritte: set, titoli: set, cifre: str) -> bool:
    """Scritto da lui (basta meta' delle parole), o detto tutto intero dal titolo. «Giulia Verdolini» non e' scritta perche' il sito si chiama «Corsi Verdolini» (25/12/2026)."""
    parole = set(re.findall(r"[a-z]{3,}", _piano(dato)))
    return _scritto(dato, scritte, cifre) or bool(parole) and parole <= scritte | titoli and _scritto(dato, scritte | titoli, cifre)


def _ora_uguale(testo: str) -> str:
    return re.sub(r"(?<![\d.,])(\d{1,2})\.(?=\d\d(?![\d.,]))", r"\1:", testo)   # «20.30» e' «20:30»


def _ha_detto(voce: str, chiesto: str) -> bool:
    """L'utente ha detto proprio questa voce del menu? «Latina», «3 mesi», «20:30»; di «Contanti (alla consegna)» basta «contanti». «chiesto»: senza le date, gia' piano."""
    intera = _ora_uguale(_piano(voce)).strip(" .:-")
    for s in dict.fromkeys((intera, re.split(r"\s+[-–—(]|:\s", intera)[0].strip(" .:-"))):
        if s and s not in _NON_UNA_SCELTA and (len(s) > 2 or s.isdigit()) and re.search(rf"(?<![\w:.,/-]){re.escape(s)}(?!\w|[:.,/-]\d)", chiesto):
            return True
    return False


def _ne_ha_parlato(nome: str, chiesto: str) -> bool:
    """L'utente ha nominato questo campo o questa casella, e non per dire di no?"""
    for p in re.findall(r"[a-z]{4,}", _piano(nome)):
        if p in _GENERICHE:
            continue
        radice = re.escape(p if len(p) < 6 else p[:-1])
        if re.search(rf"(?<!\w){radice}", chiesto) and not re.search(rf"{_NEGATO}(?<!\w){radice}", chiesto):
            return True
    return False


_NO_DOPO = r"\w*(?:[^.,;:!?\n]{0,12}|\s*[:,]\s*)\b(?:no|non|niente|nessun[oa]?|neanche|nemmeno|not|nope|nicht|keine?n?|pas|n[ãa]o)\b(?!\s+(?:dimentic|scord|forget|vergess|oubli|olvid|esque))"


def _la_vuole(nome: str, detto: str) -> bool:
    """Di questa casella ha parlato, e non per dire di no: ne' «niente offerte», ne' «le offerte non le vuole»."""
    if not _ne_ha_parlato(nome, detto):
        return False
    return any(re.search(rf"(?<!\w){re.escape(p if len(p) < 6 else p[:-1])}(?!{_NO_DOPO})", detto) for p in re.findall(r"[a-z]{4,}", _piano(nome)) if p not in _GENERICHE)


_PARTI = (("mattin|morning|vormittag|morgen|matin|manana|manha", 0, 13), ("pomerigg|afternoon|nachmittag|apres-midi|tarde", 12, 19), ("\\bsera|serale|serali|evening|abend|\\bsoir|noche|noite", 17, 25))


def _all_ora_giusta(nome: str, detto: str) -> bool:
    """«Martedì mattina»: «Martedì 10:00» va bene, «Martedì 20:30» no. Senza un'ora, o se l'utente non ha detto quale parte del giorno, va bene."""
    ora, parti = re.search(r"(?<!\d)(\d{1,2})[:.]\d\d(?!\d)", nome), [(da, a) for come, da, a in _PARTI if re.search(come, detto)]
    return not ora or not parti or any(da <= int(ora[1]) < a for da, a in parti)


def _da_spuntare(elenco: dict, toccati: set, detto: str) -> list[str]:
    """Le caselle e le scelte di cui ha parlato e che non sono spuntate. In un gruppo se ne sceglie una sola: se quella presa va bene, le altre non mancano."""
    fuori = []
    for n, v in elenco.items():
        if v[0] not in ("casella", "scelta") or not v[2].startswith("non ") or _piano(v[1]) in toccati or not _la_vuole(v[1], detto) or not _all_ora_giusta(v[1], detto):
            continue
        gruppo = []
        for passo in (-1, 1) if v[0] == "scelta" else ():
            k = n + passo
            while elenco.get(k, ("",))[0] == "scelta":
                gruppo.append(elenco[k])
                k += passo
        if not any(g[2] == "scelta" and _ne_ha_parlato(g[1], detto) and _all_ora_giusta(g[1], detto) for g in gruppo):
            fuori.append(v[1])
    return fuori


_CAMPO_TELEFONO = re.compile(r"(?i)\b(?:telefon\w*|cellular\w*|cell|tel|phone|mobile|handy|m[óo]vil|celular|portable|recapito|whatsapp)\b")
_CAMPO_MAIL = re.compile(r"(?i)\be-?mail\b|\bposta elettronica\b|\bcorreo\b|\bcourriel\b")
_CAMPO_NOME = re.compile(r"(?i)^\W*(?:nome|cognome|nome e cognome|nominativo|intestatario|(?:first |last |full )?name|surname|vorname|nachname|nombre|apellidos?|nom|pr[ée]nom|sobrenome|citt[aà]|city|stadt|ville|ciudad|cidade)\W*$")


_UN_ALTRO_NUMERO = re.compile(r"(?i)\b(?:ordin\w*|pratic\w*|codic\w*|fattur\w*|polizz\w*|contratt\w*|tesser\w*|matricol\w*|bollett\w*|client\w*|protocoll\w*|cont[oi]|articol\w*|serial\w*|imei|p\.? ?iva|partita iva|riferiment\w*|"
                              r"pacc\w*|spedizion\w*|prenotazion\w*|ricevut\w*|scontrin\w*|bolla|biglietto|order|invoice|policy|code|account|reference|tracking|booking|ticket|bestell\w*|rechnung\w*|kunden\w*|commande|facture|pedido|factura|"
                              r"encomenda|fatura)\b[^,;.!?\n]{0,24}$")


def _detto_come_telefono(dato: str, chiesto: str) -> bool:
    """«Il reso dell'ordine 12345678»: quello non e' il suo telefono, e nel campo «Telefono» ce n'era gia' uno giusto (25/12/2026)."""
    k = chiesto.find(dato)
    prima, cifre = chiesto[max(0, k - 50):k], re.sub(r"\D", "", dato)
    if _CAMPO_TELEFONO.search(prima[-30:]):
        return True
    return not _UN_ALTRO_NUMERO.search(prima) and (dato.strip().startswith("+") or 9 <= len(cifre) <= 11 and cifre[0] in "03" or bool(re.search(r"(?i)\b(?:numer\w*|chiam\w*|richiam\w*|number|call|nummer|num[ée]ro|n[úu]mero)\b[^,;.!?\n]{0,20}$", prima)))


def _un_telefono(t: str) -> str:
    """Le cifre, se e' un numero di telefono. "" = e' un'altra cosa."""
    cifre = re.sub(r"\D", "", str(t))
    return cifre if 6 <= len(cifre) <= 15 and re.fullmatch(r"[\s+()\d./-]+", str(t).strip()) and not _UNA_DATA.fullmatch(str(t)) else ""


def _fuori_posto(elenco: dict, chiesto: str) -> list[str]:
    """Un telefono dove va un nome; il telefono o la mail di prima, e l'utente ne ha detti altri. In un programma che si legge a vista il cursore puo' sembrare una cifra in piu'."""
    fuori = [f"In «{v[1][:40]}» c'e' scritto «{v[2][:40]}», che e' un numero di telefono: rimettici quello che c'era." for v in elenco.values() if v[0] in _CAMPI and _CAMPO_NOME.match(v[1]) and _un_telefono(v[2])]
    for quale, cosa in ((_CAMPO_TELEFONO, _un_telefono), (_CAMPO_MAIL, lambda t: t.strip().lower() if re.fullmatch(r"[^\s@]+@[^\s@]+\.\w+", str(t).strip()[:120]) else "")):
        detti = [d for d in dati(chiesto) if cosa(d) and (cosa is not _un_telefono or _detto_come_telefono(d, chiesto))]
        campi = [v for v in elenco.values() if v[0] in _CAMPI and quale.search(v[1])]
        if len(detti) == 1 and len(campi) == 1 and (c_e := cosa(campi[0][2])) and not c_e[:len(cosa(detti[0]))].endswith(cosa(detti[0])) and not c_e.endswith(cosa(detti[0])) and not cosa(detti[0]).endswith(c_e):
            fuori.append(f"In «{campi[0][1][:40]}» c'e' ancora «{campi[0][2][:60]}», e l'utente ha detto «{detti[0]}».")
    return fuori


def _parole_di(voci) -> set:
    return set(re.findall(r"[a-z]{3,}", _piano(" \n ".join(map(str, voci)))))


def segna(stato: dict, nome: str, a: dict, testo: str) -> None:
    """Dopo ogni gesto riuscito: che cosa ha scritto, e che cosa ha scelto."""
    if nome not in (*_PREME, *_SCRIVE) or testo.startswith(("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON")):
        return
    chi = pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))
    stato.setdefault("toccati_pc", set()).add(_piano(chi))
    stato["scritti_pc"] = [*(stato.get("scritti_pc") or [])[-199:], (str(a.get("testo") or "") if nome in _SCRIVE else chi)[:4000]]


def fila(voci) -> str:
    return ", ".join(f"«{v[:60]}»" for v in dict.fromkeys(voci))


def _messi(stato: dict, elenco: dict) -> tuple[list, list]:
    """(quello che c'e' scritto nei campi o che ha scritto lui, i titoli delle finestre)."""
    return [*(stato.get("scritti_pc") or []), *(v[2] for v in elenco.values() if v[2])], [*(stato.get("titoli_pc") or []), *(stato.get("finestre_inizio") or [])]


_SI_FERMA = re.compile(r"(?i)\bmanca(?:no)?\b|\bnon\s+(?:(?:è|e'|sono|ho|l'ho|li ho|l'abbiamo)\s+)?(?:stat[oaie]\s+)?(?:ancora\s+)?(?:stat[oaie]\s+)?(?:inviat|mandat|complet|salvat|prenotat|registrat|iscritt|scritt|inserit|compilat|finit)|"
                       r"\bresta(?:no)? da\b|\bda (?:completare|compilare|inserire)\b|\bmissing\b|\bnot (?:yet )?(?:been )?(?:sent|submitted|saved|completed|filled)\b|\bfehl(?:t|en)\b|\bfalta[n]?\b|\bil manque\b")


def resta(stato: dict, risposta: str, chiesto) -> str:
    """«Il modulo non è ancora inviato: manca il nome di Giulia Verdolini», e il nome gliel'aveva detto l'utente (25/12/2026): lo scrive e finisce, invece di fermarsi li'."""
    chi = stato.get("elenco_davanti") or ("", "", "")
    elenco = (stato.get("elenchi_pc") or {}).get(chi) or {}
    if not elenco or not isinstance(chiesto, str) or not _SI_FERMA.search(risposta):
        return ""
    vuoti = [v[1] for v in elenco.values() if v[0] in _CAMPI and v[1] and not v[2] and not _DI_SERVIZIO.search(v[1])]
    bottone = next((v[1] for v in elenco.values() if v[0] == "pulsante" and fine_lavoro._CHIUDE.search(v[1]) and not _NON_UN_MODULO.search(v[1])), "")
    messi, titoli = _messi(stato, elenco)
    scritte, altrove, cifre = _parole_di(messi), _parole_di(titoli), re.sub(r"\D", "", " \n ".join(map(str, [*messi, *titoli])))
    nomi = {_piano(v[1]) for v in elenco.values()}
    suoi = [d for d in dati(chiesto) if _piano(d) not in nomi and not _c_e(d, scritte, altrove, cifre)]
    if not vuoti or not bottone or not suoi:
        return ""
    return (f"Dici che manca qualcosa, ma te l'ha gia' detto l'utente: {fila(suoi[:6])}. Nella finestra sono ancora vuoti: {fila(vuoti[:6])}. Non fermarti: finisci adesso, con una fila sola di pc_passi, "
            f"uno «scrivi» per ogni campo e «{bottone[:40]}» in fondo.")


def fermo(stato: dict, nome: str, a: dict, chiesto) -> str:
    """Si sta per premere «Salva», «Prenota», «Invia»…: che cosa resta fuori. "" = si preme."""
    if nome not in _PREME or not isinstance(chiesto, str) or not chiesto.strip():
        return ""
    bottone = pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))
    if not fine_lavoro._CHIUDE.search(bottone) or _NON_UN_MODULO.search(bottone):
        return ""
    elenco, chi = elenco_visto._elenco(stato, nome, a), (str(a.get("mano") or ""), _piano(bottone))
    if not elenco or chi in stato.setdefault("ricontrollati", set()) or any(_DEI_FILE.match(v[1]) for v in elenco.values()):
        return ""
    toccati, detto = stato.get("toccati_pc") or set(), _piano(chiesto)
    vuoti = [v[1] for v in elenco.values() if v[0] in _CAMPI and v[1] and not v[2] and _piano(v[1]) not in toccati and not _DI_SERVIZIO.search(v[1])]
    messi, fuori_da_qui = _messi(stato, elenco)
    scritte, titoli, cifre = _parole_di(messi), _parole_di(fuori_da_qui), re.sub(r"\D", "", " \n ".join(map(str, [*messi, *fuori_da_qui])))
    parole = scritte | titoli
    nomi = {_piano(v[1]) for v in elenco.values()}   # «premi Salva» non e' un dato
    mancano = [d for d in dati(chiesto) if _piano(d) not in nomi and not _c_e(d, scritte, titoli, cifre)] if vuoti else []
    obbligati = [n for n in vuoti if n in elenco_visto.obbligatori(stato, nome, a)]
    parlati = [n for n in vuoti if _ne_ha_parlato(n, detto) or n in obbligati]
    spunte = _da_spuntare(elenco, toccati, detto)
    # «Cliente dal» ha gia' dentro la data di oggi: il programma non si lamenta, e quella giusta non c'e' da nessuna parte.
    ferme = [(v[1], v[2]) for v in elenco.values() if v[0] in _CAMPI and _UNA_DATA.fullmatch(v[2]) and _piano(v[1]) not in toccati]
    giorni = set().union(*map(_giorni, messi)) if ferme or vuoti else set()
    date = [d for d in _date(chiesto) if not _giorni(d) & giorni] if ferme or vuoti else []
    ferme = ([x for x in ferme if _ne_ha_parlato(x[0], detto)] or ferme) if date else []
    # Un menu ha sempre gia' dentro una voce: il modulo parte lo stesso, con quella. Se l'ha scelta l'AI, o e' quella detta dall'utente, va bene cosi'.
    senza_date = _ora_uguale(_piano(_DATA_DETTA.sub(lambda m: "," if _giorni(m[0]) else m[0], chiesto[:4000])))
    voci, suoi = elenco_visto.scelte(stato, nome, a), {_piano(x) for x in stato.get("scritti_pc") or []}
    rimasti = []
    for tipo, chi_e, dentro in elenco.values():
        if tipo != "menu a tendina" or not dentro or _DI_SERVIZIO.search(chi_e) or _DELLA_PAGINA.search(chi_e) or _piano(dentro) in suoi or _ha_detto(dentro, senza_date):
            continue
        if altra := next((v for v in voci.get(pc_pagina.piano(chi_e)) or [] if _ha_detto(v, senza_date) and (not _scritto(v, parole, cifre) or _ne_ha_parlato(chi_e, detto))), ""):
            rimasti.append((chi_e, dentro, altra))
        elif _piano(chi_e) not in toccati and _ne_ha_parlato(chi_e, detto) and (fuori := [d for d in dati(chiesto) if _piano(d) not in nomi and not _scritto(d, parole, cifre)]):
            rimasti.append((chi_e, dentro, ""))
            mancano = [*dict.fromkeys([*mancano, *fuori])]
    storti = _fuori_posto(elenco, chiesto)
    if not (mancano or parlati or spunte or date or rimasti or storti):
        return ""
    stato["ricontrollati"].add(chi)
    return (f"{PRIMA} «{bottone[:40]}» non e' ancora partito, perche' "
            + ("quello che ha detto l'utente non e' finito tutto al suo posto." if mancano or date or rimasti or spunte or storti or set(parlati) - set(obbligati) else "c'e' ancora un campo obbligatorio vuoto.")
            + (f" Campi ancora vuoti: {fila(quali)}." if (quali := vuoti[:6] if mancano or date and not ferme else parlati) else "")
            + (f" Obbligatori: {fila(obbligati[:6])}; se l'utente non ha detto che cosa metterci, non inventarlo: chiediglielo." if obbligati else "")
            + "".join(f" {s}" for s in storti[:3])
            + "".join(f" In «{n[:60]}» c'e' ancora «{v}»." for n, v in ferme[:3])
            + "".join(f" In «{n[:60]}» c'e' ancora «{v[:60]}»" + (f", e l'utente ha detto «{altra[:60]}», che e' fra le scelte." if altra else ".") for n, v, altra in rimasti[:4])
            + (f" Detto dall'utente e non scritto da nessuna parte: {fila([*mancano, *date][:6])}." if mancano or date else "")
            + (f" Non spuntate, e l'utente ne ha parlato: {fila(spunte[:4])}." if spunte else "")
            + f" Metti al suo posto quello che manca, tutto in una fila sola di pc_passi con «{bottone[:40]}» in fondo. Se invece va bene cosi', premi di nuovo «{bottone[:40]}»: questa volta parte.")
