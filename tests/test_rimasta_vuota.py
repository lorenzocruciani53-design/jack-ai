"""Una cartella chiesta dall'utente e rimasta senza file: ce ne siamo dimenticati, o non ce ne sono? (app/rimasta_vuota.py, 26/12/2026: «le cose da neonato in Neonato», e Neonato non era mai nata)."""
from casa_finta import R, SC, fine, jack, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

import re
import time

from app import in_ordine as O
from app import rimasta_vuota as V

CUCITO = "Nella cartella Cucito, sul desktop, metti i cartamodelli, cioè i PDF, in Cartamodelli, le foto in Foto e le cose di Carnevale in Carnevale."
# (la richiesta, le cartelle che ricevono qualcosa, quelle che c'erano, quelle rimaste vuote)
QUALI = [
    (CUCITO, ["Cartamodelli", "Foto"], [], ["Carnevale"]),
    (CUCITO, ["Desktop/Cucito/Cartamodelli", "Desktop/Cucito/Foto", "Desktop/Cucito/Carnevale"], [], []),
    (CUCITO, ["Cartamodelli", "Foto"], ["carnevale"], []),   # c'era gia': quello che c'e' dentro non si sa
    (CUCITO, ["Cartamodelli", "Carnevale"], [], []),   # di foto non ce ne sono: si vede da fuori
    ("Le ricevute in Ricevute, il resto in Varie.", ["Ricevute"], [], []),
    ("Le ricevute in Ricevute, il resto in Varie.", ["Varie"], [], ["Ricevute"]),
    ("Mi fai una cartella per ogni materia, cioè chimica e latino, coi suoi file dentro?", ["Chimica"], [], ["Latino"]),
    ("Metti i contratti in Contratti e le bolle in Bolle. La cartella Vecchi non toccarla. La cartella è Magazzino.", ["Contratti"], [], ["Bolle"]),
    ("Le ricevute del dentista in Spese mediche e i verbali in Verbali.", ["Verbali"], [], ["Spese mediche"]),
    ("Put the invoices in Invoices and the letters in Letters.", ["Invoices"], [], ["Letters"]),
    ("Metti le foto in Foto e i PDF in Carte.", [], [], []),
    ("Quante foto ci sono nella cartella Cucito?", [], [], []),
]
for detto, piene, c_erano, giuste in QUALI:
    ver(V.quali(detto, "Desktop/Cucito", piene, c_erano) == giuste, f"vuote {giuste}: {detto[:90]} | piene {piene}", V.quali(detto, "Desktop/Cucito", piene, c_erano))

# dove sta quella da dividere non e' una cartella rimasta vuota; e nemmeno quelle nominate in una richiesta che non divide niente
detto = "Le domande per il concorso sono nei Documenti, cartella Presepi, dentro Domande, una per file. Vanno riportate in presepi.xlsx, che sta nella cartella Presepi."
ver(O.regole(detto) and V.quali(detto, "Documents/Presepi/Domande", []) == [], "la cartella e quella che la contiene", V.quali(detto, "Documents/Presepi/Domande", []))
for detto, giuste in ((detto, []), ("Mi dici quante battute ha Viola in Spegni la luce? Il copione è nei Documenti, nella cartella Compagnia.", []), ("Le bolle in Bolle e i contratti in Contratti.", ["Contratti"])):
    o = {"chiesto": detto, "cartella": "Desktop/Vari", "file": ["a.txt"], "dove": {"a.txt": "Bolle"}, "con_regole": True}
    ver(V._vuote({"in_ordine": o}) == giuste, f"divide davvero? {giuste}: {detto[:60]}", V._vuote({"in_ordine": o}))
# «le foto che ho fatto in Grecia mettile in Vacanze»: Grecia e' il posto di cui parla. In fondo alla risposta c'era «Per «Grecia» non ho trovato nessun file.» (27/12/2026)
for detto, dove in (("Le foto che ho fatto in Grecia mettile in Vacanze e i PDF in Carte.", "Vacanze"), ("Le foto del viaggio in Giappone in Viaggi e i PDF in Carte.", "Viaggi")):
    o = {"chiesto": detto, "cartella": "Desktop/Vari", "file": ["a.jpg", "b.pdf"], "dove": {"a.jpg": dove, "b.pdf": "Carte"}, "con_regole": True}
    ver(not O.capite(detto) and V._vuote({"in_ordine": o}) == [], f"una richiesta capita a meta' non ha cartelle rimaste vuote: {detto[:60]}", V._vuote({"in_ordine": o}))

# ---- la richiesta intera
def cartella(file):
    pulita()
    d = SC / "Cucito"
    d.mkdir(parents=True)
    for n in file:
        (d / n).write_text("x", encoding="utf-8")
    return d


def com_e(d):
    return {f.name: (f.parent.name if f.parent != d else "RESTA") for f in d.rglob("*") if f.is_file()}


