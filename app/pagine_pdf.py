"""Le pagine di un PDF, e i documenti che diventano PDF, sul computer dell'utente (25/12/2026).

«Dividi il contratto in pagine singole», «togli l'ultima», «mandami solo dalla 3 alla 5», «e' storto, giralo», «pesa troppo per la mail», «fanne delle foto», «mettimi la lettera in PDF»:
sono le cose che si fanno piu' spesso con un PDF, e chi non ha un programma apposta lo carica sul primo sito che trova, referti e contratti compresi. Qui si fanno sul computer:
- dividi(): una pagina per file, o solo quelle dette, o tutte tranne quelle; girate, se sono storte;
- alleggerisci(): le foto dentro si rimpiccioliscono, le parole restano parole;
- in_immagini(): ogni pagina una foto; le disegna il sistema (Windows, Mac) o poppler (Linux);
- in_pdf(): un Word, un Excel, una presentazione, col programma che c'e' su quel computer (LibreOffice, o Office), senza farlo vedere.
Quello di prima resta com'e'; i file nuovi si rileggono prima di dire «fatto», e se qualcosa va storto a meta' non resta niente.

Gira sul PC, da file_pc (azione «dividi») e da converti."""
from __future__ import annotations

import contextlib
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import file_pc, mani_file

Errore = file_pc.Errore
_I = re.IGNORECASE
DOCUMENTI = (".docx", ".docm", ".doc", ".odt", ".rtf", ".xlsx", ".xlsm", ".xls", ".ods", ".pptx", ".ppt", ".odp")
MASSIME = 2000        # pagine in una volta
CARTELLA_DA = 5       # da cinque file in su: in una cartella loro, non sparsi


def _leggi(p: Path):
    from pypdf import PdfReader
    try:
        letto = PdfReader(p)
        if letto.is_encrypted and not letto.decrypt(""):
            raise Errore(f"«{p.name}» e' protetto da una password: va aperto e salvato senza, dal suo programma. La password non chiederla.")
        len(letto.pages)
        return letto
    except (Errore, MemoryError):
        raise
    except Exception as exc:  # noqa: BLE001 - un PDF rovinato
        raise Errore(f"«{p.name}» non si lascia leggere ({type(exc).__name__}): forse e' rovinato, o non e' un PDF.") from exc


def _conta(n: int) -> str:
    return "1 pagina" if n == 1 else f"{n} pagine"


# ------------------------------------------------------------------ quali pagine

_UNA_PER_UNA = re.compile(r"(?:ognuna|ogni pagina|tutte|singol[ea]|una per (?:una|file)|una alla volta|each|all|every page|single|separat[ea]|1 per file|ogni 1)?")
_OGNI = re.compile(r"(?:ogni|a gruppi di|gruppi di|every|alle)?\s*(\d{1,4})\s*(?:pagine|pages?)?\s*(?:per file|per volta|alla volta|each|ciascuno|l'uno)?")
_FINO = r"(?:-|–|—|\.\.+|:|\ba(?:lla|l)?\b|\bto\b|\bbis\b|\bà\b|\bfino a(?:lla)?\b)"
_NUMERI = {"prima": 1, "primo": 1, "first": 1, "seconda": 2, "second": 2, "terza": 3, "third": 3, "quarta": 4, "quinta": 5, "sesta": 6, "settima": 7, "ottava": 8, "nona": 9, "decima": 10}


def _un_pezzo(t: str, quante: int) -> list[int]:
    t = re.sub(r"\b(?:pagin[ae]|pages?|dalla|dalle|dal|da|from|la|le|il|the|solo|only|numero|pag|pp?|n|l)\b\.?", " ", t).strip(" .")
    t = " ".join(t.split())
    if m := re.fullmatch(r"(prim|ultim|first|last)\w*(?: (\d{1,4}|due|tre|quattro|cinque|two|three))?", t):
        n = {"due": 2, "tre": 3, "quattro": 4, "cinque": 5, "two": 2, "three": 3}.get(m[2] or "", 0) or int(m[2] or 1)
        n = min(n, quante)
        return list(range(1, n + 1)) if m[1] in ("prim", "first") else list(range(quante - n + 1, quante + 1))
    if t in ("pari", "even"):
        return list(range(2, quante + 1, 2))
    if t in ("dispari", "odd"):
        return list(range(1, quante + 1, 2))
    if t in _NUMERI:
        return [_NUMERI[t]]
    t = re.sub(r"\b(?:fine|end|ultima|last)\b", str(quante), t)
    if m := re.fullmatch(rf"(\d{{1,5}})\s*(?:-|–|—|\.\.+|in poi|in avanti|onwards?|e seguenti|e successive|\+)", t):
        return list(range(int(m[1]), quante + 1)) if int(m[1]) <= quante else [int(m[1])]
    if m := re.fullmatch(rf"(?:-|–|—|fino a(?:lla)?|up to|until)\s*(\d{{1,5}})", t):
        return list(range(1, int(m[1]) + 1))
    if m := re.fullmatch(rf"(\d{{1,5}})\s*{_FINO}\s*(\d{{1,5}})", t):
        a, b = int(m[1]), int(m[2])
        if max(a, b) > quante:
            return [max(a, b)]
        return list(range(a, b + 1)) if a <= b else list(range(a, b - 1, -1))
    if re.fullmatch(r"\d{1,5}", t):
        return [int(t)]
    raise Errore(f"«pagine»: «{t[:60]}» non si capisce. Si scrive cosi': «3-5», «2, 7», «1-3; 4-6» (il «;» fa un altro file), «ogni 2», «ultima»; vuoto = un file per ogni pagina.")


