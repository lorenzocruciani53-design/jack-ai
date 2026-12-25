"""Spostare, rinominare e buttare i file senza perderne mai uno (app/mani_file.py e i casi strani di app/file_pc.py, 24/12/2026). In una casa finta: quella vera non si tocca.

    python tests/test_mani_file.py
"""
import errno
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import time
import zipfile

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp())
BASE = pathlib.Path(tempfile.mkdtemp(prefix="mani_finte_")).resolve()

from app import file_pc as F, mani_file as M, pc_strumenti  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:700]}"))


def file(p, testo="x", quando=None):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(testo, encoding="utf-8")
    if quando:
        os.utime(p, (quando, quando))
    return p


def dentro(d):
    return {x.relative_to(d).as_posix(): x.read_text(encoding="utf-8") for x in sorted(d.rglob("*")) if x.is_file()}


def no(fun, *a):
    try:
        fun(*a)
    except OSError as exc:
        return exc
    return None


def collega(da, verso):
    """Un collegamento a una cartella: su Windows una giunzione, come quelle di OneDrive (per farla non servono permessi)."""
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(da), str(verso)], capture_output=True, check=True)
    else:
        os.symlink(verso, da, target_is_directory=True)


# ---- mai sopra un altro
B = BASE / "uno"
a, b = file(B / "a.txt", "A"), file(B / "d" / "a.txt", "B")
ver(isinstance(no(M.rinomina, a, b), FileExistsError) and dentro(B) == {"a.txt": "A", "d/a.txt": "B"}, "un nome gia' preso non si prende, e non cambia niente", dentro(B))
M.rinomina(a, B / "A.TXT")
ver([x.name for x in B.iterdir() if x.is_file()] == ["A.TXT"], "le maiuscole di uno stesso file si cambiano", list(B.iterdir()))
dove, _ = M.sposta(B / "A.TXT", B / "d" / "a.txt")
ver(dove.name == "a (2).txt" and dentro(B) == {"d/a.txt": "B", "d/a (2).txt": "A"}, "se il nome c'e' gia' ne prende un altro", dentro(B))
vero_libero, volte = M.libero, []
M.libero = lambda p, presi=(), cartella=None: p if not volte.append(1) and len(volte) == 1 else vero_libero(p, presi, cartella)   # la prima volta sembrava libero
dove, _ = M.sposta(file(B / "a.txt", "arrivato dopo"), B / "d" / "a.txt")
M.libero = vero_libero
ver(dove.name == "a (3).txt" and dentro(B / "d")["a.txt"] == "B" and len(volte) == 2, "preso proprio in quell'attimo da un altro: non lo copre", (dentro(B), volte))
ver([M.libero(B / "d" / n, cartella=c).name for n, c in (("a.txt", None), ("a (2).txt", None), ("nuovo.txt", None), ("Dott.Rossi", True))] == ["a (4).txt", "a (4).txt", "nuovo.txt", "Dott.Rossi"], "i nomi liberi")

N = 150
for i in range(N):
    file(BASE / "p" / f"IMG_{i}.jpg", f"p{i}"), file(BASE / "q" / f"IMG_{i}.jpg", f"q{i}")
(BASE / "insieme").mkdir()
fili = [threading.Thread(target=lambda da=da: [M.sposta(x, BASE / "insieme" / x.name) for x in sorted((BASE / da).iterdir())]) for da in "pq"]
[x.start() for x in fili], [x.join() for x in fili]
ver(len(set(dentro(BASE / "insieme").values())) == 2 * N, "due chat che spostano nella stessa cartella foto con lo stesso nome: ci sono tutte", len(set(dentro(BASE / "insieme").values())))

# ---- su un altro disco (finto): prima la copia intera, poi via l'originale
vera_rinomina, vera_copia = M.rinomina, M.shutil.copy2


def altro(da, a):
    if ("chiavetta" in str(da)) != ("chiavetta" in str(a)):
        raise OSError(errno.EXDEV, "un altro disco", str(da))
    vera_rinomina(da, a)


M.rinomina = altro
C = BASE / "chiavetta"
C.mkdir()
for i in range(4):
    file(BASE / "Sito" / "pagine" / f"{i}.txt", str(i))
