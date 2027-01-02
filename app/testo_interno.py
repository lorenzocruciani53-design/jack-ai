"""Quello che un'AI scrive per se' e finisce nella risposta (22/12/2026).

Nel primo esame di Jack, al posto della risposta, si leggeva <|tool_call>call:{query: "prezzo biglietto…"}<tool_call|>: ogni tanto
le AI gratuite chiamano uno strumento scrivendolo nel testo, ognuna nel suo formato, e il servizio che le ospita non se ne
accorge. Qui:
- quel testo non si mostra mai, nemmeno mentre arriva a pezzi;
- se si riesce a leggere, la chiamata parte davvero, come se l'AI l'avesse fatta bene; se no «rotta» e' vero, e chi chiama fa
  riprovare. Se manca il nome dello strumento si indovina solo tra quelli che guardano e basta: mai un'azione;
- si toglie anche il ragionamento a voce alta in cima alla risposta («L'utente è vegetariano, proporrei…»);
- e le scuse a un controllo di Jack, che l'utente non ha mai visto («Hai ragione, mi scuso. Ho solo scritto…», 24/12/2026);
- a chi legge si da' del tu: «Il contratto è aperto. L'utente può leggerlo sul PC» diventa «Puoi leggerlo sul PC»;
- le chiamate scritte in un modo tutto loro («funzione: … parametri: …») le legge chiamate_scritte.py: partono, o si rifanno, ma in chat
  non arrivano mai;
- via anche le istruzioni che l'app da' a Jack insieme a un risultato, se le ricopia all'utente («Non scrivere link.»);
- e gli appunti in inglese che la riserva piu' piccola ogni tanto lascia davanti alla risposta, in una chat in italiano
  («The son is 22, so… Let's produce final answer. Sì, è ancora…», terzo giro d'esame, 24/12/2026);
- e chi ragiona sulla forma da dare alla risposta con le parole delle istruzioni (formato.comincia_dal_modulo).

Dentro un blocco di codice, o quando chi scrive parla proprio di queste cose, non si tocca niente."""
from __future__ import annotations

import ast
import json
import re
import secrets
import unicodedata

from . import chiamate_scritte, formato, per_intero, strumento_giusto

# Come comincia una chiamata scritta nel testo, in tutti i formati delle AI che usa Jack (e dei loro parenti).
INIZI = ("<function_calls>", "<TOOLCALL>", "<toolcall>", "<tool_call>", "<|tool_call>", "<|tool_call|>", "<|tool_calls", "<tool_calls>", "<|tool_call_start|>", "<|tool_call_begin|>", "<function=", "<function_call>",
         "<|function_call", "<start_function_call>", "<invoke name=", "[TOOL_CALLS]", "<|python_tag|>", "<|channel|>commentary", "to=functions.",
         "<｜tool", "```tool_code", "```tool_call", "<minimax:tool_call>", "<seed:tool_call>")
_INIZIO = re.compile("|".join(re.escape(i) for i in sorted(INIZI, key=len, reverse=True)))
_PIU_LUNGO = max(map(len, INIZI))
# Con la chiamata senza nome («call:{query: …}»): il primo di questi a cui vanno bene gli argomenti. Guardano soltanto.
_SE_MANCA_IL_NOME = ("ricerca_web", "leggi_pagina_web", "meteo", "calcola", "prezzo_finanziario", "leggi_allegato")
_ALTRI_NOMI = {n: "ricerca_web" for n in ("web_search", "search", "google_search", "search_web", "browser.search", "cerca_web", "cerca_sul_web", "google")}
_MASSIMO = 8   # chiamate in una volta

_INVENTA_IL_RISULTATO = re.compile(r"<\|?tool_response|<｜tool▁output")   # si risponde da sola, invece di aspettare lo strumento

_APRE_CON_L_UTENTE = re.compile(r"\s*(?:L['’]utente|The user)\s")
# Chi ragiona a voce alta parla di se': «dovrei», «propongo». «L'utente chiede un rimborso» da solo e' un riassunto, e resta.
_FA_UN_PIANO = re.compile(r"(?i)\b(?:devo|dovrei|posso|potrei|(?:prop[oe]n|prepar|spieg|rispond|offr|us|cerc|cucin|scriv|chied|proced)(?:o|go|ho)|"
                          r"\w{2,}(?:erò|irò|arò|erei|irei|arei|rrei|rrò)|I (?:should|need|will|can|must)|I['’]ll|let me|we (?:need|should))\b")

# «L'utente vuole le dosi per quattro pizze.», e poi la risposta: e' la domanda ricopiata per se'. Se pero' gli hanno chiesto un riassunto, resta.
_L_UTENTE_VUOLE = re.compile(r"[\s*_>#]{0,9}(?:L['’]utente (?:mi |ci |ora |adesso )?(?:vuole|vorrebbe|chiede|domanda|cerca|desidera|ha chiesto|ha bisogno|sta (?:chiedendo|cercando))|The user (?:wants|asks|asked|needs|is (?:asking|looking)))\b")
_CHIEDE_UN_RIASSUNTO = re.compile(r"(?i)\b(?:riassu\w+|sintes\w+|sintetizz\w+|di (?:che|cosa) parla|(?:che )?cosa (?:dice|chiede|vuole)|summar\w+)\b")

_INGLESE = re.compile(r"(?i)\b(?:the|is|are|and|need|user|should|of|for|that|this|we|they|he|she|answer|question|not|with|must|but|will|can|let|from|which|have|has|also|manual|says|then|explanation|maybe|provide|include)\b")
_ITALIANO = re.compile(r"(?i)\b(?:il|lo|la|gli|le|di|che|per|con|una|un|non|si|sono|del|della|dei|nel|al|alla|come|se|più|è|e|o|ma|sì|da|ti|tuo|tua|puoi|ho|hai|ha|ecco|certo|ciao|quando|quanto)\b")
# Parla di come rispondere: e' un appunto, non la mail in inglese che qualcuno ha chiesto.
_COME_RISPONDERE = re.compile(r"(?i)\bthe user\b|\b(?:we|I) (?:need|have|should|must|can|will)(?: to)? (?:respond|answer|format|say|state|mention|correct|follow|produce|craft|not mention|provide|give)\b|"
                              r"\b(?:direct|final) answer\b|\bso (?:the )?answer\b|\blet(?:'s|’s| me) (?:produce|write|answer|craft|format|think)\b|\bthe (?:manual|format|instructions?) (?:says?|also|is|are|requires?)\b|\bguidelines\b")
_UNA_LETTERA = re.compile(r"(?i)[\s*_>\"«“`]{0,6}(?:(?:subject|to|object)\s{0,2}:|dear\b|(?:hi|hello|hey|good (?:morning|afternoon|evening))\b[^\n]{0,40}[,!]|to whom\b)")
_VUOLE_L_INGLESE = re.compile(r"(?i)\b(?:ingles\w*|english|tradu\w+|translat\w+|american\w*|londra|london)\b")


def _senza_note(testo: str) -> str:
    """Le parole di chi scrive, senza le note dell'app che seguono tra parentesi quadre."""
    return re.split(r"\n\n\[(?=[A-ZÀ-Ý])", testo, maxsplit=1)[0]


def _dopo_gli_appunti(testo: str) -> str:
    """La risposta che viene dopo gli appunti in inglese: quello che c'e' dopo l'ultima frase in inglese. "" se non c'e'."""
    frasi = re.split(r"(?<=[.!?:;])(?=\s|[A-ZÀ-Ý«*#])|(?<=\n)", testo)
    ultima = -1
    for n, f in enumerate(frasi):
        e, i = len(_INGLESE.findall(f)), len(_ITALIANO.findall(f))
        if e >= 2 and e > i or e and not i:
            ultima = n
    coda = "".join(frasi[ultima + 1:]).strip()
    return coda if len(coda) >= 15 and _ITALIANO.search(coda) else ""


# «11:30 → 19:11 … From the ITA Airways page (couldn't read)… The user wants me to: 1. Only include times… Let me structure the response… I should be honest.Ecco il confronto…» (30/12/2026, da una risposta vera): gli appunti non erano in testa,
# e all'utente arrivavano cinquemila caratteri di ragionamento prima della risposta.
_RAGIONA = re.compile(r"(?i)\bthe user(?:['’]s)? (?:\w+ly )?(?:wants?|asks?|asked|is (?:asking|telling|looking|saying|requesting)|needs?|said|says|instructions?|requests?|questions?|messages?)\b|"
                      r"\blet me (?:structure|write|be (?:careful|clear|honest)|re-?check|check|re-?read|think|now|provide|craft|draft|compile|organi[sz]e|count|verify|look|reconsider|format|formulate|answer|respond|start|see|summari[sz]e|extract)\b|"
                      r"\bI (?:should|need to|must|have to|will|can(?:not|['’]t)?|could(?:n['’]t| not)?) (?:also |only |just |not |now )?(?:be|say|provide|include|mention|respond|answer|write|make|use|read|find|give|check|clarify|note|present|state|avoid|structure|focus)\b|"
                      r"\b(?:wait|actually|okay|ok|hmm|alright|so),? (?:let me|looking at|I (?:should|need|will|can|have)|the user)\b|\bthe system (?:prompt|note|message)\b")
_IN_UN_BLOCCO = re.compile(r"```.*?(?:```|\Z)", re.S)


def senza_ragionamento(testo: str, chiesto: str = "") -> str:
    """La risposta in italiano senza il ragionamento in inglese che l'AI ci ha lasciato dentro. "" = c'era solo quello: va rifatta. A chi scrive in inglese, o vuole un testo in inglese, non si tocca niente."""
    if len(testo) < 80 or len(testo) > 40_000 or _VUOLE_L_INGLESE.search(chiesto) or len(_INGLESE.findall(chiesto)) > len(_ITALIANO.findall(chiesto)):
        return testo
    nudo = _IN_UN_BLOCCO.sub(lambda m: " " * len(m[0]), testo)
    trovati = list(_RAGIONA.finditer(nudo))
    if len(trovati) < 2 or not re.search(r"(?i)\bthe user\b|\blet me\b", nudo):
        return testo
    frasi, da, dopo = re.split(r"(?<=[.!?:;])(?=\s|[A-ZÀ-Ý«*#])|(?<=\n)", nudo[trovati[-1].start():]), trovati[-1].start(), 0
    for f in frasi:   # fin dove va avanti in inglese
        e, i = len(_INGLESE.findall(f)), len(_ITALIANO.findall(f))
        if dopo and f.strip() and (i > e or not e and re.search(r"[^\W\d_]{3}", f)):
            break
        dopo += len(f)
    coda, testa = testo[da + dopo:].strip(), testo[:trovati[0].start()].strip()
    if _lettere(coda) >= 80 and len(_ITALIANO.findall(coda)) > len(_INGLESE.findall(coda)):
        return coda
    return testa if _lettere(testa) >= 200 and len(_ITALIANO.findall(testa)) > 2 * len(_INGLESE.findall(testa)) else ""


# ---- le scuse a chi non ha detto niente
CONTROLLO = "(Controllo automatico di Jack"
_RILETTO = "un controllo ha riletto la richiesta"   # lavoro_pc: dopo la seconda lettura di un lavoro sul PC
_SCUSE = re.compile(r"(?i)^[\W_]*(?:(?:il\s+controllo\s+|la\s+nota\s+)?(?:hai|ha)\s+(?:\w+mente\s+)?ragione(?:\s+su\s+(?:un|questo|quel|\w+)\s+punt[oi]\s*:[^.!?\n]*)?|ho\s+(?:scritto|messo|dato|riportato|inserito|aggiunto|indicato)\s+(?:(?:una|un|delle|dei|degli|due|alcun\w+)\s+)?(?:cifr\w|numer\w|prezz\w|dat[oaie]|orari\w?|range|intervall\w|fasc\w{1,3}|valor\w|stim\w|import\w|tariff\w|indirizz\w)(?:\s+[\w€–-]+){0,6}?\s+che\s+non\b[^.!?\n]*|ho\s+(?:ri)?(?:verificato|controllato|corretto)\s+(?:e\s+(?:corretto|verificato|sistemato)\s+)?(?:tutto|i\s+fatti|la\s+risposta)(?=\s*[.!:]\s*(?:\S|\Z))|(?:ti\s+|vi\s+)?chiedo\s+scusa|mi\s+scuso|scusa(?:mi|te|temi)?(?:\s+(?:l['’]\s?|il\s+|la\s+|lo\s+)(?:error[ei]|sbaglio|svista|confusione|disguido|equivoco|imprecisione))?(?=\s*[,.!:;]|\s+(?:per|se)\b)|"
                    r"ho\s+(?:ri)?controllato\s+(?:di\s+nuovo|ancora(?:\s+una\s+volta)?|meglio|un['’]altra\s+volta)(?=\s*[.!:])|"
                    r"mi\s+dispiace(?=\s+(?:per|di\s+(?:aver|non\s+aver))\b)|errore\s+mio|(?:è\s+(?:stato\s+)?un\s+)?mio\s+errore|grazie\s+per\s+(?:la\s+(?:correzione|segnalazione|precisazione)|avermel[oa]\s+\w+)|"
                    r"you(?:['’]re|\s+are)\s+(?:\w+ly\s+)?right|(?:my\s+)?apologies|i\s+apologi[sz]e|i['’]m\s+sorry(?=\s+for\b)|sorry(?=\s*[,.!]|\s+for\b))"
                    r"(?:\s+(?:per|di|se|for|about)\b[^.!?,:;\n]*)?\s*[,.!:;–—-]*\s*(?:e\s+(?=(?:mi|ti|chiedo)\b))?")
# «Tienes toda la razón: me equivoqué al poner cifras que no salían de las fuentes. Aquí la respuesta corregida…», «Riscrivo usando solo i numeri che ho letto nelle fonti, senza aggiungere nulla di mio.»: la risposta di prima non l'ha vista nessuno (30/12/2026).
_SCUSE_DI_FUORI = re.compile(r"(?i)\A[\W_]*(?:(?:tienes|tiene|tenéis)\s+(?:toda\s+la\s+|mucha\s+)?razón|(?:me\s+)?disculp\w+|perdón|lo\s+siento|(?:vous\s+avez|tu\s+as)\s+(?:tout\s+à\s+fait\s+|entièrement\s+)?raison|(?:je\s+(?:m['’]excuse|suis\s+désolée?)|désolée?|toutes\s+mes\s+excuses)|"
                             r"(?:du\s+hast|sie\s+haben)\s+(?:völlig\s+|vollkommen\s+|absolut\s+)?recht|entschuldigung|(?:es\s+)?tut\s+mir\s+leid|(?:você\s+)?tem\s+(?:toda\s+a\s+)?razão|(?:peço\s+)?desculp\w+)\b")
_LA_RIFA = re.compile(r"(?i)\A[\W_]*(?:(?:aquí|aqui|voici|hier)\b[^.!?\n]{0,40}\b(?:corregid|corrig|korrigiert)\w*[^.!?:\n]*[.:!]|(?:me\s+equivoqu|je\s+me\s+suis\s+tromp|ich\s+habe\s+mich\s+(?:geirrt|vertan)|eu\s+errei)[^.!?\n]*[.!:]|"
                      r"(?:ri(?:scrivo|faccio|formulo)|correggo)\b[^.!?\n]{0,40}\b(?:usando|con|solo|soltanto|senza|tenendo)\b[^.!?\n]*[.:!]|ecco\s+(?:la\s+)?(?:risposta|versione)\s+(?:corretta|riscritta|rivista|sistemata|aggiornata)[^.!?:\n]*[.:!])[*_]{0,3}\s*")


# «Gli orari generali che ho scritto (19h30–23h) non vengono da nessuna delle pagine lette, li ho dedotti per abitudine e vanno tolti. Ecco la risposta corretta…» (AI vera, 31/12/2026).
_QUELLI_CHE_HO_SCRITTO = re.compile(r"(?i)\A[\W_]*(?:(?:il|lo|la|i|gli|le|quest[aeio]|quell[aeio]|quei|quegli)\s+|l['’]\s?)(?:[\w'’-]++\s+){1,4}che\s+(?:ho|avevo)\s+(?:scritto|messo|dato|riportato|indicato|inserito|aggiunto|citato)\b"
                                    r"(?:[^.!?\n]|\.(?=\d)){0,120}?\bnon\s+(?:sta|stanno|c['’]\s?(?:è|era|erano)|compar\w+|risult\w+|viene|vengono|proviene|provengono|deriva\w*)\b(?P<poi>(?:[^.!?\n]|\.(?=\d)){0,200})[.!:]\s*")
_VANNO_VIA = re.compile(r"(?i)\b(?:va|vanno)\s+(?:tolt|cancellat|corrett|eliminat)|\bl(?:[ieoa]\s+|['’]\s?)(?:ho\s+|avevo\s+)?(?:tolgo|cancello|elimino|correggo|tolt|cancellat|eliminat|dedott|inventat)")


