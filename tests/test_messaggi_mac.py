"""I messaggi con un pulsante solo sul Mac («Seleziona prima un iscritto.», OK): Jack li legge, li racconta e li chiude, provati con un Mac finto (mac_finto.py). I messaggi sono fatti come
quelli veri letti il 25/12/2026; quelli veri: scripts/pc_finti/cose_sportello.py.
    python tests/test_messaggi_mac.py
"""
import time

import mac_finto as M
from mac_finto import El, ver

from app import a_vista, elementi, finestra_file, finestra_file_mac as F, mac, mano, pc_schermo  # noqa: E402

mano.WINDOWS = pc_schermo.WINDOWS = False
pc_schermo._GEO.update(t=time.time() + 10**9, v=[(0, 0, 1440, 900)])
a_vista.aggiungi = lambda dati: dati
_dormi, time.sleep = time.sleep, lambda s: _dormi(min(s, 0.004))
_aspetta = F._aspetta
F._aspetta = lambda vero, secondi: _aspetta(vero, min(secondi, 0.2))
NUMERI = iter(range(100, 9999))


class Programma:
    """«foglio»: il messaggio sta attaccato alla finestra; se no blocca il programma, e per il Mac sta un piano piu' su."""

    def __init__(self, foglio):
        self.foglio, self.fatti, self.aperti, self.sordo, self.resta, self.poi = foglio, [], [], False, False, []
        nomi = ("Rinnova", "Elimina", "Scheda", "Salva")
        self.sua = El("AXWindow", (60, 60, 800, 600), [El("AXButton", (80 + 150 * i, 600, 130, 26), AXTitle=n, su={"AXPress": lambda e: getattr(self, e.a["AXTitle"].lower())()}) for i, n in enumerate(nomi)],
                      AXTitle="Palestra", AXSubrole="AXStandardWindow", AXModal=False)
        self.app = M.programma(70, "Palestra", self.sua)
        M.FINESTRE[:] = [M.finestra(next(NUMERI), 70, "Palestra", 60, 60, 800, 600)]
        M.STATO.update(davanti=70, a_chi=self.evento)

    def apri(self, *pezzi, di_chi=70):
        padre = self.sua if self.foglio else self.app
        el = El("AXSheet" if self.foglio else "AXWindow", (300, 150, 292, 204), pezzi, AXIdentifier="_NS:91", AXDescription="avviso", AXTitle="", **({} if self.foglio else {"AXSubrole": "AXDialog", "AXModal": True}))
        el.a["AXParent"] = padre
        padre.a["AXChildren"].append(el)
        if not self.foglio:
            self.app.a["AXWindows"].insert(0, el)
        self.app.a["AXFocusedWindow"] = el
        M.FINESTRE.insert(0, {**M.finestra(next(NUMERI), di_chi, "", 300, 150, 292, 204, 0 if self.foglio else 8), "suo": el})
        self.aperti.append(el)

    def messaggio(self, detto, *pulsanti, chi="action-button-", in_piu=()):
        def premuto(e):
            self.fatti.append(e.a["AXTitle"])
            if not self.resta:
                self.chiudi()
        self.apri(El("AXImage", (400, 160, 66, 66), AXDescription="Palestra avviso"), El("AXStaticText", (310, 240, 254, 18), AXValue=detto), *in_piu,
                  *(El("AXButton", (310 + 130 * i, 310, 120, 30), AXTitle=n, AXIdentifier=f"{chi}{len(pulsanti) - i}", su={"AXPress": premuto}) for i, n in enumerate(pulsanti)))

    def chiudi(self):
        el = self.aperti.pop()
        el.a["AXParent"].a["AXChildren"].remove(el)
        if el in self.app.a["AXWindows"]:
            self.app.a["AXWindows"].remove(el)
        M.FINESTRE[:] = [w for w in M.FINESTRE if w.get("suo") is not el]
        self.app.a["AXFocusedWindow"] = self.sua
        if self.poi:
            self.poi.pop(0)()

    def rinnova(self):
        self.messaggio("Seleziona prima un iscritto.", "OK")

    def elimina(self):
        self.messaggio("Vuoi eliminare l'iscritto Verdolini?", "Annulla", "Elimina")

    def scheda(self):
        self.messaggio("Marta Verdolini, tessera 0021", "Chiudi", chi="_NS:")

    def salva(self):
        self.poi = [lambda: self.messaggio("Scheda stampata.", "OK")]
        self.messaggio("Dati salvati.", "OK")

    def evento(self, e):
        if e.get("tipo") == "kCGEventLeftMouseUp" and not (self.sordo and self.aperti):
            errore, el = M._sotto(self.aperti[-1] if self.aperti else self.app, *e["punto"], None)
            if not errore and "AXPress" in el.su and el.a["AXEnabled"]:
                el.su["AXPress"](el)


