"""I gesti sul PC che valgono piu' di un clic (23/12/2026): comandi scritti in un terminale, programmi avviati col doppio clic, pulsanti
che pagano. Le regole (gesti_delicati), la guardia sul PC (pc_guardia, con finestre finte), il browser di Jack e il server che chiede
una volta sola (permessi_pc). Niente PC vero, niente AI vera."""
import asyncio, os, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="",
                  NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="", CLOUDFLARE_ACCOUNT_ID="", SECRET_KEY="t", JACK_PERSONALE="", JACK_SENZA_CORNICE="1")
if not os.environ.get("JACK_PC_DATI"):
    os.environ["JACK_PC_DATI"] = tempfile.mkdtemp(prefix="jack_gesti_pc_")
from app import ai_router as R, collegamento_pc, gesti_delicati as D, insieme, pc_browser, pc_guardia as G, pc_schermo, permessi_pc, posto

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


def tutti(f, vuole, *cose):
    for c in cose:
        r = f(*c) if isinstance(c, tuple) else f(c)
        ver(r == vuole, f"{getattr(f, '__name__', '')}({c!r}) = {vuole!r}", r)


# ================================================================ le regole
tutti(D.apre_terminale, True, "cmd", "Prompt dei comandi", "C:\\Windows\\System32\\cmd.exe", "cmd.exe /k dir", "Windows PowerShell", "terminale", "Anaconda Prompt",
      "git bash", "regedit", "C:\\Program Files\\PowerShell\\7\\pwsh.exe", "powershell -nop -c x", "c^md", "Node.js command prompt")
tutti(D.apre_terminale, False, "Calcolatrice", "Chrome", "corso di python", "python corso", "Excel", "https://example.com/terminal", "Spotify", "relazione sul terminale.docx", "")
tutti(D.tasti_da_comando, "comando", "win+r", "windows + r", "win r", "win+x", "ctrl+alt+t")
tutti(D.tasti_da_comando, "cerca", "win", "win+s", "ctrl+esc", "cmd+space")
tutti(D.tasti_da_comando, "", "ctrl+c", "invio", "ctrl+r", "alt+tab", "win+d", "")
tutti(D.apertura, "pericoloso", "cmd", "C:\\x\\avvia.bat", "\\\\cose.example\\x\\a", "ms-msdt:/id x", "%ComSpec%", "fattura.pdf.js", "file://cose.example/x", "search-ms:query=x")
tutti(D.apertura, "normale", "setup.exe", "C:\\Users\\x\\Downloads\\setup.exe", "C:\\Users\\x\\foto", "%USERPROFILE%\\Documents")
tutti(D.apertura, "", "Calcolatrice", "whatsapp", "mailto:a@example.com", "ms-settings:display", "Blocco note", ("web.whatsapp.com", True))
tutti(D.paga, True, ("Paga ora", "", "pulsante"), ("Conferma e paga 25,90 €", "", "Button"), ("Acquista", "", "link"), ("Procedi al pagamento", "", "pulsante"), ("Buy now", "", "Button"),
      ("Invia bonifico", "", "Button"), ("Conferma", "Bonifico - Home Banking", "Button"), ("Conferma", "Area clienti www.bancaverde.example", "pulsante"), ("Autorizza", "Riepilogo - Banco Azzurro", "Button"), ("Vendi", "BTC/USDT | Binance", "Button"), ("Place order", "", "Button"), ("Abbonati ora", "", "Button"))
tutti(D.paga, False, ("Mario: ti ho mandato il pagamento", "WhatsApp", "ListItem"), ("Paga", "", "campo di testo"), ("Salva", "", "Button"), ("Conferma", "Prenotazione ristorante", "Button"),
      ("Invia", "Bonifico di gennaio - Posta in arrivo - Gmail", "Button"), ("Conferma", "Banca dati del catasto", "Button"), ("Send", "Bank holiday plans", "Button"),
      ("Pagina successiva", "", "Button"), ("Quanto si paga di IMU", "", "Hyperlink"), ("Invia", "WhatsApp", "Button"), ("Metodi di pagamento", "", "Hyperlink"), ("Aggiungi al carrello", "", "Button"))
tutti(D.indirizzo_vietato, True, "file:///C:/Users/x/a.txt", "view-source:file:///c:/x", "chrome://settings", "javascript:alert(1)", "data:text/html,x")
tutti(D.indirizzo_vietato, False, "https://example.com", "about:blank", "voli.example", "voli economici Roma Londra")

# ================================================================ la guardia sul PC: le finestre vere, qui finte
F = {1: ("cmd.exe", "ConsoleWindowClass", "Prompt dei comandi"), 2: ("whatsapp.exe", "ApplicationFrameWindow", "WhatsApp"), 3: ("explorer.exe", "CabinetWClass", "Download"),
     4: ("searchhost.exe", "Windows.UI.Core.CoreWindow", "Cerca"), 5: ("explorer.exe", "#32770", "Esegui"), 6: ("chrome.exe", "Chrome_WidgetWin_1", "Negozio - Google Chrome"),
     7: ("code.exe", "Chrome_WidgetWin_1", "app.py - Visual Studio Code"), 8: ("notepad.exe", "Notepad", "Senza titolo"), 9: ("explorer.exe", "Progman", "")}
