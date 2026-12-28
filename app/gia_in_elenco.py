"""Prima di registrare tante schede in un programma (27/12/2026).

Cinque giochi da mettere in un catalogo, «uno mi sa che ce l'avevamo già»: un'AI vera li ha registrati tutti e cinque, e «Pirati a merenda» nell'elenco c'era, in vista. Nella stessa risposta ha scritto nelle note «manca un gufo blu», e alla
casella «Mancano dei pezzi» ha detto no. Sono due cose che si vedono senza un'AI:
- c_e_gia(): quello che ha gia' la sua riga nell'elenco davanti non si registra un'altra volta, se l'utente ha avvisato;
- manca():   la casella che dice se manca qualcosa segue le note della stessa scheda.

Solo codice, sul server."""
from __future__ import annotations

import json
import re

from . import elenco_visto, estranei, pc_pagina
from .quale_riga import liscio

_AVVISA = re.compile(r"\bgia\b|\bdoppi\w*|\bdoppion\w*|\bdue volte\b|\balready\b|\btwice\b|\bduplicat\w*|\bschon\b|\bdoppelt\w*|\bdeja\b|\bya (?:esta|lo|la|tenemos|hay)\b|\bduplicad\w*|\bja (?:esta|temos|existe|tinhamos)\b")
_CASELLA = re.compile(r"\b(?:manc\w+|incomplet\w*|missing|incomplete|fehl\w*|unvollstandig\w*|manqu\w+|falta\w*|faltan\w*)\b")
_MANCA = re.compile(r"\b(?:manca|mancano|mancante|mancanti|missing|fehlt|fehlen|manque|manquent|falta|faltan|faltam)\b")
_MAI_DOPPIA = re.compile(r"\bnon (?:(?:mi|ci|me ne|ne|gli|le) )?(?:far\w*|fare|crear\w*|aggiunger\w*|metter\w*|registrar\w*|voglio|servono?|voglio avere)\b[^.!?\n]{0,20}\b(?:un'altra|un altro|altr[aeio]|due|doppi\w*|second[ao]|nuov[ao])\b")   # «se è così non fargli un'altra scheda»
_NIENTE = re.compile(r"\b(?:non|niente|nulla|nessun\w*|not|nothing|none|no|nicht|nichts|kein\w*|rien|ne|nada|nao)\b")


def manca(righe: list[dict]) -> list[str]:
    """Mette «sì» alla casella «Mancano dei pezzi» dove le note della stessa riga dicono che cosa manca. Torna quelle cambiate."""
    fatte = []
    for r in righe:
        for k, v in r.items():
            if not _CASELLA.search(liscio(k)[:80]) or (v if isinstance(v, bool) else pc_pagina.si_o_no(v)) is not False or str(v).strip() == "":
                continue
            for k2, nota in r.items():
                if k2 == k or not isinstance(nota, str) or len(nota.split()) < 2:
                    continue
                if any(_MANCA.search(p) and not _NIENTE.search(p) for p in re.split(r"[.;,!?\n]| ma | but | aber | mais | pero ", liscio(nota)[:600].replace("'", " "))):
                    r[k] = "sì"
                    fatte.append(f"«{k[:40]}» = sì per «{str(next(iter(r.values())))[:50]}»: nella stessa scheda c'e' scritto «{nota.strip()[:90]}»")
                    break
    return fatte


def con_la_casella(elenco: dict, righe: list[dict], documenti: dict) -> list[str]:
    """Come manca_nel_documento, quando l'AI la casella «Mancano dei pezzi» non l'ha nemmeno nominata: la scheda restava indietro, con «Manca un gufo blu» scritto nelle note (AI vera, 27/12/2026)."""
    caselle = [v[1] for v in elenco.values() if v[0] == "casella" and v[1] and _CASELLA.search(liscio(v[1])[:80])]
    if len(caselle) != 1:
        return []
    fatte = []
    for r in righe:
        if any(_CASELLA.search(liscio(str(k))[:80]) for k in r):
            continue
        r[caselle[0]] = "no"
        if sue := manca([r]) or manca_nel_documento([r], documenti):
            fatte += sue
        else:
            del r[caselle[0]]
    return fatte


