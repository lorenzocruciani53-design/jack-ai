"""«Quelle sotto i cinque chilometri lasciale fuori», «ho dieci posti» e il telefono che nessuno ha scritto (2/1/2027): le righe di troppo si dicono prima che il foglio nasca, una volta sola."""
import time

from casa_finta import DOC, DOMANDE, R, RISPOSTA, fine, jack, pulita, stato, ver
from app import lasciale_fuori as L, telefono_mai_letto as T, lavoro_pc

CAMMINATE = {"fogli": [{"nome": "Camminate", "righe": [["Data", "Chilometri", "Tempo"], ["27/09/2026", 14.69, "4 h"], ["04/10/2026", 2.09, "29 min"], ["08/11/2026", "4,28", "1 h"], ["18/10/2026", 8.39, "2 h"], ["Totale", 29.45, ""]]}]}
CHIEDE = "Mi fai un Excel con una riga per ogni camminata, il giorno e i chilometri? Quelle sotto i cinque chilometri lasciale fuori, che sono le uscite col cane. In fondo il totale."
# ---- che soglia ha detto
for t, atteso in ((CHIEDE, [("<", 5.0, "chilometri")]), ("solo quelle sopra i 100 euro", [("<", 100.0, "euro")]), ("escludi chi ha meno di 3 presenze", [("<", 3.0, "presenze")]), ("togli quelli con piu' di 2 assenze", [(">", 2.0, "assenze")]),
                  ("metti solo le fatture sotto i 50 euro", [(">", 50.0, "euro")]), ("fammi l'elenco delle camminate", []), ("se sono sotto i 5 euro lasciali fuori", []), ("quelle sotto i 5 euro colorale di giallo", []),
                  ("quelle sotto i 5 km e sopra i 20 km lasciale fuori", []), ("non lasciare fuori quelle sotto i 5 km", []), ("Costa meno di 20 euro?", [])):
    ver([x[:3] for x in L.soglie(t)] == atteso, f"soglia: {t[:60]}", L.soglie(t))
# ---- le righe che non ci vanno
st = {}
no = L.fermo(st, CAMMINATE, CHIEDE)
ver(no.startswith("NON CREATO ANCORA") and "04/10/2026 | 2.09" in no and "08/11/2026 | 4,28" in no and "27/09" not in no and "Totale |" not in no, "le due sotto i cinque, e non le altre", no)
ver(L.fermo(st, CAMMINATE, CHIEDE) == "", "ripetuta uguale passa")
a_voci = {"fogli": [{"nome": "Foglio", "righe": [{"Giorno": "1/1", "Km": 9}, {"Giorno": "2/1", "Km": 3}, {"Giorno": "3/1", "Km": 7}]}]}
ver("2/1 | 3" in L.fermo({}, a_voci, CHIEDE), "anche scritte a voci, e «Km» per chilometri", L.fermo({}, a_voci, CHIEDE))
for nome, a, chiesto in (("sono già fuori", {"fogli": [{"nome": "C", "righe": [["Data", "Chilometri"], ["a", 14], ["b", 8], ["c", 5]]}]}, CHIEDE), ("un'altra colonna", {"fogli": [{"nome": "C", "righe": [["Data", "Metri di salita"], ["a", 3], ["b", 8], ["c", 2]]}]}, CHIEDE),
                         ("il foglio di quelle escluse", {"fogli": [{"nome": "Lasciate fuori", "righe": CAMMINATE["fogli"][0]["righe"]}]}, CHIEDE), ("nessuna soglia", CAMMINATE, "fammi l'Excel delle camminate"),
                         ("due colonne di chilometri", {"fogli": [{"nome": "C", "righe": [["Chilometri andata", "Chilometri ritorno"], [3, 8], [9, 8], [7, 8]]}]}, CHIEDE), ("una lettera", {"testo": "Cara Ines, 3 chilometri"}, CHIEDE)):
    ver(L.fermo({}, a, chiesto) == "", f"zitto: {nome}", L.fermo({}, a, chiesto))
