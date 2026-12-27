"""«In giro di dicembre.txt c'è quello che ha venduto ognuna… Stanno tutti e due nei Documenti, cartella Macchinette»: l'app leggeva «dicembre.txt», senza sapere dove, e non lo trovava (app/da_un_file.py, app/documento_detto.py, 26/12/2026).
Il nome incerto si risolve chiedendo al computer; vince quello scritto per intero nella richiesta; per buttare, spostare o scrivere sopra non si usa mai. File veri in una casa finta, AI finta."""
import asyncio
import time

from casa_finta import CHIESTE, DOC, DOWN, fine, jack, leggi, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

from openpyxl import Workbook

from app import da_un_file as F, documento_detto as D, pronti_fogli as P

# ================================================================ 1. dove comincia il nome
for detto, nome in (("In giro di dicembre.txt c'è quello che ha venduto ognuna", "dicembre.txt"), ("In lista della spesa.txt c'è quello che manca, fammi il conto", "spesa.txt"), ("Leggi verbale di condominio.docx e scrivi i punti da votare", "condominio.docx"),
                    ("Le misure sono in piante del terrazzo.xlsx", "terrazzo.xlsx"), ("l'ho segnato in macchina da cucire.txt", "cucire.txt"), ("Apri regali per Anna.txt e dimmi quanto ho speso", "Anna.txt"), ("Quanto fa in tutto turni dei volontari.xlsx?", "volontari.xlsx"),
                    ("Guarda pranzo con zii.docx e fammi la lista della spesa", "zii.docx"), ("In cassa di novembre.csv ci sono gli incassi", "novembre.csv"), ("nel mio elenco degli allievi.xlsx metti Verdolini", "allievi.xlsx"),
                    ("Read list of guests.txt and count them", "guests.txt"), ("Was steht in Liste von Gästen.txt?", "Gästen.txt"), ("Lis liste de courses.txt", "courses.txt"), ("Abre lista de invitados.txt y cuéntalos", "invitados.txt")):
    ver([(n, s) for n, s, *_x in F.nomi(detto)] == [(nome, False)], f"il nome puo' cominciare prima: {detto}", F.nomi(detto))
for detto, nome in (("Fammi il riassunto di dicembre.txt", "dicembre.txt"), ("la traduzione di welcome.txt", "welcome.txt"), ("Aggiorna i prezzi di listino.xlsx", "listino.xlsx"), ("nella colonna Prezzi del listino.xlsx", "listino.xlsx"), ("Dimmi il contenuto di contratto.pdf", "contratto.pdf"),
                    ("Riempi la tabella con ordine.csv", "ordine.csv"), ("prendi i dati da ordine.csv", "ordine.csv"), ("Fammi una copia di lettera.docx", "lettera.docx"), ("l'ultima riga di diario.txt", "diario.txt"), ("Confrontalo con vecchio.txt", "vecchio.txt"), ("Partendo da bozza.docx scrivi la lettera", "bozza.docx"),
                    ("Quanti errori ci sono nel testo di tema.docx?", "tema.docx"), ("What is the total of invoice.pdf?", "invoice.pdf"), ("the first page of report.docx", "report.docx"), ("In «giro di dicembre.txt» c'è tutto", "giro di dicembre.txt"), ("Che cosa dice dicembre.txt?", "dicembre.txt"),
                    ("il file dicembre.txt nei Documenti", "dicembre.txt"), ("di dicembre.txt non mi fido", "dicembre.txt")):
    ver([(n, s) for n, s, *_x in F.nomi(detto)] == [(nome, True)], f"resta certo: {detto}", F.nomi(detto))


# ================================================================ 2. il posto detto nella frase dopo
def dove(detto):
    return [F._dove_sta(detto, a, b) for _n, _s, a, b in F.nomi(detto)[:12]]   # l'app ne guarda dodici


