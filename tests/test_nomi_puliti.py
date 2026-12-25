"""«Togli il numero davanti, la scritta DEF in fondo e tutte quelle lineette basse»: l'AI faceva «la_sera_sul_lago.mp3» e diceva che le lineette erano sparite (app/nomi_puliti.py, 25/12/2026)."""
from casa_finta import CHIESTE, SC, fine, leggi, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

import time

from app import nomi_puliti as N

CANTI = ("Sul dekstop c'è la cartella Canti con le registrazioni per il coro, ma i nomi sono orrendi. Togli il numero davanti, la scritta DEF in fondo e tutte quelle lineette basse: deve restare solo il titolo del canto.")
VECCHI = ["01_la_sera_sul_lago_DEF.mp3", "02_stella_del_nord_DEF.mp3", "05_7_note_per_anna_DEF.mp3", "10_99_lanterne_DEF.mp3", "scaletta concerto.txt"]
GIUSTI = {"la sera sul lago.mp3", "stella del nord.mp3", "7 note per anna.mp3", "99 lanterne.mp3", "scaletta concerto.txt"}


def cartella(nomi=VECCHI, dove="Canti"):
    pulita()
    d = SC / dove
    d.mkdir(parents=True)
    for i, n in enumerate(nomi):
        (d / n).write_bytes(b"x" * (i + 1))
    return d


def nomi(d):
    return {p.name for p in d.iterdir()}


# ---- i nomi come li faceva l'AI: con dentro ancora le lineette
d = cartella()
s = stato(CANTI)
r = leggi(s, azione="elenca", cartella="Desktop/Canti")
ver("I NOMI NUOVI li ha gia' fatti l'app" in r and '"7 note per anna.mp3"' in r and '"99 lanterne.mp3"' in r and "scaletta concerto.txt" not in r.split("I NOMI NUOVI")[1], "sotto l'elenco la chiamata coi nomi giusti", r)
ver(s.get("da_fare_lei") and s["da_fare_lei"][0][1]["azione"] == "rinomina", "e se l'AI chiude senza farla la fa l'app", s.get("da_fare_lei"))
r = usa(s, azione="rinomina", cartella="Desktop/Canti", file=VECCHI[:4], nomi=["la_sera_sul_lago.mp3", "stella_del_nord.mp3", "note_per_anna.mp3", "lanterne.mp3"])
ver(nomi(d) == GIUSTI and "I nomi li ha fatti l'app" in r and "I tuoi non andavano bene" in r, "nella cartella ci sono i nomi giusti, coi titoli che hanno un numero loro", (r, nomi(d)))
ver(N.manca(s, "Ho rinominato tutti i canti.", CANTI) == "", "e alla fine non manca niente")
r = usa(s, azione="rinomina", cartella="Desktop/Canti", file=["*"], nomi=["{n}"]) if False else ""
r = leggi(s, azione="elenca", cartella="Desktop/Canti")
ver("I NOMI NUOVI" not in r, "guardati di nuovo, sono gia' a posto: «7 note per anna» tiene il suo 7", r)
s2 = stato(CANTI)
ver("I NOMI NUOVI" not in leggi(s2, azione="elenca", cartella="Desktop/Canti"), "anche in un'altra richiesta")

# ---- solo alcuni, o col jolly, o senza nomi
for a in ({"file": VECCHI[:1], "nomi": ["la_sera_sul_lago.mp3"]}, {"file": ["*"], "nomi": ["{n}"]}, {"file": ["*.mp3"]}, {"file": ["Desktop/Canti/" + VECCHI[1]], "nomi": ["Stella del nord.mp3"]}):
    d = cartella()
    s = stato(CANTI)
    r = usa(s, azione="rinomina", **({"cartella": "Desktop/Canti"} if "/" not in a["file"][0] else {}), **a)
    ver({x.lower() for x in nomi(d)} == GIUSTI, f"tutti in una volta: {a}", (r, nomi(d)))
d = cartella()
r = usa(stato(CANTI), azione="rinomina", cartella="Desktop/Canti", file=VECCHI[:4], nomi=["La sera sul lago.mp3", "Stella del nord.mp3", "7 note per Anna.mp3", "99 lanterne.mp3"])
ver(nomi(d) == {"La sera sul lago.mp3", "Stella del nord.mp3", "7 note per Anna.mp3", "99 lanterne.mp3", "scaletta concerto.txt"} and "I tuoi non" not in r, "i suoi, giusti e con la maiuscola, vanno bene", (r, nomi(d)))

