"""«È arrivato il corriere con la merce: 24 pezzi del CT-118 e 40 del CT-205. Aggiornami le giacenze» (1/1/2027).

In giacenza ce n'erano 17, e un'AI vera ci ha scritto 24: i 17 di prima erano spariti. Quello che arriva si aggiunge, quello che si vende si toglie, e il conto lo fa il codice:
- mosse():   [(+1 o -1, quanti, le parole di che cosa)] dalla frase dell'utente. «Adesso sono 24», «in tutto», «ho contato» dicono quanti ce ne sono, e non sono mosse;
- campo():   in un programma o in un sito, sta per scrivere 24 dove c'e' scritto 17;
- foglio():  lo stesso in un foglio, con la chiamata giusta pronta.
Si ferma una volta sola per ogni casella: se voleva proprio 24, la stessa chiamata ripetuta passa. Solo regole, sta sul server."""
from __future__ import annotations

import json
import re

from . import conti_detti, elenco_visto, numero_detto
from .quale_riga import liscio

_PIU = re.compile(r"\b(?:(?:ri)?arrivat|(?:mi|ci) (?:sono |e )?arriva(?:no)?\b|consegnat|ricevut|comprat|acquistat|rientrat|entrat[oaie]\b|caric(?:a|ami|are|ato|ati|ata|ate|o|hiamo)\b|aggiung\w*|aggiunt|ho (?:ri)?pres[oaie]\b|"
                  r"delivered|arrived|received|restocked|bought|add(?:ed)?\b|geliefert|angekommen|erhalten|gekauft|livre[es]*\b|recu[es]*\b|achete|llegad|recibid|comprad|chegar|recebid)")
_MENO = re.compile(r"\b(?:vendut|(?:ho |abbiamo )?dat[oaie] via|uscit[oaie]\b|consumat|usat[oaie]\b|scaric(?:a|ami|are|ato|ati|ata|ate|o)\b|scala(?:mi|re|to|te|ti)?\b|rott[oaie]\b|rubat|buttat|regalat|spedit|tolt[oaie]\b|togli\w*|tolg\w*|bevut|mangiat|"
                   r"sold|shipped|used|broke|broken|gave away|verkauft|verbraucht|vendu[es]*\b|utilise|vendid|usad|gastad)")
# Dice quanti ce ne sono, non quanti sono arrivati
_QUANTI_SONO = re.compile(r"\b(?:in tutto|in totale|totale|complessiv\w*|(?:adesso|ora|oggi) (?:sono|ne (?:ho|abbiamo)\b(?! \w{2,12}(?:[aiu]t|t|s)[oaie]\b)|ce ne sono|siamo a)|(?:ne|me ne|ce ne) (?:rest|riman|sono rimast|abbiamo ancora|ho ancora)\w*|rest(?:a|ano)\b|rimast\w*|riman(?:e|gono)\b|"
                          r"contat[oaie]|inventario|port(?:a|ala|alo|ale|ali|ami) a|diventa(?:no)?|dev(?:e|ono) (?:essere|diventare)|(?:la )?giacenza (?:e|diventa|deve)|erano|era|in total|altogether|now (?:there )?(?:are|is)|left|remain\w*|insgesamt|au total|reste\w*|en total|quedan)\b")
