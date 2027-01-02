"""Le spese mediche da portare al CAF: quali vanno bene, quali no e perche', contate dal programma (2/1/2027).

Provando Jack con un'AI vera, su dodici ricevute: ci ha messo il medico pagato in contanti, ha lasciato fuori lo scontrino della farmacia, non ha detto che su una non c'e' scritto come e' stata pagata, e ha contato due volte
la stessa. I fatti stanno scritti (quando, quanto, per chi, come), e le regole sono sempre quelle: conta il giorno in cui si paga; medici, dentisti e ottici solo con carta, bancomat o bonifico; farmacia e ticket anche in
contanti; creme e integratori no; il veterinario va a parte.
- vuole(chiesto):  parla di spese mediche da scalare, o di CAF e 730 con delle ricevute;
- leggi(testo):  i fatti di una ricevuta, com'e' scritta;
- nota(stato, chiesto, testi):  l'elenco gia' pronto, il totale, e chi resta fuori col perche';
- fermo(stato, a):  il foglio che l'AI sta per creare non ha quelle righe: "" = va bene.
Le regole scritte in un documento dell'utente valgono di piu', e si dice. Solo regole. Sta sul server."""
from __future__ import annotations

import datetime
import re
from decimal import Decimal, InvalidOperation

from .quale_riga import liscio

_SPESE = re.compile(r"\b(?:spes[ae]|ricevut[ae]|scontrin[oi]|fattur[ae])\b[^.!?\n]{0,30}\b(?:medic(?:he|a|o|i)|sanitari[ae]|dal dottore|del dentista|della farmacia|veterinari\w+)\b")
_DA_SCALARE = re.compile(r"\b(?:caf|730|detra\w{2,8}|detrazion[ei]|scalar\w{1,3}|scaric(?:are|arle|o)|dichiarazione|modello unico|commercialista|patronato)\b")
_CARTE = re.compile(r"\b(?:spes[ae]|ricevut[ae]|scontrin[oi]|fattur[ae])\b")
MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")
_DATA = re.compile(rf"\b(\d{{1,2}})(?:°|º)?(?:[/.-](\d{{1,2}})[/.-]| (?:di )?({'|'.join(MESI)}) )(\d{{4}}|\d{{2}})\b")
_SOLDI = re.compile(r"(?<![\d.,/])(\d{1,3}(?:\.\d{3}){1,3}|\d{1,7}),(\d{2})(?![\d,/])")
_E_RICEVUTA = re.compile(r"\b(?:ricevuta|fattura|scontrino|documento commerciale|parcella|ticket|quietanza)\b")
_PER_CHI = re.compile(r"(?im)\b(?:paziente|cliente|assistit[oa]|intestat[oa] a|intestatari[oa]|spett\.? ?le|prestazione (?:resa )?a|per il signor|per la signora|sig\.?(?:ra)?)\s{0,2}[:.]?\s{1,3}([A-ZÀ-Ý][\w'’]{1,30}(?:[ \t]{1,2}[A-ZÀ-Ý][\w'’]{1,30}){0,3})")
_NON_PAGATA = re.compile(r"\b(?:da pagare|non (?:ancora )?pagat[ao]|da saldare|pagamento entro|saldo entro|in attesa di pagamento)\b")
_PAGATA = re.compile(r"\b(?:pagat[oa]|saldat[oa]|incassat[oa]|pagamento|quietanzat[oa])\b")
_TRACCIATO = re.compile(r"\b(carta(?: di (?:credito|debito))?|bancomat|pagobancomat|bonifico|pos|assegno|satispay|paypal|bollettino|pagopa|addebito|apple pay|google pay|carte)\b")
_CONTANTI = re.compile(r"\b(?:contant[ei]|cash)\b")
_TIPI = (("veterinario", re.compile(r"\bveterinari\w*\b")), ("asl", re.compile(r"\b(?:asl|ausl|ats|asst|usl|ulss|azienda (?:sanitaria|ospedaliera|usl)|ospedale|policlinico|ticket|servizio sanitario)\b")), ("farmacia", re.compile(r"\b(?:farmacia|farmaceutic\w+|parafarmacia)\b")),
         ("ottico", re.compile(r"\bottic[ao]\b")))
