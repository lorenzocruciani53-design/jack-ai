"""Che cosa c'e' scritto in una foto, in una schermata salvata o in una scansione, senza aprirla sullo schermo (26/12/2026).

Lo scontrino fotografato, la prenotazione salvata come schermata, la bolla passata allo scanner: «leggi» rispondeva «e' una foto, aprila e leggila sullo schermo», una per volta. Le legge
il lettore che Windows e il Mac hanno gia' dentro (su Linux tesseract), sul PC dell'utente: al server partono solo le parole, la foto no.

Sta nel programma del PC (file_pc.leggi). Le righe si rimettono insieme com'erano: in uno scontrino il nome e il prezzo sono lontani, e il lettore li da' separati.
"""
from __future__ import annotations

import io
import re
import statistics
import tempfile
import time
from pathlib import Path

TIPI = frozenset("png jpg jpeg webp bmp gif tif tiff heic heif".split())
PAGINE = 12        # di una scansione lunga si leggono le prime: una pagina costa circa un secondo
MUTE = 6           # le pagine passate nello scanner in mezzo a quelle scritte
FOTO_INSIEME = 8   # in una cartella letta tutta: oltre sono le foto delle vacanze, non dei documenti
_POCHE = 12        # lettere: meno di cosi' puo' essere girata di lato
_LATO, _LATO_PROVA = 3200, 1600
_ALTA = 26         # punti: quanto devono essere alte le parole. Il lettore di Windows quelle troppo grandi le salta: di uno scontrino fotografato da vicino mancava proprio il totale


class NonLetta(Exception):
    """Non si puo' leggere da qui: il motivo, da dire a Jack."""


def e_foto(nome) -> bool:
    return str(nome).rpartition(".")[2].lower() in TIPI


def senza_parole(quale) -> bool:
    """Un PDF (il percorso, o i suoi byte) fatto di sole immagini, com'esce dallo scanner: in nessuna pagina c'e' una parola scritta."""
    from pypdf import PdfReader
    try:
        letto = PdfReader(io.BytesIO(quale) if isinstance(quale, bytes) else quale)
        if letto.is_encrypted and not letto.decrypt(""):
            return False
        pagine = letto.pages[:PAGINE]
        # certi scanner i caratteri li dichiarano e non li usano: conta se c'e' scritto qualcosa. Di un documento normale basta la prima pagina
        return bool(len(pagine)) and not any((p.extract_text() or "").strip() for p in pagine if _caratteri(p.get("/Resources")))
    except Exception:  # noqa: BLE001 - un PDF fatto male: lo dira' chi ne legge le parole
        return False


def pagine_mute(p: Path, entro: float = 0) -> dict[str, str]:
    """Un PDF scritto, con dentro qualche pagina passata nello scanner (il contratto, e in fondo il documento firmato): {numero di pagina: che cosa c'e' scritto}, solo di quelle.
    {} = non ce ne sono, o qui non si possono leggere: il server lo dice lo stesso (attachments.pagine_mute)."""
    from pypdf import PdfReader, PdfWriter
    try:
        letto = PdfReader(p)
        if letto.is_encrypted and not letto.decrypt(""):
            return {}
        quali = [n for n, pagina in enumerate(letto.pages[:120], 1) if _figure_grandi(pagina.get("/Resources")) and not (_caratteri(pagina.get("/Resources")) and (pagina.extract_text() or "").strip())][:MUTE]
        if not quali:
            return {}
        with tempfile.TemporaryDirectory(prefix="jack-scritte-", ignore_cleanup_errors=True) as cassetto:
            solo, q, fuori = PdfWriter(), Path(cassetto) / "mute.pdf", {}
            for n in quali:
                solo.add_page(letto.pages[n - 1])
            solo.write(q)
            for n, im in zip(quali, _fogli(q, Path(cassetto) / "fogli")):
                if entro and time.monotonic() > entro:
                    break
                fuori[str(n)] = _una(im)
            return {n: t for n, t in fuori.items() if t.strip()}
    except Exception:  # noqa: BLE001 - manca il lettore, o il PDF e' fatto male: le altre pagine si leggono lo stesso
        return {}


