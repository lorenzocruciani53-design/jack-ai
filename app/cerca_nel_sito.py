"""La cosa che l'utente vuole non e' nella pagina, e il sito ha una casella per cercare: la cerca l'app (26/12/2026).

Su un vivaio con migliaia di piante un'AI vera ha letto nove volte «questo sito ha la sua ricerca: scrivi li'», e nove volte ha cercato «Ciclamino», «Kenzia» e «Stella» dentro la pagina che aveva davanti: tre piante su cinque non le ha mai
trovate. Cercare in un sito non cambia niente e non manda niente a nessuno: lo fa l'app, una volta per ogni cosa, e all'AI arrivano i risultati.

Solo le parole che ha scritto l'utente, mai quelle inventate dall'AI ne' quelle lette in un documento; mai con un modulo riempito a meta' davanti. Solo sul server."""
from __future__ import annotations

import re

from . import elenco_visto, estranei, pc_pagina
from .quale_riga import liscio

QUANTE = 12   # per lavoro
_NON_C_E = re.compile(r"Non c'è niente con «([^«»\n]{2,80})» in tutta la pagina|Nella pagina non c'è «([^«»\n]{2,80})»: rileggi")
_QUI = re.compile(r"\(Questo sito ha la sua ricerca: scrivi nella casella «([^\n]{1,80}?)» il nome")
_ALTROVE = re.compile(r"\(La ricerca di questo sito sta in un'altra pagina: apri (https?://\S{4,160}) con pc_browser_apri e scrivi nella casella «([^\n]{1,80}?)» (?:il nome|«)")
_LA_VUOLE = re.compile(r"\(L'utente vuole «([^\n]{2,90}?)», e in questa pagina non c'e'\. Il sito ha la sua ricerca: pc_browser_scrivi con nome = «([^\n]{1,80}?)», testo = «")
_SENZA_CAMPO = "Il cursore non è in nessun campo"
# Quello che si fa in un sito, e le parole di ogni pagina: cercarle nella casella non porta da nessuna parte. (Sei lingue, senza accenti.)
_NON_UNA_COSA = re.compile(
    r"\b(?:prenot\w*|compr\w*|acquist\w*|carrell\w*|acced\w*|access\w*|login|log|registr\w*|iscri\w*|contatt\w*|orar\w*|ore|ora|telefon\w*|indirizz\w*|e?-?mail|prezz\w*|cost\w*|tariff\w*|invi\w*|mand\w*|conferm\w*|modific\w*|cambi\w*|annull\w*|disdi\w*|"
    r"cancell\w*|menu|home|cerc\w*|ricerc\w*|search\w*|pagin\w*|sit[oi]|info\w*|dat[ae]|giorn\w*|sfogli\w*|catalog\w*|elenc\w*|list\w*|apr\w*|chius\w*|apert\w*|dove|quando|quanto|come|numer\w*|codic\w*|ordin\w*|appuntament\w*|moduli?|domand\w*|richiest\w*|"
    r"book\w*|buy|cart|basket|sign|account|contact\w*|hours?|opening|phone|address|prices?|costs?|send|submit|confirm\w*|change|cancel\w*|page|site|dates?|days?|when|where|how|number|order|appointment|form|"
    r"termin\w*|buch\w*|kauf\w*|warenkorb|anmeld\w*|kontakt\w*|offnungszeit\w*|preis\w*|suche\w*|seite|datum|reserv\w*|acheter|panier|connexion|contacter|horaire\w*|prix|recherch\w*|rendez|comprar|carrito|precio\w*|horario\w*|contacto|buscar|pagina|fecha|cita|"
    r"carrinho|preco\w*|contato|marcar|consulta|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|oggi|domani|mattina|pomeriggio|sera|"
    r"il|lo|la|i|gli|le|l|un|uno|una|di|del|dello|della|dei|degli|delle|d|a|al|allo|alla|ai|agli|alle|da|dal|dalla|in|nel|nella|con|su|sul|per|tra|fra|e|o|the|of|for|and|or|to|on|at|der|die|das|und|fur|von|les|des|du|et|pour|el|los|las|y|para|os|as|um|uma)\b")


