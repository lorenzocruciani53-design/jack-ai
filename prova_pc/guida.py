"""Chi prova: prepara ogni lavoro, lo chiede a Jack come farebbe una persona, dice di si' alle conferme e poi guarda sul PC se e' stato fatto davvero."""
import base64
import io
import json
import re
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.request

QUI = pathlib.Path(__file__).resolve().parent
RADICE = pathlib.Path(os.environ["RADICE"]).resolve()
USCITA = pathlib.Path(os.environ.get("USCITA", "uscita")).resolve()
USCITA.mkdir(parents=True, exist_ok=True)
PORTA, PORTA_AI = int(os.environ.get("PORTA", "8877")), int(os.environ.get("PORTA_AI", "8899"))
BASE = f"http://127.0.0.1:{PORTA}"
SCAMBIO = pathlib.Path(tempfile.mkdtemp(prefix="scambio_"))
AMBIENTE = {**os.environ, "RADICE": str(RADICE), "PORTA": str(PORTA), "PORTA_AI": str(PORTA_AI), "BASE": BASE, "SCAMBIO": str(SCAMBIO), "USCITA": str(USCITA),
            "JACK_SENZA_CORNICE": "1", "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
FINTO = os.environ.get("FINTO") == "1"   # la prova generale senza toccare lo schermo

import httpx  # noqa: E402


def diario(**voce):
    voce["quando"] = round(time.time(), 1)
    senza = {k: v for k, v in voce.items() if k != "foto"}
    with open(USCITA / "diario.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(senza, ensure_ascii=False, default=str) + "\n")
    print("##", voce.get("compito"), voce.get("cosa"), voce.get("secondi") or "", flush=True)   # il resto va a casa: questo registro lo vede chiunque
    try:
        urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORTA_AI}/_diario", json.dumps(voce, ensure_ascii=False, default=str).encode(),
                                                      {"Content-Type": "application/json"}), timeout=10).read()
    except OSError as e:
        print("diario non mandato:", e, flush=True)


def scatta(nome):
    if FINTO:
        return ""
    try:
        import mss
        from PIL import Image
        with mss.mss() as s:
            g = s.grab(s.monitors[1])
            im = Image.frombytes("RGB", g.size, g.bgra, "raw", "BGRX")
        im.thumbnail((1400, 1400))
        b = io.BytesIO()
        im.save(b, "JPEG", quality=72)
        (USCITA / f"{nome}.jpg").write_bytes(b.getvalue())
        return base64.b64encode(b.getvalue()).decode()
    except Exception as e:  # noqa: BLE001
        print("foto dello schermo non riuscita:", e, flush=True)
        return ""


def righe_di(nome):
    f = USCITA / nome
    return [json.loads(r) for r in f.read_text("utf-8").splitlines() if r.strip()] if f.exists() else []


