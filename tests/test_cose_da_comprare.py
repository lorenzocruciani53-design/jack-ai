"""Le cose che si comprano (cerca_bene.py, solo_la_cosa.py), 30/12/2026: «trovami un phon sotto i 60 euro» sa in quale negozio guardare, un idraulico e un ristorante no; «un maglione da 80 euro scontato del 30%, quanto viene?»
e' un conto e non apre niente; «le piacciono i cruciverba» entra nella ricerca del regalo; «ho rotto il frullatore, trovamene uno sotto i 50 euro» cerca un frullatore. Solo programma: niente rete e niente AI."""
import datetime
import sys
import time
from urllib.parse import unquote_plus

sys.path.insert(0, ".")
from richiesta_intera import R, esiti, in_chat, ver  # noqa: E402
from app import cerca_bene as C, cerco_ancora as A, da_cercare as D, lo_fa_jack as L, solo_la_cosa as S  # noqa: E402

OGGI = datetime.date(2026, 12, 30)
C.ADESSO.set(datetime.datetime(2026, 12, 30, 10, 0))
dove = lambda t: unquote_plus(C.da_dove(t, OGGI))  # noqa: E731

SI_COMPRANO = """un phon;una bilancia da cucina;una bilancia pesapersone;un aspirapolvere;una scopa elettrica;un ferro da stiro;una moka;una pentola a pressione;una padella antiaderente;un set di piatti;dei bicchieri da vino;
un set di coltelli;un trapano;un avvitatore;una scala;una tenda da sole;un ventilatore;un umidificatore;un deumidificatore;una stufetta elettrica;un tablet;uno smartphone;un telefono;un portatile;un monitor;una tastiera;
una stampante;delle cartucce per stampante HP;un toner;delle penne;dei quaderni;un'agenda 2027;un calendario;un pigiama;delle calze;una cintura;un portafoglio;una borsa;una sciarpa;delle ciabatte;dei sandali;
un costume da bagno;un accappatoio;degli asciugamani;dei manubri da palestra;un tappetino da yoga;un pallone da calcio;una racchetta da padel;un casco da bici;un seggiolino auto;un passeggino;dei pannolini;
una crema solare;degli integratori di magnesio;delle capsule del caffè;una videocamera;una macchina fotografica;un proiettore;una cassa bluetooth;una soundbar;una chitarra;una pianola;un microfono;un cavo HDMI;
un adattatore USB-C;una pellicola per iPhone;una custodia per iPad;un libro di cucina;un romanzo giallo;un fumetto;un gioco per PS5;un controller Xbox;una sedia da ufficio;una sedia gaming;uno specchio;un quadro;
una cornice;delle tende;una coperta di lana;un materasso;un cuscino cervicale;un letto;una libreria;una scarpiera;un appendiabiti;un cestino;dei sacchetti dell'umido;dei detersivi;un robot da cucina;un'impastatrice;
una planetaria;un tritacarne;un'affettatrice;una griglia elettrica;una piastra per capelli;un rasoio elettrico;uno spazzolino elettrico;un termometro;un misuratore di pressione;una cuccia per cani;delle crocchette;
un acquario;un vaso;dei semi di pomodoro;una zappa;un tosaerba;una idropulitrice;un tubo da giardino;un gazebo;un ombrellone;una borraccia;un thermos;un sacco a pelo;una torcia;un coltellino svizzero;una valigia;
un trolley da cabina;un orologio da parete;una sveglia;una collana;degli orecchini;un anello d'argento;un profumo;un rossetto;uno smalto;delle lenzuola;un piumone;una tovaglia;un tagliere;una caraffa filtrante;
un bollitore;un tostapane;un fornetto;uno sgabello;un tavolino;una lampada da tavolo;delle lampadine led;una presa intelligente;una telecamera di sorveglianza;un campanello;una serratura;un estintore;un cric;
delle catene da neve;delle gomme invernali;un caricabatterie;una batteria per auto;un dvd;un puzzle;un monopattino elettrico;dei pattini;uno slittino"""
NON_SI_COMPRANO = """un idraulico a Pescara;un ristorante a Lecce;un corso di chitarra;un corso di inglese online;un parrucchiere;un massaggio;una palestra;un abbonamento in palestra;una badante;un elettricista;un biglietto per la Scala;
un biglietto per il concerto dei Verdolini;una stanza in affitto a Bologna;una babysitter;un dentista;un avvocato;un volo per Parigi;un treno per Roma;un hotel a Rimini;un b&b a Matera;una casa in affitto a Lecce;
un parcheggio vicino alla fiera;un'assicurazione auto;un veterinario;un'officina;un meccanico;un gommista;un campo da calcetto;un campo da padel;un tavolo per quattro da Verdolini;un traslocatore;un giardiniere;un sarto;
un fotografo per il matrimonio;un catering;una torta di compleanno a domicilio;una pizzeria;una trattoria;un agriturismo;un noleggio auto;una macchina usata;un'auto usata;un cucciolo di labrador;un gattino;un cavallo;
un terreno;un garage;un box auto;un quadro elettrico da rifare;un lavoro da cameriere;una visita oculistica;un esame del sangue;una lezione di guida;una mostra a Bologna;una crociera;un pacchetto vacanza;
un ombrellone in spiaggia a Rimini;una spa;un centro estetico;una settimana bianca;uno skipass;un tatuatore;uno psicologo;un notaio;un commercialista;un bonus;un fondo pensione;un conto corrente;un prestito;
un tecnico per la lavatrice a Lecce;un idraulico per la lavastoviglie;la riparazione della lavatrice;l'installazione del condizionatore;un elettricista per il forno elettrico;il montaggio della tv a parete;la manutenzione del condizionatore;un centro assistenza per frigoriferi;lezioni di pianoforte;
un maestro di chitarra;una scuola di tennis per bambini;ripetizioni di matematica;un corso di fotografia;uno spettacolo teatrale;una visita guidata;lo smaltimento del frigorifero;azioni di Enel;un bilancio di esempio;un piatto tipico a Lecce;un vestito da cerimonia a noleggio;una tenda in un campeggio a Rimini;una cassa mutua;un abbonamento a Netflix;una licenza di Windows"""

