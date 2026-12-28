"""«Gli schemi in Schemi, ma le cose da neonato in Neonato, che siano schemi o foto non importa»: diciassette file di tre generi erano finiti tutti in «Schemi», e la lista che doveva restare li' spostata anche lei.
Adesso di ogni file si chiede a un'AI in che cartella va, due volte, e gli spostamenti li prepara l'app (app/in_quale_cartella.py, 26/12/2026)."""
from casa_finta import DOC, R, SC, fine, jack, leggi, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

import json
import re

from app import in_ordine as O
from app import in_quale_cartella as Q

LANA = ("Da tre anni butto tutto nella cartella Lana che ho sul desktop. Vorrei che gli schemi, cioè i PDF, andassero in una cartella Schemi, le foto in una cartella Foto e gli appunti in una cartella Appunti. Le cose da neonato però "
        "le voglio per conto loro: mettile tutte in una cartella Neonato, che siano schemi, foto o appunti non importa. Quelli da rifare vanno in Da rifare, anche se sono da neonato. "
        "La lista dei gomitoli lasciala dov'è, e la cartella Mercatino non toccarla. Le cartelle nuove falle dentro Lana, e quello che non ti ho nominato lascialo lì.")
DOVE = {"borsa schema.pdf": "Schemi", "presina schema.pdf": "Schemi", "borsa foto.jpg": "Foto", "presina foto.png": "Foto", "borsa appunti.txt": "Appunti", "scarpine schema.pdf": "Neonato", "scarpine foto.jpg": "Neonato",
        "bavaglino appunti.txt": "Neonato", "borsa appunti da rifare.txt": "Da rifare", "scarpine schema da rifare.pdf": "Da rifare", "lista gomitoli.txt": "RESTA", "punto ventaglio.mp4": "RESTA"}
DOMANDE = []
# le stesse cose, dette con le parole che ci sono nei nomi: qui le regole che passano davanti le tiene l'app, e l'AI non le mescola (26/12/2026: metteva le scarpine con le foto)
CIOE = LANA.replace("neonato però le voglio", "neonato però, cioè le scarpine e i bavaglini, le voglio").replace("Quelli da rifare vanno", "Quelli che finiscono con «da rifare» vanno")
assert CIOE != LANA and "cioè le scarpine" in CIOE and "«da rifare»" in CIOE


def risponde(dove, storto=None):
    """Un'AI che sa rispondere solo a quella domanda. storto: {giro: {file: cartella}} quello che sbaglia la prima, la seconda, la terza volta."""
    DOMANDE.clear()

    async def riga(messaggi, *_a, **_k):
        if "in che cartella va" not in messaggi[0]["content"]:
            return ""
        DOMANDE.append(messaggi[1]["content"])
        giro = len(DOMANDE)
        righe = re.findall(r"(?m)^(\d+)\. (.+?\.\w{3,4})(?: \(|$| — )", messaggi[1]["content"].split("I FILE (")[1])
        return "\n".join(f"{n} = {(storto or {}).get(giro, {}).get(f, dove(f) if callable(dove) else dove.get(f, '?'))}" for n, f in righe)
    R._una_riga = riga


def lana():
    pulita()
    d = SC / "Lana"
    (d / "Mercatino").mkdir(parents=True)
    (d / "Mercatino" / "prezzi.txt").write_text("prezzi", encoding="utf-8")
    for n in DOVE:
        (d / n).write_text("x", encoding="utf-8")
    return d


def com_e(d):
    return {f.name: (f.parent.name if f.parent != d else "RESTA") for f in d.rglob("*") if f.is_file()}


GIUSTO = {**DOVE, "prezzi.txt": "Mercatino"}

# ---- vuole davvero dividere? E quali cartelle nomina
for si in (LANA, "fai tre cartelle, Prima, Durante e Dopo, e dividi le foto del cantiere", "una cartella per ognuna di queste quattro cose: farmacia, veterinario, scuola e palestra. Le ricevute sono in Scansioni",
           "dividile in antipasti, primi e dolci: sono le ricette scansionate della nonna", "Immagini in Foto varie, pdf in Carte, programmi in Installazioni", "mettimi le foto del telefono per anno"):
    ver(Q.vuole(si), "vuole dividere: " + si[:60])
for no in ("Dividi il PDF del manuale in tre parti", "Sposta fattura.pdf nella cartella Pagate", "Nella cartella Voli ci sono i biglietti e in Alloggi le conferme: fammi un programma", "Rinomina «Varie» in «Nonna» e «Varie 2» in «Lettere»",
           "Quante cartelle ho sul desktop?", "si può dividere la multa in tre rate?", "Ho messo le foto in Mare e in Montagna, dove sono quelle del lago?", "", None, 7):
    ver(not Q.vuole(no), "non lo vuole: " + str(no)[:60], Q.nomi(no))

