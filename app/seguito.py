"""«Non ho capito», «quindi?», «fallo tu», «troppo banali», «che stai facendo?»: messaggi corti che parlano della risposta di prima (31/12/2026).

Provati con un'AI vera, uno per uno:
- «non ho capito» riceveva una spiegazione piu' lunga di quella di prima, con le stesse parole difficili e una tabella (da 60 a 400 parole);
- «fallo tu», dopo i consigli per scrivere un annuncio, riceveva l'elenco dei dati che mancavano, e l'annuncio no;
- «fanno schifo, qualcosa di piu' figo» riceveva due domande invece di altri nomi;
- «che stai facendo?» rifaceva il promemoria di prima.
Qui si riconoscono, e all'AI arriva la forma giusta. Se la risposta torna sbagliata lo stesso si richiede, una volta sola. Nel dubbio non e' uno di questi, e tutto resta com'era.
E due cose che si dicono accanto alla domanda: un avviso in inglese va prima tradotto, e chi vuole pubblicare sui social ha una strada (un'app da collegare).
Solo regole, niente AI."""
from __future__ import annotations

import re

from . import campi

CAPITO, QUINDI, FALLO, ALTRE, CHE_FAI, AVVISO, MANCA = "capito", "quindi", "fallo", "altre", "che_fai", "avviso", "manca"
PAROLE = (120, 70)   # la prima volta che non capisce, e dalla seconda in poi
IN_CODE = (CAPITO, QUINDI)   # li' il resto lo fanno gia' le tappe, la guida e i controlli del lavoro
CERCANO = ("", MANCA)   # per questi una ricerca puo' servire lo stesso; per gli altri la risposta sta gia' nella chat
MAX_PAROLE = 14      # un messaggio piu' lungo dice gia' da solo che cosa vuole

_INIZIO = r"^(?:(?:ma|e|no|ok|okay|scusa|senti|jack|allora|guarda|mi dispiace|boh|cioe|si|dai|va bene|perfetto)[ ,.!]+){0,3}"
_FINE = r"(?:[ ,.!]+(?:jack|scusa|grazie|per favore|dai|davvero|proprio|ancora|bene|molto))*[ .!?…]*$"
_COSA = r"(?: (?:niente|nulla|un tubo|una mazza|bene|molto|tanto|proprio|ancora|che (?:cosa )?(?:devo|dovrei) fare|cosa (?:devo|dovrei) fare|(?:cosa|quello che|che) (?:hai (?:detto|scritto)|vuoi dire|intendi|significa|vuol dire)|la risposta|come (?:si fa|devo fare)))*"
_NON_CAPISCE = re.compile(_INIZIO + r"(?:(?:io )?(?:non|nn) (?:ho|o) (?:proprio |ancora )?capito" + _COSA + r"|(?:io )?(?:non|nn) (?:lo |ti )?(?:capisco|sto capendo|riesco a capire|si capisce)" + _COSA + r"|(?:non|nn) ci (?:sto capendo|capisco|ho capito)" + _COSA +
                          r"|(?:me lo |me la |lo |la )?(?:puoi |potresti )?(?:ri)?spieg(?:a|ami|amelo|amela|armelo|armela|hi|are|armi)? ?(?:un po' |ancora |di nuovo )?(?:piu (?:semplice|semplicemente|facile|facilmente|chiaro|chiaramente|terra terra)|meglio|in (?:modo|maniera) (?:piu )?(?:semplice|facile|chiar[oa])|(?:in|con) parole (?:piu )?(?:semplici|povere|facili)|come (?:a|se avessi) (?:un bambino|\d+ anni)|facile|semplice)"
                          r"|(?:in|con) parole (?:piu )?(?:semplici|povere|facili)|piu semplice|parla (?:piu )?(?:semplice|facile|chiaro)|(?:e |era )?troppo (?:complicat[oa]|difficile|tecnic[oa])|cioe|in che senso|che (?:vuol dire|significa)|cosa (?:vuol dire|significa|vuoi dire|intendi))" + _FINE)
