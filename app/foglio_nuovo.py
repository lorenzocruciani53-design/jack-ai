"""«Mettimelo in un foglio nuovo lì dentro che si chiama Conti»: una linguetta nuova in un Excel che c'e' gia' (1/1/2027).

Provando Jack con un'AI vera: di linguette nuove non ne sapeva fare, e i conti finivano in un altro file. Qui si aggiunge il foglio vuoto in fondo agli altri, dentro allo zip, con le colonne larghe giuste e i
nomi vestiti come quelli delle tabelle che ci sono gia'; poi le righe le scrive foglio.fai, con tutti i suoi controlli. Gli altri fogli restano uguali byte per byte. Se non si puo' fare di sicuro
(struttura protetta, macro), Errore, e non si tocca niente.

- fai(dati, nome, a): (il file nuovo, che cosa e' successo), come foglio.fai. «a»: {"foglio": il nome, "righe": dizionari {colonna: valore}, o liste di valori coi nomi nella prima}.

Gira sul PC, da nel_foglio. Niente librerie in piu'."""
from __future__ import annotations

import io
import re
import zipfile
import zlib
from xml.parsers import expat

from . import conti_foglio as conti
from . import foglio
from .foglio import Errore, _attributi, _con, _elemento, _segno, _vera, lettera

LUNGO = 31                  # le lettere che Excel ammette nel nome di un foglio
_CASELLE = 400_000
_DA_GUARDARE = 4 * 1024 ** 2   # un foglio piu' pesante non si legge solo per vedere com'e' vestito
_SUOI_DI_EXCEL = frozenset(("history", "cronologia", "historique", "verlauf", "historial", "histórico"))
_CAMBIATE = str.maketrans({"/": "-", "\\": "-", ":": "-", "[": "(", "]": ")", "*": None, "?": None})
_STILE_CONTO = re.compile(r"=?\s{0,3}(?:COUNT\w{0,5}|RANK[.\w]{0,4}|MATCH|LEN|YEAR|MONTH|DAY)\(", re.I)


def il_nome(detto) -> str:
    """Il nome come lo ammette Excel: «Spese 1/2» → «Spese 1-2». "" = non c'e'."""
    n = " ".join(re.sub(r"[\x00-\x1f\x7f\ud800-\udfff\ufffe\uffff]", " ", str(detto or "")[:500]).translate(_CAMBIATE).split()).strip("' ")
    while len(n.encode("utf-16-le")) > LUNGO * 2:
        n = n[:-1].rstrip("' ")
    return f"{n} 1" if n.lower() in _SUOI_DI_EXCEL else n


def _in_fila(righe) -> tuple[list[list], int]:
    """(tutte le righe coi valori in fila, qual e' quella dei nomi delle colonne: 0 = non c'e')."""
    dette = foglio._righe_in_piu(righe, 0)
    if not dette:
        return [], 0
    if len({isinstance(r, dict) for r in dette}) > 1:
        raise Errore("«righe»: o tutte coi valori in fila, o tutte come dizionari {colonna: valore}")
    if isinstance(dette[0], dict):
        nomi = list(dict.fromkeys(str(n) for r in dette for n in r))
        return [nomi, *([{str(n): v for n, v in r.items()}.get(n) for n in nomi] for r in dette)], 1
    dette = [list(r) for r in dette]
    for i, r in enumerate(dette[:3], 1):   # sopra ci puo' essere un titolo, da solo nella sua riga
        piene = [v for v in r if str(v if v is not None else "").strip()]
        if len(piene) > 1:
            return dette, i if all(isinstance(v, str) and not foglio._numero_detto(v) and not foglio._formula_detta(v) for v in piene) else 0
    return dette, 1 if len(dette) > 1 and isinstance(dette[0][0], str) and not foglio._numero_detto(dette[0][0]) else 0


def _un_totale(riga: list) -> bool:
    primo = next((v for v in riga if str(v if v is not None else "").strip()), None)
    return isinstance(primo, str) and bool(foglio._TOTALE.match(primo))


# ------------------------------------------------------------------ come si vestono le caselle

