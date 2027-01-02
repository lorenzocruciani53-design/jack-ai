"""«Fammene una copia dove il ragazzo non si riconosce» (1/1/2027): via il nome, il soprannome, i genitori, la scuola, in tutte le righe, e anche nel nome del file."""
import io
import os
import sys
import time
import zipfile

os.environ["JACK_SENZA_BROWSER"] = "1"
import casa_finta
from casa_finta import DOC, fine, jack, pulita, ver

from app import cambia_parole, originale_resta
from app import senza_nomi as N

CHIESTO = ("Faccio l'educatrice e devo portare una mia relazione a un corso, ma la ragazza non si deve riconoscere. È relazione Ines Verdolini, un Word nei Documenti. Me ne fai una copia dove al posto del suo nome c'è scritto I. e basta, "
           "e togli il cognome, l'indirizzo, i nomi dei genitori e quello della scuola? Tutto il resto deve rimanere uguale, parola per parola. La mia tienimela com'è.")
RIGHE = ["Relazione di fine anno", "Ragazza: Ines Verdolini, 13 anni", "Indirizzo: via dei Tigli 12", "Genitori: Ada Conti e Fulvio Verdolini", "Ines viene al doposcuola da ottobre. Ines disegna sempre.", "La mamma, Ada, dice che a casa legge molto.",
         "I compagni la chiamano Verdo, e il soprannome le piace.", "Con la Montale conviene fissare un incontro prima di Pasqua."]
CELLE = [("Mese", "Che cosa è successo"), ("Ottobre", "Ines prepara la merenda"), ("Novembre", "Gita al museo")]
BUONE = {"Ragazza: Ines Verdolini, 13 anni": "Ragazza: I., 13 anni", "Indirizzo: via dei Tigli 12": "TOGLI", "Genitori: Ada Conti e Fulvio Verdolini": "TOGLI", "Ines viene al doposcuola da ottobre. Ines disegna sempre.": "I. viene al doposcuola da ottobre. I. disegna sempre.",
         "La mamma, Ada, dice che a casa legge molto.": "La mamma dice che a casa legge molto.", "I compagni la chiamano Verdo, e il soprannome le piace.": "I compagni la chiamano con un soprannome, e il soprannome le piace.",
         "Con la Montale conviene fissare un incontro prima di Pasqua.": "Con la scuola conviene fissare un incontro prima di Pasqua.", "Ines prepara la merenda": "I. prepara la merenda", "Relazione su Ines Verdolini": "Relazione su I."}


def word(dove):
    import docx
    d = docx.Document()
    d.core_properties.title = "Relazione Ines Verdolini"
    d.sections[0].header.paragraphs[0].text = "Relazione su Ines Verdolini"
    d.add_heading(RIGHE[0], 1)
    for r in RIGHE[1:]:
        p = d.add_paragraph()
        for i, x in enumerate(r.split(" ", 1)):
            p.add_run(x if i == 0 else " " + x).bold = i == 0
    t = d.add_table(len(CELLE), 2)
    for i, riga in enumerate(CELLE):
        for j, x in enumerate(riga):
            t.cell(i, j).text = x
    d.save(dove)


# ---- quando
for si in (CHIESTO, "Il verbale lo devo mettere in bacheca, metti solo le iniziali al posto dei nomi", "mi togli dal referto i dati personali di mia madre che lo mando a un gruppo?", "questa lettera rendila anonima, che non si capisca chi è il cliente, togli il nome e la città",
           "nel tema togli nomi e cognomi dei bambini", "anonimizza il contratto: via i nomi", "make the report anonymous, remove the names"):
    ver(N.serve(si), "serve", si)
for no in ("nella lettera cambia il nome da Ada a Ines", "togli la riga del telefono dal volantino", "i curriculum mettili cognome e nome", "scrivi una lettera al condominio", "nella colonna togli i cognomi", "rinomina i file togliendo i nomi dei clienti", "quanto costa? via dei Tigli 4",
           "nella lettera al posto del nome di Ada metti quello di Ines Conti"):
    ver(not N.serve(no), "non serve", no)
ver(N.segno(CHIESTO) == "I." and N.segno("al posto del nome scrivi il paziente") == "il paziente" and N.segno("togli i nomi") == "", "che cosa ci va al posto", (N.segno(CHIESTO), N.segno("al posto del nome scrivi il paziente")))
ver(originale_resta.vuole(CHIESTO), "«la mia tienimela com'è»: l'originale resta")

