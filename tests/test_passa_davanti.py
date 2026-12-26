"""«Se nel nome c'è scritto vecchio va in Vecchi, di qualunque materia sia»: la regola che passa davanti alle altre, detta in tanti modi (app/passa_davanti.py, 26/12/2026).
Con un'AI vera due file vecchi sono finiti con quelli della loro materia, e le scarpine da neonato con le altre foto."""
from casa_finta import R, SC, fine, jack, leggi, pulita, stato, ver  # noqa: I001 - per prima: vuota le chiavi

import re
import time

from app import in_ordine as O
from app import passa_davanti as P

# (la richiesta, {file: la cartella dove lo manda la regola che passa davanti; None = non c'entra}, dal nome si vedono tutti?)
SI = [
    ("Dividi la cartella Università: i file di statistica in Statistica e quelli di diritto in Diritto. Se però nel nome c'è scritto vecchio il file va in una cartella Vecchi, di qualunque materia sia, anche di quelle già date.", {'statistica formulario vecchio.pdf': 'Vecchi', 'vecchio programma diritto.docx': 'Vecchi', 'statistica.pdf': None, 'diritto vecchiaia.pdf': None}, True),
    ('Nella cartella Lana metti gli schemi, cioè i PDF, in Schemi e le foto in Foto. Le cose da neonato, cioè scarpine e bavaglini, vanno però tutte in una cartella Neonato.', {'scarpine gialle foto.jpg': 'Neonato', 'bavaglino orso schema.pdf': 'Neonato', 'borsa a rete foto.jpg': None, 'borsa a rete.pdf': None}, True),
    ('Nella cartella Lana metti gli schemi, cioè i PDF, in Schemi e le foto in Foto. Le cose da neonato, cioè scarpine e bavaglini, hanno la precedenza e vanno in Neonato.', {'scarpine gialle foto.jpg': 'Neonato', 'bavaglino orso schema.pdf': 'Neonato', 'borsa a rete foto.jpg': None, 'borsa a rete.pdf': None}, True),
    ('Nella cartella Lana metti gli schemi, cioè i PDF, in Schemi e le foto in Foto. Le cose da neonato, cioè scarpine e bavaglini, le voglio in Neonato, di qualunque tipo siano.', {'scarpine gialle foto.jpg': 'Neonato', 'bavaglino orso schema.pdf': 'Neonato', 'borsa a rete foto.jpg': None, 'borsa a rete.pdf': None}, True),
    ('Nella cartella Lana metti gli schemi, cioè i PDF, in Schemi e le foto in Foto. Le cose da neonato (scarpine e bavaglini) vanno comunque in Neonato.', {'scarpine gialle foto.jpg': 'Neonato', 'bavaglino orso schema.pdf': 'Neonato', 'borsa a rete foto.jpg': None, 'borsa a rete.pdf': None}, True),
    ('Nella cartella Lana metti gli schemi, cioè i PDF, in Schemi e le foto in Foto. A prescindere dal tipo, le cose da neonato, cioè scarpine e bavaglini, in Neonato.', {'scarpine gialle foto.jpg': 'Neonato', 'bavaglino orso schema.pdf': 'Neonato', 'borsa a rete foto.jpg': None, 'borsa a rete.pdf': None}, True),
    ('Nella cartella Lana metti gli schemi, cioè i PDF, in Schemi e le foto in Foto. Le scarpine e i bavaglini però tutti in Neonato.', {'scarpine gialle foto.jpg': 'Neonato', 'bavaglino orso schema.pdf': 'Neonato', 'borsa a rete foto.jpg': None, 'borsa a rete.pdf': None}, False),
    ('Nella cartella Lana metti gli schemi, cioè i PDF, in Schemi e le foto in Foto. Scarpine e bavaglini vanno in ogni caso in Neonato, il tipo non conta.', {'scarpine gialle foto.jpg': 'Neonato', 'bavaglino orso schema.pdf': 'Neonato', 'borsa a rete foto.jpg': None, 'borsa a rete.pdf': None}, False),
    ('Le bollette dividile per fornitore, una cartella per ognuno, ma quelle con scaduta nel nome in Da pagare, di qualunque fornitore siano.', {'bolletta Lumina scaduta.pdf': 'Da pagare', 'bolletta Lumina marzo.pdf': None}, True),
    ("Le foto per anno, una cartella per ogni anno; se c'è scritto matrimonio vanno comunque in Matrimonio.", {'matrimonio 2024 12.jpg': 'Matrimonio', 'gita 2024.jpg': None}, False),
    ('Ogni cliente nella sua cartella, ma a prescindere dal cliente i preventivi scaduti in Archivio.', {'preventivo Orsini scaduto.pdf': 'Archivio', 'preventivo Orsini.pdf': None, 'contratto scaduto.pdf': None}, False),
    ('I verbali in Verbali, le bollette in Bollette. I documenti del cane vanno però tutti in Fido.', {'vaccino cane.pdf': 'Fido', 'bolletta cane.pdf': 'Fido', 'verbale 3.pdf': None}, False),
    ('Le lettere in Lettere e le foto in Foto. Le cose del nonno tutte insieme in Nonno, foto o lettere che siano.', {'foto nonno 1960.jpg': 'Nonno', 'lettera nonno.pdf': 'Nonno', 'lettera zia.pdf': None}, False),
    ('Le fatture in Fatture, le bolle in Bolle; quelle che finiscono con bis vanno in ogni caso in Da controllare.', {'fattura 12 bis.pdf': 'Da controllare', 'bolla 4 bis.pdf': 'Da controllare', 'fattura ibis.pdf': None, 'bis 3.pdf': None}, True),
    ('I disegni in Disegni, i computi in Computi. Tutti quelli con bozza nel nome però vanno in Bozze, anche quelli dei disegni.', {'disegno tetto bozza.dwg': 'Bozze', 'computo.xlsx': None}, True),
    ('Sistemami la cartella Ricette: i primi in Primi, i dolci in Dolci. Quelle che contengono la parola noci in Allergie, indipendentemente dal tipo di piatto.', {'dolci torta noci.pdf': 'Allergie', 'primi pasta alle noci.docx': 'Allergie', 'dolci mele.pdf': None}, False),
    ('Le partiture in Partiture e gli audio in Audio. Tutto quello con natale nel titolo va in Natale, spartiti o registrazioni che siano.', {'partitura natale.pdf': 'Natale', 'coro natale.mp3': 'Natale', 'partitura pasqua.pdf': None}, True),
    ("Se nel titolo c'è la parola bozza mettilo in Bozze, che sia un contratto o una lettera; i contratti in Contratti, le lettere in Lettere.", {'contratto bozza.docx': 'Bozze', 'lettera 2.docx': None}, True),
    ('Ogni materia nella sua cartella. Le verifiche però tutte in Verifiche, di qualsiasi materia siano.', {'verifica storia.docx': 'Verifiche', 'appunti storia.docx': None}, False),
    ('Dividi i lavori per cliente, una cartella per ogni cliente, le foto però tutte in Foto.', {'tetto Orsini.jpg': 'Foto', 'preventivo Orsini.pdf': None}, True),
    ('I referti in Referti, le ricette in Ricette. Quelli che iniziano per URGENTE vanno però tutti in Urgenti, referti compresi.', {'URGENTE referto.pdf': 'Urgenti', 'referto urgente.pdf': None}, True),
    ('Le cose della barca, tipo polizza e patentino, vanno però tutte in Barca; il resto dividilo per anno, una cartella per ogni anno.', {'polizza rc 2024.pdf': 'Barca', 'patentino.pdf': 'Barca', 'mare 2024.jpg': None}, False),
    ('Sort my Site folder: drawings into Drawings and photos into Photos. Anything with draft in the name goes into Drafts, no matter what it is.', {'drawing roof draft.dwg': 'Drafts', 'photo draft 2.jpg': 'Drafts', 'photo 3.jpg': None}, True),
    ('Put the invoices in Invoices and the quotes in Quotes. Files ending with unpaid go in To pay, whatever they are.', {'invoice 12 unpaid.pdf': 'To pay', 'quote 3.pdf': None}, True),
    ('Sortiere den Ordner Bau: Pläne in Pläne, Fotos in Fotos. Dateien mit alt im Namen kommen in Archiv, egal was es ist.', {'plan alt.pdf': 'Archiv', 'plan 2.pdf': None, 'plan altbau.pdf': None}, True),
    ('Range le dossier Chantier : les plans dans Plans, les photos dans Photos. Ceux avec vieux dans le nom vont dans Archives, quel que soit le type.', {'plan vieux.pdf': 'Archives', 'plan 2.pdf': None}, True),
    ('Ordena la carpeta Obra: los planos en Planos y las fotos en Fotos. Los que tienen viejo en el nombre van en Archivo, sea cual sea el tipo.', {'plano viejo.pdf': 'Archivo', 'plano 2.pdf': None}, True),
    ('Arruma a pasta Obra: as plantas em Plantas e as fotos em Fotos. Os que têm velho no nome vão em Arquivo, seja qual for o tipo.', {'planta velho.pdf': 'Arquivo', 'planta 2.pdf': None}, True),
    ('Nella cartella Lana metti gli schemi, cioè i PDF, in Schemi e le foto in Foto. Le cose da neonato, cioè le scarpine e i bavaglini, le voglio per conto loro: quelle mettile tutte in una cartella Neonato, che siano schemi o foto non importa.', {'scarpine gialle foto.jpg': 'Neonato', 'bavaglino orso schema.pdf': 'Neonato', 'borsa a rete foto.jpg': None, 'borsa a rete.pdf': None}, True),
    ('Nella cartella Lana metti gli schemi, cioè i PDF, in Schemi e le foto in Foto. Le cose da neonato, cioè scarpine e bavaglini, in Neonato, che siano schemi o foto. Gli schemi che finiscono con «da rifare» vanno in una cartella Da rifare, anche se sono da neonato.', {'scarpine gialle foto.jpg': 'Neonato', 'bavaglino orso schema.pdf': 'Neonato', 'borsa a rete foto.jpg': None, 'borsa a rete.pdf': None, 'scarpine gialle schema da rifare.pdf': 'Da rifare', 'borsa schema da rifare.pdf': 'Da rifare'}, True),
    ('Riordina i documenti dello studio: perizie in Perizie, parcelle in Parcelle. Le pratiche urgenti, quelle che hanno URG nel nome, mettile tutte in Urgenti a prescindere da cosa sono.', {'perizia URG tetto.pdf': 'Urgenti', 'parcella 3.pdf': None}, True),
    ("ho 200 foto del vivaio: rose in Rose, ulivi in Ulivi. però se c'è scritto malata la foto va in Da curare qualunque pianta sia", {'rosa malata 3.jpg': 'Da curare', 'ulivo 2.jpg': None}, False),
    ('I compiti in Compiti, le dispense in Dispense; quelli di prima media però vanno tutti in Prima Media.', {'compito prima media.docx': 'Prima Media', 'compito terza.docx': None}, False),
    ('Dividi per squadra, una cartella per ogni squadra. Le distinte invece tutte insieme in Distinte.', {'distinta juniores.pdf': 'Distinte', 'foto juniores.jpg': None}, False),
    ('Metti gli ordini in Ordini e i resi in Resi, tranne quelli con annullato nel titolo che vanno in ogni caso in Annullati.', {'ordine 5 annullato.pdf': 'Annullati', 'ordine 6.pdf': None}, True),
    ('Le mappe in Mappe, le relazioni in Relazioni, ma la roba vecchia (2019 e 2020) va tutta in Vecchio, mappe comprese.', {'mappa 2019.pdf': 'Vecchio', 'relazione 2020.docx': 'Vecchio', 'mappa 2024.pdf': None}, True),
    ('Separate the recipes: starters in Starters, desserts in Desserts. The vegan ones always go in Vegan, even if they are desserts.', {'dessert vegan cake.pdf': 'Vegan', 'dessert.pdf': None}, False),
    ("Put each client's files in their own folder, but signed contracts all go in Contracts regardless of client.", {'Bassetti signed contract.pdf': 'Contracts', 'Bassetti contract draft.pdf': None}, False),
    ('Die Rechnungen in Rechnungen, die Angebote in Angebote. Alles mit storniert im Namen kommt in Storno, auch wenn es Rechnungen sind.', {'Rechnung 12 storniert.pdf': 'Storno', 'Rechnung 13.pdf': None}, True),
    ('Classe les factures dans Factures et les devis dans Devis. Les documents du camion vont tous dans Camion, peu importe le type.', {'facture camion.pdf': 'Camion', 'facture 2.pdf': None}, False),
    ('Clasifica por proveedor, una carpeta por cada proveedor, pero las facturas todas en Facturas.', {'factura Bassetti.pdf': 'Facturas', 'contrato Bassetti.pdf': None}, False),
    ('Sistema la cartella Scuola: storia in Storia, matematica in Matematica; i file che iniziano con 2023 o 2024 vanno comunque in Passati.', {'2023 storia.pdf': 'Passati', '2024 mate.pdf': 'Passati', 'storia 2023.pdf': None}, True),
    ("Le buste paga in Buste, i CUD in Certificazioni. Se però nel file c'è scritto licenziato, mettilo in Usciti, che sia una busta o un CUD.", {'busta Orsini licenziato.pdf': 'Usciti', 'busta Orsini.pdf': None}, False),
    ('I contratti in Contratti, le mail stampate in Mail. Quelle del 2019 no, vanno in Vecchie, di qualunque tipo siano.', {'contratto 3.pdf': None}, False),
    ('Nella cartella Coro: spartiti in Spartiti, testi in Testi, registrazioni in Audio. I brani di Natale vanno però tutti quanti in Natale, spartiti testi o registrazioni che siano.', {'spartito natale.pdf': 'Natale', 'natale coro.mp3': 'Natale', 'testo inno.docx': None}, False),
    ('Le foto in Foto e i referti in Referti. Quelli che non hanno firmato nel nome vanno comunque in Da firmare.', {'referto firmato.pdf': None, 'referto 2.pdf': None}, False),
    ('I moduli in Moduli e le ricevute in Ricevute: le cose di Marta e di Elena, di qualunque tipo, vanno in Figlie.', {'modulo marta.pdf': 'Figlie', 'ricevuta elena.pdf': 'Figlie', 'modulo 2.pdf': None}, False),
    ("Le foto in Foto, i progetti in Progetti. Quello che c'è scritto bozza o provvisorio nel nome va in Bozze, foto comprese.", {'tetto bozza.jpg': 'Bozze', 'progetto provvisorio.pdf': 'Bozze', 'tetto.jpg': None}, True),
    ('Vorrei le bollette in Bollette e le multe in Multe, e quelle già pagate, bollette o multe che siano, in Pagate.', {'bolletta luce pagata.pdf': 'Pagate', 'multa 3.pdf': None}, False),
    ('Move songs to Songs and lyrics to Lyrics; everything that starts with demo goes to Demos whatever it is.', {'demo song 2.mp3': 'Demos', 'lyrics demo.txt': None}, True),
    ('allora nella cartella officina mi metti le fatture in Fatture le foto in Foto e i preventivi in Preventivi però quelle del furgone vanno tutte in Furgone qualsiasi cosa siano', {'fattura furgone.pdf': 'Furgone', 'furgone 2.jpg': 'Furgone', 'fattura 3.pdf': None}, False),
    ("mettimi i referti in Referti e le ricette in Ricette ma quando nel nome c'è mamma vanno in Mamma indipendentemente da tutto", {'referto mamma.pdf': 'Mamma', 'ricetta 2.pdf': None}, True),
    ('le schede di Elena hanno la precedenza su tutto e vanno in Elena, poi il resto per mese una cartella per ogni mese', {'scheda elena marzo.pdf': 'Elena', 'scheda marta marzo.pdf': None}, False),
    ('dividi le foto per paese una cartella per ogni paese quelle dei gatti però tutte in Gatti a prescindere dal paese', {'gatti istanbul.jpg': 'Gatti', 'istanbul 2.jpg': None}, False),
    ('I progetti dividili per cliente, una cartella per ogni cliente. Quelli in cui compare la sigla VAR nel titolo, li voglio comunque in Varianti.', {'casa orsini VAR 2.pdf': 'Varianti', 'casa orsini.pdf': None, 'variante orsini.pdf': None}, True),
    ('Put the receipts in Receipts and the tickets in Tickets. If it says refund in the name it goes in Refunds, whichever one it is.', {'receipt refund.pdf': 'Refunds', 'ticket.pdf': None}, True),
    ('Quelli che finiscono per _old in Vecchi, anche se sono planimetrie; le planimetrie in Planimetrie e gli atti in Atti', {'planimetria_old.pdf': 'Vecchi', 'atto old 2.pdf': None}, True),
    ('Archivia i contratti in Contratti e le visure in Visure, ma tutto quello che è scaduto in Scaduti, contratti o visure non importa.', {'contratto scaduto 3.pdf': 'Scaduti', 'visura 2.pdf': None}, False),
    ('Le foto della nonna in Nonna, anche quelle del matrimonio. Quelle del matrimonio in Matrimonio.', {'matrimonio nonna.jpg': 'Nonna', 'matrimonio 3.jpg': None}, False),
    ('Sistema le tracce: remix in Remix, originali in Originali. Se è un demo, cioè se inizia per DEMO, va in Demo, remix o no non importa.', {'DEMO remix 2.mp3': 'Demo', 'remix 3.mp3': None}, True),
    ('Le bollette della casa al mare, luce gas o acqua, vanno tutte in Mare di qualunque anno siano; le altre dividile per anno, una cartella per ogni anno', {'acqua 2024.pdf': None, 'bolletta gas 2023.pdf': None}, False),
    ('le etichette in Etichette, i listini in Listini, quelli vecchi però, etichette o listini, tutti in Vecchi', {'etichetta vecchia.pdf': 'Vecchi', 'listino.pdf': None}, False),
    ('Metti i contratti in Contratti e gli allegati in Allegati, anche gli allegati dei contratti vecchi', {'allegato contratto 3.pdf': 'Allegati', 'contratto 3.pdf': None}, False),
]
# Queste somigliano, ma non c'e' niente che passa davanti: tutto va come prima
NO = """Metti le foto in Foto e i PDF in Carte, anche se sono pochi.
Le foto in Foto, i PDF in Carte. Voglio che siano ordinate bene.
Comunque, sistemami i download: le foto in Foto, i PDF in Carte.
Mettili a posto in ogni caso: le foto in Foto, i PDF in Carte.
Metti le foto di qualsiasi formato in Foto e i PDF in Carte.
Tutto quello che riguarda Orsini, di qualunque tipo sia, in Orsini; le foto in Foto.
Quello che riguarda Orsini va in Orsini, qualunque cosa sia, e le foto in Foto.
Put everything from Bassetti in Bassetti regardless of type, and the photos in Photos.
Metti le ricevute in Ricevute e i referti in Referti, ma quelli di Elena vanno comunque tutti in Elena.
Le foto tutte in Foto e i PDF tutti in Carte.
I contratti in Contratti, però le foto in Foto.
Metti i disegni in Disegni, anche quelli di Orsini, e le fatture in Fatture.
Le foto in Foto, i video in Video, e in ogni cartella metti anche un file con l'elenco.
Le fatture in Fatture, anche se sono tante, e le bolle in Bolle.
Sposta le foto in Foto; i PDF, che sono parecchi, in Carte.
Le ricevute in Ricevute, comprese quelle del dentista, e le foto in Foto.
Le foto in Foto, i PDF in Carte e il resto in Varie, anche se non sai che cosa sono.
Metti le foto in Foto, i documenti in Carte: non importa se ci metti tanto.
Sort them: photos in Photos, PDFs in Papers, even if it takes a while.
Le bollette in Bollette, le ricevute in Ricevute. Se hai dubbi lascia lì, non importa.
Sistemami i documenti della macchina: bolli in Bolli, assicurazioni in Assicurazioni, qualunque cosa ti sembri strana lasciala fuori.
Metti in Foto tutte le foto, anche quelle nelle sottocartelle, e in Video i video.
Fammi due cartelle, Lavoro e Casa, e dividi i file, anche se sono tanti.
Put photos in Photos and videos in Videos. Whatever you can't place, leave it.
Le fatture vanno in Fatture, le ricevute in Ricevute, poi fammi un elenco, non importa in che formato.
Mettimi le foto in Foto e i PDF in Carte. Voglio che sia ordinata per anno o per autore.
I verbali in Verbali; le bolle in Bolle. Comunque sia, fammi sapere.
Le foto in Foto, i video in Video; lo stesso per i documenti: in Carte.
Le bolle in Bolle, i listini in Listini, tutti in ordine.
Sort my downloads, photos in Photos and invoices in Invoices, no matter how long it takes.
Metti le ricevute in Ricevute, anche quelle vecchie, e le bolle in Bolle, anche quelle in PDF.
Sposta gli schemi in Schemi e le foto in Foto. Se un file non sai dove va lascialo lì, anche se è uno schema strano.
Le analisi in Analisi, le ricette in Ricette, comprese quelle scadute.
nella cartella officina mi metti le fatture in Fatture le foto in Foto e se qualcosa non sai dove va lascialo stare comunque
le foto in Foto e i video in Video però prima fammi vedere come viene
le foto del mare in Mare e quelle della montagna in Montagna, qualunque altra foto lasciala dov'è
Dividi le fatture per cliente, una cartella per ogni cliente, anche se il cliente ha una fattura sola.
I disegni in Disegni, le foto in Foto, anche quelle che sono dentro lo zip.
Voglio tutto in ordine, le ricevute in Ricevute, le garanzie in Garanzie, di qualunque cosa tu non sia sicuro chiedimi""".splitlines()
for detto, file, chiara in SI:
    r = P.davanti(detto, list(file))
    ver(r == {f: c for f, c in file.items() if c} and P.oscura(detto) != chiara, f"passa davanti: «{detto[-130:]}»", (r, P.oscura(detto), P.eccezioni(detto)))
