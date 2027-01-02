"""La staffetta, dal lato del computer usa e getta: riceve le domande che Jack fa all'AI e le passa, per un ramo di git, al PC di chi prova.
Le chiavi stanno solo li': qui non ne arriva nessuna. Il permesso di scrivere sul ramo ce l'ha solo questo processo, Jack no.
Passa di qui anche il diario della prova (POST /_diario): cosi' si segue da casa mentre va."""
import base64
import http.server
import itertools
import json
import os
import pathlib
import subprocess
import tempfile
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import segreti  # noqa: E402

LAVORO, PORTA = os.environ["LAVORO"], int(os.environ.get("PORTA_AI", "8899"))
GIRO = os.environ.get("GITHUB_RUN_ID", str(int(time.time()))) + "x" + os.environ.get("GITHUB_RUN_ATTEMPT", "1")
TOKEN = os.environ.pop("TOKEN", "")
REPO = os.environ.get("REPO_PROVA") or f"https://github.com/{os.environ['GITHUB_REPOSITORY']}"
AMBIENTE = dict(os.environ, GIT_TERMINAL_PROMPT="0")
if TOKEN:   # il permesso viaggia nell'ambiente di git: non in un file, non nella riga di comando
    AMBIENTE.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="http.https://github.com/.extraheader",
                    GIT_CONFIG_VALUE_0="AUTHORIZATION: basic " + base64.b64encode(f"x-access-token:{TOKEN}".encode()).decode())
ANDATA, RITORNO = f"prova-pc-d-{LAVORO}", f"prova-pc-r-{LAVORO}"
USCITA = pathlib.Path(os.environ.get("USCITA", "uscita")).resolve()
USCITA.mkdir(parents=True, exist_ok=True)
MODELLI = ("nvidia/nemotron-3.5-super-vl-120b-a12b", "nvidia/nemotron-3.5-lightning-30b-a3b")

ferro, novita, numero = threading.Lock(), threading.Event(), itertools.count(1)
domande: dict[str, bytes] = {}
attese: dict[str, threading.Event] = {}
risposte: dict[str, dict] = {}
PRIVATA, PUBBLICA = segreti.coppia()
CHIAVE: list[bytes] = []
C_E = threading.Event()
DOVE_CHIAVE = pathlib.Path(os.environ.get("RUNNER_TEMP") or tempfile.gettempdir()) / "chiave_del_giro"   # solo su questo computer, che poi si butta


def git(casa, *a, dati=None):
    try:
        r = subprocess.run(["git", "-C", str(casa), *a], capture_output=True, timeout=90, input=dati, env=AMBIENTE)
    except subprocess.TimeoutExpired:
        print("git", a[0], "fermo da 90 secondi", flush=True)
        return None
    if r.returncode:
        errore = r.stderr.decode("utf-8", "replace")
        print("git", a[0], "->", (errore.replace(TOKEN, "***") if TOKEN else errore)[-300:], flush=True)
        return None
    return r.stdout


def casa_nuova():
    casa = pathlib.Path(tempfile.mkdtemp())
    git(casa, "init", "-q")
    git(casa, "config", "user.name", "prova")
    git(casa, "config", "user.email", "prova@users.noreply.github.com")
    git(casa, "config", "core.autocrlf", "false")
    git(casa, "remote", "add", "origin", REPO)
    return casa


def mittente():
    casa, mandate = casa_nuova(), set()
    while True:
        novita.wait()
        time.sleep(0.05)
        novita.clear()
        with ferro:
            adesso = dict(domande)
        if not set(adesso) - mandate:
            continue
        for f in casa.glob("*.gz"):
            f.unlink()
        for k, v in adesso.items():
            (casa / f"{k}.json.gz").write_bytes(v)
        git(casa, "add", "-A")
        albero = (git(casa, "write-tree") or b"").decode().strip()
        commit = (git(casa, "commit-tree", albero, "-m", "domande") or b"").decode().strip()
        for volta in range(4):
            if git(casa, "push", "-q", "-f", "origin", f"{commit}:refs/heads/{ANDATA}") is not None:
                mandate |= set(adesso)
                break
            time.sleep(2 + 3 * volta)
        else:
            novita.set()


