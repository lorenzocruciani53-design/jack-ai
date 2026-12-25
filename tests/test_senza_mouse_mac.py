"""Usare un programma del Mac senza prendere il mouse (app/senza_mouse_mac.py), provato con un Mac finto (mac_finto.py): una finestra che sta dietro, e i clic di sempre in quella davanti.
Quelli veri: scripts/pc_finti/cose_sportello.py.
    python tests/test_senza_mouse_mac.py
"""
import time

import mac_finto as M
from mac_finto import El, data, tendina, ver

from app import a_vista, elementi, finestra_file_mac as F, mac, mano, pc_schermo, senza_mouse as S, senza_mouse_mac as D

mano.WINDOWS = pc_schermo.WINDOWS = False
pc_schermo._GEO.update(t=time.time() + 10**9, v=[(0, 0, 1440, 900)])
a_vista.aggiungi = lambda dati: dati
_dormi, time.sleep = time.sleep, lambda s: _dormi(min(s, 0.004))
_aspetta = F._aspetta
F._aspetta = lambda vero, secondi: _aspetta(vero, min(secondi, 0.2))
S.PREPARA = 0.1
NOTE = "Prima riga delle note.\nSeconda riga, più lunga: " + "ginnastica dolce il lunedì e il giovedì, " * 9 + "fine."
NUMERI = iter(range(100, 9999))


