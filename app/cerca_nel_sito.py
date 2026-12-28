"""La cosa che l'utente vuole non e' nella pagina, e il sito ha una casella per cercare: la cerca l'app (26/12/2026).

Su un vivaio con migliaia di piante un'AI vera ha letto nove volte «questo sito ha la sua ricerca: scrivi li'», e nove volte ha cercato «Ciclamino», «Kenzia» e «Stella» dentro la pagina che aveva davanti: tre piante su cinque non le ha mai
trovate. Un'altra volta, col vivaio gia' aperto, ha chiesto di aprire «kenzia», «limone»: parole senza indirizzo, e il browser le cercava su internet, fuori dal sito che aveva detto l'utente. Le cure delle piante se l'e' inventate.
Cercare in un sito non cambia niente e non manda niente a nessuno: lo fa l'app, una volta per ogni cosa, e se fra i risultati ce n'e' uno solo con quel nome apre la sua pagina.
- fai():    la pagina ha risposto che quella cosa li' non c'e';
- invece(): sta per uscire dal sito per cercarla.

Solo le parole che ha scritto l'utente, mai quelle inventate dall'AI ne' quelle lette in un documento; mai con un modulo riempito a meta' davanti. Solo sul server."""
from __future__ import annotations

import re

from . import elenco_di_prima, elenco_visto, estranei, lavoro_pc, pc_pagina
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


# ---- le caselle dei siti visti

_TESTATA = re.compile(r"\(https?://(?:www\.)?([^/\s)]{3,80})[^\s)]{0,300}\)")
_INDIRIZZO = re.compile(r"\((https?://[^\s)]{4,300})\)")
_VOCE = re.compile(r"(?m)^\d{1,3}\. (campo di testo|area di testo|pulsante|link): ([^\n]{1,160})$")
_STATO_DEL_CAMPO = re.compile(r"\s*\((?:contiene «[^»]*»|spento|chiuso|aperto|obbligatorio)\)")
_SU_INTERNET = re.compile(r"\b(?:su|in|sul|sull'|da|via|con) ?(?:internet|google|web|rete|bing|duckduckgo)\b|\bonline\b|\baltr[io] sit[io]\b|\baltrove\b|\bon the (?:web|internet)\b|\bim (?:internet|netz)\b|\bsur (?:internet|le web)\b|\ben internet\b|\bna (?:internet|web)\b")
_UN_INDIRIZZO = re.compile(r"://|\w\.[a-z]{2,}(?:\W|$)|localhost", re.IGNORECASE)


def segna(stato: dict, esito: str) -> None:
    """La casella di ricerca della pagina che ha davanti, e il suo indirizzo: serve quando sara' in un'altra."""
    _ha_letto(stato, esito)
    if not (dove := _INDIRIZZO.search(esito[:600])) or not (host := _TESTATA.search(esito[:600])) or pc_pagina.RISULTATI.search(dove[1]) and host[1].lower() in (stato.get("ricerche_dei_siti") or {}):
        return
    casella, _tasto = pc_pagina.casella_cerca({"elementi": [{"t": m[1], "n": _STATO_DEL_CAMPO.sub("", m[2]).strip()} for m in _VOCE.finditer(esito[:30_000])]})
    if casella:
        stato.setdefault("ricerche_dei_siti", {})[host[1].lower()] = (casella, dove[1])


def _ha_letto(stato: dict, esito) -> None:
    """Le pagine viste di ogni sito: l'indirizzo e quello che c'era scritto."""
    esito = str(esito or "")
    if (dove := _INDIRIZZO.search(esito[:900])) and (host := _TESTATA.search(esito[:900])):
        pagine = stato.setdefault("pagine_dei_siti", {}).setdefault(host[1].lower(), [])
        if len(pagine) < 80 and not esito.startswith(("Errore", "NON ", "FERMATO")):
            pagine.append(liscio(re.sub(r"[-_+]|%20", " ", dove[1])) + "\n" + liscio(re.sub(r"(?m)^\d{1,3}\. (?:campo di testo|area di testo)[^\n]{0,300}$", "", esito[:12_000])))


