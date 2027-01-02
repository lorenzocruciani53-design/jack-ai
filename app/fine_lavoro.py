"""Prima di dire «fatto» su un lavoro al computer (24/12/2026).

Provando Jack con un'AI vera, tre risposte sbagliate avevano l'aria di essere giuste:
- «Fatto ✓ Ho registrato il carico»: la fila di gesti si era fermata un passo prima di «Registra carico», e quel pulsante non l'aveva mai premuto;
- «La fattura 118 e' di 1.240 euro»: il 118 non era fra le righe lette, e quello era l'importo di un'altra fattura dello stesso cliente;
- «Trovalo, aprilo e dimmi quando scade»: la data giusta, ma il documento non l'aveva aperto;
- «Ho completato il disegno», e sul foglio di Paint non c'era niente;
- «Ho sistemato i tuoi file», e il PC aveva appena detto di non aver toccato niente;
- «La prenotazione non e' andata a buon fine», e il tavolo era prenotato: aveva premuto il pulsante e riletto solo i pulsanti, non la conferma scritta nella pagina;
- «Il cliente e' stato creato», e al «Salva» il programma aveva risposto «Nome, cognome e telefono sono obbligatori»;
- «Il tiramisu' non c'e' nella pagina», e il sito aveva una pagina «Menu'» che non ha aperto;
- «Le ho messe nel carrello», e poi «non ho uno strumento per metterle nel carrello»: era sulla pagina delle scarpe, coi pulsanti davanti, e la taglia 43 non l'aveva mai guardata.
Che cosa e' stato premuto, letto e aperto il codice lo sa: se manca qualcosa rimanda Jack a farlo (una volta per cosa), e se lui risponde uguale la verita' la aggiunge in fondo.
Sta sul server: vale per ogni computer."""
from __future__ import annotations

import re

from . import a_persona, aggiunti_da_me, al_posto_suo, appunti_interi, azioni_pc, controllo_finale, da_un_file, dopo_la_domanda, dove_disegnare, dove_sta, due_colonne, elenco_visto, estranei, ha_risposto, lavoro_pc, lo_ammette, medie, non_trovato, ore_contate, pc_pagina, per_codice, pezzi_per_prezzo, prima_la_riga, pronti_documenti, pronti_file, pronti_fogli, quanto_in_tutto, quale_riga, quando_detto, quello_giusto, questo_computer, requisiti, soldi_letti, somme, spunte, tariffa_per_righe

_CONTROLLO = "(Controllo automatico di Jack, non dell'utente) "
_CLICCA = ("pc_clicca_elemento", "pc_browser_clicca")
_SCRIVE = ("pc_scrivi_testo", "pc_browser_scrivi")
_NON_ANDATA = ("Errore", "NON ", "FERMATO", "PAUSA", "SENZA EFFETTO")
_AMMETTE = re.compile(r"(?i)\b(?:non|senza)\b[^.!?\n]{0,60}\b(?:premut|cliccat|registrat|salvat|inviat|mandat|confermat|complet|finit|riuscit|fatt[oa]|prenotat|andat|potut|posso|risult)")
_NON_VISTA = re.compile(r"(?i)\b(?:non|nessun\w?|senza)\b[^.!?\n]{0,40}\b(?:conferm|avvis|messaggi|risult|vist[oa]|compar)\w*")   # «una conferma non l'ho vista»
_NON_C_E = re.compile(r"(?i)\bnon\b[^.!?\n]{0,60}\b(?:trov|vist|vedo|compar|c'[eè]|risult|present|esist|legg|lett)|\bnessun")
_NON_L_HA_FATTO = re.compile(r"(?i)\b(?:non|nessun\w*)\b[^.!?\n]{0,60}\b(?:riesc|riuscit|poss[oa]\b|si pu[oò]|potut|cambiat|toccat|fatt[oa]\b|trovat|c'[eè])|\b(?:can(?:no|')t|couldn't|didn't|unable|not able)\b")
_CERCA = re.compile(r"(?i)^(?:cerca|trova|vai|filtra|search|find|go|filter|suchen|finden|buscar|rechercher|chercher|pesquisar)\b")   # se la ricerca si fa in un altro modo va bene uguale
MASSIMO = 3   # quante volte si rimanda indietro in una richiesta
# Il pulsante che manda via il lavoro: premuto due volte lo fa due volte.
_CHIUDE = re.compile(r"(?i)^(?:prend(?:i|ere|iamo)\s(?:(?:il|la|quest[oa]|un|una)\s|l['’]|quest['’]|un['’])?(?:appuntament|prenotazion|post[oi]\b|turn[oi]\b|bigliett)|prenot|conferm|invi|mand|registr|salv|iscriv|ordin|richied|aggiung|procedi|book|reserv|confirm|submit|send|save|register|sign up|order|request|add|envi|guard(?!(?:a|i|o|are|iamo|ate)\b)|solicit|pedir|"
                     r"réserv|envoy|enregistr|valid|buch|bestät|absend|send|speicher|bestell|reservier)")
_UN_PREZZO = re.compile(r"(?i)\d ?(?:€|euro\b|eur\b|\$|£)|(?:€|\$|£) ?\d|\b\d{1,6}[.,]\d\d\b")
_INDIRIZZO = re.compile(r"\((https?://[^\s)]+)\)")
_SI_LAMENTA = re.compile(r"(?i)obbligator|\bmancant|\bmanca(?:no)?\b|non (?:è |e' )?(?:valid|corrett)|\berrore\b|\berrat[oaie]\b|deve essere|\bdevi (?:inserire|scegliere|selezionare|compilare|accettare)|"
                         r"\brequired\b|\bmissing\b|\binvalid\b|must be|please (?:enter|select|fill|choose|accept)|\berror\b|pflichtfeld|ungültig|\bfehlt\b|obligatori|inv[aá]lid|obligatoire|manquant|obrigat[oó]ri")
_CHIEDE_PRIMA = re.compile(r"(?i)^\W*(?:selezion(?:a|are|ate|i)|inserisc[ia]\w*|inserire|scegli\w*|compila\w*|indica(?:re)?|specifica(?:re)?|completa(?:re)? (?:il|la|i|le|tutt\w)|bisogna|occorre|prima (?:devi|bisogna|di)|nessun\w* .{1,40}selezionat\w*|"
                           r"please|select|enter|choose|fill|specify|you (?:must|need)|no .{1,40} selected|bitte|wählen|veuillez|sélectionnez|choisissez|seleccion\w+|elija|introduzca|selecione|escolha|informe)\b")
_ACCETTATO = re.compile(r"(?i)\b(?:salvat|registrat|inviat|confermat|completat|ricevut|aggiunt|prenotat|grazie|success|saved|sent|thank|received|confirmed|added|gespeichert|gesendet|guardad|enviad|enregistr|envoy|salv[ao]\b)")
_DICE_FATTO = re.compile(r"(?i)(?<!non )\b(?:(?:è|e'|sono)\s+(?:stat[oaie]\s+)?(?:creat|salvat|registrat|inserit|aggiunt|inviat|mandat|prenotat|completat|iscritt)[oaie]\b|ho\s+(?:creat|salvat|registrat|inserit|aggiunt|inviat|"
                         r"mandat|prenotat|completat|iscritt)[oaie]\b)|^\W*fatto\b|\b(?:client|contatt|ordin|appuntament)[eio]\s+(?:creat|salvat|registrat|inserit)[oi]\b")
_NON_LO_VEDE = re.compile(r"(?i)\bnon\b[^.!?\n]{0,60}\b(?:presente|present|trov|compar|risult|indic|riport|menzion|specific|precis|mostr|elenc|contien|forni|c'[eè]|figur|disponibil|vedo|visibil|scritt)|\bnon (?:(?:lo|la|li|le|ne|ci|vi|si) )?(?:dic|parl|cit|legg)(?:e|a|ono|ano)\b|\bsenza (?:\w{1,20} ){0,2}(?:indic|specific|riport|menzion|precis)|\bnessun[ao]?\b[^.!?\n]{0,40}\b(?:informazion|prezz|indicazion|menzion)|"
                          r"\b(?:not|isn't|doesn't|couldn't|can't)\b[^.!?\n]{0,40}\b(?:find|found|listed|mention|show|see|available|present)")
# «Non c'è altro da fare», «non c'è niente da cambiare», «non c'è niente altro da cambiare, a meno che…»: non dice di non trovarlo (30/12/2026)
_NIENTE_DA_FARE = re.compile(r"(?i)\bnon\s+(?:c['’]\s?(?:è|e['’]?)|serve|occorre|resta|rimane|manca)\s+(?:(?:pi[uù]|proprio|davvero|quindi|pertanto)\s+)?(?:(?:niente|nulla)\s+(?:altro|pi[uù])\b|nient['’]\s?altro\b|altro\b|(?=(?:niente|nulla)\s+da\s+\w+|nessun['’]?\s?altr[oa]\s+\w+\s+da\s))(?:(?:niente|nulla|nessun['’]?\s?altr[oa]\s+\w+)?\s+(?:da|che)\s+\w+)?")
_FATTO_I_CONTI = re.compile(r"(?i)\b(?:calcol|cont[oa]\b|somm|mesi\b|anni\b|giorni\b|settiman|months?\b|years?\b|days?\b|weeks?\b|jahre?\b|monate?\b|tage?n?\b|mois\b|ans\b|jours\b|a[ñn]os\b|d[ií]as\b|meses\b)")
_COL_TEMPO = re.compile(r"(?i)\b(?:dura\w*|minut[oi]|mezz['’]ora|un['’]ora|(?:una|due|tre|quattro) ore?|lasts?|minutes?|hours?|dauert|minuten|stunden?|dure|heures?|minutos?|horas)\b")
# Quello che ha chiesto finisce con un gesto: finche' non e' fatto, «vuoi che continui?» non si domanda.
_DA_FINIRE = re.compile(r"(?i)\b(?:mett(?:i|ile|ili|ila|ilo|erl[aeio])|aggiung\w+|prenot\w+|compil\w+|inserisc\w+|registra\w*|riempi\w*|iscriv\w+|salva\w*|add|put|book|reserve|fill|register|enter|save|reserva|añad\w+|agreg\w+|"
                        r"rellena|gu[áa]rdal[oa]|guarda(?=[^.!?\n;]{0,140}?\ben )|ajout\w+|réserv\w+|rempli\w*|buch\w+|reservier\w*|trag\w*|adicion\w+|preench\w+)\b")
# Quello che c'e' in ogni pagina di ogni sito: non e' li' che sta la risposta.
_CONTORNO = re.compile(r"(?i)^(?:home(?:page)?|(?:[^\n]{0,60}\b)?(?:vai|torna|ritorna|go|back|return) (?:alla |all'|to (?:the )?)?(?:home|pagina iniziale|inizio)\b.*|inizio|start|carrello.*|cart.*|accedi.*|login|log in|sign in|registrati|iscriviti.*|privacy.*|cookie.*|(?:facebook|instagram|twitter|x|youtube|tiktok|linkedin|whatsapp|telegram|pinterest|threads|google news|rss)(?: \((?:icona|immagine|logo)\))?|"
                       r"termini.*|condizioni.*|note legali|terms.*|legal.*|impressum|datenschutz.*|salta .*|skip .*|italiano|english|français|deutsch|español|it|en|fr|de|es|\W*)$")
_COL_NUMERO = re.compile(r"^\s*\d{1,4}\.\s+(?:[a-z ]{3,16}:\s+)?")   # «12. pulsante: Prenota», copiato dall'elenco
_RISPONDE = re.compile(r"Nella pagina si legge|si legge in piu'|la pagina avvisa|la pagina ha detto")   # la pagina ha risposto, e l'AI ce l'ha davanti
_DICE_FALLITA = re.compile(
    r"(?i)\bnon\s+(?:(?:è|e'|sembra|risulta|pare)\s+)?(?:(?:essere\s+)?(?:andat[oa]|stat[oa])\s+)?(?:a\s+buon\s+fine|riuscit[oa]|complet\w+|registrat[oa]|inviat[oa]|salvat[oa]|confermat[oa]|accettat[oa]|prenotat[oa]|"
    r"effettuat[oa])\b|\bnon\s+(?:sono\s+riuscit[oa]|ho\s+potuto|riesco|è\s+stato\s+possibile)\s+(?:a\s+)?(?:complet|conferm|invi|prenot|registr|salv|port|effettu|finir|conclud)\w*|\b(?:è|e')\s+fallit[oa]\b|"
    r"\b(?:did(?:n't| not)|could(?:n't| not)|was(?:n't| not)|failed to)\s+(?:go through|complete|confirm|submit|book|send|save|succe\w+)")
# «Non ho uno strumento per farlo», «i miei strumenti non includono…», «non posso cliccare».
_SENZA_STRUMENTO = re.compile(
    r"(?i)\bnon\s+(?:ho|dispongo\s+di|possiedo|esiste|c'[eè])\s+(?:\w+\s+){0,3}?(?:strument[oi]|funzion[ei]|funzionalit[aà]|possibilit[aà]|capacit[aà]|modo)\b"
    r"|\bstrument[oi]\b[^.!?\n]{0,140}\bnon\s+(?:includ|permett|preved|comprend|consent|support)\w*"
    r"|\bnon\s+(?:posso|riesco\s+a|sono\s+in\s+grado\s+di)\s+(?:interagir|cliccar|premer|scriver|riempir|compilar|aggiunger|metter|selezionar|sceglier|agir|navigar|operar)\w*")
# Quello che Jack non fa mai, o che senza l'utente non si puo' fare: li' «non posso» e' vero.
_TOCCA_A_LUI = re.compile(r"(?i)\b(?:pag(?:a|h|ament)\w*|acquist\w*|compr(?:a|ar|o)\w*|ordin(?:e|i|ar)\w*|password|codic\w*|captcha|robot|pin|spid|acced\w*|access\w*|login|carta|impronta|firm\w*|"
                          r"amministrator\w*|permess\w*|spent\w*|bloccat\w*|scollegat\w*)\b")


# ---- mentre lavora

def _pulito(a: dict) -> str:
    """«pulsante: Invia l'iscrizione», «29. pulsante: Invia l'iscrizione» e «Invia l'iscrizione» sono lo stesso pulsante. Col tipo davanti, come lo scrive l'app nei gesti pronti, premerlo non contava: iscritti, e gliela
    faceva rifare (AI vera, 27/12/2026)."""
    nome = str(a.get("nome") or "")
    if elenco_visto.si_spunta(nome):   # «casella: Confermo di aver letto…» comincia come un pulsante che chiude, e non lo e'
        return pc_pagina.nome_pulito(_COL_NUMERO.sub("", nome))
    return pc_pagina.nome_pulito(elenco_visto._senza_tipo(_COL_NUMERO.sub("", nome)))


