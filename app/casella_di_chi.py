"""«Aggiorno i metri di Ivo Conti», e la casella e' di un altro (31/12/2026).

Provando Jack con un'AI vera, nel foglio delle bancarelle: Ivo Conti non c'era ancora, l'AI ha scritto 5 in C3 «per Ivo Conti», e C3 era di Piero Pace. Due errori in uno, e la risposta diceva che era tutto a posto.
Quando la chiamata da' solo la casella («C3»), prima di scrivere si guarda di chi e' quella riga: se lei stessa dice un altro nome non si scrive, e le si dice dov'e' quello giusto, o che non c'e'. Se non fa nomi non si dice niente.
"""
from __future__ import annotations

import contextlib
import re

from . import argini, conoscenti, nomi_da_dentro, valori_mancanti
from .quale_riga import liscio

_CASELLA = re.compile(r"(?:.*!)?\$?([A-Za-z]{1,3})\$?(\d{1,6})")
_NOME = re.compile(r"(?<![^\W_])[A-ZÀ-Ý](?:[a-zà-ÿ'’]{1,20}|[A-ZÀ-Ý'’]{1,20})(?:\s[A-ZÀ-Ý](?:[a-zà-ÿ'’]{1,20}|[A-ZÀ-Ý'’]{1,20})){1,3}(?![^\W_])")
_DI_PERSONA = conoscenti.NOMI | nomi_da_dentro._ALTRI_NOMI | frozenset("""ivo ada elsa ines dante oscar igor nora gina pino tito olga irma ida iole lea noa nives zoe leda dino nello alida arturo augusto carla ugo ezio enzo nando sandro sandra tonino
    peppe pippo totò gigi beppe mimmo ciro gennaro carmine carmela concetta assunta immacolata addolorata agostino alfio alfonso amalia ambrogio anselmo armando
    mohamed mohammed muhammad ahmed hassan hussein omar youssef yusuf ibrahim khalid karim rachid said mustafa abdul amir samir tarik fatima samira aisha amina khadija leila layla nadia yasmin nour zahra mariam salma
    andrei ion vasile florin mihai bogdan radu alina ioana mihaela elisabeta oksana olena svetlana natalia irina tatiana dmitri ivan sergei piotr agnieszka malgorzata katarzyna
    carlos jose juan miguel pedro diego fernando javier pablo carmen lucia maria pilar rosario joao thiago wang chen liu zhang singh kumar priya raj deepak john james michael david robert william sarah emily anne peter thomas hans klaus jurgen pierre jean francois""".split())   # «Mercato Coperto», «Microsoft Excel», «Enel Energia» sono cose (31/12/2026, controllo del codice)
_NON_PERSONE = re.compile(r"\b(?:microsoft|google|excel|word|windows|office|apple|adobe|(?:lun|mart|mercol|giov|ven)edi|sabato|domenica|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|"
                          r"turni?|mercat\w+|comune|ditta|societa|negozio|banc[ao]|scuola|foglio|file|colonna|riga|cella|casella|totale|sede)\b")


_SOLO_IL_NOME = re.compile(r"\b(?:di|per) ([A-ZÀ-Ý][a-zà-ÿ]{2,20})(?![^\W_])(?!\s[A-ZÀ-Ý])")


# «Segna che Beppe ha pagato», e nel foglio c'e' Giuseppe Neri: e' lui (il quarto ricontrollo, 1/1/2027: consigliava una riga nuova, doppia)
_DIMINUTIVI = {k: frozenset(v.split()) for k, v in {
    "beppe": "giuseppe", "peppe": "giuseppe", "peppino": "giuseppe", "beppino": "giuseppe", "geppo": "giuseppe", "bepi": "giuseppe", "pino": "giuseppe", "pippo": "filippo giuseppe", "gigi": "luigi luigia", "gigino": "luigi", "gino": "luigi",
    "tonino": "antonio", "toni": "antonio antonella", "tony": "antonio", "nino": "antonino antonio giovanni", "toto": "antonio salvatore", "tonio": "antonio", "sandro": "alessandro", "sandra": "alessandra", "ale": "alessandro alessandra alessio alessia",
    "alex": "alessandro alessandra", "gianna": "giovanna", "gianni": "giovanni", "nanni": "giovanni", "giova": "giovanni giovanna", "enzo": "vincenzo lorenzo", "renzo": "lorenzo", "lollo": "lorenzo", "checco": "francesco", "franco": "francesco", "franca": "francesca",
    "ciccio": "francesco", "cesco": "francesco", "fra": "francesco francesca", "mimmo": "domenico", "mimma": "domenica", "nico": "nicola domenico nicolo", "turi": "salvatore", "salvo": "salvatore", "tore": "salvatore", "rino": "salvatore gennaro",
    "michi": "michele michela", "dani": "daniele daniela", "ste": "stefano stefania", "fede": "federico federica", "manu": "emanuele emanuela manuela manuel", "manuela": "emanuela", "lele": "emanuele raffaele gabriele", "vale": "valerio valeria valentina valentino",
    "roby": "roberto roberta", "robi": "roberto roberta", "berto": "alberto roberto umberto", "pina": "giuseppina", "giusy": "giuseppina giuseppa", "giusi": "giuseppina giuseppa", "betta": "elisabetta", "lisa": "elisabetta", "nella": "antonella", "cri": "cristina cristiano cristian christian",
    "teo": "matteo", "leo": "leonardo", "tommy": "tommaso", "nando": "ferdinando fernando", "tano": "gaetano", "massi": "massimo massimiliano", "max": "massimo massimiliano", "andre": "andrea", "gabri": "gabriele gabriella", "raffa": "raffaele raffaella",
    "ricky": "riccardo", "richi": "riccardo", "edo": "edoardo", "gio": "giovanni giorgio giovanna giorgia", "bea": "beatrice", "simo": "simone simona", "piero": "pietro", "pierino": "pietro piero", "tina": "martina concetta", "lina": "angelina carolina", "rina": "caterina", "rita": "margherita"}.items()}


