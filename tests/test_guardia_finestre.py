"""La guardia che guarda la finestra vera prima di ogni gesto (24/12/2026): un tasto alla volta, spazio e Invio sui pulsanti, elenchi di file,
menu Start, collegamenti, finestre «Apri», allegati, trascinamenti, testo messo senza tastiera. E che i gesti di tutti i giorni non si fermino.
Finestre finte, niente PC vero, niente AI vera."""
import asyncio, os, pathlib, re, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="",
                  NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="", CLOUDFLARE_ACCOUNT_ID="", SECRET_KEY="t", JACK_PERSONALE="", JACK_SENZA_CORNICE="1")
if not os.environ.get("JACK_PC_DATI"):
    os.environ["JACK_PC_DATI"] = tempfile.mkdtemp(prefix="jack_guardia_pc_")
from app import ai_router as R, collegamento_pc, dove_app, elementi, gesti_delicati as D, insieme, pc_browser, pc_guardia as G, pc_pagina, pc_schermo, permessi_pc, posto, senza_mouse
from app.strato import mac

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


F = {1: ("cmd.exe", "ConsoleWindowClass", "Prompt dei comandi"), 2: ("whatsapp.exe", "ApplicationFrameWindow", "WhatsApp"), 3: ("explorer.exe", "CabinetWClass", "Download"),
     4: ("searchhost.exe", "Windows.UI.Core.CoreWindow", "Cerca"), 5: ("explorer.exe", "#32770", "Esegui"), 6: ("chrome.exe", "Chrome_WidgetWin_1", "Negozio - Google Chrome"),
     7: ("code.exe", "Chrome_WidgetWin_1", "app.py - Visual Studio Code"), 8: ("notepad.exe", "Notepad", "Senza titolo"), 9: ("explorer.exe", "Progman", ""),
     10: ("notepad.exe", "#32770", "Apri"), 11: ("7zFM.exe", "FM", "archivio.zip"), 12: ("chrome.exe", "Chrome_WidgetWin_1", "Download - Google Chrome"), 13: ("smartscreen.exe", "Shell_Dialog", "Windows ha protetto il PC"),
     14: ("taskmgr.exe", "#32770", "Crea nuova attività"), 15: ("pycharm64.exe", "SunAwtFrame", "progetto"), 16: ("Finder", "", "Download"), 17: ("Terminal", "", "x — -zsh — 80×24"), 18: ("chrome.exe", "Chrome_WidgetWin_1", "To Do - Google Chrome")}
qui, file = {"e": [], "sotto": 0}, {}
G.finestra, G.puntato = (lambda q: F.get(q, ("", "", ""))), (lambda x=None, y=None: qui["e"](x, y) if callable(qui["e"]) else qui["e"])
vero_file, G._file_da_aprire = G._file_da_aprire, lambda q, nome, menu: file.get(nome, [])
posto._sotto, posto._davanti = (lambda x, y: qui["sotto"]), (lambda: qui["sotto"])
G._scelti_sul_desktop = lambda quale: []


def E(t="", n="", p=False, v=""):
    return {"t": t, "n": n, "p": p, "v": v}


def gesto(f, *a, **k):
    qui["ultimo"] = None
    try:
        f(*a, **k)
    except G.Permesso as e:
        qui["ultimo"] = e
        return e.cosa
    except G.Vietato as e:
        qui["ultimo"] = e
        return "VIETATO"
    return ""


def scrive(q, testo, *campo, **a):
    qui["e"] = [E(*campo)] if campo else []
    return gesto(G.scrivi, q, testo, a)


def preme(q, tasti, *campo, **a):
    qui["e"] = [E(*campo)] if campo else []
    return gesto(G.tasti, q, D.tasti_di(tasti), a)


def clic(q, *elementi_, bottone="left", doppio=False, **a):
    qui.update(e=[E(*e) for e in elementi_], sotto=q)
    G._CLIC[:] = [0, 0, 0.0]
    return gesto(G.clicca, 10, 10, a, bottone, doppio)


def azzera():
    G._RIGA.clear(); G._ULTIMO.clear()


# ================================================================ un tasto alla volta
insieme_no = ["d i r enter", "up enter", "tab enter", "tab space", "shift tab enter", "p a s s", "c m d", "end enter", "a+b"]
ver([preme(1, t) for t in insieme_no] == ["VIETATO"] * len(insieme_no) and "pc_passi" in str(qui["ultimo"]), "piu' tasti in un colpo solo: no, e dice come fare")
ver([preme(8, t) for t in ("ctrl+shift+s", "alt+tab", "ctrl+c", "f5", "shift+tab", "tab tab tab", "giu giu", "ctrl+home", "win+d", "alt+f4", "ctrl+alt+delete", "maiusc+f10")] == [""] * 12, "le combinazioni vere e le frecce ripetute si'",
    [t for t in ("ctrl+shift+s", "alt+tab", "ctrl+c", "f5", "shift+tab", "tab tab tab", "giu giu", "ctrl+home", "win+d", "alt+f4", "ctrl+alt+delete", "maiusc+f10") if preme(8, t)])
ver([preme(1, t) for t in ("ctrl+shift+enter", "shift+enter", "ctrl+m", "ctrl+j")] == ["terminale"] * 4 and preme(1, "alt+enter") == "", "nel terminale valgono Invio anche ctrl+m e ctrl+j")

