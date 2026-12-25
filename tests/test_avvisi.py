"""Il benvenuto di un programma, una novita', l'avviso dei cookie davanti a quello che Jack ha appena aperto (24/12/2026): si tolgono da soli, dicendo di no.

Tutto finto: qui non si muove il mouse e non si apre niente.

    python tests/test_avvisi.py
"""
import contextlib
import os
import pathlib
import sys
import tempfile
import types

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


# ---- il secondo benvenuto di Edge: due pallini, e il pulsante spento finche' non se ne sceglie uno (25/12/2026)
def due_pallini(si, no, avanti, scelta="", ferma=False):
    return [el("Text", "Rendi tuo il browser: consentici di salvare la tua attività di esplorazione"), el("RadioButton", si, 100, 200, s="non scelta"), el("RadioButton", no, 100, 260, s=scelta or "non scelta"),
            el("Button", avanti, 100, 400, s="" if scelta and not ferma else "spento")]


for si, no, avanti in (("Allow", "Don't allow", "Confirm and continue"), ("Consenti", "Non consentire", "Conferma e continua"), ("Zulassen", "Nicht zulassen", "Bestätigen und fortfahren"),
                       ("Autoriser", "Ne pas autoriser", "Confirmer et continuer"), ("Permitir", "No permitir", "Confirmar y continuar"), ("Permitir", "Não permitir", "Confirmar e continuar"),
                       ("Toestaan", "Niet toestaan", "Bevestigen en doorgaan"), ("許可", "許可しない", "確認して続行"), ("Разрешить", "Не разрешать", "Подтвердить и продолжить")):
    s = Schermo(due_pallini(si, no, avanti), due_pallini(si, no, avanti, "scelta"), pagina)
    with finto(s):
        t = S._via_gli_avvisi("apri", {"cosa": "edge"}, APERTO)
    ver(s.cliccati == [no, avanti] and t.endswith("1. elenco 2") and t.count("l'ho tolto con") == 1, f"«{si}» o «{no}»: dice di no e va avanti", (s.cliccati, t))
s = Schermo(due_pallini("Consenti", "Non consentire", "Conferma e continua"), due_pallini("Consenti", "Non consentire", "Conferma e continua", "scelta", ferma=True), pagina)
with finto(s):
    S._via_gli_avvisi("apri", {"cosa": "edge"}, APERTO)
ver(s.cliccati == ["Non consentire"], "se il pulsante resta spento non insiste", s.cliccati)
for scena in ([el("RadioButton", "Uomo", s="non scelta"), el("RadioButton", "Donna", s="non scelta"), el("Button", "Continua")], [el("RadioButton", "Non consentire", s="non scelta"), el("Button", "Continua")],
              [*due_pallini("Consenti", "Non consentire", "Elimina tutto")], [el("ListItem", "Riga"), *due_pallini("Consenti", "Non consentire", "Conferma")]):
    ver(avvisi.benvenuto(scena) is None, f"«{scena[0]['n'][:20]}» e «{scena[-1]['n']}»: non si tocca", avvisi.benvenuto(scena))


def rifiuta(_a):
    raise pc_guardia.Vietato("no")


with finto(Schermo(benvenuto, pagina), clicca=rifiuta):
    ver(S._via_gli_avvisi("apri", {}, APERTO) == APERTO, "se la guardia dice di no, l'avviso resta e lo si legge")
with finto(Schermo(benvenuto, pagina)):
    ver(S._via_gli_avvisi("apri", {}, "PAUSA: l'utente sta usando il PC") == "PAUSA: l'utente sta usando il PC", "in pausa niente")

# ---- il programma risponde con un messaggio che ha solo «OK»: si legge, si racconta e si chiude (24/12/2026)
X = el("Button", "Chiudi", 500, 10, cornice="chiudi")


def messaggio(detto, *tasti, **k):
    return [X, el("Image", ""), *(el("Text", r) for r in detto.split("\n")), *(el("Button", t, 300, 300, **k) for t in tasti or ("OK",))]