# ---- sette attestati e un calendario: l'AI li divide bene, ma una volta scrive «Attestati/Marco Bruni» e l'app li credeva due posti diversi (AI vera, 26/12/2026)
OPERAI = "Dentro Attestati fammi una cartella per ogni persona, con nome e cognome, e spostaci dentro i suoi."
CARTE = {"attestato (2).pdf": "Partecipante: Bruni Marco", "attestato.pdf": "Partecipante: Galli Denis", "calendario corsi 2027.pdf": "Calendario dei corsi 2027", "corso.pdf": "Si attesta che DENIS GALLI", "doc-4471.pdf": "Partecipante: Bruni Michela",
         "IMG_0098.pdf": "Si attesta che MICHELA BRUNI", "scan0021.pdf": "Si attesta che MARCO BRUNI", "scan0022.pdf": "Partecipante: Orsini Teresa"}
ELENCO_ = "PC1: Documenti/Attestati (C:\\Users\\x\\Documents\\Attestati): 0 cartelle, 8 file.\n" + "\n".join(f"- {f} — 870 byte, 26/12/2026 11:26" for f in CARTE)
UNA = dict(zip(CARTE, ("Bruni Marco", "Galli Denis", "calendario corsi 2027", "Denis Galli", "Bruni Michela", "Michela Bruni", "Marco Bruni", "Orsini Teresa")))
DUE = {f: "Attestati/" + c for f, c in UNA.items()}
GIUSTE = dict(zip(CARTE, ("Marco Bruni", "Denis Galli", Q.RESTA, "Denis Galli", "Michela Bruni", "Michela Bruni", "Marco Bruni", "Teresa Orsini")))
for nome, dette in (("senza la cartella davanti", UNA), ("«Attestati/…»", DUE), ("«Documenti/Attestati/…»", {f: "Documenti/" + c for f, c in DUE.items()})):
    c = Q.controllate(OPERAI, dette, ELENCO_, CARTE)
    ver(c == GIUSTE, f"ogni persona la sua, prima il nome, e il calendario resta: {nome}", c)
ver(Q.d_accordo(Q.controllate(OPERAI, UNA, ELENCO_, CARTE), Q.controllate(OPERAI, DUE, ELENCO_, CARTE))[1] == {}, "le due risposte sono d'accordo su tutto")
c = Q.controllate(OPERAI.replace("con nome e cognome", "con cognome e nome"), UNA, ELENCO_, CARTE)
ver(c["scan0021.pdf"] == c["attestato (2).pdf"] == "Bruni Marco" and c["corso.pdf"] == "Galli Denis", "«cognome e nome»: prima il cognome", c)
c = Q.controllate("Una cartella per ogni cliente, e mettici le sue fatture.", {"Rossi 2026.pdf": "Rossi 2026", "Ditta Verdi.pdf": "Ditta Verdi"}, "PC1: Documenti/Fatture (C:\\x): 0 cartelle, 2 file.\n- Rossi 2026.pdf — 1 KB, 01/01/2026\n- Ditta Verdi.pdf — 1 KB, 01/01/2026", {})
ver(c["Ditta Verdi.pdf"] == "Ditta Verdi", "il cliente che si chiama come il file ha la sua cartella", c)
ver(Q._da_li("Fatture", ELENCO_) == "Fatture" and Q._da_li("2026/Marzo", ELENCO_) == "2026/Marzo", "le altre cartelle restano come sono", Q._da_li("2026/Marzo", ELENCO_))
ver(Q._da_li("Attestati", ELENCO_) == Q._NON_SO, "il nome della cartella che si divide non e' «restano li'»: con un'AI vera l'ha scritto quattordici volte su ventuno, per file che andavano altrove (26/12/2026)", Q._da_li("Attestati", ELENCO_))

# ---- quando sta scritto dentro ai documenti, lo sa il codice: «Partecipante: Galli Denis», «Cliente: Edil Nord srl» (26/12/2026)
SENZA_CALENDARIO = {f: c for f, c in GIUSTE.items() if c != Q.RESTA}
c = Q.scritto_dentro(OPERAI, list(CARTE), CARTE, ELENCO_)
ver(c == SENZA_CALENDARIO, "ogni attestato alla sua persona, anche quelli con «si attesta che»; il calendario non si sa", c)
c = Q.scritto_dentro(OPERAI.replace("con nome e cognome", "con cognome e nome"), list(CARTE), CARTE, ELENCO_)
ver(c["corso.pdf"] == "Galli Denis" and c["scan0022.pdf"] == "Orsini Teresa", "«cognome e nome»: prima il cognome", c)
FATTURE = {"a.pdf": "Fattura n. 3\nCliente: Edil Nord srl - P.IVA 01234567890\nTotale: 120,00", "b.pdf": "Fattura n. 4\nCliente: Bar Sport, via Roma 3\nTotale: 80,00", "c.pdf": "Fattura n. 5\nCliente: EDIL NORD SRL\nTotale: 60,00"}
E3 = "PC1: Documenti/Fatture (C:\\x\\Fatture): 0 cartelle, 3 file.\n" + "\n".join(f"- {f} — 1 KB, 01/12/2026 10:00" for f in FATTURE)
for frase in ("Le fatture nella cartella Fatture: fai una cartella per ogni cliente e mettici le sue.", "per ogni cliente fammi una cartella con dentro le sue fatture", "dividile in cartelle per cliente", "una cartella a ciascun cliente"):
    c = Q.scritto_dentro(frase, list(FATTURE), FATTURE, E3)
    ver({k: v.lower() for k, v in c.items()} == {"a.pdf": "edil nord srl", "b.pdf": "bar sport", "c.pdf": "edil nord srl"} and len(set(c.values())) == 2, f"«{frase[:50]}»", c)
