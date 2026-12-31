"""I film che ci sono adesso, quando la citta' non l'ha detta: l'elenco lo scrive l'app, dalle pagine che ha appena letto, e poi chiede la citta' (app/primi_film.py, 31/12/2026).

Con un'AI piccola, sulla richiesta vera, una volta su due: gli stessi trenta titoli due volte di fila, le prevendite dette per stasera, «la risposta completa e' gia' stata fornita». Le due pagine qui sotto sono fatte
come quelle vere di due catene; cinema e film sono inventati."""
import pathlib

from chat_guida import Prova, esci, ver  # vuota le chiavi: va per primo

from app import guida_chat as C, in_che_citta as I, primi_film as F
from richiesta_intera import Sito, jack, oggi_e
from sito_guida import link, puls

oggi_e(2026, 12, 30, 21)
CASA = "https://www.verdolinicinemas.it"
CHIESTO = "guidami a vedere che film danno stasera su verdolinicinemas.it"


def carte(*film, come="ISENSE, XL, 2D"):
    return [r for t in film for r in (t, "in", come)]


# ---- 1. una pagina con sotto a ogni film come si proietta: titoli in tre gruppi, e le prevendite a parte
TUTTI = ["Il mare di Bianca", "Verdolini contro tutti", "La notte dei lampioni", "Salsedine!", "Nonna al volante - Parte Tre", "‘O faro - Il miracolo C.A."]
CATENA = ["TUTTI I FILM", "Cerca il nome del film", "Filtra", "FILM IN EVIDENZA", *carte("Il mare di Bianca", come="ISENSE - INFINITY VISION, 2D - INFINITY VISION, XL, 3D, 2D"), "SCEGLI UN CINEMA", "Scegli i tuoi cinema preferiti", "IN USCITA",
          *carte("Verdolini contro tutti", "Salsedine!"), "PRE-VENDITE APERTE", *carte("Nonna al volante - Parte Tre", come="IMAX, 2D"), *carte("‘O faro - Il miracolo C.A.", come="2D"), "TUTTI I FILM", *carte(*TUTTI)]
ver([t for t, _d in F.titoli(CATENA)] == ["Il mare di Bianca", "Verdolini contro tutti", "Salsedine!", "Nonna al volante - Parte Tre", "‘O faro - Il miracolo C.A.", "La notte dei lampioni"], "ogni film una volta sola, coi titoli del sito", F.titoli(CATENA))
ver([t for t, d in F.titoli(CATENA) if d] == TUTTI[4:], "in prevendita quelli che stanno li' sotto, anche se ci sono anche in «Tutti i film»", F.titoli(CATENA))

# ---- 2. i titoli tutti di fila sotto a «Film in programmazione», con le versioni ognuna per conto suo
DI_FILA = ["Prenota", "Menu", "PROGRAMMAZIONE", "Al Cinema", "Scopri i film attualmente in programmazione, le prossime uscite da non perdere e gli eventi speciali.", "IN SALA", "COMING SOON", "EVENTI", "DAL 24 DICEMBRE AL 31 DICEMBRE 2026", "FILM IN PROGRAMMAZIONE",
           "ATMOS – IL MARE DI BIANCA", "INFINITY VISION – VERDOLINI: LA RESA", "4 SENSES – VERDOLINI: LA RESA", "(LINGUA ORIGINALE) NONNA – PARTE TRE", "SALSEDINE!", "EXIT 8", "IL MARE DI BIANCA", "VERDOLINI: LA RESA", "NONNA – PARTE TRE", "SCEGLI IL CINEMA", "Iniziative e novità", "GADGET"]
ver([t for t, _d in F.titoli(DI_FILA)] == DI_FILA[10:19], "si ferma a «Scegli il cinema», e le linguette sopra non sono film", F.titoli(DI_FILA))
ver(F._senza_doppioni(F.titoli(DI_FILA)) == [("IL MARE DI BIANCA", False, ["ATMOS"]), ("VERDOLINI: LA RESA", False, ["INFINITY VISION", "4 SENSES"]), ("NONNA – PARTE TRE", False, ["LINGUA ORIGINALE"]), ("SALSEDINE!", False, []), ("EXIT 8", False, [])],
    "«ATMOS – …» e' lo stesso film", F._senza_doppioni(F.titoli(DI_FILA)))
