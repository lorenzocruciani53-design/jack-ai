"""Le finestre «Apri» e «Salva con nome» del Mac (app/finestra_file_mac.py), provate con un Mac finto (mac_finto.py): il pannello che il sistema da' a tutti i programmi, attaccato alla
finestra o da solo, piccolo o grande, fatto come quello vero letto il 25/12/2026. I file pero' nascono davvero, in una cartella di prova. Quelle vere: scripts/pc_finti/cose_sportello.py.
    python tests/test_file_mac.py
"""
import os
import threading
import time
from pathlib import Path

import mac_finto as M
from mac_finto import El, ver

os.environ.update(HOME=str(M.DATI), USERPROFILE=str(M.DATI))
for c in ("Desktop", "Documents", "Downloads", "Documents/Progetto", "Documents/Foto"):
    (M.DATI / c).mkdir(parents=True, exist_ok=True)

from app import a_vista, file_pc, finestra_file, finestra_file_mac as F, mac, mano, pc_schermo, riscontro  # noqa: E402

file_pc.WINDOWS = mano.WINDOWS = pc_schermo.WINDOWS = False
file_pc._VERE.clear()
CASA = M.DATI.resolve()
assert all(CASA in p.parents for p in file_pc.cartelle().values()), file_pc.cartelle()   # mai i file veri
pc_schermo._GEO.update(t=time.time() + 10**9, v=[(0, 0, 1440, 900)])
a_vista.aggiungi = lambda dati: dati
_dormi, time.sleep = time.sleep, lambda s: _dormi(min(s, 0.004))
finestra_file.ATTESA, finestra_file._LENTO = 0.3, 0.3
# Qui i percorsi hanno le barre di Windows: il pannello del Mac vuole le sue.
_aspetta = F._aspetta
F._aspetta = lambda vero, secondi: _aspetta(vero, secondi / 10)   # il Mac finto risponde subito
_metti = F.metti
F.metti = lambda campo, testo: _metti(campo, testo.replace("\\", "/"))
NUMERI = iter(range(100, 9999))
TASTI = {codice: nome for nome, codice in mac.CODICI.items()}
IN_ITALIANO = {"Desktop": "Scrivania", "Documents": "Documenti", "Downloads": "Download"}