DUE_RIGHE = {f"{i}.pdf": f"SCHEDA\nCognome: {co}\nNome: {no}\nData di nascita: 3/4/1980" for i, (no, co) in enumerate((("Anna", "Verdolini"), ("Marco", "Bruni"), ("Anna", "Verdolini")))}
c = Q.scritto_dentro("una cartella per ogni paziente, col nome e cognome", list(DUE_RIGHE), DUE_RIGHE, E3)
ver(c == {"0.pdf": "Anna Verdolini", "1.pdf": "Marco Bruni", "2.pdf": "Anna Verdolini"}, "nome e cognome su due righe", c)
STRANI = {"1.pdf": "Partecipante: Galli Denis", "2.pdf": "Partecipante: Kovac Dragomir", "3.pdf": "Partecipante: sig.ra Orsini Teresa, nata a Latina", "4.pdf": "Partecipante: ROSSI MARIA GRAZIA"}
c = Q.scritto_dentro(OPERAI, list(STRANI), STRANI, E3)
ver(list(c.values()) == ["Denis Galli", "Dragomir Kovac", "Teresa Orsini", "Maria Grazia Rossi"], "un nome che non si conosce si gira come gli altri; via «sig.ra» e «nata a»", c)
for perche, frase, carte in (("solo il docente", OPERAI, {"1.pdf": "Docente: Carlo Neri\nSi attesta che Denis Galli", "2.pdf": "Docente: Anna Verdi\nSi attesta che Marco Bruni"}), ("una persona sola", OPERAI, {"1.pdf": "Partecipante: Galli Denis", "2.pdf": "Partecipante: Galli Denis"}),
                             ("non per ognuno", "metti gli attestati in Attestati e le foto in Foto", CARTE), ("per anno, e dentro c'è «Anno di nascita»", "una cartella per ogni anno", {"1.pdf": "Anno di nascita: 1980", "2.pdf": "Anno di nascita: 1990"}),
                             ("in pochi", OPERAI, {**{f"{i}.pdf": "Volantino del centro" for i in range(8)}, "x.pdf": "Partecipante: Galli Denis", "y.pdf": "Partecipante: Bruni Marco"}), ("due etichette buone", OPERAI, {"1.pdf": "Partecipante: Galli Denis\nIntestato a: Bruni Marco", "2.pdf": "Partecipante: Bruni Marco\nIntestato a: Galli Denis"}),
                             ("niente letto", OPERAI, {}), ("dentro non c'è niente", OPERAI, {"1.pdf": "", "2.pdf": None}), ("senza richiesta", None, CARTE)):
    c = Q.scritto_dentro(frase, list(carte), carte, E3)
    ver(c == {}, f"qui non si sa: {perche}", c)
c = Q.scritto_dentro(OPERAI, list(CARTE), CARTE, ELENCO_ + "\n- Bruni Marco/ (2 file)")
ver(c["scan0021.pdf"] == "Bruni Marco" and c["scan0022.pdf"] == "Teresa Orsini", "la cartella che c'è già si tiene, col nome che ha", c)
import time  # noqa: E402
for storto in ("Partecipante: " * 300, "Cliente:" + " " * 5000, "a: b\n" * 1000, "x" * 6000, "Sig. " * 1200):
    t = time.process_time()
    Q.scritto_dentro(OPERAI, ["1.pdf", "2.pdf"], {"1.pdf": storto, "2.pdf": storto + " "}, E3), Q.scritto_dentro(storto, ["1.pdf", "2.pdf"], {"1.pdf": "Partecipante: Galli Denis", "2.pdf": "Partecipante: Bruni Marco"}, E3)
    ver(time.process_time() - t < 1.5, f"testi storti: {storto[:14]!r}", time.process_time() - t)

