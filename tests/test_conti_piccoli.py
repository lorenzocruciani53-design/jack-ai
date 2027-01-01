"""Le richieste piccole con una risposta sola (app/conti_piccoli.py, 1/1/2027): giuste, e mai al posto di una domanda vera."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_SFONDO="", AMMINISTRATORI="")
os.environ.setdefault("SECRET_KEY", "t")
import math, pathlib, random, sys, time
from datetime import date
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import conti_detti, conti_piccoli as C

male = []
def chk(nome, c, extra=""):
    print("OK  " if c else "FAIL", nome, "" if c else repr(extra)[:300])
    male.extend([] if c else [nome])

OGGI = date(2027, 1, 1)
for chiesto, dentro in {
    "un'ora e mezza quanti minuti sono": "**90 minuti**", "quanti minuti sono 2 ore e un quarto?": "**135 minuti**", "quanto fa un terzo di due quarti": "**1/6**", "quanto fa un mezzo più un terzo": "**5/6**",
    "quanti centesimi sono 2,35 euro": "**235 centesimi**", "quante monete da 20 centesimi servono per fare 5 euro": "**25 monete**", "il resto di 100 diviso 7": "**2**: 100 = 7 × 14 + 2",
    "quanto pago di iva su 250 euro": "**55 €**", "uno sconto del 20% e poi un altro del 10% quanto è in tutto": "**28%**", "ho 7 monete da 2 euro e 5 da 50 centesimi quanto ho": "**16,50 €**",
    "un numero più il suo doppio fa 36, che numero è": "**12**", "un chilo e mezzo quanti grammi sono": "**1.500 grammi**", "quanti grammi sono 2 etti e mezzo": "**250 grammi**",
    "Scrivi 1994 in numeri romani": "**MCMXCIV**", "quanto fa MCMXCIV?": "**1994**", "255 in esadecimale": "**FF**", "che numero è 1010 in binario?": "**10**", "scrivi 10 in binario": "**1010**",
    "scomponi 360 in fattori primi": "2³ × 3² × 5", "mcm di 12 e 18": "**36**", "massimo comun divisore tra 48, 36 e 60": "**12**", "97 è primo?": "**Sì**", "91 è primo?": "7 × 13",
    "scrivi in lettere 1.245,50 euro": "**milleduecentoquarantacinque/50**", "scrivi 1.000.000 in lettere": "**un milione**", "scrivi in lettere 2.301.003": "**due milioni trecentounmilatré**",
    "trasforma in maiuscolo: perché no": "PERCHÉ NO", "metti tutto in minuscolo: CIAO Ada": "ciao ada", "scrivi al contrario: buongiorno": "**onroignoub**", "conta le parole: la casa è bella": "4 parole",
    "metti in ordine alfabetico: mela, pera, arancia e fico": "arancia, fico, mela, pera", "metti in ordine alfabetico:\n- Zeno\n- Élia\n- Ada": "Ada\nÉlia\nZeno", "metti in ordine decrescente: 12; 3,5; 45": "45; 12; 3,5",
    "togli i doppioni: 3, 5, 3, 8, 5, 1": "3, 5, 8, 1", "togli i doppioni: Ada, Leo": "nessun doppione", "quante ore ho lavorato: 8:30-13:00 e 14:15-18:00?": "**8 ore e 15 minuti**, cioè 8,25 ore",
    "quante ore ho lavorato dalle 22 alle 6?": "**8 ore**", "area di un cerchio di raggio 7": "**153,94**", "ipotenusa di 5 e 12": "**13**", "quanti secondi ci sono in una settimana?": "**604.800 secondi**",
    "70 kg in libbre": "**154,32 libbre**", "quanti cm sono 5 piedi e 9 pollici?": "**175,3 cm**", "quante miglia sono 10 km?": "6,214", "quanto consumo se faccio 420 km con 27 litri?": "**15,6 km con un litro**, cioè 6,4",
    "scorpora l'iva al 22% da 340 euro": "**278,69 €**", "stipendio 1450 al mese per 13 mensilità quanto fa l'anno?": "**18.850 € l'anno**", "prossimo anno bisestile": "**2028**", "il 2100 è bisestile?": "**No**",
    "che segno zodiacale è il 25 dicembre?": "**Capricorno**.", "che segno è il 3 gennaio?": "**Capricorno**.", "che segno zodiacale è il 23 settembre?": "a cavallo", "Jack, mi dici 2027 in numeri romani per favore?": "MMXXVII",
}.items():
    r = C.risposta(chiesto, OGGI)
    chk(chiesto.replace("\n", " / ")[:60], dentro in r, r)

for chiede, vuole in (("3x2 su un prodotto da 4,50", "**9 €** invece di 13,50"), ("5 persone dividono 87,50", "**17,50 € a testa**."), ("3 persone dividono 100", "manca 1 centesimo"), ("da 80 a 60 quanto è di sconto", "**25% in meno**"),
                      ("da 60 a 80 quanto è in percentuale", "**33,3% in più**"), ("quanti litri sono 3 bottiglie da 75 cl", "**2,25 litri**"), ("ipotenusa 6 e 8", "**10**"), ("quanti cucchiai sono 50 ml", "**5 cucchiai**"), ("come si calcola la media", "**quanti sono**")):
    chk(f"conti di ogni giorno: {chiede}", vuole in C.risposta(chiede, OGGI), C.risposta(chiede, OGGI))
chk("... e tacciono quando non torna", not any(C.risposta(x, OGGI) for x in ("2x3 su un prodotto da 4", "da 60 a 80 quanto è di sconto", "4 persone dividono una casa da 800 euro", "1 persone dividono 30", "quanti cucchiai di zucchero sono 50 ml", "da 0 a 50 quanto è in più", "ipotenusa 0 e 3")))

for altro in ("quanto costa 340 euro senza iva al 22%?", "1010 in binario", "metti in ordine la cartella Download", "metti in ordine alfabetico i file", "togli i doppioni dal foglio", "scrivi un messaggio in maiuscolo per Ada: auguri",
              "che segno è?", "scrivi in lettere", "quante ore ho lavorato questa settimana?", "scrivi 5 idee per cena", "converti il file in pdf", "quanto fa MIMI?", "quanti metri sono 3 kg?", "che numero è CIAO?",
              "scomponi il problema in passi", "metti in ordine crescente: mela, 3", "conta le parole del documento", "il 2027 è un buon anno?", "quanti giorni mancano al 2028?", "ho lavorato 8:30-13, quanto mi devono?",
              "97 è primo in classifica?", "area di un cerchio di raggio 7 e spiegami la formula", "31 febbraio che segno è", "I", "", None, 7):
    chk(f"non e' sua: {altro!r}", C.risposta(altro, OGGI) == "", C.risposta(altro, OGGI))

chk("numeri romani andata e ritorno", all(C.da_romano(C.romano(n)) == n for n in range(1, 4000)))
chk("romani scritti male", not any(C.da_romano(x) for x in ("IIII", "IC", "VX", "MMMM", "")))
caso = random.Random(7)
chk("fattori", all(math.prod(p ** k for p, k in C.fattori(n).items()) == n for n in (caso.randint(2, 10 ** 9) for _ in range(200))))
chk("in lettere, casi noti", [C.in_lettere(n) for n in (0, 3, 8, 21, 23, 28, 81, 100, 101, 108, 123, 180, 1000, 1001, 2000, 21000, 1903)] == ["zero", "tre", "otto", "ventuno", "ventitré", "ventotto", "ottantuno", "cento", "centouno", "centootto",
    "centoventitré", "centoottanta", "mille", "milleuno", "duemila", "ventunmila", "millenovecentotré"], [C.in_lettere(n) for n in (21000, 108)])
chk("... e si rileggono", all(conti_detti.cifre(C.in_lettere(n)).replace(".", "") == str(n) for n in caso.sample(range(13, 999), 200)))
chk("tutti i giorni dell'anno hanno un segno", all(C.risposta(f"che segno è il {g} {m}", OGGI) for m in C._MESI for g in range(1, 29)))
f = conti_detti.fatti("dividi 87,60 euro in 3, io ho bevuto 12 euro in più")
chk("chi ha preso di più paga di più", len(f) == 1 and "37,2" in f[0] and "25,2" in f[0], f)
chk("... diviso e basta resta com'era", conti_detti.fatti("dividi 90 euro in 3") == ["90 diviso 3 fa 30"])
t = time.time()
for x in ("1" * 3900, "metti in ordine alfabetico: " + "a," * 1900, "8:30-13 " * 400, "quante ore ho lavorato " + "8:30-13 " * 140, "I" * 100, "scrivi " * 600, "1." * 1900, "mi metti " * 400, " " * 3900 + "x", "in lettere " * 300):
    C.risposta(x)
    conti_detti.fatti(x[:600])
chk("i testi strani non lo rallentano", time.time() - t < 1, time.time() - t)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
