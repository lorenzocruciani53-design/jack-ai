"""«Quante righe ERROR ci sono in server.log?», «quanti ordini annullati?»: le righe le conta un programma, non un'AI a occhio (26/12/2026).

Dal banco di stanotte: un registro di 40 righe, 5 errori di quell'utente, e la risposta era «3 errori», con tanto di orari. In Jack Code nemmeno le somme delle tabelle le faceva il codice: «l'incasso totale è 2.729,90» era
stato sommato a pezzi, a mente.
- nota():       quante righe di quel testo hanno le parole dette dall'utente, da sole e tutte insieme; «quale utente ha avuto più errori?»: quante per ognuno;
- del_codice(): un file letto in Jack Code (leggi_file): i conti di medie.py e di questo, da mettere sotto al testo.
Dice sempre che cosa ha contato, e tace quando la domanda ha una condizione che qui non si capisce («dopo le 10», «senza»). Solo regole, niente AI."""
from __future__ import annotations

import re
from collections import Counter

_I = re.IGNORECASE
_QUANTE = re.compile(r"\bquant[ei]\b|\bnumero di\b|\bconta(?:mi|re|l[ei]|mel[ei])?\b|\bhow many\b|\bcount\b|\bnumber of\b|\bwie ?viele\b|\banzahl\b|\bcombien\b|\bcu[aá]nt[oa]s\b|\bquant[oa]s\b", _I)
_CLASSIFICA = re.compile(r"\b(?:qual[ei]?|chi|che|which|who|what|welche[rs]?|wer|quel(?:le)?|qui|cu[aá]l|qui[eé]n|quem)\b[^?\n]{0,90}\b(?:più|piu|meno|maggior\w{0,4}|most|least|fewest|meisten|wenigsten|plus|moins|más|menos|mais)\b", _I)
_PER_OGNUNO = re.compile(r"\b(?:per|di|for|pro|par|por) (?:ogni|ciascun\w?|ognun\w|each|every|jede[nrsm]?|chaque|cada)\b", _I)
# Una condizione che non e' una parola scritta nel file: meglio niente che il conto di un'altra cosa.
_CONDIZIONE = re.compile(r"\b(?:non|senza|tranne|esclus\w|eccetto|dopo|prima|oltre|almeno|meno di|più di|tra (?:le|il|i|l['’])|fra (?:le|il|i|l['’])|fino a|entro|consecutiv\w|divers[ei]|distint[ei]|unic[ihe]{1,2}|doppi\w{0,3}|"
                         r"without|except|after|before|between|at least|more than|less than|not|until|distinct|different|unique|ohne|nach|vor|zwischen|mindestens|nicht|sans|après|avant|entre|sin|después|antes|sem|depois)\b", _I)
_COMUNI = frozenset("""quante quanti quanto quanta righe riga file files sono stati state ci nel nella nei nelle del della dei delle degli dello dell nell il lo la le gli un una uno in di da con per tra fra che chi e ed o ha hanno avuto avuti
    avute c'è c'e quale quali volte volta compare compaiono totale tutto tutti tutte più piu meno conta contami numero dimmi mi puoi fatto fatti fatte questo questa questi queste
    how many lines line are is there the of in with for and or has have had a an to which who what most least number count times
    wie viele zeilen zeile gibt es der die das und mit von im hat combien de lignes ligne dans le les du des et avec a eu y il cuántas cuantos cuántos lineas líneas hay en el los las del con y quantas quantos linhas linha há no na os as""".split())
_LIVELLI = {"errori": "ERROR", "errore": "ERROR", "errors": "ERROR", "error": "ERROR", "fehler": "ERROR", "erreurs": "ERROR", "errores": "ERROR", "erros": "ERROR", "avvisi": "WARN", "avvertimenti": "WARN", "warning": "WARN", "warnings": "WARN",
            "warnungen": "WARN", "avertissements": "WARN", "advertencias": "WARN", "avisos": "WARN"}
_CHIAVE = re.compile(r"(?<![\w=])([^\W\d_][\w-]{1,30})=(\"[^\"\n]{1,80}\"|[^\s,;]{1,80})")
_RIGHE = 200_000


def _parole(nome: str, chiesto: str) -> list[str]:
    """Le parole della domanda che potrebbero stare nel file, senza il nome del file e senza quelle di tutti i giorni."""
    corto = re.split(r"[/\\]", str(nome or ""))[-1]
    senza = re.sub(re.escape(corto), " ", chiesto, flags=_I) if corto else chiesto
    fuori = []
    for p in re.findall(r"[^\W_][\w@.'’-]{1,40}", senza):
        p = p.strip(".'’-")
        p = p[2:] if re.match(r"(?i)[ldsnc]['’]", p) else p.split("'")[-1].split("’")[-1]
        if len(p) > 1 and p.lower() not in _COMUNI and not re.fullmatch(r"[\w-]+\.\w{2,4}", p) and p not in fuori:
            fuori.append(p)
    return fuori[:25]


