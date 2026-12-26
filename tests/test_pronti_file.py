"""Tre lavori sui file che un'AI vera ha sbagliato la prima volta che li ha visti (24/12/2026): una parola da cambiare dentro a una lettera, i doppioni da buttare, le foto divise per anno.
Sul server si riconosce la richiesta e si da' la chiamata giusta; sul PC (una casa finta) il lavoro si fa davvero, e si torna indietro.

    python tests/test_pronti_file.py
"""
import os
import pathlib
import shutil
import sys
import tempfile
import time

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp())
BASE = pathlib.Path(tempfile.mkdtemp(prefix="casa_finta_")).resolve()

from app import doppioni, file_pc as F, lavoro_pc, pc_strumenti, pronti_file as P  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:700]}"))


# ------------------------------------------------------------------ che cosa ha chiesto
for detto, file, cerca, nuovo in (
        ("In lettera affitto.txt, che sta nei Documenti, cambia 480 euro in 510 euro e lascia il resto com'è.", "Documenti/*affitto.txt", "480 euro", "510 euro"),
        ("Nel file contratto.docx sostituisci «Mario Rossi» con «Anna Verdolini»", "contratto.docx", "Mario Rossi", "Anna Verdolini"),
        ("apri listino.xlsx e al posto di 12,50 metti 13,00", "listino.xlsx", "12,50", "13,00"),
        ("Nel preventivo.docx sul desktop porta il totale da 1.200 a 1.350 euro", "Desktop/preventivo.docx", "1.200", "1.350 euro"),
        ("in orari.txt cambia l'orario da 9:00 a 10:30, grazie", "orari.txt", "9:00", "10:30"),
        ("In spesa.txt cambia latte in latte di soia", "spesa.txt", "latte", "latte di soia"),
        ("nel file orari.txt dove c'è scritto lunedì metti martedì", "orari.txt", "lunedì", "martedì"),
        ("cambia in lettera.txt 480 in 510 e poi stampala", "lettera.txt", "480", "510"),
        ("change \"Monday\" to \"Tuesday\" in notes.txt", "notes.txt", "Monday", "Tuesday"), ("Ersetze in brief.txt «Montag» durch «Dienstag»", "brief.txt", "Montag", "Dienstag"),
        ("remplace 480 par 510 dans lettre.txt", "lettre.txt", "480", "510"), ("En carta.docx cambia 480 por 510", "carta.docx", "480", "510"),
        ("in lettera.docx cambia la data in 15 gennaio", "lettera.docx", "", "15 gennaio"),   # «la data» la chiama cosi' lui: nel file c'e' scritto altro, e lo trova l'AI
        ("In curriculum.docx cambia il numero di telefono in 333 1234567", "curriculum.docx", "", "333 1234567"), ("In contratto.docx cambia l'importo della rata in 510 euro", "contratto.docx", "", "510 euro"),
        ("In lettera.txt cambia il numero civico in 12", "lettera.txt", "", "12"), ("In lettera.txt cambia «Gentile signore» in «Gentile signora»", "lettera.txt", "Gentile signore", "Gentile signora")):
    c = P.cambio(detto)
    ver(c and (c["file"], c["cerca"], c["testo"]) == (file, cerca, nuovo), f"cambio: «{detto[:70]}»", c)
for detto in ("cambia il nome del file lettera.txt in bozza.txt", "converti lettera.docx in pdf", "cambia lettera.docx in pdf", "traduci lettera.txt in inglese", "cambia la lingua di Windows in inglese",
              "cambia il numero di Anna Verdolini nella rubrica", "Correggi gli errori in tema.txt", "In lettera.txt cambia 480 in 510 e salvala sul desktop", "in presentazione.pptx cambia lo sfondo in blu",
              "cambia tutto in maiuscolo in lettera.txt", "metti i numeri da 1 a 10 in lista.txt", "in foglio.xlsx aggiorna le righe da 3 a 8", "nel diario.txt aggiungi in fondo la riga «oggi piove»",
              "sposta lettera.txt da Download a Documenti", "in tema.docx cambia il carattere da 11 a 12", "copia 480 da listino.txt in conti.txt", "leggi listino.xlsx da 1 a 10"):
    ver(P.cambio(detto) is None, f"non e' un cambio: «{detto}»", P.cambio(detto))
