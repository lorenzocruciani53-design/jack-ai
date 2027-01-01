"""«Del Morellino 2019 mi restano 4 bottiglie, non 6, e il Vermentino adesso sta sullo scaffale C2» (app/caselle_dette.py): si cambia la casella giusta, e non nascono righe nuove."""
import asyncio
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from casa_finta import DOC, DOMANDE, F, R, fine, jack, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

from openpyxl import Workbook, load_workbook

from app import caselle_dette as K, numero_detto as N, pronti_fogli

VINI = [("Vino", "Annata", "Zona", "Bottiglie", "Prezzo", "Valore", "Scaffale"), ("Barbera", 2021, "Piemonte", 5, 9.5, None, "A1"), ("Morellino", 2018, "Toscana", 6, 12, None, "B1"), ("Morellino", 2019, "Toscana", 6, 11.5, None, "B1"),
        ("Morellino", 2021, "Toscana", 2, 10, None, "B2"), ("Nero d'Avola", 2020, "Sicilia", 4, 8.9, None, "A3"), ("Vermentino", 2023, "Sardegna", 3, 10.5, None, "D4"), ("Falanghina", 2022, "Campania", 3, 9, None, "C2")]
SOCI = [("Nome", "Telefono", "Quota", "Stato", "Turno"), ("Anna Verdolini", "333 5550101", 30, "pagata", "mattina"), ("Bruno Conti", "333 5550102", 30, "da pagare", "sera"), ("Carla Conti", "333 5550103", 15, "pagata", "sera"),
        ("Dario Testi", "333 5550104", 30, "da pagare", "mattina"), ("Elena Marra", "333 5550105", 30, "pagata", "mattina"), ("Fabio Grassi", "333 5550106", 15, "da pagare", "sera")]
SCORTE = [("Prodotto", "Quantità", "Unità"), ("Pelati", 12, "cartoni"), ("Pasta", 40, "kg"), ("Farina gialla", 9, "kg"), ("Marsala", 3, "bottiglie")]
CHIESTO = "In cantina.xlsx, nei Documenti: del Morellino 2019 mi restano 4 bottiglie, non 6, e il Vermentino adesso sta sullo scaffale C2. Il resto non toccarlo."


def testo_di(righe, foglio="Foglio1"):
    return f"[Foglio: {foglio}]\n" + "\n".join(" | ".join("(vuota)" if c is None else str(c) for c in r) for r in righe)


def detti(chiesto, righe):
    f, colonne, dati = N.fogli(testo_di(righe))[0]
    return [(c["chi"], c["colonna"], c["nuovo"]) for c in K.cambi(chiesto, colonne, dati)]