def _radice(p: str) -> str:
    """«annullati» e «annullato», «utenti» e «utente»: la stessa parola."""
    p = p.lower()
    return p[:-1] if len(p) >= 5 and p[-1] in "aeiosn" else p


def _cerca(p: str) -> re.Pattern:
    return re.compile(rf"(?<!\w){re.escape(p)}(?!\w)", 0 if len(p) > 2 and p.isupper() else _I)


def _mai_scritto(righe: list[str], per: str, chiesto: str) -> str:
    """«Quanti errori ha avuto l'utente anna?», e di anna non c'e' niente: va detto, se no il numero di tutti gli errori passa per il suo."""
    nome = re.search(rf"\b{re.escape(per)}\w?\s{{1,3}}[«\"“']?([^\W\d_][\w.-]{{1,40}})", chiesto, _I) if per else None
    nome = nome or re.search(r"(?<=[a-zà-ÿ'’] )[«\"“]?([A-ZÀ-Ý][a-zà-ÿ]{2,30})\b", chiesto)
    if not nome or nome[1].lower() in _COMUNI or any(_cerca(nome[1]).search(r) for r in righe):
        return ""
    return f"righe con «{nome[1]}»: 0, nel file non c'e'"


def _di_testo(righe: list[str], parole: list[str], chiesto: str) -> list[str]:
    """Le righe di un registro o di un elenco."""
    dove: dict[str, set[int]] = {}
    chiavi = Counter(k.lower() for r in righe[:4000] for k in {m[1] for m in _CHIAVE.finditer(r)})
    abituali = {k for k, n in chiavi.items() if n >= 0.6 * min(len(righe), 4000)}
    per = next((k for p in parole for k in abituali if _radice(p) == _radice(k)), "")
    for p in parole:
        if per and _radice(p) == _radice(per) or p.lower() in abituali:
            continue
        cercata, quali = p, set()
        if (livello := _LIVELLI.get(p.lower())) and not p.isupper():
            cercata = next((x for x in (livello, livello + "ING") if any(_cerca(x).search(r) for r in righe)), p)
        modo = _cerca(cercata)
        quali = {i for i, r in enumerate(righe) if modo.search(r)}
        if 0 < len(quali) < len(righe) and cercata not in dove:
            dove[cercata] = quali
        if len(dove) == 4:
            break
    manca = _mai_scritto(righe, per, chiesto)
    if not dove:
        return [manca] if manca else []
    insieme = set.intersection(*dove.values())
    fuori = [f"righe con «{p}»: {len(q)}" for p, q in dove.items()] + ([manca] if manca else [])
    if len(dove) > 1:
        fuori.append(f"righe con {' e '.join(f'«{p}»' for p in dove)} insieme: {len(insieme)}")
    if per and (_CLASSIFICA.search(chiesto) or _PER_OGNUNO.search(chiesto)):
        quante = Counter(m[2].strip('"') for i in sorted(insieme) for m in _CHIAVE.finditer(righe[i]) if m[1].lower() == per)
        fuori.append(f"righe con {' e '.join(f'«{p}»' for p in dove)}, per «{per}»: " + "; ".join(f"{v} = {n}" for v, n in quante.most_common(20)))
    return fuori


def _pulita(c) -> str:
    return " ".join(str(c or "").split())


def condizioni(nomi: list[str], corpo: list[list[str]], chiesto: str, file: str = "") -> tuple[dict[int, tuple[str, str]], int | None]:
    """({colonna: (parola, com'e' scritta)}, la colonna nominata) di una domanda su una tabella: «quanti ordini annullati a Roma?» -> stato = annullato, citta = Roma; «quale cliente…» -> cliente."""
    if _CONDIZIONE.search(chiesto[:3000]):
        return {}, None
    parole, detta = _parole(file, chiesto[:3000]), f" {' '.join(re.findall(r'[^\W_]+', chiesto[:3000].casefold()))} "
    valori = [{_radice(_pulita(r[j])): _pulita(r[j]) for r in corpo if j < len(r) and _pulita(r[j])} for j in range(len(nomi))]
    per = next((j for p in parole for j, n in enumerate(nomi) if n and _radice(p) == _radice(_pulita(n))), None)
    dove: dict[int, tuple[str, str]] = {}
    for j, v in enumerate(valori):   # «in attesa», «Reggio Emilia»: piu' parole, dette tutte di fila
        for r, com_e in v.items() if len(v) <= 400 else ():
            if j != per and 2 <= len(com_e.split()) <= 5 and f" {' '.join(re.findall(r'[^\W_]+', com_e.casefold()))} " in detta:
                dove.setdefault(j, (r, com_e))
    for p in parole:
        for j, v in enumerate(valori):
            if j != per and j not in dove and len(v) > 1 and _radice(p) in v and not any(p.casefold() in d.casefold().split() for _r, d in dove.values()):
                dove[j] = (_radice(p), v[_radice(p)])
                break
    return dict([*dove.items()][:4]), per


