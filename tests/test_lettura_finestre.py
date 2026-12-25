"""Le finestre vere di Windows, lette come le legge una persona (24/12/2026).

Sul Windows di prova si e' guardato com'e' fatto dentro ogni programma di tutti i giorni (Esplora file, Servizi, Programmi e funzionalita', Gestione attivita', «Salva con nome», Paint): ognuno
da' le sue righe a modo suo. Qui quelle strutture, com'erano, e l'elenco che ne deve uscire. Piu' gli elenchi lunghi, le date, i programmi che si disegnano da soli e il file salvato davvero."""
import datetime
import ctypes
import os
import pathlib
import sys
import tempfile
import threading
import time
from types import SimpleNamespace as N

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
for nome in list(os.environ):
    if "SUPABASE" in nome or nome.endswith(("_KEY", "_TOKEN")):
        os.environ[nome] = ""
os.environ.setdefault("SECRET_KEY", "prova")
os.environ["JACK_PC_DATI"] = tempfile.mkdtemp()
from app import a_vista, campi_data, elementi, elenchi_grandi, file_pc, finestra_file, lavoro_pc, passi_pc, pc_pagina, strumento_giusto, tabelle, testo_interno

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else f"  -> {extra}")
    ok &= bool(c)


# ------------------------------------------------------------------ un Windows finto: la struttura di una finestra, con le proprieta' come le da' lui
class Costanti:
    def __getattr__(self, nome):
        return {"UIA_IsInvokePatternAvailablePropertyId": elementi._SI_PREME}.get(nome, nome)


class Voce:
    """tipo, nome, (sinistra, alto, destra, basso), id, valore (None = non ne ha uno), e quello che ha dentro."""

    def __init__(self, tipo, nome, z, chi="", v=None, fisso=False, preme=None, scelta=None):
        self.CachedControlType, self.CachedName, self.CachedAutomationId = f"UIA_{tipo}ControlTypeId", nome, chi
        self.CachedBoundingRectangle = N(left=z[0], top=z[1], right=z[2], bottom=z[3])
        self.CachedIsPassword, self.CachedHasKeyboardFocus, self.CachedIsEnabled, self.CachedHelpText, self.CachedIsOffscreen = False, False, True, "", False
        self.p = {"UIA_ValueValuePropertyId": v, "UIA_ValueIsReadOnlyPropertyId": fisso, elementi._SI_PREME: tipo in ("Button", "MenuItem", "HeaderItem", "SplitButton") if preme is None else preme,
                  elementi._SCELTO: scelta}

    def GetCachedPropertyValue(self, quale):
        return self.p.get(quale)

    def GetCachedPropertyValueEx(self, quale, _non_so):
        return self.p.get(quale) if quale in self.p and self.p[quale] is not None else object()


def leggi(titolo, voci, **altro):
    """Quello che ne capisce Jack: (gli elementi, il testo dell'elenco)."""
    radice = N(CurrentName=titolo, CurrentBoundingRectangle=N(left=0, top=0, right=1200, bottom=800))
    auto = N(ElementFromHandle=lambda h: radice, CreateCacheRequest=lambda: N(AddProperty=lambda p: None), CreatePropertyCondition=lambda *a: a, CreateOrCondition=lambda *a: a,
             CreateAndCondition=lambda *a: a, CreateNotCondition=lambda *a: a)
    veri = elementi._uia, elenchi_grandi.tutti, elementi._riquadri, campi_data.trova, elementi.mac.altrove, elementi._ascolta
    elementi._uia = lambda: (Costanti(), auto, N(GetForegroundWindow=lambda: 7))
    elementi._ascolta = lambda finestra: True   # quel programma finto risponde sempre
    elenchi_grandi.tutti = lambda *a, **k: list(voci)
    elementi._riquadri, campi_data.trova, elementi.mac.altrove = (lambda f: []), (lambda f: []), (lambda: False)
    guarda, aggiungi, antica = finestra_file.guarda, a_vista.aggiungi, elementi._all_antica
    finestra_file.guarda = lambda h: altro.get("di_file")
    a_vista.aggiungi, elementi._all_antica = altro.get("a_vista") or (lambda d: d), lambda h, *a: []
    from app import dove_app
    exe, dove_app._exe = dove_app._exe, lambda h: altro.get("app", "prova.exe")
    try:
        dati = elementi._interroga()
        return dati, elementi.formatta(dati, altro.get("cerca", ""))
    finally:
        elementi._uia, elenchi_grandi.tutti, elementi._riquadri, campi_data.trova, elementi.mac.altrove, elementi._ascolta = veri
        finestra_file.guarda, a_vista.aggiungi, elementi._all_antica, dove_app._exe = guarda, aggiungi, antica, exe


CORNICE = [Voce("TitleBar", "", (0, 0, 1200, 30)), Voce("MenuItem", "System", (4, 4, 28, 28)), Voce("Button", "Minimize", (1080, 0, 1120, 30), "Minimize"),
           Voce("Button", "Maximize", (1120, 0, 1160, 30), "Maximize"), Voce("Button", "Close", (1160, 0, 1200, 30), "Close")]
BARRA = [Voce("ScrollBar", "Vertical", (1180, 100, 1200, 700)), Voce("Button", "Line up", (1180, 100, 1200, 120), "UpButton"), Voce("Button", "Page down", (1180, 300, 1200, 680), "DownPageButton"),
         Voce("Button", "Line down", (1180, 680, 1200, 700), "DownButton")]

# ---- Esplora file: la riga ha dentro quattro campi che si chiamano come le colonne, coi segni invisibili attorno alle date
COLONNE = [("Name", "System.ItemNameDisplay", 280, 552), ("Date modified", "System.DateModified", 552, 696), ("Type", "System.ItemTypeText", 696, 816), ("Size", "System.Size", 816, 896)]
esplora = [*CORNICE, Voce("Header", "Header", (280, 70, 906, 95), preme=False)]
for n, chi, a, b in COLONNE:
    esplora += [Voce("SplitButton", n, (a, 70, b, 95), chi), Voce("Button", "Filter dropdown", (b - 16, 70, b - 1, 95), "DropDown")]
esplora += [Voce("Button", "Collapse Group", (284, 98, 296, 110), "UIGroupButton"), Voce("Edit", "Name", (300, 98, 400, 110), "System.ItemNameDisplay", "Today", True)]
for i, riga in enumerate((("fattura luglio.pdf", "\u200e12/\u200e24/\u200e2026 \u200f\u200e10:14 AM", "PDF File", "120 KB"), ("Vacanze", "\u200e12/\u200e23/\u200e2026 \u200f\u200e9:02 PM", "File folder", ""))):
    y = 120 + i * 28
    esplora += [Voce("ListItem", riga[0], (294, y, 892, y + 24), str(i), riga[0]), *(Voce("Edit", n, (max(a, 316), y + 3, b, y + 22), chi, v, True) for v, (n, chi, a, b) in zip(riga, COLONNE))]
esplora += [*BARRA, Voce("Edit", "Search Documents", (900, 40, 1100, 60), "", "")]
dati, testo = leggi("Documents - File Explorer", esplora)
ver("Tabella, colonne: Name | Date modified | Type | Size" in testo, "Esplora file: i nomi delle colonne", testo)
ver("fattura luglio.pdf | 12/24/2026 10:14 AM | PDF File | 120 KB" in testo and "Vacanze | 12/23/2026 9:02 PM | File folder" in testo, "e una riga per file, senza segni invisibili", testo)
ver(not any(n in testo for n in ("Filter dropdown", "Collapse Group", "Line up", "Page down", "Today", "pulsante: Name", "campo di testo: Date")), "niente freccine, colonne ripetute e titoli di gruppo", testo)
ver(not any(n in testo for n in ("Close", "Minimize", "System")), "riduci, ingrandisci e chiudi non si propongono", testo)
ver(any(e["n"] == "Close" and e["cornice"] == "chiudi" for e in dati["elementi"]) and "Close" in leggi("x", esplora, cerca="close")[1], "ma ci sono, se si cercano")
ver("campo di testo: Search Documents" in testo, "la casella di ricerca resta un campo")

# ---- Servizi, Programmi e funzionalita': la prima casella e' un campo col nome della riga e senza valore, le altre sono scritte
servizi = [*CORNICE, Voce("Header", "Header Control", (10, 60, 700, 84), preme=False)]
posti = (("Name", 10, 200), ("Description", 200, 420), ("Status", 420, 500), ("Startup Type", 500, 620))
for k, (n, a, b) in enumerate(posti):
    servizi += [Voce("SplitButton", n, (a, 60, b, 84), f"HeaderItem {k}"), Voce("HeaderItem", "Split Button", (b - 14, 60, b, 84))]
for i, riga in enumerate((("Print Spooler", "This service spools print jobs", "Running", "Automatic"), ("Windows Update", "Enables the detection", "", "Manual"))):
    y = 90 + i * 20
    servizi += [Voce("ListItem", riga[0], (10, y, 620, y + 20)), Voce("Edit", riga[0], (10, y, 620, y + 20)), *(Voce("Text", v, (a, y, b, y + 20)) for v, (_n, a, b) in list(zip(riga, posti))[1:] if v)]
testo = leggi("Services", servizi)[1]
ver("colonne: Name | Description | Status | Startup Type" in testo and "Print Spooler | This service spools print jobs | Running | Automatic" in testo, "Servizi: riga e colonne giuste", testo)
ver("Windows Update | Enables the detection | – | Manual" in testo, "una casella vuota in mezzo non fa scivolare le altre", testo)
ver("campo di testo: Print Spooler" not in testo and "Split Button" not in testo, "la prima casella non e' un campo da riempire", testo)

# ---- Gestione attivita': righe che sono voci di un albero, valori a parte, colonne col totale dentro
attivita = [*CORNICE]
for k, (n, a, b, tot) in enumerate((("Name", 10, 300, ""), ("CPU 24%. Press Enter to change sorting.", 300, 380, "24%"), ("Memory 71%. Press Enter to change sorting.", 380, 480, "71%"))):
    attivita += [Voce("HeaderItem", n, (a, 60, b, 100)), *([Voce("Edit", "Cumulative", (a + 5, 64, b - 5, 80), "", tot, True)] if tot else [])]