def pagine_dette(detto, quante: int) -> list[list[int]]:
    """Un elenco di pagine per ogni file da fare. «» = una per una; «3-5» = un file solo; «1-3; 4-6» = due."""
    t = " ".join(str(detto or "").lower().replace("[", " ").replace("]", " ").replace("'", " ").replace("’", " ").split())
    if _UNA_PER_UNA.fullmatch(t):
        return [[k] for k in range(1, quante + 1)]
    if re.match(r"(?:ogni|a gruppi|gruppi|every)\b", t) and (m := _OGNI.fullmatch(t)) and int(m[1]):
        n = int(m[1])
        return [list(range(k, min(k + n, quante + 1))) for k in range(1, quante + 1, n)]
    gruppi = []
    for g in re.split(r"[;|\n]", t):
        pezzi = [x for x in re.split(r",|\s(?:e|ed|and|&|\+|und|y|et)\s", g) if x.strip()]
        if pezzi:
            gruppi.append([_un_pezzo(x, quante) for x in pezzi])
    if not gruppi:
        return [[k] for k in range(1, quante + 1)]
    if fuori := sorted({n for g in gruppi for x in g for n in x if not 1 <= n <= quante}):
        raise Errore(f"La pagina {fuori[-1]} non c'e': il PDF ha {_conta(quante)}.")
    if len(gruppi) == 1 and len(gruppi[0]) > 1 and all(len(x) > 1 for x in gruppi[0]) and sorted(n for x in gruppi[0] for n in x) == list(range(1, quante + 1)):
        return gruppi[0]   # «1-3, 4-6» di un PDF di sei pagine: due file, non lo stesso di prima
    return [[n for x in g for n in x] for g in gruppi]


def _si_legge(pagine: list[int]) -> str:
    """[3, 4, 5, 9] → «3-5, 9»."""
    fuori, i = [], 0
    while i < len(pagine):
        k = i
        while k + 1 < len(pagine) and pagine[k + 1] == pagine[k] + 1:
            k += 1
        fuori.append(str(pagine[i]) if k == i else f"{pagine[i]}-{pagine[k]}")
        i = k + 1
    return ", ".join(fuori)


def _giro(detto) -> int:
    """Di quanto girare, in senso orario. 0 = non l'ha chiesto."""
    t = str(detto if detto is not None else "").strip().lower()
    if t in ("", "0", "false", "no", "none"):
        return 0
    if re.search(r"sinistr|antiorari|left|counter", t):
        return 270
    if re.search(r"sottosopra|capovol|upside|180", t):
        return 180
    n = re.search(r"-?\d+", t)
    g = int(n[0]) % 360 if n else 90
    if g % 90:
        raise Errore("Si gira di 90, 180 o 270 gradi (90 = verso destra).")
    return g


# ------------------------------------------------------------------ scriverli

def _dove(a: dict, primo: Path) -> tuple[Path | None, str]:
    """(la cartella detta, il nome detto) da «in»: «Desktop», «Desktop/contratto breve.pdf»."""
    detto = str(a.get("in") or "").strip().strip("\"'«»")
    if not detto:
        return None, ""
    pezzi = re.split(r"[\\/](?=[^\\/]*$)", detto)
    if re.search(r"(?i)\.(?:pdf|jpe?g|png|webp|tiff?|bmp|gif)$", pezzi[-1]):
        return (file_pc.cartella(pezzi[0], creare=True) if len(pezzi) > 1 else primo.parent), pezzi[-1]
    return file_pc.cartella(detto, creare=True), ""


