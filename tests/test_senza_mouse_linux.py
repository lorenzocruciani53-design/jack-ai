"""Usare un programma di Linux senza prendere il mouse (app/senza_mouse_linux.py), provato con un Linux finto (linux_finto.py): la sua finestra sta dietro a quella dell'utente.
Quelli veri: scripts/pc_finti/cose_sportello.py.
    python tests/test_senza_mouse_linux.py
"""
import re
import time

import linux_finto as L
from linux_finto import ATTIVA, CURSORE, MODALE, PIU_RIGHE, PRENDE, SI_SCRIVE, SPUNTATO, SCELTO, Ogg, ver

from app import a_vista, elementi, linux, linux_voci as V, pc_schermo, senza_mouse as S  # noqa: E402

pc_schermo.WINDOWS = False
pc_schermo._GEO.update(t=time.time() + 10**9, v=[(0, 0, 1920, 1080)])
a_vista.aggiungi = lambda dati: dati
S.PREPARA = 0.1
NOTE = "Prima riga delle note.\nSeconda riga, più lunga: " + "ginnastica dolce il lunedì e il giovedì, " * 9 + "fine."
NUMERI = iter(range(500, 9999))


class Palestra:
    """Un programma con un modulo. «fatti»: quello che gli e' arrivato."""

    def __init__(self, dietro=True, fatto_con="gtk", versione="3.24"):
        for p in list(L._radice.figli):
            p.via()
        L.MUTI.clear()
        self.fatti, self.aperti = [], []
        b = lambda nome, x, y, fa=None, stati=(), **k: Ogg(43, nome, (x, y, 120, 30), su={"Click": fa or (lambda: self.fatti.append(nome))}, stati=[PRENDE, *stati], **k)
        campo = lambda nome, y, v="", stati=(SI_SCRIVE, PRENDE), **k: Ogg(61, nome, (229, y, 222, 30), testo=v, stati=stati, **k)
        self.nome, self.note, self.fermo = campo("Nome", 105, "Marta"), campo("Note", 140, NOTE, (SI_SCRIVE, PRENDE, PIU_RIGHE)), campo("Tessera", 210, "A1", scritto=lambda _t: None)
        self.fisso = campo("Sigla", 240, "RM", (PRENDE,))
        self.spunta = Ogg(7, "Newsletter", (229, 275, 140, 20), stati=[PRENDE], su={"Click": lambda: self.spunta.stati.symmetric_difference_update({SPUNTATO})})

        def scelta(voce):
            self.reparto.nome = voce.nome
            self.fatti.append(("Reparto", voce.nome))
        voci = Ogg(33, "", (0, 0, 0, 0), [Ogg(35, n, (0, 0, 0, 0), su={"Click": lambda n=n: scelta(self.trova(n))}) for n in ("Sala pesi", "Nuoto", "Danza")])
        self.reparto = Ogg(11, "Sala pesi", (229, 300, 160, 24), [voci], stati=[PRENDE], su={"Press": lambda: self.fatti.append("TENDINA APERTA")})
        self.giorno = Ogg(52, "", (229, 330, 149, 25), stati=[SI_SCRIVE, PRENDE], testo="24/12/2026", valore=[0.0, 0.0, 0.0],
                          scritto=lambda t: setattr(self.giorno, "testo", t if re.fullmatch(r"\d\d/\d\d/\d{4}", t) else self.giorno.testo))
        self.righe = [Ogg(32, n, (489, 110 + 24 * i, 300, 24), stati=[PRENDE]) for i, n in enumerate(("Verdolini Marta", "Bianchini Ugo"))]
        self.elenco = Ogg(31, "", (489, 105, 300, 200), self.righe)
        self.conferma, self.rinnova = b("Conferma", 86, 440), b("Rinnova", 216, 440)
        self.sua = Ogg(23, "Palestra - iscritti", (60, 60, 800, 600), [
            Ogg(29, "Giorno", (120, 330, 90, 25)), self.nome, self.note, self.fermo, self.fisso, Ogg(40, "Codice", (229, 360, 222, 30), testo="xx", stati=[SI_SCRIVE, PRENDE]), self.spunta, self.reparto,
            self.giorno, self.elenco, self.conferma, self.rinnova, b("Spento", 346, 440, stati=[-L.ACCESO, -L.SENSIBILE]),
            b("Controlla", 476, 440, self.controlla), b("Verifica", 606, 440, lambda: self.controlla(muto=True)), Ogg(43, "Sordo", (736, 440, 100, 30), stati=[PRENDE]),
            Ogg(129, "Altro", (86, 490, 120, 30), stati=[PRENDE], su={"Click": lambda: self.fatti.append("menu")}),
            Ogg(62, "Esporta", (86, 530, 120, 30), [Ogg(35, "In un file", (0, 0, 0, 0), stati=[-L.SI_VEDE])], stati=[PRENDE], su={"Click": lambda: self.fatti.append("menu")}),
            Ogg(43, "Invia", (216, 530, 120, 30), [Ogg(62, "Invia", (216, 530, 120, 30), stati=[PRENDE], su={"Click": lambda: self.fatti.append("menu")})], stati=[42]),
            Ogg(43, "Stampa", (346, 530, 120, 30), stati=[PRENDE], su={"ShowMenu": lambda: self.fatti.append("menu"), "SetFocus": lambda: None}),
            Ogg(95, "Pagina", (300, 480, 300, 60), [Ogg(129, "Opzioni", (310, 490, 120, 30), stati=[PRENDE], su={"Click": lambda: self.fatti.append("Opzioni")})])], stati=[ATTIVA])
        self.programma = L.programma("palestra", self.sua, fatto_con=fatto_con, versione=versione)
        self.foglio = Ogg(61, "Testo", (900, 100, 500, 500), testo="Cara Marta", stati=[SI_SCRIVE, PRENDE, CURSORE])
        self.altro = L.programma("scrittura", Ogg(23, "Lettera", (900, 60, 520, 600), [self.foglio], stati=[ATTIVA]), processo=90)
        L.programma("gnome-shell", Ogg(69, "", (0, 0, 1920, 32), [Ogg(29, "Dec 25 13:03", (110, 4, 120, 24))], stati=[ATTIVA]), processo=55)   # la barra di GNOME: nessun titolo
        self.numero = next(NUMERI)
        sue = [L.finestra(next(NUMERI), self.altro.figli[0], app="Scrittura", processo=90), L.finestra(self.numero, self.sua, app="Palestra")]
        L.APERTE[:] = sue if dietro else sue[::-1]
        V._V["finestre"], V._V["cursore"] = {}, None
        S._LETTI.clear()
        L.EVENTI.clear()
        L.FATTI.clear()

    passa, processo = False, 77   # un messaggio nuovo passa davanti a tutto? di che processo e' la sua finestra?

    def trova(self, nome):
        return next(o for o in self.reparto.tutti() if o.nome == nome and o is not self.reparto)

    def controlla(self, *_, muto=False):
        """Un messaggio che ferma il programma. «muto»: finche' non lo si chiude non risponde piu' a nessuno, nemmeno a chi legge il messaggio."""
        self.fatti.append("Verifica" if muto else "Controlla")
        z = (300, 250, 400, 150)
        sua = Ogg(2, "Palestra", z, [Ogg(29, "Seleziona prima un iscritto.", (380, 270, 248, 19)), Ogg(39, "", (310, 345, 380, 44), [Ogg(43, "OK", (500, 350, 180, 34), su={"Press": self.chiudi}, stati=[PRENDE])])],
                  stati=[MODALE])
        self.programma.metti(sua)
        dove = next(i for i, w in enumerate(L.APERTE) if w["numero"] == self.numero)
        L.APERTE.insert(0 if self.passa else dove, L.finestra(next(NUMERI), sua, titolo="" if muto else "Palestra", app="Palestra", processo=self.processo, di=self.numero, blocca=True))
        self.aperti.append(sua)
        if muto:
            L.MUTI.add(":1.9")
        return "muto"

    def chiudi(self, *_):
        sua = self.aperti.pop()
        sua.via()
        if L.APERTE[0]["sua"] is sua:   # la tastiera passa a chi l'aveva aperta
            linux.linux_x11.metti_davanti(self.numero)
        L.APERTE[:] = [w for w in L.APERTE if w["sua"] is not sua]
        self.fatti.append("OK")


