"""Un messaggio corto che parla d'altro non si porta dietro la richiesta di prima (1/1/2027): «aggiungi il sale alla lista», «Aggiunto», «dimmi una barzelletta», e sotto la barzelletta usciva «Ho solo guardato, sul computer
non ho cambiato niente». E quello a cui manca un pezzo resta un seguito, com'era."""
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
from casa_finta import DOC, SC, fine, jack, pulita, ver  # noqa: E402

from app import cambia_discorso as C  # noqa: E402
from app import estranei  # noqa: E402

SALE = [("user", "aggiungi il sale alla lista.txt nei documenti"), ("assistant", "Aggiunto il sale: la lista adesso ha latte, pane, uova e sale.")]
CARTELLA = [("user", "crea una cartella Viaggio sul desktop"), ("assistant", "La cartella «Viaggio» è sul desktop.")]
TURNI = [("user", "chi c'è al banco il 6 gennaio mattina? sta in turni.xlsx nei documenti"), ("assistant", "Ugo.")]
DIARIO = [("user", "il 3 gennaio nel diario non ho letto un libro, ho guardato un film"), ("assistant", "Corretto: il 3 gennaio adesso dice «guardato un film».")]
MUSEO = [("user", "aggiungi al programma di domani una visita al museo"), ("assistant", "Ho aggiunto la visita al museo alle 16.")]
SUOLE = [("user", "quanto costa rifare le suole? guarda listino.xlsx"), ("assistant", "Rifare le suole costa 18 €.")]
AVVISO = [("user", "scrivi in fondo ad avviso.docx che la riunione è alle 21"), ("assistant", "Scritto in fondo: la riunione è alle 21.")]
VERBALE = [("user", "riassumimi il verbale che ho nei documenti"), ("assistant", "Ada, Ugo e Lea rifanno il tetto entro marzo. Ugo chiama la ditta. Prossima riunione il 20 gennaio.")]
QUALE = [("user", "segna che Conti ha pagato in soci.xlsx"), ("assistant", "Quale Conti? C'è Paolo e c'è Rita.")]
VUOI = [("user", "fammi un riassunto del verbale"), ("assistant", "Ecco il riassunto: il tetto si rifà entro marzo. Vuoi che lo salvi in un file Word?")]
HOTEL = [("user", "cerca un albergo a Rimini per sabato"), ("assistant", "L'Hotel Aurora costa 80 € a notte.")]

# Cose nuove: la richiesta di prima non c'entra piu'.
for prima, detto in (
        (SALE, "dimmi una barzelletta"), (SALE, "qual è la scorciatoia per salvare?"), (SALE, "che cosa ho nei documenti?"), (SALE, "quanto manca a Pasqua?"), (SALE, "che cosa c'è nella lista?"), (SALE, "ok, dimmi una barzelletta"),
        (SALE, "grazie! che ore sono a Tokyo?"), (SALE, "raccontami una storia di pirati"), (SALE, "consigliami un film di paura"), (SALE, "come si cuoce il farro?"), (SALE, "in soci.xlsx quanti hanno pagato?"), (SALE, "chi ha vinto il mondiale 2006?"),
        (SALE, "scrivimi gli auguri per Ada"), (SALE, "converti 5 miglia in chilometri"), (SALE, "no lascia stare, faccio io"), (SALE, "perfetto, adesso spiegami le frazioni"), (SALE, "quanto fa 15 per 12?"), (CARTELLA, "come si chiama la capitale del Perù?"),
        (CARTELLA, "cancella l'uovo dalla lista.txt"), (VERBALE, "dimmi un proverbio sulla pazienza"), (QUALE, "che tempo fa a Lecce domani?"), (VERBALE, "quante pagine ha la Divina Commedia?"), (SALE, "non ho capito"), (SUOLE, "non ho capito"), (TURNI, "ho litigato con mia sorella"), (TURNI, "sei meglio tu o un commercialista?"), (DIARIO, "in soci.xlsx quanti hanno pagato?"), (VERBALE, "sistemami questa frase per il verbale: la cena si fa sabato e ognuno porta una cosa"), (VERBALE, "traduci questo messaggio in inglese: arrivo alle 8"), (MUSEO, "che cosa ho nei documenti?"), (SUOLE, "in che senso?"), (AVVISO, "si scrive un po' o un pò?"), (SALE, "in che senso?"), (SALE, "bravo!"), (SALE, "hai cancellato qualcosa?"), (SALE, "che cosa hai fatto?"), (SALE, "quanto fa il 22% di 350?"), (SALE, "tell me a joke"), (SALE, "what's the capital of Peru?")):
    ver(not estranei._continua({"detti_prima": prima}, detto), f"parla d'altro: «{detto}»", C.si_capisce(detto))
