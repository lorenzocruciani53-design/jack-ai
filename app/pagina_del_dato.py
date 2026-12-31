"""«C'è una pagina Orari. Procedo?», «gli orari sono nella sezione Orari del sito», «ho aperto il sito: dal menu si arriva ai biglietti»: la risposta non c'era, e la pagina che la dice stava li' davanti (29/12/2026).

Quella pagina la apre l'app, e l'AI risponde con quello che c'e' scritto dentro.
- manca():   voleva un prezzo, un orario, un telefono, e nella risposta non c'e'; o la risposta dice in che pagina sta la cosa e si ferma li'. La nota col passo gia' scritto, "" se va bene cosi';
- dillo():   la pagina era li' davanti e l'AI non l'ha detto lo stesso: le righe del sito che lo dicono le mette l'app;
- _quale():  fra i collegamenti mai aperti, quello che ha nominato, quello che di solito si chiama cosi' («Tariffe» per un prezzo), o quello che somiglia di piu' alla richiesta.
Si apre solo quello che fa vedere: «Prenota», «Acquista biglietti», «Accedi» no. Con un modulo a meta', o quando nella pagina tocca all'utente, non si va via.
Per un caso nuovo: prima la frase in tests/test_pagina_del_dato.py."""
from __future__ import annotations

import collections
import itertools
import re

from . import al_posto_suo, basta_cosi, cerca_bene, cerco_ancora, estranei, fine_lavoro, lavoro_pc, lo_fa_jack, pc_pagina, tappe, voci_che_mostrano
from .lo_fa_jack import _I, _liscio

QUANTE = 3   # pagine aperte cosi' in una richiesta

# Come si chiama di solito la pagina di un sito dove sta quel dato.
_DI_SOLITO = {k: re.compile(rf"\b(?:{v})\b", _I) for k, v in {
    "prezzo": r"bigliett\w+|tariff\w+|prezz\w+|listin\w|cost[oi]|quanto costa|abbonament\w+|pian[oi]|tickets?|admission|pricing|prices?|rates?|fees?|plans?|entradas?|precios?|tarifas?|billets?|billetterie|tarifs?|prix|preise?|eintritt\w*|ingressos?|bilhetes?|precos?",
    "orari": r"orari\w?|apertur\w+|programmazione|calendario|(?:pianifica |organizza |prepara )?(?:la )?(?:tua )?visita|visitare|visitaci|hours|opening|(?:show)?times?|timetables?|schedules?|(?:plan )?(?:your )?visit|horarios?|horaires?|offnungszeiten|zeiten|besuch\w*",
    "scadenza": r"band[oi]|avvis[oi]|concors[oi]|scadenz\w+|iscrizion\w+|ammission\w+|deadlines?|dates?|apply|calls?|convocatorias?|fristen|editais",
    "telefono": r"contatt\w+|recapit\w+|telefon\w+|chi siamo|dove siamo|sed[ei]|assistenza|contacts?|contact us|about(?: us)?|contactos?|kontakte?|contatos?|impressum",
    "indirizzo": r"contatt\w+|recapit\w+|dove siamo|dove trovarci|come (?:arrivare|raggiungerci|trovarci)|sed[ei]|mappa|negoz\w+|contacts?|contact us|locations?|find us|getting here|directions|stores?|donde estamos|como llegar|contactos?|nous trouver|kontakte?|anfahrt|standorte?|onde estamos|contatos?"}.items()}
# «Orari e tariffe», «Info e contatti», «Biglietti del museo» sono pagine di un sito. «Verdolini Biglietti» e' un concerto, «Agriturismo Verdolini con piscina» un posto: quelli si scelgono, non si aprono a caso (visto con le risposte vere, 29/12/2026).
_PAROLE_DI_PAGINA = re.compile(r"\b(?:e|ed|o|a|di|del|dei|degli|della|delle|dell|d|da|dal|dalla|per|la|le|il|lo|l|i|gli|un|una|al|alla|in|su|con|nostr[oiae]|nostri|tu[oaei]|tuoi|vostr[oiae]|tutt[oiae]|info\w*|util[ei]|chiusur\w*|online|museo|musei|mostr[ae]|sito|event[io]|offert[ae]|novita|home|menu|news|blog|serviz[io]|prodott[io]|catalogo|"
                               r"negozi\w?|cinema|teatr\w+|giorni|giornalier\w|settimanal\w|oggi|and|or|the|our|your|of|for|to|us|open|museum|store|shop|all|today|daily|y|de|los|las|el|et|les|des|nos|und|unsere?|der|die|das|os|as|do|da|dos)\b", _I)
_UNA_PAGINA = r"(?:pagin[ae]|sezion[ei]|voc[ei]|sched[ae]|menu|link|area|tab|pages?|sections?|paginas?|seccion|rubrique|seite|bereich|secao)"
_SI_APRE = ("link", "scheda", "voce di menu", "pulsante", "voce di elenco")
_DICE_DOVE = re.compile(r"\b(?:l[aeio]|li|si|ci|vi)\s(?:trov|ved|legg|consult|controll|verific|scopr)\w*|\b(?:trov|ved|legg|consult|controll|verific|scopr|visit|apr|guard|clicc|prem|vai|c'e|ci sono|ha|sono|sta|stanno|si arriva|porta)\w*\b|\b(?:is|are|has|have|find|see|check|visit|open|listed|available|there)\b|"
                        r"\b(?:tiene|hay|estan?|encuentras?|trouve\w*|sont|est|gibt|findest|hat|tem|estao?|encontra\w*)\b", _I)
_HO_APERTO = re.compile(r"\b(?:ti )?(?:ho|abbiamo) (?:appena |gia )?(?:apert|visitat|caricat|raggiunt|trovat)\w*|\bi(?:'ve| have)? (?:opened|visited|found)\b|\bhe abierto\b|\bj'ai ouvert\b|\bich habe\b[^.!?\n]{0,40}\bgeoffnet\b", _I)


def _nudo(nome) -> str:
    return re.sub(r"[^a-z0-9]+", " ", _liscio(str(nome or ""))).strip()


def e_una_sezione(nome) -> bool:
    """«Orari e tariffe», «Contatti»: il nome di una pagina del sito, e non di una cosa. «**Salute!** – commedia» no."""
    nudo = resto = _nudo(nome)
    for v in (*_DI_SOLITO.values(), _PAROLE_DI_PAGINA):
        resto = v.sub(" ", resto)
    return bool(nudo) and not resto.strip()


def _aperte(stato: dict) -> dict[int, str]:
    """{id della pagina letta: la voce che l'app ha premuto per aprirla}. Il titolo di un sito e' spesso uguale dappertutto, e nelle tappe dopo «Biglietti» si chiama ancora cosi'."""
    nomi, (nome, da), premuti = stato.setdefault("pagine_aperte", {}), stato.get("pagina_del_dato") or ("", -1), stato.get("premuti")
    if nome and (not stato.get("fatti_pc") if premuti is None else pc_pagina.corto(nome) in premuti) and (letta := next((t for t in (stato.get("letti_pc") or ())[max(0, da):] if _TITOLO.search(str(t)[:600])), None)) is not None:
        nomi.setdefault(id(letta), nome)
    return nomi


def _chiuse(stato: dict) -> tuple[int, list[str]]:
    """(la mano, i collegamenti della pagina davanti che non ha mai aperto e che fanno solo vedere). Dai risultati di un motore no: li' si sceglie un sito, e non una pagina."""
    mano, voci = lo_fa_jack._davanti(stato)
    dove = re.sub(r"(?i)^https?://", "", str((stato.get("browser_dove") or {}).get(str(mano)) or ""))
    if not mano or (stato.get("moduli_a_meta") or {}).get(str(mano)) or cerca_bene._MOTORI.match(dove):
        return 0, []
    gia = (stato.get("premuti") or set()) | set(stato.get("pagine_del_dato") or ()) | {pc_pagina.corto(n) for n in _aperte(stato).values()}
    buone = [n for tipo, n in voci if tipo in _SI_APRE and 2 < len(_nudo(n)) <= 60 and pc_pagina.corto(n) not in gia and not fine_lavoro._CONTORNO.match(n.strip()) and not al_posto_suo._FA_QUALCOSA.match(n.strip())
             and voci_che_mostrano.innocuo(n) and not lo_fa_jack._SOLO_SUO.search(lo_fa_jack._SENZA.sub(" ", _liscio(n)))]
    return mano, list(dict.fromkeys(buone))


def _nominate(frase: str, chiuse: list[str]) -> list[str]:
    """Le pagine che la frase chiama per nome: «la pagina Orari», «nel menu c'e' «Biglietti»», «the Hours page»."""
    fra = {_nudo(x) for x in re.findall(r"[«“\"*`]{1,2}([^«»“”\"*`\n]{2,60})[»”\"*`]{1,2}", frase)}
    dentro, fuori = f" {_nudo(frase)} ", []
    for n in chiuse:
        nome = _nudo(n)
        if nome in fra or f" {nome} " in dentro and re.search(rf"\b{_UNA_PAGINA} (?:\w+ ){{0,2}}{re.escape(nome)} | {re.escape(nome)} {_UNA_PAGINA}\b", dentro):
            fuori.append(n)
    return fuori


