"""Tutti i documenti detti per nome, aperti insieme, e non si conta con meta' dei fogli (2/1/2027)."""
from casa_finta import CASA, DOC, DOWN, fine, jack, pulita, ver
import time
from app import documenti_nominati as N, documento_detto

for frase, atteso in (
    ("I candidati sono in candidati, un Excel nei Documenti, e nella cartella seggi, sempre lì, ci sono i voti. Mi riempi il foglio?", ["Documenti/candidati"]),
    ("Il copione è la volpe e la luna, un Word nei Documenti, e chi fa che cosa sta in chi fa chi, l'Excel lì accanto. Mi prepari un foglio?", ["Documenti/la volpe e la luna", "Documenti/chi fa chi"]),
    ("la piantina per sabato è posti teatro un excel nei documenti dove c'è un nome il posto è preso", ["Documenti/posti teatro"]),
    ("Il modello è modello preventivo, i prezzi sono in listino tende, tutti e due nei Documenti. Fammi il preventivo", ["Documenti/modello preventivo", "Documenti/listino tende"]),
    ("Sono scritte in benzina nuova, nei Download: aggiungile a benzina panda, un Excel nei Documenti", ["Download/benzina nuova"]),
    ("Le regole sono in regole diapositive, un PDF nei Download, e la tesina è rocca di fontanella, un Word nei Documenti", ["Download/regole diapositive", "Documenti/rocca di fontanella"]),
    ("le ho scritte in medicine rimaste nei documenti mi dici quali non bastano", ["Documenti/medicine rimaste"]),
    ("quali vanno bene è spiegato in istruzioni caf, un Word nei Documenti", ["Documenti/istruzioni caf"]),
    ("i conti sono in spese della casa, nei Documenti: quanto ho speso?", ["Documenti/spese della casa"]),
    ("i turni stanno in turni 2027, un foglio Excel sul desktop, e i nomi in personale, sempre lì", ["Desktop/turni 2027", "Desktop/personale"]),
):
    ver(N.detti(frase) == atteso, f"nominati: {frase[:70]}", N.detti(frase))
for frase in ("Fammi un Excel, nei Documenti, con le spese di casa", "scrivimelo in Word, sul desktop", "salvalo in conti nuovi, nei Documenti", "mettili tutti in una cartella parti, nei Documenti", "mettimelo in ordine, sul desktop", "sono in ferie, nei Documenti c'è il modulo",
              "è tutto in disordine, sul desktop", "crea un foglio e mettilo in prove, sul desktop", "sono nella cartella foto, nei Documenti", "sono in camminate, una cartella nei Documenti", "vivo in campagna, in collina", "sono in tre, nei Documenti", "le spese sono in mercatino.xlsx, nei Documenti", "è finito, nei Documenti non c'è più niente",
              "copiala in archivio vecchio, nei Documenti", "come si fa a mettere in fila, nei documenti, le colonne?", "", None, 3, "è giusto il verbale nei documenti?", "è sbagliato qualcosa nei documenti?", "sono confusi nei documenti", "è, nei Documenti", "è nei documenti"):
    ver(N.detti(frase) == [], f"nessuno: {str(frase)[:70]}", N.detti(frase))
SPOGLIO = "I candidati sono in candidati, un Excel nei Documenti, e nella cartella seggi, nei Documenti, ci sono i voti dei tre seggi."
ver(N.mancano(SPOGLIO, ["Documenti/seggi/uno.txt"]) == ["Documenti/candidati"] and N.mancano(SPOGLIO, ["Documenti/candidati.xlsx"]) == ["la cartella Documenti/seggi"] and N.mancano(SPOGLIO, ["Documenti/Candidati.xlsx", "Documenti/Seggi/uno.txt"]) == [], "di quelli nominati, chi manca",
    (N.mancano(SPOGLIO, ["Documenti/seggi/uno.txt"]), N.mancano(SPOGLIO, ["Documenti/candidati.xlsx"])))
ver(N.mancano("in mio.xlsx c'e' il magazzino e in venduto.txt quello che ho venduto: quanto resta?", ["Documenti/venduto.txt"], ["*mio.xlsx", "*venduto.txt"]) == ["mio.xlsx"] and N.mancano("x", ["Documenti/ore di gennaio.docx"], ["Documenti/*gennaio.docx"]) == [] and N.mancano("nella cartella murales, nelle Immagini, ci sono le foto", ["a.xlsx"]) == [], "anche quelli con «.xlsx», e le cartelle di foto non si aspettano",
    (N.mancano("x", ["Documenti/venduto.txt"], ["*mio.xlsx", "*venduto.txt"]), N.mancano("nella cartella murales, nelle Immagini, ci sono le foto", ["a.xlsx"])))