def _tutti_o_nessuno(giri: list, li: Path) -> list[Path]:
    """Ogni giro = (file da fare, chi lo scrive nel posto provvisorio, chi lo rilegge). Se uno non riesce, quelli gia' fatti si tolgono: mezzo lavoro non serve a nessuno."""
    nuove, fatti = file_pc._crea(li), []
    try:
        for q, scrivi, rileggi in giri:
            provvisorio = mani_file.provvisorio(q)
            try:
                scrivi(provvisorio)
                rileggi(provvisorio)
                fatti.append(mani_file.sposta(provvisorio, q)[0])
            finally:
                with contextlib.suppress(OSError):
                    provvisorio.unlink(missing_ok=True)
    except BaseException as exc:
        for q in fatti:
            with contextlib.suppress(OSError):
                q.unlink(missing_ok=True)
        file_pc._togli_vuote(nuove)
        if isinstance(exc, OSError):
            raise Errore("Non fatto: " + file_pc._spiega(exc, li)) from exc
        if isinstance(exc, MemoryError):
            raise Errore("E' troppo grande per la memoria di questo computer: fanne meno per volta.") from exc
        raise
    file_pc._segna({"che": "copia", "coppie": [("", str(q)) for q in fatti], "nuove": [str(x) for x in nuove], "detto": f"creat{'o' if len(fatti) == 1 else 'i'} {', '.join(file_pc.bella(q) for q in fatti[:3])}"})
    return fatti


def _con_tante_pagine(volute: int):
    def rileggi(q: Path) -> None:
        from pypdf import PdfReader
        venute = len(PdfReader(q).pages)
        if venute != volute:
            raise Errore(f"E' venuto con {_conta(venute)} invece di {volute}: non l'ho tenuto.")
    return rileggi


def _di_queste(letto, pagine: list[int], giro: int = 0, da_girare: set[int] = frozenset()):
    def scrivi(q: Path) -> None:
        from pypdf import PdfWriter
        nuovo = PdfWriter()
        nuovo.append(letto, pages=[n - 1 for n in pagine], import_outline=False)
        if giro:
            for n, pagina in zip(pagine, nuovo.pages):
                if n in da_girare:
                    pagina.rotate(giro)
        nuovo.write(q)
    return scrivi


def _sotto(o, nome: str):
    """Quello che in un pezzo di PDF sta sotto a quel nome. None = non c'e'."""
    x = o.get(nome) if hasattr(o, "get") else None
    return x.get_object() if x is not None else None


def _segno(o, crudo: bool = True) -> str:
    import hashlib
    dati = getattr(o, "_data", b"") if crudo else o.get_data() if hasattr(o, "get_data") else b""
    return hashlib.sha1(bytes(dati or b"")).hexdigest()


def _risorse(dove, giro: int = 0) -> list[str]:
    """Le immagini, i disegni (coi loro, uno dentro all'altro) e i caratteri: LibreOffice numera le lettere come vengono, e fra «1.270» e «1.280» le istruzioni sono le stesse e cambia solo il carattere."""
    fuori, risorse = [], _sotto(dove, "/Resources") if giro < 5 else None
    for _nome, o in sorted((_sotto(risorse, "/XObject") or {}).items())[:60]:
        fuori += [_segno(o.get_object()), *_risorse(o.get_object(), giro + 1)]
    for _nome, o in sorted((_sotto(risorse, "/Font") or {}).items())[:60]:
        for f in (o.get_object(), *(x.get_object() for x in _sotto(o.get_object(), "/DescendantFonts") or ())):
            di = _sotto(f, "/FontDescriptor") or {}
            fuori += [_segno(x) for x in (_sotto(f, "/ToUnicode"), *(_sotto(di, k) for k in sorted(di) if k.startswith("/FontFile"))) if x is not None]
    return fuori


def _sopra(o) -> tuple:
    """Quello che sta sopra alla pagina (il campo di un modulo, un timbro, una nota): dov'e', che cosa c'e' scritto, come si vede. Il valore puo' stare nel campo di cui fa parte."""
    valore, suo, giri = None, o, 0
    while suo is not None and valore is None and giri < 8:
        valore, suo, giri = _sotto(suo, "/V"), _sotto(suo, "/Parent"), giri + 1
    si_vede = _sotto(_sotto(o, "/AP"), "/N")
    if not hasattr(si_vede, "get_data"):   # una casella da spuntare ha un disegno per il si' e uno per il no
        si_vede = _sotto(si_vede, str(o.get("/AS")))
    return (str(o.get("/Subtype")), tuple(round(float(x), 1) for x in o.get("/Rect") or ()), _segno(valore, False) if hasattr(valore, "get_data") else str(valore), str(_sotto(o, "/Contents")), str(o.get("/AS")),
            str(_sotto(_sotto(o, "/A"), "/URI")), _segno(si_vede, False))


