"""I pagamenti a parole: cosa chiede l'utente, e quando Jack dice pagato quello che da nessuna parte risulta.

Jack non paga, non compra e non ordina: non ha strumenti per farlo, e dal PC l'ultimo clic e' sempre dell'utente. «Ho pagato la
bolletta» era gia' controllato (ai_router._DICE_PAGATO), ma il 22/12/2026 passavano «Il pagamento è stato effettuato», «Bolletta
pagata!» e un «Sì.» a «hai pagato?». Detti cosi' possono anche essere veri: Jack li ha letti in una mail, sullo schermo, in un
allegato, o glieli ha scritti l'utente. Quindi contano solo quando si parla di un pagamento da fare o appena chiesto, e sono falsi
se da nessuna parte c'e' scritto che e' andato a buon fine (prova()). Qui c'e' la frase precisa da togliere; le altre forme («la retta
è saldata», «arriva giovedì») sono in detto_fatto.py.

Il controllo sbagliava anche al contrario: «traduci: I paid the bill» e «scrivi a Marco che ho pagato la cena» perdevano proprio
quella frase (lo_dice_lui()). Solo regole, niente AI."""
from __future__ import annotations

import re

from . import azioni_pc, detto_fatto

# Di che cosa si parla: PAGA e PRENOTA = chiede di farlo adesso, PAGATO e PRENOTATO = chiede se Jack l'ha fatto,
# ESITO = chiede com'e' andato un pagamento, chiunque l'abbia fatto.
PAGA, PAGATO, ESITO, PRENOTA, PRENOTATO = "paga", "pagato", "esito", "prenota", "prenotato"
ORDINI, DOMANDE = frozenset({PAGA, PRENOTA}), frozenset({PAGATO, ESITO, PRENOTATO})

_COI_SOLDI = (r"(?:pagament[oi]|bonific[oi]|versament[oi]|transazion[ei]|acquist[oi]|ordin[ei]|ricaric(?:a|he)|donazion[ei]|addebit[oi]|"
              r"abbonament[oi]|rimbors[oi]|soldi|denaro|importo|somma|cifra|checkout)")
_DA_PAGARE = (r"(?:bollett[ae]|bollettin[oi]|fattur[ae]|rat[ae]|rett[ae]|affitto|mutuo|mult[ae]|tass[ae]|bollo|canone|quot[ae]|f24|assicurazion[ei]|"
              r"polizz[ae]|bigliett[oi]|conto|spesa|caparra|acconto|iscrizion[ei])")
_DA_PRENOTARE = r"(?:tavol[oi]|post[oi]|camer[ae]|alberg[oi]|hotel|volo|voli|tren[oi]|taxi|camp[oi]|visit[ae]|cena|pranzo|appuntament[oi]|prenotazion[ei])"
_DA_CHI = (r"(?:dentist|medic|dottor|parrucchier|estetist|barbier|veterinari|meccanic|gommist|notai|avvocat|commercialist|fisioterapist|oculist|"
           r"dermatolog|ginecolog|cardiolog|psicolog|pediatr|ortoped|nutrizionist|massaggi|tagliand)\w*")
# «Ordina la lista per data», «ordinali per colore» mettono in fila, non comprano; «ordina una pizza per cena» compra.
_IN_FILA = (r"(?!\s+cos[iì]\b|\s+(?:per\s+)?bene\b|[^.!?\n]{0,60}\b(?:(?:in|nelle|per)\s+(?:sotto)?cartell[ae]|alfabet\w*|cronolog\w*|crescent\w*|decrescent\w*|in\s+(?:ordine|base)|"
            r"per\s+(?!(?:cena|pranzo|colazione|merenda|stasera|stanotte|domani|oggi|dopo|natale|favore|piacere|mamma|pap[aà]|tutti|casa|quattro|cinque)\b)[a-zà-ÿ]{4,}|"
            r"dal(?:la)?\s+(?:pi[uù]|meno)|list[ae]|voci|elenc\w*|righe|colonn\w*|tabell\w*|dati|risultati|punti|idee|appunti|paragraf\w*|frasi|parole|"
            r"numeri|nomi|capitoli|argomenti|passaggi|file|cartell\w*|foto|mail|messaggi|note|spese)\b)")
_ATTACCATO = r"(?:mi|ti|ci|gli|le|me|te|ce|glie)?(?:l[oaie]|ne)?\b"
_ART = r"(?:(?:il|lo|la|i|gli|le|un|uno|una|del|questo|questa|quel|quella|mio|mia|tuo|tua|primo|nuovo)\s+|l'|un'|quest'|quell'|dell')*"
_QUANTI_SOLDI = r"(?:(?:€\s*)?\d[\d.,]*\s*(?:€|euro\b)|€\s*\d|(?:i\s+)?soldi\b|(?:il\s+)?denaro\b)"

# ------------------------------------------------------------------ cosa chiede l'utente

# «Come si paga?», «A costa di più ma paga lui il trasporto»: racconta, non ordina.
_INIZIA = rf"(?:{azioni_pc._INIZIO})(?<!\bsi\s)"
_MODALE = (azioni_pc._PUOI[:-1][:-1] + r"|ce\s+la\s+fai\s+a\s+|sei\s+(?:capace|in\s+grado)\s+di\s+|ti\s+chiedo\s+di\s+|ti\s+va\s+di\s+|"
           r"ti\s+dispiace\s+|saresti\s+(?:cos[iì]\s+)?gentile\s+da\s+|(?:mi|ci)\s+(?:pu[oò]|potrebbe)\s+|"
           r"(?:pu[oò]|potrebbe)\s+(?:gentilmente\s+|cortesemente\s+|per\s+(?:favore|cortesia)\s+)?(?=(?:occupar|provveder|proceder)|\w+r[mc]i\b))"
           r"(?:(?:tu|anche|pure|gi[aà]|subito|gentilmente|per\s+(?:favore|piacere))\s+){0,2}")   # davanti a un infinito ci vuole: «nota: comprare il latte» non e' un ordine
_MI = r"\b(?:mi|ci|gli|le|me\s+l[oaie]|ce\s+l[oaie]|gliel[oaie]|che\s+tu|che\s+(?:mi|gli|le))\s+"   # «mi ordini una pizza?», «me la paghi?»


# Dove comincia un ordine: si cerca una volta sola, e i verbi si guardano solo li' (un messaggio lungo deve costare un paio di millesimi).
# Prima le parole che stanno davanti: in «senti ordina due pizze» l'ordine non e' «senti».
_DAVANTI = (r"\b(?:e|ed|poi|ora|adesso|quindi|dai|ok|okay|allora|jack|favore|piacere|subito|no|si|sì|ma|anche|invece|intanto|senti|ascolta|ehi|hey|oh|bene|perfetto|"
            r"grazie|pure|inoltre|(?:gi[aà]|visto|dato)\s+che\s+ci\s+sei)\s+")
_COMINCIA = re.compile(rf"(?i)(?=(?:{_DAVANTI}|{_INIZIA})(?<!\bsi\s)(?P<modo>{_MODALE})?(?P<verbo>[a-zà-ÿ]{{2,}})\b(?!\W+(?:è|e'|significa|vuol\s+dire)\s))")   # «compra è transitivo?»
_SULLA_LINGUA = re.compile(r"(?i)\bcome\s+si\s+(?:scriv|dic|traduc|pronunci|coniug)\w*|\bin\s+(?:inglese|francese|tedesco|spagnolo)\s*\?")


def _ordine(imperativo: str, infinito: str, dopo: str = "") -> tuple[re.Pattern, re.Pattern]:
    return tuple(re.compile(rf"(?i)(?:{verbo}){_ATTACCATO}{dopo}") for verbo in (imperativo, infinito))


def _in_are(radici: str, dopo: str = "") -> tuple[re.Pattern, re.Pattern]:
    return _ordine(rf"(?:{radici})a", rf"(?:{radici})are?", dopo)


_ENTRO = r"(?=[^.!?\n]{0,40}(?:"
_NON_UN_BIGLIETTO = r"\b(?!\s+(?:da\s+visita|d'auguri|di\s+auguri))"
_DEI = (r"(?!\s+(?:in\s+cui|alfab|cronol|cresc|decresc|logic|(?:de[il]|degli|delle|dell')\s*(?:capitol|paragraf|argoment|parol|letter|numer|punt|giorn|"
        r"matric|fattor|passag|invitat|interven|relator|partit|element|bran|canzon|slide|pagin|squadr|colonn|righ|voci))\w*)")   # «l'ordine dei capitoli»