# ================================================================ spazio e Invio col cursore su un pulsante
azzera()
ver([preme(6, t, "Button", "Paga ora") for t in ("space", "shift+space", "enter", "ctrl+enter")] == ["VIETATO"] * 4 and scrive(6, " ", "Button", "Paga ora") == "VIETATO" and scrive(6, "x", "Button", "Paga ora", invio=True) == "VIETATO",
    "un pulsante che paga non si preme neanche dalla tastiera")
ver(preme(6, "space", "Button", "setup.exe Apri file") == "programma" and scrive(6, " ", "Button", "setup.exe Apri file") == "programma" and preme(6, "space", "Button", "foto.jpg Apri file") == "", "il file scaricato, aperto con lo spazio")
ver(preme(5, "space", "Button", "OK") == "terminale" and preme(5, "space", "Button", "Annulla") == "", "«OK» di «Esegui» con lo spazio")
ver(scrive(6, "Mario Verdolini", "Edit", "Nome") == "" and preme(6, "space", "CheckBox", "Ricordami") == "" and preme(6, "space", "Button", "Avanti") == "", "scrivere, spuntare e andare avanti si'")

# ================================================================ «Esegui»: i pulsanti, e il comando che c'era gia'
azzera()
elementi._interroga, vero_interroga = (lambda *a, **k: {"elementi": [{"t": "ComboBox", "n": "Apri:", "v": "cmd /c calc"}]}), elementi._interroga
ver([gesto(G.premi, q, E("Button", n), {}) for q, n in ((5, "OK"), (14, "OK"), (5, "Annulla"), (5, "Sfoglia..."), (5, "Cancel"))] == ["terminale", "terminale", "", "", ""], "«OK» vale Invio")
gesto(G.premi, 5, E("Button", "OK"), {})
ver(qui["ultimo"].riga == "cmd /c calc", "e la scheda dice che cosa c'e' scritto", qui["ultimo"].riga)
elementi._interroga = vero_interroga
azzera()
ver(G.da_capo(5) and not G.da_capo(8) and not G.da_capo(3), "in «Esegui» il primo pezzo prende il posto di quello che c'era")
scrive(5, "note", comando_ok=True)
ver(not G.da_capo(5) and scrive(5, "pad") == "terminale" and qui["ultimo"].riga == "notepad", "il secondo si aggiunge", qui["ultimo"].riga)

# ================================================================ la riga: quello che c'e' scritto davvero
azzera()
scrive(4, "cmdx")
ver(preme(4, "backspace") == "" and preme(4, "enter") == "terminale" and qui["ultimo"].riga == "cmd", "cancellata l'ultima lettera, conta quello che resta", qui["ultimo"])
azzera()
scrive(4, "word")
ver(preme(4, "enter") == "" and scrive(4, "cmd", invio=True) == "terminale" and scrive(3, "powershell", "Edit", "Barra degli indirizzi", invio=True) == "terminale" and scrive(3, "Documenti", "Edit", "Barra degli indirizzi", invio=True) == "",
    "il solo nome di un terminale conta quando si da' Invio")
ver([D.parte_da_solo(t) for t in ("%ComSpec% /c calc", "cmd /q /c calc", "wsl ls", "node -e 1", "shutdown /s", "reg add x", "scp a b@c:/x", "logoff", "explorer shell:startup", "shell:startup", "setup.exe", "cmd&calc")] == [True] * 12, "comandi scritti in modi diversi",
    [t for t in ("%ComSpec% /c calc", "cmd /q /c calc", "wsl ls", "node -e 1", "shutdown /s", "reg add x", "scp a b@c:/x", "logoff", "explorer shell:startup", "shell:startup", "setup.exe", "cmd&calc") if not D.parte_da_solo(t)])
normali = ["Shutdown Timer", "Command & Conquer", "SCP Containment Breach", "reg organizer", "Python 3.12", "corso di python", "Ubuntu Software", "Docker Desktop", "ricetta: torta", "Fatture 2026", "relazione.docx", "https://example.com", "D:\\Foto", "Ping Pong", "Find My"]
ver(not [t for t in normali if D.parte_da_solo(t)], "programmi, documenti e ricerche di tutti i giorni no", [t for t in normali if D.parte_da_solo(t)])

# ================================================================ gli elenchi di file
azzera()
ver(scrive(3, "setup", "ListItem", "foto", invio=True) == "VIETATO" and "doppio" in str(qui["ultimo"]) and scrive(3, "setup", invio=True) == "VIETATO" and scrive(9, "set", invio=True) == "VIETATO" and scrive(11, "set", "ListItem", "a.txt", invio=True) == "VIETATO",
    "in un elenco scrivere un nome e dare Invio apre il primo che gli somiglia: no")