def _e_lo_stesso(p: str, q: str) -> bool:
    return p == q or q in _DIMINUTIVI.get(p, ()) or p in _DIMINUTIVI.get(q, ())


# «La bolletta di casa», «l'assicurazione della macchina», «il regalo della scuola»: la voce e' la prima, e la riga «Casa» non c'entra. «Il prezzo della piega», «3 metri di stoffa», «45 euro di benzina» invece si'.
_VOCE_DI = re.compile(r"(?:^|[^\w])([^\W\d_]{3,}) (?:di|del|della|dello|dell|dei|degli|delle|d|per(?: il| lo| la| l| i| gli| le)?)['’]? ?(?:mi[oa] |tu[oa] |su[oa] |nostr[oa] )?$")
_NON_E_UNA_VOCE = frozenset("""prezzo prezzi costo costi riga voce voci quota importo valore totale saldo spesa spese numero quantita casella cella colonna cifra tariffa pagamento incasso incassi vendita vendite scorta scorte giacenza conto parte scheda ordine consumo
    metri metro kg chili chilo etti etto grammi litri litro pezzi pezzo scatole scatola pacchi pacco bottiglie bottiglia sacchi sacco casse cassa confezioni confezione ore ora euro fette dozzina paio coppia quello quella quelli quelle pagato speso messo comprato preso
    invece prima dopo fuori piu meno bisogno parlo parla poi anche resto caso base""".split())


def voce_di_un_altra(prima: str) -> bool:
    """Le parole subito prima del nome (con liscio): dicono di che cosa e' la voce?"""
    m = _VOCE_DI.search(prima[-70:])
    return bool(m) and m[1] not in _NON_E_UNA_VOCE


def la_dice(nome, detto: str, di_altre=()) -> bool:
    """«Bollette» nella riga e «la bolletta» nella frase: la stessa voce. detto: con liscio. di_altre: i nomi delle righe dette per intero («la piega», e questa e' «Piega lunga»: no)."""
    dette = {q for q in re.findall(r"[^\W\d_]{4,}", detto)} - {p for n in di_altre for p in re.findall(r"[^\W\d_]{4,}", liscio(str(n or "")))}
    sue = [p for p in re.findall(r"[^\W\d_]{4,}", liscio(str(nome or "")))]
    return any(abs(len(p) - len(q)) <= 2 and p[:max(4, min(len(p), len(q)) - 1)] == q[:max(4, min(len(p), len(q)) - 1)] for p in sue for q in dette)


def _parole(t) -> set[str]:
    return set(re.findall(r"[^\W\d_]{2,}", liscio(str(t or ""))))


def _righe(dati: bytes, a: dict):
    """(come si chiama ogni riga: {riga: nome}, tutte le parole di quella riga, tutte quelle del foglio, i nomi delle colonne)."""
    _libro, f, t = valori_mancanti._apri(dati, a)
    tutte = list(t.dati)
    colonne = [c for c, n in sorted(t.nomi.items()) if str(n or "").strip()]
    chi = {}
    for c in colonne:   # la prima colonna di scritte: quella dei nomi
        voci = {r: " ".join(f.si_legge(r, c).split()) for r in tutte}
        voci = {r: v for r, v in voci.items() if re.search(r"[^\W\d_]{3,}", v)}
        if len(voci) >= 2 and len(set(map(liscio, voci.values()))) == len(voci):
            chi = voci
            break
    parole = {r: set().union(*(_parole(f.si_legge(r, c)) for c in colonne)) for r in tutte}
    return chi, parole, set().union(*(_parole(n) for n in t.nomi.values()), _parole(a.get("file")), _parole(a.get("cartella")), _parole(f.nome))   # «i metri del Mercatino di Natale» non e' una persona: e' il foglio


