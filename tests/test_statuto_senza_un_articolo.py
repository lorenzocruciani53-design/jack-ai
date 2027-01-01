"""«Togli l'articolo 5 dallo statuto, rinumera gli altri, e fammelo in un file nuovo» (1/1/2027): l'originale era finito nel Cestino, i titoli erano righe normali. Lo fa l'app, dentro allo stesso Word."""
import io
import re
import time

import docx
import openpyxl

import casa_finta
from casa_finta import DOC, SC, fine, jack, pulita, ver
from app import articoli_in_fila as A, originale_resta as O, stesso_documento as S


def documento(p, righe, testata="", piede=""):
    d = docx.Document()
    for r in righe:
        par = d.add_heading(level=2) if r.startswith("# ") else d.add_paragraph()
        for i, x in enumerate(r.removeprefix("# ").split("**")):
            if x:
                par.add_run(x).bold = bool(i % 2) or None
    if testata:
        d.sections[0].header.paragraphs[0].text = testata
    if piede:
        d.sections[0].footer.paragraphs[0].text = piede
    d.save(p)


def com_e(p):
    d = docx.Document(io.BytesIO(p.read_bytes()))
    return [("# " if q.style.name.startswith("Heading") else "") + "".join(f"**{x.text}**" if x.bold else x.text for x in q.runs) for q in d.paragraphs], d.sections[0].header.paragraphs[0].text, d.sections[0].footer.paragraphs[0].text


STATUTO = ["**STATUTO**", "# Articolo 1 - Nome e sede", "Ha sede a Fontanella, come dice l'articolo 36 del Codice civile.", "# Articolo 2 - I soci", "Sulla domanda decide il consiglio, secondo l'**articolo 6**, entro 30 giorni.",
           "# Articolo 3 - La quota d'ingresso", "Chi entra paga 15 euro.", "Non la paga chi ha meno di 18 anni.", "# Articolo 4 - Chi non è più socio", "Chi non paga la quota per 2 anni (art. 2).", "# Articolo 5 - L'assemblea", "La convoca il presidente, vedi articolo 7.",
           "# Articolo 6 - Il consiglio", "Valgono le regole degli articoli 5 e 7.", "# Articolo 7 - Il presidente", "Firma le carte. In cassa secondo l'articolo 5 della legge 383 del 2000."]
GIUSTO = ["**STATUTO**", "# Articolo 1 - Nome e sede", "Ha sede a Fontanella, come dice l'articolo 36 del Codice civile.", "# Articolo 2 - I soci", "Sulla domanda decide il consiglio, secondo l'**articolo 5**, entro 30 giorni.",
          "# Articolo 3 - Chi non è più socio", "Chi non paga la quota per 2 anni (art. 2).", "# Articolo 4 - L'assemblea", "La convoca il presidente, vedi articolo 6.",
          "# Articolo 5 - Il consiglio", "Valgono le regole degli articoli 4 e 6.", "# Articolo 6 - Il presidente", "Firma le carte. In cassa secondo l'articolo 5 della legge 383 del 2000."]

# che cosa ha chiesto
for t, che in (("togli l'articolo 5 e rinumera gli altri", ("articolo", 5)), ("Abbiamo deciso di togliere dallo statuto l'articolo 5, quello della quota. Me lo togli e rinumeri quelli che vengono dopo?", ("articolo", 5)), ("l'articolo 5 va tolto, e rimetti in fila i numeri", ("articolo", 5)),
               ("elimina la clausola tre e rinumera", ("clausola", 3)), ("togli il punto 4 e rinumera", ("punto", 4)), ("nel contratto cancella l'art. 7 e rinumera", ("articolo", 7)), ("remove article 4 and renumber the others", ("articolo", 4)),
               ("togli gli articoli 5 e 6 e rinumera", None), ("togli l'articolo 5", None), ("togli la virgola all'articolo 5", None), ("rinumera gli articoli", None), ("leggimi l'articolo 5", None), ("", None), (None, None)):
    ver(A.chiesto_via(t) == che, f"ha chiesto: {t}", A.chiesto_via(t))