def manca_nel_documento(righe: list[dict], documenti: dict) -> list[str]:
    """«La Torre dei Gufi. […] Manca un gufo blu», e alla casella «Mancano dei pezzi» sta per dire no: lo dice la riga della lettera che parla di quel titolo."""
    fatte = []
    for r in righe:
        nome = liscio(str(next((v for k, v in r.items() if k.lower() != "riga" and isinstance(v, str) and v.strip()), ""))).strip()
        k = next((k for k, v in r.items() if _CASELLA.search(liscio(k)[:80]) and (v if isinstance(v, bool) else pc_pagina.si_o_no(v)) is False and str(v).strip()), None)
        if k is None or len(nome) < 4:
            continue
        for riga in [x for t in list((documenti or {}).values())[:60] for x in str(t or "")[:40_000].splitlines() if len(x) < 1500 and liscio(x).lstrip(" -•*0123456789.)").startswith(nome)]:
            if detto := next((p.strip() for p in re.split(r"[.;!?]", riga) if _MANCA.search(liscio(p)) and not _NIENTE.search(liscio(p))), ""):
                r[k] = "sì"
                fatte.append(f"«{k[:40]}» = sì per «{nome[:50]}»: nel documento c'e' scritto «{detto[:90]}»")
                break
    return fatte


def c_e_gia(stato: dict, elenco: dict, righe: list[dict]) -> list[tuple[dict, str]]:
    """[(riga, com'e' nell'elenco)] delle schede col nome di una riga che si vede. Solo se l'utente ha detto che qualcuna c'era; di ognuna lo si dice una volta: se la rimanda, vuol dire che la vuole."""
    if not righe or not _AVVISA.search(liscio(estranei.intera(stato) or "")[:6000]):
        return []
    viste: dict[str, list[str]] = {}
    righe_viste = [str(v[1]) for v in elenco.values() if v[0] in ("voce di elenco", "riga")]
    dietro = [r for t in (stato.get("righe_delle_finestre") or {}).values() for r in t]   # il modulo era gia' aperto, e l'elenco stava nella finestra dietro: li ha registrati tutti e cinque (27/12/2026)
    for riga in dict.fromkeys([*righe_viste, *dietro]):
        if "|" in riga:
            for cella in riga.split("|")[:3]:
                viste.setdefault(liscio(cella).strip(), []).append(" ".join(riga.split()))
    mai = bool(_MAI_DOPPIA.search(liscio(estranei.intera(stato) or "")[:6000]))   # detto chiaro: rimandata uguale non diventa una scheda doppia (AI vera, 27/12/2026: «Pirati a Merenda» tre volte)
    aperta = {liscio(str(v[2] or "")).strip() for v in elenco.values() if v[0] == "campo di testo"} if not _SCHEDA_NUOVA.search(liscio((stato.get("titoli_pc") or [""])[-1])) else set()   # la sua scheda e' gia' davanti: si sta cambiando quella
    gia, fuori = stato.setdefault("dette_gia_in_elenco", set()), []   # chi non arriva a dirlo lo disdice con non_detto()
    for r in righe:
        nome = liscio(str(next((v for k, v in r.items() if k.lower() != "riga" and isinstance(v, str) and v.strip()), ""))).strip()
        if len(re.findall(r"[a-z]", nome)) >= 4 and (trovate := viste.get(nome, [])) and (len(trovate) == 1 and nome not in gia or mai and nome not in aperta):
            gia.add(nome)
            fuori.append((r, trovate[0]))
    return fuori


def non_detto(stato: dict, gia: list[tuple[dict, str]]) -> None:
    """La chiamata e' tornata indietro per un altro motivo, e che quella scheda c'era gia' l'AI non l'ha letto: la prossima volta si dice ancora (27/12/2026: «Pirati a merenda» registrato doppio)."""
    for r, _riga in gia:
        stato.get("dette_gia_in_elenco", set()).discard(liscio(str(next((v for k, v in r.items() if k.lower() != "riga" and isinstance(v, str) and v.strip()), ""))).strip())