def quelle(corpo: list[list[str]], dove: dict[int, tuple[str, str]]) -> list[int]:
    """Le righe che le rispettano tutte."""
    return [i for i, r in enumerate(corpo) if all(j < len(r) and _radice(_pulita(r[j])) == v for j, (v, _d) in dove.items())]


def di_tabella(nomi: list[str], corpo: list[list[str]], chiesto: str, file: str = "") -> list[str]:
    """Le righe di una tabella: «quanti ordini annullati?», «quale cliente ha più ordini annullati?», «quanti clienti di Roma?»."""
    dove, per = condizioni(nomi, corpo, chiesto, file)
    if not dove or len(corpo) < 3:
        return []
    detta = lambda j: f"{nomi[j] or f'colonna {j + 1}'} = «{dove[j][1][:40]}»"  # noqa: E731
    fuori = [f"righe con {detta(j)}: {len(quelle(corpo, {j: dove[j]}))}" for j in dove]
    sue = quelle(corpo, dove)
    if len(dove) > 1:
        fuori.append(f"righe con {' e '.join(map(detta, dove))}, insieme: {len(sue)}")
    if per is not None and sue:
        quante = Counter(_pulita(corpo[i][per]) for i in sue if per < len(corpo[i]) and _pulita(corpo[i][per]))
        if _CLASSIFICA.search(chiesto) or _PER_OGNUNO.search(chiesto):
            fuori.append(f"di queste, per «{nomi[per]}»: " + "; ".join(f"{v[:40]} = {n}" for v, n in quante.most_common(20)))
        elif 0 < len(quante) < len(sue):   # tre ordini, ma di due clienti
            fuori.append(f"di queste, «{nomi[per]}» diversi: {len(quante)}")
    return fuori


def nota(testo: str, dati: bytes, nome: str, chiesto: str) -> str:
    """Le righe contate, da mettere sotto al testo. "" = non l'ha chiesto, o non si capisce che cosa contare."""
    if not isinstance(testo, str) or not isinstance(chiesto, str) or not (_QUANTE.search(chiesto[:3000]) or _CLASSIFICA.search(chiesto[:3000])) or _CONDIZIONE.search(chiesto[:3000]):
        return ""
    from . import somme
    est = nome.rsplit(".", 1)[-1].lower() if "." in str(nome or "") else ""
    if est in ("pdf", "docx", "doc", "odt", "pptx", "xls"):   # li' una riga del testo non e' una riga del documento
        return ""
    contate = []
    try:
        if est in ("xlsx", "xlsm", "xltx"):
            from . import ufficio
            tavole = [[[_pulita(v) for v in r] for r in righe[:_RIGHE]] for _f, righe in ufficio.fogli_excel(dati)][:3]
        else:
            tavola = somme._da_csv(testo)[0]
            tavole = [tavola] if tavola and somme._e_una_tabella(tavola) else []
        for tavola in tavole:
            if not contate and (testa := somme.testata(tavola)) >= 0:
                contate = di_tabella(tavola[testa], [r for r in tavola[testa + 1:] if any(r) and not any(somme._DI_TOTALE.match(c) for c in r if c)], chiesto, nome)
        if not contate and not tavole:
            righe = [r for r in testo.splitlines() if r.strip()]
            contate = _di_testo(righe, _parole(nome, chiesto[:3000]), chiesto) if 4 <= len(righe) <= _RIGHE else []
    except Exception:  # noqa: BLE001 - un aiuto in piu': il testo del file si legge lo stesso
        return ""
    if not contate:
        return ""
    return ("\n\nRIGHE CONTATE da Jack su tutto il file, esatte (usa questi numeri, non ricontare a occhio; rispondi con una frase normale, solo con quello che ha chiesto):\n" + "\n".join(f"- {c}" for c in contate))[:2500]


_NUMERATO = re.compile(r"[^\n]{1,400} \(\d{1,9} righe; i numeri a sinistra NON fanno parte del file\):\n")
_DATI = ("csv", "tsv", "txt", "log", "md", "dat", "")


def del_codice(letto, percorso: str, chiesto) -> str:
    """Un file letto intero in Jack Code: i conti gia' fatti da mettere sotto. "" = letto solo un pezzo, o niente da contare."""
    from . import medie
    if not isinstance(letto, str) or not isinstance(chiesto, str) or not (m := _NUMERATO.match(letto)) or "\n… (troppo lungo" in letto[-120:]:
        return ""
    if not (medie.servono_i_conti(chiesto) or _QUANTE.search(chiesto[:3000]) or _CLASSIFICA.search(chiesto[:3000])):
        return ""
    testo = "\n".join(re.sub(r"\A {0,5}\d{1,9}\| ?", "", r) for r in letto[m.end():].split("\n"))
    nome = re.split(r"[/\\]", str(percorso or ""))[-1]
    est = nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    return (medie.tutti(testo, testo.encode("utf-8", "replace"), nome, chiesto)[0] if est in _DATI else "") or nota(testo, b"", nome, chiesto)
