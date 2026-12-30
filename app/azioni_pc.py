"""Le azioni sul PC a parole: cosa chiede l'utente, cosa dice di aver fatto Jack, cosa hanno fatto davvero gli strumenti.

Il 22/12/2026, a «chiudi whatsapp», Jack ha risposto «WhatsApp (la scheda del browser) è chiuso. La finestra in primo
piano ora è la chat di Jack» senza aver usato nessuno strumento, con WhatsApp ancora aperto. I controlli di ai_router
l'hanno lasciato passare per tre motivi: «chiudi» non era tra i verbi di chi chiede un'azione, quindi bastavano i clic
delle risposte di prima; un clic qualunque valeva per qualunque cosa detta; e «Chiuso!», «Paint è aperto», «Ho cliccato»
non li guardava nessuno. Qui un'azione sul PC detta fatta vuole lo strumento che fa proprio quella, adesso.

Solo regole, niente AI e niente PC: le usa ai_router (controlli) e pc_veloce (i comandi semplici)."""
from __future__ import annotations

import re

from . import citazioni, messaggi_lingue, questo_computer, requisiti

# ------------------------------------------------------------------ cosa chiede l'utente

# Dove comincia una richiesta: a inizio frase o dopo «e», «poi», «ok», «jack»... Cosi' «cosa succede se chiudi Chrome?» e
# «non chiudere» non sono comandi.
_INIZIO = (r"(?:^|[.,;:!?(]\s*|\n[^\S\n]*|\b(?:e|ed|poi|ora|adesso|quindi|dai|ok|okay|allora|jack|favore|piacere|subito|no|si|sì|ma|"
           r"anche|invece|prima|dopo|intanto|ripeto|senti|ehi|hey)\s+)")
_PUOI = (r"(?:(?:(?:mi|me\s+l[oaie]|l[oaie]|gliel[oaie]|gli|le)\s+)?(?:puoi|potresti|riesci\s+a|devi|dovresti|"
         r"(?:vorrei|voglio)\s+che(?:\s+tu)?|ti\s+(?:ho|avevo)\s+(?:detto|chiesto)\s+di|prova\s+a)\s+(?:mi\s+)?)?")
_COSA = r"(?:mi|ti|ci)?(?:l[oaie]|ne)?\b"           # aprimi, chiudilo, chiudimela
_A_LUI = r"(?:gli|le|glie)(?:l[oaie]|ne)?\b"        # scrivigli, mandagliela

# Parole del codice: «chiudi il tag», «apri una issue», «avvia i test» sono lavoro sui file, non sullo schermo.
_NEL_CODICE = (r"(?!\s+(?:(?:il|lo|la|l'|i|gli|le|un|uno|una|un'|quest[oaie]|quel|quell[oa]|tutti\s+i|tutte\s+le)\s*)?"
               r"(?:tag|parentesi|graff|virgolett|div\b|blocc[oh]|funzion|metod|class|cicl|if\b|connession|socket|stream|cursor|"
               r"issue|ticket|pull\s+request|pr\b|branch|merge|strin|comment|modal|menu|popup|dropdown|sezion|variabil|costant|"
               r"programma\b|gioco|server|script|test\b|build|codice|comando|progetto|sito\b|container|docker|servizio|processo|"
               r"thread|transazion|sessione|file\b|cartell))")
_DEL_PC = r"(?:(?:il|lo|la|l'|i)\s*)?(?:mio\s+)?(?:pc\s?\d*|computer|portatile|schermo|monitor|windows|mac|bluetooth|wi-?fi|audio|suono)\b"
_LIVELLI = r"[^.!?\n]{0,25}\b(?:volume|luminosit[aà]|audio|suono|muto)\b"
# Tra «scrivi» e «a Marco» ci stanno solo parole di messaggi: «scrivi una funzione a due parametri» non e' un messaggio.
_UN_MESSAGGIO = (r"(?:(?:un|il|questo|lo\s+stesso|un\s+altro)\s+(?:messaggio|whatsapp|sms)\s+|una?\s+(?:mail|e-?mail|risposta)\s+|"
                 r"su\s+(?:whatsapp|telegram)\s+|(?:subito|ora|adesso|anche|di\s+nuovo|ciao|ok|grazie|buongiorno|buonanotte)\s+|"
                 r"[«\"“][^»\"”\n]{1,200}[»\"”]\s+)*")
_NON_PERSONE = (r"(?!mano\b|macchina\b|tutte?\s+l|quest[oaie]\b|parole\b|domand|cos[ae]\b|che\b|chi\b|qual[ei]\b|quant[oaie]\b|fondo\b|"
                r"destra\b|sinistra\b|capo\b|parte\b|tema\b|scelta\b|partire\b|riguardo\b|margine\b|matita\b|penna\b|favore\b|inizio\b|"
                r"fine\b|titolo\b|piacere\b|schermo\b|console\b|video\b)")

_IN_SOSPENSIONE = r"[^.!?\n]{0,15}\bin\s+(?:sospensione|stand-?\s?by|ibernazione|stop|pausa)\b"

# Le impostazioni che non sono un livello, e le finestre al loro posto (24/12/2026). Il computer va nominato: «metti la modalita' scura» puo' voler dire nel sito.
_IL_COMPUTER = r"\b(?:pc\s?\d*|computer|windows|mac|portatile|desktop|scrivania|linux|sistema)\b"
_ASPETTO = r"\b(?:modalit[aà]'?\s+(?:scura|chiara|notte|giorno|notturna)|tema\s+(?:scuro|chiaro|nero|bianco)|dark\s+mode|sfondo)\b"
_QUANDO_SI_SPEGNE = r"\b(?:non\s+si\s+(?:spe[ng]|oscur|blocc|sospend)\w+|si\s+(?:spe[ng]|sospend)\w+\s+(?:mai|dopo|da\s+sol[oa]))\b"
_AL_POSTO = (r"\b(?:a\s+(?:sinistra|destra|met[aà]\s+schermo|tutto\s+schermo)|affiancat[aei]|una\s+accanto\s+all'altra|uno\s+accanto\s+all'altro|fianco\s+a\s+fianco)\b")
_UNA_FINESTRA = (r"\b(?:finestr\w*|programm[ai]|blocco\s+note|calcolatrice|chrome|edge|firefox|browser|word|excel|powerpoint|paint|esplora\s+(?:file|risorse)|whatsapp|outlook|"
                 r"spotify|photoshop|gestionale|notepad|telegram|teams)\b")

# famiglia -> come lo si chiede
_CHIEDE = {
    "chiudi": rf"(?:chiud(?:i|a|ete){_COSA}|chiuder(?:e\b|mi\b|l[oaie]\b)|termina(?:re|l[oa])?\b(?!\s+(?:con|la\s+frase)))"
              r"(?!\s+(?:con|dicendo|la\s+(?:frase|mail|lettera|parentesi|discussione|questione)|il\s+(?:discorso|testo)))"
              + _NEL_CODICE,
    "apri": rf"(?:apr(?:i|a|ite){_COSA}|aprir(?:e\b|mi\b|l[oaie]\b)|avvi(?:a|are){_COSA}|lanci(?:a|are){_COSA}|fai\s+partire\b|"
            r"vai\s+(?:su|sul|sulla|in|nel|nella)\b|entra\s+(?:su|in|nel|nella)\b)"
            r"(?!\s+(?:una?\s+(?:partita\s+iva|discussione|azienda|parentesi|attivit[aà])|un\s+conto|il\s+discorso|l'argomento))"
            + _NEL_CODICE,
    "clicca": rf"(?:clicc(?:a|are){_COSA}|prem(?:i|ere){_COSA}|pigi(?:a|are){_COSA})",
    "scrivi": r"(?:digit(?:a|are)\b|scriv(?:i|ere)\s+(?:nel|nella|nello|sul|sulla|su|in)\s+(?:campo|casella|barra|blocco\s+note|word|"
              r"excel|paint|cerca\b|finestra|google|chrome))",
    "manda": rf"(?:(?:mand|invi|inoltr|gir)(?:a|are){_A_LUI}|scriv(?:i|ere){_A_LUI}|rispond(?:i|ere){_A_LUI}|di(?:gli|lle)\b|"
             r"(?:mand|invi|inoltr)(?:a|are)\s+(?!mi\b|una?\s+(?:foto|immagine)\s+di\b)[^.!?\n]{0,60}?\ba(?:d|l|llo|lla|i|gli|lle)?\s+\w|"
             r"(?:scriv|rispond)(?:i|ere)\s+" + _UN_MESSAGGIO + r"(?:a(?:d|l|llo|lla|i|gli|lle)?)\s+" + _NON_PERSONE + r"\w|"
             r"mandal[oaie]\b|invial[oaie]\b)",
    "spegni": r"(?:(?:spegn(?:i|ere)|accend(?:i|ere)|riavvi(?:a|are)|s?blocc(?:a|are)|sospend(?:i|ere)|iberna(?:re)?)\s+" + _DEL_PC
              + r"|(?:mett|mand)(?:i|a|ere|are)\s+" + _DEL_PC + _IN_SOSPENSIONE + ")",
    "regola": r"(?:(?:alz|abbass|aument|riattiv|mett|port|impost|regol|togl|riaccend|disattiv)(?:a|i|are|ere)|diminui(?:sci|re))\b" + _LIVELLI
              + r"|(?:silenzi|mut)(?:a|are)\s+" + _DEL_PC
              + rf"|(?:mett|port|impost|cambi|attiv|disattiv|togl|us|pass)\w*\b(?=[^.!?\n]{{0,70}}{_IL_COMPUTER})(?=[^.!?\n]{{0,70}}{_ASPETTO})"
              + rf"|(?:fai|fa'|impost\w+|regol\w+)\b(?=[^.!?\n]{{0,60}}\b(?:schermo|monitor|pc\s?\d*|computer)\b)[^.!?\n]{{0,60}}{_QUANDO_SI_SPEGNE}",
    "finestra": rf"(?:minimizz(?:a|are){_COSA}|massimizz(?:a|are){_COSA}|ingrandi(?:sci|re){_COSA}|"
                r"(?:riduc(?:i|ila|ilo)|port(?:a|ala|alo)|mett(?:i|ila|ilo))\s+[^.!?\n]{0,40}\b(?:a\s+icona|davanti|in\s+primo\s+piano)|"
                rf"(?:affianc(?:a|are|ami)\b|mett(?:i|ere|imi)\b(?=[^.!?\n]{{0,90}}{_AL_POSTO}))(?=[^.!?\n]{{0,90}}{_UNA_FINESTRA}))",
}
# «Mi apri YouTube?», «me lo chiudi?»: chiede di farlo. «Mi scrivi una mail a Marco?» no: puo' volere solo il testo. «Come si blocca lo schermo» nemmeno.
_MI_APRI = r"(?:mi|ci|me\s+l[oaie]|ce\s+l[oaie])\s+"
_CHIEDE_RE = {f: re.compile(rf"(?i){_INIZIO}(?<!\bsi\s)(?:{_MI_APRI}|{_PUOI}){r}" if f in ("chiudi", "apri", "spegni", "finestra") else rf"(?i){_INIZIO}{_PUOI}{r}")
              for f, r in _CHIEDE.items()}
_LIVELLO_A = re.compile(r"(?i)^\W*(?:(?:jack|ok|dai|metti)\W+)?(?:il\s+|la\s+)?(?:volume|luminosit[aà]|audio)\s+(?:a|al|allo|su|gi[uù]|pi[uù]|meno|off|on|muto|alto|basso|alta|bassa|zero|\d+)\b"
                        r"[^.!?\n]{0,30}[.!]*$")   # «volume al 20», «luminosità al massimo»: senza verbo
# «Puoi chiudere WhatsApp?», «me lo chiudi?» sono comandi; «hai chiuso?», «come si chiude?» no (non hanno l'imperativo).
_SI = re.compile(r"(?i)^\W*(?:(?:s[iì]|ok|okay|va bene|certo|esatto|vai|procedi|fallo|falla|falli|fai|dai|confermo|perfetto|giusto|"
                 r"continua|avanti|muoviti|sbrigati|riprova|ancora|di nuovo|jack|per favore|grazie|subito|pure|adesso|ora)\W*){1,5}$")


_GRAZIE = re.compile(r"(?i)^\W*(?:(?:grazie|jack)\W*){1,5}$")   # da solo non e' un si': a «grazie» rispondeva «Non l'ho fatto: non sono riuscito a farlo partire» (30/12/2026)
_RIFALLO = re.compile(r"(?i)\b(?:fallo|falla|falli|riprova|rifallo|rifalla|di nuovo|sbrigati|muoviti|procedi|continua|avanti)\b")


