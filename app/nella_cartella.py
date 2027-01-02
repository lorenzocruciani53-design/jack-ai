"""I documenti che Jack crea (Word, Excel, PDF, presentazioni), messi davvero nella cartella dell'utente (25/12/2026).

«Scrivimi in Word la lettera di disdetta, mettila nei Documenti»: la lettera c'era, ed era giusta, ma solo dietro al pulsante per scaricarla; nei Documenti niente. E la tabella con le ricevute
l'aveva scritta come un testo dentro a «Scontrini.xlsx»: un file che non si apre. Adesso in Jack Code, col computer acceso, il documento va da solo dove ha detto l'utente; se non l'ha
detto, accanto ai file che Jack ha appena letto per farlo, o nei Documenti.

Qui si decide se, dove e con che nome, e si riconosce un testo che sta per finire dentro a un Word o a un Excel. A spedirlo ci pensa ai_router (_sul_suo_pc), a scriverlo file_pc.scrivi."""
from __future__ import annotations

import base64
import json
import re

from . import documenti, lavoro_pc, nomi_da_esempio, permessi_code, presentazioni, pronti_file, tabelle_scritte
from .quale_riga import liscio

MASSIMO = 8 * 1024 ** 2   # il filo col computer non porta di piu'
EST = {documenti.TIPI["word"][0]: ".docx", documenti.TIPI["excel"][0]: ".xlsx", documenti.TIPI["pdf"][0]: ".pdf", presentazioni.TIPO: ".pptx",
       **{documenti.TIPI[k][0]: e for k, e in (("csv", ".csv"), ("calendario", ".ics"), ("contatti", ".vcf"))}}
_I = re.IGNORECASE


def da_mandare(nome: str, dati: bytes) -> dict:
    """Il documento come lo vuole il computer: un file di testo (calendario, rubrica, tabella .csv) viaggia da testo. Mandato come gli altri il computer rispondeva «non e' un file .ics», e sul Desktop non arrivava mai (1/1/2027)."""
    if nome.lower().endswith((".ics", ".vcf", ".csv")):
        try:
            return {"testo": dati.decode("utf-8-sig").replace("\r\n", "\n")}
        except UnicodeDecodeError:
            pass
    return {"dati": base64.b64encode(dati).decode()}


# Chi vuole un documento fatto e finito: gli strumenti per crearlo ci sono subito, senza doverli chiedere. Non «apri Word e scrivi…», ne' «esporta l'elenco in Excel»: quello si fa nel programma.
_CREA = (r"(?:fa(?:mmi|i|rmi|re|mmelo|mmen[eo]|rmene|cci|ccene|temi|temene)|crea\w*|scriv(?:i|imi|ere|ermi)|prepar\w+|gener\w+|compil\w+|realizz\w+|butta(?:mi)? gi[uù]|mi serv(?:e|ono|irebbe|irebbero|iranno)|ci serv(?:e|ono)|ho bisogno di|vorrei|voglio|make|create|write|draft|prepare|generate|i need|"
         r"mach\w*|erstell\w*|schreib\w*|fais|fais-moi|crée\w*|écri\w*|prépar\w*|haz\w*|escrib\w*|prepár\w*|faz\w*|cri[ae]\w*|escrev\w*)")
_UN_DOCUMENTO = (r"(?:(?:due|tre|quattro|cinque|sei|\d{1,2}|alcuni|altri|two|three|four|five|some|zwei|drei|deux|trois|dos|tres|dois)\s+(?:nuovi |altri |new |other )?(?:document[is]|dokumente|documentos|(?:file|fogli)\s+(?:word|excel|pdf|di testo))\b(?!\s+(?:che|dove|in cui|that|which|where)\b)|"   # «mi servono due documenti» (25/12/2026)
                 r"(?:in|su|un|uno|il|lo|a|an|the|ein|einen|im|en|un|el|um|no|como|come|as|als|formato|file|foglio|documento|document|dokument|archivo|fichier|di)\s+(?:nuovo |new )?(?:file |documento |foglio |formato )?"
                 r"(?:word|excel|docx|xlsx|power ?point|pptx?)\b|fogli[oa]? di calcolo|spreadsheet|tabellenkalkulation|hoja de c[aá]lculo|feuille de calcul|planilha|"
                 r"(?:una?|an?|einen?|eine|une|una|uma)\s+(?:nuov[ao] |new |neue |nouvelle |nueva |nova )?(?:tabell[ao]\w*|tabellina|prospetto|elenco|lista|list|scheda|table|tableau|tabla|tabela|planilla)\s+(?:di |in |su |of |en |em )?(?:excel|xlsx|word|docx)\b|"   # «mi prepari una tabella Excel» (26/12/2026)
                 r"(?:in|formato|file)\s+(?:formato\s+|un\s+|file\s+){0,2}pdf\b|"   # «mi prepari la scaletta in PDF»: senza crea_file diceva che il PDF non lo sa fare (1/1/2027)
                 r"(?:una?|la|a|the|eine|une|uma)\s+(?:\w+\s+)?(?:presentazion\w+|presentation|präsentation|présentation|presentaci[oó]n|apresenta[cç][aã]o)\b|"
                 r"(?:una?|la|a|the|einen?|une|uma)\s+(?:lettera|letter|brief|lettre|carta)\b|(?:un|a|ein|um)\s+(?:pdf|documento|document|dokument)\s+(?:con|with|mit|avec|com|per|for|su|on|about)\s+"
                 r"(?!(?:(?:le|i|gli|tutte|tutti|the|all|die|les|las|los|as|os)\s+){0,2}(?:foto|immagin|scansion|pagin|photo|picture|image|scan|page|bild|seite|imagen)))")
_FAMMELO = re.compile(rf"\b{_CREA}\b[^.!?\n]{{0,80}}?\b{_UN_DOCUMENTO}", _I)
# «Mi prepari la fattura per i lavori di dicembre? In Word, uguale a quelle di prima»: il formato detto nella frase dopo (2/1/2027: cercava Word, che li' non c'era, e si arrendeva)
_COSA_DA_FARE = (r"(?:fattur|letter|contratt|verbal|ricevut|preventiv|cartell[oi]|volantin|invit|elenc|list[ae]|tabell|relazion|curriculum|modul|sched|programm|calendar|discors|tem[ai]|ricett|circolar|avvis|comunicat|richiest|domand|disdett|attestat|diplom|"
                 r"certificat|bigliett|etichett|registr|prospett|riepilog|riassunt|men[uù]|scalett|deleg|dichiarazion|autocertificazion|locandin|manifest|brochure|quiz|verific|compit|test|guid|report|pian[oi]|turn[oi]|orari|not[ae]|bust[ae]|bilanc|cont[oi]|spes[ae]|"
                 r"presentazion|document|articol|raccont|stori[ae]|questionari|appunt|procur|reclam|ordin[ei]|offert|catalog|listin|rubric|agend|copion|parcell|nota spese|distint|inventari|permess|convocazion|ringraziament|augur)")   # «mi scrivi il prezzo nuovo?», «fammi una cortesia» non sono documenti (2/1/2027)
_E_POI_IL_FORMATO = re.compile(rf"\b{_CREA}\s(?:il\s|lo\s|la\s|l['’]|i\s|gli\s|le\s|una?\s|uno\s|un['’]|the\s|an?\s)(?:[^\W\d_]{{2,14}}\s)??{_COSA_DA_FARE}[^\W\d_]{{0,12}}\b[^.!?\n]{{0,220}}[.!?\n]\s{{0,3}}(?:(?:lo|la|li|le)\s(?:voglio|vorrei)\s)?(?:in|formato)\s(?:un\s)?(?:word|excel|pdf|power ?point)\b"
                              r"(?=\s{0,3}(?:[.,;:!?)\n]|\Z)|\s{1,3}(?:ugual\w{1,2}|come|con|per|che\s(?:l[oaie]|poi|cos[iì]|si)\b|l[oaie]\b|grazie|cos[iì]|da|d['’]|se|e|ma|n[ei]i?l?|nell[aeo]|negli|sul|sulla|su|accanto|stess\w|possibilmente|magari|perch[eé]|pronto|semplice|bell\w)\b)"   # «In Excel ci sono tutte», «in PDF è troppo lunga»: parla di quello che c'e' gia'
                              r"(?!\s?,?\s(?:nel(?:lo|la|l['’])?\s(?:file|foglio|documento|tabella|elenco)|c['’][eè]|[eè]\s(?:quell|nei|nella|nel|sul)|dove\s|che\s(?:ho|sta|trovi)))", _I)
# «Mi servono le diapositive per la tesina, me le prepari tu?»: si fanno con crea_presentazione. Non c'era fra gli strumenti, l'AI cercava PowerPoint e si arrendeva (2/1/2027).
# «Fammi un riassunto delle diapositive», «mi servono le diapositive di biologia, dove sono?»: quelle ci sono gia'.
_QUANTE_DIAPO = r"(?:delle|qualche|alcune|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|\d{1,2}|un paio di|una serie di|some|a few)\s(?:\w{2,12}\s)??(?:diapositiv[ea]|slides?)\b"
_DIAPOSITIVE = (re.compile(rf"\b(?:{_CREA[3:-1]})\s(?:(?:tu|anche|subito|poi|adesso|ora|pure|me|per me)\s){{0,2}}(?:{_QUANTE_DIAPO}|(?:una?\s)?(?:diapositiv[ea]|slides?)\b)", _I),
                re.compile(r"\b(?:fa(?:mmi|i|rmi|re|cci|rci)|crea(?:mi|re|rmi)?|prepar(?:a|ami|i|are|armi|aci)|realizz(?:a|ami|are)|costruisci(?:mi)?|make|create|prepare)\s(?:(?:tu|anche|subito|poi|adesso|ora|pure|me)\s){0,2}(?:le|the)\s(?:\w{2,12}\s)??(?:diapositive|slides?)\b", _I))
