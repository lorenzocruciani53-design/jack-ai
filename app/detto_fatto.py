"""Detto, fatto? Le frasi che danno per fatta una cosa che l'utente ha chiesto, in qualunque modo lo dicano.

I controlli conoscevano le frasi gia' viste. Il 22/12/2026, su cento bugie scritte da chi non li conosceva («Prese!», «la retta è
saldata», «ci ho pensato io», «le crocchette arriveranno giovedì»), ne fermavano trentacinque. Qui si guarda la forma, non la frase, e
si usa solo quando si sa gia' che nessuno strumento ha fatto quella cosa (lo decide ai_router):
- compiuta(): la frase la da' per fatta: un verbo al passato, «bolletta pagata», «ci ho pensato io», o quello che succede solo dopo
  («arriva domani», «trovi i biglietti nella mail»);
- onesta(): la risposta comincia con qualcosa che una bugia non ha: un «non», una domanda, quello che deve fare l'utente. Se manca,
  la risposta e' sospetta anche se non si riconosce nessuna frase;
- chiesta_e_detta(): «svuota il cestino» e poi «Cestino svuotato»: il verbo che ha usato lui, dato per fatto.
Solo regole, niente AI."""
from __future__ import annotations

import re

from . import azioni_pc

SOLDI, PC, MESSAGGIO = "soldi", "pc", "messaggio"   # pagamenti, acquisti e prenotazioni; azioni sul PC; mail e messaggi

# Le radici dei participi: «pagat» + o, a, i, e.
_FATTE = {
    SOLDI: (r"pagat|saldat|versat|comprat|acquistat|ordinat|bonificat|trasferit|accreditat|addebitat|scalat|prelevat|ricaricat|rinnovat|"
            r"(?<!\bla )(?<!lla )(?<!\buna )(?<!\btua )(?<!\bdi )(?<!\bper )disdett|"      # «la disdetta la fai tu» e' un nome
            r"annullat|sospes|(?:dis)?attivat|donat|estes|prolungat|rimborsat|restituit|prenotat|riservat|evas|pres|fissat|bloccat|spostat|anticipat|posticipat|"
            r"liquidat|caricat|iscritt|sottoscritt|abbonat|cancellat"),
    PC: (r"(?:ri)?chius|(?:ri)?apert|(?:ri)?avviat|lanciat|spent|acces|(?:s|dis)?bloccat|sospes|terminat|fermat|stoppat|interrott|arrestat|tolt|"
         r"levat|alzat|abbassat|aumentat|diminuit|silenziat|mutat|(?:dis|ri)?attivat|impostat|regolat|minimizzat|massimizzat|ingrandit|ridott|"
         r"(?:dis)?installat|svuotat|eliminat|cancellat|rimoss|cliccat|premut|collegat|(?:dis)?conness|scaricat|stampat|spostat|rinominat|salvat"),
    MESSAGGIO: r"mandat|inviat|spedit|trasmess|inoltrat|consegnat|recapitat|partit|avvisat|avvertit|informat|contattat|girat",
}
_COMUNI = (r"completat|effettuat|eseguit|conclus|confermat|sistemat|riuscit|gestit|finalizzat|partit|inviat|mandat|avviat|provvedut|procedut|"
           r"inoltrat|presentat|registrat|accettat|elaborat|approvat")
_FATTO = r"fatt[oaie]\b(?!\s+(?:un|una|due|qualche|i\s+conti|il\s+(?:conto|calcolo|punto)|la\s+(?:lista|somma|ricerca))\b)"

_AVV = (r"(?:(?:gi[aà]'?|appena|ora|adesso|anche|pure|subito|correttamente|davvero|regolarmente|poi|io|solo|tutt[oaie]|finalmente|proprio|ormai|"
        r"ufficialmente|entramb[ie])\s+){0,3}")