class Palestra:
    """Un programma con un modulo. «fatti»: quello che gli e' arrivato."""

    def __init__(self, dietro=True):
        self.fatti, self.aperti = [], []
        b = lambda nome, x, y, fa=None, **k: El("AXButton", (x, y, 120, 26), AXTitle=nome, su={"AXPress": fa or (lambda _e: self.fatti.append(nome))}, **k)
        campo = lambda nome, y, v="", ruolo="AXTextField", **k: El(ruolo, (229, y, 222, 28 if ruolo == "AXTextField" else 60), AXDescription=nome, AXValue=v, **k)
        self.nome, self.note, self.fermo = campo("Nome", 105, "Marta"), campo("Note", 140, NOTE, "AXTextArea"), campo("Tessera", 210, "A1", cambia=lambda *_a: 0)
        self.vuoto = campo("Telefono", 240)
        self.nome.a["AXFocused"] = False
        self.spunta = El("AXCheckBox", (229, 275, 140, 20), AXTitle="Newsletter", AXValue=0, su={"AXPress": lambda e: e.a.update(AXValue=1 - e.a["AXValue"])})
        self.reparto = tendina("Reparto", (229, 300, 160, 24), ("Sala pesi", "Nuoto", "Danza"), "Sala pesi", lambda v: self.fatti.append(("Reparto", v)), self.passa_davanti)
        self.sede = El("AXComboBox", (489, 330, 160, 24), AXTitle="Sede", AXValue="Bari")
        self.giorno = El("AXDateTimeArea", (229, 330, 149, 25), AXTitle="Giorno", AXValue=data(2026, 12, 24, 9, 5), AXDateTimeComponents=0xE0)
        self.righe = [El("AXRow", (489, 110 + 24 * i, 300, 24), [El("AXCell", (489, 110 + 24 * i, 300, 24), [El("AXStaticText", (495, 112 + 24 * i, 200, 18), AXValue=n)])], AXSelected=False)
                      for i, n in enumerate(("Verdolini Marta", "Bianchini Ugo"))]
        self.gruppo = El("AXGroup", (60, 420, 800, 200), [b("Conferma", 86, 440), b("Rinnova", 216, 440), b("Spento", 346, 440, AXEnabled=False),
                                                         b("Controlla", 476, 440, self.controlla), b("Salva con nome", 606, 440, self.salva),
                                                         El("AXMenuButton", (86, 480, 120, 26), AXTitle="Altro", su={"AXPress": lambda _e: self.fatti.append("menu")})])
        self.sua = El("AXWindow", (60, 60, 800, 600), [
            self.nome, self.note, self.fermo, self.vuoto, campo("Codice", 360, "x", AXSubrole="AXSecureTextField"), self.spunta, self.reparto, self.giorno, self.sede,
            El("AXTable", (489, 105, 300, 200), self.righe), self.gruppo], AXTitle="Palestra - iscritti", AXSubrole="AXStandardWindow", AXModal=False)
        self.app = M.programma(70, "Palestra", self.sua)
        foglio = El("AXTextArea", (900, 100, 500, 500), AXValue="Cara Marta", AXFocused=True)
        self.altro = M.programma(90, "Scrittura", El("AXWindow", (900, 60, 520, 600), [foglio], AXTitle="Lettera"))
        self.altro.a["AXFocusedUIElement"] = foglio
        sue = [M.finestra(next(NUMERI), 90, "Lettera", 900, 60, 520, 600), M.finestra(next(NUMERI), 70, "Palestra - iscritti", 60, 60, 800, 600)]
        M.FINESTRE[:] = sue if dietro else sue[::-1]
        M.STATO.update(davanti=90 if dietro else 70, a_chi=self.evento, cursore=(1000.0, 400.0))
        M.EVENTI.clear()

    def passa_davanti(self):
        """Aprendo il menu di una tendina la finestra viene davanti a tutte; i tasti a volte restano all'altro programma, a volte no."""
        M.davanti_a_tutte(70, "Palestra - iscritti")
        if self.anche_i_tasti:
            M.STATO["davanti"] = 70

    anche_i_tasti = passa = False

    def sopra(self, el, foglio, titolo=""):
        el.a["AXParent"] = self.sua if foglio else self.app
        el.a["AXParent"].a["AXChildren"].append(el)
        if not foglio:
            self.app.a["AXWindows"].insert(0, el)
        x, y, w, h = el.zona()
        dove = next(i for i, f in enumerate(M.FINESTRE) if f["kCGWindowOwnerPID"] == 70)
        M.FINESTRE.insert(0 if self.passa else dove, {**M.finestra(next(NUMERI), 70, titolo, x, y, w, h), "suo": el})
        if self.passa and self.anche_i_tasti:
            M.STATO["davanti"] = 70
        self.aperti.append(el)
        if M.STATO["davanti"] == 70:   # chi sta dietro non lo dice
            self.app.a["AXFocusedWindow"] = el

    def chiudi(self, che):
        el = self.aperti.pop()
        el.a["AXParent"].a["AXChildren"].remove(el)
        if el in self.app.a["AXWindows"]:
            self.app.a["AXWindows"].remove(el)
        M.FINESTRE[:] = [w for w in M.FINESTRE if w.get("suo") is not el]
        self.app.a["AXFocusedWindow"] = self.sua
        self.fatti.append(che)

    def controlla(self, _e):
        """Un messaggio che ferma il programma: chi l'ha premuto non riceve risposta finche' non lo si chiude."""
        self.fatti.append("Controlla")
        self.sopra(El("AXWindow", (300, 150, 292, 204), [El("AXImage", (400, 160, 66, 66)), El("AXStaticText", (310, 240, 254, 18), AXValue="Seleziona prima un iscritto."),
                                                         El("AXButton", (380, 310, 120, 30), AXTitle="OK", AXIdentifier="action-button-1", su={"AXPress": lambda _e: self.chiudi("OK")})],
                      AXModal=True, AXSubrole="AXDialog", AXTitle=""), False)
        return -25204

    def salva(self, _e):
        self.campo = El("AXTextField", (424, 129, 237, 24), AXIdentifier="saveAsNameTextField", AXDescription="Registra col nome", AXValue="elenco.txt")
        self.sopra(El("AXSheet", (200, 120, 430, 300), [self.campo, El("AXButton", (537, 384, 74, 22), AXTitle="Registra", AXIdentifier="OKButton", su={"AXPress": lambda _e: self.chiudi("Registra")})],
                      AXIdentifier="save-panel"), True)

    def evento(self, e):
        """Il mouse e la tastiera arrivano alla finestra davanti."""
        if e.get("tipo") == "kCGEventLeftMouseUp":
            errore, el = M._sotto(M.PROGRAMMI[M.STATO["davanti"]], *e["punto"], None)
            if not errore and el.a["AXRole"] in ("AXTextField", "AXTextArea"):
                self.col_cursore(el)
            elif not errore and "clic" in el.a:
                el.a["clic"](el)
            elif not errore and "AXPress" in el.su and el.a["AXEnabled"]:
                el.su["AXPress"](el)
        elif e.get("tipo") == "tasto" and e["giu"] and e.get("carattere") and (el := self.app.a.get("AXFocusedUIElement")) is not None:
            el.a["AXValue"] += e["carattere"]

    def col_cursore(self, el):
        for c in (self.nome, self.note, self.vuoto):
            c.a["AXFocused"] = c is el
        self.app.a["AXFocusedUIElement"] = el


