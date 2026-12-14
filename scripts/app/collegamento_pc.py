"""Collegamento tra il server di Jack (Render o mini PC) e il PC dell'utente, per Jack Code.

Lato server: il PC si collega a /ws/pc-agente con un codice di collegamento e resta in
attesa; quando Jack Code deve agire sul PC (leggere/modificare file, eseguire codice,
aprire il browser...) il server gli manda il comando e aspetta il risultato.

Lato PC (app di Windows / server locale): agente() si collega al server, riceve i comandi
e li esegue con app/pc.py, nelle cartelle consentite su QUEL PC. Si ricollega da solo.

Il codice di collegamento e' un segreto firmato dal server e legato all'account: il server non
deve ricordarselo. Le conferme per le azioni rischiose restano quelle di Jack.
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import os
import secrets
import socket
import subprocess
import sys
import time
from pathlib import Path

from . import config, preferenze, navigatore, schermo_live, storage, users

# ------------------------------------------------------------------ lato server

# utente -> {computer (nome di Windows): {"ws", "da", "attese": {id: Future}}}. Un account puo' avere
# piu' PC accesi insieme; ognuno ha un nome scelto dall'utente (PC1, PC2... di partenza).
_AGENTI: dict[str, dict[str, dict]] = {}
ATTESA_MASSIMA = 360  # un comando lungo arriva a 300 secondi


# Il codice non si salva da nessuna parte: e' la firma (con SECRET_KEY) del nome utente, quindi
# vale anche dopo che il server si riavvia o viene ripubblicato (su Render il disco si azzera:
# con i codici su file il PC risultava "scollegato" a ogni riavvio). Con un database vero entra
# nella firma anche l'impronta della password: cambiarla scollega i PC.
def _firma(utente: str) -> str | None:
    u = users.ottieni_utente(utente)
    if not u or users.e_bloccato(u) or not config.SECRET_KEY:
        return None
    versione = (u.get("password_hash") or "") if storage.is_persistente() else ""
    testo = f"pc|{utente}|{versione}".encode()
    return hmac.new(config.SECRET_KEY.encode(), testo, hashlib.sha256).hexdigest()


def permesso(utente: str | None) -> bool:
    """Ogni account puo' comandare i propri computer; bloccato o eliminato, no."""
    u = users.ottieni_utente(utente) if utente else None
    return bool(u) and not users.e_bloccato(u)


def nuovo_codice(utente: str) -> str:
    firma = _firma(utente)
    if not firma:
        raise ValueError("Questo account non può collegare un PC.")
    nome = base64.urlsafe_b64encode(utente.encode()).decode().rstrip("=")
    return f"jack2.{nome}.{firma}"


def utente_da_codice(codice: str) -> str | None:
    parti = (codice or "").split(".")
    if len(parti) != 3 or parti[0] != "jack2":
        return None
    try:
        utente = base64.urlsafe_b64decode(parti[1] + "=" * (-len(parti[1]) % 4)).decode()
    except (ValueError, UnicodeDecodeError):
        return None
    firma = _firma(utente)
    return utente if firma and hmac.compare_digest(firma, parti[2]) else None


def nomi_pc(utente: str) -> dict[str, str]:
    """Computer mai collegati a questo account -> nome scelto."""
    return preferenze.interni(utente).get("_pc") or {}


def _registra(utente: str, host: str) -> None:
    def aggiorna(dati: dict) -> None:
        nomi = dati.get("_pc") or {}
        if host not in nomi:
            n = 1
            while f"PC{n}" in nomi.values():
                n += 1
            nomi[host] = f"PC{n}"
        dati["_pc"] = nomi

    preferenze.aggiorna_interni(utente, aggiorna)


def _chiave(nome: str) -> str:
    return "".join((nome or "").lower().split())  # "pc 1" e "PC1" sono lo stesso


def rinomina(utente: str, host: str, nome: str) -> None:
    nome = " ".join((nome or "").split())[:30]
    nomi = nomi_pc(utente)
    if host not in nomi:
        raise ValueError("Computer non trovato.")
    if not nome or _chiave(nome) in ("tutti", "tutte"):
        raise ValueError("Scegli un nome.")
    if any(h != host and _chiave(n) == _chiave(nome) for h, n in nomi.items()):
        raise ValueError("Hai già un computer con questo nome.")

    def aggiorna(dati: dict) -> None:
        dati.setdefault("_pc", {})[host] = nome

    preferenze.aggiorna_interni(utente, aggiorna)


