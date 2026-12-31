"""Il programma di un cinema: ogni orario sotto al suo film (30/12/2026). Le pagine sono fatte come quelle vere (ucicinemas.it, cinelandia.it, cinemap.it, mymovies.it), coi titoli inventati. Senza AI e senza browser."""
from richiesta_intera import FATTI, Sito, in_chat, jack, oggi_e, ver, visti, esci  # noqa: I001 - per primo: svuota le chiavi

import asyncio
import datetime

from app import orari_letti, pagina_del_dato as D, prezzi_letti, programma_film as F, tappe, webpage

oggi_e(2026, 12, 30)   # un mercoledi'
H = F.scritta


def come(film, costa=True):
    """«Il faro: 18:30 2D 7,90 / 21:00 …», per confrontare."""
    return {t: [" ".join(x for x in (H(o), c, p if costa else "") if x) for o, c, p in ore] for t, ore in film.items()}


# ---- 1. la pagina fatta come ucicinemas.it: titolo, trama, avvisi, formato, ora, prezzo
TRAMA = "Un guardiano del faro scopre che la luce attira qualcosa che non dovrebbe esistere, e per sette notti di fila deve tenerla spenta mentre tutto il paese lo cerca."
AVVISO = "Si ricorda che il film inizia circa 25 minuti dopo l’orario di inizio proiezione comunicato"
ALTRI = ("Vuoi vedere gli orari in altri cinema per questo titolo?", "Vai al film")


def un_film(titolo, *formati, trama=TRAMA):
    righe = [titolo, trama, AVVISO, "Vai ai dettagli"]
    for formato, costa, *ore in formati:
        righe += formato.split("/")
        for o in ore:
            righe += [o, f"Da {costa} €"]
    return [*righe, *ALTRI]


TESTA = ["Cinema", "Film", "Esperienze", "Tutti i cinema", "Verdolini Cinemas Aurora | Lecce", "Viale dei Tigli 12", "Lecce", "SHOWTIMES", "Filtra", "Oggi", "gio 31 dic", "ven 1 gen", "sab 2 gen", "Giorni successivi", "Stai guardando la programmazione di mercoledì 30 dicembre"]
AURORA = [*TESTA,
          *un_film("Robot in vacanza: L'ultima batteria", ("XL - INFINITY VISION", "9,90", "13:30", "17:20", "21:20"), ("2D", "7,90", "11:20", "18:40", "22:20", "23:05"), ("2D/ENG/sottotitoli ITA", "7,90", "12:10", "20:30")),
          *un_film("Il faro spento", ("2D", "7,90", "12:00", "18:30", "21:30"), ("XL", "8,90", "20:00")),
          *un_film("Mare calmo - Parte Tre", ("2D", "7,90", "18:10", "21:40"), ("2D/ENG/sottotitoli ITA", "7,90", "21:10")),
          *un_film("Salsedine!", ("2D", "7,90", "16:10", "19:20", "22:00")),
          *un_film("Zia Verdolini e il fantasma", ("2D", "7,90", "11:00", "13:40")),
          "Notte di karaoke: Live Viewing C.A.", TRAMA, "Non ci sono proiezioni previste in questa data.", "Riprova di nuovo tra qualche ora.", "Prossima data disponibile", "sab 2 gen", "Vai al film",
          "Privacy", "Lavora con noi"]
aurora = F.leggi("\n".join(AURORA))
ver(come(aurora)["Il faro spento"] == ["12:00 2D 7,90", "18:30 2D 7,90", "21:30 2D 7,90", "20:00 XL 8,90"], "UCI: ore, formato e prezzo sotto al loro film", come(aurora))
ver(come(aurora)["Robot in vacanza: L'ultima batteria"][:4] == ["13:30 XL - INFINITY VISION 9,90", "17:20 XL - INFINITY VISION 9,90", "21:20 XL - INFINITY VISION 9,90", "11:20 2D 7,90"] and come(aurora)["Robot in vacanza: L'ultima batteria"][-1] == "20:30 2D ENG sottotitoli ITA 7,90", "UCI: tre formati nello stesso film", come(aurora))
ver(list(aurora) == ["Robot in vacanza: L'ultima batteria", "Il faro spento", "Mare calmo - Parte Tre", "Salsedine!", "Zia Verdolini e il fantasma", "Notte di karaoke: Live Viewing C.A."], "UCI: i film della pagina, in fila, e niente altro", list(aurora))
ver(aurora["Notte di karaoke: Live Viewing C.A."] == [], "un film che quel giorno non c'e' resta, senza ore")
ver(F.giorno_mostrato("\n".join(AURORA)) == (30, 12), "il giorno che la pagina sta mostrando")
ver(F.giorno_mostrato("Spettacoli di sabato 2 gennaio\nProgrammazione di mercoledì 30 dicembre") is None, "due giorni diversi: non si sa")
ver(sum(map(len, aurora.values())) == 21, "tutte le ore della pagina, una volta sola", sum(map(len, aurora.values())))

# ---- 2. come cinelandia.it: il genere sopra al titolo, e sotto a ogni film i suoi giorni
CINELANDIA = ["CINELANDIA VERDE", "Audio avvolgente a 360 gradi.", "Poltrone reclinabili con un sistema integrato di massaggio personalizzabile per un relax totale, in tutte le sale del cinema.", "SCOPRI DI PIÚ", "FILM IN SALA", "Dal 16 Dicembre 2026 al 10 Gennaio 2027 verrà applicata la tariffa festiva.",
              "COMMEDIA | 105'", "Salsedine!", "PRENOTA", "MARTEDI’ 29", "15.00 – 17.30", "MERCOLEDI’ 30", "16.30 – 19.00 – 22.40", "GIOVEDI’ 31", "/",
              "AZIONE, AVVENTURA, FANTASCIENZA | 151'", "4 Senses – Robot in vacanza: L'ultima batteria", "PRENOTA", "MERCOLEDI’ 30", "12.00 – 19.10",
              "AZIONE, AVVENTURA, FANTASCIENZA | 151'", "Robot in vacanza: L'ultima batteria", "PRENOTA", "MERCOLEDI’ 30", "14.00 – 20.40", "GIOVEDI’ 31", "14.10",
              "AVVENTURA | 140'", "(Lingua Originale) Mare calmo – Parte Tre", "PRENOTA", "MARTEDI’ 29", "21.40", "MERCOLEDI’ 30", "21.45",
              "ANIMAZIONE, FAMIGLIA | 98'", "Zia Verdolini e il fantasma", "PRENOTA", "GIOVEDI’ 31", "14.00 – 16.30"]
mercoledi = datetime.date(2026, 12, 30)
verde = F.leggi("\n".join(CINELANDIA), mercoledi)
ver(come(verde) == {"Salsedine!": ["16:30", "19:00", "22:40"], "Robot in vacanza: L'ultima batteria": ["12:00 4 Senses", "19:10 4 Senses", "14:00", "20:40"], "Mare calmo – Parte Tre": ["21:45 Lingua Originale"], "Zia Verdolini e il fantasma": []},
    "Cinelandia: solo le ore di quel giorno, la sala speciale separata dal titolo", come(verde))
ver(F._sotto_ai_giorni(CINELANDIA) and not F._sotto_ai_giorni(AURORA), "i giorni sotto ai film, e la fila dei giorni da premere")

# ---- 3. come cinemap.it: voti, durata e genere sotto al titolo, la lingua dopo l'ora
CINEMAP = ["Fascia oraria", "PROGRAMMAZIONE", "mercoledì 30 dicembre", "Robot in vacanza: L'ultima batteria", "6.9", "IMDb", "🍅", "48%", "2h 45min", "Fantascienza", "Azione", "17:20", "IT", "20:00", "IT", "INFINITY VISION", "20:40", "VOS", "23:50", "IT",
           "Salsedine!", "Salsedine!", "1h 45min", "Commedia", "17:50", "IT", "21:00", "IT", "Mare calmo - Parte tre", "7.9", "IMDb", "2h 20min", "Fantascienza", "Avventura", "17:30", "IT", "IMAX", "21:00", "IT"]
ver(come(F.leggi("\n".join(CINEMAP), mercoledi)) == {"Robot in vacanza: L'ultima batteria": ["17:20 IT", "20:00 IT INFINITY VISION", "20:40 VOS", "23:50 IT"], "Salsedine!": ["17:50 IT", "21:00 IT"], "Mare calmo - Parte tre": ["17:30 IT IMAX", "21:00 IT"]},
    "Cinemap: il formato scritto dopo l'ora e' di quell'ora, e il genere non e' un titolo", come(F.leggi("\n".join(CINEMAP), mercoledi)))

# ---- 4. i cinema di una citta', un film per riga (cerca_bene.film_in_sala)
CITTA = ["SALSEDINE! (Commedia, 97 minuti): CINEMA EUROPA 15:30 21:30; MULTISALA AURORA, SURBO 16:10 19:20", "IL FARO SPENTO (Horror, 110 minuti): MULTISALA AURORA, SURBO 18:30 21:00", "L'ORTO DI ZIA (Commedia, 90 minuti): CINEMA EUROPA 17:30"]
citta = F.leggi("\n".join(CITTA))
ver(come(citta)["Salsedine!"] == ["15:30 @CINEMA EUROPA", "21:30 @CINEMA EUROPA", "16:10 @MULTISALA AURORA, SURBO", "19:20 @MULTISALA AURORA, SURBO"] and F.di_piu_cinema(citta), "una citta': di ogni ora si sa il cinema", come(citta))
ver(list(citta) == ["Salsedine!", "Il Faro Spento", "L'orto di Zia"], "i titoli tutti maiuscoli si scrivono normali", list(citta))
ver(come(F.leggi("\n".join(r.replace("MULTISALA AURORA, SURBO", "CINEMA EUROPA") for r in CITTA)))["Il Faro Spento"] == ["18:30", "21:00"], "un cinema solo: il suo nome non si ripete a ogni ora")
ver(F.leggi("\n".join([*AURORA, "Biglietteria: Lun-Ven 15:30", "Bar: Aperto dalle 15:00"])) == aurora, "due righe con gli orari della biglietteria non fanno di una pagina un elenco di film")

# In lingua originale: fra parentesi, dopo gli altri orari o al posto loro. Chi li chiede vuole solo quelli (30/12/2026).
VO = "Mano 1: «Cinema Lecce» (https://www.verdolinifilm.test/cinema/lecce/)\nCHE COSA C'E' SCRITTO:\nIL FARO SPENTO (Horror, 110 minuti): CINEMA EUROPA 18:30 21:30 (versione originale con sottotitoli: 19:00); CINEMA ODEON (versione originale con sottotitoli: 18:45 21:45)\nMARE CALMO (Avventura, 100 minuti): CINEMA ODEON (LECCE) 19:20 22:00"
vo = F.leggi(VO)
ver(F.elenco(vo) == "- **Il Faro Spento** – Cinema Europa: 18:30, 21:30; Cinema Europa (in lingua originale, coi sottotitoli): 19:00; Cinema Odeon (in lingua originale, coi sottotitoli): 18:45, 21:45\n- **Mare Calmo** – Cinema Odeon (Lecce): 19:20, 22:00", "gli spettacoli in lingua originale restano distinti, e le parentesi si chiudono", F.elenco(vo))
for sue in ("che film danno stasera a lecce in lingua originale?", "che film danno stasera a lecce in inglese?"):
    ver(F.elenco(F._voluti(vo, sue)) == "- **Il Faro Spento** – Cinema Europa (in lingua originale, coi sottotitoli): 19:00; Cinema Odeon (in lingua originale, coi sottotitoli): 18:45, 21:45", f"«{sue}»: solo quelli", F.elenco(F._voluti(vo, sue)))
