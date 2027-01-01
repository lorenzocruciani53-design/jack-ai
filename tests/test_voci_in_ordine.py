"""Il lavoro nuovo in cima al curriculum (1/1/2027): «l'ho messo per primo», ed era sotto a quello di prima."""
import time

import docx
from casa_finta import DOC, fine, jack, pulita, ver

from app import voci_in_ordine as V

CV = [("Gennaio 2024 - in corso", "Cameriera ai piani, Hotel La Duna", "Pulizia e riordino di diciotto camere."), ("Maggio 2021 - settembre 2023", "Addetta alle pulizie, Scuola Rodari", "Pulizia delle aule."),
      ("Marzo 2018 - dicembre 2020", "Commessa, Forno Bassi", "Vendita al banco e cassa.")]
NUOVA = ("Novembre 2026 - in corso", "Aiuto cuoca, Mensa di Ponte Rosso", "Preparazione dei pasti.")


def word(voci):
    d = docx.Document()
    d.add_heading("Ada Verdolini", 0)
    d.add_heading("Esperienze di lavoro", 1)
    for per, chi, cosa in voci:
        d.add_paragraph().add_run(per).bold = True
        d.add_paragraph(chi).runs[0].italic = True
        d.add_paragraph(cosa, style="List Bullet")
    d.add_heading("Scuola e corsi", 1)
    d.add_paragraph("Diploma di scuola alberghiera, 2014")
    d.save(DOC / "curriculum.docx")


def righe():
    return [(p.text, any(r.bold for r in p.runs), p.style.name) for p in docx.Document(DOC / "curriculum.docx").paragraphs]


CHIEDE = "Mi aggiorni il curriculum? È curriculum.docx nei Documenti. L'albergo l'ho lasciato a ottobre 2026, e da novembre 2026 faccio l'aiuto cuoca alla mensa di Ponte Rosso{}"
LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/curriculum.docx"]})]
FINITA = "\n".join(("Gennaio 2024 - ottobre 2026", *CV[0][1:]))


def cambia(testo):
    return [("pc_file_cambia", {"azione": "cambia_testo", "file": ["Documenti/curriculum.docx"], "cerca": "\n".join(CV[0]), "testo": testo})]


SOTTO, SOPRA = FINITA + "\n" + "\n".join(NUOVA), "\n".join(NUOVA) + "\n" + FINITA
for testo, coda, prima_quella_nuova, come in ((SOTTO, ".", True, "messo sotto: lo sposta l'app"), (SOPRA, ".", True, "messo sopra: resta li'"), (SOTTO, ", mettilo dopo l'albergo.", False, "l'ha detto lui dove")):
    pulita()
    word(CV)
    r, volte = jack(CHIEDE.format(coda), LEGGI, cambia(testo), *["Ho aggiornato il curriculum: l'albergo finisce a ottobre 2026, e c'è la mensa di Ponte Rosso da novembre 2026."] * 4)
    t = righe()
    nomi = [x[0] for x in t]
    a, b = nomi.index(NUOVA[0]), nomi.index("Gennaio 2024 - ottobre 2026")
    ver((a < b) == prima_quella_nuova, come, nomi)
    ver(nomi[a:a + 3] == list(NUOVA) and nomi[b:b + 3] == ["Gennaio 2024 - ottobre 2026", *CV[0][1:]] and nomi[1] == "Esperienze di lavoro" and nomi[-2:] == ["Scuola e corsi", "Diploma di scuola alberghiera, 2014"] and len(t) == 16, f"le righe sono tutte, e insieme ({come})", nomi)
    ver(t[a][1] and t[a + 2][2] == "List Bullet" and t[b][1], f"con il loro aspetto ({come})", t[a:a + 3])
    ver("Ponte Rosso" in r["reply"] and sum("sposta_righe" in str(m) for m in volte[-1] if m.get("tool_calls")) == (1 if testo == SOTTO and prima_quella_nuova else 0), f"una mossa sola ({come})", r["reply"][:200])

