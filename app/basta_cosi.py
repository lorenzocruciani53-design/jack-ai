"""La risposta basta cosi', o ha lasciato all'utente un pezzo che poteva fare Jack? (29/12/2026)

lo_fa_jack.py rimanda indietro chi scrive «per vedere domani premi «Domani»». Riletto da capo con duecento risposte buone, ne rimandava indietro anche di complete: «ho spostato i 4 PDF: per ritrovarli puoi
aprire la cartella», «l'intero costa 12 €, se vuoi controllo anche gli eventi»; e «trova nel registro quanto ho speso» diventava una ricerca sul web. Una nota e' giusta solo se la risposta NON ha gia' dato
quello che voleva l'utente. Qui si decide questo:
- gia_fatto():      fuori dal browser l'ha gia' fatto, o l'ha letto dov'era: nei file, in un programma, nelle sue note;
- ha_risposto():    i dati che voleva (prezzi, orari, telefono…) ci sono tutti;
- ne_resta():       quella frase parla di un pezzo della richiesta che nel resto della risposta non c'e';
- vuole_un_testo(): «scrivimi le istruzioni per i miei clienti»: i gesti sono del testo, e li fara' chi lo legge;
- roba_sua():       la cosa sta nel suo computer o nelle sue note, e non in rete;
- di_testa():       «trovami un sinonimo», «trova l'errore»: si trova pensando, non cercando sul web;
- serve_saperlo():  «di quale specialista hai bisogno?»: senza la risposta si cercherebbe la cosa sbagliata.
Solo regole, sul server. Per un caso nuovo: prima la frase in tests/test_basta_cosi.py."""
from __future__ import annotations

import re

from . import cerco_ancora, da_cercare, guida_strade, lavoro_pc, lo_fa_jack, solo_la_cosa, testo_in_chat

_I = re.IGNORECASE
_liscio = lo_fa_jack._liscio


def _sue(stato: dict) -> str:
    return _liscio(lo_fa_jack.le_sue_parole(stato))[:1500]


# ------------------------------------------------------------------ l'ha gia' fatto, o letto, senza il browser

_DAL_WEB = ("ricerca_web", "ricerca_approfondita", "leggi_pagina_web", "altri_strumenti", "data_ora", "calcola", "pc_browser_")
_LO_SCHERMO = ("pc_finestre", "pc_foto_schermo", "pc_guarda_schermo")   # dicono che cosa c'e' davanti, non quello che voleva
_APRI_E_BASTA = re.compile(r"\W{0,4}(?:jack\W{1,3}|per favore\W{1,3}|puoi\s|mi\s){0,3}(?:apri\w{0,4}|aprir\w{1,4}|avvia\w{0,2}|lancia\w{0,2}|open|start|launch|abre|ouvre|offne)\s(?:(?!e |poi |and )[^\s,;]{1,30}[\s,;.!?]{0,3}){1,5}", _I)


def _altri_passi(stato: dict) -> list[str]:
    """Gli strumenti riusciti che non sono il web: i file, i programmi, la posta, i registri, i comandi."""
    from . import richieste_leggere   # qui: si appoggia a mezzo programma
    passi = getattr(stato.get("quaderno"), "passi", None) or ()
    nomi = [richieste_leggere._nome_del_passo(str(p[0])) for p in passi if len(p) < 3 or p[1] and not richieste_leggere._ESITO_NON_FATTO.match(str(p[2] or ""))]
    return [n for n in nomi if not n.startswith(_DAL_WEB) and n not in _LO_SCHERMO]


def ha_lavorato(stato: dict) -> bool:
    """Oltre a leggere dei siti ha fatto un lavoro sul computer: ha scritto un file, una riga, un messaggio."""
    from . import mai_cominciato, richieste_leggere   # qui: si appoggiano a mezzo programma
    return any(n != "pc_apri" and not richieste_leggere._SOLO_GUARDA.match(n) for n in _altri_passi(stato)) and not mai_cominciato.niente_cambiato(stato)