for detto, tasti in (("Seleziona prima un iscritto.", ()), ("Cliente salvato.", ("Chiudi",)), ("Il file è stato esportato in Documenti.", ("Ho capito",)), ("No row selected", ("OK",)), ("Bitte wählen Sie einen Kunden", ("Schließen",)),
                     ("Selecione um cliente", ("Fechar",)), ("请先选择会员", ("确定",)), ("会員を選んでください", ("閉じる",)), ("회원을 선택하세요", ("확인",)), ("Выберите клиента", ("ОК",)), ("اختر العضو أولاً", ("موافق",)), ("בחר לקוח", ("אישור",)),
                     ("Nome, cognome e telefono\nsono obbligatori.", ("OK",))):
    t = avvisi.solo_da_leggere(messaggio(detto, *tasti))
    ver(t and t[0]["t"] == "Button" and t[1] == " ".join(detto.split()), f"solo da leggere: «{detto[:40]}»", t)
for detto, tasti in (("Eliminare il cliente?", ()), ("Vuoi salvare?", ("Sì", "No")), ("Il computer verrà riavviato.", ()), ("Il file verra' eliminato.", ()), ("Stai per cancellare 12 righe.", ()), ("Your computer will restart now", ()),
                     ("Premi OK per continuare", ()), ("Per pagare 49,00 € premi il pulsante", ()), ("Il totale da pagare è 49,00 €", ("OK",)), ("Accetti le condizioni", ()), ("Aggiornamento pronto", ("Riavvia",)), ("Novità", ("Continua",)),
                     ("Licenza d'uso", ("Accetto",)), ("Fatto", ("OK", "Apri cartella")), ("", ()), ("Your account is about to be deleted", ()), ("Click OK to install", ()),
                     ("Invio in corso: 3 di 20 fatture. Non spegnere il computer.", ("Chiudi",)), ("Uploading 3 of 20 files...", ("Close",)), ("Attendere prego", ()), ("Copia: 45%", ("Chiudi",)), ("Salva il lavoro prima di continuare: il programma si chiude.", ()),
                     ("Codice di recupero: 8842-1190-3321. Annotalo adesso.", ("Chiudi",)), ("Firma digitale: appoggia la carta sul lettore", ()), ("Il periodo di prova è finito: da oggi si rinnova a 9,99 al mese", ()), ("Bitte warten", ("Schließen",))):
    t = avvisi.solo_da_leggere(messaggio(detto, *tasti))
    ver(t is None, f"decide l'AI: «{detto}» {tasti}", t)
ver(avvisi.solo_da_leggere([*messaggio("Inserisci il nome"), el("Edit", "Nome")]) is None and avvisi.solo_da_leggere([*messaggio("Elenco"), *(el("Text", f"riga {i}") for i in range(9))]) is None, "con un campo, o pieno di scritte, non e' un messaggio")

CLIC = "Cliccato «Rinnova abbonamento...». (CONTROLLO: davanti adesso c'e' un'altra finestra, «FitLago».)\n\nAdesso, finestra «FitLago»\n1. pulsante: OK\n2. testo: Seleziona prima un iscritto."
ISCRITTI = [el("DataItem", "0021 | Carla Fontana"), el("Button", "Rinnova abbonamento...")]


class Palestra:
    """La finestra del programma (10), e i messaggi uno dopo l'altro (20, 21…)."""

    def __init__(self, *messaggi, fermo=False, app="fitlago.exe", di_windows=True, caricando=False):
        self.messaggi, self.i, self.fermo, self.app, self.premuti, self.di_windows, self.caricando = list(messaggi), 0, fermo, app, [], di_windows, caricando

    def davanti(self):
        return 20 + self.i if self.i < len(self.messaggi) else 10

    def letto(self):
        return {"hwnd": self.davanti(), "app": self.app if self.davanti() != 10 else "fitlago.exe", "finestra": "FitLago", "caricando": self.caricando, "elementi": self.messaggi[self.i] if self.i < len(self.messaggi) else ISCRITTI}

    def premi(self, quale, nome):
        self.premuti.append((quale, nome))
        self.i += not self.fermo
        return not self.fermo

    def dopo(self, *_):
        return "\n\nAdesso, finestra «FitLago - Gestione palestra»\n1. voce di elenco: 0021 | Carla Fontana"


