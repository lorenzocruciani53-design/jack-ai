"""Prima di dire «fatto» su un lavoro al computer (24/12/2026).

Provando Jack con un'AI vera, tre risposte sbagliate avevano l'aria di essere giuste:
- «Fatto ✓ Ho registrato il carico»: la fila di gesti si era fermata un passo prima di «Registra carico», e quel pulsante non l'aveva mai premuto;
- «La fattura 118 e' di 1.240 euro»: il 118 non era fra le righe lette, e quello era l'importo di un'altra fattura dello stesso cliente;
- «Trovalo, aprilo e dimmi quando scade»: la data giusta, ma il documento non l'aveva aperto;
- «Ho completato il disegno», e sul foglio di Paint non c'era niente;
- «Le ho messe nel carrello», e poi «non ho uno strumento per metterle nel carrello»: era sulla pagina delle scarpe, coi pulsanti davanti, e la taglia 43 non l'aveva mai guardata.
Che cosa e' stato premuto, letto e aperto il codice lo sa: se manca qualcosa rimanda Jack a farlo (una volta per cosa), e se lui risponde uguale la verita' la aggiunge in fondo.
Sta sul server: vale per ogni computer."""
from __future__ import annotations

import re

from . import azioni_pc, estranei, lavoro_pc, pc_pagina, quale_riga

_CONTROLLO = "(Controllo automatico di Jack, non dell'utente) "
_CLICCA = ("pc_clicca_elemento", "pc_browser_clicca")
_SCRIVE = ("pc_scrivi_testo", "pc_browser_scrivi")
_NON_ANDATA = ("Errore", "NON ", "FERMATO", "PAUSA", "SENZA EFFETTO")
_AMMETTE = re.compile(r"(?i)\b(?:non|senza)\b[^.!?\n]{0,60}\b(?:premut|cliccat|registrat|salvat|inviat|mandat|confermat|complet|finit|riuscit|fatt[oa]|prenotat|andat|potut|posso|risult)")
_NON_C_E = re.compile(r"(?i)\bnon\b[^.!?\n]{0,60}\b(?:trov|vist|vedo|compar|c'[eè]|risult|present|esist|legg|lett)|\bnessun")
_CERCA = re.compile(r"(?i)^(?:cerca|trova|vai|filtra|search|find|go|filter|suchen|finden|buscar|rechercher|chercher|pesquisar)\b")   # se la ricerca si fa in un altro modo va bene uguale
MASSIMO = 2   # quante volte si rimanda indietro in una richiesta
# «Non ho uno strumento per farlo», «i miei strumenti non includono…», «non posso cliccare».
_SENZA_STRUMENTO = re.compile(
    r"(?i)\bnon\s+(?:ho|dispongo\s+di|possiedo|esiste|c'[eè])\s+(?:\w+\s+){0,3}?(?:strument[oi]|funzion[ei]|funzionalit[aà]|possibilit[aà]|capacit[aà]|modo)\b"
    r"|\bstrument[oi]\b[^.!?\n]{0,140}\bnon\s+(?:includ|permett|preved|comprend|consent|support)\w*"
    r"|\bnon\s+(?:posso|riesco\s+a|sono\s+in\s+grado\s+di)\s+(?:interagir|cliccar|premer|scriver|riempir|compilar|aggiunger|metter|selezionar|sceglier|agir|navigar|operar)\w*")
# Quello che Jack non fa mai, o che senza l'utente non si puo' fare: li' «non posso» e' vero.
_TOCCA_A_LUI = re.compile(r"(?i)\b(?:pag(?:a|h|ament)\w*|acquist\w*|compr(?:a|ar|o)\w*|ordin(?:e|i|ar)\w*|password|codic\w*|captcha|robot|pin|spid|acced\w*|access\w*|login|carta|impronta|firm\w*|"
                          r"amministrator\w*|permess\w*|spent\w*|bloccat\w*|scollegat\w*)\b")