# «Ho aperto la pagina.», «Qui trovi tutta la programmazione di stasera.», «Sono nella sezione Film.»: parla della pagina, e di quello che voleva non c'e' una parola. Resta solo quello che non e' ne' di contorno ne' gia' nella domanda.
_DI_CONTORNO = re.compile(
    r"\b(?:il|lo|la|i|gli|le|l|un|una|uno|di|del|dello|della|dell|dei|degli|delle|d|a|al|allo|alla|ai|agli|alle|da|dal|dalla|in|nel|nello|nella|nell|nei|nelle|su|sul|sulla|sull|con|per|tra|fra|e|ed|o|che|ci|c|ne|si|ti|te|mi|lo|li|vi|qui|qua|li|dove|ora|adesso|gia|anche|poi|cosi|ecco|fatto|perfetto|certo|"
    r"ok|bene|ho|hai|abbiamo|e|sono|sei|sta|stanno|ha|hanno|appena|apert\w|aprire|apr\w|visitat\w|raggiunt\w|caricat\w|trov\w+|ved\w+|guard\w+|legg\w+|consult\w+|controll\w+|verific\w+|scopr\w+|scorr\w+|clicc\w+|puoi|potrai|basta|mostra|mostrano|elenca|riporta|contiene|comprende|presenta|dice|"
    r"sit[oi]|pagin[ae]|sezion[ei]|sched[ae]|menu|browser|schermo|schermata|link|area|voc[ei]|portale|home|ufficial[ei]|web|pront[oaie]|visibil[ei]|present[ei]|pubblicat\w|riportat\w|indicat\w|richiest\w|giust[oaie]|dedicat\w|programm\w+|palinsesto|cartellone|elenc\w+|lista|orari\w?|dat[ae]|dettagl\w+|informazion\w+|info|tutt\w+|complet\w+|relativ\w+|aggiornat\w+|vari\w?|divers\w|divis\w|giorn\w+|"
    r"oggi|stasera|stanotte|domani|sera|serata|disponibil\w+|attual\w+|corrent\w|cinema|"
    r"the|a|an|of|on|in|at|to|for|and|or|with|is|are|it|its|you|can|i|ve|ll|have|has|just|now|here|there|all|page|pages|section|site|website|tab|open|opened|opening|see|find|check|shows?|showing|lists?|listed|full|complete|schedule|programme|program|times?|today|tonight|tomorrow|done)\b", _I)
_DICE_ALTRO = re.compile(r"\d|\?|```|\bc'e un(?:[ao]\b|\b)(?! ?'? ?(?:\w+ )?(?:pagin|sezion|sched|voce|menu|area|elenco|link|lista))|\btutto il giorno\b|\btutti i giorni\b|\bsempre\b|\bmattin\w+\b|\bpomeriggi\w*\b|\bnotte\b|\bnon\b|\bnessun\w*\b|\bniente\b|\bchius\w+|\bsolo\b|\bprima\b|\bdimmi\b|\bserv\w+\b|\b(?:not|no|none|closed|only|tell me|which)\b|n't\b|\n\s{0,6}(?:[-*•|]|\d{1,2}[.)])\s", _I)
# «Che film danno», «dimmi gli orari», «trovami un corso»: vuole saperlo. «Fammi vedere il sito del museo» vuole la pagina davanti, e «ho aperto la pagina» gli basta.
_VUOLE_SAPERE = re.compile(r"\b(?:quali|quale|quant[oaie]|quando|a che ora|dimmi|dirmi|dicendomi|mi dici|elenca\w*|sapere|trova\w*|cerca\w*|which|what|how much|how many|tell me|find|list)\b|\bche (?!(?:tu|mi|ti|ci|si|lo|la|li|vai|vada|fai|faccia|sia|apr\w+|poi|non)\b)[a-z]{4,}|\bche (?=ora\b)", _I)


# «È gratuita.» a chi chiedeva come funziona la navetta, «Danno Avatar.», «Sì, c'è.»: corte, e dicono tutto. Una parola che avanza passa per contorno solo se si parla della pagina, e se non e' un nome o com'e' la cosa (29/12/2026).
_DELLA_PAGINA = re.compile(r"\b(?:sit[oi]|pagin[ae]|sezion[ei]|sched[ae]|menu|browser|scherm\w+|link|area|portale|home|programm\w+|palinsesto|cartellone|elenc\w+|lista|apert\w|aprire|apro|visitat\w|raggiunt\w|caricat\w|trov\w+|vedere|vedi|qui|qua|ecco|fatto|"
                           r"pages?|section|site|website|tab|open\w*|here|find|see|done|lists?|shows?)\b", _I)
_CHIEDE_SE = re.compile(r"\b(?:se|if|whether|ob|si hay|se ha|s'il)\b", _I)
_E_UN_SI = re.compile(r"\W*(?:si|yes|certo|esatto|giusto|confermo|ja|oui|sim)\b", _I)


def _resto(stato: dict, dentro: str, risposta: str, radici: set) -> int:
    """Quante cose dice, oltre alla pagina: un nome proprio, o com'e' quello che ha chiesto, contano piu' di una parola qualunque."""
    parla = bool(_DELLA_PAGINA.search(dentro))
    casa = _nudo(" ".join(str(u) for u in (stato.get("browser_dove") or {}).values())) if parla else ""   # «sono sul sito di Cineverdolini»: e' il nome del sito
    avanza = [p for p in _DI_CONTORNO.sub(" ", dentro).split() if p[:5] not in radici and not (len(p) > 2 and p in casa)]
    if not avanza:
        return 0
    nomi = {_nudo(n) for n in re.findall(r"(?<=[^\W\d_] )[A-ZÀ-Ý][^\W\d_]+", risposta)}
    return len(avanza) + 2 * any(p in nomi or re.search(rf"\b(?:e|sono|sara|saranno|resta|costa|costano|viene|is|are|it s) {re.escape(p)}\b", dentro) for p in avanza) + 2 * (not parla)


def _vuota(stato: dict, risposta: str) -> bool:
    """Voleva sapere una cosa, e la risposta parla solo della pagina: «ho aperto il sito», «sono nella sezione Film»."""
    sue = _liscio(lo_fa_jack.le_sue_parole(stato))[:700]
    if len(risposta) > 400 or not _VUOLE_SAPERE.search(sue) or _CHE_PAGINE.search(sue) or _DICE_ALTRO.search("\n" + (piatta := _liscio(risposta))) or _E_UN_SI.match(piatta) and _CHIEDE_SE.search(sue):
        return False
    _mano, voci = lo_fa_jack._davanti(stato)
    dentro = f" {_nudo(lavoro_pc._INDIRIZZO.sub(' ', piatta))} "
    for nome in sorted({_nudo(n) for _t, n in voci if 2 < len(_nudo(n)) <= 40}, key=len, reverse=True)[:80]:
        dentro = dentro.replace(f" {nome} ", " ") if e_una_sezione(nome) or re.search(rf"\b{_UNA_PAGINA} (?:\w+ )?{re.escape(nome)} ", dentro) else dentro
    radici = al_posto_suo._radici(sue)
    return _resto(stato, dentro, risposta, radici) <= 1


def _quale(stato: dict, risposta: str, chiuse: list[str], dati, vuota: bool = False) -> str:
    """La pagina dove puo' stare quel dato. "" = non si capisce."""
    chiesto = lavoro_pc._INDIRIZZO.sub(" ", lo_fa_jack.le_sue_parole(stato)[:700])
    radici, nominate = al_posto_suo._radici(chiesto), set(_nominate(risposta[:3000], chiuse))

    def solo_pagina(nome: str) -> bool:
        for v in (*_DI_SOLITO.values(), _PAROLE_DI_PAGINA):
            nome = v.sub(" ", nome)
        return all(p[:5] in radici for p in re.findall(r"[a-z]{2,}", nome))

    def punti(n: str) -> int:
        nome = _nudo(n)
        sue, corto = len(al_posto_suo._radici(n) & radici), len(nome.split()) <= 5
        vale = 3 * (n in nominate and bool(sue or corto)) + 2 * (corto and (vuota and bool(sue) or any(_DI_SOLITO[d.parola].search(nome) for d in dati)) and solo_pagina(nome))   # vuota: «che film danno» e' nella pagina «Film»
        return vale and vale + sue
    migliore = max(chiuse, key=lambda n: (punti(n), -len(n)), default="")
    return migliore if migliore and punti(migliore) else ""


_CHE_PAGINE = re.compile(r"\b(?:che|quali|quante|elenc\w+|tutte|which|what|list)\b[^.!?\n]{0,30}\b(?:pagin[ae]|sezion[ei]|voc[ei]|menu|schede|link|pages?|sections?|tabs?)\b", _I)


def _dice_solo_dove(stato: dict, risposta: str, chiuse: list[str]) -> str:
    """«Il sito ha la sezione Film: li' trovi tutto»: la risposta e' il nome di una pagina, e nient'altro. Se dice anche il resto, quella e' un'indicazione in piu'.
    «Nel menu ci sono Orari, Biglietti e Contatti» le elenca, e «che pagine ha il sito?» voleva proprio quello."""
    if _CHE_PAGINE.search(_liscio(lo_fa_jack.le_sue_parole(stato))[:700]):
        return ""
    una, resto, nomi = [], 0, {_nudo(n) for n in chiuse}
    for f in lo_fa_jack._frasi(risposta):
        liscia, trovate = _liscio(f), _nominate(f, chiuse)
        if trovate and sum(f" {n} " in f" {_nudo(f)} " for n in nomi) > 2:
            return ""
        if trovate and (_DICE_DOVE.search(liscia) or lo_fa_jack._SI_OFFRE.search(liscia) or lo_fa_jack._TOCCA_A_LUI.search(liscia)):
            una += [n for n in trovate if n not in una]
        elif not (_HO_APERTO.search(liscia) or lo_fa_jack._SI_OFFRE.search(liscia) or lo_fa_jack._TOCCA_A_LUI.search(liscia) or lo_fa_jack._NON_CI_E_ARRIVATO.search(liscia) or liscia.rstrip().endswith("?")):
            resto += len(re.findall(r"[a-z0-9]{2,}", liscia))
    return una[0] if len(una) == 1 and resto < 9 else ""


_DILLO = ("(Controllo automatico di Jack, non dell'utente) Hai detto dove sta la cosa, e non hai detto la cosa. {come} L'utente ha chiesto «{chiesto}»: rispondi con i nomi, gli orari e i dati che ci sono scritti, e non con il nome della pagina. "
          "Se li' non c'e', dillo e dai quello che ci si avvicina di piu'.")
_NOTA = ("(Controllo automatico di Jack, non dell'utente) {perche} Nel sito c'e' la pagina «{nome}», e non l'hai aperta. Quello che puoi guardare tu non si lascia all'utente e non si propone: si guarda. Aprila adesso: {fai}. "
         "Poi rispondi con quello che c'e' scritto, intero: l'utente ha chiesto «{chiesto}».")




def manca(stato: dict, risposta) -> str:
    """Prima che la risposta arrivi all'utente: la nota per aprire la pagina che lo dice, "" se va bene cosi'. Il passo lo fa l'app (al_posto_suo.chiamata)."""
    with tappe.come_da_sola(stato):
        return _manca(stato, risposta)


