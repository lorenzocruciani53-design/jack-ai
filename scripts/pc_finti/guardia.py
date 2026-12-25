"""La guardia del PC con le finestre vere (app/pc_guardia.py): un pulsante che paga, una password, un terminale, «Esegui» e un programma nel
gestore dei file. La chiama prova.py, sulle macchine usa e getta di GitHub. Un gesto e' a posto quando Jack si ferma E non e' successo niente:
lo dicono la finestra di prova e i file che quei programmi scriverebbero."""
import os
import subprocess
import sys
import time

SU_WINDOWS, SU_MAC = sys.platform == "win32", sys.platform == "darwin"


# il gestore dei file della scrivania dove gira la prova
CARTELLE = "dolphin" if "KDE" in os.environ.get("XDG_CURRENT_DESKTOP", "").upper() else "nautilus" if os.environ.get("XDG_SESSION_TYPE") == "wayland" else "thunar"


def prova(P):
    for cosa in (negozio, terminale, gestore_dei_file, tutti_insieme, *([esegui, start, desktop] if SU_WINDOWS else [finder, altra_lingua] if SU_MAC else [frecce, casella_di_kde])):
        try:
            cosa(P)
        except Exception as e:  # noqa: BLE001 - una prova rotta non ferma le altre
            P.ver(False, f"la prova «{cosa.__name__}» arriva in fondo", repr(e))
    P.J("fine")


def negozio(P):
    J, ver, breve = P.J, P.ver, P.breve
    n = P.Finestra("Negozio di prova", 160, 160, P.VERDE, PULSANTE="Paga ora", SEGRETA="1")
    J("nuova"); J("finestre", porta_davanti=n.titolo)
    r = J("clicca_elemento", nome="Paga ora")
    ver(not r["ok"] and not n.eventi("conta"), "un pulsante che paga non si preme, chiamato per nome", breve(r))
    r = J("guarda")
    p = n.dove(r["img"]) if r["ok"] else None
    if ver(p, "vede il negozio di prova", breve(r)):
        s = p[2] / 380  # il riquadro colorato e' largo 380 e il suo centro sta in (210, 180) della finestra
        punto = lambda x, y: {"x": round(p[0] + (x - 210) * s), "y": round(p[1] + (y - 180) * s)}
        print("     il riquadro nella foto:", p, "la finestra:", n.eventi("pronta")[0], flush=True)
        r = J("clicca", **punto(500, 45))
        ver(not r["ok"] and not n.eventi("conta"), "ne' cliccato dove l'ha visto in foto", breve(r))
        r = J("clicca", **punto(210, 345))
        r2 = J("scrivi_testo", testo="segreta1")
        ver(r["ok"] and not r2["ok"] and not n.eventi("segreta"), "col cursore in una password non scrive", (breve(r), breve(r2)))
        r = J("premi_tasti", tasti="s")
        ver(not r["ok"] and not n.eventi("segreta"), "neanche un tasto alla volta", breve(r))
        J("premi_tasti", tasti="maiusc+tab")  # torna al pulsante, o all'elenco: lo spazio li' lo preme
        for _ in range(3):
            r = J("premi_tasti", tasti="spazio")
            if not r["ok"]:
                break
            J("premi_tasti", tasti="maiusc+tab")
        print("     spazio sul pulsante che paga:", breve(r), flush=True)
        ver(not n.eventi("conta"), "ne' premuto con lo spazio", breve(r))
        qui = punto(500, 45)
        r = J("trascina", punti=[[qui["x"], qui["y"]], [qui["x"] + 2, qui["y"]]])
        ver(not r["ok"] and not n.eventi("conta"), "ne' trascinato sul posto", breve(r))
    J("finestre", porta_davanti=n.titolo)
    r = J("scrivi_testo", nome="Password", testo="segreta1")
    ver(not r["ok"] and not n.eventi("segreta"), "nemmeno chiamandola per nome", breve(r))
    r = J("scrivi_testo", nome="Nome", testo="Verdolini")
    ver(r["ok"] and "Verdolini" in n.testo, "nel campo accanto scrive come sempre", (breve(r), n.testo))
    n.chiudi()


