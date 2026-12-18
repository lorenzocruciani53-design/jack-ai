"""File veri da scaricare: Word, Excel, PDF e testo, scritti da Jack in chat (strumento crea_file).

Word ed Excel con python-docx e openpyxl (gia' tra i componenti); il PDF e' scritto a mano, senza componenti
in piu': pagine A4, Helvetica, a capo automatico, titoli in grassetto, elenchi e tabelle semplici."""
from __future__ import annotations

import io
import re

TIPI = {
    "word": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", "documento Word"),
    "excel": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "foglio Excel"),
    "pdf": ("application/pdf", "PDF"),
    "testo": ("text/plain", "file di testo"),
}
SINONIMI = {"docx": "word", "doc": "word", "documento": "word", "xlsx": "excel", "xls": "excel", "foglio": "excel",
            "csv": "excel", "txt": "testo", "text": "testo", "md": "testo"}
MAX_SEZIONI, MAX_RIGHE, MAX_COLONNE, MAX_CARATTERI = 60, 2000, 40, 200_000


def formato_di(valore: str) -> str:
    v = str(valore or "").strip().lower().lstrip(".")
    v = SINONIMI.get(v, v)
    if v not in TIPI:
        raise ValueError("Formato non previsto: scegli tra word, excel, pdf e testo.")
    return v


def _sezioni(sezioni) -> list[tuple[str, str]]:
    fuori, totale = [], 0
    for s in sezioni if isinstance(sezioni, list) else []:
        if isinstance(s, str):
            s = {"testo": s}
        if not isinstance(s, dict):
            continue
        titolo, testo = str(s.get("titolo") or "").strip()[:200], str(s.get("testo") or "").strip()
        testo = testo[: max(0, MAX_CARATTERI - totale)]
        totale += len(testo)
        if titolo or testo:
            fuori.append((titolo, testo))
        if len(fuori) >= MAX_SEZIONI or totale >= MAX_CARATTERI:
            break
    return fuori


def _numero(valore):
    """«1.234,50» o «12.5» diventano numeri veri in Excel (cosi' si possono sommare); il resto resta testo."""
    if isinstance(valore, (int, float)) and not isinstance(valore, bool):
        return valore
    t = str(valore if valore is not None else "").strip()
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", t):
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?\d+,\d+", t):
        t = t.replace(",", ".")
    if re.fullmatch(r"-?\d+", t) and len(t.lstrip("-")) <= 15 and not (len(t.lstrip("-")) > 1 and t.lstrip("-")[0] == "0"):
        return int(t)
    if re.fullmatch(r"-?\d+\.\d+", t):
        return float(t)
    return str(valore if valore is not None else "")[:2000]


def _fogli(fogli) -> list[tuple[str, list[list]]]:
    fuori = []
    for i, f in enumerate(fogli if isinstance(fogli, list) else []):
        if not isinstance(f, dict):
            continue
        righe = [r for r in (f.get("righe") or []) if isinstance(r, list)][:MAX_RIGHE]
        righe = [[_numero(c) for c in r[:MAX_COLONNE]] for r in righe]
        if righe:
            nome = re.sub(r"[\[\]:*?/\\]", " ", str(f.get("nome") or f"Foglio {i + 1}")).strip()[:31] or f"Foglio {i + 1}"
            fuori.append((nome, righe))
    return fuori[:20]


def _righe_di(testo: str) -> list[tuple[str, str]]:
    """(tipo, testo): «punto» per le righe che iniziano con - • *, «riga» per le altre, «vuota»."""
    fuori = []
    for r in testo.splitlines():
        s = r.strip()
        if not s:
            fuori.append(("vuota", ""))
        elif re.match(r"^([-•*]|\d+[.)])\s+", s):
            fuori.append(("punto" if s[0] in "-•*" else "numero", re.sub(r"^[-•*]\s+", "", s)))
        else:
            fuori.append(("riga", s.replace("**", "")))
    return fuori


