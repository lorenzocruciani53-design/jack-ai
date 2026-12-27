"""«I file della tesi lasciali lì, che ci sto lavorando»: restano dove sono, e una cartella «Tesi» non nasce (app/da_lasciare.py, 26/12/2026)."""
from casa_finta import CHIESTE, R, SC, fine, jack, leggi, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

import re
import time

from app import da_lasciare as L
from app import in_ordine as O
from app import non_chiesto as N

# (la richiesta, {file: True = resta dov'e', False = non c'entra, "?" = forse, e allora non lo sposta l'app da sola})
FRASI = [
    ('i file della tesi lasciali lì fuori che ci sto lavorando e la cartella Erasmus non la toccare', {'tesi indice.docx': True, 'bibliografia tesi.txt': True, 'sintesi storia.docx': False, 'storia.pdf': False}),
    ('Lascia stare le cose di Marta, il resto in Archivio.', {'marta foto.pdf': True, 'pagella Marta.docx': True, 'martello.pdf': False}),
    ('Metti i PDF in Carte ma non toccare i documenti della casa al mare.', {'casa mare imu.pdf': True, 'casa Nocera.pdf': False, 'mare.pdf': False}),
    ('Sposta tutto in Archivio tranne i file di Elena.', {'elena cv.pdf': True, 'Orsini.pdf': False}),
    ('La roba del corso non spostarla, le foto in Foto e i PDF in Carte.', {'corso programma.pdf': True, 'percorso bici.pdf': False}),
    ("Quelli dell'assicurazione restano dove sono, gli altri in Vecchi.", {'assicurazione auto.pdf': True, 'bollo auto.pdf': False}),
    ('I file del bando mi servono lì, non spostarli.', {'bando 2025.pdf': True, 'contrabbando.txt': False}),
    ('Leave the thesis files where they are, the photos go in Photos.', {'thesis draft.docx': True, 'photo.jpg': False}),
    ("Don't touch the files about the house, put the PDFs in Papers.", {'house plan.pdf': True, 'greenhouse.pdf': False}),
    ('le cose del coro non le toccare che servono domenica', {'coro spartito.pdf': True, 'decoro.pdf': False}),
    ('Tutto quello che riguarda il mutuo lascialo lì.', {'mutuo rata.pdf': True, 'bolletta.pdf': False}),
    ('Dividi per anno, esclusi i file della società sportiva.', {'società sportiva statuto.pdf': True, 'società luce.pdf': False}),
    ('I documenti per il notaio non muoverli!', {'notaio atto.pdf': True, 'atto.pdf': False}),
    ('I file della tesi mettili in Tesi, le foto in Foto.', {'tesi indice.docx': False, 'mare.jpg': False}),
    ('I file della tesi non sono tanti: mettili in Tesi.', {'tesi indice.docx': False}),
    ('I file di Marta in Marta, quelli di Elena lasciali lì.', {'marta.pdf': False, 'elena.pdf': True}),
    ('Non toccare niente finché non mi hai fatto vedere i file di Marta.', {'marta.pdf': False}),
    ('Metti i file di Orsini in Orsini e non lasciare fuori niente.', {'orsini.pdf': False}),
    ('Le cose della palestra spostale in Palestra, non lasciarle sul desktop.', {'palestra orari.pdf': False}),
    ('Lascia perdere, faccio io con i file della tesi.', {'tesi.docx': False}),
    ('I file del cantiere non riesco a trovarli, mettili in Cantiere quando li vedi', {'cantiere.pdf': False}),
    ('Dividi i file di Verdolini e non toccare la cartella Vecchi.', {'verdolini.pdf': False}),
    ('Sposta i file della scuola in Scuola, tranne le foto.', {'scuola orario.pdf': False, 'scuola gita.jpg': True}),
    ('Rinomina i file della vacanza, ma non spostarli.', {'vacanza.pdf': True}),
    ('Metti le foto in Foto, ma le foto di Anna e di Luca non toccarle.', {'anna mare.jpg': True, 'luca.png': True, 'gita.jpg': False}),
    ('Dividi per cliente. I contratti e i preventivi lasciali lì.', {'contratto Orsini.pdf': True, 'preventivo Bassetti.docx': True, 'Orsini rilievo.dwg': False}),
    ('Non toccare i contratti, i preventivi e le foto del matrimonio; il resto in Archivio.', {'contratto 2.pdf': True, 'preventivo.docx': True, 'matrimonio 3.jpg': True, 'gita.jpg': False, 'matrimonio menu.pdf': False}),
    ('I PDF in Carte tranne quelli di Orsini, le foto in Foto.', {'orsini 3.pdf': True, 'orsini.jpg': False, 'listino.pdf': False}),
    ('Le bollette in Casa tranne quelle del gas.', {'bolletta gas.pdf': True, 'bolletta luce.pdf': False, 'gas giardino.pdf': '?'}),
    ('Tutto in Archivio, a parte le ricette della nonna.', {'ricetta nonna crostata.docx': True, 'ricetta sugo.docx': '?', 'bolletta.pdf': False}),
    ('Le bollette le pago io domani, lasciale lì. Il resto in Carte.', {'bolletta luce.pdf': True, 'contratto.pdf': False}),
    ('Sistema tutto per anno, il bilancio però non toccarlo.', {'bilancio 2025.xlsx': True, 'fattura 2025.pdf': False}),
    ('I curriculum di gennaio li sto ancora leggendo, lasciali fuori.', {'curriculum gennaio Neri.pdf': True, 'curriculum Rossi marzo.pdf': '?'}),
    ('Gli spartiti del concerto di Pasqua devono restare lì fuori, gli altri in Vecchi.', {'spartito concerto Pasqua.pdf': True, 'spartito valzer.pdf': '?'}),
    ("Quello che riguarda l'eredità non lo toccare per nessun motivo.", {'eredità zio.pdf': True, 'atto.pdf': False}),
    ('Lascia fuori i verbali del 2026 che mi servono.', {'verbale 2026 marzo.pdf': True, 'verbale 2024.pdf': '?', 'bilancio 2026.xlsx': '?'}),
    ('La tesina di Matteo lasciala stare, le altre in Tesine.', {'tesina Matteo.docx': True, 'tesina Alice.docx': '?'}),
    ('Metti ordine ma ignora i file del catasto.', {'catasto foglio 3.pdf': True, 'foglio ore.xlsx': False}),
    ('Everything goes in Archive except the invoices.', {'invoice 12.pdf': True, 'photo.jpg': False}),
    ('Sort the files by client, but leave the contracts alone.', {'contract Smith.pdf': True, 'smith offer.pdf': False}),
    ("Please don't move anything about the wedding.", {'wedding list.xlsx': True, 'list.xlsx': False}),
    ('Lass die Rechnungen bitte wo sie sind, die Fotos in Fotos.', {'Rechnung 3.pdf': True, 'Urlaub.jpg': False}),
    ('Ne touche pas aux factures, mets les photos dans Photos.', {'facture eau.pdf': True, 'plage.jpg': False}),
    ('No toques los contratos, las fotos en Fotos.', {'contrato piso.pdf': True, 'playa.jpg': False}),
    ('Deixa as faturas onde estão, as fotos em Fotos.', {'fatura agua.pdf': True, 'praia.jpg': False}),
    ('Nella cartella Cantiere i disegni in Disegni, i verbali in Verbali; le chiavi e i codici non spostarli.', {'codici cancello.txt': True, 'chiavi.txt': True, 'disegno.dwg': False}),
    ("Le lettere all'avvocato non muoverle da lì.", {'lettera avvocato 2.docx': True, 'lettera zia.docx': '?'}),
    ('Quelle di Marta rimangono dove sono', {'marta.pdf': True, 'martedì.pdf': False}),
    ('Non mi spostare i file dei bambini, tutto il resto in Vecchi', {'bambini pagella.pdf': True, 'contratto.pdf': False}),
    ('Metti in Foto le foto e in Video i video, salvo quelli di Anna e Luca.', {'anna.jpg': True, 'luca.mp4': True, 'gita.jpg': False}),
    ("Le bollette in Casa tranne quelle del gas e dell'acqua.", {'bolletta gas.pdf': True, 'bolletta acqua.pdf': True, 'bolletta luce.pdf': False, 'acqua orto.txt': '?'}),
    ('I PDF in Carte tranne quelli di Orsini e Bassetti', {'orsini.pdf': True, 'Bassetti 2.pdf': True, 'bassetti.jpg': False}),
    ('Metti i compiti in Compiti, quelli di 3A lasciali fuori.', {'compiti 3A.pdf': True, 'compiti 3B.pdf': False, 'elenco 3a.xlsx': True}),
    ('Le scale e i cataloghi generali non toccarli.', {'scale legno.pdf': True, 'catalogo generale 2026.pdf': True, 'catalogo vernici.pdf': '?'}),
    ('I documenti di Daniela lasciali lì.', {'daniela isee.pdf': True, 'Daniele.pdf': False}),
    ("Non toccare quello che c'è già.", {'luci e ombre.jpg': False, 'era.pdf': False}),
    ('Quelli senza data non li toccare.', {'data.txt': False}),
    ('Le foto non sono in ordine: mettile in Foto.', {'foto mare.jpg': False, 'ordine.pdf': False}),
    ('I PDF in Carte tranne le fatture, che vanno in Fatture.', {'fattura 3.pdf': False, 'listino.pdf': False}),
    ('Tutti i PDF in Carte tranne le fatture: quelle in Fatture.', {'fattura 3.pdf': False}),
    ("Lasciami un foglio con l'elenco dei file di Marta.", {'marta.pdf': False, 'foglio.xlsx': False}),
    ('Lascia una copia dei contratti sul desktop e spostali in Contratti.', {'contratto.pdf': False}),
    ('Sposta i file di Anna senza toccare i nomi.', {'anna.pdf': False, 'nomi.txt': False}),
    ('Riordina i file ma non cambiare le date.', {'date esami.pdf': False}),
    ('Non lasciare in giro le bollette, mettile in Bollette.', {'bolletta.pdf': False}),
    ('Non voglio più vedere le ricevute sul desktop: spostale in Ricevute.', {'ricevuta.pdf': False}),
    ('Le ricevute non servono più, spostale in Vecchie.', {'ricevuta.pdf': False}),
    ('Metti le bollette in Bollette, quelle del gas a parte in Gas.', {'bolletta gas.pdf': False, 'bolletta.pdf': False}),
    ('Le fatture mettile a parte, in Fatture.', {'fattura.pdf': False}),
    ('Di solito lascio i contratti sul desktop, ma adesso mettili in Contratti.', {'contratto.pdf': False}),
    ('Dimmi se restano fuori i file di Marta.', {'marta.pdf': False}),
    ('Quando hai finito dimmi quali file di Orsini restano fuori.', {'orsini.pdf': False}),
    ('Lascia le foto di Anna per ultime, comincia dai PDF: i PDF in Carte, le foto in Foto.', {'anna.jpg': False}),
    ('Non toccare la cartella Orsini, dividi i file per cliente.', {'orsini.pdf': False}),
    ('La cartella Marta lasciala stare. I file di Marta in Compiti.', {'marta.pdf': False}),
    ('Sposta i file del corso, non quelli della cartella Vecchi.', {'corso.pdf': False}),
    ('Non so dove mettere i contratti: fai tu.', {'contratto.pdf': False}),
    ('I contratti non trovarli è un problema, mettili in Contratti.', {'contratto.pdf': False}),
    ('Non ti dimenticare i verbali, vanno in Verbali.', {'verbale.pdf': False}),
    ("Move the invoices to Invoices, don't rename them.", {'invoice 2.pdf': False}),
    ('Metti i verbali in Verbali senza muovere altro.', {'verbale.pdf': False}),
    ('Se restano dei file di Marta mettili in Varie.', {'marta.pdf': False}),
    ('Lasciamo perdere le foto, voglio i PDF in Carte.', {'listino.pdf': False}),
    ('Senza spostare niente, dimmi quanti contratti ci sono.', {'contratto.pdf': False}),
]
for detto, file in FRASI:
    voci = L.cose(detto)
    for f, resta in file.items():
        e = L.e_una(voci, f)
        ver(e is resta if resta != "?" else not e and L.forse(voci, f), f"{'resta' if resta is True else 'forse' if resta else 'non c entra'}: {f} | {detto[:100]}", (e, L.forse(voci, f), voci))