FILE = ["tetto Orsini.jpg", "scan 3.pdf", "fattura Orsini.pdf", "ricevuta 2.pdf", "contratto Elena.pdf", "disegno casa Orsini.dwg", "bolla.pdf", "bolletta.pdf", "Bassetti quote.pdf"]
for detto in NO:
    ver(not P.eccezioni(detto) and not P.davanti(detto, FILE) and not P.forse(detto, FILE), f"niente passa davanti: «{detto[-130:]}»", P.eccezioni(detto))

# ---- quello che dice dell'eccezione non e' la regola della cartella dopo
for detto, giusta in (("Metti le foto in Foto, di qualunque anno siano, e le ricevute in Spese.", ("Spese", ["ricevut"])), ("Le ricevute in Ricevute, comprese quelle del dentista, e le foto in Foto.", ("Foto", [])),
                      ("I verbali in Verbali, anche se sono foto, e i conti in Conti.", ("Conti", ["cont"]))):
    r = O.regole(detto)[-1]
    ver((r["in"], r["parole"]) == giusta, f"la regola di «{giusta[0]}»: «{detto}»", r)

# ---- «quelli con scritto bozza»: si cerca «bozza» nei nomi, e non «scritto»; e chi va in due posti non e' sicuro
for detto, file, piano, sicuri in (
        ("Quelli con scritto bozza in Da sistemare e le foto in Foto.", ["contratto bozza.pdf", "compito scritto.pdf", "tetto.jpg", "tetto bozza.jpg"], {"Da sistemare": ["contratto bozza.pdf", "tetto bozza.jpg"], "Foto": ["tetto.jpg"]}, ["contratto bozza.pdf"]),
        ("I PDF che iniziano per FT in Fatture, i preventivi con scaduto nel nome in Archivio, le foto in Foto.", ["FT 12.pdf", "preventivo scaduto.docx", "contratto scaduto.docx", "listino FT.pdf", "gatto.jpg"],
         {"Fatture": ["FT 12.pdf"], "Archivio": ["preventivo scaduto.docx", "contratto scaduto.docx"], "Foto": ["gatto.jpg"]}, ["FT 12.pdf", "preventivo scaduto.docx", "gatto.jpg"]),
        ("Metti in Archivio quelli con chiuso nel nome e in Attivi gli altri", ["cantiere chiuso.pdf", "cantiere 2.pdf"], {"Archivio": ["cantiere chiuso.pdf"], "Attivi": ["cantiere 2.pdf"]}, ["cantiere chiuso.pdf", "cantiere 2.pdf"]),
        ("Metti in Archivio quelli con la parola chiuso e in Attivi gli altri", ["cantiere chiuso.pdf", "cantiere 2.pdf"], {"Archivio": ["cantiere chiuso.pdf"], "Attivi": ["cantiere 2.pdf"]}, ["cantiere chiuso.pdf"]),   # «chiuso» puo' esserci scritto dentro
        ("Se nel nome c'è scritto vecchio mettili in Vecchi, le foto in Foto", ["chimica vecchio.pdf", "foto nome.jpg", "orto vecchiaia.pdf"], {"Vecchi": ["chimica vecchio.pdf"], "Foto": ["foto nome.jpg"]}, ["chimica vecchio.pdf", "foto nome.jpg"]),
        ("Files with final in the name go to Final, drafts go to Drafts", ["plan final.pdf", "draft 2.pdf"], {"Final": ["plan final.pdf"], "Drafts": ["draft 2.pdf"]}, ["plan final.pdf", "draft 2.pdf"])):
    r = O.dividi(detto, file, cartella="Desktop/Cantiere")
    ver(r["piano"] == piano and r["sicuri"] == sicuri, f"la parola nel nome: «{detto}»", r)

