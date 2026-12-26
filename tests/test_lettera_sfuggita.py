"""Una scorciatoia presa per una lettera: su un Windows 11 lento «ctrl+s» ha scritto una «s» nel documento e non ha salvato (26/12/2026). app/tastiera.py e app/pc_schermo.py, con un programma finto:
nessun tasto vero viene premuto.

    python tests/test_lettera_sfuggita.py"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
for _n in ("SUPABASE_URL", "SUPABASE_KEY", "SUPABASE_SERVICE_KEY", "GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY", "NVIDIA_API_KEY"):
    os.environ[_n] = ""

from app import a_vista, elementi, fine_lavoro, mai_salvato, mano, parole_aperte, pc_guardia, pc_schermo as S, posto, riscontro, tastiera as T  # noqa: E402

male = []


def ver(cosa: str, vero, extra="") -> None:
    print(("OK   " if vero else "FAIL ") + cosa + ("" if vero else f"   -> {str(extra)[:500]}"))
    if not vero:
        male.append(cosa)


# ---- riconoscerla
for era, adesso, tasto, atteso, perche in (
        ("latte\npane", "latte\npanes", "s", "", "in fondo"), ("", "s", "s", "", "nel foglio bianco"), ("latte|pane", "latte|spane", "s", "", "in mezzo"), ("sasso", "sassso", "s", "", "accanto a una uguale"),
        ("Ciao", "CiaoS", "s", "", "maiuscola, con ctrl+shift+s"), ("il sole alto", "il c alto", "c", "sole", "al posto di quello che era scelto"), ("il sole alto", "il s alto", "s", "sole", "scelto, e comincia con la stessa lettera"),
        ("tutto", "b", "b", "tutto", "al posto di tutto il testo"), ("latte", "latte", "s", None, "niente di cambiato"), ("latte", "", "s", None, "il testo non c'e' piu'"), (None, "s", "s", None, "prima non si sapeva"),
        ("latte", None, "s", None, "dopo non si sa"), ("latte", "latte e pane", "s", None, "un testo piu' lungo"), ("latte", "lattep", "s", None, "un'altra lettera"), ("oh!", "oh", "h", None, "ctrl+h ha cancellato, come deve"),
        ("vado in casa", "vado in ", "w", None, "ctrl+w ha tolto una parola"), ("fatto tutto", "f", "f", None, "e' la casella «Trova» che si e' aperta"), ("nota di ieri", "", "n", None, "un foglio nuovo"),
        ("riga d\nriga e", "riga d\nriga d\nriga e", "d", None, "ctrl+d ha copiato una riga"), ("uno due", "UNO DUE", "u", None, "in maiuscolo")):
    ver(f"{perche}: {'una lettera scappata' if atteso is not None else 'no'}", (r := T.sfuggita(era, adesso, tasto)) == atteso, (era, adesso, tasto, r))
lungo = "La nonna diceva sempre che il sole scalda anche i sassi.\n" * 340   # 19.000 lettere
t0 = time.perf_counter()
ver("anche in un testo lungo, e subito", T.sfuggita(lungo, lungo[:9000] + "s" + lungo[9000:], "s") == "" and T.sfuggita("s" * 19000, "s" * 19001, "s") == "" and time.perf_counter() - t0 < 0.5, time.perf_counter() - t0)
VERE = (T.vera, T._riquadro)
T.vera, T._riquadro = lambda _pg: True, lambda: (77, "RichEditD2DPT")
ver("si guardano solo le scorciatoie che il testo non lo cambiano", all(T.puo_sfuggire(None, t) for t in (("ctrl", "s"), ("ctrl", "shift", "s"), ("ctrl", "c"), ("ctrl", "n")))
    and not any(T.puo_sfuggire(None, t) for t in (("ctrl", "v"), ("ctrl", "x"), ("ctrl", "z"), ("ctrl", "y"), ("alt", "s"), ("ctrl", "alt", "e"), ("win", "r"), ("enter",), ("ctrl", "home"), ("s",))))


# ---- il programma lento
class Lento:
    """Scrive testo, e quando e' lento guarda la lettera a Ctrl gia' lasciato. «sfugge»: per ogni scorciatoia, se questa volta gli scappa."""
    __name__ = "finto"
    KEY_NAMES = ["ctrl", "shift", "alt", "enter", "backspace", *"abcdefghijklmnopqrstuvwxyz"]

    def __init__(self, testo="latte\npane", sfugge=(), cursore=None, scelto=None, titolo="spesa.txt - Notepad", segno=True, ostinato=False, salva=0.0, chiede=False, muto=False):
        self.testo, self.cursore, self.scelto, self.sfugge = testo, len(testo) if cursore is None else cursore, scelto, list(sfugge)
        self.titolo, self.segno, self.sporco, self.ostinato, self.salva, self.chiede, self.muto = titolo, segno, True, ostinato, salva, chiede, muto
        self.finestra, self.fatti, self.premuti, self.storia, self.pulito_alle = 77, [], [], [], None

    def _metti(self, lettera):
        self.storia.append((self.testo, self.cursore, self.scelto))
        da, a = self.scelto or (self.cursore, self.cursore)
        self.testo, self.cursore, self.scelto, self.sporco = self.testo[:da] + lettera + self.testo[a:], da + len(lettera), None, True

    def hotkey(self, *t, interval=0.0):
        self.premuti.append(("+".join(t), interval))
        if self.sfugge and self.sfugge.pop(0):
            self._metti(t[-1].upper() if "shift" in t else t[-1])
        elif t == ("ctrl", "z"):
            if self.storia:
                self.testo, self.cursore, self.scelto = self.storia.pop()
        else:
            self.fatti.append("+".join(t))
            if t[-1] == "s":
                if self.chiede:
                    self.finestra, self.titolo = 78, "Salva con nome"
                elif self.salva is not None:
                    self.pulito_alle = time.monotonic() + self.salva
            if t[-1] == "n":
                self.testo, self.cursore, self.scelto, self.sporco = "", 0, None, False

    def press(self, tasto, **_k):
        self.premuti.append((tasto, 0))
        if tasto == "backspace" and not self.ostinato:
            self.testo, self.cursore = self.testo[:self.cursore - 1] + self.testo[self.cursore:], self.cursore - 1

    def nome(self):
        if self.pulito_alle and time.monotonic() >= self.pulito_alle:
            self.sporco, self.pulito_alle = False, None
        return ("*" if self.sporco and self.segno and self.finestra == 77 else "") + self.titolo


OGGI: list = [None]
mie = []
S._pg = lambda: OGGI[0]
S._si_lascia_usare = lambda _h: None
S.finestra_davanti = lambda: OGGI[0].nome()
S._dopo = lambda _s: "\n[la finestra]"
S._prima_l_avviso = lambda _h: ""
posto.pronto = lambda **_k: None
posto._davanti = lambda: OGGI[0].finestra
posto.letto = posto._rileggi = lambda *_a: None
pc_guardia.tasti = lambda *_a: None
pc_guardia.finestra = lambda _h: ("Notepad", "notepad.exe")
riscontro.prima = lambda: None
riscontro.posa = lambda *_a: None
a_vista.cliccato = lambda *_a: None
mano.mio = lambda *_a: mie.append(len(OGGI[0].premuti))
mano.toccato = lambda: False
elementi.testo_col_cursore = lambda massimo=20_000: None if OGGI[0].muto or len(OGGI[0].testo) >= massimo else OGGI[0].testo


def premi(tasti, **k):
    OGGI[0] = p = Lento(**k)
    mie.clear()
    try:
        return S.premi_tasti({"tasti": tasti}), p
    except S.ErroreSchermo as exc:
        return "Errore: " + str(exc), p


r, p = premi("ctrl+s")
ver("di solito si preme una volta sola, e non si aggiunge niente", r == "Premuto ctrl+s.\n[la finestra]" and p.premuti == [("ctrl+s", T.TENUTO_LI)] and p.fatti == ["ctrl+s"] and not p.sporco, (r, p.premuti))
r, p = premi("ctrl+s", sfugge=[1])
ver("e' uscita una «s»: la toglie, ripreme piu' a lungo, e adesso e' salvato", p.testo == "latte\npane" and p.fatti == ["ctrl+s"] and p.premuti == [("ctrl+s", T.TENUTO_LI), ("backspace", 0), ("ctrl+s", T.A_LUNGO)] and r.startswith("Premuto ctrl+s.") and "NON" not in r and not p.sporco, (r, p.premuti, p.testo))
ver("e ogni tasto lo segna come suo, se no si fermerebbe credendo che sia l'utente", mie == [1, 2, 3], mie)
r, p = premi("ctrl+s", sfugge=[1, 1], cursore=5)
ver("anche due volte di fila, col cursore in mezzo al testo", p.testo == "latte\npane" and p.cursore == 5 and p.fatti == ["ctrl+s"], (r, p.testo, p.premuti))
r, p = premi("ctrl+s", sfugge=[1, 1, 1])
ver("se non c'e' verso lo dice, e il testo resta com'era", r.startswith("Errore: NON PREMUTO: invece di fare ctrl+s il programma ha scritto una «s»") and "com'era" in r and "menu" in r and p.testo == "latte\npane" and not p.fatti, (r, p.testo))
r, p = premi("ctrl+s", sfugge=[1], ostinato=True)
ver("se non riesce a togliere la lettera dice anche quello, e non preme altro", r.startswith("Errore: NON PREMUTO") and "non sono riuscito a toglierla" in r and [t for t, _i in p.premuti] == ["ctrl+s", "backspace"], (r, p.premuti))
r, p = premi("ctrl+c", testo="il sole alto", scelto=(3, 7), sfugge=[1])
ver("una parola scelta e sparita al posto di copiarla torna, ed e' ancora scelta", p.testo == "il sole alto" and p.scelto == (3, 7) and p.fatti == ["ctrl+c"] and [t for t, _i in p.premuti] == ["ctrl+c", "ctrl+z", "ctrl+c"], (r, p.testo, p.premuti))
r, p = premi("ctrl+s", testo="il sole alto", scelto=(3, 7), sfugge=[1])
ver("anche se comincia con la stessa lettera", p.testo == "il sole alto" and p.fatti == ["ctrl+s"], (r, p.testo, p.premuti))
r, p = premi("ctrl+c", testo="il sole alto", scelto=(3, 7), sfugge=[1, 1])
ver("e se gli scappa anche l'«indietro» ci riprova", p.testo == "il sole alto" and p.fatti == ["ctrl+c"], (r, p.testo, p.premuti))
r, p = premi("ctrl+shift+s", sfugge=[1], chiede=True)
ver("«Salva con nome» con tre tasti", p.testo == "latte\npane" and p.fatti == ["ctrl+shift+s"] and "NON" not in r, (r, p.testo))
r, p = premi("ctrl+v", sfugge=[1])
ver("dove il testo cambia davvero non si tocca niente", [t for t, _i in p.premuti] == ["ctrl+v"], p.premuti)
r, p = premi("ctrl+s", sfugge=[1], muto=True)
ver("dove il testo non si legge si fa come prima", [t for t, _i in p.premuti] == ["ctrl+s"], p.premuti)
mano.toccato = lambda: True
r, p = premi("ctrl+s", sfugge=[1])
ver("se intanto scrive l'utente, quella lettera puo' essere la sua: non si toglie", [t for t, _i in p.premuti] == ["ctrl+s"], p.premuti)
mano.toccato = lambda: False

# ---- «salvato» solo se il segno accanto al nome non c'e' piu'
r, p = premi("ctrl+s", salva=0.4)
ver("un programma che ci mette un attimo a salvare", "NON" not in r and not p.sporco, r)
t0 = time.monotonic()
r, p = premi("ctrl+s", salva=None)
ver("non ha salvato: il segno e' ancora li', e lo dice", "NON risulta salvato" in r and 1.8 < time.monotonic() - t0 < 3, r)
NON_SALVATO = r
r, p = premi("ctrl+s", chiede=True)
ver("si e' aperta «Salva con nome»: non dice niente di sbagliato", "NON" not in r, r)
t0 = time.monotonic()
r, p = premi("ctrl+s", salva=None, segno=False)
ver("un programma che il segno non lo mette: non si puo' sapere, e non si aspetta", "NON" not in r and time.monotonic() - t0 < 0.5, r)
r, p = premi("ctrl+f", salva=None)
ver("le altre scorciatoie col salvare non c'entrano", "NON" not in r, r)
T.vera = lambda _pg: False
r, p = premi("ctrl+s", sfugge=[1])
ver("su Mac e Linux si preme come sempre", [t for t, _i in p.premuti] == ["ctrl+s"], p.premuti)
T.vera = lambda _pg: True

# ---- gli altri due posti dove Jack preme da solo
OGGI[0] = p = Lento("appunti di ieri: chiamare Verdolini", sfugge=[1])
detto = S._foglio_nuovo(p)
ver("il foglio nuovo: negli appunti di ieri non resta una «n»", p.testo == "" and p.fatti == ["ctrl+n"] and p.storia and p.storia[0][0] == "appunti di ieri: chiamare Verdolini" and ("backspace", 0) in p.premuti and "foglio nuovo" in detto, (detto, p.premuti, p.testo))
OGGI[0] = p = Lento("appunti di ieri: chiamare Verdolini")
S._foglio_nuovo(p)
ver("e di solito si preme una volta sola", [t for t, _i in p.premuti] == ["ctrl+n"], p.premuti)
OGGI[0] = p = Lento(sfugge=[1])
detto = parole_aperte._salva(p, 77, {})
ver("e dopo aver cambiato una parola dappertutto", p.testo == "latte\npane" and p.fatti == ["ctrl+s"] and "SALVATO" in detto and "NON" not in detto, (detto, p.premuti, p.testo))

# ---- e il server ci crede
for esito, salvato in (("Premuto ctrl+s. (CONTROLLO: il titolo ora e' «spesa.txt - Notepad».)", True), (NON_SALVATO, False)):
    stato = {}
    fine_lavoro.gesto(stato, "pc_scrivi_testo", {"testo": "latte, pane e uova"}, "Scritto (18 caratteri).")
    fine_lavoro.gesto(stato, "pc_premi_tasti", {"tasti": "ctrl+s"}, esito)
    ver(f"a fine lavoro quello che ha scritto {'e salvato' if salvato else 'risulta ancora da salvare'}", ("scritto_li" not in stato) is salvato, stato)
    chi = mai_salvato._chi({}, "pc_premi_tasti", {"tasti": "ctrl+s"}, mai_salvato._dove(esito))
    stato = {"da_salvare": {chi: {"dove": "", "bottone": "Salva", "cambi": {"nota": ("", "x", "campo")}}}}
    mai_salvato.segna(stato, "pc_premi_tasti", {"tasti": "ctrl+s"}, esito)
    ver(f"e la scheda {'non' if salvato else ''} resta fra quelle da salvare", bool(stato["da_salvare"]) is not salvato, stato)

T.vera, T._riquadro = VERE
print(f"\n{'TUTTO A POSTO' if not male else str(len(male)) + ' DA SISTEMARE: ' + '; '.join(male)}")
sys.exit(1 if male else 0)
