"""«Alza i prezzi del 10% e scrivi in alto che valgono dal primo febbraio»: la frase che l'utente vuole in cima (o in fondo) al foglio, e il resto della richiesta (1/1/2027).

Il PC la sa mettere senza toccare niente (scritta_nel_foglio.py); qui, sul server, si capisce se la vuole, che cosa dice e dove va; e se l'AI la sta scrivendo nella casella A1, al posto del nome della colonna, o in fondo come se
fosse un prodotto, la sua chiamata diventa quella giusta. Solo regole."""
from __future__ import annotations

import re

from .quale_riga import liscio

DA_VERSIONE = 29   # pc_strumenti.VERSIONE: da qui pc_foglio sa fare «scritta»
_METTI = r"(?:scriv|mett|aggiung|inserisc)(?:i|ici|imi|ete|eteci|ere|erci|ermi|a|ilo|ila)"
_SOPRA = r"(?:in (?:alto|cima|testa)|all['’]inizio|sopra(?: a tutto)?)"
_SOTTO = r"(?:in (?:fondo|basso)|alla fine|sotto(?: a tutto)?)"
_DEL_FOGLIO = r"(?:,? (?:al|del|nel|sul|alla|della|nella|sulla) (?:foglio|listino|tabella|file|pagina|excel))?"
_DI_QUEL_FOGLIO = (r"(?P<nel>,? (?:al|del|nel|sul|alla|della|nella|sulla) (?:foglio|listino|tabella|file|pagina|excel)(?: (?:(?:di|dei|delle|del) )?(?!(?:che|con|una?|la|il|ci|mi|scrivi|metti|aggiungi|inserisci)\b)[«\"“]?[\w.\-]{1,40}[»\"”]?"
                   r"(?: (?!(?:che|con|una?|la|il|ci|mi|scrivi|metti|aggiungi|inserisci)\b)[\w.\-]{1,30}){0,2})?)?")   # «in alto nel foglio Turni gennaio che…»
_CHE = r"che (?P<che>(?:il|lo|la|i|gli|le|un|una|dal|dalla|da|per|ogni|quest[oaie]|si|sono|non|tutt[ie]|siamo|è|e'|l['’]|nel|in|a|i prezzi|valgono|vale)\b[^;!?\n]{3,240})"
_COSA = r"(?:una? |la |il |questa |questo |l['’])?(?:scritta|frase|nota|riga|titolo|avviso|avvertenza)(?: con scritto| che dic[ea]| dove c['’]è scritto)?:? "
_NUDA = r"(?:[^.;:!?\n,«»\"“”]|[.:,](?=\d))"   # «ore 18.30» non finisce a 18
_QUALE = rf"(?:[«\"“](?P<detta>[^«»\"“”\n]{{3,300}})[»\"”]|(?P<nuda>(?-i:[A-ZÀ-Ý0-9]){_NUDA}{{2,120}}))"
_FORME = tuple(re.compile(f, re.I) for f in (
    rf"\b{_METTI} (?:(?:anche|pure|poi) )?(?P<dove>{_SOPRA}|{_SOTTO}){_DI_QUEL_FOGLIO},? (?:(?:anche|pure) )?(?:{_COSA}{_QUALE}|{_CHE}|[«\"“](?P<sola>[^«»\"“”\n]{{3,300}})[»\"”])",
    rf"\b(?P<dove>{_SOPRA}|{_SOTTO}){_DI_QUEL_FOGLIO},? (?:ci |mi )?{_METTI} (?:(?:anche|pure) )?(?:{_COSA}{_QUALE}|{_CHE}|[«\"“](?P<sola>[^«»\"“”\n]{{3,300}})[»\"”])",
    rf"\b{_METTI} (?:(?:anche|pure|poi) )?(?:{_COSA})?[«\"“](?P<detta>[^«»\"“”\n]{{3,300}})[»\"”],? (?P<dove>{_SOPRA}|{_SOTTO})\b",
    # dettato a voce, senza virgolette: «una riga in cima con scritto turni di febbraio», «in testa al foglio scrivi TURNI FEBBRAIO»
    rf"\b(?P<dove>{_SOPRA}|{_SOTTO}){_DEL_FOGLIO},? (?:con|ci (?:sia|fosse|sta|deve essere|va)|che (?:ci sia|c['’]è|dica)|mettici|metti|dove c['’]è)? ?scritt[oa]:? [«\"“]?(?P<dettata>(?:[^;:?\n«»\"“”]|:(?=\d)){{3,200}})",
    rf"\b(?:{_METTI} (?P<dove>{_SOPRA}){_DEL_FOGLIO}|(?P<dove2>{_SOPRA}){_DEL_FOGLIO},? scriv(?:i|ici|imi)):? (?P<nuda>(?-i:[A-ZÀ-Ý])(?:[^.;:!?\n,«»\"“”€]|[.:,](?=\d)){{4,120}})(?=[.;!?\n]|, |$)",
    r"\b(?:write|add|put|insert) (?P<dove>at the (?:top|bottom)|on top)(?: of the (?:sheet|table|file))?:? (?:that (?P<che>[^;!?\n]{3,240})|[«\"“](?P<detta>[^«»\"“”\n]{3,300})[»\"”])",
    r"\b(?:write|add|put|insert) (?:the (?:title|note|line) )?[«\"“](?P<detta>[^«»\"“”\n]{3,300})[»\"”],? (?P<dove>at the (?:top|bottom)|on top)\b"))
_NEL_DOCUMENTO = re.compile(r"\b(?:word|lettera|docx?|mail|messaggio|sito|pagina web|presentazione)\b", re.I)
_E_UNA_SCRITTA = re.compile(r"\b(?:scritta|frase|nota|titolo|avviso|avvertenza|con scritto|che dic[ea]|title|note)\b", re.I)


# ---- la vuole davvero? «Non serve che scrivi in alto che…», «ti avevo chiesto di scrivere in alto che…: adesso toglilo»

_NEGATA = re.compile(r"\b(?:non|senza|evit\w{1,6}|mai|nemmeno|neanche|neppure|n[eé]|nè|inutile|vietato|smett\w{1,6}|basta con|invece di|al posto di|anzich[eé]|piuttosto che|prima di|come (?:faccio|si fa|posso|potrei|fare)|(?:ho|hai|avevo|avevi|avevamo|abbiamo|avete)(?: \w{1,12}){0,2} \w{1,14}(?:to|so)"
                     r"|ha(?:nno)? fatto (?:bene|male)|don['’]?t|do not|doesn['’]?t|never|without|no need|stop|instead of|rather than|asked|told)\b", re.I)