ver(F._voluti({"Dune": [((21, 0), "2D HI sottotitoli ITA", "")]}, "che film danno stasera in inglese?") == {}, "in hindi non e' in inglese")
UNO_VO = VO.replace("CINEMA ODEON (LECCE)", "CINEMA EUROPA").replace("CINEMA ODEON", "CINEMA EUROPA")
ver(not F.di_piu_cinema(F.dei_cinema(UNO_VO)) and F.elenco(F.leggi(UNO_VO)).startswith("- **Il Faro Spento** – 18:30, 21:30; in lingua originale, coi sottotitoli: 18:45, 19:00, 21:45"), "un cinema solo, con una proiezione in lingua originale: resta uno solo", F.elenco(F.leggi(UNO_VO)))

# ---- 5. sotto a ogni film ci sono i cinema: qui non si sa mettere insieme, e non si inventa
SOTTO_I_CINEMA = ["Salsedine!", "1h 45min", "Commedia", "Europa", "15:30", "21:30", "Odeon", "16:10", "Il faro spento", "1h 50min", "Horror", "Europa", "18:30", "Odeon", "21:00"]
ver(F.leggi("\n".join(SOTTO_I_CINEMA)) == {}, "un nome solo che torna sotto a due film e' un cinema", F.leggi("\n".join(SOTTO_I_CINEMA)))
ver(F.leggi("\n".join([*SOTTO_I_CINEMA[:3], "Multisala Aurora", "15:30", "Il faro spento", "Horror", "Cinema Odeon", "18:30"])) == {}, "«Multisala Aurora» non e' un film")
ver(F.leggi("Orari di apertura\nLunedì\n9:00 - 13:00\nMartedì\n9:00 - 13:00") == {}, "gli orari di un ufficio non sono film", F.leggi("Orari di apertura\nLunedì\n9:00 - 13:00\nMartedì\n9:00 - 13:00"))
PER_NOME = "Il faro spento\nMartedì\n17:00\nMercoledì\n18:30 21:00\nGiovedì\n22:00\nSalsedine!\nMercoledì\n19:20\nVenerdì\n20:00"
ver(come(F.leggi(PER_NOME, mercoledi)) == {"Il faro spento": ["18:30", "21:00"], "Salsedine!": ["19:20"]}, "i giorni detti solo col nome: vale quello che vuole lui", come(F.leggi(PER_NOME, mercoledi)))
ver(come(F.leggi(pagina_di_prova := "Mano 1: «Salsedine» (https://www.verdolini.test/film/salsedine):\n19:20\n22:00\nIl faro spento\n21:30")) == {"Il faro spento": ["21:30"]}, "la riga dell'app che dice dove siamo non e' un titolo", come(F.leggi(pagina_di_prova)))

# ---- 6. righe che sono formati, schede o titoli
for r in ("2D", "XL - INFINITY VISION", "sottotitoli ITA", "2D ENG", "IT", "Lingua originale con sottotitoli in italiano", "Sala 4", "Sala Energia", "VOS", "HI", "v.o. sottotitolata"):
    ver(D._COM_E.match(r) and D._non_e_un_titolo(r), f"«{r}» dice com'e' la proiezione")
for r in ("COMMEDIA | 105'", "AZIONE, AVVENTURA | 151’", "2h 45min", "Fantascienza", "Drammatico, Thriller", "Durata: 97 min"):
    ver(D._SCHEDA.match(r) and D._non_e_un_titolo(r), f"«{r}» e' la scheda del film")
for r in ("Infinity Vision – Dune", "(Lingua Originale) Mare calmo", "Atmos – Salsedine!", "It", "La commedia dei potenti", "Guerra e pace", "Sala d'attesa con vista", "2001: Odissea nello spazio", "Venerdì nero", "Standard di vita"):
    ver(not D._non_e_un_titolo(r), f"«{r}» e' un titolo")
for t, vuole in (("Infinity Vision – Dune", ("Dune", "Infinity Vision")), ("(Lingua Originale) Mare calmo – Parte Tre", ("Mare calmo – Parte Tre", "Lingua Originale")), ("Dune (V.O.)", ("Dune", "V.O.")), ("Mare calmo - VOS", ("Mare calmo", "VOS")), ("IT - CAPITOLO DUE", ("IT - CAPITOLO DUE", "")), ("Mare calmo - Parte Tre", ("Mare calmo - Parte Tre", ""))):
    ver(F._separa(t) == vuole, f"«{t}»: titolo e sala", F._separa(t))

# ---- 7. una pagina che arriva a pezzi: quello che sta in fondo va al suo posto
PEZZI = ('<main><h2>Salsedine!</h2><template id="P:1"></template><h2>Il faro spento</h2><template id="P:2"></template></main>'
         '<div hidden id="S:1"><p>18:30</p><template id="P:3"></template></div><script>$RS("S:1","P:1")</script><div hidden id="S:2"><p>21:00</p></div><script>$RS("S:2","P:2")</script><div hidden id="S:3"><b>22:40</b></div><script>$RS("S:3","P:3")</script>')
righe = [r for r in webpage.testo_html(webpage._in_ordine(PEZZI)).split("\n") if r.strip()]
ver(righe == ["Salsedine!", "18:30", "22:40", "Il faro spento", "21:00"], "le ore tornano sotto al loro film", righe)
ver(webpage._in_ordine("<p>ciao</p>") == "<p>ciao</p>" and webpage._in_ordine('<div hidden id="S:1">x</div>') == '<div hidden id="S:1">x</div>', "una pagina normale resta com'e'")
ver("resta" in webpage._in_ordine('<p>a</p><div hidden id="S:9"><p>resta</p></div><script>$RS("S:9","P:9")</script>'), "un pezzo senza il suo posto non si perde")

# ---- 8. che cosa vuole l'utente
for detto, vuole in (("che film danno stasera all'aurora?", (1080, 1800)), ("che film ci sono dopo le 21?", (1260, 1800)), ("stasera dopo le 9 e mezza che danno?", (1290, 1800)), ("che danno stasera prima delle 21?", (1080, 1260)), ("che film danno oggi pomeriggio?", (720, 1140)),
                     ("che film danno domani mattina?", (300, 780)), ("che film danno domani?", (0, 1800)), ("che film danno oggi dalle 18 alle 20?", (1080, 1200)), ("e domani?\nche film danno stasera all'aurora?", (0, 1800)), ("lecce\nche film danno stasera su verdolini.it", (1080, 1800)),
                     ("what movies are on tonight after 9pm?", (1260, 1800)), ("che film danno stasera tra le 20 e le 22", (1200, 1320))):
    ver(F.fascia(detto) == vuole, f"«{detto}»: le ore che vuole", F.fascia(detto))
uno = {"film": aurora, "giorno": (30, 12), "titolo": "Verdolini Cinemas | Verdolini Cinemas Aurora | Lecce", "parole": frozenset("verdolini cinemas aurora lecce viale dei tigli".split()), "piu_cinema": False}
for detto, vuole in (("guidami a vedere che film danno stasera su verdolinicinemas.it", "tutti"), ("che film danno stasera all'aurora di lecce, con orari e prezzi?", "tutti"), ("vai su verdolinicinemas.it e dimmi quali film ci sono dopo le 21 all'aurora", "tutti"), ("quali film in inglese danno domani?", "tutti"),
                     ("a che ora fanno il faro spento stasera?", "suoi"), ("a che ora danno mare calmo all'aurora e quanto costa?", "suoi"), ("what movies are playing tonight?", "tutti"),
                     ("che film per bambini danno stasera?", ""), ("che film ci sono sotto gli 8 euro?", ""), ("quali film in 3d danno?", ""), ("dimmi tre film da vedere stasera", ""), ("consigliami un film per stasera", ""), ("qual e l'ultimo spettacolo del faro spento?", ""),
                     ("che film horror danno stasera?", ""), ("a che ora c'e il prossimo spettacolo di salsedine?", ""), ("quanto costa il biglietto per il faro spento?", ""), ("prenota il faro spento per le 21:30", "")):
    ver(F._li_vuole(detto, uno) == vuole, f"«{detto}»: {vuole or 'non tutti'}", F._li_vuole(detto, uno))
domani = {**uno, "film": {**aurora, "Domani": [((21, 0), "2D", "7,90")]}}
ver(F._li_vuole("che film danno domani all'aurora?", domani) == "tutti" and "Il faro spento" in F._voluti(domani["film"], "che film danno domani all'aurora?"), "un film che si chiama «Domani» non e' nominato da chi chiede di domani")
ver([H(o) for o, *_x in F._voluti(aurora, "quali film in inglese danno stasera?")["Robot in vacanza: L'ultima batteria"]] == ["20:30"] and set(F._voluti(aurora, "quali film in inglese danno stasera?")) == {"Robot in vacanza: L'ultima batteria", "Mare calmo - Parte Tre"}, "in inglese, di sera", F._voluti(aurora, "quali film in inglese danno stasera?"))
ver(F._voluti({"Uno": [((21, 0), "", "")], "Due": [((20, 0), "", "")]}, "che film in inglese danno?") == {"Uno": [((21, 0), "", "")], "Due": [((20, 0), "", "")]}, "se la pagina non dice le lingue non si toglie niente")

# ---- 9. gli orari sotto al film sbagliato
def storte(risposta, *programmi, sue="che film danno stasera all'aurora?"):
    return [(t, H(o), d) for t, o, d in F.sbagliate(risposta, list(programmi) or [uno], sue)]


GIUSTA = "\n".join(["Ecco i film di stasera all'Aurora:", "", "- **Robot in vacanza** – 18:40, 20:30, 22:20, 23:05 (7,90 €), XL alle 21:20 (9,90 €)", "- **Il faro spento** – 18:30, 21:30 (7,90 €), 20:00 (8,90 €)", "- **Mare calmo - Parte Tre** – 18:10, 21:10, 21:40 (7,90 €)", "- **Salsedine!** – 19:20, 22:00 (7,90 €)", "", "Vuoi che ti apra la pagina per prenotare?"])
ver(not storte(GIUSTA), "una risposta giusta resta giusta", storte(GIUSTA))
for detta, vuole, che in (
        ("**Il faro spento**\n- 21:20 → 9,90 €\n\n**Robot in vacanza**\n- 18:40 → 7,90 €", [("Il faro spento", "21:20", "Robot in vacanza: L'ultima batteria")], "l'ora sotto a un altro titolo"),
        ("- Salsedine! – 21:40 (7,90 €)\n- Il faro spento – 21:30", [("Salsedine!", "21:40", "Mare calmo - Parte Tre")], "sulla stessa riga"),
        ("| Film | Orari |\n|---|---|\n| Il faro spento | 18:30, 22:00 |\n| Salsedine! | 19:20 |", [("Il faro spento", "22:00", "Salsedine!")], "in una tabella"),
        ("- 18:30 – Il faro spento\n- 19:20 – Mare calmo\n- 22:00 – Salsedine!", [("Mare calmo - Parte Tre", "19:20", "Salsedine!")], "prima l'ora, poi il film"),
        ("- Il faro spento: 18:30\n- Salsedine!: 19:20\n- Un altro film: 21:40", [("?", "21:40", "Mare calmo - Parte Tre")], "«un altro film», col suo orario"),
        ("- Il faro spento – 20:00 (7,90 €)\n- Salsedine! – 19:20 (7,90 €)", [("Il faro spento", "20:00", "8,90 €")], "il prezzo di un'altra sala"),
        ("- Il faro spento – alle 6:30 pm\n- Salsedine! – 7:20 pm", [], "le ore scritte all'inglese"),
        ("- Il faro spento – 18:30, 20:00, 21:30 (da 7,90 €)\n- Salsedine! – 19:20", [], "«da 7,90 €» va bene anche per chi costa di piu'"),
        ("Il faro spento c'è alle 21:30 (il film vero comincia verso le 21:55).\nSalsedine! alle 22:00.\nLa biglietteria apre alle 18:10.", [], "l'apertura della biglietteria non e' uno spettacolo"),
        ("- Il faro spento: 18:30\n- Salsedine!: 19:20\n\nPer cena, la Trattoria Da Verdolini è aperta dalle 19:20 alle 22:20.", [], "il ristorante non e' un film"),
        ("Lo spettacolo più tardi di stasera è alle 23:05.", [], "una frase che non dice di che film parla")):
    ver(storte(detta) == vuole, che, storte(detta))
