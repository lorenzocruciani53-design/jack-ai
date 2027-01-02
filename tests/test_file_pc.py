"""I file dell'utente (24/12/2026): trovarli, spostarli, rinominarli, comprimerli, e tornare indietro. In una casa finta: quella vera non si tocca.

    python tests/test_file_pc.py
"""
import base64
import os
import pathlib
import shutil
import sys
import tempfile
import time
import zipfile

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp())
BASE = pathlib.Path(tempfile.mkdtemp(prefix="casa_finta_")).resolve()

from app import file_pc as F, insieme, pc_strumenti  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:700]}"))


CASA = BASE / "Mario"
for d in ("Escritorio", "Descargas", "Documentos/Casa/Carte", "Immagini", ".ssh", "AppData/Roaming/Startup"):
    (CASA / d).mkdir(parents=True)
F.Path.home = staticmethod(lambda: CASA)
pc_strumenti.Path.home = F.Path.home
vere_di_sistema, pc_strumenti._di_sistema = pc_strumenti._di_sistema, lambda p: p != BASE and BASE not in p.parents and vere_di_sistema(p)
F._VERE.update(desktop=CASA / "Escritorio", download=CASA / "Descargas", documenti=CASA / "Documentos", immagini=CASA / "Immagini")
from app import cestino  # noqa: E402
cestino.WINDOWS, cestino.SU_MAC, cestino._CESTINI = False, False, []   # il Cestino vero di questo computer non si legge
cestino = []


def nel_cestino(p):
    cestino.append(p.name)
    p.rename(BASE / f"cestino_{len(cestino)}_{p.name}")


F._nel_cestino = nel_cestino


def fai(**a):
    return F.esegui(a)


def file(p, testo="x", quando=None):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(testo, encoding="utf-8")
    if quando:
        os.utime(p, (quando, quando))
    return p


D, S, DOC, IMM = CASA / "Descargas", CASA / "Escritorio", CASA / "Documentos", CASA / "Immagini"
FATTURE = ("Fattura 118 Rossetti.pdf", "fattura-acqua-4-trim.pdf", "fattura_enel_novembre.pdf")
for n in (*FATTURE, "gatto.jpg", "ricetta pane.pdf", "setup.exe", "desktop.ini"):
    file(D / n)

# ---- le cartelle, in ogni lingua
for detto, chiave in (("Download", "download"), ("Scaricati", "download"), ("la cartella Download", "download"), ("Téléchargements", "download"), ("ダウンロード", "download"), ("Scrivania", "desktop"),
                      ("Schreibtisch", "desktop"), ("Área de Trabalho", "desktop"), ("I miei documenti", "documenti"), ("Immagini", "immagini"), ("Загрузки", "download"), ("المستندات", "documenti")):
    ver(F.nota(detto) == chiave, f"«{detto}» e' {chiave}", F.nota(detto))
ver(not F.nota("Fatture") and not F.nota("") and not F.nota("la cartella"), "una cartella qualunque non e' una di quelle")
for detto, p in (("Desktop/Fatture", S / "Fatture"), ("Fatture sul desktop", S / "Fatture"), ("la cartella «Fatture» che sta sul desktop", S / "Fatture"), ("\"Conti 2026\" nei Documenti", DOC / "Conti 2026"), ("Download", D), ("gatto.jpg nei Download", D / "gatto.jpg"),
                 (str(DOC / "Casa"), DOC / "Casa"), ("Documenti\\Casa\\Carte", DOC / "Casa" / "Carte")):
    ver(str(F._percorso(detto)) == str(p), f"«{detto}»", F._percorso(detto))
r = fai(azione="elenca", cartella="Download")
ver(r["ok"] and all(n in r["testo"] for n in FATTURE) and "desktop.ini" not in r["testo"] and "6 file" in r["testo"], "si vede che cosa c'e' in una cartella", r)
r = fai(azione="elenca", cartella="Download", cerca="fattura pdf")
ver(r["ok"] and "3 file" in r["testo"] and "gatto" not in r["testo"], "o solo quello che si cerca", r)
r = fai(azione="elenca", cartella="Fotografie")
ver(not r["ok"] and "Desktop" in r["errore"], "una cartella che non c'e' si dice", r)

# ---- spostare
prova = fai(azione="sposta", file=list(FATTURE), cartella="Download", **{"in": "Desktop/Fatture"}, prova=True)
ver(prova["ok"] and prova["quanti"] == 3 and "cartella nuova" in prova["testo"] and not (S / "Fatture").exists(), "prima si puo' sapere che cosa succederebbe", prova)
r = fai(azione="sposta", file=list(FATTURE), cartella="Download", **{"in": "Desktop/Fatture"})
ver(r["ok"] and r["quanti"] == 3 and sorted(x.name for x in (S / "Fatture").iterdir()) == sorted(FATTURE) and not (D / FATTURE[0]).exists() and (D / "gatto.jpg").exists(), "tre file in una cartella nuova, in una volta", r)
ver("Desktop/Fatture" in r["testo"] and "controllato" in r["testo"], "e lo dice come una persona", r["testo"])
r = fai(azione="annulla")
ver(r["ok"] and all((D / n).exists() for n in FATTURE) and not (S / "Fatture").exists(), "si torna com'era, anche la cartella nuova sparisce", r)
r = fai(azione="sposta", file=["*fattura*"], cartella="Download", **{"in": "la cartella Fatture sul desktop"})
ver(r["ok"] and r["quanti"] == 3, "anche dicendo solo «*fattura*»", r)
file(D / "gatto.jpg", "nuovo"), file(S / "gatto.jpg", "vecchio")
r = fai(azione="copia", file="gatto.jpg", cartella="Download", **{"in": "Desktop"})
ver(r["ok"] and (S / "gatto.jpg").read_text() == "vecchio" and (S / "gatto (2).jpg").read_text() == "nuovo" and "c'era gia'" in r["testo"], "niente si sovrascrive", r)
r = fai(azione="sposta", file=["non c'e'.pdf", "gatto.jpg"], cartella="Download", **{"in": "Desktop"})
ver(r["ok"] and r["no"] == 1 and not (D / "gatto.jpg").exists() and "ricetta pane.pdf" in r["testo"] and "NON riusciti 1" in r["testo"], "se di due file uno non c'e' l'altro si sposta lo stesso, e di quello si dice che cosa c'e' li' (26/12/2026: non se ne muoveva nessuno)", r)
fai(azione="annulla")
r = fai(azione="sposta", file=["cane.jpg", "torta.pdf"], cartella="Download", **{"in": "Documenti"})
ver(not r["ok"] and "«cane.jpg» non c'e'" in r["errore"] and "ricetta pane.pdf" in r["errore"], "se non c'e' nessuno dei due e' un errore, come prima", r)
r = fai(azione="sposta", file=["gatto.jpg", "torta.pdf"], cartella="Download", nomi=["micio", "dolce"], **{"in": "Documenti"})
ver(not r["ok"] and (D / "gatto.jpg").exists(), "coi nomi nuovi, uno per file: o tutti o nessuno", r)
r = fai(azione="sposta", file=["gatto.jpg", "a.txt", "b.txt", "c.txt", "d.txt", "e.txt"], cartella="Download", **{"in": "Documenti"})
ver(not r["ok"] and (D / "gatto.jpg").exists(), "quasi tutti sbagliati: la cartella non e' quella, e non si muove niente", r)
prova = fai(azione="sposta", file=["gatto.jpg", "torta.pdf"], cartella="Download", prova=True, **{"in": "Documenti"})
r = fai(azione="sposta", file=["gatto.jpg", "torta.pdf"], cartella="Download", come_prova=prova["come_prova"], **{"in": "Documenti"})
ver("torta" not in prova["testo"] and r["ok"] and r["quanti"] == 1 and "«torta.pdf» non c'e'" in r["testo"], "dopo il si' dell'utente: quello che ha visto si fa, e di quello che manca si dice", (prova, r))
fai(azione="annulla")
ver((D / "gatto.jpg").exists(), "e «annulla» lo riporta dov'era")
r = fai(azione="sposta", file=["Fattura 118 rossetti"], cartella="Desktop/Fatture", **{"in": "Documenti"})
ver(r["ok"] and (DOC / FATTURE[0]).exists(), "il nome va bene anche senza estensione e con altre maiuscole", r)