os.chmod(BASE / "Sito" / "pagine" / "1.txt", 0o444)
dove, nota = M.sposta(BASE / "Sito", C / "Sito")
ver(len(dentro(C / "Sito")) == 4 and not (BASE / "Sito").exists() and not nota and [x.name for x in C.iterdir()] == ["Sito"], "tutta di la', anche coi file di sola lettura, e niente di mezzo", (nota, list(C.iterdir())))
for i in range(4):
    file(BASE / "Tre" / f"{i}.txt", str(i))


def bloccata(da, a, **k):
    if str(da).endswith("2.txt"):
        raise PermissionError(errno.EACCES, "bloccato", str(da))
    return vera_copia(da, a, **k)


M.shutil.copy2 = bloccata
sbaglio = no(M.sposta, BASE / "Tre", C / "Tre")
ver(sbaglio and "2.txt" in str(sbaglio.filename) and len(dentro(BASE / "Tre")) == 4 and not (C / "Tre").exists() and [x.name for x in C.iterdir()] == ["Sito"], "uno non si lascia copiare: resta tutto dov'era, intero", (sbaglio, dentro(BASE / "Tre")))
dove, mancati = M.copia(BASE / "Tre", BASE / "Quattro")
ver(len(dentro(dove)) == 3 and [pathlib.Path(e.filename).name for e in mancati] == ["2.txt"], "copiando si dice quale manca", (dentro(dove), mancati))


def pieno(_da, _a, **_k):
    raise OSError(errno.ENOSPC, "pieno")


M.shutil.copy2 = pieno
sbaglio = no(M.sposta, BASE / "Tre", C / "Tre")
ver(sbaglio and sbaglio.errno == errno.ENOSPC and len(dentro(BASE / "Tre")) == 4 and [x.name for x in C.iterdir()] == ["Sito"], "la chiavetta e' piena: niente a meta'", sbaglio)
M.shutil.copy2, M.rinomina = vera_copia, vera_rinomina

# ---- i collegamenti a un'altra cartella
VERA = BASE / "Clienti" / "Lavoro"
file(VERA / "contratto.txt", "vero")
collega(BASE / "Lavoro", VERA)
ver(M.collegamento(BASE / "Lavoro") and not M.collegamento(VERA) and M.senza_seguire(BASE / "Lavoro").name == "Lavoro", "un collegamento si riconosce")
(BASE / "altrove").mkdir()
M.sposta(BASE / "Lavoro", BASE / "altrove" / "Lavoro")
ver(M.collegamento(BASE / "altrove" / "Lavoro") and dentro(VERA) == {"contratto.txt": "vero"}, "si sposta il collegamento, non la cartella vera")
file(BASE / "Progetto" / "a.txt", "a")
collega(BASE / "Progetto" / "foto", VERA)
ver([x.name for x in M.tutti(BASE / "Progetto")] == ["a.txt"] and set(dentro(M.copia(BASE / "Progetto", BASE / "Copia")[0])) == {"a.txt"}, "guardando o copiando una cartella non si va nelle altre")
M.butta(BASE / "altrove" / "Lavoro")
ver(not os.path.lexists(BASE / "altrove" / "Lavoro") and dentro(VERA) == {"contratto.txt": "vero"}, "buttare il collegamento lascia la cartella vera")
M.butta(BASE / "Progetto")
ver(dentro(VERA) == {"contratto.txt": "vero"} and not (BASE / "Progetto").exists(), "anche quando sta dentro una cartella che si butta")

if os.name == "nt":   # un file aperto: Windows dice di no, e deve restare tutto insieme
    for i in range(3):
        file(BASE / "Aperta" / f"{i}.txt", str(i))
    with open(BASE / "Aperta" / "1.txt", "r+"):
        sbaglio = no(M.sposta, BASE / "Aperta", BASE / "altrove" / "Aperta")
        ver(sbaglio and len(dentro(BASE / "Aperta")) == 3 and not (BASE / "altrove" / "Aperta").exists(), "con un file aperto dentro, la cartella resta intera dov'era", sbaglio)
        ver(M.chi_lo_usa(BASE / "Aperta") and M.chi_lo_usa(BASE / "Aperta" / "1.txt") and not M.chi_lo_usa(BASE / "Aperta" / "2.txt"), "e si sa quale programma lo tiene aperto", M.chi_lo_usa(BASE / "Aperta"))
    ver(M.senza_cestino(pathlib.Path(r"\\nas\foto\a.jpg")) and not M.senza_cestino(BASE), "una cartella di rete non ha il cestino")