_BUONA = re.compile(r"\b(?:farmac[oi]|medicinal[ei]|medicin[ae]|dispositiv[oi] medic[oi]|disp\.? med\w*|ticket|omeopatic[oi]|galenic[oi]|sop|otc)\b")
_NON_BUONA = re.compile(r"\b(?:parafarmac[oi]\w*|cosmetic\w*|crema viso|integrator[ei]|alimentar\w*|igiene|shampoo|dentifrici\w*|profum\w*)\b")
_ISTRUZIONI = re.compile(r"\b(?:vanno bene|portate(?:ci)?|non mettete\w*|si scalano|si detraggono|chiedete|istruzioni|bisogna|ricordatevi|gentili client\w)\b")   # il foglio del CAF con le regole non e' una ricevuta
_TOTALE = re.compile(r"\b(?:totale|importo|da pagare|netto a pagare)\b")
_ANNO = re.compile(r"\b(?:del|nel|dell'anno|anno|per il|dal 1\W{0,3}gennaio) (20\d\d)\b")


def vuole(chiesto) -> bool:
    t = liscio(str(chiesto or "")[:6000]).replace("’", "'")
    return bool(_SPESE.search(t) and (_DA_SCALARE.search(t) or re.search(r"\b(?:elenco|foglio|excel|totale|somma\w*|quant[oe])\b", t))) and not re.search(r"\b(?:assicurazione|polizza|rimborso della)\b", t)


def _data(m: re.Match) -> datetime.date | None:
    try:
        anno = int(m[4]) + (2000 if len(m[4]) == 2 else 0)
        return datetime.date(anno, int(m[2]) if m[2] else MESI.index(m[3]) + 1, int(m[1]))
    except ValueError:
        return None


def _euro(m: re.Match) -> Decimal:
    try:
        return Decimal(m[1].replace(".", "") + "." + m[2])
    except InvalidOperation:
        return Decimal(0)


def scritto(v: Decimal) -> str:
    intero, cent = f"{v:.2f}".split(".")
    return re.sub(r"(?<=\d)(?=(?:\d{3})+$)", ".", intero) + "," + cent


def bella(d: datetime.date | None) -> str:
    return f"{d.day:02d}/{d.month:02d}/{d.year}" if d else "giorno non scritto"


