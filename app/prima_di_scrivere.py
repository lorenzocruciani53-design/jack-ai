"""Prima di scrivere a qualcuno su WhatsApp: la condizione messa dall'utente si guarda davvero, e «a chi ha messaggi non letti» vuol dire solo a loro.

Nelle prove della notte del 25/12/2026 «se Mamma mi ha chiesto se ho mangiato rispondile «si'», se no non scriverle niente» partiva subito, senza leggere la chat (l'ultimo messaggio parlava di una riunione);
«rispondi a tutte le chat che hanno messaggi non letti» ha scritto anche a chi non ne aveva; e un messaggio ricontrollato dal codice, e visto nella chat, era raccontato all'utente come «non ho potuto verificarlo».
Qui niente AI: si legge quello che c'e' nella finestra."""
import re

from . import whatsapp_vista

_I = re.IGNORECASE
_HA = r"(?:(?:m['i’]|ci|gli|le)\s?)?(?:ha|hanno|aveva|avevano)\s+(?:(?:gi[aà]|ancora|mai|appena|poi)\s+){0,2}"
# «Se Mamma mi ha chiesto…», «controlla se Luca ha risposto e…», «if mom asked…». «Chiedile se ha mangiato» no: li' «se» e' dentro al messaggio.
_SE = re.compile(
    r"(?:^|[.!?;:,\n]|\b(?:e|ed|ma|poi|solo|soltanto|guarda|controlla|vedi|leggi|verifica|and|but|then|only|check|look|see|y|pero|solo|mira|comprueba|et|mais|regarde|vérifie|und|aber|nur|schau|prüfe|e|mas|só|olha|veja|verifica)\s)\s{0,3}"
    r"(?:se\s[^.!?;\n]{0,60}?\b" + _HA + r"(?:chiest|scritt|rispost|dett|mandat|inviat|cercat|propost|invitat|confermat|accettat|lett|visualizzat)\w{0,3}"
    r"|if\s[^.!?;\n]{0,60}?\b(?:(?:has|have|had)(?:n['’]t| not)?\s(?:already\s|just\s|ever\s)?)?(?:asked|wrote|written|replied|answered|texted|sent|said|confirmed|invited|read|didn['’]t (?:ask|write|reply|answer|text|send|say|confirm))\b"
    r"|si\s[^.!?;\n]{0,60}?\b(?:(?:me|nos) (?:ha |han |)(?:preguntad|pregunt|escrit|escrib|respond|contest|mandad|dich|dij)\w{0,4}|(?:m['’]a|m['’]ont|a|ont) (?:déjà |pas )?(?:demandé|écrit|répondu|envoyé|dit))"
    r"|(?:wenn|falls)\s[^.!?;\n]{0,60}?\b(?:gefragt|geschrieben|geantwortet|geschickt|gesagt)\b"
    r"|se\s[^.!?;\n]{0,60}?\b(?:perguntou|escreveu|respondeu|mandou|disse)\b)", _I)
# «Scrivi a Marta se non mi ha ancora risposto»: niente virgola, ma si capisce lo stesso.
_SE_ANCORA = re.compile(r"\bse non (?:mi|ci) ha(?:nno)? (?:ancora|mai|gi[aà]) (?:rispost|scritt|chiest|dett|mandat|inviat|confermat)\w|\bif (?:he|she|they) (?:didn['’]t|hasn['’]t|haven['’]t)\b", _I)
# «Se e' online scrivile, se no chiamala». «Porta le chiavi, altrimenti restiamo fuori» no: da solo «altrimenti» e' una parola del messaggio (25/12/2026: non partiva mai).
_SE_NO = re.compile(r"\b(?:se no|sen+[oò]|altrimenti|in caso contrario|otherwise|if not|si no|sinon|sonst|wenn nicht|sen[aã]o|caso contr[aá]rio)\b", _I)
_UN_SE = re.compile(r"(?:^|[.!?;:,\n]|\b(?:e|ed|ma|poi|solo|soltanto|guarda|controlla|vedi|and|but|then|only|check|y|pero|et|mais|und|aber|mas|só)\s)\s{0,3}(?:se|if|si|wenn|falls)\s(?!no\b|not\b)", _I)
_COSE = r"(?:messagg\w{0,3}|chat|conversazion[ei]|notific\w{1,2})"
# Coi messaggi, le chat: «non ho ancora letto la mail del notaio» e «un libro da leggere» sono cose da dire a qualcuno, e quel messaggio non partiva mai.
_NON_LETTI = re.compile(
    rf"\b{_COSE}\b[^.!?;\n]{{0,40}}?\b(?:non (?:ancora )?(?:ho (?:ancora )?)?lett[oaie]|non ho (?:ancora )?(?:letto|aperto|visto)|da leggere)\b|\b(?:i|ai|dei|coi|gli|agli) non letti\b|"
    r"\bmi ha(?:nno)? scritto e non ho (?:ancora )?(?:letto|aperto|visto|risposto)\b|\bunread (?:messages?|chats?|texts?|conversations?|ones)\b|\b(?:messages?|chats?|texts?|conversations?)\b[^.!?;\n]{0,30}?\bunread\b|"
    r"\b(?:mensajes|chats|conversaciones)\b[^.!?;\n]{0,30}?\bno le[ií]d[oa]s\b|\b(?:messages|chats|conversations|discussions)\b[^.!?;\n]{0,30}?\bnon lue?s\b|\bungelesen\w{0,2} (?:nachrichten|chats?)\b|"
    r"\b(?:mensagens|conversas|chats)\b[^.!?;\n]{0,30}?\bn[aã]o lid[oa]s\b", _I)