def dimentica(utente: str, host: str) -> None:
    """Toglie dall'elenco un computer spento (se si ricollega, ricompare)."""
    def aggiorna(dati: dict) -> None:
        (dati.get("_pc") or {}).pop(host, None)

    preferenze.aggiorna_interni(utente, aggiorna)


def computer(utente: str) -> list[dict]:
    accesi = _AGENTI.get(utente, {})
    nomi = nomi_pc(utente)
    voci = [{"host": h, "nome": nomi.get(h, h), "acceso": h in accesi} for h in {*nomi, *accesi}]
    return sorted(voci, key=lambda v: v["nome"].lower())


def stato(utente: str) -> dict:
    accesi = _AGENTI.get(utente)
    if not accesi:
        return {"collegato": False, "computer": computer(utente)}
    elenco = computer(utente)
    return {"collegato": True, "nome": ", ".join(c["nome"] for c in elenco if c["acceso"]),
            "da_secondi": int(time.time() - min(a["da"] for a in accesi.values())), "computer": elenco}


def collegato(utente: str) -> bool:
    return bool(_AGENTI.get(utente))


async def gestisci_agente(ws, utente: str, nome_pc: str, sistema_pc: str = "") -> None:
    """Tiene aperto il canale con un PC finche' non si scollega."""
    host = (nome_pc or "PC")[:60]
    vecchio = _AGENTI.get(utente, {}).get(host)
    if vecchio:
        try:
            await vecchio["ws"].close()
        except Exception:
            pass
    agente = {"ws": ws, "da": time.time(), "attese": {}, "sistema": sistema_pc}
    _AGENTI.setdefault(utente, {})[host] = agente
    try:
        await asyncio.to_thread(_registra, utente, host)
    except Exception:  # database irraggiungibile: il PC funziona lo stesso, col suo nome di Windows
        pass
    try:
        while True:
            msg = json.loads(await ws.receive_text())
            futuro = agente["attese"].pop(msg.get("id"), None)
            if futuro and not futuro.done():
                futuro.set_result((str(msg.get("testo", "")), str(msg.get("riga", ""))))
    except Exception:
        pass
    finally:
        accesi = _AGENTI.get(utente, {})
        if accesi.get(host) is agente:
            accesi.pop(host)
            if not accesi:
                _AGENTI.pop(utente, None)
        for f in agente["attese"].values():
            if not f.done():
                f.set_result(("ERRORE: il PC si è scollegato.", "PC scollegato"))


async def _esegui_su(agente: dict, nome: str, argomenti: dict, cartelle_scelte: list | None,
                     attesa: float = ATTESA_MASSIMA) -> tuple[str, str]:
    id_ = secrets.token_hex(8)
    futuro = asyncio.get_running_loop().create_future()
    agente["attese"][id_] = futuro
    try:
        await agente["ws"].send_text(json.dumps({"id": id_, "nome": nome, "argomenti": argomenti, "cartelle": cartelle_scelte or []}))
        return await asyncio.wait_for(futuro, attesa)
    except asyncio.TimeoutError:
        agente["attese"].pop(id_, None)
        return "ERRORE: il PC non ha risposto in tempo.", "Il PC non ha risposto"
    except Exception:
        return "ERRORE: il PC si è scollegato.", "PC scollegato"