# ---- la frase accanto al foglio
for nome, righe, chiesto, attesi in (
        ("la riga la dice l'annata", VINI, CHIESTO, [("Morellino 2019", "Bottiglie", "4"), ("Vermentino", "Scaffale", "C2")]),
        ("il prezzo nuovo", VINI, "il nero d'avola è passato a 9,80 euro", [("Nero d'Avola", "Prezzo", "9,80")]),
        ("da uno scaffale all'altro", VINI, "sposta la Falanghina dallo scaffale C2 allo scaffale A4", [("Falanghina", "Scaffale", "A4")]),
        ("quelle bevute si tolgono", VINI, "ne abbiamo bevute 2 di Barbera ieri sera, aggiorna il foglio", [("Barbera", "Bottiglie", "3")]),
        ("due prezzi in fila", VINI, "la Barbera costa 11 euro e la Falanghina 9,50", [("Barbera", "Prezzo", "11"), ("Falanghina", "Prezzo", "9,50")]),
        ("una resta com'è, l'altra no", VINI, "Il Barbera 2021 lascialo com'è, il Morellino 2021 invece ha 1 bottiglia sola", [("Morellino 2021", "Bottiglie", "1")]),
        ("la riga la dice il valore vecchio", VINI, "del Morellino sono 5 bottiglie, non 2", [("Morellino", "Bottiglie", "5")]),
        ("un telefono", SOCI, "Segna che la Marra ha cambiato telefono: 333 5559999", [("Elena Marra", "Telefono", "333 5559999")]),
        ("una parola che sta in una colonna sola", SOCI, "Dario Testi passa al turno di sera", [("Dario Testi", "Turno", "sera")]),
        ("la quota, non 15", SOCI, "la quota di Fabio Grassi è 30 euro, non 15", [("Fabio Grassi", "Quota", "30")]),
        ("lo stato", SOCI, "Bruno Conti: stato pagata", [("Bruno Conti", "Stato", "pagata")]),
        ("scala le scorte", SCORTE, "Dalle scorte (scorte.xlsx) scala quello che abbiamo consumato: 3 cartoni di pelati, 10 kg di pasta, 4 di farina gialla, e poi... ah sì, tutto il marsala",
         [("Pelati", "Quantità", "9"), ("Pasta", "Quantità", "30"), ("Farina gialla", "Quantità", "5"), ("Marsala", "Quantità", "0")]),
        ("ne sono arrivati altri", SCORTE, "di pelati ne sono arrivati altri 6 cartoni", [("Pelati", "Quantità", "18")]),
        ("ha pagato, col cognome", SOCI, "la Marra non ha pagato, il signor Grassi ha pagato: aggiorna", [("Fabio Grassi", "Stato", "pagata")]),
        ("dal turno di mattina a quello di sera", SOCI, "Dario Testi adesso fa sera", [("Dario Testi", "Turno", "sera")]),
        ("la faccio pagare", SCORTE + [("Piega", 20, "")], "da gennaio la piega la faccio pagare 22 euro e la pasta 19", []),   # le scorte non hanno un prezzo
        ("scritto in fretta, senza maiuscole", SCORTE, "la pasta ora è 25 kg e i pelati sono 8", [("Pasta", "Quantità", "25"), ("Pelati", "Quantità", "8")]),
        ("in inglese", VINI, "The Barbera is now 12 euro, not 9.5", [("Barbera", "Prezzo", "12")]),
):
    avuti = detti(chiesto, righe)
    ver(avuti == attesi, nome, avuti)

for nome, righe, chiesto in (
        ("tre righe con quel nome, e non dice quale", VINI, "del morellino mi restano 4 bottiglie"),
        ("una domanda", VINI, "quante bottiglie di Barbera ho?"),
        ("una riga nuova", VINI, "aggiungi un Chianti 2022, 6 bottiglie, scaffale A2"),
        ("due persone con quel cognome", SOCI, "Conti ha pagato"),
        ("per tutti, senza un nome", SOCI, "metti la quota a 35 per tutti"),
        ("altra unità di misura", SCORTE, "abbiamo usato 500 grammi di pasta"),
        ("ne toglie più di quanti ce ne sono", SCORTE, "abbiamo usato 20 cartoni di pelati"),
        ("detto due volte in due modi", SCORTE, "la pasta adesso è 25; anzi la pasta adesso è 30"),
        ("un'ora, non una quantità", SCORTE, "la pasta la voglio alle 13"),
        ("un altro con lo stesso nome", SOCI, "Longo Fabio ha cambiato telefono, adesso è 333 5550399: aggiorna soci.xlsx"),
        ("un altro cognome", SOCI, "Dario Ferretti ha pagato, segnalo"),
        ("tre notti non sono la quota", SOCI, "la signora Grassi si ferma tre notti, non due, e le serve la culla: sistema"),
        ("un codice pratica", SOCI, "Nella scheda di Elena Marra metti il codice pratica 2026118 e salva"),
        ("domani mattina non è il turno", SOCI, "Scrivi un file sul desktop con il numero di Elena Marra, e la nota: chiamala domani sera"),
        ("la colazione, non le notti", SOCI, "La Grassi e le sue due notti: togli la colazione"),
        ("un vino di un altro anno", VINI, "ho comprato altre 6 bottiglie di Barbera 2022, aggiungile"),
        ("la pasta sfoglia non è la pasta", SCORTE, "abbiamo usato 2 kg di pasta sfoglia"),
):
    avuti = detti(chiesto, righe)
    ver(not avuti, "non si tocca: " + nome, avuti)