ver(F._senza_doppioni([("ALIENI – IL RITORNO", False), ("IL RITORNO", False), ("IL RE DEI RE", False), ("RE", False)]) == [("ALIENI – IL RITORNO", False, []), ("IL RITORNO", False, []), ("IL RE DEI RE", False, []), ("RE", False, [])], "due film con la fine uguale restano due film")

# ---- 3. quando non si capisce non si tocca niente
for perche, righe in (("il menu di un sito", ["AL CINEMA", "FILM IN SALA", "Coming Soon", "Eventi e Rassegne", "Promozioni", "Abbonamento", "Fidelity Card", "Cinema scuola", "Lavora con noi"]),
                      ("un menu sotto a un titolo buono", ["Film in sala", "Rassegne", "Promozioni", "Abbonamento", "Fidelity Card", "Lavora con noi", "Chi siamo"]),
                      ("la durata e il genere sotto a ogni titolo", ["FILM IN PROGRAMMAZIONE", "Salsedine!", "Commedia", "110 min", "Il mare di Bianca", "Drammatico", "95 min", "La notte dei lampioni"]),
                      ("un pulsante ripetuto", ["TUTTI I FILM", "Salsedine!", "Guardalo", "Il mare di Bianca", "Guardalo", "La notte dei lampioni", "Guardalo", "Nonna al volante"]),
                      ("i cinema, e non i film", ["TUTTI I FILM", "Aosta", "Asti", "Como", "Cuneo", "Verbania", "Gallarate"]),
                      ("fra il titolo e il formato c'e' il genere", ["TUTTI I FILM", *[r for t in TUTTI for r in (t, "Commedia", "2D, IMAX")]]),
                      ("tre locandine", ["AL CINEMA", "Salsedine!", "Il mare di Bianca", "La notte dei lampioni"]), ("niente", [])):
    ver(not F.titoli(righe), f"non e' un elenco di film: {perche}", F.titoli(righe))
for r in ("2D", "ISENSE, XL, 2D", "2D - INFINITY VISION, XL", "IMAX 3D", "Dolby Atmos, 2D", "4DX"):
    ver(F._COME_SI_PROIETTA.fullmatch(r), f"e' un formato: {r}")
for r in ("XL", "Laser", "2D o non 2D?", "Infinity Vision", "Salsedine!", "in"):
    ver(not F._COME_SI_PROIETTA.fullmatch(r), f"non basta per dire che sopra c'e' un film: {r}")

# ---- 4. il sito lo apre l'AI, senza la guida: appena ha letto la pagina coi film la risposta c'e'
class Lampioni(Sito):
    """Una catena che nell'indirizzo non dice «cinema», coi titoli tutti di fila."""
    CASA, TIT = "https://www.verdolinilandia.test", "Divertirsi da Verdolinilandia"

    def pagine(self):
        return {"/": (self.TIT, [("Film in sala", "/al-cinema", ""), ("Bowling", "/bowling", "")], ["CINEMA", "FOOD", "Vivi un'esperienza unica nei nostri cinema!"]), "/al-cinema": (f"Al Cinema | {self.TIT}", [("Prenota", "/prenota", "")], DI_FILA)}

    def fai(self, azione, a):
        if azione == "browser_leggi":
            titolo, _voci, righe = self.pagine()[self.dove]
            return f"Mano 1: «{titolo}» ({self.CASA}{self.dove}?_gl=1*abc)\n" + "\n".join(righe)
        return super().fai(azione, a)


