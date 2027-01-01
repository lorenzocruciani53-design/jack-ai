"""«Mi prepari lo zip da mandare come dicono loro?» (1/1/2027, AI vera): il regolamento letto, e nello zip «faro di notte.jpg» da 2400 pixel, senza titoli.txt."""
import io
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from casa_finta import BASE, DOC, DOWN, fine, jack, ver  # noqa: E402
from PIL import Image  # noqa: E402

from app import regole_dei_file as R  # noqa: E402

REGOLE = """CIRCOLO FOTOGRAFICO LA LANTERNA
Concorso «Il mare d'inverno» - regolamento
1. Ogni autore manda al massimo tre fotografie, in ordine di preferenza.
2. Le fotografie devono essere in formato JPG.
3. Il lato più lungo non deve superare i 1920 pixel. Le proporzioni non si cambiano.
4. I file si chiamano COGNOME_NOME_1.jpg, COGNOME_NOME_2.jpg e così via,
    con il cognome e il nome dell'autore.
5. Insieme alle fotografie ci vuole un file di testo che si chiama titoli.txt,
    con una riga per ogni fotografia: il numero, un trattino e il titolo.
6. Tutto va messo in un solo file zip che si chiama COGNOME_NOME.zip,
    senza cartelle dentro."""
DOWN.mkdir(exist_ok=True)
(DOWN / "regolamento concorso.txt").write_text(REGOLE, encoding="utf-8")
LI = DOC / "porto"
LI.mkdir()
for nome, misura, colore in (("faro di notte.png", (2400, 1600), (10, 15, 50)), ("pescherecci.jpg", (1600, 2400), (200, 90, 60)), ("gabbiano.jpg", (1200, 800), (235, 240, 245))):
    Image.new("RGB", misura, colore).save(LI / nome)
CHIEDE = ("voglio partecipare al concorso di fotografia, il regolamento è nei download, mi prepari tu lo zip da mandare come dicono loro? le foto stanno nei documenti cartella porto, il faro di notte poi i pescherecci e poi il gabbiano. "
          "i titoli sono Guardia, Rientro e Solo lui. mi chiamo Rita Bassi")
LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": ["Download/regolamento concorso.txt"]}), ("pc_file_leggi", {"azione": "elenca", "cartella": "Documenti/porto"})]
FOTO = ["Documenti/porto/faro di notte.png", "Documenti/porto/pescherecci.jpg", "Documenti/porto/gabbiano.jpg"]
TITOLI = [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/titoli.txt"], "testo": "1 - Guardia\n2 - Rientro\n3 - Solo lui"})]
ZIP = lambda **a: [("pc_file_cambia", {"azione": "comprimi", **a})]  # noqa: E731
NOMI = ["BASSI_RITA_1.jpg", "BASSI_RITA_2.jpg", "BASSI_RITA_3.jpg", "titoli.txt"]
GIUSTO = ZIP(file=[*FOTO, "Documenti/titoli.txt"], nomi=NOMI, **{"in": "Desktop/BASSI_RITA.zip"})
DETTO = "Lo zip BASSI_RITA.zip è sul Desktop, pronto da mandare: le tre foto coi nomi del regolamento e titoli.txt. Le tue foto sono rimaste com'erano."


def prova(*mosse):
    for f in [*BASE.rglob("*.zip"), *BASE.rglob("titoli.txt")]:
        f.unlink()
    r, volte = jack(CHIEDE, LEGGI, *mosse, *[DETTO] * 4)
    z = next(iter(BASE.rglob("*.zip")), None)
    dentro = {}
    if z:
        with zipfile.ZipFile(z) as f:
            dentro = {n: f.read(n) for n in f.namelist()}
    return r, [str(m.get("content")) for m in volte[-1] if m.get("role") == "tool"], (z.name if z else ""), dentro


r, strumenti, nome, z = prova(TITOLI, ZIP(file=FOTO, **{"in": "Desktop/Bassi_Rita.zip"}), GIUSTO)
no = next((s for s in strumenti if s.startswith("NON FATTO")), "")
ver("COGNOME_NOME.zip" in no and "COGNOME_NOME_1.jpg" in no and "«faro di notte.png»" in no and "titoli.txt" in no, "lo zip storto si ferma, e si dice tutto insieme", no or strumenti[-2:])
ver(nome == "BASSI_RITA.zip" and sorted(z) == sorted(NOMI), "quello dopo e' come dice il regolamento", (nome, sorted(z)))
ver(NOMI[0] in z and Image.open(io.BytesIO(z[NOMI[0]])).size == (1920, 1280) and Image.open(io.BytesIO(z[NOMI[1]])).size == (1280, 1920), "e la misura la mette l'app, anche se l'AI se l'e' scordata", sorted(z))
ver(any("con una chiamata sola" in s and "1920" in s for s in strumenti), "sotto al regolamento c'e' scritto come si fa", strumenti[0][-500:])
ver(r["reply"] == DETTO, "la risposta resta com'e'", r["reply"][-200:])
r, strumenti, nome, z = prova(TITOLI, GIUSTO)
ver(not any(s.startswith("NON FATTO") for s in strumenti) and sorted(z) == sorted(NOMI), "quello giusto passa al primo colpo", [s[:200] for s in strumenti])

S = lambda chiesto, testo=REGOLE: {"documenti_letti": {"Download/regolamento.txt": testo}, "messages": [{"role": "user", "content": chiesto}], "chiesto": chiesto}  # noqa: E731
Z = {"azione": "comprimi", "file": FOTO, "in": "foto.zip"}
ver(R.prima(S("fammi uno zip delle foto del porto"), dict(Z)) == (Z, ""), "di regolamenti non ha parlato: lo zip e' come lo vuole lui")
ver(R.prima(S("fammi lo zip come dice il regolamento", "Le foto vanno consegnate a mano in segreteria, entro il 31/1."), dict(Z))[1] == "", "un regolamento che dei file non dice niente")
s = S("fammi lo zip come dice il regolamento")
a1, no1 = R.prima(s, dict(Z))
ver(a1["lato"] == 1920 and no1, "si ferma una volta")
R.prima(s, dict(Z))
ver(R.prima(s, dict(Z))[1] == "", "e non piu' di due")
ver("tre passi" in R.prima(S("fammi lo zip come dice il regolamento"), dict(Z), True)[1] and R.prima(S("uno zip"), dict(Z), True) == (Z, ""), "col programma di prima: i passi, e lo zip semplice passa")
for testo, vuole in (("Il file va chiamato Cognome_Nome.pdf", [("Cognome_Nome", "pdf")]), ("nominare il file COGNOME NOME CLASSE.docx", [("COGNOME NOME CLASSE", "docx")]), ("scrivere a info.nome@scuola.test", []), ("il file 12_03.jpg e' rovinato", []), ("Name_Surname_Title.pdf, please", [("Name_Surname_Title", "pdf")])):
    g = R._regole(S("come dice il regolamento", testo))
    ver((g or {"nomi": []})["nomi"] == vuole, f"«{testo}»", g)
for testo, lato in (("Lato lungo max 2000 px, file titoli chiamato elenco.txt", 2000), ("Le immagini: massimo 1600 pixel sul lato lungo. Il file si chiama elenco.txt", 1600), ("The longest side must not exceed 1080 px; a file called list.txt", 1080)):
    ver((R._regole(S("come dice il regolamento", testo)) or {}).get("lato") == lato, f"«{testo[:50]}»", R._regole(S("come dice il regolamento", testo)))
ver(R._va_bene("DE LUCA_ANNA MARIA_2.jpg", [("COGNOME_NOME_1", "jpg")], True) and R._va_bene("D'AMICO_RITA_1.jpeg", [("COGNOME_NOME_1", "jpg")], True) and not R._va_bene("Bassi_Rita_1.jpg", [("COGNOME_NOME_1", "jpg")], True) and not R._va_bene("BASSI_RITA.jpg", [("COGNOME_NOME_1", "jpg")], True), "i nomi doppi e gli apostrofi vanno bene")
for a, passa in (({"file": ["relazione.pdf"], "in": "Desktop/ROSSI_3B.zip"}, True), ({"file": ["relazione.pdf"], "in": "Desktop"}, False), ({"file": "relazione.pdf", "in": None}, False), ({"file": ["relazione.pdf"], "in": "ROSSI_3B"}, False)):
    no = R.prima(S("mi fai lo zip della tesina come dice la consegna?", "Consegna: un solo zip chiamato COGNOME_CLASSE.zip con dentro la relazione in PDF"), {"azione": "comprimi", **a})[1]
    ver((no == "") is passa, f"il nome dello zip: {a['in']}", no[:200])
for vecchio in (False, True):
    ver(R.prima(S("fammi uno zip delle foto"), {"azione": "comprimi", "file": ["Foto"], "in": "Desktop", "nomi": ["Foto mare.zip"]}, vecchio) == ({"azione": "comprimi", "file": ["Foto"], "in": "Desktop/Foto mare.zip"}, ""), f"il nome dello zip in «nomi» (programma {'di prima' if vecchio else 'nuovo'})")
fine()