def _in_grassetto(st: foglio._Stili, s: int) -> int:
    """Lo stile «s», in grassetto. Se non si puo', resta «s»."""
    m = _elemento("fonts").search(st.x)
    if not m or s >= len(st.xf):
        return s
    testo, attr = st.xf[s]
    font, suo = list(_elemento("font").finditer(m[3] or "")), int(_attributi(attr).get("fontId") or 0)
    if suo in st.grassetti or suo >= len(font):
        return s
    dentro = re.sub(r"<(?:[\w.-]++:)?+b(?:\s[^<>]*)?/>", "", font[suo][3] or "")
    nuovo = f"<{font[suo][1]}font><{font[suo][1]}b/>{dentro}</{font[suo][1]}font>"
    quale = next((i for i, f in enumerate(font) if f[0] == nuovo), None)
    if quale is None:
        quale = len(font)
        st.x = st.x[:m.start()] + foglio._allungato(m, "fonts", nuovo, 1) + st.x[m.end():]
    st.grassetti.add(quale)
    i = _elemento("xf").match(testo).start(2)
    vestito = testo[:i] + _con(attr, fontId=quale, applyFont=1) + testo[i + len(attr):]
    for i, (t, _a) in enumerate(st.xf):
        if t == vestito:
            return i
    st.xf.append((vestito, _elemento("xf").match(vestito)[2]))
    st.formati.append(st.formati[s])
    st.nuovi.append(("xf", 0, vestito))
    return len(st.xf) - 1


def _come_gli_altri(libro: foglio._Libro) -> int:
    """Lo stile dei nomi delle colonne di una tabella che c'e' gia'; se non ne ha uno che si vede, il grassetto."""
    st = libro.stili
    for f in sorted(libro.fogli, key=lambda f: f.nascosto):
        if libro.zip.getinfo(f.pezzo).file_size > _DA_GUARDARE:
            continue
        try:
            for t in f.tabelle:
                for c in t.nomi if t.testa else ():
                    k = f.celle.get(t.testa, {}).get(c)
                    if k and f.piena(k) and st.vistoso(k[0]) and st.genere(k[0]) in ("", "testo"):
                        return k[0]
        except (foglio.cambia_parole.Errore, ValueError, KeyError, IndexError):   # un foglio strano: il suo vestito non serve
            continue
    return _in_grassetto(st, 0)


def _decimali(v) -> int | None:
    """Quante cifre dopo la virgola ha un numero senza il suo formato; None = non e' un numero, o il formato lo dice da solo (€, %)."""
    if isinstance(v, str):
        n = foglio._numero_detto(v)
        if not n or n[1]:
            return None
        v = n[0]
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return len(f"{v:.10f}".rstrip("0").partition(".")[2])


def _del_conto(libro: foglio._Libro, mie: dict[tuple[int, int], int], testo: str, nome: str, s: int) -> int:
    """Il formato di una formula: quello delle caselle che guarda."""
    st = libro.stili
    if "%" in nome:
        return st.con(s, "0.0%")
    if _STILE_CONTO.match(testo):
        return s
    for q in conti.riferimenti(testo):
        r1, c1 = min(q.r1, q.r2), min(q.c1, q.c2)
        altro = libro.per_nome.get(q.foglio(""))
        if altro is None:
            k = mie.get((r1, c1), 0)
        elif libro.zip.getinfo(altro.pezzo).file_size > _DA_GUARDARE:
            continue
        else:
            k = next((cc[c1][0] for r, cc in sorted(altro.celle.items()) if r >= r1 and c1 in cc and altro.piena(cc[c1]) and cc[c1][1] == "n"), 0) if r1 <= max(altro.celle, default=0) else 0
        if st.genere(k) == "numero":
            return st.con(s, st.codice(k))
    return s


