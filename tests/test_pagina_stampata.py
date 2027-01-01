"""«Un PDF solo con le pagine da 6 a 9»: quelle col numero stampato sul foglio, che nel file sono altre (app/pagina_stampata.py, 1/1/2027)."""
import asyncio
import pathlib
import re
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from casa_finta import DOWN, SC, fine, jack, leggi, pulita, stato, ver  # noqa: I001 - per prima: vuota le chiavi

from app import fine_lavoro, pagina_stampata as K


def pdf(p, pagine):
    """Un PDF vero, scritto a mano: una riga sotto l'altra."""
    pezzi, n = [], len(pagine)
    pezzi.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    pezzi.append(f"<< /Type /Pages /Count {n} /Kids [{' '.join(f'{4 + i * 2} 0 R' for i in range(n))}] >>".encode())
    pezzi.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    for i, testo in enumerate(pagine):
        righe = "".join(f"({r.replace(chr(92), '').replace('(', '').replace(')', '')}) Tj 0 -14 Td " for r in testo.split("\n"))
        dentro = f"BT /F1 11 Tf 50 800 Td {righe}ET".encode("cp1252", "replace")
        pezzi.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents {5 + i * 2} 0 R >>".encode())
        pezzi.append(b"<< /Length " + str(len(dentro)).encode() + b" >>\nstream\n" + dentro + b"\nendstream")
    uscita, posti = b"%PDF-1.4\n", []
    for i, x in enumerate(pezzi, 1):
        posti.append(len(uscita))
        uscita += f"{i} 0 obj\n".encode() + x + b"\nendobj\n"
    inizio = len(uscita)
    uscita += f"xref\n0 {len(pezzi) + 1}\n0000000000 65535 f \n".encode() + b"".join(f"{q:010d} 00000 n \n".encode() for q in posti) + f"trailer << /Size {len(pezzi) + 1} /Root 1 0 R >>\nstartxref\n{inizio}\n%%EOF".encode()
    p.write_bytes(uscita)


TITOLI = ["Gli attrezzi", "La terra", "Il concime", "Le talee: quando si fanno", "Le talee: come si fanno", "L'acqua d'estate", "L'acqua d'inverno", "Il vaso giusto", "Le foglie gialle", "Gli afidi", "La cocciniglia", "Il rinvaso", "La potatura", "Le rose", "I bulbi", "Il prato",
          "Domande di ripasso", "Glossario", "", "Appunti"]
PAROLE = ["zappa rastrello forbici annaffiatoio", "sabbia argilla torba drenaggio", "stallatico cornunghia lupini granuli", "primavera mattino germoglio ramoscello", "taglio obliquo ormone radicante", "sottovaso tramonto siccita pacciamatura", "gelo ristagno cantina tessuto", "terracotta plastica fori cocci",
          "clorosi ferro eccesso ristagni", "sapone marsiglia coccinella miele", "cotone alcool cera scudetti", "radici setaccio pane contenitore", "cesoie mastice gemma inclinato", "spine rampicante sfiorite boccioli", "tulipani narcisi profondita autunno", "semina rasatura muschio rullo", "quesiti prova risposte esercitazione",
          "vocabolario talea marza definizioni", "torba rinvaso spiegazioni vocaboli", "righe puntini spazio"]
COPERTINA, PREMESSA = "IL GIARDINO IN DODICI MESI\nDispensa del corso serale", ["Come si usa questa dispensa\nOgni pagina un argomento", "Prima di cominciare\nGuanti e stivali"]


def libro(come="{n}", testata="Il giardino in dodici mesi", romani=("ii", "iii", "iv"), senza=(), sopra=False) -> list[str]:
    indice = "Indice\n" + "\n".join(f"{t}  {'.' * (50 - len(t))}  {i}" for i, t in enumerate(TITOLI, 1) if t)
    fogli = [COPERTINA] + [f"{x}\n{r}" for x, r in zip([indice, *PREMESSA], romani)]
    for n, (t, p) in enumerate(zip(TITOLI, PAROLE), 1):
        numero = "" if n in senza else come.format(n=n, m=len(TITOLI))
        corpo = [x for x in (testata, t, f"Qui si parla di {p}.", "Una riga uguale in tutte le pagine del libro.") if x]
        fogli.append("\n".join([numero, *corpo] if sopra else [*corpo, numero]))
    return fogli