_ANZI_SI = re.compile(r"\bnon (?:(?:ti|vi|te lo|si) )?(?:dimentic|scord|manc)\w{1,8}|\bnon solo\b|\bse non (?:(?:ti|vi|le) (?:dispiace|secca|pesa|costa)|è un problema)|\bbasta che\b", re.I)   # «non dimenticarti di scrivere» vuol dire scrivilo
_NEGATA_LI = re.compile(r"(?:^|\W)(?:non|senza|mai|né|nè|don['’]?t|do not|never|se|quando|perch[eé]|come mai|ogni volta(?: che)?|if|when|why)(?: (?:mi|ci|lo|la|li|le|ti|vi|si|gli|ce|me|te|più|mai|anche|poi|tu|io|devi|dovevi|you|ever)){0,4} ?$", re.I)
_LEGATA = re.compile(r"(?:^|\W)(?:che|di|a|ad|né|nè|to)(?: (?:\w{1,12})){0,2} ?$", re.I)
_NEANCHE_QUESTA = re.compile(r"\bnon (?:voglio|vorrei|serve|occorre|bisogna|devi|dovevi|importa|c['’]è bisogno|è (?:necessario|il caso))\b[^,;:.!?]{0,120} (?:e|ed|o|né|nè)(?: (?:che|tu|poi)){0,2} ?$", re.I)
_NON_ADESSO = re.compile(r"\b(?:ogni volta|di solito|d['’]ora in (?:poi|avanti)|da oggi in (?:poi|avanti)|mentre|oltre a (?:\w+ )?$|quando (?!(?:hai|avrai|puoi|riesci|finisci|vuoi|è tutto|sono tutt[ie])\b)|whenever|every time|if (?!you (?:can|could)|possible))|\bse (?!(?:non )?(?:c['’]è già|ci sta|manca|puoi|riesci|vuoi|potresti|ti (?:va|dispiace|secca|pesa|costa)|c['’]è (?:posto|spazio)|è possibile|possibile|è un problema)\b)", re.I)   # «se costano piu' di 50 euro scrivi…»: prima bisogna guardare
_TE_LO_CHIEDE = re.compile(r"\b(?:puoi|potresti|potrebbe|riesci|riusciresti|vuoi|ti (?:va|dispiace|chiedo)|can you|could you|would you)\b", re.I)
_RIPENSATA = re.compile(r"^[\s,.;:!]{0,4}(?:no[,. ]{1,3})?(?:anzi|come non detto|lascia (?:stare|perdere)|no,? (?:aspetta|scusa))\b", re.I)
_C_E_GIA_SCRITTO = re.compile(r"\b(?:in alto|in cima|in testa|sopra|in fondo|in basso)\b[^.;!?\n]{0,30} c['’]è (?:già |ancora )?scritto|\bc['’]è (?:già |ancora )?scritto\b[^.;!?\n]{0,60}\b(?:in alto|in cima|in testa|sopra|in fondo|in basso)\b|\bc['’]è scritto (?:già|ancora)", re.I)
_AL_POSTO = re.compile(r"\b(?:al posto|invece|in sostituzione) d\S{1,6} (?!\w{1,14}[aei]re\b)|\bsostitui\w{2,6} |\bcambia(?:mi)? (?:la (?:scritta|frase|riga|nota)|il titolo|l['’]avviso)", re.I)


def _la_vuole(davanti: str, pezzo: str, scritto: bool, domanda: bool) -> bool:
    """davanti: quello che viene prima di «scrivi in alto…»; pezzo: quello. Nel dubbio no: allora decide l'AI, che legge tutto."""
    frase = re.split(r"[.;!?\n](?=\s|$)", davanti)[-1][-400:]
    frase = _ANZI_SI.sub(" ", frase)
    if _NEGATA_LI.search(frase) or _NEANCHE_QUESTA.search(frase):
        return False
    a_lui = re.search(r"\b(?:scriv|mett|aggiung|inserir?)er(?:e|ci|mi)\b", pezzo, re.I) or scritto
    if _NON_ADESSO.search(frase):
        return False
    if not a_lui and not _LEGATA.search(frase):   # «…scrivi»: un ordine, e il «non» di prima e' di un'altra cosa
        return True
    vicino = re.split(r"[,:(]| (?:e|ed|ma|però|poi|invece|quindi) ", " " + frase)[-1]
    if re.fullmatch(r"(?:\s|\b(?:che|di|a|ad|tu|né|nè|to|anche|poi)\b){0,12}", vicino, re.I):   # «…, che scrivi»: chi lo regge sta prima
        vicino = frase
    return not _NEGATA.search(vicino) and (not domanda or bool(_TE_LO_CHIEDE.search(vicino)))


_LA_CHIEDE = re.compile(rf"\b(?:{_METTI}|vorrei|voglio|vogliamo|devono|deve|ci vuole|serve|servirebbe|fai|fammi|crea\w{{0,4}}|prepara\w{{0,4}})\b|\b(?P<altro>(?:togli|lev|elimin|cancell|rimuov|spost|cambi|modific|corregg|sostitu|aggiorn|rinomin|trov|legg|guard|copi|lasci|cerc)\w{{1,8}})\b", re.I)
_QUELLA_CHE_C_E = re.compile(r"\b(?:cambi|togli|lev|elimin|cancell|rimuov|spost|modific|corregg|sostitu|aggiorn|rinomin)\w{1,8}?(?:lo|la|li|le)\b", re.I)


def _nuova(davanti: str, pezzo: str, dopo: str) -> bool:
    """«…in alto con scritto X»: una riga da mettere, o una che c'e' gia' («togli la riga in alto con scritto X», «in cima ci sta scritto X, cambialo»)?"""
    if _QUELLA_CHE_C_E.search(dopo):
        return False
    if re.search(r"\b(?:ci (?:sia|fosse|deve essere|va)|mettici|metti)\b[^\n]{0,3}scritt", pezzo, re.I):
        return True
    verbi = list(_LA_CHIEDE.finditer(re.split(r"[.;!?\n](?=\s|$)", davanti)[-1][-400:]))
    return bool(verbi) and not verbi[-1]["altro"]


# ---- dove finisce: «…valgono dal primo febbraio e cancella la riga di Bruno» sono due cose, «…aggiornata e controllata da Ada» una