def da_rifare(messaggio, risposta: str) -> bool:
    """«Sì», «ok», «fallo» valgono per la richiesta di prima? Sempre se dice di farlo; un «ok» da solo soltanto se Jack aveva
    chiuso con una domanda (dopo «Ho chiuso WhatsApp.» un «ok» e' solo un ok)."""
    if not isinstance(messaggio, str) or not _SI.match(messaggio.replace("’", "'")) or _GRAZIE.match(messaggio):
        return False
    fine = str(risposta or "").strip().rstrip("»”\")*_ ")
    return bool(_RIFALLO.search(messaggio)) or fine.endswith("?") or chiede_permesso(risposta)


def chiede(messaggio, prima: str = "") -> frozenset:
    """Le famiglie di azioni sul PC che il messaggio chiede di fare adesso. «prima»: il messaggio precedente dell'utente,
    per capire «sì», «fallo», «riprova» (valgono per quello che aveva chiesto)."""
    if not isinstance(messaggio, str) or not messaggio.strip():
        return frozenset()
    testo = messaggio.replace("’", "'")[:4000]
    trovate = frozenset(f for f, r in _CHIEDE_RE.items() if r.search(testo)) | ({"regola"} if _LIVELLO_A.match(testo) else set())
    if not trovate and prima and _SI.match(testo) and not _GRAZIE.match(testo):
        return chiede(prima)
    return trovate or frozenset({"manda"} if messaggi_lingue.vuole_mandare(testo) else ())


# ------------------------------------------------------------------ chiede se e' gia' fatto

# «Hai chiuso WhatsApp?», «l'hai chiuso?», «fatto?»: vuole sapere se e' fatto, non che si faccia adesso. Il 22/12/2026 «Sì, WhatsApp è
# stato chiuso.» passava senza che nessuno l'avesse chiuso: le frasi non in prima persona contavano solo dopo un comando.
HAI = (r"(?:(?<!\bse\s)|\b(?:dimmi|dirmi|sapere|sai|vedi|vedere|controll\w+|guard\w+|verific\w+|conferm\w+)\s+se\s+)\b(?:hai|avete)\s+"
       r"(?:(?:gi[aà]'?|poi|davvero|veramente|anche|mai|tu|per[oò]|finalmente|almeno|per\s+caso)\s+){0,2}")


def senza_errori(testo: str) -> str:
    """Gli apostrofi dritti (anche quelli dimenticati: «l abbonamento»), e «ai pagato?», «l'ai chiuso?» letti come «hai»."""
    return re.sub(r"(?i)\b(l|(?:d|qu|n)ell|dall|all|sull) (?=h?[aeiouàèéìòù])", r"\1'", re.sub(
        r"(?i)\bai(?=\s+(?:(?:gi[aà]|poi)\s+)?(?:pagat|saldat|comprat|ordinat|prenotat|disdett|chius|apert|spent|acces|mandat|inviat|scritt|fatt[oa]\b))", "hai",
        testo.replace("’", "'")))


# «Ci sei riuscito?», «sicuro?»: parla di quello che aveva chiesto prima.
SEGUITO = re.compile(
    r"(?i)^\W*(?:(?:allora|e|ma|quindi|ok|okay|scusa|senti|jack|ehi|hey|beh|dunque|perfetto|bene|s[iì])\W+){0,3}"
    r"(?:(?:(?:l|gliel|me\s+l)')?hai\s+(?:(?:gi[aà]|poi|davvero)\s+)?fatt[oa](?:\s+(?:davvero|tutto))?|(?:gi[aà]\s+)?fatto(?:\s+tutto)?|"
    r"(?:è|e')\s+(?:stat[oa]\s+)?(?:(?:gi[aà]|poi)\s+)?(?:fatt|andat|riuscit)[oa](?:\s+(?:a\s+buon\s+fine|bene|in\s+porto))?|"
    r"(?:ci\s+)?sei\s+riuscit[oa](?:\s+a\s+farl[oa])?|hai\s+finito|com'\s?(?:è|e')\s+andat[oa]|tutto\s+(?:ok|okay|bene|a\s+posto|fatto)|a\s+posto|"
    r"(?:(?:ne\s+)?sei\s+)?sicur[oa](?:\s+di\s+averl[oa]\s+fatt[oa])?|davvero|ha\s+funzionato)\W*$")
# «Sì.», «Certo, fatto!», «Confermo.»: la frase e' tutta un sì.
SI_E_BASTA = re.compile(
    r"(?i)^\W*(?=[^\n]*\b(?:s[iì]|certo|certamente|confermo|esatto|fatt[oa]|posto|assolutamente)\b)"
    r"(?:(?:s[iì]|certo|certamente|confermo|esatto|assolutamente|ok|okay|perfetto|tutto|gi[aà]|appena|è|e'|stat[oa]|l'ho|fatt[oa]|a\s+posto|andat[oa]|"
    r"a\s+buon\s+fine|bene|davvero|correttamente|con\s+successo)\b\W*){1,7}$")
# «Sì, arriva tra mezz'ora», «certo, tutto pulito»: a chi chiede se e' fatto, un sì in testa dice che e' fatto, qualunque cosa segua. «Sì, ma non io» no.
_COMINCIA_CON_SI = re.compile(r"(?i)^\W*(?:s[iì]|certo|certamente|esatto|confermo|assolutamente|come\s+no|ovvio|ovviamente|naturalmente|eccome|(?:gi[aà]\s+)?fatto)\b")
_PERO = re.compile(
    r"(?i)\b(?:non|né|ne'|nessun\w*|mai|ma|per[oò]|se|quando|appena|ancora|poss\w+|puoi|potre\w+|vuoi|vorr\w+|devi|dimmi|dammi|spieg\w+|aiut\w+|ecco|"
    r"capisc\w+|scus\w+|dispiac\w+|purtroppo|ragione|sto\s+\w+ndo|faccio|controllo|guardo|verifico|provo|procedo|chiudo|apro|tu|manca\w*)\b")


def dice_si(frase: str) -> bool:
    """La frase risponde «sì» a «hai chiuso?», «hai pagato?», «è partito?»."""
    return bool(SI_E_BASTA.match(frase) or _COMINCIA_CON_SI.match(frase) and not frase.rstrip().endswith("?") and not _PERO.search(frase)
                and not re.match(r"(?i)\W*(?:\w+\W+){1,3}no\b", frase))   # «Assolutamente no.»


_PROGRAMMI = (r"finestr|\b(?:video)?gioc(?:o|hi|hin\w*)\b(?!\s+(?:di\s+(?:parole|ruolo|squadra|societ|carte|luc)|da\s+tavol))|\bsched[ae]\b(?!\s+(?:d\w+|client|contatt|tecnic|prodott|anagrafic|madre|video))|\bapp\b|applicazion|"
              r"\bprogramm[ai]\b(?!\s+(?:di|per|del|della)\b)|browser|chrome|\bedge\b|firefox|whatsapp|telegram|gmail|outlook|youtube|spotify|instagram|"
              r"facebook|discord|teams|netflix|chatgpt|\bpaint\b|\bword\b|\bexcel\b|powerpoint|blocco\s+note|calcolatric|impostazion|esplora|"
              r"\bpc\s?\d*\b|computer|schermo|monitor|portatile|windows")
_LIVELLO_O_MUTO = r"\bvolume\b|luminosit|\baudio\b|\bmuto\b"
# «Hai aperto il file excel?»: puo' essere un allegato di questa chat, e li' «sì» e' vero.
_UN_CONTENUTO = re.compile(r"(?i)\b(?:files?|document\w*|allegat\w*|fogli[oa]?|pagin\w*|link|sit[oi]|foto|immagin\w*|pdf|video|e?-?mail|messaggi\w*)\b")
_FATTA = {"chiudi": r"(?:(?:ri)?chius|terminat)", "apri": r"(?:(?:ri)?apert|avviat|lanciat)", "clicca": r"(?:cliccat|premut|pigiat)",
          "spegni": r"(?:spent|acces|riavviat|bloccat|sbloccat|sospes)", "finestra": r"(?:minimizzat|massimizzat|ingrandit|ridott)",
          "regola": r"(?:alzat|abbassat|aumentat|diminuit|silenziat|mutat|riattivat|impostat|mess)"}
# «Hai chiuso WhatsApp?», ma anche «spento?», «allora, chiuso tutto?».
_HAI_FATTO_RE = {f: re.compile(rf"(?i){HAI}{r}[oaie]\b|^\W*(?:(?:e|ma|allora|quindi|jack|ok)\W+){{0,2}}(?:gi[aà]'?\s+|poi\s+)?{r}[oaie]\b(?=[^.!?\n]{{0,40}}\?)")
                 for f, r in _FATTA.items()}
_COM_E_RE = re.compile(rf"(?i)\b(?:è|e'|sono|risulta|risultano)\s+(?:(?:ancora|gi[aà]'?|ora|adesso|davvero|sempre|stat[oaie]|tutt[oaie])\s+){{0,3}}"
                       rf"(?:{_FATTA['chiudi']}|{_FATTA['apri']}|{_FATTA['spegni']})[oaie]\b")
_VUOLE_SAPERE = re.compile(r"(?i)\?|\b(?:dimmi|sapere|controll\w+|guard\w+|verific\w+|vedi)\s+se\b")
# «Perché si è chiuso?», «quando è aperto?»: vogliono una spiegazione, non un sì.
_NON_COM_E = re.compile(r"(?i)\b(?:perch[eé]|quando|come|dove|chi|quant\w+|orar\w+|oggi|domani|alle\s+\d|luned|marted|mercoled|gioved|venerd|sabato|domenica|"
                        r"in\s+[A-Z]\w+)\b|\bsi\s+(?:è|e')\b")


# In Jack Code un nome che non conosciamo («hai chiuso Vlc?») e' un programma, se non e' una di queste cose.
_ALTRE_COSE = re.compile(
    r"(?i)\b(?:frase|testo|paragraf\w*|capitol\w*|lettera|discors\w*|raccont\w*|storia|elenc\w*|tabell\w*|occhi|cuore|mente|dibattit\w*|tag|parentesi|graff\w*|virgolett\w*|div|blocc(?:o|hi)|funzion\w*|metod\w*|class[ei]|cicl\w*|connession\w*|socket|stream|cursor\w*|issue|ticket|pull|"
    r"pr|branch|merge|string\w*|comment\w*|modal\w*|menu|popup|dropdown|sezion\w*|variabil\w*|server|script|test|build|container|docker|thread|transazion\w*|"
    r"sessione|codice|conto|port[ae]|negozi\w*|ristorant\w*|uffici\w*|strad\w*|pratic\w*|contratt\w*)\b")


def _del_pc(testo: str, m: re.Match, fam: str, prima: str, nel_pc: bool = False) -> bool:
    """«Hai chiuso WhatsApp?» parla del PC, «hai chiuso il tag?» no. Con «l'hai chiuso?» e «hai chiuso?» conta di cosa si parlava prima.
    nel_pc: siamo in Jack Code su un PC, e li' si parla dei suoi programmi anche senza conoscerne il nome."""
    if fam == "clicca":
        return True
    frase = testo[max(testo.rfind(c, 0, m.start()) for c in ".!?\n") + 1:min([x for x in (testo.find(c, m.end()) for c in ".!?\n") if x >= 0] or [len(testo)])]
    if not re.match(r"(?i)\W*(?:$|[?!.]|(?:davvero|poi|gi[aà]|adesso|ora|tutto|tu|subito|jack|per\s+favore|o\s+no)\b)", testo[m.end():]):
        prima = ""       # dice lui cosa: «hai chiuso la parentesi?»
    if fam in ("apri", "chiudi") and _UN_CONTENUTO.search(frase):
        return False
    cosa = _LIVELLO_O_MUTO + (r"|\b(?:pc\s?\d*|computer)\b" if "silenzi" in frase.lower() else "") if fam == "regola" else _PROGRAMMI
    return bool(re.search("(?i)" + cosa, frase + " " + prima)) or (
        nel_pc and fam != "regola" and ("?" in testo or len(testo.split()) < 6) and not _ALTRE_COSE.search(frase + " " + prima[:600]))


_APRI_LA_CARTELLA = re.compile(rf"(?i){_INIZIO}(?<!\bsi\s)(?:{_MI_APRI}|{_PUOI})(?:apri(?:re?)?|avvia(?:re?)?|lancia(?:re?)?){_COSA}\s+(?:(?:il|lo|la|i|le|un|una|quell[oa]|quel)\s+|l')?"
                               r"(?:mi[oa]\s+)?(?:cartell|file\b|document|foto|immagin|video|sito|programma|gioco)")