async def esegui(utente: str, nome: str, argomenti: dict, cartelle_scelte: list | None) -> tuple[str, str]:
    """`argomenti["pc"]` dice su quale computer: il suo nome, oppure "tutti"."""
    argomenti = dict(argomenti)
    quale = str(argomenti.pop("pc", "") or "")
    accesi = _AGENTI.get(utente)
    if not accesi:
        return "ERRORE: nessun PC collegato.", "Nessun PC collegato"
    nomi = nomi_pc(utente)
    elenco = {nomi.get(h, h): a for h, a in accesi.items()}
    if _chiave(quale) in ("tutti", "tutte"):
        esiti = await asyncio.gather(*(_esegui_su(a, nome, argomenti, cartelle_scelte) for a in elenco.values()))
        testo = "\n".join(f"{n}: {t}" for n, (t, _) in zip(elenco, esiti))
        if all(t.startswith("ERRORE") for t, _ in esiti):
            testo = "ERRORE: " + testo
        return testo, "; ".join(f"{n}: {r}" for n, (_, r) in zip(elenco, esiti))
    if quale:
        scelto = next((n for n in elenco if _chiave(n) == _chiave(quale)), None)
        if not scelto:
            return (f"ERRORE: «{quale}» non è tra i computer accesi ({', '.join(elenco)}).", f"{quale} non è acceso")
    elif len(elenco) == 1:
        scelto = next(iter(elenco))
    else:
        return (f"ERRORE: ci sono più computer accesi ({', '.join(elenco)}): chiedi all'utente su quale, oppure usa pc=\"tutti\".",
                "Su quale computer?")
    testo, riga = await _esegui_su(elenco[scelto], nome, argomenti, cartelle_scelte)
    return testo, (f"{scelto}: {riga}" if len(elenco) > 1 else riga)


def _scegli(utente: str, quale: str):
    accesi = _AGENTI.get(utente) or {}
    nomi = nomi_pc(utente)
    elenco = {nomi.get(h, h): a for h, a in accesi.items()}
    scelto = next((a for n, a in elenco.items() if _chiave(n) == _chiave(quale)), None)
    if not scelto and not quale and elenco:
        scelto = next(iter(elenco.values()))
    if not scelto:
        raise ValueError(f"{quale} non è acceso." if quale and elenco else "Nessun PC collegato e acceso.")
    return scelto


async def navigatore_remoto(utente: str, quale: str, comando: dict) -> dict:
    """Un'azione sul browser di un PC collegato (vedi navigatore.py)."""
    testo, _ = await _esegui_su(_scegli(utente, quale), "_navigatore", comando, None, attesa=30)
    try:
        dati = json.loads(testo)
        if isinstance(dati, dict):
            return dati
    except ValueError:
        pass
    if "spento" in testo:
        return {"errore": testo.removeprefix("ERRORE: ")}
    return {"errore": "Quel PC non ha ancora il browser nuovo: riapri Jack su quel computer per aggiornarlo."}


async def fotogramma(utente: str, quale: str, precedente: str) -> tuple[str, bytes]:
    """La diretta dello schermo di un PC collegato: (impronta, jpeg). Solleva ValueError se non si puo'."""
    scelto = _scegli(utente, quale)
    testo, _ = await _esegui_su(scelto, "_fotogramma", {"h": precedente}, None, attesa=15)
    try:
        dati = json.loads(testo)
        return str(dati["h"]), base64.b64decode(dati["img"])
    except (ValueError, KeyError, TypeError):
        if "spento" in testo or "schermo" in testo:
            raise ValueError(testo.removeprefix("ERRORE: ")) from None
        raise ValueError("Quel PC non manda ancora la diretta: riapri Jack su quel computer per aggiornarlo.") from None


# ------------------------------------------------------------------ lato PC
#
# Il collegamento lo tiene un piccolo programma a parte (python -m app.agente_pc), non la
# finestra di Jack: cosi' resta attivo anche a finestra chiusa e parte da solo con Windows.
# Ne gira uno solo per volta (vedi agente_pc.py). Lo stato lo scrive su file, e la finestra
# di Jack lo legge da li'.

_FILE_CONFIG = Path(config.DATI_LOCALI_DIR) / "collegamento_pc.json"
_FILE_STATO = Path(config.DATI_LOCALI_DIR) / "collegamento_pc_stato.json"
RADICE = Path(__file__).resolve().parent.parent
NOME_AVVIO = "Jack - collegamento PC.lnk"


