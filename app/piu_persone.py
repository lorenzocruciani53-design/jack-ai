"""Un modulo solo per piu' persone: gli stessi campi due, tre, dieci volte (27/12/2026).

Tre iscritti a una camminata: di ognuno nome, eta', percorso, quota, maglietta. Un'AI vera ha messo i tre nomi, poi ha premuto «Invia»: il controllo diceva «in «Maglietta» c'e' ancora «Scegli»», senza dire di chi, e a Elio, che ha
cinque anni, era rimasta la quota «da 6 a 13». Qui l'app guarda i gruppi uguali, e prima di mandare dice di ogni persona che cosa manca, coi numeri dei campi, e quale quota va con la sua eta'.

Solo codice, sul server. Non riempie niente da solo, e non si mette in mezzo due volte per la stessa cosa."""
from __future__ import annotations

import json
import re

from . import elenco_visto, estranei, pc_pagina
from .quale_riga import liscio

_DI = re.compile(r"\(di: ([^()\n]{2,120}(?:\([^()\n]{0,60}\)[^()\n]{0,60})?)\)?")
_CAMPI = ("campo di testo", "area di testo")
_SERVE = re.compile(r"obbligatorio|da correggere")
_SEGNAPOSTO = re.compile(r"(?i)\W*(?:--+|scegli|selezion|seleccion|select|choose|w[aä]hl|bitte|choisi|s[eé]lection|elig|elij|escolh)?[^\d]{0,30}\W*\Z")
_ETA = re.compile(r"(?:^|\W)(?:eta|anni|age|alter|edad|idade)(?:$|\W)")
_DA_A = re.compile(r"\b(?:da |dai |from |von |de |ages? )?(\d{1,2}) ?(?:-|–|ai?|to|bis|years to|anni a) ?(\d{1,2})\b")
_FINO = re.compile(r"\b(?:fino a[i]?|sotto (?:i|gli)|under|up to|bis(?: zu)?|jusqu a|hasta|ate|<) ?(\d{1,2})\b")
_OLTRE = re.compile(r"\b(?:oltre (?:i|gli)?|over|sopra (?:i|gli)|>) ?(\d{1,2})\b|\b(?:da(?:i|gli)?|from|ab|des|desde|a partir de) (\d{1,2})(?: \w{1,6})?(?: in su| in poi| and over| or over| oltre| et plus| en adelante)|\b(\d{1,2}) ?\+")
QUANTI = 5   # volte che ferma lo stesso pulsante, e solo se intanto e' cambiato qualcosa


def _fascia(voce: str) -> tuple[int, int] | None:
    """«Da 6 a 13 anni: 5,00 €» -> (6, 13). None = non parla di eta'."""
    t = liscio(voce).replace("'", " ")
    if m := _OLTRE.search(t):
        n = int(next(x for x in m.groups() if x))
        return (n + (1 if re.match(r"(?:oltre|over|sopra|>)", m[0]) else 0), 199)
    if m := _DA_A.search(t):
        return (int(m[1]), int(m[2])) if int(m[1]) < int(m[2]) else None
    if m := _FINO.search(t):
        return (0, int(m[1]) - (1 if re.match(r"(?:sotto|under|<)", m[0]) else 0))
    return None


def _tariffe(voci: list[str]) -> dict[str, tuple[int, int]]:
    """Le voci di una tendina che divide per eta' (dal piu' piccolo a «70 in su»). {} = e' un'altra cosa: nelle taglie «9-10 anni» ognuno prende quella che vuole."""
    fasce = {v: f for v in voci if v and (f := _fascia(v))}
    return fasce if len(fasce) >= 2 and any(f[1] == 199 for f in fasce.values()) else {}


def gruppi(elenco: dict, crude: dict) -> list[tuple[str, list[int]]]:
    """[(di chi, i numeri dei suoi campi)]: almeno due gruppi con gli stessi nomi dentro, due campi o piu'."""
    nomi = [v[1] for v in elenco.values() if v[1]]
    insieme: dict[str, list[int]] = {}
    for n in sorted(elenco):
        tipo, nome, _dentro = elenco[n]
        if tipo not in (*_CAMPI, "menu a tendina", "scelta", "casella") or not (m := _DI.search(crude.get(n) or "")):
            continue
        di = m[1]
        dove = [i for x in set(nomi) if len(x) > 2 and (i := di.find(x[:40])) >= 0]
        testa = " ".join(di[:min(dove)].split()) if dove else ""
        if 1 < len(testa) <= 60:
            insieme.setdefault(testa, []).append(n)
    buoni = {t: nn for t, nn in insieme.items() if len(nn) >= 2}
    forme = [tuple(elenco[n][1] for n in nn) for nn in buoni.values()]
    return [(t, nn) for t, nn in buoni.items() if forme.count(tuple(elenco[n][1] for n in nn)) >= 2]


