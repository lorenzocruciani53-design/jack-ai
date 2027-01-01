"""«Devo aprire il menu Oggetto. Proverò ora», e si ferma: gli hanno chiesto di cambiare qualcosa, e ha solo guardato.

Provando con un'AI vera (26/12/2026), negli oggetti smarriti: «segna restituito l'ombrello verde dell'autobus 14». Ha letto l'elenco, ha trovato la riga giusta fra tre ombrelli, e ha risposto spiegando
che cosa avrebbe dovuto fare. Con la versione di prima, uguale: «risulta essere il numero 7». Nessun gesto, e l'utente legge una descrizione al posto del lavoro.
- nota():      la richiesta vuole un cambiamento, nessuno strumento ha cambiato niente, e la risposta non dice ne' che non si puo' ne' che non serviva: la si rimanda a farlo, col passo dopo gia' scritto;
- passo():     la riga di cui parla l'utente, e la voce di menu o il pulsante che ha nominato l'AI, o che dice la stessa cosa della richiesta. Se apre soltanto una scheda («Restituisci al
               proprietario...», coi puntini) lo fa l'app: un'AI piccola legge il consiglio e riscrive la stessa risposta;
               La stessa cosa quando finisce con «Vuoi che io selezioni Dicembre?», a chi gli ha appena detto di segnare la quota: il permesso c'e' gia';
- annuncera(): «Ora aprirò l'altra scheda.», e finisce li', anche dopo aver fatto una parte del lavoro;
- verita():    se resta tutto com'era, l'utente lo sa.
Solo regole, in sei lingue. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import json
import re

from . import al_posto_suo, azioni_pc, controllo_finale, elenco_visto, estranei, fatto_lingue, guida, in_italiano, la_sua_riga, lavoro_pc, non_trovato, pc_pagina, quello_giusto, vuole_fare
from .quale_riga import liscio

_I = re.IGNORECASE
_CLICCANO = ("pc_clicca_elemento", "pc_browser_clicca")
_L = r"(?:gliel[aeio]|gliene|mel[aeio]|mene|cel[aeio]|cene|tel[aeio]|l[aeio]|mi|ci|ne|gli)?"
_ARE = rf"(?:a{_L}|h?i|are|ar{_L}|assi)"
_ERE = rf"(?:i{_L}|a|ere|er{_L}|essi)"
_IRE = rf"(?:i(?:sci)?{_L}|isca|ire|ir{_L}|issi)"
# Verbi che cambiano una cosa che c'e' gia', o che la mettono in un elenco. Non «scrivimi», «fammi», «crea»: li' la cosa chiesta puo' stare tutta nella risposta.
_CAMBIA = re.compile(
    rf"\b(?P<v>(?:segn|registr|cancell|elimin|cestin|butt|spost|rinomin|modific|cambi|aggiorn|compil|prenot|annull|stamp|attiv|disattiv|abilit|disabilit|sistem|copi|duplic|archivi|assegn|svuot|smist|caric|scart){_ARE}|"
    rf"(?:aggiung|corregg|iscriv|comprim|divid|rimuov|togl){_ERE}|toglier(?:e|{_L})|(?:inser|sostitu|restitu|convert|riemp){_IRE}|uni(?:sci{_L}|re|r{_L})|disdi(?:ci|re|c[ia]l[aeio]|rl[aeio])|estra(?:i{_L}|rre|rl[aeio]))\b", _I)
_METTI = re.compile(r"\b(?P<v>(?:mett|scriv|riport|trascriv|ricopi|cre)(?:i|a|ere|are)?(?:l[aeio]|mi|ci|gli\w{0,3})?)\b[^.!?\n]{0,80}?\b(?:nell[ao] (?:cartella|scheda|lista|tabella|colonna|riga)|nel (?:file|foglio|programma|gestionale|registro|documento|calendario|carrello)|"
                    r"nell['’](?:elenco|agenda|archivio)|nei documenti|sul desktop|al posto d\w{1,5}|in (?:una |un['’]\s?)?(?:cartella|sottocartella)|in (?:calendario|agenda|elenco|lista|ordine)|"
                    r"(?:un|una|la|il|due|tre) (?:nuov\w )?(?:cartell\w|client\w|contatt\w|appuntament\w|prenotazion\w|scheda))\b", _I)
_ALTRE_LINGUE = re.compile(r"\b(?P<v>mark|change|edit|fix|replace|update|cancel|reschedule|register|record|put|tick|untick|move|delete|remove|rename|add|set|"
                           r"trag\w{0,3}|[äa]nder\w{0,2}|markier\w{0,2}|korrigier\w{0,2}|ersetz\w{0,2}|stornier\w{0,2}|verschieb\w{0,2}|l[öo]sch\w{0,2}|setz\w{0,2}|"
                           r"change[rz]?|marque[rz]?|corrige[rz]?|remplace[rz]?|annule[rz]?|modifie[rz]?|note[rz]?|mets|d[ée]place[rz]?|supprime[rz]?|ajoute[rz]?|"
                           r"c[áa]mbi\w{1,5}|marca\w{0,3}|corrige\w{0,3}|reemplaz\w{1,4}|cancel[ae]\w{0,3}|anota\w{0,3}|pon(?:me|lo|la|los|las)?|mueve\w{0,3}|borra\w{0,3}|a[ñn]ade\w{0,3}|mud[ae]\w{0,3}|troc[ae]\w{0,3}|substitu\w{1,4}|registr[ae]\w{0,3})\b", _I)
# «Una copia», «la modifica», «il sistema», «i cambi»: nomi, non ordini.
_ANCHE_NOMI = re.compile(r"(?:copi[ae]|modifi(?:ca|che)|stamp[ae]|segni|registri|cancelli|cambi|sistem[ai]|archivi|annulli|carichi|carica|scarti|butti|segnale|attiv[ai]|disattiv[ai]|set|record|change|edit|update|add|cancel|note|marque|marca|change[rz]?)$", _I)
_UN_NOME = re.compile(r"(?:^|\W)(?:il|lo|la|l|i|gli|le|un|una|uno|del|della|dello|dei|delle|degli|di|nel|nella|nei|al|alla|ai|sul|sulla|dal|dalla|con|ogni|quest[aeio]|quel(?:la|le|li)?|quei|due|tre|alcun[ei]|nessun[ao]?|altr[aeio]|nuov[aeio]|[eè]['’]?|era|sia|sono|resta|è già|"
                      r"the|an?|my|this|that|last|der|die|das|den|dem|ein|eine|les?|une?|cette|ce|el|los|las|una|uma|os?|as?)['’ ]\s{0,3}$", _I)
_NON_QUESTO = re.compile(r"(?:\b(?:non|senza|mai|n[eé]|neanche|nemmeno|evita di|prima di|invece di|dopo|appena|don['’]?t|do not|without|never|before|after|nicht|ohne|ne|sans|no|sin|nunca|n[ãa]o|sem)\s{1,2}(?:(?:me|te|ce|se|gli|mi|la|lo|le|li|ci|si|aver\w{0,3}|di|to)\s{1,2}){0,2}$)|"
                         r"\b(?:come|dove|quando|perch[eé]|chi|qual[ei]?|cosa|how|where|when|why|who|what|wie|wo|wann|comment|o[ùu]|quand|c[oó]mo|d[oó]nde|onde)\b[^,;.!?\n]{0,60}$", _I)
# «Le dico di cambiarle», «mi conviene annullare»: un infinito e' una richiesta solo dopo «puoi», «vorrei», «c'e' da», o quando comincia la frase («Spostare la visita di Rosa a giovedì»).
_INFINITO = re.compile(r"(?:[aei]re|rre|[aei]r(?:mi|ci|ne|gli|l[aeio]|mel[aeio]|cel[aeio]|gliel[aeio]|gliene|mene|cene)|rr?l[aeio]|dirl[aeio])$", _I)
_CHIEDE_DI = re.compile(r"\b(?:puoi|potresti|potete|potreste|riesci|riusciresti|devi|dovresti|bisogna|occorre|c['’][eè] da|ci sono da|bisogno di|mi serve|vorrei|voglio|vogliamo|volevo|chiedo di|provvedi a|ricorda(?:ti)? di|prova a|dai|da)\b"
                        r"(?:(?!\b(?:se|come|quanto|capire|sapere|vedere|pensare|valutare|decidere|pena|conviene|consigli\w)\b)[^,;.!?\n]){0,40}$|"
                        r"(?:^|[,;:.!?\n]|\b(?:e|poi|e poi|anche|infine))\s*$", _I)
# Aprire e basta, la musica, la pagina: «aggiorna la pagina», «cambia canzone», «copiami qui il testo».
_ALTRO = re.compile(r"\b(?:pagina|page|seite|p[aá]gina|canzon\w|brano|song|video|musica|music|playlist|youtube|spotify|netflix|raiplay|radio|podcast|volume|canale|qui sotto|qui in chat|in chat|nella risposta|messaggi\w|whatsapp|mail|email|promemoria|sveglia|ricordami|remind\w*)\b", _I)
# La stessa cosa quando si e' capito com'e' fatta la frase: «metti musica», «aggiorna la pagina»; ma «metti i numeri di pagina» e «cambia il ritornello della canzone» sono lavori.
_ALTRO_DAVVERO = re.compile(r"\b(?:aggiorn\w+|ricaric\w+|cambi\w*|mett\w+|salt\w+|pass\w+|ferm\w+|stopp\w+|alz\w+|abbass\w+|ascolt\w+)\s++(?:(?:la|una|un|il|l['’]|le|qualche|un po['’]? di|della|del|su)\s++)*+(?:pagina|canzon\w|brano|musica|video|film|radio|podcast|volume|serie|puntata)\b|"
                            r"\b(?:youtube|spotify|netflix|raiplay|qui sotto|qui in chat|in chat|nella risposta|messaggi\w|whatsapp|sveglia|ricordami)\b|\b(?:mand\w+|invi\w+|scriv\w+|rispond\w+)\b[^.!?\n]{0,60}\be?-?mail\b", _I)
# La risposta spiega da sola perche' e' tutto com'era.
_LO_DICE = re.compile(r"\b(?:non|nessun\w{0,2}|niente|nulla|senza|neanche|nemmeno|mai|impossibile|gi[aà]|gia'|ormai|not|\w{2,8}n['’]t|cannot|nothing|none|never|already|unable|nicht|kein\w{0,2}|nichts|schon|bereits|pas|aucun\w{0,2}|rien|d[ée]j[àa]|jamais|"
                      r"no|ning[uú]n\w{0,2}|nada|ya|n[aã]o|nenhum\w{0,2}|j[aá]|sem)\b", _I)
_SOLO_APERTO = re.compile(r"adesso e' apert[ao]\b|sullo schermo non e' cambiato niente|CONTROLLO: si e' spostato il cursore\.?\)|adesso e' scelta|si e' aperta|adesso sei su|e' davanti|si e' aperto|menu aperto")
_QUALCOSA = re.compile(r"ora contiene|spuntata|ha risposto|comparso «|\bSALVATO\b|riletto|avvisa:")
_ANDATO_MALE = re.compile(r"\s*(?:Errore|NON |FERMATO|PAUSA|SENZA EFFETTO|BLOCCAT|L'utente NON|Niente di fatto)")
_CON_PUNTINI = re.compile(r"(?:\.\.\.|…)\s*$")
_DELICATO = re.compile(r"\b(?:elimin|cancell|svuot|azzer|rimuov|pag[ah]|acquist|compr|ordina\b|invi|mand|spedi|format|disinstall|delete|remove|erase|clear|pay|buy|order|send|uninstall|l[öo]sch|bezahl|kauf|senden|supprim|pay|achet|envoy|elimin|borra|pag|compra|envi|apag|exclu)\w*", _I)


# «Successiva >», «Trova»: davanti c'e' un'altra scheda, e i campi adesso contengono altro. Non ha scritto niente nessuno.
_GIRA_E_BASTA = re.compile(r"[\W_]{0,3}(?:(?:scheda|pagina|record|cliente|riga)\s)?(?:successiv\w|precedent[ei]|prossim\w|avanti|indietro|prim[ao]|ultim[ao]|trova|cerca|ricerca|filtra|next|previous|prev|back|forward|first|last|search|find|filter|weiter|zur[üu]ck|n[äa]chste\w?|vorherige\w?|suchen|"
                           r"suivant\w?|pr[ée]c[ée]dent\w?|rechercher|siguiente|anterior|buscar|seguinte|pr[óo]xim[oa]|procurar)(?:\s(?:scheda|cliente|record|riga|pagina|>|›|»))?[\W_]{0,3}$", _I)


def _solo_girato(a, esito: str) -> bool:
    return bool((m := re.match(r"Cliccato «([^«»\n]{1,60})»", esito.lstrip())) and _GIRA_E_BASTA.match(re.sub(r"^(?:pulsante|link|scheda|icona): ", "", m[1])) and not re.search(r"ha risposto|\bSALVATO\b|riletto|avvisa:", esito[:1300]))


def niente_cambiato(stato: dict) -> bool:
    """In questa richiesta ha usato il computer, ma ha solo letto, aperto, cercato, scelto una riga."""
    from . import fine_lavoro, verita   # solo qui: si appoggiano a questo
    fatti = stato.get("fatti_pc") or ()
    if not fatti or any(stato.get(k) for k in ("mandato_davvero", "media", "gia_cosi", "schermo_fermato", "detto_no")):
        return False
    for nome, a, esito in fatti:
        esito = str(esito)
        if nome in _CLICCANO or nome == "pc_passi":
            if not _ANDATO_MALE.match(esito) and not (nome in _CLICCANO and _solo_girato(a, esito)) and (_QUALCOSA.search(esito[:1300]) or not _SOLO_APERTO.search(esito[:1300])):
                return False
        elif controllo_finale._ha_cambiato(nome, a, esito) or nome.startswith(("crea_", "scrivi_", "modifica_")):
            return False
        elif nome == "pc_finestre" and re.search(r'"(?!porta_davanti)\w+"\s*:', str(a)):
            return False
    return all(n in _CLICCANO or n == "pc_passi" or fine_lavoro._SOLO_SGUARDI.match(n) for n in verita._usati_ora(stato))


_ANNULLA = re.compile(r"\b(?:annull(?:a|i|are)|disdi(?:ci|re)|cancel|reschedule|stornier\w{0,2}|annule[rz]?|anul[ae]\w{0,3}|cancel[ae]\w{0,3})\b", _I)


def vuole(chiesto) -> str:
    """La frase della richiesta che vuole un cambiamento: «segna restituito l'ombrello». "" = nessuna."""
    chiesto = vuole_fare.senza_guidami(chiesto)
    if not isinstance(chiesto, str) or not (controllo_finale.da_fare(chiesto) or _ANNULLA.search(chiesto[:3000])):
        return ""
    if italiana := fatto_lingue.lingua(chiesto) in ("", "it"):   # «i moduli firmati vanno in Moduli», «il cornetto passa a 1,40»: come e' fatta la frase, non solo il verbo
        if frase := vuole_fare.cambiare(chiesto):
            return "" if _ALTRO_DAVVERO.search(frase) else frase
        if vuole_fare.solo_sapere(chiesto):
            return ""
    tradotta, altra = in_italiano.traduci(chiesto[:3000]), not italiana
    for testo in (chiesto[:3000], tradotta):
        for frase in re.split(r"(?<=[.!?;:])\s+|\n", testo):
            if frase.rstrip("»”\")' ").endswith("?") and not controllo_finale.da_fare(frase) or _ALTRO.search(frase):
                continue
            for cerca in (_CAMBIA, _METTI, *((_ALTRE_LINGUE,) if altra else ())):
                for m in list(cerca.finditer(frase))[:12]:
                    davanti = frase[max(0, m.start() - 90):m.start()]
                    if _NON_QUESTO.search(davanti) or _ANCHE_NOMI.match(m["v"]) and _UN_NOME.search(davanti) or cerca is not _ALTRE_LINGUE and _INFINITO.search(m["v"]) and not _CHIEDE_DI.search(davanti):
                        continue
                    return " ".join(frase.split())
    return ""