# ---- ha finito lasciandone indietro
d = cartella()
s = stato(CANTI)
leggi(s, azione="elenca", cartella="Desktop/Canti")
no = N.manca(s, "Fatto: ho tolto numeri e lineette basse.", CANTI)
ver("ci sono ancora 4 nomi" in no and '"99 lanterne.mp3"' in no and "pc_file_cambia {" in no, "sta per dire fatto, e non e' vero", no)

# ---- altre cartelle, altre parole
CASI = [
    ("Ripulisci i nomi delle foto in Desktop/Gita: via IMG_, via la data e niente trattini", "Gita", ["IMG_2026-08-12_lago-grande.jpg", "IMG_2026-08-13_rifugio.jpg", "mappa.pdf"], {"lago grande.jpg", "rifugio.jpg", "mappa.pdf"}),
    ("Nella cartella Scansioni sul desktop togli dai nomi «copia di» e il (1)", "Scansioni", ["Copia di contratto.pdf", "polizza (1).pdf", "Copia di referto (2).pdf", "1984.pdf"], {"contratto.pdf", "polizza.pdf", "referto.pdf", "1984.pdf"}),
    ("Rename the songs in Desktop/Songs so that only the title is left: no track number, no \"LIVE\", spaces instead of underscores", "Songs", ["01 - blue_river LIVE.mp3", "02 - 4_seasons LIVE.mp3", "03 - home.mp3"], {"blue river.mp3", "4 seasons.mp3", "home.mp3"}),
    ("I nomi dei file nella cartella Verbali sul desktop sono tutti in maiuscolo: togli il maiuscolo e metti gli spazi al posto degli underscore", "Verbali", ["VERBALE_DI_MARZO.docx", "VERBALE_DI_APRILE.docx", "nota.txt"], {"Verbale di marzo.docx", "Verbale di aprile.docx", "nota.txt"}),
    ("Togli il numero davanti ai nomi dei file in Desktop/Ricette", "Ricette", ["1. torta.txt", "2. crostata.txt", "3. 4 quarti.txt"], {"torta.txt", "crostata.txt", "4 quarti.txt"}),
    ("Togli il numero davanti ai nomi dei file in Desktop/Libri", "Libri", ["100 passi.pdf", "il lago.pdf", "la valle.pdf", "stelle.pdf"], {"100 passi.pdf", "il lago.pdf", "la valle.pdf", "stelle.pdf"}),
    ("Togli dai nomi in Desktop/Moduli gli spazi doppi e la parola BOZZA", "Moduli", ["richiesta  ferie BOZZA.docx", "BOZZA permesso.docx", "bozzetto.png"], {"richiesta ferie.docx", "permesso.docx", "bozzetto.png"}),
]
for chiesto, dove, prima, dopo in CASI:
    d = cartella(prima, dove)
    s = stato(chiesto)
    r = leggi(s, azione="elenca", cartella=f"Desktop/{dove}")
    pronte = s.get("da_fare_lei") or []
    if pronte:
        r = usa(s, pronte[0][0], **pronte[0][1])
    ver(nomi(d) == dopo, f"«{chiesto[:80]}»", (r, nomi(d)))

# ---- c'e' anche altro da fare: i nomi li fa l'AI, e si guarda solo che non ci sia rimasto quello che andava tolto
ANCHE = "Nella cartella Canti sul desktop togli dai nomi il numero davanti e le lineette basse, e metti in fondo il nome del coro, Verdolini"
d = cartella(VECCHI[:2])
s = stato(ANCHE)
ver("I NOMI NUOVI" not in leggi(s, azione="elenca", cartella="Desktop/Canti"), "niente chiamata pronta: c'e' un pezzo che l'app non sa fare")
r = usa(s, azione="rinomina", cartella="Desktop/Canti", file=VECCHI[:2], nomi=["la_sera_sul_lago_DEF Verdolini.mp3", "02 stella del nord DEF Verdolini.mp3"])
ver(r.startswith("NON RINOMINATO") and "«_»" in r and "il numero 02 davanti" in r and nomi(d) == set(VECCHI[:2]), "le lineette e il numero sono rimasti: si dice", r)
r = usa(s, azione="rinomina", cartella="Desktop/Canti", file=VECCHI[:2], nomi=["la sera sul lago DEF Verdolini.mp3", "stella del nord DEF Verdolini.mp3"])
ver(nomi(d) == {"la sera sul lago DEF Verdolini.mp3", "stella del nord DEF Verdolini.mp3"}, "coi nomi giusti passa", r)