_SCORTA = re.compile(r"\b(?:giacenz\w*|rimanenz\w*|esistenz\w*|disponibil\w*|scort[ae]|in magazzino|in casa|magazzino|stock|on hand|available|inventory|bestand|lagerbestand|vorrat|existencias?|estoque)\b")
_FORSE_SCORTA = re.compile(r"\b(?:quantit\w*|q\.? ?ta\b|qta|pezzi|n\.? ?pezzi|qty|quantity|menge|anzahl|quantite|cantidad|quantidade)\b")
# «Scorta minima», «quantità arrivata», «da ordinare»: li' il numero si scrive com'e'
_ALTRO = re.compile(r"\b(?:min\w*|max|mass\w*|sicurezza|riordin\w*|ordin\w*|arriv\w*|caric\w*|scaric\w*|consegn\w*|ricevut\w*|vendut\w*|entrat\w*|uscit\w*|moviment\w*|aggiung\w*|da |per |reorder|ordered|received|sold|moved|delivered)")
_E_UN_CARICO = re.compile(r"\b(?:carico|scarico|moviment\w*|causale|d\.?d\.?t\.?|bolla|arrivo merce|ordine|carrello|goods receipt|stock (?:in|out))\b")
# «Ha comprato 5 uova e non 3, correggi»: il numero nuovo va al posto di quello vecchio, non si somma
_CORREGGE = re.compile(r"\b(?:corregg\w+|corretto|sbagliat\w*|errore|invece (?:di|dei|che)|anziche|al posto (?:di|dei)|anzi|non (?:piu )?\d|erano \d+(?:[.,]\d+)? (?:e )?non|sostituisc\w+|wrong|instead of|rather than|fix|falsch|statt|au lieu|en vez|en lugar|em vez)\b")
# Di chi compra da lui, o di quello che ha consegnato lui: esce
_LUI_CONSEGNA = re.compile(r"(?<!mi )(?<!ci )(?<!me li )(?<!me le )\b(?:ho|abbiamo|i|we)(?: (?:gia|appena|just))? \Z")
_ALTRI = re.compile(r"(?<!mi )(?<!ci )\b(?:ha|hanno|has|have)(?: (?:gia|appena|just))? \Z")
_UN_CLIENTE = re.compile(r"\b(?:client[ei]|signor[aei]?|sig\w{0,3}|turist\w|ospit[ei]|qualcuno|negozio|bar|ristorante|customers?|client[es]s?|kund\w+)\b")
_UN_ORDINE = re.compile(r"\b(?:ordin[ei]|prenotazion[ei]|richiest[ae]|preventiv[oi]|orders?|bestellung\w*|commandes?|pedidos?|encomendas?) (?:di|da|per|of|for|uber|de|d')\b")
# «Quantità» e «Pezzi» sono la scorta solo se si parla del magazzino, e non in un elenco di ordini, di vendite o di arrivi
_MAGAZZINO = re.compile(r"\b(?:giacenz\w*|rimanenz\w*|magazzin\w*|scort[ae]|inventari\w*|dispens\w*|cantin\w*|depositi?o?|disponibil\w*|scaffal\w*|stock|inventory|warehouse|lager\w*|bestand\w*|existencias?|almacen|estoque)\b")
_UN_REGISTRO = re.compile(r"\b(?:ordin\w*|vendit\w*|vendut\w*|arriv\w*|acquist\w*|comprat\w*|fattur\w*|spes[ae]|boll[ae]|ddt|client\w*|consegn\w*|data|giorn\w*|moviment\w*|orders?|sales|customers?|date|purchases?)\b")
_FINE = re.compile(r"(?<!\d)[,.](?!\d)|(?<=\d)[,.](?!\d)|[;:!?\n]|\s(?:e|ed|and|und|et|y)\s")
_MASSIMO = 6000


def _intero(x) -> float | None:
    return numero_detto._valore(x)


def _bello(n: float) -> str:
    return f"{n:g}".replace(".", ",")


def _che_verso(frase: str, m: re.Match) -> int:
    """«Mi hanno consegnato 15 casse» entrano, «ho consegnato 15 casse al bar» escono; «un cliente ha comprato 3 lampade» escono. 0 = non si capisce."""
    davanti = frase[max(0, m.start() - 60):m.start()]
    if re.match(r"consegnat|delivered|geliefert|livre", m[0]) and _LUI_CONSEGNA.search(davanti):
        return -1
    if re.match(r"comprat|acquistat|(?:ri)?pres|bought|gekauft|achete|comprad", m[0]) and _ALTRI.search(davanti):
        return -1 if _UN_CLIENTE.search(davanti) else 0
    return 1