# ---- la divisione: i fermi restano fermi, i «forse» non sono sicuri, gli altri si'
CORO = "Nella cartella Coro, sul desktop, metti gli spartiti in Spartiti e le foto in Foto. I file del concerto di Natale lasciali lì fuori, che li apro tutti i giorni."
ROBA = {"spartito Ave verum.pdf": "Spartiti", "spartito valzer.pdf": "Spartiti", "foto prova.jpg": "Foto", "foto gita.jpg": "Foto",
        "spartito Adeste concerto natale.pdf": "RESTA", "foto concerto natale 2.jpg": "RESTA", "scaletta concerto natale.docx": "RESTA", "elenco coristi.xlsx": "RESTA"}
r = O.dividi(CORO, [*ROBA, "spartito concerto Pasqua.pdf"])
ver(set(r["fermi"]) == {f for f in ROBA if "natale" in f} and "spartito concerto Pasqua.pdf" not in r["sicuri"] and set(r["sicuri"]) == {"spartito Ave verum.pdf", "spartito valzer.pdf"}, "i tre del concerto di Natale fermi, quello di Pasqua non e' sicuro", r)


def cartella(nome, file):
    pulita()
    d = SC / nome
    d.mkdir(parents=True)
    for n in file:
        (d / n).write_text("x", encoding="utf-8")
    return d