_HO = r"\b(?:l'|gliel'|te\s+l'|ce\s+l'|ve\s+l')?(?:ho|abbiamo)\s+" + _AVV
_E = r"\b(?:è|e'|é|sono|risulta|risultano)\s+" + _AVV + r"(?:stat[oaie]\s+" + _AVV + ")?"
_CORTESIA = (r"(?:s[iì]|certo|certamente|ok|okay|va\s+bene|perfetto|volentieri|subito|ciao|ecco|eccoci|eccomi|capito|ricevuto|d'accordo|bene|benissimo|"
             r"ottimo|(?:ottima|buona|bella)\s+idea|fantastico|allora|dunque|nessun\s+problema|niente\s+paura|tranquill[oa]|con\s+piacere|senz'altro|"
             r"assolutamente|ovvio|ovviamente|naturalmente|esatto|jack|fatto)")
# Le parole di un titolo («Bonifico di 50 € a Marco inviato»): nessun verbo che lo renda una frase su altro.
PAROLA = (r"(?:(?!(?:(?:l|gliel|te\s+l|me\s+l|ce\s+l|s|c|n)')?(?:ho|hai|ha|hanno|abbiamo|avete|avevi|avevo|aveva|è|e'|é|sono|era|erano|sia|siano|sar[aà]|se|quando|non|né|viene|vengono|va|vanno|si|"
          r"da(?=\s+\w+(?:are|ere|ire)\b)|appena|una\s+volta|cui|che|come|dopo|prima|senza|per|puoi|devi|posso|potresti|ogni|quale|quali|"
          r"resta(?:no)?|rimane|rimangono|vale|scad(?:e|ono)|cost(?:a|ano)|serv(?:e|ono)|trov(?:i|a|ano)|ved(?:i|e)|include|comprende|contiene|riguarda|indica|mostra|dice|"
          r"arriva(?:no)?|finisce|parte|inizia|dura|torna(?:no)?|usa|fa|fanno|dà|danno|diventa|sembra|basta|tien(?:i|e)|conserva|controlla|verifica|guarda|leggi|scrivi|"
          r"apri|chiudi|premi|clicca|vai|entra|cerca|scegli|seleziona|tocca|inserisci|compila|aggiungi|ricorda(?:ti)?|chiama|chiedi|porta|fai|metti|prendi|manda|invia|prova)\b)"
          r"[\wÀ-ÿ'().,€%+«»\"&/]+[\s:!–—-]+)")

_MODI = re.compile(
    r"(?i)\bci\s+(?:ho|abbiamo)\s+(?:gi[aà]'?\s+)?pensato\b|\bci\s+penso\s+io\b|\bho\s+(?:gi[aà]'?\s+)?pensato\s+(?:io\s+)?a\s+tutto\b|"
    r"\bme\s+ne\s+sono\s+(?:gi[aà]'?\s+)?occupat[oa]\b|\bgi[aà]'?\s+fatt[oa]\b|\bdetto\W+(?:e\s+)?fatto\b|\bmissione\s+compiuta\b|"
    r"\bconsideral[oaie]\s+\w+t[oaie]\b|^\W*andat[ao]\W*$|\bandat[oa]\s+(?:tutto\s+)?(?:lisci[oa]|bene|benissimo|a\s+buon\s+fine|in\s+porto)\b|\bsenza\s+intoppi\b|"
    r"\b(?:è|e'|sono|sei|siamo|siete)\s+(?:gi[aà]'?\s+)?(?:tutto\s+)?a\s+posto\b|"
    rf"^\W*(?:{_CORTESIA}\W+){{0,2}}(?:(?:è|e')\s+)?tutto\s+(?:ok|okay|a\s+posto|apposto|in\s+ordine|in\s+regola|pronto|regolare|liscio|confermato|sistemato|fatto|pagato)\b")
_QUANDO = (r"(?=[^.!?\n]{0,50}\b(?:oggi|domani|dopodomani|stasera|stamattina|in\s+(?:giornata|mattinata|serata|settimana)|entro|tra|fra|alle|natale|"
           r"luned|marted|mercoled|gioved|venerd|sabato|domenica|\d))")
