"""Sotto la firma dell'utente non ci va un telefono, una mail o un indirizzo che nessuno ha detto (26/12/2026).

Con un'AI vera, «la lettera la firmo io, Nadia Ferri, della Falegnameria Ferri»: sotto la firma c'erano una via e un telefono inventati. Una lettera cosi' parte, e chi risponde chiama un numero che non esiste.
- pulito(): dopo i saluti (e in cima, dove c'e' chi scrive) si tolgono i recapiti che non stanno in niente di quello che l'utente ha detto o che Jack ha letto. Se il recapito inventato sta in mezzo a una
  frase («chiamatemi allo…») il documento si ferma una volta sola, e lo toglie l'AI.
Solo quelli di chi scrive: l'indirizzo di un ufficio pubblico, fra i destinatari, l'AI puo' saperlo. Zitto se c'e' di mezzo una foto (i numeri di un biglietto da visita li ha letti l'AI, e qui non si vedono), se
l'utente vuole un modello o una cosa inventata, e se una lettura vecchia e' stata accorciata. Solo regole, sul server."""
from __future__ import annotations

import itertools
import re

from . import da_non_scrivere, per_intero
from .chi_firma import _SALUTO
from .quale_riga import liscio

_I = re.IGNORECASE
_FINTO = re.compile(r"\binvent(?:a|al[oaie]|ami|are|at[oaie]|iamo)\b|\bfint[oaie]\b|\b(?:di|un|per) esempio\b|\bfac[- ]?simile\b|\btemplate\b|\bmodell[oi]\b|\b(?:una|la) (?:storia|favola|fiaba)\b|\braccont[oi]\b|\bpersonagg\w{2}\b|\bfictional\b|\bfake\b|\bmade[- ]up\b|\bsample\b|\bdummy\b|\bvorlage\b|\bmod[eè]le\b|"
                    r"\bplantilla\b", _I)
_ETICHETTA = (r"(?:(?:tel(?:efono|\.)?|cell(?:ulare|\.)?|mobile|phone|fax|e-?mail|mail|posta(?: elettronica)?|pec|indirizzo|sede(?: legale)?|address|sito(?: web)?|web(?:site)?|recapit[oi]|contatt[oi]|contacts?|telefon|handy|adresse|tel[eé]fono|m[oó]vil|correo|direcci[oó]n|telefone|"
              r"endere[cç]o|t[eé]l(?:\.|[eé]phone)?|courriel)\s{0,2}[.:]{0,2}\s{0,3})")
_TEL = re.compile(r"(?<![\w.,/€$-])(?:\+\d{1,3}[ .-]?|00\d{2}[ .-]?)?\(?\d{2,5}\)?(?:[ ./-]{0,3}\d){4,11}(?![\w/€$]|[.,]\d)")
_MAIL = re.compile(r"[\w.+-]{1,40}@[\w-]{1,40}(?:\.[\w-]{2,20}){1,3}")
_SITO = re.compile(r"\b(?:https?://|www\.)[^\s,;<>«»]{4,80}", _I)
# Una via ha un nome, di solito maiuscolo, e subito dopo il civico. «Il corso costa 65 €», «la strada principale per 5 minuti», «via mail 3 giorni prima», «in via Dante. Telefono 0881…» passavano per indirizzi, e una
# risposta giusta veniva accusata di averli inventati (30/12/2026).
_MESI = "gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre"
_LEGA = (r"(?:(?:di|de|del|della|dello|dei|degli|delle|da|al|alla|ai|alle|la|le|lo|il|in|e|a|sul|sulla|du|des|los|las|el|y|do|dos|das|san|santa|santo|don|papa|padre|fratelli|madonna|porta|ponte|monte|fonte|martiri|caduti)\s{1,2}|(?:dell|d|sant|all|nell|sull|l)['’]\s?|"
         r"(?-i:[A-Z]\.\s?|(?:F\.lli|S\.t[aoe]|S[ST]\.|(?:Gen|Col|Cap|Ten|Dott|Prof|Mons|Ing|Avv|Card|Sen|On|Cav|Amm|Giov|Gius|Vitt)\.)\s?))")
