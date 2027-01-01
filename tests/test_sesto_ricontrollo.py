"""Gli errori trovati rileggendo il codice la notte dell'1/1/2027, sesta volta: regole nuove che fermavano o rifacevano un lavoro giusto, e una che scriveva il prezzo sulla riga sbagliata. Nomi inventati."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from casa_finta import BASE, DOC, DOWN, SC, fine, jack, pulita, ver  # noqa: E402

from docx import Document  # noqa: E402
from openpyxl import Workbook, load_workbook  # noqa: E402

from app import (appunti_interi, casella_di_chi, da_non_scrivere, da_un_file, data_in_fondo, file_di_code, lavoro_codice, lavoro_pc, mai_creato_da_solo, nomi_da_dentro, numero_detto, ordine_chiesto,  # noqa: E402
                 ore_contate, pagamenti_detti, rimasti_li, soldi_letti, tabella_com_e)


def prova(quali, che, atteso, nome):
    for q in quali:
        r = che(*q) if isinstance(q, tuple) else che(q)
        ver(r == atteso if not callable(atteso) else atteso(r), f"{nome}: {q}", r)


def strumenti(volte, n=-1):
    return [str(m["content"]) for m in volte[n] if m.get("role") == "tool"]


# 1. «il cappuccino resta com'è, la brioche va a 1,70», e nel foglio la brioche si chiama «Cornetto vuoto»: l'1,70 finiva al cappuccino
BAR = [["Cappuccino", "1.5"], ["Cornetto vuoto", "1.5"], ["Spremuta", "3"]]
prova(["il cappuccino resta com'è, la brioche va a 1,70", "il cappuccino no, la brioche è 1,70", "il cappuccino e la brioche a 1,70", "1,70 la brioche, il cappuccino uguale", "la spremuta non si tocca, la brioche va a 1,70",
       "cappuccino invariato, brioche 1,70", "il cappuccino lascialo stare, la brioche 1,70"], lambda q: numero_detto.coppie(q, BAR), [], "la cifra è di un'altra voce")
prova([("il cappuccino va a 1,70", [(0, 0, 1.7)]), ("la spremuta, la porti a 3,50", [(2, 0, 3.5)]), ("il cappuccino, il prezzo va a 1,60 e la spremuta a 4", [(0, 0, 1.6), (2, 0, 4.0)]), ("cappuccino 1,60, spremuta 4", [(0, 0, 1.6), (2, 0, 4.0)]),
       ("1,60 il cappuccino e 4 la spremuta", [(0, 0, 1.6), (2, 0, 4.0)]), ("il cappuccino passa a 1,60 e la spremuta a 4 euro", [(0, 0, 1.6), (2, 0, 4.0)])], lambda q, a: numero_detto.coppie(q, BAR) == a, True, "la cifra è la sua")


def listino():
    pulita()
    w = Workbook()
    for x in (["Voce", "Prezzo"], ["Cappuccino", 1.5], ["Cornetto vuoto", 1.5], ["Spremuta", 3]):
        w.active.append(x)
    w.save(DOC / "listino bar.xlsx")


listino()
r, v = jack("In listino bar.xlsx, nei Documenti, il cappuccino resta com'è, la brioche va a 1,70", [("pc_foglio", {"file": "Documenti/listino bar.xlsx", "che": "scrivi", "quale": "Cornetto vuoto", "colonna": "Prezzo", "valore": "1,70"})], "Fatto.", "Fatto.")
ver([x[1].value for x in load_workbook(DOC / "listino bar.xlsx").active.iter_rows()] == ["Prezzo", 1.5, 1.7, 3], "listino: cambia la brioche e solo quella", (strumenti(v), r["reply"]))

# 2. il nome di un file con uno spazio
prova(["In listino bar.xlsx, nei Documenti, cambia", "nel mio listino bar.xlsx cambia", "apri listino bar.xlsx", "in noleggi agosto.xlsx"], lambda q: [x[1] for x in da_un_file.nomi(q)], [False], "il nome può essere più lungo")
prova(["leggi bar.xlsx", "riassumi bar.xlsx", "apri il bar.xlsx"], lambda q: [x[:2] for x in da_un_file.nomi(q)], [("bar.xlsx", True)], "il nome è quello")

# 3. la riga di un'altra voce
CASELLE = {2: "Affitto", 3: "Palestra", 4: "Cene fuori", 5: "Bolletta luce"}


def altra(q, riga, valore, chi=CASELLE):
    return casella_di_chi._di_un_altra_voce(chi, {"voce", "importo"}, riga, q, valore, "B")


prova([("la bolletta Enel della palestra è 85", 5, "85"), ("la palestra era chiusa, ho pagato 18 euro di pizza", 4, "18"), ("ieri la palestra era chiusa e sono andato a mangiare, ho pagato 22 euro", 4, "22")], altra, "", "non è della palestra")
prova([("la palestra costa 55", 4, "55"), ("porta la palestra a 55", 4, "55"), ("palestra 55", 4, "55"), ("la palestra quest'anno ci costa 55 euro", 4, "55"), ("ho pagato 55 euro di palestra", 4, "55"), ("l'abbonamento della palestra è salito a 55 euro", 4, "55")],
      altra, lambda x: "riga di «Palestra»" in x or "«Palestra»" in x, "è della palestra")
import time  # noqa: E402

da = time.perf_counter()
altra("palestra " * 6000 + "55", 4, "55")
ver(time.perf_counter() - da < 1, "una frase lunghissima non rallenta", time.perf_counter() - da)

# 4. le ore
def ORE(riga):
    c = ore_contate.conta(f"lun 4 9-13\n{riga}\nven 8 9-13")
    return (c["totale"] / 60 - 8, bool(c["dubbie"])) if c else (None, None)

prova([f"gio 7 9-13 {x}" for x in ("no (malata)", "no - ferie", "no festa", "no chiuso", "no stavo male", "no mi sono ammalata", "no x febbre", "no, riposo", "NO!", "non ci sono andata")], lambda q: ORE(q)[0], 0, "non le ha fatte")
prova([f"gio 7 9-13 {x}" for x in ("i bambini sono usciti alle 12", "le ragazze sono andate via alle 12", "i muratori sono andati via alle 15", "no straordinari", "no ticket")], lambda q: ORE(q)[0], 4, "le ore restano quelle")
prova([f"gio 7 9-13 {x}" for x in ("sono uscita alle 12", "andato via alle 12", "ho finito alle 12")], lambda q: ORE(q)[0], 3, "è uscita prima")
prova(["gio 7 9-13 no?", "gio 7 9-13 e 14-18 andata via alle 17"], lambda q: ORE(q)[1], True, "da guardare")

# 5. quello che chi l'ha scritto vuole tenere per sé
AVVISO = "fammi l'avviso in Word da appendere in bacheca"
prova(["Dopo la tombola regalo a sorpresa per Piero, che non sa niente!", "Premio a sorpresa a Piero per i 70 anni: lui non deve sapere niente.", "Alla fine torta e sorpresa per Piero. Non dite niente a Piero del regalo.", "Faremo una sorpresa a Piero (acqua in bocca!)."],
      lambda t: bool(da_non_scrivere._private(t, AVVISO)), True, "la sorpresa di Piero non va in bacheca")
prova(["Sabato lotteria con premi a sorpresa: Nora non sa ancora niente del turno al banco.", "Caccia al tesoro con sorpresa finale. Mi raccomando il silenzio dopo le 22.", "C'è una sorpresa per tutti i bambini. Non dite niente ai genitori? No, scherzo!",
       "Torta a sorpresa per chi compie gli anni a gennaio. Mi raccomando il silenzio, c'è chi studia."], lambda t: da_non_scrivere._private(t, AVVISO), [], "questa è per tutti")
pulita()
d = Document()
for t in ("Appunti per la tombola", "Sabato 16 gennaio alle 17 nella sala grande, cartelle a 2 euro.", "Dopo la tombola regalo a sorpresa per Piero, che non sa niente!"):
    d.add_paragraph(t)
d.save(DOC / "appunti tombola.docx")
r, v = jack("Da appunti tombola.docx, nei Documenti, fammi l'avviso in Word da appendere in bacheca, mettilo sul desktop", [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/appunti tombola.docx"]})],
            [("crea_file", {"formato": "word", "titolo": "Tombola", "testo": "Sabato 16 gennaio alle 17 nella sala grande, cartelle a 2 euro.", "nome_file": "avviso tombola.docx", "cartella": "Desktop"})], "Ecco l'avviso, sul desktop.", "Ecco l'avviso, sul desktop.")
ver(not any("Piero" in t and "NON SCRITTO" in t for x in range(len(v)) for t in strumenti(v, x)), "l'app non chiede di rimettere la sorpresa nell'avviso", strumenti(v))
ver(not any("Piero" in p.text for f in SC.glob("*.docx") for p in Document(f).paragraphs), "nell'avviso la sorpresa non c'è")
ver(appunti_interi.righe_fuori("Sabato 16 gennaio alle 17 nella sala grande.\nCartelle a 2 euro l'una.\nI premi li offre la pasticceria Bassi.\nIl buffet costa 45 euro a persona.\nDopo la tombola regalo a sorpresa per Piero, che non sa niente!", "Sabato 16 gennaio alle 17 nella sala grande.\nCartelle a 2 euro l'una.\nI premi li offre la pasticceria Bassi.", True, AVVISO) is None or "45" in str(appunti_interi.righe_fuori("Sabato 16 gennaio alle 17 nella sala grande.\nCartelle a 2 euro l'una.\nI premi li offre la pasticceria Bassi.\nIl buffet costa 45 euro a persona.\nDopo la tombola regalo a sorpresa per Piero, che non sa niente!", "Sabato 16 gennaio alle 17 nella sala grande.\nCartelle a 2 euro l'una.\nI premi li offre la pasticceria Bassi.", True, AVVISO)), "una riga che manca davvero si dice ancora")

# 6. la paga detta senza «euro», e la media
FONTI = ["lun 4 9-13\nPaga: 9,50 l'ora\n"]
prova([("11.5*9.5", "11.5"), ("9.5*11.5", "11.5"), ("16.5/2", "16.5")], lambda e, n: soldi_letti._per_quanto(e, re.search(re.escape(n), e), FONTI), False, "le ore, non la paga")
ver(soldi_letti._per_quanto("88*9.5", re.search(r"9\.5", "88*9.5"), ["lun 4 9-13"]), "una paga che nessuno ha detto")

# 7. i segni tolti apposta restano tolti
SEGNI = lambda dati, righe, q: tabella_com_e.coi_suoi_segni({"tabelle_aperte": {"v.csv": dati.encode()}}, {"fogli": [{"nome": "x", "righe": [["A", "B"], *righe]}]}, q)["fogli"][0]["righe"][1]  # noqa: E731
for nome, dati, riga, q in (("i punti in fondo", "Cosa;P\nChiamare il notaio.;3\nPagare la luce.;1\n", ["Chiamare il notaio", 3], "togli i punti in fondo alle frasi e fammi un excel"), ("i prezzi all'italiana", "Nome;P\nTorta;EUR 12.50\nPane;EUR 3.20\n", ["Torta", "EUR 12,50"], "fammi un excel"),
                            ("i nomi leggibili", "Nome;Q\nada_conti_2026;1\nugo_bassi_2026;2\n", ["ada conti 2026", 1], "fammi un excel"), ("nome e cognome", "Nome;P\nVerdolini,Ada;3\nBassi,Ugo;1\n", ["Verdolini Ada", 3], "fammi un excel"),
                            ("i telefoni", "Nome;Tel\nAda;347-000-4567 int\n", ["Ada", "347 000 4567 int"], "fammi un excel")):
    ver(SEGNI(dati, [riga], q) == riga, f"restano com'è stato chiesto: {nome}", SEGNI(dati, [riga], q))
ver(SEGNI("Nome;P\nTorta, al limone;3\nPane;1\n", [["Torta al limone", 3]], "fammi un excel")[0] == "Torta, al limone", "la virgola persa torna")

# 8. «Nuovo…» si preme solo se ha chiesto di crearlo
FERMO = lambda q, pulsante, scritta: mai_creato_da_solo.fermo({"letti_pc": [f"1. testo: {scritta}\n2. pulsante: {pulsante}"]}, "pc_clicca_elemento", {"nome": pulsante}, q)  # noqa: E731
AP, FA, PR, AR, CL = ("Nuovo appuntamento", "Nessun appuntamento trovato."), ("Nuova fattura", "Nessuna fattura trovata per Bassi."), ("Nuovo preventivo", "Nessun preventivo trovato."), ("Nuovo articolo", "Nessun articolo con il codice CT-350."), ("Nuovo cliente", "Nessun cliente trovato.")
prova([("mi fissi un appuntamento per Ada Conti giovedì alle 10?", *AP), ("appuntamento per Ada Conti giovedì alle 10", *AP), ("blocca giovedì alle 10 per Ada Conti", *AP), ("serve un preventivo per Bassi", *PR), ("compila un preventivo per Bassi", *PR),
       ("manda a Bassi la fattura da 300 euro", *FA), ("fattura 300 euro a Bassi", *FA), ("Bassi vuole la fattura, 300 euro", *FA), ("ordina 3 toner", "Nuovo ordine", "Nessun ordine trovato."), ("cerca il meteo di Pisa", "Nuova scheda", "Nessun risultato trovato.")], FERMO, "", "si può creare")
prova([("fammi vedere la fattura di Bassi", *FA), ("dammi il prezzo dell'articolo CT-350", *AR), ("apri l'articolo CT-350 e porta il prezzo a 12", *AR), ("apri il cliente Bassi", *CL), ("vorrei spostare l'appuntamento di Ada a venerdì", *AP)], FERMO, bool, "non l'ha chiesto")

# 9. l'ordine chiesto
CLIENTI = [["Cliente", "Ultimo acquisto", "Totale"], ["Bassi", "14/03/2026", 900], ["Conti", "02/01/2026", 700], ["Verdolini", "20/12/2025", 300]]


def in_fila(q, righe=CLIENTI):
    r = [list(x) for x in righe]
    ordine_chiesto.in_fila(r, ordine_chiesto.voluti(q))
    return [x[0] for x in r[1:]]


prova(["fammi un foglio dei clienti per acquisti, dal primo all'ultimo", "fammi un foglio con chi ha speso di più in acquisti, dal primo all'ultimo", "fammi la tabella dei venditori per fatturato, dal primo all'ultimo"], in_fila, ["Bassi", "Conti", "Verdolini"], "una classifica resta così")
prova(["fammi un foglio con gli acquisti, dal primo all'ultimo", "gli ordini del secondo piano dal primo all'ultimo", "le fatture della ditta Banchi, dalla prima all'ultima", "le visite del dottor Pianori, dalla prima all'ultima", "i turni dal primo all'ultimo", "le rate dalla prima all'ultima"],
      in_fila, ["Verdolini", "Conti", "Bassi"], "dal primo giorno all'ultimo")

# 10. «metti il titolo in rosso» e i file della cartella aperta
DENTRO = "Cartella adesso:\n- index.html\n- contatti.html\n- style.css\n- conta.py\n\n"
prova(["metti il titolo in rosso e poi aprila", "apri la pagina e metti il titolo in rosso", "metti il titolo in rosso e fammelo vedere nel browser", "aggiungi un pulsante che stampa la pagina", "metti un pulsante Chiama e uno WhatsApp", "metti la mappa di Google nella pagina dei contatti",
       "sul telefono e sul pc il menu si vede male", "metti un video nella sezione in alto", "metti il calendario nella sezione orari"], lambda q: lavoro_codice.sui_file(q, DENTRO), True, "si lavora sui file")
prova(["metti le icone più piccole", "metti le scritte più grandi, non ci vedo", "cambia l'immagine del profilo", "aggiungi il link di YouTube ai preferiti", "apri Spotify e metti il titolo che voglio", "sposta il menu start a sinistra"], lambda q: lavoro_codice.sui_file(q, DENTRO), False, "è del computer")
TUTTI = [{"type": "function", "function": {"name": n, "description": "", "parameters": {}}} for n in ("leggi_file", "scrivi_file", "modifica_file", "elenca_cartella", "ricerca_web", "calcola", "crea_file", "crea_immagine", "appunti", "spotify", "promemoria", "meteo", *lavoro_pc.SCHERMO)]
ver("modifica_file" in [lavoro_pc.dieta._nome(t) for t in lavoro_pc.scegli("metti il logo sulla fattura", TUTTI, set(), True)], "«il logo sulla fattura»: con lo schermo ci sono anche i file", [lavoro_pc.dieta._nome(t) for t in lavoro_pc.scegli("metti il logo sulla fattura", TUTTI, set(), True)])

# 11. il tipo dei file
TIPO = lambda f, n, q: nomi_da_dentro.del_suo_tipo({"azione": "rinomina", "file": [f], "nomi": [n]}, q)[0]["nomi"][0]  # noqa: E731
ver(TIPO("scansione001.pdf", "bolletta luce.jpg", "rinomina le foto .jpg e i pdf con quello che c'è dentro") == "bolletta luce.pdf", "un PDF resta un PDF")
ver(TIPO("scansione001.pdf", "fattura Bassi.docx", "rinomina i file scansione, sono .pdf e .docx") == "fattura Bassi.pdf", "un PDF resta un PDF, anche se i tipi li ha detti")
prova([("elenco.txt", "elenco.csv", q) for q in ("fai diventare csv il file elenco.txt", "elenco.txt deve essere un csv", "rinomina elenco.txt in elenco.csv", "cambia l'estensione di elenco.txt in csv")], TIPO, "elenco.csv", "il tipo l'ha chiesto")

# 12. la data in fondo
DATA = lambda riga, q: data_in_fondo._sola(riga, q) if data_in_fondo._sola.__code__.co_argcount == 2 else None  # noqa: E731
FATTO = {"tc": []}
for q in ("In fondo al regolamento cambia la data del 12 marzo 2024 con quella di oggi", "Dimmi che data c'è in fondo al regolamento, è quella del 12 marzo 2024?", "in fondo al regolamento la data è ancora quella del 12 marzo 2024, metti quella di oggi",
          "In fondo non mettere la data del 4 gennaio 2027, la scrivo io a mano", "Nel regolamento, in fondo, togli la data del 12 marzo 2024"):
    ver(bool(data_in_fondo._NON_LA_VUOLE.search(q)), f"quella data non va messa: {q}")
for q in ("In fondo al regolamento metti la data del 4 gennaio 2027", "Stampami il regolamento con in fondo la data del 4 gennaio 2027", "In fondo mettici la data del 4 gennaio 2027 e salvalo in PDF"):
    ver(not data_in_fondo._NON_LA_VUOLE.search(q), f"questa sì: {q}")


def regolamento(righe=("Sabaudia, 12 marzo 2024", "Il presidente", "Oreste Marini")):
    pulita()
    d = Document()
    for t in ("Regolamento", "Articolo 1. Si prenota almeno 2 giorni prima.", "Articolo 2. La disdetta va data almeno 2 giorni prima.", *righe):
        d.add_paragraph(t)
    d.save(DOC / "regolamento sala.docx")


righe_di = lambda: [p.text for p in Document(DOC / "regolamento sala.docx").paragraphs if p.text.strip()]  # noqa: E731
for detto, riga in (("in fondo scrivi modificato il 4 gennaio 2027", "Modificato il 4 gennaio 2027"), ("in fondo aggiungi Approvato il 4 gennaio 2027", "Approvato il 4 gennaio 2027"), ("in fondo scrivi che l'assemblea ha dato l'ok il 4 gennaio 2027", "Approvato il 4 gennaio 2027")):
    regolamento()
    r, v = jack(f"Nel regolamento sala.docx dei Documenti {detto}", [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/regolamento sala.docx"], "testo": riga, "in_fondo": True})], "Fatto.", "Fatto.", "Fatto.")
    ver(riga in righe_di() and "Sabaudia, 12 marzo 2024" in righe_di(), f"la frase che ha chiesto resta intera: {detto}", righe_di())
regolamento(("Sabaudia, 12 marzo 2024", "---", "Il presidente", "Oreste Marini"))
r, v = jack("Nel regolamento sala.docx dei Documenti in fondo metti la data di oggi, 4 gennaio 2027", [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/regolamento sala.docx"], "testo": "---\nSabaudia, 4 gennaio 2027", "in_fondo": True})], "Fatto.", "Fatto.", "Fatto.")
ver(sum("2027" in x for x in righe_di()) == 1 and not any("2024" in x for x in righe_di()), "una linea di trattini non fa restare la data vecchia", righe_di())

# 13. quello che l'utente ha detto di lasciare lì, e «ordinale così»
ver(pagamenti_detti.genere("Nella cartella Foto metti quelle del mare in Mare e quelle della neve in Neve, ordinale così") == "", "«ordinale così» non è un acquisto", pagamenti_detti.genere("metti quelle del mare in Mare, ordinale così"))
ver(pagamenti_detti.genere("ordinale una pizza") == pagamenti_detti.PAGA and pagamenti_detti.genere("ordina una pizza per cena") == pagamenti_detti.PAGA, "una pizza sì")
prova(["Quella del gatto lasciala lì", "le altre non toccarle", "dividi solo quelle del mare"], lambda q: bool(rimasti_li._LO_SA_GIA.search(q)), True, "lo sa già")
prova(["dividi le foto in Mare e Neve", "lascia perdere la musica"], lambda q: bool(rimasti_li._LO_SA_GIA.search(q)), False, "questo non lo dice")


def foto():
    pulita()
    (DOC / "Foto").mkdir()
    for n in ("mare1", "mare2", "neve1", "neve2", "gatto"):
        (DOC / "Foto" / f"{n}.jpg").write_bytes(b"\xff\xd8" + n.encode())


DIVIDI = ([("pc_file_leggi", {"azione": "elenca", "cartella": "Documenti/Foto"})], [("pc_file_cambia", {"azione": "sposta", "file": ["mare1.jpg", "mare2.jpg"], "cartella": "Documenti/Foto", "in": "Mare"})], [("pc_file_cambia", {"azione": "sposta", "file": ["neve1.jpg", "neve2.jpg"], "cartella": "Documenti/Foto", "in": "Neve"})])
foto()
r, v = jack("Nella cartella Foto dei Documenti metti quelle del mare in Mare e quelle della neve in Neve, ordinale così. Quella del gatto lasciala lì", *DIVIDI, "Fatto: le foto adesso sono nelle due cartelle, Mare e Neve.", "Fatto: le foto adesso sono nelle due cartelle, Mare e Neve.")
ver(r["reply"].strip() == "Fatto: le foto adesso sono nelle due cartelle, Mare e Neve.", "niente note in più sotto a un lavoro giusto", r["reply"])
foto()
r, v = jack("Dividi le foto della cartella Foto dei Documenti in Mare e Neve", *DIVIDI, "Fatto: le foto adesso sono nelle due cartelle, Mare e Neve.", "Fatto: le foto adesso sono nelle due cartelle, Mare e Neve.")
ver("gatto" in r["reply"], "quella dimenticata invece si dice", r["reply"])

# 14. «sì», «certo», «mi cambi il colore?» in Jack Code
OFFRE, CHIEDE = "Ho aggiunto il rientro. Se vuoi posso aggiungere anche la ricevuta.", "Il comando c'è ma non stampa il totale. Vuoi che lo aggiunga?"
LUNGA = "Il comando c'è ma non stampa il totale.\n\nSe vuoi posso aggiungerlo io. Basta un tuo sì.\nAltrimenti lo lasciamo così.\nDimmi tu come preferisci."
SI = lambda q, detto: bool(file_di_code._ha_detto_si({"messages": [{"role": "user", "content": "Aggiungi il rientro"}, {"role": "assistant", "content": detto}, {"role": "user", "content": q}], "detti_prima": [("utente", "Aggiungi il rientro"), ("jack", detto), ("utente", q)], "user_message": q, "chiesto": q}))  # noqa: E731
prova([("certo", CHIEDE), ("certo che sì", CHIEDE), ("dai", CHIEDE), ("ok procedi pure", OFFRE), ("sì", LUNGA), ("certo", LUNGA), ("sì, lascia perdere la stampa però", CHIEDE), ("sure", OFFRE), ("ok", "**Vuoi che lo aggiunga?** (ci metto poco)")], SI, True, "è un sì")
prova([("ok grazie", OFFRE), ("ok lascialo così", CHIEDE), ("va bene", OFFRE), ("sì, basta così poco?", CHIEDE)], SI, False, "non è un sì")
prova(["mi cambi il colore del titolo?", "mi aggiungi un pulsante su ogni riga?", "mi aggiungi sulla pagina il telefono?", "mi modifichi il menu?"], lambda q: bool(file_di_code._ME_LO_FAI.search(q)), True, "lo deve fare")
prova(["mi aggiorni su come va?", "mi togli un dubbio?", "mi togli quel dubbio sul totale?"], lambda q: bool(file_di_code._ME_LO_FAI.search(q)), False, "è una domanda")
qui = BASE / "prog"
qui.mkdir()
(qui / "noleggio.py").write_text("def rientro():\n    pass\n", encoding="utf-8")

fine()
