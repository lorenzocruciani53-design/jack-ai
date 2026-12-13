import pathlib as _pl, tempfile as _tf
RADICE = _pl.Path(__file__).resolve().parent.parent
TEMP = _pl.Path(_tf.gettempdir())
import http.server, threading, zipfile, io, os, sys, shutil, tempfile, subprocess
from pathlib import Path
SHA = "a"*40
def zipdata(evil=False):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        p = "o-r-aaaaaaa/"
        z.writestr(p+"app/nuovo.py", "NUOVO=1\n"); z.writestr(p+"app/main.py", "v2\n")
        z.writestr(p+"requirements.txt", "fastapi\n"); z.writestr(p+".env", "SEGRETO=sovrascritto\n")
        z.writestr(p+"dati_locali/chat.json", "SOVRASCRITTO"); z.writestr(p+"static/a.js", "js")
        if evil: z.writestr(p+"../../fuori.txt", "male")
    return b.getvalue()
stato = {"evil": False, "auth": []}
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        stato["auth"].append(self.headers.get("Authorization"))
        if self.headers.get("Authorization") != "Bearer tok": self.send_response(404); self.end_headers(); return
        if self.path.endswith("/commits/main"): d = SHA.encode()
        elif "/zipball/" in self.path: d = zipdata(stato["evil"])
        else: self.send_response(404); self.end_headers(); return
        self.send_response(200); self.end_headers(); self.wfile.write(d)
srv = http.server.HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
api = f"http://127.0.0.1:{srv.server_port}"
ok = lambda c, m: print(("OK  " if c else "FAIL"), m) or (c or sys.exit(1))
os.environ.update(JACK_AGGIORNA_API=api, JACK_REPO="o/r", JACK_SALTA_PIP="1")
base = Path(tempfile.mkdtemp()); (base/"scripts").mkdir()
shutil.copy(str(RADICE / "scripts/aggiorna.py"), base/"scripts"/"aggiorna.py")
(base/"app").mkdir(); (base/"app/main.py").write_text("v1\n"); (base/"requirements.txt").write_text("fastapi\n")
(base/".env").write_text("SEGRETO=mio\n"); (base/"dati_locali").mkdir(); (base/"dati_locali/chat.json").write_text("MIE CHAT")
sys.path.insert(0, str(base/"scripts")); import aggiorna
ok(aggiorna.RADICE == base.resolve(), "radice di test")
ok(aggiorna.aggiorna() == "nessun_token", "senza token (repo privato) -> nessun_token")
(base/".env").write_text("SEGRETO=mio\nJACK_GITHUB_TOKEN=bad\n")
ok(aggiorna.aggiorna().startswith("errore"), "token sbagliato -> errore chiaro")
(base/".env").write_text("SEGRETO=mio\nJACK_GITHUB_TOKEN=tok\n")
ok(aggiorna.aggiorna() == "aggiornato", "aggiornamento riuscito")
ok((base/"app/main.py").read_text()=="v2\n" and (base/"app/nuovo.py").exists() and (base/"static/a.js").exists(), "file nuovi e modificati scritti")
ok("SEGRETO=mio" in (base/".env").read_text(), ".env intatto")
ok((base/"dati_locali/chat.json").read_text()=="MIE CHAT", "dati_locali intatti")
ok((base/"versione.txt").read_text().strip()==SHA, "versione salvata")
ok(aggiorna.aggiorna() == "gia_aggiornato", "seconda volta: gia' aggiornato (nessun download)")
(base/"versione.txt").unlink(); stato["evil"]=True
ok(aggiorna.aggiorna().startswith("errore"), "archivio con percorso malevolo rifiutato")
ok(not (base.parent/"fuori.txt").exists(), "niente scritto fuori dalla cartella")
srv.shutdown()
ok(aggiorna.aggiorna(2)=="offline", "server irraggiungibile -> offline (nessun crash)")
ok(aggiorna.aggiorna_e_registra(2)=="offline" and (base/"dati_locali/aggiornamenti.log").exists(), "esito registrato nel log")
print("TUTTI I TEST AGGIORNAMENTO OK")