def leggi(testo) -> dict | None:
    """{"chi", "tipo", "per", "fatta": data, "pagata": data | None, "come": "carta" | "contanti" | "", "importo": Decimal, "fuori": Decimal (creme e simili), "da_pagare": bool}"""
    intero = str(testo or "")[:20_000]
    t = liscio(intero).replace("’", "'")
    righe = [r.strip() for r in intero.split("\n") if r.strip()][:120]
    if len(righe) < 3 or len(t) > 6000 or not _E_RICEVUTA.search(t) or not _SOLDI.search(t) or not _DATA.search(t) or _ISTRUZIONI.search(t) or intero.lstrip().startswith("[Foglio:"):
        return None
    chi = next((r for r in righe if re.search(r"[^\W\d_]{3}", r) and not r.startswith(("[", "«", "#"))), righe[0])[:80]
    tipo = next((n for n, r in _TIPI if r.search(t)), "privato")
    date = [d for m in list(_DATA.finditer(t))[:12] if (d := _data(m))]
    lisce = [liscio(r).replace("’", "'") for r in righe]
    pagamento = next((r for r in reversed(lisce) if (_PAGATA.search(r) or _NON_PAGATA.search(r)) and not _TOTALE.fullmatch(r.split(" euro")[0].strip())), "")
    da_pagare = bool(_NON_PAGATA.search(t)) and not re.search(r"\bpagat[oa] (?:il|l'|in|con)\b", t)
    come = "" if da_pagare else "contanti" if _CONTANTI.search(pagamento) else m[1] if (m := _TRACCIATO.search(pagamento)) else ""
    if not come and not da_pagare:   # «Contanti 52,90» su una riga sua, in fondo allo scontrino
        sue = [r for r in lisce[-6:] if _CONTANTI.search(r) or _TRACCIATO.search(r)]
        come = ("contanti" if _CONTANTI.search(sue[0]) else _TRACCIATO.search(sue[0])[1]) if len(sue) == 1 else ""
    quando = next((d for m in _DATA.finditer(pagamento) if (d := _data(m))), None)
    fatta = date[0] if date else None
    buone, no, totale = Decimal(0), Decimal(0), None
    for r in lisce:
        soldi = [_euro(m) for m in _SOLDI.finditer(r)]
        if not soldi:
            continue
        if tipo == "farmacia" and not _TOTALE.search(r):
            if _NON_BUONA.search(r):
                no += soldi[-1]
            elif _BUONA.search(r):
                buone += soldi[-1]
        elif _TOTALE.search(r):
            totale = soldi[-1]
    importi = [_euro(m) for m in _SOLDI.finditer(t)]
    importo = buone if tipo == "farmacia" and buone else totale if totale is not None else importi[0] if len(set(importi)) == 1 else max(importi)
    per = _PER_CHI.search(intero)
    return {"chi": chi, "tipo": tipo, "per": re.sub(r"\s+", " ", per[1]).strip() if per else "", "fatta": fatta, "pagata": None if da_pagare else quando or fatta, "giorno_detto": quando is not None, "come": come, "importo": importo, "fuori": no,
            "da_pagare": da_pagare, "incerto": tipo == "farmacia" and not buone and not no or totale is None and len(set(importi)) > 1}


def _esclusi(chiesto: str, nomi: set[str]) -> set[str]:
    """«Marta no, che adesso lavora», «tranne quelle di Marta»."""
    t, via = liscio(chiesto).replace("’", "'"), set()
    for n in nomi:
        if (p := re.escape(liscio(n.split(" ")[0]))) and re.search(rf"\b{p},? (?:invece )?no\b|\b(?:tranne|esclus[aoie]|senza|non|salvo|eccetto)\b(?: \w+){{0,3}} (?:di |d')?{p}\b", t):
            via.add(n)
    return via


def conta(ricevute: dict[str, dict], chiesto: str, anno: int | None) -> dict:
    """{"buone": [(file, ricevuta)], "fuori": [(file, ricevuta, perche')], "totale": Decimal}"""
    via = _esclusi(chiesto, {r["per"] for r in ricevute.values() if r["per"]})
    buone, fuori, viste = [], [], {}
    for file, r in sorted(ricevute.items(), key=lambda x: (x[1]["pagata"] or datetime.date.max, len(x[0]), x[0])):
        chiave = (liscio(r["chi"]), r["fatta"], r["pagata"], r["importo"], liscio(r["per"]))
        if chiave in viste:
            perche = f"e' la stessa di «{_nome(viste[chiave])}», salvata due volte: si conta una volta sola"
        elif r["per"] in via:
            perche = f"e' di {r['per']}, che l'utente ha detto di non mettere"
        elif r["tipo"] == "veterinario":
            perche = "e' del veterinario: non e' una spesa medica della famiglia, si scala a parte"
        elif r["da_pagare"]:
            perche = "non e' ancora stata pagata: conta il giorno in cui si paga, non la data della fattura"
        elif anno and r["pagata"] and r["pagata"].year != anno:
            perche = f"e' stata pagata il {bella(r['pagata'])}, non nel {anno}: conta il giorno del pagamento"
        elif r["tipo"] not in ("farmacia", "asl") and r["come"] == "contanti":
            perche = "e' di un privato, pagata in contanti: si scala solo con carta, bancomat o bonifico"
        elif r["tipo"] not in ("farmacia", "asl") and not r["come"]:
            perche = "non c'e' scritto come e' stata pagata: va chiesto a chi l'ha fatta, prima di metterla"
        elif not r["importo"]:
            perche = "dentro ci sono solo prodotti che non si scalano (creme, integratori, parafarmaci)"
        else:
            viste[chiave] = file
            buone.append((file, r))
            continue
        viste.setdefault(chiave, file)
        fuori.append((file, r, perche))
    return {"buone": buone, "fuori": fuori, "totale": sum((r["importo"] for _f, r in buone), Decimal(0))}


