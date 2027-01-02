"""«Mio nipote è allergico alla frutta secca: le ricette che può mangiare me le copi in una cartella?» (1/1/2027): le tagliatelle al pesto di pistacchi erano finite fra quelle buone."""
import time

from casa_finta import DOC, SC, fine, jack, pulita, ver
from app import allergia as A

NICO = ("Viene a stare da noi mio nipote Nico, che è allergico alla frutta secca: noci, nocciole, mandorle e pistacchi, non ne può mangiare nemmeno un pezzettino. Nei Documenti ho la cartella Ricette. Me le guardi una per una e quelle che può mangiare me le copi in una cartella sul desktop, "
        "Ricette per Nico? La mia cartella lasciala com'è.")


def si(testo, chiesto=NICO):
    return [p.lower() for p, _ in A.cerca(testo, A.serve(chiesto))[0]]


for t, vuole in (("1 kg di noce di vitello", []), ("una noce di burro", []), ("un pizzico di noce moscata", []), ("100 g di gherigli di noce", ["gherigli"]), ("1 litro di latte di mandorla", ["mandorla"]), ("300 g di crema gianduia", ["gianduia"]), ("2 cucchiai di pesto di pistacchi", ["pistacchi"]),
                 ("passale nella granella di nocciole", ["granella"]), ("200 g di farina di mandorle", ["mandorle"]), ("latte di cocco e cocco grattugiato", []), ("senza noci e nocciole", []), ("togli i noccioli delle olive", []), ("2 cucchiai di Nutella", ["nutella"]), ("una pallina grossa come una noce", []),
                 ("500 g di farina, 350 g di acqua", []), ("frutta secca mista", ["frutta secca"])):
    ver(si(t) == vuole, f"frutta secca: {t}", si(t))
no, forse = A.cerca("4 cucchiai di pesto\npuò contenere tracce di frutta a guscio", A.serve(NICO))
ver(not no and len(forse) == 2, "il pesto e le tracce: da guardare", (no, forse))
LEA = "Mia figlia è celiaca: quali ricette della cartella può mangiare?"
for t, vuole in (("farina di riso", []), ("300 g di farina", ["farina"]), ("pasta senza glutine", []), ("200 g di ditalini", ["ditalini"]), ("grano saraceno", []), ("crostini di pane", ["crostini"]), ("patate e cipolle", [])):
    ver(si(t, LEA) == vuole, f"glutine: {t}", si(t, LEA))
IVO = "Ivo è intollerante al lattosio, mi dici quali piatti del menu vanno bene?"
for t, vuole in (("latte di riso", []), ("250 ml di latte", ["latte"]), ("burro di arachidi", []), ("burro e salvia", ["burro"]), ("latte delattosato", []), ("parmigiano grattugiato", ["parmigiano"])):
    ver(si(t, IVO) == vuole, f"latte: {t}", si(t, IVO))
ver(list(A.serve("mio figlio è allergico alle fragole e al kiwi, che merende posso fargli dalle mie ricette?")) == ["fragole"] or "fragole" in A.serve("mio figlio è allergico alle fragole, che merende posso fargli?"), "anche una cosa fuori dai gruppi")
ver(si("marmellata di fragola", "mio figlio è allergico alle fragole, che merende posso fargli?") == ["fragola"], "fragole → fragola")
ver({"carne", "pesce", "latte", "uova"} <= set(A.serve("viene a cena un'amica vegana: quali ricette vanno bene?")) and "latte" not in A.serve("viene un'amica vegetariana a cena"), "vegana e vegetariana")
ver(si("hamburger di lenticchie\n1 cipolla", "viene a cena un amico vegetariano, quali piatti può mangiare?") == [], "un hamburger di lenticchie non è carne")
solo_noci = A.serve("sono allergico alle noci, quali ricette vanno bene?")
ver([bool(A.cerca(t, solo_noci)[0]) for t in ("3 noci", "farina di mandorle")] == [True, False] and A.cerca("farina di mandorle", solo_noci)[1], "solo le noci: le mandorle si dicono, e decide lui")
for t, vuole in (("non è allergico alle uova, è il latte che non può mangiare: che torta faccio?", []), ("è allergica alle arachidi, il resto può mangiarlo", ["arachidi"]), ("non può mangiare la frutta, a parte il kiwi: che merenda?", ["frutta"]), ("gli hanno trovato un'allergia al latte, le uova invece può continuare a mangiarle", ["latte"]),
                 ("il cane non mangia da ieri, è grave?", []), ("Ada è allergica alle fragole e al kiwi, quali merende vanno bene?", ["fragole", "kiwi"]), ("non può mangiare uova, latte e noci", ["frutta secca", "latte", "uova"])):
    ver(list(A.serve(t)) == vuole, f"che cosa non può: {t}", list(A.serve(t)))
