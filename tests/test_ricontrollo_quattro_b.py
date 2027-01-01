"""Il ricontrollo del 1/1/2027, seconda parte: le carte di uno nel PDF di un altro, il preventivo nuovo con l'intestazione di un altro cliente, le modifiche perse riscrivendo un Word, due moduli compilati presi per uguali."""
import io
import re
import time

import docx
import pypdf
from pypdf.generic import ArrayObject, DecodedStreamObject, DictionaryObject, FloatObject, NameObject, TextStringObject

from casa_finta import DOC, DOWN, SC, fine, jack, pulita, ver
from app import pagine_pdf, pc_strumenti


def pdf(p, pagine, carattere=lambda _i: b""):
    """Un PDF vero, scritto a mano: una riga sotto l'altra. carattere: la tabella delle lettere (ToUnicode) di ogni pagina."""
    w = pypdf.PdfWriter()
    for i, testo in enumerate(pagine):
        pag = w.add_blank_page(595, 842)
        tabella = DecodedStreamObject()
        tabella.set_data(carattere(i))
        f = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"), NameObject("/BaseFont"): NameObject("/Helvetica"), NameObject("/Encoding"): NameObject("/WinAnsiEncoding")})
        if carattere(i):
            f[NameObject("/ToUnicode")] = w._add_object(tabella)
        pag[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): w._add_object(f)})})
        dentro = DecodedStreamObject()
        dentro.set_data(("BT /F1 12 Tf 50 780 Td " + "".join(f"({re.sub(r'[()]', '', r)}) Tj 0 -18 Td " for r in testo.split("\n")) + "ET").encode("cp1252", "replace"))
        pag[NameObject("/Contents")] = w._add_object(dentro)
    w.write(p)


# ---------------------------------------------------------------- due moduli compilati diversi non sono uguali

def sopra(p, *cose):
    """Su ogni pagina una cosa che ci sta sopra: {chiave: valore} di un'annotazione. «padre»: il valore sta nel campo di cui fa parte; «si_vede»: che cosa c'e' disegnato."""
    w = pypdf.PdfWriter(clone_from=pypdf.PdfReader(io.BytesIO(p.read_bytes())))
    for pag, che in zip(w.pages, cose):
        a = DictionaryObject({NameObject("/Type"): NameObject("/Annot"), NameObject("/Rect"): ArrayObject([FloatObject(x) for x in (100, 750, 300, 770)])})
        for k, v in che.items():
            if k.startswith("/"):
                a[NameObject(k)] = v
        if "padre" in che:
            a[NameObject("/Parent")] = w._add_object(DictionaryObject({NameObject("/FT"): NameObject("/Tx"), NameObject("/T"): TextStringObject("nome"), NameObject("/V"): TextStringObject(che["padre"])}))
        if "si_vede" in che:
            d = DecodedStreamObject()
            d.set_data(che["si_vede"].encode())
            d.update({NameObject("/Type"): NameObject("/XObject"), NameObject("/Subtype"): NameObject("/Form"), NameObject("/BBox"): ArrayObject([FloatObject(x) for x in (0, 0, 200, 20)])})
            a[NameObject("/AP")] = DictionaryObject({NameObject("/N"): w._add_object(d)})
        pag[NameObject("/Annots")] = ArrayObject([w._add_object(a)])
    w.write(p)


CAMPO = lambda v, **k: {"/Subtype": NameObject("/Widget"), "/FT": NameObject("/Tx"), "/T": TextStringObject("nome"), "/V": TextStringObject(v), **k}  # noqa: E731
SPUNTA = lambda si: {"/Subtype": NameObject("/Widget"), "/FT": NameObject("/Btn"), "/AS": NameObject("/Yes" if si else "/Off")}  # noqa: E731
DIVIDI_MODULI = {"azione": "dividi", "file": ["Download/moduli.pdf"], "in": "Desktop/Moduli", "pagine": "1; 2", "nomi": ["primo", "secondo"]}


def due_volte(prima, dopo):
    """Diviso, corretto, diviso di nuovo: quali PDF ci sono alla fine."""
    pulita()
    for fai in (prima, dopo):
        fai(DOWN / "moduli.pdf")
        pc_strumenti.esegui("file_pc", dict(DIVIDI_MODULI))
    return sorted(x.name for x in (SC / "Moduli").glob("*"))


def modulo(*cose):
    def fai(p):
        pdf(p, ["MODULO\nNome:\nFirma"] * 2)
        sopra(p, *cose)
    return fai


DUE, TRE = ["primo.pdf", "secondo.pdf"], ["primo (2).pdf", "primo.pdf", "secondo.pdf"]
link = lambda dove: {"/Subtype": NameObject("/Link"), "/A": DictionaryObject({NameObject("/S"): NameObject("/URI"), NameObject("/URI"): TextStringObject(dove)})}  # noqa: E731
for come, prima, dopo, quali in (("lo stesso modulo", modulo(CAMPO("Ines Neri"), CAMPO("Ugo Bruni")), modulo(CAMPO("Ines Neri"), CAMPO("Ugo Bruni")), DUE),
                                 ("un campo corretto", modulo(CAMPO("Ines Neri"), CAMPO("Ugo Bruni")), modulo(CAMPO("Ines Nerini"), CAMPO("Ugo Bruni")), TRE),
                                 ("il valore sta nel campo di cui fa parte, uguale", modulo({**SPUNTA(True), "padre": "Ines Neri"}, CAMPO("b")), modulo({**SPUNTA(True), "padre": "Ines Neri"}, CAMPO("b")), DUE),
                                 ("il valore sta nel campo di cui fa parte, corretto", modulo({**SPUNTA(True), "padre": "Ines Neri"}, CAMPO("b")), modulo({**SPUNTA(True), "padre": "Ines Nerini"}, CAMPO("b")), TRE),
                                 ("una casella spuntata", modulo(SPUNTA(False), CAMPO("b")), modulo(SPUNTA(True), CAMPO("b")), TRE),
                                 ("un timbro: cambia solo come si vede", modulo({"/Subtype": NameObject("/Stamp"), "si_vede": "(PAGATO) Tj"}, CAMPO("b")), modulo({"/Subtype": NameObject("/Stamp"), "si_vede": "(SALDATO) Tj"}, CAMPO("b")), TRE),
                                 ("un collegamento, uguale", modulo(link("https://esempio.test/a"), CAMPO("b")), modulo(link("https://esempio.test/a"), CAMPO("b")), DUE),
                                 ("un collegamento che va da un'altra parte", modulo(link("https://esempio.test/a"), CAMPO("b")), modulo(link("https://esempio.test/b"), CAMPO("b")), TRE),
                                 ("le stesse istruzioni, e un altro carattere", lambda p: pdf(p, ["Totale"] * 2, lambda i: b"<01> <0037>"), lambda p: pdf(p, ["Totale"] * 2, lambda i: b"<01> <0038>" if not i else b"<01> <0037>"), TRE),
                                 ("lo stesso carattere", lambda p: pdf(p, ["Totale"] * 2, lambda i: b"<01> <0037>"), lambda p: pdf(p, ["Totale"] * 2, lambda i: b"<01> <0037>"), DUE)):
    ver((venuti := due_volte(prima, dopo)) == quali, f"diviso di nuovo: {come}", venuti)
fine()