# ---- le regole
T = lambda *v: "\n".join(x if isinstance(x, str) else "\n".join(x) for x in v)  # noqa: E731
base = T("Esperienze", *CV, "Scuola e corsi", "Diploma, 2014")
ver(V.da_spostare(base, T("Esperienze", CV[0], CV[1], CV[2], NUOVA, "Scuola e corsi", "Diploma, 2014"), "aggiungi il lavoro")[2] == CV[0][0], "in fondo alla fila: va in cima")
ver(V.da_spostare(base, T("Esperienze", CV[0], ("Ottobre 2023 - dicembre 2023", "Barista, Bar Sole"), CV[1], CV[2], "Scuola e corsi"), "aggiungi il lavoro") is None, "nel mezzo, al suo posto")
ver(V.da_spostare(base, T("Esperienze", ("Ottobre 2023 - dicembre 2023", "Barista, Bar Sole"), CV[0], CV[1], CV[2], "Scuola e corsi"), "aggiungi il lavoro")[2] == CV[1][0], "in cima, e va nel mezzo")
VECCHIO = T("Esperienze", CV[2], CV[1], CV[0], "Corsi", "HACCP")
ver(V.da_spostare(VECCHIO, T("Esperienze", CV[2], CV[1], CV[0], NUOVA, "Corsi", "HACCP"), "aggiungi il lavoro") is None, "dal piu' vecchio: in fondo va bene")
ver(V.da_spostare(VECCHIO, T("Esperienze", CV[2], ("Febbraio 2016 - marzo 2017", "Baby sitter"), CV[1], CV[0], "Corsi"), "aggiungi il lavoro")[2] == CV[2][0], "dal piu' vecchio: la piu' vecchia in cima")
ver(V.da_spostare(T("A", CV[1], CV[0], CV[2], "B"), T("A", CV[1], CV[0], CV[2], NUOVA, "B"), "aggiungi") is None, "senza un ordine non si tocca niente")
ver(V.da_spostare(base, T("Esperienze", ("Gennaio 2024 - ottobre 2026", *CV[0][1:]), CV[1], CV[2], "Scuola e corsi"), "ho lasciato l'albergo") is None, "cambia solo la fine: niente da spostare")
ver(V.da_spostare(base, T("Esperienze", CV[0], NUOVA, CV[1], CV[2]), "aggiungilo sotto all'albergo") is None, "dove lo ha detto lui")
ver(V.da_spostare(T("Spese", "12/03/2026 - Cambio olio", "15/04/2026 - Gomme", "20/05/2026 - Freni"), T("Spese", "03/05/2026 - Batteria", "12/03/2026 - Cambio olio", "15/04/2026 - Gomme", "20/05/2026 - Freni"), "segna la batteria")[2] == "20/05/2026 - Freni", "un registro, dal piu' vecchio")
ver(V.da_spostare(T("Nel 2020 ho cambiato casa.", "2019 è stato bello", "2018 anche"), T("2021 - pausa", "2019 è stato bello", "2018 anche"), "x") is None, "due righe di un racconto non sono una fila")
ver(V.da_spostare("", base, "x") is None and V.da_spostare(base, "", "x") is None and V.da_spostare(None, None, None) is None, "vuoto")
ver([V._data(x) for x in ("03/2024 - 10/2026", "2019-2021", "12 marzo 2026", "Dal 2018 al 2020", "1.300 euro", "Via Roma 2024", "Sett. 2020 - oggi", "2000 euro")][:6] == [(2024, 3, 0), (2019, 0, 0), (2026, 3, 12), (2018, 0, 0), None, None], "le date in cima alla riga", [V._data(x) for x in ("03/2024 - 10/2026", "2019-2021", "12 marzo 2026", "Dal 2018 al 2020", "1.300 euro", "Via Roma 2024", "2000 euro")])
tt = time.time()
for brutto in ("gennaio 2024 - " * 20_000, "2024\n" * 50_000, "1 " * 100_000, "- " * 100_000, "12/12/2024 " * 20_000):
    V.da_spostare(brutto, brutto + "\nmarzo 2026 - in corso", "aggiungi")
ver(time.time() - tt < 2, "svelto anche coi testi enormi", round(time.time() - tt, 2))
fine()