ver(not storte("- Il faro spento: 18:30\n- Salsedine!: 19:20", {**uno, "film": {"Il faro spento": aurora["Il faro spento"], "Salsedine!": aurora["Salsedine!"]}}), "due film soli")

# ---- 10. piu' cinema letti: vale quello scritto accanto
ODEON = {**uno, "titolo": "Verdolini Cinemas | Verdolini Cinemas Odeon | Lecce", "parole": frozenset("verdolini cinemas odeon lecce via delle rose".split()), "film": {"Il faro spento": [((17, 0), "2D", "7,90"), ((21, 20), "2D", "7,90")], "Mare calmo - Parte Tre": [((10, 30), "2D ENG", "7,90"), ((18, 30), "2D", "7,90")]}}
ver(storte("**Il faro spento**\n- Aurora: 18:30, 21:30\n- Odeon: 17:00, 21:20\n\n**Mare calmo**\n- Odeon: 18:30", uno, ODEON) == [], "di ogni riga si sa il cinema")
ver(storte("**Il faro spento**\n- Aurora: 21:20\n- Odeon: 17:00", uno, ODEON) == [("Il faro spento", "21:20", "Robot in vacanza: L'ultima batteria")], "l'ora dell'altro cinema", storte("**Il faro spento**\n- Aurora: 21:20\n- Odeon: 17:00", uno, ODEON))
ver(storte("**Odeon**\n- Il faro spento: 17:00, 21:30\n\n**Aurora**\n- Il faro spento: 18:30", uno, ODEON)[0][:2] == ("Il faro spento", "21:30"), "il cinema scritto sopra ai suoi film", storte("**Odeon**\n- Il faro spento: 17:00, 21:30\n\n**Aurora**\n- Il faro spento: 18:30", uno, ODEON))
ver(storte("**Robot in vacanza**\n- Aurora: 12:10, 20:30\n- Odeon: 10:30", uno, ODEON, sue="quali film in inglese danno a lecce?") == [("Robot in vacanza: L'ultima batteria", "10:30", "Mare calmo - Parte Tre")], "in inglese, in un cinema dove e' un altro film", storte("**Robot in vacanza**\n- Aurora: 12:10, 20:30\n- Odeon: 10:30", uno, ODEON, sue="quali film in inglese danno a lecce?"))


# ---- 11. la risposta la corregge l'app
def stato(chiesto, *programmi, prima=(), **altro):
    return {"chiesto": chiesto, "user_message": chiesto, "messages": [{"role": "user", "content": chiesto}], "detti_prima": list(prima), "sul_pc": True, "programmi": {("x", n): p for n, p in enumerate(programmi or [uno])}, **altro}


STASERA = "guidami a vedere che film danno stasera all'Aurora"
ELENCO = ["- **Robot in vacanza: L'ultima batteria** – 18:40, 22:20, 23:05 (7,90 €); XL - INFINITY VISION: 21:20 (9,90 €); in inglese, coi sottotitoli: 20:30 (7,90 €)", "- **Il faro spento** – 18:30, 21:30 (7,90 €); XL: 20:00 (8,90 €)", "- **Mare calmo - Parte Tre** – 18:10, 21:40 (7,90 €); in inglese, coi sottotitoli: 21:10 (7,90 €)", "- **Salsedine!** – 19:20, 22:00 (7,90 €)"]
ver(F.aggiusta(stato(STASERA), GIUSTA) == GIUSTA, "una risposta giusta e completa non si tocca", F.aggiusta(stato(STASERA), GIUSTA))
messa = F.aggiusta(stato(STASERA), "Ecco i film di stasera all'Aurora di Lecce:\n\n**Il faro spento**\n- 21:20 → 9,90 €\n\n**Robot in vacanza**\n- 18:40 → 7,90 €\n\nIl film comincia circa 25 minuti dopo l'orario scritto. Vuoi che apra la pagina per prenotare?")
ver(messa.split("\n") == ["Ecco i film di stasera all'Aurora di Lecce:", "", *ELENCO, "", "Il film comincia circa 25 minuti dopo l'orario scritto. Vuoi che apra la pagina per prenotare?"], "orari storti e film mancanti: l'elenco giusto, e il resto com'era", messa)
messa = F.aggiusta(stato(STASERA), "All'Aurora stasera danno *Il faro spento* con questi orari:\n\n- 18:30 — 7,90 €\n\nC'è anche *Salsedine!*; se vuoi ti apro la sua pagina con gli orari.")
ver(messa.split("\n") == ["Ecco che cosa c'è in programma stasera (Verdolini Cinemas Aurora, Lecce, 30 dicembre):", "", *ELENCO], "un film solo su quattro, e per gli altri «se vuoi»: li dice tutti l'app", messa)
messa = F.aggiusta(stato(STASERA), "| Film | Orari |\n|---|---|\n| Il faro spento | 22:00 |\n| Salsedine! | 19:20 |\n\nBuona visione!")
ver(messa.split("\n") == ["Ecco che cosa c'è in programma stasera (Verdolini Cinemas Aurora, Lecce, 30 dicembre):", "", *ELENCO, "", "Buona visione!"], "di una tabella sbagliata non resta la testa", messa)
messa = F.aggiusta(stato(STASERA), "Non ho trovato film in programma stasera all'Aurora.")
ver(all(r in messa for r in ELENCO) and "Non ho trovato" not in messa, "«non ho trovato film», e nella pagina ce ne sono quattro", messa)
messa = F.aggiusta(stato("what movies are playing tonight at the Aurora?"), "Tonight at the Aurora:\n- Il faro spento: 21:20\n- Salsedine!: 19:20\n\nEnjoy the show, and tell me if you want me to open the booking page.")
ver("in English, with subtitles: 20:30 (7,90 €)" in messa and "in inglese" not in messa and messa.startswith("Tonight at the Aurora:") and messa.endswith("booking page."), "la risposta in inglese resta in inglese", messa)
messa = F.aggiusta(stato("a che ora fanno Il faro spento stasera all'Aurora e quanto costa?"), "Stasera all'Aurora Il faro spento c'è alle 18:30 e alle 21:20 (7,90 €).")
ver("- **Il faro spento** – 18:30, 21:30 (7,90 €); XL: 20:00 (8,90 €)" in messa and "Salsedine" not in messa and "21:20" not in messa, "di un film solo, solo quello", messa)
messa = F.aggiusta(stato("consigliami un film per stasera all'Aurora"), "Ti consiglio Il faro spento alle 21:20: è il più bello.\nOppure Salsedine! alle 19:20.")
ver("**Il faro spento** – 18:30, 21:30" in messa and "Mare calmo" not in messa and "21:20" not in messa, "un consiglio con l'ora sbagliata: gli orari veri di quelli che ha detto", messa)
buone = {
    "un consiglio con gli orari giusti": ("consigliami un film per stasera all'Aurora", "Ti consiglio Il faro spento alle 21:30."),
    "una condizione che l'app non capisce": ("che film per bambini danno stasera all'Aurora?", "Per i bambini c'è Salsedine! alle 19:20."),
    "solo i titoli, tutti": (STASERA, "Stasera all'Aurora danno Robot in vacanza, Il faro spento, Mare calmo e Salsedine!."),
    "l'ultimo spettacolo": ("a che ora c'è l'ultimo spettacolo del Faro spento all'Aurora?", "L'ultimo spettacolo del Faro spento è alle 21:30."),
    "si parla anche di domani": (STASERA, "Stasera:\n- Il faro spento: 18:30\n\nDomani invece:\n- Salsedine!: 21:15\n- Mare calmo: 21:00"),
    "una domanda": (STASERA, "Quale cinema ti interessa?"),
    "un'altra cosa": ("quanto costa il parcheggio dell'Aurora?", "Il parcheggio dell'Aurora è gratis per chi va al cinema."),
}
for che, (chiesto, detta) in buone.items():
    ver(F.aggiusta(stato(chiesto), detta) == detta, f"non si tocca: {che}", F.aggiusta(stato(chiesto), detta))
SBAGLIATA = "Stasera:\n- Il faro spento: 21:20\n- Salsedine!: 19:20"
for che, altro in {"nella conversazione a voce": {"vocale": True}, "a lavoro fermato": {"schermo_fermato": True}, "quando ha gia' concluso": {"concluso": "x"}}.items():
    ver(F.aggiusta(stato(STASERA, **altro), SBAGLIATA) == SBAGLIATA, f"non si tocca: {che}")
ver(F.aggiusta(stato(STASERA), SBAGLIATA) != SBAGLIATA and F.aggiusta(stato(STASERA), None) is None and F.aggiusta({**stato(STASERA), "programmi": {}}, SBAGLIATA) == SBAGLIATA, "senza un programma letto non si tocca niente")
ver(F.aggiusta(stato("che film danno domani all'Aurora?"), SBAGLIATA) == SBAGLIATA, "la pagina letta e' di oggi, e lui voleva domani: qui non si corregge niente")
ver(F.aggiusta(stato("che film danno nel weekend all'Aurora?"), SBAGLIATA) == SBAGLIATA, "voleva piu' giorni")
messa = F.aggiusta(stato("quali film danno stasera nei cinema Verdolini di Lecce?", uno, ODEON), "Ecco i film di stasera:\n\n**Aurora**\n- Il faro spento: 18:30\n- Salsedine!: 19:20\n\n**Odeon**\n- Il faro spento: 21:30\n- Mare calmo: 18:30\n\nBuona visione!")
ver(messa.split("\n") == ["Ecco i film di stasera:", "", "**Verdolini Cinemas Aurora, Lecce**", *ELENCO[1:], "", "**Verdolini Cinemas Odeon, Lecce**", "- **Il faro spento** – 21:20 (7,90 €)", "- **Mare calmo - Parte Tre** – 18:30 (7,90 €)", "", "Buona visione!"], "due cinema, ognuno coi suoi film", messa)
detta = "Ecco i film di stasera:\n\n**Aurora**\n- Il faro spento: 18:30\n\n**Odeon**\n- Il faro spento: 21:20\n- Mare calmo: 18:30"
ver(F.aggiusta(stato("quali film danno stasera nei cinema Verdolini di Lecce?", uno, ODEON), detta) == detta, "due cinema, orari giusti: non si tocca")