# ---- le righe
n = N.lette("1 | Relazione di fine anno\n2 | Ragazza: I., 13 anni\n3 | TOGLI\n**5** | I. viene al doposcuola da ottobre. I. disegna sempre.\n6 | La signora racconta tutt'altro, e sta bene così\n99 | boh", RIGHE)
ver(n.pop(6) == RIGHE[5], "quella riscritta resta com'era, ma si sa che c'era qualcosa da togliere: si richiede", n)
ver(n == {2: "Ragazza: I., 13 anni", 3: "", 5: "I. viene al doposcuola da ottobre. I. disegna sempre."}, "si prendono solo le righe dove ha tolto dei dati, non quelle riscritte", n)
via = N.tolti(CHIESTO, RIGHE, n)
ver({"Ines", "Verdolini", "Tigli"} <= via and "Ragazza" not in via and "Indirizzo" not in via, "che cosa e' stato tolto", via)
ver(N.tolti("", ["Ines siede vicino all'aula. All'inizio no"], {1: "I. siede vicino all'aula. All'inizio no"}) == {"Ines"}, "«All'inizio» non e' un nome")
adesso = [n.get(i, r) for i, r in enumerate(RIGHE, 1)]
ver(set(N.rimasti(via, adesso)) == {4, 7}, "il cognome in fondo e il soprannome si trovano", N.rimasti(via, adesso))
ver(N.nome_file("relazione Ines Verdolini.docx", via, "I.") == "relazione I.docx" and N.nome_file("verbale.docx", via) == "verbale.docx" and N.nome_file("Ines.docx", via) == "documento senza nomi.docx", "il nome del file")
forza = N.per_forza(CHIESTO, "relazione Ines Verdolini.docx", RIGHE, n, {"Ines", "Verdolini", "Ada"})
ver(forza[4] == "Genitori: Ada Conti e Fulvio I." and 6 not in forza, "il nome della richiesta non resta, neanche se l'AI lo lascia", forza)

# ---- 2. l'originale si tocca solo se lo chiede chiaramente (ricontrollo dell'1/1/2027: «non farlo sullo stesso file» lo riscriveva)
VIA = {"Ines", "Verdolini"}
for t in ("Togli i nomi, ma non farlo sullo stesso file: fammene una copia", "Rendi anonimo il verbale, togli i nomi. Non toccare proprio l'originale", "Mi togli nomi e cognomi delle persone? Non scrivere sullo stesso file, fanne uno nuovo", "Togli i nomi. Non voglio che lavori direttamente sull'originale",
          "Togli i nomi, mai sullo stesso file mi raccomando", "Invece di scrivere sullo stesso file fammene un altro senza nomi", "Mi fai lo stesso file ma senza i nomi?", "Togli i nomi, che non ho una copia del verbale", "Togli i nomi; proprio l'originale mi serve per l'archivio", "Sullo stesso file no, fammene uno a parte senza nomi",
          "Nello stesso file ci sono anche gli indirizzi: togli i nomi e quelli", "Non voglio una copia uguale, ne voglio una versione senza nomi", "Togli i nomi senza copiare quelli dei genitori", "Togli i nomi dal verbale", "Evita di salvarlo nello stesso file, togli i nomi e basta"):
    ver(N.copia_di("Documenti/verbale.txt", t, VIA) != "Documenti/verbale.txt", "l'originale resta", t)
for t in ("Togli i nomi dal verbale, direttamente sullo stesso file", "Togli i nomi e non farne una copia, cambia proprio l'originale", "Togli nomi e cognomi, fallo sullo stesso file che non mi serve com'era", "togli i nomi direttamente nell'originale", "Anonimizza il verbale senza fare copie",
          "Non mi serve una copia: togli i nomi e salva nello stesso file", "Non rinominarlo e scrivi sullo stesso file, senza i nomi"):
    ver(N.copia_di("Documenti/verbale.txt", t, VIA) == "Documenti/verbale.txt", "l'ha chiesto lui, chiaro: cambia quello", t)
ver(originale_resta.vuole("Cambia la data nel contratto ma non sullo stesso file: l'originale mi serve") and not originale_resta.vuole("Cambia la data sullo stesso file, l'originale non mi serve"), "e vale anche per le altre modifiche")

# ---- 6. quando: solo se vuole un documento dove qualcuno non si riconosce
for si in ("Sono un'educatrice: mi prepari una copia della relazione di Kevin dove non si capisca di chi parlo?", "Il verbale dell'assemblea va sul sito del condominio, togli i nomi dei condomini", "Togli dal referto il nome e il cognome del paziente, che lo pubblico in un forum per avere un parere",
           "Questa lettera la leggo a un convegno: nessuno deve poter capire chi è la signora, sistemala tu", "Nel tema di mia figlia al posto dei nomi metti solo le iniziali, va sul giornalino", "Mi serve la sentenza con gli omissis al posto dei nomi", "Sostituisci i nomi nella relazione con nomi di fantasia",
           "Ho esportato la chat della classe: ridammela senza i nomi dei genitori", "Voglio pubblicare la recensione, togli il mio nome e quello di mio marito", "Devo consegnare il diario di tirocinio: i bambini non devono essere riconoscibili", "Per la privacy togli il nome di mia nonna dalla lettera",
           "fammi una versione anonima del verbale", "Dal racconto oscura i nomi dei miei colleghi", "Togli tutti i nomi dalla relazione senza cambiare altro", "nel referto togli nome, cognome e data di nascita della paziente", "Togli i nomi delle persone citate nel verbale e non dimenticare quello nel titolo",
           "Anonimizzami la relazione, e anche il nome del file", "Nell'elenco degli alunni da appendere in bacheca togli i cognomi", "sostituisci i nomi dei ragazzi con una lettera",
           "Il verbale lo vuole anche il giornale locale, ma i nomi dei condomini non devono comparire", "metti P. al posto del nome del paziente", "La sentenza la uso a lezione: via i nomi delle parti e dei testimoni", "Mi prepari il tema di Luca senza che nessuno lo riconosca? via il nome, la scuola e il paese",
           "Chat di classe.txt: me la fai avere con A, B, C al posto dei nomi?", "nella recensione togli nome e cognome del cameriere, che poi la metto online"):
    ver(N.serve(si), "serve", si)