# «Salva il documento con ctrl+s», «spegni tutto», «metti non disturbare»: chiede() non li conosce, ma «Salvato!» detto senza aver toccato niente e' falso.
_ANCHE_QUESTO = re.compile(
    rf"(?i){_INIZIO}(?<!\bsi\s)(?:{_MI_APRI}|{_PUOI})(?:spegn(?:i|ere)\s+tutto\b|(?P<salva>salva|stampa)(?:re)?{_COSA}(?!\s+(?:in|su|nel|come)\s+(?:una?\s+)?(?:variabil|databas|stringa|cache|sess|memoria))|"
    r"(?:mett(?:i|ere)|attiva(?:re)?|disattiva(?:re)?|togli(?:ere)?|leva(?:re)?)\s+(?:(?:il|lo|la|le|un|una)\s+|l')?(?:modalit[aà]\s+(?:non|aereo|scura|chiara|notte|silenzios\w*)|"
    r"non\s+disturbare|schermo\s+intero|tema\s+(?:scuro|chiaro)|wi-?fi|bluetooth|notifiche|sfondo|salvaschermo)\b)")
_NON_IL_PC = re.compile(r"(?i)\b(?:telefon\w*|cellulare|smartphone|iphone|ipad|tablet|android|tv|televisor\w*|auto|macchina|radio|cuffi\w*)\b")


def chiede_del_pc(messaggio, nel_pc: bool = False) -> frozenset:
    """Come chiede(), ma solo se nomina una cosa del PC («spegni il computer», «chiudi Spotify»): fuori da Jack Code «chiudi il conto» parla d'altro.
    nel_pc: in Jack Code anche «apri la cartella delle foto», che chiede() lascia ai lavori sui file."""
    if not isinstance(messaggio, str) or len(messaggio) > 300:
        return frozenset()
    if nel_pc:
        testo = messaggio.replace("’", "'")
        altro = _ANCHE_QUESTO.search(testo)
        return frozenset({"apri"} if _APRI_LA_CARTELLA.search(testo) else {"salva"} if altro and altro["salva"] else {"spegni", "altro"} if altro else ())
    if not re.search(f"(?i){_PROGRAMMI}|{_LIVELLO_O_MUTO}", messaggio) or _NON_IL_PC.search(messaggio):
        return frozenset()
    return chiede(messaggio) - {"manda", "scrivi", "clicca"}


def ultima_richiesta(prima) -> str:
    """Di cosa parla un «fatto?» («sicuro?», «ci sei riuscito?»): l'ultimo messaggio dell'utente che non e' uno di questi. prima: dal piu' recente."""
    return next((p for p in prima if isinstance(p, str) and p.strip() and not SEGUITO.match(p.replace("’", "'"))), "")


def chiede_se(messaggio, prima=(), risposta: str = "", nel_pc: bool = False) -> tuple[frozenset, frozenset]:
    """(le azioni sul PC di cui vuole sapere se Jack le ha fatte: «hai chiuso WhatsApp?», «fatto?» dopo «chiudi WhatsApp»; quelle di cui chiede com'e'
    adesso: «WhatsApp è ancora aperto?»). Non chiede di farle: quello e' chiede(). prima: i suoi messaggi di prima, dal piu' recente; risposta: l'ultima
    di Jack; nel_pc: siamo in Jack Code su un PC."""
    if not isinstance(messaggio, str) or not messaggio.strip() or len(messaggio) > 2000:
        return frozenset(), frozenset()
    testo = senza_errori(messaggio)
    prima = [p.replace("’", "'")[:1000] for p in prima if isinstance(p, str)][:3]
    if SEGUITO.match(testo):
        di_cosa = ultima_richiesta(prima)
        return (chiede(di_cosa) or chiede_se(di_cosa)[0]) - {"manda", "scrivi"}, frozenset()
    contesto = " ".join([*prima, str(risposta or "")[:1000]])
    fatte = frozenset(f for f, r in _HAI_FATTO_RE.items() if (m := r.search(testo)) and _del_pc(testo, m, f, contesto, nel_pc))
    m = _COM_E_RE.search(testo) if not fatte and len(testo) < 200 and _VUOLE_SAPERE.search(testo) and not _NON_COM_E.search(testo) else None
    return fatte, frozenset({"chiudi", "apri", "spegni"}) if m and (_del_pc(testo, m, "chiudi", contesto) or nel_pc and not _ALTRE_COSE.search(testo)) else frozenset()


# ------------------------------------------------------------------ cosa dice di aver fatto Jack

_HO = (r"\b(?:ho|abbiamo|l'ho|l’ho|li\s+ho|le\s+ho|lo\s+ho|te\s+l'ho|te\s+li\s+ho|te\s+le\s+ho|ti\s+ho|gliel\w*\s?ho|gliel'ho)\s+"
       r"(?:(?:gi[aà]'?|appena|ora|adesso|anche|subito|correttamente|davvero|io)\s+){0,2}")
_E = (r"\b(?:è|e'|sono|risulta|risultano|resta|restano)\s+(?:(?:stat[oaie]|gi[aà]'?|ora|adesso|anche|tutt[oaie]|di\s+nuovo|"
      r"davvero|correttamente|finalmente)\s+){0,3}")
# «WhatsApp chiuso.», «Chiuso!», «✓ Chiusa la scheda»: a inizio riga o di frase, al massimo cinque parole prima.
_SECCO = r"(?:^|(?<=[.!?…:\n])[^\S\n]*|✓\s*)\W{0,4}(?:[\wÀ-ÿ'’().]{1,40},?\s+){0,5}?"
_FINE = r"(?=\s*(?:[^\w\s('’\"«]|\n|$)"          # «Zoom chiuso.», «Zoom chiuso 👍»
_CHIUSO, _APERTO = r"(?:ri)?chius[oaie]\b", r"(?:(?:ri)?apert[oaie]|avviat[oaie]|lanciat[oaie])\b"
_SPENTO = r"(?:spent|acces|riavviat|bloccat|sbloccat|sospes)[oaie]\b"
_REGOLATO = r"(?:alzat|abbassat|aumentat|diminuit|silenziat|mutat|riattivat|impostat|portat|mess)[oaie]\b"
_LIVELLO = r"\b(?:volume|luminosit[aà]|audio)\b"

# famiglia -> (detto in prima persona: vale sempre, detto in un altro modo: vale quando l'utente l'ha appena chiesto)
_DICE = {
    "chiudi": (_HO + r"(?:(?:ri)?chius|terminat|arrestat)[oaie]\b",
               _E + _CHIUSO + "|" + _SECCO + _CHIUSO + _FINE + r"|\s+(?:la|il|lo|l'|le|i|gli|su|sul|correttamente)\b)|"
               r"\bnon\s+(?:è|e'|sono)\s+pi[uù]'?\s+apert[oaie]\b|\bsi\s+(?:è|e'|sono)\s+" + _CHIUSO
               + r"|\bnon\s+c'(?:è|e')\s+pi[uù]\b"
               # Altri modi di dirlo che passavano per veri (provati il 22/12).
               r"|" + _HO + r"(?:terminat|arrestat|fermat|provveduto\s+a\s+(?:chiuder|terminar))\w*|\b(?:ok|okay|ecco|perfetto|bene|sì|si)\s*[,:!.]\s*"
               + _CHIUSO + r"|" + _E + r"(?:spent|sparit|terminat|scompars)[oaie]\b|\bnon\s+(?:lo|la|li|le)?\s*vedrai\s+pi[uù]\b"
               r"|\bst(?:o|a)\s+chiudendo\b|\bsi\s+sta\s+chiudendo\b"),
    "apri": (_HO + _APERTO + r"(?!\s+(?:un|una)\s+(?:discussione|parentesi))",
             _E + _APERTO + "|" + _SECCO + _APERTO + _FINE + r"|\s+(?:la|il|lo|l'|le|i|gli|su|sul|correttamente)\b)|"
             r"\bsi\s+(?:è|e'|sono)\s+" + _APERTO + r"|\b(?:è|e'|ora|adesso)\s+(?:gi[aà]'?\s+)?(?:davanti|in\s+primo\s+piano|in\s+esecuzione|sullo\s+schermo)\b"
             r"|\b(?:sto|si\s+sta)\s+(?:aprendo|avviando|lanciando)\b"),
    "clicca": (_HO + r"(?:cliccat|premut|pigiat|selezionat|toccat)[oaie]\b", _SECCO + r"(?:cliccat|premut|selezionat)[oaie]\b"),
    "scrivi": (_HO + r"(?:digitat|incollat)[oaie]\b", _E + r"(?:digitat|incollat|scritt)[oaie]\b|"
               # «ho scritto» da solo e' anche un testo in chat: conta solo se dice dove, sul PC.
               r"\b(?:scritt|inserit|messo|messa)[oaie]?\b(?=[^.!?\n]{0,80}\bn(?:el|ella|ei|elle|ell')\s*(?:campo|casella|finestra|modulo|barra|programma)\b)"
               r"|" + _HO + r"compilat[oaie]\b"),
    "spegni": (_HO + _SPENTO + r"(?=[^.!?\n]{0,40}\b(?:pc|computer|schermo|monitor|portatile|windows|mac)\b)",
               _E + _SPENTO + "|" + _SECCO + _SPENTO + _FINE + r"|\s+(?:il|lo)\s+(?:pc|computer|portatile|schermo|monitor)\b)|"
               r"\b(?:si\s+sta|sto)\s+(?:bloccando|spegnendo|riavviando)\b|"
               r"\b(?:è|e'|va|entra)\s+(?:\w+\s+)?in\s+(?:sospensione|stand-?\s?by|ibernazione)\b"),
    "regola": (_HO + _REGOLATO + r"(?=[^.!?\n]{0,30}" + _LIVELLO + ")",
               _LIVELLO + r"[^.!?\n]{0,30}\b(?:è|e'|ora|adesso|a|al|" + _REGOLATO[:-2] + r")\b|" + _HO + _REGOLATO
               + "|" + _SECCO + _REGOLATO + _FINE + ")"
               # «Ora Windows e' in modalita' scura», «lo schermo non si spegne piu'».
               + "|" + _HO + r"(?:cambiat|attivat|disattivat|tolt|mess|impostat)[oaie]\b[^.!?\n]{0,40}" + _ASPETTO
               + "|" + _IL_COMPUTER + r"[^.!?\n]{0,30}\b(?:è|e'|ora|adesso|sono)\b[^.!?\n]{0,30}(?:" + _ASPETTO + r"|\b(?:scuro|chiaro)\b)"
               + r"|\b(?:schermo|monitor|pc\s?\d*|computer)\b[^.!?\n]{0,40}" + _QUANDO_SI_SPEGNE),
    "finestra": (_HO + r"(?:(?:minimizzat|massimizzat|ingrandit|ridott)[oaie]\b|affiancat[oaie]\b(?=[^.!?\n]{0,60}\bfinestr))",
                 _E + r"(?:minimizzat|massimizzat|ingrandit|ridott|affiancat)[oaie]\b|" + _HO + r"(?:mess|affiancat|sistemat|portat)[oaie]\b[^.!?\n]{0,60}" + _AL_POSTO),
}
_DICE_RE = {f: (re.compile(f"(?i){a}"), re.compile(f"(?im){b}")) for f, (a, b) in _DICE.items()}
_L_HO_FATTO_RE = {f: re.compile(rf"(?i){_HO}{r}[oaie]\b") for f, r in _FATTA.items()}  # «sì, l'ho spento»: cosa, l'ha detto la domanda
_NEGA = re.compile(r"(?i)\b(?:non|né|ne'|nessun\w*|forse|se|prima\s+di|da|era|erano|quando|dopo\s+aver|senza)\b[^.!?\n]{0,30}$")
_ERA_E = re.compile(r"(?i)\b(?:era|erano)\b[^.!?\n]{0,25}(?:\be|[,;:])\s+(?:poi\s+)?$")   # «Word era aperto e l'ho chiuso»: l'ha chiuso lui
_NON_DENTRO = re.compile(r"(?i)\b(?:non|né|nessun\w*)\b(?!\s+(?:(?:è|e'|sono|c'è|c'e')\s+pi[uù]|si\s+(?:spe[ng]|sospend|blocc|oscur)\w+))|"  # «Non l'ho chiuso:»
                         r"^\W*(?:(?:e|ma)\s+)?(?:se|quando|finch[eé]|una\s+volta|dopo)\b")  # «Se WhatsApp è chiuso, ...»
