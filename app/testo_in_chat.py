"""Il lavoro sui testi fatto qui, nella chat (22/12/2026).

I controlli sulla verita' (ai_router: «ho creato», «ho modificato», «Fatto!» senza uno strumento dietro) servono a non far
mentire Jack su quello che succede FUORI dalla chat: una mail mandata, un file, un promemoria. Ma «rendi piu' formale
questa mail» si fa scrivendo la mail nella risposta: li' «Ho modificato la mail cosi': ...» e' vero, e il testo e' sotto gli
occhi dell'utente. Prima il controllo lo prendeva per una bugia, rimandava Jack indietro due volte e al posto della mail
riscritta arrivava «Non l'ho fatto: non sono riuscito a farlo partire».

Lo stesso per le parole DENTRO il testo scritto per l'utente: in una mail da riscrivere («ti ho mandato il file ieri»), in un
racconto («ho chiuso la porta») o in una traduzione («ti chiamo domani») non e' Jack che racconta cosa ha fatto. Quelle
parole non si controllano (senza_il_testo); quello che Jack dice di suo, prima e dopo, si'.

Una frase «fatta» passa come lavoro nella chat solo se sono vere tutte e tre le cose:
- l'utente non ha chiesto niente che succeda fuori (mandare, salvare, un file, il calendario, un promemoria): solo_testo();
- il lavoro c'e' davvero nella risposta, non e' solo annunciato: consegnato();
- la frase parla di un testo, non di un invio, di un file o di un evento: parla_di_testo().
Nel dubbio la risposta e' no, e valgono i controlli di sempre."""
from __future__ import annotations

import re
from typing import NamedTuple

NO, PER_QUALCUNO, SOLO_TESTO = 0, 1, 2   # cosa ha chiesto l'utente (vedi solo_testo)

_CODICE = re.compile(r"(?s)```.*?(?:```|$)")
_VIRGOLETTE = re.compile(r"«[^»]{1,4000}»|“[^”]{1,4000}”|\"[^\"\n]{1,4000}\"")

# ---------------------------------------------------------------- cosa ha chiesto l'utente
# Verbi con cui si chiede di lavorare su un testo che c'e' gia' («accorcia questo messaggio: ...»).
_SU_UN_TESTO = re.compile(
    r"(?i)\b(?:riscriv|riformul|accorci|abbrevi|allung|corregg|correg|traduc|miglior|sistem|semplific|sintetizz|riassum|"
    r"complet|adatt|trasform|convert|ammorbid|rend[iea]|render|rived|revision|cambi|modific|aggiust|formatt|ordin|"
    r"aggiorn|pulisc|togli|elimin|cancell|aggiung|inserisc|sostitu|spost|mett|controll|analizz|comment|spieg)\w*")
# Dopo il testo incollato: «...e poi mandala a Marco», «salvalo». Con il pronome: «mandami i soldi» dentro la mail da
# riscrivere e' della mail, non un ordine a Jack.
_ORDINE_COL_PRONOME = re.compile(
    r"(?i)\b(?:mand|invi|spedisc|inoltr|rimand|salv|pubblic|condivid|stamp|caric|archivi|segn|annot)(?:a|i|isci)(?:glie)?"
    r"l[oaie]\b[^.!?\n]{0,40}")

_PRONOMI = r"(?:mi|ti|ci|vi|gli|le|me|te|ce|ve|glie)?(?:l[oaie]|ne)?"
_ARTICOLO = (r"(?:(?:un'|un|uno|una|il|lo|la|l'|l’|i|gli|le|dei|degli|delle|due|tre|\d++|altr[oaie]|nuov[oaie]|"
             r"quest[oaie]|mi[oa]|mie|miei|qualche|tutt[oaie])\s*+){0,3}")
_COSE_FUORI = (r"promemoria|svegli[ae]|event[oi]|appuntament[oi]|file|pdf|word|excel|fogli[oa]|presentazion[ei]|powerpoint|"
               r"slide|immagin[ei]|foto|disegn[oi]|logo|video|cartell[ae]|playlist|chat|conversazion[ei]|account|password|"
               r"impostazion[ei]|profilo|abbonament[oi]|notific(?:a|he)")
_POSTI_FUORI = (r"calendario|agenda|memoria|registro|diario|drive|notion|todoist|dropbox|onenote|evernote|bozze|cartella|"
                r"gmail|outlook|blocco\s+note")
_QUANDO = (r"(?:alle\s+\d|domani|dopodomani|stasera|stanotte|luned|marted|mercoled|gioved|venerd|sabato|domenica|"
           r"il\s+\d{1,2}\b|(?:tra|fra)\s+\w+\s+(?:minut|or[ae]|giorn))")
