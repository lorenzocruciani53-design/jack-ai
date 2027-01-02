"""«I candidati sono in candidati, un Excel nei Documenti, e nella cartella seggi, sempre lì, ci sono i voti»: tutti i documenti che l'utente ha detto per nome, con o senza «.xlsx» (2/1/2027).

Quasi tutti parlano cosi', e Jack li apriva uno alla volta quando ci pensava l'AI: un giro per documento, e quello che andava contato si cominciava a contare con meta' dei fogli (AI vera: «non c'e' un elenco dei candidati», e non
l'aveva ancora aperto). detti(): che cosa aprire subito, tutto insieme. mancano(): di quelli nominati, che cosa non s'e' ancora letto. Solo regole, sul server; nel dubbio niente: un documento in piu' non trovato e' un passo perso."""
from __future__ import annotations

import re

from . import il_documento_c_e, lavoro_pc, nella_cartella
from .quale_riga import liscio

QUANTI = 4
_TIPO = r"(?:word|excel|pdf|file(?: di testo| excel| word| pdf)?|foglio(?: excel| di calcolo| word)?|documento(?: word)?|testo|csv|powerpoint|libre ?office|calc)"
_POSTO = "|".join(come for _n, come in lavoro_pc._CARTELLE)
_LI = r"(?:sempre |anche (?:lui |lei |quello )?|pure )?(?:lì|li'|là|la')(?: (?:accanto|dentro|vicino|a fianco|di fianco|insieme))?(?!\w)"
_DOVE = rf"(?:(?:sta|si trova|ce l['’]ho) )?(?:sempre |anche (?:lui |lei )?|tutt[ie] (?:e )?(?:due|tre|quattro) )?(?:nei|negli|nella|nel|sul|sulla|in|on)\s(?:i?\s?mi[oe]i?\s|my\s|the\s)?(?:{_POSTO})\b"
# il nome, e subito dopo che cos'e' e dove sta. Senza la virgola solo se dice anche che tipo di file e': «è posti teatro un excel nei documenti»
_DOPO = re.compile(rf"(?i)[»\"”']?(?:\s?,\s(?:(?:(?:è|e'|ed è)\s)?(?:(?:un[ao']?(?:\saltr[oa])?|l['’]|il|quel)\s?|due\s(?=excel|word|pdf|file|fogli|document|test|csv))?(?:{_TIPO}|fogli(?: excel)?|documenti|testi)\b,?\s?(?:che (?:ho|tengo|sta|trovi|c'è|è)\s)?)?(?:{_DOVE}|{_LI})|\s(?:(?:è|e')\s)?(?:un[ao']?|l['’])\s?{_TIPO}\s(?:{_DOVE}|{_LI})|\s(?:{_DOVE})(?=\s?(?:[,.;:!?\n]|\Z|e\b|ma\b|mi\b|me\b)))")
_PRIMA = re.compile(r"(?i)(?:(?<=\s)|(?<=\A)|(?<=[«\"“(]))(?:in|è|e'|sono|(?:il|nel|dal|del) (?:pdf|word|excel|csv|file|foglio|documento)(?: excel| word)?|(?:nell|dall|dell|l)['’]excel|un (?:excel|word|pdf|csv),|si chiama|chiamat[oa]|usa|guarda|leggi|apri|prendi|confronta|controlla|riassumi)\s[«\"“']?(?=(?P<nome>[^\W_][\w'’-]*(?:\s[\w'’-]+){0,6}))")
_NON_E = re.compile(r"(?i)(?:\w*ordine|silenzio|vacanza|vendita|prova|attesa|corso|regola|comune|un|una|uno|il|lo|la|l|i|gli|le|d[iae]l?|dell\w|nell\w|nell['’]\w+|(?:e['’]|è)(?=\s)|nel|dei|degli|dall\w|col|coi|con|per|tra|fra|più|piu|meno|cui|che|chi|cosa|quest\w|quell\w|cert\w|qualche|ordine|fondo|cima|mezzo|giro|casa|ufficio|italiano|inglese|tutto|tutti|tutte|modo|bella|parte|pace|ferie|sempre|qui|lì|li|là|"
                   r"word|excel|pdf|file|foglio|documento|csv|powerpoint|cartella|una|documenti|download|downloads|scaricati|desktop|scrivania|immagini|solo|anche|già|ancora|stat[oaie]|quas\w|molt\w|tropp\w|non|sott?o|sopra|salvat\w|mess\w|scritt\w|rimast\w|finit\w|pront\w|divis\w|ordinat\w|due|tre|quattro|cinque|sei|sette|otto|nove|dieci)(?!\w)(?!\s(?:fa|e la)\b)")
