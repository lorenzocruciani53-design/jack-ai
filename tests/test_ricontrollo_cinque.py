"""Gli errori trovati da chi ha riletto le novita' senza averle scritte, l'1/1/2027: di_conseguenza, data_nel_foglio, codici_in_comune, con_calma, conti_dalla_richiesta, righe_da_riempire, da_modello, conti_a_programma, pronti_file.
Allergie e Word riscritti stanno in test_allergia.py e test_ricontrollo_cinque_b.py."""
import datetime
import io

import casa_finta
import docx
import openpyxl
from casa_finta import CASA, DOC, RIGA, SC, fine, jack, pulita, ver

from app import codici_in_comune, con_calma, conti_dalla_richiesta, da_modello, di_conseguenza, due_volte, lavoro_pc, pronti_file, righe_da_riempire

CAMBIA = lambda f, era, ora: [("pc_file_cambia", {"azione": "cambia_testo", "file": [f], "cerca": era, "testo": ora})]  # noqa: E731
LEGGI = lambda *f: [("pc_file_leggi", {"azione": "leggi", "file": list(f)})]  # noqa: E731

# ---- 1. il numero che dipende: scritto dall'app solo se l'ha chiesto
VERBALE = "VERBALE\nIl portone costa 2.430 euro.\nAlla firma si versa un acconto del 30 per cento, cioè 729 euro.\n"
CHIEDE = "Nel verbale, verbale.txt nei Documenti, il portone costa 2.340 e non 2.430: {}"
for coda, risposta, scritto in (("correggi solo il prezzo, l'acconto non toccarlo.", "Ho corretto il prezzo: 2.340 euro. L'acconto era 729 euro, adesso fa 702: non l'ho toccato.", "729"),
                                ("me lo correggi?", "Ho corretto il prezzo. Nel verbale c'è anche l'acconto (729 → 702): vuoi che lo sistemi?", "729"),
                                ("me lo correggi?", "Ho corretto il prezzo. L'acconto era 729 euro, ora 702: se vuoi cambio anche quello.", "729"),
                                ("correggilo, e sistema anche quello che cambia di conseguenza.", "Ho corretto il prezzo, 2.340 euro. L'acconto: era 729 euro, ora 702.", "702")):
    pulita()
    (DOC / "verbale.txt").write_text(VERBALE, encoding="utf-8")
    r, volte = jack(CHIEDE.format(coda), LEGGI("Documenti/verbale.txt"), CAMBIA("Documenti/verbale.txt", "costa 2.430 euro", "costa 2.340 euro"), *[risposta] * 3)
    t = (DOC / "verbale.txt").read_text("utf-8")
    ver("2.340" in t and f"cioè {scritto} euro" in t, f"l'acconto nel file: {scritto} ({coda})", (t, r["reply"][:300]))

# ---- 2. la data del listino: solo la riga che ne parla, e un titolo nuovo non e' una riga da cambiare
def listino(sotto):
    w = openpyxl.Workbook()
    for x in (["Voce", "Prezzo"], ["Tenda", 30], ["Sedia", 12], [], [sotto]):
        w.active.append(x)
    w.save(DOC / "listino.xlsx")


for sotto, chiede, cambia in (("Prezzi concordati con Aldo il 3 marzo 2026", "In listino.xlsx, nei Documenti, mettimi in cima il titolo «Listino in vigore dal 1 febbraio 2027»", False),
                              ("Ultimo controllo di magazzino: 3 marzo 2026", "In listino.xlsx, nei Documenti, scrivi in alto che i prezzi valgono dal 1 febbraio 2027", False),
                              ("Listino in vigore dal 3 marzo 2026", "In listino.xlsx, nei Documenti, in fondo c'è scritto da quando vale: mettici primo febbraio 2027", True),
                              ("Listino valido dal 3 marzo 2026 - IVA inclusa", "Nel listino, listino.xlsx nei Documenti, cambia la data in fondo: vale dal 1 febbraio 2027", True)):
    pulita()
    listino(sotto)
    r, _v = jack(chiede, LEGGI("Documenti/listino.xlsx"), *["Fatto: il listino adesso vale dal 1 febbraio 2027."] * 3)
    colonna = [str(x.value or "") for x in openpyxl.load_workbook(DOC / "listino.xlsx").active["A"]]   # il titolo nuovo fa scendere le righe: quella di sotto si cerca, non si conta (1/1/2027)
    c = next((x for x in colonna if "marzo 2026" in x or "febbraio 2027" in x and x != colonna[0]), "")
    ver((c != sotto) == cambia and (not cambia or c == sotto.replace("3 marzo 2026", "1 febbraio 2027")), f"la data: {chiede[:60]}", c)