for detto, per, cartella, file in (
        ("Nella cartella Da ordinare delle Immagini ci sono foto di anni diversi: mettile in una cartella per ogni anno.", "anno", "Immagini/Da ordinare", ["foto"]), ("dividi i Download per tipo", "tipo", "Download", []),
        ("riordina la cartella Download in cartelle per mese", "mese", "Download", []), ("sort my downloads into folders by type", "tipo", "Download", []), ("smista le foto per mese", "mese", "", ["foto"]),
        ("organizza i Documenti per anno in cartelle diverse", "anno", "Documenti", []), ("separa i file dei Download per formato", "formato", "Download", []),
        ("classe mes photos dans un dossier par année", "anno", "", ["foto"]), ("separa las fotos en carpetas por año", "anno", "", ["foto"]), ("Fammi una cartella per ogni mese e mettici dentro le foto", "mese", "", ["foto"]),
        ("dividi le fatture della cartella Lavoro in cartelle per anno", "anno", "Lavoro", None), ("nella cartella lavoro vecchio dividi i file per anno", "anno", "", []), ("sort the files in my Vacation folder by year", "anno", "Vacation", [])):
    g = P.gruppi(detto)
    ver(g and (g["per"], g["cartella"], g["file"]) == (per, cartella, file), f"cartelle: «{detto[:80]}»", g)
for detto in ("ordina le foto per data", "mostrami i file ordinati per data", "metti le foto del 2024 in una cartella", "una cartella per ogni cliente sul desktop", "sistema i download: una cartella per i PDF e una per le foto",
              "quante foto ho per ogni anno?", "fammi un elenco delle foto divise per anno", "dividi le spese per mese", "dividi il testo per giorni", "stampa le foto raggruppate per anno",
              "Crea sul desktop una cartella per ogni mese dell'anno", "Mettimi nei Documenti una cartella per ogni anno dal 2020 al 2025", "crea una cartella per ogni mese", "dividi i Download per tipo: i PDF nei Documenti e le foto in Immagini",
              "raggruppa le vendite per mese in vendite.xlsx", "rinomina le foto per anno", "che tempo fa per il giorno di Natale?"):
    ver(P.gruppi(detto) is None, f"niente cartelle: «{detto}»", P.gruppi(detto))
for detto, cartella in (("Nella cartella Vacanze delle Immagini ci sono foto doppie: metti nel cestino i doppioni e lasciane una per tipo.", "Immagini/Vacanze"), ("elimina i file duplicati dai Download", "Download"),
                        ("delete the duplicates in my Pictures", "Immagini"), ("pulisci i Download dai doppioni", "Download"), ("ci sono foto doppie? se sì buttale", ""), ("Lösche doppelte Dateien aus meinen Downloads", "Download")):
    ver((P.doppi(detto) or {}).get("cartella") == cartella, f"doppioni: «{detto[:80]}»", P.doppi(detto))
for detto in ("ci sono file doppi nei Download?", "trova i file duplicati nei Download e lascia tutto com'è", "dimmi quali foto sono doppie, senza cancellare niente", "togli i doppioni dalla lista spesa.txt", "elimina le righe duplicate dal foglio",
              "elimina i contatti doppi dalla rubrica", "don't delete the duplicate files, just tell me", "cancella le foto sfocate"):
    ver(P.doppi(detto) is None, f"niente da buttare: «{detto}»", P.doppi(detto))