for detto in ("aggiungi questa frase in fondo: la cena si fa sabato", "traduci questo testo in inglese", "metti questa riga nel verbale: la cena si fa sabato"):
    ver(not C.nuovo(detto, VERBALE), f"parla ancora del verbale: «{detto}»", C.si_capisce(detto))
# Seguiti: manca un pezzo, o risponde a Jack.
for prima, detto in (
        (SALE, "togli il pane"), (SALE, "anche l'olio"), (SALE, "sì"), (SALE, "ok fallo"), (SALE, "e il burro"), (SALE, "l'hai fatto?"), (SALE, "sei sicuro?"), (SALE, "metti anche lo zucchero"), (SALE, "anzi no, toglilo"), (SALE, "aggiungi il burro"),
        (CARTELLA, "anzi chiamala Vacanze"), (CARTELLA, "cancellala"), (CARTELLA, "spostala nei documenti"), (CARTELLA, "mettici le foto"), (VERBALE, "fammi un riassunto più corto"), (VERBALE, "in inglese"), (VERBALE, "fammi una tabella"), (TURNI, "ho sbagliato, volevo il 7"), (TURNI, "ho bisogno anche del pomeriggio"), (TURNI, "e il 7 chi c'è?"), (HOTEL, "siamo in due adulti"), (HOTEL, "ho un cane piccolo"),
        (VERBALE, "salvalo in un file word"), (VERBALE, "chi chiama la ditta?"), (VERBALE, "quand'è la prossima riunione?"), (QUALE, "Paolo"), (QUALE, "quello dell'interno 11"), (QUALE, "la seconda"), (QUALE, "scrivi Paolo"), (QUALE, "dimmi Rita Conti"),
        (VUOI, "sì, sul desktop"), (VUOI, "sì, scrivimi il file Word"), (VUOI, "va bene"), (HOTEL, "quanto costa la doppia?"), (HOTEL, "a che ora chiude la reception?"), (SALE, "a che ora chiude"), (HOTEL, "e a Riccione?"), (HOTEL, "un altro più economico"), (SALE, "non funziona"), (SALE, "non lo vedo"), (QUALE, "non ho capito"), (VERBALE, "non ho capito"), (VERBALE, "di nuovo"), (VERBALE, "più corto")):
    ver(estranei._continua({"detti_prima": prima}, detto), f"resta un seguito: «{detto}»", C.si_capisce(detto))
# Un lavoro coi file e poi una domanda qualunque: niente controlli dei file. In un sito o in un programma si continua.
for prima, detto, fuori in ((SALE, "se compro 3 magliette a 12 euro l'una quanto spendo?", True), (SALE, "nella tabella degli elementi il ferro che numero ha?", True), (SALE, "vado dal dottore o aspetto domani? ho 37 e mezzo", True),
                            (SALE, "quanto costa stampare un pdf di 20 pagine in copisteria?", True), (SALE, "aggiungi le olive alla lista: pane, uova", True), (SALE, "togli dalla lista il latte: pane, latte, uova", True), (SALE, "metti al presente: sono partito", True),
                            (SALE, "aggiungi alla lista: olive, capperi", False), (SALE, "aggiungi due prodotti alla lista: olive, capperi", False), (SALE, "aggiungi i prodotti alla lista: olive, capperi", False), (SALE, "metti il burro in lista.txt", False),
                            (HOTEL, "c'è il parcheggio custodito?", False), (HOTEL, "quanto costa la camera doppia?", False)):
    ver(C.fuori_dal_pc(detto, [{"role": r, "content": t} for r, t in prima]) == fuori, f"{'fuori dal PC' if fuori else 'ancora sul PC'}: «{detto}»", C.si_capisce(detto))
# Dopo «un'altra», la richiesta vera e' l'ultima che si capiva da sola.
ver(estranei._richiesta_vera([*SALE, ("user", "dimmi una barzelletta"), ("assistant", "«Ho troppi problemi».")]) == "dimmi una barzelletta", "«un'altra»: un'altra barzelletta, non altro sale")
ver(estranei._richiesta_vera([*SALE, ("user", "ho mal di testa da stamattina"), ("assistant", "Hai anche febbre?"), ("user", "no"), ("assistant", "Bevi e riposa.")]) == "ho mal di testa da stamattina", "un discorso nuovo, raccontato: quello di prima e' chiuso")
ver(estranei._richiesta_vera([*QUALE, ("user", "quello dell'interno 11"), ("assistant", "Lo segno adesso?")]).startswith("segna che Conti"), "una risposta a Jack non e' una richiesta nuova")
# Tutto il giro.
pulita()
(DOC / "lista.txt").write_text("latte\npane\n", encoding="utf-8")
prima = [{"role": "user" if r == "user" else "assistant", "content": t} for r, t in SALE]
for detto, risposta in (("dimmi una barzelletta", "Un libro di matematica dice a un altro: «Ho troppi problemi»."), ("grazie!", "Di niente!"), ("se compro 3 magliette a 12 euro l'una quanto spendo?", "Spendi 36 €.")):
    r, volte = jack(detto, *[risposta] * 4, prima=prima)
    ver(r["reply"].strip() == risposta and len(volte) == 1, f"la risposta resta com'e': «{detto}»", (len(volte), r["reply"]))
