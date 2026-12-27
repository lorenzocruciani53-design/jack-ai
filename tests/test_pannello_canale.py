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
import types

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SECRET_KEY="t", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp(prefix="jack_canale_pc_"))
from app import cornice, insieme, mano, pannello  # noqa: E402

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
    pid, in_uso = itertools.count(1001), False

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
            si = chat == self.aperta or chat in self.viste
            return {"si": si, **({} if self.sa else {"aperta": chat == self.aperta, "pagina": si and bool(self.schede), "in_uso": si and self.in_uso})}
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


def lontano(**detto):
    """Quello che la finestra sa di dov'e' l'utente, quando la richiesta arriva dal server."""
    segno = insieme.ADESSO.set(insieme.chi_da({"chat": "a", "titolo": "Prova", **detto}))
    pannello.ospita("a")
    insieme.ADESSO.reset(segno)
    return a.chieste[-1].get("telefono", False), a.chieste[-1]["fermo"]


ver(lontano(telefono=True) > (True, 300), "dal telefono: l'utente non e' qui, anche se Jack ha appena mosso il mouse", a.chieste[-1])
ver(lontano() == lontano(telefono="si") == (False, 42.0), "se no vale l'orologio: puo' chiedere da un altro computer, o da un Jack online di prima", a.chieste[-2:])
remoto, cornice._remoto_ora = cornice._remoto_ora, lambda: True
ver(lontano() > (True, 300), "ha chiesto dal PC, ma adesso segue lo schermo dal telefono", a.chieste[-1])
cornice._remoto_ora = remoto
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
# «Apri Jack» torna nell'ultima sessione: e' in tutte e due, ma le pagine le ha la prima. E valeva quella che rispondeva per prima
b.aperta, b.schede[:], a.lenta = "a", [], 0.2
ver(pannello.scheda_davanti("a") == di_a, "la stessa sessione in due finestre: «guarda questa pagina» trova quella che c'e'")
b.in_uso = True
ver(pannello.scheda_davanti("a") == di_a, "anche se si sta usando l'altra")
nata = pannello.scheda_nuova("a")
ver(b.schede == [nata], "un sito nuovo nasce in quella che si sta usando, dove si vede", (nata, a.schede))
ver(pannello.scheda_davanti("a") == nata, "e adesso «questa pagina» e' quella")
b.in_uso, b.schede[:] = False, []
nata = pannello.scheda_nuova("a")
ver(nata == a.schede[-1] and not b.schede, "se non si usa nessuna delle due nasce accanto alle altre pagine", (nata, b.schede))
a.schede.pop()
b.aperta, b.schede[:] = "c", [di_b]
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

# ---- le mani di Jack: fuori vista la pagina si ferma due minuti dopo l'ultimo gesto, e guardarla o scorrerla aspettava mezzo minuto per dire che e' bloccata
from app import pc_browser as pb  # noqa: E402

insieme.ADESSO.set(insieme.Chi("a"))
suo = types.SimpleNamespace(chiuso=False, chiuse=set(), scaricati={}, pagina=lambda s: {"al_lavoro": 0, "domanda": None, "detti": [], "errori": []})
pb._STATO.update(cdp=suo, cdp_pannello=suo)
pb._prima, pb._a_misura, pb.cornice.azione, pb.cornice.fermato, vera = lambda m=None: None, lambda m: None, lambda *a: None, lambda: False, pb._azione
pb._azione = lambda nome, m, a: a_b_c.append(nome) or {"ok": True}


def una_mano(dove):
    segno = pb._DOVE.set(dove)
    pb._MANI[pb._chiave("m1")] = pb._mano_nuova("m1", 1, a.schede[-1], "S", "")
    pb._DOVE.reset(segno)


for dove in ("pannello", ""):
    una_mano(dove)
    a_b_c, a.chieste[:] = [], []
    for nome in ("guarda", "scorri", "leggi", "elementi", "aspetta"):
        a.chieste.append(nome)
        pb._col_motore("browser_" + nome, {})
    sveglie = [x["fai"] for x in a.chieste if isinstance(x, dict)]
    ver(len(a_b_c) == 5 and sveglie == (["lavora"] * 5 if dove else []), "prima di ogni cosa che fa nel pannello Jack sveglia la pagina" if dove else "nel browser a parte non serve", (a_b_c, a.chieste))