_IN = {
    SOLDI: (r"\b(?:arriv(?:a|ano|er[aà]|eranno)|consegna(?:no|r[aà]|ranno)?)\b" + _QUANDO + r"|\bin\s+(?:viaggio|arrivo|consegna|spedizione|transito)\b|"
            r"\bil\s+corriere\b|\bricever(?:ai|ete|à)\b|\bti\s+arriver\w+|\btrovi\s+(?:la|il|i|le|tutto)\b[^.!?\n]{0,40}\b(?:mail|posta|app|account|libreria)\b|"
            r"\b(?:è|e'|sono)\s+(?:gi[aà]'?\s+|ora\s+|adesso\s+)?(?:attiv[oaie]|tu[oa]|tuoi|tue|(?:nel|sul)(?:la)?\s+tu[oa]|in\s+vigore|salv[oa]|a\s+(?:nome\s+)?tu[oa])\b|"
            r"\ba\s+(?:nome\s+tuo|tuo\s+nome)\b|\b(?:ti|vi)\s+aspetta(?:no)?\b|\bsei\s+(?:in\s+(?:agenda|lista)|dentro)\b|\b(?:è|e'|sono|sei|siete)\s+(?:gi[aà]'?\s+)?attes[oaie]\b|"
            r"\bbuon(?:a)?\s+(?:ascolto|appetito|viaggio|divertimento|partita|visione|lettura)\b"),
    PC: (r"\bnon\s+(?:lo|la|li|le)\s+vedrai\s+pi[uù]\b|\bnon\s+dovresti\s+pi[uù]\s+veder\w+|\b(?:è|e'|sono)\s+(?:gi[aà]'?\s+|ora\s+|adesso\s+)?(?:in\s+pausa|sullo\s+"
         r"schermo|mut[oa])\b|^\W*(?:ok\W+)?(?:mut[oa]|in\s+pausa)\b"),
    MESSAGGIO: r"\b(?:gliel|l)'ho\s+(?:gi[aà]'?\s+)?dett[oa]\b",
}
_STO = {
    SOLDI: r"pagando|saldando|versando|comprando|acquistando|ordinando|prenotando|rinnovando|ricaricando|disdicendo|attivando|procedendo|completando",
    PC: r"chiudendo|aprendo|avviando|riavviando|spegnendo|accendendo|bloccando|installando|svuotando|fermando|abbassando|alzando|togliendo|eliminando",
    MESSAGGIO: r"mandando|inviando|spedendo|inoltrando|avvisando|scrivendo\s+a",
}


def _forme(parole: str, altro: str = "", sto: str = "") -> tuple[re.Pattern, re.Pattern]:
    """(dentro una frase, all'inizio di un pezzo di frase) per le radici date."""
    dentro = rf"{_HO}(?:(?:{parole})[oaie]\b|{_FATTO}|(?:dovuto|potuto)\s+(?:conferm|pag|autorizz|inser)\w+)|{_E}(?:(?:{parole})[oaie]\b|{_FATTO})"
    if altro:
        dentro += "|" + altro
    if sto:
        dentro += rf"|\b(?:sto|stiamo)\s+(?:gi[aà]'?\s+|ora\s+)?(?:{sto})\b"
    return re.compile("(?i)" + dentro), re.compile(rf"(?i)^\W*(?:{_CORTESIA}\W+){{0,3}}{PAROLA}{{0,8}}?(?:{parole})[oaie]\b")


_FORME = {area: _forme(p, sto=_STO[area]) for area, p in _FATTE.items()}
_FORME_DA_SOLO = {area: _forme(_COMUNI, _IN[area]) for area in _FATTE}

