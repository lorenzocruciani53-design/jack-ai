"""Quello che Jack ha gia' mandato in questa chat non si manda due volte (26/12/2026).

Con un'AI vera, il treno storico: al primo giro i posti erano prenotati, col loro codice, e in fondo Jack ha chiesto «Tutto a posto?». «Sì, prenota pure»: e' ripartita la richiesta di prima, il modulo e' stato
riempito da capo, e la risposta era «Non riesco a completare la prenotazione». La seconda non e' partita solo per caso.

spedito(), premuto():  un sito, o un programma, ha preso quello che ha mandato: si tiene che pulsante era, che cosa ha risposto e com'era il modulo (dei dati solo un'impronta). Resta in memoria, per chat, qualche ora;
risposta():            a un «sì» che non chiede altro si risponde subito che e' gia' fatto;
nota():                in tutti gli altri «sì», l'AI sa che cosa e' gia' partito;
fermo():               sta per premere lo stesso pulsante, con gli stessi dati, e nessuno ne ha chiesto un altro.

Gira sul server. Solo regole: se non e' chiaro si tace, e resta tutto com'era."""
from __future__ import annotations

import itertools
import re
import time
from collections import OrderedDict

from . import azioni_pc, elenco_visto, estranei, ha_risposto, pc_pagina, quanti_nel_modulo

MASSIMO_CHAT, PER_CHAT, DURA = 500, 40, 6 * 3600
_FATTI: OrderedDict[tuple, list[dict]] = OrderedDict()
_TURNI = itertools.count(1)
_NON_ANDATA = ("Errore", "NON ", "FERMATO", "PAUSA", "SENZA EFFETTO", "L'utente NON", "PREMUTO «")
_CAMPI = ("campo di testo", "area di testo", "menu a tendina")
_SI = ("casella", "scelta")
FERMO = "NON PREMUTO: e' gia' fatto."   # ragionamento: non e' un intoppo da aggirare


def _chat(stato: dict) -> tuple:
    return str(stato.get("username") or ""), str(stato.get("conv_id") or "")


def _turno(stato: dict) -> int:
    """Una risposta di Jack: le cose fatte nella stessa risposta, e quelle fatte in una di prima."""
    if not stato.get("turno_suo"):
        stato["turno_suo"] = next(_TURNI)
    return stato["turno_suo"]


def _detto(testo) -> str:
    return " ".join(str(testo or "").split("\n\n[Nota automatica")[0].split())[:300]


def _di(chat: tuple) -> list[dict]:
    """Quello che in questa chat e' gia' partito, dal piu' vecchio."""
    adesso = time.time()
    buoni = [r for r in _FATTI.get(chat) or [] if adesso - r["quando"] < DURA] if chat[1] else []
    if chat in _FATTI:
        if buoni:
            _FATTI[chat] = buoni
        else:
            del _FATTI[chat]
    return buoni


def _valori(elenco: dict, righe=()) -> dict:
    """Com'e' il modulo: {il campo: l'impronta di quello che c'e' dentro}. I dati dell'utente non restano in memoria."""
    fuori = {pc_pagina.corto(v[1]): hash(pc_pagina.piano(v[2])) for v in elenco.values() if v[0] in _CAMPI and v[1] and v[2] and not ha_risposto._e_un_filtro(v[1])}
    fuori |= {f"{v[0]}: {pc_pagina.corto(v[1])}": hash(pc_pagina.piano(v[2])) for v in elenco.values() if v[0] in _SI and v[1]}
    if righe:
        fuori["le righe scelte"] = hash("\n".join(sorted(pc_pagina.piano(r) for r in righe)))
    return fuori


def _segna(stato: dict, r: dict) -> None:
    chat = _chat(stato)
    if not chat[1]:
        return
    _FATTI[chat] = [*_di(chat), r][-PER_CHAT:]
    _FATTI.move_to_end(chat)
    while len(_FATTI) > MASSIMO_CHAT:
        _FATTI.popitem(last=False)


