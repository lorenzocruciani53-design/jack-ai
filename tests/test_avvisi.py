"""Il benvenuto di un programma, una novita', l'avviso dei cookie davanti a quello che Jack ha appena aperto (24/12/2026): si tolgono da soli, dicendo di no.

Tutto finto: qui non si muove il mouse e non si apre niente.

    python tests/test_avvisi.py
"""
import contextlib
import os
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp())

from app import avvisi, cornice, elementi, mano, pc_guardia, pc_schermo as S, posto, riscontro  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:700]}"))


def el(t, n, x=100, y=100, **k):
    return {"t": t, "n": n, "x": x, "y": y, "z": (x - 40, y - 10, x + 40, y + 10), "p": False, "v": "", "c": False, "s": "", **k}


# ---- le parole
for n in ("Non ora", "Più tardi", "Forse più tardi", "Salta", "No, grazie", "Continua senza accedere", "Inizia senza i tuoi dati", "Not now", "Maybe later", "Skip for now", "Start without your data",
          "Continue without signing in", "Nicht jetzt", "Später", "Ohne Anmeldung fortfahren", "Pas maintenant", "Continuer sans se connecter", "Ahora no", "Omitir por ahora", "Agora não", "Niet nu",
          "Fortsæt uden konto", "Fortsett uten konto", "Nie teraz", "Не сейчас", "後で", "稍后", "나중에", "ليس الآن", "Όχι τώρα", "Şimdi değil", "×  Skip"):
    ver(avvisi.NO.match(n), f"«{n}» dice di no")
for n in ("OK", "Continua", "Accetta", "Avanti", "Rifiuta", "Elimina", "Fine", "Chiudi", "Installa", "Continue", "Accept all", "Salva", "No", "Annulla", "Compra senza", "Senza titolo - Blocco note", "Salta la fila con Premium e paga"):
    ver(not avvisi.NO.match(n), f"«{n}» lo decide l'AI")
for n in ("Rifiuta tutti", "Continua senza accettare", "Solo necessari", "Usa solo i cookie necessari", "Reject all", "Only necessary cookies", "Alle ablehnen", "Tout refuser", "Rechazar todo", "Rejeitar tudo",
          "Alles weigeren", "Avvisa alla", "Odrzuć wszystkie", "Отклонить все", "すべて拒否"):
    ver(avvisi._COOKIE_NO.match(n) and avvisi.risponde_ai_cookie(n), f"cookie: «{n}»")
ver(not avvisi.risponde_ai_cookie("Avanti") and not avvisi.risponde_ai_cookie("") and not avvisi.risponde_ai_cookie(None) and avvisi.risponde_ai_cookie("Accetta tutto") and avvisi.risponde_ai_cookie("Gestisci preferenze"),
    "si sa quando Jack sta gia' rispondendo lui")

# ---- quale pulsante
benvenuto = [el("Text", "Ti diamo il benvenuto in Edge"), el("Button", "Accedi", 300, 400), el("Button", "Inizia senza i tuoi dati", 300, 450)]
ver(avvisi.benvenuto(benvenuto)["n"] == "Inizia senza i tuoi dati", "il benvenuto si toglie senza accedere")
ver(avvisi.benvenuto([el("ListItem", "Riga"), *benvenuto]) is None and avvisi.benvenuto([*benvenuto, *(el("Button", f"B{i}") for i in range(14))]) is None, "in una finestra piena di cose «Salta» e' un comando suo")
banner = [el("Text", "Usiamo i cookie per migliorare il sito", 500, 700), el("Button", "Accetta tutti", 700, 740), el("Button", "Rifiuta", 600, 740), el("Edit", "Nome", 300, 200), el("Button", "Prenota", 300, 400)]
ver(avvisi.cookie(banner)["n"] == "Rifiuta", "ai cookie si dice di no")
ver(avvisi.cookie([banner[0], banner[2]]) is None and avvisi.cookie([el("Text", "Richiesta di ferie di Anna Verdolini"), *banner[1:3]]) is None, "un «Rifiuta» qualunque non si tocca")
ver(elementi._avviso_davanti([el("Text", "Novità"), el("Button", "Continua", 1, 1), el("Button", "Non ora", 2, 2)])["n"] == "Non ora" and elementi._avviso_davanti([el("Button", "Continua")])["n"] == "Continua",
    "nel suggerimento all'AI prima il pulsante che dice di no")