def _vestite(libro: foglio._Libro, righe: list[list], testa: int) -> dict[tuple[int, int], int]:
    """{(riga, colonna): lo stile}, per le caselle che non vanno lasciate com'e' di solito."""
    st, mie = libro.stili, {}
    if not st.xf:
        return {}
    nomi, totali = righe[testa - 1] if testa else [], {r for r, valori in enumerate(righe, 1) if r > testa and _un_totale(valori)}
    dei_nomi, pesante = _come_gli_altri(libro) if testa else 0, _in_grassetto(st, 0) if totali or testa > 1 else 0
    for r, valori in enumerate(righe[:testa], 1):
        mie |= {(r, c): dei_nomi if r == testa else pesante for c, v in enumerate(valori, 1) if r == testa or str(v if v is not None else "").strip()}
    for c in range(1, max(map(len, righe)) + 1):
        cifre = [n for r in righe[testa:] if c <= len(r) and (n := _decimali(r[c - 1])) is not None]
        in_euro = any(isinstance(v, str) and (n := foglio._numero_detto(v)) and n[1] == "euro" for r in righe[testa:] if c <= len(r) for v in (r[c - 1],))
        coi_centesimi, formato = in_euro or bool(cifre) and 0 < max(cifre) <= 2, foglio._FORMATO["euro"] if in_euro else "#,##0.00"
        nome = str(nomi[c - 1] or "") if c <= len(nomi) else ""
        for r in range(testa + 1, len(righe) + 1):
            v = righe[r - 1][c - 1] if c <= len(righe[r - 1]) else None
            if v is None:
                continue
            s = pesante if r in totali else 0
            if foglio._formula_detta(v):
                s = st.con(s, formato) if coi_centesimi else _del_conto(libro, mie, str(v), nome, s)
            elif coi_centesimi and (_decimali(v) is not None or isinstance(v, str) and (n := foglio._numero_detto(v)) and n[1] == "euro"):
                s = st.con(s, formato)
            if s:
                mie[r, c] = s
    return mie


def _larghe(righe: list[list]) -> str:
    fuori = []
    for c in range(1, max(map(len, righe)) + 1):
        lunghi = [12 if foglio._formula_detta(v) else max(map(len, str(v).split("\n"))) + (3 if isinstance(v, (int, float)) else 0) for r in righe if c <= len(r) and (v := r[c - 1]) is not None and (len([x for x in r if x is not None]) > 1 or len(righe) == 1)]
        fuori.append(f'<col min="{c}" max="{c}" width="{min(60, max(9, round(max(lunghi, default=0) * 1.1 + 2)))}" customWidth="1"/>')
    return f"<cols>{''.join(fuori)}</cols>"


# ------------------------------------------------------------------ il foglio vuoto, dentro al libro

def _prima_della_fine(x: str, nome: str, che: str) -> str:
    """«che» in fondo a un elenco dell'XML."""
    fine = [m.start() for m in re.finditer(rf"</(?:[\w.-]++:)?+{nome}\s*+>", x)]
    if len(fine) != 1:
        raise Errore(f"dentro e' fatto in un modo che non conosco: {foglio._A_MANO}")
    return x[:fine[0]] + che + x[fine[0]:]