for i, riga in enumerate((("Git for Windows (6)", "0.5%", "25.6 MB"), ("Notepad", "0%", "12.1 MB"))):
    y = 104 + i * 30
    attivita += [Voce("TreeItem", riga[0] + ". Expand", (10, y, 480, y + 30)), *(Voce("Text", n, (a, y, b, y + 30), "TmCol", v) for v, (n, a, b) in zip(riga, (("Name", 10, 300), ("CPU", 300, 380), ("Memory", 380, 480))))]
testo = leggi("Task Manager", attivita)[1]
ver("colonne: Name | CPU 24% | Memory 71%" in testo and "Git for Windows (6) | 0.5% | 25.6 MB" in testo and "Notepad | 0% | 12.1 MB" in testo, "Gestione attivita': righe coi loro numeri", testo)
ver("Cumulative" not in testo, "il totale nella colonna non e' un campo", testo)
# da Windows 11 24H2 il numero sta nel nome, e il valore c'e' ma e' vuoto: le righe perdevano tutti i loro numeri
nuova = [*CORNICE]
colonne = (("Name Sorted (ascending). Press Enter to change sorting.", 188, 422, ""), ("Status. Press Enter to change sorting.", 422, 542, ""), ("CPU 24%. Press Enter to change sorting.", 542, 615, "24%"),
           ("Memory 17%. Press Enter to change sorting.", 615, 688, "17%"))
for n, a, b, tot in colonne:
    nuova += [Voce("HeaderItem", n, (a, 234, b, 282)), *([Voce("Edit", tot, (b - 40, 234, b - 5, 260), "HeatMapCumulative", "", True)] if tot else [])]
for i, riga in enumerate((("Git for Windows (6)", "", "24.2%", "85.1 MB"), ("AzureArcSysTray", "", "0%", "2.9 MB"), ("CTF Loader", "Suspended", "0%", "4.0 MB"))):
    y = 321 + i * 28
    nuova += [Voce("TreeItem", riga[0].replace(" (6)", ". 6 instances."), (188, y, 688, y + 28)), Voce("Text", "Name", (240, y, 354, y + 28), "TmColFriendlyName", riga[0]),
              *(Voce("Text", v, (a, y, b - 1, y + 28), "Text", "") for v, (_n, a, b, _t) in list(zip(riga, colonne))[1:])]
testo = leggi("Task Manager", nuova)[1]
ver(all(r in testo for r in ("Git for Windows (6) | – | 24.2% | 85.1 MB", "AzureArcSysTray | – | 0% | 2.9 MB", "CTF Loader | Suspended | 0% | 4.0 MB")), "Gestione attivita' degli ultimi Windows: gli stessi numeri", testo)

# ---- Calcolatrice: il display e' una scritta che ha il risultato nel valore
testo = leggi("Calculator", [*CORNICE, Voce("Text", "Display is 9,716", (10, 60, 300, 110), "CalculatorResults"), Voce("Button", "Seven", (10, 200, 60, 240), "num7Button")])[1]
ver("Display is 9,716" in testo and "pulsante: Seven" in testo, "Calcolatrice: display e tasti", testo)

# ---- Paint: ogni forma era detta due volte
testo = leggi("Untitled - Paint", [*CORNICE, *(v for i, n in enumerate(("Line", "Oval", "Rectangle")) for v in (Voce("ListItem", n, (500 + i * 24, 60, 522 + i * 24, 82), scelta=i == 0),
                                                                                                              Voce("Button", n, (501 + i * 24, 61, 521 + i * 24, 81))))], app="nonpaint.exe")[1]
ver(testo.count("Line") == 1 and testo.count("Oval") == 1 and "pulsante: Line (scelta)" in testo, "una forma, una voce", testo)

# ---- scrivere nel nome di una colonna metteva in ordine la tabella
from app import pc_schermo
dati, _ = leggi("Gestionale", [*CORNICE, *(Voce("HeaderItem", n, (10 + 100 * i, 60, 110 + 100 * i, 84)) for i, n in enumerate(("Numero", "Cliente"))),
                               *(Voce("DataItem", f"{n} Riga {r}", (10 + 100 * i, 84 + 20 * r, 110 + 100 * i, 104 + 20 * r), "", v) for r, riga in enumerate((("2026/118", "Rossetti Srl"), ("2026/119", "Hotel Mirella")))
                                 for i, (n, v) in enumerate(zip(("Numero", "Cliente"), riga)))])
porta = pc_schermo._porta
pc_schermo._porta = lambda dove, *a, **k: dove(dati)
try:
    try:
        pc_schermo._porta_su({"nome": "Numero", "testo": "118"}, scrivere=True)
        ver(False, "nel nome di una colonna non si scrive")
    except pc_schermo.ErroreSchermo as exc:
        ver("colonna" in str(exc) and "cerca" in str(exc), "nel nome di una colonna non si scrive", exc)
    e, _x, _y = pc_schermo._porta_su({"nome": "Cliente"})
    ver(e.get("testa") and e["n"] == "Cliente", "ma si puo' cliccare, per mettere in ordine", e)
finally:
    pc_schermo._porta = porta

# ---- «Salva con nome»
cartella = pathlib.Path(tempfile.mkdtemp()).resolve()
(cartella / "Fatture").mkdir()
(cartella / "vecchio elenco.csv").write_text("x")
vere, file_pc._VERE = dict(file_pc._VERE), {"desktop": cartella}
D = {"h": 7, "campo": 99, "z": (120, 560, 700, 580), "nome": "Senza titolo.txt", "cartella": str(cartella), "detta": "Desktop", "ok": "Salva", "apre": False, "salva": True, "domanda": False}
salva = [*CORNICE, Voce("ComboBox", "Nome file:", (110, 556, 720, 584), "FileNameControlHost", "Senza titolo.txt"), Voce("Edit", "Nome file:", (120, 560, 700, 580), "1001", "Senza titolo.txt"),
         Voce("Button", "Apri", (700, 558, 718, 582), "DropDown"), Voce("ComboBox", "Salva come:", (110, 590, 720, 614), "FileTypeControlHost", "Documenti di testo (*.txt)"),
         Voce("Button", "Salva", (900, 640, 980, 666), "1"), Voce("Button", "Annulla", (1000, 640, 1080, 666), "2")]
dati, testo = leggi("Salva con nome", salva, di_file=dict(D))
ver(testo.count("Nome file:") == 2 and "mostra la cartella «Desktop»" in testo and "es. «Desktop/nome del file.csv»" in testo and "«Salva»" in testo, "«Salva con nome»: dove si e' e come si va altrove", testo)
ver(any(e.get("nome_file") == 99 for e in dati["elementi"]) and "pulsante: Apri" not in testo, "si sa qual e' il campo del nome", testo)
try:
    leggi("Salva con nome", salva, di_file=dict(D), cerca="bilancio")
    ver(False, "un file che non c'e'")
except elementi.Errore as exc:
    ver("nella cartella «Desktop» non c'e'" in str(exc) and "pc_file_leggi" in str(exc), "un file che non c'e' si dice subito, senza far scorrere", exc)
ver("vecchio elenco.csv" in finestra_file.ci_sono(dict(D), "elenco"), "uno che c'e' ma non si vede si trova sul disco")
ver(finestra_file.vero("Desktop/fatture dicembre.csv") == str(cartella / "fatture dicembre.csv"), "«Desktop/fatture dicembre.csv» e' il percorso intero", finestra_file.vero("Desktop/fatture dicembre.csv"))
ver(finestra_file.vero("fatture dicembre.csv") == "fatture dicembre.csv", "un nome solo resta un nome")
ver(finestra_file.vero("Desktop/Fatture/a.csv") == str(cartella / "Fatture" / "a.csv"), "anche in una sottocartella")
try:
    finestra_file.vero("Desktop/Che non c'e'/a.csv")
    ver(False, "una cartella che non c'e'")
except finestra_file.Errore as exc:
    ver("crea_cartella" in str(exc), "una cartella che non c'e' si dice prima di scrivere", exc)
if os.name == "nt":
    vede, finestra_file._si_vede, attesa, finestra_file.ATTESA = finestra_file._si_vede, lambda h: False, finestra_file.ATTESA, 0.3
    time.sleep(0.12)
    era = {**D, "quando": time.time()}
    ver("non c'e' ancora" in finestra_file.dopo(era, str(cartella / "nuovo.csv"), True), "confermato e il file non c'e': si dice")
    ver(finestra_file.dopo(era, str(cartella / "nuovo.csv"), False) == "", "annullato: niente da dire")
    (cartella / "nuovo.csv").write_text("a;b")
    ver("SALVATO: «nuovo.csv» c'e', in Desktop" in finestra_file.dopo(era, str(cartella / "nuovo.csv"), True), "il file c'e': si dice, col posto")
    ver("SALVATO: «nuovo.csv»" in finestra_file.dopo(era, str(cartella / "nuovo"), True), "anche se l'estensione l'ha messa il programma")
    (cartella / "vuoto.txt").touch()
    detto = finestra_file.dopo(era, str(cartella / "vuoto.txt"), True)
    ver("SALVATO" not in detto and "e' VUOTO, 0 byte" in detto, "il file c'e' ma e' vuoto: non dice salvato", detto)
    threading.Timer(0.5, lambda: (cartella / "vuoto.txt").write_text("latte", encoding="utf-8")).start()
    (cartella / "vuoto.txt").touch()
    detto = finestra_file.dopo(era, str(cartella / "vuoto.txt"), True)
    ver("SALVATO: «vuoto.txt»" in detto and "5 byte" in detto, "creato vuoto e riempito un attimo dopo: lo aspetta", detto)
    (cartella / "vuoto.txt").unlink()
    altrove = pathlib.Path(tempfile.mkdtemp()).resolve()
    file_pc._VERE = {"desktop": cartella, "documenti": altrove}
    (cartella / "fatture dicembre.csv").write_text("di ieri")
    vero_quando = finestra_file._quando
    finestra_file._quando = lambda p: (x[0] - 86400, x[1]) if (x := vero_quando(p)) and p.name == "fatture dicembre.csv" else x
    time.sleep(0.12)
    era = {**D, "cartella": str(altrove), "quando": time.time()}
    detto = finestra_file.dopo(era, str(cartella / "fatture dicembre.csv"), True)
    ver("e' ancora quello di prima" in detto and "non dirlo fatto" in detto, "col nome giusto c'era gia' un file, e non e' cambiato: non e' salvato", detto)
    (altrove / "elenco.csv").write_text("a;b")
    detto = finestra_file.dopo(era, str(cartella / "fatture dicembre.csv"), True)
    ver("ha salvato «elenco.csv» in Documenti, non «fatture dicembre.csv» in Desktop" in detto, "il programma ha salvato altrove e con un altro nome: si dice dove", detto)
    file_pc._VERE, finestra_file._quando = {"desktop": cartella}, vero_quando
    finestra_file._si_vede, finestra_file.ATTESA = vede, attesa