_LO_METTE_LI = re.compile(r"(?i)\b(?<!\bho )(?<!\bhai )(?<!\bha )(?<!\babbiamo )(?<!\bhanno )(?<!\bavevo )(?:salva\w*|metti\w*|mette\w*|crea\w*|esport\w+|raccogli\w*|raccogliere|unisci\w*|unire|riporta\w*|trasforma\w*|segna(?:l[oaie]|mel[oaie]|re)|inseris\w+|riunisci\w*|ricopia\w*|(?:va|vanno|finisc\w+|andr\w+)(?=\s\Z)|vorrei|vogli\w+|dovr\w+['’]? essere|dev\w* (?:stare|andare|finire|essere)|scriv(?:i|imi|ilo|ila|imelo|ere)|copia\w*|sposta\w*|fa(?:mmi|i|mmelo|mmela|re)|prepara\w*|rinomina\w*|chiama\w*|converti\w*|traduci\w*|genera\w*|nuov[oa]|save|put|create)\b(?:\s[\w'’]+){0,7}\s$")
_SI_CHIAMERA = re.compile(rf"(?i)\b(?:(?:vogli\w+|vorre\w+|serv\w+|fammi|facciamo|crea\w*|prepara\w*) (?:(?:anche|pure|solo|subito) )?un[ao']?\s?(?:nuov[oa] )?{_TIPO}(?: nuov[oa])?|(?:{_TIPO}) nuov[oa]|nuov[oa] {_TIPO}|(?:dev\w|dovr\w+'?)),? ?(?:che )?$")
_SOLO_AGGETTIVO = re.compile(r"(?i)(?:vecchi|nuov|lung|cort|rott|privat|brutt|bell|car|pien|vuot|stran|sbagliat|giust|lent|stanc|malat|allergic)[oaie]|urgente|importante|difficile|facile|grande|successo (?:ieri|oggi)")
_COME_SI_USA = re.compile(r"(?i)(?:usa|guarda|leggi|apri|prendi|confronta|controlla|riassumi)\s")
# «non contare quelle in ore vecchie», «lascia stare…», «e non vecchie.txt»: quello non si apre e non si conta. Il divieto vale solo se la cosa vietata e' il documento, attaccato al nome: «escludi le ferie e conta le ore di ore.txt», «tranne l'affitto, in spese.xlsx» (2/1/2027, rifatto dopo tre revisioni)
_PRIMA_DEL_NOME = (rf"(?:(?:quell[oaie]|quanto|(?:i|le|gli|il|la) (?:\w+ )?(?:dati|righe|ore|spese|cose|numeri|voti|nomi|conti|roba)|niente|nulla|cosa) (?:che (?:sono|sta|stanno|c['’]?(?:è|e')|ci sono|trovi|ho) )?)?"
                   rf"(?:(?:il|lo|la|i|gli|le|quel|quello|quella|del|dello|della|nel|nello|nella|da|dal|dallo|dalla|al|a|ai|in|di|su|sul|anche|pure|proprio|più|piu'|mai|assolutamente|per nessun motivo|né|nè|ne'|the|from|in|vecchio|vecchia|mi[oae]|miei|tu[oae]|su[oae]|nostr[oaie]) |(?:l|dell|nell|dall|quell)['’] ?)*(?:{_TIPO} (?:(?:di nome|chiamato|vecchio) )?)?(?:(?:quell[oa]|[\w'’]{{2,20}}) d(?:i|el|ella) (?:mi[oa] |su[oa] |nostr[oa] )?[\w'’]{{2,20}}(?:, | ?\())?[«\"“']?")
_NO_A_LUI = re.compile(rf"(?i)(?<!\w)(?:non (?:(?:mi|ci|ti|lo|la|si|me) )?(?:(?:devi|dovete|puoi|potete|voglio|vorrei|serve|occorre|bisogna|stare|sta|c['’]?(?:è|e') bisogno|importa|c['’]?entra|permetto|azzardar\w*|permetter\w*|provare|azzardarti) (?:(?:che|di|a|ad) )?(?:tu )?)?(?:apr|cont|guard|legg|us|consider|prend|includ|somm|calcol|mostr)\w*(?: (?:anche|pure|mai|né|nè|ne'))?"
                       r"|(?:lasci(?:a|are|amo|ate|alo|ala)?) (?:stare|perdere|fuori|da parte)|ignora(?:re|lo|la|te)?|salta(?:re)?|(?:ignor|escludend|salt|evit|tralasci)(?:ando|o)|lasciando (?:stare|perdere|fuori|da parte)|(?:non|senza) (?:contando|considerando|guardando|usando)|gi(?:ù|u'?) le mani|(?:vietato|proibito|guai(?: a te)? (?:se|ad?)) (?:apr|legg|guard|us|cont)\w+|niente(?= [«\"“']?\Z)|tranne|eccetto|fuorch(?:é|è|e')|meno che|escludi|escludere|esclus[oaie]|a parte|non mi va che (?:tu )?(?:apr|legg|guard|us)\w+|(?:sta(?:i|tti|mmi)?|tieniti|tienti) (?:lontan[oa]|alla larga)|non posso (?:farti|fartel[oaie]|lasciarti) (?:apr|legg|guard|us|ved)\w*|evita(?:re)?(?: di (?:aprire|guardare|usare|leggere|contare))?|senza (?:contare|guardare|aprire|usare|considerare|leggere)"
                       r"|non (?:sono|è|e'|sta|stanno)(?: più| piu')?(?= in )|prima (?:\w+ ){0,3}(?:erano|era|stavano|stava)(?= in )|al posto d(?:i|el|ello|ella)|invece d(?:i|el|ello|ella)|non (?:(?:mi|ci|ti) )?(?:serv(?:e|ono)|interessa(?:no)?)|non|mai"
                       rf"|(?:do not|don['’]t|never) (?:open|use|read|count|look at|touch)|ignore|skip|except|not) {_PRIMA_DEL_NOME}\Z")
