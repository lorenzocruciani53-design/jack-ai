"""Il Cestino (25/12/2026): «ho buttato per sbaglio la ricetta, rimettila al suo posto». In una casa finta e con cestini finti, nei tre modi in cui li fanno Windows, Linux e i Mac.

    python tests/test_cestino.py
"""
import base64
import io
import os
import pathlib
import struct
import sys
import tempfile
import time
import zipfile
from datetime import datetime
from urllib.parse import quote

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp())
BASE = pathlib.Path(tempfile.mkdtemp(prefix="casa_finta_")).resolve()

from app import cestino as C, file_pc as F, lavoro_pc as L, pc_strumenti, pronti_file as P  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:900]}"))


CASA = BASE / "Mario"
S, D, DOC = CASA / "Desktop", CASA / "Download", CASA / "Documenti"
for d in (S, D, DOC):
    d.mkdir(parents=True)
F.Path.home = staticmethod(lambda: CASA)
pc_strumenti.Path.home = F.Path.home
vere_di_sistema, pc_strumenti._di_sistema = pc_strumenti._di_sistema, lambda p: p != BASE and BASE not in p.parents and vere_di_sistema(p)
F._VERE.update(desktop=S, download=D, documenti=DOC)
fai = lambda **a: F.esegui(a)  # noqa: E731
ADESSO, conta = time.time(), [0]


# Provato su Linux, il Cestino di Windows ha lo stesso i suoi percorsi: «C:\\tmp\\…» nella nota, che qui e' «/tmp/…»
SU_NT = os.name == "nt"
di_windows = lambda p: str(p) if SU_NT else "C:" + str(p).replace("/", "\\")  # noqa: E731
if not SU_NT:
    vera_da_dove = C._da_dove
    C._da_dove = lambda dati: (lambda v: v and (v[0][2:].replace("\\", "/"), *v[1:]))(vera_da_dove(dati))


# ---- i tre cestini, scritti come li scrive il sistema
class Windows:
    nome, dove = "Windows", BASE / "$Recycle.Bin" / "S-1-5-21-1"

    @staticmethod
    def cestini():
        return [Windows.dove]

    @staticmethod
    def butta(p, quando=None, formato=2):
        conta[0] += 1
        codice = f"{conta[0]:06X}" + ("" if p.is_dir() else p.suffix)
        r, i = Windows.dove / f"$R{codice}", Windows.dove / f"$I{codice}"
        t, peso, era = quando or time.time(), p.stat().st_size, di_windows(p)
        os.rename(p, r)
        testa = struct.pack("<qqq", formato, peso, int((t + 11_644_473_600) * 1e7))
        i.write_bytes(testa + (struct.pack("<i", len(era) + 1) + (era + "\0").encode("utf-16-le") if formato == 2 else (era + "\0").encode("utf-16-le").ljust(520, b"\0")))
        os.utime(i, (t, t))


class Linux:
    nome, dove = "Linux", BASE / "Trash"

    @staticmethod
    def cestini():
        return [(Linux.dove, pathlib.Path("/") if os.name != "nt" else pathlib.Path(BASE.anchor))]

    @staticmethod
    def butta(p, quando=None, formato=2):
        conta[0] += 1
        t = quando or time.time()
        nome = f"{p.stem}.{conta[0]}{p.suffix}"
        era = quote(str(p).replace("\\", "/"), safe="/:")
        os.rename(p, Linux.dove / "files" / nome)
        i = Linux.dove / "info" / f"{nome}.trashinfo"
        i.write_text(f"[Trash Info]\nPath={era}\nDeletionDate={datetime.fromtimestamp(t).isoformat(timespec='seconds')}\n", encoding="utf-8")
        os.utime(i, (t, t))