def mosse(chiesto) -> list[tuple[int, float, set[str]]]:
    """Quello che e' entrato o uscito, con le parole di che cosa: «24 quaderni a righe» → (1, 24, {"quaderni", "righe"})."""
    t = conti_detti.cifre(str(chiesto or "")[:_MASSIMO])
    if _CORREGGE.search(liscio(t)):
        return []
    fuori = []
    for frase in re.split(r"(?<!\d)[.](?!\d)|(?<=\d)[.](?=\s|$)|[;!?\n]", liscio(t))[:60]:
        versi = sorted([(m.start(), m.end(), _che_verso(frase, m)) for m in _PIU.finditer(frase)] + [(m.start(), m.end(), -1) for m in _MENO.finditer(frase)])[:30]
        if not versi:
            continue
        tagli = [m.end() for m in _FINE.finditer(frase)]
        for m in list(numero_detto._NUMERO.finditer(frase))[:40]:
            if (q := _intero(m[1])) is None or q <= 0 or numero_detto._NON_UN_VALORE.search(frase[max(0, m.start() - 20):m.start()]) or numero_detto._DOPO_NON.match(frase, m.end()) or re.match(r"\s?(?:€|euro\b|%|per ?cento)", frase[m.end():]):
                continue
            inizio, fine = max([x for x in tagli if x <= m.start()], default=0), min([x for x in tagli if x > m.end()], default=len(frase))
            if _QUANTI_SONO.search(frase[inizio:fine]):
                continue
            qui = [v for v in versi if inizio <= v[0] < fine]
            prima = [v for v in versi if v[1] <= m.start()]
            verso = min(qui, key=lambda v: abs(v[0] - m.start()))[2] if qui else prima[-1][2] if prima else 0
            if not verso:
                continue
            if _UN_ORDINE.search(frase[max(0, m.start() - 30):m.start()]):   # «ho ricevuto un ordine di 10 magliette»: di magliette non n'e' arrivata nessuna
                continue
            dopo = re.split(r"(?<!\d)[,;:](?!\d)|\s(?:e|ed|and)\s(?=\d)", frase[m.end():m.end() + 90])[0]
            fuori.append((verso, q, {p for p in re.findall(r"[^\W_]{3,}(?:-\d+)?|\d{2,}", dopo)}))
    return fuori


def _giusto(prima: float, scrive: float, tutte: list[tuple[int, float, set[str]]]) -> float | None:
    """Quanto ci va davvero, se sta scrivendo il numero che e' arrivato o uscito. None = va bene com'e'."""
    if prima == scrive or any(prima + v * q == scrive for v, q, _p in tutte):
        return None
    sue = {v for v, q, _p in tutte if q == scrive}
    return prima + sue.pop() * scrive if len(sue) == 1 else None


def _conto(prima: float, scrive: float, giusto: float) -> str:
    return f"{_bello(prima)} {'+' if giusto > prima else '-'} {_bello(scrive)} = {_bello(giusto)}"


def _una_volta(stato: dict, chiave: tuple) -> bool:
    if chiave in (gia := stato.setdefault("arrivati_fermati", set())):
        return False
    gia.add(chiave)
    return True


def campo(stato: dict, nome: str, a: dict, chiesto) -> str:
    """Il motivo per non scriverlo li', o ""."""
    if nome not in ("pc_scrivi_testo", "pc_browser_scrivi") or not isinstance(a, dict) or (scrive := _intero(a.get("testo"))) is None or not (tutte := mosse(chiesto)):
        return ""
    elenco = elenco_visto._elenco(stato, nome, a)
    tipo, suo, dentro = elenco_visto._campo_scelto(stato, nome, elenco, a)
    suo = liscio(suo)
    if (prima := _intero(dentro)) is None or _ALTRO.search(suo) or not (certo := bool(_SCORTA.search(suo))) and not _FORSE_SCORTA.search(suo):
        return ""
    if not certo and (prima <= 1 or not _MAGAZZINO.search(liscio(str(chiesto or "")[:_MASSIMO]) + " " + " ".join(liscio(str(v[1])) for v in elenco.values())) or any(_E_UN_CARICO.search(liscio(str(v[1]))) for v in elenco.values())):   # «Carico merce»: li' la quantita' e' proprio quella arrivata
        return ""
    if (giusto := _giusto(prima, scrive, tutte)) is None or not _una_volta(stato, ("campo", suo, prima, scrive)):
        return ""
    if giusto < 0:
        return (f"NON SCRITTO: nel campo «{suo}» adesso c'e' {_bello(prima)}, e ne vanno tolti {_bello(scrive)}: sono piu' di quelli che ci sono. Non scriverci un numero a caso: finisci il resto e dillo all'utente. "
                "Se invece in tutto ne restano proprio tanti cosi', rifai questa stessa chiamata: passa.")
    return (f"NON SCRITTO: nel campo «{suo}» adesso c'e' {_bello(prima)}, e {_bello(scrive)} sono quelli {'arrivati' if giusto > prima else 'usciti'}, non quanti ce ne sono in tutto: {_conto(prima, scrive, giusto)}. "
            f"Scrivi {_bello(giusto)}, e fai lo stesso conto con gli altri che ti ha detto l'utente. Se invece in tutto sono proprio {_bello(scrive)}, rifai questa stessa chiamata: passa.")