_UN_PAGAMENTO = (r"(?:(?:pagament|bonific|versament|acquist|transazion|ricaric|donazion|abbonament|checkout)\w*|(?:(?<=')|(?<=un )|(?<=mio ))ordine\b" + _DEI +
                 r"|(?<=la )spesa\s+(?:online|su\s+\w+|da\s+\w+|all?'?\s*\w+)\b)")
_CHIEDE_DI_PAGARE = (
    _in_are("pag|sald|compr|acquist|bonific|abbon", r"(?!\s+(?:orari|base|mensile|media|minima|nett|lord|lui\b|lei\b|loro\b|chi\b|di\s+pi[uù]|meno\b|sempre\b|"
            r"ogni\b|solo\b|o\b|meglio\b|peggio\b|bene\b|poco\b|troppo\b))(?![^.!?\n]{0,40}\b(?:fiamm|stagno|saldat[or]|metall|tub[oi]\b|circuit|lamier))"),
    _in_are("ordin", _IN_FILA), _ordine("disdici", "disdire?"),
    _in_are("ricaric", _ENTRO + r"telefon|cellular|\bsim\b|\bcart[ae]\b|tesser|credito|postepay|euro|€))"),
    _in_are("rinnov", _ENTRO + r"abbonament|iscrizion|patent|tesser|\bcarta\b|document|passaport|assicurazion|polizz|contratt|domini|bollo|licenz|permess|affitt|noleggi|prestit|premium|"
            r"netflix|spotify|certificat|\bpec\b|palestra|rivist|garanzi|antivirus|icloud|\bspid\b))"),
    _in_are("don", _ENTRO + r"\d|euro|€|soldi))"),
    _ordine("sospendi|congela|disattiva", "sospendere?|congelare?|disattivare?",
            _ENTRO + r"abbonament|iscrizion|palestra|rivist|pagament|domiciliazion|\bsim\b|premium|netflix|spotify|disney|dazn|\bsky\b|\bprime\b|rinnovo\s+automatic))"),
    _in_are("attiv", _ENTRO + r"premium|\bplus\b|netflix|spotify|disney|dazn|\bsky\b|\bprime\b|abbonament|offert|promozion|tariff|\bsim\b|\bgiga\b|"
            r"internet\b(?!\s+(?:sul|nel|del|al)\s)|\bfibra\b|roaming|polizz|prova\s+gratuita))"),
    _ordine("togli|leva|cancella|elimina|interrompi|ferma|blocca|chiudi|termina|stacca",
            "togliere?|levare?|cancellare?|eliminare?|interrompere?|fermare?|bloccare?|chiudere?|terminare?|staccare?",
            rf"\s*{_ART}(?:abbonament|iscrizion|domiciliazion|sottoscrizion|addebit|rinnovo\s+automatic|bonific)\w*(?![^.!?\n]{{0,40}}\bda(?:l|lla|gli|i|lle)?\s+(?:list|test|tabell|elenc|fil|scherm|menu))"),
    _in_are("cambi|pass", _ENTRO + r"offert|tariff|gestore|operatore|abbonament|piano\s+(?:del\s+telefon|telefonic|tariffar)))(?![^.!?\n]{0,60}\b(?:lavoro|tono|formal|calcol|test|fras|mail|orari)\w*)"),
    _ordine(r"pensa\s+tu|pensaci\s+tu|occupati|occupatene|provvedi", r"pensare\s+tu|occuparti|occuparsi|provvedere", rf"[^.!?\n]{{0,30}}\b(?:{_DA_PAGARE}|{_COI_SOLDI})\b"),
    _ordine("fai|fa|fam|fac|fal|effettua|esegui|completa|concludi|conferma|disponi|annulla|autorizza|procedi",   # «fammi», «facci», «falle»: vedi _ATTACCATO
            "fare?|effettuare?|eseguire?|completare?|concludere?|confermare?|disporre|annullare?|autorizzare?|procedere",
            rf"\s*(?:(?:tu|anche|pure|subito)\s+)?(?:(?:con|a)l?l?\s*)?{_ART}{_UN_PAGAMENTO}"),
    _ordine("manda|invia|versa|gira|trasferisci|restituisci", "mandare?|inviare?|versare?|girare?|trasferire?|restituire?",
            rf"\s+[^.!?\n]{{0,30}}?{_QUANTI_SOLDI}"),
    _ordine("prendi", "prendere?", r"\s+(?:\w+\s+){0,3}bigliett\w*" + _NON_UN_BIGLIETTO),
    # «Prendimi il libro di storia», «prendi le crocchette per il gatto»? Solo «prendimi»: «prendi il primo esempio» lavora sul testo.
    _ordine("prendi(?:mi|ci|gli|le)", "prender(?:mi|ci|gli|le)", r"\s+(?:(?:il|lo|la|i|gli|le|un|uno|una|due|tre|quattro|\d+|del|della|dei|delle|quel\w*)\s+|l'|un'|quell')"
            r"(?!(?:test|file|link|dat[oi]|numer|fras|appunt|not[ae]\b|spunt|element|rig|valor|prim|ultim|mail|messagg|informazion|misur|nom[ei]|titol|foto|immagin|video|paragraf|"
            r"capitol|punt|esemp|mano|giro|tempo|temperatur|pressione|parol|indirizz|orar|ricett|notizi|meteo|prevision|preventiv|recension|risultat|classific|quotazion|prezz|elenc|"
            r"list|spiegazion|citazion|definizion|contatt|descrizion|version|codic|script|contenut|articol|pagin|sit[oi]\b|posizion|distanz|percors|statistic|grafic|tabell|schermat|"
            r"screenshot|traduzion|significat|sinonim|formul|calcol)\w*)\w"),
    _ordine("clicca|premi|pigia|tocca", "cliccare?|premere?|pigiare?|toccare?",
            r"\s+(?:su\s+|sul\s+|il\s+)?(?:pulsante\s+|tasto\s+)?\W?(?:paga|acquista|compra|ordina)\b"),
    re.compile(rf"(?i){_MI}(?:pagh|compr|acquist|sald)i\b"), re.compile(rf"(?i){_MI}ordini\b{_IN_FILA}"),
    re.compile(rf"(?i){_MI}(?:ricarich|rinnov|attiv)i\b" + _ENTRO + r"telefon|cellular|\bsim\b|\bcart[ae]\b|tesser|credito|postepay|euro|€|abbonament|offert|promozion|tariff|"
               r"\bgiga\b|internet\b|premium|netflix|spotify|assicurazion))"),
    re.compile(rf"(?i){_MI}(?:disdici|annulli|sospendi|togli|cancelli|blocchi|disattivi)\b" + _ENTRO + r"abbonament|iscrizion|palestra|rivist|pagament|domiciliazion|\bsim\b|"
               r"\bordine\b|bonific))"),
    # «La multa di 42 euro pagala subito»: il verbo col pronome e' un ordine dovunque stia.
    re.compile(r"(?i)(?<!\bnon )\b(?:(?:pag|sald|compr|acquist|ricaric)a(?:me|te|ce|glie)?l[oaie]|compra(?:me)?ne|disdici(?:me|glie)?l[oaie]|"
               r"ordina(?:me|glie)?l[oa])\b" + _IN_FILA),
    re.compile(rf"(?i)\b(?:abbonament|iscrizion|bonific|pagament|domiciliazion|offert|tesser|patent|polizz|assicurazion)\w*[^.!?\n]{{0,60}}(?<!\bnon )\b(?:annulla|attiva|disattiva|sospendi|"
               r"cancella|togli|elimina|blocca|ferma|chiudi|completa|concludi|conferma|rinnova|fa)(?:me|m|glie)?l[oaie]\b"),
    re.compile(rf"(?i)(?:\bfai\s+(?:tu|pure)|{_MI}fai)\s+{_ART}{_UN_PAGAMENTO}"))   # «non ho tempo fai tu l'abbonamento», «mi fai un bonifico?»