class Mac:
    nome, dove, scritti = "Mac", BASE / ".Trash", {}

    @staticmethod
    def cestini():
        return [Mac.dove]

    @staticmethod
    def butta(p, quando=None, formato=2):
        nome = p.name if not (Mac.dove / p.name).exists() else f"{p.stem} {datetime.now():%H.%M.%S}-{len(Mac.scritti)}{p.suffix}"
        davanti = "System/Volumes/Data/" if len(Mac.scritti) % 2 else ""   # il Finder di oggi lo scrive cosi', e la prova coi percorsi semplici non se n'era accorta (25/12/2026)
        Mac.scritti[nome] = (davanti + str(p.parent).replace("\\", "/").lstrip("/") + "/", p.name)
        os.rename(p, Mac.dove / nome)
        Mac.scrivi_ds()
        return nome

    @staticmethod
    def scrivi_ds():
        testo = lambda t: struct.pack(">I", len(t)) + t.encode("utf-16-be")  # noqa: E731
        (Mac.dove / ".DS_Store").write_bytes(b"\0\0\0\x01Bud1" + b"\x07" * 40 + b"".join(testo(n) + b"ptbLustr" + testo(da) + testo(n) + b"ptbNustr" + testo(prima) for n, (da, prima) in Mac.scritti.items()) + b"\0" * 64)


def file(p, testo="x"):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(testo, encoding="utf-8")
    return p