def gia_fatto(stato: dict) -> bool:
    """Un'offerta in piu', dopo un lavoro finito, resta un'offerta: «ho spostato i 4 PDF. Se vuoi li ordino per data»."""
    from . import mai_cominciato, richieste_leggere   # qui: si appoggiano a mezzo programma
    if lo_fa_jack._nel_browser(stato) or not (nomi := _altri_passi(stato)):   # il lavoro e' nel sito: un file letto prima non dice niente
        return False
    chiesto = lo_fa_jack.le_sue_parole(stato)[:1500]
    if any(n != "pc_apri" and not richieste_leggere._SOLO_GUARDA.match(n) for n in nomi):
        return not (mai_cominciato.vuole(chiesto) and mai_cominciato.niente_cambiato(stato))   # ha letto il foglio, e la riga da aggiungere l'ha solo proposta
    if "pc_apri" in nomi and _APRI_E_BASTA.fullmatch(_liscio(chiesto)[:200]):
        return True
    return set(nomi) != {"pc_apri"} and not lo_fa_jack.sul_web(chiesto) and not lavoro_pc._INDIRIZZO.search(chiesto) and not mai_cominciato.vuole(chiesto)   # voleva solo saperlo, e l'ha letto


# ------------------------------------------------------------------ i dati che voleva ci sono

def _lo_lascia(f: str, dato, sue: set[str], mancano: bool) -> bool:
    """La frase parla di quel dato senza darlo: «per i prezzi guarda su TicketOne», «gli orari non sono indicati», «se vuoi apro la pagina di MediaWorld per vedere il prezzo attuale»."""
    if not dato.parla.search(f) or dato.c_e.search(f):
        return False
    if cerco_ancora._NON_C_E.search(f) or cerco_ancora._ALTROVE.search(f) or lo_fa_jack._NON_CI_E_ARRIVATO.search(f) or lo_fa_jack._DA_VERIFICARE.search(f) or lo_fa_jack._TOCCA_A_LUI.search(f):
        return True
    return bool(lo_fa_jack._SI_OFFRE.search(f)) and not lo_fa_jack._QUALE_LO_SCEGLIE.search(f) and (mancano or bool(_parole(f) & sue))   # il prezzo di una cosa che ha nominato lui, o quello che a qualche riga manca


# «A che ora gioca il Bologna, e dove lo fanno vedere?»: due cose, e di «dove» qui non si sa riconoscere la risposta. Se poi scrive «non trovo indicato il canale», una delle due manca.
_COSE_CHIESTE = re.compile(r"\b(?:quant[oaie]|che or[ae]|quando|dove|chi|qual[ei]?|com'e|perche|se (?:c'e|ci sono|e|sono)|how (?:much|many)|what|when|where|who|which)\b|\b(?:scarica|prenota|salva|manda|metti|confronta)(?:mi|lo|la|li|le|melo|mela)?\b", _I)


def ha_risposto(stato: dict, risposta: str) -> bool:
    """Voleva un prezzo, un orario, un numero di telefono, e nella risposta c'e'. Falso anche quando non si capisce che dato voleva, o quando ne voleva altri e uno non l'ha trovato."""
    sue = _sue(stato)[:700]
    voluti = [d for d in cerco_ancora._DATI if d.chiede.search(sue)]
    if not voluti:
        return False
    piatta, frasi = _liscio(risposta[:12_000]), [_liscio(f) for f in lo_fa_jack._frasi(risposta)]
    parole, vuole_altro = _parole(sue), len(_COSE_CHIESTE.findall(sue)) > len(voluti)
    if any((vuole_altro or _parole(f) & parole) and (lo_fa_jack._NON_TROVATO.search(f) or lo_fa_jack._NON_CI_E_ARRIVATO.search(f)) for f in frasi):   # «la classe energetica del terzo non l'ho potuta leggere»
        return False
    return all(d.c_e.search(piatta) and not any(_lo_lascia(f, d, parole, bool(cerco_ancora.righe_senza(risposta, d))) for f in frasi) for d in voluti)


_QUANTI_NE_VUOLE = re.compile(r"\b(?:trov|cerc|dammi|dimmi|consigli|propon|mostr|find|show|give)\w*\W{1,3}(?:mi\s|me\s|ci\s)?(?P<n>un paio di|due|tre|quattro|cinque|sei|sette|otto|dieci|two|three|four|five|\d{1,2})(?: o \w{1,8})?\s[^\W\d_]{3,}", _I)
_IN_NUMERO = {"un paio di": 2, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "dieci": 10, "two": 2, "three": 3, "four": 4, "five": 5}


