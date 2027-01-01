"""«Fammi un file da importare nel calendario, mettimelo sul desktop» (1/1/2027, AI vera): il computer lo rifiutava («non e' un file .ics»), e prima ancora l'app lo fermava perche' nel calendario mancava «[Pagina 2]»."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docx  # noqa: E402
from casa_finta import DOC, SC, fine, jack, ver  # noqa: E402

from app import appunti_interi, file_per_app, nella_cartella  # noqa: E402

FOGLIO = ["STUDIO DI FISIOTERAPIA LA QUERCIA", "Via delle Ginestre 14, Borgo Vecchio", "Ogni seduta dura 45 minuti.", "1. martedì 9 febbraio, ore 10:30", "2. venerdì 19 febbraio, ore 15:00", "3. martedì 2 marzo, ore 10:30", "Per disdire telefonare almeno un giorno prima."]
d = docx.Document()
for riga in FOGLIO:
    d.add_paragraph(riga)
d.save(str(DOC / "promemoria sedute.docx"))
CHIEDE = ("In promemoria sedute.docx, nei Documenti, ci sono le date della fisioterapia: mi fai un file da importare nel calendario del telefono con tutti gli appuntamenti, quanto durano e l'indirizzo? "
          "Quella di venerdì 19 febbraio l'hanno spostata a lunedì 22, stessa ora. Un avviso il giorno prima di ognuna. Mettimelo sul desktop.")
LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/promemoria sedute.docx"]})]
VIA = "Via delle Ginestre 14, Borgo Vecchio"
TESTA = ["Titolo", "Data gg/mm/aaaa", "Inizio", "Fine", "Luogo", "Avviso"]
RIGHE = [["Fisioterapia", "09/02/2027", "10:30", "11:15", VIA, "1 giorno prima"], ["Fisioterapia", "22/02/2027", "15:00", "15:45", VIA, "1 giorno prima"], ["Fisioterapia", "02/03/2027", "10:30", "11:15", VIA, "1 giorno prima"]]
DETTO = "Il file «Fisioterapia.ics» è sul Desktop: tre appuntamenti da 45 minuti, con l'indirizzo e l'avviso il giorno prima. Quello del 19 febbraio è già spostato a lunedì 22, alle 15."
r, volte = jack(CHIEDE, LEGGI, [("crea_file", {"formato": "calendario", "titolo": "Fisioterapia", "tabella": [TESTA, *RIGHE]})], *[DETTO] * 4)
fatti = list(SC.glob("*.ics"))
ver(len(fatti) == 1, "il file per il calendario sta sul Desktop", (fatti, [str(m.get("content"))[:300] for m in volte[-1] if m.get("role") == "tool"][-1:]))
dentro = fatti[0].read_bytes() if fatti else b""
ver(dentro.startswith(b"BEGIN:VCALENDAR\r\n") and dentro.count(b"BEGIN:VEVENT") == 3 and b"\n" not in dentro.replace(b"\r\n", b""), "intero, con le righe che finiscono come vuole un calendario", dentro[:80])
ver(b"20270222T150000" in dentro and b"20270219" not in dentro and dentro.count(b"BEGIN:VALARM") == 3, "con la data spostata e gli avvisi")
note = [str(m["content"])[50:260] for v in volte for m in v if m.get("role") == "user" and "Jack, non dell'utente" in str(m.get("content"))]
ver(not note and r["reply"].startswith(DETTO) and "Attenzione" not in r["reply"], "al primo colpo", (note, r["reply"][-300:]))

for detta, vuole in (("Data gg/mm/aaaa", "data"), ("Data (gg/mm/aaaa)", "data"), ("Inizio hh:mm", "inizio"), ("Data GG/MM/AAAA", "data"), ("Data dd/mm/yyyy", "data"), ("Data", "data"), ("Ora inizio", "inizio")):
    voci = file_per_app._voci([["Titolo", *(["Data"] if vuole != "data" else []), detta], ["Cena", *(["01/02/2027"] if vuole != "data" else []), "x"]], file_per_app._COLONNE_EVENTI, "data")
    ver(voci[0].get(vuole) == "x", f"la colonna «{detta}»", voci)
ver(nella_cartella.da_mandare("elenco.csv", "\ufeffNome;Città\r\nAda;Forlì\r\n".encode()) == {"testo": "Nome;Città\nAda;Forlì\n"}, "una tabella .csv viaggia da testo")
ver(set(nella_cartella.da_mandare("a.docx", b"PK\x03\x04")) == {"dati"}, "un Word no")
ver(not appunti_interi._APPUNTI.search("tutti gli appuntamenti della mamma") and appunti_interi._APPUNTI.search("dai miei appunti fammi un verbale"), "gli appuntamenti non sono appunti")
ver(appunti_interi.righe_fuori("[Pagina 1]\nAda Rossi porta il pane\nUgo Berti porta il vino\n[Pagina 2]\nInes Verdolini porta la torta", "Ada Rossi: pane. Ugo Berti: vino. Ines Verdolini: torta.") == [], "«[Pagina 2]» l'ha scritto l'app")
fine()