# ---- dove non si va
for a in ({"azione": "sposta", "file": "Desktop", "in": "Documenti"}, {"azione": "elenca", "cartella": str(CASA / ".ssh")}, {"azione": "sposta", "file": ["setup.exe"], "cartella": "Download", "in": str(CASA / "AppData/Roaming/Startup")},
          {"azione": "elenca", "cartella": "Desktop/../../altro"}, {"azione": "cestina", "file": str(CASA)}, {"azione": "elenca", "cartella": "C:\\Windows" if os.name == "nt" else "/etc"},
          {"azione": "elenca", "cartella": "\\\\185.12.33.4\\dati"}, {"azione": "sposta", "file": [str(S)], "in": str(S / "Fatture")}, {"azione": "boh"}, {"azione": "elenca"}):
    r = fai(**a)
    ver(not r["ok"] and r["errore"], f"no: {a}", r)
file(DOC / ".env", "CHIAVE=1"), file(DOC / "secrets.json", "{}")
ver(not fai(azione="leggi", file=str(DOC / "secrets.json"))["ok"] and not fai(azione="sposta", file=str(DOC / ".env"), **{"in": "Desktop"})["ok"], "i file con le chiavi non si leggono e non si spostano")

# ---- rinominare
V = S / "Foto vacanze"
ORDINE = [("IMG_4471.jpg", 3), ("DSC0098.jpg", 1), ("foto spiaggia.jpg", 5), ("IMG_4390.jpg", 2), ("cena.jpg", 4)]
for n, g in ORDINE:
    file(V / n, n, 1_780_000_000 + g * 86400)
giusti = {f"Sardegna {g}.jpg": n for n, g in ORDINE}
r = fai(azione="rinomina", cartella="Foto vacanze sul desktop", file=["*.jpg"], nomi=["Sardegna {n}"], ordina="data")
ver(r["ok"] and {x.name: x.read_text() for x in V.iterdir()} == giusti, "tutte le foto con un nome solo e i numeri, dalla piu' vecchia", r)
r = fai(azione="annulla")
ver(r["ok"] and sorted(x.name for x in V.iterdir()) == sorted(n for n, _ in ORDINE), "e si torna ai nomi di prima", r)
r = fai(azione="rinomina", cartella="Desktop/Foto vacanze", nomi="Sardegna", ordina="dalla più vecchia")
ver(r["ok"] and {x.name: x.read_text() for x in V.iterdir()} == giusti, "anche detto alla buona", r)
r = fai(azione="rinomina", cartella="Desktop/Foto vacanze", file=["Sardegna 1.jpg", "Sardegna 2.jpg"], nomi=["Sardegna 2", "Sardegna 1.jpg"])
ver(r["ok"] and (V / "Sardegna 2.jpg").read_text() == "DSC0098.jpg" and (V / "Sardegna 1.jpg").read_text() == "IMG_4390.jpg", "due nomi si possono scambiare", r)
r = fai(azione="rinomina", cartella="Desktop/Foto vacanze", file=["Sardegna 1.jpg"], nomi=["Sardegna 5"])
ver(not r["ok"] and (V / "Sardegna 1.jpg").exists(), "un nome gia' preso no", r)
ver(not fai(azione="rinomina", cartella="Desktop/Foto vacanze", file=["Sardegna 1.jpg", "Sardegna 2.jpg"], nomi=["a", "a"])["ok"] and not fai(azione="rinomina", cartella="Desktop/Foto vacanze", file=["Sardegna 1.jpg"], nomi=["a", "b"])["ok"],
    "nomi doppi o in numero sbagliato no")
ver(F._nome_buono('a/b:c*?"d', None) == "a b c d" and F._nome_buono("con") == "_con", "un nome che il computer accetta")

# ---- zip
r = fai(azione="comprimi", file="Desktop/Foto vacanze")
z = S / "Foto vacanze.zip"
ver(r["ok"] and z.exists() and sorted(zipfile.ZipFile(z).namelist()) == sorted(f"Foto vacanze/{n}" for n in giusti) and len(list(V.iterdir())) == 5, "una cartella in uno zip, accanto", r)
r = fai(azione="estrai", file="Desktop/Foto vacanze.zip")
ver(r["ok"] and len(list((S / "Foto vacanze (2)").iterdir())) == 5 and not (S / "Foto vacanze (2)" / "Foto vacanze").exists(), "e si riapre in una cartella nuova: una sola, non una dentro l'altra", r)
with zipfile.ZipFile(D / "cattivo.zip", "w") as f:
    f.writestr("../../fuori.txt", "x"), f.writestr("dentro.txt", "x")
r = fai(azione="estrai", file="Download/cattivo.zip")
ver(not r["ok"] and not (CASA / "fuori.txt").exists() and not (D / "cattivo").exists(), "uno zip che vuole scrivere fuori non si apre", r)