for no in ("Nei Documenti c'è iscritti.txt: togli dall'elenco i nominativi di chi non ha pagato", "nel curriculum togli il secondo cognome", "Compila il modulo della privacy col mio nome", "Compila il modulo della privacy con il mio nome e cognome, Ada Conti, via Roma 3",
           "Leggimi l'informativa sulla privacy della palestra: a chi danno il mio nome e il mio indirizzo?", "mi dici chi è il responsabile della privacy in questo contratto?", "nel contratto togli il cognome da sposata di mia madre e lascia quello da nubile", "togli dalla lista invitati i nomi di persone che non vengono: Ada e Ugo",
           "elimina dall'elenco i nomi di clienti che non comprano da un anno", "cancella dalla rubrica i nominativi senza telefono", "togli dal verbale il nominativo di Rossi, non c'era", "scrivi una lettera al comune senza il mio cognome", "via Roma 5 è l'indirizzo sbagliato, nel contratto il cognome giusto è Verdolini",
           "manda la lettera in via Manzoni, il cognome è Conti", "L'elenco dei soci: elimina i cognomi doppi", "senza cambiare altro, correggi il cognome di Ada in Conti", "Il modulo anonimo di reclamo: mettici il mio nome", "togli lo spazio prima dei cognomi", "cancella la riga 'Dati personali' dal curriculum",
           "Nel volantino togli i nomi dei vini e lascia i prezzi", "Scrivi una lettera anonima al vicino che parcheggia male", "Come faccio a togliere i nomi da un verbale?", "Riassumimi la sentenza ma non togliere i nomi", "Questo file non si riconosce, chi me lo ha mandato?", "Non si capisce chi ha firmato la lettera: me lo dici tu?",
           "Togli i nomi vecchi dal contratto e metti quelli nuovi: Ada Conti e Ugo Bassi", "Nel titolo della recensione metti solo le iniziali maiuscole", "Dal verbale togli i nomi degli assenti", "Nella lettera togli il mio nome dalla firma", "Controlla che nella relazione il bambino non si riconosca",
           "al posto del nome metti Mario", "nel tema al posto dei nomi dei mesi metti i numeri", "Correggi il verbale e lascia i nomi come sono", "Posso togliere i nomi dal verbale prima di appenderlo?", "Togli Ada Conti dalla chat della gita, si è ritirata", "Togli il nome del ristorante dalla recensione",
           "Nella lettera all'INPS scrivi che il diritto non può essere riconosciuto retroattivamente", "Scrivi nella relazione che Ines non riconosce più la nonna", "nella relazione scrivi che il paziente non si riconosce allo specchio", "Il sondaggio deve essere anonimo: prepara dieci domande",
           "Nel verbale i presenti sono sbagliati, togli i nomi e metti Ada, Ugo e Lia", "Il giallo: fai in modo che non si capisca chi è l'assassino", "Nella scansione i nomi non si leggono: me li riscrivi?", "la copia del contratto senza il nome non vale, aggiungilo", "togli i trattini tra nome e cognome"):
    ver(not N.serve(no), "non serve", no)

# ---- 10. che cosa ci va al posto, e le parole normali
for t, s in (("al posto dei nomi metti le iniziali", ""), ("al posto dei nomi solo le iniziali", ""), ("al posto del nome metti la parola utente", "utente"), ("invece del nome scrivi il signor X", "il signor X"), ("al posto del nome metti «XXX»", "XXX"), ("al posto dei nomi scrivi una lettera: A, B, C", ""),
             ("al posto del suo nome ci va M.B.", "M.B."), ("al posto del nome scrivi la ragazza, e togli il cognome", "la ragazza"), ("al posto del nome di mia figlia scrivi G.", "G."), ("al posto del nome metti Mario", ""), ("al posto del nome metti tre puntini", "…")):
    ver(N.segno(t) == s, "il segno", (t, N.segno(t)))
