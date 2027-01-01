"""«La bibliografia in ordine per cognome, e se un libro c'è due volte lasciane uno» (1/1/2027): i titoli uscivano fra due asterischi e senza corsivo. I paragrafi li sposta l'app, interi, e il resto del Word non cambia."""
import asyncio
import io
import time
import zipfile

import docx

from casa_finta import DOC, DOMANDE, R, RISPOSTA, fine, jack, pulita, stato, ver
from app import bibliografia_in_ordine as B, nel_documento, scritto_dall_app, segni_scritti as G, stesso_documento as S

LIBRI = ["Ferri L., *Il sale e la terra*, Editrice Molo, 2011.", "Amodio C., *Vita in salina*, Edizioni del Porto, 2004.", "Zuliani P., *Uccelli delle zone umide*, Natura Viva, 2016.", "De Luca M., *Le vie del sale*, Editrice Molo, 1998.",
         "Ferri L., *Mulini e vasche*, Editrice Molo, 2006.", "Bonetti R., *Macchine per il sale*, Tecnica e Storia, 1987.", "Amodio C., *Vita in salina*, Edizioni del Porto, 2004.", "Marchetti G., *Il lavoro delle donne*, Edizioni del Porto, 2009.",
         "Bonetti Rita, *Macchine per il sale*, Tecnica e Storia, 1987.", "Sartori E., *Il museo del sale*, Natura Viva, 2019."]
IN_FILA = [LIBRI[k] for k in (1, 5, 3, 4, 0, 7, 9, 2)]
PRIMA = ["# Introduzione", "Il sale partiva per mare (De Luca, 1998) e lo raccontano in tanti (Ferri, 2011; Sartori, 2019).", "# Le macchine", "Le pompe arrivano tardi (Bonetti, 1987), come scrive Tosetti (2014, p. 12).", "# Bibliografia"]
DOPO = ["# Siti visitati", "www.saline.test", "www.museo.test"]
CHIESTO = ("Nei Documenti c'è la tesina saline, un Word, e in fondo c'è la bibliografia. Me la metti in ordine alfabetico per cognome, e se un libro c'è due volte ne lasci uno solo? I libri lasciali scritti come sono, coi titoli in corsivo, "
           "e il resto della tesina non me lo toccare. Salva sopra. E dimmi se nel testo ho citato qualcuno che poi in bibliografia non c'è.")


def documento(p, righe):
    d = docx.Document()
    for r in righe:
        par = d.add_heading(level=1) if r.startswith("# ") else d.add_paragraph()
        for i, x in enumerate(r.removeprefix("# ").split("*")):
            if x:
                par.add_run(x).italic = bool(i % 2) or None
    d.sections[0].header.paragraphs[0].text = "Classe 3B"
    d.save(p)
    return p.read_bytes()


def com_e(dati):
    d = docx.Document(io.BytesIO(dati))
    return [("# " if q.style.name.startswith("Heading") else "") + "".join(f"*{x.text}*" if x.italic else x.text for x in q.runs) for q in d.paragraphs]


nudo = lambda rr: [r.removeprefix("# ").replace("*", "") for r in rr]  # noqa: E731