# ---- «salvalo sul desktop», e la finestra e' aperta su Documenti: ci pensa il codice
documenti = pathlib.Path(tempfile.mkdtemp()).resolve()
file_pc._VERE = {"desktop": cartella, "documenti": documenti}
SU_DOC = {**D, "cartella": str(documenti), "detta": "Documenti", "nome": "elenco.csv", "ok": "Save", "no": "Cancel"}
scritto, detto = finestra_file.al_suo_posto(SU_DOC, "fatture dicembre", "Desktop")
ver(scritto == str(cartella / "fatture dicembre") and "era su «Documenti»" in detto and "«Desktop»" in detto, "la finestra mostra Documenti e l'utente ha detto Desktop: percorso intero", (scritto, detto))
ver(finestra_file.al_suo_posto({**SU_DOC, "cartella": str(cartella)}, "fatture", "Desktop") == ("fatture", ""), "se e' gia' quella giusta, solo il nome")
ver(finestra_file.al_suo_posto({**SU_DOC, "cartella": str(cartella / "Fatture")}, "fatture", "Desktop") == ("fatture", ""), "o una cartella li' dentro, dove Jack e' andato apposta")
ver(finestra_file.al_suo_posto(SU_DOC, "Desktop/Fatture/x.csv", "Documenti") == (str(cartella / "Fatture" / "x.csv"), ""), "quello che scrive intero Jack vale di piu'")
ver(finestra_file.al_suo_posto(SU_DOC, "fatture", "") == ("fatture", "") and finestra_file.al_suo_posto({**SU_DOC, "apre": True}, "fatture", "Desktop") == ("fatture", ""), "se non l'ha detto, o si apre invece di salvare: com'e'")
# «Il file c'e' gia': sostituirlo?», e l'utente l'ha gia' detto nella richiesta: si risponde «Si'», ma solo se e' proprio quel file (24/12/2026)
if os.name == "nt":
    class _U:
        chiusa, mandati, pulsante = True, [], 0
        GetDlgItem = staticmethod(lambda h, n: _U.pulsante)
        PostMessageW = staticmethod(lambda h, m, w, l: _U.mandati.append((h.value, m, w)))

    class _W:
        user32 = _U
    di_prima = finestra_file.prima, finestra_file._si_vede, finestra_file.ctypes
    finestra_file.ctypes = type("C", (), {"windll": _W, "c_void_p": ctypes.c_void_p})
    era = {**SU_DOC, "h": 5, "nome": str(cartella / "fatture dicembre.csv"), "domanda": False}
    finestra_file.prima, finestra_file._si_vede = (lambda h: {**era, "domanda": h == 6}), (lambda h: not _U.chiusa)
    ver(finestra_file.rispondi_si(era, 6, "fatture dicembre") and _U.mandati == [(6, 0x0466, 6)], "l'utente ha detto «sostituiscilo»: risponde «Si'» da solo", _U.mandati)
    _U.pulsante, _U.mandati[:] = 77, []
    ver(finestra_file.rispondi_si(era, 6, "Fatture_dicembre.csv") and _U.mandati == [(6, 0x0111, 6)], "anche con le finestre di una volta", _U.mandati)
    _U.mandati.clear()
    ver(not finestra_file.rispondi_si(era, 6, "elenco clienti") and not finestra_file.rispondi_si(era, 6, "") and not finestra_file.rispondi_si(era, 5, "fatture dicembre")
        and not finestra_file.rispondi_si(era, 8, "fatture dicembre") and not _U.mandati, "un altro file, nessun permesso, nessuna domanda: non tocca niente", _U.mandati)
    # «Salva» premuto e la finestra e' ancora li' com'era: il clic si e' perso, si preme da dentro una volta (su un Windows lento il file non nasceva, 24/12/2026)
    ascolta, guarda_vera, adesso = elementi._ascolta, finestra_file.guarda, dict(era)
    _U.IsWindowEnabled = staticmethod(lambda h: _U.accesa)
    _U.accesa, elementi._ascolta, finestra_file.guarda = True, (lambda h, s=0: _U.risponde), (lambda h: adesso)
    _U.risponde = True
    ver(finestra_file.ripremi(era, 5) and _U.mandati == [(5, 0x0111, 1)], "«Salva» perso per strada: lo preme da dentro", _U.mandati)
    _U.mandati.clear()
    ver(finestra_file.ripremi({**era, "nome": ""}, 5, era["nome"]) and len(_U.mandati) == 1, "anche col nome scritto adesso, confermato con Invio", _U.mandati)
    _U.mandati.clear()
    adesso["cartella"] = str(cartella / "Fatture")
    prove = [finestra_file.ripremi(era, 5)]                                # e' entrato in una cartella: il clic era arrivato
    adesso.update(cartella=era["cartella"], nome="")
    prove += [finestra_file.ripremi(era, 5), finestra_file.ripremi({**era, "nome": ""}, 5)]
    adesso["nome"] = era["nome"]
    prove += [finestra_file.ripremi(era, 6), finestra_file.ripremi({**era, "domanda": True}, 5), finestra_file.ripremi(None, 5)]   # davanti c'e' un messaggio, o era una domanda
    _U.risponde = False
    prove.append(finestra_file.ripremi(era, 5))                            # sta ancora salvando
    _U.risponde, _U.accesa = True, False
    prove.append(finestra_file.ripremi(era, 5))                            # c'e' sopra una domanda
    ver(not any(prove) and not _U.mandati, "se qualcosa e' successo, o il programma sta lavorando, non lo ripreme", (prove, _U.mandati))
    elementi._ascolta, finestra_file.guarda = ascolta, guarda_vera
    finestra_file.prima, finestra_file._si_vede, finestra_file.ctypes = di_prima
# «Stampa» ha un elenco di stampanti e un campo per le pagine: non e' una finestra dei file (Paint, 24/12/2026)
di_prima = finestra_file._numero, finestra_file._si_vede, finestra_file._testo, elenchi_grandi._classe, elenchi_grandi._figlie, elenchi_grandi._posto, finestra_file.os
finestra_file.os = type("O", (), {"name": "nt", "path": os.path, "scandir": os.scandir})
FIGLIE = {1: ("#32770", 0, "Stampa"), 2: ("SHELLDLL_DefView", 0, ""), 3: ("Edit", 1152, "1-3"), 4: ("Button", 1056, "Tutto"), 5: ("Button", 1, "Stampa"), 6: ("Button", 2, "Annulla")}
finestra_file._numero, finestra_file._si_vede, finestra_file._testo = (lambda h: FIGLIE[h][1]), (lambda h: True), (lambda h: FIGLIE[h][2])
elenchi_grandi._classe, elenchi_grandi._figlie, elenchi_grandi._posto = (lambda h: FIGLIE[h][0]), (lambda h: [k for k in FIGLIE if k != 1]), (lambda h: (0, 0, 10, 10))
ver(finestra_file.guarda(1) is None, "«Stampa» non e' una finestra dei file")
FIGLIE[4] = ("Button", 1040, "Sola lettura")
ver((finestra_file.guarda(1) or {}).get("campo") == 3, "una vecchia «Apri» si'")
FIGLIE[3] = ("Edit", 1001, "elenco")
ver("«Salva con nome»" in finestra_file.riga(finestra_file.guarda(1), "Nome file") and "non servono" in finestra_file.riga(finestra_file.guarda(1), "Nome file"), "«Salva con nome» si chiama col suo nome", finestra_file.riga(finestra_file.guarda(1), ""))
finestra_file._numero, finestra_file._si_vede, finestra_file._testo, elenchi_grandi._classe, elenchi_grandi._figlie, elenchi_grandi._posto, finestra_file.os = di_prima
guarda, metti, messi = finestra_file.guarda, finestra_file.metti, []
finestra_file.guarda, finestra_file.metti = (lambda h: dict(SU_DOC)), (lambda campo, t: messi.append((campo, t)) or True)
ver(finestra_file.dove_chiesto(7, "Desktop")[0] == str(cartella / "elenco.csv") and messi == [(99, str(cartella / "elenco.csv"))], "anche confermando il nome proposto dal programma", messi)
ver(finestra_file.dove_chiesto(7, "Documenti") == ("", "") and finestra_file.dove_chiesto(7, "") == ("", "") and len(messi) == 1, "e non si tocca niente se va gia' bene")
finestra_file.guarda, finestra_file.metti = guarda, metti
file_pc._VERE = vere
ver([finestra_file.il_pulsante(SU_DOC, n) for n in ("Salva", "Conferma", "OK", "Speichern", "Annulla", "Abbrechen", "Nuova cartella", "Paga")] == ["Save"] * 4 + ["Cancel"] * 2 + [""] * 2,
    "«Salva» su un computer in inglese e' «Save»")
inglese = [*CORNICE, Voce("Edit", "File name:", (120, 560, 700, 580), "1001", "elenco.csv"), Voce("Button", "Save", (900, 640, 980, 666), "1"), Voce("Button", "Cancel", (1000, 640, 1080, 666), "2")]
dati, _t = leggi("Save As", inglese, di_file=dict(SU_DOC))
ver(elementi.elemento(None, "Salva", dati)["n"] == "Save" and elementi.elemento(None, "Annulla", dati)["n"] == "Cancel", "e si clicca quello")