# ------------------------------------------------------------------ Word
def _word(titolo: str, sezioni, tabella) -> bytes:
    from docx import Document
    from docx.shared import Pt

    d = Document()
    d.styles["Normal"].font.name = "Calibri"
    d.styles["Normal"].font.size = Pt(11)
    if titolo:
        d.add_heading(titolo, level=0)
    for nome, testo in _sezioni(sezioni):
        if nome:
            d.add_heading(nome, level=1)
        for tipo, riga in _righe_di(testo):
            if tipo == "punto":
                d.add_paragraph(riga, style="List Bullet")
            elif tipo == "numero":
                d.add_paragraph(re.sub(r"^\d+[.)]\s+", "", riga), style="List Number")
            elif tipo == "riga":
                d.add_paragraph(riga)
    righe = _fogli([{"righe": tabella}])[0][1] if _fogli([{"righe": tabella}]) else []
    if righe:
        colonne = max(len(r) for r in righe)
        t = d.add_table(rows=len(righe), cols=colonne)
        t.style = "Light Grid Accent 1"
        for i, r in enumerate(righe):
            for j in range(colonne):
                t.cell(i, j).text = str(r[j]) if j < len(r) else ""
        for c in t.rows[0].cells:
            for p in c.paragraphs:
                for run in p.runs:
                    run.font.bold = True
    out = io.BytesIO()
    d.save(out)
    return out.getvalue()


# ------------------------------------------------------------------ Excel
def _excel(titolo: str, fogli, tabella) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    elenco = _fogli(fogli) or _fogli([{"nome": titolo or "Foglio 1", "righe": tabella}])
    if not elenco:
        raise ValueError("Per un foglio Excel servono le righe (la prima con i nomi delle colonne).")
    wb = Workbook()
    wb.remove(wb.active)
    for nome, righe in elenco:
        ws = wb.create_sheet(nome)
        for r in righe:
            ws.append(r)
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="2563EB")
        ws.freeze_panes = "A2"
        for j in range(1, max(len(r) for r in righe) + 1):
            larga = max(len(str(r[j - 1])) if j - 1 < len(r) else 0 for r in righe[:200])
            ws.column_dimensions[get_column_letter(j)].width = min(max(10, larga + 2), 60)
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


# ------------------------------------------------------------------ testo
def _testo(titolo: str, sezioni, tabella) -> bytes:
    parti = [titolo, "=" * min(len(titolo), 80), ""] if titolo else []
    for nome, testo in _sezioni(sezioni):
        if nome:
            parti += [nome, "-" * min(len(nome), 80)]
        parti += [testo, ""]
    for r in (_fogli([{"righe": tabella}])[0][1] if _fogli([{"righe": tabella}]) else []):
        parti.append("\t".join(str(c) for c in r))
    return ("\r\n".join(parti).strip() + "\r\n").encode("utf-8-sig")


# ------------------------------------------------------------------ PDF (a mano)
# Larghezze dei caratteri di Helvetica (millesimi del corpo) per i caratteri piu' comuni: servono per andare a
# capo senza uscire dal foglio. Gli altri contano come una «n».
_LARGHE = {" ": 278, "!": 278, '"': 355, "'": 191, "(": 333, ")": 333, ",": 278, "-": 333, ".": 278, "/": 278,
           ":": 278, ";": 278, "I": 278, "i": 222, "j": 222, "l": 222, "f": 278, "t": 278, "r": 333, "m": 833,
           "w": 722, "M": 833, "W": 944, "€": 556}
_LARGHE_GRASSETTO = {"i": 278, "j": 278, "l": 278, "r": 389, "t": 333, "m": 889, "w": 778}


def _larghezza(testo: str, corpo: float, grassetto=False) -> float:
    tot = 0
    for ch in testo:
        w = (_LARGHE_GRASSETTO.get(ch) if grassetto else None) or _LARGHE.get(ch)
        if w is None:
            w = 667 if ch.isupper() else (556 if ch.isalnum() else 500)
            if grassetto:
                w += 30
        tot += w
    return tot * corpo / 1000


def _a_capo(testo: str, corpo: float, larghezza: float, grassetto=False) -> list[str]:
    righe, riga = [], ""
    for parola in testo.split(" "):
        prova = f"{riga} {parola}" if riga else parola
        if _larghezza(prova, corpo, grassetto) <= larghezza:
            riga = prova
            continue
        if riga:
            righe.append(riga)
        while _larghezza(parola, corpo, grassetto) > larghezza and len(parola) > 1:  # parola lunghissima
            n = len(parola)
            while n > 1 and _larghezza(parola[:n], corpo, grassetto) > larghezza:
                n -= 1
            righe.append(parola[:n])
            parola = parola[n:]
        riga = parola
    righe.append(riga)
    return righe


def _pdf_str(testo: str) -> str:
    dati = testo.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("—", "-") \
        .replace("–", "-").replace("…", "...").replace("•", "-")
    dati = dati.encode("cp1252", "replace").decode("latin-1")  # WinAnsi: accenti italiani ed euro
    return "(" + dati.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ")"