def _voci_del_file(a: dict) -> list[str]:
    """Di che cosa parla il file: i titoli delle parti, o la prima colonna."""
    lista = lambda x: x if isinstance(x, list) else []  # noqa: E731
    tavole = [t for t in [*(f.get("righe") for f in lista(a.get("fogli")) if isinstance(f, dict)), a.get("tabella"), *(p.get("tabella") for p in lista(a.get("sezioni")) if isinstance(p, dict))] if isinstance(t, list)]
    voci = [p.get("titolo") for p in lista(a.get("sezioni")) if isinstance(p, dict)] + [next(iter(r.values()), "") if isinstance(r, dict) else r[0] if isinstance(r, list) and r else "" for t in tavole for r in t[:60]]
    return list(dict.fromkeys(" ".join(v.split()).strip(" .:*") for v in voci if isinstance(v, str) and 3 <= len(v.strip()) <= 60))[:80]


def mai_lette(stato: dict, a: dict) -> str:
    """Cinque piante chieste «sul sito…», due pagine lette, e nel foglio le cure delle altre tre scritte a memoria: sbagliate (AI vera, 27/12/2026). Il file non nasce finche' non le ha guardate, due volte al massimo.
    Tace se del sito non ha letto la pagina di nessuna: allora i dati stanno da un'altra parte. "" = va bene, o non si sa."""
    chiesto = estranei.intera(stato) or ""
    basso, volte = chiesto.lower(), int(stato.get("mai_lette_dette") or 0)
    siti = [h for h in stato.get("pagine_dei_siti") or {} if h in basso]
    if len(siti) != 1 or volte >= 2 or _SU_INTERNET.search(liscio(chiesto)) or siti[0] not in (stato.get("ricerche_dei_siti") or {}):
        return ""
    sue = [v for v in _voci_del_file(a) if _sue(v, chiesto)]
    pagine = stato["pagine_dei_siti"][siti[0]]
    c_e = lambda v, t: re.search(rf"(?<![a-z0-9]){re.escape(liscio(v))}(?![a-z0-9])", t)  # noqa: E731
    sua_pagina = [v for v in sue if any(c_e(v, p.partition("\n")[0]) for p in pagine)]
    mai = [v for v in sue if not any(c_e(v, p) for p in pagine)]
    if len(sue) < 2 or not sua_pagina or not mai:
        return ""
    stato["mai_lette_dette"] = volte + 1
    return (f"NON CREATO ANCORA: su {siti[0]} non hai mai letto {', '.join(f'«{v}»' for v in mai)}, e quello che ci hai scritto non viene da li'. L'utente vuole i dati di quel sito. "
            f"Aprile adesso, una per volta: pc_browser_apri con {{\"cosa\": \"{liscio(mai[0])}\"}}, e lo stesso per le altre: le cerca l'app dentro al sito. Poi rifai il file coi dati letti.")