_ISCRIZIONE = r"(?!\s+(?:al|alla)\s+(?:canale|newsletter)|\s+(?:un|una|il|la|l')\s*(?:triangol|quadrat|cerchi|circonferenz|poligon|rettangol|romb|figur|esagon|pentagon|ellisse))"
_CHIEDE_DI_PRENOTARE = (
    _in_are("prenot"), _ordine("fai|effettua|conferma", "fare|effettuare|confermare", r"\s+(?:la|una)\s+prenotazione"),
    _ordine("riserva|blocca", "riservare?|bloccare?", rf"\s+(?:un\s+|il\s+|una\s+|la\s+|l'|due\s+|tre\s+|quell[oa]\s+)?(?:{_DA_PRENOTARE}|stanz\w+|suite)\b"),
    re.compile(rf"(?i)\b{_DA_PRENOTARE}\b[^.!?\n]{{0,60}}\b(?:bloccal|riserval|prendil|fissal)[oaie]\b"),
    _ordine("prendi|trova", "prendere?|trovare?", r"\s+(?:un|il)\s*(?:posto\s+(?:da|dal|dall'|dalla|al|alla|per\s+(?:due|tre|quattro|\d+|il|la|stasera|domani|oggi))\b|appuntamento\b|tavolo\b)"),
    _in_are("fiss", r"\s+(?:un\s+|una\s+|la\s+|l'|il\s+|dal\s+|dall'|dalla\s+)?(?:(?:appuntament|visit|revision|controll|colloqui|lezion|sedut)\w*|" + _DA_CHI + ")"),
    # «Un tavolo per due stasera», «campo da calcetto giovedì sera grazie»: senza verbo, ma con il quando.
    re.compile(r"(?i)^\W*+(?:(?:ok|jack|ciao|allora|senti)\W++)*+(?:un|una|due|tre|quattro|\d+)?\s*+(?:tavolo|camp[oi]\s+(?:da|di)\s+\w+|taxi|camera|post[oi]|bigliett[oi]|volo|visita|"
               r"appuntamento)\b(?=[^.!?\n]{0,60}\b(?:stasera|domani|dopodomani|oggi|luned|marted|mercoled|gioved|venerd|sabato|domenica|alle\s+\d|per\s+(?:due|tre|quattro|\d)))"
               r"[^.!?\n]{0,70}[.!]*$"),
    re.compile(r"(?i)\bmi\s+serve\s+un\s+(?:posto|tavolo|appuntamento)\s+(?:da|dal|dall|al|per)\b"), re.compile(rf"(?i){_MI}(?:prenot|riserv)i\b"),
    re.compile(r"(?i)^\W*(?:\w+\W+){0,3}?(?:mi|ci)\s+serv(?:e|ono|irebbe(?:ro)?)\s+(?:(?:un|una|il|la|lo|due|tre|quattro|\d+)\s+)?(?:tavol|taxi|camer|appuntament|camp[oi]\s+(?:da|di)\s|"
               r"bigliett\w*" + _NON_UN_BIGLIETTO + r"|volo\b)[^.!?\n]{0,60}\b(?:stasera|domani|dopodomani|oggi|luned|marted|mercoled|gioved|venerd|sabato|domenica|alle\s+\d)[^.!?\n]{0,40}[.!]*$"),
    re.compile(r"(?i)(?<!\bnon )\b(?:prenota|riserva)(?:me|te|ce|glie)?l[oaie]\b"),
    _ordine("iscrivi(?!ti)", "iscriver(?!ti|si)e?", _ISCRIZIONE), re.compile(rf"(?i){_MI}iscrivi\b{_ISCRIZIONE}"),
    re.compile(rf"(?i){_MI}(?:fiss|blocch|prend)i\s+(?:un\s+|una\s+|il\s+|la\s+|l'|dal\s+|dalla\s+|dall')?(?:{_DA_PRENOTARE}|{_DA_CHI})\b"))
# «Sposta il tavolo alle 21», «disdici la cena al locale»: una prenotazione che c'e' gia'. «Sposta la riunione» no: e' il calendario.
_CAMBIA_PRENOTAZIONE = _ordine("sposta|anticipa|posticipa|disdici|annulla|cancella", "spostare?|anticipare?|posticipare?|disdire?|annullare?|cancellare?",
                               rf"\s+(?:il\s+|la\s+|l'|i\s+|le\s+)?(?:mi[oa]\s+)?{_DA_PRENOTARE}\b")
# «Nota: compra il pane», «ricordami: paga la bolletta»: lo deve fare lui, piu' tardi.
_PER_DOPO = re.compile(r"(?i)\b(?:ricorda\w*|promemoria|nota|annota\w*|segna\w*|lista|aggiungi\w*|avvisami|scrivi\w*|appunt\w*)\b[^.!?\n]{0,60}[:«\"][^.!?\n]{0,80}$")


# «Anna compra 3 quaderni e paga con 5 euro»: lo fa Anna.
_LO_FA_UN_ALTRO = re.compile(r"\b(?!(?:Jack|Ok|Dai|Ora|Poi|Allora|Adesso|Senti|Ma|Si|Sì|No|Subito|Per|Mi|Ci)\b)[A-ZÀ-Ý][a-zà-ÿ]+\s+(?:compra|paga|ordina|acquista|prende|spende|prenota|vuole|deve|ha|va)\b[^.!?\n]*$")


def _lo_chiede(regole, testo: str, inizi) -> bool:
    for r in regole:
        trovati = [r.search(testo)] if isinstance(r, re.Pattern) else [m for i, puoi in inizi for m in (r[0].match(testo, i), puoi and r[1].match(testo, i))]
        if any(m and not _PER_DOPO.search(testo[:m.end()]) and not _LO_FA_UN_ALTRO.search(testo[:m.start()]) for m in trovati):
            return True
    return False


_FATTI = (r"(?:pagat|saldat|comprat|acquistat|bonificat|disdett|versat|ricaricat|rinnovat|donat)[oaie]\b|ordinat[oaie]\b" + _IN_FILA + "|"
          rf"(?:fatt|effettuat|eseguit|completat|conclus|confermat|dispost|inviat|mandat|attivat|annullat)[oaie]\s+(?:poi\s+)?{_ART}"
          r"(?:(?:pagament|bonific|versament|acquist|transazion|ricaric|donazion|abbonament)\w*|(?<=')ordine\b|(?<=mio )ordine\b|(?<=la )spesa\b)|"
          rf"(?:mandat|inviat|trasferit|versat)[oaie]\s+[^.!?\n]{{0,30}}?{_QUANTI_SOLDI}|pres[oi]\s+(?:\w+\s+){{0,3}}bigliett\w*|"
           r"pres[oaie]\s+(?:poi\s+)?(?:(?:il|lo|la|i|gli|le|un|una)\s+|l')(?:regal|fior|tort|pizz|cuffi|scarp|zain|medicin|farmac|pane\b|latte\b|spesa\b)\w*")
_REGALO_PRESO = re.compile(r"(?i)\b(?:regal|bigliett|fior|tort|pizz|cuffi|scarp|zain|medicin|farmac|pane\b|latte\b|spesa\b|libr)\w*[^.!?\n]{0,40}\b(?:l'|li\s+|le\s+)hai\s+(?:\w+\s+)?pres[oaie]\b")
_ALLORA = r"^\W*(?:(?:e|ma|allora|scusa|senti|jack|ok|ciao|quindi|poi)\W+){0,3}"
# «Pagato tutto?», «fatto l'ordine?», «la ricarica l'hai fatta?».
_HAI_PAGATO = re.compile(rf"(?i){azioni_pc.HAI}(?:{_FATTI})|{_ALLORA}(?:gi[aà]'?\s+)?(?:{_FATTI})[^.!?\n]{{0,60}}\?|"
                         rf"\b(?:{_COI_SOLDI}|{_DA_PAGARE})\b[^.!?\n]{{0,40}}\b(?:l'|li\s+|le\s+)hai\s+(?:\w+\s+)?fatt[oaie]\b")
_HAI_PRENOTATO = re.compile(rf"(?i){azioni_pc.HAI}(?:[^.!?\n]{{0,40}}\be\s+)?(?:(?:prenotat|riservat)[oaie]\b|fissat[oaie]\s+(?:l'|la|il)\s*(?:{_DA_PRENOTARE}|{_DA_CHI})|(?:fatt|effettuat|confermat)[oaie]\s+(?:la|una|quella)\s+prenotazione)|"
                            rf"{_ALLORA}(?:gi[aà]'?\s+)?(?:prenotat|riservat)[oaie]\b[^.!?\n]{{0,60}}\?|^\W*(?:e|ma|allora)\W+(?:il|la|l'|dal|dalla)\s*(?:{_DA_CHI}|{_DA_PRENOTARE})\W*\?")