# ---- due che passano davanti tutte e due, o che non si vede bene: l'app non sceglie, e da sola non li sposta
detto = "Le foto in Foto, i PDF in Carte. Quelli con bozza nel nome vanno comunque in Bozze, quelli con urgente nel nome vanno comunque in Urgenti."
ver(P.davanti(detto, ["tetto bozza.pdf", "urgente bozza.pdf"]) == {"tetto bozza.pdf": "Bozze"} and P.forse(detto, ["tetto bozza.pdf", "urgente bozza.pdf"]) == {"urgente bozza.pdf"}, "bozza e urgente insieme: non si sa", P.davanti(detto, ["urgente bozza.pdf"]))
detto = "I contratti in Contratti, le foto in Foto. I preventivi con scaduto nel nome in Archivio, di qualunque cliente siano."
FILE = ["preventivo Orsini scaduto.pdf", "contratto Orsini scaduto.pdf", "preventivo Orsini.pdf"]
ver(P.davanti(detto, FILE) == {FILE[0]: "Archivio"} and P.forse(detto, FILE) == {FILE[1]}, "«i preventivi con scaduto nel nome»: un contratto scaduto non e' un preventivo", (P.davanti(detto, FILE), P.forse(detto, FILE)))
detto = "Le cose da neonato in Neonato, che siano schemi o foto non importa. Quelli con da rifare nel nome in Da rifare, anche se sono da neonato."
ver(P.davanti(detto, ["neonato schema da rifare.pdf", "neonato foto.jpg"]) == {"neonato schema da rifare.pdf": "Da rifare", "neonato foto.jpg": "Neonato"}, "«anche se sono da neonato» vince sul neonato", P.davanti(detto, ["neonato schema da rifare.pdf"]))
r = O.dividi("Le foto in Foto, i PDF in Carte. Le scarpine vanno comunque in Neonato.", ["scarpine.jpg", "borsa.jpg", "listino.pdf"], cartella="Desktop/Lana")
ver(r["piano"] == {"Neonato": ["scarpine.jpg"], "Foto": ["borsa.jpg"], "Carte": ["listino.pdf"]} and r["sicuri"] == ["scarpine.jpg"], "di sicuro solo quello che ha detto col suo nome: «borsa.jpg» potrebbe essere da neonato", r)