_PEZZO = rf"(?:{_LEGA}{{0,3}}(?!(?:tel|telefono|cell|cellulare|fax|ore|orari\w?|km|cap|dalle|apert[oa]|chius[oa])\b)(?-i:[A-ZÀ-Þ])[\w'’-]{{1,22}}|(?:\d{{1,2}}°?|(?-i:[IVX]{{1,5}})|primo|due|quattro|venticinque)\s{{1,2}}(?:{_MESI})|(?-i:[IVX]{{1,4}})(?!\w)°?)"
_CIVICO = r",?\s{0,2}(?:(?:n(?:\.?\s?c\b|um(?:ero)?\b|r\b)?|civico)[.°º]{0,2}\s{0,2})?[1-9]\d{0,3}(?:\s?/\s?(?:\d{1,3}|[a-z]{1,3})\b|\s?(?:bis|ter)\b|[a-z]\b)?(?![\w°]|[:.]\d|,\d{1,2}\b)"
_NON_CIVICO = (r"(?<!\b(?:19|20)\d\d)(?!\s{0,2}(?:[€$£%]|(?:eur|euros?|min|h|km|m|cm|mm|mq|kg|g|mesi|mese|ore|ora|anni|anno|post[oi]|pass[oi]|punt[oi]|grad[oi]|film|sale|days?|hours?|minutes?|horas?|d[ií]as?|jours?|heures?|stunden|meter)\b|(?:minut|metri|giorn|settiman|volt|nott|person|lezion|incontr|livell|"
               rf"partecipant|bambin|ragazz|adult|fermat|pagin|stell|sconto|edizion|modul|iscritt|concert|event|mostr|spettacol|negozi|ristorant|(?:camp[oi]|campett[oi]|cort[ie]|pist[ae]|aul[ae]|copert[oi])\b|camer|stanz|tavol|{_MESI})))")
_CAP_E_CITTA = r"(?:\s{0,2}[,–-]?\s{0,2}\d{5}\b(?:\s(?-i:[A-ZÀ-Þ])[^\n;|]{1,30})?)?"
# «Corso Yoga 60», «strada statale 16», «Piazza Garibaldi 3 concerti»: quelle parole vogliono dire anche altro, e dopo il numero la frase deve finire o andare avanti come dopo un indirizzo.
_FINE_VIA = r"(?=\s{0,2}(?:$|[,;.:)(\]»\"”“*_|–—]|-\s|(?:a|ad|in|e|ed|o|è|si|dove|che|angolo|int|interno|scala|piano|tel|telefono|cell)\b|(?-i:[A-ZÀ-Þ])))"
_UNA_LEZIONE = (r"yoga|pilates|ingles|frances|spagnol|tedesc|cines|italian|lingu|nuoto|danza|ball|chitarra|piano|canto|teatro|cucina|pasticceria|fotografia|excel|word|informatic|base|avanzat|intermedi|principiant|bambin|adult|ragazz|intensiv|seral|online|sub|vela|sci|tennis|padel|crossfit|spinning|ginnastic|"
                r"acquagym|music|disegno|pittura|ceramica|cucito|sommelier|sicurezza|haccp|patente|[abc][12]\b")