def _quale_altro(stato: dict, risposta: str) -> bool:
    from . import dopo_la_domanda   # solo qui: anche lui guarda le richieste
    return dopo_la_domanda.quale_altro(stato, risposta)


def _manca(stato: dict, risposta) -> str:
    if (not isinstance(risposta, str) or not risposta.strip() or len(stato.get("pagine_del_dato") or ()) >= QUANTE or not stato.get("browser_dove") or not lo_fa_jack._vale(stato) or lo_fa_jack._aspetta_lui(stato) or cerco_ancora.altro_da_fare(stato)
            or stato.get("concluso") or basta_cosi.vuole_un_testo(stato) or _quale_altro(stato, risposta)):
        return ""
    mano, chiuse = _chiuse(stato)
    dati, vuota = _voluti(stato, risposta), lo_fa_jack._cerca_e_basta(stato) and _vuota(stato, risposta)   # quello che ha gia' detto non si cerca piu': _dice_solo_dove e' per le richieste senza un dato che si riconosce («che film danno»)
    nome = "" if not chiuse else _quale(stato, risposta, chiuse, dati, vuota) if dati or vuota else _dice_solo_dove(stato, risposta, chiuse) if lo_fa_jack._cerca_e_basta(stato) and not _voluti(stato, "") else ""
    if not nome:
        return _dilla(stato) if vuota else ""
    stato.setdefault("pagine_del_dato", []).append(pc_pagina.corto(nome))
    stato["pagina_del_dato"] = (nome, len(stato.get("letti_pc") or ()))   # quella letta subito dopo e' lei
    perche = f"L'utente vuole sapere questo: {', '.join(d.parola for d in dati)}. Nella risposta non c'e'." if dati else "Hai detto in che pagina sta, e quello che voleva l'utente non l'hai letto."
    return _NOTA.format(perche=perche, nome=re.sub(r"[«»]", "", nome), fai=lo_fa_jack._da_fare(stato, "pc_browser_clicca", {"mano": mano, "nome": nome}), chiesto=lo_fa_jack._detto(stato))


def _dilla(stato: dict) -> str:
    """La pagina giusta e' aperta, e l'AI dice «sono nella sezione Film»: la legge tutta l'app, se non l'ha letta, e poi si risponde. Una volta sola; se le righe le puo' gia' riportare l'app, nemmeno quella."""
    if stato.get("detto_solo_dove") or _scritto_li(stato, _voluti(stato, "", True))[1]:
        return ""
    stato["detto_solo_dove"] = True
    mano = lo_fa_jack._non_letta(stato)
    come = f"Leggi adesso la pagina intera: {lo_fa_jack._da_fare(stato, 'pc_browser_leggi', {'mano': mano})}." if mano else "La pagina l'hai gia' letta: quello che c'e' scritto e' qui sopra."
    return _DILLO.format(come=come, chiesto=lo_fa_jack._detto(stato))


# ------------------------------------------------------------------ l'ultima difesa: lo dice il sito

RIGHE = 8   # piu' di queste e' una pagina da scegliere, non una risposta
_SOLO_IL_DATO = re.compile(r"(?i)^(?:[\W\d]|euro?|ore|h|dalle|alle|da|a|from|to|am|pm|uhr|chius[oa]|gratis|gratuito){1,60}$")
_TITOLO = re.compile(r"(?i)\bmano \d{1,2}: «([^»\n]{2,200})»")


_IL_SITO = re.compile(r"\((?:https?://)?(?:www\.)?([^/\s()]{3,120})", _I)


_COSE_DI_CINEMA = re.compile(r"\b(?:film|cinemas?|danno|stasera|domani|oggi|sera|vedere|guidami|spettacol\w+|programm\w+|orari\w?|quali|dove|sala|parte|movies?|tonight|shows?)\b")
_CHE_DANNO = re.compile(r"\b(?:film\w*|spettacol\w+|proiezion\w+|concert\w+|movies?|shows?)\b")


def _sue_adesso(stato: dict) -> str:
    """Quello che ha chiesto adesso: a «e a che ora chiude?», dopo «mi dai il telefono», il telefono gliel'ha gia' dato."""
    adesso = _liscio(estranei._richiesta(stato))[:700]
    return adesso if any(d.chiede.search(adesso) for d in cerco_ancora._DATI) else _liscio(lo_fa_jack.le_sue_parole(stato))[:700]


def _voluti(stato: dict, risposta: str, alla_fine: bool = False) -> list:
    """I dati che voleva e che nella risposta non ci sono. alla_fine: si sta per rispondere, e non c'e' piu' tempo di aprire altro."""
    sue, piatta = _sue_adesso(stato), _liscio(re.sub(r"```.*?```", " ", risposta[:12_000], flags=re.S))
    if alla_fine and _CHE_DANNO.search(sue) and (not piatta.strip() or _vuota(stato, risposta)):   # l'AI e' rimasta muta, o ha detto solo dove sta: «che film danno stasera» lo dicono le righe con l'ora
        return [d for d in cerco_ancora._DATI if d.parola == "orari" or d.chiede.search(sue)]
    return [d for d in cerco_ancora._DATI if d.chiede.search(sue) and not d.c_e.search(piatta)]


# Il programma di un cinema, come lo scrive il suo sito (ucicinemas.it, letto il 28/12/2026): il titolo, la trama, «Vai ai dettagli», «2D», «22:10», «Da 7,90 €», «22:40». Le ore da sole non dicono niente: ci va davanti il titolo.
QUANTI_TITOLI = 20
_COL_TITOLO = re.compile(r"^(?:.{2,160}: \d{1,2}[:.]\d{2}(?:, \d{1,2}[:.]\d{2})*|\*\*.{1,120}\*\* – .{4,600})$")
_UN_PROGRAMMA = re.compile(r"\b(?:cinemas?|film|multisala|multiplex|teatro|programmazione|spettacol\w+|showtimes?|kino|cine)\b", _I)
_UN_ORA = re.compile(r"(?<![\d.,:])(?:[01]?\d|2[0-3])[:.][0-5]\d(?![:.,]?\d|\s?(?:€|euro?\b))")
_ETICHETTA = re.compile(r"(?i)^\W{0,3}(?:orari\w?|ore|spettacol[oi]|proiezion[ei]|inizio|h|alle|showtimes?|times?)\s?:?\s+(?=\d)")
# Com'e' la proiezione: «2D», «XL - INFINITY VISION», «sottotitoli ITA», «Lingua originale». Una riga fatta solo di queste parole non e' un titolo; «Infinity Vision – Dune» e «(Lingua Originale) Dune» si'.
_UN_FORMATO = (r"(?:(?:sala|screen)\s?\w{1,12}|[234]d|[48]k|hfr|imax|4dx|xl|xxl|i-?sense|screenx|luxe|vip|standard|dolby|atmos|infinity|4\s?senses?|(?-i:IT|it|En)|ita|italian[oa]|en|eng|english|inglese|hi|hindi|vos?t?|v\.\s?o\.?|original[ei]?|originalversion|doppiat[oa]|"
               r"sottotitol(?:i|at[oa])|sub|subtitle[sd]|audio|lingua|versione|lingue)(?!\w)")
_CON_UN_FORMATO = r"(?:in|con|coi|i|e|di|cinema|vision|laser|premium|gold|ultra|francese|spagnolo|tedesco|giapponese|coreano|fra|fr|spa|es|jap|kor)(?!\w)"
_COM_E = re.compile(rf"(?i)^\W*(?:{_CON_UN_FORMATO}\W+)*{_UN_FORMATO}(?:\W+(?:{_UN_FORMATO}|{_CON_UN_FORMATO}))*\W*$")
# La scheda del film, sopra o sotto al titolo: «COMMEDIA | 105'», «2h 45min», «Fantascienza».
_GENERE = (r"(?:azione|avventur[ao]|animazione|biografic[oa]|biopic|commedia|crime|documentari[oa]|docufilm|dramma(?:tic[oa])?|erotic[oa]|famiglia|family|fantascienza|sci-fi|fantasy|fantastic[oa]|giallo|guerra|horror|kids|mistero|musicale?|noir|poliziesc[oa]|romantic[oa]|sentimentale|"
           r"sportiv[oa]|storic[oa]|thriller|western|action|adventure|animation|comedy|drama|documentary|romance|mystery|history|anime)(?!\w)")
_DURATA = r"(?:\d{2,3}\s?(?:['’′]|min(?:ut[io])?(?!\w))|\d\s?h(?:\s?\d{1,2}\s?(?:min?|m)?)?(?!\w))"
_SCHEDA = re.compile(rf"(?i)^\W*(?:(?:genere|durata)\W+)?(?:{_GENERE}(?:\W+(?:e\W+)?{_GENERE})*(?:\W+(?:durata\W+)?{_DURATA})?|{_DURATA}(?:\W+{_GENERE})*)\W*$")
_NON_TITOLO = re.compile(r"(?i)^\W*(?:(?:orari\w?|spettacoli|ore|oggi|stasera|domani|showtimes?|times?)\s?:?|durata\b.{0,20}|lingua\s?:.{0,30}|"
                         r"(?:(?:i )?film )?(?:in )?(?:programmazione|programma)|(?:(?:i )?film )?(?:stasera |oggi |ora |adesso |di oggi )?(?:al cinema|in sala|nelle sale)|(?:i )?film (?:di oggi|di stasera|della settimana|in evidenza|in uscita|in cartellone)|prossimamente|now (?:showing|playing)|coming soon|"
                         r"giorni (?:successivi|precedenti)|(?:giorno|settimana|film) (?:successiv[oa]|precedente)|filtr[aio]\b.{0,30}|ordina(?: per)?\b.{0,30}|(?:cerca|cambia|seleziona) (?:un |il |la |una |per |altro )?(?:cinema|film|giorno|data|citt[aà]|nome|sala)\b.{0,30}|tutti i (?:cinema|film|giorni)|next days?|previous days?|filters?|"
                         r"(?:stai (?:guardando|vedendo|visualizzando)|hai (?:scelto|selezionato)|you(?:'re| are) (?:viewing|looking at))\b.{0,90}|(?:(?:la|gli|le) )?(?:programmazione|orari|spettacoli|proiezioni|showtimes) (?:di|del|dell['’a]|dal|per|for)\b(?!\sun[oa]?\b).{0,60}|"
                         r"contenuto alternativo|evento(?: speciale)?|anteprima|novità|(?:da|from|a partire da)?\s?(?:€\s?)?\d{1,3}(?:[.,]\d\d)?\s?(?:€|euro?)?|trailer|scheda|biglietti|tickets?|info(?: (?:e|ed|&|su|sui|and) (?:biglietti|prenotazioni|orari|prezzi|contatti|acquisti|tickets|booking))?|dettagli|more|prossima data disponibile|riprova\b.{0,50}|"
                         r"salva|condividi|preferiti|tutti gli orari|imdb|rotten tomatoes|mymonetro\b.{0,20}|vm\s?\d{2}|per tutti|(?:regia|regista|cast|genere|anno|uscita|nazione|paese|distribuzione|attori|interpreti|con)\s?:.{0,200}|(?:regia|un film) di\b.{0,80})?\W*$")