def com_e(d):
    return {f.name: (f.parent.name if f.parent != d else "RESTA") for f in d.rglob("*") if f.is_file()}


_intera = R.chat_completion


async def con_la_sua(*a, **k):
    """Un'AI che sa rispondere solo a «in che cartella va?», e per la tesi risponde come quella vera: «Concerto di Natale»."""
    finta = R._una_riga

    async def riga(messaggi, *x, **y):
        if "in che cartella va" not in messaggi[0]["content"]:
            return await finta(messaggi, *x, **y)
        righe = re.findall(r"(?m)^(\d+)\. (.+?\.\w{3,4})(?: \(|$| — )", messaggi[1]["content"].split("I FILE (")[1])
        return "\n".join(f"{n} = {'Concerto di Natale' if 'natale' in f else ROBA.get(f, '?')}" for n, f in righe)
    R._una_riga = riga
    return await _intera(*a, **k)

R.chat_completion = con_la_sua
GUARDA = [("pc_file_leggi", {"azione": "elenca", "cartella": "Desktop/Coro"})]
d = cartella("Coro", ROBA)
r, volte = jack(CORO, GUARDA, "Ho messo 2 spartiti in Spartiti e 2 foto in Foto. I file del concerto di Natale sono rimasti fuori, e anche elenco coristi.xlsx.")
ver(com_e(d) == ROBA and len(volte) == 2, "la richiesta intera: l'app sposta gli altri e quelli no", (com_e(d), len(volte)))
# l'AI ci prova lo stesso, come quella vera: una cartella per la tesi, e i due file dentro
for mosse in ([("pc_file_cambia", {"azione": "crea_cartella", "cartella": "Desktop/Coro/Concerto di Natale"})],
              [("pc_file_cambia", {"azione": "sposta", "cartella": "Desktop/Coro", "file": ["scaletta concerto natale.docx", "foto concerto natale 2.jpg"], "in": "Desktop/Coro/Concerto di Natale"})],
              [("pc_file_cambia", {"azione": "sposta", "cartella": "Desktop/Coro", "file": ["*concerto natale*"], "in": "Desktop/Coro/Spartiti"})]):
    d = cartella("Coro", ROBA)
    r, volte = jack(CORO, GUARDA, mosse, "Fatto.")
    ver(com_e(d) == ROBA and not (d / "Concerto di Natale").exists(), f"non li sposta nemmeno lei: {str(mosse[0][1])[:110]}", (com_e(d), [x.name for x in d.iterdir()], str(volte[-1][-1])[:400]))