_VIA = re.compile(rf"\b(?:(?:via|viale|v\.\s?le|vicolo|vico|piazzale|piazzetta|p\.\s?zz?a|p\.\s?le|c\.\s?so|l\.\s?go|c\.\s?da|contrada|loc\.|lungomare|rue|avenida|rua)\s{{0,2}}{_PEZZO}(?:\s{{1,2}}{_PEZZO}){{0,4}}(?:\s{{1,2}}(?:{_MESI}))?{_CIVICO}{_NON_CIVICO}|"
                  rf"(?:piazza|corso(?!\s{{1,2}}(?:di\s|per\s)?(?:{_UNA_LEZIONE}))|largo|strada(?!\s{{1,2}}(?:statale|provinciale|regionale|comunale|europea)\b)|localit[aà]|borgo|salita|calle|plaza)\s{{1,2}}{_PEZZO}(?:\s{{1,2}}{_PEZZO}){{0,4}}(?:\s{{1,2}}(?:{_MESI}))?{_CIVICO}{_NON_CIVICO}{_FINE_VIA}|"
                  # tutto minuscolo, «in via roma 12, a Bari»: solo se la frase dopo il numero finisce li'
                  r"(?:via|viale|vicolo|piazza|piazzale)\s(?:(?:dei|del|della|delle|degli|dello|san|santa|don)\s|dell['’]|sant['’]){0,2}(?:(?!(?:e-?mail|mail|pec|fax|sms|web|posta|chat|app|cavo|radio|mare|terra|aerea|libera|subito|presto|ieri|oggi|domani|stasera|dopo|prima|entro|verso|circa|almeno|solo|per|con|che|non|ogni|"
                  r"da|dal|dalle|alle|una?|il|la|le|gli|cost\w*|dur\w*|principale|centrale|pubblica|pedonale|telefon\w*|telegram|whatsapp|internet|messagg\w*|modulo|sito|link|sono|hanno)\b)[a-zà-ÿ'’]{3,20}\s?){1,3}" + _CIVICO + _NON_CIVICO + r"(?=\s{0,2}(?:$|[,;.)\]»\"*_–—]|(?:a|ad|in)\s)))" + _CAP_E_CITTA + "|"
                  r"\b\d{1,4}\s(?:(?-i:[A-Z])[a-z]{1,20}\s){1,3}(?-i:Street|Road|Avenue|Lane|Drive|Square)\b|\b(?-i:[A-ZÄÖÜ])[a-zäöüß]{2,25}(?:straße|strasse|weg|platz)\s\d{1,4}\b" + _NON_CIVICO, _I)
# «09.00-13.00», «(20.12.2026 - 10.01.2027)», «2026/2027», «articoli 1571-1614», «12.500.000», «59 000 000», «41.1171432», «192.168.1.1»: tante cifre, ma non si chiamano (30/12/2026).
_ORE_E_DATE = re.compile(r"(?<![\d.,])(?:(?:[01]?\d|2[0-4])[.:][0-5]\d(?!\d|[.,:/]\d)|\d{1,2}[./-]\d{1,2}[./-](?:19|20)\d\d(?!\d)|(?<!\) )(?<!\d )[12]\d{3}\s?[/–-]\s?[12]\d{3}(?!\d|[ ./-]\d)|"
                          r"(?!(?:8\d\d|199|3\d\d)\.)[1-9]\d{0,2}(?:\.\d{3}){2,3}(?![\d.])|[1-9]\d{0,2}(?:[ \xa0\u202f]\d{3}){0,2}(?:[ \xa0\u202f]000){2}(?!\d)|[1-9]\d?\.\d{4,9}(?!\.?\d)|(?:192\.168|172\.\d\d|10\.\d{1,3})\.\d{1,3}\.\d{1,3}(?!\.?\d))")
_FISCALE = re.compile(r"\b(?:p(?:artita|\.)?\s?i(?:va\b|\.v\.a\.)|c(?:odice|\.)?\s?f(?:iscale\b|\.)|vat(?:\sn(?:umber|o\.?))?\b|iban\b)[ .:]{0,4}(?=[A-Z0-9 ]{0,30}\d)[A-Z0-9][A-Z0-9 ]{7,33}\b", _I)
_CAP = re.compile(r"\A\W{0,4}\d{5}\s{1,3}[A-ZÀ-Þ][\w'’ ]{1,30}(?:\s?\([A-Z]{2}\))?\W{0,4}\Z")
_DATA = re.compile(r"\A\d{1,2}(?:\s?[-–]\s?\d{1,2})?[ ./-]\d{1,2}[ ./-]\d{2,4}\Z|\A\d{4}[ ./-]\d{1,2}[ ./-]\d{1,2}\Z")
_SALUTI = re.compile(rf"(?:\A|[\s,;.*_]){_SALUTO}[ \t,.!*_]{{0,6}}\Z", _I)
_APRE = re.compile(r"\A[\s*_#-]{0,6}(?:spett|gentil|egregi|car[oaie]\b|stimat|al(?:la|l['’])?\s|oggetto\b|dear\b|to\b|subject\b|sehr geehrte|liebe|betreff\b|cher|ch[eè]re|objet\b|estimad|asunto\b|prezad|assunto\b)", _I)
_IN_FRASE = re.compile(r"\b(?:contatt|chiam|telefon|scriv|raggiung|rispond|trov|cerc|contact|call|reach|write|phone|erreich|kontakt|contact|appel|joign|contact|llam|escrib|lig|escrev)\w{0,5}(?:mi|ci|temi|teci|rmi|rci|\s(?:me|us|mich|uns|moi|nous))\b|\b(?:i miei|i nostri|my|our)\s(?:recapiti|contatti|numeri|contact|phone)", _I)
_RIGHE_FIRMA = 9
_IN_MEZZO = " \t-–—|,;•·/"


