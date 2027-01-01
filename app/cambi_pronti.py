"""I cambi di turno che si possono fare, gia' pronti da scrivere (1/1/2027).

Chi sta dove lo dice chi_e_dove.py, e l'AI sbagliava lo stesso la scelta: un soccorritore non sostituito perche' chi viene «non puo' guidare», e un «venerdi' 14» che non esiste fatto due volte, il 14 e il 15.
- esiti():     di ogni messaggio si fa, o non si fa e perche'. Solo quando e' sicuro: una casella, una persona, un giorno che torna, il si' nella colonna di quel ruolo;
- chiamata():  tutti quelli da fare, nel foglio, con le colonne giuste;
- fermo():     sta scrivendo uno di quelli da non fare. Una volta sola.
Se l'utente ha detto anche altre regole («nessuno due turni di fila»), i cambi li scrive l'AI, non l'app. Solo regole, sta sul server."""
from __future__ import annotations

import json
import re

from .quale_riga import liscio

# Le due regole che si sanno gia' guardare: «alla guida solo chi ha il sì nel foglio Volontari», «se un messaggio non torna lascia com'è e dimmelo»
_REGOLA_NOTA = re.compile(r"\b(?:ha(?:nno)?|con|col|c'e'?) (?:il |un |scritto )?(?:si|yes)\b|\bnon (?:torna\w*|si capisc\w+|e' chiar\w|puo|possono)\b|\b(?:lasci\w+|dimmel\w|dimmi|avvisa\w*|richiamo)\b")
_ALTRA_REGOLA = re.compile(r"\b(?:massimo|almeno|minimo|mai|nessuno|nessun|di fila|consecutiv\w+|ripos\w+|tranne|eccetto|a meno|solo|soltanto|non|purche|basta che|preced\w+|prima di|never|only|at least|at most|unless|except|don't)\b")
_SCRIVILI = re.compile(r"\b(?:riport\w+|aggiorn\w+|segna\w*|segn[ai]\w*|sistem\w+|mettil\w+|metti|mettimi|applic\w+|fall[oi]|fa(?:i|mmi) i cambi|cambi[ao]\w*|correggi\w*|modific\w+|update|apply|change|put)\b")
_SOLO_DIRE = re.compile(r"\b(?:dimmi (?:solo |soltanto )?(?:quali|chi|se|cosa|che)|quali (?:cambi )?(?:si possono|posso)|controlla (?:solo|se|quali)|senza (?:toccar|cambiar|modificar)\w+|non (?:toccare|cambiare|modificare) (?:il|niente|nulla))\b")


def _dove(c: dict) -> str:
    return ", ".join(x for x in (c["momento"], c["ruolo"]) if x)


def _puo(c: dict, k: str, chi: str, sino: dict, del_ruolo) -> str | None:
    """"" = puo' stare in quella casella, il perche' se no, None = non si sa."""
    for titolo, valori in sino.items():
        if del_ruolo(titolo, c["ruolo"] or c["momento"]):
            detto = liscio(str(valori.get(k, "")))
            if re.match(r"(?:no|n|x|false|0)\b", detto):
                return f"{chi}, «{titolo}»: no"
            if not re.match(r"(?:si|s|yes|y|ok|true|1)\b", detto):
                return None
    return ""