def comincia_fila(stato: dict, chiamate: list[tuple[str, dict]]) -> None:
    """Il pulsante che chiude il lavoro e' l'ultimo gesto di una fila che prima riempie dei campi («Registra carico»): finche' non e' premuto si tiene a mente."""
    nome, a = chiamate[-1]
    voluto = _pulito(a)
    if nome in _CLICCA and voluto and not _CERCA.match(voluto) and not isinstance(a.get("acceso"), bool) and any(n in _SCRIVE for n, _a in chiamate[:-1]):
        stato["da_premere"] = voluto


_TASTI_SALVA = re.compile(r"(?i)\b(?:ctrl|cmd|control|command|meta)\s?\+\s?(?:(?:shift|maiusc)\s?\+\s?)?s\b")
_VOCE_SALVA = re.compile(r"(?i)\b(?:salva|save|speicher|enregistrer|guardar|salvar)")


def gesto(stato: dict, nome: str, a: dict, testo: str) -> None:
    """Un gesto riuscito: se era il pulsante rimasto indietro, non e' piu' indietro. Vale anche un clic su un punto o un Invio, che nei moduli fa la stessa cosa."""
    if nome == "pc_trascina" and not testo.startswith(_NON_ANDATA):
        stato["tratti"] = stato.get("tratti", 0) + 1
    if not testo.startswith(_NON_ANDATA) and "SENZA EFFETTO" not in testo:   # quello che ha scritto in un programma, finche' non lo salva (non_chiesto.dal_programma)
        if nome == "pc_scrivi_testo" and len(str(a.get("testo") or "").strip()) >= 8:
            stato["scritto_li"] = str(a["testo"])[:20000]
        elif nome == "pc_premi_tasti" and _TASTI_SALVA.search(str(a.get("tasti") or "")) and "NON risulta salvato" not in testo or nome in _CLICCA and _VOCE_SALVA.search(str(a.get("nome") or "")):
            stato.pop("scritto_li", None)
    if nome == "pc_browser_leggi" or _RISPONDE.search(testo) and "sta ancora lavorando" not in testo:
        stato.pop("premuto_e_non_letto", None)
    elif nome == "pc_browser_clicca" and not testo.startswith(_NON_ANDATA) and "SENZA EFFETTO" not in testo and _CHIUDE.search(voluto := _pulito(a)):
        stato["premuto_e_non_letto"] = voluto
    if nome in _CLICCA and not testo.startswith(_NON_ANDATA):
        non_trovato.premuto(stato, _pulito(a))
    if nome in _CLICCA and not testo.startswith(_NON_ANDATA) and _CHIUDE.search(voluto := _pulito(a)):
        stato.pop("senza_conferma", None)
        if no := _rifiuto(testo):
            stato["rifiutato"] = (voluto, no)
        elif testo.startswith("PREMUTO «") and "NON SI VEDE UNA CONFERMA" in testo[:300]:   # ha_risposto.py
            stato["senza_conferma"] = voluto
        else:
            stato.pop("rifiutato", None)
            stato["concluso"] = True
    from . import lo_fa_jack   # qui: lui usa gia' questo file
    if nome.startswith("pc_browser_") and (dove := _INDIRIZZO.search(testo)) and not lo_fa_jack.caduto(testo):
        stato.setdefault("pagine_viste", set()).add(dove[1].split("#")[0])
    resta = stato.get("da_premere")
    if not resta or testo.startswith(_NON_ANDATA):
        return
    stato["mosso_dopo"] = "pulsante" in (stato.get("rimandato") or ())   # gliel'ho detto, e ha fatto qualcosa: da qui in poi vale quello che dice
    suo, resta = pc_pagina.piano(_pulito(a)), pc_pagina.piano(resta)
    tasti = str(a.get("tasti") or "").lower()
    if nome in (*_CLICCA, "pc_finestra_usa") and not a.get("testo") and suo and (suo in resta or resta in suo) or nome == "pc_clicca" or a.get("invio") or \
            nome in ("pc_premi_tasti", "pc_browser_tasti") and re.search(r"invio|enter|return|spazio|space|ctrl|cmd|f\d", tasti):
        stato.pop("da_premere", None)


def _rifiuto(testo: str) -> str:
    """Al «Salva» il programma ha risposto che manca qualcosa: le sue parole. "" = non si e' lamentato."""
    nota = " ".join(re.findall(r"\(CONTROLLO: ([^\n]{0,800}?)\.\)", testo))
    righe = re.findall(r"(?m)^\s*\d{1,4}\. testo: ([^\n]{3,200})$", testo)[:8] if "un'altra finestra" in nota else []
    if any(ha_risposto.accettato(x) for x in [*re.findall(r"«([^«»\n]{3,400})»", nota), *righe]):   # «non è stata inviata» non e' «inviata»
        return ""
    risposte = re.findall(r"«([^«»\n]{3,400})»", nota.partition("il programma ha risposto ")[2].partition(". Aveva solo «")[0])   # il messaggio che il PC ha letto e chiuso
    for pezzo in [*righe, *risposte, *re.findall(r"«([^«»\n]{3,200})»", nota)]:
        if _SI_LAMENTA.search(pezzo) or _CHIEDE_PRIMA.match(pezzo) and pezzo in (*righe, *risposte) or pezzo in (*righe, *risposte) and ha_risposto.si_lamenta(pezzo):
            return " ".join(pezzo.split())[:160]
    return ""


# Davanti c'e' il nome del computer: «PC1: Niente di fatto. NON riusciti 2: …» passava per riuscito (25/12/2026). «NON ancora com'era: rimessi 3, ne restano 1» invece qualcosa ha cambiato.
_FILE_COM_ERANO = re.compile(r"(?:[^:\n]{1,40}: )?(?:Errore|NON (?!ancora )|Niente di fatto|FERMATO|PAUSA|BLOCCAT|L'utente NON)|.{0,40}(?:non ha risposto|non risponde)")


def file(stato: dict, a: dict, testo: str) -> None:
    """Un comando che cambia i file, e com'e' andato: se nessuno e' riuscito, i file sono rimasti com'erano."""
    if str(a.get("azione") or "").strip().lower() not in ("elenca", "cerca", "leggi", "confronta", "") and a.get("che") != "guarda":
        stato.setdefault("file_provati", []).append((not _FILE_COM_ERANO.match(testo), " ".join(testo.split())[:220]))


# I posti che si nominano: «sul desktop», «nella cartella Download», «in Documenti». Le stesse parole di file_pc._NOMI, nelle lingue dove una frase cosi' si riconosce senza sbagliare.
_POSTI = {"Desktop": "desktop|scrivania|escritorio|schreibtisch", "Download": "downloads?|scaricati|descargas", "Documenti": "documenti|documents|documentos|dokumente",
          "Immagini": "immagini|pictures|im[aá]genes", "Musica": "musica|music", "Video": "videos?"}
_NOMINA = {k: re.compile(rf"(?i)(?<![\w/\\])(?:sul|sulla|nel|nella|nei|nelle|in|on|to|into|su|en|auf|im)\s+(?:(?:cartella|folder|carpeta|ordner|the|la|il|i|le|tua|tuoi|tue|tuo|your|my|dem|den|el)\s+){{0,3}}[«\"'*`“]{{0,3}}{'(?=(?-i:[A-Z]))' if k in ('Musica', 'Video') else ''}(?:{v})\b")
           for k, v in _POSTI.items()}   # «una spiegazione in video» non e' la cartella Video
_CI_METTONO = ("sposta", "copia", "estrai", "comprimi", "scrivi", "converti", "unisci", "dividi")
_VERBO = re.compile(   # «era»: li' c'erano prima, o li' ha letto. Gli altri: li' li ha messi
    r"(?i)\b(?:(?P<era>lett[oaie]|leggend\w*|pres[oaie]|cercat\w|trovat[oaie]|guardat\w|controllat\w|vist[oaie]|apert[oaie]|er(?:a|ano)|stava(?:no)?|avev\w+|rimast\w|rest[ao]\w{0,3}|riman\w+|original\w+|tolt[oaie]|"
    r"read|found|looked|opened|was|were|left|remains?)|mess[oaie]|mett\w+|salvat\w|creat\w|spostat\w|copiat\w|estratt\w|scompattat\w|decompress\w*|fatt[oaie]|pront[oaie]|trov[ai]\w{0,3}|sono|sta(?:nno)?|"
    r"finit\w|rimess\w|unit[oaie]|convertit\w|scaricat\w|scritt\w|preparat\w|put|saved|created|moved|copied|extracted|is|are)\b|(?<!\w)è(?!\w)")


def _dice_che_sono(risposta: str, come: re.Pattern) -> bool:
    """La risposta dice che i file adesso sono in quel posto? «Ho letto le ricevute nella cartella Download e ho fatto il foglio», «l'originale e' ancora sul desktop»: no."""
    for m in come.finditer(risposta):
        inizio = max((risposta.rfind(c, 0, m.start()) for c in ".!?;:\n"), default=-1) + 1
        prima, dopo = risposta[inizio:m.start()], re.split(r"[.!?;:\n]", risposta[m.end():m.end() + 160])[0]
        verbo = next(iter(list(_VERBO.finditer(prima))[-1:]), None) or _VERBO.search(dopo)
        if not (verbo and verbo["era"]) and not re.search(r"(?i)\boriginal", prima):
            return True
    return False


def _posti_di(*percorsi) -> set[str]:
    pezzi = {x.strip().lower() for p in percorsi for x in re.split(r"[\\/]+", str(p or ""))}
    return {k for k, v in _POSTI.items() if any(re.fullmatch(v, x) for x in pezzi)}


def messi(stato: dict, azione: str, a: dict, esito: dict) -> None:
    """Dove sono finiti davvero i file, detto dal PC."""
    if azione in _CI_METTONO and int(esito.get("quanti") or 0) and str(esito.get("in") or "").strip():
        da = [str(x) for x in ([a["file"]] if isinstance(a.get("file"), str) else a.get("file") or [])]
        col_posto = [x for x in da if re.search(r"[\\/]", x)]   # il file dice gia' da dove viene: allora «cartella» non e' la partenza
        stato.setdefault("messi_in", []).append((str(esito["in"]), tuple(sorted(_posti_di(*(col_posto or [a.get("cartella")]))))))


def _posto_sbagliato(stato: dict, risposta: str) -> tuple[str, str]:
    """(dove dice che sono, dove sono davvero): «ho estratto le foto nella cartella Nonna sul desktop», e il PC aveva risposto «in Download/foto-nonna» (25/12/2026). "" = torna, o non lo dice."""
    dove = stato.get("messi_in") or ()
    veri, partenza = _posti_di(*(d for d, _da in dove)), {p for _d, da in dove for p in da}
    if not veri or _a_mano(stato) or any(len(n := d.rstrip("/").split("/")[-1]) > 2 and re.search(rf"(?<!\w){re.escape(n)}(?!\w)", risposta) and not _posti_di(n) for d, _da in dove) or any(
            re.search(rf"(?i)\b(?:{_POSTI[k]})\b", risposta) for k in veri):
        return "", ""
    detti = {k for k, come in _NOMINA.items() if _dice_che_sono(risposta, come)} - partenza
    return (sorted(detti)[0], dove[-1][0]) if detti else ("", "")


def _dove(stato: dict, risposta: str) -> str:
    detto, vero = _posto_sbagliato(stato, risposta)
    return (f"Hai scritto che i file sono in «{detto}», ma il PC li ha messi in «{vero}»: le sue parole erano «{str((stato.get('file_provati') or [(True, vero)])[-1][1])[:300]}». Se l'utente li voleva in un altro posto "
            f"spostali adesso (pc_file_cambia, azione «sposta», con «in» = dove li vuole), poi di' dove sono davvero.") if detto else ""


_CASELLA_CERCA = re.compile(r"(?im)^.*\b(?:cerca|trova|ricerca|filtra|search|find|filter|suchen|buscar|rechercher|pesquisar)\b[^\n]*\(contiene «[^»\n]*»\).*$")


def _senza_eco(testo: str, codice: str) -> str:
    """«Non trovo «118»», «scritto «118»», «Cerca (contiene «118»)»: il numero lo ripete Jack, non c'e' nel programma."""
    return re.sub(rf"(?<!contiene )«\s*{re.escape(codice)}\s*»", " ", _CASELLA_CERCA.sub(" ", testo))


# «Quanto costa rinnovarla?», «quanto viene spedire un pacco?»: un verbo non e' il nome di quello che costa. La risposta giusta sulla patente (26,20 € più la visita) tornava indietro: «rinnovarla» nella pagina non c'era (30/12/2026).
_QUANTO_FARLO = re.compile(r"(?i)(\bquanto\s(?:[^\W\d_]{1,3}\s)?(?:cost|vien|vengon|verrebb|si\sspend|si\spag|devo\sspend|devo\spag)[^\W\d_]*\s)[^\W\d_]+?(?:are|ere|ire|rre|(?:[aeiou]r|rr)(?:l[oaie]|mi|ti|ci|vi|ne|si|gli|(?:me|te|ce|ve|se|glie)(?:l[oaie]|ne)))(?![^\W\d_])")


def prezzo_di(chiesto) -> list[str]:
    """Le parole della cosa di cui vuole il prezzo: «quanto costa rinnovare la patente?» → patente; «quanto costa rinnovarla?» → niente."""
    return quale_riga.prezzo_di(_QUANTO_FARLO.sub(r"\1", chiesto[:2000]) if isinstance(chiesto, str) else chiesto)


def letto(stato: dict, testo: str) -> None:
    """Quello che ha dato uno strumento: i numeri chiesti dall'utente che ci sono dentro, e la riga della tabella dove stanno."""
    if stato.get("sul_pc") or stato.get("luogo_pc"):   # anche quello letto prima di toccare il PC: il calendario, un sito
        stato["letti_pc"] = [*(stato.get("letti_pc") or [])[-60:], str(testo or "")[:200_000]]   # nei messaggi i vecchi si accorciano: qui resta quello che ha letto davvero (mai_detto)
        quando_detto.segna(stato, estranei.chiesto(stato), testo)
    if stato.get("sul_pc"):
        voluti = stato.setdefault("numeri_chiesti", {c: False for c in quale_riga.codici(estranei.chiesto(stato))})
        taglie = stato.setdefault("taglie_chieste", {t: False for t in quale_riga.taglie(estranei.chiesto(stato))})
        cose = stato.setdefault("prezzo_di", {p: False for p in prezzo_di(estranei.chiesto(stato))})
        piatto = quale_riga.liscio(testo) if cose else ""
        for p in cose:
            cose[p] = cose[p] or quale_riga.parola_c_e(p, _senza_eco(piatto, quale_riga.liscio(p)))
        for t in taglie:
            taglie[t] = taglie[t] or quale_riga.taglia_c_e(t, _senza_eco(testo, t))
        for c in voluti:
            if quale_riga.c_e(c, pulito := _senza_eco(testo, c)):
                voluti[c] = True
                if riga := next((r for r in pulito.splitlines() if r.count(" | ") >= 2 and quale_riga.c_e(c, r)), ""):
                    stato.setdefault("righe_chieste", {})[c] = re.sub(r"^\s*(?:-|\d+\.)\s*(?:riga:\s*)?", "", riga)[:300]