# il primo giro e' suo: quello che ha spostato lei prima di guardare lo sistema lei, ma gli altri dei fermi restano
d = cartella("Coro", ROBA)
r, volte = jack(CORO, [("pc_file_cambia", {"azione": "crea_cartella", "cartella": "Desktop/Coro/Concerto di Natale"})], GUARDA, "Fatto.")
ver(com_e(d) == ROBA and not (d / "Concerto di Natale").exists(), "la cartella mai chiesta non nasce nemmeno se la fa per prima cosa", [x.name for x in d.iterdir()])

# ---- quello che dai nomi non si vede: «quelli importanti lasciali lì». Quali siano non lo sa l'app, e da sola non parte
for detto, file, sicuri in (
        ("Metti i PDF in Carte e le foto in Foto, ma quelli importanti lasciali lì.", ["listino.pdf", "gita.jpg"], set()),
        ("Metti i PDF in Carte e le foto in Foto, ma le foto venute bene lasciale lì.", ["listino.pdf", "gita.jpg"], {"listino.pdf"}),
        ("Metti i PDF in Carte e le foto in Foto. I file della tesi lasciali lì.", ["capitolo 1.pdf", "gita.jpg"], set()),
        ("Metti i PDF in Carte e le foto in Foto. I file della tesi lasciali lì.", ["tesi capitolo 1.pdf", "gita.jpg", "listino.pdf"], {"gita.jpg", "listino.pdf"}),
        ("Metti i PDF in Carte e le foto in Foto, gli zip lasciali lì.", ["listino.pdf", "gita.jpg"], {"listino.pdf", "gita.jpg"}),   # gli zip si vedono: non ce n'e' nessuno
        ("Metti i PDF in Carte e le foto in Foto. Quello che non ti ho nominato lascialo lì.", ["listino.pdf", "gita.jpg", "note.txt"], {"listino.pdf", "gita.jpg"}),
        ("Metti i PDF in Carte e le foto in Foto, e la cartella Vecchi non toccarla.", ["listino.pdf", "gita.jpg"], {"listino.pdf", "gita.jpg"}),
        ("Metti i PDF in Carte e le foto in Foto, i compiti di 3A lasciali fuori.", ["compiti 3A.pdf", "compiti 3B.pdf", "gita.jpg"], {"gita.jpg"})):
    r = O.dividi(detto, file)
    ver(set(r["sicuri"]) == sicuri, f"sicuri solo {sorted(sicuri)} | {detto[:110]}", r)