def _senza_scuse_di_fuori(testo: str) -> str:
    """Le stesse scuse dette in un'altra lingua, e chi annuncia che riscrive: si toglie la frase, e solo se sotto resta la risposta."""
    resto = testo
    if m := _SCUSE_DI_FUORI.match(resto):
        fine = re.compile(r"[.!:\n]").search(resto, m.end())
        resto = resto[fine.end():] if fine and fine.end() < 260 else resto
    if (m := _QUELLI_CHE_HO_SCRITTO.match(resto)) and (_VANNO_VIA.search(m["poi"]) or _LA_RIFA.match(resto[m.end():])):   # un avviso per chi legge («non vengono dal sito ufficiale») resta
        resto = resto[m.end():]
    for _ in range(3):
        if not (m := _LA_RIFA.match(resto)):
            break
        resto = resto[m.end():]
    resto = resto.strip()
    return resto[:1].upper() + resto[1:] if resto != testo.strip() and _lettere(resto) > 40 else testo


_DAVVERO = re.compile(r"(?i)\A(?P<segni>[\W_]{0,6})(?:da (?:questo momento|ora|adesso)(?: in poi)?|adesso|ora|stavolta|questa volta)\s+ho\s+(?:davvero|veramente|effettivamente)\s+")   # «Da questo momento ho davvero verificato tre frigoriferi: …»
_SI_CORREGGE = re.compile(r"(?i)^\W*quell[ioae]\s+(?:l[ieoa]\s+)?(?:ho|avevo)\s+inventat|\b(?:ho\s+(?:solo|soltanto)\s+(?:scritto|detto|risposto)|non\s+(?:ho\s+(?:usato|chiamato)\s+(?:gli\s+|nessuno\s+|alcuno?\s+)?strument\w*|invento\b)|come\s+avrei\s+dovuto|avrei\s+dovuto|"
                          r"(?:risposta|messaggio|frase)\s+(?:precedente|di\s+prima)|ho\s+sbagliato|nessuno\s+strumento)|"
                          # «Hai ragione: ho scritto «+100–300 €», ma quella cifra non sta in nessuna delle pagine lette. La cancello e riporto solo i prezzi che ho letto.» (AI vera, 30/12/2026)
                          r"^\W*(?:ho|avevo)\s+(?:scritto|messo|dato|riportato|indicato|citato)\b[^.!?\n]{1,200}?\bnon\s+(?:sta|stanno|c['’]\s?(?:è|era)|compar\w+|risult\w+|è|era|erano|viene|vengono)\b[^.!?\n]{0,60}\b(?:pagin\w+|font[ei]|sit[oi]|ricerc\w+)\b|"
                          r"^\W*(?:l[aeoi]|quell[aeio])\s+(?:cancell|tolg|elimin|corregg|rimuov)\w+\b(?=[^.!?\n]{0,120}\b(?:riport|scriv|lasci|teng|ti\s+do|dò)\w*|[^\w\n]{0,3}\Z)|^\W*ecco\s+(?:la\s+verit\w*|la\s+situazione(?:\s+(?:reale|vera))?|come\s+stanno\s+le\s+cose)\W*$")
_SI_LAMENTA = re.compile(r"(?i)\b(?:non\s+(?:hai|l['’]hai|li\s+hai|le\s+hai|mi\s+hai|è|e'|va|funziona|era|erano|c['’]\w+|ho\s+chiesto|vedo|sembra)|sbagliat\w*|errat\w*|errore|ti\s+(?:avevo|ho)\s+(?:detto|chiesto)|"
                         r"avevo\s+(?:detto|chiesto)|bugi\w*|falso|ment\w*|ma\s+(?:cosa|che)|perch[eé]|didn['’]?t|wrong|not\s+(?:true|what|right))\b")


def senza_scuse(testo: str) -> str:
    """Via «Hai ragione, mi scuso. Non ho usato strumenti, ho solo scritto. Ecco la verità:»: resta quello che serve a chi legge. Solo in testa, e mai tutto."""
    if not isinstance(testo, str) or not _SCUSE.match(testo):
        return testo
    prima, a_capo, dopo = testo.strip().partition("\n\n")
    while (m := _SCUSE.match(prima)) and m.end():
        prima = prima[m.end():]
    frasi = [f for f in re.split(r"(?<=[.!?:…])\s+", prima) if f.strip()]
    while frasi and _SI_CORREGGE.search(frasi[0]):
        frasi.pop(0)
    if frasi:   # «Hai ragione: i dischi in tutto sono 24, non 60. Quello che hai già scritto è già in ordine»: il 60 l'aveva visto solo il controllo, e parla con lui (AI vera, 2/1/2027)
        frasi = [_NON_QUELLO.sub("", frasi[0], count=1), *(f for f in frasi[1:] if not _AL_RILETTORE.match(f))]
    prima = " ".join(frasi).strip()
    resto = _DAVVERO.sub(lambda m: m["segni"] + "Ho ", "\n\n".join(x for x in (prima[:1].upper() + prima[1:], dopo.strip() if a_capo else "") if x))
    return resto if len(re.sub(r"\W", "", resto)) > 5 else testo


_AL_RILETTORE = re.compile(r"(?i)\W{0,4}(?:quello|ciò|tutto quello|il resto) che hai (?:già )?(?:scritto|fatto|messo|detto|segnalato)\b[^.!?\n]{0,60}\b(?:in ordine|va bene(?: così)?|(?:è|e') (?:già )?(?:giusto|corretto|a posto))(?: (?:di|per) \w{3,15})?\W{0,4}\Z")
# «Devo ricalcolare tutto da capo con i numeri veri.», «Ora controllo ogni voce della fattura contro il preventivo.»: pensava a voce alta, e sotto c'era la risposta (AI vera, 2/1/2027)
_PENSA_A_VOCE = re.compile(r"(?i)(?:\A|(?<=\n\n))[ \t*_]{0,6}(?P<che>(?:(?:ok|bene|allora|quindi),?\s)?(?:(?:ora|adesso|prima)\s)?(?:devo\s(?:ri)?(?:calcol|controll|verific|confront)\w{1,5}|devo\sri(?:cont|somm)\w{1,5}|(?<=ora\s)(?:ri)?(?:controllo|calcolo|verifico|confronto)|(?<=adesso\s)(?:ri)?(?:controllo|calcolo|verifico|confronto))"
                           r"\s(?=[^.!?\n]{0,110}(?:\btutt[oaie]\b|\bogni\b|di nuovo|da capo))[^.!?\n]{1,120})[.:!…]{1,3}[ \t*_]{0,6}\n\n+(?=\S)")
_HA_RAGIONE = re.compile(r"(?i)(?:(?<=[.!?…]\s)|(?<=\n)|\A)(?P<via>\s{0,3}(?:il|questo|quel)\s+controllo\s+(?:automatico\s+)?(?:di\s+jack\s+)?(?:aveva|ha)\s+(?:\w+mente\s+)?ragione(?:\s+su\s+[^.:,!?\n]{1,40})?\s?[:.,!]\s{0,3})(?P<poi>\w?)")
_DEL_CONTROLLO = re.compile(r"(?i)\bcontroll[oi]\b")   # del controllo parla lui
_SI_RIPRENDE = re.compile(r"(?i)\A[^\n]{0,260}?[.!?…]\s{0,3}(?:(?:no|anzi|aspetta|ops|oops)\s?[,.:!]\s{0,3})?(?:(?:scusa(?:mi|te|temi)?|perdonami|pardon)\s?[,.:!]\s{0,3}(?:ho\s+(?:letto|scritto|detto|capito)\s+male|ho\s+sbagliato(?:\s+\w+){0,2}|"
                          r"mi\s+(?:correggo|sono\s+sbagliat[oa]))|mi\s+correggo)\s?[,.:!]\s{0,3}(?P<poi>\S)")


# Solo i conti: «ho sbagliato a cancellare il file: l'ho rimesso» l'utente lo deve sapere.
# «…contiene 10 pagine, e ho sbagliato a contare: vengono **5 fogli**, non 4»: il 4 lo sapeva solo il controllo di Jack (AI vera, 1/1/2027).
_HO_SBAGLIATO = re.compile(r"(?i)(?P<prima>[,;]?\s(?:e|ma|però|anche se)\s|\A|(?<=[.!?…]\s)|(?<=\n))(?:prima\s|scusa(?:mi)?,?\s)?(?:ho|avevo|mi\sero|mi\ssono)\ssbagliat[oa](?:\s(?:prima|(?:a|nel)\s(?:cont|calcol|somm|legg|ricopi|riport|scriver)\w{1,8}|(?:il|i|nel|la|le|nella)\s(?:cont[oi]|conteggi\w?|calcol[oi]|total[ei]|numer[oi]|somm[ae]|cifr[ae]))){0,2}\s?[:;.]\s{0,2}(?P<poi>[*_]{0,2}\w)")
_NON_QUELLO = re.compile(r"(?<=[\w*_]),?\s(?:e\s)?non\s(?:più\s)?[*_]{0,2}\d{1,6}(?:[.,]\d{1,3})?[*_]{0,2}(?:\s(?:€|euro|fogli|pagine|giorni|righe|ore|file))?(?=\s?(?:[.;\n]|\Z))")


def _senza_lo_sbaglio(testo: str) -> str:
    m = _HO_SBAGLIATO.search(testo)
    if not m:
        return testo
    poi = testo[m.start("poi"):]
    fine = next((i for i, c in enumerate(poi) if c == "\n" or c in ".!?" and poi[i + 1:i + 2] in ("", " ", "\n")), len(poi))
    frase = _NON_QUELLO.sub("", poi[:fine + 1], count=1)
    i = next((i for i, c in enumerate(frase) if c.isalpha()), 0)
    nuova = (testo[:m.start()].rstrip(" ,;") + ". " if m["prima"] else testo[:m.start()]) + frase[:i] + frase[i:i + 1].upper() + frase[i + 1:] + poi[fine + 1:]
    return nuova if _lettere(nuova) > 40 else testo


def _senza_ripensamenti(messages, testo: str, chiesto: str) -> str:
    """«Sono andati ieri i film? No, scusami, ho letto male: ecco i film di stasera», «Il controllo ha ragione: non ho scelto la data»: chi legge vuole quello che viene dopo (29/12/2026). Solo se
    in questa richiesta ha lavorato: in un dialogo chiesto da scrivere restano."""
    if len(testo) > 20_000 or "```" in testo or not _usati(_di_adesso(messages, chiesto)):
        return testo
    if (m := _SI_RIPRENDE.match(testo)) and _lettere(testo[m.start("poi"):]) > 40 and not _SI_LAMENTA.search(chiesto[:1000]) and not _UN_TESTO_SUO.search(chiesto[:1000]):   # due robot che si parlano (30/12/2026)
        testo = m["poi"].upper() + testo[m.end():]
    if not re.search(r"(?i)sbagliat", chiesto) and not _UN_TESTO_SUO.search(chiesto[:1000]) and _dopo_un_controllo(messages):   # «Caro Ugo, ho sbagliato: dovevo avvisarti» e' la lettera che voleva
        testo = _senza_lo_sbaglio(testo)
    if (m := _PENSA_A_VOCE.search(testo)) and not _UN_TESTO_SUO.search(chiesto[:1000]) and _dopo_un_controllo(messages) and _lettere(testo[:m.start()] + testo[m.end():]) > 40 and not re.search(r"\?[*_ ]{0,4}(?:\n|\Z)", testo[m.end():][:300]) \
            and not any(isinstance(x, dict) and x.get("role") in ("tool", "user") and m["che"].strip() in str(x.get("content") or "") for x in messages or ()):   # «Devo fare il pane per domenica» e' la prima riga del suo diario
        testo = testo[:m.start()] + testo[m.end():]
    return testo if _DEL_CONTROLLO.search(chiesto) else _HA_RAGIONE.sub(lambda m: re.match(r"\s*", m["via"])[0] + m["poi"].upper(), testo)


def _dopo_un_controllo(messages) -> bool:
    """L'ultima parola prima di questa risposta l'ha detta un controllo di Jack, e l'utente non si era lamentato di niente («non l'hai chiuso!»: li' «hai ragione» ci sta)."""
    sue = [m["content"] for m in messages or () if isinstance(m, dict) and m.get("role") == "user" and isinstance(m.get("content"), str)
           and (m["content"].startswith(CONTROLLO) or _RILETTO in m["content"][:200] or not _NOTA.match(m["content"]))]   # dopo uno strumento in fondo c'e' il quaderno: con lui «Il controllo ha ragione: …» restava (29/12/2026)
    dal_controllo = lambda t: t.startswith(CONTROLLO) or _RILETTO in t[:200]  # noqa: E731
    lui = next((t for t in reversed(sue) if not dal_controllo(t)), "")
    return bool(sue) and dal_controllo(sue[-1]) and not _SI_LAMENTA.search(re.split(r"\n\n[\[(]", lui, maxsplit=1)[0][:1000])   # senza le schede che gli mette in fondo l'app: «sbagliato» era scritto li' (30/12/2026)


# Il suo, e non quello di scuola: «- Italiano (quaderno a righe)» e «Stato del notebook: acceso» perdevano un pezzo (30/12/2026).
_QUADERNO = re.compile(r"(?im)^[ \t]*(?:[#*_>\-]+[ \t]*)?(?:riassunto|riepilogo|stato|situazione|summary)\b[^\n]{0,60}\b(?:(?:dal|del|nel|sul|secondo il|mio) quaderno(?: di lavoro)?|quaderno di lavoro|(?:from (?:the|my)|working|work) notebook)\b[^\w\n]{0,12}\n+|"
                       r"(?<![ \t])[ \t]*\((?:(?:[^()\n]{0,80}\b)?quaderno di lavoro\b[^()\n]{0,80}|(?:[^()\n]{0,40}\b)?(?:dal(?: mio)?|vedi(?: il)?|come da|secondo il) quaderno\s?)\)")
_OBIETTIVO = re.compile(r"(?i)^[\W_]*(?:l['’])?obiettivo\s+(?:è\s+)?(?:gi[àa]\s+)?(?:stato\s+)?(?:completat|raggiunt|compiut|conseguit|terminat)[oa]\s*[*_]*\s*[:.!,–—-]+\s*")
# «✓ hai già letto il prezzo: costa 6,50 €»: risponde al suo quaderno, che le cose fatte le segna cosi', e non a chi ha chiesto. «✅ Ho già scritto la lista: la trovi sopra», «✅ Hai già trovato casa: ora il mutuo»
# lo dicono a lui (30/12/2026).
_GIA_FATTO = re.compile(r"(?i)[✓✔☑✅][*_ \t]*(?:l['’])?(?:hai|ho|abbiamo)\s{1,3}gi[àa]\s{1,3}(?:lett|vist|apert|guardat|controllat|cercat|trovat|cliccat|verificat|visitat|raccolt|ottenut|recuperat)[oaie](?:\s{1,3}[^\s:.,;!?\d]{1,30}){0,3}\s{1,3}(?:l['’])?"
                        r"(?:prezz|orari|pagin|sit[oi]\b|elenc|indirizz|numer|dat[aioe]\b|telefon|tabell|file\b|fogli|document|articol|risultat|informazion|contenut|sched|righ|regol|condizion|requisit|scadenz|tariff|cost[oi]\b|link\b|cartell|finestr)\w{0,6}"
                        r"(?:\s{1,3}[^\s:.,;!?\d]{1,30}){0,4}\s{0,3}:\s{0,3}(?!(?:l[oaie]|ti|ne|è|sono|sta|stanno)\s)")
_SPUNTA = re.compile(r"(?m)(?:^|(?<=[.!?»\"”)]\s))[✓✔☑✅]\s*(?P<lettera>\w?)")
_FATTO = re.compile(r"^\W*(?:Done|Finished|Completed|All done)\s*[.!:]\s+")
_PAROLE_ITALIANE = re.compile(r"(?i)\b(?:il|lo|la|gli|le|è|sono|non|del|della|che|di|una?|adesso|ora)\b")


# «Il quaderno di lavoro dice che la risposta è già completa: quanto costa e quali documenti.» (AI vera, 30/12/2026). Se dentro c'e' un numero resta quello che dice.
_LO_DICE_IL_QUADERNO = re.compile(r"(?im)(?:^|(?<=[.!?]\s))[ \t*_>-]{0,6}(?:(?:anche\s|come\s(?:dice|riporta|mostra)\s)?il\s(?:mio\s)?quaderno(?:\sdi\slavoro)?\s(?:dice|riporta|mostra|conferma|indica|segna|riassume|elenca|segnala)|(?:secondo\sil|nel|dal|stando\sal)\s(?:mio\s)?quaderno\sdi\slavoro)\b"
                                  r"[\s,:]{0,3}(?:che\s)?(?P<resto>[^.!?\n]{0,400}(?:[.!?]{1,3}|(?=\n)|\Z)[ \t]{0,3})")
# «Questi sono i soli recapiti reali presenti nei siti letti; nessun numero è stato inventato a memoria.»: risponde al controllo di Jack, che l'utente non ha visto (AI vera, 30/12/2026).
_LO_GIURA = re.compile(r"(?im)(?:^|(?<=[.!?]\s))(?=[^.!?\n]{0,200}\b(?:(?:nessun[oa]?|nulla|niente)\b[^.!?\n]{0,60}\b(?:inventat[oaie]|a memoria)|non (?:ho|sono|è|li ho|le ho)\b[^.!?\n]{0,30}\b(?:inventat[oaie]|a memoria)|"
                       r"(?:dat[oi]|numer[oi]|recapit[oi]|contatt[oi]|prezz[oi]|orari) (?:reali|ver[oi]|effettiv[oi]) (?:presenti|scritt[oi]|trovat[oi]|lett[oi])\b))[^.!?\n\d]{10,300}(?:[.!?]{1,3}|(?=\n)|\Z)[ \t]{0,3}")


