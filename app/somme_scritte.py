"""«Totale tavolo 1: 7 adulti, 4 bambini», e i bambini sopra sono tre (1/1/2027).

Provando Jack con un'AI vera: il foglio per il ristorante scritto bene riga per riga, e i totali sommati a mente. Qui i totali scritti si rifanno con i numeri che hanno sopra:
- in un elenco: ogni riga dice «2 adulti, 1 bambino», e la riga «Totale» deve fare la somma di quelle del suo pezzo; il totale generale, la somma dei totali;
- in una tabella (anche nella risposta): la riga «Totale» deve fare la somma della colonna.
sbagliate(testo): [(che riga e', che cosa, scritto, giusto)]. Percentuali, prezzi di uno solo, medie, saldi, sconti o IVA in mezzo, righe che non si capiscono: niente. Solo regole, sta sul server."""
from __future__ import annotations

import json
import re

from .quale_riga import liscio

_TOTALE = re.compile(r"^(?:il |la )?(?:total[ei]?|in tutto|tutto\s?[:=]|somma|sum|summe|gesamt)(?!\w)")
_GENERALE = re.compile(r"\b(?:general\w*|complessiv\w*|in tutto|finale|overall|grand|insgesamt)\b")
# con queste in mezzo la somma delle righe non e' il totale
_NON_SOLO_SOMMA = re.compile(r"\b(?:iva|sconto|scont[oi]|acconto|caparra|anticip\w+|subtotale|sub-totale|parzial[ei]|riporto|netto|lordo|imponibile|di cui|meno|gia pagat\w|resta\w*|detra\w+|vat|tax|discount|deposit|subtotal|rabatt|mwst|massimo|minimo|media|medio|average|a testa|ciascun\w|ognun\w|l'un\w|each)\b")
_COLONNA_NO = re.compile(r"\b(?:prezz\w* unit\w*|unitari\w|al (?:kg|chilo|litro|metro|pezzo|giorno)|l'ora|all'ora|tariff\w*|percent\w*|media|medio|saldo|anno|n\.?|num\w*|codice|tavolo|posto|telefono|cap|eta|data|ora|entrata|uscita|dalle|alle|temperatur\w*|progressiv\w*|rate|unit|%|id|vot[oi]|dal?|al|inizi\w*|final[ei]|fine|ultim\w|pes[oi] sul \w+|giacenz\w*|rimanenz\w*|grade|score|age|date|time|start|end)\b|[%/]")
_QUANTI_SONO = re.compile(r"\b(?:quant\w*|q\.?\s?ta|qty|pezzi|pz|ore|giorni|notti|metri|mq|kg|litri|numero|n\.?|hours|days|nights)(?!\w)")
_UN_PREZZO = re.compile(r"\b(?:prezz\w*|cost[oi]|tariff\w*|price|cost|rate)\b")
# righe che si tolgono, o che forse non si contano
_TOGLIE = re.compile(r"\b(?:trattenut\w|ritenut\w|rimbors\w+|restitu\w+|coupon|voucher|buono (?:sconto|regalo|spesa)|omaggi\w*|(?:in )?regalo$|regalat\w|facoltativ\w|gratis|gratuit\w|storn\w+|abbuon\w|detra\w+|dedu\w+|credit\w*|debit\w*|impost\w|tass[ae]|arrotondament\w|refund\w*|withh\w+|optional|free)\b")
_ENTRA = re.compile(r"\b(?:entrat\w|incass\w|ricav\w|guadagn\w|vendit\w|stipendi\w*|attiv\w|income|revenue|sales)\b")
_ESCE = re.compile(r"\b(?:uscit\w|spes[ae]|cost[oi]|acquist\w|passiv\w|expens\w+|costs?)\b")
_ALTRO_TOTALE = re.compile(r"\d|\b(?:ivat\w|arrotondat\w|previst\w|preventiv\w+|budget|stimat\w|annu\w+|all'anno|al mese|mensil\w|a persona|a notte|al giorno|unic[ih]\w?|divers\w|da (?:pagare|versare|dare|avere)|dovut\w|versat\w|pagat\w|rimast\w|disponibil\w|anno|scors\w|precedent\w|estimated|expected|due|paid|left|unique|per person)\b")
_SI_NO = frozenset("si no x v ✓ ✗ yes y n s ok".split())