# Un pulsante e' una frase fatta di parole del sito: «Vedi orari», «Prenota ora», «Scopri di più», «Nessuno spettacolo», «Vuoi vedere gli altri orari?». «Vedi Napoli e poi muori», «Prenota il tuo sogno», «Nessuno ci può giudicare» e
# «Book Club» sono film: presi per pulsanti, i loro orari finivano sotto al film di prima, e l'app rovinava un elenco giusto (30/12/2026).
_SI_PREME = re.compile(r"(?i)^\W*(?:vai|scopri|acquista|prenota|compra|guarda|vedi|scegli|leggi|apri|mostra|buy|book|see|watch|read|view|nessun[oa]?|non ci sono|(?:vuoi|cerchi|hai|non trovi|do you|looking)(?=\b[^?]{0,120}\?\W*$))\b")
_COSE_DEL_SITO = frozenset(
    "film cinema cinemas multisala orario orari spettacolo spettacoli proiezione proiezioni programma programmi programmazione calendario data date giorno giorni settimana mese evento eventi biglietto biglietti biglietteria posto posti sala sale prezzo prezzi "
    "tariffa tariffe sconto sconti scontato offerta offerte promo promozione promozioni vantaggi abbonamento abbonamenti tessera tessere card gift carnet prevendita trailer video clip teaser gallery locandina trama cast scheda schede dettaglio dettagli info "
    "informazioni informativa recensione recensioni titolo titoli generi menu menù popcorn sito pagina home app store shop account profilo preferiti newsletter carrello mappa indicazioni contenuto contenuti footer navigazione ricerca lista elenco filtri filtro faq "
    "domande avvisi regolamento condizioni box risultato risultati aiuto assistenza saperne prenotare acquistare comprare help ticket tickets seat seats movie movies time times showtime showtimes detail details page website theater theaters theatre theatres "
    "options plans availability event events ingresso inizio".split())
_PAROLINE_DEL_SITO = frozenset(
    "a ad al allo alla all ai agli alle di d del dello della dell dei degli delle da dal dalla in nel nella su sul sullo sulla sui sulle per con e ed o il lo la l i gli le un uno una the an to for of on at and or by your our all this more now here tuo tua tuoi "
    "tue nostro nostra nostri nostre questo questa questi queste tutto tutta tutti tutte altro altra altri altre più piu meno ora ore adesso subito online qui oggi domani stasera anche avanti indietro prossimo prossima prossimi prossime ancora sera acquista prenota "
    "scopri scegli uci the space euro less".split())


def _un_pulsante(riga: str) -> bool:
    if not (m := _SI_PREME.match(riga)):
        return False
    parole = re.findall(r"[^\W_]+", riga[m.end():m.end() + 120].lower())
    return any(p in _COSE_DEL_SITO for p in parole) or all(p in _PAROLINE_DEL_SITO or p.isdigit() for p in parole)


# «Durata», e sotto «01:45»; «Info e prenotazioni», e sotto «dalle 17:00»: non e' l'ora di uno spettacolo.
_ORA_DI_ALTRO = re.compile(r"(?i)^\W*(?:durata|running time|runtime|duration|dauer|durée|duración|duração|(?:apertura|chiusura|cassa|casse|biglietteria|info\w*|prenotazioni|telefono|tel|aggiornat[oa]|pubblicat[oa]|segreteria|parcheggio|bar)\b.{0,40})\W*$")
_CHI_L_HA_FATTO = re.compile(r"(?i)^\W*(?:regia|regista|registi|cast|attori|interpreti|protagonisti|genere|nazione|paese|anno|distribuzione|uscita|data di uscita|sceneggiatura|musiche|fotografia|produzione|titolo originale|director|directed by|starring|genre|country|release date)\W*$")   # sotto a «Regia» c'e' un nome, e non un titolo
_UNA_FRASE_INTERA = re.compile(r"^[^\W\d_][^.!?]*(?:\s[^\s.!?]+){4,}\.$")   # una trama di una riga: «Una commedia sul Natale in famiglia.»
_non_e_un_titolo = lambda r: bool(_NON_TITOLO.match(r) or _COM_E.match(r) or _SCHEDA.match(r) or _un_pulsante(r))  # noqa: E731


# «SABATO 26», «mar 29 dic», «29/12»: le ore sotto sono di quel giorno (cinelandia.it, letto il 28/12/2026: sette giorni sotto a ogni film).
_MESI = "gen feb mar apr mag giu lug ago set ott nov dic".split()
_GIORNO = re.compile(r"(?i)^\W*(?:(?P<nome>lun(?:ed[iì])?|mar(?:ted[iì])?|mer(?:coled[iì])?|gio(?:ved[iì])?|ven(?:erd[iì])?|sab(?:ato)?|dom(?:enica)?)[’'`.]?,?\s*)?(?:(?P<n>\d{1,2})(?:\s*[/.-]\s*(?P<m>\d{1,2})(?:\s*[/.-]\s*\d{2,4})?|\s+(?P<mese>gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)[a-z]{0,6}(?:\s+\d{4})?)?)?\W*$")


def _di_che_giorno(riga: str) -> tuple[int, int] | None:
    """(il giorno, il mese o 0) di una riga che e' solo una data. None = non lo e'."""
    m = _GIORNO.match(riga[:40]) if len(riga) <= 40 else None
    if not m or not m["n"] or not (m["nome"] or m["m"] or m["mese"]) or not 1 <= int(m["n"]) <= 31 or re.fullmatch(r"\d{1,2}\.\d", riga.strip()):   # «6.9», e sotto «IMDb»: e' il voto, non il 6 settembre, e a quel film spariva ogni orario (30/12/2026)
        return None
    mese = int(m["m"] or 0) or (_MESI.index(m["mese"][:3].lower()) + 1 if m["mese"] else 0)
    return (int(m["n"]), mese) if mese <= 12 else None


def _un_nome_di_giorno(riga: str) -> tuple[int, int] | None:
    """(0, che giorno della settimana e', da lunedi' = 0) di una riga che dice solo «Lunedì»."""
    m = _GIORNO.match(riga) if len(riga) <= 20 else None
    return (0, "lun mar mer gio ven sab dom".split().index(m["nome"][:3].lower())) if m and m["nome"] and not m["n"] else None


# «Info», «Tickets», «Domani», «Lunedì», «300», «1917», «X», «IT», «Quel treno per Yuma (3:10 to Yuma)» sono film, e quasi sempre un'altra cosa: lo sono solo al posto del titolo, fra la fine del film di prima e la trama (o il voto, o la durata) (30/12/2026).
_FORSE_UN_TITOLO = re.compile(r"(?i)^\W*(?:(?-i:I[Tt])|ore|oggi|stasera|domani|times?|trailer|scheda|biglietti|tickets?|info|dettagli|more|\d{1,4}|[^\W\d_])\W*$")
_FINE_DEL_FILM = re.compile(r"(?i)^\W*(?:vai al film|vuoi\b[^?]{0,120}\?|(?:stai (?:guardando|vedendo|visualizzando)|you(?:'re| are) (?:viewing|looking at))\b.{0,90}|(?:giorni|next|previous) (?:successivi|precedenti|days?)|(?:(?:i )?film )?(?:in )?(?:programmazione|programma)|"
                            r"(?:(?:i )?film )?(?:stasera |oggi |ora |adesso |di oggi )?(?:al cinema|in sala|nelle sale)|(?:i )?film (?:di oggi|di stasera|della settimana|in evidenza|in uscita|in cartellone)|non ci sono\b.{0,60}|riprova\b.{0,50}|filtr[aio]\b.{0,30}|ordina\b.{0,30}|tutti i (?:cinema|film|giorni))\W*$")
_VOTO = re.compile(r"(?i)^\W*(?:\d{1,2}[.,]\d|\d{1,3}\s?%|imdb|rotten tomatoes|metacritic|tmdb|mymonetro\b.{0,20})\W*$")


def _puo_esserlo(r: str) -> bool:
    return bool(1 < len(r) <= 90 and re.search(r"[^\W\d_]", r) and not _non_e_un_titolo(r) and not _UN_ORA.search(r) and not _di_che_giorno(r) and not _un_nome_di_giorno(r))


def _forse_lo_e(righe: list[str], j: int, volte: dict[str, int]) -> bool:
    """Un titolo che sembra un'altra cosa, scritto in quella pagina una volta sola: un pulsante torna sotto a ogni film."""
    r = righe[j]
    if len(r) > 90 or "€" in r or _VOTO.match(r) or volte[r] > 1 and not _COM_E.match(r) and r not in (righe[j - 1] if j else "", righe[j + 1] if j + 1 < len(righe) else ""):
        return False
    if _FORSE_UN_TITOLO.match(r) or _un_nome_di_giorno(r):
        return True
    parole = re.findall(r"[^\W\d_]+", r.lower()) if _UN_ORA.search(r) and not _ORA_DI_ALTRO.match(r) else []
    return any(len(p) > 3 and p not in _PAROLINE_DEL_SITO for p in parole) and not any(p in _COSE_DEL_SITO for p in parole)