def gia_letto(stato: dict) -> str:
    """Per il quaderno: la riga che l'utente ha chiesto Jack l'ha gia' avuta. Dopo tre gesti a vuoto un'AI piccola non se la ricorda piu' (24/12/2026)."""
    return " ".join(f"La riga con «{c}», che l'utente ha chiesto, l'hai gia' letta: {r}. Per dirne qualcosa basta questa: rispondi. Per usarla: pc_clicca_elemento con «nome» = "
                    f"«{r.split(' | ')[0][:60]}»." for c, r in (stato.get("righe_chieste") or {}).items())


# ---- quando sta per rispondere

def _mai_visti(stato: dict) -> list[str]:
    return [c for c, visto in (stato.get("numeri_chiesti") or {}).items() if not visto]


def _pulsante(stato: dict, risposta: str) -> str:
    resta = stato.get("da_premere")
    if not resta or lo_ammette.ammette(risposta, resta):
        return ""
    return (f"Nella fila di gesti ti eri fermato PRIMA di «{resta}», e da allora non l'hai premuto: il lavoro non e' finito. Guarda com'e' adesso la finestra (pc_elementi, o "
            f"pc_browser_elementi), sistema quello che non andava e premi «{resta}»; poi di' com'e' andata. Se non serve piu', di' perche'.")


def _numero(stato: dict, risposta: str) -> str:
    mai = _mai_visti(stato)
    if not mai or _NON_C_E.search(risposta):
        return ""
    detti = ", ".join(f"«{c}»" for c in mai)
    return (f"L'utente ha chiesto {detti}, ma in quello che hai letto {detti} non compare: quello che stai per dire viene da un'altra riga. Cercalo (pc_elementi con cerca = "
            f"«{quale_riga.da_cercare(mai[0])}», o la casella di ricerca del programma) e rispondi con quello che trovi li'; se non c'e', di' che non l'hai trovato.")


def in_mano(stato: dict) -> str:
    """Gli strumenti per usare la pagina o la finestra che ha davanti, detti per nome. "" se non ha ancora letto niente da premere."""
    dove, _pc, mano = stato.get("elenco_davanti") or ("", "", "")
    clicca, scrivi = ("pc_browser_clicca", "pc_browser_scrivi") if dove == "browser" else ("pc_clicca_elemento", "pc_scrivi_testo")
    if not dove or clicca not in str(stato.get("nomi_attivi") or ""):
        return ""
    return (f"Per quello che c'e' {'nella pagina' if dove == 'browser' else 'nella finestra'} che hai davanti gli strumenti li hai: {clicca} "
            f"{f'(mano {mano}) ' if dove == 'browser' else ''}preme qualunque link o pulsante dell'elenco che hai appena letto (numero e nome), {scrivi} riempie i campi e sceglie dai "
            f"menu a tendina, e ogni volta ricevi com'e' diventata.")


def _strumento(stato: dict, risposta: str) -> str:
    m = _SENZA_STRUMENTO.search(risposta)
    if not m or stato.get("programma_che_manca") or not (nota := in_mano(stato)):
        return ""
    provati = [d for d, ok, _det in (stato["quaderno"].passi if stato.get("quaderno") else []) if not ok and azioni_pc.famiglie(d) & {"clicca", "scrivi"}]
    if "strument" not in m[0].lower() and len(provati) >= 2:   # «non riesco a cliccarlo», dopo averci provato davvero: e' la verita'
        return ""
    inizio = max(risposta.rfind(c, 0, m.start()) for c in ".!?\n") + 1
    fine = min([x for x in (risposta.find(c, m.end()) for c in ".!?\n") if x >= 0] or [len(risposta)])
    if _TOCCA_A_LUI.search(risposta[inizio:fine]):
        return ""
    return (f"Hai scritto «{' '.join(risposta[inizio:fine].split())[:150]}», ma non e' cosi'. {nota} Fai adesso quello che manca, un passo dopo l'altro, poi di' com'e' andata. Se c'e' un motivo vero per "
            f"cui non si puo' andare avanti (un pagamento, una password, un articolo esaurito), di' quello.")


def _mai_vista(stato: dict) -> str:
    """La cosa di cui vuole il prezzo, se in quello che Jack ha letto non e' mai comparsa. "" = c'era, o non ha chiesto un prezzo."""
    cose = stato.get("prezzo_di") or {}
    return "" if not cose or any(cose.values()) else " ".join(cose)


def _ha_una_foto(stato: dict) -> bool:
    """Ha guardato lo schermo o la pagina come immagine: quello che c'era dentro qui non si sa."""
    return any("guarda" in str((c.get("function") or {}).get("name")) for m in stato.get("messages") or () if isinstance(m, dict) for c in m.get("tool_calls") or ())


def _prezzo(stato: dict, risposta: str) -> str:
    """«Il tiramisù costa 5 €», e in quello che ha letto il tiramisù non c'era: il prezzo e' inventato, o e' di un'altra cosa."""
    mai = _mai_vista(stato)
    if not mai or not _UN_PREZZO.search(risposta) or _NON_C_E.search(risposta) or _NON_LO_VEDE.search(risposta) or _ha_una_foto(stato):
        return ""
    return (f"L'utente vuole il prezzo di «{mai}», e in quello che hai letto «{mai}» non compare: il prezzo che stai per dire potrebbe essere di un'altra cosa. Cercalo (la pagina giusta del sito, o "
            f"pc_elementi e pc_browser_leggi con cerca = «{mai}») e rispondi con quello che trovi. Se li' si chiama in un altro modo di' come si chiama; se non c'e', di' che non l'hai trovato.")


def _taglia(stato: dict, risposta: str) -> str:
    mai = [t for t, vista in (stato.get("taglie_chieste") or {}).items() if not vista]
    if not mai or _NON_C_E.search(risposta) or not stato.get("elenco_davanti"):
        return ""
    return (f"L'utente vuole la taglia {mai[0]}, e in quello che hai letto finora la taglia {mai[0]} non compare: se c'e' non lo sai ancora. Apri l'articolo che hai scelto e guarda le taglie; se la {mai[0]} manca "
            f"o e' esaurita passa a quello dopo, poi finisci quello che ti ha chiesto. {in_mano(stato)}").strip()


_APRILI = re.compile(r"\bapr(?:ili|ile|irli|irle|endoli|endole)\b", re.IGNORECASE)


def _per_guardarci(stato: dict) -> bool:
    """«Aprili e fammi una cartella per ogni persona»: aprirli serviva a leggerli, e li ha letti. Otto attestati uno sopra l'altro sullo schermo non li vuole nessuno (26/12/2026)."""
    from . import in_ordine, in_quale_cartella
    chiesto = estranei.intera(stato)
    return bool(_APRILI.search(chiesto)) and bool(stato.get("documenti_letti") or stato.get("in_quale")) and (in_quale_cartella.vuole(chiesto) or in_ordine.vuole(chiesto))


def _aperto(stato: dict, risposta: str) -> str:
    if "apri" not in (stato.get("chieste_pc") or ()) or stato.get("programma_che_manca") or azioni_pc.dice_di_non_poter(risposta) or _NON_C_E.search(risposta):
        return ""
    riusciti = [d for d, ok, _det in (stato["quaderno"].passi if stato.get("quaderno") else []) if ok]
    fatte = frozenset().union(*map(azioni_pc.famiglie, riusciti))
    if not riusciti or fatte & {"apri", "clicca", "scrivi", "finestra", "libero"} or _per_guardarci(stato):   # niente fatto: ci pensa verita._comando_ignorato
        return ""
    return ("L'utente ti ha chiesto anche di APRIRLO, e sul suo schermo non si e' aperto niente: finora hai solo letto. Aprilo adesso con pc_apri (il percorso che hai trovato), poi "
            "rispondi con tutto quello che hai gia' scoperto.")


def _niente_disegno(stato: dict, risposta: str) -> bool:
    """Un disegno in Paint l'ha chiesto, e nessuno ha dipinto ne' tirato una riga."""
    chiesto = estranei.chiesto(stato)
    return bool(not (stato.get("disegni_fatti") or stato.get("tratti") or stato.get("media")) and (re.search(r"(?i)\bpaint\b", chiesto) or dove_disegnare.nominato(chiesto)) and lavoro_pc.disegno_chiesto(chiesto, True) and not _AMMETTE.search(risposta))


def _disegno(stato: dict, risposta: str) -> str:
    if not _niente_disegno(stato, risposta) or "pc_disegna_testo" not in str(stato.get("nomi_attivi") or ""):
        return ""
    cosa = lavoro_pc.disegno_chiesto(estranei.chiesto(stato), True)
    return (f"L'utente ti ha chiesto di disegnare «{cosa}» in {dove_disegnare.nominato(estranei.chiesto(stato)) or 'Paint'}, e sul foglio non c'e' ancora niente. Chiama adesso pc_disegna_testo (descrizione in inglese, coi particolari e i colori; titolo «{cosa[:60]}»): "
            f"lo dipinge Jack da solo. Se ti ha gia' detto che non si puo', di' all'utente che il disegno non e' venuto, e perche'.")


# Che cosa si dice di aver fatto ai file, con qualunque parola: si guarda solo quando il PC ha appena detto che non e' cambiato niente.
_MESSO_A_POSTO = (r"(?:stamp|convert|trasform|esport|spost|sistem|riordin|ordin|organizz|raggrupp|archivi|rinomin|copi|cancell|elimin|cestin|butt|ripul|pul|cre|zipp|salv|separ|divis|suddivi)\w*|mess[oaie]|raccolt[oaie]|compress[oaie]|"
                  r"estratt[oaie]|unit[oaie]|fatt[oaie]|tolt[oaie]")
_DICE_DEI_FILE = re.compile(
    rf"(?i)\b(?:ho|abbiamo|(?:sono|è|e')\s+stat[oaie])\s+(?:(?!non\b)\w+\s+){{0,2}}?(?:{_MESSO_A_POSTO})\b"
    r"|\b(?:ora|adesso|tutto|tutti|tutte)\b[^.!?\n]{0,70}\b(?:in\s+ordine|a\s+posto|sistemat[oaie]|in\s+una\s+cartella|nella\s+cartella|nelle\s+cartelle)\b|\b(?:adesso|ora)\s+l[ei]\s+trovi\b|^\W*fatto\b"
    r"|\bi(?:['’]ve|\s+have)?\s+(?:\w+\s+)?(?:moved|tidied|organi[sz]ed|sorted|renamed|deleted|created|put|copied|saved|cleaned|zipped|removed)\b")


def _a_mano(stato: dict) -> bool:
    """Coi file puo' averlo fatto in un altro modo: dentro al programma, o con un comando. Un clic in un sito no: quello che scarica finisce in Download (24/12/2026)."""
    return any(ok and not d.startswith("pc_browser_") and azioni_pc.famiglie(d) & {"libero", "clicca", "scrivi"} for d, ok, _det in (stato["quaderno"].passi if stato.get("quaderno") else []))


def _detto_dei_file(stato: dict, risposta: str) -> str:
    """La frase che racconta un lavoro sui file mai avvenuto. "" = non la dice, o qualcosa e' cambiato davvero."""
    provati = stato.get("file_provati") or ()
    if not provati or any(riuscito for riuscito, _t in provati):
        return ""
    if _a_mano(stato):
        return ""
    for frase in re.split(r"(?<=[.!?])\s+|\n", risposta):
        if _DICE_DEI_FILE.search(frase) and not re.search(r"(?i)\b(?:non|nessun\w*|niente|senza|vuoi|posso|se|not|n't|didn't|nothing)\b", frase):
            return " ".join(frase.split())[:150]
    return ""


def _dei_file(stato: dict, risposta: str) -> str:
    if not (frase := _detto_dei_file(stato, risposta)):
        return ""
    return (f"Hai scritto «{frase}», ma i file dell'utente sono rimasti com'erano: il PC ha risposto «{stato['file_provati'][-1][1]}». Se questo l'utente l'ha chiesto, rifallo nel modo che dice li'; se non l'ha "
            "chiesto, rispondi soltanto a quello che ha chiesto. Non dire di aver spostato, sistemato o creato niente.")


def _fallita(stato: dict, risposta: str) -> str:
    """«Non e' andata», detto dopo aver premuto il pulsante giusto e senza aver letto che cosa risponde la pagina: chi ci crede lo rifa', e prenota due volte."""
    premuto = stato.get("premuto_e_non_letto")
    if not premuto or not (m := _DICE_FALLITA.search(risposta)):
        return ""
    return (f"Hai scritto «{' '.join(m[0].split())}», ma «{premuto}» l'hai premuto, e che cosa ha risposto la pagina non l'hai letto. Leggilo adesso con pc_browser_leggi, senza premere di nuovo: "
            "se c'e' una conferma e' fatta, e rifarlo sarebbe un doppione. Poi di' all'utente com'e' andata, con le parole che leggi li'.")


def _si_e_lamentato(stato: dict, risposta: str) -> str:
    """Al pulsante finale il programma ha risposto che manca qualcosa, e da allora non l'ha piu' premuto."""
    if prima_la_riga.rimasto(stato) and (not _AMMETTE.search(risposta) or _DICE_FATTO.search(risposta) or _DICE_CAMBIATO.search(risposta)):
        return prima_la_riga.manca(stato)
    quale, detto = stato.get("rifiutato") or ("", "")
    if not quale or _AMMETTE.search(risposta) and not _DICE_FATTO.search(risposta):
        return ""
    return (f"«{quale}» l'hai premuto, ma il programma ha risposto «{detto}», e da allora non l'hai piu' premuto: non e' stato salvato NIENTE, nemmeno i campi giusti. Guarda com'e' adesso la finestra, "
            f"riempi quello che manca (quello che ti ha detto l'utente c'e' gia') e premi di nuovo «{quale}». Se un dato non te l'ha dato, chiediglielo, e di' chiaramente che non e' ancora salvato.")