_STACCO = re.compile(r"(?:[,:(]| [–-])? (?:e|ed|ma|però|poi|quindi|infine|dopodich[eé]|and|then|but)(?: (?:poi|dopo|anche|infine|inoltre|quindi|subito|adesso|ora|magari|then|also)){0,2} |[,:] (?:(?:anche|inoltre|dopo) )?", re.I)
_PRONOMI = r"(?:lo|la|li|le|ne|mi|ci|gli|melo|mela|meli|mele|celo|cela|celi|cele|glielo|gliela|glieli|gliele)"
_TUO = (r"(?:togli|metti|scrivi|aggiungi|inserisci|rimuovi|apri|chiudi|correggi|riempi|leggi|sostituisci|converti|unisci|dividi|spedisci|riscrivi|rispondi|trascrivi|nascondi|condividi|tieni|rendi|pulisci|ingrandisci|rifai|fai|rimetti|riduci)")
_COME_UN_ALTRO = (r"(?:salva|manda|invia|stampa|cancella|elimina|sposta|aggiorna|arrotonda|ordina|riordina|colora|evidenzia|cambia|modifica|aumenta|alza|abbassa|controlla|verifica|prepara|crea|copia|lascia|calcola|conta|segna|sistema|formatta|rinomina|duplica|archivia|confronta|incolla|raggruppa|centra|allarga"
                  r"|esporta|sottolinea|sconta|rincara|applica|moltiplica|somma|raddoppia|dimezza|scarica|avvisa|aggiusta|mostra)")   # «salva» e' anche «lui salva»
_ORDINE = re.compile(rf"(?:{_TUO}|fa['’]|dimmi|dammi|fammi|fanne|fall[oaie]|dillo|(?:{_TUO}|{_COME_UN_ALTRO}|da){_PRONOMI})(?!\w)(?<!dalle)(?<!dagli)(?<!dalla)(?<!dalli)", re.I)
_DUBBIO = re.compile(rf"{_COME_UN_ALTRO}(?!\w)", re.I)
_DI_LEI = re.compile(r"(?:tolga|metta|scriva|aggiunga|apra|chiuda|inserisca|rimuova|corregga|faccia|mi (?:dica|faccia|mandi|dia)|(?:salv|mand|cancell|elimin|aggiorn|spost|invi|stamp|ordin|color|cambi|alz|abbass|controll|prepar|arrotond|lasc|cre)i)(?!\w)", re.I)
_NON_UN_VERBO = re.compile(r"(?:^|\W)(?:il|la|le|lo|i|gli|un|una|uno|di|a|da|in|con|su|per|tra|fra|[dns]?[ae]i|[dns]?[aeu]l|[dns]?[ae]ll[aeo]|[dns]?[ae]gli|ogni|quest[aoe]|quell[aoe]|quel|nostr[aoe]|su[ao]|e|ed|o|che|non|si) $", re.I)   # «la stampa», «alla mostra»: qui sono cose
_FA_QUALCOSA = re.compile(rf"(?<= )(?:{_COME_UN_ALTRO}|consegna|porta|spedisce|scrive|mette|toglie|chiama|risponde|apre|chiude|legge|tiene|fa)(?= (?:il|lo|la|i|gli|le|un|una|tutt[oaie]|ogni|(?-i:[A-ZÀ-Ý])\w{{1,20}})\b)", re.I)
_ORDINE_SCIOLTO = re.compile(rf"(?<= )(?:{_TUO}|(?:{_TUO}|{_COME_UN_ALTRO}){_PRONOMI}|{_COME_UN_ALTRO}(?= (?:il|lo|la|i|gli|le|un|una|tutt[oaie]|quell[oaie]|(?-i:[A-ZÀ-Ý])\w{{1,20}})\b| l['’]))\b", re.I)
_HA_IL_SUO_VERBO = re.compile(r"\b(?:è|sono|siamo|sarà|saranno|vale|valgono|scade|scadono|parte|partono|costa|costano|resta|restano|hanno|ha|abbiamo)\b", re.I)
_ANCHE_NOMI = re.compile(r"(?:stampa|copia|conta|modifica|verifica|sistema|mostra|somma|scarica)\b\s{0,3}(?:$|[,.;:]|(?:d[ei]|del|dell['’a]|dello|dei|degli|delle)\b)", re.I)   # «Ufficio vendite e stampa»
_ANCHE_LE_COSE = re.compile(r"(?:cambia|aumenta|conta|segna|mostra|lascia|raddoppia|dimezza|aggiorna|prepara|ordina|controlla)\b", re.I)   # «il listino e' provvisorio e cambia a marzo»
_ROBA_DEL_FOGLIO = re.compile(r"\w{1,14} (?:anche |pure |tutt[oaie] )?(?:(?:il|lo|la|i|gli|le|l['’]|tutt[ie] (?:i|le)) ?(?:fil[ea]s?|fogli\w|listin\w|document\w|tabell\w|rig[ah]e?\w?|colonn\w|casell\w|cell\w|total\w|prezz\w|numer\w|nom[ie]\w?|turn\w|dat[aie]|form\w+|tutto)|tutto\b|per \w|in ordine|chi\b|quant[oaie]\b|quell[oaie]\b|(?-i:[A-ZÀ-Ý])\w)", re.I)
_PIU_D_UNO = re.compile(r"\b(?!(?:pi|m|tele|buo|do|no|suo|to|itali|lont|um|div|mil|stef|urb|br|gr|v|s|str|vol|gabbi|artigi|anzi|veter|giuli|luci|adri|rom|tosc|napolet|pad|quotidi|abband|patr|sovr|crist|afric|americ)(?:ano|ono|no)\b(?<!\bsono))(?:sono|siamo|hanno|vanno|stanno|fanno|saranno|\w{2,14}(?:ano|ono|iamo|anno))\b", re.I)
_UNA_COSA = re.compile(r"(?:(?:il|lo|la|i|gli|le|l['’]|quest[oaie]|un|una|un['’]|ogni|tutt[oi]) ?){0,2}(?:nuov[oaie] )?(?:listin|fogli|file\b|elenc|tabell|list[ae]\b|prezz|cost[oi]\b|total[ei]\b|turn[oi]\b|orari[oi]?\b|cors[oi]\b|document|bozz|version|iva\b|scont[oi]\b|offert|promozion|consegn|spedizion|pagament"
                       r"|iscrizion|quot[ae]\b|torne|calendari|programm|registr|inventar|ingress|incontr|riunion|dat[aio]\b|scadenz|import|sald[oi]\b|cont[oi]\b|fest[ae]\b|gar[ae]\b|visit|merc[ei]|ordin[ei]\b|garanzi|validit|cifr|numer|contribut|tariff|abbonament|material|stagion|period)"
                       r"|(?:non )?(?:è|e'|era|sarà|vale|scade|costa|parte|manca|c['’]è|si)\b", re.I)
