"""I messaggi con un pulsante solo su Linux («Seleziona prima un iscritto.», OK): Jack li legge, li racconta e li chiude, provati con un Linux finto (linux_finto.py). I messaggi sono fatti
come quelli veri di GTK 3, GTK 4, libadwaita («adw») e Qt letti il 25/12/2026; quelli veri: scripts/pc_finti/cose_sportello.py.
    python tests/test_messaggi_linux.py
"""
import time

import linux_finto as L
from linux_finto import ATTIVA, CURSORE, PRENDE, SI_SCRIVE, Ogg, ver

from app import a_vista, elementi, finestra_file_linux as F, linux, linux_voci as V, mano, pc_schermo  # noqa: E402

pc_schermo.WINDOWS = False
pc_schermo._GEO.update(t=time.time() + 10**9, v=[(0, 0, 1920, 1080)])
a_vista.aggiungi = lambda dati: dati
NUMERI = iter(range(500, 9999))


class Programma:
    def __init__(self, famiglia):
        self.famiglia, self.fatti, self.aperti, self.sordo, self.resta, self.poi = famiglia, [], [], False, False, []
        nomi = ("Rinnova", "Elimina", "Scheda", "Salva")
        self.sua = Ogg(23, "Palestra", (100, 100, 800, 600), [Ogg(43, n, (120 + 150 * i, 600, 130, 30), su={"Click": getattr(self, n.lower())}, stati=[PRENDE], cliccato=lambda _x, _y, f=getattr(self, n.lower()): f())
                                                               for i, n in enumerate(nomi)], stati=[ATTIVA])
        self.programma = L.programma("palestra", self.sua, **{"gtk3": {}, "qt": {"fatto_con": "Qt", "versione": "6.4.2"}}.get(famiglia, {"fatto_con": "GTK", "versione": "4.14.5"}))
        self.numero = next(NUMERI)
        L.APERTE[:] = [L.finestra(self.numero, self.sua, app="Palestra")]
        V._V["finestre"] = {}

    def messaggio(self, detto, *pulsanti, ruolo=2, in_piu=()):
        z = (300, 250, 400, 150)

        def premuto(n):
            def fai(*_):
                self.fatti.append(n)
                if not self.resta:
                    self.chiudi()
            return fai
        tasti = [Ogg(43, n, (310 + 190 * i, 350, 180, 34), su={"Click" if self.famiglia == "gtk3" else "Press": premuto(n)}, stati=[PRENDE, *([CURSORE] if i == len(pulsanti) - 1 else [])],
                     cliccato=lambda _x, _y, n=n: None if self.sordo else premuto(n)()) for i, n in enumerate(pulsanti)]
        testo = Ogg(29, detto, (380, 270, 248, 19))
        riga, colonna = lambda *f: Ogg(39, "", z, f, stati=[14]), lambda *f: Ogg(39, "", z, f, stati=[29])
        titolo = {"gtk3": "", "qt": "Palestra"}.get(self.famiglia, "Scheda" if ruolo == 16 else "" if self.famiglia == "gtk4" else detto)
        if self.famiglia == "gtk3":
            sua = Ogg(ruolo, "Information", z, [Ogg(20, "", z, [Ogg(20, "", z, [Ogg(26, "Information", (320, 270, 16, 16)), Ogg(20, "", z, [testo, *in_piu])]), Ogg(20, "", z, [Ogg(20, "", z, tasti)])])],
                      stati=[ATTIVA, 16])
        elif self.famiglia in ("gtk4", "adw"):   # un pulsante ha dentro la sua scritta
            for t in tasti:
                t.metti(Ogg(29, t.nome, t.zona))
            if self.famiglia == "gtk4":
                sua = Ogg(16, titolo, z, [colonna(colonna(riga(colonna(testo, *in_piu))), riga(riga(*tasti)))], stati=[16])
            else:
                sua = Ogg(23, titolo, z, [Ogg(16, "", z, [colonna(Ogg(49, "", z, [colonna(testo, *in_piu)], stati=[PRENDE]), Ogg(50, "", (300, 340, 400, 1), stati=[14]), colonna(*tasti))])], stati=[ATTIVA, 16])
        else:
            sua = Ogg(ruolo, "Palestra", z, [Ogg(29, "", (320, 270, 48, 48)), testo, *in_piu, Ogg(39, "", (310, 345, 380, 44), tasti)], stati=[ATTIVA])
        self.programma.metti(sua)
        L.APERTE.insert(0, L.finestra(next(NUMERI), sua, titolo=titolo, app="python3" if self.famiglia == "gtk4" else "Palestra", di=self.numero, blocca=True))   # con Wayland
        self.aperti.append(sua)
        L.il_cursore_a(tasti[-1])
        V._V["cursore"] = None

    def chiudi(self):
        sua = self.aperti.pop()
        sua.via()
        L.APERTE[:] = [w for w in L.APERTE if w["sua"] is not sua]
        if self.poi:
            self.poi.pop(0)()

    def rinnova(self, *_):
        self.messaggio("Seleziona prima un iscritto.", "OK")

    def elimina(self, *_):
        self.messaggio("Vuoi eliminare l'iscritto Verdolini?", "Annulla", "Elimina")

    def scheda(self, *_):
        self.messaggio("Marta Verdolini, tessera 0021", "Chiudi", ruolo=16)

    def salva(self, *_):
        self.poi = [lambda: self.messaggio("Scheda stampata.", "OK")]
        self.messaggio("Dati salvati.", "OK")