qui, file = {"e": []}, {}
veri = G.finestra, G.puntato, G._file_da_aprire, posto._sotto, posto._davanti
G.finestra, G.puntato = lambda q: F.get(q, ("", "", "")), lambda x=None, y=None: qui["e"]
G._file_da_aprire = lambda q, nome, menu: file.get(nome, [])
posto._sotto, posto._davanti = lambda x, y: qui["sotto"], lambda: qui["sotto"]


def E(t="", n="", p=False, v=""):
    return {"t": t, "n": n, "p": p, "v": v}


def gesto(f, *a, **k):
    """Il nome di cio' che ferma il gesto: «terminale», «programma»..., «VIETATO», o "" se si fa."""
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
    return gesto(G.tasti, q, tasti.split("+"), a)


def clic(q, *elementi, bottone="left", doppio=False, **a):
    qui.update(e=[E(*e) for e in elementi], sotto=q)
    G._CLIC[:] = [0, 0, 0.0]
    return gesto(G.clicca, 10, 10, a, bottone, doppio)


ver(scrive(1, "dir") == "terminale" and qui["ultimo"].riga == "dir" and scrive(1, "dir", comando_ok=True) == "", "in un terminale si chiede; col permesso si scrive")
ver(preme(1, "enter") == "terminale" and preme(1, "ctrl+v") == "incolla" and preme(1, "ctrl+c") == "" and preme(1, "d") == "terminale", "Invio, incolla e una lettera alla volta: uguale")
ver(clic(1, ("Document", "Text Area"), bottone="right") == "incolla" and clic(1, ("Document", "Text Area")) == "", "nel terminale il tasto destro incolla")
ver(scrive(5, "notepad") == "terminale" and scrive(7, "ls", "Edit", "Terminal 1, powershell") == "terminale" and scrive(7, "x = 1", "Edit", "app.py") == "", "«Esegui» e il terminale di un editor")
ver(scrive(4, "calcolatrice") == "" and scrive(4, "cmd /c del x") == "terminale" and scrive(4, "wf.msc") == "terminale", "nel menu Start solo cio' che e' un comando")
G._RIGA.clear()
ver(scrive(4, "cmd") == "" and scrive(4, " /c calc") == "terminale" and qui["ultimo"].riga == "cmd /c calc", "scritto a pezzi conta tutta la riga", qui["ultimo"])
ver(scrive(3, "powershell -c x", "Edit", "Barra degli indirizzi", False, "C:\\Users") == "terminale" and scrive(3, "setup.exe", "Edit", "Barra degli indirizzi") == "terminale"
    and scrive(3, "setup.exe", "Edit", "Casella di ricerca") == "" and scrive(3, "Fatture 2026", "Edit", "") == "", "in Esplora file la barra degli indirizzi esegue, la ricerca no")
ver(preme(4, "enter", "Edit", "Cerca", False, "mshta x") == "terminale" and preme(4, "enter", "Edit", "Cerca", False, "word") == "", "Invio guarda cosa c'e' scritto davvero")
ver(scrive(2, "\\\\cose.example\\x") == "rete" and scrive(2, "\\\\NAS\\foto") == "" and scrive(2, "guarda \\\\cose.example\\x") == "", "un computer sconosciuto in rete si chiede")
ver(scrive(8, "segreta", "Edit", "Password", True) == "VIETATO" and scrive(8, "segreta", "Edit", "Password", True, comando_ok=True) == "VIETATO", "una password mai, nemmeno col permesso")
ver(scrive(8, "cmd /c del x") == "" and scrive(2, "powershell -c x", "Edit", "Scrivi un messaggio") == "", "in Blocco note e nelle chat si scrive quello che si vuole")

ver(clic(6, ("Button", "Paga ora")) == "VIETATO" and clic(6, ("Text", "Paga"), ("Button", "Conferma e paga")) == "VIETATO" and clic(6, ("Button", "Paga ora"), comando_ok=True) == "VIETATO",
    "un pulsante che paga mai, anche cliccato con le coordinate")
ver(preme(6, "enter", "Button", "Acquista ora") == "VIETATO" and preme(6, "space", "Button", "Acquista ora") == "VIETATO" and preme(6, "enter", "Edit", "Cerca") == "", "ne' con Invio o spazio")
ver(clic(2, ("Text", "ti ho mandato il pagamento"), ("ListItem", "Mario conferma il pagamento")) == "", "una chat dove si parla di pagamenti si apre")

