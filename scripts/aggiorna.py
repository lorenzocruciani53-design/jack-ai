"""Aggiornamento automatico di Jack (solo libreria standard).

All'avvio dell'app controlla se su GitHub c'e' una versione piu' recente e, se si',
scarica i file nuovi sopra quelli vecchi. NON tocca mai: .env, dati_locali/, .venv/.
Se manca Internet o qualcosa va storto, Jack parte comunque con la versione che ha.

Repository privato: serve un token di sola lettura in .env (JACK_GITHUB_TOKEN).
Lo si salva con:  python scripts/aggiorna.py --imposta-token   (o imposta_aggiornamenti.bat)
"""
from __future__ import annotations

import getpass
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
DATI = RADICE / "dati_locali"
FILE_VERSIONE = RADICE / "versione.txt"
SALTA = (".env", ".venv", "dati_locali", ".git", "versione.txt", "__pycache__")
REPO_PREDEFINITO = "lorenzocruciani53-design/jack-ai"


FILE_RICHIESTE = ("requirements.txt", "requirements_finestra.txt")


def _leggi_richieste() -> dict[str, bytes]:
    out = {}
    for nome in FILE_RICHIESTE:
        try:
            out[nome] = (RADICE / nome).read_bytes()
        except OSError:
            out[nome] = b""
    return out