def _nome(file: str) -> str:
    return re.split(r"[\\/]", file)[-1]


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    chiesto = str(chiesto or "")[:6000]
    if not vuole(chiesto):
        return ""
    tutte = stato.setdefault("ricevute_mediche", {})
    nuove = {f: r for f, t in list(testi.items())[:60] if f not in tutte and (r := leggi(t))}
    if not nuove or len(tutte) > 300:
        return ""
    tutte.update(nuove)
    if len(tutte) < 2:
        return ""
    anno = int(m[1]) if (m := _ANNO.search(liscio(chiesto))) else None
    x = stato["spese_mediche"] = conta(tutte, chiesto, anno)
    righe = ["\n\nSPESE MEDICHE, gia' controllate da un programma ricevuta per ricevuta, con le regole solite della dichiarazione (conta il giorno del pagamento; i privati solo con carta, bancomat o bonifico; farmacia e ticket anche in contanti; creme e "
             "integratori no; il veterinario a parte). Se un documento dell'utente dice una regola diversa vale la sua; se no usa queste, senza rifarle.", f"VANNO BENE, {len(x['buone'])} (giorno del pagamento | per chi | chi ha fatto la ricevuta | importo):"]
    for f, r in x["buone"]:
        righe.append(f"- {bella(r['pagata'])} | {r['per'] or 'nome non scritto'} | {r['chi']} | {scritto(r['importo'])}   («{_nome(f)}»" + (f"; tolti {scritto(r['fuori'])} di prodotti che non si scalano" if r["fuori"] else "") + ("; l'importo ricontrollalo" if r["incerto"] else "")
                     + ("; il giorno del pagamento non c'e', e' quello della ricevuta" if not r["giorno_detto"] and r["tipo"] not in ("farmacia", "asl") else "") + ")")
    righe.append(f"Totale: {scritto(x['totale'])}")
    if x["fuori"]:
        righe += [f"RESTANO FUORI, {len(x['fuori'])}: nella risposta dille tutte, col perche'.", *(f"- «{_nome(f)}»: {r['chi']}, {r['per'] or 'nome non scritto'}, {scritto(r['importo'])} euro: {p}" for f, r, p in x["fuori"])]
    return "\n".join(righe)


def _numeri(a: dict) -> tuple[list[Decimal], str]:
    """Gli importi scritti nelle righe che l'AI sta per mettere nel file (e tutto il testo, liscio)."""
    fuori, testo = [], []
    for righe in _tabelle(a):
        for r in righe:
            celle = [str(c if c is not None else "") for c in (r.values() if isinstance(r, dict) else r)]
            testo.append(liscio(" | ".join(celle)))
            if re.search(r"\btotale\b", testo[-1]):
                continue
            for c in celle:
                if re.fullmatch(r"(?:€|euro)? ?-?\d{1,7}(?:[.,]\d{1,2})? ?(?:€|euro)?", " ".join(c.split()), re.IGNORECASE):
                    fuori.append(Decimal(re.sub(r"[^\d.,]", "", c).replace(",", ".")))
                elif m := _SOLDI.search(c):
                    fuori.append(_euro(m))
    return fuori, "\n".join(testo)