# ---- i posti
CORSO = "Per il corso ho dieci posti, e chi porta qualcuno ne occupa due. Mi prepari un Excel con un foglio per chi viene e un altro per chi resta in lista d'attesa?"
foglio = lambda vengono, attesa: {"fogli": [{"nome": "Chi viene", "righe": [{"Nome": n, "Persone": q} for n, q in vengono]}, {"nome": "Lista d'attesa", "righe": [{"Nome": n, "Persone": q} for n, q in attesa]}]}  # noqa: E731
troppi = foglio([("Lidia", 1), ("Marco", 2), ("Ivo", 1), ("Nadia", 1), ("Tullio", 2), ("Bea", 1), ("Silvia", 1), ("Pietro", 1), ("Anna", 2)], [("Omar", 1), ("Ugo", 1)])
no = L.fermo({}, troppi, CORSO)
ver("posti sono 10" in no and "fa 12" in no and "Silvia 1 (fanno 9)" in no, "dodici persone in dieci posti", no)
ver(L.fermo({}, foglio([("Lidia", 1), ("Marco", 2), ("Ivo", 7)], [("Omar", 1), ("Ugo", 1)]), CORSO) == "", "dieci in dieci vanno bene")
ver(L.fermo({}, {"fogli": troppi["fogli"][:1]}, CORSO) == "", "un foglio solo: è l'elenco di tutti")
ver(L.fermo({}, troppi, CORSO.replace("dieci posti", "due sale da dieci posti e una da venti posti")) == "", "due numeri di posti: non si sa quale")
# ---- il telefono che nessuno ha scritto
LETTO = "Lidia Fonti 333 5550711\nMarco Serafini, tel. 333.5550712\nIvo Ravelli +39 333 5550714\nOmar Fadda: mi iscrivo anch'io, a presto"
sa = lambda **altro: {"sul_pc": True, "messages": [{"role": "user", "content": "chi viene?"}, {"role": "tool", "content": LETTO}], "user_message": "chi viene?", **altro}  # noqa: E731
elenco = lambda ultimo: {"fogli": [{"nome": "Chi viene", "righe": [["Nome", "Telefono"], ["Lidia Fonti", "333 5550711"], ["Marco Serafini", "333 5550712"], ["Ivo Ravelli", "3335550714"], ["Omar Fadda", ultimo]]}]}  # noqa: E731
st = sa()
no = T.fermo(st, elenco("333 5550719"))
ver(no.startswith("NON SCRITTO ANCORA") and "333 5550719" in no and "Omar" in no and "5550711" not in no, "il numero inventato si dice, e gli altri no", no)
ver(T.fermo(st, elenco("333 5550719")) == "", "una volta sola")
ver(T.fermo(sa(), elenco("manca")) == "", "«manca» va bene")
ver(T.fermo(sa(foto_allegate=["x"]), elenco("333 5550719")) == "", "con una foto si sta zitti")
ver(T.fermo(sa(user_message="fammi un elenco con numeri finti"), elenco("333 5550719")) == "", "per finta va bene")
ver(T.fermo({"sul_pc": True, "messages": [], "user_message": "x"}, elenco("333 5550719")) == "", "se non ne ha letto nessuno non è un elenco ricopiato")
ver("333 5550719" in T.manca(sa(), "- Lidia — 333 5550711\n- Marco — 333 5550712\n- Omar Fadda — 333 5550719"), "anche nella risposta")
ver(T.manca(sa(), "- Lidia — 333 5550711\n- Marco — 333 5550712\n- Omar Fadda — manca") == "" == T.manca(sa(), "Il totale è 1.234.567,00 e il 12/10/2026 alle 18:30"), "una risposta giusta passa")
# ---- una richiesta intera
pulita()
DOC.mkdir(parents=True, exist_ok=True)
(DOC / "iscritti.txt").write_text(LETTO, encoding="utf-8")
r, volte = jack("Nei Documenti c'è iscritti.txt: mi fai un Excel nei Documenti con nome e telefono di tutti?", [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/iscritti.txt"]}), ("crea_file", {"formato": "excel", "titolo": "Iscritti", **elenco("333 5550719")}),
                                                                                                                     ("crea_file", {"formato": "excel", "titolo": "Iscritti", **elenco("manca")})], "Fatto: il foglio è nei Documenti. Di Omar Fadda manca il telefono.")