for si, frase in ((False, "la piega 22 euro, gli altri prezzi restano quelli"), (False, "metti 4 a Morellino e il resto non toccarlo"), (False, "lascia stare le altre"), (True, "la barba uguale alla piega"), (True, "e tutte le altre a 10"), (True, "metti 15 a ogni bambino")):
    ver(N.anche_altre(N.liscio(frase)) == si, ("anche altre righe: " if si else "solo quelle dette: ") + frase)
for si, chiesto in ((True, CHIESTO), (True, "segna che la Barbera costa 11 euro"), (True, "la pasta adesso è 25"), (True, "mi puoi mettere la Barbera a 11 euro?"), (False, "quante bottiglie di Morellino ho nella cantina?"),
                    (False, "In cantina.xlsx quanto valgono i toscani? La Barbera l'ho pagata 9 euro"), (False, "ciao come stai")):
    ver(K.vuole(chiesto) == si, ("vuole cambiare: " if si else "non vuole cambiare: ") + chiesto[:60])
ver(not K.parla_di("nel gestionale della cantina segna che la Barbera costa 11 euro, i prezzi stanno in cantina.xlsx", "Documenti/cantina.xlsx"), "si cambia nel programma, non nel foglio")
ver(K.parla_di(CHIESTO, "Documenti/cantina.xlsx") and not K.parla_di(CHIESTO, "Documenti/ospiti.xlsx"), "è di quel foglio che parla, e non di un altro")

# ---- una frase lunghissima, un foglio grande
grande = [VINI[0]] + [(f"Vino numero {n}", 2000 + n % 20, "Zona", n % 9, 5 + n % 30, None, f"{'ABCD'[n % 4]}{n % 9}") for n in range(2900)] + VINI[1:]
t = time.thread_time()
ver(detti(CHIESTO, grande) == [("Morellino 2019", "Bottiglie", "4"), ("Vermentino", "Scaffale", "C2")], "in un foglio di 2.900 righe")
detti("la Barbera costa 11 euro e " * 200, grande)
ver(time.thread_time() - t < 3, "in poco tempo", time.thread_time() - t)


# ---- la richiesta intera, su un foglio vero
def prepara(nome="cantina.xlsx"):
    pulita()
    w = Workbook()
    f = w.active
    f.title = "Vini"
    for n, r in enumerate(VINI, 1):
        f.append([f"=D{n}*E{n}" if c is None and n > 1 else c for c in r])
    f.append(["Totale", None, None, f"=SUM(D2:D{len(VINI)})"])
    g = w.create_sheet("Bevute")
    g.append(["Giorno", "Vino", "Annata", "Con chi"])
    g.append(["14/11", "Morellino", 2019, "i vicini"])
    w.save(DOC / nome)


def celle(nome="cantina.xlsx"):
    f = load_workbook(DOC / nome)["Vini"]
    return [[c.value for c in r] for r in f.iter_rows()]


GIUSTE = lambda c: c[3][3] == 4 and c[6][6] == "C2" and len(c) == len(VINI) + 1 and [r for i, r in enumerate(c[1:-1], 1) if i not in (3, 6)] == [[f"=D{i + 1}*E{i + 1}" if x is None else x for x in r] for i, r in enumerate(VINI[1:], 1) if i not in (3, 6)]  # noqa: E731
GUARDA = [("pc_foglio", {"file": ["cantina.xlsx"], "che": "guarda"})]
RIGHE = [("pc_foglio", {"file": ["Documenti/cantina.xlsx"], "che": "aggiungi", "righe": [{"Vino": "Del Morellino", "Annata": 2019, "Bottiglie": 4}]}), ("pc_foglio", {"file": ["Documenti/cantina.xlsx"], "che": "aggiungi", "righe": [{"Vino": "Vermentino", "Scaffale": "C2"}]})]