_CHIEDE_FUORI = re.compile(
    # Verbi che fanno succedere qualcosa fuori, qualunque cosa segua: «salvala», «manda...», «prenota...», «disegna...».
    # «Mandami la versione corta» no: vuol dire «dammela qui».
    r"(?i)(?<!\bsi )(?<!\bmi )(?<!comunicato )\b(?:mand(?!ami\b|amel)|invi(?!ami\b|amel)|spedisc|sped|inoltr|rimand|salv|"
    r"segn|annot|registr|memorizz|archivi|prenot|pubblic(?!a amminis)|condivid|stamp|scaric|caric|install|disinstall|"
    r"rinomin|svegli|chiam|telefon|contatt|avvis|notific|pag|compr|acquist|chiud|spegn|accend|riavvi|disegn|impost|attiv|"
    r"disattiv|abilit|disabilit|colleg|scolleg|svuot|esegu|avvi|lanci|riproduc|suon)"
    r"(?:a|i|isci|are|ere|ire|ar|er|ir)" + _PRONOMI + r"\b|"
    r"\binvita(?:re|l[oaie]|mi)?\b|"
    # «Ordina la pizza» e' un acquisto; «ordina la lista», «ordina per data» e' lavoro sul testo.
    r"\bordina(?:mi|ci|gli|le)?\b(?!\s+(?:alfabet|in\s+ordine|per\s|quest|la\s+(?:mia\s+|nostra\s+)?(?:list|tabell)|l['’]elenc|i\s+(?:nom|dat|numer|"
    r"punt)|le\s+(?:voc|rig|parol|colonn|ide)|gli\s+(?:appunt|element)|tutt|meglio|cronolog|dal\b|da\s))|"
    r"\btien(?:i|ilo|ila|ine|imi)\s+(?:a\s+mente|presente|nota|conto|traccia)\b|"
    r"\b(?:mett|fai\s+partire|avvi)\w*\s+(?:un\s+po['’]?\s+di\s+)?" + _ARTICOLO + r"(?:\w+\s+)?(?:music\w*|canzon[ei]|bran[oi]|radio|volume)\b|"
    # «Metti la riunione domani alle 10», «aggiungi la visita di lunedi'»: agenda. «Aggiungi che ci vediamo domani» no.
    r"\b(?:aggiung|mett|programm|fiss|pianific|spost|cancell|elimin|segn)\w*\s+(?!che\b|anche\s+che\b)[^.!?\n]{0,60}\b" + _QUANDO + r"|"
    r"\b(?:aggiung|mett|programm|fiss|spost|cancell|elimin)\w*\s+" + _ARTICOLO + r"(?:\w+\s+)?(?:riunion[ei]|impegn[oi]|"
    r"scadenz[ae]|visit[ae]|compleann[oi]|incontr[oi]|chiamat[ae]|call|meeting)\b|"
    # «Mandami il riassunto per mail», «inviamelo su WhatsApp».
    r"\b(?:mand|invi)\w*\b[^.!?\n]{0,60}\b(?:per|via|su|sul|alla|al)\s+(?:mi[oa]\s+)?(?:e-?mail|mail|posta|whatsapp|"
    r"telegram|sms|telefono|cellulare|indirizzo)\b|"
    # «Ricordami di...», «ricordati che...»; «ricordami come si fa» e' una domanda.
    r"\bricorda(?:mi|ti|lo|la|telo|tela|melo|mela)\b(?!\s+(?:come|cosa|che\s+cosa|perch|quando|quanto|quant|chi|dove|se)\b)|"
    r"\bprendi\s+(?:nota|appunti)\b|"
    # «Scrivi a Marco che arrivo tardi», «rispondile che va bene»: vuole che arrivi a qualcuno.
    r"\b(?:scriv|rispond)(?:i|ere|er)\s+(?:subito\s+|anche\s+|ora\s+|adesso\s+)?(?:a|ad|al|allo|alla|ai|agli|alle|all'|all’)\s*"
    r"(?!quest|macchina|mano\b)\w|"
    r"\b(?:scriv|rispond)i(?:gli|le|glielo|gliela)\b|"
    # «Crea un promemoria», «fammi una bella presentazione», «aggiungi un evento», «modifica il file».
    r"\b(?:scriv|cre|gener|fammi|fai|fare|prepar|aggiung|inserisc|mett|programm|fiss|cancell|elimin|togl|spost|aggiorn|"
    r"modific|corregg|sistem|organizz|voglio|vorrei|serve|serv)\w*\s+" + _ARTICOLO + r"(?:\w+\s+)?(?:" + _COSE_FUORI + r")\b|"
    # «Creami un documento con le regole di casa»: vuole un file.
    r"\b(?:cre|gener|fammi|fai|fare|prepar|scriv|voglio|vorrei|serve)\w*\s+" + _ARTICOLO + r"(?:\w+\s+)?documento\b|"
    # «Crea una nota: ...», «aggiungi un'attivita'»: restano salvate. «Una nota di ringraziamento» e' un testo.
    r"\b(?:cre|aggiung|scriv|fammi|fai|mett)\w*\s+(?:un'|un|una|la|l'|l’)\s*(?:nota|appunto|attivit[aà])\b(?!\s+(?:di|per|d')\b)|"
    # «...nel calendario», «su Notion», «nella memoria», «nelle bozze».
    r"\b(?:in|nel|nella|nelle|sul|sulla|su|al|alla|dal|dalla)\s+(?:mi[oa]\s+|tu[oa]\s+)?(?:google\s+)?(?:" + _POSTI_FUORI + r")\b|"
    # Un'azione su una cosa di prima, senza dire quale: non si sa se e' un testo.
    r"\b(?:rifallo|rifalla|riprova|riprovaci)\b")
# «Aggiorna il documento»: senza un testo incollato nel messaggio, il documento e' quello vero.
_IL_DOCUMENTO = re.compile(r"(?i)\b(?:aggiorn|modific|corregg|sistem|cambi|complet|miglior)\w*\s+(?:il|i)\s*(?:mi[oe]i?\s+)?documenti?o?\b")
# «Aggiungi il latte alla lista»: vale come testo solo se la lista e' gia' in questa chat.
_ALLA_LISTA = re.compile(r"(?i)\b(?:aggiung|mett|togl|lev|segn|inserisc)\w*\b[^.!?\n]{0,60}\b(?:all[ae]|nell[ae]|dall[ae]|tra\s+le)\s+"
                         r"(?:mi[ae]\s+|nostr[ae]\s+)?(?:lista|cose\s+da\s+fare|attivit[aà])\b")
