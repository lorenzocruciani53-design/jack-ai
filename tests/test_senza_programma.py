"""Un file che nessun programma di questo computer sa aprire: Jack non resta appeso alla domanda «con quale app?», la chiude, dice che manca il programma e legge il file (26/12/2026).

Su un Windows senza Word «gennaio.docx» teneva mouse e tastiera undici minuti: la chiamata di Windows tornava solo a domanda chiusa, e la domanda era rimasta dietro al gestionale."""
import os
import pathlib
import re
import sys
import tempfile
import threading
import time
import types

for n in ("SUPABASE_URL", "SUPABASE_KEY"):
    os.environ[n] = ""
os.environ["JACK_DATI"] = tempfile.mkdtemp()
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import ctypes  # noqa: E402

from app import dove_app, elementi, mano, pc_schermo as ps, posto  # noqa: E402

ok = tutte = 0


def ver(c, nome, extra=""):
    global ok, tutte
    tutte += 1
    ok += bool(c)
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:700])


class Domanda:
    """La finestra «Scegli un'app»: compare quando si apre il file, e finche' c'e' la chiamata di Windows non torna."""

    def __init__(self, prima=(), cocciuta=False):
        self.vecchie, self.nuove, self.cocciuta, self.chiuse, self.ammazzati, self.libero = set(prima), set(), cocciuta, [], [], threading.Event()

    def startfile(self, _cosa):
        time.sleep(0.2)
        self.nuove.add(77)
        self.libero.wait(20)
        raise OSError(None, "The operation was canceled by the user", _cosa, 1223) if os.name == "nt" else OSError(125, "annullato")

    def con_quale(self):
        return self.vecchie | self.nuove

    def chiudi(self, h, messaggio, *_a):
        self.chiuse.append((int(getattr(h, "value", h) or 0), messaggio))
        if not self.cocciuta:
            self._via(int(getattr(h, "value", h) or 0))

    def _via(self, h):
        self.nuove.discard(h), self.vecchie.discard(h)
        self.libero.set()

    def termina(self, p, _codice):
        self.ammazzati.append(p)
        self._via(77)


veri = {(m, n): getattr(m, n, None) for m, n in ((os, "startfile"), (dove_app, "con_quale"), (ps, "finestra_davanti"), (ps, "_finestre_di_adesso"), (posto, "_davanti"), (posto, "_di_start"), (posto, "_di_jack"), (elementi, "dopo_azione"),
                                                 (mano, "mio"), (mano, "aspetta"), (ps, "WINDOWS"), (ps.mac, "altrove"), (ctypes, "windll"), (dove_app, "_exe"), (ps, "_cosa_sua"), (dove_app, "vai"), (ps.mac, "apri"), (dove_app, "finestre"))}


def con(d):
    os.startfile, dove_app.con_quale = d.startfile, d.con_quale
    ctypes.windll = types.SimpleNamespace(user32=types.SimpleNamespace(PostMessageW=d.chiudi, GetWindowThreadProcessId=lambda *_a: 0),
                                          kernel32=types.SimpleNamespace(OpenProcess=lambda *_a: 5, TerminateProcess=d.termina, CloseHandle=lambda *_a: 1))


