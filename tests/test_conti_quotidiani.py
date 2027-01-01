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
for chiesto, dentro in (("divido il conto di 86,50 in 5 con 10% di mancia", "19,03 € a testa"), ("ho dormito dalle 23:40 alle 6:55", "7 ore e 15 minuti"), ("la bolletta è di 128 euro per 2 mesi in 3 persone", "21,33 € a testa"), ("ho 3 figli di 5, 8 e 12 anni, quanto fa la somma delle età", "25 anni"),
                        ("2000 euro al 3% per 5 anni", "2.318,55 €"), ("quanto è il 4% di interesse su 1500", "60 € all'anno"), ("12 caffè a 1,20", "14,40 €"), ("auto 130 km/h per 2 ore e 15", "292,5 km"), ("3 kg di mele a 1,80 al chilo e 2 kg di pere a 2,40", "in tutto 10,20 €"), ("quanti bicchieri da 200 ml in 1,5 litri", "7 bicchieri pieni"),
                        ("bevo 2 litri al giorno quanti in un anno", "730 litri"), ("stampo 3 copie di 48 pagine fronte retro quanti fogli", "72 fogli"), ("quanta ghiaia per 10 mq alta 5 cm", "0,5 metri cubi"), ("quanto terriccio per 2 mq alto 10 cm", "4 sacchi da 50 litri")):
    note = conti_detti.fatti(chiesto)
    chk(chiesto, dentro in str(note), note)
for chiesto in ("quanti fogli a4 ci stanno in un pacco da 2,5 kg", "500 g a 2,50 e 750 g a 3,45: quanto spendo?", "abbiamo vinto 3 set a 1, quanto manca alla finale?", "ho 2 figli a 12 km da scuola, quanto ci metto?", "quanto costano 4 gomme a 17 pollici?", "una bolletta di 128 euro", "quanta sabbia c'è nel deserto?", "vendo 12 caffè a 1,20, quanto guadagno?", "2 litri al giorno fanno bene?"):
    chk(f"tace: {chiesto}", conti_detti.fatti(chiesto) == [], conti_detti.fatti(chiesto))
note = conti_comuni.fatti("da fahrenheit 98.6 a celsius", [])
chk("i Fahrenheit detti prima del numero", "98,6 °F sono 37 °C" in str(note), note)
t0 = time.perf_counter()
for brutto in ("per 4 " * 99, "3 mele costano " * 39, "a letto alle 11 " * 36, "40x30x30 " * 65, "1 " * 299, "% " * 299, "3 kg di mele a 1,80 " * 29, "2 litri al giorno " * 33, "di 5, " * 99):
    conti_detti.fatti(brutto + "?")
chk("testi strani: veloce", time.perf_counter() - t0 < .8, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