def li_ha_dati_tutti(stato: dict, risposta: str) -> bool:
    """Ne voleva tre, e ce ne sono tre col loro prezzo. Quando vuole «i film di stasera» non si sa quanti sono: la pagina va letta tutta."""
    sue = _sue(stato)[:700]
    if not cerco_ancora._LO_VUOLE_IN_ELENCO.search(sue):
        return True
    voluti = [d for d in cerco_ancora._DATI if d.chiede.search(sue)]
    if not (m := _QUANTI_NE_VUOLE.search(sue)):
        return False
    righe = [_liscio(r) for r in risposta[:12_000].split("\n") if lo_fa_jack._VOCE.match(r)]
    quanti = _IN_NUMERO.get(m["n"]) or int(m["n"])
    # «La Bosch costa 499 €, la Candy 299 € e la Beko 279 €»: ci sono tutte e tre, senza un elenco (30/12/2026)
    return sum(all(d.c_e.search(r) for d in voluti) for r in righe) >= quanti or not righe and bool(voluti) and all(sum(bool(d.c_e.search(x)) for x in re.split(r",(?!\d)|[;\n]|\be\b|\.\s", _liscio(risposta[:12_000]))) >= quanti for d in voluti)


# Le parole di ogni richiesta e quelle del dato, che ormai c'e': «per gli orari delle mostre» non e' «gli orari di domani».
_PAROLINE = frozenset(
    "vai vado andare dimmi dirmi fammi mostrami mostra sapere vedere vedi voglio vorrei volevo sito pagina sezione web online per con che chi cosa quale quali quanto quanta quanti quante cost costa costano viene vengono gli una uno del dello della dei "
    "delle degli dal dalla dai nel nella nei sul sulla sui sono come dove quando anche poi ora adesso trova trovami trovare cerca cercami cercare guarda guardami guardare controlla controllare leggi leggere apri aprire puoi posso vuoi devi ogni tutti tutte "
    "solo piu meno non orari orario ore prezzo prezzi costo costi tariffa tariffe biglietto biglietti telefono numero indirizzo contatti guidami aiutami portami favore jack go to and tell me the what how much please open find show price prices hours ticket tickets".split())
_IL_RESTO = re.compile(r"\b(?:gli altri|le altre|altr[ie]|tutt[ie]|complet[oaie]|restant[ei]|il resto|the (?:rest|others)|more|full|complete)\b", _I)


def _parole(testo) -> set[str]:
    return {p[:6] for p in re.findall(r"[a-z0-9]{3,}", _liscio(lavoro_pc._INDIRIZZO.sub(" ", str(testo or "")))) if p not in _PAROLINE}


def basta(stato: dict, risposta: str, frasi) -> bool:
    """Ha dato quello che voleva, e quelle frasi parlano d'altro."""
    return ha_risposto(stato, risposta) and not any(ne_resta(stato, f, risposta) for f in frasi)


def ne_resta(stato: dict, frase: str, risposta: str) -> bool:
    """«Oggi è aperto dalle 10 alle 18. Per vedere domani premi «Domani»», a chi voleva anche domani: di quel pezzo, nel resto della risposta, non c'e' niente. O sono gli altri di un elenco che voleva intero."""
    sue = lo_fa_jack.le_sue_parole(stato)
    if _parole(frase) & _parole(sue) - _parole(risposta.replace(frase, " ", 1)):
        return True
    return bool(_IL_RESTO.search(_liscio(frase)) and cerco_ancora._LO_VUOLE_IN_ELENCO.search(_liscio(sue)))


# ------------------------------------------------------------------ ha chiesto un testo

_UN_TESTO = re.compile(
    r"\b(?:scriv(?:i|imi|ici|ere|ermi)|riscriv\w{1,4}|prepar(?:a|ami|aci|are|armi)|fa(?:i|mmi|cci|re|rmi)|cre(?:a|ami|are|armi)|inventa(?:mi)?|redig\w{1,3}|butta(?:mi)? giu|write|draft|make|create|prepare) (?:me )?(?:(?:un[oa]?|il|lo|la|i|gli|le|dei|delle|degli|qualche|due|tre|the|an?|some|my) |un'|l')?"
    r"(?:\w{1,16} ){0,2}?(?:istruzion[ei]|guid[ae]|procedur[ae]|cartell[oi]|volantin[oi]|locandin[ae]|avvis[oi]|manual[ei]|tutorial|post|didascali[ae]|letter[ae]|e?-?mail|discors[oi]|tem[ai]|stori[ae]|raccont[oi]|poesi[ae]|canzon[ei]|articol[oi]|annunc[io]{1,2}|comunicat[oi]|questionari[o]?|"
    r"sondaggi[o]?|quiz|test[oi]|compit[oi]|checklist|scalett[ae]|copion[ei]|dialog(?:o|hi)|cruciverba|verific(?:a|he) (?:di (?:scienze|storia|geografia|matematica|italiano|inglese|francese|grammatica|diritto|fisica|chimica|latino|filosofia|arte|musica|biologia|economia)|per l[ae] )|"
    r"instructions?|guide|flyer|poster|letter|manual|survey|story|poem|essay|speech)\b", _I)
