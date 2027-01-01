"""Il modulo da compilare resta il modulo (1/1/2027): i dati giusti, e via l'intestazione, il pie' di pagina e la tabella."""
import io

import docx
import casa_finta
from casa_finta import DOC, SC, fine, jack, pulita, ver

from app import modulo_com_e as M

R = "________________"
RIGHE = ["Richiesta di tessera", "Da consegnare entro il 30 aprile.", "Il socio", f"Nome e cognome: {R}", f"Nato il: {R}   a: {R}", "Chi lo accompagna", f"Nome e cognome: {R}", f"Telefono: {R}", "Giorni", ["Giorno", "Sì"], ["lunedì", "☐"], ["martedì", "☐"], ["giovedì", "☐"],
         "Usa lo spogliatoio:  ☐ sì   ☐ no", "Totale da pagare: ________ euro", "Data: __________   Firma: __________"]
DATI = "Socio: Fulvio Bassi, nato il 3 maggio 2015 a Prato\nMamma: Ines Nardi, 333 5550812\nPapà: Ugo Bassi, 333 5550813\nZia Lea: 333 5550814\n"
COMPILATO = ("Richiesta di tessera\nDa consegnare entro il 30 aprile.\n\nIl socio\nNome e cognome: Fulvio Bassi\nNato il: 3 maggio 2015   a: Prato\n\nChi lo accompagna\nNome e cognome: Ines Nardi\nTelefono: 333 5550812\n\nGiorni\nGiorno | Sì\nlunedì | ☐\nmartedì | ☒\ngiovedì | ☒\n"
             "Usa lo spogliatoio:  ☒ sì   ☐ no\nTotale da pagare: 45 euro\nData: __________   Firma: __________\n")
CHIEDE = "Mi compili il modulo della tessera per Fulvio? È modulo tessera nei Documenti, i nostri dati sono in dati casa, lì accanto. Io sono Ines. Viene martedì e giovedì, usa lo spogliatoio, sono 45 euro. Salvamelo sul desktop."


def modulo():
    d = docx.Document()
    d.sections[0].header.paragraphs[0].text = "Polisportiva Fiammella"
    d.sections[0].footer.paragraphs[0].text = "via dei Glicini 2"
    tab = None
    for r in RIGHE:
        if isinstance(r, list):
            if tab is None:
                tab = d.add_table(rows=0, cols=2)
            for c, t in zip(tab.add_row().cells, r):
                c.text = t
        elif ": _" in r:
            p = d.add_paragraph()
            p.add_run(r.split("_")[0]).bold = True
            p.add_run("_" + r.split("_", 1)[1])
        else:
            d.add_paragraph(r)
    b = io.BytesIO()
    d.save(b)
    return b.getvalue()


def prepara():
    pulita()
    (DOC / "modulo tessera.docx").write_bytes(modulo())
    (DOC / "dati casa.txt").write_text(DATI, encoding="utf-8")


LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/modulo tessera.docx", "Documenti/dati casa.txt"]})]
SCRIVI = lambda t: [("pc_file_cambia", {"azione": "scrivi", "file": "Desktop/modulo tessera - Fulvio.docx", "testo": t})]  # noqa: E731
casa_finta.RIGA[0] = None
prepara()
r, volte = jack(CHIEDE, LEGGI, SCRIVI(COMPILATO), *["Il modulo è sul desktop, pronto da stampare: restano la data e la firma."] * 3)
fatto = SC / "modulo tessera - Fulvio.docx"
ver(fatto.exists(), "e' sul desktop", [p.name for p in SC.glob("*")])
d = docx.Document(str(fatto))
testi = [p.text for p in d.paragraphs]
ver(d.sections[0].header.paragraphs[0].text == "Polisportiva Fiammella" and d.sections[0].footer.paragraphs[0].text == "via dei Glicini 2", "l'intestazione e il pie' di pagina ci sono")
ver(testi == ["Richiesta di tessera", "Da consegnare entro il 30 aprile.", "Il socio", "Nome e cognome: Fulvio Bassi", "Nato il: 3 maggio 2015   a: Prato", "Chi lo accompagna", "Nome e cognome: Ines Nardi", "Telefono: 333 5550812", "Giorni",
              "Usa lo spogliatoio:  ☒ sì   ☐ no", "Totale da pagare: 45 euro", "Data: __________   Firma: __________"] or [t for t in testi if t][-1].startswith("Data: ____"), "ogni dato al suo posto", testi)