_UN_NOME_E = re.compile(r"(?i)(?:[«\"“'][^«»\"“”\n]{2,60}[»\"”']|(?<![\w.])[\w'’-]+\.\w{2,5})(?: (?:nei|nel|nella|sul|sulla|in) \w+)? ?(?P<che>,|,? (?:e|ed|o|né|nè|ne'|oppure|nemmeno|neanche|neppure|and|or|nor)) ?(?:(?:il|lo|la|i|gli|le|di|del|nel|quello|in|the|anche) |l['’] ?)?(?:file |foglio |documento )?[«\"“']?\Z")
_NON_TOCCARLO = re.compile(r"(?i)\bnon (?:\w{1,3} )?(?:tocc|modific|cambi|cancell|sovrascriv)\w*[^.;:!?\n]{0,60}$")
_DOPO_IL_NOME = r"[»\"”']?[,)]?(?:,? (?:un[ao']? ?(?:\w+ )?|sempre |anche )?(?:\w+ )?(?:nei|nel|nella|sul|sulla) \w+,?|,? sempre (?:lì|là|li'|la'),?)?"
_ANZI_NO = re.compile(rf"(?i){_DOPO_IL_NOME}\s(?:che (?:ho (?:buttato|cancellato)|non (?:serve|servono|c'entra|conta|vale)|(?:è|e') (?:vecchi[oa]|privat[oa]|sbagliat[oa]))|(?:,? ?(?:e |ma )?(?:(?:ti prego|per favore|per piacere|mi raccomando|per carit(?:à|a')),? )?(?:(?:quell[oaie]|(?:è|e'|sono) [^.;:!?,\n]{{1,40}},) )?non (?:aprirl|contarl|guardarl|leggerl|usarl|considerarl|prenderl)|lascial|ignoral|saltal|escludil)[oaie]\b|(?:(?:ti|ci|mi) )?non (?:(?:ti|ci|mi) )?(?:serv[eo]\w*|c['’]entra\w*|conta\b|vale\b|interessa\w*|contano\b)|(?:non (?:l[oaie] )?(?:devi|dovete|puoi|potete|va|vanno|(?:è|e'|sono) da|si deve|si devono|dovresti) |non l[oaie] )(?:aper|apr|cont|guard|legg|lett|us[aoi]|consider|pres|prend|inclu|mess|mett|somm|toccat)\w*|(?:ci (?:sono|ho|stanno)|c['’](?:è|e'|ho)) [^.;:!?,\n]{{1,40}}, (?:quindi )?non (?:guardar|entrar|legger)ci\b|(?:è|e'|sono) da (?:ignorar|lasciar|saltar|escluder|buttar)\w*|(?:va|vanno) (?:ignorat|lasciat|saltat|esclus|buttat|tralasciat)\w*)"
                       r"|(?i:[»\"”']?,? no(?=\s?(?:[.,;:!\n]|\Z)))")
