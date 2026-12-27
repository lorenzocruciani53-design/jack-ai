"""«La bici 12 è già in riparazione, non c'è nulla da fare», e ce l'aveva appena messa Jack (app/l_ho_fatto_io.py, 26/12/2026). Tutto finto: niente rete, niente AI.

    python tests/test_l_ho_fatto_io.py
"""
import os
import pathlib
import sys
import time

os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="1")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import l_ho_fatto_io as L, note_tradotte, quello_giusto  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:900]}")


def finestra(righe, titolo="Noleggio Verdolini"):
    return f"Cliccato.\n\nAdesso, finestra «{titolo}» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: Numero | Modello | Colore | Stato)\n" + "\n".join(f"{i}. riga: {r}" for i, r in enumerate(righe, 1))


def dopo(*elenchi):
    s = {"sul_pc": True}
    for righe in elenchi:
        quello_giusto.segna(s, finestra(righe), "metti in riparazione la bici 12")
    return s


PRIMA = ["5 | City donna | blu | Libera", "12 | City donna | rossa | Libera", "14 | Tandem | giallo | Fuori"]
ADESSO = ["5 | City donna | blu | Libera", "12 | City donna | rossa | In riparazione (scelta)", "14 | Tandem | giallo | Fuori"]
BICI = dopo(PRIMA, ADESSO)
CODA = "\n\nL'ho appena cambiato io: prima era «Libera», adesso è «In riparazione»."
ver(L.righe(BICI) == [("12, City donna, rossa", "Libera", "In riparazione")], "la riga che e' cambiata, senza il segno di quella scelta", L.righe(BICI))
for detta in ("La bici 12 è già in stato **In riparazione** nella tabella. Non c'è nulla da fare altro: l'obiettivo è già raggiunto.", "La bici 12 risulta già in riparazione.", "Era già in riparazione, la City donna rossa: non c'erano modifiche da fare.",
              "Per la bici 12 non c'è niente da cambiare: è in riparazione.", "Bike 12 is already «In riparazione», nothing to do.", "Fahrrad 12 ist bereits «In riparazione».", "Le vélo 12 est déjà «In riparazione».", "La bici 12 ya está «In riparazione»."):
    ver(L.verita(BICI, detta) == detta + CODA, f"dice «è già così», e l'ha cambiato lui: «{detta[:60]}»", L.verita(BICI, detta))
for detta in ("Fatto: la bici 12 è in riparazione.", "La bici 12 adesso è in riparazione.", "Ho messo la bici 12 in riparazione, ed è già salvato.", "La bici 12 è già stata messa in riparazione: è passata da «Libera» a «In riparazione».", "La bici 5 è già libera.",
              "La bici 14 è già fuori, la 12 no.", "Prima era libera, adesso la 12 è già in riparazione.", "Non trovo la bici 21.", "", "I've set bike 12 to «In riparazione», it's already saved.", "Il programma è già aperto."):
    ver(L.verita(BICI, detta) == detta, f"qui non si aggiunge niente: «{detta[:60]}»", L.verita(BICI, detta))
ver(L.verita(dopo(PRIMA), "La bici 12 è già libera, non c'è niente da fare.").endswith("fare."), "non e' cambiato niente: era davvero gia' cosi'")
ver(L.verita(dopo(ADESSO, ADESSO), "La bici 12 è già in riparazione.").endswith("riparazione."), "era gia' in riparazione dall'inizio: ha ragione lui")
ver(L.verita(dopo(PRIMA, ["12 | City donna | blu | In riparazione"]), "La 12 è già in riparazione.").endswith("riparazione."), "cambiate due caselle: non si sa che cosa dire, e si tace")

# ---- chiede il permesso di una cosa gia' fatta
for detta in ("La bici 12 è libera.\n\nVuoi che la metta in riparazione?", "Vuoi che io:\n- Selezioni la bici 12?\n- Poi clicchi «Manda in riparazione»?"):
    ver(L.verita(BICI, detta) == "Fatto: «12, City donna, rossa» adesso è «In riparazione», prima era «Libera».", f"al posto della domanda, quello che e' successo: «{detta[:40]}…»", L.verita(BICI, detta))
for detta in ("Ho messo la bici 12 in riparazione. Vuoi che stampi la scheda?", "Vuoi che mandi la ricevuta a Verdolini?", "La 14 è fuori: vuoi che la segni come rientrata?"):
    ver(L.verita(BICI, detta) == detta, f"una domanda su un'altra cosa resta: «{detta[:60]}»", L.verita(BICI, detta))

# ---- le parole cambiate in un file
F = {"sul_pc": True, "fatti_pc": [("pc_file_cambia", "{}", "PC1: Cambiato «Consegna prevista: 15 gennaio 2027» → «Consegna prevista: 30 gennaio 2027» in Documenti/preventivo bagno.docx, controllato: 1 punto, e il resto e' rimasto com'era.")]}
ver(L.verita(F, "Nel preventivo bagno.docx la consegna è già indicata come il 30 gennaio, quindi non c'erano modifiche da fare.").endswith("prima era «Consegna prevista: 15 gennaio 2027», adesso è «Consegna prevista: 30 gennaio 2027»."), "nel file la data l'ha cambiata lui")
for detta in ("Ho corretto la consegna nel preventivo: adesso è il 30 gennaio.", "Il file preventivo bagno.docx è già aperto.", "Nel contratto la scadenza è già il 30 giugno."):
    ver(L.verita(F, detta) == detta, f"e qui niente: «{detta[:60]}»", L.verita(F, detta))

# ---- in inglese la nota e' in inglese; dati storti e testi enormi
inglese = "I looked at the table and bike 12 is already «In riparazione», so there is nothing to do."
ver(note_tradotte.nella_sua(L.verita(BICI, inglese), "put bike 12 in for repair").endswith("I've just changed it: it was “Libera” before, now it's “In riparazione”."), "la nota nella lingua della risposta", note_tradotte.nella_sua(L.verita(BICI, inglese), ""))
for s in ({}, {"tabelle_viste": None}, {"tabelle_viste": {"x": {}}}, {"tabelle_viste": {"x": {"prima": {"1": ("1",)}, "adesso": {"1": ("1", None, 3)}}}}, {"fatti_pc": [("pc_file_cambia", None, None)]}, {"fatti_pc": None}):
    ver(L.verita(s, "È già tutto a posto.") == "È già tutto a posto.", f"stato a meta': {str(s)[:50]}")
ver(L.verita(BICI, None) is None, "risposta che non e' un testo")
t0 = time.time()
grande = dopo([f"{i} | {'x' * 300} | rosso | Libera" for i in range(400)], [f"{i} | {'x' * 300} | rosso | In riparazione" for i in range(400)])
for x in ("gia " * 1400, "e " * 2900, "ho " * 1900, "ich habe " * 600, "a" * 5900, "non c'erano altre " * 300):
    L.verita(grande, x + " già in riparazione"), L.verita(grande, x + " vuoi che lo faccia?")
ver(time.time() - t0 < 2, "svelta con testi grandi", f"{time.time() - t0:.2f} s")

print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