def _impronta(pagina) -> tuple:
    """Quello che c'e' in una pagina: le istruzioni, le immagini, i caratteri, la misura, com'e' girata. E quello che ci sta sopra: in un modulo compilato le parole stanno li' (1/1/2027: corretto «Ines Neri» in
    «Ines Nerini», la pagina sembrava la stessa e restava il PDF di prima)."""
    sopra = [_sopra(x.get_object()) for x in (_sotto(pagina, "/Annots") or ())[:2000]]
    return (tuple(round(float(x), 1) for x in pagina.mediabox), int(pagina.rotation or 0) % 360, _segno(pagina.get_contents(), False), *_risorse(pagina),
            *(x for x in sopra if x[0] != "/Link" or x[5] != "None"))   # il collegamento a un'altra pagina, dividendo, puo' sparire


def _c_e_gia(q: Path, letto, pagine: list[int]) -> bool:
    """Quel PDF c'e' gia', con quelle pagine: rifarlo lascerebbe «Anna Conti (2).pdf» accanto a uno uguale (1/1/2027)."""
    if not q.is_file() or len(pagine) > 60:
        return False
    try:
        di_la = _leggi(q).pages
        return len(di_la) == len(pagine) and all(_impronta(di_la[i]) == _impronta(letto.pages[n - 1]) for i, n in enumerate(pagine))
    except Exception:  # noqa: BLE001 - uno che non si legge non e' uguale
        return False


def dividi(a: dict) -> dict:
    """«file», «pagine» («» = una per file; «3-5»; «1-3; 4-6»; «ogni 2»), «togli»: tutte tranne quelle, «gira»: 90, 180, 270 (e «pagine» = quali girare), «in», «nomi»."""
    quali = [p for p in file_pc._quali(a, massimo=60) if p.is_file()]
    if altri := [p.name for p in quali if p.suffix.lower() != ".pdf"]:
        raise Errore(f"{file_pc._elenco(altri, 5)}: non e' un PDF. Si dividono solo i PDF.")
    if not quali:
        raise Errore("Di' quale PDF, in «file».")
    togli, giro = str(a.get("togli")).lower() in file_pc._SI, _giro(a.get("gira"))
    dove, nome = _dove(a, quali[0])
    nomi, giri, presi, detti, tutte = file_pc._elenco_di(a.get("nomi")), [], set(), [], 0
    lavori = []
    for p in quali:
        letto = _leggi(p)
        quante = len(letto.pages)
        tutte += quante
        if quante > MASSIME:
            raise Errore(f"«{p.name}» ha {quante} pagine: di' quali in «pagine».")
        gruppi = pagine_dette(a.get("pagine"), quante)
        if giro:
            girate = {n for g in gruppi for n in g}
            lavori.append((p, letto, [(list(range(1, quante + 1)), girate, "girato")]))
        elif togli:
            via = {n for g in gruppi for n in g} if str(a.get("pagine") or "").strip() else set()
            if not via:
                raise Errore("Di' quali togliere, in «pagine»: «2», «3-5», «ultima».")
            resta = [n for n in range(1, quante + 1) if n not in via]
            if not resta:
                raise Errore(f"«{p.name}» ha {_conta(quante)}: togliendole non resta niente.")
            lavori.append((p, letto, [(resta, set(), f"senza {'pagina' if len(via) == 1 else 'pagine'} {_si_legge(sorted(via))}")]))
        else:
            if quante == 1:
                raise Errore(f"«{p.name}» ha una pagina sola: non c'e' niente da dividere.")
            cifre = len(str(quante))
            lavori.append((p, letto, [(g, set(), f"pagina {g[0]:0{cifre}d}" if len(g) == 1 else f"pagine {_si_legge(g)}") for g in gruppi]))
    quanti = sum(len(x) for _p, _l, x in lavori)
    if nomi and len(nomi) != quanti:
        raise Errore(f"I nomi nuovi sono {len(nomi)} e i PDF da fare {quanti}.")
    li = dove or (quali[0].parent / file_pc._nome_buono(f"{quali[0].stem} (pagine)") if quanti >= CARTELLA_DA and not giro and not togli else None)
    if li is not None and dove is None:
        li = file_pc._libero(li)
    gia = []
    for p, letto, pezzi in lavori:
        for pagine, girate, come in pezzi:
            base = re.sub(r"(?i)\.pdf$", "", nomi[len(giri) + len(gia)] if nomi else nome if nome and quanti == 1 else f"{re.sub(r'(?i)[.]pdf$', '', nome) or p.stem} - {come}" if come.startswith("pagin") else f"{p.stem} ({come})")
            voluto = (li or p.parent) / (file_pc._nome_buono(base) + ".pdf")
            if not giro and voluto not in presi and voluto != p and _c_e_gia(voluto, letto, pagine):
                presi.add(voluto)
                gia.append(voluto)
                continue
            q = file_pc._libero(voluto, presi)
            presi.add(q)
            giri.append((q, _di_queste(letto, pagine, giro, girate), _con_tante_pagine(len(pagine))))
            detti.append((q, pagine))
    detto_gia = f" {len(gia)} c'era{'no' if len(gia) > 1 else ''} gia', ugual{'i' if len(gia) > 1 else 'e'}, e non {'li ho' if len(gia) > 1 else "l'ho"} rifatt{'i' if len(gia) > 1 else 'o'}: {file_pc._elenco([q.name for q in gia], 12)}." if gia else ""
    if not giri:
        return {"testo": f"FATTO: in {file_pc.bella(gia[0].parent)} non c'e' niente da rifare.{detto_gia}", "quanti": len(gia), "pdf": True, "file": [q.name for q in gia], "in": file_pc.bella(gia[0].parent), "no": 0}
    qui = giri[0][0].parent
    if a.get("prova"):
        return file_pc._anteprima("Girare" if giro else "Togliere pagine da" if togli else f"Dividere in {quanti} PDF", quali, qui, not qui.is_dir())
    fatti = _tutti_o_nessuno(giri, qui)
    dentro = ", ".join(f"«{q.name}» ({_si_legge(g) if len(g) < 60 else _conta(len(g))})" for q, (_v, g) in list(zip(fatti, detti))[:12])
    return {"testo": f"FATTO, controllato sul disco: {file_pc._quanti(len(fatti), 'PDF', 'PDF')} in {file_pc.bella(qui)}" + (f", da {_conta(tutte)}" if len(quali) == 1 else "") + f": {dentro}" + (f" e altri {len(fatti) - 12}" if len(fatti) > 12 else "") + "." + detto_gia
            + " Fra parentesi ci sono le pagine di prima. L'originale e' ancora al suo posto, intero.", "quanti": len(fatti) + len(gia), "pdf": True, "file": [q.name for q in (*gia, *fatti)], "in": file_pc.bella(qui), "no": 0}