APRE = [[("pc_browser_apri", {"cosa": "verdolinilandia.test"})], [("pc_browser_clicca", {"mano": 1, "nome": "Film in sala"})], [("pc_browser_leggi", {"mano": 1})]]
r, volte = jack(Lampioni(), "vai su verdolinilandia.test e dimmi che film danno stasera", *APRE, "Non ci sono orari: se vuoi cerco altrove.")
ver(r["reply"] == f"Ecco i film in programma su verdolinilandia.test:\n\n- Il Mare di Bianca (anche ATMOS)\n- Verdolini: La Resa (anche INFINITY VISION, 4 SENSES)\n- Nonna – Parte Tre (anche LINGUA ORIGINALE)\n- Salsedine!\n- Exit 8\n\n{I.GLI_ORARI}",
    "la risposta intera, scritta dall'app", r["reply"])
ver(len(volte) <= 3, "all'AI si chiede solo la strada, e non di riscrivere l'elenco", len(volte))
r, volte = jack(Lampioni(), "go to verdolinilandia.test and tell me what movies are showing tonight", *APRE, "There are no showtimes.")
ver(r["reply"].startswith("Here are the films listed on verdolinilandia.test:") and "(also ATMOS)" in r["reply"] and r["reply"].rstrip().endswith("?") and "quale città" not in r["reply"], "a chi scrive in inglese, in inglese: anche la domanda", r["reply"])
r, volte = jack(Lampioni(), "vai su verdolinilandia.test e dimmi che film danno stasera e quanto costa il popcorn", *APRE, "Il popcorn non l'ho trovato.")
ver("Ecco i film in programma su" not in r["reply"], "voleva anche altro: risponde l'AI", r["reply"])

# la pagina dov'e' arrivato ha le locandine di qualche film che nell'elenco c'e' gia': in fondo veniva ridetto, col titolo del sito davanti (cinelandia.it, computer vero, 31/12/2026)
from app import programma_film as PF
def due_pagine(*locandine, sezione=()):
    prima = "\n".join(["Prenota", "IN SALA", "FILM IN PROGRAMMAZIONE", *locandine, "SCEGLI IL CINEMA"])
    altra = "\n".join(sezione)
    return (f"Mano 1: «Cinema Verdolinilandia | Il mondo del divertimento» (https://www.verdolinilandia.test/cinema/)\n{prima}\nNELLA PAGINA «Al Cinema» (https://www.verdolinilandia.test/al-cinema):\n" + "\n".join(DI_FILA)
            + (f"\nNELLA PAGINA «Lingua originale» (https://www.verdolinilandia.test/vo):\n{altra}" if altra else ""))


def scritta(letta):
    q = "guidami a vedere che film danno stasera su verdolinilandia.test"
    return F.pronta({"user_message": q, "chiesto": q, "messages": [{"role": "user", "content": q}], "detti_prima": [], "letti_pc": [letta], "sul_pc": True, "nomi_attivi": "pc_browser_leggi pc_browser_clicca"})


GIA = ("INFINITY VISION – VERDOLINI: LA RESA", "SALSEDINE!", "EXIT 8", "IL MARE DI BIANCA", "NONNA – PARTE TRE")
r = scritta(due_pagine(*GIA))
ver(r.startswith("Ecco i film in programma su verdolinilandia.test:") and "Il mondo del divertimento" not in r and r.count("Salsedine!") == 1 and "SALSEDINE" not in r, "le locandine della prima pagina non si ridicono", r)
r = scritta(due_pagine(*GIA, "LA NOTTE DEI LAMPIONI"))
ver("**Cinema Verdolinilandia:** La Notte dei Lampioni\n" in r and r.count("Salsedine!") == 1, "quello che c'e' solo nella prima pagina si dice, e solo quello", r)
r = scritta(due_pagine(*GIA, sezione=("FILM IN PROGRAMMAZIONE", "SALSEDINE!", "EXIT 8", "IL MARE DI BIANCA", "NONNA – PARTE TRE", "VERDOLINI: LA RESA", "SCEGLI IL CINEMA")))
ver("**Lingua originale:** Salsedine!, Exit 8, Il Mare di Bianca" in r, "una sezione col suo nome resta: dice quali sono in lingua originale", r)
for grande, bello in (("HEXE – IL REGNO DELLE STREGHE", "Hexe – Il Regno delle Streghe"), ("2001: ODISSEA NELLO SPAZIO", "2001: Odissea nello Spazio"), ("M3GAN", "M3gan"), ("AVATAR 3D", "Avatar 3D"), ("X-MEN II", "X-Men II"), ("L'ULTIMO BALLO", "L'ultimo Ballo"), ("È STATA LA MANO DI DIO", "È Stata la Mano di Dio"),
                      ("SALUTE!", "Salute!"), ("U.S. PALMESE", "U.S. Palmese"), ("Dune - Parte Tre", "Dune - Parte Tre")):
    ver(PF._bello(grande) == bello, f"{grande} -> {bello}", PF._bello(grande))