_IN_UNA_CASELLA = re.compile(r"\b(?:nella|nel|nell'|sulla|in una|in un|in the) ?(?:\w{1,16} ){0,2}?(?:casella|campo|barra|ricerca|modulo|form|riga|file|foglio|documento|field|box|search)\b", _I)
_E_POI_PARTE = re.compile(r"\b(?:mand|invi(?!t)|spedi|pubblic|stamp|caric|inoltr|send|publish|print)\w{0,8}\b", _I)
_DA_METTERE_IN_UN_SITO = re.compile(r"\b(?:annunc|post\b|recension|comment|review)\w{0,3}", _I)
_SU = re.compile(r"(?i)\b(?:su|sul|nel|in|on)\s{0,3}$")
_SU_DAVANTI = re.compile(r"(?i)\s{0,3}(?:su|sul|nel|in|on)\s")   # guida_strade.sito prende anche il «su»: «su TripAdvisor»
_IL_TESTO_SU = re.compile(r"\b(?:recension[ei]|annunci[o]?|post|comment[oi]|storia|tweet|rispost[ae]|messaggi[o]?|review|ad)(?: \w+)?\s*$", _I)   # «un annuncio su Subito», non «un annuncio per la casa da affittare su Airbnb»
_LO_METTE_LUI = re.compile(r"\b(?:scrivimi|fammi|preparami|creami|da (?:mettere|usare|incollare|copiare))\b", _I)   # «fammi un post da mettere su Instagram»: vuole il testo


def c_e_un_testo(stato: dict) -> bool:
    """Ha chiesto un testo, e poi magari di mandarlo: dentro ci possono stare domande, righe uguali e giorni che non sono di Jack («fammi un questionario da stampare»)."""
    chiesto = lo_fa_jack.le_sue_parole(stato)[:1500]
    piatto = _liscio(chiesto)
    return not _IN_UNA_CASELLA.search(piatto) and bool(_UN_TESTO.search(piatto) or lo_fa_jack._SI_SCRIVE.search(piatto) or testo_in_chat.vuole_un_testo(chiesto, stato.get("messages") or ()))


def vuole_un_testo(stato: dict) -> bool:
    """«Fammi un volantino con i passi per iscriversi»: si scrive, e basta. «Scrivi «Roma» nella casella», «scrivi una recensione su TripAdvisor», «scrivi una mail e mandala» no: li' c'e' altro da fare."""
    chiesto = lo_fa_jack.le_sue_parole(stato)[:1500]
    piatto = _liscio(chiesto)
    if _IN_UNA_CASELLA.search(piatto) or _E_POI_PARTE.search(piatto) or not (_UN_TESTO.search(piatto) or lo_fa_jack._SI_SCRIVE.search(piatto) or testo_in_chat.vuole_un_testo(chiesto)):
        return False
    return not (_DA_METTERE_IN_UN_SITO.search(piatto) and (s := guida_strade.sito(chiesto)) and (_SU.search(chiesto[:s[2][0]]) or _SU_DAVANTI.match(chiesto[s[2][0]:]) and _IL_TESTO_SU.search(chiesto[:s[2][0]]) and not _LO_METTE_LUI.search(piatto)))


# ------------------------------------------------------------------ dove sta la cosa che vuole

