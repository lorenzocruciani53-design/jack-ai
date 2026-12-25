"""«Compilami la colonna Arrivati con quanti pezzi sono arrivati in tutto di ogni articolo, e dimmi quali non tornano» (25/12/2026).

Quattro bolle, nove articoli. Provando Jack con un'AI vera, le somme le ha fatte a mente: 20 litri di latte invece di 16, 5 aranciate invece di 10, e 6 scatole di cannucce che non sono mai arrivate. Quando piu'
documenti hanno la stessa tabella (un codice o un nome, e una quantita'), le somme voce per voce le fa l'app:
- nota():      le somme con i loro addendi, la chiamata pronta per riempire la colonna del foglio, e quali non tornano. La copia uguale di un documento si conta una volta sola;
- sbagliati(): sta per scrivere nel foglio un numero che da quei documenti non viene;
- a_mente():   lo sta dicendo all'utente.
Solo regole, in sei lingue. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import json
import re

from . import al_posto_suo, nomi_da_esempio, pronti_fogli, somme
from .quale_riga import liscio

# Le intestazioni, senza accenti e in minuscolo.
_COD = re.compile(r"cod(?:ice)?\.?(?: (?:art(?:icolo)?|prod(?:otto)?|merce)\.?)?|art(?:icolo)?\.? ?(?:n\.?|nr\.?|num\.?)|sku|rif(?:erimento)?\.?|ref(?:erence|erenz|erencia)?\.?|codes?(?: article| produit)?|(?:item|product|part|article) (?:code|no\.?|number|id)|"
                  r"art(?:ikel)?[-.]{0,2} ?(?:nr\.?|nummer)|codigo(?: .{1,12})?|matricola|ean")
_DES = re.compile(r"descrizione(?: .{1,20})?|articol[oi]|prodott[oi]|merc[ei]|voc[ei]|nome|material[ei]|descriptions?|items?|products?|articles?|goods|beschreibung|bezeichnung|artikel|produkte?|ware|designations?|produits?|descripcion|articulos?|productos?|descricao|"
                  r"artigos?|produtos?")
_QTA = re.compile(r"q(?:uantit(?:a|e)s?'?|\.?t?a\.?'?|ta?\.?|te?\.?)|pezzi|pz\.?|colli|n\.? ?(?:pezzi|colli)|consegnat[ioae]|arrivat[ioae]|ricevut[ioae]|qty\.?|quantity|pieces|pcs\.?|units|delivered|received|menge|anzahl|stuck(?:zahl)?|geliefert|livree?s?|"
                  r"recue?s?|cantidad|cant\.?|unidades|uds?\.?|entregad[oa]s?|recibid[oa]s?|quantidade|qtde?\.?|entregues?|recebid[oa]s?")
_ALTRE = re.compile(r"prezzo.{0,12}|import[oi]|iva|sconto|u\.? ?m\.?|lotto|note|price|amount|vat|unit|total[ei]?|preis|betrag|mwst|einheit|prix|montant|tva|precio|importe|preco|valor|colore|taglia|peso|kg")
_ATTESI = re.compile(r"ordinat|previst|attes|richiest|da consegnar|da ricever|ordered|expected|planned|requested|bestellt|soll|erwartet|command|attendu|prevu|pedid|previst|esperad|encomend")
_CONFRONTA = re.compile(r"torn(?:a|an|i|in|ano)\b|\bmanc\w+|\bdifferen\w+|corrispond|combac|quadr|confront|match|missing|short\b|differ|stimm|\bfehl|abweich|manqu|ecart|\bfalt|cuadr|coincid|\bbat[ea]", re.IGNORECASE)
_VUOTA = ("", "(vuota)", "-", "–")
_NUMERO = re.compile(r"\d{1,7}(?:[.,]\d{1,3}){0,2}")
_FOGLI = (".xlsx", ".xlsm")


def _numero(t: str) -> float | None:
    """«1.000» sono mille, «2,5» due e mezzo."""
    t = re.sub(r"(?i)\s?(?:pz|pezzi|kg|lt?|colli|conf|pcs|stk?|stuck|uds?|un)\.?$", "", str(t).strip())
    if not _NUMERO.fullmatch(t):
        return None
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", t):
        return float(re.sub(r"[.,]", "", t))
    try:
        return float(t.replace(",", "."))
    except ValueError:
        return None


def _bello(n: float) -> int | float:
    return int(n) if n == int(n) else round(n, 3)


def _celle(riga: str) -> list[str]:
    for sep in ("|", "\t", ";"):
        if sep in riga:
            return [c.strip() for c in riga.strip().strip("|").split(sep)]
    return [c.strip() for c in re.split(r"\s{2,}", riga.strip())]


def _che(intestazione: str) -> str:
    t = liscio(intestazione).strip(" :.")
    return "cod" if _COD.fullmatch(t) else "qta" if _QTA.fullmatch(t) else "des" if _DES.fullmatch(t) else "altro" if _ALTRE.fullmatch(t) else ""


def _testata(riga: str) -> list[str] | None:
    """Che cosa c'e' in ogni colonna: «Codice   Quantità   Descrizione» → ["cod", "qta", "des"]. None = non e' un'intestazione."""
    if len(riga) > 200 or not re.search(r"[^\W\d_]{2}", riga) or re.search(r"\d{3}", riga):
        return None
    celle = _celle(riga)
    if len(celle) == 1:   # un PDF che ha perso gli spazi larghi: parola per parola, e devono essere tutte intestazioni
        celle = riga.split()
        if not all(_che(c) for c in celle):
            return None
    tipi = [_che(c) for c in celle]
    return tipi if len(tipi) <= 12 and tipi.count("qta") == 1 and ("cod" in tipi or "des" in tipi) else None


def _forma(tipi: list[str]) -> re.Pattern:
    """La riga letta tutta insieme, quando le colonne non si dividono bene: un codice, un numero, delle parole."""
    pezzi, visto = [], set()
    for t in tipi:
        nome = f"?P<{t}>" if t and t not in visto else "?:"
        visto.add(t)
        pezzi.append({"cod": rf"({nome}\S{{1,24}})", "qta": rf"({nome}\d{{1,7}}(?:[.,]\d{{1,3}}){{0,2}})(?: ?(?:pz|pezzi|kg|lt?|colli|pcs|stk?)\.?)?", "des": rf"({nome}\S.{{0,120}}?)"}.get(t, r"(?:\S{1,20})"))
    return re.compile(r"\s{1,40}".join(pezzi), re.IGNORECASE)


def tabella(testo) -> list[tuple[str, str, float]]:
    """[(codice, descrizione, quantita')] di un documento: una bolla, una ricevuta, un ordine. [] = dentro non c'e' una tabella cosi'."""
    fuori, tipi, forma, vuote = [], None, None, 0
    for riga in str(testo or "")[:60_000].splitlines()[:1500]:
        if t := _testata(riga):
            tipi, forma, vuote = t, _forma(t), 0
            continue
        if not tipi or not (r := riga.strip()):
            continue
        celle, dati = _celle(riga), {}
        if len(celle) == len(tipi) and _numero(celle[tipi.index("qta")]) is not None:
            dati = {t: c for t, c in reversed(list(zip(tipi, celle))) if t in ("cod", "des", "qta")}
        elif len(r) <= 200 and (m := forma.fullmatch(r)):
            dati = m.groupdict()
        q = _numero(dati.get("qta") or "")
        cod, des = (dati.get("cod") or "").strip(), (dati.get("des") or "").strip()
        if q is None or not (cod or des) or somme._DI_TOTALE.match(liscio(cod or des)) or "cod" in tipi and not re.search(r"\d|^[A-Z]{2,}", cod):
            vuote += 1
            if vuote > 6 and fuori:   # la tabella e' finita da un pezzo
                tipi = None
            continue
        fuori.append((cod, des, q))
    return fuori if len(fuori) < 1000 else []


def _cartella(dove: str) -> str:
    return re.sub(r"[\\/][^\\/]*$", "", str(dove)).replace("\\", "/")


def _corto(dove: str) -> str:
    return re.split(r"[\\/]", str(dove))[-1]


def _gruppo(stato: dict) -> tuple[dict[str, list], list[tuple[str, str]], list[str]]:
    """({documento: righe}, [(copia, di chi)], [ancora da leggere]) della cartella dell'ultimo documento letto con una tabella cosi'."""
    letti = {d: t for d, t in (stato.get("documenti_letti") or {}).items() if not d.lower().endswith((*_FOGLI, ".csv", ".ods"))}
    con = {d: righe for d, t in letti.items() if (righe := tabella(t))}
    if len(con) < 2:
        return {}, [], []
    qui = _cartella(list(con)[-1])
    con = {d: r for d, r in con.items() if _cartella(d) == qui}
    uniche, copie, visti = {}, [], {}
    for d, r in sorted(con.items(), key=lambda x: (len(_corto(x[0])), x[0])):   # «bolla 5530.pdf» prima di «bolla 5530 (1).pdf»
        testo = " ".join(letti[d].split())
        if testo in visti:
            copie.append((_corto(d), _corto(visti[testo])))
        else:
            visti[testo], uniche[d] = d, r
    mancano, letti_li = [], {_corto(d).lower() for d in letti if _cartella(d) == qui}
    tipi = {_corto(d).rpartition(".")[2].lower() for d in con}
    parole = set.intersection(*({p for p in re.findall(r"[^\W\d_]{3,}", liscio(_corto(d).rpartition(".")[0]))} for d in con))   # «bolla»: quella che hanno tutti nel nome
    for t in reversed(stato.get("letti_pc") or []):
        cartella, file = nomi_da_esempio.nell_elenco(t)
        if cartella and cartella.replace("\\", "/").rstrip("/").endswith(qui.split("/")[-1]) and file:
            uguali = {x.strip(): y.strip() for riga in re.findall(r"Identici, stesso contenuto byte per byte: ([^\n]+?)\. Gli altri", t) for x, y in re.findall(r"([^=,;]+?) = ([^=,;]+)", riga)}
            for f in file:
                if f.lower() in letti_li or f.rpartition(".")[2].lower() not in tipi or parole and not parole & set(re.findall(r"[^\W\d_]{3,}", liscio(f))):
                    continue
                gemello = uguali.get(f) or next((a for a, b in uguali.items() if b == f), "")
                if gemello and gemello.lower() in letti_li:
                    copie.append((f, gemello))
                else:
                    mancano.append(f)
            break
    return uniche, copie, mancano


def _somme(uniche: dict[str, list]) -> dict[str, tuple[str, str, list[float]]]:
    """{chiave: (codice, descrizione, [quanti in ogni documento])}. La chiave e' il codice, o il nome quando di codici non ce n'e'."""
    fuori: dict[str, tuple[str, str, list[float]]] = {}
    for righe in uniche.values():
        for cod, des, q in righe:
            k = liscio(cod or des)
            c, d, qq = fuori.get(k) or (cod, des, [])
            fuori[k] = (c, d or des, [*qq, q])
    return fuori


def _foglio(stato: dict, voci: dict, chiesto: str) -> dict | None:
    """Il foglio dell'utente dove ci sono le stesse voci: quale colonna le nomina, quale e' da riempire, e quella dell'ordine."""
    for dove, testo in reversed(list((stato.get("documenti_letti") or {}).items())):
        if not dove.lower().endswith(_FOGLI):
            continue
        intero = len(testo) < 5900   # se no e' stato tagliato: quello che non si vede non si dice «zero»
        for pezzo in re.split(r"(?m)^\[Foglio: ", testo)[1:] or [testo]:
            nome, _, dentro = pezzo.partition("]\n") if "]\n" in pezzo[:120] else ("", "", pezzo)
            righe = [_celle(r) for r in dentro.split("\n\n")[0].splitlines() if "|" in r]
            testa = next((i for i, r in enumerate(righe[:15]) if len(r) >= 2 and len([c for c in r if c not in _VUOTA]) >= 2 and not any(_numero(c) is not None for c in r)), None)
            if testa is None:
                continue
            nomi, corpo = righe[testa], [r for r in righe[testa + 1:] if len(r) == len(righe[testa])]
            chi = max(range(len(nomi)), key=lambda i: sum(liscio(r[i]) in voci for r in corpo), default=None)
            if chi is None or sum(liscio(r[chi]) in voci for r in corpo) < max(2, len(voci) // 2):
                chi, voci = 0, {liscio(d): (c, d, qq) for c, d, qq in voci.values() if d}   # il foglio ha solo i nomi
                chi = max(range(len(nomi)), key=lambda i: sum(liscio(r[i]) in voci for r in corpo), default=0)
                if sum(liscio(r[chi]) in voci for r in corpo) < max(2, len(voci) // 2):
                    continue
            vuote = [i for i, n in enumerate(nomi) if n not in _VUOTA and corpo and all(r[i] in _VUOTA for r in corpo)]
            dette = pronti_fogli._nominate([nomi[i] for i in vuote], chiesto)
            meta = next((i for i in vuote if nomi[i] in dette), vuote[0] if len(vuote) == 1 and _QTA.fullmatch(liscio(nomi[vuote[0]])) else None)
            attesi = next((i for i, n in enumerate(nomi) if _ATTESI.match(liscio(n)) and i != meta and any(_numero(r[i]) is not None for r in corpo)), None)
            des = next((i for i, n in enumerate(nomi) if _DES.fullmatch(liscio(n))), chi)
            return {"dove": dove, "foglio": nome if testo.count("[Foglio: ") > 1 else "", "nomi": nomi, "corpo": [r for r in corpo if r[chi] not in _VUOTA], "chi": chi, "des": des, "meta": meta, "attesi": attesi, "voci": voci, "intero": intero}
    return None


def _nel_foglio(f: dict) -> list[tuple[str, str, int | float, float | None]]:
    """[(codice, nome, arrivati, ordinati)] per ogni riga del foglio."""
    fuori = []
    for r in f["corpo"]:
        k = liscio(r[f["chi"]])
        if k in f["voci"] or f["intero"] and _numero(r[f["attesi"]] if f["attesi"] is not None else "0") is not None:
            fuori.append((r[f["chi"]], r[f["des"]], _bello(sum(f["voci"][k][2])) if k in f["voci"] else 0, _numero(r[f["attesi"]]) if f["attesi"] is not None else None))
    return fuori


def nota(stato: dict, chiesto) -> str:
    """Le somme gia' fatte, sotto ai documenti appena letti. "" = non servono, o ne mancano da leggere."""
    chiesto = str(chiesto or "")[:6000]
    if not somme.vuole(chiesto):
        return ""
    uniche, copie, mancano = _gruppo(stato)
    if len(uniche) < 2:
        return ""
    chiave = (frozenset(uniche), frozenset(copie), tuple(mancano), any(d.lower().endswith(_FOGLI) for d in stato.get("documenti_letti") or {}))
    if stato.get("contati") == chiave:
        return ""
    stato["contati"] = chiave
    qui = _cartella(next(iter(uniche)))
    if mancano:
        return (f"\n\nPer sommare voce per voce mancano ancora da leggere: {', '.join(mancano[:12])}. Leggili insieme, le somme le fa l'app: pc_file_leggi "
                + json.dumps({"azione": "leggi", "cartella": qui, "file": mancano[:12]}, ensure_ascii=False))
    voci = _somme(uniche)
    righe = [f"- {' '.join(x for x in (c, d) if x)}: {_bello(sum(qq))}" + (f" ({' + '.join(str(_bello(q)) for q in qq)})" if len(qq) > 1 else "") for c, d, qq in list(voci.values())[:60]]
    fuori = (f"\n\nCONTI GIA' FATTI da Jack, voce per voce, su {len(uniche)} documenti ({', '.join(_corto(d) for d in uniche)}): sono esatti, usa questi e non rifarli a mente.\n" + "\n".join(righe))
    if copie:
        fuori += "\nNon contati, perche' sono copie uguali: " + ", ".join(f"{a} (= {b})" for a, b in dict.fromkeys(copie)) + "."
    if f := _foglio(stato, voci, chiesto):
        fuori += (del_foglio := _del_foglio(f, chiesto))
        if pronti_fogli.dentro(chiesto):
            al_posto_suo.promessa(stato, del_foglio)
    return fuori


def _del_foglio(f: dict, chiesto: str) -> str:
    tutte, fuori = _nel_foglio(f), ""
    if f["attesi"] is not None and _CONFRONTA.search(liscio(chiesto)):
        ordine = f["nomi"][f["attesi"]]
        no = [f"{c} {n if n != c else ''} ({_bello(o)} in «{ordine}», {q} nei documenti)".replace("  ", " ") for c, n, q, o in tutte if o is not None and o != q]
        fuori += f"\nCONFRONTO con la colonna «{ordine}» di «{_corto(f['dove'])}»: " + (f"non tornano {len(no)}: " + "; ".join(no[:30]) + f". Gli altri {len(tutte) - len(no)} tornano." if no else "tornano tutti.")
    if f["meta"] is not None:
        righe = [{f["nomi"][f["chi"]]: c, f["nomi"][f["meta"]]: q} for c, _n, q, _o in tutte]
        fuori += (f"\nPer riempire la colonna «{f['nomi'][f['meta']]}», la chiamata pronta (quello che nei documenti non c'e' e' 0): pc_foglio "
                  + json.dumps({"file": [f["dove"]], **({"foglio": f["foglio"]} if f["foglio"] else {}), "che": "compila", "righe": righe[:200]}, ensure_ascii=False))
    nel_foglio = {liscio(r[f["chi"]]) for r in f["corpo"]}
    if f["intero"] and (in_piu := [" ".join(x for x in (c, d) if x) for k, (c, d, _q) in f["voci"].items() if k not in nel_foglio]):
        fuori += f"\nNei documenti c'e' anche quello che nel foglio non c'e': {', '.join(in_piu[:10])}. Dillo all'utente."
    return fuori


# ------------------------------------------------------------------ il numero sbagliato, prima che ci arrivi

def _conti(stato: dict, chiesto: str) -> dict | None:
    if not somme.vuole(chiesto):
        return None
    uniche, _copie, mancano = _gruppo(stato)
    return _foglio(stato, _somme(uniche), chiesto) if len(uniche) >= 2 and not mancano else None


def sbagliati(stato: dict, a: dict, chiesto) -> str:
    """Sta per scrivere in quella colonna un numero che dai documenti non viene. La seconda volta passa: forse vuole altro."""
    chiesto = str(chiesto or "")[:6000]
    righe = a.get("righe")
    if a.get("che") != "compila" or not isinstance(righe, list) or not (f := _conti(stato, chiesto)) or f["meta"] is None:
        return ""
    chi, meta = f["nomi"][f["chi"]], f["nomi"][f["meta"]]
    giusti = {liscio(c): (n, q) for c, n, q, _o in _nel_foglio(f)}
    per_nome = {liscio(n): (c, q) for c, n, q, _o in _nel_foglio(f)}
    no, detti = [], 0
    for r in [r for r in righe if isinstance(r, dict)][:300]:
        suo = {liscio(str(k)): v for k, v in r.items()}
        scritto = suo.get(liscio(meta))
        if scritto is None:
            continue
        detti += 1
        trovato = giusti.get(liscio(str(suo.get(liscio(chi)) or ""))) or next((per_nome[liscio(str(v))] for v in suo.values() if liscio(str(v)) in per_nome), None)
        if trovato and _numero(str(scritto)) != trovato[1]:
            no.append(f"{suo.get(liscio(chi)) or trovato[0]}: hai messo {scritto}, e fa {trovato[1]}")
    mancano = len(giusti) - detti
    if not no and mancano <= 0 or stato.get("conti_detti") == (firma := json.dumps(righe, ensure_ascii=False, sort_keys=True, default=str)[:20_000]):
        return ""
    stato["conti_detti"] = firma
    return ("NON SCRITTO: " + ("i numeri non sono quelli dei documenti. " + "; ".join(no[:12]) + "." if no else f"ne mancano {mancano}: vanno riempite tutte, e quello che nei documenti non c'e' e' 0.")
            + _del_foglio(f, "").split("\nNei documenti")[0].replace("la chiamata pronta", "la chiamata giusta"))


def a_mente(stato: dict, chiesto, risposta) -> str:
    """Nella risposta, accanto a una voce, c'e' un numero che non e' quello dei documenti, e quello giusto non c'e'. "" = va bene."""
    chiesto = str(chiesto or "")[:6000]
    if not isinstance(risposta, str) or not (f := _conti(stato, chiesto)):
        return ""
    righe, no = [r for r in risposta[:12_000].splitlines() if 3 < len(r) <= 400], []
    for c, n, q, o in _nel_foglio(f):
        chi = [liscio(x) for x in (n, c) if len(liscio(x)) >= 3]
        for r in righe:
            t = liscio(r)
            uno = next((x for x in chi if re.search(rf"(?<!\w){re.escape(x)}(?!\w)", t)), "")
            if not uno or sum(liscio(x[1]) in t for x in _nel_foglio(f)) > 1:   # una riga con due voci non si sa di chi e' il numero
                continue
            detti = {_numero(x) for x in re.findall(r"(?<![\w.,/-])\d{1,6}(?:[.,]\d{1,3})?(?![\w/])", t.replace(uno, " "))} - {None}
            if detti and q not in detti and detti != {o} and not (o is not None and detti & {abs(o - q)}):
                no.append(f"{n if n != c else c}: hai scritto {', '.join(str(_bello(d)) for d in sorted(detti)[:3])}, e nei documenti fa {q}")
                break
    if not no:
        return ""
    return "I numeri non sono quelli dei documenti. " + "; ".join(no[:12]) + "." + _del_foglio(f, "quali non tornano").split("\nPer riempire")[0] + "\nCorreggi la risposta, e il foglio se li hai gia' scritti li'."
