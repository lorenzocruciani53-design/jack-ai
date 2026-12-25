"""Le finestre «Apri» e «Salva con nome» di Linux (app/finestra_file_linux.py), provate con un Linux finto (linux_finto.py): GTK 3, il portale di GNOME (GTK 4), Qt e KDE, fatte come quelle vere
lette il 25/12/2026. I file pero' nascono davvero, in una cartella di prova. Quelle vere: scripts/pc_finti/cose_sportello.py.
    python tests/test_file_linux.py
"""
import os
import threading
import time
from pathlib import Path

import linux_finto as L
from linux_finto import ATTIVA, CURSORE, DATI, PRENDE, SCELTO, SI_SCRIVE, SPUNTATO, SENSIBILE, ACCESO, SI_VEDE, Ogg, ver

for c in ("Desktop", "Documents", "Downloads", "Documents/Progetto"):
    (DATI / c).mkdir(parents=True, exist_ok=True)

from app import a_vista, file_pc, finestra_file, finestra_file_linux as F, linux_voci as V, pc_schermo, riscontro  # noqa: E402

file_pc.WINDOWS = False
file_pc._VERE.clear()
pc_schermo.WINDOWS = False
pc_schermo._GEO.update(t=time.time() + 10**9, v=[(0, 0, 1920, 1080)])
a_vista.aggiungi = lambda dati: dati
finestra_file.ATTESA, finestra_file._LENTO = 0.3, 0.3
PREMUTO = 20
os.chdir(DATI)   # i percorsi del Linux finto non hanno un disco: vale quello dove si sta
CASA, SPENTO = DATI.resolve(), (-ACCESO, -SENSIBILE)
NUMERI = iter(range(500, 9999))