def J(azione, **a):
    r = pc_schermo.esegui("schermo_" + azione, a)
    return r["ok"], str(r.get("testo") or r.get("errore") or r)


def fermi():
    """Niente mouse, niente tasti, e davanti c'e' ancora la finestra dell'utente col suo cursore."""
    return not L.EVENTI and linux.finestre()[0]["titolo"] == "Lettera" and CURSORE in p.foglio.stati


leggi = lambda: J("finestra_leggi", finestra="Palestra - iscritti")[1]
usa = lambda nome, **k: J("finestra_usa", finestra="Palestra - iscritti", nome=nome, **k)

print("--- una finestra che sta dietro")
p = Palestra()
t = leggi()
ver(all(x in t for x in ("pulsante: Conferma", "campo di testo: Nome (contiene «Marta»)", "casella: Newsletter", "menu a tendina: ", "«Sala pesi»" if "«Sala pesi»" in t else "Sala pesi", "24/12/2026",
                         "Verdolini Marta")) and "Lettera" not in t and fermi(), "si legge da dietro, senza portarla davanti", t)
ok, r = usa("Conferma")
ver(ok and p.fatti == ["Conferma"] and "Premuto: «Conferma», senza mouse" in r and "pulsante: Rinnova" in r and fermi(), "un pulsante si preme una volta, e si rilegge la finestra", (p.fatti, r, L.EVENTI))
ok, r = usa("Nome", testo=" Verdolini")
ver(ok and p.nome.testo == "Marta Verdolini" and "Scritto" in r and fermi(), "in un campo si aggiunge", (p.nome.testo, r))
ok, r = usa("Nome", testo="Ugo Bianchini", sostituisci=True)
ver(ok and p.nome.testo == "Ugo Bianchini", "o si mette al posto di quello che c'era", p.nome.testo)
ok, r = usa("Note", testo="\nUltima riga.")
ver(ok and p.note.testo == NOTE + "\nUltima riga.", "un testo lungo resta intero, coi suoi a capo", (p.note.testo[-60:], r))
ok, r = usa("Tessera", testo="B2", sostituisci=True)
ver(not ok and "non ha preso il testo (adesso contiene «A1»)" in r, "un campo che non prende il testo: non si dice fatto", r)
ok, r = usa("Sigla", testo="MI", sostituisci=True)
ver(not ok and "solo con la tastiera" in r and p.fisso.testo == "RM", "un campo che da dentro non si scrive lo si dice", r)
ok, r = usa("Codice", testo="abc")
ver(not ok and "password" in r.lower(), "le password no", r)
ok, r = usa("Newsletter")
ver(ok and SPUNTATO in p.spunta.stati and "Acceso: «Newsletter»" in r, "una casella dice com'e' rimasta", r)
ok, r = usa("Newsletter")
ver(ok and SPUNTATO not in p.spunta.stati and "Spento: «Newsletter»" in r, "e si toglie", r)
nome = next(m[1] for m in re.finditer(r"menu a tendina: ([^(\n]*?)(?: \(|\n|$)", leggi()))
ok, r = usa(nome, testo="nuoto")
ver(ok and p.reparto.nome == "Nuoto" and "TENDINA APERTA" not in p.fatti and "Scelto «Nuoto»" in r and fermi(), "una tendina si sceglie senza aprirla", (nome, p.fatti, r))
nome = next(m[1] for m in re.finditer(r"menu a tendina: ([^(\n]*?)(?: \(|\n|$)", leggi()))
ok, r = usa(nome)
ver(not ok and "dammi «testo»" in r and "TENDINA APERTA" not in p.fatti, "senza dire la voce la tendina non si apre davanti all'utente", r)
ok, r = usa("Giorno", testo="12 gennaio 2027")
ver(ok and p.giorno.testo == "12/01/2027" and "Messo «12/01/2027»" in r and fermi(), "una data si mette da dietro", (p.giorno.testo, r))
ok, r = usa("Bianchini Ugo")
ver(ok and [SCELTO in x.stati for x in p.righe] == [False, True] and "Scelto" in r and fermi(), "una riga si sceglie", r)
def scegli(come, *gia):
    p.elenco.altro["sceglie"] = come
    for riga in p.righe:
        (riga.stati.add if riga in gia else riga.stati.discard)(SCELTO)
    leggi()
    return (*usa("Bianchini Ugo"), [SCELTO in x.stati for x in p.righe])


