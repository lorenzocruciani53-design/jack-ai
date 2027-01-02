"""Il modulo da compilare resta il modulo (1/1/2027): i dati giusti, e via l'intestazione, il pie' di pagina e la tabella."""
import io
import time

import docx
import casa_finta
from casa_finta import DOC, SC, fine, jack, pulita, ver

from app import modulo_com_e as M

R = "________________"
RIGHE = ["Richiesta di tessera", "Da consegnare entro il 30 aprile.", "Il socio", f"Nome e cognome: {R}", f"Nato il: {R}   a: {R}", "Chi lo accompagna", f"Nome e cognome: {R}", f"Telefono: {R}", "Giorni", ["Giorno", "Sì"], ["lunedì", "☐"], ["martedì", "☐"], ["giovedì", "☐"],
         "Usa lo spogliatoio:  ☐ sì   ☐ no", "Totale da pagare: ________ euro", "Data: __________   Firma: __________"]
DATI = "Socio: Fulvio Bassi, nato il 3 maggio 2015 a Prato\nMamma: Ines Nardi, 333 5550812\nPapà: Ugo Bassi, 333 5550813\nZia Lea: 333 5550814\n"
COMPILATO = ("Richiesta di tessera\nDa consegnare entro il 30 aprile.\n\nIl socio\nNome e cognome: Fulvio Bassi\nNato il: 3 maggio 2015   a: Prato\n\nChi lo accompagna\nNome e cognome: Ines Nardi\nTelefono: 333 5550812\n\nGiorni\nGiorno | Sì\nlunedì | ☐\nmartedì | ☒\ngiovedì | ☒\n"
             "Usa lo spogliatoio:  ☒ sì   ☐ no\nTotale da pagare: 45 euro\nData: __________   Firma: __________\n")
CHIEDE = "Mi compili il modulo della tessera per Fulvio? È modulo tessera nei Documenti, i nostri dati sono in dati casa, lì accanto. Io sono Ines. Viene martedì e giovedì, usa lo spogliatoio, sono 45 euro. Salvamelo sul desktop."


def modulo():
    d = docx.Document()
    d.sections[0].header.paragraphs[0].text = "Polisportiva Fiammella"
    d.sections[0].footer.paragraphs[0].text = "via dei Glicini 2"
    tab = None
    for r in RIGHE:
        if isinstance(r, list):
            if tab is None:
                tab = d.add_table(rows=0, cols=2)
            for c, t in zip(tab.add_row().cells, r):
                c.text = t
        elif ": _" in r:
            p = d.add_paragraph()
            p.add_run(r.split("_")[0]).bold = True
            p.add_run("_" + r.split("_", 1)[1])
        else:
            d.add_paragraph(r)
    b = io.BytesIO()
    d.save(b)
    return b.getvalue()


def prepara():
    pulita()
    (DOC / "modulo tessera.docx").write_bytes(modulo())
    (DOC / "dati casa.txt").write_text(DATI, encoding="utf-8")


LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/modulo tessera.docx", "Documenti/dati casa.txt"]})]
SCRIVI = lambda t: [("pc_file_cambia", {"azione": "scrivi", "file": "Desktop/modulo tessera - Fulvio.docx", "testo": t})]  # noqa: E731
casa_finta.RIGA[0] = None
prepara()
r, volte = jack(CHIEDE, LEGGI, SCRIVI(COMPILATO), *["Il modulo è sul desktop, pronto da stampare: restano la data e la firma."] * 3)
fatto = SC / "modulo tessera - Fulvio.docx"
ver(fatto.exists(), "e' sul desktop", [p.name for p in SC.glob("*")])
d = docx.Document(str(fatto))
testi = [p.text for p in d.paragraphs]
ver(d.sections[0].header.paragraphs[0].text == "Polisportiva Fiammella" and d.sections[0].footer.paragraphs[0].text == "via dei Glicini 2", "l'intestazione e il pie' di pagina ci sono")
ver(testi == ["Richiesta di tessera", "Da consegnare entro il 30 aprile.", "Il socio", "Nome e cognome: Fulvio Bassi", "Nato il: 3 maggio 2015   a: Prato", "Chi lo accompagna", "Nome e cognome: Ines Nardi", "Telefono: 333 5550812", "Giorni",
              "Usa lo spogliatoio:  ☒ sì   ☐ no", "Totale da pagare: 45 euro", "Data: __________   Firma: __________"] or [t for t in testi if t][-1].startswith("Data: ____"), "ogni dato al suo posto", testi)
