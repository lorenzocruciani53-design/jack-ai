"""«Metti il titolo in rosso», con un sito o un programma aperto in Jack Code (1/1/2027).

«Metti il titolo», «cambia lo sfondo», «il menu a sinistra»: sono anche le parole di chi usa il computer, e Jack prendeva il lavoro per uno da fare con mouse e tastiera. All'AI arrivavano gli strumenti dello schermo e non
quelli dei file: la pagina che aveva appena scritto lei non poteva piu' cambiarla. Che cosa c'e' nella cartella pero' si sa gia', lo dicono le istruzioni: se sono pagine o programmi, e la richiesta ne cambia un pezzo
senza nominare programmi, siti di altri o cose del computer, si lavora sui file.

Solo regole."""
from __future__ import annotations

import re

from . import il_sito_e_questo, lavoro_pc

_I = re.IGNORECASE
_ELENCO = re.compile(r"(?:Cartella|File del progetto) adesso:\n(.{1,20000}?)(?:\n\n|\Z)", re.S)
_VOCE = re.compile(r"(?m)^\s{0,20}(?:- )?(?:[^\n/]{1,80}/){0,6}(?P<nome>[^\n/]{1,120}?)\.(?P<tipo>[a-z0-9]{1,8})(?=\s|$)", _I)
_PAGINE = frozenset(("html", "htm", "php", "css", "jsx", "tsx", "vue", "svelte", "astro"))
_PROGRAMMI = _PAGINE | frozenset(("py", "js", "mjs", "ts", "java", "cs", "cpp", "c", "go", "rs", "rb", "kt", "swift", "sh", "bat", "ps1", "lua"))
_CARTE = frozenset(("doc", "docx", "odt", "rtf", "xls", "xlsx", "xlsm", "ods", "ppt", "pptx", "pdf"))
_CAMBIA = re.compile(r"\b(?:mett\w{1,6}|cambi\w{1,6}|aggiung\w{1,6}|aggiunt\w|togli\w{0,5}|leva\w{0,4}|spost\w{1,6}|ingrandisci\w{0,3}|rimpicciolisci\w{0,3}|fai|fall[oaie]|fammi|falle|rend\w{1,6}|sistem\w{1,6}|corregg\w{1,6}|aggiust\w{1,6}|allinea\w{0,4}|"
                     r"centra\w{0,4}|color\w{1,6}|sostitui\w{1,6}|scriv\w{1,6}|inseri\w{1,6}|elimin\w{1,6}|cancell\w{1,6}|nascond\w{1,6}|mostra\w{0,4}|voglio|vorrei|dev(?:e|ono)|arrotonda\w{0,4}|scurisci\w{0,3}|schiarisci\w{0,3}|"
                     r"non (?:funziona|va|fa|si (?:vede|apre|legge|preme|chiude))|si vede male|change|make|add|remove|move|fix|put|replace|center|hide|show)\b", _I)
# un pezzo di pagina, o di programma
_UN_PEZZO = re.compile(r"\b(?:titol[oi]|sottotitol[oi]|scritt[ae]|pulsant[ei]|bottone|bottoni|men[uù]|logo|intestazione|testata|sfondo|color[ei]|sezion[ei]|bord[oi]|icon[ae]|font|caratter[ei]|immagin[ei]|galleria|link|animazion[ei]|"
                       r"footer|header|banner|campo|campi|modulo|form|punteggio|livell[oi]|timer|animali|palline|title|button|background|colou?r|section|score|level|border)\b", _I)
_LA_PAGINA = re.compile(r"\b(?:nell[ae]|sull[ae]|dell[ae]|all[ae]|la|le|una|in)\s{1,3}(?:mi[ae]\s{1,3}|nostr[ae]\s{1,3}|nuov[ae]\s{1,3})?(?:pagin[ae]|home(?:page)?|landing)\b|\b(?:nel|sul|del|al|il)\s{1,3}(?:mio\s{1,3}|nostro\s{1,3})?sito\b|\b(?:on|in|to|of)\s{1,3}(?:the|my)\s{1,3}(?:page|site|website|homepage)\b", _I)
# del computer, di un programma o di una carta: qui il titolo e lo sfondo sono altri
_DEL_PC = re.compile(r"\b(?:desktop|scrivania|computer|pc|portatile|monitor|windows|mac|browser|stamp\w{1,6}|volume|luminosit[aà]|wi-?fi|bluetooth|cestino|download|scaricati|blocco schermo|schermata di blocco|sfondo (?:del(?:lo)? (?:schermo|telefono|cellulare))|"
                     r"barra (?:delle applicazioni|degli strumenti)|notific\w{1,6}|mouse|tastiera|wallpaper|taskbar|laptop|printer|apr(?:i|imi|ila|ilo|ire)|chiud(?:i|ilo|ila|ere)|clicca\w{0,3}|entra|accedi|vai su|cerca(?:mi)?)\b", _I)
_UNA_CARTA = re.compile(r"\b(?:document[oi]|word|excel|powerpoint|pdf|fogli[oa]?|presentazion[ei]|slide|diapositiv[ae]|lettera|relazione|tesi|curricul\w{1,3}|cv|contratt[oi]|volantin[oi]|locandin[ae]|fattur[ae]|verbal[ei]|circolar[ei]|"
                        r"foto|video|canzon[ei]|playlist|agenda|calendario|rubrica|mail|email|messaggi[oi]?|post|document|sheet|letter|slides|flyer)\b", _I)


def nella_cartella(istruzioni) -> tuple[set[str], int, int]:
    """Dalle istruzioni: i nomi dei file di codice della cartella aperta (senza l'estensione), quante pagine e quante carte ci sono."""
    if not isinstance(istruzioni, str) or not (m := None if "adesso:\n" not in istruzioni else _ELENCO.search(istruzioni, max(0, istruzioni.rfind("adesso:\n") - 30))):
        return set(), 0, 0
    voci = [(v["nome"].strip().lower(), v["tipo"].lower()) for v in _VOCE.finditer(m[1])]
    return {n for n, t in voci if t in _PROGRAMMI}, sum(t in _PAGINE for _n, t in voci), sum(t in _CARTE for _n, t in voci)


def sui_file(chiesto, istruzioni, cartella: str = "") -> bool:
    """La richiesta cambia un pezzo delle pagine o del programma che stanno nella cartella aperta?"""
    if not isinstance(chiesto, str) or not 0 < len(chiesto.strip()) <= 1500 or not _CAMBIA.search(chiesto):
        return False
    pagina = bool(_LA_PAGINA.search(chiesto))
    if not pagina and not _UN_PEZZO.search(chiesto):
        return False
    codice, pagine, carte = nella_cartella(istruzioni)
    if not codice or pagina and not pagine:
        return False
    nudo = il_sito_e_questo._FRA_VIRGOLETTE.sub(" ", chiesto)
    if _DEL_PC.search(nudo) or re.search(lavoro_pc._PROGRAMMI, nudo, _I) or lavoro_pc._INDIRIZZO.search(nudo) or il_sito_e_questo._IL_MIO.search(nudo) or il_sito_e_questo._di_un_altro(nudo, cartella.lower()):
        return False
    if re.search(rf"(?i)\b(?:su|da|di|on)\s{{1,3}}(?:{lavoro_pc._SITI})", nudo) and not re.search(r"(?i)\b(?:link|icon\w|collegament\w|pulsant\w)\b", nudo):   # «metti il link a Instagram» e' un pezzo di pagina
        return False
    return pagina or len(codice) > carte and not _UNA_CARTA.search(nudo)