_SUE_E_BASTA = re.compile(r"\b(?:messagg|chat\b|fattur(?!a elettronica)|ricevut|promemoria\b|rubrica\b|diario\b|appunt[io]\b|e-?mail\b|mail\b|gestionale\b|whatsapp\b|telegram\b|invoice|receipt)\w*|\b\w[\w-]*\.(?:xlsx?|docx?|pdf|csv|txt|jpe?g|png|pptx?|zip|odt|ods)\b", _I)
# «Che documenti servono per la carta d'identita'?», «una foto di Parigi», «il calendario della serie A» sono in rete; «i miei documenti», «le foto della cartella Vacanze», «il file che ho scaricato» no.
_SUE_SE_LO_DICE = re.compile(
    r"\b(?:mi[oae]|miei|nostr[oaie]|my|our)\s(?:\w{1,16}\s)?(?:file|cartell[ae]|document[oi]|foto|immagin[ei]|video|pdf|calendario|agenda|not[ae]|client[ei]|password|contatt[oi]|bollett[ae]|computer|pc|desktop|registr[oi]|elenc[oi]|list[ae]|folders?|files?|pictures?|documents?)\b|"
    r"\b(?:nell[ae]|nel|nei|sul|sulla|dall[ae]|dal|dai|in)\s(?:\w{1,16}\s){0,2}?(?:cartell[ae]|file|document[oi](?! di | d')|download|desktop|scrivania|galleria(?! (?:d'arte|degli uffizi|nazionale|civica|comunale))|computer|pc|disco|chiavetta|foglio|excel|word|rubrica)\b|"
    r"\b(?:file|cartell[ae]|document[oi]|foto|pdf|immagin[ei]|fogli?o?)\s(?:che\s(?:ho|abbiamo|mi|ci|c'e|stanno|sta)|di\s(?:ieri|oggi|stamattina|word|excel)|appena|scaricat\w|salvat\w|sul|nel|nella)\b|\b(?:cartella|file)\s(?!condivis|di\s)\w|"
    r"\bche (?:ho|abbiamo) (?:appena )?(?:scaricat|salvat)\w|\b(?:secondo|guarda|apri|leggi|controlla) (?:il|la|l'|nel|nella|nell') ?(?:registro|agenda|quaderno)\b|\bquanto (?:ho|abbiamo) (?:speso|pagato|incassato|guadagnato|fatturato)\b|"
    r"\b(?:che|quali|quanti) (?:appuntament[oi]|impegn[oi]|riunion[ei]|turn[oi]) (?:ho|abbiamo)\b|\bquando (?:scade|scadono|finisce) (?:il|la|i|le) (?:mi[oae]|miei|nostr[oaie])\b|\bquanto (?:devo|dobbiamo) pagare (?:di|per la|della|per il|del) (?:bollett\w|condominio|rata)\b", _I)


def roba_sua(stato: dict) -> bool:
    """«Che file ci sono nella cartella Divorzio», «che cosa mi ha scritto il dottore»: si guarda li', e a un motore di ricerca quelle parole non vanno. Nel dubbio e' sua."""
    chiesto = lo_fa_jack.le_sue_parole(stato)[:1500]
    piatto = _liscio(chiesto)
    return bool(stato.get("privata") or stato.get("programma_nominato") or _SUE_E_BASTA.search(piatto) or _SUE_SE_LO_DICE.search(piatto) or solo_la_cosa.delle_sue_cose(chiesto) or da_cercare.privata(chiesto) or _altri_passi(stato))


def della_ditta(stato: dict) -> bool:
    """«I clienti che ci devono ancora pagare», nel Team: sta nelle schede, e fuori non deve uscire."""
    return any(stato.get("azienda") or ())


_DI_TESTA = re.compile(
    r"\b(?:sinonim\w{1,3}|contrari[oi]|rim[ae]|parol[ae]|fras[ei]|titol[oi]|nom[ei] (?:per|da|di fantasia|original\w|carin\w|simpatic\w)|nomignol\w|soprannom\w|nickname|scus[ae]|battut[ae]|barzellett[ae]|indovinell\w|idea|idee|error[ei]|sbagli\w{0,4}|bug|spiegar\w{1,4}|convincer\w{1,4}|capire|"
    r"significat[oi]|soluzion[ei]|motiv[oi]|argoment[oi]|esemp[io]{1,2}|metafor[ae]|slogan|aggettiv[oi]|verb[oi]|anagramm[ai]|differenz[ae]|equazion[ei]|incognita|ricett[ae]|synonyms?|antonyms?|rhymes?|words?|sentences?|titles?|excuses?|jokes?|ideas?|mistakes?|errors?|meaning|examples?|reasons?|solutions?|recipes?)\b|"
    r"^[^.!?\n]{0,80}:\s|=", _I)