def _aggiunto(dati: bytes, libro: foglio._Libro, nome: str, righe: list[list], testa: int) -> bytes:
    """Lo stesso file con un foglio vuoto in fondo, gia' vestito."""
    strano = f"dentro e' fatto in un modo che non conosco: {foglio._A_MANO}"
    x, (cartella, _s, suo) = libro.testo(libro.pezzo), libro.pezzo.rpartition("/")
    radice, fogli = _segno("workbook").search(x), list(_segno("sheet").finditer(x))
    spazio = _attributi(radice[2]).get(f"xmlns:{radice[1][:-1]}" if radice[1] else "xmlns", "") if radice else ""
    legami, tipi = libro.vero(f"{cartella}/_rels/{suo}.rels"), libro.vero("[Content_Types].xml")
    if not spazio or not legami or not tipi:
        raise Errore(strano)
    # com'e' scritto un foglio che c'e' gia': quello nuovo si scrive uguale
    modello = next(f for f in reversed(libro.fogli))
    suo_id = next((i for i, (t, p) in libro.suoi.items() if t == "worksheet" and p == modello.pezzo), "")
    y = libro.testo(legami)
    legame = next((m for m in _segno("Relationship").finditer(y) if _attributi(m[2]).get("Id") == suo_id), None)
    riga = next((m for m in reversed(fogli) if foglio._suo(_attributi(m[2]), "id") == suo_id), None)
    prefisso = next((k.rpartition(":")[0] for k in _attributi(riga[2]) if k.endswith(":id")), "") if riga else ""
    numeri = [int(n) for m in fogli if (n := _attributi(m[2]).get("sheetId", "")).isdigit()]
    if not legame or not prefisso or len(numeri) != len(fogli) or max(numeri) >= 65534:
        raise Errore(strano)
    meta, li = _attributi(legame[2]).get("Target", ""), modello.pezzo.rpartition("/")[0]
    n = next(n for n in range(len(fogli) + 1, 100_000) if f"{li}/sheet{n}.xml".lower() not in libro.nomi)
    pezzo, visti = f"{li}/sheet{n}.xml", {_attributi(m[2]).get("Id", "").lower() for m in _segno("Relationship").finditer(y)}
    rid = next(f"rId{k}" for k in range(len(visti) + 1, 100_000) if f"rid{k}" not in visti)
    spazi = "".join(f' {k}="{v}"' for k, v in _attributi(riga[2]).items() if k.startswith("xmlns:"))   # qualche programma li dichiara su ogni foglio
    libro.metti(libro.pezzo, _prima_della_fine(x, "sheets", f"<{riga[1]}sheet{spazi}{_con('', name=nome, sheetId=max(numeri) + 1)} {prefisso}:id=\"{rid}\"/>"))
    libro.metti(legami, _prima_della_fine(y, "Relationships", f"<{legame[1]}Relationship{_con('', Id=rid, Type=_attributi(legame[2])['Type'], Target=meta.rpartition('/')[0] + '/' * ('/' in meta) + f'sheet{n}.xml')}/>"))
    z = libro.testo(tipi)
    suo_tipo = next((a["ContentType"] for m in _segno("Override").finditer(z) if libro.vero((a := _attributi(m[2])).get("PartName", "")) == modello.pezzo), "application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml")
    p = _segno("Types").search(z)[1]
    libro.metti(tipi, _prima_della_fine(z, "Types", f"<{p}Override{_con('', PartName='/' + pezzo, ContentType=suo_tipo)}/>"))
    mie, dentro = _vestite(libro, righe, testa) if righe else {}, []
    for r in sorted({r for r, _c in mie}):
        dentro.append(f'<row r="{r}">' + "".join(f'<c r="{lettera(c)}{r}" s="{s}"/>' for (q, c), s in sorted(mie.items()) if q == r) + "</row>") if len(mie) < 5000 or r <= testa else None
    if libro.stili.nuovi and libro.pezzo_stili:
        libro.metti(libro.pezzo_stili, libro.stili.scritto())
    nuovo = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<worksheet{_con("", xmlns=spazio)}><dimension ref="A1"/><sheetFormatPr defaultRowHeight="15"/>{_larghe(righe) if righe else ""}'
             f'<sheetData>{"".join(dentro)}</sheetData><pageMargins left="0.7" right="0.7" top="0.75" bottom="0.75" header="0.3" footer="0.3"/></worksheet>').encode()
    fuori = io.BytesIO(libro.richiuso())
    with zipfile.ZipFile(fuori, "a", zipfile.ZIP_DEFLATED) as f:
        f.writestr(pezzo, nuovo)
    _riguardato(libro, fuori.getvalue(), nome, pezzo)
    return fuori.getvalue()


def _ben_scritto(x: bytes) -> bool:
    """Un XML giusto, e coi prefissi tutti dichiarati."""
    try:
        expat.ParserCreate(namespace_separator=" ").Parse(x, True)
    except expat.ExpatError:
        return False
    return True


def _riguardato(libro: foglio._Libro, dati: bytes, nome: str, pezzo: str) -> None:
    """Riaperto da zero: tutti i pezzi di prima ci sono, quelli non toccati sono uguali, e di fogli ce n'e' uno in piu', in fondo."""
    try:
        dopo = foglio._Libro(dati)
        voci = {v.filename: v for v in dopo.voci}
        giusto = (list(voci) == [v.filename for v in libro.voci] + [pezzo] and dopo.zip.testzip() is None
                  and all((voci[v.filename].CRC, voci[v.filename].file_size) == (v.CRC, v.file_size) for v in libro.voci if v.filename not in libro.nuovi)
                  and all(_ben_scritto(dopo.zip.read(n)) for n in (*libro.nuovi, pezzo))
                  and [(f.nome, f.pezzo, f.nascosto) for f in dopo.fogli] == [(f.nome, f.pezzo, f.nascosto) for f in libro.fogli] + [(nome, pezzo, False)])
    except (Errore, zipfile.BadZipFile, zlib.error, KeyError, ValueError) as exc:
        raise Errore(foglio._NON_TORNA.format("il foglio nuovo")) from exc
    if not giusto:
        raise Errore(foglio._NON_TORNA.format("il foglio nuovo"))