# ---- 11 bis. le risposte da premere, in fondo, non sono l'elenco (la seconda risposta di v6, 30/12/2026)
PULSANTI = " ```scelta: Quale biglietto vuoi?\n- Il faro spento – 18:30\n- Salsedine! – 19:20 (7,90 €)\n- No, va bene così```"
detta = "\n".join(["Ecco i film di stasera all'Aurora:", "", *ELENCO, "", "Ti aiuto a prenotarne uno?" + PULSANTI])
ver(F.aggiusta(stato(STASERA), detta) == detta, "l'elenco e' giusto e i pulsanti pure: non si tocca niente", F.aggiusta(stato(STASERA), detta))
messa = F.aggiusta(stato(STASERA), "Ecco i film di stasera all'Aurora:\n\n- Il faro spento: 21:20\n- Salsedine!: 19:20\n\nTi aiuto a prenotarne uno?" + PULSANTI)
ver(messa.split("\n")[:8] == ["Ecco i film di stasera all'Aurora:", "", *ELENCO, "", "Ti aiuto a prenotarne uno?"] and "- Il faro spento – 18:30\n- Salsedine! – 19:20 (7,90 €)\n- No, va bene così" in messa, "l'elenco sbagliato si rifa', e i pulsanti restano tutti", messa)
messa = F.aggiusta(stato(STASERA), "\n".join(["Ecco i film di stasera all'Aurora:", "", *ELENCO, "", "Quale prenoto?" + PULSANTI.replace("spento – 18:30", "spento – 19:20")]))
ver("Il faro spento – 19:20" not in messa and "- Salsedine! – 19:20 (7,90 €)\n- No, va bene così" in messa and all(r in messa for r in ELENCO), "un pulsante con l'ora di un altro film non si preme", messa)
messa = F.aggiusta(stato(STASERA), "\n".join(["Ecco i film di stasera all'Aurora:", "", *ELENCO, "", "Quale prenoto?\n\n```scelta\nQuale?\n- Il faro spento – 19:20\n- Salsedine! – 21:40\n- No, va bene così\n```"]))
ver("```" not in messa and "No, va bene" not in messa and messa.endswith("Quale prenoto?"), "se resta solo «No, va bene così» non c'e' piu' niente da scegliere", messa)
detta = "Vuoi che ti dica gli orari di stasera?\n\n```scelta\nDi quale?\n- Il faro spento\n- Salsedine!\n```"
ver(F.aggiusta(stato(STASERA), detta) == detta, "una domanda coi pulsanti, senza elenco: non se ne aggiunge uno", F.aggiusta(stato(STASERA), detta))


# ---- 11 ter. in che sala: «I primi due sono in sala XL - Infinity Vision, il terzo in IMAX», ed erano tutti in 2D (la seconda risposta di v4, 30/12/2026)
def in_sala(chiesto, risposta, film=aurora):
    s = {"chiesto": chiesto, "user_message": chiesto, "messages": [{"role": "user", "content": chiesto}], "programmi": {("https://www.verdolinicinemas.test/aurora", 0): {"film": film, "giorno": (30, 12), "titolo": "Verdolini Cinemas Aurora | Lecce", "parole": frozenset(("verdolini", "cinemas", "aurora", "lecce")), "piu_cinema": False}}}
    return F.aggiusta(s, risposta)


INGLESI = "All'Aurora di Lecce questi sono i film in inglese di oggi:\n\n- **Robot in vacanza** – 12:10, 20:30 (7,90 €)\n- **Mare calmo - Parte Tre** – 21:10 (7,90 €)\n\n{} Buona visione."
IN_INGLESE = "che film in inglese danno oggi all'Aurora di Lecce?"
for falsa in ("Il primo è in sala **XL - Infinity Vision**, il secondo in **IMAX**.", "Sono tutti e due in sala XL.", "Robot in vacanza è proiettato in Infinity Vision.", "The second one is shown in IMAX.", "Mare calmo è in 3D.", "Il secondo è in sala Dolby Atmos."):
    r = in_sala(IN_INGLESE, INGLESI.format(falsa))
    ver(r == INGLESI.replace("{} ", ""), f"non e' cosi', e si toglie solo quella frase: «{falsa}»", r)
for vera in ("Sono tutti e due in 2D, coi sottotitoli in italiano.", "In sala XL ci sono solo le proiezioni in italiano.", "Non ci sono proiezioni in IMAX.", "Vuoi vederli in IMAX?", "Il menu XL dei popcorn costa 9 euro.", "Robot in vacanza alle 21:20 è in XL, ma doppiato.", "Buona serata."):
    ver(in_sala(IN_INGLESE, INGLESI.format(vera)) == INGLESI.format(vera), f"questa resta: «{vera}»", in_sala(IN_INGLESE, INGLESI.format(vera)))
ALLE_SALE = "Stasera all'Aurora di Lecce:\n\n- **Robot in vacanza** – 18:40, 22:20, 23:05 (7,90 €), 21:20 ({}, 9,90 €), 20:30 in inglese (7,90 €)\n- **Il faro spento** – 18:30, 21:30 (7,90 €), 20:00 (XL, 8,90 €)\n- **Mare calmo - Parte Tre** – 18:10, 21:40, 21:10 in inglese (7,90 €)\n- **Salsedine!** – 19:20, 22:00 (7,90 €)\n\n{}"
CHE_DANNO = "che film danno stasera all'Aurora di Lecce?"
for sala, coda in (("XL - INFINITY VISION", "Robot in vacanza c'è anche in sala XL."), ("XL", "In sala XL trovi Robot in vacanza e Il faro spento."), ("Infinity Vision", "Buona visione.")):
    ver(in_sala(CHE_DANNO, ALLE_SALE.format(sala, coda)) == ALLE_SALE.format(sala, coda), f"la sala e' quella: non si tocca niente ({sala}; {coda})", in_sala(CHE_DANNO, ALLE_SALE.format(sala, coda)))
r = in_sala(CHE_DANNO, ALLE_SALE.format("IMAX", "Buona visione."))
ver("IMAX" not in r and "XL - INFINITY VISION: 21:20 (9,90 €)" in r and "Buona visione." in r, "«21:20 (IMAX)», ed e' in XL: l'elenco lo riscrive l'app", r)
r = in_sala(CHE_DANNO, ALLE_SALE.format("XL", "Robot in vacanza e Mare calmo sono in sala XL."))
ver(r == ALLE_SALE.format("XL", "").strip(), "di due film uno solo e' in XL: la frase si toglie", r)
senza_formato = {t: [(o, "", p) for o, _c, p in ore] for t, ore in aurora.items()}
ver("IMAX" in in_sala(CHE_DANNO, ALLE_SALE.format("XL", "Il primo è in IMAX."), senza_formato), "la pagina non dice com'e' la proiezione: non si sa, e resta")

# ---- 11 quater. «Open» nel titolo non vuol dire che apre: il primo orario si conta
APERTO = {"Zanzare - Open World": [((18, 0), "2D", "7,90"), ((21, 0), "2D", "7,90")], "Il faro spento": [((21, 30), "2D", "7,90")], "Until Verdolini": [((22, 0), "2D", "7,90")]}
COL_TITOLO_APERTO = "Stasera:\n\n- **Zanzare - Open World** – 18:00 e 21:00, a 7,90 €\n- **Il faro spento** – 21:30, a 7,90 €\n- **Until Verdolini** – 22:00, a 7,90 €"
ver(in_sala(CHE_DANNO, COL_TITOLO_APERTO, APERTO) == COL_TITOLO_APERTO, "un elenco giusto non si riscrive", in_sala(CHE_DANNO, COL_TITOLO_APERTO, APERTO))
ver("21:45" not in in_sala(CHE_DANNO, COL_TITOLO_APERTO.replace("– 21:30", "– 18:00"), APERTO) and "**Il faro spento** – 21:30" in in_sala(CHE_DANNO, COL_TITOLO_APERTO.replace("– 21:30", "– 18:00"), APERTO), "e quello dopo «Until»/«Open» si controlla", in_sala(CHE_DANNO, COL_TITOLO_APERTO.replace("– 21:30", "– 18:00"), APERTO))
ver([v for _n, s in F._segni("Until Verdolini: la biglietteria apre alle 15:30, il film alle 22:00", APERTO) for _p, che, v in s if che == "o"] == [(22, 0)], "«apre alle 15:30» non e' uno spettacolo", F._segni("Until Verdolini: la biglietteria apre alle 15:30, il film alle 22:00", APERTO))

# ---- 12. quello che legge l'AI
def pagina(righe=AURORA, titolo="Verdolini Cinemas | Verdolini Cinemas Aurora | Lecce", url="https://www.verdolinicinemas.test/cinema/verdolini-cinemas-aurora-lecce"):
    return f"Mano 1: «{titolo}» ({url})\nCHE COSA C'E' SCRITTO:\n" + "\n".join(righe)


def letta(chiesto, esito=None, nome="pc_browser_leggi", leggi_tutto=None, **a):
    st = stato(chiesto)
    st["programmi"] = {}
    return asyncio.run(F.con_la_pagina(st, nome, {"mano": 1, **a}, pagina() if esito is None else esito, leggi_tutto)), st


testo, st = letta(STASERA)
ver(F._BLOCCO in testo.split("\n")[1] and all(r in testo for r in ELENCO) and "nella risposta vanno tutti e 4" in testo and "dalle 18:00 in poi" in testo, "il programma e' gia' messo insieme, davanti", testo[:900])
ver("Zia Verdolini e il fantasma" in testo and "\n13:40\n" not in testo and "Da 7,90 €" not in testo and TRAMA in testo, "gli orari sparsi non si vedono piu', il resto della pagina si'", testo[-900:])
ver(len(st["programmi"]) == 1 and next(iter(st["programmi"].values()))["giorno"] == (30, 12), "e l'app se lo ricorda", st["programmi"].keys())
ver((13, 40) in {(int(x.split(":")[0]), int(x.split(":")[1])) for x in F._ORA.findall(F.letto(st))} and 13 * 60 + 40 in orari_letti._letti(st), "anche l'orario che non ha fatto vedere l'ha letto", F.letto(st))
ver("9,90" in " ".join(prezzi_letti._davanti(st)), "e i prezzi")
testo, st = letta("che film danno domani all'Aurora?")
ver("ATTENZIONE: la pagina adesso mostra il 30 dicembre, e l'utente vuole il 31 dicembre" in testo, "la pagina mostra un altro giorno, e glielo dice", testo[:700])
testo, st = letta("che film in inglese danno stasera all'Aurora dopo le 22?")
ver("qui non c'e' niente: dillo" in testo and "**Salsedine!**" in testo, "di quello che ha chiesto non c'e' niente: dice che cosa c'e' invece", testo[:900])
ver(letta("apri il sito", "Fatto.")[0] == "Fatto." and letta(STASERA, "Errore: la pagina non si apre 18:30 21:00.")[0].startswith("Errore") and not letta(STASERA, "Errore: 18:30 21:00.")[1]["programmi"], "quello che non e' una pagina resta com'e'")
RISTORANTE = "Mano 1: «Trattoria Da Verdolini» (https://www.trattoriaverdolini.test/)\nCHE COSA C'E' SCRITTO:\nOrari\nPranzo\n12:00 - 14:30\nCena\n19:30 - 23:00"
ver(letta("a che ora apre la Trattoria Da Verdolini?", RISTORANTE)[0] == RISTORANTE, "la pagina di un ristorante resta com'e'")
chiamate = []


async def tutta(mano):
    chiamate.append(mano)
    return pagina()
