"""«Le bolle le ho messe nella cartella Bolle: riempimi la colonna Arrivati»: la prima cosa che ha fatto l'AI e' stata scrivere nel foglio dieci numeri mai letti da nessuna parte (26/12/2026).

Trenta piatti, quarantacinque, venti di un articolo che nell'ordine non c'e' nemmeno: le bolle non le ha mai aperte, e per sedici domande ha rifatto la stessa chiamata. Quando i numeri che sta per scrivere
non li ha detti l'utente, non stanno in niente di quello che Jack ha letto, e i documenti da cui vengono sono ancora chiusi, l'app non scrive: li apre lei e glieli mette davanti.

- dove():  dove guardare, nell'ordine; [] = quei numeri si sanno, un documento l'ha gia' letto, o non si capisce da dove vengono;
- fermo(): la frase per l'AI, coi documenti gia' aperti.
Una volta sola per richiesta: se insiste, avra' i suoi motivi. Solo regole, niente AI; gira sul server."""
from __future__ import annotations

import json
import re

from . import conti_detti, dagli_appunti, dentro_i_documenti, nomi_da_esempio, per_intero

_SCRIVONO = ("pc_foglio", "pc_file_cambia", "crea_file", "crea_presentazione", "scrivi_file", "modifica_file_progetto")
_CHE = ("scrivi", "compila", "aggiungi", "colonna", "foglio")
_NON_SONO_DATI = ("file", "cartella", "che", "azione", "spiegazione", "pc", "foglio", "colonna", "casella", "quale", "tranne", "nome", "titolo", "formato", "cerca", "in", "nomi", "copie", "pagine", "nome_colonna")
# Tutta la casella e' un numero: «48», «1.200,50 €», «7 kg». Un codice, una data, un telefono, «+10%» e una formula no.
_UN_NUMERO = re.compile(r"\s{0,3}(?:[€$£]\s?)?(\d{1,3}(?:[.,' ]\d{3})+(?:[.,]\d{1,3})?|\d{1,7}(?:[.,]\d{1,3})?)\s?(?:€|\$|£|euro?s?|kg|g|l|lt|m|mq|pz|pezzi|colli|km|ore|h)?\s{0,3}", re.IGNORECASE)
_IN_UN_TESTO = re.compile(r"(?<![\w.,/:+-])(\d{1,3}(?:[.']\d{3})+(?:,\d{1,3})?|\d{2,7}(?:[.,]\d{1,3})?|\d[.,]\d{1,3})(?![\w/:%-]|[.,]\d)")
_CIFRE = re.compile(r"\d+(?:[.,']\d+)*")
_UN_ORARIO = re.compile(r"(?<![\w.,/:+-])([01]?\d|2[0-3])[:.h]([0-5]\d)(?![\w/:%]|[.,]\d)")
_ORE_TONDE = re.compile(r"\b(?:ore|alle|dalle|all'|per le|h\.?|at|um)\s?([01]?\d|2[0-3])(?: e (?:(mezz[ao])|([0-5]\d)))?(?![\d:.,]*\d)", re.IGNORECASE)
_CARTELLA = re.compile(r"\b(?:cartell[ae]|folder|ordner|dossier|carpeta|pasta)\s{1,3}(?:(?:delle|dei|degli|della|del|di|chiamata|che si chiama|named|called)\s{1,3})?(?:«([^»\n]{1,60})»|[\"“]([^\"”\n]{1,60})[\"”]|((?-i:[A-ZÀ-Ý0-9])[\w'’-]{0,30}(?:\s(?-i:[A-ZÀ-Ý0-9])[\w'’-]{0,30}){0,3}))"
                        r"|(?-i:\b([A-ZÀ-Ý][\w'’-]{1,30})\s(?:folder|directory)\b)", re.IGNORECASE)
_SOPRA = (("Desktop", r"\b(?:desktop|scrivania|schreibtisch|bureau|escritorio)\b"), ("Documenti", r"\b(?:nei|in|miei|my) (?:documenti|documents)\b|\bcartella documenti\b"), ("Download", r"\b(?:download|scaricati|downloads)\b"))
MASSIMO = 3   # quante cartelle si guardano


def _cifre(numero: str) -> set[str]:
    """«1.200,50» -> {"120050", "1200"}: le cifre tutte, e senza i centesimi. «48,00» e' anche 48."""
    n = re.sub(r"[ ']", "", numero)
    intero = re.sub(r"[.,]", "", re.split(r"[.,](?=\d{1,2}$)", n)[0])
    return {re.sub(r"\D", "", n).lstrip("0"), intero.lstrip("0")} - {""}