# ==== quello che chiede l'utente, coi casi strani
CASA = BASE / "Mario"
S, D, DOC, IMM = CASA / "Desktop", CASA / "Downloads", CASA / "Documents", CASA / "Pictures"
for d in (S, D, DOC, IMM):
    d.mkdir(parents=True)
F.Path.home = staticmethod(lambda: CASA)
pc_strumenti.Path.home = F.Path.home
vere_di_sistema, pc_strumenti._di_sistema = pc_strumenti._di_sistema, lambda p: p != BASE and BASE not in p.parents and vere_di_sistema(p)
F._VERE.update(desktop=S, download=D, documenti=DOC, immagini=IMM)
from app import cestino  # noqa: E402
cestino.WINDOWS, cestino.SU_MAC, cestino._CESTINI = False, False, []   # il Cestino vero di questo computer non si legge
CESTINO = BASE / "cestino"
CESTINO.mkdir()
F._nel_cestino = lambda p: os.rename(p, M.libero(CESTINO / p.name))


def fai(**a):
    assert all(BASE in p.parents for p in F.cartelle().values())
    return F.esegui(a)


for vecchio, nuovo, finito in (("scan1.pdf", "Contratto via G.Verdi", "Contratto via G.Verdi.pdf"), ("img2.jpg", "Verbale n.12B", "Verbale n.12B.jpg"), ("ok.pdf", "Contratto Verdolini.pdf", "Contratto Verdolini.pdf")):
    file(D / vecchio, vecchio)
    r = fai(azione="rinomina", cartella="Download", file=[vecchio], nomi=[nuovo])
    ver(r["ok"] and (D / finito).is_file(), f"«{nuovo}»: resta il documento che era", (r, list(D.iterdir())))
fai(azione="rinomina", cartella="Download", file=["Contratto Verdolini.pdf"], nomi=["contratto verdolini"])
r = fai(azione="annulla")
ver(r["ok"] and "Contratto Verdolini.pdf" in [x.name for x in D.iterdir()], "anche un cambio di sole maiuscole si annulla", (r, [x.name for x in D.iterdir()]))

file(D / "relazione.txt", "la vecchia")
fai(azione="sposta", file=["relazione.txt"], cartella="Download", **{"in": "Documenti"})
file(D / "relazione.txt", "una nuova, scaricata dopo")
r = fai(azione="annulla")
ver(r["ok"] and (D / "relazione.txt").read_text() == "una nuova, scaricata dopo" and (D / "relazione (2).txt").read_text() == "la vecchia" and "relazione (2).txt" in r["testo"],
    "annullando, se il posto e' stato preso da un altro si dice con che nome torna", r)

file(DOC / "lista clienti.txt", "vent'anni di clienti")
fai(azione="scrivi", file=["Documenti/lista clienti.txt"], testo="versione corta", sostituisci=True)
r = fai(azione="annulla")
ver(r["ok"] and (DOC / "lista clienti.txt").read_text() == "vent'anni di clienti", "un file riscritto torna quello di prima", r)

file(S / "F" / "IMG_1.jpg", "1"), file(S / "F" / "IMG_2.jpg", "2")
fai(azione="rinomina", cartella="Desktop/F", file=["*.jpg"], nomi=["Mare {n}"])
F._FATTI.clear(), F._LETTI.clear()   # Jack si e' riavviato
r = fai(azione="annulla")
ver(r["ok"] and set(dentro(S / "F")) == {"IMG_1.jpg", "IMG_2.jpg"}, "si torna indietro anche dopo che Jack si e' riavviato", r)

file(S / "bozza.txt", "b")
r = fai(azione="sposta", file=["bozza.txt"], cartella="Desktop", **{"in": "Documenti/contratto nuovo.txt"})
ver(r["ok"] and (DOC / "contratto nuovo.txt").is_file() and not (DOC / "contratto nuovo.txt").is_dir(), "«in» con un nome di file: lo sposta e lo chiama cosi'", (r, [x.name for x in DOC.iterdir()]))

collega(S / "Lavoro", VERA)
r = fai(azione="cestina", file=["Lavoro"], cartella="Desktop")
solo_lui = "collegamento" in r["testo"] and "Lavoro" not in [x.name for x in CESTINO.iterdir()] if os.name == "nt" else os.path.islink(CESTINO / "Lavoro")   # altrove nel cestino ci va il collegamento
ver(r["ok"] and solo_lui and not os.path.lexists(S / "Lavoro") and dentro(VERA) == {"contratto.txt": "vero"},
    "«togli Lavoro dal desktop»: via il collegamento, la cartella vera resta", r)