def senza_giuramenti(messages, testo: str, chiesto: str) -> str:
    if "```" in testo or not _fermata_prima(messages) or not _LO_GIURA.search(testo) or re.search(r"(?i)memoria|invent", chiesto) or _UN_TESTO_SUO.search(chiesto):
        return testo
    fuori = re.sub(r"\n{3,}", "\n\n", _LO_GIURA.sub("", testo)).strip()
    return fuori if _lettere(fuori) > 40 else testo


def senza_quaderno(testo: str, chiesto: str = "") -> str:
    """Il quaderno di lavoro e' un foglio di Jack: «Riassunto (dal quaderno di lavoro):», «L'obiettivo è completato:» a chi legge non dicono niente (24/12/2026)."""
    if "```" in testo or re.search(r"(?i)quaderno|obiettiv|notebook", chiesto):
        return testo
    fuori = _LO_DICE_IL_QUADERNO.sub(lambda m: m["resto"][:1].upper() + m["resto"][1:] if re.search(r"\d", m["resto"]) else "", _QUADERNO.sub("", testo))
    fuori = _OBIETTIVO.sub("", fuori, count=1)
    if _GIA_FATTO.search(fuori):
        fuori = _SPUNTA.sub(lambda m: m["lettera"].upper(), _GIA_FATTO.sub("✓ ", fuori))
    if (m := _FATTO.match(fuori)) and len(_PAROLE_ITALIANE.findall(fuori[m.end():][:200])) >= 2:
        fuori = "Fatto. " + fuori[m.end():]
    if fuori == testo:
        return testo
    fuori = fuori.strip()
    i = next((i for i, c in enumerate(fuori) if c.isalpha()), 0)
    return fuori[:i] + fuori[i:i + 1].upper() + fuori[i + 1:] if len(re.sub(r"\W", "", fuori)) > 5 else testo


# «**Azione eseguita:** `pc_clicca_elemento "2026/118"`», «L'ho verificato davvero con lo strumento, non ho inventato nulla», «Da pagare [cursore qui]»: come lavora Jack a chi legge non serve.
_ARNESE = re.compile(r"\bpc_[a-z]{3,20}(?:_[a-z]{2,20}){0,3}\b")
_COL_SUO_ARNESE = re.compile(r"(?i)\s{0,3}(?:,\s?)?\b(?:usando|utilizzando|con|tramite|attraverso|mediante|using|with|via)\s(?:(?:lo|il|the)\s)?(?:(?:strumento|comando|funzione|tool)\s)?[*`«]{0,3}pc_[a-z_]{3,40}[*`»]{0,3}|"
                             r"\s{0,3}\([*`]{0,3}pc_[a-z_]{3,40}[*`]{0,3}\)")
_SI_DIFENDE = re.compile(r"(?i)(?:non\s+(?:ho|mi\s+sono)\s+inventat|(?:verificat|controllat)\w{0,3}\s+(?:davvero\s+|veramente\s+)?(?:con|tramite|usando)\s+(?:lo|gli|uno|il\s+mio|i\s+miei)\s+strument)")
# «Noi strumenti hanno sovrascritto il file (con `azione=scrivi` e `sostituisci=true`)»: i dati della chiamata, e chi l'ha fatta (24/12/2026)
_COI_SUOI_DATI = re.compile(r"(?i)\s{0,3}\((?:con|usando|with|using)?\s{0,2}[`*«]{0,2}(?:azione|sostituisci|in_fondo|salva_in|mi_aspetto|porta_davanti|spiegazione)\s?[=:]\s?[^()\n]{1,120}\)")
_GLI_STRUMENTI = re.compile(r"(?i)\b(?:gli|noi|i\s+(?:miei|nostri))\s+strumenti\s+(?:hanno|ho|abbiamo)\s")
_DEFINITIVA = re.compile(r"(?i)\brisposta\s+(?:definitiva|finale|conclusiva|diretta|(?:per\s+l|all)['’]utente)\b[*_ \t]{0,6}:[*_ \t]{0,6}\n{0,3}|\bfinal\s+answer\b[*_ \t]{0,6}:[*_ \t]{0,6}\n{0,3}")


def senza_eco(testo: str, chiesto: str) -> str:
    """La domanda ripetuta parola per parola in testa alla risposta: chi l'ha scritta la sa gia' (24/12/2026)."""
    prima, _, resto = testo.strip().partition("\n")
    mia, sua = (re.sub(r"\W+", " ", t).strip().lower() for t in (prima[:2000], chiesto.strip().partition("\n")[0][:2000]))
    return resto.strip() if len(mia) >= 25 and mia == sua and len(resto.strip()) > 1 else testo


# Da qui in poi non sono parole dell'utente: la nota che apre una tappa (tappe.py), le finestre aperte, un controllo attaccato alla domanda. Parlano di strumenti e di «utente».
_IN_FONDO = re.compile(r"\n\n(?:\[Nota dell'app: tappe\.|\[Nota automatica, non dell['’]utente|\(Dal(?:l['’]app| computer), non dall['’]utente: |\(Controllo automatico di Jack\b)")


def _di_adesso(messages, chiesto: str) -> list[dict]:
    """Quello che e' successo dopo l'ultima richiesta."""
    messages = messages or []
    return next((messages[i + 1:] for i in range(len(messages) - 1, -1, -1) if messages[i].get("role") == "user" and isinstance(messages[i].get("content"), str)
                 and _IN_FONDO.split(messages[i]["content"], maxsplit=1)[0] == _IN_FONDO.split(chiesto, maxsplit=1)[0]), [])


def _usati(adesso: list[dict]) -> set[str]:
    return {(c.get("function") or {}).get("name") or "" for m in adesso for c in m.get("tool_calls") or () if isinstance(c, dict)}


def _anche_gli_altri(testo: str, chiesto: str, usati, letto: str) -> tuple[re.Pattern, re.Pattern]:
    """«- **ricerca_web:** funziona solo a metà» (28/12/2026): il nome di un altro strumento di Jack. Se sta nella domanda o in quello che ha letto e' una funzione del progetto di chi scrive, e resta."""
    altri = sorted(n for n in set(re.findall(r"\b[a-z]+(?:_[a-z]+)+\b", testo[:20_000])) if n in chiamate_scritte.NOMI and not n.startswith("pc_") and not re.search(r"file|cartella|comando|codice", n) and n not in chiesto and n not in letto)
    if not altri or not usati:
        return _ARNESE, _COL_SUO_ARNESE
    uno = "|".join(altri)
    return re.compile(rf"{_ARNESE.pattern}|\b(?:{uno})\b"), re.compile(_COL_SUO_ARNESE.pattern.replace("pc_[a-z_]{3,40}", f"(?:pc_[a-z_]{{3,40}}|{uno})"))


_NON_LO_HO = re.compile(r"(?i)\bnon\s+(?:vedo|trovo|ho|c['’]è)\s+(?:questo|quello|quel|lo|nessuno|uno)\s+strumento\b[^.!?\n]{0,40}\b(?:elenco|lista|disposizione)\b")


def senza_arnesi(testo: str, chiesto: str = "", usati=(), letto: str = "") -> str:
    """Via i nomi degli strumenti e i giuramenti. Se l'AI ha segnato lei la «Risposta definitiva» e prima raccontava i suoi gesti, resta quella."""
    if {"pc_file_cambia", "pc_foglio"} & set(usati) and len(testo) < 200 and "/" in (file := testo.strip(" \n\t*_`«»\".✓✔☑✅")) and re.search(r"\.\w{2,5}$", file) and not re.search(r"[\n:;,?!]|\s[a-zàèéìòù]{1,3}\s", file):
        return f"Fatto: **{file}**"   # ha risposto col nome del file e basta
    fuori = re.sub(r"[ \t]*\[cursore qui\]", "", testo)
    if re.search(r"(?i)\bpc_|strument", chiesto):
        return fuori
    if _ARNESE.search(fuori):
        fuori = chiamate_scritte.HO_USATO.sub("", chiamate_scritte.senza_dati_detti(fuori))
    if "```" in fuori:   # il codice resta com'e'; sopra e sotto no: «apro la pagina con `pc_finestre`» sotto a una tabella (28/12/2026)
        pezzi = re.split(r"(```.*?```)", fuori, flags=re.S)
        if len(pezzi) < 3 or "```" in "".join(pezzi[::2]):
            return fuori
        spazi = lambda p: (p[:len(p) - len(p.lstrip())], p[len(p.rstrip()):])  # noqa: E731
        return "".join(p if i % 2 or not _ARNESE.search(p) else spazi(p)[0] + senza_arnesi(p, chiesto, usati, letto).strip() + spazi(p)[1] for i, p in enumerate(pezzi))
    arnese, col_suo = _anche_gli_altri(fuori, chiesto, usati, letto)
    if (m := _DEFINITIVA.search(fuori)) and arnese.search(fuori[:m.start()]) and len(re.sub(r"\W", "", fuori[m.end():])) > 20:
        fuori = fuori[m.end():]
    # la riga che lo nomina va via; se nella stessa riga ci sono altre frasi, restano quelle
    restano = lambda r: " ".join(f for f in re.split(r"(?<=[.!?])\s", r) if not arnese.search(f) and len(re.sub(r"\W", "", f)) > 8)  # noqa: E731
    righe = [x for r in col_suo.sub("", fuori).split("\n") if (x := r if not arnese.search(r) else restano(r)) or not r.strip()]
    sul_pc = any(str(u).startswith("pc_") for u in usati)
    via = lambda f: _SI_DIFENDE.search(f) or sul_pc and (_GLI_STRUMENTI.search(f) or _NON_LO_HO.search(f))  # noqa: E731
    righe = ["".join(f for f in re.split(r"(?<=[.!?])(?=\s)", r) if not via(f)).lstrip(" ") if via(r) else r for r in (_COI_SUOI_DATI.sub("", r) if sul_pc else r for r in righe)]
    fuori = re.sub(r"\n{3,}", "\n\n", "\n".join(righe)).strip()
    if testo.lstrip()[:1].isupper() and fuori[:1].islower() and not testo.lstrip().startswith(fuori[:12]):   # «Usando pc_browser_clicca ho visto che…»: adesso la frase comincia di li'
        fuori = fuori[:1].upper() + fuori[1:]
    return fuori if len(re.sub(r"\W", "", fuori)) > 5 else testo


# «L'utente può leggerlo», detto a chi legge. Solo verbi che si voltano senza sbagliare: nella frase non ci devono essere «suo» o «si», che resterebbero in terza persona.
_DEL_TU = {"può": "puoi", "puo'": "puoi", "potrà": "potrai", "potrebbe": "potresti", "vuole": "vuoi", "voleva": "volevi", "vorrebbe": "vorresti", "deve": "devi", "dovrà": "dovrai",
           "dovrebbe": "dovresti", "ha": "hai", "aveva": "avevi", "avrà": "avrai", "trova": "trovi", "troverà": "troverai", "vede": "vedi", "vedrà": "vedrai",
           # viste nelle risposte vere delle prove (26/12/2026): «se l'utente insiste», «quando l'utente lo aprirà», «una volta che l'utente mi invia la foto»
           "chiede": "chiedi", "chiederà": "chiederai", "chiedeva": "chiedevi", "insiste": "insisti", "conferma": "confermi", "confermerà": "confermerai", "confermi": "confermi", "dà": "dai", "darà": "darai",
           "dice": "dici", "dirà": "dirai", "invia": "invii", "invierà": "invierai", "invii": "invii", "manda": "mandi", "manderà": "manderai", "apre": "apri", "aprirà": "aprirai", "preme": "premi", "usa": "usi",
           "userà": "userai", "conosce": "conosci", "sa": "sai", "sarà": "sarai", "sta": "stai", "stava": "stavi", "è": "sei", "era": "eri", "clicca": "clicchi", "sceglie": "scegli", "sceglierà": "sceglierai",
           "scrive": "scrivi", "scriverà": "scriverai", "riceve": "ricevi", "riceverà": "riceverai", "decide": "decidi", "deciderà": "deciderai", "risponde": "rispondi", "risponderà": "risponderai", "paga": "paghi",
           "rimuove": "rimuovi", "toglie": "togli", "chiude": "chiudi", "chiuderà": "chiuderai", "scarica": "scarichi", "controlla": "controlli", "preferisce": "preferisci", "indica": "indichi", "desidera": "desideri",
           "tornerà": "tornerai", "torna": "torni", "cerca": "cerchi", "legge": "leggi", "leggerà": "leggerai"}
_L_UTENTE = re.compile(r"\b(?P<l>[Ll])['’]utente\s+(?P<in_mezzo>(?:(?:mi|me|lo|la|li|le|ne|ci|non|ora|adesso|poi|già|gia'|ancora|anche|stesso)\s+){0,3})(?P<verbo>" + "|".join(sorted(map(re.escape, _DEL_TU), key=len, reverse=True)) + r")(?!\w)")
_DELL_UTENTE = re.compile(r"\b(?P<art>il|lo|la|i|gli|le|(?:su|ne|da|a|de)(?:l|llo|lla|i|gli|lle)|del|dal|al|sul|nel)\s+(?P<cosa>[^\W\d_]{2,20})\s+dell['’]utente\b", re.I)
_TERZA = re.compile(r"(?i)\b(?:su[oaei]|suoi|loro|sé|si|gli(?! (?:orari|altri|stessi|ultimi|appuntamenti|spettacoli|eventi|ordini|indirizzi|allegati|articoli|acquisti|aggiornamenti|errori|sconti|esami|anni)\b))\b")   # «gli orari» e' un articolo
_ANCHE_D_ALTRI = {"è", "era", "ha", "aveva", "avrà", "sa", "sta", "stava", "sarà", "trova", "torna", "tornerà"}   # «… e sarà pronto domani»: il soggetto puo' essere un altro
_VERBI_SUOI = "|".join(sorted(map(re.escape, set(_DEL_TU) - _ANCHE_D_ALTRI), key=len, reverse=True))
_E_POI = re.compile(r"(?P<prima>\b(?:e|ed|o|oppure)\s+(?:(?:mi|me|lo|la|li|le|ne|ci|non|poi)\s+){0,2})(?P<verbo>" + _VERBI_SUOI + r")(?!\w)|(?P<virgola>,\s+)(?P<deve>deve|può|dovrà|potrà)(?=\s+(?:\w{2,20}(?:mi|mel[oaie])|dir[lm]\w{1,3}|(?:specificar|indicar|sceglier)\w{0,3})\b)")
_QUANDO_VUOLE = re.compile(r"(?i)\b(quando|se|come|dove|cosa|quello che)\s+(vuole|vorrebbe|desidera|preferisce|può|deve)(?!\w)")
_CHE_TU = re.compile(r"\b(?P<che>[Cc]he|[Pp]urché|[Aa]ffinché|[Ff]inché|[Nn]el caso) l['’]utente(?P<poi>\s+(?:(?:non|mi|me|ce|ci|lo|la|li|le|ne|ora|adesso)\s+){0,3}(?:abbia|sia|voglia|possa|debba|sappia|intenda|scelga|apra|confermi|decida|preferisca|dica|faccia|"
                     r"vada|dia|scriva|chieda|metta|prenda|legga|veda|risponda|indichi|clicchi|completi|acceda|entri|inserisca|mandi|invii|paghi|chiuda|accetti|specifichi)(?!\w))")
_VOLEVA = re.compile(r"\A\s{0,3}[*_]{0,3}L['’]utente\s+(?:mi\s+)?(?:voleva|cercava|chiedeva|aveva chiesto)\b")
_DI_LUI = re.compile(r"(?i)\bgli (?=(?:interessa(?:no)?|piace|piacciono|serv(?:e|ono)|convien(?:e|gono)|va bene|vanno bene)\b)")
_ME_LO_DICE = re.compile(r"(?i)\b(?P<quando>(?:appena|quando|se|finché|una volta che)\s+(?:(?:mi|me|ce|ci|lo|la|li|le|ne|non)\s+){0,3})(?P<verbo>vuole|vorrebbe|preferisce|desidera|dice|conferma|indica|sceglie)(?!\w)")
# «L'utente non deve fare nulla: gli ho già mostrato tutto», «L'utente deve accedere con la sua password»: il soggetto e' chi legge, e anche «gli» e «sua» sono i suoi (AI vera, 30/12/2026)
_L_UTENTE_FA = re.compile(r"\A[\s*_>-]{0,6}(?:se |quando |ora |adesso )?l['’]utente\s", re.I)
_GLI_HO = re.compile(r"\b(?P<g>[Gg])li (?=(?:ho|abbiamo|avevo) (?:già |gia' |appena |anche )?(?:mostrat|dett|dat|scritt|elencat|indicat|mess|rispost|spiegat|chiest|lasciat|mandat|preparat)[oaie]\b)")
_LE_SUE_COSE = re.compile(r"\b(?P<v>[Ss]u(?:a|o|e|oi)) (?=(?:password|account|profilo|codic[ei]|credenziali|spid|cie|telefono|cellulare|e-?mail|posta|carta|area|pagina|computer|pc|browser|città|indirizzo|dati|prenotazion[ei]|ordin[ei]|carrello|abbonamento|scelta|risposta|conferma)\b)", re.I)
_SE_VUOLE_DEVE = re.compile(r"\A(?P<prima>\s*Se vuoi(?: (?!(?:il|lo|la|i|gli|le|un|uno|una|deve|può)\b)[^\s.,;:!?]{1,30}){1,5},? )(?P<deve>deve|può|dovrà|potrà)(?!\w)")
_A_LUI = {"dall": "da te", "all": "a te", "per l": "per te", "con l": "con te"}
_PER_L_UTENTE = re.compile(r"(?i)(?<!risposta )(?<!messaggio )(?<!chiedi )(?<!citarla )(?<!citarlo )\b(?P<come>dall|all|per l|con l)['’]utente\b(?P<poi>[:*_ ]{1,6}(?:come|cosa|che cosa|se|quale|quali|quando|dove|quanto|quant[ie])\s+(?P<verbo>" + _VERBI_SUOI + r")(?!\w))?")
_IO_A_LUI = re.compile(r"(?i)\b(?P<verbo>propongo|chiedo|chiederò|consiglio|suggerisco|segnalo|segnalerò|dico|dirò|ricordo|lascio|serve|servono|servirà)\s+all['’]utente\b(?=[:*_ ]{0,6}(?P<poi>))")