prepara()
r, v = jack(CHIESTO, GUARDA, RIGHE, "Ho aggiornato la cantina.")
ver(GIUSTE(celle()), "voleva aggiungere due righe: restano fuori, e le caselle le mette a posto l'app", celle())
ver("Morellino 2019" in str(v[1]) and '\\"valore\\": 4' in str(v[1]).replace("\\\\", "\\") or "da «6» a «4»" in str(v[1]), "guardato il foglio, la chiamata giusta è già scritta", str(v[1])[-900:])
ver(not DOMANDE, "senza chiedere il permesso: è proprio quello che ha detto lui", DOMANDE)

prepara()
r, v = jack(CHIESTO, "Ho aggiornato la cantina: 4 bottiglie di Morellino e il Vermentino in C2.")
ver(GIUSTE(celle()), "dice fatto senza aver fatto niente: lo fa l'app", (celle(), r.get("text") if isinstance(r, dict) else r))
s = stato(CHIESTO)
prepara()
asyncio.run(R._fogli_nominati(s, "pc1", CHIESTO))
detto = pronti_fogli.pronte(CHIESTO, s.get("fogli_visti"))
ver(detto.count("da «6» a «4»") == 1 and "Si cambia senza aprirlo" not in detto, "la chiamata giusta c'è dal primo momento: il foglio lo guarda l'app", detto)

prepara()
r, v = jack(CHIESTO, [("pc_foglio", {"file": ["Documenti/cantina.xlsx"], "che": "scrivi", "quale": "Morellino 2019", "colonna": "Bottiglie", "valore": 4})], "Fatto.")
ver(GIUSTE(celle()), "ne scrive una, e l'altra la finisce l'app", celle())
ver("Vermentino" in str(v[1][-1]) and "Morellino" not in str(v[1][-1]).split("casella per casella")[-1], "dopo la prima, dice solo quella che manca", str(v[1][-1])[-700:])

prepara()
r, v = jack(CHIESTO, [("pc_foglio", {"file": ["Documenti/cantina.xlsx"], "che": "compila", "righe": [{"Vino": "Morellino", "Annata": 2019, "Bottiglie": 4}, {"Vino": "Vermentino", "Scaffale": "C2"}]})], "Fatto.")
ver(GIUSTE(celle()), "le scrive insieme, ma i Morellino sono tre: quella che resta la mette l'app", celle())

prepara()
r, v = jack(CHIESTO, [("pc_foglio", {"file": ["Documenti/cantina.xlsx"], "che": "scrivi", "quale": "Vermentino", "colonna": "Bottiglie", "valore": 4})], "Fatto.")
ver(GIUSTE(celle()), "il 4 sulla riga sbagliata: si ferma", celle())

prepara()
r, v = jack("In cantina.xlsx abbiamo bevuto 2 bottiglie di Barbera, aggiorna", GUARDA, [("pc_foglio", {"file": ["Documenti/cantina.xlsx"], "che": "scrivi", "quale": "Barbera", "colonna": "Bottiglie", "valore": 3})], "Fatto: ne restano 3.")
ver(celle()[1][3] == 3, "quelle bevute si tolgono una volta sola", celle()[1])

prepara()
r, v = jack("In cantina.xlsx quante bottiglie di Morellino 2019 ho? Mi pare 4", GUARDA, "Ne hai 6.")
ver(celle()[3][3] == 6 and "da «6» a «4»" not in str(v), "una domanda: il foglio resta com'è", celle()[3])

prepara()
r, v = jack("In cantina.xlsx aggiungi il Chianti 2022, 6 bottiglie a 13 euro, scaffale A2", GUARDA, [("pc_foglio", {"file": ["Documenti/cantina.xlsx"], "che": "aggiungi", "righe": [{"Vino": "Chianti", "Annata": 2022, "Bottiglie": 6, "Prezzo": 13, "Scaffale": "A2"}]})], "Aggiunto.")
ver([x[:2] for x in celle() if x[0] == "Chianti"] == [["Chianti", 2022]], "una riga nuova davvero: si aggiunge", celle())