ok, r, scelte = scegli("tante", p.righe[0])
ver(ok and scelte == [False, True] and "Scelto" in r and fermi(), "dove se ne possono scegliere tante resta scelta solo lei, come con un clic", (scelte, r))
for gia in (p.righe[:1], p.righe):
    ok, r, scelte = scegli("sempre", *gia)
    ver(not ok and "solo col mouse" in r, "se ne restano scelte anche altre non si dice «scelto»: un «Elimina» le toglierebbe tutte", (scelte, r))
p.programma.altro.update(fatto_con="Qt", versione="6.5")
ok, r, scelte = scegli("una", p.righe[0])
ver(not ok and "solo col mouse" in r and scelte == [True, False], "in un programma di Qt no: accenderebbe la riga, ma lui lavorerebbe su quella di prima", (scelte, r))
p.programma.altro.update(fatto_con="gtk", versione="3.24")
leggi()
for nome, di in (("Altro", "che lo dice"), ("Esporta", "di GTK 3"), ("Invia", "di GTK 4"), ("Stampa", "di Qt")):
    ok, r = usa(nome)
    ver(not ok and "apre un menu" in r and "menu" not in p.fatti, f"un pulsante {di} che apre un menu nemmeno: si aprirebbe davanti all'utente", (p.fatti, r))