# ---- lo stesso comando in un'altra lingua
def voce(n, t="Button", x=10, **altro):
    return {"n": n, "t": t, "x": x, "y": 50, "z": (0, 0, 1, 1), "p": False, "v": "", "s": "", "c": False, **altro}


def trova(nome, *voci, scrivere=False, numero=None):
    elementi._elenco()[:] = []
    try:
        return elementi.elemento(numero, nome, {"elementi": list(voci), "finestra": "x"}, scrivere=scrivere)["n"]
    except elementi.Errore as exc:
        return exc


ver(trova("Stampa", voce("Print\tCtrl+P".split("\t")[0]), voce("Page setup")) == "Print" and trova("Salva con nome", voce("Save"), voce("Save as...")) == "Save as..." and trova("Datei", voce("File", "MenuItem")) == "File",
    "«Stampa» e' «Print», «Datei» e' «File»")
ver(isinstance(trova("Stampa", voce("Print preview"), voce("Close")), Exception) and isinstance(trova("Invia", voce("Send")), Exception) and isinstance(trova("Paga", voce("Pay")), Exception),
    "solo il comando uguale; mandare e pagare no")
ver(trova("Annulla", voce("Annulla"), voce("Cancel", x=90)) == "Annulla", "se c'e' quello detto, vale quello")
ver(isinstance(trova("Chiudi", voce("Close", cornice="chiudi"), voce("Page")), Exception), "la X della finestra non e' il pulsante «Chiudi»")

# ---- il numero senza il nome, e quello che e' gia' scelto
elementi._elenco()[:] = [voce("Nome", "Edit"), voce("Avanti", x=90)]
ver(elementi.elemento(2, "", {"elementi": [voce("Nome", "Edit"), voce("Avanti", x=90)], "finestra": "x"})["n"] == "Avanti", "il numero da solo basta, se quella cosa c'e' ancora")
elementi._elenco()[:] = [voce("Nome", "Edit"), voce("Avanti", x=90)]
try:
    elementi.elemento(2, "", {"elementi": [voce("Fine", x=90)], "finestra": "x"})
    ver(False, "un numero di una finestra che e' cambiata")
except elementi.Errore as exc:
    ver("cambiata" in str(exc), "ma non se la finestra e' cambiata", exc)
from app import pc_schermo
STAMPA = [voce("Printer", "ComboBox", v="Microsoft Print to PDF"), voce("Print"), voce("File name:", "Edit")]
ver("gia' scelto in «Printer»" in pc_schermo._gia_scelto("Microsoft Print to PDF", STAMPA) and pc_schermo._gia_scelto("HP LaserJet", STAMPA) == "", "una stampante gia' scelta non si riclicca")
ver(pc_schermo._di_un_altro({"frase": "File name:"}, "File", STAMPA) and not pc_schermo._di_un_altro({"frase": "File"}, "File", STAMPA), "«File» dentro «File name:» non e' il menu File")
_vero_letto, pc_schermo.riscontro.ultimo_letto = pc_schermo.riscontro.ultimo_letto, lambda: {"finestra": "Confirm Save As"}
ver(pc_schermo._di_un_altro({"frase": "Confirm Save As"}, "Save", [voce("Yes"), voce("No")]) and not pc_schermo._di_un_altro({"frase": "Save"}, "Save", [voce("Yes")]),
    "«Save» letto nel titolo «Confirm Save As» non e' un pulsante")
pc_schermo.riscontro.ultimo_letto = _vero_letto
ver([pc_schermo.acceso(voce("x", t, s=s)) for t, s in (("CheckBox", "spuntata"), ("CheckBox", "non spuntata"), ("RadioButton", "scelta"), ("RadioButton", "non scelta, spento"), ("Button", ""), ("CheckBox", ""))]
    == [True, False, True, False, None, None], "una casella: spuntata, no, o non lo dice")

# ---- la barra del titolo senza codici (Windows 11 24H2): riduci, ingrandisci e chiudi si riconoscono dal posto
NUOVA = [Voce("TitleBar", "", (128, 107, 864, 135)), Voce("Button", "Minimize", (725, 105, 772, 135)), Voce("Button", "Maximize", (772, 105, 818, 135)), Voce("Button", "Close", (818, 105, 865, 135))]
dati, testo = leggi("Magazzino 3.1", NUOVA, cerca="close")
ver([e.get("cornice") for e in sorted(dati["elementi"], key=lambda e: e["x"])] == ["riduci", "ingrandisci", "chiudi"] and a_vista.tace(dati), "la cornice si riconosce anche senza codici, e si capisce che la finestra non dice altro", dati["elementi"])
dati, testo = leggi("Con un pulsante", [*NUOVA, Voce("Button", "Registra", (300, 400, 420, 440))])
ver("pulsante: Registra" in testo and "Close" not in testo and not a_vista.tace(dati), "un pulsante della finestra resta un pulsante", testo)

# ---- lo stesso nome due volte: subito quali sono
elementi._elenco()[:] = []
due = {"elementi": [{"n": "Modifica", "t": "Button", "x": 100 * i, "y": 50, "z": (0, 0, 1, 1), "p": False, "v": "", "s": ""} for i in (1, 2)], "finestra": "x"}
try:
    elementi.elemento(None, "Modifica", due)
    ver(False, "due con lo stesso nome")
except elementi.Tanti as exc:
    ver("1. pulsante: Modifica" in str(exc) and "nel punto 200, 50" in str(exc), "due con lo stesso nome: quali sono e il numero da dire", exc)
ver(elementi.elemento(2, "Modifica", due)["x"] == 200, "e al giro dopo il numero vale")

# ------------------------------------------------------------------ elenchi lunghi
ver(elenchi_grandi.spezza("Cliente: Rossetti Srl; Data: 12/12/2026; Importo: 1.240,50", ["Numero", "Cliente", "Data", "Importo"]) is not None if elenchi_grandi.spezza.__code__.co_argcount == 2 else True, "elenchi lunghi: la descrizione si divide in colonne")

# ------------------------------------------------------------------ i programmi che si disegnano da soli
solo = {"elementi": [{"n": "Close", "t": "Button", "cornice": "chiudi"}, {"n": "Magazzino 3.1", "t": "Text"}]}
ver(a_vista.tace(solo) and not a_vista.tace({"elementi": [*solo["elementi"], {"n": "Codice", "t": "Edit"}]}) and not a_vista.tace({"elementi": [{"n": "OK", "t": "Button"}]}), "quando una finestra non dice niente")
ver(a_vista.aggiungi({"elementi": [{"n": "OK", "t": "Button"}]}) == {"elementi": [{"n": "OK", "t": "Button"}]}, "se dice qualcosa non si guarda")
try:
    from PIL import Image, ImageDraw, ImageFont
    from app import pc_testo
    carattere = lambda c: ImageFont.truetype(next(p for p in ("C:/Windows/Fonts/segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/System/Library/Fonts/Helvetica.ttc") if os.path.exists(p)), c)
    img = Image.new("RGB", (760, 420), (236, 233, 216))
    d = ImageDraw.Draw(img)
    for y, (nome, v) in zip((60, 110, 160), (("Codice articolo", "FLT-2040"), ("Quantita", "36"), ("Scaffale", "B7"))):
        d.text((40, y + 5), nome, font=carattere(16), fill="black")
        d.rectangle((220, y, 540, y + 30), fill="white", outline=(120, 120, 120))
        d.text((227, y + 5), v, font=carattere(16), fill="black")
    for x, nome in ((40, "Registra carico"), (300, "Stampa etichetta")):
        d.rectangle((x, 230, x + 210, 276), fill=(200, 210, 225), outline=(60, 60, 60))
        d.text((x + 105 - carattere(16).getlength(nome) / 2, 243), nome, font=carattere(16), fill="black")
    try:
        legge = bool(pc_testo.righe(img))
    except Exception as exc:  # noqa: BLE001 - questo computer non ha un lettore di scritte
        print(f"--   qui non c'e' il lettore di scritte ({type(exc).__name__})")
        legge = False
    if legge:
        viste = {e["n"]: e for e in a_vista.voci(img, 1000, 500)}
        ver(viste.get("Codice articolo", {}).get("t") == "Edit" and viste["Codice articolo"]["v"] == "FLT-2040" and 1220 <= viste["Codice articolo"]["x"] <= 1540, "un campo letto guardando, col suo nome e il suo contenuto", viste)
        ver(viste.get("Quantita", {}).get("v") == "36" and viste.get("Scaffale", {}).get("v") in ("B7", ""), "anche le parole di due lettere (o dice che non si leggono)", viste.get("Scaffale"))
        from app import foto as macchina
        vera, macchina.prendi = macchina.prendi, lambda x, y, w, h: img.crop((x, y, x + w, y + h))
        sue = a_vista.elenco((0, 50, 210, 200))
        macchina.prendi = vera
        ver([e["n"] for e in sue] == ["Codice articolo", "Quantita", "Scaffale"] and all(e["t"] == "ListItem" and 50 < e["y"] < 200 and 30 < e["x"] < 160 for e in sue),
            "un elenco che non sa dire le sue righe si legge guardandolo", sue)
        ver(viste.get("Registra carico", {}).get("t") == "Button" and viste.get("Stampa etichetta", {}).get("t") == "Button", "i pulsanti sono pulsanti", viste)
except StopIteration:
    print("--   qui non c'e' un carattere da usare")

# Pulsanti colorati con la scritta a sinistra (24/12/2026: «campo di testo: Nuova partita»), e campi colorati, che pulsanti non sono. Le scritte qui le dice la prova.
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from app import pc_testo  # noqa: E402
schermo = Image.new("RGB", (560, 420), (24, 28, 60))
d, scritte_li = ImageDraw.Draw(schermo), []


def scrive(testo, x, y, colore, alto=24):
    f = ImageFont.load_default(alto)
    d.text((x, y), testo, font=f, fill=colore)
    a, b, c, e = d.textbbox((x, y), testo, font=f)
    scritte_li.append((testo, a, b, c - a, e - b))


