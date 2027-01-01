"""Tutte le risposte che il programma da' da solo, in fila: sorteggi, codice fiscale, conti, date, elenchi, lettere. «Allora, senti, quanto fa venticinque per quattro?» vale come «25 per 4» (1/1/2027).

Chi parla dice i numeri a parole, comincia con «ehm» e finisce con «secondo te»: la frase com'e' ha la precedenza, poi si prova quella ripulita. Dove le parole contano come parole (un testo da
scrivere in morse, una lettera da contare) i numeri non si toccano."""
from __future__ import annotations

import re
from datetime import datetime

from . import a_caso, codice_fiscale, comuni, conti_detti, conti_di_scuola, conti_esatti, conti_piccoli, date_piccole, cucina, dubbi_di_italiano, elenchi_piccoli, feste_e_giorni, formule_svelte, compiti_svelti, frasario, indovinelli, animali, coniugazioni, cose_fisse, lettere_e_parole, luoghi, maniere, misure_svelte, ore_e_minuti, parole_italiane, risposte_svelte, santi, si_sa, soldi_svelti, sole_e_luna, testi_piccoli, turni, verbi_inglesi

_PRIMA = re.compile(r"(?i)\A(?:(?:allora|senti|ehm+|eh|ecco|dunque|ma|e|ok|okay|ciao|ehi|jack|scusa(?:mi)?|per favore|mi (?:dici|sai dire|puoi dire|diresti)|sai dirmi|puoi dirmi|potresti dirmi|mi sapresti dire|mi potresti dire|mi ricordi|ricordami|toglimi una curiosità|(?:una )?curiosità|domanda veloce|dimmi un po'?|dimmi|sapresti dirmi|sai|vorrei sapere|volevo sapere|volevo chiederti|ti volevo chiedere|una cosa|un'informazione|secondo te)[ ,:]{1,3}){1,6}")
_DOPO = re.compile(r"(?i)(?:[ ,]{1,3}(?:secondo te|per favore|per piacere|grazie(?: mille)?|scusa|jack|lo sai|me lo dici|dai|in tutto)){1,3}[ ?!.]{0,4}\Z")
_PAROLE_VERE = re.compile(r"(?i)\b(?:letter[ae]|parol[ae]|fras[ei]|test[oi]|morse|spelling|sillab\w+|farfallino|scritt[oa]|acronimo|sigla|iniziali|vocali|consonanti|alfabetic\w+|nomi|maiuscol\w+|minuscol\w+)\b|[«\"“:\n]")


def _sui_numeri(t: str, adesso: datetime) -> str:
    return a_caso.risposta(t) or turni.risposta(t, adesso.date()) or ore_e_minuti.risposta(t, adesso.date()) or codice_fiscale.risposta(t) or conti_esatti.risposta(t) or conti_piccoli.risposta(t, adesso.date()) or date_piccole.risposta(t, adesso) or risposte_svelte.risposta(t, adesso) or elenchi_piccoli.risposta(t) or conti_di_scuola.risposta(t) or feste_e_giorni.risposta(t, adesso.date()) or soldi_svelti.risposta(t, adesso.date())


# Con un articolo dopo parla di qualcosa che ha gia' scritto: «metti in maiuscolo il titolo»
_DUE_PUNTI = re.compile(r"(?i)^((?:metti(?:mi)?|scrivi(?:mi)?|trasforma|ordina(?:mi)?) (?:tutto )?in (?:maiuscolo|minuscolo|stampatello|ordine alfabetico(?=[^?\n]*,))|ordina(?:mi)? alfabeticamente(?=[^?\n]*,)) (?!(?:il|lo|la|i|gli|le|un|una|quest\w+|quell\w+|tutt\w+|solo|e|ogni|per|con|su|di|de\w+|ne\w+|ogn\w+)\b|l')(?=\S)")


def pulita(testo: str) -> str:
    """Senza «allora senti» e «secondo te»; i numeri a parole in cifre, se la frase non parla di parole."""
    t = _DOPO.sub("", _PRIMA.sub("", " ".join(testo.split()))).strip()
    if not _PAROLE_VERE.search(t):
        nuova = conti_detti.cifre(t)
        t = nuova if re.sub(r"\d", "", nuova) != re.sub(r"\d", "", t.lower()) else t
    return t


def risposta(testo, adesso: datetime) -> str:
    if not isinstance(testo, str):
        return ""
    if len(testo) <= 300 and ":" not in testo:   # «metti in ordine alfabetico pera, mela e uva», senza i due punti
        testo = _DUE_PUNTI.sub(lambda m: re.sub(r"(?i)^ordina(?:mi)? alfabeticamente", "metti in ordine alfabetico", m[1]) + ": ", testo, count=1)
    return _risposta(testo, adesso) or (_risposta(liscia, adesso) if len(testo) <= 220 and (liscia := maniere.liscia(testo)) else "")


def _risposta(testo: str, adesso: datetime) -> str:
    if pronta := _sui_numeri(testo, adesso) or testi_piccoli.risposta(testo) or lettere_e_parole.risposta(testo) or parole_italiane.risposta(testo) or dubbi_di_italiano.risposta(testo) or cucina.risposta(testo) or luoghi.risposta(testo) or formule_svelte.risposta(testo) or coniugazioni.risposta(testo) or misure_svelte.risposta(testo) or cose_fisse.risposta(testo) or frasario.risposta(testo) or verbi_inglesi.risposta(testo) or comuni.risposta(testo) or sole_e_luna.risposta(testo, adesso) or santi.risposta(testo, adesso) or si_sa.risposta(testo) or indovinelli.risposta(testo) or animali.risposta(testo) or compiti_svelti.risposta(testo):
        return pronta
    if len(testo) > 220 or "\n" in testo.strip() or (t := pulita(testo)).lower() == testo.strip().lower() or len(t) < 6:
        return ""
    return _sui_numeri(t, adesso) or lettere_e_parole.risposta(t) or parole_italiane.risposta(t) or dubbi_di_italiano.risposta(t) or cucina.risposta(t) or luoghi.risposta(t) or formule_svelte.risposta(t) or coniugazioni.risposta(t) or misure_svelte.risposta(t) or cose_fisse.risposta(t) or frasario.risposta(t) or verbi_inglesi.risposta(t) or comuni.risposta(t) or sole_e_luna.risposta(t, adesso) or santi.risposta(t, adesso) or si_sa.risposta(t) or indovinelli.risposta(t) or animali.risposta(t) or compiti_svelti.risposta(t)