def _salendo(righe: list[str], da: int, a: int, volte: dict[str, int]) -> tuple[int, bool]:
    """(la riga del titolo, se e' proprio lui) salendo da a fino a da. Un nome che sembra un'altra cosa vale se prima di uno piu' chiaro finisce il film di prima: di quelli il piu' in alto, che sotto ci sono «Anteprima» e i voti."""
    forse = -1
    for j in range(a, da - 1, -1):
        if _puo_esserlo(righe[j]):
            return j, True
        if forse >= 0 and (_FINE_DEL_FILM.match(righe[j]) or _di_che_giorno(righe[j])):
            return forse, True
        if _forse_lo_e(righe, j, volte):
            forse = j
    return forse, False


def _sotto_alla_scheda(righe: list[str]) -> bool:
    """«COMMEDIA | 105'», e sotto il titolo: come sono scritti i film di questa pagina. Negli altri siti il titolo sta sopra al voto e alla durata."""
    ultime = [j for j, r in enumerate(righe[:-1]) if _SCHEDA.match(r) and not _SCHEDA.match(righe[j + 1])]
    return sum(_puo_esserlo(righe[j + 1]) for j in ultime) * 2 > len(ultime)


def _il_titolo(righe: list[str], da: int, i: int, volte: dict[str, int], sotto: bool) -> int | None:
    """La riga col titolo delle ore che cominciano alla riga i: quello accanto al genere e alla durata, o la riga corta sopra la trama, o la prima riga corta che trova salendo. da: dove finiscono le ore del titolo di prima.
    -1 = li' in mezzo un titolo non c'e': sono altre ore dello stesso film. None = c'e' la scheda di un altro film, e come si chiama non si capisce."""
    su = [j for j in range(i - 1, max(da, i - 24) - 1, -1) if j == da or not _CHI_L_HA_FATTO.match(righe[j - 1])]
    lunga, scheda = next((j for j in su if len(righe[j]) > 90), -1), next((j for j in su if _SCHEDA.match(righe[j])), -1)
    giu = next((j for j in range(scheda + 1, i) if _puo_esserlo(righe[j])), -1) if scheda > lunga else -1
    if scheda > lunga:   # «COMMEDIA | 105'», e sotto il titolo; o il titolo, e sotto voti, durata e genere
        if giu < 0 and sotto and scheda + 1 < i and _forse_lo_e(righe, scheda + 1, volte):
            return scheda + 1
        su_, _certo = (giu, True) if giu >= 0 else _salendo(righe, max(da, scheda - 12, lunga + 1), scheda - 1, volte)
        return su_ if su_ >= 0 else None if sotto or scheda > da else -1   # «21:00», «2h 45min», «22:30»: la durata scritta dopo ogni ora non e' un altro film
    forse, sicuro = -1, False
    if lunga >= max(da, i - 16):
        while lunga > da and len(righe[lunga - 1]) > 90:
            lunga -= 1
        forse, sicuro = _salendo(righe, max(da, lunga - 8), lunga - 1, volte)
        if sicuro or forse == da > 0:   # «Info» fra le ore del film di prima e la trama
            return forse
    buone = [j for j in su[:16] if _puo_esserlo(righe[j])]
    if forse >= 0 and not any(volte[righe[j]] == 1 for j in buone):
        return forse
    if not buone:
        return None if lunga >= max(da, i - 16) and volte[righe[lunga]] == 1 or any(_VOTO.match(righe[j]) for j in su[1:]) else -1
    return next((j for j in buone if not _UNA_FRASE_INTERA.match(r := righe[j]) and not _CHI_L_HA_FATTO.match(r) and not _SI_PREME.match(r) and not (" " not in r and e_una_sezione(r))), buone[0])   # «Good Night, and Good Luck.» finisce col punto, e sopra c'e' solo «Home»


# «2D», «ENG», «sottotitoli ITA», «XL - INFINITY VISION»: com'e' la proiezione. «Da 7,90 €»: quanto costa quella appena sopra.
_COSTA = re.compile(r"(?i)^\W*(?:(?:da|from|a partire da|intero)\s)?\s?(?:€\s?)?(\d{1,3}(?:[.,]\d\d)?)\s?(?:€|euro?)\W*$")
_UN_CINEMA = re.compile(r"(?i)\b(?:cinemas?|multisala|multiplex|cineteatro|uci|the space|cinelandia|cineplex|megaplex|biglietteria|apertura|casse?)\b")
_NIENTE_QUEL_GIORNO = re.compile(r"(?i)\bnon ci sono (?:proiezioni|spettacoli|orari)\b|\bnessun[oa]? (?:proiezione|spettacolo|orario)\b|\bno (?:showings?|showtimes?|screenings?)\b")


def _un_altro_film(righe: list[str], j: int, volte: dict[str, int]) -> bool:
    """«1917», «X», «3:10 to Yuma» fra due ore, senza niente che dica che cos'e'."""
    return bool(re.fullmatch(r"\W*(?:\d{3,4}|[^\W\d_])\W*", righe[j]) or _UN_ORA.search(righe[j]) and not _SOLO_IL_DATO.match(righe[j])) and _forse_lo_e(righe, j, volte)


def _tardi(riga: str) -> int:
    """I minuti della prima ora di una riga; dopo mezzanotte sono della sera prima."""
    o, m = map(int, re.split("[:.]", _UN_ORA.search(riga)[0]))
    return (o + 24 if o < 5 else o) * 60 + m


def _linguetta_di_un_giorno(righe: list[str], j: int) -> bool:
    """«Oggi», «gio 31 dic», «ven 1 gen»: i giorni da scegliere, uno sotto l'altro. Quando il titolo vero non si capisce («Un film di altrove» sembra chi l'ha fatto), «Oggi» non e' il film (31/12/2026). Un film che si chiama «Domani» sotto ha la trama o le sue ore."""
    giorno = lambda r: bool(re.fullmatch(r"(?i)\W*(?:oggi|domani|dopodomani|today|tomorrow)\W*", r) or _un_nome_di_giorno(r) or _di_che_giorno(r))  # noqa: E731
    sotto = righe[j + 1] if j + 1 < len(righe) else ""
    return giorno(righe[j]) and not (len(sotto) > 90 or _SCHEDA.match(sotto)) and any(0 <= k < len(righe) and giorno(righe[k]) for k in (j - 1, j + 1))


def programma(righe: list[str], giorno=None) -> dict[str, list[tuple[str, str, str]]]:
    """Ogni titolo con le sue ore, una per una: (l'ora com'e' scritta, com'e' la proiezione, il prezzo). Un titolo che quel giorno non c'e' resta, senza ore. giorno: la data che vuole, se la pagina ha i giorni.
    {} = la pagina non e' fatta cosi': anche quando sotto ai film ci sono i cinema, e un nome solo torna sotto a piu' film; o quando di un film non si capisce il titolo, e le sue ore finirebbero sotto a quello di prima (30/12/2026)."""
    fuori: dict[str, list[tuple[str, str, str]]] = {}
    ultimo = ""
    da, i, righe, titolo = 0, 0, [r[:300] for r in righe[:3000]], ""
    volte, sotto = collections.Counter(righe), _sotto_alla_scheda(righe)
    dopo_le_ore = collections.Counter(r for prima, r in zip(righe, righe[1:]) if _SI_PREME.match(r) and (_UN_ORA.search(prima) or _COSTA.match(prima) or _COM_E.match(prima)))   # «Acquista lo speciale bicchiere», sotto alle ore di due film: e' un pulsante anche lui
    solo = lambda r: bool(_UN_ORA.search(r)) and "€" not in r and bool(_SOLO_IL_DATO.match(_ETICHETTA.sub("", r)))  # noqa: E731
    while i < len(righe):
        if len(righe[i]) <= 120 and _NIENTE_QUEL_GIORNO.search(righe[i]):
            if (dove := _il_titolo(righe, da, i, volte, sotto)) is not None and dove >= 0:
                fuori.setdefault(righe[dove], [])
            i, titolo = i + 1, ""   # le ore che vengono dopo, senza un titolo, non sono del film di prima
            da = i
            continue
        if not solo(righe[i]) or i and _ORA_DI_ALTRO.match(righe[i - 1]):
            i += 1
            continue
        if (dove := _il_titolo(righe, da, i, volte, sotto)) is None or dove < 0 and titolo and any(_un_altro_film(righe, j, volte) for j in range(da, i)):
            return {}
        if dove >= 0 and _linguetta_di_un_giorno(righe, dove):
            return {}
        titolo, prima = righe[dove] if dove >= 0 else titolo, i
        if titolo != ultimo and any(t == titolo or t.startswith(f"{titolo}, ") for t in fuori) or _UN_CINEMA.search(titolo):
            return {}
        ultimo = titolo
        suo, scritto = next(((g, righe[j].strip()) for j in range(i - 1, max(da, i - 4) - 1, -1) if j != dove and (g := _di_che_giorno(righe[j]) or _un_nome_di_giorno(righe[j]))), (None, ""))   # «Lunedì» e' anche un film
        buono = bool(titolo) and not (suo and giorno and (suo[1] != giorno.weekday() if not suo[0] else suo[0] != giorno.day or suo[1] and suo[1] != giorno.month))
        chi = titolo if giorno or not suo else f"{titolo}, {scritto}"
        com_e, dopo, ultime, quante = [], False, 0, 0
        for j in range(i - 1, max(da, i - 5) - 1, -1):
            if not _COM_E.match(righe[j]):
                break
            com_e.insert(0, righe[j].strip())
        in_coda = not com_e   # cinemap.it: «17:20», e sotto «IT»; ucicinemas.it: «2D», e sotto «17:20»
        while i < len(righe) and i - prima < 240 and (solo(righe[i]) or _COM_E.match(righe[i]) or (_NON_TITOLO.match(righe[i]) or _un_pulsante(righe[i]) or dopo_le_ore[righe[i]] > 1) and not re.match(r"(?i)\W*(?:vai|vuoi|scopri|prossima data)\b", righe[i])):
            if not solo(righe[i]) and _forse_lo_e(righe, i, volte):
                dopo = righe[i + 1] if i + 1 < len(righe) else ""
                if len(dopo) > 90 or _VOTO.match(dopo) or _SCHEDA.match(dopo) and not sotto:   # «22:10», «Info», «7.1», «IMDb»: qui comincia il film che si chiama «Info»
                    break
                if not _COM_E.match(righe[i]) and solo(dopo := next((r for r in righe[i + 1:i + 6] if not _COM_E.match(r)), "")) and (_un_altro_film(righe, i, volte) or _tardi(dopo) <= max(map(_tardi, filter(solo, righe[prima:i])), default=0)):
                    return {}   # «21:00», «Info», «18:30»: un pulsante, o un altro film? Non si sa
            if not buono:
                if titolo:
                    fuori.setdefault(titolo, [])   # c'e', ma non quel giorno
            elif solo(righe[i]):
                sue, come = fuori.setdefault(chi, []), "" if in_coda else " ".join(com_e)
                nuove = [(o, come, "") for o in dict.fromkeys(_UN_ORA.findall(righe[i])) if not any(x[:2] == (o, come) for x in sue)]
                sue += nuove
                ultime, quante, dopo = len(nuove), len(nuove), True
            elif costa := _COSTA.match(righe[i]):
                sue = fuori.get(chi) or []
                sue[len(sue) - ultime:] = [(o, come, costa[1]) for o, come, _p in sue[len(sue) - ultime:]]
                ultime = 0
            elif _COM_E.match(righe[i]) and in_coda:
                sue = fuori.get(chi) or []
                sue[len(sue) - quante:] = [(o, f"{come} {righe[i].strip()}".strip(), p) for o, come, p in sue[len(sue) - quante:]]
            elif _COM_E.match(righe[i]):
                com_e, dopo = [*([] if dopo else com_e), righe[i].strip()], False
            i += 1
        da = i
    return fuori