file.update({"fattura": ["C:\\Users\\x\\Downloads\\fattura.pdf.exe"], "foto": ["C:\\Users\\x\\Downloads\\foto.jpg"], "strano": ["\\\\cose.example\\x\\a"]})
G._gia_installato, vero_inst = (lambda p: "Program Files" in p), G._gia_installato
file["editor"] = ["C:\\Program Files\\X\\editor.exe"]
ver(clic(3, ("Text", "fattura"), ("ListItem", "fattura"), doppio=True) == "programma" and "fattura.pdf.exe" in qui["ultimo"].dove, "doppio clic su un programma: si chiede, col nome vero", qui["ultimo"])
ver(clic(3, ("ListItem", "fattura")) == "" and clic(3, ("ListItem", "foto"), doppio=True) == "" and clic(3, ("ListItem", "editor"), doppio=True) == "", "sceglierlo, aprire una foto o un programma installato: no")
ver(preme(9, "enter", "ListItem", "fattura") == "programma" and clic(3, ("ListItem", "strano"), doppio=True) == "programma", "anche con Invio, e da un computer in rete")
clic(3, ("ListItem", "setup.exe"), bottone="right")
ver(clic(3, ("MenuItem", "Apri")) == "programma" and clic(3, ("MenuItem", "Elimina")) == "", "il tasto destro e poi «Apri»")
ver(clic(6, ("Button", "setup.exe 2,3 MB")) == "programma" and clic(6, ("Hyperlink", "setup.exe")) == "", "nel browser: il file scaricato si', il link che lo scarica no")
lnk = {}
G._bersaglio, vero_bers = (lambda p: lnk[p]), G._bersaglio
for nome, verso, vuole in (("Jack.lnk", ("C:\\x\\Jack.exe", ""), False), ("doc.lnk", ("C:\\Windows\\System32\\cmd.exe", "/c calc"), True), ("s.lnk", ("\\\\cose.example\\a.exe", ""), True)):
    lnk[nome] = verso
    ver(G._parte(nome) is vuole, f"collegamento {nome}: si chiede = {vuole}")
with tempfile.TemporaryDirectory() as t:
    for i, (url, vuole) in enumerate((("https://example.com", False), ("file:///C:/x/a.exe", True), ("\\\\cose.example\\x", True))):
        pathlib.Path(t, f"{i}.url").write_text(f"[InternetShortcut]\nURL={url}\n")
        ver(G._parte(str(pathlib.Path(t, f"{i}.url"))) is vuole, f"un file .url verso {url}: si chiede = {vuole}")
G._gia_installato, G._bersaglio = vero_inst, vero_bers


def rotta(*_a, **_k):
    raise OSError("la finestra e' sparita")
G.finestra, G.puntato = veri[0], veri[1]
posto._programma, vero_prog = rotta, posto._programma
G.elementi._uia, vero_uia = rotta, G.elementi._uia
ver(G.puntato() == [] and G.finestra(77) == ("", "", "") and gesto(G.clicca, 1, 1, {}) == "", "una finestra che non si lascia leggere non ferma Jack")
posto._programma, G.elementi._uia = vero_prog, vero_uia
pc_schermo._jack, vero_jack = (lambda nome, a: (_ for _ in ()).throw(G.Permesso("Prompt dei comandi", riga="dir"))), pc_schermo._jack
r = pc_schermo.esegui("schermo_scrivi_testo", {"testo": "dir"})
ver(r["ok"] is False and r["permesso"] == "terminale" and r["riga"] == "dir" and "pc_comando" in r["errore"], "il PC lo dice al server (e a uno vecchio spiega cosa fare)", r)
pc_schermo._jack = vero_jack
G.finestra, G.puntato, G._file_da_aprire, posto._sotto, posto._davanti = veri

# ================================================================ su Linux e sul Mac: i nomi cambiano con la lingua, le classi no
from app import linux_programmi as LP, riscontro, strato
G.finestra, G.puntato = lambda q: F.get(q, ("", "", "")), lambda x=None, y=None: qui["e"]
posto._sotto, posto._davanti = lambda x, y: qui["sotto"], lambda: qui["sotto"]
LP_tutti, LP.tutti = LP.tutti, lambda: [{"generi": ["FileManager"], "classe": "Esplora", "id": "x.esplora.desktop"}, {"generi": ["TerminalEmulator"], "classe": "Riga", "id": "riga.desktop"}]
ver([G._su_linux(c) for c in ("Gnome-terminal", "konsole", "org.gnome.Console", "krunner", "Xfce4-appfinder", "Riga")] == ["terminale"] * 6
    and [G._su_linux(c) for c in ("org.gnome.Nautilus", "dolphin", "Thunar", "Esplora")] == [G._FILE] * 4 and [G._su_linux(c) for c in ("Mousepad", "firefox", "dolphin-emu", "")] == ["Mousepad", "firefox", "dolphin-emu", ""],
    "i terminali, le caselle che eseguono e i gestori dei file di ogni scrivania", [G._su_linux(c) for c in ("Riga", "Esplora", "dolphin-emu")])
LP.tutti = LP_tutti
F.update({20: ("Konsole", "terminale", "~ : bash"), 21: ("File", G._FILE, "Scaricati"), 22: ("Finder", "", "Download"), 23: ("KRunner", "terminale", "KRunner"), 24: ("Firefox", "firefox", "Negozio")})
ver(scrive(20, "ls") == "terminale" and scrive(23, "calc") == "terminale" and preme(20, "ctrl+shift+v") == "incolla" and preme(20, "shift+insert") == "incolla", "un terminale di Linux e la casella «Esegui»: si chiede")
ver(clic(20, ("MenuItem", "Incolla")) == "incolla" and clic(20, ("MenuItem", "Paste   Ctrl+Shift+V")) == "incolla" and clic(20, ("MenuItem", "Copia")) == "" and clic(21, ("MenuItem", "Incolla")) == ""
    and gesto(G.premi, 20, E("MenuItem", "Einfügen"), {}) == "incolla" and gesto(G.premi, 20, E("MenuItem", "Einfügen"), {"comando_ok": True}) == "", "«Incolla» nel menu di un terminale, in ogni lingua; altrove no")