class Programma:
    """Un programma con «Salva con nome» e «Apri». «famiglia»: chi gli disegna quelle finestre. Ricorda dove ha salvato e che cosa ha aperto."""

    def __init__(self, famiglia, parole=("Save", "Open", "Cancel"), dove="Documents"):
        self.nuovo, famiglia = famiglia.endswith(" nuovo"), famiglia.split()[0]   # Qt nuovo: la tendina della cartella si chiama «Look in», e la cartella e' quello che c'e' scelto
        self.famiglia, (self.salva, self.apri, self.annulla) = famiglia, parole
        self.cartella, self.fatti, self.sordo, self.lento = CASA / dove, [], False, 0
        self.sua = Ogg(23, "Sportello", (100, 100, 700, 560), [Ogg(43, "Conferma", (120, 500, 120, 30), su={"Click": lambda: self.fatti.append("conferma")})], stati=[ATTIVA])
        self.programma = L.programma("sportello", self.sua, **({"fatto_con": "Qt"} if famiglia in ("qt", "kde") else {}))
        self.numero = next(NUMERI)
        self.portale = L.programma("xdg-desktop-portal-gnome", processo=63, fatto_con="GTK", versione="4.14.5") if famiglia == "gnome" else self.programma
        if famiglia == "gnome":   # la scrivania: una finestra senza nome, che si vede sempre
            self.scrivania = L.programma("gnome-shell", Ogg(69, "", (0, 0, 1920, 1080)), processo=61)
        L.APERTE[:] = [L.finestra(self.numero, self.sua)]
        V._V["finestre"] = {}
        self.dialogo = self.domanda = self.campo = None

    # ---- i pezzi delle finestre
    def _pulsante(self, nome, zona, fa, ruolo=43, stati=(), **altro):
        def cliccato(_x, _y):
            if not self.sordo:
                threading.Timer(self.lento, fa).start() if self.lento else fa()
        return Ogg(ruolo, nome, zona, su={"Click": fa}, stati=[PRENDE, *stati], cliccato=cliccato, **altro)

    def _strada(self, x, y):
        """La fila di pulsanti con la cartella: GTK 3 la tiene al contrario, e i primi pezzi non si vedono."""
        pezzi = ["File System Root", *CASA.parts[1:], *self.cartella.relative_to(CASA).parts]
        nascosti = len(CASA.parts) - 1
        fila = []
        for i, n in enumerate(pezzi):
            stati = ([SPUNTATO if self.famiglia == "gtk3" else PREMUTO] if i == len(pezzi) - 1 else []) + ([-SI_VEDE] if i < nascosti else [])
            zona = (x + 80 * i, y, 76, 30)
            fila.append(self._pulsante(n, zona, lambda: None, 62, stati) if self.famiglia == "gtk3" else
                        Ogg(62, "", zona, [Ogg(39, "", zona, [Ogg(29, n, zona)])], su={"Click": lambda: None}, stati=[PRENDE, *stati]))
        return [*(reversed(fila) if self.famiglia == "gtk3" else fila), self._pulsante("Up Path", (x - 26, y, 26, 30), lambda: None, 43)]

    def _file(self, zona):
        x, y, w, _h = zona
        nomi = sorted(p.name for p in self.cartella.iterdir())
        return Ogg({"gtk3": 55, "gnome": 66, "qt": 65, "kde": 65}[self.famiglia], "Files", zona, [Ogg(56, n, (x, y + 24 * i, w, 22), stati=[PRENDE]) for i, n in enumerate(nomi)])

    def apri_dialogo(self, salva=True, nome="elenco.txt", titolo=None):
        self.per_salvare, titolo = salva, titolo or ("Salva con nome" if salva else "Apri")
        si, z = self.salva if salva else self.apri, (300, 150, 1000, 700)
        self.campo = Ogg(61, "" if self.famiglia in ("gtk3", "kde") else "Name" if self.famiglia == "gnome" else "File name:", (377, 180, 700, 34), testo=nome, stati=[SI_SCRIVE, PRENDE, CURSORE],
                         scritto=self.scritto, attributi={}) if salva or self.famiglia in ("qt", "kde") else None
        if not salva and self.campo:
            self.campo.testo = ""
        self.ok = self._pulsante(si, (1200, 800, 86, 34), self.conferma, stati=() if self.campo and self.campo.testo else SPENTO)
        no = self._pulsante(self.annulla, (1100, 800, 86, 34), self.chiudi)
        self.fila = Ogg(39, "", (500, 240, 700, 34), self._strada(530, 240)) if self.famiglia not in ("qt", "kde") else None
        if self.famiglia == "gtk3":
            self.destra = Ogg(20, "", (500, 230, 780, 560), [self.fila, self._file((500, 280, 780, 500))])
            posti = Ogg(98, "", (300, 230, 190, 560), [Ogg(32, "", (300, 234, 190, 30), [Ogg(29, "Home", (320, 234, 100, 30))])])
            dentro = [Ogg(20, "", (300, 170, 1000, 54), [Ogg(39, "", (310, 176, 980, 40), [self.campo, Ogg(29, "Name:", (322, 188, 43, 17))])])] if salva else []
            self.riquadro = Ogg(19, "File Chooser Widget", (300, 170, 1000, 620), [*dentro, Ogg(53, "", (300, 230, 1000, 560), [posti, self.destra], valore=[0, 1000, 190])],
                                su={"Show location": self.strada})
            sua = Ogg(19, titolo, z, [Ogg(20, "", z, [self.riquadro, Ogg(20, "", (1100, 795, 200, 44), [no, self.ok])])], stati=[ATTIVA, 16])
        elif self.famiglia == "gnome":
            self.destra = Ogg(39, "", (500, 230, 780, 560), [self.fila, self._file((500, 280, 780, 500))])
            divisa = Ogg(39, "", (300, 230, 1000, 560), [self.destra], valore=[0, 1000, 140])
            riquadro = Ogg(39, "", (300, 230, 1000, 560), [Ogg(39, "", (300, 230, 1000, 560), [divisa])], su={"item.rename": lambda: None, "item.visit": lambda: None})
            cerca = self._pulsante("", (1150, 160, 34, 34), lambda: None, 62)
            self.ok.zona, no.zona = (1200, 156, 86, 34), (306, 156, 86, 34)
            testa = Ogg(39, "", (300, 150, 1000, 46), [Ogg(39, "", (300, 150, 100, 46), [no]), Ogg(39, "", (400, 150, 700, 46), [Ogg(29, "Name", (380, 180, 20, 34)), self.campo] if salva else []),
                                                       Ogg(39, "", (1150, 150, 140, 46), [cerca, self.ok])])
            sua = Ogg(16, titolo, z, [Ogg(39, "", z, [Ogg(39, "", z, [riquadro])]), testa], stati=[ATTIVA], su={"window.close": self.chiudi})
        elif self.famiglia == "kde":
            strada, scrive = "/" + "/".join(self.cartella.parts[1:]) + "/", [SI_SCRIVE, PRENDE]
            nascosta = Ogg(11, strada, (500, 200, 780, 30), [Ogg(31, "", (0, 0, 0, 0), [Ogg(32, strada, (0, 0, 0, 0), stati=[SCELTO])], stati=[-SI_VEDE]),
                                                             Ogg(61, "", (502, 202, 740, 26), testo=strada, stati=[*scrive, -SI_VEDE])], stati=[*scrive, -SI_VEDE])
            fila = Ogg(20, "", (500, 200, 780, 30), [self._pulsante("Go to Location on Path", (500, 200, 20, 30), lambda: None), nascosta, Ogg(7, "Edit mode", (1100, 200, 180, 30), stati=[PRENDE]),
                                                     *(self._pulsante(n, (530 + 90 * i, 200, 86, 30), lambda: None) for i, n in enumerate(("Home", *self.cartella.relative_to(CASA).parts)))])
            barra = Ogg(63, "", (500, 160, 780, 36), [*(self._pulsante(n, (510 + 40 * i, 162, 34, 32), lambda: None) for i, n in enumerate(("Back", "Parent Folder", "New Folder"))),
                                                      Ogg(7, "Icons View", (700, 162, 34, 32), stati=[PRENDE])])
            scritte = [Ogg(29, t, (500, y, 80, 30)) for t, y in (("Name:", 700), ("File type:", 735))]
            self.campo.zona, self.ok.zona, no.zona = (592, 703, 640, 24), (1100, 800, 80, 32), (1190, 800, 80, 32)
            self.campo.metti(self._pulsante("Undo filename change", (1200, 705, 20, 20), lambda: None))
            self.nascosta = nascosta
            self.tendina = Ogg(11, self.campo.testo, (590, 700, 690, 30), [self.campo], stati=[*scrive, CURSORE], etichetta=scritte[0])
            tipo = Ogg(11, "All Files", (590, 735, 690, 30), [Ogg(61, "", (592, 737, 640, 26), testo="All Files", stati=scrive)], stati=scrive, etichetta=scritte[1])
            sue = Ogg(20, "", (500, 150, 780, 700), [fila, Ogg(20, "", (500, 240, 780, 440), [self._file((500, 240, 780, 440))]), barra, scritte[0], self.tendina, scritte[1], tipo,
                                                     *([Ogg(7, "Automatically select filename extension", (590, 768, 400, 24), stati=[PRENDE])] if salva else []), self.ok, no])
            sua = Ogg(16, titolo, z, [Ogg(20, "", z, [Ogg(53, "", z, [Ogg(39, "Places", (300, 150, 190, 700), [Ogg(31, "", (300, 150, 190, 700), [Ogg(32, "Home", (300, 154, 190, 30))])]), sue])])],
                      stati=[ATTIVA])
        else:
            strada = "/" + "/".join(self.cartella.parts[1:])
            cartella = Ogg(11, strada, (400, 160, 500, 24), stati=[PRENDE])
            if self.nuovo:
                cartella = Ogg(11, strada, (400, 160, 500, 24), [Ogg(32, strada, (400, 160, 0, 0), stati=[SCELTO])], stati=[PRENDE], etichetta=Ogg(29, "Look in:", (310, 160, 80, 24)))
            su = [self._pulsante(n, (920 + 30 * i, 160, 24, 24), lambda: None, stati=() if i > 1 else SPENTO) for i, n in enumerate(("Back", "Forward", "Parent Directory", "Create New Folder"))]
            self.campo.zona, self.ok.zona, no.zona = (400, 760, 700, 24), (1200, 760, 80, 24), (1200, 790, 80, 24)
            sua = Ogg(16, titolo, z, [Ogg(29, "Look in:", (310, 160, 80, 24)), cartella, *su, Ogg(53, "", (310, 200, 980, 540), [self._file((400, 200, 880, 540))]),
                                      Ogg(29, "File name:", (310, 760, 80, 24)), self.campo, self.ok, no, Ogg(29, "Files of type:", (310, 790, 80, 24)), Ogg(11, "All Files (*)", (400, 790, 700, 24))],
                      stati=[ATTIVA])
        self.dialogo = sua
        self.portale.metti(sua)
        self.numero_dialogo = next(NUMERI)
        L.APERTE.insert(0, L.finestra(self.numero_dialogo, sua, app="Portal" if self.famiglia == "gnome" else "Sportello", processo=61 if self.famiglia == "gnome" else 77, di=self.numero))
        self._cursore()

    def _cursore(self):
        if self.campo:
            L.il_cursore_a(self.campo)
            if self.famiglia == "kde":   # quella che c'e' fuori lo presta al campo, e dice di averlo anche lei
                self.tendina.stati.add(CURSORE)
        V._V["cursore"] = None

    # ---- quello che fanno
    def tasti(self, tasti):
        if self.famiglia == "gnome" and [t.lower() for t in tasti] == ["ctrl", "l"]:
            self.strada()

    def strada(self):
        """Aprendo un file: compare la casella dove scrivere il percorso, fra le cartelle e i file."""
        if self.campo is None:
            self.campo = Ogg(61, "", (520, 240, 700, 34), testo="", stati=[SI_SCRIVE, PRENDE, CURSORE], scritto=self.scritto, attributi={"placeholder-text": "Location"})
            self.destra.figli.remove(self.fila)
            self.destra.metti(self.campo)
        self._cursore()

    def scritto(self, testo):
        self.campo.testo = testo
        if self.famiglia == "kde":
            self.tendina.nome = testo
        self.ok.stati |= {ACCESO, SENSIBILE}

    def _quale(self):
        p = Path(self.campo.testo.strip())
        return p if p.is_absolute() else self.cartella / p

    def conferma(self):
        if ACCESO not in self.ok.stati:
            return
        p = self._quale()
        if not self.per_salvare:
            self.fatti.append(("aperto", p.read_text(encoding="utf-8")))
            return self.chiudi()
        if p.exists():
            return self.chiedi(p)
        self.scrivi(p)

    def scrivi(self, p):
        p.write_text("contenuto nuovo", encoding="utf-8")
        self.fatti.append(("salvato", p))
        self.chiudi()

    def chiudi(self):
        if self.dialogo:
            self.dialogo.via()
            L.APERTE[:] = [w for w in L.APERTE if w["sua"] is not self.dialogo]
        self.dialogo = None

    def chiedi(self, p, frase="A file named “{}” already exists.  Do you want to replace it?"):
        if self.famiglia == "kde":   # il percorso intero lo divide: si sposta nella cartella, e nel campo lascia solo il nome
            self.scritto(p.name)
            self.cartella, self.nascosta.nome = p.parent, f"/{'/'.join(p.parent.parts[1:])}/"
        si, no = {"qt": ("Yes", "No"), "kde": ("Overwrite", "Cancel")}.get(self.famiglia, ("Replace", "Cancel"))

        def risponde(va):
            def fai():
                self.domanda.via()
                L.APERTE[:] = [w for w in L.APERTE if w["sua"] is not self.domanda]
                self.fatti.append(("domanda", va))
                if va:
                    self.scrivi(p)
            return fai
        self.domanda = Ogg(2, "Salva con nome" if self.famiglia == "qt" else "Question", (500, 400, 500, 180), [
            Ogg(26, "Question", (510, 410, 16, 16)), Ogg(29, frase.format(p.name), (540, 410, 440, 40)),
            self._pulsante(no, (510, 540, 230, 34), risponde(False)), self._pulsante(si, (750, 540, 230, 34), risponde(True))], stati=[ATTIVA])
        self.portale.metti(self.domanda)
        L.APERTE.insert(0, L.finestra(next(NUMERI), self.domanda, titolo="" if self.famiglia != "qt" else None, app="Portal" if self.famiglia == "gnome" else "Sportello",
                                      processo=61 if self.famiglia == "gnome" else 77, di=self.numero_dialogo))