RICETTA = "Lasagne della nonna\n800 g di ragù\n"
for che in (Windows, Linux, Mac):
    print(f"---- {che.nome}")
    C.WINDOWS, C.SU_MAC, C._CESTINI, C._RADICE = che is Windows, che is Mac, che.cestini(), "" if os.name == "nt" else "/"
    F._nel_cestino = lambda p, che=che: che.butta(p)
    r = fai(azione="ripristina")
    ver(r["ok"] and "niente" in r["testo"], "un cestino che non e' mai stato usato e' vuoto, non un errore", r)
    (che.dove / "files").mkdir(parents=True) if che is Linux else che.dove.mkdir(parents=True)
    (che.dove / "info").mkdir(parents=True, exist_ok=True) if che is Linux else None
    for n, testo, dove in (("lista vecchia.txt", "pane", S), ("ricetta tiramisù.txt", "savoiardi", S), ("ricetta lasagne.txt", RICETTA, S)):
        che.butta(file(dove / n, testo), ADESSO - 600 + conta[0])

    r = fai(azione="cerca", cerca="ricetta lasagne")
    ver(r["ok"] and "NEL CESTINO" in r["testo"] and "«ricetta lasagne.txt»" in r["testo"] and "tiramis" not in r["testo"] and '"ripristina"' in r["testo"], "cercandolo nelle cartelle si viene a sapere che e' nel Cestino", r)
    r = fai(azione="elenca", cartella="Cestino")
    ver(r["ok"] and "Nel Cestino: 3" in r["testo"] and "stava in Desktop" in r["testo"] and all(n in r["testo"] for n in ("lista vecchia.txt", "ricetta tiramisù.txt", "ricetta lasagne.txt")), "si vede che cosa c'e' dentro, e da dove veniva", r)
    r = fai(azione="cerca", cartella="il cestino", cerca="tiramisu")
    ver(r["ok"] and "«ricetta tiramisù.txt»" in r["testo"] and "lasagne" not in r["testo"], "o solo quello che si cerca", r)
    r = fai(azione="ripristina", file=["ricetta delle lasagne"], prova=True)
    ver(r["ok"] and r.get("prova") and "«ricetta lasagne.txt» in Desktop" in r["testo"] and not (S / "ricetta lasagne.txt").exists(), "la prova dice che cosa tornerebbe, e non tocca niente", r)
    r = fai(azione="ripristina", file=["ricetta delle lasagne"])
    ver(r["ok"] and r["quanti"] == 1 and (S / "ricetta lasagne.txt").read_text("utf-8") == RICETTA and sorted(x.name for x in S.iterdir()) == ["ricetta lasagne.txt"], "torna sul desktop col suo nome, e gli altri due restano nel Cestino", (r, list(S.iterdir())))
    ver("in Desktop" in r["testo"] and "rimasto li' (2)" in r["testo"], "e lo racconta con quello che resta", r)
    r = fai(azione="elenca", cartella="Cestino")
    ver("Nel Cestino: 2" in r["testo"] and "lasagne" not in r["testo"], "nel Cestino non risulta piu'", r)

    r = fai(azione="ripristina", file=["ricetta"])
    ver(r["quanti"] == 1 and (S / "ricetta tiramisù.txt").exists(), "una parola sola basta, se ce n'e' uno solo", r)
    che.butta(S / "ricetta tiramisù.txt")
    che.butta(S / "ricetta lasagne.txt")
    r = fai(azione="ripristina", file="ricetta")
    ver(r["ok"] and r["testo"].startswith("NON FATTO") and "tiramis" in r["testo"] and "lasagne" in r["testo"] and not list(S.iterdir()), "se possono essere due dice quali, e non ne sceglie una a caso", (r, list(S.iterdir())))
    r = fai(azione="ripristina", file=["bolletta gas"])
    ver(not r["ok"] and "non c'e'" in r["errore"] and "lista vecchia.txt" in r["errore"], "se non c'e' lo dice, e dice che cosa c'e'", r)

    file(S / "ricetta lasagne.txt", "quella nuova")
    r = fai(azione="ripristina", file=["Desktop/ricetta lasagne.txt"])
    ver(r["quanti"] == 1 and (S / "ricetta lasagne.txt").read_text("utf-8") == "quella nuova" and (S / "ricetta lasagne (2).txt").read_text("utf-8") == RICETTA and "si chiama «ricetta lasagne (2).txt»" in r["testo"],
        "se il suo posto l'ha preso un altro file non lo sovrascrive", (r, list(S.iterdir())))
    r = fai(azione="annulla")
    ver(r["ok"] and not (S / "ricetta lasagne (2).txt").exists() and (S / "ricetta lasagne.txt").exists(), "e «annulla» la ributta nel Cestino", r)
    (S / "ricetta lasagne.txt").unlink()

    # lo stesso file buttato due volte: torna l'ultimo
    che.butta(file(D / "conti.txt", "vecchi"), ADESSO - 5000)
    che.butta(file(D / "conti.txt", "nuovi"), ADESSO - 10)
    r = fai(azione="ripristina", file=["conti.txt"])
    ver(r["quanti"] == 1 and (che is Mac or (D / "conti.txt").read_text("utf-8") == "nuovi"), "dello stesso file buttato due volte torna l'ultimo", r)
    (D / "conti.txt").unlink()

    # una cartella intera, e la sua che non c'e' piu'
    file(DOC / "Casa" / "Ricette" / "a.txt", "a")
    file(DOC / "Casa" / "Ricette" / "b.txt", "b")
    che.butta(DOC / "Casa" / "Ricette")
    (DOC / "Casa").rmdir()
    r = fai(azione="ripristina", file=["Ricette"], **{"in": "Documenti"})
    ver(r["quanti"] == 1 and (DOC / "Casa" / "Ricette" / "b.txt").exists(), "una cartella torna con tutto quello che aveva dentro, dov'era davvero", (r, list(DOC.rglob("*"))))
    che.butta(DOC / "Casa" / "Ricette")
    r = fai(azione="ripristina", file=["Ricette"], **{"in": "Download"})
    ver(r["quanti"] == 1 and (D / "Ricette" / "a.txt").exists(), "o in un'altra cartella, se l'ha detto l'utente", r)

    # cestina e poi annulla: tornano proprio quelli
    for n in ("uno.txt", "due.txt"):
        file(D / n, n)
    r = fai(azione="cestina", file=["uno.txt", "due.txt"], cartella="Download")
    ver(r["quanti"] == 2 and "annulla" in r["testo"] and not (D / "uno.txt").exists(), "buttati due file", r)
    r = fai(azione="annulla", prova=True)
    ver(r.get("prova") and not (D / "uno.txt").exists(), "la prova di «annulla» non li tocca", r)
    r = fai(azione="annulla")
    ver(r["ok"] and r["quanti"] == 2 and (D / "uno.txt").read_text("utf-8") == "uno.txt" and (D / "due.txt").exists(), "«annulla» li riprende dal Cestino", r)
    r = fai(azione="cestina", file=["uno.txt", "due.txt"], cartella="Download")
    fai(azione="ripristina", file=["due.txt"])
    r = fai(azione="annulla")   # annulla il ripristino
    ver(r["ok"] and not (D / "due.txt").exists(), "«annulla» dopo un ripristino ributta quel file", r)
    r = fai(azione="annulla")
    ver(r["ok"] and (D / "uno.txt").exists() and (D / "due.txt").exists(), "e un altro «annulla» li rimette tutti e due", r)
    r = fai(azione="ripristina", file=["*.txt"])
    ver(r["ok"] and r["quanti"] >= 3, "un gruppo («*.txt») torna tutto insieme", r)
    for d in (S, D, DOC):
        for x in sorted(d.rglob("*"), key=lambda x: -len(str(x))):
            x.rmdir() if x.is_dir() else x.unlink()

