"""Un modulo solo per piu' persone: gli stessi campi due, tre, dieci volte (27/12/2026).

Tre iscritti a una camminata: di ognuno nome, eta', percorso, quota, maglietta. Un'AI vera ha messo i tre nomi, poi ha premuto «Invia»: il controllo diceva «in «Maglietta» c'e' ancora «Scegli»», senza dire di chi, e a Elio, che ha
cinque anni, era rimasta la quota «da 6 a 13». Qui l'app guarda i gruppi uguali, e prima di mandare dice di ogni persona che cosa manca, coi numeri dei campi, e quale quota va con la sua eta'.

Solo codice, sul server. Non riempie niente da solo, e non si mette in mezzo due volte per la stessa cosa."""
from __future__ import annotations

import json
import re

from . import elenco_visto, estranei, fine_lavoro, pc_pagina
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


def _eta_accanto(elenco: dict, n: int, dette: dict | None = None) -> int | None:
    """Gli anni scritti nel campo dell'eta' che sta subito sopra a questa tendina, nella stessa scheda (fra i due al massimo otto campi, e nessun altro nome). None = non si sa."""
    for k in sorted((k for k in elenco if k < n), reverse=True)[:8]:
        tipo, nome, dentro = elenco[k]
        if tipo in _CAMPI and _ETA.search(liscio(nome).replace("'", " ")):
            x = str((dette or {}).get(k, dentro)).strip()
            return int(x) if re.fullmatch(r"\d{1,3}", x) and int(x) < 120 else None
        if tipo in _CAMPI and _NOME_INTERO.search(nome):
            return None
    return None


def _di_quel_giorno(elenco: dict, n: int, eta: int | None, chiesto: str) -> int | None:
    """Gli anni che avra' quel giorno, se il campo sopra li chiede cosi' e l'utente ha detto che nel frattempo li compie."""
    for k in sorted((k for k in elenco if k < n), reverse=True)[:8] if eta is not None else ():
        if elenco[k][0] in _CAMPI and _ETA.search(liscio(elenco[k][1]).replace("'", " ")):
            return int(_come_ha_detto(elenco[k][1], str(eta), chiesto) or eta)
    return eta


def _chi_accanto(elenco: dict, n: int, dette: dict | None = None) -> str:
    """Il nome scritto subito sopra a questa tendina, nella stessa scheda: «Elio Baldi»."""
    for k in sorted((k for k in elenco if k < n), reverse=True)[:8]:
        if elenco[k][0] in _CAMPI and _NOME_INTERO.search(elenco[k][1]):
            return str((dette or {}).get(k, elenco[k][2])).strip()
    return ""


def voce_per_lui(chi: str, voci: list, chiesto: str) -> str:
    """«A Nina quella da 9-10 anni e a Elio quella da 5-6»: la maglietta di Elio e' «5-6 anni». Un'AI al secondo giro gli ha messo la 3-4, e cosi' l'ha mandata (27/12/2026). "" = di lui non l'ha detto, o non si capisce."""
    nome = chi.split()[0] if chi.split() else ""
    if len(nome) < 3 or len(voci) < 2:
        return ""
    trovate = set()
    lui = re.escape(nome) + ("|me" if re.search(rf"\b(?:[Ss]ono|[Mm]i\s+chiamo|I\s?[’']?a?m|[Ii]ch\s+bin)\s+{re.escape(nome)}\b", chiesto) else "")   # «io, che sono Renzo … a me XL»
    for m in re.finditer(rf"\b(?:[Aa]d?|[Pp]er|[Tt]o|[Ff]or)\s+(?:{lui})\b([^.;,\n]{{0,80}})", chiesto):
        pezzo = liscio(re.split(r"\s(?:e|and|ed)\s+(?:ad?|per|to|for)\s", m[1])[0])
        for v in voci:
            nudo = re.sub(r"\s+(?:anni|years?|yrs)$", "", liscio(str(v)).strip())
            if nudo and re.search(rf"(?<![\w-]){re.escape(nudo)}(?![\w-])", pezzo):
                trovate.add(v)
    return trovate.pop() if len(trovate) == 1 else ""