def _uguali(una: str, altra: str) -> bool:
    """«restituito» e «Restituisci», «pagata» e «pagamento»: comincia uguale per almeno quattro lettere e tre quinti della parola piu' corta."""
    n = next((i for i, (x, y) in enumerate(zip(una, altra)) if x != y), min(len(una), len(altra)))
    return n >= 4 and n >= 0.6 * min(len(una), len(altra))


_COMUNI = frozenset("questo questa quello quella dello della degli delle dalla dalle nella nelle sulla sulle anche ancora adesso subito oggi domani ieri tutto tutti tutte altro altra altri altre with this that from della voglio vorrei puoi potresti programma finestra "
                    "segna segnare segnami metti mettere scheda elenco lista riga nuovo nuova".split())


def _parole(t) -> list[str]:
    return [p for p in dict.fromkeys(re.findall(r"[^\W\d_]{4,30}", liscio(str(t or "")[:3000]))) if p not in _COMUNI]


# La stessa azione detta in un altro modo: «sposta la visita» e «Modifica l'appuntamento...», «ha pagato» e «Registra un incasso...», «ha riportato la bici» e «Rientro...».
_STESSA_AZIONE = tuple(re.compile(rf"\b(?:{x})\w*") for x in (
    r"modific|cambi|spost|corregg|corrett|aggiorn|sostitu|edit|change|update|reschedul|fix|bearbeit|ander|verschieb|korrig|aktualis|modifi|chang|deplac|corrig|cambi|mover?\b|mueve|editar|alter|mud[ae]",
    r"elimin|cancell|togl|rimuov|butt|delete|remove|losch|entfern|supprim|enlev|retir|borra|quita|apag|exclu|remov", r"annull|disdi|disdett|cancel|stornier|absag|annul|anul",
    r"restitu|riconsegn|rientr|riport|\breso\b|resa\b|return|zuruck|ruckgab|rendu|retour|devol", r"pag|incass|sald|quietanz|paid|pay|bezahl|zahl|paye|regle|cobr", r"consegn|ritir|deliver|collect|pick|ausgab|abhol|livr|entreg|recog|retir",
    r"presen|assen|attend|absen|anwes|abwes|faltou|falt", r"prenot|riserv|book|reserv|buch", r"iscri|sign|enrol|anmeld|inscri|matricul"))