def _righe(dice) -> list[str]:
    """Quello che ha risposto, dalla riga che dice «fatto» in poi: tre righe bastano per ritrovarlo («Posti prenotati», «Prenotazione TS-417»)."""
    dette = [" ".join(str(r).split()) for r in dice]
    da = next((i for i, r in enumerate(dette) if ha_risposto.accettato(r)), 0)
    return [r[:120] for r in dette[da:] if len(r) > 2][:3]


def spedito(stato: dict, a: dict, bottone: str, elenco: dict, nuove: list[str], adesso: dict) -> None:
    """Il sito ha preso il modulo («Posti prenotati»). elenco: la pagina prima di premere; adesso: quella dopo."""
    if not any(ha_risposto.accettato(r) for r in nuove) or any(ha_risposto.dice_di_no(r) for r in nuove) or ha_risposto.di_contorno(stato, bottone):   # «Grazie» e, sotto, «Siamo al completo»: nel dubbio non e' fatto
        return
    _segna(stato, {"quando": time.time(), "turno": _turno(stato), "detto": _detto(estranei._richiesta(stato)), "dove": quanti_nel_modulo._sito(stato, a), "bottone": bottone[:80], "dice": _righe(nuove), "valori": _valori(elenco),
                   "ancora": any(v[0] == "pulsante" and v[1] and ha_risposto.finale(v[1]) and not ha_risposto.di_contorno(stato, v[1]) for v in adesso.values())})


def premuto(stato: dict, nome: str, a: dict, esito: str, elenco: dict, righe=()) -> None:
    """Lo stesso, nella finestra di un programma: «Registra» premuto, e il programma non si e' lamentato."""
    bottone = pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))
    if (nome != "pc_clicca_elemento" or not elenco or a.get("testo") or a.get("doppio") or str(esito).startswith(_NON_ANDATA) or "SENZA EFFETTO" in str(esito)[:300] or not ha_risposto.finale(a.get("nome"))
            or ha_risposto.di_contorno(stato, bottone) or stato.get("rifiutato") or stato.get("senza_conferma")):
        return
    dette = ha_risposto._risposte(esito)
    if any(ha_risposto.si_lamenta(d) and not ha_risposto.accettato(d) for d in dette) or not (valori := _valori(elenco, righe)):
        return
    _segna(stato, {"quando": time.time(), "turno": _turno(stato), "detto": _detto(estranei._richiesta(stato)), "dove": "", "bottone": bottone[:80], "dice": _righe(dette) if any(map(ha_risposto.accettato, dette)) else [], "valori": valori,
                   "ancora": False})


# ---------------------------------------------------------------- che cosa sta dicendo l'utente

_ASSENSO = frozenset("si sì sí ok okay va bene certo certamente esatto esattamente perfetto ottimo giusto corretto confermo confermato procedi vai avanti fallo falla falli fai dai benissimo "
                     "yes yeah yep sure fine good great perfect right correct ahead confirmed ja genau richtig passt gut perfekt oui parfait d'accord bon vale bien perfecto correcto adelante sim certo perfeito correto pode".split())
_FA = re.compile(r"(?:prenot|conferm|invi|mand|registr|salv|iscriv|ordin|book|send|submit|confirm|save|order|buch|send|schick|bestell|speicher|bestätig|réserv|envo|enregistr|command|reserv|envi|guard|pid|encomend|proced|procé)[^\W\d_]{0,12}")
_DI_CONTORNO = frozenset("pure così cosi tutto tutta a posto grazie mille per favore piacere jack subito adesso ora è e' e mi sta me lo la li le tu allora come detto quindi "
                         "please go do it that's thats that is all looks thanks thank you now so then the everything's bitte danke mach das ist es alles so in ordnung los c'est merci vas-y vas y tout est s'il te plaît plait "
                         "está esta todo gracias por favor lo hazlo tudo bem obrigado obrigada assim isso está".split())