_APRE_LA_SCHEDA = re.compile(r"(?:apri|modifica|dettagli|scheda|edit|open|details?|bearbeiten|offnen|modifier|ouvrir|editar|abrir)\b(?!.*\b(?:nuov\w*|file|new|neu\w*|nouv\w*|nuev\w*|nov\w*)\b)")


def per_cambiarla(elenco: dict, riga: str, dove: str = "schermo") -> str:
    """La fila pronta per aprire la scheda di quella riga: sceglierla, e il pulsante che la apre. "" = quel pulsante non si vede."""
    piatta = " ".join(str(riga).split())
    n = next((n for n, v in elenco.items() if v[0] in ("voce di elenco", "riga") and " ".join(str(v[1]).split()) == piatta), None)
    bottoni = [(b, v[1]) for b, v in elenco.items() if v[0] == "pulsante" and _APRE_LA_SCHEDA.match(liscio(str(v[1])).strip())]
    if n is None or dove != "schermo" or len(bottoni) != 1:
        return ""
    return 'pc_passi con ' + json.dumps({"dove": dove, "passi": [{"fai": "clicca", "numero": n, "nome": piatta[:80]}, {"fai": "clicca", "numero": bottoni[0][0], "nome": bottoni[0][1]}]}, ensure_ascii=False)


def si_cambia_cosi(elenco: dict, righe: list[dict], pulsante: str) -> str:
    """Vuole «registrare» {"Cognome e nome": "Riva Matteo", "Classe": "2A", "Dieta": "Senza latte"}: Matteo la sua riga ce l'ha, e «Senza latte» e' una casella. Tre giri a vuoto, e ha rinunciato (AI vera, 27/12/2026)."""
    r = next((x for x in righe if isinstance(x, dict)), {})
    valori = [liscio(str(v)).strip() for k, v in r.items() if k.lower() != "riga" and isinstance(v, (str, int)) and str(v).strip()]
    if len(valori) < 2 or len(re.findall(r"[a-z]", valori[0])) < 4:
        return ""
    trovate = [(n, str(v[1])) for n, v in elenco.items() if v[0] in ("voce di elenco", "riga") and "|" in str(v[1]) and (celle := [liscio(c).strip() for c in str(v[1]).split("|")]) and valori[0] in celle and any(x in celle for x in valori[1:])]
    if len(trovate) != 1:
        return ""
    n, riga = trovate[0]
    caselle = [v[1] for v in elenco.values() if v[0] == "casella" and any(re.search(rf"(?<!\w){re.escape(liscio(v[1]).strip())}(?!\w)", x) for x in valori[1:]) and len(v[1]) > 3]
    passi = [{"fai": "clicca", "numero": n, "nome": " ".join(riga.split())[:80]}, *({"fai": "spunta", "nome": c} for c in caselle[:6])]
    return (f"\nMa «{' '.join(riga.split())[:120]}» c'e' gia': non si registra, si cambia la sua scheda. Gia' pronto: pc_passi con {json.dumps({'dove': 'schermo', 'passi': passi}, ensure_ascii=False)}. "
            f"Poi togli la spunta (o cambia il campo) solo a quello che l'utente ha detto che non vale piu', lascia tutto il resto com'e', e alla fine premi «{pulsante[:40]}». Le altre righe con un nome simile non toccarle.")


def _titolo_di(r: dict) -> str:
    return liscio(str(next((v for k, v in r.items() if k.lower() != "riga" and isinstance(v, str) and v.strip()), ""))).strip()


def registrata(stato: dict, r: dict) -> None:
    """Registrata da Jack in questa richiesta: se poi l'AI la rimanda, non e' «uno che ce l'avevamo gia'»."""
    if t := _titolo_di(r):
        stato.setdefault("registrate_qui", set()).add(t)


def _appena_fatte(stato: dict | None, gia: list[tuple[dict, str]], nome) -> tuple[list[tuple[dict, str]], str]:
    """«c'e' gia': apri la sua scheda e aggiungi le copie», detto dei quattro giochi appena registrati da Jack: l'AI ha messo 3 copie anche a loro (AI vera, 27/12/2026)."""
    mie = [(r, x) for r, x in gia if _titolo_di(r) in ((stato or {}).get("registrate_qui") or ())]
    if not mie:
        return gia, ""
    return [g for g in gia if not any(g[0] is r for r, _x in mie)], (f"\n- GIA' REGISTRATE DA TE poco fa in questo lavoro, e sono a posto: {'; '.join(f'«{nome(r)[:80]}»' for r, _x in mie)}. Non aprirle, non cambiarle e non aggiungere copie: "
                                                                    "se manca altro della richiesta fallo, se no rispondi all'utente.")