_DI_QUALCUNO = re.compile(r"\b(?:chi|che|cui|dove|quando|se)(?: \S{1,20}){1,4}$|\b(?:lo|la|li|le|ci|ne|l['’]) ?\w{1,12}[aeò] (?-i:[A-ZÀ-Ý])\w{1,20}$", re.I)   # «…quelli che Ada controlla e aggiorna», «li fa Ada e manda…»
_DI_SOLITO = re.compile(r"\w{1,14}(?: \S{1,16}){0,4} (?:ogni|sempre|di solito|spesso|da sol[oa])\b", re.I)
_A_CHI_LEGGE = re.compile(r"\b(?:se|quando|tu|ricordati|ricorda|devi|puoi|ogni volta|prima)\b", re.I)
_INFINITI = r"(?:tocc|cambi|modific|spost|cancell|elimin|alter|rovin|mescol|aggiung|togli|mett|scriv|riscriv|mand|salv|stamp|muov|dimentic|scord|perd|cre|ordin|color|arrotond|rinomin|f)\w{0,2}?(?:[aei]re|[aei]r(?:lo|la|li|le|mi|ci|ti|ne|gli|melo|mela))\b"
_NON_FARE = re.compile(rf"non (?:(?:mi|ci|lo|la|li|le|me|ne|gli) ){{0,2}}{_INFINITI}|(?:don['’]?t|do not) \w", re.I)
_IL_RESTO = re.compile(rf"(?:tutto )?(?:il resto|le altre(?: \w{{1,12}})?|gli altri(?: \w{{1,12}})?|i prezzi|i nomi|i colori) (?:(?:lasci\w{{1,6}}|com['’]è|così com|tienil\w|tienile)|non {_INFINITI}|(?P<boh>(?:rest|riman|rimang)\w{{1,4}} (?:com|così|ugual|invariat|ferm)|ugual|invariat|va bene|vanno bene))", re.I)
_ALTRO_POSTO = re.compile(r"(?:in fondo|in basso|in cima|in alto|in testa|sotto|sopra|alla fine|all['’]inizio|at the (?:top|bottom))\b(?! (?:del|di|dell\w{0,2}|dei|delle|della|a|i|gli|le|ai|agli|alle) ?(?:\d|mes|ann|giorn|settiman|cors|stagion|lezion|ser|turn))", re.I)
_COLORI = r"(?:ross[oa]|blu|verde|ner[oa]|giall[oa]|arancio\w{0,3}|azzurr[oa]|viola|bianc[oa])"
_SCRITTURA = r"(?:grassetto|corsivo|maiuscol[oaie]|stampatello|neretto)"
_ASPETTO = re.compile(rf"(?:(?:scritt[oa]|tutt[oa]|bell[oa]|ben|magari|anche|possibilmente|mess[oa]) ){{0,2}}(?:(?:in|con il|col|con un|con) )?(?:(?:il |un )?(?:carattere|caratteri|colore|sfondo|testo|evidenziat[oa]|sottolineat[oa]|centrat[oa]|visibile|in evidenza|evidenza|{_COLORI}|{_SCRITTURA})(?: (?:più |molto )?(?:grand[ei]|piccol[oi]|chiar[oa]|scur[oa]|{_COLORI}|visibile))?|grande|ben visibile|(?:un po['’]? )?più (?:grande|grosso|piccolo|visibile|in grande))(?=\s*(?:$|[,.;)]|(?: e| ed|,) ))", re.I)
_ASPETTO_IN_FONDO = re.compile(rf" (?:(?:scritt[oa]|tutt[oa]) )?in (?P<come>{_SCRITTURA}|{_COLORI})(?:(?:,| e| ed) (?:in )?(?:{_SCRITTURA}|{_COLORI}|centrat[oa]|grande)){{0,3}}$", re.I)
_PIU_GRANDE = re.compile(r" (?:(?:a|in|con)(?: (?:il|un|dei|i))? (?:caratter[ei]|lettere|sfondo|color[ei]|scritta|testo|font)(?: (?:più|molto|di|tutt[oaie]|ben|color|sfondo))?(?: \w{3,14}){0,3}|in (?:grande|evidenza|alto a (?:destra|sinistra)))$", re.I)
_COME_FARLO = re.compile(r"(?:,| e| ed|^)? ?\b(?:su (?:due|tre|più|una sola|un['’]unica) rig(?:a|he)|nell[ae] (?:(?:prima|seconda|terza|ultima) )?(?:riga|righe|casella|cella|colonna)|in (?-i:[A-Z]{1,2}\d{1,3})\b|(?:prima|sopra|sotto|davanti|accanto) (?:de|a)(?:i|gli|lle|lla|l|ll['’]) ?(?:nom|tabell|intestazion|colonn|dat[io]|titol|righ?|prim|tutt|prezz|elenc)\w{0,4}"
                         r"|(?:la|alla|con la|dalla) data (?:di oggi|odierna|di adesso)|come (?:nel|nell['’]|nella|negli|quell[oaie]|hai fatto|abbiamo fatto|l['’]altr[oa]|ti ho|ti avevo|da|al) ?|(?:al posto|invece) d\w{0,4}['’]? ?(?:quell[oaie]|quest[oaie]|la scritta|il titolo|la frase|la riga)"
                         r"|se (?:non )?(?:c['’]è già|ci sta|ci stanno|manca|puoi|riesci|vuoi|ti va|c['’]è (?:posto|spazio)|ci sono|te la senti)|solo se|(?:quando|appena|dopo che|una volta che) (?:hai|puoi|finisci|salvi|riesci|vuoi|abbiamo)|d['’]ora in poi|ogni volta che|(?:e|ed|,|ma) (?:di|a) (?:non )?\w{2,12}[aei]r(?:e|[lmtc][oaie]|gli|ne)|data di oggi)\b", re.I)   # «…su due righe», «…con la data di oggi»: e' come farla, non che cosa dire