print("== le cose di tutti i giorni")
for c in SI_COMPRANO.replace("\n", "").split(";"):
    t = f"trovami {c} sotto i 60 euro"
    ver(any(x in dove(t) for x in ("amazon.it/s?k=", "mediaworld.it/")) and "trovami" not in dove(t), t, (dove(t), C.capisci(t, OGGI).cosa))
print("== quello che serve a un elettrodomestico non e' un elettrodomestico")
for c in ("un ricambio per la lavatrice", "un copri lavatrice", "un detersivo per lavatrice", "un porta tv", "una staffa per tv da muro", "un mobile per il forno a microonde", "un telecomando per tv Samsung", "un filtro per il condizionatore", "pastiglie per lavastoviglie", "un cavo per la tv"):
    t = f"trovami {c} sotto i 30 euro"
    ver("amazon.it/s?k=" in dove(t), t, dove(t))
for c in ("una lavatrice", "una tv 55 pollici", "un condizionatore", "un frigorifero con congelatore", "una smart tv Samsung", "un forno a microonde", "una nuova lavastoviglie"):
    t = f"trovami {c} sotto i 500 euro"
    ver("mediaworld.it/" in dove(t), t, dove(t))
print("== quello che non sta in un negozio")
for c in NON_SI_COMPRANO.replace("\n", "").split(";"):
    t = f"trovami {c} sotto i 60 euro"
    ver("amazon" not in dove(t) and "mediaworld" not in dove(t), t, dove(t))

print("== un conto non e' una compera")
for t in ("un tavolo da 250 euro e 4 sedie a 60 l'una, più iva: totale?", "maglione da 80 euro scontato del 20%", "un maglione da 80 euro scontato del 30% e poi un altro 10%, quanto viene?", "divano da 900 euro, sconto 15%: prezzo finale?", "un frigorifero da 600 euro con il 25% di sconto quanto costa?",
          "scarpe da 120 euro al 40% di sconto", "se una giacca costa 90 euro e la scontano del 50% quanto pago?", "una tv da 500 euro ribassata del 15%", "un paio di jeans da 70 euro meno 20%", "20% off su un paio di scarpe da 100 euro", "un portatile da 800 euro iva esclusa quanto viene con l'iva?",
          "una sedia da 45 euro + iva 22%", "tre magliette da 12 euro l'una quanto fanno in tutto?", "2 lampade a 35 euro ciascuna e un tappeto da 90: totale?", "stampante da 90 euro, sconto del 10% e spedizione 5 euro: quanto spendo?", "un libro da 18 euro con lo sconto del 5%", "a jacket at 80 euro with 30% off, how much is it?",
          "prezzo finale di una bici da 350 euro scontata del 20%", "un computer da 1000 euro in 24 rate quanto viene al mese?", "un furgone da 20.000 euro in 48 rate al 6%: ce la faccio?"):
    ver(not dove(t), t, dove(t))
for t in ("trovami un maglione scontato sotto i 50 euro", "cerco scarpe da corsa scontate almeno del 30% sotto gli 80 euro", "un maglione da 80 euro", "trovami una tv in sconto del 20% sotto i 400 euro", "trovami un divano a meno di 500 euro iva inclusa", "trovami 4 sedie da giardino, massimo 40 euro l'una", "guidami a trovare un portatile sotto i 600 euro"):
    ver(dove(t), f"questa invece si compra: {t}", dove(t))