# Sul Mac il Finder scrive da dove veniva una cosa solo dopo un po', e a chi trova gia' il suo nome nel Cestino aggiunge l'ora: visto sui Mac veri, «annulla» non lo ritrovava (25/12/2026)
print("---- Mac, appena buttati")
C.WINDOWS, C.SU_MAC, C._CESTINI = False, True, Mac.cestini()
for detto, ora in ((True, " 15.25.10"), (False, " 3.25.10\u202fPM"), (False, " 15.25.10")):   # il Finder dice come l'ha chiamato, o non lo dice
    for x in sorted(Mac.dove.rglob("*"), key=lambda x: -len(str(x))):
        x.rmdir() if x.is_dir() else x.unlink()

    def butta(p, detto=detto, ora=ora):
        nome = p.name if not (Mac.dove / p.name).exists() else p.stem + ora.replace(":", ".") + p.suffix
        os.rename(p, Mac.dove / nome)
        return nome if detto else ""
    F._nel_cestino = butta
    for testo in ("la prima", "la seconda"):
        file(D / "Casa" / "nota spesa.txt", testo)
        r = fai(azione="cestina", file=["nota spesa.txt"], cartella="Download/Casa")
    ver(r["ok"] and len(list(Mac.dove.iterdir())) == 2, "due volte lo stesso nome nel Cestino", (r, list(Mac.dove.iterdir())))
    r = fai(azione="annulla")
    ver(r["ok"] and (D / "Casa" / "nota spesa.txt").is_file() and (D / "Casa" / "nota spesa.txt").read_text("utf-8") == "la seconda", f"«annulla» riprende proprio quella, col suo nome ({'detto' if detto else 'capito'}{ora})", r)
    (D / "Casa" / "nota spesa.txt").unlink()
    r = fai(azione="ripristina", file=["nota spesa"])
    ver(r["ok"] and (D / "Casa" / "nota spesa.txt").is_file() and (D / "Casa" / "nota spesa.txt").read_text("utf-8") == "la prima" and "non si sa" not in r["testo"], "e l'altra torna dov'era: l'aveva buttata Jack, lo sa lui", r)
    (D / "Casa" / "nota spesa.txt").unlink()
    (Mac.dove / "Schermata alle 10.15.30.png").write_text("x")   # l'ora qui e' proprio nel nome, e l'ha buttata l'utente
    r = fai(azione="ripristina", file=["schermata"])
    ver(r["ok"] and (S / "Schermata alle 10.15.30.png").is_file() and "non si sa" in r["testo"], "una buttata dall'utente tiene il suo nome, e dice che il posto di prima non lo sa", r)
    (S / "Schermata alle 10.15.30.png").unlink()
(D / "Casa").rmdir()

# Un appunto vecchio del Finder parla di un altro file con lo stesso nome: per quello che ha buttato Jack vale il posto che sa Jack
F._nel_cestino = lambda p: (os.rename(p, Mac.dove / p.name), p.name)[1]
for x in sorted(Mac.dove.rglob("*"), key=lambda x: -len(str(x))):
    x.rmdir() if x.is_dir() else x.unlink()
Mac.scritti["nota spesa.txt"] = (str(S).replace("\\", "/").lstrip("/") + "/", "nota spesa.txt")
Mac.scrivi_ds()
file(D / "Casa" / "nota spesa.txt", "quella dei Download")
fai(azione="cestina", file=["nota spesa.txt"], cartella="Download/Casa")
r = fai(azione="annulla")
ver(r["ok"] and (D / "Casa" / "nota spesa.txt").is_file() and not (S / "nota spesa.txt").exists(), "Mac: torna dov'era stavolta, non dov'era un altro con lo stesso nome", (r, list(S.iterdir())))
(D / "Casa" / "nota spesa.txt").unlink()
(D / "Casa").rmdir()