# …ma «che è sbagliato, va corretto», «è vecchio ma vale ancora», «non vale più, rifalla» chiedono proprio di quello
_MA_SERVE = re.compile(r"(?i)[^!?\n]{0,80}(?:(?<!\bnon )\bva(?:nno)? (?:corrett|sistemat|aggiustat|aggiornat|rifatt|cambiat)\w*|\b(?:correggi|sistema|aggiusta|aggiorna|rif(?:a|à|ai|allo|alla|alle|alli)|controlla|riguarda|ricontrolla|riassumi|spiega)(?:l[oaie]|mel[oaie])?\b(?! (?:solo |soltanto |solamente )?(?:l['’]altr|quell['’]altr|gli altri|le altre|il resto|solo|soltanto))|\btrova(?:mi)? (?:l['’]errore|gli errori|dove)|\bma (?:vale|valgono|serve|servono|conta|contano|va bene|vanno bene|usal|contal|guardal|(?:è|e'|sono) (?:giust|buon|ancora|da (?:contare|usare|guardare))))")
# «non voglio leggere contratto.pdf, riassumilo tu»: chi non vuole e' lui, e lo chiede a Jack
_NON_IO = re.compile(r"(?i)\Anon (?:mi )?(?:voglio|vorrei|posso) (?:apr|legg|guard|us|cont)\w*re(?!l)")
_FALLO_TU = re.compile(r"(?i)[^\n]{0,120}\b(?:riassum\w+|dimm\w+|spieg\w+|leggi\w*|fammi|raccont\w+|traduc\w+|(?:cosa|che) (?:dice|c['’]è|c['’]e'|contiene)|me l[oa]|(?:fallo|fai|pensaci|guardal[oa]|april[oa]) tu|sistemal\w*|quando scade|quant\w+)")
# «chi è in soci.xlsx e non in paganti.xlsx?»: il secondo e' proprio quello che serve
_CHI_MANCA = re.compile(r"(?i)(?<!\w)(?:(?:chi|qual[ei]|quegli|quelli|quelle|nom[ei]|voc[ei]|articol[oi]|soci|person[ae]|prodott[oi]|client[ei]|manca(?:no)?)\b(?:[^.;:!?\n]|\.(?=\w)){0,60}?)?(?:è|e'|sono|sta|stanno|c['’](?:è|e')|compa\w+|figura\w*|risulta\w*|elenco|nomi|voci|quali \w+|articoli)\b (?:(?:già|solo|scritt[oaie]|segnat[oaie]|qualcun\w|qualcosa|nessuno) )?(?:in|nel|nella|nell['’]\s?\w+|di|del|dell['’]\s?\w+|\w+)\b(?:[^.;:!?\n]|\.(?=\w)){1,90}?(?:,? (?:ma|e|però|pero'|che))(?: (?:che|poi|invece))? non (?:(?:è|e'|sono|sta|stanno|c['’](?:è|e')|ci sono|compa\w+|figura\w*|risulta\w*) )?(?:anche )?(?:in|nel|nella|nello|nell['’]\s?\w+) (?:file |foglio |elenco )?[«\"“']?\Z")
# …ma «le ore sono in ore.txt e non in vecchie.txt» dice dove stanno: e' un divieto, e sommava anche quelle (2/1/2027). E' un confronto solo se chiede chi, o che cosa
_CHIEDE_CHI = re.compile(r"(?i)\A(?:(?:dimmi|dammi|fammi|fammi vedere|voglio|vorrei|mi servono|scrivimi) )?(?:i|gli|le) (?:\w+ )?\w+ che (?:sono|stanno|compaiono|ci sono)\b|\b(?:chi|qual[ei]|qualcun\w|qualcosa|(?:che )?cosa|quelli|quelle|quegli|confront\w+|manca(?:no)?|trova(?:mi)?|elenca(?:mi)?|quant[ie] (?:\w+ )?(?:sono|stanno|ci sono|c['’]è|nomi|person\w|client\w|soci|invitat\w|voci|articol\w|prodott\w|iscritt\w|alunn\w))\b")
_FINTA_DI_NIENTE = re.compile(rf"(?i){_DOPO_IL_NOME},? (?:(?:fai|facciamo|fate) (?:come se|finta che) non (?:ci (?:sia|fosse)|esist\w+)|non farci caso|non (?:lo|la|li|le) (?:voglio|vorrei) (?:apert|lett|contat|dentro)\w*)")
_LO_DICE_DI_SE = re.compile(rf"(?i){_DOPO_IL_NOME},? non (?:l[oaie] |ci )?(?:leggo|apro|guardo|uso|tocco|apriamo|leggiamo|guardiamo|ritrovo|capisco)\b")   # «non lo leggo da mesi: quando scade?»
# «contratto.pdf è privato», «non toccare bilancio.xlsx»: si lascia chiuso solo se per il lavoro ce n'e' un altro
_MEGLIO_DI_NO = re.compile(rf"(?i){_DOPO_IL_NOME}\s(?:è|e') (?:privat|personal|riservat|segret|vecchi|superat)\w*")
# «in ore vecchie, un Excel nei Documenti, ci sono quelle dell'anno scorso: non contarle» (2/1/2027); «ci sono anche quelli che se ne sono andati: non contarli» invece parla di alcune righe
_CI_SONO_LE_VECCHIE = re.compile(rf"(?i){_DOPO_IL_NOME},?\s(?:ci sono|c['’]?\s?(?:è|e')|ho messo|tengo|trovi|stanno) (?:solo |tutt[eio] )?(?:quell[aeio]|roba|(?:le|i|gli|la|il|l['’]) ?\w+) (?:(?:dell|del|di|della|dei|delle) ?)?['’]?(?:anno scorso|mese scorso|stagione scorsa|(?:l['’])?anno prima|20\d\d|19\d\d|prima|vecchi\w|una volta|anni fa)\b[^.;:!?\n]{{0,30}}[.,;:]? (?:(?:quindi|perciò|e|ma) )?(?:(?:quell[aeio]|di quell[aeio]) )?(?:non (?:(?:mi|ci|le|li|la|lo) )?(?:cont|guard|legg|us|consider|prend|includ|serv|interess|mett|somm)\w*(?:(?<=l[aeio])|(?=\s?(?:[.,;:!?\n]|\Z))|(?<=serve)|(?<=servono)|(?<=interessa)|(?<=interessano))|lascia(?:l[aeio])? (?:perdere|stare|fuori)|ignoral[aeio]|escludil[aeio]|saltal[aeio])(?!\s(?:i|gli|le|la|il|lo|l['’])\b)")
_UNA_CARTELLA = re.compile(r"(?i)\b(?:cartell\w+|sottocartell\w+|folder)\s(?:[\w'’]+\s){0,2}$")
_FINISCE = frozenset("è e sta stanno che allora io tu lui lei noi nei nel nella nelle negli sul sulla sui sulle in ma ed o oppure devi puoi me mi ti ci si un una uno poi adesso ora dove quando come ho hai ha sempre anche l'excel l'pdf sono era is on and it that which".split())
_UN_TIPO = re.compile(rf"(?i)(?:\b(?:un[ao']?|due|altr[oa])\s|(?:l|un)['’]\s?|,\s(?:(?:è|e')\s)?(?:il\s|quel\s)?)(?:{_TIPO}|fogli|documenti|testi)\b")
# «ospiti e i tavoli in tavoli», «regole gara e l'excel tempi gara»: due nomi
_DUE_POSTI = re.compile(rf"(?i)(?P<a>[^,]{{3,50}}?) e (?:(?:il|la|lo|i|gli|le|l['’])\s?[\w ]{{2,30}}? in|(?:il|l['’]|un|quel)\s?{_TIPO}) (?P<b>[^,]{{3,50}})")
_IL_POSTO_PRIMA = re.compile(rf"(?i)(?:^|(?<=[\s,.:;]))(?:{_DOVE}) (?:ho|abbiamo|tengo|c['’]è|c['’]e'|ci sono|trovi|ci trovi) (?:un[ao']?\s?{_TIPO} (?:che si chiama|chiamat[oa]|di nome) [«\"“]?(?P<a>[^\W_][\w'’-]*(?:\s[\w'’-]+){{0,4}}?)[»\"”]?(?=\s?[,.:;!?\n]|\s?\Z)|(?P<b>[^\W_][\w'’-]*(?:\s[\w'’-]+){{0,4}}?), (?:un[ao']?|l['’])\s?{_TIPO}(?=\s?[,.:;!?\n]|\s?\Z))")
# «il preventivo è nei Documenti, preventivo officina, la fattura è nei Download, fattura officina»: il nome dopo il posto, e comincia con la cosa (2/1/2027)
_IL_NOME_DOPO = re.compile(rf"(?i)(?:(?<=\s)|(?<=\A))(?:(?:il|lo|la|i|gli|le|un|una) |l['’] ?)(?P<cosa>[^\W\d_]{{4,20}})(?: [\w'’]+){{0,4}}? (?:(?:è|e'|sono|ho|l['’]ho|li ho|le ho|abbiamo|trovi)(?: mess[oaie]| salvat[oaie])? |(?=(?:sta|si trova|ce l['’]ho) ))(?:{_DOVE}), (?:in |è |si chiama )?[«\"“]?(?P<n>[^\W_][\w'’-]*(?:\s[\w'’-]+){{1,4}}?)[»\"”]?(?=\s?[,.:;!?\n]|\s?\Z)")
_TUTTI_E_DUE = re.compile(r"(?i)\btutt[ie] e due\b")
_SCRITTO_IN = re.compile(r"(?i)(?:\w+(?:at|ut|it|ott|ritt|ess|ost)[oaie]|segno|segna|scrivo|tengo|metto|trovi|trova|sta|stanno)\s(?:\w+\s)?in\s")   # «è spiegato in istruzioni caf»: il nome comincia dopo
_CE_L_HA_LI = re.compile(r"(?i)\b(?:ho|abbiamo) (?:scritt|segnat|mess|raccolt|salvat|elencat)[oaie](?: [\w'’]+){1,4}\s$|\b(?:sono|sta|stanno|scritt[oaie]|segnat[oaie]|ho|messo|messi|messe|segno|scrivo|tengo|trovi|è)\s$")
_IN_MEZZO = frozenset("e di del della dei delle degli da al alla per con a il la le i lo gli in su che".split())