_GENERICO = re.compile(r"(?:segna|segnala|imposta|metti|registra|gestisci|esegui|effettua|fai|apri|mark|set|record|make|do|open|setze|erfasse|marquer|marque|marcar|marca|registrar)\b(?: (?:come|il|lo|la|l|i|gli|le|un|una|as|the|als|comme|como|el|o|a))*")


def _punti(voce: str, chiesto: str, richiesta: list[str], deboli: set[str]) -> int:
    """Quanto quella voce dice la stessa cosa della richiesta: l'azione vale piu' del nome della cosa. 0 = niente."""
    liscia = " ".join(re.sub(r"[^\w ]", " ", liscio(voce)).split())
    azione = _GENERICO.sub("", liscia, count=1).strip() or liscia
    prima = azione.split(" ")[0]
    stessa = len(prima) >= 4 and any(_uguali(prima, q) for q in richiesta) or any(f.match(azione) and f.search(chiesto) for f in _STESSA_AZIONE)
    return (4 if stessa else 0) + min(2, sum(p not in deboli and p != prima and any(_uguali(p, q) for q in richiesta) for p in _parole(azione))) if stessa else 0


def _senza_puntini(nome: str) -> str:
    return re.sub(r"[.…\s>]+$", "", nome)


def passo(stato: dict, risposta) -> tuple[tuple[str, dict], bool] | None:
    """((strumento, argomenti), lo puo' fare l'app) del gesto che comincia il lavoro. None = non si capisce qual e'."""
    chi = stato.get("elenco_davanti") or ("", "", "")
    elenco = (stato.get("elenchi_pc") or {}).get(chi) or {}
    if chi[0] not in ("schermo", "browser") or not elenco:
        return None
    spenti, chiesto = (stato.get("spenti_pc") or {}).get(chi) or set(), estranei.chiesto(stato)
    voci = [(v[1], v[1]) for n, v in elenco.items() if v[0] in ("pulsante", "link", "voce di menu") and n not in spenti and v[1] and len(v[1]) <= 60]
    menu_suoi = non_trovato.dentro_ai_menu(stato) if chi[0] == "schermo" else {}
    voci = [v for v in voci if v[0] not in menu_suoi] + [(f"{m} > {v}", v) for m, tutte in menu_suoi.items() for v in tutte]
    dette, richiesta = re.sub(r"\s+", " ", liscio(str(risposta or "")[:6000])), _parole(chiesto)
    tante = [p for _s, v in voci for p in set(_parole(v))]
    deboli, detto = {p for p in tante if tante.count(p) >= 3} | {p for m in menu_suoi for p in _parole(m)}, " ".join(liscio(chiesto[:3000]).split())
    aggiunge = bool(la_sua_riga._UNA_NUOVA.search(chiesto))
    punti = {}
    for strada, voce in voci:
        nome = _senza_puntini(voce)
        insieme, nominata = _punti(nome, detto, richiesta, deboli), len(nome) >= 4 and liscio(nome) in dette
        if len(nome) < 4 or not (insieme or al_posto_suo._FA_QUALCOSA.match(voce.strip()) or _CON_PUNTINI.search(voce)) or al_posto_suo._AGGIUNGE.match(voce.strip()) and not aggiunge:
            continue
        if insieme or nominata and not _DELICATO.search(liscio(nome)):
            punti[strada] = (insieme + 3 * nominata, insieme, voce)
    if not punti:
        return None
    meglio = max(p[0] for p in punti.values())
    prime = [s for s, p in punti.items() if p[0] == meglio]
    if len(prime) != 1:
        return None
    strada = prime[0]
    _tot, insieme, voce = punti[strada]
    riga = _la_riga(stato, chi, elenco, la_sua_riga.parole(stato))   # le parole sue: nella risposta di Jack ci sono tutti e due i Conti
    apre = chi[0] == "schermo" and bool(insieme) and bool(_CON_PUNTINI.search(voce)) and not (_DELICATO.search(liscio(voce)) and not _DELICATO.search(liscio(chiesto)))
    if chi[0] == "browser":
        return ("pc_browser_clicca", {"mano": int(chi[2]) if str(chi[2]).isdigit() else 1, "nome": strada}), False
    if riga:
        return ("pc_passi", {"dove": "schermo", "passi": [{"fai": "clicca", "nome": riga}, {"fai": "clicca", "nome": strada}]}), apre
    return ("pc_clicca_elemento", {"nome": strada}), apre