# che cosa ha chiesto
for t, che in ((CHIESTO, (True, True)), ("ordinami la bibliografia per autore", (True, False)), ("La bibliografia della tesi è un disastro, rimettila in ordine alfabetico", (True, False)), ("Togli i doppioni dalla bibliografia di tesi.docx", (False, True)),
               ("sistema la bibliografia in ordine alfabetico per cognome e poi per anno", (True, False)), ("Put the references in alphabetical order by surname and remove duplicates", (True, True)),
               ("La bibliografia è in ordine alfabetico?", None), ("Controlla se la bibliografia è già in ordine", None), ("Aggiungi alla bibliografia questo libro: Neri P., Le barche, 2012, al posto giusto in ordine alfabetico", None),
               ("Metti la bibliografia in ordine di anno", None), ("Metti in ordine cronologico la bibliografia", None), ("Scrivimi una bibliografia in ordine alfabetico sul sale", None), ("Metti in ordine alfabetico gli invitati", None),
               ("Sistema la tesina, ma la bibliografia non toccarla, è già in ordine alfabetico", None), ("Metti la bibliografia in stile APA", None), ("Metti in ordine alfabetico il glossario, e nella bibliografia correggi Ferri", None),
               # «non toglierli» (2/1/2027: li toglieva lo stesso), in tutte le forme
               *((f"metti la bibliografia in ordine per cognome{x}", (True, False)) for x in (", ma i doppioni non toglierli, segnali soltanto", " ma i doppioni non li togliere", ", non togliere i doppioni", " e non eliminare i libri ripetuti", ", i doppioni lasciali pure dove sono", " e lascia i doppioni", " e tieni i doppioni che li guardo io", " senza cancellare i doppioni",
                                                                                          ", evita di togliere i doppioni", ", non serve togliere i doppioni", ", e prima di togliere i doppioni chiedimelo", ". I doppioni li ho già tolti io", ", togliere i doppioni no", ", e se c'è un libro due volte dimmelo", ", evidenzia i doppioni e mandameli via email")),
               ("METTI LA BIBLIOGRAFIA IN ORDINE ALFABETICO, NON TOGLIERE I DOPPIONI", (True, False)), ("Put the bibliography in alphabetical order, don't remove the duplicates", (True, False)), ("Put the references in alphabetical order and keep the duplicates", (True, False)),
               ("fammi vedere quali libri ci sono due volte nella bibliografia, senza togliere niente", None), ("In bibliografia segnami in giallo i doppioni, non toglierli", None), ("Togli la pagina bianca dalla bibliografia, e se un libro c'è due volte dimmelo", None), ("nella bibliografia togli la pagina bianca e segnami i doppioni", None),
               # e quando li vuole togliere davvero, con un «non» che parla d'altro
               ("Togli i doppioni dalla bibliografia ma non togliere altro", (False, True)), ("Non toccare i corsivi e togli i doppioni dalla bibliografia", (False, True)), ("Non mi piacciono i doppioni in bibliografia toglili", (False, True)), ("In bibliografia ci sono dei doppioni. Toglili.", (False, True)), ("nella bibliografia i doppioni non toglierli tutti, lasciane uno", (False, True)),
               ("metti la bibliografia in ordine alfabetico e non lasciare doppioni", (True, True)), ("metti la bibliografia in ordine per autore e se un libro è ripetuto elimina la copia", (True, True)), ("ordina la bibliografia per autore, quando un libro c'è due volte tieni solo quello più completo", (True, True)), ("Elimina dalla bibliografia le righe vuote e i doppioni", (False, True)),
               # l'ordine no, o un altro ordine
               ("Togli i doppioni dalla bibliografia, ma non metterla in ordine alfabetico", (False, True)), ("togli i doppioni dalla bibliografia senza riordinarla per cognome", (False, True)), ("Senza toccare i titoli metti la bibliografia in ordine alfabetico", (True, False)), ("Non voglio toccare il testo, metti la bibliografia in ordine per cognome", (True, False)),
               *((f"Metti la bibliografia in ordine alfabetico {x}", None) for x in ("di titolo", "per titolo", "dei titoli", "in base al titolo", "di editore")), ("Put the bibliography in alphabetical order by title", None), ("Metti la bibliografia in ordine alfabetico di autore, coi titoli in corsivo", (True, False)),
               ("Quante volte ho citato Ferri nella bibliografia?", None), ("Correggi gli errori di battitura nella bibliografia", None), ("", None), (None, None)):
    ver(B.chiesto_cosa(t) == che, f"ha chiesto: {str(t)[:70]}", B.chiesto_cosa(t))

