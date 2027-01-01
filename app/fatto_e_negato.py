"""«Apicoltura: sotto al minimo, non l'ho fatto», e sul Desktop il file c'era (1/1/2027).

Provando Jack con un'AI vera: quattro file, uno per produttore. Uno non andava fatto, lei l'ha capito dopo averlo creato, e nella risposta ha detto di non averlo fatto; altri due li ha lasciati nei Documenti, e ha detto che erano tutti nella cartella chiesta. Chi manda la cartella ai
fornitori manda anche quello sbagliato, e due non partono.
- negati():   i file creati in questa richiesta che la risposta dice di non aver fatto;
- lasciati(): di una serie di file creati adesso, quelli spostati stanno in una cartella e questi no;
- manca():    che cosa fare, una volta sola per ciascuna delle due cose.
Solo regole, sta sul server."""
from __future__ import annotations

import json
import re

from . import estranei
from .quale_riga import liscio

_NON_FATTO = re.compile(r"\b(?:non l'?\s?ho (?:fatto|preparat\w|creat\w|generat\w)|non (?:ho )?(?:fatto|preparat\w|creat\w|generat\w)|non (?:va|viene|e'|e) (?:fatto|preparato|creato)|(?:l'ho )?(?:saltat|esclus|lasciat)\w (?:fuori|perche)|not (?:created|made|prepared)|skipped)\b")
_E_GIA = re.compile(r"\A(?:[^\n:]{1,40}: )?(?:Spostat\w in |Nel cestino)([^:\n]{0,300}?)(?:: \d{1,5}\b|, controllato|:)")
_FILE = re.compile(r"«([^«»\n]{1,200}\.[A-Za-z0-9]{2,5})»")
_SALVATO = re.compile(r"(?:salvato anche sul computer|salvato sul computer)[^«\n]{0,20}«([^»\n]{1,200})» in ([^,\n]{1,200})")


def _solo(x) -> str:
    return re.split(r"[\\/]", str(x or "").strip().rstrip("\\/"))[-1]


def _dove_sono(stato: dict) -> dict[str, str]:
    """{file creato adesso: la cartella dove sta; "" = nel cestino}."""
    sono: dict[str, str] = {}
    for nome, argomenti, esito in (f[:3] for f in stato.get("fatti_pc") or () if len(f) >= 3):
        esito = str(esito or "")
        for m in _SALVATO.finditer(esito[:4000]):
            sono[m[1].lower()] = m[2].strip()
        if nome != "pc_file_cambia" or not (m := _E_GIA.match(esito)):
            continue
        try:
            a = json.loads(argomenti) if isinstance(argomenti, str) else dict(argomenti or {})
        except ValueError:
            a = {}
        suoi = a.get("file")
        for f in {_solo(x).lower() for x in (suoi if isinstance(suoi, list) else [suoi])} | {_solo(x).lower() for x in _FILE.findall(esito[:6000])}:
            if f in sono:
                sono[f] = "" if "Nel cestino" in esito[:60] else m[1].strip()
    return sono


def _parole(nome: str) -> set[str]:
    return {p for p in re.findall(r"[^\W_]{3,}", liscio(nome.rsplit(".", 1)[0]))}


def negati(stato: dict, risposta) -> list[str]:
    sono = {f: d for f, d in _dove_sono(stato).items() if d}
    if not sono or not isinstance(risposta, str):
        return []
    tutte = [_parole(f) for f in sono]
    fuori = []
    for f in sono:
        sue = {p for p in _parole(f) if sum(p in t for t in tutte) == 1} if len(sono) > 1 else _parole(f)   # «Ordine - Apicoltura Moro - gennaio»: la dice «apicoltura», le altre le hanno anche gli altri file
        for riga in re.split(r"\n|(?<=[a-zà-ù)]\.) ", risposta[:30_000]):
            piano = liscio(riga.replace("*", ""))
            if sue and len(riga) < 600 and sue <= set(re.findall(r"[^\W_]{3,}", piano)) and _NON_FATTO.search(piano):
                fuori.append(f)
                break
    return fuori


def lasciati(stato: dict) -> tuple[list[str], str, str]:
    """(i file rimasti indietro, dove sono, dove vanno)."""
    sono = {f: d for f, d in _dove_sono(stato).items() if d}
    spostati = {d for f, d in sono.items() if any(n == "pc_file_cambia" and "postat" in str(e)[:60] and f in str(e).lower() for n, _a, e in (x[:3] for x in stato.get("fatti_pc") or () if len(x) >= 3))}
    if len(spostati) != 1 or _solo(meta := next(iter(spostati))).lower() not in str(estranei.intera(stato) or "").lower():
        return [], "", ""
    gia = [f for f, d in sono.items() if d == meta]
    come = [_parole(f) for f in gia]
    restano = [f for f, d in sono.items() if d != meta and any(f.rsplit(".", 1)[-1] == g.rsplit(".", 1)[-1] and _parole(f) & p for g, p in zip(gia, come))]
    return restano, sono[restano[0]] if restano else "", meta


def manca(stato: dict, risposta) -> str:
    if not stato.get("fatto_e_negato") and (no := negati(stato, risposta)):
        stato["fatto_e_negato"] = True
        dove = _dove_sono(stato)
        return ("hai creato " + ", ".join(f"«{f}» (e' in {dove[f]})" for f in no[:6]) + " e nella risposta dici di non averlo fatto. Se non andava fatto, mettilo nel cestino adesso: pc_file_cambia "
                + json.dumps({"azione": "cestina", "file": [f"{dove[f]}/{f}" for f in no[:6]]}, ensure_ascii=False) + ". Se invece va bene, lascialo e correggi la risposta")
    if not stato.get("rimasti_indietro") and (ecco := lasciati(stato))[0]:
        stato["rimasti_indietro"] = True
        return (f"{', '.join(f'«{f}»' for f in ecco[0][:12])} {'e rimasto' if len(ecco[0]) == 1 else 'sono rimasti'} in {ecco[1]}, e gli altri li hai messi in {ecco[2]}. Mettili li' anche loro: pc_file_cambia "
                + json.dumps({"azione": "sposta", "file": [f"{ecco[1]}/{f}" for f in ecco[0][:40]], "in": ecco[2]}, ensure_ascii=False))
    return ""