def config_agente() -> dict | None:
    try:
        return json.loads(_FILE_CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def salva_config_agente(server: str, codice: str, utente: str = "") -> None:
    _FILE_CONFIG.parent.mkdir(parents=True, exist_ok=True)
    _FILE_CONFIG.write_text(json.dumps({"server": server.rstrip("/"), "codice": codice, "utente": utente}), encoding="utf-8")


def togli_config_agente() -> None:
    try:
        _FILE_CONFIG.unlink()
    except OSError:
        pass
    _scrivi_stato(attivo=False, errore="")


def _scrivi_stato(**valori) -> None:
    try:
        _FILE_STATO.parent.mkdir(parents=True, exist_ok=True)
        _FILE_STATO.write_text(json.dumps({**valori, "quando": time.time()}), encoding="utf-8")
    except OSError:
        pass


def stato_agente() -> dict:
    cfg = config_agente() or {}
    try:
        st = json.loads(_FILE_STATO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        st = {}
    return {
        "configurato": bool(cfg),
        "utente": cfg.get("utente", ""),
        "server": cfg.get("server", ""),
        "attivo": bool(cfg) and bool(st.get("attivo")),
        "errore": st.get("errore", "") if cfg else "",
        "avvio_automatico": avvio_automatico_presente(),
    }


async def chiedi_codice(server: str, utente: str, password: str, otp: str = "") -> str:
    """Entra con l'account Jack online e si fa dare il codice del PC (resta solo sul PC)."""
    import httpx

    async with httpx.AsyncClient(timeout=90) as client:  # Render gratis puo' metterci a svegliarsi
        r = await client.post(server.rstrip("/") + "/api/pc/accedi-agente",
                              json={"username": utente, "password": password, "codice": otp, "nome_pc": socket.gethostname()})
    try:
        dati = r.json()
    except ValueError:
        dati = {}
    if r.status_code >= 400 or not dati.get("codice"):
        raise ValueError(dati.get("error") or f"Il server ha risposto {r.status_code}.")
    return dati["codice"]


def di_un_altro(utente: str) -> bool:
    """Questo computer e' gia' collegato a un altro account: chi entra qui non lo comanda."""
    cfg = config_agente() or {}
    return bool(cfg.get("utente")) and cfg.get("utente") != utente


async def collega_in_automatico(server: str, utente: str, password: str, otp: str = "",
                                solo_se_libero: bool = False) -> None:
    """Chiamata quando entri nell'app Jack sul PC: collega questo PC al tuo account online
    con lo stesso accesso, senza chiederti niente. Se e' gia' collegato a te, non tocca nulla."""
    if solo_se_libero and di_un_altro(utente):
        return  # un ospite che entra non si porta via il computer di un altro
    cfg = config_agente() or {}
    stesso = cfg.get("server") == server.rstrip("/") and cfg.get("utente") == utente
    if stesso:
        avvia_agente()  # intanto si accende col codice che ha; sotto lo si rinnova
    try:
        codice = await chiedi_codice(server, utente, password, otp)
    except Exception as exc:  # noqa: BLE001 - password online diversa, server irraggiungibile...
        if not cfg:
            _scrivi_stato(attivo=False, errore=f"Collegamento automatico non riuscito ({exc}). Collegalo dal pannello PC di Jack Code.")
        return
    salva_config_agente(server, codice, utente)
    import asyncio

    try:
        await asyncio.to_thread(imposta_avvio_automatico, True)
    except Exception:  # noqa: BLE001 - senza avvio automatico si collega lo stesso ora
        pass
    avvia_agente()


def installatore(server: str, utente: str, codice: str) -> str:
    """File .bat: scarica Jack, prepara Python e collega il computer all'account. Chiede conferma:
    chi lo apre deve sapere che da quel momento Jack puo' comandare quel computer."""
    pulito = "".join(c for c in utente if c.isalnum() or c in " ._-")
    righe = f"""@echo off
chcp 65001 >nul
title Collega questo PC a Jack
echo.
echo  Questo collega il computer all'account Jack "{pulito}".
echo  Da quel momento Jack puo' comandarlo: file, programmi, schermo.
echo  Fallo solo se il computer e' tuo.
echo.
choice /c SN /m "Continuare"
if errorlevel 2 exit /b
set "DIR=%LOCALAPPDATA%\\Jack"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo Installo Python, ci vuole qualche minuto...
  winget install -e --id Python.Python.3.12 --scope user --silent --accept-source-agreements --accept-package-agreements
  set PY="%LOCALAPPDATA%\\Programs\\Python\\Python312\\python.exe"
)
echo Scarico Jack...
if not exist "%DIR%" mkdir "%DIR%"
powershell -NoProfile -Command "$ErrorActionPreference='Stop'; $z=Join-Path $env:TEMP 'jack.zip'; Invoke-WebRequest '{REPO_ZIP}' -OutFile $z -UseBasicParsing; $t=Join-Path $env:TEMP 'jack-nuovo'; if(Test-Path $t){{Remove-Item $t -Recurse -Force}}; Expand-Archive $z $t; Copy-Item (Join-Path $t 'jack-ai-main\\*') '%DIR%' -Recurse -Force"
if errorlevel 1 goto errore
cd /d "%DIR%"
if not exist ".venv\\Scripts\\python.exe" %PY% -m venv .venv
echo Preparo i componenti...
.venv\\Scripts\\python.exe -m pip install --quiet --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto errore
.venv\\Scripts\\python.exe -m app.collega_pc "{server}" "{codice}" "{pulito}"
if errorlevel 1 goto errore
echo.
echo  Fatto: il computer e' collegato e si ricollega da solo a ogni accensione.
pause
exit /b
:errore
echo.
echo  Qualcosa non ha funzionato: controlla Internet e riapri questo file.
pause
"""
    return righe.replace("\n", "\r\n")


REPO_ZIP = "https://github.com/lorenzocruciani53-design/jack-ai/archive/refs/heads/main.zip"


def installatore_mac(server: str, utente: str, codice: str) -> bytes:
    """Lo stesso per il Mac: uno zip con dentro un file «.command» gia' eseguibile (scaricato da solo
    perderebbe il permesso di essere aperto). Python lo porta `uv`: su un Mac nuovo non c'e'."""
    import io
    import zipfile

    pulito = "".join(c for c in utente if c.isalnum() or c in " ._-")
    righe = f"""#!/bin/bash
clear
echo
echo " Questo collega il Mac all'account Jack \\"{pulito}\\"."
echo " Da quel momento Jack puo' comandarlo: file, programmi, schermo."
echo " Fallo solo se il computer e' tuo."
echo
read -r -p "Continuare? (s/n) " R
case "$R" in [sS]*) ;; *) exit 0 ;; esac
errore() {{ echo; echo " Qualcosa non ha funzionato: controlla Internet e riapri questo file."; read -r -p "Premi Invio per chiudere"; exit 1; }}
DIR="$HOME/Library/Application Support/Jack"
mkdir -p "$DIR" || errore
TMP="$(mktemp -d)" || errore
echo "Scarico Jack..."
curl -fsSL "{REPO_ZIP}" -o "$TMP/jack.zip" && unzip -q "$TMP/jack.zip" -d "$TMP" && cp -R "$TMP/jack-ai-main/." "$DIR/" || errore
cd "$DIR" || errore
if [ ! -x uv/uv ]; then
  echo "Preparo Python, ci vuole qualche minuto..."
  curl -LsSf https://astral.sh/uv/install.sh | env UV_UNMANAGED_INSTALL="$DIR/uv" sh || errore
fi
[ -x .venv/bin/python ] || uv/uv venv --python 3.12 .venv || errore
echo "Preparo i componenti..."
uv/uv pip install --quiet --python .venv/bin/python -r requirements.txt || errore
.venv/bin/python -m app.collega_pc "{server}" "{codice}" "{pulito}" || errore
echo
echo " Fatto: il Mac e' collegato e si ricollega da solo a ogni accensione."
echo
echo " Ultimo passo, perche' Jack veda lo schermo e usi mouse e tastiera:"
echo " Impostazioni di Sistema > Privacy e sicurezza > «Accessibilita'» e «Registrazione schermo»:"
echo " attiva Terminale (e python, se compare)."
read -r -p "Premi Invio per chiudere"
"""
    fuori = io.BytesIO()
    with zipfile.ZipFile(fuori, "w", zipfile.ZIP_DEFLATED) as z:
        voce = zipfile.ZipInfo("Collega-questo-Mac.command", time.localtime()[:6])
        voce.create_system = 3  # Unix: cosi' il Mac legge il permesso di esecuzione
        voce.external_attr = 0o100755 << 16
        z.writestr(voce, righe)
    return fuori.getvalue()


def sistema(utente: str) -> str:
    """"mac" se i computer accesi di questo account sono tutti Mac."""
    accesi = _AGENTI.get(utente) or {}
    return "mac" if accesi and all(a.get("sistema") == "darwin" for a in accesi.values()) else ""


def _esegui_locale(nome: str, argomenti: dict, cartelle_scelte: list) -> tuple[str, str]:
    from . import pc

    utente = (config_agente() or {}).get("utente")
    if utente and not preferenze.ottieni(utente)["controllo_pc"]:
        return ("ERRORE: su questo PC il controllo e' spento (Impostazioni → Dispositivi).", "Controllo del PC spento")
    if nome == "_fotogramma":  # la diretta in Jack Code, non e' uno strumento di Jack
        return schermo_live.per_il_server(str(argomenti.get("h") or ""))
    if nome == "_navigatore":  # il browser del pannello di Jack Code
        return json.dumps(navigatore.comando(argomenti), ensure_ascii=False), ""
    cartelle = pc.cartelle_effettive(cartelle_scelte)
    motivo = pc.pre_controllo(nome, argomenti, cartelle)
    if motivo:
        return f"ERRORE: {motivo}", f"Non consentito: {motivo}"
    return pc.esegui(nome, argomenti, cartelle)


async def _tieni_sveglio() -> None:
    """Render gratis spegne il server dopo 15 minuti senza richieste: dal telefono il PC
    sembrerebbe scollegato e la prima risposta arriverebbe dopo un minuto."""
    import httpx

    while True:
        cfg = config_agente()
        if cfg and cfg["server"].startswith("https://"):
            try:
                async with httpx.AsyncClient(timeout=90) as client:
                    await client.get(cfg["server"] + "/salute")
            except httpx.HTTPError:
                pass
        await asyncio.sleep(9 * 60)


_CAFFE: subprocess.Popen | None = None


def _tieni_acceso() -> None:
    """Finche' il PC e' attaccato alla corrente non va in sospensione da solo, altrimenti Jack
    non lo raggiungerebbe piu'. A batteria decide Windows come sempre."""
    global _CAFFE
    if sys.platform == "darwin":
        if _CAFFE is None or _CAFFE.poll() is not None:  # -s vale solo attaccato alla corrente
            try:
                _CAFFE = subprocess.Popen(["caffeinate", "-s", "-w", str(os.getpid())])
            except OSError:
                pass
        return
    if os.name != "nt":
        return
    import ctypes

    class Alimentazione(ctypes.Structure):
        _fields_ = [("linea", ctypes.c_byte), ("resto", ctypes.c_byte * 11)]

    st = Alimentazione()
    in_carica = bool(ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(st))) and st.linea == 1
    ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
    ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if in_carica else 0))