BOTTONI = "Browser di Jack, mano 2: «Verdolini Cinemas | Verdolini Cinemas Aurora | Lecce» (https://www.verdolinicinemas.test/cinema/verdolini-cinemas-aurora-lecce). Usa questi numeri:\n1. link: Film\n2. link: 13:30 (costa 9,90 €)\n3. link: 17:20 (costa 9,90 €)"
testo, st = letta(STASERA, BOTTONI, "pc_browser_clicca", tutta, mano=2)
ver(chiamate == [2] and all(r in testo for r in ELENCO) and "3. link: 17:20" in testo, "dall'elenco dei pulsanti: legge la pagina intera da se', e i pulsanti restano", (chiamate, testo[:1200]))
testo, st = letta(STASERA, BOTTONI, "pc_browser_clicca", None)
ver(testo == BOTTONI and not st["programmi"], "se la pagina intera non si legge, resta com'era")
PEZZETTI = "Mano 1: «Verdolini Cinemas | Verdolini Cinemas Aurora | Lecce» (https://www.verdolinicinemas.test/cinema/verdolini-cinemas-aurora-lecce), dove si parla di «:» (21 volte):\nVai ai dettagli\n2D\n12:00\nDa 7,90 €\n18:30\n…\n2D\n16:10\nDa 7,90 €"
chiamate.clear()
testo, st = letta(STASERA, PEZZETTI, "pc_browser_leggi", tutta, cerca=":")
ver(chiamate == [1] and all(r in testo for r in ELENCO), "cercando «:» i titoli non si vedevano: rilegge la pagina intera", testo[:900])
a, st = letta(STASERA)
asyncio.run(F.con_la_pagina(st, "pc_browser_leggi", {"mano": 1}, pagina([*TESTA, *un_film("Mare calmo - Parte Tre", ("2D/ENG/sottotitoli ITA", "7,90", "21:10")), *un_film("Robot in vacanza: L'ultima batteria", ("2D/ENG/sottotitoli ITA", "7,90", "12:10", "20:30"))])))
ver(len(st["programmi"]) == 1 and sum(map(len, next(iter(st["programmi"].values()))["film"].values())) == 21, "la stessa pagina col filtro della lingua non cancella quello che si era visto", [len(p["film"]) for p in st["programmi"].values()])
asyncio.run(F.con_la_pagina(st, "pc_browser_leggi", {"mano": 1}, pagina([*TESTA, *un_film("Il faro spento", ("2D", "7,90", "17:00", "21:20")), *un_film("Mare calmo - Parte Tre", ("2D", "7,90", "18:30"))])))
ver(len(st["programmi"]) == 2, "allo stesso indirizzo un altro cinema e' un altro programma", len(st["programmi"]))
ver(F._il_cinema("Verdolini Cinemas | Verdolini Cinemas Aurora | Lecce") == "Verdolini Cinemas Aurora, Lecce" and F._il_cinema("Cinema Aurora Lecce | Cinema, fast food") == "Cinema Aurora Lecce" and F._il_cinema("Aurora: Programmazione, Orari e Biglietti | CineMap") == "Aurora", "il nome del cinema dal titolo della pagina", (F._il_cinema("Cinema Aurora Lecce | Cinema, fast food"), F._il_cinema("Aurora: Programmazione, Orari e Biglietti | CineMap")))


# ---- 12 bis. dopo il programma ha aperto un'altra pagina, che qui non si sa leggere: quello che dice puo' venire da li' (The Space di Bologna, 28/12/2026)
CITTA = "Mano 1: «Cinema Lecce: programmazione nelle sale» (https://www.verdolinifilm.test/cinema/lecce/)\nCHE COSA C'E' SCRITTO:\nIL FARO SPENTO (Horror, 110 minuti): CINEMA EUROPA 18:30 21:30; CINEMA ODEON 19:00\nSALSEDINE! (Commedia, 97 minuti): CINEMA EUROPA 19:20; CINEMA ODEON 22:00\nMARE CALMO (Avventura, 140 minuti): CINEMA ODEON 18:45 21:45"
UNO_SOLO = "Mano 1: «Cinema Aurora Lecce» (https://www.verdolinifilm.test/cinema/lecce/5568/), dove si parla di «AURORA» (3 volte):\nPROGRAMMAZIONE\nCINEMA AURORA\n19:00\n21:45\nIn provincia di Lecce anche a: Galatina, Maglie, Nardò oppure cerca Il faro spento in tutta la provincia »\n…\nCINEMA AURORA\n18:45\n21:00\noppure cerca Salsedine! in tutta la provincia »"