def saputo(stato: dict, senza_le_risposte: bool = True) -> str:
    """Tutto quello che l'utente ha detto o che Jack ha letto, com'era scritto. senza_le_risposte: quello che l'AI ha scritto in questa richiesta, e la nota dell'app che glielo ripete, non provano niente (30/12/2026)."""
    messaggi = [m for m in stato.get("messages") or [] if isinstance(m, dict)]
    if senza_le_risposte:
        from .testo_interno import e_una_nota   # solo qui
        nota = [m.get("role") == "user" and e_una_nota(m.get("content")) for m in messaggi]
        ultima = max((i for i, m in enumerate(messaggi) if m.get("role") == "user" and not nota[i]), default=-1)
        messaggi = [m for i, m in enumerate(messaggi) if not nota[i] and (i < ultima or m.get("role") != "assistant")]
    pezzi = [stato.get(k) for k in ("richiesta_intera", "chiesto", "user_message")] + [t for _c, t in stato.get("detti_prima") or []] + list((stato.get("documenti_letti") or {}).values()) + list(stato.get("letti_pc") or [])
    pezzi += [per_intero.di(m.get("content")) for m in messaggi] + [f[2] for f in stato.get("fatti_pc") or [] if len(f) > 2] + [str(stato.get("prefs") or "")]
    return "\n".join(str(p)[:200_000] for p in pezzi if p)[:1_500_000]


def _sa(stato: dict, senza_le_risposte: bool = False) -> tuple[str, str, str, str]:
    """Lo stesso, pronto da confrontare: (le lettere e i numeri attaccati, solo i numeri, in minuscolo com'e', in minuscolo senza accenti)."""
    tutto = saputo(stato, senza_le_risposte)
    piatto = liscio(tutto)
    return re.sub(r"[^a-z0-9]", "", piatto), re.sub(r"\D", "", tutto), tutto.lower(), piatto


# Lo stesso indirizzo scritto in due modi: «V.le Marche, n. 14» e «viale Marche 14», «Via G. Verdi, 40» e «via Verdi 40», «via XXV Aprile 8» e «via 25 Aprile 8» (30/12/2026).
_FORME = {"viale": r"viale|v\.?\s?le\b\.?", "via": r"via|v\.(?=\s?[a-z]{3})", "piazzale": r"piazzale|p\.\s?le\b\.?", "piazzetta": "piazzetta", "piazza": r"piazza|p\.?\s?zz?a\b\.?", "corso": r"corso|c\.?\s?so\b\.?", "largo": r"largo|l\.\s?go\b\.?", "vicolo": "vicolo|vico", "strada": r"strada|str\.",
          "contrada": r"contrada|c\.\s?da\b\.?", "localita": r"localita|loc\.", "borgo": "borgo", "salita": "salita", "lungomare": "lungomare", "rue": "rue", "calle": "calle", "avenida": "avenida", "plaza": "plaza", "rua": "rua"}
_DI_CHE_TIPO = re.compile(rf"(?<![a-z0-9])(?:{'|'.join(f'(?P<{t}>{f})' for t, f in _FORME.items())})(?![a-z0-9])")
_IN_MEZZO_ALLA_VIA = frozenset("di de del della dello dei degli delle da dal dell d al alla ai alle all la le lo il l i in e a sul sulla sull nell du des los las el y do dos das n nr nc num numero civico".split())
_ROMANI = {d + u: str(10 * i + j) for i, d in enumerate(("", "x", "xx", "xxx")) for j, u in enumerate(("", "i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix")) if i + j}
_A_PAROLE = {**_ROMANI, "primo": "1", "due": "2", "quattro": "4", "venticinque": "25"}