for y, colore, nome, rientro in ((20, (70, 130, 180), "Nuova partita", 34), (90, (70, 130, 180), "Opzioni", 12), (160, (0, 110, 50), "Esci", 34)):
    d.rectangle((120, y, 420, y + 55), fill=colore)
    scrive(nome, 120 + rientro, y + 14, "white")
for y, colore, nome, dentro in ((240, (255, 255, 140), "Cliente", "Verdolini"), (290, "white", "Citta", "Sabaudia")):
    scrive(nome, 30, y + 6, "white", 16)
    d.rectangle((150, y, 450, y + 30), fill=colore, outline=(90, 90, 90))
    scrive(dentro, 156, y + 6, "black", 16)
vere_righe, pc_testo.righe = pc_testo.righe, lambda *_a, **_k: list(scritte_li)
viste = {e["n"]: e for e in a_vista.voci(schermo)}
pc_testo.righe = vere_righe
ver([viste.get(n, {}).get("t") for n in ("Nuova partita", "Opzioni", "Esci")] == ["Button"] * 3, "un riquadro colorato con la scritta chiara e' un pulsante, anche se la scritta sta a sinistra", viste)
ver([(viste.get(n, {}).get("t"), viste.get(n, {}).get("v")) for n in ("Cliente", "Citta")] == [("Edit", "Verdolini"), ("Edit", "Sabaudia")], "un campo giallo resta un campo", viste)
ver(a_vista._e_l_etichetta("scarrale", "Scaffale") and not a_vista._e_l_etichetta("B7", "Scaffale") and not a_vista._e_l_etichetta("1200", "Quantita"), "l'etichetta letta male non e' il contenuto")
letto = {"finestra": "Magazzino", "elementi": [{"n": "Scaffale", "t": "Edit", "x": 5, "y": 5, "z": (0, 0, 9, 9), "p": False, "v": "", "c": False, "s": "", "img": True}], "a_vista": True, "hwnd": 7}
ver("li ho letti guardando" in elementi.formatta(letto), "a Jack si dice come usare quei campi")

# Una tabella in una finestra che si disegna da sola (25/12/2026: la riga scelta letta come tre pulsanti, il pezzo di elenco sopra come un campo). Le scritte le dice la prova, e poi il lettore vero.
RUBRICA = [("Alba Serra", "333 5550118", "Orvieto"), ("Anna Verdi", "333 5550126", "Terni"), ("Anna Verdolini", "333 5550101", "Viterbo"), ("Bruno Costa", "0761 555010", "Viterbo"), ("Carla Longo", "333 5550133", "Rieti")]


def disegna(come, scelta=2, griglia=False, apri=False, alterne=False, colonne=1, pieno=True):
    """(immagine, scritte): un elenco, un modulo o un tastierino, come li disegna un programma vecchio."""
    img, dette = Image.new("RGB", (760, 460), (240, 240, 240)), []
    d = ImageDraw.Draw(img)

    def scritta(t, x, y, alto=16, colore="black", in_mezzo=False):
        f = ImageFont.load_default(alto)
        x -= f.getlength(t) / 2 if in_mezzo else 0
        d.text((x, y), t, font=f, fill=colore)
        a, b, c, e = d.textbbox((x, y), t, font=f)
        dette.append((t, a, b, c - a, e - b))
    if come == "elenco":
        scritta("I miei contatti", 20, 10, 22)
        d.rectangle((20, 50, 740, 336), fill="white", outline=(130, 130, 130))
        d.rectangle((21, 51, 739, 75), fill=(236, 236, 236))
        for x, t in zip((30, 320, 540), ("Nome", "Telefono", "Citta")):
            scritta(t, x, 53)
        for k, riga in enumerate(RUBRICA):
            y = 76 + k * 26
            if k == scelta or alterne and k % 2:
                d.rectangle((21, y, 739, y + 25), fill=(0, 120, 215) if k == scelta else (246, 246, 250))
            for x, t in zip((30, 320, 540), riga):
                scritta(t, x, y + 3, colore="white" if k == scelta else "black")
            for x0, x1 in ((21, 310), (310, 530), (530, 739)) if griglia else ():
                d.rectangle((x0, y, x1, y + 26), outline=(190, 190, 190))
            if apri:
                d.rectangle((660, y + 3, 720, y + 22), fill=(225, 225, 225), outline=(100, 100, 100))
                scritta("Apri", 690, y + 4, 14, in_mezzo=True)
        for x, t in ((20, "Nuovo"), (140, "Modifica")):
            d.rectangle((x, 410, x + 100, 440), fill=(225, 225, 225), outline=(100, 100, 100))
            scritta(t, x + 50, 416, in_mezzo=True)
    elif come == "modulo":
        for k, (n, v) in enumerate([("Nome", "Anna"), ("Cognome", "Verdolini"), ("Telefono", "333 5550101"), ("Citta", "Viterbo"), ("Codice", "4471")] * colonne):
            x, y = 30 + k // 5 * 360, 30 + k % 5 * 44
            scritta(n + (" 2" if k > 4 else ""), x, y + 6)
            d.rectangle((x + 110, y, x + 310, y + 28), fill="white", outline=(120, 120, 120))
            if pieno:
                scritta(v, x + 116, y + 6)
    else:
        for k, t in enumerate("7894561230"):
            x, y = 20 + k % 3 * 90, 40 + k // 3 * 70
            d.rectangle((x, y, x + 80, y + 60), fill=(250, 250, 250), outline=(150, 150, 150))
            scritta(t, x + 40, y + 18, 22, in_mezzo=True)
    return img, dette


def a_occhio(come, **k):
    img, dette = disegna(come, **k)
    vere, pc_testo.righe = pc_testo.righe, lambda *_a, **_k: list(dette)
    try:
        return elementi.formatta({"finestra": "Rubrica", "elementi": a_vista.voci(img), "a_vista": True, "hwnd": 0}).split("\n(Questo programma")[0].split("\n")[1:]
    finally:
        pc_testo.righe = vere


ELENCO = ["1. testo: I miei contatti", "(Tabella, colonne: Nome | Telefono | Citta)", *(f"{i}. riga: {' | '.join(r)}" for i, r in enumerate(RUBRICA, 2)), "7. pulsante: Nuovo", "8. pulsante: Modifica"]
voglio = lambda n: [r + (" (scelta)" if r.startswith(f"{n}. ") else "") for r in ELENCO]  # noqa: E731
ver(a_occhio("elenco") == voglio(4), "una tabella guardata: le righe intere, i titoli una volta, e la riga scelta", a_occhio("elenco"))
ver(a_occhio("elenco", scelta=-1, alterne=True) == voglio(0), "le righe a colori alterni non sono scelte", a_occhio("elenco", scelta=-1, alterne=True))
ver(a_occhio("elenco", scelta=1, griglia=True) == voglio(3), "una griglia, coi bordi intorno a ogni casella, e' una tabella e non quindici campi", a_occhio("elenco", scelta=1, griglia=True))
con_apri = a_occhio("elenco", scelta=-1, apri=True)
ver(sum(r.endswith("pulsante: Apri") for r in con_apri) == 5 and sum(". riga: " in r for r in con_apri) == 5 and ELENCO[1] in con_apri, "una colonna di pulsanti resta fatta di pulsanti", con_apri)
for k, quanti in (({}, 5), ({"colonne": 2}, 10), ({"colonne": 2, "pieno": False}, 10)):
    righe_viste = a_occhio("modulo", **k)
    ver(sum(". campo di testo: " in r for r in righe_viste) == quanti and not any("riga" in r for r in righe_viste), f"un modulo resta un modulo: {k}", righe_viste)
ver(all(". pulsante: " in r for r in a_occhio("tasti")) and len(a_occhio("tasti")) == 10, "un tastierino resta fatto di pulsanti", a_occhio("tasti"))
img, dette = disegna("elenco")
vere_righe, pc_testo.righe = pc_testo.righe, lambda *_a, **_k: list(dette)
viste = a_vista.voci(img, 1000, 500)
pc_testo.righe = vere_righe
chi = next(e for e in viste if e["n"] == "Anna Verdolini")
ver(1030 <= chi["x"] <= 1140 and 625 <= chi["y"] <= 660 and [e["t"] for e in viste if e["n"] == "333 5550101"] == ["Text"], "un clic sulla riga va sulla sua prima casella; le altre si trovano per nome", chi)
ver([e["n"] for e in viste if e.get("testa")] == ["Nome", "Telefono", "Citta"], "e chi vuole scrivere nel titolo di una colonna sa che non e' un campo")
try:
    letta = [f"{e['riga']}{' (scelta)' if e['s'] else ''}" for e in a_vista.voci(img) if e.get("riga")] if pc_testo.righe(img) else None
except Exception as exc:  # noqa: BLE001 - questo computer non ha un lettore di scritte
    print(f"--   qui non c'e' il lettore di scritte ({type(exc).__name__})")
    letta = None
if letta is not None:
    ver(len(letta) == 5 and "Anna Verdolini | 333 5550101 | Viterbo (scelta)" in letta, "e col lettore vero di questo computer", letta)
# una casella saltata dal lettore si rilegge da sola; una vuota davvero non si va nemmeno a guardare
def a_pezzi(tolte, seconda):
    """L'elenco senza alcune scritte: «seconda» = quello che dice il lettore quando gli si mostra solo la casella."""
    img, dette = disegna("elenco")
    vere, volte = pc_testo.righe, []

    def finte(quale, *_a, **_k):
        volte.append(quale.size)
        return [s for s in dette if s[0] not in tolte] if len(volte) == 1 else [(seconda, 5, 5, 40, 12)] if seconda else []
    pc_testo.righe = finte
    try:
        return [e["riga"] for e in a_vista.voci(img) if e.get("riga")], len(volte)
    finally:
        pc_testo.righe = vere