def _la_riga(stato: dict, chi: tuple, elenco: dict, chiesto: str) -> str:
    """La riga di cui parla l'utente, se e' una sola e non e' gia' scelta."""
    righe = {n: quello_giusto._celle(v[1]) for n, v in elenco.items() if v[0] in ("riga", "voce di elenco", "voce") and "|" in v[1]}
    if not (sua := la_sua_riga.una(righe, chiesto)):
        return ""
    letta = str((stato.get("letti_pc") or [""])[-1])
    scelta = next((r for r in elenco_visto._RIGA.finditer(letta) if r[1] == str(sua)), None)
    return "" if scelta and scelta[0].rstrip().endswith("(scelta)") else elenco[sua][1]


def nota(stato: dict, risposta, solo_col_passo: bool = False) -> str:
    """Sta per rispondere senza aver cambiato niente. "" = va bene cosi'. solo_col_passo: solo se si sa anche qual e' il gesto dopo; se no prima parlano gli altri controlli."""
    if not isinstance(risposta, str) or not risposta.strip():
        return ""
    from .dopo_la_domanda import coi_pulsanti   # solo qui: si appoggia a tante altre
    risposta = coi_pulsanti(risposta)   # «Procedo ad aggiornare i 12 costi?», scritto coi pulsanti Sì e No: e' la stessa domanda (1/1/2027)
    permesso = _chiede_il_permesso(stato, risposta)
    if not permesso and (risposta.rstrip("»”\")*_ ").endswith("?") or _domanda_giusta(stato, risposta)) or not (niente_cambiato(stato) or permesso and _mai_toccato_niente(stato)):
        return ""
    chiesto = estranei.detto_da_lui(stato)   # non i racconti di Jack: «ho cliccato su Prenota», nella risposta di prima, tornava come cosa chiesta dall'utente (28/12/2026)
    if not (frase := vuole(chiesto)) or not permesso and (_LO_DICE.search(risposta) and not _promette(risposta) or controllo_finale.ammette(risposta)) or _consegna(stato, risposta):
        return ""
    trovato = passo(stato, risposta)
    if solo_col_passo and not trovato:
        return ""
    fatto = f"Hai solo guardato: nessuno strumento ha ancora cambiato niente sul computer, e l'utente ha chiesto «{frase[:200].rstrip(' :;,')}». Trovare la riga giusta non basta: fallo adesso."
    if permesso:
        fatto = f"L'utente te l'ha gia' chiesto lui: «{frase[:200].rstrip(' :;,')}». Non domandargli il permesso, e non raccontargli che cosa faresti: fallo adesso coi tuoi strumenti."
    if trovato:
        (nome, a), apre = trovato
        if apre or permesso and _d_accordo(stato, a, risposta):
            stato["da_guardare"] = (nome, a)
        fatto += f" Il passo dopo, gia' pronto: {nome} con {json.dumps(a, ensure_ascii=False)}; poi " + ("leggi che cosa e' comparso, e vai avanti con quello che ha chiesto." if nome.startswith("pc_browser") else "compila quello che chiede e conferma.")
    return fatto + " Se invece non c'e' niente da cambiare, o non si puo', dillo chiaro e di' perche'."