for detto, voluto in (("In giro di dicembre.txt c'è il venduto; in soldi.xlsx ci sono i soldi. Stanno tutti e due nei Documenti, cartella Macchinette. Riempi la colonna.", ["Documenti", "Documenti"]), ("Confronta vecchio.txt e nuovo.txt. Sono sul desktop.", ["Desktop", "Desktop"]),
                      ("Le bolle sono in bolle.pdf e l'ordine in ordine.xlsx. Li trovi nei Download.", ["Download", "Download"]), ("Compila soci.xlsx con moduli.docx (si trovano tutti e due nei Documenti).", ["Documenti", "Documenti"]), ("Leggi a.txt, b.txt e c.txt. Tutti e tre nei Documenti.", ["Documenti"] * 3),
                      ("Aggiorna listino.xlsx: le torte costano 2 euro in più. È sul desktop.", ["Desktop"]), ("Che cosa dice contratto.pdf? Sta nei Download.", ["Download"]), ("Riassumimi verbale.docx. Lo trovi nei Documenti, nella cartella Condominio.", ["Documenti"]), ("Fill in stock.xlsx from orders.csv. They're both in Documents.", ["Documenti", "Documenti"]),
                      ("What does lease.pdf say? It's on the desktop.", ["Desktop"]), ("Vergleiche alt.txt und neu.txt. Beide liegen auf dem Desktop.", ["Desktop", "Desktop"]), ("Compare ancien.txt et nouveau.txt. Ils sont dans Documents.", ["Documenti", "Documenti"]),
                      ("Compara viejo.txt y nuevo.txt. Los dos están en Documentos.", ["Documenti", "Documenti"]), ("Compara velho.txt e novo.txt. Estão os dois nos Documentos.", ["Documenti", "Documenti"])):
    ver(dove(detto) == voluto, f"il posto nella frase dopo: {detto[:80]}", dove(detto))
for detto, voluto in (("Riassumi verbale.docx. Salvalo nei Documenti.", [""]), ("Compila ordine.xlsx con le bolle. Stanno nei Download.", [""]), ("Compila ordine.xlsx con le bolle. Le bolle stanno nei Download.", [""]), ("Confronta a.txt e b.txt. Non sono sul desktop.", ["", ""]),
                      ("Confronta a.txt e b.txt. Sono di fretta, mettili sul desktop.", ["", ""]), ("Leggi a.txt e b.txt. Le foto invece stanno nei Download.", ["", ""]), ("Leggi a.txt. È importante. Poi crea sul desktop il riassunto.", [""]), ("Confronta a.txt e b.txt. Uno sta nei Documenti e l'altro sul desktop.", ["", ""]),
                      ("Confronta a.txt e b.txt. Stanno nei Documenti o sul desktop, non ricordo.", ["", ""]), ("Leggi a.txt nei Documenti. Stampalo. Sta sul desktop la stampante?", ["Documenti"]), ("Traduci welcome.txt, che sta nei Download, e salvalo sul desktop.", ["Download"]), ("Fammi il riepilogo di dicembre.txt e mettilo nei Documenti", [""]), ("Che cosa dice contratto.pdf?", [""])):
    ver(dove(detto) == voluto, f"non e' quello il posto: {detto[:80]}", dove(detto))
CHIESTO = ("Ho fatto il giro delle macchinette del caffè. In giro di dicembre.txt c'è quello che ha venduto ognuna, coi prezzi; in soldi.xlsx ci sono i soldi che ci ho trovato dentro. Stanno tutti e due nei Documenti, cartella Macchinette. "
           "Riempimi la colonna «Dovevano esserci», il resto del foglio non toccarlo, e alla fine dimmi quali macchinette non tornano.")
ver(D.nominati(CHIESTO) == ["Documenti/*dicembre.txt", "Documenti/soldi.xlsx"] and P.nominati(CHIESTO) == ["Documenti/soldi.xlsx"], "la richiesta vera", (D.nominati(CHIESTO), P.nominati(CHIESTO)))

# ================================================================ 3. quale vince
SI = ["Documenti/dicembre.txt", "Documenti/Macchinette/giro di dicembre.txt", "Download/vecchio giro di dicembre.txt"]
ver(D._di_questi(SI, "In giro di dicembre.txt c'è il venduto") == [SI[1]], "vince il nome scritto per intero", D._di_questi(SI, "In giro di dicembre.txt c'è il venduto"))
ver(D._di_questi(SI, "Fammi il riepilogo di dicembre.txt") == [SI[0]], "se c'e' «dicembre.txt», e' quello")
ver(D._di_questi([SI[1], SI[2]], "Fammi il riepilogo di dicembre.txt") == [SI[1], SI[2]], "se nessuno e' scritto per intero non si sceglie")
ver(D._di_questi(["Documenti/Casa/lista.txt", "Documenti/Scuola/lista.txt"], "la lista.txt nella cartella Scuola") == ["Documenti/Scuola/lista.txt"], "due con lo stesso nome: vale la cartella nominata")
ver(D._di_questi(["Documenti/ordine dicembre.xlsx"], "l'ordine di dicembre.xlsx") == ["Documenti/ordine dicembre.xlsx"], "uno solo: e' quello")