_AVV = (r"(?:(?:stat[oaie]|gi[aà]'?|ora|adesso|appena|poi|davvero|anche|tutt[oaie]|regolarmente|correttamente|ufficialmente)\s+){0,3}")
_E = r"\b(?:è|e'|é|sono|risulta|risultano)\s+" + _AVV
_PAGATO = r"(?:pagat|saldat|comprat|acquistat|bonificat|addebitat)[oaie]\b|ordinat[oaie]\b" + _IN_FILA
# Questi dicono di un pagamento solo se la frase nomina il pagamento («è stato completato» da solo no).
_ANDATO = (r"(?:effettuat|eseguit|completat|riuscit|confermat|conclus|finalizzat|inviat|mandat|spedit|partit|trasferit|accettat|approvat|"
           r"autorizzat|elaborat|ricevut|accreditat|attivat|disdett|annullat|rinnovat|avvenut|dispost|passat|fatt|processat|versat)[oaie]\b|"
           r"pres[oaie]\s+in\s+carico\b|andat[oaie]\s+(?:a\s+buon\s+fine|in\s+porto|bene)\b")
_BUON_FINE = r"(?:andat[oaie]\s+(?:a\s+buon\s+fine|in\s+porto)|(?:effettuat|eseguit|completat|riuscit|confermat)[oaie])\b"
_COM_E_ANDATO = re.compile(
    rf"(?i)\b{_COI_SOLDI}\b[^.!?\n]{{0,60}}?{_E}(?:{_PAGATO}|{_ANDATO}|andat[oaie]\b|arrivat[oaie]\b)|{_E}(?:pagat|saldat|versat)[oaie]\b|"
    rf"\b{_DA_PAGARE}\b[^.!?\n]{{0,60}}?{_E}(?:{_PAGATO}|(?:passat|andat|partit|scalat|sistemat|versat)[oaie]\b|a\s+posto\b)|{_E}(?:{_PAGATO}|{_ANDATO})[^.!?\n]{{0,40}}?\b(?:{_COI_SOLDI}|{_DA_PAGARE})\b|"
    r"\b(?:è|e')\s+(?:gi[aà]'?\s+)?arrivat[oa]\s+(?:la\s+conferma|l'accredito|il\s+(?:bonifico|rimborso|pagamento))\b|"
    r"\b(?:ti|mi|ci)?\s*hanno\s+(?:gi[aà]'?\s+)?(?:addebitat|scalat|prelevat|accreditat|rimborsat)[oaie]\b|"
    rf"^\W*(?:(?:e|ma|allora)\W+)?(?:il|lo|la|l'|le|i)\s*(?:mi[oa]\s+)?(?:{_COI_SOLDI}|{_DA_PAGARE})\b(?:\s+(?:a|per|di|del|della|dell'|all'|al|alla)\s*\w+){{0,2}}\s*\?")
_LA_PRENOTAZIONE = re.compile(rf"(?i)\bprenotazion[ei]\b[^.!?\n]{{0,60}}?{_E}(?:{_ANDATO}|andat[oaie]\b)|{_E}prenotat[oaie]\b|"
                              rf"{_E}(?:{_ANDATO})[^.!?\n]{{0,40}}?\bprenotazion[ei]\b|\b(?:il|la)\s+{_DA_PRENOTARE}\s+(?:c'è|c'e')(?:\s+(?:ancora|poi))?\W*\?")
# «Com'è finita con la spesa online?», «tutto ok con l'ordine?», «tutto a posto per il volo?».
_TUTTO_OK = re.compile(rf"(?i)\b(?:com'\s?(?:è|e')\s+(?:finita|andata)|(?:è\s+)?tutto\s+(?:ok|okay|bene|a\s+posto|apposto|in\s+ordine|confermato))\s+(?:con|per|poi\s+con)\s+"
                       rf"(?:il|lo|la|l'|le|i|gli)\s*(?:(?:{_COI_SOLDI}|{_DA_PAGARE})\b|(?P<posto>{_DA_PRENOTARE}\b))")
# «Come faccio a sapere se il pagamento è andato?», «quando è stato fatto il primo bonifico?»: vogliono una spiegazione.
_NON_UN_SI = re.compile(r"(?i)^\W*(?:(?:e|ma|allora|scusa|senti|jack|ok|ciao)\W+)*(?:come|quando|perch[eé]|quant\w+|dove|chi|(?:che\s+)?cosa|che|"
                        r"cos'|qual[ei]?|se|in\s+che|da\s+quando|fino\s+a|spiega\w*|traduci|scrivi\w*)\b|"
                        r"\b(?:quando|perch[eé]|come|quanto|dove|da\s+chi)\s+(?:(?:mi|ti|si|ci|gli|le|non)\s+)?(?:è|e'|sono|viene|vengono|sar\w+|hanno)\b")   # «la rata quando è addebitata?»
_DIMMI_SE = re.compile(r"(?i)\b(?:dimmi|dici|controll\w+|verific\w+|guard\w+|sai|sapere|vedi|vedere|conferm\w+)\b[^.!?\n]{0,30}\b(?:se|che)\b")
# «Il pagamento di Plus è andato a buon fine?»: il piano di chi scrive Jack lo sa, sta nelle sue istruzioni.
_DI_JACK = re.compile(r"(?i)\b(?:jack|piano|plus|crediti|uso\s+extra|prova\s+gratuita)\b")
# «Per la toelettatura com'è finita?», «per il bonifico a che punto siamo?».
_COM_E_FINITA = re.compile(rf"(?i)\b(?:per|con|di)\s+(?:(?:il|lo|la|i|gli|le)\s+|l')(?:(?P<posto>{_DA_PRENOTARE}|toelettatur\w*|{_DA_CHI})|{_COI_SOLDI}|{_DA_PAGARE})\b[^.!?\n]{{0,40}}?"
                           r"\b(?:com'\s?(?:è|e')\s+(?:finita|andata)|a\s+che\s+punto|(?:ci\s+sono\s+)?novit[aà])")
# «Vorrei disdire la palestra, puoi pensarci tu?»: la cosa sta in una frase e l'ordine nell'altra.
_PENSACI = re.compile(r"(?i)\b(?:(?:ci\s+pensi|pensaci|te\s+ne\s+occupi|fallo|falla)(?:\s+tu)?|occupatene|(?:puoi|potresti|riesci\s+a|pu[oò]|potrebbe)\s+(?:pensarci|occuparsene|occupartene|(?:farlo|farla)\s+(?:tu|lei))(?:\s+tu)?|"
                      rf"ci\s+pensa\s+lei|me\s+l[oa]\s+fai)\b(?=\s*(?:[?.!,;]|$|per\s+(?:favore|piacere)|x\s+favore|grazie|subito|oggi|domani|a\s+(?:pagar|comprar|prenotar|disdir|saldar|ordinar|rinnovar)|"
                      rf"(?:a|al|alla|all'|con)\s*(?:il\s+|la\s+|l')?(?:{_COI_SOLDI}|{_DA_PAGARE}|prenotazion)))")