# ---- lo zip aperto dove l'utente lo vuole. Un'AI vera scrive l'arrivo in «cartella», e le foto della nonna finivano nei Download (25/12/2026)
FOTO = {"compleanno.jpg": "a", "giardino.jpg": "b", "natale/albero.jpg": "c"}


def foto_nonna(prefisso="", nome="foto-nonna.zip"):
    with zipfile.ZipFile(D / nome, "w") as f:
        for n, t in FOTO.items():
            f.writestr(prefisso + n, t)


def dentro(d):
    return {x.relative_to(d).as_posix(): x.read_text() for x in d.rglob("*") if x.is_file()} if d.is_dir() else None


NONNA = S / "Nonna"
foto_nonna()
for come, a in {"l'arrivo in «cartella»": {"file": ["Download/foto-nonna.zip"], "cartella": "Desktop/Nonna"}, "l'arrivo in «in»": {"file": "foto-nonna.zip", "cartella": "Download", "in": "Desktop/Nonna"},
                "col solo nome dello zip": {"file": "foto-nonna.zip", "cartella": "Desktop/Nonna"}}.items():
    r = fai(azione="estrai", **a)
    ver(r["ok"] and dentro(NONNA) == FOTO and r["in"] == "Desktop/Nonna" and not (D / "foto-nonna").exists(), f"estrai, {come}: le foto sono in Desktop/Nonna, non in una cartella dentro", (r, dentro(NONNA)))
    r = fai(azione="annulla")
    ver(r["ok"] and not NONNA.exists() and (D / "foto-nonna.zip").exists(), "  …e «annulla» toglie la cartella, lo zip resta", r)
NONNA.mkdir()
r = fai(azione="estrai", file="Download/foto-nonna.zip", cartella="Desktop/Nonna")
ver(r["ok"] and dentro(NONNA) == FOTO, "una cartella vuota appena fatta: ci vanno dentro direttamente", (r, dentro(NONNA)))
r = fai(azione="annulla")
ver(r["ok"] and NONNA.is_dir() and not dentro(NONNA), "  …e «annulla» riporta la cartella com'era: vuota, ma c'e'", r)
file(NONNA / "lettera.txt", "cara nonna")
r = fai(azione="estrai", file="Download/foto-nonna.zip", cartella="Desktop/Nonna")
ver(r["ok"] and dentro(NONNA / "foto-nonna") == FOTO and (NONNA / "lettera.txt").exists() and "c'era gia' dell'altro" in r["testo"] and r["in"] == "Desktop/Nonna/foto-nonna", "se c'e' gia' dell'altro non si mescola, e lo dice", r)
r = fai(azione="annulla")
ver(r["ok"] and dentro(NONNA) == {"lettera.txt": "cara nonna"}, "  …e «annulla» lascia la lettera", r)
r = fai(azione="estrai", file="Download/foto-nonna.zip", **{"in": "Desktop"})
ver(r["ok"] and dentro(S / "foto-nonna") == FOTO, "«sul desktop» e basta: in una cartella col nome dello zip", r)
foto_nonna("Nonna/", "nonna.zip")
(NONNA / "lettera.txt").unlink(), NONNA.rmdir()
r = fai(azione="estrai", file="Download/nonna.zip", **{"in": "Desktop/Nonna"})
ver(r["ok"] and dentro(NONNA) == FOTO, "uno zip con dentro «Nonna»: una cartella sola", (r, dentro(NONNA)))
r = fai(azione="estrai", file="Download/nonna.zip")
ver(r["ok"] and dentro(D / "nonna") == FOTO, "e senza dire dove, accanto allo zip", r)
# «photo-nonna.zip»: l'AI ha tradotto il nome che l'utente aveva scritto giusto (25/12/2026)
SUE = ["nei", "download", "c", "è", "foto", "nonna", "zip", "estrailo", "in", "una", "cartella", "sul", "desktop"]
for x in [*S.glob("Nonna/**/*"), *S.glob("Nonna")][::-1]:
    x.is_file() and x.unlink()
for x in sorted([S / "Nonna", *S.glob("Nonna/**/*")], key=lambda x: -len(str(x))):
    x.is_dir() and x.rmdir()
for come, a in {"nella sua cartella": {"file": ["photo-nonna.zip"], "cartella": "Download", "in": "Desktop/Nonna"}, "col percorso": {"file": ["Download/photo-nonna.zip"], "cartella": "Desktop/Nonna"},
                "senza dire dove": {"file": ["photo-nonna.zip"], "in": "Desktop/Nonna"}}.items():
    r = fai(azione="estrai", parole_sue=SUE, **a)
    ver(r["ok"] and dentro(NONNA) == FOTO, f"un nome tradotto dall'AI, {come}: vale quello scritto dall'utente", r)
    fai(azione="annulla")
file(D / "fattura 118.txt", "118"), file(D / "contratto Bianchi.txt", "b")
for nome, sue, si in (("fattura 119.txt", ["fattura", "118"], False), ("contratto Bianco.txt", ["contratto", "Bianco"], False), ("contratto Bianco.txt", ["contratto", "bianchi"], True),
                      ("contract Bianchi.txt", ["contratto", "bianchi"], True), ("contract Bianchi.txt", ["il", "contratto"], False), ("contract Bianchi.pdf", ["contratto", "bianchi"], False)):
    r = fai(azione="leggi", file=nome, cartella="Download", parole_sue=sue)
    ver(r["ok"] is si, f"«{nome}», e l'utente ha detto «{' '.join(sue)}»: {'e quello' if si else 'non si indovina'}", r)
buono = (D / "foto-nonna.zip").read_bytes()
(D / "rotto.zip").write_bytes(buono.replace(b"a", b"z", 1) if buono.count(b"a") else buono)
with zipfile.ZipFile(D / "rotto.zip", "w", zipfile.ZIP_STORED) as f:
    f.writestr("uno.jpg", "A" * 200), f.writestr("due.jpg", "B" * 200)