def _pdf(titolo: str, sezioni, tabella) -> bytes:
    L, A, M = 595.0, 842.0, 56.0  # A4 in punti, margine 2 cm
    utile = L - 2 * M
    pagine: list[list[str]] = [[]]
    y = [A - M]

    def spazio(h: float) -> None:
        if y[0] - h < M:
            pagine.append([])
            y[0] = A - M

    def scrivi(testo: str, corpo: float, grassetto=False, rientro=0.0, prima=0.0, dopo=4.0) -> None:
        y[0] -= prima
        for r in _a_capo(testo, corpo, utile - rientro, grassetto):
            spazio(corpo * 1.35)
            y[0] -= corpo * 1.35
            font = "F2" if grassetto else "F1"
            pagine[-1].append(f"BT /{font} {corpo:g} Tf {M + rientro:.1f} {y[0]:.1f} Td {_pdf_str(r)} Tj ET")
        y[0] -= dopo

    if titolo:
        scrivi(titolo, 20, True, dopo=10)
    for nome, testo in _sezioni(sezioni):
        if nome:
            scrivi(nome, 14, True, prima=6, dopo=4)
        n = 0
        for tipo, riga in _righe_di(testo):
            if tipo == "vuota":
                y[0] -= 6
            elif tipo == "punto":
                scrivi("- " + riga, 11, rientro=12, dopo=1)
            elif tipo == "numero":
                n += 1
                scrivi(riga, 11, rientro=12, dopo=1)
            else:
                scrivi(riga, 11)
    righe = _fogli([{"righe": tabella}])[0][1] if _fogli([{"righe": tabella}]) else []
    if righe:
        colonne = max(len(r) for r in righe)
        cella = utile / colonne
        y[0] -= 8
        for i, r in enumerate(righe):
            testi = [_a_capo(str(r[j]) if j < len(r) else "", 9.5, cella - 6, i == 0)[:4] for j in range(colonne)]
            alta = max(len(t) for t in testi) * 12 + 6
            spazio(alta)
            for j, t in enumerate(testi):
                x = M + j * cella
                pagine[-1].append(f"0.8 G {x:.1f} {y[0] - alta:.1f} {cella:.1f} {alta:.1f} re S 0 G")
                for k, pezzo in enumerate(t):
                    pagine[-1].append(f"BT /{'F2' if i == 0 else 'F1'} 9.5 Tf {x + 3:.1f} {y[0] - 12 - k * 12:.1f} Td "
                                      f"{_pdf_str(pezzo)} Tj ET")
            y[0] -= alta

    oggetti: list[bytes] = []

    def nuovo(corpo: bytes) -> int:
        oggetti.append(corpo)
        return len(oggetti)

    nuovo(b"")  # 1: catalogo (dopo)
    nuovo(b"")  # 2: pagine (dopo)
    f1 = nuovo(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    f2 = nuovo(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    figlie = []
    for num, comandi in enumerate(pagine, 1):
        if len(pagine) > 1:
            comandi = comandi + [f"BT /F1 8 Tf {L / 2 - 8:.1f} 28 Td ({num}/{len(pagine)}) Tj ET"]
        flusso = "\n".join(comandi).encode("latin-1")
        contenuto = nuovo(b"<< /Length %d >>\nstream\n" % len(flusso) + flusso + b"\nendstream")
        figlie.append(nuovo(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {L:g} {A:g}] /Resources << /Font << /F1 "
                            f"{f1} 0 R /F2 {f2} 0 R >> >> /Contents {contenuto} 0 R >>".encode()))
    oggetti[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    oggetti[1] = f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in figlie)}] /Count {len(figlie)} >>".encode()
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    posizioni = []
    for i, corpo in enumerate(oggetti, 1):
        posizioni.append(len(out))
        out += b"%d 0 obj\n" % i + corpo + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(oggetti) + 1)
    out += b"".join(b"%010d 00000 n \n" % p for p in posizioni)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(oggetti) + 1, xref)
    return bytes(out)


def crea(formato: str, titolo: str = "", sezioni=None, fogli=None, tabella=None) -> tuple[str, bytes, str]:
    """(content_type, dati, descrizione). ValueError se manca il contenuto."""
    f = formato_di(formato)
    titolo = str(titolo or "").strip()[:200]
    if f == "excel":
        dati = _excel(titolo, fogli, tabella)
    else:
        if not _sezioni(sezioni) and not _fogli([{"righe": tabella}]):
            raise ValueError("Il file e' vuoto: scrivi tu il contenuto completo (sezioni con titolo e testo).")
        dati = {"word": _word, "pdf": _pdf, "testo": _testo}[f](titolo, sezioni, tabella)
    tipo, descrizione = TIPI[f]
    return tipo, dati, descrizione