una_mano("pannello")
ora, a.chieste[:] = [1000.0], []
pb.time = types.SimpleNamespace(time=lambda: ora[0], sleep=lambda s: ora.__setitem__(0, ora[0] + s))
pb._azione, pb._pagina_pronta, pb._leggi_pagina, pb._testo_pagina, pb._elenco = vera, lambda *x: None, lambda m: {}, lambda m: "", lambda *x, note="", **k: note
pb.cornice.passo, pb.cornice.esito, pb.pc_pagina.si_trova = lambda *x, **k: 0, lambda *x: None, lambda *x: ora[0] > 1300
r = pb._col_motore("browser_aspetta", {"testo": "Pronto", "secondi": 600})
ver("dopo 30" in r.get("testo", "") and 5 <= len(a.chieste) <= 10 and all(x["fai"] == "lavora" for x in a.chieste), "un'attesa di cinque minuti: ogni tanto, se no dopo due la pagina si addormenta e la scritta non arriva piu'", (r, a.chieste))
pb.time = time

# ---- un sito nuovo si apre dove l'utente lo vede, anche quando Jack stava gia' lavorando in una scheda di quella sessione
qui, staccate, dove_apre = ["https://www.verdolini.it/carrello"], [], []
pb._cdp = lambda metodo, p=None, *x, **k: staccate.append(p["sessionId"]) or {} if metodo == "Target.detachFromTarget" else {"targetInfo": {"url": qui[0]}}
pb._esegui = lambda azione, a: dove_apre.append((pb._DOVE.get(), pb._chiave("m1") in pb._MANI)) or {"ok": True}


def va(indirizzo, nome="apri"):
    """(dove ci va, la mano tiene la sua scheda?)"""
    una_mano("pannello")
    pb._col_motore("browser_" + nome, {"url": indirizzo})
    return dove_apre[-1]


ver(va("https://altro.it/") == ("pannello", True), "la sessione si vede: la scheda che ha va bene", dove_apre)
a.aperta, a.viste = "b", ()   # adesso sta in un riquadro accanto, o la richiesta arriva dal telefono
ver(va("https://altro.it/") == ("", False) and staccate == ["S"], "non si vede piu': un altro sito si apre in una finestra a parte", (dove_apre, staccate))
ver(a.schede and not [x for x in a.chieste if isinstance(x, dict) and x["fai"] == "chiudi"], "e quella scheda resta li', con quello che c'era")
ver(va("orari treni") == ("", False), "anche una ricerca")
ver(va("verdolini.it/ordini") == va("https://conto.verdolini.it/") == ("pannello", True), "nello stesso sito si continua dove l'utente e' gia' entrato", dove_apre[-2:])
ver(va("", "clicca") == ("pannello", True), "e un clic va dove si stava lavorando")
qui[0] = "https://www.salute.gov.it/"
ver(va("interno.gov.it") == ("", False) and va("salute.gov.it/notizie") == ("pannello", True), "due ministeri sono due siti, anche se finiscono uguale", dove_apre[-2:])
qui[0] = "http://127.0.0.1:8080/"
ver(va("http://192.168.0.1/") == ("", False) and va("http://127.0.0.1:8081/") == ("pannello", True), "e cosi' due indirizzi fatti di numeri", dove_apre[-2:])
qui[0] = "about:blank"
ver(va("localhost:3000") == ("", False), "una scheda ancora vuota non e' in nessun sito", dove_apre[-1])
ver(va("file:///C:/segreto.txt") == ("pannello", True), "un indirizzo che non si apre non sposta niente", dove_apre[-1])

# ---- tenuta una sessione temporanea, le sue schede passano a quella che resta: Jack riprende da li'
una_mano("pannello")   # la mano della sessione che non c'e' piu'
insieme.ADESSO.set(insieme.Chi("b"))
pb._DOVE.set("pannello")
pb._collegati_a_quello_acceso, pb._attacca = lambda: True, lambda t: "S2"
m = pb._nel_pannello("m1", 1, False, "") or {}
ver(m.get("target") == a.schede[-1] and m["chat"] == "b", "«guarda questa pagina» prende la scheda dove lavorava la sessione di prima", m)
ver(not pb._nel_pannello("m2", 2, False, ""), "ma due mani della stessa sessione non stanno nella stessa scheda")

shutil.rmtree(TMP, ignore_errors=True)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.stdout.flush()
os._exit(0 if ok else 1)   # le finestre finte restano in ascolto
