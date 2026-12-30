"""Il consigliere dell'attivita' (app/team_consigli.py): solo soci e titolare, conti giusti, niente di privato sul web. Senza nessuna AI."""
import os
import pathlib
import sys
import tempfile
from datetime import date, timedelta

os.environ.update(DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(prefix="team_consigli"), SECRET_KEY="prova", SUPABASE_URL="", SUPABASE_KEY="", R2_BUCKET="", JACK_PERSONALE="")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import config, dieta, preferenze, push, team, team_accanto as A, team_consigli as C, team_fatture as F, team_jack as J, team_schede as TS, users
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702

assert not config.SUPABASE_URL
push.manda = lambda *a, **k: 1
conti = {"ok": 0, "fail": 0}


def ver(c, m, extra=""):
    conti["ok" if c else "fail"] += 1
    print("OK  " if c else "FAIL", m, "" if c else extra)


for u in ("capo", "ammi", "dip", "socia", "terzo", "paga"):
    users.registra(u, f"{u}@esempio.it", "UnaPasswordLunga5", confermata=True)
    preferenze.imposta(u, {"nome_preferito": u.title()})
oggi = TS.oggi_in_italia()
T = team.crea("capo", "Prova", "azienda", "idraulici", {"piva": "12345678903", "indirizzo": "Via Roma 1", "cap": "20100", "comune": "Lodi", "provincia": "LO"})
team._aggiungi_membro(T["id"], "ammi", "amministratore")
team._aggiungi_membro(T["id"], "dip", "dipendente")
T2 = team.crea("socia", "Bottega", "soci", "ristoranti", {"comune": "Pavia"})
team._aggiungi_membro(T2["id"], "terzo", "socio")
team._aggiungi_membro(T2["id"], "paga", "pagante")

# --- chi
AUTO = "Vorrei comprare un'auto da 25.000 euro, anticipo 5.000, 48 rate al 6%: conviene?"
for u, si in (("capo", True), ("socia", True), ("terzo", True), ("ammi", False), ("dip", False), ("paga", False)):
    ver(C.puo(team.di(u), u) is si, f"il consigliere per {u}: {si}")
    g = A.guarda(AUTO, u)
    ver(("ACQUISTO" in g.testo) is si and g.consiglio is si, f"acquisto per {u}: {si}", g.testo[:300])
    g = A.guarda("Dammi delle idee per aumentare il fatturato", u)
    ver(bool(g.cerca) is si and ("COME VA L'ATTIVITÀ" in g.testo) is si, f"idee per {u}: {si}", g.testo[:300])

# --- i conti di un acquisto
a = C.leggi_acquisto(A.piatto(AUTO))
ver((a["prezzo"], a["anticipo"], a["mesi"], a["tasso"]) == (25000, 5000, 48, 6), "legge prezzo, anticipo, rate e tasso", a)
ver(round(C.rata(20000, 6, 48), 2) == 469.70, "la rata di 20.000 euro in 48 mesi al 6%", C.rata(20000, 6, 48))
ver(C.rata(12000, 0, 12) == 1000, "a tasso zero")
for frase, giusto in (
        ("vorrei prendere un furgone da 18mila euro in 5 anni", {"prezzo": 18000, "mesi": 60}),
        ("mi conviene un'auto a noleggio da 390 euro al mese per 36 mesi?", {"rata": 390, "mesi": 36}),
        ("voglio comprare un forno: costa 7.500 € + iva, 2.000 € di anticipo e 36 rate da 190 euro", {"prezzo": 7500, "anticipo": 2000, "rata": 190, "mesi": 36, "iva_esclusa": True}),
        ("possiamo permetterci un muletto da 14.300,50 euro con tasso 5,9%?", {"prezzo": 14300.5, "tasso": 5.9}),
        ("vorrei un'auto da 30000 euro, mi ritirano la vecchia per 8000 euro", {"prezzo": 30000, "permuta": 8000}),
        ("compriamo un'auto del 2022 da 15k?", {"prezzo": 15000})):
    letto = C.leggi_acquisto(A.piatto(frase))
    ver(all(letto.get(k) == v for k, v in giusto.items()), f"legge «{frase}»", letto)
g = A.guarda(AUTO, "capo").testo
ver("469,70 €" in g and "2.545,63 €" in g and "NON si può dire" in g, "rata, interessi, e senza le uscite non giudica", g)
ver("18.075,99" in g and "commercialista" in g, "le tasse sull'auto", g)