_COMPIE = re.compile(r"(?i)\b(\d{1,3})(?:\s+anni)?\b[^.;\d]{0,30}?\b(?:ne\s+)?(?:compie|far[aà]|fa|turns)\s+(\d{1,3})\b(?:\s+anni)?[^.;,\d]{0,30}?\b(?:prima|before)\b")
_QUEL_GIORNO = re.compile(r"(?i)\b(?:il\s+giorno|alla\s+data|al\s+momento|on\s+the\s+day|quel\s+giorno)\b")
_NOME_INTERO = re.compile(r"(?i)\bnome\s+e\s+cognome\b|\bcognome\s+e\s+nome\b|\bfull\s+name\b")
_TUTTI_DI = re.compile(r"\b(?:tutt[ie](?:\s+(?:e\s+)?(?:due|tre|quattro|cinque))?|entramb[ie]|di\s+cognome(?:\s+(?:fanno|facciamo|siamo))?|la\s+famiglia)\s+([A-Z][a-zà-ù']{2,20})\b")


def _come_ha_detto(nome: str, dentro: str, chiesto: str) -> str:
    """Il valore giusto secondo l'utente, se quello scritto non lo e': «Nina» in «Nome e cognome» con «siamo tutti Baldi»; 5 in «Eta' il giorno della camminata» con «ne compie 6 il giorno prima». "" = va bene."""
    if _NOME_INTERO.search(nome) and re.fullmatch(r"[^\W\d_]{2,20}", dentro) and (m := _TUTTI_DI.search(chiesto)) and m[1] != dentro:
        return f"{dentro} {m[1]}"
    if _QUEL_GIORNO.search(nome) and _ETA.search(liscio(nome).replace("'", " ")) and dentro.isdigit():
        for m in _COMPIE.finditer(chiesto):
            if m[1] == dentro and int(m[2]) == int(m[1]) + 1:
                return m[2]
    return ""


def _di_ognuno(elenco: dict, crude: dict, voci: dict, chiesto: str = "") -> list[tuple[str, list[str], list[dict]]]:
    """[(di chi, che cosa non va, i gesti da completare)]."""
    fuori = []
    for chi, nn in gruppi(elenco, crude):
        manca, gesti, giro = [], [], []
        eta = next((int(x) for n in nn if elenco[n][0] in _CAMPI and _ETA.search(liscio(elenco[n][1]).replace("'", " ")) and (x := str(elenco[n][2]).strip()).isdigit() and int(x) < 120), None)
        eta = int(next((g for n in nn if elenco[n][0] in _CAMPI and _QUEL_GIORNO.search(elenco[n][1]) and (g := _come_ha_detto(elenco[n][1], str(elenco[n][2]).strip(), chiesto)).isdigit()), eta if eta is not None else -1))
        eta = None if eta < 0 else eta
        for n in [*nn, 0]:
            tipo, nome, dentro = elenco[n] if n else ("", "", "")
            if tipo in _CAMPI and dentro and (giusto := _come_ha_detto(nome, str(dentro).strip(), chiesto)):
                manca.append(f"in «{nome[:50]}» ({n}) c'e' «{str(dentro)[:40]}», ma da quello che ha detto l'utente ci va «{giusto}»")
                gesti.append({"fai": "scrivi", "numero": n, "nome": nome, "testo": giusto})
            if tipo == "scelta":
                giro.append(n)
                continue
            if len(giro) >= 2 and not any(elenco[g][2] and not str(elenco[g][2]).startswith("non") for g in giro):
                manca.append("uno fra " + ", ".join(f"«{elenco[g][1][:40]}» ({g})" for g in giro[:6]))
                gesti.append({"fai": "spunta", "numero": giro[0], "nome": elenco[giro[0]][1]})
            giro = []
            if tipo in _CAMPI and not dentro and _SERVE.search(crude.get(n) or ""):
                manca.append(f"«{nome[:50]}» ({n})")
                gesti.append({"fai": "scrivi", "numero": n, "nome": nome, "testo": "…"})
            elif tipo == "menu a tendina":
                sue = [x for x in voci.get(pc_pagina.piano(nome)) or [] if x]
                fasce = _tariffe([*sue, dentro])
                giusta = [v for v, (da, a) in fasce.items() if eta is not None and da <= eta <= a]
                if _SEGNAPOSTO.match(dentro):
                    if _SERVE.search(crude.get(n) or ""):
                        manca.append(f"«{nome[:50]}» ({n})" + (f": ha {eta} anni, quindi «{giusta[0]}»" if len(giusta) == 1 else ""))
                        gesti.append({"fai": "scrivi", "numero": n, "nome": nome, "testo": giusta[0] if len(giusta) == 1 else "…"})
                elif len(giusta) == 1 and dentro in fasce and dentro != giusta[0]:
                    manca.append(f"in «{nome[:50]}» ({n}) c'e' «{dentro}», ma ha {eta} anni: ci va «{giusta[0]}»")
                    gesti.append({"fai": "scrivi", "numero": n, "nome": nome, "testo": giusta[0]})
        fuori.append((chi, manca, gesti))
    return fuori