print("---- riprendere proprio quello")
C.WINDOWS, C.SU_MAC, C._CESTINI = True, False, Windows.cestini()
F._nel_cestino = Windows.butta
UN_MESE_FA = time.time() - 30 * 86400
Windows.butta(file(S / "tesi.txt", "la tesi di un mese fa"), quando=UN_MESE_FA)
file(S / "tesi.txt", "la tesi di oggi")
fai(azione="cestina", file=["tesi.txt"], cartella="Desktop")
suo = next(v for v in C.voci()[0] if v["n"] == "tesi.txt" and v["t"] > UN_MESE_FA + 1000)
os.rename(suo["qui"], S / "tesi.txt")   # l'ha gia' ripresa l'utente
suo["nota"].unlink()
r = fai(azione="annulla")
ver(not r["ok"] and (S / "tesi.txt").read_text("utf-8") == "la tesi di oggi" and len(list(S.iterdir())) == 1, "«annulla» non riprende un altro file, con lo stesso nome, buttato un mese fa", (r, list(S.iterdir())))
Windows.butta(file(DOC / "fattura 2023.pdf", "x"))
for detto in ("fattura 3", "il file", "documento", "la cartella", "mia", "x"):
    r = fai(azione="ripristina", file=[detto])
    ver(not (DOC / "fattura 2023.pdf").exists() and "fattura 2023.pdf" in (r.get("testo") or r.get("errore")), f"«{detto}» non e' il nome di niente: dice che cosa c'e'", r)
r = fai(azione="ripristina", file=["la fattura del 2023"])
ver(r["ok"] and (DOC / "fattura 2023.pdf").exists(), "«la fattura del 2023» si'", r)
for c in ("a", "b"):
    Windows.butta(file(S / c / "conti.txt", c))
r = fai(azione="ripristina", file=["rossi", "conti.txt"])
ver("2 cose diverse" in r.get("testo", "") and "nemmeno «rossi»" in r["testo"], "due con lo stesso nome: chiede quale, e dice che non ha rimesso nemmeno gli altri", r)
r = fai(azione="ripristina", file=["Desktop/a/conti.txt"])
ver(r["ok"] and (S / "a" / "conti.txt").read_text("utf-8") == "a", "col percorso si sa quale", r)
# tanti insieme, e Jack riavviato: «annulla» li riprende tutti, e non disfa la cosa di prima
file(D / "lista.txt")
fai(azione="rinomina", file=["lista.txt"], cartella="Download", nomi=["lista della spesa.txt"])
for i in range(2100):
    file(D / "tanti" / f"f{i:04d}.tmp", "x")
r = fai(azione="cestina", file=["*.tmp"], cartella="Download/tanti")
ver(r["ok"] and r["quanti"] == 2100, "2.100 file buttati insieme", r)
F._FATTI.clear(), F._LETTI.clear()   # Jack si aggiorna da solo e riparte
t0 = time.time()
r = fai(azione="annulla")
ver(r["ok"] and r["quanti"] == 2100 and len(list((D / "tanti").iterdir())) == 2100 and (D / "lista della spesa.txt").exists(), f"dopo un riavvio «annulla» li riprende tutti, in {time.time() - t0:.1f} s", (r, len(list((D / "tanti").iterdir()))))
for d in (S, D, DOC, Windows.dove):   # pulito, per le prove dopo
    for x in sorted(d.rglob("*"), key=lambda x: -len(str(x))):
        x.rmdir() if x.is_dir() else x.unlink()

print("---- quello che nel Cestino non torna, o e' scritto male")
C.WINDOWS, C.SU_MAC, C._CESTINI = True, False, Windows.cestini()
F._nel_cestino = Windows.butta
Windows.butta(file(DOC / "vecchio formato.txt", "8"), formato=1)
r = fai(azione="ripristina", file=["vecchio formato"])
ver(r["quanti"] == 1 and (DOC / "vecchio formato.txt").read_text("utf-8") == "8", "anche il modo di prima di Windows 10", r)
for n, dati in (("$IROTTO1.txt", b""), ("$IROTTO2.txt", b"\x02" + b"\0" * 30), ("$IROTTO3.txt", struct.pack("<qqqi", 2, 5, 0, 2_000_000_000) + b"x"), ("$IROTTO4.txt", struct.pack("<qqqi", 7, 5, 0, 3) + b"abc")):
    (Windows.dove / n).write_bytes(dati)
    (Windows.dove / n.replace("$I", "$R")).write_bytes(b"?")
r = fai(azione="elenca", cartella="Cestino")
ver(r["ok"] and "ROTTO" not in r["testo"], "le voci scritte male si saltano", r)
Windows.butta(file(CASA / "AppData" / "Roaming" / "Programma" / "dati.ini", "x"))
r = fai(azione="ripristina", file=["dati.ini"])
ver(not r["ok"] and "nascosta" in r["errore"] and not (CASA / "AppData" / "Roaming" / "Programma" / "dati.ini").exists(), "nelle cartelle dei programmi non ci rimette niente", r)
C._CESTINI = [BASE / "non esiste"]
ver("niente" in fai(azione="ripristina")["testo"], "un cestino che non c'e' e' vuoto")