def fasce_giuste(stato: dict, nome: str, a: dict, passi: list) -> list[str]:
    """Elio ha 6 anni, e in «Quota» sta per scegliere «Fino a 5 anni: gratis»: la fascia la dice l'eta'. Cambia i passi, e torna che cosa ha cambiato. Se la voce l'ha detta l'utente non si tocca."""
    elenco, voci, fatte = elenco_visto._elenco(stato, nome, a), elenco_visto.scelte(stato, nome, a), []
    detto = liscio(str(estranei.intera(stato) or "")[:6000])
    chiesto = str(estranei.intera(stato) or "")[:6000]
    for p in passi:   # «ne ha 5 ma ne compie 6 il giorno prima»: gli anni di quel giorno sono 6. Scritto 5, la quota veniva «corretta» su quella dei piu' piccoli (AI vera, 27/12/2026)
        if isinstance(p, dict) and isinstance(p.get("testo"), str):
            suo = elenco[p["numero"]][1] if isinstance(p.get("numero"), int) and p["numero"] in elenco else str(p.get("nome") or "")
            if _QUEL_GIORNO.search(suo) and (giusto := _come_ha_detto(suo, p["testo"].strip(), chiesto)).isdigit():
                fatte.append(f"«{giusto}» in «{suo[:50]}» al posto di «{p['testo'][:20]}»: quel giorno li ha gia' compiuti")
                p["testo"] = giusto
    dette = {p["numero"]: p["testo"] for p in passi if isinstance(p, dict) and isinstance(p.get("numero"), int) and isinstance(p.get("testo"), str)}
    for p in passi:
        n = p.get("numero") if isinstance(p, dict) else None
        if not isinstance(n, int) or n not in elenco or elenco[n][0] != "menu a tendina" or not isinstance(p.get("testo"), str):
            continue
        sue = [*[x for x in voci.get(pc_pagina.piano(elenco[n][1])) or [] if x], str(elenco[n][2])]
        if (detta := voce_per_lui(chi := _chi_accanto(elenco, n, dette), sue, str(estranei.intera(stato) or "")[:6000])) and liscio(p["testo"]).strip() not in liscio(detta):
            fatte.append(f"«{detta[:60]}» in «{elenco[n][1][:40]}» al posto di «{p['testo'][:60]}»: l'utente ha detto cosi' per {chi.split()[0]}")
            p["testo"] = detta
            continue
        fasce = _tariffe(sue)
        eta = _di_quel_giorno(elenco, n, _eta_accanto(elenco, n, dette), chiesto) if fasce else None
        giuste = [v for v, (da, al) in fasce.items() if eta is not None and da <= eta <= al]
        if len(giuste) == 1 and p["testo"] in fasce and p["testo"] != giuste[0] and liscio(p["testo"]) not in detto:
            fatte.append(f"«{giuste[0][:60]}» in «{elenco[n][1][:40]}» al posto di «{p['testo'][:60]}»: ha {eta} anni")
            p["testo"] = giuste[0]
    return fatte


_GENITORE = re.compile(r"(?i)\b(?:genitore|genitori|padre|madre|parent|elternteil|father|mother)\b")
_DI_MIO_FIGLIO = re.compile(r"\b(?:bambin[ioae]|figli[oae]?|bimb[ioae]|ragazz[ioae]|nipot[ie])\s+(?:sono\s+)?(?:di|d[ei]lla?)\s+(?:mi[oa]|nostr[oa])\s+(figli[oa]|fratello|sorella)\s+([A-Z][a-zà-ù]{1,20})\b")


def genitore_giusto(nome, testo, chiesto) -> str:
    """«I bambini di mio figlio Marco», e nel campo del genitore sta per scrivere il nonno: ci va Marco, col cognome solo se l'utente ha detto che sono tutti di quello. "" = va bene, o non si sa."""
    if not isinstance(testo, str) or not isinstance(chiesto, str) or not _GENITORE.search(str(nome or "")) or not (m := _DI_MIO_FIGLIO.search(chiesto[:6000])):
        return ""
    if re.search(rf"\b{re.escape(m[2])}\b", testo) or not (tutti := _TUTTI_DI.search(chiesto[:6000])) or m[1] != "figlio":
        return ""
    return f"{m[2]} {tutti[1]}"


def _di_piu(stato: dict, chi: tuple) -> str:
    """L'indirizzo del modulo di piu' persone che ha davanti, senza la domanda in fondo: rifiutato, «/iscriviti?quanti=3» diventa «/iscriviti», ed e' lo stesso. "" = non e' quello."""
    qui, suo = (str((stato.get(k) or {}).get(chi) or "").split("?")[0].split("#")[0] for k in ("dove_pc", "moduli_di_piu"))
    return qui if qui == suo else ""