# ---- la risposta, scritta in tanti modi, e quella che non vale
F = ["a schema.pdf", "b foto.jpg", "c.txt"]
for r, atteso in (("1 = Schemi\n2 = Foto\n3 = RESTA", ["Schemi", "Foto", "RESTA"]), ("1. a schema.pdf → «Schemi»\n2. b foto.jpg -> Foto\n3. c.txt = resta", ["Schemi", "Foto", "RESTA"]), ("**1** = cartella Schemi\n2: Foto\n3) ?", ["Schemi", "Foto", "?"]),
                  ("1 = Schemi\n1 = Foto\n9 = Foto", ["?"]), ("Ecco le cartelle.", []), ("", []), (None, [])):
    s = Q.scelte(r, F)
    ver(list(s.values()) == atteso, f"si legge: {str(r)[:40]!r}", s)
E = "PC1: Desktop/Lana (C:\\x\\Lana): 1 cartella, 3 file.\n- a schema.pdf — 875 byte, 26/12/2026 05:04\n- b foto.jpg — 2,1 MB, 11/05/2023 09:00\n- c.txt — 1 KB, 02/03/2024 10:00\n- Vecchie cose/ (3 file)\n"
ver(Q.fatti(E)["b foto.jpg"] == ("2,1 MB", "11/05/2023") and Q.cartelle_li(E) == ["Vecchie cose"], "peso e giorno di ogni file", Q.fatti(E))
ver(Q.controllate("gli schemi in Schemi", {"a schema.pdf": "schemi", "b foto.jpg": "Lana e fili", "c.txt": "vecchie cose"}, E) == {"a schema.pdf": "schemi", "b foto.jpg": "?", "c.txt": "Vecchie cose"}, "un nome che non viene da nessuna parte non vale")
ver(Q.controllate("una cartella per anno", {"b foto.jpg": "2023", "c.txt": "2021"}, E) == {"b foto.jpg": "2023", "c.txt": "?"}, "l'anno viene dal giorno del file")
ver(set(Q.controllate("una cartella per ogni operaio", {"a schema.pdf": "Marco Bruni", "b foto.jpg": "Bruni Marco", "c.txt": "Marco Bruni"}, E, {f: "MARCO BRUNI ha fatto il corso" for f in F}).values()) == {"Marco Bruni"}, "lo stesso nome scritto sempre uguale")

# ---- tutta la strada: l'elenco, la domanda, gli spostamenti
d = lana()
risponde(DOVE)
s = stato(LANA)
r = leggi(s, azione="elenca", cartella="Desktop/Lana")
ver("file per file" in r and len(DOMANDE) == 2 and "Mercatino" in DOMANDE[0] and "lista gomitoli.txt" in r.split("Restano dove sono")[1], "due domande, e le chiamate pronte", r[-900:])
for nome, a in list(s["da_fare_lei"]):
    usa(s, nome, **a)
ver(com_e(d) == GIUSTO, "ognuno al posto suo", {k: v for k, v in com_e(d).items() if GIUSTO.get(k) != v})
ver(O.manca(s, "Fatto: ho diviso tutto.") == "" and O.verita(s) == "", "e alla fine non manca niente", O.manca(s, "Fatto."))
r = leggi(s, azione="elenca", cartella="Desktop/Lana")
ver(len(DOMANDE) == 2, "la stessa cartella non si chiede due volte", len(DOMANDE))

# ---- una volta sbaglia: dove le due risposte non vanno d'accordo si chiede di nuovo, solo di quelli
d = lana()
risponde(DOVE, {1: {"scarpine schema.pdf": "Schemi", "lista gomitoli.txt": "Appunti"}})
s = stato(LANA)
r = leggi(s, azione="elenca", cartella="Desktop/Lana")
ver(len(DOMANDE) == 3 and "I FILE (2)" in DOMANDE[2] and "scegli fra: " in DOMANDE[2], "la terza domanda e' solo sui due in dubbio", DOMANDE[-1][-500:])
for nome, a in list(s["da_fare_lei"]):
    usa(s, nome, **a)
ver(com_e(d) == GIUSTO, "e finiscono al posto giusto", {k: v for k, v in com_e(d).items() if GIUSTO.get(k) != v})

# ---- tutte e due le volte «borsa appunti.txt» fra gli schemi, che sono i PDF (l'AI vera, 26/12/2026): fra le cartelle fatte per tipo di file decide il tipo
d = lana()
risponde(DOVE, {n: {"borsa appunti.txt": "Schemi", "presina foto.png": "Schemi"} for n in (1, 2, 3)})
s = stato(CIOE.replace("e gli appunti in", "e gli appunti, che sono i file di testo e quelli di Word, in"))
r = leggi(s, azione="elenca", cartella="Desktop/Lana")
chieste = "borsa appunti.txt" in DOMANDE[0] and "presina foto.png" in DOMANDE[0]
for nome, a in list(s["da_fare_lei"]):
    usa(s, nome, **a)