def _nome_della_via(testo: str) -> list[str]:
    """«dei f.lli Cervi» -> [fratelli, cervi]; «XXV aprile» -> [25, aprile]."""
    parole = re.findall(r"[a-z]+|\d+", re.sub(r"\bf\.?\s?lli\b", "fratelli", testo))
    mese = re.compile(rf"(?:{_MESI})\Z")
    detti = [_A_PAROLE.get(p, p) if mese.match(dopo) else _ROMANI.get(p, p) if len(p) > 1 else p for p, dopo in zip(parole, [*parole[1:], ""])]
    return [p for p in detti if p not in _IN_MEZZO_ALLA_VIA]


def _stesso_nome(a: list[str], b: list[str]) -> bool:
    """«g verdi», «giuseppe verdi» e «verdi»; «vittorio emanuele» e «vittorio emanuele 2»."""
    if a and b and a[-1].isdigit() != b[-1].isdigit():
        a, b = (x[:-1] if x[-1].isdigit() else x for x in (a, b))
    if not a or not b or a[-1] != b[-1]:
        return False
    corto, lungo = sorted((a[:-1], b[:-1]), key=len)
    resta = iter(lungo)
    return all(any(x == y or not (x + y).isdigit() and min(len(x), len(y)) < 5 and (x.startswith(y) or y.startswith(x)) for y in resta) for x in corto)


def _via_letta(detta: str, sa: tuple) -> bool:
    """Se quell'indirizzo sta in quello che ha letto, anche scritto in un altro modo."""
    piatta = re.sub(r"(?s)[\s,–-]{0,6}\b\d{5}\b.*", "", liscio(detta))
    tipo, civico = _DI_CHE_TIPO.match(piatta), re.search(r"(\d{1,4})\s?(?:/\s?\w{1,3}|bis|ter|[a-z])?\W*\Z", piatta)
    if not tipo or not civico:   # «12 High Street»
        return re.sub(r"[^a-z0-9]", "", piatta) in sa[0]
    nome, n = piatta[tipo.end():civico.start()], civico[1]
    anche = next((rf"|{r}" for r, v in _ROMANI.items() if v == n), "")   # «via Papa Giovanni 23» e «XXIII»
    if re.search(rf"{re.escape(re.sub(r'[^a-z0-9]', '', piatta[:civico.end(1)]))}(?=\D|\Z|\d{{5}}(?!\d))", sa[0]):
        return True
    cerco = _nome_della_via(nome)
    if not cerco or not cerco[-1].isdigit() and cerco[-1] not in sa[3]:   # quel nome non c'e' da nessuna parte
        return False
    for m in itertools.islice(re.finditer(rf"(?<![a-z0-9])(?:{_FORME[tipo.lastgroup]})(?![a-z0-9])(?P<nome>[^|]{{1,60}}?)(?<![a-z0-9])(?:\d{{1,4}}\s?[-–/]\s?)?(?:{n}{anche})(?!\d|(?<=[ivx])[a-z])", sa[3]), 4000):
        if not _DI_CHE_TIPO.search(m["nome"]) and _stesso_nome(cerco, _nome_della_via(m["nome"])):
            return True
    for m in itertools.islice(re.finditer(rf"(?<![\d.,:/]){n}(?:\s?/\s?\w{{1,3}})?[\s,]{{1,3}}(?:{_FORME[tipo.lastgroup]})(?![a-z0-9])(?P<nome>[^|\n,;(]{{1,60}})", sa[3]), 4000):   # «40, via Giuseppe Verdi»
        parole = _nome_della_via(m["nome"])
        if any(_stesso_nome(cerco, parole[:k]) for k in range(1, 1 + min(len(parole), len(cerco) + 2))):
            return True
    # «Farmacia Verdolini - Verdi 40, Foggia»: senza dire che via e'. E «Giuseppe Verdi Street 40», sui siti tradotti.
    da_solo = re.search(rf"(?<![a-z0-9]){re.escape(cerco[-1])}(?:\s(?:street|road|avenue|square))?[\s,]{{1,3}}(?:n[.°]{{0,2}}\s?)?{n}(?!\d)", sa[3])
    return bool(da_solo and not _DI_CHE_TIPO.search(sa[3][max(0, da_solo.start() - 30):da_solo.start()]))


