"""Jack Code: il PC si collega a Jack online e fa quello che Jack gli chiede.

Gira sul PC dell'utente, in Jack.exe (desktop/jack_windows.py) o nell'app di Jack sul PC
(il server locale lo avvia da solo se il PC e' stato collegato). Si collega a <server>/ws/pc col
codice di collegamento dell'account, resta in ascolto e si ricollega da solo se cade la rete o
il server si riavvia. Le operazioni vere stanno in app/pc_strumenti.py, che decide da se' cosa
e' permesso (cartella della sessione, file con chiavi, copie di sicurezza).

La prima volta Jack chiede «Avviare la connessione?» (sul PC e sul telefono); poi il PC si collega da
solo. Si scollega «per ora» (in pausa: pausa.json, si riprende con un tocco da qualunque dispositivo)
o «per sempre» (niente piu' collegamento finche' non lo chiedi da questo PC). Resta salvato in collegamento.json, nella cartella dei
dati di Jack su questo PC; in Jack.exe lo tiene acceso un processo in sottofondo (Jack.exe --sfondo,
che parte con Windows), cosi' Jack ci lavora anche con la finestra chiusa.
Su un PC si collega una sola app di Jack alla volta (porta locale PORTA_TURNO): se ce ne sono due
(Jack.exe e l'app per sviluppatori) la seconda aspetta il suo turno invece di litigare.
Solo libreria standard + websockets: finisce anche dentro Jack.exe.
"""
from __future__ import annotations

import asyncio
import contextlib
import json
import os
import socket
import sys
import threading
import time
import uuid

from . import pc_strumenti

STATO = {"stato": "spento", "messaggio": "", "nome": "", "server": ""}
PORTA_TURNO = 8796
_turno: dict = {"s": None}


def prendi_turno() -> bool:
    """Questa app e' quella che collega il PC? (Una sola per computer.)"""
    if _turno["s"] is not None:
        return True
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", PORTA_TURNO))
        s.listen(1)
    except OSError:
        s.close()
        return False
    _turno["s"] = s
    return True


def _file_stato():
    return pc_strumenti.cartella_dati() / "stato_pc.json"


def _stato(**valori) -> None:
    """Aggiorna lo stato e lo scrive su file: la finestra di Jack.exe lo legge da li'."""
    STATO.update(valori)
    try:
        f = _file_stato()
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({**STATO, "quando": time.time(), "pid": os.getpid()}), encoding="utf-8")
    except OSError:
        pass


def leggi_stato() -> dict:
    """Lo stato scritto dal processo in sottofondo (vale se e' recente)."""
    try:
        dati = json.loads(_file_stato().read_text(encoding="utf-8"))
        if isinstance(dati, dict) and time.time() - float(dati.get("quando") or 0) < 90:
            return dati
    except (OSError, ValueError):
        pass
    return {"stato": "spento", "messaggio": "", "nome": ""}


def _file_rifiuto():
    return pc_strumenti.cartella_dati() / "non_collegare"


def rifiutato() -> bool:
    """L'utente ha scollegato questo PC: non si ricollega da solo."""
    return _file_rifiuto().exists()


def segna_rifiuto(si: bool) -> None:
    try:
        if si:
            _file_rifiuto().parent.mkdir(parents=True, exist_ok=True)
            _file_rifiuto().write_text("1", encoding="utf-8")
        else:
            _file_rifiuto().unlink(missing_ok=True)
    except OSError:
        pass


# «Scollega per ora»: il PC resta in linea solo per poterlo ricollegare, ma non fa niente di quello che Jack
# chiede. Sta su file: la finestra, l'app sul PC e «Jack in sottofondo» sono processi diversi. «da_dire» =
# cambiata qui, il server non lo sa ancora (glielo dice il collegamento, appena c'e').

def _file_pausa():
    return pc_strumenti.cartella_dati() / "pausa.json"


def _leggi_pausa() -> dict:
    try:
        dati = json.loads(_file_pausa().read_text(encoding="utf-8"))
        return dati if isinstance(dati, dict) else {}
    except (OSError, ValueError):
        return {}


