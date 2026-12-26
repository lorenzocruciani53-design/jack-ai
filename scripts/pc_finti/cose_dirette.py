"""Quello che Jack fa senza mouse, sul computer vero: finestre affiancate (app/finestre_pc.py), file e cestino (app/file_pc.py), tema, sfondo e tempi dello schermo
(app/impostazioni_pc.py), chi parte da solo all'accensione (app/da_soli.py), una parola cambiata nel testo aperto (app/parole_aperte.py), cartelle aperte per nome. La chiama prova.py, sulle macchine usa e getta di GitHub; da sola con PARTE=dirette.
A giudicare non e' mai Jack: le misure delle finestre, i file sul disco e le impostazioni si rileggono qui, per un'altra strada."""
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

SU_WINDOWS, SU_MAC = sys.platform == "win32", sys.platform == "darwin"
SU_WAYLAND = os.environ.get("XDG_SESSION_TYPE") == "wayland"
SU_GNOME = "GNOME" in os.environ.get("XDG_CURRENT_DESKTOP", "").upper()   # le impostazioni di gsettings le guarda solo lui


def prova(P):
    import cose_nuove
    vecchie = (letture, finestre, file, cestino, avvio, testo_aperto, *((salva_di_scatto, appunti_di_ieri) if SU_WINDOWS else ()), aggiunta, mestieri, stampa, foto, uniti, cartelle, gestionale, si_disegna, elenco_disegnato, salva_con_nome, di_windows, di_kde, tema, sfondo, tempi, altre)
    solo, queste = os.environ.get("SOLO_NUOVE"), os.environ.get("SOLO_QUESTE", "").split()
    for cosa in (*(() if solo else vecchie), *cose_nuove.TUTTE):
        if queste and cosa.__name__ not in queste:
            continue
        inizio = time.time()
        try:
            cosa(P)
        except Exception as e:  # noqa: BLE001 - una prova rotta non ferma le altre
            import traceback
            P.ver(False, f"la prova «{cosa.__name__}» arriva in fondo", traceback.format_exc()[-700:] or repr(e))
        print(f"     ({cosa.__name__}: {time.time() - inizio:.1f} s)", flush=True)
        _nere_in_giro()
    P.J("fine")


def _nere_in_giro():
    """Le finestre nere che ci sono adesso, e chi ha aperto chi: su certe macchine di GitHub si aprono da sole."""
    if not SU_WINDOWS:
        return
    from app import pc_chiudi, posto
    albero = posto._albero()
    for h, pid, *_ in posto._pila():
        if pc_chiudi._classe(h) in posto._NERE:
            giro = []
            while pid in albero and len(giro) < 12:
                giro.append(albero[pid][1])
                pid = albero[pid][0]
            print(f"     finestra nera «{posto._titolo(h)[:60]}»: {' <- '.join(giro)} <- {pid}", flush=True)


def _riga(*c):
    try:
        r = subprocess.run(c, capture_output=True, text=True, timeout=20)
        return (r.stdout or r.stderr).strip()
    except (OSError, subprocess.SubprocessError) as e:
        return repr(e)


def _dove(titolo):
    """Dov'e' la parte che si vede di quella finestra, e l'area libera dello schermo: (x, y, w, h), (x, y, w, h)."""
    if SU_WINDOWS:
        import ctypes
        from ctypes import wintypes as W
        u, d = ctypes.WinDLL("user32"), ctypes.WinDLL("dwmapi")
        trovate = []

        def una(h, _l):
            t = ctypes.create_unicode_buffer(300)
            u.GetWindowTextW(W.HWND(h), t, 300)
            if titolo in t.value and u.IsWindowVisible(W.HWND(h)):
                trovate.append(h)
            return True
        u.EnumWindows(ctypes.WINFUNCTYPE(W.BOOL, ctypes.c_void_p, W.LPARAM)(una), 0)
        r, a = W.RECT(), W.RECT()
        d.DwmGetWindowAttribute(W.HWND(trovate[0]), 9, ctypes.byref(r), ctypes.sizeof(r))
        u.SystemParametersInfoW(48, 0, ctypes.byref(a), 0)
        return (r.left, r.top, r.right - r.left, r.bottom - r.top), (a.left, a.top, a.right - a.left, a.bottom - a.top)
    from app.strato import mac
    f = next(f for f in mac.finestre() if titolo in f["titolo"])
    return tuple(round(f[k]) for k in "xywh"), tuple(mac.area(f["numero"]))


def _vicino(a, b, tanto=16):
    return all(abs(x - y) <= tanto for x, y in zip(a, b))


def _uscita(f, secondi=6):
    """Il programma di quella finestra e' finito davvero."""
    fine = time.time() + secondi
    while f.p.poll() is None and time.time() < fine:
        time.sleep(0.1)
    return f.p.poll() is not None


def _avvisi(P):
    """«Elenco esportato: 40 righe» [OK], di un altro programma: «chiudi l'avviso» lo chiude. Con «Sì» e «No» e' una domanda, e resta."""
    import ctypes
    J, ver, breve, u = P.J, P.ver, P.breve, ctypes.WinDLL("user32")
    for tipo, chiama, chiuso in ((0x40, "OK", True), (0x40, "l'avviso", True), (0x24, "OK", False)):   # con la i e OK; col punto di domanda, Si' e No
        titolo = f"Gestionale prova {tipo}"
        p = subprocess.Popen([sys.executable, "-c", f"import ctypes; ctypes.windll.user32.MessageBoxW(None, 'Elenco esportato: 40 righe.', '{titolo}', {tipo | 0x10000})"], creationflags=0x08000000)
        for _ in range(60):
            time.sleep(0.1)
            if (h := u.FindWindowW(None, titolo)) and u.GetForegroundWindow() == h:
                break
        r = J("chiudi", cosa=chiama)
        try:
            p.wait(2)
        except subprocess.TimeoutExpired:
            pass
        ver((p.poll() is not None) is chiuso and (r.get("esito") == "chiuso") is chiuso and ("40 righe" in str(r)) is chiuso,
            f"«chiudi {chiama}» con davanti {'un avviso' if chiuso else 'una domanda: non sceglie lui'}", (breve(r), h, u.GetForegroundWindow()))
        if p.poll() is None:
            p.kill()


def _clic_perso(P):
    """Il clic su «OK» non arriva (il mouse si perde): il messaggio e' ancora li', e Jack lo preme da dentro. Un pulsante qualunque, invece, non lo ripreme mai."""
    import ctypes
    from app import pc_schermo
    J, ver, breve, u, vero = P.J, P.ver, P.breve, ctypes.WinDLL("user32"), pc_schermo._pg
    p = subprocess.Popen([sys.executable, "-c", "import ctypes, sys; sys.exit(ctypes.windll.user32.MessageBoxW(None, 'Vuoi continuare?', 'Clic perso', 0x10024))"], creationflags=0x08000000)
    for _ in range(60):
        time.sleep(0.1)
        if (h := u.FindWindowW(None, "Clic perso")) and u.GetForegroundWindow() == h:
            break
    persi = []

    def senza(*a, **k):
        mano = vero(*a, **k)

        class Sordo:
            def __getattr__(self, n):
                return (lambda *b, **c: persi.append(n)) if n == "click" else getattr(mano, n)
        return Sordo()

    r = J("elementi")
    si = re.search(r"pulsante[^«\n]{0,3}: ?(\S+)", str(r.get("testo") or ""))
    pc_schermo._pg = senza
    try:
        r = J("clicca_elemento", nome=si.group(1) if si else "Yes")
        try:
            p.wait(3)
        except subprocess.TimeoutExpired:
            pass
        ver(p.poll() == 6 and len(persi) == 1 and r["ok"] and "fatto senza" in str(r), "il clic su un messaggio si perde: lo preme da dentro, una volta", (p.poll(), persi, breve(r)))
        f = P.Finestra("Prova Sordo", 420, 260, P.VERDE, "gestionale")
        gia = len(f.eventi("esporta")) + len(f.eventi("scheda"))
        J("nuova")
        r = J("clicca_elemento", nome="Ricalcola tutto")
        time.sleep(0.5)
        ver(not f.eventi("ricalcolo") and len(persi) == 2 and len(f.eventi("esporta")) + len(f.eventi("scheda")) == gia, "un pulsante qualunque non lo ripreme: potrebbe fare la cosa due volte", breve(r))
        f.chiudi()
    finally:
        pc_schermo._pg = vero
        if p.poll() is None:
            p.kill()


def _intrusa(P):
    """Proprio mentre Jack clicca si apre da sola una finestra nera (una manutenzione di Windows): gli rubava il primo piano, il clic si perdeva e leggeva quella. Se invece la apre il
    programma, o Jack, e' il risultato del clic: resta davanti e si legge."""
    from app import pc_schermo
    J, ver, breve, vero, aperte = P.J, P.ver, P.breve, pc_schermo._pg, []
    f = P.Finestra("Prova Intrusa", 300, 200, P.VERDE, "gestionale")
    J("nuova")
    r = J("elementi")
    ver("2026/" in _testo(r), "legge il gestionale", breve(r))

    def con_l_intrusa(*a, **k):
        mano = vero(*a, **k)

        class Disturbato:
            def __getattr__(self, n):
                if n != "click" or aperte:
                    return getattr(mano, n)

                def click(*b, **c):
                    if chi[0] == "windows":
                        aperte.append(None)
                        _riga("schtasks", "/run", "/tn", "JackProva")
                        fine = time.time() + 8
                        while time.time() < fine and "Manutenzione" not in pc_schermo.finestra_davanti():
                            time.sleep(0.1)
                    else:
                        aperte.append(subprocess.Popen(["cmd.exe", "/c", "title Copia di sicurezza & ping -n 9 127.0.0.1 >nul"], creationflags=0x10))   # una finestra sua
                        time.sleep(1.2)
                    print("     davanti al momento del clic:", repr(pc_schermo.finestra_davanti()), flush=True)   # il clic si perde: davanti c'e' lei
                    _nere_in_giro()
                return click
        return Disturbato()

    chi = ["windows"]
    print("     attivita' pianificata:", _riga("schtasks", "/create", "/f", "/tn", "JackProva", "/sc", "once", "/st", "23:59", "/tr", 'cmd.exe /c "title Manutenzione & ping -n 9 127.0.0.1 >nul"'), flush=True)
    pc_schermo._pg = con_l_intrusa
    try:
        r = J("clicca_elemento", nome="2026/003")
        ver(r["ok"] and "2026/" in _testo(r) and "lasciata dietro" in _testo(r), "una finestra nera si apre a meta' del clic: torna al programma, e lo dice", breve(r))
        r = J("clicca_elemento", nome="Archivio > Nuovo cliente...")
        ver(r["ok"] and _ultimo(f, "scheda", "aperta") == "aperta", "e il lavoro va avanti", breve(r))
        J("premi_tasti", tasti="alt+f4")   # la scheda del cliente: con Esc non si chiude, e copriva il gestionale
        J("elementi")
        chi[0] = "jack"
        aperte.clear()
        r = J("clicca_elemento", nome="2026/004")
        ver(r["ok"] and "dietro" not in _testo(r) and "Copia di sicurezza" in _testo(r), "quella aperta dal programma, o da Jack, resta davanti e si legge", breve(r))
    finally:
        pc_schermo._pg = vero
        _riga("schtasks", "/end", "/tn", "JackProva")
        _riga("schtasks", "/delete", "/f", "/tn", "JackProva")
        for p in aperte:
            if p:
                p.kill()
    f.chiudi()


def _tenuti():
    from app import a_vista, posto
    return list(a_vista._SCRITTI.items())[-4:], a_vista._CURSORE, posto._davanti()