print("== i gusti di chi riceve il regalo")
for t, c_e in (("trovami un regalo per mio fratello, gli piace la fotografia, sotto i 50 euro", "fotografia"), ("un regalo per la mia collega, ama i gatti, max 20 euro", "gatti"), ("regalo per mio nonno che va matto per la pesca, massimo 30 euro", "pesca"), ("cerco un regalo per mia cugina: è una fan di Harry Potter, sotto i 25 euro", "Harry Potter"),
               ("mi serve un regalo per il mio ragazzo, è appassionato di calcio, max 40 euro", "calcio"), ("un regalo per mia mamma, le piace cucinare, 30 euro massimo", "cucinare"), ("trovami un gioco per mio figlio di 6 anni, gli piacciono i treni, sotto i 30 euro", "treni"), ("un libro per mia nipote, adora i cavalli, max 15 euro", "cavalli"),
               ("un regalo per un'amica a cui piace lo yoga, massimo 25 euro", "yoga"), ("regalo per mio padre, colleziona orologi, max 100 euro", "orologi"), ("un regalo per mio marito, ha 45 anni e ama la montagna, sotto i 60 euro", "montagna"), ("cerca un regalo per una coppia che ama viaggiare, max 50 euro", "viaggiare"),
               ("mi serve un regalo per mia nonna, fa 80 anni. spendo massimo 30 euro, le piacciono i cruciverba e l'orto", "cruciverba orto"), ("trovami un regalo per mia figlia di 8 anni, adora i cavalli, max 40 euro", "8 anni cavalli"), ("regalo per mio fratello che suona la chitarra, max 40 euro", "chitarra"),
               ("trovami una bici per mia figlia, ama il rosa, sotto i 150 euro", "bici rosa"), ("un regalo per mio nipote, ha 5 anni e adora i dinosauri, massimo 25 euro", "di 5 anni dinosauri")):
    cosa = C.capisci(t, OGGI).cosa
    ver(c_e.lower() in cosa.lower() and "adora" not in cosa and " ama " not in cosa, t, cosa)
for t, no in (("un regalo per la mia prof, non le piacciono i fiori, max 20 euro", "fiori"), ("trovami un regalo per Bea Verdolini, adora il cioccolato, max 20 euro", "Verdolini"), ("trovami un regalo per Bea, max 20 euro", "Bea"), ("un regalo per Giulia, le piace Harry Potter, max 25 euro", "Giulia")):
    ver(no not in C.capisci(t, OGGI).cosa and no not in dove(t), f"non esce «{no}»: {t}", (C.capisci(t, OGGI).cosa, dove(t)))
ver("Natale" in C.capisci("un regalo per Natale, max 20 euro", OGGI).cosa, "Natale non e' una persona", C.capisci("un regalo per Natale, max 20 euro", OGGI).cosa)

print("== «trovamene uno»: la cosa l'ha detta un attimo prima")
for t, cosa, pezzo in (
        ("ho rotto il frullatore, trovamene uno sotto i 50 euro", "frullatore", "amazon.it/s?k=frullatore&rh=p_36:-5000"), ("ciao jack ho rotto il frullatore trovamene uno sotto i 50 euro", "frullatore", "k=frullatore&"), ("mi si è rotto il phon, trovamene uno sotto i 30 euro", "phon", "k=phon&"),
        ("ho finito le capsule del caffè, trovamene di compatibili sotto i 20 euro", "capsule del caffè compatibili", "k=capsule"), ("mi piacciono le cuffie della Sony, trovamene un paio sotto i 100 euro", "cuffie della Sony", "p_36:-10000"), ("ho perso le cuffie bluetooth, cercamene un altro paio, massimo 40 euro", "cuffie bluetooth", "p_36:-4000"),
        ("mi serve uno zaino, trovamene uno sotto i 50 euro", "zaino", "k=zaino&"), ("vorrei una bici usata, trovamene una a Bologna sotto i 200 euro", "bici", "subito.it/annunci-emilia-romagna/vendita/biciclette/bologna"), ("la lavatrice non va più, trovamene una sotto i 400 euro", "lavatrice", "query=lavatrice"),
        ("il mio telefono è rotto, trovamene uno sotto i 300 euro", "telefono", "k=telefono&"), ("mi hanno rubato la bici, trovamene un'altra usata a Bologna sotto i 150 euro", "bici", "pe=150"), ("devo cambiare il divano: trovamelo sotto i 500 euro", "divano", "k=divano&"), ("cuffie bluetooth sotto i 50 euro, trovamele", "cuffie bluetooth", "k=cuffie bluetooth&"),
        ("sto cercando un hotel a Rimini per sabato, trovamene uno sotto gli 80 euro", "hotel", "price=EUR-min-80-1"), ("mi servono tre sedie da giardino, trovamele sotto i 30 euro l'una", "sedie da giardino", "k=sedie da giardino&"), ("ho rotto il frullatore, dove ne trovo uno sotto i 50 euro?", "frullatore", "k=frullatore&"),
        ("ho 50 euro e mi serve uno zaino, trovamene uno", "zaino", "p_36:-5000"), ("mia figlia ha perso l'apparecchio per i denti, trovamene uno", "apparecchio per i denti", ""), ("ho mangiato in un ristorante buonissimo a Lecce, trovamene uno simile a Bologna", "ristorante buonissimo", ""), ("my blender broke, find me another one under 50 euros", "blender", "")):
    v = C.capisci(t, OGGI)
    ver(v.cosa == cosa and pezzo in dove(t), t, (v.cosa, dove(t)))