# ------------------------------------------------------------------ la chiamata sbagliata, rimessa giusta
L, A, D = "In lettera affitto.txt, che sta nei Documenti, cambia 480 euro in 510 euro e lascia il resto com'è.", "Nella cartella Da ordinare delle Immagini ci sono foto di anni diversi: mettile in una cartella per ogni anno.", \
    "Nella cartella Vacanze delle Immagini ci sono foto doppie: metti nel cestino i doppioni e lasciane una per tipo."
ver("cambia_testo" in P.pronte(L) and "480 euro" in P.pronte(L) and "zip" in P.pronte(L) and '"per": "anno"' in P.pronte(A) and "doppioni" in P.pronte(D) and P.pronte("ciao") == "", "la chiamata pronta arriva insieme alla richiesta")
s = {}
for azione in ("comprimi", "scrivi"):
    no = P.sistema(s, azione, {"file": ["lettera affitto.txt"]}, L)
    ver(no.startswith("NON FATTO") and "cambia_testo" in no and "510 euro" in no, f"«{azione}» invece di cambiare: no, con la chiamata giusta", no)
ver(P.sistema(s, "scrivi", {"file": ["lettera affitto.txt"]}, L) == "", "se ci tiene, la seconda volta passa (il permesso si chiede comunque)")
ver(P.sistema({}, "cambia_testo", {}, L) == "" and P.sistema({"fatto_ai_file": {"cambia_testo"}}, "stampa", {}, L + " E stampala.") == "", "cambiata la lettera, il resto va avanti")
ver("NON FATTO" in P.sistema({}, "stampa", {}, L + " E poi stampala."), "prima si cambia, poi si stampa")
ver(P.sistema({}, "sposta", {}, "In lettera.txt cambia 480 in 510 e spostala nei Documenti") == "", "spostarla l'ha chiesto lui")
ver(P.sistema({"luogo_pc": {"tipo": "cartella"}}, "scrivi", {}, L) == "", "in una cartella di lavoro non ci si mette in mezzo")
a = {"azione": "sposta", "cartella": "Immagini/Da ordinare", "file": ["m1.jpg", "m2.jpg"], "in": "Immagini/Anni"}
ver(P.sistema({}, "sposta", a, A) == "" and a["per"] == "anno" and "in" not in a and a["file"] == ["m1.jpg", "m2.jpg"], "«Anni», inventata: una cartella per anno, li' dove sono", a)
a = {"azione": "sposta", "cartella": "Immagini/Da ordinare", "file": ["m1.jpg"], "in": "Immagini/Da ordinare/2023"}
ver(P.sistema({}, "sposta", a, A) == "" and a["per"] == "anno" and "in" not in a, "in quale anno va lo dice la data della foto, non l'AI", a)
a = {"azione": "sposta", "cartella": "Immagini/Da ordinare", "in": "Immagini"}
ver(P.sistema({}, "sposta", a, A) == "" and a["per"] == "anno" and a["file"] == ["foto"] and "in" not in a, "si spostano solo le foto, e restano dentro la loro cartella", a)
a = {"azione": "sposta", "cartella": "Download", "in": "Immagini/2024"}
ver(P.sistema({}, "sposta", a, "Sposta le foto dei Download nelle Immagini, in una cartella per ogni anno") == "" and a["per"] == "anno" and a["in"] == "Immagini", "la cartella dove le vuole l'utente resta", a)
ver("NON FATTO" in P.sistema({}, "crea_cartella", {"file": ["2023"]}, A) and P.sistema({}, "crea_cartella", {"file": ["Anni"]}, "crea una cartella sul desktop") == "", "le cartelle vuote no: le crea il comando")
a = {"azione": "cestina", "file": ["Immagini/Vacanze/IMG_1 (1).jpg", "Immagini/Vacanze/IMG_2219 (1).jpg"]}
ver(P.sistema({}, "cestina", a, D) == "" and a["file"] == ["doppioni"] and a["cartella"] == "Immagini/Vacanze", "l'elenco fatto guardando i nomi non conta", a)
a = {"azione": "cestina", "file": ["foto mossa.jpg"]}
ver(P.sistema({}, "cestina", a, "butta la foto mossa.jpg") == "" and a["file"] == ["foto mossa.jpg"], "buttare un file detto per nome resta com'e'", a)
ver("510 euro" in P.manca({}, L) and "per anno" in P.manca({}, A) and "doppioni" in P.manca({}, D), "«fatto», e nessuno ha fatto niente")
ver(not P.manca({"fatto_ai_file": {"cambia_testo"}}, L) and not P.manca({"fatto_ai_file": {"scrivi"}}, L) and not P.manca({"fatto_ai_file": {"sposta"}, "pronti_partiti": {"gruppi"}}, A) and not P.manca({}, "ciao"), "fatto davvero: si puo' dire")
ver("per anno" in P.manca({"fatto_ai_file": {"sposta"}}, A), "ha spostato qualcos'altro: la divisione manca ancora")
# ---- due lavori nella stessa richiesta: la chiamata del secondo resta com'e' (25/12/2026: le foto divise, e i PDF pure)
for chiesto, azione, chiamata in (
        ("Dividi le foto delle Immagini in una cartella per anno, poi sposta i PDF dei Download nei Documenti", "sposta", {"file": ["*.pdf"], "cartella": "Download", "in": "Documenti"}),
        ("Metti le foto del desktop in una cartella per ogni mese e copia i documenti Word sulla chiavetta", "copia", {"file": ["*.docx"], "cartella": "Desktop", "in": "E:/"}),
        ("Elimina le foto doppie nelle Immagini, e poi butta anche la cartella Temp del desktop", "cestina", {"file": ["Temp"], "cartella": "Desktop"}),
        ("Nei Download butta i doppioni e anche i programmi di installazione vecchi", "cestina", {"file": ["setup.exe", "vlc.exe"], "cartella": "Download"})):
    s = {"fatto_ai_file": {"cestina" if azione == "cestina" else "sposta"}, "pronti_partiti": {"doppi" if azione == "cestina" else "gruppi"}, "luogo_pc": {"tipo": "sessione", "pc": "x"}}
    c = {"azione": azione, **chiamata}
    ver(P.sistema(s, azione, c, chiesto) == "" and c == {"azione": azione, **chiamata}, f"il secondo lavoro resta il suo: «{chiesto[:60]}»", c)