def pulito():
    for p in DATI.rglob("*"):
        if p.is_file() and p.suffix in (".txt", ".csv", ".pdf"):
            p.unlink()


def fa(azione, **a):
    """Come dal server: con il controllo di prima e di dopo."""
    r = pc_schermo.esegui("schermo_" + azione, a)
    return str(r.get("testo") or r.get("errore") or r)


def davanti():
    return L.APERTE[0]["numero"]


for famiglia, parole in (("gtk3", ("Salva", "Apri", "Annulla")), ("gnome", ("Save", "Select", "Cancel")), ("qt", ("Speichern", "Öffnen", "Abbrechen")),
                         ("qt nuovo", ("Salva", "Apri", "Cancel")), ("kde", ("Guardar", "Abrir", "Cancelar"))):
    print(f"--- {famiglia}")
    pulito()
    p = Programma(famiglia, parole)
    L.STATO["a_chi"] = p.tasti
    ver(finestra_file.guarda(davanti()) is None, f"{famiglia}: la finestra del programma non e' una finestra dei file")

    p.apri_dialogo()
    d = finestra_file.guarda(davanti())
    ver(d and d["nome"] == "elenco.txt" and Path(d["cartella"]) == CASA / "Documents" and d["ok"] == parole[0] and d["no"] == parole[2] and d["salva"] and not d["apre"],
        f"{famiglia}: «Salva con nome» si riconosce: nome, cartella e pulsanti, nella sua lingua", d)
    r = pc_schermo.leggi_elementi({})
    ver("E' la finestra «Salva con nome»: adesso mostra la cartella «Documenti»" in r and f"poi clicca «{parole[0]}»" in r and "(contiene «elenco.txt»)" in r, f"{famiglia}: e l'elenco lo dice", r)
    nome_campo = (riscontro.ultimo_letto() or {}).get("di_file", {}).get("detto")
    ver(bool(nome_campo) and f"scrivi in «{nome_campo}»" in r, f"{famiglia}: il campo del nome ha un nome da usare", nome_campo)

    prima = len(L.EVENTI)
    r = fa("scrivi_testo", nome=nome_campo, testo="Desktop/fatture dicembre.csv")
    voluto = CASA / "Desktop" / "fatture dicembre.csv"
    ver(Path(p.campo.testo) == voluto and "Scritto" in r and "CONTROLLO: il campo" in r and "ATTENZIONE" not in r, f"{famiglia}: il percorso intero arriva nel campo", (p.campo.testo, r))
    ver(not [e for e in L.EVENTI[prima:] if e[0] in ("batti", "tasti", "mouse")], f"{famiglia}: senza battere un tasto ne' cliccare", L.EVENTI[prima:])
    r = fa("clicca_elemento", nome="Salva")
    ver(p.fatti == [("salvato", voluto)] and "SALVATO: «fatture dicembre.csv» c'e', in Desktop" in r, f"{famiglia}: «Salva» preme quello giusto e Jack guarda se il file e' nato", (p.fatti, r))

    # la cartella l'ha detta l'utente, Jack solo il nome
    p.apri_dialogo()
    pc_schermo.leggi_elementi({})
    r = fa("scrivi_testo", nome=nome_campo, testo="gennaio.csv", cartella="scaricati")
    ver(Path(p.campo.testo) == CASA / "Downloads" / "gennaio.csv" and "l'utente lo vuole in «Download»" in r, f"{famiglia}: il file va dove ha detto l'utente", (p.campo.testo, r))
    p.chiudi()

    # esiste gia'
    p.fatti.clear()
    p.apri_dialogo()
    pc_schermo.leggi_elementi({})
    fa("scrivi_testo", nome=nome_campo, testo="Desktop/fatture dicembre.csv")
    r = fa("clicca_elemento", nome="Salva")
    ver(p.domanda is not None and not p.fatti and "SALVATO" not in r and "already exists" in r, f"{famiglia}: se c'e' gia' la domanda resta all'utente", (p.fatti, r))
    prima_ = finestra_file.prima(davanti())
    ver(prima_ and prima_["domanda"] and prima_["h"] == p.numero_dialogo, f"{famiglia}: sotto la domanda c'e' ancora «Salva con nome»", prima_)
    r = fa("clicca_elemento", nome="No" if famiglia.startswith("qt") else "Annulla" if famiglia != "gtk3" else "Cancel")
    ver(p.fatti == [("domanda", False)] and "SALVATO" not in r and p.dialogo is not None, f"{famiglia}: a «{'No' if famiglia.startswith('qt') else 'Annulla'}» non dice che e' salvato", (p.fatti, r))
    p.fatti.clear()
    voluto.write_text("vecchio", encoding="utf-8")
    pc_schermo.leggi_elementi({})
    r = fa("clicca_elemento", nome="Salva", sostituiscilo="fatture dicembre.csv")
    ver(p.fatti == [("domanda", True), ("salvato", voluto)] and "l'ho sostituito" in r and "SALVATO" in r, f"{famiglia}: «se c'e' gia', sostituiscilo» risponde da solo", (p.fatti, r))
    p.fatti.clear()
    p.cartella = CASA / "Documents"
    p.apri_dialogo()
    pc_schermo.leggi_elementi({})
    fa("scrivi_testo", nome=nome_campo, testo="Desktop/fatture dicembre.csv")
    r = fa("clicca_elemento", nome="Salva", sostituiscilo="fatture dicembre.csv")
    ver(p.fatti == [("domanda", True), ("salvato", voluto)] and "l'ho sostituito" in r and "SALVATO" in r, f"{famiglia}: anche subito dopo aver scritto il percorso intero", (p.fatti, r))
    p.fatti.clear()
    p.cartella = CASA / "Documents"
    p.apri_dialogo()
    pc_schermo.leggi_elementi({})
    fa("scrivi_testo", nome=nome_campo, testo="Desktop/fatture dicembre.csv")
    r = fa("clicca_elemento", nome="Salva", sostituiscilo="un altro file.csv")
    ver(not p.fatti and p.domanda is not None, f"{famiglia}: ma solo per il file che ha nominato l'utente", (p.fatti, r))
    p.domanda.via()
    L.APERTE.pop(0)
    p.chiudi()
    p.cartella = CASA / "Documents"

    # annullare non e' salvare
    p.fatti.clear()
    p.apri_dialogo(nome="bozza.txt")
    pc_schermo.leggi_elementi({})
    r = fa("clicca_elemento", nome="Annulla")
    ver(p.dialogo is None and not p.fatti and "SALVATO" not in r and "ATTENZIONE" not in r, f"{famiglia}: «Annulla» preme quello che annulla", (p.fatti, r))

    # il clic si perde: si preme da dentro, una volta
    p.apri_dialogo(nome="perso.txt")
    p.sordo = True
    pc_schermo.leggi_elementi({})
    r = fa("clicca_elemento", nome=parole[0])
    ver(p.fatti == [("salvato", CASA / "Documents" / "perso.txt")] and "Il gesto si era perso" in r and "SALVATO" in r, f"{famiglia}: un clic perso si rifa' da dentro, una volta", (p.fatti, r))
    p.sordo, p.lento = False, 0.12
    p.fatti.clear()
    p.apri_dialogo(nome="lento.txt")
    pc_schermo.leggi_elementi({})
    r = fa("clicca_elemento", nome=parole[0])
    time.sleep(0.2)
    ver(p.fatti == [("salvato", CASA / "Documents" / "lento.txt")] and "si era perso" not in r and "SALVATO" in r, f"{famiglia}: ma se era solo lento lo si aspetta, e il file si salva una volta sola", (p.fatti, r))
    p.lento = 0
    p.sordo = False

    # una cartella che non c'e'
    p.fatti.clear()
    p.apri_dialogo()
    pc_schermo.leggi_elementi({})
    r = fa("scrivi_testo", nome=nome_campo, testo="Desktop/Verdolini/fatture.csv")
    ver("Desktop/Verdolini non c'e'" in r and p.campo.testo == "elenco.txt", f"{famiglia}: una cartella che non esiste la dice, e non scrive niente", (p.campo.testo, r))
    p.chiudi()

    # aprire
    da_aprire = CASA / "Documents" / "Progetto" / "clienti.csv"
    da_aprire.write_text("i clienti", encoding="utf-8")
    p.fatti.clear()
    p.apri_dialogo(salva=False)
    r = pc_schermo.leggi_elementi({})
    d = riscontro.ultimo_letto()["di_file"]
    ver(d["apre"] and not d["salva"] and d["ok"] == parole[1] and ("campo di testo: Nome file" in r or p.famiglia in ("qt", "kde")), f"{famiglia}: «Apri» si riconosce, col campo dove dire quale file", (d, r))
    r = fa("scrivi_testo", nome=d["detto"], testo="Documenti/Progetto/clienti.csv")
    ver(p.campo and Path(p.campo.testo) == da_aprire and "Scritto" in r and "ATTENZIONE" not in r, f"{famiglia}: il file si dice col suo percorso", (p.campo and p.campo.testo, r))
    r = fa("clicca_elemento", nome="Apri")
    ver(p.fatti == [("aperto", "i clienti")], f"{famiglia}: e si apre proprio quello", (p.fatti, r))
    p.chiudi()

    # senza dire il campo: il cursore e' gia' li'
    p.apri_dialogo()
    pc_schermo.leggi_elementi({})
    r = fa("scrivi_testo", testo="Desktop/senza campo.txt")
    ver(Path(p.campo.testo) == CASA / "Desktop" / "senza campo.txt", f"{famiglia}: anche senza dire il campo, se il cursore e' gia' li'", (p.campo.testo, r))
    p.chiudi()