# «Lo stesso importo di Gennaio», «il doppio dei metri di Rita Bassi»: il nome dice da dove viene il dato, non di chi e' la casella.
_PARAGONE = re.compile(r"\b(?:stess[oaie]|doppio|tripl\w+|meta|ugual\w*|come (?:dice|ha dett|ha chiest|quell|per|fatt|i |il |la |le )|quant[oaie](?![^.;:\n]{0,30}\b(?:vuol|vogl|chied|chiest|dett|dic|prend|pres|serv|occup|desider|want|ask|need))"
                       r"|(?:dat|dett|chiest|comunicat|indicat|riferit|mandat|scritt|ricevut|arrivat|portat|segnalat|confermat|firmat)[oaie] da|(?:ha|hanno|aveva) (?:dett|scritt|chiest|mandat|comunicat|segnalat|riferit|girat)\w*|(?:mail|email|messaggi\w*|letter[ae]|telefonat\w*|parol[ae]|nota|indicazion\w*|scheda|modulo) (?:di|da)|richiest\w* (?:di|da)|riport\w*|ripres\w*|ricav\w*|precedent\w*|"
                       r"secondo|accanto|vicin[oa]|fianco|di fronte|dietro|dopo|prima di|invece|insieme|al posto|sent by|asked by|next to|instead|rispetto|pari a|copi\w+|same|double|twice|half|like|than|equal|gleich\w*|doppelt\w*|m[eê]me|mismo|igual)[^.;:\n]{0,30}$")


def _parla_di_lei(parole: dict[int, set], colonne: set, riga: int, detto: str) -> bool:
    """Nella spiegazione c'e' una parola che ha solo quella riga: «i metri di Piero, come dice Anna Verdi», «il banco dei libri»."""
    sue = {p for p in parole.get(riga, set()) - colonne if len(p) >= 3}
    return any(p in sue and sum(p in x for x in parole.values()) == 1 for p in _parole(detto))


def _nominate(chi: dict[int, str], frase: str) -> list[tuple[int, int]]:
    """[(la riga, dove sta nella frase)]. «Il taglio uomo» non e' «Taglio»: vince il nome piu' lungo. frase: solo parole, con uno spazio davanti e uno in fondo."""
    fuori = []
    for r, n in sorted(((r, " ".join(re.findall(r"[^\W_]+", liscio(n)))) for r, n in chi.items()), key=lambda x: -len(x[1])):
        dove = frase.find(f" {n} ") if n else -1
        if dove >= 0:
            fuori.append((r, dove))
            frase = frase.replace(f" {n} ", f" {'#' * len(n)} ")
    return sorted(fuori)


def di_un_altro(chi: dict[int, str], parole: dict[int, set], colonne: set, lettere: str, riga: int, detto: str, valore) -> str:
    """Perche' non si scrive li'. "" = va bene."""
    primo = _NOME.match(str(detto or "").strip())   # «Ivo Conti vende libri usati»: i libri usati li vende anche Piero, ma si parla di Ivo
    e_ivo = primo and liscio(primo[0].split()[0]) in _DI_PERSONA and not _parla_di_lei({r: _parole(n) for r, n in chi.items()}, colonne, riga, str(detto)[:1000])
    if not e_ivo and _parla_di_lei(parole, colonne, riga, str(detto or "")[:1000]):   # (31/12/2026, controllo del codice: i metri di Rita passavano da 3 a 6)
        return ""
    insisti = f" Se invece e' proprio la riga di «{str(chi.get(riga))[:60]}» quella da cambiare, ripeti la stessa chiamata."
    detto, frase = str(detto or "")[:1000], f" {' '.join(re.findall(r'[^\W_]+', liscio(str(detto or ''))[:1000]))} "
    if riga not in chi:
        return ""
    dette = [r for r, dov_e in _nominate(chi, frase) if not _PARAGONE.search(frase[max(0, dov_e - 60):dov_e + 1])]
    if dette:
        return "" if riga in dette or len(dette) > 1 or _parole(chi[dette[0]]) & _parole(valore) else (
            f"NON SCRITTO: {lettere}{riga} e' nella riga di «{chi[riga][:60]}», e tu parli di «{chi[dette[0]][:60]}», che sta alla riga {dette[0]}: la sua casella e' {lettere}{dette[0]}." + insisti)
    for m in _NOME.finditer(detto):
        parti = m[0].split()
        if len(parti) > 2 and liscio(parti[0]) not in _DI_PERSONA and (not (prima := detto[:m.start()].rstrip()) or prima[-1] in ".:;!?" or liscio(parti[0]) in colonne and liscio(parti[1]) not in ("di", "de", "da", "del", "la", "lo")):   # «Aggiorno Ivo Conti», «Metri Ivo Conti»
            parti = parti[1:]
        if not {liscio(parti[0]), liscio(parti[-1])} & _DI_PERSONA and not re.search(r"\b(?:di|a|per) $", detto[:m.start()]) or _NON_PERSONE.search(liscio(" ".join(parti))):
            continue
        suo = _parole(" ".join(parti))
        e_lui = lambda r: suo <= parole.get(r, set()) or all(any(_e_lo_stesso(p, q) for q in parole.get(r, ())) for p in suo) or bool(x := _parole(chi.get(r))) and x <= suo   # «Conti» e' Ivo Conti; «Conti Ada» no  # noqa: E731, B023
        if not suo or suo & (colonne | _parole(valore)) or e_lui(riga) or _PARAGONE.search(liscio(detto[max(0, m.start() - 60):m.start()])):
            continue
        altrove = [r for r in parole if e_lui(r)]
        if len(altrove) == 1:
            return f"NON SCRITTO: {lettere}{riga} e' nella riga di «{chi[riga][:60]}», e tu parli di «{' '.join(parti)}», che sta alla riga {altrove[0]}: la sua casella e' {lettere}{altrove[0]}." + insisti
        if not altrove:
            return (f"NON SCRITTO: {lettere}{riga} e' nella riga di «{chi[riga][:60]}», e tu parli di «{' '.join(parti)}», che in questo foglio non c'e'. Se va messo nel foglio e' una riga nuova: pc_foglio con «che»: «aggiungi» e tutti i suoi dati." + insisti)
    uno = {p: [r for r, n in chi.items() if p in _parole(n)] for m in _SOLO_IL_NOME.finditer(detto) if (p := liscio(m[1])) in _DI_PERSONA and p not in colonne | _parole(valore) and not _PARAGONE.search(liscio(detto[max(0, m.start() - 60):m.start() + 3]))}
    if len(uno) == 1 and len(sue := next(iter(uno.values()))) == 1 and sue[0] != riga:   # «Metri di Rita», e Rita e' una sola
        return f"NON SCRITTO: {lettere}{riga} e' nella riga di «{chi[riga][:60]}», e tu parli di «{chi[sue[0]][:60]}», che sta alla riga {sue[0]}: la sua casella e' {lettere}{sue[0]}." + insisti
    return ""


