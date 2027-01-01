"""Il quinto ricontrollo del 1/1/2027, seconda parte: un refuso nel nome del cliente o una firma diversa facevano sparire l'intestazione del preventivo, e una tabella di turni rifatta teneva fermo Jack un minuto."""
import difflib
import io
import random
import time

import docx

from casa_finta import DOC, fine, jack, pulita, ver
from app import stesso_documento as D

# ---------------------------------------------------------------- un refuso non e' un altro cliente, e chi firma non e' il destinatario


def doc(righe, testata, piede=""):
    d = docx.Document()
    d.sections[0].header.paragraphs[0].text, d.sections[0].footer.paragraphs[0].text = testata, piede
    for r in righe:
        d.add_paragraph(r)
    fuori = io.BytesIO()
    d.save(fuori)
    return fuori.getvalue()


def scritte(dati):
    d = docx.Document(io.BytesIO(dati))
    return d.sections[0].header.paragraphs[0].text, d.sections[0].footer.paragraphs[0].text


def riscritta(vecchie, nuove, chiesto, testata, piede="", lo_stesso=True):
    """(in cima, in fondo) dopo che l'AI ha rimandato tutto il testo."""
    note = [f"(In cima a ogni pagina: {testata})"] + ([f"(In fondo a ogni pagina: {piede})"] if piede else [])
    r = D.riscritto(doc(vecchie, testata, piede), "lettera.docx", D.pulite("\n".join([*vecchie, *note])), D.pulite("\n".join([*nuove, *note])), chiesto, lo_stesso)
    return scritte(r[0]) if r else None


BINI = "Mobilificio Bini - Preventivo n. 12 del 3 marzo"
CORPO = ["le mando il preventivo per la cucina.", "Il totale è di 4.500 euro.", "La consegna è in 30 giorni."]
SALUTI = ["Cordiali saluti,", "Aldo Bini"]
LETTERA = lambda a_chi, firma=SALUTI: [a_chi, *CORPO, *firma]  # noqa: E731
for prima, dopo, chiesto in (("Gentile Marco Rosi,", "Gentile Marco Rossi,", "Il cliente si chiama Rossi, non Rosi: correggimelo nella lettera"), ("Gentile Marco Rosi,", "Gentile Marco Rossi,", "sistemami il nome del cliente"), ("Gentile Sig. Rosi,", "Gentile Sig. Rossi,", "Il cliente si chiama Rossi, correggi"),
                             ("Gentile Sig. Rosi,", "Gentile Sig.ra Rossi,", "È la signora Rossi, non il sig. Rosi, correggi"), ("Spett. Carla Feraris,", "Spett. Carla Ferrari,", "il cognome è sbagliato"), ("Gentile Nicolo Rosi,", "Gentile Nicolò Rosi,", "Nicolò con l'accento"), ("Gentile Marko Rosi,", "Gentile Marco Rossi,", "ci sono due refusi nel nome, sistemali"),
                             ("Gentile Paolo Neri,", "Gentile Paola Neri,", "è Paola, non Paolo"), ("Egregio Signor Neri,", "Gentile Signor Neri,", "metti Gentile al posto di Egregio"), ("Gentile Marco Rosi,", "Gentile Marco Rosi e Anna Bassi,", "aggiungi anche la moglie, Anna Bassi")):
    ver((fatto := riscritta(LETTERA(prima), LETTERA(dopo), chiesto, BINI)) == (BINI, ""), f"lo stesso cliente, l'intestazione resta: {prima} → {dopo}", fatto)
for prima, dopo, chiesto in (("Gentile Aldo Neri,", "Gentile Ines Conti,", "riscrivilo per Ines Conti"), ("Gentile Marco Rosi,", "Gentile Anna Rossi,", "riscrivilo per Anna Rossi"), ("Gentile Marco Neri,", "Gentile Marco Conti,", "adesso è per Marco Conti"), ("Gentile Paolo Neri,", "Gentile Paola Neri,", "adesso è per Paola Neri"),
                             ("Gentile Ada Neri,", "Gentile Ida Neri,", "riscrivilo per Ida Neri"), ("Gentile Sig. Neri,", "Gentile Sig. Nesi,", "riscrivilo per il signor Nesi"), ("Gentile Sig. Neri,", "Gentile Sig. Conti,", "riscrivilo per il signor Conti"), ("Gentile Marco Neri,", "Gentile Marco Noti,", "cambia il nome"), ("Gentile Marco Rosi,", "Gentile Marco Rossi,", "è un altro cliente, Marco Rossi")):
    ver((fatto := riscritta(LETTERA(prima), LETTERA(dopo), chiesto, BINI)) == ("", ""), f"un altro cliente, il numero del preventivo no: {prima} → {dopo}", fatto)