def _nome(c: str, m) -> tuple[str, int]:
    """(il nome, dove finisce): le parole finche' dopo non c'e' scritto che cos'e' e dove sta."""
    for fine in [x.end() for x in re.finditer(r"[\w'’-]+", m["nome"])]:
        if _DOPO.match(c, m.start("nome") + fine):
            return m["nome"][:fine].strip("'’ "), m.start("nome") + fine
    return "", 0


def vietato(c: str, inizio: int, fine: int) -> bool:
    """«Non contare quelle in ore vecchie», «usa ore.txt e non vecchie.txt», «l'elenco vecchio, che ho buttato»: di quel documento non vuole che si guardi."""
    prima = re.sub(r"[ \t\xa0]+", " ", re.split(r"[!?;:\n]|\.(?=\s)", c[max(0, inizio - 160):inizio])[-1]).lstrip("«\"“' ") if inizio else ""
    if _FINTA_DI_NIENTE.match(c, fine):
        return True
    if (dopo := _ANZI_NO.match(c, fine)) and not _LO_DICE_DI_SE.match(c, fine) and not _MA_SERVE.match(c, dopo.start() + 1 if re.search(r"(?i)\b(?:è|e'|sono|vale)\b", dopo[0]) else dopo.end()):
        return True
    if re.search(r"(?i)\bqualcuno\b(?:[^.;:!?\n]|\.(?=\w)){0,80}\bche non (?:è|e'|sta|c['’]è|compare|figura)\b[^.;:!?\n]{0,12}\Z", prima):   # «c'è qualcuno in invitati.xlsx che non è in risposte.xlsx?»
        return False
    if _CHI_MANCA.search(prima) and (_CHIEDE_CHI.search(prima) or re.search(r"(?i)\bmanca(?:no)?\b[^.;!?\n]{0,20}[:;] ?\Z", c[max(0, inizio - len(prima) - 60):max(0, inizio - len(prima))].rstrip() + " ") or re.match(r"[A-ZÀ-Ý][\w'’]+(?: [A-ZÀ-Ý][\w'’]+)? (?:è|e'|sta|c['’]è) ", prima) and re.match(r"[^.;:!?\n]{0,30}\?", c[fine:])):
        return False
    if re.match(r"\d", c[inizio:]) and not _NO_A_LUI.search(prima) and (meno := re.search(r"(?<= )[^\W\d_][\w'’-]* \Z", prima)):   # «non in listino 2019.xlsx»: il nome comincia prima
        prima = prima[:meno.start()] if _NO_A_LUI.search(prima[:meno.start()]) else prima
    poi, il_primo = c[fine:fine + 40], ""
    for _quanti in range(4):   # «non aprire né diario.docx né contratto.pdf»
        if no := _NO_A_LUI.search(prima):
            return not ((re.match(r"(?i)non (?:sono|è|e'|sta|stanno|puoi|potete)\b", no[0]) and re.match(r"[^.;:!\n]{0,60}\?", c[fine:]))   # «il prezzo non è in listino.xlsx?», «non puoi aprire contratto.pdf e dirmi che dice?»
                        or re.match(r"(?i)non (?:(?:si|mi|ci|me|lo|la) )?(?:apre|legge|prende|include|mostra|calcola)\b", no[0])   # «il mio pc non apre contratto.pdf»
                        or re.match(r"(?i)non (?:sono|è|e'|sta|stanno)\b", no[0]) and re.match(r"(?i)[^.;:!?\n]{0,60}\b(?:quindi|perciò|allora|aggiung\w+|mettil\w+|inseris\w+)\b", c[fine:])
                        or _NON_IO.match(no[0]) and _FALLO_TU.match(c, fine)
                        or _quanti and re.match(r"(?i)non (?:in|nel|nella|di|del)\b", no[0]) and il_primo == ",")   # «non in listino.xlsx, in spese.xlsx»
        if not (m := _UN_NOME_E.search(prima)) or m["che"] == "," and re.match(r"(?i)[»\"”']?\s(?:è|e'|ha|sono|va|contiene|dice)\b", poi):
            return False
        il_primo = il_primo or m["che"]
        prima = prima[:m.start()]
        for _parole in range(4):   # «diario segreto.docx»: il nome comincia prima
            if _NO_A_LUI.search(prima) or not (meno := re.search(r"(?<= )[\w'’-]+ \Z", prima)) or re.search(r"[,;:]", meno[0]):
                break
            if _NO_A_LUI.search(prima[:meno.start()]):
                prima = prima[:meno.start()]
                break
    return False