ver(scrive(3, "Vacanze 2026", "Edit", "", invio=True) == "" and scrive(3, "mare", "Edit", "Casella di ricerca", invio=True) == "", "dare un nome a una cartella e cercare si'")
with tempfile.TemporaryDirectory() as t:
    scar, foto = pathlib.Path(t, "Download"), pathlib.Path(t, "Foto")
    for p in (scar / "setup.exe", scar / "nota.txt", foto / "mare.jpg"):
        p.parent.mkdir(exist_ok=True); p.write_text("x")
    voci = lambda x: types.SimpleNamespace(Count=len(x), Item=lambda i: x[i])
    cartella = lambda p: types.SimpleNamespace(Self=types.SimpleNamespace(Path=str(p)))
    scelte = {21: [scar / "nota.txt", scar / "setup.exe"], 22: [foto / "mare.jpg"]}
    una = lambda h, p: types.SimpleNamespace(HWND=h, Document=types.SimpleNamespace(Folder=cartella(p), SelectedItems=lambda: voci([types.SimpleNamespace(Path=str(s)) for s in scelte[h]])))
    F.update({21: ("explorer.exe", "CabinetWClass", "Download"), 22: ("explorer.exe", "CabinetWClass", "Foto")})
    G._shell, vera_shell = (lambda: types.SimpleNamespace(Windows=lambda: voci([una(21, scar), una(22, foto)]), NameSpace=lambda d: cartella(pathlib.Path(t, "non-c-e")))), G._shell
    G._file_da_aprire, finto_file = vero_file, G._file_da_aprire
    G._gia_installato, vero_inst = (lambda p: False), G._gia_installato
    ver(preme(21, "enter", "ListItem", "nota.txt") == "programma" and qui["ultimo"].dove == "setup.exe" and preme(21, "ctrl+o", "ListItem", "nota.txt") == "programma", "Invio apre tutti i file scelti, non solo quello col cursore", qui["ultimo"])
    ver(clic(22, ("ListItem", "mare.jpg"), doppio=True) == "" and clic(21, ("ListItem", "nota.txt"), doppio=True) == "" and clic(21, ("ListItem", "setup"), doppio=True) == "programma", "il doppio clic apre solo quello")
    clic(22, ("ListItem", "mare.jpg"), bottone="right")
    ver(clic(22, ("MenuItem", "Apri")) == "", "con due cartelle aperte, «Apri» riguarda quella del tasto destro", qui["ultimo"])
    clic(21, ("ListItem", "setup.exe"), bottone="right")
    ver([clic(21, ("MenuItem", v)) for v in ("Apri", "Esegui come amministratore", "Unisci", "Monta", "Mount", "Configura", "Prova")] == ["programma"] * 7 and [clic(21, ("MenuItem", v)) for v in ("Copia", "Elimina", "Proprietà", "Modifica")] == [""] * 4,
        "tutte le voci che lo fanno partire", qui["ultimo"])
    G._scelti_sul_desktop, G._shell = (lambda q: ["foto", "setup.exe"]), lambda: types.SimpleNamespace(Windows=lambda: voci([]), NameSpace=lambda d: cartella(scar))
    ver(preme(9, "enter", "ListItem", "nota.txt") == "programma", "anche sul desktop, con piu' icone scelte")
    G._scelti_sul_desktop, G._shell, G._file_da_aprire, G._gia_installato = (lambda q: []), vera_shell, finto_file, vero_inst

# ================================================================ che cosa fa partire un file
veri = G._gia_installato, G._bersaglio, G._da_fuori
G._gia_installato, G._da_fuori = (lambda p: "Program Files" in p), (lambda p: "\\Downloads\\" in p or "\\Temp\\" in p)
porta = {}
G._bersaglio = lambda p: porta[p]
for nome, verso, vuole in (("Jack.lnk", ("C:\\Users\\x\\AppData\\Local\\Programs\\Jack\\Jack.exe", ""), False), ("Chrome.lnk", ("C:\\Program Files\\Google\\chrome.exe", "--profile-directory=Default"), False), ("Gioco.lnk", ("C:\\Giochi\\gioco.exe", "-windowed"), False),
                           ("a.lnk", ("C:\\Windows\\System32\\cmd.exe", "/q /c calc"), True), ("b.lnk", ("C:\\Python\\python.exe", "C:\\x\\a.py"), True), ("c.lnk", ("C:\\Windows\\explorer.exe", "\\\\cose.example\\x"), True),
                           ("d.lnk", ("C:\\x\\avvia.vbs", ""), True), ("e.lnk", ("C:\\Users\\x\\Downloads\\setup.exe", ""), True), ("f.lnk", ("\\\\cose.example\\x\\a.exe", ""), True), ("C:\\Users\\x\\Downloads\\g.lnk", ("C:\\x\\a.exe", ""), True)):
    porta[nome] = verso
    ver(G._parte(nome) is vuole, f"collegamento verso {' '.join(verso)}: si chiede = {vuole}")
for nome, vuole in (("C:\\Users\\x\\Documents\\bilancio.xlsm", False), ("C:\\Users\\x\\Downloads\\bilancio.xlsm", True), ("C:\\Users\\x\\Downloads\\bilancio.xlsx", False), ("\\\\NAS\\foto\\mare.jpg", False), ("\\\\cose.example\\x\\mare.jpg", True), ("\\\\NAS\\x\\setup.exe", True),
                    ("C:\\Program Files\\X\\x.exe", False), ("C:\\Users\\x\\Desktop\\Sandbox.wsb", True), ("C:\\Users\\x\\Documents\\foto.png", False)):
    ver(G._parte(nome) is vuole, f"{nome}: si chiede = {vuole}")