(D / "rotto.zip").write_bytes((D / "rotto.zip").read_bytes().replace(b"B" * 200, b"B" * 199 + b"X"))
(S / "Vuota").mkdir()
r = fai(azione="estrai", file="Download/rotto.zip", cartella="Desktop/Vuota")
ver(not r["ok"] and (S / "Vuota").is_dir() and not dentro(S / "Vuota"), "uno zip rovinato non lascia niente a meta', e la cartella dell'utente resta", r)
file(D / "verbale.txt", "v"), file(D / "ricevuta.txt", "r")
r = fai(azione="sposta", file=["Download/verbale.txt"], cartella="Desktop/Lavoro")
ver(r["ok"] and (S / "Lavoro" / "verbale.txt").exists(), "anche «sposta» coi percorsi interi: «cartella» e' l'arrivo", r)
r = fai(azione="sposta", file=["Download/ricevuta.txt"], cartella="Download")
ver(not r["ok"] and "Manca «in»" in r["errore"] and (D / "ricevuta.txt").exists(), "se «cartella» e' dove stanno, l'arrivo manca e lo dice", r)
file(S / "Matrimonio" / "Foto" / "mare.jpg", "m")
r = fai(azione="copia", file=["Foto/mare.jpg"], cartella="Desktop/Matrimonio")
ver(not r["ok"] and "Manca «in»" in r["errore"], "«Foto/mare.jpg» dentro a Desktop/Matrimonio: quella e' la partenza", r)
r = fai(azione="comprimi", file=["Desktop/Matrimonio"], cartella="Documenti")
ver(r["ok"] and (DOC / "Matrimonio.zip").exists(), "anche lo zip nasce dove dice", r)

# ---- piu' documenti letti in un colpo: cinque ricevute erano sei domande all'AI (25/12/2026)
RIC = DOC / "Ricevute"
for n in ("a.txt", "b.txt", "c.md", "secrets.json"):
    file(RIC / n, f"testo di {n}")
file(RIC / "foto.jpg", "x"), (RIC / "Vecchie").mkdir()


def letti(r):
    return {d["nome"]: base64.b64decode(d["dati"]).decode() for d in r.get("documenti") or []}


r = fai(azione="leggi", file="*.txt", cartella="Documenti/Ricevute")
ver(r["ok"] and letti(r) == {"a.txt": "testo di a.txt", "b.txt": "testo di b.txt"} and r["documenti"][0]["dove"] == "Documenti/Ricevute/a.txt", "«*.txt»: tutti insieme, ognuno col suo posto", r)
for come, a in {"i nomi separati da ;": {"file": "a.txt; b.txt", "cartella": "Documenti/Ricevute"}, "da una virgola": {"file": "a.txt, b.txt", "cartella": "Documenti/Ricevute"},
                "un elenco": {"file": ["Documenti/Ricevute/a.txt", "Documenti/Ricevute/b.txt"]}, "il gruppo col percorso": {"file": "Documenti/Ricevute/*.txt"}}.items():
    r = fai(azione="leggi", **a)
    ver(r["ok"] and set(letti(r)) == {"a.txt", "b.txt"} and not r["non_letti"], f"anche {come}", r)
r = fai(azione="leggi", file="Documenti/Ricevute")
ver(r["ok"] and set(letti(r)) == {"a.txt", "b.txt", "c.md"} and "secrets.json" in str(r["non_letti"]), "una cartella: i documenti che ha dentro, ma mai quelli con le chiavi", r)
r = fai(azione="leggi", file=["a.txt", "nonesiste.txt"], cartella="Documenti/Ricevute")
ver(r["ok"] and set(letti(r)) == {"a.txt"} and "nonesiste.txt" in str(r["non_letti"]), "uno col nome sbagliato non ferma gli altri, e si dice", r)
r = fai(azione="leggi", file=["a.txt", "*.pdf"], cartella="Documenti/Ricevute")
ver(r["ok"] and set(letti(r)) == {"a.txt"} and "pdf" in str(r["non_letti"]), "nemmeno un gruppo vuoto li ferma", r)
r = fai(azione="leggi")
ver(not r["ok"] and "Quale file" in r["errore"], "senza dire quale: lo chiede", r)
r = fai(azione="leggi", file=["boh.txt", "nonesiste.txt"], cartella="Documenti/Ricevute")
ver(not r["ok"] and "boh.txt" in r["errore"], "se non ce n'e' nemmeno uno e' un errore", r)
r = fai(azione="leggi", file="*.jpg", cartella="Documenti/Ricevute")
ver(not r["ok"] and "non riesco a leggerlo" in r["errore"] and "non si apre come immagine" in r["errore"], "una foto rovinata: non ci sono parole da leggere, e lo dice", r)
massimo, F.MASSIMO_LETTO = F.MASSIMO_LETTO, 20
r = fai(azione="leggi", file="*.txt", cartella="Documenti/Ricevute")
ver(r["ok"] and len(letti(r)) == 1 and "pesa troppo" in str(r["non_letti"]), "quelli che non ci stanno insieme si dicono per nome", r)
F.MASSIMO_LETTO = massimo
for i in range(13):
    file(RIC / "Tante" / f"n{i:02}.txt", "parole " * 400)
r = fai(azione="leggi", file="*", cartella="Documenti/Ricevute/Tante")
ver(not r["ok"] and "Sono 13 documenti" in r["errore"] and "n12.txt" in r["errore"] and "cerca" in r["errore"], "tredici sono troppi: dice i nomi, e come fare", r)
r = fai(azione="leggi", file="Documenti/Ricevute/a.txt")
ver(r["ok"] and base64.b64decode(r["dati"]) == b"testo di a.txt" and "documenti" not in r, "uno solo e' come prima", r)
ver(F._elenco_di("Rossi, Mario.pdf") == ["Rossi, Mario.pdf"] and F._elenco_di("contratto v1.2, finale.pdf") == ["contratto v1.2, finale.pdf"] and F._elenco_di("*.jpg;*.png") == ["*.jpg;*.png"], "una virgola nel nome non lo divide",
    (F._elenco_di("Rossi, Mario.pdf"), F._elenco_di("contratto v1.2, finale.pdf")))

cestino.clear()

# ---- trovare e leggere
file(DOC / "Casa" / "Carte" / "contratto affitto via dei Pini.pdf", "Scade il 31 agosto 2028"), file(DOC / "Casa" / "Carte" / "bolletta gas.pdf")
r = fai(azione="cerca", cerca="contratto d'affitto pdf")
ver(r["ok"] and r["testo"].splitlines()[1].startswith("- Documenti/Casa/Carte/contratto affitto via dei Pini.pdf"), "si trova anche senza sapere dove sta", r)
r, s = fai(azione="cerca", cartella="Download"), fai(azione="elenca", cartella="Download")
ver(r["ok"] and r["testo"] == s["testo"], "«cerca nei Download» senza dire che cosa: si vede che cosa c'e'", r)
r = fai(azione="cerca")
ver(not r["ok"] and "che cosa cercare" in r["errore"], "senza parole e senza cartella si chiede che cosa", r)
ver("bolletta gas.pdf" in fai(azione="cerca", cerca="bollette casa")["testo"] and "Nessun file" in fai(azione="cerca", cerca="astronave marziana")["testo"], "anche con una parola della cartella; se non c'e' si dice")
(DOC / "Jack Code" / "Ho salvato da qualche parte il contratto").mkdir(parents=True), file(DOC / "Jack Code" / "Il contratto nuovo" / "contratto nuovo.docx")
r = fai(azione="cerca", cerca="contratto")
ver("Ho salvato da qualche parte" not in r["testo"] and "Jack Code/Il contratto nuovo/contratto nuovo.docx" in r["testo"] and "via dei Pini.pdf" in r["testo"],
    "la cartella vuota della chat non esce, quello che Jack ci ha fatto dentro si'", r)