_SCRIVE_A = re.compile(r"\b(?:scriv|mand|invi|rispond|inoltr|digli|dille|dirgli|dirle|avvis|chied|text|tell|write|send|reply|answer|ask|escrib|dile|envia|envía|écri|envo|répond|schreib|antwort|escrev|respond)\w{0,10}\b|\bdi['’]\s", _I)


def _chiesto(stato: dict) -> str:
    t = stato.get("richiesta_intera") or stato.get("chiesto") or stato.get("user_message")   # la condizione puo' stare in un'altra tappa (tappe.py)
    return t if isinstance(t, str) else ""


def _lo_legge_lui(t: str, da: int, a: int, messaggio) -> bool:
    """«Manda a Giulia: se il corriere ha mandato il pacco avvisami»: quel «se» lo legge Giulia, non e' un ordine per Jack. Viene dopo «manda a …» e «:», «che» o le virgolette, e sono le parole mandate."""
    verbo = _SCRIVE_A.search(t, 0, da + 1)
    if not messaggio or not verbo or not re.search(r"(?i)[:«\"“]|\b(?:che|that|que|dass)\b", t[verbo.end():da + 2]):
        return False
    parole = {p[:5] for p in whatsapp_vista._piano(re.split(r"[.!?;\n]", t[a:a + 90])[0]).split() if len(p) > 3} | {p[:5] for p in whatsapp_vista._piano(t[da:a]).split() if len(p) > 3}
    sue = {p[:5] for p in whatsapp_vista._piano(str(messaggio)).split()}
    return bool(parole) and len(parole & sue) >= 0.6 * len(parole)


def condizione(chiesto, messaggio="") -> str:
    """La condizione su quello che l'altra persona ha scritto, con le parole dell'utente. "" = non ne ha messe. «messaggio»: quello che sta per partire, dove un «se» non e' una condizione."""
    t = " ".join(str(chiesto or "").split())[:3000]
    trovate = [m.span() for come in (_SE, _SE_ANCORA) for m in come.finditer(t)]
    for no in _SE_NO.finditer(t):
        if prima := [m.span() for m in _UN_SE.finditer(t, 0, no.start())]:
            trovate.append(prima[-1])
    for da, a in trovate:
        if not _lo_legge_lui(t, da, a, messaggio):
            return re.sub(r"^\W+|^(?:e|ed|ma|poi)\s+", "", t[da:a + 60]).strip()[:120]
    return ""


def solo_non_letti(chiesto, messaggio="") -> bool:
    t = " ".join(str(chiesto or "").split())[:3000]
    return any(not _lo_legge_lui(t, m.start(), m.end(), messaggio) for m in _NON_LETTI.finditer(t))


def segna(stato: dict, testo) -> None:
    """Le chat viste in questa richiesta: quali avevano messaggi non letti (aprendole diventano lette) e quali ha visto l'AI. Costa solo quando serve."""
    chiesto = _chiesto(stato)
    if not (solo_non_letti(chiesto) or condizione(chiesto)) or not (v := whatsapp_vista.vista(testo)):
        return
    for c in v.chat:
        k = whatsapp_vista._piano(c.nome)
        if c.non_letti:
            stato.setdefault("wa_non_letti", {})[k] = c.nome
        else:
            stato.setdefault("wa_letti", set()).add(k)
    if not stato.get("wa_da_solo"):   # i passi di pc_messaggio l'AI non li vede
        stato.setdefault("wa_viste", set()).update(whatsapp_vista._piano(x) for x in [v.aperta, *(c.nome for c in v.chat)] if x)


def gia_guardata(stato: dict, nome) -> bool:
    return whatsapp_vista._piano(nome) in (stato.get("wa_viste") or ())