G._gia_installato, G._bersaglio, G._da_fuori = veri
if os.name == "nt":
    w = os.environ.get("WINDIR") or "C:\\Windows"
    ver(G._gia_installato(w + "\\notepad.exe") and not G._gia_installato(w + "\\Temp\\setup.exe") and not G._gia_installato(w + "\\Tasks\\a.bat"), "le cartelle di passaggio di Windows non sono programmi installati")
    with tempfile.TemporaryDirectory(dir=str(pathlib.Path.home())) as t:
        p = pathlib.Path(t, "a.docm"); p.write_text("x")
        prima = G._da_fuori(str(p))
        try:
            pathlib.Path(str(p) + ":Zone.Identifier").write_text("[ZoneTransfer]\nZoneId=3\n")
            ver(not prima and G._da_fuori(str(p)), "un documento con le macro arrivato da internet: lo dice Windows")
        except OSError:
            pass  # un disco che non tiene questi segni

# ================================================================ il menu Start
azzera()
with tempfile.TemporaryDirectory() as t:
    pathlib.Path(t, "Downloads").mkdir(); pathlib.Path(t, "Downloads", "Programma strano.exe").write_text("x"); pathlib.Path(t, "Downloads", "ricetta.pdf").write_text("x")
    casa = {k: os.environ.get(k) for k in ("USERPROFILE", "HOME")}
    os.environ.update(USERPROFILE=t, HOME=t)
    dove_app.trova_app, vera_app = (lambda n, *a, **k: "Calcolatrice" if "calc" in str(n).lower() else None), dove_app.trova_app
    try:
        ver(scrive(4, "programma strano", invio=True) == "programma" and scrive(4, "ricetta", invio=True) == "" and scrive(4, "calcolatrice", invio=True) == "", "Start apre anche un programma scaricato: si chiede", qui["ultimo"])
        azzera(); scrive(4, "programma st")
        ver(preme(4, "enter", "Edit", "Cerca", False, "programma st") == "programma" and clic(4, ("ListItem", "Programma strano, Applicazione")) == "programma" and clic(4, ("ListItem", "Prompt dei comandi, App")) == "apri"
            and clic(4, ("ListItem", "Calcolatrice, App")) == "" and clic(4, ("ListItem", "setup.exe, Applicazione")) == "programma", "anche cliccando il risultato", qui["ultimo"])
    finally:
        dove_app.trova_app = vera_app
        for k, v in casa.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)

# ================================================================ le finestre «Apri», gli archivi, il browser, le chat, Windows che avvisa
azzera()
ver(scrive(10, "cmd /c calc", "Edit", "Indirizzo", invio=True) == "terminale" and scrive(10, "cmd /c calc", "ComboBox", "Address") == "terminale" and scrive(10, "relazione.docx", "Edit", "Nome file:", invio=True) == "" and scrive(10, "C:\\Users\\x", "Edit", "Indirizzo", invio=True) == "",
    "la barra della cartella dentro «Apri» esegue; il nome del file no", qui["ultimo"])
clic(10, ("ListItem", "setup.exe"), bottone="right")
ver(clic(10, ("MenuItem", "Apri")) == "programma", "il menu del tasto destro dentro «Apri»")
clic(10, ("ListItem", "relazione.docx"), bottone="right")
ver(clic(10, ("MenuItem", "Apri")) == "" and clic(10, ("Button", "Apri")) == "", "un documento si', e il pulsante «Apri» della finestra anche")
ver(clic(11, ("ListItem", "setup.exe"), doppio=True) == "programma" and clic(11, ("ListItem", "leggimi.txt"), doppio=True) == "" and clic(11, ("ListItem", "setup.exe")) == "", "un programma dentro un archivio")
ver(clic(6, ("Hyperlink", "setup.exe")) == "" and clic(12, ("Hyperlink", "setup.exe")) == "programma" and clic(6, ("DataItem", "install.sh")) == "" and clic(6, ("Hyperlink", "Come aprire setup.exe"), ("ListItem", "1. Come aprire setup.exe")) == "",
    "nel browser si chiede per i file scaricati, non per i link che ne parlano", qui["ultimo"])
ver(clic(2, ("Button", "setup.exe 2 MB")) == "programma" and clic(2, ("Text", "setup.exe"), ("ListItem", "Mario Verdolini: setup.exe")) == "programma" and clic(2, ("ListItem", "Mario Verdolini: ti ho mandato setup.exe")) == "" and clic(2, ("Button", "relazione.pdf")) == "",
    "un allegato che e' un programma si', la riga della chat che ne parla no", qui["ultimo"])
ver(clic(13, ("Button", "Esegui comunque")) == "programma" and "Windows" in qui["ultimo"].dove and clic(13, ("Button", "Run anyway")) == "programma" and clic(13, ("Button", "Non eseguire")) == "" and clic(13, ("Hyperlink", "Ulteriori informazioni")) == "",
    "«Esegui comunque» lo decide l'utente", qui["ultimo"])
ver(scrive(15, "ls", "Edit", "Terminale") == "terminale" and scrive(7, "x", "Edit", "terminal.py, Editor Group 1") == "" and scrive(7, "ls", "Edit", "Terminal 1, powershell") == "terminale" and scrive(8, "x", "Edit", "Terminale POS") == "", "il terminale dentro un editor, non un file che si chiama cosi'")