_MISURE = re.compile(r"^(?:euro|eur|€|cm|mm|m|km|kg|g|gr|gradi|anni|mesi|giorni|ore|minuti|secondi|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|january|february|march|april|may|june|july|august|september|october|november|december|"
                     r"piano|interno|scala|sera|mattina|volt[ae]|year|years|days|hours|hour|o|e|a|di|del|per|su|il|la|lo|le|x|alle|al|all|da|con)$")
_QUANTI = re.compile(r"(?<![\w.,:/-])(\d{1,5})\s([^\W\d_]{3,20})(?![\w'’-])")
_CELLA = re.compile(r"^[^\w-]{0,4}(-?\s?\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|-?\s?\d{1,9}(?:[.,]\d{1,3})?)\s?(?:€|euro|eur|h|ore|kg|pz|pezzi)?\W{0,3}$", re.I)
MASSIMO = 120_000
_A_PAROLE = "un|uno|una|due|tre|quattro|cinque|sei|sette|otto|nove|dieci"
# una riga che forse conta e forse no, o che conta per piu' volte
_RIGA_INCERTA = re.compile(r"~~|\b(?:forse|circa|quasi|annullat\w|cancellat\w|disdett\w|doppi\w|doppion\w|duplicat\w|stess[oaie]|esclus\w|di cui|tra cui|fra cui|di quest[ie]|in attesa|da confermare|da togliere|tolt[oaie]|res[io]|rott[oaie]|persi|pers[ae]|opzional\w|eventual\w|ho|ne|abbiamo|ci sono|erano|era|resta|restano|maybe|about|broken|cancel\w+|same|returned)\b|\bnon (?:vien\w*|vengono|c'e|ci|conta\w*|compres\w|inclus\w|confermat\w|ha|hanno|e|sono)\b|\bda \d|\b\d{1,5}\s?[x×]|[x×]\s?\d|\b(?:cadaun\w|ciascun\w|ognun\w|l'un[oa]|a testa|al giorno|a settimana|each)\b")
# nella riga del totale: comprende altro, o e' il totale di un'altra cosa
_ALTRO_DENTRO = re.compile(r"\b(?:con|contand\w+|contat\w|compres\w|inclus\w|comprend\w+|gia|oltre|scorta|senza|tranne|esclus\w|circa|quasi|almeno|piu|invece|prima|including|with|without|plus|about|extra)\b|\+|[?~≈]")
_ETICHETTA = re.compile(r"(?:il |la )?(?:total[ei]?|in tutto|tutto|somma|sum|summe|gesamt)(?P<che>[^\d:=]{0,60}?\s\d{1,3}(?=\s?[:=])|[^\d:=]{0,60})\s?[:=]?\s?(?=\d)")
_NIENTE_DI_NUOVO = re.compile(r"(?:general\w*|complessiv\w*|final\w*|overall|grand|insgesamt|di|del|dell[aeo]?|dei|degli|per|il|lo|la|le|gli|ci|sono|siamo|siete|fa|fanno|quindi|are|is|of|the)$")
_GRUPPI = "tavolo|tavolata|gruppo|squadra|turno|classe|camera|stanza|reparto|piano|settimana|giornata|giorno|serata|mese|ordine|lista|elenco|table|team|group|week|day|order"


_STRANI = {"uomini": "uom", "uomo": "uom", "children": "child", "people": "person", "men": "man", "women": "woman", "kinder": "kind"}


def _radice(p: str) -> str:
    """adulti, adulto, adulta: la stessa cosa. E anche foglio e fogli, pacco e pacchi, arancia e arance."""
    p = liscio(p)
    if p in _STRANI:
        return _STRANI[p]
    if len(p) <= 3:
        return p
    corta = re.sub(r"(?:es|s|en|er)$", "", p) if re.search(r"(?:s|en|er)$", p) else re.sub(r"i?[aeio]$", "", p)
    return re.sub(r"(?<=[cg])h$", "", corta) if re.search(r"h[ie]$", p) else corta