def _figure_grandi(risorse, livello: int = 0) -> int:
    """Quante figure grandi ha la pagina (la foto di un foglio, e non un logo o una firma)."""
    r = risorse.get_object() if hasattr(risorse, "get_object") else risorse
    dentro = [x.get_object() for x in r["/XObject"].get_object().values()] if r and livello <= 2 and r.get("/XObject") else []
    return sum(int(x.get("/Width") or 0) * int(x.get("/Height") or 0) >= 150_000 if x.get("/Subtype") == "/Image" else _figure_grandi(x.get("/Resources"), livello + 1) for x in dentro)


def _fogli(q: Path, dove: Path):
    """Le pagine di un PDF come foto, nell'ordine. Le disegna il sistema; dove non puo' (un Linux senza «poppler») si prende la scansione che sta dentro a ogni pagina."""
    from PIL import Image

    from . import pagine_pdf
    dove.mkdir()
    try:
        return (_bianca(Image.open(x)) for x in pagine_pdf._disegna(q, dove))
    except Exception:  # noqa: BLE001 - manca il programma che le disegna
        from pypdf import PdfReader
        pagine = PdfReader(q).pages
        if not len(pagine) or any(_figure_grandi(p.get("/Resources")) != 1 for p in pagine):   # a strisce, o senza una scansione: le figure da sole non dicono tutto
            raise
        prima = _la_scansione(pagine[0])
        return (prima if i == 0 else _la_scansione(p, "bianca") for i, p in enumerate(pagine))


def _la_scansione(pagina, se_no: str = ""):
    from PIL import Image
    try:
        im = max((x.image for x in pagina.images if x.image), key=lambda x: x.width * x.height)
        return _bianca(im.rotate(-pagina.rotation, expand=True) if pagina.rotation % 360 else im)
    except Exception:  # noqa: BLE001 - di un tipo che qui non si apre
        if not se_no:
            raise
        return Image.new("L", (400, 400), "white")


_NOTA_MUTE = re.compile(r"(?:La pagina|Le pagine) (?P<n>\d[\d, …]{0,200}?) (?:e' un'immagine|sono immagini)[^.\n]{0,160}\.")


def con_le_pagine(testo: str, nota: str, lette: dict) -> tuple[str, str]:
    """Sul server: le parole delle pagine passate nello scanner tornano al loro posto, e la nota non dice piu' che mancano."""
    messe = []
    for n, parole in sorted(((int(k), str(v)) for k, v in lette.items() if str(k).isdigit() and str(v).strip()), key=lambda x: x[0]):
        testata = f"[Pagina {n}]"
        if testata in testo:
            testo = testo.replace(testata, f"[Pagina {n}, letta dall'immagine]\n{parole.strip()}", 1)
            messe.append(n)
    if not messe:
        return testo, nota
    from . import attachments
    if m := _NOTA_MUTE.search(nota):
        restano = [n for n in map(int, re.findall(r"\d+", m["n"])) if n not in messe]
        nota = (nota[:m.start()] + (attachments.pagine_mute(restano) if restano else "") + nota[m.end():]).strip()
    return testo, " ".join(x for x in (nota, f"{'La pagina' if len(messe) == 1 else 'Le pagine'} {', '.join(map(str, messe))} {'era una scansione, letta' if len(messe) == 1 else 'erano scansioni, lette'} dall'immagine: "
                                       "qualche lettera o cifra puo' essere sbagliata") if x)


def _caratteri(risorse, livello: int = 0) -> bool:
    r = risorse.get_object() if hasattr(risorse, "get_object") else risorse
    if not r or livello > 3:
        return False
    if (f := r.get("/Font")) and f.get_object():
        return True
    dentro = r.get("/XObject")
    return any(_caratteri(x.get_object().get("/Resources"), livello + 1) for x in (dentro.get_object().values() if dentro else ()))