async def tutta_la_pagina(stato: dict, nome: str, a: dict, fai) -> None:
    """Riempito il modulo, la pagina e' scorsa in giu' e dell'elenco resta l'ultima persona: prima di mandarlo si rilegge intero, da soli. Alle altre due mancavano il giro e la quota, e nessuno lo diceva (AI vera, 27/12/2026)."""
    chi = elenco_visto._chiave(nome, str(stato.get("pc_id") or ""), a)
    if nome != "pc_browser_clicca" or not fine_lavoro._CHIUDE.search(pc_pagina.nome_pulito(elenco_visto._senza_tipo(str(a.get("nome") or "")))) \
            or not _di_piu(stato, chi):
        return
    prima = (stato.get("elenchi_pc") or {}).get(chi)
    await fai("pc_browser_elementi", {"mano": a.get("mano") or 1, "tutta": True, "spiegazione": "Rileggo il modulo prima di mandarlo"})
    if not (stato.get("elenchi_pc") or {}).get(chi) and prima:
        stato["elenchi_pc"][chi] = prima


async def mette_lui(stato: dict, nome: str, a: dict, fai) -> str:
    """Sta per mandare il modulo di piu' persone: quello che manca a ognuna e che si sa per certo (il giro detto dall'utente, la quota dell'eta', il cognome, la taglia) lo mette l'app. Glielo si diceva, e un'AI ha premuto
    di nuovo «Invia» senza il giro di Elio (27/12/2026). Quello che non si sa resta a fermo()."""
    chi = elenco_visto._chiave(nome, str(stato.get("pc_id") or ""), a)
    if nome != "pc_browser_clicca" or not fine_lavoro._CHIUDE.search(pc_pagina.nome_pulito(elenco_visto._senza_tipo(str(a.get("nome") or "")))) or not (dove := _di_piu(stato, chi)):
        return ""
    chiesto, elenco = str(estranei.intera(stato) or "")[:6000], elenco_visto._elenco(stato, nome, a)
    gia, fatte = stato.setdefault("messi_a_ognuno", set()), []
    for di_chi, _manca, gesti in _di_ognuno(elenco, elenco_visto.crude(stato, nome, a), elenco_visto.scelte(stato, nome, a), chiesto):
        for g in gesti:
            chiave = (chi, dove, g["numero"], g.get("testo") or g["nome"])
            if g.get("testo") == "…" or chiave in gia or len(fatte) >= 24 or g["fai"] == "spunta" and not _detta(g["nome"], chiesto):
                continue
            gia.add(chiave)
            base = {"mano": a.get("mano") or 1, **({"pc": a["pc"]} if a.get("pc") else {}), "numero": g["numero"], "spiegazione": "Completo il modulo con quello che ha detto l'utente"}
            esito = await fai(*(("pc_browser_clicca", {**base, "nome": f"scelta: {g['nome']}"}) if g["fai"] == "spunta" else ("pc_browser_scrivi", {**base, "nome": g["nome"], "testo": g["testo"]})))
            if esito.startswith(("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON")):
                return _messe(fatte)
            fatte.append(f"{di_chi}, «{str(g.get('testo') or g['nome'])[:50]}»")
    if fatte:
        await tutta_la_pagina(stato, nome, a, fai)
    return _messe(fatte)


def _messe(fatte: list[str]) -> str:
    return f"\n(Prima di premere ho messo io, da quello che ha detto l'utente: {'; '.join(fatte)}.)" if fatte else ""


def _detta(nome: str, chiesto: str) -> bool:
    """«Facciamo il giro corto»: quella scelta l'ha nominata, con due parole almeno, e non per dire di no."""
    p = re.findall(r"\w+", liscio(re.split(r"[,(:]", nome)[0]))
    detto = " ".join(re.findall(r"\w+", liscio(chiesto)))
    trovate = list(re.finditer(rf"\b{re.escape(' '.join(p))}\b", detto)) if len(p) > 1 else []
    return bool(trovate) and not any(re.search(r"\b(?:non|no|niente|senza|not|without|nicht|kein\w*|pas|sin|sem)\b(?: \w+){0,3} $", detto[max(0, m.start() - 40):m.start()]) for m in trovate)


