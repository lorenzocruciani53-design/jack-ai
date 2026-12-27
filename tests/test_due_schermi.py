"""Piu' schermi (22/12/2026): la foto e' dello schermo dove sta la finestra davanti, o di quello chiesto; i clic cadono su
quello della foto, anche a sinistra del principale (coordinate negative). Niente mouse vero, niente finestre."""
import asyncio, os, pathlib, sys, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="",
                  SECRET_KEY="t", JACK_PERSONALE="")
from PIL import Image
from app import ai_router, disegno, insieme, mano, pc_schermo as S, posto

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)

M = [{"left": -1920, "top": 0, "width": 1920, "height": 1080}, {"left": 0, "top": 0, "width": 1536, "height": 864},
     {"left": 1536, "top": -200, "width": 2560, "height": 1440}]
schermi = S._ordina(M)
ver(schermi == [(0, 0, 1536, 864), (-1920, 0, 1920, 1080), (1536, -200, 2560, 1440)], "il principale e' il numero 1", schermi)
ver(S._ordina([M[1], M[1]]) == [(0, 0, 1536, 864)], "due schermi duplicati sono uno solo")
for zona, atteso, nome in (((100, 100, 900, 700), 0, "sul principale"), ((-1900, 10, -200, 900), 1, "a sinistra"),
                           ((1400, 100, 2600, 900), 2, "a cavallo: dove ce n'e' di piu'"), ((9000, 9000, 9100, 9100), 0, "fuori da tutti"),
                           (None, 0, "non si sa")):
    ver(S._con_la_finestra(schermi, zona) == atteso, f"finestra {nome}", S._con_la_finestra(schermi, zona))
prese = []


class Finto:
    monitors = [{}] + M
    def __enter__(self): return self
    def __exit__(self, *_): return False
    def grab(self, m):
        prese.append(m)
        class G: size, bgra = (m["width"], m["height"]), bytes([90]) * (m["width"] * m["height"] * 4)
        return G
sys.modules["mss"] = types.SimpleNamespace(mss=Finto)  # su GitHub (Linux) quello vero non c'e'
zona = {"v": (-1900, 10, -200, 900)}
S._zona_davanti = lambda: zona["v"]
S._su_uno_schermo = lambda x, y: any(a <= x < a + w and b <= y < b + h for a, b, w, h in S._ordina(Finto.monitors[1:]))
S.finestre_aperte = lambda: ["» Prova"]
posto.fotografato = lambda *_: "nota"
S.WINDOWS, S._GEO["t"] = True, 0.0

foto = S.guarda()
ver(prese[-1]["left"] == -1920 and "schermo 2" in foto["nota"] and "3 schermi" in foto["nota"] and foto["nota"].endswith("nota"),
    "foto dello schermo con la finestra, e lo dice", (prese[-1], foto["nota"]))
s = 1920 / S.LARGO_JACK if S.LARGO_JACK < 1920 else 1
ver(S._punto_jack(100, 50) == (-1920 + round(100 * s), round(50 * s)), "il clic cade su quello della foto", S._punto_jack(100, 50))
zona["v"] = (10, 10, 500, 500)
ver(S._punto_jack(100, 50)[0] < 0, "anche se intanto davanti c'e' una finestra di un altro schermo")
S.guarda(3)
ver(prese[-1]["left"] == 1536 and S._punto_jack(0, 0) == (1536, -200), "schermo chiesto per numero", S._punto_jack(0, 0))
for n in (4, -1):
    try:
        S.guarda(n); ver(False, f"schermo {n}: errore")
    except S.ErroreSchermo as exc:
        ver("3 schermi" in str(exc), f"schermo {n}: errore chiaro", exc)
Finto.monitors = [{}, M[1]]
try:
    S._punto_jack(0, 0); ver(False, "monitor staccato: non clicca")
except S.ErroreSchermo as exc:
    ver("non c'è più" in str(exc), "monitor staccato: non clicca", exc)
ver("nota" == S.guarda()["nota"], "un solo schermo: nessuna parola in piu'")
ver(S._geometria() == (0, 0, 1536, 864), "la geometria e' quella della finestra davanti", S._geometria())

# --- Paint sul secondo schermo: i movimenti contano tutto lo spazio
mosse = []


class U:
    GetSystemMetrics = staticmethod(lambda n: {76: -1920, 77: -200, 78: 6016, 79: 1440}[n])
    mouse_event = staticmethod(lambda f, x, y, *_: mosse.append((f, x, y)))
disegno._SCHERMO_VERO.clear()
for x, y in ((-1920, -200), (4095, 1239), (0, 0)):
    disegno._muovi(U, x, y)
disegno._SCHERMO_VERO.clear()
ver(mosse[0][1:] == (0, 0) and mosse[1][1:] == (65535, 65535) and all(f & 0x4000 for f, *_ in mosse), "Paint su qualunque schermo", mosse)
ver(abs(mosse[2][1] * 6015 / 65535 - 1920) < 1.01 and abs(mosse[2][2] * 1439 / 65535 - 200) < 1.01, "lo zero e' dove deve", mosse[2])

# --- il server lo dice al modello
async def muta(*_a, **_k): return {}
ai_router._chiama_muta, ai_router.provider_ai.testo_risposta = muta, lambda _r: "- [500,500] pulsante OK"
t = asyncio.run(ai_router._descrivi_schermo({"larghezza": 1280, "altezza": 720, "nota": "schermo 2 di 2", "finestre": []}))
ver("schermo 2 di 2" in t and "[640,360]" in t, "la nota arriva a chi lavora", t)
t = asyncio.run(ai_router._descrivi_schermo({"larghezza": 1280, "altezza": 720, "nota": "(E' la pagina che l'utente ha davanti adesso.)"}, pagina="1"))
ver(t.startswith("PAGINA della mano 1") and "ha davanti adesso" in t, "anche con la foto di una pagina del browser", t)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