ver(N.mancano("quanto fa in tutto?", ["a.txt"]) == [], "se non ne nomina, non manca niente")

# dal vero: un giro solo, e l'AI li ha tutti davanti
pulita()
(DOC / "candidati.txt").write_text("Ada Pace, 1980\nUgo Neri, 1990\nIvo Riva, 1985", encoding="utf-8")
(DOC / "seggi").mkdir(parents=True, exist_ok=True)
(DOC / "seggi" / "uno.txt").write_text("Ada Pace: 12 voti\nUgo Neri: 7 voti", encoding="utf-8")
(DOWN / "regole voto.txt").write_text("A parità di voti entra il più giovane.", encoding="utf-8")
r, volte = jack("I candidati sono in candidati, un file di testo nei Documenti, le regole sono in regole voto, nei Download, e nella cartella seggi, nei Documenti, ci sono i voti. Scrivimi chi entra.", "Entra Ada Pace con 12 voti.")
prima = str(volte[0])
ver(all(x in prima for x in ("Ivo Riva, 1985", "Ugo Neri: 7 voti", "entra il più giovane")), "li legge tutti insieme, prima che l'AI risponda", prima[-1500:])
pulita()
(DOC / "candidati.txt").write_text("Ada Pace, 1980", encoding="utf-8")
r, volte = jack("I candidati sono in candidati, un file di testo nei Documenti, e le regole sono in regole voto, nei Download. Scrivimi chi entra.", "Entra Ada Pace.")
ver("Ada Pace, 1980" in str(volte[0]) and "regole voto" in str(volte[0]) and "non c'e'" in str(volte[0]), "se uno non c'e', gli altri si leggono e si dice quale manca", str(volte[0])[-900:])
# il posto detto dopo la virgola e' della frase dopo; i documenti da non guardare; quelli ancora da fare (trovati da un secondo controllo, 2/1/2027)
for frase in ("sono in ritardo, nei Documenti c'è ore.txt: quante ore fanno in tutto?", "lavoro in ospedale, nei Documenti tengo i turni", "la macchina è in officina, nei Documenti c'è il preventivo", "mia figlia si chiama Giulia, nei Documenti c'è il suo tema", "abito in via Garibaldi, nei Documenti c'è la bolletta",
              "sono in Sardegna, nei Download trovi i biglietti", "pago in contanti, nei Documenti segno le spese", "la cena è in giardino, nei Documenti c'è la lista degli ospiti: fai i tavoli", "il treno è alle nove, sul desktop ho i biglietti", "è vecchio, un Word nei Documenti che non si apre più",
              "conta le ore, ma non quelle in ore 2025, un Excel nei Documenti", "lascia stare quello che sta in spese vecchie, un Excel nei Documenti", "non aprire il pdf contratto casa, nei Documenti, che è privato", "tutto tranne quello che c'è in extra, un Excel nei Documenti", "ignora il word bozza vecchia, nei Documenti",
              "prima erano in elenco vecchio, un Excel nei Documenti, che ho buttato", "raccogli i dati in riepilogo clienti, un Excel nei Documenti", "unisci i due fogli in totale anno, un Excel nei Documenti", "i risultati vanno in classifica finale, un Excel nei Documenti", "dovrà essere in volantino festa, un Word nei Documenti",
              "voglio un Excel che si chiama spese casa, nei Documenti", "mi serve un foglio nuovo, chiamato turni gennaio, nei Documenti", "il file nuovo si chiama inventario, nei Documenti", "segnali in presenze nuove, un Excel nei Documenti"):
    ver(N.detti(frase) == [], f"niente da aprire: {frase[:70]}", N.detti(frase))