def _pronti(nome: str, a: dict, elenco: dict, voci: dict, ognuno: list) -> tuple[str, str]:
    """(che cosa c'e' nei menu', la fila dei gesti da completare)."""
    nel_menu = {elenco[g["numero"]][1]: voci.get(pc_pagina.piano(g["nome"])) or [] for _c, _m, gesti in ognuno for g in gesti if g.get("testo") == "…" and elenco[g["numero"]][0] == "menu a tendina"}
    passi = {"dove": "browser" if nome.startswith("pc_browser_") else "schermo", **({"mano": a.get("mano") or 1} if nome.startswith("pc_browser_") else {}), "passi": [g for _c, _m, gesti in ognuno for g in gesti][:40]}
    return "".join(f" In «{k[:50]}» si sceglie tra: {', '.join(str(x)[:40] for x in v[:16])}." for k, v in list(nel_menu.items())[:3]), json.dumps(passi, ensure_ascii=False)[:5000]


def appena_aperto(stato: dict, nome: str, a: dict, esito: str) -> str:
    """Il modulo di piu' persone e' appena comparso, tutto vuoto: la fila da completare arriva subito e non solo quando si prova a mandarlo (AI vera, 27/12/2026: davanti a diciotto caselle vuote ha risposto «ho finito»). "" = niente."""
    if nome not in ("pc_browser_clicca", "pc_browser_apri", "pc_browser_scrivi", "pc_browser_elementi", "pc_clicca", "pc_elementi") or not isinstance(esito, str) or esito.count("(di: ") < 4 or stato.get("piu_persone_dette"):
        return ""
    elenco, crude, voci = elenco_visto._elenco(stato, nome, a), elenco_visto.crude(stato, nome, a), elenco_visto.scelte(stato, nome, a)
    ognuno = _di_ognuno(elenco, crude, voci)
    if len(ognuno) < 2 or any(len(gesti) < 2 for _c, _m, gesti in ognuno) or any(elenco[n][0] in _CAMPI and elenco[n][2] for _c, nn in gruppi(elenco, crude) for n in nn):
        return ""
    stato["piu_persone_dette"] = True
    menu, passi = _pronti(nome, a, elenco, voci, ognuno)
    return (f"\n(Questo modulo e' per {len(ognuno)} persone, e ognuna ha le sue caselle, tutte ancora vuote.{menu} Si riempie in una fila sola, coi dati che ha detto l'utente al posto dei puntini; dove si sceglie fra due, metti quella giusta: "
            f"pc_passi con {passi}\nQuello che l'utente non ha detto non inventarlo: chiediglielo. Guarda poi anche le altre domande della pagina, sotto alle persone.)")


def fermo(stato: dict, nome: str, a: dict, elenco: dict, bottone: str) -> str:
    """Si sta per mandare il modulo di piu' persone: che cosa manca a ognuna. "" = niente, o l'ha gia' sentito e non e' cambiato niente."""
    crude, voci = elenco_visto.crude(stato, nome, a), elenco_visto.scelte(stato, nome, a)
    ognuno = [x for x in _di_ognuno(elenco, crude, voci, str(estranei.intera(stato) or "")[:6000]) if x[1]]
    if not ognuno:
        return ""
    detto = "; ".join(f"{chi}: {', '.join(manca)}" for chi, manca, _g in ognuno)
    gia = stato.setdefault("piu_persone", {}).setdefault((str(a.get("mano") or ""), pc_pagina.corto(bottone)), [])
    if detto in gia or len(gia) >= QUANTI:
        return ""
    gia.append(detto)
    menu, passi = _pronti(nome, a, elenco, voci, ognuno)
    return (f"NON PREMUTO: prima controlla. «{bottone[:40]}» non e' ancora partito: questo modulo e' per piu' persone, e a qualcuna manca qualcosa. {detto[:2500]}."
            + menu
            + f" Riempi tutto in una fila sola, coi dati che ha detto l'utente al posto dei puntini (dove si sceglie fra due, metti quella giusta): pc_passi con {passi}\n"
              f"Quello che l'utente non ha detto non inventarlo: chiediglielo. Poi premi di nuovo «{bottone[:40]}».")