def esiti(v: dict, per_giorno: dict, gente, sino: dict, bello, nel_momento, del_ruolo) -> list[dict]:
    """Un messaggio gia' letto da chi_e_dove: [{si, giorno, dove, era, nuovo, perche, doc, foglio}]. Vuoto = non si decide qui."""
    if len(v["io"]) != 1 or not v["cambia"] or not v.get("posti") or v.get("ignoti") or len(v.get("altri") or ()) != 1 or len(v["altri"][0][0]) != 1 or v["ritira"] and not v.get("ritirato"):
        return []
    lui, altro = next(iter(v["io"])), next(iter(v["altri"][0][0]))
    fuori = []
    for giorni, dubbio, parte in v["posti"]:
        if not giorni or len(giorni) > 1 and not dubbio:
            return []
        for g in giorni:
            oggi = per_giorno[bello(g)][1]
            vale = parte if any(nel_momento(c, parte) for c in oggi) else ""
            if any(c.get("buchi") or c["sigla"] or len(c["chi"]) > 1 for c in oggi if nel_momento(c, vale)):
                return []
            di = lambda k: [c for c in oggi if k in c["chi"] and nel_momento(c, vale)]  # noqa: E731
            sue, loro = di(lui), di(altro)
            if v["scambio"] and len(v["posti"]) > 1 and not sue:   # nell'altro giorno dello scambio ci va lui al posto dell'altro
                chi_esce, chi_entra, caselle = altro, lui, loro
            else:
                chi_esce, chi_entra, caselle = lui, altro, sue
                if loro and not dubbio and not v.get("ritirato"):
                    fuori += [{"si": False, "giorno": g, "dove": _dove(c), "era": gente.nomi[lui], "nuovo": gente.nomi[altro], "perche": f"{gente.nomi[altro]} in quel momento è già in turno", "doc": c["doc"], "foglio": c["nome_foglio"]} for c in sue[:1]]
                    continue
            if len(caselle) != 1:
                if dubbio:
                    continue
                return []
            c = caselle[0]
            perche = "ci ha ripensato: l'ha ritirato dopo" if v.get("ritirato") else dubbio or _puo(c, chi_entra, gente.nomi[chi_entra], sino, del_ruolo)
            if perche is None:
                return []
            fuori.append({"si": not perche, "giorno": g, "dove": _dove(c), "momento": c["momento"], "ruolo": c["ruolo"], "era": gente.nomi[chi_esce], "nuovo": gente.nomi[chi_entra], "perche": perche, "doc": c["doc"], "foglio": c["nome_foglio"]})
    if v["scambio"] and (len(v["posti"]) < 2 or len({x["nuovo"] for x in fuori}) < 2):   # uno scambio a meta' non si fa
        return []
    if any(not x["si"] for x in fuori):
        perche = next(x["perche"] for x in fuori if not x["si"])
        fuori = [{**x, "si": False, "perche": x["perche"] or perche} for x in fuori]
    return fuori


def _regole_sue(chiesto) -> bool:
    """Ha detto regole che qui non si guardano?"""
    frasi = re.split(r"[.;!?\n]\s?|,\s", liscio(str(chiesto or "")[:6000]))
    return any(_ALTRA_REGOLA.search(f) and not _REGOLA_NOTA.search(f) for f in frasi)


def li_scrive(chiesto) -> bool:
    piano = liscio(str(chiesto or "")[:6000])
    return bool(_SCRIVILI.search(piano)) and not _SOLO_DIRE.search(piano)