def in_pausa() -> bool:
    return bool(_leggi_pausa().get("pausa"))


def metti_pausa(si: bool, da_dire: bool = True) -> None:
    try:
        if si or da_dire:
            _file_pausa().parent.mkdir(parents=True, exist_ok=True)
            _file_pausa().write_text(json.dumps({"pausa": bool(si), "da_dire": bool(da_dire)}), encoding="utf-8")
        else:
            _file_pausa().unlink(missing_ok=True)
    except OSError:
        pass
    if si:
        _ferma_schermo()


def _ferma_schermo() -> None:
    """Se Jack sta usando mouse e tastiera di questo PC, smette subito. (Solo se li sta usando: se no
    non si carica nemmeno il modulo dello schermo.)"""
    import sys
    if f"{__package__}.pc_schermo" not in sys.modules:
        return
    try:
        pc_strumenti.esegui("schermo_ferma", {})
    except Exception:  # noqa: BLE001
        pass


_addio = {"per_sempre": False}


def scollega_per_sempre() -> None:
    """Dal menu vicino all'orologio: il collegamento lo dice al server (cosi' il PC sparisce dall'elenco) e
    si chiude. Non si ricollega finche' non lo chiedi da questo PC."""
    _addio["per_sempre"] = STATO.get("stato") == "collegato"
    segna_rifiuto(True)  # prima il «non ricollegarti», poi via il collegamento: mai un attimo senza nessuno dei due
    _ferma_schermo()
    dimentica_conferma_attuale()
    togli_config()
    metti_pausa(False, da_dire=False)


def utente_del_codice(codice: str) -> str:
    """Di che account e' il codice salvato (serve a ricollegare il PC se cambia account)."""
    import base64
    parti = str(codice or "").split(".")
    if len(parti) not in (3, 4):
        return ""
    try:
        return base64.urlsafe_b64decode(parti[1] + "=" * (-len(parti[1]) % 4)).decode()
    except (ValueError, UnicodeDecodeError):
        return ""


# Gli account a cui chi sta davanti a questo PC ha gia' detto di si' (la finestrella di Jack.exe: vedi
# desktop/jack_windows.py, Ponte.collega_pc). La prima volta per ogni account si chiede sul computer; poi basta.

def _file_confermati():
    return pc_strumenti.cartella_dati() / "account_confermati.json"


def _confermati() -> list[str]:
    try:
        dati = json.loads(_file_confermati().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    utenti = dati.get("utenti") if isinstance(dati, dict) else None
    return [str(u) for u in utenti if u] if isinstance(utenti, list) else []


def confermato(utente: str) -> bool:
    """Questo PC e' gia' stato collegato a quell'account con un si' dato qui, sul computer?"""
    return bool(utente) and utente in _confermati()


def segna_confermato(utente: str) -> None:
    if not utente or confermato(utente):
        return
    try:
        f = _file_confermati()
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({"utenti": (_confermati() + [utente])[-20:]}), encoding="utf-8")
    except OSError:
        pass  # non ricordato: la prossima volta si richiede, niente di piu'


def dimentica_conferma(utente: str) -> None:
    """«Scollega per sempre»: per ricollegare questo PC a quell'account servira' di nuovo il si' dato qui."""
    from . import ricordo
    ricordo.cancella(utente)
    if not confermato(utente):
        return
    try:
        _file_confermati().write_text(json.dumps({"utenti": [u for u in _confermati() if u != utente]}), encoding="utf-8")
    except OSError:
        pass


def dimentica_conferma_attuale() -> None:
    """Come dimentica_conferma, per l'account a cui questo PC e' collegato adesso (da chiamare PRIMA di togli_config)."""
    try:
        cfg = leggi_config()
    except Exception:  # noqa: BLE001 - collegamento illeggibile: niente da dimenticare
        return
    if cfg:
        dimentica_conferma(utente_del_codice(cfg.get("codice") or ""))


def _file_config():
    return pc_strumenti.cartella_dati() / "collegamento.json"