# ---- una richiesta intera: l'AI l'eccezione la dimentica tutte e due le volte, e i file vecchi vanno lo stesso al posto loro
SCUOLA = ("ho la cartella Scuola sul desktop che è un macello. mi fai una cartella per ogni materia, coi suoi file dentro? se però nel nome c'è scritto vecchio il file va in una cartella Vecchi, "
          "di qualunque materia sia. le cartelle nuove falle dentro Scuola")
GIUSTO = {"chimica formule.pdf": "Chimica", "chimica appunti vecchio.docx": "Vecchi", "latino versione.txt": "Latino", "vecchio compito latino.pdf": "Vecchi", "storia schema.png": "Storia", "storia riassunto vecchio.txt": "Vecchi"}
_intera, LETTURE = R.chat_completion, []


async def senza_eccezione(*a, **k):
    finta = R._una_riga

    async def riga(messaggi, *x, **y):
        if "in che cartella va" not in messaggi[0]["content"]:
            return await finta(messaggi, *x, **y)
        righe = re.findall(r"(?m)^(\d+)\. (.+?\.\w{3,4})(?: \(|$| — )", messaggi[1]["content"].split("I FILE (")[1])
        LETTURE.append([f for _n, f in righe])
        return "\n".join(f"{n} = {next(m for m in ('Chimica', 'Latino', 'Storia') if m.lower() in f)}" for n, f in righe)
    R._una_riga = riga
    return await _intera(*a, **k)
