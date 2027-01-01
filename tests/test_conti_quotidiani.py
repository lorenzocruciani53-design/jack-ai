"""Conti di tutti i giorni dati all'AI gia' fatti (app/conti_quotidiani.py, 1/1/2027). Nomi di fantasia."""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import conti_comuni, conti_detti  # noqa: E402

male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:300])


for chiesto, dentro in (("20 sigarette al giorno a 6 euro il pacchetto, quanto spendo in un anno?", "2.190 € all'anno"), ("fumo 10 sigarette al giorno, 6 euro al pacchetto, quanto spendo?", "3 € al giorno"), ("quanto misura la diagonale di un tv 120x68 cm in pollici?", "54,3 pollici"),
                        ("quanto rende 5000 euro al 2% in un anno?", "100 € lordi; tolta la tassa del 26%"), ("ricetta per 4 con 320 g di pasta, per 7 quanta?", "560 g di pasta"), ("dosi per 4: 300 g di farina, 2 uova e 100 ml di latte, per 6 persone?", "450 g di farina, 3 uova"),
                        ("lavoro 6 ore al giorno a 9 euro per 22 giorni quanto guadagno?", "1.188 €"), ("un'auto da 18000 euro perde il 20% l'anno, quanto vale dopo 3 anni?", "9.216 €"), ("se aumento 1200 euro del 4% quanto diventa?", "1.248"), ("abbonamento 9,99 al mese o 89 all'anno, cosa conviene?", "30,88 € in meno"),
                        ("se dormo alle 23:30 e mi sveglio alle 6:45 quanto ho dormito?", "7 ore e 15 minuti"), ("vado a letto alle 11 e mi sveglio alle 7, quante ore dormo?", "sono 8 ore"), ("vado a letto a mezzanotte e mezza? no", ""), ("ho 3 turni da 7 ore e mezza, quante ore?", "22 ore e 30 minuti"),
                        ("60 euro di benzina a 1,75 al litro quanti litri sono?", "34,29 litri"), ("quanto fa il 20% di mancia su 45 euro?", "9 €; in tutto 54 €"), ("la metà di un terzo di 90", "di questo è 15"), ("18 mesi a 24,90 euro quanto fa in tutto?", "448,20 €"),
                        ("quanti giorni ci vogliono per leggere 400 pagine a 25 al giorno?", "16 giorni"), ("se 3 mele costano 2,40 quanto costano 7 mele?", "5,60 €"), ("quanto consuma una lavatrice al mese se faccio 4 lavaggi a settimana da 1 kWh a 0,28?", "4,85 € al mese"),
                        ("bolletta 130 euro in 4 persone di cui uno c'era solo metà mese", "37,14 €"), ("quanti scatoloni 40x30x30 stanno in un furgone da 8 metri cubi?", "222 senza vuoti")):
    note = conti_detti.fatti(chiesto)
    chk(chiesto, (len(note) == 1 and dentro in note[0]) if dentro else True, note)
for chiesto in ("20 sigarette al giorno da 15 anni, a 6 euro il pacchetto, quanto ho speso?", "aumento dello stipendio del 4% su 1200 euro dal 2027", "per 4 persone ho 320 g di pasta, cottura per 7 minuti", "quanto costa un abbonamento a 9,99 al mese?", "sono andato a letto alle 23, mi sveglio alle 6 e poi alle 7: quanto dormo?",
                "3 mele costano 2,40 e 2 pere 1,80, quanto costano 7 mele?", "un prestito di 5000 euro al 2% in 24 rate, che rata?"):
    from app import conti_quotidiani
    t = conti_detti.re.sub(r"\s+", " ", conti_detti.cifre(chiesto).translate(str.maketrans("àèéìòù", "aeeiou"))).lower()
    chk(f"tace: {chiesto}", conti_quotidiani.fatti(t) == [], conti_quotidiani.fatti(t))
note = conti_detti.fatti("che voto mi serve per avere la media dell'8 se ho 7, 7 e 8?") or conti_comuni.fatti("che voto mi serve per avere la media dell'8 se ho 7, 7 e 8?", [])
chk("il voto che serve per la media dell'8", "col prossimo voto serve 10" in str(note), note)
t0 = time.perf_counter()
for brutto in ("per 4 " * 99, "3 mele costano " * 39, "a letto alle 11 " * 36, "40x30x30 " * 65, "1 " * 299, "% " * 299):
    conti_detti.fatti(brutto + "?")
chk("testi strani: veloce", time.perf_counter() - t0 < .8, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