def fermo(stato: dict, nome: str, finestra: str, guardata: bool, messaggio: str = "") -> str:
    """Con la chat aperta, un attimo prima di scrivere: perche' non si manda (ancora). "" = si puo'."""
    chiesto, k = _chiesto(stato), whatsapp_vista._piano(nome)
    detta = f" {whatsapp_vista._piano(chiesto)} "
    non_letti = stato.get("wa_non_letti") or {}
    if solo_non_letti(chiesto, messaggio) and k not in non_letti and k in (stato.get("wa_letti") or ()) and not (k and f" {k.split()[0]} " in detta):
        chi = ", ".join(non_letti.values())
        return (f"NON MANDATO: «{nome}» non ha messaggi non letti, e l'utente vuole scrivere solo a chi ne ha" + (f" ({chi})" if chi else "") + ". A «" + nome + "» non scrivere: passa agli altri, e alla fine "
                "di' a chi hai scritto davvero.")
    if (c := condizione(chiesto, messaggio)) and not guardata and k not in (stato.get("wa_condizione") or ()):
        stato["wa_condizione"] = {*(stato.get("wa_condizione") or ()), k}   # una volta per persona: poi decide l'AI, e l'utente con la conferma
        return (f"NON ANCORA MANDATO: l'utente ha messo una condizione («{c}…») e nessuno ha ancora guardato la chat. Adesso «{nome}» e' aperta: leggi qui sotto che cosa c'e' scritto. Se la condizione e' "
                "vera richiama pc_messaggio uguale; se e' falsa NON mandare niente, e di' all'utente che cosa hai letto e che non hai scritto.\n" + str(finestra))
    return ""


def a_mano(stato: dict, messaggio, finestra) -> str:
    """Lo stesso, quando l'AI apre la chat e scrive da se' invece di usare pc_messaggio: la chat l'ha gia' davanti, resta «solo a chi ha messaggi non letti»."""
    v = whatsapp_vista.vista(finestra)
    return fermo(stato, v.aperta, "", True, str(messaggio or "")) if v and v.aperta else ""


_TUTTI = re.compile(r"\b(?:tutt[eiao]|ognun[oa]|ciascun[oa]|ogni|entramb[ei]|all|every(?:one|body)?|each|both|tod[oa]s|cada|ambos|tous|toutes|chaque|alle[nr]?|jede[rnms]?|beiden?)\b", _I)
_E_A = re.compile(r"\b(?:a|ad|al|alla|to|an|à)\s{1,3}(?:[^\W\d_][\w'’.-]{0,24}\s{1,3}){1,3}(?:e|ed|and|y|et|und)\s{1,3}(?:(?:a|ad|al|alla|to|an|à)\s{1,3})?(?-i:[A-ZÀ-Ý])|\b(?:a|ad|to|an|à)\s{1,3}[^\W\d_][\w'’.-]{0,24},\s", _I)
_GLI_ALTRI = re.compile(r"\bmanca\w{0,3}\b|\baltr[aoie]\b|\bpassa(?:re)?\b|\banche\b|\bsolo un[ao]?\b|\buna delle\b|\buno dei\b|\bnon (?:è|e') l['’]unic[ao]\b", _I)
_GIA_ANDATO = re.compile(r"\bgi[aà]\s{1,3}(?:stat[oa]\s{1,3})?(?:inviat|mandat|scritt|rispost)[oae]\b", _I)


def a_piu_d_uno(chiesto, messaggio="") -> bool:
    """«Rispondi a tutte le chat…», «scrivi a Marta e a Ugo…»: questo messaggio e' uno di tanti. Quello che viene dopo i due punti o le virgolette lo legge l'altro («dille: ciao a tutti»)."""
    t = re.sub(r"«[^»]*»|\"[^\"]*\"|“[^”]*”", " § ", " ".join(str(chiesto or "").split())[:3000])
    if messaggio:
        t = t.replace(str(messaggio), " § ")
    t = re.split(r":|\b(?:che|that|que|dass)\b", t)[0]
    return bool(_TUTTI.search(t) or _E_A.search(t))


def dubbio_vero(stato: dict, dubbio: str, messaggio="") -> str:
    """Il parere dell'AI prima dell'invio, senza due abbagli visti nelle prove (25/12/2026): «manca la chat di Ugo» quando i messaggi sono tanti e questo e' il primo, e «l'hai gia' mandato» quando non e' partito niente
    (lo stesso messaggio gia' nella chat lo trova il codice, prima). Con quelli Jack saltava una persona, e raccontava di averle scritto."""
    chiesto = _chiesto(stato)
    if _GIA_ANDATO.search(dubbio) and not condizione(chiesto, messaggio) or a_piu_d_uno(chiesto, messaggio) and _GLI_ALTRI.search(dubbio):
        return ""
    return dubbio


_TESTA = re.compile(r"\AMESSAGGIO MANDATO \(l'utente l'aveva confermato\)\. Ora controlla [^\n]{0,900}\n(?:ATTENZIONE: [^\n]{0,400}\n)?")


def visto(esito: str, nome: str, adesso: str = "") -> str:
    """Il messaggio nella chat si vede: all'AI si dice cosi', e non «controlla» (rispondeva «non ho potuto verificare» con la ricevuta verde accanto)."""
    m = _TESTA.match(str(esito))
    if not m:
        return esito
    return (f"MESSAGGIO MANDATO a «{nome}» (l'utente l'aveva confermato), e nella chat si vede: controllato adesso. Di' all'utente che e' partito, in una frase. Non ricontrollare, e non dire che non hai "
            "potuto verificarlo.\n" + (adesso or esito[m.end():]))