# «Scrivi una mail al condominio», «un messaggio per Giulia»: il testo si scrive qui, ma e' per qualcuno.
_PER_QUALCUNO = re.compile(r"(?i)\b(?:e-?mail|mail|messaggi\w*|whatsapp|sms|lettera|risposta)\b[^.!?\n:]{0,25}?\s"
                           r"(?:a|ad|al|allo|alla|ai|agli|alle|per)\s+(?!quest|dire|chiedere|disdire|far|spiegare|ringraziare)\w")
# «Controlla se e' aperto», «trova un treno»: bisogna guardare davvero da qualche parte. «Controlla questo testo: ...» no.
_CHIEDE_DI_GUARDARE = re.compile(r"(?i)\b(?:controll|verific|cerc|trov|guard)(?:a|i|are|ami|ala|alo|armi|arlo|arla)\b")
_CONFERMA = re.compile(
    r"(?i)^\W*(?:s[iì]|si'|ok(?:ay)?|certo|va\s+bene|vai|procedi|perfetto|d'accordo|d’accordo|esatto|fallo|falla|falli|"
    r"fai\s+pure|volentieri|dai)(?:\W+(?:s[iì]|grazie|fallo|falla|procedi|vai|certo|pure|per\s+favore|dai|va\s+bene))*\W*$")
# Chiede davvero qualcosa? «Sono allergico alle noci» no: li' «Ho aggiunto una nota: ...» sembrerebbe salvato in memoria.
_CHIEDE = re.compile(
    r"(?i)\?|\b(?:scriv|cre|gener|fammi|fai|fate|fa'|farmi|dammi|dimmi|prepar|elenc|propon|suggeri|consigl|voglio|vorrei|mi\s+serv|"
    r"puoi|potresti|riesci|aiutami|mandami|inviami|rispond|programm|pianific|organizz|invent|componi|redig|butta\s+gi|"
    r"raccont|recit|descriv|parlami|confront|mostrami|trova|cerca|calcol)\w*|"
    r"^\W*(?:pi[uù]|meno|in|con|senza|anche|e|ancora|meglio|troppo|ma|un\s+po)\b")
_RIGA_ELENCO = re.compile(r"(?m)^[^\S\n]*(?:[-*•–]|\d+[.)]|- \[.\])\s+\S")


# «Due righe per dire a Marta che ho spostato la riunione»: spostare e' gia' successo, ed e' quello che il testo deve dire. Presa per una richiesta, al posto delle due righe restava solo
# «Attenzione: non ho fatto nessuna azione» (25/12/2026).
_DA_DIRE = re.compile(r"(?i)\b(righe|riga|messaggi(?:o|no)|e-?mail|mail|frase|lettera|risposta|testo|avviso|sms|biglietto|bigliettino)\b([^.!?:\n]{0,40}?)\bper\s+"
                      r"(?:dir|avvis|avvert|inform|comunic|spieg|annunci|ricord|far\s+sapere)\w*([^.!?:\n]{0,300})")
# «... per avvisare Luca che arrivo tardi e metti in calendario la cena»: da «metti» in poi e' un altro ordine. Preso per una cosa da dire a Luca, «ho messo in calendario la cena» arrivava
# all'utente senza che fosse successo niente (25/12/2026).
_E_POI_FAI = re.compile(
    r"(?i)(?:[,;]|\b(?:e|ed|poi|inoltre|intanto|dopo)\b)\s*(?:(?:e|poi|anche|pure|dopo|intanto|inoltre|infine|per\s+favore)\s+){0,3}(?="
    r"(?:(?:segn|prenot|cre|fiss|programm|impost|salv|mand|invi|inoltr|stamp|cancell|elimin|spost|chiam|avvis|annot|memorizz|pag|compr|acquist|ordin|telefon|contatt|attiv|disattiv|disegn|"
    r"cerc|trov|controll|verific|organizz|registr|pubblic|install|svuot|rinomin|archivi|prepar|svegli|suon|lanci|avvi|gener|scaric|caric|ricord|colleg|blocc|cambi|modific|aggiorn|sistem|copi|pianific)a|"
    r"(?:mett|aggiung|spedisc|apr|condivid|accend|spegn|chiud|scriv|rispond|riproduc|togl|disdic|inserisc)i)(?:mi|gli|le|ci|ti|l[oaie]|ne|mel[oaie]|gliel[oaie]|gliene)?\b|"
    r"(?:fai|fammi|fall[oa]|dammi|dimmi)\b)")
_GIA_SUCCESSO = re.compile(r"(?i)\b(?:ho|abbiamo|ha|hanno|[eè]\s+stat[oa]|sono\s+stat[ie])\s+(?:(?:gi[aà]|appena|dovuto|sempre)\s+)?\w{2,14}(?:at|it|ut|st|tt|rt|ss)[oaie]\b")