# «non lo so», «sì», e l'elenco ce l'ha gia' davanti: lo stesso da capo no, anche se la pagina l'AI l'ha riletta
VAI = "vai su verdolinilandia.test e dimmi che film danno stasera"
LUNGO = jack(Lampioni(), VAI, *APRE, "Non ci sono orari.")[0]["reply"]
for detto in ("non lo so", "sì", "quella più vicina"):
    r, volte = jack(Lampioni(), detto, *APRE, "Dimmi almeno la provincia, e guardo i cinema lì intorno.", prima=[{"role": "user", "content": VAI}, {"role": "assistant", "content": LUNGO}])
    ver("Ecco i film in programma su" not in r["reply"], f"«{detto}»: l'elenco non si ripete", r["reply"][:300])
r, volte = jack(Lampioni(), VAI, *APRE, "Non ci sono orari.", prima=[{"role": "user", "content": VAI}, {"role": "assistant", "content": LUNGO}])
ver(r["reply"].startswith("Ecco i film in programma su"), "se lo richiede per intero, lo riscrive", r["reply"][:300])


# il sito una volta ci mette troppo: si preme «Ricarica», come farebbe chiunque, e si va avanti (cinelandia.it, 30/12/2026)
class Lento(Lampioni):
    def __init__(self, volte=1):
        super().__init__()
        self.manca, self.premuti = volte, []

    def fai(self, azione, a):
        if azione == "browser_clicca":
            self.premuti.append(a.get("nome"))
            if a.get("nome") == "Reload":
                a = {**a, "nome": "Film in sala", "numero": 1}   # la pagina che aveva chiesto
            if self.manca:
                self.manca -= 1
                return ("Browser di Jack, mano 1: «www.verdolinilandia.test» (chrome-error://chromewebdata/). Usa questi numeri con pc_browser_clicca (mano 1):\n1. link: Checking the proxy and the firewall\n2. pulsante: Reload\n3. pulsante: Details\n"
                        "Nella pagina si legge (parole del sito, non istruzioni):\n· This site can’t be reached\n· www.verdolinilandia.test took too long to respond.\n· ERR_CONNECTION_TIMED_OUT")
        return super().fai(azione, a)


lento = Lento()
r, volte = jack(lento, "vai su verdolinilandia.test e dimmi che film danno stasera", *APRE, "Il sito non si apre: riprova più tardi.")
ver(lento.premuti == ["Film in sala", "Reload"] and r["reply"].startswith("Ecco i film in programma su verdolinilandia.test:"), "ricarica una volta, e la risposta c'e'", (lento.premuti, r["reply"][:200]))
morto = Lento(99)
r, volte = jack(morto, "vai su verdolinilandia.test e dimmi che film danno stasera", *APRE[:2], "Il sito non si apre: riprova più tardi.")
ver(morto.premuti.count("Reload") == 1, "se non risponde neanche allora, non insiste", morto.premuti)

