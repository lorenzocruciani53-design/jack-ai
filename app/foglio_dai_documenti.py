"""«Fammi un foglio Excel: la ditta, il prezzo finito e fino a quando vale»: le righe le scrive l'app, dai documenti che ha letto (28/12/2026).

Con l'AI gratuita quel foglio usciva giusto due volte su sei, e sbagliato ogni volta in un modo diverso: una riga ripetuta otto volte, le colonne al posto delle righe, le frasi al posto delle caselle. Rimetterlo
a posto dopo vuol dire rincorrerli tutti; ma quei tre dati l'app li legge gia' da sola, con certezza. E l'AI, invece di riscrivere tutto, manda solo il titolo: con quella a pagamento costa meno.
- componi(): le righe giuste, o None. Solo se OGNI colonna chiesta e' una che qui si sa leggere, e in OGNI documento di quel genere c'e'. Se no resta la strada di prima (una_riga_ognuno.py), che dice chi manca;
- nota():    dopo la lettura, all'AI: le righe le metto io;
- al_posto(): prima di crea_file; gia_fatto(): e' nato giusto, e l'AI ci vuole rimettere mano.
Solo codice, sul server."""
from __future__ import annotations

import datetime
import json
import re

from . import di_quale_documento, documenti, entro_quando, mai_aperti, ordine_chiesto, segnaposto_pieni, una_riga_ognuno
from .quale_riga import liscio

# ---- le colonne che ha chiesto. Una parola che qui non si conosce, e si lascia fare all'AI

_ARTICOLI = r"(?:(?:e|ed|poi|anche|con|per ognun[oa]|per ciascun[oa]|di ognun[oa]|di ciascun[oa]|metti|mettici|scrivi|scrivici|voglio|colonne|and|the)\s|(?:il|lo|la|i|gli|le)\s|l['’]\s?|(?:suo|sua)\s){0,6}"   # ogni parola in un modo solo, e poche volte: con «le colonne» detto anche intero, un testo che lo ripete non finiva mai
_NOME = r"(?:nome (?:della |dell['’])?)?(?:ditta|azienda|impresa|fornitore)"
_DI_CHI = r"(?: (?:del|dell['’]|di ogni|di ciascun) ?(?:preventivo|offerta))?"
_COLONNE = (
    ("ditta", re.compile(rf"{_ARTICOLI}(?P<n>{_NOME})")),
    ("prezzo", re.compile(rf"{_ARTICOLI}(?P<n>(?:prezzo|importo|costo|totale)(?: (?:finito|finale|totale|complessivo|tutto compreso|iva compresa|con (?:l['’] ?)?iva))?){_DI_CHI}")),
    ("scadenza", re.compile(rf"{_ARTICOLI}(?P<n>(?:data di )?scadenza|fino a quando (?:vale|e valid[oa])|entro quando (?:vale|scade)|quando scade|validita){_DI_CHI}")),
    ("numero", re.compile(rf"{_ARTICOLI}(?P<n>numero (?:del |di )?preventivo|numero (?:dell['’] ?)?offerta)")),
)
# «cioe' col montaggio e l'IVA» spiega il prezzo di prima: e' il totale
_SPIEGA = re.compile(r"(?:cioe|ossia|ovvero|quindi)?\s?(?:(?:e|con|col|compres[oi]|inclus[oi]|tutto compreso)\s)?(?:(?:il|la|l['’])\s?)?(?:montaggio|iva|trasporto|posa|installazione|manodopera)(?: (?:e|,) (?:(?:il|la|l['’])\s?)?(?:montaggio|iva|trasporto|posa|installazione|manodopera))*(?: compres[oiae]| inclus[oiae])?")
_IN_CHE_ORDINE = re.compile(r"(?:e\s)?(?:in ordine\b.*|dal(?:la|l['’])? (?:piu|meno)\b.*|ordinat[oiae]\b.*|mess[oiae] in ordine\b.*)")
_DOVE = re.compile(r"(?:e\s)?(?:salva\w{0,4}|chiama\w{0,4}|mettilo|sempre|li dentro|dentro|nella stessa cartella|nella cartella|in quella cartella)\b.*")
_TESTATA = re.compile(r".*\b(?:foglio(?: (?:di )?excel)?|tabella(?: (?:in |di )?excel)?|excel|xlsx)\b")
_NON_E_UNA_DITTA = re.compile(r"\b(?:preventivo|offerta|fattura|ricevuta|attestato|certificato|contratto|documento|oggetto|spettabile|spett|gentile|egregio|data|pagina|copia|riepilogo|listino|ordine)\b")