_CON_L_ACCENTO = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)?['’]?")


def solo_un_si(detto) -> bool:
    """«Sì», «ok, procedi», «sì, prenota pure»: un sì, senza niente di nuovo. «Sì, ma siamo in 5», «sì, un'altra» no."""
    t = _detto(detto).lower().replace("’", "'")
    parole = _CON_L_ACCENTO.findall(t)
    if not 0 < len(parole) <= 9 or re.search(r"\d|\?", t):
        return False
    si = [p in _ASSENSO or bool(_FA.fullmatch(p)) for p in parole]
    return any(si) and all(s or p in _DI_CONTORNO for s, p in zip(si, parole, strict=True))


def _da_il_via(detto) -> bool:
    """«Sì, prenota pure», «procedi»: vuole che si faccia. «Sì, grazie» no."""
    return any(_FA.fullmatch(p) or p in ("fallo", "falla", "falli", "fai", "vai", "avanti", "ahead", "do", "mach", "adelante", "vas-y", "pode") for p in _CON_L_ACCENTO.findall(_detto(detto).lower().replace("’", "'")))


_UN_ALTRO = re.compile(r"\b(?:altr[oaie]|un altr[oa]|anche|pure (?:per|il|la|a)|di nuovo|nuov[oaie]|second[oaie]|ancora un\w{0,2}|rif[aà]\w{0,8}|rimand\w{0,8}|ripet\w{0,8}|riprov\w{0,8}|ripren\w{0,8}|un['’ ]?altra volta|la stessa cosa|lo stesso|poi|dopo|prossim\w{1,3}|successiv\w{1,3}|"
                       r"(?:due|tre|\d) volte|identic[oaie]|ugual[ei]|duplic\w{0,6}|raddoppi\w{0,6}|(?:ne|ce ne|me ne) (?:voglio|vogliamo|vogliono|serv\w{1,6}|occorr\w{1,6}) (?:due|tre|\d)|"   # «me ne servono due, fanne una identica», «prenotalo due volte» (27/12/2026)
                       r"(?:prenota|ordina|prendi|manda|invia|iscrivi|registra|aggiungi|metti|riserva|fan|famme)ne (?:due|tre|\d)|twice|"
                       r"rest(?:o|a|ante|anti|ano)|rimanent\w{1,2}|another|again|one more|new|second|next|other|also|too|rest|noch|nochmal\w{0,2}|neue\w?|weitere\w?|andere\w?|zweite\w?|auch|encore|autre\w?|nouve(?:au|lle)\w?|deuxième|aussi|"
                       r"otr[oa]s?|de nuevo|nuev[oa]s?|segund[oa]|también|outr[oa]s?|de novo|nov[oa]s?|também)\b", re.I)
_NON_FINITO = re.compile(r"\b(?:non (?:riesco|posso|ci riesco)\b|can't|cannot|unable to|kann (?:es |das |ich )?nicht|ne (?:peux|parviens)|no (?:puedo|consigo)|não (?:posso|consigo)|non (?:sono|ci sono) riuscit\w|non (?:ho|è stato) (?:potuto|possibile)|manca(?:no)?\b|resta(?:no)? da|devo ancora|non ancora|couldn't|could not|still (?:need|have) to|missing|noch nicht|fehlt|pas encore|il manque|todavía no|falta(?:n)?|ainda não)", re.I)
# «Tutto a posto?», «Ti torna?», «Is that right?»: chiede se quello che ha fatto va bene.
_VA_BENE = re.compile(r"(?:^|[.!:;,\n»\)*])\s{0,3}(?:(?:e|ma|allora|quindi)\s)?(?:(?:è|e'|sembra|ti sembra|risulta|ti risulta|fammi sapere se è|dimmi se è|confermi che è|confermi che sia|i dati sono|ti|is|are|does|ist|sind|est-ce que|está|es|¿)\s{0,2}){0,2}"
                      r"(?:tutto (?:a posto|ok|okay|bene|corretto|giusto|chiaro|in ordine|torna)|(?:a posto|ok|okay|corretto|corretti|giusto|giusti)(?: così| cosi| tutto)?|(?:ti )?va (?:tutto )?bene(?: così| cosi)?|torna(?: tutto)?|confermi|quello che (?:volevi|cercavi|ti serviva)|d'accordo|"
                      r"(?:that|this|it|everything|all)(?: (?:all|look|looks|is|sound|sounds))?(?: (?:good|right|correct|ok|okay|fine|set|in order))?|all (?:good|set|right|ok)|ok(?:ay)? (?:for you|with you|like this)|"
                      r"alles (?:in ordnung|klar|gut|richtig|ok)|(?:das )?(?:so )?(?:in ordnung|richtig|passt(?: das| alles)?(?: so)?|stimmt (?:das|alles)(?: so)?)|"
                      r"(?:tout est |c'est |ça )(?:bon|correct|en ordre|te va|vous va|va)(?: comme ça)?|(?:todo |está |así )?(?:todo )?(?:bien|correcto|en orden)(?: así)?|te parece bien|(?:está )?tudo (?:bem|certo|correto|ok)|(?:está )?(?:bem|certo|correto)(?: assim)?)\s{0,2}\?\W{0,6}$", re.I)
_GENERICHE = frozenset("vuoi voglio procedo procediamo procedere posso devo confermi confermo conferma confermare davvero adesso subito quindi allora modulo dati tuoi sito pagina programma richiesta tutto questo questa quello quella così posti posto persone "
                       "come richiesto definitivamente completare completo completi concludere concludo finire finisco with want should shall proceed form data site page program request this that everything sure your "
                       "soll möchtest willst formular daten seite das jetzt veux dois formulaire données page site quieres debo formulario datos página sitio queres devo formulário dados".split())


def _ultima_domanda(testo) -> str:
    """La domanda con cui Jack ha chiuso, "" se non ha chiuso con una domanda."""
    from . import dopo_la_domanda   # solo qui: e' lui che chiama questo file
    t = dopo_la_domanda.coi_pulsanti(testo).strip()
    fine = t.rstrip("»”\")*_ ")
    if not fine.endswith("?"):
        return ""
    return re.split(r"(?<=[.!?\n])\s", fine[-400:])[-1]


def _chiede_di_questo(domanda: str, r: dict) -> bool:
    """«Vuoi che prenoti i posti?», e i posti li ha gia' prenotati. «Vuoi che prenoti il ritorno?» no: del ritorno qui non c'e' niente."""
    if _UN_ALTRO.search(domanda):
        return False
    parole = [p for p in re.findall(r"[^\W\d_]{4,}|\d+", pc_pagina.piano(domanda)) if p not in _GENERICHE]
    note = pc_pagina.piano(" ".join([r["bottone"], r["dove"], *r["dice"], *r["valori"]]))
    return bool(parole or re.search(r"(?i)\bproced|\bconferm|\bproceed|\bconfirm", domanda)) and all(p[:5] in note for p in parole)


def _di_prima(chat: tuple, ultimo_messaggio) -> list[dict]:
    """Quello che e' partito nella risposta appena prima di questo messaggio."""
    detto = _detto(ultimo_messaggio)
    return [r for r in _di(chat) if detto and r["detto"] == detto]


def _finito(ultima) -> bool:
    return not _NON_FINITO.search(pc_pagina.piano(str(ultima or "")[-1500:]))


def a_posto(chat: tuple, detto, ultimo_messaggio, ultima) -> list[dict]:
    """L'utente dice solo di si', e quello di cui parla la domanda di Jack e' gia' fatto: che cosa. [] = si va avanti come sempre."""
    if not solo_un_si(detto) or not (domanda := _ultima_domanda(ultima)) or not _finito(ultima) or not (fatti := _di_prima(chat, ultimo_messaggio)) or fatti[-1]["ancora"]:
        return []
    return fatti if _VA_BENE.search(domanda) and not _UN_ALTRO.search(domanda) or _chiede_di_questo(domanda, fatti[-1]) else []


_FRASI = {
    "it": ("Bene, è già fatto: {chi} ha risposto {dice}.", "Bene, è già fatto: «{b}» l'ho premuto nella risposta di prima.", " Non l'ho ripetuto, così non risulta due volte.", "il sito", "il programma", "«{}»"),
    "en": ("Good, it's already done: {chi} answered {dice}.", "Good, it's already done: I pressed “{b}” in my previous answer.", " I didn't repeat it, so it won't be there twice.", "the site", "the program", "“{}”"),
    "de": ("Gut, das ist schon erledigt: {chi} hat geantwortet: {dice}.", "Gut, das ist schon erledigt: „{b}“ habe ich in der vorigen Antwort gedrückt.", " Ich habe es nicht wiederholt, damit es nicht doppelt vorkommt.", "die Seite", "das Programm", "„{}“"),
    "fr": ("Bien, c'est déjà fait : {chi} a répondu {dice}.", "Bien, c'est déjà fait : j'ai appuyé sur « {b} » dans la réponse précédente.", " Je ne l'ai pas refait, pour que ça n'y soit pas deux fois.", "le site", "le programme", "« {} »"),
    "es": ("Bien, ya está hecho: {chi} ha respondido {dice}.", "Bien, ya está hecho: he pulsado «{b}» en la respuesta anterior.", " No lo he repetido, así no queda dos veces.", "la página", "el programa", "«{}»"),
    "pt": ("Certo, já está feito: {chi} respondeu {dice}.", "Certo, já está feito: carreguei em «{b}» na resposta anterior.", " Não repeti, para não ficar duas vezes.", "o site", "o programa", "«{}»"),
}


def _racconta(fatti: list[dict], lingua: str, ripetere: bool) -> str:
    con, senza, basta, sito, programma, tra = _FRASI[lingua]
    dette = [r for r in fatti if r["dice"]]
    if not dette:
        return senza.format(b=fatti[-1]["bottone"]) + (basta if ripetere else "")
    dice = "; ".join(dict.fromkeys(tra.format(" · ".join(r["dice"])[:220]) for r in dette[-4:]))
    return con.format(chi=sito if dette[-1]["dove"] else programma, dice=dice) + (basta if ripetere else "")


def risposta(username: str, conv_id: str, detto, ultimo_messaggio, ultima, lingua: str = "it") -> str:
    """La risposta a «Sì, prenota pure», quando i posti sono gia' prenotati. "" = ci pensa l'AI."""
    if lingua not in _FRASI or not (fatti := a_posto((str(username or ""), str(conv_id or "")), detto, ultimo_messaggio, ultima)):
        return ""
    return _racconta(fatti, lingua, _da_il_via(detto) or not _VA_BENE.search(_ultima_domanda(ultima)))


# «Fatto. C'è qualcos'altro che ti serve?», «sì»: che cosa gli serve non l'ha ancora detto. Preso per un «vai avanti», con un'AI vera ha creato una seconda chiave, e al posto di quella giusta ne ha messa una inventata (31/12/2026).
_SI_E_BASTA = re.compile(r"\W{0,4}(?:s[iì]|sí|yes|yeah|yep|sure|ja|oui|sim|certo|claro)(?:\W{1,3}(?:s[iì]|grazie|jack|certo|ok|procedi|vai|va bene|pure|thanks|please|danke|bitte|merci|gracias|obrigad[oa])){0,6}\W{0,6}", re.I)
_DIMMI = {"it": "Dimmi pure: che cosa ti serve?", "en": "Go ahead: what do you need?", "de": "Sag mir einfach, was du brauchst.", "fr": "Dis-moi : de quoi as-tu besoin ?", "es": "Dime: ¿qué necesitas?", "pt": "Pode falar: do que você precisa?"}


# «Vuoi che lo apro davanti a te, o che aggiunga qualcos'altro?» invece propone una cosa vera: di cortesia e' solo una domanda fatta tutta di queste parole.
_DI_CORTESIA = frozenset("c ce è e c'è c'e' altro altra altre qualcosa qualcos cosa cose che ti te mi serve servono occorre posso puoi fare farti faccia far fai per vuoi vorresti desideri hai bisogno di d cui aiutarti aiuto aiuti con in su sul questo oggi adesso ora ancora da qui pc computer jack "
                         "queste questi questa quelle quelli quella quel foto immagini file files cartella cartelle documento documenti foglio fogli tabella lista elenco lavoro nel nella nei nelle sulla sui sulle il la i le gli "
                         "o oppure appunti nota note foglietto lettera contratto excel word pdf dati conti lo l un una "
                         "is are there anything something else you your need can could i help with do for would like me to want today now other things that "
                         "brauchst du noch etwas sonst was kann ich für dich tun gibt es möchtest dir helfen soll as tu t il a besoin autre chose puis je faire pour toi veux que fasse quelque y qu "
                         "necesitas algo más puedo hacer por ti quieres haga hay ayudarte otra en precisa mais alguma coisa outra fazer você quer há de".split())


def solo_cortesia(ultima) -> bool:
    """«C'è qualcos'altro che ti serve?»: non propone niente."""
    return azioni_pc.offre_altro(ultima) and all(p in _DI_CORTESIA for p in re.findall(r"[^\W_]+", _ultima_domanda(ultima).lower()))


def vuole_altro(detto, ultima, lingua: str = "it") -> str:
    """«Ti serve altro?», «sì»: si chiede che cosa, senza AI e senza rifare niente. "" = ci pensa l'AI."""
    return _DIMMI.get(lingua, "") if _SI_E_BASTA.fullmatch(_detto(detto)) and solo_cortesia(ultima) else ""


def _ne_offre_un_altro(ultima) -> bool:
    """«Vuoi che prenoti anche domenica?» si'. «C'è qualcos'altro che ti serve?» e' cortesia: non c'e' un altro lavoro."""
    return bool(_UN_ALTRO.search(_ultima_domanda(ultima))) and not solo_cortesia(ultima)


_DICE_GIA = re.compile(r"\bgi[aà]\s+(?:stat[oaie]\s+)?\w{2,20}[ts][oaie]\b|\balready\s+(?:been\s+)?(?:done|did|\w{2,20}ed|set|sent|made)\b|\bschon\s+(?:erledigt|gemacht)\b|\bdéjà\s+(?:été\s+)?(?:fait|\w{2,20}[ée]e?s?)\b", re.I)
_DI_SOLDI = re.compile(r"\b(?:pag[ao]\w*|bonific\w*|vers\w*|acquist\w*|compr\w*|paid|pay\w*|bought|bezahl\w*|pay[ée]\w*|achet\w*)\b", re.I)


def lo_dice(stato: dict, risposta) -> bool:
    """«L'ho già fatto prima: ho creato la chiave e l'ho messa sul server», e nella risposta di prima era partito davvero: e' vero, anche se adesso ha solo guardato. Mandato indietro, ne creava un'altra."""
    if not isinstance(risposta, str) or not _DICE_GIA.search(risposta[:3000]) or _DI_SOLDI.search(risposta[:3000]):   # di un pagamento non si crede mai a una parola
        return False
    detti = [(chi, t) for chi, t in stato.get("detti_prima") or [] if isinstance(t, str)]
    ultima, suo = next((t for chi, t in reversed(detti) if chi == "assistant"), ""), next((t for chi, t in reversed(detti) if chi == "user"), "")
    detto = estranei._richiesta(stato)
    return bool(suo) and (solo_un_si(detto) or _ripete(detto, suo)) and not _ne_offre_un_altro(ultima) and bool(_di_prima(_chat(stato), suo))


def _ripete(detto, prima) -> bool:
    """«Sì sì, metti tutto come c'è scritto nella lettera!», e i cinque giochi della lettera li ha appena registrati: ogni parola che conta c'era gia' nella richiesta di prima. Senza saperlo un'AI vera ha creato una
    cartella «Scaffale D» sul Desktop e ha provato cinque volte a scriverci dentro (27/12/2026)."""
    t = _detto(detto).lower().replace("’", "'")
    parole = _CON_L_ACCENTO.findall(t)
    if not 1 < len(parole) <= 16 or parole[0] not in _ASSENSO or re.search(r"\d|\?|\b(?:ma|per[oò]|tranne|solo|but|only|except|aber|mais|pero)\b", t) or _UN_ALTRO.search(t):
        return False
    di_prima = pc_pagina.piano(str(prima or "")[:4000])
    return all(re.search(rf"\b{re.escape(p[:5])}", di_prima) for p in re.findall(r"[^\W\d_]{4,}", pc_pagina.piano(t)) if p not in _GENERICHE and p not in _ASSENSO and p not in _DI_CONTORNO and p not in ("come", "quello", "quelli", "quelle", "sono", "della", "delle", "nella", "nelle", "anch", "ecco"))


def nota(username: str, conv_id: str, detto, ultimo_messaggio) -> str:
    """Per l'AI, quando l'utente dice di si' a un'altra cosa: che cosa e' gia' partito, da non rifare."""
    if not (solo_un_si(detto) or _ripete(detto, ultimo_messaggio)) or not (fatti := _di_prima((str(username or ""), str(conv_id or "")), ultimo_messaggio)):
        return ""
    fatte = "; ".join(f"«{r['bottone']}»" + (f" su {r['dove']}" if r["dove"] else "") + (f", e ha risposto «{' · '.join(r['dice'])[:200]}»" if r["dice"] else "") for r in fatti[-4:])
    return f"\n\nGIA' FATTO nella risposta di prima (visto dall'app): hai premuto {fatte}. Questo non si rifa': fai solo quello che l'utente ha accettato adesso. Se della sua richiesta non manca niente, non usare strumenti: rispondi che e' gia' tutto a posto, e che cosa c'e'."


# ---------------------------------------------------------------- sta per rifarlo

def _uguale(r: dict, adesso: dict, almeno: int) -> bool:
    """Gli stessi dati di quella volta: nessun campo diverso, e abbastanza campi per dirlo."""
    comuni = r["valori"].keys() & adesso.keys()
    pieni = [c for c in comuni if not c.startswith(_SI)]
    return len(pieni) >= min(almeno, max(1, sum(not c.startswith(_SI) for c in r["valori"]))) and all(r["valori"][c] == adesso[c] for c in comuni)


# «Adesso prenotami il campo domenica 10 alle 10», dopo quello di sabato: il giorno si sceglie con un link, nel modulo restano nome e telefono, e sembravano «gli stessi dati» (27/12/2026).
# I numeri contano solo se sono un giorno o un'ora: «sì, prenota per 4 persone», dopo «siamo in quattro», e «conferma per sabato sera» sono la stessa prenotazione, e prenderle per un'altra ne faceva partire due.
_GIORNO = r"lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|monday|tuesday|wednesday|thursday|friday|saturday|sunday"
_MESE = r"genn|febb|marz|apri|magg|giug|lugl|agos|sett|otto|nove|dice|janu|marc|may|june|july|augu|octo|dece"
_QUANDO = re.compile(rf"\b({_GIORNO}|oggi|domani|dopodomani|stamattina|stasera|stanotte|pranzo|cena|lunch|dinner|today|tomorrow|tonight)\b|\b(?:alle|ore|all['’]|dalle|at|il|{_GIORNO})\s?(\d{{1,2}})\b(?! (?:person|post|ospit|adult|bambin|bigliett|people))|\b(\d{{1,2}})(?=[/:.]\d|\s(?:{_MESE}))")


def _altro_giorno(prima: str, adesso: str) -> bool:
    """Adesso nomina un giorno, un'ora o un numero che nella richiesta di quella volta non c'era: e' un'altra prenotazione, anche se i campi del modulo sono gli stessi."""
    dice = lambda t: {y.lstrip("0") for x in _QUANDO.findall(pc_pagina.piano(t)) for y in x} - {""}   # noqa: E731
    return bool(dice(adesso) - dice(prima))


def fermo(stato: dict, nome: str, a: dict) -> str:
    """Sta per premere «Prenota i posti», e quella prenotazione l'ha gia' fatta. "" = si preme."""
    if nome not in ("pc_browser_clicca", "pc_clicca_elemento") or a.get("testo") or not ha_risposto.finale(a.get("nome")) or stato.get("modo") == "piano" or not (fatti := _di(_chat(stato))):
        return ""
    sito, bottone = nome == "pc_browser_clicca", pc_pagina.corto(pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome"))))
    dove = quanti_nel_modulo._sito(stato, a) if sito else ""
    suoi = [r for r in fatti if bool(r["dove"]) == sito and r["dove"] == dove and pc_pagina.corto(r["bottone"]) == bottone]
    if not suoi or sito and not dove:
        return ""
    elenco, turno, detto = elenco_visto._elenco(stato, nome, a), _turno(stato), estranei._richiesta(stato)
    righe = [elenco_visto.crude(stato, nome, a).get(n, "") for n in elenco_visto.righe_scelte(stato, nome, a)] if not sito else ()
    adesso, prima = _valori(elenco, righe), [(chi, t) for chi, t in stato.get("detti_prima") or [] if isinstance(t, str)]
    ultima, suo = next((t for chi, t in reversed(prima) if chi == "assistant"), ""), next((t for chi, t in reversed(prima) if chi == "user"), "")
    si = solo_un_si(detto)
    uguale = lambda r: si or r["detto"] == _detto(detto)   # noqa: E731   «Rigenera», o la stessa frase mandata un'altra volta
    if _UN_ALTRO.search(_detto(detto)) or si and _ne_offre_un_altro(ultima):
        return ""
    if si and (gia := a_posto(_chat(stato), detto, suo, ultima)) and suoi[-1] in gia:
        r = suoi[-1]
    elif not (r := next((r for r in reversed(suoi) if r["turno"] != turno and (sito or uguale(r)) and _uguale(r, adesso, 1 if uguale(r) else 3) and (uguale(r) or not _altro_giorno(r["detto"], _detto(detto)))
                         or r["turno"] == turno and sito and not r["ancora"] and not re.match(r"(?:aggiung|add)", bottone) and _uguale(r, adesso, 3)), None)):
        return ""
    stato["gia_concluso"] = r
    for k in ("moduli_a_meta", "da_premere", "premuto_e_non_letto"):
        stato.pop(k, None)
    stato["concluso"] = True
    quando = "poco fa, in questa stessa risposta" if r["turno"] == turno else "in una risposta di prima"
    return (f"{FERMO} «{r['bottone']}» l'hai gia' mandato {quando}, con gli stessi dati" + (f", e {'il sito' if sito else 'il programma'} ha risposto «{' · '.join(r['dice'])[:240]}»" if r["dice"] else "")
            + ". Premerlo ancora vuol dire farlo due volte. Rispondi all'utente che e' gia' fatto, con quello che ha risposto; se ne vuole un altro uguale te lo dice lui.")


def verita(stato: dict, risposta: str) -> str:
    """L'app non gliel'ha fatto rifare, e la risposta parla come se non fosse fatto («Non riesco a completare la prenotazione»)."""
    r = stato.get("gia_concluso")
    if not r or not isinstance(risposta, str) or re.search(r"(?i)\b(?:gi[aà]|already|schon|bereits|déjà|deja|ya|já)\b", risposta):
        return risposta
    if solo_un_si(estranei._richiesta(stato)) or _NON_FINITO.search(pc_pagina.piano(risposta)) or not risposta.strip():
        from . import note_tradotte   # solo qui: quasi nessuna risposta ci arriva
        prima = next((t for chi, t in reversed(stato.get("detti_prima") or []) if chi == "assistant" and isinstance(t, str)), "")
        return _racconta([r], note_tradotte._che_lingua(f"{risposta}\n{prima[:600]}") or "it", True)
    return f"{risposta.rstrip()}\n\nAttenzione: era già fatto, e non l'ho ripetuto."