def _senza_il_contenuto(richiesta: str) -> str:
    """La richiesta, senza le cose che il testo deve dire e quelle gia' successe. «… e mandagliele» in fondo resta un ordine."""
    if not _CHIEDE.search(richiesta):
        return richiesta
    def resta(m: re.Match) -> str:
        altro = _E_POI_FAI.search(m[3])
        return f"{m[1]}{m[2]} … " + (m[3][altro.end():] if altro else "")
    return _GIA_SUCCESSO.sub(" … ", _DA_DIRE.sub(resta, richiesta)) + " . " + " . ".join(_ORDINE_COL_PRONOME.findall(richiesta))


def _richiesta(chiesto: str) -> tuple[str, bool]:
    """(la parte del messaggio che chiede qualcosa, se nel messaggio c'e' anche un testo incollato). In «accorcia questo
    messaggio: ciao Marco, mandami i soldi» l'ordine e' «accorcia questo messaggio», non «mandami i soldi»."""
    testo = _CODICE.sub(" ", chiesto)
    senza = _VIRGOLETTE.sub(" … ", testo)
    incollato = len(testo) - len(senza) > 12
    m = re.match(r"(?s)\s*+([^:\n]{3,220})(?::|\n)\s*(\S.{7,})$", senza)
    if m and _SU_UN_TESTO.search(m.group(1)):
        return m.group(1) + " . " + " . ".join(_ORDINE_COL_PRONOME.findall(m.group(2))), True
    # Il testo prima e l'ordine in fondo: «Ciao Marco, mandami il file. [...] Rendilo piu' gentile».
    pezzi = [p.strip() for p in re.split(r"\n+|(?<=[.!?])\s+", senza.strip()) if p.strip()]
    if len(pezzi) > 1 and len(pezzi[-1]) <= 140 and _SU_UN_TESTO.search(pezzi[-1]):
        prima = " ".join(pezzi[:-1])
        if len(prima) > 60 and not _SU_UN_TESTO.search(pezzi[0][:60]):
            return pezzi[-1] + " . " + " . ".join(_ORDINE_COL_PRONOME.findall(prima)), True
    return senza, incollato


def _di_jack(storia) -> list[str]:
    return [str(m.get("content") or "") for m in storia or () if isinstance(m, dict) and m.get("role") == "assistant"]


def solo_testo(chiesto, storia=()) -> int:
    """Cosa chiede l'utente: SOLO_TESTO se tutto quello che vuole si fa scrivendolo nella risposta (riscrivere, tradurre,
    un elenco, un piano); PER_QUALCUNO se e' un testo per un'altra persona (li' un «Fatto!» da solo sembrerebbe un invio);
    NO se chiede qualcosa che succede fuori dalla chat, o se non si capisce. storia: i messaggi di prima."""
    if not isinstance(chiesto, str) or not chiesto.strip():
        return NO
    if len(chiesto) > 6000:   # un testo lungo incollato: l'ordine sta all'inizio o in fondo
        chiesto = chiesto[:4000] + "\n" + chiesto[-1500:]
    risposte = _di_jack(storia)
    if _CONFERMA.match(chiesto):
        # «Si'»: conta cosa aveva proposto Jack («Vuoi che la renda piu' breve?» o «Vuoi che crei il promemoria?»).
        domande = re.findall(r"[^.!?\n]+\?", _VIRGOLETTE.sub(" … ", risposte[-1])) if risposte else []
        return SOLO_TESTO if domande and not _CHIEDE_FUORI.search(domande[-1]) else NO
    richiesta, incollato = _richiesta(chiesto)
    if _CHIEDE_FUORI.search(_senza_il_contenuto(richiesta)) or (not incollato and _IL_DOCUMENTO.search(richiesta)):
        return NO
    if not (_CHIEDE.search(richiesta) or _SU_UN_TESTO.search(richiesta)):
        return NO
    if _CHIEDE_DI_GUARDARE.search(richiesta) and not incollato:
        return NO
    if _ALLA_LISTA.search(richiesta) and not any(len(_RIGA_ELENCO.findall(r)) >= 2 for r in risposte[-6:]):
        return NO
    return PER_QUALCUNO if _PER_QUALCUNO.search(richiesta) and not incollato else SOLO_TESTO


# A voce le frasi si controllano una per volta, senza sapere come continua la risposta: qui serve una richiesta chiara.
_VUOLE_UN_TESTO = re.compile(
    r"(?i)\b(?:raccont|invent|scriv|riscriv|traduc|riformul|componi|recit|dett)\w*|\bcome\s+(?:si\s+)?dic[eo]\b|"
    r"\b(?:storia|favola|fiaba|racconto|poesia|filastrocca|canzone|barzelletta|discorso|lettera|monologo)\b")
_CONTINUA = re.compile(r"(?i)^\W*(?:continua|vai\s+avanti|e\s+poi|ancora|un'altra|un\s+altr[oa])\b.{0,30}$")


def vuole_un_testo(chiesto, storia=()) -> bool:
    """L'utente ha chiesto un racconto, una traduzione, una lettera: a voce le frasi in prima persona («ho chiuso la porta»,
    «ti chiamo domani») possono essere del testo, non di Jack."""
    if isinstance(chiesto, str) and _CONTINUA.match(chiesto):
        chiesto = next((str(m.get("content") or "") for m in reversed(list(storia or ()))
                        if isinstance(m, dict) and m.get("role") == "user" and not _CONTINUA.match(str(m.get("content") or ""))), "")
    return bool(solo_testo(chiesto, storia) and _VUOLE_UN_TESTO.search(_richiesta(chiesto[:4000])[0]))