def chiamate(dati: bytes, doc: str, foglio: str, fatti: list[dict], giorno_di, insieme: bool = True) -> list[tuple[str, dict]]:
    """Le chiamate che scrivono quei cambi. [] = non si trova di sicuro la casella di tutti."""
    from . import valori_mancanti
    _libro, f, t = valori_mancanti._apri(dati, {"foglio": foglio} if foglio else {})
    posti = []
    for x in fatti:
        trovate = []
        for r in t.dati:
            col = next((c for c in sorted(t.nomi) if (g := giorno_di(f.si_legge(r, c))) and g.get("d") == x["giorno"].get("d") and g.get("m") in (None, 0, x["giorno"].get("m"))), None)
            if col is not None:
                trovate += [(r, c, col) for c in t.nomi if c != col and liscio(" ".join(f.si_legge(r, c).split())) == liscio(x["era"])]
        if len(trovate) > 1:
            parole = set(re.findall(r"[a-z]{3,}", liscio(f"{x['momento']} {x['ruolo']}")))
            voti = [(len(parole & set(re.findall(r"[a-z]{3,}", liscio(" ".join([str(t.nomi[c]), *(f.si_legge(r, k) for k in t.nomi if k != c)]))))), (r, c, k0)) for r, c, k0 in trovate]
            meglio = [p for n, p in voti if n == max(n for n, _p in voti)]
            trovate = meglio
        if len(trovate) != 1:
            return []
        posti.append((*trovate[0], x))
    if len({(r, c) for r, c, _k, _x in posti}) != len(posti):
        return []
    from .dato_mai_detto import _lettera
    chiave = {k for _r, _c, k, _x in posti}
    nomi = [str(n) for n in t.nomi.values()]
    if insieme and len(chiave) == 1 and len(set(nomi)) == len(nomi):
        k = chiave.pop()
        voci = [liscio(f.si_legge(r, k)) for r in t.dati]
        if all(voci.count(liscio(f.si_legge(r, k))) == 1 for r, _c, _k, _x in posti):
            righe: dict[int, dict] = {}
            for r, c, _k, x in posti:
                righe.setdefault(r, {str(t.nomi[k]): f.si_legge(r, k)})[str(t.nomi[c])] = x["nuovo"]
            return [("pc_foglio", {"file": [doc], "foglio": f.nome, "che": "compila", "righe": [righe[r] for r in sorted(righe)]})]
    return [("pc_foglio", {"file": [doc], "foglio": f.nome, "che": "scrivi", "casella": f"{_lettera(c)}{r}", "valore": x["nuovo"]}) for r, c, _k, x in posti]


def nota(cambi: list[dict], pronte: list[tuple[str, dict]], bello) -> str:
    una = lambda x: f"- {bello(x['giorno'])}, {x['dove']}: {x['era']} → {x['nuovo']}"  # noqa: E731
    si, no = [x for x in cambi if x["si"]], [x for x in cambi if not x["si"]]
    return ("\nALLA FINE, guardando il foglio, i sì e i no e le date:\n"
            + ("SI FANNO:\n" + "\n".join(map(una, si)) + "\n" if si else "")
            + ("NON SI FANNO, la casella resta com'è e all'utente si dice perché:\n" + "\n".join(f"{una(x)}. Perché: {x['perche']}" for x in no) + "\n" if no else "")
            + ("La chiamata è già pronta, con tutti quelli da fare e nessun altro:\n" + "\n".join(f"- pc_foglio con {json.dumps(a, ensure_ascii=False)}" for _n, a in pronte) + "\n" if pronte else "")
            + "Se l'utente ha detto un'altra regola che qui non c'è, vale la sua.\n")


def fermo(stato: dict, a: dict, giorno_di) -> str:
    """Sta scrivendo un cambio che non si fa. Una volta per cambio."""
    no = [x for x in stato.get("cambi") or [] if not x["si"]]
    if not no or a.get("che") not in ("scrivi", "compila"):
        return ""
    si = {(x["giorno"].get("d"), x["giorno"].get("m"), liscio(x["nuovo"])) for x in stato["cambi"] if x["si"]}
    righe = a.get("righe") if a.get("che") == "compila" else [{"quale": a.get("quale"), "valore": a.get("valore")}]
    for r in righe if isinstance(righe, list) else []:
        valori = [str(v) for v in r.values() if isinstance(v, (str, int, float))] if isinstance(r, dict) else []
        giorni = [g for v in valori if (g := giorno_di(v))]
        for x in no:
            k = (x["giorno"].get("d"), x["giorno"].get("m"), liscio(x["nuovo"]))
            if k not in si and any(liscio(v) == k[2] for v in valori) and any(g.get("d") == k[0] and g.get("m") in (None, 0, k[1]) for g in giorni) and k not in stato.setdefault("cambi_detti", []):
                stato["cambi_detti"].append(k)
                from .chi_e_dove import _bello
                return (f"NON CAMBIATO ANCORA: {_bello(x['giorno'])}, {x['dove']}, {x['era']} → {x['nuovo']} non si fa. Perché: {x['perche']}. Lascia quella casella com'è e dillo all'utente; gli altri cambi falli. "
                        "Se invece l'utente ha detto chiaramente di farlo lo stesso, ripeti la stessa chiamata.")
    return ""