class Programma:
    """Un programma con «Salva con nome» e «Apri». «foglio»: il pannello e' attaccato alla finestra (se no blocca il programma, e per il Mac sta un piano piu' su)."""

    def __init__(self, foglio=True, grande=False, dove="Documents"):
        self.foglio, self.grande, self.cartella = foglio, grande, CASA / dove
        self.fatti, self.sordo, self.lento, self.rifiuta, self.pigro, self.svanisce, self.persi, self.titolo = [], False, 0, "", 0, 0.06, 0, "Registra"
        self.sua = El("AXWindow", (60, 60, 1000, 700), [El("AXButton", (80, 700, 160, 26), AXTitle="Conferma", su={"AXPress": lambda _e: self.fatti.append("conferma")})],
                      AXTitle="Sportello", AXSubrole="AXStandardWindow", AXModal=False)
        self.app = M.programma(70, "Sportello", self.sua)
        self.pannello = self.vai_a = self.domanda = None
        M.FINESTRE[:] = [M.finestra(next(NUMERI), 70, "Sportello", 60, 60, 1000, 700)]
        M.STATO.update(davanti=70, a_chi=self.evento)

    # ---- le finestre che si aprono e si chiudono
    def sopra(self, el, sotto, titolo="", foglio=True):
        el.a["AXParent"] = sotto if foglio else self.app
        (sotto if foglio else self.app).a["AXChildren"].append(el)
        if not foglio:
            self.app.a["AXWindows"].insert(0, el)
        x, y, w, h = el.zona()
        M.FINESTRE.insert(0, {**M.finestra(next(NUMERI), 70, titolo, x, y, w, h, 0 if foglio else 8), "suo": el})
        self.app.a["AXFocusedWindow"] = el

    def via(self, el, resta=0):
        """«resta»: per chi chiede da dentro non c'e' piu', ma sullo schermo si vede svanire ancora per un attimo, e i tasti se li prende lui."""
        padre = el.a["AXParent"]
        padre.a["AXChildren"].remove(el)
        if el in self.app.a["AXWindows"]:
            self.app.a["AXWindows"].remove(el)
        sua = [w for w in M.FINESTRE if w.get("suo") is el]
        if resta:
            threading.Timer(resta, lambda: M.FINESTRE.__setitem__(slice(None), [w for w in M.FINESTRE if w not in sua])).start()
        else:
            M.FINESTRE[:] = [w for w in M.FINESTRE if w not in sua]
        self.app.a["AXFocusedWindow"] = self.sua if padre is self.app else padre

    def bottone(self, nome, zona, fa, **altro):
        return El("AXButton", zona, su={"AXPress": lambda _e: fa()}, AXTitle=nome, **altro)

    def mostra(self):
        """Il menu «Dove»: la cartella nella lingua del Mac. Cambia un attimo dopo."""
        if self.pigro:
            self.pigro -= 1
            return self.prima
        return IN_ITALIANO.get(self.cartella.name, self.cartella.name)

    def apri_pannello(self, salva=True, nome="elenco.txt"):
        self.salva, self.scelto = salva, None
        x, y, w, h = z = (110, 110, 900, 520) if self.grande else (200, 120, 430, 300)
        dove = El("AXPopUpButton", (x + 224, y + 84, 200, 22) if self.grande else (x + 123, y + 84, 209, 22), AXIdentifier="where popup", AXTitle="Dove:", AXValue=self.mostra)
        self.ok = self.bottone("Registra" if salva else "Apri", (x + w - 93, y + h - 36, 74, 22), self.conferma, AXIdentifier="OKButton", AXEnabled=salva)
        no = self.bottone("Annulla", (x + w - 173, y + h - 36, 74, 22), self.chiudi, AXIdentifier="CancelButton")
        self.campo = El("AXTextField", (x + 224, y + 9, 237, 24), AXIdentifier="saveAsNameTextField", AXValue=nome, AXFocused=True) if salva else None
        pezzi = [El("AXStaticText", (x + 130, y + 13, 88, 16), AXIdentifier="nameFieldLabel", AXValue="Registra col nome:"), self.campo,
                 El("AXTextField", (x + 224, y + 41, 237, 24), AXIdentifier="_NS:8", AXDescription="editor dei tag", AXValue="")] if salva else []
        cerca = El("AXTextField", (x + w - 190, y + 84, 160, 24), AXSubrole="AXSearchField", AXIdentifier="Search", AXValue="")
        if self.grande:
            luoghi = El("AXScrollArea", (x, y + 120, 140, h - 170), [El("AXOutline", (x, y + 120, 140, h - 170), [
                El("AXRow", (x, y + 124 + 28 * i, 138, 28), [El("AXStaticText", (x + 20, y + 128 + 28 * i, 90, 18), AXValue=n)]) for i, n in enumerate(("Preferiti", "Scrivania", "Documenti"))])])
            file = El("AXList", (x + 150, y + 120, 300, h - 170), [
                El("AXGroup", (x + 160, y + 124 + 24 * i, 280, 22), [El("AXTextField", (x + 180, y + 126 + 24 * i, 200, 18), AXValue=p.name)]) for i, p in enumerate(sorted(self.cartella.iterdir()))])
            elenco = El("AXBrowser", (x + 141, y + 118, w - 142, h - 166), [El("AXScrollArea", (x + 141, y + 118, w - 142, h - 166), [file])], AXIdentifier="ColumnView")
            pezzi = [El("AXSplitGroup", (x, y + 80, w, h - 126), [luoghi, El("AXSplitGroup", (x + 141, y + 118, w - 142, h - 166), [elenco]), dove, cerca]), *pezzi, no, self.ok]
        else:
            pezzi = [*pezzi, dove, no, self.ok]
        if not self.foglio:   # il titolo nella barra in cima e' anche una scritta
            pezzi.append(El("AXStaticText", (x + w / 2 - 20, y + 6, 39, 16), AXValue=self.titolo))
        self.pannello = El("AXSheet" if self.foglio else "AXWindow", z, pezzi, AXIdentifier="save-panel" if salva else "open-panel",
                           **({} if self.foglio else {"AXTitle": self.titolo, "AXSubrole": "AXDialog", "AXModal": True}))
        self.sopra(self.pannello, self.sua, self.titolo, self.foglio)
        self.app.a["AXFocusedUIElement"] = self.campo or El("AXList")

    def chiudi(self):
        if self.pannello:
            self.via(self.pannello)
        self.pannello = None

    # ---- il mouse e i tasti
    def evento(self, e):
        if e.get("tipo") == "kCGEventLeftMouseUp" and not self.sordo:
            errore, el = M._sotto(self.app, *e["punto"], None)
            if not errore and "AXPress" in el.su and el.a["AXEnabled"]:
                threading.Timer(self.lento, el.su["AXPress"], (el,)).start() if self.lento else el.su["AXPress"](el)
        if e.get("tipo") != "tasto" or not e["giu"] or M.STATO["davanti"] != 70:
            return
        tasto, bandiere = TASTI.get(e["codice"]), e.get("bandiere") or 0
        if tasto == "g" and bandiere & 9 == 9 and self.app.a["AXFocusedWindow"] is self.pannello:
            x, y, *_ = self.pannello.zona()
            self.strada = El("AXTextField", (x + 15, y + 17, 344, 22), AXIdentifier="PathTextField", AXValue="", AXFocused=True)
            self.vai_a = El("AXSheet", (x, y + 10, 420, 180), [El("AXStaticText", (x + 15, y + 17, 300, 22), AXValue="Vai alla cartella"), self.strada,
                                                               self.bottone("", (x + 390, y + 19, 18, 18), self.croce, AXIdentifier="CloseButton", AXDescription="Chiudi")], AXIdentifier="GoToWindow")
            self.sopra(self.vai_a, self.pannello)
        elif tasto == "return" and self.vai_a:
            self.invio()
        elif M.FINESTRE[0].get("suo") is not self.pannello:
            self.persi += 1   # il foglio che svanisce
        elif tasto == "return" and self.pannello and not self.sordo:
            self.conferma()
        elif tasto == "escape" and self.vai_a:
            self.via(self.vai_a)
            self.vai_a = None

    def croce(self):
        """La prima volta cancella quello che c'e' scritto."""
        if self.strada.a["AXValue"]:
            self.strada.a["AXValue"] = ""
        else:
            self.via(self.vai_a)
            self.vai_a = None

    def invio(self):
        p = self.cartella / self.strada.a["AXValue"]   # un nome da solo lo cerca nella cartella che si vede
        if not p.exists() or p.name == self.rifiuta:
            return   # il foglio resta li'
        self.prima, self.pigro = self.mostra(), 2
        self.via(self.vai_a, self.svanisce)
        self.vai_a = None
        if p.is_dir():
            self.cartella = p.resolve()
        else:
            self.cartella, self.scelto = p.resolve().parent, p
            self.ok.a["AXEnabled"] = p.suffix != ".zip"

    # ---- salva, apri, sostituisci
    def conferma(self):
        if not self.salva:
            self.fatti.append(("aperto", self.scelto.read_text(encoding="utf-8")))
            return self.chiudi()
        nome = self.campo.a["AXValue"]
        if "/" in nome or ":" in nome:
            self.fatti.append(("nome storto", nome))
            return self.chiudi()
        p = self.cartella / nome
        if p.exists():
            return self.chiedi(p)
        self.scrivi(p)

    def scrivi(self, p):
        p.write_text("contenuto nuovo", encoding="utf-8")
        self.fatti.append(("salvato", p))
        self.chiudi()

    def chiedi(self, p):
        x, y, *_ = self.pannello.zona()

        def risponde(va):
            def fai():
                self.via(self.domanda)
                self.domanda = None
                self.fatti.append(("domanda", va))
                if va:
                    self.scrivi(p)
            return fai
        self.domanda = El("AXSheet", (x + 40, y + 30, 260, 230), [
            El("AXImage", (x + 60, y + 40, 60, 60)), El("AXStaticText", (x + 60, y + 104, 220, 50), AXValue=f"“{p.name}” esiste già. Vuoi sostituirlo?"),
            El("AXStaticText", (x + 60, y + 158, 220, 40), AXValue=f"Un elemento con lo stesso nome esiste già nella cartella {p.parent.name}."),
            self.bottone("Annulla", (x + 50, y + 214, 110, 30), risponde(False), AXIdentifier="action-button-2"),
            self.bottone("Sostituisci", (x + 170, y + 214, 110, 30), risponde(True), AXIdentifier="action-button-1")])
        self.sopra(self.domanda, self.pannello)