def _domanda_giusta(stato: dict, risposta: str) -> bool:
    """«Dimmi quale dei due devo eliminare.», «mi servono il giorno e l'ora»: una domanda senza il punto interrogativo, su una cosa che sa solo l'utente (29/12/2026). «Dimmi quale», con una riga sola che va bene, no."""
    if not (che := azioni_pc.chiede_un_dato(risposta)):
        return False
    if not re.search(r"(?i)\b(?:qual[ei]?|chi|which|who)\b", che):
        return True
    elenco = (stato.get("elenchi_pc") or {}).get(stato.get("elenco_davanti") or ("", "", "")) or {}
    righe = {n: quello_giusto._celle(v[1]) for n, v in elenco.items() if v[0] in ("riga", "voce di elenco", "voce") and "|" in v[1]}
    return not (righe and la_sua_riga.una(righe, la_sua_riga.parole(stato)))


_NON_C_E = re.compile(r"\b(?:non|nessun\w{0,2})\b[^.!?\n]{0,60}\b(?:trov|vist[oaie]\b|ved[oe]\b|compar|c['’]?[eè]['’]?\b|risult|present|esist)|\bmanca(?:no)?\b|\b(?:ma|per[oò]|tranne|attenzione|invece)\b[^.!?\n]{0,200}[.:]?\s{0,3}[^.!?\n]{0,160}\?\W*$", _I)


_UN_CAMBIO = re.compile(r"(?m)^[ \t]{0,8}(?:[-*•–|]|\d{1,3}[.)])[^\n]{0,160}?(?:→|->|=>|\bda\s[^\n]{1,60}\sa\s)")
_VADO = re.compile(r"\b(?:procedo|procediamo|proceda|vado avanti|vada avanti|confermi|aggiorno|li cambio|le cambio|li metto|le metto|li aggiorno|le aggiorno)\b[^?\n]{0,160}\?\W*$", re.I)


