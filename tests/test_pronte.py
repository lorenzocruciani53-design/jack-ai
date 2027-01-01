"""Le risposte che il programma da' da solo, anche a chi parla: numeri a parole, «allora senti», «secondo te» (app/pronte.py, 1/1/2027). Senza AI."""
import pathlib
import sys
import time
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import codice_qr, conti_detti, pronte, ragionamento, tempo  # noqa: E402

ROMA = ZoneInfo("Europe/Rome")
ORA = datetime(2027, 1, 1, 9, 20, tzinfo=ROMA)
male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:300])


for detto, dentro in (("allora senti quanti grammi sono due etti", "200 grammi"), ("come si scrive in numeri romani duemilaventisette", "MMXXVII"), ("ehm quanto sono trenta miglia in chilometri secondo te", "48,28"), ("quanto manca alle cinque e mezza", "8 ore e 10 minuti** alle 17:30"),
                      ("quanto manca alle 11?", "1 ora e 40 minuti** alle 11:00"), ("quanto manca alle 18?", "8 ore e 40 minuti** alle 18:00"), ("quanto manca a mezzogiorno?", ""), ("quanto manca alle sette di mattina", "21 ore e 40 minuti** alle 07:00 di domani"), ("quanto manca alle otto meno un quarto di sera", ""),
                      ("fra tre ore che ore sono", "12:20"), ("tra 90 minuti che ore sono?", "10:50"), ("fra due ore e mezza che ore saranno?", "11:50"), ("che ore sono fra 20 ore?", "05:20** di domani"), ("quanti anni ha uno del millenovecentottantacinque", "**42**"),
                      ("ma dimmi quanti giorni ha il duemilaventotto", ""), ("fammi l'elenco dei multipli di sette fino a settanta", "63, 70."), ("quante esse ci sono in sasso", "**3 volte**"), ("ordina queste cose in ordine alfabetico pera mela arancia", "arancia, mela, pera")):
    r = pronte.risposta(detto, ORA)
    chk(detto, dentro in r, r)
r = pronte.risposta("scegli un numero da uno a dieci", ORA)
chk("un numero da uno a dieci", r and 1 <= int("".join(c for c in r if c.isdigit())) <= 10, r)
sera = datetime(2027, 1, 1, 22, 0, tzinfo=ROMA)
chk("di sera, «alle 7» e' domattina", "9 ore** alle 07:00 di domani" in pronte.risposta("quanto manca alle 7?", sera), pronte.risposta("quanto manca alle 7?", sera))
for detto in ("quanto manca alle elezioni?", "scrivi in morse due", "fra tre ore passa il treno", "ordina in ordine alfabetico i nomi della classe", "sei bravo a fare i conti?", "metti in ordine i file del desktop", "scegli un ristorante per due", "allora", "ciao", "secondo te", "", None, 5):
    r = pronte.risposta(detto, ORA)
    chk(f"tace: {detto}", r == "" or detto == "scrivi in morse due" and "-.. ..- ." in r, r)
# Il sei e l'uno, numeri o no.
for detto, atteso in (("ho preso sei sette e otto", "ho preso 6 7 e 8"), ("ho preso sei, sette e otto", "ho preso 6, 7 e 8"), ("ho preso sei e mezzo", "ho preso 6 e mezzo"), ("da uno a dieci", "da 1 a 10"), ("sei bravo", "sei bravo"), ("sei uno stupido", "sei uno stupido"), ("sei e sarai sempre", "sei e sarai sempre"), ("da uno a caso", "da uno a caso")):
    chk(f"cifre: {detto}", conti_detti.cifre(detto) == atteso, conti_detti.cifre(detto))
# L'anno con due cifre.
for detto, atteso in (("il quindici agosto del novanta", "agosto del 1990"), ("il 3 maggio dell'85", "maggio dell'1985"), ("il 2 giugno del '46", "1946"), ("il 4 marzo del 12", "2012"), ("il 3 maggio del 50% in più", "50%"), ("il saldo di maggio del 30 euro", "30 euro"), ("nato il 5 aprile del settantadue", "1972")):
    chk(f"anno: {detto}", atteso in tempo.anni_in_cifre(detto), tempo.anni_in_cifre(detto))
nota = ragionamento.fatti_certi("che giorno era il quindici agosto del novanta", ORA.replace(tzinfo=None))
chk("quel giorno, non il prossimo", "mercoledì 15 agosto 1990" in nota, nota)
# Il QR detto a voce.
chk("QR con scritto ciao", codice_qr.cosa_metterci("fammi un qr code con scritto ciao") == ("ciao", "mostra il testo «ciao»"), codice_qr.cosa_metterci("fammi un qr code con scritto ciao"))
chk("QR col mio sito: manca l'indirizzo", codice_qr.cosa_metterci("fammi un qr code con scritto il mio sito") == ("", ""), codice_qr.cosa_metterci("fammi un qr code con scritto il mio sito"))
t0 = time.perf_counter()
for brutto in ("allora " * 31, "uno due " * 27, "secondo te " * 20, "quanto manca alle " * 12, "sei e " * 36, " " * 219):
    pronte.risposta(brutto, ORA)
chk("testi strani: veloce", time.perf_counter() - t0 < .5, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