def testo(p: Path, entro: float = 0) -> str:
    """Le parole della foto, o della scansione pagina per pagina. "" = non ci si legge niente. entro: l'ora (time.monotonic) in cui smettere, quando dietro ce ne sono altre."""
    with tempfile.TemporaryDirectory(prefix="jack-scritte-", ignore_cleanup_errors=True) as cassetto:
        try:
            pagine, tutte = _pagine(p, Path(cassetto))
        except NonLetta:
            raise
        except Exception as exc:  # noqa: BLE001 - rovinata, protetta, di un tipo che qui non si apre: il motivo e' gia' scritto per l'utente
            raise NonLetta(str(exc) or type(exc).__name__) from exc
        lette = []
        for im in pagine:
            lette.append(_una(im, gira=not entro or entro - time.monotonic() > 20))
            if entro and time.monotonic() > entro:
                break
    if not any(lette):
        return ""
    if len(lette) == tutte == 1:
        return lette[0]
    return "\n".join(f"[Pagina {i}]\n{t}" for i, t in enumerate(lette, 1)) + (f"\n[Lette le prime {len(lette)} pagine su {tutte}]" if tutte > len(lette) else "")


def _pagine(p: Path, cassetto: Path):
    from PIL import Image, ImageSequence

    from . import converti, pagine_pdf
    if p.suffix.lower() == ".pdf":
        tutte, q = len((letto := pagine_pdf._leggi(p)).pages), p
        if tutte > PAGINE:
            from pypdf import PdfWriter
            corto, q = PdfWriter(), cassetto / "prime.pdf"
            for pagina in letto.pages[:PAGINE]:
                corto.add_page(pagina)
            corto.write(q)
        return _fogli(q, cassetto / "fogli"), tutte
    if p.suffix.lower() in (".tif", ".tiff"):   # il fax, o lo scanner: una pagina per foglio
        im = Image.open(p)
        if (tutte := int(getattr(im, "n_frames", 1) or 1)) > 1:
            return (_bianca(f) for f, _ in zip(ImageSequence.Iterator(im), range(PAGINE))), tutte
    return iter([_bianca(converti._apri(p, cassetto))]), 1


def _bianca(im):
    """Quello che e' trasparente si vede bianco: nero su trasparente, per il lettore, sarebbe nero su nero."""
    from PIL import Image
    if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info:
        im = im.convert("RGBA")
        sotto = Image.new("RGBA", im.size, "white")
        return Image.alpha_composite(sotto, im).convert("RGB")
    return im if im.mode in ("RGB", "L") else im.convert("RGB")


def _una(im, gira: bool = True) -> str:
    dritta = _leggi(im)
    if _lettere(dritta) >= _POCHE or not gira:
        return "\n".join(in_righe(dritta))
    piccola = im.copy()
    piccola.thumbnail((_LATO_PROVA, _LATO_PROVA))
    girate = {g: _lettere(_a_misura(piccola.rotate(g, expand=True), 1.0)) for g in (90, 270, 180)}   # il foglio messo di lato nello scanner
    come = max(girate, key=girate.get)
    return "\n".join(in_righe(_leggi(im.rotate(come, expand=True)) if girate[come] >= max(_POCHE, 3 * _lettere(dritta)) else dritta))


def _lettere(gruppi: list[list[tuple]]) -> int:
    return sum(len(p) for g in gruppi for v in g for p in re.findall(r"[^\W\d_]{3,}|\d+", v[0]))