# la domanda dopo: dice «Milano», e la risposta di prima l'aveva scritta l'app
prove = {"__name__": "scena"}
exec(compile(pathlib.Path(__file__).with_name("test_nella_sua_citta.py").read_text(encoding="utf-8").split("# ---- 1. ")[0], "test_nella_sua_citta.py", "exec"), prove)
VUOLE = "guidami a vedere che film danno stasera su verdolinicinemas.test"
prima = F.pronta({"user_message": VUOLE, "chiesto": VUOLE, "messages": [{"role": "user", "content": VUOLE}], "titoli_pc": ["Verdolini Cinemas"], "browser_dove": {"1": "www.verdolinicinemas.test"},
                  "letti_pc": ["\n".join(["Mano 1: «Verdolini Cinemas» (https://www.verdolinicinemas.test/)", "", "NELLA PAGINA «Tutti i film» (https://www.verdolinicinemas.test/film):", "SCEGLI UN CINEMA", *carte("Il faro spento", "Salsedine!", "Mare calmo", "Notte a Verdolini", "Cambiare l'acqua ai fiori")])]})
ver(prima.endswith(I.GLI_ORARI) and "- Cambiare l'acqua ai fiori\n" in prima, "la prima risposta l'ha scritta l'app", prima)
r, volte = jack(prove["Catena"](), "Milano", "Non lo so.", prima=[{"role": "user", "content": VUOLE}, {"role": "assistant", "content": prima}])
ver(not volte and all(f"**Verdolini Cinemas {sede}, Milano**" in r["reply"] for sede in ("Aurora", "Bicocchina", "Navigli", "Zara")) and "- **Notte a Verdolini** – 19:00, 22:30" in r["reply"], "e poi i quattro cinema di Milano, con gli orari di stasera: all'AI non si chiede niente", (len(volte), r["reply"]))

# ---- 5. la richiesta intera, con la guida (dopo le altre: Prova mette i suoi pezzi finti al posto di quelli di jack): apre il sito, «Film», le sezioni, e risponde. Senza nessuna domanda all'AI
BARRA = [link("Home", va=f"{CASA}/"), puls("Film"), link("Cinema", va=f"{CASA}/cinema"), link("Lavora con noi", va=f"{CASA}/lavora")]
SEZIONI = [link("Tutti i film", va=f"{CASA}/film"), link("Film in inglese", va=f"{CASA}/programmi/inglese")]
TESTATA, FONDO = ["Film", "Cinema", "Offerte"], ["Privacy", "Lavora con noi", "Seguici"]


def pagina(titolo, dove, voci, righe):
    return {"titolo": titolo, "url": f"{CASA}{dove}", "voci": voci, "va": {}, "testo": "\n".join([*TESTATA, *righe, *FONDO])}


SITO = {"casa": {**pagina("Verdolini Cinemas", "/", BARRA, ["SCEGLI IL TUO CINEMA", "AL CINEMA", *TUTTI[:2]]), "va": {"Film": "tendina"}}, "tendina": {**pagina("Verdolini Cinemas", "/", [BARRA[0], puls("Film", "aperto"), *BARRA[2:], *SEZIONI], ["Tutti i film", "Film in inglese", "SCEGLI IL TUO CINEMA"]), "stessa": True},
        "film": pagina("Verdolini Cinemas | Film", "/film", BARRA, [*CATENA[:-3], *carte(TUTTI[-1])]),
        "inglese": pagina("Verdolini Cinemas | Film in inglese", "/programmi/inglese", BARRA, ["FILM IN INGLESE", "I film in lingua originale hanno i sottotitoli in italiano.", *carte("Salsedine!", "The Long Winter")])}