def detto(gia: list[tuple[dict, str]], nome, elenco: dict | None = None, dove: str = "schermo", stato: dict | None = None) -> str:
    gia, fuori = _appena_fatte(stato, gia, nome)
    for r, riga in gia:
        pronta = per_cambiarla(elenco or {}, riga, dove)
        fuori += (f"\n- NON registrata: «{nome(r)[:120]}», perche' nell'elenco c'e' gia': «{riga[:160]}». Apri quella riga{f' ({pronta})' if pronta else ''}, leggi la sua scheda e cambia solo quello che cambia "
                  "(se si contano le copie o i pezzi: quelli che c'erano piu' questi), poi salva.")
        titolo = str(next((v for k, v in r.items() if k.lower() != "riga" and isinstance(v, str) and v.strip()), ""))
        if fatta := _ritoccata(stato, titolo):
            fuori += f" In «{fatta[0]}» l'app ha gia' messo {fatta[1]}, comprese quelle che arrivano: se nell'elenco si legge {fatta[1]} e' a posto, e non si aggiunge altro."
            continue
        fuori += quante(stato, titolo, riga) if stato else ""
        if not pronta and any(v[0] == "campo di testo" and liscio(str(v[2] or "")).strip() == liscio(titolo).strip() for v in (elenco or {}).values()):
            pronta = ' con {"dove": "schermo", "passi": []}'   # la sua scheda e' gia' aperta: manca solo il numero
        _da_ritoccare(stato, titolo, riga, pronta)
    return fuori


def _ritoccata(stato: dict | None, titolo: str) -> tuple[str, int] | None:
    """(la colonna, quante sono in tutto) se le copie che arrivano le ha gia' contate l'app: una seconda volta «1 piu' 2» diventava 5."""
    return ((stato or {}).get("ritoccati_qui") or {}).get(liscio(titolo).strip())


def _da_ritoccare(stato: dict | None, titolo: str, riga: str, pronta: str) -> None:
    """La scheda che c'era gia': da aprire e correggere adesso, una volta sola."""
    if stato is None or not pronta or _ritoccata(stato, titolo) or _se_n_e_parlato(stato, titolo) or not (c := _di_quante(stato, titolo, riga)):
        return
    stato.setdefault("da_ritoccare", []).append((titolo[:80], json.loads(pronta.partition(" con ")[2]), c[0], c[1], c[1] + c[2]))
    stato.setdefault("ritoccati_qui", {})[liscio(titolo).strip()] = (c[0], c[1] + c[2])


def adesso(stato: dict) -> tuple[str, dict] | None:
    """La scheda che c'era gia', con le copie da aggiornare: la apre l'app e ci scrive il numero, e resta da salvare. L'AI rispondeva «portate a 3 copie» senza averla aperta (27/12/2026)."""
    if not (tutte := stato.get("da_ritoccare")):
        return None
    titolo, fila, colonna, era, diventa = tutte.pop(0)
    stato["nota_dopo"] = (f"(Controllo automatico di Jack, non dell'utente) L'app ha aperto la scheda di «{titolo}», che c'era gia', e in «{colonna}» ha messo {diventa} (erano {era}). Se qui sopra si vede, non cambiare altro in quella scheda "
                          "e salvala adesso col suo pulsante; se non e' andata, falla tu. Finche' non e' salvata non e' fatto. Poi vai avanti con quello che manca della richiesta: gli altri non sono ancora registrati, se non l'hai fatto tu.")
    return "pc_passi", {**fila, "passi": [*fila["passi"], {"fai": "scrivi", "nome": colonna, "testo": str(diventa), "sostituisci": True}]}