def _versione_codice() -> float:
    return max((f.stat().st_mtime for f in Path(__file__).parent.glob("*.py")), default=0.0)


async def agente() -> None:
    """Resta collegato al server e esegue i comandi che arrivano. Si ricollega da solo;
    se il collegamento viene tolto dalla finestra di Jack, si ferma e aspetta."""
    import websockets

    attesa = 2
    sveglia = asyncio.create_task(_tieni_sveglio())  # noqa: F841 - va avanti finche' gira l'agente
    versione = _versione_codice()
    while True:
        if _versione_codice() != versione:
            return  # Jack si e' aggiornato: il programma riparte col codice nuovo
        _tieni_acceso()
        cfg = config_agente()
        if not cfg:
            await asyncio.sleep(10)
            continue
        url = cfg["server"].replace("https://", "wss://").replace("http://", "ws://") + "/ws/pc-agente"
        try:
            async with websockets.connect(url, additional_headers={"X-Codice-Pc": cfg["codice"], "X-Nome-Pc": socket.gethostname(),
                                                              "X-Sistema-Pc": sys.platform},
                                          ping_interval=25, open_timeout=90, max_size=20 * 1024 * 1024) as ws:
                _scrivi_stato(attivo=True, errore="")
                attesa = 2

                async def controlla_config():
                    while config_agente() == cfg and (occupato or _versione_codice() == versione):
                        _tieni_acceso()
                        await asyncio.sleep(5)
                    await ws.close()

                occupato = False
                dirette: set = set()

                async def rispondi(msg):
                    testo, riga = await asyncio.to_thread(_esegui_locale, msg.get("nome", ""), msg.get("argomenti") or {}, msg.get("cartelle") or [])
                    await ws.send(json.dumps({"id": msg.get("id"), "testo": testo[:3_000_000], "riga": riga}))

                coda: asyncio.Queue = asyncio.Queue()  # i comandi, uno alla volta e in ordine

                async def esecutore():
                    nonlocal occupato
                    while True:
                        msg = await coda.get()
                        occupato = True
                        await rispondi(msg)
                        occupato = not coda.empty()

                lavoratore = asyncio.create_task(esecutore())
                guardia = asyncio.create_task(controlla_config())
                try:
                    async for grezzo in ws:
                        msg = json.loads(grezzo)
                        if msg.get("nome") in ("_fotogramma", "_navigatore"):  # a parte: vanno anche mentre Jack lavora
                            compito = asyncio.create_task(rispondi(msg))
                            dirette.add(compito)
                            compito.add_done_callback(dirette.discard)
                            continue
                        coda.put_nowait(msg)  # chi riceve non si ferma mai, cosi' la diretta passa
                finally:
                    lavoratore.cancel()
                    guardia.cancel()
        except Exception as exc:  # rete assente, server che dorme, codice non piu' valido...
            testo = str(exc)
            if "4401" in testo or "403" in testo:
                testo = "Accesso non valido: ricollega il PC con il tuo account."
            _scrivi_stato(attivo=False, errore=testo[:200])
        else:
            _scrivi_stato(attivo=False, errore="")
        await asyncio.sleep(attesa)
        attesa = min(attesa * 2, 20)


