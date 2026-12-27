"""«Greta Sorrentino 2A.docx», e sul computer quel file non c'e': dopo una rinomina o uno spostamento la risposta dice i nomi veri (26/12/2026).

Un'AI aveva cambiato nome a nove temi dopo tanti giri a vuoto, e in fondo ha fatto l'elenco coi nomi che aveva in mente lei: uno era stato rifiutato, gli altri nel frattempo erano cambiati.
- segna():    dopo una rinomina o uno spostamento riuscito, come si chiamano adesso i file e come si chiamavano prima; visti(): i nomi letti negli elenchi, e i file appena fatti;
- corretta(): nella risposta il nome con le stesse parole in un altro ordine diventa quello vero, e accanto al nome vecchio («tema.docx → …») ci va il suo;
- nota():     se ne restano di sbagliati, la risposta torna indietro una volta coi nomi veri;
- verita():   e se restano ancora, i nomi veri si aggiungono in fondo.
Un nome e' sbagliato solo se somiglia a uno di quelli appena cambiati, o sta accanto al nome vecchio di uno di quelli: di un file che non c'entra non si dice niente. Sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_I = re.IGNORECASE
_FINE = re.compile(r"\.(?:docx?|pdf|xls[xm]?|pptx?|od[tsp]|rtf|txt|csv|jpe?g|png|gif|heic|webp|tiff?|bmp|mp[34]|m4a|wav|mov|avi|zip|html?|md|eml|epub|psd|svg)(?![\w])", _I)
# dove comincia un nome: dopo le virgolette, il grassetto, la freccia, il puntino di un elenco, la barra di un percorso
_COMINCIA = re.compile(r"(?m)^[ \t]{0,8}(?:[-•–]|\d{1,3}[.)])\s|[«»\"“”„`*|<>→\n\\/]|[:;]\s|\s(?:->|=>|[–—-])\s|\(")
_COPPIA = re.compile(r"«([^»\n]{1,200})» → «([^»\n]{1,200})»")
# fra il nome vecchio e quello nuovo: «→», «e' diventato», «adesso si chiama», la barra di una tabella
_DIVENTA = re.compile(r"[\s«»\"“”„`*)]{0,12}(?:(?:→|->|=>|\||[–—:-])[\s«»\"“”„`*(]{0,12}|(?:è|e['’]|sono|diventat\w|diventa|rinominat\w|ora|adesso|si chiama|col nome|in|now|is|became|renamed|to|called|named|heißt|jetzt|zu)[\s«»\"“”„`*(]{1,12}){1,6}", _I)
# una proposta, una domanda, un nome detto per spiegare: non e' un file che dice di aver fatto
_NON_LO_DICE_FATTO = re.compile(r"\?|\b(?:vuoi|vorresti|preferisci|potrei|potremmo|posso|puoi|potresti|dovrei|dovrebbe|sarebbe|se lo|se la|chiamarl\w|lo chiam\w|la chiam\w|li chiam\w|non (?:c['’]è|c['’]e|ci sono|esist\w{1,4}|si chiam\w{1,3}|l['’]ho|li ho|ho)|invece (?:di|che)|al posto di|anzich|"
                                r"creat[oaie]|ho (?:fatto|scritto) (?:un|il|la|anche)|created|erstellt|créé|creado|criado|would|could|should|shall|do you want|instead of|does not exist|doesn['’]t exist|there is no|möchtest|soll ich|könnte|gibt es nicht|voudrais|pourrais|n['’]existe pas|quieres|podría|no existe|queres|poderia|não existe)\b", _I)
_MASSIMO = 400


def _parole(nome: str) -> set[str]:
    """«Greta_Sorrentino 2A.docx» = «Sorrentino Greta 2A.docx»."""
    return set(re.findall(r"[^\W_]+", liscio(_FINE.sub(" ", nome)).replace("'", "")))


def _tipo(nome: str) -> str:
    return nome.rpartition(".")[2].lower()


def segna(stato: dict, azione: str, esito) -> None:
    """Come si chiamano adesso i file rinominati o spostati. Dopo «annulla» si ricomincia."""
    if not isinstance(esito, dict):
        return
    if azione == "annulla":
        stato.pop("nomi_veri", None)
        return
    if azione not in ("rinomina", "sposta"):   # una copia, un file nuovo: c'e', anche se somiglia a uno rinominato
        visti(stato, {"testo": "\n".join(map(str, (esito.get("testo") or "", esito.get("dove") or "", *(esito["file"] if isinstance(esito.get("file"), list) else ()))))})
        return
    if not int(esito.get("quanti") or 0):
        return
    nuovi = [str(x) for x in esito.get("file") or []][:_MASSIMO]
    coppie = _COPPIA.findall(str(esito.get("testo") or "")[:20_000]) if azione == "rinomina" else [(str(p), n) for p, n in zip(esito.get("erano") or [], nuovi)]
    veri, cambia = stato.setdefault("nomi_veri", {"da": {}, "ora": {}}), {p.lower(): n for p, n in coppie}
    veri["da"] = {k: cambia.get(n.lower(), n) for k, n in veri["da"].items()} | cambia   # rinominato due volte: vale l'ultimo
    veri["ora"] = {k: n for k, n in veri["ora"].items() if k not in cambia} | {n.lower(): n for n in (*cambia.values(), *nuovi)}


def visti(stato: dict, esito) -> None:
    """I nomi letti in un elenco: quei file ci sono, anche se nessuno li ha rinominati."""
    if isinstance(esito, dict) and isinstance(esito.get("testo"), str):
        stato["elenchi_letti"] = (stato.get("elenchi_letti", "") + "\n" + esito["testo"][:20_000].lower())[-60_000:]


def _trovati(stato: dict, risposta: str, chiesto="") -> list[dict]:
    """I nomi di file sbagliati della risposta: {"da", "a": dove, "nome", "vero": quello giusto o "", "simili": quelli a cui somiglia}."""
    veri = stato.get("nomi_veri") or {}
    if not veri.get("ora") or not isinstance(risposta, str) or len(risposta) > 30_000:
        return []
    ora, prima, fuori = veri["ora"], veri["da"], []
    parole, stesse = {n: _parole(n) for n in ora.values()}, {}
    for n, p in parole.items():
        stesse.setdefault((frozenset(p), _tipo(n)), []).append(n)
    altri = "\n".join((stato.get("elenchi_letti", ""), str(chiesto or "").lower()[:20_000], *(str(x).lower() for x in (stato.get("documenti_letti") or {})), *(str(x).lower() for x in (stato.get("messi_sul_pc") or {}))))
    ultimo = None   # il nome vecchio appena detto: (dove finisce, qual e')
    for m in list(_FINE.finditer(risposta))[:200]:
        da = max(0, m.start() - 110, ultimo[0] if ultimo else 0)
        pezzo = risposta[da:m.end()]
        inizio = da + max((x.end() for x in _COMINCIA.finditer(pezzo) if x.end() <= m.start() - da), default=0)
        nome = risposta[inizio:m.end()]
        basso, intero = nome.lower(), inizio > 0 and risposta[inizio - 1] in "«\"“„`*"   # fra virgolette, o in grassetto: il nome e' tutto quello
        noto = max((k for k in (*prima, *ora) if basso.endswith(k) and (len(k) == len(nome) or not intero and not nome[-len(k) - 1].isalnum())), key=len, default="")
        code = [noto] if noto else [nome] if intero else [nome[x.start():] for x in re.finditer(r"\S+", nome)][-14:]   # senza virgolette davanti c'e' anche il resto della frase
        dopo, ultimo = ultimo, (m.end(), noto) if noto in prima else None
        if dopo and not (noto in prima and noto not in ora) and prima[dopo[1]].lower() != dopo[1] and _tipo(prima[dopo[1]]) == _tipo(nome):
            coda = next((x for x in reversed(code) if _DIVENTA.fullmatch(risposta[dopo[0]:m.end() - len(x)])), "")
            if coda:   # «compito italiano.docx → Sorrentino Greta 2A.docx», e quello e' diventato «… bis»
                suo, ultimo = prima[dopo[1]], None
                if coda.lower() != suo.lower():
                    fuori.append({"da": m.end() - len(coda), "a": m.end(), "nome": risposta[m.end() - len(coda):m.end()], "vero": suo, "simili": [suo], "accanto": True})
                continue
        if noto or not nome.strip() or "…" in nome or ".." in nome or re.search(r"[\[\]{}]", nome) or any(x.lower() in altri for x in code[:-1] or code):
            continue
        for coda in code:
            if uguali := stesse.get((frozenset(_parole(coda)), _tipo(coda))):
                fuori.append({"da": m.end() - len(coda), "a": m.end(), "nome": coda, "vero": uguali[0] if len(uguali) == 1 else "", "simili": uguali})
                break
        else:
            sue = _parole(nome)
            if simili := [n for n, p in parole.items() if len(p & sue) > 1 and len(p & sue) * 2 > len(p | sue) and _tipo(n) == _tipo(nome)]:
                fuori.append({"da": m.end() - len(nome.lstrip()), "a": m.end(), "nome": nome.strip(), "vero": "", "simili": simili})
    detti = [x for x in fuori if not _NON_LO_DICE_FATTO.search(_la_frase(risposta, x))]
    volte = [x["nome"].lower() for x in detti if not x.get("accanto")]
    for uno in {n for n in volte if volte.count(n) > 1}:   # lo stesso nome sbagliato due volte, senza dire di quale file: se ce ne sono due simili, qual e' l'uno e qual e' l'altro non si sa
        sue = _parole(uno)
        if len(simili := [n for n, p in parole.items() if sue <= p and _tipo(n) == _tipo(uno)]) > 1:
            for x in detti:
                if x["nome"].lower() == uno and not x.get("accanto"):
                    x["vero"], x["simili"] = "", simili
    return detti


def _la_frase(risposta: str, x: dict) -> str:
    """La frase in cui sta quel nome, senza il nome: «Di «uno.docx» non so il cognome: lo chiamo cosi'?»."""
    da, a = max(0, x["da"] - 200), min(len(risposta), x["a"] + 200)
    inizio = max(risposta.rfind("\n", da, x["da"]), risposta.rfind(". ", da, x["da"]), da)
    fine = min((p for p in (risposta.find("\n", x["a"], a), risposta.find(". ", x["a"], a)) if p >= 0), default=a)
    return risposta[inizio:x["da"]] + " " + risposta[x["a"]:fine]