# le righe nuove
nudo = lambda rr: [r.removeprefix("# ").replace("**", "") for r in rr]  # noqa: E731
fatto = A.senza(nudo(STATUTO), "articolo", 3)
ver(fatto and fatto[0] == nudo(GIUSTO) and fatto[1] == [] and fatto[2] == 3, "tolto, in fila, coi rimandi giusti", fatto)
ver(A.senza(["1. Pane", "buono", "2. Acqua", "3. Sale, vedi punto 3"], "punto", 2)[0] == ["1. Pane", "buono", "2. Sale, vedi punto 2"], "i punti «1.», «2.»")
ver(A.senza(["Art. 1", "Ciao", "Art. 2", "via", "CAPO II", "Art. 3", "artt. 2-3"], "articolo", 2) == (["Art. 1", "Ciao", "CAPO II", "Art. 2", "artt. 2-2"], ["artt. 2-2"], 1), "il capo resta, e quello tolto che era nominato si dice")
for righe, n, come in ((nudo(STATUTO), 7, "l'ultimo: dove finisce non si sa"), (nudo(STATUTO), 9, "non c'e'"), (["Articolo 1", "a", "Articolo 3", "b", "Articolo 4", "c"], 3, "i numeri non sono in fila"), (["Articolo 1", "a", "Articolo 2", "b", "Articolo 2-bis", "x", "Articolo 3", "c"], 2, "c'e' un bis"),
                       (["parlo dell'articolo 3 e basta"], 3, "non e' uno statuto")):
    ver(A.senza(righe, "articolo", n) is None, f"non si fa: {come}", A.senza(righe, "articolo", n))

# l'originale resta
for si in ("Fammelo in un file nuovo, che quello di adesso mi serve per l'archivio così com'è.", "cambia la data ma l'originale non toccarlo", "fanne una copia e cambia la data nella copia", "correggi la lettera senza toccare l'originale", "il vecchio file lascialo lì", "salvalo con un altro nome", "fai una nuova versione col totale di 1.006 e tieni anche quella di prima", "Aggiorna i prezzi senza sovrascrivere il file originale: fanne una copia", "keep the original as it is"):
    ver(O.vuole(si), f"deve restare: {si}")
for no in ("segna la spesa in spese.xlsx e il totale mettilo in un file nuovo", "contratto.docx lascialo com'è e cambia la data in invito.docx", "cambia il prezzo vecchio con quello nuovo", "togli la riga vecchia e lascia quella nuova", "sostituisci il file vecchio con quello nuovo", "lasciami il titolo com'è e cambia il resto",
           "Aggiungi a opere.txt le opere nuove, quelle che ci sono già lasciale stare", "aumentami i prezzi del 5 per cento, ma senza toccare quelli di adesso", "aggiungi Dora agli iscritti, senza sovrascrivere quelli che ci sono", "Completa la rubrica: non toccare quello che c'è già",
           "fai una copia di sicurezza e poi cambia la data", "fai una copia in Archivio e aggiorna i prezzi", "cambia il prezzo del pane e quello di adesso tienilo in una colonna accanto", "", None):
    ver(not O.vuole(no), f"non l'ha detto: {no}")

# per intero, col PC finto
CHIEDE = ("All'assemblea abbiamo deciso di togliere dallo statuto l'articolo 3, quello della quota d'ingresso. Lo statuto è un Word, statuto.docx, nei Documenti. Me lo togli e rinumeri quelli che vengono dopo? Attento che nel testo ogni tanto c'è scritto «vedi l'articolo tale», devono tornare anche quelli. ")
NUOVO = "Fammelo in un file nuovo, che quello di adesso mi serve per l'archivio così com'è."
LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/statuto.docx"]})]