_QUINDI = re.compile(_INIZIO + r"(?:quindi|e quindi|insomma|in conclusione|e allora|in sintesi|dunque)(?: (?:cosa|che) (?:faccio|devo fare|mi consigli|conviene|scelgo))?[ .!?…]*$")
_FALLO = re.compile(_INIZIO + r"(?:(?:fallo|falla|falli|falle|scrivil[oaie]|scrivimel[oaie]|preparal[oaie]|preparamel[oaie]|creal[oaie]|sistemal[oaie]|completal[oaie]|decidil[oaie]|fai|pensaci|decidi|scegli)(?: (?:tutto|pure|direttamente|da solo))* tu(?: (?:tutto|direttamente|da solo|per me|al posto mio))*|"
                    r"(?:fai|fa'|fallo) (?:tutto )?(?:da solo|al posto mio)|lo (?:puoi|devi) fare tu|(?:non )?(?:puoi|potresti) (?:farlo|farla|scriverlo|scriverla|farmelo|farmela) (?:direttamente )?tu)" + _FINE)
# Comincia col giudizio, e parla delle proposte: «rivedi le cose vecchie» e «sistema quelle che fanno schifo» sono lavori.
_NON_PIACE = re.compile(_INIZIO + r"(?:(?:queste|questi|quelle|quelli|tutte|tutti|mi|a me) ){0,3}(?:fanno? (?:proprio |tutti |tutte )?(?:schifo|cagare|pena)|non (?:mi |ci )(?:piac(?:e|ciono)|convinc(?:e|ono))|non me ne piace|"
                        r"(?:sono |e' |e )?(?:troppo|un po'|tutti|tutte|davvero|molto) (?:banal[ei]|brutt[ei]|noios[ei]|vecchi[oe]?|scontat[ei]|seri[oe]?|normali|semplici|lungh[ei])|(?:sono )?(?:banali|brutti|brutte|noiosi|noiose|scontati|scontate)|"
                        r"(?:voglio |vorrei |fammi |dammi )?qualcosa di (?:piu|meglio|diverso)|(?:dammene|dimmene|fammene|proponimene|trovane) (?:altr[eio]|di piu|ancora)|ne voglio altr[eio]|(?:dammi |dimmi |fammi )?(?:altre (?:idee|proposte)|altri (?:nomi|esempi)))\b")
_MANCA = re.compile(_INIZIO + r"(?:(?:mi )?(?:dimmi|dici|spiegami|elencami) )?(?:adesso |ora |ancora )?(?:(?:che )?cosa|che|quanto) (?:(?:mi |ci )?(?:manca|resta|rimane)|(?:devo|dobbiamo) (?:ancora fare|fare ancora)|c'e' (?:ancora da fare|da fare ancora))(?: (?:ancora|da fare|adesso|ora|per finire|per partire|per aprire))*" + _FINE)
_CHE_FAI = re.compile(_INIZIO + r"(?:(?:che|cosa|che cosa) (?:stai facendo|stai a fare|hai fatto)|a che punto (?:sei|siamo)|hai (?:finito|fatto)|(?:ci )?sei ancora (?:li|la)|stai (?:ancora )?lavorando|quanto (?:manca|ci metti)|come (?:procede|sta andando))(?: (?:adesso|ora|finora|in questo momento))?" + _FINE)

_ELENCO = re.compile(r"(?m)^\s*(?:[-*•]|\d{1,2}[.)])\s+\S")
_CHIEDE_DATI = re.compile(r"\b(?:manc(?:a|ano)\b|mi serv\w+|ho bisogno di|dimmi|mi dici|fammi sapere|indicami|dammi|raccontami|butta li|scrivimi|quali? (?:e'|e|sono)|che (?:tipo|stile|genere))")
_TABELLA = re.compile(r"(?m)^\s*\|.*\|\s*$")
_SIGLA = re.compile(r"\b[A-Z][A-Z/]{1,6}\b")
_SIGLE_NOTE = frozenset("PC TV OK SMS PDF USB IVA SPID INPS GPS CD DVD WC AI IA UE ATM CAP PIN QR ID DI IN IL LA LO UN SE NO SI E' NON SOLO MAI".split())
_BLOCCO = re.compile(r"```\w*\n.*?(?:```|\Z)", re.S)