# --- le entrate e le uscite
r = J.esegui("team_schede", {"azione": "aggiungi", "modulo": "conti", "scheda": "movimenti", "valori": {"descrizione": "affitto", "importo": 900, "verso": "Uscita", "categoria": "affitto"}}, "capo")
ver(r.startswith("Aggiunta.") and "conti" in team.di("capo")["moduli"], "una spesa da segnare accende da sola i Conti", r)
r = J.esegui("team_schede", {"azione": "aggiungi", "modulo": "da_pagare", "scheda": "voci", "valori": {"cosa": "x"}}, "dip")
ver(team.livello(team.di("dip"), "dip", "da_pagare") == "niente" and not r.startswith("Aggiunta."), "un dipendente non accende niente", r)
for k in (1, 2, 3):
    giorno = (C._mese(oggi, k) + timedelta(days=9)).isoformat()
    for d, i, v, c in (("incassi", 9000, "Entrata", "lavori"), ("affitto", 900, "Uscita", "affitto"), ("materiale", 5100, "Uscita", "materiale"), ("stipendio", 1000, "Uscita", "stipendi")):
        TS.aggiungi("capo", "conti", "movimenti", {"data": giorno, "descrizione": d, "importo": i, "verso": v, "categoria": c})
n = C.numeri(team.di("capo"), "capo", oggi)
ver(n["margine"] == 2000 and n["su_mesi"] == 3 and n["voci"][0] == ("materiale", 5100), "quanto resta al mese, solo sui mesi interi", n)
g = A.guarda(AUTO, "capo").testo
ver("il 23% di quello che resta → è al limite" in g and "1.530,30 €" in g, "il parere viene dai numeri", g)
ver("il 98% di quello che resta → è pesante" in A.guarda("Vorrei comprare un furgone da 80.000 euro in 48 rate al 8%", "capo").testo, "una rata troppo grande", A.guarda("Vorrei comprare un furgone da 80.000 euro in 48 rate al 8%", "capo").testo)
g = A.guarda("Vorrei prendere un'auto per il lavoro", "capo").testo
ver("non ha detto il prezzo" in g and "400 €" in g, "senza prezzo lo chiede e dice quanto si può spendere", g)

# --- multe e cose da pagare
g = C.multa("e arrivata ieri una multa di 87 euro", date(2026, 3, 11))
ver("15/03/2026" in g and "60,90 €" in g and "09/05/2026" in g and "09/04/2026" in g, "le date e lo sconto di una multa", g)
g = C.multa("multa di 173 euro arrivata il 28/12", date(2027, 1, 20))
ver("02/01/2027 (codice 2027-01-02) GIÀ PASSATO" in g and "26/02/2027" in g, "la multa dell'anno scorso, con lo sconto già finito", g)
g = A.guarda("È arrivata una multa di 87 euro", "capo")
ver(g.scrive and "da_pagare.voci" in g.testo and "non dire mai di aver pagato" in g.testo, "una multa si segna subito", g.testo)
r = J.esegui("team_schede", {"azione": "aggiungi", "modulo": "da_pagare", "scheda": "voci", "valori": {"cosa": "Multa", "tipo": "Multa", "importo": 87, "scadenza": (oggi + timedelta(days=60)).isoformat(),
             "sconto_entro": (oggi + timedelta(days=5)).isoformat(), "importo_ridotto": 60.9}}, "capo")
ver(r.startswith("Aggiunta."), "Jack la scrive e accende da solo «Da pagare»", r)
avvisi = TS.scadenze(team.di("capo"), oggi, 7, "capo")
ver("sconto" in str(avvisi).lower(), "l'avviso prima che finisca lo sconto", avvisi)
ver("sconto" not in str(TS.scadenze(team.di("capo"), oggi + timedelta(days=8), 7, "capo")).lower(), "finito lo sconto non se ne parla più")
ver("Multa" not in str(TS.scadenze(team.di("dip"), oggi, 7, "dip")), "un dipendente non vede le cose da pagare")
ver("87 €" in A.guarda("Cosa abbiamo da pagare?", "capo").testo and "87" not in A.guarda("Cosa abbiamo da pagare?", "dip").testo, "cosa c'è da pagare: solo il titolare")
riga = TS.elenca("capo", "da_pagare", "voci")["righe"][0]
TS.modifica("capo", "da_pagare", "voci", riga["id"], {"pagato": True})
ver("Multa" not in str(TS.scadenze(team.di("capo"), oggi, 90, "capo")), "pagata: niente più avvisi")

# --- sul web non esce niente di privato
TS.aggiungi("capo", "clienti", "clienti", {"nome": "Condominio Olmi"})
for d in ("Idee per guadagnare di più con il Condominio Olmi che mi deve 4.200 euro?", "Cosa manca ai concorrenti della mia zona?", "Come faccio a trovare più clienti?"):
    q = " ".join(A.guarda(d, "capo").cerca)
    ver(q and "idraulici" in q and "Olmi" not in q and "4.200" not in q and "Prova" not in q, f"ricerca pulita per «{d}»", q)
ver("lodi" in " ".join(A.guarda("Cosa manca ai concorrenti della mia zona?", "capo").cerca).lower(), "la ricerca guarda il suo comune")

g = A.guarda("Cosa manca ai concorrenti della mia zona? Dammi delle idee", "capo")
ver("Ha chiesto dei CONCORRENTI" in g.testo and "COME VA" not in g.testo, "chi chiede dei concorrenti non riceve i suoi conti", g.testo)
ver("resta in media al mese (2.000 €)" in A.guarda("Come va l'attività e dove posso guadagnare di più?", "capo").testo, "come va si dice per primo")
ver("materiale 5.100 € al mese" in A.guarda("Dove stiamo spendendo troppo?", "capo").testo and "510 € al mese, 6.120 € in un anno" in A.guarda("Come va l'attività?", "capo").testo and "15.300" not in A.guarda("Come va l'attività?", "capo").testo, "dove si spende troppo")