_OFFRE = re.compile(r"(?i)\b(?:se|posso|potrei|vuoi\s+che|appena|quando|puoi|devo)\b[^.!?\n]*$")
# Cose del PC: in una frase senza nessuna di queste («ho chiuso il tag», «lo scroll è bloccato») Jack parla del codice.
_COSA_PC = re.compile(rf"(?i){_PROGRAMMI}|\bsched[ae]\b|\bprogramm[ai]\b|{_LIVELLO_O_MUTO}|volume|messagg|\bchat\b|\bposta\b|\bin\s+background\b")
# «Non era aperto», «era gia' chiuso»: e' la verita' quando si e' guardato e non c'era.
_NON_C_ERA = re.compile(r"(?i)\bnon\s+(?:era|risultava|risulta|c'era)\b|\bera\s+gi[aà]'?\s+chius")


# ------------------------------------------------------------------ cosa hanno fatto gli strumenti

_TASTI_CHIUDI = re.compile(r"(?i)\b(?:alt\s*\+\s*f4|ctrl\s*\+\s*(?:w|q|f4)|cmd\s*\+\s*[wq]|command\s*\+\s*[wq])\b")
_PULSANTE_CHIUDE = re.compile(r"(?i)\b(?:chiudi|close|esci|exit|non salvare|salva|termina|don.?t save|s[iì]|no|ok)\b")
_COMANDO_CHIUDE = re.compile(r"(?i)\b(?:taskkill|stop-process|kill|pkill|killall|closemainwindow|quit)\b")
_COMANDO_SPEGNE = re.compile(r"(?i)\b(?:shutdown|restart-computer|stop-computer|lockworkstation|setsuspendstate|logoff|pmset)\b")
_COMANDO_APRE = re.compile(r"(?i)\b(?:start|start-process|open|explorer|invoke-item|ii)\b")


# Comandi che guardano e basta: dopo un «reg query» Jack ha detto «Eliminata la voce, adesso non si aprira' piu' all'avvio» (25/12/2026).
_AVVOLTO = re.compile(r"""(?i)^\s*(?:cmd(?:\.exe)?\s+/[ck]|(?:powershell|pwsh)(?:\.exe)?(?:\s+-(?:noprofile|noninteractive|nologo|(?:executionpolicy|ep)\s+\w+))*(?:\s+-(?:command|c))?)\s+(["']?)(?P<dentro>.*)\1\s*$""", re.S)
_GUARDA_E_BASTA = re.compile(
    r"(?i)^[\s(]*(?:reg(?:\.exe)?\s+query|dir|ls|type|cat|more|findstr|find|where(?:\.exe)?|which|tree|tasklist|systeminfo|whoami|hostname|ver|vol|echo|schtasks(?:\.exe)?\s+/query|sc(?:\.exe)?\s+q\w+|netstat|ping|nslookup|tracert|"
    r"ipconfig(?!\s+/(?:re|fl))|driverquery|powercfg\s+/(?:l|list|q|query|a)|wmic\b(?=[^|]*\b(?:get|list)\b)(?![^|]*\b(?:call|delete|create|set)\b)|(?:get|test|select|measure|compare|resolve|sort|where|group|convertto)-\w+|format-(?:table|list|wide|custom|hex)|out-string|"
    r"gci|gc|gi|gp|gwmi|gcim|pwd|ps|grep|head|tail|wc|stat|file|du|df|uname|uptime|free|lsblk|lscpu|lsusb|lspci|lsof|printenv|sort(?!-)|uniq|cut|nl|column|id|sw_vers|system_profiler|mdfind|mdls|fc-list|git\s+(?:status|log|diff|show)|"
    r"systemctl\s+(?:--user\s+)?(?:status|show|cat|is-\w+|list-\w+)|launchctl\s+(?:list|print)|crontab\s+-l|lpstat|defaults\s+read)\b")
_SCRIVE_COMUNQUE = re.compile(r"(?i)(?<![0-9&])>{1,2}(?!\s*(?:nul\b|\$null\b|/dev/null\b|&))|\s-(?:delete|exec|ok|fprint\w*)\b|\s(?:--output|-o)(?=[\s=])|\b(?:invoke|remove|set|new|start|stop|copy|move|rename|clear|add|out-file|tee)-\w+")


# «(Get-Item vecchio.txt).Delete()», «(Get-WmiObject Win32_Printer …).SetDefaultPrinter()», «echo $(rm …)»: comincia guardando, e cambia (25/12/2026).
_FA_ALTRO = re.compile(
    r"(?i)(?<!:)\.\s{0,3}(?!(?:to\w{0,30}|add(?:days|hours|minutes|months|years|seconds)|contains|startswith|endswith|split|trim\w{0,5}|substring|replace|indexof|lastindexof|gettype|pad\w{4,5}|equals|subtract)\s{0,3}\()[a-z_]\w{0,60}\s{0,3}\(|"   # un metodo
    r"::\s{0,3}(?!(?:getfolderpath|parse|round|join|format|max|min|isnullorempty)\s{0,3}\()[a-z_]\w{0,60}\s{0,3}\(|"
    r"\$[\w:.]{1,80}\s{0,3}[+*/-]?=(?!=)|\)\s{0,2}(?:\.\w{1,60}){1,4}\s{0,3}[+*/-]?=(?!=)|"   # un valore cambiato
    r"\$\(|`[^`\n]{2,300}`|<\(|\s-(?:install|download|acceptall)\b|"   # un comando dentro a un altro
    r"[({]\s{0,3}(?:rm|rmdir|rd|del|erase|mv|move|cp|copy|ren|rename|ni|sp|si|kill|spps|saps|start|md|mkdir|iex|icm)\s|\bsort\b[^|\n]{0,200}\s-o\s")
_FRA_APICI = re.compile(r"'[^'\n]{0,400}'")   # fra apici semplici e' solo testo
_UN_VALORE = re.compile(r"\$\((?:\$\w{1,40}(?:\.\w{1,40}){0,4}|get-date[^()|;&]{0,60})\)", re.I)   # «$($_.Name)» dentro a una scritta
_COLONNA = re.compile(r"@\{[^{}\n]{0,200}(?:\{[^{}\n]{0,200}\}[^{}\n]{0,200}){0,3}\}")   # Format-Table Name, @{n='MB'; e={…}}


def comando_guarda(comando) -> bool:
    """Il comando legge e non cambia niente. Nel dubbio (uno che non si conosce, un pezzo tagliato) False."""
    c = str(comando or "").strip()[:20000]
    if m := _AVVOLTO.match(c):
        c = m["dentro"].strip()
    if not c or "…" in c or "[" in c[-4:] or _SCRIVE_COMUNQUE.search(c):
        return False
    c = _UN_VALORE.sub("x", _FRA_APICI.sub("''", c))
    if _FA_ALTRO.search(c):
        return False
    return all(_GUARDA_E_BASTA.match(p) for p in re.split(r"\|\||&&|[|;&\n]", _COLONNA.sub("x", c)) if p.strip())


def famiglie(descrizione: str) -> frozenset:
    """Le azioni che copre un passo riuscito del quaderno («pc_premi_tasti(tasti=ctrl+w, ...)»). «libero» = un'azione che
    puo' aver fatto quasi tutto (un comando qualunque, un clic in un punto): copre le cose dette, ma non «chiuso»."""
    nome, _, dentro = str(descrizione or "").partition("(")
    arg = lambda k: (re.search(rf"\b{k}=(.*?)(?=, \w+=|\)$|$)", dentro) or ["", ""])[1]  # noqa: E731
    if nome in ("pc_chiudi", "pc_browser_chiudi"):
        return frozenset({"chiudi"})
    if nome in ("pc_apri", "pc_browser_apri", "mostra_nell_editor", "mostra_anteprima", "mostra_sezione", "leggi_file", "pc_guardami", "pc_mostra_dove"):   # pc_mostra_dove apre il sito; i clic poi li fa l'utente
        return frozenset({"apri"})
    if nome == "pc_finestre_sposta":   # nelle risposte salvate c'e' solo il nome
        return frozenset({"apri", "finestra"})
    if nome == "pc_finestre":
        return frozenset({"apri", "finestra"}) if arg("porta_davanti") or arg("affianca") or arg("metti") else frozenset()
    if nome in ("pc_premi_tasti", "pc_browser_tasti"):
        chiude = _TASTI_CHIUDI.search(arg("tasti"))
        return frozenset({"clicca", "scrivi", "finestra", "regola", "apri", *(("chiudi",) if chiude else ())})
    if nome in ("pc_clicca_elemento", "pc_browser_clicca"):
        chiude = _PULSANTE_CHIUDE.search(arg("nome"))
        return frozenset({"clicca", "apri", "finestra", "regola", "spegni", *(("chiudi",) if chiude else ())})
    if nome == "pc_finestra_usa":  # un pulsante, o un campo se c'e' il testo
        chiude = not arg("testo") and _PULSANTE_CHIUDE.search(arg("nome"))
        return frozenset({"scrivi"} if arg("testo") else {"clicca", "apri", "regola", "spegni", *(("chiudi",) if chiude else ())})
    if nome in ("pc_scrivi_testo", "pc_browser_scrivi"):
        return frozenset({"scrivi", "clicca"})
    if nome == "pc_messaggio":
        return frozenset({"scrivi", "clicca", "apri"})
    if nome == "pc_impostazioni":
        cosa = arg("cosa").lower()
        return frozenset({"spegni"}) if cosa in ("blocca", "spegni_schermo") else frozenset({"regola"})
    if nome in ("pc_accendi", "pc_accedi"):
        return frozenset({"spegni"})
    if nome == "pc_foglio":
        return frozenset() if arg("che") in ("", "guarda") else frozenset({"scrivi"})
    if nome == "pc_file_cambia":  # un file scritto direttamente; spostare e rinominare non e' aprire, chiudere o cliccare
        return frozenset({"scrivi"}) if arg("azione") == "scrivi" else frozenset()
    if nome in ("pc_comando", "esegui_comando"):
        c = arg("comando")
        trovate = {f for f, r in (("chiudi", _COMANDO_CHIUDE), ("spegni", _COMANDO_SPEGNE), ("apri", _COMANDO_APRE)) if r.search(c)}
        return frozenset(trovate | {"libero"})
    if nome in ("pc_clicca", "pc_trascina", "pc_disegna_foto", "pc_disegna_testo", "connettore_usa"):
        return frozenset({"libero", "clicca"})
    return frozenset()


# «Fatto.» e basta: con l'azione chiesta adesso e nessuno strumento usato, e' falso quanto «Chiuso!».
_FATTO = re.compile(r"(?im)^[^\w\n]*(?:(?:ok|okay|ecco|perfetto|certo|s[iì])\W+)?(?:(?:tutto|è|e'|già|gia')\s+)?fatto(?=\s*(?:[.!,;:✅✓👍\n]|$))")
# Possono aver fatto quasi tutto: con una risposta si salva solo il nome, non quale tasto, pulsante o comando.
_GENERICI = re.compile(r"^(?:pc_(?:premi_tasti|browser_tasti|clicca|clicca_elemento|browser_clicca|finestra_usa|trascina|comando|impostazioni)|"
                       r"esegui_comando|connettore_usa)$")


def fatte_in_chat(storia) -> frozenset:
    """Le azioni sul PC fatte nelle risposte di prima, per chi chiede «hai chiuso WhatsApp?». Un clic per mandare un messaggio non e' una finestra chiusa:
    uno strumento che puo' aver fatto di tutto vale per quello che diceva la risposta (controllata allora, coi tasti veri), o che gli era stato chiesto."""
    trovate, chiesto = set(), ""
    for m in list(storia or ())[-40:]:
        testo = m.get("content") if isinstance(m.get("content"), str) else ""
        if m.get("role") == "user":
            chiesto = testo
        elif isinstance(m.get("azioni"), list):
            nomi = [n for n in m["azioni"] if isinstance(n, str) and not n.startswith("!")]
            trovate.update(*(famiglie(n) for n in nomi if not _GENERICI.match(n)))
            if any(_GENERICI.match(n) for n in nomi):
                testo = testo[:3000]
                trovate |= {f for f, forme in _DICE_RE.items() if any(r.search(testo) for r in forme)} | (chiede(chiesto) if _FATTO.search(testo) else set())
    return frozenset(trovate)


# ------------------------------------------------------------------ il confronto