REFERTO = ["Visita di controllo", "Paziente: Ines Verdolini", "Medico curante: Carla Bassi", "Il medico consiglia riposo e passeggiate.", "Ines dorme bene.", "La medico di guardia non è stata chiamata."]
via = N.tolti("togli il nome del medico curante", REFERTO, {2: "Paziente: I.", 3: "", 5: "I. dorme bene."})
ver(via == {"Ines", "Verdolini", "Carla", "Bassi"}, "«Medico curante: …» tolta: medico non e' un nome", via)
ROSA = ["Diario di Rosa", "Rosa ha messo la maglia rosa.", "La scuola è in piazza delle Rose.", "Ieri la nonna ha chiamato Rosa due volte."]
n = {1: "Diario di una bambina", 2: "La bambina ha messo la maglia rosa."}
via = N.tolti("togli il nome di Rosa", ROSA, n)
ver(via == {"Rosa"} and set(N.rimasti(via, [n.get(i, r) for i, r in enumerate(ROSA, 1)])) == {4}, "la maglia rosa non e' Rosa", (via, N.rimasti(via, [n.get(i, r) for i, r in enumerate(ROSA, 1)])))
forza = N.per_forza("rendilo anonimo: togli il nome di Rosa", "diario.txt", ROSA, n, via)
ver(forza[2] == n[2] and "Rosa" not in forza[4] and 3 not in forza, "col maiuscolo in mezzo alla frase va via, la maglia resta rosa", forza)
ver(N.per_forza("al posto dei nomi metti le iniziali", "verbale Ines Verdolini.txt", ["Parla Ines e propone una gita.", "Firmato Ines Verdolini"], {}, VIA) == {1: "Parla I. e propone una gita.", 2: "Firmato I. V."}, "le iniziali sono le sue, non la parola «iniziali»")
ver(N.per_forza("al posto del nome scrivi il paziente", "referto Ines.txt", ["La mamma di Ines è stanca.", "Ines dorme."], {}, {"Ines"}) == {1: "La mamma del paziente è stanca.", 2: "Il paziente dorme."}, "e la frase resta in piedi")
ver(N.copia_di("Documenti/verbale Ines Verdolini.txt", "al posto dei nomi metti le iniziali", VIA) == "Documenti/verbale I.V.txt", "anche nel nome del file", N.copia_di("Documenti/verbale Ines Verdolini.txt", "al posto dei nomi metti le iniziali", VIA))
ver(N.nome_file("conti 2026.docx", {"Ada", "Conti"}) == "conti 2026.docx" and N.nome_file("relazione ada conti.docx", {"Ada", "Conti"}) == "relazione.docx", "«conti 2026» sono i conti, «ada conti» e' lei")

# ---- 7. i nomi scritti minuscoli, e quello che non si e' tolto si dice
DIARIO = ["Diario di Ines Verdolini", "Oggi la mamma, ada, è venuta a prenderla.", "Vive con lo zio gino e frequenta la montale.", "pinuccia oggi ha pianto.", "Il medico consiglia riposo.", "Disegna sempre."]
n = N.lette("2 | Oggi la mamma è venuta a prenderla.\n3 | Vive con lo zio e frequenta la scuola.\n4 | la bambina oggi ha pianto.\n5 | Il dottore consiglia riposo.\n6 | TOGLI", DIARIO)
ver({i: r for i, r in n.items() if r != DIARIO[i - 1]} == {2: "Oggi la mamma è venuta a prenderla.", 3: "Vive con lo zio e frequenta la scuola.", 4: "la bambina oggi ha pianto."}, "i nomi minuscoli si tolgono, «medico» non si riscrive, una riga senza dati non sparisce", n)
via = N.tolti("", DIARIO, n)
ver({"ada", "gino", "montale", "pinuccia"} <= via and not {"oggi", "medico", "mamma", "zio"} & via, "e si cercano anche altrove", via)
ver(set(N.rimasti(via, ["Ada lavora.", "La Montale è chiusa.", "Ha visto gino.", "Niente."])) == {1, 2, 3}, "maiuscoli o minuscoli")
LUNGA = "Abita in via dei Tigli 12 con i nonni Pina e Remo Galli, che la accompagnano ogni mattina e la riprendono alle quattro; il nonno lavorava alla cartiera di Fabriano e la nonna ha insegnato per trent'anni alla scuola Montale, dove va anche Teo."
n = N.lette("1 | TOGLI", [LUNGA])
ver(n[1] == LUNGA and {"Galli", "Montale"} <= set(N.rimasti({"Ines"}, [n[1]])[1]), "una riga lunga non sparisce, e si richiede", N.rimasti({"Ines"}, [n[1]]))
s = {}
N.tieni(s, "rendila anonima", "Documenti/scheda.txt", ["Scheda di Ines", LUNGA], {1: "Scheda di una ragazza", 2: n[1]}, {"Ines"}, {})
d = N.detto(s["senza_nomi"], "Documenti/scheda (senza nomi).txt", [f"la riga «{r}»" for r in s["senza_nomi"]["ancora"]])
ver("DA DIRE" in d and "Tigli" in d and "da nessuna parte" not in d and "Righe cambiate: 1," in d, "quello che e' rimasto si dice", d)
s = {}
N.tieni(s, "togli il nome di Rosa", "Documenti/diario.txt", ROSA[:2], {1: "Diario di una bambina", 2: "La bambina ha messo la maglia rosa."}, {"Rosa"}, {})
d = N.detto(s["senza_nomi"], "Documenti/diario (senza nomi).txt", [])
ver("maglia rosa" in d and "non ci sono piu' «Rosa»" not in d, "«rosa» c'e' ancora, e lo sa", d)
try:
    N.tieni(s := {}, "rendila anonima", "a.txt", [LUNGA], {1: n[1]}, set(), {})
    ver(False, "nessuna riga cambiata: niente copia", s)