# ------------------------------------------------------------------ piu' leggero

_PASSI = ((1900, 72), (1500, 60), (1200, 48), (900, 40))   # il lato piu' lungo di una foto dentro al PDF, e quanto e' fitta


def _piu_leggero(p: Path, q: Path, lato: int, quanto: int) -> None:
    from pypdf import PdfWriter
    nuovo = PdfWriter(clone_from=_leggi(p))
    gia = set()
    for pagina in nuovo.pages:
        with contextlib.suppress(Exception):   # una pagina coi comandi fatti male si lascia com'e'
            pagina.compress_content_streams()
        try:
            immagini = list(pagina.images)
        except Exception:  # noqa: BLE001 - un'immagine di un tipo che pypdf non apre
            continue
        for im in immagini:
            rif = getattr(im, "indirect_reference", None)
            if rif is None or rif.idnum in gia:
                continue
            gia.add(rif.idnum)
            with contextlib.suppress(Exception):
                oggetto, foto = rif.get_object(), im.image
                if "/SMask" in oggetto or "/Mask" in oggetto or foto is None or foto.mode not in ("RGB", "L") or max(foto.size) < 500:
                    continue   # col trasparente diventerebbe nera; quelle piccole non pesano
                prima = len(oggetto._data) if hasattr(oggetto, "_data") else 0
                piccola = foto.copy()
                piccola.thumbnail((lato, lato))
                vecchia = dict(oggetto), getattr(oggetto, "_data", None)
                im.replace(piccola, quality=quanto)
                dopo = rif.get_object()
                if prima and len(getattr(dopo, "_data", b"")) >= prima:   # era gia' piu' leggera: si rimette
                    dopo.clear()
                    dopo.update(vecchia[0])
                    dopo._data = vecchia[1]
    with contextlib.suppress(Exception):
        nuovo.compress_identical_objects(remove_identicals=True, remove_orphans=True)
    nuovo.write(q)