@contextlib.contextmanager
def in_palestra(p, toccato=False, no=None):
    da = ((riscontro, "ultimo_letto"), (posto, "_davanti"), (mano, "toccato"), (mano, "mio"), (cornice, "muove"), (riscontro, "posa"), (S, "_dopo"), (S, "WINDOWS"), (S.finestra_file, "premi_nel_messaggio"), (pc_guardia, "premi"),
          (S, "clicca_elemento"), (S.finestra_file, "nel_messaggio"))
    veri = [getattr(m, n) for m, n in da]

    def guardia(*_):
        if no:
            raise no
    for (m, n), v in zip(da, (p.letto, p.davanti, lambda: toccato, lambda: None, lambda *_: None, lambda *_: None, p.dopo, True, p.premi, guardia, lambda a: (p.premi(p.davanti(), a["nome"]), f"Cliccato «{a['nome']}».{p.dopo()}")[1], lambda *_: int(p.di_windows))):
        setattr(m, n, v)
    try:
        yield
    finally:
        for (m, n), v in zip(da, veri):
            setattr(m, n, v)


PRIMA = {"hwnd": 10, "app": "fitlago.exe", "elementi": ISCRITTI}
NOME = {"nome": "Rinnova abbonamento..."}
p = Palestra(messaggio("Seleziona prima un iscritto."))
with in_palestra(p):
    t = S._letto_e_chiuso("clicca_elemento", NOME, CLIC, PRIMA)
ver(p.premuti == [(20, "OK")] and t.startswith("Cliccato «Rinnova abbonamento...». (CONTROLLO: il programma ha risposto «Seleziona prima un iscritto.». Aveva solo «OK», e l'ho gia' chiuso.)\n\nAdesso") and "0021 | Carla Fontana" in t and t.count("Adesso, finestra") == 1,
    "il messaggio si legge, si chiude, e davanti c'e' di nuovo l'elenco degli iscritti", (p.premuti, t))
p = Palestra(messaggio("Dati salvati."), messaggio("Scheda stampata.", "Chiudi"))
with in_palestra(p):
    t = S._letto_e_chiuso("clicca_elemento", {"nome": "Salva"}, CLIC, PRIMA)
ver("«Dati salvati.», poi «Scheda stampata.»" in t and len(p.premuti) == 2, "due messaggi di fila", (p.premuti, t))
for come, p, k, era in (("si apre una domanda", Palestra(messaggio("Vuoi salvare?", "Sì", "No")), {}, PRIMA), ("il messaggio e' di un altro programma", Palestra(messaggio("Batteria scarica."), app="altro.exe"), {}, PRIMA),
                        ("l'utente sta usando il mouse", Palestra(messaggio("Seleziona prima un iscritto.")), {"toccato": True}, PRIMA), ("c'era gia' prima del gesto", Palestra(messaggio("Seleziona prima un iscritto.")), {}, {**PRIMA, "hwnd": 20}),
                        ("e' una finestra fatta dal programma, non un messaggio di Windows (la scheda che l'utente voleva vedere, un elenco disegnato)", Palestra(messaggio("Carla Fontana, tessera 0021", "Chiudi"), di_windows=False), {}, PRIMA),
                        ("sta ancora caricando", Palestra(messaggio("Scheda del cliente", "Chiudi"), caricando=True), {}, PRIMA),
                        ("la guardia dice di no", Palestra(messaggio("Seleziona prima un iscritto.")), {"no": pc_guardia.Vietato("no")}, PRIMA), ("non si sa com'era prima", Palestra(messaggio("Seleziona prima un iscritto.")), {}, None)):
    with in_palestra(p, **k):
        ver(S._letto_e_chiuso("clicca_elemento", NOME, CLIC, era) == CLIC and not p.premuti, f"{come}: resta li', decide l'AI", p.premuti)
p = Palestra(messaggio("Seleziona prima un iscritto."))
with in_palestra(p):
    ver(S._letto_e_chiuso("scorri", {}, CLIC, PRIMA) == CLIC and S._letto_e_chiuso("clicca_elemento", NOME, "PAUSA: aspetto", PRIMA) == "PAUSA: aspetto" and not p.premuti, "scorrendo, o in pausa, niente")
p = Palestra(messaggio("Seleziona prima un iscritto."), fermo=True)
with in_palestra(p):
    ver("chiuso" not in S._letto_e_chiuso("clicca_elemento", NOME, CLIC, PRIMA), "se non se ne va non dice di averlo chiuso", p.premuti)