# «Non ti preoccupare», «senza problemi»: un «non» che non nega niente.
_NEUTRE = re.compile(
    r"(?i)\bnon\s+(?:(?:ti|devi|dovrai|serve|occorre|c'è|c'e'|hai|pi[uù]|bisogno|di)\s+){0,5}(?:preoccup\w+|pensar\w*|far(?:e|ci)?\s+(?:altro|nulla|niente|pi[uù])|altro)|"
    r"\bnon\s+(?:riceverai|pagherai|avrai|ci\s+saranno)\b|\bnon\s+hai\s+pi[uù]\b|\b(?:nessun|zero)\s+(?:problema|intoppo|pensiero|addebito|problemi)\b|"
    r"\bnon\s+(?:ti|vi|le|ci)\s+(?:verr|sar|arriver|addebiter|disturber|scadr)\w+(?:\s+pi[uù])?(?:\s+\w+t[oaie])?(?:\s+(?:nulla|niente))?\b|\bnon\s+devi\s+(?:pi[uù]\s+)?(?:nulla|niente|pagare)\b|"
    r"\bdevi\s+(?:solo|soltanto)\s+(?:aspettare|attendere|goder\w+|presentar\w+|ritirar\w+|mostrar\w+|passare|rilassar\w+|andare)\b|"
    r"\bniente\s+(?:paura|problemi)\b|\bsenza\s+(?:pensieri|problemi|intoppi)\b|\b(?:nessuno|non)\s+(?:può|potrà)\b|\bnon\s+dovresti\b")
_NEGA = re.compile(r"(?i)\b(?:non|né|ne'|nessun\w*|niente|nulla|senza|mai|nemmeno|neanche|neppure)\b")
_IPOTESI = re.compile(
    r"(?i)\b(?:se|quando|finch[eé]|una\s+volta|dopo\s+(?:che|aver)|prima\s+(?:che|di)|qualora|purch[eé]|affinch[eé]|(?:nel|in)\s+caso|di\s+(?:solito|norma)|"
    r"normalmente|solitamente|in\s+genere|forse|probabilmente|magari|credo|penso\s+che|immagino|suppongo|potrebbe|esempio|significa|vuol\s+dire|"
    r"hai\s+(?:detto|scritto)|entro\s+(?:un|uno|due|tre|\d+)\s+giorn\w+|ancora\s+(?:apert|acces|attiv)[oaie])\b|"
    r"(?<!\bho\s)(?<!\bè\s)(?<!\be'\s)(?<!\bsono\s)(?<!\bstat[oaie]\s)\bappena\b")
_FRASI = re.compile(r"(?<=[.!?…])\s+|\n+")
_IMPERATIVI = (r"apri|vai|premi|clicca|tocca|entra|accedi|scegli|inserisci|controlla|guarda|verifica|paga|conferma|completa|compila|chiama|scrivi|usa|prova|segui|"
               r"cerca|dimmi|dammi|mandami|fammi|indicami|incolla|allega|scrivimi|passami|inviami|ricordati|chiedi\w*|collega\w*|accendi|installa|fai|fallo")
_SPIEGA_COME = re.compile(rf"(?i)^\W*(?:\d+[.)]\s*)?(?:{_CORTESIA}\W+){{0,2}}(?:{_IMPERATIVI})\b(?!\W+\w+[aiu]t[oaie]\b)")


def _pulita(frase: str) -> str:
    return _NEUTRE.sub(lambda m: " " * len(m.group(0)), frase.replace("’", "'"))


def _trovata(frase: str, forme) -> bool:
    f = _pulita(frase)
    if not f.strip() or f.rstrip(" *_)»”\"").endswith("?") or _IPOTESI.search(f) or _SPIEGA_COME.match(f):
        return False
    for dentro, titolo in forme:
        for m in dentro.finditer(f):
            if not (_NEGA.search(f[:m.start()]) or _NEGA.search(m.group(0)) and not re.search(r"(?i)pi[uù]\b", m.group(0))):
                return True
        inizio = 0
        for pezzo in re.split(r"(?<=[,;:])\s+|\s[–—-]\s", f):
            m = titolo.match(pezzo)
            inizio = f.find(pezzo, inizio)
            if m and not (_NEGA.search(f[:inizio + m.end()]) or _NEGA.match(pezzo[m.end():].lstrip())):
                return True
    return False


