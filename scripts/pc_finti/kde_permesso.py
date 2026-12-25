"""La parte dell'utente sui PC finti con KDE: la prima volta che Jack vuole mouse e tastiera KDE lo domanda sullo schermo, e qui qualcuno risponde di si' premendo il suo
pulsante. Sui PC veri lo fa l'utente. Le prove dopo ritrovano il permesso gia' dato, come un Jack riaperto il giorno dopo."""
import os
import pathlib
import sys
import threading
import time

if not os.environ.get("GITHUB_ACTIONS"):
    sys.exit("solo sui PC finti di GitHub")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from app import linux_kde as K, linux_voci as V  # noqa: E402

SI = ("allow", "consenti", "permetti", "condividi", "share", "accetta", "approva", "ok")   # «OK» fino al Plasma 6.7


def _sotto(chi, piani=14):
    nome, ruolo, figli = V._chiedi([V._prop(chi, "Accessible", "Name"), (*chi, V._I + "Accessible", "GetRole", "", ()), (*chi, V._I + "Accessible", "GetChildren", "", ())])
    yield chi, str(V._valore(nome) or ""), ruolo[0] if ruolo else 0
    for f in (figli[0] if figli and piani else [])[:60]:
        yield from _sotto(tuple(f), piani - 1)


def ricordo():
    from app import onde_wayland
    print("     scheda grafica:", onde_wayland.con_la_scheda(), flush=True)
    try:
        K.foto(K.schermi()[0]).save("uscita/domanda.jpg")
    except K.ErroreMac as exc:
        print("     senza foto:", exc, flush=True)


def rispondi():
    da = time.monotonic()
    visto = []
    while time.monotonic() < da + 40 and not fatto.is_set():
        time.sleep(0.5)
        r = V._chiedi([("org.a11y.atspi.Registry", "/org/a11y/atspi/accessible/root", V._I + "Accessible", "GetChildren", "", ())])[0]
        for app in (tuple(a) for a in (r[0] if r else [])):
            if V._valore(V._chiedi([V._prop(app, "Accessible", "Name")])[0]) != "xdg-desktop-portal-kde":
                continue
            voci = list(_sotto(app))
            if time.monotonic() > da + 15 and len(voci) > 1 and not visto:   # non si trova il pulsante: si racconta che cosa c'e'
                visto.append(1)
                print("     sullo schermo:", [(v[2], v[1][:60]) for v in voci if v[1]][:30], flush=True)
                ricordo()
            si = next((v for v in voci if v[2] == 43 and v[1].replace("&", "").strip().lower() in SI), None)
            if si:
                spunte = [bool(V._ha(V._stati(V._chiedi([(*v[0], V._I + "Accessible", "GetState", "", ())])[0]), V._SPUNTATO)) for v in voci if v[2] == 7]
                print("KDE chiede:", " | ".join(v[1].replace("\n", " ") for v in voci if v[1] and v[2] != 75), "- spunte:", spunte, flush=True)
                ricordo()
                time.sleep(0.5)
                V._chiedi([(*si[0], V._I + "Action", "DoAction", "i", (0,))])
                return


fatto = threading.Event()
threading.Thread(target=rispondi, daemon=True).start()
da = time.monotonic()
try:
    K.permesso()
    print(f"permesso avuto in {time.monotonic() - da:.1f} s, se lo ricorda: {bool(K._gettone())}", flush=True)
except Exception as exc:  # noqa: BLE001
    print("permesso NON avuto:", repr(exc), flush=True)
fatto.set()