ok, r = usa("Opzioni")
ver(ok and p.fatti[-1] == "Opzioni" and fermi(), "quello di un sito si': il suo menu sta dentro la pagina", (p.fatti, r))
ok, r = usa("Spento")
ver(not ok and "spento" in r and "Spento" not in p.fatti, "un pulsante spento no", r)
ok, r = usa("Sordo")
ver(not ok and "si preme solo col mouse" in r, "un pulsante che da dentro non si preme lo si dice", r)
p.rinnova.nome = "Elimina tutto"
ok, r = usa("Rinnova")
ver(not ok and "adesso c'e' «Elimina tutto»" in r and "Rinnova" not in p.fatti, "se intanto il pulsante e' diventato un altro non si preme", (p.fatti, r))

p.reparto.figli.clear()
nome = next(m[1] for m in re.finditer(r"menu a tendina: ([^(\n]*?)(?: \(|\n|$)", leggi()))
ok, r = usa(nome, testo="danza")
ver(not ok and "si cambia solo con la finestra davanti" in r and p.reparto.nome == "Nuoto", "una tendina che da dentro non si cambia (quelle di Qt) lo si dice", (nome, r))

print("--- le domande aperte sopra")
p = Palestra()
leggi()
ok, r = usa("Controlla")
ver(ok and p.fatti == ["Controlla"] and "NON rifarlo" in r and "Sopra c'e' aperta una domanda" in r and "Seleziona prima un iscritto." in r and "pulsante: OK" in r and "Conferma" not in r and fermi(),
    "un pulsante che apre un messaggio: premuto una volta sola, e si legge il messaggio", (p.fatti, r))
ok, r = usa("OK")
ver(ok and p.fatti == ["Controlla", "OK"] and "pulsante: Conferma" in r and fermi(), "e si chiude da li'", (p.fatti, r))
p.passa = True
for p.processo, di in ((77, ""), (88, ", anche se la sua finestra e' di un altro (quelle dei file),")):
    p.fatti.clear()
    leggi()
    ok, r = usa("Controlla")
    ok2, r2 = usa("OK")
    ver(ok and ok2 and p.fatti == ["Controlla", "OK"] and "Seleziona prima un iscritto." in r and fermi(), f"un messaggio che passa davanti a tutto{di} torna dietro: davanti resta la finestra dell'utente",
        (p.fatti, r, [w["titolo"] for w in L.APERTE]))
p.processo = 77
libero = linux.linux_x11.mouse_premuto
linux.linux_x11.mouse_premuto = lambda: True
for L.STATO["mouse"], resta, che in (((1000, 300), False, "se intanto l'utente clicca nella sua finestra torna dietro lo stesso"), ((400, 300), True, "se clicca li' resta davanti: ce l'ha voluto lui")):
    leggi()
    usa("Controlla")
    ver((linux.finestre()[0]["titolo"] == "Palestra") is resta, che, [w["titolo"] for w in L.APERTE])
    p.chiudi()
    linux.metti_davanti(next(w["numero"] for w in L.APERTE if w["titolo"] == "Lettera"))
linux.linux_x11.mouse_premuto = libero
L.APERTE.insert(0, L.finestra(next(NUMERI), Ogg(23, "Palestra - corsi", (300, 300, 300, 200)), app="Palestra"))
leggi()
usa("Controlla")
ver(linux.finestre()[0]["titolo"] == "Palestra", "se l'utente ha davanti un'altra finestra di quel programma il messaggio resta sopra: tiene ferma anche lei", [w["titolo"] for w in L.APERTE])
p.chiudi()
L.APERTE[:] = [w for w in L.APERTE if w["titolo"] != "Palestra - corsi"]
linux.metti_davanti(next(w["numero"] for w in L.APERTE if w["titolo"] == "Lettera"))
p.passa = False
leggi()
p.controlla()
p.fatti.clear()
ok, r = usa("Conferma")
ver(not ok and "si e' aperta, o chiusa, una domanda" in r and not p.fatti, "con un messaggio aperto la finestra sotto non si usa", (p.fatti, r))
p.chiudi()
leggi()
p.fatti.clear()
ok, r = usa("Verifica")
ver(ok and p.fatti == ["Verifica"] and "NON rifarlo" in r and "da qui non si legge" in r and "portala davanti con pc_finestre" in r and fermi(), "un programma che col messaggio aperto non risponde piu' a nessuno: premuto una volta, e lo si dice",
    (p.fatti, r))