print("--- la finestra di KDE da vicino")
p = Programma("kde", ("Save", "Open", "Cancel"))
p.apri_dialogo()
r = pc_schermo.leggi_elementi({})
ver(r.count("elenco.txt») [cursore qui]") == 1 and "campo di testo: Name (contiene «elenco.txt»)" in r and "campo di testo: File type (contiene «All Files»)" in r and "campo di testo: elenco.txt" not in r,
    "la tendina dove si scrive e' un campo solo, col nome della sua scritta", r)
ver(V.testo_col_cursore(L.APERTE[0], 4000) == "elenco.txt" and V.chi_ha_il_cursore(L.APERTE[0])[0] == {"t": "Edit", "n": "Name", "p": False, "v": "elenco.txt"},
    "e il cursore e' nel campo, non nella tendina che glielo presta", V.chi_ha_il_cursore(L.APERTE[0]))
F.metti(finestra_file.guarda(davanti())["campo"], str(CASA / "Desktop" / "elenco.txt"))
d = finestra_file.guarda(davanti())
ver(Path(d["cartella"]) == CASA / "Documents" and Path(d["nome"]) == CASA / "Desktop" / "elenco.txt", "con un percorso intero nel nome, la cartella resta quella che si vede", d)
p.chiudi()
fuori = Ogg(16, "Estrai", (300, 150, 800, 500), [Ogg(11, "zip", (320, 200, 300, 30), [Ogg(61, "", (322, 202, 280, 26), testo="zip", stati=[SI_SCRIVE, PRENDE])], stati=[SI_SCRIVE, PRENDE]),
                                                 Ogg(43, "Annulla", (500, 550, 100, 30)), Ogg(43, "OK", (620, 550, 100, 30))], stati=[ATTIVA])