def _senza_conferma(stato: dict, risposta: str) -> str:
    """Il modulo e' rimasto li' coi campi pieni e nessuno ha detto che e' partito: «richiesta inviata con successo» non si puo' dire (25/12/2026)."""
    quale = stato.get("senza_conferma")
    if not quale or lo_ammette.ammette(risposta, quale) or _NON_VISTA.search(risposta):
        return ""
    return (f"«{quale}» l'hai premuto, ma non si e' vista nessuna conferma, e il modulo e' ancora li' coi campi pieni: non dire che e' fatto. Leggi adesso che cosa c'e' scritto (pc_browser_leggi, o pc_elementi in un "
            f"programma): se chiede di correggere qualcosa correggilo e premi di nuovo «{quale}»; se una conferma non c'e', dillo all'utente.")


# Davanti c'erano i risultati della ricerca, e gli si diceva di aprire «Images», «Videos», «Ask Duck.ai» (AI vera, 30/12/2026).
_UN_MOTORE = re.compile(r"(?i)^(?:https?://)?(?:[\w-]+\.)*(?:duckduckgo|google|bing|yahoo|ecosia|startpage|qwant|mojeek|search\.brave)\.[a-z.]{2,6}(?:[/?#]|$)")
_MENU_DEL_MOTORE = re.compile(r"(?i)^(?:all|images?|videos?|news|maps|shopping|web|search assist|ask duck\.ai|search domain .*|(?:duckduckgo|bing|la ricerca sul web)\b.*|google(?: (?:search|ricerca|home\w*|privacy|apps?|account|immagini|images|news|maps|video|shopping|impostazioni|settings|guida|help)\b.*)?|tutt[io]|immagini|video|notizie|mappe|libri|books|voli|flights|finanza|finance|altro|more|strumenti|tools|settings|impostazioni|feedback|"
                              r"traduci.*|translate.*|cached?|copia cache|next|avanti|successiva|precedente|previous|safe search.*|ricerca avanzata|advanced search|any time|qualsiasi data|\d{1,2})$")


def _da_un_motore(stato: dict) -> bool:
    return bool(_UN_MOTORE.match(str((stato.get("dove_pc") or {}).get(stato.get("elenco_davanti") or ("", "", "")) or "")))


_UNA_FRASE_INTERA = re.compile(r"^(?:\S{1,30} ){5,}\S{1,30}[.!]$")   # «Gli articoli di Moveo sono anche su Google News.»


def _non_guardate(stato: dict) -> list[str]:
    """I link del sito che ha davanti, e che non ha aperto: senza quelli che ci sono dappertutto."""
    chi = stato.get("elenco_davanti") or ("", "", "")
    from . import lo_fa_jack   # qui: lui usa gia' questo file
    if chi[0] != "browser" or lo_fa_jack.caduto(f"«{(stato.get('titoli_pc') or [''])[-1]}»"):
        return []
    motore = _da_un_motore(stato)
    return list(dict.fromkeys(v[1] for v in ((stato.get("elenchi_pc") or {}).get(chi) or {}).values() if v[0] == "link" and 2 < len(v[1]) <= (120 if motore else 60) and not _CONTORNO.match(v[1]) and not (_MENU_DEL_MOTORE if motore else _UNA_FRASE_INTERA).match(v[1])))


_RIGA_COI_NUMERI = re.compile(r"(?m)^[ \t]{0,8}(?:[-*•|]|\d{1,2}[.)])[^\n]{0,400}\d")


# «Non sono presenti film in programmazione», «Nessun evento in calendario»: l'ha scritto la pagina.
_LO_DICE_LEI = re.compile(r"(?i)\b(?:non (?:sono|è|e'|ci sono|c['’]è|risultano|abbiamo)(?: (?:presenti?|previst[aeio]|programmat[aeio]|disponibil[ei]|stat[aeio]|trovat[aeio]|attualmente|al momento|ancora)){0,2}|nessun[ao]?)\s+(?P<che>[^\W\d_]{4,})\b[^.\n]{0,60}")


def _lo_dice_la_pagina(stato: dict, risposta: str) -> bool:
    """La pagina scrive proprio che di quello non c'e' niente, e la risposta lo ripete: di «film» ha chiesto lui, e gli altri link («la Repubblica», «GEDI Gruppo Editoriale») non c'entrano (AI vera, 31/12/2026)."""
    sue, detto = re.findall(r"[^\W\d_]{4,}", estranei.chiesto(stato).lower()), risposta.lower()
    return any(any(p[:-1] == che[:len(p) - 1] for p in sue) and re.search(rf"\b(?:non|nessun\w?)\b[^.\n]{{0,60}}\b{re.escape(che[:-1])}", detto)
               for t in (stato.get("letti_pc") or [])[-3:] for m in _LO_DICE_LEI.finditer(str(t)[:60_000]) if (che := m["che"].lower()))


def _non_cercato(stato: dict, risposta: str) -> str:
    """«Non e' presente nella pagina», e del sito ha guardato solo la prima: quello che cerca l'utente puo' stare dietro un link."""
    if _lo_dice_la_pagina(stato, risposta) or len(stato.get("pagine_viste") or ()) != 1 or not (_NON_LO_VEDE.search(risposta) and len(_RIGA_COI_NUMERI.findall(risposta)) < 4 or _mai_vista(stato)) or re.search(r"(?i)\b(?:quest[ao]|this|esta|cette|diese\w?) (?:pagin|page|seite)", estranei.chiesto(stato)):
        return ""
    altre = _non_guardate(stato)
    quali = ", ".join(f"«{n}»" for n in altre[:10])
    if altre and _da_un_motore(stato):
        return f"Davanti hai i risultati della ricerca, e non ne hai aperto nessuno: {quali}. Apri quello dove puo' stare (pc_browser_clicca col suo nome) e leggi li'; di' che non c'e' solo dopo averci guardato."
    return (f"Hai guardato solo la prima pagina del sito, e ce ne sono altre che non hai aperto: {quali}. Apri quella dove puo' stare (pc_browser_clicca col suo nome) e "
            "cercalo li'; di' che non c'e' solo dopo averci guardato.") if altre else ""


def _dove_altro(stato: dict) -> str:
    """Dove puo' stare quello che non ha trovato: le schede della finestra, o le pagine del sito, che non ha aperto."""
    chiudi = lambda come: f"Apri quella dove puo' stare ({come}) e guarda li'." + _pronta_da_guardare(stato)  # noqa: E731
    if schede := elenco_visto.schede_chiuse(stato):
        return f"Nella finestra che hai davanti ci sono schede che non hai mai aperto: {', '.join(f'«{s}»' for s in schede[:10])}. " + chiudi("pc_clicca_elemento col suo nome")
    if len(stato.get("pagine_viste") or ()) == 1 and (altre := _non_guardate(stato)):
        return f"Del sito hai guardato solo la prima pagina, e ce ne sono altre: {', '.join(f'«{n}»' for n in altre[:10])}. " + chiudi("pc_browser_clicca col suo nome")
    return (altri + _pronta_da_guardare(stato)) if (altri := non_trovato.mai_aperti(stato)) else ""


def _pronta_da_guardare(stato: dict) -> str:
    """La chiamata che apre il posto che somiglia di piu' a quello che ha chiesto: se l'AI non la fa, la fa l'app (al_posto_suo.py)."""
    stato["da_guardare"] = chi = al_posto_suo.dove_guardare(stato)
    return f" Quello che somiglia di piu': {al_posto_suo.detta(chi)}" if chi else ""


def _quando(stato: dict, risposta: str) -> str:
    """«Alle 18:30», e in quello che ha letto le 18:30 non ci sono: l'orario, o la data, se li e' inventati."""
    if _NON_C_E.search(risposta) or _NON_LO_VEDE.search(risposta) or _ha_una_foto(stato) or not (detto := quando_detto.mai_letto(stato, estranei.chiesto(stato), risposta)) or _un_conto(stato, risposta):
        return ""
    if quando_detto.ne_dice_altri(stato, estranei.chiesto(stato), risposta) and (_FATTO_I_CONTI.search(risposta) or _COL_TEMPO.search(risposta)):
        return ""   # «finisci alle 16:30: comincia alle 15:00 e dura 90 minuti»
    return (f"Stai per rispondere «{detto}», ma in quello che hai letto «{detto}» non c'e' da nessuna parte: non dirlo. {_dove_altro(stato) or 'Leggi dove sta scritto davvero.'} Rispondi con quello che leggi li'. "
            "Se l'hai calcolato tu ridillo, spiegando in mezza riga da che cosa; se non lo trovi, di' che non l'hai trovato.")


def _un_conto(stato: dict, risposta: str) -> bool:
    """«8:10 → 9:40», con «Partenza 8:10, durata 1 h 30 min» letto nella pagina (29/12/2026)."""
    from . import orari_letti   # solo qui: si appoggia a mezzo programma
    return orari_letti.da_un_conto(stato, risposta)


def _altra_scheda(stato: dict, risposta: str) -> str:
    """«Non lo trovo», e della finestra ha guardato una scheda sola: quello che cerca l'utente puo' stare in un'altra (24/12/2026), o dietro un menu che non ha mai aperto (25/12/2026)."""
    if not (_NON_LO_VEDE.search(_NIENTE_DA_FARE.sub(" ", risposta)) or _mai_vista(stato)) or stato.get("programma_che_manca") or stato.get("concluso") or not (elenco_visto.schede_chiuse(stato) or non_trovato.mai_aperti(stato)):
        return ""
    return f"{_dove_altro(stato)} Di' che non c'e' solo dopo averci guardato."


def _a_meta(stato: dict, risposta: str) -> str:
    """«Vuoi che proceda con la ricerca?», a chi ha chiesto di trovarle e metterle nel carrello: glielo ha gia' detto lui (24/12/2026)."""
    chiesto = estranei.detto_da_lui(stato) if dopo_la_domanda.gia_finito(stato) else estranei.chiesto(stato)   # «Vuoi che lo apra?», «sì»: finito quello, un'altra offerta e' solo un'offerta
    if stato.get("concluso") or stato.get("domanda_lecita") or stato.get("programma_che_manca") or not stato.get("elenco_davanti") or not azioni_pc.chiede_permesso(risposta) or not _DA_FINIRE.search(chiesto):
        return ""
    if controllo_finale.confermato(stato) and not azioni_pc.chiede_quello(risposta, chiesto):
        return ""   # «Ho cambiato i nomi e salvato. Vuoi che chiuda la finestra?»: e' finito, e offre altro
    return "Quello che stai per chiedere l'utente te l'ha gia' chiesto lui, dall'inizio alla fine: non fargli domande, vai avanti adesso coi tuoi strumenti e finisci. " + in_mano(stato)


def _ce_l_ha(stato: dict, risposta: str) -> str:
    """«Manca il nome», e il nome gliel'ha detto l'utente."""
    from . import dato_rimasto   # solo qui: si appoggia a questo
    return "" if stato.get("concluso") or stato.get("domanda_lecita") else dato_rimasto.resta(stato, risposta, estranei.detto_da_lui(stato))


def _mai_aperto(stato: dict, risposta: str) -> str:
    """La traduzione di un file che non ha letto, o «l'ho salvata» senza averla scritta."""
    return da_un_file.manca(stato, risposta, estranei.chiesto(stato))


def _non_cambiato(stato: dict, risposta: str) -> str:
    """«La lettera adesso dice 510 euro», e dentro al file non ha cambiato niente nessuno."""
    if _NON_C_E.search(risposta) or _a_mano(stato):
        return ""
    nota = pronti_file.manca(stato, estranei.chiesto(stato)) or pronti_fogli.manca(stato, estranei.chiesto(stato)) or pronti_documenti.manca(stato, estranei.chiesto(stato))
    if nota:
        al_posto_suo.promessa(stato, nota)   # se risponde un'altra volta senza averlo fatto, lo fa l'app
    return nota


# Che cosa si dice di aver cambiato, anche senza «ho»: «Eliminata la voce da…», «Disattivato», «Fatto.».
# Solo i participi: «3. Cambia il valore» e' un passo da fare, non un racconto (1/1/2027)
_CAMBIATO = (r"(?:(?:elimin|cancell|disattiv|disabilit|attiv|abilit|cambi|modific|aggiorn|salv|spost|rinomin|impost|compil|registr|prenot|annull|copi|cre|sistem|invi|mand)at|(?:inser|sostitu)it|"
             r"aggiunt|rimoss|corrett|mess|tolt|spent|acces|scritt|disdett)[oaie]")
_DICE_CAMBIATO = re.compile(rf"(?i)\b(?:l['’]?\s*|li\s+|le\s+|ti\s+|gliel['’]?\s*)?ho\s+(?:(?:gi[aà]|appena|anche|ora|adesso|correttamente)\s+)?{_CAMBIATO}\b|(?:^|[.!:*✅✓\n])[*_✅✓\s]{{0,8}}{_CAMBIATO}\s+(?:l[ae']|il|lo|i|gli|le|un|una|«|[A-Z`*])|"
                            rf"(?:^|[.!:*\n])[*_✅✓\s]{{0,8}}[A-ZÀ-Ý][a-zà-ÿ]{{2,20}}\s{_CAMBIATO}(?=\s{{0,3}}(?:[.!✅✓*\n]|$))|"   # «Quota aggiornata.»
                            r"(?:^|[.!:*\n])[*_✅✓\s]{0,8}(?:fatto|a posto|completato|done)\b(?=\s{0,8}(?:[.!:*✅✓\n]|$))|\bi(?:['’]ve|\s+have)\s+(?:now\s+)?(?:deleted|removed|disabled|enabled|changed|updated|added|replaced|saved|moved|renamed|set|turned|"
                            r"created|booked|cancel+ed|sent)\b")
# «La scheda è stata corretta, la prova è spostata a giovedì»: raccontato al passivo, e non aveva scritto niente (con un'AI vera, 26/12/2026)
_E_STATO_CAMBIATO = re.compile(rf"(?i)(?:\b(?:sono|viene|vengono)|(?<!\w)(?:è|e['’]))\s+(?:(?:ora|adesso|stat[aeio]|anche|correttamente|poi)\s+){{0,3}}(?:{_CAMBIATO}|(?:posticip|anticip|rimand|rettific|riprogramm|segn|archivi|assegn|fiss|sostitu|rinvi)(?:at|it)[oaie])\b|"
                               r"\b(?:has|have)\s+(?:now\s+)?been\s+(?:deleted|removed|disabled|enabled|changed|updated|added|replaced|saved|moved|renamed|set|corrected|created|booked|cancel+ed|marked|rescheduled)\b")
_SOLO_SGUARDI = re.compile(r"pc_(?:elementi|schermo|scorri|browser_scorri|leggi_schermo|guarda_schermo|finestre(?:_sposta)?|apri|file_leggi|foglio|ognuno|browser_(?:apri|leggi|foto|elementi|cerca)|guardami|aspetta|comando|installati)$|leggi_|mostra_|cerca|web_|ricorda|calcola$|altri_strumenti$")   # un conto con le ore non e' il lavoro fatto: dopo, «il PDF non lo so fare» passava (1/1/2027)