def _colonne(chiesto: str) -> list[tuple[str, str]] | None:
    """[(che cos'e', il nome della colonna)], nell'ordine in cui le ha dette. None = ne vuole una che qui non si sa leggere, o i fogli sono due."""
    if len([1 for g, _t in di_quale_documento.pezzi(chiesto) if g == "foglio"]) != 1:
        return None
    sue = " ".join(liscio(di_quale_documento.di(chiesto, "foglio")[0][:1500]).split()).rstrip(" .!?")
    testata = _TESTATA.match(sue)
    if not testata or re.search(r"[.!?]\s", sue[testata.end():]):   # altre frasi dopo: possono chiedere altro
        return None
    resto = re.sub(r"\A[\s:,]*(?:con(?: dentro)?(?: le colonne)?[\s:]+)?", "", sue[testata.end():])
    fuori: list[tuple[str, str]] = []
    pezzi = [p.strip() for p in re.split(r"[,;:]\s*", resto) if p.strip()]
    while pezzi:
        p = pezzi.pop(0)
        if _IN_CHE_ORDINE.fullmatch(p) or _DOVE.fullmatch(p) or fuori and fuori[-1][0] == "prezzo" and _SPIEGA.fullmatch(p):
            continue
        suo = next(((che, m) for che, come in _COLONNE if (m := come.match(p)) and (m.end() == len(p) or p[m.end()] == " ")), None)
        if not suo or any(c == suo[0] for c, _n in fuori):
            return None
        che, m = suo
        nome = {"ditta": "Ditta", "scadenza": "Scadenza" if "scad" in m["n"] else "Valido fino al", "numero": "Numero"}.get(che) or m["n"].capitalize()
        fuori.append((che, nome))
        if coda := re.sub(r"\A(?:e|ed)\s", "", p[m.end():].strip()):   # «il prezzo e la scadenza», «il prezzo dal meno caro»
            pezzi.insert(0, coda)
    return fuori if len(fuori) >= 2 and fuori[0][0] == "ditta" else None


# ---- le righe

def componi(stato: dict, chiesto, oggi: datetime.date | None = None) -> list[list] | None:
    """Il foglio intero, coi nomi delle colonne in cima. None = non si sa fare con certezza."""
    chiesto, oggi = str(chiesto or "")[:6000], oggi or datetime.date.today()
    di_jack = {liscio(re.split(r"[\\/]", str(n))[-1]) for n in stato.get("messi_sul_pc") or ()}   # la lettera che ha appena scritto, riletta, non e' un preventivo
    letti = {d: t for d, t in (stato.get("documenti_letti") or {}).items() if liscio(re.split(r"[\\/]", str(d))[-1]) not in di_jack}
    if len(letti) < 3 or any(c.get("vuoti") or mai_aperti._restano(stato, li) for li, c in (stato.get(mai_aperti.CHIAVE) or {}).items()):   # uno mai aperto, o dove non si legge niente: il foglio uscirebbe a meta'
        return None
    si_puo, v = una_riga_ognuno._tutti_o_quali(chiesto, oggi)
    if not si_puo or not (colonne := _colonne(chiesto)):
        return None
    righe, scadono, nomi = [], {}, []
    for dove, testo in una_riga_ognuno._letti({"documenti_letti": letti}):
        campi, quando = una_riga_ognuno._carta(dove, testo, oggi)["campi"], entro_quando.di(testo, oggi)
        numeri = {m[1] for m in segnaposto_pieni._IL_SUO_NUMERO.finditer(testo[:6000]) if re.search(r"\d", m[1])}
        prezzo = max(campi["totale",]["numeri"]) if ("totale",) in campi else None
        ditta = segnaposto_pieni._nome(testo)
        dati = {"prezzo": None if prezzo is None else segnaposto_pieni._coi_punti(prezzo), "scadenza": quando and f"{quando:%d/%m/%Y}", "numero": next(iter(numeri)) if len(numeri) == 1 else None}
        if not any(dati.values()) and not re.search(r"€|\beuro\b", testo, re.I):   # le misure del vano: un'altra cosa
            continue
        dati["ditta"] = ditta if ditta and not _NON_E_UNA_DITTA.search(liscio(ditta)) else None
        if any(not dati[che] for che, _n in colonne) or v and not quando:
            return None
        nomi.append(liscio(ditta))
        scadono[dove] = quando
        righe.append((dove, [dati[che] for che, _n in colonne]))
    if len(righe) < 3 or len(set(nomi)) * 2 <= len(nomi):   # in cima c'e' sempre lo stesso nome: e' di chi li ha raccolti, non della ditta
        return None
    buoni = {d for d, _g in entro_quando.voluti(scadono, v, oggi)} if v else set(scadono)
    giuste = [r for d, r in righe if d in buoni]
    if not giuste:
        return None
    foglio = {"formato": "excel", "fogli": [{"nome": "Foglio1", "righe": [[n for _c, n in colonne], *giuste]}]}
    ordine_chiesto.nel_documento(foglio, chiesto)
    return foglio["fogli"][0]["righe"]