def pc_id() -> str:
    """Un'identita' fissa per questo computer (la stessa per Jack.exe e per l'app sul PC)."""
    f = pc_strumenti.cartella_dati() / "pc_id.txt"
    try:
        testo = f.read_text(encoding="utf-8").strip()
        if len(testo) >= 16:
            return testo
    except OSError:
        pass
    nuovo = uuid.uuid4().hex
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(nuovo, encoding="utf-8")
    return nuovo


def _dpapi(dati: bytes, cifra: bool) -> bytes | None:
    """Windows: cifra (o decifra) con l'account di Windows (DPAPI). Copiato su un altro PC, o letto da un altro
    utente di Windows, il codice non vale niente. Fuori da Windows: None."""
    if os.name != "nt":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class _Blob(ctypes.Structure):
            _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

        buffer = ctypes.create_string_buffer(dati, len(dati))
        ingresso = _Blob(len(dati), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)))
        uscita = _Blob()
        funzione = ctypes.windll.crypt32.CryptProtectData if cifra else ctypes.windll.crypt32.CryptUnprotectData
        if not funzione(ctypes.byref(ingresso), None, None, None, None, 0x1, ctypes.byref(uscita)):  # niente finestre
            return None
        try:
            return ctypes.string_at(uscita.pbData, uscita.cbData)
        finally:
            ctypes.windll.kernel32.LocalFree(uscita.pbData)
    except Exception:  # noqa: BLE001 - DPAPI non disponibile: si resta col file protetto dai permessi
        return None


# Server di Jack online che hanno cambiato indirizzo -> quello nuovo (21/12/2026: da Render negli USA a Francoforte,
# accanto al database). Chi era collegato al vecchio passa al nuovo senza rifare niente.
SERVER_TRASLOCATI = {"https://jack-ai-koka.onrender.com": "https://jack-ai-eu.onrender.com"}

_LETTA: dict = {"chiave": None, "dati": None}  # l'ultima lettura di collegamento.json, finche' il file non cambia


def leggi_config() -> dict | None:
    """Il collegamento salvato. La si chiede ogni 1-2 secondi (sottofondo, icona vicino all'orologio): si rilegge e
    si decifra solo quando il file cambia, se no basta guardare la data del file."""
    try:
        f = _file_config()
        chiave = (str(f), f.stat().st_mtime_ns)
    except OSError:
        return None
    if chiave == _LETTA["chiave"]:
        return dict(_LETTA["dati"]) if _LETTA["dati"] else None
    dati = _leggi_config_dal_file(f)
    nuovo = SERVER_TRASLOCATI.get(str((dati or {}).get("server", "")).rstrip("/"))
    if nuovo:
        # PC collegato al server di prima: si sposta da solo su quello nuovo (stesso codice, la chiave e' la stessa).
        try:
            salva_config(nuovo, dati["codice"])
            return leggi_config()
        except OSError:
            dati = {**dati, "server": nuovo}
    _LETTA.update(chiave=chiave, dati=dati)
    return dict(dati) if dati else None


def _leggi_config_dal_file(f) -> dict | None:
    try:
        dati = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if isinstance(dati, dict) and dati.get("codice_cifrato") and not dati.get("codice"):
        import base64
        try:
            chiaro = _dpapi(base64.b64decode(dati["codice_cifrato"]), cifra=False)
        except ValueError:
            chiaro = None
        dati = {**dati, "codice": chiaro.decode("utf-8", "replace") if chiaro else ""}
    if isinstance(dati, dict) and str(dati.get("server", "")).startswith(("https://", "http://")) and dati.get("codice"):
        return dati
    return None


def _quando_config() -> int:
    try:
        return _file_config().stat().st_mtime_ns
    except OSError:
        return 0