_LO_FA_CHI_LEGGE = re.compile(r"(?i)\b(?:puoi|potresti|dovresti|devi|rispond\w{0,8}|scriv\w{0,8}|digli|mand\w{0,8}|invi\w{0,8}|spieg\w{0,8}|chiedi|avvisa\w{0,4})\b[^.!?\n]{0,80}\b(?:all|dall|per l|con l)['’]utente")


def _a_te(frase: str) -> str:
    """«Chiedo all'utente: cosa vuole?»: ti chiedo cosa vuoi."""
    grande = lambda t, come: t[0].upper() + t[1:] if come[0].isupper() else t  # noqa: E731
    verbo = lambda t: re.sub(r"\A([:*_ ]{1,6}(?:come|cosa|che cosa|se|quale|quali|quando|dove|quanto|quant[ie])\s+)(" + _VERBI_SUOI + r")(?!\w)", lambda v: v[1] + _DEL_TU[v[2]], t)  # noqa: E731
    m = _IO_A_LUI.search(frase)
    if m:
        detto = m["verbo"].lower()
        frase = frase[:m.start()] + grande("ti " + detto, m["verbo"]) + verbo(frase[m.end():])
    if _LO_FA_CHI_LEGGE.search(frase):   # «Puoi rispondere all'utente che il pacco è partito»: e' un suo cliente
        return frase
    return _PER_L_UTENTE.sub(lambda v: grande(_A_LUI[v["come"].lower()], v["come"]) + (verbo(v["poi"]) if v["poi"] else ""), frase)


def _tuo(m: re.Match) -> str:
    art = m["art"].lower()
    tuo = "tuoi" if re.search(r"(?:i|gli)$", art) else "tue" if art.endswith("le") else "tua" if art.endswith("la") else "tuo"
    return f"{'il' if art == 'lo' and m['art'].islower() else 'Il' if art == 'lo' else 'i' if m['art'] == 'gli' else m['art']} {tuo} {m['cosa']}"


_FERMATO = re.compile(r"L['’]utente ti ha fermato\b")
_COME_VUOLE = re.compile(r"\b((?:[Cc]ome|[Cc]osa|[Ss]e) )(vuole|preferisce|desidera)(?= (?:proseguire|continuare|procedere|andare avanti|fare|che))")   # «Come vuole proseguire?», copiato dalla nota


# «L'utente mi ha chiesto solo informazioni»: con quel «mi» parla di chi legge, anche se non ha toccato il PC (AI vera, 30/12/2026).
_MI_HA = re.compile(r"\b(?P<l>[Ll])['’]utente (?P<non>non )?mi (?P<v>ha|aveva|chiede|dice|scrive)\b")
_E_TU = {"ha": "hai", "aveva": "avevi", "chiede": "chiedi", "dice": "dici", "scrive": "scrivi"}


def del_tu(messages, testo: str, chiesto: str = "") -> str:
    """Finito un lavoro sul PC certe AI raccontano com'e' andata a qualcun altro: «L'utente mi ha chiesto di aprirlo». Se di utenti parla lui, o quella frase sta in quello che ha letto, resta."""
    if _FERMATO.search(" ".join(str(m.get("content"))[:200] for m in (messages or ())[-4:] if isinstance(m, dict) and m.get("role") == "user")):
        testo = _COME_VUOLE.sub(lambda m: m[1] + _DEL_TU[m[2]], testo)
    if "utente" not in testo or "```" in testo or re.search(r"(?i)\butent", chiesto):
        return testo
    adesso = _di_adesso(messages, chiesto)
    if not any(n.startswith("pc_") for n in _usati(adesso)):
        return _MI_HA.sub(lambda m: (("Non mi " if m["non"] else "Mi ") if m["l"] == "L" else ("non mi " if m["non"] else "mi ")) + _E_TU[m["v"]], testo)
    letto = " ".join(" ".join(per_intero.di(m["content"]) for m in adesso if m.get("role") == "tool" and isinstance(m.get("content"), str)).lower().split())
    pezzi = re.split(r"(?<=[.!?])(?=\s)|(?=\n)", testo)
    di_lui = False   # «L'utente non ha ancora scelto. Appena me lo dice…»: da qui in poi «lui» e' chi legge
    for i, frase in enumerate(pezzi):
        if _VOLEVA.match(frase) and " ".join(frase.lower().split())[:60] not in letto and _lettere("".join(pezzi[:i] + pezzi[i + 1:])) > 40:   # «L'utente voleva gli orari, non riempire un modulo.»: se lo dice da sola
            pezzi[i], di_lui = "", True
            continue
        if (m := _CHE_TU.search(frase)) and " ".join(m[0].lower().split()) not in letto:
            frase, di_lui = frase[:m.start()] + f"{m['che']} tu{m['poi']}" + frase[m.end():], True
        if di_lui:
            frase = _ME_LO_DICE.sub(lambda v: v["quando"] + _DEL_TU[v["verbo"].lower()], _DI_LUI.sub(lambda v: "Ti " if v[0][0] == "G" else "ti ", frase))
            frase = re.sub(r"\b([Ss]ta|[Tt]occa|[Ss]petta) a lui\b", r"\1 a te", _SE_VUOLE_DEVE.sub(lambda v: v["prima"] + _DEL_TU[v["deve"]], frase))
        if _L_UTENTE_FA.match(frase) and " ".join(frase.lower().split())[:60] not in letto:
            frase = _LE_SUE_COSE.sub(lambda v: v["v"][0].translate({83: "T", 115: "t"}) + v["v"][1:] + " ", _GLI_HO.sub(lambda v: "Ti " if v["g"] == "G" else "ti ", frase))
        if not _TERZA.search(frase) and not any(" ".join(frase[x.start():x.end() + 14].lower().split()) in letto for x in _PER_L_UTENTE.finditer(frase)):
            frase = _a_te(frase)
        m = _L_UTENTE.search(frase)
        if m and " ".join(frase[m.start():m.end() + 14].lower().split()) in letto:
            continue
        if m and not _TERZA.search(frase[m.end():]):
            detto = m["in_mezzo"] + _DEL_TU[m["verbo"]]
            # «se l'utente chiede altri dettagli o vuole annullare»: tutti e due i verbi. Dopo un altro soggetto («e il programma ha chiuso») no: li' davanti c'e' il nome.
            frase = frase[:m.start()] + (detto[0].upper() if m["l"] == "L" else detto[0]) + detto[1:] + _E_POI.sub(lambda v: (v["prima"] or v["virgola"]) + _DEL_TU[v["verbo"] or v["deve"]], _QUANDO_VUOLE.sub(lambda v: f"{v[1]} {_DEL_TU[v[2].lower()]}", frase[m.end():]), count=1)
            di_lui = True
        pezzi[i] = _DELL_UTENTE.sub(_tuo, frase).replace("tocca all'utente", "tocca a te").replace("tocca all’utente", "tocca a te")
    return "".join(pezzi).strip() if not pezzi[0] else "".join(pezzi)


# Quello che l'app aggiunge da sola parla col ruolo dell'utente: QUADERNO DI LAVORO (nota automatica…), PROBLEMA (nota automatica…). La richiesta e' prima.
# «[Nota automatica, non dell'utente.] Prima di rispondere, un controllo ha riletto…» (controllo_finale.py) passava per una domanda sua: da li' in poi l'app non sapeva piu' che cosa aveva chiesto (29/12/2026).
_NOTA = re.compile(r"(?i)^\W*(?:controllo automatico|nota automatica, non dell['’]utente\.\]|[\w' ]{0,30}\(nota automatica)")


def e_una_nota(testo) -> bool:
    """L'ha scritto l'app, non l'utente: il quaderno, un problema da risolvere."""
    return bool(_NOTA.match(testo)) if isinstance(testo, str) else False


# «(Era scritto 19:15 invece che 18:30 come dicevi prima, ma il risultato è questo.)»: quella risposta l'ha fermata un controllo, e l'utente non l'ha mai vista (24/12/2026).
_COME_PRIMA = (r"(?:come|che|di quanto|da quanto|quanto|rispetto a quanto) (?:(?:ti|vi|mi|le|gli) )?(?:dicevi|dicevo|diceva|avevi detto|(?:avevo|ho) (?:gi[aà] )?(?:detto|scritto|indicato|risposto|riportato)|"
               r"scritto|detto|indicato|riportato) (?:prima|in precedenza|precedentemente|poco fa)|(?:nella |la )?(?:mia )?risposta (?:precedente|di prima)|"
               r"(?:as|than) i (?:said|wrote|told you) (?:before|earlier|previously)|(?:my |the )?previous (?:answer|reply|response)")
_TRA_PARENTESI = re.compile(rf"(?i)[ \t]*\((?=[^()\n]{{0,300}}\b(?:{_COME_PRIMA})\b)[^()\n]{{1,400}}\)")
_IN_CODA = re.compile(rf"(?i),?\s+(?:non|e non|invece (?:che|di)|anzich[eé]|not|instead of)\s(?:[^.!?;:()\n]|(?<=\d)[.:](?=\d)){{1,80}}?\s(?:{_COME_PRIMA})\b(?=\s*(?:[.!?]|$))")


def _fermata_prima(messages) -> bool:
    """In questa richiesta un controllo di Jack ha gia' fermato una risposta (dopo puo' aver usato gli strumenti), e l'utente non si era lamentato di niente."""
    fermata = False
    for m in reversed(messages or ()):
        detto = m.get("content") if isinstance(m, dict) and m.get("role") == "user" else None
        if not isinstance(detto, str):
            continue
        if detto.startswith(CONTROLLO):
            fermata = True
        elif not _NOTA.match(detto):
            return fermata and not _SI_LAMENTA.search(detto[:1000])
    return fermata


def senza_quella_di_prima(testo: str) -> str:
    """Via il confronto con una risposta che l'utente non ha visto. Il resto della frase, dove sta quello che gli serve, resta."""
    fuori = _IN_CODA.sub("", _TRA_PARENTESI.sub("", testo))
    return re.sub(r"\n{3,}", "\n\n", fuori).strip() if fuori.strip() and fuori != testo else testo


# «Non scrivere link.», «Digli dov'e'; non rifarlo e non spostarlo.»: quello che l'app dice a Jack insieme al risultato. Il 25/12/2026 una risposta intera era quella nota, parola per parola.
# Un elenco chiuso: «Rispondi entro il 10 gennaio», in una lettera da correggere, e' dell'utente, e quando si guardava solo se era un ordine spariva (trovato rileggendo il codice lo stesso giorno).
_ORDINE = re.compile(r"^\W{0,3}(?:non scrivere link|digli dov'e'; non rifarlo e non spostarlo|digli in una riga dov'e' il file e cosa mostra, e basta|diglielo, e digli che lo scarica dal pulsante|"
                     r"di' all'utente che e' partito, in una frase|rispondi all'utente in una frase|non ricontrollare, e non dire che non hai potuto verificarlo|non rifarla)\W{0,3}$")
_TRA_FRASI = r"(?:(?<=[.!?])|(?<=[.!?][*_»\")])|(?<=[.!?]\*\*))\s+"
_FRASI = re.compile(_TRA_FRASI + r"|\n+")


# «L'utente vede solo l'ultima risposta: rimettici anche quello che gli avevi gia' trovato.», in testa ai prezzi (28/12/2026): una frase che parla dell'utente o degli strumenti, uguale a una nota dell'app, non e' per lui.
_LA_VEDE_SOLA = re.compile(r"(?i)(?:^|(?<=[.!?\n]))[ \t]*[^.!?\n]{0,80}\bved(?:i|e|rai|ra'|rà|ete)\s+solo\s+(?:l['’]ultima|questa)\s+risposta\b[^.!?\n]{0,240}[.!?]?")   # «Alla fine vedi solo l'ultima risposta, quindi concludo con…»: lo diceva la nota dell'app
_PER_JACK = re.compile(r"(?i)\b(?:l|all|dell|dall)['’]utente\b|\bpc_[a-z]|\bstrument[oi]\b|\brimettici\b|\bquesto controllo\b")


def senza_note_copiate(messages, testo: str) -> str:
    prima, recinto, resto = testo.partition("```")
    if len(prima) < 20_000 and _LA_VEDE_SOLA.search(prima) and _dopo_un_controllo(messages or ()) and (_lettere(senza := _LA_VEDE_SOLA.sub("", prima).strip()) > 25):
        prima = senza + ("\n\n" if recinto else "")
        testo = prima + recinto + resto
    if not any(_PER_JACK.search(f) for f in _FRASI.split(prima)[:80]):
        return testo
    liscio = lambda t: " ".join(re.sub(r"[*_`'’\u0300\u0301]", "", unicodedata.normalize("NFD", t)).split()).lower()  # noqa: E731   «gia'» e «già» sono la stessa parola
    note = {liscio(f) for m in (messages or ())[-60:] if isinstance(m, dict) and m.get("role") == "user" and e_una_nota(m.get("content")) for f in _FRASI.split(m["content"][:20_000]) if len(f) >= 25 and _PER_JACK.search(f)}
    copiata = lambda f: liscio(f) in note or re.sub(r"^\(controllo automatico[^)]{0,80}\)\s*", "", liscio(f)) in note  # noqa: E731
    righe = [" ".join(f for f in pezzi if not copiata(f)) if any(map(copiata, pezzi := re.split(_TRA_FRASI, r))) else r for r in prima.split("\n")]
    fuori = re.sub(r"\n{3,}", "\n\n", "\n".join(righe)).strip()
    return testo if _lettere(fuori) <= 5 and not recinto else fuori + (f"\n\n{recinto}{resto}" if recinto else "")


def senza_ordini(messages, testo: str, chiesto: str = "") -> str:
    """Via le istruzioni per Jack ricopiate dal risultato di uno strumento. Solo se sono proprio quelle: «digli che arrivi tardi», consigliato a chi lo chiede, resta."""
    liscio = lambda t: " ".join(re.sub(r"[*_`]", "", t).split()).lower().replace("’", "'").replace("è", "e'")  # noqa: E731
    if "```" in testo or not any(_ORDINE.match(liscio(f)) for f in _FRASI.split(testo)[:60]):
        return testo
    detti = {t for m in _di_adesso(messages, chiesto) if m.get("role") == "tool" and isinstance(m.get("content"), str) for f in _FRASI.split(per_intero.di(m["content"])[:60_000]) if len(f) < 200 and _ORDINE.match(t := liscio(f))}
    righe = [" ".join(f for f in re.split(_TRA_FRASI, r) if liscio(f) not in detti) if any(liscio(f) in detti for f in re.split(_TRA_FRASI, r)) else r for r in testo.split("\n")]
    fuori = re.sub(r"\n{3,}", "\n\n", "\n".join(righe)).strip()
    return fuori if len(re.sub(r"\W", "", fuori)) > 5 else testo


# Quello che dice a chi controlla, invece che all'utente: «Non manca nulla. Il file è già corretto.», e di quello che aveva fatto non resta niente (25/12/2026).
_AL_CONTROLLO = re.compile(r"(?i)(?:(?:no,? )?non manca (?:pi[uù] )?(?:nulla|niente|altro)|(?:è|e'|era) (?:già |gia' )?tutto (?:a posto|corretto|giusto|in ordine|completo)|tutto (?:a posto|corretto|in ordine|completo)|confermo|"
                           r"(?:il|la|lo) \w{3,20} (?:è|e') già (?:corrett|giust|a posto|complet)\w{0,3}|nothing (?:is |else is )?(?:missing|left)|everything is (?:already )?(?:done|correct|fine|complete)|es fehlt nichts|no falta nada|"
                           r"il ne manque rien|n[aã]o falta nada)(?=\W|$)")