_CARTA = re.compile(r"(?<!\d)[2-6]\d{3}(?:[ -]\d{4}){3}(?!\d)")   # «4242 4242 4242 4242», la carta di prova: non e' un telefono (31/12/2026)


def telefoni(riga: str) -> list[re.Match]:
    """I numeri che si possono chiamare: non gli orari, le date, gli anni e le migliaia."""
    return list(_TEL.finditer(_ORE_E_DATE.sub(lambda m: "x" * len(m[0]), _CARTA.sub(lambda m: "x" * len(m[0]), riga))))


def _mail_letta(mail: str, sa: tuple) -> bool:
    """Anche scritta «info [at] verdolini.it», come fanno tanti siti."""
    chi, _, dove = re.sub(r"[^a-z0-9@.]", "", mail.lower()).strip(".").partition("@")
    return mail.lower().strip(".") in sa[2] or any(f"{chi.replace('.', punto)}{a}{dove.replace('.', punto)}" in sa[0] for a in ("at", "chiocciola") for punto in ("", "dot", "punto"))


def _non_si_sa(stato: dict) -> bool:
    """Una foto o una lettura accorciata: il recapito puo' venire da li', e qui non si vede."""
    for m in stato.get("messages") or []:
        c = m.get("content") if isinstance(m, dict) else None
        if isinstance(c, list) and any(isinstance(p, dict) and p.get("type") == "image_url" for p in c) or isinstance(c, str) and ("risultato vecchio accorciato" in per_intero.di(c) or "[immagine" in c.lower()):
            return True
    return bool(stato.get("foto_allegate") or stato.get("media_utente"))


def _mai_visti(riga: str, sa: tuple[str, str, str, str]) -> list[tuple[int, int]]:
    """Dove stanno, in questa riga, i recapiti che non vengono da nessuna parte."""
    lettere, numeri, com_e, _piatto = sa
    fuori = []
    for m in _MAIL.finditer(riga):
        if not _mail_letta(m[0], sa):
            fuori.append(m.span())
    for m in _SITO.finditer(riga):
        if m[0].lower().rstrip("./") not in com_e:
            fuori.append(m.span())
    for m in _FISCALE.finditer(riga):
        if len(n := re.sub(r"[^a-z0-9]", "", liscio(m[0]))[-11:]) > 7 and n not in lettere:
            fuori.append(m.span())
    for m in _VIA.finditer(riga):
        if not _via_letta(m[0], sa):
            fuori.append(m.span())
    for m in telefoni(riga):
        n = re.sub(r"\D", "", re.sub(r"(?<=\d{4})/\s?\d{1,2}\Z", "", m[0]))   # «080 5551234/5»
        if 8 <= len(n) <= 14 and not _DATA.match(m[0].strip()) and not any(a <= m.start() < b for a, b in fuori) and n[-9:] not in numeri and n[-8:] not in numeri:
            fuori.append(m.span())
    return sorted(set(fuori))


def _senza(riga: str, dove: list[tuple[int, int]]) -> str:
    """La riga senza quei pezzi, con le loro etichette e i trattini in mezzo."""
    for a, b in reversed(dove):
        prima, dopo = riga[:a], riga[b:]
        prima = re.sub(rf"(?i)(?:{_ETICHETTA}|(?<![\w])(?:n[.°]{{0,2}}|numero)\s?)\Z", "", prima)
        prima, dopo = prima.rstrip(_IN_MEZZO), dopo.lstrip(_IN_MEZZO + ".")
        riga = prima + (" " if prima and dopo else "") + dopo
    return riga.rstrip()