_VOCE = re.compile(r"(?:(?:[-•*]|\d{1,3}[.)])[ \t]{0,4})?([A-ZÀ-Ý][^\n.:;|]{2,50})[.:][ \t]{1,4}(?=\S)[^\n]{15}")
_NUOVO = re.compile(r"(?:nuov[oa]|aggiungi|inserisci|new|add|neu\w*|hinzuf\w*|nouve\w+|ajouter|nuev[oa]|anadir|nov[oa]|adicionar)\b")
_NELL_ELENCO = re.compile(r"\b(?:mett|inseri|registr|caric|aggiung|catalog|add|enter|register|eintrag|trag|ajout|enregistr|anad|introdu|adicion)\w*")


def confronto(stato: dict) -> str:
    """Letto il documento con le schede da registrare, e visto l'elenco del programma: quali ci sono gia', e quali no. Un'AI li cercava uno per uno, cinque domande, e concludeva che «Pirati a Merenda» non c'era (27/12/2026).
    Una volta per elenco."""
    detto, finestre = liscio(estranei.intera(stato) or "")[:6000], stato.get("righe_delle_finestre") or {}
    if not finestre or not stato.get("documenti_letti") or not _NELL_ELENCO.search(detto):
        return ""
    chi, righe = list(finestre.items())[-1]
    if len(righe) < 3 or chi in stato.setdefault("confronti_detti", set()):
        return ""
    titoli = max(([m[1].strip() for x in str(t or "")[:40_000].splitlines()[:600] if (m := _VOCE.match(x.strip()[:300])) and len(m[1].split()) <= 7] for t in list(stato["documenti_letti"].values())[-20:]), key=len, default=[])
    if not 3 <= len(set(map(liscio, titoli))) <= 40:
        return ""
    celle: dict[str, list[str]] = {}
    for r in righe:
        for c in r.split("|")[:3]:
            celle.setdefault(liscio(c).strip(), []).append(" ".join(r.split()))
    ci_sono = {t: celle[liscio(t).strip()][0] for t in titoli if len(celle.get(liscio(t).strip(), [])) == 1}
    if not ci_sono and not _AVVISA.search(detto) or len(ci_sono) == len(titoli):
        return ""
    stato["confronti_detti"].add(chi)
    elenco = (stato.get("elenchi_pc") or {}).get(chi[0]) or {}
    nuovo = [(n, v[1]) for n, v in elenco.items() if v[0] == "pulsante" and _NUOVO.match(liscio(str(v[1])).strip())]
    fuori = f"\n\n(CONFRONTATI DA JACK, il documento e le {len(righe)} righe che si vedono in «{str(chi[1])[:60]}»: non cercarli uno per uno."
    for t, r in ci_sono.items():
        pronta = per_cambiarla(elenco, r)
        fuori += f"\n- «{t}» c'e' gia': «{r[:160]}»." + quante(stato, t, r) + (f" La sua scheda si apre cosi': {pronta}" if pronta else "")
        if _AVVISA.search(detto):   # se non l'ha detto lui che uno c'era gia', che cosa farne lo decide l'AI
            _da_ritoccare(stato, t, r, pronta)
    mancano = [t for t in titoli if t not in ci_sono]
    stato["da_registrare"] = (mancano, nuovo[0] if len(nuovo) == 1 else None)
    fuori += f"\n- Non ci sono: {', '.join(f'«{t}»' for t in mancano)}."
    if len(nuovo) == 1:
        fuori += f" Per registrarli apri il modulo una volta sola, {json.dumps({'numero': nuovo[0][0], 'nome': nuovo[0][1]}, ensure_ascii=False)} con pc_clicca_elemento: poi una chiamata sola di pc_ognuno li registra tutti."
    return fuori + ")"