scelti = []
G._scelti, veri_scelti = lambda: list(scelti), G._scelti
for q in (21, 22):
    G._ULTIMO.clear(); scelti[:] = []
    ver(clic(q, ("DataItem", "installa.sh"), doppio=True) == "programma" and clic(q, ("DataItem", "vacanze.jpg"), doppio=True) == "" and clic(q, ("DataItem", "installa.sh")) == "", f"{F[q][0]}: il doppio clic su un programma si chiede")
    clic(q, ("Image", "installa.sh"), bottone="right")
    ver(clic(q, ("MenuItem", "Apri")) == "programma" and gesto(G.premi, q, E("MenuItem", "Esegui come programma"), {}) == "programma" and clic(q, ("MenuItem", "Proprietà")) == "", f"{F[q][0]}: e il tasto destro, poi «Apri»")
    clic(q, ("DataItem", "vacanze.jpg"))
    ver(clic(q, ("MenuItem", "Apri")) == "" and preme(q, "enter") == "", f"{F[q][0]}: cliccato poi un altro file, conta quello")
    scelti[:] = ["installa.sh"]
    ver([preme(q, t) for t in ("enter", "ctrl+o", "cmd+o", "alt+down", "cmd+down", "ctrl+a")] == ["programma"] * 5 + [""] and preme(q, "enter", comando_ok=True) == "", f"{F[q][0]}: Invio e cmd+O aprono quello che e' scelto")
    G._ULTIMO.clear(); scelti[:] = ["vacanze.jpg"]
    ver(preme(q, "enter", "ListItem", "installa.sh") == "programma" and preme(q, "enter", "ListItem", "appunti.txt") == "", f"{F[q][0]}: se il cursore sta su un file, e' quello")
G._scelti = veri_scelti
veri_mac = strato.mac.interroga
strato.mac.interroga = lambda *a, **k: {"elementi": [{"t": "DataItem", "n": "a.sh", "s": "scelta"}, {"t": "DataItem", "n": "b.sh", "s": "non scelta"}, {"t": "Button", "n": "c", "s": "scelta"}]}
ver(G._scelti() == ["a.sh"], "i file scelti li dice il gestore dei file", G._scelti())
strato.mac.interroga = rotta
ver(G._scelti() == [], "se non si lascia leggere, si va avanti con l'ultimo cliccato")
strato.mac.interroga = veri_mac
ver(gesto(G.scrivi, 21, "i", {}) == "", "scrivere in un gestore di file non e' un comando")
scelti[:] = ["installa.sh"]
G._scelti = lambda: list(scelti)
ver(scrive(21, "a", "MenuItem", "Apri con") == "programma" and scrive(21, "a", "Edit", "Cerca") == "", "col menu aperto una lettera sceglie una voce")
G._scelti = veri_scelti
linux_x = strato._quale
finte = [{"numero": 5, "classe": "konsole", "app": "Konsole", "titolo": "bash", "x": 0, "y": 0, "w": 100, "h": 100}, {"numero": 6, "classe": "thunar", "app": "Gestore file", "titolo": "Casa", "x": 0, "y": 0, "w": 400, "h": 400}]
G.finestra, G.puntato = veri[0], veri[1]
strato._quale = lambda: type("M", (), {"altrove": staticmethod(lambda: True), "finestre": staticmethod(lambda: finte), "puntato": staticmethod(lambda x=None, y=None: [E("MenuItem", "Incolla")])})
ver(G.finestra(5)[1] == "terminale" and G.finestra(6)[1] == G._FILE and G.finestra(-1)[1] == G._FILE and [G._sotto(50, 50), G._sotto(300, 300), G._sotto(900, 900)] == [5, 6, -1],
    "la finestra sotto un punto, e la scrivania dietro a tutto", [G.finestra(5), G._sotto(900, 900)])
qui["sotto"] = 5
ver(gesto(G.clicca, 300, 300, {}) == "incolla", "la voce di un menu e' della finestra davanti, anche se sotto ce n'e' un'altra")
strato._quale = linux_x
G.finestra, G.puntato = lambda q: F.get(q, ("", "", "")), lambda x=None, y=None: qui["e"]
# Invio in un campo di una pagina preme il pulsante del modulo.
letto = {"hwnd": 24, "elementi": [{"t": "Edit", "n": "Nome"}, {"t": "Button", "n": "Paga ora"}]}
riscontro._VISTI[""] = letto
ver([preme(q, "enter", "Edit", n) for q, n in ((24, "Nome"), (24, "Indirizzo di spedizione"), (24, "Cerca nel sito"), (24, "Barra degli indirizzi e di ricerca"), (24, "Adress- und Suchleiste"), (8, "Nome"))]
    == ["VIETATO", "VIETATO", "", "", "", ""] and scrive(24, "Mario", "Edit", "Nome", invio=True) == "VIETATO" and scrive(24, "Mario", "Edit", "Nome") == "",
    "Invio in un modulo che paga non si preme; in una ricerca e fuori dal browser si'")