prepara()
r, v = jack("In cantina.xlsx ho comprato altre 6 bottiglie di Barbera 2022, a 10 euro, scaffale A1: aggiungile", GUARDA, [("pc_foglio", {"file": ["Documenti/cantina.xlsx"], "che": "aggiungi", "righe": [{"Vino": "Barbera", "Annata": 2022, "Bottiglie": 6, "Prezzo": 10, "Scaffale": "A1"}]})], "Aggiunta.")
ver([x[1] for x in celle() if x[0] == "Barbera"] == [2021, 2022] and celle()[1][3] == 5, "lo stesso vino di un altro anno: è una riga nuova", celle())

s = stato(CHIESTO)
prepara()
prova = F.esegui({"azione": "foglio", "file": ["cantina.xlsx"], "che": "scrivi", "quale": "Vermentino", "colonna": "Prezzo", "valore": 99, "prova": True})
usa(s, "pc_foglio", file=["cantina.xlsx"], che="guarda")
ver(not K.solo_quelle(s, {"che": "scrivi", "file": ["cantina.xlsx"], "colonna": "Prezzo", "valore": 99}, CHIESTO, prova["testo"]), "una casella che non ha detto: il permesso si chiede come sempre")
for storta in ({}, {"file": None}, {"file": 3, "che": "scrivi"}, {"file": [], "che": "aggiungi", "righe": 5}, {"azione": "foglio", "file": ["cantina.xlsx"], "che": "aggiungi", "righe": "[{"}, {"azione": "foglio", "file": ["cantina.xlsx"], "che": "compila", "righe": [None]}):
    try:
        K.fermo(s, storta, CHIESTO), K.restano(s, storta, CHIESTO), K.solo_quelle(s, storta, None, None), K.manca(s, None)
        ver(True, f"dati storti: {str(storta)[:50]}")
    except Exception as e:  # noqa: BLE001
        ver(False, f"dati storti: {str(storta)[:50]}", repr(e))
# «fino a marzo», «da aprile»: sono tante caselle, non quella di marzo; e quello che va nella pagina nuova non tocca le vecchie (1/1/2027: in quella del 2025 l'affitto di marzo era diventato 630)
CONTI = [("Voce", "Gennaio", "Febbraio", "Marzo", "Aprile", "Maggio"), ("Affitto", 580, 580, 580, 580, 580), ("Spesa", 510, 520, 530, 540, 550)]
ver(not detti("L'affitto cambialo: sono 600 euro fino a marzo e 630 da aprile.", CONTI), "«fino a marzo», «da aprile» non sono una casella", detti("L'affitto cambialo: sono 600 euro fino a marzo e 630 da aprile.", CONTI))
for t in ("L'affitto di marzo cambialo a 600, da aprile torna normale.", "L'affitto di marzo segnalo a 600, poi da aprile resta come prima."):
    ver(detti(t, CONTI) == detti("L'affitto di marzo segnalo a 600.", CONTI) != [], "solo marzo, e poi torna com'era", detti(t, CONTI))
ver(detti("L'affitto di marzo segnalo a 630.", CONTI), "«di marzo» si'", detti("L'affitto di marzo segnalo a 630.", CONTI))
for t, si in (("Nel file conti.xlsx aggiungi la pagina 2027 uguale a quella del 2026. L'affitto scrivilo già, 630 euro a marzo.", False), ("Duplica il foglio 2026 in conti.xlsx e metti l'affitto di marzo a 630.", False), ("Nel file conti.xlsx metti l'affitto di marzo a 630.", True),
              ("Metti nel foglio 2026 di conti.xlsx l'affitto di marzo a 630.", True), ("Nella pagina 2026 di conti.xlsx cambia l'affitto di marzo a 630.", True), ("In conti.xlsx crea il foglio 2027 e metti l'affitto di marzo a 630.", False)):
    ver(K.parla_di(t, "Documenti/conti.xlsx") == si, f"{'parla' if si else 'non parla'} delle caselle che ci sono: «{t[-50:]}»")
fine()