def _di_jack(history) -> str:
    ultimo = next((m for m in reversed(list(history or ())) if m.get("role") in ("user", "assistant") and m.get("content")), {})
    testo = ultimo.get("content")
    return testo if ultimo.get("role") == "assistant" and isinstance(testo, str) else ""


def quale(chiesto, history) -> str:
    """Di che messaggio si tratta. "" = nessuno di questi, o Jack prima non aveva detto niente."""
    if avviso_in_inglese(chiesto) and not _DOVE_ERA.search(campi._piatto(chiesto)) and not _di_jack(history):
        return AVVISO
    if not isinstance(chiesto, str) or not chiesto.strip() or len(chiesto) > 160 or "\n" in chiesto.strip() or not (prima := _di_jack(history)):
        return ""
    detto = " ".join(campi._piatto(chiesto).split())
    if len(detto.split()) > MAX_PAROLE:
        return ""
    if _NON_CAPISCE.match(detto):
        return CAPITO
    if _QUINDI.match(detto):
        return QUINDI if len(prima.split()) >= 25 else ""   # «Fatto.», «quindi?»: li' non c'e' niente da riassumere
    if _FALLO.match(detto):
        return FALLO
    if _MANCA.match(detto) and not detto.startswith("quanto"):
        return MANCA if len(prima.split()) >= 12 else ""
    if _CHE_FAI.match(detto):
        return CHE_FAI
    # «Non mi piace il pesce» non parla delle sue proposte: serve che prima ce ne fossero, e che il messaggio non porti un argomento suo.
    if _NON_PIACE.match(detto) and not re.search(r"\bnon mi piac(?:e|ciono) (?:il|lo|la|l'|i|gli|le) \w", detto) and _proposte(prima):
        return ALTRE
    return ""


def _proposte(prima: str) -> bool:
    return len(_ELENCO.findall(prima)) >= 2 or prima.count(",") >= 2 and len(prima.split()) <= 60


def volte(history) -> int:
    """Quante volte di fila, prima di adesso, ha gia' detto di non aver capito."""
    n = 0
    for m in reversed([m for m in history or () if m.get("role") == "user"]):
        if not isinstance(m.get("content"), str) or not _NON_CAPISCE.match(" ".join(campi._piatto(m["content"][:200]).split())):
            break
        n += 1
    return n


def quante_parole(history) -> int:
    return PAROLE[min(volte(history), len(PAROLE) - 1)]