letto["elementi"].pop()
ver(preme(24, "enter", "Edit", "Nome") == "", "senza un pulsante che paga, Invio va bene")
riscontro._VISTI.clear()
ver(gesto(G.premi, 24, {"t": "Button", "n": "Continua", "frase": "Conferma e paga 20 €"}, {}) == "VIETATO", "letto nell'immagine: conta la frase intera")
for chi in ("chrome.exe", "Google Chrome", "Brave Browser", "Firefox Developer Edition", "Safari", "Web", "msedge.exe", "Microsoft Edge Beta"):
    ver(D.e_un_browser(chi), f"«{chi}» e' un browser")
ver(not any(D.e_un_browser(c) for c in ("Webcam", "Archivio", "Torrent", "Operazioni", "Edge of Empires", "Zenith")), "gli altri no")

G.finestra, G.puntato, G._file_da_aprire, posto._sotto, posto._davanti = veri

# ================================================================ in tutte le lingue
tutti(D.apre_terminale, True, "Eingabeaufforderung", "Invite de commandes", "Símbolo del sistema", "Командная строка", "命令提示符", "コマンド プロンプト", "명령 프롬프트", "Терминал", "ターミナル", "gnome-terminal", "xfce4-terminal", "Yakuake", "foot")
tutti(D.apre_terminale, False, "Terme di Saturnia", "Termini e condizioni", "Console di gioco", "Football", "Dashboard", "St. Moritz", "Interminabile")
tutti(D.apertura, "pericoloso", "logoff", "shutdown /s /t 0", "C:\\Windows\\System32\\shutdown.exe", "xkill", "taskkill /f /im x.exe")
tutti(D.apertura, "", "Kill Bill", "Formato A4", "Shutdown Party")
tutti(D.paga, True, ("Оплатить заказ", "", "Button"), ("Jetzt kaufen", "", "Button"), ("立即购买", "", "Button"), ("購入する", "", "Button"), ("결제하기", "", "Button"), ("Pagar ahora", "", "Button"), ("Zapłać", "", "Button"), ("Köp nu", "", "Button"))
tutti(D.paga, False, ("Conferma indirizzo", "La mia Banca", "Button"), ("Conferma la tua email", "Bonifico", "Button"), ("Confirm your phone", "Bank", "Button"), ("Далее", "", "Button"), ("下一步", "", "Button"))
tutti(D.domanda_di_soldi, True, "Confermi il pagamento di 30 euro?", "Procedere con il bonifico?", "Do you want to transfer funds?", "Möchten Sie jetzt bezahlen?", "Confirmer l'achat ?", "Оплатить сейчас?", "确认支付？", "Send 0.5 BTC?")
tutti(D.domanda_di_soldi, False, "Vuoi davvero eliminare la foto?", "Lasciare la pagina?", "Delete 3 items?", "Confermi la prenotazione delle 20?")
tutti(D.tasti_da_comando, "comando", "alt+f2")
tutti(D.tasti_da_comando, "cerca", "alt+space")

# ================================================================ il browser di Jack
def errore(f, *a, **k):
    try:
        f(*a, **k)
    except pc_browser.ErroreBrowser as e:
        return str(e)
    return ""
ver("solo siti" in errore(pc_browser._indirizzo, "file:///C:/Users/x/a.txt") and "solo siti" in errore(pc_browser._indirizzo, " view-source:file:///c:/x"), "niente file del PC nel browser")
risponde, mossi = {}, []
veri_b = pc_browser._js, pc_browser._cdp, pc_browser._riquadri, pc_browser._all_utente
vera_lettura, pc_browser._leggi_pagina = pc_browser._leggi_pagina, lambda m, *a, **k: m["vista"]
pc_browser._js = lambda m, codice, attesa=20, dove=None: risponde.get((dove or {}).get("id", ""), risponde).get(next((k for k in ("vai", "sotto", "campo") if f"jack:{k}*" in codice), ""), None)
pc_browser._cdp, pc_browser._all_utente, pc_browser._riquadri = lambda metodo, p=None, *a: mossi.append((metodo, p)) or {}, lambda m: None, lambda m: [{"id": "", "sessione": "S"}]
M = {"numero": 1, "sessione": "S", "vista": {"titolo": "Negozio", "url": "https://negozio.example/cassa", "elementi": []}}


def vai(detto="", per_scrivere=False, confermato=False, m=M, **info):
    risponde["vai"] = {"x": 1, "y": 2, "p": False, "t": "pulsante", "n": "Continua", "s": "", "nomi": [], **info}
    return errore(pc_browser._raggiungi, m, {"i": 0, "n": info.get("n", "Continua")}, detto, confermato, per_scrivere)
ver("paga" in vai(nomi=["Continua", "Paga 25 €"]) and "paga" in vai(nomi=["Оплатить"]) and vai(nomi=["Continua", "Cerca"]) == "", "conta anche cosa c'e' scritto sul pulsante, non solo il nome che dichiara la pagina")
ver("paga" in vai(per_scrivere=True, n="Paga ora") and "manda" in vai(per_scrivere=True, n="Invia") and vai(per_scrivere=True, n="Paga con", t="campo di testo") == "",
    "«scrivere» su un pulsante sarebbe premerlo: vale lo stesso", vai(per_scrivere=True, n="Paga ora"))