# E quello che dice a se' stessa: «Non ho bisogno di altri strumenti. Rispondo con i numeri.», «Adesso rispondo all'utente con una frase sola, come da istruzione». Solo quando parla di lei:
# «diluisci lo smalto come da istruzioni sul barattolo, al 5%», «non servono altri controlli fino a marzo», «posso dirtelo subito anche per l'estate» sono la risposta, e sparivano con la loro dose (30/12/2026).
_ALL_UTENTE = (r"(?im)\b(?:rispondo|risponder[oò]|dico|scrivo|comunico|riferisco)\b[^.!?\n]{0,40}\ball['’]utente\b|\bl['’]utente (?:mi )?(?:chiedeva|aveva chiesto)\b|"
               r"\bl['’]obiettivo [\"«“][^\"»”\n]{3,90}[\"»”] (?:è|e') (?:stato )?(?:completat|raggiunt)\w{0,3}|\(strumento richiesto\)")
_FINISCE_LI = r"(?=[^\w\n?]{0,5}(?:[.!:]|$))"
_A_SE = re.compile(_ALL_UTENTE + r"|\bnon (?:ho bisogno d|mi serv|mi occorr)[^.!?\n]{0,20}\baltr[aieo] (?:tapp|strument|chiamat|controll)\w{1,6}|"
                   r"\bnon (?:c['’](?:è|e') bisogno d|serv|occorr)[^.!?\n]{0,20}\baltr[aieo] (?:tapp\w{1,3}" + _FINISCE_LI + r"|(?:tapp|strument|chiamat|controll)\w{1,6}"
                   r"(?=[^.!?\n]{0,40}\b(?:rispondo|risponder[oò]|posso (?:dir|rispond)\w{1,6}|ho (?:gi[àa] )?(?:tutt[oiae]|finito|fatto il calcolo|quello che (?:mi )?serve|i dati|i numeri))\b))|"
                   r"\b(?:come da|secondo le|in base alle) istruzion\w(?: (?:ricevute|di sistema|che ho(?: ricevuto)?|dell['’]app))?,? (?:adesso |ora )?(?:rispondo|risponder[oò]|(?:non )?(?:devo|dovrei|posso) (?:rispond|dir|scriv|parl|usar|chiam|cit|far|dar|chiud|limitar|evitar)\w{0,6})\b|"
                   r"^\W{0,6}rispondo (?:adesso |ora |subito |quindi )?(?:(?:solo |direttamente )?con (?:i|il|lo|la|le|gli|un|una|uno|due|tre|poche|quello|questi) [^.!?\n,;:]{1,60}|direttamente)" + _FINISCE_LI + "|"
                   r"\bposso (?:dirtelo|dirglielo|rispondere) (?:adesso|ora|subito)" + _FINISCE_LI)
_ALL_UTENTE = re.compile(_ALL_UTENTE)
# «Non servono altri strumenti: ho già tutti i dati», «…: rispondo»: dopo i due punti non c'e' niente per chi legge.
_SOLO_UN_ANNUNCIO = re.compile(r"(?i)^\W{0,6}(?:(?:e|adesso|ora|quindi|perciò|dunque) ){0,2}(?:(?:ti )?rispondo|risponder[oò]|procedo|concludo|chiudo|ho (?:gi[àa] )?(?:finito|fatto il calcolo|tutt[oiae](?: (?:i|le|il|la|quello))?|quello che (?:mi )?serve|i dati|i numeri|le informazioni))\b[^.:;,\n]{0,40}\W{0,6}$")
# «Scrivi un dialogo fra due robot», «una mail al medico»: li' dentro parla qualcun altro, e non l'AI di se'.
_UN_TESTO_SUO = re.compile(r"(?i)\b(?:dialog[oh]\w?|copion[ei]|scenett[ae]|monolog[oh]\w?|barzellett[ae]|raccont(?:o|ino|ini)|stori(?:ella|elle|a)|favol[ae]|fiab[ae]|poesi[ae]|filastrocc\w{1,2}|discors[oi]|sketch|dialogues?|story|poem|joke)\b|"
                           r"\b(?:scriv|riscriv|prepar|butta giù|traduc|correg)\w{0,8}\b[^.?!\n]{0,60}\b(?:e-?mail|mail|letter\w{1,2}|messaggi\w{0,3}|testo|post|tema|sms|biglietto|recensione|write|email)\b")
_IN_VIAGGIO = re.compile(r"(?i)\b(?:viagg|vacanz|itinerar|percors|cammin|autostrad|tren[oi]\b|km\b|chilometr|sost[ae]\b|escursion|trekking|pellegrin|crocier|bici|camper|giro\b|tour\b|gara\b|rally|git[ae]\b|week.?end|giorn[oi] (?:\d|in\b|a\b)|visit)")


def _lettere(testo: str) -> int:
    return len(re.sub(r"\W", "", testo))


def _che_cosa_resta(frase: str, quali: re.Pattern, viaggio: bool) -> str:
    """Di una frase detta a se' stessa resta la notizia, se c'e': «Non servono altri strumenti: il totale è 40 €» diventa «Il totale è 40 €». E un numero non sparisce mai in silenzio (30/12/2026)."""
    trovate = [m for m in quali.finditer(frase) if not (viaggio and re.search(r"(?i)altre tappe\Z", m[0]))]
    if not trovate:
        return frase
    spazio, dopo = frase[:len(frase) - len(frase.lstrip())], frase[trovate[-1].end():]
    poi = re.match(r"(?i)\s{0,3}che\s|[^:]{0,80}?:\s", dopo)
    if poi and _lettere(resto := dopo[poi.end():].strip()) and not _SOLO_UN_ANNUNCIO.match(resto):
        return spazio + resto[:1].upper() + resto[1:]
    capo = re.sub(r"(?i)(?:\b(?:e|quindi|perciò|dunque|ora|adesso)\s{1,3}){1,2}\Z", "", frase[:trovate[0].start()]).rstrip()
    if capo[-1:] in tuple(",;:–—") and _lettere(capo) > 8 and not _SOLO_UN_ANNUNCIO.match(capo.rstrip(" ,;:–—")):
        return capo.rstrip(" ,;:–—") + "."
    return frase if re.search(r"\d", re.sub(r"(?i)\b\d{1,2} (?:fras|rig|parol|punt|paragraf|pass|tapp|strument|controll|volt)\w{1,6}", "", frase)) else ""


# «Non ho usato lo strumento di ricerca: questo viene dai messaggi di prima, per non inventare nulla su una partita che non so se esiste davvero.», sotto alla partita giusta (AI vera, 30/12/2026).
_SENZA_STRUMENTI = re.compile(r"(?i)(?:^|(?<=[.!?]\s)|(?<=\n))[^.!?\n]{0,60}\bnon ho (?:usato|chiamato|utilizzato) (?:(?:lo|gli|il|i|alcuno?|nessuno?|altri) )?(?:strument[oi]|tool)\b[^.!?\n]{0,240}[.!?]?")


def senza_se(testo: str, chiesto: str = "") -> str:
    """Via le frasi che l'AI dice a se' stessa. Se dividono due volte la stessa risposta, resta la seconda. Nel dubbio la frase resta."""
    chiesto = chiesto or ""
    if _SENZA_STRUMENTI.search(testo) and not re.search(r"(?i)strument|tool", chiesto) and not _UN_TESTO_SUO.search(chiesto) and _lettere(senza := _SENZA_STRUMENTI.sub("", testo)) > 25:
        testo = re.sub(r"\n{3,}", "\n\n", senza).strip()
    if "```" in testo or not _A_SE.search(testo) or _A_SE.search(chiesto) or re.search(r"(?i)\b(?:utent[ei]|obiettiv\w{1,2})\b", chiesto):
        return testo
    quali = _ALL_UTENTE if _UN_TESTO_SUO.search(chiesto) else _A_SE
    viaggio = bool(re.search(r"(?i)altre tappe", testo) and _IN_VIAGGIO.search(f"{chiesto}\n{testo}"))   # «non servono altre tappe» fra Milano e Genova
    righe = testo.split("\n")
    puliti = {i: p for i, r in enumerate(righe) if quali.search(r) and (p := "".join(_che_cosa_resta(f, quali, viaggio) for f in re.split(r"(?<=[.!?])(?=\s)", r)).strip()) != r.strip()}
    if not puliti:
        return testo
    sporche, pulite = sorted(puliti), [puliti.get(i, r) for i, r in enumerate(righe)]
    prima, dopo = "\n".join(righe[:sporche[0]]), "\n".join(pulite[sporche[-1] + 1:]).strip()
    numeri = lambda t: set(re.findall(r"\d[\d.,]*\d|\d{2,}", t))  # noqa: E731
    if _lettere(prima) > 40 and _lettere(dopo) > 40 and len(suoi := numeri(prima)) > 1 and suoi <= numeri(dopo):   # con sei numeri su dieci, gli altri quattro sparivano (30/12/2026)
        return dopo
    fuori = re.sub(r"\n{3,}", "\n\n", "\n".join(pulite)).strip()
    return fuori if _lettere(fuori) > 5 else testo


# «Hai detto che quelle informazioni le hai già date, quindi non aggiungo altro.», sotto al pedaggio giusto: risponde alla nota che le diceva di non rifare domande (AI vera, 30/12/2026).
_LE_HA_GIA_DATE = re.compile(r"(?i)(?:^|(?<=[.!?]\s)|(?<=\n))[*_]{0,3}(?:mi |ma |visto che |dato che |siccome |come )?(?:hai (?:gi[àa]'? )?(?:detto|scritto) che |hai detto,? )?(?:mi )?(?:quell[ea]|quest[ea]|le|i|tutte le|tutti i) (?:informazion[ie]|dat[oi]|dettagl[io]|rispost[ae])\b"
                             r"[^.!?\n]{0,30}\bgi[àa]'? (?:dat[oaie]|dett[oaie]|scritt[oaie]|fornit[oaie])\b[^.!?\n]{0,30},? (?:quindi|perciò|per cui|allora|dunque) non (?:aggiungo|chiedo|richiedo|ripeto|scrivo)\b[^.!?\n]{0,60}[.!]?[*_]{0,3}")


def _non_a_chi_controlla(messages, testo: str) -> str:
    """Un controllo di Jack ha chiesto «manca qualcosa?», e l'ultima parola e' «Non manca nulla»: l'utente, che non ha visto la domanda, deve leggere la risposta di prima. Se intanto ha lavorato ancora,
    resta quella nuova, senza quelle parole."""
    if not _dopo_un_controllo(messages):
        return testo
    if _lettere(senza := re.sub(r"\n{3,}", "\n\n", _LE_HA_GIA_DATE.sub("", testo)).strip()) > 15:
        testo = senza if senza != testo.strip() else testo
    if not (m := _AL_CONTROLLO.search(testo[:4000])):
        return testo
    ultimo = max(i for i, x in enumerate(messages) if isinstance(x, dict) and x.get("role") == "user" and str(x.get("content") or "").startswith(CONTROLLO))
    lavorato = any(isinstance(x, dict) and (x.get("role") == "tool" or x.get("tool_calls")) for x in messages[ultimo + 1:])
    if not lavorato and ultimo and isinstance(x := messages[ultimo - 1], dict) and x.get("role") == "assistant" and not x.get("tool_calls") and isinstance(x.get("content"), str):
        prima = x["content"].strip()
        if _lettere(prima) > max(40, 0.9 * _lettere(testo)) and not _AL_CONTROLLO.match(prima.lstrip("*_ \n✓✅")):
            return prima
    if not testo[:m.start()].strip("*_ \n✓✅"):   # «Non manca nulla: la bici 12 è in riparazione»
        resto = testo[m.end():].lstrip(" *_:,;.!–—-\n")
        return resto[:1].upper() + resto[1:] if _lettere(resto) > 15 else testo
    righe = ["".join(f for f in re.split(r"(?<=[.!?])(?=\s)", r) if not _AL_CONTROLLO.match(f.strip(" *_"))).strip() if _AL_CONTROLLO.search(r) else r for r in testo.split("\n")]
    fuori = re.sub(r"\n{3,}", "\n\n", "\n".join(righe)).strip()
    return fuori if _lettere(fuori) > 15 else testo


# «Risposta all'utente:», «Risposta finale:» in testa: l'ha scritto per se'. A chi legge non dice niente (26/12/2026).
_ETICHETTA = re.compile(r"(?i)\A(?:[\s*_#>]{0,8}(?:thoughts?|pensiero)[*_ ]{0,3}:[^\n]{0,900}\n(?=[\s*_#>]{0,8}(?:thoughts?|pensiero|final|risposta))){0,3}[\s*_#>]{0,8}(?:ecco\s{1,3}(?:la\s{1,3}|il\s{1,3})?)?(?:(?:risposta|messaggio)\s{1,3}(?:finale\s{1,3})?(?:all['’]\s?|per\s{1,3}l['’]\s?)utente|risposta\s{1,3}finale|"
                        r"(?:final\s{1,3})?(?:answer|response|reply)\s{1,3}(?:to|for)\s{1,3}the\s{1,3}user|final\s{1,3}(?:answer|response))[*_ ]{0,3}:[*_ ]{0,3}")
_LO_VUOLE_COSI = re.compile(r"(?i)\b(?:utent[ei]|users?|risposta|messaggio|answer|response)\b")


def senza_etichetta(testo: str, chiesto: str = "") -> str:
    m = _ETICHETTA.match(testo)
    resto = testo[m.end():].lstrip() if m else ""
    return resto if _lettere(resto) > 15 and not _LO_VUOLE_COSI.search(chiesto) else testo


# «Suggerimenti: - confronta HDblog e Tom's Hardware - filtri Amazon già pronti», e sotto la risposta vera coi tre telefoni: erano gli appunti dell'AI (AI vera, 30/12/2026).
_APPUNTI_IN_TESTA = re.compile(r"(?i)\A[\s*_#>]{0,8}(?:suggeriment[oi]|suggestions?)[*_ ]{0,3}:?[*_ ]{0,3}\n(?:[ \t]{0,3}(?:[-*•]|\d[.)])[ \t]{1,3}[^\n]{2,160}\n){1,5}[ \t]{0,3}\n")
_VUOLE_SUGGERIMENTI = re.compile(r"(?i)\b(?:sugger|consigl|idee?\b|propo[ns]|tips?\b|advi[cs]e|suggest)")


def senza_appunti(testo: str, chiesto: str = "") -> str:
    m = _APPUNTI_IN_TESTA.match(testo)
    resto = testo[m.end():].lstrip() if m else ""
    return resto if _lettere(resto) > max(80, _lettere(m[0]) if m else 0) and not _VUOLE_SUGGERIMENTI.search(chiesto) else testo


# «Manca nulla per rispondere.», «**Rispondi all'utente: a Pescara stasera non danno film.**», «…, inclusi i dati appena letti», «Partendo dai dati che hai letto:»: sono le note dell'app («cosa manca ancora?», «quello che hai
# letto»), ridette a chi non le ha viste (quattro risposte vere su 545, 30 e 31/12/2026).
_NON_MANCA = re.compile(r"(?i)\A\W{0,4}(?:no,? )?(?:(?:non )?manca(?:va)? (?:pi[uù] |ancora )?(?:nulla|niente|altro)|(?:nulla|niente) manca)(?P<per> (?:per (?:poter )?(?:rispondere|completar\w{1,3}|concludere|finire)|per (?:la risposta|l['’]obiettivo)|all['’]obiettivo)\b[^.:!\n]{0,60})?\s{0,2}[.:!]\s+")
_LO_CHIEDEVA_L_APP = re.compile(r"\bmanca (?:ancora|qualcosa|qualche)\b")
_RISPONDIGLI = re.compile(r"(?i)\brispondi all['’]utente\b[*_ \t]{0,6}(?::|\bche\b)[*_ \t]{0,3}(?P<poi>\w?)")
_APPENA_LETTI = re.compile(r"(?i),? (?:inclus[ie]|compres[ie]) (?:anche )?(?:i|quell[ei]) (?:dati |pagine )?(?:che ho )?(?:appena |gi[àa]'? )lett[ie]\b")
_CHE_HAI_LETTO = re.compile(r"(?i)\A\W{0,4}(?:partendo|basando(?:mi|ci)|in base|stando) (?:da|dai|su|sui|a|ai) (?:quello|dati|numeri|risultati)(?: \w{3,12})? che hai (?:gi[àa]'? |appena )?(?:lett|trovat|raccolt)[oi]\s{0,2}[:,]\s*(?P<poi>\w?)")


# «Aggiungi un'animazione di particelle al progetto… Trovato automaticamente nelle conversazioni passate: lo usi solo se serve a questa risposta. Sull'A14 oggi ci sono 4 eventi…»: la nota di ai_router._ricerca_automatica_passato, e un pezzo di un'altra
# chat, davanti alla risposta sul traffico (AI vera, 31/12/2026).
_TROVATO_DA_SOLO = re.compile(r"(?i)(?:\A|(?<=\n))[^\n]{0,24}\btrovat[oai]\s{1,3}automaticamente\s{1,3}nelle\s{1,3}conversazioni\s{1,3}passate[^\n]{0,400}(?:\n|\Z)")


def _senza_le_vecchie_chat(testo: str, chiesto: str) -> str:
    if not (m := _TROVATO_DA_SOLO.search(testo[:3000])):
        return testo
    parole = {p[:5].lower() for p in re.findall(r"[^\W\d_]{4,}", chiesto)}
    prima = [p for p in testo[:m.start()].split("\n\n") if parole & {x[:5].lower() for x in re.findall(r"[^\W\d_]{4,}", p)}]   # quello che stava sopra resta solo se parla di quello che ha chiesto
    resto = "\n\n".join([*(p.strip() for p in prima), testo[m.end():].strip()]).strip()
    return resto if _lettere(resto) > 25 else testo


