"""Il filo fra chi lavora sul PC e le finestre di Jack (app/pannello.py), con le pipe vere e finestre finte: una, due insieme, una caduta,
una bloccata, una di una versione di prima. Che cosa risponde una finestra vera e' in test_pannello_schede.py."""
import itertools
import json
import os
import pathlib
import shutil
import sys
import tempfile
import time

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
from app import mano, pannello  # noqa: E402

ok = True


def ver(si, cosa, extra=""):
    global ok
    print(("OK   " if si else "FAIL ") + cosa, "" if si else f"[{extra}]")
    ok &= bool(si)


TMP = pathlib.Path(tempfile.mkdtemp(prefix="jack_canale_"))
pannello.cartella = lambda: TMP
VERO = os.getpid


class Finestra:
    """Una finestra di Jack: la sessione aperta, quelle gia' viste e le sue schede. «sa»: le richieste che conosce (una di prima ne sa meno)."""
    pid = itertools.count(1001)

    def __init__(self, aperta, viste=(), sa=None, lenta=0):
        self.aperta, self.viste, self.sa, self.lenta, self.schede, self.chieste = aperta, viste, sa, lenta, [], []
        self.pid = next(Finestra.pid)
        self._fa(pannello.ascolta, self.rispondi)

    def _fa(self, cosa, *a):
        os.getpid = lambda: self.pid
        try:
            cosa(*a)
        finally:
            os.getpid = VERO

    def rispondi(self, c):
        self.chieste.append(c)
        time.sleep(self.lenta)
        fai, chat = c["fai"], c.get("chat")
        if self.sa and fai not in self.sa:
            return {}
        if fai == "ospita":
            return {"si": chat == self.aperta or chat in self.viste, **({} if self.sa else {"aperta": chat == self.aperta})}
        if fai == "nuova":
            self.schede.append(f"T{self.pid}-{len(self.schede)}")
            return {"bersaglio": self.schede[-1]}
        if fai == "davanti":
            return {"bersaglio": self.schede[-1]} if self.schede else {}
        return {"ok": True, "dpr": 1.25, "si": True, "bersaglio": "figlia"} if c.get("bersaglio") in self.schede else {}

    def chiudi(self):
        self._fa(pannello.smetti)


def tutto(t):
    return pannello.posto(t), pannello.dove(t), pannello.mostra(t), pannello.scrive_l_utente(t), pannello.figlia(t, 5.0), pannello.chiudi_scheda(t)


NIENTE = (None, None, False, False, "", False)
ver(not pannello.ospita("a") and pannello.scheda_nuova("a") == "" and tutto("T") == NIENTE, "nessuna finestra: niente")

# ---- una finestra sola, come quasi sempre
mano._fermo_da = lambda: 42.0
a = Finestra("a")
ver(pannello.ospita("a") and a.chieste[-1] == {"fai": "ospita", "chat": "a", "fermo": 42.0}, "si dice anche da quanto nessuno tocca il PC", a.chieste)
ver(not pannello.ospita("altra"), "una sessione che non ha: no")
sua = pannello.scheda_nuova("a")
ver(sua == a.schede[-1] and pannello.scheda_davanti("a") == sua and pannello.posto(sua)["dpr"] == 1.25 and pannello.figlia(sua, 5.0) == "figlia", "fa quello che le si chiede")
ver(a.chieste[-1]["dal"] == 5.0 and tutto("mai vista") == NIENTE, "di una scheda che non ha: niente")

# ---- «Apri Jack» ne ha aperta un'altra: ognuna tiene le sue sessioni
b = Finestra("b")
ver(pannello.ospita("a") and pannello.ospita("b"), "due finestre: vale quella che ha la sessione")
prima = len(a.schede)
di_a, di_b = pannello.scheda_nuova("a"), pannello.scheda_nuova("b")
ver(di_a in a.schede and di_b in b.schede and len(a.schede) == prima + 1 and len(b.schede) == 1, "una scheda nasce una volta sola, nella finestra giusta", (a.schede, b.schede))
ver(pannello.posto(di_a) and pannello.dove(di_b) and pannello.scrive_l_utente(di_a) and pannello.scheda_davanti("a") == di_a, "e poi le si parla da li'")
a.viste, b.aperta = ("c",), "c"
nata = pannello.scheda_nuova("c")
ver(nata in b.schede, "vista in una e aperta nell'altra: dove si vede adesso", nata)
a.lenta = 3
da = time.monotonic()
ver(pannello.dove(di_b) and time.monotonic() - da < 1, "se una e' bloccata l'altra risponde lo stesso, subito", time.monotonic() - da)
a.lenta, a.aperta = 0, "a"
b.chiudi()
ver(pannello.ospita("a") and pannello.posto(di_a), "chiusa la seconda, la prima c'e' ancora")

# ---- una che si e' chiusa di colpo lascia il suo file
morta = pannello._canale(9999)
morta.write_text(json.dumps({"dove": r"\\.\pipe\jack-pannello-che-non-c-e" if os.name == "nt" else str(TMP / "filo-morto"), "chiave": "00" * 32, "pid": 9999}), encoding="utf-8")
da = time.monotonic()
ver(pannello.ospita("a") and pannello.scheda_nuova("a") and time.monotonic() - da < 1.5, "una finestra caduta non rallenta le altre", time.monotonic() - da)
ver(not morta.exists() and pannello._canale(a.pid).exists(), "e il suo file si butta, quello delle vive no")

# ---- versioni diverse insieme: chi lavora in sottofondo e le finestre non si aggiornano nello stesso momento
c = Finestra("d")
d = json.loads(pannello._canale().read_text(encoding="utf-8"))
ver(d["pid"] == c.pid and d["dove"] and len(d["chiave"]) == 64, "chi conosce solo il file di prima trova l'ultima finestra", d)
c.chiudi()
ver(not pannello._canale().exists(), "e chiusa quella, piu' niente")
vecchia = Finestra("e", sa=("ospita", "nuova", "davanti", "lavora", "chiudi"))
pannello._canale(vecchia.pid).unlink()   # una di prima scrive solo il file di tutte
sua = pannello.scheda_nuova("e")
ver(pannello.ospita("e") and pannello.ospita("a") and sua in vecchia.schede and pannello.posto(sua), "una finestra di prima si trova ancora, accanto a una nuova", vecchia.chieste)
ver((pannello.dove(sua), pannello.scrive_l_utente(sua), pannello.figlia(sua), pannello.mostra(sua, guida=True), pannello.fine_guida("e")) == (None, False, "", False, None),
    "quello che non sa fare: come se non ci fosse")

shutil.rmtree(TMP, ignore_errors=True)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.stdout.flush()
os._exit(0 if ok else 1)   # le finestre finte restano in ascolto