# Un post, una didascalia, la frase di un invito sono parole da scrivere, non siti da costruire (23/12/2026: a chi chiedeva un post Jack
# preparava tre bozze di un sito). Conta che cosa viene nominato prima: «il testo per la locandina», «un sito con la mia bio».
_PAROLE = re.compile(r"(?i)\b(?:post|didascali\w+|caption|tweet|bio|biografi\w+|annunc\w+|e?-?mail|letter\w+|messagg\w+|sms|poesi\w+|fras[ei]|discors\w+|bigliett\w+|slogan|descrizion\w+|test[oi]|"
                     r"articol\w+|comunicat\w+|recension\w+|stori[ae]|favol\w+|raccont\w+|curriculum|cv|tema|titol[oi]|hashtag|auguri|traduzion\w+|riassunt\w+|captions|text|letter|message)\b")
_DA_COSTRUIRE = re.compile(r"(?i)\b(?:sit[oi]|web ?app|app|applicazion\w+|pagin[ae]|landing|html|gioc\w*|quiz|volantin\w+|locandin\w+|flyer|poster|men[uù]|calcolatric\w+|sondagg\w+|invit[oi]|web ?site|web ?page|site|game|calculator|link)\b")


# «per il mio sito», «della pagina», «sul volantino»: e' il posto dove va il testo, non la cosa da fare.
_SOLO_IL_POSTO = re.compile(r"(?i)\b(?:per|d[ai]|d[ae]l(?:l[aeo])?|de[ig]l?i?|su|su(?:l(?:l[aeo])?|i|gli)|in|ne(?:l(?:l[aeo])?|i|gli)|a(?:l(?:l[aeo])?|i|gli)?|con (?:il|l[aeo]?|i|gli)|for|of|on|to|with the)['’\s]+"
                             r"(?:(?:il|l[aeo]?|i|gli|un[ao]?|the|my|an?)['’\s]+)?(?:(?:mi[ao]|miei|mie|nostr[aeio]|su[ao]|tu[ao]|nuov[ao]|our|new|my)\s+){0,2}$")
_FARE = re.compile(r"(?i)\b(?:fai|fa|fare|fammi|facci|fanne|fate|fatemi|far(?:mi|ci|ne|esti|este|ebbe)|crea\w*|crei|prepar\w+|costru\w+|realizz\w+|genera\w*|progett\w+|svilupp\w+|serv(?:e|irebbe)|bisogno|vorrei|vogli\w+|"
                   r"piacerebbe|make|build|create|need|want)\b")
_ME_LO_FAI = re.compile(r"(?i)^[^.?!\n]{0,40}\b(?:me l[oa]|l[oa]|ce l[oa])\s+(?:puoi\s+|potresti\s+)?(?:fa|cre|prepar|costru|realizz|gener|svilupp)")
_IN_UNA_PAGINA = re.compile(r"(?i)\b(?:trasform\w+|convert\w+|mett\w+|pubblic\w+|raccogli\w*|turn|put)\b[^.?!\n]{0,90}\b(?:in|su|into|on)\s+(?:un[ao]?|an?)\s+(?:\w+\s+)?$")


def _la_vuole_davvero(testo: str, cosa) -> bool:
    """Quel sito (pagina, volantino, gioco) e' proprio la cosa da costruire? «mi fai una pagina per pubblicarla?», «meritano un sito, me lo prepari?»,
    «trasforma il racconto in una pagina»."""
    prima = re.split(r"[.?!\n]", testo[max(0, cosa.start() - 120):cosa.start()])[-1]
    if _IN_UNA_PAGINA.search(prima):
        return True
    if _SOLO_IL_POSTO.search(prima):
        return False
    fare = list(_FARE.finditer(prima))
    return bool(fare and not _PAROLE.search(prima[fare[-1].end():])) or bool(_ME_LO_FAI.search(testo[cosa.end():]))


def parole_non_sito(chiesto) -> bool:
    """Vuole delle parole da copiare, non una pagina, un'app o un volantino."""
    if not isinstance(chiesto, str) or not (parole := _PAROLE.search(testo := chiesto[:3000])):
        return False
    cose = list(_DA_COSTRUIRE.finditer(testo))
    if cose and cose[0].start() < parole.start() and not _SOLO_IL_POSTO.search(testo[max(0, cose[0].start() - 60):cose[0].start()]):
        return False
    return not any(_la_vuole_davvero(testo, m) for m in cose) and not re.search(
        r"(?i)\be\b[^.,;\n]{0,25}\b(?:un|una) (?:sito|pagina|app|gioco|volantino|locandina)\b", testo)


# ---------------------------------------------------------------- cosa c'e' nella risposta
# Frasi di contorno: non sono il lavoro consegnato.
_CONTORNO = re.compile(
    r"(?i)\b(?:se\s+(?:vuoi|preferisci|ti\s+serve|serve)|fammi\s+sapere|dimmi|vuoi\s+che|posso|potrei|spero|attendi|"
    r"un\s+(?:attimo|momento)|subito|tra\s+poco|a\s+presto|te\s+l[oae]\s+(?:mando|invio|preparo)|[eè]'?\s+pront[oa]|"
    r"ti\s+(?:faccio\s+sapere|avviso|aggiorno|dico|scrivo))\b|\?\s*$")