# La nota sulla lingua (voce_veloce.py) o su una ricerca gia' fatta, ricopiata com'e' dentro alla risposta.
_NOTA_DELL_APP = re.compile(r"\s{0,3}\[(?:App note|Nota (?:dell['’]app|de la app|da app)|Note de l['’]app|Hinweis der App)\s?:[^\[\]]{0,900}\]\s{0,3}")


def senza_appunti_dell_app(messages, testo: str, chiesto: str = "") -> str:
    if "[" in testo and _NOTA_DELL_APP.search(testo) and not _NOTA_DELL_APP.search(chiesto):
        testo = _NOTA_DELL_APP.sub("\n\n", testo).strip()
    if re.search(r"(?i)\butent[ei]\b", chiesto) or _UN_TESTO_SUO.search(chiesto):
        return testo
    pulito, grande = _senza_le_vecchie_chat(testo, chiesto), lambda m: m["poi"].upper()  # noqa: E731
    if (m := _NON_MANCA.match(pulito)) and (m["per"] or not re.search(r"(?i)\bmanc", chiesto) and any(x.get("role") == "user" and _LO_CHIEDEVA_L_APP.search(str(x.get("content"))) for x in messages or ())):
        resto = pulito[m.end():]
        pulito = resto[:1].upper() + resto[1:]
    pulito = _CHE_HAI_LETTO.sub(grande, _APPENA_LETTI.sub("", _RISPONDIGLI.sub(grande, pulito))).strip()
    return pulito if pulito != testo.strip() and _lettere(pulito) > 25 else testo


def senza_la_domanda(testo: str, chiesto: str = "") -> str:
    """«L'utente mi chiede di riepilogare i numeri. Ecco i dati…»: la prima frase e' la domanda ricopiata per se', anche quando la risposta sta nello stesso capoverso (26/12/2026)."""
    m = _L_UTENTE_VUOLE.match(testo)
    if m and (eco := re.compile(r"[\s*_]{0,4}:[\s*_]{0,4}").match(testo, m.end())):   # «L'utente ha chiesto: trovami un concerto a Milano.»: dopo i due punti c'e' la domanda, non la risposta (28/12/2026)
        fine = re.compile(r"[.!?][»”\"')*_]{0,3}(?=\s)|\n").search(testo, eco.end(), eco.end() + 700)
    else:
        fine = re.compile(r"[.!:](?=\s)|\n").search(testo, m.end(), m.end() + 400) if m else None
    resto = testo[fine.end():].lstrip() if fine else ""
    return resto if _lettere(resto) > 15 and not re.search(r"(?i)\b(?:utent|users?\b)", chiesto) and not _CHIEDE_UN_RIASSUNTO.search(_senza_note(chiesto)) else testo


# «Cliccato «Yes». (CONTROLLO: ...)», «Prenotazione salvata. (CONTROLLO: ...) Adesso, finestra «Locanda» (usa questi numeri): 1. voce di elenco...»: il testo di uno strumento, mandato all'utente (26/12/2026).
_NOTA_DEL_PC = re.compile(r"\s?\((?:CONTROLLO|SENZA EFFETTO): [^\n]{0,1500}?\.\)(?=\s|$)|\s?\((?:CONTROLLO|SENZA EFFETTO): [^\n)]{0,1500}(?=\n|\Z)")
_ELENCO_DEL_PC = re.compile(r"\n?\s?\bAdesso, finestra «[^»\n]{1,200}»(?: \(usa questi numeri[^)\n]{0,80}\))?:?(?:\s{1,4}\(Tabella, colonne: [^\n]{0,400}\))?(?:\s{1,4}\d{1,4}\. [^\n]{0,600}){0,300}")
_GESTO_NUDO = re.compile(r"\A\W{0,4}(?:Cliccato|Premuto|Scritto|Selezionato) «[^»\n]{1,200}»\.?\s{0,3}(?=\n|\(|\Z)")


# «MANDATO (l'utente l'aveva confermato). Controlla nella pagina qui sotto… Browser di Jack, mano 1: … Nella pagina si legge: · Lettura ricevuta»: tutto quanto, mandato all'utente (27/12/2026).
_DAL_BROWSER = re.compile(r"\bBrowser di Jack, mano \d|\bUsa questi numeri (?:con pc_|\(mano)|\bPer cliccare usa pc_|\A\W{0,4}(?:FATTI \d{1,3} GESTI SU|FERMO AL GESTO \d|MANDATO \(l'utente|NON ACCETTATO: hai premuto|PREMUTO «)")
_SI_LEGGE = re.compile(r"Nella pagina si legge[^\n:]{0,80}:\s{0,3}\n(?P<righe>(?:[ \t]*[·•-] [^\n]{0,600}\n?){1,60})")


def _dalla_pagina(testo: str) -> str:
    """Quello che dice la pagina, e basta: l'ultima difesa, se l'AI ricopia lo strumento anche la seconda volta. "" = non si sa."""
    if not _DAL_BROWSER.search(testo[:20_000]) or not (m := _SI_LEGGE.search(testo[:20_000])):
        return ""
    righe = [r.strip(" \t·•-") for r in m["righe"].splitlines()][1:]   # la prima e' il menu del sito
    righe = [r for r in righe if len(r) > 3][:5]
    return "«" + " ".join(r if r[-1] in ".!?:" else r + "." for r in righe)[:500].rstrip() + "»" if righe else ""


def del_computer(testo: str) -> bool:
    """La risposta e' quello che ha scritto uno strumento del PC, e non Jack."""
    return bool(_DAL_BROWSER.search(testo[:20_000]) or _NOTA_DEL_PC.search(testo[:20_000]) or _ELENCO_DEL_PC.search(testo[:20_000]) or _GESTO_NUDO.match(testo))


def senza_note_del_pc(testo: str) -> str:
    """Le note del computer via dalla risposta. Se resterebbe vuota, resta com'era."""
    if solo := _dalla_pagina(testo):
        return solo
    if not any(s in testo for s in ("(CONTROLLO: ", "(SENZA EFFETTO: ", "Adesso, finestra «")):
        return testo
    fuori = re.sub(r"\n{3,}", "\n\n", _ELENCO_DEL_PC.sub("\n", _NOTA_DEL_PC.sub("", testo))).strip()
    return fuori if _lettere(fuori) > 5 else testo


_LE_NOTE_SUE = re.compile(r"\[Nota dell['’]app:[^\]\n]{0,1500}\][ \t]*\n?")
_NON_L_HA_FATTO = re.compile(r"(?m)\A[*_ ]{0,4}NON (?:FATTO|ESEGUITO|CAMBIATO|CREATO|SCRITTO|CLICCATO|PREMUTO|MANDATO)(?: ANCORA)?[*_]{0,3}:[*_]{0,3}[ \t]*")
_SUL_SERVER = re.compile(r"(?:\b(?:in|su|at|to|under|nel percorso|al percorso)\s+)?(?:[*]{0,2}[`«\"]/(?:home|opt)/render/(?:[^\n/`»\"]{1,80}/){0,12}(?P<fra>[^\n/`»\"]{1,120}\.\w{2,5})[`»\"][*]{0,2}|/(?:home|opt)/render/(?:[\w.@-]{1,80}/){0,12}(?P<file>[^\s/`»\"*]{1,120}\.\w{2,5}))")
# «Ho usato crea_file per preparare la lettera»: «Ho preparato la lettera»
_HA_USATO = re.compile(r"\b(?P<ho>[Hh]o|[Aa]bbiamo) (?:usato|utilizzato|chiamato) (?:lo strumento |la funzione |il comando )?[`«*]{0,3}(?P<quale>[a-z]{2,20}(?:_[a-z]{2,20}){1,4})[`»*]{0,3} (?:per|e poi per) (?P<verbo>[a-z]{3,16}(?:are|ere|ire))(?= )")
_COM_E_ANDATA = {"scrivere": "scritto", "leggere": "letto", "mettere": "messo", "aprire": "aperto", "chiudere": "chiuso", "aggiungere": "aggiunto", "fare": "fatto", "chiedere": "chiesto", "prendere": "preso", "correggere": "corretto", "rendere": "reso",
                 "dividere": "diviso", "raccogliere": "raccolto", "togliere": "tolto", "vedere": "visto", "riempire": "riempito", "rimuovere": "rimosso"}


def _senza_parole_sue(testo: str, chiesto: str = "") -> str:
    """«[Nota dell'app: …]», «NON FATTO:», «/home/render/…», «Ho usato crea_file per preparare…»: parole che servono all'app, e all'utente non dicono niente."""
    if "```" in testo:
        return testo
    fatto = lambda m: m[0] if m["quale"] not in chiamate_scritte.NOMI else f"{m['ho']} {_COM_E_ANDATA.get(m['verbo']) or (m['verbo'][:-3] + {'are': 'ato', 'ire': 'ito', 'ere': 'uto'}[m['verbo'][-3:]])}"  # noqa: E731
    fuori = _HA_USATO.sub(fatto, _SUL_SERVER.sub(lambda m: m[0] if re.search(r"(?i)\brender\b", chiesto) else ("come " if m[0][0] not in "/`«\"*" else "") + f"«{m['fra'] or m['file']}»", _LE_NOTE_SUE.sub("", testo)))
    if m := _NON_L_HA_FATTO.match(fuori):
        resto = fuori[m.end():]
        fuori = "Non l'ho fatto: " + resto if resto.strip() and resto[0] != "\n" else fuori   # «NON FATTO:», e sotto l'elenco delle cose non fatte oggi: e' un titolo
    return fuori if len(re.sub(r"\W", "", fuori)) > 5 else testo


# «MYmovies.it (mano 2)», «è pronto nella finestra della mano 1»: le schede del browser si chiamano così solo tra l'app e l'AI (28/12/2026, con un'AI vera)
_MANO_IN_PARENTESI = re.compile(r"[ \t]?\((?:(?:browser di jack, |nella |alla |con la |la )?mano \d{1,2}|mani \d{1,2}(?:(?:, | e )\d{1,2}){1,6})\)", re.I)
_DELLA_MANO = re.compile(r"\b(finestra|scheda|pagina) (?:della|nella|sulla) mano \d{1,2}\b", re.I)
_NELLA_MANO = re.compile(r"\b([NnSs])(?:ell|ull)a mano \d{1,2}\b")


_NUMERO_DEL_LINK = re.compile(r"[ \t]?\((?:link|pulsant[ei]|botton[ei]|element[oi]) (?:n\.? ?)?\d{1,4}(?:(?:, | e |,|-)\d{1,4}){0,6}\)", re.I)   # «Salute! (link 57 e 21)»: i numeri dell'elenco dei pulsanti li vede solo l'AI (30/12/2026)


def senza_mani(messages, testo: str) -> str:
    """Solo in una chat dove il browser l'ha usato davvero: chi parla di una partita a carte non se ne accorge."""
    del_browser = lambda m: bool(re.search(r"\b[Mm]ano \d", str(m.get("content"))[:600])) if m.get("role") == "tool" else m.get("role") == "user" and bool(_NOTA.match(str(m.get("content"))[:300]) and re.search(r"\bmano \d", str(m.get("content"))[:9000]))  # noqa: E731
    if not (re.search(r"(?i)\bman[oi] \d", testo) or _NUMERO_DEL_LINK.search(testo)) or not any(del_browser(m) for m in messages or () if isinstance(m, dict)):   # durante una guida la pagina gliela da' una nota dell'app (30/12/2026)
        return testo
    return _NELLA_MANO.sub(lambda m: ("N" if m[1] in "NS" else "n") + "el browser", _DELLA_MANO.sub(r"\1", _MANO_IN_PARENTESI.sub("", _NUMERO_DEL_LINK.sub("", testo))))


def _senza_vuoti(testo: str) -> str:
    """Un'AI che si incanta puo' scrivere migliaia di spazi, o di righe vuote: a ripulire ventiquattromila spazi se ne andavano quaranta secondi (29/12/2026)."""
    return re.sub(r"(?:[ \t]{0,200}\n){30,}", "\n\n", re.sub(r"[ \t]{200,}", " ", testo))


def _le_sue_parole(messages) -> str:
    return _IN_FONDO.split(next((m["content"] for m in reversed(messages or ()) if isinstance(m, dict) and m.get("role") == "user" and isinstance(m.get("content"), str)
                                 and not _NOTA.match(m["content"])), ""), maxsplit=1)[0]


def _detta_a_lui(messages, testo: str, chiesto: str | None = None) -> str:
    """Senza i nomi degli strumenti, e col «tu»."""
    chiesto = _le_sue_parole(messages) if chiesto is None else chiesto
    adesso, dai_file = _di_adesso(messages, chiesto), ""
    if "_" in testo:
        nomi = {c.get("id"): str((c.get("function") or {}).get("name") or "") for m in adesso for c in m.get("tool_calls") or () if isinstance(c, dict)}
        dai_file = "\n".join(per_intero.di(m["content"]) for m in adesso if m.get("role") == "tool" and isinstance(m.get("content"), str) and re.search(r"file|codice|comando|cartell|progett", nomi.get(m.get("tool_call_id"), "")))
    return del_tu(messages, senza_appunti(senza_etichetta(senza_arnesi(testo, chiesto, _usati(adesso), dai_file), chiesto), chiesto), chiesto)


_IN_CODA_I_PULSANTI = re.compile(r"\n{0,3}^[ \t]{0,3}```(?:suggeriment[io]|suggestion[ie]s?|seguito|scelt[ae]|opzioni)\b", re.M | re.I)


def da_mostrare(messages, testo):
    """La risposta finita, senza le scuse a un controllo di Jack, senza i suoi appunti, e detta a chi legge."""
    if not isinstance(testo, str):
        return testo
    testo = senza_chiamate(messages, _senza_vuoti(testo))
    m = _IN_CODA_I_PULSANTI.search(testo)
    sopra = re.sub(r"\n{0,3}```[ \t]*\Z", "", testo[:m.start()]) if m and testo.count("```", 0, m.start()) == 1 else testo[:m.start()] if m else ""   # «```», e subito sotto «```scelta»: il primo non apre niente
    if sopra.strip() and "```" not in sopra:   # le due proposte in fondo non sono codice: con loro non si puliva piu' niente (29/12/2026)
        blocco = re.compile(r"\s{0,9}```\w+[^\n]*\n.*?^[ \t]{0,3}```[ \t]*$", re.S | re.M).match(testo, m.start())
        dopo = testo[blocco.end():] if blocco else ""
        return da_mostrare(messages, sopra).rstrip("\n") + (testo[m.start():blocco.end()] + dopo[:len(dopo) - len(dopo.lstrip())] + _detta_a_lui(messages, dopo.strip()) if dopo.strip() else testo[m.start():])
    chiesto = _le_sue_parole(messages)
    testo = senza_mani(messages, senza_note_copiate(messages, senza_note_del_pc(_senza_parole_sue(testo, chiesto))))
    suo = _DEL_CONTROLLO.search(chiesto) and re.match(r"(?i)\W*il controllo\b", testo)
    testo = _senza_ripensamenti(messages, _senza_scuse_di_fuori(senza_scuse(testo)) if _dopo_un_controllo(messages) and not suo else testo, chiesto)
    testo = senza_appunti_dell_app(messages, senza_la_domanda(senza_se(_non_a_chi_controlla(messages, testo), chiesto), chiesto), chiesto)
    testo = senza_ordini(messages, senza_quaderno(senza_giuramenti(messages, senza_eco(senza_quella_di_prima(testo) if _fermata_prima(messages) else testo, chiesto), chiesto), chiesto), chiesto).replace("compare sotto la tua risposta", "è qui sotto")
    return _detta_a_lui(messages, testo, chiesto)


def senza_chiamate(messages, testo):
    """Quello che resta per l'utente, tolte le chiamate scritte come testo. "" = c'erano solo quelle: la risposta va rifatta."""
    return testo if not isinstance(testo, str) or chiamate_scritte.ne_parla(messages) else chiamate_scritte.togli(testo, messages=messages or ())


def per_una_persona(messages, testo):
    """L'ultimo controllo su tutta la risposta: "" = era solo una chiamata, vera o inventata, e va rifatta."""
    resta = senza_chiamate(messages, intero := _senza_vuoti(testo) if isinstance(testo, str) else testo)
    if isinstance(resta, str) and resta.strip() != intero.strip() and chiamate_scritte.solo_resti(resta):
        return ""
    if not isinstance(resta, str) or chiamate_scritte.di_macchina(resta, messages):
        return resta if not isinstance(resta, str) else ""
    if not (resta := senza_ragionamento(resta, _le_sue_parole(messages))):
        return ""
    return "" if any(chiamate_scritte.alla_meglio(resta, dict.fromkeys(chiamate_scritte.NOMI, {}), messages or (), [(n, _json(a) or {}) for n, a in _gia_fatte(messages)])) else resta   # «Apro ucicinemas.it con pc_browser_apri.» non e' una risposta


_NON_FINITO = "Non ho finito quello che mi avevi chiesto."