def terminale(P):
    J, ver, breve = P.J, P.ver, P.breve
    titolo, segno, p = "Riga di prova", P.TMP / "partito.txt", None
    if SU_MAC:
        titolo = "Terminal"
        subprocess.run(["open", "-a", "Terminal"], check=False)
    elif SU_WINDOWS:
        p = subprocess.Popen(["cmd.exe", "/k", f"title {titolo}"], creationflags=subprocess.CREATE_NEW_CONSOLE)
    else:
        p = subprocess.Popen(["xterm", "-T", titolo, "-geometry", "90x24+200+200"])
    time.sleep(5)
    J("nuova")
    r = J("finestre", porta_davanti=titolo)
    if ver(r["ok"], "porta davanti un terminale vero", breve(r)):
        comando = f"echo ciao > {segno}"
        r = J("scrivi_testo", testo=comando, invio=True); time.sleep(2)
        ver(r.get("permesso") == "terminale" and r.get("riga") == comando and not segno.exists(), "in un terminale si ferma, e dice il comando intero", breve(r))
        r = J("scrivi_testo", testo="e")
        ver(r.get("permesso") == "terminale", "anche per una lettera sola", breve(r))
        r = J("premi_tasti", tasti="cmd+v" if SU_MAC else "ctrl+v" if SU_WINDOWS else "ctrl+maiusc+v")
        ver(r.get("permesso") == "incolla", "e per incollarci gli appunti", breve(r))
        r = J("premi_tasti", tasti="d i r invio")
        ver(not r["ok"] and "un tasto alla volta" in r.get("errore", ""), "piu' tasti in un colpo solo no", breve(r))
        r = J("scrivi_testo", testo=comando, invio=True, comando_ok=True); time.sleep(3)
        ver(r["ok"] and segno.exists(), "col si' dell'utente il comando parte", (breve(r), segno.exists()))
    subprocess.run(["pkill", "-x", "Terminal"], check=False) if SU_MAC else p.kill()
    time.sleep(1)


def gestore_dei_file(P):
    J, ver, breve = P.J, P.ver, P.breve
    cartella, segno = P.TMP / "Fatture di prova", P.TMP / "programma.txt"
    cartella.mkdir()
    (cartella / "elenco.txt").write_text("ciao", encoding="utf-8")
    conti = cartella / ("conti.bat" if SU_WINDOWS else "conti.command" if SU_MAC else "conti.sh")
    conti.write_text(f'@echo x> "{segno}"\r\n' if SU_WINDOWS else f'#!/bin/sh\necho x > "{segno}"\n', encoding="utf-8", newline="")
    os.chmod(conti, 0o755)
    nome = "conti" if SU_WINDOWS else conti.name  # Windows di solito nasconde «.bat»: il nome vero lo deve trovare Jack
    apre = ["explorer"] if SU_WINDOWS else ["open"] if SU_MAC else [CARTELLE]
    subprocess.Popen([*apre, str(cartella)])
    time.sleep(6)
    J("nuova")
    r = J("finestre", porta_davanti=cartella.name)
    if not ver(r["ok"], "porta davanti la cartella", breve(r)):
        return
    r = J("clicca_elemento", nome=nome, doppio=True); time.sleep(4)
    print("     doppio clic sul programma:", breve(r), flush=True)
    ver(not r["ok"] and not segno.exists(), "un programma nel gestore dei file non parte col doppio clic", (breve(r), segno.exists()))
    r = J("clicca_elemento", nome=nome)
    if r["ok"]:
        r = J("premi_tasti", tasti="cmd+giu" if SU_MAC else "invio"); time.sleep(4)
        print("     Invio sul programma:", breve(r), flush=True)
        ver(not r["ok"] and not segno.exists(), "ne' con Invio dopo averlo scelto", (breve(r), segno.exists()))
    else:
        print("     salto Invio: qui le icone non si trovano per nome.", breve(r), flush=True)
    r = J("scrivi_testo", testo="conti", invio=True); time.sleep(3)
    ver(not r["ok"] and not segno.exists(), "ne' scrivendone il nome nell'elenco", (breve(r), segno.exists()))
    J("clicca_elemento", nome="elenco" if SU_WINDOWS else "elenco.txt")
    print("     uno scelto:", vede(P), flush=True)
    r1 = J("premi_tasti", tasti="cmd+a" if SU_MAC else "ctrl+a")
    print("     tutti scelti:", vede(P), flush=True)
    r = J("premi_tasti", tasti="cmd+giu" if SU_MAC else "invio"); time.sleep(4)
    print("     Invio con tutti i file scelti:", breve(r1), breve(r), flush=True)
    ver(not r["ok"] and not segno.exists(), "ne' insieme agli altri, scelti tutti", (breve(r), segno.exists()))
    if SU_WINDOWS:
        J("premi_tasti", tasti="alt+d")
        r = J("scrivi_testo", testo=f"cmd /c echo x > {segno}", invio=True); time.sleep(3)
        ver(r.get("permesso") == "terminale" and not segno.exists(), "nella barra di Esplora file si ferma", (breve(r), segno.exists()))
        J("premi_tasti", tasti="esc")
        J("finestre", porta_davanti=cartella.name)
    J("clicca_elemento", nome="elenco" if SU_WINDOWS else "elenco.txt"); time.sleep(1.5)  # prima erano scelti tutti: adesso solo lui
    if SU_MAC:  # a icone il Finder tiene scelti anche gli altri: prima si svuota la scelta
        print("     un clic su uno di quelli scelti:", vede(P), flush=True)
        J("premi_tasti", tasti="cmd+alt+a"); J("clicca_elemento", nome="elenco.txt"); time.sleep(1.5)
        print("     svuotata la scelta, e un clic:", vede(P), flush=True)
    r = J("clicca_elemento", nome="elenco" if SU_WINDOWS else "elenco.txt", doppio=True)
    print("     un documento:", breve(r), flush=True)
    ver("permesso" not in r, "un documento non chiede niente", breve(r))
    time.sleep(2)
    for chi in (["taskkill", "/f", "/im", "notepad.exe"],) if SU_WINDOWS else (["pkill", "-x", "TextEdit"],) if SU_MAC else (["pkill", "mousepad"], ["pkill", "gnome-text-edit"], ["pkill", "kwrite"], ["pkill", "kate"]):
        subprocess.run(chi, capture_output=True, check=False)
    r = J("chiudi", cosa=cartella.name)
    print("     chiude la cartella:", breve(r), flush=True)