def due_pagine(chiesto, seconda, risposta, cercato=""):
    st = stato(chiesto); st["programmi"] = {}
    asyncio.run(F.con_la_pagina(st, "pc_browser_leggi", {"mano": 1}, CITTA))
    if seconda:
        asyncio.run(F.con_la_pagina(st, "pc_browser_leggi", {"mano": 1, "cerca": "AURORA"}, seconda))
    if cercato:
        st["messages"] += [{"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "type": "function", "function": {"name": "ricerca_web", "arguments": "{}"}}]}, {"role": "tool", "tool_call_id": "c1", "content": cercato}]
    return F.aggiusta(st, risposta), st


VUOLE_AURORA = "vai su verdolinifilm.test e dimmi che film danno stasera all'Aurora di Lecce"
DELL_AURORA = "Stasera all'Aurora di Lecce:\n\n- **Il faro spento** – 19:00, 21:45\n- **Salsedine!** – 18:45, 21:00"
VUOLE_LECCE = "vai su verdolinifilm.test e dimmi che film danno stasera a Lecce"
r, st = due_pagine(VUOLE_LECCE, "", DELL_AURORA.replace("all'Aurora di", "a"))
ver(len(st["programmi"]) == 1 and "**Il Faro Spento** – Cinema Europa: 18:30, 21:30; Cinema Odeon: 19:00" in r, "letta solo la lista della citta': quegli orari sono di altri film", r)
ver(due_pagine(VUOLE_AURORA, "", DELL_AURORA)[0] == DELL_AURORA, "ha chiesto dell'Aurora, che li' non c'e': la lista degli altri cinema non gli serve", due_pagine(VUOLE_AURORA, "", DELL_AURORA)[0])
r = due_pagine("che film danno stasera all'Odeon di Lecce?", "", "Stasera all'Odeon di Lecce:\n\n- **Il faro spento** – 19:20\n- **Salsedine!** – 22:00\n- **Mare calmo** – 18:45, 21:45")[0]
ver("Cinema Odeon: 19:00" in r and "Europa" not in r and "Cinema Odeon: 18:45, 21:45" in r, "ha detto l'Odeon, che nella lista c'e': solo quello", r)
r, st = due_pagine(VUOLE_LECCE, UNO_SOLO, DELL_AURORA)
ver(r == DELL_AURORA and st["film_non_capito"], "letta anche la pagina dell'Aurora: gli orari vengono da li', e la risposta resta", (r, st.get("film_non_capito")))
r, st = due_pagine(VUOLE_LECCE, UNO_SOLO, DELL_AURORA.replace("all'Aurora di", "a").replace("18:45, 21:00", "18:30, 22:00").replace("19:00, 21:45", "19:20"))
ver("Cinema Europa: 18:30, 21:30" in r, "un orario che non sta nemmeno li' si corregge", r)
CERCATI = "Risultati:\n- Aurora Lecce, film di stasera: Il faro spento 19:00 e 21:45, Salsedine! 18:45 e 21:00 (https://www.auroraverdolini.it/)"
ver(due_pagine(VUOLE_LECCE, "", DELL_AURORA.replace("all'Aurora di", "a"), CERCATI)[0] == DELL_AURORA.replace("all'Aurora di", "a"), "gli orari li ha trovati con una ricerca, vicino al titolo: la risposta resta")
ver("orari_sparsi" in tappe._DELLA_TAPPA and "film_non_capito" in tappe._DELLA_TAPPA, "e a ogni tappa si ricomincia")
r, st = due_pagine(VUOLE_AURORA, "Mano 1: «Cinema Lecce: programmazione nelle sale» (https://www.verdolinifilm.test/cinema/lecce/), dove si parla di «EUROPA» (2 volte):\n…\n18:30\n21:30\n19:20\n22:00", DELL_AURORA)
ver(not st.get("film_non_capito") and not st.get("orari_sparsi"), "un pezzo della stessa pagina non conta: il programma c'e' gia'", (st.get("film_non_capito"), st.get("orari_sparsi")))

# ---- 12 ter. una proiezione sola in tutta la pagina, e le righe che non sono titoli (30/12/2026)
ODEON = "Mano 1: «Cinema Odeon Lecce» (https://www.cinemaodeonverdolini.test/):\nHome\nProgrammazione\n"
for righe, attesi, che in (("Il faro spento\n2D\n21:00\nDa 7,00 €", {"Il faro spento": ["21:00"]}, "un film solo, alle 21"), ("Il faro spento\nDurata\n01:45\nRegia\nCarla Verdolini\n21:00\nMare calmo\nDurata\n02:10\n18:00\n22:00", {"Il faro spento": ["21:00"], "Mare calmo": ["18:00", "22:00"]}, "la durata non e' un'ora, chi l'ha girato non e' un titolo"),
                          ("Il faro spento\nUna commedia sul Natale in famiglia.\n21:00\n22:30\nMare calmo\nIl seguito del film di tre anni fa.\n18:00", {"Il faro spento": ["21:00", "22:30"], "Mare calmo": ["18:00"]}, "una trama di una riga non e' il titolo"),
                          ("Good Night, and Good Luck.\n21:00\n22:30", {"Good Night, and Good Luck.": ["21:00", "22:30"]}, "un titolo che finisce col punto"), ("Info e prenotazioni\n(dalle 17:00)\nIl faro spento\n21:00", {"Il faro spento": ["21:00"]}, "l'ora delle prenotazioni non e' uno spettacolo"),
                          ("Film in programmazione\nThe Menu\n21:00\n22:00", {"The Menu": ["21:00", "22:00"]}, "«Film in programmazione» e' la testa della pagina"), ("Stai guardando la programmazione di mercoledì 30 dicembre\nGiorni successivi\n21:00\n22:00", None, "le scritte dei giorni non sono film")):
    avuti = {k: [F.scritta(o) for o, _c, _p in ore] for k, ore in F.leggi(ODEON + righe).items()}
    ver(avuti == attesi if attesi is not None else not any(x in avuti for x in ("Giorni successivi", "Stai guardando la programmazione di mercoledì 30 dicembre")), f"titoli e ore: {che}", avuti)


def dopo_aver_letto(chiesto, *pagine, nome="pc_browser_leggi"):
    st = stato(chiesto); st["programmi"] = {}
    for p in pagine:
        asyncio.run(F.con_la_pagina(st, nome, {"mano": 1}, p))
    return st


st = dopo_aver_letto("che film danno stasera all'Odeon di Lecce?", ODEON + "Il faro spento\n2D\n21:00\nDa 7,00 €")
ver([p["film"] for p in st["programmi"].values()] == [{"Il faro spento": [((21, 0), "2D", "7,00")]}], "una proiezione sola, col suo prezzo: e' il programma", st["programmi"])
ver("**Il faro spento** – 21:00" in F.aggiusta(st, "Stasera all'Odeon danno **Il faro spento** alle 20:45."), "e l'orario sbagliato si corregge", F.aggiusta(st, "Stasera all'Odeon danno **Il faro spento** alle 20:45."))
st = dopo_aver_letto("che film danno stasera all'Odeon di Lecce?", ODEON + "Info e prenotazioni\n0832 000000 (dalle 17:00)")
ver(not st["programmi"] and st.get("orari_sparsi") and not st.get("film_non_capito"), "un'ora sola, senza dire com'e' ne' quanto costa: non e' un programma", (st["programmi"], st.get("film_non_capito")))
st = dopo_aver_letto("che film danno stasera all'Odeon di Lecce?", ODEON + "Capodanno al cinema\nBrindisi in sala\n23:30")
ver(not st["programmi"], "«Brindisi in sala», e sotto «23:30»: nemmeno", st["programmi"])
# Li vuole in inglese, e la pagina non dice in che lingua sono: di nessun film si puo' dire che lo e', e nemmeno che non ce ne sono (30/12/2026).
MUTA_LINGUA = ODEON + "Il faro spento\n21:00\n22:30\nMare calmo\n18:00\n20:15"
AVVISO = "Attenzione: il sito non dice in che lingua sono queste proiezioni. Prima di andare chiedilo al cinema."
for sue in ("che film danno stasera in inglese all'Odeon di Lecce?", "che film danno stasera in lingua originale all'Odeon di Lecce?", "which movies are on tonight in english at the Odeon in Lecce?"):
    st = dopo_aver_letto(sue, MUTA_LINGUA)
    suo = next(iter(st["programmi"].values()))
    b = F.blocco(suo, F._sue(st), F.cerca_bene.oggi_da_lui())
    ver("la pagina non dice in che lingua sono" in b and "li vuole tutti" not in b, f"«{sue}»: l'AI lo sa", b[:300])
    for r in ("In inglese stasera danno:\n\n- **Il faro spento** – 21:00, 22:30\n- **Mare calmo** – 18:00, 20:15", "Nessun film in inglese stasera.", "Stasera danno **Il faro spento** in inglese, alle 21:00."):
        fine = F.aggiusta(st, r, alla_fine=True)
        ver(fine == r + "\n\n" + AVVISO, f"«{r[:40]}»: lo dice l'app", fine)
        ver(F.aggiusta(st, r) == r, "e solo alla fine", F.aggiusta(st, r))
    for r in ("Il sito non dice quali film sono in inglese.", "Stasera all'Odeon:\n\n- **Il faro spento**: 21:00, 22:30\n\nIl sito non specifica la lingua.", "The website doesn't say which language they are in.", "Quale film ti interessa?"):
        ver(F.aggiusta(st, r, alla_fine=True) == r, f"«{r[-40:]}»: l'ha gia' detto, o non ne parla", F.aggiusta(st, r, alla_fine=True))
altrove = {**dopo_aver_letto("che film danno stasera in inglese all'Odeon di Lecce?", MUTA_LINGUA), "letti_pc": ["Mano 1: «Film in lingua originale | Cinema Odeon» (https://www.cinemaodeonverdolini.test/vo):\nIl faro spento\n21:00"]}
r = "In inglese stasera danno:\n\n- **Il faro spento** – 21:00, 22:30"
ver(F.aggiusta(altrove, r, alla_fine=True) == r, "la lingua l'ha letta in un'altra pagina: niente avviso", F.aggiusta(altrove, r, alla_fine=True))
ver(F.aggiusta(dopo_aver_letto("che film danno stasera all'Odeon di Lecce?", MUTA_LINGUA), "Stasera danno:\n\n- **Il faro spento** – 21:00, 22:30\n- **Mare calmo** – 18:00, 20:15", alla_fine=True).count("Attenzione") == 0, "non ha chiesto la lingua: niente avviso")
from app import note_tradotte
ver(note_tradotte.nella_sua("Tonight in English they are showing **Il faro spento** at 21:00.\n\n" + AVVISO, "which movies are on tonight in english at the Odeon in Lecce?").endswith("Ask the cinema before you go."), "l'avviso segue la lingua della risposta", note_tradotte.nella_sua("Tonight in English they are showing **Il faro spento** at 21:00.\n\n" + AVVISO, "which movies are on tonight in english at the Odeon in Lecce?"))

st = dopo_aver_letto("che film danno stasera in provincia di Lecce?", "LETTE 3 PAGINE, una per una. Di ognuna c'e' qui sotto quello che cambia dalle altre: usa questo, non riaprirle.\n=== Cinema (https://www.verdolinifilm.test/cinema/lecce/provincia/#)\nFiltra per: Lingua originale\n16:30\n18:30\nCritica 1.75\n17:00\n19:15\nMaglie\n21:20", nome="pc_ognuno")
ver(not st["programmi"], "il riassunto di piu' pagine, messo insieme dall'app, non e' la pagina di un cinema", st["programmi"])
st = dopo_aver_letto("che film danno stasera all'Odeon di Lecce?", ODEON + "Un film di altrove\nGiorni di festa\n2D\n21:00\nDa 6,00 €\n22:30\nDa 6,00 €")
ver(F.aggiusta(st, "Danno Un film di altrove alle 21:00 e alle 22:30.") == "Danno Un film di altrove alle 21:00 e alle 22:30.", "le stesse ore sotto a un altro nome: il titolo l'ha letto male l'app, e la risposta resta", F.aggiusta(st, "Danno Un film di altrove alle 21:00 e alle 22:30."))

# Due cinema letti, e quello di mezzo l'app non lo sa mettere insieme: riscrivendo l'elenco si perderebbe, e allora non si tocca (30/12/2026).
AURORA_STRANA = "Mano 1: «Cinema Aurora Lecce» (https://www.cinemaauroraverdolini.test/):\nHome\nSpettacoli di oggi alle 19:10 e alle 21:40 (Robot in vacanza), alle 18:20 e alle 22:50 (Salsedine). Ingresso libero dalle 18:00"
st = dopo_aver_letto("che film danno stasera a Lecce?", AURORA_STRANA, ODEON + "Il faro spento\n21:00\n22:30\nMare calmo\n18:00\n20:15")
ver(len(st["programmi"]) == 1 and len(st.get("orari_sparsi") or ()) == 1, "di due cinema l'app ne sa mettere insieme uno", (list(st["programmi"]), st.get("orari_sparsi")))
DUE = "Stasera a Lecce:\n\n**Cinema Odeon**\n- **Il faro spento** – 20:15\n\n**Cinema Aurora**\n- **Robot in vacanza** – 19:10, 21:40\n\n**Cinema Odeon, sala 2**\n- **Mare calmo** – 18:00"
ver(F.aggiusta(st, DUE, alla_fine=True) == DUE, "l'elenco con in mezzo l'altro cinema resta", F.aggiusta(st, DUE, alla_fine=True))
SOLO_LUI = "Stasera a Lecce:\n\n**Cinema Odeon**\n- **Il faro spento** – 20:15\n- **Mare calmo** – 18:00\n\n**Cinema Aurora**\n- **Robot in vacanza** – 19:10, 21:40"
fine = F.aggiusta(st, SOLO_LUI, alla_fine=True)
ver("**Il faro spento** – 21:00, 22:30" in fine and "**Robot in vacanza** – 19:10, 21:40" in fine, "con l'altro cinema dopo, si corregge solo il suo pezzo", fine)

# ---- 13. una richiesta intera, in Jack Code
class Cinema(Sito):
    CASA, TIT = "https://www.verdolinicinemas.test", "Verdolini Cinemas"
    QUALE = "/cinema/verdolini-cinemas-aurora-lecce"

    def pagine(self):
        return {"/": (self.TIT, [("Verdolini Cinemas Aurora | Lecce", self.QUALE, ""), ("Film", "/film", "")], ["Scegli il tuo cinema"]),
                self.QUALE: ("Verdolini Cinemas | Verdolini Cinemas Aurora | Lecce", [("13:30 (costa 9,90 €)", "/b1", ""), ("17:20 (costa 9,90 €)", "/b2", ""), ("Vai al film", "/f1", "")], AURORA[:40])}

    def fai(self, azione, a):
        if azione == "browser_leggi" and self.dove == self.QUALE:
            FATTI.append((azione, self.dove))
            return pagina(url=self.CASA + self.QUALE)
        return super().fai(azione, a)


APRE = [("pc_browser_apri", {"url": "https://www.verdolinicinemas.test/", "mano": 1})]
ENTRA = [("pc_browser_clicca", {"numero": 1, "nome": "Verdolini Cinemas Aurora | Lecce", "mano": 1})]
STORTA = "Ecco i film di stasera all'Aurora di Lecce:\n\n**Il faro spento**\n- 21:20 → 9,90 €\n\n**Robot in vacanza**\n- 18:40 → 7,90 €"
r, volte = jack(Cinema(), "guidami a vedere che film danno stasera all'Aurora di Lecce su verdolinicinemas.test", APRE, ENTRA, STORTA)
ver(not volte and all(x in r["reply"] for x in ELENCO) and "21:20 → 9,90" not in r["reply"] and "Aurora" in r["reply"].split("\n")[0] and r["reply"].count("Aurora") == 1, "un cinema solo, aperto dall'app: la risposta la scrive lei, e all'AI non si chiede niente", (len(volte), r["reply"]))
for chiede in ("guidami su verdolinicinemas.test: quale film mi consigli stasera all'Aurora di Lecce?", "guidami su verdolinicinemas.test: che film per bambini danno stasera all'Aurora di Lecce?"):
    r, volte = jack(Cinema(), chiede, APRE, ENTRA, "Ti consiglio **Il faro spento**, alle 18:30.")
    ver(volte, f"un consiglio, o una condizione che non si capisce, resta all'AI: «{chiede[36:70]}»", r["reply"])
DA_SOLA, F.gia_pronta = F.gia_pronta, lambda _stato: ""   # e quando lo scrive l'AI, e sbaglia
r, volte = jack(Cinema(), "guidami a vedere che film danno stasera all'Aurora di Lecce su verdolinicinemas.test", APRE, ENTRA, STORTA)
F.gia_pronta = DA_SOLA
ver(all(x in r["reply"] for x in ELENCO) and "21:20 → 9,90" not in r["reply"], "Jack Code: la risposta esce giusta e completa", r["reply"])
ver(any(F._BLOCCO in t for t in visti(volte)), "e l'AI aveva davanti il programma gia' messo insieme", visti(volte)[-1][:600])
ver(sum(1 for v in volte if any("(Controllo automatico" in str(m.get("content")) for m in v)) == 0, "senza rimandare indietro l'AI", [str(m.get("content"))[:300] for m in volte[-1] if "(Controllo automatico" in str(m.get("content"))])
r, volte = jack(Cinema(), "a che ora fanno Il faro spento stasera all'Aurora di Lecce su verdolinicinemas.test?", APRE, ENTRA, "Stasera all'Aurora **Il faro spento** c'è alle 18:30, alle 20:00 e alle 21:30.")
ver("18:30" in r["reply"] and "21:30" in r["reply"] and "Salsedine" not in r["reply"], "una risposta giusta arriva com'era", r["reply"])


# ---- 14. in una chat senza PC, con la pagina letta dal server
async def dal_server(url, massimo=webpage.MAX_CHARS):
    LETTE.append((url, massimo))
    return "\n".join(AURORA)
LETTE = []
vera, webpage.leggi_pagina = webpage.leggi_pagina, dal_server
r, volte = in_chat((), "che film danno stasera all'Aurora di Lecce? guarda su https://www.verdolinicinemas.test/cinema/verdolini-cinemas-aurora-lecce", [("leggi_pagina_web", {"url": "https://www.verdolinicinemas.test/cinema/verdolini-cinemas-aurora-lecce"})], poi=STORTA)
webpage.leggi_pagina = vera
ver(all(x in r["reply"] for x in ELENCO), "in chat: la risposta esce giusta e completa", r["reply"])
ver(LETTE and LETTE[0][1] == F.QUANTO, "e la pagina di un cinema si legge tutta, non solo l'inizio", LETTE)
ver(F.quanto(stato("quanto è alto il Monte Bianco?")) == {}, "le altre pagine come prima")


# ---- 15. tre cinema, aperti e letti uno dopo l'altro (pc_ognuno)
def programma_di(*film):
    return [*TESTA, *(r for titolo, *formati in film for r in un_film(titolo, *formati))]


class TreCinema(Cinema):
    QUALI = {"/cinema/aurora-lecce": ("Aurora", programma_di(("Il faro spento", ("2D", "7,90", "12:00", "18:30", "21:30")), ("Salsedine!", ("2D", "7,90", "19:20", "22:00")))),
             "/cinema/odeon-lecce": ("Odeon", programma_di(("Il faro spento", ("2D", "7,90", "17:00", "21:20")), ("Salsedine!", ("2D", "7,90", "19:20", "22:00")))),
             "/cinema/porto-lecce": ("Porto", programma_di(("Mare calmo - Parte Tre", ("2D", "8,50", "20:15")), ("Salsedine!", ("2D", "7,90", "19:20", "22:00"))))}

    def pagine(self):
        return {"/": (self.TIT, [(f"Verdolini Cinemas {n} | Lecce", d, "") for d, (n, _r) in self.QUALI.items()], ["Scegli il tuo cinema"]),
                **{d: (f"Verdolini Cinemas | Verdolini Cinemas {n} | Lecce", [("Vai al film", "/f1", "")], righe[:40]) for d, (n, righe) in self.QUALI.items()}}

    def fai(self, azione, a):
        if azione == "browser_leggi" and self.dove in self.QUALI:
            n, righe = self.QUALI[self.dove]
            return pagina(righe, f"Verdolini Cinemas | Verdolini Cinemas {n} | Lecce", self.CASA + self.dove)
        return Sito.fai(self, azione, a)


DI_TUTTI = "\n".join(["Ecco i film di stasera nei tre cinema:", "", "**Aurora**", "- Il faro spento: 18:30, 21:20", "- Salsedine!: 19:20, 22:00", "", "**Odeon**", "- Il faro spento: 21:20", "- Salsedine!: 19:20, 22:00", "", "**Porto**", "- Mare calmo - Parte Tre: 20:15", "- Salsedine!: 19:20, 22:00"])
IN_TUTTI = "guidami a vedere quali film danno stasera in tutti i cinema Verdolini di Lecce, su verdolinicinemas.test"
r, volte = jack(TreCinema(), IN_TUTTI, APRE, [("pc_ognuno", {"dove": "browser", "mano": 1, "fai": "leggi"})], DI_TUTTI)
ver(not volte and [x for x in r["reply"].split("\n") if x.startswith(("**", "- "))] == ["**Verdolini Cinemas Aurora, Lecce**", "- **Il faro spento** – 18:30, 21:30 (7,90 €)", "- **Salsedine!** – 19:20, 22:00 (7,90 €)", "**Verdolini Cinemas Odeon, Lecce**", "- **Il faro spento** – 21:20 (7,90 €)",
                                                                                         "- **Salsedine!** – 19:20, 22:00 (7,90 €)", "**Verdolini Cinemas Porto, Lecce**", "- **Mare calmo - Parte Tre** – 20:15 (8,50 €)", "- **Salsedine!** – 19:20, 22:00 (7,90 €)"], "tre cinema letti tutti dall'app: l'elenco lo scrive lei, senza un'altra domanda all'AI", (len(volte), r["reply"]))
DA_SOLA, F.gia_pronta = F.gia_pronta, lambda _stato: ""   # e quando lo scrive l'AI, e sbaglia
r, volte = jack(TreCinema(), IN_TUTTI, APRE, [("pc_ognuno", {"dove": "browser", "mano": 1, "fai": "leggi"})], DI_TUTTI)
F.gia_pronta = DA_SOLA
letti = next((t for t in visti(volte) if "LETTE 3 PAGINE" in t), "")
ver(letti.count("**Il faro spento** – ") == 2 and letti.count("**Salsedine!** – 19:20, 22:00 (7,90 €)") == 3 and "**Mare calmo - Parte Tre** – 20:15 (8,50 €)" in letti, "tre cinema: di ognuno i suoi film coi suoi orari, anche quelli uguali in tutti", letti[:3000])
ver("21:20" not in r["reply"].partition("Odeon")[0] and "- **Il faro spento** – 18:30, 21:30 (7,90 €)" in r["reply"] and "- **Il faro spento** – 21:20 (7,90 €)" in r["reply"] and r["reply"].count("Salsedine!") == 3, "e l'orario di un altro cinema torna al suo posto", r["reply"])

# ---- 16. una richiesta di piu' lavori: la correzione vale nella tappa del cinema, e le altre non la vedono
class ColFile(Cinema):
    SCRITTI = []

    def file(self, a):
        self.SCRITTI.append(a)
        return {"ok": True, "testo": f"Fatto: scritto {a.get('file') or a.get('nome')}"}


A_TAPPE = "vai su verdolinicinemas.test e dimmi che film danno stasera all'Aurora di Lecce, poi crea sul desktop il file spesa.txt con scritto latte e pane, poi crea sul desktop il file auguri.txt con scritto buon anno"
ver(len(tappe.dividi(A_TAPPE)) == 3, "la richiesta va a tappe", tappe.dividi(A_TAPPE))
r, volte = jack(ColFile(), A_TAPPE, APRE, ENTRA, STORTA, [("pc_file_cambia", {"azione": "scrivi", "file": "spesa.txt", "testo": "latte e pane"})], "Ho scritto spesa.txt sul desktop.", [("pc_file_cambia", {"azione": "scrivi", "file": "auguri.txt", "testo": "buon anno"})], "Ho scritto auguri.txt sul desktop.")
ver(all(x in r["reply"] for x in ELENCO) and "21:20 → 9,90" not in r["reply"] and "spesa.txt" in r["reply"] and "auguri.txt" in r["reply"], "a tappe: i film giusti, e gli altri due lavori", r["reply"])

# ---- 17. un film che sembra un pulsante, un formato o una data e' un film: ha i suoi orari, e quelli di prima non se li prende (il revisore, 30/12/2026)
STRANI = ["Nessuno ci può giudicare", "Vedi Napoli e poi muori", "Book Club - Il capitolo finale", "Info", "See How They Run", "Guarda chi si rivede", "Scopri di più su di me", "Prenota il tuo sogno", "Orari di un amore", "Quel treno per Yuma (3:10 to Yuma)",
          "Tickets", "300", "1917", "Domani", "Lunedì", "It", "X", "Up", "Ore 15:17 - Attacco al treno", "Tutti i film che non ti ho detto", "Biglietti, prego", "8 ½"]


def alla_uci(titolo):
    return [*TESTA, *un_film("Il faro spento", ("2D", "7,90", "18:30", "21:30")), *un_film(titolo, ("2D", "7,90", "19:20", "22:10"), trama=TRAMA.replace("sette", "otto")), *un_film("Salsedine!", ("2D", "7,90", "20:15"), trama=TRAMA.replace("sette", "nove"))]


def alla_cinemap(titolo):
    scheda = lambda t, voto, *ore: [t, voto, "IMDb", "48%", "2h 5min", "Fantascienza", "Azione", *(x for o in ore for x in (o, "IT"))]  # noqa: E731
    return ["PROGRAMMAZIONE", "mercoledì 30 dicembre", *scheda("Il faro spento", "6.9", "18:30", "21:30"), *scheda(titolo, "7.1", "19:20", "22:10"), *scheda("Salsedine!", "5.8", "20:15")]


def alla_cinelandia(titolo):
    return ["FILM IN SALA", *(r for t, ore in (("Il faro spento", "18.30 – 21.30"), (titolo, "19.20 – 22.10"), ("Salsedine!", "20.15")) for r in ("COMMEDIA | 105'", t, "PRENOTA", "MARTEDI’ 29", "15.00", "MERCOLEDI’ 30", ore, "GIOVEDI’ 31", "/"))]


for che, fatta in (("ucicinemas.it", alla_uci), ("cinemap.it", alla_cinemap), ("cinelandia.it", alla_cinelandia)):
    male = {t: letto for t in STRANI if (letto := {k: [H(o) for o, *_x in ore] for k, ore in F.leggi("\n".join(fatta(t)), mercoledi).items()}) != {"Il faro spento": ["18:30", "21:30"], t: ["19:20", "22:10"], "Salsedine!": ["20:15"]}}
    ver(not male, f"come {che}: {len(STRANI)} titoli che sembrano un'altra cosa, ognuno coi suoi orari", male)
ELENCO_STRANO = "Stasera all'Aurora di Lecce (30 dicembre, versione IT):\n\n- **Il faro spento** – 18:30, 21:30 (IT)\n- **{}** – 19:20, 22:10 (IT)\n- **Salsedine!** – 20:15 (IT)\n\nPosti: 300. Info al botteghino, e domani si ricomincia lunedì compreso."
for t in STRANI:
    a, st = letta(STASERA, pagina(alla_uci(t)))
    giusta, storta = ELENCO_STRANO.format(t), ELENCO_STRANO.format(t).replace("22:10", "21:30")
    ver(F.aggiusta(st, giusta) == giusta, f"un elenco giusto con «{t}» non si tocca", F.aggiusta(st, giusta))
    ver(f"- **{t}** – 19:20, 22:10 (7,90 €)" in F.aggiusta(st, storta), f"e uno sbagliato si corregge: «{t}»", F.aggiusta(st, storta))
ver(F._nominati("che film danno stasera su cinema-300.it", {"300": []}, nella_richiesta=True) == set() and F._nominati("a che ora fanno 300 stasera?", {"300": []}, nella_richiesta=True) == {"300"}, "in un indirizzo non c'e' il film «300»")
# il titolo che l'app legge male: le sue ore finiscono sotto a quello di prima, e l'elenco dell'AI non si tocca
LETTO_MALE = {**uno, "film": {"Il faro spento": [((18, 30), "2D", "7,90"), ((19, 20), "2D", "7,90"), ((21, 30), "2D", "7,90"), ((22, 10), "2D", "7,90")], "Salsedine!": [((20, 15), "2D", "7,90")]}}
DUE_FILM = "Stasera:\n\n- **Il faro spento** – 18:30, 21:30\n- **Acquista un sogno** – 19:20, 22:10\n- **Salsedine!** – 20:15"
A_RIGHE = "Stasera:\n\n**Il faro spento**\n- 18:30\n- 21:30\n\n**Acquista un sogno**\n- 19:20\n- 22:10\n\n**Salsedine!**\n- 20:15"
for che, detta in (("in una riga", DUE_FILM), ("con le ore sotto", A_RIGHE)):
    ver(F.aggiusta(stato(STASERA, {**LETTO_MALE, "righe": {"acquista un sogno": True}}), detta) == detta, f"nella pagina quel nome sta sopra a degli orari: non si tocca ({che})", F.aggiusta(stato(STASERA, {**LETTO_MALE, "righe": {"acquista un sogno": True}}), detta))
    ver("Acquista un sogno" not in F.aggiusta(stato(STASERA, {**LETTO_MALE, "righe": {"acquista un sogno": False}}), detta), f"se sta fra quelli che usciranno, no ({che})", F.aggiusta(stato(STASERA, {**LETTO_MALE, "righe": {"acquista un sogno": False}}), detta))

# ---- 18. un film che non sta scritto da nessuna parte, in fondo a un elenco giusto
IN_PIU = GIUSTA.replace("\n\nVuoi che", "\n{}\n\nVuoi che")
for che, riga in {"un film inventato": "- **Il ritorno di Verdolini** – 20:45, 22:45 (7,90 €)", "con le ore sotto": "- **Il ritorno di Verdolini**\n  - 20:45\n  - 22:45", "due inventati": "- **Il ritorno di Verdolini** – 20:45\n- **La grande nevicata** – 22:45",
                  "senza grassetto": "- Il ritorno di Verdolini: 20:45 e 22:45", "«Ritorno…» e' un film": "- **Ritorno a Verdolino** – 20:45"}.items():
    messa = F.aggiusta(stato(STASERA), IN_PIU.format(riga))
    ver(messa.split("\n") == ["Ecco i film di stasera all'Aurora:", "", *ELENCO, "", "Vuoi che ti apra la pagina per prenotare?"], f"{che}: se ne va, e gli altri restano", messa)
for che, (riga, altro) in {
        "la cena": ("- **Cena da Verdolini** – 19:45", {}), "il ritrovo": ("- **Ritrovo davanti alla cassa** – 17:45", {}), "l'ultimo autobus": ("- **Ultimo autobus** – 23:45", {}), "un film di domani": ("- **La grande nevicata** (domani) – 20:45", {}),
        "un film senza orari": ("- **La grande nevicata**: dal 2 gennaio", {}), "l'ha detto l'utente": ("- **La grande nevicata** – 20:45", {"detti_prima": [("user", "e La grande nevicata?")]}),
        "l'ha letto in un'altra pagina": ("- **La grande nevicata** – 20:45", {"letti_pc": ["La grande nevicata, da giovedì"]}), "l'ora l'ha letta": ("- **La grande nevicata** – 20:45", {"letti_pc": ["Ultimo ingresso 20:45"]}),
        "l'ultima pagina qui non si sa leggere": ("- **La grande nevicata** – 20:45", {"film_non_capito": True})}.items():
    st = {**stato(STASERA), **altro}
    ver(F.aggiusta(st, IN_PIU.format(riga)) == IN_PIU.format(riga), f"non si tocca: {che}", F.aggiusta(st, IN_PIU.format(riga)))

messa = F.aggiusta(stato(STASERA, letti_pc=["Apertura della cassa 8:45, visite 10:45"]), IN_PIU.format("- **Il ritorno di Verdolini** – 20:45, 22:45 (7,90 €)"))
ver("Verdolini" not in messa, "«10:45» di mattina non e' «22:45»", messa)
for scritto in ("Il primo comincia alle 20.45", "Ultimo ingresso 8:45 pm", "À 20h45"):
    ver("La grande nevicata" in F.aggiusta(stato(STASERA, letti_pc=[scritto]), IN_PIU.format("- **La grande nevicata** – 20:45")), f"l'ora sta scritta, comunque sia scritta: «{scritto}»")

# ---- 19. «Vale anche per altre sale UCI di Milano.», e ne aveva letta una
for falsa in ("Vale anche per altre sale UCI di Milano.", "Gli stessi orari valgono anche per gli altri cinema Verdolini di Lecce.", "La programmazione è identica in tutti i cinema della catena.", "Anche negli altri cinema UCI trovi gli stessi film.", "The same showtimes apply to all other UCI cinemas in Milan.",
              "Die gleichen Zeiten gelten auch für die anderen Kinos.", "Les mêmes horaires sont valables dans les autres cinémas."):
    ver(F.aggiusta(stato(STASERA), GIUSTA.replace("Vuoi", f"{falsa} Vuoi")) == GIUSTA and F.aggiusta(stato(STASERA), GIUSTA.replace("Vuoi", f"{falsa}\n\nVuoi")) == GIUSTA, f"non l'ha letto: «{falsa}»", F.aggiusta(stato(STASERA), GIUSTA.replace("Vuoi", f"{falsa} Vuoi")))
for vera in ("Vuoi che guardi se gli stessi film ci sono negli altri cinema?", "La tessera vale anche negli altri cinema della catena.", "Gli orari non sono gli stessi negli altri cinema.", "Per gli altri cinema guarda il sito.", "Lo stesso regista ha girato tutti e tre.", "Il biglietto è valido in tutte le sale."):
    ver(F.aggiusta(stato(STASERA), GIUSTA.replace("Vuoi", f"{vera} Vuoi")) == GIUSTA.replace("Vuoi", f"{vera} Vuoi"), f"questa resta: «{vera}»", F.aggiusta(stato(STASERA), GIUSTA.replace("Vuoi", f"{vera} Vuoi")))
UGUALI = GIUSTA.replace("Vuoi", "Vale anche per gli altri cinema della catena. Vuoi")
ver(F.aggiusta({**stato(STASERA), "letti_pc": ["Programmazione valida in tutti i cinema della catena"]}, UGUALI) == UGUALI, "se lo dice la pagina, resta")

# ---- 20. per cinema, nella pagina di tutta la citta': «Cinema Lumiere» e «Lumiere - Sala Cervi», «Cinema Roma» (la Bologna vera di MYmovies: sette ore giuste prese per quelle di un altro cinema)
DI_LECCE = "Mano 1: «Cinema Lecce: programmazione nelle sale» (https://www.verdolinifilm.test/cinema/lecce/)\nCHE COSA C'E' SCRITTO:\nIL FARO SPENTO (Horror, 110 minuti): CINEMA EUROPA 18:30 21:30; CINEMA LUMIERE 18:45 21:45; LUMIERE - SALA CERVI 19:00\nSALSEDINE! (Commedia, 97 minuti): CINEMA EUROPA 19:20; CINEMA ROMA 18:15 21:15\nMARE CALMO (Avventura, 140 minuti): CINEMA LUMIERE 20:00; LUMIERE - SALA CERVI 22:00"
PER_CINEMA = "Stasera:\n\n**Cinema Europa**\n- Il faro spento: 18:30, 21:30\n- Salsedine!: 19:20\n\n**{}**\n- Il faro spento: 18:45, 21:45\n- Mare calmo: 20:00\n\n**Lumiere - Sala Cervi**\n- Il faro spento: 19:00\n- Mare calmo: 22:00\n\n**{}**\n- Salsedine!: 18:15, 21:15"
for lumiere, roma in (("Cinema Lumiere", "Cinema Roma"), ("Lumiere", "Roma"), ("Al Lumiere", "Al Cinema Roma")):
    a, st = letta("che film danno stasera a Lecce?", DI_LECCE)
    ver(F.aggiusta(st, PER_CINEMA.format(lumiere, roma)) == PER_CINEMA.format(lumiere, roma), f"un elenco giusto per cinema non si tocca ({lumiere}, {roma})", F.aggiusta(st, PER_CINEMA.format(lumiere, roma)))
a, st = letta("che film danno stasera a Lecce?", DI_LECCE)
ver([x[:2] for x in F.sbagliate(PER_CINEMA.format("Cinema Lumiere", "Cinema Roma").replace("18:15, 21:15", "19:20"), list(st["programmi"].values()), "che film danno stasera a lecce?")] == [("Salsedine!", (19, 20))], "e l'ora dell'Europa messa al Roma si vede", F.sbagliate(PER_CINEMA.format("Cinema Lumiere", "Cinema Roma").replace("18:15, 21:15", "19:20"), list(st["programmi"].values()), "che film danno stasera a lecce?"))

# ---- 21. «solo quelli dopo le 21»: la condizione e' l'ora, e l'app la capisce (UCI, Roma: due cinema letti su quattro mancavano dalla risposta, 30/12/2026). Una condizione vera no.
UNO = {"film": {"Il faro spento": [((21, 20), "", "8,90")], "Salsedine!": [((21, 50), "", "6,90")]}, "parole": frozenset("verdolini cinemas roma est".split()), "titolo": "Verdolini Cinemas Roma Est | Roma", "piu_cinema": False, "giorno": (30, 12)}
for q in ("che film danno stasera a Roma su verdolinicinemas.test? solo quelli dopo le 21", "che film danno stasera a Roma? solo dopo le 21", "che film ci sono stasera a Roma, quelli dalle 21 in poi", "dimmi i film di stasera a Roma con gli orari, soltanto dalle 21 in poi",
          "che film danno stasera a Roma? quelli che cominciano dopo le 21", "che film danno a Roma? solamente quelli di stasera", "che film danno stasera a Roma? tutti quelli dopo le 21"):
    ver(F._li_vuole(q, UNO) == "tutti", f"li vuole tutti: «{q}»", F._che_altro(q, UNO))
for q in ("che film danno stasera a Roma? solo quelli belli", "che film danno stasera a Roma? solo quelli per bambini dopo le 21", "che film danno stasera a Roma? solo quelli in 3D", "che film danno dopo le 21 a Roma? solo i titoli", "che film danno stasera a Roma? solo quelli gratis", "che film danno stasera a Roma? dimmene solo uno"):
    ver(not F._li_vuole(q, UNO), f"c'e' una condizione che qui non si capisce: «{q}»", F._li_vuole(q, UNO))
for titolo, nome in (("UCI Cinemas | UCI Luxe Maximo | Roma", "UCI Luxe Maximo, Roma"), ("UCI Cinemas | UCI Cinemas Bicocca | Milano", "UCI Cinemas Bicocca, Milano"), ("UCI Cinemas | UCI Cinemas Roma Est | Roma", "UCI Cinemas Roma Est"), ("Cinema Cinelandia Como | Cinema, fast food", "Cinema Cinelandia Como"), ("Cinema Aurora | Lecce", "Cinema Aurora, Lecce")):
    ver(F._il_cinema(titolo) == nome, f"il cinema si chiama «{nome}»", F._il_cinema(titolo))

# ---- 22. la pagina di un cinema su comingsoon.it: l'ora e il prezzo stanno insieme, una riga per sala (fatta come quella vera; cinema e film sono inventati). Qui Jack non metteva insieme niente, e l'AI doveva farlo da sola (31/12/2026)
def su_comingsoon(*film, titolo="Cinema Verdolini Aurora Lecce film in programmazione orari sale"):
    righe = ["Film", "Serie TV", "Trova cinema", "Home | Cinema | Trova Cinema | Lecce | Verdolini Aurora Lecce", "Cinema Verdolini Aurora Lecce", "Via del Faro - Lecce, LE", "4.4 16 voti", "Film in programmazione Cinema Verdolini Aurora Lecce:", "scopri gli orari e acquista il biglietto"]
    for t, originale, sale in film:
        righe += [t, f"( {originale} )", "Genere: Commedia", "Durata: 97 Minuti", "Uscita al cinema: 25/12/2026", "Cast: Bianca Verdolini, Fulvio Aurora", "Scheda Film", "Trailer", "Orari e prezzi", *[r for s in sale for r in s], "Acquista biglietto e vedi tutte le date", "Trova in altri cinema a Lecce"]
    return f"Mano 1: «{titolo}» (https://www.comingsoon.it/cinema/lecce/verdolini-aurora-lecce/171/)\n" + "\n".join([*righe, "Il primo spettacolo disponibile inizia alle 11.00 e l'ultimo spettacolo viene proiettato alle 22.50.", "Nel cinema sono presenti 9 sale."])


DUE_FILM = (("Il faro spento", "The Dead Lighthouse", (("Sala 1 | Posti 598", "11.35 / 10,90€ - 18.20 / 10,90€ - 21.45 / 10,90€"), ("Sala 6", "22.30 / 10,90€"))), ("SALSEDINE!", "Salsedine!", (("Sala 2 | Posti 223", "11.00 / 8,50€ - 20.00 / 8,50€"),)), ("Nonna al volante", "Nonna al volante", ()))
film = F.leggi(su_comingsoon(*DUE_FILM))
ver(film == {"Il faro spento": [((11, 35), "", "10,90"), ((18, 20), "", "10,90"), ((21, 45), "", "10,90"), ((22, 30), "", "10,90")], "Salsedine!": [((11, 0), "", "8,50"), ((20, 0), "", "8,50")], "Nonna al volante": []}, "comingsoon: ogni film coi suoi orari e il prezzo", film)
ver(F.leggi(su_comingsoon(("Il faro spento", "Il faro spento", (("Sala 1", "18.20 - 21.45"),)))) == {"Il faro spento": [((18, 20), "", ""), ((21, 45), "", "")]}, "anche senza il prezzo", F.leggi(su_comingsoon(("Il faro spento", "Il faro spento", (("Sala 1", "18.20 - 21.45"),)))))
a, st = letta(STASERA, su_comingsoon(*DUE_FILM))
programmi = list(st["programmi"].values())
ver(len(programmi) == 1 and programmi[0]["titolo"] == "Verdolini Aurora Lecce" and F._il_cinema(programmi[0]["titolo"]) == "Verdolini Aurora Lecce" and programmi[0]["giorno"], "il cinema si chiama col suo nome, e il programma e' di oggi", programmi)
ver("- **Il faro spento** – 18:20, 21:45, 22:30 (10,90 €)\n- **Salsedine!** – 20:00 (8,50 €)" in a and "18.20 / 10,90€" not in a, "all'AI arriva gia' messo insieme", a[:700])
STORTA = "Stasera all'Aurora:\n\n- **Il faro spento** – 20:00 (10,90 €)\n- **Salsedine!** – 18:20, 21:45 (8,50 €)"
ver("- **Il faro spento** – 18:20, 21:45, 22:30 (10,90 €)\n- **Salsedine!** – 20:00 (8,50 €)" in F.aggiusta(st, STORTA), "e se l'AI li scambia li rimette a posto l'app", F.aggiusta(st, STORTA))
ver(not F.leggi("Mano 1: «Il blog» (https://www.verdolini.test/)\nIl faro spento\n( The Dead Lighthouse )\nBello, ma lungo.\nOrari e prezzi\nda definire\n18.20 / 10,90€"), "senza la scheda sotto al titolo non si indovina")
esci()