def pulito():
    for p in M.DATI.rglob("*"):
        if p.is_file() and p.suffix in (".txt", ".csv", ".pdf", ".zip"):
            p.unlink()


def fa(azione, **a):
    """Come dal server: con il controllo di prima e di dopo."""
    r = pc_schermo.esegui("schermo_" + azione, a)
    return str(r.get("testo") or r.get("errore") or r)


def davanti():
    return mac.finestre()[0]["numero"]


def gesti(da):
    """I tasti premuti e i clic fatti da quel momento."""
    fuori = []
    for e in M.EVENTI[da:]:
        if e.get("tipo") == "tasto" and e["giu"] and (n := TASTI.get(e["codice"])) not in ("command", "shift"):
            fuori.append(("⌘⇧" if (e.get("bandiere") or 0) & 9 == 9 else "") + str(n))
        elif str(e.get("tipo")).endswith("MouseDown"):
            fuori.append("clic")
    return fuori


for caso, foglio, grande in (("foglio", True, False), ("da solo", False, False), ("foglio grande", True, True), ("da solo, grande", False, True)):
    print(f"--- {caso}")
    pulito()
    F._MESSE.clear()
    F._PER_NOME.clear()
    p = Programma(foglio, grande)
    (CASA / "Documents" / "vecchio.txt").write_text("vecchio", encoding="utf-8")
    ver(finestra_file.guarda(davanti()) is None, f"{caso}: la finestra del programma non e' un pannello dei file")
    prima = davanti()
    p.apri_pannello()
    ver(davanti() != prima, f"{caso}: per Jack davanti c'e' il pannello, non piu' la finestra", mac.finestre())
    d = finestra_file.guarda(davanti())
    ver(d and d["nome"] == "elenco.txt" and Path(d["cartella"]) == CASA / "Documents" and d["ok"] == "Registra" and d["no"] == "Annulla" and d["salva"] and not d["apre"],
        f"{caso}: «Registra col nome» si riconosce: nome, cartella e pulsanti", d)
    r = pc_schermo.leggi_elementi({})
    letto = riscontro.ultimo_letto()
    ver("E' la finestra «Salva con nome»: adesso mostra la cartella «Documenti»" in r and "scrivi in «Registra col nome»" in r and "poi clicca «Registra»" in r and "(contiene «elenco.txt»)" in r,
        f"{caso}: e l'elenco lo dice", r)
    ver(set(letto["di_file"]) >= {"cartella", "detta", "ok", "detto"} and not {"premi", "casella", "elenchi"} & set(letto["di_file"]), f"{caso}: a chi legge l'elenco restano solo parole", letto["di_file"])
    if grande:
        ver("voce di elenco: vecchio.txt" in r and "contiene «vecchio.txt»" not in r and "campo di testo: editor dei tag" in r, f"{caso}: i file dell'elenco non sembrano campi da riempire", r)

    da = len(M.EVENTI)
    r = fa("scrivi_testo", nome="Registra col nome", testo="Scrivania/fatture dicembre.csv")
    voluto = CASA / "Desktop" / "fatture dicembre.csv"
    ver(p.cartella == voluto.parent and p.campo.a["AXValue"] == voluto.name and "Scritto" in r and "ATTENZIONE" not in r and "CONTROLLO: il campo" in r, f"{caso}: la cartella col foglio «vai», il nome nel campo",
        (p.cartella, p.campo.a["AXValue"], r))
    ver(gesti(da) == ["⌘⇧g", "return"], f"{caso}: due tasti, e nessun clic", gesti(da))
    r = fa("clicca_elemento", nome="Salva")
    ver(p.fatti == [("salvato", voluto)] and "SALVATO: «fatture dicembre.csv» c'e', in Desktop" in r, f"{caso}: «Salva» preme quello giusto e Jack guarda se il file e' nato", (p.fatti, r))

    # la cartella l'ha detta l'utente, Jack solo il nome
    p.apri_pannello()
    pc_schermo.leggi_elementi({})
    r = fa("scrivi_testo", nome="Registra col nome", testo="gennaio.csv", cartella="documenti")
    ver(p.cartella == CASA / "Documents" and p.campo.a["AXValue"] == "gennaio.csv" and "l'utente lo vuole in «Documenti»" in r, f"{caso}: il file va dove ha detto l'utente", (p.cartella, r))
    da = len(M.EVENTI)
    r = fa("clicca_elemento", nome="Registra", cartella="scaricati")
    ver(p.fatti[-1] == ("salvato", CASA / "Downloads" / "gennaio.csv") and "SALVATO" in r, f"{caso}: e se la cartella la dice solo premendo «Salva», la si cambia prima", (p.fatti, r))

    # esiste gia'
    p.fatti.clear()
    p.apri_pannello()
    pc_schermo.leggi_elementi({})
    fa("scrivi_testo", nome="Registra col nome", testo="Desktop/fatture dicembre.csv")
    era = davanti()
    r = fa("clicca_elemento", nome="Salva")
    ver(p.domanda is not None and not p.fatti and "SALVATO" not in r and "esiste già" in r, f"{caso}: se c'e' gia' la domanda resta all'utente", (p.fatti, r))
    prima_ = finestra_file.prima(davanti())
    ver(prima_ and prima_["domanda"] and prima_["h"] == era, f"{caso}: sotto la domanda c'e' ancora il pannello", prima_)
    r = fa("clicca_elemento", nome="Annulla")
    ver(p.fatti == [("domanda", False)] and "SALVATO" not in r and p.pannello is not None, f"{caso}: ad «Annulla» non dice che e' salvato", (p.fatti, r))
    p.fatti.clear()
    pc_schermo.leggi_elementi({})
    r = fa("clicca_elemento", nome="Salva", sostituiscilo="fatture dicembre.csv")
    ver(p.fatti == [("domanda", True), ("salvato", voluto)] and "l'ho sostituito" in r and "SALVATO" in r, f"{caso}: «se c'e' gia', sostituiscilo» risponde da solo", (p.fatti, r))
    p.fatti.clear()
    p.apri_pannello()
    pc_schermo.leggi_elementi({})
    fa("scrivi_testo", nome="Registra col nome", testo="Desktop/fatture dicembre.csv")
    fa("clicca_elemento", nome="Salva", sostituiscilo="un altro file.csv")
    ver(not p.fatti and p.domanda is not None, f"{caso}: ma solo per il file che ha nominato l'utente", p.fatti)
    p.via(p.domanda)
    p.domanda = None
    p.campo.a["AXValue"] = "bozza.txt"
    pc_schermo.leggi_elementi({})
    r = fa("clicca_elemento", nome="Annulla")
    ver(p.pannello is None and not p.fatti and "SALVATO" not in r and "ATTENZIONE" not in r, f"{caso}: «Annulla» preme quello che annulla", (p.fatti, r))

    # lo stesso nome che c'era gia' nel campo, in un'altra cartella; un pulsante chiamato come vuole il programma; l'Invio invece del clic
    p.cartella = CASA / "Documents"
    p.apri_pannello()
    p.ok.a["AXTitle"] = "Esporta"
    pc_schermo.leggi_elementi({})
    da = len(M.EVENTI)
    r = fa("scrivi_testo", nome="Registra col nome", testo="Desktop/elenco.txt")
    ver(p.cartella == CASA / "Desktop" and p.campo.a["AXValue"] == "elenco.txt" and gesti(da) == ["⌘⇧g", "return"], f"{caso}: se il nome c'era gia' non lo si riscrive col percorso", (p.campo.a["AXValue"], gesti(da), r))
    r = fa("clicca_elemento", nome="Esporta", cartella="scaricati")
    ver(p.fatti == [("salvato", CASA / "Downloads" / "elenco.txt")] and "SALVATO" in r, f"{caso}: anche se il programma lo chiama «Esporta», va dove ha detto l'utente", (p.fatti, r))
    p.fatti.clear()
    p.apri_pannello(nome="invio.txt")
    pc_schermo.leggi_elementi({})
    r = fa("premi_tasti", tasti="invio", cartella="desktop")
    ver(p.fatti == [("salvato", CASA / "Desktop" / "invio.txt")] and "SALVATO" in r, f"{caso}: e anche confermando con Invio", (p.fatti, r))
    p.fatti.clear()

    # il clic si perde: si preme da dentro, una volta
    p.cartella = CASA / "Documents"
    p.apri_pannello(nome="perso.txt")
    p.sordo = True
    pc_schermo.leggi_elementi({})
    r = M.col_mouse(fa, "clicca_elemento", nome="Registra")
    ver(p.fatti == [("salvato", CASA / "Documents" / "perso.txt")] and "Il gesto si era perso" in r and "SALVATO" in r, f"{caso}: un clic perso si rifa' da dentro, una volta", (p.fatti, r))
    p.fatti.clear()
    p.apri_pannello()
    pc_schermo.leggi_elementi({})
    r = fa("scrivi_testo", nome="Registra col nome", testo="Desktop/perso di nuovo.txt", invio=True)
    ver(p.fatti == [("salvato", CASA / "Desktop" / "perso di nuovo.txt")] and "Il gesto si era perso" in r and "SALVATO" in r, f"{caso}: e anche un Invio, dopo aver cambiato cartella", (p.fatti, r))
    p.sordo = False
    p.fatti.clear()
    p.apri_pannello()
    pc_schermo.leggi_elementi({})
    p.persi = 0
    r = fa("scrivi_testo", nome="Registra col nome", testo="Desktop/subito.txt", invio=True)
    ver(p.fatti == [("salvato", CASA / "Desktop" / "subito.txt")] and "si era perso" not in r and "SALVATO" in r and not p.persi, f"{caso}: l'Invio che conferma aspetta che il foglio sia svanito", (p.fatti, p.persi, r))
    p.lento = 0.12
    p.fatti.clear()
    p.apri_pannello(nome="lento.txt")
    pc_schermo.leggi_elementi({})
    r = fa("clicca_elemento", nome="Registra")
    time.sleep(0.2)
    ver(p.fatti == [("salvato", CASA / "Desktop" / "lento.txt")] and "si era perso" not in r and "SALVATO" in r and "finestra «Sportello" in r, f"{caso}: ma se era solo lento lo si aspetta, e il file si salva una volta sola",
        (p.fatti, r))
    p.lento = 0

    # posti che non vanno
    p.fatti.clear()
    p.apri_pannello()
    pc_schermo.leggi_elementi({})
    da = len(M.EVENTI)
    r = fa("scrivi_testo", nome="Registra col nome", testo="Desktop/Verdolini/fatture.csv")
    ver("Desktop/Verdolini non c'e'" in r and p.campo.a["AXValue"] == "elenco.txt" and not gesti(da), f"{caso}: una cartella che non esiste la dice, e non tocca niente", (p.campo.a["AXValue"], r))
    p.rifiuta = "Progetto"
    r = fa("scrivi_testo", nome="Registra col nome", testo="Documents/Progetto/fatture.csv")
    ver("non ho scritto niente" in r and p.vai_a is None and p.campo.a["AXValue"] == "elenco.txt" and p.pannello is not None, f"{caso}: se il pannello non ci va, il foglio si chiude e Jack lo dice",
        (p.vai_a, p.campo.a["AXValue"], r))
    p.rifiuta = ""
    p.chiudi()

    # aprire
    da_aprire = CASA / "Documents" / "Progetto" / "clienti.csv"
    da_aprire.write_text("i clienti", encoding="utf-8")
    (CASA / "Documents" / "foto.zip").write_text("x", encoding="utf-8")
    p.cartella = CASA / "Documents"
    p.apri_pannello(salva=False)
    r = pc_schermo.leggi_elementi({})
    d = riscontro.ultimo_letto()["di_file"]
    ver(d["apre"] and not d["salva"] and d["ok"] == "Apri" and "campo di testo: Nome file" in r and "scrivi in «Nome file»" in r, f"{caso}: «Apri» si riconosce, col campo dove dire quale file", (d, r))
    da = len(M.EVENTI)
    r = fa("scrivi_testo", nome="Nome file", testo="Documenti/Progetto/clienti.csv")
    ver(p.scelto == da_aprire and "Scritto" in r and "ATTENZIONE" not in r and gesti(da) == ["⌘⇧g", "return"], f"{caso}: il file si dice col suo percorso", (p.scelto, gesti(da), r))
    ver("campo di testo: Nome file (contiene «clienti.csv»)" in r, f"{caso}: e nell'elenco si vede quale e' scelto", r)
    p.sordo = True
    r = M.col_mouse(fa, "clicca_elemento", nome="Apri")
    p.sordo = False
    ver(p.fatti == [("aperto", "i clienti")] and "Il gesto si era perso" in r, f"{caso}: si apre proprio quello, anche se il clic si perde", (p.fatti, r))
    p.fatti.clear()
    p.apri_pannello(salva=False)
    pc_schermo.leggi_elementi({})
    r = fa("scrivi_testo", nome="Nome file", testo="clienti.csv")
    ver(p.scelto == da_aprire, f"{caso}: solo il nome: sta nella cartella che si vede", (p.scelto, r))
    r = fa("scrivi_testo", nome="Nome file", testo="Progetto/clienti.csv")
    ver("Progetto/clienti.csv» nella cartella che si vede non c'e'" in r and p.vai_a is None, f"{caso}: un nome che li' non c'e' lo dice, e il foglio si chiude", (p.vai_a, r))
    r = fa("scrivi_testo", nome="Nome file", testo="Documenti/foto.zip")
    ver("non lo lascia scegliere" in r, f"{caso}: un file che il programma non apre lo dice", r)
    da = len(M.EVENTI)
    r = fa("scrivi_testo", nome="Nome file", testo="Documenti/non c'e'.csv")
    ver("«non c'e'.csv» in Documenti non c'e'" in r and not gesti(da), f"{caso}: un file che non esiste lo dice, e non tocca niente", r)
    p.chiudi()

    # senza dire il campo: il cursore e' gia' li'
    p.apri_pannello()
    pc_schermo.leggi_elementi({})
    r = fa("scrivi_testo", testo="Desktop/senza campo.txt")
    ver(p.cartella == CASA / "Desktop" and p.campo.a["AXValue"] == "senza campo.txt", f"{caso}: anche senza dire il campo, se il cursore e' gia' li'", (p.cartella, p.campo.a["AXValue"], r))
    p.campo.a["AXFocused"] = False
    ver(finestra_file.col_cursore(davanti()) == 0, f"{caso}: se il cursore e' altrove (i tag, la ricerca) si scrive li'")
    p.chiudi()