def _da_lasciare(c: str, inizio: int, fine: int) -> bool:
    """Non lo ha vietato, ma se ce n'e' un altro il lavoro e' su quello."""
    return bool(_NON_TOCCARLO.search(re.split(r",? (?:ma|però|pero'|invece) ", re.split(r"[!?;:\n]|\.(?=\s)", c[max(0, inizio - 110):inizio])[-1])[-1]) or _MEGLIO_DI_NO.match(c, fine) and not _MA_SERVE.match(c, fine) or _CI_SONO_LE_VECCHIE.match(c, fine))


def sara_nuovo(c: str, inizio: int) -> bool:
    """«Voglio un Excel che si chiama spese casa», «mi serve un foglio nuovo, chiamato turni gennaio»: non c'e' ancora."""
    return bool((m := re.search(r"(?i)(?:si chiama|chiamat[oa]|chiamarsi)\s[«\"“']?\Z", c[max(0, inizio - 20):inizio])) and _SI_CHIAMERA.search(re.split(r"[.!?;\n]", c[max(0, inizio - 130):inizio - len(m[0])])[-1]))


# «mi è arrivata una mail, è mail Bassi nei Download, guarda anche quella» (AI vera, 2/1/2027: l'ha letta per ultima, e i conti erano gia' fatti senza)
_LA_MAIL = re.compile(r"(?i)\b(?P<che>e-?mail|mail|messaggio)\s(?:di\s|del\s|della\s|dello\s|dell['’])?(?P<chi>(?!(?:che|con|per|di|del|a|al|alla|ad|in|nei|nel|nella|sul|e|ed|o|è|da|dal|dalla|non|ho|come|se|si|ci|mi|su|arrivat\w|salvat\w|nuov\w|ricevut\w|vecchi\w|quando|dove|sono|sta|stanno|all|agli|ai)\b)[^\W\d_][\w'’-]{1,30}(?:\s(?-i:[A-ZÀ-Ý])[\w'’-]{1,30})?)[»\"”']?(?:,?\s(?:che\s)?(?:è|e'|sta|(?:l'|lo |la )?ho (?:salvat|mess)[oa]|salvat[oa]|mess[oa]))?,?\s(?:sempre\s)?(?:nei|nella|nel|in|sul|sulla)\s(?:miei\s|mia\s|mio\s)?(?P<li>download|scaricati|documenti|desktop|scrivania)\b")


