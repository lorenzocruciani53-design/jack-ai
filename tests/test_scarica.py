"""Pagina «Scarica l'app»: pubblica, con i link alle app compilate da GitHub."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(JACK_APERTO="1", OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
from fastapi.testclient import TestClient
from app import main, rotte_scarica

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

# GitHub qui non si chiede davvero: risponde questo, e conta le domande.
github = {"stato": 302, "chiesto": 0}
def testa(indirizzo, **_k):
    github["chiesto"] += 1
    if github["stato"] == 0:
        raise rotte_scarica.httpx.ConnectError("giu'")
    return rotte_scarica.httpx.Response(github["stato"])
rotte_scarica.httpx.head = testa

c = TestClient(main.app)
r = c.get("/scarica")
chk("pagina pubblica, senza accesso", r.status_code == 200 and "Scarica l'app · Jack" in r.text, r.status_code)
for sistema in ("windows", "mac", "android", "ios", "linux"):
    chk(f"spiega {sistema}", f"{sistema}: {{" in r.text)
r = c.get("/scarica/windows", follow_redirects=False)
chk("windows -> Jack.exe", r.status_code == 302 and r.headers["location"].endswith("/jack-windows/Jack.exe"), r.headers.get("location"))
r = c.get("/scarica/android", follow_redirects=False)
chk("android -> APK", r.status_code == 302 and r.headers["location"].endswith("/jack-android/Jack.apk"))
r = c.get("/scarica/mac", follow_redirects=False)
chk("mac -> Jack.app (chip Apple)", r.status_code == 302 and r.headers["location"].endswith("/jack-mac/Jack-Mac-Apple.zip"))
r = c.get("/scarica/mac-intel", follow_redirects=False)
chk("mac con Intel", r.status_code == 302 and r.headers["location"].endswith("/jack-mac/Jack-Mac-Intel.zip"))
# Linux: il programma arriva su GitHub un quarto d'ora dopo la pagina. Finche' non c'e' la pagina spiega l'altra strada, e il link torna li'.
def linux(stato, dimentica=True):
    if dimentica:
        rotte_scarica._LINUX.update(c_e=True, quando=0.0)
    github["stato"] = stato
    pagina, link = c.get("/scarica").text, c.get("/scarica/linux", follow_redirects=False)
    return '<meta name="jack-linux"' not in pagina, link.headers["location"].endswith("/jack-linux/Jack-Linux.AppImage")
chk("Linux: se il programma c'e' si scarica", linux(302) == (True, True))
prima = github["chiesto"]
chk("trovato una volta, a GitHub non si chiede piu'", linux(404, dimentica=False) == (True, True) and github["chiesto"] == prima)
chk("se non c'e' ancora la pagina non lo offre e il link torna alla pagina", linux(404) == (False, False))
chk("e poco dopo non si richiede ogni volta", linux(302, dimentica=False) == (False, False))
rotte_scarica._LINUX["quando"] -= 130
chk("due minuti dopo si'", linux(302, dimentica=False) == (True, True))
chk("GitHub non risponde: si offre lo stesso", linux(0) == (True, True))
r = c.get("/scarica/altro", follow_redirects=False)
chk("sistema sconosciuto -> pagina", r.status_code == 302 and r.headers["location"] == "/scarica")
chk("link nella pagina di accesso", 'href="/scarica"' in (RADICE / "static" / "login.html").read_text(encoding="utf-8"))
flusso = (RADICE / ".github" / "workflows" / "build-windows.yml").read_text(encoding="utf-8")
chk("GitHub compila Jack.exe", "jack_windows.py" in flusso and "pubblica_rilascio.sh jack-windows " in flusso)
flusso = (RADICE / ".github" / "workflows" / "build-mac.yml").read_text(encoding="utf-8")
chk("GitHub compila Jack.app", "jack_windows.py" in flusso and "pubblica_rilascio.sh jack-mac " in flusso
    and "Jack-Mac-Apple.zip" in flusso and "Jack-Mac-Intel.zip" in flusso and "macos-14" not in flusso
    and "cp arrivo/Jack-Mac-Intel.zip arrivo/Jack-Mac-Apple.zip" in flusso)
print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