file(DOC / "Progetto" / "a.txt", "a")
collega(DOC / "Progetto" / "foto", VERA)
r = fai(azione="comprimi", file=["Progetto"], cartella="Documenti")
with zipfile.ZipFile(DOC / "Progetto.zip") as z:
    ver(r["ok"] and z.namelist() == ["Progetto/a.txt"] and "foto" in r["testo"], "nello zip non finiscono altre cartelle, e lo dice", (r, z.namelist()))

# la domanda «ne butto tre?», e intanto ne arriva un quarto: si fa su quelli che l'utente ha visto
for i in range(3):
    file(D / f"vecchio {i}.log", "x")
prova = fai(azione="cestina", file=["*.log"], cartella="Download", prova=True)
file(D / "vecchio nuovo.log", "arrivato adesso")
r = fai(azione="cestina", file=["*.log"], cartella="Download", come_prova=prova.get("come_prova"))
ver(prova.get("come_prova") and r["ok"] and [x.name for x in D.glob("*.log")] == ["vecchio nuovo.log"], "si buttano quelli della domanda, non quello arrivato dopo", (prova, r))

if os.name == "nt":
    for n in ("a.jpg", "b.jpg", "c.jpg"):
        file(S / "G" / n, n)
    with open(S / "G" / "c.jpg", "rb"):
        r = fai(azione="rinomina", cartella="Desktop/G", file=["*.jpg"], nomi=["Gita {n}"])
    ver(not r["ok"] and "«c.jpg»" in r["errore"] and "aperto in" in r["errore"] and set(dentro(S / "G")) == {"a.jpg", "b.jpg", "c.jpg"}, "uno e' aperto: nessuno cambia nome, e si dice quale chiudere", r)
    for t in ("D:/Program Files/Contabilita/app.exe", "D:/Programmi/X/x.dll", "C:/Windows.old/System32/a.dll"):
        try:
            F._si_puo(pathlib.Path(t), True)
            ver(False, f"{t} non si sposta")
        except Exception:  # noqa: BLE001
            ver(True, f"{t} non si sposta")

# ---- il disco si riempie a meta' (24/12/2026: un diario di 18 KB ne restava di 4, e Jack diceva «non ho scritto niente»)
DOC = F.cartelle()["documenti"]
vera_scrittura, pieno = pathlib.Path.write_bytes, OSError(errno.ENOSPC, "No space left on device")