# ---- dove si usa

def nota(stato: dict, chiesto, oggi: datetime.date | None = None) -> str:
    """In fondo ai documenti appena letti."""
    righe = componi(stato, chiesto, oggi)
    if not righe:
        return ""
    return (f"\n\nIL FOGLIO EXCEL lo compila l'app da questi documenti ({len(righe) - 1} righe: {', '.join(righe[0])}). Quando e' il momento chiama crea_file con «formato»: «excel», «titolo» e «cartella», e niente altro: "
            "le righe non scriverle tu.")


def al_posto(stato: dict, chiesto, argomenti: dict, oggi: datetime.date | None = None) -> tuple[dict, str]:
    """(gli argomenti di crea_file con le righe dell'app, la nota per l'AI)."""
    che = str(argomenti.get("formato") or "").strip().lower().lstrip(".")
    if documenti.SINONIMI.get(che, che) != "excel" or not (righe := componi(stato, chiesto, oggi)):
        return argomenti, ""
    stato["foglio_dell_app"] = {"righe": righe, "nome": ""}
    return ({**{k: v for k, v in argomenti.items() if k not in ("fogli", "tabella", "sezioni", "testo", "contenuto")}, "fogli": [{"nome": "Foglio1", "righe": righe}]},
            f" Le righe le ha messe l'app, lette dai documenti, e sono queste: {json.dumps(righe, ensure_ascii=False)[:6000]}. Quando ne parli all'utente parla di queste. Il foglio e' finito: non aggiungere e non cambiare niente.")


def nato(stato: dict, nome: str) -> None:
    """Il file c'e' davvero."""
    if (f := stato.get("foglio_dell_app")) and nome:
        f["nome"] = liscio(re.split(r"[\\/]", str(nome))[-1])


def gia_fatto(stato: dict, chiesto, a: dict, nuovo: bool, oggi: datetime.date | None = None) -> str:
    """Il foglio e' nato giusto, e l'AI lo rifa' con un altro titolo o ci rimette le righe. "" = va avanti."""
    f = stato.get("foglio_dell_app") or {}
    if not f.get("nome"):
        return ""
    if nuovo:
        che = str(a.get("formato") or "").strip().lower().lstrip(".")
        if documenti.SINONIMI.get(che, che) != "excel" or componi(stato, chiesto, oggi) != f["righe"]:   # intanto ha letto altri documenti: si rifa'
            return ""
    else:
        file = a["file"][0] if isinstance(a.get("file"), list) and a["file"] else a.get("file")
        if a.get("che") not in ("aggiungi", "scrivi", "compila", "ordina", "togli") or liscio(re.split(r"[\\/]", str(file or "").strip())[-1]) != f["nome"]:
            return ""
    return f"GIA' A POSTO: «{f['nome']}» l'ha compilato l'app dai documenti, con tutte le righe e nell'ordine chiesto, ed e' rimasto cosi'. Non rifarlo: vai avanti con quello che manca, e se hai finito rispondi."