p.programma.metti(fuori)
L.APERTE.insert(0, L.finestra(903, fuori, di=p.numero))
ver(finestra_file.guarda(903) is None, "un dialogo con una tendina dove si scrive non e' una finestra dei file")

print("--- cose da non scambiare")
p = Programma("gtk3")
sua = Ogg(16, "Preferenze", (300, 200, 600, 400), [Ogg(61, "Nome", (320, 220, 300, 30), testo="Marta", stati=[SI_SCRIVE, PRENDE]), Ogg(11, "Carattere", (320, 260, 300, 30)),
                                                   Ogg(43, "Annulla", (500, 550, 100, 30)), Ogg(43, "Salva", (620, 550, 100, 30))], stati=[ATTIVA])
p.programma.metti(sua)
L.APERTE.insert(0, L.finestra(901, sua, di=p.numero))
ver(finestra_file.guarda(901) is None and "di_file" not in V.interroga(L.APERTE[0], davanti=True), "un dialogo con un nome e «Salva» non e' una finestra dei file")
domanda = Ogg(2, "Question", (500, 400, 500, 180), [Ogg(29, "Vuoi salvare le modifiche?", (540, 410, 440, 40)), Ogg(43, "No", (510, 540, 230, 34)), Ogg(43, "Yes", (750, 540, 230, 34))], stati=[ATTIVA])
p.programma.metti(domanda)
L.APERTE.insert(0, L.finestra(902, domanda, di=901))
ver(finestra_file.prima(902) is None, "una domanda sopra un dialogo qualunque non riguarda un file")
ver(F.rispondi_si(902, Path("fatture.csv")) is False and not [f for f in L.FATTI if f[0] in domanda.figli], "e a una domanda che non parla di quel file non risponde")