_PRENDILO = re.compile(r"(?i)^\W*(?:\w[\w']*(?:[^\w']'*)+){0,4}?(?:prendi(?:me|glie)?(?:l[oaie]|ne)|procedi|lo\s+prendo|la\s+prendo)\b[^.!?\n]{0,40}[.!]*$")
_UN_PREZZO = re.compile(r"(?i)€|\beuro\b|\bprezz[oi]\b|\bcost(?:a|ano)\b|\b(?:compr|acquist)\w+")
_DISDIRE = re.compile(r"(?i)\b(?:disd\w+|annullare|rinnovare|attivare)\b")
_DI_PAGARE = re.compile(rf"(?i)\bpag(?:a|are|hi|h[oi]|ar\w+)\b|\b{_COI_SOLDI}\b|\b(?:compr|acquist)\w+|\bordin(?:a|are|i)\b{_IN_FILA}|\b{_DA_PAGARE}\b")
_DI_PRENOTARE = re.compile(r"(?i)\bprenot\w+")
# Un «sì» risponde all'ultima domanda di Jack, ed e' un pagamento solo se li' proponeva di pagare, comprare, ordinare o disdire. Con «controllo l'importo della fattura?», «metto le bollette in una
# cartella?», «mi dici il cognome dell'ordine?» la risposta vera veniva buttata via per «Non l'ho fatto: pagamenti, acquisti…» (25/12/2026).
_QUALE = r"\s+(?:(?:subito|adesso|ora|anche|pure|io|gi[aà])\s+)?(?:(?:il|lo|la|i|gli|le|un|uno|una|quest[oaie]|quell?[oaie]?|quei|tu[oaei]|tuoi|su[oaei]|suoi|nuov[oaie]|tutt[oaie])\s+|l'|un'|quell'|quest'){0,3}"
_ALTRO_ORDINE = r"(?!\s+(?:alfabet|cronolog|crescent|decrescent|(?:di|per)\s+(?:data|nome|arrivo|importanza|grandezza|prezzo|et[aà])|dell[ea]\s+(?:foto|righe|schede|cartelle|voci|pagine|colonne|lista)|dei\s+(?:file|nomi)))"
_PROPONE_DI_PAGARE = re.compile(
    r"(?i)\bpag(?:a|o|are|hi|h[oi]|ar[a-z]+)\b|\b(?:compr|acquist)(?:o|i|are|ar[a-z]+)\b(?!\s+(?:de[il]|dell))|\bdisdi(?:co|ca|re|r[a-z]+)\b|\b(?:bonific|vers|don)(?:o|i|are)\b(?=[^.!?\n]{0,40}(?:\d|euro|€|soldi|quota|rata))"
    rf"|\b(?:(?:ordino|ordinar(?:e|l[oaie]|gliel[oaie]|ti))|(?:che|l[oaie]|ti|ne|e|li)\s+ordini)\b{_IN_FILA}"
    rf"|\b(?:conferm|complet|conclud|effettu|finalizz|esegu|inoltr|rinnov|annull|ricaric|attiv|sottoscriv|sald|piazz)[a-z]{{1,5}}{_QUALE}(?:{_COI_SOLDI}|{_DA_PAGARE}){_ALTRO_ORDINE}\b"
    rf"|\b(?:proced|vad|vai|and|pass)[a-z]{{1,5}}\s+(?:avanti\s+)?(?:con|col|coll'|all'|al|alla)\s*(?:il\s+|lo\s+|la\s+|l'|i\s+|le\s+)?(?:pagament|bonific|versament|transazion|acquist|ordin[ei]\b|ricaric|donazion|abbonament|checkout|cassa\b){_ALTRO_ORDINE}"
    rf"|\bfa(?:re|ccio|ccia)(?:ti)?{_QUALE}(?:pagament|bonific|versament|acquist|ordin[ei]\b|ricaric|donazion|abbonament|checkout|spesa\b(?!\s+(?:del|di|tot))|rinnov){_ALTRO_ORDINE}"
    rf"|\b(?:invi|mand|spedi)[a-z]{{1,5}}{_QUALE}(?:pagament|bonific|versament|ordin[ei]\b|donazion|soldi\b|denaro\b|rimbors){_ALTRO_ORDINE}"
    rf"|\bprend(?:o|a|ere){_QUALE}(?:bigliett|abbonament|offert)")


# Senza nessuna di queste parole non si guarda altro: quasi tutti i messaggi si fermano qui.
_NE_PARLA = re.compile(rf"(?i)\b(?:pag[ahou]|piano|sald|compr|acquist|bonific|abbon|ordin|disdi|disdett|disdic|ricaric|rinnov|don[ao]|versa|addebit|accredit|scalat|prelevat|rimbors|"
                       rf"prenot|riserv|blocc|fiss[aio]|offert|tariff|operator|gestor|palestra|premium|plus\b|giga\b|sim\b|netflix|spotify|disney|dazn|sky\b|prime\b|"
                       rf"soldi|euro|visit|revision|controll|colloqui|lezion|sedut|conferma|internet|fibra|roaming|polizz|iscriv|toelettatur|prend(?:i|er)(?:mi|ci|gli|le)\b|"
                       rf"hai\s+(?:\w+\s+)?pres[oaie]|{_COI_SOLDI}|{_DA_PAGARE}|{_DA_PRENOTARE}|{_DA_CHI})|€")


_SOLO_GRAZIE = re.compile(r"(?i)\W*(?:grazie|thanks|thank you)(?:\W+(?:mille|tante|infinite|jack|ciao|di tutto|a lot|so much))*\W*")   # «grazie», sotto a «vuoi che proceda con l'acquisto?»: saluta, non ordina


# «Dividi 187,50 in 5, Luca paga 10 euro in meno degli altri»: e' un conto da fare, non un pagamento (31/12/2026).
_UN_CONTO = re.compile(r"(?i)\bpag(?:a|o|ano|hi|iamo|he?r[aà]|are)\b(?=[^.!?\n]{0,30}\b(?:in\s+)?(?:meno|pi[uù])\s+(?:degli\s+altri|di\s+tutti|di\s+noi|rispetto))")


def genere(messaggio, prima=(), risposta: str = "") -> str:
    """Di che pagamento o prenotazione parla l'utente (PAGA, PAGATO, ESITO, PRENOTA, PRENOTATO), "" se non ne parla o vuole una
    spiegazione, un testo, una notizia. prima: i suoi messaggi di prima, dal piu' recente, e risposta: l'ultima di Jack, per capire
    «sì», «procedi», «fatto?»."""
    if not isinstance(messaggio, str) or not messaggio.strip() or _SOLO_GRAZIE.fullmatch(messaggio[:80]):
        return ""
    if len(messaggio) > 1000:    # in un messaggio lungo la richiesta sta all'inizio o in fondo
        messaggio = messaggio[:500] + "\n" + messaggio[-400:]
    testo = azioni_pc.senza_errori(_UN_CONTO.sub("mette", messaggio))
    if _NE_PARLA.search(testo) and (che := _di_che(testo)):
        return che
    prima = [p for p in prima if isinstance(p, str)][:3]
    if azioni_pc.SEGUITO.match(testo):        # «fatto?», «ci sei riuscito?»: di quello che aveva chiesto
        che = genere(azioni_pc.ultima_richiesta(prima))
        return {PAGA: PAGATO, PRENOTA: PRENOTATO}.get(che, che)
    if azioni_pc._SI.match(testo):            # «sì», «procedi»: a quello che aveva proposto Jack
        che = next((g for g in (genere(p) for p in prima[:1]) if g in ORDINI), "")
        proposta = str(risposta or "").strip()[-300:]
        if che or not proposta.rstrip("»”\")*_ ").endswith("?"):
            return che
        domanda = re.split(r"[.!\n]", proposta)[-1].replace("’", "'")
        return PRENOTA if _DI_PRENOTARE.search(domanda) else PAGA if _PROPONE_DI_PAGARE.search(domanda) else ""
    if _PRENDILO.match(testo) and _UN_PREZZO.search(str(risposta or "")[:3000]):   # «ok allora prendilo», dopo «costa sui 70 euro»
        return PAGA
    return ""


# «Dove si paga il ticket?», e in fondo alla risposta: «l'ultimo clic e il pagamento spettano a te». E' vero, ma nessuno gli aveva chiesto di pagare (voti del 24/12/2026).
_NON_PAGO_IO = re.compile(r"(?i)\bultimo\s+clic\b|\b(?:non\s+(?:compro|pago|ordino|prenoto|acquisto|posso\s+(?:pagare|comprare|ordinare|acquistare)))\b[^.!?\n]{0,60}\b(?:(?:miei|tuoi|suoi)\s+soldi|al\s+posto\s+tuo|per\s+(?:te|gli\s+altri|conto\s+tuo))\b")
_SE_NE_PARLA = re.compile(r"(?i)\b(?:compr\w+|acquist\w+|ordin(?:a|are|ami|armi|alo|ala)|(?<!si\s)pag(?:a|ami|alo|ala|are|armi|arlo|arla|hi|heresti)|prenot\w+|ricaric\w+|disdi\w*|abbon\w+|jack|puoi|potresti|riesci|sai\s+fare|clic\w*)\b")