# La colonna del numero che viene dopo: «N. fattura», «Protocollo», «Tessera». Di una riga nuova quel numero lo mette il programma (foglio.py), e quello scritto dall'AI non conta.
_DI_UN_CONTATORE = frozenset("n nr no num numero number nummer id cod codice progressivo progr riga prot protocollo tessera matricola pratica fattura ordine ricevuta bolla documento doc socio scheda ticket ddt contratto "
                             "invoice order card member rechnung facture factura pedido commande di del della dell of".split())


def _senza_contatori(righe):
    if isinstance(righe, str):
        try:
            righe = json.loads(righe)
        except (ValueError, RecursionError):
            return righe
    if not isinstance(righe, list):
        return righe
    return [{c: v for c, v in r.items() if not (pp := re.findall(r"[a-z]+", str(c)[:60].lower())) or not set(pp) <= _DI_UN_CONTATORE} if isinstance(r, dict) else r for r in righe]


def _piatto(v) -> list[str]:
    if isinstance(v, str) and v.lstrip()[:1] in "[{":
        try:
            v = json.loads(v)
        except (ValueError, RecursionError):
            return [v]
    if isinstance(v, dict):
        return [x for w in list(v.values())[:60] for x in _piatto(w)]
    if isinstance(v, (list, tuple)):
        return [x for w in v[:400] for x in _piatto(w)]
    return [] if v is None or isinstance(v, bool) else [str(v)]


def _da_scrivere(nome: str, a: dict) -> list[set[str]]:
    """I numeri che finirebbero nel documento: ognuno con le sue cifre."""
    fuori = []
    for chiave, v in a.items():
        if chiave in _NON_SONO_DATI:
            continue
        for x in _piatto(_senza_contatori(v) if chiave == "righe" and a.get("che") == "aggiungi" else v)[:2000]:
            if nome == "pc_foglio":
                pezzi = x.splitlines() if chiave == "valori" else [x]
                fuori += [_cifre(m[1]) for p in pezzi[:400] if (m := _UN_NUMERO.fullmatch(p))]
            else:
                fuori += [_cifre(m[1]) for m in _IN_UN_TESTO.finditer(_UN_ORARIO.sub(" ", x[:20_000])) if not re.fullmatch(r"(?:19|20)\d\d", m[1])]
                fuori += [{f"o{int(m[1])}:{m[2]}"} for m in _UN_ORARIO.finditer(x[:20_000])]
    return [c for c in fuori if c and max(map(len, c)) >= 2]   # «3» sta dappertutto: non dice niente


def _saputi(stato: dict, chiesto: str) -> set[str]:
    """Le cifre di tutto quello che si sa: le parole dell'utente (anche i numeri detti a parole), la chat di prima, quello che Jack ha letto. Non quello che ha scritto lui."""
    testi, chi = [chiesto, conti_detti.cifre(chiesto[:6000]), *(str(t)[:20_000] for _c, t in (stato.get("detti_prima") or [])[-20:]), *(str(t) for t in (stato.get("letti_pc") or [])[-60:])], {}
    for m in stato.get("messages") or []:
        if not isinstance(m, dict):
            continue
        for c in m.get("tool_calls") or []:
            chi[c.get("id")] = (c.get("function") or {}).get("name")
        dentro = per_intero.di(m.get("content"))
        if m.get("role") == "user" or m.get("role") == "tool" and chi.get(m.get("tool_call_id")) not in _SCRIVONO:
            testi += [str(p.get("text") or "") for p in dentro if isinstance(p, dict)] if isinstance(dentro, list) else [str(dentro or "")]
    ore = {f"o{int(m[1])}:{m[2]}" for t in testi for m in _UN_ORARIO.finditer(t[:400_000])} | {f"o{int(m[1])}:{'30' if m[2] else m[3] or '00'}" for t in testi for m in _ORE_TONDE.finditer(t[:400_000])}
    return {c for n in {n for t in testi for n in _CIFRE.findall(t[:400_000])} for c in _cifre(n)} | ore   # ogni numero una volta: in un foglio grande gli stessi tornano migliaia di volte


def _corto(dove) -> str:
    return re.split(r"[\\/]", str(dove or ""))[-1].strip().lower()