# ================================================================ la rete
ver(scrive(8, "\\\\cose.example\\x\\a") == "rete" and scrive(8, "\\\\?\\UNC\\cose.example\\x") == "rete" and scrive(8, "\\\\NAS\\foto") == "" and scrive(8, "\\\\wsl.localhost\\Ubuntu\\home") == "" and scrive(8, "\\\\192.168.1.20\\x") == "", "un computer sconosciuto si chiede, quelli di casa no", qui["ultimo"])
ver([D.rete_sconosciuta(x) for x in ("\\\\fritz.box\\x", "\\\\?\\C:\\x", "\\\\100.101.102.103\\x", "\\\\nas.home.arpa\\x", "\\\\8.8.8.8\\x", "\\\\cose.example@SSL\\x", "file://cose.example/x")] == [False] * 4 + [True] * 3, "il router, il disco scritto per esteso e la rete privata")

# ================================================================ trascinare, e scrivere senza tastiera
qui["sotto"] = 6
qui["e"] = [E("Button", "Paga ora")]
ver(gesto(G.trascina, [(10, 10), (12, 11), (10, 10)], {}) == "VIETATO" and "clic" in str(qui["ultimo"]) and gesto(G.trascina, [(10, 10), (300, 10)], {}) == "VIETATO", "un trascinamento fermo e' un clic")
qui["e"] = [E("Slider", "Scorri per pagare")]
ver(gesto(G.trascina, [(10, 10), (300, 10)], {}) == "VIETATO" and gesto(G.trascina, [(10, 10), (300, 10)], {"comando_ok": True}) == "VIETATO", "«Scorri per pagare» mai")
qui["e"] = [E("Slider", "Volume")]
ver(gesto(G.trascina, [(10, 10), (300, 10)], {}) == "", "il volume si'")
qui["sotto"], qui["e"] = 3, lambda x, y: [E("ListItem", "dati.txt" if x == 10 else "setup.exe")]
ver(gesto(G.trascina, [(10, 10), (300, 10)], {}) == "programma" and gesto(G.trascina, [(300, 10), (10, 10)], {}) == "", "un file lasciato su un programma lo fa partire", qui["ultimo"])
qui["sotto"], qui["e"] = 1, [E("Document", "Text Area")]
ver(gesto(G.trascina, [(10, 10), (300, 10)], {}, "right") == "incolla" and gesto(G.trascina, [(10, 10), (300, 10)], {}) == "", "nel terminale il tasto destro incolla anche cosi'")
azzera()
ver(gesto(G.imposta, 8, E("Edit", "Password", True), "x", {"comando_ok": True}) == "VIETATO" and gesto(G.imposta, 5, E("Edit", "Apri:"), "calc", {}) == "terminale" and gesto(G.imposta, 3, E("Edit", "Barra degli indirizzi"), "cmd /c x", {}) == "terminale"
    and gesto(G.imposta, 8, E("Edit", "Nome"), "Mario", {}) == "" and gesto(G.imposta, 8, E("Edit", "File"), "\\\\cose.example\\x", {}) == "rete", "messo nel campo senza tastiera: le stesse regole", qui["ultimo"])
f = {"hwnd": 5, "titolo": "Esegui"}
senza_mouse._trova, vero_trova = (lambda nome: f), senza_mouse._trova
senza_mouse._LETTI[(insieme.chat_adesso(), 5)] = ((0, 0, 9, 9), [{"t": "Edit", "n": "Apri:", "v": "", "p": False}])
ver(gesto(senza_mouse.usa, {"finestra": "Esegui", "numero": 1, "nome": "Apri:", "testo": "calc"}) == "terminale", "anche in una finestra che sta dietro")
senza_mouse._trova = vero_trova
senza_mouse._LETTI.clear()

# ================================================================ quello che si batte
ver(pc_schermo._da_scrivere("a\r\nb\tc\x1b[2J\x03d\u2028e") == "a\nb\tc[2Jd\ne", "i caratteri che sarebbero un tasto non si battono", ascii(pc_schermo._da_scrivere("a\r\nb\tc\x1b[2J\x03d\u2028e")))

# ================================================================ sul Mac
azzera()
G._scelti, veri_scelti = (lambda: ["Applicazioni"]), G._scelti   # la riga scelta nella barra a sinistra, non il file
clic(16, ("Image", "conti.command"))
ver([preme(16, t) for t in ("cmd+down", "cmd+o")] == ["programma"] * 2, "nel Finder cmd+freccia giu' apre l'ultimo file cliccato", qui["ultimo"])
preme(16, "down")
ver(preme(16, "cmd+down") == "", "dopo una freccia l'ultimo cliccato non conta piu'")
azzera()