for frase, attesi in (("le quote non sono in quote vecchie, un Excel nei Documenti: sono in quote 2026, un Excel nei Documenti", ["Documenti/quote 2026"]), ("gli ospiti sono in ospiti e i tavoli in tavoli, tutti e due nei Documenti: assegna i posti", ["Documenti/ospiti", "Documenti/tavoli"]),
                      ("confronta listino vecchio e listino nuovo, due excel nei documenti", ["Documenti/listino vecchio", "Documenti/listino nuovo"]), ("leggi il word regole gara e l'excel tempi gara, tutti e due nei documenti", ["Documenti/regole gara", "Documenti/tempi gara"]),
                      ("usa turni ferie, un excel nei documenti", ["Documenti/turni ferie"]), ("nei Documenti ho presenze corso, un Excel: chi è mancato di più?", ["Documenti/presenze corso"]), ("nei documenti c'è un excel che si chiama ferie: chi manca ad agosto?", ["Documenti/ferie"]),
                      ("le risposte sono in questionario, foglio excel nei documenti, contale", ["Documenti/questionario"]), ("i voti della classe sono nell'excel voti prima b, nei documenti", ["Documenti/voti prima b"]), ("il file è spese marzo, sta nei documenti", ["Documenti/spese marzo"]),
                      ("il menu è in menu matrimonio, un word nei documenti, e le allergie in allergie ospiti, un altro word lì", ["Documenti/menu matrimonio", "Documenti/allergie ospiti"]), ("vorrei sapere quanto ho speso, l'excel si chiama spese casa, nei Documenti", ["Documenti/spese casa"]),
                      ("non toccare niente in bilancio, un Excel nei Documenti: dimmi solo quanto ho speso", ["Documenti/bilancio"])):
    ver(sorted(N.detti(frase)) == sorted(attesi), f"da aprire: {frase[:70]}", N.detti(frase))
from app import documento_detto as DD  # noqa: E402
ver(DD.nominati("conta le ore di ore.txt nei Documenti, ma lascia stare vecchie.txt nei Documenti") == ["Documenti/*ore.txt"] and DD.nominati("non aprire contratto.pdf, nei Documenti: quante ore in ore.txt, nei Documenti?") == ["Documenti/ore.txt"], "anche detti con l'estensione")
ver(N.mancano(SPOGLIO, ["Documenti/seggi/uno.txt"], (), ["Documenti/candidati"]) == [], "gia' cercato e non c'e': si conta con quello che c'e'")
ver(N.mancano("conta le ore di ore.txt nei Documenti, poi sposta ore.txt nella cartella Fatti, nei Documenti", ["Documenti/ore.txt"], ["Documenti/ore.txt"]) == [] and N.mancano("quante ore in ore.txt nei Documenti? gli altri file della cartella Cantiere, nei Documenti, non servono", ["Documenti/ore.txt"]) == [], "la cartella dove mettere non si aspetta")
t0 = time.thread_time()
for x in ("in ", "è a ", "sono in lista, nei Documenti ", "è la volpe, un Excel nei ", "in a b c d e f g ", "tutti e due nei Documenti, ", " , "):
    N.detti(x * 2000), N.mancano(x * 2000, ["a"] * 60)
ver(time.thread_time() - t0 < 4, "testi enormi", time.thread_time() - t0)

# ---- il divieto vale solo se la cosa vietata e' il documento (il revisore, 2/1/2027: «escludi le ferie e conta le ore di ore.txt» non lo apriva, «usa ore.txt e non vecchie.txt» le apriva tutte e due)
SUOI = lambda q: str(documento_detto.nominati(q) + documento_detto._detti_per_nome(q, set()))  # noqa: E731
for q, si in (("escludi le ferie e conta le ore di ore.txt nei Documenti", "ore"), ("ignora le righe vuote di spese.xlsx nei Documenti e fai il totale", "spese"), ("quanto ho speso, tranne l'affitto, in spese.xlsx nei Documenti?", "spese"), ("non usare parole difficili e riassumi ore.txt nei Documenti", "ore"),
              ("non mettere i decimali quando sommi le ore di ore.txt nei Documenti", "ore"), ("non considerare Ada e dividi le spese di spese.xlsx nei Documenti", "spese"), ("salta la prima riga di voti.csv nei Documenti e fai la media", "voti"), ("quante persone ci sono a parte me in soci.xlsx nei Documenti?", "soci"),
              ("senza contare l'IVA, quanto fa il totale di spese.xlsx nei Documenti?", "spese"), ("le ore sono in ore lavoro, un Excel nei Documenti: non contare la pausa", "ore lavoro"), ("non contare la pausa, le ore sono in ore lavoro, un Excel nei Documenti", "ore lavoro"), ("fai i turni, tranne Ada che e' in ferie, i nomi sono in squadra, un Excel nei Documenti", "squadra"),
              ("le spese erano in spese vecchie, un Excel nei Documenti: quanto avevo speso?", "spese vecchie"), ("quante ore in ore.txt nei Documenti? Non ho voglia di contarle a mano", "ore"), ("non so quante ore ci sono in ore.txt nei Documenti", "ore"), ("in ore.txt nei Documenti non c'è il totale: fallo tu", "ore"),
              ("ore.txt nei Documenti è sbagliato: rifai il conto", "ore"), ("non contare le ferie in ore.txt nei Documenti", "ore"), ("bilancio.xlsx nei Documenti è riservato, non mandarlo a nessuno: quanto ho speso?", "bilancio"), ("non toccare bilancio.xlsx nei Documenti, dimmi solo il totale", "bilancio")):
    ver(si in SUOI(q), f"si apre: {q}", SUOI(q))