ver("non li può vedere" in A.guarda("Cosa c'è da pagare in azienda?", "dip").testo, "a un dipendente si dice che non può, senza cercare sul web")
ver(A.senza_codici("Ho visto i rapportini di Olmi da fatturare (19f479221b3e e 5dd786b56be7): servono le righe") == "Ho visto i rapportini di Olmi da fatturare: servono le righe" and
    A.senza_codici("Aggiunto, id: `19f479221b3e`. Vai su /team#fatture/19f479221b3e, matricola 123456789012") == "Aggiunto. Vai su /team#fatture/19f479221b3e, matricola 123456789012", "i codici interni non si vedono",
    A.senza_codici("Aggiunto, id: `19f479221b3e`. Vai su /team#fatture/19f479221b3e, matricola 123456789012"))

# --- quello che non c'entra
for d in ("Un'idea per il regalo di mia moglie", "Quanto costa una multa per divieto di sosta?", "Vorrei prendere un caffè", "Voglio comprare un'auto nuova per mia figlia", "Dammi un'idea per una poesia",
          "Conviene comprare azioni adesso?", "Che tempo fa domani a Roma?", "Come faccio a dormire meglio?"):
    ver(not A.guarda(d, "capo").consiglio and not A.guarda(d, "capo").scrive, f"non c'entra: «{d}»", A.guarda(d, "capo").testo[:200])

# --- come parla la gente
SI = """jack vorrei prendermi una macchina nuova costa 32mila euro che ne pensi
mi voglio comprare un auto da 18000 euro faccio bene?
devo cambiare il furgone, ne ho visto uno a 22.500 euro iva esclusa
conviene il leasing o comprare l'auto?
meglio noleggiare o comprare un furgone?
sto valutando un forno nuovo da 9.800 euro
posso assumere un ragazzo a 1.400 euro al mese?
ci possiamo permettere un altro dipendente?
mi è arrivata una multa
abbiamo preso una multa col furgone ieri 173 euro
è arrivato un f24 da 1.250 euro scadenza 16 gennaio
devo pagare l'inps entro il 16
che tasse ho da pagare questo mese?
è arrivata una cartella esattoriale
quali bollette devo pagare?
dammi idee per far crescere l'attività
come posso avere più clienti?
come faccio a fatturare di più?
cosa posso migliorare nella mia attività?
hai qualche consiglio per la mia attività?
cosa fanno gli altri che io non faccio?
chi sono i miei concorrenti?
cosa offrono gli altri idraulici in zona?
cosa potrei offrire che gli altri non hanno?
stiamo guadagnando o perdendo?
quanto mi resta alla fine del mese?
come siamo messi coi soldi?
dove posso risparmiare?
spendiamo troppo?
quanto abbiamo speso questo mese?
fammi un'analisi dell'attività
conviene alzare i prezzi?
come aumento gli incassi?
vale la pena aprire un secondo negozio?"""
NO = """che macchina ha Fernando Alonso?
quanto costa una fiat panda nuova?
vorrei prendere un treno per Milano
voglio comprare un regalo da 50 euro
devo prendere le medicine alle 8
come va?
come va oggi?
quanto guadagna un medico?
idee per la cena
idee per il compleanno di mio figlio
vorrei cambiare lavoro
posso prendere la tachipirina?
come si paga una multa in generale?
qual è il bilancio dello stato italiano?
devo comprare il latte
vorrei prendere la patente
meglio iphone o samsung?
quanto guadagna Amazon?
come posso dormire di più?
scrivi una mail a Rossi
il preventivo Rossi è stato accettato?
come faccio a guadagnare muscoli?
voglio cambiare la mia foto profilo
aumenta i prezzi del listino del 5%"""
perse, troppe = [f for f in SI.splitlines() if not C.che_chiede(A.piatto(f))], [f for f in NO.splitlines() if C.che_chiede(A.piatto(f))]
ver(not perse, "le domande sull'attività si riconoscono", perse)
ver(not troppe, "quelle che non c'entrano restano fuori", troppe)
ver(C.leggi_acquisto("sto valutando un forno nuovo da 9.800 euro").get("prezzo") == 9800, "«sto valutando» non è una permuta")
ver("consulente del lavoro" in A.guarda("Posso assumere un ragazzo a 1.400 euro al mese?", "capo").testo, "una persona costa più dello stipendio")

# --- peso della richiesta: le AI che possono leggere i dati del Team rifiutano oltre 8.000 token
nota = A.guarda("Dammi delle idee per aumentare il fatturato", "capo").testo
ver(len(nota) < 6000, "la nota resta corta", len(nota))
print(conti)
sys.exit(1 if conti["fail"] else 0)