T = lambda fogli: "\n".join(f"[Pagina {i}]\n{x}" for i, x in enumerate(fogli, 1))  # noqa: E731
CHIESTO = "La dispensa è nei Download, dispensa giardino. Bisogna sapere da pagina 6 a pagina 9, da pagina 13 a pagina 15, e poi tutto il glossario. Mi fai un PDF solo con quelle pagine, sul desktop?"
NOME = "Download/dispensa giardino.pdf"

# ---- il numero stampato, comunque sia scritto
for come, fogli in (("da solo", libro()), ("fra le lineette", libro("- {n} -")), ("pag.", libro("pag. {n}")), ("Pagina 6 di 20", libro("Pagina {n} di {m}")), ("6 / 20", libro("{n} / {m}")), ("in cima", libro(sopra=True)), ("accanto al titolo che si ripete", libro("Corso serale di giardinaggio | {n}")),
                    ("davanti al titolo che si ripete", libro("{n}  Corso serale di giardinaggio")), ("senza il numero dove comincia un capitolo", libro(senza=(1, 4, 9, 13))), ("senza numeri romani", libro(romani=("", "", ""))), ("in inglese", libro("Page {n} of {m}")), ("due pagine in fondo senza", libro(senza=(19, 20)))):
    m = K.numeri(T(fogli))
    ver(m and m["scarto"] == 4 and m["prima"] == 5 and m["ultima"] == 24 and len(m["tratti"]) == 1, f"il numero stampato: {come}", m and {k: v for k, v in m.items() if k != "pagine"})
m = K.numeri(T(libro()))
ver(m["romane"] == {2: 2, 3: 3, 4: 4} and m["dove"] == "in fondo" and K.numeri(T(libro(sopra=True)))["dove"] == "in cima", "i numeri romani delle prime, e dove sta il numero", m["romane"])
articolo = K.numeri(T([f"Rivista di botanica\n{PAROLE[n % 20]}\n{145 + n}" for n in range(12)]))
ver(articolo and articolo["scarto"] == -144 and K._file_di(articolo, 150) == 6, "un articolo che comincia da pagina 145", articolo and articolo["scarto"])

# ---- dove non si capisce, o coincide: niente
righe = lambda f, n=12: [f"Titolo {PAROLE[i]}\n{f(i)}" for i in range(n)]  # noqa: E731
for come, fogli in (("nessun numero", righe(lambda i: "fine")), ("«Scheda 5» conta le schede", ["Copertina"] + righe(lambda i: f"Scheda {i + 1}")), ("totali in fondo", righe(lambda i: f"Totale {137 * i % 91 + 3}")), ("l'anno", righe(lambda i: "anno 2026")),
                    ("due pagine per foglio", ["Copertina"] + righe(lambda i: f"{2 * i + 2}")), ("due numeri diversi su ogni pagina", ["a", "b"] + [f"{i + 20}\nTitolo {PAROLE[i]}\nuna riga\naltra riga\n{i + 1}" for i in range(12)]), ("due pagine sole", ["Copertina", "1"]),
                    ("tante carte insieme", [f"Ricevuta\n{PAROLE[i]}\npagina {i % 2 + 1} di 2" for i in range(12)])):
    ver(not K._spostate(x := K.numeri(T(fogli))) and not (x and len(x["tratti"]) > 1), f"non si sa: {come}", x and (x["scarto"], x["tratti"]))
dritto = [f"Testo {PAROLE[i]}\n{i + 1}" for i in range(20)]
ver(K.numeri(T(dritto))["scarto"] == 0 and K.nota({}, CHIESTO, {NOME: T(dritto)}) == "", "stampato e file coincidono: niente da dire")
due_volte = ["Copertina"] + [f"Parte prima {PAROLE[i]}\n{i + 1}" for i in range(8)] + [f"Parte seconda {PAROLE[i]}\n{i + 1}" for i in range(9)]
st = {}
n = K.nota(st, "che cosa c'è a pagina 6?", {NOME: T(due_volte)})
ver("ripartono" in n and "1-8 = [Pagina 2]-[Pagina 9]" in n and "1-9 = [Pagina 10]-[Pagina 18]" in n, "la numerazione riparte: lo dice, e dove", n)
ver(K.numeri("") is None and K.numeri(None) is None and K.numeri("[Pagina 1]\na\n[Pagina 2]\nb") is None, "niente, o due pagine")