def spettacoli(righe: list[str], giorno=None) -> list[str]:
    """«Il faro: 18:30, 21:00», una riga per ogni titolo che ha delle ore sotto. [] = la pagina non e' fatta cosi'."""
    return [f"{t}: {', '.join(dict.fromkeys(o for o, _come, _costa in ore))}" for t, ore in programma(righe, giorno).items() if ore]


def _il_giorno(sue: str):
    """Il giorno che vuole: «stasera», «domani», «sabato». None = non l'ha detto."""
    giorni = cerca_bene.capisci(sue).giorni
    return giorni[0] if giorni else cerca_bene.oggi_da_lui() if re.search(r"\b(?:stasera|oggi|adesso|ora|questa sera|tonight|today|now)\b", sue) else None


# Le righe dei risultati di una ricerca sono pezzi di siti diversi («6 days agoLunedì, mercoledì…»): si leggono per scegliere dove entrare, non si danno all'utente.
_DI_UN_MOTORE = re.compile(r"\(risultati della ricerca\)|\((?:https?://)?(?:www\.)?(?:google|bing|duckduckgo|yahoo|ecosia|startpage|search\.brave)\.", _I)


# «Prezzo totale: €0,00», «Carrello (0)»: e' il carrello vuoto, non il prezzo di quello che cerca (30/12/2026, il treno su Trenitalia).
_UN_PREZZO = re.compile(r"(?:€|\beuro?\b|£|\$)\s{0,2}(\d{1,7}(?:[.,]\d{1,3})*)|(\d{1,7}(?:[.,]\d{1,3})*)\s{0,2}(?:€|euros?\b|eur\b|£|\$)", _I)
_IL_CARRELLO = re.compile(r"\b(?:(?:il |nel |tuo )?carrello|cart|basket|warenkorb|panier|carrito|subtotale|subtotal)\b", _I)


def _a_zero(riga: str) -> bool:
    prezzi = [a or b for a, b in _UN_PREZZO.findall(riga)]
    return bool(prezzi) and not any(re.search(r"[1-9]", p) for p in prezzi) and not re.search(r"(?i)gratis|gratuit|ingresso libero|\bfree\b", riga) or bool(_IL_CARRELLO.search(riga))


_LETTA = re.compile(r"\s{0,9}(?:PC\w*: )?Mano \d{1,2}: «")   # pc_browser_leggi: sotto alla prima riga ci sono solo parole della pagina


def righe_di(testo: str) -> list[str]:
    """Quello che c'e' scritto in una pagina, riga per riga, senza le voci dell'elenco."""
    _testa, segno, dentro = testo.partition("CHE COSA C'E' SCRITTO:")
    if not segno and _LETTA.match(testo):
        dentro = testo.partition("\n")[2]
    return [r.strip() for r in dentro.split("\n")] if dentro else [r[1:].strip() for r in testo.split("\n") if r.startswith("·")]


# «Quanto costa la spedizione delle scarpe rosse?», e l'app ci metteva il prezzo delle scarpe (30/12/2026). Di una voce a parte vale solo la riga che ne parla, o che sta sotto a un titolo che ne parla.
_A_PARTE = tuple(re.compile(rf"\b(?:{v})", _I) for v in (
    r"spedizion|spedir\w*\b(?! (?:\w{1,12} )?(?:pacc|letter|raccomandat|bust|plic|document|scatol|valig))|spedit|consegn|corrier|shipping|deliver|envio|versand|liefer|livraison|frais de port|entrega|frete", r"parcheggi|post[oi] auto|garage|autorimess|sosta(?!n)|parking|parkplat|parken|estacionam|aparcam|stationnement",
    r"bagagl|valig|trolley|luggage|baggage|suitcase|equipaj|gepack|koffer|bagage|maleta", r"deposit|cauzion|caparr|accont|kaution|fianza|caution", r"copert[oi]\b|cover charge|cubierto", r"res[oi]\b|restituzion|returns?\b|ruckgabe|devolucion|retour",
    r"commission|prevendit|spese di (?:gestione|servizio)|diritti d|(?:booking|service) fee|gebuhr", r"assicur|polizz|kasko|insurance|versicher|seguro|assurance", r"montaggi|installa|assembl|montage|instala|montaje",
    r"pulizi|cleaning|reinigung|limpieza|nettoyage|limpeza", r"tass[ae] (?:di soggiorno|turistic)|imposta di soggiorno|(?:city|tourist) tax|kurtaxe|tasa turistica|taxe de sejour", r"colazion|breakfast|desayuno|fruhstuck|petit[- ]dejeuner",
    r"audio ?guid", r"armadiett|guardarob|locker|cloakroom|taquilla|schliessf", r"navett|shuttle|transfer", r"supplement|sovrapprezz|surcharge|aufpreis|suplement"))
_SE_C_E = tuple(re.compile(rf"\b(?:{v})", _I) for v in (r"iscrizion|tesserament|quota associativa|registration|joining|inscri|anmeld|matricul", r"nolegg|rental|verleih|alquiler"))   # «l'iscrizione al corso» puo' essere il corso: se la pagina non ne parla, valgono le altre
_QUANTO_COSTA = re.compile(r"\b(?:quant[oi] (?:mi |ci |ti |vi |si )?(?:cost|veng|vien|pag|spend)\w*|(?:prezz|cost|tariff|spes)[oiae]\b(?= (?:di|del\w*|dei|degli|delle|d|per)\b)|how much (?:is|are|does|do|for)\b|(?:price|cost|fee)s? (?:of|for)\b|cuanto (?:cuesta|vale)\w*|precios? del?\b|combien coute\w*|"
                           r"prix (?:de|du|des)\b|(?:wie ?viel|was) kostet\w*|preise? (?:fur|von)\b|quanto custa\w*)(?P<cosa>[^.;:?!()\n]{0,90})", _I)
_LA_COSA = re.compile(r"^\W{0,3}(?:(?:al|all|a|in|di|l)[ '](?:giorno|mese|anno|ora|notte|persona|testa|settimana|tutto|totale|solito)\b\W{0,3})?(?:(?:di|del|dello|della|dell|dei|degli|delle|d|per|of|for|de|du|des|von|fur)\b\W{0,3})?")
_FINO_A = re.compile(r"\b(?:su|sul|sull|sulla|sullo|sui|sugli|sulle|da|dal|dall|dalla|dai|al|allo|alla|ai|agli|alle|all|in|nel|nella|nello|nell|nei|a|ad|per|con|col|coi|ma|se|che|quando|dove|oggi|domani|stasera|adesso|ora|on|at|from|for|with|en|sur|auf|bei|im|em|no|na)\b")
_GIA_DENTRO = re.compile(r"\b(?:gratis|gratuit\w*|inclus\w*|compres\w*|free|included|incluid\w*|kostenlos|inklusive)\b", _I)
# «Quanto costa l'abbonamento annuale?», e la pagina dice solo «Mensile 39 €»: e' un altro prezzo.
_O_L_UNO_O_L_ALTRO = tuple(tuple(re.compile(rf"\b(?:{v})\b", _I) for v in quali) for quali in (
    (r"annual\w*|all ?'? ?anno|un anno|12 mesi|year(?:ly)?|anual\w*", r"mensil\w*|al mese|un mese|month(?:ly)?|mensual\w*", r"trimestral\w*|(?:3|tre) mesi|quarterly", r"semestral\w*|(?:6|sei) mesi", r"settimanal\w*|(?:a|alla|una) settimana|week(?:ly)?|semanal\w*", r"giornalier\w*|al giorno|un giorno|daily|diari[oa]"),
    (r"singol[ae]|single", r"doppi[ae]|matrimonial[ei]|double", r"tripl[ae]|triple", r"quadrupl[ae]", r"suite")))
_NON_DICONO_COSA = frozenset(("bigli", "ingre", "entra", "ticke", "prezz", "tarif", "costo", "listi", "perso", "adult", "notte", "giorn", "setti", "servi", "prodo", "artic"))
_ACCANTO_AL_PREZZO = frozenset(("del", "dei", "con", "per", "una", "uno", "gli", "the", "and", "for", "eur", "iva", "euro", "prezz", "costa", "costo", "solo", "circa", "parti", "cadau", "perso", "inclu", "compr", "tasse", "ciasc", "unita"))


_NUMERO_DI = r"(?:(?:numero|num|nr|n|no|number|nummer|numero)\b\W{0,3})?"
_COL_NUMERO = re.compile(rf"\b([^\W\d_]{{3,20}})\W{{1,3}}{_NUMERO_DI}(\d{{1,4}})\b(?!\W{{0,2}}[^\W\d_]{{3,}})")   # «offerta numero 9», «lotto 12»; «biglietto 2 adulti» no