_LE_DIAPO = re.compile(r"\b(?:diapositive|slides?)\b", _I)
_ME_LE_PREPARI = re.compile(r"\b(?:me|ce)\s(?:le|la)\s(?:prepar|fai\b|fate\b|faresti|cre[ai]|realizz|puoi (?:fare|preparare|creare)|sapresti fare)|\b(?:preparamel|fammel|creamel|facciamol|prepariamol|falle\b|preparale\b|creale\b)|\b(?:puoi|potresti|riesci a|sai) (?:farmel|preparamel|preparar?mel|crearmel|farle\b|prepararle\b|crearle\b)", _I)


def le_diapositive(chiesto) -> bool:
    """Vuole che le diapositive le faccia Jack."""
    t = str(chiesto or "")[:3000]
    return bool(_LE_DIAPO.search(t)) and (any(r.search(t) for r in _DIAPOSITIVE) or bool(_ME_LE_PREPARI.search(t)))


# «Mettimi tutto in un foglio Excel nei Documenti, un cane per riga»: anche questo ne vuole uno nuovo (26/12/2026). «Nel foglio Excel», «in un foglio Excel che ho già» no: quello c'e'.
_METTILO_IN_UNO = re.compile(
    r"\b(?:mett\w{1,8}|raccogl\w{1,7}|raccolg\w{1,5}|riport\w{1,7}|salv\w{1,7}|segn\w{1,7}|scriv\w{1,7}|elenc\w{1,7}|riassum\w{1,7}|copi\w{1,7}|trascriv\w{1,7}|organizz\w{1,7}|riun\w{2,8}|raggrupp\w{1,7}|inseri\w{1,7}|"
    r"put|collect|gather|list|save|copy|compile|summari[sz]e|stell\w{0,3}|pack\w{0,2}|trag\w{0,2}|schreib\w{0,3}|sammel\w{0,2}|mets|mettez|mettre|rassembl\w{1,4}|regroup\w{1,4}|not(?:e|ez|er)|pon\w{0,6}|re[uú]n\w{1,6}|coloc\w{1,6}|junt\w{1,5}|anot\w{1,6})\b"
    r"(?P<cosa>[^.!?\n]{0,90}?)\b(?:(?:in|su|dentro|into|on|onto|to|dans|sur|en|em|para)\s(?:una?|uno|an?|einen?|einer?|eine|une|um|uma)|numa?)\s(?:(?:nuov[ao]|semplice|bel|bella|unic[ao]|new|simple|single|neue[ns]?|nouve\w{1,4}|nuev[ao]|nov[ao])\s)?"
    r"(?:(?:file|foglio|documento|tabella|tabellina|cartella di lavoro|sheet|table|document|datei|tabelle|feuille|fichier|tableau|hoja|archivo|tabla|documento|folha|arquivo|tabela)\s(?:di\s|de\s|in\s)?)?"
    r"(?:(?:excel|word|calcolo|xlsx|docx|c[aá]lculo|calcul)\b(?:[-\s](?:sheet|file|document|spreadsheet|table|datei|tabelle|dokument|blatt|liste)\b)?|spreadsheet\b|planilh?l?a\b)"
    r"(?!\s(?:(?:che|dove|that|which|where|das|den|die|que|qui)\s(?:ho|c['’]|trovi|sta\b|stanno|hai|abbiamo|uso|usiamo|tengo|è|e'|is|i\s|we|ich|j['’]|je|tengo|tenho|est[aá])|gi[aà]\b|esistente|apert[oa]\b|existing|already|open\b))", _I)
_NEL_PROGRAMMA = re.compile(r"\b(?:apri\w*|open|öffne|ouvre|abre|abra)\b[^.!?\n]{0,30}\b(?:word|excel|power ?point|libre ?office|writer|calc)\b|\b(?:ho|c['’][eè]) apert|\b(?:aperto|aperta|open)\b (?:in|su|con|with)|"
                            r"\bgi[aà] apert|\besport|\bexport|\bconvert|\btrasform", _I)
# «Metti questi due in un Excel dei soci che ho sul desktop», «in un file Excel, quello dei turni», «in un foglio Excel che si chiama soci.xlsx»: c'e' gia' anche cosi', con «che ho» piu' in la' (27/12/2026: accanto
# al suo ne nasceva un altro, e i due nomi finivano li'). «Metti in un Excel le spese che ho fatto» resta nuovo: li' «che ho» parla delle spese.
# Sul serio c'e' gia' solo se la frase finisce li': «che ho sul desktop.» si', «che ho sul desktop troppa roba sparsa» no; «quello dei turni» si', «quella del gas 80 euro, quella della luce 120» no.
_PAROLA = r"[\w'’-]{1,24}"
_LI = (r"(?:(?:(?:su|ne)(?:l|llo|lla|i|gli|lle)\s|(?:su|ne)ll['’]|(?:in|su|dentro)\s(?:(?:il|la|i|le)\s)?)(?:(?:mi[oae]|miei|nostr[oaie])\s)?"   # dove stanno i file: «sul desktop», «nei miei documenti», «su OneDrive»
       r"(?:cartella\s[\w'’-]{1,24}|desktop|scrivania|documenti|download|scaricati|cartell[ae]|computer|pc|portatile|chiavett[ae]|disco|drive|onedrive|dropbox|cloud|archivio|server|mac)\b|(?:on|in)\s(?:my|the|our)\s(?:desktop|documents|downloads|computer|laptop|pc|folder|drive|cloud|server|stick)\b)")
_FINE = r"(?=\s{0,3}(?:[.:;!?)\n]|,\s|\Z))"
_STA = r"(?:(?:ho|hai|abbiamo|sta|trovi|tengo|è|e'|si\strova|is|i\shave|we\shave)|c['’](?:è|e'))\s(?:gi[aà]\s|already\s)?"
_CHE_LI = rf"(?:che|dove|that|which)\s(?:{_STA}{_LI}|(?:ho|abbiamo|c['’](?:è|e'))\sgi[aà]){_FINE}"
_IL_NOME = rf"(?:,?\s(?:che\ssi\schiama|chiamat[oa]|di\snome|called|named)\s[«\"“]?{_PAROLA}(?:\s{_PAROLA}){{0,2}}?(?:\.xls[xm]?)?|,?\s[«\"“]?{_PAROLA}(?:\s{_PAROLA}){{0,2}}?\.xls[xm]?)[»\"”]?"
_C_E_GIA = re.compile(   # subito dopo «Excel»
    rf"\s{_CHE_LI}|\sdi\s(?:mi[oa]|nostr[oa])\s[^\W\d_]{{2,20}},?\s(?:che\s)?(?:sta|è|e'|si\strova)\s{_LI}{_FINE}|{_IL_NOME},?\s(?:{_CHE_LI}|(?:lo\strovi|{_STA.rstrip()})\s{{0,2}}{_LI}{_FINE})|"
    rf"\sche\s(?:mi|ci|ti|gli|le|vi)\s(?:ho|hai|ha|abbiamo|avete|hanno|avev\w{{1,3}})\s(?:mandat|inviat|dat|passat|lasciat|girat|fatt|preparat|creat|condivis|spedit|inoltrat)[oaie](?:\s(?-i:[A-ZÀ-Ý])[\w'’-]{{1,24}}|\s(?:ieri|oggi|stamattina|prima)){{0,2}}{_FINE}|"
    rf"[,:(]\s?(?:quell[oa]\sd(?:i|el|ello|ella|ei|egli|elle|ell['’])\s?{_PAROLA}|(?:quell[oa]\s)?(?:il\s|la\s)?solit[oa]|the\s(?:usual\sone|one\s(?:on|in)\s(?:my|the|our)\s\w{{2,12}}))(?=\s{{0,3}}(?:[.;!?)\n]|\Z|,\s(?:è|e'|sta|lo\strovi|si\strova)\s{_LI}))", _I)
# Con la virgola, «mettili in un Excel, che ho sul desktop», «quello che ho sul desktop»: solo se la cosa da metterci l'ha gia' detta. «Mettimi tutto in un Excel, quello che trovi nella cartella Fatture» parla delle fatture
_CON_LA_VIRGOLA = re.compile(rf",\s(?:quell[oa]\s)?{_CHE_LI}", _I)
# «Metti questi due in un Excel dei soci che ho sul desktop». «Elenca i titoli in un Excel dei libri che ho nella cartella Biblioteca» no: li' ci sono i libri
_DEI_SUOI = re.compile(rf"\s(?:d(?:i|el|ello|ella|ei|egli|elle)\s|dell['’])(?:(?:mi[oae]|miei|tu[oa]|su[oa]|nostr[oa])\s)?[^\W\d_]{{2,20}}(?:\s[^\W\d_]{{2,20}})??(?:,?\s{_CHE_LI}|,\s{_STA}{_LI}{_FINE})", _I)
# Con «mettili» non si sa se «che ho sul desktop» parla del foglio o di quello che c'e' dentro. Un socio, un turno e un'ora non stanno in una cartella: e' il foglio. Le canzoni, i programmi e i progetti si'
_NON_E_UN_FILE = re.compile(r"\s(?:d(?:i|el|ello|ella|ei|egli|elle)\s|dell['’])(?:mi[oae]\s|nostr[oa]\s)?(?:(?:soci[oa]?|turn[oi]|or[ae]|orari|presenze|assenze|ferie|clienti|client[ei]|iscritt[ie]|dipendenti|spese|scadenze|punteggi|vot[io]|telefoni|indirizzi|conti|incassi|consumi)\b|"
                            rf"[^\W\d_]{{2,20}}(?:\s[^\W\d_]{{2,20}})?,?\s(?:(?:che|dove)\s)?(?:c['’](?:è|e')|sta|è|e')\s|[^\W\d_]{{2,20}}\sche\s(?:ho|abbiamo)\sgi[aà]{_FINE})", _I)