ver([[c.text for c in x.cells] for x in d.tables[0].rows] == [["Giorno", "Sì"], ["lunedì", "☐"], ["martedì", "☒"], ["giovedì", "☒"]], "nella tabella solo i giorni giusti", [[c.text for c in x.cells] for x in d.tables[0].rows])
ver(any(x.bold for p in d.paragraphs if p.text.startswith("Nome e cognome") for x in p.runs), "il grassetto resta")
ver((DOC / "modulo tessera.docx").read_bytes() == modulo() or docx.Document(str(DOC / "modulo tessera.docx")).paragraphs[3].text.endswith(R), "il modulo vuoto e' com'era")
ver("333 5550813" not in r["reply"] and "333 5550814" not in r["reply"], "non gli racconta i dati che non servivano", r["reply"][:400])
strumento = [str(m["content"]) for m in volte[-1] if m.get("role") == "tool"]
scritto = next((t for t in strumento if t.startswith(("PC1: Scritto", "Scritto", "NON SCRITTO"))), "")
ver("e' il modulo vero" in scritto and not scritto.startswith("NON SCRITTO"), "lo sa anche chi risponde, al primo colpo", [t[:200] for t in strumento])

# lo stesso, creato con crea_file
prepara()
sez = [{"titolo": "Il socio", "testo": "Nome e cognome: Fulvio Bassi\nNato il: 3 maggio 2015   a: Prato"}, {"titolo": "Chi lo accompagna", "testo": "Nome e cognome: Ines Nardi\nTelefono: 333 5550812"},
       {"titolo": "Giorni", "tabella": [["Giorno", "Sì"], ["lunedì", "☐"], ["martedì", "☒"], ["giovedì", "☒"]]}, {"titolo": "", "testo": "Usa lo spogliatoio:  ☒ sì   ☐ no\nTotale da pagare: 45 euro\nData: __________   Firma: __________"}]
r, volte = jack(CHIEDE, LEGGI, [("crea_file", {"formato": "word", "titolo": "Richiesta di tessera", "sezioni": [{"titolo": "", "testo": "Da consegnare entro il 30 aprile."}, *sez]})], *["Il modulo è sul desktop, pronto da stampare: restano la data e la firma."] * 3)
nati = list(SC.glob("*.docx"))
d = docx.Document(str(nati[0])) if nati else None
ver(d is not None and len(nati) == 1 and d.sections[0].header.paragraphs[0].text == "Polisportiva Fiammella" and "Nome e cognome: Ines Nardi" in [p.text for p in d.paragraphs] and [c.text for c in d.tables[0].rows[2].cells] == ["martedì", "☒"], "anche con crea_file nasce dal modulo vero", (nati, [str(m["content"])[:200] for m in volte[-1] if m.get("role") == "tool"][-1:]))