# le voci, scritte in tanti modi
ver(B.ordine(nudo(LIBRI)) == ([1, 5, 3, 4, 0, 7, 9, 2], [(6, 1), (8, 5)]), "in fila, e i due doppi", B.ordine(nudo(LIBRI)))
ver(B.ordine(nudo(LIBRI), False, True)[0] == [0, 1, 2, 3, 4, 5, 7, 9], "solo via i doppi: l'ordine resta quello")
ver(B.ordine(nudo(LIBRI), True, False)[0] == [1, 6, 5, 8, 3, 4, 0, 7, 9, 2], "solo in ordine: i doppi restano", B.ordine(nudo(LIBRI), True, False))
for nome, righe, giusto in (("«Ferri, L. (2011). Titolo.»", ["Ferri, L. (2011). Il sale. Molo.", "Amodio, C., & Neri, P. (2004). Le vasche. Porto.", "D'Alba, R. (1999). Il mare. Porto."], [1, 2, 0]), ("«L. Ferri, Titolo»", ["L. Ferri, Il sale, Molo, 2011", "C. Amodio, Le vasche, Porto, 2004", "M. De Luca, Le vie, Molo, 1998"], [1, 2, 0]),
                            ("«FERRI Luisa»", ["FERRI Luisa, Il sale, Molo, 2011", "AMODIO Carlo, Le vasche, Porto, 2004", "BONETTI Rita, Le pompe, Porto, 1987"], [1, 2, 0]), ("AA.VV. e un istituto", ["ISTAT, Annuario, Borgo, 2011", "AA.VV., Le vasche, Porto, 2004", "Bonetti R., Le pompe, Porto, 1987"], [1, 2, 0]),
                            ("lo stesso titolo in due anni sono due edizioni", ["Ferri L., Il sale, Molo, 2011", "Ferri L., Il sale, Molo, 2006", "Bonetti R., Le pompe, Porto, 1987"], [2, 1, 0]), ("«Il sale» e «Il sale e la terra» sono due libri", ["Ferri L., Il sale e la terra, 2011", "Ferri L., Il sale, 2011", "Bonetti R., Le pompe, 1987"], [2, 1, 0]),
                            ("l'editore scritto una volta sola", ["Ferri L., Il sale, 2011", "Ferri L., Il sale, Molo, 2011", "Bonetti R., Le pompe, Porto, 1987"], [2, 1]), ("due Ferri diversi", ["Ferri Luisa, Il sale, Molo, 2011", "Ferri Lucio, Il sale, Molo, 2011", "Bonetti R., Le pompe, Porto, 1987"], [2, 0, 1])):
    ver((fatto := B.ordine(righe)) and fatto[0] == giusto, nome, fatto)
# due libri, o lo stesso scritto due volte? (2/1/2027: il volume 2 e la seconda edizione facevano sparire gli altri). «segnati»: quanti se ne dicono all'utente
MOLO = "Ferri L., Il sale, Molo, 2011"
for nome, righe, restano, segnati in (("il volume 2", [MOLO, "Ferri L., Il sale, vol. 2, Molo, 2011"], 2, 1), ("volume 1 e volume 2", ["Ferri L., Il sale, vol. 1, Molo, 2011", "Ferri L., Il sale, vol. 2, Molo, 2011"], 2, 0), ("la seconda edizione", ["Ferri L., Il sale, seconda edizione, Molo, 2011", MOLO], 2, 1), ("II ed.", [MOLO, "Ferri L., Il sale, II ed., Molo, 2011"], 2, 1),
                                      ("due capitoli", ["Ferri L., Introduzione, in Il sale, Molo, 2011", "Ferri L., Introduzione, in Il mare e il sale, Molo, 2011"], 2, 0), ("le stesse parole girate", ["Ferri L., Introduzione, in Il sale e il mare, Molo, 2011", "Ferri L., Introduzione, in Il mare e il sale, Molo, 2011"], 2, 0), ("le pagine", ["Ferri L., Il sale, in «Rivista», 3, pp. 10-20, 2011", "Ferri L., Il sale, in «Rivista», 2011"], 2, 1),
                                      ("la traduzione", [MOLO, "Ferri L., Il sale, Molo, 2011, tradotto in francese"], 2, 1), ("il sottotitolo", ["Ferri L., Il sale. Una storia di mare, Molo, 2011", MOLO], 2, 1), ("due editori, e uno senza", ["Ferri L., Il sale, 2011", MOLO, "Ferri L., Il sale, Natura Viva, 2011"], 3, 2),
                                      ("«L.», Lucio e Luisa", [MOLO, "Ferri Lucio, Il sale, Molo, 2011", "Ferri Luisa, Il sale, Molo, 2011"], 3, 2), ("«L.» due volte, Lucio e Luisa", [MOLO, "Ferri Lucio, Il sale, Molo, 2011", MOLO, "Ferri Luisa, Il sale, Molo, 2011"], 3, 2), ("L.M. e L.A.", ["Ferri L.M., Il sale, Molo, 2011", "Ferri L.A., Il sale, Molo, 2011"], 2, 0),
                                      ("tre volte uguale", [MOLO] * 3, 1, 0), ("una volta manca la città", [MOLO, "Ferri L., Il sale, Molo, Milano, 2011"], 1, 0), ("la città prima o dopo", ["Ferri L., Il sale, Milano, Molo, 2011", "Ferri L., Il sale, Molo, Milano, 2011"], 1, 0), ("«Molo» e «Editrice Molo»", [MOLO, "Ferri L., Il sale, Editrice Molo, 2011"], 1, 0),
                                      ("«Ferri L.» e «Ferri Lucio»", [MOLO, "Ferri Lucio, Il sale, Molo, 2011"], 1, 0), ("punti e maiuscole", ["FERRI L. (2011). IL SALE. MOLO.", "Ferri L. (2011), Il sale, Molo, Milano."], 1, 0), ("gli apostrofi", ["D'Alba R., L'acqua, Molo, 2011", "D’Alba R., L’acqua, Molo, 2011"], 1, 0)):
    tutte = [*righe, "Bonetti R., Le pompe, Porto, 1987", "Amodio C., Le vasche, Porto, 2004"]
    rimaste = [tutte[k] for k in (B.ordine(tutte) or ([], []))[0]]
    ver(len(rimaste) == restano + 2 and len(B._quasi(rimaste)) == segnati, f"uno o due libri: {nome}", (rimaste, B._quasi(rimaste)))
