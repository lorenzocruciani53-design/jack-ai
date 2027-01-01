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
ver(n == {2: "Ragazza: I., 13 anni", 3: "", 5: "I. viene al doposcuola da ottobre. I. disegna sempre."}, "si prendono solo le righe dove ha tolto dei dati, non quelle riscritte", n)
via = N.tolti(CHIESTO, RIGHE, n)
ver({"Ines", "Verdolini", "Tigli"} <= via and "Ragazza" not in via and "Indirizzo" not in via, "che cosa e' stato tolto", via)
ver(N.tolti("", ["Ines siede vicino all'aula. All'inizio no"], {1: "I. siede vicino all'aula. All'inizio no"}) == {"Ines"}, "«All'inizio» non e' un nome")
adesso = [n.get(i, r) for i, r in enumerate(RIGHE, 1)]
ver(set(N.rimasti(via, adesso)) == {4, 7}, "il cognome in fondo e il soprannome si trovano", N.rimasti(via, adesso))
ver(N.nome_file("relazione Ines Verdolini.docx", via, "I.") == "relazione I.docx" and N.nome_file("verbale.docx", via) == "verbale.docx" and N.nome_file("Ines.docx", via) == "documento senza nomi.docx", "il nome del file")
forza = N.per_forza(CHIESTO, "relazione Ines Verdolini.docx", RIGHE, n, {"Ines", "Verdolini", "Ada"})
ver(forza[4] == "Genitori: Ada Conti e Fulvio I." and 6 not in forza, "il nome della richiesta non resta, neanche se l'AI lo lascia", forza)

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

casa_finta.RIGA[0] = None
pulita()
word(DOC / "relazione Ines Verdolini.docx")
casa_finta.RIGA[0] = lambda messaggi, *_a, **_k: "" if "IL DOCUMENTO, una riga per volta" in messaggi[-1]["content"] else None
r, volte = jack(CHIESTO, LEGGE, "Non ci sono riuscito.")
ver([p.name for p in DOC.iterdir()] == ["relazione Ines Verdolini.docx"], "senza risposta non si inventa niente", [p.name for p in DOC.iterdir()])

t0 = time.time()
for brutto in ("togli il nome " * 20_000, "al posto del nome " * 10_000, "non si deve riconoscere " * 9_000, "Aa " * 60_000):
    N.serve(brutto), N.segno(brutto), N.lette(brutto, RIGHE), N.rimasti({"Ines"}, [brutto]), N.quale({"a.docx": "x", "b.docx": "y"}, brutto)
ver(time.time() - t0 < 4, "svelto", round(time.time() - t0, 2))
fine()