print("--- il titolo e il pulsante")
for titolo, bottone in (("Salva", "Save"), ("Salva", "Salva"), ("Registra", "Registra")):
    pulito()
    p = Programma(foglio=False)
    p.titolo = titolo
    p.apri_pannello(nome="titolo.txt")
    p.ok.a["AXTitle"] = bottone
    r = pc_schermo.leggi_elementi({})
    ver(not [e for e in riscontro.ultimo_letto()["elementi"] if e["t"] == "Text" and e["n"] == titolo], f"«{titolo}» nella barra in cima e' il titolo, non una cosa da cliccare", r)
    r = fa("clicca_elemento", nome=titolo)
    ver(p.fatti == [("salvato", p.cartella / "titolo.txt")] and "si era perso" not in r and "SALVATO" in r, f"«{titolo}» con la finestra «{titolo}» e il pulsante «{bottone}»: preme il pulsante", (p.fatti, r))

print("--- la cartella chiesta ai file")


class Indirizzo:
    """Quello che ogni file dell'elenco dice di se': un numero, che si puo' far diventare un percorso."""
    def __init__(self, percorso):
        self.percorso = percorso

    def filePathURL(self):  # noqa: N802
        return self

    def path(self):
        return str(self.percorso)


pulito()
F._MESSE.clear()
F._PER_NOME.clear()
(CASA / "Documents" / "Foto" / "gita.txt").write_text("la gita", encoding="utf-8")
p = Programma(grande=True)
p.cartella = CASA / "Documents" / "Foto"
p.apri_pannello()