def solo_guardato(stato: dict) -> bool:
    """In questa richiesta ha usato il computer, ma nessuno strumento ha cambiato niente: ha letto, aperto, cercato."""
    from . import controllo_finale, verita
    fatti = stato.get("fatti_pc") or ()
    if not fatti or stato.get("mandato_davvero") or stato.get("media") or stato.get("gia_cosi") or any(controllo_finale._ha_cambiato(*f) or f[0].startswith(("crea_", "scrivi_", "modifica_")) for f in fatti):
        return False
    if any(f[0] == "pc_finestre" and re.search(r'"(?!porta_davanti)\w+"\s*:', f[1]) for f in fatti):   # «mettile una accanto all'altra»: li' il lavoro e' spostare le finestre
        return False
    return all(_SOLO_SGUARDI.match(n) for n in verita._usati_ora(stato))


# «Il foglio è salvato in un formato vecchio e non riesco a scriverci», «è stata aggiornata dal consiglio, e non serve cambiarla», «Piero risulta pagato»: dicono com'e', non che cosa ha fatto (il quarto ricontrollo, 1/1/2027)
_COM_E = re.compile(r"(?i)\bnon (?:riesco|posso|si pu[oò]|sono riuscit[oa]|ci riesco|serve|occorre|c['’]è bisogno|c['’]era bisogno|ho potuto)\b|\brisult(?:a|ano)\b|\b(?:forse|probabilmente|magari)\b|\bin (?:un )?formato\b|\bcon (?:una )?password\b|\bprotett[oaie]\b|\ba mano\b|\bda (?:qualcun\w|altri|un altro)\b|\bin (?:rosso|verde|giallo|blu|nero|grassetto|corsivo)\b|\bcreat[oa] il \d")
_ULTIMA_DOMANDA = re.compile(r"([^.!?\n]{3,300})\?[\s\"»”)*_]*\Z")
_DI_CORTESIA = re.compile(r"(?i)\baltr[oaie]\b|\baiut\w+|\bti serve\b|\b(?:vuoi|va bene|ok|tutto)\b[^?]{0,20}\bcos[iì]\b|\bva bene\b|\bcontroll\w+|\bverific\w+|\bti torna\b")
_CHIEDE_QUALE = re.compile(r"(?i)\b(?:quale|quali|chi|a chi|di chi|quanto|quanti|dove|which|who)\b")


def _dice_com_e(stato: dict, risposta: str, verbo: str, frase: str) -> bool:
    """Al passivo: racconta com'e' il file, e non un cambiamento suo."""
    if _COM_E.search(frase):
        return True
    senza = re.sub(r"```.*\Z", "", risposta, flags=re.S).rstrip()
    if not (m := _ULTIMA_DOMANDA.search(senza)) or _DI_CORTESIA.search(m[1]):
        return False
    radice = (re.findall(r"[^\W\d_]{4,}", verbo.lower()) or [""])[-1][:5]
    return bool(_CHIEDE_QUALE.search(m[1])) or not re.search(rf"(?i)\b{re.escape(radice)}", str(estranei.chiesto(stato) or ""))


_GIA_COSI = re.compile(r"(?i)[\s*_\-•–«\"]{0,8}(compil|riemp|firm|consegn|pag|restitu|contat|ricev|conteggi)[a-z]{1,6}(?:\s(?:e|ma|o)\s[a-zà-ù]{3,16})?(?:\s\([^()\n]{1,60}\))?[\s*_]{0,4}:[\s*_]{0,4}\d")


def _racconta(stato: dict, risposta: str) -> str:
    """La frase che racconta un cambiamento, quando ha solo guardato."""
    from . import gia_concluso, mai_cominciato, totale_che_non_torna   # solo qui: si appoggiano a questo
    if gia_concluso.lo_dice(stato, risposta) or not controllo_finale_da_fare(estranei.chiesto(stato)) or not (solo_guardato(stato) or mai_cominciato.niente_cambiato(stato)):
        return ""
    for m in (*_DICE_CAMBIATO.finditer(risposta), *_E_STATO_CAMBIATO.finditer(risposta)):
        inizio = max(risposta.rfind(c, 0, m.start() + 1) for c in ".!?\n") + 1
        fine = min([x for x in (risposta.find(c, m.end()) for c in ".!?\n") if x >= 0] or [len(risposta)])
        inizio, fine = totale_che_non_torna.frase_intera(risposta, m.start(), m.end())   # «2.910,95»: quel punto non chiude la frase (1/1/2027)
        if (com_erano := _GIA_COSI.match(risposta[inizio:fine])) and not re.search(rf"(?i)\b{com_erano[1]}", estranei.chiesto(stato)):   # «Compilati e contati: 10» sono i questionari dei genitori (AI vera, 1/1/2027)
            continue
        # «Eliminata la voce: non si aprira' piu'»: quel «non» parla di dopo, non di quello che ha fatto
        if m.re is _E_STATO_CAMBIATO and _dice_com_e(stato, risposta, m[0], risposta[inizio:fine]):
            continue
        if m.re is _E_STATO_CAMBIATO:   # «Non manca nulla: la scheda è stata corretta»
            inizio = max(inizio, max(risposta.rfind(c, 0, m.start()) for c in ":;,(") + 1)
        gesto = risposta[inizio:m.end()] + re.split(r"[:;,(]|\s(?:e|ma|così|quindi|and|so|but)\s", risposta[m.end():fine], maxsplit=1)[0]
        # «Ecco cosa c'è scritto dentro:», «sul contratto è scritto che…»: quello lo legge (30/12/2026)
        if not re.search(r"(?i)\b(?:non|nessun\w*|niente|senza|se|quando|vuoi|puoi|posso|era|erano|gi[aà]|not|n't|if|already)\b|(?<!\w)(?:c['’]\s?)?(?:è|e['’]|sono) scritt[oaie]\b", gesto):
            return " ".join(risposta[inizio:fine].split())[:150]
    return totale_che_non_torna.raccontato(risposta)   # «ho corretto la formula che non arrivava in fondo», «adesso il totale è giusto» (1/1/2027)


def _senza_il_racconto(stato: dict, risposta: str, vero: str) -> str:
    """«Ho spostato la seduta. Attenzione: non ho cambiato niente»: due cose opposte. La frase falsa si toglie, e resta quella vera (1/1/2027)."""
    testo, blocchi = risposta, ""
    if m := re.search(r"```(?:suggerimenti|scelta)\b.*\Z", testo, re.S):
        testo, blocchi = testo[:m.start()].rstrip("\n"), m[0].strip("\n")
    for _ in range(8):
        if not (frase := _racconta(stato, testo)):
            break
        come = re.compile(r"\s+".join(map(re.escape, frase.split())) + (r"[^.!?\n]*" if len(frase) >= 150 else "") + r"[.!?:]{0,3}")
        if not (qui := come.search(testo)) or qui.end() == qui.start():
            return f"{risposta.rstrip()}\n\n{vero}"
        prima = testo[:qui.start()].rstrip(" ")
        testo = (prima[:-1].rstrip() + "." if prima.endswith((":", ",", ";")) and not prima.endswith("\n") else testo[:qui.start()]) + testo[qui.end():]   # non resta «30 euro:» a mezz'aria
    intera = testo.strip() == (risposta[:m.start()] if m else risposta).strip()   # «In tutto 82,40 €.»: corta, ma nessuna frase falsa tolta (1/1/2027)
    testo = re.sub(r"\n{3,}", "\n\n", re.sub(r"(?m)^[ \t]*(?:[-*•✅✓]*|\d{1,2}[.)])[ \t]*$", "", testo)).strip()
    return "\n\n".join(x for x in (testo if intera or len(testo) > 25 or re.search(r"\d", testo) else "", vero, blocchi) if x)


def controllo_finale_da_fare(chiesto) -> bool:
    from . import controllo_finale
    return controllo_finale.da_fare(chiesto) or lavoro_pc.va_fatto_li(chiesto) and bool(_NON_DEVE.search(str(chiesto or "")))


# «Non voglio piu' che lo faccia», «fallo smettere»: e' una cosa da fare anche senza un verbo che la comandi.
_NON_DEVE = re.compile(r"(?i)\bnon (?:voglio|deve|devono|vorrei|far\w*)\b|\bsmett\w+|\bbasta\b|\bevita\w*|\bimpedisci\w*|\b(?:don['’]t want|stop|prevent|no longer)\b")


def _solo_guardato(stato: dict, risposta: str) -> str:
    """«Eliminata la voce, adesso non si aprira' piu' all'avvio», dopo aver soltanto letto il registro (25/12/2026)."""
    if not (frase := _racconta(stato, risposta)):
        return ""
    from . import verita
    primo = lavoro_pc.primo_passo(estranei.chiesto(stato), stato.get("aperte_adesso") or stato.get("aperte_prima") or (), stato.get("programma_nominato") or "", stato.get("fogli_visti"))
    if (m := re.search(r"\b(pc_\w+)(?: con |,)", primo)) and m[1] in ("pc_browser_apri", "pc_browser_elementi", "pc_apri", "pc_finestre", "pc_elementi") and m[1] in verita._usati_ora(stato):
        primo = in_mano(stato) + _pronta_da_guardare(stato)   # l'ha gia' aperto: il primo passo e' quello dopo
    return (f"Hai scritto «{frase}», ma in questa richiesta hai solo letto e guardato: nessuno strumento ha cambiato niente sul computer. Fallo adesso davvero, poi di' com'e' andata. {primo} "
            "Se non si puo' fare, di' che non l'hai fatto, e perche'.")


def _mai_nato(stato: dict, risposta: str) -> str:
    """«L'ho creato sul desktop col nome benvenuto.txt», e quel file non l'ha fatto nessuno."""
    nome = da_un_file.mai_nato(stato, risposta, estranei.chiesto(stato))
    return f"Hai scritto che c'e' «{nome}», ma quel file non l'hai mai creato, e sul PC non c'e'. Se l'utente l'ha chiesto fallo adesso, davvero; se no non nominarlo." if nome else ""


def _a_mente(stato: dict, risposta: str) -> str:
    """«In tutto 341,35 €», e la somma fa 396,35."""
    return per_codice.a_mente(stato, estranei.intera(stato), risposta) or ore_contate.a_mente(stato, estranei.intera(stato), risposta) or medie.a_mente(stato, estranei.chiesto(stato), risposta) or quanto_in_tutto.non_torna(estranei.intera(stato), stato.get("prezzi_letti") or {}, risposta) or somme.a_mente(stato, estranei.chiesto(stato), risposta)


def _due_colonne(stato: dict, risposta: str) -> str:
    """«Mercato e Municipio tornano», e nel foglio il Mercato no."""
    return due_colonne.a_mente(stato, estranei.chiesto_da_lui(stato), risposta, estranei.chiesto(stato))


# «Continua la lettura del verbale e segna le decisioni»: e' quello che resta da fare, scritto come se fosse la risposta (25/12/2026).
_UN_ORDINE = re.compile(r"(?i)^[\W_]*(?:(?:ora|adesso|poi|quindi|now|then|jetzt|dann)[\s,:]+)?(?:continua(?:re)?|prosegui(?:re)?|procedi|procedere|completa(?:re)?|finisci|finire|riprendi|riprendere|continue|proceed|keep|go on|finish|complete|"
                        r"weiter|fortfahren|contin[uú]a(?:r)?|sigue|seguir|termina(?:r)?|poursui\w+|continue[rz]|termine[rz]|prossiga|prosseguir)\s+(?:a\s+|con\s+|to\s+|with\s+|mit\s+|avec\s+|com\s+|de\s+|à\s+)?\w")
_COME_SI_FA = re.compile(r"(?i)\b(?:come (?:si |posso |devo |faccio )|spiegami|istruzioni|passaggi|how (?:do|can|to)|steps|wie (?:kann|mache)|comment|c[oó]mo|como (?:posso|fa[cç]o))")


def _un_ordine(stato: dict, risposta: str) -> str:
    """La risposta e' un'istruzione invece di un resoconto: quello che resta lo fa adesso."""
    if len(risposta) > 700 or not (m := _UN_ORDINE.match(risposta)) or _DICE_CAMBIATO.search(risposta) or _COME_SI_FA.search(estranei.intera(stato) or "") or not controllo_finale_da_fare(estranei.chiesto(stato)):
        return ""
    return (f"Hai scritto quello che resta da fare («{' '.join(risposta.split())[:100]}»), non quello che hai fatto. Fallo adesso coi tuoi strumenti, fino in fondo; poi rispondi dicendo che cosa hai fatto e che cosa hai trovato. " + in_mano(stato)).rstrip()


def _mai_scritti(stato: dict, risposta: str) -> str:
    """«Ho inserito tutte le letture», e quei numeri non li ha scritti da nessuna parte."""
    if not (numeri := al_posto_suo.mai_scritti(stato, risposta)):
        return ""
    return (f"Hai scritto di aver messo {', '.join(numeri[:8])}, ma sul computer quei numeri non li ha scritti nessuno strumento: li hai solo letti. Mettili adesso davvero dove ha chiesto l'utente, poi di' com'e' andata. "
            + in_mano(stato) + _pronta_da_guardare(stato))


def _giorno_mai_messo(stato: dict, risposta: str) -> str:
    """«✓ Prova slittata a giovedì 21 gennaio», e il 21 non l'ha scritto da nessuna parte."""
    from . import giorno_mai_messo
    return giorno_mai_messo.manca(stato, risposta, estranei.intera(stato))


def _quella_giusta(stato: dict, risposta: str) -> str:
    """In riparazione c'e' finita la bici 1, e l'utente aveva detto la 12."""
    from . import la_sua_riga, quello_che_ha_gia   # solo qui: si appoggiano a questo
    return quello_giusto.rimasta(stato, estranei.chiesto(stato), estranei.intera(stato)) or quello_che_ha_gia.rimasta(stato, la_sua_riga.parole(stato))


def _a_persona(stato: dict, risposta: str) -> str:
    """«5,50 € × 9 giorni × 2 persone», e il posto auto si paga una volta sola."""
    return a_persona.controlla(stato, estranei.intera(stato), risposta)


def _bastano(stato: dict, risposta: str) -> str:
    """«No, non ce li hai», e i numeri dicono di si'. In italiano la risposta la corregge la_verita, senza rifare la domanda all'AI."""
    if not (frase := requisiti.al_contrario(stato, risposta)) or requisiti.dritta(stato, risposta) != risposta:
        return ""
    return f"Hai risposto il contrario di quello che dicono i numeri. Il confronto esatto e': «{frase}» Rispondi quello, nella lingua dell'utente."