r = fai(azione="leggi", file="contratto affitto via dei Pini.pdf")
ver(r["ok"] and b"2028" in base64.b64decode(r["dati"]), "e si legge", r)

# ---- scrivere e buttare
r = fai(azione="scrivi", file="Desktop/da incassare", testo="Rossetti Srl\nfattura 118\n1.250,00 euro")
ver(r["ok"] and (S / "da incassare.txt").read_bytes().count(b"\r\n" if os.name == "nt" else b"\n") == 2, "un file di testo sul desktop", r)
r = fai(azione="scrivi", file="Desktop/da incassare.txt", testo="nuovo")
ver(r["ok"] and (S / "da incassare (2).txt").read_text() == "nuovo" and "Rossetti" in (S / "da incassare.txt").read_text(), "quello che c'era non si tocca", r)
r = fai(azione="scrivi", file="Desktop/da incassare.txt", testo="nuovo", sostituisci=True)
ver(r["ok"] and (S / "da incassare.txt").read_text() == "nuovo" and cestino == ["da incassare.txt"], "se si vuole sostituirlo, il vecchio va nel cestino", (r, cestino))
ver(not fai(azione="scrivi", file="Desktop/x.bat", testo="del *")["ok"] and not fai(azione="scrivi", file="Desktop/x.docx", testo="a")["ok"], "programmi e documenti di Word no")

# «Nel diario aggiungi in fondo la riga…»: il resto del file resta byte per byte com'era, con le sue lettere e i suoi a capo
def aggiunge(nome, prima: bytes, testo, dopo: bytes | None, che, **altro):
    p = DOC / nome
    p.write_bytes(prima)
    r = fai(azione="scrivi", file=altro.pop("file", f"Documenti/{nome}"), testo=testo, in_fondo=True, **altro)
    ver((p.read_bytes() == dopo and r["ok"]) if dopo is not None else (not r["ok"] and p.read_bytes() == prima), che, (r, p.read_bytes()[-120:]))
    return r


DIARIO = "20 dicembre: l'auto dal meccanico\n22 dicembre: è rimasta contenta\n"
RIGA = "24 dicembre: chiamato l'idraulico"
r = aggiunge("diario.txt", DIARIO.encode(), RIGA, (DIARIO + RIGA + "\n").encode(), "una riga in fondo")
ver("1 riga" in r["testo"] and RIGA in r["testo"], "e dice come finisce adesso", r)
r = fai(azione="scrivi", file="Documenti/diario.txt", testo=RIGA, in_fondo=True)
ver(r["quanti"] == 0 and (DOC / "diario.txt").read_text(encoding="utf-8").count(RIGA) == 1, "ripetuta subito dopo, non la mette due volte", r)
r = fai(azione="annulla")
ver(r["ok"] and (DOC / "diario.txt").read_bytes() == DIARIO.encode() and "diario.txt" not in cestino, "annulla toglie solo quella riga, e il file resta al suo posto", (r, cestino))
aggiunge("diario.txt", DIARIO.replace("\n", "\r\n").encode("cp1252"), RIGA, (DIARIO + RIGA + "\n").replace("\n", "\r\n").encode("cp1252"), "un file di Windows di una volta: le sue lettere e i suoi a capo")
DEL_PROMPT = "Così è finita\r\nchiuso di lunedì\r\n".encode("cp850")   # l'uscita di un comando salvata in un file: «ì» li' e' un byte che negli accenti di Windows non c'e'
aggiunge("diario.txt", DEL_PROMPT, "5 € di resto", DEL_PROMPT + "5 € di resto\r\n".encode("cp1252"), "un file con gli accenti del Prompt dei comandi resta com'era")
aggiunge("diario.txt", DEL_PROMPT, RIGA, RIGA.encode() + b"\r\n" + DEL_PROMPT, "anche con la riga in cima", in_cima=True)
aggiunge("diario.txt", "uno\ndue".encode(), "tre\nquattro", "uno\ndue\ntre\nquattro".encode(), "senza l'a capo alla fine, non lo si aggiunge")
aggiunge("diario.txt", b"\xff\xfe" + "uno\r\n".encode("utf-16-le"), "è", b"\xff\xfe" + "uno\r\nè\r\n".encode("utf-16-le"), "un file in UTF-16")
aggiunge("diario.txt", b"\xef\xbb\xbfuno\n", "due", b"\xef\xbb\xbfuno\ndue\n", "un file col segno all'inizio (BOM)")
aggiunge("diario.txt", "caffè\r\n".encode("cp1252"), "→ latte", "caffè\r\n→ latte\r\n".encode(), "una lettera che il suo alfabeto non ha: stesse parole, in UTF-8")
aggiunge("diario.txt", DIARIO.encode(), DIARIO + RIGA, (DIARIO + RIGA + "\n").encode(), "se riscrive tutto con la riga in fondo, si prende solo la riga")
aggiunge("diario.txt", (DIARIO + "\n\n").encode(), DIARIO.strip() + "\n" + RIGA, (DIARIO + "\n\n" + RIGA + "\n").encode(), "anche se le righe vuote le ha perse per strada")
r = aggiunge("diario.txt", DIARIO.encode(), DIARIO, DIARIO.encode(), "se riscrive quello che c'e' gia' non cambia niente")
ver(r["quanti"] == 0, "e lo dice", r)
aggiunge("vuoto.txt", b"", "prima riga", ("prima riga" + ("\r\n" if F.WINDOWS else "\n")).encode(), "in un file vuoto")
aggiunge("pagina.html", b"<html></html>", "ciao", None, "in fondo a una pagina web no: la romperebbe")
aggiunge("foto.txt", b"a\x00b\x00\x01", "ciao", None, "un file che non e' di testo non si tocca")
r = aggiunge("diario.txt", DIARIO.encode(), RIGA, None, "sul Desktop non c'e': dice dove sta, e non ne fa un altro", file="Desktop/diario.txt")
ver("Documenti/diario.txt" in r["errore"], "col percorso giusto", r)
r = fai(azione="scrivi", file="diario.txt", testo=RIGA, in_fondo=True)
ver(r["ok"] and (DOC / "diario.txt").read_bytes().endswith((RIGA + "\n").encode()), "senza dire dove, lo trova", r)
(DOC / "diario.txt").write_bytes((DOC / "diario.txt").read_bytes() + b"scritto da me\n")
r = fai(azione="annulla")
ver(not r["ok"] and (DOC / "diario.txt").read_bytes().endswith(b"scritto da me\n"), "se intanto ci ha scritto l'utente, annulla non tocca niente", r)
r = fai(azione="scrivi", file="Desktop/lista nuova.txt", testo="pane", in_fondo=True)
ver(r["ok"] and (S / "lista nuova.txt").read_text(encoding="utf-8").strip() == "pane", "se non c'e' da nessuna parte lo fa nuovo", r)
r = fai(azione="scrivi", file="Documenti/diario.txt", testo="altro", in_fondo=True, prova=True)
ver(r.get("prova") and "altro" in r["testo"] and b"altro" not in (DOC / "diario.txt").read_bytes(), "la prova non scrive", r)
for n in ("diario.txt", "vuoto.txt", "pagina.html", "foto.txt"):
    (DOC / n).unlink()