def con_indirizzi(el, dove):
    for f in el.a["AXChildren"]:
        if f.a["AXRole"] == "AXTextField" and f.a["AXValue"].endswith(".txt"):
            f.a["AXURL"] = Indirizzo(dove / f.a["AXValue"])
        con_indirizzi(f, dove)


ver(finestra_file.guarda(davanti())["cartella"] == "", "senza indirizzi, di una cartella qualunque si sa solo il nome")
con_indirizzi(p.pannello, CASA / "Documents" / "Foto")
ver(Path(finestra_file.guarda(davanti())["cartella"]) == CASA / "Documents" / "Foto", "se i file dicono dove stanno, si sa qual e' «Foto»", finestra_file.guarda(davanti()))
pc_schermo.leggi_elementi({})
r = fa("clicca_elemento", nome="Registra")
ver(p.fatti == [("salvato", CASA / "Documents" / "Foto" / "elenco.txt")] and "SALVATO" in r, "e allora Jack guarda se il file e' nato", (p.fatti, r))
p.fatti.clear()
p.apri_pannello()
con_indirizzi(p.pannello, CASA / "Desktop")
ver(finestra_file.guarda(davanti())["cartella"] == "", "i file di un'altra cartella (le colonne prima) non contano", finestra_file.guarda(davanti())["cartella"])