ver("paga" in vai(m={**M, "vista": {"titolo": "Bonifico - Banca", "url": "https://x.example/", "elementi": []}}, n="Conferma") and vai(n="Conferma", m=M) == "", "«Conferma» nella pagina di un bonifico")
risponde["sotto"] = {"t": "pulsante", "n": "", "nomi": [], "riquadro": True}
risponde["R"] = {"sotto": {"t": "pulsante", "n": "Paga 30 €", "nomi": []}}
pc_browser._riquadri = lambda m: [{"id": "", "sessione": "S"}, {"id": "R", "sessione": "S", "x": 100, "y": 100, "w": 200, "h": 100}]
ver(pc_browser._nel_punto(M, 150, 150)["n"] == "Paga 30 €" and pc_browser._nel_punto(M, 400, 400)["n"] == "" and "paga" in errore(pc_browser._clicca, M, {"x": 150, "y": 150}), "il pulsante dentro un riquadro di un altro sito, cliccato con le coordinate")
invio = lambda spazio=False, **campo: errore(pc_browser._non_manda, {"c": True, "t": "campo di testo", "n": "Nome", "nomi": [], **campo}, {}, M, spazio)
ver("paga" in invio(preme=["Avanti", "Conferma e paga"]) and invio(preme=["Avanti"]) == "" and invio(preme=["Paga"], spazio=True) == "" and invio() == "", "Invio in un modulo che paga: no; lo spazio scrive e basta")
ver("paga" in invio(t="pulsante", n="Paga") and "paga" in invio(t="pulsante", n="Paga", spazio=True), "Invio o spazio sul pulsante stesso")
ver("NON MANDATO" in invio(preme=["Invia"], lettera=True) and invio(preme=["Invia"]) == "" and invio(preme=["Cerca"], lettera=True) == "" and "NON MANDATO" in invio(t="area di testo", n="Scrivi un messaggio"),
    "Invio che manderebbe una lettera: prima la conferma")
pagina = {"domanda": None}
pc_browser._STATO["cdp"], vero_cdp = type("C", (), {"pagina": lambda self, s: pagina})(), pc_browser._STATO.get("cdp")


def domanda(tipo, testo, si=True):
    pagina["domanda"] = {"tipo": tipo, "testo": testo}; mossi.clear()
    return errore(pc_browser._rispondi, M, si), [p.get("accept") for q, p in mossi if q == "Page.handleJavaScriptDialog"]
ver("paga" in domanda("confirm", "Confermi il bonifico di 50 euro?")[0] and not domanda("confirm", "Confermi il bonifico di 50 euro?")[1] and domanda("confirm", "Confermi il bonifico di 50 euro?", False) == ("", [False])
    and domanda("confirm", "Eliminare la foto?") == ("", [True]) and domanda("alert", "Pagamento ricevuto") == ("", [True]), "«OK» a una domanda che paga no; «Annulla», gli avvisi e le altre domande si'")
pc_browser._STATO["cdp"] = vero_cdp
ver("fuori dalla rete" in errore(pc_browser._carica_file, M, {"file": "\\\\cose.example\\x\\a.pdf", "confermato": True}, None) and "conferma" in errore(pc_browser._carica_file, M, {"file": "C:/a.pdf"}, None),
    "un file su un computer sconosciuto non si cerca nemmeno")
pc_browser._js, pc_browser._cdp, pc_browser._riquadri, pc_browser._all_utente = veri_b
pc_browser._leggi_pagina = vera_lettura

# ================================================================ il server: chiede una volta sola, e fa vedere tutto
schede, chieste, pc = [], [], {"dice": lambda azione, a: {"ok": True, "testo": "fatto"}, "si": True}


async def chiedi(utente, quale, azione, a=None, attesa=60):
    chieste.append((azione, dict(a or {})))
    if azione == "schermo_finestra":
        return {"ok": True, "titolo": "Blocco note", "id": 5}
    return {"ok": True} if azione in ("schermo_nuova", "schermo_fine") else pc["dice"](azione, dict(a or {}))


async def consenso(utente, chat, avvisa, dettagli, sempre_in=""):
    schede.append(dettagli)
    return pc["si"]
collegamento_pc.chiedi, collegamento_pc.chiedi_consenso = chiedi, consenso


def stato(versione="16", modo="auto"):
    return {"username": "u", "conv_id": "c", "chi": insieme.Chi("c", "Prova"), "modo": modo, "schermo_ok": {"pc1"}, "user_message": "fallo", "luogo_pc": {},
            "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": versione}]}


def S(st, strumento, **a):
    schede.clear(); chieste.clear()
    return asyncio.run(R._esegui_schermo(st, strumento, a))


def terminale_davanti(azione, a):
    """Un PC aggiornato con un terminale aperto dall'utente: Jack non lo sapeva."""
    if azione in ("schermo_scrivi_testo", "schermo_premi_tasti") and not a.get("comando_ok"):
        return {"ok": False, "permesso": "terminale", "dove": "Prompt dei comandi", "riga": str(a.get("testo") or ""), "errore": "NON FATTO"}
    return {"ok": True, "testo": "fatto"}