_intera = R.chat_completion
LETTE = {"gonna.pdf": "Cartamodelli", "giacca.jpg": "Foto", "fodera.pdf": "Cartamodelli", "bottoni.txt": "RESTA"}


async def con_la_sua(*a, **k):
    finta = R._una_riga

    async def riga(messaggi, *x, **y):
        if "in che cartella va" not in messaggi[0]["content"]:
            return await finta(messaggi, *x, **y)
        return "\n".join(f"{n} = {'Carnevale' if 'arlecchino' in f else LETTE.get(f, '?')}" for n, f in re.findall(r"(?m)^(\d+)\. (.+?\.\w{3,4})(?: \(|$| — )", messaggi[1]["content"].split("I FILE (")[-1]))
    R._una_riga = riga
    return await _intera(*a, **k)

R.chat_completion = con_la_sua
GUARDA = [("pc_file_leggi", {"azione": "elenca", "cartella": "Desktop/Cucito"})]
CON = {**LETTE, "arlecchino.pdf": "Carnevale", "arlecchino.jpg": "Carnevale"}
d = cartella(CON)
r, volte = jack(CUCITO, GUARDA, "Fatto: 2 in Cartamodelli, 1 in Foto e 2 in Carnevale.")
ver(com_e(d) == CON and len(volte) == 2 and "Carnevale» non" not in r["reply"], "ce ne sono: ognuno al suo posto, e niente da aggiungere", (com_e(d), r["reply"]))
# non ce ne sono, e la risposta non ne parla: si aggiunge una riga, senza un altro giro
d = cartella(LETTE)
r, volte = jack(CUCITO, GUARDA, "Fatto: 2 in Cartamodelli e 1 in Foto. bottoni.txt è rimasto fuori.")
ver(com_e(d) == LETTE and len(volte) == 2 and r["reply"] == "Fatto: 2 in Cartamodelli e 1 in Foto. bottoni.txt è rimasto fuori.\n\nPer «Carnevale» non ho trovato nessun file.", "di cose di Carnevale non ce ne sono: lo dice", (len(volte), r["reply"]))
d = cartella(LETTE)
r, volte = jack(CUCITO, GUARDA, "Fatto: 2 in Cartamodelli e 1 in Foto. In Carnevale non ho messo niente, perché di quelle cose non ce ne sono.")
ver(com_e(d) == LETTE and len(volte) == 2 and r["reply"].endswith("non ce ne sono."), "se l'ha gia' detto non si aggiunge niente", (len(volte), r["reply"]))
# racconta che c'e' dentro qualcosa: torna indietro una volta; e se ci insiste lo dice il codice
d = cartella(LETTE)
r, volte = jack(CUCITO, GUARDA, "Fatto: 2 in Cartamodelli, 1 in Foto e 2 in Carnevale.", "Fatto: 2 in Cartamodelli e 1 in Foto. Di cose di Carnevale non ne ho trovate.")
ver(any("in «Carnevale» non c'e' nessun file" in str(m.get("content")) and "«bottoni.txt»" in str(m.get("content")) for m in volte[-1]) and "Attenzione" not in r["reply"] and r["reply"].endswith("non ne ho trovate."), "«2 in Carnevale», e non c'e' niente: si corregge", r["reply"])
d = cartella(LETTE)
r, volte = jack(CUCITO, GUARDA, *["Ho messo tutto a posto: 2 in Cartamodelli, 1 in Foto e 2 in Carnevale."] * 3)
ver(com_e(d) == LETTE and "Attenzione: in «Carnevale» non c'è nessun file." in r["reply"], "ci insiste: lo dice il codice", r["reply"])
# quelle dette da un tipo di file non si contano: di video non ce n'e' nessuno, e si vede
d = cartella(LETTE)
r, volte = jack("Nella cartella Cucito, sul desktop, metti i PDF in Cartamodelli, le foto in Foto e i video in Video.", GUARDA, "Fatto: 2 in Cartamodelli e 1 in Foto.")
ver(len(volte) == 2 and r["reply"] == "Fatto: 2 in Cartamodelli e 1 in Foto.", "«i video in Video», e non ce ne sono: niente da dire", (len(volte), r["reply"]))