c = {"azione": "sposta", "file": ["*.jpg"], "cartella": "Immagini", "in": "Immagini/2023"}
P.sistema({"luogo_pc": {"tipo": "sessione", "pc": "x"}}, "sposta", c, "Dividi le foto delle Immagini in una cartella per anno, poi sposta i PDF dei Download nei Documenti")
ver(c.get("per") == "anno", "e il primo si divide", c)
c = {"azione": "copia", "cartella": "Desktop", "file": ["foto"], "in": "E:/"}
P.sistema({}, "copia", c, "Copia le foto del desktop sulla chiavetta, una cartella per ogni anno")
ver(c.get("per") == "anno" and c.get("in") == "E:/", "la chiavetta dove le vuole resta", c)
# ---- una cartella che si chiama «Doppioni» e' una cartella
for detto in ("Butta la cartella Doppioni che sta sul desktop", "Elimina la cartella «Duplicati» dalle Immagini", "cancella la cartella Foto doppie dai Documenti"):
    c = {"azione": "cestina", "file": ["Doppioni"], "cartella": "Desktop"}
    ver(P.doppi(detto) is None and P.sistema({}, "cestina", c, detto) == "" and not c.get("doppioni"), f"«{detto}»: quella, e non i file uguali", c)
ver(P.a_posto({"per": "anno"}) and P.a_posto({"file": ["doppioni"]}) and not P.a_posto({"file": ["x"]}), "gia' a posto: guardato, e non c'era niente da fare")
ver(lavoro_pc.l_ha_chiesto("cambia_testo", L) and not lavoro_pc.l_ha_chiesto("cambia_testo", "leggimi la lettera") and lavoro_pc.niente_zip(L), "il permesso c'e' gia' se l'ha chiesto lui, e lo zip no")
for brutto in ("cambia " * 3000, "da 1 a " * 3000, "«" * 5000, "cartella A" * 2000, "file " * 3000 + "doppi", "al posto di x " * 1500, "una cartella per ogni " * 900, "in lettera.txt cambia " + "a in " * 3000, "Aa " * 4000 + "folder"):
    t0 = time.perf_counter()
    P.pronte(brutto), P.manca({}, brutto)
    if (quanto := time.perf_counter() - t0) > 0.8:
        ver(False, f"testo ostile lento: {brutto[:20]!r}", quanto)