p = Programma("gtk3", ("Exportar", "Abrir", "Cancelar"))
p.apri_dialogo()
d = finestra_file.guarda(davanti())
ver(d["ok"] == "Exportar" and d["no"] == "Cancelar" and finestra_file.il_pulsante(d, "Salva") == "Exportar", "un pulsante col nome del programma («Exportar») resta quello che conferma", d)
p.chiudi()

p = Programma("gtk3")
p.cartella = CASA / "Documents" / "Progetto"
p.apri_dialogo(nome="nota.txt")
pc_schermo.leggi_elementi({})
r = fa("scrivi_testo", nome="Name", testo="nota.txt", cartella="documenti")
ver(p.campo.testo == "nota.txt", "Jack e' gia' in una cartella dentro a quella chiesta: resta li'", (p.campo.testo, r))
p.chiudi()

p = Programma("gtk3")
p.apri_dialogo()
p.campo.scritto = lambda _t: None   # non lo prende
pc_schermo.leggi_elementi({})
prima = len(L.EVENTI)
r = fa("scrivi_testo", nome="Name", testo="Desktop/muto.txt")
ver("non ho scritto niente" in r and not [e for e in L.EVENTI[prima:] if e[0] == "batti"], "se il campo non lo prende lo dice, e non batte il percorso coi tasti", r)
L.fine()