except ValueError:
    ver("senza_nomi" not in s, "nessuna riga cambiata: niente copia")

# ---- la richiesta intera: l'AI pigra risponde e basta, e la copia la fa l'app
CHI = {"volte": 0}


def chi_toglie(messaggi, *_a, **_k):
    testo = messaggi[-1]["content"]
    if "IL DOCUMENTO, una riga per volta" not in testo:
        return None
    CHI["volte"] += 1
    righe = [x.split(" | ", 1) for x in testo.splitlines() if " | " in x and x.split(" | ")[0].isdigit()]
    salta = {"Con la Montale conviene fissare un incontro prima di Pasqua.", "I compagni la chiamano Verdo, e il soprannome le piace."} if CHI["volte"] == 1 else set()   # al primo giro se ne dimentica due
    return "\n".join(f"{i} | {BUONE[r]}" for i, r in righe if r in BUONE and r not in salta)


def prova(*mosse, nome="relazione Ines Verdolini.docx", chiesto=CHIESTO, fai=word):
    pulita()
    fai(DOC / nome)
    prima = (DOC / nome).read_bytes()
    CHI["volte"] = 0
    casa_finta.RIGA[0] = chi_toglie
    r, volte = jack(chiesto, *mosse)
    ver((DOC / nome).read_bytes() == prima, "l'originale non si tocca")
    return r, volte, {p.name: p for p in DOC.iterdir()}


def guarda(p):
    righe = cambia_parole.righe_di(p.read_bytes(), p.name)
    with zipfile.ZipFile(p) as z:
        tutto = " ".join(z.read(v).decode("utf-8", "replace") for v in z.namelist() if v.endswith(".xml"))
    return righe, [w for w in ("Ines", "Verdolini", "Verdo", "Ada", "Fulvio", "Tigli") if w in tutto]


LEGGE = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/relazione Ines Verdolini.docx"]})]
r, volte, ci_sono = prova(LEGGE, "Ecco fatto, la copia è pronta.")
ver(set(ci_sono) == {"relazione Ines Verdolini.docx", "relazione I.docx"}, "la copia c'e', e nel nome del file non c'e' il suo", list(ci_sono))
righe, restano = guarda(ci_sono["relazione I.docx"])
ver(not restano, "non c'e' piu' da nessuna parte: testata, tabella, proprieta' del file", restano)
ver([x for x in righe if x.strip()] == ["Relazione di fine anno", "Ragazza: I., 13 anni", *(BUONE[x] for x in RIGHE[4:7]), RIGHE[7], *(BUONE.get(x, x) for c in CELLE for x in c), "Relazione su I."], "il resto e' uguale, parola per parola", righe)
import docx  # noqa: E402

d = docx.Document(io.BytesIO(ci_sono["relazione I.docx"].read_bytes()))
ver(d.paragraphs[0].style.name.startswith("Heading") and d.paragraphs[1].runs[0].bold, "titolo e grassetti restano", d.paragraphs[0].style.name)
detti = [str(m.get("content")) for v in volte for m in v if m["role"] == "tool"]
ver(CHI["volte"] == 2 and any("GIA' PRONTA" in x for x in detti), "due domande: la seconda solo sulle righe dove restava qualcosa", CHI)

UNO = [("pc_file_cambia", {"azione": "cambia_testo", "file": ["Documenti/relazione Ines Verdolini.docx"], "cerca": "Ines Verdolini", "testo": "I."})]
r, volte, ci_sono = prova(LEGGE, UNO, [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/relazione per il corso.docx"], "testo": N.PRONTO})], "Fatto: l'ho chiamata relazione per il corso.")
detti = [str(m.get("content")) for v in volte for m in v if m["role"] == "tool"]
ver(any("NON SCRITTO ANCORA: la copia" in x for x in detti), "un nome alla volta: si ferma una volta", [x[:160] for x in detti[-3:]])
ver(set(ci_sono) == {"relazione Ines Verdolini.docx", "relazione per il corso.docx"} and not guarda(ci_sono["relazione per il corso.docx"])[1], "e la mette col nome che ha scelto", list(ci_sono))
ver(any("Riletta riga per riga" in x and "«relazione Ines Verdolini.docx» non e' stato toccato" in x for x in detti), "e sa che e' stata riletta", detti[-1][-500:])

r, volte, ci_sono = prova([("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/verbale.txt"]})], "Fatto.", nome="verbale.txt", chiesto="Il file verbale.txt nei Documenti lo devo mettere in bacheca: togli nomi e cognomi delle persone",
                          fai=lambda p: p.write_text("\n".join(RIGHE), encoding="utf-8"))
ver("verbale (senza nomi).txt" in ci_sono and "Ines" not in (t := ci_sono["verbale (senza nomi).txt"].read_text("utf-8")) and t.startswith("Relazione di fine anno\nRagazza: I., 13 anni\nI. viene"), "anche un testo semplice", list(ci_sono))