def _dice(parole: set[str], riga: list[str]) -> bool:
    """«24 quaderni» e la riga «Quaderno a righe A4»."""
    suoi = {p for c in riga for p in re.findall(r"[^\W_]{3,}(?:-\d+)?|\d{2,}", liscio(str(c)))}
    return any(p == s or len(p) > 3 and len(s) > 3 and p[:max(4, min(len(p), len(s)) - 1)] == s[:max(4, min(len(p), len(s)) - 1)] for p in parole for s in suoi if not p.isdigit() or p == s)


def _scritte(a: dict, colonne: list[str], righe: list[list[str]], prova: str) -> list[tuple[int, str, float]]:
    """[(riga, colonna, numero)]. In «compila» la riga puo' essere detta col codice o col nome: numero_detto guarda solo la prima colonna."""
    if a.get("che") == "scrivi":
        return numero_detto._scritte(a, colonne, righe, prova)
    dati = a.get("righe")
    if isinstance(dati, str):
        try:
            dati = json.loads(dati)
        except (ValueError, RecursionError):
            return []
    posto = {liscio(c): i for i, c in enumerate(colonne)}
    fuori = []
    for d in dati[:200] if isinstance(dati, list) else []:
        if not isinstance(d, dict):
            continue
        celle = [(posto.get(liscio(str(c))), c, v) for c, v in d.items()]
        nomi = [(i, liscio(str(v))) for i, _c, v in celle if i is not None and v not in (None, "") and _intero(v) is None]
        sue = [n for n, r in enumerate(righe) if nomi and all(i < len(r) and liscio(r[i]) == v for i, v in nomi)]
        if len(sue) == 1:
            fuori += [(sue[0], str(c), x) for i, c, v in celle if i is not None and (x := _intero(v)) is not None]
    return fuori


def foglio(stato: dict, a: dict, chiesto, prova: str = "") -> str:
    """Lo stesso dentro a un foglio: «compila» o «scrivi» col numero arrivato al posto di quello che c'era."""
    if a.get("che") not in ("scrivi", "compila") or not (tutte := mosse(chiesto)):
        return ""
    for suo, colonne, righe in numero_detto.fogli(numero_detto._del_file(stato, a)):
        if a.get("foglio") and liscio(a["foglio"]) != liscio(suo):
            continue
        sbagliate, file = [], liscio(re.split(r"[\\/]", str(a.get("file") if isinstance(a.get("file"), str) else (a.get("file") or [""])[0]))[-1])
        forse = bool(_MAGAZZINO.search(" ".join((liscio(str(chiesto or "")[:_MASSIMO]), file, liscio(suo), *(liscio(c) for c in colonne))))) and not _UN_REGISTRO.search(" ".join((file, liscio(suo), *(liscio(c) for c in colonne))))
        for n, colonna, scrive in _scritte(a, colonne, righe, prova):
            c = next((i for i, x in enumerate(colonne) if liscio(x) == liscio(colonna)), None)
            if c is None or c >= len(righe[n]) or (prima := _intero(righe[n][c])) is None or _ALTRO.search(liscio(colonna)) or not (_SCORTA.search(liscio(colonna)) or forse and _FORSE_SCORTA.search(liscio(colonna))):
                continue
            sue = [m for m in tutte if _dice(m[2], righe[n])]
            if (giusto := _giusto(prima, scrive, sue)) is not None and giusto >= 0:
                sbagliate.append((n, c, prima, scrive, giusto))
        if not sbagliate or not _una_volta(stato, ("foglio", numero_detto._corto(a.get("file") if isinstance(a.get("file"), str) else (a.get("file") or [""])[0]), *[(n, s) for n, _c, _p, s, _g in sbagliate])):
            continue
        pronta = numero_detto._pronta(a, suo, colonne, righe, [(n, k, g) for n, _c, _p, _s, g in sbagliate if (k := numero_detto._chiave(righe[n])) >= 0], colonne[sbagliate[0][1]])
        detti = "; ".join(f"«{righe[n][numero_detto._chiave(righe[n])]}» {_conto(p, s, g)}" for n, _c, p, s, g in sbagliate[:12])
        verbo = "arrivati" if sbagliate[0][4] > sbagliate[0][2] else "usciti"
        return (f"NON CAMBIATO: quelli che stavi scrivendo sono i pezzi {verbo}, e nella colonna «{colonne[sbagliate[0][1]]}» va quanti ce ne sono in tutto: {detti}."
                + (f" La chiamata giusta:{pronta}" if pronta else "") + "\n(Se invece in tutto sono proprio quelli che hai scritto, rifai questa stessa chiamata: passa.)")
    return ""


def vale(chiesto) -> bool:
    return bool(mosse(chiesto))