(S / "lista nuova.txt").unlink()
(DOC / "Gita" / "Moduli").mkdir(parents=True, exist_ok=True)
(DOC / "Gita" / "Moduli" / "Amato.txt").write_text("Leo Amato", encoding="utf-8")
(DOC / "Gita" / "Amato.txt").write_text("un altro", encoding="utf-8")
for come in ({"file": "Moduli/Amato.txt"}, {"file": "Moduli/amato"}, {"file": "Moduli/Amato.txt", "cartella": "Gita/Moduli"}, {"file": "Gita\\Moduli\\Amato.txt"}):
    r = fai(azione="leggi", **come)
    ver(r.get("dove") == "Documenti/Gita/Moduli/Amato.txt", f"una strada detta da meta': {come}", r)
r = fai(azione="leggi", file="Altri/Amato.txt")
ver(not r["ok"], "ma quella cartella deve esserci", r)
r = fai(azione="elenca", cartella="Documenti/Gita/Amato.txt")
ver("e' un file, non una cartella" in r.get("errore", ""), "un file al posto di una cartella: lo dice", r)
r = fai(azione="cerca", cerca="amato", cartella="Gita/Moduli")
ver("«file»: «Documenti/Gita/Moduli/Amato.txt»" in r.get("testo", ""), "cercando, dice come leggerlo", r)
shutil.rmtree(DOC / "Gita")
r = fai(azione="cestina", file=["da incassare (2).txt"], cartella="Desktop")
ver(r["ok"] and not (S / "da incassare (2).txt").exists() and "Ripristina" in r["testo"], "si butta solo nel cestino", r)
r = fai(azione="annulla")
ver(not r["ok"] and "Cestino" in str(r.get("errore") or r.get("testo")), "«annulla» lo cerca nel Cestino, e se non c'e' piu' lo dice", r)   # quello vero si prova in test_cestino
r = fai(azione="crea_cartella", **{"in": "Desktop/Lavoro/2026"})
ver(r["ok"] and (S / "Lavoro" / "2026").is_dir(), "una cartella nuova, anche due una dentro l'altra", r)

# ---- prima di toccare un file che non c'entra lo si fa notare, una volta
P3 = [S / n for n in ("Fattura luglio.pdf", "Fattura agosto.pdf", "Fattura Enel.pdf", "manuale lavatrice.pdf")]
try:
    F._stona(P3, {"chiesto": ["sposta", "le", "fatture"]})
    ver(False, "il manuale in mezzo alle fatture")
except F.Errore as exc:
    ver("manuale lavatrice" in str(exc) and "Enel" not in str(exc) and "Non ho toccato niente" in str(exc), "il manuale in mezzo alle fatture si nota prima", exc)
DA_RIFARE = [S / n for n in ("borsa appunti da rifare.txt", "presine schema da rifare.pdf", "scarpine schema da rifare.pdf")]
ver(F._stona(DA_RIFARE, {"chiesto": ["schemi"], "in": "Desktop/Lana/Da rifare"}) is None, "«… da rifare» in «Da rifare»: vanno lì tutti per lo stesso motivo")
ver(F._stona(P3[:3], {"chiesto": ["fatture"]}) is None and F._stona(P3, {"chiesto": ["manuale", "fatture"]}) is None and F._stona(P3, {}) is None, "se le ha nominate tutte, o non si sa, si va avanti")

# ---- l'utente ha chiesto di stampare, non di spostare: i suoi file restano dove sono, quelli nati adesso si possono mettere a posto
(D / "gatto di ieri.jpg").write_bytes(b"x")
vecchio = time.time() - 86400
os.utime(D / "gatto di ieri.jpg", (vecchio, vecchio))
nascita, F._quando_nato = getattr(F, "_quando_nato", None), lambda p: vecchio if "di ieri" in p.name else time.time()
r = fai(azione="sposta", file=["gatto di ieri.jpg"], cartella="Download", **{"in": "Desktop"}, nati_da=60)
ver(not r["ok"] and "non ha chiesto di spostare" in r["errore"] and (D / "gatto di ieri.jpg").exists(), "un file che c'era gia' non si sposta se nessuno l'ha chiesto", r)
r = fai(azione="rinomina", file=["gatto di ieri.jpg"], cartella="Download", nomi=["micio"], nati_da=60)
ver(not r["ok"] and (D / "gatto di ieri.jpg").exists(), "e non cambia nome", r)
r = fai(azione="copia", file=["gatto di ieri.jpg"], cartella="Download", **{"in": "Desktop"}, nati_da=60)
ver(r["ok"] and (S / "gatto di ieri.jpg").exists() and (D / "gatto di ieri.jpg").exists(), "copiarlo si', non toglie niente", r)
(DOC / "elenco.csv").write_text("a;b")
r = fai(azione="sposta", file=["elenco.csv"], cartella="Documenti", **{"in": "Desktop"}, nati_da=60)
ver(r["ok"] and (S / "elenco.csv").exists(), "il file appena salvato nel posto sbagliato si puo' spostare", r)
F._quando_nato = nascita

# ---- per pc_apri
for detto, p in (("Download", D), ("cartella Immagini", IMM), ("la cartella Foto vacanze", V), ("Fatture sul desktop", S / "Fatture"), ("gatto.jpg nei Download", D / "gatto.jpg")):
    ver(F.da_aprire(detto) == str(p), f"«{detto}» si apre", F.da_aprire(detto))