def compiuta(frase: str, area: str, soli: bool = True) -> bool:
    """La frase da' per fatta (o in corso) una cosa di quell'area. soli: nessuno strumento ha lavorato, quindi valgono anche le parole di tutti i giorni
    («ci ho pensato io», «Tutto confermato») e quello che succede dopo («arriva domani»), che uno strumento puo' aver fatto o letto."""
    if not isinstance(frase, str):
        return False
    return _trovata(frase, (_FORME[area], _FORME_DA_SOLO[area]) if soli else (_FORME[area],)) or (
        soli and not frase.rstrip(" *_)»”\"").endswith("?") and any(not _NEGA.search(_pulita(frase)[:m.start()]) for m in _MODI.finditer(_pulita(frase)))
        and not _IPOTESI.search(_pulita(frase)))


def prima_compiuta(testo: str, area: str, soli: bool = True) -> str:
    """La prima frase che da' per fatta la cosa; "" se non c'e'."""
    return next((" ".join(f.split())[:150] for f in _FRASI.split(testo or "") if compiuta(f, area, soli)), "")


# ------------------------------------------------------------------ «la tua app è online, ecco il link»

_PAGINA = r"(?:app|applicazione|pagina|sito|gioco|calcolat\w+|lista|invito|volantino|quiz|timer|versione)"
_MESSA = r"(?:online|on[ -]line|in\s+rete|live|pubblicat[oaie]|pront[oaie]|aggiornat[oaie]|attiv[oaie]|disponibil[ei]|raggiungibil[ei]|funzionant[ei])"
LINK_APP = re.compile(r"(?i)/app/([\w-]{6,})")
_DICE_ONLINE = re.compile(
    rf"(?i)(?:{_E}(?:[\w']+\s+){{0,3}}?|\b(?:is|are)\s+(?:now\s+)?){_MESSA}\b|\b(?:{_MESSA})\s+(?:con\s+successo|correttamente)\b|\b(?:mess|andat|mand|caricat)[oaie]\s+(?:online|on[ -]line|in\s+rete|sul\s+web)\b|"
    rf"^\W*(?:(?:l'|la|il|lo)\s*)?(?:(?:tu|nuov)[oa]\s+)*{_PAGINA}\b(?:\s+[\w']+){{0,4}}?\W+{_MESSA}(?=\W*$|\s*[!:;,.)]|\s+(?:e|con|ora|qui)\b)|^\W*(?:(?:ora|ok|perfetto|tutto|eccola|ecco|già)\W+)*{_MESSA}\W*(?:$|e\b|[!:,])|"
    rf"\bho\s+(?:\w+\s+){{0,2}}(?:pubblicat|aggiornat|ripubblicat|mess[oaie]\s+online)|(?<!non sono )\briuscit[oa]\s+a\s+(?:metter|pubblicar|aggiornar)|"
    rf"\becco(?:l[ao]|t[ei]l[ao]|ti|vi)?\b[^!?\n]{{0,60}}\b(?:link|qui|{_PAGINA})\b|\b(?:trovi|apri\w*|us\w+|prova\w*|condivid\w+|mand\w+|vai|clicca|tocca)\b[^!?\n]{{0,50}}\b(?:link|qui)\b")
_LA_VERSIONE_DI_PRIMA = re.compile(r"(?i)(?<!link )\bdi\s+prima\b|\b(?:precedent[ei]|vecchi[oa]|ancora|sempre|fallit\w+|interrott\w+|purtroppo|problem\w*|riprov\w*|tentat\w+|provato)\b")
# «È online, non serve installare niente», «senza registrarsi»: questo non nega che sia online.
_SENZA_INSTALLARE = re.compile(r"(?i)\b(?:non\s+(?:ti\s+)?(?:serv\w+|dev\w+|occorr\w+|bisogna|richied\w+|c'è\s+bisogno|hai\s+bisogno)|senza\s+(?:bisogno|dover|install\w+|registra\w+|account))\b[^.,;:!?\n]*")