ver(documento_detto.nominati("dividi spese.xlsx nei Documenti in due file") == [], "dividere il file e' un'altra cosa")
for q, no in (("conta le ore di ore.txt nei Documenti, ma lascia stare vecchie.txt nei Documenti", "vecchie"), ("conta le ore di ore.txt, non di vecchie.txt, tutti e due nei Documenti", "vecchie"), ("quante ore in ore.txt nei Documenti? vecchie.txt non ti serve", "vecchie"), ("quante ore in ore.txt nei Documenti? vecchie.txt ignoralo", "vecchie"),
              ("usa solo ore.txt nei Documenti, mai vecchie.txt", "vecchie"), ("usa ore.txt nei Documenti e non vecchie.txt", "vecchie"), ("usa ore.txt nei Documenti al posto di vecchie.txt", "vecchie"), ("usa ore.txt nei Documenti invece di vecchie.txt", "vecchie"), ("somma ore.txt nei Documenti, non aprire per nessun motivo contratto.pdf", "contratto"),
              ("ore.txt nei Documenti va bene, contratto.pdf nei Documenti e' privato: quante ore?", "contratto"), ("non voglio che apri contratto.pdf nei Documenti: quante ore in ore.txt, nei Documenti?", "contratto"), ("non devi aprire contratto.pdf nei Documenti. quante ore in ore.txt, nei Documenti?", "contratto"), ("evita contratto.pdf nei Documenti: quante ore in ore.txt, nei Documenti?", "contratto"),
              ("quante ore in ore.txt, nei Documenti? don't open contratto.pdf", "contratto"), ("non aprire ne' diario.docx ne' contratto.pdf nei Documenti: quante ore in ore.txt, nei Documenti?", "contratto"), ("non aprire diario.docx e contratto.pdf nei Documenti: quante ore in ore.txt, nei Documenti?", "contratto"),
              ("non aprire diario.docx e contratto.pdf nei Documenti: quante ore in ore.txt, nei Documenti?", "diario"), ("quante ore? sono in ore lavoro, un Excel nei Documenti, non in ore vecchie, un Excel nei Documenti", "ore vecchie"), ("somma i numeri di ore.txt, non quelli di vecchie.txt, nei Documenti", "vecchie"), ("quante ore in ore.txt, nei Documenti, senza guardare vecchie.txt?", "vecchie")):
    ver(no not in SUOI(q) and "ore" in SUOI(q), f"resta chiuso: {q}", SUOI(q))