for nome, righe in (("«Luisa Ferri» o «Ferri Luisa»: non si sa", ["Luisa Ferri, Il sale, Molo, 2011", "Carlo Amodio, Le vasche, Porto, 2004", "Rita Bonetti, Le pompe, Porto, 1987"]), ("coi numeri scritti a mano", ["1. Ferri L., Il sale, 2011", "2. Amodio C., Le vasche, 2004", "3. Bonetti R., Le pompe, 1987"]),
                    ("due voci sole", ["Ferri L., Il sale, 2011", "Amodio C., Le vasche, 2004"]), ("una voce che non si capisce", ["Ferri L., Il sale, 2011", "il libro blu della nonna", "Amodio C., Le vasche, 2004", "Bonetti R., Le pompe, 1987"]), ("una lista della spesa", ["pane", "latte", "uova"])):
    ver(B.ordine(righe) is None, f"non si fa: {nome}", B.ordine(righe))

# dentro al Word: i paragrafi interi, e il resto identico
pulita()
dati = documento(DOC / "tesina saline.docx", [*PRIMA, *LIBRI, *DOPO])
fatto = B.rifatto(dati, "tesina saline.docx", True, True)
ver(fatto and com_e(fatto[0]) == [*PRIMA, *IN_FILA, *DOPO], "i corsivi sono sui titoli giusti", fatto and com_e(fatto[0]))
resto = lambda d: {n: z.read(n) for z in [zipfile.ZipFile(io.BytesIO(d))] for n in z.namelist() if n != "word/document.xml"}  # noqa: E731
ver(fatto and resto(dati) == resto(fatto[0]), "intestazione, stili e proprieta' sono gli stessi byte")
ver(B.mancano(nudo([*PRIMA, *LIBRI, *DOPO]), 5, 15) == ["Tosetti (2014)"], "manca solo Tosetti", B.mancano(nudo([*PRIMA, *LIBRI, *DOPO]), 5, 15))
ver(B.mancano(["Come dice (Ferri, 1999).", "Natale (25 dicembre 2014).", "Bibliografia", *nudo(LIBRI)], 3, 13) == ["Ferri (1999): in bibliografia c'e', ma con un altro anno"], "l'anno e' un altro")
for nome, righe in (("i numeri fra quadre nel testo", [*PRIMA[:1], "Lo dice anche [3].", "# Bibliografia", *LIBRI]), ("due gruppi", ["# Bibliografia", "# Libri", *LIBRI]), ("niente bibliografia", [*PRIMA[:4], *LIBRI]), ("una riga strana in mezzo", ["# Bibliografia", *LIBRI[:4], "sentita a voce da mio nonno, pescatore, nel porto vecchio.", *LIBRI[4:]])):
    ver(B.rifatto(documento(DOC / "x.docx", righe), "x.docx", True, True) is None, f"si lascia all'AI: {nome}")