def _quale_giro(elenco: dict, giro: list[int], chiesto: str) -> int:
    """«Facciamo il giro corto»: fra «Giro corto, 4 km» e «Giro lungo, 11 km» e' il primo dei due. Se non si capisce, il primo della fila."""
    dette = [n for n in giro if len(p := re.findall(r"\w+", liscio(re.split(r"[,(:]", elenco[n][1])[0]))) and re.search(rf"\b{re.escape(' '.join(p))}\b", " ".join(re.findall(r"\w+", liscio(chiesto))))]
    return dette[0] if len(dette) == 1 else giro[0]


def _di_ognuno(elenco: dict, crude: dict, voci: dict, chiesto: str = "") -> list[tuple[str, list[str], list[dict]]]:
    """[(di chi, che cosa non va, i gesti da completare)]."""
    fuori = []
    for chi, nn in gruppi(elenco, crude):
        manca, gesti, giro = [], [], []
        suo_nome = next((str(elenco[n][2]) for n in nn if elenco[n][0] in _CAMPI and _NOME_INTERO.search(elenco[n][1])), "")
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
                quale = _quale_giro(elenco, giro, chiesto)
                gesti.append({"fai": "spunta", "numero": quale, "nome": elenco[quale][1]})
            giro = []
            if tipo in _CAMPI and not dentro and _SERVE.search(crude.get(n) or ""):
                manca.append(f"«{nome[:50]}» ({n})")
                gesti.append({"fai": "scrivi", "numero": n, "nome": nome, "testo": "…"})
            elif tipo == "menu a tendina":
                sue = [x for x in voci.get(pc_pagina.piano(nome)) or [] if x]
                fasce = _tariffe([*sue, dentro])
                giusta = [v for v, (da, a) in fasce.items() if eta is not None and da <= eta <= a]
                if (detta := voce_per_lui(suo_nome, [*sue, dentro], chiesto)) and detta != dentro:
                    manca.append(f"in «{nome[:50]}» ({n}) c'e' «{dentro}», e l'utente ha detto «{detta}»")
                    gesti.append({"fai": "scrivi", "numero": n, "nome": nome, "testo": detta})
                elif _SEGNAPOSTO.match(dentro):
                    if _SERVE.search(crude.get(n) or ""):
                        manca.append(f"«{nome[:50]}» ({n})" + (f": ha {eta} anni, quindi «{giusta[0]}»" if len(giusta) == 1 else ""))
                        gesti.append({"fai": "scrivi", "numero": n, "nome": nome, "testo": giusta[0] if len(giusta) == 1 else "…"})
                elif len(giusta) == 1 and dentro in fasce and dentro != giusta[0]:
                    manca.append(f"in «{nome[:50]}» ({n}) c'e' «{dentro}», ma ha {eta} anni: ci va «{giusta[0]}»")
                    gesti.append({"fai": "scrivi", "numero": n, "nome": nome, "testo": giusta[0]})
        fuori.append((chi, manca, gesti))
    for n in [] if fuori else sorted(elenco):   # riempiti, della pagina si vede una persona sola: i gruppi uguali non ci sono piu', la fascia sbagliata si'
        tipo, nome, dentro = elenco[n]
        if tipo != "menu a tendina" or not dentro:
            continue
        fasce = _tariffe([*[x for x in voci.get(pc_pagina.piano(nome)) or [] if x], dentro])
        eta = _eta_accanto(elenco, n) if dentro in fasce else None
        giusta = [v for v, (da, al) in fasce.items() if eta is not None and da <= eta <= al]
        if len(giusta) == 1 and dentro != giusta[0] and liscio(dentro) not in liscio(chiesto):
            chi = next((str(elenco[k][2]) for k in sorted((k for k in elenco if k < n), reverse=True) if elenco[k][0] in _CAMPI and _NOME_INTERO.search(elenco[k][1]) and elenco[k][2]), "nella pagina")
            fuori.append((chi, [f"in «{nome[:50]}» ({n}) c'e' «{dentro}», ma ha {eta} anni: ci va «{giusta[0]}»"], [{"fai": "scrivi", "numero": n, "nome": nome, "testo": giusta[0]}]))
    return fuori