def prova(*mosse, testo=CHIEDE + NUOVO):
    pulita()
    documento(DOC / "statuto.docx", STATUTO, "Associazione Amici di Campo Vecchio", "Approvato dall'assemblea")
    era = (DOC / "statuto.docx").read_bytes()
    r, volte = jack(testo, *mosse, *["Fatto: lo statuto nuovo è nei Documenti, senza l'articolo 3."] * 4)
    return {f.name: com_e(f) for f in DOC.glob("*.docx")}, (DOC / "statuto.docx").exists() and (DOC / "statuto.docx").read_bytes() == era, "\n".join(str(m.get("content")) for v in volte for m in v if m.get("role") == "tool"), r["reply"]


TUTTO = (GIUSTO, "Associazione Amici di Campo Vecchio", "Approvato dall'assemblea")
NOME = "statuto (versione nuova).docx"
file, uguale, detto, _r = prova(LEGGI, [("pc_file_cambia", {"azione": "scrivi", "file": [f"Documenti/{NOME}"], "testo": "PRONTO"})])
ver(uguale and file.get(NOME) == TUTTO and len(file) == 2, "il file nuovo: titoli, grassetti e intestazione, e quello di prima com'era", file.get(NOME))
ver("3 rimandi" in detto and "Articolo 6 - Il presidente" in detto, "all'AI si dice che cosa c'e' dentro", detto[-500:])
file, uguale, detto, _r = prova(LEGGI)
ver(uguale and file.get(NOME) == TUTTO, "se l'AI risponde senza farlo, lo fa l'app", list(file))
file, uguale, detto, _r = prova(LEGGI, [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/statuto nuovo.docx"], "testo": "PRONTO"})])
ver(uguale and file.get("statuto nuovo.docx") == TUTTO and len(file) == 2, "col nome che sceglie lei", list(file))
TESTO = "\n".join(nudo(GIUSTO)) + " (In cima a ogni pagina: Associazione Amici di Campo Vecchio)"
SOPRA = [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/statuto.docx"], "testo": TESTO, "sostituisci": True})]
file, uguale, detto, _r = prova(LEGGI, SOPRA)
ver(uguale and file.get(NOME) == TUTTO and "gia' pronto" in detto, "se lo riscrive a mano si ferma, e poi lo fa l'app", (list(file), detto[-300:]))
file, uguale, detto, _r = prova(LEGGI, SOPRA, SOPRA)
ver(uguale and file.get(NOME) == TUTTO and len(file) == 2, "se insiste, il suo testo finisce nella copia, con l'aspetto di prima", (list(file), file.get(NOME), detto[-600:]))
file, uguale, detto, _r = prova(LEGGI, [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/statuto.docx"], "testo": "PRONTO", "sostituisci": True})], testo=CHIEDE)
ver(not uguale and file.get("statuto.docx") == TUTTO and len(file) == 1, "senza «in un file nuovo», si cambia quello", (list(file), detto[-300:]))
for modo in ("manuale", "accetta"):   # scriveva sopra senza chiedere in ogni modalita' (1/1/2027)
    pulita()
    documento(DOC / "statuto.docx", STATUTO, "Associazione Amici di Campo Vecchio", "Approvato dall'assemblea")
    era, casa_finta.RISPOSTA[0] = (DOC / "statuto.docx").read_bytes(), "L'utente NON ha dato il permesso: non e' stato fatto."
    jack(CHIEDE, LEGGI, [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/statuto.docx"], "testo": "PRONTO"})], *["Non l'ho toccato."] * 4, modo=modo)
    ver((DOC / "statuto.docx").read_bytes() == era and casa_finta.DOMANDE, f"in «{modo}» si chiede, e col no non si tocca", len(casa_finta.DOMANDE))
    casa_finta.RISPOSTA[0] = ""

# la stessa cosa, con una modifica qualunque
LETTERA = ["**Avviso**", "# Festa", "La festa è il 12 giugno.", "Si comincia alle 18.", "Ognuno porta qualcosa."]


def lettera(*mosse, testo):
    pulita()
    documento(DOC / "avviso.docx", LETTERA, "Il quartiere")
    era = (DOC / "avviso.docx").read_bytes()
    r, volte = jack(testo, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/avviso.docx"]})], *mosse, *["Fatto."] * 4)
    return {f.name: com_e(f)[:2] for f in DOC.glob("*.docx")}, (DOC / "avviso.docx").read_bytes() == era


DIVERSA = (["**Avviso**", "# Festa", "La festa è il 19 giugno.", "Si comincia alle 18.", "Ognuno porta qualcosa."], "Il quartiere")
RESTA = "In avviso.docx, nei Documenti, la festa passa dal 12 al 19 giugno. Cambialo, ma l'originale non toccarlo: fammi un file nuovo."
CAMBIA = [("pc_file_cambia", {"azione": "cambia_testo", "file": ["Documenti/avviso.docx"], "cerca": "12 giugno", "testo": "19 giugno"})]
file, uguale = lettera(CAMBIA, testo=RESTA)
ver(uguale and file.get("avviso (versione nuova).docx") == DIVERSA and len(file) == 2, "una data: la copia la fa l'app, e si cambia quella", file)
INTERO = lambda nome, **k: [("pc_file_cambia", {"azione": "scrivi", "file": [f"Documenti/{nome}"], "testo": "Avviso\n\n## Festa\nLa festa è il 19 giugno.\nSi comincia alle 18.\nOgnuno porta qualcosa.", **k})]  # noqa: E731
file, uguale = lettera(INTERO("avviso.docx", sostituisci=True), testo=RESTA)
ver(uguale and file.get("avviso (versione nuova).docx") == DIVERSA and len(file) == 2, "riscritto per intero: la copia, con l'aspetto di prima", file)
file, uguale = lettera(INTERO("avviso 19 giugno.docx"), testo=RESTA)
ver(uguale and file.get("avviso 19 giugno.docx") == DIVERSA and len(file) == 2, "con un nome suo: l'aspetto resta", file)
file, uguale = lettera(CAMBIA, testo="In avviso.docx, nei Documenti, la festa passa dal 12 al 19 giugno. Cambialo.")
ver(not uguale and file == {"avviso.docx": DIVERSA}, "se non l'ha detto, si cambia quello", file)
file, uguale = lettera(INTERO("avviso.docx", sostituisci=True), testo="In avviso.docx, nei Documenti, la festa passa dal 12 al 19 giugno. Riscrivilo giusto.")
ver(not uguale and file.get("avviso.docx") == DIVERSA, "riscritto sopra: l'aspetto resta", file)
file, uguale = lettera([("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/verbale.docx"], "testo": "Verbale\nEravamo in sei.\nSi e' parlato della festa.\nAlle 20 tutti a casa."})], testo="Leggi avviso.docx nei Documenti e poi scrivimi verbale.docx con: eravamo in sei, si è parlato della festa, alle 20 tutti a casa.")
ver(uguale and "verbale.docx" in file and file["verbale.docx"][1] == "", "un documento tutto nuovo resta nuovo", file)

# quando la copia l'ha gia' fatta l'AI, e con un foglio Excel
def spese(testo, *mosse):
    pulita()
    w = openpyxl.Workbook()
    for r in (["Voce", "Euro"], ["Pane", 12.5], ["Luce", 60]):
        w.active.append(r)
    w.save(DOC / "spese.xlsx")
    era = (DOC / "spese.xlsx").read_bytes()
    jack(testo, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/spese.xlsx"]})], *mosse, *["Fatto."] * 3)
    return (DOC / "spese.xlsx").read_bytes() == era, {str(f.relative_to(DOC)).replace("\\", "/"): [c.value for c in list(openpyxl.load_workbook(f).active.iter_rows())[-1]] for f in DOC.rglob("*.xlsx") if f.parent != DOC or f.name != "spese.xlsx"}


METTI = lambda dove="Documenti/spese.xlsx", voce="Gas", euro=45: [("pc_foglio", {"che": "aggiungi", "file": dove, "righe": [{"Voce": voce, "Euro": euro}]})]  # noqa: E731
COPIA = lambda dove: [("pc_file_cambia", {"azione": "copia", "file": ["Documenti/spese.xlsx"], "in": dove})]  # noqa: E731
DUE = "Aggiungi a spese.xlsx, nei Documenti, il gas, 45 euro, e l'acqua, 20 euro. L'originale però lascialo com'è, fammi una copia."
NELLA = "Nel foglio spese.xlsx dei Documenti va messo il gas, 45 euro. Fanne una copia e aggiungilo nella copia."
for come, torna, aspetto in (("due righe, una copia sola", spese(DUE, METTI(), METTI(voce="Acqua", euro=20)), (True, {"spese (versione nuova).xlsx": ["Acqua", 20]})),
                             ("la copia l'ha fatta l'AI, e cambia quella", spese(NELLA, COPIA("Documenti/spese copia.xlsx"), METTI("Documenti/spese copia.xlsx")), (True, {"spese copia.xlsx": ["Gas", 45]})),
                             ("la copia l'ha fatta l'AI, e cambiava l'originale", spese(NELLA, COPIA("Documenti/spese copia.xlsx"), METTI()), (True, {"spese copia.xlsx": ["Gas", 45]})),
                             ("una copia con lo stesso nome in un'altra cartella", spese(NELLA, COPIA("Documenti/Copie"), METTI("Documenti/Copie/spese.xlsx")), (True, {"Copie/spese.xlsx": ["Gas", 45]})),
                             ("una copia di sicurezza, e si cambia l'originale", spese("Fai una copia di sicurezza di spese.xlsx, che sta nei Documenti, in Documenti/Archivio, e poi aggiungi il gas, 45 euro.", COPIA("Documenti/Archivio"), METTI()), (False, {"Archivio/spese.xlsx": ["Luce", 60]}))):
    ver(torna == aspetto, come, torna)

# le righe nuove dentro allo stesso documento
d = io.BytesIO()
documento(d, ["**A**", "uguale", "uno", "uguale", "due", "uguale", "tre"])
for nuove in (["A", "uguale", "uno", "uguale", "due"], ["A", "uguale", "uno", "uguale", "due", "nuova", "uguale", "tre"], ["A", "uguale", "uno", "uguale", "DUE!", "uguale", "tre", "quattro"], ["A", "uguale", "due", "uguale", "tre"]):
    f = S.rifatto(d.getvalue(), "x.docx", nuove)
    ver(f is not None and nudo(com_e(type("P", (), {"read_bytes": lambda self, f=f: f})())[0]) == nuove, f"righe uguali ripetute: {nuove}")
ver(S.rifatto(d.getvalue(), "x.docx", ["A", "uguale", "uno", "uguale", "due", "uguale", "tre"]) is None and S.rifatto(b"rotto", "x.docx", ["a", "b"]) is None and S.rifatto(d.getvalue(), "x.pdf", ["a"]) is None, "niente da cambiare, o non si legge: None")
for lungo in ("Articolo 1 - a\nvedi articolo 2\n" * 2000, "articolo " * 20_000, "l'articolo 5 togli " * 250, "(In cima a ogni pagina: " * 4000, "art. 1, 2, 3, " * 5000):
    t0 = time.perf_counter()
    A.chiesto_via(lungo), A.senza(lungo.split("\n")[:4000], "articolo", 2), O.vuole(lungo), S.pulite(lungo)
    ver(time.perf_counter() - t0 < 1, f"veloce: {lungo[:16]!r}", round(time.perf_counter() - t0, 2))
del re, SC
fine()