def alleggerisci(quali: list[Path], a: dict) -> dict:
    """Lo stesso PDF che pesa meno. «lato»: quanto grandi al massimo le foto dentro; «peso»: megabyte che non deve superare."""
    dove, nome = _dove(a, quali[0])
    chiesti = float(a["peso"]) * 1024 ** 2 if re.fullmatch(r"\d{1,4}(?:\.\d+)?", str(a.get("peso") or "")) else 0
    lato = int(a["lato"]) if str(a.get("lato") or "").isdigit() else 0
    if a.get("prova"):
        return file_pc._anteprima("Alleggerire", quali, dove or quali[0].parent)
    fatti, gia, righe = [], [], []
    for p in quali:
        era, volute = p.stat().st_size, len(_leggi(p).pages)
        q = file_pc._libero((dove or p.parent) / (file_pc._nome_buono(re.sub(r"(?i)\.pdf$", "", nome) if nome and len(quali) == 1 else f"{p.stem} (leggero)") + ".pdf"))
        with tempfile.TemporaryDirectory(prefix="jack-leggero-", ignore_cleanup_errors=True) as cassetto:
            migliore = None
            for k, (grande, fitta) in enumerate(((lato, 62),) if lato else _PASSI if chiesti else _PASSI[1:2]):
                prova = Path(cassetto) / f"{k}.pdf"
                _piu_leggero(p, prova, grande, fitta)
                if prova.stat().st_size < era * 0.95 and (migliore is None or prova.stat().st_size < migliore.stat().st_size):
                    migliore = prova
                if not chiesti or prova.stat().st_size <= chiesti:
                    break
            if migliore is None:
                gia.append(p.name)
                continue
            fatti += _tutti_o_nessuno([(q, lambda x, m=migliore: shutil.copyfile(m, x), _con_tante_pagine(volute))], q.parent)
        ora = fatti[-1].stat().st_size
        righe.append(f"«{fatti[-1].name}» da {file_pc._peso(era)} a {file_pc._peso(ora)}" + (f", ma piu' di {a['peso']} MB: di piu' non si puo' senza rovinare le pagine; si puo' dividerlo in due" if chiesti and ora > chiesti else ""))
    if not fatti:
        return {"testo": f"{file_pc._elenco(gia, 5)}: e' gia' leggero, dentro non ci sono foto grandi da rimpicciolire. Non ho fatto nessun file nuovo." + (" Se deve pesare meno si puo' dividere: azione «dividi»." if chiesti else ""), "quanti": 0, "gia": True, "file": [], "in": file_pc.bella(quali[0].parent), "no": 0}
    return {"testo": f"FATTO, controllato sul disco, in {file_pc.bella(fatti[0].parent)}: {'; '.join(righe)}." + (f" {file_pc._elenco(gia, 5)} era gia' leggero." if gia else "") + " L'originale e' ancora al suo posto.",
            "quanti": len(fatti), "pdf": True, "file": [q.name for q in fatti], "in": file_pc.bella(fatti[0].parent), "no": 0}


# ------------------------------------------------------------------ una foto per pagina

def _disegna_mac(p: Path, dove: Path) -> None:
    import Quartz
    from CoreFoundation import CFURLCreateFromFileSystemRepresentation
    da = str(p).encode()
    doc = Quartz.CGPDFDocumentCreateWithURL(CFURLCreateFromFileSystemRepresentation(None, da, len(da), False))
    if doc is None:
        raise Errore(f"«{p.name}» non si legge come PDF (rovinato, o con una password).")
    for i in range(1, Quartz.CGPDFDocumentGetNumberOfPages(doc) + 1):
        pagina = Quartz.CGPDFDocumentGetPage(doc, i)
        carta, girata = Quartz.CGPDFPageGetBoxRect(pagina, Quartz.kCGPDFCropBox), Quartz.CGPDFPageGetRotationAngle(pagina) % 180
        larga, alta = (carta.size.height, carta.size.width) if girata else (carta.size.width, carta.size.height)
        quanto = min(200 / 72, 5000 / max(larga, alta, 1))
        w, h = max(1, round(larga * quanto)), max(1, round(alta * quanto))
        foglio = Quartz.CGBitmapContextCreate(None, w, h, 8, 0, Quartz.CGColorSpaceCreateDeviceRGB(), Quartz.kCGImageAlphaNoneSkipLast)
        Quartz.CGContextSetRGBFillColor(foglio, 1, 1, 1, 1)
        Quartz.CGContextFillRect(foglio, Quartz.CGRectMake(0, 0, w, h))
        Quartz.CGContextScaleCTM(foglio, quanto, quanto)
        Quartz.CGContextConcatCTM(foglio, Quartz.CGPDFPageGetDrawingTransform(pagina, Quartz.kCGPDFCropBox, Quartz.CGRectMake(0, 0, larga, alta), 0, True))
        Quartz.CGContextDrawPDFPage(foglio, pagina)
        a = str(dove / f"{i:05d}.png").encode()
        uscita = Quartz.CGImageDestinationCreateWithURL(CFURLCreateFromFileSystemRepresentation(None, a, len(a), False), "public.png", 1, None)
        Quartz.CGImageDestinationAddImage(uscita, Quartz.CGBitmapContextCreateImage(foglio), None)
        Quartz.CGImageDestinationFinalize(uscita)