def _pythonw() -> str:
    eseguibile = Path(sys.executable)
    senza_finestra = eseguibile.with_name("pythonw.exe")
    return str(senza_finestra if senza_finestra.exists() else eseguibile)


def avvia_agente() -> None:
    """Fa partire il programma del collegamento, se non e' gia' acceso (ne gira uno solo)."""
    if not config_agente():
        return
    opzioni: dict = {}
    if os.name == "nt":
        opzioni["creationflags"] = subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS
    else:
        opzioni["start_new_session"] = True
    try:
        subprocess.Popen([_pythonw(), "-m", "app.agente_pc"], cwd=RADICE, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **opzioni)
    except OSError:
        pass


def _file_avvio_mac() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / "com.jack.agente.plist"


def _avvio_automatico_mac(attivo: bool) -> None:
    file = _file_avvio_mac()
    if not attivo:
        file.unlink(missing_ok=True)
        return
    import plistlib

    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(plistlib.dumps({"Label": "com.jack.agente", "ProgramArguments": [_pythonw(), "-m", "app.agente_pc"],
                                     "WorkingDirectory": str(RADICE), "RunAtLoad": True, "AbandonProcessGroup": True}))


def _cartella_esecuzione_automatica() -> Path | None:
    appdata = os.environ.get("APPDATA")
    if os.name != "nt" or not appdata:
        return None
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def avvio_automatico_presente() -> bool:
    if sys.platform == "darwin":
        return _file_avvio_mac().exists()
    cartella = _cartella_esecuzione_automatica()
    return bool(cartella and (cartella / NOME_AVVIO).exists())


def imposta_avvio_automatico(attivo: bool) -> None:
    """Collegamento in Esecuzione automatica: il computer si ricollega a ogni accensione."""
    if sys.platform == "darwin":
        _avvio_automatico_mac(attivo)
        return
    cartella = _cartella_esecuzione_automatica()
    if not cartella:
        return
    file = cartella / NOME_AVVIO
    if not attivo:
        try:
            file.unlink()
        except OSError:
            pass
        return
    def q(t: str) -> str:
        return t.replace("'", "''")
    script = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut('" + q(str(file)) + "');"
        "$s.TargetPath='" + q(_pythonw()) + "';$s.Arguments='-m app.agente_pc';"
        "$s.WorkingDirectory='" + q(str(RADICE)) + "';$s.WindowStyle=7;$s.Save()"
    )
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                   capture_output=True, timeout=30, creationflags=subprocess.CREATE_NO_WINDOW)