# «Confermi la prenotazione?», «verrebbe sovrascritto: procedo?», «quale riga intendevi?»: queste le decide l'utente
_DECIDE_LUI = re.compile(r"\b(?:prenot|acquist|compr(?:o|a|are)\b|pag(?:o|a|are|amento)\b|bonific|ordin(?:o|e|are)\b|invi(?:o|a|are)\b|mand(?:o|a|are)\b|spedi|cancell|elimin|sovrascri|sostitui|perd(?:i|e|er)|definitiv|irreversib|qual[ei]\b|oppure\b|esiste gi)", _I)


def _sa_gia_tutto(risposta: str) -> bool:
    """Ha scritto i dodici cambi da fare, uno per riga, e quelli che non ha trovato li lascia stare: non manca niente, chiede solo «Procedo?» (1/1/2027)."""
    return len(_UN_CAMBIO.findall(risposta[:20_000])) >= 2 and bool(_VADO.search(risposta[-600:])) and not _DECIDE_LUI.search(risposta[-600:])


def _chiede_il_permesso(stato: dict, risposta: str) -> bool:
    """«Vuoi che lo segni?», a chi l'ha appena chiesto. «Conti non c'e': vuoi che lo aggiunga?», «Paint non c'e': vuoi che usi Krita?», «quale delle due?» sono domande vere."""
    from . import la_vuole_adesso   # solo qui: si appoggia a chi divide le cartelle
    return bool(azioni_pc.chiede_permesso(risposta) and not any(stato.get(k) for k in ("domanda_lecita", "programma_che_manca", "concluso", "pagamento", "detto_no")) and (not _NON_C_E.search(risposta) or _sa_gia_tutto(risposta))
                and not la_vuole_adesso.aspetta(stato))   # «prima però fammi vedere come li divideresti»: qui la domanda l'ha voluta lui (26/12/2026)


def _mai_toccato_niente(stato: dict) -> bool:
    """«Fatto: ho spostato le tre fatture. Vuoi che crei anche un elenco?» e' un'offerta, non un permesso."""
    from . import verita   # solo qui: si appoggia a tutto
    return not stato.get("fatti_pc") and not any(bene for bene, *_ in stato.get("file_provati") or ()) and not verita._cambiano(stato)


_UNO_STATO = re.compile(r"\b(?:come|as|als|comme|como) [^\W\d_]+")   # «Segna come pagata» non paga niente


def _d_accordo(stato: dict, a: dict, risposta: str) -> bool:
    """Chiedeva solo il permesso: il pulsante dice la stessa cosa della richiesta, la riga e' quella delle parole dell'utente, e l'AI nella risposta li ha nominati tutti e due. Allora lo fa l'app."""
    passi, chiesto, dette = a.get("passi") or [a], la_sua_riga.parole(stato), re.sub(r"\s+", " ", liscio(risposta[:6000]))
    voce = liscio(_senza_puntini(str(passi[-1].get("nome") or "").split(" > ")[-1]))
    if len(voce) < 4 or voce not in dette or _DELICATO.search(_UNO_STATO.sub(" ", voce)) or not _punti(voce, " ".join(liscio(chiesto[:3000]).split()), _parole(chiesto), set()):
        return False
    elenco = (stato.get("elenchi_pc") or {}).get(stato.get("elenco_davanti") or ("", "", "")) or {}
    righe = {n: quello_giusto._celle(v[1]) for n, v in elenco.items() if v[0] in ("riga", "voce di elenco", "voce") and "|" in v[1]}
    if not righe:
        return True
    if not (sua := la_sua_riga.una(righe, chiesto)) or len(passi) == 2 and elenco[sua][1] != passi[0].get("nome"):
        return False
    di_lei = {p for c in righe[sua] for p in _parole(c)} & set(_parole(chiesto))
    return bool(di_lei) and any(re.search(rf"(?<!\w){re.escape(p)}(?!\w)", dette) for p in di_lei)


def _consegna(stato: dict, risposta: str) -> bool:
    """Ha scritto qui il testo che gli avevano chiesto."""
    from . import verita   # solo qui: si appoggia a tutto
    lavoro = verita._lavoro_sul_testo(stato, risposta)
    return bool(lavoro and lavoro.presentato)


_UN_PASSO = re.compile(r"(?m)^\W{0,4}(?:\d{1,2}[.)]|[-*•]|passo \d{1,2}\W|(?:poi|quindi|infine|prima),?\s)\W{0,6}(?:\w{1,12} ){0,2}?(?:apri|vai|clicca|premi|tocca|cerca|compila|scegli|seleziona|inserisci|scrivi|digita|controlla|verifica|conferma|torna|accedi|"
                       r"entra|aggiungi|trascina|copia|incolla|salva|nella pagina|in fondo|nel campo|open|go to|click|press|tap|select|choose|fill|enter|type|save|öffne|klick\w{0,2}|wähle|gib|ouvre[zr]?|clique[zr]?|cliquez|choisis\w{0,3}|abre|haz clic|pulsa|elige|rellena|clica|clique|escolha|preencha)\b", _I)