d = docx.Document(io.BytesIO(dati))
d.paragraphs[8].add_run().add_break(docx.enum.text.WD_BREAK.PAGE)
d.save(DOC / "x.docx")
ver(B.rifatto((DOC / "x.docx").read_bytes(), "x.docx", True, True) is None, "un salto di pagina in mezzo alle voci: non si sposta")
testo = "# Bibliografia\r\n\r\n" + "\r\n\r\n".join(LIBRI[:7]) + "\r\n\r\n## Siti\r\nwww.saline.test\r\n"
ver(B.rifatto(testo.encode(), "note.md", True, True)[0].decode() == "# Bibliografia\r\n\r\n" + "\r\n\r\n".join(LIBRI[k] for k in (1, 5, 3, 4, 0, 2)) + "\r\n\r\n## Siti\r\nwww.saline.test\r\n", "anche in un testo semplice", B.rifatto(testo.encode(), "note.md", True, True))

# l'AI che riscrive tutto il documento con le righe in un altro ordine: ognuna si porta il suo aspetto
nuovo = S.rifatto(dati, "t.docx", nudo([*PRIMA, *[LIBRI[k] for k in (1, 5, 3, 0, 4, 7, 9, 2)], *DOPO]))
ver(nuovo and com_e(nuovo) == [*PRIMA, *[LIBRI[k] for k in (1, 5, 3, 0, 4, 7, 9, 2)], *DOPO], "riscritto per intero in un altro ordine", nuovo and com_e(nuovo))
nuovo = S.rifatto(dati, "t.docx", nudo([*PRIMA[:3], PRIMA[3] + " Fine.", PRIMA[4], *LIBRI, *DOPO]))
ver(nuovo and com_e(nuovo)[5:15] == LIBRI, "una riga cambiata altrove: le voci non si toccano")

# gli asterischi dell'AI
pulisci = lambda testo, chiesto="metti in ordine", letto="Vita in salina, 2004", azione="cambia_testo", file="Documenti/t.docx", **a: G.pulito({**stato(chiesto), "documenti_letti": {"Documenti/t.docx": letto}}, {"azione": azione, "file": [file], "testo": testo, **a})  # noqa: E731
ver(pulisci("Amodio C., *Vita in salina*, 2004.\nFerri, _Mulini_, 2006.", cerca="*Vita in salina*")[0] == {"azione": "cambia_testo", "file": ["Documenti/t.docx"], "testo": "Amodio C., Vita in salina, 2004.\nFerri, Mulini, 2006.", "cerca": "Vita in salina"}, "via dal testo e da quello che cerca")
for nome, t in (("una nota", "Prezzo* 30 euro\n*IVA inclusa"), ("un conto", "3 * 4 * 5 = 60"), ("da firmare", "Firma ________ Data ____"), ("un nome di file", "vedi foto_mare_1.jpg e a_b_c"), ("un elenco", "* pane\n* latte"), ("il segno della nota", "(*) dato stimato (*)"), ("coperto", "Pietro c***o di nome")):
    ver(pulisci(t)[0]["testo"] == t, f"resta com'e': {nome}", pulisci(t)[0]["testo"])
ver(pulisci("Il *menu* nuovo", letto="Il *menu* vecchio")[0]["testo"] == "Il *menu* nuovo", "nel documento gli asterischi c'erano")
ver(pulisci("Il *menu*", chiesto="scrivi proprio *menu* con gli asterischi")[0]["testo"] == "Il *menu*", "li ha chiesti lui")
ver(pulisci("Il *menu*", file="Documenti/t.md")[0]["testo"] == "Il *menu*", "in un testo semplice restano")
ver("corsivo nuovo" in pulisci("*Mulini*", chiesto="metti in corsivo i titoli")[1] and not pulisci("*Mulini*", chiesto="lascia i titoli in corsivo")[1], "un corsivo nuovo non si racconta", pulisci("*Mulini*", chiesto="metti in corsivo i titoli"))
ver(G.pulito(stato("fammi un word"), {"formato": "word", "titolo": "*Libri*", "sezioni": [{"titolo": "", "testo": "Ferri, *Mulini*, 2006"}]})[0] == {"formato": "word", "titolo": "Libri", "sezioni": [{"titolo": "", "testo": "Ferri, Mulini, 2006"}]}, "anche in un documento nuovo")
ver(G.pulito(stato("x"), {"formato": "testo", "sezioni": "*a*"})[0]["sezioni"] == "*a*" and G.pulito(stato("x"), {"azione": "sposta", "file": ["*.docx"], "testo": "*a*"})[0]["testo"] == "*a*", "le altre chiamate no")