# --- scrivere sopra un avviso: il cursore sta sul suo pulsante, e lo spazio lo preme (il Blocco note che non trova il file di ieri, 25/12/2026)
class Sopra:
    def __init__(self, testi, pulsanti, campi=(), dentro=True, app="notepad.exe", resta=False, cursore=True, no=None):
        self.come, self.app, self.resta, self.cursore, self.no = {"testi": list(testi), "pulsanti": list(pulsanti), "campi": list(campi), "su": pulsanti[0], "x": 5, "y": 5, "dentro": dentro}, app, resta, cursore, no
        self.aperto, self.premuti, self.riletta = True, [], False

    def premi(self):
        self.premuti.append(self.come["su"]); self.aperto = self.resta

    def avviso(self):
        return {**self.come, "premi": self.premi} if self.aperto else None

    def guardia(self, *_):
        if self.no:
            raise self.no


@contextlib.contextmanager
def col_cursore_su(p):
    da = ((elementi, "avviso_col_cursore", p.avviso), (elementi, "aspetta_cursore", lambda *_: p.cursore), (posto, "_davanti", lambda: 10), (posto, "_rileggi", lambda: {}), (posto, "letto", lambda _d: setattr(p, "riletta", True)),
          (pc_guardia, "premi", p.guardia), (pc_guardia, "finestra", lambda _f: (p.app, "", "")), (mano, "mio", lambda: None), (S, "_dopo", lambda *_: ""), (S, "time", types.SimpleNamespace(time=Orologio(), sleep=lambda _s: None)))
    veri = [getattr(m, n) for m, n, _v in da]
    for m, n, v in da:
        setattr(m, n, v)
    try:
        yield
    finally:
        for (m, n, _v), v in zip(da, veri):
            setattr(m, n, v)


class Orologio:
    ora = 0.0

    def __call__(self):
        self.ora += 0.3; return self.ora


def scrivendo(p):
    with col_cursore_su(p):
        try:
            return S._prima_l_avviso(10)
        except (S.ErroreSchermo, pc_guardia.Vietato) as exc:
            return f"ERRORE {exc}"


NON_LO_TROVO = "Impossibile trovare il file C:\\Documenti\\elenco di ieri.txt."
p = Sopra([NON_LO_TROVO], ["OK"])
t = scrivendo(p)
ver(p.premuti == ["OK"] and p.riletta and t == f" Prima davanti c'era un avviso, «{NON_LO_TROVO}», con solo «OK»: l'ho chiuso.", "c'e' solo da leggere: si chiude, lo si racconta, poi si scrive", (p.premuti, t))
for come, p, dice in (("una domanda", Sopra(["Vuoi salvare le modifiche a elenco?"], ["Salva", "Non salvare", "Annulla"]), "«Salva», «Non salvare», «Annulla»"),
                      ("un avviso dei cookie in una pagina", Sopra(["Questo sito usa i cookie."], ["OK"], app="chrome.exe"), "Prima rispondi a quello"),
                      ("un avviso dei cookie in un programma", Sopra(["Questa applicazione usa i cookie."], ["OK"]), "Prima rispondi a quello"),
                      ("il messaggio di una pagina", Sopra(["Il tuo carrello e' pronto."], ["OK"], app="msedge.exe"), "Prima rispondi a quello"),
                      ("un messaggio di Windows, una finestra a parte", Sopra(["File non trovato."], ["OK"], dentro=False), "Prima rispondi a quello"),
                      ("qualcosa che succede premendo", Sopra(["Il computer verra' riavviato."], ["OK"]), "Prima rispondi a quello"),
                      ("una scheda da riempire, col cursore su «Annulla»", Sopra(["Nuovo contatto"], ["Annulla", "Salva"], ["Nome", "Telefono"], dentro=False), "in quale campo: «Nome», «Telefono»")):
    t = scrivendo(p)
    ver(not p.premuti and t.startswith("ERRORE NON SCRITTO niente") and dice in t, f"{come}: non si preme e non si scrive", (p.premuti, t))