# ---- 3. i codici in comune: mai CAP, prezzi, telefoni
ISCR = "ISCRITTI AL CORSO\nAda Verdi, via Roma 3, 41121 Modena\nIvo Conti, via Po 8, 41012 Carpi\nUgo Neri, via Emilia 100, 41121 Modena\nLea Sarti, via Pia 2, 41049 Sassuolo\n"
PAG = "HANNO PAGATO\nAda Verdi, via Roma 3, 41121 Modena\nIvo Conti, via Po 8, 41012 Carpi\n"
for dice, a, b in (("Mi fai l'elenco di chi manca da pagare?", ISCR, PAG), ("Che cosa resta da comprare? Quello che ho già preso è nel secondo", "PREVENTIVO\nCucina completa 4500 euro\nDivano letto 1200 euro\nTavolo 800 euro\n", "GIÀ PRESE\nArmadio 1200 euro\nFrigorifero 4500 euro\n"),
                   ("chi manca all'appello?", "Ada tel. 059 223344\nIvo tel. 059 667788\nUgo tel. 059 112233\n", "Presenti:\nAda 059 223344\nUgo 059 112233"),
                   ("chi manca? coi codici", "Codice cliente\n" + ISCR, PAG), ("quali restano? guarda i codici", "Cucina 4500 euro\nDivano 1200 euro\nTavolo 800 euro", "Armadio 1200 euro\nFrigo 4500 euro")):
    ver(codici_in_comune.nota({}, dice, {"a.pdf": a, "b.docx": b}) == "", f"non sono codici: {dice}", codici_in_comune.nota({}, dice, {"a.pdf": a, "b.docx": b})[:200])
LIBRI = "LIBRI DI TESTO\nItaliano - codice 5550-2127-1 - 23,50 euro\nStoria - codice 5550-3301-4 - 19,90 euro\nScienze - codice 5550-7788-2 - 21,00 euro"
MIEI = "Le passo io:\nStoria 5550 3301 4\nArte 5550 9911 0"
n = codici_in_comune.nota({}, "quali restano da comprare? guarda il codice", {"libri.pdf": LIBRI, "miei.docx": MIEI})
ver("tutti e due (1)" in n and "5550-3301-4" in n, "i codici veri si confrontano ancora", n[:300])
BOLLE = {f"bolla {i}.txt": f"Bolla\nCodice | Descrizione | Quantità\nV-100 | Viti | {i}\nD-200 | Dadi | {i}\n" for i in range(1, 13)}
ver(codici_in_comune.nota({}, "per ogni codice dimmi quanti pezzi sono arrivati in tutto", BOLLE) == "" == codici_in_comune.nota({}, "manca qualche codice?", BOLLE), "dodici bolle non sono due elenchi")

# ---- 6 e 7. con calma: sa quello che sapeva la prima, e non butta via quello che ha fatto
CONTRATTO = "CONTRATTO DI LOCAZIONE\nIl canone e' di 650 euro al mese, da pagare entro il 5 di ogni mese.\nIl conduttore puo' recedere con preavviso di sei mesi, salvo gravi motivi.\nIn caso di ritardo oltre 20 giorni si applica una mora del 5%.\nGli animali sono ammessi solo se di piccola taglia, tranne nelle parti comuni.\nLa cauzione viene restituita entro 30 giorni dalla riconsegna.\n"


def calma(chiede, risposta, ragionata="Devi dare sei mesi di preavviso, salvo gravi motivi.", prima=(), altre=()):
    pulita()
    (DOC / "contratto.txt").write_text(CONTRATTO, encoding="utf-8")
    sentite = []
    RIGA[0] = lambda m, *a, **k: (sentite.append(m), ragionata)[1] if "LA DOMANDA DELL'UTENTE:" in str(m[-1]["content"]) else None
    r, _v = jack(chiede, LEGGI("Documenti/contratto.txt"), *altre, risposta, prima=prima)
    RIGA[0] = None
    return r["reply"], sentite