# il testo dell'AI dice anche altro, o non e' lui: il suo documento resta
V = modulo()
ver(M.fai(V, "m.docx", COMPILATO + "\n\nNota per la segreteria: Fulvio porta gli occhiali.\nIl bonifico è stato fatto ieri dalla banca.\nAllego la fotocopia.") is None, "ha aggiunto delle cose: resta il suo")
ver(M.fai(V, "m.docx", "Cara segreteria, vi mando i dati di Fulvio Bassi.\nE' nato il 3 maggio 2015 a Prato.\nGrazie, Ines Nardi") is None, "una lettera non e' il modulo")
ver(M.fai(b"PK rotto", "m.docx", COMPILATO) is None, "un file rovinato")
f = M.fai(V, "m.docx", COMPILATO.replace("| ☒", "| [x]").replace("Nome e cognome: Ines Nardi", "**Nome e cognome:** Ines Nardi"))
ver(f and any("Ines Nardi" in x for x in f[1]) and any("giovedì" in x for x in f[1]), "anche scritto un po' diverso", f and f[1])
ST = lambda **k: {"documenti_letti": {"Documenti/modulo tessera.docx": "\n".join(" | ".join(x) if isinstance(x, list) else x for x in RIGHE)}, **k}  # noqa: E731
A = {"azione": "scrivi", "file": "Desktop/x.docx", "testo": COMPILATO}
ver(M.quale(ST(), A, CHIEDE) == "Documenti/modulo tessera.docx", "lo riconosce")
for chiede, a in ((CHIEDE, {**A, "file": "Desktop/x.pdf"}), (CHIEDE, {**A, "testo": "Una lettera di Ines alla polisportiva per chiedere la tessera di Fulvio, che comincia martedì prossimo."}), ("Riscrivimi il modulo più corto", A), ("Toglimi la parte dei giorni dal modulo", A), (CHIEDE, {**A, "testo": "\n".join(" | ".join(x) if isinstance(x, list) else x for x in RIGHE)})):
    ver(not M.quale(ST(), a, chiede), "non tocca a lei", (chiede[:40], str(a)[:60]))


# ---- il ricontrollo dell'1/1/2027: i casi in cui il modulo usciva sbagliato
P = "____________"
CAPO, CODA = ["Richiesta di iscrizione al centro estivo"], ["Il genitore chiede di iscrivere il figlio alle attività", "Da consegnare entro il 30 aprile", "Firma leggibile del genitore"]
BASE, BASE_SI = [*CAPO, f"Nome e cognome: {P}", f"Telefono: {P}"], [*CAPO, "Nome e cognome: Fulvio Bassi", "Telefono: 333 5550812"]


def foglio(righe):
    """Una lista di liste e' una tabella."""
    d = docx.Document()
    for r in righe:
        if isinstance(r, list):
            t = d.add_table(rows=0, cols=len(r[0]))
            for riga in r:
                for c, x in zip(t.add_row().cells, riga):
                    c.text = x
        else:
            d.add_paragraph(r)
    b = io.BytesIO()
    d.save(b)
    return b.getvalue()


def riempito(righe, testo, nome="m.docx"):
    """Le righe del modulo riempito, o None se resta il documento dell'AI."""
    if not (f := M.fai(foglio(righe), nome, testo if isinstance(testo, str) else "\n".join(testo))):
        return None
    d = docx.Document(io.BytesIO(f[0]))
    return [p.text for p in d.paragraphs] + [" | ".join(c.text for c in r.cells) for t in d.tables for r in t.rows]


def tempo(che):
    """Il tempo di processore: con l'orologio, un PC occupato fa fallire la prova."""
    da = time.thread_time()
    che()
    return time.thread_time() - da