ver(C.capisci("ho mangiato in un ristorante buonissimo a Lecce, trovamene uno simile a Bologna", OGGI).dove == "Bologna", "e il posto e' quello dove lo vuole, non quello di prima")
for t in ("ho perso il gatto, trovamelo", "ho salvato il curriculum, trovamelo", "trovamene uno sotto i 50 euro", "trovamelo", "ho comprato una giacca, trovami dei pantaloni sotto i 60 euro", "la macchina non parte, trovami un meccanico a Lecce", "cerca il mio curriculum", ""):
    ver(S.col_suo_nome(t) == t, f"qui non cambia niente: «{t}»", S.col_suo_nome(t))
for t, cerca in (("ho rotto il frullatore, trovamene uno sotto i 50 euro", "frullatore sotto i 50 euro"), ("la lavatrice non va più, trovamene una sotto i 400 euro", "lavatrice sotto i 400 euro"), ("ho finito il libro di Harry Potter, trovamene uno simile", "libro simile a Harry Potter"), ("vorrei un cane, trovamene uno in adozione a Bologna", "cane in adozione a Bologna")):
    ver(A._in_altri_modi(t, OGGI)[0] == cerca and L.parole_da_cercare(t).endswith(cerca), f"cosa va a cercare: {cerca}", (A._in_altri_modi(t, OGGI), L.parole_da_cercare(t)))
r = D.ricerca_di_riserva("la lavatrice non va più, trovamene una sotto i 400 euro")
ver(r and r.testo.endswith("lavatrice sotto i 400 euro"), "e quando l'AI non lo sa", r)

print("== «dove trovo…» chiede la cosa")
for t, cosa in (("dove trovo delle cuffie sotto i 50 euro", "cuffie"), ("dove posso comprare un phon sotto i 30 euro?", "phon"), ("dove si compra un frullatore a meno di 40 euro?", "frullatore"), ("dove conviene comprare una lavatrice sotto i 400 euro?", "lavatrice"), ("trovami dei pantaloni che ci stanno bene sotto i 60 euro", "pantaloni")):
    ver(C.capisci(t, OGGI).cosa == cosa and dove(t), t, (C.capisci(t, OGGI).cosa, dove(t)))
ver(C.capisci("dove ho comprato le scarpe?", OGGI).cosa.startswith("dove") and not dove("dove ho comprato le scarpe?"), "«dove ho comprato le scarpe?» e' una cosa sua")

print("== in chat, senza PC: la risposta pigra torna indietro")
for t in ("ho rotto il frullatore, trovamene uno sotto i 50 euro", "mi si è rotto il phon, trovamene uno sotto i 30 euro", "dove trovo uno zaino sotto i 40 euro?"):
    r, _v = in_chat([], t, "Puoi cercare su Amazon o in un negozio di elettronica della tua zona.", trovato="Verdolini 500, 29,90 euro, da Casa Verdolini.", poi="Il Verdolini 500 costa 29,90 euro da Casa Verdolini.")
    ver("29,90" in r["reply"], t, r["reply"])

print("== testi enormi")
da = time.perf_counter()
for x in ("ho rotto il " * 400, "il frullatore non " * 300, "trovamene uno " * 400, "ho rotto il frullatore, trovamene uno " * 100, "le piace " * 500, "un regalo per " * 400, "set di " * 700, "dove posso comprare " * 300, "scontato del " * 500, "l'una " * 900, "a" * 5000, "è rotto " * 500, " " * 5000 + "trovamene", "ha 5 " * 900):
    S.col_suo_nome(x), S.leggi(x), C.capisci(x, OGGI), C.da_dove(x[:400], OGGI), C._SI_COMPRANO.match(x), C._UN_CALCOLO.search(x), S._COSA_LE_PIACE.search(x)
ver(time.perf_counter() - da < 6, "veloce", round(time.perf_counter() - da, 2))
print(f"{sum(esiti)}/{len(esiti)}")
sys.exit(not all(esiti))