def _tabelle(a: dict):
    for f in a.get("fogli") or []:
        if isinstance(f, dict) and isinstance(f.get("righe"), list):
            yield [r for r in f["righe"][:3000] if isinstance(r, (list, tuple, dict))]
    for s in [a, *(x for x in a.get("sezioni") or [] if isinstance(x, dict))]:
        if isinstance(s.get("tabella"), list):
            yield [r for r in s["tabella"][:3000] if isinstance(r, (list, tuple, dict))]


def fermo(stato: dict, a: dict) -> str:
    """Il foglio con le spese che non ha le righe giuste. Una volta sola: la seconda passa."""
    x = stato.get("spese_mediche")
    if not x or not x["buone"] or stato.get("spese_mediche_dette", 0) >= 2:
        return ""
    numeri, testo = _numeri(a)
    if len(numeri) < 2 or sum(liscio(r["chi"]).split(" ")[-1] in testo or r["importo"] in numeri for _f, r in x["buone"]) < 2:   # e' un altro documento
        return ""
    meta = testo.split("fuori")[0] if re.search(r"\b(?:lasciat[ae] fuori|rest\w+ fuori|escluse)\b", testo) else testo
    mancano = [f"{r['chi']}, {scritto(r['importo'])}" for _f, r in x["buone"] if numeri.count(r["importo"]) < 1 and not (r["tipo"] == "farmacia" and liscio(r["chi"]) in testo and r["importo"] in (a_ + b_ for i, a_ in enumerate(numeri) for b_ in numeri[i + 1:]))]
    buoni = [r["importo"] for _f, r in x["buone"]]
    troppe = [f"{r['chi']}, {scritto(r['importo'])} ({p})" for _f, r, p in x["fuori"] if r["importo"] in numeri and (r["importo"] not in buoni or numeri.count(r["importo"]) > buoni.count(r["importo"])) and liscio(r["chi"]).split(",")[0] in meta]
    if not mancano and not troppe:
        return ""
    stato["spese_mediche_dette"] = stato.get("spese_mediche_dette", 0) + 1
    return ("NON CREATO ANCORA: l'elenco non torna con le ricevute. " + (f"Mancano: {'; '.join(mancano[:20])}. " if mancano else "") + (f"Ci sono, e non ci vanno: {'; '.join(troppe[:20])}. " if troppe else "")
            + f"Il totale giusto e' {scritto(x['totale'])}. Rifai la chiamata con le righe giuste: quelle sotto «VANNO BENE», e nessun'altra.")


def manca(stato: dict, risposta, chiesto) -> str:
    """«Dimmi quali hai lasciato fuori e perche'», e nella risposta ne mancano. Una volta."""
    x, t = stato.get("spese_mediche"), liscio(str(risposta or "")[:20_000])
    if not x or not x["fuori"] or stato.get("spese_fuori_dette") or not re.search(r"\b(?:fuori|esclus\w+|scartat\w+|non vanno|perche)\b", liscio(str(chiesto or "")[:6000])):
        return ""
    def detta(r) -> bool:
        parole = [p for p in re.findall(r"[a-z]{4,}", liscio(r["chi"])) if p not in ("dott", "dottssa", "dottoressa", "studio", "ambulatorio", "azienda", "farmacia", "della", "dell")]
        return any(p in t for p in parole) or scritto(r["importo"]) in t or str(int(r["importo"])) in re.findall(r"\d+", t)
    mancano = [f"- {r['chi']}, {scritto(r['importo'])} euro: {p}" for _f, r, p in x["fuori"] if not detta(r)][:20]
    if not mancano:
        return ""
    stato["spese_fuori_dette"] = True
    return "(Controllo automatico di Jack, non dell'utente) Nella risposta mancano alcune ricevute lasciate fuori, che l'utente ha chiesto di sapere col perche':\n" + "\n".join(mancano) + "\nRiscrivi la risposta intera con queste dentro, in parole semplici."