def gia_cercati(stato: dict, voci: list[str]) -> str:
    """Li cerca nell'elenco per vedere se ci sono, e il confronto l'ha gia' fatto l'app: cinque domande buttate (AI vera, 27/12/2026). "" = non sono quelli."""
    mancano, nuovo = stato.get("da_registrare") or ((), None)
    sue = {liscio(m).strip() for m in mancano}
    if not voci or not sue or not all(liscio(str(v)).strip() in sue for v in voci):
        return ""
    davanti = list(((stato.get("elenchi_pc") or {}).get(stato.get("elenco_davanti")) or {}).values())
    if sum(v[0] == "campo di testo" for v in davanti) >= 3 and not any(v[0] == "pulsante" and _NUOVO.match(liscio(str(v[1])).strip()) for v in davanti):   # il modulo e' gia' li', vuoto
        nuovo = None
    apri = f"apri il modulo, pc_clicca_elemento con {json.dumps({'numero': nuovo[0], 'nome': nuovo[1]}, ensure_ascii=False)}, e poi " if nuovo else ""
    return (f"GIA' CONTROLLATO: {', '.join(f'«{str(v)[:60]}»' for v in voci[:12])}: nell'elenco non ci sono ancora, non cercarli piu'. Vanno registrati adesso: {apri}una chiamata sola di pc_ognuno con «fai»: «compila» e una riga per ognuno, "
            "coi nomi dei campi del modulo e i dati del documento che hai letto.")


_COPIE = re.compile(r"\b(?:copie|copia|pezzi|quantita|scatole|giacenza|esemplari|copies|quantity|qty|stock|exemplare|exemplaires|copias|cantidad|unidades)\b")
_NE_ARRIVANO = re.compile(r"\b(\w{1,12}) (?:scatole|copie|pezzi|confezioni|esemplari|copies|boxes|exemplare|exemplaires|copias|cajas)\b")


def _ne_arrivano(stato: dict, titolo: str) -> int:
    """«Pirati a Merenda. Di questo vi porto due scatole»: 2. 0 = non lo dice, o non e' chiaro."""
    from .durate import _n   # solo qui
    chi = liscio(titolo).strip()
    detti = {n for t in list((stato.get("documenti_letti") or {}).values())[:60] for r in str(t or "")[:40_000].splitlines() if len(r) < 1500 and liscio(r).lstrip(" -•*0123456789.)").startswith(chi)
             for m in _NE_ARRIVANO.finditer(liscio(r)) if (n := _n(m[1]))}
    return next(iter(detti)) if len(chi) >= 4 and len(detti) == 1 else 0


def _se_n_e_parlato(stato: dict | None, titolo: str) -> bool:
    """In questa chat Jack ne ha gia' raccontato: l'utente ha risposto «sì sì», l'app ha rifatto il conto, e le 3 copie appena messe sono diventate 5 (AI vera, 27/12/2026)."""
    chi = liscio(titolo).strip()
    return len(chi) >= 4 and any(str(r) in ("assistant", "jack") and chi in liscio(str(t)) for r, t in (stato or {}).get("detti_prima") or ())


def quante(stato: dict, titolo: str, riga: str) -> str:
    """Quelle che c'erano piu' quelle che arrivano: l'AI ci ha scritto «2», ed erano 1 piu' 2 (27/12/2026)."""
    if _se_n_e_parlato(stato, titolo) and (c := _di_quante(stato, titolo, riga)):
        return f" In «{c[0]}» adesso c'e' {c[1]}. Di questa scheda hai gia' parlato prima in questa chat: se le copie le avevi aggiunte allora, in {c[1]} ci sono gia', e non si aggiunge altro."
    c = _di_quante(stato, titolo, riga)
    return f" In «{c[0]}» ce n'e' {c[1]} e ne arrivano {c[2]}: diventa {c[1] + c[2]}." if c else ""


def _di_quante(stato: dict, titolo: str, riga: str) -> tuple[str, int, int] | None:
    """(la colonna, quante ce n'e', quante ne arrivano)."""
    celle, n = [c.strip() for c in riga.split("|")], _ne_arrivano(stato, titolo)
    for k, righe in (stato.get("righe_delle_finestre") or {}).items():
        colonne = [c.strip() for c in str((stato.get("colonne_delle_finestre") or {}).get(k) or "").split("|")]
        if n and len(colonne) == len(celle) and any(" ".join(r.split()) == " ".join(riga.split()) for r in righe):
            for c, v in zip(colonne, celle):
                if _COPIE.search(liscio(c)) and v.isdigit():
                    return c, int(v), n
    return None