def frase_falsa(testo, chieste=frozenset(), fatte=frozenset(), fatte_prima=frozenset(), guardato: int = 0,
                non_c_era: bool = False, altro_lavoro: bool = False, domandate=frozenset(), gia_fatte=frozenset()) -> str:
    """La frase in cui Jack dice di aver fatto sul PC una cosa che nessuno strumento ha fatto; "" se non c'e'.
    chieste: le azioni che l'utente chiede adesso (chiede()): per quelle contano solo gli strumenti di questa richiesta e
    ogni modo di dirlo («Chiuso!», «WhatsApp è chiuso»). Per le altre solo la prima persona («ho chiuso»), e valgono anche
    le azioni delle risposte di prima.
    guardato: in questa richiesta Jack ha guardato il PC (2 = con uno strumento che fa vedere lo schermo, 1 = ne ha usato un altro, che dice al massimo
    cosa e' aperto). non_c_era: ha controllato e quello da chiudere non era aperto.
    altro_lavoro: ha lavorato con altri strumenti (file, comandi): «ho chiuso il tag» parla di quello.
    domandate: quelle di cui chiede se sono fatte (chiede_se()): «l'ho chiuso» e' vero solo se sono tra le gia_fatte (fatte_in_chat()) o fatte adesso; «è
    chiuso», «sì» anche se ha guardato."""
    if not isinstance(testo, str) or not testo.strip():
        return ""
    testo = citazioni.senza_citazioni(re.sub(r"(?s)```.*?(```|$)", " ", testo))
    visto = guardato or non_c_era or "libero" in fatte   # un comando puo' essere servito a guardare
    for fam, (prima_persona, altro) in _DICE_RE.items():
        ora = fam in chieste
        se = fam in domandate and not ora
        coperta = fam in fatte or ("libero" in fatte and fam != "chiudi") or (
            not ora and (fam in gia_fatte or not se and (fam in fatte_prima or "libero" in fatte_prima)))
        if coperta:
            continue
        trovati = ([(m, True) for m in (_L_HO_FATTO_RE.get(fam, prima_persona) if se else prima_persona).finditer(testo)]
                   + ([(m, False) for m in altro.finditer(testo)] if ora or se and not visto else []))
        for m, io in sorted(trovati, key=lambda x: x[0].start()):
            prima = testo[max(0, m.start() - 60):m.start()]
            if _NEGA.search(_ERA_E.sub("", prima) if io else prima[-40:]) or _OFFRE.search(prima) or _NON_DENTRO.search(m.group(0)):
                continue
            inizio = max(testo.rfind(c, 0, m.start() + 1) for c in ".!?\n") + 1
            fine = min([x for x in (testo.find(c, m.end()) for c in ".!?\n") if x >= 0] or [len(testo)])
            if inizio > m.start():
                inizio = m.start()
            frase = " ".join(testo[inizio:fine + 1].split())
            if testo[fine:fine + 1] == "?":
                continue
            if fam != "clicca" and not se and (altro_lavoro or not ora) and not _COSA_PC.search(frase):
                continue
            # «WhatsApp non era aperto», «è chiuso» dopo aver cercato e non averlo trovato: e' vero.
            if fam == "chiudi" and non_c_era and (not io or _NON_C_ERA.search(frase)):
                continue
            if guardato and not io and (fam in ("apri", "finestra") or guardato > 1 and fam in ("spegni", "regola")):  # «Paint è già aperto»: l'ha visto adesso
                continue
            return frase[:150] or "…"
    if chieste and not (fatte or guardato or altro_lavoro or non_c_era):
        m = _FATTO.search(testo)
        if m:
            return " ".join(m.group(0).split())
    if domandate - fatte - gia_fatte and not visto:   # «Sì.» e basta, a chi chiede se e' fatto
        return next((" ".join(f.split())[:150] for f in re.split(r"(?<=[.!?…])\s+|\n+", testo) if dice_si(f)), "")
    return ""


# «Le ho aggiunte al carrello»: il 24/12/2026 l'ha detto di un carrello vuoto, dopo un clic che il sito non aveva preso. Vale solo se il sito l'ha fatto vedere.
_NEL_CARRELLO = re.compile(r"(?i)\b(?:ho|abbiamo)\s+(?:\w+\s+){0,3}?(?:aggiunt|mess|inserit)[oaie]\b[^.!?\n]{0,90}?\bcarrell\w*|\b(?:è|e'|sono|trovi)\s+(?:\w+\s+){0,3}?(?:al|nel)\s+(?:tuo\s+)?carrell\w*|"
                           r"^\W*(?:\d+[.)]\W*)?(?:\w+\s+){0,6}?aggiunt[oaie]\s+(?:al|nel)\s+(?:tuo\s+)?carrell\w*", re.M)
_CARRELLO = r"(?:carrell\w*|\bcart|\bbasket|\bbag|warenkorb|panier|carrito|cesta|carrinho)"
_CARRELLO_PIENO = re.compile(rf"(?i)aggiunt\w*\s+(?:al|nel)\s+(?:tuo\s+)?carrell|{_CARRELLO}\b[^\w\n]{{0,4}}[1-9]|\b(?:nel|in)\s+(?:tuo\s+)?{_CARRELLO}\b[^\n]{{0,30}}[1-9]|\b[1-9]\d?\s+(?:articol\w+|prodott\w+|items?)\s+(?:nel|in)\b|"
                             r"\badded\s+to\s+(?:your\s+)?(?:cart|bag|basket)|warenkorb\s+(?:gelegt|hinzugef)|ajouté\w*\s+au\s+panier|añadid\w+\s+a(?:l|\s+la|\s+tu)\s+(?:carrito|cesta)|adicionad\w+\s+ao\s+carrinho|"
                             r"\b(?:vai\s+alla\s+cassa|procedi\s+(?:all['’]ordine|al\s+(?:checkout|pagamento)|con\s+l['’]ordine)|subtotale|totale\s+provvisorio|(?:go|proceed)\s+to\s+checkout)\b")
_CARRELLO_VUOTO = re.compile(rf"(?i){_CARRELLO}\b[^.\n]{{0,30}}\b(?:vuoto|empty|leer|vide|vacío|vacía|vazio)\b|\b(?:empty|leerer|vuoto)\s+{_CARRELLO}")


def dice_nel_carrello(testo) -> str:
    """La frase che da' una cosa per messa nel carrello di un sito; "" se non c'e'."""
    if not isinstance(testo, str) or "carrell" not in testo.lower():
        return ""
    testo = citazioni.senza_citazioni(re.sub(r"(?s)```.*?(```|$)", " ", testo))
    for m in _NEL_CARRELLO.finditer(testo):
        inizio = max(testo.rfind(c, 0, m.start() + 1) for c in ".!?\n") + 1
        fine = min([x for x in (testo.find(c, m.end()) for c in ".!?\n") if x >= 0] or [len(testo)])
        prima = testo[inizio:m.start()]
        if testo[fine:fine + 1] == "?" or _NEGA.search(prima) or _OFFRE.search(prima) or re.search(r"(?i)\b(?:non|né|nessun\w*)\b", m.group(0)):
            continue
        return " ".join(testo[min(inizio, m.start()):fine + 1].split())[:150]
    return ""


def carrello_pieno(testi) -> bool:
    """Quello che ha mostrato il sito, dal piu' vecchio: alla fine nel carrello c'e' qualcosa?"""
    pieno = False
    for t in testi or ():
        for m in re.finditer(f"(?P<vuoto>{_CARRELLO_VUOTO.pattern[4:]})|{_CARRELLO_PIENO.pattern[4:]}", str(t), re.I):
            pieno = not m["vuoto"]
    return pieno


# Una domanda che serve davvero (quale, a chi, cosa scrivo) si puo' fare; «vuoi che lo chiuda?» a chi ha detto «chiudilo» no.
_CHIEDE_PERMESSO = re.compile(
    r"(?i)(?:\bvuoi\s+(?:davvero\s+)?che\b|\bprocedo\b|\bprocediamo\b|\bconfermi\b|\bposso\s+(?:procedere|farlo|continuare|andare|"
    r"chiuder|aprir|mandar|inviar|scriver|usare)|\bdevo\s+(?:procedere|farlo|chiuder|aprir|mandar|inviar)|\bsei\s+sicur|"
    r"\bti\s+va\s+(?:bene\s+)?(?:se|che)\b|\bva\s+bene\s+(?:se|così)\b|\bl[oaie]\s+(?:chiudo|apro|mando|invio|faccio(?!\s+(?:ri)?(?:legger|veder|controllar|saper|ascoltar|sentir|provar|aver|sceglier|firmar|approvar|confermar)\w*))\b|"
    r"\bdimmi\s+(?:tu|se\s+(?:vuoi|posso|devo))\b|\bfammi\s+sapere\s+se\b|\bd'accordo\b)[^?\n]{0,400}[?.]?\s*$")
_NON_POSSO = re.compile(r"(?i)\bnon\s+(?:posso|riesco|ho\s+(?:modo|potuto|accesso)|sono\s+(?:in\s+grado|riuscit)|l'ho\s+(?:fatt|chius|apert|"
                        r"mandat|inviat)|è\s+possibile|e'\s+possibile|lo\s+(?:faccio|trovo|vedo)|trovo|vedo)\b|\bmi\s+dispiace\b|\bpurtroppo\b")


# «Vuoi che faccia altro?», «Ti serve altro?»: cortesia a lavoro finito, non un permesso e non una domanda. Rimandata indietro («non fargli domande, vai avanti») una risposta giusta e' diventata
# l'elenco dei pulsanti della finestra (25/12/2026, con un'AI vera). «Vuoi che cerchi in un'altra cartella?», «Vuoi che provi con un altro metodo?» invece sono il lavoro a meta'; e «Vuoi dire
# Marco Rossi o un altro?» e' una domanda vera: presa per cortesia, l'AI sceglieva da sola a chi scrivere.
_OFFRE_ALTRO = re.compile(
    r"(?i)(?<!\bo )(?<!\boppure )(?<!\bor )(?<!\bou )(?<!\boder )(?:(?<!\bchi )(?<!\bun )(?<!\bqualcun )(?<!\bnessun )(?<!\bqual )(?<!\bquale )(?<!\bche )(?<!['’])"
    r"\b(?:altro|qualcos['’]\s?altro|qualcosa\s+d['’]altro|altre\s+(?:cose|modifiche)|un['’]altra\s+cosa)\b"
    r"(?=[^\w\s]|\s*$|\s+(?:con|per|in|nel\w*|su|sul\w*|da|dal\w*|di|del\w*|a|al|all\w*|ai|agli|che|o|oppure|e|adesso|ora|oggi|qui|qua|prima|dopo|intanto|insieme|riguardo|relativ\w*|legat\w*)\b)|"
    r"\b(?:any|some)thing\s+else\b|\balgo\s+m[aá]s\b|\botra\s+cosa\b|\bautre\s+chose\b|\b(?:noch|sonst)\s+(?:etwas|was|noch)\b|\betwas\s+anderes\b|\b(?:algo\s+mais|mais\s+alguma\s+coisa|outra\s+coisa)\b)[^?\n]{0,120}\?\W*$")


def offre_altro(testo) -> bool:
    return isinstance(testo, str) and bool(_OFFRE_ALTRO.search(testo.strip()[-260:]))


# «A chi la mando?», «Quale delle tre vuoi che metta nel carrello?»: manca una cosa che sa solo lui, non e' un permesso. «Vuoi che clicchi su Salva, come richiesto?» invece lo e'.
_COME_DETTO = (r"(?:come|dove|quando|quant[oaie])\s+(?:(?:me|mi|ti|te|ci|gi[aà]|da|al)\s+){0,2}(?:l['’]\s?)?(?:richiest|chiest|hai\b|avevi\b|ha\b|dett|scritt|indicat|vol(?:evi|evo)|vuo[il]\b|vuole|desider|prefer|dicevi|"
               r"previst|sempre|sopra|prima|solito|concordat|d['’]accordo|te\b|sei\b|serve|occorre)")
_CHIEDE_QUALE = re.compile(rf"(?i)(?:^|[.!?:;\n]\s*|\*\*|,\s*(?!{_COME_DETTO}))" r"(?:(?:e|ma|allora|però|quindi)\s+)?(?:(?:a|di|con|da|per|in|su)\s+)?(?:chi|qual[ei]?|dove|quando|cosa|che\s+(?:ora|giorno|nome|cosa)|come|quant[oaie])\b[^.!?\n]{0,200}\?\W*$")


# «Lo mando a Marco Rossi o a qualcun altro?»: sceglie l'utente. «Vuoi che cerchi qui o in un'altra cartella?» no: li' puo' guardare da solo.
_O_L_ALTRO = re.compile(r"(?i)\bo\s+(?:(?:a|ad|con|per|da|di)\s+)?(?:un['’]?|l['’]|all['’]|dell['’]|qualcun['’]?)\s?altr[oaie]\W*$|\bor\s+(?:to\s+|the\s+)?(?:someone\s+else|somebody\s+else|another|other)(?:\s+one)?\W*$")