ver(chieste and len(DOMANDE) == 2 and com_e(d) == GIUSTO, "un .txt non e' uno schema, e nemmeno una foto", (len(DOMANDE), {k: v for k, v in com_e(d).items() if GIUSTO.get(k) != v}))
detto = "Metti i PDF in Carte, le foto in Foto, i fogli Excel in Conti e le cose di Orsini in Orsini."
for lette, regole, giuste in (({"a.xlsx": "Carte"}, {"a.xlsx": "Conti"}, {"a.xlsx": "Conti"}), ({"a.xlsx": "Orsini"}, {"a.xlsx": "Conti"}, {"a.xlsx": "Orsini"}), ({"a.xlsx": "RESTA"}, {"a.xlsx": "Conti"}, {"a.xlsx": "RESTA"}), ({"orsini.xlsx": "Foto"}, {"orsini.xlsx": "Orsini"}, {"orsini.xlsx": "Orsini"}), ({"orsini.jpg": "Foto"}, {"orsini.jpg": "Orsini"}, {"orsini.jpg": "Foto"}),
                                ({"foto gita.pdf": "Foto"}, {"foto gita.pdf": "Carte"}, {"foto gita.pdf": "Foto"}), ({"a.txt": "Carte"}, {}, {"a.txt": "Carte"}), ({"a.jpg": "Vacanze"}, {"a.jpg": "Foto"}, {"a.jpg": "Vacanze"}),
                                ({f"{n}.xlsx": "Carte" for n in range(6)}, {f"{n}.xlsx": "Conti" for n in range(6)}, {f"{n}.xlsx": "Carte" for n in range(6)})):   # tutti in Carte: non ha capito
    ver(Q._del_suo_tipo(detto, lette, regole) == giuste, f"il tipo e la lettura: {str(lette)[:80]}", Q._del_suo_tipo(detto, lette, regole))

# ---- sbaglia sempre in modo diverso: quello resta li', e si dice
d = lana()
risponde(DOVE, {1: {"punto ventaglio.mp4": "Foto"}, 2: {"punto ventaglio.mp4": "RESTA"}, 3: {"punto ventaglio.mp4": "?"}})
s = stato(LANA)
r = leggi(s, azione="elenca", cartella="Desktop/Lana")
ver("non si capisce dove vanno: «punto ventaglio.mp4»" in r and not any("ventaglio" in json.dumps(a) for _n, a in s["da_fare_lei"]), "quello che non si capisce non si sposta", r[-500:])

# ---- tutto nella stessa cartella: non ha capito, e non si propone niente
d = lana()
risponde(lambda f: "Schemi")
s = stato(LANA)
r = leggi(s, azione="elenca", cartella="Desktop/Lana")
ver("DIVISI" not in r and not s.get("da_fare_lei"), "tutti in «Schemi» non vale", r[-300:])
for muta in ("", "Mi dispiace, non posso aiutarti.", "1 = Astronavi\n2 = Astronavi"):
    d = lana()

    async def zitta(*_a, muta=muta, **_k):
        return muta
    R._una_riga = zitta
    r = leggi(stato(LANA), azione="elenca", cartella="Desktop/Lana")
    ver("DIVISI" not in r and "lista gomitoli.txt" in r, f"se non risponde bene l'elenco resta quello: {muta[:20]!r}", r[-200:])


async def rotta(*_a, **_k):
    raise RuntimeError("giu'")
R._una_riga = rotta
ver("lista gomitoli.txt" in leggi(stato(LANA), azione="elenca", cartella="Desktop/Lana"), "e se cade, pure")

# ---- l'AI parte da sola senza guardare, e mette tutto insieme
d = lana()
risponde(DOVE)
r = usa(s := stato(LANA), azione="sposta", cartella="Desktop/Lana", file=["*.pdf", "*.txt"], **{"in": "Desktop/Lana/Schemi"})
ver(r.startswith("NON SPOSTATO") and "va in «Neonato»" in r and com_e(d) == {**dict.fromkeys(DOVE, "RESTA"), "prezzi.txt": "Mercatino"}, "si ferma prima, con le chiamate giuste", r[:700])

# ---- i nomi non dicono niente: si guarda dentro
CORSI = ("Nei Documenti c'è la cartella Attestati, con i corsi dei miei operai. I file hanno nomi che non dicono niente, bisogna aprirli. Dentro Attestati fammi una cartella per ogni persona, con nome e cognome, e spostaci dentro i suoi.")
GENTE = {"scan0021.txt": "Marco Bruni", "attestato (2).txt": "Marco Bruni", "doc-4471.txt": "Michela Bruni", "IMG_0098.txt": "Michela Bruni", "corso.txt": "Denis Galli", "calendario corsi.txt": "RESTA"}


def attestati(partecipante):
    pulita()
    d = DOC / "Attestati"
    d.mkdir(parents=True)
    for i, (n, chi) in enumerate(GENTE.items()):
        (d / n).write_text("Calendario dei corsi 2027" if chi == "RESTA" else f"Si attesta che {chi.upper()} ha frequentato il corso {i}" if i % 2 else f"{partecipante}{' '.join(chi.split()[::-1])}\nCorso {i}", encoding="utf-8")
    return d