def macchinette():
    pulita()
    (DOC / "Macchinette").mkdir()
    w = Workbook()
    w.active.title = "Dicembre"
    for r in (["Macchinetta", "Trovati", "Dovevano esserci"], ["Mercato", 113.3, None], ["Ospedale", 203, None]):
        w.active.append(r)
    w.save(DOC / "Macchinette" / "soldi.xlsx")
    (DOC / "Macchinette" / "giro di dicembre.txt").write_text("GIRO DI DICEMBRE\r\nMercato: 75 caffè\r\n", encoding="utf-8")


def davanti(messaggi):
    return "\n".join(str(m.get("content")) for m in messaggi)


macchinette()
r, v = jack(CHIESTO, "Fatto.")
ver("Mercato: 75 caffè" in davanti(v[0]) and "Dovevano esserci" in davanti(v[0][1:]) and "Documenti/Macchinette/giro di dicembre.txt" in davanti(v[0]), "alla prima domanda l'AI ha gia' davanti il testo", davanti(v[0])[-900:])
ver(any(c.get("azione") == "foglio" and c.get("che") == "guarda" for c in CHIESTE) and any("Documenti/Macchinette/soldi.xlsx" in str(c.get("file")) for c in CHIESTE), "e il foglio l'ha gia' guardato l'app", CHIESTE)
(DOWN / "dicembre.txt").write_text("PRESEPE\r\n", encoding="utf-8")
(DOC / "dicembre.txt").write_text("TOMBOLA\r\n", encoding="utf-8")
r, v = jack(CHIESTO, "Fatto.")
ver("Mercato: 75 caffè" in davanti(v[0]) and "TOMBOLA" not in davanti(v[0]) and "PRESEPE" not in davanti(v[0]), "ci sono tutti e due: vince il nome scritto per intero", davanti(v[0])[-900:])
r, v = jack("Fammi il riepilogo di dicembre.txt, che sta nei Documenti", "Eccolo.")
ver("TOMBOLA" in davanti(v[0]) and "Mercato: 75" not in davanti(v[0]), "e se ha detto quello corto, quello corto", davanti(v[0])[-600:])
# l'AI scrive il nome tagliato, o con l'asterisco
macchinette()
for file in ("dicembre.txt", "*dicembre.txt", "Documenti/*dicembre.txt", "Documenti/dicembre.txt"):
    s = stato(CHIESTO)
    ver("Mercato: 75 caffè" in (e := leggi(s, azione="leggi", file=[file])), f"«{file}» si legge lo stesso", e)
s = stato("Che cosa dice contratto.pdf?")
ver(leggi(s, azione="leggi", file=["dicembre.txt"]).startswith("Errore"), "un nome che l'utente non ha detto cosi' non si indovina")
(DOC / "Macchinette" / "resto di dicembre.txt").write_text("resto\r\n", encoding="utf-8")
s = stato("Guarda riepilogo di dicembre.txt e dimmi se va bene")
e = leggi(s, azione="leggi", file=["*dicembre.txt"])
ver("giro di dicembre.txt" in e and "resto di dicembre.txt" in e, "da leggere, se sono due si vedono tutti e due", e)