# ---- l'indice
voci = {v["titolo"]: (v["da"], v["a"]) for v in K.indice(m)}
ver(voci.get("Glossario") == (18, 19) and voci.get("Gli attrezzi") == (1, 1) and voci.get("Domande di ripasso") == (17, 17) and len(voci) == 19, "l'indice: il glossario è di due pagine, finisce dove comincia il dopo", voci)
a_meta = libro()
a_meta[4 + 7] = a_meta[4 + 7].replace("Il vaso giusto", "Ancora sull'acqua\nnei mesi freddi\nfino a marzo\ne oltre\nIl vaso giusto")
ver({v["titolo"]: v["a"] for v in K.indice(K.numeri(T(a_meta)))}["L'acqua d'inverno"] == 8, "il titolo dopo comincia a metà pagina: quella pagina è ancora sua")
ver(K.indice(K.numeri(T([x.replace("Indice", "Cose") for x in libro()]))) == [], "un elenco di numeri che non è un indice")
del_file = libro()
del_file[1] = "Indice\n" + "\n".join(f"{t} ..... {i + 4}" for i, t in enumerate(TITOLI[:16], 1)) + "\nii"
ver(K.indice(K.numeri(T(del_file))) == [], "un indice fatto coi numeri del file: non si usa")
for t, attese in (("tutto il glossario", ["Glossario"]), ("il capitolo sulle talee", TITOLI[3:5]), ("il capitolo sull'acqua d'inverno", ["L'acqua d'inverno"]), ("la parte dedicata alle rose", ["Le rose"]), ("il capitolo «Il rinvaso»", ["Il rinvaso"]), ("tutto senza il glossario", []), ("la dispensa del giardino", []),
                  ("fammi un riassunto delle talee", []), ("il capitolo sulla potatura e quello sui bulbi", ["La potatura", "I bulbi"]), ("il capitolo sui cavoli", [])):
    ver([v["titolo"] for v in K._capitoli(t, K.indice(m))] == attese, f"capitoli: {t}", [v["titolo"] for v in K._capitoli(t, K.indice(m))])

# ---- che pagine ha detto, e di quali numeri parla
for t, pagine, suo in (("da pagina 6 a pagina 9, da pagina 14 a pagina 17", [(6, 9), (14, 17)], False), ("solo le pagine da 6 a 9 da 14 a 17 e tutto il glossario", [(6, 9), (14, 17)], False), ("dalla pagina sei alla nove e dalla quattordici alla diciassette", [(6, 9), (14, 17)], False),
                       ("pag. 6, 7 e 9", [(6, 6), (7, 7), (9, 9)], False), ("pagine 6-9; 14-17", [(6, 9), (14, 17)], False), ("da pagina 20 alla fine", [(20, 0)], False), ("pages 6 to 9", [(6, 9)], False), ("fra pagina 10 e pagina 12", [(10, 12)], False),
                       ("pagina 6 in 2 copie", [(6, 6)], False), ("pagina 6 e 2 copie", [(6, 6)], False), ("un riassunto di 5 pagine", [], False), ("due foto per pagina 3 volte", [], False), ("le prime 3 pagine", [], False), ("la pagina 6 del PDF", [(6, 6)], True), ("le pagine 6 e 7 contando la copertina", [(6, 6), (7, 7)], True),
                       ("le pagine 6 e 7 senza contare la copertina", [(6, 6), (7, 7)], False), ("la pagina 6, quella che il lettore chiama 10", [(6, 6)], True), ("le pagine 6-9 del PDF della dispensa", [(6, 9)], None), ("pagina 6, che nel pdf è la 10", [(6, 6)], None),
                       ("la pagina col numero 6 stampato in fondo", [], False), ("pagina 6 del PDF, il numero stampato in fondo", [(6, 6)], False)):
    ver(K._dette(t)[:2] == (pagine, suo), f"pagine: {t}", K._dette(t))