# «Vuoi che io:\n- selezioni Dicembre?\n- poi clicchi «Segna come pagata»?», a chi l'aveva appena chiesto (26/12/2026): e' un permesso scritto a punti. Due punti che cominciano con lo stesso verbo
# («elimini la riga 3», «elimini la 11») sono una scelta vera, e quella la fa l'utente.
_A_PUNTI = re.compile(r"(?i)\b(vuoi\s{1,3}(?:davvero\s{1,3})?che(?:\s{1,3}io)?|posso|devo)\s{0,3}:[*\s]{0,6}\n\s{0,6}((?:(?:[-*•–]|\d{1,2}[.)])[ \t]{1,4}[^\n]{2,300}(?:\n\s{0,8}|\Z)){1,8})\Z")
_POI = re.compile(r"(?i)^(?:(?:e|poi|dopo|infine|anche|quindi|prima|subito)\s+)+")


def _a_punti(testo: str) -> str:
    """La stessa domanda su una riga, col primo punto; "" = non e' un permesso a punti."""
    m = _A_PUNTI.search(testo.strip()[-2000:])
    if not m:
        return ""
    punti = [_POI.sub("", re.sub(r"^\s*(?:[-*•–]|\d{1,2}[.)])\s+", "", r).strip(" *?.;,")) for r in m[2].splitlines() if r.strip()]
    verbi = [p.split()[0].lower() if p.split() else "" for p in punti]
    if any(not _POI.match(re.sub(r"^\s*(?:[-*•–]|\d{1,2}[.)])\s+", "", r).strip(" *")) for r in [r for r in m[2].splitlines() if r.strip()][1:]):
        return ""
    if not verbi or len(set(verbi)) < len(verbi) or any(v in ("o", "oppure", "or", "altrimenti", "invece") for v in verbi):
        return ""
    return f"{' '.join(m[1].split())} {punti[0][:140]}?"


def _la_coda(testo: str) -> str:
    """L'ultimo pezzo della risposta. Una domanda lunga si prende tutta: «Vuoi che crei subito il file … con questi dati (una riga per negozio: nome, incasso, …)?» restava tagliata, e passava per una domanda vera (27/12/2026)."""
    testo = testo.strip()
    ultima = testo[-700:].rpartition("\n")[2]
    return ultima if 260 < len(ultima) < 600 or 160 < len(ultima) <= 260 and ultima.endswith("?") else testo[-260:]


# «- No, va bene così```»: l'ultimo pulsante, col blocco chiuso sulla stessa riga. Non e' Jack che chiede il permesso, e la risposta con tutti i film e gli orari giusti tornava indietro (AI vera, 30/12/2026).
_UN_PULSANTE = re.compile(r"(?:^|\n)[ \t]{0,8}(?:[-*•–]|\d{1,2}[.)])[ \t][^\n]{0,300}```[ \t]{0,8}$")


def chiede_permesso(testo) -> bool:
    """Jack finisce chiedendo il permesso di fare una cosa («vuoi che lo chiuda?», «procedo?»)."""
    fine = _a_punti(testo) or _la_coda(testo) if isinstance(testo, str) else ""
    if _UN_PULSANTE.search(fine.rstrip()):
        return False
    return bool(_CHIEDE_PERMESSO.search(fine)) and not offre_altro(testo) and not _CHIEDE_QUALE.search(fine) and not _O_L_ALTRO.search(fine)


_IL_VERBO = re.compile(r"(?i)\b(?:vuoi\s+(?:davvero\s+)?che|posso|devo|se\s+(?:vuoi\s+che|devo|posso))\s+(?:(?:te|me|ce|ve|glie|l[oaie]|ti|mi|ci|gli|le|io|anche|adesso|ora|subito|già|l['’])\s*)*([^\W\d_]{3,})")


def radice(verbo: str) -> str:
    """«apra» e «apri», «stampi» e «stampami»: la stessa parola."""
    return re.sub(r"[aeiouàèéìòù]+$", "", verbo.lower())[:4] or verbo.lower()[:4]


def chiede_quello(testo, chiesto) -> bool:
    """La domanda in fondo e' proprio su quello che l'utente ha gia' chiesto («Vuoi che salvi?» a chi ha detto «e salva»)? «Vuoi che lo chiuda?», se di chiudere non ha parlato, e' un'offerta."""
    m = _CHIEDE_PERMESSO.search(_a_punti(str(testo or "")) or _la_coda(str(testo or "")))
    if not m:
        return False
    v = _IL_VERBO.search(m[0])
    return bool(_VAI_AVANTI.search(m[0])) or not v or bool(re.search(rf"(?i)\b{re.escape(radice(v[1]))}", str(chiesto or "")[:3000]))


_VERBI_FAMIGLIA = {"chiudi": r"chiud", "apri": r"apr|avvi|lanci", "clicca": r"clicc|prem", "scrivi": r"scriv|digit", "manda": r"mand|invi|scriv|"
                   r"rispond|inoltr", "spegni": r"spegn|accend|riavvi|blocc", "regola": r"alz|abbass|regol|mett|impost|cambi|silenzi",
                   "finestra": r"port|mett|riduc|ingrand|minimizz"}
_VAI_AVANTI = re.compile(r"(?i)\b(?:procedo|procediamo|proceda|procedere|confermi|sei\s+sicur|farlo|lo\s+faccio|la\s+faccio|lo\s+faccia|la\s+faccia|"
                         r"continui|continuare|vada\s+avanti|va\s+bene\s+(?:se|così))\b")


def chiede_permesso_per(testo, famiglie_chieste) -> bool:
    """Chiede il permesso proprio per quello che l'utente ha gia' chiesto («Vuoi che lo chiuda?», «Procedo?»)."""
    if not chiede_permesso(testo):
        return False
    m = _CHIEDE_PERMESSO.search(_a_punti(testo) or _la_coda(testo))
    coda = m.group(0)
    return bool(_VAI_AVANTI.search(coda)) or any(re.search(rf"(?i)\b(?:{_VERBI_FAMIGLIA[f]})", coda) for f in famiglie_chieste
                                                 if f in _VERBI_FAMIGLIA)


def domanda_vera(testo) -> bool:
    """La risposta finisce con una domanda che serve per andare avanti («Quale Marco?»), non con una richiesta di permesso."""
    t = (testo or "").strip() if isinstance(testo, str) else ""
    return t.rstrip("»”\")*_ ").endswith("?") and not chiede_permesso(t) and not offre_altro(t)


# «Dimmi quale dei due devo eliminare.», «scrivimi quale, e la elimino», «per aggiungerla mi servono il giorno e l'ora»: una domanda senza il punto interrogativo. «Dimmi se procedo» e' un permesso, «mi serve un momento» e «mi serve
# aprire la scheda» sono cose di Jack.
_CHIEDE_UN_DATO = re.compile(
    r"(?i)(?:\b(?:dimmi|dammi|scrivimi|indicami|mandami|fammi\s+sapere|specificami|precisami|confermami)\b(?!\s+(?:tu\s+)?se\b)(?:\s+(?:tu|solo|anche|prima|pure|quindi|allora|per\s+favore)\b){0,2}[\s,:]+(?:(?:a|di|da|in|con|per|su)\s+)?"
    r"(?:qual[ei]?\b|quant[oaie]\b|chi\b|dove\b|quando\b|cosa\b|come\b|che\s+(?:or[ae]|giorn[oi]|data|nom[ei]|cosa)\b|(?:il|lo|la|i|gli|le|un|una|il\s+tuo|la\s+tua|i\s+tuoi|altri|altre)\s+(?!via\b|ok\b|okay\b|permesso\b|conferma\b|attim|moment|second|minut)\w|(?:l|un|all)['’]\s?(?!ok\b|okay\b|autorizzazion|approvazion|attim|istant)\w|nome\b|cognome\b)|"
    r"\b(?:mi|ci)\s+(?:serv(?:e|ono|irebbe(?:ro)?)|occorr(?:e|ono)|manca(?:no)?)\s+(?:(?:ancora|solo|soltanto|anche|prima|sapere|conoscere|qualche)\s+){0,2}+(?!(?:un(?:a|\s+po['’])?\s+)?(?:attim|moment|second|minut|istant|passagg|pass[oi]\b))(?![\w'’]{2,16}(?:are|ere|ire|arl[aeio]|erl[aeio]|irl[aeio])\b)\w|"
    r"\bho\s+bisogno\s+(?:di\s+(?:sapere|conoscere)|del(?:la|lo|l['’])?|dei|delle|degli|di\s+un[ao']?)\b|\b(?:tell\s+me|let\s+me\s+know)\s+(?:which|what|when|where|who|how|the)\b|\bi\s+need\s+(?:the|to\s+know|your)\b)[^.!?\n]{0,220}")


def chiede_un_dato(testo) -> str:
    """La frase, nelle ultime due, che chiede all'utente una cosa che sa solo lui; "" se non c'e'."""
    if not isinstance(testo, str):
        return ""
    ultime = [f for f in re.split(r"(?<=[.!?…])\s+|\n+", testo.split("```scelta")[0].strip()[-1200:]) if re.search(r"\w{2}", f)][-2:]
    return next((" ".join(m[0].split()) for f in reversed(ultime) if (m := _CHIEDE_UN_DATO.search(f))), "")


def dice_di_non_poter(testo) -> bool:
    return isinstance(testo, str) and bool(_NON_POSSO.search(testo))


# ------------------------------------------------------------------ i comandi semplici, capiti senza AI

_PRIMA_PAROLA = (r"^(?:(?:ehi|hey|ok|okay|allora|senti|dai|ora|adesso|poi|e|s[iì]|no|perfetto|bene|jack|per\s+favore|perfavore|per\s+piacere|"
                 r"intanto|quindi)[\s,!.:]+)*")
_IN_FONDO = r"(?:[\s,]+(?:per\s+favore|perfavore|per\s+piacere|grazie|jack|subito|ora|adesso|dai|veloce|velocemente|un\s+attimo))*[\s.!?]*$"
_MI_PUOI = r"(?:(?:mi\s+)?(?:puoi|potresti|riesci\s+a)\s+)?"
_SU_PC = r"(?:\s+(?:sul|nel|su|dal|del)\s+(?:mio\s+)?(?P<pc>pc\s?\d*|computer|portatile))?"
# Parole che dicono che non e' un comando semplice: condizioni, orari, altre cose da fare.
_NON_SEMPLICE = re.compile(
    r"(?i)[,;:\n]|\b(?:se|quando|dopo|prima|finch[eé]|appena|mentre|poi|tra|fra|alle|domani|stasera|ogni|perch[eé]|come|che|"
    r"tutt[oaie]|tranne|eccetto|senza|con|per|scrivi|manda|cerca|dimmi|apri|chiudi|metti|vai|fai)\b")
# Cose dentro Jack, o cose che non sono finestre: decide il modello.
_NON_FINESTRA = re.compile(
    r"(?i)^(?:(?:la|questa|le|una)\s+)?(?:chat|sessione|conversazione|domanda|risposta|porta|parentesi|discussione|questione|frase|mail|"
    r"email|lettera)\b|^(?:(?:il|questo|un)\s+)?(?:file|progetto|menu|discorso|messaggio|testo|codice|programma|gioco|sito|documento)$|"
    r"^(?:l'|un')?(?:editor|anteprima|account|abbonamento|app)$|^jack\b|^(?:il\s+)?(?:pc\s?\d*|computer|portatile)$")
# Cosa si apre senza pensarci: i servizi e i programmi con un nome solo. Il resto («apri la fattura») lo capisce il modello.
APRIBILI = {
    "whatsapp", "whatsapp web", "telegram", "gmail", "outlook", "youtube", "spotify", "instagram", "facebook", "messenger",
    "discord", "teams", "microsoft teams", "netflix", "chatgpt", "linkedin", "google drive", "drive", "tiktok", "twitter",
    "chrome", "google chrome", "edge", "microsoft edge", "firefox", "word", "excel", "powerpoint", "paint", "calcolatrice",
    "blocco note", "impostazioni", "esplora file", "esplora risorse", "gestione attività", "vlc", "steam", "zoom"}
_ART = r"(?:il\s+|lo\s+|la\s+|l'\s*|i\s+|gli\s+|le\s+)?"
_VELOCE_CHIUDI = re.compile(rf"(?i){_PRIMA_PAROLA}{_MI_PUOI}(?:chiud(?:i|imi|ere|ermi)|termina)\s+(?P<cosa>[^?!.]{{2,60}}?)"
                            rf"(?P<senza>\s+senza\s+salvare)?{_SU_PC}(?P<senza2>\s+senza\s+salvare)?{_IN_FONDO}")
