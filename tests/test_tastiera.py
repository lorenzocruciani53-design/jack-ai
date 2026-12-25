"""Battere un testo giusto su qualunque tastiera (app/tastiera.py). Windows e' finto: qui non si preme niente. Quella vera la prova
scripts/pc_finti/prova.py, sui PC usa e getta.

    python tests/test_tastiera.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from app import tastiera as t  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:600]}"))


# Un pezzo della tastiera italiana: carattere -> (tasto, modificatori). 1 maiusc, 6 AltGr.
ITALIANA = {**{c: (ord(c.upper()), 0) for c in "abcdefghijklmnopqrstuvwxyz"}, **{c: (ord(c), 1) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"},
            **{c: (ord(c), 0) for c in "0123456789"}, " ": (0x20, 0), "+": (0xBB, 0), "*": (0xBB, 1), ".": (0xBE, 0), ":": (0xBE, 1),
            "-": (0xBD, 0), "_": (0xBD, 1), "<": (0xE2, 0), ">": (0xE2, 1), "@": (0xC0, 6), "#": (0xDE, 6), "ò": (0xC0, 0), "/": (0x37, 1),
            "è": (0xBA, 0), "é": (0xBA, 1), "€": (0x45, 6), "=": (0x30, 1), "'": (0xDB, 0)}
# Su quella americana internazionale «'» aspetta la lettera dopo: «l'amico» diventava «lámico».
MORTI = set()


def finta(bloc=False):
    dritta = {v: k for k, v in ITALIANA.items()}
    t._tasto = lambda c, quale: ITALIANA.get(c)

    def esce(tasto, maiusc, b, quale):
        c = dritta.get((tasto, 1 if maiusc else 0), "")
        if c in MORTI:
            return ""
        return c.swapcase() if b and c.isalpha() and c.isascii() else c
    t._esce = esce
    return bloc


def scritto(testo, bloc=False):
    """Quello che uscirebbe davvero: i tasti passano dalla tastiera finta, i caratteri arrivano come sono."""
    finta(bloc)
    dritta = {v: k for k, v in ITALIANA.items()}
    fuori, maiusc, pezzi = [], False, b""
    for cosa, valore, segni in t.colpi(testo, None, bloc):
        su = bool(segni & t._SU)
        if cosa == "c":
            if not su:
                pezzi += valore.to_bytes(2, "little")
                continue
            if pezzi:
                fuori.append(pezzi.decode("utf-16-le")); pezzi = b""
        elif valore == t._MAIUSC:
            maiusc = not su
        elif not su:
            c = dritta[(valore, 1 if maiusc else 0)]
            fuori.append(c.swapcase() if bloc and c.isalpha() and c.isascii() else c)
    return "".join(fuori)


for testo in ("mario.rossi+prova@esempio.it", "12+5*3=", "#1 <a> _b_", "perché è così", "€ 5, «ciao» 😀 fine", "~ ` ^ { } [ ]", "Ciao Mondo"):
    ver(scritto(testo) == testo, f"scrive «{testo}» su una tastiera italiana", scritto(testo))
ver(scritto("Ciao, Mondo 1", True) == "Ciao, Mondo 1", "col BlocMaiusc acceso le lettere restano giuste", scritto("Ciao, Mondo 1", True))
finta()
ver(all(c[0] == "t" for c in t.colpi("ciao 12+5", None)), "le lettere, i numeri e i segni del conto restano tasti veri (la calcolatrice li vuole)", t.colpi("12+5", None))
ver(all(c[0] == "c" for c in t.colpi("@#€", None)), "i simboli con AltGr non premono Ctrl+Alt, che in certi programmi e' una scorciatoia")
MORTI.add("'")
ver([c[0] for c in t.colpi("l'a", None)] == ["t", "t", "c", "c", "t", "t"], "un accento che aspetta la lettera dopo arriva come carattere", t.colpi("l'a", None))
MORTI.clear()
vera_, riquadro_, messaggio_, mandati = t.vera, t._riquadro, t._messaggio, []
t.vera, t._riquadro, t._messaggio = lambda _pg: True, lambda: (77, "RichEditD2DPT"), lambda *m: mandati.append(m)
ver(t.si_incolla(None), "nel Blocco note di Windows 11 si incolla: a tasti si perdono le maiuscole")
ver(t.incolla_da_dentro(None) and t.cursore_da_dentro(None, False) and t.cursore_da_dentro(None, True) and mandati == [(77, 0x0302, 0, 0), (77, 0x00B1, 0x7FFFFFFF, 0x7FFFFFFF), (77, 0x00B1, 0, 0)],
    "e senza tasti: incollare, andare in fondo e in cima", mandati)
for classe, e_un_campo in (("Edit", 1), ("RichEdit20W", 1), ("RICHEDIT60W", 1), ("RichEditD2DPT", 1), ("WindowsForms10.EDIT.app.0.141b42a_r8_ad1", 1), ("TMemo", 1), ("ThunderRT6TextBox", 1),
                           ("EditorDiCodice", 0), ("Chrome_RenderWidgetHostHWND", 0), ("Scintilla", 0), ("Button", 0), ("_WwG", 0), ("CreditWindow", 0), ("", 0)):
    t._riquadro = lambda classe=classe: (77, classe)
    ver(t.riquadro(None) == ((77, classe) if e_un_campo else (None, "")), f"«{classe}»: {'un campo di Windows, si puo sapere se e vuoto' if e_un_campo else 'non si sa che cosa ha dentro'}", t.riquadro(None))
for come, risposte, atteso in (("resta vuoto", [0] * 9, True), ("un programma lento, che prende i tasti dopo un po'", [0, 0, 17], False), ("il testo c'e'", [17], False),
                               ("il campo non c'e' piu', o il programma non risponde", [None], False)):
    fila = iter(risposte)
    t._messaggio = lambda *_m, fila=fila: next(fila, 0)
    ver(t.vuoto((77, "Edit"), entro=0.2) is atteso, f"dopo aver scritto, {come}: {'vuoto' if atteso else 'non si dice niente'}")
t._messaggio = lambda *m: mandati.append(m)
ver(not t.vuoto((None, "")) and len(mandati) == 3, "dove non si puo' sapere non si chiede niente", mandati)
t._riquadro = lambda: (77, "Edit")
mandati.clear()
ver(not t.si_incolla(None) and not t.incolla_da_dentro(None) and not t.cursore_da_dentro(None, False) and not mandati, "negli altri campi si batte come sempre", mandati)


class Scorciatoie:
    premute = []

    def hotkey(self, *tasti, **k):
        self.premute.append((*tasti, k.get("interval")))


t.insieme(Scorciatoie(), "ctrl", "s"); t.insieme(Scorciatoie(), "f5")
t.vera, t._riquadro = lambda _pg: False, lambda: (77, "RichEditD2DPT")
t.insieme(Scorciatoie(), "ctrl", "s")
ver(Scorciatoie.premute == [("ctrl", "s", t.TENUTO), ("f5", None), ("ctrl", "s", None)], "una scorciatoia si tiene premuta un attimo, un tasto solo no, e Mac e Linux fanno da se'", Scorciatoie.premute)
ver(not t.si_incolla(None) and not t.incolla_da_dentro(None) and not mandati, "col mouse finto delle prove non si incolla niente")
t.vera, t._riquadro, t._messaggio = vera_, riquadro_, messaggio_
giu = [c for c in t.colpi("Ab", None) if c[1] == t._MAIUSC]
ver(giu == [("t", t._MAIUSC, 0), ("t", t._MAIUSC, t._SU)], "il maiusc premuto per una lettera si rilascia sempre", giu)


class Pg:
    __name__ = "pyautogui"  # si fa passare per quello vero: _manda qui sotto e' finto

    def __init__(self):
        self.scritti = []

    def write(self, testo, interval=0):
        self.scritti.append(testo)


mandati = []
t.WINDOWS, t.mac.SU_MAC = True, False
t._tastiera, t._manda = lambda: (None, False), lambda colpi, quale=None: mandati.append(colpi)
pg = Pg()
t.scrivi(pg, "a@b")
ver(mandati and not pg.scritti, "su Windows passa da qui")
t.mac.SU_MAC = True
t.scrivi(pg, "a@b")
ver(pg.scritti == ["a@b"], "sul Mac batte il Mac")
t.mac.SU_MAC = False


def rotto(*_a, **_k):
    raise OSError("niente")


mandati.clear()
finto = Pg(); finto.__name__ = "finto"
t.scrivi(finto, "a@b")
ver(finto.scritti == ["a@b"] and not mandati, "con un mouse finto (le prove) la tastiera vera non si tocca mai")
t._manda, pg.scritti = rotto, []
t.scrivi(pg, "ab")
ver(pg.scritti == ["ab"], "se Windows non ha queste funzioni si batte come prima")


def rifiuta(*_a, **_k):
    raise t.NonArriva("no")


t._manda = rifiuta
try:
    t.scrivi(pg, "ab"); ver(False, "se Windows rifiuta i tasti lo dice")
except t.NonArriva:
    ver(True, "se Windows rifiuta i tasti lo dice, invece di far finta")

print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