class Chiusa:
    def __init__(self, *a):
        raise PermissionError(1, "Operation not permitted")


C.WINDOWS, C.SU_MAC, C._CESTINI = False, True, [BASE / "chiusa"]
vera, C._voci_mac = C._voci_mac, lambda d, fine: Chiusa()
C._finder = lambda *righe, dati=(): "ricetta lasagne.txt\nfoto.jpg\n" if not dati else os.replace(BASE / "in_mano_al_finder.txt", pathlib.Path(dati[1]) / dati[0])
r = fai(azione="cerca", cerca="ricetta lasagne")
ver("CESTINO" not in r["testo"], "su un Mac dove non si puo' guardare, una ricerca qualunque non chiede niente al Finder", r)
file(BASE / "in_mano_al_finder.txt", RICETTA)
r = fai(azione="ripristina", file=["ricetta lasagne"])
ver(r["quanti"] == 1 and (S / "ricetta lasagne.txt").read_text("utf-8") == RICETTA and "non si sa" in r["testo"], "li' lo riprende il Finder: va sul desktop, e si dice che il posto di prima non si sa", r)
file(BASE / "in_mano_al_finder.txt", RICETTA)
r = fai(azione="ripristina", file=["ricetta lasagne"], **{"in": "Documenti"})
ver(r["quanti"] == 1 and (DOC / "ricetta lasagne.txt").exists(), "o dove dice l'utente", r)
r = fai(azione="ripristina", file=["ricetta lasagne"], **{"in": "Documenti"})
ver(not r["ok"] and "c'e' gia'" in r["errore"], "e non sovrascrive niente nemmeno li'", r)
C._voci_mac = vera
for d in (S, D, DOC):
    for x in d.iterdir():
        x.unlink()

print("---- i documenti gia' fatti")
mem = io.BytesIO()
with zipfile.ZipFile(mem, "w") as z:
    z.writestr("word/document.xml", "<w:p>ciao</w:p>")
WORD = mem.getvalue()
r = fai(azione="scrivi", file=["Disdetta palestra.docx"], cartella="Documenti", dati=base64.b64encode(WORD).decode())
ver(r["ok"] and (DOC / "Disdetta palestra.docx").read_bytes() == WORD and "Documenti/Disdetta palestra.docx" in r["testo"] and r["dove"] == str(DOC / "Disdetta palestra.docx"), "un Word gia' fatto arriva nella cartella, byte per byte", r)
r = fai(azione="scrivi", file=["Disdetta palestra.docx"], cartella="Documenti", dati=base64.b64encode(WORD + b"2").decode())
ver(r["ok"] and (DOC / "Disdetta palestra.docx").read_bytes() == WORD and (DOC / "Disdetta palestra (2).docx").exists(), "e non ne sovrascrive un altro", r)
r = fai(azione="annulla")
ver(r["ok"] and not (DOC / "Disdetta palestra (2).docx").exists() and (DOC / "Disdetta palestra.docx").exists(), "«annulla» toglie solo l'ultimo", r)
r = fai(azione="scrivi", file=["foglio.xlsx"], cartella="Documenti", dati=base64.b64encode(b"Data,Negozio\n1,2").decode())
ver(not r["ok"] and not (DOC / "foglio.xlsx").exists(), "un testo chiamato .xlsx non passa per un Excel", r)
r = fai(azione="scrivi", file=["foglio.xlsx"], cartella="Documenti", testo="Data,Negozio\n1,2")
ver(not r["ok"] and "crea_file" in r["errore"] and not (DOC / "foglio.xlsx").exists(), "e scritto come testo nemmeno: dice con che cosa si fa", r)
r = fai(azione="scrivi", file=["a.docx"], cartella="Documenti", dati="###")
ver(not r["ok"] and not (DOC / "a.docx").exists(), "arrivato a meta': non scrive niente", r)

print(f"\n{'TUTTO OK' if all(esiti) else 'CI SONO ERRORI'} ({sum(esiti)}/{len(esiti)})")
sys.exit(0 if all(esiti) else 1)