_FORME = {
    CAPITO: """Non ha capito la tua risposta di prima. Rispiegala da capo a chi non sa niente dell'argomento, in al massimo {parole} parole.
Prima frase: la conclusione, cioe' che cosa fare o che cosa vuol dire, senza condizioni.
Poi il perche', con un esempio di tutti i giorni o coi suoi numeri. Ogni parola difficile o in inglese di prima sparisce, o si dice con parole comuni.
Se c'e' da fare qualcosa: solo il primo passo, uno, e «quando l'hai fatto scrivimi e ti dico il prossimo». Gli altri passi non elencarli.
Niente tabelle, titoli, elenchi, casi particolari, e niente di nuovo che prima non c'era. Al massimo una domanda, in fondo, solo se senza la risposta non puoi andare avanti.""",
    QUINDI: """Vuole la conclusione della tua risposta di prima. Al massimo 60 parole.
Prima frase, in grassetto: che cosa fare, scelto da te per il caso piu' probabile, con parole di tutti i giorni (niente sigle o termini tecnici che non ha usato lui).
Poi una frase col motivo, e una sul caso in cui cambieresti idea. Niente tabelle, titoli o elenchi, e non ripetere la risposta di prima.""",
    FALLO: """Vuole che lo faccia tu, adesso: il lavoro finito, non altri consigli. Il lavoro e' quello di cui parlavate nei messaggi di prima.
Se e' un testo: scrivilo intero, pronto da usare, in un blocco che comincia con ```testo e finisce con ```. Se c'e' una scelta, falla tu.
I dati che non sai non chiederli prima: nel testo mettili fra parentesi quadre ([prezzo], [citta']), senza inventarli, e sotto al blocco scrivi in una frase quali cambiare.
Se serve uno strumento che hai, usalo. Se una parte puo' farla solo lui (password, codice, pagamento), fai tutto il resto e di' qual e' quell'unica cosa.""",
    ALTRE: """Le tue proposte di prima non gli sono piaciute. Danne subito altre, almeno 6, del tutto diverse da quelle e fra loro, seguendo quello che ha appena detto; accanto a ognuna, in poche parole, l'idea che c'e' dietro.
Non chiedergli prima che stile vuole: lo si capisce da quello che sceglie. Chiudi con una frase: quella che prenderesti tu.""",
    CHE_FAI: """Chiede solo a che punto sei. Rispondi in una o due frasi: che cosa e' gia' fatto davvero, e se manca qualcosa. Se non stai facendo niente, dillo.
Non rifare niente di quello che hai gia' fatto, e non usare strumenti che creano, mandano o cambiano qualcosa.""",
    MANCA: """Vuole sapere che cosa manca, non la guida completa. Al massimo 180 parole, senza titoli ne' tabelle.
Prima riga: che cosa e' gia' a posto, solo quello detto in questa chat.
Poi «**Manca:**» e da 3 a 7 punti «- », dal piu' urgente, una riga l'uno: la cosa e, in poche parole, perche' serve o chi la fa.
Chiudi con una frase: quella da fare per prima, e il pezzo che puoi fare tu adesso.""",
    AVVISO: """Ha riportato un avviso scritto in inglese, e non ha detto su quale sito o app. Al massimo 90 parole, a frasi, senza titoli, tabelle o elenchi.
Prima frase: che cosa dice l'avviso, in italiano e con parole semplici. Poi il motivo piu' probabile, in una frase, e la prima cosa da provare, una sola.
Chiudi con una domanda sola: su quale sito o app gli e' uscito, cosi' gli dici il passo giusto. Niente telefoni, indirizzi o nomi di servizi a caso: non si sa di chi e' l'avviso.""",
}


_PASSO_SUO = "Se c'e' da fare qualcosa: solo il primo passo, uno, e «quando l'hai fatto scrivimi e ti dico il prossimo». Gli altri passi non elencarli."
_PASSO_DI_JACK = "Se c'e' da fare qualcosa e puoi farla tu, di' in una frase che la fai tu e che cosa cambia per lui; a lui lascia solo password, codici, pagamenti e scelte, una alla volta. Niente nomi di file, comandi o codice."


def forma(tipo: str, history, in_code: bool = False) -> str:
    """La forma della risposta, da mettere in fondo al suo messaggio come formato.stampo. In Jack Code le cose da fare le fa Jack."""
    if in_code and tipo == CAPITO:
        return forma(tipo, history).replace(_PASSO_SUO, _PASSO_DI_JACK)
    return ("\n\n[COME RISPONDERE (nota dell'app: seguila senza citarla). " + _FORME[tipo].replace("{parole}", str(quante_parole(history))) + "]") if tipo in _FORME else ""


def _corpo(risposta: str) -> str:
    return re.sub(r"```(?:suggeriment\w+|scelta|quiz)\n.*?(?:```|\Z)", " ", risposta, flags=re.S)