_GIA_DETTA = re.compile(r"\bquest[oaie]\b|\bthese\b|\bthis\b", _I)
_CON_LA_COSA = re.compile(r"[^\W\d_]{2,14}[aeir](?:m[ie]|c[ie]|t[ie]|glie)?l[oaie]\b", _I)   # «mettili», «copiale», «scrivimeli»: la cosa sta gia' nel verbo. «Raccogli» no


def _c_e_gia(t: str, m: re.Match) -> bool:
    """Quel «in un Excel» parla di un foglio che l'utente ha gia'."""
    detta = bool(_GIA_DETTA.search(m["cosa"]))
    return bool(_C_E_GIA.match(t, m.end()) or (detta or _CON_LA_COSA.match(m.group())) and _CON_LA_VIRGOLA.match(t, m.end())
                or (detta or _CON_LA_COSA.match(m.group()) and _NON_E_UN_FILE.match(t, m.end())) and _DEI_SUOI.match(t, m.end()))


# «Quello che mi serve l'ho scritto in pezzi vespa, un Excel nei Documenti»: quell'Excel c'e' gia', e non ne vuole uno nuovo (2/1/2027: gli si e' detto sette volte che il suo foglio non andava toccato)
_APPOSTO = re.compile(r"(\b(?:(?:scritt|segnat|spiegat|elencat|indicat|riportat|salvat|raccolt)[oaie]|sta|stanno|trovi|trovate|(?:è|e['’]|ho|ho messo|c['’]è|sono|ho mess[oaie])\s(?:tutt[oaie]|scritt[oaie]))\b[^.!?\n,]{0,20}?\b(?:in|su|sotto|dentro)\s(?!un[ao'’]?\b|ordine|disordine|fila|tutto|modo|mezzo|testa|cassa|banca|casa|ufficio|negozio|ritardo|corso|sospeso|giro|quest[aoie]\b|quell[aoie]?\b|(?:cartella\s)?downloads?\b|cartella|chat|mente)[^,.;!?\n]{2,60},\s)un(?:o|a)?\s"
                      r"(?=(?:(?:file|foglio|documento)\s(?:di\s)?)?(?:excel|word|pdf|file|foglio|documento|power ?point)\b[^,.;!?\n]{0,12}?\b(?:nei|nella|nel|nelle|sul|sulla|che)\b(?![^.!?\n]{0,40}\b(?:farebbe|comod[oa]|servirebbe|vorrei|andrebbe)\b))", _I)


def gli_esistenti(chiesto: str) -> str:
    """Le sue parole, con «un Excel nei Documenti» detto di un file che c'e' gia' girato in «quell'Excel»: chi cerca un documento nuovo non si confonde."""
    return _APPOSTO.sub(r"\1quell'", chiesto)


def da_creare(chiesto) -> bool:
    """Chiede un documento nuovo: gli serve crea_file (o crea_presentazione) gia' al primo passo."""
    if not isinstance(chiesto, str) or _NEL_PROGRAMMA.search(t := lavoro_pc.il_formato(gli_esistenti(chiesto[:3000]))):
        return False
    t = re.sub(r"(?i)\bfa(?:mmi|i|rmi|re|cci)\s(?:vedere|sapere|capire|leggere|sentire)\b", "mostra", t)
    return bool(_FAMMELO.search(t) or _E_POI_IL_FORMATO.search(t)) or le_diapositive(t) or any(not _c_e_gia(t, m) for m in _METTILO_IN_UNO.finditer(t))


# ------------------------------------------------------------------ se, dove, con che nome

_NON_SALVARLO = re.compile(r"\b(?:non|senza|don['’]?t|do not|without|no need to|nicht|sin|sem|não|nao|no)\s+(?:(?:serve|occorre|bisogna|c['’]e'|c['’]è|bisogno|devi|dovresti|voglio|vorrei|need|want|have|to|you|che|di|me)\s+){0,5}"
                           r"(?:(?:salvar|metter|scaricar|registrar|lasciar)(?:mi|ti|ci|me|te|ce)?l[oaie]\b|(?:l[oaie]\s+|(?:il|la|un) (?:file|documento|copia)\s+|niente\s+|nulla\s+)(?:salv|mett|scaric|registr|lasc)\w*|"
                           r"(?:sav|put|stor|leav|download)\w*\s+(?:it|them|this|that|anything|the file|the document)\b|(?:lo |la )?(?:guardes|pongas|salves|coloques|guardarl[oa]|speichern)\b)", _I)
_QUI_E_BASTA = re.compile(r"\b(?:dammel[oaie]|mandamel[oaie]|passamel[oaie]|lasciamel[oaie]|mostramel[oaie]|give (?:it|them) to me|just give|send (?:it|them)|show (?:it|them)|leave (?:it|them))\b[^.!?\n]{0,25}\b(?:qui|qua|in chat|nella chat|here|in the chat)\b|"
                          r"\bsolo (?:qui|qua|in chat|nella chat)\b|\bonly (?:here|in the chat)\b", _I)
_UNA_SOLA_NO = re.compile(r"[^.!?\n]{0,40}\b(?:desktop|scrivania|downloads?|scaricati|immagini|pictures|musica|music|escritorio|schreibtisch|bureau)\b", _I)


def resta_qui(chiesto) -> bool:
    """«Non salvarla sul computer», «dammela qui»: il documento resta dietro al suo pulsante, sul PC non ci va (25/12/2026: ci andava lo stesso). «Non sul desktop», e basta: va nei Documenti."""
    testo = str(chiesto or "")[:3000]
    if lavoro_pc.cartella_chiesta(testo) or lavoro_pc._ALTRA_CARTELLA.search(testo):
        return False
    return bool(_QUI_E_BASTA.search(testo)) or any(not _UNA_SOLA_NO.match(testo[m.end():]) for m in _NON_SALVARLO.finditer(testo))


_PRIMA_DI_LEI = re.compile(r"\b(?:nei|nelle|nella|nel|in|on|im|en|dans|nos|no|sul|dentro)\s{1,9}(?:(?:miei|mie|mia|mio|my|the|meinen?|mes|mis|meus|i|le)\s{1,9}){0,2}(?P<dove>" + "|".join(come for _n, come in lavoro_pc._CARTELLE)
                           + r")\s{0,9},?\s{0,9}(?:(?:c['’][eè]['’]?|(?:ci\s{1,3})?ho|avrei|tengo|trovi)\s{1,3}(?:la|una)\s{1,3}|(?:e\s{1,9})?(?:(?:nella|dentro (?:alla|la|una)|in (?:una|the|a|der)|in|into|alla|sotto la|en la|dans le|im|na)\s{1,9})?)$", _I)
_DOPO_DI_LEI = re.compile(r"\s{0,3}[»\"”]?(?:\s{0,3},)?\s{0,3}(?:(?:che|la quale) (?:sta|si trova|è|e'|ho|tengo|c['’][eè])\s{1,3})?(?:dei|nei|delle|nelle|della|nella|del|nel|sul|in|on|of|im|auf dem|de|dos|des|dans|en)\s{1,3}(?:(?:miei|mie|mia|mio|my|the|los|las|le|les|mes|mis)\s{1,3}){0,2}(?P<dove>"
                          + "|".join(come for _n, come in lavoro_pc._CARTELLE) + r")\b", _I)


# «Nei Documenti, cartella Analisi miele, ci sono…», «le fatture sono nella cartella Buste paga: …»: il nome non finisce dove finiscono le maiuscole (31/12/2026: cercava «Analisi»).
_ANCORA_NOME = re.compile(r"((?:\s{1,3}[a-zà-ÿ][\w'’-]{1,20}){1,3}?)(?=\s{0,3}(?:[,.;:!?)\n]|$)|\s{1,3}(?:che|con|del?|dell\w*|dei|degli|nei|nel|nella|sul|sulla|in|e|ed|ci|c['’]|è|sono|ho|ha|sta|dove|per)\b)")
_NON_DEL_NOME = frozenset("che con di del dei della delle degli dello nei nel nella nelle negli sul sulla sui sulle in per e ed o ci è sono ho ha hai a al alla ai alle da dal dalla dove cui tra fra come se mi me ti te lo la li le i gli il un una uno ne non sta stanno "
                          "quando poi ma però adesso ora prima dopo lì là qui qua sopra sotto dentro fuori tutto tutti tutte tutta voglio vorrei devo puoi per favore grazie subito".split())


_UNA_PAROLA = re.compile(r"\s{1,3}([a-zà-ÿ0-9][\w'’-]{0,20})")
_CHIEDE_QUANTO = re.compile(r"(?:quant[oaie]|qual[ei]?|chi|cosa|quand|perch[eé]|dimm\w*|dammi|facc\w+|famm\w+|fai|somm\w+|cont\w{1,3}|guard\w*|legg\w*|trov\w*|mett\w*|apr\w*|manc\w*|serv\w*|ved\w{1,4}|sai|sapete|sapresti|ricav\w*|ricopi\w*|riport\w*|calcol\w*|control+\w*|cerc\w*|prend\w*|estra\w*|elenc\w*|c['’].{0,6})", _I)