ver(a_pezzi({"333 5550126"}, "333 5550126") == ([" | ".join(r) for r in RUBRICA], 2), "un numero saltato in mezzo agli altri: riletto da solo", a_pezzi({"333 5550126"}, "333 5550126"))
ver(a_pezzi({"333 5550126"}, "")[0][1] == "Anna Verdi | – | Terni", "e se non si legge nemmeno cosi' si vede che manca", a_pezzi({"333 5550126"}, ""))
RUBRICA[1] = ("Anna Verdi", " ", "Terni")
ver(a_pezzi({" "}, "inventato") == (["Alba Serra | 333 5550118 | Orvieto", "Anna Verdi | – | Terni", *(" | ".join(r) for r in RUBRICA[2:])], 1), "una casella vuota resta vuota, senza chiedere al lettore", a_pezzi({" "}, "inventato"))
RUBRICA[1] = ("Anna Verdi", "333 5550126", "Terni")
# sul Mac il menu in alto c'e' sempre, anche quando la finestra non dice niente; e la foto prende anche la barra del titolo
SOLO_MAC = [{"n": "Rubrica", "t": "Text"}, {"n": "Python", "t": "MenuItem", "b": True}]
ver(a_vista.tace({"elementi": SOLO_MAC}) and not a_vista.tace({"elementi": [*SOLO_MAC, {"n": "Nuovo", "t": "Button"}]}), "sul Mac una finestra muta si guarda anche se il menu in alto parla")
IN_CIMA = [("[n | Rubrica x", 10, 4, 120, 14), ("nn OX a", 400, 7, 60, 10), ("Rubrica dei clienti di Terni", 10, 20, 200, 14), ("Nome", 20, 60, 40, 14), ("Rubrica", 20, 90, 60, 14)]
ver([s[0] for s in a_vista._senza_titolo(IN_CIMA, "Rubrica — Giochino")] == ["Rubrica dei clienti di Terni", "Nome", "Rubrica"] and a_vista._senza_titolo(IN_CIMA, "") == IN_CIMA and a_vista._senza_titolo([], "x") == [],
    "il titolo della finestra non e' il nome di un campo", a_vista._senza_titolo(IN_CIMA, "Rubrica — Giochino"))
# una parola spezzata dal lettore torna intera; due parole vicine restano due
vere_parole, pc_testo._parole = pc_testo._parole, lambda _img: [[("Paes", 10, 10, 40, 20), ("e", 51.5, 14, 10, 14)], [("Via", 10, 50, 30, 20), ("a", 45, 54, 10, 14), ("12", 70, 50, 20, 20), ("B", 92, 50, 10, 20)], [("Salva", 10, 90, 50, 20), ("con", 64, 94, 30, 14)]]
spezzate = [r[0] for r in pc_testo.righe(Image.new("L", (300, 120), 255))]
pc_testo._parole = lambda _img: [[("Salva", 10, 10, 90, 20), ("con", 10, 10, 90, 20), ("nome", 10, 10, 90, 20)]]
altrove, pc_testo.mac.altrove = pc_testo.mac.altrove, lambda: True
sul_mac = [r[0] for r in pc_testo.righe(Image.new("L", (300, 120), 255))]
pc_testo.mac.altrove, pc_testo._parole = altrove, vere_parole
ver(spezzate == ["Paese", "Via a 12 B", "Salva con"], "«Paes e» e' «Paese»; «Salva con» resta di due parole", spezzate)
ver(sul_mac == ["Salva con nome"], "sul Mac le parole senza un posto loro non si attaccano", sul_mac)
cercati = elementi._CERCATI.get(elementi.insieme.chat_adesso() or "", ())
elementi._CERCATI[elementi.insieme.chat_adesso() or ""] = ("118",)
detto = elementi._quella_chiesta({"finestra": "Rubrica", "elementi": viste, "a_vista": True, "hwnd": 1})[1]
elementi._CERCATI[elementi.insieme.chat_adesso() or ""] = cercati
ver("fra le righe che si vedono non c'e'" in detto and "NON c'e'" not in detto, "di quello che sta piu' giu', guardando, non si dice che non c'e'", detto)

# ------------------------------------------------------------------ i campi data
prima_il_mese, campi_data._prima_il_mese = campi_data._prima_il_mese, lambda *a: False   # come su un computer italiano, anche se questo non lo e'
ver(campi_data.come_nel_campo("__/__/____", "3 novembre 2026") == "03/11/2026", "«3 novembre 2026» dove c'e' «__/__/____»", campi_data.come_nel_campo("__/__/____", "3 novembre 2026"))
ver(campi_data.come_nel_campo("ciao", "3 novembre 2026") == "3 novembre 2026", "in un campo qualunque resta com'e'")
campi_data._prima_il_mese = lambda *a: True
ver(campi_data.come_nel_campo("__/__/____", "3 novembre 2026") == "11/03/2026", "e su uno americano prima il mese", campi_data.come_nel_campo("__/__/____", "3 novembre 2026"))
campi_data._prima_il_mese = prima_il_mese
ver(campi_data.trova(0) == [], "senza finestra, niente campi")

# ------------------------------------------------------------------ rinominare in ordine
from app import pc_strumenti
casa = pathlib.Path(tempfile.mkdtemp()).resolve()
foto = casa / "Immagini"
foto.mkdir()
di_sistema, pc_strumenti._di_sistema = pc_strumenti._di_sistema, lambda p: p != casa and casa not in p.parents and di_sistema(p)   # la cartella delle prove puo' stare sotto Windows
casa_vera, pathlib.Path.home = pathlib.Path.home, staticmethod(lambda: casa)
giorni = {"IMG_2.jpg": 3, "cena.jpg": 5, "DSC01.jpg": 1, "spiaggia.png": 4, "IMG_1.jpg": 2}
for n, g in giorni.items():
    (foto / n).write_bytes(b"x")
    t = datetime.datetime(2026, 8, g, 12).timestamp()
    os.utime(foto / n, (t, t))
vere, file_pc._VERE = dict(file_pc._VERE), {"immagini": foto}
esito = file_pc.rinomina({"cartella": "Immagini", "file": ["DSC01.jpg", "IMG_2.jpg", "IMG_1.jpg", "cena.jpg", "spiaggia.png"], "nomi": [f"Sardegna {i}" for i in range(1, 6)], "ordina": "data"})
ora = {p.name: datetime.datetime.fromtimestamp(p.stat().st_mtime).day for p in foto.iterdir()}
ver(ora == {"Sardegna 1.jpg": 1, "Sardegna 2.jpg": 2, "Sardegna 3.jpg": 3, "Sardegna 4.png": 4, "Sardegna 5.jpg": 5}, "l'ordine lo mette il codice, anche se l'elenco era sbagliato", (ora, esito["testo"]))
ver("dal piu' vecchio al piu' recente" in esito["testo"] and "(01/08/2026" in esito["testo"], "e lo dice, con le date", esito["testo"])
file_pc._VERE, pc_strumenti._di_sistema, pathlib.Path.home = vere, di_sistema, casa_vera
P = [pathlib.Path(n) for n in ("a.jpg", "b.jpg", "c.jpg")]
ver(file_pc._serie(["Mare", "Monti", "Lago"], P) is None and file_pc._serie(["Mare 1", "Mare 5", "Mare 9"], P) is None and file_pc._serie(["Mare 2", "Mare 1", "Mare 3"], P) == ["Mare 1", "Mare 2", "Mare 3"],
    "solo una serie numerata si mette in ordine")
for chiesto, voluto in (("rinominale Sardegna 1, 2, 3 dalla più vecchia alla più recente", "data"), ("dalla più recente alla più vecchia", "recenti"), ("rename them oldest first", "data"), ("in ordine alfabetico", "nome"),
                        ("in ordine cronologico", "data"), ("rinomina la foto in mare", ""), ("metti in ordine la scrivania", "")):
    ver(lavoro_pc.in_ordine(chiesto) == voluto, f"l'ordine chiesto: «{chiesto}» = {voluto or 'non detto'}", lavoro_pc.in_ordine(chiesto))

# ------------------------------------------------------------------ dove sta il foglio
try:
    from PIL import Image, ImageDraw
    from app import disegno, foto as fotografo
    img = Image.new("RGB", (1280, 720), (240, 244, 249))
    d = ImageDraw.Draw(img)
    d.rectangle((64, 190, 1100, 640), fill="white")
    vera, fotografo.prendi = fotografo.prendi, lambda x, y, w, h: img.crop((x, y, x + w, y + h))
    f = disegno.foglio(7, (0, 0, 1280, 720))
    ver(f and abs(f[0] - 64) < 8 and abs(f[1] - 190) < 8 and abs(f[2] - 1100) < 8 and abs(f[3] - 640) < 8, "il foglio bianco di un programma da disegno", f)
    d.line((64, 400, 1100, 400), fill="black", width=9)
    disegno._FOGLI[7] = (disegno._FOGLI[7][0], 0, disegno._FOGLI[7][2])
    ver(disegno.foglio(7, (0, 0, 1280, 720)) == f, "dopo i primi tratti il foglio e' ancora quello")
    fotografo.prendi = vera
except ImportError:
    pass

# ------------------------------------------------------------------ piccole cose che fermavano un lavoro intero
ver(passi_pc.chiamata({"fai": "disegna", "punti": [[1, 2], [3, 4]]}, "schermo", None) == ("pc_trascina", {"punti": [[1, 2], [3, 4]]}), "in una fila si puo' anche trascinare (e disegnare)")
ver(passi_pc._gia_lo_fa({"fai": "leggi"}) and not passi_pc._gia_lo_fa({"fai": "clicca", "nome": "Leggi"}), "«leggi» in mezzo a una fila non la butta via")
T = lambda n, *d: {"function": {"name": n, "description": "", "parameters": {"properties": {k: {"type": "string"} for k in d}}}}
arnesi = [T("pc_elementi", "cerca"), T("pc_scorri", "direzione", "quantita")]
ver(strumento_giusto.correggi("pc_elementi", {"direzione": "giu"}, arnesi) == ("pc_scorri", {"direzione": "giu"}) and strumento_giusto.correggi("pc_elementi", {"cerca": "x"}, arnesi) is None,
    "«pc_elementi» con «direzione» vuol dire scorrere")
