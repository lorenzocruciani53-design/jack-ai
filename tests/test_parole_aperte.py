"""Una parola cambiata dappertutto nel testo aperto davanti (app/parole_aperte.py), con un programma finto: nessuna finestra vera viene toccata.

    python tests/test_parole_aperte.py"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
for _n in ("SUPABASE_URL", "SUPABASE_KEY", "SUPABASE_SERVICE_KEY", "GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY", "NVIDIA_API_KEY"):
    os.environ[_n] = ""

from app import mano, parole_aperte as P, pc_guardia, pc_schermo as S, posto, tastiera  # noqa: E402

male = []


def ver(cosa: str, vero) -> None:
    print(("OK   " if vero else "FAIL ") + cosa)
    if not vero:
        male.append(cosa)


class Programma:
    """Un programma che scrive testo semplice, coi suoi tasti."""
    __name__ = "finto"

    def __init__(self, testo, titolo="invitati.txt - Notepad", riquadro=True, tipo="Document", posti=10 ** 9, segno=True, salva="fatto", capo="\r\n", aspetto=False, sordo=False):
        self.testo, self.titolo, self.riquadro, self.tipo, self.posti = testo, titolo, riquadro, tipo, posti
        self.segno, self.come_salva, self.capo, self.aspetto, self.sordo = segno, salva, capo, aspetto, sordo
        self.scelto, self.prima, self.tasti, self.clic, self.appunti, self.numero, self.sporco = False, None, [], [], "la mia nota copiata", 77, False
        self.cursore = True
        self.tocco, self.pause, self.visto, self.afferra = False, 0, testo, False

    def pronto(self, **_k):
        """La guardia di Jack: un tasto di cui nessuno ha detto «l'ho premuto io» e' dell'utente; e se intanto il testo e' cambiato, si ferma."""
        if self.tocco or self.afferra and "ctrl+v" in self.tasti:
            self.pause += 1
            if self.afferra or self.testo != self.visto:
                raise mano.Cambiato("Non ho toccato niente: l'utente ha usato il PC e la finestra non e' piu' come l'avevi vista.")

    @property
    def nome(self):
        return ("*" if self.sporco and self.segno else "") + self.titolo

    def click(self, x, y):
        self.clic.append((x, y))
        self.cursore = self.tocco = True

    def hotkey(self, *t):
        self.tasti.append("+".join(t))
        self.tocco = True
        if t == ("ctrl", "a"):
            self.scelto = True
        elif t == ("ctrl", "c") and self.scelto and not self.sordo:
            self.appunti = self.testo
        elif t == ("ctrl", "v") and not self.sordo:
            self.prima = self.testo
            self.testo = (self.appunti if self.scelto else self.testo + self.appunti).replace("\r\n", "\n").replace("\n", self.capo)[:self.posti]
            self.scelto, self.sporco = False, True
        elif t == ("ctrl", "z") and self.prima is not None:
            self.testo, self.prima = self.prima, None
        elif t == ("ctrl", "up" if P.mac.SU_MAC else "home"):   # sul Mac «Inizio» scorre e basta: il testo resta scelto
            self.scelto = False
        elif t == ("ctrl", "s"):
            if self.come_salva == "fatto":
                self.sporco = False
            elif self.come_salva == "chiede":
                self.numero, self.titolo, self.sporco = 78, "Salva con nome", False


def prova(p: Programma, a: dict, sistema="windows"):
    """-> (la risposta, l'errore)"""
    def incolla(pg, t):
        com_erano, p.appunti = p.appunti, t
        p.hotkey("ctrl", "v")
        if sistema == "windows":
            return {"prima": com_erano}
        p.appunti = com_erano
        return None

    def in_appunti(t):
        era, p.appunti = p.appunti, t
        return {"prima": era}
    S._pg, S.finestra_davanti, S._dopo, S._si_lascia_usare, S._incolla, S._negli_appunti = lambda: p, lambda: p.nome, lambda _s: " (DOPO)", lambda _f: None, incolla, in_appunti
    S._tutto_scelto = lambda: None
    S.finestre = lambda q: (p.__setattr__("davanti", q["porta_davanti"]), f"Ora e' davanti «{p.nome}»." if q["porta_davanti"].lower() in p.nome.lower() else "Nessuna finestra aperta con quel nome.")[1]
    posto.pronto, posto._davanti = p.pronto, lambda: p.numero
    posto._rileggi, posto.letto = dict, lambda _d: p.__setattr__("visto", p.testo)
    mano.mio, mano.aspetta = lambda *_a: p.__setattr__("tocco", False), lambda *_a: None
    pc_guardia.scrivi, pc_guardia.tasti, pc_guardia.puntato = lambda *_a: None, lambda *_a: None, lambda *_a: [{"t": p.tipo}] if p.tipo else []
    P._riquadro = lambda _f: {"h": 5, "classe": "Edit", "z": (0, 0, 400, 300), "cursore": p.cursore} if p.riquadro else None
    P._testo_di, P._appunti, P._ha_un_aspetto = lambda _h: p.testo, lambda: p.appunti, lambda: p.aspetto
    tastiera.rimetti = lambda c: c and p.__setattr__("appunti", c["prima"])
    tastiera.negli_appunti = lambda t: p.__setattr__("appunti", t)
    P.mac.scrivi_appunti = lambda t: p.__setattr__("appunti", t)
    P.mac.altrove, P.mac.SU_MAC = (lambda: sistema != "windows"), sistema == "mac"
    try:
        return P.cambia(a), ""
    except S.ErroreSchermo as exc:
        return "", str(exc)


LISTA = "Invitati al compleanno\r\nMario Rossi\r\nAnna Rossi\r\nGino Rossini\r\nTavolo ROSSI: 4 posti\r\n"
VOGLIO = {"al_posto_di": "Rossi", "testo": "Russo"}

p = Programma(LISTA)
r, e = prova(p, VOGLIO)
ver("cambia tutte le volte, solo la parola intera", p.testo == LISTA.replace("Mario Rossi\r", "Mario Russo\r").replace("Anna Rossi\r", "Anna Russo\r"))
ver("«Rossini» resta com'era", "Gino Rossini" in p.testo)
ver("dice che cosa ha cambiato e quante volte", r.startswith("CAMBIATO e riletto in «invitati.txt - Notepad»") and "2 volte" in r and "«Mario Rossi» → «Mario Russo»" in r)
ver("«ROSSI» scritto in un altro modo resta, come nei file, e lo dice", "C'e' ancora «ROSSI»" in r)
p = Programma("ROSSI MARIO\r\nROSSI ANNA\r\n")
r, e = prova(p, VOGLIO)
ver("tutto maiuscolo: diventa RUSSO", p.testo == "RUSSO MARIO\r\nRUSSO ANNA\r\n" and "C'e' ancora" not in r)
p = Programma(LISTA)
r, e = prova(p, VOGLIO)
ver("dice che non l'ha salvato", "Non l'ho salvato" in r and "ctrl+s" not in p.tasti)
ver("alla fine il testo non resta scelto", not p.scelto and p.tasti[-1] == "ctrl+home")
ver("gli appunti dell'utente tornano com'erano", p.appunti == "la mia nota copiata")

p = Programma(LISTA)
r, e = prova(p, {**VOGLIO, "finestra": "*invitati.txt - Notepad", "salva": True})
ver("con «salva» preme ctrl+s e guarda se il segno di «da salvare» se ne va", "SALVATO" in r and p.tasti[-1] == "ctrl+s" and not p.sporco)
ver("la finestra si cerca senza l'asterisco, che va e viene", p.davanti == "invitati.txt - Notepad")
p = Programma(LISTA, salva="no")
r, e = prova(p, {**VOGLIO, "salva": True})
ver("se il segno resta non dice che e' salvato", "SALVATO" not in r and "c'e' ancora il segno" in r)
p = Programma(LISTA, titolo="Senza titolo - Blocco note", salva="chiede")
r, e = prova(p, {**VOGLIO, "salva": True})
ver("un testo mai salvato apre «Salva con nome»: lo dice, e non dice salvato", "Salva con nome" in r and "non e' ancora finito" in r and "SALVATO" not in r)
p = Programma(LISTA, segno=False)
r, e = prova(p, {**VOGLIO, "salva": True})
ver("un programma che non mette nessun segno: dice solo che ha premuto ctrl+s", "SALVATO" not in r and "Premuto ctrl+s" in r)

p = Programma(LISTA)
r, e = prova(p, {"al_posto_di": "Bianchi", "testo": "Neri"})
ver("una parola che non c'e': niente cambiato, e lo dice", not r and e.startswith("Non ho cambiato niente") and "Bianchi" in e and p.testo == LISTA and "ctrl+v" not in p.tasti)
p = Programma("Mario Russo\r\n")
r, e = prova(p, VOGLIO)
ver("gia' cambiata: lo dice e non tocca niente", not r and "«Russo» c'e' gia'" in e and "ctrl+v" not in p.tasti)
p = Programma("Mario Rossi Verdolini\r\n")
r, e = prova(p, {"al_posto_di": "Rossi", "testo": "Rossi Verdolini"})
ver("«Rossi» → «Rossi Verdolini», e c'e' gia': niente «Rossi Verdolini Verdolini»", r.startswith("Era gia' cosi'") and "ctrl+v" not in p.tasti)
p = Programma(LISTA)
r, e = prova(p, {**VOGLIO, "finestra": "spesa.txt"})
ver("la finestra che ha detto non c'e'", r.startswith("NON CAMBIATO") and p.testo == LISTA and not p.tasti)
p = Programma(LISTA)
r, e = prova(p, {"al_posto_di": "", "testo": "Russo"})
ver("senza la parola da cambiare non fa niente", "al_posto_di" in e and not p.tasti)
p = Programma(LISTA)
r, e = prova(p, {"al_posto_di": "«Rossi»", "testo": "«Russo»"})
ver("le virgolette dell'AI non finiscono nel testo", "Mario Russo" in p.testo and "«" not in p.testo)
p = Programma("Costo: 480 euro\r\nTotale 1480 euro\r\nAcconto 480,00\r\n")
r, e = prova(p, {"al_posto_di": "480", "testo": "510"})
ver("un numero: 1480 non e' 480", "Costo: 510 euro" in p.testo and "1480" in p.testo)
p = Programma("Ciao Anna, a domani.\r\n")
r, e = prova(p, {"al_posto_di": "a domani", "testo": "a lunedì 😀 perché"})
ver("accenti e faccine", p.testo == "Ciao Anna, a lunedì 😀 perché.\r\n")

p = Programma(LISTA, posti=30)
r, e = prova(p, VOGLIO)
ver("un programma che ne prende solo un pezzo: si torna indietro e si dice", not r and "ctrl+z" in p.tasti and p.testo == LISTA and "ho premuto ctrl+z" in e)
p = Programma(LISTA, sordo=True)
r, e = prova(p, VOGLIO)
ver("un programma che non prende niente: niente ctrl+z, e lo dice", not r and "ctrl+z" not in p.tasti and "non ha preso il testo nuovo" in e)
p = Programma(LISTA)
p.cursore = False
r, e = prova(p, VOGLIO)
ver("se il cursore non e' nel testo ci clicca", p.clic == [(200, 150)] and "Mario Russo" in p.testo)

for titolo in ("Lettera.docx - Word", "Senza nome 1 - LibreOffice Writer", "Posta in arrivo - Gmail - Google Chrome", "Conti.xlsx - Excel"):
    p = Programma(LISTA, titolo=titolo, riquadro=False)
    r, e = prova(p, VOGLIO)
    ver(f"«{titolo}»: niente toccato, e dice come si fa", not r and not p.tasti and "Trova e sostituisci" in e and p.testo == LISTA)
p = Programma(LISTA, titolo="Gestionale Verdolini", riquadro=False, tipo="DataItem")
r, e = prova(p, VOGLIO)
ver("in una tabella non si incolla niente", not r and not p.tasti and "non e' in un testo" in e)
p = Programma(LISTA, titolo="appunti - Notepad++", riquadro=False, tipo="Edit")
r, e = prova(p, VOGLIO)
ver("un editor senza riquadro di Windows: seleziona, copia, cambia e rimette", "Mario Russo" in p.testo and "Rossini" in p.testo and r.startswith("CAMBIATO") and p.appunti == "la mia nota copiata")
p = Programma(LISTA, titolo="Relazione", riquadro=False, tipo="Document", aspetto=True)
r, e = prova(p, VOGLIO)
ver("un testo coi grassetti: non si tocca", not r and "ctrl+v" not in p.tasti and "aspetto" in e and p.appunti == "la mia nota copiata")

for sistema, titolo in (("mac", "invitati.txt — TextEdit"), ("linux", "*invitati.txt (~/Documenti) - gedit"), ("linux", "invitati.txt - Mousepad"), ("linux", "invitati.txt (Documenti) - Editor di testo")):
    p = Programma(LISTA.replace("\r\n", "\n"), titolo=titolo, riquadro=False, capo="\n")
    r, e = prova(p, {**VOGLIO, "salva": True}, sistema)
    ver(f"{sistema}, «{titolo}»", p.testo == LISTA.replace("\r\n", "\n").replace("Mario Rossi\n", "Mario Russo\n").replace("Anna Rossi\n", "Anna Russo\n") and r.startswith("CAMBIATO"))
    ver(f"{sistema}: gli appunti tornano com'erano", p.appunti == "la mia nota copiata")
    p = Programma(LISTA.replace("\r\n", "\n"), titolo=titolo, riquadro=False, capo="\n")
    r, e = prova(p, {"al_posto_di": "Bianchi", "testo": "Neri"}, sistema)
    ver(f"{sistema}: la parola non c'e', e il testo non resta tutto scelto (un tasto dopo lo cancellerebbe)", not r and "non c'e'" in e and not p.scelto and "ctrl+v" not in p.tasti)
p = Programma(LISTA, titolo="Terminale", riquadro=False, tipo="Document")
r, e = prova(p, VOGLIO, "linux")
ver("linux: in un programma che non si conosce non si tocca", not r and not p.tasti)

# Sul Blocco note vero e su TextEdit vero (25/12/2026): i tasti premuti da Jack passavano per una mossa dell'utente, e il testo cambiato non veniva mai salvato
for sistema, titolo, riquadro in (("windows", "invitati.txt - Notepad", True), ("windows", "appunti - Notepad++", False), ("mac", "invitati.txt — TextEdit", False), ("linux", "invitati.txt - Mousepad", False)):
    p = Programma(LISTA, titolo=titolo, riquadro=riquadro, tipo="Edit")
    r, e = prova(p, {**VOGLIO, "salva": True}, sistema)
    ver(f"{sistema}, «{titolo}»: non si ferma ad aspettare se stesso, e salva", r.startswith("CAMBIATO") and p.tasti[-1] == "ctrl+s" and not p.pause)
p = Programma(LISTA)
p.afferra = True
r, e = prova(p, {**VOGLIO, "salva": True})
ver("se l'utente prende il PC prima del salvataggio, dice che il testo e' cambiato e che non e' ancora salvato", r.startswith("CAMBIATO") and "NON ancora salvato: l'utente ha usato il PC" in r and "Non ho toccato niente" not in r and "ctrl+s" not in p.tasti)

# In una fila di gesti: senza «al_posto_di» la parola nuova finirebbe scritta dov'e' il cursore
from app import passi_pc   # noqa: E402
n, a = passi_pc.chiamata(passi_pc._chiavi({"fai": "scrivi", "al_posto_di": "Rossi", "text": "Russo", "finestra": "invitati", "salva": True}), "schermo", 1)
ver("in una fila di gesti la richiesta arriva intera", n == "pc_scrivi_testo" and a == {"testo": "Russo", "al_posto_di": "Rossi", "finestra": "invitati", "salva": True})
ver("e si racconta per quello che e'", passi_pc._breve(n, a) == "metti «Russo» al posto di «Rossi» dappertutto")
try:
    passi_pc.chiamata({"fai": "scrivi", "al_posto_di": "Rossi", "testo": "Russo"}, "browser", 1)
    ver("in una pagina web lo rifiuta", False)
except ValueError as exc:
    ver("in una pagina web lo rifiuta", "solo per un testo aperto" in str(exc))
n, a = passi_pc.chiamata({"fai": "scrivi", "nome": "Cognome", "testo": "Russo", "finestra": "invitati"}, "schermo", 1)
ver("gli altri gesti restano com'erano", a == {"nome": "Cognome", "testo": "Russo"})

grande = "".join(f"Riga {i} di Mario Rossi, tavolo {i % 9}\r\n" for i in range(9000))
p = Programma(grande)
t = time.monotonic()
r, e = prova(p, VOGLIO)
ver(f"novemila righe in {time.monotonic() - t:.2f} s", p.testo.count("Mario Russo") == 9000 and "9000 volte" in r and time.monotonic() - t < 4 and len(r) < 1500)
p = Programma("x" * (P.MASSIMO + 10))
r, e = prova(p, VOGLIO)
ver("troppo lungo: non ci prova", not r and "troppo lungo" in e and "ctrl+v" not in p.tasti)

print("TUTTO OK" if not male else f"{len(male)} DA GUARDARE")
sys.exit(bool(male))