# la nota, e la chiamata rifatta a modo suo
LETTO = {"Documenti/tesina saline.docx": "\n".join(nudo([*PRIMA, *LIBRI, *DOPO]))}
scritti = []


async def prendi(_dove):
    return dati, "tesina saline.docx", "Documenti/tesina saline.docx"


async def esegui(_stato, _nome, a, pronto=False, suoi=None):
    scritti.append((a, suoi, pronto, _stato.get("gia_permessi")))
    return "Scritto Documenti/tesina saline.docx (9 KB), controllato."
s = stato(CHIESTO)
detto = asyncio.run(B.nota(s, CHIESTO, LETTO, prendi))
ver("GIA' PRONTA" in detto and "Tosetti (2014)" in detto and '"testo": "PRONTO"' in detto and "sostituisci" not in detto and s["bibliografia"]["in"] == "Documenti/tesina saline.docx", "la nota", detto)
ver(asyncio.run(B.nota(stato("correggi la tesina"), "correggi la tesina", LETTO, prendi)) == "" and asyncio.run(B.nota({**stato(CHIESTO), "modo": "piano"}, CHIESTO, LETTO, prendi)) == "", "se non lo chiede, o si pianifica, niente")
# «non toglierli»: in ordine si', e i doppi restano e si dicono
NO = "In tesina saline.docx metti la bibliografia in ordine alfabetico, ma i doppioni non toglierli, segnali soltanto. Salva sopra."
TUTTI = [LIBRI[k] for k in (1, 6, 5, 8, 3, 4, 0, 7, 9, 2)]
detto = asyncio.run(B.nota(sn := stato(NO), NO, LETTO, prendi))
ver(sn["bibliografia"]["che"] == (True, False) and sn["bibliografia"]["voci"] == nudo(TUTTI) and "l'ho lasciato: «Amodio C., Vita in salina" in detto and "Tolte" not in detto, "i doppi restano, e si dicono", detto)
DUE = nudo([*PRIMA, LIBRI[0], LIBRI[0].replace("Editrice", "vol. 2, Editrice"), *LIBRI[1:4], *DOPO])
due = documento(DOC / "x.docx", DUE)


async def prendi_due(_dove):
    return due, "x.docx", "Documenti/x.docx"
detto = asyncio.run(B.nota(stato(CHIESTO), CHIESTO, {"Documenti/x.docx": "\n".join(DUE)}, prendi_due))
ver("possono essere due libri e non l'ho tolto: «Ferri L., Il sale e la terra, vol. 2" in detto and "Non ho tolto nessun libro" in detto, "il volume 2 resta, e si dice", detto)
a_mano = {"azione": "cambia_testo", "file": ["tesina saline.docx"], "cerca": "Bibliografia\n" + "\n".join(nudo(LIBRI)), "testo": "Bibliografia\n" + "\n".join(IN_FILA)}
ver(B.sua(s, "cambia_testo", a_mano) and B.sua(s, "sposta_righe", {"file": ["tesina saline.docx"], "ordina": "nome"}) and B.sua(s, "scrivi", {"azione": "scrivi", "file": ["Documenti/tesina saline (2).docx"], "testo": "\n".join(nudo([*PRIMA, *IN_FILA]))}), "in qualunque modo la riscriva, vale quella pronta")
ver(not B.sua(s, "cambia_testo", {"file": ["tesina saline.docx"], "cerca": "Il sale partiva", "testo": "Il sale viaggiava"}) and not B.sua(s, "cambia_testo", {**a_mano, "file": ["altro.docx"]}) and not B.sua(s, "scrivi", {"file": ["lista.txt"], "testo": "pane"}), "le altre modifiche passano")
esito = asyncio.run(B.fai(s, a_mano, prendi, esegui))
import base64  # noqa: E402
ver(len(scritti) == 1 and com_e(base64.b64decode(scritti[0][1]["dati"])) == [*PRIMA, *IN_FILA, *DOPO] and scritti[0][0]["sostituisci"] and scritti[0][3] and "gia_permessi" not in s and "cambiata solo la bibliografia" in esito, "l'ha scritta l'app", (esito, scritti and scritti[0][0]))
ver("NON SCRITTO ANCORA" in asyncio.run(B.fai(s, a_mano, prendi, esegui)) and not B.sua(s, "cambia_testo", a_mano) and len(scritti) == 1, "rifatta dopo: si ferma una volta, e ripetuta uguale passa")