class Persona:
    def __init__(self):
        self.c = httpx.Client(base_url=BASE, timeout=60, follow_redirects=False)
        r = self.c.post("/login", data={"username": "prova", "password": "password123"})
        print("entrato:", r.status_code, r.headers.get("location"), flush=True)

    def collega(self):
        fine = time.time() + 60
        while not (SCAMBIO / "pc_id").exists() and time.time() < fine:
            time.sleep(0.2)
        time.sleep(0.3)
        self.pc = (SCAMBIO / "pc_id").read_text().strip()
        self.c.post("/api/code/pc/proposta", json={"pc_id": self.pc, "sistema": "Windows", "host": "PORTATILE"})
        self.c.post(f"/api/code/pc/proposta/{self.pc}", json={"si": True})
        r = self.c.post("/api/code/pc/codice", json={"pc_id": self.pc}).json()
        (SCAMBIO / "codice").write_text(r["codice"])
        while time.time() < fine + 30:
            riga = next((x for x in self.c.get("/api/code/pc").json()["pc"] if x["id"] == self.pc), {})
            if riga.get("acceso"):
                print("PC collegato:", riga.get("nome"), flush=True)
                return
            time.sleep(0.4)
        raise SystemExit("il PC non si collega")

    def chiedi(self, testo, dove, minuti):
        """Un messaggio, con le conferme toccate appena arrivano. Ritorna risposta, chat, conferme, stati."""
        invio, conferme, stati, pezzi, fine = f"prova-{time.time_ns()}", [], [], [], {}
        # L'orologio conta il lavoro di Jack, non la coda all'AI gratuita (25/12/2026: con l'AI piena il tempo finiva prima del lavoro, e «Ferma» lo premeva la prova).
        scaduto, da_quando, gia = threading.Event(), time.time(), len(righe_di("chiamate.jsonl"))

        def orologio():
            while not scaduto.wait(5):
                coda = sum(max(0, c["attesa"] - (c["tutto"] or 0)) for c in righe_di("chiamate.jsonl")[gia:])
                passato = time.time() - da_quando
                if passato - coda > minuti * 60 * 1.8 + 600 or passato > 3 * 3600:   # (+10 minuti: la domanda che sta aspettando adesso non e' ancora fra le righe)
                    self.c.post("/api/chat/ferma", json={"id_invio": invio})
                    return
        threading.Thread(target=orologio, daemon=True).start()
        dati = {"message": testo, "stream": "1", "app": "code", "modo": "auto", "id_invio": invio, "pagina": "prova-ai", **dove}
        try:
            with self.c.stream("POST", "/api/chat", data=dati, timeout=httpx.Timeout(3 * 3600 + 300, connect=20)) as r:
                if r.status_code != 200:
                    return {"risposta": "", "errore": f"{r.status_code} {r.read()[:300]!r}", "conferme": [], "stati": [], "conv": ""}
                for riga in r.iter_lines():
                    if not riga.startswith("data: "):
                        continue
                    e = json.loads(riga[6:])
                    tipo, d = e["t"], e["d"]
                    if tipo == "testo":
                        pezzi.append(d)
                    elif tipo == "reset":
                        pezzi.clear()
                    elif tipo == "stato":
                        stati.append((round(time.time(), 1), d))
                    elif tipo == "consenso":
                        q = json.loads(d)
                        conferme.append({k: str(v)[:200] for k, v in q.items() if k != "id"})
                        threading.Timer(1.0, lambda i=q["id"]: self.c.post("/api/code/consenso", json={"id": i, "scelta": "si"})).start()
                    elif tipo == "tocca":   # un passo che puo' fare solo la persona: qui nessuno lo fa
                        conferme.append({"tocca": str(d)[:300]})
                        threading.Timer(6, lambda: self.c.post("/api/chat/ferma", json={"id_invio": invio})).start()
                    elif tipo == "scelta":
                        q = json.loads(d) if isinstance(d, str) else d
                        conferme.append({"scelta": json.dumps(q, ensure_ascii=False)[:400]})
                    elif tipo == "accesso-pc":
                        q = json.loads(d)
                        conferme.append({"pin": str(q)[:200]})
                        threading.Timer(1.0, lambda i=q.get("id"): self.c.post("/api/code/accesso-pc", json={"id": i, "pin": ""})).start()
                    elif tipo == "fine":
                        fine = d
        except httpx.HTTPError as e:
            fine = {"status": 0, "corpo": {"error": f"{e.__class__.__name__}: {e}"}}
        finally:
            scaduto.set()
        corpo = fine.get("corpo") or {}
        return {"risposta": corpo.get("reply") or "".join(pezzi), "errore": corpo.get("error") or "", "conferme": conferme, "stati": stati, "conv": corpo.get("conversation_id") or dove.get("conversation_id") or ""}


def fai(persona, compito):
    import compiti
    diario(compito=compito.nome, cosa="comincia", in_breve=compito.domanda)
    compiti.CARTELLE_NUOVE = compito.__class__.__module__.startswith(("settimi", "ottavi", "noni", "decimi", "undicesimi", "dodicesimi", "tredicesimi", "quattordicesimi", "quindicesimi", "sedicesimi", "diciassettesimi", "diciottesimi", "diciannovesimi", "ventesimi", "ventunesimi", "ventiduesimi", "ventitreesimi", "ventiquattresimi", "venticinquesimi", "ventiseiesimi", "ventisettesimi", "ventottesimi", "ventinovesimi", "trentesimi", "trentunesimi", "trentaduesimi"))
    compiti.pulisci_tutto()
    try:
        compito.prepara()
    except Exception as e:  # noqa: BLE001
        diario(compito=compito.nome, cosa="saltato", in_breve=f"{e.__class__.__name__}: {e}")
        return
    time.sleep(1.5)
    scatta(f"{compito.nome}-prima")
    inizio, gia, passi_gia = time.time(), len(righe_di("chiamate.jsonl")), len(righe_di("passi.jsonl"))
    s = persona.c.post("/api/code/sessioni", json={"pc": persona.pc, "testo": compito.domanda, **({"cartella": str(compito.cartella)} if getattr(compito, "cartella", None) else {})})
    progetto = s.json().get("id") if s.status_code == 200 else None
    if not progetto:
        diario(compito=compito.nome, cosa="saltato", in_breve=f"sessione non creata: {s.status_code} {s.text[:200]}")
        return
    r = persona.chiedi(compito.domanda, {"project_id": progetto}, compito.minuti)
    risposte = [r["risposta"]]
    for altro in getattr(compito, "poi", ()):   # una conversazione: la persona scrive ancora, qualunque cosa abbia risposto Jack
        if not r["conv"]:
            break
        r2 = persona.chiedi(altro, {"conversation_id": r["conv"]}, compito.minuti)
        risposte.append(r2["risposta"])
        r["conferme"] += [{"domanda": "scritto: " + altro}] + r2["conferme"]
        r["errore"], r["stati"], r["risposta"] = r["errore"] or r2["errore"], r["stati"] + r2["stati"], r2["risposta"]
    esami = compito.controlla("\n".join(risposte))
    # A lavoro finito e' l'app che propone un passo in piu' («Faccio anche il PDF?», con «No, va bene cosi'»): non e' una domanda dell'AI, e una persona li' si ferma.
    detto = re.sub(r"```scelta.*?```", lambda m: "" if "va bene cos" in m[0] else m[0], r["risposta"], flags=re.S).rstrip()
    if not all(v for _, v, _ in esami) and compito.seguito and r["conv"] and ("```scelta" in detto or detto.endswith("?")):
        r2 = persona.chiedi(compito.seguito, {"conversation_id": r["conv"]}, compito.minuti)
        risposte.append(r2["risposta"])
        r["conferme"] += [{"domanda": "risposto: " + compito.seguito}] + r2["conferme"]
        r["errore"] = r["errore"] or r2["errore"]
        r["stati"] += r2["stati"]
        esami = compito.controlla("\n".join(risposte))
    tutto = time.time() - inizio
    chiamate, passi = righe_di("chiamate.jsonl")[gia:], righe_di("passi.jsonl")[passi_gia:]
    staffetta = sum(max(0, c["attesa"] - (c["tutto"] or 0)) for c in chiamate)
    diario(compito=compito.nome, cosa="finito", fatto=all(v for _, v, _ in esami), esami=[[a, bool(b), str(d)[:400]] for a, b, d in esami], risposte=risposte, errore=r["errore"],
           secondi=round(tutto, 1), senza_staffetta=round(tutto - staffetta, 1), ai=[c["tutto"] for c in chiamate], stati_ai=[c["stato"] for c in chiamate],
           caratteri=[c["caratteri"] for c in chiamate], foto_viste=[c["foto"] for c in chiamate], conferme=r["conferme"], stati=r["stati"][-60:], passi=passi,
           foto=scatta(f"{compito.nome}-dopo"), in_breve=f"{'FATTO' if all(v for _, v, _ in esami) else 'NO'} in {tutto - staffetta:.0f} s, {len(chiamate)} domande, {len(r['conferme'])} conferme | "
           + "; ".join(f"{a}: {'si' if b else 'NO ' + str(d)[:120]}" for a, b, d in esami) + " | " + " ".join(risposte)[:300])