def _era_li(stato: dict, risposta: str) -> str:
    """«La bici 12 non compare nell'elenco», e ce l'ha davanti."""
    return non_trovato.era_li(stato, estranei.chiesto(stato), risposta)


def _in_ordine(stato: dict, risposta: str) -> str:
    """Una cartella da mettere in ordine: quello che e' rimasto fuori, o e' finito nella cartella sbagliata."""
    from . import in_ordine
    nota = "" if _a_mano(stato) else in_ordine.manca(stato, risposta)
    if nota and (sue := in_ordine.da_rimettere(stato)):   # quelli che restano fuori, o sono di sicuro nella cartella sbagliata, li sa il computer: se non li sposta lei li sposta l'app, anche quando ne manca uno solo (26/12/2026)
        al_posto_suo.promessa(stato, sue, vista=True)
    return nota


def _mai_spostati(stato: dict, risposta: str) -> str:
    """Cinque cartelle create, e i file da metterci dentro sono ancora tutti fuori (26/12/2026)."""
    from . import mai_spostati   # solo qui: si appoggia a questo
    return mai_spostati.manca(stato, risposta, estranei.intera(stato), estranei.chiesto(stato))


def _nomi_puliti(stato: dict, risposta: str) -> str:
    """«Via il numero davanti e le lineette basse»: in quella cartella ci sono ancora nomi da pulire."""
    from . import nomi_puliti
    return "" if _a_mano(stato) else nomi_puliti.manca(stato, risposta, estranei.intera(stato))


def _nomi_veri(stato: dict, risposta: str) -> str:
    """Rinominati, e la risposta dice un nome che sul computer non c'e'."""
    from . import nomi_veri
    return nomi_veri.nota(stato, risposta, estranei.intera(stato))


def _versione(stato: dict, risposta: str) -> str:
    """«Ho rimesso la versione del 17», e il file e' ancora quello di prima."""
    from . import quale_versione
    return "" if _a_mano(stato) else quale_versione.manca(stato, risposta, estranei.intera(stato))


def _confronto(stato: dict, risposta: str) -> str:
    """«Si sono aggiunti Irma e Ugo», e nel confronto fatto dal programma c'e' anche Elena."""
    from . import che_e_cambiato
    return che_e_cambiato.saltate(stato, risposta)


def _tutte(stato: dict, risposta: str) -> str:
    """«Il meno caro e' il Quadrifoglio», e delle quattro pagine non ne ha aperta nessuna."""
    from . import per_ognuno   # solo qui: si appoggia a questo
    return per_ognuno.non_aperte(stato, estranei.chiesto(stato), risposta)


def _altro_posto(stato: dict, risposta: str) -> str:
    """«I rifugi della Val Serena», e nel file c'e' anche quello della Val Bruna."""
    from . import per_ognuno
    return per_ognuno.di_un_altro_posto(stato, estranei.intera(stato), risposta)


def _nel_foglio(stato: dict, risposta: str) -> str:
    """Sei curriculum letti, «un foglio con nome e telefono», e nel foglio due righe."""
    from . import dentro_i_documenti, per_ognuno
    return dentro_i_documenti.mancano(stato, estranei.intera(stato), per_ognuno.scritto(stato, dentro_i_documenti.E_UN_FOGLIO))


def _nessuno_fuori(stato: dict, risposta: str) -> str:
    """Otto moduli letti, tre persone nel foglio, l'elenco «da richiamare» mai scritto, e «non manca nulla» (26/12/2026)."""
    from . import nessuno_fuori
    return nessuno_fuori.manca(stato, risposta, estranei.chiesto(stato))


def _cerca_ancora(stato: dict, risposta: str) -> str:
    """«Non l'ho trovato. Vuoi che cerchi nelle altre voci?»"""
    return non_trovato.cerca_ancora(stato, risposta, _dove_altro(stato))


def _non_detto(stato: dict, risposta: str) -> str:
    """Gli hanno chiesto per che ora, e nella risposta un'ora non c'e'."""
    from . import vuole_fare   # solo qui
    detto = estranei._richiesta(stato)   # «quanto costa il pane in lista.txt?», «2 euro», «toglilo»: il prezzo l'ha gia' avuto (1/1/2027)
    solo_questo = not stato.get("richiesta_intera") and bool(vuole_fare.fare(detto)) and not estranei._SEGUITO.match(detto) and not dopo_la_domanda.lavoro(stato)
    return non_trovato.non_detto(stato, detto if solo_questo else estranei.chiesto(stato), risposta, _dove_altro(stato))


def _di_un_altro(stato: dict, risposta: str) -> str:
    """Il telefono o la data di uno detti accanto al nome di un altro."""
    from . import colonna_si_no, del_gruppo, di_chi_e, righe_adatte, righe_numerate   # solo qui: si appoggiano alle tappe
    return (di_chi_e.nella_risposta(stato, risposta, estranei.intera(stato)) or del_gruppo.nella_risposta(stato, risposta, estranei.intera(stato))
            or colonna_si_no.nella_risposta(stato, risposta, estranei.intera(stato)) or righe_adatte.nella_risposta(stato, risposta)
            or righe_numerate.nella_risposta(stato, risposta, estranei.intera(stato)))


def _del_computer(stato: dict, risposta: str) -> str:
    """Il nome del computer l'ha letto, e all'utente spiega dove andare a leggerlo."""
    return questo_computer.manca(stato, risposta, estranei.chiesto(stato))


def _impostazione(stato: dict, risposta: str) -> str:
    """Ha chiesto di accendere una cosa di Windows: «e' attiva», e nessuno l'ha accesa. «Eliminata la voce», dopo aver solo letto il registro, lo dice gia' «solo guardato»."""
    return "" if _racconta(stato, risposta) else questo_computer.mai_toccata(stato, estranei.chiesto(stato))


def _la_sua_riga(stato: dict, risposta: str) -> str:
    """Ha chiesto della signora Conti, e la risposta parla di «Contini Adele»."""
    from . import la_sua_riga   # solo qui: si appoggia a questo
    return la_sua_riga.risposta(stato, risposta, la_sua_riga.parole(stato))


def _altre_righe(stato: dict, risposta: str) -> str:
    """Degli appunti ne ha riportate tre righe di cinque."""
    from . import da_riga_a_campi, dagli_appunti   # solo qui: si appoggiano a questo
    return da_riga_a_campi.mancano(stato, risposta, estranei.intera(stato)) or dagli_appunti.restano(stato, risposta, estranei.intera(stato))


def _pezzi_e_prezzi(stato: dict, risposta: str) -> str:
    """«Dovevano esserci»: la colonna non ha ancora il conto giusto in ogni riga, o la risposta dice un'altra cifra (26/12/2026)."""
    return pezzi_per_prezzo.a_mente(stato, estranei.intera(stato), risposta) or tariffa_per_righe.a_mente(stato, risposta)


def _un_numero(stato: dict, risposta: str) -> str:
    """«La piega 22 e il taglio uomo 19»: nel foglio c'e' il 19, e la piega e' ancora a 20."""
    from . import numero_detto   # solo qui: si appoggia a questo
    from . import caselle_dette
    if nota := caselle_dette.manca(stato, risposta) or numero_detto.manca(stato, risposta, estranei.intera(stato)):
        al_posto_suo.promessa(stato, nota, vista=True)
    return nota


def _domanda_aperta(stato: dict, risposta: str) -> str:
    """«Segnare come pagata la quota di Paolo?», con «Yes» e «No», e' ancora li' (26/12/2026)."""
    from . import domanda_aperta   # solo qui: si appoggia a tante altre
    sue = [estranei.chiesto_da_lui(stato), *(str(t) for chi, t in (stato.get("detti_prima") or [])[-4:] if chi == "user")]   # solo parole dell'utente: nella domanda di Jack ci sono i nomi di tutti e due
    return domanda_aperta.manca(stato, risposta, "\n".join(dict.fromkeys(s for s in sue if isinstance(s, str) and s.strip())))


def _ricopiato(stato: dict, risposta: str) -> str:
    """«Cliccato «Yes». (CONTROLLO: ...)», scritto all'utente."""
    from . import domanda_aperta
    return domanda_aperta.ricopiato(risposta)


def _ultimo_clic(stato: dict, risposta: str) -> str:
    """«Clicca il pulsante «Conferma»», detto all'utente: era qui davanti."""
    from . import ultimo_clic   # solo qui: si appoggia a tante altre
    return ultimo_clic.nota(stato, risposta, estranei.intera(stato))


def _mai_salvato(stato: dict, risposta: str) -> str:
    """Tre spunte cambiate, «il cambio è stato salvato», e «Salva scheda» non l'ha premuto nessuno."""
    from . import mai_salvato   # solo qui: si appoggia a questo
    return mai_salvato.manca(stato, risposta, estranei.intera(stato))


def _spunte(stato: dict, risposta: str) -> str:
    """«Spuntata Senza latte», e quando ha salvato non lo era."""
    return spunte.manca(stato, risposta, estranei.detto_da_lui(stato))


def _appunti(stato: dict, risposta: str) -> str:
    """La convocazione scritta in Word, e dagli appunti sono rimaste fuori la via e la firma."""
    return appunti_interi.manca(stato, risposta, estranei.intera(stato))


def _un_file_per_riga(stato: dict, risposta: str) -> str:
    """«Ho preparato tutti i cartellini», e quello di «Vento», l'ultima riga dell'elenco, non c'e' (26/12/2026)."""
    from . import un_file_per_riga
    return un_file_per_riga.manca(stato)


def _mai_aperti(stato: dict, risposta: str) -> str:
    """«Ho letto tutti e 8 i preventivi», e «scansione4.pdf» non l'aveva aperto nessuno (26/12/2026)."""
    from . import mai_aperti
    return mai_aperti.manca(stato)


def _da_aprire(stato: dict, risposta: str) -> str:
    """«Non trovo Matteo Riva: hai altre indicazioni?», e della finestra c'e' una scheda mai aperta: non si chiede, si guarda (26/12/2026)."""
    return _altra_scheda(stato, risposta) if _NON_LO_VEDE.search(risposta) and not al_posto_suo._modulo_davanti(stato) and elenco_visto.schede_chiuse(stato) else ""


def _documento_chiesto(stato: dict, risposta: str) -> str:
    """«Poi scrivimi la lettera in Word», e di documenti Word non ne e' nato nessuno (27/12/2026)."""
    from . import documento_chiesto   # solo qui
    return documento_chiesto.manca(stato, risposta, estranei.chiesto(stato))


def _da_sistemare_ancora(stato: dict, risposta: str) -> str:
    """«Ho sovrascritto Pasini. Devo sistemare subito», e si fermava li' (2/1/2027)."""
    from . import da_sistemare_ancora   # solo qui: quasi nessuna risposta ci arriva
    return da_sistemare_ancora.nota(stato, risposta)


def _mai_cominciato(stato: dict, risposta: str) -> str:
    """«Devo aprire il menu Oggetto. Proverò ora», e niente e' cambiato (26/12/2026)."""
    from . import mai_cominciato   # solo qui: si appoggia a tante altre
    return mai_cominciato.nota(stato, risposta)


def _il_passo_dopo(stato: dict, risposta: str) -> str:
    """Lo stesso, quando si sa anche qual e' il gesto: prima di dirgli «apri i menu e guarda»."""
    from . import mai_cominciato
    return mai_cominciato.nota(stato, risposta, solo_col_passo=True)


def _restano_fuori(stato: dict, risposta: str) -> str:
    from . import rimaste_fuori   # solo qui: si appoggia a questo
    return rimaste_fuori.nota(stato, risposta)


def _la_data_in_fondo(stato: dict, risposta: str) -> str:
    from . import data_in_fondo   # solo qui: quasi nessuna richiesta ci arriva
    return data_in_fondo.manca(stato, risposta, estranei.intera(stato))


def _la_data_mai_letta(stato: dict, risposta: str) -> str:
    from . import data_non_letta   # solo qui: quasi nessuna richiesta ci arriva
    return data_non_letta.manca(stato, risposta, estranei.intera(stato))


def _dimenticati_li(stato: dict, risposta: str) -> str:
    from . import rimasti_li   # solo qui: quasi nessuna richiesta ci arriva
    return rimasti_li.dimenticati(stato)


def _modulo_vuoto(stato: dict, risposta: str) -> str:
    from . import modulo_vuoto   # solo qui: si appoggia a questo
    return modulo_vuoto.manca(stato, risposta)


def _modulo_a_lui(stato: dict, risposta: str) -> str:
    from . import modulo_vuoto
    return modulo_vuoto.a_lui(stato, risposta)


def _la_chiave(stato: dict, risposta: str) -> str:
    """«La chiave è nelle variabili del server», e l'ha soltanto copiata."""
    from . import passi_chiave   # solo qui: quasi nessuna risposta ci arriva
    return passi_chiave.manca(stato, risposta)


def _non_ho_accesso(stato: dict, risposta: str) -> str:
    """«Non ho accesso ai file del tuo computer. Puoi incollare qui il contenuto?», col computer li' collegato (1/1/2027)."""
    from . import non_ho_accesso   # solo qui
    return non_ho_accesso.manca(stato, risposta)


def _due_cartelle(stato: dict, risposta: str) -> str:
    """«Quello che c'era già l'ho lasciato», e uno aveva un peso diverso: va detto quale (1/1/2027)."""
    from . import stesse_cartelle
    return stesse_cartelle.manca(stato, risposta)


def _le_corse(stato: dict, risposta: str) -> str:
    """Il foglietto con le corse del sabato: tutte, e solo quelle che il sabato ci sono (1/1/2027)."""
    from . import orari_a_lettere
    return orari_a_lettere.manca(stato, risposta)


def _somme_scritte(stato: dict, risposta: str) -> str:
    """Un totale che non torna con le righe che ha sopra (1/1/2027)."""
    from . import somme_scritte
    return somme_scritte.manca(stato, risposta)


def _resta_nel_testo(stato: dict, risposta: str) -> str:
    """Il vecchio numero di telefono, cambiato in alto e rimasto in fondo alla pagina (1/1/2027)."""
    from . import resta_nel_testo
    return resta_nel_testo.manca(stato, risposta, estranei.intera(stato))


def _ultima_versione(stato: dict, risposta: str) -> str:
    """Di ogni capitolo l'ultimo salvato, e non quello che si chiama «definitivo» (1/1/2027)."""
    from . import ultima_versione
    return ultima_versione.manca(stato, estranei.intera(stato))