# Ricontrollo dell'1/1/2027: «Dimmi come lo chiamo.» e' una domanda anche senza il punto, e dopo «sì» la richiesta vera e' ancora lo zip.
IN_CHAT = lambda *x: [{"role": "user" if i % 2 == 0 else "assistant", "content": s} for i, s in enumerate(x)]  # noqa: E731
for testo_jack, risposta_sua in (("Dimmi come lo chiamo.", "il nome giusto è Gaeta"), ("Prima dimmi se ti serve una copia.", "una copia ce l'ha Marta"), ("Mi serve il nome della cartella.", "la cartella giusta è Condominio"), ("Ho bisogno di sapere in quale formato.", "il formato giusto è quello vecchio")):
    ver(not C.racconta(risposta_sua, testo_jack), f"risponde a «{testo_jack}»")
(SC / "foto").mkdir(exist_ok=True)
for n in ("a.jpg", "b.jpg"):
    (SC / "foto" / n).write_bytes(b"\xff\xd8x")
for n in ("mare.mp4", "sole.mp4"):
    (SC / "foto" / n).write_bytes(b"video")
ZIP = lambda *f, dove: [("pc_file_cambia", {"azione": "comprimi", "file": list(f), "in": dove})]  # noqa: E731
r, volte = jack("sì", ZIP("Desktop/foto", dove="Desktop/Gaeta.zip"), *["Ho fatto lo zip: «Gaeta.zip» è sul Desktop."] * 3, prima=IN_CHAT("Fammi uno zip della cartella foto che sta sul Desktop", "Dimmi come lo chiamo.", "il nome giusto è Gaeta", "D'accordo. Procedo?"))
ver((SC / "Gaeta.zip").is_file() and "Attenzione" not in r["reply"], "lo zip chiesto tre messaggi prima si fa", (r["reply"][-200:], [str(m.get("content"))[:200] for m in volte[-1] if m.get("role") == "tool"]))
r, volte = jack("aggiungi i video: mare.mp4, sole.mp4", ZIP("Desktop/foto/a.jpg", "Desktop/foto/b.jpg", "Desktop/foto/mare.mp4", "Desktop/foto/sole.mp4", dove="Desktop/Tutto.zip"), *["Ho rifatto lo zip: «Tutto.zip» è sul Desktop, coi due video."] * 3,
                prima=IN_CHAT("Fammi uno zip delle foto a.jpg e b.jpg, nella cartella foto sul Desktop", "Fatto: «Foto.zip» è sul Desktop."))
ver((SC / "Tutto.zip").is_file(), "«aggiungi i video: …»: allo zip di prima", [str(m.get("content"))[:200] for m in volte[-1] if m.get("role") == "tool"])
for detto, che in (("aggiungi il totale in spese.xlsx", "file"), ("aggiungi le foto: tramonto, alba", ""), ("unisci a.pdf e b.pdf", "file"), ("togli la riga 3 da soci.csv", "file"), ("aggiungi anche mare.mp4", "")):
    ver(C.si_capisce(detto) == che, f"«{detto}»", C.si_capisce(detto))
# I lavori su curriculum, menu e diari mescolati nelle chat lunghe (1/1/2027): quattro legami sbagliati
BENZINA = [("user", "in spese casa.xlsx la benzina era 45 euro, non 40. dimmi anche quanto viene il totale"), ("assistant", "Corretta: la benzina è 45 €. Il totale delle spese viene 76,40 €.")]
FILE = [("user", "quanti file ho nei documenti?"), ("assistant", "Ne hai quattro: un avviso, una lista e due fogli.")]
MEDIA = [("user", "media delle spese in spese casa.xlsx nei documenti"), ("assistant", "20,60 € a spesa.")]
MENU = [("user", "aggiungi mercoledì al menu settimana: minestrone e sogliola"), ("assistant", "Aggiunto il mercoledì: minestrone e sogliola.")]
for prima, detto in ((BENZINA, "in soci.xlsx quanti hanno pagato?"), (FILE, "quanto costi?"), (FILE, "come ti chiami?"), (MEDIA, "nel curriculum Nora togli la trattoria"), (MEDIA, "aggiungi la zuppa al menu di martedì"), (SALE, "che sai fare?")):
    ver(not estranei._continua({"detti_prima": prima}, detto), f"parla d'altro: «{detto}»", C.si_capisce(detto))