ver(True, "i testi ostili non lo fermano")

# ------------------------------------------------------------------ sul computer, in una casa finta
CASA = BASE / "Mario"
for d in ("Desktop", "Downloads", "Documenti", "Immagini/Vacanze", "Immagini/Da ordinare"):
    (CASA / d).mkdir(parents=True)
F.Path.home = staticmethod(lambda: CASA)
pc_strumenti.Path.home = F.Path.home
vere_di_sistema, pc_strumenti._di_sistema = pc_strumenti._di_sistema, lambda p: p != BASE and BASE not in p.parents and vere_di_sistema(p)
F._VERE.update(desktop=CASA / "Desktop", download=CASA / "Downloads", documenti=CASA / "Documenti", immagini=CASA / "Immagini")
from app import cestino  # noqa: E402
cestino.WINDOWS, cestino.SU_MAC, cestino._CESTINI = False, False, []   # il Cestino vero di questo computer non si legge
cestino = []


def nel_cestino(p):
    cestino.append(p.name)
    p.rename(BASE / f"cestino_{len(cestino)}_{p.name}")


F._nel_cestino = nel_cestino
from app import sistema as S  # noqa: E402
S.descrivi = lambda: "Windows 11 Home, in italiano"


def fai(**a):
    return F.esegui(a)


DOC, IMM, VAC, ORD = CASA / "Documenti", CASA / "Immagini", CASA / "Immagini" / "Vacanze", CASA / "Immagini" / "Da ordinare"
prima = "Gentile signora,\r\nil canone è di 480 euro, il deposito di 1.480 euro.\r\nSaluti\r\n".encode()
(DOC / "lettera affitto.txt").write_bytes(prima)
chiamata = {"azione": "cambia_testo", "file": ["Documenti/*affitto.txt"], "cerca": "480 euro", "testo": "510 euro"}
r = F.esegui({**chiamata, "prova": True})
ver(r["ok"] and r["prova"] and "com'e'" in r["testo"] and "510 euro" in r["testo"] and (DOC / "lettera affitto.txt").read_bytes() == prima, "la prova dice com'e' e come sara', e non tocca niente", r)
r = F.esegui(chiamata)
ver(r["ok"] and r["quanti"] == 1 and (DOC / "lettera affitto.txt").read_bytes() == prima.replace(b"di 480", b"di 510") and "Adesso dice" in r["testo"], "cambiate quelle parole, e basta", r)
ver([p.name for p in DOC.iterdir()] == ["lettera affitto.txt"], "niente copie in giro", list(DOC.iterdir()))
r = fai(azione="annulla")
ver(r["ok"] and (DOC / "lettera affitto.txt").read_bytes() == prima, "e si torna indietro, byte per byte", r)
F.esegui(chiamata)
(DOC / "lettera affitto.txt").write_bytes(b"cambiata dall'utente")
r = fai(azione="annulla")
ver(not r["ok"] and (DOC / "lettera affitto.txt").read_bytes() == b"cambiata dall'utente", "se intanto l'ha cambiata lui, non si tocca", r)
(DOC / "lettera affitto.txt").write_bytes(prima)
r = F.esegui({**chiamata, "file": ["lettera affitto.txt"], "cartella": "Documenti", "cerca": "490 euro"})
ver(not r["ok"] and "480 euro" in r["errore"], "parole che non ci sono: dice le righe che somigliano", r)
r = F.esegui({**chiamata, "testo": ""})
ver(not r["ok"] and "testo" in r["errore"], "senza dire che cosa ci va, non toglie niente", r)
r = F.esegui({**chiamata, "testo": "510"})
ver(r["ok"] and b"di 510 euro, il" in (DOC / "lettera affitto.txt").read_bytes(), "«480 euro» in «510»: l'euro resta", (DOC / "lettera affitto.txt").read_bytes())