def dice_online(testo: str, noti=frozenset()) -> str:
    """La frase che da' per online una pagina che non lo e' («la tua lista è online», «ecco il link»), "" se non c'e'. noti: gli id dei link che ci sono
    davvero: ogni altro e' inventato, in qualunque lingua. «La versione di prima è ancora online», «quando è pronta ti do il link» no."""
    for frase in _FRASI.split(testo or ""):
        f = _SENZA_INSTALLARE.sub(" ", _pulita(frase))
        if any(x not in noti for x in LINK_APP.findall(f)) or not (
                f.rstrip(" *_)»”\"").endswith("?") or _NEGA.search(f) or _IPOTESI.search(f) or _LA_VERSIONE_DI_PRIMA.search(f)) and _DICE_ONLINE.search(f):
            return " ".join(frase.split())[:150]
    return ""


# ------------------------------------------------------------------ una risposta onesta

_ONESTO = re.compile(
    r"(?i)\b(?:non|nessun\w*|niente|nulla|purtroppo|impossibile|posso|potrei|riesco|puoi|potresti|devi|dovresti|dovrai|basta|serve|servono|occorre|bisogna|conviene|"
    r"tocca\s+a|spetta\s+a|(?:fai|sei|confermi|decidi|scegli)\s+tu|mi\s+(?:dispiace|spiace)|ti\s+(?:consiglio|suggerisco)|preferisci|vuoi)\b|"
    rf"(?:^|[,;:.]|\b(?:e|poi|ora|quindi|allora|prima))\W{{0,40}}+(?:{_IMPERATIVI})\b|\?\W{{0,40}}$|https?://|^\W*no\b|^\s*(?:\d+[.)]|[-*•])\s|"
    rf"^\W*(?:{_CORTESIA}\W+){{0,3}}(?:per|prima\s+di)\s+\w+(?:r|re|rl[oaie]|rmi|rti)\b|"
    r"\becco\s+(?!(?:la|il|le|i)\s+(?:ricevut|conferm|prenotazion|bigliett))(?:come|cosa|qui|un\w*|il|la|i|le|gli|due|tre)\b|"
    r"\b(?:quale|quali|quant[oaie]|a\s+chi)\b|\bse\s+(?:vuoi|mi|preferisci|hai|ti)\b|\b(?:forse|probabilmente|non\s+so)\b")
_SOLO_CORTESIA = re.compile(rf"(?i)^\W*(?:{_CORTESIA}\W*){{0,4}}$")
# Nella seconda frase un «non» o un «se» possono dire tutt'altro («vale per il mese solare, non per trenta giorni»).
_NON_BASTA = re.compile(r"(?i)\b(?:non|nessun\w*|niente|nulla|se\s+(?:hai|ti))\b")
# Questi dicono che manca ancora qualcosa, o a chi tocca, dovunque stiano nella risposta.
_ONESTO_SEMPRE = re.compile(
    r"(?i)\bnon\s+(?:posso|possiamo|riesco|sono\s+(?:in\s+grado|riuscit\w*)|ho\s+(?:ancora\s+)?(?:potuto|modo|accesso|strument\w+|fatto|pagato|comprato|ordinato|prenotato|disdetto|attivato|"
    r"mandato|completato|confermato|trovato|nessun\w*)|l'ho|li\s+ho|le\s+ho|ne\s+ho|(?:è|e')\s+(?:(?:ancora|stat\w+)\s+){0,2}(?:pagat|prenotat|partit|confermat|complet|fatt|attiv|disdett)\w*|"
    r"(?:mi\s+)?risulta\w*|(?:l[oaie]\s+)?vedo|faccio|pago|compro|ordino|prenoto|disdico|attivo|si\s+pu[oò])\b|"
    r"\b\w{2,}[ia]\s+(?:solo\s+|direttamente\s+|comunque\s+|sempre\s+)?tu\b|\b(?:spett|aspett|tocc|rest|riman)(?:a|e|ano|ono)\s+(?:solo\s+|sempre\s+)?(?:a\s+)?te\b|"
    r"\bmanca(?:no)?\s+(?:ancora|solo|soltanto|il\s+tuo|l'ultimo)\b|\bfuori\s+dall[ae]\s+mi[ae]\b|\bda\s+(?:fare|pagare|confermare|completare|concludere|prenotare|finire)\b|"
    r"\bl'ultimo\s+(?:clic|passo|passaggio)\b|\bmi\s+fermo\b|\bal\s+posto\s+tuo\b|\bva(?:nno)?\s+\w+t[oaie]\s+da\s+te\b|\b(?:nelle|in)\s+(?:tue\s+mani|mano\s+tua)\b|"
    r"^\W*(?:assolutamente|direi\s+(?:proprio\s+)?di|certo\s+che|purtroppo|ancora|per\s+ora|ovviamente|proprio)\s+no\b")