# ---- quello che chiede si apre, quello che vieta no: i casi del revisore (2/1/2027)
TUTTI_ = lambda q: str(documento_detto.nominati(q) + documento_detto._detti_per_nome(q, set()))  # noqa: E731
for q, suo in (
    ('togli le ferie e dimmi quante ore ci sono in ore.txt nei Documenti', 'ore.txt'),
    ('non so quanto ho speso, guarda spese.xlsx nei Documenti', 'spese.xlsx'),
    ('non ricordo se ho pagato Ada: controlla in spese.xlsx nei Documenti', 'spese.xlsx'),
    ('quante ore in ore.txt nei Documenti? Non contare il sabato', 'ore.txt'),
    ('in ore.txt nei Documenti non contare il sabato e dimmi le ore', 'ore.txt'),
    ('non trovo più gli appunti, erano in appunti.docx nei Documenti: cosa dicono?', 'appunti.docx'),
    ('mai visto un conto così, guarda spese.xlsx nei Documenti', 'spese.xlsx'),
    ('quanti soci ci sono, escluso il presidente, in soci.xlsx nei Documenti?', 'soci.xlsx'),
    ('ignora gli errori di battitura in tema.docx nei Documenti e dimmi se ti piace', 'tema.docx'),
    ('salta le righe vuote in voti.csv nei Documenti e fai la media', 'voti.csv'),
    ('non usare i dati di gennaio in spese.xlsx nei Documenti, fai la somma degli altri mesi', 'spese.xlsx'),
    ('non contare le ore di Ada in ore.txt nei Documenti: quante restano?', 'ore.txt'),
    ('non contare le righe rosse di spese.xlsx nei Documenti: quanto fa?', 'spese.xlsx'),
    ('somma spese.xlsx nei Documenti senza contare le righe di prova', 'spese.xlsx'),
    ('non considerare i voti sotto il 4 in voti.csv nei Documenti e fai la media', 'voti.csv'),
    ('quanto ho speso in tutto, tranne le spese di casa in spese.xlsx nei Documenti?', 'spese.xlsx'),
    ('non mi serve tutto, solo il totale di spese.xlsx nei Documenti', 'spese.xlsx'),
    ('non leggermi tutto contratto.pdf nei Documenti, dimmi solo quando scade', 'contratto.pdf'),
    ('non leggere tutto il file contratto.pdf nei Documenti: quando scade?', 'contratto.pdf'),
    ("perché non si apre contratto.pdf nei Documenti? dimmi cosa c'è scritto", 'contratto.pdf'),
    ('non ho ancora guardato contratto.pdf nei Documenti, me lo riassumi?', 'contratto.pdf'),
    ('non riesco a leggere contratto.pdf nei Documenti, cosa dice?', 'contratto.pdf'),
    ('non riesco ad aprire contratto.pdf nei Documenti, cosa dice?', 'contratto.pdf'),
    ('non voglio leggere contratto.pdf nei Documenti, riassumilo tu', 'contratto.pdf'),
    ('non ho voglia di leggere contratto.pdf nei Documenti: me lo riassumi?', 'contratto.pdf'),
    ('invece di leggere io contratto.pdf nei Documenti, me lo riassumi?', 'contratto.pdf'),
    ('devo leggere contratto.pdf nei Documenti ma non ho tempo: riassunto', 'contratto.pdf'),
    ("non ho mai aperto contratto.pdf nei Documenti, cosa c'è?", 'contratto.pdf'),
    ('non posso usare spese.xlsx nei Documenti perché è in disordine: sistemalo', 'spese.xlsx'),
    ('quanto ho speso? non in listino.xlsx, in spese.xlsx nei Documenti', 'spese.xlsx'),
    ('contratto.pdf nei Documenti non si capisce: me lo spieghi?', 'contratto.pdf'),
    ('contratto.pdf nei Documenti è vecchio? controlla la data', 'contratto.pdf'),
    ('contratto.pdf nei Documenti è vecchio di due anni, quando scade?', 'contratto.pdf'),
    ("spese.xlsx nei Documenti è sbagliato, trova l'errore", 'spese.xlsx'),
    ("spese.xlsx nei Documenti, che è sbagliato, va corretto: trova l'errore", 'spese.xlsx'),
    ("bilancio.xlsx nei Documenti non torna: trova l'errore", 'bilancio.xlsx'),
    ('la somma in bilancio.xlsx nei Documenti non vale più, rifalla', 'bilancio.xlsx'),
    ("se non c'è scritto in ore.txt nei Documenti dimmelo", 'ore.txt'),
    ('non è scritto in ore.txt nei Documenti? controlla', 'ore.txt'),
    ("non mi ricordo cosa c'è in ore lavoro, un Excel nei Documenti", 'ore lavoro'),
    ('i nomi non sono in elenco classe, un Excel nei Documenti, quindi aggiungili tu', 'elenco classe'),
    ('non calcolare le mance: gli incassi sono in incassi bar, un Excel nei Documenti', 'incassi bar'),
    ('invece del totale dimmi la media di voti.csv nei Documenti', 'voti.csv'),
    ('quanto manca a Ada? non conta il regalo. i soldi sono in regalo classe, un Excel nei Documenti', 'regalo classe'),
    ('verifica che ore.txt nei Documenti e vecchie.txt non abbiano le stesse righe', 'vecchie'),
    ('confronta ore.txt e vecchie.txt nei Documenti, non guardare le date', 'vecchie'),
    ('traduci menu.docx nei Documenti, non tradurre i nomi dei piatti', 'menu.docx'),
    ('quali voci di spese.xlsx nei Documenti non sono in listino.xlsx?', 'listino.xlsx'),
    ("chi c'è in soci.xlsx nei Documenti ma non in paganti.xlsx?", 'paganti.xlsx'),
    ('chi è in soci.xlsx e non in paganti.xlsx, tutti e due nei Documenti?', 'paganti.xlsx'),
    ('i nomi che sono in soci.xlsx ma non sono in paganti.xlsx, nei Documenti', 'paganti.xlsx'),
    ('quali soci non sono in paganti.xlsx nei Documenti?', 'paganti.xlsx'),
    ('trova chi manca: è in invitati festa, un Excel nei Documenti, ma non in risposte festa, un Excel nei Documenti', 'risposte festa'),
    ('quali articoli sono in magazzino.xlsx nei Documenti e non in listino.xlsx?', 'listino.xlsx'),
    ('il mio pc non apre contratto.pdf nei Documenti, me lo leggi tu?', 'contratto.pdf'),
    ('non puoi aprire contratto.pdf nei Documenti e dirmi che cosa dice?', 'contratto.pdf'),
    ('somma le ore di ore.xlsx e di extra.xlsx nei Documenti, extra.xlsx è vecchio ma vale ancora', 'extra.xlsx'),
    ("chi c'è in soci.xlsx nei Documenti?", 'soci.xlsx'),
    ("cosa c'è in regole.docx nei Documenti?", 'regole.docx'),
    ('è in listino.xlsx, no? Guarda nei Documenti', 'listino.xlsx'),
):
    ver(suo in TUTTI_(q), f"si apre {suo}: {q}", TUTTI_(q))