for t in ("quanti bambini sono allergici alle noci nell'elenco della mensa?", "chi è allergico al latte, per la cena?", "mi scrivi una lettera per il condominio?", "fammi la spesa della settimana", "ho l'allergia al polline, che medicina prendo?", "", None):
    ver(not A.serve(t), f"qui no: {t}", A.serve(t))

# ---------------------------------------------------------------- il ricontrollo del 1/1/2027: il buono resta buono, il cattivo si vede


def come(chiesto, atteso, *righe):
    """C = c'e', F = da guardare, N = niente."""
    no = A.serve(chiesto)
    for r in righe:
        c, f = A.cerca(r, no)
        ver(("C" if c else "F" if f else "N") == atteso, f"{'/'.join(no)[:30]}, {dict(C='c’è', F='da guardare', N='niente')[atteso]}: {r!r}", (c, f))


AL_LATTE, ALLE_PROTEINE = "Ivo è allergico al latte: quali piatti può mangiare?", "Ivo è allergico alle proteine del latte: quali piatti può mangiare?"
ADA, KARIM, UGO = "Viene a cena Ada, che è vegetariana: quali piatti può mangiare?", "Karim non mangia maiale: quali ricette vanno bene?", "Ugo è allergico alle uova: quali dolci può mangiare?"
come(LEA, "N", "300 g di farina (senza glutine)", "300 g di farina 00 senza glutine", "farina senza glutine certificata", "300 g di farina, senza glutine", "Farina | senza glutine | 300 g", "pasta per celiaci", "spaghetti gluten free", "pane gluten-free", "200 g gluten free pasta", "farina per dolci senza glutine", "pane senza lattosio e glutine", "farina di mais", "pasta di ceci", "noodles di riso", "pasta 100% mais", "grana padano",
     "decorate con farfalle di zucchero", "pasta d'acciughe")
come(LEA, "C", "pasta; a parte una salsa senza glutine", "pasta. A parte una salsa senza glutine", "pasta con una salsa senza glutine", "pane, pasta senza glutine", "pasta senza glutine, pane, olio", "300 g di farina non senza glutine", "farina con glutine", "300 g di farina senza glutine\n50 g di farina per la spianatoia", "pasta zucchine e gamberi", "trofie", "400 g di orecchiette", "paccheri", "cannelloni",
     "bucatini", "tagliolini", "tonnarelli", "strozzapreti", "cavatelli", "malloreddus", "conchiglie al forno", "300 g di farfalle", "pasta (farfalle)", "fregola sarda", "1 baguette", "ciabatta", "toast", "tramezzini", "pane grattugiato", "panure", "wafer", "pan carrè", "1 rotolo di pasta sfoglia", "un rotolo di brisée", "pasta frolla")
come(LEA, "F", "500 g di gnocchi di patate", "pane di mais", "pane e pasta senza glutine", "farina senza glutine se siete celiaci", "300 g di farina (per i celiaci usate quella di riso)", "Pasta al forno\n300 g di pasta senza glutine\nScolate la pasta")
come(IVO, "N", "250 ml di latte senza lattosio", "latte (senza lattosio)", "mozzarella senza lattosio", "panna delattosata", "lactose-free milk", "mozzarella vegana", "panna da cucina vegetale", "burro di cacao", "lattuga")
come(IVO, "C", "latte senza lattosio, burro, farina", "pasta con panna e una salsa senza lattosio", "1 burrata", "fiordilatte", "fior di latte", "sottilette", "certosa", "squacquerone", "quark", "cheddar", "parmesan", "ghi", "ghee", "crème fraîche", "panna cotta", "crema pasticciera")
for chi in (AL_LATTE, ALLE_PROTEINE, "Ivo è intollerante al latte: quali piatti può mangiare?", "Ivo è intollerante al lattosio e allergico al latte: quali piatti?"):
    come(chi, "C", "250 ml di latte senza lattosio", "latte delattosato")