def _disegna(p: Path, dove: Path) -> list[Path]:
    """Le pagine di un PDF, disegnate dal sistema: una immagine per pagina, nell'ordine."""
    if file_pc.WINDOWS:
        from . import stampa
        stampa._pdf(p, str(dove))
    elif file_pc.SU_MAC:
        _disegna_mac(p, dove)
    else:
        chi = shutil.which("pdftoppm")
        if not chi:
            raise Errore("Su questo computer manca «poppler», che disegna le pagine dei PDF: si installa con «sudo apt install poppler-utils» (o il gestore dei programmi). Dillo all'utente.")
        r = subprocess.run([chi, "-r", "200", "-png", str(p), str(dove / "p")], capture_output=True, timeout=300)
        if r.returncode:
            raise Errore(f"«{p.name}» non si legge come PDF (rovinato, o con una password).")
    return sorted(dove.glob("*.png"))


def in_immagini(quali: list[Path], formato: str, a: dict) -> dict:
    """Ogni pagina di un PDF in una foto: «contratto - pagina 1.jpg»."""
    from PIL import Image

    from . import converti
    tipo, est = converti.FORMATI[formato]
    dove, nome = _dove(a, quali[0])
    lette = [(p, len(_leggi(p).pages)) for p in quali]
    quante = sum(n for _p, n in lette)
    if quante > 500:
        raise Errore(f"Sono {quante} pagine: prima dividi il PDF, o di' quali servono.")
    li = dove or (file_pc._libero(quali[0].parent / file_pc._nome_buono(f"{quali[0].stem} (immagini)")) if quante >= CARTELLA_DA else quali[0].parent)
    if a.get("prova"):
        return file_pc._anteprima(f"Fare {file_pc._quanti(quante, 'immagine', 'immagini')} {formato.upper()} dalle pagine di", quali, li, not li.is_dir())
    lato = int(a["lato"]) if str(a.get("lato") or "").isdigit() else 0
    with tempfile.TemporaryDirectory(prefix="jack-pagine-", ignore_cleanup_errors=True) as cassetto:
        giri, presi = [], set()
        for k, (p, n) in enumerate(lette):
            suo = Path(cassetto) / str(k)
            suo.mkdir()
            pagine = _disegna(p, suo)
            if len(pagine) != n:
                raise Errore(f"«{p.name}» ha {_conta(n)} e ne sono venute {len(pagine)}: non ho tenuto niente.")
            base = re.sub(r"\.[A-Za-z]{2,5}$", "", nome) if nome else p.stem
            for i, pagina in enumerate(pagine, 1):
                q = file_pc._libero(li / (file_pc._nome_buono(base if n == 1 else f"{base} - pagina {i:0{len(str(n))}d}") + est), presi)
                presi.add(q)

                def scrivi(x: Path, pagina=pagina) -> None:
                    with Image.open(pagina) as im:
                        im = im.convert("RGB")
                        if lato:
                            im.thumbnail((lato, lato))
                        im.save(x, tipo, **({"quality": 90} if tipo in ("JPEG", "WEBP") else {}))

                def rileggi(x: Path) -> None:
                    with Image.open(x) as im:
                        im.verify()
                giri.append((q, scrivi, rileggi))
        fatti = _tutti_o_nessuno(giri, li)
    return {"testo": f"FATTO, controllato sul disco: {file_pc._quanti(len(fatti), 'immagine', 'immagini')} {formato.upper()} in {file_pc.bella(li)}, una per pagina: {file_pc._elenco([q.name for q in fatti])}. Il PDF e' ancora al suo posto.",
            "quanti": len(fatti), "file": [q.name for q in fatti], "in": file_pc.bella(li), "no": 0}


# ------------------------------------------------------------------ un documento in PDF

_OFFICE = r"""$ErrorActionPreference='Stop';$da=$env:JACK_DA;$a=$env:JACK_A
switch($env:JACK_CHE){
'word'{$w=New-Object -ComObject Word.Application;try{$w.Visible=$false;$w.DisplayAlerts=0;$w.AutomationSecurity=3;$d=$w.Documents.Open($da,$false,$true,$false);$d.ExportAsFixedFormat($a,17);$d.Close(0)}finally{$w.Quit(0)}}
'excel'{$x=New-Object -ComObject Excel.Application;try{$x.Visible=$false;$x.DisplayAlerts=$false;$x.AutomationSecurity=3;$b=$x.Workbooks.Open($da,0,$true);$b.ExportAsFixedFormat(0,$a);$b.Close($false)}finally{$x.Quit()}}
'pagine'{$p=New-Object -ComObject PowerPoint.Application;try{$p.AutomationSecurity=3;$s=$p.Presentations.Open($da,-1,0,0);$s.SaveAs($a,32);$s.Close()}finally{if($p.Presentations.Count -eq 0){$p.Quit()}}}}"""
_CHE = {".xls": "excel", ".ods": "excel", ".ppt": "pagine", ".odp": "pagine"}