_ALTRE_RIGHE = re.compile(r"(?:,| e| ed| poi) (?:un[ao]?|il|lo|la|i|gli|le|l['’]) ?(?!\w{1,12} (?:è|sono|sta|stanno)\b)[^,;]{2,50} (?:in fondo|in basso|in cima|in alto|sotto|sopra|accanto|di fianco|di lato)$", re.I)   # «…e il totale delle ore in fondo»
_LO_DICE = re.compile(r"(?:\b(?:sono|è|siamo|era|erano|resta\w{0,3}|scritt[oaie]|segnat[oaie]|evidenziat[oaie]|indicat[oaie]|colorat[oaie]|mess[oaie]|andat[oaie]|quell[oaie]|righe|riga|voci|voce|nomi|nome|caselle|celle|numeri|date|conti|conto|bilancio|vestit[oaie])|\w{2,12}[aiu]t[oaie])$", re.I)
_SENZA_TOCCARE = re.compile(rf",? senza {_INFINITI}(?: (?P<che>.{{0,60}}))?", re.I)
_COSI_SI_VEDE = re.compile(r",? (?:in modo (?:che|da)|così|cosi) (?:\S{1,12} ){0,3}?(?:ved|legg|sann|sapp|capi|not)\w{1,6}\b", re.I)
_CORTESIA = re.compile(r"[,.]? (?:e )?(?:grazie(?: mille| tante)?|per (?:favore|piacere|cortesia)|mi raccomando|va bene|ok(?:ay)?|capito|chiaro|intesi|d['’]accordo|che (?:ne )?(?:dici|pensi)|please|thanks|thank you)[ .!]{0,3}$", re.I)
_LI_DENTRO = re.compile(r",? (?:nel|sul|nella|sulla|in|dentro al|dentro a) (?:(?P<suo>(?:mio )?(?:foglio|file) (?!di\b|che\b)\S{1,40}(?: \S{1,20}){0,2}|(?:\S{1,30} ){0,2}\S{1,60}\.xls[xm]?)|(?P<altro>(?:documento|lettera|word|mail|messaggio|presentazione)\b.{0,30}))$", re.I)
_STA_LI = re.compile(r"\b(?:sta|stanno|trov\w{1,5}|ved\w{1,5}|guard\w{1,5}|legg\w{1,5}|cerc\w{1,5}|compil\w{1,5}|segn\w{1,5}|scritt[oaie]|scriv\w{1,5}|indicat[oaie]|riportat[oaie]|elencat[oaie]|calcolat[oaie]|spiegat[oaie]|c['’]è|ci sono)\b|\b(?:sono|è)(?: (?:anche|tutt[ie]|già|solo|qui|ora|adesso)){0,2}$", re.I)   # «…i totali sono nel foglio Conti»
_ABBREVIATA = re.compile(r"(?:^|[\s(])(?:sig|sigg|sig\.ra|dott|dott\.ssa|dr|prof|prof\.ssa|ing|avv|geom|rag|arch|art|n|nr|num|pag|tel|cell|es|ca|cod|min|max|gen|feb|mar|apr|mag|giu|lug|ago|set|sett|ott|nov|dic|\w)$", re.I)


def _ordina(prima: str, dopo: str, titolo: bool, lei: bool) -> bool | None:
    """Dopo una «e» o una virgola: comincia un altro ordine? None = potrebbe («Ada prepara i turni e manda il foglio a tutti»)."""
    if _NON_FARE.match(dopo):
        return None if re.search(r"\b\w{2,14}[aei]re\b|\bsi prega", prima, re.I) else True
    if m := _IL_RESTO.match(dopo):
        return None if m["boh"] else True
    if _ALTRO_POSTO.match(dopo):   # «…, e in fondo che sono IVA esclusa»: due scritte
        return None
    if _ASPETTO.match(dopo):
        return True
    if lei and _DI_LEI.match(dopo):
        return True
    if _ORDINE.match(dopo):
        return None if _A_CHI_LEGGE.search(prima) or titolo and (_ORDINE.match(prima) or _DUBBIO.match(prima)) else True
    if m := _IN_INGLESE.match(dopo):
        if re.search(r"\b(?:we|you|they|i|who|people|customers|staff)\b", prima, re.I):
            return None
        return True if not m["boh"] or re.match(r"\w+ (?:the|all|every|it|them|this|that|column|row)\b", dopo, re.I) else None
    if not _DUBBIO.match(dopo) or dopo[:1].isupper():
        return False
    ultimo = prima.rpartition(",")[2] if "," in prima else ""
    if _ANCHE_NOMI.match(dopo) or _DI_QUALCUNO.search(prima) or _DI_SOLITO.match(dopo) or titolo and _DUBBIO.match(prima) or re.search(r"(?-i:\b[A-ZÀ-Ý])\w|\b(?:lui|lei|chi|ognuno)\b", ultimo, re.I):
        return None
    if any(not _NON_UN_VERBO.search(prima[:m.start()]) for m in _FA_QUALCOSA.finditer(prima)):   # «il magazzino prepara gli ordini e stampa le etichette»
        return None
    if _PIU_D_UNO.search(prima):   # «i turni sono definitivi e cancella…»: «cancella» non e' dei turni
        return True
    if titolo or _UNA_COSA.match(prima):
        return True if not _ANCHE_LE_COSE.match(dopo) or _ROBA_DEL_FOGLIO.match(dopo) else None
    return None


_IN_INGLESE = re.compile(r"(?:delete|remove|add|save|send|print|put|write|raise|lower|round|highlight|rename|sort|move|(?P<boh>change|update|increase|decrease|order|show|keep|leave|make|set|color|colour|create|tell))(?!\w)", re.I)


def _ordine_in_mezzo(frase: str) -> bool:
    """Dettata senza virgole: «…i turni sono definitivi cancella la riga di Bruno»."""
    for m in _ORDINE_SCIOLTO.finditer(frase):
        sua = re.split(r"[,;:]| (?:e|ed|che|ma|o|né|oppure|perché|quando|se|dove) ", frase[:m.start()])[-1]
        if _HA_IL_SUO_VERBO.search(sua) and not _NON_UN_VERBO.search(frase[:m.start()]):
            return True
    return False