p = Sopra([NON_LO_TROVO], ["OK"], resta=True)
t = scrivendo(p)
ver(len(p.premuti) == 1 and t.startswith("ERRORE NON SCRITTO niente") and "l'ho chiuso" not in t, "se non se ne va non dice di averlo chiuso, e non scrive", (p.premuti, t))
p = Sopra([NON_LO_TROVO], ["OK"], cursore=False)
t = scrivendo(p)
ver(t.startswith("ERRORE NON SCRITTO niente: prima davanti c'era un avviso") and "dicendo il campo" in t, "chiuso l'avviso il cursore non e' in un campo: non si scrive nel vuoto", t)
p = Sopra([NON_LO_TROVO], ["OK"], no=pc_guardia.Vietato("no"))
ver(scrivendo(p) == "ERRORE no" and not p.premuti, "la guardia dice di no: non si preme")
p = Sopra([NON_LO_TROVO], ["OK"]); p.aperto = False
ver(scrivendo(p) == "" and not p.premuti, "nessun avviso: si scrive e basta")



# --- il foglio nuovo, quando il blocco note ha riaperto da solo gli appunti dell'altra volta
class Fogli:
    def __init__(self, dentro, app="notepad.exe", si_apre=True, lento=0):
        self.fogli, self.app, self.si_apre, self.lento, self.tasti = [dentro], app, si_apre, lento, []

    def hotkey(self, *tasti, **_k):
        self.tasti.append(tasti)
        if self.si_apre and tasti == ("ctrl", "n"):
            self.fogli.append("")

    def leggi(self, massimo=20_000):
        if len(self.fogli) > 1 and self.lento:
            self.lento -= 1
            return None if self.lento % 2 else self.fogli[0]
        return self.fogli[-1] if len(self.fogli[-1] or "") < massimo else None   # come quello vero: troppo lungo = non si sa


def foglio(p, avviso=""):
    from app import tastiera
    da = ((elementi, "testo_col_cursore", p.leggi), (posto, "pronto", lambda **_k: None), (posto, "_davanti", lambda: 10), (posto, "_rileggi", lambda: {}), (posto, "letto", lambda _d: None), (tastiera, "vera", lambda _pg: bool(avviso)),
          (tastiera, "insieme", lambda pg, *t: pg.hotkey(*t)), (S, "_prima_l_avviso", lambda _f: avviso), (pc_guardia, "finestra", lambda _f: (p.app, "", "")), (mano, "mio", lambda: None), (S, "_dopo", lambda *_: ""),
          (S, "time", types.SimpleNamespace(time=Orologio(), sleep=lambda _s: None)))
    veri = [getattr(m, n) for m, n, _v in da]
    for m, n, v in da:
        setattr(m, n, v)
    try:
        return S._foglio_nuovo(p)
    except S.ErroreSchermo as exc:
        return f"ERRORE {exc}"
    finally:
        for (m, n, _v), v in zip(da, veri):
            setattr(m, n, v)


p = Fogli("appunto di ieri:\nchiamare Anna")
t = foglio(p)
ver(p.tasti == [("ctrl", "n")] and p.fogli == ["appunto di ieri:\nchiamare Anna", ""] and "«appunto di ieri: chiamare Anna»: quello non l'ho toccato" in t, "c'e' un appunto di ieri: un foglio nuovo, e lo si dice", (p.tasti, t))
for come, p in (("il foglio e' gia' bianco", Fogli("")), ("non si riesce a leggerlo", Fogli(None)), ("non e' un programma che scrive solo testo", Fogli("Gentile cliente", app="winword.exe"))):
    ver(foglio(p) == "" and not p.tasti, f"{come}: si scrive li'", p.tasti)
p = Fogli("")
ver(foglio(p, " Prima davanti c'era un avviso.") == " Prima davanti c'era un avviso." and not p.tasti, "chiuso un avviso, e il foglio e' bianco: resta da dire solo quello")
p = Fogli("riga di un diario\n" * 3000)
ver("«riga di un diario riga di un diario" in foglio(p) and p.tasti == [("ctrl", "n")], "un appunto lunghissimo e' comunque suo: foglio nuovo", p.tasti)
p = Fogli("appunto di ieri", lento=3)
ver("foglio nuovo" in foglio(p) and p.tasti == [("ctrl", "n")], "il foglio nuovo ci mette un attimo: lo si aspetta", p.tasti)
p = Fogli("appunto di ieri", si_apre=False)
t = foglio(p)
ver(t.startswith("ERRORE NON SCRITTO niente: qui c'e' un appunto dell'utente") and len(p.tasti) == 1, "se il foglio nuovo non si apre non si scrive sopra i suoi appunti", t)

print("TUTTO OK" if all(esiti) else "CI SONO ERRORI")
sys.exit(0 if all(esiti) else 1)
