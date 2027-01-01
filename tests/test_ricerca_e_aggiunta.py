"""Tre cose viste con un'AI vera l'1/1/2027: fra due attestati quello dell'HACCP non si riconosceva dai risultati della ricerca, «aggiungi un titolo e sotto un elenco» scriveva il documento due volte, e l'intestazione vuotata non la diceva nessuno."""
import docx

from casa_finta import DOC, DOWN, fine, jack, pulita, ver
from app import file_pc as F, parole_dentro, stesso_documento as W

ATTESTATO = ["FORMAZIONE LAVORO SUD - Latina", "ATTESTATO DI FORMAZIONE", "Igiene degli alimenti - HACCP, addetti che manipolano alimenti", "Si attesta che Ivana Conti, nata a Latina,", "ha frequentato il corso del 5 novembre 2026.", "Rilasciato a Latina il 12 novembre 2026.", "L'attestato vale tre anni dalla data del rilascio."]
SICUREZZA = ["FORMAZIONE LAVORO SUD - Latina", "ATTESTATO DI FORMAZIONE", "Sicurezza sul lavoro - formazione generale, 4 ore", "Si attesta che Ivana Conti, nata a Latina,", "Rilasciato a Latina il 30 ottobre 2026.", "Aggiornamento entro cinque anni dalla data del rilascio."]
SUE = "mi aggiorni il curriculum è nei documenti curriculum ivana conti l albergo ho lasciato a ottobre 2026 e da novembre lavoro alla mensa poi ho rifatto l haccp l attestato è nei download correggi fino a quando vale".split()
pulita()
DOWN.mkdir(parents=True, exist_ok=True)
for nome, righe in (("attestato_0417.txt", ATTESTATO), ("attestato_0398.txt", SICUREZZA)):
    (DOWN / nome).write_text("\n".join(righe), encoding="utf-8")
t = F.esegui({"azione": "cerca", "cartella": "Download", "cerca": "attestato haccp", "parole_sue": SUE})["testo"]
ver("Igiene degli alimenti - HACCP" in t, "nella ricerca si vede la riga con la parola rara", t)
ver("In questi «haccp» NON c'e' scritto" in t and "PIU' VICINI" not in t, "l'altro attestato non passa per quello giusto", t)
t = F.esegui({"azione": "cerca", "cartella": "Download", "cerca": "attestato sicurezza", "parole_sue": ["attestato", "sicurezza"]})["testo"]
ver("Sicurezza sul lavoro" in t and "NON c'e' scritto" not in t, "due parole comuni: come prima", t)
ver(parole_dentro._riga("\n".join(ATTESTATO), ["rilasciato"]).startswith("Rilasciato a Latina"), "una parola sola: la sua riga")

AVVISO = ["Avviso ai genitori", "Venerdì 15 la scuola chiude alle 12.", "Chi prende il pulmino lo trova al solito posto.", "La maestra Ines"]
pulita()
d = docx.Document()
for r in AVVISO:
    d.add_paragraph(r)
d.save(DOC / "avviso.docx")
CHIEDE = "Riscrivimi avviso.docx nei Documenti: aggiungi un titolo CHE COSA PORTARE e sotto un elenco con merenda e cappello."
NUOVO = "\n".join([*AVVISO[:3], "# CHE COSA PORTARE", "- Merenda", "- Cappello", AVVISO[3]])
r, volte = jack(CHIEDE, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/avviso.docx"]})], [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/avviso.docx"], "testo": NUOVO, "sostituisci": True})], "Ho aggiunto in avviso.docx il titolo «CHE COSA PORTARE» con merenda e cappello.")
righe = [p.text for p in docx.Document(DOC / "avviso.docx").paragraphs if p.text.strip()]
ver([x.lstrip("•- ") for x in righe] == [*AVVISO[:3], "CHE COSA PORTARE", "Merenda", "Cappello", AVVISO[3]], "il documento c'è una volta sola", righe)
STATO = {"documenti_letti": {"Documenti/avviso.docx": "\n".join(AVVISO)}}
ver(W.c_e_tutto(STATO, {"file": "Documenti/avviso.docx", "testo": NUOVO}) and not W.c_e_tutto(STATO, {"file": "Documenti/avviso.docx", "testo": "- Merenda\n- Cappello"}) and not W.c_e_tutto(STATO, {"file": "Documenti/diario.txt", "testo": NUOVO}) and not W.c_e_tutto({}, {}), "solo le righe nuove vanno ancora in fondo")
fine()
