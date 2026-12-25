"""Il valore scritto come lo vuole la pagina lo calcola l'app (app/come_la_vuole.py, 25/12/2026). Senza AI."""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from app import come_la_vuole as C  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:900]}")


OTTO = "Il codice utenza deve avere 8 cifre. Se il tuo è più corto, aggiungi degli zeri davanti fino ad arrivare a 8: per esempio 1234 diventa 00001234."
SOLE = "Il telefono va scritto con le sole cifre, senza spazi, punti o trattini."
for v, riga, atteso in (
        ("55120", OTTO, "00055120"), ("000055120", OTTO, "00055120"), ("00055120", OTTO, ""), ("333 5550118", SOLE, "3335550118"), ("333-555.0118", SOLE, "3335550118"), ("3335550118", SOLE, ""), ("+39 333 5550118", "Phone: digits only", ""),
        ("9 gennaio 2027", "La data va scritta gg/mm/aaaa", "09/01/2027"), ("9/1/2027", "Date must be YYYY-MM-DD", "2027-01-09"), ("09/01/2027", "Datum im Format TT.MM.JJJJ", "09.01.2027"), ("9 gennaio 2027", "Date au format jj/mm/aaaa", "09/01/2027"),
        ("9 gennaio 2027", "Fecha: dd-mm-aaaa", "09-01-2027"), ("9 gennaio 2027", "Use mm/dd/yyyy", "01/09/2027"), ("09/01/2027", "La data va scritta gg/mm/aaaa", ""), ("rssmra80a01h501u", "Il codice fiscale va scritto in maiuscolo", "RSSMRA80A01H501U"),
        ("IT60 X054 2811 1010 0000 0123 456", "L'IBAN va scritto senza spazi", "IT60X0542811101000000123456"), ("12,50", "Use a dot for decimals", "12.50"), ("12.50", "Usa la virgola per i decimali", "12,50"),
        ("3335550118", "Il numero deve cominciare con +39", "+393335550118"), ("+393335550118", "Il numero deve cominciare con +39", ""), ("55120", "Il codice utenza deve avere 8 cifre", ""), ("olga marini", "Il nome con l'iniziale maiuscola", "Olga Marini"),
        ("Olga", "Il nome è obbligatorio", ""), ("55120", "Der Code muss acht Ziffern haben, mit Nullen davor", "00055120"), ("12 34 56", "code must be 6 digits", "123456"), ("via Carducci 7", "L'indirizzo non è valido", ""),
        ("Olga Marini", "Inserisci nome e cognome senza numeri", ""), ("olga@posta.test", "La mail va scritta senza spazi", ""), ("", OTTO, ""), ("ciao", OTTO, "")):
    ver(C.scritto_bene(v, riga) == atteso, f"«{v}», e la pagina dice «{riga[:50]}»: {f'«{atteso}»' if atteso else 'niente da proporre'}", C.scritto_bene(v, riga))
E = {5: ("campo di testo", "Nome e cognome", "Olga Marini"), 7: ("campo di testo", "Codice utenza", "55120"), 8: ("campo di testo", "Telefono", "333 5550118"), 9: ("casella", "Divano", "spuntata")}
ver(C.correzioni([OTTO, SOLE], E) == ([{"numero": 7, "nome": "Codice utenza", "testo": "00055120"}, {"numero": 8, "nome": "Telefono", "testo": "3335550118"}], []), "ogni riga trova il suo campo", C.correzioni([OTTO, SOLE], E))
ver(C.correzioni(["Il codice utenza deve avere 8 cifre"], E) == ([], ["«Codice utenza»: adesso ne ha 5, e ne vuole 8"]), "se gli zeri non li dice, non li inventa: dice quante ne mancano", C.correzioni(["Il codice utenza deve avere 8 cifre"], E))
ver(C.correzioni(["Formato: 8 cifre, con gli zeri davanti"], E) == ([], []) and C.correzioni(["Formato: 8 cifre, con gli zeri davanti"], {7: E[7]})[0] == [{"numero": 7, "nome": "Codice utenza", "testo": "00055120"}], "se non dice quale campo, solo quando ce n'e' uno")
ver(C.correzioni([], E) == ([], []) and C.correzioni([OTTO], {}) == ([], []), "senza righe o senza campi: niente")
t0 = time.time()
for lungo in ("gg/" * 9000, "8 " * 9000 + "cifre", "senza " * 6000, "cominciare con " * 3000, "a" * 40000, "1" * 40000, "«" * 9000):
    C.scritto_bene(lungo, lungo), C.correzioni([lungo] * 40, {i: ("campo di testo", f"Codice {lungo[:50]}", "55120") for i in range(60)})
ver(time.time() - t0 < 3, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")
print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
