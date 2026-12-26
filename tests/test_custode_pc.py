"""Il PC resta collegato: Jack in sottofondo lo tiene in piedi il custode (desktop/jack_windows.py).
- Su Windows un'attivita' pianificata dell'utente lo fa partire all'accesso e ogni 5 minuti, solo se non gira gia'
  (IgnoreNew), anche a batteria, senza limite di durata e a priorita' normale; la chiave «Esegui» resta solo se
  Windows non accetta il custode.
- Chi lo accende da fuori (chiave «Esegui» di prima, finestra) passa il posto al custode; quello del custode no.
- «Esci da Jack» ferma il custode e rimette la chiave «Esegui» (torna al prossimo accesso, come prima).
- Dopo un aggiornamento, se era del custode, il nuovo lo riaccende il custode.
- Gli errori del sottofondo finiscono in sfondo.log (prima sparivano: pythonw non ha dove scrivere).
- Sul Mac il LaunchAgent lo riaccende se si chiude per un errore.
Niente schtasks vero, niente registro di Windows vero, niente Jack vero."""
import os, pathlib, sys, tempfile, types
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="")
PROVA = pathlib.Path(tempfile.mkdtemp(prefix="jack_custode_"))
os.environ["JACK_PC_DATI"] = str(PROVA / "pc")
os.environ["JACK_INDIRIZZO"] = "http://127.0.0.1:9"   # mai il Jack vero
sys.path.insert(0, str(RADICE / "desktop"))
import shutil
import xml.etree.ElementTree as ET
from app import agente_pc
import jack_windows as jw

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


NS = {"t": "http://schemas.microsoft.com/windows/2004/02/mit/task"}
salvati = {k: getattr(jw, k) for k in ("_schtasks", "_su_windows", "_chiave_esegui", "COMANDO_SFONDO", "DATI", "MAC", "LINUX",
                                       "_posto_unico", "vassoio", "accendi_sfondo", "registro_sfondo")}
