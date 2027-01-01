"""«Fammi un Word con scritto: …», «metti in PDF questo testo: …», «un Excel con: Ada 20, Leo 30»: il file con dentro proprio quelle parole, senza AI (1/1/2027).

Un'AI, davanti a un testo gia' pronto, lo ritocca: cambia una parola, aggiunge «Cordiali saluti». Qui non cambia niente. Se chiede anche di correggere, riassumere o scrivere qualcosa di nuovo, risponde l'AI."""
from __future__ import annotations

import re

from . import da_stampare as S, documenti

_TIPO = r"(?P<tipo>word|docx|pdf|excel|xlsx|csv|(?:di )?testo|txt)"
_VERBO = rf"(?:{S._FAI}|metti(?:mi|lo|la)?|salva(?:mi)?|trasforma|converti|esporta|scrivi(?:mi)?)"
# Una parola cosi' nella richiesta, prima dei due punti: il testo va toccato, o il file e' un altro.
_TOCCA = re.compile(r"\b(?:corregg\w+|corrett\w+|riassum\w+|tradu\w+|miglior\w+|riscriv\w+|formal\w+|sistem\w+|accorci\w+|ampli\w+|complet\w+|impagin\w+|elegant\w+|bell[oa]|logo|foto\w*|immagin\w+|color\w+|intestat\w+|firm\w+|allegat\w+|formul\w+|total[ei]|somm\w+|grafic\w+|"
                    r"cartella|desktop|scrivania|documenti|drive|mail|whatsapp|invia\w*|manda\w*|modell\w+|esempi\w*|simil\w+|tipo|come)\b")
_NON_TESTO = re.compile(r"(?i)^(?:una? |il |la |le |i |gli |tutt\w+ |l['’])?(?:lettera|letter\w+ di|riassunto|tema|relazione|ricerca|elenco (?:di|dei|delle|degli)|lista (?:di|dei|delle|degli)|curriculum|contratto|preventivo|fattura|ricett\w+|stori\w+|poesia|\d{1,3} \w+ (?:di|su|per)|qualcosa|idee|consigli)\b")


def _voci(x: str) -> list[str]:
    return [v for v in (re.sub(r"^(?:[-•*]|\d{1,2}[.)])\s{1,3}", "", p.strip()).strip(" .") for p in (re.split(r"[;\n]", x) if re.search(r"[;\n]", x) else re.split(r",\s|,(?=\D)", x))) if v]


