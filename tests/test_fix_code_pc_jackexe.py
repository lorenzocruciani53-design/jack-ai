"""Il PC collegato, dal lato del programma sul computer (Jack.exe / Jack.app: desktop/jack_windows.py,
app/agente_pc.py) e delle build.
- Collegare il computer a un account: la prima volta lo chiede il programma a chi e' davanti al PC (non la pagina);
  una pagina che non e' di Jack non puo' farlo; «Scollega per sempre» fa richiedere di nuovo il si'.
- Aggiornamenti: prima la firma (minuscola), poi il pacchetto; senza firma non si scarica niente.
- Il sottofondo riparte da solo dopo un aggiornamento, mai a meta' di un lavoro, e chi viene acceso da un altro
  Jack.exe usa i suoi file.
- Il PC rifiutato dal server riprova sempre piu' di rado.
- Le build provano il programma prima di pubblicarlo, con le versioni fissate.
Niente rete vera, niente finestre, niente Jack vero."""
import os, pathlib, sys, time
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="")
import asyncio
import base64
import hashlib
import importlib
import json
import re
import shutil
import socket
import subprocess
import tempfile
import threading
import types

PROVA = pathlib.Path(tempfile.mkdtemp(prefix="jack_fix_pc_"))
os.environ["JACK_PC_DATI"] = str(PROVA / "pc")
os.environ["JACK_INDIRIZZO"] = "http://127.0.0.1:9"   # mai il Jack vero
os.environ["PYINSTALLER_RESET_ENVIRONMENT"] = "1"     # come se questo programma l'avesse acceso un altro Jack.exe
os.environ["_MEIPASS2"] = "cartella-di-un-altro"
sys.path.insert(0, str(RADICE / "desktop"))
from app import agente_pc, pc_strumenti
import jack_windows as jw

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


def porta_libera():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def codice_di(utente, lettera="a", periodo=".p234"):
    return "jackpc." + base64.urlsafe_b64encode(utente.encode()).decode().rstrip("=") + "." + lettera * 64 + periodo


agente_pc.PORTA_TURNO = porta_libera()  # mai quella vera: su questo PC puo' esserci Jack acceso
avviati, fermati = [], []
avvia_vero, ferma_vero = agente_pc.avvia_in_thread, agente_pc.ferma_thread
agente_pc.avvia_in_thread = lambda server, codice: avviati.append((server, codice))  # nessun collegamento vero
agente_pc.ferma_thread = lambda: fermati.append(1)