# la richiesta intera, quando ai_router.py ha le sue righe
if hasattr(R, "bibliografia_in_ordine"):
    for nome, mossa in (("la chiamata corta", {"azione": "scrivi", "file": ["Documenti/tesina saline.docx"], "testo": "PRONTO", "sostituisci": True}), ("a mano, con gli asterischi", a_mano), ("risponde senza farlo", None)):
        pulita()
        documento(DOC / "tesina saline.docx", [*PRIMA, *LIBRI, *DOPO])
        r, volte = jack(CHIESTO, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/tesina saline.docx"]})], *([[("pc_file_cambia", mossa)]] if mossa else []), *["Fatto: la bibliografia è in ordine, ho tolto i due doppi. Nel testo citi Tosetti (2014), che in bibliografia non c'è."] * 4)
        ver(com_e((DOC / "tesina saline.docx").read_bytes()) == [*PRIMA, *IN_FILA, *DOPO] and [p.name for p in DOC.iterdir()] == ["tesina saline.docx"], f"dal vivo: {nome}", (com_e((DOC / "tesina saline.docx").read_bytes()), [p.name for p in DOC.iterdir()]))
    for modo, risposta, domande, come in (("auto", "", 0, IN_FILA), ("manuale", "", 1, IN_FILA), ("manuale", "L'utente NON ha dato il permesso: non e' stato fatto.", 1, LIBRI)):
        pulita()
        documento(DOC / "tesina saline.docx", [*PRIMA, *LIBRI, *DOPO])
        RISPOSTA[0] = risposta
        jack(CHIESTO, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/tesina saline.docx"]})], [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/tesina saline.docx"], "testo": "PRONTO"})], *["Ecco com'è andata."] * 4, modo=modo)
        chieste = [d for d in DOMANDE if d and d[0] != "lettura"]
        ver(bool(chieste) == bool(domande) and com_e((DOC / "tesina saline.docx").read_bytes()) == [*PRIMA, *come, *DOPO], f"il permesso in {modo}{', e dice di no' if risposta else ''}", (chieste, com_e((DOC / "tesina saline.docx").read_bytes())[5:8]))
    RISPOSTA[0] = ""
    pulita()
    documento(DOC / "tesina saline.docx", [*PRIMA, *LIBRI, *DOPO])
    jack(NO, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/tesina saline.docx"]})], *["Ho messo in ordine la bibliografia, e i doppioni li ho lasciati."] * 4)
    ver(com_e((DOC / "tesina saline.docx").read_bytes()) == [*PRIMA, *TUTTI, *DOPO], "dal vivo: «i doppioni non toglierli»", com_e((DOC / "tesina saline.docx").read_bytes()))

# i testi enormi
da = time.perf_counter()
for t in ("bibliografia in ordine " * 9000, "due volte " * 20000, "*" * 60000, "*a " * 30000, "_a" * 30000, "Ferri L., " * 9000, "bibliografia non togliere i doppioni " * 2000, "bibliografia doppioni togli " * 2000, "bibliografia due volte non lasciarne uno " * 2000, "non " * 20000, "\t" * 60000):
    B.chiesto_cosa(t), B.voce(t), B.voce(t[:890]), G._senza(t, ""), B.mancano([t, "(" + t[:250] + ")"], 0, 0)
quasi_uguali = [f"Ferri L., Il sale, Molo {chr(65 + i % 26) * (i // 26 + 1)}, 2011" for i in range(400)]
B.ordine(quasi_uguali), B._quasi(quasi_uguali)
ver(time.perf_counter() - da < 3, "svelto sui testi enormi", time.perf_counter() - da)
fine()
