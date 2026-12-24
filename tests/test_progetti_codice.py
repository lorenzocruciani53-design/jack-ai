"""I controlli dei Progetti fatti dal solo codice: non devono perdere un errore, e non devono mai inventarne uno.
Righe generate a migliaia (giuste e sbagliate) e le trappole dei documenti veri. Nessuna AI."""
import os, pathlib, random, sys, tempfile
RADICE = pathlib.Path(__file__).resolve().parents[1]
if (RADICE / ".env").exists():
    for riga in open(RADICE / ".env", encoding="utf-8", errors="replace"):
        nome = riga.split("=")[0].replace("export ", "").strip()
        if nome.isidentifier():
            os.environ[nome] = ""
os.environ.update(SECRET_KEY="prova", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_PC_DATI=tempfile.mkdtemp(prefix="jack_prova_"))
sys.path.insert(0, str(RADICE))
from datetime import date, timedelta
from app import config, progetti_controllo as pc
assert not config.SUPABASE_URL
male = []
def chk(che, ok, extra=""):
    print("OK  " if ok else "FAIL", che, extra if not ok else "")
    if not ok: male.append(che)
def F(testo, nome="Preventivo.pdf", sigla="F1"): return pc.Fonte(sigla, nome, testo, "file")
caso = random.Random(24)

# --- quantita' per prezzo
MODELLI = ("{q} stampe a {p} € l'una: {t} €", "Costo {p} € l'ora, {q} ore: {t} €", "Menu {p} € a persona, {q} persone: {t} €", "{q} sedie, {p} € cad. = {t} €",
           "Pulizie: {p} €/ora, {q} ore, totale {t} €", "{q} nights at ${p} per night: ${t}", "{q} lezioni a €{p} ciascuna: €{t}", "{q} mq a {p} €/mq: {t} €")
def it(n): return pc._soldi(n)
def en(n): return f"{n:,.2f}" if n != int(n) else f"{int(n):,}"
persi = falsi = 0
for _ in range(4000):
    q, p = caso.randint(2, 120), caso.choice([caso.randint(2, 900), caso.randint(200, 9000) / 100])
    m = caso.choice(MODELLI); s = en if "$" in m else it
    t = round(q * p, 2)
    falsi += bool(pc.moltiplicati([F(m.format(q=q, p=s(p), t=s(t)))]))
    sbagliato = round(t + caso.choice([-1, 1]) * max(2, t * caso.uniform(.02, .4)), 2)
    if len(pc.numeri(s(p))) == 1 and len(pc.numeri(s(sbagliato))) == 1:  # «1,400» può voler dire due cose: lì il codice tace
        persi += not pc.moltiplicati([F(m.format(q=q, p=s(p), t=s(sbagliato)))])
chk("quantità per prezzo: 4.000 righe giuste, nessun allarme", falsi == 0, falsi)
chk("quantità per prezzo: ogni riga sbagliata si trova", persi == 0, persi)
for riga in ("Abbonamento 3 mesi 135 €", "10 lezioni a 25 € l'una, sconto 10%: 225 €", "2 camere a 80 € a notte, 3 notti: 480 €", "Piastrelle 60x60, 40 € al mq: 990 €",
             "12 rate da 50 € al mese + spese: 650 €", "Affitto 700 € al mese, 3 mesi di cauzione: 2.100 €", "Minimo 4 persone, 30 € a persona: 150 €", "Da 20 € a persona, 10 persone: 250 €",
             "Tariffa 40 € l'ora, dal 3 marzo 2027: 160 €", "2 adulti e 3 bambini a 10 € a persona: 50 €", "Acconto 100 € a persona, 4 persone: 300 €", "5 ore a circa 30 € l'ora: 160 €",
             "Iscrizione 40 € a squadra", "4 persone, 25 € a persona: 100 € più 10 € di mance", "3 pezzi a 33,33 € l'uno: 100 €", "Offerta: 6 bottiglie, 9 € l'una, IVA 22%: 65,88 €"):
    chk(f"tace: {riga}", not pc.moltiplicati([F(riga)]), pc.moltiplicati([F(riga)]))
a = pc.moltiplicati([F("Costo 50 € l'ora, 4 ore: 250 €", "Campo.txt")])
chk("il campo da calcetto", len(a) == 1 and a[0]["conto"]["scritto"] == "4 × 50 = 200" and a[0]["conto"]["contro"] == "250" and "200 €" in a[0]["spiega"], a)
chk("da una foto resta un dubbio", pc.moltiplicati([pc.Fonte("F1", "Foto.png", "Costo 50 € l'ora, 4 ore: 250 €", "file", foto=True)])[0]["dubbio"])