come(AL_LATTE, "N", "gelato senza latte", "latte di riso")
come(NICO, "N", "Lavate le ciliegie ed eliminate i noccioli", "servite con pane croccante di giornata", "fate dorare finché è croccante con i bordi scuri", "una noce abbondante di burro", "burro: una noce", "finché il burro è color nocciola", "occhi a mandorla")
come(NICO, "C", "una noce di burro e 3 noci", "pane alle noci", "croccante alle mandorle", "una noce di burro\nguarnite con noce tritata", "nocciole tostate")
come(NICO, "F", "50 g di croccante", "granola senza frutta secca, nocciole, miele", "1 kg di noce di vitello\nlegate la noce con lo spago")
come(KARIM, "N", "servite in una coppa", "versate in ogni coppa", "coppa di gelato", "servite nelle coppette", "Salame di cioccolato", "polpette di spinaci", "prosciutto di tacchino")
come(KARIM, "C", "100 g di coppa", "coppa di Parma", "piadina con coppa e formaggio", "polpette di spinaci e prosciutto", "salame", "capocollo")
come(KARIM, "F", "riempite la coppa fino all'orlo", "polpette al sugo")
come(ADA, "N", "Salame di cioccolato", "polpette di spinaci e ricotta", "polpette di melanzane", "polpette di ceci", "polpettine di pane", "polpette fritte di patate", "ragù di funghi", "salsicce vegane", "6 uova di gallina", "Torta di Alice")
come(ADA, "C", "polpette", "polpette di carne", "polpette della nonna", "polpette di spinaci e mortadella", "pollo alla panna vegetale", "pancetta e brodo vegetale", "polpette di tonno", "vitello tonnato", "100 g di coppa")
come(UGO, "N", "maionese vegana", "maionese senza uova", "frittata di ceci", "uovo di cioccolato")
come(UGO, "C", "maionese", "omelette", "crema inglese", "crema pasticciera")
come(UGO, "F", "pasta senza glutine, uova e latte", "tagliolini")
RESTA = ("quali ricette vanno bene?", "quali dolci di pesce fritto vanno bene?")
for t in ("non può mangiare troppo salato", "non mangia quasi niente", "non mangio dopo le otto", "non mangia molto", "non può mangiare cibi fritti", "non può mangiare dolci", "non mangiano fuori", "non posso mangiare la sera tardi", "è allergico quasi a tutto", "è allergico a molte cose", "è allergico al polline"):
    ver([list(A.serve(f"Mio nonno {t}: {x}")) for x in RESTA] == [[], []], f"una parola qualunque non è un cibo vietato: {t}", [A.serve(f"Mio nonno {t}: {x}") for x in RESTA])
for t, vuole in (("è allergica alle noci, alle fragole e al kiwi, quali merende?", ["fragole", "frutta secca", "kiwi"]), ("è allergico ai pomodori e peperoni, quali piatti?", ["peperoni", "pomodori"]), ("she is allergic to strawberries, which cakes?", ["strawberries"]), ("è allergico alle uova crude e viene sabato a cena", ["uova"]), ("non può mangiare queste cose: uova, latte e noci. Che torta faccio?", ["frutta secca", "latte", "uova"])):
    ver(sorted(A.serve(t)) == vuole, f"che cosa non può: {t}", A.serve(t))