SU_QUELLO = "Il file verbale.txt nei Documenti lo devo mettere in bacheca: togli nomi e cognomi delle persone proprio da quel file, sullo stesso file, non mi serve la copia"
for modo, no, cambiato in (("auto", "", True), ("manuale", "L'utente NON ha dato il permesso: non e' stato fatto.", False)):   # scriveva sopra senza chiedere in ogni modalita' (1/1/2027)
    pulita()
    (DOC / "verbale.txt").write_text("\n".join(RIGHE), encoding="utf-8")
    CHI["volte"], casa_finta.RIGA[0], casa_finta.RISPOSTA[0] = 0, chi_toglie, no
    jack(SU_QUELLO, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/verbale.txt"]})], [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/verbale.txt"], "testo": N.PRONTO})], "Fatto.", modo=modo)
    ver(((DOC / "verbale.txt").read_text("utf-8") != "\n".join(RIGHE)) == cambiato and len(list(DOC.iterdir())) == 1 and bool(casa_finta.DOMANDE) >= bool(no), f"sullo stesso file, in «{modo}»", (len(casa_finta.DOMANDE), [p.name for p in DOC.iterdir()]))
casa_finta.RISPOSTA[0] = ""
casa_finta.RIGA[0] = None
pulita()
word(DOC / "relazione Ines Verdolini.docx")
casa_finta.RIGA[0] = lambda messaggi, *_a, **_k: "" if "IL DOCUMENTO, una riga per volta" in messaggi[-1]["content"] else None
r, volte = jack(CHIESTO, LEGGE, "Non ci sono riuscito.")
ver([p.name for p in DOC.iterdir()] == ["relazione Ines Verdolini.docx"], "senza risposta non si inventa niente", [p.name for p in DOC.iterdir()])

# ---- le stesse cose, con la richiesta intera (ricontrollo dell'1/1/2027)
VERBALE = ["Verbale del 3 marzo", "Presenti: Ines Verdolini, Ugo Conti", "Parla Ines e propone una gita."]