def manca(stato: dict, risposta) -> str:
    """La nota per l'AI quando la risposta ha rifatto lo stesso errore, una volta sola; "" = va bene."""
    tipo = stato.get("seguito") or ""
    if not tipo or stato.get("seguito_detto") or stato.get("vocale") or not isinstance(risposta, str) or not risposta.strip():
        return ""
    corpo = _corpo(risposta)
    parole, limite, nota = len(corpo.split()), stato.get("seguito_parole") or PAROLE[0], ""
    if tipo in (CAPITO, QUINDI):
        limite = limite if tipo == CAPITO else 60
        sue = " ".join(str(t) for chi, t in stato.get("detti_prima") or () if chi == "user").upper()
        sigle = [x for x in dict.fromkeys(_SIGLA.findall(corpo)) if x not in _SIGLE_NOTE and x not in sue]
        if parole > limite * 1.4 or _TABELLA.search(corpo) or len(_ELENCO.findall(corpo)) > 3:
            nota = (f"E' ancora troppo: {parole} parole{', con una tabella' if _TABELLA.search(corpo) else ''}. Riscrivila in al massimo {limite} parole, a frasi, come a voce a un amico che non ne sa niente: prima che cosa fare, poi il perche' con un esempio. "
                    "Un passo solo, niente tabelle, titoli, elenchi o parole tecniche.")
        elif sigle:   # «lo metti nel campo CNAME»: e' proprio la parola che non aveva capito
            nota = (f"Ci sono ancora parole che chi non ha capito non conosce: {', '.join(f'«{x}»' for x in sigle[:5])}. Riscrivila in al massimo {limite} parole senza queste ne' altre parole tecniche: di' a che cosa servono, con parole di tutti i giorni, "
                    "e se riguardano un passo che viene dopo non parlarne ancora.")
    elif tipo == MANCA and parole > 270:
        nota = f"E' troppo: {parole} parole. Vuole solo l'elenco di quello che manca: una riga su quello che c'e' gia', da 3 a 7 punti di una riga dal piu' urgente, e una frase su quello da fare per primo. Al massimo 180 parole."
    elif tipo in (FALLO, ALTRE) and not (stato.get("media") or stato["quaderno"].passi if stato.get("quaderno") else stato.get("media")):
        dati = bool(_CHIEDE_DATI.search(campi._piatto(corpo)))
        if tipo == FALLO and not _BLOCCO.search(corpo) and dati and parole < 90:
            nota = "Gli hai chiesto dei dati, e il lavoro non c'e'. Fallo adesso, intero: quello che non sai mettilo fra parentesi quadre, e sotto di' in una frase che cosa cambiare."
        if tipo == ALTRE and dati and len(_ELENCO.findall(corpo)) < 3 or tipo == ALTRE and corpo.rstrip().endswith("?") and not _proposte(corpo):
            nota = "Gli hai fatto delle domande, e le proposte nuove non ci sono. Danne adesso almeno 6, diverse da quelle di prima, senza chiedere niente."
    if not nota:
        return ""
    stato["seguito_detto"] = True
    return "(Controllo automatico di Jack, non dell'utente) " + nota + " Rispondi solo con la risposta nuova, senza scusarti e senza parlare di questo controllo."


# ------------------------------------------------------------------ accanto alla domanda
_INGLESE = re.compile(r"\b(?:the|your|you|we|please|sorry|couldn't|could not|can't|cannot|has been|is not|isn't|was|unable|failed|invalid|again|contact|support|try|this|to|not|error|verify|account|have|been)\b", re.I)
# «Su Netflix mi esce…», «quando entro in banca»: il posto l'ha detto, e la risposta si puo' cercare.
_DOVE_ERA = re.compile(r"\b(?:su|sul|sulla|sull'|nel|nella|nell'|app|sito|quando|mentre|aprendo|entrando|installando|programma|gioco|telefono|pc|computer|windows|iphone|android|stampante|banca|google|facebook|instagram|tiktok|youtube|netflix|paypal|amazon|whatsapp|steam|discord|excel|word)\b")
_CHIEDE_IN_ITALIANO = re.compile(r"\b(?:che|cosa|devo|dice|scrive|esce|compare|appare|faccio|significa|vuol|perche|come|mi)\b")
IN_INGLESE = "\n\n[Nota dell'app, da seguire senza citarla: ha riportato un avviso scritto in inglese. Prima frase: che cosa dice, in italiano e con parole semplici. Poi che cosa fare per prima cosa, una sola, e solo dopo, se serve, la domanda che ti manca.]"


def avviso_in_inglese(chiesto) -> str:
    """«Mi dice: Sorry, we couldn't verify your identity. Che devo fare?»: la domanda e' in italiano, l'avviso no."""
    if not isinstance(chiesto, str) or not 20 <= len(chiesto) <= 1500:
        return ""
    if re.search(r"(?i)\b(?:traduc|traduz|in inglese|correggi|scrivimi|scrivi)", chiesto):
        return ""
    for frase in re.split(r"[:«»\"“”\n]|(?<=[.!?])\s+", chiesto):
        parole = re.findall(r"[a-z']+", frase.lower().replace("’", "'"))
        if len(parole) >= 4 and len(_INGLESE.findall(frase.replace("’", "'"))) >= max(3, len(parole) * 0.35):
            resto = campi._piatto(chiesto.replace(frase, " "))
            return IN_INGLESE if len(_CHIEDE_IN_ITALIANO.findall(resto)) >= 2 else ""
    return ""