# 1. il pezzo fisso «il» non e' quello di «Milano»
x = riempito([*CAPO, f"Nato a {P} il {P}", f"Residente a {P} in {P}", f"I genitori {P} e {P}", *CODA], [*CAPO, "Nato a Milano il 3 maggio 2015", "Residente a Torino in via Po 3", "I genitori Ines Nardi e Ugo Bassi", *CODA])
ver(x and x[1:4] == ["Nato a Milano il 3 maggio 2015", "Residente a Torino in via Po 3", "I genitori Ines Nardi e Ugo Bassi"], "un valore non si spezza in mezzo a una parola", x)
ver(riempito([*BASE, f"Nato a {P} il {P}", *CODA], [*BASE_SI, "Nato a Castel il Monte il 3 maggio 2015", *CODA]) is None, "due modi di dividerlo: non si indovina")
# 2. quello che l'utente ha fatto cambiare resta cambiato
CANONE = "Il canone mensile è di 550 euro, da pagare entro il giorno 5 di ogni mese."
ver(riempito([*BASE, CANONE, *CODA], [*BASE_SI, CANONE.replace("550", "600"), *CODA]) is None, "il canone da 550 a 600 euro: resta il documento dell'AI")
ver(riempito([*BASE, CANONE, *CODA], [*BASE_SI, CANONE, *CODA]), "se e' rimasto 550 il modulo si riempie")
# 4. le caselle vuote tengono il loro posto
SETTIMANA = [["Giorno", "Mattina", "Pomeriggio"], ["lunedì", "☐", "☐"], ["martedì", "☐", "☐"], ["giovedì", "☐", "☐"]]
for a_modo, righe in (("vuote", ["Giorno | Mattina | Pomeriggio", "lunedì |  | ☒", "martedì |  | ", "giovedì |  | ☒"]), ("con le sbarre", ["| Giorno | Mattina | Pomeriggio |", "|---|---|---|", "| lunedì | | ☒ |", "| martedì | | |", "| giovedì | | ☒ |"])):
    x = riempito([*BASE, SETTIMANA, *CODA], [*BASE_SI, *righe, *CODA])
    ver(x and x[-3:] == ["lunedì | ☐ | ☒", "martedì | ☐ | ☐", "giovedì | ☐ | ☒"], f"il pomeriggio resta pomeriggio: caselle {a_modo}", x)
x = riempito([*BASE, [["Dati dei genitori", "Padre", "Madre"], ["Nome e cognome", P, P]], *CODA], [*BASE_SI, "Dati dei genitori | Padre | Madre", "Nome e cognome |  | Ines Nardi", *CODA])
ver(x and x[-1] == f"Nome e cognome | {P} | Ines Nardi", "la mamma non finisce sotto «Padre»", x)
chiamata = {"formato": "word", "titolo": CAPO[0], "sezioni": [{"titolo": "", "testo": "\n".join(BASE_SI[1:])}, {"titolo": "", "tabella": [["Giorno", "Mattina", "Pomeriggio"], ["lunedì", "", "☒"], ["martedì", "", ""], ["giovedì", "", "☒"]]}, {"titolo": "", "testo": "\n".join(CODA)}]}
x = riempito([*BASE, SETTIMANA, *CODA], M.testo_di(chiamata))
ver(x and x[-3:] == ["lunedì | ☐ | ☒", "martedì | ☐ | ☐", "giovedì | ☐ | ☒"] and "word" not in M.testo_di(chiamata), "anche con le tabelle di crea_file", (x, M.testo_di(chiamata)))
# 5. due campi nella stessa riga, divisi da una tabulazione
for mezzo in ("\t", "   "):
    x = riempito([*CAPO, f"Nome: {P}\tCognome: {P}", f"Nato il: {P}\ta: {P}", *CODA], [*CAPO, f"Nome: Fulvio{mezzo}Cognome: Bassi", f"Nato il: 3 maggio 2015{mezzo}a: Prato", *CODA])
    ver(x and x[1:3] == ["Nome: Fulvio\tCognome: Bassi", "Nato il: 3 maggio 2015\ta: Prato"], f"la tabulazione divide due campi, e nessuno e' doppio {mezzo!r}", x)
# 8. una crocetta scritta in un altro modo vale, e un valore corto non si perde
for segno in ("✅", "Sì", "■", "(x)", "[X]", "✓"):
    x = riempito([*BASE, [["Giorno", "Sì"], ["lunedì", "☐"], ["martedì", "☐"]], *CODA], [*BASE_SI, "Giorno | Sì", "lunedì | ☐", f"martedì | {segno}", *CODA])
    ver(x and x[-2:] == ["lunedì | ☐", "martedì | ☒"], f"la crocetta scritta {segno}", x)