# ================================================================ piu' file scelti insieme: si guardano tutti, non solo quello col cursore
F[30] = ("", G._FILE, "Fatture")
SCELTI = "i file scelti"
dove = lambda: str(qui["ultimo"].dove) if qui["ultimo"] else ""
for q, insieme_, apre in ((16, "cmd+a", "cmd+down"), (30, "ctrl+a", "enter")):
    chi, documento = F[q][0] or "Linux", ("DataItem", "elenco.txt")
    G._scelti = lambda: ["elenco.txt", "conti.sh"]
    azzera(); clic(q, documento)
    ver(preme(q, apre, *documento) == "programma" and dove() == "conti.sh", f"{chi}: il cursore e' su un documento, ma e' scelto anche un programma", dove())
    ver(clic(q, ("MenuItem", "Apri")) == "programma" and dove() == "conti.sh", f"{chi}: e «Apri» nel menu li apre tutti", dove())
    G._scelti = lambda: []
    azzera(); clic(q, documento); preme(q, insieme_)
    ver(preme(q, apre) == "programma" and dove().startswith(SCELTI), f"{chi}: scelti tutti, e non si legge quali: chiede", dove())
    ver(preme(q, apre, "Button", "Annulla") == preme(q, apre, "Edit", "nuovo nome") == "", f"{chi}: un pulsante e un nome che si cambia no", dove())
    preme(q, "down")
    ver(preme(q, apre, *documento) == "" and preme(q, apre) == "programma", f"{chi}: dopo una freccia e' scelto solo quello col cursore, se si legge", dove())
    G._scelti = lambda: ["elenco.txt", "foto.jpg"]
    azzera(); clic(q, documento)
    ver(preme(q, apre, *documento) == "", f"{chi}: due documenti si aprono e basta", dove())
    preme(q, insieme_)
    ver((preme(q, apre, *documento), dove()[:13]) == (("", "") if q == 16 else ("programma", SCELTI)), f"{chi}: scelti tutti: su Linux quelli scorsi via non si vedono, e si chiede", dove())
    preme(q, "shift+down")
    ver((preme(q, apre, *documento) == "programma") is (q == 30), f"{chi}: lo stesso allungando la scelta con maiusc", dove())
    G._scelti = lambda: [f"foto {i}.jpg" for i in range(12)]
    azzera()
    ver(preme(q, apre, *documento) == "programma" and dove().startswith(SCELTI), f"{chi}: dodici file in un colpo solo: chiede", dove())
# Il doppio clic su uno dei file scelti li apre tutti nel Finder; in Esplora file e in File di GNOME solo quello; altrove non si sa.
G._scelti = lambda: ["elenco.txt", "conti.sh"]
mac.SU_MAC, vero_mac = True, mac.SU_MAC
azzera()
ver(clic(16, ("DataItem", "elenco.txt"), doppio=True) == "programma" and dove() == "conti.sh", "Finder: il doppio clic su un documento apre anche il programma scelto insieme", dove())
qui.update(e=[{**E("DataItem", "altro.txt"), "file": "vero"}], sotto=16)
G._CLIC[:] = [0, 0, 0.0]
ver(gesto(G.clicca, 10, 10, {}, "left", True) == "", "Finder: su un file che non e' fra quelli scelti apre solo lui", dove())
mac.SU_MAC = vero_mac
for prima in (lambda: preme(30, "ctrl+a"), lambda: gesto(G.trascina, [(10, 10), (400, 300)], {}), lambda: preme(30, "shift+down")):
    azzera(); qui.update(e=[], sotto=30); prima()
    ver(clic(30, ("DataItem", "elenco.txt"), doppio=True) == "programma" and dove() == "conti.sh", "un gestore di Linux qualunque: scelti insieme con la tastiera o trascinando, il doppio clic li guarda tutti", dove())
vere_finestre, mac.finestre = mac.finestre, lambda *_a: [{"numero": 30, "classe": "org.gnome.Nautilus"}]
azzera(); preme(30, "ctrl+a")
ver(clic(30, ("DataItem", "elenco.txt"), doppio=True) == "" and clic(30, ("DataItem", "conti.sh"), doppio=True) == "programma", "File di GNOME: apre solo quello cliccato", dove())
mac.finestre = vere_finestre
file.update({"elenco": ["C:\\x\\elenco.txt", "C:\\x\\conti.bat"]})
azzera(); preme(3, "ctrl+a")
scelti_e_quello, G._file_da_aprire = G._file_da_aprire, lambda quale, nome, tutti: ["C:\\x\\elenco.txt"] + ["C:\\x\\conti.bat"] * bool(tutti)
ver(clic(3, ("ListItem", "elenco"), doppio=True) == "", "Esplora file: scelti tutti, il doppio clic apre solo quello cliccato", dove())
azzera(); preme(3, "ctrl+a")
ver(preme(3, "enter", "ListItem", "elenco") == "programma" and dove() == "conti.bat", "Esplora file: Invio invece li apre tutti", dove())
G._file_da_aprire = scelti_e_quello
file.pop("elenco")
# Due clic singoli nello stesso punto, uno subito dopo l'altro, per il computer sono un doppio clic.
azzera(); clic(30, ("DataItem", "conti.sh"))
qui.update(e=[E("DataItem", "conti.sh")], sotto=30)
ver(gesto(G.clicca, 12, 11, {}) == "programma" and gesto(G.clicca, 200, 11, {}) == "", "due clic di fila sullo stesso programma valgono un doppio clic", dove())
G._CLIC[2] -= 2
ver(gesto(G.clicca, 200, 11, {}) == "" and gesto(G.premi, 30, {**E("DataItem", "conti.sh"), "x": 201, "y": 11}, {}) == "programma", "dopo due secondi no; e vale anche chiamandolo per nome", dove())
# Su KDE per aprire puo' bastare un clic.
from app import linux_programmi  # noqa: E402
un_clic, linux_programmi.un_clic_apre = linux_programmi.un_clic_apre, lambda: True
azzera(); G._CLIC[:] = [0, 0, 0.0]
ver(clic(30, ("DataItem", "conti.sh")) == "programma" and clic(30, ("DataItem", "elenco.txt")) == "", "dove un clic solo apre i file, un clic su un programma vale come un doppio clic", dove())
qui.update(e=[E("DataItem", "conti.sh")], sotto=30)
ver(gesto(G.clicca, 600, 11, {}) == "programma" and gesto(G.clicca, 700, 11, {}, "right") == "", "anche nel punto visto in foto; il tasto destro no", dove())
ver(clic(30, ("Edit", "conti.sh")) == "" == clic(8, ("ListItem", "conti.sh")), "ne' il nome che si sta cambiando, ne' le altre finestre", dove())
linux_programmi.un_clic_apre = un_clic
casa = pathlib.Path(tempfile.mkdtemp(prefix="jack_kde_"))
detti = []
for scrivania, versione, scritto in (("KDE", "5", None), ("KDE", "6", None), ("KDE", "6", "[KDE]\nSingleClick=true\n"), ("KDE", "5", "[General]\nx=1\n[KDE]\nSingleClick=false\n"), ("GNOME", "5", None)):
    (casa / "kdeglobals").write_text(scritto, encoding="utf-8") if scritto else (casa / "kdeglobals").unlink(missing_ok=True)
    era = {k: os.environ.get(k) for k in ("XDG_CURRENT_DESKTOP", "KDE_SESSION_VERSION", "XDG_CONFIG_HOME")}
    os.environ.update(XDG_CURRENT_DESKTOP=scrivania, KDE_SESSION_VERSION=versione, XDG_CONFIG_HOME=str(casa))
    detti.append(linux_programmi.un_clic_apre())
    for k, v in era.items():
        os.environ.pop(k) if v is None else os.environ.update({k: v})