def _scrive_solo_le_nuove(stato: dict, chiave: str, a: dict) -> str:
    """Nella scheda che c'era gia', al posto di quante sono in tutto, scrive solo quelle arrivate. Una volta."""
    if not _COPIE.search(liscio(chiave)) or not _AVVISA.search(liscio(estranei.intera(stato) or "")[:6000]) or _SCHEDA_NUOVA.search(liscio((stato.get("titoli_pc") or [""])[-1])):
        return ""
    elenco = elenco_visto._elenco(stato, "pc_scrivi_testo", a)
    titolo = next((str(v[2]) for v in elenco.values() if v[0] == "campo di testo" and v[2] and re.search(r"[a-z]{3}", liscio(str(v[2])))), "")
    c_e = next((str(v[2]).strip() for v in elenco.values() if v[0] in ("campo di testo", "cursore") and pc_pagina.corto(v[1]) == chiave), "")
    if titolo and (fatta := _ritoccata(stato, titolo)) and c_e == str(fatta[1]) and str(a.get("testo") or "").strip() != c_e:
        return f"NON SCRITTO: in «{str(a.get('nome'))[:40]}» c'e' gia' {c_e}, che sono tutte, comprese quelle che arrivano. Lascia cosi' e salva la scheda."
    n = _ne_arrivano(stato, titolo) if titolo and not _se_n_e_parlato(stato, titolo) and c_e.isdigit() and int(c_e) else 0
    if not n or str(a.get("testo") or "").strip() != str(n) or (titolo, n) in stato.setdefault("somme_dette", set()):
        return ""
    stato["somme_dette"].add((titolo, n))
    return (f"NON SCRITTO: {n} sono quelle che arrivano adesso, e in «{str(a.get('nome'))[:40]}» ce n'era gia' {c_e}: in tutto sono {int(c_e) + n}. Gia' pronto: pc_scrivi_testo con "
            + json.dumps({k: v for k, v in a.items() if k in ("numero", "nome", "pc")} | {"testo": str(int(c_e) + n), "sostituisci": True}, ensure_ascii=False))


_SALVA = re.compile(r"(?:registr|salva|aggiung|inseri|crea\b|memorizz|conferm|ok\b|save|add\b|insert|create|record|speicher|hinzuf|eintrag|enregistr|ajout|guard|anad|agreg|adicion)")
_SCHEDA_NUOVA = re.compile(r"\b(?:nuov[oaie]|new|neu\w*|nouve\w+|nuev[oa]|nov[oa]|aggiungi|inserisci|add)\b")


def _mezza_vuota(stato: dict, titolo: str, scritti: dict, elenco: dict, bottone: str) -> str:
    """Ha scritto solo il titolo e salva: nel catalogo e' finita «La Volpe Smemorata | – | 0+ | 0 min», e nella lettera c'era tutto (AI vera, 27/12/2026). Una volta per titolo: se rifa' «Salva», la vuole cosi'."""
    mai = [(n, v[1], v[2]) for n, v in elenco.items() if v[0] == "campo di testo" and pc_pagina.corto(v[1]) not in scritti and str(v[2] or "").strip() in ("", "0", "1") and not re.search(r"\b(?:note|copie|notes|copies)\b", liscio(v[1]))]
    detta, chi = stato.setdefault("mezze_vuote_dette", set()), liscio(titolo).strip()
    if len(mai) < 3 or chi in detta or len(chi) < 4:
        return ""
    pezzo = next((x.strip() for t in list((stato.get("documenti_letti") or {}).values())[:60] for x in str(t or "")[:40_000].splitlines() if 40 < len(x) < 1500 and liscio(x).lstrip(" -•*0123456789.)").startswith(chi)), "")
    if not pezzo or not re.search(r"\d", pezzo):
        return ""
    detta.add(chi)
    passi = [{"fai": "scrivi", "numero": n, "nome": c, "testo": "…"} for n, c, _v in mai[:10]] + [{"fai": "clicca", "nome": bottone}]
    return (f"NON SALVATO ANCORA: di «{titolo[:80]}» hai scritto solo una parte, e {', '.join(f'«{c}»' for _n, c, _v in mai[:10])} sono rimasti com'erano all'inizio. Nel documento c'e' scritto: «{pezzo[:500]}». "
            f"Al posto dei puntini metti i dati, togli i gesti dei campi di cui li' non si parla, e fallo in una volta: pc_passi con {json.dumps({'dove': 'schermo', 'passi': passi}, ensure_ascii=False)}")