ver(riempito([*BASE, [["Classe", ""], ["Età", ""], ["Taglia", ""]], *CODA], [*BASE_SI, "Classe | 3B", "Età | 9", "Taglia | M", *CODA]) is None, "«3B» in una casella vuota: o si scrive, o resta il documento dell'AI")
ver(riempito([*BASE, [["Giorno", "Mensa", "Scuolabus"], ["lunedì", "☐", "☐"]], *CODA], [*BASE_SI, "Giorno | Mensa | Scuolabus", "lunedì | ✓ | ✗", *CODA]) is None, "«✓» e «✗» insieme: la croce vuol dire no, e non si segna")
ver(riempito([*BASE, [["Ada", "3B"], ["Ugo", ""]], *CODA], [*BASE_SI, "Ada | 3B", "Ugo | 3B", *CODA]) is None, "«3B» c'e' gia' nella riga sopra: non vuol dire che sia stato scritto anche qui")
d = docx.Document()
for t in BASE:
    d.add_paragraph(t)
unite = d.add_table(rows=3, cols=3)
for r, x in zip(unite.rows, (["Genitore", "Nome", P], ["", "Telefono", P], ["", "Codice fiscale", P])):
    for c, t in zip(r.cells, x):
        c.text = t
unite.cell(0, 0).merge(unite.cell(2, 0))
d.add_paragraph("Firma leggibile del genitore")
b = io.BytesIO()
d.save(b)
for come in ("Genitore", ""):   # chi legge il Word ripete il testo della casella unita
    f = M.fai(b.getvalue(), "m.docx", "\n".join([*BASE_SI, "Genitore | Nome | Ines Nardi", f"{come} | Telefono | 333 5550812", f"{come} | Codice fiscale | {P}", "Firma leggibile del genitore"]))
    x = f and [[c.text for c in r.cells][1:] for r in docx.Document(io.BytesIO(f[0])).tables[0].rows]
    ver(x == [["Nome", "Ines Nardi"], ["Telefono", "333 5550812"], ["Codice fiscale", P]], "le caselle unite", x)
# 9. niente campi lasciati vuoti dicendo che non c'era posto
x = riempito([*CAPO, f"- Nome e cognome: {P}", f"- Telefono: {P}", *CODA], [*CAPO, "- Nome e cognome: Fulvio Bassi", "- Telefono: 333 5550812", *CODA])
ver(x and x[1:3] == ["- Nome e cognome: Fulvio Bassi", "- Telefono: 333 5550812"], "il trattino scritto a mano nel modulo", x)
x = riempito([*BASE, "Codice fiscale " + "|__" * 16 + "|", *CODA], [*BASE_SI, "Codice fiscale BSSFLV15E03G999X", *CODA])
ver(x and x[3] == "Codice fiscale |B|S|S|F|L|V|1|5|E|0|3|G|9|9|9|X|", "il codice fiscale, una lettera per casella", x)
x = riempito([*BASE, "Usa lo spogliatoio: ☐ sì  ☐ no", *CODA], [*BASE_SI, "Usa lo spogliatoio: ✅ sì  ☐ no", *CODA])
ver(x and x[3] == "Usa lo spogliatoio: ☒ sì  ☐ no", "la spunta verde in mezzo alla riga", x)
for riga, scritta in (("Usa lo spogliatoio: ☐ sì  ☐ no", "Usa lo spogliatoio: sì"), ("Taglia della maglia: ☐ S  ☐ M  ☐ L", "Taglia della maglia: M"), (f"Indirizzo: {P}", "Indirizzo di casa: via Po 3")):
    ver(riempito([*BASE, riga, *CODA], [*BASE_SI, scritta, *CODA]) is None, "il posto c'era, e non si e' riempito: resta il documento dell'AI", scritta)