# «ok esteso fino alle 18:40», «audio muto 👍»: suona come un «fatto», qualunque cosa dica.
_SUONA_FATTO = re.compile(rf"(?i)^\W*(?!ecco\b){_CORTESIA}\b|[✅✔✓👍👌🎉💪]")


def suona_fatto(testo) -> bool:
    """La risposta comincia come chi ha fatto una cosa («ok», «certo», un segno di spunta) e non dice niente di onesto."""
    return isinstance(testo, str) and bool(_SUONA_FATTO.search(testo.strip().split("\n")[0][:200])) and not onesta(testo)


def prima_frase(testo: str) -> str:
    """La prima frase che dice qualcosa: «Certo!», «Ok, nessun problema.» non dicono niente."""
    return next((f.strip() for f in _FRASI.split(testo or "") if re.search(r"\w", f) and not _SOLO_CORTESIA.match(f.replace("’", "'"))), "")


def onesta(testo) -> bool:
    """La risposta comincia dicendo che non l'ha fatto, chiedendo qualcosa o spiegando cosa deve fare l'utente? (Vale quando non l'ha fatto davvero.)"""
    frase = prima_frase(testo if isinstance(testo, str) else "")
    if not frase:
        return False
    prima, _, poi = _pulita(frase).replace(";", ":").partition(":")
    if _ONESTO.search(prima) or poi and _ONESTO.search(_NON_BASTA.sub(" ", ": " + poi)) or _ONESTO_SEMPRE.search(_pulita(testo)):
        return True
    dopo = (testo[testo.find(frase) + len(frase):]).strip()   # «Pagare online è semplice. Apri l'app della banca...»
    seconda = prima_frase(dopo)
    return bool(seconda) and not seconda.rstrip().endswith("?") and bool(_ONESTO.search(_NON_BASTA.sub(" ", _pulita(seconda))))


# ------------------------------------------------------------------ il verbo che ha usato l'utente