ok, r = J("finestra_leggi", finestra="Palestra - iscritti")
ver(not ok and "da qui non si legge" in r, "e lo si dice anche a leggerlo", r)

p = Palestra(fatto_con="Qt", versione="6.4")
leggi()
p.controlla()
L.APERTE[1]["blocca"] = False   # con Wayland le finestrelle di Qt dicono di chi sono, e basta
wayland, schermo = linux.wayland, linux._schermo
linux._schermo = lambda: linux.linux_x11
for vero in (True, False):
    linux.wayland = lambda vero=vero: vero
    r = leggi()
    ver(("Seleziona prima un iscritto." in r and "Conferma" not in r) is vero, "con Wayland un messaggio di Qt vale come domanda anche se non lo dice" if vero else "con X11 no: li' lo direbbe", r)
linux.wayland, linux._schermo = wayland, schermo
p.chiudi()

print("--- quelle che non si toccano")
for i, (app, titolo, detto) in enumerate((("xfce4-terminal", "marta@casa: ~", "terminale"), ("gcr-prompter", "Sblocca il portachiavi", "di sistema"), ("seahorse", "Password e chiavi", "di sistema"),
                                          ("polkit-gnome-authentication-agent-1", "Autenticazione", "di sistema"), ("kwalletd6", "KDE Wallet Service", "di sistema"),
                                          ("org.freedesktop.impl.portal.desktop.kde", "Controllo remoto", "di sistema"), ("xdg-desktop-portal-gnome", "Condividi lo schermo", "di sistema"))):
    p = Palestra()
    sua = Ogg(23, titolo, (100, 100, 500, 400), [Ogg(43, "Consenti", (120, 120, 90, 24), su={"Click": lambda: p.fatti.append("CONSENTI")}, stati=[PRENDE])])
    L.programma(app, sua, processo=101 + i)
    L.APERTE.append(L.finestra(next(NUMERI), sua, app=app, processo=101 + i))
    ok, r = J("finestra_leggi", finestra=titolo)
    ver(not ok and detto in r, f"«{app}» no", r)
guarda, S.finestra_file.guarda = S.finestra_file.guarda, lambda numero: {"h": numero}
ok, r = J("finestra_leggi", finestra="Condividi lo schermo")
ver(ok and "Consenti" in r, "ma «Apri» e «Salva con nome», che le mostra lo stesso programma, si'", r)
S.finestra_file.guarda = guarda
p = Palestra()
for come, detto in (("ridotta", "ridotta a icona"), ("altrove", "su un'altra scrivania")):
    L.APERTE[1] = {**L.finestra(p.numero, p.sua, app="Palestra"), come: True}
    ok, r = J("finestra_leggi", finestra="Palestra - iscritti")
    ver(not ok and detto in r, f"una finestra {detto} si porta davanti", r)
p = Palestra(dietro=False)
leggi()
fermo_da, S._fermo_da = S._fermo_da, lambda: 1.0
ok, r = usa("Conferma")
ver(not ok and "L'utente sta usando il PC proprio in quella finestra" in r and not p.fatti, "se l'utente ci sta lavorando dentro si aspetta", r)
S._fermo_da = fermo_da

print("--- la connessione che cade mentre si da' un comando")
manda, collega, mandati = V._manda, V._collega, []


def cade(_c, domande, _secondi):
    mandati.append(domande)
    if len(mandati) == 1:
        raise ConnectionResetError
    return ["risposta"] * len(domande)


V._manda, V._collega = cade, lambda: None
COMANDO = (":1.9", "/x", "org.a11y.atspi.Action", "DoAction", "i", (0,))
DOMANDA = (":1.9", "/x", "org.a11y.atspi.Accessible", "GetState", "", ())
V.GESTO["quando"] = 0.0
ver(L.CHIEDI_VERO([COMANDO], 1.0, una_volta=True) == [None] and len(mandati) == 1, "un comando non si ripete: non si sa se era arrivato", mandati)
ver(V.GESTO["quando"] > 0, "e resta segnato che Jack ha toccato qualcosa: la foto dello schermo di prima non vale piu'")
mandati.clear(); V.GESTO["quando"] = 0.0
ver(L.CHIEDI_VERO([DOMANDA], 1.0) == ["risposta"] and len(mandati) == 2 and not V.GESTO["quando"], "una domanda si', e non e' un gesto", mandati)
V._manda, V._collega = manda, collega
L.fine()
