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

# «Non ho fatto lo sconto», «non ho fatto modifiche ai prezzi» parlano d'altro: conta «non l'ho fatto» (ricontrollo dell'1/1/2027: 15 risposte giuste su 17 fermate, e il file buono nel cestino)
_NON_FATTO = re.compile(r"\bnon (?:l'?\s?|l[ie] |gliel'?\s?)(?:ho|e stat\w|e' stat\w) (?:fatt|preparat|creat|generat)\w\b|\bnon ho (?:preparato|creato|generato|fatto) (?:il file|l'ordine|il documento|niente|nulla)\b|\bnon (?:va|viene|e' stato|e stato) (?:fatto|preparato|creato)\b|\bl'ho (?:saltat|esclus)\w\b|\b(?:saltat|esclus|lasciat)\w (?:fuori|perche)\b|\bnessun file\b|\bper [^,.:;]{2,40} niente(?= file|,|\.|$| perche| per)|\bquell\w (?:di|per) [^,.:;]{2,40} no(?=[,.]|$)|: esclus\w(?=,| perche|$)|\bnot (?:created|made|prepared)\b|\bskipped\b")
_E_PRONTO = re.compile(r"\b(?:pront[oaie]|ready)\b|: (?:e' |e )?(?:fatt|creat|preparat|salvat)[oaie]\b|\be'? (?:nei|nella|nel|sul|in) |\b(?:lo|la) trovi\b|✅|✓")
_DI_CHE = re.compile(r"\b(?:il|lo|la|i|gli|le|l'|un|una|uno)\s?([^\W\d_]{3,})\s(?:[^\W\d_]{2,12}\s){0,2}\Z")
_IL_FILE = {"file", "documento", "foglio", "ordine", "lettera", "attestato", "preventivo", "messaggio", "modulo", "ricevuta", "fattura", "biglietto", "scheda", "suo"}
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
        a = a if isinstance(a, dict) else {}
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
        sue = {p for p in _parole(f) if sum(p in t for t in tutte) == 1} if len(sono) > 1 else _parole(f)
        if any(sue and sue <= set(re.findall(r"[^\W_]{3,}", r)) and _E_PRONTO.search(r) for r in re.split(r"\n|;|(?<=[a-z)]\.) ", liscio(risposta[:30_000].replace("*", "")))):
            continue   # in un'altra riga dice che e' pronto: quello non fatto e' un altro
        sue = sue   # «Ordine - Apicoltura Moro - gennaio»: la dice «apicoltura», le altre le hanno anche gli altri file
        for riga in re.split(r"\n|(?<=[a-zà-ù)]\.) |;", risposta[:30_000]):
            piano = liscio(riga.replace("*", ""))
            testa, due, _resto = piano.partition(":")
            for pezzo in [piano] if due and len(testa) < 90 and sue <= set(re.findall(r"[^\W_]{3,}", testa)) else re.split(r",(?! (?:quindi|percio|cosi|dunque|per cui)\b)", piano):   # «Apicoltura Moro: sotto al minimo, non l'ho fatto», e se no il nome e il «non l'ho fatto» stanno insieme
                m = _NON_FATTO.search(pezzo) if sue and len(riga) < 600 and sue <= set(re.findall(r"[^\W_]{3,}", pezzo)) and not _E_PRONTO.search(pezzo) else None
                che = _DI_CHE.search(pezzo[:m.start()]) if m else None
                if m and (not che or che[1] in _IL_FILE | _parole(f)):   # «il PDF non l'ho fatto»: manca quello, non il file
                    fuori.append(f)
                    break
            if f in fuori:
                break
    return fuori


def lasciati(stato: dict) -> tuple[list[str], str, str]:
    """(i file rimasti indietro, dove sono, dove vanno)."""
    sono = {f: d for f, d in _dove_sono(stato).items() if d}
    spostati = {d for f, d in sono.items() if any(n == "pc_file_cambia" and "postat" in str(e)[:60] and f in str(e).lower() for n, _a, e in (x[:3] for x in stato.get("fatti_pc") or () if len(x) >= 3))}
    if len(spostati) != 1 or _solo(meta := next(iter(spostati))).lower() not in str(estranei.intera(stato) or "").lower():
        return [], "", ""
    if re.search(r"\b(?:lasci|rest|rimang|rimarr|tien)\w*\b", liscio(str(estranei.intera(stato) or ""))) or any(n == "pc_file_cambia" and re.search(r"\A\W*(?:[^\n:]{1,40}: )?(?:Rinominat|Copiat)|\be altr[ie] \d", str(e)[:6000]) for n, _a, e in (x[:3] for x in stato.get("fatti_pc") or () if len(x) >= 3)):
        return [], "", ""   # uno l'ha lasciato apposta, o non si sa piu' come si chiamano e dove sono tutti (ricontrollo dell'1/1/2027)
    gia = [f for f, d in sono.items() if d == meta]
    # una serie: almeno tre dello stesso tipo, e tutti hanno le stesse parole in comune («Ordine - … - gennaio»)
    tutti = [f for f in sono if gia and f.rsplit(".", 1)[-1] == gia[0].rsplit(".", 1)[-1]]
    restano = [f for f in tutti if sono[f] != meta] if len(tutti) > 2 and set.intersection(*map(_parole, tutti)) else []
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
                + json.dumps({"azione": "sposta", "file": [f"{ecco[1]}/{f}" for f in ecco[0][:40]], "in": ecco[2]}, ensure_ascii=False) + ". Se invece l'utente li voleva dove sono, lasciali li' e diglielo")
    return ""