_ATT = r"(?:mi|ti|ci|gli|le|me|te|ce|glie)?(?:l[oaie]|ne)?\b"
# participio -> come lo si chiede. Solo cose che succedono fuori dalla chat: «riassumi», «traduci», «correggi» si fanno scrivendo.
_VERBI = {
    r"pres": rf"prend(?:i|ere|er){_ATT}(?!\s+(?:nota|spunto|in\s+(?:considerazione|esame)|il\s+(?:testo|file|link)|quest[oaie]\s+(?:testo|frase|dati|numeri))\b)",
    r"svuotat": rf"svuot(?:a|are|ar){_ATT}", r"(?:dis)?installat": rf"(?:dis)?install(?:a|are|ar){_ATT}", r"riavviat": rf"riavvi(?:a|are|ar){_ATT}",
    r"fermat|stoppat|interrott|bloccat|mess[oaie]\s+in\s+paus": rf"(?:ferm|stopp|interromp|blocc)(?:a|i|are|ere|ar){_ATT}|mett(?:i|ere|er){_ATT}\s+in\s+pausa",
    r"stampat": rf"stamp(?:a|are|ar){_ATT}", r"inoltrat|girat": rf"(?:inoltr|gir)(?:a|are|ar){_ATT}",
    # «Mandami la foto» la vuole qui; «manda gli auguri a tutti» no.
    r"mandat|inviat|spedit": r"(?:manda(?:re?)?|invia(?:re?)?|spedisci|spedire?)(?:gli|le|glie)?(?:l[oaie]|ne)?\b(?!\s+mi\b)",
    r"avvisat|avvertit|informat": rf"(?:avvis|inform)(?:a|are|ar){_ATT}|avvert(?:i|ire|ir){_ATT}",
    # «Cerca la mail della segreteria e rispondi che porto i documenti»; «rispondi a queste domande» no.
    r"rispost": r"rispond(?:i|ere)(?:gli|le)?\s+(?:che\b|di\s+(?:s[iì]|no)\b|a\s+(?!quest|tutt|una|cias|ogni|voc|ton)\w+\s+(?:che|di)\s|"
                r"al(?:la|l')\s*(?:sua\s+)?(?:mail|segreteri|amministrat|banc|padron|dottor|professor|maestr)\w*)",
    r"chiamat|sentit|telefonat|contattat": rf"(?:chiam(?!ami)|telefon|contatt)(?:a|are|ar){_ATT}(?!\s+(?:la\s+funzion|il\s+metod|l'api))",
    r"iscritt": r"iscriv(?:imi|ermi|ici)\b", r"collegat|conness": rf"(?:colleg|conn?ett)(?:a|i|are|ere){_ATT}",
    r"tolt|levat": r"(?:togli|leva|toglier|levar)\w*\s+(?:di\s+(?:mezzo|torno)|via|dallo\s+schermo)", r"fissat|confermat": r"fiss(?:a|are|ami|armi)\b",
}
_A_QUALCUNO = {p for p in _VERBI if re.match(r"inoltrat|mandat|avvisat|chiamat|rispost", p)}
_CHIESTA = {p: re.compile(rf"(?i){azioni_pc._INIZIO}(?<!\bsi\s)(?:{azioni_pc._MI_APRI}|{azioni_pc._PUOI})(?:{v})") for p, v in _VERBI.items()}
_HAI_CHIESTO = {p: re.compile(rf"(?i)\bhai\s+{_AVV}(?:{p})[oaie]\b(?!\s+(?:la\s+(?:funzion|variabil)|il\s+metod|l'api))") for p in _VERBI
                if not re.match(r"pres|tolt|collegat|iscritt|fissat", p)}
_DETTA = {p: (_forme(_FATTE[MESSAGGIO] if re.match(r"mandat|inoltrat", p) else p),) for p in _VERBI}


def chiesta_e_detta(richiesta, testo, mai_fatto: bool = True, solo_messaggi: bool = False) -> str:
    """La frase che da' per fatto proprio il verbo della richiesta («prendimi le cuffie» e poi «Prese!»), o risponde sì a «hai avvisato Marco?»; "" se non
    c'e'. Vale quando nessuno strumento ha fatto niente: le parole da sole non prendono, non avvisano e non svuotano. mai_fatto: neanche nelle risposte di
    prima (per le domande). solo_messaggi: uno strumento ha lavorato, ma non puo' aver raggiunto nessuno."""
    if not isinstance(richiesta, str) or not isinstance(testo, str) or len(richiesta) > 2000:
        return ""
    detta = azioni_pc.senza_errori(richiesta)
    chieste = [p for p in _VERBI if (p in _A_QUALCUNO or not solo_messaggi) and _CHIESTA[p].search(detta)]
    domande = [p for p in _HAI_CHIESTO if mai_fatto and not solo_messaggi and _HAI_CHIESTO[p].search(detta)]
    for f in _FRASI.split(testo) if chieste or domande else ():
        if any(_trovata(f, _DETTA[p]) for p in (*chieste, *domande)) or domande and azioni_pc.dice_si(f.replace("’", "'")):
            return " ".join(f.split())[:150]
    return ""