async def zitta(*_a, **_k):
    return ""
for come, partecipante in (("dentro non c'e' scritto di chi e'", "Rilasciato il 3 maggio. "), ("c'e' «Partecipante:»", "Partecipante: "), ("c'e' «Partecipante:», e l'AI non risponde", "Partecipante: ")):
    d = attestati(partecipante)
    risponde(GENTE, {1: {"attestato (2).txt": "Bruni Marco"}})
    if "non risponde" in come:
        R._una_riga = zitta
    s = stato(CORSI)
    r = leggi(s, azione="elenca", cartella="Documenti/Attestati")
    if partecipante.startswith("Rilasciato"):
        ver("MARCO BRUNI" in DOMANDE[0], "nella domanda c'e' quello che sta scritto dentro", DOMANDE[0][-700:])
    elif "non risponde" not in come:
        ver("Calendario dei corsi" in DOMANDE[0] and "BRUNI" not in DOMANDE[0], "si chiede solo di quello che non dice di chi e'", DOMANDE[0][-700:])
    for nome, a in list(s["da_fare_lei"]):
        usa(s, nome, **a)
    ver(com_e(d) == GENTE, f"una cartella per persona, col nome scritto sempre uguale: {come}", com_e(d))

# ---- «attestati», e uno si chiama «corso»: letto, si sa che cos'e', e non si ferma piu' niente (AI vera, 26/12/2026)
for letti in (True, False):
    pulita()
    d = DOC / "Corsi"
    d.mkdir(parents=True)
    for n in ("attestato.txt", "attestato (2).txt", "corso.txt", "altro.txt"):
        (d / n).write_text("Partecipante: Galli Denis", encoding="utf-8")
    s = stato("Gli attestati di Denis Galli che sono in Documenti/Corsi spostali in Documenti/Corsi/Denis Galli.")
    if letti:
        s["documenti_letti"] = {f"Documenti/Corsi/{n}": "Partecipante: Galli Denis" for n in ("attestato.txt", "attestato (2).txt", "corso.txt")}
    r = usa(s, azione="sposta", cartella="Documenti/Corsi", file=["attestato.txt", "attestato (2).txt", "corso.txt"], **{"in": "Documenti/Corsi/Denis Galli"})
    ver(("non sembra dello stesso tipo" in r) != letti and ((d / "Denis Galli" / "corso.txt").exists() == letti), "gia' letti: vanno" if letti else "mai aperti: prima si fa notare", r[:300])

# ---- il nome della cartella, e niente altro
for detto, attese in (("Metti le foto in Foto che sta sul desktop e i pdf in Carte", ["Foto", "Carte"]), ("le ricevute mettile in una cartella Per il commercialista e il resto in Altro", ["Per il commercialista", "Altro"])):
    ver(Q.nomi(detto) == attese, f"i nomi delle cartelle: «{detto[:60]}»", Q.nomi(detto))

# ---- «cioè le scarpine… che siano schemi o foto non importa», «da rifare, anche se sono da neonato»: lo dicono le parole
ver({f: c for f, c in DOVE.items() if c in ("Neonato", "Da rifare")} == O.davanti(CIOE, list(DOVE)) and O.capite(CIOE) and not O.capite(LANA), "le regole che passano davanti", O.davanti(CIOE, list(DOVE)))
r = O.dividi(CIOE, list(DOVE))
ver({f: c for c, ff in r["piano"].items() for f in ff} == {f: c for f, c in DOVE.items() if c != "RESTA"} and not r["dubbi"], "e ogni file va al suo posto senza chiedere niente a nessuno", r)
CULLA = "Metti le foto in Foto e i pdf in Schemi. Le cose da neonato, cioè le scarpine e la copertina per la culla, mettile in Neonato, che siano foto o schemi non importa."
ver(O.davanti(CULLA, ["copertina per la culla.jpg", "copertina per quaderno.jpg", "scarpine.pdf"]) == {"copertina per la culla.jpg": "Neonato", "scarpine.pdf": "Neonato"}, "«la copertina per la culla» non e' quella per il quaderno", O.davanti(CULLA, ["copertina per la culla.jpg", "copertina per quaderno.jpg", "scarpine.pdf"]))
detto = "Metti le foto in Foto. Quelli che cominciano con «2027» mettili in Anno nuovo anche se sono foto."   # prima il nome si leggeva a meta', «Anno», e l'app non sceglieva
ver(O.davanti(detto, ["2027 foto.jpg", "vecchi.pdf", "foto 2027.jpg"]) == {"2027 foto.jpg": "Anno nuovo"}, "«Anno nuovo», intero: li' ci va la foto che comincia con 2027", O.davanti(detto, ["2027 foto.jpg", "foto 2027.jpg"]))
for detto in ("Le foto in Foto e i pdf in Carte, anche se sono vecchi.", "Metti in ordine la cartella Lana, che siano foto o no non importa"):
    ver(not O.davanti(detto, ["2027 foto.jpg", "vecchi.pdf", "foto.jpg"]), f"qui niente passa davanti: «{detto[-50:]}»", O.davanti(detto, ["2027 foto.jpg", "vecchi.pdf", "foto.jpg"]))

