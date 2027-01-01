"""«Ho rifatto l'HACCP, l'attestato è nei download, correggi fino a quando vale» (1/1/2027): una data che non ha letto da nessuna parte non si scrive, e quella della risposta e' quella del documento."""
from casa_finta import DOC, DOWN, fine, jack, pulita, ver  # noqa: I001

import docx  # noqa: E402

from app import data_non_letta as D  # noqa: E402

VECCHIA = "Attestato HACCP per alimentaristi, valido fino al 10 novembre 2026"
SU = "Ho rifatto l'haccp, l'attestato è nei download. Nel mio curriculum, nei Documenti, curriculum Ines Verdolini, correggi fino a quando vale."
F = {"file": "Documenti/curriculum Ines Verdolini.docx"}
CAMBIA = lambda da, a: [("pc_file_cambia", {"azione": "cambia_testo", **F, "cerca": da, "testo": a})]  # noqa: E731
INVENTATA, GIUSTA = VECCHIA.replace("10 novembre 2026", "12 gennaio 2027"), VECCHIA.replace("10 novembre 2026", "12 novembre 2029")


def prova(*mosse, testo=SU, prima=()):
    pulita()
    d = docx.Document()
    for r in ("Ines Verdolini", "Scuola e corsi", "Diploma, 3 luglio 2014", VECCHIA, "Lingue"):
        d.add_paragraph(r)
    d.save(DOC / "curriculum Ines Verdolini.docx")
    d = docx.Document()
    for r in ("FORMAZIONE LAVORO", "HACCP, si attesta che Ines Verdolini ha superato la prova.", "Rilasciato il 12 novembre 2026.", "L'attestato vale tre anni dalla data del rilascio."):
        d.add_paragraph(r)
    d.save(DOWN / "attestato_0417.docx")
    r, volte = jack(testo, *mosse, prima=prima)
    return [p.text for p in docx.Document(DOC / "curriculum Ines Verdolini.docx").paragraphs][3], "\n".join(str(m.get("content")) for v in volte for m in v if m.get("role") != "system"), r["reply"]


LEGGI, ATTESTATO = [("pc_file_leggi", {"azione": "leggi", **F})], [("pc_file_leggi", {"azione": "leggi", "file": "Download/attestato_0417.docx"})]
DICE = "L'attestato è del 12 novembre 2026 e vale tre anni: ho corretto il curriculum, vale fino al 12 novembre 2029."
riga, tutto, _r = prova(LEGGI, CAMBIA(VECCHIA, INVENTATA), ATTESTATO, CAMBIA(VECCHIA, GIUSTA), DICE, DICE)
ver(riga == GIUSTA and "NON CAMBIATO ANCORA: «12 gennaio 2027»" in tutto, "la data inventata si ferma, poi legge e mette quella vera", (riga, tutto[-600:]))
riga, tutto, _r = prova(LEGGI, CAMBIA(VECCHIA, INVENTATA), CAMBIA(VECCHIA, INVENTATA), ATTESTATO, DICE, CAMBIA("12 gennaio 2027", "12 novembre 2029"), DICE, DICE)
ver(riga == GIUSTA and "hai scritto «" + INVENTATA in tutto and "stai per dire «12 novembre 2029»" in tutto, "insiste, e nella risposta ne dice un'altra: corregge il documento", (riga, tutto[-900:]))
riga, tutto, _r = prova(LEGGI, ATTESTATO, CAMBIA(VECCHIA, GIUSTA), DICE, DICE)
ver(riga == GIUSTA and "hai scritto «" not in tutto and tutto.count("NON CAMBIATO ANCORA") <= 1, "se l'ha contata dall'attestato, al massimo una volta", tutto[-500:])
riga, tutto, _r = prova(LEGGI, CAMBIA(VECCHIA, VECCHIA.replace("10 novembre 2026", "4 marzo 2030")), "Fatto: adesso vale fino al 4 marzo 2030.", testo="Nel curriculum Ines Verdolini, nei Documenti, l'HACCP adesso vale fino al 4 marzo 2030, correggilo")
ver("4 marzo 2030" in riga and "NON CAMBIATO ANCORA" not in tutto, "la data l'ha detta l'utente: subito", tutto[-400:])

A = {"azione": "cambia_testo", "file": ["Documenti/a.docx"], "cerca": "Scade il 3 marzo 2026", "testo": "Scade il 4 aprile 2026"}
ver(D.fermo({}, "cambia_testo", A, "correggi la scadenza, guarda nella mail") and not D.fermo({}, "scrivi", A, "correggi la scadenza") and not D.fermo({}, "cambia_testo", {**A, "file": ["a.xlsx"]}, "correggi la scadenza"), "solo dove c'era una data, e solo nei testi")
for chiesto in ("spostala avanti di un mese", "la scadenza è il 4/4/2026", "scade fra 32 giorni", "mettila al 4 aprile", "rinnovato di un anno, correggi", "metti domani", "mettici una data a caso"):
    ver(not D.fermo({}, "cambia_testo", A, chiesto), f"passa: {chiesto}")
s = {"messages": [{"role": "tool", "content": "Scadenza: 04/04/2026"}]}
ver(not D.fermo(s, "cambia_testo", A, "correggi la scadenza") and not D.fermo({"documenti_letti": {"x": "scade 2026-04-04"}}, "cambia_testo", A, "correggi la scadenza"), "l'ha letta")
s = {}
ver(D.fermo(s, "cambia_testo", A, "correggi la scadenza") and not D.fermo(s, "cambia_testo", A, "correggi la scadenza"), "una volta sola")
s = {}
D.segna(s, "cambia_testo", A, True)
ver(D.manca(s, "Ho messo la scadenza al 9 settembre 2026.", "correggi") and not D.manca(s, "Era il 3 marzo 2026, adesso è il 4 aprile 2026.", "correggi") and not D.manca(s, "Fatto, l'ho corretta.", "correggi") and not D.manca(s, "Prima diceva 3 marzo 2026.", "correggi"), "solo se ne dice un'altra")
D.segna(s, "cambia_testo", {**A, "cerca": "4 aprile 2026", "testo": "9 settembre 2026"}, True)
ver(not D.manca(s, "Ho messo la scadenza al 9 settembre 2026.", "correggi") and len(s["date_scritte"]) == 1, "corretta: a posto", s)
fine()