def _coi_conti(libro: foglio._Libro, nome: str, righe: list[list], testa: int) -> list[list]:
    """Le formule coi nomi delle colonne («=Ha pagato-Gli toccava») diventano quelle con le caselle."""
    nomi, fogli = righe[testa - 1] if testa else [], (*libro.tutti, nome.lower())
    ultima = max((r for r, valori in enumerate(righe, 1) if r > testa and not _un_totale(valori)), default=len(righe))
    fuori = []
    for r, valori in enumerate(righe, 1):
        riga = []
        for c, v in enumerate(valori, 1):
            if foglio._formula_detta(v) and len(str(v)) < 2000:
                try:
                    v = "=" + foglio.formula_nuova(str(v), nomi, r, c, ultima, fogli, testa or 1).lstrip("=")
                except (Errore, ValueError, KeyError) as exc:
                    raise Errore(f"la formula «{str(v)[:120]}» non va: {exc}") from exc
            riga.append(v)
        fuori.append(riga)
    return fuori


def fai(dati: bytes, nome: str, a: dict) -> tuple[bytes, dict]:
    """Un foglio nuovo in fondo agli altri, con le sue righe; senza «righe» resta vuoto."""
    if not nome.lower().endswith(foglio.TIPI):
        raise Errore("so cambiare solo i fogli .xlsx e .xlsm: un altro tipo aprilo col suo programma e salvalo come .xlsx")
    detto = str(a.get("foglio") or "")
    if not (suo := il_nome(detto)):
        raise Errore("manca «foglio»: come si chiama il foglio nuovo")

    def fatto() -> tuple[bytes, dict]:
        libro = foglio._Libro(dati)
        x = libro.testo(libro.pezzo)
        if _vera((foglio._primo(x, "workbookProtection") or {}).get("lockStructure")):
            raise Errore("la struttura del file e' protetta da chi l'ha fatto, e un foglio nuovo non si puo' aggiungere: va tolta la protezione (Revisione, Proteggi cartella di lavoro), se se ne ha il permesso")
        if any(t == "vbaProject" for t, _p in libro.suoi.values()):
            raise Errore(f"ha dentro delle macro, e un foglio nuovo aggiunto da fuori le puo' rompere: {foglio._A_MANO}")
        righe, testa = _in_fila(a.get("righe"))
        if sum(map(len, righe)) > _CASELLE:
            raise Errore("sono troppe righe da scrivere insieme")
        if suo.lower() in libro.tutti:
            c_e = libro.per_nome.get(suo.lower())
            if not c_e or any(c_e.piena(k) for cc in c_e.celle.values() for k in cc.values()):
                raise Errore(f"il foglio «{c_e.nome if c_e else suo}» c'e' gia'" + (" (e' nascosto)" if c_e and c_e.nascosto else "") + ": per metterci altre righe usa che=\"aggiungi\", per cambiarne le caselle che=\"scrivi\"; se ne serve uno a parte, dagli un altro nome")
            pronto, vero = dati, c_e.nome   # c'e', ma e' vuoto: e' il suo
        else:
            righe = _coi_conti(libro, suo, righe, testa)
            pronto, vero = _aggiunto(dati, libro, suo, righe, testa), suo
        in_piu = {"nuovo": pronto is not dati, **({"chiamato": detto.strip()[:80]} if vero.lower() != " ".join(detto.split()).lower() else {})}
        if not righe:
            if pronto is dati:
                raise foglio.GiaCosi(f"il foglio «{vero}» c'e' gia', vuoto")
            return pronto, {"foglio": vero, "righe": [], "prima": [], "dopo": [], "nomi": [], **in_piu}
        dopo, r = foglio.fai(pronto, nome, {"che": "aggiungi", "foglio": vero, "righe": righe})
        r["nomi"] = [str(v) for v in righe[testa - 1] if v is not None] if testa else []
        if testa and testa < len(righe):   # si raccontano i dati: i nomi delle colonne si dicono una volta
            r["dopo"], r["righe"] = [x for n, x in zip(r["righe"], r["dopo"]) if n > testa], [n for n in r["righe"] if n > testa]
        return dopo, {**r, **in_piu}
    return foglio._al_sicuro(fatto)