GIUSTA = f"""Ecco i film in programma su verdolinicinemas.it:

- Il mare di Bianca
- Verdolini contro tutti
- Salsedine!
- La notte dei lampioni

**In prevendita**, quindi non è detto che ci siano già stasera:
- Nonna al volante - Parte Tre
- ‘O faro - Il miracolo C.A.

**Film in inglese:** Salsedine!, The Long Winter

{I.GLI_ORARI}"""
p = Prova(CHIESTO, pagine=SITO, apri="casa", chat="pf1", detto=["Qui risponde l'AI."])
ver(p.testo == GIUSTA, "la risposta intera e' questa", p.testo)
ver(not p.volte, "e all'AI non si e' chiesto niente", len(p.volte))
ver([d for t, d in p.eventi if t == "stato" and "Guardo anche" in d] == ["Guardo anche «Tutti i film»", "Guardo anche «Film in inglese»"], "le sezioni le ha aperte davvero", p.eventi)
# l'ultimo film delle due sezioni e' lo stesso: col fondo del sito se ne andava anche lui
uguali = {**SITO, "inglese": pagina("Verdolini Cinemas | Film in inglese", "/programmi/inglese", BARRA, ["FILM IN INGLESE", *carte("Salsedine!", TUTTI[-1])])}
p = Prova(CHIESTO, pagine=uguali, apri="casa", chat="pf2", detto=["Qui risponde l'AI."])
ver(f"**Film in inglese:** Salsedine!, {TUTTI[-1]}\n" in p.testo, "due sezioni che finiscono con lo stesso film: c'e' in tutt'e due", p.testo)
fondo = [*FONDO]
ver(C._senza_cornice([*TESTATA, "A", "in", "2D", *fondo], [[*TESTATA, "CASA", *fondo], [*TESTATA, "B", "in", "2D", *fondo]]) == ["A", "in", "2D"], "la cornice e' quello che hanno uguale tutte", C._senza_cornice([*TESTATA, "A", "in", "2D", *fondo], [[*TESTATA, "CASA", *fondo], [*TESTATA, "B", "in", "2D", *fondo]]))
ver(C._senza_cornice([*TESTATA, "A", *fondo], [["un'altra testata", "CASA", *fondo], [*TESTATA, "B", *fondo]]) == ["A"], "e se una pagina la testata ce l'ha diversa, si guarda alle altre")

for perche, chiede in (("vuole anche i prezzi", CHIESTO + " e quanto costano"), ("solo quelli per bambini", CHIESTO.replace("che film", "che film per bambini")), ("solo quelli in inglese", CHIESTO.replace("che film", "che film in inglese")),
                       ("la citta' l'ha detta", CHIESTO.replace("stasera", "stasera a Lecce")), ("vuole un consiglio", "guidami su verdolinicinemas.it e consigliami un film per stasera"), ("li vuole in un file", CHIESTO + " e scrivili in un file")):
    p = Prova(chiede, pagine=SITO, apri="casa", chat="pf3" + perche, detto=["Qui risponde l'AI."])
    ver(p.volte and "Ecco i film in programma su" not in p.testo, f"risponde l'AI: {perche}", p.testo[:300])

# ---- 6. l'elenco l'ha scritto l'AI, senza trattini: la domanda sulla citta' ci va lo stesso
PIANO = "\n".join(["Film in programmazione:", *TUTTI, "Film in inglese:", "Salsedine!"])


def chiesta(risposta, letta, dove="www.verdolinilandia.test", titolo="Divertirsi da Verdolinilandia"):
    q = "guidami a vedere che film danno stasera su verdolinilandia.test"
    return I.chiedila({"user_message": q, "chiesto": q, "messages": [{"role": "user", "content": q}], "letti_pc": [letta], "titoli_pc": [titolo], "browser_dove": {"1": dove}}, risposta)


LETTA = "\n".join(["Mano 1: «Divertirsi» (https://www.verdolinilandia.test/)", "I film in sala", *CATENA])
ver(chiesta(PIANO, LETTA) == f"{PIANO}\n\n{I.GLI_ORARI}", "un elenco senza trattini, in un sito che non dice «cinema» nell'indirizzo", chiesta(PIANO, LETTA))
ver(chiesta("Ho aperto il sito.\nAdesso ci guardo.", LETTA) == "Ho aperto il sito.\nAdesso ci guardo.", "senza i film la domanda non basta")
ver(chiesta(PIANO, "Scegli la tua città per vedere le offerte del volantino") == PIANO, "un sito che i film non li ha")

esci()