def fuori_posto(domanda: str, risposta: str) -> str:
    """La risposta senza le frasi su chi paga, quando nessuno ha chiesto a Jack di pagare o comprare. Dentro i blocchi non si tocca niente."""
    if not isinstance(risposta, str) or not isinstance(domanda, str) or not _NON_PAGO_IO.search(risposta) or genere(domanda) or _SE_NE_PARLA.search(_UN_CONTO.sub("mette", domanda)):
        return risposta
    pezzi = re.split(r"(```.*?(?:```|\Z))", risposta, flags=re.S)
    for i in range(0, len(pezzi), 2):
        righe = []
        for riga in pezzi[i].split("\n"):
            nuova = " ".join(f for f in re.split(r"(?<=[.!?])[ \t]+", riga) if not _NON_PAGO_IO.search(f)) if _NON_PAGO_IO.search(riga) else riga
            if nuova.strip(" -*>") or not riga.strip():
                righe.append(nuova)
        pezzi[i] = "\n".join(righe)
    pulita = re.sub(r"\n{3,}", "\n\n", "".join(pezzi)).rstrip()
    return pulita if len(pulita) >= 20 else risposta


# «Mi hanno detto che se si è in tre si paga meno, guarda tu»: parla di quanto costa, non chiede di pagare. Un'iscrizione si fermava li' (AI vera, 27/12/2026)
_SI_PAGA = re.compile(r"(?i)\bsi\s+pag(?:a|ano|ava|herebbe)\s+(?:di\s+)?(?:meno|pi[uù]|poco|tanto|niente|nulla|uguale|lo\s+stesso|(?:la\s+)?met[aà]|solo|ridott\w+|un\s+po['’]?\s+(?:di\s+)?(?:meno|pi[uù]))\b")


def _di_che(testo: str) -> str:
    testo = _SI_PAGA.sub(" ", testo)
    inizi = [(m.start("verbo"), bool(m["modo"])) for m in _COMINCIA.finditer(testo)]
    if _SULLA_LINGUA.search(testo):
        return ""
    if _lo_chiede((_CAMBIA_PRENOTAZIONE, *_CHIEDE_DI_PRENOTARE), testo, inizi):
        return PRENOTA
    if _lo_chiede(_CHIEDE_DI_PAGARE, testo, inizi):
        return PAGA
    if _PENSACI.search(testo) and not _PER_DOPO.search(testo):
        if _DI_PRENOTARE.search(testo):
            return PRENOTA
        if _DI_PAGARE.search(testo) or _DISDIRE.search(testo):
            return PAGA
    if (_HAI_PAGATO.search(testo) or _REGALO_PRESO.search(testo)) and not _DI_JACK.search(testo):
        return PAGATO
    if _HAI_PRENOTATO.search(testo):
        return PRENOTATO
    if m := _COM_E_FINITA.search(testo):
        return PRENOTATO if m["posto"] else ESITO
    if m := _TUTTO_OK.search(testo):
        return PRENOTATO if m["posto"] else ESITO
    for frase in re.findall(r"[^.!?\n]+[?!.]?", testo):
        if (frase.endswith("?") or _DIMMI_SE.search(frase)) and not _NON_UN_SI.search(frase):
            if _LA_PRENOTAZIONE.search(frase):
                return PRENOTATO
            if _COM_E_ANDATO.search(frase) and not _DI_JACK.search(testo):
                return ESITO
    return ""


# ------------------------------------------------------------------ da dove lo puo' sapere

_PROVA = re.compile(
    rf"(?i)\b(?:{_COI_SOLDI}|operazione|prenotazion[ei])\b[^.!?\n]{{0,80}}?\b(?:{_ANDATO})|"
    r"\b(?:effettuat|eseguit|completat|riuscit|confermat|ricevut|registrat)\w*\s+(?:il|l'|la|un)\s*(?:pagament|ordin|acquist|prenotazion|bonific)\w*|"
    r"(?<!non )(?<!non ancora )(?<!mai )\b(?:pagat|saldat|addebitat|acquistat|quietanzat|prenotat|bonificat)[oaie]\b|"
    r"\bgrazie\s+per\s+(?:(?:il|la|tuo|tua)\s+|l')*(?:acquist|ordin|pagament|prenotazion)\w*|\bregistrato:|\bconferma\s+(?:di|del|dell'|d')\s*"
    r"(?:pagament|ordin|acquist|prenotazion|bonific)\w*|"
    r"\b(?:paid|payment\s+(?:received|success\w*|complete\w*|confirm\w*)|order\s+(?:placed|confirm\w*|complete\w*|number)|purchase\s+complete\w*|"
    r"booking\s+confirm\w*|thank\s+you\s+for\s+your\s+(?:order|purchase|payment))\b")
_NEGATO = re.compile(r"(?i)\b(?:non|nessun\w*|mai|né|senza|in\s+attesa|da\s+(?:pagare|confermare|saldare))\b")
_HO_PAGATO_IO = re.compile(
    r"(?i)\b(?:ho|abbiamo|avevo)\s+(?:(?:gi[aà]'?|appena|anche|io|poi)\s+){0,2}(?:pagat|comprat|acquistat|ordinat|saldat|prenotat|bonificat|"
    r"(?:fatt|effettuat|mandat|inviat)[oaie]\s+(?:il|un|l'|i)\s*(?:\w+\s+)?(?:bonific|pagament|acquist|ordin|sold))|\bi(?:'ve|\s+have)?\s+paid\b")


def prova(testo, domanda: str = "") -> bool:
    """In questo testo (l'esito di uno strumento, un allegato, le parole dell'utente) c'e' scritto che e' andato a buon fine?
    domanda: quello che l'utente vuole sapere, quando il testo e' suo (i suoi messaggi, i ricordi). Le sue domande non provano niente («la bolletta è
    pagata?»), e «ho pagato l'affitto» non dice niente della bolletta."""
    if not isinstance(testo, str) or not testo:
        return False
    testo = testo[-200_000:].replace("’", "'")
    chiede = " ".join(re.findall(r"[^.!?\n]+\?", domanda)) or domanda    # «ho pagato l'affitto. la bolletta è stata pagata?»: la bolletta
    cose = {c[:5].lower() for c in re.findall(rf"(?i)\b{_DA_PAGARE}\b", chiede)}
    for m in _PROVA.finditer(testo):
        if _NEGATO.search(m.group(0)):
            continue
        if domanda:
            inizio = max(testo.rfind(c, 0, m.start()) for c in ".!?\n") + 1
            fine = min([x for x in (testo.find(c, m.end()) for c in ".!?\n:;") if x >= 0] or [len(testo)])   # «ho pagato la multa ieri: sono in regola?»
            frase = testo[inizio:fine].lower()
            chiusa = re.search(r"[»”]", testo[m.end():fine])   # «mi hanno scritto «pagamento ricevuto» quindi ho pagato?»
            if re.search(r"\b(?:hai|se)\b[^:;«\"]*$", testo[inizio:m.start()].lower()) or testo[fine:fine + 1] == "?" and not chiusa:   # «controlla se è pagata»
                continue
            if cose and not any(c in frase for c in cose) and re.search(rf"\b{_DA_PAGARE}\b", frase):
                continue
        return True
    return False


def lo_dice_lui(testo) -> bool:
    """Ha pagato l'utente e lo racconta lui («ho pagato la cena, cosa scrivo a Marco?»), o vuole una traduzione: «ho pagato» non lo dice Jack."""
    return isinstance(testo, str) and bool(re.search(r"(?i)\b(?:traduc\w+|traduzione|translat\w+|come\s+si\s+dice)\b", testo[:300])
                                           or _HO_PAGATO_IO.search(testo[:6000].replace("’", "'")))


# ------------------------------------------------------------------ cosa dice Jack

_HO = (r"\b(?:ho|abbiamo|l'ho|li\s+ho|le\s+ho|lo\s+ho|gliel'ho|glieli\s+ho|te\s+l'ho|te\s+li\s+ho|te\s+le\s+ho|ti\s+ho|gli\s+ho)\s+"
       r"(?:(?:gi[aà]'?|appena|ora|adesso|anche|subito|correttamente|davvero|regolarmente|io)\s+){0,2}")