def _fin_dove(frase: str, titolo: bool, lei: bool) -> int | None:
    """Quante lettere sono la frase; quello che viene dopo e' un'altra richiesta. None = non si capisce."""
    if (m := re.search(r" ?\(([^()]{2,60})\)$", frase)) and all(_ASPETTO.fullmatch(x) for x in re.split(r", | e | ed ", m[1])):
        frase = frase[:m.start()]
    fine = len(frase)
    for m in _STACCO.finditer(frase):
        if m.start() < 3 or frase.count("(", 0, m.start()) > frase.count(")", 0, m.start()):
            continue
        altro = _ordina(frase[:m.start()], frase[m.end():], titolo, lei)
        if altro is None:
            return None
        if altro:
            fine = m.start()
            break
    frase = frase[:fine]
    if m := _SENZA_TOCCARE.search(frase):
        che = (m["che"] or "").strip().lower()
        if not re.match(r"(?:\w+ )?(?:altro|il resto|l['’]altro|nient['’]altro|le altre|gli altri|la tabella|il foglio|il file|i colori|le formule|le righe|le colonne|le caselle|le celle)\b", che):
            return None   # «…si guarda senza toccare niente» puo' essere proprio la frase
        frase = frase[:m.start()]
    if m := _COSI_SI_VEDE.search(frase):
        frase = frase[:m.start()]
    while m := _CORTESIA.search(frase):
        if len(frase[:m.start()].split()) < 2:
            break
        frase = frase[:m.start()]
    if (m := _LI_DENTRO.search(frase)) and not _STA_LI.search(frase[:m.start()]):   # «…valgono da febbraio nel foglio Listino»
        if m["altro"]:
            return None
        frase = frase[:m.start()]
    if (m := _ASPETTO_IN_FONDO.search(frase)) and not _LO_DICE.search(frase[:m.start()]):
        if re.fullmatch(_COLORI, m["come"], re.I):   # «…da febbraio in rosso»: il colore, o i conti in rosso?
            return None
        frase = frase[:m.start()]
    if (m := _PIU_GRANDE.search(frase)) and not _LO_DICE.search(frase[:m.start()].rpartition(" ")[2] if titolo else ""):
        frase = frase[:m.start()]
    return None if re.search(r"\banzi\b", frase, re.I) or _COME_FARLO.search(frase) or _ALTRE_RIGHE.search(frase) or _ordine_in_mezzo(frase) else len(frase)


_DA_TITOLO = re.compile(r"\b(?:20\d\d|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|listin\w|turni|elenco|orari\w?|prezzi|bozza|calendario|presenze|spese|inventario|men[uù]|programma|riepilogo|bilancio|registro|classifica|torneo|valid\w|aggiornat\w)\b", re.I)


def chiesta(chiesto) -> dict | None:
    """{"frase", "dove", "resto": la richiesta senza quel pezzo, "prima" e "dopo": le sue due meta'}. None = non la chiede, o non si sa che cosa scrivere, o non e' sicuro: allora decide l'AI."""
    t = " ".join(str(chiesto or "")[:8000].split(" ")) if isinstance(chiesto, str) else ""
    trovate = [m for f in _FORME for m in f.finditer(t)]
    if not trovate:
        return None
    m = min(trovate, key=lambda x: (x.start(), -x.end()))
    if any(x.start() > m.end() for x in trovate):   # due scritte diverse: le fa l'AI, una per volta
        return None
    g, davanti, intero = m.groupdict(), t[:m.start()], m[0]
    dove = g.get("dove") or g.get("dove2") or ""
    in_fondo = bool(re.fullmatch(_SOTTO + "|at the bottom", dove, re.I))
    if not _la_vuole(davanti, intero, bool(g.get("dettata")), t[m.end():m.end() + 1] == "?") or _C_E_GIA_SCRITTO.search(davanti) or _AL_POSTO.search(re.split(r"[.;!?\n](?=\s|$)", davanti)[-1][-200:]):
        return None
    if g.get("dettata"):   # finisce dove finisce un «che»: al punto, o dove chiede un'altra cosa
        if not _nuova(davanti, intero[:m.start("dettata") - m.start()], t[m.start("dettata"):m.end() + 120]):
            return None
        g["che"] = g["dettata"]
    chi = next(k for k in ("detta", "sola", "nuda", "dettata", "che") if g.get(k))
    prima, inizio, fine = t[m.start():m.start(chi)], m.start(chi), m.end()
    scriv, e_una_scritta = re.search(r"\b(?:scriv|write)", intero[:inizio - m.start()], re.I), bool(_E_UNA_SCRITTA.search(prima))
    if chi == "nuda" and not scriv and re.search(r"al posto d", t[max(0, m.start() - 60):m.end()], re.I):
        return None
    if re.search(r"\briga\b(?! (?:con scritto|che dic|dove))", prima, re.I):   # «aggiungi in fondo la riga Verdolini 30 euro»: e' un'altra voce della tabella
        return None
    if not e_una_scritta and chi in ("detta", "sola", "nuda"):   # «aggiungi in fondo "Sedia pieghevole"», «metti in cima Carla Neri», «"Lampada", 25 euro»: un'altra voce, o una riga da spostare
        if not scriv and (in_fondo or re.search(r"\b(?:tabella|line)\b", prima, re.I) or chi == "nuda" and not _DA_TITOLO.search(g["nuda"])):
            return None
        if re.match(r"[\s,]{0,3}(?:(?:a|al prezzo di|con|prezzo|costa|quantità|per|at|for) )?[€$]? ?\d", t[fine:], re.I) or chi == "nuda" and re.search(r"\d ?(?:euro|pezzi|pz|kg|ore)$", g["nuda"], re.I):
            return None
    frase = g[chi]
    if chi in ("che", "dettata", "nuda"):
        for punto in re.finditer(r"\.(?=\s|$)", frase):
            if not _ABBREVIATA.search(frase[:punto.start()]):   # «il sig. Verdolini»: la frase non finisce li'
                frase = frase[:punto.start()]
                break
        intera = len(frase) == len(g[chi])
        if (quanto := _fin_dove(frase, chi != "che", bool(re.search(r"\b(?:scriva|metta)\b", intero[:inizio - m.start()], re.I)))) is None:
            return None
        frase, fine = frase[:quanto], inizio + quanto
        if intera and quanto == len(g[chi]) and re.match(r"(?<=\w)\w|\s*[«\"“]" if chi != "che" else r"(?<=\w)\w", t[fine:]):   # troppo lunga, tagliata a meta'
            return None
        if chi == "nuda" and (re.search(r" che ", frase) or _ABBREVIATA.search(frase) and t[fine:fine + 1] == "." or t[fine:fine + 1] == "," and not _ordina(frase, t[fine:fine + 200].lstrip(", "), True, False)
                              and not _STACCO.match(t[fine:fine + 40].replace(",", "", 1))):   # «Listino 2027, prezzi IVA esclusa»: dove finisce?
            return None
    frase = " ".join(frase.split()).strip(" ,.")
    if chi == "che" and not re.search(r"\bche\b.{0,200}? (?:e|ed|and) (?:che|that) ", frase, re.I):   # «…valgono da marzo e che la consegna è gratis»: sul foglio il secondo «che» non ci va
        frase = re.sub(r" (e|ed|and) (?:che|that) ", r" \1 ", frase)
    if chi == "nuda" and t[fine:fine + 1] == "!":   # «la scritta Grazie!»
        frase, fine = frase + "!", fine + 1
    if (e := _STACCO.match(t[fine:])) and _ALTRO_POSTO.match(t[fine + e.end():]) or chi == "che" and re.match(r"(?:si|ci) (?:ved|legg|cap|poss|si)\w{0,4}[ao](?:no)?\b", frase, re.I) and not scriv:   # «e in fondo «Grazie»»: due scritte; «metti in alto che si veda il totale»: non e' una frase
        return None
    if _RIPENSATA.match(t[fine:]) or re.match(r"[\s,]{0,3}(?:al posto|invece) d", t[fine:], re.I) or any(f.search(t[fine:]) for f in _FORME):
        return None
    if g.get("dettata"):   # «aggiungi una riga in cima con scritto…», «vorrei che in alto ci fosse scritto…»: il verbo e' di questa
        davanti = re.sub(rf"(?:(?:^|(?<=[.;,!?])|(?<= e)|(?<= poi))\s*(?:{_METTI}|vorrei|voglio|deve esserci)(?: [^\s.;,!?]+){{0,4}}|\b{_METTI} (?:una |la )?(?:riga|scritta|frase|nota))\s*$", "", davanti, flags=re.I)
    if g.get("che") and re.match(r"(?:valgono|sono|cambiano|partono|aumentano)\b", frase, re.I) and re.search(r"\bprezz", t[:m.start()], re.I):   # «alza i prezzi e scrivi in alto che valgono dal primo febbraio»: chi, da sola la frase non lo dice
        frase = "I prezzi " + frase
    intorno = t[max(0, m.start() - 160):m.start()].rsplit(".", 1)[-1]
    if len(frase) < 3 or _NEL_DOCUMENTO.search(intorno) and not re.search(r"\b(?:fogli|excel|listin|tabell|xls)", intorno, re.I):
        return None
    if re.match(r"(?:valgono|valide?|validi)\b", frase, re.I) and len(frase.split()) < 2:
        return None
    if nel := re.sub(r"^,? ?(?:al|del|nel|sul|alla|della|nella|sulla) \w+$", "", (g.get("nel") or ""), flags=re.I).strip(" ,"):   # «in alto nel foglio Turni»: il nome del foglio serve
        davanti = f"{davanti} {nel}"
    return {"frase": frase[:1].upper() + frase[1:], "dove": "in fondo" if in_fondo else "in cima", "resto": re.sub(r"(?:,| e| poi| ed| ma){0,8} ?(?=[.;!?](?:\s|$)|$)", "", " ".join((davanti + " " + t[fine:]).split()).lstrip(" ,.;")).strip(),
            "prima": davanti, "dopo": t[fine:]}