def fa(azione, **a):
    r = pc_schermo.esegui("schermo_" + azione, a)
    return str(r.get("testo") or r.get("errore") or r)


def clicca(p, nome):
    p.fatti.clear()
    pc_schermo.leggi_elementi({})
    return fa("clicca_elemento", nome=nome)


def davanti():
    return linux.finestre()[0]["numero"]


for famiglia in ("gtk3", "gtk4", "adw", "qt"):
    print(f"--- {famiglia}")
    p = Programma(famiglia)
    r = clicca(p, "Rinnova")
    ver(p.fatti == ["OK"] and not p.aperti and "il programma ha risposto «Seleziona prima un iscritto.». Aveva solo «OK», e l'ho gia' chiuso." in r and "pulsante: Rinnova" in r,
        f"{famiglia}: il messaggio si legge, si chiude, e si rivede il programma", (p.fatti, r))
    r = clicca(p, "Salva")
    ver(p.fatti == ["OK", "OK"] and "«Dati salvati.», poi «Scheda stampata.»" in r, f"{famiglia}: due di fila", (p.fatti, r))
    r = clicca(p, "Elimina")
    ver(not p.fatti and p.aperti and "Vuoi eliminare" in r and "ho gia' chiuso" not in r and "Information" not in r, f"{famiglia}: una domanda resta all'utente", (p.fatti, r))
    ver(F.nel_messaggio(davanti(), "Elimina") is None, f"{famiglia}: con due pulsanti da dentro non si preme")

    a = elementi.avviso_col_cursore()
    ver(a and a["su"] == "Elimina" and a["pulsanti"] == ["Annulla", "Elimina"] and a["testi"] == ["Vuoi eliminare l'iscritto Verdolini?"] and not a["dentro"], f"{famiglia}: un messaggio davanti si riconosce", a)
    da = len(L.EVENTI)
    r = fa("scrivi_testo", testo="latte, pane")
    ver("NON SCRITTO niente: davanti c'e' un avviso" in r and "pulsante «Elimina»" in r and not p.fatti and len(L.EVENTI) == da, f"{famiglia}: e non ci si scrive sopra (lo spazio premerebbe «Elimina»)", (p.fatti, r, L.EVENTI[da:]))
    p.chiudi()

    p.messaggio("Il codice non va bene.", "OK")
    pc_schermo.leggi_elementi({})
    p.sordo = True
    r = fa("clicca_elemento", nome="OK")
    ver(p.fatti == ["OK"] and not p.aperti and "fatto senza" in r, f"{famiglia}: un clic perso su un messaggio con solo «OK» si rifa' da dentro", (p.fatti, r))
    p.sordo = False

    r = clicca(p, "Scheda")
    ver(not p.fatti and p.aperti and "tessera 0021" in r and "ho gia' chiuso" not in r, f"{famiglia}: una finestra del programma con solo «Chiudi» non e' un messaggio", (p.fatti, r))
    p.chiudi()

    p.resta = True
    r = clicca(p, "Rinnova")
    ver(p.fatti == ["OK"] and "ho gia' chiuso" not in r and "Seleziona prima un iscritto." in r, f"{famiglia}: se non se ne va non dice di averlo chiuso, e non lo ripreme", (p.fatti, r))
    p.resta = False
    p.chiudi()

    p.messaggio("Nome della cartella", "OK", in_piu=[Ogg(61, "", (380, 300, 200, 24), testo="", stati=[SI_SCRIVE, PRENDE])])
    ver(F.messaggio(davanti()) is None, f"{famiglia}: con un campo da riempire non e' solo da leggere")
    p.chiudi()
    p.messaggio("Scegli il file", "OK", in_piu=[Ogg(98, "", (380, 300, 200, 24), [Ogg(32, "uno", (380, 300, 200, 24))])])
    ver(F.messaggio(davanti()) is None, f"{famiglia}: e nemmeno con un elenco")
    p.chiudi()
    ver(F.messaggio(davanti()) is None and elementi.avviso_col_cursore() is None, f"{famiglia}: la finestra del programma non e' un messaggio")
    p.programma.via()
L.fine()