def J(azione, **a):
    r = pc_schermo.esegui("schermo_" + azione, a)
    return r["ok"], str(r.get("testo") or r.get("errore") or r)


fermi = lambda: not M.EVENTI and M.STATO["davanti"] == 90 and mac.finestre()[0]["titolo"] == "Lettera"   # niente mouse, niente tasti, e davanti c'e' ancora quella dell'utente
leggi = lambda: J("finestra_leggi", finestra="Palestra")[1]
usa = lambda nome, **k: J("finestra_usa", finestra="Palestra", nome=nome, **k)

print("--- una finestra che sta dietro")
p = Palestra()
t = leggi()
ver(all(x in t for x in ("pulsante: Conferma", "campo di testo: Nome (contiene «Marta»)", "casella: Newsletter", "menu a tendina: Reparto (contiene «Sala pesi»)", "Giorno (una data) (contiene «24/12/2026»)",
                         "Verdolini Marta")) and "Lettera" not in t and fermi(), "si legge da dietro, senza portarla davanti", t)
ok, r = usa("Conferma")
ver(ok and p.fatti == ["Conferma"] and "Premuto: «Conferma», senza mouse" in r and "pulsante: Rinnova" in r and fermi(), "un pulsante si preme una volta, e si rilegge la finestra", (p.fatti, r, M.EVENTI))
ok, r = usa("Nome", testo=" Verdolini")
ver(ok and p.nome.a["AXValue"] == "Marta Verdolini" and "Scritto" in r and fermi(), "in un campo si aggiunge", (p.nome.a["AXValue"], r))
ok, r = usa("Nome", testo="Ugo Bianchini", sostituisci=True)
ver(ok and p.nome.a["AXValue"] == "Ugo Bianchini", "o si mette al posto di quello che c'era", p.nome.a["AXValue"])
ok, r = usa("Note", testo="\nUltima riga.")
ver(ok and p.note.a["AXValue"] == NOTE + "\nUltima riga.", "un testo lungo resta intero, coi suoi a capo", p.note.a["AXValue"][-60:])
ok, r = usa("Tessera", testo="B2", sostituisci=True)
ver(not ok and "non ha preso il testo (adesso contiene «A1»)" in r, "un campo che non prende il testo: non si dice fatto", r)
ok, r = usa("Codice", testo="abc")
ver(not ok and "password" in r.lower(), "le password no", r)
ok, r = usa("Newsletter")
ver(ok and p.spunta.a["AXValue"] == 1 and "Acceso: «Newsletter»" in r, "una casella dice com'e' rimasta", r)
ok, r = usa("Reparto", testo="nuoto")
ver(ok and p.reparto.a["AXValue"] == "Nuoto" and p.fatti[-1] == ("Reparto", "Nuoto") and "Scelto «Nuoto»" in r and fermi(), "una tendina si sceglie dal suo menu, e davanti torna l'altro programma", (p.fatti, r, M.STATO["davanti"]))
p.anche_i_tasti = True
ok, r = usa("Reparto", testo="danza")
ver(ok and p.reparto.a["AXValue"] == "Danza" and fermi(), "anche quando si era preso i tasti", (r, M.STATO["davanti"]))
usa("Reparto", testo="nuoto")
clic_da, mac.clic_da = mac.clic_da, lambda: 0.0   # intanto l'utente ha cliccato
ok, r = usa("Reparto", testo="sala pesi")
ver(ok and fermi(), "se intanto ha cliccato nella sua finestra, davanti torna lei", mac.finestre()[0])
M.STATO["cursore"] = (300.0, 200.0)
usa("Reparto", testo="nuoto")
ver(mac.finestre()[0]["titolo"] == "Palestra - iscritti", "se ha cliccato in quella che Jack sta usando, resta quella", mac.finestre()[0])
mac.clic_da = clic_da
M.STATO["cursore"] = (1000.0, 400.0)
M.davanti_a_tutte(90, "Lettera")
M.STATO["davanti"], p.anche_i_tasti = 90, False
ok, r = usa("Reparto", testo="vela")
ver(not ok and "vela" in r and p.reparto.a["AXValue"] == "Nuoto" and not p.reparto.a["AXChildren"] and fermi(), "una voce che non c'e': il menu si richiude, e davanti torna l'altro programma", r)
fermo_da, S._fermo_da = S._fermo_da, lambda: 1.0
ok, r = usa("Reparto", testo="danza")
ver(not ok and "gli si aprirebbe un menu davanti: aspetta qualche secondo" in r and p.reparto.a["AXValue"] == "Nuoto" and fermi(), "mentre l'utente scrive il menu non gli si apre davanti", r)
S._fermo_da = fermo_da
ok, r = usa("Sede", testo="Lecce")
ver(ok and p.sede.a["AXValue"] == "Lecce" and "Scritto" in r and fermi(), "una tendina dove si scrive si riempie come un campo", (p.sede.a["AXValue"], r))
ok, r = usa("Reparto")
ver(not ok and "dammi «testo»" in r and not p.reparto.a["AXChildren"], "senza dire la voce la tendina non si apre davanti all'utente", r)
ok, r = usa("Altro")
ver(not ok and "apre un menu" in r and "menu" not in p.fatti, "un pulsante che apre un menu nemmeno", (p.fatti, r))
ok, r = usa("Giorno", testo="12 gennaio 2027")
ver(ok and "Messo «12/01/2027»" in r and "contiene «12/01/2027»" in r and fermi(), "una data si mette da dietro", r)
ok, r = usa("Bianchini Ugo")
ver(ok and [x.a["AXSelected"] for x in p.righe] == [False, True] and "Scelto" in r and fermi(), "una riga si sceglie", ([x.a["AXSelected"] for x in p.righe], r))
tabella = p.righe[0].a["AXParent"]
tabella.a["AXSelectedRows"] = lambda: [x for x in p.righe if x.a["AXSelected"]]
for lascia in (True, False):   # dove quella nuova si aggiunge a quelle gia' scelte
    p.righe[0].a["AXSelected"], p.righe[1].a["AXSelected"] = True, False
    tabella.cambia = lambda _el, che, v: [x.a.update(AXSelected=x in v) for x in p.righe if lascia] and 0
    ok, r = usa("Bianchini Ugo")
    scelte = [x.a["AXSelected"] for x in p.righe]
    ver(ok and scelte == [False, True] if lascia else not ok and "solo col mouse" in r,
        "e resta scelta solo lei" if lascia else "se ne restano scelte anche altre non si dice «scelto»: un «Elimina» le toglierebbe tutte", (scelte, r))