def ricevitore():
    casa, vista = casa_nuova(), ""
    while True:
        with ferro:
            aspettano = set(domande)
        if not aspettano:
            time.sleep(0.15)
            continue
        righe = (git(casa, "ls-remote", "origin", f"refs/heads/{RITORNO}") or b"").split()
        sha = righe[0].decode() if righe else ""
        if sha and sha != vista and git(casa, "fetch", "-q", "--depth", "1", "origin", f"refs/heads/{RITORNO}") is not None:
            for nome in (git(casa, "ls-tree", "--name-only", "FETCH_HEAD") or b"").decode().split():
                k = nome.partition(".")[0]
                if k in aspettano and k not in risposte:
                    grezzo = git(casa, "show", f"FETCH_HEAD:{nome}")
                    if grezzo:
                        risposte[k] = json.loads(segreti.apri(grezzo, CHIAVE[0] if CHIAVE else None))
                        attese[k].set()
            vista = (git(casa, "rev-parse", "FETCH_HEAD") or b"").decode().strip()
        time.sleep(0.8)


def passa(corpo: bytes, attesa: float, chiusa: bool = True) -> tuple[str, dict | None]:
    if chiusa and not C_E.wait(400):
        return "", None
    k = f"{GIRO}-{next(numero):05}"
    with ferro:
        attese[k] = threading.Event()
        domande[k] = segreti.chiudi(corpo, CHIAVE[0] if chiusa else None)
    novita.set()
    arrivata = attese[k].wait(attesa)
    with ferro:
        domande.pop(k, None)
        attese.pop(k, None)
    return k, risposte.pop(k, None) if arrivata else None


def prendi_la_chiave():
    k, r = passa(json.dumps({"_chiave": PUBBLICA}).encode(), 380, chiusa=False)
    if r:
        CHIAVE.append(segreti.la_mia(PRIVATA, r["corpo"]))
        DOVE_CHIAVE.write_bytes(CHIAVE[0])
        C_E.set()
        print("chiave del giro arrivata: da qui in poi viaggia tutto chiuso", flush=True)
    else:
        print("la chiave non e' arrivata", flush=True)


class Sportello(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _manda(self, stato, corpo: bytes, tipo="application/json"):
        try:
            self.send_response(stato)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)
        except OSError:
            pass

    def do_GET(self):
        self._manda(200, json.dumps({"data": [{"id": m} for m in MODELLI]}).encode())

    def do_POST(self):
        corpo = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.path == "/_diario":   # come va la prova: una copia a casa, senza far aspettare nessuno
            threading.Thread(target=passa, args=(json.dumps({"_diario": json.loads(corpo)}).encode(), 600), daemon=True).start()
            return self._manda(200, b"{}")
        if self.path == "/_pagine":   # il sito da servire qui: da casa si legge, da questi computer no
            k, r = passa(json.dumps({"_pagine": json.loads(corpo or b"{}")}).encode(), 400)
            return self._manda(200, base64.b64decode(r["corpo"]), "application/zip") if r and r["stato"] == 200 else self._manda(504, b"{}")
        d = json.loads(corpo)
        modello = str(d.get("model") or "")
        if modello not in MODELLI:   # Ultra oggi non c'e': NVIDIA risponde cosi'
            return self._manda(404, json.dumps({"status": 404, "title": "Not Found", "detail": "Function: Not found for account"}).encode())
        inizio = time.time()
        k, r = passa(corpo, 420)
        if r is None:
            r = {"stato": 504, "corpo": json.dumps({"error": "nessuna risposta dalla staffetta"}), "tipo": "application/json", "tutto": 0, "primo": 0}
        testo = corpo.decode("utf-8", "replace")
        riga = {"k": k, "modello": modello.split("/")[-1], "inizio": inizio, "attesa": round(time.time() - inizio, 2), "primo": r.get("primo"), "tutto": r.get("tutto"),
                "stato": r["stato"], "caratteri": len(testo), "foto": testo.count("data:image/"), "strumenti": len(d.get("tools") or []), "a_pezzi": bool(d.get("stream")),
                "rifiuti": r.get("rifiuti", 0), "piena": r.get("piena", 0)}
        with ferro, open(USCITA / "chiamate.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(riga) + "\n")
        print(f"domanda {k}: {riga['attesa']:.1f} s in tutto, l'AI {r.get('tutto')} s, stato {r['stato']}, {len(testo)} caratteri", flush=True)
        self._manda(r["stato"], r["corpo"].encode("utf-8"), r.get("tipo") or "text/event-stream")


if __name__ == "__main__":
    threading.Thread(target=mittente, daemon=True).start()
    threading.Thread(target=ricevitore, daemon=True).start()
    threading.Thread(target=prendi_la_chiave, daemon=True).start()
    print("staffetta pronta, lavoro", LAVORO, "giro", GIRO, flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", PORTA), Sportello).serve_forever()