# ---- la riga in fondo: (la richiesta, la risposta, la riga). "" = niente da aggiungere
for detto, risposta, riga in (
        (CUCITO, "Fatto.", "Per «Carnevale» non ho trovato nessun file."), (CUCITO, "Fatto. In quale cartella metto bottoni.txt?", ""), (CUCITO, "Fatto, e in Carnevale non c'è niente.", ""), (CUCITO, "", ""),
        ("In the Cucito folder on my desktop, put the PDFs in Patterns, the photos in Pictures and the birthday things in Birthdays.", "Done.", "I didn't find any files for «Birthdays»."),
        ("Nella cartella Cucito, sul desktop, metti i PDF in Cartamodelli, le foto in Foto, le cose di Carnevale in Carnevale e gli appunti di taglio in Taglio.", "Fatto.", "Per «Carnevale», «Taglio» non ho trovato nessun file.")):
    cartella(LETTE)
    s = stato(detto)
    usa(s, "pc_file_leggi", azione="elenca", cartella="Desktop/Cucito")
    for f, c in (("gonna.pdf", 0), ("fodera.pdf", 0), ("giacca.jpg", 1)):
        usa(s, "pc_file_cambia", azione="sposta", cartella="Desktop/Cucito", file=[f], **{"in": "Desktop/Cucito/" + O.regole(detto)[c]["in"]})
    ver(V.dillo(s, risposta) == (risposta + "\n\n" + riga if riga else risposta), f"in fondo: {riga or 'niente'} | {detto[:60]} | {risposta[:50]}", V.dillo(s, risposta))

cartella(LETTE)
s = stato(CUCITO)
usa(s, "pc_file_leggi", azione="elenca", cartella="Desktop/Cucito")
ver(V.dillo(s, "Fatto.") == "Fatto.", "non ha ancora spostato niente: non si sa ancora", V.dillo(s, "Fatto."))
for f, c in (("gonna.pdf", "Cartamodelli"), ("fodera.pdf", "Cartamodelli"), ("giacca.jpg", "Foto")):
    usa(s, "pc_file_cambia", azione="sposta", cartella="Desktop/Cucito", file=[f], **{"in": f"Desktop/Cucito/{c}"})
r = V.dillo(s, "Fatto: 2 in Cartamodelli e 1 in Foto. Vuoi che faccia anche una cartella Regali?")
ver(r == "Fatto: 2 in Cartamodelli e 1 in Foto.\n\nPer «Carnevale» non ho trovato nessun file.\n\nVuoi che faccia anche una cartella Regali?", "la domanda resta l'ultima cosa", r)
ver(V.dillo(s, r) == r, "e non si aggiunge due volte", V.dillo(s, r))
ver(not V.manca(s, "Ho diviso i cartamodelli e le foto. Quali metto in Carnevale?") and V.manca(s, "Ho fatto anche la cartella Carnevale."), "chiede quali ci vanno: non sta raccontando che e' piena", V.manca(s, "Quali metto in Carnevale?"))

# ---- c'era gia', o ci ha messo dentro qualcosa lei: una copia, un elenco scritto li'
for come in ("c'era gia'", "una copia", "un elenco scritto li'", "ha fatto solo la cartella"):
    prima = come == "c'era gia'"
    d = cartella(LETTE)
    if prima:
        (d / "Carnevale").mkdir()
        (d / "Carnevale" / "zorro.pdf").write_text("x", encoding="utf-8")
    s = stato(CUCITO)
    usa(s, "pc_file_leggi", azione="elenca", cartella="Desktop/Cucito")
    for f, c in (("gonna.pdf", "Cartamodelli"), ("fodera.pdf", "Cartamodelli"), ("giacca.jpg", "Foto")):
        usa(s, "pc_file_cambia", azione="sposta", cartella="Desktop/Cucito", file=[f], **{"in": f"Desktop/Cucito/{c}"})
    if come == "una copia":
        usa(s, "pc_file_cambia", azione="copia", cartella="Desktop/Cucito/Cartamodelli", file=["gonna.pdf"], **{"in": "Desktop/Cucito/Carnevale"})
        assert (d / "Carnevale" / "gonna.pdf").is_file()
    elif come == "un elenco scritto li'":
        usa(s, "pc_file_cambia", azione="scrivi", file=["Desktop/Cucito/Carnevale/idee.txt"], testo="arlecchino, strega")
        assert (d / "Carnevale" / "idee.txt").is_file()
    elif not prima:
        usa(s, "pc_file_cambia", azione="crea_cartella", cartella="Desktop/Cucito/Carnevale")
        assert (d / "Carnevale").is_dir()
    vuota = come == "ha fatto solo la cartella"
    ver(bool(O.manca(s, "Fatto: 2 in Cartamodelli, 1 in Foto e una in Carnevale.")) == vuota and ("Carnevale" in V.dillo(s, "Fatto.")) == vuota, come, (O.manca(s, "Fatto: una in Carnevale."), V.dillo(s, "Fatto."), s["fatti_pc"][-1]))

# ---- testi enormi
for nome, testo in (("virgole", "3, " * 3000), ("righe", "3. x\n" * 2000), ("spazi", " " * 9000 + "3"), ("in", "le cose da neonato in Neonato, " * 200)):
    t = time.process_time()
    V.quali(testo, "Desktop/Cucito", ["Foto"]), V._frasi_con(testo, "Neonato")
    ver(time.process_time() - t < 1.5, f"testo enorme: {nome}", round(time.process_time() - t, 2))

fine()