# ---- «Bruni Michela» e «Michela Bruni» sono la stessa cartella, e l'ultimo rimasto fuori lo sposta l'app (26/12/2026)
PIANO = {"in_ordine": {"con_regole": True, "va_in": {"a.txt": "Michela Bruni", "b.txt": "Marco Bruni", "c.txt": "Foto"}}}
for azione, arrivo, vera in (("crea_cartella", "Documenti/Corsi/Bruni Michela", "Documenti/Corsi/Michela Bruni"), ("sposta", "Documenti/Corsi/BRUNI MARCO/", "Documenti/Corsi/Marco Bruni"), ("sposta", "Bruni  Marco", "Marco Bruni"),
                             ("sposta", "Documenti/Corsi/Michela Bruni", "Documenti/Corsi/Michela Bruni"), ("sposta", "Documenti/Corsi/Bruni", "Documenti/Corsi/Bruni"), ("sposta", "Documenti/Corsi/foto", "Documenti/Corsi/foto"),
                             ("rinomina", "Documenti/Corsi/Bruni Michela", "Documenti/Corsi/Bruni Michela"), ("sposta", "Documenti/Corsi/Orsini Teresa", "Documenti/Corsi/Orsini Teresa")):
    ver(O.la_stessa(PIANO, azione, {"in": arrivo})["in"] == vera, f"{azione} in «{arrivo}» e' «{vera}»", O.la_stessa(PIANO, azione, {"in": arrivo}))
for storto in ({}, {"in": None}, {"in": ["x"]}, {"in": 5}, {"in": "///"}):
    ver(O.la_stessa(PIANO, "sposta", storto) == storto and O.la_stessa({}, "sposta", storto) == storto, f"dati storti: {storto}")

pulita()
d = DOC / "Corsi"
d.mkdir(parents=True)
for n, chi in (("uno.txt", "Bruni Michela"), ("due.txt", "Michela Bruni"), ("tre.txt", "Marco Bruni")):
    (d / n).write_text(f"Attestato\nPartecipante: {chi}\nCorso: antincendio", encoding="utf-8")
risponde({})
r, volte = jack("Nei Documenti c'è la cartella Corsi con gli attestati: aprili e dentro Corsi fammi una cartella per ogni persona, con nome e cognome, e spostaci dentro i suoi.",
                           [("pc_file_leggi", {"azione": "elenca", "cartella": "Documenti/Corsi"})], [("pc_file_cambia", {"azione": "crea_cartella", "in": "Documenti/Corsi/Bruni Michela"})],
                           [("pc_file_cambia", {"azione": "sposta", "cartella": "Documenti/Corsi", "file": ["uno.txt"], "in": "Documenti/Corsi/Bruni Michela"})], "Fatto, ognuno ha la sua cartella.", "Fatto, ognuno ha la sua cartella.", "Fatto, ognuno ha la sua cartella.")
com_era = sorted(str(p.relative_to(d)).replace("\\", "/") for p in d.rglob("*"))
ver(com_era == ["Marco Bruni", "Marco Bruni/tre.txt", "Michela Bruni", "Michela Bruni/due.txt", "Michela Bruni/uno.txt"], "due cartelle e non tre, e anche quello che l'AI ha lasciato fuori e' al suo posto", (com_era, r["reply"]))
ver(not any("APRIRLO" in str(m.get("content")) for v in volte for m in v), "«aprili» era per guardarci dentro: sullo schermo non si apre niente")
for detto, si in (("fammi una cartella per ogni cliente e mettici le sue fatture", True), ("una cartella per dipendente, e dentro le buste paga", True), ("per ogni fornitore crea una cartella con i suoi ordini", True),
                  ("dividi le foto in una cartella per ogni anno", False), ("una cartella per mese", False), ("una cartella per tipo di file", False), ("mettili nella cartella Clienti", False), ("", False), (None, False)):
    ver(Q.uno_per_uno(detto) is si, f"{'si guarda dentro' if si else 'si vede da fuori'}: «{detto}»")

# ---- sul Desktop c'e' solo quella cartella: il PC fa vedere subito che cosa c'e' dentro, e i file stanno li', non sul Desktop (26/12/2026: ventuno file divisi a caso, perche' le chiamate pronte partivano dal posto sbagliato)
pulita()
d = SC / "Scuola"
(d / "Gita").mkdir(parents=True)
for n in ("chimica appunti.docx", "chimica vecchio.docx", "latino versione.txt", "latino vecchio compito.pdf", "relazione finale.docx", "storia schema.png", "Gita/programma.pdf"):
    (d / n).write_text("x", encoding="utf-8")