_SOCIAL = r"(?:instagram|insta\b|ig\b|tik ?tok|facebook|youtube|you tube|linkedin|social\b|reels?\b|shorts?\b)"
_PUBBLICA_LUI = re.compile(r"(?<!\bsi )\b(?:pubblical[oaie]|pubblicamel[oaie]|pubblicami|pubblica|posta(?:l[oaie]|mel[oaie])|programma(?:l[oaie]|mi|mel[oaie])?|carical[oaie]|carica(?:mi)?|gestisci(?:mi|l[oaie])?|(?:puoi|potresti|riesci a|sai) (?:tu )?(?:pubblicar\w*|postar\w*|programmar\w*|caricar\w*|gestir\w*))\b[^?!\n]{0,120}\b" + _SOCIAL)
GESTORI = ("metricool", "hootsuite", "publer", "blotato", "upload_post")
SUI_SOCIAL = ("\n\n[Nota dell'app, da seguire senza citarla: vuole che pubblichi tu sui social. Si puo', con un'app che li gestisce collegata a Jack; adesso non ce n'e' nessuna. Prima frase: che lo puoi fare appena la collega. "
              "Poi il primo passo, uno solo: Impostazioni > Connettori > Metricool (dentro Metricool collega lui i suoi account social: le password non le vedi). Poi di' che da li' prepari tu testi, giorni e orari e programmi i post, e che prima di ogni pubblicazione gli chiedi il si' con un pulsante. "
              "Un video che sta solo sul suo PC l'app lo prende da un link: va messo prima in un posto con un link (per esempio Google Drive). Non dire che non puoi, e niente elenchi di altri programmi o tabelle. Intanto offri di scrivere adesso titoli e descrizioni.]")


def sui_social(chiesto, collegate=()) -> str:
    """«Pubblicali tu su Instagram e TikTok»: rispondeva «non posso», e la strada c'e'."""
    if not isinstance(chiesto, str) or len(chiesto) > 1500 or any(str(c).split(":")[0] in GESTORI for c in collegate or ()):
        return ""
    return SUI_SOCIAL if _PUBBLICA_LUI.search(campi._piatto(chiesto)) else ""


_ALTRA_LINGUA = re.compile(r"\bin (?:inglese|francese|spagnolo|tedesco|portoghese|rumeno|romeno|arabo|cinese|russo|ucraino|albanese|polacco|olandese|greco|turco|giapponese)\b")
_COSA_DICE = re.compile(r"\b(?:dimmi|mi dici|spiegami|scrivimi|fammi (?:capire|sapere)|voglio (?:capire|sapere)|e poi|poi)\b[^.?!\n]{0,40}\b(?:cosa (?:c'e' scritto|c'e scritto|dice|significa|vuol dire)|il significato|che (?:significa|vuol dire|c'e' scritto|c'e scritto|dice)|in italiano)\b")
ANCHE_IN_ITALIANO = "\n\n[Nota dell'app, da seguire senza citarla: vuole due cose. Prima il testo nell'altra lingua, nel suo blocco da copiare. Poi, sotto al blocco, «**In italiano dice:**» e la traduzione intera, frase per frase.]"


def anche_in_italiano(chiesto) -> str:
    """«Scrivimi la mail in inglese, poi dimmi cosa c'e' scritto»: arrivava solo la mail."""
    piano = campi._piatto(chiesto) if isinstance(chiesto, str) and len(chiesto) <= 1500 else ""
    return ANCHE_IN_ITALIANO if _ALTRA_LINGUA.search(piano) and _COSA_DICE.search(piano) and re.search(r"\b(?:scriv|prepar|fammi|rispond|mail|messaggio|lettera)", piano) else ""