for prima, detto in ((MENU, "nel menu togli il minestrone"), (MENU, "e quanto costano?"), (FILE, "come si chiamano?"), (VERBALE, "nel verbale aggiungi il tetto"), (MEDIA, "togli la benzina")):
    ver(estranei._continua({"detti_prima": prima}, detto), f"e' un seguito: «{detto}»", C.si_capisce(detto))
ver(not C.fuori_dal_pc("nel curriculum Nora togli la trattoria", [{"role": "user", "content": MEDIA[0][1]}, {"role": "assistant", "content": MEDIA[1][1]}]), "e resta un lavoro sul computer")
from app import documento_detto as DD, mai_cercato  # noqa: E402

CV = frozenset({"traina", "tratto", "lago", "ingles", "base", "latina", "panifi"})
ver(DD._altrove("Documenti/curriculum Nora.docx", "butta la foto del lago che sta nei download") and not DD._altrove("Documenti/curriculum Nora.docx", "nel curriculum nei documenti togli il lago") and not DD._altrove("foto/a.docx", "sta nei download"), "sta in un altro posto")
ver(DD._un_altro_ancora("Documenti/curriculum Nora.docx", CV, "traduci in inglese il verbale nei documenti") and not DD._un_altro_ancora("Documenti/doc1.docx", CV | {"verbal"}, "traduci il verbale") and not DD._un_altro_ancora("Documenti/verbale.docx", CV, "traduci il verbale"), "il verbale non e' il curriculum")
for detto, che in (("hai cancellato qualcosa?", True), ("ma hai già spostato le foto?", True), ("hai trovato un idraulico?", False), ("hai cercato bene?", False), ("quanto costa il treno per Lecce?", False)):
    ver(bool(mai_cercato._CHE_HAI_FATTO.search(mai_cercato._liscio(detto))) == che, f"«{detto}» {'lo sa lui' if che else 'si cerca'}")
# «E ad aprile?» non e' una persona a cui scrivere; «consigliami un film» con una risposta a parole non lascia aperto un lavoro nel browser
CHAT = lambda *giri: [m for q, r, a in giri for m in ({"role": "user", "content": q}, {"role": "assistant", "content": r, **({} if a is None else {"azioni": a})})]  # noqa: E731
FOGLIO = ("la quota di Ada Rossi è 35, correggila in soci.xlsx", "Corretta: adesso è 35 €.", ["pc_foglio"])
r, volte = jack("e ad aprile?", *["Un po' più mite: fra 8 e 18 gradi, ancora con qualche pioggia."] * 3, prima=CHAT(FOGLIO, ("nel curriculum Nora l'inglese adesso è buono", "Cambiato: adesso c'è scritto «Inglese buono».", ["pc_file_cambia"]), ("che tempo fa di solito a marzo a Cori?", "Di solito fresco, fra 6 e 15 gradi.", [])))
ver(len(volte) == 1 and r["reply"].startswith("Un po' più mite"), "«e ad aprile?»: nessuno a cui scrivere", r["reply"][-200:])
r, volte = jack("quanto costa stampare un pdf di 20 pagine in copisteria?", *["Di solito tra 1 e 3 euro in bianco e nero, 5 o più a colori."] * 3, prima=CHAT(("consigliami un film per stasera", "«Mediterraneo».", []), FOGLIO, ("mi aiuti a scegliere tra due case?", "Quella col giardino se hai cani.", [])))
ver(len(volte) == 1 and r["reply"] == "Di solito tra 1 e 3 euro in bianco e nero, 5 o più a colori.", "il prezzo delle fotocopie resta com'e'", r["reply"][-200:])
ver(C.in_corso(CHAT(("cerca un albergo a Rimini", "L'Aurora costa 80 €.", ["pc_browser_apri"]), FOGLIO)) and C.in_corso(CHAT(("cerca un albergo a Rimini", "L'Aurora costa 80 €.", None))) and not C.in_corso(CHAT(("consigliami un film", "«Mediterraneo».", []))) and not C.in_corso([]) and not C.in_corso([{"role": "user", "content": None}]), "l'albergo nel browser invece resta aperto")
from app import quale_fatto as QF  # noqa: E402

ver(all(QF._NON_E_UNO.match(x) for x in ("aprile", "Natale", "domani")) and not any(QF._NON_E_UNO.match(x) for x in ("Ennio", "Domenico", "Casagrande", "Marta", "Aprilia")), "aprile non e' una persona, Domenico si'")
fine()