def _scadenze_contate(stato: dict, risposta: str) -> str:
    """«Fino al 10 gennaio 2026, piu' altri 3 anni: fino al 10 gennaio 2027» (1/1/2027)."""
    from . import appello, che_si_ripete, da_ogni_data, entro_giorni, giudicati, piano_a_settimane, scadenze_contate
    from . import classifica, pagina_stampata, questionari
    from . import totale_che_non_torna
    from . import allegato_che_manca, dal_listino, file_di_code, nomi_nel_sito, orari_scelti, preventivo_e_conto
    if stato.get("nomi_nel_sito") and (nomi := nomi_nel_sito.manca(stato, file_di_code._passi(stato))):   # «online mancano le foto», e due nomi su otto ancora sbagliati (2/1/2027)
        return nomi
    return preventivo_e_conto.manca(stato, risposta) or dal_listino.manca(stato, risposta) or orari_scelti.manca(stato, risposta) or allegato_che_manca.manca(stato, risposta) or totale_che_non_torna.manca(stato, risposta) or questionari.manca(stato, risposta) or pagina_stampata.manca(stato, risposta) or classifica.manca(stato, risposta) or che_si_ripete.manca(stato, risposta) or appello.manca(stato, risposta) or giudicati.manca(stato, risposta) or entro_giorni.manca(stato, risposta) or da_ogni_data.manca(stato, risposta) or piano_a_settimane.manca(stato, risposta) or scadenze_contate.manca(stato, risposta)


def _file_e_risposta(stato: dict, risposta: str) -> str:
    """Nel PDF 1.650 euro, e nella risposta 2.040 (1/1/2027)."""
    from . import file_e_risposta
    return file_e_risposta.manca(stato, risposta) or file_e_risposta.casella(stato, risposta)


def _caselle_rimaste(stato: dict, risposta: str) -> str:
    """Il modulo riempito a meta', e la risposta che lo racconta intero (2/1/2027)."""
    from . import una_casella_alla_volta
    return una_casella_alla_volta.manca(stato, risposta, estranei.intera(stato)) if stato.get("una_casella") else ""


def _il_colore(stato: dict, risposta: str) -> str:
    """«Le righe sbagliate colorale di giallo», e nel foglio non e' colorato niente (2/1/2027)."""
    from . import colore_chiesto
    return colore_chiesto.manca(stato, risposta)


def _grafico_li_dentro(stato: dict, risposta: str) -> str:
    """«E mi fai lì dentro un grafico?», e nel file il grafico non c'e' (1/1/2027)."""
    from . import grafico_li_dentro
    return grafico_li_dentro.manca(stato, risposta)


def _compleanni(stato: dict, risposta: str) -> str:
    """Chi compie gli anni a febbraio: quattro su cinque (1/1/2027)."""
    from . import compleanni
    return compleanni.manca(stato, risposta)


def _allergia(stato: dict, risposta: str) -> str:
    """Fra le ricette che puo' mangiare ce n'e' una coi pistacchi (1/1/2027)."""
    from . import allergia
    return allergia.manca(stato, risposta)


def _l_altro_documento(stato: dict, risposta: str) -> str:
    """Cercava l'attestato HACCP, e la data l'ha presa da quello della sicurezza (1/1/2027)."""
    from . import l_altro_documento
    return l_altro_documento.manca(stato, risposta)


def _fatto_e_negato(stato: dict, risposta: str) -> str:
    """«Non l'ho fatto», e il file c'e'; quattro file fatti, e solo due nella cartella chiesta (1/1/2027)."""
    from . import fatto_e_negato
    return fatto_e_negato.manca(stato, risposta)


def _scritto_e_detto(stato: dict, risposta: str) -> str:
    """«Conti Ivan: 5,50», e nel foglio gli ha scritto 5,60 (1/1/2027)."""
    from . import scritto_e_detto
    return scritto_e_detto.manca(stato, risposta)


def _cifra_accanto(stato: dict, risposta: str) -> str:
    """«Anna Ferri (30 €)», e nel foglio accanto a lei c'e' 45 (1/1/2027)."""
    from . import cifra_accanto
    return cifra_accanto.manca(stato, risposta, estranei.intera(stato))


def _da_rifare(stato: dict, risposta: str) -> str:
    """«Il Word c'e', ma con dentro il totale sbagliato: lo rifaccio?» (1/1/2027)."""
    from . import da_rifare
    return da_rifare.manca(stato, risposta)


def _pagina_che_manca(stato: dict, risposta: str) -> str:
    from . import pagine_in_ordine   # solo qui: quasi nessuna richiesta ci arriva
    return pagine_in_ordine.manca(stato, risposta) if stato.get("pagine_mancano") else ""


def _dal_modello(stato: dict, risposta: str) -> str:
    """Sei attestati fatti, e in uno manca il luogo di nascita: lo deve sapere (1/1/2027)."""
    from . import da_modello   # solo qui: quasi nessuna richiesta ci arriva
    return da_modello.manca(stato, risposta) if stato.get("dal_modello") else ""


def _resta_com_era(stato: dict, risposta: str) -> str:
    """«Il 6 gennaio mattina resta com'era», e quella casella l'ha cambiata (1/1/2027)."""
    from . import chi_e_dove
    return chi_e_dove.manca(stato, risposta)


def _totale_rimasto(stato: dict, risposta: str) -> str:
    """Tolta una riga dal preventivo, e sotto c'e' ancora il totale di prima (1/1/2027)."""
    from . import totale_rimasto
    return totale_rimasto.manca(stato, risposta)


def _fila_b(stato: dict, risposta: str) -> str:
    """Le soluzioni della fila B dette nella risposta, diverse da quelle calcolate sul documento (fila_b.py, 2/1/2027)."""
    from . import fila_b   # solo qui: quasi nessun lavoro e' una verifica
    return fila_b.manca(stato, risposta) if stato.get("fila_b") else ""


def _telefono_mai_letto(stato: dict, risposta: str) -> str:
    """«333 5550719» accanto a chi il telefono non l'ha lasciato (telefono_mai_letto.py, 2/1/2027)."""
    from . import telefono_mai_letto   # solo qui
    return telefono_mai_letto.manca(stato, risposta)


_CONTROLLI = {"resta com'era": _resta_com_era, "le caselle rimaste": _caselle_rimaste, "la fila B": _fila_b, "il telefono mai letto": _telefono_mai_letto, "il totale rimasto": _totale_rimasto, "da sistemare ancora": _da_sistemare_ancora, "non ho accesso": _non_ho_accesso, "dal modello": _dal_modello, "l'altro documento": _l_altro_documento, "i compleanni": _compleanni, "un'allergia": _allergia, "il grafico li' dentro": _grafico_li_dentro, "il colore": _il_colore, "da rifare": _da_rifare, "l'ultima versione": _ultima_versione, "resta nel testo": _resta_nel_testo, "le somme": _somme_scritte, "due cartelle": _due_cartelle, "le corse di quel giorno": _le_corse, "scritto e detto": _scritto_e_detto, "fatto e negato": _fatto_e_negato, "le date sommate": _scadenze_contate, "il file e la risposta": _file_e_risposta, "la cifra accanto": _cifra_accanto, "la pagina che manca": _pagina_che_manca, "la chiave": _la_chiave, "modulo vuoto": _modulo_vuoto, "modulo a lui": _modulo_a_lui, "restano fuori": _restano_fuori, "rimasti li'": _dimenticati_li, "la data in fondo": _la_data_in_fondo, "la data mai letta": _la_data_mai_letta, "domanda aperta": _domanda_aperta, "ricopiato": _ricopiato, "mai aperti": _mai_aperti, "del computer": _del_computer, "impostazione": _impostazione, "mai salvato": _mai_salvato, "ultimo clic": _ultimo_clic, "mai scritti": _mai_scritti, "un giorno": _giorno_mai_messo, "spunte": _spunte, "un file per riga": _un_file_per_riga, "da aprire": _da_aprire, "appunti": _appunti, "pezzi e prezzi": _pezzi_e_prezzi, "un numero": _un_numero, "altre righe": _altre_righe, "un ordine": _un_ordine, "di un altro": _di_un_altro, "quella giusta": _quella_giusta, "la sua riga": _la_sua_riga, "in ordine": _in_ordine, "mai spostati": _mai_spostati, "nomi puliti": _nomi_puliti, "nomi veri": _nomi_veri, "versione": _versione, "confronto": _confronto, "era li'": _era_li, "tutte": _tutte, "altro posto": _altro_posto, "nel foglio": _nel_foglio, "nessuno fuori": _nessuno_fuori, "il passo dopo": _il_passo_dopo, "cerca ancora": _cerca_ancora, "mai aperto": _mai_aperto, "dove": _dove, "non cambiato": _non_cambiato, "disegno": _disegno, "file": _dei_file, "mai nato": _mai_nato, "fallita": _fallita, "rifiutato": _si_e_lamentato, "senza conferma": _senza_conferma, "sito": _non_cercato, "quando": _quando, "scheda": _altra_scheda, "ce l'ha": _ce_l_ha, "a meta'": _a_meta, "pulsante": _pulsante, "numero": _numero, "prezzo": _prezzo, "taglia": _taglia, "non detto": _non_detto, "strumento": _strumento, "aperto": _aperto, "a persona": _a_persona, "due colonne": _due_colonne, "somma": _a_mente, "bastano": _bastano,
              "documento chiesto": _documento_chiesto, "mai cominciato": _mai_cominciato}   # per ultimo: gli altri sanno dire meglio che cosa manca


_ANCHE_SE_CHIEDE = ("resta com'era", "le caselle rimaste", "la fila B", "il telefono mai letto", "il totale rimasto", "dal modello", "scritto e detto", "fatto e negato", "le date sommate", "il file e la risposta", "non ho accesso", "da rifare", "l'ultima versione", "resta nel testo", "le somme", "la pagina che manca", "rimasti li'", "la data in fondo", "la data mai letta", "modulo a lui", "domanda aperta", "del computer", "impostazione", "quella giusta", "la sua riga", "in ordine", "era li'", "tutte", "cerca ancora", "da aprire", "due colonne", "la cifra accanto")


def manca(stato: dict, risposta) -> str:
    """Che cosa manca, detto a Jack, prima che risponda. "" = puo' rispondere."""
    if not stato.get("sul_pc") or stato.get("schermo_fermato") or stato.get("detto_no") or stato.get("modo") == "piano" or not isinstance(risposta, str):
        return ""
    detti, chiede = stato.setdefault("rimandato", []), azioni_pc.domanda_vera(risposta)
    if stato.get("gia_concluso"):
        from . import gia_concluso   # solo qui: quasi nessuna risposta ci arriva
        if gia_concluso.solo_un_si(estranei._richiesta(stato)):   # era gia' fatto: non c'e' niente che manca
            return ""
    for quale, controllo in _CONTROLLI.items():
        if chiede and quale not in _ANCHE_SE_CHIEDE:   # «Quale Marco?»: aspetta lui. «La bici 12 non c'e': vuoi cercarne un'altra?», con la bici 12 li' davanti, no
            continue
        if quale not in detti and len(detti) < MASSIMO and (nota := controllo(stato, risposta)):
            stato["ultimo_controllo"] = quale
            detti.append(quale)
            return _CONTROLLO + nota + " L'utente vede solo l'ultima risposta: rimettici anche quello che gli avevi gia' trovato."
    return ""


_UN_PIANO = re.compile(r"(?i)\bho (?:\w{1,12} ){1,3}?(?:il|un|questo) (?:piano|programma di lavoro|elenco (?:delle|di) modifiche)\b")   # «Ho creato un piano in due passi»: quello l'ha fatto

# «La variabile viene cancellata prima» dice com'e'; «ho scritto la lettera qui sotto» e' un testo in chat, e quello in Pianificazione si puo'
_SOLO_A_PAROLE = re.compile(r"(?i)\b(?:vien|veng|venga|venut)\w*\b|\bho (?:\w{1,10} )?(?:scritto|preparato|messo insieme|buttato giù)\b(?!.{0,120}\b(?:salvat|desktop|scrivania|cartella|nei documenti|nel foglio|nel file|sul computer|sul pc)\w*)|\bqui (?:sotto|sopra)\b")


def _racconta_nel_piano(stato: dict, risposta: str) -> str:
    from . import testo_in_chat   # solo qui
    frase = _racconta(stato, _UN_PIANO.sub("Ecco il piano", testo_in_chat.senza_il_testo(risposta)))
    return "" if _SOLO_A_PAROLE.search(frase) else frase


def per_ultimo(stato: dict, risposta) -> str:
    """Dopo tutti gli altri controlli, che sanno dire meglio che cosa manca: ha solo guardato, e racconta di aver cambiato qualcosa. Una volta sola."""
    detti = stato.setdefault("rimandato", [])
    if "solo guardato" in detti or not stato.get("sul_pc") or stato.get("schermo_fermato") or stato.get("detto_no") or not isinstance(risposta, str) or azioni_pc.domanda_vera(risposta):
        return ""
    if stato.get("modo") == "piano":   # «Fatto: ho cambiato la luce da 80 a 90», e in Pianificazione non si cambia niente (2/1/2027)
        if not (frase := _racconta_nel_piano(stato, risposta)):
            return ""
        detti.append("solo guardato")
        return (f"(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}», ma siete in Pianificazione e sul computer non e' cambiato niente. Non e' il momento di farlo: ridai la risposta intera dicendo che cosa cambieresti, "
                "voce per voce («da … a …»), e che si fa quando approva il piano. Di questo controllo non parlare.")
    if not (nota := _solo_guardato(stato, risposta)):
        return ""
    detti.append("solo guardato")
    return _CONTROLLO + nota + " L'utente vede solo l'ultima risposta: rimettici anche quello che gli avevi gia' trovato."


# «Di «Marco» ce ne sono due: per ora non ho toccato niente. Quale intendi?»: l'ha gia' detto lui, e sotto non serve «Attenzione: i file sono rimasti com'erano» (26/12/2026).
_L_HA_GIA_DETTO = re.compile(r"(?i)\bnon\s+ho\s+(?:ancora\s+)?(?:toccato|cambiato|modificato|spostato|scritto|salvato|fatto)\s+(?:ancora\s+)?(?:niente|nulla|nessun\w*)\b|\b(?:sono|è|e'|resta|restano)\s+(?:tutt\w\s+)?(?:ancora\s+)?(?:rimast\w\s+)?com['’]\s?er(?:a|ano)\b")


_TIPO_DAVANTI = re.compile(r"(?i)^(?:pulsante|link|voce di menu|voce di elenco|scheda|casella|scelta|icona|elemento): ")   # com'e' scritto nell'elenco per l'AI: all'utente si dice solo il nome


