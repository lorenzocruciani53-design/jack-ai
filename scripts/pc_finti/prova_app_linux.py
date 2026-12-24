"""Il programma di Jack per Linux appena costruito va davvero? (lo usa .github/workflows/build-linux.yml, prima di pubblicarlo)

    python scripts/pc_finti/prova_app_linux.py ./Jack-Linux.AppImage

Lo apre due volte, come farebbe una persona, su un Jack finto: la pagina si carica, sente e parla (gli mp3 della voce si leggono, il microfono non e'
vietato), il ponte col computer risponde, e la seconda volta si ricorda chi eri. Se no esce con 1 e quel pacchetto non si pubblica."""
import http.server
import json
import os
import pathlib
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
PAGINA = """<!doctype html><meta charset=utf-8><title>Jack</title><body style="background:#1b1b1b;color:#eee;font:20px sans-serif"><h1>Jack di prova</h1><p id=p>…</p><script>
(async () => {
  const r = {era: localStorage.getItem('chi'), biscotto: document.cookie, ua: navigator.userAgent, registra: typeof MediaRecorder,
             mp3: document.createElement('audio').canPlayType('audio/mpeg'), aac: document.createElement('audio').canPlayType('audio/mp4; codecs="mp4a.40.2"'),
             opus: document.createElement('audio').canPlayType('audio/webm; codecs=opus'), video: document.createElement('video').canPlayType('video/mp4; codecs="avc1.42E01E"')};
  const entro = (p, s) => Promise.race([p, new Promise((_, no) => setTimeout(() => no(new Error('troppo lento')), s * 1000))]);
  try { await entro(navigator.mediaDevices.getUserMedia({audio: true}), 8); r.microfono = 'ok'; } catch (e) { r.microfono = e.name + ' ' + e.message; }
  try { const b = await (await fetch('/voce.mp3')).arrayBuffer(); r.voce = (await entro(new AudioContext().decodeAudioData(b), 8)).duration; } catch (e) { r.voce = String(e); }
  try { for (let i = 0; i < 40 && !(window.pywebview && window.pywebview.api && window.pywebview.api.stato_pc); i++) await new Promise(f => setTimeout(f, 200));
        r.ponte = await entro(window.pywebview.api.stato_pc(), 8); } catch (e) { r.ponte = String(e); }
  localStorage.setItem('chi', 'Verdolini'); document.cookie = 'chi=Verdolini; max-age=999999; path=/';
  document.getElementById('p').textContent = 'fatto';
  await fetch('/vivo', {method: 'POST', body: JSON.stringify(r)});
})();
</script>"""
detto: list[dict] = []


class Jack(http.server.BaseHTTPRequestHandler):
    def _manda(self, corpo: bytes, tipo: str):
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):  # noqa: N802
        if self.path.startswith("/voce.mp3"):
            return self._manda((pathlib.Path(__file__).resolve().parents[2] / "static/voci/en-US-AvaMultilingualNeural-attimo.mp3").read_bytes(), "audio/mpeg")
        self._manda(b"{}" if self.path.startswith("/salute") else PAGINA.encode(), "application/json" if self.path.startswith("/salute") else "text/html; charset=utf-8")

    def do_POST(self):  # noqa: N802
        corpo = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.path == "/vivo":
            detto.append(json.loads(corpo))
        self._manda(b"{}", "application/json")

    def log_message(self, *_a):
        pass


WAYLAND = os.environ.get("XDG_SESSION_TYPE") == "wayland"   # dentro GNOME, con l'estensione di Jack gia' accesa


def chiudi_finestra() -> bool:
    """La X della finestra, come la preme una persona: un programma spento di colpo non fa in tempo a scrivere quello che deve ricordare."""
    if WAYLAND:
        from app import linux
        sua = next((f for f in linux.finestre() if f["titolo"] == "Jack"), None)
        print("  la sua finestra:", sua, flush=True)
        return bool(sua and linux.chiudi(sua["numero"]))
    from Xlib import X, display, protocol
    d = display.Display()
    try:
        elimina, protocolli = d.intern_atom("WM_DELETE_WINDOW"), d.intern_atom("WM_PROTOCOLS")
        for w in d.screen().root.query_tree().children:
            if (w.get_wm_class() or ("",))[-1] == "Jack" and w.get_attributes().map_state == X.IsViewable:
                w.send_event(protocol.event.ClientMessage(window=w, client_type=protocolli, data=(32, [elimina, X.CurrentTime, 0, 0, 0])))
                d.sync()
                return True
        return False
    finally:
        d.close()