ver("Un telefono non si inventa" in str(volte) and (DOC / "Iscritti.xlsx").exists(), "fermato prima di nascere, poi c'è", str(volte)[-700:])
if (DOC / "Iscritti.xlsx").exists():
    import openpyxl
    ver([c.value for c in openpyxl.load_workbook(DOC / "Iscritti.xlsx").worksheets[0]["B"]][-1] == "manca", "e nel foglio c'è «manca»")
# ---- «quelli già venduti non metterceli»
QUADRI = "[Foglio: Quadri]\nNumero | Titolo | Misure | Prezzo | Note\n1 | Il molo | 30 x 40 | 180 | (vuota)\n2 | La casa | 20 x 20 | 90 | venduto a settembre\n3 | Papaveri | 30 x 40 | 190 | esposto a Montalto\n4 | La casa del custode | 30 x 40 | 150 | non ancora venduto\n5 | La bicicletta | 30 x 30 | 140 | Venduto il 12/12\n"
MOSTRA = "Mi serve il catalogo in Word: per ogni quadro il titolo e il prezzo. Quelli già venduti non metterceli."
ver(L.gia_fatti(MOSTRA, [QUADRI]) == ({"La casa": "venduto a settembre", "La bicicletta": "Venduto il 12/12"}, ["Il molo", "Papaveri", "La casa del custode"]), "chi è già venduto lo dice la nota", L.gia_fatti(MOSTRA, [QUADRI]))
for t in ("Il catalogo di tutti i quadri tranne quelli venduti", "Fammi il catalogo; i quadri già venduti lasciali fuori", "Il catalogo, ma non quelli già venduti"):
    ver(set(L.gia_fatti(t, [QUADRI])[0]) == {"La casa", "La bicicletta"}, t, L.gia_fatti(t, [QUADRI]))
for t in ("Fammi il catalogo dei quadri venduti", "I quadri non venduti lasciali fuori", "Quelli già incorniciati non metterceli", "Non lasciare fuori quelli venduti", "Il catalogo che ho stampato non mi piace, rifallo"):
    ver(L.gia_fatti(t, [QUADRI]) == ({}, []), f"zitto: {t}", L.gia_fatti(t, [QUADRI]))