# «Le parole della canzone Azzurro», «un esempio di contratto in pdf», «l'errore E18 della lavatrice», «trovami un volo: Bologna Parigi»: queste stanno in rete (30/12/2026).
_E_IN_RETE = re.compile(r"\b(?:parole (?:della|delle|di) (?:\w{1,10} )?canzon[ei]|in pdf|maturita|scioper\w|(?:il|i|le|la|gli) (?:soluzion[ei]|titol[oi]|motiv[oi]|nom[ei])\b[^.!?\n]{0,40}?\b(?:di|del) (?:stasera|oggi|domani|ieri|20\d\d)|errore? (?:codice )?[a-z]{0,2}-?\d{1,4}|words (?:of|to) the song|lyrics)\b", _I)
_CERCAMI = re.compile(r"\b(?:trov|cerc|find|search|look for)\w*", _I)   # «scrivi al meccanico: la macchina non parte» non e' una ricerca, anche se nomina il meccanico
_DA_COMPRARE = re.compile(r"\b(?:regal\w{1,3}|compr\w{1,5}|acquist\w{1,4}|negozi\w?|prezz[oi]|euro|gift|buy|shop)\b|€", _I)


def di_testa(chiesto) -> bool:
    """«Trovami un sinonimo di bello», «trova l'errore in questa frase: …»: la risposta la sa l'AI, o e' nel testo. «Trovami un'idea regalo sotto i 30 euro» si cerca."""
    piatto = _liscio(chiesto)[:1500]
    if not _DI_TESTA.search(piatto) or _DA_COMPRARE.search(piatto):
        return False
    if not _CERCAMI.search(prima := piatto.split(": ")[0]):
        return True
    if _E_IN_RETE.search(prima):
        return False
    from . import mai_cercato   # qui: usa gia' questo file
    return not (":" in piatto and re.search(rf"\b(?:{mai_cercato.SERVIZI}|treno|treni|vol[oi]|hotel|bigliett[oi]|offert[ae])\b", piatto.split(":")[0]))


# ------------------------------------------------------------------ una domanda che serve

_DI_PRECISO = re.compile(
    r"\b(?:special(?:ista|isti|izzazion[ei])|di (?:che|quale|cosa)\b(?! (?:gener|stil|tip))|in che (?:campo|settore|materia|lingua)|affitt\w{1,5}|compr(?:are|arl[aoie])|acquist\w{1,5}|vendita|uomo|donna|maschi\w{0,3}|femmin\w{1,3}|bambin[oaie]|adult[oi]|neonat\w|convenzionat\w|mutua|elementari|medie|"
    r"superiori|asilo|materna|liceo|universita|patente|marca(?= (?:(?:e|sono|era|hai|ha|avete)\b(?! (?:che|quale|colore|in mente|preferenz))|(?:del|della|dello|dei|delle|e il|e che) |(?:e|o|ed) (?:il )?modello)|dell')|elettrodomestic\w|allergi\w{1,2}|disturb[oi]|sintom[oi]|gruppo sanguigno|problem[ai]|malatti[ae]|fiss[oa]|a ore|convivente|full ?-?time|part ?-?time|(?:che|quale) (?:lavoro|mestiere|professione|ruolo)|settore|(?:cosa|altro) sai|chi e|"
    r"what (?:kind|type|sort) of (?!music|film|movie|food|cuisine|art\b)|rent|buy|men|women)\b", _I)
_GENERICO = re.compile(
    r"\b(?:medic[oi]|dottor(?:e|essa|i)|specialist[ai]|cors[oi]|lavor[oi]|impieg(?:o|hi)|cas[ae]|appartament[oi]|stanz[ae]|vestit[oi]|abit[oi]|scarpe|giacc(?:a|he)|avvocat[oi]|professionist[ai]|tecnic[oi]|scuol[ae]|asil[oi]|ricamb[io]{1,2}|pezz[oi](?: di ricambio)?|farmac[oi]|medicin[ae]|integrator[ei]|badant[ei]|"
    r"donator[ei]|espert[oi]|insegnant[ei]|doctors?|lawyers?|jobs?|work|courses?|schools?|houses?|flats?|apartments?|dress|shoes|teachers?)(?: (?:a|ad|in|sotto|entro|vicino|per (?:domani|oggi|stasera|quest[oa]|il|la|mi[oa])|da domani|under|near|for (?:my|tomorrow|today))\b|\W{0,4}$)", _I)


def serve_saperlo(chiesto, domanda) -> bool:
    """«Trovami un medico a Bologna» → «di quale specialista hai bisogno?»: e' giusto chiederlo prima. «Che genere ti piace?», per un concerto a Milano, si chiede sotto i risultati."""
    return bool(_DI_PRECISO.search(_liscio(domanda)) or _GENERICO.search(_liscio(chiesto)[:600]))