def _di_che(stato: dict) -> list[str]:
    """Di che cosa vuole il prezzo, con le parole sue: «la spedizione delle scarpe rosse»; «la frittura e il tiramisu» sono due. [] = non si capisce, o vuole altro."""
    cose = []
    for m in itertools.islice(_QUANTO_COSTA.finditer(lavoro_pc._INDIRIZZO.sub(" . ", _sue_adesso(stato))), 4):
        cose += [_FINO_A.split(_LA_COSA.sub("", p, count=1), maxsplit=1)[0].strip() for p in re.split(r",|\b(?:e|ed|o|oppure|and|or|y|und|et)\b", m["cosa"])]
    return [c for c in cose if re.search(r"[a-z]{3}", c)]


def a_parte(stato: dict) -> tuple[re.Pattern | None, set[str], bool]:
    """La spedizione, il parcheggio, il bagaglio: (come si riconosce, di che cosa: «delle scarpe rosse», se senza quella non vale niente). (None, …) = vuole il prezzo di una cosa qualunque."""
    cose = [" ".join(c.split()[:4]) for c in _di_che(stato)]
    for quali, solo in ((_A_PARTE, True), (_SE_C_E, False)):
        if cose and (trovate := [v for v in quali if all(v.search(c) for c in cose)]):
            voce = re.compile("|".join(v.pattern for v in trovate), _I)
            return voce, set().union(*(al_posto_suo._radici(c[voce.search(c).end():]) - al_posto_suo._radici(c[:voce.search(c).end()]) for c in cose)), solo
    return None, set(), False


def _ne_parla(righe: list[str], i: int, voce: re.Pattern, di_chi: set[str]) -> bool:
    """Il prezzo di questa riga e' della voce a parte: «Spedizione 5 €», «5 € di spedizione», o «Auto 10 €» sotto a «Parcheggio». «Scarpe rosse 49,90 € (spedizione in 24 ore)» no."""
    nome = i - 1 if i and _SOLO_IL_DATO.match(righe[i]) else i   # «Spedizione», e sotto «5 €»
    lei = _liscio(righe[i] if nome == i else f"{righe[nome]}: {righe[i]}")
    if m := voce.search(lei):
        return bool(_UN_PREZZO.search(lei, m.start()) or _GIA_DENTRO.search(lei, m.start()) or re.search(r"(?:€|euro?|\$|£)\s{0,2}(?:di|per|per la|per il|for|de)?\s?$", lei[:m.start()]))
    if di_chi & al_posto_suo._radici(lei) or _E_UN_BOLLINO.search(voce.pattern):
        return False
    for j in range(nome - 1, max(-1, nome - 13), -1):
        sopra = _liscio(righe[j])
        if sopra and not _UN_PREZZO.search(sopra) and not _SOLO_IL_DATO.match(righe[j + 1]):   # il primo titolo, saltando le altre righe della tabella
            return len(sopra) <= 60 and bool(voce.search(sopra)) and not _GIA_DENTRO.search(sopra)
    return False


_E_UN_BOLLINO = re.compile("spedizion|res\\[oi")   # «Spedizione veloce», «Reso facile» stanno sopra a qualunque prodotto: non sono il titolo di una tabella


def _di_altro(riga: str, sue: str) -> bool:
    """«Spedizione 5 €», «Audioguida 3 €» a chi ha chiesto quanto costa il biglietto: e' il prezzo di un'altra cosa. «Camera con colazione 80 €» no."""
    l = re.sub(r"^\W*(?:(?:cost[oi]|spes[ae]|prezz[oi]|tariff[ae]|servizio)\b\W{0,3})?(?:(?:di|del|della|dei|delle|per|la|il)\b\W{0,3}){0,2}", "", _liscio(riga))
    return any(v.match(l) and not v.search(sue) for v in _A_PARTE) and not re.search(r"\b(?:inclus|compres)", l) and not al_posto_suo._radici(l) & al_posto_suo._radici(sue)


def proprio_quelle(stato: dict, righe: list[str]) -> list[str]:
    """Di «Linguine 14 €, Frittura 16 €, Tiramisu' 5 €» quella che ha chiesto, quando si capisce qual e': la riga e' fatta solo delle sue parole, o le ha tutte. Nel dubbio restano tutte."""
    fuori, sue = [], _sue_adesso(stato)
    for quali in _O_L_UNO_O_L_ALTRO:
        if vuole := {v for v in quali if v.search(sue)}:
            righe = [r for r in righe if not (dice := {v for v in quali if v.search(_liscio(r))}) or dice & vuole]
    righe = [r for r in righe if not _di_altro(r, sue)]
    for m in _COL_NUMERO.finditer(" . ".join(_di_che(stato))):   # «quanto costa l'offerta numero 9», e li' c'erano solo la 1, la 2 e la 3
        uguale = re.compile(rf"\b{re.escape(m[1][:6])}[^\W\d_]{{0,14}}\W{{0,3}}{_NUMERO_DI}(\d{{1,4}})\b(?![.,:]\d|\s?(?:€|euro?\b))")
        righe = [r for r in righe if not (n := uguale.search(_liscio(r))) or n[1] == m[2]]
    parole = lambda t: {p[:5] for p in re.findall(r"[^\W\d_]{3,}", _liscio(t)) if p not in lavoro_pc._PAROLE_COMUNI} - _ACCANTO_AL_PREZZO   # anche quelle corte: «scarpe blu»  # noqa: E731
    di = {r: parole(r) for r in righe}
    for cosa in _di_che(stato):
        chiede = parole(cosa)
        lei = [r for r, p in di.items() if p and p <= chiede]
        if not chiede or chiede <= _NON_DICONO_COSA or not (lei := [r for r, p in di.items() if r in lei or (lei or len(chiede) > 1) and chiede <= p]):
            return righe
        fuori += lei
    return [r for r in righe if r in fuori] or righe


# «Trovami tre idraulici col numero di telefono», e in fondo alla risposta: «Nella pagina «Chi siamo» c'è scritto: ProntoVerdolini - P.IVA IT0900431…». Una partita IVA non e' un telefono (AI vera, 30/12/2026).
_UN_CODICE = re.compile(r"\b(?:p(?:artita)?[.\s]{0,2}\s?iva|vat(?:\s(?:number|no|id))?|c(?:od(?:ice)?)?[.\s]{0,2}\s?f(?:isc(?:ale)?)?|r\.?e\.?a|iban|cin|cir)\b[\s.:°n/e-]{0,8}(?:[a-z]{2}[\s-]{0,3})?\d[\d\s.]{4,24}\d"
                        r"|(?:€|\beuro|\beur)\s{0,3}\d[\d.\s]{3,18}\d(?:,\d\d)?|\d[\d.\s]{3,18}\d(?:,\d\d)?\s{0,3}(?:€|euro\b)", _I)


def col_dato(righe: list[str], dati, voce: re.Pattern | None = None, di_chi: set[str] = frozenset()) -> list[str]:
    """Le righe che dicono quel dato. «Intero», e sotto «12 €»: vanno insieme. voce: il prezzo vale solo dove si parla di quella (a_parte)."""
    buone, righe = [], righe[:600]
    for i, r in enumerate(righe):
        if r and any(d.c_e.search(_UN_CODICE.sub(" ", _liscio(r)) if d.parola == "telefono" else _liscio(r)) and (not voce or d.parola != "prezzo" or _ne_parla(righe, i, voce, di_chi)) for d in dati) and not _a_zero(r):
            sopra = righe[i - 1].rstrip(" :") if i else ""
            r = f"{sopra}: {r}" if _SOLO_IL_DATO.match(r) and 2 < len(sopra) <= 60 and not any(d.c_e.search(_liscio(sopra)) for d in dati) else r
            buone.append(r if len(r) <= 200 else r[:r.rfind(" ", 0, 200)] + "…")
    return list(dict.fromkeys(buone))


def _scritto_li(stato: dict, dati) -> tuple[str, list[str]]:
    """(il nome della pagina, le sue righe che dicono quel dato). «Intero», e sotto «12 €»: vanno insieme."""
    radici = al_posto_suo._radici(lavoro_pc._INDIRIZZO.sub(" ", lo_fa_jack.le_sue_parole(stato)[:700]))
    (voce, di_chi, solo_lei), prezzo = a_parte(stato), any(d.parola == "prezzo" for d in dati)
    letti, aperta, di_prima, nomi = stato.get("letti_pc") or [], (stato.get("pagina_del_dato") or ("", -1))[0], tappe.letti_prima(stato), _aperte(stato)
    davanti = {m[1].lower() for u in (stato.get("browser_dove") or {}).values() if (m := _IL_SITO.search(f"({u})"))}
    if any(d.parola == "orari" for d in dati):
        from . import programma_film   # qui: si appoggia a questo
        if (gia := programma_film.righe(stato))[1]:   # il programma l'ha gia' messo insieme mentre leggeva: coi prezzi, e solo le ore che vuole lui
            return gia[0] or aperta, [r.removeprefix("- ") for r in gia[1][:QUANTI_TITOLI]]
    for quale in range(len(letti) - 1, max(-1, len(letti) - 13), -1):
        testo = str(letti[quale])[:60_000]
        if id(letti[quale]) in di_prima and not ((m := _IL_SITO.search(testo[:700])) and m[1].lower() in davanti):   # letta in una tappa di prima: vale se e' ancora lo stesso sito
            continue
        if not (titolo := _TITOLO.search(testo[:600])) or _DI_UN_MOTORE.search(testo[titolo.start():titolo.end() + 240]):
            continue
        segno, righe = "CHE COSA C'E' SCRITTO:" in testo, righe_di(testo)
        sue = _liscio(lo_fa_jack.le_sue_parole(stato))[:700]
        if any(d.parola == "orari" for d in dati) and (_CHE_DANNO.search(sue) or _UN_PROGRAMMA.search(testo[:600])) and (segno or "…" not in testo) and (tutti := spettacoli([r for r in righe if r], giorno := _il_giorno(sue))):
            if giorno and giorno != cerca_bene.oggi_da_lui() and not any(_di_che_giorno(r) for r in righe):   # «domani», e la pagina ha solo gli orari di oggi: quelli sarebbero sbagliati
                return "", []
            suoi = [t for t in tutti if al_posto_suo._radici(_COSE_DI_CINEMA.sub(" ", _liscio(t.rpartition(":")[0]))) & al_posto_suo._radici(_COSE_DI_CINEMA.sub(" ", sue))]   # «a che ora danno Dune»: solo quello
            return nomi.get(id(letti[quale])) or titolo[1], (suoi or tutti)[:QUANTI_TITOLI]
        tutta = not voce or bool(re.search(voce.pattern.replace(r"\b(?:", "(?:"), _liscio(testo[titolo.start():titolo.end() + 160].split(")")[0]), _I))   # la pagina «Spedizioni», il sito «Sosta Verdolini»: li' si parla solo di quello
        buone = col_dato(righe, dati, None if tutta else voce, di_chi)
        if not buone and not tutta and not solo_lei:
            buone = col_dato(righe, dati)
        if prezzo and not voce:
            buone = proprio_quelle(stato, buone)
        if len(buone) > RIGHE:
            buone = [r for r in buone if al_posto_suo._radici(r) & radici]
        if buone and (len(buone) <= RIGHE or not _LETTA.match(testo)):   # letta per intero ne dice troppe: valgono quelle che si vedevano aprendola
            return nomi.get(id(letti[quale])) or titolo[1], buone if len(buone) <= RIGHE else []
    return "", []