try:
    # ------------------------------------------------------------------ il si' di chi e' davanti al computer
    ver(jw.INDIRIZZO == "http://127.0.0.1:9", "la prova non parla col Jack vero", jw.INDIRIZZO)
    ponte = jw.Ponte()
    if os.name == "nt":   # il Browser di Jack Code c'e' solo li'
        ver([ponte.browser({"fai": x, "chat": ["a"]}) for x in ("dimentica", "aperte", "accanto")] == [{"ok": True}] * 3 and jw._SCHEDE["s"] is None,
            "una chat cancellata senza avere mai aperto un sito: non si prepara nessun browser")
    domande = []
    chiedi_vero = jw.chiedi_sul_pc

    def risponde(valore):
        def chiedi(utente):
            domande.append(utente)
            return valore
        return chiedi

    jw.chiedi_sul_pc = risponde(True)
    r = ponte.collega_pc("https://altro.example", codice_di("mario"))
    ver(r["messaggio"] == "Indirizzo non valido." and not r["configurato"] and not domande, "un altro server: no, senza nemmeno chiedere", r)
    r = ponte.collega_pc(jw.INDIRIZZO, "jackpc.x")
    ver(r["messaggio"] == "Codice non valido." and not domande, "codice scritto male: no")
    r = ponte.collega_pc(jw.INDIRIZZO, "jackpc.A." + "a" * 64)
    ver(r["messaggio"] == "Codice non valido." and not domande and not r["configurato"], "codice senza un account leggibile: no", r)

    jw.chiedi_sul_pc = risponde(False)
    r = ponte.collega_pc(jw.INDIRIZZO, codice_di("mario"))
    ver(r.get("annullato") is True and r["stato"] == "errore" and not r["configurato"] and domande == ["mario"]
        and not avviati and not agente_pc.confermato("mario") and not agente_pc.leggi_config(),
        "«No» sul computer: non si collega (e la pagina sa che e' stato annullato)", r)
    domande.clear()
    jw.chiedi_sul_pc = risponde(True)
    r = ponte.collega_pc(jw.INDIRIZZO + "/", codice_di("mario"))
    ver(r["configurato"] and r["utente"] == "mario" and not r.get("annullato") and domande == ["mario"]
        and avviati == [(jw.INDIRIZZO, codice_di("mario"))] and agente_pc.confermato("mario"),
        "«Si'» sul computer: si collega, e lo si ricorda", r, avviati)
    domande.clear()
    jw.chiedi_sul_pc = risponde(False)
    senza_periodo = codice_di("mario", "b", "")
    r = ponte.collega_pc(jw.INDIRIZZO, senza_periodo)
    ver(r["configurato"] and not domande and agente_pc.leggi_config()["codice"] == senza_periodo,
        "stesso account (codice rinnovato, anche nel formato di prima): niente domanda", r)
    r = ponte.collega_pc(jw.INDIRIZZO, codice_di("eva"))
    ver(r.get("annullato") is True and domande == ["eva"] and r["utente"] == "mario"
        and agente_pc.leggi_config()["codice"] == senza_periodo and not agente_pc.confermato("eva"),
        "un altro account con «No»: il computer resta collegato a quello di prima", r)
    domande.clear()
    jw.chiedi_sul_pc = risponde(True)
    r = ponte.collega_pc(jw.INDIRIZZO, codice_di("eva"))
    ver(r["utente"] == "eva" and domande == ["eva"] and agente_pc.confermato("eva") and agente_pc.confermato("mario"),
        "un altro account con «Si'»: passa a quello", r)
    domande.clear()
    jw.chiedi_sul_pc = risponde(False)
    r = ponte.collega_pc(jw.INDIRIZZO, codice_di("mario"))
    ver(r["utente"] == "mario" and not domande, "un account a cui qui si e' gia' detto di si': niente domanda")

    r = ponte.scollega_pc()
    ver(not r["configurato"] and r["rifiutato"] and fermati and not agente_pc.confermato("mario") and agente_pc.confermato("eva"),
        "«Scollega per sempre» dalla finestra: quel si' non vale piu' (quello dell'altro account resta)", r)
    r = ponte.collega_pc(jw.INDIRIZZO, codice_di("mario"))
    ver(r.get("annullato") is True and domande == ["mario"] and not r["configurato"] and r["rifiutato"],
        "per ricollegarlo serve di nuovo il si' dato sul computer", r)

    # Dove la finestrella non si puo' aprire (None) si va avanti come prima, senza ricordarlo come un si'.
    domande.clear()
    jw.chiedi_sul_pc = risponde(None)
    r = ponte.collega_pc(jw.INDIRIZZO, codice_di("mario"))
    ver(r["configurato"] and domande == ["mario"] and not agente_pc.confermato("mario") and not r["rifiutato"],
        "se non si riesce a chiedere: come prima (resta la domanda della pagina)", r)
    # Un PC gia' collegato da prima che esistesse la domanda: stesso account, niente domanda, e lo si segna.
    domande.clear()
    jw.chiedi_sul_pc = risponde(False)
    r = ponte.collega_pc(jw.INDIRIZZO, codice_di("mario", "c"))
    ver(r["configurato"] and not domande and agente_pc.confermato("mario"), "PC gia' collegato a quell'account: niente domanda")
    agente_pc.scollega_per_sempre()  # dal menu vicino all'orologio
    ver(not agente_pc.confermato("mario") and not agente_pc.leggi_config() and agente_pc.rifiutato(),
        "«Scollega per sempre» dall'icona: anche li' il si' non vale piu'")

    # Una pagina che non e' di Jack, aperta nella finestra, non puo' collegare il computer.
    class FinestraFinta:
        def __init__(self, indirizzo, caricata=True, rotta=False):
            self.events = types.SimpleNamespace(loaded=types.SimpleNamespace(is_set=lambda: caricata))
            self.indirizzo, self.rotta = indirizzo, rotta

        def get_current_url(self):
            if self.rotta:
                raise RuntimeError("finestra chiusa")
            return self.indirizzo

    def estranea(*a, **k):
        jw._FINESTRA["f"] = FinestraFinta(*a, **k)
        return jw.pagina_estranea()

    ver(jw._FINESTRA["f"] is None and not jw.pagina_estranea(), "senza finestra (prove): si va avanti")
    ver(estranea("https://cattivo.example/pagina") and estranea("http://127.0.0.1:90/chat") and estranea("https://127.0.0.1:9/chat")
        and estranea("data:text/html,ciao"), "pagina di un altro sito (o porta, o protocollo): estranea")
    ver(not estranea("http://127.0.0.1:9/chat?c=1") and not estranea("HTTP://127.0.0.1:9/code"), "pagina di Jack: va bene")
    ver(not estranea(None) and not estranea("None") and not estranea("https://cattivo.example/", caricata=False)
        and not estranea("https://cattivo.example/", rotta=True), "se non si riesce a saperlo: resta la domanda del programma")
    domande.clear()
    jw.chiedi_sul_pc = risponde(True)
    jw._FINESTRA["f"] = FinestraFinta("https://cattivo.example/pagina")
    r = ponte.collega_pc(jw.INDIRIZZO, codice_di("mario"))
    ver(r["messaggio"] == "Indirizzo non valido." and not domande and not r["configurato"],
        "da una pagina estranea il computer non si collega, nemmeno dicendo l'indirizzo giusto", r)
    jw._FINESTRA["f"] = FinestraFinta("http://127.0.0.1:9/chat")
    r = ponte.collega_pc(jw.INDIRIZZO, codice_di("mario"))
    ver(r["configurato"] and domande == ["mario"], "dalla pagina di Jack si'", r)
    jw._FINESTRA["f"] = None
    ponte.scollega_pc()

    # Che cosa chiede la finestrella: il nome dell'account, ripulito, e come dire di no.
    jw.chiedi_sul_pc = chiedi_vero
    testi = []
    windows_vero, mac_vero = jw._chiedi_windows, jw._chiedi_mac
    jw._chiedi_windows = jw._chiedi_mac = lambda testo: testi.append(testo) or True
    try:
        risposta = jw.chiedi_sul_pc("ma\x07rio\n" + "x" * 200)
    finally:
        jw._chiedi_windows, jw._chiedi_mac = windows_vero, mac_vero
    if os.name == "nt" or jw.MAC:
        ver(risposta is True and len(testi) == 1 and "«mario" + "x" * 75 + "»" in testi[0] and "rispondi No" in testi[0]
            and "\x07" not in testi[0], "la domanda dice a quale account, senza caratteri strani", testi)
    else:
        ver(risposta is None and not testi, "su Linux la finestrella non c'e'")
    # Sul Mac il testo passa come argomento, mai dentro lo script: il nome dell'account non puo' cambiare la domanda.
    comandi = []

    def finto_run(uscita="", errore="", codice=0, eccezione=None):
        def run(comando, **k):
            comandi.append(comando)
            if eccezione:
                raise eccezione
            return types.SimpleNamespace(returncode=codice, stdout=uscita, stderr=errore)
        return run

    run_vero = subprocess.run
    try:
        strano = 'testo con "virgolette" e \\ barre'
        jw.subprocess.run = finto_run("Collega\n")
        ver(jw._chiedi_mac(strano) is True and comandi[-1][0] == "/usr/bin/osascript" and comandi[-1][-1] == strano
            and not any("virgolette" in x for x in comandi[-1][:-1]) and any("item 1 of argv" in x for x in comandi[-1]),
            "Mac: «Collega» = si', e il testo e' un argomento", comandi[-1:])
        jw.subprocess.run = finto_run("No\n")
        no = jw._chiedi_mac("t")
        jw.subprocess.run = finto_run("tempo\n")
        tempo = jw._chiedi_mac("t")
        jw.subprocess.run = finto_run("", "execution error: Annullato dall'utente. (-128)", 1)
        chiusa = jw._chiedi_mac("t")
        jw.subprocess.run = finto_run(eccezione=subprocess.TimeoutExpired("osascript", 150))
        scaduta = jw._chiedi_mac("t")
        ver((no, tempo, chiusa, scaduta) == (False, False, False, False), "Mac: «No», tempo scaduto o finestrella chiusa = no",
            (no, tempo, chiusa, scaduta))
        jw.subprocess.run = finto_run("", "osascript: non permesso", 1)
        negato = jw._chiedi_mac("t")
        jw.subprocess.run = finto_run(eccezione=FileNotFoundError("osascript"))
        ver(negato is None and jw._chiedi_mac("t") is None, "Mac: se non si riesce a chiedere, lo si sa (None)")
    finally:
        jw.subprocess.run = run_vero

    # Gli account gia' confermati: file rovinato o troppo lungo non danno errori.
    agente_pc._file_confermati().write_text("non e' json", encoding="utf-8")
    ver(not agente_pc.confermato("eva") and agente_pc._confermati() == [], "file dei si' rovinato: come vuoto")
    for n in range(25):
        agente_pc.segna_confermato(f"utente{n}")
    ver(len(agente_pc._confermati()) == 20 and agente_pc.confermato("utente24") and not agente_pc.confermato("utente0")
        and not agente_pc.confermato(""), "si ricordano gli ultimi 20 account")
    agente_pc.dimentica_conferma("utente24")
    agente_pc.dimentica_conferma("mai-visto")
    ver(not agente_pc.confermato("utente24") and len(agente_pc._confermati()) == 19, "dimenticarne uno lascia gli altri")

    # ------------------------------------------------------------------ aggiornamenti: prima la firma, poi il pacchetto
    richieste = []

    class Risposta:
        def __init__(self, dati):
            self.dati, self.dove = dati, 0

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self, quanti=-1):
            quanti = len(self.dati) - self.dove if quanti is None or quanti < 0 else quanti
            pezzo = self.dati[self.dove:self.dove + quanti]
            self.dove += len(pezzo)
            return pezzo

    def rete(pubblicati):
        """La release finta: quello che non c'e' risponde 404."""
        def urlopen(indirizzo, timeout=None):
            richieste.append(indirizzo)
            for fine, dati in pubblicati.items():
                if indirizzo.endswith(fine):
                    return Risposta(dati)
            raise OSError("404")
        return urlopen

    urlopen_vero = jw.urllib.request.urlopen
    sys_vero, mac_era, compilato_era, versione_vera, tipi_veri = jw.sys, jw.MAC, jw.COMPILATO, jw.versione_mia, jw.tipi_mac
    popen_vero, chiave_vera = subprocess.Popen, jw.CHIAVE_AGGIORNAMENTI
    lanciati = []
    VECCHIA, NUOVA = "a" * 40, "b" * 40
    firma_a_caso = base64.b64encode(b"\x01" * 64)
    try:
        jw.urllib.request.urlopen = rete({"/Jack.exe.firma": firma_a_caso + b"\n"})
        ver(jw.scarica_firma(f"{jw.RILASCIO}/Jack.exe.firma") == b"\x01" * 64, "la firma pubblicata si legge")
        jw.urllib.request.urlopen = rete({})
        niente = jw.scarica_firma(f"{jw.RILASCIO}/Jack.exe.firma")
        jw.urllib.request.urlopen = rete({"/Jack.exe.firma": b"<html>Not Found</html>"})
        pagina = jw.scarica_firma(f"{jw.RILASCIO}/Jack.exe.firma")
        jw.urllib.request.urlopen = rete({"/Jack.exe.firma": base64.b64encode(b"\x01" * 10)})
        ver(niente is None and pagina is None and jw.scarica_firma(f"{jw.RILASCIO}/Jack.exe.firma") is None,
            "firma che manca, pagina d'errore o lunghezza sbagliata: come se non ci fosse")

        # Mac: versione nuova pubblicata ma non firmata -> il pacchetto non si scarica nemmeno.
        app = PROVA / "Applicazioni" / "Jack.app"
        (app / "Contents" / "MacOS").mkdir(parents=True)
        (app / "Contents" / "MacOS" / "Jack").write_text("vecchio")
        jw.sys = types.SimpleNamespace(executable=str(app / "Contents" / "MacOS" / "Jack"), argv=["Jack"], platform="darwin")
        jw.MAC, jw.COMPILATO, jw.versione_mia, jw.tipi_mac = True, True, (lambda: VECCHIA), (lambda: ["Apple"])
        pacchetto = b"PK" + bytes(2000)
        richieste.clear()
        jw.AGGIORNAMENTO.clear()
        jw.urllib.request.urlopen = rete({"/versione-Apple.txt": NUOVA.encode(), "/Jack-Mac-Apple.zip": pacchetto})
        jw.aggiorna_da_solo()
        ver(richieste == [f"{jw.RILASCIO_MAC}/versione-Apple.txt", f"{jw.RILASCIO_MAC}/Jack-Mac-Apple.zip.firma"]
            and not app.with_name(".Jack-nuovo.app").exists() and not jw.AGGIORNAMENTO.get("pronto"),
            "Mac, pacchetto non firmato: si guarda solo la firma, niente decine di megabyte scaricati per niente", richieste)
        richieste.clear()
        jw.urllib.request.urlopen = rete({"/versione-Apple.txt": NUOVA.encode(), "/Jack-Mac-Apple.zip.firma": firma_a_caso,
                                          "/Jack-Mac-Apple.zip": pacchetto})
        jw.aggiorna_da_solo()
        ver(len(richieste) == 3 and richieste[-1] == f"{jw.RILASCIO_MAC}/Jack-Mac-Apple.zip" and not app.with_name(".Jack-nuovo.app").exists()
            and not jw.AGGIORNAMENTO.get("pronto") and (app / "Contents" / "MacOS" / "Jack").read_text() == "vecchio"
            and not list(app.parent.glob(".jack-*")), "Mac, firma di qualcun altro: scaricato ma non installato, niente avanzi", richieste)
        richieste.clear()
        jw.urllib.request.urlopen = rete({"/versione-Apple.txt": VECCHIA.encode(), "/Jack-Mac-Apple.zip.firma": firma_a_caso})
        jw.aggiorna_da_solo()
        ver(richieste == [f"{jw.RILASCIO_MAC}/versione-Apple.txt"], "Mac gia' aggiornato: una sola richiesta minuscola", richieste)
        jw.MAC, jw.COMPILATO, jw.tipi_mac = mac_era, compilato_era, tipi_veri

        if os.name == "nt":  # il cambio di Jack.exe (su Linux e Mac questa parte del programma non c'e')
            cartella = PROVA / "programma"
            cartella.mkdir()
            exe = cartella / "Jack.exe"
            exe.write_bytes(b"MZ vecchio")
            jw.sys = types.SimpleNamespace(executable=str(exe), argv=["Jack.exe"], platform="win32")
            jw.MAC = False
            jw.subprocess.Popen = lambda comando, **k: lanciati.append(comando)  # niente programmi veri
            nuovo_exe = b"MZ" + bytes(6_000_000)
            richieste.clear()
            jw.urllib.request.urlopen = rete({"/versione.txt": NUOVA.encode(), "/Jack.exe": nuovo_exe})
            jw.aggiorna_da_solo()
            ver(richieste == [f"{jw.RILASCIO}/versione.txt", f"{jw.RILASCIO}/Jack.exe.firma"] and exe.read_bytes() == b"MZ vecchio"
                and not (cartella / "Jack-nuovo.exe").exists() and not jw.AGGIORNAMENTO.get("pronto"),
                "Windows, Jack.exe non firmato: non lo si scarica nemmeno", richieste)
            richieste.clear()
            jw.urllib.request.urlopen = rete({"/versione.txt": NUOVA.encode(), "/Jack.exe.firma": firma_a_caso, "/Jack.exe": nuovo_exe})
            jw.aggiorna_da_solo()
            ver(len(richieste) == 3 and exe.read_bytes() == b"MZ vecchio" and not (cartella / "Jack-nuovo.exe").exists()
                and not jw.AGGIORNAMENTO.get("pronto") and not lanciati, "Windows, firma di qualcun altro: scaricato ma non installato")
            try:
                from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
            except ImportError:
                Ed25519PrivateKey = None
            if Ed25519PrivateKey:
                chiave = Ed25519PrivateKey.generate()
                jw.CHIAVE_AGGIORNAMENTI = base64.b64encode(chiave.public_key().public_bytes_raw()).decode()

                def firma_di(versione):
                    return base64.b64encode(chiave.sign(f"jack-aggiornamento|{versione}|{hashlib.sha256(nuovo_exe).hexdigest()}".encode()))

                jw.urllib.request.urlopen = rete({"/versione.txt": NUOVA.encode(), "/Jack.exe.firma": firma_di("c" * 40), "/Jack.exe": nuovo_exe})
                jw.aggiorna_da_solo()
                ver(exe.read_bytes() == b"MZ vecchio" and not jw.AGGIORNAMENTO.get("pronto"), "firma buona ma di un'altra versione: no")
                impronta_prima = jw.impronta_programma()
                jw.urllib.request.urlopen = rete({"/versione.txt": NUOVA.encode(), "/Jack.exe.firma": firma_di(NUOVA), "/Jack.exe": nuovo_exe})
                jw.aggiorna_da_solo()
                ver(exe.read_bytes() == nuovo_exe and (cartella / "Jack-vecchio.exe").read_bytes() == b"MZ vecchio"
                    and jw.AGGIORNAMENTO.get("pronto") is True and lanciati == [["ie4uinit.exe", "-show"]],
                    "firma buona: Jack.exe nuovo al posto del vecchio", lanciati)
                ver(impronta_prima is not None and jw.impronta_programma() not in (None, impronta_prima),
                    "…e il sottofondo se ne accorge (il programma sul disco e' cambiato)")
                # Un Jack di prima resta firmato per sempre: chi lo ripubblicasse non lo rimette qui.
                jw.versione_mia = lambda: NUOVA
                jw.AGGIORNAMENTO.clear()
                richieste.clear()
                jw.urllib.request.urlopen = rete({"/versione.txt": VECCHIA.encode(), "/Jack.exe.firma": firma_di(VECCHIA), "/Jack.exe": nuovo_exe})
                jw.aggiorna_da_solo()
                ver(jw._passate() == [VECCHIA] and richieste == [f"{jw.RILASCIO}/versione.txt"] and not jw.AGGIORNAMENTO.get("pronto")
                    and jw.impronta_firmata() == "", "una versione gia' avuta e cambiata non torna, anche se firmata", (jw._passate(), richieste))
                # Accesso da lontano: chi gira come amministratore installa solo il Jack.exe con quell'impronta.
                partiti, vero_ammin = [], jw._come_amministratore
                jw._come_amministratore = lambda script, attesa=0: partiti.append(script) or 0
                giusta = hashlib.sha256(nuovo_exe).hexdigest()
                try:
                    for dati, frase in (({}, "niente rete"), ({"/versione.txt": b"c" * 40, "/Jack.exe": nuovo_exe}, "non firmato"),
                                        ({"/versione.txt": b"c" * 40, "/Jack.exe.firma": firma_di("c" * 40), "/Jack.exe": nuovo_exe + b"x"}, "cambiato dopo la firma")):
                        jw.urllib.request.urlopen = rete(dati)
                        detto = jw.accesso_da_lontano(True)
                        ver(not partiti and "non acceso" in detto and not (PROVA / "pc" / "accesso_attivo").exists(), f"accesso da lontano, Jack.exe {frase}: non si chiede nemmeno il permesso", detto)
                    jw.urllib.request.urlopen = rete({"/versione.txt": b"c" * 40, "/Jack.exe.firma": firma_di("c" * 40), "/Jack.exe": nuovo_exe})
                    jw.accesso_da_lontano(True)
                    ver(len(partiti) == 1 and f"-ne '{giusta}'" in partiti[0], "firmato: l'amministratore riceve l'impronta da ritrovare")
                    richieste.clear()
                    jw.urllib.request.urlopen = rete({"/versione.txt": NUOVA.encode(), "/Jack.exe.firma": firma_di(NUOVA)})
                    ver(jw.impronta_firmata() == giusta and not any(r.endswith("/Jack.exe") for r in richieste), "se e' il Jack gia' aperto non lo riscarica", richieste)
                finally:
                    jw._come_amministratore = vero_ammin
            else:
                print("OK   (senza la libreria delle firme: la prova con la firma buona si salta)")
        else:
            print("OK   (non su Windows: il cambio di Jack.exe non si prova qui)")
    finally:
        jw.urllib.request.urlopen = urlopen_vero
        jw.sys, jw.MAC, jw.COMPILATO, jw.versione_mia, jw.tipi_mac = sys_vero, mac_era, compilato_era, versione_vera, tipi_veri
        jw.subprocess.Popen, jw.CHIAVE_AGGIORNAMENTI = popen_vero, chiave_vera
        jw.AGGIORNAMENTO.clear()

    if os.name == "nt":  # il pezzo che gira come amministratore, provato davvero (senza essere amministratori)
        scaricato = PROVA / "JackAccesso.exe.nuovo"
        for impronta, atteso in ((hashlib.sha256(b"MZ giusto").hexdigest(), True), (hashlib.sha256(b"MZ altro").hexdigest(), False), ("", False)):
            scaricato.write_bytes(b"MZ giusto")
            controllo = re.search(r"\$i = .*?throw 'non firmato' \}; ", jw.script_accesso(True, PROVA, impronta)).group(0)
            r = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                                f"$ErrorActionPreference = 'Stop'; $e = '{PROVA / 'JackAccesso.exe'}'; {controllo} 'si installa'"], capture_output=True, text=True, timeout=60)
            ver(("si installa" in r.stdout and r.returncode == 0 and scaricato.exists()) == atteso and (atteso or not scaricato.exists()),
                f"in PowerShell: impronta {'giusta, si installa' if atteso else 'diversa o che manca, si butta'}", (r.returncode, r.stdout, r.stderr[:300]))

    # ------------------------------------------------------------------ chi viene acceso da un altro Jack.exe usa i suoi file
    ver("PYINSTALLER_RESET_ENVIRONMENT" not in os.environ, "la richiesta «parti per conto tuo» vale solo per chi la riceve")
    ambiente = jw.ambiente_nuovo()
    ver(ambiente["PYINSTALLER_RESET_ENVIRONMENT"] == "1" and "_MEIPASS2" not in ambiente and os.environ.get("_MEIPASS2") == "cartella-di-un-altro"
        and "PYINSTALLER_RESET_ENVIRONMENT" not in os.environ and ambiente.get("JACK_PC_DATI") == os.environ["JACK_PC_DATI"],
        "ambiente per accendere un altro Jack.exe: scompatta i suoi file, il resto resta uguale")
    comando_vero = jw.COMANDO_SFONDO
    accesi = []
    try:
        jw.subprocess.Popen = lambda comando, **k: accesi.append((comando, k))
        jw.COMANDO_SFONDO = ["Jack.exe", "--sfondo"]
        jw.accendi_sfondo(("--dopo",))
    finally:
        jw.subprocess.Popen, jw.COMANDO_SFONDO = popen_vero, comando_vero
    ver(len(accesi) == 1 and accesi[0][0] == ["Jack.exe", "--sfondo", "--dopo"]
        and accesi[0][1]["env"]["PYINSTALLER_RESET_ENVIRONMENT"] == "1" and accesi[0][1]["stdin"] == subprocess.DEVNULL,
        "il sottofondo si accende staccato e con i suoi file", accesi)
    sorgente = (RADICE / "desktop" / "jack_windows.py").read_text(encoding="utf-8")
    ver("subprocess.Popen(COMANDO_APRI, close_fds=True, env=ambiente_nuovo())" in sorgente,
        "anche la finestra aperta dall'icona usa i suoi file")

    # ------------------------------------------------------------------ il sottofondo riparte dopo un aggiornamento
    L = agente_pc._LAVORO
    impronta = {"v": (100, 1)}
    impronta_vera, aggiorna_vero, accendi_vero, spegni_vero = jw.impronta_programma, jw.aggiorna_da_solo, jw.accendi_sfondo, jw.spegni_comunque
    primo_vero = jw.PRIMO_CONTROLLO
    try:
        jw.impronta_programma = lambda: impronta["v"]
        L.update(in_corso=0, ultimo=0.0)
        ver(not jw.da_far_ripartire((100, 1), 50.0, 60.0), "programma uguale a quello acceso: niente da fare")
        impronta["v"] = (200, 2)
        ver(not jw.da_far_ripartire((100, 1), None, 60.0) and jw.da_far_ripartire((100, 1), 50.0, 60.0),
            "programma cambiato e Jack fermo: il sottofondo riparte")
        L.update(ultimo=time.time() - 10)
        ver(not jw.da_far_ripartire((100, 1), 50.0, 60.0), "Jack ha lavorato dieci secondi fa: si aspetta")
        ver(jw.da_far_ripartire((100, 1), 0.0, jw.PAZIENZA_CAMBIO + 1), "dopo tante ore basta che non stia lavorando adesso")
        L.update(in_corso=1)
        ver(not jw.da_far_ripartire((100, 1), 50.0, 60.0) and not jw.da_far_ripartire((100, 1), 0.0, jw.PAZIENZA_CAMBIO + 1),
            "mai a meta' di un lavoro")
        L.update(in_corso=0, ultimo=0.0)
        impronta["v"] = None
        ver(not jw.da_far_ripartire((100, 1), 50.0, 60.0) and not jw.da_far_ripartire(None, 50.0, 60.0),
            "nell'attimo in cui il file viene cambiato: si aspetta")

        class FermoFinto:
            """Come threading.Event, ma ogni attesa e' un giro (senza aspettare davvero) e puo' far succedere qualcosa."""

            def __init__(self, giri):
                self.giri, self.fermato = list(giri), False

            def wait(self, secondi=None):
                if self.fermato or not self.giri:
                    return True
                succede = self.giri.pop(0)
                if succede:
                    succede()
                return False

            def set(self):
                self.fermato = True

            def is_set(self):
                return self.fermato

        controlli, riaccesi, spenti = [], [], []
        jw.aggiorna_da_solo = lambda: controlli.append(1)
        jw.accendi_sfondo = lambda in_piu=(): riaccesi.append(in_piu)
        jw.spegni_comunque = lambda secondi=20: spenti.append(secondi)
        jw.PRIMO_CONTROLLO = 0
        impronta["v"] = (100, 1)
        fermo = FermoFinto([None, None, None])
        jw.sorveglia_aggiornamenti(fermo)
        ver(controlli == [1] and not riaccesi and not spenti and not fermo.fermato,
            "il sottofondo cerca l'aggiornamento da solo (una volta ogni tante ore, non a ogni giro)", controlli)
        controlli.clear()
        fermo = FermoFinto([None,
                            lambda: (impronta.update(v=(200, 2)), L.update(in_corso=1)),  # aggiornato mentre Jack lavora
                            None,
                            lambda: L.update(in_corso=0, ultimo=0.0),                     # lavoro finito da un pezzo
                            None, None])
        jw.sorveglia_aggiornamenti(fermo)
        ver(controlli == [1] and riaccesi == [("--dopo",)] and spenti == [20] and fermo.fermato and len(fermo.giri) == 2,
            "programma cambiato: aspetta che Jack finisca, accende il sottofondo nuovo e spegne questo", (controlli, riaccesi, spenti, fermo.giri))

        def rotto():
            raise RuntimeError("niente rete")

        jw.aggiorna_da_solo = rotto
        impronta["v"] = (100, 1)
        riaccesi.clear()
        fermo = FermoFinto([None, None])
        jw.sorveglia_aggiornamenti(fermo)
        ver(not riaccesi and not fermo.fermato, "un intoppo nel controllo non ferma il sottofondo")
    finally:
        jw.impronta_programma, jw.aggiorna_da_solo, jw.accendi_sfondo, jw.spegni_comunque = impronta_vera, aggiorna_vero, accendi_vero, spegni_vero
        jw.PRIMO_CONTROLLO = primo_vero
        L.update(in_corso=0, ultimo=0.0)
    ver(jw.impronta_programma() is not None and jw.PRIMO_CONTROLLO >= 60 and jw.ATTESA_CAMBIO > 20, "tempi veri: mai controlli a raffica")

    # Il posto dell'unico sottofondo: quello nuovo aspetta che il vecchio glielo lasci.
    porta_vera, attesa_vera = jw.PORTA_SFONDO, jw.ATTESA_CAMBIO
    try:
        jw.PORTA_SFONDO = porta_libera()
        primo = jw._posto_unico(False)
        t = time.monotonic()
        ver(primo is not None and jw.sfondo_acceso() and jw._posto_unico(False) is None and time.monotonic() - t < 1.5,
            "un solo sottofondo: il secondo se ne va subito")
        jw.ATTESA_CAMBIO = 8
        threading.Timer(1.2, primo.close).start()
        t = time.monotonic()
        secondo = jw._posto_unico(True)
        ver(secondo is not None and 0.5 < time.monotonic() - t < 7, "quello nuovo dopo un aggiornamento aspetta il suo turno", time.monotonic() - t)
        if secondo:
            secondo.close()
        ver(not jw.sfondo_acceso(), "…e alla fine il posto e' libero")
    finally:
        jw.PORTA_SFONDO, jw.ATTESA_CAMBIO = porta_vera, attesa_vera
    # Il sottofondo vecchio esce comunque, anche se l'icona non si chiude.
    usciti = []
    exit_vero = os._exit

    def exit_finto(codice):
        usciti.append(codice)

    jw.os._exit = exit_finto
    try:
        if jw.os._exit is exit_finto:  # mai quello vero: chiuderebbe la prova
            jw.spegni_comunque(0.05)
            time.sleep(0.5)
    finally:
        jw.os._exit = exit_vero
    ver(usciti == [0], "il sottofondo vecchio si spegne comunque dopo poco", usciti)

    # ------------------------------------------------------------------ Jack.exe --prova (lo usano le build)
    esito = PROVA / "prova.txt"
    os.environ["JACK_PROVA_ESITO"] = str(esito)
    import_vero = importlib.import_module
    try:
        importlib.import_module = lambda nome: types.ModuleType(nome)
        ver(jw.prova() == 0 and esito.read_text(encoding="utf-8") == "ok", "--prova: tutti i pezzi ci sono")

        def manca(nome):
            if nome == "websockets":
                raise ImportError("No module named 'websockets'")
            return types.ModuleType(nome)

        importlib.import_module = manca
        ver(jw.prova() == 1 and "websockets" in esito.read_text(encoding="utf-8"), "--prova: dice che cosa manca", esito.read_text(encoding="utf-8"))
        agente_vero = jw.agente_pc
        jw.agente_pc = None
        try:
            importlib.import_module = lambda nome: types.ModuleType(nome)
            ver(jw.prova() == 1 and "agente_pc" in esito.read_text(encoding="utf-8"), "--prova: senza il collegamento del PC non passa")
        finally:
            jw.agente_pc = agente_vero
        from app import pc_vivo
        scrive_vero = pc_vivo._scrivi
        pc_vivo._scrivi = lambda img, qualita: "/9j/4AAQ"  # un JPEG: la libreria delle immagini e' senza WebP
        try:
            ver(jw.prova() == 1 and "schermo dal vivo" in esito.read_text(encoding="utf-8"), "--prova: senza immagini leggere per lo schermo dal vivo non passa", esito.read_text(encoding="utf-8"))
        finally:
            pc_vivo._scrivi = scrive_vero
    finally:
        importlib.import_module = import_vero
    esito.unlink(missing_ok=True)
    # Dal vero: il programma chiamato con --prova esce subito (niente finestra) e scrive l'esito.
    fatto = subprocess.run([sys.executable, str(RADICE / "desktop" / "jack_windows.py"), "--prova"], capture_output=True,
                           timeout=120, env={**os.environ, "JACK_PROVA_ESITO": str(esito)}, stdin=subprocess.DEVNULL)
    scritto = esito.read_text(encoding="utf-8") if esito.exists() else ""
    ver(fatto.returncode in (0, 1) and (scritto == "ok") == (fatto.returncode == 0) and scritto,
        "python jack_windows.py --prova: esce da solo con l'esito", fatto.returncode, scritto, fatto.stderr[-300:])
    os.environ.pop("JACK_PROVA_ESITO", None)

    # ------------------------------------------------------------------ il PC rifiutato riprova sempre piu' di rado
    R = agente_pc._RIFIUTI
    attese = []
    for volte in (0, 1, 2, 3, 9):
        R["volte"] = volte
        attese.append(agente_pc._attesa_dopo_fermata())
    R["volte"] = 0
    ver(attese == [30, 60, 600, 3600, 3600], "dopo un «no» definitivo: 1 minuto, 10 minuti, poi un'ora (prima: ogni 30 secondi per sempre)", attese)
    L.update(in_corso=0, ultimo=0.0)
    fermo_ora = not agente_pc.al_lavoro()
    L.update(ultimo=time.time() - 5)
    appena = agente_pc.al_lavoro(120) and not agente_pc.al_lavoro(2)
    L.update(in_corso=1, ultimo=0.0)
    ver(fermo_ora and appena and agente_pc.al_lavoro(0), "«Jack sta lavorando su questo PC?»: adesso, o da poco")
    L.update(in_corso=0, ultimo=0.0)
    agente_pc.salva_config(jw.INDIRIZZO, codice_di("mario"))
    os.utime(agente_pc._file_config(), (time.time() - 500, time.time() - 500))
    prima = agente_pc._quando_config()
    agente_pc.riprova_subito()
    ver(agente_pc._quando_config() != prima and agente_pc.leggi_config()["codice"] == codice_di("mario"),
        "riaprire Jack fa riprovare subito il sottofondo (senza cambiare il collegamento)")
    agente_pc.togli_config()
    agente_pc.riprova_subito()
    ver(not agente_pc.leggi_config(), "…e senza collegamento non succede niente")

    async def prova_agente():
        """L'agente vero contro un server finto sul computer: rifiuto, scollegamento, lavoro, codice nuovo."""
        import websockets
        copione = {"saluto": {}, "dopo": [], "ricevuti": []}

        async def gestore(ws, *_):
            copione["ricevuti"].append(json.loads(await ws.recv()))
            await ws.send(json.dumps(copione["saluto"]))
            for messaggio in copione["dopo"]:
                await ws.send(json.dumps(messaggio))
            try:
                async for testo in ws:
                    copione["ricevuti"].append(json.loads(testo))
            except Exception:  # noqa: BLE001 - il PC ha chiuso
                pass

        async def finche(condizione, secondi=15):
            fine = time.monotonic() + secondi
            while time.monotonic() < fine and not condizione():
                await asyncio.sleep(0.05)
            return condizione()

        async with websockets.serve(gestore, "127.0.0.1", 0) as server:
            base = f"http://127.0.0.1:{server.sockets[0].getsockname()[1]}"
            codice = codice_di("mario")
            agente_pc.segna_rifiuto(False)
            copione.update(saluto={"ok": False, "definitivo": True, "errore": "Codice di collegamento non più valido."}, dopo=[])
            await asyncio.wait_for(agente_pc.collegati(base, codice, threading.Event()), 20)
            await asyncio.wait_for(agente_pc.collegati(base, codice, threading.Event()), 20)
            saluto = copione["ricevuti"][0]
            ver(R["volte"] == 2 and agente_pc._attesa_dopo_fermata() == 600 and agente_pc.STATO["stato"] == "errore",
                "due «no» definitivi di fila: la prossima prova tra dieci minuti", R, agente_pc.STATO)
            ver(saluto.get("codice") == codice and len(saluto.get("pc_id") or "") >= 16 and saluto.get("versione"),
                "il PC si presenta con codice, identita' e versione", saluto)

            # Accolto, e poi il server gli dice «scollegati»: via il collegamento e via il si' dato qui.
            agente_pc.salva_config(base, codice)
            agente_pc.segna_confermato("mario")
            copione.update(saluto={"ok": True, "nome": "PC1", "pausa": False}, dopo=[{"tipo": "scollega"}])
            await asyncio.wait_for(agente_pc.collegati(base, codice, threading.Event()), 20)
            ver(R["volte"] == 0, "appena il server lo accoglie, il conto dei rifiuti riparte da zero", R)
            ver(not agente_pc.leggi_config() and agente_pc.rifiutato() and not agente_pc.confermato("mario"),
                "«Scollega per sempre» dal telefono: il PC toglie il collegamento e dimentica il si'")

            # Accolto: fa un lavoro (e intanto risulta «al lavoro») e salva il codice tutto suo che il server gli manda.
            agente_pc.segna_rifiuto(False)
            agente_pc.salva_config(base, codice)
            suo = codice_di("mario", "d", ".p235")
            durante = []

            def esegui_finto(azione, argomenti):
                durante.append((L["in_corso"], agente_pc.al_lavoro(0)))
                return {"ok": True, "fatto": azione}

            esegui_vero = pc_strumenti.esegui
            pc_strumenti.esegui = esegui_finto
            fermo = threading.Event()
            copione["ricevuti"].clear()
            copione.update(saluto={"ok": True, "nome": "PC1", "pausa": False},
                           dopo=[{"tipo": "codice", "codice": codice_di("eva")},  # di un altro account: da ignorare
                                 {"tipo": "codice", "codice": suo},
                                 {"tipo": "richiesta", "id": "7", "azione": "prova", "argomenti": {}}])
            try:
                compito = asyncio.create_task(agente_pc.collegati(base, codice, fermo))
                arrivato = await finche(lambda: any(m.get("tipo") == "esito" for m in copione["ricevuti"]))
                dopo_lavoro = (L["in_corso"], agente_pc.al_lavoro(120), agente_pc.al_lavoro(0))
                fermo.set()
                await asyncio.wait_for(compito, 20)
            finally:
                pc_strumenti.esegui = esegui_vero
            risposta_pc = [m for m in copione["ricevuti"] if m.get("tipo") == "esito"]
            ver(arrivato and risposta_pc[0].get("id") == "7" and risposta_pc[0]["esito"] == {"ok": True, "fatto": "prova"},
                "il PC fa il lavoro che gli chiede il server", copione["ricevuti"])
            ver(durante == [(1, True)] and dopo_lavoro == (0, True, False), "durante il lavoro risulta occupato, dopo no", durante, dopo_lavoro)
            ver(agente_pc.leggi_config()["codice"] == suo, "il codice tutto suo viene salvato (quello di un altro account no)",
                agente_pc.leggi_config())
        agente_pc.togli_config()

    asyncio.run(prova_agente())

    # ------------------------------------------------------------------ mouse e tastiera «dal telefono» non ci sono piu'
    schermo = (RADICE / "app" / "pc_schermo.py").read_text(encoding="utf-8")
    ver("def remoto(" not in schermo and "_TASTI_REMOTI" not in schermo and "_punto_relativo" not in schermo,
        "il codice che muoveva mouse e tastiera da lontano e' stato tolto")
    ramo = schermo.split('if nome == "remoto":', 1)[1].split("if nome ==", 1)[0]
    ver('"ok": False' in ramo and "pg." not in ramo and "remoto(" not in ramo, "l'azione «remoto» risponde solo che non c'e' piu'", ramo)
    if os.name == "nt":
        from app import pc_schermo
        mosso = []
        pg_vero = pc_schermo._pg
        pc_schermo._pg = lambda *a, **k: mosso.append(1)
        try:
            detto = pc_schermo.esegui("schermo_remoto", {"tipo": "clic", "x": 0.5, "y": 0.5})
        finally:
            pc_schermo._pg = pg_vero
        ver(detto.get("ok") is False and "non c'è più" in detto.get("errore", "") and not mosso and not hasattr(pc_schermo, "remoto"),
            "chiesta davvero al PC: rifiutata senza toccare il mouse", detto)

    # ------------------------------------------------------------------ le pagine
    code = (RADICE / "static" / "jackcode.js").read_text(encoding="utf-8")
    ver('if (id !== "ignora") localStorage.setItem("jack_code_modo", id);' in code
        and code.count('localStorage.setItem("jack_code_modo"') == 1 and "m.id === modoSalvato && !m.pericolo" in code,
        "«Ignora autorizzazioni» non si salva e non si riprende da una volta all'altra")
    ver("function controllaIgnora()" in code and code.count("controllaIgnora()") >= 4
        and "form.addEventListener(\"submit\", () => { controllaIgnora(); modoInviato = modoCode;" in code
        and "modo: () => { controllaIgnora(); return modoCode; }" in code,
        "…e vale solo per la sessione in cui e' stata accesa (controllato a ogni invio e a ogni cambio di sessione)")
    ver("if (dopo && dopo.annullato) return { errore:" in code
        and code.index("dopo.annullato) return") < code.index("if (dopo && !dopo.configurato) return"),
        "la pagina dice «annullato» quando sul computer hanno risposto no")
    ver("schermo_remoto" not in code and "/api/code/schermo/remoto" not in code, "la pagina non chiede piu' mouse e tastiera da lontano")
    scarica = (RADICE / "static" / "scarica.html").read_text(encoding="utf-8")
    mac_nota = scarica.split("avviso:", 1)[1].split("\n", 1)[0] if "avviso:" in scarica else ""
    ver(all(x in mac_nota for x in ("Da sapere sul Mac", "la scheda in alto a destra", "il pulsante per fermarlo", "angolo in alto a sinistra", "Stop"))
        and "[s.nota, s.avviso].filter(Boolean).map(nota)" in scarica, "/scarica dice chiaro che cosa manca ancora sul Mac", mac_nota)
    ver(not re.search(r"\b(Claude|GPT|Gemini|Grok|OpenAI|Anthropic)\b", mac_nota), "niente nomi di AI nella nota")

    # ------------------------------------------------------------------ le build
    flussi = {n: (RADICE / ".github" / "workflows" / f"build-{n}.yml").read_text(encoding="utf-8") for n in ("windows", "mac", "linux", "android")}
    PUBBLICA = "bash scripts/pubblica_rilascio.sh jack-"
    for nome, testo in flussi.items():
        ver(PUBBLICA + nome in testo and "action-gh-release" not in testo, f"build {nome}: pubblica lo strumento di GitHub, non un pezzo di altri")
    librerie = (RADICE / "desktop" / "librerie.txt").read_text(encoding="utf-8")
    fissate = lambda t, *nomi: ("pip install --quiet --require-hashes" in t and "-r desktop/librerie.txt" in t  # noqa: E731
                                and all(re.search(rf"(?mi)^{p}==\d", librerie) for p in nomi))
    w, m, l, a = flussi["windows"], flussi["mac"], flussi["linux"], flussi["android"]
    difese = ("pc_guardia", "gesti_delicati", "chi_paga", "rischi", "parole_pc", "pc_git", "pacchetti_noti", "permessi_code", "pc_pagina", "pc_browser")
    ver(all(f'- "app/{x}.py"' in t for t in (w, m, l) for x in difese), "le build ripartono anche quando cambia solo una difesa del PC",
        [(n, x) for n, t in flussi.items() if n != "android" for x in difese if f'- "app/{x}.py"' not in t])
    ver(w.index("Compila Jack.exe") < w.index('-ArgumentList "--prova"') < w.index("Firma Jack.exe") < w.index(PUBBLICA)
        and "throw" in w and "JACK_PROVA_ESITO" in w, "build Windows: Jack.exe si prova prima di firmarlo e pubblicarlo")
    ver(fissate(w, "pywebview", "websockets", "mss", "pillow", "pyautogui", "comtypes", "pystray", "cryptography", "pyinstaller")
        and "--no-binary pyinstaller" in w and 'PYINSTALLER_COMPILE_BOOTLOADER: "1"' in w,
        "build Windows: versioni delle librerie fissate, e il lanciatore di PyInstaller si costruisce ancora qui")
    ver("hashFiles('arrivo/dist/Jack.exe.firma') == ''" in w and "rm -f arrivo/desktop/versione.txt" in w
        and "gh release delete-asset jack-windows versione.txt" in w and "|| true" in w
        and w.index("Firma Jack.exe") < w.index("Senza firma, niente versione pubblicata") < w.index(PUBBLICA)
        and "if [ -f arrivo/dist/Jack.exe.firma ]; then file+=(arrivo/dist/Jack.exe.firma arrivo/desktop/versione.txt); fi" in w,
        "build Windows: senza firma non si pubblica la versione (i PC non scaricano per niente)")
    ver("jack_windows.py" in w and "dist/Jack.exe" in w, "build Windows: il resto e' com'era")
    ver(m.index("codesign --verify") < m.index("Contents/MacOS/Jack --prova") < m.index("name: Comprimi") < m.index(PUBBLICA)
        and "exit 1" in m, "build Mac: Jack.app si prova prima di comprimerlo e pubblicarlo")
    ver(fissate(m, "pywebview", "websockets", "mss", "pillow", "pyautogui", "pyobjc-framework-quartz", "pyobjc-framework-vision", "pyinstaller")
        and re.search(r"(?m)^cryptography==48\.0\.1 ; platform_machine == 'x86_64' and sys_platform == 'darwin'", librerie) and "--only-binary cryptography,pillow" in m,
        "build Mac: versioni fissate, e per i Mac con Intel l'ultima cryptography che gira ancora li'")
    ver("--exclude-module mss.linux" in m and m.index("Gira anche sui Mac di qualche anno fa") < m.index(PUBBLICA),
        "build Mac: non si pubblica se dentro c'e' qualcosa che vuole un macOS troppo nuovo")
    ver(l.index("--prova") < l.index("prova_app_linux.py \"./") < l.index("name: Firma il pacchetto") < l.index(PUBBLICA) and "exit 1" in l,
        "build Linux: Jack si prova, finestra compresa, prima di firmarlo e pubblicarlo")
    apre = (RADICE / "scripts" / "pc_finti" / "prova_app_linux.py").read_text(encoding="utf-8")
    ver("shutil.copy2(sys.argv[1], cartella)" in apre and "cartella.chmod(0o555)" in apre
        and l.index("prova_app_linux.py \"./") < l.index("tail -c 55") < l.index("name: Firma il pacchetto"),
        "build Linux: nella prova Jack non si cambia con quello che c'e' online, e si pubblica solo il file appena costruito")
    ver(fissate(l, "pywebview", "PyQt6", "PyQt6-WebEngine", "websockets", "mss", "pillow", "python-xlib", "jeepney", "cryptography", "pyinstaller")
        and "sha256sum -c -" in l, "build Linux: versioni fissate, e il motore dell'AppImage controllato")
    ver("JACK-VERSIONE:%s" in l and l.index("JACK-VERSIONE:%s") < l.index("--prova") and "versione-${{ matrix.nome }}.txt" in l
        and "gh release delete-asset jack-linux" in l, "build Linux: la versione sta in fondo al file, e la firma di quello di prima si toglie")
    ver("cp arrivo/Jack-Mac-Intel.zip arrivo/Jack-Mac-Apple.zip" in m and "macos-14" not in m.replace("La 14 GitHub", "")
        and "versione-${{ matrix.nome }}.txt" in m, "build Mac: il resto e' com'era")
    ver(a.index("name: Compila APK") < a.index("with zipfile.ZipFile(nome) as z:") < a.index(PUBBLICA)
        and "AndroidManifest.xml" in a and "testzip" in a, "build Android: l'APK si controlla prima di pubblicarlo")
    try:
        import yaml
    except ImportError:
        yaml = None
    if yaml:
        for nome, testo in flussi.items():
            lavori = yaml.safe_load(testo)["jobs"]
            costruiscono = {k: v for k, v in lavori.items() if not k.startswith("pubblica")}
            for quale, lavoro in costruiscono.items():   # il Mac ne ha uno per tipo, e chi riprova se GitHub non trova la macchina
                passi = lavoro["steps"]
                nomi = [str(p.get("name") or p.get("uses")) for p in passi]
                prova_i = next(i for i, n in enumerate(nomi) if n.startswith("Prova minima"))
                passa_i = next(i for i, p in enumerate(passi) if str(p.get("uses")).startswith("actions/upload-artifact@"))
                ver(prova_i < passa_i and passi[prova_i].get("run") and "if" not in passi[prova_i] and all(isinstance(p, dict) for p in passi)
                    and passi[passa_i]["with"]["if-no-files-found"] == "error" and not any(PUBBLICA in str(p.get("run")) for p in passi),
                    f"build {nome} ({quale}): si passa a chi pubblica solo quello che ha superato la prova", nomi)
            for quale, lavoro in lavori.items():
                if quale not in costruiscono:
                    aspetta = lavoro["needs"] if isinstance(lavoro["needs"], list) else [lavoro["needs"]]
                    passi = lavoro["steps"]
                    ver(set(aspetta) <= set(costruiscono) and sum(PUBBLICA in str(p.get("run")) for p in passi) in (1, 2)
                        and any(str(p.get("uses")).startswith("actions/download-artifact@") for p in passi),
                        f"build {nome} ({quale}): pubblica quello che gli hanno passato", aspetta)
finally:
    agente_pc.avvia_in_thread, agente_pc.ferma_thread = avvia_vero, ferma_vero
    shutil.rmtree(PROVA, ignore_errors=True)

print("\nTUTTO OK" if ok else "\nQUALCOSA NON VA")
sys.exit(0 if ok else 1)