# ---- la nota sotto al documento
st = {}
n = K.nota(st, CHIESTO, {NOME: T(libro())})
ver("stampata 1 = [Pagina 5]" in n and "(6-9, 13-15) sono quelle stampate: nel file 10-13, 17-19" in n and "«Glossario», dall'indice: stampate 18-19, nel file 22-23" in n and '"10-13, 17-19, 22-23"' in n, "la nota: le pagine, il glossario e i numeri da mettere", n)
ver(not re.search(r"(?m)^\s*NON ", n), "la nota non comincia come un rifiuto")
n = K.nota({}, "Che cosa c'è scritto a pagina 14?", {NOME: T(libro())})
ver("nel file 18" in n and "Le rose" in n, "chi chiede solo una risposta", n)
n = K.nota({}, "Che cosa c'è scritto a pagina 14?", {NOME: T([x.replace("Una riga uguale", "Una riga lunga " * 60 + "uguale") for x in libro()])})
ver("A pagina stampata 14 c'e' scritto:" in n and "rampicante" in n, "un libro lungo: la pagina chiesta c'è per intero", n[-900:-600])
ver("romani" in K.nota({}, "a che pagina si parla degli afidi?", {NOME: T(libro())}), "«a che pagina»: serve il numero stampato")
for t in ("Fammi un riassunto", "Chi l'ha scritta?", ""):
    ver(K.nota({}, t, {NOME: T(libro())}) == "", f"non parla di pagine: {t}")
ver(K.nota({}, CHIESTO, {"Documenti/dispensa.docx": T(libro())}) == "", "non è un PDF")
ver("lasciale cosi'" in K.nota({}, "fammi un pdf con le pagine da 15 a 24", {NOME: T(libro())}), "«da 15 a 24»: stampate arrivano a 20, parla del file")

# ---- la chiamata
def gira(chiesto, pagine, fogli=None, letto=True, **a):
    st = {}
    if letto:
        K.nota(st, chiesto, {NOME: T(fogli or libro())})

    async def chiedi(x):
        return {"ok": True, "dati": "eA==", "dove": NOME, "nome": "dispensa giardino.pdf"}

    async def parole(_d):
        return T(fogli or libro()), ""
    a, detto, no = asyncio.run(K.sistema(st, {"azione": "dividi", "file": [NOME], "pagine": pagine, **a}, chiesto, chiedi, parole))
    return a.get("pagine"), a.get("nomi"), detto, no


for come, chiesto, prima, dopo in (("i numeri stampati", CHIESTO, "6-9, 13-15, 18-19", "10-13, 17-19, 22-23"), ("solo quelli che ha detto lui, il glossario già girato", CHIESTO, "6-9, 13-15, 22-23", "10-13, 17-19, 22-23"), ("già girati tutti", CHIESTO, "10-13, 17-19, 22-23", "10-13, 17-19, 22-23"),
                                   ("due file", "fammi un pdf con le pagine 6-9 e un altro con le pagine 13-15", "6-9; 13-15", "10-13; 17-19"), ("una chiamata per volta, già girata", CHIESTO, "17-19", "17-19"), ("una chiamata per volta, stampata", CHIESTO, "13-15", "17-19"), ("scritte a parole", CHIESTO, "da 6 a 9, da 13 a 15", "10-13, 17-19"),
                                   ("una sopra l'altra", "le pagine da 6 a 12", "6-12", "10-16"), ("una sopra l'altra, già girate", "le pagine da 6 a 12", "10-16", "10-16"), ("solo il glossario", "estrai dal pdf tutto il glossario", "18-19", "22-23"), ("solo il glossario, già girato", "estrai dal pdf tutto il glossario", "22-23", "22-23"),
                                   ("il capitolo", "un pdf col capitolo sulle talee", "4-5", "8-9"), ("la pagina del PDF", "estrai la pagina 6 del PDF", "6", "6"), ("del PDF, e il glossario dall'indice", "estrai le pagine 6-9 del PDF e tutto il glossario", "6-9, 18-19", "6-9, 22-23"), ("il lettore", "la pagina 6, quella che il lettore chiama 6", "6", "6"),
                                   ("oltre l'ultima stampata", "estrai le pagine da 15 a 24", "15-24", "15-24"), ("«8 di 24»", "estrai la pagina 8 di 24", "8", "8"), ("«8 di 20»", "estrai la pagina 8 di 20", "8", "12"), ("la copertina, e quelle stampate", "la copertina e le pagine da 6 a 9", "1, 6-9", "1, 10-13"), ("le prime del file, e una stampata", "le prime 3 pagine e la pagina 6", "1-3, 6", "1-3, 10"), ("la copertina, e quelle giuste", "la copertina e le pagine da 6 a 9", "1, 10-13", "1, 10-13"), 
                                   ("«ultima»", "estrai la pagina 6 e l'ultima", "6, ultima", "6, ultima"), ("una per file", "dividi in pagine singole", "", ""), ("da 18 alla fine", "estrai da pagina 18 alla fine", "18-20", "22-24"), ("non parla di pagine", "dividi il pdf a metà", "1-12; 13-24", "1-12; 13-24")):
    r = gira(chiesto, prima)
    ver(r[0] == dopo and not r[3] and ("li ho girati" in r[2]) == (prima != dopo) and ("girat" not in come or prima != dopo or "quelle chieste dall'utente" in r[2]), f"la chiamata: {come}", r)
    ver(gira(chiesto, prima, letto=False)[0] == dopo, f"… anche senza averlo letto prima: {come}")