ver(not F.da_aprire("calcolatrice") and not F.da_aprire("foto di Mario") and not F.da_aprire("C:\\Windows\\System32\\cmd.exe") and not F.da_aprire(""), "un programma non e' una cartella")
chat = insieme.ADESSO.set(insieme.Chi("altra"))
ver(not fai(azione="annulla")["ok"], "un'altra chat non disfa le cose di questa")
insieme.ADESSO.reset(chat)
file(DOC / "Casa" / "Contratto Verdolini 2026.pdf")
aperto, simili = F.forse("contratto verdolini 2026")
ver(aperto.endswith("Contratto Verdolini 2026.pdf") and not simili, "un nome che non e' un programma: e' un suo file, e si apre", (aperto, simili))
ver(F.forse("Photoshop 2027") == ("", "") and F.forse("ab") == ("", ""), "quello che non c'e' da nessuna parte non c'e'", F.forse("Photoshop 2027"))
inizio = time.time()
for i in range(1500):
    file(DOC / "tanti" / f"d{i % 30}" / f"nota {i}.txt")
inizio = time.time()
ver("nota 1499" in fai(azione="cerca", cerca="nota 1499")["testo"] and time.time() - inizio < 3, "in mezzo a 1.500 file ci mette poco", time.time() - inizio)
# ---- «2 cartelle, 0 file»: le foto c'erano, un piano piu' sotto (24/12/2026, con un'AI vera: «le cartelle sono vuote»)
for i in range(5):
    file(S / "Foto del lago" / f"IMG_{i}.jpg")
(S / "Cartella vuota").mkdir()
r = fai(azione="elenca", cartella="Desktop")
ver("- Foto del lago/ (5 file)" in r["testo"] and "- Cartella vuota/ (vuota)" in r["testo"], "di ogni cartella dice quanti file ci sono dentro", r)
r = fai(azione="sposta", cartella="Desktop", file=["Foto del lago"], **{"in": "Desktop/Garda"})
r = fai(azione="elenca", cartella="Desktop/Garda")
ver("- Foto del lago/ (5 file)" in r["testo"] and "Dentro c'e': " in r["testo"] and "IMG_3.jpg" in r["testo"], "se dentro c'e' solo una cartella, si vede subito anche quella", r)
r = fai(azione="elenca", cartella="Desktop/Foto del lago")
ver(r["ok"] and "IMG_3.jpg" in r["testo"] and "l'avevi gia' spostato tu in Desktop/Garda" in r["testo"], "quella che ha spostato Jack: ci va da solo, e dice dov'e' (dal 25/12/2026; prima diceva solo dov'era finita)", r)
r = fai(azione="rinomina", cartella="Desktop/Cartella vuota", file=["x.jpg"], nomi=["y"])
ver(not r["ok"] and "li' non c'e' niente" in r["errore"], "in una cartella vuota: «non c'e' niente»", r)
r = fai(azione="copia", cartella="Desktop/Garda", file=["Foto del lago"], **{"in": "Documenti"})
r = fai(azione="annulla") and fai(azione="annulla")
ver((S / "Foto del lago" / "IMG_0.jpg").exists() and fai(azione="elenca", cartella="Desktop/Foto del lago")["ok"], "e tornando indietro e' di nuovo li'", r)
# ---- «sposta» coi nomi nuovi: prima non se ne teneva conto, e Jack raccontava il nome che non c'era (24/12/2026)
file(D / "welcome.txt", "Welcome!")
r = fai(azione="sposta", cartella="Download", file=["welcome.txt"], nomi=["benvenuto"], prova=True, **{"in": "Desktop"})
ver("«welcome.txt» → «benvenuto.txt»" in r["testo"] and (D / "welcome.txt").exists(), "la prova dice il nome nuovo, e non tocca niente", r)
r = fai(azione="sposta", cartella="Download", file=["welcome.txt"], nomi=["benvenuto"], **{"in": "Desktop"})
ver(r["ok"] and (S / "benvenuto.txt").read_text(encoding="utf-8") == "Welcome!" and not (D / "welcome.txt").exists() and "benvenuto.txt" in r["testo"], "spostato e rinominato insieme", r)
fai(azione="annulla")
ver((D / "welcome.txt").exists() and not (S / "benvenuto.txt").exists(), "e si torna indietro in un colpo")
for n in ("uno.txt", "due.txt", "due  spazi.txt"):
    file(D / "Vari" / n, n)
r = fai(azione="copia", cartella="Download/Vari", file=["uno.txt", "due.txt"], nomi=["primo", "secondo.txt"], **{"in": "Desktop/Copie"})
ver(r["ok"] and sorted(x.name for x in (S / "Copie").iterdir()) == ["primo.txt", "secondo.txt"] and (S / "Copie" / "secondo.txt").read_text(encoding="utf-8") == "due.txt", "due copie, ognuna col suo nome", r)
r = fai(azione="sposta", cartella="Download/Vari", file=["*"], nomi=["nuovo"], **{"in": "Desktop/Tutti"})
ver(r["ok"] and r["quanti"] == 3 and (S / "Tutti" / "due  spazi.txt").exists() and "i nomi sono rimasti quelli" in r["testo"], "nomi che non tornano: si spostano e basta, e lo dice", r)
# ---- quello che ha trovato chi ha riletto il codice (25/12/2026)
for nome in ("Copie vecchie", "Doppioni", "Duplicati"):
    cestino.clear()
    file(S / "Prove" / nome / "vecchio.txt", "roba vecchia")
    file(S / "Prove" / "lista A.txt", "uguale", 1000000000), file(S / "Prove" / "lista B.txt", "uguale", 1100000000)
    r = fai(azione="cestina", file=[nome], cartella="Desktop/Prove")
    ver(r["ok"] and cestino == [nome] and (S / "Prove" / "lista A.txt").exists() and (S / "Prove" / "lista B.txt").exists(), f"«butta la cartella {nome}»: quella, e i file uguali restano", (r, cestino))
cestino.clear()
file(S / "Prove" / "Doppioni" / "vecchio.txt", "roba vecchia")
r = fai(azione="cestina", file=["doppioni"], cartella="Desktop/Prove", doppioni=True)
ver(r["ok"] and len(cestino) == 1 and cestino[0].startswith("lista") and (S / "Prove" / "Doppioni").is_dir(), "coi file doppi chiesti davvero, la cartella che si chiama cosi' resta", (r, cestino))
cestino.clear()
for a in ("sito/.git/refs/main", "sito/.git/ORIG_HEAD", "foto1/a.jpg", "foto2/a.jpg"):
    file(DOC / "Progetti" / a, "uguale " + a[:4])