def fa(azione, **a):
    r = pc_schermo.esegui("schermo_" + azione, a)
    return str(r.get("testo") or r.get("errore") or r)


def clicca(p, nome):
    p.fatti.clear()
    pc_schermo.leggi_elementi({})
    return fa("clicca_elemento", nome=nome)


for caso, foglio in (("foglio", True), ("da solo", False)):
    print(f"--- {caso}")
    p, da = Programma(foglio), len(M.EVENTI)
    r = clicca(p, "Rinnova")
    ver(p.fatti == ["OK"] and not p.aperti and "il programma ha risposto «Seleziona prima un iscritto.». Aveva solo «OK», e l'ho gia' chiuso." in r and "finestra «Palestra»" in r and "pulsante: Rinnova" in r,
        f"{caso}: il messaggio si legge, si chiude, e si rivede il programma", (p.fatti, r))
    ver(not any(str(e.get("tipo")).endswith("MouseUp") for e in M.EVENTI[da:]), f"{caso}: tutto da dentro, senza mouse", M.EVENTI[-3:])
    r = clicca(p, "Salva")
    ver(p.fatti == ["OK", "OK"] and "«Dati salvati.», poi «Scheda stampata.»" in r, f"{caso}: due di fila", (p.fatti, r))
    r = clicca(p, "Elimina")
    ver(not p.fatti and p.aperti and "Vuoi eliminare" in r and "ho gia' chiuso" not in r, f"{caso}: una domanda resta all'utente", (p.fatti, r))
    ver(F.nel_messaggio(mac.finestre()[0]["numero"], "elimina") is not None and F.nel_messaggio(mac.finestre()[0]["numero"], "OK") is None, f"{caso}: i suoi pulsanti si riconoscono dal nome")

    # scrivere mentre c'e' un messaggio davanti
    a = elementi.avviso_col_cursore()
    ver(a and a["su"] == "Elimina" and set(a["pulsanti"]) == {"Annulla", "Elimina"} and a["testi"] == ["Vuoi eliminare l'iscritto Verdolini?"] and not a["dentro"], f"{caso}: un messaggio davanti si riconosce", a)
    da = len(M.EVENTI)
    r = fa("scrivi_testo", testo="latte, pane")
    ver("NON SCRITTO niente: davanti c'e' un avviso" in r and "«Elimina», «Annulla»" in r and not p.fatti and not any(e.get("tipo") == "tasto" for e in M.EVENTI[da:]), f"{caso}: e non ci si scrive sopra", r)

    # il clic si perde: un messaggio si chiude da dentro, una volta
    p.sordo = True
    r = M.col_mouse(fa, "clicca_elemento", nome="Annulla")
    ver(p.fatti == ["Annulla"] and not p.aperti and "fatto senza" in r, f"{caso}: un clic perso su un messaggio si rifa' da dentro", (p.fatti, r))
    p.sordo = False

    r = clicca(p, "Scheda")
    ver(not p.fatti and p.aperti and "tessera 0021" in r and "ho gia' chiuso" not in r, f"{caso}: una finestra del programma con solo «Chiudi» non e' un messaggio: puo' essere quello che l'utente voleva vedere", (p.fatti, r))
    p.chiudi()

    p.resta = True   # non se ne va: non si dice d'averlo chiuso, e non si ripreme
    r = clicca(p, "Rinnova")
    ver(p.fatti == ["OK"] and "ho gia' chiuso" not in r and "Seleziona prima un iscritto." in r, f"{caso}: se non se ne va non dice di averlo chiuso, e non lo ripreme", (p.fatti, r))
    p.resta = False
    p.chiudi()

print("--- cose da non scambiare")
p = Programma(True)
p.messaggio("Il codice e' 4471.", "OK", in_piu=[El("AXTextField", (310, 270, 200, 22), AXValue="")])
ver(F.messaggio(mac.finestre()[0]["numero"]) is None, "un messaggio con un campo da riempire non e' solo da leggere")
p.chiudi()
ver(F.messaggio(mac.finestre()[0]["numero"]) is None and elementi.avviso_col_cursore() is None, "la finestra del programma non e' un messaggio")
vero = mano.toccato
p.rinnova()
mano.toccato = lambda *a, **k: True
r = pc_schermo._letto_e_chiuso("clicca_elemento", {"nome": "Rinnova"}, "Cliccato «Rinnova».", {"hwnd": 1, "app": "Palestra"})
mano.toccato = vero
ver(r == "Cliccato «Rinnova»." and p.aperti, "se l'utente ha preso il mouse, resta li'", r)
M.fine()