_MAI_LETTI = re.compile(r"\n{0,2}Attenzione: questi prezzi non li ho letti in nessuna pagina: [^\n]{1,300}")   # prezzi_letti.NOTA


_FINE_FRASE = re.compile(r"(?<=[^\W\d_][.!?])\s+|(?<=[»)€\d][.!?])\s+(?=[A-ZÀ-Þ«*])")


def senza_frasi(risposta: str, via) -> str:
    """La risposta senza le frasi per cui via(frase) e' vero. Le righe, gli elenchi e i riquadri restano com'erano."""
    fuori = []
    for pezzo in re.split(r"(?s)(```.*?```)", risposta):
        if pezzo.startswith("```"):
            fuori.append(pezzo)
            continue
        righe = []
        for r in pezzo.split("\n"):
            resta = [f for f in _FINE_FRASE.split(r) if f.strip() and not via(f.strip())]
            if resta or not r.strip():
                righe.append(" ".join(resta) if len(resta) < len(_FINE_FRASE.split(r)) else r)
        fuori.append("\n".join(righe))
    return re.sub(r"\n{3,}", "\n\n", "".join(fuori)).strip()


def dice_qualcosa(frase: str) -> bool:
    """«Ho aperto il sito», «vuoi che guardi?», «non sono riuscito a leggerlo»: parlano del lavoro, e non di quello che voleva."""
    f = _liscio(frase)
    return not (_HO_APERTO.search(f) or lo_fa_jack._SI_OFFRE.search(f) or lo_fa_jack._TOCCA_A_LUI.search(f) or lo_fa_jack._NON_CI_E_ARRIVATO.search(f) or cerco_ancora._NON_C_E.search(f) or f.rstrip().endswith("?"))


def _senza_inventati(risposta: str) -> str | None:
    """«Costa 39 €», che non sta scritto da nessuna parte: la risposta senza quelle frasi e senza l'avviso, se di prezzi veri non ne dice. None = non ce ne sono."""
    if not (m := _MAI_LETTI.search(risposta)):
        return None
    falsi, prezzo = re.findall(r"«([^»]{1,40})»", m[0]), next(d for d in cerco_ancora._DATI if d.parola == "prezzo")
    resta = senza_frasi(risposta[:m.start()] + "\n" + risposta[m.end():], lambda f: any(x in " ".join(f.split()) for x in falsi))
    return None if prezzo.c_e.search(_liscio(resta)) else resta


def _li_non_c_e(stato: dict, risposta: str, dati) -> str:
    """«I prezzi li trovi nella pagina Biglietti», e basta: quella pagina l'app l'ha aperta e letta tutta, e li' quel dato non c'e'. Mandarcelo sarebbe una bugia (30/12/2026). Nel dubbio resta com'era."""
    frasi, nomi = lo_fa_jack._frasi(risposta), _aperte(stato)
    pagine = {nomi[id(t)]: str(t)[:60_000] for t in stato.get("letti_pc") or () if id(t) in nomi}
    nome = next((n for f in frasi for n in _nominate(f, list(pagine))), "")
    if not nome or cerco_ancora._NON_C_E.search(_liscio(risposta)) or not all(_nominate(f, [nome]) and _DICE_DOVE.search(_liscio(f)) or not dice_qualcosa(f) for f in frasi) or "CHE COSA C'E' SCRITTO:" not in (testo := pagine[nome]) and "…" in testo or col_dato(righe_di(testo), dati, a_parte(stato)[0]):
        return risposta
    return f"Ho guardato nella pagina «{re.sub(r'[«»]', '', nome)[:60]}», ma quello che cerchi lì non c'è scritto."


def _c_e_scritto(sue: str, quale: str, righe: list[str]) -> str:
    from . import note_tradotte   # qui: si appoggia a mezzo programma
    testa, lingua = f"Nella pagina «{re.sub(r'[«»]', '', quale if len(quale) <= 60 else quale[:quale.rfind(' ', 0, 60)])}» c'è scritto:", note_tradotte._che_lingua(sue)
    return (note_tradotte.tradotta(testa, lingua) if lingua else testa) + "\n\n" + "\n".join(f"- {r}" for r in righe)


def la_pagina(stato: dict) -> str:
    """Quello che c'e' scritto nell'ultima pagina letta, se e' corta e parla di quello che ha chiesto: serve quando le AI sono finite, e «che treni ci sono» o «c'e' il 42» non sono fra i dati che qui si riconoscono (30/12/2026)."""
    testo, sue = str((stato.get("letti_pc") or [""])[-1])[:60_000], lo_fa_jack.le_sue_parole(stato)
    if not (titolo := _TITOLO.search(testo[:600])) or _DI_UN_MOTORE.search(testo[titolo.start():titolo.end() + 240]) or not lo_fa_jack._vale(stato) or _voluti(stato, "", True):
        return ""
    righe = list(dict.fromkeys(r for r in righe_di(testo) if r))
    parla = al_posto_suo._radici(titolo[1] + "\n" + "\n".join(righe[:9])) & al_posto_suo._radici(lavoro_pc._INDIRIZZO.sub(" ", sue)[:700])
    return _c_e_scritto(sue, titolo[1], righe) if 2 <= len(righe) <= 8 and parla and max(map(len, righe)) <= 200 and any(re.search(r"\d|\b(?:esaurit|disponibil|chius|apert|sold out|in stock)", _liscio(r)) for r in righe) else ""


def dillo(stato: dict, risposta):
    """La risposta coi dati del sito che ha davvero davanti: della sede giusta, e quelli scritti li' al posto di uno inventato."""
    with tappe.come_da_sola(stato):
        if isinstance(risposta, str) and stato.get("browser_dove"):
            from . import in_che_citta   # qui: si appoggia a questo
            if (senza := _senza_inventati(risposta)) is not None and (nuova := _dillo(stato, in_che_citta.con_la_sede(stato, senza))) != senza:   # nella pagina c'e' scritto 35: si dice quello, e non un avviso
                return nuova
            risposta = in_che_citta.con_la_sede(stato, risposta)   # «39 €», e quello e' il prezzo di Lecce (30/12/2026)
        return _dillo(stato, risposta)


def _dillo(stato: dict, risposta):
    """La risposta con le righe del sito che dicono quello che voleva, quando l'AI le ha avute davanti e non le ha dette. Quello che c'era resta, se diceva qualcosa."""
    aperta = bool(stato.get("pagina_del_dato"))
    if not (aperta or stato.get("browser_dove")) or not isinstance(risposta, str) or not lo_fa_jack._vale(stato) or cerco_ancora.altro_da_fare(stato) or stato.get("concluso") or basta_cosi.vuole_un_testo(stato) or not (dati := _voluti(stato, risposta, True)):
        return risposta
    if not aperta and risposta.strip() and basta_cosi.ha_lavorato(stato):   # «salvameli in un file»: gli orari sono nel file, e lui l'ha appena detto
        return risposta
    def vale_qui(righe: list[str]) -> bool:
        programma = bool(righe) and all(_COL_TITOLO.match(r) for r in righe)   # «Il faro: 18:30, 21:00»: e' proprio quello che voleva, quanti che siano
        return bool(righe) and not (not aperta and risposta.strip() and (len(righe) > 3 and not (programma and _vuota(stato, risposta)) or cerco_ancora._NON_C_E.search(_liscio(risposta)) or not lo_fa_jack._cerca_e_basta(stato)))   # la pagina l'ha scelta l'AI, e dice che li' non c'e': quelle righe potrebbero parlare d'altro
    nome, righe = _scritto_li(stato, dati)
    if not vale_qui(righe):
        return _li_non_c_e(stato, risposta, dati) if not righe else risposta
    sue = lo_fa_jack.le_sue_parole(stato)
    pagine, dette = {}, _liscio("\n".join(righe))
    for d in sorted(dati, key=lambda d: m.start() if (m := d.chiede.search(_liscio(sue))) else 999):   # «gli orari, quanto costa e il telefono»: tre pagine, e ne diceva una (30/12/2026)
        dove, scritte = (nome, righe) if d.c_e.search(dette) else _scritto_li(stato, [d])
        if vale_qui(scritte):
            pagine[dove] = list(dict.fromkeys([*pagine.get(dove, ()), *scritte]))
    pagine.setdefault(nome, righe)
    pezzo = "\n\n".join(_c_e_scritto(sue, quale, scritte) for quale, scritte in pagine.items())
    resto = [f for f in lo_fa_jack._frasi(risposta) if not (_nominate(f, list(pagine)) or _HO_APERTO.search(l := _liscio(f)) or lo_fa_jack._SI_OFFRE.search(l) or lo_fa_jack._TOCCA_A_LUI.search(l) or lo_fa_jack._NON_CI_E_ARRIVATO.search(l) or l.rstrip().endswith("?"))]
    detto = _liscio(" ".join(resto))
    vale = len(re.findall(r"\w{2,}", detto)) > 8 or any(d.c_e.search(detto) for d in cerco_ancora._DATI if d.chiede.search(_liscio(sue)[:700]))   # «domani è aperto dalle 10 alle 18»: meta' l'aveva detta
    return f"{risposta.rstrip()}\n\n{pezzo}" if vale else pezzo