ver(gira("estrai le pagine 6-9", "6-9")[1] == ["dispensa giardino - pagine 6-9"] and gira("estrai le pagine 6-9", "6-9", nomi="esame.pdf")[1] == "esame.pdf" and gira("estrai le pagine 6-9", "6-9", **{"in": "Desktop/esame.pdf"})[1] is None, "il nome del file coi numeri che ha detto lui, se non ne ha un altro")
ver(gira("togli le pagine 6 e 7", "6-7", togli=True)[:2] == ("10-11", ["dispensa giardino (senza pagine 6-7)"]), "togliere", gira("togli le pagine 6 e 7", "6-7", togli=True))
r = gira("togli la pagina 3 che è bianca", "3", togli=True)
ver(r[0] == "3" and "diglielo in una riga" in r[2] and not r[3], "una pagina bianca l'ha vista nel programma: non si cambia, e si dice quale", r)
ver(gira("gira la pagina 6", "6", gira="90")[0] == "6", "girare una pagina storta: la sta guardando nel programma")
ver(gira(CHIESTO, "6-9, 13-15", dritto)[0] == "6-9, 13-15" and gira(CHIESTO, "6-9", due_volte)[0] == "6-9", "numeri che coincidono, o che ripartono: non si tocca")
r = gira(CHIESTO, "19-20, 6-9")
ver(r[3].startswith("NON CREATO ANCORA") and "10-13, 17-19, 22-23" in r[3] and r[0] == "19-20, 6-9", "una pagina che non ha detto: chiede, coi numeri giusti", r)
st = {}
K.nota(st, CHIESTO, {NOME: T(libro())})
prova = lambda: asyncio.run(K.sistema(st, {"azione": "dividi", "file": [NOME], "pagine": "19-20, 6-9"}, CHIESTO, None, None))[2]  # noqa: E731
ver(bool(prova()) and not prova(), "ferma una volta sola: rimandata uguale, passa")

# ---- un PDF per ogni capitolo
PARTI = [("Capitolo 1 - La terra", 1), ("1.1 Le zolle", 2), ("Capitolo 2 - I vasi", 4), ("Capitolo 3 - I bulbi", 9), ("Glossario", 12)]
parti = [COPERTINA, "Indice\n" + "\n".join(f"{t} ..... {n}" for t, n in PARTI)] + [f"{next((t for t, k in PARTI if k == n), 'ancora')}\n{PAROLE[n]}\n{n}" for n in range(1, 14)]
n = K.nota({}, "dividimi la dispensa in un pdf per ogni capitolo", {NOME: T(parti)})
ver('"3-5; 6-10; 11-13; 14-15"' in n, "un PDF a capitolo: dove comincia e finisce ognuno, nel file", n[-500:])
for come, prima, dopo in (("coi numeri dell'indice", "1-3; 4-8; 9-11; 12-13", "3-5; 6-10; 11-13; 14-15"), ("già girati", "3-5; 6-10; 11-13; 14-15", "3-5; 6-10; 11-13; 14-15")):
    r = gira("dividimi la dispensa in un pdf per ogni capitolo", prima, parti)
    ver(r[0] == dopo and not r[3], f"un PDF a capitolo, {come}", r)