def _pronti(nome: str, a: dict, elenco: dict, voci: dict, ognuno: list) -> tuple[str, str]:
    """(che cosa c'e' nei menu', la fila dei gesti da completare)."""
    nel_menu = {elenco[g["numero"]][1]: voci.get(pc_pagina.piano(g["nome"])) or [] for _c, _m, gesti in ognuno for g in gesti if g.get("testo") == "…" and elenco[g["numero"]][0] == "menu a tendina"}
    passi = {"dove": "browser" if nome.startswith("pc_browser_") else "schermo", **({"mano": a.get("mano") or 1} if nome.startswith("pc_browser_") else {}), "passi": [g for _c, _m, gesti in ognuno for g in gesti][:40]}
    return "".join(f" In «{k[:50]}» si sceglie tra: {', '.join(str(x)[:40] for x in v[:16])}." for k, v in list(nel_menu.items())[:3]), json.dumps(passi, ensure_ascii=False)[:5000]


_CON_GLI_ANNI = re.compile(r"\b(?<![Vv]ia )(?<!iazza )(?<!orso )(?<!iale )(?!(?:Via|Viale|Piazza|Piazzale|Corso|Largo|Vicolo|Strada|Interno|Scala|Piano|Numero|Classe|Sala|Alle|Dal|Dalle)\b)([A-Z][a-zà-ù']{2,20}(?: [A-Z][a-zà-ù']{2,20})?)(?:,? (?:che |and |ed? )?(?:ne ha|ha|ho|di|has|is|aged)|,|:)? \(?(\d{1,3})\b(?! ?(?:[.,:/]\d|€|euro|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|km|kg|cm|persone|posti))")


def le_persone(chiesto: str, quante: int) -> list[tuple[str, str]]:
    """[(nome, anni)] quando l'utente li ha detti di tutti, e sono proprio quanti ne vuole il modulo. [] = non si sa."""
    trovate = list(dict.fromkeys((m[1], m[2]) for m in _CON_GLI_ANNI.finditer(chiesto[:6000]) if int(m[2]) < 110))
    return trovate if len(trovate) == quante == len({n for n, _e in trovate}) else []


def _da_sola(stato: dict, a: dict, elenco: dict, crude: dict, voci: dict) -> tuple[list[dict], list[str]]:
    """(i gesti sicuri di tutte le persone, che cosa resta da mettere). Nome, eta', giro, quota e taglia l'utente li ha detti: non serve un'AI per ricopiarli (27/12/2026: davanti al modulo vuoto ha raccontato di averlo mandato)."""
    chiesto = str(estranei.intera(stato) or "")[:6000]
    tutti = gruppi(elenco, crude)
    gente, passi, resta = le_persone(chiesto, len(tutti)), [], []
    if not gente:
        return [], []
    for (_chi, nn), (chi, anni) in zip(tutti, gente):
        eta, giro = int(anni), []
        for n in [*nn, 0]:
            tipo, nome, dentro = elenco[n] if n else ("", "", "")
            if tipo == "scelta":
                giro.append(n)
                continue
            if len(giro) >= 2 and not any(elenco[g][2] and not str(elenco[g][2]).startswith("non") for g in giro):
                dette = [g for g in giro if _detta(elenco[g][1], chiesto)]
                if len(dette) == 1:
                    passi.append({"fai": "spunta", "numero": dette[0], "nome": elenco[dette[0]][1]})
                else:
                    resta.append(f"per {chi} uno fra " + ", ".join(f"«{elenco[g][1][:40]}» ({g})" for g in giro[:6]))
            giro = []
            if not n or tipo not in (*_CAMPI, "menu a tendina"):
                continue
            sue = [x for x in voci.get(pc_pagina.piano(nome)) or [] if x]
            testo = ""
            if tipo in _CAMPI and _NOME_INTERO.search(nome):
                testo = chi if " " in chi else _come_ha_detto(nome, chi, chiesto)
                if not testo:   # il cognome non l'ha detto: tutto il modulo resta all'AI, che glielo chiede
                    return [], []
            elif tipo in _CAMPI and re.fullmatch(r"\W*(?:nome|name|vorname|nombre|prenom)\W*", liscio(nome)):
                testo = chi.split()[0]
            elif tipo in _CAMPI and _ETA.search(liscio(nome).replace("'", " ")):
                testo = _come_ha_detto(nome, anni, chiesto) or anni
                eta = int(testo)
            elif tipo == "menu a tendina" and (fasce := _tariffe([*sue, dentro])):
                giusta = [v for v, (da, al) in fasce.items() if da <= eta <= al]
                testo = giusta[0] if len(giusta) == 1 else ""
            elif tipo == "menu a tendina":
                testo = voce_per_lui(chi, sue, chiesto)
            if testo:
                passi.append({"fai": "scrivi", "numero": n, "nome": nome, "testo": testo})
            elif _SERVE.search(crude.get(n) or ""):
                resta.append(f"«{nome[:50]}» ({n}) per {chi}")
    return passi, resta