# ---- in quale foglio del file

_FOGLIO = r"(?:foglio|pagina|linguetta|scheda|sheet|tab)"
_NEL_FOGLIO = re.compile(rf"\b{_FOGLIO} (?:(?:di|dei|delle|del|della|dell['’]|chiamat[oa]|nominat[oa]) ?)?[«\"“'‘]?(?P<nome>[\w.\-]{{1,40}})", re.I)
_QUALUNQUE = re.compile(r"(?:excel|calcolo|che|con|e|nuov\w|in|il|la|lo|scriv\w+|mett\w+|aggiung\w+|inserisc\w+|alz\w+|cambi\w+|togli\w*|ordin\w+|calc|xlsx?|\w{1,40}\.xls\w?)$", re.I)
_IN_PIU_FOGLI = re.compile(r"\b(?:tutt[ie] (?:i|le|e due i|e due le)|ogni|nei|nelle|entramb[ie] (?:i|le)|sui|sulle) (?:due |tre )?(?:fogli\w?|pagin[ea]|linguett[ea]|sched[ea])\b", re.I)


def quale_foglio(c: dict, com_e, doc="") -> str | None:
    """Il foglio del file dove va la scritta. "" = uno solo, non serve dirlo; None = sono piu' d'uno, e non si sa quale. Mai cercarlo nella frase da scrivere: «i prezzi dei turni extra» non vuol dire il foglio «Prezzi» (1/1/2027)."""
    nome = re.split(r"[\\/]", str(doc))[-1]
    del_file = rf"{re.escape(liscio(nome))}|\b(?:file|excel|documento|cartella) (?:(?:di|dei|delle|del|della|excel) )?{re.escape(liscio(nome.rpartition('.')[0]))}\b" if nome else r"(?!)"   # «nel file turni»: non e' il foglio «Turni»
    pulito = lambda x: re.sub(r"[^\s«»\"“”/\\]{0,60}\.xls\w?\b", " ", re.sub(del_file, " ", liscio(x)))  # noqa: E731
    com_e = re.sub(r"(?m)^\[Foglio: ([^\]\n]{1,60})\]\n(?:([^\n]{0,60}\|)?)", lambda m: f"Foglio «{m[1]}»: {'colonne' if m[2] else ''}\n", str(com_e or "")[:200_000])   # letto come documento
    prima, dopo = pulito(c.get("prima") or ""), pulito(re.split(r"[.;!?\n](?=\s|$)", c.get("dopo") or "")[0])
    fogli = {n: che for n, _h, che in re.findall(r"Foglio «([^»\n]{1,60})»( \(nascosto\))?: ([^\n]*)", com_e) if not _h or re.search(rf"(?<!\w){re.escape(liscio(n))}(?!\w)", prima)}
    ne_ha_altri = re.search(r"^Altri \d+ fogli", com_e, re.M) or 1600 <= len(com_e) <= 1700
    if _IN_PIU_FOGLI.search(prima) and len(fogli) != 1:
        return None
    suoi = {p for p in re.findall(r"[^\W_]{3,}", liscio(nome.rpartition(".")[0]))}
    detti = [(m.start("nome"), m["nome"]) for m in _NEL_FOGLIO.finditer(prima) if not _QUALUNQUE.match(m["nome"])] or [(0, m["nome"]) for m in _NEL_FOGLIO.finditer(dopo) if not _QUALUNQUE.match(m["nome"])]
    if not fogli:   # non si sa com'e' fatto: il nome detto da lui, che il PC sa ritrovare
        return detti[-1][1] if detti and detti[-1][1] not in suoi else ""
    posti = []   # (detto proprio «nel foglio X»?, dove, quale)
    for n in fogli:
        suo = re.sub(r"(?<=[a-z])(?=\d)", " ?", re.escape(liscio(n).strip()))
        for testo, quanto in ((prima, 0), (dopo, -100_000)):
            posti += [(bool(re.search(rf"\b{_FOGLIO} (?:\w+ )?[«\"“'‘]?$", testo[max(0, m.start() - 30):m.start()])) or liscio(n).startswith("foglio"), m.start() + quanto, len(n), n) for m in re.finditer(rf"(?<!\w){suo}(?!\w)", testo)]
    chiari = [p for p in posti if p[0]]
    if not chiari and detti and detti[-1][1] not in suoi:   # «nel foglio turni», e si chiama «Turni gennaio»
        somigliano = [n for n in fogli if detti[-1][1] in re.findall(r"[^\W_]+", liscio(n))]
        return somigliano[0] if len(somigliano) == 1 else None if len(fogli) > 1 or ne_ha_altri else ""
    if chiari:
        ultimo = max(chiari, key=lambda p: (p[1], p[2]))
        stessa = not re.search(r"[.;!?\n](?=\s|$)", prima[max(0, ultimo[1]):])
        return ultimo[3] if stessa or len({p[3] for p in chiari}) == 1 else None
    if len(nominati := {p[3] for p in posti if p[1] >= 0}) == 1 and len(fogli) > 1:
        return nominati.pop()
    con = [n for n, che in fogli.items() if re.search(r"\bcolonn|\brig(?:a|he)\b", che)]
    return "" if len(con) < 2 and not ne_ha_altri else None


