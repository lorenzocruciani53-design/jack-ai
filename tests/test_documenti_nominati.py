"""Tutti i documenti detti per nome, aperti insieme, e non si conta con meta' dei fogli (2/1/2027)."""
from casa_finta import CASA, DOC, DOWN, fine, jack, pulita, ver
import time
from app import documenti_nominati as N

for frase, atteso in (
    ("I candidati sono in candidati, un Excel nei Documenti, e nella cartella seggi, sempre lì, ci sono i voti. Mi riempi il foglio?", ["Documenti/candidati"]),
    ("Il copione è la volpe e la luna, un Word nei Documenti, e chi fa che cosa sta in chi fa chi, l'Excel lì accanto. Mi prepari un foglio?", ["Documenti/la volpe e la luna", "Documenti/chi fa chi"]),
    ("la piantina per sabato è posti teatro un excel nei documenti dove c'è un nome il posto è preso", ["Documenti/posti teatro"]),
    ("Il modello è modello preventivo, i prezzi sono in listino tende, tutti e due nei Documenti. Fammi il preventivo", ["Documenti/modello preventivo", "Documenti/listino tende"]),
    ("Sono scritte in benzina nuova, nei Download: aggiungile a benzina panda, un Excel nei Documenti", ["Download/benzina nuova"]),
    ("Le regole sono in regole diapositive, un PDF nei Download, e la tesina è rocca di fontanella, un Word nei Documenti", ["Download/regole diapositive", "Documenti/rocca di fontanella"]),
    ("le ho scritte in medicine rimaste nei documenti mi dici quali non bastano", ["Documenti/medicine rimaste"]),
    ("quali vanno bene è spiegato in istruzioni caf, un Word nei Documenti", ["Documenti/istruzioni caf"]),
    ("i conti sono in spese della casa, nei Documenti: quanto ho speso?", ["Documenti/spese della casa"]),
    ("i turni stanno in turni 2027, un foglio Excel sul desktop, e i nomi in personale, sempre lì", ["Desktop/turni 2027", "Desktop/personale"]),
):
    ver(N.detti(frase) == atteso, f"nominati: {frase[:70]}", N.detti(frase))
for frase in ("Fammi un Excel, nei Documenti, con le spese di casa", "scrivimelo in Word, sul desktop", "salvalo in conti nuovi, nei Documenti", "mettili tutti in una cartella parti, nei Documenti", "mettimelo in ordine, sul desktop", "sono in ferie, nei Documenti c'è il modulo",
              "è tutto in disordine, sul desktop", "crea un foglio e mettilo in prove, sul desktop", "sono nella cartella foto, nei Documenti", "sono in camminate, una cartella nei Documenti", "vivo in campagna, in collina", "sono in tre, nei Documenti", "le spese sono in mercatino.xlsx, nei Documenti", "è finito, nei Documenti non c'è più niente",
              "copiala in archivio vecchio, nei Documenti", "come si fa a mettere in fila, nei documenti, le colonne?", "", None, 3, "è giusto il verbale nei documenti?", "è sbagliato qualcosa nei documenti?", "sono confusi nei documenti", "è, nei Documenti", "è nei documenti"):
    ver(N.detti(frase) == [], f"nessuno: {str(frase)[:70]}", N.detti(frase))
SPOGLIO = "I candidati sono in candidati, un Excel nei Documenti, e nella cartella seggi, nei Documenti, ci sono i voti dei tre seggi."
ver(N.mancano(SPOGLIO, ["Documenti/seggi/uno.txt"]) == ["Documenti/candidati"] and N.mancano(SPOGLIO, ["Documenti/candidati.xlsx"]) == ["la cartella Documenti/seggi"] and N.mancano(SPOGLIO, ["Documenti/Candidati.xlsx", "Documenti/Seggi/uno.txt"]) == [], "di quelli nominati, chi manca",
    (N.mancano(SPOGLIO, ["Documenti/seggi/uno.txt"]), N.mancano(SPOGLIO, ["Documenti/candidati.xlsx"])))
ver(N.mancano("in mio.xlsx c'e' il magazzino e in venduto.txt quello che ho venduto: quanto resta?", ["Documenti/venduto.txt"], ["*mio.xlsx", "*venduto.txt"]) == ["mio.xlsx"] and N.mancano("x", ["Documenti/ore di gennaio.docx"], ["Documenti/*gennaio.docx"]) == [] and N.mancano("nella cartella murales, nelle Immagini, ci sono le foto", ["a.xlsx"]) == [], "anche quelli con «.xlsx», e le cartelle di foto non si aspettano",
    (N.mancano("x", ["Documenti/venduto.txt"], ["*mio.xlsx", "*venduto.txt"]), N.mancano("nella cartella murales, nelle Immagini, ci sono le foto", ["a.xlsx"])))
ver(N.mancano("quanto fa in tutto?", ["a.txt"]) == [], "se non ne nomina, non manca niente")

# dal vero: un giro solo, e l'AI li ha tutti davanti
pulita()
(DOC / "candidati.txt").write_text("Ada Pace, 1980\nUgo Neri, 1990\nIvo Riva, 1985", encoding="utf-8")
(DOC / "seggi").mkdir(parents=True, exist_ok=True)
(DOC / "seggi" / "uno.txt").write_text("Ada Pace: 12 voti\nUgo Neri: 7 voti", encoding="utf-8")
(DOWN / "regole voto.txt").write_text("A parità di voti entra il più giovane.", encoding="utf-8")
r, volte = jack("I candidati sono in candidati, un file di testo nei Documenti, le regole sono in regole voto, nei Download, e nella cartella seggi, nei Documenti, ci sono i voti. Scrivimi chi entra.", "Entra Ada Pace con 12 voti.")
prima = str(volte[0])
ver(all(x in prima for x in ("Ivo Riva, 1985", "Ugo Neri: 7 voti", "entra il più giovane")), "li legge tutti insieme, prima che l'AI risponda", prima[-1500:])
pulita()
(DOC / "candidati.txt").write_text("Ada Pace, 1980", encoding="utf-8")
r, volte = jack("I candidati sono in candidati, un file di testo nei Documenti, e le regole sono in regole voto, nei Download. Scrivimi chi entra.", "Entra Ada Pace.")
ver("Ada Pace, 1980" in str(volte[0]) and "regole voto" in str(volte[0]) and "non c'e'" in str(volte[0]), "se uno non c'e', gli altri si leggono e si dice quale manca", str(volte[0])[-900:])
t0 = time.thread_time()
for x in ("in ", "è a ", "sono in lista, nei Documenti ", "è la volpe, un Excel nei ", "in a b c d e f g ", "tutti e due nei Documenti, ", " , "):
    N.detti(x * 2000), N.mancano(x * 2000, ["a"] * 60)
ver(time.thread_time() - t0 < 4, "testi enormi", time.thread_time() - t0)
fine()
