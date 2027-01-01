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
for t, vuole in (("latte di riso", []), ("250 ml di latte", ["latte"]), ("burro di arachidi", []), ("burro e salvia", ["burro"]), ("latte delattosato", ["latte"]), ("parmigiano grattugiato", ["parmigiano"])):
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
r, volte, ci_sono = prova(NICO, [("pc_file_cambia", {"azione": "copia", "cartella": "Documenti/Ricette", "file": ["*"], "in": "Desktop/Ricette per Nico"})], COPIA("Arrosto", "Crema di zucca", "Trofie"), FINE, FINE)
ver(ci_sono == ["Arrosto", "Crema di zucca", "Trofie"], "tutte insieme: si ferma, e poi solo le buone", ci_sono)
DUE = NICO + " Le altre mettimele in una cartella Da evitare sul desktop."
EVITA = [("pc_file_cambia", {"azione": "copia", "cartella": "Documenti/Ricette", "file": ["Biscotti.txt", "Tagliatelle della zia.txt"], "in": "Desktop/Da evitare"})]
r, volte, ci_sono = prova(DUE, COPIA("Arrosto", "Crema di zucca", "Trofie"), EVITA, EVITA, FINE, FINE)
ver(ci_sono == sorted(RICETTE), "quelle da evitare, chieste, si copiano nella loro cartella", ci_sono)
STORTA = "Nico può mangiare:\n- Arrosto\n- Tagliatelle della zia\n- Crema di zucca\n\nNon può mangiare:\n- Biscotti (nocciole)"
DRITTA = "Nico può mangiare:\n- Arrosto\n- Crema di zucca\n- Trofie, se il pesto non ha frutta secca\n\nNon può mangiare:\n- Biscotti (nocciole)\n- Tagliatelle della zia (pistacchi)"
CHIEDE = "Nico è allergico alla frutta secca. Nei Documenti ho la cartella Ricette: quali può mangiare?"
r, volte, _ = prova(CHIEDE, STORTA, DRITTA, DRITTA)
ver("Tagliatelle della zia (pistacchi)" in r, "se la mette fra quelle buone a parole, la ricontrolla", r)
r, volte, _ = prova(CHIEDE, DRITTA, "NO")
ver(r == DRITTA, "una risposta giusta non si tocca", r)
fine()