def _libreoffice() -> str:
    """Dove sta LibreOffice, se c'e'."""
    posti = ([os.path.join(os.environ.get(v, "") or "-", "LibreOffice", "program", "soffice.exe") for v in ("ProgramFiles", "ProgramFiles(x86)")] if file_pc.WINDOWS
             else ["/Applications/LibreOffice.app/Contents/MacOS/soffice"] if file_pc.SU_MAC else [])
    return shutil.which("soffice") or shutil.which("libreoffice") or next((p for p in posti if os.path.isfile(p)), "")


def _con_libreoffice(chi: str, p: Path, q: Path) -> bool:
    with tempfile.TemporaryDirectory(prefix="jack-ufficio-", ignore_cleanup_errors=True) as cassetto:
        copia = Path(cassetto) / f"documento{p.suffix.lower()}"   # aperto anche dall'utente, o con un nome strano: si lavora su una copia
        shutil.copyfile(p, copia)
        casa = (Path(cassetto) / "casa").as_uri()   # un profilo suo: con LibreOffice gia' aperto l'altro non partiva
        try:
            subprocess.run([chi, f"-env:UserInstallation={casa}", "--headless", "--norestore", "--convert-to", "pdf", "--outdir", cassetto, str(copia)],
                           capture_output=True, timeout=180, creationflags=0x08000000 if file_pc.WINDOWS else 0)
        except (OSError, subprocess.TimeoutExpired):
            return False
        fatto = Path(cassetto) / "documento.pdf"
        if not fatto.is_file() or fatto.stat().st_size < 200:
            return False
        shutil.copyfile(fatto, q)
        return True


def _con_office(p: Path, q: Path) -> bool:
    che = _CHE.get(p.suffix.lower()) or ("excel" if p.suffix.lower().startswith(".xl") else "pagine" if p.suffix.lower().startswith(".pp") else "word")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", _OFFICE], capture_output=True, timeout=180,
                           env={**os.environ, "JACK_DA": str(p), "JACK_A": str(q), "JACK_CHE": che}, creationflags=0x08000000)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return r.returncode == 0 and q.is_file() and q.stat().st_size > 200


def _fai_il_pdf(p: Path, q: Path) -> None:
    """Prima il programma con cui e' nato (Office, su Windows), che lo impagina come lo vede l'utente; se non c'e', LibreOffice."""
    chi = _libreoffice()
    if file_pc.WINDOWS and p.suffix.lower() not in (".odt", ".ods", ".odp") and _con_office(p, q):
        return
    if chi and _con_libreoffice(chi, p, q):
        return
    raise Errore(f"«{p.name}»: su questo computer non c'e' un programma che lo mette in PDF da solo (Office o LibreOffice). Aprilo con pc_apri e salvalo in PDF da li' («File», «Esporta» o «Salva con nome»).")


def in_pdf(quali: list[Path], a: dict) -> dict:
    """Ogni documento nel suo PDF, accanto o dove ha detto l'utente."""
    dove, nome = _dove(a, quali[0])
    nomi = file_pc._elenco_di(a.get("nomi"))
    if a.get("prova"):
        return file_pc._anteprima("Fare il PDF di", quali, dove or quali[0].parent)
    giri, presi = [], set()
    for k, p in enumerate(quali):
        base = nome if nome and len(quali) == 1 else nomi[k] if len(nomi) == len(quali) else p.stem
        q = file_pc._libero((dove or p.parent) / (file_pc._nome_buono(re.sub(r"(?i)\.pdf$", "", base)) + ".pdf"), presi)
        presi.add(q)
        giri.append((q, lambda x, p=p: _fai_il_pdf(p, x), lambda x: _leggi(x)))
    fatti = _tutti_o_nessuno(giri, giri[0][0].parent)
    detti = ", ".join(f"«{q.name}» ({_conta(len(_leggi(q).pages))}, {file_pc._peso(q.stat().st_size)})" for q in fatti[:12])
    return {"testo": f"FATTO, controllato sul disco, in {file_pc.bella(fatti[0].parent)}: {detti}. L'originale e' ancora al suo posto.", "quanti": len(fatti), "pdf": True, "file": [q.name for q in fatti], "in": file_pc.bella(fatti[0].parent), "no": 0}