ver([[c.text for c in x.cells] for x in d.tables[0].rows] == [["Giorno", "Sì"], ["lunedì", "☐"], ["martedì", "☒"], ["giovedì", "☒"]], "nella tabella solo i giorni giusti", [[c.text for c in x.cells] for x in d.tables[0].rows])
ver(any(x.bold for p in d.paragraphs if p.text.startswith("Nome e cognome") for x in p.runs), "il grassetto resta")
ver((DOC / "modulo tessera.docx").read_bytes() == modulo() or docx.Document(str(DOC / "modulo tessera.docx")).paragraphs[3].text.endswith(R), "il modulo vuoto e' com'era")
ver("333 5550813" not in r["reply"] and "333 5550814" not in r["reply"], "non gli racconta i dati che non servivano", r["reply"][:400])
strumento = [str(m["content"]) for m in volte[-1] if m.get("role") == "tool"]
ver("e' il modulo vero" in strumento[1] and "NON SCRITTO" not in strumento[1], "lo sa anche chi risponde, al primo colpo", strumento[1][:300])

# lo stesso, creato con crea_file
prepara()
sez = [{"titolo": "Il socio", "testo": "Nome e cognome: Fulvio Bassi\nNato il: 3 maggio 2015   a: Prato"}, {"titolo": "Chi lo accompagna", "testo": "Nome e cognome: Ines Nardi\nTelefono: 333 5550812"},
       {"titolo": "Giorni", "tabella": [["Giorno", "Sì"], ["lunedì", "☐"], ["martedì", "☒"], ["giovedì", "☒"]]}, {"titolo": "", "testo": "Usa lo spogliatoio:  ☒ sì   ☐ no\nTotale da pagare: 45 euro\nData: __________   Firma: __________"}]
r, volte = jack(CHIEDE, LEGGI, [("crea_file", {"formato": "word", "titolo": "Richiesta di tessera", "sezioni": [{"titolo": "", "testo": "Da consegnare entro il 30 aprile."}, *sez]})], *["Il modulo è sul desktop, pronto da stampare: restano la data e la firma."] * 3)
nati = list(SC.glob("*.docx"))
d = docx.Document(str(nati[0])) if nati else None
ver(d is not None and len(nati) == 1 and d.sections[0].header.paragraphs[0].text == "Polisportiva Fiammella" and "Nome e cognome: Ines Nardi" in [p.text for p in d.paragraphs] and [c.text for c in d.tables[0].rows[2].cells] == ["martedì", "☒"], "anche con crea_file nasce dal modulo vero", (nati, [str(m["content"])[:200] for m in volte[-1] if m.get("role") == "tool"][-1:]))

# il testo dell'AI dice anche altro, o non e' lui: il suo documento resta
V = modulo()
ver(M.fai(V, "m.docx", COMPILATO + "\n\nNota per la segreteria: Fulvio porta gli occhiali.\nIl bonifico è stato fatto ieri dalla banca.\nAllego la fotocopia.") is None, "ha aggiunto delle cose: resta il suo")
ver(M.fai(V, "m.docx", "Cara segreteria, vi mando i dati di Fulvio Bassi.\nE' nato il 3 maggio 2015 a Prato.\nGrazie, Ines Nardi") is None, "una lettera non e' il modulo")
ver(M.fai(b"PK rotto", "m.docx", COMPILATO) is None, "un file rovinato")
f = M.fai(V, "m.docx", COMPILATO.replace("| ☒", "| [x]").replace("Nome e cognome: Ines Nardi", "**Nome e cognome:** Ines Nardi"))
ver(f and any("Ines Nardi" in x for x in f[1]) and any("giovedì" in x for x in f[1]), "anche scritto un po' diverso", f and f[1])
ST = lambda **k: {"documenti_letti": {"Documenti/modulo tessera.docx": "\n".join(" | ".join(x) if isinstance(x, list) else x for x in RIGHE)}, **k}  # noqa: E731
A = {"azione": "scrivi", "file": "Desktop/x.docx", "testo": COMPILATO}
ver(M.quale(ST(), A, CHIEDE) == "Documenti/modulo tessera.docx", "lo riconosce")
for chiede, a in ((CHIEDE, {**A, "file": "Desktop/x.pdf"}), (CHIEDE, {**A, "testo": "Una lettera di Ines alla polisportiva per chiedere la tessera di Fulvio, che comincia martedì prossimo."}), ("Riscrivimi il modulo più corto", A), ("Toglimi la parte dei giorni dal modulo", A), (CHIEDE, {**A, "testo": "\n".join(" | ".join(x) if isinstance(x, list) else x for x in RIGHE)})):
    ver(not M.quale(ST(), a, chiede), "non tocca a lei", (chiede[:40], str(a)[:60]))
fine()