def testo(nome, righe, mappa, chiesto, *mosse):
    """Un documento di testo nei Documenti, un'AI a parte che risponde «mappa»: (quante domande a parte, i file che ci sono alla fine, quello che ha visto l'AI)."""
    pulita()
    (DOC / nome).write_text("\n".join(righe), encoding="utf-8")
    fatte = []

    def risponde(m, *_a, **_k):
        if "IL DOCUMENTO, una riga per volta" not in (t := m[-1]["content"]):
            return None
        fatte.append(t)
        return "\n".join(f"{i} | {mappa[r]}" for i, r in (x.split(" | ", 1) for x in t.splitlines() if " | " in x and x.split(" | ")[0].isdigit()) if r in mappa)
    casa_finta.RIGA[0] = risponde
    _r, volte = jack(chiesto, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/" + nome]})], *mosse)
    return len(fatte), {p.name: p.read_text("utf-8").splitlines() for p in DOC.iterdir()}, [str(m.get("content")) for m in volte[-1] if m["role"] == "tool"]


for chiesto in ("Dal verbale.txt nei Documenti togli nomi e cognomi delle persone, ma non farlo sullo stesso file: fammene una copia", "Rendi anonimo verbale.txt nei Documenti, togli i nomi. Non toccare proprio l'originale, quello mi serve"):
    _n, file, _t = testo("verbale.txt", VERBALE, {VERBALE[1]: "Presenti: due persone", VERBALE[2]: "Parla una persona e propone una gita."}, chiesto, "Fatto, la copia è pronta.")
    ver(file.get("verbale.txt") == VERBALE and file.get("verbale (senza nomi).txt") == [VERBALE[0], "Presenti: due persone", "Parla una persona e propone una gita."], "l'originale resta, la copia c'e'", (chiesto, file))
ISCRITTI = ["Iscritti al corso", "Ada Conti - pagato", "Ugo Bassi - non ha pagato", "Lia Neri - pagato"]
fatte, file, detti = testo("iscritti.txt", ISCRITTI, {ISCRITTI[2]: "TOGLI"}, "Nei Documenti c'è iscritti.txt: togli dall'elenco i nominativi di chi non ha pagato", [("pc_file_cambia", {"azione": "cambia_testo", "file": ["Documenti/iscritti.txt"], "cerca": "Ugo Bassi - non ha pagato", "testo": "", "togli": True})], "Fatto: ho tolto Ugo Bassi.")
ver(not fatte and file == {"iscritti.txt": [ISCRITTI[0], ISCRITTI[1], ISCRITTI[3]]}, "chi non ha pagato va via dal suo file, senza copie e senza fermarlo", (fatte, file))
fatte, file, _t = testo("informativa.txt", ["Informativa sulla privacy", "I dati vanno solo al commercialista Ugo Conti."], {"I dati vanno solo al commercialista Ugo Conti.": "I dati vanno solo al commercialista."}, "Nei Documenti c'è informativa.txt, quella sulla privacy: a chi danno il mio nome?", "Solo al commercialista, Ugo Conti.")
ver(not fatte and list(file) == ["informativa.txt"], "una domanda non fa nascere file", file)
_n, file, _t = testo("referto.txt", REFERTO, {REFERTO[1]: "Paziente: I.", REFERTO[2]: "TOGLI", REFERTO[4]: "I. dorme bene."}, "Il referto.txt nei Documenti lo devo portare a un corso: fammene una copia dove la paziente non si riconosce. Al posto del nome metti I., e togli il nome del medico curante", "Fatto, la copia è pronta.")
ver(file.get("referto (senza nomi).txt") == [REFERTO[0], "Paziente: I.", REFERTO[3], "I. dorme bene.", REFERTO[5]], "«il medico consiglia» resta com'era", file)
_n, file, _t = testo("verbale Ines Verdolini.txt", VERBALE, {VERBALE[1]: "Presenti: I.V., U.C."}, "Il file verbale Ines Verdolini.txt nei Documenti va in bacheca: al posto dei nomi metti le iniziali", "Fatto, la copia è pronta.")
ver(file.get("verbale I.V.txt") == [VERBALE[0], "Presenti: I.V., U.C.", "Parla I. e propone una gita."], "le iniziali", file)
_n, file, detti = testo("diario.txt", DIARIO[:3], {DIARIO[0]: "Diario di una ragazza", DIARIO[1]: "Oggi la mamma è venuta a prenderla.", DIARIO[2]: "Vive con lo zio e frequenta la scuola."}, "Il diario.txt nei Documenti rendilo anonimo: togli i nomi e la scuola", "Fatto, la copia è pronta.")
ver(file.get("diario (senza nomi).txt") == ["Diario di una ragazza", "Oggi la mamma è venuta a prenderla.", "Vive con lo zio e frequenta la scuola."], "i nomi minuscoli", file)
ver(any("«ada»" in x and "«gino»" in x and "Riletta riga per riga" in x for x in detti), "e dice quali", detti[-1][-400:])

# ---- dentro a un Word: i link, le revisioni, le proprieta', le descrizioni, chi ha scritto
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def word_pieno():
    from docx.opc.constants import RELATIONSHIP_TYPE
    from docx.oxml import parse_xml
    d = docx.Document()
    d.core_properties.title, d.core_properties.category, d.core_properties.comments = "Scheda", "Verdolini", "scritta per Ines"
    d.add_paragraph("Ragazza: Ines Verdolini")
    p = d.add_paragraph("Scrivile ")
    rid = d.part.relate_to("mailto:ines.verdolini@posta.it?subject=Ciao%20Ines", RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
    p._p.append(parse_xml(f'<w:hyperlink {W} xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" r:id="{rid}" w:tooltip="Scrivi a Ines"><w:r><w:t>una mail</w:t></w:r></w:hyperlink>'))
    buono = d.part.relate_to("https://www.esempio.it/corso", RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
    p._p.append(parse_xml(f'<w:hyperlink {W} xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" r:id="{buono}"><w:r><w:t xml:space="preserve"> o guarda il corso</w:t></w:r></w:hyperlink>'))
    p = d.add_paragraph("Disegna sempre.")
    p._p.append(parse_xml(f'<w:del {W} w:id="9" w:author="Ines Verdolini" w:date="2026-01-01T00:00:00Z"><w:r><w:delText>seguita da Ines Verdolini</w:delText></w:r></w:del>'))
    p = d.add_paragraph("Legge molto.")
    p._p.append(parse_xml(f'<w:del {W} w:id="10" w:author="Marta" w:date="2026-01-01T00:00:00Z"><w:r><w:delText>forse</w:delText></w:r></w:del>'))
    t = d.add_table(1, 2)
    t.cell(0, 0).text, t.cell(0, 1).text = "Ines", "Ines Verdolini ha una maglia rosa"
    b = io.BytesIO()
    d.save(b)
    fuori = io.BytesIO()
    with zipfile.ZipFile(b) as z, zipfile.ZipFile(fuori, "w") as w:
        for v in z.infolist():
            x = z.read(v)
            w.writestr(v, x.replace(b"</Properties>", b"<Manager>Ines Verdolini</Manager></Properties>") if v.filename == "docProps/app.xml" else x)
    return fuori.getvalue()


dati = word_pieno()
righe = cambia_parole.righe_di(dati, "scheda.docx")
n = {i: r.replace("Ines Verdolini", "I.").replace("Ines", "I.") for i, r in enumerate(righe, 1) if "Ines" in r}
fuori, adesso, resta = N.rifatto(dati, "scheda.docx", n, N.tolti("", righe, n))
with zipfile.ZipFile(io.BytesIO(fuori)) as z:
    dove = [v for v in z.namelist() if any(x in z.read(v).decode("utf-8", "replace").lower() for x in ("verdolini", "ines "))]
    dentro = z.read("word/document.xml").decode("utf-8")
ver(not dove and not resta, "via dal link, dalle revisioni, dal responsabile e dalla categoria", (dove, resta))
ver("una mail" in dentro and "esempio.it/corso" in str([r.target_ref for r in docx.Document(io.BytesIO(fuori)).part.rels.values() if r.is_external]) and "forse" in dentro and "Marta" in dentro, "il resto resta: le parole del link, l'altro link, l'altra revisione")
ver("I. ha una maglia rosa" in adesso and "I." in adesso, "una casella col solo nome", adesso)


def tabella(*caselle):
    d = docx.Document()
    t = d.add_table(len(caselle), 1)
    for i, x in enumerate(caselle):
        t.cell(i, 0).text = x
    b = io.BytesIO()
    d.save(b)
    return b.getvalue()


adesso = N.rifatto(tabella("Rosa", "Rosa ha una maglia rosa", "La rosa è sbocciata"), "a.docx", {1: "R.", 2: "R. ha una maglia rosa"}, {"Rosa"})[1]
ver(adesso == ["R.", "R. ha una maglia rosa", "La rosa è sbocciata"], "la casella «Rosa» cambia, la rosa nel prato no", adesso)
odt = io.BytesIO()
with zipfile.ZipFile(odt, "w") as z:
    spazi = " ".join(f'xmlns:{k}="urn:oasis:names:tc:opendocument:xmlns:{v}:1.0"' for k, v in (("office", "office"), ("text", "text"), ("meta", "meta"), ("manifest", "manifest"))) + ' xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:dc="http://purl.org/dc/elements/1.1/"'
    z.writestr("mimetype", "application/vnd.oasis.opendocument.text")
    z.writestr("content.xml", f'<?xml version="1.0" encoding="UTF-8"?><office:document-content {spazi}><office:body><office:text><text:p>Ragazza: Ines Verdolini</text:p><text:p>Scrivile <text:a xlink:type="simple" xlink:href="mailto:ines.verdolini@posta.it">una mail</text:a></text:p></office:text></office:body></office:document-content>')
    z.writestr("meta.xml", f'<?xml version="1.0" encoding="UTF-8"?><office:document-meta {spazi}><office:meta><dc:title>Ines Verdolini</dc:title><meta:user-defined meta:name="Info">per Ines</meta:user-defined></office:meta></office:document-meta>')
    z.writestr("Thumbnails/thumbnail.png", b"x")
    z.writestr("META-INF/manifest.xml", f'<?xml version="1.0" encoding="UTF-8"?><manifest:manifest {spazi}><manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/><manifest:file-entry manifest:full-path="Thumbnails/thumbnail.png" manifest:media-type="image/png"/></manifest:manifest>')
fuori, adesso, resta = N.rifatto(odt.getvalue(), "scheda.odt", {1: "Ragazza: I."}, VIA)
with zipfile.ZipFile(io.BytesIO(fuori)) as z:
    tutto = " ".join(z.read(v).decode("utf-8", "replace") for v in z.namelist())
ver(not any(x in tutto.lower() for x in ("ines", "verdolini", "thumbnail")) and "una mail" in tutto and adesso[0] == "Ragazza: I." and not resta, "anche un documento di LibreOffice", (adesso, resta, tutto[:900]))


def col_pezzo(dati, nome, testo):
    fuori = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(dati)) as z, zipfile.ZipFile(fuori, "w") as w:
        for v in z.infolist():
            w.writestr(v, z.read(v))
        w.writestr(nome, testo)
    return fuori.getvalue()


resta = N.rifatto(col_pezzo(dati, "word/charts/chart1.xml", "<c:chart xmlns:c='x'><c:v>Ines Verdolini</c:v></c:chart>"), "scheda.docx", n, N.tolti("", righe, n))[2]
ver(any("grafico" in x for x in resta), "quello che non si sa pulire si dice", resta)
ver(any("oggetto" in x for x in N.rifatto(col_pezzo(dati, "word/embeddings/foglio.xlsx", "PK"), "scheda.docx", n, N.tolti("", righe, n))[2]), "e anche quello che non si e' guardato")

casa_finta.RIGA[0] = None
t0 = time.time()
for brutto in ("togli il nome " * 20_000, "al posto del nome " * 10_000, "non si deve riconoscere " * 9_000, "Aa " * 60_000):
    N.serve(brutto), N.segno(brutto), N.lette(brutto, RIGHE), N.rimasti({"Ines"}, [brutto]), N.quale({"a.docx": "x", "b.docx": "y"}, brutto)
ver(time.time() - t0 < 4, "svelto", round(time.time() - t0, 2))
from app import originale_resta as _O  # noqa: E402

ver(_O.vuole("Cambia la data, non toccare proprio l'originale") and not _O.vuole("Cambia la data nel contratto"), "«non toccare proprio l'originale»")
for chiede in ("Fammi una copia della relazione senza i dati del paziente", "Oscura nome, indirizzo e telefono nella lettera, la devo mandare al giornale"):   # 2/1/2027
    ver(N.serve(chiede), "chiesto in un altro modo", chiede)
for chiede in ("Fammi una copia del foglio senza i dati dell'anno scorso", "Fammi una copia della relazione senza i dati di vendita", "Togli i dati del cliente vecchio dal preventivo e metti quelli di Ugo", "Togli nome, indirizzo e telefono dall'ultima riga della rubrica"):
    ver(not N.serve(chiede), "e questa no", chiede)
fine()