come("È allergico alle pesche: quali dolci può mangiare?", "C", "2 pesche", "una pesca")
come("È allergico alle pesche: quali dolci può mangiare?", "N", "zuppa di pesce")
come("È allergico all'aglio: quali piatti può mangiare?", "N", "spaghetti agli scampi")
inizio = time.process_time()
A.cerca("(gluten free) (pasta senza glutine, " * 3000, A.serve(LEA + " " + AL_LATTE)), A.cerca("300 g di farina senza uova e " * 3000, A.serve(LEA)), A.cerca("." * 90_000, A.serve(ADA))
ver(time.process_time() - inizio < 3, "nemmeno uno pieno di «senza glutine»", time.process_time() - inizio)
inizio = time.process_time()
A.cerca(("senza noci e nocciole e mandorle e " * 300 + "\n") * 40, A.serve(NICO)), A.serve("allergico a " + "noci, " * 3000)
ver(time.process_time() - inizio < 1.5, "un testo enorme non la ferma", time.process_time() - inizio)

RICETTE = {"Arrosto": "1 kg di noce di vitello\nrosmarino", "Biscotti": "300 g di farina\nPrima di infornare passali nella granella di nocciole", "Crema di zucca": "800 g di zucca\nbrodo", "Tagliatelle della zia": "400 g di tagliatelle\n2 cucchiai di pesto di pistacchi", "Trofie": "300 g di trofie\n4 cucchiai di pesto"}