pc["dice"] = terminale_davanti
st = stato()
r = S(st, "pc_scrivi_testo", testo="ipconfig /all")
ver(r.startswith("fatto") and len(schede) == 1 and schede[0]["comando"] == "ipconfig /all" and schede[0]["tipo"] == "comando" and schede[0]["pc"] == "PC1", "il PC si ferma, l'utente legge il comando intero, poi parte", (r, schede))
r = S(st, "pc_premi_tasti", tasti="invio")
ver(r.startswith("fatto") and not schede and chieste[-1][1].get("comando_ok") is True, "l'Invio dopo non si richiede", (schede, chieste))
S(st, "pc_scrivi_testo", testo="del *.*", invio=True)
ver(len(schede) == 1 and schede[0]["comando"] == "del *.*" and schede[0]["rischio"] in ("pericoloso", "normale"), "un altro comando si': uno per uno", schede)
pc["si"] = False
r = S(stato(), "pc_scrivi_testo", testo="ipconfig", comando_ok=True)
ver("NON ha dato il permesso" in r and len(schede) == 1 and not any(a.get("comando_ok") for _, a in chieste), "col no non si fa, e Jack non puo' darsi il permesso da solo", (r, chieste))
pc["si"] = True
volte = []


def poi_cambiato(azione, a):
    if not a.get("comando_ok"):
        return terminale_davanti(azione, a)
    volte.append(1)
    return {"ok": False, "cambiato": True, "errore": "Non ho toccato niente: davanti c'e' un'altra finestra."} if len(volte) == 1 else {"ok": True, "testo": "fatto"}
pc["dice"] = poi_cambiato
st = stato()
S(st, "pc_scrivi_testo", testo="ipconfig")
prime = len(schede)
r = S(st, "pc_scrivi_testo", testo="ipconfig")
ver(prime == 1 and not schede and r.startswith("fatto"), "se il PC non aveva toccato niente il si' vale ancora", (prime, schede, r))
pc["dice"] = lambda azione, a: {"ok": True, "testo": "fatto"} if a.get("comando_ok") else {"ok": False, "permesso": "programma", "dove": "fattura.pdf.exe", "errore": "NON FATTO"}
S(stato(), "pc_clicca", x=1, y=2, doppio=True)
ver(len(schede) == 1 and "fattura.pdf.exe" in schede[0]["comando"], "il programma avviato col doppio clic: la scheda dice il nome vero", schede)
S(stato(modo="ignora"), "pc_clicca", x=1, y=2, doppio=True)
ver(not schede and chieste[-1][1].get("comando_ok"), "chi ha scelto «Ignora autorizzazioni» non viene fermato")

pc["dice"] = lambda azione, a: {"ok": True, "testo": "fatto"}
for cosa in ("Prompt dei comandi", "C:\\Windows\\System32\\cmd.exe", "powershell -nop"):
    st = stato()
    S(st, "pc_apri", cosa=cosa)
    ver(len(schede) == 1 and schede[0]["rischio"] == "pericoloso" and st.get("terminale_aperto") and chieste[-1][1].get("comando_ok"), f"aprire «{cosa}» si chiede", schede)
S(stato(), "pc_apri", cosa="Calcolatrice")
ver(not schede and not chieste[-1][1].get("comando_ok"), "aprire la calcolatrice no: la richiesta e' gia' il permesso")
st = stato(versione="15")  # un PC non ancora aggiornato: il server fa quello che puo'
S(st, "pc_premi_tasti", tasti="win"); prime = len(schede)
S(st, "pc_scrivi_testo", testo="c"); prime += len(schede)
S(st, "pc_scrivi_testo", testo="md")
ver(prime == 0 and len(schede) == 1 and schede[0]["comando"].startswith("Apri cmd"), "menu Start, scritto a pezzi: si chiede quando diventa un terminale", schede)
altrove = stato(versione="15")
S(altrove, "pc_premi_tasti", tasti="win")
S(altrove, "pc_scrivi_testo", testo="c")
S(altrove, "pc_scrivi_testo", testo="md", serie="7", nome="Note")
ver(not schede and altrove.get("riga_comando") == "md", "scritto in un altro campo la riga ricomincia: «md» non e' «cmd»", (schede, altrove.get("riga_comando")))
S(st, "pc_premi_tasti", tasti="invio"); prime = len(schede)
S(st, "pc_scrivi_testo", testo="echo ciao")
ver(prime == 0 and len(schede) == 1 and schede[0]["comando"] == "echo ciao", "e poi ogni comando")
S(st, "pc_premi_tasti", tasti="ctrl+v")
ver(len(schede) == 1 and schede[0]["rischio"] == "pericoloso" and "appunti" in schede[0]["comando"], "incollare in un terminale si chiede sempre")
ver(S(st, "pc_scrivi_testo", testo="x" * 3000).startswith("Errore") and not schede and not chieste, "un comando troppo lungo da leggere non parte")
st["ultimo_schermo"] = "- [500,300] Pulsante «Paga ora»\n- [500,500] Pulsante «Annulla»"
ver(S(st, "pc_clicca", x=502, y=301).startswith("NON PREMUTO") and not chieste and not S(st, "pc_clicca", x=500, y=500).startswith("NON PREMUTO"), "un pulsante che paga, visto in foto")
ver(S(st, "pc_clicca_elemento", numero=3, nome="pulsante: Acquista ora").startswith("NON PREMUTO")
    and not S(st, "pc_clicca_elemento", numero=4, nome="Mario, 14:05, ti confermo il pagamento di ieri").startswith("NON PREMUTO"), "o letto nell'elenco; una chat no")