# «bollette luce e gas dimmi…», «ricevute del condominio quanto…»: «e» e «del» in mezzo al nome, con una parola sua dopo
_IN_MEZZO = re.compile(r"\s{1,3}(?:e|del|della|dei|delle|di)\s{1,3}(?!(?:dimm|quant|fai|famm|somm|cont|guard|legg|trov|mett|apr|poi|che|cos|chi|qual|sai|ved|calcol|control|cerc|prend|elenc|ricav|ricop|riport|document|desktop|download|scrivania|scaricati|immagini)\w*)[a-zà-ÿ]\w{2,20}\s{1,3}(?:quant|dimm|famm|fai|somm|qual|che\b|cosa|ved|sai|ricav|calcol|elenc|cont)", _I)


def _per_esteso(chiesto: str, m: re.Match) -> str:
    """Le parole minuscole che fanno ancora parte del nome. "" = nessuna, o e' un ordine: «nella cartella Foto rinomina tutto»."""
    from . import tappe   # solo qui
    altre = _ANCORA_NOME.match(chiesto, m.end())
    parole = altre[1].split() if altre else []
    if not parole or any(p.lower() in _NON_DEL_NOME or _CHIEDE_QUANTO.fullmatch(p) for p in parole) or any(tappe._COMANDO.fullmatch(p) for p in parole) or _IN_MEZZO.match(chiesto, altre.end()):   # senza virgole, come si parla: «nella cartella fatture 2026 dimmi quanto ho speso»
        fine, contate = m.end(), 0
        while contate < 4 and (p := _UNA_PAROLA.match(chiesto, fine)):
            if _CHIEDE_QUANTO.fullmatch(p[1]) or tappe._COMANDO.fullmatch(p[1]) or p[1].lower() in _NON_DEL_NOME and not _IN_MEZZO.match(chiesto, p.start()):
                return chiesto[m.end():fine]
            fine, contate = p.end(), contate + 1
        return ""
    return "" if not parole or any(p.lower() in _NON_DEL_NOME for p in parole) or any(tappe._COMANDO.fullmatch(p) for p in parole) else altre[1]


# «nella cartella Ricevute di casa, nei Documenti», «nella cartella Bollette, dentro la cartella Casa dei Documenti», «nella cartella Casa dei Documenti c'è la cartella Bollette»
_FINO_A_DOVE = re.compile(r"((?:\s{1,3}[\w'’-]{1,20}){1,4}?)(?=" + _DOPO_DI_LEI.pattern.replace("(?P<dove>", "(?:") + ")", _I)
_DENTRO_A = re.compile(r"\s{0,3},?\s{0,3}(?:(?i:che (?:sta|è|si trova))\s{1,3})?(?i:dentro(?:\s(?:alla|a|la))?|della cartella|nella cartella)\s{1,3}(?:(?i:cartella)\s{1,3})?([A-ZÀ-Þ0-9][\w'’-]{1,30}(?:\s[A-ZÀ-Þ0-9][\w'’-]{1,30}){0,2})")
_C_E_LA = re.compile(r"\s{0,3},?\s{0,3}(?i:c['’](?:è|e['’])|ho|trovi)\s{1,3}(?i:la|una)\s{1,3}(?i:cartella)\s{1,3}([A-ZÀ-Þ0-9][\w'’-]{1,30}(?:\s[A-ZÀ-Þ0-9][\w'’-]{1,30}){0,2})")
_NON_NEL_MEZZO = frozenset("che nel nella nelle nei nello dal dalla dai dalle sul sulla ci ho ha hai è e' c'è c'e' sono sta stanno mi ti si se il lo la i gli le un una uno tutto tutti tutte poi con per da non".split())


def _fino_a_dove(chiesto: str, fine: int) -> str:
    """« di casa» in «Ricevute di casa, nei Documenti». "" = non e' un nome che va avanti."""
    from . import tappe   # solo qui
    m = _FINO_A_DOVE.match(chiesto, fine)
    parole = m[1].split() if m else []
    return "" if not parole or any(p.lower() in _NON_NEL_MEZZO or tappe._COMANDO.fullmatch(p) for p in parole) or len(parole) == 1 and parole[0].lower() in _NON_DEL_NOME or parole[-1].lower() in _NON_DEL_NOME else m[1]


def _cartella_sua(chiesto: str, m: re.Match | None = None) -> str:
    """«Nella cartella Casa dei Documenti» → «Documenti/Casa». Conta solo dove dice «cartella»: «una ricerca sulla musica barocca» finiva nella Musica, «il cliente vuole la scrivania» sul
    Desktop (25/12/2026). "" = non ne ha nominata una."""
    m = m or pronti_file._CARTELLA_DETTA.search(chiesto) or pronti_file._CARTELLA_PRIMA.search(chiesto)
    chi = next((g for g in m.groups() if g), "").strip() if m else ""
    fine = m.end() if m else 0
    if chi and m.re in (pronti_file._CARTELLA_DETTA, pronti_file._CARTELLA_MINUSCOLA) and re.match(r"(?i)(?:sotto)?cartella|carpeta|dossier|pasta", m[0]) and chiesto[fine - 1] not in "»\"”" and (altre := _per_esteso(chiesto, m)):
        chi, fine = f"{chi} {' '.join(altre.split())}", fine + len(altre)
    che = lambda parola: next((n for n, come in lavoro_pc._CARTELLE if re.fullmatch(come, parola, _I)), "")  # noqa: E731
    if chi and (via := re.match(r"(?:[/\\][\w'’-]{1,40}){1,4}", chiesto[fine:])):   # «nella cartella Download/Fatture»
        primo, *resto = re.split(r"[/\\]", chi + via[0])
        sopra = None if che(primo) else _DOPO_DI_LEI.match(chiesto[fine + via.end():]) or _PRIMA_DI_LEI.search(chiesto[max(0, m.start() - 80):m.start()])   # «nella cartella Casa/Bollette dei Documenti»
        return "/".join(x for x in [che(sopra["dove"]) if sopra else "", che(primo) or primo, *resto] if x)
    if not chi or che(chi):
        return che(chi) if chi else ""
    if dentro := _DENTRO_A.match(chiesto, fine):
        sopra = _DOPO_DI_LEI.match(chiesto[dentro.end():])
        return "/".join(x for x in (che(sopra["dove"]) if sopra else "", che(dentro[1]) or dentro[1], chi) if x)
    if not _DOPO_DI_LEI.match(chiesto[fine:]) and m.re is not pronti_file._CARTELLA_PRIMA and (altre := _fino_a_dove(chiesto, fine)):
        chi, fine = f"{chi} {' '.join(altre.split())}", fine + len(altre)
    vicino = _DOPO_DI_LEI.match(chiesto[fine:]) or _PRIMA_DI_LEI.search(chiesto[max(0, m.start() - 80):m.start()])
    return "/".join(x for x in (che(vicino["dove"]) if vicino else "", chi) if x)


# «Crea la cartella Voli sul desktop», «comprimi la cartella Foto vacanze»: non c'e' da guardarci dentro.
_NUOVA_O_INTERA = re.compile(r"\b(?:(?:crea\w*|fa(?:mmi|i|re)|metti\w*|sposta\w*|estrai\w*|salva\w*|apri\w*|in)\s{1,3}(?:una|un['’]altra|la)|(?<!nella )(?<!della )(?<!dalla )(?<!ho una )(?<!ho la )nuova|(?:comprim|zip|elimin|cancell|cestin|butt|spost|copi|duplic|rinomin|apri|mostr|condivid)\w*(?:\s{1,3}\w{1,12}){0,2}\s{1,3}la)\s{1,3}(?:sotto)?$", _I)


# «Salvala nella cartella Assistenza», «mettili in una cartella Vecchie»: li' ci va il lavoro finito, e puo' darsi che non ci sia ancora.
_CI_VA_MESSO = re.compile(r"\b(?:salva|mett[aei]|spost|copi[aoe]|archivi[ao]|scaric|esport|save|put|move|copy|store|speicher|enregistr|mets|mettez|met[ae])\w*(?:\s{1,3}(?!(?:e|poi|che|dove|and|then|that|und|et|y)\b)[\w'’«»\".-]{1,30}){0,6}\s{1,3}(?:nell[ae]|dentro (?:all[ae]|l[ae])|sull[ae]|all[ae]|in|to|into|dans|en|im|na)\s{1,3}(?:the\s|la\s|una\s)?\s{0,3}$", _I)


# «Creami un foglio nella cartella Turni», «tienilo nella cartella…», «le ricevute vanno nella cartella Spese», «lo voglio nella cartella Contratti», «salvami il totale nella cartella Conti»: li' ci va il lavoro finito.
_CI_VA_ANCHE = re.compile(r"\b(?:tien\w{0,4}(?:l[oaie])|tieniteli|lasci\w{0,4}l[oaie]|v(?:a|anno|ada|adano)\b(?:\s\w{1,10}){0,2}|finir\w*|finisc\w*|l[oaie] (?:voglio|vorrei|metti|salvi)|(?:crea|cream|fa|famm|prepara|preparam|scriv|scrivim|gener|compil)(?:i|a|imi)\s{1,3}(?:un[ao']?|il|lo|la|due|tre)\b[^.;:!?\n]{0,60}?"
                          r"|(?:salva|mett|sposta|copia|archivi|scaric)\w*\s[^.;:!?\n]{1,60}?)\s{0,3}(?:nella|dentro (?:alla|la)|in|into|in the)\s{1,3}$", _I)