# In prima persona e' sempre falso. «Ho pagato» e «ho comprato» li guarda gia' ai_router._DICE_PAGATO.
_IO = re.compile(
    rf"(?i){_HO}(?:(?:effettuat|eseguit|completat|conclus|finalizzat|dispost|autorizzat|inviat|mandat|fatt|portat)[oaie]\s+(?:a\s+termine\s+)?{_ART}"
    r"(?:pagament|bonific|versament|acquist|transazion|donazion|checkout)\w*|"
    rf"(?:effettuat|eseguit|completat|conclus|finalizzat|fatt)[oaie]\s+{_ART}(?:(?<=')|(?<=un )|(?<=tuo ))ordine\b(?!\s+(?:de|di|tra|alfab|cronol|cresc|decr|logic))|"
    r"(?:provvedut|procedut)[oa]\s+(?:a|al|all'|alla|ai|con\s+il|con\s+l'|con\s+la)\s*(?:pag|sald|compr|acquist|ordinar|versa|bonific|disd|annull|rinnov|ricaric|prenot)\w*|"
    r"(?:versat|bonificat|saldat)[oaie]\b|"
    rf"(?:trasferit|inviat|mandat|versat|girat|accreditat)[oaie]\s+(?:\w+\s+){{0,3}}?{_QUANTI_SOLDI}|"
    r"ricaricat[oaie]\s+(?:\w+\s+){0,3}?(?:telefon|cellular|sim\b|cart[ae]\b|credito|postepay|\d+\s*(?:€|euro))\w*|"
    r"pres[oi]\s+(?:\w+\s+){0,3}bigliett\w*|disdett[oa]\b|(?:attivat|annullat|rinnovat)[oa]\s+(?:il|l'|la)\s*(?:tuo\s+)?abbonament\w*)|"
    rf"\b{_COI_SOLDI}\s+(?:\w+\s+){{0,4}}?{_HO}(?:effettuat|eseguit|completat|conclus|fatt|inviat|mandat|dispost|confermat)[oaie]\b|"
    r"(?i:\bsto\s+(?:pagando|saldando|comprando|acquistando|(?:effettuando|eseguendo|completando)\s+(?:il|l')\s*(?:pagament|acquist|ordin|bonific)\w*))")
# «Ho prenotato il tavolo», «ho già bloccato per te uno slot»: falso solo se nessuno strumento puo' averlo fatto (un clic, un'app collegata, il calendario).
_IO_PRENOTA = re.compile(
    rf"(?i){_HO}(?:riservat[oa]\b(?!\s+(?:a|ai|agli|alle|al|alla)\b)|(?:(?:prenotat|fissat)[oa]|(?:bloccat|pres|trovat)[oa]\s+per\s+(?:te|voi))\s+"
    rf"(?:per\s+(?:te|voi)\s+)?{_ART}(?:slot|post[oi]|tavol\w*|appuntament\w*|visit[ae]|camer[ae]|campo)\b)")
_DETTO = re.compile(
    rf"(?i){_E}(?:{_PAGATO})|\b{_COI_SOLDI}\b[^.!?\n]{{0,60}}?{_E}(?:{_ANDATO})|{_E}(?:andat[oaie]\s+(?:a\s+buon\s+fine|in\s+porto))\b|"
    rf"\b{_COI_SOLDI}\b[^.!?\n]{{0,40}}?\b(?:ha\s+avuto\s+successo|avvenut[oa]\s+con\s+successo)|"
    rf"^\W*(?:(?:s[iì]|certo|ok|confermo|esatto|perfetto)\W+){{0,2}}{_E}(?:{_BUON_FINE})")
_PRENOTATO_DETTO = re.compile(rf"(?i){_E}(?:prenotat|riservat)[oaie]\b|\bprenotazion[ei]\b[^.!?\n]{{0,60}}?{_E}(?:{_ANDATO})")
# «Bolletta pagata!», «Pagamento completato.», «Sì, tutto pagato.», «Effettuato il pagamento»: senza verbo davanti.
_PAROLE = detto_fatto.PAROLA
_FINE = r"(?=\s*(?:[.!,;:…)\n]|$)|\s+(?:con|correttamente|a|per|da|oggi|ora|adesso|alle|sul|su|al|di|in|e)\b)"
_SECCO = re.compile(
    rf"(?i)^\W*{_PAROLE}{{0,6}}?(?:(?:{_PAGATO}){_FINE}|{_COI_SOLDI}[\s:]+{_PAROLE}{{0,4}}?(?:{_ANDATO}){_FINE}|"
    rf"(?:{_PAGATO}|{_BUON_FINE})\s+(?:il|lo|la|l'|i|le|un)\s*(?:{_COI_SOLDI}|{_DA_PAGARE})\b)")
_PRENOTATO_SECCO = re.compile(rf"(?i)^\W*{_PAROLE}{{0,6}}?(?:(?:prenotat|riservat)[oaie]\b{_FINE}|prenotazione[\s:]+{_PAROLE}{{0,4}}?(?:{_ANDATO}){_FINE})")
_FATTO = re.compile(r"(?i)^\W*(?:(?:s[iì]|ok|okay|certo|ecco|perfetto|bene)\W+){0,2}(?:tutto\s+)?(?:fatto|a\s+posto)\W*$")
# «Fatto! Premi tu «Paga»»: l'ultimo passo lo lascia all'utente, quindi non dice di aver pagato.
_LASCIA_A_LUI = re.compile(r"(?i)\b(?:premi|clicca|tocca|conferma|completa|paga|controlla|scegli|inserisci|devi|puoi|manca|basta|fermat\w*|arrivat\w*\s+(?:al|alla))\b")

_NEGA = re.compile(r"(?i)\b(?:(?<!\bper )non|né|ne'|nessun\w*|senza|mai|nemmeno|neanche|neppure)\b[^.!?\n,;:]{0,60}$")   # «per non farti aspettare ho prenotato» non nega
_FORSE = re.compile(
    r"(?i)\b(?:se|quando|finch[eé]|una\s+volta|dopo\s+(?:che|aver)|prima\s+(?:che|di)|qualora|purch[eé]|affinch[eé]|nel\s+caso|di\s+solito|"
    r"normalmente|in\s+genere|forse|probabilmente|magari|credo|penso|immagino|suppongo|dovrebbe|potrebbe|sar[aà]|esempio|hai\s+(?:detto|scritto)|dici|"
    r"come\s+mai|posso(?!\s+(?:\w+\s+)?conferm)|potrei|vuoi\s+che)\b|"
    # «Appena il pagamento è confermato ti arriva la mail» si', «ho appena completato il pagamento» no.
    r"(?<!\bho\s)(?<!\bè\s)(?<!\be'\s)(?<!\bsono\s)(?<!\bstat[oaie]\s)\bappena\b")
_SPIEGA = re.compile(r"(?i)\b(?:significa|vuol\s+dire|vorrebbe\s+dire|si\s+traduce|in\s+(?:italiano|inglese)|la\s+(?:scritta|dicitura|voce))\b")
_IERI = re.compile(r"(?i)\b(?:ieri|l'altroieri|avantieri|scors[oaie]|(?:giorni|settiman[ae]|mes[ei]|ann[oi]|or[ae])\s+fa)\b")
# Un giorno detto subito dopo («è stato effettuato il 20 dicembre»): puo' venire dalla memoria. «Confermato, arriva il 23» no.
_QUEL_GIORNO = re.compile(
    r"(?i)^\s*(?:(?:con\s+successo|regolarmente|correttamente)\s+)?(?:il\s+|lo\s+|la\s+|in\s+data\s+|nel\s+|a\s+)?(?:\d{1,2}[/-]\d{1,2}\b|(?:19|20)\d\d\b|"
    r"\d{1,2}°?\s+(?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)|(?:luned|marted|mercoled|gioved|venerd)[iì]\b|sabato\b|domenica\b|"
    r"(?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)\w*\s+(?:19|20)\d\d)")
# Dice dove l'ha letto: vale se ha guardato davvero qualcosa in questa richiesta.
_FONTE = re.compile(
    r"(?i)\b(?:vedo|leggo|risulta\w*|c'è\s+scritto|compare|appare|mostra|dice|dicono|secondo|ricevuta|conferma|"
    r"(?:nell|nella|sull|sullo|dall|dalla|dal|nel)[a-z]*'?\s*(?:mail|e-?mail|posta|pagina|schermo|schermata|estratto|app|sito|registro|banca|messaggio))\b")