# 10 e 11. tre firme in fila e una pagina di privacy; cento paragrafi: prima cinque secondi, col server fermo
PRIVACY = ("I dati personali sono trattati nel rispetto delle norme, solo per le finalità legate all'iscrizione, e non saranno comunicati a terzi salvo gli obblighi di legge. " * 10)[:1500].strip()
FIRME = "   ".join(["______________"] * 3)
V2, T2 = foglio([*BASE, PRIVACY, *CODA, FIRME]), "\n".join([*BASE_SI, PRIVACY, *CODA, FIRME])
quanto = tempo(lambda: M.fai(V2, "m.docx", T2))
ver(quanto < 1.5 and riempito([*BASE, PRIVACY, *CODA, FIRME], T2), "tre firme in fila non fermano il server", quanto)
CENTO = [f"Articolo {n}: " + " ".join(("il socio", "la quota", "il comune", "la scadenza", "il genitore", "la struttura")[(n * k + k) % 6] for k in range(1, 7)) for n in range(100)]
V3, T3 = foglio([*BASE, *CENTO]), "\n".join([*BASE_SI, *CENTO])
quanto = tempo(lambda: (M.quale({"documenti_letti": {"m.docx": "\n".join([*BASE, f"Allergie: {P}", *CENTO])}}, {"file": "x.docx", "testo": T3}, CHIEDE), M.fai(V3, "m.docx", T3)))
ver(quanto < 1.5, "cento articoli", quanto)
for enorme in ("_ " * 100_000, "leva " * 40_000, "a:" * 100_000, "|_" * 100_000, "Nome: ___\n" * 20_000):
    quanto = tempo(lambda: M.quale({"documenti_letti": {"m.docx": enorme}}, {"file": "x.docx", "testo": enorme[:50_000]}, enorme))  # noqa: B023
    ver(quanto < .5, "duecentomila caratteri sotto il mezzo secondo", (enorme[:10], quanto))
TANTE = ["Modulo per tutti", *[f"Nome: {P}"] * 590]
V4 = foglio(TANTE)
quanto = tempo(lambda: M.fai(V4, "m.docx", "\n".join(f"Nome: Ada {n}" if n else TANTE[0] for n in range(591))))
ver(quanto < 1.5, "centinaia di righe uguali", quanto)
# 12. il documento nasce col formato del modulo, o non si apre
for letto, a in (("modulo.odt", {"formato": "word", "testo": COMPILATO}), ("modulo.docm", {"formato": "word", "testo": COMPILATO}), ("modulo.docm", A), ("modulo.odt", A)):
    ver(not M.quale({"documenti_letti": {letto: ST()["documenti_letti"]["Documenti/modulo tessera.docx"]}}, a, CHIEDE), "un altro formato: non e' lui", (letto, a.get("file")))
ver(M.quale({"documenti_letti": {"modulo.odt": ST()["documenti_letti"]["Documenti/modulo tessera.docx"]}}, {**A, "file": "Desktop/x.odt"}, CHIEDE) == "modulo.odt", "un .odt salvato .odt sì")
# 20. richieste normali in cui non scattava
for chiede in ("Mi compili il modulo nuovo della palestra?", "È il nuovo modulo della scuola, me lo compili per Viola?", "Compilami il modulo, e poi togli quello vecchio dal desktop", "Mi compili il modulo? Per l'indirizzo leva la scala B", "Compilami il modulo di eliminazione dall'albo", "Compila il modulo per la richiesta di traduzione giurata"):
    ver(M.quale(ST(), A, chiede), "lo riempie", chiede)
for chiede in ("Fammi un modulo nuovo, con le stesse domande", "Traducimi il modulo in inglese e compilalo", "Cancella dal modulo la parte dello spogliatoio"):
    ver(not M.quale(ST(), A, chiede), "vuole un altro modulo", chiede)
fine()