def restando(stato: dict, a: dict) -> tuple[str, str, str, str] | None:
    """(la cosa, la casella, la pagina della casella, il sito): vuole aprire delle parole che non sono un indirizzo, e il sito che ha detto l'utente e' gia' aperto e sa cercarle. None = si apre e basta."""
    chiesto, mano = estranei.intera(stato) or "", str(a.get("mano") or 1)
    if a.get("serie") or (stato.get("moduli_a_meta") or {}).get(mano) or _SU_INTERNET.search(liscio(chiesto)):
        return None
    siti, basso = stato.get("ricerche_dei_siti") or {}, chiesto.lower()
    aperto = re.sub(r"^www\.", "", str((stato.get("browser_dove") or {}).get(mano) or "").lower())
    detti = [h for h in siti if h in basso]
    host = aperto if aperto in siti and (aperto in basso or aperto == stato.get("sito_scelto")) else detti[0] if len(detti) == 1 else aperto if aperto in siti else next(iter(siti), "") if len(siti) == 1 and not aperto else ""   # finito fuori, sulla ricerca di internet: si torna li'
    if not host or host not in basso and host != stato.get("sito_scelto"):
        return None
    parole = re.sub(rf"(?i)\bsite:|\b(?:https?://)?(?:www\.)?{re.escape(host)}\S*", " ", " ".join(str(a.get("cosa") or a.get("url") or "").split()))
    parole = re.sub(r"(?<=[^\W\d_])[-_+](?=[^\W\d_])", " ", parole) if " " not in parole.strip() and not _sue(parole, chiesto) else parole   # «felce-di-boston»: finiva su internet (AI vera, 27/12/2026)
    if _UN_INDIRIZZO.search(parole) or re.search(lavoro_pc._SITI, liscio(parole)) or not (cosa := _la_piu_lunga(parole, chiesto)):
        return None
    return cosa, *siti[host], host


def _la_piu_lunga(parole: str, chiesto: str) -> str:
    """«Kenzia cura inverno»: il pezzo piu' lungo che ha scritto anche l'utente; a pari lunghezza il primo."""
    if cosa := _sue(parole, chiesto):
        return cosa
    pp, meglio = parole.split()[:12], ""
    for quante in range(min(5, len(pp)), 0, -1):
        for i in range(len(pp) - quante + 1):
            if meglio := _sue(" ".join(pp[i:i + quante]), chiesto):
                return meglio
    return ""


# ---- la pagina di quella cosa, se e' una sola

_UN_GESTO = re.compile(r"\b(?:aggiung\w*|rimuov\w*|togli\w*|elimin\w*|compr\w*|acquist\w*|prenot\w*|ordin\w*|disdi\w*|annull\w*|iscri\w*|invi\w*|mand\w*|condivid\w*|segui|salva\w*|stampa\w*|scaric\w*|accedi|esci|carrello|preferit\w*|"
                       r"add|remove|delete|buy|book|order|cancel|send|share|follow|save|print|download|sign|log|cart|basket|wishlist|hinzufug\w*|entfern\w*|kauf\w*|buch\w*|bestell\w*|warenkorb|ajout\w*|supprim\w*|achet\w*|reserv\w*|command\w*|panier|"
                       r"anad\w*|agreg\w*|elimin\w*|quitar|pedir|carrito|adicion\w*|remov\w*|encomend\w*|carrinho|pagina|page|seite|risultat\w*|results?|filtr\w*|ordina)\b")


def _il_suo_link(risultati: str, cosa: str) -> tuple[int, str] | None:
    """(numero, nome) dell'unico link dei risultati che e' quella cosa. Due, o nessuno: sceglie chi legge."""
    giusti, vicini, piatta = [], [], liscio(cosa)
    for m in re.finditer(r"(?m)^(\d{1,3})\. link: ([^\n]{2,200})$", risultati[:30_000]):
        nome = elenco_visto._senza_tipo(m[2])
        nudo = liscio(re.sub(r"\s*\([^()]*\)\s*$", "", nome)).strip(" .:»«\"'")
        if nudo == piatta or liscio(nome).strip(" .:»«\"'") == piatta:
            giusti.append((int(m[1]), nome))
        elif re.search(rf"(?<![a-z0-9]){re.escape(piatta)}(?![a-z0-9])", liscio(nome)) and len(nome.split()) <= 14 and not _UN_GESTO.search(liscio(nome)):
            vicini.append((int(m[1]), nome))
    return giusti[0] if len(giusti) == 1 else vicini[0] if not giusti and len(vicini) == 1 else None