ver((fatto := riscritta(LETTERA("Gentile Marco Rosi,"), LETTERA("Gentile Marco Rossi,"), "Si chiama Rossi, non Rosi", "Preventivo n. 12 - Marco Rosi", "MARCO ROSI")) == ("Preventivo n. 12 - Marco Rossi", "MARCO ROSSI"), "il nome corretto nella lettera si corregge anche in cima e in fondo", fatto)
PRATICA = "Studio Bini - Pratica 45"
for come, prima, dopo, chiesto, giusto in (("dopo i saluti", LETTERA("Gentile Marco Rosi,"), LETTERA("Gentile Marco Rosi,", ["Cordiali saluti,", "Carla Bini"]), "Adesso firma Carla, non Aldo", PRATICA), ("un altro cognome", LETTERA("Gentile Marco Rosi,"), LETTERA("Gentile Marco Rosi,", ["Cordiali saluti,", "Ugo Bruni"]), "Adesso firma Ugo Bruni", PRATICA),
                                           ("in fede", LETTERA("Gentile Marco Rosi,", ["In fede", "Aldo Bini", "Il Direttore Tecnico"]), LETTERA("Gentile Marco Rosi,", ["In fede", "Ugo Bruni", "Il Direttore Tecnico"]), "Adesso firma Ugo Bruni", PRATICA), ("senza saluti", LETTERA("Gentile Marco Rosi,", ["Aldo Bini"]), LETTERA("Gentile Marco Rosi,", ["Ugo Bruni"]), "Firma Ugo Bruni", PRATICA),
                                           ("cambia anche il cliente", LETTERA("Gentile Marco Rosi,"), LETTERA("Gentile Ines Conti,", ["Cordiali saluti,", "Carla Bini"]), "Riscrivila per Ines Conti, e firma Carla", ""), ("la stessa firma, e un altro cliente", LETTERA("Gentile Marco Rosi,"), LETTERA("Gentile Ines Conti,"), "Riscrivila per Ines Conti", ""),
                                           ("il cliente sta sotto ai saluti", [*CORPO, "Cordiali saluti", "Destinatario: Marco Rosi"], [*CORPO, "Cordiali saluti", "Destinatario: Ines Conti"], "Riscrivila per Ines Conti", "")):
    ver((fatto := riscritta(prima, dopo, chiesto, PRATICA)) == (giusto, ""), f"chi firma: {come}", fatto)
for come, dopo, chiesto, giusto in (("un refuso", LETTERA("Gentile Marco Rossi,"), "Correggi il cognome, è Rossi e non Rosi, e salvala come lettera rossi.docx", BINI), ("la firma", LETTERA("Gentile Marco Rosi,", ["Cordiali saluti,", "Carla Bini"]), "Aggiorna la lettera: adesso firma Carla Bini. Salvala come lettera carla.docx", BINI),
                                    ("un altro cliente", LETTERA("Gentile Ines Conti,"), "Scrivimene una nuova per Ines Conti", "")):
    ver((fatto := riscritta(LETTERA("Gentile Marco Rosi,"), dopo, chiesto, BINI, lo_stesso=False)) == (giusto, ""), f"in un altro file: {come}", fatto)
pulita()
(DOC / "lettera.docx").write_bytes(doc(LETTERA("Gentile Marco Rosi,"), BINI))
jack("In lettera.docx, nei Documenti, il cliente si chiama Rossi, non Rosi: correggila.", [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/lettera.docx"]})],
     [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/lettera.docx"], "testo": "\n".join(LETTERA("Gentile Marco Rossi,")), "sostituisci": True})], *["Fatto."] * 4)
d = docx.Document(io.BytesIO((DOC / "lettera.docx").read_bytes()))
ver(d.paragraphs[0].text == "Gentile Marco Rossi," and d.sections[0].header.paragraphs[0].text == BINI, "tutto il giro: il nome è giusto e l'intestazione c'è ancora", (d.paragraphs[0].text, d.sections[0].header.paragraphs[0].text))

# ---------------------------------------------------------------- una tabella di turni rifatta non ferma Jack


def quanto(vecchie, nuove):
    inizio = time.process_time()
    return D.somiglia(vecchie, nuove), time.process_time() - inizio


TESTA = ["Giorno | Mattina | Pomeriggio | Notte"]
TURNI = lambda n, *chi: [*TESTA, *(f"{i} marzo | " + " | ".join(chi) for i in range(n))]  # noqa: E731
for n in (31, 120, 180, 300, 390, 1000):
    si, tempo = quanto(TURNI(n, "Ada Po", "Ivo Neri", "Lea Sarti"), TURNI(n, "Ivo Neri", "Lea Sarti", "Ada Po"))
    ver(tempo < 1 and (si or n > 400), f"{n} righe di turni ruotati: svelto, ed è lo stesso documento", (si, tempo))
si, tempo = quanto(TURNI(1000, "Ada Po", "Ivo Neri"), TURNI(1000, "Ada Po", "Ivo Neri")[:-3])
ver(si and tempo < 1, "mille righe, tre in meno", (si, tempo))
random.seed(7)
PAROLE = "il la di che e per con non del socio soci assemblea consiglio presidente articolo statuto quota anno giorni voto delibera bilancio verbale sede scopo".split()
RIGA = lambda: " ".join(random.choices(PAROLE, k=14))  # noqa: E731
si, tempo = quanto([RIGA() for _ in range(390)], [RIGA() for _ in range(390)])
ver(not si and tempo < 1, "uno statuto tutto diverso, con le stesse parole: svelto, ed è un altro documento", (si, tempo))


def come_prima(a, b):
    """La misura di prima, parola per parola."""
    a, b = ([D._piatta(r).lower() for r in rr] for rr in (a, b))
    return sum(len(x) for x in a if x in set(b)) * 2 >= sum(map(len, a)) or difflib.SequenceMatcher(None, " ".join(a).split(), " ".join(b).split(), False).ratio() > 0.72


diversi, si_e_no = [], set()
for giro in range(150):
    a = [RIGA() for _ in range(random.randint(3, 30))] if giro % 2 else TURNI(random.randint(3, 30), *random.sample(("Ada Po", "Ivo Neri", "Lea Sarti", "Ugo Bini"), 3))
    b = [" ".join(random.choice(PAROLE) if random.random() < giro / 260 else p for p in r.split()) for r in a]
    si_e_no.add(D.somiglia(a, b))
    if D.somiglia(a, b) != come_prima(a, b):
        diversi.append((a, b))
ver(not diversi and si_e_no == {True, False}, "sui documenti piccoli dice quello che diceva prima", (len(diversi), si_e_no))
fine()