def _sue(cosa: str, chiesto: str) -> str:
    """La cosa com'e' scritta nella richiesta («Ciclàmino» = «ciclamino»), o "" se l'utente non ne ha parlato, se e' un'azione, un codice o un recapito."""
    cosa = " ".join(re.sub(r"\([^()]*\)?\s*$", "", cosa).split()).strip(" .:;,!?*«»\"'")
    piatta = liscio(cosa)
    if not 3 <= len(cosa) <= 60 or re.search(r"\d|@|\w\.\w|/", cosa) or not re.search(r"[a-z]{3}", _NON_UNA_COSA.sub(" ", piatta)):
        return ""
    piatto = liscio(chiesto)
    m = re.search(rf"\b{re.escape(piatta)}\b", piatto)
    if not m:
        return ""
    return chiesto[m.start():m.end()] if len(piatto) == len(chiesto) else piatta


def che_cosa(stato: dict, nome: str, a: dict, esito: str) -> tuple[str, str, str] | None:
    """(la cosa da cercare, la casella, l'indirizzo della pagina dove sta: "" = questa), o None."""
    chiesto = estranei.intera(stato) or ""
    if not chiesto or not nome.startswith("pc_browser_") or a.get("serie") or (stato.get("moduli_a_meta") or {}).get(str(a.get("mano") or 1)):
        return None
    if nome == "pc_browser_apri" and (m := _LA_VUOLE.search(esito)):
        return (cosa, m[2], "") if (cosa := _sue(m[1], chiesto)) else None
    if nome == "pc_browser_scrivi" and a.get("invio") and _SENZA_CAMPO in esito[:200]:   # «scrivi Ciclamino e premi Invio», senza dire dove: qui si scrive in un posto solo
        campi = [v[1] for v in elenco_visto._elenco(stato, nome, a).values() if v[0] in ("campo di testo", "area di testo")]
        return (cosa, campi[0], "") if len(campi) == 1 and pc_pagina._CERCA_QUI.search(campi[0]) and (cosa := _sue(str(a.get("testo") or ""), chiesto)) else None
    if nome not in ("pc_browser_elementi", "pc_browser_leggi", "pc_browser_clicca") or not (m := _NON_C_E.search(esito)) or not (cosa := _sue(elenco_visto._senza_tipo(m[1] or m[2]), chiesto)):
        return None
    if q := _QUI.search(esito):
        return cosa, q[1], ""
    if q := _ALTROVE.search(esito):
        return cosa, q[2], q[1]
    return None


async def fai(stato: dict, nome: str, a: dict, esito: str, usa) -> str:
    """Quello che ha risposto la pagina, o i risultati della ricerca del sito se la cosa li' non c'era. «usa(nome, argomenti)»: il browser di Jack sul PC."""
    if not (trovato := che_cosa(stato, nome, a, esito)):
        return esito
    cosa, casella, dove = trovato
    mano, gia = a.get("mano") or 1, stato.setdefault("cercati_nel_sito", set())
    chiave = ((stato.get("browser_dove") or {}).get(str(mano), ""), liscio(cosa))
    if chiave in gia or len(gia) >= QUANTE:
        return esito
    gia.add(chiave)
    scritti = stato.setdefault("browser_scritto", {})
    prima = scritti.get(str(mano))
    try:
        if dove and (await usa("pc_browser_apri", {"url": dove, "mano": mano, "spiegazione": "Torno alla ricerca del sito"})).startswith(("Errore", "FERMATO")):
            return esito
        risultati = await usa("pc_browser_scrivi", {"mano": mano, "nome": casella, "testo": cosa, "invio": True, "sostituisci": True, "spiegazione": f"Cerco «{cosa[:40]}» nel sito"})
    finally:
        if prima is None:   # non e' un messaggio da mandare
            scritti.pop(str(mano), None)
        else:
            scritti[str(mano)] = prima
    if risultati.startswith("FERMATO"):
        return risultati
    if risultati.startswith("Errore"):
        return esito
    return f"(«{cosa}» in quella pagina non c'era: l'ho cercato io nella casella «{casella}» del sito. Questi sono i risultati: per saperne di piu' apri la sua pagina.)\n{risultati}"