def leggi_env() -> dict[str, str]:
    valori: dict[str, str] = {}
    try:
        grezzo = (RADICE / ".env").read_bytes()
        if grezzo[:2] in (b"\xff\xfe", b"\xfe\xff"):  # salvato da Blocco note come "Unicode"
            testo = grezzo.decode("utf-16")
        else:
            testo = grezzo.decode("utf-8-sig", errors="replace")
        for riga in testo.splitlines():
            riga = riga.strip()
            if riga and not riga.startswith("#") and "=" in riga:
                k, v = riga.split("=", 1)
                valori[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return valori


def scrivi_log(testo: str) -> None:
    try:
        DATI.mkdir(exist_ok=True)
        with open(DATI / "aggiornamenti.log", "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + testo + "\n")
    except OSError:
        pass


class _SenzaTokenAltrove(urllib.request.HTTPRedirectHandler):
    """Se GitHub ci manda su un altro host, non gli inoltra il token."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        nuova = super().redirect_request(req, fp, code, msg, headers, newurl)
        if nuova is not None and urllib.parse.urlsplit(newurl).netloc != urllib.parse.urlsplit(req.full_url).netloc:
            nuova.headers.pop("Authorization", None)
            nuova.unredirected_hdrs.pop("Authorization", None)
        return nuova


def _scarica(url: str, token: str | None, accept: str, timeout: float) -> bytes:
    intest = {"User-Agent": "jack-aggiornamenti", "Accept": accept}
    if token:
        intest["Authorization"] = f"Bearer {token}"
    apri = urllib.request.build_opener(_SenzaTokenAltrove).open
    with apri(urllib.request.Request(url, headers=intest), timeout=timeout) as r:
        return r.read()


def _percorso_sicuro(base: Path, relativo: str) -> Path | None:
    destinazione = (base / relativo).resolve()
    try:
        destinazione.relative_to(base.resolve())
    except ValueError:
        return None
    return destinazione


def _messaggio_errore(e: urllib.error.HTTPError) -> str:
    try:
        return str(json.loads(e.read().decode("utf-8", "replace")).get("message", e.reason))[:120]
    except Exception:
        return str(e.reason)


def _chiama(url: str, token: str | None, timeout: float = 15) -> tuple[int, str]:
    """Ritorna (codice HTTP, messaggio) senza mai sollevare per errori HTTP."""
    try:
        _scarica(url, token, "application/vnd.github+json", timeout)
        return 200, "ok"
    except urllib.error.HTTPError as e:
        return e.code, _messaggio_errore(e)
    except (urllib.error.URLError, OSError, TimeoutError) as e:
        return 0, str(getattr(e, "reason", e))


def diagnosi() -> int:
    """Spiega in italiano, passo per passo, perche' gli aggiornamenti non funzionano."""
    env = leggi_env()
    repo = os.environ.get("JACK_REPO") or env.get("JACK_REPO") or REPO_PREDEFINITO
    api = (os.environ.get("JACK_AGGIORNA_API") or "https://api.github.com").rstrip("/")
    token = os.environ.get("JACK_GITHUB_TOKEN") or env.get("JACK_GITHUB_TOKEN") or ""
    print(f"Cartella di Jack: {RADICE}")
    print(f"File .env: {'trovato' if (RADICE / '.env').exists() else 'NON TROVATO'}")
    print(f"Repository: {repo}")
    if not token:
        print("\nPROBLEMA: nel file .env non c'e' nessuna riga JACK_GITHUB_TOKEN=... (oppure e' vuota).")
        print("Soluzione: esegui imposta_aggiornamenti.bat, oppure scrivi la riga nel file .env.")
        return 1
    print(f"Token: {len(token)} caratteri, inizia con '{token[:11]}', finisce con '...{token[-4:]}'")
    if not token.startswith(("github_pat_", "ghp_")):
        print("PROBLEMA: il token dovrebbe iniziare con 'github_pat_'. Hai copiato il codice giusto?")
    if len(token) < 40 or any(c in token for c in " \t\"'"):
        print("PROBLEMA: il token e' troppo corto o contiene spazi/virgolette: va incollato intero, senza altro.")
    print("\n1) Collegamento a GitHub...")
    codice, msg = _chiama(f"{api}/rate_limit", None)
    if codice == 0:
        print(f"   NON RIESCO A COLLEGARMI: {msg}\n   Controlla Internet, antivirus o firewall che bloccano Python.")
        return 1
    print("   ok")
    print("2) Il token viene riconosciuto?")
    codice, msg = _chiama(f"{api}/user", token)
    if codice == 401:
        print(f"   NO: GitHub risponde 401 ({msg}).\n   Il token e' sbagliato, scaduto o cancellato. Creane uno nuovo e rimettilo nel file .env.")
        return 1
    print(f"   ok (risposta {codice})" if codice == 200 else f"   risposta {codice} ({msg})")
    print("3) Il token puo' leggere il repository?")
    codice, msg = _chiama(f"{api}/repos/{repo}", token)
    if codice == 404:
        print("   NO (404): il token non ha accesso a questo repository.\n   Su GitHub, nel token: 'Repository access' -> Only select repositories -> deve esserci jack-ai.")
        return 1
    if codice == 403:
        print(f"   NO (403): {msg}\n   Nel token manca il permesso 'Contents: Read-only'.")
        return 1
    print(f"   ok (risposta {codice})" if codice == 200 else f"   risposta {codice} ({msg})")
    print("4) Provo l'aggiornamento vero...")
    esito = aggiorna(30)
    print({"aggiornato": "   FATTO: Jack e' stato aggiornato.", "gia_aggiornato": "   FATTO: Jack e' gia' all'ultima versione."}.get(esito, f"   Esito: {esito}"))
    return 0 if esito in ("aggiornato", "gia_aggiornato") else 1


def aggiorna(timeout: float = 8.0) -> str:
    """Ritorna: 'aggiornato', 'gia_aggiornato', 'nessun_token', 'offline' oppure 'errore: ...'."""
    env = leggi_env()
    repo = os.environ.get("JACK_REPO") or env.get("JACK_REPO") or REPO_PREDEFINITO
    ramo = os.environ.get("JACK_RAMO") or env.get("JACK_RAMO") or "main"
    api = (os.environ.get("JACK_AGGIORNA_API") or "https://api.github.com").rstrip("/")
    token = os.environ.get("JACK_GITHUB_TOKEN") or env.get("JACK_GITHUB_TOKEN") or None

    try:
        sha = _scarica(f"{api}/repos/{repo}/commits/{ramo}", token,
                       "application/vnd.github.sha", timeout).decode().strip()
    except urllib.error.HTTPError as e:
        dettaglio = _messaggio_errore(e)
        if e.code in (401, 403, 404):
            return "nessun_token" if not token else f"errore: GitHub ha risposto {e.code} ({dettaglio}). Esegui controlla_aggiornamenti.bat per la diagnosi"
        return f"errore: GitHub ha risposto {e.code} ({dettaglio})"
    except (urllib.error.URLError, OSError, TimeoutError):
        return "offline"
    if len(sha) < 7 or not all(c in "0123456789abcdef" for c in sha):
        return "errore: risposta inattesa da GitHub"

    try:
        attuale = FILE_VERSIONE.read_text(encoding="utf-8").strip()
    except OSError:
        attuale = ""
    if attuale == sha:
        return "gia_aggiornato"

    try:
        dati = _scarica(f"{api}/repos/{repo}/zipball/{sha}", token, "application/vnd.github+json", 60)
        archivio = zipfile.ZipFile(io.BytesIO(dati))
        if archivio.testzip() is not None:
            return "errore: archivio scaricato danneggiato"
        nomi = [n for n in archivio.namelist() if n.strip("/")]
        prefisso = nomi[0].split("/", 1)[0] + "/"
        if not all(n.startswith(prefisso) for n in nomi):
            return "errore: archivio con struttura inattesa"
        richieste_prima = _leggi_richieste()

        # prima si controlla tutto, poi si scrive: niente aggiornamenti a meta'
        da_scrivere: list[tuple[zipfile.ZipInfo, Path]] = []
        for info in archivio.infolist():
            relativo = info.filename[len(prefisso):]
            if not relativo or info.is_dir():
                continue
            if relativo.split("/", 1)[0] in SALTA:
                continue
            dest = _percorso_sicuro(RADICE, relativo)
            if dest is None:
                return "errore: percorso non sicuro nell'archivio"
            da_scrivere.append((info, dest))
        for info, dest in da_scrivere:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as tmp:
                tmp.write(archivio.read(info))
            os.replace(tmp.name, dest)
        FILE_VERSIONE.write_text(sha + "\n", encoding="utf-8")
    except urllib.error.HTTPError as e:
        return f"errore: download fallito ({e.code})"
    except (urllib.error.URLError, OSError, TimeoutError, zipfile.BadZipFile) as e:
        return f"errore: {e}"

    richieste_dopo = _leggi_richieste()
    if os.environ.get("JACK_SALTA_PIP") != "1":
        exe = Path(sys.executable)
        if exe.name.lower() == "pythonw.exe" and exe.with_name("python.exe").exists():
            exe = exe.with_name("python.exe")
        opz = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
        for nome in FILE_RICHIESTE:
            if richieste_dopo[nome] == richieste_prima[nome]:
                continue
            try:
                subprocess.run([str(exe), "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
                                "-r", str(RADICE / nome)], cwd=RADICE, timeout=600,
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **opz)
            except (OSError, subprocess.SubprocessError) as e:
                scrivi_log(f"componenti ({nome}) non aggiornati: {e}")  # requirements_finestra e' facoltativo
    return "aggiornato"


def aggiorna_e_registra(timeout: float = 8.0) -> str:
    try:
        esito = aggiorna(timeout)
    except Exception as e:  # mai bloccare l'avvio di Jack
        esito = f"errore: {e}"
    if esito != "gia_aggiornato":
        scrivi_log(esito)
    return esito


def imposta_token() -> int:
    print("Incolla il token GitHub (di sola lettura) e premi Invio.")
    print("Mentre scrivi non vedrai niente: e' normale.")
    token = getpass.getpass("Token: ").strip()
    if not token:
        print("Nessun token inserito, non cambio niente.")
        return 1
    percorso = RADICE / ".env"
    righe = percorso.read_text(encoding="utf-8").splitlines() if percorso.exists() else []
    righe = [r for r in righe if not r.startswith("JACK_GITHUB_TOKEN=")]
    righe.append(f"JACK_GITHUB_TOKEN={token}")
    percorso.write_text("\n".join(righe) + "\n", encoding="utf-8")
    print("Salvato. Controllo se funziona...")
    esito = aggiorna(20)
    print({"aggiornato": "Funziona: Jack e' stato aggiornato all'ultima versione.",
           "gia_aggiornato": "Funziona: Jack e' gia' all'ultima versione."}.get(esito, f"Esito: {esito}"))
    return 0 if esito in ("aggiornato", "gia_aggiornato") else 1


if __name__ == "__main__":
    if "--diagnosi" in sys.argv:
        sys.exit(diagnosi())
    if "--imposta-token" in sys.argv:
        sys.exit(imposta_token())
    print(aggiorna_e_registra(20))