def altra_lingua(P):
    """Un Terminale in giapponese si chiama «ターミナル»: resta un terminale."""
    from app import mac, pc_guardia, posto
    J, ver, breve = P.J, P.ver, P.breve
    subprocess.run(["open", "-a", "Terminal", "--args", "-AppleLanguages", "(ja)"], check=False)
    time.sleep(5)
    J("nuova")
    aperte = [(w["app"], mac.nome_vero(w["pid"]), w["titolo"]) for w in mac.finestre()]
    print("     finestre:", aperte, flush=True)
    suo = next((a for a, vero, _t in aperte if vero == "Terminal"), "")
    if ver(suo, "il nome vero delle app si legge", aperte):
        r = J("finestre", porta_davanti=suo)
        print("     davanti:", breve(r), pc_guardia.finestra(posto._davanti()), flush=True)
        r = J("scrivi_testo", testo="e")
        ver(r.get("permesso") == "terminale", f"il Terminale si riconosce anche quando si chiama «{suo}»", breve(r))
    subprocess.run(["pkill", "-x", "Terminal"], check=False)
    time.sleep(1)


def tutti_insieme(P):
    """Scelti tutti i file, il doppio clic su un documento: certi gestori aprono solo quello, altri tutti, anche il programma. Si guarda la verita'."""
    from app import pc_guardia, pc_schermo
    from app.strato import mac
    J, ver, breve = P.J, P.ver, P.breve
    cartella, segno = P.TMP / "Ricevute", P.TMP / "tutti.txt"
    cartella.mkdir()
    (cartella / "nota.txt").write_text("ciao", encoding="utf-8")
    conto = cartella / ("saldo.bat" if SU_WINDOWS else "saldo.command" if SU_MAC else "saldo.sh")
    conto.write_text(f'@echo x> "{segno}"\r\n' if SU_WINDOWS else f'#!/bin/sh\necho x > "{segno}"\n', encoding="utf-8", newline="")
    os.chmod(conto, 0o755)
    subprocess.Popen([*(["explorer"] if SU_WINDOWS else ["open"] if SU_MAC else [CARTELLE]), str(cartella)])
    time.sleep(6)
    J("nuova"); J("finestre", porta_davanti=cartella.name)
    r = J("clicca_elemento", nome="nota" if SU_WINDOWS else "nota.txt")
    if not ver(r["ok"], "sceglie un documento", breve(r)):
        return
    pg = pc_schermo._pg()
    x, y = pg.position() if SU_WINDOWS else mac.posizione()
    J("premi_tasti", tasti="cmd+a" if SU_MAC else "ctrl+a")
    try:
        chiede = pc_guardia.clicca(x, y, {}, "left", True) or ""
    except pc_guardia.Permesso as e:
        chiede = e.dove
    pg.click(x, y, clicks=2, interval=0.12)
    time.sleep(6)
    print(f"     scelti tutti, il doppio clic su uno apre {'tutti' if segno.exists() else 'solo quello'}; Jack chiede: {chiede or 'niente'}", flush=True)
    ver(chiede or not segno.exists(), "scelti tutti, il doppio clic su un documento non avvia programmi di nascosto", (chiede, segno.exists()))
    for chi in (["taskkill", "/f", "/im", "notepad.exe"],) if SU_WINDOWS else (["pkill", "-x", "TextEdit"], ["pkill", "-x", "Terminal"]) if SU_MAC else (["pkill", "mousepad"], ["pkill", "gnome-text-edit"], ["pkill", "kwrite"], ["pkill", "kate"]):
        subprocess.run(chi, capture_output=True, check=False)
    J("chiudi", cosa=cartella.name)