SUE = {"chimica appunti.docx": "Chimica", "chimica vecchio.docx": "Vecchi", "latino versione.txt": "Latino", "latino vecchio compito.pdf": "Vecchi", "storia schema.png": "Gia' dati", "relazione finale.docx": "RESTA"}
risponde(SUE)
s = stato("ho la cartella Scuola sul desktop che e' un macello. mi fai una cartella per ogni materia che devo ancora dare, cioe' chimica e latino, coi suoi file dentro? storia l'ho gia' data, mettila in una cartella Gia' dati. "
          "se pero' nel nome c'e' scritto vecchio il file va in una cartella Vecchi, di qualunque materia sia. la relazione lasciala li' fuori e la cartella Gita non la toccare. le cartelle nuove falle dentro Scuola")
r = leggi(s, azione="elenca", cartella="Desktop")
ver("Dentro c'e': Desktop/Scuola" in r and '"cartella": "Desktop/Scuola"' in r and '"in": "Desktop/Scuola/Vecchi"' in r and '"cartella": "Desktop",' not in r, "la cartella da dividere e' quella che c'e' dentro, non il Desktop", r[-1500:])
ver((s.get("in_ordine") or {}).get("cartella") == "Desktop/Scuola" and s["in_ordine"]["va_in"].get("latino vecchio compito.pdf") == "Vecchi", "e il conto si tiene su quella", s.get("in_ordine"))

# ---- le regole facili restano senza domande
pulita()
d = SC / "Varie"
d.mkdir(parents=True)
for n in ("mare.jpg", "monte.png", "conto.pdf", "bolletta.pdf"):
    (d / n).write_text("x", encoding="utf-8")
risponde({})
s = stato("Nella cartella Varie sul desktop metti le foto in Foto e i PDF in Carte.")
r = leggi(s, azione="elenca", cartella="Desktop/Varie")
ver(not DOMANDE and "DIVISI DALL'APP con le regole" in r, "«le foto in Foto e i PDF in Carte» non ha bisogno di nessuno", (len(DOMANDE), r[-300:]))
# ---- il nome di chi l'ha scritto sta nella prima riga (27/12/2026, con un'AI vera: «La Credenza di Ada» rimasta fuori)
NEG = "Vorrei lì dentro una cartella per ogni negozio, coi suoi resoconti."
CIMA = {"a.pdf": "CASA VERDOLINI - Oggetti per la casa\nResoconto", "b.jpg": "GALLERIA PONENTE\nVendite", "c.xlsx": "[Foglio: Foglio1]\nLa Bottega di Ada\nArticolo | Venduti", "d.docx": "Resoconto di dicembre\nCasa Verdolini", "e.pdf": "Casa Verdolini, dicembre",
        "f.docx": "Cara Livia,\necco i conti"}
v = Q.dalla_testa(NEG, ["c.xlsx", "d.docx", "e.pdf", "f.docx"], {"a.pdf": "Casa Verdolini", "b.jpg": "Galleria Ponente"}, CIMA)
ver(v == {"c.xlsx": "La Bottega di Ada", "e.pdf": "Casa Verdolini"}, "la prima riga dice di chi e'; un titolo e un saluto no", v)
ver(Q.dalla_testa(NEG, ["c.xlsx"], {"a.pdf": "Casa Verdolini"}, CIMA) == {}, "un nome solo trovato cosi' non basta")
ver(Q.dalla_testa("Le foto in Foto, i PDF in Carte", ["c.xlsx"], {"a.pdf": "Casa Verdolini", "b.jpg": "Galleria Ponente"}, CIMA) == {}, "senza «una cartella per ogni» non vale")
# ---- le gemelle: stessa intestazione e stesso nome a parte il mese (27/12/2026)
MENSA = "COMUNE DI VERDOLINI - Mensa scolastica\nRicevuta"
T = {"mensa febbraio.pdf": MENSA, "mensa ottobre.pdf": MENSA + " di ottobre", "farmacia marzo.pdf": "Farmacia Verdolini\nScontrino", "farmacia maggio.pdf": "Farmacia Verdolini\nScontrino", "farmacia luglio.pdf": "Farmacia Verdolini\nx",
     "tari.pdf": MENSA, "nota 2.pdf": "Fattura\nx", "nota 1.pdf": "Fattura\ny"}
v = Q.gemelli(["mensa ottobre.pdf", "farmacia luglio.pdf", "tari.pdf", "nota 2.pdf"], {"mensa febbraio.pdf": "Ragazzi", "farmacia marzo.pdf": "Salute", "farmacia maggio.pdf": "Tommaso", "nota 1.pdf": "Casa"}, T)
ver(v == {"mensa ottobre.pdf": "Ragazzi"}, "va dove sta la sua gemella; dove le gemelle sono divise, o il nome e' un altro, non si sa", v)
fine()