def _le_mail(c: str) -> list[str]:
    fuori = []
    for m in list(_LA_MAIL.finditer(c))[:6]:
        prima = re.split(r"[.!?;\n]", c[max(0, m.start() - 110):m.start()])[-1]
        if re.search(r"(?i)\b(?:salv|mett|scaric|spost|copi|port|archivi|scriv|mand|invi|prepar|cre)(?:a|ami|i|imi|ala|ila|are|ere|arla|erla|armi)\b[^,;:]{0,40}\Z", prima) or vietato(c, m.start(), m.end()) or vietato(c, m.start("chi"), m.end()):
            continue
        posto = {"scaricati": "Download", "scrivania": "Desktop"}.get(m["li"].lower(), m["li"].capitalize())
        fuori.append(f"{posto}/{m['che']} {m['chi']}")
    return fuori


def detti(chiesto) -> list[str]:
    """[«Documenti/candidati», «Download/benzina nuova»], nell'ordine in cui li ha detti."""
    c = re.sub(r"[ \t\xa0]+", " ", chiesto[:4000]) if isinstance(chiesto, str) else ""
    fuori, posto, intoccabili = [], "", set()
    dove_li = [(x.start(), n) for n, come in lavoro_pc._CARTELLE for x in list(re.finditer(rf"(?i)\b(?:nei|negli|nella|nel|sul|sulla|in|on)\s(?:i?\s?mi[oe]i?\s|my\s)?(?:{come})\b", c))[:20]]
    for m in list(_PRIMA.finditer(c))[:60]:
        nome, fine = _nome(c, m)
        if not nome or len(nome) < 3 or len(nome.split()) > 6 or re.search(r"\.\w{2,5}$", nome) or c[fine:fine + 1] == "." or il_documento_c_e._UN_ORDINE.match(nome) or _SCRITTO_IN.match(nome):
            continue
        d, coppia = _DOPO.match(c, fine), ("", "")
        tipo = _UN_TIPO.search(d[0])
        if x := _DUE_POSTI.fullmatch(nome):
            coppia = (x["a"], x["b"])
        elif re.search(r"(?i)\bdue\s", d[0]) and nome.count(" e ") == 1:   # «confronta listino vecchio e listino nuovo, due excel nei documenti»
            coppia = tuple(nome.split(" e "))
        nome = coppia[1] or nome
        parole = nome.lower().split()
        if not tipo and re.match(r"[»\"”']?\s?,", d[0]) and not re.match(r"\s?(?:[,.;:!?\n)]|\Z|(?:e|ma|che|così|cosi')\b)", c[d.end():]):   # «sono in ritardo, nei Documenti c'e' ore.txt»: il posto e' della frase dopo
            continue
        if _SOLO_AGGETTIVO.fullmatch(nome) or _COME_SI_USA.match(m[0]) and not tipo or vietato(c, m.start("nome"), d.end()):
            continue
        if _NON_E.match(nome) and not (len(parole) >= 3 and parole[0] in ("il", "la", "lo", "i", "gli", "le") and _UN_TIPO.search(d[0])):   # «il copione è la volpe e la luna, un Word nei Documenti»
            continue
        if any(p in ("il", "la", "lo", "i", "gli", "le") and i and parole[i - 1] not in ("e", "di", "con", "per", "tra", "fra", "da") for i, p in enumerate(parole)):   # «è giusto il verbale nei documenti?»
            continue
        if not re.match(r"[»\"”']?\s?,", d[0]) and not _UN_TIPO.search(d[0]) and re.match(r"(?i)(?:in|è|e'|sono)\s", m[0]) and not (len(parole) >= 2 and re.match(r"(?i)in\s", m[0]) and _CE_L_HA_LI.search(c[max(0, m.start() - 40):m.start()])):   # senza la virgola: solo «le ho scritte in medicine rimaste nei documenti»
            continue
        if any(p in _FINISCE and not (0 < i < len(parole) - 1 and p in _IN_MEZZO) for i, p in enumerate(parole)):
            continue
        prima = re.split(r"[.!?;\n]", c[max(0, m.start() - 110):m.start()])[-1]
        if sara_nuovo(c, m.start("nome")):
            continue
        if (_LO_METTE_LI.search(prima) and not re.search(r"(?i)\b(?:che|dove|quell\w)\b[^,]{0,60}$", prima)) or _UNA_CARTELLA.search(prima) or re.match(r"(?i)[^.;!?\n]{0,40}\bcartella\b", c[fine:fine + 12]):
            continue
        if qui := next((n for n, come in lavoro_pc._CARTELLE if re.search(rf"(?i)\b(?:{come})\b", d[0])), ""):
            posto = qui
        else:   # «l'Excel lì accanto»: il posto detto prima
            posto = max((x for x in dove_li if x[0] < m.start()), default=(0, ""))[1]
        if posto and posto not in ("Immagini", "Musica", "Video") and (f := f"{posto}/{nome}") not in fuori:
            if (due := _TUTTI_E_DUE.search(d[0])) and (x := re.search(r"(?i)\b(?:è|e'|sono in|in)\s(?P<n>[^\W_][\w'’-]*(?:\s[\w'’-]+){0,4}),[^,.;!?\n]{0,60}$", c[max(0, m.start() - 120):m.start()])) and not _NON_E.match(x["n"]) and not {*x["n"].lower().split()} & (_FINISCE - _IN_MEZZO):
                fuori.append(f"{posto}/{x['n']}")   # «il modello è modello preventivo, i prezzi sono in listino tende, tutti e due nei Documenti»
            if coppia[0] and not _NON_E.match(coppia[0]) and f"{posto}/{coppia[0]}" not in fuori:
                fuori.append(f"{posto}/{coppia[0]}")
            fuori.append(f)
            if _da_lasciare(c, m.start(), d.end()):
                intoccabili.add(f)
    for m in list(_IL_POSTO_PRIMA.finditer(c))[:10]:   # «nei Documenti ho presenze corso, un Excel: chi e' mancato di piu'?»
        nome = (m["a"] or m["b"]).strip("'’ ")
        posto = next((n for n, come in lavoro_pc._CARTELLE if re.search(rf"(?i)\b(?:{come})\b", m[0].partition(nome)[0])), "")
        parole = nome.lower().split()
        if posto and posto not in ("Immagini", "Musica", "Video") and len(nome) > 2 and not re.search(r"\.\w{2,5}$", nome) and (m["a"] or not _NON_E.match(nome)) and not _SOLO_AGGETTIVO.fullmatch(nome) and not any(p in _FINISCE and not (0 < i < len(parole) - 1 and p in _IN_MEZZO) for i, p in enumerate(parole)) \
                and not vietato(c, m.start(), m.end()) and f"{posto}/{nome}" not in fuori:
            fuori.append(f"{posto}/{nome}")
    for m in list(_IL_NOME_DOPO.finditer(c))[:10]:
        parole, dov_e = m["n"].lower().split(), c[m.start():m.start("n")]
        posto = next((n for n, come in lavoro_pc._CARTELLE if re.search(rf"(?i)\b(?:{come})\b", dov_e)), "")
        if posto and posto not in ("Immagini", "Musica", "Video") and liscio(parole[0])[:5] == liscio(m["cosa"])[:5] and not any(p == "che" or p in _FINISCE and p not in _IN_MEZZO for p in parole) and parole[-1] not in _IN_MEZZO and not vietato(c, m.start("n"), m.end("n")) \
                and not _LO_METTE_LI.search(re.split(r"[.!?;\n]", c[max(0, m.start() - 110):m.start()])[-1]) and f"{posto}/{m['n']}" not in fuori:
            fuori.append(f"{posto}/{m['n']}")
    fuori += [f for f in _le_mail(c) if f not in fuori]
    if len(fuori) > len(intoccabili):   # «non toccare niente in bilancio», e il conto si fa su un altro
        fuori = [f for f in fuori if f not in intoccabili]
    return fuori[:QUANTI]