# --- somme in colonna
persi = falsi = 0
for _ in range(1500):
    voci = [caso.choice([caso.randint(20, 5000), caso.randint(2000, 500000) / 100]) for _ in range(caso.randint(2, 9))]
    somma = round(sum(voci), 2)
    righe = "\n".join(f"Voce {'abcdefghi'[i]} {it(v)} €" for i, v in enumerate(voci))
    falsi += bool(pc.totali([F(f"Preventivo\n{righe}\nTotale {it(somma)} €")]))
    persi += not pc.totali([F(f"Preventivo\n{righe}\nTotale {it(round(somma + caso.choice([-1, 1]) * max(2, somma * caso.uniform(.02, .3)), 2))} €")])
chk("somme in colonna: 1.500 giuste, nessun allarme", falsi == 0, falsi)
chk("somme in colonna: ogni somma sbagliata si trova", persi == 0, persi)

# --- notti scoperte
MESI = "January February March April May June July August September October November December".split()
persi = falsi = 0
for _ in range(1500):
    giorno, righe, buco = date(2027, 1, 1) + timedelta(caso.randint(0, 600)), [], caso.random() < .5
    quanti = caso.randint(2, 5); dove = caso.randrange(1, quanti)
    inglese = caso.random() < .5
    for i in range(quanti):
        if buco and i == dove: giorno += timedelta(caso.randint(1, 4))
        fine = giorno + timedelta(caso.randint(1, 9))
        righe.append(f"Hotel {'ABCDE'[i]}: {MESI[giorno.month-1]} {giorno.day}, {giorno.year} to {MESI[fine.month-1]} {fine.day}, {fine.year}, $300" if inglese
                     else f"Albergo {'ABCDE'[i]}: dal {giorno:%d/%m/%Y} al {fine:%d/%m/%Y}, 300 €")
        giorno = fine
    caso.shuffle(righe)
    trovati = pc.notti_scoperte([F(r, f"Prenotazione {i}.pdf", f"F{i}") for i, r in enumerate(righe, 1)])
    if buco: persi += len(trovati) != 1
    else: falsi += bool(trovati)
chk("notti: viaggi senza buchi, nessun allarme", falsi == 0, falsi)
chk("notti: ogni buco si trova, anche con una prenotazione per file", persi == 0, persi)
V = "Tokyo hotel: check-in March 3, 2027, check-out March 8, 2027, $620\nKyoto ryokan: March 8 to March 13, 2027, $710\nOsaka hotel: March 14 to March 17, 2027, $390"
a = pc.notti_scoperte([F(V, "Hotels.txt")])
chk("il viaggio in Giappone: la notte del 13", len(a) == 1 and "13/03/2027" in a[0]["titolo"], a)
for che, t in {"due proposte per le stesse notti": "Hotel Alfa: dal 03/03/2027 al 06/03/2027\nHotel Beta: dal 03/03/2027 al 10/03/2027",
               "due viaggi lontani": "Hotel Alfa: dal 03/03/2027 al 06/03/2027\nHotel Beta: dal 20/03/2027 al 25/03/2027",
               "un corso non è un albergo": "Corso A: dal 03/03/2027 al 06/03/2027\nCorso B: dal 08/03/2027 al 10/03/2027",
               "un soggiorno solo": "Hotel Alfa: dal 3 al 6 marzo 2027", "senza anno": "Hotel Alfa: dal 3 marzo al 6 marzo\nHotel Beta: dal 8 marzo al 9 marzo"}.items():
    chk(f"notti, tace: {che}", not pc.notti_scoperte([F(t)]), pc.notti_scoperte([F(t)]))

# --- le date in ordine
c = pc.calendario([F("Consegna prevista: 27 gennaio 2027", sigla="F2"), F("Inizio lavori: 11 gennaio 2027. Durata: 15 giorni")])
chk("calendario in ordine", 0 < c.find("11/01/2027 [F1]") < c.find("27/01/2027 [F2]"), c)
chk("date di una riga", pc._date_intere("March 8 to March 13, 2027") == [(8, 3, 2027), (13, 3, 2027)] and pc._date_intere("dal 3 al 16 maggio 2027") == [(3, 5, 2027), (16, 5, 2027)] and pc._date_intere("dal 03/05/2027 al 16/05/2027") == [(3, 5, 2027), (16, 5, 2027)],
    (pc._date_intere("March 8 to March 13, 2027"), pc._date_intere("dal 3 al 16 maggio 2027")))
print("TUTTO OK" if not male else f"CI SONO {len(male)} ERRORI"); sys.exit(bool(male))
