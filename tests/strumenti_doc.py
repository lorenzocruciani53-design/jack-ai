"""Un documento Word vero per le prove, con una tabella. Non e' una prova."""
from pathlib import Path


def word(dove: Path, titolo: str, righe: list[list[str]], *dopo: str) -> None:
    from docx import Document
    d = Document()
    d.add_heading(titolo, 1)
    t = d.add_table(rows=0, cols=len(righe[0]))
    for r in righe:
        for c, v in zip(t.add_row().cells, r):
            c.text = v
    for p in dopo:
        d.add_paragraph(p)
    dove.parent.mkdir(parents=True, exist_ok=True)
    d.save(str(dove))