_VUOLE_IMPARARE = re.compile(r"\b(?:spiega\w{0,4}|insegna\w{0,4}|guidami|mostrami come|fammi vedere come|passo (?:passo|dopo passo|per passo)|le istruzioni|(?:dimmi|dirmi|sapere|capire|vorrei sapere) (?:solo )?(?:come|dove)|come (?:si fa a|si fa per|faccio|posso|devo fare)|"
                             r"lo faccio io|faccio (?:da solo|da sola|io)|voglio farlo io|explain|teach|show me how|how (?:do|can|to)|step by step|erkl[äa]r\w{0,3}|zeig mir|wie (?:kann|mache)|explique\w{0,3}|comment (?:faire|puis)|expl[ií]ca\w{0,3}|c[oó]mo (?:puedo|se hace|hago)|como (?:posso|fa[çc]o))\b", _I)


_DA_PAGARE = re.compile(r"(?<!\bsi )\b(?:paga(?:mi|re|la|lo|li|le|rmi|rla|rlo)?|compra\w{0,5}|acquista\w{0,5}|ordina\w{0,4}|bonific\w{1,4}|disdi\w{0,5}|ricarica\w{0,4}|versa\w{0,4})\b", _I)   # questi li fa l'utente: qui i passi sono l'aiuto giusto


def spiega(stato: dict, risposta) -> str:
    """«Ecco come fare per iscrivervi: 1. Apri il browser…», a chi ha detto «io mi ci perdo, pensaci tu» (27/12/2026). Il computer e' li', e non ha toccato niente. Due volte al massimo; se c'e' un sito lo apre l'app."""
    if not isinstance(risposta, str) or not stato.get("sul_pc") or stato.get("spiega_e_basta", 0) >= 2 or any(stato.get(k) for k in ("schermo_fermato", "detto_no", "concluso", "programma_che_manca")) or stato.get("modo") == "piano":
        return ""
    if len(_UN_PASSO.findall(risposta[:6000])) < 3 or not _mai_toccato_niente(stato) or _consegna(stato, risposta):
        return ""
    chiesto = estranei.chiesto(stato)
    if not (frase := vuole(chiesto)) or _VUOLE_IMPARARE.search(chiesto[:3000]) and not guida.lo_vuole_fatto(chiesto[:3000]) or stato.get("pagamento") and _DA_PAGARE.search(chiesto[:3000]):
        return ""
    stato["spiega_e_basta"] = stato.get("spiega_e_basta", 0) + 1
    primo = ""
    if (sito := lavoro_pc._sito_nominato(chiesto)) and " " not in sito:
        stato["da_guardare"] = ("pc_browser_apri", {"mano": 1, "url": sito})
        primo = f" Il passo dopo, gia' pronto: pc_browser_apri con {json.dumps({'mano': 1, 'url': sito}, ensure_ascii=False)}."
    return (f"(Controllo automatico di Jack, non dell'utente) Gli hai spiegato come si fa, ma l'utente ti ha chiesto di farlo tu: «{frase[:200].rstrip(' :;,')}». Il suo computer e' acceso e collegato: fallo adesso coi "
            f"tuoi strumenti, e i nomi dei pulsanti leggili li', non inventarli.{primo} Se davvero non si puo', dillo in due frasi e di' perche'.")


def verita(stato: dict, risposta) -> str:
    """Gliel'hanno detto, ed e' ancora tutto com'era. "" = niente da aggiungere."""
    if not isinstance(risposta, str) or not niente_cambiato(stato) or risposta.rstrip("»”\")*_ ").endswith("?") or _domanda_giusta(stato, risposta) or _LO_DICE.search(risposta) and not _promette(risposta) or controllo_finale.ammette(risposta):
        return ""
    chiesto = estranei.chiesto(stato)
    if not vuole(chiesto) or re.search(r"\b(?:se|if|wenn|falls|si)\b", liscio(chiesto)) or _consegna(stato, risposta):   # «se supera i 100 euro segnala»: puo' darsi che non servisse
        return ""
    return "Attenzione: ho solo guardato. Sul computer non ho cambiato niente."


# ---- «Ora aprirò l'altra scheda.», e finisce li'

_ORA = r"(?:ora|adesso|quindi|allora|poi|subito|a questo punto|come prossimo passo|now|next|then|jetzt|nun|als n[äa]chstes|maintenant|ensuite|ahora|luego|a continuaci[oó]n|agora|em seguida)"
_FARO = (r"(?:prov|apr|clicc|prem|selezion|scegli|compil|scriv|inser|controll|verific|legg|proced|continu|pass|salv|conferm|copi|spost|cre|modific|aggiorn|registr|segn|aggiung|eseg|prosegu|complet|cerc|f|us|mett|apport)\w{0,4}r(?:[òó]|o(?=['’]))")   # con l'accento: «ferro», «leggero», «passeggero», «faro» sono altre parole (29/12/2026)
_PROMESSA = re.compile(
    rf"(?:^|[.!?:\n]\s{{0,3}}|[,;]\s)(?:\W{{0,4}}{_ORA}[, ]\s{{0,2}})?(?:\w{{2,12}} ){{0,2}}{_FARO}\b[^.!?\n]{{0,200}}[.:…!]{{0,3}}\s*$|"
    rf"(?:^|[.!?:\n]\s{{0,3}})\W{{0,4}}(?:(?:il |i )?prossim[io] pass[oi](?: [eèé]'?| sarà| sono)?|(?:mi )?resta da|devo ancora|ora devo|adesso devo|sto per|the next step is(?: to)?|next step:|i still (?:need|have) to|der n[äa]chste schritt ist|la prochaine [ée]tape est|el (?:siguiente|pr[oó]ximo) paso es|"
    rf"o pr[oó]ximo passo [ée])\b[^.!?\n]{{0,200}}[.:…!]{{0,3}}\s*$|"
    r"(?:^|[.!?:\n]\s{0,3})\W{0,4}(?:(?:now|next|then|so),? )?(?:i['’]ll|i will|i am going to|i['’]m going to|let me)(?: now| next| then)? (?:try|open|click|press|select|choose|fill|type|enter|check|read|proceed|continue|save|confirm|copy|move|create|edit|update|mark|add|run|look|search|set|go)\b[^.!?\n]{0,200}[.:…!]{0,3}\s*$|"
    r"(?:^|[.!?:\n]\s{0,3})\W{0,4}(?:ich werde (?:jetzt|nun)|jetzt (?:[öo]ffne|klicke|w[äa]hle|trage|pr[üu]fe) ich|je vais (?:maintenant|ensuite)|maintenant,? je vais|ahora (?:voy a|abrir[ée]|har[ée]|seleccionar[ée])|voy a (?:abrir|hacer|seleccionar|intentar|rellenar|guardar)|"
    r"agora vou|vou (?:agora|abrir|clicar|selecionar|tentar|preencher|guardar|salvar))\b[^.!?\n]{0,200}[.:…!]{0,3}\s*$", _I)