def _simile(a, b) -> bool:
    """«PREZZI VALIDI DAL 1 FEBBRAIO 2027» e «I prezzi valgono dal 1 febbraio 2027»: la stessa cosa. Di «b», la frase voluta, ci deve essere quasi tutto: «Prezzi 2027» e' il nome di una colonna."""
    p = lambda x: {q[:5] for q in re.findall(r"[^\W_]{2,}", liscio(str(x if x is not None else "")).replace("primo", "1"))} - {"il", "la", "le", "di", "da", "dal", "che", "sono", "gli", "con", "per"}  # noqa: E731
    x, y = p(a), p(b)
    return len(x) > 1 and len(x & y) >= max(2, 0.6 * len(y)) or bool(y) and _piatta(a) == _piatta(b)


def _piatta(x) -> str:
    return " ".join(re.findall(r"[^\W_]+", liscio(str(x if x is not None else ""))))


def _al_suo_posto(casella, dove: str) -> bool:
    """E' una casella dove si mette una frase cosi' (A1, o la prima riga; in fondo, la colonna A)? D2 e' il prezzo di qualcuno."""
    m = re.fullmatch(r"(?:.{1,60}!)?\$?([A-Z]{1,3})\$?(\d{1,7})", str(casella or "").strip(), re.I)
    return bool(m) and (int(m[2]) == 1 or m[1].upper() == "A" and int(m[2]) <= 3 if dove == "in cima" else m[1].upper() == "A" and int(m[2]) > 3)


def giusta(a: dict, chiesto) -> dict:
    """La chiamata dell'AI che mette quella frase in una casella o in una riga: diventa «scritta». Le altre restano come sono."""
    if a.get("che") not in ("scrivi", "aggiungi", "compila", "scritta") or not (c := chiesta(chiesto)):
        return a
    if a["che"] == "scritta":
        return {**a, "dove": a.get("dove") or c["dove"], "valore": a.get("valore") or c["frase"]}
    if a.get("quale") or a.get("tutte"):   # la nota della Tenda e' della Tenda
        return a
    if a["che"] == "scrivi":
        suo = a.get("valore")
        if a.get("casella") and not _al_suo_posto(a["casella"], c["dove"]):
            return a
    else:
        righe = a.get("righe") if isinstance(a.get("righe"), list) else []
        valori = [v for r in righe for v in (r.values() if isinstance(r, dict) else r if isinstance(r, list) else [r]) if str(v if v is not None else "").strip()]
        suo = valori[0] if len(righe) == 1 and len(valori) == 1 else None
    if not isinstance(suo, str) or not _simile(suo, c["frase"]) or _piatta(suo) != _piatta(c["frase"]) and f" {_piatta(suo)} " in f" {_piatta(c['resto'])} ":   # l'ha chiesto lui, per un altro posto
        return a
    return {"che": "scritta", "valore": suo.strip(), "dove": c["dove"], **({"foglio": a["foglio"]} if a.get("foglio") else {})}


_LISTE = ("da_fare_lei", "manca_di_sicuro", "date_pronte")


def _e_lui(chiesto, doc: str) -> bool:
    """Il foglio di cui parla: il suo nome, o una parola del suo nome, e' nella richiesta."""
    nome = re.split(r"[\\/]", doc)[-1].rpartition(".")[0]
    t = {p[:5] for p in re.findall(r"[^\W\d_]{4,}", liscio(str(chiesto or "")[:8000]))}
    return any(p[:5] in t for p in re.findall(r"[^\W\d_]{4,}", liscio(nome)))


def promessa(stato: dict, chiesto, doc: str, testo: str = "") -> None:
    """Ha guardato quel foglio: se poi risponde senza averci messo la frase, la mette l'app. Solo se e' il foglio nominato, e uno solo. testo: quello che c'e' scritto, se l'ha letto come documento."""
    if stato.get("scritta_fatta") or not str(doc).lower().endswith((".xlsx", ".xlsm")) or not (c := chiesta(chiesto)) or not _e_lui(chiesto, doc):
        return
    prima = stato.setdefault("scritta_da_mettere", doc)
    if prima != doc:   # due fogli che vanno bene: quale sia lo sa lei
        _via(stato)
        return
    from . import al_posto_suo   # solo qui: si appoggia a tante altre
    _via(stato)   # adesso che si sa com'e' fatto il file, il foglio puo' essere un altro
    if (foglio := quale_foglio(c, (stato.get("fogli_visti") or {}).get(doc) or testo, doc)) is None:   # «Prezzi» o «Turni»? Nel dubbio lo dice lei (1/1/2027: finiva nel primo)
        return
    sua = ("pc_foglio", {"file": [doc], **({"foglio": foglio} if foglio else {}), "che": "scritta", "valore": c["frase"], "dove": c["dove"]})
    al_posto_suo.promessa(stato, [sua])
    if sua not in (stato.get("manca_di_sicuro") or ()):   # anche se in quel foglio ha gia' cambiato dell'altro
        stato["manca_di_sicuro"] = [*(stato.get("manca_di_sicuro") or ()), sua]


def _via(stato: dict) -> None:
    for k in _LISTE:
        if stato.get(k):
            stato[k] = [x for x in stato[k] if not (isinstance(x, (list, tuple)) and len(x) == 2 and isinstance(x[1], dict) and x[1].get("che") == "scritta")]


def fatta(stato: dict, a: dict) -> None:
    """La frase adesso nel foglio c'e': non la si mette un'altra volta, nemmeno con altre parole."""
    if a.get("che") == "scritta":
        stato["scritta_fatta"] = True
        _via(stato)