ver(set(L.gia_fatti("Scrivi a tutti, tranne quelli che hanno pagato", ["Nome | Quota | Pagato\nAda Neri | 20 | sì\nUgo Bini | 20 | no\nIda Poli | 20 | (vuota)\n"])[0]) == {"Ada Neri"}, "una colonna sì e no")
st = {"documenti_letti": {"quadri.xlsx": QUADRI}}
catalogo = lambda *tt: {"formato": "word", "titolo": "Catalogo", "sezioni": [{"titolo": "Catalogo", "testo": "\n".join(f"Titolo: {x} — Prezzo: 100" for x in tt)}]}  # noqa: E731
no = L.fermo(st, catalogo("Il molo", "Papaveri", "La casa del custode", "La bicicletta"), MOSTRA)
ver("«La bicicletta»" in no and "«La casa» (" not in no and "sono 3" in no, "la bicicletta è venduta, e «La casa del custode» non è «La casa»", no)
ver(L.fermo(st, catalogo("Il molo", "La bicicletta", "Papaveri"), MOSTRA) == "", "una volta sola")
ver(L.fermo({"documenti_letti": {"q": QUADRI}}, catalogo("Il molo", "Papaveri", "La casa del custode"), MOSTRA) == "", "quello giusto passa")
ver(L.fermo({"documenti_letti": {"q": QUADRI}}, {"formato": "word", "sezioni": [{"testo": "Ricevuta per La bicicletta, 140 euro"}]}, MOSTRA) == "", "un altro documento che ne nomina uno passa")
# ---- lo stesso documento salvato due volte
from app import letto_due_volte as D  # noqa: E402
lungo = "Camminata del 27 settembre, 14,69 chilometri, partenza alle 7:40 dal parcheggio e ritorno alle 11:52 passando dal rifugio. " * 2
st = {}
ver(D.nota(st, {"Documenti/a.gpx": lungo}) == "" and "«a (1).gpx» e' uguale parola per parola a «a.gpx»" in D.nota(st, {"Documenti/a (1).gpx": lungo.replace(" ", "  ")}), "uno alla volta se ne accorge")
ver(D.nota(st, {"Documenti/a.gpx": lungo}) == "", "riletto lo stesso file: niente")
ver(D.nota({}, {"a.txt": "modulo vuoto", "b.txt": "modulo vuoto"}) == "", "due cose corte non contano")
ver(D.nota({}, {"a.txt": lungo, "b.txt": lungo + " anche il 28"}) == "", "diverse di poco: sono due")
ver(D.nota({"fatti_pc": [("pc_file_cambia", {}, "Copiato a.txt in Documenti: b.txt")]}, {"a.txt": lungo, "b.txt": lungo}) == "", "la copia che ha fatto Jack non si dice")
pulita()
DOC.mkdir(parents=True, exist_ok=True)
for n in ("gita.txt", "gita (1).txt", "altra.txt"):
    (DOC / n).write_text(lungo if "altra" not in n else lungo.replace("27", "28"), encoding="utf-8")
_, volte = jack("Nei Documenti ci sono gita.txt, gita (1).txt e altra.txt: quanti chilometri ho fatto in tutto?", [("pc_file_leggi", {"azione": "leggi", "file": [f"Documenti/{n}"]}) for n in ("gita.txt", "gita (1).txt", "altra.txt")], "29,38 chilometri in due gite; una è salvata due volte.")
ver(str(volte).count("salvata due volte. In un elenco") >= 1 and "«altra.txt» e' uguale" not in str(volte), "in una richiesta intera l'AI lo sa", str(volte)[-600:])
# ---- dove va il foglio
for t, dove in (("Le mail me le sono salvate nei Download, nella cartella mail corso. Mi prepari un Excel nei Documenti?", "Documenti"), ("Le ricevute sono messe nei Download. Fammi un Excel sul desktop con i totali", "Desktop"), ("Fammi un riassunto e salvalo nei Download", "Download"),
                ("Gli appunti sono questi: salvali nei Documenti", "Documenti"), ("Le foto che sono state salvate nei Download mettile in un PDF sul desktop", "Desktop")):
    ver(lavoro_pc.cartella_chiesta(t) == dove, f"{dove}: {t[:60]}", lavoro_pc.cartella_chiesta(t))
t0 = time.thread_time()
for z in ("sotto i 5 " * 20000, "ho 10 posti " * 20000, "quelle " * 50000, "333 5550711 " * 15000, "sono salvate " * 20000):
    L.soglie(z), L.gia_fatti(z + " lasciali fuori quelli venduti " + z, [QUADRI]), L.gia_fatti(MOSTRA, [QUADRI * 2000]), L._troppe_persone(z, L.tabelle(troppi)), T.manca(sa(), z), lavoro_pc.cartella_chiesta(z)
ver(time.thread_time() - t0 < 5, "i testi enormi non li fermano", time.thread_time() - t0)
fine()