for n, dentro, quando in (("IMG_1.jpg", b"a" * 900, 1), ("IMG_1 (1).jpg", b"a" * 900, 2), ("IMG_1 - Copia.jpg", b"a" * 900, 3), ("IMG_2219 (1).jpg", b"b" * 900, 4), ("mare.jpg", b"c" * 900, 5), ("tramonto.jpg", b"c" * 900, 6)):
    (VAC / n).write_bytes(dentro)
    os.utime(VAC / n, (1.7e9 + quando, 1.7e9 + quando))
r = fai(azione="elenca", cartella="Immagini/Vacanze")
ver("byte per byte" in r["testo"] and "mare.jpg = tramonto.jpg" in r["testo"], "guardando la cartella si vede quali sono identici", r)
r = fai(azione="cestina", cartella="Immagini/Vacanze", file=["doppioni"], prova=True)
ver(r["ok"] and r["quanti"] == 3 and "resta «IMG_1.jpg»" in r["testo"] and "2219" not in r["testo"] and not cestino, "la domanda dice che cosa va e che cosa resta", r)
r = fai(azione="cestina", cartella="Immagini/Vacanze", file=["doppioni"], come_prova=r["come_prova"])
ver(r["ok"] and sorted(p.name for p in VAC.iterdir()) == ["IMG_1.jpg", "IMG_2219 (1).jpg", "mare.jpg"], "ne resta uno per gruppo, e la foto unica col nome da copia non si tocca", (r, cestino))
r = fai(azione="cestina", cartella="Immagini/Vacanze", file=["doppioni"])
ver(r["ok"] and r["quanti"] == 0 and "tutti diversi" in r["testo"], "la seconda volta: non ce ne sono piu'", r)
r = fai(azione="elenca", cartella="Immagini/Vacanze")
ver("Nessuno e' identico" in r["testo"] and "2219" in r["testo"], "e il nome da copia non inganna", r)
ver(doppioni.chi_resta([VAC / "x (1).jpg", VAC / "x.jpg"]).name == "x.jpg", "resta quello col suo nome")

from PIL import Image  # noqa: E402
vecchia = Image.new("RGB", (8, 8))
exif = Image.Exif()
exif[306] = "2022:07:14 10:00:00"
vecchia.save(ORD / "scatto.jpg", exif=exif)
for n, anno in (("IMG-20230203-WA0007.jpg", 2026), ("a.png", 2024), ("b.png", 2024), ("nota.txt", 2021)):
    (ORD / n).write_bytes(n.encode())
    t = time.mktime((anno, 6, 1, 12, 0, 0, 0, 0, -1))
    os.utime(ORD / n, (t, t))