# ---- mentre lavora

def comincia_fila(stato: dict, chiamate: list[tuple[str, dict]]) -> None:
    """Il pulsante che chiude il lavoro e' l'ultimo gesto di una fila che prima riempie dei campi («Registra carico»): finche' non e' premuto si tiene a mente."""
    nome, a = chiamate[-1]
    voluto = pc_pagina.nome_pulito(str(a.get("nome") or ""))
    if nome in _CLICCA and voluto and not _CERCA.match(voluto) and not isinstance(a.get("acceso"), bool) and any(n in _SCRIVE for n, _a in chiamate[:-1]):
        stato["da_premere"] = voluto


def gesto(stato: dict, nome: str, a: dict, testo: str) -> None:
    """Un gesto riuscito: se era il pulsante rimasto indietro, non e' piu' indietro. Vale anche un clic su un punto o un Invio, che nei moduli fa la stessa cosa."""
    if nome == "pc_trascina" and not testo.startswith(_NON_ANDATA):
        stato["tratti"] = stato.get("tratti", 0) + 1
    resta = stato.get("da_premere")
    if not resta or testo.startswith(_NON_ANDATA):
        return
    stato["mosso_dopo"] = "pulsante" in (stato.get("rimandato") or ())   # gliel'ho detto, e ha fatto qualcosa: da qui in poi vale quello che dice
    suo, resta = pc_pagina.piano(pc_pagina.nome_pulito(str(a.get("nome") or ""))), pc_pagina.piano(resta)
    tasti = str(a.get("tasti") or "").lower()
    if nome in (*_CLICCA, "pc_finestra_usa") and not a.get("testo") and suo and (suo in resta or resta in suo) or nome == "pc_clicca" or a.get("invio") or \
            nome in ("pc_premi_tasti", "pc_browser_tasti") and re.search(r"invio|enter|return|spazio|space|ctrl|cmd|f\d", tasti):
        stato.pop("da_premere", None)


_CASELLA_CERCA = re.compile(r"(?im)^.*\b(?:cerca|trova|ricerca|filtra|search|find|filter|suchen|buscar|rechercher|pesquisar)\b[^\n]*\(contiene «[^»\n]*»\).*$")


def _senza_eco(testo: str, codice: str) -> str:
    """«Non trovo «118»», «scritto «118»», «Cerca (contiene «118»)»: il numero lo ripete Jack, non c'e' nel programma."""
    return re.sub(rf"(?<!contiene )«\s*{re.escape(codice)}\s*»", " ", _CASELLA_CERCA.sub(" ", testo))


def letto(stato: dict, testo: str) -> None:
    """Quello che ha dato uno strumento: i numeri chiesti dall'utente che ci sono dentro, e la riga della tabella dove stanno."""
    if stato.get("sul_pc"):
        voluti = stato.setdefault("numeri_chiesti", {c: False for c in quale_riga.codici(estranei.chiesto(stato))})
        taglie = stato.setdefault("taglie_chieste", {t: False for t in quale_riga.taglie(estranei.chiesto(stato))})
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
    if not resta or _AMMETTE.search(risposta):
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


def _taglia(stato: dict, risposta: str) -> str:
    mai = [t for t, vista in (stato.get("taglie_chieste") or {}).items() if not vista]
    if not mai or _NON_C_E.search(risposta) or not stato.get("elenco_davanti"):
        return ""
    return (f"L'utente vuole la taglia {mai[0]}, e in quello che hai letto finora la taglia {mai[0]} non compare: se c'e' non lo sai ancora. Apri l'articolo che hai scelto e guarda le taglie; se la {mai[0]} manca "
            f"o e' esaurita passa a quello dopo, poi finisci quello che ti ha chiesto. {in_mano(stato)}").strip()