ok, r = usa("Spento")
ver(not ok and "spento" in r and p.fatti.count("Spento") == 0, "un pulsante spento no", r)
p.gruppo.a["AXChildren"][1].a["AXTitle"] = "Elimina tutto"
ok, r = usa("Rinnova")
ver(not ok and "adesso c'e' «Elimina tutto»" in r and "Rinnova" not in p.fatti, "se intanto il pulsante e' diventato un altro non si preme", (p.fatti, r))

print("--- le domande aperte sopra")
p = Palestra()
leggi()
ok, r = usa("Controlla")
ver(ok and p.fatti == ["Controlla"] and "NON rifarlo" in r and "Sopra c'e' aperta una domanda" in r and "Seleziona prima un iscritto." in r and "pulsante: OK" in r and "Conferma" not in r and fermi(),
    "un pulsante che apre un messaggio: premuto una volta sola, e si legge il messaggio", (p.fatti, r))
ok, r = usa("OK")
ver(ok and p.fatti == ["Controlla", "OK"] and "pulsante: Conferma" in r and fermi(), "e si chiude da li'", (p.fatti, r))
p.passa = True
for p.anche_i_tasti in (False, True):
    p.fatti.clear()
    leggi()
    ok, r = usa("Controlla")
    ok2, r2 = usa("OK")
    ver(ok and ok2 and p.fatti == ["Controlla", "OK"] and "Seleziona prima un iscritto." in r and fermi(), "un messaggio che passa davanti a tutto" + (", e si prende i tasti," if p.anche_i_tasti else "") +
        " torna dietro: davanti resta la finestra dell'utente", (p.fatti, r, mac.finestre()[0], M.STATO["davanti"]))