# «Verifico i treni e poi ti dico», «sto cercando»: annuncia, non consegna niente.
_ANNUNCIA = re.compile(
    r"(?i)^\W*(?:(?:ok|certo|va\s+bene|perfetto|allora)\W+)?(?:(?:ora|adesso|intanto|poi|quindi)\s+)?(?:(?:lo|la|li|le|ti|te\s+l[oa])\s+)?"
    r"(?:cerco|controllo|verifico|guardo|preparo|creo|scrivo|faccio|provo|procedo|vado|apro|leggo|mando|invio|sistemo|aggiorno|"
    r"modifico|calcolo|sto\s+\w+ndo|mi\s+(?:metto|occupo)|me\s+ne\s+occupo|ci\s+penso)\b")
_RACCONTA = re.compile(r"(?i)^\W*(?:fatto|ecco\w*|l['’]ho|ho|[eè]'?\s+pront[oa]|pront[oa]|certo|certamente|ok|va\s+bene|perfetto)\b")


def _lettere(testo: str) -> int:
    return len(re.sub(r"[\W_]", "", testo))


# «Ecco la mail:», «Ho corretto il testo:», «Traduzione:»: la riga dice che quello che segue e' il testo.
_ECCO_IL_TESTO = re.compile(
    r"(?i)\b(?:ecco\w*|version[ei]|corrett\w*|riscritt\w*|tradott\w*|traduzione|test[oi]|mail|messaggio|racconto|storia|poesia|lettera|"
    r"esempio|titolo|descrizione|ho\s+(?:\w+\s+)?\w{2,}(?:at|ut|it|s|tt)[oaie])\b")


def consegnato(testo) -> int:
    """Nella risposta c'e' davvero il testo (o l'elenco, o il codice), non solo la frase che dice di averlo fatto? 2: e'
    presentato chiaramente («Ecco la mail: ...», un elenco, un blocco di codice); 1: c'e', ma senza presentarlo; 0: no."""
    if not isinstance(testo, str):
        return 0
    testo = testo[:20000]
    if any(_lettere(b) >= 10 for b in _CODICE.findall(testo)):
        return 2
    senza = _CODICE.sub(" ", testo)
    if len(_RIGA_ELENCO.findall(senza)) >= 2:
        return 2
    # Dopo i due punti: «Ecco la versione corta: Ciao Marco, domani non vengo.»
    dopo = re.search(r"(?s):\s+(\S.*)$", senza)
    if dopo:
        riga = senza[:dopo.start()].rsplit("\n", 1)[-1]
        presenta = _ECCO_IL_TESTO.search(riga) and not _ANNUNCIA.match(riga)
        frasi = [f for f in re.split(r"\n+|(?<=[.!?])\s+", dopo.group(1))
                 if f.strip() and not _CONTORNO.search(f) and (presenta or not _ANNUNCIA.match(f))]
        if _lettere(" ".join(frasi)) >= 8:
            return 2 if presenta else 1
    # Il testo prima, il racconto dopo: «Gentile direzione, [...] Ho reso la mail piu' formale.»
    frasi = [f for f in re.split(r"\n+|(?<=[.!?])\s+", senza)
             if f.strip() and not _CONTORNO.search(f) and not _RACCONTA.match(f) and not _ANNUNCIA.match(f)]
    if _lettere(" ".join(frasi)) < 40:
        return 0
    return 2 if any(_SALUTO.match(r) for r in senza.split("\n")[:3]) else 1


class Consegna(NamedTuple):
    """Un lavoro sul testo consegnato nella risposta: livello = cosa ha chiesto l'utente (solo_testo), codice = c'e' un
    blocco di codice, presentato = la risposta dice chiaramente dov'e' il testo («Ecco la mail: ...»)."""
    livello: int
    codice: bool
    presentato: bool = True


def consegna(livello: int, risposta) -> Consegna | None:
    """None se l'utente ha chiesto qualcosa fuori dalla chat, o se nella risposta il testo non c'e'."""
    quanto = consegnato(risposta) if livello else 0
    return Consegna(livello, "```" in risposta, quanto == 2) if quanto else None


_RIFAI_LA_FRASE = re.compile(
    r"(?is)^\W*(?:(?:mi |puoi |ora |adesso |jack\W)\s?){0,2}(?:(?P<t>traduc\w{1,4}|translate)|riscriv\w{1,4}|riformul\w{1,4}|corregg\w{1,4}|accorci\w{0,3}|semplific\w{1,3}|riassum\w{1,4}|volgi\w{0,2}|(?:mett|trasform|pass|port|cambi)\w{1,4}\s(?:tutto\s|questa frase\s|la frase\s)?(?:al|alla|in|nel|nella)\b|"
    r"togli\w{0,2}\s(?:le|gli|i|la)\s(?:ripetizion|error|avverb|aggettiv|virgol|parol)\w+|rend\w{1,3}|sistem\w{1,3}|miglior\w{1,3}|rewrite|correct|fix|shorten)\b[^:\n]{0,80}(?::|\n)\s*(?P<sua>\S.{7,2000})$")


_PARLA_JACK = re.compile(r"(?i)^[\W_]*(?:fatto|ecco\w*|ok(?:ay)?|certo|perfetto|a posto|gliel['’]?|te l['’]|l['’]ho|done|sent|inviat|mandat|tutto fatto)\b")
_ITALIANE = re.compile(r"(?i)(?<!\w)(?:il|gli|che|di|è|non|per|con|ho|della?|sono|una|alla|questo|questa|gliel)(?!\w)")