class Pieno:
    """Da qui in poi il disco e' pieno: di ogni file si scrive solo la prima meta'."""

    def __enter__(self):
        def meta(p, dati):
            vera_scrittura(p, dati[:len(dati) // 2])
            raise pieno

        def apri(p, come="r", *a, **k):
            f = open(p, come, *a, **k)
            if "a" not in come:
                return f

            class Mezzo:
                def __enter__(self):
                    return self

                def write(self, dati):
                    f.write(dati[:len(dati) // 2])

                def __exit__(self, *_):
                    f.close()
                    raise pieno
            return Mezzo()
        pathlib.Path.write_bytes, F.open = meta, apri

    def __exit__(self, *_):
        pathlib.Path.write_bytes = vera_scrittura
        del F.open


VECCHIO = ("".join(f"{i} dicembre: è andato tutto bene, perché sì\r\n" for i in range(400))).encode("cp1252")
diario = DOC / "diario.txt"
diario.write_bytes(VECCHIO)
RIGA = {"azione": "scrivi", "file": ["Documenti/diario.txt"], "in_fondo": True}
with Pieno():
    r = F.esegui({**RIGA, "testo": "→ una freccia, che il file vecchio non sa scrivere"})
ver(not r["ok"] and "abbastanza spazio" in r["errore"] and "Non ho scritto niente" in r["errore"] and diario.read_bytes() == VECCHIO, "disco pieno mentre lo riscrive tutto: il diario e' ancora intero", (r, diario.stat().st_size, len(VECCHIO)))
with Pieno():
    r = F.esegui({**RIGA, "testo": "una riga normale"})
ver(not r["ok"] and "Non ho scritto niente" in r["errore"] and diario.read_bytes() == VECCHIO, "disco pieno a meta' della riga: il pezzo rimasto si toglie", (r, diario.stat().st_size))
r = F.esegui({**RIGA, "testo": "→ una freccia"})
ver(r["ok"] and diario.read_bytes().decode("utf-8").endswith("perché sì\r\n→ una freccia\r\n"), "quando c'e' posto la riga entra, con le lettere accentate giuste", r)
r = F.esegui({"azione": "annulla"})
ver(r["ok"] and diario.read_bytes() == VECCHIO, "e «annulla» lo rimette byte per byte, alfabeto compreso", (r, diario.read_bytes()[-60:]))
F.esegui({**RIGA, "testo": "→ una freccia"})
F._FATTI[""][-1].pop("vecchio")   # Jack e' ripartito: quello di prima non lo ha piu' in mano
r = F.esegui({"azione": "annulla"})
ver(r["ok"] and "UTF-8" in r["testo"] and diario.read_bytes().decode("utf-8") == VECCHIO.decode("cp1252"), "dopo un riavvio tornano le parole, e lo dice", r)
lista = file(DOC / "lista.txt", "pane\nlatte\n")
with Pieno():
    r = F.esegui({"azione": "scrivi", "file": ["Documenti/lista.txt"], "testo": "lista nuova, molto piu' lunga di quella di prima", "sostituisci": True})
ver(not r["ok"] and "Non ho scritto niente" in r["errore"] and lista.read_text(encoding="utf-8") == "pane\nlatte\n", "sostituirne uno col disco pieno: quello di prima non e' nemmeno finito nel cestino", (r, sorted(x.name for x in DOC.iterdir())))
with Pieno():
    r = F.esegui({"azione": "scrivi", "file": ["Documenti/Nuovi/spesa.txt"], "testo": "uova, farina e zucchero"})
ver(not r["ok"] and not (DOC / "Nuovi").exists() and not list(DOC.rglob("*.jack")), "e uno nuovo non resta a meta', nemmeno la sua cartella", (r, sorted(x.name for x in DOC.iterdir())))
cambiato = file(DOC / "vivo.txt", "prima")
try:
    M.riscrivi(cambiato, b"nuovo", era=b"un altro ancora")
    ver(False, "se nel frattempo ci ha scritto un altro non si tocca")
except OSError:
    ver(cambiato.read_text(encoding="utf-8") == "prima", "se nel frattempo ci ha scritto un altro non si tocca")
M.riscrivi(cambiato, b"nuovo", era=b"prima")
ver(cambiato.read_bytes() == b"nuovo", "se no si'")
# ---- solo le maiuscole: su Windows e Mac «a.txt» e «A.txt» sono lo stesso file, e diventava «A (2).txt»
file(DOC / "a.txt", "io")
r = F.esegui({"azione": "sposta", "file": ["Documenti/a.txt"], "nomi": ["A.txt"], "in": "Documenti"})
ver(r["ok"] and [x.name for x in DOC.iterdir() if x.name.lower().startswith("a")] == ["A.txt"] and "c'era gia'" not in r["testo"], "«a.txt» diventa «A.txt»", (r, sorted(x.name for x in DOC.iterdir())))
F.esegui({"azione": "annulla"})
ver([x.name for x in DOC.iterdir() if x.name.lower().startswith("a")] == ["a.txt"], "e torna «a.txt»", sorted(x.name for x in DOC.iterdir()))
# ---- l'utente ha detto di si' a «a.txt» → «primo.txt»: vale anche se l'altro file era gia' al suo posto, o nel frattempo e' sparito
SCRIVANIA, SCARICATI = F.cartelle()["desktop"], F.cartelle()["download"]
file(SCARICATI / "uno.txt", "1"), file(SCRIVANIA / "secondo.txt", "2")
chiesto = {"azione": "sposta", "file": ["Download/uno.txt", "Desktop/secondo.txt"], "nomi": ["primo", "secondo"], "in": "Desktop"}
prova = F.esegui({**chiesto, "prova": True})
r = F.esegui({**chiesto, "come_prova": prova["come_prova"]})
ver("«uno.txt» → «primo.txt»" in prova["testo"] and (SCRIVANIA / "primo.txt").exists() and not (SCRIVANIA / "uno.txt").exists(), "si fa proprio quello che ha letto", (prova, r))
file(SCARICATI / "x.txt", "x"), file(SCARICATI / "y.txt", "y"), file(SCARICATI / "z.txt", "z")
chiesto = {"azione": "sposta", "cartella": "Download", "file": ["x.txt", "y.txt", "z.txt"], "nomi": ["xx", "yy", "zz"], "in": "Desktop"}
prova = F.esegui({**chiesto, "prova": True})
(SCARICATI / "x.txt").unlink()
r = F.esegui({**chiesto, "come_prova": prova["come_prova"]})
ver((SCRIVANIA / "yy.txt").read_text(encoding="utf-8") == "y" and (SCRIVANIA / "zz.txt").read_text(encoding="utf-8") == "z" and not (SCRIVANIA / "xx.txt").exists(), "e i nomi non scorrono se uno sparisce", (r, dentro(SCRIVANIA)))
# ---- due chat che copiano le stesse cose nello stesso momento non si scrivono addosso
file(SCARICATI / "grande.txt", "g" * 3_000_000)
fatte = []
fili = [threading.Thread(target=lambda: fatte.append(F.esegui({"azione": "copia", "file": ["Download/grande.txt"], "in": "Desktop/Copie"}))) for _ in range(4)]
[x.start() for x in fili], [x.join() for x in fili]
ver(all(r["ok"] for r in fatte) and sorted(x.stat().st_size for x in (SCRIVANIA / "Copie").iterdir()) == [3_000_000] * 4, "quattro copie insieme, tutte intere", (fatte, [x.name for x in (SCRIVANIA / "Copie").iterdir()]))
# ---- le chiavi e le password: «leggi» non le tocca, e nemmeno la ricerca dentro i documenti
file(DOC / "progetto" / "credentials.json", '{"nota": "wifi della casa al mare"}'), file(DOC / "appunti casa.txt", "wifi della casa al mare: chiedere a Pia")
r = F.esegui({"azione": "cerca", "cerca": "wifi mare"})
ver("chiedere a Pia" in r["testo"] and "credentials.json" not in r["testo"], "una riga di «credentials.json» non esce", r)
# ---- «l'ultimo che ho scaricato»: una foto del 2019 arrivata adesso
from PIL import Image  # noqa: E402
vecchia = Image.Exif()
vecchia[0x0132] = "2019:06:12 10:00:00"
for n in ("bolletta.pdf", "listino.pdf"):
    file(SCARICATI / n, "x", 1_700_000_000)
time.sleep(0.1)
Image.new("RGB", (40, 30), "red").save(SCARICATI / "IMG_2041.jpg", exif=vecchia)
r = F.esegui({"azione": "elenca", "cartella": "Download"})
ver("L'ultimo arrivato o cambiato: IMG_2041.jpg" in r["testo"] and "12/06/2019" not in r["testo"], "nei Download conta quando e' arrivata", r["testo"])

ver(not [x for x in BASE.rglob("*") if x.name.endswith(".jack")], "nessuna copia a meta' rimasta in giro")
# l'elenco dei file scritto dall'AI come una parola sola (25/12/2026: «Non trovo «["C:\Users…"]»», 25 volte di fila)
for detto, voglio in (('["m-035.pdf"]', ["m-035.pdf"]), (r'["C:\Users\x\m-035.pdf"]', [r"C:\Users\x\m-035.pdf"]), (r'["C:\\Users\\x\\m-035.pdf"]', [r"C:\Users\x\m-035.pdf"]),
                      (r'["C:\temp\nuovo.pdf", "b.pdf"]', [r"C:\temp\nuovo.pdf", "b.pdf"]), ("['a.pdf', 'l'asilo.pdf']", ["a.pdf", "l'asilo.pdf"]), ("[gatto.jpg]", ["gatto.jpg"]),
                      ("[bozza] lettera.docx", ["[bozza] lettera.docx"]), ("[bozze]", ["[bozze]"]), (["a", "b"], ["a", "b"]), (None, []), ("", [])):
    ver(F._elenco_di(detto) == voglio, f"l'elenco si capisce: {detto}", F._elenco_di(detto))
for x in (BASE / "Copia", BASE / "chiavetta", BASE):
    M.butta(x)
ver(not BASE.exists(), "e la casa finta si butta")
print("TUTTO OK" if all(esiti) else "CI SONO ERRORI")
sys.exit(0 if all(esiti) else 1)