# «Chiudi tutte le finestre tranne il gestionale»: quelle da lasciare le tiene il codice (24/12/2026: l'AI, una finestra per volta, ha chiuso anche quella).
_TUTTE = (r"(?:tutt[eio]\s+(?:l[ea]\s+|i\s+|gli\s+)?(?:altr[ei]\s+)?(?:finestre|programmi|app|applicazioni)(?:\s+(?:che\s+(?:ho|sono)\s+)?apert[ei])?|"
          r"tutt[oe](?:\s+(?:il\s+resto|le\s+altre))?(?=\s*,?\s+(?:tranne|eccetto|a\s+parte|meno|escluso|esclusa|fuorch[eé]|salvo)\b))")
_VELOCE_CHIUDI_TUTTE = re.compile(rf"(?i){_PRIMA_PAROLA}{_MI_PUOI}chiud(?:i|imi|ere|ermi)\s+{_TUTTE}{_SU_PC}"
                                  rf"(?:\s*,?\s+(?:tranne|eccetto|a\s+parte|meno|escluso|esclusa|fuorch[eé]|salvo)\s+(?P<tranne>[^?!.;:]{{2,70}}?))?{_IN_FONDO}")
_LASCIA = re.compile(r"(?i)\b(?:tranne|eccetto|a\s+parte|esclus[oaie]|fuorch[eé]|all'infuori\s+d[ei]l?l?[aoe']?|(?<=\w\s)meno(?!\s+(?:di|che|usat|important|pesant|recent|male))|"
                     r"(?:ma\s+)?(?:lascia(?:mi|ndo)?|tieni(?:mi)?|tenendo|resti|restino)\s+(?:l[oaie]\s+)?apert[oaie]|(?:ma\s+)?non\s+(?:chiudere|toccare)(?:\s+per[oò])?)\s+"
                     r"(?P<cosa>[^.;:!?\n]{2,90})")
_FINE_LASCIA = re.compile(r"(?i)(?<!\s)\s*(?:,\s*)?(?:\be\s+)?\b(?:poi|dopo|quindi|apri\w*|metti\w*|scrivi\w*|manda\w*|avvia\w*|fai|fammi|dimmi|cerca\w*|perch[eé]|che|chiudi\w*|per\s+favore|grazie)\b.*$")
_QUELLA_DAVANTI = re.compile(r"(?i)\bquell[oa]\s+(?:che\s+(?:sto\s+(?:usando|guardando)|uso|ho\s+davanti|vedo|vedi)|davanti|attiv[oa]|in\s+primo\s+piano)\b")


def _nomi(elenco: str) -> list[str]:
    """«il gestionale, Chrome e la posta» -> i tre nomi."""
    elenco = _FINE_LASCIA.sub("", _QUELLA_DAVANTI.sub("questa finestra", elenco))
    pezzi = [" ".join(x.split()).strip(" ,«»\"'") for x in re.split(r"(?i)\s*,\s*(?:ed?\s+)?|\s+(?:ed?|o)\s+(?:anche\s+)?", elenco)]
    return [x for x in pezzi if len(x) > 1 and len(x.split()) <= 6][:6]


def da_lasciare(testo) -> list[str]:
    """Le finestre che l'utente ha detto di NON chiudere: «... tranne il gestionale», «... ma lascia aperto Chrome»."""
    if not isinstance(testo, str) or not re.search(r"(?i)\bchiu[ds]", testo):
        return []
    return list(dict.fromkeys(n for m in _LASCIA.finditer(testo.replace("’", "'")) for n in _nomi(m["cosa"])))[:8]


_VELOCE_APRI = re.compile(rf"(?i){_PRIMA_PAROLA}{_MI_PUOI}(?:apr(?:i|imi|ire|irmi)|avvia(?:mi|re)?|lancia(?:mi|re)?|vai\s+su)\s+"
                          rf"(?:l'app\s+(?:di\s+)?)?{_ART}(?P<cosa>[\w' ]{{2,30}}?){_SU_PC}{_IN_FONDO}")
# «Quali programmi ho aperti?»: l'elenco ce l'ha il PC (24/12/2026: un'AI piccola rispondeva «usa pc_finestre»). «Che cosa ho aperto?» solo se nomina il computer.
_FINESTRE_APERTE = r"(?:programmi|finestre|app|applicazioni)"
_VELOCE_APERTE = re.compile(
    rf"(?i){_PRIMA_PAROLA}(?:(?:mi\s+)?(?:dici|puoi\s+dire|sai\s+dire|dimmi|elenca(?:mi)?|mostra(?:mi)?|fammi\s+(?:vedere|sapere|un\s+elenco\s+d(?:i|ei|elle|egli)|l'\s*elenco\s+d(?:i|ei|elle|egli)))\s+)?"
    rf"(?:(?:qual[ie]|che|quant[ie])\s+(?:sono\s+)?{_ART}{_FINESTRE_APERTE}(?:\s+(?:che\s+)?(?:ho|sono|ci\s+sono|c'ho|risultano|stanno|restano|rimangono))?(?:\s+(?:gi[aà]|di|ancora))?\s+apert[ei]|"
    rf"{_ART}{_FINESTRE_APERTE}(?:\s+che\s+(?:ho|sono|ci\s+sono))?\s+apert[ei]|"
    rf"(?P<cosa>(?:che\s+)?(?:che|cosa|cos')\s*(?:ho|c'[eè]'?|[eè]'?)(?:\s+(?:di|gi[aà]))?\s+aperto))"
    rf"(?:\s+(?:in\s+questo\s+momento|adesso|ora))?{_SU_PC}(?:\s+in\s+questo\s+momento)?{_IN_FONDO}")
_QUANTO = r"(?P<n>\d{1,3}|zero|met[aà]|massimo|minimo)\s*(?:%|per\s*cento)?"
_VELOCE_LIVELLO = re.compile(
    rf"(?i){_PRIMA_PAROLA}{_MI_PUOI}(?:(?:mett|port|impost|regol|alz|abbass|aument|diminu)\w*\s+)?{_ART}(?P<cosa>volume|luminosit[aà])"
    rf"{_SU_PC}\s+(?P<come>a|al|all'|di)\s*{_QUANTO}{_IN_FONDO}")
_VELOCE_PIU_MENO = re.compile(
    rf"(?i){_PRIMA_PAROLA}{_MI_PUOI}(?P<verbo>alza|alzare|aumenta|aumentare|abbassa|abbassare|diminuisci|diminuire)\s+(?P<po>un\s+po'?\s+)?"
    rf"{_ART}(?P<cosa>volume|luminosit[aà]|audio)(?P<po2>\s+un\s+po'?)?{_SU_PC}(?:\s+di\s+(?P<n>\d{{1,2}})\s*(?:%|per\s*cento)?)?{_IN_FONDO}")
_VELOCE_BLOCCA = re.compile(rf"(?i){_PRIMA_PAROLA}{_MI_PUOI}(?:blocca|bloccare)\s+{_ART}(?:mio\s+)?(?P<cosa>pc\s?\d*|computer|schermo|portatile)"
                            rf"{_SU_PC}{_IN_FONDO}")
_VELOCE_SCHERMO = re.compile(rf"(?i){_PRIMA_PAROLA}{_MI_PUOI}(?:spegni|spegnere)\s+(?:lo\s+schermo|il\s+monitor){_SU_PC}{_IN_FONDO}")
_VELOCE_BATTERIA = re.compile(
    rf"(?i){_PRIMA_PAROLA}(?:quant[ao]\s+(?:batteria|carica)\s+(?:ha|c'è|c'e'|resta|rimane|gli\s+resta)|a\s+quanto\s+(?:sta|è|e')\s+la\s+batteria|"
    rf"(?:livello\s+)?batteria)(?:\s+(?:il|del|al|nel)\s+(?:mio\s+)?(?P<pc>pc\s?\d*|computer|portatile))?{_IN_FONDO}")
# «Quanto spazio libero ho sul disco C?», «quanta RAM ha questo computer?»: lo sa il PC, senza AI. Se parla di Drive, del telefono o di altro non e' questa.
_DIMMI = r"(?:(?:mi\s+)?(?:dici|puoi\s+dire|sai\s+dire|dimmi|controlla|guarda|vedi)\s+)?"
_VELOCE_DISCO = re.compile(
    rf"(?i){_PRIMA_PAROLA}{_DIMMI}(?=.*\b(?:liber|disponibil|rimast|rest|riman|ancora|disco|hard|ssd))(?:quant[oi]\s+(?:spazio|gb|giga(?:byte)?)|spazio)(?:\s+(?:libero|liberi|disponibil[ei]))?"
    rf"(?:\s+(?:di\s+spazio|mi|ci|gli|ho|ha|c'è|c'e'|c'ho|sono|resta(?:no)?|rimane|rimangono|è|e'|rimast[oi]|ancora|di|liber[oi]|disponibil[ei]))*"
    rf"(?:\s+(?:sul|nel|su|in|del|nell'|sull')\s*(?:mio\s+)?(?:(?:disco|hard\s*disk|ssd)(?:\s+(?:fisso|rigido|locale))?(?:\s+\(?(?P<disco>[a-z])\)?:?)?|(?P<pc>pc\s?\d*|computer|portatile|mac|notebook)))*{_IN_FONDO}")
_VELOCE_COMPUTER = re.compile(
    rf"(?i){_PRIMA_PAROLA}{_DIMMI}(?:(?P<ram>quant[ao]\s+(?:memoria\s+)?ram|quanta\s+memoria\s+ram)|(?:che|quale)\s+(?:(?P<processore>processore|cpu)|(?P<video>scheda\s+(?:video|grafica)|gpu)|"
    rf"(?P<sistema>(?:versione\s+(?:di|del)\s+)?(?:windows|macos|sistema\s+operativo))|(?P<tutto>computer|pc\b|mac\b))|(?P<acceso>da\s+quanto(?:\s+tempo)?)|(?:qual[ie]\s+sono\s+)?(?P<tutto2>le\s+caratteristiche))"
    rf"(?:\s+(?:ho|ha|c'è|c'e'|è|e'|c'ho|monta|installat[oa]|acceso|accesa|ho\s+io|di))*(?:\s+(?:sul|nel|su|in|del|il)?\s*(?:(?:mio|questo)\s+)?(?P<pc>pc\s?\d*|computer|portatile|mac|notebook|questo))?{_IN_FONDO}")
_VELOCE_MUTO = re.compile(
    rf"(?i){_PRIMA_PAROLA}{_MI_PUOI}(?:(?P<si>metti(?:lo)?\s+(?:in\s+|il\s+)?muto|muto|silenzia(?:re)?(?:\s+{_ART}(?:pc\s?\d*|computer|audio))?|"
    rf"(?:togli|spegni|disattiva)\s+(?:l'\s*audio|il\s+suono|il\s+volume))|(?P<no>(?:riattiva|riaccendi|accendi|rimetti)\s+(?:l'\s*audio|il\s+suono)|"
    rf"togli\s+il\s+muto)){_SU_PC}{_IN_FONDO}")
# «Metti il PC in modalita' scura», «passa Windows al tema chiaro»: il computer va nominato (senza, puo' voler dire Jack o un sito).
_VELOCE_TEMA = re.compile(rf"(?i){_PRIMA_PAROLA}{_MI_PUOI}(?P<verbo>mett|attiv|abilit|impost|pass|port|cambi|us|togli|toglier|disattiv|disabilit)(?:i|a|ere|are|e)?\s+(?P<resto>.{{8,70}}?){_IN_FONDO}")
_TONO = re.compile(r"(?i)\b(?:(?:modalit[aà]'?|tema|aspetto|modo)\s+(?:(?P<scuro>scur[oa]|notte|notturn[oa]|ner[oa]|dark)|chiar[oa]|giorno|bianc[oa]|light)|(?P<dark>dark)\s+(?:mode|theme)|light\s+(?:mode|theme))\b")
_NOME_DEL_PC = re.compile(r"(?i)\b(?P<pc>pc\s?\d*|computer|portatile|windows(?:\s+1\d)?|mac|linux|ubuntu)\b")
_PAROLINE = re.compile(r"(?i)\b(?:il|lo|la|l|del|dal|dallo|dello|sul|sullo|nel|al|di|da|su|a|in|con|mio|tutto|questo|anche)\b|[\s']+")
# «scrivi a Ennio: ciao», «manda un messaggio su WhatsApp a Mamma "arrivo tardi"»: solo coi due punti o tra virgolette, dove
# non c'e' dubbio su dove finisce il nome e comincia il testo.
_VELOCE_MESSAGGIO = re.compile(
    rf"(?is){_PRIMA_PAROLA}{_MI_PUOI}(?:(?:apri|vai\s+su|entra\s+(?:in|su))\s+whatsapp\s*(?:,|e|,\s*e)\s+)?(?:scriv(?:i|ere)|mand(?:a|are)|invi(?:a|are))\s+"
    rf"(?:(?:un\s+)?(?:messaggio|whatsapp|messaggio\s+whatsapp|messaggio\s+su\s+whatsapp)\s+)?(?:su\s+whatsapp\s+)?(?:(?:ad?|al|alla|allo)\s++|all')"
    rf"(?P<a>[^:«»“”\"\n,]{{2,40}}?)(?:\s+(?:su|con|via|tramite)\s+whatsapp)?(?:\s*:\s*|\s+(?=[«“\"]))(?P<testo>\S.{{0,1500}})$")