def salva_config(server: str, codice: str) -> None:
    """Il codice non resta in chiaro: su Windows cifrato con l'account di Windows; altrove il file e' leggibile
    solo dal proprietario."""
    import base64
    f = _file_config()
    f.parent.mkdir(parents=True, exist_ok=True)
    cifrato = _dpapi(codice.encode("utf-8"), cifra=True)
    dati = {"server": server.rstrip("/")}
    if cifrato:
        dati["codice_cifrato"] = base64.b64encode(cifrato).decode()
    else:
        dati["codice"] = codice
    # Fuori da Windows il file nasce gia' solo del proprietario: mai leggibile dagli altri, neanche per un attimo.
    with open(f, "w", encoding="utf-8", opener=lambda p, modo: os.open(p, modo, 0o600)) as scritto:
        if os.name != "nt":
            with contextlib.suppress(OSError):  # certi dischi non hanno i permessi
                os.fchmod(scritto.fileno(), 0o600)  # se c'era gia', con permessi piu' larghi
        scritto.write(json.dumps(dati))
    # Due salvataggi nello stesso istante lasciano al file la stessa data: senza questo leggi_config darebbe
    # ancora il collegamento di prima (lo si e' visto nelle prove, una volta su due).
    _LETTA.update(chiave=None, dati=None)


def togli_config() -> None:
    try:
        _file_config().unlink()
    except OSError:
        pass


def riprova_subito() -> None:
    """Chi apre Jack su questo PC non aspetta: il servizio in sottofondo vede il collegamento «toccato» e riprova
    adesso, anche se il server l'aveva rifiutato e stava aspettando (vedi servizio)."""
    try:
        os.utime(_file_config(), None)
    except OSError:
        pass


def _indirizzo_ws(server: str) -> str:
    server = server.rstrip("/")
    if server.startswith("https://"):
        return "wss://" + server[len("https://"):] + "/ws/pc"
    return "ws://" + server.removeprefix("http://") + "/ws/pc"


# Che cosa sta facendo Jack su questo PC: chi deve far ripartire il programma (un aggiornamento, vedi
# desktop/jack_windows.py) lo fa solo quando non c'e' niente in corso, mai a meta' di un lavoro.
_LAVORO: dict = {"in_corso": 0, "ultimo": 0.0}
AVVISA = None  # mostra una notifica su questo computer: la mette chi sa farlo (desktop/jack_windows.py, sul Mac)


def al_lavoro(riposo: float = 120) -> bool:
    """Jack sta facendo qualcosa su questo PC adesso, o l'ha fatto negli ultimi `riposo` secondi?"""
    return _LAVORO["in_corso"] > 0 or time.time() - _LAVORO["ultimo"] < riposo or bool(riposo and _accese(True))


def _accese(conta: bool = False) -> int:
    """I programmi in sottofondo (attivita.py): quanti sono, o (senza «conta») si fermano tutti."""
    modulo = sys.modules.get(f"{__package__}.attivita")
    if not modulo:
        return 0
    return modulo.accese() if conta else modulo.ferma_tutte() or 0


# Rifiuti definitivi di fila (codice scaduto, account senza Jack Code): piu' sono, piu' si aspetta prima di riprovare.
# Prima si riprovava ogni 30 secondi per sempre, e ogni tentativo fa leggere l'account al server.
_RIFIUTI: dict = {"volte": 0}
ATTESE_RIFIUTO = (60, 600, 3600)  # secondi: dopo il primo, il secondo e dal terzo rifiuto in poi


# Render (piano gratuito) spegne il server dopo 15 minuti senza visite HTTP, e la sveglia di GitHub (ogni 10
# minuti sulla carta) gira davvero ogni 3-6 ore (controllato il 21/12): finche' un PC e' collegato, una visita
# a /salute ogni 10 minuti lo tiene sveglio. Il collegamento aperto (websocket) da solo non basta di sicuro.
VISITA_OGNI = 600


def _visita(server: str) -> None:
    import urllib.request
    try:
        indirizzo = server.rstrip("/") if server.startswith(("http://", "https://")) else "https://" + server.rstrip("/")
        urllib.request.urlopen(indirizzo + "/salute", timeout=30).read(64)
    except Exception:  # noqa: BLE001 - e' solo una sveglia
        pass


def _attesa_dopo_fermata() -> int:
    """Quanti secondi aspetta il servizio prima di far ripartire un collegamento che si e' fermato."""
    volte = _RIFIUTI["volte"]
    return ATTESE_RIFIUTO[min(volte, len(ATTESE_RIFIUTO)) - 1] if volte > 0 else 30