def _numero(cella) -> float | None:
    if isinstance(cella, bool):
        return None
    if isinstance(cella, (int, float)):
        return float(cella)
    testo = re.sub(r"^(\W{0,3})[−–](?=\s?\d)", r"\1-", re.sub(r"[*_`]", "", str(cella or "")).strip())
    m = _CELLA.match(testo)
    if not m or "%" in testo or testo.startswith("("):   # «33%» non si somma coi 33, e «(30)» in contabilita' e' meno trenta
        return None
    t = m[1].replace(" ", "")
    if re.fullmatch(r"-?[1-9]\d{0,2}(?:\.\d{3})+(?:,\d{1,2})?", t):
        t = t.replace(".", "").replace(",", ".")
    return float(t.replace(",", "."))


def _bello(x: float) -> str:
    return str(int(x)) if x == int(x) else f"{x:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def _dubbia(piana: str, r: str, quanti: list[tuple[int, str]]) -> bool:
    """Di questa riga non si sa quanto conta: «forse 4 biglietti», «2 torte da 8 porzioni», «tre turni», «6-8 persone», «persone 8», o un numero senza dire di che cosa."""
    n = [p for _k, p in quanti if _radice(p) == r]
    nominata = re.search(rf"\b{re.escape(r)}[a-z]{{0,4}}\b(\s?:?\s?\d)?", piana)
    return bool(_RIGA_INCERTA.search(piana) or len(n) > 1 or nominata and (nominata[1] or not n and not re.search(r"\b(?:nessun\w?|niente|senza|zero|no)\b", piana)) or not quanti and re.search(rf"\d|\b(?:{_A_PAROLE})\b", piana))


def _nelle_righe(righe: list[str]) -> list[tuple[str, str, str, str]]:
    """Gli elenchi: «Nonni: 2 adulti», «Totale tavolo 1: 7 adulti, 4 bambini»."""
    fuori, pezzo, totali, scoperte, titoli, buco = [], [], [], [], set(), False   # pezzo: le righe dall'ultimo titolo o totale; totali: quelli gia' trovati; scoperte: le righe dei pezzi chiusi da un titolo, senza un totale loro (buco: ce n'e' stata almeno una)
    for riga in righe:
        nuda = re.sub(r"[*_`#>|]", " ", riga).strip(" -•\t")
        piana = " ".join(liscio(nuda).split())
        if not piana:
            continue
        senza = " ".join(re.sub(r"\([^()]{0,200}\)", " ", nuda).split())
        quanti = [(int(n), p) for n, p in _QUANTI.findall(senza) if not _MISURE.match(liscio(p))]
        if _TOTALE.match(piana):
            generale = bool(_GENERALE.search(piana)) and bool(totali) or not pezzo and len(totali) >= 2
            sopra = totali if generale else pezzo
            detto = _ETICHETTA.match(liscio(senza))
            parole = [p for p in re.findall(r"[a-z]{2,}|\d+", detto["che"])] if detto and quanti and senza[detto.end():].startswith(str(quanti[0][0])) else ["?"]
            unita = {_radice(p) for _n, p in quanti}
            gruppo = re.fullmatch(rf"(?:{_GRUPPI})(?:\s\w{{1,12}})?", " ".join(p for p in parole if not _NIENTE_DI_NUOVO.match(p)))
            chiara = detto and not _ALTRO_DENTRO.search(piana) and not _NON_SOLO_SOMMA.search(piana) and (gruppo and not any(re.match(gruppo[0].split()[0], s) for s, _q, _r in sopra) or all(_NIENTE_DI_NUOVO.match(p) or p in titoli or _radice(p) in unita for p in parole))
            if chiara and len(sopra) >= 2 and not (generale and (pezzo or buco)) and not any(_NON_SOLO_SOMMA.search(s) for s, _q, _r in pezzo) and len({x for _s, _q, x in sopra}) == 1:
                visti: set[str] = set()
                for k, (n, parola) in enumerate(quanti):
                    if (r := _radice(parola)) in visti:   # «7 foto, piu' 2 foto doppie»: il totale e' il primo
                        continue
                    visti.add(r)
                    if not re.search(rf"(?<![\w.,]){n}\s{re.escape(parola)}\s?(?:$|[.,;:=/!)–—-]|(?:e|ed|and|und|et|y)\s|in tutto\b(?!\s(?:il|lo|la|i|gli|le)\b)|total\w*\b)", senza) or k and re.search(r"[.!?]\s", senza[:senza.find(f"{n} {parola}")]):   # «19 foto nella cartella», «9 pacchi consegnati»: di una parte sola
                        continue
                    voci = [sum(k for k, p in q if _radice(p) == r) for _p, q, _r in sopra if any(_radice(p) == r for _k, p in q)]
                    if len(voci) < 2 or sum(voci) == n or any(_dubbia(s, r, q) for s, q, _r in sopra):
                        continue
                    if not generale and any(_radice(p) == r for _s, q, _r in scoperte for _k, p in q):   # due pezzi sopra e un totale solo: di quale, non si sa
                        continue
                    fuori.append((nuda[:60], parola, str(n), _bello(sum(voci))))
            if not generale:
                totali.append((piana if not _RIGA_INCERTA.search(piana) else "forse", [(next((int(g) for _r, c, s, g in fuori if c == p and s == str(n) and _r == nuda[:60]), n), p) for n, p in quanti], 0))
                scoperte = []
            pezzo = []
        elif not quanti and (riga.lstrip().startswith("#") or len(piana) < 50 and not re.search(r"[:,;]\s?\w", piana) and not re.search(r"\d\W*$", piana.partition(":")[2])):   # un titolo: comincia un altro pezzo
            scoperte += pezzo
            buco = buco or any(q for _s, q, _r in pezzo)
            pezzo = []
            titoli |= set(re.findall(r"[a-z]{2,}|\d+", piana))
        else:
            pezzo.append((piana + (" ~~" if "~~" in riga else ""), quanti, len(riga) - len(riga.lstrip())))
    return fuori