# «le ricevute della cartella Casa», «i verbali che stanno nella cartella Condominio»: e' da dove si prendono, anche dopo «metti»
_DA_LI = re.compile(r"\b(?:della|dalla|from|che (?:sono|sta(?:nno)?|trovi|ho|c['’][eè]|ci sono|tengo)(?:\s(?:gi[aà]|sempre|messo|salvato|tutt[ie])){0,2}|(?:file|testi|foto|documenti|fatture|ricevute|lettere|contratti|bollette|scansioni|verbali|appunti)\s{1,3}(?:nella|dentro (?:alla|la)|in))\s{0,3}(?:(?:nella|in|dentro|dentro la)\s{1,3})?$", _I)
# «Ignora la cartella Vecchie», «senza guardare nella cartella Vecchie», «la cartella Vecchie lasciala stare»: e' proprio quella da non aprire (1/1/2027, controllo del codice)
_NON_QUELLA = re.compile(r"\b(?:senza|meno|ignor\w*|salt(?:a|ate|iamo|ando)|trascur\w*|evit\w*|tralasci\w*|lasci\w{0,4}\s{1,3}(?:stare|perdere|fuori)|a parte|tolta|tolto|senza\s{1,3}(?:guard\w*|apr\w*|tocc\w*|cont\w*|legg\w*|consider\w*)|fuorch[eé]|all['’]infuori d\w{1,4}|skip|ignore|except|apart from|leave out)\b(?:\s{1,3}(?:in|la|nella|quello|che|c['’]è|dentro|alla|sta|il|contenuto|della|the|folder)){0,5}\s{0,3}$", _I)
_LASCIALA = re.compile(r"^\s{0,3},?\s{0,3}no\b|^[^.;:!?\n]{0,40}?\b(?:(?:lasci|ignor|salt|tralasci|trascur|evit)\w{0,3}la\b|non\s{1,3}(?:la\s{1,3}(?:guard|tocc|apr|cont|consider|legg)\w*|(?:guard|tocc|apr|cont|consider|legg)\w{1,5}la\b|serve\b|c['’]entra|(?:mi\s{1,3}|ci\s{1,3})(?:serve|interessa)\b|va (?:guardat|contat|apert)a))", _I)
# «Il risultato deve stare nella cartella Conti»: li' ci va, non c'e' ancora
_DEVE_STARE = re.compile(r"\b(?:dev[eo]\w*|dovr\w+|va(?:nno)?|vorrei|voglio)\s{1,3}(?:che\s{1,3})?(?:(?:poi|anche)\s{1,3})?(?:stare|stia|andare|vada|finire|finisca|essere (?:mess|salvat)\w|mess[oaie]|salvat[oaie]|trovarl\w|avere)\b(?:\s{1,3}[\w'’]{1,12}){0,3}?\s{0,3}(?:nella|dentro (?:alla|la)|in)?\s{0,3}$", _I)
_APRI_E_POI = re.compile(r"^[^.!?\n]{0,80}?\b(?:e|poi|,)\s{1,3}(?:dimmi|fammi|fai|somma\w*|conta\w*|guarda\w*|legg\w+|calcola\w*|controlla\w*|trova\w*|rinomin\w*|tell|sum|count|find)\b", _I)


def _non_e_da_guardare(c: str, m: re.Match) -> bool:
    """Quella cartella e' da fare, ci va messo il lavoro finito, o l'ha nominata per dire «non quella»."""
    prima = re.split(r"[.;:!?\n]", c[max(0, m.start() - 120):m.start()])[-1]
    if re.search(r"\b(?:non|no|tranne|escluse?|eccetto|not)\b(?:\s[\w'’]{1,12}){0,4}\s{0,3}$", prima[-60:], _I) and not re.search(r"\bnon (?:mi )?(?:ricord|so|trov|riesc|capisc)", prima, _I):
        return True
    if _NON_QUELLA.search(prima) or _LASCIALA.search(c[m.end():m.end() + 80]) or _DEVE_STARE.search(prima):
        return True
    if _DA_LI.search(prima):
        return False
    if _NUOVA_O_INTERA.search(c[max(0, m.start() - 50):m.start()]):
        return not (re.search(r"\bapri\w*\s{1,3}la\s{1,3}$", prima, _I) and _APRI_E_POI.search(c[m.end():m.end() + 200]))
    return bool(_CI_VA_MESSO.search(prima) or _CI_VA_ANCHE.search(prima))


def da_guardare(chiesto) -> str:
    """«Nella cartella Rimborsi, nei Documenti, ci sono i foglietti…»: «Documenti/Rimborsi», che si guarda per prima cosa. Solo se dice anche dove sta. "" = non c'e', la deve fare Jack, o ci va messo il lavoro finito."""
    c = chiesto[:3000] if isinstance(chiesto, str) else ""
    trovate = list(pronti_file._CARTELLA_DETTA.finditer(c))[:6]
    for m in sorted([*trovate, *(x for x in list(pronti_file._CARTELLA_MINUSCOLA.finditer(c))[:6] if not any(x.start() < y.end() and y.start() < x.end() for y in trovate))], key=lambda x: x.start()):   # «nella cartella ricevute dei documenti»
        if not _non_e_da_guardare(c, m) and "/" in (dove := _cartella_sua(c, m)):
            sotto = _C_E_LA.match(c, m.end() + (v.end() if (v := _DOPO_DI_LEI.match(c[m.end():])) else 0))
            return f"{dove}/{sotto[1]}" if sotto else dove
    return ""


def serve(stato: dict, chiesto) -> bool:
    """In Jack Code, per un lavoro che riguarda il suo computer. «Fammi un PDF con la ricetta», e basta: quello si scarica dalla chat, come sempre."""
    in_linea = bool(stato.get("progetto_codice")) and not stato.get("luogo_pc")   # un progetto coi file su Jack; le sessioni su un PC hanno tutte e due le cose
    if not isinstance(chiesto, str) or resta_qui(chiesto) or not stato.get("pc_utente") or in_linea or stato.get("schermo_fermato") or (stato.get("modo") or permessi_code.PREDEFINITO) == "piano":
        return False
    return bool(stato.get("letti_dove") or stato.get("programma_nominato") or lavoro_pc.cartella_chiesta(chiesto) or lavoro_pc.e_uso(chiesto))


_FINO_A = re.compile(r"[,.;:!?)(\n»\"”“«]")


def nomi_piu_lunghi(cartella, chiesto) -> list[str]:
    """«Nella cartella fatture da pagare dimmi il totale», e si apriva «fatture», che c'e' anche lei (il quarto ricontrollo, 1/1/2027). I nomi piu' lunghi detti dall'utente, dal piu' lungo: quale c'e' davvero lo dice il computer."""
    nome, detto = re.split(r"[\\/]", str(cartella or "").rstrip("\\/"))[-1].strip(), " ".join(str(chiesto or "")[:3000].split())
    if not 2 <= len(nome) <= 60:
        return []
    for m in re.finditer(rf"(?i)\b(?:cartella|sottocartella|folder|dossier)\s(?:chiamata\s|che si chiama\s)?[«\"“]?{re.escape(nome)}(?=\s)", detto):
        if _DOPO_DI_LEI.match(detto[m.end():]):   # «la cartella Nuove dei Documenti»: il nome e' finito
            continue
        altre = _FINO_A.split(detto[m.end():m.end() + 90])[0].split()[:6]
        return [f"{nome} {' '.join(altre[:n])}" for n in range(len(altre), 0, -1)]
    return []


def quella_intera(cartella, chiesto, elenco) -> str:
    """La cartella col nome piu' lungo fra quelle che ci sono («- fatture da pagare/ (2 file)»). elenco: com'e' la cartella sopra. "" = va bene quella."""
    ci_sono = {liscio(n): n for n in re.findall(r"(?m)^- ([^\n/]{1,120})/", str(elenco or ""))}
    return next((re.sub(r"[^\\/]+$", "", str(cartella).rstrip("\\/")) + ci_sono[liscio(n)] for n in nomi_piu_lunghi(cartella, chiesto) if liscio(n) in ci_sono), "")


def _dei_letti(stato: dict) -> str:
    """La cartella dei file che ha letto per farlo, se e' una sola: l'Excel delle ricevute sta con le ricevute."""
    dove = {re.sub(r"[\\/][^\\/]*$", "", str(p)) for p in (stato.get("letti_dove") or {}).values() if re.search(r"[\\/]", str(p))}
    return dove.pop() if len(dove) == 1 else ""


_LI_DENTRO = re.compile(r"\bsempre\s{1,3}(?:dentro|nella|nello|in|lì|li|là)\b|\b(?:lì|li|là) dentro\b|\bnella stessa cartella\b|\bc['’][eè]\s{1,3}(?:la|una) cartella\b", _I)


_METTILO = re.compile(r"\b(?:mett(?:il[oa]|imel[oa]|etel[oa]|erl[oa])|salv(?:al[oa]|amel[oa]|atel[oa]|arl[oa])|lasci(?:al[oa]|amel[oa])|put\s{1,3}it|save\s{1,3}it|leave\s{1,3}it)\b(?P<dove>[^.;:!?\n]{1,80})", _I)


# «Mi fai un foglio solo, in PDF? Per ognuno quanto spendiamo… Salvalo sul desktop»: «per ognuno» dice che cosa c'e' dentro, il foglio e' uno (1/1/2027: era finito accanto ai preventivi)
_UNO_SOLO = re.compile(r"\b(?:un|uno|una|in)\s{1,3}(?:(?:sol[oa]|unic[oa])\s{1,3}(?:fogli[oa]|file|documento|pdf|word|excel|tabella|pagina)|(?:fogli[oa]|file|documento|pdf|word|excel|tabella)(?:\s{1,3}(?:pdf|word|excel))?\s{1,3}(?:sol[oa]|unic[oa]))\b", _I)