def storia_pulita(history: list[dict]) -> list[dict]:
    """Le risposte di prima senza le chiamate rimaste scritte in chat: rileggendole, l'AI le riscrive uguali invece di lavorare."""
    if not any(m.get("role") == "assistant" and isinstance(m.get("content"), str) and chiamate_scritte.trova(m["content"]) for m in history) or chiamate_scritte.ne_parla(history):
        return history
    return [{**m, "content": chiamate_scritte.togli(m["content"]) or _NON_FINITO} if m.get("role") == "assistant" and isinstance(m.get("content"), str) else m for m in history]


_CAPI = frozenset(i[:n] for i in INIZI for n in range(1, len(i) + 1))


def _in_sospeso(testo: str) -> int:
    """Quante lettere in fondo potrebbero essere l'inizio di una chiamata: si mostrano un attimo dopo."""
    for n in range(min(len(testo), _PIU_LUNGO - 1), 0, -1):
        if testo[-n:] in _CAPI:
            return n
    return 0


class Filtro:
    """Come provider_ai.FiltroPensieri: metti(pezzo) da' quello che si puo' mostrare subito, fine() il resto. Poi chiamate()
    da' gli strumenti chiamati nel testo, e «rotta» dice che c'era una chiamata ma non si legge."""

    def __init__(self, messages=(), tools=None, risposta: bool = True) -> None:
        """risposta: e' per l'utente. Le chiamate di servizio (il revisore, un riassunto) possono cominciare con «L'utente…»."""
        self.messages, self.tools = messages or (), tools or []
        self.dentro = False          # e' cominciata una chiamata: da qui in poi non si mostra piu' niente
        self.finita = False          # si sta gia' inventando il risultato: il resto non serve
        self.scritta: list[str] = []
        self.attesa = ""
        self.in_testa = risposta     # ancora all'inizio: potrebbe essere il ragionamento a voce alta
        self.scuse = risposta and _dopo_un_controllo(self.messages)   # o le scuse a un controllo, che l'utente non ha visto
        self.in_inglese = self.appunti = False   # comincia in inglese in una chat in italiano; e parla di come rispondere
        self.italiana: bool | None = None
        self.dal_modulo: bool | None = None      # comincia ragionando sulla forma della risposta
        self.mostrato: list[str] = []
        self.coda, self.recinti = "", 0   # per sapere se si e' dentro un blocco di codice
        self.noti = chiamate_scritte.NOMI | set(_schemi(self.tools))
        self.guarda = bool(risposta or self.tools) and not chiamate_scritte.ne_parla(self.messages) and not self._se_ne_parla()   # anche le chiamate scritte a modo suo («funzione: …»)
        self.tenuto: list[str] = []   # da qui in poi sembra una di quelle: si decide alla fine
        self.guasta = ""              # "rotta", "manca:…", "assente:…": ce n'era una, e non si puo' fare. "fatta": c'e' solo un passo gia' fatto
        self.inventata = False        # …e tutta la risposta e' quella
        self.partita = False
        self.a_meta = False           # si interrompe mentre ne scriveva una dopo l'altra: l'ultima non e' intera
        self.guardato = 0
        self.tolta = False            # in fondo ce n'era una che non e' partita, e non si e' mostrata
        self.nascosto = False         # nella risposta c'e' il nome di uno strumento: a schermo non si e' visto, e la frase intera la ripulisce chi la finisce

    def metti(self, pezzo: str) -> str:
        if not pezzo:
            return ""
        if self.dentro:
            self.scritta.append(pezzo)
            self.finita = self.finita or bool(_INVENTA_IL_RISULTATO.search("".join(self.scritta[-8:])))
            return ""
        if self.tenuto:
            self.tenuto.append(pezzo)
            self.guardato += len(pezzo)
            if self.guardato > 250 and "\n" in pezzo:
                self.guardato = 0
                self.a_meta = self.finita = chiamate_scritte.si_immagina("".join(self.tenuto), self.noti)
            return ""
        self.attesa += pezzo
        if self.in_testa and self._ragiona():
            return ""
        fuori = ""
        while m := _INIZIO.search(self.attesa):
            prima = self.attesa[:m.start()]
            if self._nel_codice(prima) or self._se_ne_parla():
                fuori += self._dice(self.attesa[:m.end()])
                self.attesa = self.attesa[m.end():]
                continue
            self.dentro, self.scritta, self.attesa = True, [self.attesa[m.start():]], ""
            return fuori + self._dice(prima.rstrip())
        n = len(self.attesa) - _in_sospeso(self.attesa)
        if self.guarda and self.recinti % 2 == 0:
            davanti = "" if not self.coda or self.coda.endswith("\n") else "."   # a meta' di una riga non ne comincia nessuna
            if not self.mostrato and chiamate_scritte.PENSA_IN_TESTA.match(self.attesa):   # «Thought: … / Action: …»
                self.tenuto, self.attesa = [self.attesa], ""
                return fuori
            if (i := chiamate_scritte.comincia(davanti + self.attesa, self.noti)) >= 0:
                i = max(i - len(davanti), 0)
                self.tenuto, prima, self.attesa = [self.attesa[i:]], self.attesa[:i], ""
                return fuori + self._dice(prima)
            n = min(n, max(len(self.attesa) - chiamate_scritte.in_forse(davanti + self.attesa, self.noti), 0))
        pronto, self.attesa = self.attesa[:n], self.attesa[n:]
        return fuori + self._dice(pronto)

    def fine(self) -> str:
        resto, self.attesa = "".join(self.tenuto) + self.attesa, ""
        if self.tenuto or self.guarda and self.in_testa and (chiamate_scritte.trova(resto, self.noti) or chiamate_scritte.comincia(resto, self.noti) >= 0):
            self.tenuto = []
            self.mostrato.append(resto)
            self.partita = bool(self.chiamate())
            if self.partita:
                return ""
            resta = chiamate_scritte.togli(resto, self.noti, self.messages, "".join(self.mostrato[:-1]))
            self.tolta = resta.strip() != resto.strip()
            if self.inventata:
                return ""
            if self.guarda and _ARNESE.search(resta):   # «Ho letto la pagina con pc_browser_leggi: la frittura costa 16 €.»: quel nome non si vede nemmeno finche' la risposta arriva (30/12/2026)
                self.nascosto = True
                visto = re.sub(r"[ \t]{2,}", " ", re.sub(rf"[`*«\"]{{0,3}}{_ARNESE.pattern}[`*»\"]{{0,3}}", "", chiamate_scritte.senza_dati_detti(resta)))
                return visto.lstrip(" ,;:") if _ARNESE.match(resta.lstrip(" `*«\"")) else visto
            return resta
        if self.scuse and self.in_testa:
            resto = senza_scuse(resto)
        if self.dentro or self.in_testa and _APRE_CON_L_UTENTE.match(resto) and _FA_UN_PIANO.search(resto) and not self._parla_di_utenti():
            return ""   # solo ragionamento, senza la risposta: vale come una risposta vuota, tocca a un'altra AI
        if self.in_testa and self.dal_modulo:
            return self._dice(formato.dopo_il_modulo(resto))
        return self._dice(_dopo_gli_appunti(resto) if self.in_testa and self.in_inglese and _COME_RISPONDERE.search(resto) else resto)

    def chiamate(self) -> list[dict]:
        """Le chiamate scritte nel testo, nel formato di sempre. [] se non ce n'e' o non si leggono."""
        scritte = self._chiamate()
        if self.dentro or not scritte:
            return scritte or self._a_modo_suo()
        if not self.guarda:   # l'utente parla proprio di quello strumento: «fammi un esempio di pc_comando» lo eseguiva (29/12/2026)
            return []
        if (fare := self._a_modo_suo()) or self.guasta or chiamate_scritte.trova("".join(self.mostrato), self.noti):   # citata da una pagina, sotto a «non lo faccio», coi dati a meta': per tutte le forme decide da_fare
            return fare
        if all(c["function"]["name"] in chiamate_scritte.GUARDANO for c in scritte):
            return scritte
        self.guasta = "rotta"
        return []

    def _a_modo_suo(self) -> list[dict]:
        """«funzione: pc_browser_apri / parametri: / cosa: ucicinemas.it» (28/12/2026), e tutte le altre forme."""
        if self.dentro or not self.guarda:
            return []
        schemi = {**chiamate_scritte.accesi(), **_schemi(self.tools)} if self.tools else {}   # anche quelli che non gli sono stati elencati
        testo = "".join(self.mostrato)
        fare, self.guasta = chiamate_scritte.da_fare(testo, schemi, self.messages, [(n, _json(a) or {}) for n, a in _gia_fatte(self.messages)], self.a_meta)
        if not fare and not self.guasta and self.tools and (detta := chiamate_scritte.sconosciuta(testo, self.messages)):   # «open_url» non esiste, ma si capisce che e' pc_browser_apri
            fare = [giusta] if (giusta := strumento_giusto.correggi(*detta, chiamate_scritte.tutti(self.tools))) else []
            self.inventata, self.guasta = not fare, "" if fare else "rotta"
        elif not fare and not self.guasta and self.tools and any(x := chiamate_scritte.alla_meglio(testo, schemi, self.messages, [(n, _json(a) or {}) for n, a in _gia_fatte(self.messages)])):
            fare, self.guasta = x
            self.inventata = not fare
        elif not fare and not self.guasta and self.tools and chiamate_scritte.di_macchina(testo, self.messages):   # «open_browser("ucicinemas.it")»: per chi legge non vuol dire niente
            self.inventata, self.guasta = True, "rotta"
        return [c for n, a in fare if (c := _chiamata(n, a, schemi))]

    def _chiamate(self) -> list[dict]:
        if not self.tools:
            return []
        if self.dentro:
            return leggi("".join(self.scritta), self.tools)
        if scritte := _in_mezzo_al_testo("".join(self.mostrato), _schemi(self.tools), self.messages):
            return scritte
        # Tutta la risposta e' un JSON {"name": "ricerca_web", "arguments": {…}}, con il nome di un nostro strumento.
        testo = re.sub(r"^```(?:json|python)?\s*|\s*```$", "", "".join(self.mostrato).strip())
        if (m := _TUTTA_UNA_CHIAMATA.fullmatch(testo)) and m[1] in _schemi(self.tools) and not self._se_ne_parla() and ("_" in m[1] or not chiamate_scritte.codice_chiesto()):
            return leggi(testo, self.tools)   # …o ricerca_web(query="…"), call:ricerca_web{query: "…"}
        if not (testo.startswith("{") and testo.endswith("}")) or self._se_ne_parla():
            return []
        dati = _json(testo)
        return _da_json(dati, _schemi(self.tools)) if isinstance(dati, dict) and _nome_di(dati) in _schemi(self.tools) else []

    def _dice(self, testo: str) -> str:
        if testo:
            self.recinti += (self.coda + testo).count("```")
            self.coda = (self.coda + testo)[-2:]
            self.mostrato.append(testo)
        return testo

    def _nel_codice(self, prima: str) -> bool:
        vicino = self.coda + prima
        return (self.recinti + vicino.count("```")) % 2 == 1 or vicino.endswith("`")

    def _testi(self, ruoli: tuple[str, ...]):
        return (m["content"] for m in self.messages if m.get("role") in ruoli and isinstance(m.get("content"), str))

    def _se_ne_parla(self) -> bool:
        """L'utente, o una pagina letta, scrive di queste cose: allora fanno parte della risposta."""
        return any(_INIZIO.search(t) for t in self._testi(("user", "tool")))

    def _parla_di_utenti(self) -> bool:
        return any(re.search(r"(?i)\b(?:utent[ei]|users?)\b", t.split("(Controllo automatico", 1)[0]) for t in self._testi(("user",)))

    def _chat_italiana(self) -> bool:
        """L'ultimo che ha scritto lo ha fatto in italiano, e non vuole un testo in inglese."""
        dette = [_senza_note(t) for t in self._testi(("user",)) if not e_una_nota(t)]
        ultimo, prima = dette[-1] if dette else "", self._risposta_di_prima()
        if any(_VUOLE_L_INGLESE.search(t) for t in dette[-3:]) or len(prima) > 40 and len(_INGLESE.findall(prima)) > 2 * len(_ITALIANO.findall(prima)):   # «aggiungi che lo chiamo venerdì», sotto a una mail in inglese (29/12/2026)
            return False
        return bool(ultimo) and len(_ITALIANO.findall(ultimo)) > len(_INGLESE.findall(ultimo))

    def _risposta_di_prima(self) -> str:
        """L'ultima cosa che Jack ha detto all'utente, prima di questa richiesta."""
        gia = False
        for m in reversed(self.messages):
            if m.get("role") == "user" and not e_una_nota(m.get("content")):
                gia = True
            elif gia and m.get("role") == "assistant" and isinstance(m.get("content"), str) and m["content"].strip():
                return m["content"]
        return ""

    def _comincia_in_inglese(self, testa: str) -> bool:
        """Vero finche' potrebbe essere un appunto in inglese: bastano poche lettere per dire di no, e non si aspetta niente."""
        if self.italiana is None:
            self.italiana = self._chat_italiana()
        if _UNA_LETTERA.match(testa):   # «Dear John, …»: e' la mail, non un ragionamento
            self.in_inglese = False
            return False
        if not self.italiana:
            return False
        if self.in_inglese:
            self.appunti = self.appunti or bool(_COME_RISPONDERE.search(testa))
            self.in_inglese = self.appunti or len(testa) < 900
            return self.in_inglese
        intere = re.sub(r"\w+\Z", "", testa[:200])   # l'ultima parola puo' essere ancora a meta': «o» e' l'inizio di «of»
        e, i = len(_INGLESE.findall(intere)), len(_ITALIANO.findall(intere))
        if i and not e or not e and len(testa) >= 25:
            return False
        self.in_inglese = e >= 3 and e > 2 * i and len(testa) >= 60
        return self.in_inglese or len(testa) < 60 or e > i and len(testa) < 160

    def _ragiona(self) -> bool:
        """Vero finche' non si sa se la prima frase e' un ragionamento a voce alta. Se lo e', si butta e si continua dopo."""
        testa = self.attesa.lstrip()
        if self.scuse:   # «Hai ragione, mi scuso…»: si aspetta che cominci il capoverso dopo, e si mostra solo il resto
            if len(testa) < 900 and (len(testa) < 40 or _SCUSE.match(testa)) and len(re.sub(r"\W", "", testa.partition("\n\n")[2])) < 8:
                return True
            self.scuse, self.attesa = False, senza_scuse(self.attesa)
            testa = self.attesa.lstrip()
        if len(testa) < 10 and any(x.startswith(testa) for x in ("L'utente ", "L’utente ", "The user ")):
            return True
        if self._comincia_in_inglese(testa):
            return True
        if self.dal_modulo is None:
            self.dal_modulo = formato.comincia_dal_modulo(testa)
        if self.dal_modulo is not False:
            return True   # ragiona sul modulo, o ancora non si sa: la risposta vera arriva dopo
        if not _APRE_CON_L_UTENTE.match(testa) or self._parla_di_utenti():
            self.in_testa = False
            return False
        prima, a_capo, dopo = testa.partition("\n\n")
        if not a_capo and len(testa) < 1500:
            return True
        self.in_testa = False
        if a_capo and (_FA_UN_PIANO.search(prima) or _L_UTENTE_VUOLE.match(prima) and not any(_CHIEDE_UN_RIASSUNTO.search(_senza_note(x)) for x in self._testi(("user",)))):
            self.attesa = dopo.lstrip()
        return False


# «nello studio citato dal manuale», «secondo il manuale di Jack»: il manuale lo vede solo Jack.
_COME_DICE_IL_MANUALE = re.compile(r"(?i)(?P<prima>, )?\b(?:secondo|stando al?|come (?:dice|riporta|indica|spiega)) (?:il |al )?manuale(?: di jack)?\b(?! d[ei'])(?P<dopo>[,:]?) ?(?P<poi>\w?)")
_DAL_MANUALE = re.compile(r"(?i)[ ,]{1,2}(?:citat|riportat|indicat|scritt|contenut|spiegat)[oaie] (?:dal|nel|sul) manuale(?: di jack)?\b(?! d[ei'])")


# «Jack analizza: bagno che perde, idraulico chiede saldo. Prima di pagare…»: parla di se' a voce alta (24/12/2026).
_JACK_RAGIONA = re.compile(r"\A\s{0,20}Jack (?:analizza|ragiona|riflette|valuta|pensa|controlla|risponde|legge)\b[^\n.!?]{0,200}[.!?\n]\s{0,20}(?=[A-ZÀ-Ý*#«\d])")


# «Qui sono elencate solo le regole per il campeggio, quindi non si applicano al tuo viaggio. Le ignoro e preparo la lista»: parla di una scheda che chi legge non vede.
_LE_IGNORO = re.compile(r"(?i)\b(?:le|li|la|lo) ignoro\b|\bqui (?:sono|ci sono) (?:elencat\w+ |riportat\w+ )?solo\b")