def chiesto(testo) -> dict | None:
    if not isinstance(testo, str) or not 15 <= len(testo) <= 12000 or "/media/" in testo or "```" in testo:
        return None
    grezzo = testo.strip()
    # colonne: «un Excel con le colonne nome, cognome, telefono», «un file Excel vuoto con nome, cognome, telefono»
    if "\n" not in grezzo and len(grezzo) < 400:
        q = S._piano(grezzo).strip(" .!?")
        if (m := re.fullmatch(rf"{_VERBO} (?:un |una |in )?(?:file |foglio |tabella )?(?:di |in )?(?:excel|xlsx|csv)(?: vuot[oa])? con (?:(?:queste |le |solo le )?colonne:? |(?=.{{3,300}} vuot[oa]$))(.{{3,300}})", q)) and not _TOCCA.search(q.split(" con ")[0]):
            dopo = re.search(r"(?i)\bcon (?:(?:queste |le |solo le )?colonne:? )?(.{3,300})$", grezzo.rstrip(" .!?"))
            nomi = [x.strip(" .:«»\"") for x in re.split(r",\s?|\se\s", re.sub(r"(?i),? vuot[oa]$", "", dopo[1]))] if dopo else []
            if 2 <= len(nomi) <= 20 and all(0 < len(n) <= 30 and len(n.split()) <= 3 and not re.search(r"\d", n) for n in nomi) and not re.search(r"\b(?:giorn\w+ della settimana|mesi|date|formul\w+|total\w+|somm\w+)\b", m[1]):
                return {"tipo": "dettato", "formato": "csv" if "csv" in q else "excel", "righe": [[n[:1].upper() + n[1:] for n in nomi]], "vuoto": True}
    if ":" not in grezzo[:160]:
        return None
    prima, dopo = grezzo.split(":", 1)
    t, dopo = S._piano(prima).strip(), dopo.strip().strip("«»\"“”").strip()
    if len(prima) > 110 or not dopo or _TOCCA.search(t) or _NON_TESTO.search(dopo) or dopo.endswith("?") and len(dopo) < 60:
        return None
    lista = r"(?: con)?(?: (?:la |una |questa |l |un |il |questo )?(?:lista|elenco))"
    m = (re.fullmatch(rf"{_VERBO} (?:(?:un|una|in|in un|il|su un) )?(?:nuovo )?(?:(?:file|documento|foglio) )?(?:in |di |formato )?{_TIPO}(?P<che>(?: con)?(?: (?:su|dentro))?(?: scritt[oa])?(?: (?:questo|il|il seguente|questa) (?:testo|scritta|contenuto|frase))?|{lista})", t)
         or re.fullmatch(rf"(?:metti|trasforma|salva|converti|esporta|scrivi)(?:mi)? (?:questo |il seguente )?(?P<che>testo|messaggio|elenco|lista)(?: seguente)? in (?:un )?(?:file )?(?:di )?{_TIPO}", t)
         or re.fullmatch(rf"(?:metti|trasforma|salva|converti|esporta|scrivi)(?:mi)? in (?:un )?(?:file )?(?:di )?{_TIPO} (?:questo |questa |il seguente |la seguente )?(?P<che>testo|messaggio|elenco|lista)", t))
    if not m:
        return None
    formato = {"word": "word", "docx": "word", "pdf": "pdf", "excel": "excel", "xlsx": "excel", "csv": "csv"}.get(m["tipo"], "testo")
    elenco = bool(re.search(r"\b(?:lista|elenco)\b", m["che"]))
    if formato in ("excel", "csv"):
        righe_testo = [r.strip() for r in re.split(r"\n", dopo) if r.strip()]
        sep = next((s for s in (";", "\t", "|") if all(r.count(s) == righe_testo[0].count(s) > 0 for r in righe_testo)), "," if len(righe_testo) > 1 and all(r.count(",") == righe_testo[0].count(",") > 0 for r in righe_testo) else "")
        if len(righe_testo) > 1 and sep:   # gia' una tabella
            righe = [[c.strip() for c in r.strip("|").split(sep)] for r in righe_testo]
            return {"tipo": "dettato", "formato": formato, "righe": righe} if len(righe) <= 500 else None
        voci = _voci(dopo)
        coppie = [re.fullmatch(r"(?:e )?([^\d:=]{1,60}?) ?[:=]? ?(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,12}(?:,\d{1,4})?) ?(€|euro)?", v) for v in voci]
        if not 2 <= len(voci) <= 500:
            return None
        if all(coppie):
            soldi = all(c[3] for c in coppie)
            if not soldi and any(c[3] for c in coppie):
                return None
            return {"tipo": "dettato", "formato": formato, "righe": [["Nome", "Importo (€)" if soldi else "Valore"]] + [[c[1].strip(), c[2]] for c in coppie]}
        return {"tipo": "dettato", "formato": formato, "righe": [["Voce"]] + [[v] for v in voci]} if elenco and not any(re.search(r"\d", v) for v in voci) else None
    if elenco:
        voci = _voci(dopo)
        if not 2 <= len(voci) <= 300 or any(len(v) > 200 for v in voci):
            return None
        return {"tipo": "dettato", "formato": formato, "testo": "\n".join(f"- {v}" for v in voci)}
    # «un Word con: introduzione, tre capitoli e conclusione» descrive il contenuto: serve «scritto», o un testo chiamato per nome, o una frase vera.
    if not re.search(r"\b(?:scritt[oa]|testo|scritta|contenuto|frase|messaggio)\b", m["che"]) and not m["tipo"].endswith("testo") and not re.search(r"[.!?]\s+\S|\n", dopo):
        return None
    return {"tipo": "dettato", "formato": formato, "testo": dopo}


def fatto(c: dict) -> tuple[list[tuple[str, str, bytes]], str]:
    f = c["formato"]
    nome = {"word": "Documento.docx", "pdf": "Documento.pdf", "testo": "Testo.txt", "excel": "Foglio.xlsx", "csv": "Foglio.csv"}[f]
    che = {"word": "il documento Word", "pdf": "il PDF", "testo": "il file di testo", "excel": "il foglio Excel", "csv": "il file CSV"}[f]
    if "righe" in c:
        if f == "csv":
            dati = ("\ufeff" + "\r\n".join(";".join(f'"{x.replace(chr(34), chr(34) * 2)}"' if re.search(r'[;"\n]', x) else x for x in r) for r in c["righe"]) + "\r\n").encode("utf-8")
            tipo = documenti.TIPI["csv"][0]
        else:
            tipo, dati, _d = documenti.crea("excel", "", fogli=[{"nome": "Foglio 1", "righe": c["righe"] + ([[""] * len(c["righe"][0])] if c.get("vuoto") else [])}])
        n = len(c["righe"]) - 1
        return [(nome, tipo, dati)], f"Ecco {che}, " + (f"con le colonne {', '.join(c['righe'][0])}: è vuoto, da riempire." if c.get("vuoto") else f"con {n} rig{'a' if n == 1 else 'he'} copiate come le hai scritte.")
    if f == "testo":
        return [(nome, "text/plain", ("\ufeff" + c["testo"].replace("\r\n", "\n").replace("\n", "\r\n") + "\r\n").encode("utf-8"))], "Ecco il file di testo, con le tue parole così come le hai scritte."
    tipo, dati, _d = documenti.crea(f, "", sezioni=[{"titolo": "", "testo": c["testo"]}])
    return [(nome, tipo, dati)], f"Ecco {che}, con le tue parole così come le hai scritte."