def _mettilo_li(chiesto: str, intera: str) -> str:
    """«Preparale una lettera… Firma Tiziana Leoni, e mettila sul desktop»: diviso in tappe, il posto finiva in un'altra e la lettera nei Documenti (27/12/2026). Solo se il documento da fare e' uno."""
    if not intera or intera == chiesto or len(_UNA_LETTERA.findall(intera[:6000])) > 1 or piu_d_uno(_PER_OGNI.sub(" ", intera) if _UNO_SOLO.search(intera[:6000]) else intera):
        return ""
    posti = {p for m in _METTILO.finditer(intera[:6000]) if (p := lavoro_pc.cartella_chiesta("salvala" + m["dove"]))}
    return posti.pop() if len(posti) == 1 else ""


_METTI = r"(?:mett(?:il[oaei]|imel[oaei]|etel[oaei]|erl[oaei])|salv(?:al[oaei]|amel[oaei]|atel[oaei]|arl[oaei])|lasci(?:al[oaei]|amel[oaei]))"
_LI_ANCHE_LEI = re.compile(rf"\b(?:{_METTI}|v(?:a|anno|ada)\smess[oaei])\s{{1,3}}(?:(?:sempre|pure|anche|poi)\s){{0,2}}(?:l[iìí]\b(?![’'])|l[aà]\b(?=\s?(?:[.,;:!?\n]|\Z|anche|con|insieme|dentro|pure))|(?:insieme|accanto|vicino|assieme)\s(?:a(?:lle|gli|i)?|con\s(?:le|gli|i))\s(?:altr[ie]|quell[ie])|con\s(?:le|gli|i)\saltr[ie]|(?:dove|con)\s(?:sono|stanno|ci sono)\s(?:le|gli|i)\saltr[ie])", _I)


def _li_con_le_altre(stato: dict, chiesto: str) -> str:
    """«Uguale a quelle di prima, che sono nella cartella fatture: mettila lì anche lei», e la fattura finiva nei Documenti (2/1/2027, AI vera). Solo una cartella che il PC ha gia' fatto vedere, e che lui ha nominato; "" = non si sa."""
    detto = str(chiesto or "")[:6000]
    if not (m := _LI_ANCHE_LEI.search(detto)) or re.search(r"(?i)\bnon\s(?:\w+\s)?\Z", detto[:m.start()]) \
            or re.match(r"(?i),?\s{1,3}(?:sul|sulla|nei|nel|nella|negli|in|dentro|fra|tra|accanto)\b(?!\s(?:quella|questa|stessa|la stessa|cartell\w+)\b)", detto[m.end():]):   # «mettilo lì sul Desktop» (revisore, 2/1/2027)
        return ""
    viste = {re.sub(r"/?[^/]*$", "", str(d).replace("\\", "/")) for d in stato.get("documenti_letti") or ()}
    for testo in stato.get("letti_pc") or ():
        viste.add(nomi_da_esempio.nell_elenco(str(testo))[0].replace("\\", "/").rstrip("/"))
    piano, dove_dice = liscio(detto), {}
    if len(piano) != len(detto):
        return ""
    for v in viste:
        if not v or len(nome := liscio(v.split("/")[-1]).strip()) < 2:
            continue
        for x in re.finditer(rf"\b(?:cartell(?:a|ina)|folder)\s(?:di nome\s|chiamata\s|dei\s|delle\s|degli\s)?[«\"“']?{re.escape(nome)}(?![\w'’-])", piano):
            dove_dice.setdefault(x.start(), set()).add(v)
    prima, dopo = [p for p in dove_dice if p < m.start() and not re.match(r"(?i),?\s{1,3}(?:nella|in una) cartell", detto[m.end():])], [p for p in dove_dice if p > m.start() and not re.search(r"[.!?\n]", detto[m.end():p])]
    posti = dove_dice[max(prima)] if prima else dove_dice[min(dopo)] if dopo else set()
    return next(iter(posti)) if len(posti) == 1 else ""


def dall_ai(a: dict) -> str:
    """La cartella che ha scritto l'AI: in «cartella», o in «in» col nome del file in fondo («Documenti/fatture/fattura 17-2026.docx»)."""
    if str(a.get("cartella") or "").strip() or not isinstance(a.get("in"), str):
        return str(a.get("cartella") or "")
    detta = a["in"].strip().strip("\"'«»").replace("\\", "/").rstrip("/")
    return re.sub(r"/?[^/]*$", "", detta) if re.search(r"\.\w{2,5}$", detta) else detta


def _per_intero(stato: dict, nome: str, chiesto: str) -> list[str]:
    """«Nella cartella Conto vendita»: si leggeva «Conto», e il foglio finiva nei Documenti (AI vera, 27/12/2026). Il nome intero e' quello della cartella dove ha letto; se no, le parole dell'utente fino alla virgola, da provare."""
    if not nome or "/" in nome or "\\" in nome or not re.fullmatch(r"[\w'’-]{2,40}", nome):
        return [nome] if nome else []
    detto = str(chiesto or "")[:6000]
    lunghi = dict.fromkeys(m[1] for m in re.finditer(rf"(?<!\w)({re.escape(nome)}(?: [\w'’-]{{2,20}}){{1,3}}+)(?=\s?[,.;:!?)\n»\"”]|\Z)", detto))
    for letto in [*(stato.get("documenti_letti") or {})][:200]:
        pezzi = str(letto).replace("\\", "/").split("/")[:-1]
        for i, p in enumerate(pezzi):
            if liscio(p).startswith(liscio(nome) + " ") and re.search(rf"(?<!\w){re.escape(liscio(p))}(?!\w)", liscio(detto)):
                return ["/".join(pezzi[:i + 1])]
    certi = [x for x in lunghi if detto.count(x) > 1]
    return [*certi, nome, *(x for x in lunghi if x not in certi)][:3]


def dove(stato: dict, chiesto: str, detta="") -> list[str]:
    """Le cartelle in cui provare, dalla piu' giusta: quella che ha detto l'utente, quella che ha capito l'AI, quella scelta per la sessione, quella dei file letti, i Documenti."""
    luogo, sua, detta = stato.get("luogo_pc") or {}, _mettilo_li(chiesto, str(stato.get("richiesta_intera") or "")) or lavoro_pc.cartella_chiesta(chiesto), str(detta or "").strip().strip("\"'«»").rstrip("\\/")
    if sua and not detta.lower().startswith(sua.lower() + "/"):   # «nei Documenti»: vale piu' di quella dell'AI, se non e' una li' dentro
        detta = sua
    scelta = str(luogo.get("cartella") or "") if luogo.get("tipo") != "sessione" else ""   # senza tipo: una cartella scelta da lui
    # In un lavoro a tappe la cartella puo' averla detta in un'altra tappa: «dentro Attestati…» valeva per le cartelle, e il foglio finiva nei Documenti (26/12/2026)
    intera = str(stato.get("richiesta_intera") or "")
    tutto = f"{chiesto}\n{intera}"
    return list(dict.fromkeys(x for x in (_li_con_le_altre(stato, intera or chiesto), *_per_intero(stato, detta, tutto), scelta, _dei_letti(stato),
                                             *_per_intero(stato, "" if sua else _cartella_sua(chiesto) or (_cartella_sua(intera) if _LI_DENTRO.search(intera[:6000]) else ""), tutto), "Documenti") if x))


_COSE = r"(?:lettere|documenti|file|fogli|pdf|word|excel|presentazioni|versioni|copie|relazioni|contratti|moduli|preventivi|fatture|ricevute|verbali|testi|letters|documents|files|sheets|copies|versions)"
_PIU_D_UNO = re.compile(rf"\b(?:due|tre|quattro|cinque|sei|sette|otto|nove|dieci|\d{{1,2}}|two|three|four|five|both|entramb[ie]|tutt[ie] e due|le|i|dei|delle|the|alcun[ie]|tant[ie]|vari[ei]?)\s+(?:\w+\s+)?{_COSE}\b|"
                        r"\b(?:e|ed|and|poi|più|plus)\s+(?:poi\s+|anche\s+|also\s+)?(?:una?|uno|a|an|another|l'altr[ao])\s+\w|"
                        r"\b(?:e|ed|and)\s+(?:anche\s+|also\s+)?(?:il|la|lo|l'|the)\s*(?:letter[ae]?|verbale|riassunto|traduzione|relazione|preventivo|contratto|fattura|documento|foglio|tabella|presentazione|versione|copia|summary|translation|report)\b|"
                        r"\b(?:e|ed|poi|più)\s+(?:poi\s+|anche\s+|pure\s+)?quell[oaie]\s+(?:per|di|del|dell[oaie]?|dei|degli|con|senza|a|al|all[ae]?|ai|in)\b|"
                        r"\bper (?:ogni|ognun[oa]|ciascun[oa]?)\b|\bfor each\b", _I)
_A_TRE = re.compile(r"\b(?:[Pp]er|[Aa]d?|[Dd]i)\s{1,3}[A-ZÀ-Ý][\w'’]{1,24}(?:\s[A-ZÀ-Ý][\w'’]{1,24})?(?:,\s{1,3}[A-ZÀ-Ý][\w'’]{1,24}(?:\s[A-ZÀ-Ý][\w'’]{1,24})?){1,20}\s{1,3}e\s{1,3}[A-ZÀ-Ý]")   # «l'attestato per Anna, Marco e Luca»