# ---- il giro intero, con una finestra finta
class Schermo:
    """Le finestre una dopo l'altra: cliccando il pulsante giusto si passa alla successiva."""

    def __init__(self, *scene, fermo=False):
        self.scene, self.i, self.fermo, self.cliccati = [list(s) for s in scene], 0, fermo, []

    def letto(self):
        return {"hwnd": 7, "finestra": f"Finestra {self.i}", "elementi": self.scene[self.i]}

    def clicca(self, a):
        self.cliccati.append(a["nome"])
        if not self.fermo:
            self.i += 1
        return f"Cliccato «{a['nome']}».\n\nAdesso, finestra «Finestra {self.i}»\n1. elenco {self.i}"


@contextlib.contextmanager
def finto(s, davanti=7, toccato=False, clicca=None):
    era = (riscontro.ultimo_letto, S.clicca_elemento, posto._davanti, mano.toccato, cornice.muove)
    riscontro.ultimo_letto, S.clicca_elemento, posto._davanti, mano.toccato, cornice.muove = s.letto, clicca or s.clicca, lambda: davanti, lambda: toccato, lambda *_: None
    try:
        yield
    finally:
        riscontro.ultimo_letto, S.clicca_elemento, posto._davanti, mano.toccato, cornice.muove = era


pagina = [el("Edit", "Nome"), el("Button", "Prenota")]
APERTO = "Aperto «edge».\n\nAdesso, finestra «Finestra 0»\n1. vecchio elenco"
s = Schermo(benvenuto, banner, pagina)
with finto(s):
    t = S._via_gli_avvisi("apri", {"cosa": "edge"}, APERTO)
ver(s.cliccati == ["Inizia senza i tuoi dati", "Rifiuta"], "aprendo qualcosa: via il benvenuto e poi i cookie", s.cliccati)
ver(t.startswith("Aperto «edge». (Davanti c'era un avviso: l'ho tolto con «Inizia senza i tuoi dati».) (Ai cookie ho risposto «Rifiuta».)") and t.endswith("1. elenco 2") and "vecchio elenco" not in t,
    "a Jack arrivano l'elenco nuovo e che cosa e' stato tolto", t)
s = Schermo(benvenuto, pagina, fermo=True)
with finto(s):
    t = S._via_gli_avvisi("apri", {"cosa": "edge"}, APERTO)
ver(len(s.cliccati) == 1 and "tolto" not in t and t.startswith("Aperto «edge».\n\nAdesso"), "se non se ne va non si insiste e non si dice di averlo tolto", (s.cliccati, t))
s = Schermo([el("Text", "Novita'"), el("Button", "OK"), el("Button", "Continua")], pagina)
with finto(s):
    ver(S._via_gli_avvisi("apri", {}, APERTO) == APERTO and not s.cliccati, "«OK» e «Continua» non li preme da solo")
for nome, a, scene, voluti in (("clicca_elemento", {"nome": "Cerca"}, (banner, pagina), ["Rifiuta"]), ("clicca_elemento", {"nome": "Accetta tutti"}, (banner, pagina), []),
                               ("clicca_elemento", {"nome": "Cerca"}, (benvenuto, pagina), []), ("finestre", {}, (banner, pagina), []), ("finestre", {"porta_davanti": "Edge"}, (banner, pagina), ["Rifiuta"]),
                               ("scrivi_testo", {"testo": "x"}, (banner, pagina), []), ("scrivi_testo", {"testo": "x", "invio": True}, (banner, pagina), ["Rifiuta"]), ("elementi", {}, (banner, pagina), []),
                               ("scorri", {}, (banner, pagina), [])):
    s = Schermo(*scene)
    with finto(s):
        S._via_gli_avvisi(nome, a, "Fatto.\n\nAdesso, finestra «x»")
    ver(s.cliccati == voluti, f"{nome} {a}: {voluti or 'niente'}", s.cliccati)
for come, k in (("davanti c'e' un'altra finestra", {"davanti": 8}), ("l'utente sta usando il mouse", {"toccato": True})):
    s = Schermo(benvenuto, pagina)
    with finto(s, **k):
        ver(S._via_gli_avvisi("apri", {}, APERTO) == APERTO and not s.cliccati, f"{come}: non si tocca niente")


def rifiuta(_a):
    raise pc_guardia.Vietato("no")


with finto(Schermo(benvenuto, pagina), clicca=rifiuta):
    ver(S._via_gli_avvisi("apri", {}, APERTO) == APERTO, "se la guardia dice di no, l'avviso resta e lo si legge")
with finto(Schermo(benvenuto, pagina)):
    ver(S._via_gli_avvisi("apri", {}, "PAUSA: l'utente sta usando il PC") == "PAUSA: l'utente sta usando il PC", "in pausa niente")

print("TUTTO OK" if all(esiti) else "CI SONO ERRORI")
sys.exit(0 if all(esiti) else 1)