def _leggi(im) -> list[list[tuple]]:
    """I gruppi di parole, coi loro posti. Una prima lettura dice quanto sono alte le lettere; se per il lettore sono troppo grandi, o troppo piccole, una seconda alla misura giusta."""
    lato = max(im.size)
    come = min(2.0, _LATO_PROVA / lato)
    prima = _a_misura(im, come)
    alte = [v[4] * come for g in prima for v in g if len(v[0]) > 1]
    giusta = min(come * _ALTA / max(4.0, statistics.median(alte)) if len(alte) >= 3 else 2 * come, 3.0, _LATO / lato)
    return prima if 0.75 < giusta / come < 1.35 else _insieme(prima, _a_misura(im, giusta))


def _a_misura(im, quanto: float) -> list[list[tuple]]:
    from . import pc_testo
    if quanto < 0.98:
        im, intera = im.resize((max(1, round(im.width * quanto)), max(1, round(im.height * quanto))), reducing_gap=3.0), im.width
    else:
        intera = im.width
    try:
        gruppi, f = pc_testo._gruppi(im, max(1.0, quanto))
    except pc_testo.NonLetto as exc:
        raise NonLetta(str(exc)) from exc
    f *= im.width / intera
    return [[(t, x / f, y / f, w / f, h / f) for t, x, y, w, h in g] for g in gruppi]


def _insieme(a: list[list[tuple]], b: list[list[tuple]]) -> list[list[tuple]]:
    """La lettura che ha visto di piu', coi pezzi che ha visto solo l'altra: il titolo enorme e la riga scritta piccola non si leggono alla stessa misura."""
    if _lettere(b) > _lettere(a):
        a, b = b, a
    zona = lambda g: (min(v[1] for v in g), min(v[2] for v in g), max(v[1] + v[3] for v in g), max(v[2] + v[4] for v in g))  # noqa: E731
    fuori = [g for g in a if g]
    for g in (g for g in b if g and _lettere([g]) >= 2):
        x0, y0, x1, y1 = zona(g)
        sotto = [q for q in fuori if (z := zona(q)) and min(x1, z[2]) - max(x0, z[0]) > 0 and min(y1, z[3]) - max(y0, z[1]) > 0.3 * min(y1 - y0, z[3] - z[1])]
        if not sotto or _lettere([g]) > 1.3 * _lettere(sotto):
            fuori = [q for q in fuori if q not in sotto] + [g]
    return fuori


def in_righe(gruppi: list[list[tuple]]) -> list[str]:
    """Le parole rimesse sulla loro riga, anche se la foto e' un po' storta: «Pane» a sinistra e «2,50» a destra sono la stessa riga dello scontrino."""
    gruppi = [g for g in gruppi if g]
    if not gruppi:
        return []
    mezzo = lambda v: v[2] + v[4] / 2  # noqa: E731
    for quanto in (4, 2):   # dalle righe lunghe si capisce meglio; uno scontrino ha solo nomi corti
        storte = [(mezzo(g[-1]) - mezzo(g[0])) / (g[-1][1] - g[0][1]) for g in gruppi if len(g) > 1 and g[-1][1] - g[0][1] > quanto * g[0][4]]
        if len(storte) >= 3:
            break
    pende = statistics.median(storte) if len(storte) >= 3 else 0.0
    pezzi = []
    for g in gruppi:
        x0, x1 = min(v[1] for v in g), max(v[1] + v[3] for v in g)
        alta = statistics.median(v[4] for v in g)
        pezzi.append((statistics.median(mezzo(v) - pende * v[1] for v in g), alta, x0, x1, " ".join(v[0] for v in g)))
    righe: list[list[tuple]] = []
    for p in sorted(pezzi):
        ultima = righe[-1] if righe else None
        if ultima and abs(p[0] - statistics.mean(q[0] for q in ultima)) < 0.5 * min(p[1], statistics.median(q[1] for q in ultima)) and all(p[2] >= q[3] - 1 or p[3] <= q[2] + 1 for q in ultima):
            ultima.append(p)
        else:
            righe.append([p])
    return ["   ".join(q[4] for q in sorted(r, key=lambda q: q[2])) for r in righe]