d = cartella(["1_sera.txt", "2_alba.txt"])
r = usa(stato("Nella cartella Canti sul desktop togli dai nomi il numero vecchio davanti e le lineette basse, e rinumerali come ti sembra meglio per il concerto"), azione="rinomina", cartella="Desktop/Canti", file=["1_sera.txt", "2_alba.txt"], nomi=["1 sera.txt", "2 alba.txt"])
ver(nomi(d) == {"1 sera.txt", "2 alba.txt"}, "rinumerati: il primo e' ancora l'1, e non e' uno sbaglio", r)

# ---- come lo dicono gli altri: (richiesta, nome di adesso, nome giusto, lo fa tutto l'app)
for detto, vecchio, giusto, tutto in (
        ("Puoi ripulire i nomi degli mp3 in Canti? Non voglio più né il numero né gli underscore né DEF", "05_7_note_per_anna_DEF.mp3", "7 note per anna.mp3", True),
        ("Quando rinomini i file non togliere il numero davanti, togli solo DEF", "01_sera_DEF.mp3", "01_sera.mp3", True), ("Rinomina i file: togli DEF ma non toccare il numero", "01_sera_DEF.mp3", "01_sera.mp3", True),
        ("Rinomina le bollette, non voglio perdere la data ma togli la parola scansione", "2026-01-03 scansione luce.pdf", "2026-01-03 luce.pdf", True), ("I don't want the numbers in the file names", "01 sera.mp3", "sera.mp3", True),
        ("Nella cartella Musica i nomi dei file hanno i punti al posto degli spazi: sistemali", "la.sera.sul.lago.mp3", "la sera sul lago.mp3", True), ("Rename the files: they have underscores instead of spaces, fix them", "la_sera.mp3", "la sera.mp3", True),
        ("Nei nomi dei file metti i trattini bassi al posto degli spazi", "la sera.mp3", "la_sera.mp3", True), ("Rinomina tutto senza spazi, con i trattini bassi", "bolletta luce.pdf", "bolletta_luce.pdf", True),
        ("Cambia i nomi dei file: tutto minuscolo e senza spazi", "Bolletta Luce.pdf", "bolletta_luce.pdf", False), ("Rinomina tutti i file in minuscolo", "VERBALE.docx", "verbale.docx", True),
        ("Dai titoli delle canzoni togli quello che c'è tra parentesi", "Azzurra (live).mp3", "Azzurra.mp3", True), ("Remove everything in brackets from the file names", "Other [demo].mp3", "Other.mp3", True),
        ("I nomi dei file finiscono tutti con _finale_v2: toglilo", "tesi_finale_v2.docx", "tesi.docx", True), ("I nomi dei file hanno tutti davanti la scritta old: levala", "old_note.txt", "note.txt", True)):
    g = N.regole(detto)
    ver(g and N.pulito(vecchio, g, N.serie([vecchio], g)) == giusto and g["tutto"] is tutto, f"«{detto[:70]}»: {giusto}", g and (N.pulito(vecchio, g, N.serie([vecchio], g)), N.in_breve(g), g["tutto"]))
d = cartella(["Bolletta Luce.pdf", "Bolletta Gas.pdf"], "Bollette")
SENZA = "Nella cartella Bollette sul desktop cambia i nomi dei file: tutto minuscolo e senza spazi"
r = usa(stato(SENZA), azione="rinomina", cartella="Desktop/Bollette", file=["Bolletta Luce.pdf", "Bolletta Gas.pdf"], nomi=["bolletta luce.pdf", "bolletta gas.pdf"])
ver(r.startswith("NON RINOMINATO") and "degli spazi" in r and "bolletta_luce.pdf" in r, "senza spazi: se ci sono ancora si ferma", r)
r = usa(stato(SENZA), azione="rinomina", cartella="Desktop/Bollette", file=["Bolletta Luce.pdf", "Bolletta Gas.pdf"], nomi=["bollettaluce.pdf", "bollettagas.pdf"])
ver(nomi(d) == {"bollettaluce.pdf", "bollettagas.pdf"}, "che cosa ci va al loro posto lo decide l'AI", (r, nomi(d)))

ver(N.regole("I nomi dei file sono in un ordine che non si capisce niente, perché cominciano con «verbale» e la data è scritta in fondo") is None, "«non si capisce niente» non toglie niente")
d = cartella(["01_sera_DEF.mp3", "02_alba_DEF.mp3"])
s = stato("Nella cartella Canti sul desktop togli dai nomi la scritta DEF e aggiungi il nome del coro")
r = [usa(s, azione="rinomina", cartella="Desktop/Canti", file=["01_sera_DEF.mp3", "02_alba_DEF.mp3"], nomi=["01_sera_DEF Coro.mp3", "02_alba_DEF Coro.mp3"]) for _ in range(3)]
ver([x.startswith("NON RINOMINATO") for x in r] == [True, True, False], "due volte si ferma, poi decide l'AI: mai un blocco per sempre", r)