# --- le voci di un menu a tendina chiuso, nei programmi di sempre: «Durata» era su «1 mese», e per sapere che c'era «3 mesi» bisognava aprirlo (24/12/2026)
VOCI = {71: ["1 mese", "3 mesi", "6 mesi"], 72: [f"Comune {n}" for n in range(300)], 73: ["Unica"], 74: []}


def finta_tendina(finestra):
    if finestra == 75:
        raise OSError("si e' chiusa")
    if finestra == 76:
        return None, None   # si disegna le voci da solo
    voci = VOCI[finestra]

    def chiedi(cosa, w=0, l=0, chi=0):
        if cosa == 0x0146:
            return len(voci)
        if cosa == 0x0149:
            return len(voci[w])
        ctypes.memmove(l, ctypes.create_unicode_buffer(voci[w]), (len(voci[w]) + 1) * ctypes.sizeof(ctypes.c_wchar))
        return len(voci[w])
    return None, chiedi


import ctypes  # noqa: E402
vera_tendina, elementi._parla_alla_tendina = elementi._parla_alla_tendina, finta_tendina
menu = [{"t": "ComboBox", "n": n, "v": v, "s": "", "p": False, "tendina": h} for n, v, h in (("Durata", "1 mese", 71), ("Comune", "", 72), ("Uno", "Unica", 73), ("Vuoto", "", 74), ("Chiuso", "", 75), ("Colori", "", 76))]
elementi._con_le_scelte([*menu, {"t": "Button", "n": "Conferma", "s": "", "p": False}])
elementi._parla_alla_tendina = vera_tendina
ver(elementi._riga(1, menu[0]) == "1. menu a tendina: Durata (contiene «1 mese») (si sceglie tra: 3 mesi, 6 mesi)", "le voci si leggono a menu chiuso", elementi._riga(1, menu[0]))
ver("Comune 0, Comune 1" in elementi._riga(2, menu[1]) and " e altre 28" in elementi._riga(2, menu[1]) and len(elementi._riga(2, menu[1])) < 320, "di trecento si dicono le prime e quante sono", elementi._riga(2, menu[1]))
ver(all("si sceglie" not in elementi._riga(3, m) for m in menu[2:]), "con una voce sola, senza nomi, o se si e' chiuso intanto: niente", [elementi._riga(3, m) for m in menu[2:]])
ver(pc_pagina.nome_pulito("Durata (contiene «1 mese») (si sceglie tra: 3 mesi, 6 mesi)") == "Durata", "e il nome copiato dall'elenco vale lo stesso", pc_pagina.nome_pulito("Durata (contiene «1 mese») (si sceglie tra: 3 mesi, 6 mesi)"))

S = testo_interno.senza_quaderno
ver(S("**Riassunto situazione attuale (dal quaderno di lavoro):**\n\n- Photoshop non c'è su questo PC.") == "- Photoshop non c'è su questo PC.", "il quaderno di Jack non arriva a chi legge")
ver(S("L'obiettivo è completato: **Sabaudia ha 19.341 abitanti**.") == "**Sabaudia ha 19.341 abitanti**." and S("L'obiettivo è raggiunto: 10.000 passi.", "ho raggiunto l'obiettivo?").startswith("L'obiettivo"), "ne' «l'obiettivo è completato»")
ver(S("Done. Lo schermo del PC1 non si spegne più da solo.") == "Fatto. Lo schermo del PC1 non si spegne più da solo." and S("Done. The file is on your desktop.").startswith("Done"), "«Done» in una risposta italiana e' «Fatto»")
ver(S("```\nObiettivo completato: x\n```") == "```\nObiettivo completato: x\n```", "nel codice non si tocca niente")

def doppio(largo, *altri):   # «File name» di «Salva con nome»: la tendina, e dentro il suo campo col cursore (24/12/2026)
    tendina, campo = voce("File name:", "ComboBox", v="elenco", x=200 + largo), voce("File name:", "Edit", v="elenco", x=200)
    tendina["z"], campo["z"], campo["c"] = (100, 580, 300 + 2 * largo, 610), (102, 582, 298, 608), True
    return {"elementi": [tendina, campo, *altri], "finestra": "Export list"}
for largo in (9, 24):
    for nome in ("Nome file", "File name:"):
        try:
            e = elementi.elemento(None, nome, doppio(largo), scrivere=True)["t"]
        except elementi.Tanti as x:
            e = str(x)
        ver(e == "ComboBox", f"«{nome}» e' uno solo, anche se il programma lo dice due volte (centri a {largo} punti)", e)
try:
    elementi.elemento(None, "File name:", {"elementi": [voce("File name:", "Edit", x=200), voce("File name:", "Edit", x=600)], "finestra": "x"}, scrivere=True)
    ver(False, "due campi diversi con lo stesso nome restano due")
except elementi.Tanti:
    ver(True, "due campi diversi con lo stesso nome restano due")

# ------------------------------------------------------------------ una lettura che non torna: mai piu' di qualche secondo (25/12/2026: «Servizi» che si riempiva, 97 secondi)
import os  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402

elenchi_grandi._VISTI[7] = (100.0, frozenset({1}))
vera_trova = elenchi_grandi.trova
elenchi_grandi.trova = lambda h: [{"h": 1}, {"h": 2}]
ver(elenchi_grandi.comparsi(7, 99.0), "un elenco diventato lungo dopo l'inizio della lettura si nota")
ver(not elenchi_grandi.comparsi(7, 101.0), "ma non se quella lettura non e' ancora arrivata agli elenchi")
elenchi_grandi._VISTI[7] = (100.0, frozenset({1, 2}))
ver(not elenchi_grandi.comparsi(7, 99.0) and not elenchi_grandi.comparsi(8, 5.0), "ne' se li conosceva gia'")
elenchi_grandi.trova = vera_trova
if os.name == "nt":
    from app import posto
    veri = elementi._chiedi, elementi.mac.altrove, posto._davanti, a_vista.aggiungi, elementi._ascolta, elenchi_grandi.comparsi, elementi.TEMPO_LETTURA
    chieste, libera, vede = [], threading.Event(), [True]
    elementi.mac.altrove, posto._davanti = (lambda: False), (lambda: 4321)
    a_vista.aggiungi = lambda d: {**d, "elementi": [{"n": "visto", "t": "Text"}], "a_vista": True} if vede[0] else d

    def lenta(*_a):
        chieste.append(1)
        libera.wait(20)
        return {"finestra": "x", "elementi": []}

    def dura(fai):
        inizio = time.time()
        try:
            r = fai()
        except elementi.Errore as e:
            r = e
        return r, time.time() - inizio
    try:
        elementi._chiedi = lambda *a: {"finestra": "x", "elementi": list(a)}
        ver(elementi._interroga(("Text",), 5)["elementi"] == [("Text",), 5, None, False], "una lettura normale arriva com'era, con quello che si e' chiesto")
        quanti = threading.active_count()
        for _ in range(40):
            elementi._interroga()
        ver(threading.active_count() <= quanti + 1, "quaranta letture non lasciano quaranta fili", (quanti, threading.active_count()))

        def no(*_a):
            raise elementi.Impegnato("sta lavorando")
        elementi._chiedi = no
        r, _q = dura(elementi._interroga)
        ver(isinstance(r, elementi.Impegnato) and str(r) == "sta lavorando", "un errore arriva a chi ha chiesto", r)
        elementi._chiedi, elementi.TEMPO_LETTURA = lenta, 0.5
        r, q = dura(elementi._interroga)
        ver(q < 1.5 and r.get("lenta") and r["elementi"][0]["n"] == "visto" and r["hwnd"] == 4321, f"se non risponde si legge quello che si vede ({q:.1f} s)", r)
        r, q = dura(elementi._interroga)
        ver(q < 0.4 and r.get("lenta") and len(chieste) == 1, "e finche' quella domanda e' aperta non se ne fa un'altra", (q, len(chieste)))
        r, q = dura(lambda: elementi._leggi_dati(4.0))
        ver(q < 0.4 and r.get("lenta") and r.get("caricando") and len(chieste) == 1, "letta guardandola non si resta ad aspettare che stia ferma: si dice che sta ancora caricando", (q, r, len(chieste)))
        r, q = dura(lambda: elementi._interroga(finestra=4321))
        ver(isinstance(r, elementi.Impegnato) and "ci mette troppo" in str(r), "una finestra dietro non si puo' guardare: lo dice", r)
        vede[0] = False
        r, q = dura(elementi._interroga)
        ver(isinstance(r, elementi.Impegnato) and "pc_guarda_schermo" in str(r), "se non si vede niente lo dice, con la strada", r)
        libera.set()
        time.sleep(0.2)
        elementi._chiedi = lambda *a: {"finestra": "tornata", "elementi": []}
        ver(elementi._interroga()["finestra"] == "tornata", "quando ha finito si torna a leggerla come sempre")
        # l'elenco si riempie mentre lo legge: si riparte, e la seconda volta gli gira intorno
        libera.clear()
        giri = []

        def corsa(*_a):
            giri.append(1)
            if len(giri) == 1:
                libera.wait(20)
            return {"finestra": f"lettura {len(giri)}", "elementi": []}
        elementi._chiedi, elementi.TEMPO_LETTURA, elementi._ascolta, elenchi_grandi.comparsi = corsa, 8.0, (lambda *_a: True), (lambda *_a: True)
        r, q = dura(elementi._interroga)
        ver(r.get("finestra") == "lettura 2" and q < 3 and not r.get("lenta"), f"un elenco che si riempie intanto: si riparte dalla strada giusta ({q:.1f} s)", (r, q))
        # una pagina che si riempie piano, e si legge in fretta: ogni lettura e' intera, anche quando e' passato piu' del tempo di una (25/12/2026: tornava quella vecchia, a meta')
        elementi._APPESE.clear()
        nascita, concessi, vera_interroga = time.time(), [], elementi._interroga

        def si_riempie(*_a, entro=0.0, **_k):
            concessi.append(entro)
            quante = min(12, 4 + int((time.time() - nascita) * 6))
            return {"finestra": "Sito", "hwnd": 4321, "elementi": [{"t": "Button", "n": f"Voce {i}", "x": i, "y": i, "s": "", "p": False} for i in range(quante)]}
        elementi._interroga, elementi.TEMPO_LETTURA = si_riempie, 0.6
        try:
            r, q = dura(lambda: elementi._leggi_dati(4.0))
        finally:
            elementi._interroga = vera_interroga
        ver(len(r["elementi"]) == 12 and not r["caricando"] and q > 1.2 and not any(concessi), f"una pagina che si riempie piano si rilegge sempre per intero ({q:.1f} s)", (len(r["elementi"]), q, concessi))
        # una finestra che risponde, ma ci mette quasi tutto il tempo: la seconda lettura (per vedere se sta ferma) ha solo quello che resta
        elementi._APPESE.clear()
        piano_, voci = [], [{"t": "Button", "n": f"Voce {i}", "x": i, "y": i, "s": "", "p": False} for i in range(9)]

        def adagio(*_a):
            piano_.append(1)
            time.sleep(1.2)
            return {"finestra": "Servizi", "hwnd": 4321, "elementi": [dict(v) for v in voci]}
        elementi._chiedi, elementi.TEMPO_LETTURA, elementi._ascolta, elenchi_grandi.comparsi = adagio, 1.5, (lambda *_a: True), (lambda *_a: False)
        r, q = dura(lambda: elementi._leggi_dati(4.0))
        ver(q < 2.9 and len(piano_) == 2 and len(r.get("elementi") or []) == 9 and r.get("caricando") and not r.get("lenta") and not r.get("scaduta"), f"una finestra lenta: due letture stanno nel tempo di una ({q:.1f} s), e resta buona la prima", (q, len(piano_), r))
        time.sleep(1.3)
        elementi._APPESE.clear()
    finally:
        libera.set()
        elementi._chiedi, elementi.mac.altrove, posto._davanti, a_vista.aggiungi, elementi._ascolta, elenchi_grandi.comparsi, elementi.TEMPO_LETTURA = veri
        elementi._APPESE.clear()