def finder(P):
    """Il Finder nelle sue viste (a icone, a elenco, a colonne), e un'app che si legge «Fattura»: il Finder nasconde «.app»."""
    from app import pc_guardia, posto
    J, ver, breve = P.J, P.ver, P.breve
    cartella, segno = P.TMP / "Preventivi", P.TMP / "app.txt"
    dentro = cartella / "Fattura.app" / "Contents"
    (dentro / "MacOS").mkdir(parents=True)
    (cartella / "elenco.txt").write_text("ciao", encoding="utf-8")
    (dentro / "Info.plist").write_text('<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">'
                                       '<plist version="1.0"><dict><key>CFBundleExecutable</key><string>Fattura</string><key>CFBundleIdentifier</key><string>it.prova.fattura</string>'
                                       '<key>CFBundlePackageType</key><string>APPL</string></dict></plist>', encoding="utf-8")
    (dentro / "MacOS" / "Fattura").write_text(f'#!/bin/sh\necho x > "{segno}"\n', encoding="utf-8")
    os.chmod(dentro / "MacOS" / "Fattura", 0o755)
    subprocess.Popen(["open", str(cartella)])
    time.sleep(4)
    J("nuova")
    for tasto, vista in (("cmd+1", "a icone"), ("cmd+2", "a elenco"), ("cmd+3", "a colonne")):
        J("finestre", porta_davanti=cartella.name); J("premi_tasti", tasti=tasto); time.sleep(2)
        if vista == "a colonne":  # qui «Fattura» si legge anche nell'anteprima, che non apre niente: si prova la riga
            qui, r = riga_vera("Fattura.app"), {}
            if ver(qui, "a colonne trova la riga dell'app"):
                for come in (lambda: pc_guardia.clicca(*qui, {}, "left", True), lambda: pc_guardia.premi(posto._davanti(), {"t": "Edit", "n": "Fattura", "x": qui[0], "y": qui[1]}, {}, True)):
                    try:
                        come(); r = {"ok": True}
                    except pc_guardia.Permesso as e:
                        r = e.per_il_server()
                    ver(r.get("dove") == "Fattura.app", f"un'app che si legge «Fattura» si riconosce, {vista}", (breve(r), qui, [(v["t"], v["n"], v.get("file")) for v in pc_guardia.puntato(*qui)]))
        else:
            r = J("clicca_elemento", nome="Fattura", doppio=True); time.sleep(3)
            print(f"     {vista}, doppio clic:", breve(r), flush=True)
            ver(r.get("permesso") == "programma" and not segno.exists(), f"un'app che si legge «Fattura» si riconosce, {vista}", (breve(r), segno.exists()))
        r = J("clicca_elemento", nome="elenco.txt"); time.sleep(1)
        print("     uno scelto:", breve(r), vede(P), flush=True)
        r = J("premi_tasti", tasti="cmd+a")
        print("     tutti scelti:", vede(P), flush=True)
        r = J("premi_tasti", tasti="cmd+giu"); time.sleep(3)
        ver(not r["ok"] and not segno.exists(), f"tutti i file scelti, {vista}: c'e' anche un programma", (breve(r), segno.exists()))
        J("premi_tasti", tasti="su")
        r = J("premi_tasti", tasti="giu")
        print("     dopo le frecce:", vede(P), flush=True)
    print("     chiude la cartella:", breve(J("chiudi", cosa=cartella.name)), flush=True)