print("--- cose da non scambiare")
pulito()
F._MESSE.clear()
F._PER_NOME.clear()
p = Programma()
p.cartella = CASA / "Documents" / "Foto"
p.apri_pannello()
d = finestra_file.guarda(davanti())
ver(d["cartella"] == "" and d["detta"] == "Foto", "«Foto» dentro Documenti non e' la cartella Immagini: di una cartella qualunque si sa solo il nome", d)
pc_schermo.leggi_elementi({})
r = fa("clicca_elemento", nome="Registra")
ver(p.fatti == [("salvato", CASA / "Documents" / "Foto" / "elenco.txt")] and "SALVATO" not in r and "ATTENZIONE" not in r, "e allora non si dice ne' che il file c'e' ne' che manca", (p.fatti, r))

p.fatti.clear()
(CASA / "Documents" / "Foto" / "gita.txt").write_text("la gita", encoding="utf-8")
p.apri_pannello(salva=False)
pc_schermo.leggi_elementi({})
r = fa("scrivi_testo", nome="Nome file", testo="gita.txt", invio=True)
ver(p.fatti == [("aperto", "la gita")], "in una cartella qualunque un file si apre anche col solo nome", (p.fatti, r))

p.fatti.clear()
p.cartella = CASA / "Documents"
p.apri_pannello()
pc_schermo.leggi_elementi({})
altra = M.programma(90, "Posta", El("AXWindow", (300, 200, 500, 400), AXTitle="Posta"))
strada_vera = Programma.sopra