def tutta_riscritta(chiesto, risposta) -> bool:
    """«Metti al passato: parto domani e scrivo a Ugo» → «Sono partito ieri e ho scritto a Ugo.»: la risposta e' la frase dell'utente rifatta, e non un racconto di quello che ha fatto Jack (1/1/2027)."""
    m = _RIFAI_LA_FRASE.match(chiesto) if isinstance(chiesto, str) and len(chiesto) < 2200 and isinstance(risposta, str) else None
    if not m:
        return False
    inizi = lambda t: [p[:3] for p in re.findall(r"[^\W\d_]{3,}", t.lower())]  # noqa: E731
    sue, mie = inizi(m["sua"]), inizi(risposta)
    if not mie or len(mie) > 3 * len(sue) + 6:
        return False
    if _PARLA_JACK.match(risposta) and not _PARLA_JACK.match(m["sua"]):   # «Fatto! Gliel'ho mandato»: questo lo dice di se'
        return False
    if m["t"]:
        in_italiano = re.search(r"(?i)\bitalian", chiesto[:m.start("sua")])
        return len(mie) >= 0.4 * len(sue) and bool(in_italiano or len(_ITALIANE.findall(risposta)) < 2)   # chiesta in inglese, e risponde in italiano: non e' la traduzione
    return sum(p in sue for p in mie) >= 0.3 * len(mie)


# ---------------------------------------------------------------- quali parole sono di Jack
# «Ecco la mail:», «Ho modificato il testo cosi':», «Fatto! Versione corta:»: la riga che presenta il testo.
_PRESENTA = re.compile(r"(?i)\b(?:ecco\w*|fatto|cos[iì]'?|version[ei]|corrett\w*|riscritt\w*|tradott\w*|traduzione|test[oi]|mail|messaggio|"
                       r"racconto|storia|poesia|lettera|proposta|esempio|ho|suona|dici|scrivi|risposta|titolo|descrizione)\b")
_SALUTO = re.compile(r"(?i)^[\W_]*(?:oggetto\s*:|(?:gentil\w*|egregi\w*|spettabil\w*|spett\.\w*|car[oaie]|carissim\w*|ciao|salve|buongiorno|"
                     r"buonasera|dear|hi|hello|hey|hola|estimad\w*|bonjour|cher|ch[eè]re|liebe\w*|sehr\s+geehrte\w*)\b[^\n]{0,60},\s*(?:$|\S))")
# Le righe di Jack dopo il testo: offerte, domande, e quello che racconta del suo lavoro («Ho reso il tono piu' gentile»).
_DI_JACK = re.compile(
    r"(?i)^[\W_]*(?:se\s+(?:vuoi|preferisci|ti|hai|serve|lo)|fammi\s+sapere|dimmi|vuoi|preferisci|posso|potrei|spero|note?\b|n\.?b\.?|"
    r"ps\b|fatto|puoi|ti\s+(?:va|piace|serve|sembra)|copia|attenzione|(?:te\s+|gliel['’]|l['’])l?['’]?ho|gliel['’]ho|l['’]ho|"
    r"ho\s+(?:\w+\s+){0,2}?(?:reso|mantenut|corrett|sistemat|accorciat|usat|aggiunt|modificat|tolt|cambiat|scritt|creat|inserit|lasciat|"
    r"evitat|cercat|aggiornat|riscritt|tradott)|"
    # «Ho inviato la mail», «la mail è pronta»: il testo di cui si parla. «Ho mandato un messaggio a Luca» e' del racconto.
    r"(?:(?:ho|è|e')\b[^\n]{0,50}?\b)?(?:la|il|quest[ao]|tu[ao])\s+(?:e-?mail|mail|messaggio|lettera|testo|bozza)\b)")


def senza_il_testo(risposta: str) -> str:
    """La risposta con il testo consegnato all'utente (la mail, il racconto, la traduzione) al posto di spazi: restano le parole
    di Jack, prima e dopo. Stessa lunghezza e stessi a capo, cosi' le posizioni non cambiano. Se non si capisce dove comincia
    il testo resta tutto."""
    righe = risposta.split("\n")
    piene = [i for i, r in enumerate(righe) if r.strip()]
    inizio, colonna = None, 0
    for i in piene[:3]:
        riga = righe[i].rstrip(" *_")
        if riga.endswith(":") and len(riga) <= 300 and not _SALUTO.match(righe[i]):
            inizio = i + 1
            break
        dentro = re.match(r"([^\n]{0,250}?):\s+(?=\S.{5,})", righe[i])   # «Ecco la versione corta: Ciao Marco, ...»
        if dentro and _PRESENTA.search(dentro.group(1)) and not _SALUTO.match(righe[i]):
            inizio, colonna = i, dentro.end()
            break
        if _SALUTO.match(righe[i]):   # «Gentile direzione,», «Oggetto: ...»: il testo comincia subito
            inizio = i
            break
    if inizio is None:
        return risposta
    fine = len(righe)
    ultima = piene[-1]
    # Dal fondo, al massimo tre blocchi di righe di Jack («Ho reso il tono piu' gentile.», «Vuoi che la accorci?»).
    for _ in range(3):
        while ultima > inizio and not righe[ultima].strip():
            ultima -= 1
        primo = ultima
        while primo - 1 > inizio and righe[primo - 1].strip():
            primo -= 1
        if primo <= inizio or not (_DI_JACK.match(righe[primo]) or righe[primo].strip().endswith("?")):
            break
        fine, ultima = primo, primo - 1
    return "\n".join((r[:colonna] + " " * (len(r) - colonna)) if i == inizio else " " * len(r) if inizio < i < fine else r
                     for i, r in enumerate(righe))