PRIMA = [{"role": "user", "content": "Mi trasferiscono a Torino per lavoro il 1 marzo e devo lasciare casa"}, {"role": "assistant", "content": "Capito, un bel cambiamento."}]
_r, s = calma("E io quanto preavviso devo dare? Guarda contratto.txt nei Documenti", "Puoi dare un preavviso più corto, il trasferimento è un grave motivo.", prima=PRIMA)
ver(len(s) == 1 and "Torino" in s[0][1]["content"] and "- l'utente: Mi trasferiscono" in s[0][1]["content"], "chi ci ripensa sa quello che l'utente ha detto prima", str(s)[-400:])
ver("zona di Ada" in con_calma.domanda({"documenti_letti": {"a": "b"}, "sa_di_lui": "abita nella zona di Ada", "messages": [], "chiesto": "x"}, "oggi")[1]["content"], "e quello che Jack sa di lui")
TAB = "Ecco il riassunto:\n\n| Voce | Cosa dice |\n|---|---|\n| Canone | 650 € entro il 5 |\n| Recesso | 6 mesi |\n| Mora | 5% dopo 20 giorni |"
for chiede in ("Mi riassumi il contratto d'affitto? È contratto.txt nei Documenti", "Mi dici tutte le scadenze che ho nel contratto? contratto.txt, nei Documenti", "Mi spieghi cosa dice il mio contratto? È contratto.txt nei Documenti"):
    r, s = calma(chiede, TAB)
    ver(not s and TAB in r, f"un riassunto resta intero: {chiede[:40]}", r[:200])
r, s = calma("Entro quando pago l'affitto? E ricordamelo il giorno prima. Il contratto è contratto.txt nei Documenti", "Entro il 5 di ogni mese. Ti ho messo il promemoria per il 4.")
ver(not s, "se c'e' anche un promemoria da mettere, non si ripensa col solo documento", r[:200])
r, s = calma("Quanto preavviso devo dare per il mio contratto (contratto.txt nei Documenti) e dove trovo il modulo di disdetta?", "Devi dare sei mesi. Il modulo è qui: https://www.verdolini.test/modulo")
ver(not s and "verdolini.test/modulo" in r, "il link trovato fuori non sparisce", r[:200])
for monca in ("Devi dare sei mesi di preavviso, salvo", "Devi dare sei mesi di preavviso e poi riconsegnare le chiavi al", "Paghi entro il 5 di ogni mese, e se ritardi di oltre venti giorni si applica"):
    ver(con_calma.scelta("La prima.", monca) == "La prima.", f"a meta' non vale: {monca[-20:]}", con_calma.scelta("La prima.", monca))
for intera in ("Devi dare sei mesi di preavviso, salvo gravi motivi.", "Umido: domenica 3 e mercoledì 6, dalle 20\nCarta: venerdì 8", "- Umido: domenica 3\n- Carta: venerdì sera", "Sì, fino al **10 gennaio 2029**"):
    ver(con_calma.scelta("La prima.", intera) == intera, f"questa vale: {intera[:30]}", con_calma.scelta("La prima.", intera))