def corretta(stato: dict, risposta: str, chiesto="") -> str:
    """I nomi sbagliati di cui si sa qual e' quello vero, a posto."""
    if not isinstance(risposta, str) or not stato.get("nomi_veri"):
        return risposta
    for x in reversed(_trovati(stato, risposta, chiesto)):
        if x["vero"]:
            risposta = risposta[:x["da"]] + x["vero"] + risposta[x["a"]:]
    return risposta


def _simili(stato: dict, risposta: str, chiesto) -> tuple[list[str], list[str]]:
    """(quelli che non esistono, i nomi veri a cui somigliano)."""
    male = _trovati(stato, corretta(stato, risposta, chiesto), chiesto)
    return list(dict.fromkeys(x["nome"] for x in male)), list(dict.fromkeys(n for x in male for n in x["simili"]))


def nota(stato: dict, risposta: str, chiesto="") -> str:
    """Per Jack, una volta."""
    male, veri = _simili(stato, risposta, chiesto)
    if not male:
        return ""
    return (f"nella risposta c'e' {', '.join(f'«{x}»' for x in male[:6])}, ma sul computer un file con quel nome non c'e'. I nomi veri di adesso sono: "
            + ", ".join(f"«{x}»" for x in veri[:20]) + ". Riscrivi la risposta con questi, uguali.")


def verita(stato: dict, risposta: str, chiesto="") -> str:
    """Per l'utente, in fondo. Non e' un «Attenzione»: il lavoro e' fatto, sono i nomi qui sopra a essere sbagliati."""
    _male, veri = _simili(stato, risposta, chiesto)
    quali = []
    for x in veri:
        if len(", ".join(quali)) + len(x) < 700:
            quali.append(f"«{x}»")
    return f"I nomi giusti, adesso, sono questi: {', '.join(quali)}." if quali else ""