def ritrova_browser() -> None:
    """Il browser di Jack rimasto acceso da prima (Jack aggiornato o chiuso di colpo) si tiene d'occhio: senza finestre non si
    vedrebbe, ma terrebbe occupata la memoria. Se e' spento non si carica nemmeno il modulo."""
    if (pc_strumenti.cartella_dati() / "browser" / "DevToolsActivePort").exists():
        from . import pc_browser
        threading.Thread(target=pc_browser.ritrova, daemon=True, name="jack-ritrova-browser").start()


async def collegati(server: str, codice: str, fermo: threading.Event | None = None) -> None:
    import websockets

    _stato(server=server.rstrip("/"))
    attesa = 2
    serratura = asyncio.Lock()
    # Un'altra app di Jack sta gia' collegando questo PC: si aspetta il turno.
    while not prendi_turno():
        _stato(stato="altrove", messaggio="Questo PC è già collegato da un'altra app di Jack.")
        for _ in range(30):
            if fermo and fermo.is_set():
                return
            await asyncio.sleep(1)

    ritrova_browser()
    if os.name != "nt":
        threading.Thread(target=pc_strumenti.leggi_strade, daemon=True, name="jack-strade").start()

    async def rispondi(ws, dati: dict) -> None:
        if in_pausa():
            esito = {"ok": False, "pausa": True, "errore": "Questo PC è scollegato per ora."}
        else:
            guarda = str(dati.get("azione") or "") in ("attivita_leggi", "attivita_elenco")   # il Terminale aperto non e' un lavoro in corso
            _LAVORO["in_corso"] += not guarda
            try:
                esito = await asyncio.to_thread(pc_strumenti.esegui, str(dati.get("azione") or ""), dati.get("argomenti") or {})
            except Exception as exc:  # noqa: BLE001 - qualunque guaio: senza una risposta il server la aspettava cinque minuti
                esito = {"ok": False, "errore": f"Sul computer qualcosa e' andato storto ({type(exc).__name__}: {str(exc)[:200]}). Guarda com'e' adesso prima di riprovare."}
            finally:
                _LAVORO["in_corso"] -= not guarda
                if not guarda:
                    _LAVORO["ultimo"] = time.time()
        async with serratura:
            await ws.send(json.dumps({"tipo": "esito", "id": dati.get("id"), "esito": esito}, ensure_ascii=False))

    async def notifica(ws, dati: dict) -> None:
        """Anche con «Scollega per ora»: quello ferma le mani di Jack sul computer, non gli avvisi che l'utente ha acceso."""
        try:
            fatto = bool(AVVISA) and await asyncio.to_thread(AVVISA, dati)
        except Exception:  # noqa: BLE001
            fatto = False
        async with serratura:
            await ws.send(json.dumps({"tipo": "esito", "id": dati.get("id"), "esito": {"ok": bool(fatto)}}))

    while not (fermo and fermo.is_set()):
        _stato(stato="collegamento", messaggio="Mi collego")
        try:
            async with websockets.connect(_indirizzo_ws(server), max_size=16 * 2**20, ping_interval=20,
                                          ping_timeout=40, open_timeout=60) as ws:
                pausa = _leggi_pausa()
                await ws.send(json.dumps({"codice": codice, "pc_id": pc_id(), "host": socket.gethostname(),
                                          "sistema": pc_strumenti.info()["sistema"],
                                          "versione": pc_strumenti.VERSIONE,
                                          **({"vuole_accesso": True} if _accesso_voluto() else {}),
                                          **({"pausa": bool(pausa.get("pausa"))} if pausa.get("da_dire") else {})}))
                ciao = json.loads(await asyncio.wait_for(ws.recv(), 60))
                if not ciao.get("ok"):
                    _stato(stato="errore", messaggio=ciao.get("errore") or "Collegamento rifiutato.")
                    if ciao.get("definitivo"):
                        _RIFIUTI["volte"] += 1  # il servizio riprova, ma sempre piu' di rado (vedi servizio)
                        return
                    raise ConnectionError(STATO["messaggio"])
                if "pausa" in ciao and _leggi_pausa() == pausa:  # vale quella del server (puo' averla cambiata il telefono)
                    metti_pausa(bool(ciao["pausa"]), da_dire=False)
                _stato(stato="collegato", nome=ciao.get("nome") or "", messaggio="")
                _RIFIUTI["volte"] = 0
                attesa = 2

                async def sorveglia() -> None:
                    """Chi lo scollega (o cambia codice) chiude subito; la pausa messa qui si dice al server."""
                    ultima_visita = 0.0
                    accesso_chiesto = False
                    while not (fermo and fermo.is_set()):
                        if not accesso_chiesto and _accesso_senza_codice():
                            # «Accesso da lontano» appena acceso dal menu: il codice per il servizio, senza ricollegarsi
                            accesso_chiesto = True
                            async with serratura:
                                await ws.send(json.dumps({"tipo": "vuole_accesso"}))
                        if time.time() - ultima_visita > VISITA_OGNI:
                            ultima_visita = time.time()
                            asyncio.get_running_loop().run_in_executor(None, _visita, server)
                        p = _leggi_pausa()
                        if p.get("da_dire"):
                            async with serratura:
                                await ws.send(json.dumps({"tipo": "pausa", "valore": bool(p.get("pausa"))}))
                            if _leggi_pausa() == p:
                                metti_pausa(bool(p.get("pausa")), da_dire=False)
                        await asyncio.sleep(1)
                    if _addio["per_sempre"]:
                        _addio["per_sempre"] = False
                        async with serratura:
                            await ws.send(json.dumps({"tipo": "dimentica"}))
                    await ws.close()

                async def manda_rete() -> None:
                    """Le schede di rete di questo PC: servono per accenderlo da lontano (o per accenderne un altro
                    della stessa casa). PowerShell ci mette 1-2 secondi: si legge in un thread, al massimo ogni 6 ore."""
                    try:
                        from . import pc_rete
                        rete = await asyncio.to_thread(pc_rete.per_server)
                        if rete is not None:
                            async with serratura:
                                await ws.send(json.dumps({"tipo": "rete", "rete": rete}))
                    except Exception:  # noqa: BLE001 - senza, il PC si accende solo a mano (come prima)
                        pass

                guardia = asyncio.create_task(sorveglia())
                rete_mandata = asyncio.create_task(manda_rete())
                try:
                    async for testo in ws:
                        if fermo and fermo.is_set():
                            await asyncio.wait({guardia}, timeout=3)  # prima finisce di salutare il server
                            return
                        try:
                            dati = json.loads(testo)
                        except ValueError:
                            continue
                        tipo = dati.get("tipo")
                        if tipo == "richiesta":
                            asyncio.create_task(rispondi(ws, dati))
                        elif tipo == "avviso":
                            asyncio.create_task(notifica(ws, dati))
                        elif tipo == "nome":
                            _stato(nome=str(dati.get("nome") or ""))
                        elif tipo == "codice":  # il codice del periodo nuovo (quello vecchio scade): si salva
                            nuovo = str(dati.get("codice") or "")
                            if nuovo.startswith("jackpc.") and utente_del_codice(nuovo) == utente_del_codice(codice):
                                codice = nuovo
                                if _thread["fermo"] is fermo:
                                    _thread["codice"] = nuovo  # cosi' il sottofondo non riparte per il cambio
                                cfg = leggi_config()
                                if cfg and cfg.get("server", "").rstrip("/") == server.rstrip("/"):
                                    salva_config(server, nuovo)
                        elif tipo == "pausa":
                            metti_pausa(bool(dati.get("valore")), da_dire=False)
                        elif tipo == "codice_accesso" and _accesso_voluto():
                            # il codice del servizio dell'accesso da lontano (vale solo per quello): cifrato col PC
                            from . import pc_accesso
                            await asyncio.to_thread(pc_accesso.salva_codice, pc_strumenti.cartella_dati(),
                                                    str(dati.get("codice") or ""), pc_id())
                        elif tipo == "scollega":
                            segna_rifiuto(True)  # tolto dall'elenco dei PC: non si ricollega da solo (prima di tutto)
                            await asyncio.to_thread(_accese)
                            _ferma_schermo()
                            dimentica_conferma(utente_del_codice(codice))  # per ricollegarlo servira' il si' dato qui
                            togli_config()
                            metti_pausa(False, da_dire=False)
                            _stato(stato="spento", messaggio="Scollegato da Jack online.")
                            return
                finally:
                    guardia.cancel()
                    rete_mandata.cancel()
                    if domande := sys.modules.get(f"{__package__}.cornice_domanda"):
                        domande.via_tutte()  # la risposta data li' non arriverebbe a nessuno: si richiudono
        except asyncio.CancelledError:
            raise
        except Exception:
            if STATO["stato"] != "errore":
                _stato(stato="collegamento", messaggio="Connessione persa: riprovo")
        if fermo and fermo.is_set():
            break
        await asyncio.sleep(attesa)
        attesa = min(attesa * 2, 30)
    if fermo is None or _thread.get("fermo") in (None, fermo):  # se e' gia' partito un collegamento nuovo, parla lui
        _stato(stato="spento")