r = fai(azione="sposta", cartella="Immagini/Da ordinare", file=["foto"], per="anno", prova=True)
ver(r["ok"] and all(x in r["testo"] for x in ("2022: 1", "2023: 1", "2024: 2")) and len(list(ORD.iterdir())) == 5, "la prova dice quante per anno", r)
r = fai(azione="sposta", cartella="Immagini/Da ordinare", file=["foto"], per="anno")
messi = sorted(p.relative_to(ORD).as_posix() for p in ORD.rglob("*") if p.is_file())
ver(r["ok"] and r["quanti"] == 4 and messi == ["2022/scatto.jpg", "2023/IMG-20230203-WA0007.jpg", "2024/a.png", "2024/b.png", "nota.txt"], "ogni foto nel suo anno (scatto, nome, data del file), e la nota resta dov'era", (r, messi))
r = fai(azione="sposta", cartella="Immagini/Da ordinare", file=["foto"], per="anno")
ver(not r["ok"] or r.get("quanti") == 0, "una seconda volta non succede niente", r)
fai(azione="annulla")
ver(sorted(p.name for p in ORD.iterdir()) == ["IMG-20230203-WA0007.jpg", "a.png", "b.png", "nota.txt", "scatto.jpg"], "e si torna indietro: anche le cartelle nuove spariscono", list(ORD.iterdir()))
r = fai(azione="copia", cartella="Immagini/Da ordinare", per="tipo", **{"in": "Documenti/Copie"})
ver(r["ok"] and (DOC / "Copie" / "Foto" / "a.png").exists() and (DOC / "Copie" / "Testi" / "nota.txt").exists() and (ORD / "a.png").exists(), "per tipo, in copia, coi nomi in italiano", r)
r = fai(azione="sposta", cartella="Immagini/Da ordinare", per="colore")
ver(not r["ok"] and "anno" in r["errore"], "per colore non si sa fare, e lo dice", r)
r = fai(azione="sposta", cartella="Immagini/Da ordinare", per="mese", nati_da=0.01)
ver(not r["ok"] and "l'utente non ha chiesto" in r["errore"], "di sua iniziativa non divide i file dell'utente", r)
shutil.rmtree(BASE, ignore_errors=True)
# «…, salva e chiudi»: e' quel file, non una copia (25/12/2026)
from app import pronti_file as _PF  # noqa: E402
for frase, si in (("Apri il contratto.docx, metti Bianchi al posto di Verdolini dappertutto, salva e chiudi", True), ("Nel contratto.docx metti Bianchi al posto di Verdolini, poi salva e chiudi Word", True), ("Apri contratto.docx, cambia Verdolini in Bianchi, salva e stampalo", True),
                  ("Open contratto.docx, replace Verdolini with Bianchi, save and close", True), ("Nel contratto.docx cambia Verdolini in Bianchi e salva una copia sul desktop", False), ("Nel contratto.docx cambia Verdolini in Bianchi e salva e manda la copia a Marta", False)):
    ver(bool(_PF.cambio(frase)) is si, f"«{frase[:80]}»: {'la chiamata pronta' if si else 'niente chiamata pronta'}", _PF.cambio(frase))

# quello che manca dentro a un documento non sta nel Cestino (26/12/2026: «dei capitoli senza accorgermene», cercati li')
for frase, voluto in (("Nel file dei ricordi ho cancellato dei capitoli senza accorgermene e poi ho salvato. Nella cartella Copie ci sono le versioni dei giorni scorsi: rimettimi l'ultima che ha ancora tutti i capitoli", []),
                      ("Ho cancellato per sbaglio due righe dalla tabella, rimettile", []), ("I deleted a paragraph by mistake, put it back", []), ("Ho cancellato la relazione, rimettimi l'ultima copia che ha tutto", []),
                      ("Ho buttato per sbaglio la ricetta delle lasagne: rimettila al suo posto", ["ricetta delle lasagne"]), ("Ho cancellato per sbaglio il contratto di Verdolini, recuperalo", ["contratto di Verdolini"]), ("Recupera dal cestino il testo della canzone", ["testo della canzone"])):
    ver(_PF.ripresa(frase) == voluto, f"«{frase[:70]}»: {voluto or 'non e’ nel Cestino'}", _PF.ripresa(frase))

print("TUTTO OK" if all(esiti) else "CI SONO ERRORI")
sys.exit(0 if all(esiti) else 1)