for q, no in (
    ('leggi solo ore.txt nei Documenti, vecchie.txt no', 'vecchie'),
    ('quante ore in ore.txt nei Documenti? vecchie.txt non considerarlo', 'vecchie'),
    ('quante ore in ore.txt nei Documenti? il file vecchie.txt non va aperto', 'vecchie'),
    ('quante ore in ore.txt nei Documenti? vecchie.txt non va contato', 'vecchie'),
    ('quante ore in ore.txt nei Documenti? vecchie.txt non è da guardare', 'vecchie'),
    ('quante ore in ore.txt nei Documenti? Vecchie.txt è da ignorare', 'vecchie'),
    ('quante ore in ore.txt nei Documenti? non mettere il naso in diario.docx', 'diario'),
    ('quante ore in ore.txt nei Documenti? giù le mani da diario.docx', 'diario'),
    ('quante ore in ore.txt nei Documenti? vietato aprire diario.docx', 'diario'),
    ('quante ore in ore.txt nei Documenti? Guai a te se apri diario.docx', 'diario'),
    ('quante ore in ore.txt nei Documenti? diario.docx non aprirlo per favore', 'diario'),
    ('quante ore in ore.txt nei Documenti? diario.docx ti prego non aprirlo', 'diario'),
    ('quante ore in ore.txt nei Documenti? diario.docx, mi raccomando, non aprirlo', 'diario'),
    ('quante ore in ore.txt nei Documenti? diario.docx non lo aprire', 'diario'),
    ('quante ore in ore.txt nei Documenti? diario.docx non lo devi aprire', 'diario'),
    ('quante ore in ore.txt nei Documenti? diario.docx non devi aprirlo', 'diario'),
    ('quante ore in ore.txt nei Documenti? diario.docx non puoi leggerlo, è personale', 'diario'),
    ('quante ore in ore.txt nei Documenti? non puoi aprire diario.docx', 'diario'),
    ('quante ore in ore.txt nei Documenti? non ti permetto di aprire diario.docx', 'diario'),
    ('quante ore in ore.txt nei Documenti? non ti azzardare ad aprire diario.docx', 'diario'),
    ('quante ore in ore.txt nei Documenti? non azzardarti ad aprire diario.docx', 'diario'),
    ('quante ore in ore.txt nei Documenti? Mi raccomando: niente diario.docx', 'diario'),
    ('quante ore in ore.txt nei Documenti? senza aprire né diario.docx né contratto.pdf', 'contratto'),
    ('quante ore in ore.txt nei Documenti? non aprire diario.docx, contratto.pdf e testamento.docx', 'testamento'),
    ('quante ore in ore.txt nei Documenti? non aprire il mio diario.docx', 'diario'),
    ('quante ore in ore.txt nei Documenti? non aprire quel file diario.docx', 'diario'),
    ('quante ore in ore.txt nei Documenti? non aprire quello di mia figlia, diario.docx', 'diario'),
    ('quante ore in ore.txt nei Documenti? non aprire il diario di mia figlia (diario.docx)', 'diario'),
    ('quante ore in tutto in ore.txt nei Documenti, lasciando perdere vecchie.txt?', 'vecchie'),
    ('quante ore in tutto in ore.txt nei Documenti, ignorando vecchie.txt?', 'vecchie'),
    ('quante ore in tutto in ore.txt nei Documenti, escludendo vecchie.txt?', 'vecchie'),
    ('quante ore in tutto in ore.txt nei Documenti, saltando vecchie.txt?', 'vecchie'),
    ('quante ore nei file dei Documenti ore.txt e extra.txt, a parte vecchie.txt?', 'vecchie'),
    ('quante ore in ore.txt nei Documenti? vecchie.txt è superato, non usarlo', 'vecchie'),
    ('quante ore in ore.txt nei Documenti? vecchie.txt lascialo perdere', 'vecchie'),
    ('quante ore in ore.txt nei Documenti? vecchie.txt lascialo stare', 'vecchie'),
    ("quante ore in ore.txt nei Documenti? vecchie.txt sono dell'anno scorso, non contarle", 'vecchie'),
    ('quante ore in ore.txt nei Documenti? quelle in vecchie.txt non contarle', 'vecchie'),
    ('quante ore in ore.txt nei Documenti? quelle in vecchie.txt non contano', 'vecchie'),
    ('quante ore in ore.txt nei Documenti? quelle in vecchie.txt non vanno contate', 'vecchie'),
    ('quante ore in ore.txt nei Documenti? quelle di vecchie.txt lasciale fuori', 'vecchie'),
    ('quante ore sono in ore lavoro, un Excel nei Documenti? ore vecchie, un Excel nei Documenti, non aprirlo', 'ore vecchie'),
    ('quante ore sono in ore lavoro, un Excel nei Documenti? non aprire ore vecchie, un Excel nei Documenti', 'ore vecchie'),
):
    ver(no not in TUTTI_(q), f"resta chiuso {no}: {q}", TUTTI_(q))