def passa_ad_altro(self, el, sotto, titolo="", foglio=True):
    """Mentre si apre il foglio «vai», l'utente passa a un altro programma."""
    strada_vera(self, el, sotto, titolo, foglio)
    if el.a.get("AXIdentifier") == "GoToWindow":
        M.FINESTRE.insert(0, M.finestra(999, 90, "Posta", 300, 200, 500, 400))


Programma.sopra = passa_ad_altro
da = len(M.EVENTI)
r = fa("scrivi_testo", nome="Registra col nome", testo="Desktop/altrove.txt")
ver("return" not in gesti(da) and p.campo.a["AXValue"] == "elenco.txt", "se intanto l'utente passa a un altro programma, l'Invio non lo prende lui", (gesti(da), r))
Programma.sopra = strada_vera

p = Programma()
p.cartella = CASA / "Documents"
p.apri_pannello()
pc_schermo.leggi_elementi({})
M.STATO["davanti"] = None   # la finestra e' davanti, ma il suo programma non e' ancora attivo: i tasti non gli arriverebbero
r = fa("scrivi_testo", nome="Registra col nome", testo="Desktop/appena aperto.txt")
ver(M.STATO["davanti"] == 70 and p.cartella == CASA / "Desktop" and p.campo.a["AXValue"] == "appena aperto.txt", "un programma appena aperto lo si rende attivo, prima dei tasti", (M.STATO["davanti"], p.cartella, r))
_guarda, _stat = os.scandir, Path.stat