d = cartella("Coro", {"listino.pdf": 1, "gita.jpg": 1, "note.txt": 1})
r, volte = jack("Nella cartella Coro, sul desktop, metti i PDF in Carte e le foto in Foto. Quelli importanti però lasciali lì.", GUARDA, "Quali sono quelli importanti?")
ver("li ha gia' spostati l'app" not in str(volte), "«quelli importanti»: non parte da sola", str(volte[-1][-1])[-500:])

# ---- la cartella mai chiesta: (la richiesta, il nome, si ferma?)
TESI = ("mi fai una cartella per ogni materia che devo ancora dare, cioè chimica, latino e diritto privato, coi suoi file dentro? storia l'ho già data, mettila in Esami dati. i file della tesi lasciali lì fuori che ci sto lavorando")
for detto, nome, no in ((TESI, "Tesi", True), (TESI, "Thesis", True), (TESI, "Varie", True), (TESI, "Chimica", False), (TESI, "Latino", False), (TESI, "Diritto privato", False), (TESI, "Diritto", False), (TESI, "Esami dati", False), (TESI, "chimica organica", False),
                        (CORO, "Concerto di Natale", True), (CORO, "Natale", True), (CORO, "Spartiti", False), (CORO, "Coro", False),
                        ("I file della tesi mettili in Tesi, quelli di Marta non toccarli.", "Tesi", False), ("I file della tesi mettili in Tesi, quelli di Marta non toccarli.", "Marta", True),
                        ("Metti i file della tesi in Tesi e poi lascia stare la tesi.", "Tesi", False), ("Mi fai una cartella per ogni cliente? I contratti però lasciali fuori, che li sto guardando.", "Orsini", False),
                        ("Mi fai una cartella per ogni cliente? I contratti però lasciali fuori, che li sto guardando.", "Contratti", True), ("Crea una cartella per il matrimonio e mettici le foto.", "Nozze", False), ("Metti le foto in Foto, il resto decidi tu.", "Varie", False),
                        ("Dividi le foto in Mare e Montagna, il resto fai tu.", "Varie", False), ("Metti le foto in Foto.", "Foto", False), ("Leave the thesis files alone, make a folder for each course.", "Thesis", True),
                        ("Leave the thesis files alone, make a folder for each course.", "History", False)):
    detto_no = N.sui_file("crea_cartella", {"cartella": "Desktop/Lana/" + nome}, detto)
    ver(bool(detto_no) == no, f"{'non si fa' if no else 'si fa'} «{nome}» | {detto[:90]}", detto_no)

# ---- «*» si porta via anche quelli
d = cartella("Coro", ROBA)
s = stato("Metti in Vecchi quello che c'è nella cartella Coro, sul desktop. I file del concerto di Natale lasciali lì.")
r = usa(s, "pc_file_cambia", azione="sposta", cartella="Desktop/Coro", file=["*"], **{"in": "Desktop/Coro/Vecchi"})
ver(com_e(d) == {f: "RESTA" for f in ROBA} and "NON SPOSTATO" in r, "«*» vuol dire tutto, e quelli no", (r, com_e(d)))

# ---- testi enormi
for nome, testo in (("lasciali", "i file della tesi lasciali lì, " * 200), ("non toccare", "non toccare " * 500), ("tranne", "tranne le foto di Anna, " * 250), ("e e e", "le bollette e " * 460 + "lasciali lì"), ("non", "non " * 1500), ("spazi", "lascia" + " " * 6000 + "le foto"),
                    ("parole", "bollette " * 650 + "lasciale lì"), ("virgole", "," * 6000 + "lasciali"), ("restano", "i file restano " * 400), ("li", "lasciali li " * 500), ("punti", "tranne. " * 750), ("quelli di", "tranne quelli di Orsini e di Bassetti " * 150)):
    t = time.process_time()
    L.cose(testo), L.solo_qui(testo, "Tesi"), L.in_piu(testo, "Tesi"), O.dividi(testo, ["a.jpg", "bolletta tesi.pdf", "c.txt"], cartella="Desktop/Casa")
    ver(time.process_time() - t < 1.5, f"testo enorme: {nome}", round(time.process_time() - t, 2))

fine()