p.passa = p.anche_i_tasti = False
altra = El("AXWindow", (300, 300, 300, 200), [], AXTitle="Palestra - corsi", AXSubrole="AXStandardWindow", AXModal=False, AXParent=p.app)
p.app.a["AXWindows"].append(altra)
M.FINESTRE.insert(0, M.finestra(next(NUMERI), 70, "Palestra - corsi", 300, 300, 300, 200))
p.passa = True
J("finestra_leggi", finestra="Palestra - iscritti")
J("finestra_usa", finestra="Palestra - iscritti", nome="Controlla")
ver(mac.finestre()[0]["titolo"] == "", "se l'utente ha davanti un'altra finestra di quel programma il messaggio resta sopra: tiene ferma anche lei", mac.finestre()[:2])
p.chiudi("chiuso")
p.app.a["AXWindows"].remove(altra)
M.FINESTRE.pop(0)
M.davanti_a_tutte(90, "Lettera")
p.passa = False
leggi()
p.controlla(None)
p.fatti.clear()
ok, r = usa("Conferma")
ver(not ok and "si e' aperta, o chiusa, una domanda" in r and not p.fatti, "con un messaggio aperto la finestra sotto risponderebbe «fatto» senza fare niente: lo si dice", (p.fatti, r))
p.chiudi("chiuso dall'utente")
leggi()
p.fatti.clear()
ok, r = usa("Salva con nome")
ver(ok and "Sopra c'e' aperta una domanda" in r and "Registra col nome (contiene «elenco.txt»)" in r, "un foglio attaccato alla finestra si legge anche da dietro", r)
ok, r = usa("Registra col nome", testo="Desktop/fatture.csv", sostituisci=True)
ver(not ok and "solo il nome del file" in r and p.campo.a["AXValue"] == "elenco.txt", "nel nome del file un percorso no", (p.campo.a["AXValue"], r))
ok, r = usa("Registra col nome", testo="fatture.csv", sostituisci=True)
ok2, r2 = usa("Registra")
ver(ok and ok2 and p.campo.a["AXValue"] == "fatture.csv" and p.fatti == ["Registra"] and fermi(), "il nome si', e si conferma", (p.fatti, r, r2))

print("--- quelle che non si toccano")
for pid, nome, titolo, detto in ((91, "Terminal", "marta — -zsh", "terminale"), (92, "SecurityAgent", "Accesso", "di sistema"), (93, "Accesso Portachiavi", "Portachiavi", "di sistema"), (94, "Password", "Tutte", "di sistema")):
    M.programma(pid, nome, El("AXWindow", (100, 100, 500, 400), [El("AXButton", (120, 120, 90, 24), AXTitle="Consenti", su={"AXPress": lambda _e: p.fatti.append("CONSENTI")})], AXTitle=titolo))
    M.FINESTRE.append(M.finestra(next(NUMERI), pid, titolo, 100, 100, 500, 400))
    ok, r = J("finestra_leggi", finestra=titolo)
    ver(not ok and detto in r, f"«{nome}» no", r)
giu = El("AXWindow", (60, 60, 700, 500), AXTitle="Magazzino", AXMinimized=True)
M.programma(95, "Magazzino", giu)
M.NEL_DOCK.append(M.finestra(next(NUMERI), 95, "Magazzino", 60, 60, 700, 500))
ok, r = J("finestra_leggi", finestra="Magazzino")
ver(not ok and "ridotta a icona" in r, "una finestra nel Dock si porta davanti", r)
M.NEL_DOCK.clear()
p = Palestra(dietro=False)
leggi()
fermo_da, S._fermo_da = S._fermo_da, lambda: 1.0
ok, r = usa("Conferma")
ver(not ok and "L'utente sta usando il PC proprio in quella finestra" in r and not p.fatti, "se l'utente ci sta lavorando dentro si aspetta", r)
S._fermo_da = fermo_da

print("--- i clic di sempre, con la finestra davanti")
p = Palestra(dietro=False)
col_mouse = lambda: [e for e in M.EVENTI if "Mouse" in str(e.get("tipo"))]
pc_schermo.leggi_elementi({})
ok, r = J("clicca_elemento", nome="Conferma")
ver(ok and p.fatti == ["Conferma"] and "Cliccato «Conferma»" in r and not M.EVENTI and M.STATO["cursore"] == (1000.0, 400.0), "un pulsante si preme da dentro, una volta: il mouse resta dov'era", (p.fatti, r, M.EVENTI))
ok, r = J("clicca_elemento", nome="Newsletter")
ver(ok and p.spunta.a["AXValue"] == 1 and not M.EVENTI, "una casella anche", (r, M.EVENTI))
ok, r = J("clicca_elemento", nome="Controlla")
ver(ok and p.fatti == ["Conferma", "Controlla", "OK"] and "ha risposto «Seleziona prima un iscritto.»" in r and not M.EVENTI, "se apre un messaggio lo si preme una volta, lo si legge e lo si chiude", (p.fatti, r))
p.fatti.clear()
J("clicca_elemento", nome="Conferma", doppio=True)
ver(col_mouse() and p.fatti == ["Conferma", "Conferma"], "un doppio clic ha bisogno del mouse", (p.fatti, M.EVENTI))