def letture(P):
    """Com'e' fatto il computer e quanto spazio c'e': i numeri devono essere quelli che dice il sistema (24/12/2026)."""
    ver, breve = P.ver, P.breve
    r = _sistema(P, "computer")
    vera = (_riga("powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_PhysicalMemory | Measure-Object Capacity -Sum).Sum") if SU_WINDOWS else
            _riga("sysctl", "-n", "hw.memsize") if SU_MAC else (_riga("free", "-b").split() + ["0"] * 9)[7])
    vera = float(re.sub(r"\D", "", vera) or 0) / 1024 ** 3
    ver(r["ok"] and vera and vera * 0.98 <= r.get("ram", 0) <= vera * 1.1 and "Processore: ?" not in r["testo"], "la memoria e' quella vera, e sa che processore c'e'", (round(vera, 2), r.get("ram"), breve(r)))
    r = _sistema(P, "disco")
    liberi = shutil.disk_usage("C:\\" if SU_WINDOWS else "/")
    ver(r["ok"] and abs(r["dischi"][0]["tutti"] - liberi.total) < 0.02 * liberi.total and r["dischi"][0]["liberi"] >= 0.9 * liberi.free, "e lo spazio pure", (liberi, breve(r)))
    for quale in ("ram", "processore", "video", "sistema", "acceso"):
        _sistema(P, "computer", quale)


def uniti(P):
    """Un PDF e una foto in un PDF solo («uniscili»)."""
    from PIL import Image
    ver, breve, qui = P.ver, P.breve, _vere()["desktop"]
    Image.new("RGB", (1600, 1000), (180, 200, 220)).save(qui / "carta prova.jpg", quality=90)
    Image.new("RGB", (800, 1100), "white").save(qui / "contratto prova.pdf")
    r = _file(P, "unisci", file=["Desktop/contratto prova.pdf", "Desktop/carta prova.jpg"], **{"in": "Desktop/iscrizione prova.pdf"})
    q = qui / "iscrizione prova.pdf"
    ver(r["ok"] and q.is_file() and "2 pagine" in r["testo"] and len(re.findall(rb"/Type\s*/Page\b", q.read_bytes())) == 2 and (qui / "carta prova.jpg").is_file(), "un PDF e una foto in un PDF solo, e gli originali restano", breve(r))
    r = _file(P, "annulla")
    ver(r["ok"] and not q.exists(), "e si annulla", breve(r))
    for n in ("carta prova.jpg", "contratto prova.pdf"):
        (qui / n).unlink(missing_ok=True)