_NON_ALLA_LETTERA = re.compile(r"(?i)^(?:di(?:gli|lle|'|)\s|che\s|di\s+\w+(?:re|rmi|rlo|rla)\b|chiedi(?:gli|le)?\b|saluta|ringrazia|avvisa|se\s+pu|un\s+messaggio|una\s+"
                               r"(?:frase|risposta|scusa)|qualcosa|auguri\s+di|gli\s+auguri)")
# «Scrivi a Marco: ciao e poi scrivi a Luca: ok»: sono due messaggi, e il primo non finisce con le parole del secondo (25/12/2026). Li fa il modello, uno per volta.
_ANCHE_A_UN_ALTRO = re.compile(
    r"(?i)(?:[,;.!?\n]|\be\b|\bpoi\b)\s{0,5}(?:(?:e|ed|poi|infine|dopo|invece|anche)\s{1,5}){0,3}(?:(?:scriv(?:i|ere)|mand(?:a|are)|invi(?:a|are)|rispond(?:i|ere)|di['’]?)\s{1,5}(?:un\s{1,5}messaggio\s{1,5})?)?"
    r"(?:(?:ad?|al|alla|allo)\s{1,5}|all['’])[^\W\d_][^\s:]{1,30}(?:\s[^\s:]{1,20}){0,2}\s{0,3}:(?!\d)|"
    r"(?:[,;.!?\n]|\be\b)\s{0,5}(?:e\s{1,5})?(?:poi|dopo|infine)\s{1,5}(?:scrivi|manda|invia|rispondi|chiama|avvisa|chiudi|apri|spegni)\b|[;.\n]\s{0,5}(?:scrivi|manda|invia|rispondi)\s{1,5}(?:ad?|al|alla|allo|all['’])\b")
_ALTRO_CANALE = re.compile(r"(?i)\b(?:mail|e-?mail|telegram|sms|messenger|instagram|teams|outlook|gmail|slack|discord|linkedin)\b")
# «Scrivi a Mamma domani: auguri», «… alle 10:30 che arrivo», «manda a Marco https://…»: una chat «Mamma domani», «Mamma alle 10» o «Marco https» non c'e' (25/12/2026). Ci pensa il modello.
_NON_NEL_NOME = re.compile(r"(?i)\b(?:domani|dopodomani|stasera|stamattina|oggi|adesso|ora|subito|pi[uù]\s+tardi|alle|verso\s+le|quando|appena|https?)\b")


_NOMI_NOTI = APRIBILI | {"opera", "brave", "browser", "photoshop", "acrobat", "obs", "terminale", "vs code", "visual studio code", "foto",
                         "orologio", "messenger", "x", "la posta", "posta", "notepad", "skype", "itunes", "claude"}


def _nome_noto(cosa: str) -> bool:
    """«whatsapp», «la calcolatrice», «la finestra di X», «questa finestra»: si capisce cosa chiudere senza pensarci. «Il
    server» no: potrebbe essere una finestra dell'editor che si chiama cosi'."""
    c = " ".join(cosa.lower().replace("’", "'").split())
    if re.match(r"^(?:(?:la|questa)\s+)?(?:finestra|scheda|pagina)\b", c):
        return True
    return re.sub(r"^(?:l'app(?:\s+di)?|app|il\s+sito\s+di)\s+|^(?:il|lo|la|i|gli|le)\s+|^l'", "", c) in _NOMI_NOTI


def _valore(n: str) -> int:
    n = n.lower().replace("à", "a")
    return {"zero": 0, "meta": 50, "massimo": 100, "minimo": 0}.get(n) if not n.isdigit() else int(n)


def _su_un_sito(a: str) -> bool:
    """«Scrivi all'albergo su booking.com: arriviamo alle 22», «… al venditore su Subito: …», «… a info@faro.test: …»: il messaggio si scrive li', e una chat che si chiama cosi' non c'e' (30/12/2026)."""
    from . import lavoro_pc   # solo qui: si appoggia a tante altre
    return bool("@" in a or lavoro_pc._INDIRIZZO.search(a) or re.search(rf"(?i)\s(?:su|sul|sulla|dal|tramite|attraverso|via)\s+(?:il\s+|la\s+|lo\s+)?(?:(?:sito|portale|pagina|forum|piattaforma|profilo|annuncio)\b|{lavoro_pc._SITI})", a))


def veloce(messaggio, lingua_app: str = "") -> dict | None:
    """Un comando semplice e chiaro («chiudi WhatsApp», «volume al 30», «scrivi a Mamma: arrivo»), da fare subito senza passare
    dal modello; None se c'e' anche solo un dubbio: allora ci pensa il modello come sempre. Un messaggio da mandare si capisce anche
    in altre lingue (messaggi_lingue), e allora c'e' anche «lingua»."""
    if not isinstance(messaggio, str):
        return None
    if lingua_app in ("es", "pt"):   # «manda a Marta: …» si scrive come in italiano, e «manda a foto: …» in portoghese non e' una persona
        if altrove := messaggi_lingue.comando(messaggio, lingua_app):
            return altrove
        if re.match(r"(?i)\W{0,3}manda", messaggio):
            return None
    t = " ".join(messaggio.replace("’", "'").split())
    m = _VELOCE_MESSAGGIO.match(messaggio.replace("’", "'").strip()) if len(messaggio) < 1700 else None
    if m and not _ALTRO_CANALE.search(messaggio[:m.start("testo")]) and not _su_un_sito(m["a"]):
        a, testo = " ".join(m["a"].split()), m["testo"].strip()
        if testo[:1] in "«“\"" and testo[-1:] in "»”\"" and len(testo) > 2:
            testo = testo[1:-1].strip()
        elif re.search(r"[«»“”]|^\"|\"$", testo):  # virgolette a meta': dopo c'e' altro da fare («... e dimmi se risponde»)
            return None
        gruppo = bool(re.match(r"(?i)^(?:il\s+)?gruppo\s+", a))
        a = re.sub(r"(?i)^(?:(?:il|la|lo)\s+)?(?:gruppo|contatto|chat(?:\s+di)?)\s+", "", a).strip()
        if a and testo and len(a.split()) <= 4 and not _NON_ALLA_LETTERA.match(testo) and not _ANCHE_A_UN_ALTRO.search(testo) and not re.search(
                r"(?i)\b(?:mi[oa]|tu[oa]|su[oa]|tutti|chi|quell[oaie]|questo|mano|macchina|voce|parte|e|o)\b", a) and not _NON_NEL_NOME.search(a):
            return {"fa": "messaggio", "a": a, "testo": testo, "gruppo": gruppo, "pc": ""}
        return None
    if altrove := messaggi_lingue.comando(messaggio, lingua_app):
        return altrove
    if not t or len(t) > 110:
        return None
    pc = lambda m: re.sub(r"\s+", "", (m.groupdict().get("pc") or "")).upper() if re.search(r"\d", m.groupdict().get("pc") or "") else ""  # noqa: E731
    m = _VELOCE_LIVELLO.match(t)
    if m:
        n = _valore(m["n"])
        cosa = "volume" if m["cosa"].lower() == "volume" else "luminosita"
        if m["come"].lower() == "di":  # «abbassa il volume di 20»
            if not m["n"].isdigit():
                return None
            segno = "-" if re.search(r"(?i)\b(?:abbass|diminu)", t) else "+" if re.search(r"(?i)\b(?:alz|aument)", t) else ""
            return {"fa": "regola", "cosa": cosa, "valore": f"{segno}{n}", "pc": pc(m)} if segno and n else None
        return {"fa": "regola", "cosa": cosa, "valore": str(n), "pc": pc(m)} if n is not None and n <= 100 else None
    m = _VELOCE_PIU_MENO.match(t)
    if m:
        su = m["verbo"].lower().startswith(("alz", "aument"))
        n = m["n"] or ("5" if m["po"] or m["po2"] else "10") if m["cosa"].lower() != "luminosità" else m["n"] or (
            "10" if m["po"] or m["po2"] else "20")
        return {"fa": "regola", "cosa": "luminosita" if m["cosa"].lower().startswith("lumin") else "volume",
                "valore": ("+" if su else "-") + str(n), "pc": pc(m)}
    m = _VELOCE_MUTO.match(t)
    if m:
        return {"fa": "sistema", "cosa": "muto", "valore": "no" if m["no"] else "si", "pc": pc(m)}
    m = _VELOCE_BLOCCA.match(t)
    if m:
        quale = m["cosa"] if re.search(r"\d", m["cosa"]) else m.groupdict().get("pc") or ""
        return {"fa": "sistema", "cosa": "blocca", "pc": re.sub(r"\s+", "", quale).upper() if re.search(r"\d", quale) else ""}
    m = _VELOCE_SCHERMO.match(t)
    if m:
        return {"fa": "sistema", "cosa": "spegni_schermo", "pc": pc(m)}
    m = _VELOCE_BATTERIA.match(t)
    if m:
        return {"fa": "sistema", "cosa": "batteria", "pc": pc(m)}
    m = _VELOCE_DISCO.match(t)
    if m:
        return {"fa": "sistema", "cosa": "disco", "valore": (m["disco"] or "").upper(), "pc": pc(m)}
    if questo_computer.secca(t):
        return {"fa": "sistema", "cosa": "computer", "valore": "nome", "pc": re.sub(r"\s+", "", q[0]).upper() if (q := re.search(r"(?i)\bpc ?\d+\b", t)) else ""}
    if requisiti.domanda_secca(t):
        return {"fa": "sistema", "cosa": "computer", "valore": "", "basta": True, "pc": re.sub(r"\s+", "", q[0]).upper() if (q := re.search(r"(?i)\bpc ?\d+\b", t)) else ""}
    m = _VELOCE_COMPUTER.match(t)
    if m and (not m["acceso"] or m["pc"] and re.search(r"(?i)\bacces", t)) and (not (m["tutto2"] or m["tutto"]) or m["pc"] or re.search(r"(?i)\b(?:ho|è|e')\b", t)):
        return {"fa": "sistema", "cosa": "computer", "valore": next((k for k in ("ram", "processore", "video", "sistema", "acceso") if m[k]), ""), "pc": pc(m)}
    m = _VELOCE_APERTE.match(t)
    if m and (not m["cosa"] or m["pc"]):
        return {"fa": "aperte", "pc": pc(m)}
    m = _VELOCE_TEMA.match(t)
    if m and (tono := _TONO.search(m["resto"])) and (dove := _NOME_DEL_PC.search(resto := m["resto"].replace(tono[0], " ", 1))) \
            and not _PAROLINE.sub("", resto.replace(dove[0], " ", 1)):   # non e' rimasto nient'altro: si e' capito tutto
        scuro = bool(tono["scuro"] or tono["dark"]) != m["verbo"].lower().startswith(("togli", "disattiv", "disabilit"))
        return {"fa": "sistema", "cosa": "tema", "valore": "scuro" if scuro else "chiaro", "pc": re.sub(r"\s+", "", dove["pc"]).upper() if re.fullmatch(r"(?i)pc\s?\d+", dove["pc"]) else ""}
    m = _VELOCE_CHIUDI_TUTTE.match(t)
    if m:
        tranne = _nomi(m["tranne"] or "")
        if m["tranne"] and (not tranne or _FINE_LASCIA.search(_QUELLA_DAVANTI.sub("", m["tranne"]))):  # «tranne X e apri Y»: ci pensa il modello
            return None
        return {"fa": "chiudi_tutte", "tranne": tranne, "pc": pc(m)}
    m = _VELOCE_CHIUDI.match(t)
    if m:
        cose = [x.strip() for x in re.split(r"(?i)\s+(?:e|ed)\s+(?:anche\s+)?", m["cosa"]) if x.strip()]
        if not cose or len(cose) > 4 or any(_NON_SEMPLICE.search(x) or _NON_FINESTRA.search(x) or len(x.split()) > 5
                                            or not _nome_noto(x) for x in cose):
            return None
        return {"fa": "chiudi", "cose": cose, "senza_salvare": bool(m["senza"] or m["senza2"]), "pc": pc(m)}
    m = _VELOCE_APRI.match(t)
    if m and " ".join(m["cosa"].lower().split()) in APRIBILI:
        return {"fa": "apri", "cosa": " ".join(m["cosa"].split()), "pc": pc(m)}
    return None