def permesso(chi_tocca, dove):
    """Il programma nella Scrivania ci scrive, Jack no."""
    def guarda(p=".", *a, **k):
        if Path(p) == CASA / "Desktop" or Path(p).parent == CASA / "Desktop":
            raise PermissionError(1, "Operation not permitted")
        return dove(p, *a, **k)
    return dove if chi_tocca == "programma" else guarda


def evento(e):
    os.scandir, Path.stat = _guarda, _stat
    p.evento(e)
    os.scandir, Path.stat = permesso("jack", _guarda), permesso("jack", _stat)


M.STATO["a_chi"] = evento
r = M.col_mouse(fa, "clicca_elemento", nome="Registra")
os.scandir, Path.stat = _guarda, _stat
ver(p.fatti == [("salvato", CASA / "Desktop" / "appena aperto.txt")] and "non mi lascia guardare" in r and "SALVATO" not in r and "non c'e' ancora" not in r,
    "se il Mac non lascia guardare in quella cartella, Jack dice che non lo sa", (p.fatti, r))

p = Programma()
M.FINESTRE.insert(0, M.finestra(998, 91, "Orologio", 900, 20, 300, 200, 8) if M.programma(91, "Orologio") else {})
ver(mac.finestre()[0]["titolo"] == "Sportello" and all("sopra" not in w for w in mac.finestre()), "una finestra che sta sempre sopra a tutte, di un altro programma, non e' quella davanti", mac.finestre())
M.fine()