_DA_FARE = re.compile(rf"\b{_CREA}\b", _I)
# «Fammi una lettera per Rossi. Poi fammi una lettera per Bianchi», in due frasi: sono due lo stesso (26/12/2026)
_UNA_LETTERA = re.compile(r"\b(?:una?|uno|an?|einen?|eine|une|uma|um)\s{1,3}(?:(?:nuov[oa]|altr[oa]|new|other|breve|bella)\s{1,3})?(?:lettera|documento|relazione|verbale|preventivo|contratto|fattura|ricevuta|letter|document|report|brief|dokument|lettre|carta|documento)\b", _I)
_PER_OGNI = re.compile(r"\bper (?:ogni|ognun[oa]|ciascun[oa]?)\b|\bfor (?:each|every)\b", _I)


# «un sollecito al signor Rossi, che deve 480 euro, e al signor Bianchi, che ne deve 510»: sono due (26/12/2026: il secondo prendeva il posto del primo)
_ALLE_PERSONE = re.compile(r"\b(?:[Aa]d?|[Aa]l|[Aa]llo|[Aa]lla|[Aa]i|[Pp]er|[Ff]or|[Tt]o|[Aa]n|[Ff]ür|[Pp]our|[ÀàAa]u?|[Pp]ara|[Aa]o)\s{1,3}(?:(?:il|lo|la|the|den|die|le|el|o|a)\s{1,3})?(?:(?:[Ss]ignor[ae]?|[Ss]ig\.?(?:r?a|na)?|[Dd]ott\.?(?:or|oressa|ssa)?|[Aa]vv\.?|M(?:r|rs|s)\.?|[Hh]errn?|[Ff]rau|"
                           r"[Mm]onsieur|[Mm]adame|[Ss]eñora?|[Ss]enhora?|[Cc]liente|[Dd]itta)\s{1,3})?(?P<chi>[A-ZÀ-Ý][^\W\d_]{1,24})")
_E_POI = re.compile(r"(?:,|;|\b(?:e|ed|and|und|et|y|poi|più))\s{1,3}(?:(?:poi|anche|also|auch|aussi)\s{1,3})?\Z")


def _a_due_persone(testo: str) -> bool:
    detti = [m for m in _ALLE_PERSONE.finditer(testo) if liscio(m["chi"]) not in ("word", "excel", "pdf", "desktop", "documenti", "download", "natale", "pasqua", "jack", "gennaio", "italia")]
    return any(liscio(x["chi"]) != liscio(y["chi"]) and _E_POI.search(testo[max(0, y.start() - 20):y.start()]) and not re.search(r"[.!?\n]", testo[x.end():y.start()]) for x, y in zip(detti, detti[1:]))


def piu_d_uno(chiesto) -> bool:
    """Ha chiesto piu' di un documento («una lettera per Mario e una per Anna»): il secondo con lo stesso nome e' un altro, non il primo rifatto (25/12/2026: prendeva il suo posto, e la
    lettera di Mario finiva nel cestino). Nel dubbio si': un file in piu' si butta, uno perso no."""
    chiesto = str(chiesto or "")[:3000]
    m = _DA_FARE.search(chiesto)   # «ci sono cinque ricevute: fammi un foglio Excel…»: conta quello che c'e' da fare
    da_fare = chiesto[m.start():] if m else chiesto
    return bool(_PIU_D_UNO.search(da_fare) or _A_TRE.search(da_fare) or _a_due_persone(da_fare) or len(_UNA_LETTERA.findall(da_fare)) > 1 or m and _PER_OGNI.search(re.split(r"[.!?;:\n]", chiesto[:m.start()])[-1]))   # «per ogni cliente fammi una lettera»


_DI_QUEL_TIPO = {   # le parole con cui si chiede un documento cosi': «un foglio Excel» e' una volta sola
    ".xlsx": re.compile(r"\b(?:(?:fogli[oa]?|tabell[ae]|file|document[oi]|tables?|spreadsheets?|sheets?)\s+(?:di calcolo\s+)?(?:in\s+|di\s+)?)?(?:excel|xlsx)\b|\b(?:fogli[oa]? di calcolo|tabell[ae]|fogli[oa]?|spreadsheets?|sheets?|tables?)\b", _I),
    ".docx": re.compile(r"\b(?:(?:letter[ae]|relazion[ei]|verbal[ei]|testi?|file|document[oi]|letters?|reports?|documents?)\s+(?:in\s+|di\s+)?)?(?:word|docx)\b|\b(?:letter[ae]|relazion[ei]|verbal[ei]|document[oi]|letters?|reports?|documents?)\b", _I)}
_TANTI = re.compile(r"\A(?:fogli(?! di calcolo)|tabelle|lettere|relazioni|verbali|documenti|testi|spreadsheets|sheets|tables|letters|reports|documents)\b", _I)
_NUMERO = re.compile(r"\b(?:due|tre|quattro|cinque|sei|sette|otto|nove|dieci|\d{1,2}|i|gli|le|dei|degli|delle|alcun[ie]|tant[ie]|vari[ei]?|two|three|four|five|some|both|entramb[ie])\s+(?:\w+\s+)?\Z", _I)
# «una lettera in Word per il centro… La lettera la firmo io»: e' ancora quella (26/12/2026). «La lettera per il condominio e la lettera per l'amministratore» sono due.
_DI_PRIMA = re.compile(r"\b(?:il|lo|la|quest[oa]|quell[oa]|quel|the|this|that|das|der|die|den|le|cette|ce|el|esta|este|o|a|essa|esse)\s{1,3}\Z", _I)
_E_UN_ALTRO = re.compile(r"\s{1,3}(?:in\s+\w+\s+)?(?:per|a|ad|al|allo|alla|ai|agli|alle|di|del|dello|della|dei|con|for|to|of|with|für|an|mit|pour|à|au|avec|para|de|con|com)\b", _I)
_UN_ALTRO = re.compile(r"\b(?:per|for)\s+(?:ogni|ognun[oa]|ciascun[oa]?|tutt[ie]|each|every|all)\b|\b(?:altr[oaie]|another|other|copi[ae]|cop(?:y|ies)|version[ei]?|versions?|volte|entramb[ie]|both)\b|"
                       r"(?:,|\b(?:e|ed|o|and|or|poi|più))\s+(?:poi\s+|anche\s+|also\s+)?(?:una?|uno|one|a)\s+(?:per|a|ad|al|allo|alla|ai|alle|con|di|del|della|senza|for|to|with|of|without)\b", _I)


def uno_di_questi(chiesto, est: str) -> bool:
    """Di documenti di quel tipo ne ha chiesto uno solo, anche se insieme ne vuole uno d'un altro («un foglio Excel e una lettera in Word»): un secondo con lo stesso titolo e le stesse righe e' il primo
    corretto. «Due preventivi uguali, uno con 3 pezzi e uno con 4» no: restano tutti e due (26/12/2026). Nel dubbio no: un file in piu' si butta, uno perso non torna."""
    chiesto = str(chiesto or "")[:3000]
    if not piu_d_uno(chiesto):
        return True
    m = _DA_FARE.search(chiesto)
    volte = list(_DI_QUEL_TIPO[est].finditer(chiesto, m.start() if m else 0)) if est in _DI_QUEL_TIPO else []
    volte = [v for k, v in enumerate(volte) if not k or not (_DI_PRIMA.search(chiesto[max(0, v.start() - 20):v.start()]) and not _E_UN_ALTRO.match(chiesto, v.end()))]
    if est == ".docx" and _a_due_persone(chiesto[m.start():] if m else chiesto) or len(volte) != 1 or _TANTI.match(volte[0].group()) or _NUMERO.search(chiesto[max(0, volte[0].start() - 30):volte[0].start()]):
        return False
    pezzi = re.split(r"[.!?;\n]", chiesto[:volte[0].start()])[-1].split(",")   # «una cartella per ogni persona, e una lettera»: per ogni persona e' la cartella; «per ogni cliente, fammi una lettera»: la lettera
    return not (len(pezzi) > 1 and _UN_ALTRO.match(pezzi[0].strip()[:200])) and not _UN_ALTRO.search(pezzi[-1][-200:] + " # " + re.split(r"[.!?;\n]", chiesto[volte[0].end():volte[0].end() + 90])[0])


def nel_titolo(titolo) -> tuple[str, str]:
    """(la cartella, il titolo): un'AI ha intitolato il foglio «Desktop/Rimborsi_Dicembre_2026.xlsx», e il file si chiamava «Desktop Rimborsi_Dicembre_2026.xlsx» (31/12/2026). «Entrate/Uscite» resta un titolo."""
    t = str(titolo or "").strip()
    m = re.match(r"(?:[A-Za-z]:[\\/]|~[\\/]|[\\/])?(?:[^\\/\n]{1,60}[\\/]){0,6}?(?=(?P<casa>" + "|".join(come for _n, come in lavoro_pc._CARTELLE) + r")[\\/])", t, _I)
    pezzi = [x.strip() for x in re.split(r"[\\/]+", t[m.end():]) if x.strip()] if m else []
    if not m or not (m.end() or len(pezzi) > 2 or re.search(r"\.\w{3,4}$", t)):   # «Musica/Balli» e «Download/Upload a confronto» sono titoli: un posto ha il percorso intero, o il tipo del file in fondo
        return "", t
    pezzi[0] = next(n for n, come in lavoro_pc._CARTELLE if re.fullmatch(come, m["casa"], _I))
    return "/".join(pezzi[:-1]), pezzi[-1] if len(pezzi) > 1 else ""