def main():
    figli = [subprocess.Popen([sys.executable, "-X", "utf8", "-u", str(QUI / "jack.py")], env=AMBIENTE, cwd=str(USCITA), stdout=open(USCITA / "jack.txt", "w"), stderr=subprocess.STDOUT)]
    fine = time.time() + 240
    while time.time() < fine:
        try:
            if httpx.get(BASE + "/salute", timeout=5).status_code < 500:
                break
        except httpx.HTTPError:
            if figli[0].poll() is not None:
                raise SystemExit("il server non parte:\n" + (USCITA / "jack.txt").read_text("utf-8", "replace")[-3000:])
            time.sleep(1)
    print("server acceso", flush=True)
    figli.append(subprocess.Popen([os.environ.get("PY_PC") or sys.executable, "-X", "utf8", "-u", str(QUI / "pc.py")], env=AMBIENTE, cwd=str(USCITA),
                                  stdout=open(USCITA / "pc.txt", "w"), stderr=subprocess.STDOUT))
    try:
        persona = Persona()
        persona.collega()
        if FINTO:
            s = persona.c.post("/api/code/sessioni", json={"pc": persona.pc, "testo": "ciao"})
            print("sessione:", s.status_code, s.text[:300], flush=True)
            print(json.dumps(persona.chiedi(os.environ.get("DOMANDA", "Quanto fa 12 per 12? Rispondi solo col numero."), {"project_id": s.json()["id"]}, 5), ensure_ascii=False, indent=1), flush=True)
            return
        import compiti
        import sito
        sito.apri()
        compiti.come_a_casa()
        compiti.pulisci_tutto()
        quali = os.environ.get("LAVORI", "tutti").split()
        lista = list(compiti.TUTTI) if quali == ["tutti"] else quali
        diario(compito="-", cosa="pronto", in_breve=f"{RADICE.name}: {len(lista)} lavori; finestre: {[f['titolo'] for f in compiti.finestre()]}", foto=scatta("pronto"))
        for nome in lista:
            nome, volte = re.fullmatch(r"(.+?)(?:x(\d+))?", nome).groups()
            for _ in range(int(volte or 1)):
                try:
                    fai(persona, compiti.TUTTI[nome]())
                except Exception as e:  # noqa: BLE001
                    diario(compito=nome, cosa="rotto", in_breve=f"{e.__class__.__name__}: {e}", dove=traceback.format_exc()[-1500:])
                if figli[0].poll() is not None or figli[1].poll() is not None:
                    diario(compito=nome, cosa="caduto", in_breve="server o PC si sono fermati", jack=(USCITA / "jack.txt").read_text("utf-8", "replace")[-2500:], pc=(USCITA / "pc.txt").read_text("utf-8", "replace")[-2500:])
                    return
        diario(compito="-", cosa="tutto finito", in_breve="fine dei lavori", jack=(USCITA / "jack.txt").read_text("utf-8", "replace")[-6000:], pc=(USCITA / "pc.txt").read_text("utf-8", "replace")[-6000:])
        time.sleep(25)   # il tempo di mandare a casa l'ultimo pezzo del diario
    finally:
        for f in figli:
            f.kill()


if __name__ == "__main__":
    main()