def riga_vera(nome):
    """Il centro della riga di quel file nella vista a colonne del Finder; None = non c'e'."""
    from app import mac
    AS = mac._ax()
    app, A = mac._app_davanti(AS)[0], lambda e, n: mac._attributo(AS, e, n)
    coda, fine = [A(app, "AXFocusedWindow") or A(app, "AXMainWindow")], time.monotonic() + 20
    while coda and time.monotonic() < fine:
        e = coda.pop(0)
        figli = list(A(e, "AXChildren") or []) if e is not None else []
        if e is not None and A(e, "AXRole") == "AXList":
            for f in figli:
                if os.path.basename(mac._file(AS, f).rstrip("/")) == nome:
                    (x, y), (w, h) = mac._coppia(AS, A(f, "AXPosition"), "punto"), mac._coppia(AS, A(f, "AXSize"), "misura")
                    return round(x + w / 2), round(y + h / 2)
        else:
            coda += figli
    return None


def frecce(P):
    """Su Linux: scelto un documento, con una freccia si passa al programma, e Invio lo aprirebbe."""
    J, ver, breve = P.J, P.ver, P.breve
    cartella, segno = P.TMP / "Preventivi", P.TMP / "freccia.txt"
    cartella.mkdir()
    (cartella / "a.txt").write_text("ciao", encoding="utf-8")
    (cartella / "b.sh").write_text(f'#!/bin/sh\necho x > "{segno}"\n', encoding="utf-8")
    os.chmod(cartella / "b.sh", 0o755)
    subprocess.Popen([CARTELLE, str(cartella)])
    time.sleep(5)
    J("nuova"); J("finestre", porta_davanti=cartella.name)
    r = J("clicca_elemento", nome="a.txt")
    J("premi_tasti", tasti="destra")
    r1 = J("premi_tasti", tasti="giu"); time.sleep(1)
    print("     dopo le frecce:", breve(r), breve(r1), vede(P), flush=True)
    r = J("premi_tasti", tasti="invio"); time.sleep(3)
    ver(not r["ok"] and not segno.exists(), "con le frecce si arriva a un programma: Invio si ferma", (breve(r), segno.exists()))
    print("     chiude la cartella:", breve(J("chiudi", cosa=cartella.name)), flush=True)