def _il_nome(righe: list[str]) -> str:
    """Chi firma: la prima riga dopo gli ultimi saluti. "" = non si capisce."""
    for i in range(len(righe) - 1, -1, -1):
        if _SALUTI.search(righe[i][:300]):
            return next((liscio(r).strip(" *_.,") for r in righe[i + 1:i + 5] if 3 < len(r.strip(" *_.,")) < 60 and not re.search(r"\d", r)), "")
    return ""


def pulito(stato: dict, argomenti: dict) -> tuple[dict, str, str]:
    """(gli argomenti senza i recapiti inventati, la nota per Jack, il rifiuto), come da_non_scrivere.pulito."""
    corpo = {k: da_non_scrivere._vero(v) if k != "testo" else v for k, v in argomenti.items() if k in ("sezioni", "testo", "contenuto") and v}
    if not corpo:
        return argomenti, "", ""
    tutto = []
    da_non_scrivere._in_ogni_testo(corpo, lambda t: tutto.append(t) or t)
    intero = "\n".join(tutto).replace("\\n", "\n")[:60_000]
    chiesto = " ".join(str(stato.get(k) or "") for k in ("richiesta_intera", "chiesto", "user_message"))[:20_000]
    if not (_TEL.search(intero) or _MAIL.search(intero) or _VIA.search(intero) or _SITO.search(intero) or _FISCALE.search(intero)) or _FINTO.search(chiesto) or _non_si_sa(stato):
        return argomenti, "", ""
    sa, nome, tolti, in_frase = _sa(stato), _il_nome(intero.split("\n")), [], []
    dove = {"firma": 0, "cima": bool(nome), "tolta": False}

    def fai(testo: str) -> str:
        a_capo = "\n" if "\n" in testo or "\\n" not in testo else "\\n"
        righe, fuori = testo.split(a_capo), []
        for i, riga in enumerate(righe):
            if _APRE.match(riga[:80]):
                dove.update(firma=0, cima=False)
            saluta = bool(_SALUTI.search(riga[:300]))
            visti = _mai_visti(riga[:600], sa) if len(riga) < 601 else []
            in_cima = dove["cima"] and i < 10 and nome in liscio("\n".join(righe[:10]))
            if visti and (dove["firma"] or in_cima) and not re.search(r"[a-zà-ÿ]{4}[.!?]\s+[A-ZÀ-Þ]", riga):
                tolti.extend(riga[a:b].strip() for a, b in visti)
                nuova = _senza(riga, visti)
                dove["tolta"] = True
                if re.search(r"\w", re.sub(_ETICHETTA, "", nuova, flags=_I)):
                    fuori.append(nuova)
            elif dove["tolta"] and (dove["firma"] or in_cima) and _CAP.match(riga) and re.sub(r"[^a-z0-9]", "", liscio(riga)) not in sa[0]:   # la citta' sotto a una via inventata
                tolti.append(riga.strip())
            else:
                if visti and _IN_FRASE.search(riga):
                    in_frase.extend(riga[a:b].strip() for a, b in visti)
                fuori.append(riga)
                if riga.strip():
                    dove["tolta"] = False
            if saluta:
                dove["firma"] = _RIGHE_FIRMA
            elif dove["firma"] and riga.strip():
                dove["firma"] -= 1
        return a_capo.join(fuori)

    nuovi = {k: da_non_scrivere._in_ogni_testo(v, fai) for k, v in corpo.items()}
    if in_frase and not stato.get("recapiti_detti"):
        stato["recapiti_detti"] = True
        return argomenti, "", (f"NON SCRITTO: nel testo c'e' {', '.join(f'«{x}»' for x in dict.fromkeys(in_frase))}, e non l'ha detto l'utente ne' sta in quello che hai letto: un recapito non si inventa. Rifai la chiamata con tutto il resto uguale e "
                               "senza quello; alla fine digli che, se vuole, lo aggiunge.")
    if not tolti:
        return argomenti, "", ""
    return {**argomenti, **nuovi}, f" (Dalla firma ho tolto {', '.join(f'«{x}»' for x in dict.fromkeys(tolti))}: non l'ha detto l'utente e non sta in quello che hai letto. Non rimetterlo; se serve un recapito, digli di aggiungerlo.)", ""