def _accesso_voluto() -> bool:
    """«Accesso da lontano» acceso su questo PC (menu di Jack vicino all'orologio, solo Windows)."""
    return os.name == "nt" and (pc_strumenti.cartella_dati() / "accesso_attivo").exists()


def _accesso_senza_codice() -> bool:
    return _accesso_voluto() and not (pc_strumenti.cartella_dati() / "accesso.json").exists()


# ------------------------------------------------------------------ in un thread (Jack.exe)

_thread: dict = {"t": None, "fermo": None, "codice": ""}


def avvia_in_thread(server: str, codice: str) -> None:
    """Avvia (o riavvia, se il codice e' cambiato) il collegamento in sottofondo."""
    t = _thread["t"]
    if t and t.is_alive():
        if _thread["codice"] == codice:
            return
        _thread["fermo"].set()
    fermo = threading.Event()
    nuovo = threading.Thread(target=lambda: asyncio.run(collegati(server, codice, fermo)), daemon=True, name="jack-pc")
    _thread.update(t=nuovo, fermo=fermo, codice=codice)
    nuovo.start()


def ferma_thread() -> None:
    if _thread["fermo"]:
        _thread["fermo"].set()
    _thread["codice"] = ""
    _stato(stato="spento", messaggio="")


def servizio(server: str, fermo: threading.Event) -> None:
    """Jack.exe in sottofondo: tiene il PC collegato secondo collegamento.json (che la finestra di
    Jack scrive e toglie) finche' non lo si chiude. Si accorge da solo dei cambi."""
    attuale, scritta, vivo = None, 0, 0.0
    server = SERVER_TRASLOCATI.get(server.rstrip("/"), server)  # un Jack.exe vecchio col server di prima
    while not fermo.is_set():
        cfg = leggi_config()
        adesso = _quando_config()
        codice = cfg["codice"] if cfg and cfg.get("server", "").rstrip("/") == server.rstrip("/") else None
        if codice != attuale:
            if codice:
                avvia_in_thread(server, codice)
            else:
                ferma_thread()
            attuale, scritta = codice, adesso
        elif codice and not (_thread["t"] and _thread["t"].is_alive()):
            # Il collegamento si e' fermato (es. codice non piu' valido): riprova piu' tardi, o subito se
            # intanto hai toccato «Collega» o riaperto Jack (config riscritta, magari con lo stesso codice).
            # Dopo un «no» definitivo del server si aspetta sempre di piu' (1 minuto, 10 minuti, poi 1 ora).
            attuale = None
            for secondo in range(_attesa_dopo_fermata()):
                if _quando_config() != scritta:
                    _RIFIUTI["volte"] = 0  # l'hai chiesto tu: si riparte da capo
                    break
                if fermo.wait(1):
                    break
                if secondo % 20 == 19:
                    _stato()  # «sono vivo» anche mentre aspetta: la finestra continua a leggere il motivo del rifiuto
            continue
        if (STATO["stato"] != "spento" or codice) and time.monotonic() - vivo > 20:
            _stato()  # «sono vivo» (vale 90 secondi): la finestra sa che il sottofondo c'e'. I cambi si scrivono subito.
            vivo = time.monotonic()
        fermo.wait(1.5)
    ferma_thread()