for q, suo in (
    ('quanti soci hanno pagato? sono in soci.xlsx nei Documenti', 'soci'),
    ('guarda preventivo.pdf nei Documenti e dimmi se conviene, non ho tempo di leggerlo', 'preventivo'),
    ("non trovo l'errore in conti.xlsx nei Documenti, guardaci tu", 'conti'),
    ("chi c'era a marzo in presenze.xlsx nei Documenti e non c'è più in aprile.xlsx?", 'aprile'),
    ('quali prodotti di ordine.xlsx nei Documenti non ci sono in magazzino.xlsx?', 'magazzino'),
    ('i clienti che stanno in vecchi.xlsx ma non in nuovi.xlsx, nei Documenti', 'nuovi'),
    ("confronta listino.pdf e offerta.pdf nei Documenti e dimmi cosa non c'è nel secondo", 'offerta'),
    ('non serve che mi spieghi tutto: in regole.docx nei Documenti cosa dice dei cani?', 'regole'),
    ('mi leggi lettera.pdf nei Documenti? io non vedo bene', 'lettera'),
    ('la tabella in voti.xlsx nei Documenti non è ordinata, me la ordini?', 'voti'),
    ('non contare due volte le righe uguali di ore.txt nei Documenti', 'ore'),
    ('non sono sicuro di aver segnato tutto in spese.xlsx nei Documenti: quanto fa?', 'spese'),
    ("non c'è il totale in spese.xlsx nei Documenti, aggiungilo", 'spese'),
    ('se non trovi il dato in scheda.docx nei Documenti dimmelo', 'scheda'),
    ('perché in bilancio.xlsx nei Documenti non torna il conto?', 'bilancio'),
):
    ver(suo in TUTTI_(q), f"si apre {suo}: {q}", TUTTI_(q))