p, volte = Palestra(dietro=False), []
D._SORDI.clear()
p.gruppo.a["AXChildren"][0].su["AXPress"] = lambda _e: volte.append("dentro") and 0
p.gruppo.a["AXChildren"][0].a["clic"] = lambda _e: volte.append("mouse")
pc_schermo.leggi_elementi({})
ok, r = J("clicca_elemento", nome="Conferma")
ver(ok and volte == ["dentro"] and not M.EVENTI, "un pulsante che non mostra niente non si ripreme: potrebbe aver gia' fatto qualcosa", (volte, r))
ok, r = J("clicca_elemento", nome="Conferma")
ver(ok and volte == ["dentro", "mouse"] and M.STATO["cursore"] != (1000.0, 400.0), "ma se Jack lo riprova, la volta dopo usa il mouse", (volte, r))
p.gruppo.a["AXChildren"][1].su["AXPress"] = lambda _e: volte.append("rifiutata") or -25206
p.gruppo.a["AXChildren"][1].a["clic"] = lambda _e: volte.append("col mouse")
volte.clear(); M.EVENTI.clear()
ok, r = J("clicca_elemento", nome="Rinnova")
ver(ok and volte == ["rifiutata", "col mouse"], "se il programma dice che da dentro non si puo', ci va il mouse, una volta", (volte, r))
p.spunta.su["AXPress"], p.spunta.a["clic"] = lambda _e: 0, lambda e: e.a.update(AXValue=1 - e.a["AXValue"])
ok, r = J("clicca_elemento", nome="Newsletter")
ver(ok and p.spunta.a["AXValue"] == 1 and "casella: Newsletter (spuntata" in r, "una casella che e' rimasta com'era si vede: subito col mouse", (p.spunta.a["AXValue"], r))
del p.gruppo.a["AXChildren"][4].su["AXPress"]
p.gruppo.a["AXChildren"][4].a["clic"] = lambda _e: volte.append("solo col mouse")
volte.clear()
J("clicca_elemento", nome="Salva con nome")
ver(volte == ["solo col mouse"], "un pulsante che da dentro non si preme: col mouse", volte)

p = Palestra(dietro=False)
premuti = []
p.sua.a["AXChildren"].append(El("AXWebArea", (500, 330, 300, 80), [El("AXButton", (510, 340, 120, 26), AXTitle="Prenota", su={"AXPress": lambda _e: premuti.append("dentro")}, clic=lambda _e: premuti.append("mouse"))],
                                AXParent=p.sua))
pc_schermo.leggi_elementi({})
J("clicca_elemento", nome="Prenota")
ver(premuti == ["mouse"], "nei siti si clicca col mouse", premuti)

print("--- scrivere nella finestra davanti")
p = Palestra(dietro=False)
pc_schermo.leggi_elementi({})
p.vuoto.cambia = lambda el, che, v: p.col_cursore(el) if che == "AXFocused" else el.a.update({che: v})
ok, r = J("scrivi_testo", nome="Telefono", testo="0612345")
ver(ok and p.vuoto.a["AXValue"] == "0612345" and not col_mouse(), "in un campo vuoto il cursore ci va senza cliccare", (p.vuoto.a["AXValue"], r, col_mouse()))
ok, r = J("scrivi_testo", nome="Reparto", testo="Danza")
ver(ok and p.reparto.a["AXValue"] == "Danza" and not col_mouse(), "una tendina non muove il mouse", (r, col_mouse()))
ok, r = J("scrivi_testo", nome="Giorno", testo="3 marzo 2027")
ver(ok and "Messo «03/03/2027»" in r and not col_mouse(), "e nemmeno una data", (r, col_mouse()))
J("scrivi_testo", nome="Nome", testo=" Verdolini")
ver(col_mouse() and p.nome.a["AXValue"].startswith("Marta"), "in un campo gia' pieno, dove si aggiunge, si clicca: il testo di prima resta", (p.nome.a["AXValue"], len(col_mouse())))
p.vuoto.cambia = lambda *_a: 0
p.vuoto.a["AXValue"], p.vuoto.a["AXFocused"] = "", False
M.EVENTI.clear()
J("scrivi_testo", nome="Telefono", testo="0699")
ver(col_mouse() and p.vuoto.a["AXValue"] == "0699", "se il cursore da dentro non ci va, si clicca", (p.vuoto.a["AXValue"], len(col_mouse())))
M.fine()