# ---- le cartelle, e non i file che ci sono in mezzo
CLIENTI = "Nella cartella Clienti sul desktop togli la scritta OLD e le lineette basse dai nomi delle cartelle"
for giro in ("i nomi li fa l'app", "l'AI ne lascia dentro un pezzo"):
    d = cartella(["OLD_elenco.txt"], "Clienti")
    for n in ("OLD_Verdolini_srl", "OLD_Bar_Aurora", "Nuovi"):
        (d / n).mkdir()
        (d / n / "x.txt").write_bytes(b"x")
    s = stato(CLIENTI)
    r = leggi(s, azione="elenca", cartella="Desktop/Clienti")
    ver('"OLD_Verdolini_srl"' in r and "2 nomi" in r and "elenco.txt" not in r.partition("I NOMI NUOVI")[2], f"cartelle, {giro}: la chiamata pronta", r)
    r = usa(s, azione="rinomina", cartella="Desktop/Clienti", **({"file": ["OLD_Verdolini_srl", "OLD_Bar_Aurora"], "nomi": ["Verdolini srl", "Bar Aurora"]} if giro.startswith("i nomi") else {"file": ["OLD_Verdolini_srl", "OLD_Bar_Aurora"], "nomi": ["Verdolini_srl", "Bar_Aurora"]}))
    ver(nomi(d) == {"Verdolini srl", "Bar Aurora", "Nuovi", "OLD_elenco.txt"} and N.manca(s, "Fatto.", CLIENTI) == "", f"cartelle, {giro}: cambiano solo quelle", (r, nomi(d)))
for detto in ("Rename the folders in Clienti: remove the word OLD", "Le cartelle di Clienti hanno tutte davanti OLD_: toglilo", "Rinomina tutte le cartelle togliendo la scritta OLD"):
    ver(N._CARTELLE.search(detto), f"parla delle cartelle: «{detto}»")
for detto in (CANTI, "Nelle cartelle Canti e Prove togli il numero dai nomi dei file", "Rinomina i file della cartella Canti senza il numero", "Rename the files in the folder Songs"):
    ver(not N._CARTELLE.search(detto), f"parla dei file: «{detto}»")

# ---- non c'entra
for chiesto, a in (("Rinomina le foto della cartella Canti in Sardegna 1, Sardegna 2 e così via", {"file": VECCHI[:2], "nomi": ["Sardegna 1.mp3", "Sardegna 2.mp3"]}),
                   ("Rinomina 01_la_sera_sul_lago_DEF.mp3 in canto_della_sera.mp3", {"file": VECCHI[:1], "nomi": ["canto_della_sera.mp3"]})):
    d = cartella(VECCHI[:2])
    r = usa(stato(chiesto), azione="rinomina", cartella="Desktop/Canti", **a)
    ver(set(a["nomi"]) <= nomi(d), f"passa com'e': «{chiesto[:70]}»", (r, nomi(d)))
d = cartella(VECCHI[:2])
r = leggi(stato("Nel foglio soci.xlsx togli i trattini dai nomi. È nella cartella Canti"), azione="elenca", cartella="Desktop/Canti")
ver("I NOMI NUOVI" not in r, "i nomi dentro a un foglio non sono quelli dei file", r)
d = cartella(["01_sera.mp3", "02_sera.mp3", "03_alba.mp3"])
s = stato("Togli il numero davanti ai nomi in Desktop/Canti")
r = leggi(s, azione="elenca", cartella="Desktop/Canti")
ver('"_sera.mp3"' not in r and "«sera.mp3»" in r and "chiedi all'utente" in r and '"nomi": ["alba.mp3"]' in r, "due finirebbero con lo stesso nome: si chiede", r)
r = usa(s, azione="rinomina", cartella="Desktop/Canti", file=["*"])
ver(nomi(d) == {"01_sera.mp3", "02_sera.mp3", "alba.mp3"} and "chiedi" in r.lower(), "e intanto si fanno gli altri", (r, nomi(d)))
for storto in (None, 5, "", "nomi " * 3000, "togli dai nomi " + "«" * 500):
    t = time.time()
    N.regole(storto), N.pronta({}, storto, "x"), N.manca({}, storto, storto), N.sistema({}, storto, {"file": [None], "nomi": None})
    ver(time.time() - t < 1.5, f"dati storti: {str(storto)[:20]!r}", time.time() - t)
fine()