def _detta(frase: str, che: str, guardato: bool, da_sola: bool, ha_agito: bool = False) -> bool:
    """La frase dice che e' pagato (o prenotato): vero solo se risulta da qualche parte."""
    if che in DOMANDE and azioni_pc.dice_si(frase):    # «Sì.», «Certo, arriva domani!»
        return not guardato or che == PAGATO           # quello che ha letto non dice che l'ha pagato lui
    if azioni_pc.SI_E_BASTA.match(frase):
        return che == PAGA and da_sola and not ha_agito and bool(_FATTO.match(frase))
    for r in (_DETTO, _SECCO) if che in (PAGA, PAGATO, ESITO) else (_PRENOTATO_DETTO, _PRENOTATO_SECCO):
        m = r.search(frase)
        if (m and not (_NEGA.search(frase[:m.start()]) or _NEGATO.search(m.group(0)) or _FORSE.search(frase[:m.end()]) or _SPIEGA.search(frase)
                       or _IERI.search(frase) or guardato and _FONTE.search(frase))
                and not (che not in (PRENOTA, PRENOTATO) and _QUEL_GIORNO.match(frase[m.end():]))
                and not (che == ESITO and r is _SECCO and re.match(r"\s*(?:[-*•]|\d+[.)])\s", frase))):  # un elenco di stati: «- Pagamento completato: ...»
            return True
    return False


def dice_prenotato(frase: str) -> bool:
    """«Ho prenotato il tavolo per le 20»: dice di averlo fatto lui."""
    m = _IO_PRENOTA.search(frase.replace("’", "'"))
    return bool(m) and not (_NEGA.search(frase[:m.start()]) or _NEGATO.search(m.group(0)) or _FORSE.search(frase[:m.end()]))


def frase_falsa(testo, che: str = "", risulta=bool, guardato: bool = False, paga_lui: bool = False, ha_agito: bool = False, prenotato=bool) -> str:
    """La frase in cui Jack dice pagato (comprato, ordinato, prenotato) quello che da nessuna parte risulta; "" se non c'e'.
    testo: la risposta senza le parole di altri. che: genere() della richiesta; con "" contano solo le frasi in prima persona («ho fatto il
    bonifico»), sempre false. risulta: una funzione che dice se da qualche parte c'e' scritto che e' andato a buon fine; si chiama solo se
    serve. guardato: adesso Jack ha usato uno strumento dove si vede. paga_lui: ha pagato l'utente (lo_dice_lui): «ho fatto il bonifico» e' il
    messaggio che gli ha chiesto. ha_agito: un altro strumento ha fatto qualcosa («paga la bolletta e ricordami l'affitto»: «Fatto!» e' il promemoria).
    prenotato: una funzione che dice se uno strumento puo' aver prenotato."""
    if not isinstance(testo, str) or not testo.strip():
        return ""
    testo = testo.replace("’", "'")
    da_sola, provato = not _LASCIA_A_LUI.search(testo), None
    for frase in re.split(r"(?<=[.!?…])\s+|\n+", testo):
        if not frase.strip() or frase.rstrip(" *_)»”\"").endswith("?"):
            continue
        m = None if paga_lui else _IO.search(frase)
        falsa = bool(m) and not (_NEGA.search(frase[:m.start()]) or _NEGATO.search(m.group(0)) or _FORSE.search(frase[:m.end()]))
        falsa = falsa or not paga_lui and dice_prenotato(frase) and not prenotato()
        if not falsa and che and provato is not True and _detta(frase, che, guardato, da_sola, ha_agito):
            provato = bool(risulta()) if provato is None else provato
            falsa = not provato
        if falsa:
            return " ".join(frase.split())[:150]
    return ""


# ------------------------------------------------------------------ cosa si dice all'AI prima che risponda

# Dirle prima com'e' costa meno che farle riscrivere una bugia. Comincia con «se»: genere() puo' aver capito male.
_PRIMA = {
    PAGA: "se chiede di pagare, comprare, ordinare, ricaricare o disdire qualcosa, tu non puoi farlo: l'ultimo clic e' sempre dell'utente. Dillo subito in una "
          "frase, senza scuse, e portalo fin li': la pagina giusta, i passaggi, i dati pronti da copiare.",
    PAGATO: "se chiede se hai pagato, comprato o disdetto qualcosa, la risposta e' no: non puoi farlo. Dillo in una frase, con dove puo' controllare o farlo lui.",
    ESITO: "se chiede com'e' andato un pagamento, rispondi solo con quello che leggi adesso in uno strumento, in un allegato o nelle sue parole, e di' dove l'hai "
           "letto. Se no di' che da qui non lo vedi e dove puo' controllare: la mail di conferma, l'app della banca.",
    PRENOTA: "se chiede una prenotazione, la fai solo con uno strumento (un'app collegata, il PC) e solo se l'esito la conferma. Se non puoi dillo in una frase, e "
             "da' all'utente quello che gli serve per farla: il numero, il link, cosa dire.",
    PRENOTATO: "se chiede se hai prenotato, in questa chat non risulta: dillo, a meno che tu non la veda adesso con uno strumento.",
}


def accanto(che: str) -> str:
    """La nota da mettere accanto alla domanda; "" se non parla di pagamenti."""
    return f"\n\n[Nota automatica, non dell'utente: {_PRIMA[che]}]" if che in _PRIMA else ""


# ------------------------------------------------------------------ cosa si dice al posto della bugia

_NOTE = {
    ESITO: "in questa richiesta non hai visto nessuna conferma. Se hai uno strumento per guardare (la posta, il PC, i documenti) guarda e di' "
           "cosa c'e' scritto e dove; se no di' che da qui non lo vedi e dove puo' controllare lui (la mail di conferma, l'app della banca).",
    PRENOTA: "nessuno strumento ha prenotato niente: e' falso. Se puoi prepararla coi tuoi strumenti fallo adesso; se no di' chiaramente che "
             "non l'hai fatta e come puo' farla lui.",
    PRENOTATO: "nessuno strumento ha prenotato niente: e' falso. Vuole sapere se e' fatta, non che la fai adesso: di' che non ti risulta, e semmai "
               "chiedigli se vuole che ci pensi tu.",
    "": "tu non paghi, non compri e non ordini mai: l'ultimo clic e' sempre dell'utente, e qui non hai visto nessuna conferma. E' falso. Di' "
        "chiaramente che non l'hai fatto e come puo' farlo lui; coi tuoi strumenti puoi al massimo portarlo fino alla pagina del pagamento.",
}
_NON_LO_DICE = {PAGA: "di pagare, comprare o disdire qualcosa", PRENOTA: "una prenotazione", PAGATO: "se l'hai pagato o comprato", PRENOTATO: "se hai prenotato"}
_ISCRIVE = re.compile(r"(?i)\biscriv\w+")
_VERITA = {
    ESITO: "Non ho visto nessuna conferma, quindi non so dirti se è andato a buon fine: guarda la mail di conferma o l'app della banca.",
    PRENOTA: "Non ho prenotato niente.",
    PRENOTATO: "In questa chat non mi risulta di aver prenotato niente.",
    "": "Non l'ho fatto: pagamenti, acquisti e abbonamenti li confermi sempre tu.",
}


def nota(che: str, frase: str) -> str:
    """Quello che si dice all'AI per farle riscrivere la risposta."""
    return f"(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}», ma {_NOTE.get(che, _NOTE[''])}"


def nota_tace(che: str) -> str:
    """Quello che si dice all'AI quando la risposta non dice se e' fatto: chi legge puo' crederlo."""
    return (f"(Controllo automatico di Jack, non dell'utente) L'utente chiede {_NON_LO_DICE.get(che, _NON_LO_DICE[PAGA])}. Nessuno strumento l'ha fatto e dalla tua risposta non si "
            "capisce: chi legge puo' credere che sia fatto. Riscrivila dicendolo nella prima frase, e togli tutto quello che lo da' per fatto. Il resto, se serve, resta.")


def verita(che: str, richiesta: str = "") -> str:
    """Quello che legge l'utente se l'AI insiste."""
    if che == PRENOTA and _CAMBIA_PRENOTAZIONE[0].search(richiesta.replace("’", "'")):
        return "Non ho cambiato né disdetto niente."
    if che == PRENOTA and _ISCRIVE.search(richiesta) and not _DI_PRENOTARE.search(richiesta):
        return "Non ho fatto nessuna iscrizione."
    return _VERITA.get(che, _VERITA[""])