def finestre(P):
    J, ver, breve = P.J, P.ver, P.breve
    a, b = P.Finestra("Prova Sinistra", 120, 120, P.VIOLA, SI_ALLARGA="1"), P.Finestra("Prova Destra", 300, 200, P.VERDE, SI_ALLARGA="1")
    J("nuova")
    r = J("finestre", affianca=["Prova Sinistra", "Prova Destra"])
    ver(r["ok"], "affianca due finestre in un colpo solo", breve(r))
    time.sleep(0.5)
    (s, area), (d, _) = _dove("Prova Sinistra"), _dove("Prova Destra")
    x, y, w, h = area
    print("     area:", area, "sinistra:", s, "destra:", d, "\n     dice:", r.get("testo") or r.get("errore"), flush=True)
    ver(_vicino(s, (x, y, w // 2, h)), "quella detta per prima occupa la meta' sinistra", (s, area))
    ver(_vicino(d, (x + w // 2, y, w - w // 2, h)), "l'altra la meta' destra", (d, area))
    ver(r["ok"] and r["testo"].startswith("Fatto"), "e lo dice dopo averlo riletto", breve(r))
    r = J("finestre", porta_davanti="Prova Destra", metti="alto_sinistra")
    time.sleep(0.4)
    ver(r["ok"] and _vicino(_dove("Prova Destra")[0], (x, y, w // 2, h // 2)), "una finestra sola in un angolo", (breve(r), _dove("Prova Destra")))
    r = J("finestre", porta_davanti="Prova Destra", metti="schermo_intero")
    time.sleep(0.6)
    larga = _dove("Prova Destra")[0]
    ver(r["ok"] and larga[2] >= w * 0.95 and larga[3] >= h * 0.9, "a tutto schermo", (breve(r), larga))
    r = J("finestre", affianca=["Prova Destra", "Prova Sinistra"])   # quella a tutto schermo deve prima tornare normale
    time.sleep(0.5)
    ver(r["ok"] and _vicino(_dove("Prova Destra")[0], (x, y, w // 2, h)), "anche una che era a tutto schermo", (breve(r), _dove("Prova Destra")))
    r = J("finestre", porta_davanti="Prova Sinistra", metti="icona")
    time.sleep(0.6)
    r2 = J("finestre")
    ver(r["ok"] and "Prova Sinistra" in str(r2), "ridotta a icona, e nell'elenco c'e' ancora", (breve(r), breve(r2)))
    r = J("finestre", affianca=["Prova Sinistra", "Prova Destra"])
    time.sleep(0.5)
    ver(r["ok"] and _vicino(_dove("Prova Sinistra")[0], (x, y, w // 2, h)), "una ridotta a icona torna fuori e va al suo posto", (breve(r), _dove("Prova Sinistra")))
    c = P.Finestra("Prova Terza", 400, 260, P.VIOLA)
    J("finestre", porta_davanti="Prova Terza", metti="icona")
    time.sleep(0.6)
    r = J("chiudi", cosa="Prova Terza")
    ver(r["ok"] and r["esito"] == "chiuso" and _uscita(c), "chiude per nome anche una finestra ridotta a icona", (breve(r), c.p.poll()))
    c.chiudi()
    J("finestre", porta_davanti="Prova Sinistra", metti="icona")
    c = P.Finestra("Prova Quarta", 400, 260, P.VIOLA)   # «chiudi tutte le finestre tranne…», una in vista e una ridotta
    r = J("chiudi", cosa="tutte le finestre", tranne=["prova destra"])
    time.sleep(0.6)
    r2 = J("finestre")
    ver(r["ok"] and r["esito"] == "chiuso" and "Prova Destra" in str(r2) and _uscita(a) and _uscita(c) and b.p.poll() is None, "chiude tutte le finestre tranne quella detta, anche ridotte",
        (breve(r), breve(r2), a.p.poll(), b.p.poll(), c.p.poll()))
    print("     dice:", r.get("testo") or r.get("errore"), flush=True)
    a.chiudi(), b.chiudi(), c.chiudi()
    if SU_WINDOWS:   # due programmi chiusi: li apre lui, anche se questo Windows e' in inglese
        r = J("finestre", affianca=["Blocco note", "Calcolatrice"])
        time.sleep(0.6)
        print("     dice:", r.get("testo") or r.get("errore"), flush=True)
        try:
            s, d = _dove("Notepad")[0], _dove("Calculator")[0]
        except IndexError:
            s = d = (0, 0, 0, 0)
        ver(r["ok"] and _vicino(s, (x, y, w // 2, h)), "blocco note a sinistra, aperto da lui", (breve(r), s, area))
        ver(r["ok"] and abs(d[0] - (x + w // 2)) < 16, "calcolatrice a destra", (breve(r), d, area))
        J("chiudi", cosa="Blocco note", senza_salvare=True), J("chiudi", cosa="Calcolatrice")
        _avvisi(P)
        _clic_perso(P)
        _intrusa(P)
    J("fine")


def _file(P, azione, **a):
    from app import pc_strumenti
    inizio = time.time()
    r = pc_strumenti.esegui("file_pc", {"azione": azione, "chat": "uno", "titolo": "Chat uno", **a})
    P.TEMPI.setdefault(f"file {azione}", []).append(time.time() - inizio)
    return r


def _vere():
    from app import file_pc
    if not SU_WINDOWS:   # Linux e i Mac Intel qui sono dei server: le cartelle di una persona non le hanno
        for n in ("Desktop", "Downloads", "Documents", "Pictures"):
            (Path.home() / n).mkdir(exist_ok=True)
    return {k: Path(v) for k, v in file_pc.cartelle().items()}


def file(P):
    ver, breve, vere = P.ver, P.breve, _vere()
    print("     cartelle:", {k: str(v) for k, v in vere.items()}, flush=True)
    scarico, scrivania = vere["download"], vere["desktop"]
    for d in (scarico, scrivania):
        d.mkdir(parents=True, exist_ok=True)
    for n in ("Prova fattura luglio.pdf", "Prova fattura agosto.pdf", "Prova fattura settembre.pdf"):
        (scarico / n).write_bytes(b"%PDF-1.4 prova " + n.encode())
    r = _file(P, "elenca", cartella="Download", cerca="Prova fattura*")
    ver(r["ok"] and r["testo"].count("Prova fattura") >= 3, "elenca i Download", breve(r))
    r = _file(P, "sposta", cartella="Download", file=["Prova fattura*.pdf"], **{"in": "Desktop/Prova Fatture"})
    nuovi = sorted(p.name for p in (scrivania / "Prova Fatture").glob("*"))
    ver(r["ok"] and len(nuovi) == 3 and not list(scarico.glob("Prova fattura*")), "sposta tre file in una cartella nuova sul desktop", (breve(r), nuovi))
    r = _file(P, "rinomina", cartella="Desktop/Prova Fatture", file=["*.pdf"], nomi=["Ricevuta {n}"], ordina="nome")
    nuovi = sorted(p.name for p in (scrivania / "Prova Fatture").glob("*"))
    ver(r["ok"] and nuovi == ["Ricevuta 1.pdf", "Ricevuta 2.pdf", "Ricevuta 3.pdf"], "li rinomina numerati", (breve(r), nuovi))
    r = _file(P, "comprimi", file=["Desktop/Prova Fatture"], **{"in": "Desktop/prova.zip"})
    z = scrivania / "prova.zip"
    ver(r["ok"] and z.is_file() and len([n for n in zipfile.ZipFile(z).namelist() if n.endswith(".pdf")]) == 3, "li comprime", breve(r))
    r = _file(P, "cerca", cerca="ricevuta 2")
    ver(r["ok"] and "Ricevuta 2.pdf" in r["testo"], "ritrova un file da due parole del nome", breve(r))
    r = _file(P, "annulla"), _file(P, "annulla")
    nuovi = sorted(p.name for p in (scrivania / "Prova Fatture").glob("*"))
    ver(nuovi and "Prova fattura agosto.pdf" in nuovi, "e torna indietro", ([breve(x) for x in r], nuovi))
    r = _file(P, "scrivi", file=["Desktop/prova appunti.txt"], testo="Verdolini, 118, 1.250,00 €")
    ver(r["ok"] and (scrivania / "prova appunti.txt").read_text(encoding="utf-8-sig").startswith("Verdolini"), "scrive un file di testo", breve(r))


def _nel_cestino(nome):
    """Quante cose con quel nome ci sono nel cestino vero, chiesto al sistema."""
    if SU_WINDOWS:
        t = _riga("powershell", "-NoProfile", "-Command", "(New-Object -ComObject Shell.Application).Namespace(10).Items() | ForEach-Object { $_.Name + '|' + $_.Path }")
        return sum(Path(nome).stem in r for r in t.splitlines()), t[:300]
    if SU_MAC:
        t = _riga("osascript", "-e", 'tell application "Finder" to get name of every item of trash')
        return t.count(Path(nome).stem), t[:300]
    d = Path.home() / ".local/share/Trash/files"
    return len(list(d.glob(Path(nome).stem + "*"))) if d.is_dir() else 0, str(d)


def cestino(P):
    ver, breve, scrivania = P.ver, P.breve, _vere()["desktop"]
    p = scrivania / "prova da buttare.txt"
    p.write_text("ciao", encoding="utf-8")
    r = _file(P, "cestina", file=["Desktop/prova da buttare.txt"], prova=True)
    ver(r["ok"] and r.get("prova") and p.exists(), "prima di buttare fa vedere che cosa", breve(r))
    r = _file(P, "cestina", file=["Desktop/prova da buttare.txt"])
    quanti, t = _nel_cestino(p.name)
    ver(r["ok"] and not p.exists(), "lo toglie dal desktop", breve(r))
    ver(quanti >= 1, "e sta davvero nel cestino, da cui si recupera", (breve(r), quanti, t))
    # E si riprende (25/12/2026): «ho buttato per sbaglio la ricetta, rimettila al suo posto»
    inizio = time.time()
    r = _file(P, "elenca", cartella="Cestino")
    ver(r["ok"] and "prova da buttare" in str(r), f"dice che cosa c'e' nel Cestino ({time.time() - inizio:.1f} s)", breve(r))
    r = _file(P, "cerca", cerca="prova da buttare")
    ver("NEL CESTINO" in str(r) and "ripristina" in str(r), "chi la cerca nelle cartelle si sente dire che e' nel Cestino", breve(r))
    r = _file(P, "ripristina", file=["prova da buttare"])
    ver(r["ok"] and p.is_file() and p.read_text(encoding="utf-8") == "ciao", "la riprende, e torna sul desktop", (breve(r), p.exists()))
    ver(_nel_cestino(p.name)[0] < quanti, "e nel Cestino non c'e' piu'", _nel_cestino(p.name))
    print("     dice:", str(r.get("testo") or r.get("errore"))[:260], flush=True)
    r = _file(P, "cestina", file=["Desktop/prova da buttare.txt"]), _file(P, "annulla")
    ver(r[1]["ok"] and p.is_file(), "buttata e «annulla»: torna", [breve(x) for x in r])
    _file(P, "cestina", file=["Desktop/prova da buttare.txt"])
    p.write_text("quella nuova", encoding="utf-8")
    r = _file(P, "ripristina", file=["prova da buttare.txt"])
    ver(p.read_text(encoding="utf-8") == "quella nuova", "se li' intanto ce n'e' un'altra non la copre", breve(r))
    r = _file(P, "ripristina", file=["una cosa mai buttata"])
    ver(not r["ok"], "quella che non c'e' non passa per ripresa", breve(r))
    for x in scrivania.glob("prova da buttare*"):
        x.unlink()
    # Buttata dall'utente, non da Jack, da una cartella dentro alla scrivania: torna li' (sul Mac da dove veniva lo scrive il Finder, e non subito)
    d = scrivania / "Ricette prova"
    d.mkdir(exist_ok=True)
    q = d / "lasagne prova.txt"
    q.write_text("ragu'", encoding="utf-8")
    if SU_WINDOWS:
        _riga("powershell", "-NoProfile", "-Command", "Add-Type -AssemblyName Microsoft.VisualBasic; [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile('" + str(q) + "', 'OnlyErrorDialogs', 'SendToRecycleBin')")
    elif SU_MAC:
        _riga("osascript", "-e", f'tell application "Finder" to delete (POSIX file "{q}" as alias)')
    else:
        _riga(*(("gio", "trash", str(q)) if shutil.which("gio") else ("kioclient", "--noninteractive", "move", str(q), "trash:/")))
    ver(not q.exists(), "(buttata a mano)", q)
    from app import cestino as C
    inizio, v = time.time(), None
    while time.time() - inizio < (40 if SU_MAC else 1):
        v = next((v for v in C.voci()[0] if "lasagne prova" in v["n"]), None)
        if v and v["p"]:
            break
        time.sleep(1)
    print(f"     da dove veniva: {v and v['p']} (si sa dopo {time.time() - inizio:.0f} s; nel Cestino si chiama {v and v['qui']})", flush=True)
    r = _file(P, "ripristina", file=["ricetta delle lasagne prova"]) if not v else _file(P, "ripristina", file=["lasagne prova"])
    print("     dice:", str(r.get("testo") or r.get("errore"))[:260], flush=True)
    ver(r["ok"] and (q.is_file() or bool(v) and not v["p"] and (scrivania / q.name).is_file() and "non si sa" in str(r)), "quella buttata dall'utente torna dov'era, o dice che non si sa", (breve(r), v))
    (scrivania / q.name).unlink(missing_ok=True)
    shutil.rmtree(d, ignore_errors=True)


def avvio(P):
    """«Quando accendo il computer si apre sempre Note Verdolini, non voglio piu'»: il programma resta, non parte da solo. A giudicare e' il sistema (25/12/2026)."""
    ver, breve, nome = P.ver, P.breve, "Note Verdolini Prova"
    if SU_WINDOWS:
        _riga("reg", "add", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run", "/v", nome, "/t", "REG_SZ", "/d", "notepad.exe /avvio", "/f")

        def parte():   # e' qui che lo guarda Gestione attivita': pari parte, dispari no
            t = _riga("reg", "query", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run", "/v", nome)
            m = re.search(r"REG_BINARY\s+([0-9A-Fa-f]{2})", t)
            return not m or int(m[1], 16) % 2 == 0

        def c_e():
            return "notepad.exe /avvio" in _riga("reg", "query", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run", "/v", nome)
    elif SU_MAC:
        import plistlib
        f = Path.home() / "Library/LaunchAgents/it.verdolini.noteprova.plist"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(plistlib.dumps({"Label": "it.verdolini.noteprova", "ProgramArguments": [f"/Applications/{nome}.app/Contents/MacOS/note"], "RunAtLoad": True}))

        def parte():
            return not re.search(r'"it\.verdolini\.noteprova" => (?:true|disabled)', _riga("launchctl", "print-disabled", f"gui/{os.getuid()}"))
        c_e = f.is_file
    else:
        f = Path.home() / ".config/autostart/note-verdolini-prova.desktop"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(f"[Desktop Entry]\nType=Application\nName={nome}\nExec=xterm\n", encoding="utf-8")

        def parte():
            return not re.search(r"(?m)^(?:Hidden=true|X-GNOME-Autostart-enabled=false)", f.read_text(encoding="utf-8"))
        c_e = f.is_file
    inizio = time.time()
    r = _sistema(P, "avvio")
    ver(r["ok"] and nome in str(r), f"dice chi parte da solo ({time.time() - inizio:.1f} s)", breve(r))
    print("     dice:", str(r.get("testo") or r.get("errore"))[:300], flush=True)
    r = _sistema(P, "avvio", f"togli {nome}")
    ver(r["ok"] and not parte() and c_e() and "non parte da solo" in str(r), "spento: non parte piu', e il programma resta", (breve(r), parte(), c_e()))
    ver("gia'" in str(_sistema(P, "avvio", f"togli {nome}")).lower(), "e se e' gia' spento lo dice")
    r = _sistema(P, "avvio", f"metti {nome}")
    ver(r["ok"] and parte(), "e si riaccende", (breve(r), parte()))
    ver("NON FATTO" in str(_sistema(P, "avvio", "togli Programma Mai Visto")), "uno che non c'e' non passa per spento")
    ver("NON FATTO" in str(r := _sistema(P, "avvio", "togli Notes Verdoline")) and parte(), "e un nome che gli somiglia soltanto non lo spegne", breve(r))
    if SU_WINDOWS:
        _riga("reg", "delete", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run", "/v", nome, "/f")
    else:
        f.unlink(missing_ok=True)
    # «Fai partire l'agenda quando accendo il computer»: fra quelli che partono da soli non c'e', e ci va la sua icona. A giudicare e' il posto dove la guarda il sistema.
    nuovo = "Dictionary" if SU_MAC else "Agenda Prova Verdolini"
    if SU_WINDOWS:
        menu, solo = (Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs" / x for x in (f"{nuovo}.lnk", f"Startup/{nuovo}.lnk"))
        _riga("powershell", "-NoProfile", "-Command", f"$l = (New-Object -ComObject WScript.Shell).CreateShortcut('{menu}'); $l.TargetPath = \"$env:windir\\notepad.exe\"; $l.Save()")

        def aggiunto():
            t = _riga("reg", "query", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\StartupFolder", "/v", solo.name)
            m = re.search(r"REG_BINARY\s+([0-9A-Fa-f]{2})", t)
            return solo.is_file() and (not m or int(m[1], 16) % 2 == 0)
    elif SU_MAC:
        def aggiunto():
            return nuovo in _riga("osascript", "-e", 'tell application "System Events" to get the name of every login item')
    else:
        menu, solo = (Path.home() / x / "agenda-prova-verdolini.desktop" for x in (".local/share/applications", ".config/autostart"))
        menu.parent.mkdir(parents=True, exist_ok=True)
        menu.write_text(f"[Desktop Entry]\nType=Application\nName={nuovo}\nExec=xterm\n", encoding="utf-8")

        def aggiunto():
            return solo.is_file() and not re.search(r"(?m)^(?:Hidden=true|X-GNOME-Autostart-enabled=false)", solo.read_text(encoding="utf-8"))
    ver(not aggiunto(), "prima non parte da solo")
    r = _sistema(P, "avvio", f"metti {nuovo}")
    ver(r["ok"] and aggiunto() and nuovo in str(r), "«fai partire l'agenda all'accensione»: la aggiunge, con la sua icona", (breve(r), aggiunto()))
    r = _sistema(P, "avvio", f"togli {nuovo}")
    ver(r["ok"] and not aggiunto(), "e si toglie", (breve(r), aggiunto()))
    if not SU_MAC:
        menu.unlink(missing_ok=True), solo.unlink(missing_ok=True)


def _se_non_c_e_linux(P, davanti, azione, **a):
    """Su certi PC di GitHub la finestra di Linux (wsl.exe) si apre da sola: se compare proprio li' davanti Jack si rifiuta, ed e' giusto. Si aspetta che la prova l'abbia chiusa e si riprova una volta."""
    r = P.J(azione, **a)
    if SU_WINDOWS and not r["ok"] and "wsl.exe" in str(r):
        print("     davanti c'era la finestra di Linux, si riprova:", str(P.breve(r))[:200], flush=True)
        time.sleep(3)
        P.J("finestre", porta_davanti=davanti)
        P.J("elementi")
        r = P.J(azione, **a)
    return r


def _nel_foglio() -> str:
    from app import elementi
    return " ".join(str(elementi.testo_col_cursore() or "").split())


def appunti_di_ieri(P):
    """Il Blocco note di Windows 11 riapre da solo gli appunti dell'altra volta, e se il file di ieri non c'e' piu' mette davanti un avviso (25/12/2026): la spesa finiva in coda agli appunti, o
    premeva l'«OK» dell'avviso e si perdeva."""
    ver, breve, J, doc = P.ver, P.breve, P.J, _vere()["documenti"]
    from app import elementi
    via = lambda *k: subprocess.run(["taskkill", *k, "/im", "notepad.exe"], capture_output=True)  # noqa: E731
    via("/f")
    J("nuova")
    J("apri", cosa="blocco note")
    _se_non_c_e_linux(P, "Notepad", "scrivi_testo", testo="appunto di ieri: chiamare Anna")
    via()   # come la X
    time.sleep(2.0)
    J("nuova")
    J("apri", cosa="blocco note")
    di_ieri = "chiamare Anna" in _nel_foglio()
    print("     riapre gli appunti di ieri:", di_ieri, flush=True)
    r = _se_non_c_e_linux(P, "Notepad", "scrivi_testo", testo="latte, pane", sostituisci=True, foglio_nuovo=True)
    ver(r["ok"] and _nel_foglio() == "latte, pane" and ("foglio nuovo" in str(r)) == di_ieri, "la spesa va in un foglio suo, e gli appunti di ieri restano", (breve(r), _nel_foglio()))
    via("/f")
    # il file di ieri non c'e' piu'
    doc.mkdir(parents=True, exist_ok=True)
    p = doc / "elenco di ieri.txt"
    p.write_text("roba di ieri", encoding="utf-8")
    subprocess.Popen(["notepad.exe", str(p)])
    time.sleep(3.0)
    via("/f")
    time.sleep(0.7)
    p.unlink()
    J("nuova")
    J("apri", cosa="blocco note")
    avviso = elementi.avviso_col_cursore()
    print("     avviso davanti:", (avviso or {}).get("testi"), flush=True)
    r = _se_non_c_e_linux(P, "Notepad", "scrivi_testo", testo="uova, burro", foglio_nuovo=True)
    ver(r["ok"] and _nel_foglio() == "uova, burro" and ("l'ho chiuso" in str(r)) == bool(avviso), "davanti c'e' l'avviso che il file non si trova: lo chiude, lo dice, e scrive", (breve(r), _nel_foglio()))
    J("premi_tasti", tasti="ctrl+w" if avviso or di_ieri else "alt+f4")   # adesso chiede se salvare
    time.sleep(0.5)
    r = J("scrivi_testo", testo="si no")
    ver(not r["ok"] and "NON SCRITTO niente" in str(r) and elementi.avviso_col_cursore(), "sulla domanda «Salvare?» non si scrive: lo spazio premerebbe il pulsante", breve(r))
    via("/f")


def testo_aperto(P):
    """«Nel blocco note ho aperto la lista: metti Russo al posto di Rossi dappertutto e salva». A giudicare e' il file riletto dal disco (25/12/2026)."""
    ver, breve, J, doc, capo = P.ver, P.breve, P.J, _vere()["documenti"], "\r\n" if SU_WINDOWS else "\n"
    doc.mkdir(parents=True, exist_ok=True)
    p, prima = doc / "invitati prova.txt", capo.join(["Invitati", "Mario Rossi", "Anna Rossi", "Gino Rossini, con Rossi", "Tavolo 4: così è 😀", ""])
    p.write_bytes(prima.encode("utf-8"))
    voluto = prima.replace("Mario Rossi", "Mario Russo").replace("Anna Rossi", "Anna Russo").replace("con Rossi", "con Russo")
    chi = ["notepad"] if SU_WINDOWS else ["open", "-a", "TextEdit"] if SU_MAC else [next((x for x in ("mousepad", "gnome-text-editor", "kwrite", "gedit") if shutil.which(x)), "xdg-open")]
    aperto = subprocess.Popen([*chi, str(p)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    J("nuova")
    for _ in range(60):
        time.sleep(0.25)
        if "invitati prova" in str(J("finestre")):
            break
    time.sleep(1.0)
    altra = P.Finestra("Prova Davanti", 300, 200, P.VERDE)   # davanti ce n'e' un'altra: la sua la trova da solo
    time.sleep(0.5)
    print("     finestre:", str(J("finestre").get("testo"))[:300].replace("\n", " "), flush=True)
    if SU_WINDOWS:
        subprocess.run(["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value 'la mia nota copiata'"], capture_output=True, timeout=30)
    elif SU_MAC:
        subprocess.run(["pbcopy"], input="la mia nota copiata", text=True, timeout=10)
    inizio = time.time()
    r = J("scrivi_testo", finestra="invitati prova", al_posto_di="Rossi", testo="Russo", salva=True)
    quanto = time.time() - inizio
    for _ in range(20):
        if p.read_bytes() != prima.encode("utf-8"):
            break
        time.sleep(0.1)
    ora = p.read_bytes().decode("utf-8-sig")
    print(f"     dice ({quanto:.1f} s):", str(r.get("testo") or r.get("errore"))[:520], flush=True)
    ver(r["ok"] and ora == voluto, f"cambiata dappertutto, solo la parola intera, e salvata ({quanto:.1f} s)", (breve(r), ora))
    ver("CAMBIATO" in str(r) and "3 volte" in str(r), "e dice quante volte", breve(r))
    if SU_WINDOWS or SU_MAC:
        copiato = _riga("powershell", "-NoProfile", "-Command", "Get-Clipboard") if SU_WINDOWS else _riga("pbpaste")
        ver(copiato == "la mia nota copiata", "quello che l'utente aveva copiato c'e' ancora", copiato[:200])
    # Due righe in piu' in fondo, anche se il file finisce senza «a capo», e il cursore di un file appena aperto e' in cima
    J("finestre", porta_davanti="invitati prova")
    for in_piu in ("Ada Verdolini", "Ugo Verdolini"):
        visto = str(J("elementi").get("testo"))
        m = re.search(r"(?m)^(\d+)\. [^:\n]{3,40}: (.*?) ?\(contiene «Invitati", visto)
        r = _se_non_c_e_linux(P, "invitati prova", "scrivi_testo", testo=in_piu, **({"numero": int(m[1]), "nome": "" if "senza nome" in m[2] else m[2]} if m else {}))
        print(f"     in quale campo: {m[0][:120] if m else 'non trovato: ' + visto[:400]}".replace("\n", " "), flush=True)
    salvato = _se_non_c_e_linux(P, "invitati prova", "premi_tasti", tasti="ctrl+s")
    print("     ctrl+s:", str(breve(salvato))[:300].replace("\n", " "), flush=True)
    for _ in range(30):
        if "Ugo" in p.read_text(encoding="utf-8-sig", errors="replace"):
            break
        time.sleep(0.1)
    ora = p.read_bytes().decode("utf-8-sig")
    ver(ora.replace("\r\n", "\n").rstrip("\n") == voluto.replace("\r\n", "\n").rstrip("\n") + "\nAda Verdolini\nUgo Verdolini", "quello che si aggiunge va in fondo, ognuno sulla sua riga", (breve(r), ora[-120:], visto[:400]))
    r = J("scrivi_testo", finestra="invitati prova", al_posto_di="Bianchi", testo="Neri", salva=True)
    ver(not r["ok"] and "non c'e'" in str(r) and p.read_bytes().decode("utf-8-sig") == ora, "una parola che non c'e': lo dice e non tocca niente", breve(r))
    r = J("scrivi_testo", finestra="una finestra mai aperta", al_posto_di="Russo", testo="Neri")
    ver("CAMBIATO" not in str(r).replace("NON CAMBIATO", ""), "una finestra che non c'e': non scrive altrove", breve(r))
    # Una cosa nuova, e nel programma c'e' gia' un testo suo: un foglio bianco (ctrl+n), e il suo resta com'e'
    J("finestre", porta_davanti="invitati prova")
    J("elementi")
    r = _se_non_c_e_linux(P, "invitati prova", "scrivi_testo", testo="latte, pane", foglio_nuovo=True)
    ver(r["ok"] and "foglio nuovo" in str(r) and _nel_foglio().lower() == "latte, pane" and p.read_bytes().decode("utf-8-sig") == ora, "una cosa nuova va in un foglio nuovo, non in coda al testo che c'e'", (breve(r), _nel_foglio()))
    altra.chiudi()
    if SU_MAC:   # un testo coi grassetti non si rimette: li perderebbe
        q = doc / "relazione prova.rtf"
        q.write_text(r"{\rtf1\ansi Il signor {\b Rossi} arriva domani.}", encoding="ascii")
        com_era = q.read_bytes()
        subprocess.run(["open", "-a", "TextEdit", str(q)], timeout=20)
        time.sleep(2.5)
        r = J("scrivi_testo", finestra="relazione prova", al_posto_di="Rossi", testo="Russo", salva=True)
        ver(not r["ok"] and "Trova e sostituisci" in str(r) and q.read_bytes() == com_era, "un testo coi grassetti non lo tocca, e dice come si fa", breve(r))
        subprocess.run(["pkill", "-x", "TextEdit"], capture_output=True)
        q.unlink(missing_ok=True)
    elif SU_WINDOWS:
        subprocess.run(["taskkill", "/f", "/im", "notepad.exe"], capture_output=True)
    else:
        subprocess.run(["pkill", "-f", chi[0]], capture_output=True)
    aperto.poll()
    p.unlink(missing_ok=True)


def salva_di_scatto(P):
    """«ctrl+s» premuto di scatto, come se il computer fosse lentissimo: nel Blocco note nuovo una volta su quindici diventa una «s» nel documento, e non salva (26/12/2026, windows-11-arm). Jack se ne deve
    accorgere, toglierla e salvare davvero. A giudicare e' il file riletto dal disco."""
    from app import pc_schermo as S, tastiera as T
    ver, breve, J, doc = P.ver, P.breve, P.J, _vere()["documenti"]
    doc.mkdir(parents=True, exist_ok=True)
    p = doc / "scatto prova.txt"
    p.write_bytes(b"Inizio")
    subprocess.Popen(["notepad", str(p)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    J("nuova")
    for _ in range(60):
        time.sleep(0.25)
        if "scatto prova" in str(J("finestre")):
            break
    time.sleep(1.0)
    J("finestre", porta_davanti="scatto prova")
    J("elementi")
    vero, tenuti, riparate, male, scritto, brutte = S._lettera_al_posto, (T.TENUTO, T.TENUTO_LI), 0, [], "", 0
    def nel_file():
        """Le righe scritte da Jack, com'e' il file sul disco: finiscono dov'e' il cursore (all'inizio, in un documento appena aperto), una attaccata all'altra."""
        return p.read_bytes().decode("utf-8-sig").replace("\r", "").replace("\n", "").replace("Inizio", "", 1)
    def conta(*a):
        nonlocal riparate
        esito = vero(*a)
        riparate += esito
        return esito
    S._lettera_al_posto, inizio = conta, time.time()
    T.TENUTO = T.TENUTO_LI = 0.0
    try:
        for i in range(25):
            if time.time() - inizio > 100:
                break
            r = J("scrivi_testo", testo=f"riga {i}")
            scritto += f"riga {i}"
            r = J("premi_tasti", tasti="ctrl+s")
            for _ in range(30):
                if (ora := nel_file()) == scritto:
                    break
                time.sleep(0.1)
            if ora != scritto:
                if not r["ok"] and "NON PREMUTO" in str(r) or "NON risulta salvato" in str(r):   # non c'e' riuscito, ma lo dice
                    brutte += 1
                male.append((i, breve(r), ora[-60:]))
                scritto = ora if len(ora) > len(scritto) else scritto
    finally:
        S._lettera_al_posto, (T.TENUTO, T.TENUTO_LI) = vero, tenuti
    print(f"     premuto di scatto {i + 1} volte in {time.time() - inizio:.0f} s: {riparate} lettere scappate e riparate, {len(male)} non salvate, di cui dette {brutte}", str(male)[:700].replace("\n", " "), flush=True)
    ver(not [m for m in male if m] or len(male) == brutte, "«ctrl+s» preso per una «s»: la toglie e salva, o dice che non ha salvato", male)
    ver(len(male) <= 1, "e quasi sempre salva davvero", male)
    subprocess.run(["taskkill", "/f", "/im", "notepad.exe"], capture_output=True)
    p.unlink(missing_ok=True)


def aggiunta(P):
    """Due parole in piu' in un campo gia' pieno vanno in fondo, non in mezzo alla frase dov'e' caduto il clic (25/12/2026). A giudicare e' il programma."""
    ver, breve, J = P.ver, P.breve, P.J
    f = P.Finestra("Prova Aggiunta", 90, 90, P.VERDE, "modulo")
    J("nuova")
    J("guarda")
    prima, dopo = "Cliente dal 2019, preferisce essere chiamato la mattina presto", " oppure la sera dopo cena"
    r = J("scrivi_testo", nome="Nome", testo=prima)
    ver(_ultimo(f, "testo", prima) == prima, "scrive una frase lunga in un campo", (breve(r), _ultimo(f, "testo", prima, 0.1)))
    r = J("clicca_elemento", nome="Email")
    r = J("scrivi_testo", nome="Nome", testo=dopo)
    ver(_ultimo(f, "testo", prima + dopo) == prima + dopo, "e quello che aggiunge va in fondo", (breve(r), _ultimo(f, "testo", prima + dopo, 0.1)))
    r = J("scrivi_testo", nome="Nome", testo="Piero Serra", sostituisci=True)
    ver(_ultimo(f, "testo", "Piero Serra") == "Piero Serra", "e quando va sostituito resta solo quello nuovo", (breve(r), _ultimo(f, "testo", "Piero Serra", 0.1)))
    r = _se_non_c_e_linux(P, "Prova Aggiunta", "clicca_elemento", nome="Email")
    r = _se_non_c_e_linux(P, "Prova Aggiunta", "scrivi_testo", nome="Nome", testo="Verdolini")
    ver(_ultimo(f, "testo", "Piero Serra Verdolini") == "Piero Serra Verdolini", "una parola in piu' non si attacca a quella di prima", (breve(r), _ultimo(f, "testo", "Piero Serra Verdolini", 0.1)))
    f.chiudi()


def mestieri(P):
    """Una parola cambiata dentro a un documento, i doppioni veri nel cestino, una cartella per ogni anno (24/12/2026)."""
    ver, breve, vere = P.ver, P.breve, _vere()
    doc = vere["documenti"] / "Prova mestieri"
    doc.mkdir(parents=True, exist_ok=True)
    lettera, prima = doc / "lettera affitto.txt", "Il canone è di 480 euro, il deposito di 1.480 euro.\r\n".encode()
    lettera.write_bytes(prima)
    r = _file(P, "cambia_testo", file=["Documenti/Prova mestieri/lettera affitto.txt"], cerca="480 euro", testo="510 euro")
    ver(r["ok"] and lettera.read_bytes() == prima.replace(b"di 480", b"di 510"), "cambia un importo dentro a una lettera, e il resto resta byte per byte", (breve(r), lettera.read_bytes()))
    r = _file(P, "annulla")
    ver(r["ok"] and lettera.read_bytes() == prima, "e la rimette com'era", breve(r))
    W = '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Affitto: 48</w:t></w:r><w:r><w:rPr><w:b/></w:rPr><w:t>0 euro al mese</w:t></w:r></w:p></w:body></w:document>'
    with zipfile.ZipFile(doc / "contratto.docx", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="xml" ContentType="application/xml"/></Types>')
        z.writestr("word/document.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + W)
    r = _file(P, "cambia_testo", file=["contratto.docx"], cartella="Documenti/Prova mestieri", cerca="480 euro", testo="510 euro")
    dentro = re.sub(r"<[^>]+>", "", zipfile.ZipFile(doc / "contratto.docx").read("word/document.xml").decode("utf-8"))
    ver(r["ok"] and dentro.endswith("Affitto: 510 euro al mese"), "anche dentro a un documento Word", (breve(r), dentro))
    foto = vere["immagini"] / "Prova doppie"
    foto.mkdir(parents=True, exist_ok=True)
    for n, che in (("lago.jpg", b"L" * 5000), ("lago (1).jpg", b"L" * 5000), ("monte (1).jpg", b"M" * 5000), ("mare.jpg", b"A" * 5000), ("tramonto.jpg", b"A" * 5000)):
        (foto / n).write_bytes(che)
        time.sleep(0.02)
    r = _file(P, "cestina", cartella="Immagini/Prova doppie", file=["doppioni"])
    ver(r["ok"] and sorted(p.name for p in foto.iterdir() if not p.name.startswith(".")) == ["lago.jpg", "mare.jpg", "monte (1).jpg"], "nel cestino vanno i doppioni veri, non i nomi che somigliano", (breve(r), sorted(p.name for p in foto.iterdir())))
    anni = vere["immagini"] / "Prova anni"
    anni.mkdir(parents=True, exist_ok=True)
    for n, anno in (("a.png", 2023), ("b.png", 2024), ("c.png", 2024), ("IMG-20250811-WA0003.jpg", 2026)):
        (anni / n).write_bytes(n.encode())
        t = time.mktime((anno, 5, 4, 12, 0, 0, 0, 0, -1))
        os.utime(anni / n, (t, t))
    r = _file(P, "sposta", cartella="Immagini/Prova anni", per="anno")
    messe = sorted(p.relative_to(anni).as_posix() for p in anni.rglob("*") if p.is_file())
    ver(r["ok"] and messe == ["2023/a.png", "2024/b.png", "2024/c.png", "2025/IMG-20250811-WA0003.jpg"], "una cartella per ogni anno, con la data vera della foto", (breve(r), messe))
    r = _file(P, "annulla")
    ver(r["ok"] and sorted(p.name for p in anni.iterdir()) == ["IMG-20250811-WA0003.jpg", "a.png", "b.png", "c.png"], "e si torna indietro in un colpo", (breve(r), sorted(p.name for p in anni.iterdir())))
    for d in (doc, foto, anni):
        shutil.rmtree(d, ignore_errors=True)


def stampa(P):
    """Foto e testi in un PDF, senza aprire niente. Su Windows con la stampante «Microsoft Print to PDF», quella vera. Su carta qui non si puo': si guarda che lo dica."""
    ver, breve = P.ver, P.breve
    from PIL import Image
    qui = _vere()["desktop"]
    qui.mkdir(exist_ok=True)
    for n, (nome, misure) in enumerate((("mare prova.jpg", (1600, 900)), ("torre prova.png", (700, 1400)))):
        Image.new("RGB", misure, ((255, 140, 0), (0, 128, 128))[n]).save(qui / nome)
    (qui / "nota prova.txt").write_text("\n".join(f"Riga {i} della nota" for i in range(90)), "utf-8")
    inizio = time.time()
    r = _file(P, "stampa", cartella="Desktop", file=["mare prova.jpg", "torre prova.png", "nota prova.txt"], stampante="pdf", nomi=["insieme prova"], **{"in": "Desktop"})
    quanto, uscito = time.time() - inizio, qui / "insieme prova.pdf"
    ver(r["ok"] and uscito.is_file() and uscito.read_bytes()[:5] == b"%PDF-", f"due foto e una nota in un PDF sul desktop ({quanto:.1f} s)", (breve(r), quanto))
    if uscito.is_file():
        dati = uscito.read_bytes()
        fogli = len(re.findall(rb"/Type\s*/Page(?![s\w])", dati))
        ver(fogli >= 4 or not fogli and len(dati) > 20000, f"coi suoi fogli ({fogli}, {len(dati) // 1000} KB)", (fogli, len(dati)))
    if SU_WINDOWS:
        r = _file(P, "stampa", cartella="Desktop", file=["mare prova.jpg"], stampante="Microsoft Print to PDF", nomi=["foto prova"], **{"in": "Desktop"})
        ver(r["ok"] and (qui / "foto prova.pdf").is_file() and "FATTO" in str(r), "«Microsoft Print to PDF» per nome, senza la sua finestra", breve(r))
        r = P.J("apri", cosa="Microsoft Print to PDF")
        ver(not r["ok"] and "e' una stampante" in str(r) or r["ok"] is False, "e non la prende per un programma", breve(r))
        print("     dice:", str(r)[:300], flush=True)
    r = _file(P, "stampa", cartella="Desktop", file=["mare prova.jpg"], stampante="una che non esiste davvero")
    ver(not r["ok"] and ("stampant" in str(r)), "una stampante che non c'e': lo dice, e non stampa altrove", breve(r))
    for nome in ("mare prova.jpg", "torre prova.png", "nota prova.txt", "insieme prova.pdf", "foto prova.pdf"):
        (qui / nome).unlink(missing_ok=True)


def foto(P):
    """Una foto in un altro formato, piu' piccola, dall'iPhone; e la foto dello schermo salvata in un file («fammi una foto dello schermo e salvala sul desktop», 24/12/2026)."""
    ver, breve, qui = P.ver, P.breve, _vere()["desktop"]
    from PIL import Image
    qui.mkdir(exist_ok=True)
    Image.effect_noise((2400, 1600), 60).convert("RGB").save(qui / "gatto prova.jpg", quality=92)
    r = _file(P, "converti", cartella="Desktop", file=["gatto prova.jpg"], formato="png")
    with Image.open(qui / "gatto prova.png") as im:
        ver(r["ok"] and (im.format, im.size) == ("PNG", (2400, 1600)) and (qui / "gatto prova.jpg").is_file(), "una foto in PNG, e l'originale resta", breve(r))
    r = _file(P, "converti", cartella="Desktop", file=["gatto prova.jpg"], lato=1200, **{"in": "Desktop/Da mandare prova"})
    with Image.open(qui / "Da mandare prova" / "gatto prova.jpg") as im:
        ver(r["ok"] and im.size == (1200, 800), "rimpicciolita per la mail", breve(r))
    r = _file(P, "annulla")
    ver(r["ok"] and not (qui / "Da mandare prova").exists(), "e si annulla", breve(r))
    (qui / "iphone prova.heic").write_bytes(Path(__file__).with_name("foto_iphone.heic").read_bytes())   # girata come le fa un telefono: rossa in alto a destra
    r, q = _file(P, "converti", cartella="Desktop", file=["iphone prova.heic"], formato="jpg"), qui / "iphone prova.jpg"
    if q.is_file():
        with Image.open(q) as im:
            im.load()
            ver(im.size == (120, 160) and im.convert("RGB").getpixel((112, 6))[0] > 180 and im.getexif().get_ifd(0x8769).get(0x9003) == "2025:08:14 18:30:00", "una foto dell'iPhone: dritta, con la data dello scatto",
                (im.size, im.convert("RGB").getpixel((112, 6)), dict(im.getexif().get_ifd(0x8769))))
    else:
        ver("non sa aprire le foto HEIC" in str(r) and not SU_MAC, "una foto dell'iPhone che questo computer non sa aprire: lo dice", breve(r))
    print("     dall'iPhone:", str(breve(r))[:260], flush=True)
    r = P.J("guarda", salva={"in": "Desktop", "nome": "schermo prova"})
    if r["ok"]:
        with Image.open(qui / "schermo prova.png") as im:
            im.load()
            tinte = len(im.convert("L").getcolors(256) or range(300))
            ver(r.get("salvata") and im.width >= r["larghezza"] and (tinte > 3 or _come_lo_schermo(im)), "la foto dello schermo sul desktop, grande com'e'", (im.size, tinte, r["larghezza"], r.get("salvata"), r.get("non_salvata")))
    else:
        print("     qui lo schermo non si fotografa:", str(breve(r))[:200], flush=True)
    for nome in ("gatto prova.jpg", "gatto prova.png", "iphone prova.heic", "iphone prova.jpg", "schermo prova.png"):
        (qui / nome).unlink(missing_ok=True)


def _come_lo_schermo(im) -> bool:
    """La stessa cosa che vede un altro programma che fotografa lo schermo (un desktop vuoto e' tutto di un colore)."""
    try:
        import mss
        from PIL import Image
        with mss.mss() as s:
            x = s.grab(s.monitors[0])
        altra = Image.frombytes("RGB", x.size, x.rgb).resize((160, 90))
    except Exception as exc:  # noqa: BLE001
        print("     (non si puo' confrontare:", type(exc).__name__, str(exc)[:80] + ")", flush=True)
        return False
    due = zip(im.convert("RGB").resize((160, 90)).getdata(), altra.getdata())
    return sum(max(abs(a - b) for a, b in zip(p, q)) <= 24 for p, q in due) >= 160 * 90 * 0.95


def cartelle(P):
    J, ver, breve = P.J, P.ver, P.breve
    if not (SU_WINDOWS or SU_MAC):
        return   # qui non c'e' sempre un gestore di file: lo provano le altre prove
    J("nuova")
    for detto, titolo in (("la cartella Download", r"(?i)download"), ("il cestino", r"(?i)recycle bin|cestino|trash|bin")):
        r = J("apri", cosa=detto)
        r2 = J("finestre")
        ver(r["ok"] and re.search(titolo, str(r2)), f"apre «{detto}»", (breve(r), breve(r2)))
    J("chiudi", cosa="Esplora file" if SU_WINDOWS else "Finder")
    J("fine")


def _testo(r):
    return str(r.get("elementi") or r.get("testo") or r.get("errore") or "")


def _ultimo(f, cosa, voluto=None, secondi=5):
    """L'ultima cosa di quel tipo che il programma dice essere successa davvero."""
    fine = time.time() + secondi
    while time.time() < fine:
        e = f.eventi(cosa)
        if e and (voluto is None or e[-1]["v"] == voluto):
            break
        time.sleep(0.1)
    e = f.eventi(cosa)
    return e[-1]["v"] if e else None


def _davanti(J):
    """Sui Windows usa e getta la finestra di Linux si apre da sola, e ruba il posto al programma: lo si rimette davanti."""
    J("finestre", porta_davanti="Prova Gestionale")
    time.sleep(0.4)


def _esporta(J):
    """Archivio > Esporta elenco..., fino a «Salva con nome». Se nel mezzo si e' aperta un'altra finestra si rifa', una volta."""
    riuscita = None
    for giro in range(2):
        r = J("clicca_elemento", nome="Archivio > Esporta elenco...")
        riuscita = riuscita or (r if r.get("ok") else None)   # se «Salva con nome» era gia' aperta e davanti c'era altro, la seconda volta il menu non si vede: giusto cosi'
        time.sleep(1.5)
        if "File name" in _testo(letto := J("elementi")):
            break
        print("     non e' comparsa «Salva con nome»:", str(r)[:300], "|", _testo(letto)[:200], flush=True)
        _davanti(J)
    return riuscita or r, letto


def gestionale(P):
    """Un gestionale come quelli delle officine: tabella lunga, campo data, menu chiuso, «Salva con nome». Con le due tabelle che usano quasi tutti i programmi di Windows."""
    from app import pc_schermo
    J, ver, breve = P.J, P.ver, P.breve
    if not SU_WINDOWS:
        return
    for come in ("griglia", "lista"):
        f = P.Finestra("Prova Gestionale", 60, 60, P.VERDE, "gestionale", **({"LISTA": "1"} if come == "lista" else {}))
        J("nuova")
        inizio = time.time()
        r = J("elementi")
        quanto, t = time.time() - inizio, _testo(r)
        ver("colonne: Numero | Cliente | Data | Importo" in t and "2026/003 | Rossetti Srl | 04/11/2026 | 30,50" in t, f"{come}: ogni fattura e' una riga, con le sue colonne", breve(r))
        ver("di 300" in t and quanto < 6, f"{come}: di 300 legge quelle in vista, subito ({quanto:.1f} s)", (quanto, breve(r)))
        r = J("elementi", cerca="2026/287")
        ver("2026/287 | " in _testo(r) and "2870,50" in _testo(r), f"{come}: trova una fattura che non si vede", breve(r))
        r = J("clicca_elemento", nome="2026/287")
        ver(r["ok"] and _ultimo(f, "scelta", "2026/287") == "2026/287", f"{come}: e la sceglie, facendo scorrere", (breve(r), f.eventi("scelta")[-2:]))
        if come == "lista":
            f.chiudi()
            continue
        r = J("scrivi_testo", nome="Consegna", testo="3 novembre 2027")
        ver(r["ok"] and _ultimo(f, "data", "2027-11-03") == "2027-11-03", "una data detta a parole nel campo data", (breve(r), f.eventi("data")[-3:]))
        scrivania = _vere()["desktop"]
        scrivania.mkdir(exist_ok=True)
        r = J("elementi", cerca="esporta")
        ver("Archivio > Esporta elenco" in str(r), "trova un comando dentro un menu chiuso", breve(r))
        r, letto = _esporta(J)
        ver(r["ok"] and _ultimo(f, "esporta"), "e lo sceglie", breve(r))
        r = letto
        t = _testo(r)
        ver("«Desktop/nome del file" in t and "File name" in t, "si accorge che e' «Salva con nome» e dice come si va sul desktop", breve(r))
        print("     dice:", t[-600:], flush=True)
        r = J("scrivi_testo", nome="File name", testo="Desktop/fatture prova.csv", invio=True)
        fatto = _ultimo(f, "salvato", secondi=8)
        ver(fatto and Path(fatto) == scrivania / "fatture prova.csv" and Path(fatto).is_file(), "salva proprio sul desktop, col nome giusto", (breve(r), fatto, f.eventi("annullato")))
        ver("SALVATO" in str(r) and "fatture prova" in str(r), "e dice di averlo visto sul disco", breve(r))
        # il file adesso c'e' gia': se l'utente ha detto «sostituiscilo» si risponde Si' da soli, se no la domanda resta li' e la si dice
        _esporta(J)
        r = J("scrivi_testo", nome="File name", testo="Desktop/fatture prova.csv", invio=True, sostituiscilo="fatture prova")
        time.sleep(0.8)
        ver(len(f.eventi("salvato")) == 2 and "sostituito" in _testo(r), "«se c'e' gia', sostituiscilo»: alla domanda di Windows risponde Si' da solo", (len(f.eventi("salvato")), breve(r)))
        _esporta(J)
        r = J("scrivi_testo", nome="File name", testo="Desktop/fatture prova.csv", invio=True)
        time.sleep(0.8)
        ver(len(f.eventi("salvato")) == 2 and "sostituito" not in _testo(r) and re.search(r"(?i)replace|sostitui|esiste|exists", _testo(r)), "se non l'ha detto, la domanda resta li' e Jack la riferisce", (len(f.eventi("salvato")), breve(r)))
        r = J("clicca_elemento", nome="No")
        for _ in range(5):   # su una macchina lenta il primo Esc chiude solo l'elenco dei suggerimenti, e «Salva con nome» resta aperta per tutte le prove dopo
            time.sleep(0.5)
            J("premi_tasti", tasti="esc")
            time.sleep(0.5)
            if "Prova Gestionale" in pc_schermo.finestra_davanti():
                break
        ver(len(f.eventi("salvato")) == 2, "e col «No» il file resta com'era", breve(r))
        inizio = time.time()
        r = J("clicca_elemento", nome="Ricalcola tutto")
        quanto = time.time() - inizio
        ver(_ultimo(f, "ricalcolo") == "comincia" and "non risponde" in str(r) and quanto < 12, f"il programma lavora e non ascolta: lo dice, non resta appeso ({quanto:.1f} s)", (quanto, breve(r)))
        r = J("aspetta", testo="ricalcolato", secondi=25)
        ver(_ultimo(f, "ricalcolo") == "finito" and "ricalcolato" in str(r), f"aspetta che finisca ({time.time() - inizio:.1f} s in tutto)", breve(r))
        _davanti(J)
        r = J("elementi")
        ver("2026/" in _testo(r) and "Consegna" in _testo(r), "e poi lo legge come prima", breve(r))
        scheda_cliente(P, f)
        _davanti(J)
        senza_mouse(P, f)
        f.chiudi()
    J("fine")


def scheda_cliente(P, f):
    """Una scheda che tiene fermo il programma, una tendina che si richiude, un «Salva» rifiutato: dove un'AI vera si era persa (24/12/2026)."""
    J, ver, breve = P.J, P.ver, P.breve
    for _ in range(2):
        r = J("clicca_elemento", nome="Archivio > Nuovo cliente...")
        if _ultimo(f, "scheda", "aperta") == "aperta":
            break
        print("     la scheda non si e' aperta:", breve(r), flush=True)
        _davanti(J)
    time.sleep(0.8)
    r = J("finestre", porta_davanti="Prova Gestionale")
    ver("aspetta «Scheda cliente»" in _testo(r), "il programma aspetta una sua scheda: davanti ci va quella, e lo dice", breve(r))
    r = J("clicca_elemento", nome="Salva")
    t = _testo(r)
    ver(f.eventi("rifiutato") and "ha risposto «Il nome non va lasciato vuoto: campo obbligatorio.»" in t and "Aveva solo «OK»" in t, "«Salva» rifiutato: arriva la risposta del programma, con le sue parole", (len(f.eventi("rifiutato")), t[:900]))
    ver("Nome" in t.split("Adesso, finestra")[-1] and "Salva" in t.split("Adesso, finestra")[-1], "l'avviso con solo «OK» l'ha gia' chiuso, e davanti c'e' di nuovo la scheda", t[-900:])
    ver("(si sceglie tra: Latina, Fondi, Sabaudia, Terracina)" in t, "il menu chiuso dice le sue voci", t[-900:])
    if "Aveva solo «OK»" not in t:
        J("clicca_elemento", nome="OK")
    time.sleep(0.4)
    r = J("clicca_elemento", nome="Paese")
    ver("Sabaudia" in _testo(r), "aperta la tendina, si vedono le voci", breve(r))
    chiusa = J("premi_tasti", tasti="esc")
    time.sleep(0.4)
    r = J("clicca_elemento", nome="Sabaudia")
    ver(r["ok"], "la tendina si era richiusa: la voce la sceglie lo stesso", (breve(r), breve(chiusa)))
    J("scrivi_testo", nome="Nome", testo="Mario Verdolini")
    r = J("clicca_elemento", nome="Salva")
    ver(_ultimo(f, "cliente") == "Mario Verdolini|Sabaudia" and _ultimo(f, "scheda", "chiusa") == "chiusa", "salvato, col nome e il paese giusti", (f.eventi("cliente"), breve(r)))


def senza_mouse(P, f):
    """Il gestionale sta dietro e l'utente lavora in un'altra finestra: si preme da dentro, anche quello che apre una domanda (un programma .NET restava appeso, e Jack con lui)."""
    J, ver, breve = P.J, P.ver, P.breve
    davanti = P.Finestra("Prova Davanti", 420, 260, P.VERDE, "disegnata")
    gia = len(davanti.eventi("premuto"))

    def fai(**a):
        inizio = time.time()
        r = J("finestra_usa", finestra="Prova Gestionale", **a)
        return r, time.time() - inizio
    r = J("finestra_leggi", finestra="Prova Gestionale")
    ver(r["ok"] and "Controlla" in _testo(r), "legge il gestionale che sta dietro", breve(r))
    r, quanto = fai(nome="Controlla")
    ver(r["ok"] and _ultimo(f, "controllo") == "aperto" and quanto < 5, f"preme «Controlla» da dietro ({quanto:.1f} s)", (quanto, breve(r)))
    ver("Trecento fatture controllate" in _testo(r) and "Yes" in _testo(r), "e legge la domanda che si e' aperta", _testo(r)[:900])
    r, quanto = fai(nome="Yes")
    ver(r["ok"] and _ultimo(f, "controllo", "Yes") == "Yes" and quanto < 5, f"risponde alla domanda ({quanto:.1f} s)", (quanto, breve(r)))
    r, quanto = fai(nome="Dettagli")
    ver(_ultimo(f, "dettagli") == "aperto" and quanto < 12, f"una scritta da cliccare che apre un avviso: non resta appeso ({quanto:.1f} s)", (quanto, breve(r)))
    ver("Nessuna fattura scaduta" in _testo(r) and "OK" in _testo(r), "e legge l'avviso mentre il programma aspetta", _testo(r)[:900])
    r, quanto = fai(nome="OK")
    ver(r["ok"] and _ultimo(f, "dettagli", "chiuso") == "chiuso" and quanto < 6, f"lo chiude ({quanto:.1f} s)", (quanto, breve(r)))
    inizio = time.time()
    r = J("finestra_leggi", finestra="Prova Gestionale", cerca="fattura")
    r = J("finestra_leggi", finestra="Prova Gestionale")
    ver(r["ok"] and "2026/" in _testo(r) and time.time() - inizio < 8, f"e poi il programma si legge come prima ({time.time() - inizio:.1f} s)", breve(r))
    ver(len(davanti.eventi("premuto")) == gia, "la finestra dell'utente non e' stata toccata")
    davanti.chiudi()


def si_disegna(P):
    """Un programma che non dice niente di se': campi e pulsanti letti guardando, e usati per nome come tutti gli altri."""
    J, ver, breve = P.J, P.ver, P.breve
    if not SU_WINDOWS:
        return
    f = P.Finestra("Prova Disegnata", 120, 120, P.VERDE, "disegnata")
    J("nuova")
    r = J("elementi")
    t = _testo(r)
    ver("campo di testo: Giocatore" in t and "campo di testo: Codice" in t and "pulsante: Nuova partita" in t, "un programma che si disegna da solo: campi e pulsanti coi loro nomi", breve(r))
    r = J("scrivi_testo", nome="Giocatore", testo="Verdolini")
    ver(r["ok"] and _ultimo(f, "scritto", "Verdolini") == "Verdolini", "ci scrive per nome", (breve(r), f.eventi("scritto")[-2:]))
    r = J("scrivi_testo", nome="Codice", testo="B7")
    ver(r["ok"] and _ultimo(f, "scritto", "B7") == "B7", "anche nell'altro campo", (breve(r), f.eventi("scritto")[-2:]))
    t = _testo(J("elementi"))
    ver("contiene «Verdolini»" in t and "contiene «B7»" in t, "e rilegge quello che c'e' scritto, anche due lettere sole", (t[:500], _tenuti()))
    r = J("scrivi_testo", nome="Codice", testo="C9", sostituisci=True)
    ver(r["ok"] and _ultimo(f, "scritto", "C9") == "C9" and "contiene «C9»" in _testo(r), "al posto di quello che c'era: «seleziona tutto» li' non esiste, si cancella", (breve(r), f.eventi("scritto")[-2:]))
    J("clicca_elemento", nome="Codice")
    r = J("scrivi_testo", testo="B70", sostituisci=True)
    ver(r["ok"] and _ultimo(f, "scritto", "B70") == "B70" and "contiene «B70»" in _testo(r) and "ATTENZIONE" not in _testo(r), "anche cliccando prima e scrivendo dopo, e il cursore non e' un 1",
        (breve(r), _testo(r)[:400], f.eventi("scritto")[-2:]))
    r = J("clicca_elemento", nome="Nuova partita")
    ver(r["ok"] and _ultimo(f, "premuto", "Nuova partita") == "Nuova partita", "preme il pulsante giusto", (breve(r), f.eventi("premuto")[-2:]))
    f.chiudi()
    J("fine")


def _spazi():
    """Fra parola e parola, quanto e' largo lo spazio (parti dell'altezza) per il lettore di questo computer: si vede se ne spezza qualcuna."""
    from app import foto, pc_schermo, pc_testo
    try:
        z, viste, vere = pc_schermo._zona_davanti(), [], pc_testo._parole
        img = foto.prendi(z[0], z[1], z[2] - z[0], z[3] - z[1])
        pc_testo._parole = lambda i: [viste.append(g) or g for g in vere(i)]
        try:
            pc_testo.righe(img)
        finally:
            pc_testo._parole = vere
        return [(a[0], b[0], round((b[1] - a[1] - a[3]) / max(a[4], b[4], 1), 2)) for g in viste for a, b in zip(g, g[1:]) if b[1] - a[1] - a[3] < 0.5 * max(a[4], b[4])][:40]
    except Exception as exc:  # noqa: BLE001 - serve solo a capire
        return repr(exc)


def elenco_disegnato(P):
    """Una tabella in un programma che si disegna da solo: righe intere, la riga scelta si vede, e il titolo di una colonna non e' un campo."""
    if SU_WAYLAND and not os.environ.get("DISPLAY"):
        return print("     (il programma finto e' fatto per lo schermo di prima, e qui non c'e')", flush=True)
    J, ver, breve = P.J, P.ver, P.breve
    f = P.Finestra("Rubrica Disegnata", 120, 120, P.VERDE, "disegnata", DISEGNA="elenco")
    J("nuova")
    r = J("elementi")
    t = _testo(r)
    if "SCRITTE SULLO SCHERMO" in t or "non si legge" in t.lower() or not r["ok"] and SU_WAYLAND:
        print("    (qui le finestre che non dicono niente non si leggono guardandole:", _testo(r)[:200], ")")
    else:
        ver("riga: Anna Verdolini | 333 5550101 | Viterbo" in t and "colonne: Nome | Telefono | Paese" in t and "campo di testo" not in t, "una tabella disegnata: righe intere, coi titoli delle colonne", (t[:900], _spazi()))
        r = J("clicca_elemento", nome="Anna Verdolini")
        ver(r["ok"] and _ultimo(f, "riga", "Anna Verdolini") == "Anna Verdolini" and "333 5550101 | Viterbo (scelta)" in _testo(r), "clicca la riga giusta, e vede che e' scelta", (breve(r), _testo(r)[:700], f.eventi("riga")[-2:]))
        r = J("scrivi_testo", nome="Telefono", testo="333 5550142")
        ver(not r["ok"] and "nome di una colonna" in _testo(r) and "«Modifica»" in _testo(r), "il titolo di una colonna non e' un campo, e dice come si cambia un dato", breve(r))
        r = J("clicca_elemento", nome="Modifica")
        ver(r["ok"] and _ultimo(f, "premuto", "Modifica") == "Modifica", "e preme «Modifica»", (breve(r), f.eventi("premuto")[-2:]))
    f.chiudi()
    J("fine")


def salva_con_nome(P):
    """Il Blocco note di Windows: scrivere e salvare sul desktop. A giudicare e' il file."""
    J, ver, breve = P.J, P.ver, P.breve
    if not SU_WINDOWS:
        return
    scrivania = _vere()["desktop"]
    scrivania.mkdir(exist_ok=True)
    f = scrivania / "prova spesa.txt"
    f.unlink(missing_ok=True)
    J("nuova")
    r = J("apri", cosa="blocco note")
    ver(r["ok"], "apre il Blocco note", breve(r))
    r = _se_non_c_e_linux(P, "Notepad", "scrivi_testo", testo="latte, pane, uova")
    ver(r["ok"] and "latte, pane" in _testo(r), "ci scrive, e il testo si vede", breve(r))
    r = J("premi_tasti", tasti="ctrl+shift+s")
    time.sleep(1.5)
    r = J("elementi")
    ver("«Desktop/nome del file" in _testo(r), "riconosce la finestra dove si salva", breve(r))
    r = _se_non_c_e_linux(P, "Save as", "scrivi_testo", nome="File name", testo="Desktop/prova spesa.txt")
    print("     dice:", _testo(r)[:500], flush=True)
    r = _se_non_c_e_linux(P, "Save as", "clicca_elemento", nome="Save")
    fine = time.time() + 6
    while not f.is_file() and time.time() < fine:
        time.sleep(0.2)
    ver(f.is_file() and "latte" in f.read_text("utf-8-sig", errors="replace"), "il file e' sul desktop, con dentro il testo", (f.read_bytes()[:60] if f.is_file() else None, breve(r), [x.name for x in scrivania.iterdir()][:20]))
    ver("SALVATO" in str(r), "e Jack lo dice perche' l'ha visto sul disco", breve(r))
    # il clic su «Save» si perde (sul Windows ARM delle prove e' successo davvero, 24/12/2026): la finestra e' ancora li' com'era, e lo preme da dentro
    from app import pc_schermo
    J("scrivi_testo", testo=" e il caffe'")
    J("premi_tasti", tasti="ctrl+shift+s")
    time.sleep(1.5)
    J("elementi")
    scritto = breve(_se_non_c_e_linux(P, "Save as", "scrivi_testo", nome="File name", testo="Desktop/prova spesa due.txt"))
    vero, persi, g = pc_schermo._pg, [], scrivania / "prova spesa due.txt"

    def senza(*a, **k):
        mano = vero(*a, **k)

        class Sordo:
            def __getattr__(self, n):
                return (lambda *b, **c: persi.append(n)) if n == "click" else getattr(mano, n)
        return Sordo()
    pc_schermo._pg = senza
    try:
        r = _se_non_c_e_linux(P, "Save as", "clicca_elemento", nome="Save")
    finally:
        pc_schermo._pg = vero
    ver(len(persi) == 1 and g.is_file() and "caffe" in g.read_text("utf-8-sig", errors="replace") and "SALVATO" in str(r) and "da dentro" in str(r), "il clic su «Salva» si perde: lo preme da dentro, e il file c'e'",
        (persi, breve(r), [x.name for x in scrivania.iterdir()][:20], scritto))
    g.unlink(missing_ok=True)
    r = J("premi_tasti", tasti="ctrl+o")
    time.sleep(1.5)
    r = J("elementi", cerca="prova che non esiste")
    ver("non c'e'" in str(r) and "Desktop" in str(r), "in «Apri» un file che non c'e' lo dice subito, con la cartella", breve(r))
    r = _se_non_c_e_linux(P, "Notepad", "elementi", cerca="spesa")
    ver("prova spesa" in str(r), "e uno che c'e' lo trova", breve(r))
    J("premi_tasti", tasti="esc")
    J("chiudi", cosa="Blocco note", senza_salvare=True)
    J("fine")


def di_kde(P):
    """I programmi di KDE usati come farebbe una persona: la calcolatrice, le cartelle, e l'editor con le sue «Salva con nome» e «Apri». A giudicare sono i file sul disco."""
    J, ver, breve = P.J, P.ver, P.breve
    if "KDE" not in os.environ.get("XDG_CURRENT_DESKTOP", "").upper() or not shutil.which("kcalc"):
        return
    from app import linux
    casa, scrivania = Path.home() / "Prova KDE", _vere()["desktop"]
    (casa / "Fatture Verdolini").mkdir(parents=True, exist_ok=True)
    (casa / "nota prova.txt").write_text("ciao\n", encoding="utf-8")
    c_e = lambda titolo: any(titolo.lower() in (f["titolo"] + " " + f["app"]).lower() for f in linux.finestre())  # noqa: E731

    def aspetta(vero, secondi=8.0):
        fine = time.time() + secondi
        while not vero() and time.time() < fine:
            time.sleep(0.1)
        return vero()

    def apri(titolo, *comando):
        p = subprocess.Popen(comando, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        aspetta(lambda: c_e(titolo), 25)
        J("nuova")
        r = J("finestre", porta_davanti=titolo)
        ver(r["ok"] and c_e(titolo), f"«{titolo}» si apre", breve(r))
        time.sleep(0.8)
        return p

    p = apri("KCalc", "kcalc")
    visto, premuti = _testo(J("elementi")), []
    for nomi in (("Seven", "Sette", "7"), ("Multiply", "Moltiplica", "×"), ("Eight", "Otto", "8"), ("Equals", "Uguale", "=")):
        nome = next((n for n in nomi if re.search(rf"(?m)pulsante: {re.escape(n)}(?: |$)", visto)), nomi[0])
        r = J("clicca_elemento", nome=nome)
        premuti.append((nome, r["ok"]))
    ver(aspetta(lambda: "56" in _testo(J("elementi")), 3), "la calcolatrice: 7 x 8 premendo i pulsanti fa 56", (premuti, _testo(J("elementi"))[:600]))
    J("premi_tasti", tasti="esc")
    r = J("scrivi_testo", testo="12+30", invio=True)
    ver(aspetta(lambda: "42" in _testo(J("elementi")), 3), "e scrivendo 12+30 fa 42", breve(r))
    p.kill()

    p = apri("Prova KDE", "dolphin", "--new-window", str(casa))
    visto = _testo(J("elementi"))
    ver("Fatture Verdolini" in visto and "nota prova" in visto, "Dolphin: si vedono la cartella e il file", visto[:900])
    r = J("clicca_elemento", nome="Fatture Verdolini", doppio=True)
    ver(aspetta(lambda: c_e("Fatture Verdolini")), "il doppio clic apre la cartella", breve(r))
    J("premi_tasti", tasti="alt+up")
    aspetta(lambda: not c_e("Fatture Verdolini"))
    J("premi_tasti", tasti="ctrl+shift+n")
    time.sleep(1)
    r = J("scrivi_testo", testo="Ricette nuove", sostituisci=True, invio=True)
    ver(aspetta((casa / "Ricette nuove").is_dir), "una cartella nuova da Dolphin", (breve(r), [x.name for x in casa.iterdir()]))
    p.kill()

    p = apri("KWrite", "kwrite")
    J("premi_tasti", tasti="ctrl+n")
    J("scrivi_testo", testo="latte, pane, uova")
    for giro, (nome, altro) in enumerate((("prova kde.txt", {}), ("prova kde vecchia.txt", {"sostituiscilo": "prova kde vecchia.txt"}))):
        f = scrivania / nome
        if giro:
            f.write_text("vecchio", encoding="utf-8")
            os.utime(f, (1e9, 1e9))
        else:
            f.unlink(missing_ok=True)
        J("premi_tasti", tasti="ctrl+shift+s")
        time.sleep(1.5)
        r = J("elementi")
        campo = re.search(r"scrivi in «([^»]*)»", _testo(r))
        ver(campo, "KWrite: riconosce la finestra dove si salva", _testo(r)[:1500])
        r = J("scrivi_testo", nome=campo[1] if campo else "Name", testo=f"Desktop/{nome}")
        r = J("clicca_elemento", nome="Salva", **altro)
        ver(aspetta(lambda: f.is_file() and "latte" in f.read_text(encoding="utf-8")), "c'era gia', e l'utente l'ha detto: lo sostituisce" if giro else "il file e' sul desktop, con dentro il testo",
            (f.read_text(encoding="utf-8") if f.is_file() else None, breve(r)))
        ver("SALVATO" in _testo(r), "  e Jack lo dice perche' l'ha visto sul disco", breve(r))
        for _ in range(3):   # se una e' rimasta aperta
            if len([w for w in linux.finestre() if "kwrite" in w["classe"].lower()]) < 2:
                break
            J("premi_tasti", tasti="esc")
            time.sleep(0.5)
    J("premi_tasti", tasti="ctrl+o")
    time.sleep(1.5)
    campo = re.search(r"scrivi in «([^»]*)»", _testo(J("elementi")))
    r = J("scrivi_testo", nome=campo[1] if campo else "Name", testo=str(casa / "nota prova.txt"), invio=True)
    ver(aspetta(lambda: c_e("nota prova")), "e «Apri» apre il file detto col percorso", (campo and campo[0], breve(r), [w["titolo"] for w in linux.finestre()]))
    p.kill()


def di_windows(P):
    """Le finestre di Windows con dentro una tabella: si leggono a righe e in fretta («Servizi» ci metteva piu' di un minuto)."""
    J, ver, breve = P.J, P.ver, P.breve
    if not SU_WINDOWS:
        return
    for comando, riga, massimo in (("services.msc", r"Print Spooler \| .+ \| (?:Running|–|Automatic)", 6), ("appwiz.cpl", r"(?i)colonne: Name \| Publisher", 6), ("taskmgr.exe", r"colonne: .*CPU", 6)):
        J("nuova")
        os.startfile(comando)
        time.sleep(9)
        inizio = time.time()
        r = J("elementi")
        quanto = time.time() - inizio
        if "spooler" in riga.lower():
            ver("Tabella, colonne: Name | Description" in _testo(r), "Servizi: i nomi delle colonne", breve(r))
            r = J("elementi", cerca="print spooler")
        buona = re.search(riga, _testo(r))
        ver(buona, f"{comando}: si legge a righe", breve(r))
        if not buona:
            print("     tutto quello che legge:\n" + _testo(r)[:6000], flush=True)
        ver(quanto < massimo, f"{comando}: letta in {quanto:.1f} s", quanto)
        J("premi_tasti", tasti="alt+f4")
        time.sleep(1)
        J("fine")
    # Letta mentre si sta riempiendo: una volta su sei ci restava 97 secondi (25/12/2026).
    tempi, righe = [], ""
    for _ in range(4):
        J("nuova")
        os.startfile("services.msc")
        fine = time.time() + 10
        while time.time() < fine:
            inizio = time.time()
            r = J("elementi")
            if "Services" in _testo(r)[:200]:
                tempi.append(time.time() - inizio)
                righe = _testo(r)
            time.sleep(0.1)
        J("premi_tasti", tasti="alt+f4")
        time.sleep(1)
        J("fine")
    print(f"     letta {len(tempi)} volte: le piu' lente {[round(t, 1) for t in sorted(tempi)[-6:]]}", flush=True)
    ver(tempi and max(tempi) < 11, f"Servizi mentre si riempie: al massimo {max(tempi or [0]):.1f} s", tempi[-8:])
    ver(re.search(r" \| .+ \| (?:Running|Automatic|Manual|–)", righe), "e alla fine le righe ci sono", righe[:900])


def _sistema(P, cosa, valore=None):
    from app import pc_strumenti
    inizio = time.time()
    r = pc_strumenti.esegui("sistema", {"cosa": cosa, "valore": valore})
    P.TEMPI.setdefault(f"impostazione {cosa}", []).append(time.time() - inizio)
    print(f"     {cosa} {valore or '(legge)'}: {r.get('testo') or r.get('errore')}", flush=True)
    return r


def _scuro():
    if SU_WINDOWS:
        t = _riga("reg", "query", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
        return len(re.findall(r"(?:Apps|System)UsesLightTheme\s+REG_DWORD\s+0x0\b|(?:Apps|System)UseLightTheme\s+REG_DWORD\s+0x0\b", t)) == 2, t[-300:]
    if SU_MAC:
        t = _riga("defaults", "read", "-g", "AppleInterfaceStyle")
        return "Dark" in t, t
    t = _riga("gsettings", "get", "org.gnome.desktop.interface", "color-scheme")
    return "dark" in t, t


def tema(P):
    ver, breve = P.ver, P.breve
    if not (SU_WINDOWS or SU_MAC or SU_GNOME):
        return print("     (Xfce senza i suoi temi: qui non si prova)")
    r = _sistema(P, "tema", "scuro")
    ver(r["ok"] and _scuro()[0], "mette il tema scuro", (breve(r), _scuro()))
    ver("gia'" in str(_sistema(P, "tema", "scuro")), "e se c'e' gia' lo dice")
    r = _sistema(P, "tema", "chiaro")
    ver(r["ok"] and not _scuro()[0], "e lo toglie", (breve(r), _scuro()))


def sfondo(P):
    ver, breve, foto = P.ver, P.breve, _vere()["immagini"]
    if not (SU_WINDOWS or SU_MAC or SU_GNOME):
        return
    foto.mkdir(parents=True, exist_ok=True)
    from PIL import Image
    Image.new("RGB", (1600, 900), (20, 90, 160)).save(foto / "prova mare.jpg")
    r = _sistema(P, "sfondo", "prova mare.jpg")
    if SU_WINDOWS:
        t = _riga("reg", "query", r"HKCU\Control Panel\Desktop", "/v", "WallPaper")
    elif SU_MAC:
        t = _riga("osascript", "-e", 'tell application "Finder" to get POSIX path of (desktop picture as alias)')
    else:
        t = _riga("gsettings", "get", "org.gnome.desktop.background", "picture-uri")
    ver(r["ok"] and re.search(r"prova(?: |%20)mare", t), "mette una foto come sfondo, detta per nome", (breve(r), t))
    r = _sistema(P, "sfondo", "una foto che non esiste.jpg")
    ver(not r["ok"], "se la foto non c'e' lo dice", breve(r))


def tempi(P):
    ver, breve = P.ver, P.breve
    if SU_WINDOWS:
        r = _sistema(P, "schermo_si_spegne", "mai in carica")
        t = _riga("powercfg", "/query", "SCHEME_CURRENT", "SUB_VIDEO", "VIDEOIDLE")
        ver(r["ok"] and t.rstrip().splitlines()[-2].endswith("0x00000000"), "lo schermo non si spegne mai in carica", (breve(r), t[-200:]))
        r = _sistema(P, "pc_si_sospende", "2 ore")
        t = _riga("powercfg", "/query", "SCHEME_CURRENT", "SUB_SLEEP", "STANDBYIDLE")
        ver(r["ok"] and t.count("0x00001c20") == 2, "il PC si sospende dopo due ore", (breve(r), t[-200:]))
    elif SU_MAC:
        r = _sistema(P, "schermo_si_spegne", "mai")
        t = _riga("pmset", "-g", "assertions")
        ver(r["ok"] and "caffeinate" in t and "finche' Jack resta aperto" in r["testo"], "lo schermo non si spegne finche' Jack e' aperto", (breve(r), t[-500:]))
        r = _sistema(P, "schermo_si_spegne", "10 minuti")
        ver(not r["ok"] and "Impostazioni di Sistema" in str(r), "un tempo preciso sul Mac lo cambia solo l'utente: lo dice", breve(r))
    elif SU_GNOME:
        r = _sistema(P, "schermo_si_spegne", "15 minuti")
        t = _riga("gsettings", "get", "org.gnome.desktop.session", "idle-delay")
        ver(r["ok"] and t.endswith("900"), "lo schermo si spegne dopo un quarto d'ora", (breve(r), t))
        r = _sistema(P, "schermo_si_spegne", "mai")
        ver(r["ok"] and _riga("gsettings", "get", "org.gnome.desktop.session", "idle-delay").endswith(" 0"), "mai", breve(r))


def altre(P):
    """Quelle che dipendono da come e' fatto il computer: basta che rispondano subito e che non dicano «fatto» per niente."""
    for cosa, valore in (("batteria", None), ("volume", None), ("luminosita", None)):
        r = _sistema(P, cosa, valore)
        P.ver(r["ok"] or r.get("errore"), f"«{cosa}» risponde", P.breve(r))
    if SU_MAC:
        r = _sistema(P, "volume", "30")
        t = _riga("osascript", "-e", "output volume of (get volume settings)")
        P.ver(not r["ok"] or t.isdigit() and abs(int(t) - 30) <= 4, "il volume che dice e' quello vero", (P.breve(r), t))
    P.ver("sconosciuta" in str(_sistema(P, "caffe")), "un'impostazione che non esiste non passa per fatta")
