"""«Me lo cambi nel sito?», con la cartella del sito aperta in Jack Code (31/12/2026).

«Il biglietto ridotto passa da 6 a 7 euro, me lo cambi nel sito?»: la cartella aperta era il sito, con le sue cinque pagine, e un'AI vera ha aperto il browser e cercato «minigolf» su internet.
Se l'utente chiede di cambiare qualcosa nel «sito» senza dire quale, e nella cartella aperta ci sono delle pagine, il sito e' quello: si dice quali file sono, e con che cosa si comincia.

Si ferma una volta sola per richiesta: se insiste, si va dove vuole l'AI. Solo regole."""
from __future__ import annotations

import re

from . import collegamento_pc, documenti_suoi, estranei, lavoro_pc

_I = re.IGNORECASE
_NEL_SITO = re.compile(r"\b(?:nel|sul|del|dal|al|il)\s{1,3}(?:mio\s{1,3}|nostro\s{1,3}|suo\s{1,3})?sit(?:o|arello|ino)\b|\bsito\s{1,3}(?:mio|nostro)\b|\b(?:on|in|to|from)\s{1,3}(?:the|my|our)\s{1,3}(?:web\s?)?site\b|\bthe\s{1,3}(?:web\s?)?site\b", _I)
# un sito di altri, dove si entra: «cambia la password nel sito delle poste»
_DI_ALTRI = re.compile(r"\b(?:password|account|profilo|abbonament\w*|prenotazion\w*|ordine|carrello|iscri\w*|registr\w*|login|accedi|entra\w*|compra\w*|acquist\w*|cerca\w*|guarda\w*|online|su internet|browser|chrome|google|book\w*|order|sign)\b|https?:|www\.|\b[\w-]{2,40}\.(?:it|com|org|net|eu)\b", _I)
# «cambia l'ordine delle foto», «aggiungi una pagina con gli abbonamenti»: e' una pagina da scrivere, non un negozio dove entrare
_DA_SCRIVERE = re.compile(r"\b(?:scritt[ae]|titol\w|pagin\w{1,2}|sezion\w|pulsant\w|bottone|testo|foto|immagin\w|color\w|men[uù]|orari|page|button|title|text|prezz\w|tariff\w|(?:numero|telefono|recapito|mail|email)\s(?:per|delle)|(?:mensil|annual|trimestral|settimanal)\w)\b|\bda\s{1,3}\d[\d.,]*(?:\s?(?:euro|€))?\s{1,3}a\s{1,3}\d|\d\s?(?:euro\b|€)", _I)
_PAROLE_DA_PAGINA = re.compile(r"\b(?:abbonament\w*|prenotazion\w*|ordine|carrello|iscri\w*|registr\w*|compra\w*|acquist\w*|book\w*|order|sign)\b", _I)
_IL_MIO = re.compile(r"\b(?:il\s{1,3}mio|la\s{1,3}mia|i\s{1,3}miei|le\s{1,3}mie|my)\s{1,3}(?:nuov\w\s{1,3})?(?:abbonament|prenotazion|ordin|carrell|iscrizion|acquist|annunc|profil|account|resid|medic|numero|dati|targ|volo|taglia|indirizz|iban|order|booking)", _I)   # «cambia il mio abbonamento sul sito»: e' il suo conto li' dentro
_NOTI = re.compile(r"(?:amazon|ryanair|easyjet|wizz\w*|ita|trenitalia|italo|flixbus|booking|airbnb|expedia|ebay|subito|vinted|wallapop|idealista|immobiliare|aci|inps|inail|asl|spid|cup|anagraf\w*|agenzia|poste|enel|eni|tim|vodafone|wind\w*|iliad|fastweb|netflix|spotify|paypal|"
                   r"facebook|instagram|tiktok|linkedin|youtube|google|ikea|zalando|decathlon|unieuro|mediaworld|esselunga|conad|coop|just\s?eat|deliveroo|glovo|tripadvisor|thefork|satispay|telepass|wikipedia)", _I)
_SITO_E_NOME = re.compile(r"\b(?i:sito)\s{1,3}(?:(?i:web|internet|di|d[ae]l|dell[ao])\s{1,3}|(?i:dell)['’])?([\w'’-]{2,40})")
_FRA_VIRGOLETTE = re.compile(r"[«“\"][^»”\"\n]{1,200}[»”\"]|[\w.+-]{1,60}@[\w.-]{1,80}")
# «sul sito di Leaflet», «nel sito del comune»: di un altro, a meno che la cartella aperta si chiami cosi'
_IL_SITO_DI = re.compile(r"\b(?i:sito)\s{1,3}(?:web\s{1,3})?(?:(?P<di>di|d['’]|of)|dell['’]|dell[oae]|degli|dei|del(?=\s))\s{0,3}(?P<chi>[\w'’-]{2,40})")
_UN_UFFICIO = re.compile(r"(?:comun|operator|ospedal|fornitor|inps|inail|agenzi|banc|post[ae]|region|provinc|asl|scuol|universit|minister|gestor|corrier|assicuraz|compagni|produttor|motorizz|stat[oi]|govern|catast|camera|tribunal|ferrov|treni|acquedott|"
                        r"supplier|bank|council|hospital|school|carrier)", _I)