CARTELLA = pathlib.Path(tempfile.mkdtemp()) / "Documenti"
CARTELLA.mkdir()
FOGLIO = CARTELLA / "guide gennaio.docx"
FOGLIO.write_bytes(b"PK")
try:
    ps.WINDOWS, ps.mac.altrove = True, lambda: False
    ps.finestra_davanti, posto._davanti, ps._finestre_di_adesso, dove_app.finestre = (lambda: "Autoscuola Verdolini - Segreteria"), (lambda: 3), (lambda: {3: "Autoscuola Verdolini - Segreteria"}), (lambda *a, **k: [])
    posto._di_start = posto._di_jack = lambda _h: False
    dove_app._exe = lambda _h: "prova.exe"
    mano.mio = mano.aspetta = lambda *a, **k: None
    elementi.dopo_azione = lambda *a, **k: ""
    ps._cosa_sua, dove_app.vai = (lambda c: str(FOGLIO) if "guide" in c else ""), (lambda *a: None)

    d = Domanda()
    con(d)
    t = time.time()
    detto = ps.apri({"cosa": "guide gennaio.docx", "comando_ok": True})
    t = time.time() - t
    ver(t < 3 and detto.startswith(ps.SENZA_PROGRAMMA + " .docx") and "pc_file_leggi" in detto, "nessun programma apre i Word, e la domanda e' dietro al gestionale: lo dice subito", (round(t, 1), detto))
    ver(d.chiuse == [(77, 0x0010)] and not d.con_quale() and not d.ammazzati, "la domanda di Windows e' chiusa", (d.chiuse, d.con_quale()))
    ver(re.match(r"NON APERTO: su questo computer non c'e' un programma [^\n]*?«([^«»\n]+)»", detto)[1].endswith("guide gennaio.docx"), "e il server ci trova il nome del file, per leggerlo", detto)

    d = Domanda(cocciuta=True)
    con(d)
    detto = ps.apri({"cosa": "guide gennaio.docx", "comando_ok": True})
    ver(detto.startswith("NON APERTO") and d.ammazzati == [5] and not d.con_quale(), "una domanda che non si chiude con le buone: si chiude il suo programma, che non fa altro", (detto, d.ammazzati))

    d = Domanda(prima={12})
    con(d)
    detto = ps.apri({"cosa": "guide gennaio.docx", "comando_ok": True})
    ver(d.chiuse == [(77, 0x0010)] and 12 in d.con_quale() and not d.ammazzati, "una domanda che c'era gia', dell'utente, resta dov'e'", (d.chiuse, d.con_quale()))

    os.startfile = lambda _c: (_ for _ in ()).throw(FileNotFoundError(2, "Das System kann die angegebene Datei nicht finden"))
    dove_app.con_quale = lambda: set()
    try:
        dove_app.lancia("fotosciop")
        preso = ""
    except OSError as exc:
        preso = str(exc)
    ver("kann die" in preso, "quello che non c'e' lo dice ancora chi l'ha aperto", preso)

    aperti = []
    os.startfile = aperti.append
    t = time.time()
    dove_app.lancia("calc")
    ver(aperti == ["calc"] and time.time() - t < 0.3, "un programma che parte non aspetta niente", (aperti, time.time() - t))

    ferma = threading.Event()
    os.startfile, dove_app.ATTESA_LANCIO = (lambda _c: ferma.wait(20)), 0.6
    t = time.time()
    dove_app.lancia("Z:\\lontano.docx")
    ver(0.5 < time.time() - t < 1.5, "un disco di rete lentissimo: dopo un po' si va avanti lo stesso", time.time() - t)
    ferma.set()

    if os.name == "nt":
        os.startfile = lambda _c: (_ for _ in ()).throw(OSError(None, "No application is associated with the specified file for this operation", _c, 1155))
        detto = ps.apri({"cosa": "guide gennaio.docx", "comando_ok": True})
        ver(detto.startswith("NON APERTO") and "guide gennaio.docx" in detto, "un Windows che non fa nemmeno la domanda: stessa risposta", detto)

    ps.mac.altrove = lambda: True
    for frase in ("No application knows how to open URL file:///Users/ada/Documents/guide%20gennaio.docx (Error -10814)", "nessuna applicazione per questo tipo di file"):
        ps.mac.apri = lambda _c, frase=frase: (_ for _ in ()).throw(ps.mac.ErroreMac(f"Non riesco ad aprire «x» ({frase})."))
        detto = ps._apri_la_sua(str(FOGLIO), {"comando_ok": True})
        ver(detto.startswith("NON APERTO") and "Windows" not in detto and "guide gennaio.docx" in detto, f"sul Mac e su Linux: {frase[:40]}", detto)
    ps.mac.apri = lambda _c: (_ for _ in ()).throw(ps.mac.ErroreMac("Il Mac non l'ha ancora aperto: di solito e' perche' chiede una conferma sullo schermo."))
    try:
        detto = ps._apri_la_sua(str(FOGLIO), {"comando_ok": True})
    except ps.mac.ErroreMac as exc:
        detto = f"errore: {exc}"
    ver(detto.startswith("errore: Il Mac non l'ha ancora aperto"), "un altro motivo resta quello che e'", detto)
finally:
    for (m, n), v in veri.items():
        if v is None and not (m is ctypes and os.name == "nt"):
            if hasattr(m, n):
                delattr(m, n)
        else:
            setattr(m, n, v)
if os.name == "nt":
    ver(dove_app.con_quale() == set() or all(isinstance(h, int) for h in dove_app.con_quale()), "su questo Windows l'elenco delle domande si legge davvero")
print(f"\n{ok}/{tutte} prove passate")
sys.exit(ok != tutte)