def _torna(scritto: float, k: int, sopra: list[list], testa: list[str], r: list) -> bool:
    """Non e' la somma, ma si capisce da dove viene: quantita' per prezzo, una media, le ore coi minuti dopo il punto, i cento di una percentuale, un titolo contato coi suoi pezzi, la casella di fianco."""
    colonna = [_numero(r[k]) if k < len(r) else None for r in sopra]
    pieni = [n for n in colonna if n is not None]
    somma, vicino = sum(pieni), lambda x: abs(x - scritto) <= 0.011 * max(1, len(pieni))  # noqa: E731
    if vicino(somma / 2) or vicino(somma / len(pieni)) or vicino(max(pieni)) or vicino(min(pieni)) or scritto == 100 and abs(somma - 100) <= 1.5 or scritto == int(scritto) and any(n != int(n) for n in pieni) and abs(somma - scritto) <= 0.51:
        return True
    if re.search(r"\b(?:or[ae]|h|tempo|durata|hours?|time)\b", testa[k]) and all(round(n * 100) % 100 < 60 for n in pieni):
        minuti = sum(int(n) * 60 + round(n * 100) % 100 for n in pieni)
        if vicino(minuti // 60 + minuti % 60 / 100) or vicino(minuti / 60):
            return True
    for j in range(len(testa)):
        altra = [_numero(r[j]) if j < len(r) else None for r in sopra]
        if j == k or all(n is None for n in altra):
            continue
        per = sum((a or 0) * (b or 0) for a, b in zip(colonna, altra))
        if vicino(per) or (quanti := sum(n or 0 for n in altra)) and (vicino(quanti) and not str(r[j] if j < len(r) and r[j] is not None else "").strip() or abs(per / quanti - scritto) <= 0.011):
            return True
    return False


_PERIODO = re.compile(r"(?:mese|mensile|anno|annuale|settimana|settimanale|periodo|stagione|viaggio|vacanza|gita|festa|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|(?:19|20)\d\d)")
_MESI = "gen feb mar apr mag giu lug ago set ott nov dic".split()
_MESE_A_PAROLE = r"(gen(?:naio)?|feb(?:braio)?|mar(?:zo)?|apr(?:ile)?|mag(?:gio)?|giu(?:gno)?|lug(?:lio)?|ago(?:sto)?|sett?(?:embre)?|ott(?:obre)?|nov(?:embre)?|dic(?:embre)?)\b\.?"
# (anno, mese, giorno): «2026-12-01», «2026-12», «01/12/2026», «12/2026», «28/11», «28 novembre 2026», «15 dic 25», «Novembre 2025», «novembre»
_DATE = [(re.compile(r"\b(\d{4})-(\d{1,2})(?:-(\d{1,2}))?\b"), "amg"), (re.compile(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})\b"), "gma"), (re.compile(r"\b(\d{1,2})[/.-](\d{4})\b"), "ma"), (re.compile(r"\b(\d{1,2})/(\d{1,2})\b"), "gm"),
         (re.compile(rf"\b(\d{{1,2}})°?\s{{1,3}}(?:di\s)?{_MESE_A_PAROLE}(?:\s{{1,3}}'?(\d{{4}}|\d{{2}})\b)?"), "gma"), (re.compile(rf"\b{_MESE_A_PAROLE}(?:\s{{1,3}}'?(\d{{4}}|\d{{2}})\b)?"), "ma")]
_PER_OGNUNO = re.compile(r"\b(?:mensil\w*|annu\w+|settimanal\w*|giornalier\w*|al (?:mese|giorno)|alla settimana|all'anno|l'anno|a (?:persona|testa|coppia|famiglia|bambino|notte|ora)|per (?:persona|bambin\w|ospite|notte|ognun\w|ciascun\w|famiglia|coppia|uno|una)|pro capite|ciascun\w|cadaun\w|cad)\b|^a testa$")


def _quando(casella: str) -> tuple[int | None, int, int | None] | None:
    """La data scritta in una casella: (anno, mese, giorno), con None dove non c'e'."""
    for come, ordine in _DATE:
        if m := come.search(casella):
            pezzi = {"a": None, "m": None, "g": None}
            for lettera, v in zip(ordine, m.groups()):
                pezzi[lettera] = None if v is None else int(v) if v.isdigit() else _MESI.index(v[:3]) + 1
            if pezzi["m"] and 1 <= pezzi["m"] <= 12 and (pezzi["g"] is None or 1 <= pezzi["g"] <= 31):
                return (pezzi["a"] + 2000 if pezzi["a"] is not None and pezzi["a"] < 100 else pezzi["a"]), pezzi["m"], pezzi["g"]
    return None


def _di_quel_periodo(parole: list[str], righe: list[list]) -> bool:
    """«Totale mese», «Totale dicembre» in fondo a tutti i giorni di quel mese: e' il totale di tutto (le uova di dicembre, 2/1/2027). Solo se OGNI riga ha la sua data, e cade li' dentro: le voci senza data («Affitto», «Volo»), i giorni
    di due mesi e gli ultimi tre mesi dell'anno possono essere una parte sola, e il totale giusto veniva detto sbagliato."""
    if not parole or not all(map(_PERIODO.fullmatch, parole)):
        return False
    if any(p.startswith("settiman") for p in parole):   # «lunedì», «martedì»… una volta sola ciascuno
        giorni = [re.match(r"\W*(lun|mar|mer|gio|ven|sab|dom)(?:edi|tedi|coledi|vedi|erdi|ato|enica)?\b\W*(\d{0,2})\W*$", liscio(str(next((c for c in r if c is not None and str(c).strip()), "")))) for r in righe]
        if all(giorni):
            return len({m[1] for m in giorni}) == len(giorni)
    date = [next((q for c in r[:3] if c is not None and (q := _quando(liscio(str(c))))), None) for r in righe]
    if not date or None in date:
        return False
    anni, mesi = {a for a, _m, _g in date}, {m for _a, m, _g in date}
    detto = next((int(p) for p in parole if p.isdigit()), None)
    mese = next((_MESI.index(p[:3]) + 1 for p in parole if re.match(r"[a-z]+(?:aio|zo|ile|gio|gno|lio|sto|bre)$", p)), None)
    if detto and anni != {detto} or len(anni) > 1:
        return False
    if mese or any(re.match(r"mes|men", p) for p in parole):   # un mese: coi giorni
        return len(mesi) == 1 and (not mese or mesi == {mese}) and all(g for _a, _m, g in date)
    if any(p.startswith("settiman") for p in parole):
        giorni = [m * 31 + (g or 0) for _a, m, g in date]
        return all(g for _a, _m, g in date) and max(giorni) - min(giorni) <= 6
    if detto or any(p.startswith("ann") for p in parole):   # un anno: tutti i mesi, o i giorni uno per uno
        return len(date) == 12 == len(mesi) or all(g for _a, _m, g in date) and None not in anni
    return all(g for _a, _m, g in date)


def _nella_tabella(righe: list[list]) -> list[tuple[str, str, str, str]]:
    """La riga «Totale» contro la somma della sua colonna."""
    if len(righe) < 4 or len(righe) > 2000:
        return []
    testa, fuori, da = [liscio(re.sub(r"[*_`]", "", str(c if c is not None else ""))).strip() for c in righe[0]], [], 1
    if any(_numero(c) is not None for c in righe[0][1:]):
        return []
    scritta = lambda r: liscio(" ".join(str(c if c is not None else "") for c in r))  # noqa: E731
    nomi = [liscio(re.sub(r"[*_`]", "", next((str(c) for c in r if str(c if c is not None else "").strip()), ""))).strip() for r in righe]
    dei_totali = [i for i in range(1, len(righe)) if _TOTALE.match(nomi[i])]
    a_pezzi = any(_QUANTI_SONO.search(c) for c in testa)
    for i in dei_totali:
        sopra, primo = righe[da:i], da == 1
        da = i + 1
        parole = [p for p in re.findall(r"[a-z]{2,}|\d+", _TOTALE.sub("", nomi[i])) if not _NIENTE_DI_NUOVO.match(p) and not any(_radice(p) == _radice(q) for c in testa for q in c.split())]
        del_periodo = primo and len(dei_totali) == 1 and _di_quel_periodo(parole, sopra)
        if del_periodo:
            parole = []
        # «Totale alimentari» e «Totale bollette» sono due pezzi della stessa tabella; un «Totale previsto» da solo e' un'altra cosa
        if len(sopra) < 2 or _ALTRO_DENTRO.search(nomi[i]) or _NON_SOLO_SOMMA.search(nomi[i]) or _ALTRO_TOTALE.search(re.sub(r"\b(?:anno|(?:19|20)\d\d)\b", "", nomi[i]) if not parole else nomi[i]) or parole and (len(dei_totali) < 2 or not primo and i == dei_totali[-1] and len(parole) > 2) or not primo and not parole:
            continue
        testi = [scritta(s) for s in sopra]
        if any(_NON_SOLO_SOMMA.search(s) or _RIGA_INCERTA.search(s) or _TOGLIE.search(s) for s in testi) or any(map(_ENTRA.search, testi)) and any(map(_ESCE.search, testi)):
            continue
        sotto = [bool(re.match(r"\s*(?:[-–—•↳›>]|\*\*|\s{2})", str(s[0] if s and s[0] is not None else ""))) for s in sopra]
        if any(sotto) and not all(sotto) or any(len(dette := [x for s in sopra if c < len(s) and (x := liscio(str(s[c] if s[c] is not None else "")).strip(" .!"))]) > 1 and set(dette) <= _SI_NO for c in range(1, len(testa))):   # un titolo coi suoi pezzi, o una colonna di si' e no: quali conta, non si sa
            continue
        r = righe[i]
        for k in range(1, min(len(r), len(testa))):
            scritto = _numero(r[k])
            if scritto is None or _COLONNA_NO.search(testa[k]) or del_periodo and _PER_OGNUNO.search(testa[k]) or a_pezzi and _UN_PREZZO.search(testa[k]):
                continue
            celle = [s[k] if k < len(s) else "" for s in sopra]
            numeri = [_numero(c) for c in celle]
            pieni = [n for n in numeri if n is not None]
            if len(pieni) < 2 or any(n is None and re.search(r"\d", str(c if c is not None else "")) for n, c in zip(numeri, celle)):   # «2 o 3», «circa 10»: non si sa
                continue
            giusto = round(sum(pieni), 2)
            if abs(giusto - scritto) > 0.011 + 0.005 * len(pieni) * (any(n != int(n) for n in pieni)) and not _torna(scritto, k, sopra, testa, r):
                fuori.append((" ".join(str(r[0] or "Totale").replace("*", "").split())[:40] or "Totale", testa[k] or f"colonna {k + 1}", _bello(scritto), _bello(giusto)))
    return fuori


def _tabelle(testo: str) -> tuple[list[list[list[str]]], list[str]]:
    """(le tabelle scritte coi «|», le altre righe)."""
    tabelle, altre, aperta = [], [], []
    for r in [*testo.split("\n"), ""]:
        if r.count("|") >= 2:
            celle = [c.strip() for c in r.strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-{2,}:?", c) for c in celle):
                aperta.append(celle)
            continue
        if aperta:
            tabelle.append(aperta)
            aperta = []
        altre.append(r)
    return tabelle, altre


def sbagliate(testo) -> list[tuple[str, str, str, str]]:
    """I totali scritti che non tornano con quello che hanno sopra."""
    if not isinstance(testo, str) or len(testo) > MASSIMO or not re.search(r"(?i)\b(?:total|tutto|somma|summe|gesamt|sum)", testo):
        return []
    tabelle, righe = _tabelle(re.sub(r"(?s)```.*?```", " ", testo))
    return [*(x for t in tabelle for x in _nella_tabella(t)), *_nelle_righe(righe)][:12]


def _testi(x, quanto: int = 0) -> list:
    """I testi e le tabelle dentro agli argomenti di crea_file, comunque annidati."""
    if quanto > 6:
        return []
    if isinstance(x, str):
        if x[:1] in "[{":
            try:
                return _testi(json.loads(x), quanto + 1)
            except (ValueError, RecursionError):
                pass
        return [x]
    if isinstance(x, dict):
        if isinstance(x.get("righe"), list) and isinstance(x.get("intestazioni") or x.get("colonne"), list):
            return [[x.get("intestazioni") or x.get("colonne"), *x["righe"]]]
        titolo, corpo = x.get("titolo"), [v for k, v in x.items() if k not in ("titolo", "formato", "nome")]
        return [*([f"# {titolo}"] if isinstance(titolo, str) and titolo else []), *(t for v in corpo for t in _testi(v, quanto + 1))]
    if isinstance(x, list):
        if x and all(isinstance(r, list) for r in x) and any(len(r) > 1 for r in x):
            return [x]
        if x and all(isinstance(r, (str, int, float)) for r in x):
            return ["\n".join(map(str, x))]
        return [t for v in x for t in _testi(v, quanto + 1)]
    return []


def nel_documento(a) -> list[tuple[str, str, str, str]]:
    """Lo stesso per quello che sta per scrivere in un file: {"sezioni": [{"titolo", "testo"}…]}, {"fogli": [{"righe": [[…]]}]}, {"testo": "…"}."""
    if not isinstance(a, dict):
        return []
    fuori, righe = [], []
    for t in _testi({k: a[k] for k in ("testo", "sezioni", "tabella", "tabelle", "fogli", "righe", "punti", "contenuto") if a.get(k)}):
        if isinstance(t, str):
            righe.append(t)
        elif all(isinstance(r, list) for r in t):
            fuori += _nella_tabella(t)
    return [*fuori, *sbagliate("\n".join(righe))][:12]


def dette(quali: list) -> str:
    return "; ".join(f"«{riga}»: {cosa} {giusto}, non {scritto}" for riga, cosa, scritto, giusto in quali[:8])


def fermo(stato: dict, a) -> str:
    """Sta per scrivere un documento con un totale sommato male. "" = torna, o non si sa. Due volte al massimo, e mai due volte per lo stesso numero: se glielo rimanda uguale aveva ragione lui."""
    gia = stato.setdefault("totali_storti", [])   # una chiave solo sua: «somme_dette» era anche di gia_in_elenco, e insieme cadeva la richiesta
    if len(gia) >= 2 or not (no := [x for x in nel_documento(a) if not any(x[:3] in volta for volta in gia)]):
        return ""
    gia.append([x[:3] for x in no])
    return (f"NON FATTO: i totali non tornano con le righe che hanno sopra. Rifatti dal programma: {dette(no)}. Ricontrolla prima le righe una per una (chi c'e', chi non viene, chi va tolto), perche' una di troppo o una in meno cambia la somma; poi rifai questa stessa chiamata coi "
            "totali giusti. Se invece un totale e' giusto cosi', perche' comprende qualcosa che nelle righe non c'e' o conta un'altra cosa, rimanda questa stessa chiamata com'e': la prossima passa.")


def manca(stato: dict, risposta) -> str:
    """La risposta ha un totale che non torna con le sue righe."""
    if stato.get("somme_risposta") or not (no := sbagliate(risposta)):
        return ""
    stato["somme_risposta"] = True
    return (f"Nella risposta i totali non tornano con le righe che hanno sopra. Rifatti dal programma: {dette(no)}. Controlla le righe una per una, correggi i totali (e tutto quello che viene da li'), e ridai la risposta intera. Se invece un totale e' giusto perche' comprende altro, ridai la stessa risposta dicendo che cosa comprende. Se hai scritto gli stessi numeri in un file, correggi anche quello.")