# ---- la risposta
st = {"convertite": True, "chiesto": CHIESTO}
K.nota(st, CHIESTO, {NOME: T(libro())})
asyncio.run(K.sistema(st, {"azione": "dividi", "file": [NOME], "pagine": "6-9"}, CHIESTO, None, None))
ver("numero stampato" in K.manca(dict(st), "Fatto: il PDF è sul desktop, con le pagine 6-9."), "non dice di quali numeri parla")
ver(K.manca(dict(st), "Fatto: il PDF è sul desktop. Le pagine sono quelle col numero stampato in fondo al foglio.") == "" and K.manca(dict(st), "Le pagine 6-9 sono quelle che leggi in fondo al foglio, non quelle del lettore.") == "", "lo dice")
ver("numero stampato" in fine_lavoro._scadenze_contate(dict(st), "Fatto."), "il controllo è attaccato alla fine del lavoro")
ver(bool(K.manca(st, "Fatto.")) and not K.manca(st, "Fatto."), "una volta sola")
D14 = "Che cosa c'è scritto a pagina 14?"
st = {"chiesto": D14}
K.nota(st, D14, {NOME: T(libro())})
no = K.manca(dict(st), "A pagina 14 si parla di afidi: sapone di Marsiglia, coccinella e miele contro gli insetti.")
ver("rampicante" in no and "nel file e' la 18" in no, "racconta la pagina 14 del file", no)
ver(K.manca(dict(st), "Delle rose: le spine, la rampicante, le sfiorite da togliere e i boccioli.") == "" and K.manca(dict(st), "Non lo so.") == "", "racconta quella giusta")
ver(K.manca({}, "Fatto.") == "" and K.manca({"pagine_stampate": {}}, "x") == "", "niente di tutto questo")


# ---- il giro intero, su un PDF vero
def dentro(p):
    from pypdf import PdfReader
    return [next((i for i, q in enumerate(PAROLE, 1) if q.split()[0] in (x.extract_text() or "")), 0) for x in PdfReader(p).pages]


DIVIDI = lambda pagine, **a: [("pc_file_cambia", {"azione": "dividi", "file": [NOME], "pagine": pagine, "in": "Desktop", "nomi": "dispensa esame.pdf", "spiegazione": "estraggo", **a})]  # noqa: E731
pulita()
pdf(DOWN / "dispensa giardino.pdf", libro())
r, volte = jack(CHIESTO, [("pc_file_leggi", {"azione": "cerca", "cartella": "Download", "cerca": "dispensa giardino", "spiegazione": "cerco"})], DIVIDI("6-9, 13-15, 18-19"), "Fatto: il PDF con le pagine 6-9, 13-15 e il glossario è sul desktop.",
                "Fatto: il PDF con le pagine 6-9, 13-15 e il glossario è sul desktop. Sono quelle col numero stampato in fondo al foglio.")
ver((SC / "dispensa esame.pdf").is_file() and dentro(SC / "dispensa esame.pdf") == [6, 7, 8, 9, 13, 14, 15, 18, 19], "il giro intero: le pagine giuste", [p.name for p in SC.iterdir()] and dentro(next(SC.iterdir())))
visto = "\n".join(str(x.get("content")) for v in volte for x in v)
ver("I NUMERI DI PAGINA" in visto and "li ho girati in quelli del file: 10-13, 17-19, 22-23" in visto and "stampat" in str(r), "la nota, il cambio detto all'AI, e la risposta che lo dice", str(r)[-400:])
ver(not any(str(x.get("content")).startswith("NON ") for v in volte for x in v), "nessun rifiuto per strada")