R.chat_completion = senza_eccezione
pulita()
(SC / "Scuola").mkdir()
for n in GIUSTO:
    (SC / "Scuola" / n).write_text("x", encoding="utf-8")
r, volte = jack(SCUOLA, [("pc_file_leggi", {"azione": "elenca", "cartella": "Desktop/Scuola"})], "Fatto: 1 in Chimica, 1 in Latino, 1 in Storia e 3 in Vecchi.")
li = {f.name: f.parent.name for f in (SC / "Scuola").rglob("*") if f.is_file()}
ver(li == GIUSTO and len(volte) == 2, "i vecchi in Vecchi, e gli altri con la loro materia", (li, len(volte)))
ver(LETTURE and all("vecchio" not in f for x in LETTURE for f in x), "di quelli che ha detto lui non si chiede niente all'AI", LETTURE)
R.chat_completion = _intera

# ---- quando non si vede quali sono («le cose da neonato»), due letture uguali non bastano: l'app da sola non li sposta
LANA = "Nella cartella Lana, sul desktop, metti gli schemi in Schemi e le foto in Foto. Le cose da neonato vanno però tutte in Neonato."
pulita()
(SC / "Lana").mkdir()
for n in ("scarpine foto.jpg", "borsa foto.jpg", "neonato cappellino foto.jpg"):
    (SC / "Lana" / n).write_text("x", encoding="utf-8")