def main() -> int:
    # Si apre una copia, in una cartella dove non si puo' scrivere: Jack trova online quello pubblicato prima, lo prende per un aggiornamento e si
    # sostituisce con quello. Il 24/12/2026 cosi' per ARM e' uscito di nuovo il file vecchio al posto di quello appena costruito.
    cartella = pathlib.Path(tempfile.mkdtemp())
    programma, casa = str(shutil.copy2(sys.argv[1], cartella)), pathlib.Path(os.environ.get("CASA_FINTA") or tempfile.mkdtemp())
    cartella.chmod(0o555)
    casa.mkdir(parents=True, exist_ok=True)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Jack)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    ambiente = {**os.environ, "HOME": str(casa), "JACK_INDIRIZZO": f"http://127.0.0.1:{server.server_port}"}
    ambiente.pop("XDG_CONFIG_HOME", None); ambiente.pop("XDG_DATA_HOME", None)
    chiuse = []
    for volta in (1, 2):
        inizio = time.time()
        with open(casa / f"finestra{volta}.txt", "w") as f:
            p = subprocess.Popen([programma], env=ambiente, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
        while len(detto) < volta and time.time() - inizio < 90 and p.poll() is None:
            time.sleep(0.3)
        print(f"volta {volta}: {time.time() - inizio:.1f} s", json.dumps(detto[volta - 1] if len(detto) >= volta else None, ensure_ascii=False)[:1500], flush=True)
        if os.environ.get("FOTO") and WAYLAND:
            from app import foto
            time.sleep(1)
            try:
                foto.prendi(0, 0, 1920, 1080).save(os.environ["FOTO"])
            except foto.NonSiFotografa as exc:
                print("  niente foto:", str(exc)[:200], flush=True)
        elif os.environ.get("FOTO"):
            import mss
            import mss.tools
            time.sleep(1)
            with (mss.MSS if hasattr(mss, "MSS") else mss.mss)() as s:
                g = s.grab(s.monitors[0])
                mss.tools.to_png(g.rgb, g.size, output=os.environ["FOTO"])
        chiusa, inizio = chiudi_finestra(), time.time()
        try:
            p.wait(20)
        except subprocess.TimeoutExpired:
            chiusa = False
            os.killpg(p.pid, signal.SIGKILL)
        print(f"  chiusa con la X in {time.time() - inizio:.1f} s" if chiusa else "  non si chiude con la X", flush=True)
        chiuse.append(chiusa)
        if len(detto) < volta:
            print((casa / f"finestra{volta}.txt").read_text(errors="replace")[-3000:])
            print("::error::La finestra di Jack non carica la pagina: non si pubblica.")
            return 1
    primo, secondo = detto[:2]
    guai = [g for g, brutto in {
        "la finestra non si chiude": not all(chiuse),
        "la voce non si sente (mp3)": not isinstance(primo["voce"], (int, float)),
        "il microfono e' vietato": primo["microfono"].startswith("NotAllowed") or primo["microfono"].startswith("Security"),
        "non registra la voce": primo["registra"] != "function",
        "il ponte col computer non risponde": not isinstance(primo["ponte"], dict) or primo["ponte"].get("sistema") != "linux",
        "la seconda volta non si ricorda chi sei": secondo["era"] != "Verdolini" or "chi=Verdolini" not in secondo["biscotto"],
        "non si e' messo nel menu dei programmi": not (casa / ".local/share/applications/jack.desktop").is_file(),
    }.items() if brutto]
    for g in guai:
        print(f"::error::Jack per Linux: {g}. Non si pubblica.")
    return 1 if guai else 0


if __name__ == "__main__":
    sys.exit(main())