for detto, quali in (("pagina sei sette e otto", [(6, 6), (7, 7), (8, 8)]), ("stampami la pagina 2 3 volte", [(2, 2)]), ("pagina sei sette righe", [(6, 6)])):
    ver(K._dette(detto)[0] == quali, f"a voce: {detto}", K._dette(detto)[0])

# ---- quante pagine e quanti fogli: «sono 8 pagine, 2 fogli», ed erano nove (AI vera, 1/1/2027)
pulita()
pdf(DOWN / "dispensa giardino.pdf", libro())
CON_FOGLI = CHIESTO + " Dimmi quanti fogli sono se stampo fronte e retro."
GIUSTA = "Fatto: il PDF è sul desktop, 9 pagine in tutto, cioè 5 fogli fronte e retro. I numeri sono quelli stampati in fondo al foglio."
r, volte = jack(CON_FOGLI, [("pc_file_leggi", {"azione": "cerca", "cartella": "Download", "cerca": "dispensa giardino", "spiegazione": "cerco"})], DIVIDI("10-13, 17-19, 22-23"), "Fatto: il PDF è sul desktop, con le pagine stampate 6-9, 13-15 e il glossario. Stampato fronte e retro sono **2 fogli**.", GIUSTA)
visto = "\n".join(str(x.get("content")) for v in volte for x in v)
ver("5 fogli" in r["reply"] and "sono le pagine stampate 6-9, 13-15, 18-19, quelle chieste" in visto and "le pagine sono 9: 5 fogli se si stampa fronte e retro" in visto, "il conto lo fa il programma, e una risposta sbagliata torna indietro", r["reply"][:300])
c = {"convertite": True, "pagine_del_pdf": 10}
for t in ("In tutto 10 pagine, cinque fogli fronte e retro.", "Sono 5 fogli fronte/retro.", "Il PDF è sul desktop, pronto da stampare.", "Stampando solo davanti vengono 10 fogli, fronte e retro 5.", "Ho tolto 2 fogli di calcolo.", "Le pagine da 6 a 9 e il glossario."):
    ver(K.conto_sbagliato(dict(c), t) == "", f"il conto va bene: {t[:50]}", K.conto_sbagliato(dict(c), t))
for t in ("Stampato in fronte-retro vengono **2 fogli**.", "In tutto sono 8 pagine.", "8 pagine totali.", "Fronte e retro sono quattro fogli."):
    ver("10" in K.conto_sbagliato(dict(c), t), f"il conto non va: {t[:50]}", K.conto_sbagliato(dict(c), t))
ver(K.quante_sono({}, {"azione": "dividi", "pagine": "1-3; 4-8"}, "x") == "" == K.quante_sono({}, {"azione": "dividi", "pagine": "1-3", "togli": True}, "x") and K.quante_sono({}, {"azione": "dividi", "pagine": "4"}, "da stampare") == " Nel PDF nuovo le pagine sono 1: un foglio se si stampa fronte e retro, 1 se si stampa da una parte sola.", "più PDF insieme, o pagine da togliere: non conta")

pulita()
pdf(DOWN / "dispensa giardino.pdf", libro())
r, volte = jack("Estrai le pagine da 6 a 9 di dispensa giardino.pdf, che è nei Download, e mettile sul desktop", DIVIDI("6-9", nomi=None), "Fatto: sono le pagine col numero stampato 6-9 in fondo al foglio.")
fatti = list(SC.iterdir())
ver(len(fatti) == 1 and dentro(fatti[0]) == [6, 7, 8, 9] and "6-9" in fatti[0].name, "senza averlo letto: lo legge l'app, e il nome ha i numeri detti da lui", [(p.name, dentro(p)) for p in fatti])

pulita()
pdf(DOWN / "dispensa giardino.pdf", libro())
r, volte = jack("Dal PDF dispensa giardino nei Download estrai la pagina 6 del PDF e mettila sul desktop", DIVIDI("6"), "Fatto.")
ver([dentro(p) for p in SC.iterdir()] == [[2]], "«la pagina 6 del PDF»: la sesta del file", [(p.name, dentro(p)) for p in SC.iterdir()])