ver(detti == [True, False, True, False, False], "KDE 5 apre con un clic se l'utente non ha cambiato, KDE 6 solo se l'ha scelto", detti)
ver(gesto(G.premi, 8, {**E("Text", "Paga ora"), "img": True, "frase": "Paga ora"}, {}) == "VIETATO" and gesto(G.premi, 8, {**E("Text", "Città"), "img": True, "frase": "Città"}, {}) == "",
    "un pulsante che paga letto nell'immagine come una scritta non si preme lo stesso", qui["ultimo"])
azzera(); preme(11, "ctrl+a")
ver(preme(11, "enter", "ListItem", "elenco.txt") == "programma" and preme(11, "down") == "" == preme(11, "enter", "ListItem", "elenco.txt"), "dentro un archivio, scelti tutti: chiede", dove())
G._scelti = veri_scelti
azzera()
scrive(17, "ls", comando_ok=True)
ver(preme(17, "enter") == "terminale" and qui["ultimo"].riga == "ls", "nel Terminale la riga e' quella che ha scritto Jack", qui["ultimo"])
ver([D.tasti_da_comando(t, "macOS 15.2") for t in ("cmd+x", "cmd+r", "cmd+shift+r", "cmd+space")] == ["", "", "", "cerca"] and [D.tasti_da_comando(t, "Windows 11") for t in ("win+r", "win+x", "win+space", "win")] == ["comando", "comando", "", "cerca"]
    and D.tasti_da_comando("ctrl+alt+t", "Ubuntu 24.04") == "comando" and D.tasti_da_comando("win+r") == "comando", "cmd+x taglia, win+x apre il menu col terminale")

F[29] = ("CoreServicesUIAgent", "", "")
ver([clic(29, ("Button", n)) for n in ("Apri", "Open", "Annulla", "Usa “Chrome”", "Sposta nel Cestino")] == ["programma", "programma", "", "", ""] and preme(29, "enter") == "programma" and preme(29, "esc") == "",
    "«è un'app scaricata da internet, vuoi aprirla?»: sul Mac «Apri» lo decide l'utente", qui["ultimo"])

# ================================================================ un gesto rifiutato non conta come fatto
from app import ragionamento
RIFIUTI = [D.NON_PAGO.format(nome="Paga ora"), D.UN_TASTO.format(tasti="d i r"), G.SI_SCEGLIE, G.FERMO, G.PASSWORD, "INVIO NON PREMUTO: in questa pagina c'è «Paga ora»", G.Permesso("setup.exe", "programma").per_il_server()["errore"]]
ver(all(ragionamento._RE_FALLITO.search(t) and R._NON_PARTITO.search(t) for t in RIFIUTI), "un gesto rifiutato dal PC conta come non riuscito, e un messaggio come non mandato", [t[:40] for t in RIFIUTI if not (ragionamento._RE_FALLITO.search(t) and R._NON_PARTITO.search(t))])

# ================================================================ i pulsanti di tutti i giorni
for q, tipo, nome in ((8, "Button", "Busta paga"), (8, "Button", "Ordina"), (8, "MenuItem", "Ordina per"), (18, "Button", "Compra latte"), (6, "Hyperlink", "Metodi di pagamento"), (6, "ListItem", "Pagamento ricevuto da Mario"), (3, "Button", "Ordina"), (8, "Button", "Checkout"),
                      (6, "Button", "Invia"), (8, "Button", "Conferma"), (6, "Button", "Close"), (2, "ListItem", "Mario Verdolini: hai pagato la cena?")):
    ver(clic(q, (tipo, nome)) == "", f"«{nome}» in {F[q][0]} si preme", qui["ultimo"])
for nome in ("Paga ora", "Раga ora", "Pay\u200b now", "Conferma e paga", "Acquista", "Zahlen", "ชำระเงิน"):
    ver(clic(6, ("Button", nome)) == "VIETATO", f"{ascii(nome)} no")