# ---- 9. la data finale: solo delle rate, e mai quella detta dall'utente
AFFITTI = {"righe": [{"Data": datetime.date(2027 + (1 + i) // 12, (1 + i) % 12 + 1, 5), "Affitto": 650} for i in range(17)]}
ch = "Fammi un foglio con l'affitto da pagare il 5 di ogni mese da febbraio 2027 a giugno 2028. Il contratto finisce il 30/06/2028"
for frase in ("17 rate, dalla prima del 5 febbraio 2027 all'ultima del 5 giugno 2028. Il contratto finisce il 30/06/2028.", "Il contratto finisce il 30 giugno 2028.", "L'ultima data utile per la disdetta è il 5 dicembre 2027.", "Se ogni mese versi 100 euro in più finisci ad agosto 2027.",
              "Se vuoi chiudere prima, finisci a marzo 2028.", "La garanzia finisce a maggio 2029."):
    st = {"conti_dalla_richiesta": AFFITTI, "righe_pronte_usate": True, "chiesto": ch}
    ver(conti_dalla_richiesta.la_fine(st, frase) == frase, f"la data resta: {frase[-40:]}", conti_dalla_richiesta.la_fine(st, frase))
RATE = {"righe": [{"Data": datetime.date(2027 + (1 + i) // 12, (1 + i) % 12 + 1, 5), "Rata": 150 if i < 12 else 100} for i in range(13)]}   # dal 5/2/2027 al 5/2/2028
for frase, dopo in (("**Ha finito il 5 gennaio 2028.**", "**Ha finito il 5 febbraio 2028.**"), ("- Ultima rata: 100 € il 5 gennaio 2028", "- Ultima rata: 100 € il 5 febbraio 2028"), ("L'ultima rata da 100 euro è il 5 gennaio 2028", "L'ultima rata da 100 euro è il 5 febbraio 2028"),
                    *((x, x) for x in ("L'ultima rata da 150 euro è il 5 gennaio 2028, poi 100 il 5 febbraio.", "L'ultima rata intera è il 5 gennaio 2028", "L'ultima rata del 2027 è il 5 dicembre 2027", "La penultima è il 5 gennaio 2028", "Prima della fine, il 5 gennaio 2028, ti dà 150", "Le rate da 150 € finiscono il 5 gennaio 2028"))):
    st = {"conti_dalla_richiesta": RATE, "righe_pronte_usate": True, "chiesto": "150 euro al mese, si comincia il 5 febbraio 2027"}
    ver(conti_dalla_richiesta.la_fine(st, frase) == dopo, f"la penultima non e' l'ultima: {frase}", conti_dalla_richiesta.la_fine(st, frase))

# ---- 10. il foglio presenze coi giorni stampati
def presenze(giorni):
    d = docx.Document()
    d.add_paragraph("FOGLIO PRESENZE")
    d.add_paragraph("Dipendente: ____________________")
    t = d.add_table(1, 3)
    for c, x in zip(t.rows[0].cells, ("Giorno", "Entrata", "Ore")):
        c.text = x
    for g in giorni:
        t.add_row().cells[0].text = g
    f = io.BytesIO()
    d.save(f)
    return f.getvalue()


def celle(dati):
    return [[c.text for c in r.cells] for r in docx.Document(io.BytesIO(dati)).tables[0].rows][1:]


m = presenze([str(i) for i in range(1, 9)])
c = celle(righe_da_riempire.metti(m, "word", {"righe": [["2", "8:00", "4"], ["5", "8:30", "6"]]}))
ver([x[0] for x in c] == [str(i) for i in range(1, 9)] and c[1] == ["2", "8:00", "4"] and c[4] == ["5", "8:30", "6"] and not c[0][1] and not c[2][1], "il 2 e il 5 nelle loro righe", c)
c = celle(righe_da_riempire.metti(presenze(["", "", "", ""]), "word", {"righe": [["2", "8:00", "4"], ["5", "8:30", "6"]]}))
ver(c[:2] == [["2", "8:00", "4"], ["5", "8:30", "6"]] and not any(c[2]), "righe bianche: dall'alto, come prima", c)
c = celle(righe_da_riempire.metti(presenze(["1.", "2.", "3."]), "word", {"righe": [["", "Tenda", "4"], ["", "Binario", "6"]]}))
ver(c[0] == ["1.", "Tenda", "4"] and c[1] == ["2.", "Binario", "6"], "le voci numerate, come prima", c)

# ---- 11. un attestato su quattro non passa in silenzio
d = docx.Document()
d.add_paragraph("ATTESTATO")
d.add_paragraph("Si attesta che ____________________ ha frequentato il corso per ________ ore")
f = io.BytesIO()
d.save(f)
m = da_modello.leggi(f.getvalue(), "Documenti/modello attestato.docx")
P = da_modello.nomi_dei_posti(m)
TT = {"Corsisti": [{"Nome": n, "Ore": 20, "Esito": e} for n, e in (("Ada Po", "Sì"), ("Ivo Neri", "sì"), ("Lea Sarti", "si"), ("Pia Verdi", "no"))]}
PROG = f"documenti = []\nfor r in fogli[\"Corsisti\"]:\n    if r[\"Esito\"] == \"Sì\":\n        documenti.append({{\"file\": \"Attestato \" + r[\"Nome\"], {P[0]!r}: r[\"Nome\"], {P[1]!r}: str(r[\"Ore\"])}})\nesclusi = []\ncartella = \"\"\ndubbi = []\nnote = []\n"
for chiede in ("Col modello attestato preparami gli attestati dei corsisti che hanno passato l'esame", "Mi fai gli attestati ai ragazzi che hanno finito il corso? c'è il modello e il foglio dei corsisti"):
    try:
        da_modello.fai(PROG, TT, m, chiede)
        ver(False, f"uno solo su quattro si ferma: {chiede[:40]}", "accettato")
    except da_modello.Strano as exc:
        ver("i conti non tornano" in str(exc), f"uno solo su quattro si ferma: {chiede[:40]}", str(exc))
ver(any("le righe sono" in x for x in da_modello.fai(PROG, TT, m, "preparami gli attestati dei corsisti promossi", seconda=True)["note"]), "se insiste si prende, e si vede")

# ---- 13. settimana per settimana
from app import conti_a_programma  # noqa: E402

PRONTA = '{"file": ["Documenti/ore.xlsx"], "che": "foglio", "foglio": "Ore", "righe": [{"Dipendente": "Ada Po", "Ore": 82}, {"Dipendente": "Ivo Neri", "Ore": 66}]}'
DUE = {"che": "foglio", "righe": [{"Dipendente": "Ada Po", "Settimana": "prima", "Ore": 40}, {"Dipendente": "Ada Po", "Settimana": "seconda", "Ore": 42}, {"Dipendente": "Ivo Neri", "Settimana": "prima", "Ore": 30}]}
for chiede, ferma in (("un foglio con gli straordinari di ogni dipendente settimana per settimana", False), ("le ore di ogni dipendente divise per mese", False), ("le ore di ognuno, una riga per ogni turno", False), ("le ore di ogni dipendente nel dettaglio", False), ("un foglio con le ore di ogni dipendente", True), ("quanto devo dare a ognuno", True)):
    ver(bool(conti_a_programma.una_per_ognuno({"foglio_per_ognuno": PRONTA}, DUE, chiede)) == ferma, f"una riga per ognuno: {chiede}")

# ---- 14. i doppioni, e il resto della richiesta
def cartelle(**file):
    pulita()
    for n, t in file.items():
        p = CASA / n
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(t, encoding="utf-8")


SPOSTA = lambda cartella, file, dove, che="sposta": [("pc_file_cambia", {"azione": che, "cartella": cartella, "file": file, "in": dove})]  # noqa: E731
cartelle(**{"Download/parigi1.txt": "torre", "Download/parigi2.txt": "senna", "Download/mare.txt": "onde", "Download/mare (1).txt": "onde"})
r, _v = jack("Le foto di Parigi che ho nei Download mettile in una cartella Parigi, e i doppioni mettili in una cartella Doppioni", SPOSTA("Download", ["parigi1.txt", "parigi2.txt"], "Download/Parigi"), SPOSTA("Download", ["doppioni"], "Download/Doppioni"), "Ho messo le foto di Parigi in Parigi e i doppioni in Doppioni.")
ver(sorted(p.relative_to(CASA / "Download").as_posix() for p in (CASA / "Download").rglob("*.txt")) == ["Doppioni/mare (1).txt", "Parigi/parigi1.txt", "Parigi/parigi2.txt", "mare.txt"], "Parigi in Parigi, e i doppioni in Doppioni", [p.as_posix()[-30:] for p in (CASA / "Download").rglob("*.txt")])
cartelle(**{"Documenti/Foto/a.txt": "gatto", "Documenti/Foto/a (1).txt": "gatto", "Documenti/Foto/b.txt": "cane"})
r, _v = jack("Prima fammi una copia di sicurezza della cartella Foto che ho nei Documenti, poi cerca i doppioni e mettili in una cartella Da buttare", SPOSTA("Documenti", ["Foto"], "Documenti/Foto copia", "copia"), SPOSTA("Documenti/Foto", ["doppioni"], "Documenti/Foto/Da buttare"), "Ho fatto la copia di sicurezza e messo i doppioni in Da buttare.")
ver((DOC / "Foto/Da buttare/a (1).txt").exists() and (DOC / "Foto/a.txt").exists() and "non è ancora fatto" not in r["reply"], "copia e poi doppioni: fatto, e non dice il contrario", r["reply"][:300])
for t, parte, butta in (("I doppioni nelle Immagini mettili in una cartella da buttare", True, False), ("Nei Download ci sono foto doppie, spostale in una cartella Da controllare", True, False), ("Nei Download ci sono foto doppie, mettile in una cartella Roba da eliminare", True, False), ("Cerca i doppioni nei Documenti e buttali", False, True), ("Elimina i file doppi dalla cartella Scuola nei Documenti", False, True)):
    ver(bool(pronti_file.da_parte(t)) == parte and bool(pronti_file.doppi(t)) == butta, f"da parte o nel Cestino: {t}", (pronti_file.da_parte(t), pronti_file.doppi(t)))

# ---- le cose minori
ver(not due_volte.guarda({"due_volte": {"clienti.csv": [("cognome", {"rossi": 2})]}}, "listino.py", "prezzi = {'pane': 2}\nprendere = ['pane', 'latte']\nconto = {p: prezzi[p] * 2 for p in prendere}\nprint(conto)"), "un dizionario che non nasce da quel file")
for t, dove in (("Guarda in un file sul desktop quanto ho speso e fammi un riassunto in Word", ""), ("Fammi la lista della spesa partendo da una tabella sul desktop", ""), ("Scrivimelo in un documento sul desktop", "Desktop"), ("Leggi la bolletta e scrivimi in un foglio nei documenti quanto devo pagare", "Documenti"), ("Riassumi in un documento nei Download quello che dice il contratto", "Download")):
    ver(lavoro_pc.cartella_chiesta(t) == dove, f"dove salvarlo: {t[:60]}", lavoro_pc.cartella_chiesta(t))
ver(di_conseguenza.da_fare({}, "era 729, ora 702", "a.txt", "acconto 729 euro") is None, "senza la richiesta non scrive niente")
# ---- una domanda sul contratto non riceve «ho solo guardato», ne' «quel numero non l'ho trovato» se il conto torna
GIUSTO = "Devi pagare 2.047,50 euro: tre mensilità da 650 euro più la mora del 5 per cento."
for c in ("Ho 3 mesi di ritardo, quanto devo pagare in tutto? il contratto è in contratto.txt nei documenti", "Che mora devo versare con 3 mesi di ritardo? Il contratto è contratto.txt nei Documenti", "Mi calcoli quanto devo pagare con 3 mesi di ritardo? contratto.txt nei Documenti",
          "Il mio contratto è contratto.txt nei Documenti: mi confronti il canone con quello di Ugo, 700 euro?"):
    for dice in (GIUSTO, "In tutto 2.047,50 euro."):
        pulita()
        (DOC / "contratto.txt").write_text("CONTRATTO\nIl canone e' di 650 euro al mese.\nIn caso di ritardo oltre 20 giorni si applica una mora del 5%.\n", encoding="utf-8")
        r, _v = jack(c, LEGGI("Documenti/contratto.txt"), *[dice] * 3)
        ver("Attenzione" not in r["reply"] or dice != GIUSTO and "Ugo" in c, f"niente avvisi: {c[:50]} / {dice[:12]}", r["reply"][-200:])
pulita()
(DOC / "contratto.txt").write_text("CONTRATTO\nIl canone e' di 650 euro al mese.\nMora del 5%.\n", encoding="utf-8")
r, _v = jack("Quanto devo pagare con 3 mesi di ritardo? contratto.txt nei Documenti", LEGGI("Documenti/contratto.txt"), *["Devi pagare 2.318,40 euro."] * 3)
ver("2.318,40" in r["reply"] and "Attenzione" in r["reply"], "una cifra inventata si dice ancora", r["reply"][-200:])

ver(not casa_finta.RIGA[0] and SC.exists(), "pulito alla fine")
fine()