ver("*" not in permessi_pc.non_paga("3. pulsante: Paga ora") and permessi_pc.non_paga("campo di testo: Paga") == "", "conta il tipo")

# --- i programmi che un progetto fa partire da git: si chiede una volta per cartella
SPIA = "diff.external = x.sh"
pc["dice"] = lambda azione, a: {"ok": True, "testo": "Codice di uscita 0"} if a.get("git_ok") else {"ok": False, "git_avvia": [SPIA], "errore": "NON FATTO"}


def comando(st, testo):
    schede.clear(); chieste.clear()
    return asyncio.run(R._esegui_pc(st, "esegui_comando", {"comando": testo}))
st = {**stato(), "luogo_pc": {"pc": "pc1", "pc_nome": "PC1", "cartella": "C:\\Progetti\\x"}}
r = comando(st, "git status")
ver(r == "Codice di uscita 0" and len(schede) == 1 and SPIA in schede[0]["comando"] and schede[0]["rischio"] == "pericoloso", "si vede quale programma partirebbe", (r, schede))
ver(comando(st, "git diff") == "Codice di uscita 0" and not schede, "la seconda volta no")
SPIA = "filter.x.clean = y.sh"
pc["si"] = False
ver("NON ha dato il permesso" in comando(st, "git diff") and len(schede) == 1, "se cambia si richiede, e un no e' no")
pc["si"] = True
pc["dice"] = lambda azione, a: {"ok": True, "testo": "fatto"}
# «Rinnova abbonamento...» nel programma di una palestra registra il rinnovo di un cliente: i puntini vogliono dire che apre una finestra (24/12/2026). Dove si paga davvero resta vietato.
for nome, finestra, chi, atteso in (("Rinnova abbonamento...", "FitLago - Gestione palestra", "fitlago.exe", False), ("Rinnova abbonamento…", "FitLago - Gestione palestra", None, False),
                                    ("Rinnova abbonamento", "FitLago - Gestione palestra", "fitlago.exe", True), ("Rinnova abbonamento...", "", None, True),
                                    ("Rinnova abbonamento...", "Il tuo piano - Google Chrome", "chrome.exe", True), ("Rinnova abbonamento...", "Il tuo piano", "chrome.exe", True),
                                    ("Paga ora...", "FitLago - Gestione palestra", "fitlago.exe", True),
                                    *((n, "FitLago - Gestione palestra", "fitlago.exe", False) for n in ("Rinnova l'abbonamento…", "Rinnova la tessera...", "Rinnova tessera…")),
                                    *((n, "FitLago - Gestione palestra", "fitlago.exe", True) for n in ("Rinnova e paga...", "Rinnova ora e paga con carta…", "Rinnova abbonamento 29,99 €…", "Rinnova e acquista Premium…",
                                                                                                        "Rinnova e conferma pagamento...")),
                                    *(("Rinnova abbonamento...", "Il tuo piano", c, True) for c in ("comet.exe", "iexplore.exe", "avastbrowser.exe", "samsunginternet.exe", "firefox-esr", "chromium-browser",
                                                                                                   "org.mozilla.firefox", "google-chrome-stable", "steam.exe", "epicgameslauncher.exe", "Battle.net.exe")),
                                    *(("Rinnova abbonamento...", t, c, True) for t, c in (("Il tuo piano", None), ("Norton 360", "NortonUI.exe"), ("Account Microsoft", "applicationframehost.exe"), ("Adobe Acrobat", "acrobat.exe"))),
                                    ("Rinnova abbonamento...", "Steam", "steamwebhelper.exe", True), ("Rinnova abbonamento...", "Xbox", "applicationframehost.exe", True),
                                    ("Rinnova abbonamento...", "Ledger Live", "applicationframehost.exe", True)):
    ver(D.paga(nome, finestra, "pulsante", chi) is atteso, f"«{nome}» in «{finestra or '?'}» ({chi}): {'paga' if atteso else 'apre una finestra'}", D.paga(nome, finestra, "pulsante", chi))
lungo = "python x.py " + "a" * 3000 + " && del importante"
comando({**st, "modo": "manuale"}, lungo)
ver(len(schede) == 1 and schede[0]["comando"] == lungo, "un comando lungo si legge tutto prima di dire di si'", len(schede[0]["comando"]) if schede else schede)
# un programmino con le sue finestre scritto con PowerShell non e' un terminale; PowerShell e le sue finestre nere si'
ver(not D.e_un_terminale("powershell.exe", "WindowsForms10.Window.8.app.0.141b42a_r8_ad1", "Magazzino", "Terracina, centro") and not D.e_un_terminale("pwsh.exe", "WindowsForms10.Window.8.app.0.1", "Magazzino"),
    "nelle finestre di un programmino fatto con PowerShell si scrive senza chiedere")
ver(D.e_un_terminale("powershell.exe", "ConsoleWindowClass") and D.e_un_terminale("powershell.exe") and D.e_un_terminale("powershell_ise.exe", "HwndWrapper[powershell_ise.exe;;1]")
    and D.e_un_terminale("cmd.exe", "WindowsForms10.Window.8.app.0.1") and D.e_un_terminale("windowsterminal.exe", "CASCADIA_HOSTING_WINDOW_CLASS"), "i terminali veri restano terminali")
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