def dove(stato: dict, nome: str, a: dict, chiesto) -> list[dict]:
    """Le letture da fare prima di scrivere, nell'ordine: [{"azione": "elenca", "cartella": "Desktop/Bolle"}]."""
    if (nome not in _SCRIVONO or not isinstance(a, dict) or not isinstance(chiesto, str) or stato.get("mai_letti") or not stato.get("sul_pc") or nome == "pc_foglio" and a.get("che") not in _CHE
            or nome == "pc_file_cambia" and str(a.get("azione") or "scrivi") != "scrivi"):
        return []
    carte, cartella = dentro_i_documenti._CARTE.search(chiesto[:6000]), next((" ".join((m[1] or m[2] or m[3] or m[4]).split()) for m in _CARTELLA.finditer(chiesto[:6000])), "")
    suo = dagli_appunti.fonte(chiesto)
    from . import documento_detto   # solo qui: si appoggia a tanti altri
    detti = [f for f in documento_detto.nominati(chiesto) if re.search(r"\.\w{2,5}$", f)] if nome != "pc_foglio" else []   # per un foglio da riempire contano le carte, non lui
    if not (carte or cartella or suo or detti):
        return []
    file = a.get("file")
    file = [file] if isinstance(file, str) else [str(f) for f in file] if isinstance(file, (list, tuple)) else []
    miei = set(map(_corto, file))
    if any(_corto(d) not in miei for d in stato.get("documenti_letti") or {}) or any(isinstance(m, dict) and isinstance(m.get("content"), list) and any(isinstance(p, dict) and p.get("type") != "text" for p in m["content"]) for m in stato.get("messages") or []):
        return []   # un documento l'ha letto, o c'e' una foto allegata: i conti li ha fatti da li'
    numeri = _da_scrivere(nome, a)
    if len(numeri) < 2:
        return []
    saputi = _saputi(stato, chiesto)
    mai = [n for n in numeri if not n & saputi]
    if len(mai) < 2 or len(mai) * 2 < len(numeri):
        return []
    sopra = next((d for d, come in _SOPRA if re.search(come, chiesto, re.IGNORECASE)), "")
    del_foglio = nomi_da_esempio.cartella({"file": file, "cartella": a.get("cartella")}) or ""
    letture = [{"azione": "leggi", "file": [suo], **({"cartella": sopra} if sopra else {})}] if suo and _corto(suo) not in miei else []
    if not letture and (detti := [f for f in detti if not any(m.endswith(_corto(f).lstrip("*")) for m in miei)]):   # «il programma è in aquiloni.xlsx»: quello che ha nominato lui viene prima delle cartelle
        letture = [{"azione": "leggi", "file": detti[:documento_detto.MASSIMO]}]
    cartelle = [f"{sopra}/{cartella}" if sopra and cartella else cartella, cartella, del_foglio, sopra if carte else ""]
    return [*letture, *({"azione": "elenca", "cartella": c} for c in dict.fromkeys(cartelle) if c)][:MASSIMO]


def _sono_li(nome: str, a: dict, letti: str, saputi: set[str]) -> bool:
    """I numeri che non aveva letto stanno proprio nei documenti aperti adesso, nella riga di cui parla («acquerello, 30 x 40 cm»): sono giusti, e si scrive. Un orario conta solo accanto alle sue parole."""
    parole = lambda t: {p for p in re.findall(r"[^\W\d_]{4,}", t.lower())}  # noqa: E731
    del_documento = [(set().union(*n) if (n := _da_scrivere("testo", {"x": r})) else set(), parole(r)) for r in letti[:60_000].splitlines()]
    tutto = [r for chiave, v in a.items() if chiave not in _NON_SONO_DATI for x in _piatto(v)[:2000] for r in x[:20_000].splitlines()]
    tutte = set().union(*map(parole, tutto)) if tutto else set()
    for r in tutto:
        mai = [n for n in _da_scrivere("testo", {"x": r}) if not n & saputi]
        if mai and not any(all(n & numeri for n in mai) and (sue & parole(r) or len(sue & tutte) >= 2 and not any(c.startswith("o") for n in mai for c in n)) for numeri, sue in del_documento if numeri):
            return False
    return bool(tutto)


def fermo(stato: dict, nome: str, a: dict, chiesto, letti: str) -> str:
    """Quello che legge l'AI al posto del «fatto»: i documenti sono qui sotto. "" = quello che scrive e' proprio li'."""
    stato["mai_letti"] = True
    saputi = _saputi(stato, str(chiesto or ""))
    if _sono_li(nome, a, letti, saputi):
        return ""
    mai = [min(n, key=len).lstrip("o") for n in _da_scrivere(nome, a) if not n & saputi]
    return (f"NON SCRITTO: {', '.join(f'«{n}»' for n in dict.fromkeys(mai[:6]))}{'…' if len(mai) > 6 else ''}: questi numeri non te li ha detti l'utente e non li hai letti da nessuna parte. Non si inventano: vengono dai suoi documenti, "
            f"che non avevi ancora aperto. Rifai la chiamata coi numeri veri.\n\n{letti.strip()}")