def _piano(t) -> str:
    return " ".join(re.findall(r"[^\W_]+", liscio(re.sub(r"\.\w{2,5}$", "", str(t)))))


def _non_da_guardare(chiesto: str, cartella: str) -> bool:
    """«Poi sposta ore.txt nella cartella Fatti», «gli altri file della cartella Cantiere non servono»: li' non c'e' niente da leggere prima di contare."""
    c = re.sub(r"[ \t\xa0]+", " ", chiesto[:6000])
    m = re.search(rf"(?i)\bcartell\w+ [«\"“]?{re.escape(cartella)}\b", c)
    if not m:
        return False
    prima = re.split(r"[!?;:\n]|\.(?=\s)", c[max(0, m.start() - 110):m.start()])[-1]
    return bool(re.search(r"(?i)\b(?:spost|mett|copi|salv|port|archivi|crea|infil|carica)\w*(?: [^ ,]+){0,7} \Z", prima)) or vietato(c, m.start(), m.end()) or bool(re.match(r"(?i)[^.;:!?\n]{0,50}\bnon (?:serv\w+|c['’]entr\w+|cont\w+)", c[m.end():]))


def mancano(chiesto, letti, coi_tipi=(), provati=()) -> list[str]:
    """Dei documenti detti per nome e della cartella, quelli che non s'e' ancora letto. letti: «Documenti/seggi/seggio 1.docx»… coi_tipi: «Documenti/*gennaio.docx», come li da' documento_detto.nominati()."""
    nomi = {_piano(re.split(r"[\\/]", str(d))[-1]) for d in letti}
    fuori = [f for f in detti(chiesto) if _piano(f.partition("/")[2]) not in nomi]
    suoi = [re.split(r"[\\/]", str(d))[-1].lower() for d in letti]
    fuori += [f.replace("*", "") for f in coi_tipi if (n := re.split(r"[\\/]", str(f))[-1].lstrip("*").lower()) and not any(s.endswith(n) for s in suoi)]
    if (li := nella_cartella.da_guardare(chiesto)) and not _non_da_guardare(chiesto, li.rpartition("/")[2]) and not re.match(r"(?:Immagini|Musica|Video)/", li) and not any(_piano(li.rpartition("/")[2]) in {_piano(x) for x in re.split(r"[\\/]", str(d))[:-1]} for d in letti):
        fuori.append("la cartella " + li)
    gia = {_piano(re.split(r"[\\/]", str(f))[-1].lstrip("*")) for f in provati}   # cercato appena arrivata la richiesta, e non c'e': si conta con quello che c'e' (2/1/2027)
    return [f for f in fuori if _piano(re.split(r"[\\/]", f)[-1]) not in gia]