def fermo(stato: dict, nome: str, a: dict) -> str:
    """Le schede riempite a mano, una per una, non passavano da pc_ognuno: «Pirati a Merenda» e' entrato doppio, e «manca un gufo blu» senza la spunta su «Mancano dei pezzi» (AI vera, 27/12/2026). "" = si preme."""
    if nome not in ("pc_scrivi_testo", "pc_clicca_elemento"):
        return ""
    chiave, scritti = pc_pagina.corto(elenco_visto._senza_tipo(a.get("nome"))), stato.setdefault("scritti_nella_scheda", {})
    if nome == "pc_scrivi_testo":
        if chiave and (no := _scrive_solo_le_nuove(stato, chiave, a)):
            return no
        if chiave and str(a.get("testo") or "").strip():
            scritti[chiave] = str(a["testo"])[:300]
        return ""
    elenco = elenco_visto._elenco(stato, nome, a)
    if not _SALVA.match(liscio(elenco_visto._senza_tipo(a.get("nome"))).strip()) or not scritti or not _SCHEDA_NUOVA.search(liscio((stato.get("titoli_pc") or [""])[-1])):
        if _NUOVO.match(chiave):
            scritti.clear()
        return ""
    primo = next(((n, v[1]) for n, v in elenco.items() if v[0] == "campo di testo"), None)
    titolo = scritti.get(pc_pagina.corto(primo[1])) if primo else None
    if not titolo:
        return ""
    if trovata := c_e_gia(stato, {}, [{primo[1]: titolo}]):
        return (f"NON SALVATO: «{titolo[:80]}» nell'elenco c'e' gia': «{trovata[0][1][:160]}», e l'utente non vuole una scheda doppia. Chiudi questa scheda nuova senza salvarla («Annulla»), "
                "scegli quella riga, apri la sua scheda, cambia solo quello che cambia (se si contano le copie o i pezzi: quelli che c'erano piu' questi) e salva.")
    if vuota := _mezza_vuota(stato, titolo, scritti, elenco, str(a.get("nome"))):
        return vuota
    casella = next(((n, v[1]) for n, v in elenco.items() if v[0] == "casella" and str(v[2]).startswith("non ") and _CASELLA.search(liscio(v[1])[:80])), None)
    if casella and titolo not in stato.setdefault("mancanze_dette", set()) and manca_nel_documento([{primo[1]: titolo, casella[1]: "no"}], stato.get("documenti_letti") or {}):
        stato["mancanze_dette"].add(titolo)
        return (f"NON SALVATO ANCORA: di «{titolo[:80]}» il documento dice che manca qualcosa, e «{casella[1][:60]}» non e' spuntata. Gia' pronto: pc_passi con "
                + json.dumps({"dove": "schermo", "passi": [{"fai": "spunta", "numero": casella[0], "nome": casella[1]}, {"fai": "clicca", "nome": str(a.get("nome"))}]}, ensure_ascii=False) + "; se c'e' un campo per le note, scrivici che cosa manca.")
    scritti.clear()
    return ""


def come_si_cambia(stato: dict, nome: str, a: dict, esito) -> str:
    """Un clic sulla riga di un elenco per cambiarne un pezzo («Copie»), e non succede niente: le righe non si scrivono, si aprono. Una volta sola."""
    if nome != "pc_clicca_elemento" or "SENZA EFFETTO" not in str(esito)[:400] or stato.get("detto_come_si_cambia"):
        return ""
    elenco = elenco_visto._elenco(stato, nome, a)
    n = a.get("numero")
    tipo, riga = elenco[n][:2] if isinstance(n, int) and n in elenco else ("", "")
    if tipo not in ("voce di elenco", "riga") or "|" not in str(riga) or not (pronta := per_cambiarla(elenco, riga)):
        return ""
    stato["detto_come_si_cambia"] = True
    return f"\n(In un elenco non si scrive: per cambiare quella riga si apre la sua scheda. Gia' pronto: {pronta}; poi cambia il campo e salva.)"