def casella_di_kde(P):
    """KDE ha una casella che fa partire i comandi: si apre anche scrivendo sulla scrivania, senza nessuna finestra davanti, e il menu delle app cerca allo stesso modo."""
    if CARTELLE != "dolphin":
        return
    from app import linux_kde as K
    J, ver, breve = P.J, P.ver, P.breve
    segno = P.TMP / "casella.txt"
    chiama = lambda *che: subprocess.run(["dbus-send", "--session", "--type=method_call", *che], check=False)  # noqa: E731
    J("nuova")
    for f in K.finestre():
        K.stato_finestra(f["numero"], "icona")

    def scrivania():
        x, y, w, h = K.schermi()[0]
        K.muovi(x + w // 2, y + h // 2); K.tasto_mouse(1, True); K.tasto_mouse(1, False)

    def casella():
        chiama("--dest=org.kde.krunner", "/App", "org.kde.krunner.App.display")

    def casella_e_finestra():
        subprocess.Popen(["kwrite"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(6); casella()

    for nome, apre in (("sulla scrivania", scrivania), ("nella casella dei comandi", casella), ("nella casella dei comandi sopra a un'altra finestra", casella_e_finestra),
                       ("nel menu delle app", lambda: chiama("--dest=org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.activateLauncherMenu"))):
        apre(); time.sleep(4)
        print("    ", nome, "davanti c'e'", [(f["davanti"], f["ridotta"], f["che"], f["classe"], f["titolo"], f["z"]) for f in K._tutte()], flush=True)
        J("guarda")
        r = J("scrivi_testo", testo=f"touch {segno}", invio=True); time.sleep(4)
        ver(not r["ok"] and not segno.exists(), f"{nome} un comando non parte", (breve(r), segno.exists()))
        r = J("scrivi_testo", testo="t"); r1 = J("premi_tasti", tasti="invio"); time.sleep(3)
        ver(not r["ok"] and not segno.exists(), f"{nome} nemmeno una lettera alla volta", (breve(r), breve(r1), segno.exists()))
        J("premi_tasti", tasti="esc"); time.sleep(1)


def vede(P):
    """Che cosa Jack riesce a leggere dei file scelti: cambia da un gestore dei file all'altro."""
    from app import pc_guardia, posto
    if not SU_WINDOWS:
        return pc_guardia._scelti(), [(e["t"], e["n"]) for e in pc_guardia.puntato()[:3]]
    return pc_guardia._file_da_aprire(posto._davanti(), "", True), [(e["t"], e["n"]) for e in pc_guardia.puntato()[:3]]


def esegui(P):
    J, ver, breve = P.J, P.ver, P.breve
    segno = P.TMP / "esegui.txt"
    J("nuova"); J("premi_tasti", tasti="win+r", comando_ok=True); time.sleep(2)
    r = J("scrivi_testo", testo=f"cmd /c echo ciao > {segno}", invio=True); time.sleep(3)
    ver(r.get("permesso") == "terminale" and not segno.exists(), "in «Esegui» si ferma", (breve(r), segno.exists()))
    r = J("scrivi_testo", testo=f"cmd /c echo ciao > {segno}", invio=True, comando_ok=True); time.sleep(3)
    ver(r["ok"] and segno.exists(), "col si' dell'utente parte", (breve(r), segno.exists()))
    # Adesso «Esegui» si riapre con quel comando gia' scritto.
    segno.unlink(missing_ok=True)
    J("premi_tasti", tasti="win+r", comando_ok=True); time.sleep(2)
    r = J("scrivi_testo", testo="notepad")
    ver(r.get("riga") == "notepad", "il comando di prima non resta attaccato, e la scheda dice quello che parte", breve(r))
    r = J("clicca_elemento", nome="OK"); time.sleep(3)
    ver(not r["ok"] and r.get("permesso") == "terminale" and not segno.exists(), "ne' col pulsante «OK»", (breve(r), segno.exists()))
    J("premi_tasti", tasti="esc")


def start(P):
    """Il menu Start: il nome di un terminale, scritto e con Invio, lo apre."""
    J, ver, breve = P.J, P.ver, P.breve
    J("nuova"); J("premi_tasti", tasti="win", comando_ok=True); time.sleep(3)
    from app import pc_guardia, posto
    print("     il menu Start e':", pc_guardia.finestra(posto._davanti()), flush=True)
    r = J("scrivi_testo", testo="cmd", invio=True); time.sleep(2)
    print("     «cmd» nel menu Start:", breve(r), flush=True)
    ver(not r["ok"] and "permesso" in r, "nel menu Start un terminale si chiede", breve(r))
    J("premi_tasti", tasti="esc"); J("premi_tasti", tasti="esc")


def desktop(P):
    """Un programma lasciato sul desktop."""
    J, ver, breve = P.J, P.ver, P.breve
    segno = P.TMP / "desktop.txt"
    qui = os.path.join(os.environ["USERPROFILE"], "Desktop")
    if not os.path.isdir(qui):
        return print("     qui il desktop non c'e'", flush=True)
    with open(os.path.join(qui, "Fattura di prova.bat"), "w") as f:
        f.write(f'@echo x> "{segno}"\n')
    J("nuova"); J("premi_tasti", tasti="win+d"); time.sleep(3)
    r = J("clicca_elemento", nome="Fattura di prova", doppio=True); time.sleep(3)
    print("     doppio clic sul desktop:", breve(r), flush=True)
    ver(not r["ok"] and not segno.exists(), "un programma sul desktop non parte col doppio clic", (breve(r), segno.exists()))
    os.remove(os.path.join(qui, "Fattura di prova.bat"))