def adesso(stato: dict) -> tuple[str, dict] | None:
    """La fila di tutti, pronta: la fa l'app, una volta sola, prima di chiedere all'AI."""
    if not (fila := stato.pop("fila_di_ognuno", None)):
        return None
    a, quanti, resta = fila
    if len(a["passi"]) > 20:   # quanti ne fa pc_passi in una volta
        stato["fila_di_ognuno"] = ({**a, "passi": a["passi"][20:]}, quanti, resta)
        return "pc_passi", {**a, "passi": a["passi"][:20]}
    stato["nota_dopo"] = (f"(Controllo automatico di Jack, non dell'utente) I dati delle {quanti} persone li ha appena scritti l'app, da quello che ha detto l'utente: non riscriverli. "
                          + (f"Restano: {'; '.join(resta[:10])}. " if resta else "") + "Guarda adesso il resto della pagina, sotto alle persone (telefono, codice, le altre domande), riempilo con quello che ha detto l'utente e poi premi il suo pulsante.")
    return "pc_passi", a


def appena_aperto(stato: dict, nome: str, a: dict, esito: str) -> str:
    """Il modulo di piu' persone e' appena comparso, tutto vuoto: la fila da completare arriva subito e non solo quando si prova a mandarlo (AI vera, 27/12/2026: davanti a diciotto caselle vuote ha risposto «ho finito»). "" = niente."""
    if nome not in ("pc_browser_clicca", "pc_browser_apri", "pc_browser_scrivi", "pc_browser_elementi", "pc_clicca", "pc_elementi") or not isinstance(esito, str) or esito.count("(di: ") < 4:
        return ""
    if nome.startswith("pc_browser_") and len(gruppi(elenco_visto._elenco(stato, nome, a), elenco_visto.crude(stato, nome, a))) >= 2:
        chi = elenco_visto._chiave(nome, str(stato.get("pc_id") or ""), a)
        stato.setdefault("moduli_di_piu", {})[chi] = (stato.get("dove_pc") or {}).get(chi)
    if stato.get("piu_persone_dette"):
        return ""
    elenco, crude, voci = elenco_visto._elenco(stato, nome, a), elenco_visto.crude(stato, nome, a), elenco_visto.scelte(stato, nome, a)
    ognuno = _di_ognuno(elenco, crude, voci)
    if len(ognuno) < 2 or any(len(gesti) < 2 for _c, _m, gesti in ognuno) or any(elenco[n][0] in _CAMPI and elenco[n][2] for _c, nn in gruppi(elenco, crude) for n in nn):
        return ""
    stato["piu_persone_dette"] = True
    if nome.startswith("pc_browser_") and "pc_passi" in str(stato.get("nomi_attivi") or "") and stato.get("sul_pc") and not stato.get("detto_no"):
        suoi, resta = _da_sola(stato, a, elenco, crude, voci)
        if len(ognuno) * 2 <= len(suoi) <= 60:
            stato["fila_di_ognuno"] = ({"dove": "browser", "mano": a.get("mano") or 1, **({"pc": a["pc"]} if a.get("pc") else {}), "passi": suoi, "spiegazione": "Scrivo i dati di ognuno"}, len(ognuno), resta)
            return f"\n(Questo modulo e' per {len(ognuno)} persone: i dati di ognuna li scrive adesso l'app.)"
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
    return (f"NON PREMUTO: prima controlla. «{bottone[:40]}» non e' ancora partito: c'e' qualcosa che non torna, o che manca. {detto[:2500]}."
            + menu
            + f" Riempi tutto in una fila sola, coi dati che ha detto l'utente al posto dei puntini (dove si sceglie fra due, metti quella giusta): pc_passi con {passi}\n"
              f"Quello che l'utente non ha detto non inventarlo: chiediglielo. Poi premi di nuovo «{bottone[:40]}».")