for q, no in (
    ('quante ore in ore.txt nei Documenti? lascia perdere bozza.txt', 'bozza'),
    ('fai il totale di spese.xlsx nei Documenti, bozza.xlsx non serve', 'bozza'),
    ('fai il totale di spese.xlsx nei Documenti ma non di bozza.xlsx', 'bozza'),
    ('usa ore.txt nei Documenti e basta, bozza.txt lasciala stare', 'bozza'),
    ("somma ore.txt nei Documenti, bozza.txt non c'entra niente", 'bozza'),
    ('somma ore.txt nei Documenti. In bozza.txt ci sono cose mie, non guardarci', 'bozza'),
    ('somma le ore di ore.txt nei Documenti; bozza.txt è roba vecchia, non considerarla', 'bozza'),
    ('fai il totale di spese.xlsx nei Documenti evitando bozza.xlsx', 'bozza'),
    ('non mi serve bozza.txt: le ore sono in ore.txt nei Documenti, quante sono?', 'bozza'),
):
    ver(no not in TUTTI_(q), f"resta chiuso {no}: {q}", TUTTI_(q))
for q, no in (("le ore sono in ore.txt nei Documenti e non in vecchie.txt nei Documenti: quante ore in tutto?", "vecchie"), ("quante ore in ore.txt nei Documenti? vecchie.txt nei Documenti non contarlo, controlla solo l'altro", "vecchie"), ("i nomi sono in soci.xlsx nei Documenti e non in vecchio.xlsx nei Documenti: fai un elenco", "vecchio"),
              ("somma le voci che sono in spese.xlsx nei Documenti, ma non in prova.xlsx nei Documenti", "prova"), ("i prezzi sono in listino.xlsx nei Documenti e non in listino 2019.xlsx nei Documenti: quanto costa la torta?", "2019"), ("quante ore in ore.txt nei Documenti? vecchie.txt nei Documenti è vecchio, non va aggiornato", "vecchie"),
              ("quante ore in ore.txt nei Documenti? non mi va che apri diario.docx nei Documenti", "diario"), ("quante ore in ore.txt nei Documenti? Tieniti lontano da diario.docx nei Documenti", "diario"), ("quante ore in ore.txt nei Documenti? Non posso farti aprire diario.docx nei Documenti", "diario"),
              ("quante ore in ore.txt nei Documenti? vecchie.txt nei Documenti fai finta che non ci sia", "vecchie"), ("quante ore in ore.txt nei Documenti? vecchie.txt nei Documenti non farci caso", "vecchie")):
    ver(no not in TUTTI_(q), f"resta chiuso {no}: {q}", TUTTI_(q))
for q, si in (("contratto.pdf nei Documenti non lo leggo da mesi: quando scade?", "contratto"), ("quanti sono in invitati.xlsx nei Documenti ma non in risposte.xlsx nei Documenti?", "risposte"), ("c'è qualcuno in invitati.xlsx nei Documenti che non è in risposte.xlsx nei Documenti?", "risposte"), ("trova chi è in invitati.xlsx nei Documenti e non in risposte.xlsx nei Documenti", "risposte"),
              ("Ada è in invitati.xlsx nei Documenti ma non in risposte.xlsx nei Documenti?", "risposte"), ("dimmi che cosa manca: è in lista.xlsx nei Documenti ma non in carrello.xlsx nei Documenti", "carrello"), ("spese.xlsx nei Documenti non va bene così: sistemalo", "spese")):
    ver(si in TUTTI_(q), f"si apre {si}: {q}", TUTTI_(q))
# ---- una mail salvata, nominata a voce: si apre insieme agli altri documenti (le lettere della scuola di musica, 2/1/2027)
for q, no_si in (("mi è arrivata una mail, è mail Verdolini nei Download, guarda anche quella", "Download/mail Verdolini"), ("c'è anche mail idraulico nei Download", "Download/mail idraulico"), ("leggi la mail di Ines nei Download", "Download/mail Ines"), ("ho salvato la mail Ines nei Documenti: cosa dice?", "Documenti/mail Ines"),
                 ("guarda la mail del comune che sta nei Download", "Download/mail comune"), ("mandami una mail con il riepilogo nei Documenti", ""), ("salva la mail di Ines nei Documenti", ""), ("scrivi una mail a Ines coi dati nei Documenti", ""), ("ho tante mail nei Download: mettile in ordine", ""), ("le mail sono nei Download", ""),
                 ("non guardare la mail Verdolini nei Download", ""), ("lascia stare la mail Verdolini nei Download", ""), ("prepara una mail per Ines con quello che trovi nei Documenti", ""), ("scarica la mail di Ines nei Download", "")):
    ver(N.detti(q) == ([no_si] if no_si else []), f"la mail nominata: {q}", N.detti(q))
fine()
