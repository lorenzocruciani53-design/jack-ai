"""Le domande corte con una risposta sola, senza AI (app/risposte_svelte.py, 1/1/2027). Nomi di fantasia."""
import pathlib
import sys
import time
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import risposte_svelte as R, tempo  # noqa: E402

ORA = datetime(2027, 1, 1, 9, 20, tzinfo=ZoneInfo("Europe/Rome"))   # un venerdì
male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:300])


for chiesto, dentro in (("Lunedì prossimo che giorno è?", "lunedì 4 gennaio"), ("venerdì prossimo che giorno è?", "8 gennaio**, fra 7"), ("che giorno è il prossimo sabato?", "sabato 2 gennaio**, domani. Se intendi quello della settimana dopo, è il 9"),
                        ("quanti giorni ha il 2028?", "**366 giorni**: è bisestile"), ("quanti giorni ha il 2100?", "365 giorni**: non è"), ("quanti giorni ha febbraio 2028?", "**29 giorni**"), ("quanti giorni ha aprile?", "**30 giorni**."), ("quanti giorni ha l'anno?", "365 giorni"),
                        ("quando cade Pasqua nel 2028?", "domenica 16 aprile 2028"), ("quando è Pasqua?", "28 marzo 2027"), ("quando è Carnevale 2027?", "martedì 9 febbraio 2027"), ("quando finisce l'ora legale nel 2027?", "31 ottobre 2027**: alle 3 si torna alle 2"),
                        ("quando inizia l'ora legale?", "28 marzo 2027**: alle 2 si passa alle 3"), ("quante settimane mancano all'estate?", "**24 settimane e 3 giorni** (171"), ("quanti giorni mancano a Natale?", "**358 giorni**"), ("quanto manca a Ferragosto?", "domenica 15 agosto"),
                        ("quanti mesi sono 20 settimane?", "4,6 mesi"), ("quanti secondi ci sono in una giornata?", "86.400"), ("quante ore ci sono in una settimana?", "168 ore"), ("100 minuti quante ore sono?", "1 ora e 40 minuti"), ("quanti minuti sono 2,5 ore?", "150 minuti"),
                        ("quanti ml sono 2 cucchiai?", "30 ml"), ("quanti ml sono tre cucchiaini?", "15 ml"), ("quanti cl sono mezzo bicchiere?", "10 cl"), ("ho 3/4 di litro, quanti bicchieri da 20 cl riempio?", "3 bicchieri** pieni, e avanzano 150 ml"),
                        ("se compro 12 uova a 3,60 euro quanto costa un uovo?", "**0,30 €** l'uno"), ("6 bottiglie a 15 euro quanto costa una bottiglia?", "**2,50 €** ciascuna"), ("quanto consuma un forno da 2000 watt acceso 1 ora?", "**2 kWh**"),
                        ("scomponi in fattori primi 360", "2³ × 3² × 5"), ("scomponi 97", "numero primo"), ("converti 1011 binario in decimale", "**11**"), ("FF esadecimale in decimale", "**255**"), ("quanto è l'ipotenusa con cateti 3 e 4?", "**5**"),
                        ("inverti la parola anagramma", "ammargana"), ("come si scrive Anna al contrario?", "palindromo")):
    r = R.risposta(chiesto, ORA)
    chk(chiesto, dentro in r, r)
for chiesto in ("inverti l'ordine delle pagine", "quanti giorni ha il prossimo mese?", "quando cade la prima neve?", "quanto consuma una panda?", "quanti ml sono 2 cucchiai di farina?", "quante ore di ferie ho?", "lunedì prossimo ho il dentista", "ricordami lunedì prossimo che giorno è",
                "converti 1011 in decimale e spiegami come si fa", "scomponi il problema in passi", "quanti mesi sono che non piove?", "venerdì prossimo", "12 euro a 3 quanto costa?", "3 kg a 6 euro quanto costa un kg?", "quanto manca a Roma?", "quanti giorni ha febbraio e perché?", "quando finisce la scuola?",
                "converti 250 in base 10", "quanto consuma un forno da 2000 watt e quanto inquina?", "x" * 400, "", None):
    chk(f"tace: {str(chiesto)[:60]}", R.risposta(chiesto, ORA) == "", R.risposta(chiesto, ORA))
nota = str(tempo.conti_di_tempo("quando cade Pasqua nel 2028?", ORA) if hasattr(tempo, "conti_di_tempo") else "2028")
chk("la nota sulle date non dice il 2027", "2028" in nota or not nota, nota)
t0 = time.perf_counter()
for brutto in ("quanto " * 24, "inverti " + "a " * 70, "ho 1/2 " * 24, "1" * 169, "12 uova a " * 16):
    R.risposta(brutto, ORA)
chk("testi strani: veloce", time.perf_counter() - t0 < .3)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