def prova(chiesto, *mosse):
    pulita()
    (DOC / "Ricette").mkdir(parents=True, exist_ok=True)
    for n, t in RICETTE.items():
        (DOC / "Ricette" / f"{n}.txt").write_text(f"{n.upper()}\n\n{t}\n", encoding="utf-8")
    r, volte = jack(chiesto, [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Ricette", "file": [f"{n}.txt" for n in RICETTE]})], *mosse)
    return r["reply"], volte, sorted(p.stem for p in SC.rglob("*.txt"))


FINE = "Ho copiato sul desktop, in «Ricette per Nico», l'arrosto, la crema di zucca e le trofie (il pesto: guarda l'etichetta). Restano fuori Biscotti e Tagliatelle della zia: contengono nocciole e pistacchi."
COPIA = lambda *n: [("pc_file_cambia", {"azione": "copia", "cartella": "Documenti/Ricette", "file": [f"{x}.txt" for x in n], "in": "Desktop/Ricette per Nico"})]  # noqa: E731
r, volte, ci_sono = prova(NICO, COPIA("Arrosto", "Crema di zucca", "Tagliatelle della zia", "Trofie"), FINE, FINE)
ver(ci_sono == ["Arrosto", "Crema di zucca", "Trofie"], "le tagliatelle restano fuori anche se le copia", ci_sono)
letto = next((str(m["content"]) for v in volte for m in v if m.get("role") == "tool" and "C'E'" in str(m["content"])), "")
ver("«Tagliatelle della zia.txt»: C'E' — pistacchi" in letto and "«Trofie.txt»: da guardare" in letto and "Nessuna di quelle parole: «Arrosto.txt», «Crema di zucca.txt»" in letto, "sotto alle ricette c'è scritto dove", letto[-900:])
ver("LASCIATE FUORI" in str(volte[-1]) and "pistacchi" in r, "e si dice")
UNA = COPIA("Tagliatelle della zia")
r, volte, ci_sono = prova(NICO, COPIA("Arrosto"), UNA, FINE, FINE)
ver(ci_sono == ["Arrosto"] and "NON CREATO" in str(volte[-1]), "anche una alla volta", ci_sono)
r, volte, ci_sono = prova(NICO, UNA, UNA, FINE, FINE)
ver(ci_sono == ["Tagliatelle della zia"], "rimandata uguale passa: non si resta fermi per sempre", ci_sono)
r, volte, ci_sono = prova(NICO, [("pc_file_cambia", {"azione": "copia", "cartella": "Documenti/Ricette", "file": ["*"], "in": "Desktop/Ricette per Nico"})], COPIA("Arrosto", "Crema di zucca", "Trofie"), FINE, FINE)
ver(ci_sono == ["Arrosto", "Crema di zucca", "Trofie"], "tutte insieme: si ferma, e poi solo le buone", ci_sono)
DUE = NICO + " Le altre mettimele in una cartella Da evitare sul desktop."
EVITA = [("pc_file_cambia", {"azione": "copia", "cartella": "Documenti/Ricette", "file": ["Biscotti.txt", "Tagliatelle della zia.txt"], "in": "Desktop/Da evitare"})]
r, volte, ci_sono = prova(DUE, COPIA("Arrosto", "Crema di zucca", "Trofie"), EVITA, EVITA, FINE, FINE)
ver(ci_sono == sorted(RICETTE), "quelle da evitare, chieste, si copiano nella loro cartella", ci_sono)

# un documento che ha chiesto l'utente non e' una ricetta da togliere
MODULI = {"modulo mensa.txt": "MODULO PER LA MENSA\nNome del bambino ______\nAllergie: [ ] uova [ ] latte [ ] frutta secca\nFirma ______", "menu mensa.txt": "LUNEDÌ pasta al pomodoro\nMARTEDÌ torta di noci", "lista della spesa.txt": "pane\nnoci\nlatte", "Ricette/Torta di noci.txt": "200 g di noci", "Ricette/Torta di mele.txt": "3 mele"}


def prova_moduli(chiesto, dove, *quali):
    pulita()
    for n, t in MODULI.items():
        (DOC / n).parent.mkdir(parents=True, exist_ok=True)
        (DOC / n).write_text(t, encoding="utf-8")
    jack(chiesto, [("pc_file_leggi", {"azione": "leggi", "file": [f"Documenti/{n}" for n in MODULI]})], [("pc_file_cambia", {"azione": "copia", "file": [f"Documenti/{n}" for n in quali], "in": dove})], *["Fatto: l'ho copiato sul desktop."] * 3)
    return sorted(p.name for p in SC.rglob("*.txt"))


MENSA = "Mio figlio è allergico alla frutta secca: dimmi quali piatti può mangiare e copiami {} sul desktop."
BUONE = "Mio figlio è allergico alla frutta secca: le ricette che può mangiare copiamele sul desktop nella cartella Per Leo, e copiami la lista della spesa sul desktop."
for chiesto, dove, quali, vuole in ((MENSA.format("il modulo mensa"), "Desktop", ["modulo mensa.txt"], ["modulo mensa.txt"]), (MENSA.format("il modulo"), "Desktop", ["modulo mensa.txt"], ["modulo mensa.txt"]), (MENSA.format("il menu della mensa"), "Desktop", ["menu mensa.txt"], ["menu mensa.txt"]),
                                    (MENSA.format("il menu e il modulo della mensa"), "Desktop", ["menu mensa.txt", "modulo mensa.txt"], ["menu mensa.txt", "modulo mensa.txt"]), (BUONE, "Desktop", ["lista della spesa.txt"], ["lista della spesa.txt"]),
                                    (BUONE, "Desktop/Per Leo", ["Ricette/Torta di noci.txt"], []), (BUONE, "Desktop/Per Leo", ["Ricette/Torta di mele.txt", "Ricette/Torta di noci.txt"], ["Torta di mele.txt"])):
    fatti = prova_moduli(chiesto, dove, *quali)
    ver(fatti == vuole, f"{', '.join(quali)} in {dove}: {chiesto[41:110]}…", fatti)
STORTA = "Nico può mangiare:\n- Arrosto\n- Tagliatelle della zia\n- Crema di zucca\n\nNon può mangiare:\n- Biscotti (nocciole)"
DRITTA = "Nico può mangiare:\n- Arrosto\n- Crema di zucca\n- Trofie, se il pesto non ha frutta secca\n\nNon può mangiare:\n- Biscotti (nocciole)\n- Tagliatelle della zia (pistacchi)"
CHIEDE = "Nico è allergico alla frutta secca. Nei Documenti ho la cartella Ricette: quali può mangiare?"
r, volte, _ = prova(CHIEDE, STORTA, DRITTA, DRITTA)
ver("Tagliatelle della zia (pistacchi)" in r, "se la mette fra quelle buone a parole, la ricontrolla", r)
r, volte, _ = prova(CHIEDE, DRITTA, "NO")
ver(r == DRITTA, "una risposta giusta non si tocca", r)
# ---- «non può mangiare fragole»: un cibo vero si capisce, «troppo salato» e «la sera» no (1/1/2027)
for frase, vuole in (("Il nipotino non può mangiare fragole, quali ricette vanno bene?", {"fragole"}), ("Mia zia non mangia peperoni e cipolle: quali piatti posso farle?", {"peperoni", "cipolle"}), ("non può mangiare ceci né fagioli, guarda le ricette", {"ceci", "fagioli"}),
                     ("Papà non può mangiare troppo zucchero, quali ricette?", set()), ("non può mangiare la sera tardi, quali ricette leggere?", set()), ("non può mangiare cibi fritti: quali ricette?", set()), ("non può mangiare riso al latte, quali ricette?", {"latte"})):
    ver(set(A.vietati(frase)) == vuole, f"vietati: {frase[:60]}", set(A.vietati(frase)))

# ---- «una noce di burro» non ha noci, ma il burro c'e' (2/1/2027: per chi e' allergico al latte passava per buona)
LATTE = "Lea è allergica al latte, quali ricette può mangiare?"
for riga, vuole in (("una noce di burro", True), ("1 noce abbondante di burro", True), ("30 g di burro nocciola", True), ("burro: una noce", True), ("una noce di margarina", False), ("latte di riso", False), ("burro di nocciole", False), ("burro di cacao", False)):
    ver(any("burro" in p for p in si(riga, LATTE)) == vuole, f"allergica al latte: {riga}", A.cerca(riga, A.serve(LATTE)))
for riga in ("una noce di burro", "30 g di burro nocciola", "noce di vitello", "noce moscata", "burro, una noce", "una noce di margarina"):
    ver(not si(riga), f"allergico alle noci: {riga}", si(riga))
ver(any("vitello" in p for p in si("600 g di noce di vitello", "Ugo è vegetariano, quali ricette può mangiare?")), "la noce di vitello è carne", A.cerca("600 g di noce di vitello", A.serve("Ugo è vegetariano, quali ricette può mangiare?")))
# ---- «alla nocciola» è un gusto, «di soia» è quello di cui è fatto (2/1/2027: il gelato alla nocciola passava per buono a chi non può il latte)
for chi in (IVO, AL_LATTE):
    come(chi, "C", "gelato alla nocciola", "gelato nocciola", "gelato di nocciola", "gelato al cocco", "gelato al pistacchio", "yogurt alla nocciola", "yogurt al cocco", "latte al cacao", "burro alle nocciole", "ricotta al cacao", "panna al cocco", "pane e Nutella", "salsa olandese", "cappuccino", "caffelatte", "crème brûlée", "crema inglese", "burro nocciola")
    come(chi, "F", "crema di nocciole", "crema alle nocciole", "crema spalmabile", "crema al cacao", "gianduia", "crêpes", "pancake", "quiche", "patate gratinate")
    come(chi, "N", "burro di arachidi", "burro d'arachidi", "burro di cacao", "burro di mandorle", "latte di mandorla", "latte di mandorle", "latte di soia", "latte di cocco", "latte di riso", "latte d'avena", "latte mandorla", "yogurt di soia", "yogurt alla soia", "yogurt di cocco", "panna di soia", "formaggio di soia", "ricotta di mandorle", "gelato di riso", "gelato alla soia", "gelato vegano",
         "gelato alla nocciola vegano", "crema di riso", "crema di cocco", "panna vegetale", "nocciole", "almond milk", "peanut butter")
come("Ugo è allergico al pesce: quali piatti può mangiare?", "C", "gallinella al forno", "filetti di scorfano", "rombo con patate")
come("Ugo è allergico al pesce: quali piatti può mangiare?", "N", "gallina in brodo", "gallinella ruspante")
# ---- dette in un altro modo (2/1/2027)
for q_, si_ in (('ricette senza uova per mia nipote allergica', 1), ('una torta senza uova per il compleanno di Ada', 0), ('senza zucchero per favore', 0)):
    ver(bool(A.serve(q_)) is bool(si_), f"{'parte' if si_ else 'non e per lui'}: {q_}")
fine()