def _di_un_altro(chiesto: str, qui: str) -> bool:
    """«sul sito di Leaflet», «nel sito del comune», «nel sito amazon». «Il sito della pizzeria» invece puo' ben essere questo."""
    from . import tappe   # solo qui
    for m in _SITO_E_NOME.finditer(chiesto):
        nome = m[1]
        if nome.lower()[:-1] in qui or tappe._COMANDO.fullmatch(nome):
            continue
        if _NOTI.fullmatch(nome) or nome[0].isupper() and re.search(r"(?i)sito\s{1,3}(?:web\s{1,3}|internet\s{1,3})?$", chiesto[:m.start(1)]) and nome.lower() not in ("il", "la", "ora", "adesso", "poi", "e"):
            return True
    return any(m["chi"].lower()[:-1] not in qui and (bool(m["di"]) and m["chi"][0].isupper() or len(m["chi"]) > 2 and m["chi"].isupper() or bool(_UN_UFFICIO.match(m["chi"]))) for m in _IL_SITO_DI.finditer(chiesto))


_UN_MOTORE = re.compile(r"\s*(?:https?://)?(?:www\.)?(?:google|bing|duckduckgo|ecosia|qwant|yahoo|startpage|search\.brave)\.[a-z]{2,6}(?:\.[a-z]{2})?(?:/(?:search|webhp|ricerca)?(?:\?\S{0,900})?)?\s*", _I)
_TROVATA = re.compile(r"^\s*-\s*([^\n(]{1,200}?/index\.html?)\b", _I | re.MULTILINE)
_PAGINA = re.compile(r"^\s*([^\n(]{1,120}\.(?:html?|php|jsx|tsx|vue|svelte|astro))\s*\(", _I | re.MULTILINE)


_METTILO_NEL = re.compile(r"\b(?:mettil[oaie]|scrivil[oaie]|riportal[oaie]|aggiungil[oaie]|sistemal[oaie]|correggil[oaie])\s{1,3}(?:anche\s{1,3})?(?:nel|sul)\s", _I)


def forse(stato: dict, nome: str, argomenti: dict) -> bool:
    """Vale la pena di guardare che cosa c'e' nella cartella?"""
    if stato.get("sito_qui") or nome not in ("pc_browser_apri", "pc_apri", "ricerca_web") or not (stato.get("luogo_pc") or {}).get("cartella"):
        return False
    cosa = str((argomenti.get("url") if nome == "pc_browser_apri" else argomenti.get("cosa")) or "")
    if nome != "ricerca_web" and not _UN_MOTORE.fullmatch(cosa) and not (lavoro_pc.da_cercare(cosa) if nome == "pc_browser_apri" else lavoro_pc._UN_BROWSER.fullmatch(cosa)):
        return False   # un indirizzo preciso, o un file della cartella
    chiesto = _FRA_VIRGOLETTE.sub(" ", estranei._richiesta(stato)[:3000])
    if _IL_MIO.search(chiesto):
        return False
    qui = str(stato["luogo_pc"]["cartella"]).lower()
    chiesto = re.sub(r"(?i)\b(?:www\.)?([\w-]{3,40})\.(?:it|com|org|net|eu)\b", lambda m: " " if m[1].lower() in qui else m[0], chiesto)   # «sul sito verdolini.it», e la cartella e' la sua
    if _DA_SCRIVERE.search(chiesto):
        chiesto = _PAROLE_DA_PAGINA.sub(" ", chiesto)
    if _di_un_altro(chiesto, qui):
        return False
    return bool(_NEL_SITO.search(chiesto) and (documenti_suoi._CAMBIA.search(chiesto) or _METTILO_NEL.search(chiesto)) and not _DI_ALTRI.search(chiesto))


async def fermo(stato: dict, nome: str, argomenti: dict) -> str:
    """Che cosa rispondere al posto di aprire il browser. "" = si puo'."""
    if not forse(stato, nome, argomenti):
        return ""
    stato["sito_qui"] = True   # una volta sola, comunque vada
    luogo, utente = stato["luogo_pc"], stato["username"]
    esito = await collegamento_pc.chiedi(utente, luogo["pc"], "schema", {"cartella": luogo["cartella"]}, attesa=20)
    if pagine := _nomi(_PAGINA, esito):
        return (f"NON APERTO: il sito di cui parla l'utente e' la cartella aperta qui, e si cambia nei suoi file ({_elenco(pagine)}, e gli altri li' accanto). Non cercarlo su internet. "
                "Comincia ADESSO con cerca_nel_codice: la parola o il prezzo da cambiare, in tutti i file; poi modifica_file in ognuno dove sta, anche nei .js.")
    # la cartella aperta non e' il sito: ce n'e' uno fra le sue cose?
    esito = await collegamento_pc.chiedi(utente, luogo["pc"], "file_pc", {"azione": "cerca", "cerca": "index.htm"}, attesa=20)
    if pagine := _nomi(_TROVATA, esito):
        return (f"NON APERTO: prima di cercarlo su internet, guarda fra le cose dell'utente: qui sul suo computer c'e' {_elenco(pagine)}. Se e' il sito di cui parla, si cambia in quei file: pc_file_leggi con "
                "azione «leggi» sulla sua cartella, poi pc_file_cambia con azione «cambia_testo» in ognuno dove sta, anche nei .js. Se parla di un altro sito, richiama pc_browser_apri.")
    return ""


def _nomi(come: re.Pattern, esito) -> list[str]:
    return list(dict.fromkeys(p.strip() for p in come.findall(str(esito.get("testo") or "")))) if isinstance(esito, dict) and esito.get("ok") else []


def _elenco(nomi: list[str]) -> str:
    return ", ".join(f"«{n}»" for n in nomi[:12]) + ("…" if len(nomi) > 12 else "")