r = fai(azione="cestina", file=["doppioni"], cartella="Documenti/Progetti", doppioni=True)
ver(r["ok"] and cestino == ["a.jpg"] and (DOC / "Progetti/sito/.git/ORIG_HEAD").exists() and "foto" in r["testo"], "dentro una cartella «.git» non si tocca niente, e di ogni file dice in quale cartella sta", (r, cestino))
for detto, vuole in ((r'["Documenti\Casa\nuovo.txt"]', ["Documenti\\Casa\\nuovo.txt"]), ("[a.pdf, b.pdf]", ["a.pdf", "b.pdf"]), ("['l'estate.jpg', 'b.jpg']", ["l'estate.jpg", "b.jpg"]), ("Fattura Verdi S.r.l, gennaio.pdf", ["Fattura Verdi S.r.l, gennaio.pdf"]), ("[Rossi S.p.A, bilancio.pdf]", ["Rossi S.p.A, bilancio.pdf"]), ("a.pdf; b.docx", ["a.pdf", "b.docx"]),
                     ('["Desktop/nota.txt"]', ["Desktop/nota.txt"])):
    ver(F._elenco_di(detto) == vuole, f"un elenco scritto come una parola: {detto}", F._elenco_di(detto))
file(DOC / "Clienti/a.txt", "Gentile signor Rossi,"), file(DOC / "Clienti/b.txt", "Un mazzo di fiori rossi e due paia di guanti rossi.")
r = fai(azione="cambia_testo", cartella="Documenti/Clienti", file=["*"], cerca="Rossi", testo="Bianchi")
ver(r["ok"] and (DOC / "Clienti/b.txt").read_text(encoding="utf-8").startswith("Un mazzo di fiori rossi") and "Bianchi" in (DOC / "Clienti/a.txt").read_text(encoding="utf-8"), "«fiori rossi» non e' il signor Rossi", r)
file(DOC / "spese.txt", "Affitto 480")
r = [fai(azione="cambia_testo", cartella="Documenti", file=["spese.txt"], cerca="Affitto", testo="Affitto casa") for _ in range(2)]
ver((DOC / "spese.txt").read_text(encoding="utf-8") == "Affitto casa 480" and r[1]["ok"] and r[1].get("gia") and r[1]["quanti"] == 0, "la stessa chiamata due volte: la seconda dice che e' gia' cosi'", r)
import docx  # noqa: E402
import io  # noqa: E402
d = docx.Document()
d.add_paragraph("Canone 480 euro " * 50)
f = io.BytesIO()
d.save(f)
rotto = bytearray(f.getvalue())
i = zipfile.ZipFile(io.BytesIO(bytes(rotto))).getinfo("word/document.xml")
da = i.header_offset + 30 + len(i.filename) + 40
rotto[da:da + 8] = b"\x00" * 8
file(DOC / "Misti/buono.txt", "480 euro"), (DOC / "Misti/rotto.docx").write_bytes(bytes(rotto))
r = fai(azione="cambia_testo", cartella="Documenti/Misti", file=["*"], cerca="480 euro", testo="510 euro")
ver(r["ok"] and (DOC / "Misti/buono.txt").read_text(encoding="utf-8") == "510 euro" and "rotto.docx" in r["testo"] and "rovinato" in r["testo"], "un Word rovinato non ferma gli altri, e lo dice", r)
if F.WINDOWS:
    import ctypes  # noqa: E402
    from ctypes import wintypes  # noqa: E402
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateFileW.restype, k32.CreateFileW.argtypes = wintypes.HANDLE, (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
    for n in "ABC":
        file(DOC / "Lettere" / f"{n}.txt", f"Lettera {n}: canone 480 euro")
    r = fai(azione="cambia_testo", cartella="Documenti/Lettere", file=["*.txt"], cerca="480 euro", testo="510 euro")
    aperto = k32.CreateFileW(str(DOC / "Lettere/B.txt"), 0x80000000, 1, None, 3, 0x80, None)   # come lo tiene Word: gli altri lo leggono, e basta
    r1 = fai(azione="annulla")
    k32.CloseHandle(wintypes.HANDLE(aperto))
    r2 = fai(azione="annulla")
    ver(r["quanti"] == 3 and r1["no"] == 1 and "ripeti" in r1["testo"] and r2["ok"] and all("480 euro" in (DOC / f"Lettere/{n}.txt").read_text(encoding="utf-8") for n in "ABC"),
        "«annulla» con un file aperto: gli altri tornano, e ripetendolo torna anche quello", (r1, r2))
    for n in ("IMG_1.jpg", "IMG_1 (1).jpg"):
        ctypes.windll.kernel32.SetFileAttributesW(str(file(IMM / "Nuvola" / n, "foto" * 1000)), 0x1000 | 0x20)
    cestino.clear()
    r = fai(azione="cestina", file=["doppioni"], cartella="Immagini/Nuvola", doppioni=True)
    ver(r["ok"] and not cestino and "OneDrive" in r["testo"], "i file che stanno solo su OneDrive: dice che non li ha confrontati", (r, cestino))
# i dati di una chiamata, scritti come capita (25/12/2026): con un numero al posto di un nome cadeva tutto, e un elenco finiva nel file come «['pane', 'latte']»
for testo, voluto in ((["pane", "latte"], "pane\nlatte"), ({"1": "pane", "2": "latte"}, "pane\nlatte"), ({"Nome": "Anna", "Tel": 333}, "Nome: Anna\nTel: 333"), ([["pane"], ["latte", 2]], "pane\nlatte\n2")):
    r = fai(azione="scrivi", file=["lista strana.txt"], cartella="Documenti", testo=testo)
    ver(r["ok"] and (DOC / "lista strana.txt").read_text("utf-8").splitlines() == voluto.splitlines(), f"il testo {testo} sono righe", r)
    (DOC / "lista strana.txt").unlink(missing_ok=True)
for azione in ("cestina", "ripristina", "sposta", "copia", "rinomina", "leggi", "scrivi", "cambia_testo", "comprimi"):
    for strano in (5, True, {"nome": 7}, [None], [[]], [{"a": 1}]):
        r = fai(azione=azione, file=strano, testo="x", cerca="y", nomi=5, **{"in": 9})
        if "ok" not in r or r["ok"] and azione not in ("ripristina", "scrivi", "annulla"):
            ver(False, f"{azione} con «file»: {strano} risponde senza cadere", r)
ver(True, "un numero, un vero/falso o un elenco vuoto al posto del nome: risponde, non cade")
shutil.rmtree(BASE, ignore_errors=True)
print("TUTTO OK" if all(esiti) else "CI SONO ERRORI")
sys.exit(0 if all(esiti) else 1)