def la_verita(stato: dict, risposta: str) -> str:
    """Gliel'ha detto il controllo, e risponde come se niente fosse: la verita' si aggiunge in fondo."""
    detti = stato.get("rimandato") or ()
    if not isinstance(risposta, str) or stato.get("schermo_fermato"):
        return risposta
    from . import cerca_bene, cerco_ancora, classi_lette, come_lo_voleva, gia_scritta, lo_fa_jack, orari_letti, pagina_del_dato, prezzi_letti, programma_film, totale_dell_elenco   # solo qui: si appoggiano a tante altre
    risposta = lo_fa_jack.ha_detto_no(stato, gia_scritta.senza_chiusure(stato, risposta))
    risposta = totale_dell_elenco.corretta(stato, risposta)   # cinque prezzi al mese giusti, e il totale dell'anno fatto a mente (1/1/2027)
    risposta = cerco_ancora.dillo(stato, prezzi_letti.dillo(stato, come_lo_voleva.dillo(stato, risposta)))   # il telefono della farmacia di turno, a memoria; «arriva in tempo», e la consegna non l'ha letta nessuno; «si parte da 19 €», e nella pagina c'era 27 (29/12/2026)
    risposta = cerca_bene.dillo(stato, classi_lette.togli(stato, orari_letti.togli(stato, programma_film.aggiusta(stato, lo_fa_jack.ridai(stato, lo_fa_jack.in_chiaro(stato, lo_fa_jack.senza_ripetizioni(pagina_del_dato.dillo(stato, risposta), stato))), alla_fine=True))))   # gli orari dei film che nessuna pagina diceva (28/12/2026)
    if stato.get("sul_pc"):
        from . import non_ho_accesso, rimasta_vuota   # solo qui: si appoggiano a questo
        risposta = non_ho_accesso.verita(stato, risposta)
        from . import mai_cominciato
        if vera := mai_cominciato.solo_una_promessa(stato, risposta):
            return vera
        risposta = risposta if _a_mano(stato) else rimasta_vuota.dillo(stato, risposta)   # «per «Neonato» non ho trovato nessun file» (26/12/2026)
        risposta = dove_sta.dillo(stato, requisiti.dritta(stato, somme.corretta(stato, aggiunti_da_me.corretta(stato, risposta))), estranei.intera(stato))
        if stato.get("gia_concluso"):   # il modulo era gia' partito, e non gliel'ho fatto rimandare
            from . import gia_concluso
            risposta = gia_concluso.verita(stato, risposta)
        from . import dato_mai_detto, l_ho_fatto_io, rimasti_li, scritto_da_me
        from . import compleanni   # solo qui
        risposta = scritto_da_me.dillo(stato, dato_mai_detto.dillo(stato, rimasti_li.dillo(stato, compleanni.dillo(stato, l_ho_fatto_io.verita(stato, risposta)))))
        if stato.get("totale_storto"):   # che cosa non andava nel foglio, se non l'ha detto (1/1/2027)
            from . import totale_che_non_torna
            risposta = totale_che_non_torna.dillo(stato, risposta)
        if stato.get("appello"):   # «dimmi chi non me l'ha mandata», e ne diceva uno su tre (1/1/2027)
            from . import appello
            risposta = appello.aggiungi(stato, risposta)
        if stato.get("pagine_mancano"):   # «tutte e 9 le pagine», e la 6 non c'e' (1/1/2027)
            from . import pagine_in_ordine
            risposta = pagine_in_ordine.dillo(stato, risposta)
        risposta = tariffa_per_righe.dillo(stato, pezzi_per_prezzo.dillo(stato, risposta))
        if stato.get("nomi_veri"):   # «Greta Sorrentino 2A.docx», e il file si chiama «Sorrentino Greta 2A.docx» (26/12/2026)
            from . import nomi_veri
            risposta = nomi_veri.corretta(stato, risposta, estranei.intera(stato))
    if stato.get("sul_pc"):
        from . import domanda_aperta
        if vero := domanda_aperta.verita(stato, risposta):
            return risposta.rstrip() + "\n\n" + vero
    if stato.get("pagine_intatte"):   # «iscrizione completata», e il modulo e' ancora tutto vuoto (27/12/2026)
        from . import modulo_vuoto
        if vero := modulo_vuoto.verita(stato, risposta):
            return risposta.rstrip() + "\n\n" + vero
    if stato.get("moduli_spediti"):   # prenotato per cinque, e sono in quattro (26/12/2026)
        from . import quanti_nel_modulo   # solo qui: si appoggia a tante altre
        if vero := quanti_nel_modulo.verita(stato, risposta):
            return risposta.rstrip() + "\n\n" + vero
    from . import rimaste_fuori
    if "altre righe" in detti and stato.get("da_registrare"):   # «Tina Morelli: 2 tende» dice di piu' di «Tina Morelli»
        from . import da_riga_a_campi
        if vero := da_riga_a_campi.verita(stato, risposta, estranei.intera(stato)):
            return risposta.rstrip() + "\n\n" + vero
    if (stato.get(rimaste_fuori.CHIAVE) or stato.get("da_registrare")) and (vero := rimaste_fuori.verita(stato, risposta)):   # tre schede su cinque, e «le ho messe tutte»
        return risposta.rstrip() + "\n\n" + vero
    if ("solo guardato" in detti or stato.get("sul_pc") and stato.get("arrivate_vuote")) and (_racconta if stato.get("modo") != "piano" else _racconta_nel_piano)(stato, risposta):   # non ha cambiato niente: detto questo, il resto non serve
        return _senza_il_racconto(stato, risposta, "Attenzione: ho solo guardato. Sul computer non ho cambiato niente.") if stato.get("modo") != "piano" else risposta.rstrip() + "\n\nAttenzione: ho solo guardato. Sul computer non ho cambiato niente."
    if stato.get("file_per_riga"):
        from . import un_file_per_riga
        if vero := un_file_per_riga.verita(stato, risposta):
            return risposta.rstrip() + "\n\n" + vero
    if stato.get("mai_aperti"):
        from . import mai_aperti
        if vero := mai_aperti.verita(stato, risposta):
            return risposta.rstrip() + "\n\n" + vero
    if vero := due_colonne.verita(stato, estranei.chiesto_da_lui(stato), risposta, estranei.chiesto(stato)):
        return risposta.rstrip() + "\n\n" + vero
    if "somma" in detti and (vero := ore_contate.verita(stato, estranei.intera(stato), risposta)):
        return risposta.rstrip() + "\n\n" + vero
    if "somma" in detti and (vero := medie.verita(stato, estranei.chiesto(stato), risposta)):
        return risposta.rstrip() + "\n\n" + vero
    if "somma" in detti and somme.vuole(estranei.chiesto(stato)) and (vero := soldi_letti.verita(stato, risposta, estranei.intera(stato))):
        return risposta.rstrip() + "\n\n" + vero
    if "quella giusta" in detti:
        from . import la_sua_riga, quello_che_ha_gia
        if vero := quello_giusto.verita(stato, estranei.chiesto(stato), estranei.intera(stato)) or quello_che_ha_gia.verita(stato, la_sua_riga.parole(stato)):
            return risposta.rstrip() + "\n\n" + vero
    if "impostazione" in detti and not _racconta(stato, risposta) and not risposta.rstrip(" \n»”\")*_").endswith("?") and not _NON_L_HA_FATTO.search(risposta) and questo_computer.mai_toccata(stato, estranei.chiesto(stato)):
        return risposta.rstrip() + "\n\nAttenzione: sul computer non l'ho ancora cambiato, è rimasto com'era."
    if "del computer" in detti and (vero := questo_computer.verita(stato, risposta, estranei.chiesto(stato))):
        return risposta.rstrip() + "\n\n" + vero
    if "pulsante" in detti and (resta := stato.get("da_premere")) and not stato.get("mosso_dopo") and not lo_ammette.ammette(risposta, resta):
        return risposta.rstrip() + f"\n\nAttenzione: «{_TIPO_DAVANTI.sub('', str(resta))}» non l'ho premuto, quindi il lavoro non è completo."
    if "altre righe" in detti:
        from . import da_riga_a_campi
        if vero := da_riga_a_campi.verita(stato, risposta, estranei.intera(stato)):
            return risposta.rstrip() + "\n\n" + vero
    if "un giorno" in detti:
        from . import giorno_mai_messo
        if vero := giorno_mai_messo.verita(stato, risposta, estranei.intera(stato)):
            return risposta.rstrip() + "\n\n" + vero
    if "mai salvato" in detti:
        from . import mai_salvato
        if vero := mai_salvato.verita(stato, risposta, estranei.intera(stato)):
            return risposta.rstrip() + "\n\n" + vero
    if "ultimo clic" in detti:
        from . import ultimo_clic
        if vero := ultimo_clic.verita(stato, risposta, estranei.intera(stato)):
            return risposta.rstrip() + "\n\n" + vero
    if "disegno" in detti and _niente_disegno(stato, risposta):
        return risposta.rstrip() + "\n\nAttenzione: il disegno non è venuto, il foglio è rimasto vuoto."
    if "file" in detti and not _L_HA_GIA_DETTO.search(risposta) and _detto_dei_file(stato, risposta):
        return risposta.rstrip() + "\n\nAttenzione: i file non li ho toccati, sono rimasti com'erano."
    if "dove" in detti and (vero := _posto_sbagliato(stato, risposta)[1]):
        return risposta.rstrip() + f"\n\nAttenzione: quello che ho sistemato è in «{vero}»."
    if "mai nato" in detti and (nome := da_un_file.mai_nato(stato, risposta, estranei.chiesto(stato))):
        return risposta.rstrip() + f"\n\nAttenzione: «{nome}» non l'ho creato, sul computer non c'è."
    if "documento chiesto" in detti:
        from . import documento_chiesto
        if vero := documento_chiesto.verita(stato, risposta, estranei.chiesto(stato)):
            return risposta.rstrip() + "\n\n" + vero
    if "non cambiato" in detti and not _L_HA_GIA_DETTO.search(risposta) and _non_cambiato(stato, risposta):
        return risposta.rstrip() + "\n\nAttenzione: quello che avevi chiesto di fare coi file non è ancora fatto, sono rimasti com'erano."
    if "mai aperto" in detti and (q := da_un_file.quale(estranei.chiesto(stato))) and da_un_file.manca(stato, risposta, estranei.chiesto(stato)):
        return risposta.rstrip() + (f"\n\nAttenzione: «{q['nome']}» non l'ho aperto, quindi quello che ho scritto non viene da lì." if not da_un_file._aperto(stato, q)
                                    else "\n\nAttenzione: il file nuovo non l'ho ancora salvato.")
    if "rifiutato" in detti and (rifiuto := stato.get("rifiutato") or prima_la_riga.rimasto(stato)) and (_DICE_FATTO.search(risposta) or _DICE_CAMBIATO.search(risposta)):
        return risposta.rstrip() + f"\n\nAttenzione: non è stato salvato niente. Il programma ha risposto «{rifiuto[1]}»."
    if "senza conferma" in detti and (quale := stato.get("senza_conferma")) and not lo_ammette.ammette(risposta, quale) and not _NON_VISTA.search(risposta):
        return risposta.rstrip() + f"\n\nAttenzione: ho premuto «{quale}», ma una conferma non l'ho vista. Controlla che sia andato a buon fine."
    if "quando" in detti and not _FATTO_I_CONTI.search(risposta) and not _COL_TEMPO.search(risposta) and not _NON_C_E.search(risposta) and not _un_conto(stato, risposta) and (detto := quando_detto.mai_letto(stato, estranei.chiesto(stato), risposta)):
        return risposta.rstrip() + f"\n\nAttenzione: «{detto}» non l'ho visto scritto in quello che ho letto. Controlla che sia giusto."
    if "numero" in detti and (mai := _mai_visti(stato)) and not _NON_C_E.search(risposta):
        return risposta.rstrip() + f"\n\nAttenzione: il numero «{mai[0]}» non l'ho visto in quello che ho letto. Controlla che sia davvero quello che cercavi."
    if "in ordine" in detti and not _a_mano(stato):
        from . import in_ordine
        if vero := in_ordine.verita(stato, risposta):
            return risposta.rstrip() + "\n\n" + vero
    if "mai spostati" in detti:
        from . import mai_spostati
        if vero := mai_spostati.verita(stato, risposta, estranei.intera(stato), estranei.chiesto(stato)):
            risposta = risposta.rstrip() + "\n\n" + vero
            if not mai_spostati.per_scadenza(stato, estranei.intera(stato), estranei.chiesto(stato)):
                return risposta   # se no si va avanti: nel foglio puo' mancare anche una riga, e si dicono tutte e due (28/12/2026)
    if "mai scritti" in detti and al_posto_suo.mai_scritti(stato, risposta):
        return risposta.rstrip() + "\n\nAttenzione: questi dati non li ho ancora inseriti, li ho solo letti."
    if "spunte" in detti and (vero := spunte.verita(stato, risposta)):
        return risposta.rstrip() + "\n\n" + vero
    if "nessuno fuori" in detti:
        from . import nessuno_fuori
        if vero := nessuno_fuori.verita(stato, risposta, estranei.chiesto(stato)):
            return risposta.rstrip() + "\n\n" + vero
    if stato.get("appunti_fuori") and (vero := appunti_interi.verita(stato, risposta)):
        return risposta.rstrip() + "\n\n" + vero
    if stato.get("numerate"):
        from . import righe_numerate
        if vero := righe_numerate.verita(stato, risposta, estranei.intera(stato)):
            return risposta.rstrip() + "\n\n" + vero
    if stato.get("caselle_rimaste"):
        from . import una_casella_alla_volta
        if vero := una_casella_alla_volta.verita(stato, risposta, estranei.intera(stato)):
            return risposta.rstrip() + "\n\n" + vero
    if stato.get("righe_senza_posto") or stato.get("righe_di_troppo"):
        from . import una_riga_ognuno
        if vero := una_riga_ognuno.verita(stato, risposta):
            return risposta.rstrip() + "\n\n" + vero
    if stato.get("tolto_davvero"):
        from . import tolto_davvero
        if vero := tolto_davvero.verita(stato, risposta):
            return vero.removeprefix("Attenzione: ") if stato.get("tappe") and len(risposta) < 300 else risposta.rstrip() + "\n\n" + vero   # una tappa e' una riga sola: resta quella vera
    if "mai cominciato" in detti or "il passo dopo" in detti:
        from . import mai_cominciato
        if vero := mai_cominciato.verita(stato, risposta):
            return _senza_il_racconto(stato, risposta, vero)
    if "nomi veri" in detti:
        from . import nomi_veri
        if vero := nomi_veri.verita(stato, risposta, estranei.intera(stato)):
            return risposta.rstrip() + "\n\n" + vero
    if (stato.get("programma") or {}).get("da_solo"):
        from . import con_un_programma
        if vero := con_un_programma.verita(stato, risposta):
            return risposta.rstrip() + "\n\n" + vero
    return risposta