# ================================================================ 4. per cambiare, buttare, spostare, scrivere sopra
e = usa(s, azione="cambia_testo", file=["Documenti/Macchinette/*dicembre.txt"], cerca="75", testo="80")
ver(e.startswith("NON FATTO") and "giro di dicembre.txt" in e and "resto di dicembre.txt" in e and "75 caffè" in (DOC / "Macchinette" / "giro di dicembre.txt").read_text("utf-8"), "per cambiarci qualcosa deve essere uno solo", e)
e = usa(s, azione="cambia_testo", file=["*gennaio.txt"], cerca="75", testo="80")
ver(not e.startswith("NON FATTO: «gennaio.txt» non lo trovo"), "un gruppo scritto dall'AI resta suo", e)
s = stato("In giro di dicembre.txt il Mercato è 80 e non 75, correggilo")
e = usa(s, azione="cambia_testo", file=["*dicembre.txt"], cerca="75", testo="80")
ver("80 caffè" in (DOC / "Macchinette" / "giro di dicembre.txt").read_text("utf-8") and (DOC / "Macchinette" / "resto di dicembre.txt").read_text("utf-8").strip() == "resto", "uno solo, scritto per intero: si cambia quello", e)
for azione, extra in (("cestina", {}), ("sposta", {"in": "Desktop"}), ("rinomina", {"nomi": ["x.txt"]}), ("scrivi", {"testo": "ciao", "sostituisci": True}), ("copia", {"in": "Desktop"}), ("comprimi", {"in": "Desktop/x.zip"})):
    a = {"azione": azione, "file": ["*dicembre.txt"], **extra}
    ver(asyncio.run(D.col_nome_vero(s, azione, a, None)) == "" and a["file"] == ["*dicembre.txt"], f"«{azione}» non passa di qui: il nome incerto resta incerto", a)
s = stato("Correggi gli errori in lettera di natale.docx e sovrascrivila")
(DOC / "lettera del natale.docx").write_bytes(b"x")
a = {"azione": "correggi", "file": ["*natale.docx"]}


async def _chiedi(x):
    return {"ok": True, "testo": "Trovati 1 con «natale word» in Documenti:\n- Documenti/lettera del natale.docx — 1 byte, oggi"}

e = asyncio.run(D.col_nome_vero(s, "correggi", a, _chiedi))
ver(e.startswith("NON FATTO") and "lettera del natale.docx" in e and a["file"] == ["*natale.docx"], "al posto dell'originale solo se il nome e' proprio quello", e)
s = stato("Correggi gli errori in lettera di natale.docx")
ver(asyncio.run(D.col_nome_vero(s, "correggi", a, _chiedi)) == "" and a["file"] == ["Documenti/lettera del natale.docx"], "se fa un file nuovo, l'unico che c'e' va bene", a)
ver(F.aggiunta("Nel file giro di dicembre.txt aggiungi in fondo la riga «Bar: 30 caffè»") == "" and "diario.txt" in F.aggiunta("Nel file diario.txt aggiungi in fondo la riga «oggi piove»"), "la chiamata pronta che scrive c'e' solo col nome certo")
# il PC che non risponde, o risponde a caso
for risposta in ({}, {"ok": False, "errore": "non ha risposto"}, {"ok": True, "testo": None}, {"ok": True, "testo": "- a — b"}):
    async def _male(x, risposta=risposta):
        return risposta
    ver(asyncio.run(D.veri("*dicembre.txt", CHIESTO, _male)) == [], f"il computer risponde {risposta}: resta com'era")

# ================================================================ 5. testi strani e lunghi
for nome, t in {"di": "di " * 20_000, "file": "giro di dicembre.txt " * 300, "punti": ". " * 30_000, "sono": "a.txt e b.txt. " + "sono " * 10_000, "stanno": "a.txt. Stanno " * 2000, "a": "a" * 60_000, "a.txt": "a" * 5000 + ".txt. Sta nei " + "Documenti " * 800, "tutti": "a.txt b.txt. " + "tutti e due " * 5000,
                "parentesi": "a.txt (" * 3000, "spazi": "a.txt." + " " * 60_000}.items():
    tempi = {}
    for cosa, f in {"nomi": lambda: F.nomi(t), "dove": lambda: dove(t[:6000]), "nominati": lambda: D.nominati(t), "pronti": lambda: P.nominati(t), "incerti": lambda: D._incerti(t), "di questi": lambda: D._di_questi(SI, t)}.items():
        t0 = time.process_time()   # il tempo di processore: col PC carico l'orologio segnava il doppio
        f()
        tempi[cosa] = round(time.process_time() - t0, 2)
    ver(max(tempi.values()) < 1.5, f"veloce: {nome}", tempi)
for x in (None, 5, "", [], {}):
    ver(F.nomi(x) == [] or x == [] or x == {}, f"niente: {x!r}")
fine()