def nome(chiesto: str, titolo, est: str, usati=()) -> str:
    """Come si chiama il file: il nome che ha detto l'utente (per il primo, se ne ha chiesti due), se no il titolo che gli ha dato l'AI."""
    detto, titolo = lavoro_pc.salva_come(chiesto), next(iter(titolo), "") if isinstance(titolo, (list, tuple)) else titolo
    titolo = nel_titolo(titolo)[1]
    if detto and str(titolo or "").strip() and piu_d_uno(chiesto) and nome(f"salvala come «{detto}»", "", est).lower() in usati:
        detto = ""
    come = detto or str(titolo or "")
    come = re.sub(r"\s+", " ", re.sub(r"[\\/:*?\"<>|\x00-\x1f]+", " ", come)).strip(" .")
    come = re.sub(r"(?i)\.(?:docx?|xlsx?|pptx?|pdf|txt|csv|ics|vcf)$", "", come).strip(" .")[:90].strip()
    return (come or {".xlsx": "Foglio", ".pptx": "Presentazione", ".csv": "Tabella", ".ics": "Eventi", ".vcf": "Contatti", ".txt": "Testo"}.get(est, "Documento")) + est


def da_scaricare(chiesto, titolo, estensione: str) -> str:
    """Il nome con cui un file si scarica dalla chat: «Contratto di affitto.docx». Prima si chiamavano tutti «Scarica il documento Word» (31/12/2026). "" = non ne ha uno suo."""
    n = nome(chiesto if isinstance(chiesto, str) else "", titolo, "." + estensione)
    n = re.sub(r"\s+", " ", re.sub(r"[\[\]()`*_~!<>]+", " ", n[:-len(estensione) - 1])).strip(" .-")
    return f"{n[:70].strip()}.{estensione}" if re.search(r"\w{2}", n) and n not in ("Documento", "Foglio", "Presentazione", "Testo") else ""


def _solo_un_segno(file: str, detto: str) -> bool:
    """«da_richiamare.txt» per «da richiamare»: lo stesso nome, coi trattini dell'AI."""
    parole = lambda x: " ".join(re.findall(r"[^\W_]+", liscio(re.sub(r"(?i)\.(?:docx?|xlsx?|pptx?|pdf|txt|md|csv|odt|rtf|html?)$", "", x.strip()))))  # noqa: E731
    return parole(re.split(r"[\\/]", file)[-1]) == parole(detto)


def col_nome_suo(stato: dict, argomenti: dict, chiesto) -> str:
    """«Scrivimi i nomi in un file a parte, chiamalo da richiamare», e l'AI lo stava chiamando «richiamare.txt» (25/12/2026): il percorso col nome che ha detto lui. "" = va bene com'e'.
    Un file che c'e' gia', o nominato da lui, tiene il suo; e il nome si da' a un file solo."""
    detto = lavoro_pc.salva_come(chiesto)
    file = argomenti.get("file")
    file = [file] if isinstance(file, str) else [str(x) for x in file or []]
    if not detto or len(file) != 1 or not file[0].strip() or (piu_d_uno(chiesto) or lavoro_pc.da_aggiungere(chiesto) or str(argomenti.get("in_fondo")).lower() in ("true", "si", "sì", "1")) and not _solo_un_segno(file[0], detto):
        return ""
    prima, taglio, ultimo = file[0].strip().replace("\\", "/").rpartition("/")
    m = re.search(r"\.[A-Za-z][A-Za-z0-9]{0,4}$", ultimo)
    base, est = (ultimo[:m.start()], m[0]) if m else (ultimo, "")
    solo = re.sub(r"(?i)\.(?:docx?|xlsx?|pptx?|pdf|txt|md|csv|odt|rtf|html?)$", "", detto).strip()
    dati = stato.setdefault("nomi_dati", {})
    if liscio(base) == liscio(solo) or liscio(ultimo) == liscio(detto) or dati.get(liscio(solo), liscio(base)) != liscio(base) or len(liscio(base)) > 2 and re.search(rf"(?<!\w){re.escape(liscio(base))}\.\w", liscio(chiesto)) \
            or any(liscio(str(p).replace("\\", "/").rpartition("/")[2]) == liscio(ultimo) for p in stato.get("documenti_letti") or ()):
        return ""
    dati[liscio(solo)] = liscio(base)
    return prima + taglio + (detto if detto != solo else solo + (est or ".txt"))


# ------------------------------------------------------------------ un testo dentro a un Word o a un Excel

_FORMATO = {"docx": "word", "doc": "word", "odt": "word", "xlsx": "excel", "xls": "excel", "ods": "excel", "xlsm": "excel", "pdf": "pdf",
            "pptx": "presentazione", "ppt": "presentazione", "odp": "presentazione"}


def formato(percorso) -> str:
    """Che cosa dovrebbe essere quel file: «word», «excel», «pdf», «presentazione». "" = un file di testo, che si scrive com'e'."""
    m = re.search(r"\.([A-Za-z]{2,7})[\"'»\s]*$", str(percorso or ""))
    return _FORMATO.get(m[1].lower(), "") if m else ""


def sezioni(testo: str) -> list[dict]:
    """Un testo scritto dall'AI, coi titoli segnati con «#», nelle parti di un documento."""
    parti, titolo, righe = [], "", []
    for r in str(testo or "").replace("\r\n", "\n").split("\n"):
        if m := re.match(r"#{1,4}\s+(\S.*)$", r):
            parti.append({"titolo": titolo, "testo": "\n".join(righe).strip()})
            titolo, righe = m[1].strip().strip("*").strip(), []
        else:
            righe.append(r)
    parti.append({"titolo": titolo, "testo": "\n".join(righe).strip()})
    return [p for p in parti if p["titolo"] or p["testo"]]


def si_compone(percorso, testo) -> bool:
    """Un testo per un Word o un PDF: il documento vero lo fa l'app, con quelle parole. Un Excel e una presentazione no: caselle e pagine le deve dire l'AI."""
    return formato(percorso) in ("word", "pdf") and bool(str(testo or "").strip()) and not re.match(r"\s*(?:<[!?a-z]|\{\\rtf|%PDF|PK)", str(testo), _I)


def non_e_un_testo(percorso, testo="") -> str:
    """Scrivere del testo in «Scontrini.xlsx» fa un file che non si apre: la chiamata giusta, pronta da riempire. "" = si scrive (o lo compone l'app)."""
    che = formato(percorso)
    if not che or si_compone(percorso, testo):
        return ""
    titolo = re.sub(r"\.[A-Za-z]{2,7}[\"'»\s]*$", "", re.split(r"[\\/]", str(percorso))[-1]).strip() or "Documento"
    li = re.sub(r"[\\/][^\\/]*$", "", str(percorso).strip()) if re.search(r"[\\/]", str(percorso)) else ""   # «Desktop/licei.xlsx»: il posto era giusto, e rifacendola si perdeva (26/12/2026)
    qui = {"cartella": li} if li else {}
    if che == "excel":
        prima = next((r for r in str(testo or "").splitlines() if r.strip()), "")
        colonne = [c.strip().strip('"') for c in re.split(r"[;\t,|]", prima) if c.strip()][:8]
        colonne = colonne if 1 < len(colonne) and not any(re.search(r"\d", c) for c in colonne) else ["Data", "Negozio", "Importo"]
        sue = tabelle_scritte.dal_testo(testo) or [colonne, ["…"] * len(colonne)]   # le righe le ha gia' scritte: tornano tutte, non da ricopiare
        chiama = "crea_file con " + json.dumps({"formato": "excel", "titolo": titolo, **qui, "fogli": [{"nome": titolo[:31], "righe": sue}]}, ensure_ascii=False) + ": una lista per ogni riga, i numeri scritti come numeri (132.75)"
    elif che == "presentazione":
        chiama = "crea_presentazione, con «titolo» e «diapositive»" + (f" e «cartella»: «{li}»" if li else "")
    else:
        chiama = "crea_file con " + json.dumps({"formato": che, "titolo": titolo, **qui, "sezioni": [{"titolo": "", "testo": "…"}]}, ensure_ascii=False)
    return (f"NON SCRITTO: {'un foglio Excel' if che == 'excel' else 'una presentazione' if che == 'presentazione' else 'un documento Word' if che == 'word' else 'un PDF'} non e' un file di testo: "
            f"scritto cosi' non si apre. Usa {chiama}. Il file vero lo fa l'app, e lo mette da sola nella cartella dell'utente."
            + (" Se invece quel foglio c'e' gia' e va cambiato, non rifarlo: pc_foglio." if che == "excel" else ""))


# ------------------------------------------------------------------ una lettera non ha il titolo sopra

_LETTERA = re.compile(r"\b(?:oggetto|subject|betreff|objet|asunto|assunto)\s*:|\bspett(?:\.|abile|\.?le)\b|\begregi[oa]?\b|\bgentil(?:e|issim[oa])\b|\bdear\b|\bsehr geehrte|\bmadame, monsieur|\bestimad[oa]", _I)
_SALUTI = re.compile(r"\b(?:(?:cordiali|distinti|cari) saluti|in fede|la ringrazio|vi ringrazio|sincerely|(?:kind|best) regards|mit freundlichen gr[üu]ßen|cordialement|salutations|atentamente|un saludo|atenciosamente)\b", _I)


def e_una_lettera(parti) -> bool:
    """Comincia con «Spett.le…», o con l'oggetto, e finisce coi saluti: in cima non ci va «Lettera di disdetta» a caratteri grandi. Il titolo resta il nome del file."""
    testo = "\n".join(str(p.get("testo") or "") if isinstance(p, dict) else str(p) for p in parti if p) if isinstance(parti, list) else ""
    return bool(_LETTERA.search(testo[:1500]) and _SALUTI.search(testo[-600:]))