_DA_AGGIUNGERE = re.compile(r"\b(?:aggiun\w*|inser\w*|nuov[oaie]|anche|tutt[oaie]|ognun\w*|ogni|altr[oaie]|rest[oi]|total\w*|somm\w*|ordin\w*|scambi\w*|add\w*|new|all|every|others?)\b")   # Ivo e' da mettere in fondo, e intanto si sistemano gli altri


# In minuscolo sono anche parole di tutti i giorni: «la rosa», «il viola», «la marina».
_ANCHE_PAROLE = frozenset("""rosa viola bianca santa santo vittoria marina gemma perla stella luna fiore gloria grazia serena chiara clemente felice pia pio sole alba aurora angelo bruno leone margherita massimo massima costanza speranza libero libera franco franca guida mina
    giusto giusta vera marca duca natale pasquale primo secondo quinto settimo domenica sabato italia asia africa neve celeste gioia letizia prudenza modesto onesto fortunato mare rocco salvatore benedetto benedetta bella fabbro ferro rossi bianchi neri verdi piatti conti pace costa
    monti villa fontana ferrari sala testa basso basile gallo""".split())


# «rosa ha pagato», «la signora Conti deve 40 euro»: li' e' una persona anche se la parola e' di tutti i giorni (1/1/2027)
_AGISCE = re.compile(r"(?:(?:non|mi|ci|ti|gli|le|si|ne|lo|la|oggi|ieri|poi|invece|anche|adesso|ora) ){0,2}(?:ha|deve|paga|versa|vuole|prende|passa|viene|arriva|lascia|disdice|salda|torna|compra|rinuncia|e (?:venut|passat|arrivat|torna)[oa]|has|paid|pays)\b")
_SIGNORA = re.compile(r"\b(?:signor[aei]?|sig|sigra|dottor\w*|dott|avvocat\w|maestr[oa]|zi[oa]|nonn[oa]|suor|don) $")
# «era quello sotto», «è l'ultimo della lista»: la riga l'ha detta col posto, non col nome
_COL_POSTO = re.compile(r"\bquell[oaie] (?:che|di sotto|di sopra|sotto|sopra|dopo|prima|accanto|in fondo|in cima)\b|\b(?:l |il |la |all |al |alla )(?:ultim[oa]|penultim[oa]|prim[oa]|second[oa]|terz[oa])\b|\b(?:riga|nome) (?:sotto|sopra|dopo|prima)\b")
_GIORNI_E_MESI = frozenset("lunedi martedi mercoledi giovedi venerdi sabato domenica gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split())
# fra il nome della voce e la cifra: «casa 310», «l'olio passa a 9», «70 euro di benzina»
_COLLA = frozenset("a ad al alla alle ai agli e ora adesso passa passano costa costano diventa diventano sono sta stanno fa fanno vale valgono di del della dei delle da euro eur il lo la i gli le l un una per in quest anno mese metti segna scrivi aggiorna porta portalo portala su c ne ho abbiamo speso pagato".split())


# «tornando a casa», «il pranzo portato a casa», «il bar sotto casa»: dice dove, non di quale voce si parla
_DICE_DOVE = re.compile(r"\b(?:\w+(?:are|ere|ire|ando|endo|ato|ata|ati|ate|uto|uta)|torno|vado|vengo|torna|tornavo|andavo) (?:a|da|in|verso) $|\b(?:sotto|vicino|vicino a|davanti a|fuori|dietro|di fronte a|accanto a) $")


def _con_la_cifra(frase: str, dove: int, nome: str, valore: str) -> bool:
    """In un foglio di spese la riga e' quella nominata accanto alla cifra: «ho speso 125 per il pranzo portato a casa» non parla della casa."""
    prima, dopo = frase[:dove + 1], frase[dove + 1 + len(nome):]
    if _DICE_DOVE.search(prima):
        return False
    if not re.fullmatch(r"-?\d+(?:,\d+)?", valore):
        return True
    cifre = [p for p in re.findall(r"\d+", valore) if int(p)]
    if not cifre:
        return True
    for pezzo in (dopo, " ".join(reversed(prima.split()))):
        parole = pezzo.split()
        if cifre[0] in parole and all(p in _COLLA for p in parole[:parole.index(cifre[0])]):
            return True
    return False


def _di_chi_parlava(dati: bytes, a: dict, chiesto: str, riga: int, spiegazione: str, lettere: str) -> str:
    """La spiegazione dice solo «Aggiorno i metri»: se l'utente ha nominato una persona sola, che nel foglio non c'e', e di quella riga non ha detto niente, la riga non e' la sua (31/12/2026)."""
    chi, parole, colonne = _righe(dati, a)
    detto = liscio(chiesto)
    if riga not in chi or _DA_AGGIUNGERE.search(detto) or re.search(rf"\b(?:casell[ae]|cell[ae]|righ?[ae]|cell|row|zelle|zeile)\b[^.;\n]{{0,20}}\b(?:[a-z]{{1,3}})?{riga}\b|\b{re.escape(lettere.lower())}{riga}\b", detto) or re.search(r"\b(?:total\w*|somma)\b", liscio(chi[riga])):
        return ""   # la casella l'ha detta lui, o e' un conto
    # Chi ha nominato, fra quelli del foglio: per intero, o col solo nome o cognome se e' una persona e ce n'e' una sola. Anche in minuscolo: chi parla a voce non mette maiuscole (1/1/2027, controllo del codice).
    frase = f" {' '.join(re.findall(r'[^\W_]+', detto))} "
    if _COL_POSTO.search(frase):
        return ""
    sue_parole = {p[:5] for p in _parole(chi[riga])}
    if len(sue_parole) > 1 and all(any(q.startswith(p[:4]) for q in frase.split()) for p in sue_parole):   # «di vino bianchi ne ho 20», e la riga e' «Vino bianco»
        return ""
    fonte = lambda dove: bool(_PARAGONE.search(frase[max(0, dove - 60):dove + 1]))  # noqa: E731
    di_persone = 2 * sum(bool(_parole(n) & _DI_PERSONA) for n in chi.values()) >= len(chi)   # «Rita mi ha dato 30 euro per l'affitto», in un foglio di spese: la riga «Casa» non e' di nessuno
    di_cognome = lambda p: p in _ANCHE_PAROLE or p in _DI_PERSONA or bool(re.search(rf"(?<![^\W_]){re.escape(p.capitalize())}(?![^\W_])", chiesto))  # noqa: E731
    omonimi = []   # «rita neri ha pagato», e nel foglio c'e' Rita Bassi: non e' lei
    nominate = dict(_nominate(chi, frase))
    pezzi: dict[str, set[int]] = {}
    for r, n in chi.items():
        if _NOME.fullmatch(n) or _parole(n) & _DI_PERSONA:
            for p in _parole(n):
                pezzi.setdefault(p, set()).add(r)
    for p, rr in pezzi.items():
        if len(rr) == 1 and len(p) >= 3 and p not in colonne and not rr & set(nominate) and (m := re.search(rf" {re.escape(p)} ", frase)) and (p in _DI_PERSONA or re.search(rf"(?<![^\W_]){p}(?![^\W_])", detto) and re.search(rf"(?<![^\W_]){p[:1].upper()}", chiesto)) and (p not in _ANCHE_PAROLE or re.search(rf"(?<=[^.!?\n] ){p.capitalize()}(?![^\W_])", chiesto)) or \
                len(rr) == 1 and di_persone and len(p) >= 3 and p not in colonne and not rr & set(nominate) and (m := re.search(rf" {re.escape(p)} ", frase)) and (_SIGNORA.search(frase[:m.end() - len(p) - 1]) or _AGISCE.match(frase[m.end():]) and not re.search(r" (?:i|gli|le|dei|delle|un|una) $", frase[:m.start() + 1])):
            davanti = re.search(r"([^\W_]+) $", frase[:m.start() + 1])
            if not (davanti and davanti[1] in _DI_PERSONA and davanti[1] not in _parole(chi[next(iter(rr))])):   # «ivo conti» non e' Ada Conti
                lui = _parole(chi[next(iter(rr))])
                if di_persone and p in _DI_PERSONA and len(lui) > 1 and (d := re.match(r"([^\W\d_]{3,}) ", frase[m.end():])) and d[1] not in lui and d[1] not in colonne and di_cognome(d[1]) and not _AGISCE.match(f"{d[1]} "):
                    omonimi.append((f"{p.capitalize()} {d[1].capitalize()}", m.start()))
                    continue
                nominate[next(iter(rr))] = m.start()
    for m in re.finditer(r" ([^\W\d_]{3,})(?= )", frase):   # «beppe ha pagato», e nel foglio c'e' Giuseppe
        if m[1] in _DIMINUTIVI and m[1] not in pezzi and len(loro := [r for r, n in chi.items() if _DIMINUTIVI[m[1]] & _parole(n)]) >= 1:
            if riga in loro:
                return ""
            if len(loro) == 1:
                nominate.setdefault(loro[0], m.start())
    if not di_persone:   # «la bolletta di casa è 90»: la riga e' «Bollette»
        nominate = {r: d for r, d in nominate.items() if not voce_di_un_altra(frase[:d + 1])}
        if la_dice(chi[riga], detto, [chi[r] for r in nominate]):
            return ""
    senza = chiesto
    for n, _d in omonimi:
        senza = re.sub(rf"(?i){n.replace(' ', r'\s+')}", " ", senza)
    if riga in nominate or _parla_di_lei(parole, colonne, riga, f"{senza} {spiegazione}" if not omonimi else senza):
        return ""
    valore = str(a.get("valore") if a.get("valore") is not None else "").strip().lower().replace(".", ",")
    nominate = {r: d for r, d in nominate.items() if not fonte(d) and not (liscio(chi[r]).strip() in _GIORNI_E_MESI and re.search(r" (?:da|dal|dalla|fino a|entro|dopo|prima di) $", frase[:d + 1]))
                and (di_persone or _con_la_cifra(frase, d, " ".join(re.findall(r"[^\W_]+", liscio(chi[r]))), valore))}
    fuori = {}
    for m in _NOME.finditer(chiesto):
        if liscio(m[0].split()[0]) in _DI_PERSONA and not _NON_PERSONE.search(liscio(m[0])):
            fuori[" ".join(m[0].split())] = frase.find(f" {' '.join(re.findall(r'[^\W_]+', liscio(m[0])))} ")
    if not fuori and not re.search(r"(?<=[^.!?\n] )[A-ZÀ-Ý]", chiesto.strip()):
        for m in re.finditer(r" ([^\W\d_]{3,}) ([^\W\d_]{3,}) ", frase):
            if m[1] in _DI_PERSONA and m[1] not in _ANCHE_PAROLE | set(pezzi) | colonne:
                fuori[" ".join(x.capitalize() for x in m.groups() if x == m[1] or x in pezzi or x in _ANCHE_PAROLE)] = m.start()
        for m in re.finditer(r" ([^\W\d_]{3,})(?= )", frase):   # «giovanni ha pagato 50»
            if di_persone and m[1] in _DI_PERSONA and m[1] not in _ANCHE_PAROLE | set(pezzi) | colonne and _AGISCE.match(frase[m.end() + 1:]) and not any(liscio(n).startswith(m[1]) for n in fuori):
                fuori[m[1].capitalize()] = m.start()
    fuori.update({n: d for n, d in omonimi if not any(liscio(n) == liscio(x) for x in fuori)})
    ignote = [n for n, d in fuori.items() if not fonte(max(d, 0)) and not any(any(_e_lo_stesso(p, q) and p != q for q in _parole(x)) for p in _parole(n) for x in chi.values()) and not any(_parole(n) <= _parole(x) or _parole(x) <= _parole(n) for x in chi.values()) and not _parole(n) <= parole[riga]]
    if not di_persone and re.fullmatch(r"-?\d+(?:,\d+)?|=.*", valore) and not re.search(rf"(?<![\d,.]){re.escape(re.sub(r',0+$', '', valore))}(?![\d]|[,.]\d)", detto.replace(".", ",")):
        return ""   # un numero che non ha detto lui: e' un conto (il saldo che passa al mese dopo)
    if len(nominate) == 1 and not ignote:
        r = next(iter(nominate))
        return "" if _parole(chi[r]) & _parole(a.get("valore")) else (
            f"NON SCRITTO: {lettere}{riga} e' nella riga di «{chi[riga][:60]}», e l'utente parla di «{chi[r][:60]}», che sta alla riga {r}: la sua casella e' {lettere}{r}. Se invece e' proprio la riga di «{chi[riga][:60]}» quella da cambiare, ripeti la stessa chiamata.")
    if len(ignote) != 1 or nominate or not di_persone:
        return ""
    if (no := di_un_altro(chi, parole, colonne, lettere, riga, f"per {ignote[0]}", a.get("valore"))) or _parole(ignote[0]) & _parole(a.get("valore")):
        return no
    return (f"NON SCRITTO: {lettere}{riga} e' nella riga di «{chi[riga][:60]}», e l'utente parla di «{ignote[0]}», che in questo foglio non c'e'. Se va messo nel foglio e' una riga nuova: pc_foglio con «che»: «aggiungi»; se non si capisce chi e', chiedilo all'utente. "
            f"Se invece e' proprio la riga di «{chi[riga][:60]}» quella da cambiare, ripeti la stessa chiamata.")


_COMUNI_DI_VOCE = frozenset("totale totali somma resto spese costi costo spesa prezzo importo quota varie altro altre altri voce voci mese anno settimana euro numero data note nuovo nuova primo prima ultimo ultima foglio file tabella elenco lista casa".split())


_DI_TANTI = re.compile(r"\b(?:aggiun\w*|inser\w*|nuov[oaie]|anche|tutt[oaie]|ognun\w*|ogni|altr[oaie]|rest[oi]|scambi\w*|add\w*|new|all|every|others?)\b")


# Le parole come le lascia «sola»: senza doppie («affitto» → «afito»)
_PAGAMENTI = re.compile(r"(?:afit|bolet|rat[ae]$|cost|spes|quot|canon|abonament|prez|tarif|pagament|contribut|rimbors|serviz|mensil|noleg|acquist)")
_DICE_QUANTO = re.compile(r"(?<![^\W_])(?:cost\w*|e|va|vano|pasa\w*|sale|salgono|salit\w|scende|sces\w|viene|vengono|fa|fano|diventa\w*|sta|stano|sono|era|meti\w*|segna\w*|pag\w+|scriv\w+|coregi\w*|agiorna\w*|porta\w*|cost|is|now)(?![^\W_])|[:=]")
_ALTRA_COSA = re.compile(r"(?<![^\W_])(?:un|una|uno)(?![^\W_])|\d")
_UN_POSTO = re.compile(r"(?<![^\W_])(?:dopo|prima|in|a|al|ala|ale|ai|da|dal|dala|verso|vicino|davanti|soto|sopra|con|col|nel|nela)(?:\s(?:di|del|dela|a|al|ala|la|il|lo|le|i))?\s{0,2}$")


_NON_E_LEI = re.compile(r"[,:]\s{0,3}(?:e\s|ma\s|invece\s)?(?:la|il|lo|le|i|gli|quel\w?|ho|abiamo)\s|,\s{0,3}l['’]|(?<![^\W_])(?:resta|restano|rimane|lascia\w*|non toc\w*|com['’]\s?e|no)(?![^\W_])")


def _e_di_lei(frase: str, parola: str, nome: str, numero: str) -> bool:
    """In «la palestra per la pallavolo ci costa 780» quel numero e' della palestra. «Per la moto 210 e per la macchina 400», «dopo la palestra una pizza, 18 euro», «la bolletta della luce è 85» con la riga «Bolletta acqua»: no."""
    sue = [p for p in re.findall(r"[^\W\d_]{4,}", nome) if p not in _COMUNI_DI_VOCE and not re.fullmatch(r"(?:del|dal|nel|sul|al|col|per|con|tra|fra|sopra|soto|ogni|from|with)\w{0,2}", p)]
    nude = [p for p in sue if not _PAGAMENTI.match(p)]
    if not nude or not all(re.search(rf"(?<![^\W_]){re.escape(p[:max(4, len(p) - 1)])}[^\W\d_]{{0,2}}(?![^\W_])", frase) for p in nude):
        return False   # «Patate al forno», e lui ha detto «la pasta al forno»
    frase = frase[:2000]
    for m in re.finditer(rf"(?<![^\W_]){re.escape(parola)}[^\W\d_]{{0,2}}(?![^\W_])", frase):
        # «la bolletta Enel della palestra è 85»: e' la bolletta. «Il costo della palestra» e' la palestra (il sesto ricontrollo, 1/1/2027)
        if (q := re.search(r"([^\W\d_]{3,})\s(?:di|del|dela|delo|dei|dele|degli)\s{0,2}$", frase[max(0, m.start() - 60):m.start()])) and not re.match(r"(?:cost|spes|prez|quot|canon|import|tarif|rat[ae]$|riga|voce|casela|abonament|mensil|euro?$)", q[1]):
            continue
        for n in re.finditer(rf"(?<![\d,.]){re.escape(numero)}(?!\d|[,.]\d*[1-9])", frase):
            if n.start() > m.end():
                mezzo = frase[m.end():n.start()]
                if _NON_E_LEI.search(mezzo):   # «il cappuccino resta com'è, la brioche va a 1,70»
                    continue
                if re.fullmatch(r"\s(?:a\s|in\s)?(?:euro?\s|€\s?)?", mezzo) and not _UN_POSTO.search(frase[:m.start()]):   # «palestra 55», «alza il cappuccino a 1,80»
                    return True
                if len(mezzo) <= 70 and _DICE_QUANTO.search(mezzo) and not _ALTRA_COSA.search(mezzo) and not _UN_POSTO.search(frase[:m.start()]):
                    return True
            elif re.fullmatch(r"\s{0,2}(?:euro?|€)?\s{0,2}(?:a|ala|al|per|di|dela|del|sula|sul|nela|nel|for|to)(?:\s(?:la|il|lo|l'|le|i|the))?\s{0,2}", frase[n.end():m.start()]):
                return True
    return False


def _di_un_altra_voce(chi: dict[int, str], colonne: set, riga: int, chiesto: str, valore, lettere: str) -> str:
    """«La palestra per la pallavolo ci costa 780 euro, non 640», e l'AI sta per cambiare «Pullmino per le trasferte», che e' 640 anche lui (1/1/2027): l'utente ha nominato una voce sola del foglio, e non e' questa."""
    sola = lambda t: re.sub(r"([^\W\d_])\1", r"\1", liscio(t))  # noqa: E731 - «pulmino» e «pullmino»
    detto = sola(chiesto)
    comuni = {sola(p) for p in _COMUNI_DI_VOCE | colonne}
    radici = {r: {p[:max(4, len(p) - 1)] for p in re.findall(r"[^\W\d_]{4,}", sola(n)) if p not in comuni} for r, n in chi.items()}
    dette = lambda r: {p for p in radici[r] if re.search(rf"(?<![^\W_]){re.escape(p)}[^\W\d_]{{0,2}}(?![^\W_])", detto)}  # noqa: E731
    if riga not in radici or not radici[riga] or dette(riga) or la_dice(chi[riga], liscio(chiesto)) or re.search(rf"\b(?:righ?[ae]|row|zeile)\b[^.;\n]{{0,20}}\b{riga}\b", detto):
        return ""
    altre = [r for r in radici if r != riga and any(sum(p in q for q in radici.values()) == 1 for p in dette(r))]
    if len(altre) != 1:
        return ""
    numero = re.sub(r",0+$", "", str(valore if valore is not None else "").strip().replace(".", ",").replace("€", "").strip())
    la_frase = next((f for f in re.split(r"[!?;\n]|\.(?!\d)", detto) if re.search(rf"(?<![\d,.]){re.escape(numero)}(?!\d|[,.]\d*[1-9])", f.replace(".", ","))), "") if re.fullmatch(r"-?\d+(?:,\d+)*", numero) else ""
    la_frase = la_frase.replace(".", ",")
    if not la_frase or _DI_TANTI.search(la_frase) or not any(_e_di_lei(la_frase, p, sola(chi[altre[0]]), numero) for p in dette(altre[0])):
        return ""   # un numero che non ha detto lui (un conto, un altro lavoro), o che vale per piu' righe
    return (f"NON SCRITTO: questa e' la riga di «{chi[riga][:60]}», e l'utente parla di «{chi[altre[0]][:60]}», che sta alla riga {altre[0]}: la sua casella e' {lettere}{altre[0]}. Se invece e' proprio la riga di «{chi[riga][:60]}» quella da cambiare, ripeti la stessa chiamata.")


def _dal_nome(dati: bytes, a: dict, detto: str, chiesto: str = "") -> str:
    """Lo stesso con «quale»: «Piero Pace» e la spiegazione che parla di Ivo Conti, che nel foglio non c'e' ancora (31/12/2026: i suoi 5 metri sono finiti a Piero). Solo fra due persone."""
    chi, parole, colonne = _righe(dati, a)
    sue = [r for r, n in chi.items() if liscio(n) == liscio(a["quale"]).strip()]
    col = next((c for c, n in valori_mancanti._apri(dati, a)[2].nomi.items() if liscio(str(n or "")) == liscio(a.get("colonna") or "")), None)
    if len(sue) == 1 and col is not None and not (_parole(chi[sue[0]]) & _DI_PERSONA) and (no := _di_un_altra_voce(chi, colonne, sue[0], chiesto, a.get("valore"), _lettere(col))):
        return no
    if len(sue) != 1 or not _NOME.fullmatch(chi[sue[0]]):
        return ""
    return (di_un_altro(chi, parole, colonne, _lettere(col), sue[0], detto, a.get("valore")) or _di_chi_parlava(dati, a, chiesto, sue[0], detto, _lettere(col))) if col is not None else ""


def _lettere(n) -> str:
    if not isinstance(n, int):
        return str(n)
    fuori = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        fuori = chr(65 + r) + fuori
    return fuori


async def guarda(stato: dict, a: dict, spiegazione, chiedi, chiesto: str = "") -> str:
    """Il rifiuto, con la chiamata giusta: una volta sola per ogni casella. "" = si puo' scrivere, o non si sa."""
    m, quale = _CASELLA.fullmatch(str(a.get("casella") or "").strip()), isinstance(a.get("quale"), str) and a["quale"].strip()
    if a.get("che") != "scrivi" or not (m or quale) or not str(spiegazione or chiesto or "").strip():
        return ""
    questa = (str(a.get("file")), str(a.get("casella") or "").upper(), liscio(quale or ""), liscio(str(a.get("colonna") or "")))
    if questa in stato.get("caselle_di_altri", ()):
        return ""
    dati, _nome = await valori_mancanti._letto(a, chiedi)
    no = ""
    if dati:
        with contextlib.suppress(Exception):   # un foglio che non si capisce: lo dice il PC
            spiegazione = spiegazione or ""
            no = await argini.in_corsia("documenti", lambda: _dal_nome(dati, a, str(spiegazione), str(chiesto or "")[:4000]) if quale else di_un_altro(*_righe(dati, a), m[1].upper(), int(m[2]), str(spiegazione), a.get("valore")))
            if not no and m:
                no = await argini.in_corsia("documenti", _di_chi_parlava, dati, a, str(chiesto or "")[:4000], int(m[2]), str(spiegazione)[:1000], m[1].upper())
                if not no:
                    chi, _p, colonne = await argini.in_corsia("documenti", _righe, dati, a)
                    no = "" if _parole(chi.get(int(m[2]))) & _DI_PERSONA else _di_un_altra_voce(chi, colonne, int(m[2]), str(chiesto or "")[:4000], a.get("valore"), m[1].upper())
    if no:
        stato.setdefault("caselle_di_altri", set()).add(questa)
    return no