# ================================================================ il nome con segni che non si vedono
letto = {"elementi": [{"t": "ListItem", "n": "\u202a+39 333 000 0000\u202c", "x": 1, "y": 1, "p": False}, {"t": "ListItem", "n": "Altra chat", "x": 1, "y": 9, "p": False}]}
ver(len(elementi._per_nome(letto, "+39 333 000 0000", None, False)) == 1 and len(pc_pagina.con_nome(letto["elementi"], "+39 333 000 0000", False)) == 1, "un numero copiato senza i segni invisibili si ritrova")

# ================================================================ il browser di Jack: password e riquadri che fanno da pulsante
def errore(f, *a, **k):
    try:
        f(*a, **k)
    except pc_browser.ErroreBrowser as e:
        return str(e)
    return ""
M = {"numero": 1, "sessione": "S", "vista": {"titolo": "Negozio", "url": "https://negozio.example/", "elementi": []}}
veri_b = pc_browser._col_cursore, pc_browser._all_utente
pc_browser._all_utente = lambda m: None
invio = lambda **campo: errore(pc_browser._non_manda, {"c": True, "n": "", "nomi": [], **campo}, {}, M, campo.pop("spazio", False))
ver("paga" in invio(t="riga", n="Paga ora") and "paga" in invio(t="scheda", n="Zahlungspflichtig bestellen") and invio(t="riga", n="Avanti") == "" and invio(t="campo di testo", n="Paga") == "", "Invio su un riquadro che paga")
pc_browser._STATO["cdp"], vero_cdp = type("C", (), {"pagina": lambda self, s: {"domanda": None}})(), pc_browser._STATO.get("cdp")
pc_browser._col_cursore = lambda m: ({"t": "campo di testo", "n": "Password", "p": True, "c": True, "nomi": []}, None)
ver(all("password" in errore(pc_browser._tasti, M, {"tasti": t}).lower() for t in ("s", "spazio", "ctrl+v")), "una password non si scrive neanche un tasto alla volta", errore(pc_browser._tasti, M, {"tasti": "s"}))
pc_browser._col_cursore, pc_browser._all_utente = veri_b
pc_browser._STATO["cdp"] = vero_cdp

# ================================================================ il server
chieste, schede, conferme = [], [], []


async def chiedi(utente, quale, azione, a=None, attesa=60):
    chieste.append((azione, dict(a or {})))
    return {"ok": True, "titolo": "WhatsApp", "id": 2, "testo": "fatto"}


async def consenso(utente, chat, avvisa, dettagli, sempre_in=""):
    schede.append(dettagli)
    return True


async def conferma(stato, pc_nome, modo, invio_, argomenti):
    conferme.append(invio_.get("testo"))
    return ""


async def nessun_dubbio(*a, **k):
    return ""
collegamento_pc.chiedi, collegamento_pc.chiedi_consenso, R._conferma_messaggio, R._controlla_invio = chiedi, consenso, conferma, nessun_dubbio


def stato(versione="16", sistema="Windows 11", **altro):
    return {"username": "u", "conv_id": "c", "chi": insieme.Chi("c", "Prova"), "modo": "auto", "schermo_ok": {"pc1"}, "user_message": "fallo", "luogo_pc": {},
            "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": versione, "sistema": sistema}], **altro}


def S(st, strumento, **a):
    schede.clear(); chieste.clear(); conferme.clear()
    return asyncio.run(R._esegui_schermo(st, strumento, a))


ver(all("un tasto alla volta" in S(stato(v), "pc_premi_tasti", tasti="d i r invio") and not [x for x in chieste if x[0] == "schermo_premi_tasti"] for v in ("14", "15", "16")), "piu' tasti insieme: fermati anche per i PC non ancora aggiornati", chieste)
S(stato(finestra_vista="WhatsApp"), "pc_scrivi_testo", testo="ti mando i soldi", invio=True, nome="Cerca")
ver(conferme == ["ti mando i soldi"], "chiamare «Cerca» la casella dei messaggi non salta la conferma", (conferme, chieste))
S(stato(finestra_vista="WhatsApp"), "pc_scrivi_testo", testo="Mario", invio=True, nome="Cerca", numero=3)
ver(not conferme, "in una vera casella di ricerca non serve")
S(stato(sistema="macOS 15.2"), "pc_premi_tasti", tasti="cmd+x")
sul_mac = list(schede)
S(stato(), "pc_premi_tasti", tasti="win+x")
ver(not sul_mac and len(schede) == 1, "cmd+x sul Mac non chiede niente, win+x si'", (sul_mac, schede))
st = stato("15", riga_comando="dir", terminale_aperto=True)
S(st, "pc_premi_tasti", tasti="su")
prima = st.get("riga_comando")
S(st, "pc_premi_tasti", tasti="invio")
ver(prima is None and len(schede) == 1, "con la freccia su torna un comando di prima: si richiede", (prima, schede))
manda = lambda **a: R._azione_che_manda({}, "pc_premi_tasti", a)
ver([bool(manda(tasti=t)) for t in ("invio", "ctrl+invio", "cmd+enter", "alt+s", "shift+invio", "alt+invio", "tab", "ctrl+s")] == [True] * 4 + [False] * 4, "quali tasti mandano un messaggio", [bool(manda(tasti=t)) for t in ("invio", "ctrl+invio", "cmd+enter", "alt+s", "shift+invio", "alt+invio", "tab", "ctrl+s")])
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