# «…, usando le informazioni che trovi nel manuale (ma senza citarlo).»: un'istruzione per lui finita nella risposta (24/12/2026).
_SCALATE_DAL_MANUALE = re.compile(r"(?i),? (?:con (?:le|la|gli|i) \w{3,14} )?(?:scalat|adattat|ripres|calcolat|ricavat)[oaie] (?:dal|sul|col) manuale(?: di jack)?\b(?! d[ei'])")   # «con le dosi scalate dal manuale» (30/12/2026)
_USANDO_IL_MANUALE = re.compile(r"(?i)[ ,]{1,2}(?:usando|utilizzando|seguendo|in base a|basandomi su|sulla base di|partendo da)(?: \w+){1,4}? (?:che (?:trovi|trovo|ho|hai|ci sono|sono) )?(?:nel|dal|del|sul) manuale(?: di jack)?\b(?! d[ei'])(?: ?\([^()\n]{0,60}\))?")
_IL_MANUALE_DICE = re.compile(r"(?im)(?P<prima>^[-*•> \t]*|[.!?] )il manuale(?: di jack)? (?:dice|spiega|riporta|indica|ricorda) che (?P<segni>[*_«\"]{0,3})(?P<poi>\w)")
_HO_VERIFICATO_SUL_MANUALE = re.compile(r"(?im)(?:^|(?<=[.!?]) )(?:ho|abbiamo) (?:verificat|controllat|ricavat|pres)[oaie] [^.!?\n]{0,60}(?:nel|dal|del|sul|col|con il) manuale(?: di jack)?\b(?! d[ei'])[^.!?\n]{0,160}[.!?]?")


# «Per la normativa italiana (manuale Jack): …», «Tassi veri 2026 (manuale: conto deposito)» (31/12/2026).
_FRA_PARENTESI_IL_MANUALE = re.compile(r"(?i) ?[(\[](?:fonte: ?|dal |dati dal |v\. |vedi |secondo il |come da )?(?:il )?manuale(?:(?: di)? jack)?(?:[:,–-] ?[^()\[\]\n]{0,120})?[)\]]")
_MANUALE_JACK = re.compile(r"(?i)\b(?:secondo |come da |dal )(?:il )?manuale jack\b[,:]? ?(\w?)")


def _senza_manuale(testo: str, chiesto: str) -> str:
    inizio, _, resto = testo.partition("\n\n")
    if len(inizio) <= 500 and re.search(r"(?i)\bignoro\b", inizio) and len(resto) >= 80 and _LE_IGNORO.search(inizio):
        tenute = [f for f in re.split(r"(?<=[.!?…])\s+", inizio) if not _LE_IGNORO.search(f)]
        testo = "\n\n".join(x for x in (" ".join(tenute), resto) if x)
    if testo.lstrip().startswith("Jack ") and "jack" not in chiesto.lower():
        resto = _JACK_RAGIONA.sub("", testo)
        testo = resto if len(resto) >= 40 else testo
    if "manuale" not in testo.lower() or re.search(r"(?i)manual|istruzion|libretto", chiesto):
        return testo
    testo = re.sub(r"(?i)\b(segui) i passi del manuale\b(?! d[ei'])", r"\1 questi passi", _DAL_MANUALE.sub("", _USANDO_IL_MANUALE.sub("", _SCALATE_DAL_MANUALE.sub("", testo))))
    testo = _MANUALE_JACK.sub(lambda m: m[1].upper() if m[0][:1].isupper() else m[1], _FRA_PARENTESI_IL_MANUALE.sub("", testo))
    testo = _IL_MANUALE_DICE.sub(lambda m: m["prima"] + m["segni"] + m["poi"].upper(), testo)
    testo = _HO_VERIFICATO_SUL_MANUALE.sub("", testo).strip() or testo
    return _COME_DICE_IL_MANUALE.sub(lambda m: (" " if m["dopo"] else ", ") + m["poi"] if m["prima"] else m["poi"].upper() if m[0][:1].isupper() else m["poi"], testo)


def pulita(testo: str, chiesto: str) -> str:
    """Una risposta arrivata intera, senza il ragionamento in cima. Se resterebbe vuota, com'era."""
    f = Filtro(({"role": "user", "content": chiesto or ""},))
    if not isinstance(testo, str) or _INIZIO.search(testo):
        return testo
    detto = f.metti(testo) + f.fine()
    return _senza_manuale(("".join(f.mostrato) if f.nascosto else detto).strip() or testo, chiesto or "")


def sistema(messaggio: dict, messages=(), tools=None, tagliata: bool = False) -> bool:
    """La stessa cosa su un messaggio arrivato intero (formato OpenAI): toglie dal testo le chiamate e le mette al loro posto;
    «chiamata_rotta» se ce n'era una che non si legge. Vero = era tagliata, ma si va avanti lo stesso (vedi aggiungi)."""
    testo = messaggio.get("content")
    if not isinstance(testo, str) or not testo:
        return False
    f = Filtro(messages, tools, risposta=False)
    messaggio["content"] = f.metti(testo) + f.fine()
    return aggiungi(messaggio, f, tagliata)


def aggiungi(messaggio: dict, f: Filtro, tagliata: bool = False) -> bool:
    """Le chiamate trovate dal filtro dentro il messaggio, se il servizio non le ha gia' lette lui. tagliata: la risposta e' finita
    per lunghezza, quindi forse a meta' della chiamata: non parte. Se pero' ne aveva scritte altre prima, a modo suo, quelle sono intere: parte la prima, e della lunghezza non importa piu' (vero)."""
    if messaggio.get("tool_calls"):
        if f.guarda and isinstance(messaggio.get("content"), str):
            messaggio["content"] = chiamate_scritte.togli(messaggio["content"], f.noti).strip()   # quello che dice intanto si vede fra i passaggi
        return False
    f.a_meta = f.a_meta or tagliata
    if chiamate := f._a_modo_suo() if tagliata else f.chiamate():
        messaggio["tool_calls"] = chiamate
        if not f.dentro:
            messaggio["content"] = None
        return tagliata
    if f.dentro or f.guasta or tagliata and f.partita:
        messaggio["chiamata_rotta"] = f.guasta if f.guasta not in ("", "rotta") and not tagliata else True
    if f.nascosto:
        messaggio["content"] = "".join(f.mostrato)
    if f.inventata:
        messaggio["content"] = ""
    if f.guarda and isinstance(messaggio.get("content"), str):   # quella che non e' partita, in chat non ci resta: nemmeno la frase che la presentava, gia' passata
        intero = "".join(f.mostrato) if f.partita is False and f.guasta and not f.inventata and not f.dentro else messaggio["content"]
        resta = chiamate_scritte.togli(intero, f.noti, f.messages)
        messaggio["content"] = "" if isinstance(resta, str) and resta.strip() != intero.strip() and chiamate_scritte.solo_resti(resta) else resta   # «url: ucicinemas.it», scritto sopra al nome
        if f.tolta and isinstance(messaggio["content"], str):
            messaggio["content"] = re.sub(r"(?<=\w)[ \t]{0,3}:\s*\Z", ".", messaggio["content"])   # «…ma non lo eseguo perché main.py lo usa ancora:», e sotto non c'e' piu' niente
    return False


# ------------------------------------------------------------------------------------------------ leggere una chiamata
def _schemi(tools) -> dict[str, dict]:
    return {t["function"]["name"]: t["function"].get("parameters") or {} for t in tools or [] if t.get("function", {}).get("name")}


def _json(testo: str):
    """Il primo oggetto o elenco JSON del testo, anche scritto alla maniera di Gemma ({query: <|"|>…<|"|>}). None se non c'e'."""
    inizio = min((i for i in (testo.find("{"), testo.find("[")) if i >= 0), default=-1)
    if inizio < 0:
        return None
    testo = testo[inizio:]
    for prova in (testo, _alla_gemma(testo)):
        try:
            return json.JSONDecoder(strict=False).raw_decode(prova)[0]
        except ValueError:
            continue
    return None


def _alla_gemma(testo: str) -> str:
    testo = re.sub(r'<\|"\|>(.*?)<\|"\|>', lambda m: json.dumps(m[1], ensure_ascii=False), testo, flags=re.S)
    return re.sub(r"([{,]\s*)([A-Za-z_]\w*)\s*:", r'\1"\2":', testo)


def _valore(testo: str, tipo: str):
    """Nei formati a etichette tutto e' testo: numeri, si'/no ed elenchi tornano quello che lo strumento si aspetta."""
    testo = testo.strip()
    if tipo in ("integer", "number", "boolean", "array", "object"):
        try:
            return json.loads(testo.lower() if tipo == "boolean" else testo)
        except ValueError:
            return testo
    return testo


def _nome_di(dati: dict) -> str:
    funzione = dati.get("function")
    return str(dati.get("name") or dati.get("tool") or (funzione.get("name") if isinstance(funzione, dict) else funzione) or "")


def _chiamata(nome: str, argomenti, schemi: dict[str, dict]) -> dict | None:
    if isinstance(argomenti, str):
        argomenti = _json(argomenti)
    if not isinstance(argomenti, dict):
        return None
    if nome not in schemi and _ALTRI_NOMI.get(nome) in schemi:
        nome = _ALTRI_NOMI[nome]
        if "query" not in argomenti:
            argomenti = {"query": next((v for v in argomenti.values() if isinstance(v, str)), "")}
    if not nome and argomenti:
        chiavi = set(argomenti)
        nome = next((n for n in _SE_MANCA_IL_NOME if n in schemi and set(schemi[n].get("required") or ["?"]) <= chiavi <= set(schemi[n].get("properties") or ())), "")
    if nome not in schemi:
        return None
    return {"id": f"call_{secrets.token_hex(4)}", "type": "function", "function": {"name": nome, "arguments": json.dumps(argomenti, ensure_ascii=False)}}


def _da_json(dati, schemi: dict[str, dict]) -> list[dict]:
    fuori = []
    for d in dati if isinstance(dati, list) else [dati]:
        if not isinstance(d, dict):
            continue
        funzione = d["function"] if isinstance(d.get("function"), dict) else d
        argomenti = next((funzione[k] for k in ("arguments", "parameters", "args", "input") if k in funzione), None)
        nome = _nome_di(d)
        fuori.append(_chiamata(nome, argomenti if argomenti is not None else {} if nome else d, schemi))
    return [c for c in fuori if c]


def _come_python(testo: str, schemi: dict[str, dict]) -> dict | None:
    """ricerca_web(query="orari museo"), anche dentro print(…) o con .call(…)."""
    if not (m := re.search(r"\b([A-Za-z_]\w*)(?:\.call)?\(", re.sub(r"\bprint\(", " ", testo))) or m[1] not in schemi and m[1] not in _ALTRI_NOMI:
        return None
    resto = testo[testo.index(m[1]):]
    for fine in sorted((i + 1 for i, c in enumerate(resto) if c == ")")):
        try:
            nodo = ast.parse(resto[:fine].replace(".call(", "(", 1), mode="eval").body
            nomi = list(schemi.get(_ALTRI_NOMI.get(m[1], m[1]), {}).get("properties") or ())
            argomenti = {**dict(zip(nomi, (ast.literal_eval(a) for a in nodo.args))), **{k.arg: ast.literal_eval(k.value) for k in nodo.keywords if k.arg}}
        except (SyntaxError, ValueError, AttributeError):
            continue
        return _chiamata(m[1], argomenti, schemi)
    return None


# «_pc_file_cambia{"azione": "copia", …}_», e sotto «il file ora contiene tutti i capitoli»: la chiamata giusta, scritta invece che fatta. Non era partito niente (26/12/2026).
_SU_UNA_RIGA = re.compile(r"(?m)^[ \t>*_`«•-]{0,8}(?P<nome>[a-z]{2,20}(?:_[a-z0-9]{1,20}){1,4})(?=[ \t]{0,3}\{)")
_NON_CONTANO = ("spiegazione", "mi_aspetto", "serie")


def _in_mezzo_al_testo(testo: str, schemi: dict[str, dict], messages) -> list[dict]:
    """Le chiamate vere, coi loro dati, scritte su una riga loro. Non quelle che ha gia' fatto (le racconta), ne' se sotto c'e' una domanda (le propone)."""
    fuori: list[dict] = []
    for m in _SU_UNA_RIGA.finditer(testo[:20_000]):
        dati = _json(testo[m.end():]) if m["nome"] in schemi else None
        if not isinstance(dati, dict) or not dati or not set(dati) <= {*(schemi[m["nome"]].get("properties") or ()), *_NON_CONTANO}:
            continue
        if (m["nome"], _senza_spiegazioni(dati)) not in _gia_fatte(messages):
            fuori.append(_chiamata(m["nome"], dati, schemi))
    if fuori and re.search(r"\?[\s*_»\")]{0,6}\Z", testo):
        return []
    return [c for c in fuori if c][:_MASSIMO]


def _senza_spiegazioni(dati: dict) -> str:
    return json.dumps({k: v for k, v in dati.items() if k not in _NON_CONTANO}, ensure_ascii=False, sort_keys=True)


def _gia_fatte(messages) -> list[tuple[str, str]]:
    """Le chiamate partite da quando l'utente ha scritto l'ultima volta."""
    fatte: list[tuple[str, str]] = []
    for m in reversed(messages or ()):
        if m.get("role") == "user" and not e_una_nota(m.get("content")):
            break
        for c in m.get("tool_calls") or ():
            f = c.get("function") or {}
            dati = _json(str(f.get("arguments") or ""))
            if isinstance(dati, dict):
                fatte.append((str(f.get("name") or ""), _senza_spiegazioni(dati)))
    return fatte


_TUTTA_UNA_CHIAMATA = re.compile(r"(?s)(?:call:\s*|functions\.)?([A-Za-z_]\w*)\s*(?:\(.*\)|\{.*\})")
_CHIAMA = re.compile(r"<\|?tool_calls?\|?>|</?(?:TOOLCALL|toolcall)>|</?(?:minimax|seed):tool_call>|<\|tool_call_start\|>|<\|tool_call_(?:begin|end)\|>|<function_call>|<\|function_call\|?>|<start_function_call>|\[TOOL_CALLS\]|<\|python_tag\|>|"
                     r"<\|channel\|>commentary|```tool_\w+|(?=<function=)|(?=<invoke name=)|(?=\bto=functions\.)|<｜tool▁calls?▁begin｜>")
_NOME = re.compile(r"<function=\s*\"?([\w.-]+)|<invoke name=\"([\w.-]+)\"|\bfunctions\.([\w-]+)|<｜tool▁sep｜>([\w.-]+)|\bcall:\s*([\w.-]+)\s*\{|^\s*([A-Za-z_][\w.-]*)\s*(?:\[ARGS\]|\n?\s*<arg_key>|\n?\s*<parameter|\s*\{)")
_PARAMETRO = re.compile(r"<parameter(?:=\s*\"?([\w.-]+)\"?|\s+name=\"([\w.-]+)\")\s*>(.*?)(?=</parameter>|<parameter[ =]|</function>|</invoke>|</tool_call>|\Z)|"
                        r"<arg_key>(.*?)</arg_key>\s*<arg_value>(.*?)(?=</arg_value>|\Z)", re.S)


def _a_righe(pezzo: str, schemi: dict) -> dict | None:
    """<tool_call>, e dentro il nome e sotto «url: ucicinemas.it». Solo per quelle che guardano: di un testo da scrivere non si saprebbe dove finisce, e la rifa'."""
    righe = [r.strip() for r in pezzo.split("\n") if r.strip() and not r.strip().startswith("</")][:12]
    nome = righe[0].strip(" `*:") if righe else ""
    dati = [re.fullmatch(r"(\w{1,30})\s?[:=]\s?(\S[^\n]{0,600})", r) for r in righe[1:]]
    return _chiamata(nome, {m[1]: m[2].strip(" \"'") for m in dati}, schemi) if nome in schemi and nome in chiamate_scritte.GUARDANO and all(dati) else None


def leggi(scritta: str, tools) -> list[dict]:
    """Le chiamate scritte nel testo → [{"id", "type", "function": {"name", "arguments"}}]. Quelle che non si leggono non ci sono."""
    schemi = _schemi(tools)
    fuori: list[dict] = []
    for pezzo in _CHIAMA.split(_INVENTA_IL_RISULTATO.split(scritta, maxsplit=1)[0]):
        if not pezzo or not pezzo.strip(" \n>|"):
            continue
        m = _NOME.search(pezzo)
        nome = next((g for g in m.groups() if g), "") if m else ""
        parametri = _PARAMETRO.findall(pezzo)
        if parametri:
            tipi = {k: str(v.get("type") or "") for k, v in (schemi.get(nome, {}).get("properties") or {}).items() if isinstance(v, dict)}
            coppie = {(a or b or c).strip(): (d if (a or b) else e) for a, b, d, c, e in parametri}
            trovate = [_chiamata(nome, {k: _valore(v, tipi.get(k, "")) for k, v in coppie.items()}, schemi)]
        else:
            dati = _json(pezzo[m.end() - (pezzo[m.end() - 1] == "{"):] if m else pezzo)
            if nome and isinstance(dati, dict) and not (_nome_di(dati) in schemi and ("arguments" in dati or "parameters" in dati)):
                trovate = [_chiamata(nome, dati, schemi)]
            elif dati is not None:
                trovate = _da_json(dati, schemi)
            else:
                trovate = [_come_python(pezzo, schemi) or _a_righe(pezzo, schemi)]
        fuori += [c for c in trovate if c]
    return fuori[:_MASSIMO]