# «Domani ti avviserò», «la prossima volta userò», «quando arriva lo aprirò»: non adesso.
_PIU_AVANTI = re.compile(r"\b(?:quando|appena|domani|stasera|pi[uù] tardi|prossima volta|d['’]ora in poi|in futuro|sempre|ogni (?:giorno|volta|settimana|mattina|sera|mese)|se (?:vuoi|preferisci|mi|ti|c['’]|non|serve)|finch[eé]|non appena|una volta che|dopo che|avvis\w*|ricorder\w*|"
                         r"when|once|tomorrow|later|next time|from now on|whenever|if you|remind|let you know|wenn|sobald|morgen|sp[äa]ter|quand|d[èe]s que|demain|si tu|si vous|cuando|ma[ñn]ana|si quieres|la pr[oó]xima vez|quando|amanh[ãa]|se quiser)\b", _I)


def _promette(risposta: str) -> str:
    """La frase in fondo che dice che cosa fara' adesso, "" se non c'e'."""
    fine = risposta.strip()[-700:]
    if not (m := _PROMESSA.search(fine)):
        return ""
    frase = fine[max(fine.rfind(c, 0, m.start() + 1) for c in ".!?:\n") + 1:].strip()   # «Se vuoi, aprirò anche l'altro»: conta tutta la frase
    return "" if _PIU_AVANTI.search(frase) else frase


_RIEMPITIVI = re.compile(r"\b(?:perfetto|certo|certamente|ok(?:ay)?|va bene|ecco|subito|un (?:attimo|momento|secondo|minuto)|(?:dammi|solo) un (?:attimo|momento|secondo|minuto)|ci penso io|grazie|sure|one moment|just a moment|einen moment|un instant|un momento|um momento)\b", _I)


_GIA_FATTO = re.compile(r"\b(?:fatto|ho|abbiamo|è stat[oaie]|done|i have|i['’]ve)\b(?!\s(?:un attimo|bisogno|capito))", _I)


def solo_una_promessa(stato: dict, risposta) -> str:
    """«Perfetto, adesso me ne occupo io e sistemo tutto. Un attimo.», ed e' l'ultima risposta: dopo non succede piu' niente (1/1/2027). Che cosa dirgli al suo posto, "" = la risposta dice anche altro."""
    from . import verita   # solo qui: si appoggia a tutto
    if not isinstance(risposta, str) or len(risposta) > 600 or any(stato.get(k) for k in ("schermo_fermato", "detto_no", "concluso", "media")) or stato.get("modo") == "piano" or risposta.rstrip("»”\")*_ ").endswith("?"):
        return ""
    resto, fatte = risposta, bool(verita._azioni_fatte(stato))   # «Fatto, ho messo la data in fondo.», e l'ha messa: quella e' una risposta
    for _ in range(4):
        if not (frase := _promette(resto) or not fatte and verita._frase_promessa(resto)) or _GIA_FATTO.search(frase):   # «Fatto: ho tolto Marco» e' un racconto, e se e' falso lo dice chi lo controlla
            break
        if (tolta := re.sub(r"\s+".join(map(re.escape, frase.split())) + r"[^.!?\n]*[.!?…]*", " ", resto, count=1)) == resto:
            return ""
        resto = tolta
    if resto == risposta or len(re.sub(r"[\W_]", "", _RIEMPITIVI.sub(" ", resto))) >= 15:
        return ""
    return verita._FATTO_IN_PARTE if fatte else verita.a_mani_vuote(stato)


def annuncera(stato: dict, risposta) -> str:
    """In fondo dice che cosa sta per fare, e non lo fa: neanche dopo aver fatto una parte del lavoro. Una volta sola."""
    if not isinstance(risposta, str) or stato.get("spinta_annuncio", 0) >= 2 or not stato.get("sul_pc") or stato.get("schermo_fermato") or stato.get("detto_no") or stato.get("modo") == "piano" or azioni_pc.domanda_vera(risposta):
        return ""
    if not (frase := _promette(risposta)) or _consegna(stato, risposta):
        return ""
    stato["spinta_annuncio"] = stato.get("spinta_annuncio", 0) + 1
    return ("(Controllo automatico di Jack, non dell'utente) Hai scritto che adesso fai un altro passo («" + pc_pagina.visibile(" ".join(frase.split()).strip(".:,; "))[:150] + "»), e ti sei fermato: non e' successo niente. "
            "Fallo adesso con gli strumenti, poi rispondi. Se invece hai finito, rispondi senza annunciare altro.")