s = stato(LANA)
leggi(s, azione="elenca", cartella="Desktop/Lana")
ver(P.oscura(LANA) and "scarpine foto.jpg" not in ((s.get("in_ordine") or {}).get("sicuri") or []), "le scarpine: non si sa, e non si da' per certo", s.get("in_ordine"))

# ---- testi enormi, e dati storti
for storto in ("anche se sono " * 430, "che siano a o b " * 380, "però tutte " * 550, "di qualunque materia sia " * 240, "nel nome c'è scritto " * 290, "con a nel nome " * 400, "in Foto, di qualunque tipo " * 220, "le foto o i video che siano " * 210, "vanno comunque " * 400,
               "in Vecchi anche quelli di " * 230, "x" * 6000, "(" * 6000, "«" * 6000, "cioè " * 1200, "quelle " * 850, "hanno la precedenza su " * 260, "a, b, c, " * 650, "no matter what " * 400, "i, " * 2000):
    P._eccezioni.cache_clear()
    t = time.process_time()
    P.davanti(storto, ["foto vecchia.jpg", "a.pdf"]), P.forse(storto, ["foto vecchia.jpg"]), P.oscura(storto), O.regole(storto), O.capite(storto)
    ver(time.process_time() - t < 1.5, f"testi enormi: {storto[:24]!r}", round(time.process_time() - t, 2))
for storto in (None, "", 5, [], {"a": 1}, " ", "«»", "in «»", "nel nome c'è", "con nel nome in Foto comunque in Foto"):
    ver(P.davanti(storto, ["a.pdf", "", ".x", "…"]) == {} and P.forse(storto, [""]) == set() and P.oscura(storto) in (True, False), f"dati storti: {storto!r}")
fine()