def _aperto(stato: dict, risposta: str) -> str:
    if "apri" not in (stato.get("chieste_pc") or ()) or azioni_pc.dice_di_non_poter(risposta) or _NON_C_E.search(risposta):
        return ""
    riusciti = [d for d, ok, _det in (stato["quaderno"].passi if stato.get("quaderno") else []) if ok]
    fatte = frozenset().union(*map(azioni_pc.famiglie, riusciti))
    if not riusciti or fatte & {"apri", "clicca", "scrivi", "finestra", "libero"}:   # niente fatto: ci pensa verita._comando_ignorato
        return ""
    return ("L'utente ti ha chiesto anche di APRIRLO, e sul suo schermo non si e' aperto niente: finora hai solo letto. Aprilo adesso con pc_apri (il percorso che hai trovato), poi "
            "rispondi con tutto quello che hai gia' scoperto.")


def _niente_disegno(stato: dict, risposta: str) -> bool:
    """Un disegno in Paint l'ha chiesto, e nessuno ha dipinto ne' tirato una riga."""
    chiesto = estranei.chiesto(stato)
    return bool(not (stato.get("disegni_fatti") or stato.get("tratti") or stato.get("media")) and re.search(r"(?i)\bpaint\b", chiesto) and lavoro_pc.disegno_chiesto(chiesto) and not _AMMETTE.search(risposta))


def _disegno(stato: dict, risposta: str) -> str:
    if not _niente_disegno(stato, risposta) or "pc_disegna_testo" not in str(stato.get("nomi_attivi") or ""):
        return ""
    cosa = lavoro_pc.disegno_chiesto(estranei.chiesto(stato))
    return (f"L'utente ti ha chiesto di disegnare «{cosa}» in Paint, e sul foglio non c'e' ancora niente. Chiama adesso pc_disegna_testo (descrizione in inglese, coi particolari e i colori; titolo «{cosa[:60]}»): "
            f"lo dipinge Jack da solo. Se ti ha gia' detto che non si puo', di' all'utente che il disegno non e' venuto, e perche'.")


_CONTROLLI = {"disegno": _disegno, "pulsante": _pulsante, "numero": _numero, "taglia": _taglia, "strumento": _strumento, "aperto": _aperto}


def manca(stato: dict, risposta) -> str:
    """Che cosa manca, detto a Jack, prima che risponda. "" = puo' rispondere."""
    if not stato.get("sul_pc") or stato.get("schermo_fermato") or stato.get("detto_no") or stato.get("modo") == "piano" or not isinstance(risposta, str) or azioni_pc.domanda_vera(risposta):
        return ""
    detti = stato.setdefault("rimandato", [])
    for quale, controllo in _CONTROLLI.items():
        if quale not in detti and len(detti) < MASSIMO and (nota := controllo(stato, risposta)):
            detti.append(quale)
            return _CONTROLLO + nota
    return ""


def la_verita(stato: dict, risposta: str) -> str:
    """Gliel'ha detto il controllo, e risponde come se niente fosse: la verita' si aggiunge in fondo."""
    detti = stato.get("rimandato") or ()
    if not isinstance(risposta, str) or stato.get("schermo_fermato"):
        return risposta
    if "pulsante" in detti and (resta := stato.get("da_premere")) and not stato.get("mosso_dopo") and not _AMMETTE.search(risposta):
        return risposta.rstrip() + f"\n\nAttenzione: «{resta}» non l'ho premuto, quindi il lavoro non è completo."
    if "disegno" in detti and _niente_disegno(stato, risposta):
        return risposta.rstrip() + "\n\nAttenzione: il disegno non è venuto, il foglio è rimasto vuoto."
    if "numero" in detti and (mai := _mai_visti(stato)) and not _NON_C_E.search(risposta):
        return risposta.rstrip() + f"\n\nAttenzione: il numero «{mai[0]}» non l'ho visto in quello che ho letto. Controlla che sia davvero quello che cercavi."
    return risposta