pulita()
pdf(DOWN / "dispensa giardino.pdf", libro())
s = stato(D14 + " La dispensa giardino è nei Download")
e = leggi(s, azione="leggi", file=[NOME])
ver("nel file 18" in e, "leggere e basta: la nota c'è", e[-900:])

# ---- i testi enormi
for nome, storto in (("numeri", T(["1 2 3 " * 4000] * 12)), ("spazi", T([" " * 60_000] * 9)), ("tab", T(["\t" * 60_000 + "6"] * 9)), ("lettere", T(["a" * 60_000] * 9)), ("cifre", T(["9" * 60_000] * 9)), ("punti", T(["Indice\n" + "." * 60_000 + " 6"] * 9)), ("righe", T(["Indice\n" + "voce ..... 7\n" * 5000] * 12)),
                     ("mille pagine", T([f"Testata del libro\n{'parole del libro ' * 60}\n{i - 4 if i > 4 else ''}" for i in range(1000)]))):
    t0 = time.thread_time()
    K.nota({}, CHIESTO, {NOME: storto})
    ver(time.thread_time() - t0 < 2.5, f"un testo storto non lo rallenta: {nome}", round(time.thread_time() - t0, 2))
for nome, pezzo in (("spazi", " "), ("tab", "\t"), ("lettere", "a"), ("cifre", "6"), ("pagina", "pagina "), ("pagine", "pagina 6 a 9, "), ("capitolo", "capitolo del "), ("numeri", "numero del "), ("contando", "contando la "), ("stampato", "numero di "), ("senza", "senza il "), ("fra", "fra ")):
    lungo = (pezzo * (60_000 // len(pezzo) + 1))[:60_000]
    for quale in [v for v in vars(K).values() if isinstance(v, re.Pattern)]:
        t0 = time.thread_time()
        quale.search(lungo), quale.match(lungo), quale.fullmatch(lungo)
        ver(time.thread_time() - t0 < 0.3, f"regola veloce: {nome}", (quale.pattern[:60], round(time.thread_time() - t0, 2))) if time.thread_time() - t0 >= 0.3 else None
    t0 = time.thread_time()
    K._dette(lungo), K._capitoli(lungo, K.indice(m)), K._pezzi(lungo), K._candidati(lungo[:160])
    ver(time.thread_time() - t0 < 1, f"una richiesta storta non lo rallenta: {nome}", round(time.thread_time() - t0, 2))
# ---- dal ricontrollo dell'1/1/2027: libro con la stampata 1 = la 5 del file
DET = K.numeri(T(libro()))
for t, attese in (("fammi un pdf delle pagine 6 7 8 e 9", {6, 7, 8, 9}), ("le pagine da 6 a 9 tranne la 8", {6, 7, 9}), ("mi serve p. 6", {6})):
    ver(K._voluto(t, dict(DET))["stampate"] == attese, f"«{t}»", K._voluto(t, dict(DET)))
for t, pagine in (("le pagine 6 e 7 me le hai già date, adesso fammi un pdf con la 8 e la 9", "12-13"), ("dividi il pdf a pagina 6", "1-10; 11-16"), ("un pdf dall'inizio a pagina 6", "1-10"), ("un pdf con le pagine da 6 a 9 e anche quella dopo", "10-14"), ("tutte le pagine tranne la 6", "1-9, 11-16")):
    a, _n, no = asyncio.run(K.sistema({"pagine_stampate": {NOME: dict(DET)}}, {"azione": "dividi", "file": [NOME], "pagine": pagine}, t, None, None))
    ver(not no and a["pagine"] == pagine, f"numeri gia' giusti: non si toccano e non si fermano, «{t}»", (a, no))
diario = K.numeri("\n".join(f"[Pagina {i}]\n{i + 4}\nlunedì\nparole di quel giorno {chr(96 + i)}" for i in range(1, 20)))
a, _n, no = asyncio.run(K.sistema({"pagine_stampate": {NOME: diario}}, {"azione": "dividi", "file": [NOME], "pagine": "5-8"}, "fammi un pdf con le pagine da 5 a 8", None, None))
ver(not no and a["pagine"] == "5-8", "fogli numerati da 5 in poi: non si sa quali vuole, e non si cambia niente", (a, no))
fine()