# ---------------------------------------------------------------- di cosa parla la frase «fatta»
# Verbi che vogliono dire «e' successo fuori», qualunque cosa segua.
_SUCCESSO_FUORI = re.compile(
    r"(?i)\b(?:inviat|mandat|spedit|inoltrat|pubblicat|prenotat|chius[oaie]|stampat|caricat|condivis|archiviat|rinominat|"
    r"installat|disinstallat|scaricat|spent[oaie]|riavviat|consegnat|salvat|segnat|annotat|registrat)")
_COSA_DI_TESTO = re.compile(
    r"(?i)\b(?:test[oi]|e-?mail|mail|messaggi\w*|descrizion\w+|didascali\w+|titol[oi]|list[ae]|elenc\w+|tabell\w+|bozz[ae]|"
    r"riassunt\w+|sintesi|scalett\w+|schem[ai]|version[ei]|letter[ae]|post|articol[oi]|discors[oi]|rispost[ae]|traduzion\w+|"
    r"poesi[ae]|stori[ae]|pian[oi]|programm[ai]|men[uù]|indic[ei]|comment[oi]|recension\w+|annunc\w+|script|codice|"
    r"funzion[ei]|document[oi]|not[ae]|appunt[oi]|attivit[aà]|progett[oi]|settiman\w+|giornat\w+|itinerari\w*|allenament\w+|"
    r"fras[ei]|paragraf\w+|rig[ah]\w*|parol[ae]|punt[oi]|part[ei]|salut[oi]|sezion[ei]|capovers\w+|virgol\w+|error[ei]|refus[oi]|"
    r"ripetizion\w+|riferiment\w+|dettagl[io]\w*|passagg\w+|tono|voc[ei]|element[oi]|ingredient[ei]|emoji|colonn[ae]|"
    r"introduzion\w+|conclusion\w+|premess[ae]|nom[ei]|dat[ae]|numer[oi]|esemp[io]\w*)\b")
_COSA_VERA = re.compile(
    r"(?i)\b(?:documento\s+(?:word|pdf|google|excel)|file|pdf|word|excel|fogli[oa]|presentazion\w*|powerpoint|slide|"
    r"calendari\w*|agenda|event[oi]|appuntament[oi]|promemoria|svegli\w*|memoria|registro|drive|notion|todoist|dropbox|"
    r"onenote|evernote|cartell\w*|playlist|immagin\w*|foto|disegn\w*|contatt[oi]|gmail|outlook|bozze)\b")
_PAGINA = re.compile(r"(?i)\b(?:pagin[ae]|sit[oi]|app)\b")
# «Ho eliminato le ripetizioni», «ho programmato la settimana cosi'»: solo se il pezzo di testo e' nominato.
_SERVE_IL_PEZZO = re.compile(r"(?i)\b(?:cancellat|eliminat|spostat|programmat|impostat)")


# «L'ho mandata a Marco», «ho salvato la lettera», «ho messo il promemoria»: Jack che parla del testo, non il testo.
_IL_TESTO_E_PARTITO = re.compile(
    r"(?i)\b(?:te\s+l['’]ho|gliel['’]ho|l['’]ho)\s+(?:\w+\s+){0,2}?(?:inviat|mandat|spedit|salvat|pubblicat|inoltrat|stampat|condivis)|"
    r"\bho\s+(?:\w+\s+){0,2}?(?:inviat|mandat|spedit|salvat|pubblicat|inoltrat|stampat|condivis)\w*\s+(?:la|il|l['’]|quest[ao])\s*"
    r"(?:e-?mail|mail|messaggio|lettera|testo|bozza|racconto|storia|poesia)\b")


def dentro_il_testo(frase: str) -> bool:
    """A voce, quando l'utente vuole un testo (vuole_un_testo): la frase puo' essere un pezzo del testo? No se dice che proprio
    quel testo e' partito, o se nomina un promemoria, un file, il calendario: quella la controllano le regole di sempre."""
    return not (_IL_TESTO_E_PARTITO.search(frase) or _COSA_VERA.search(frase))


def parla_di_testo(fatta: str, frase: str, lavoro: Consegna | None, dopo: str = "") -> bool:
    """La frase «fatta» (fatta: le parole trovate; frase: da li' alla fine della frase) parla di un lavoro sul testo consegnato
    qui? lavoro: vedi consegna(); dopo: come continua la risposta."""
    if not lavoro or _SUCCESSO_FUORI.search(fatta):
        return False
    vera, testo = _COSA_VERA.search(frase), _COSA_DI_TESTO.search(frase)
    if vera and (not testo or vera.start() <= testo.start()):
        return False   # la prima cosa nominata decide: «il testo della presentazione» e' un testo, «la presentazione» no
    if testo:
        return True
    if _PAGINA.search(frase):
        return lavoro.codice
    # Niente nominato: «Fatto!», «Ho aggiunto quello che mancava». In un testo per qualcun altro un «Fatto!» sembra un
    # invio: passa solo se subito dopo il testo viene mostrato («Fatto! Ecco il messaggio: ...»).
    if _SERVE_IL_PEZZO.search(fatta):
        return False
    return lavoro.livello == SOLO_TESTO or bool(re.match(r"(?i)[\W_]*ecco\b", dopo))