argv_vero, stderr_vero, popen_vero = sys.argv, sys.stderr, jw.subprocess.Popen
leggi_vero, servizio_vero = agente_pc.leggi_config, agente_pc.servizio
try:
    chiamate, chiave = [], []
    risposte = {"create": True, "run": True, "delete": True, "change": True}
    xml_scritto = {}

    def finto_schtasks(*a):
        chiamate.append(a)
        if a[0] == "/create":
            xml_scritto["testo"] = pathlib.Path(a[a.index("/xml") + 1]).read_text(encoding="utf-16")
        return risposte[a[0].lstrip("/")]

    jw._schtasks, jw._su_windows, jw.MAC, jw.LINUX = finto_schtasks, (lambda: True), False, False   # qui si fa finta di essere su Windows
    jw._chiave_esegui = lambda si: chiave.append(si)
    jw.DATI = PROVA / "dati"
    jw.COMANDO_SFONDO = [r"C:\Programmi\Jack\Jack.exe", "--sfondo"]
    jw._CUSTODE["pronto"] = False

    # ------------------------------------------------------------------ l'attivita' pianificata
    x = jw.xml_custode([r"C:\A & B\pythonw.exe", r"C:\A & B\app_jack.py", "--sfondo"], "PC\\Mario <Rossi>")
    radice = ET.fromstring(x.split("?>", 1)[1])
    trova = lambda p: radice.find(p, NS).text  # noqa: E731
    ver(trova(".//t:Command") == r"C:\A & B\pythonw.exe" and trova(".//t:Arguments") == r'"C:\A & B\app_jack.py" --sfondo --custode'
        and trova(".//t:WorkingDirectory") == r"C:\A & B", "il comando, gli argomenti (col segno del custode) e la cartella",
        trova(".//t:Arguments"))
    ver(trova(".//t:LogonTrigger/t:UserId") == "PC\\Mario <Rossi>" and trova(".//t:Principal/t:UserId") == "PC\\Mario <Rossi>"
        and trova(".//t:Principal/t:LogonType") == "InteractiveToken" and trova(".//t:Principal/t:RunLevel") == "LeastPrivilege",
        "parte all'accesso dell'utente, nella sua sessione, senza amministratore")
    ver(trova(".//t:TimeTrigger/t:Repetition/t:Interval") == "PT5M" and trova(".//t:MultipleInstancesPolicy") == "IgnoreNew",
        "ogni 5 minuti, ma solo se non sta gia' girando")
    ver(trova(".//t:DisallowStartIfOnBatteries") == "false" and trova(".//t:StopIfGoingOnBatteries") == "false"
        and trova(".//t:ExecutionTimeLimit") == "PT0S" and trova(".//t:Priority") == "5"
        and trova(".//t:StopOnIdleEnd") == "false",
        "anche a batteria, senza limite di durata, a priorita' normale")
    ver(ET.fromstring(jw.xml_custode(["Jack.exe"], "").split("?>", 1)[1]).find(".//t:UserId", NS) is None,
        "senza nome utente niente UserId vuoto")

    # ------------------------------------------------------------------ avvio all'accesso: custode, o chiave «Esegui»
    ver(jw.avvio_automatico(True) is True and chiamate[0][:3] == ("/create", "/tn", "Jack") and "/f" in chiamate[0]
        and chiave == [False] and "Jack.exe" in xml_scritto.get("testo", "") and not (jw.DATI / "custode.xml").exists(),
        "col custode: niente chiave «Esegui» (una partenza sola) e il file dell'attivita' non resta in giro", chiamate, chiave)
    chiamate.clear(); chiave.clear()
    ver(jw.avvio_automatico(True) is True and chiamate == [], "gia' messo in questo processo: non lo rifa' a ogni giro", chiamate)
    ver(jw.avvia_custode() and chiamate == [("/run", "/tn", "Jack")], "lo fa partire il custode", chiamate)
    chiamate.clear(); chiave.clear()
    ver(jw.avvio_automatico(False) is False and chiamate == [("/delete", "/tn", "Jack", "/f")] and chiave == [False]
        and not jw._CUSTODE["pronto"], "scollegato: via il custode e via la chiave", chiamate, chiave)
    chiamate.clear(); chiave.clear()
    risposte["create"] = False
    ver(jw.avvio_automatico(True) is False and chiave == [True] and not jw.avvia_custode(),
        "Windows non accetta il custode: resta la chiave «Esegui» come prima", chiave)
    risposte["create"] = True
    jw._CUSTODE["pronto"] = False
    chiamate.clear(); chiave.clear()

    # ------------------------------------------------------------------ «Esci da Jack» dall'icona
    jw.sospendi_custode()
    ver(chiamate == [("/change", "/tn", "Jack", "/disable")] and chiave == [True],
        "Esci: il custode non lo riaccende, torna al prossimo accesso con la chiave «Esegui»", chiamate, chiave)
    chiamate.clear(); chiave.clear()
    risposte["change"] = False
    jw.sospendi_custode()
    ver(chiave == [], "senza custode (es. dopo «Disinstalla») non rimette la chiave")
    risposte["change"] = True
    chiamate.clear()

    # ------------------------------------------------------------------ chi passa il posto al custode
    class Posto:
        chiuso = False

        def close(self):
            Posto.chiuso = True

    serviti = []
    jw._posto_unico = lambda dopo: (serviti.append(("posto", dopo)), Posto())[1]
    jw.vassoio = lambda fermo: serviti.append("icona")
    jw.registro_sfondo = lambda: None
    agente_pc.servizio = lambda server, fermo: serviti.append("servizio")
    agente_pc.leggi_config = lambda: {"server": "http://127.0.0.1:9", "codice": "jackpc.x." + "0" * 64}
    jw._CUSTODE["pronto"] = False
    sys.argv = ["Jack.exe", "--sfondo"]
    ver(jw.sfondo() == 0 and Posto.chiuso and ("/run", "/tn", "Jack") in chiamate and "servizio" not in serviti
        and "icona" not in serviti and serviti[0] == ("posto", False),
        "acceso da fuori (chiave di prima, finestra): passa il posto al custode e si chiude", chiamate, serviti)
    Posto.chiuso = False
    serviti.clear(); chiamate.clear()
    sys.argv = ["Jack.exe", "--sfondo", "--custode"]
    jw.sfondo()
    import time as _t
    for _ in range(50):
        if "servizio" in serviti:
            break
        _t.sleep(0.02)
    ver(not Posto.chiuso and not any(c[0] in ("/run", "/create") for c in chiamate) and "servizio" in serviti
        and "icona" in serviti and serviti[0] == ("posto", True),
        "quello del custode resta, tiene collegato il PC e aspetta un momento il posto", chiamate, serviti)
    serviti.clear(); chiamate.clear()
    risposte["create"] = False
    jw._CUSTODE["pronto"] = False
    sys.argv = ["Jack.exe", "--sfondo"]
    jw.sfondo()
    for _ in range(50):
        if "servizio" in serviti:
            break
        _t.sleep(0.02)
    ver(not Posto.chiuso and "servizio" in serviti and chiave[-1:] == [True],
        "senza custode resta lui, con la chiave «Esegui»", serviti, chiave)
    risposte["create"] = True
    serviti.clear(); chiamate.clear()

    # ------------------------------------------------------------------ dopo un aggiornamento
    lanciati, riaccesi = [], []
    jw.subprocess.Popen = lambda comando, **k: lanciati.append(comando)
    jw.accendi_sfondo = lambda in_piu=(): riaccesi.append(in_piu)
    sys.argv = ["Jack.exe", "--sfondo", "--custode"]
    jw.riparti_aggiornato()
    ver(len(lanciati) == 1 and lanciati[0].count("schtasks /run /tn Jack") == 2 and "ping -n 7" in lanciati[0]
        and not riaccesi, "del custode: il nuovo lo riaccende il custode, appena questo si e' chiuso", lanciati)
    lanciati.clear()
    sys.argv = ["Jack.exe", "--sfondo"]
    jw.riparti_aggiornato()
    ver(riaccesi == [("--dopo",)] and not lanciati, "senza custode: come prima, il nuovo aspetta il posto", riaccesi)

    # ------------------------------------------------------------------ gli errori in sfondo.log
    jw.registro_sfondo = salvati["registro_sfondo"]
    sys.stderr = None
    sys.argv = ["Jack.exe", "--sfondo", "--custode"]
    jw.registro_sfondo()
    registro = sys.stderr
    try:
        print("Traceback: qualcosa e' andato storto", file=sys.stderr)
        registro.flush()
        testo = (jw.DATI / "sfondo.log").read_text(encoding="utf-8")
        ver("partito: --sfondo --custode (pid" in testo and "andato storto" in testo,
            "errori e partenze del sottofondo scritti in sfondo.log", testo)
        if sys.platform == "win32":   # la finestra letta sparisce: Windows avvisa, e nel registro va solo il filo che leggeva. Leggere gli altri mentre lavorano faceva cadere il programma (26/12/2026)
            import ctypes
            import threading
            ferma = threading.Event()
            threading.Thread(target=ferma.wait, daemon=True).start()
            try:
                ctypes.windll.kernel32.RaiseException(0x80010108, 0, 0, None)
            except OSError:
                pass
            ferma.set()
            registro.flush()
            testo = (jw.DATI / "sfondo.log").read_text(encoding="utf-8")
            ver("0x80010108" in testo and "most recent call first" in testo and "\nThread 0x" not in testo, "una finestra sparita non fa cadere Jack: nel registro solo il filo che la leggeva", testo[-900:])
    finally:
        import faulthandler
        faulthandler.disable()
        sys.stderr = stderr_vero
        registro.close()
    sys.stderr = stderr_vero
    jw.registro_sfondo()
    ver(not hasattr(sys.stderr, "name") or sys.stderr is stderr_vero, "acceso da un terminale: gli errori restano li'")
    (jw.DATI / "sfondo.log").write_text("x" * (300 * 1024), encoding="utf-8")
    sys.stderr = None
    jw.registro_sfondo()
    registro = sys.stderr
    try:
        ver((jw.DATI / "sfondo.log.1").exists() and (jw.DATI / "sfondo.log").stat().st_size < 1024,
            "il registro resta piccolo: oltre 256 KB il vecchio va in sfondo.log.1")
    finally:
        faulthandler.disable()
        sys.stderr = stderr_vero
        registro.close()

    # ------------------------------------------------------------------ Mac: LaunchAgent che lo riaccende se crolla
    import plistlib
    jw.MAC = True
    jw.AGENTE_MAC = PROVA / "LaunchAgents" / "com.lorenzocruciani.jack.sfondo.plist"
    da_spostare_vero = jw.da_spostare
    jw.da_spostare = lambda: False
    jw.COMANDO_SFONDO = ["/Applications/Jack.app/Contents/MacOS/Jack", "--sfondo"]
    try:
        jw.avvio_automatico(True)
        dati = plistlib.loads(jw.AGENTE_MAC.read_bytes())
        ver(dati.get("KeepAlive") == {"SuccessfulExit": False} and dati["RunAtLoad"],
            "Mac: riacceso se si chiude per un errore, non se lo chiudi tu", dati)
    finally:
        jw.da_spostare = da_spostare_vero

    # ------------------------------------------------------------------ nel codice
    sorgente = (RADICE / "desktop" / "jack_windows.py").read_text(encoding="utf-8")
    ver("sospendi_custode()  # chiuso da te" in sorgente and "registro_sfondo()\n    dal_custode" in sorgente
        and "riparti_aggiornato()  #" in sorgente, "l'icona, il sottofondo e l'aggiornamento usano il custode")
    ver("pid != os.getpid() and os.name != \"nt\" and sfondo_acceso()" in sorgente,
        "l'aggiornamento del Mac non chiude mai processi su Windows (nelle prove chiudeva Jack in sottofondo vero)")
    ver('"JACK_PC_DATI": pc_finto' in (RADICE / "tests" / "esegui_tutti.py").read_text(encoding="utf-8")
        and 'os.environ["JACK_PC_DATI"] = tempfile.mkdtemp' in (RADICE / "tests" / "test_aggiornamenti.py").read_text(encoding="utf-8"),
        "le prove usano una cartella del PC finta, mai quella vera")
finally:
    for k, v in salvati.items():
        setattr(jw, k, v)
    sys.argv, sys.stderr = argv_vero, stderr_vero
    jw.subprocess.Popen = popen_vero
    agente_pc.leggi_config, agente_pc.servizio = leggi_vero, servizio_vero
    shutil.rmtree(PROVA, ignore_errors=True)

print("\nTUTTO OK" if ok else "\nQUALCOSA NON VA")
sys.exit(0 if ok else 1)