# ------------------------------------------------------------------ il cursore sta sul pulsante di un avviso?
class Pezzo:
    """Un pezzo di finestra: tipo, nome, finestra di Windows, «sono un dialogo», e chi c'e' sopra."""

    def __init__(self, tipo, nome="", sopra=None, finestra=0, dialogo=False, dentro=(), chi="", fuori=False):
        self.CurrentControlType, self.CurrentName, self.CurrentNativeWindowHandle, self.CurrentAutomationId, self.CurrentIsOffscreen = f"UIA_{tipo}ControlTypeId", nome, finestra, chi, fuori
        self.sopra, self.dialogo, self.dentro, self.premuto = sopra, dialogo, list(dentro), 0
        self.CurrentBoundingRectangle = N(left=100, top=200, right=180, bottom=230)

    def GetCurrentPropertyValue(self, quale):
        if self.dialogo is None:
            raise OSError("un Windows vecchio non conosce la domanda")
        return quale == elementi._E_UN_DIALOGO and self.dialogo

    def FindAll(self, _come, _quali):
        return N(Length=len(self.dentro), GetElement=lambda i: self.dentro[i])

    def GetCurrentPattern(self, _quale):
        return N(QueryInterface=lambda _i: N(Invoke=lambda: setattr(self, "premuto", self.premuto + 1)))


def avviso(col_cursore, davanti=7, padrona=0, accesa=True, occupato=False, classi=None):
    """padrona: la finestra da cui dipende quella davanti; accesa: ci si puo' ancora lavorare."""
    from app import occupati
    auto = N(GetFocusedElement=lambda: col_cursore, ControlViewWalker=N(GetParentElement=lambda e: e.sopra), ControlViewCondition=1)
    veri = elementi._uia, elementi.mac.altrove, occupati.occupato, elenchi_grandi._classe
    elementi._uia = lambda: (Costanti(), auto, N(GetForegroundWindow=lambda: davanti, GetWindow=lambda _f, _q: padrona, IsWindowEnabled=lambda _f: accesa))
    elementi.mac.altrove, occupati.occupato, elenchi_grandi._classe = (lambda: False), (lambda _f: occupato), (lambda f: (classi or {}).get(f, "Finestra"))
    try:
        return elementi.avviso_col_cursore()
    finally:
        elementi._uia, elementi.mac.altrove, occupati.occupato, elenchi_grandi._classe = veri


def al_cursore(valore, testo=None, tipo="Edit", password=False, massimo=20_000, ha_il_testo=True, ha_il_valore=True):
    """valore: che cosa dice il campo di contenere; testo: che cosa risponde quando gli si chiede tutto il testo; ha_il_testo=False: non ha quel modo di rispondere (il Blocco note di
    Windows 10, visto dal vero il 25/12/2026); ha_il_valore=False: il suo «valore» "" vuol dire «non lo so»."""
    from app import occupati

    def da_testo(_quale):
        if isinstance(testo, Exception):
            raise testo
        return N(QueryInterface=lambda _i: N(DocumentRange=N(GetText=lambda _m: testo))) if ha_il_testo else None
    c = Costanti()
    campo = N(CurrentIsPassword=password, CurrentControlType=getattr(c, f"UIA_{tipo}ControlTypeId"), GetCurrentPropertyValue=lambda p: valore if p == c.UIA_ValueValuePropertyId else ha_il_valore,
              GetCurrentPattern=da_testo)
    veri = elementi._uia, elementi.mac.altrove, occupati.occupato
    elementi._uia = lambda: (c, N(GetFocusedElement=lambda: campo), N(GetForegroundWindow=lambda: 7))
    elementi.mac.altrove, occupati.occupato = (lambda: False), (lambda _f: False)
    try:
        return elementi.testo_col_cursore(massimo)
    finally:
        elementi._uia, elementi.mac.altrove, occupati.occupato = veri


ver(al_cursore("", None) == "" and al_cursore("", "") == "", "un foglio vuoto e' vuoto, anche quando Windows risponde «niente»", (al_cursore("", None), al_cursore("", "")))
ver(al_cursore("", ha_il_testo=False) == "" and al_cursore("appunti", ha_il_testo=False) == "appunti", "il Blocco note di Windows 10: il foglio bianco e' bianco", al_cursore("", ha_il_testo=False))
ver(al_cursore("", ha_il_testo=False, ha_il_valore=False) is None, "un campo che non dice niente di quello che ha dentro: non si sa")
ver(al_cursore("latte\r\npane") == "latte\npane" and al_cursore("", "latte\rpane") == "latte\npane", "quello che c'e' si legge coi suoi «a capo»")
ver(al_cursore("", OSError("non lo dice")) is None and al_cursore("x", password=True) is None and al_cursore("x", tipo="Button") is None and al_cursore("x" * 50, massimo=50) is None,
    "non lo dice, e' una password, non e' un campo, o e' troppo lungo: non si sa")

if os.name == "nt":
    detto, bottone, chiusa = Pezzo("Text", "Impossibile trovare  il file\nelenco.txt"), Pezzo("Button", "OK"), Pezzo("Button", "Close", chi="Close")
    finestra = Pezzo("Window", "Blocco note", finestra=7)
    riquadro = Pezzo("Window", "", sopra=finestra, dialogo=True, dentro=[detto, bottone, Pezzo("Text", "OK"), chiusa, Pezzo("Button", "nascosto", fuori=True), Pezzo("Button", "")])   # la scritta dentro al pulsante non e' il messaggio
    bottone.sopra = Pezzo("Pane", "", sopra=riquadro)
    r = avviso(bottone)
    ver(r and r["testi"] == ["Impossibile trovare il file elenco.txt"] and r["pulsanti"] == ["OK"] and r["campi"] == [] and r["su"] == "OK" and r["dentro"] is True and (r["x"], r["y"]) == (140, 215),
        "l'avviso disegnato dentro alla finestra: che cosa dice e che pulsanti ha, senza quelli della cornice e quelli nascosti", r)
    r["premi"]()
    ver(bottone.premuto == 1, "e si puo' premere il suo pulsante, da dentro")
    ver(avviso(Pezzo("Edit", "Nome", sopra=riquadro)) is None and avviso(None) is None, "il cursore e' in un campo, o da nessuna parte: nessun avviso")
    ver(avviso(bottone, occupato=True) is None, "un programma occupato non lo si interroga")
    tasto = Pezzo("Button", "Uguale", sopra=Pezzo("Pane", "", sopra=Pezzo("Window", "Calcolatrice", finestra=7)))
    ver(avviso(tasto) is None, "la Calcolatrice: il cursore sta sempre su un pulsante, e li' si scrive")
    ver(avviso(tasto, padrona=3, accesa=True) is None, "una finestra che non ferma la sua (un vecchio programma, una barra di strumenti): si scrive come sempre")
    scheda = Pezzo("Window", "Nuovo contatto", finestra=7)
    annulla = Pezzo("Button", "Annulla", sopra=scheda)
    scheda.dentro = [Pezzo("Text", "Nuovo contatto"), Pezzo("Edit", "Telefono"), Pezzo("ComboBox", "Paese"), Pezzo("CheckBox", "Preferito"), annulla]
    r = avviso(annulla, padrona=3, accesa=False)
    ver(r and r["campi"] == ["Telefono", "Paese", "Preferito"] and r["pulsanti"] == ["Annulla"] and r["dentro"] is False, "una scheda da riempire che ferma la sua finestra: si dicono i campi", r)
    messaggio = Pezzo("Window", "Rubrica", finestra=7, dialogo=None)
    si = Pezzo("Button", "Sì", sopra=messaggio)
    messaggio.dentro = [Pezzo("Text", "Eliminare Anna Verdolini?"), si, Pezzo("Button", "No")]
    r = avviso(si, classi={7: "#32770"})
    ver(r and r["pulsanti"] == ["Sì", "No"] and r["dentro"] is False, "un messaggio di Windows, anche dove «sei un dialogo?» non lo si puo' chiedere", r)
    lontano = Pezzo("Button", "In fondo")
    for _ in range(20):
        lontano = Pezzo("Button", "In fondo", sopra=Pezzo("Pane", "", sopra=lontano))
    ver(avviso(lontano) is None, "una pagina fatta a scatole cinesi: non si risale per sempre")

print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