def che_cosa(stato: dict, nome: str, a: dict, esito: str) -> tuple[str, str, str] | None:
    """(la cosa da cercare, la casella, l'indirizzo della pagina dove sta: "" = questa), o None."""
    chiesto = estranei.intera(stato) or ""
    if not chiesto or not nome.startswith("pc_browser_") or a.get("serie") or (stato.get("moduli_a_meta") or {}).get(str(a.get("mano") or 1)):
        return None
    if nome == "pc_browser_apri" and (m := _LA_VUOLE.search(esito)):
        return (cosa, m[2], "") if (cosa := _sue(m[1], chiesto)) else None
    if nome == "pc_browser_apri" and (fine := re.search(r"/([^/?#]{3,80})/?$", str(a.get("url") or a.get("cosa") or ""))) and elenco_di_prima._NON_C_E.search(esito[:4000]) and (host := _TESTATA.search(esito[:600])):   # ha inventato l'indirizzo: «/piante/kenzia»
        suo = (stato.get("ricerche_dei_siti") or {}).get(host[1].lower())
        return (cosa, *suo) if suo and (cosa := _sue(re.sub(r"[-_+.]|%20", " ", re.sub(r"(?i)\.(?:html?|php|aspx?)$", "", fine[1])), chiesto)) else None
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
    trovato = che_cosa(stato, nome, a, esito)
    segna(stato, esito)
    if not trovato:
        return esito
    return await _cerca(stato, a, trovato, usa, 1, f"«{trovato[0]}» in quella pagina non c'era: l'ho cercato io nella casella «{trovato[1]}» del sito") or esito


async def invece(stato: dict, a: dict, usa) -> str:
    """«Apri kenzia», col sito giusto gia' aperto: la si cerca li'. "" = si apre quello che ha detto."""
    if not (trovato := restando(stato, a)):
        return ""
    return await _cerca(stato, a, trovato[:3], usa, 2, f"L'utente ha detto di guardare su {trovato[3]}: «{trovato[0]}» l'ho cercato io li', nella casella «{trovato[1]}», e non su internet")


async def _cerca(stato: dict, a: dict, trovato: tuple[str, str, str], usa, volte: int, detto: str) -> str:
    """I risultati, o la pagina di quella cosa se e' una sola. "" = non si e' potuto, o l'ha gia' cercata."""
    cosa, casella, dove = trovato
    mano, gia = a.get("mano") or 1, stato.setdefault("cercati_nel_sito", {})
    chiave = ((stato.get("browser_dove") or {}).get(str(mano), ""), liscio(cosa))
    if gia.get(chiave, 0) >= volte or sum(gia.values()) >= QUANTE:
        return ""
    gia[chiave] = gia.get(chiave, 0) + 1
    scritti = stato.setdefault("browser_scritto", {})
    prima = scritti.get(str(mano))
    try:
        if dove and (await usa("pc_browser_apri", {"url": dove, "mano": mano, "spiegazione": "Torno alla ricerca del sito"})).startswith(("Errore", "FERMATO")):
            return ""
        risultati = await usa("pc_browser_scrivi", {"mano": mano, "nome": casella, "testo": cosa, "invio": True, "sostituisci": True, "spiegazione": f"Cerco «{cosa[:40]}» nel sito"})
    finally:
        if prima is None:   # non e' un messaggio da mandare
            scritti.pop(str(mano), None)
        else:
            scritti[str(mano)] = prima
    if risultati.startswith("FERMATO"):
        return risultati
    if risultati.startswith("Errore"):
        return ""
    _ha_letto(stato, risultati)
    if suo := _il_suo_link(risultati, cosa):
        pagina = await usa("pc_browser_clicca", {"mano": mano, "numero": suo[0], "nome": suo[1], "spiegazione": f"Apro la pagina di «{cosa[:40]}»"})
        if not pagina.startswith(("Errore", "NON ")):
            _ha_letto(stato, pagina)
            return pagina if pagina.startswith("FERMATO") else f"({detto}, e ho aperto la sua pagina: eccola.)\n{pagina}"
    return f"({detto}. Questi sono i risultati: per saperne di piu' apri la sua pagina.)\n{risultati}"
