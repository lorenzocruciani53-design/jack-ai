"""Le scritte lette dallo schermo (22/12/2026): punti giusti da cliccare, solo la finestra davanti, colonne separate; la
finestra che non si lascia leggere si legge da sola; la foto con una domanda e un pezzo da vicino. Niente schermo vero: le
immagini sono disegnate qui (su Windows le legge il lettore vero, altrove uno finto)."""
import asyncio, base64, io, os, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="",
                  SECRET_KEY="t", JACK_PERSONALE="")
from PIL import Image, ImageDraw, ImageFont
from app import ai_router as R, collegamento_pc, elementi, gesti_delicati, pc_schermo as S, pc_testo, posto

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)

W, H = 1920, 1080
SCRITTE = [("Ciao, ci vediamo domani", 700, 300), ("18:42", 1300, 300), ("Nuova partita", 800, 600), ("Altro programma", 60, 900)]


def schermo():
    img = Image.new("RGB", (W, H), "white")
    try:
        f = ImageFont.truetype("segoeui.ttf", 20)
    except OSError:
        f = ImageFont.load_default()
    for t, x, y in SCRITTE:
        ImageDraw.Draw(img).text((x, y), t, fill="black", font=f)
    return img


def parole_finte(img):
    """Dove il lettore di Windows non c'e': le parole di prima, nel posto che hanno in questa immagine."""
    f = img.width / (finta["zona"][2] - finta["zona"][0] if finta["zona"] else W)
    x0, y0 = finta["zona"][:2] if finta["zona"] else (0, 0)
    out = []
    for y in sorted({y for *_, y in SCRITTE}):
        riga = []
        for t, x, yy in SCRITTE:
            if yy == y and 0 <= (x - x0) * f < img.width:
                for i, p in enumerate(t.split()):
                    riga.append((p, (x - x0 + i * 60) * f, (y - y0) * f, 55 * f, 20 * f))
        if riga:
            out.append(riga)
    return out

finta = {"zona": (600, 200, 1500, 800)}
vero = os.name == "nt"
if vero:
    try:
        pc_testo._parole(schermo().convert("L"))
    except pc_testo.NonLetto:
        vero = False
if not vero:
    pc_testo._parole = parole_finte
print("     lettore:", "Windows" if vero else "finto")
S._cattura = lambda *_: (schermo(), (0, 0, W, H))
S._zona_davanti = lambda: finta["zona"]
S.finestra_davanti, S.finestre_aperte = lambda: "Partita", lambda: ["» Partita"]
posto.fotografato = lambda *_: ""
posto.per_leggere = posto.nota_jack = lambda *_: ""

t = time.time()
r = S.leggi_testo({})
print(f"     letto in {time.time() - t:.2f} s")
s = max(1.0, W / S.LARGO_JACK)
punti = {m.group(3): (int(m.group(1)), int(m.group(2))) for m in R._RIGA_SCHERMO.finditer(r)}
ver("Nuova partita" in punti and "18:42" in punti and any("domani" in k and "18" not in k for k in punti), "scritte e colonne separate", r)
x, y = punti.get("Nuova partita", (0, 0))
ver(abs(x * s - 865) < 45 and abs(y * s - 613) < 14, "il punto e' in mezzo alla scritta", (x * s, y * s))
ver("Altro programma" not in r and "«Partita»" in r, "solo la finestra davanti", r)
ver("Nuova partita" in (q := S.leggi_testo({"cerca": "partita"})) and "domani" not in q, "con «cerca» solo quello", q)
vere, misure = pc_testo.righe, []


def distratto(img, ingrandisci=2.0):  # il lettore che a una misura salta una parola piccola (visto sul Windows di prova, 22/12)
    misure.append(ingrandisci)
    return [("Conta", 10, 10, 40, 12)] if ingrandisci == 3.0 else [("Altro", 10, 40, 40, 12)]
pc_testo.righe = distratto
ver("Conta" in S.leggi_testo({"cerca": "conta"}) and misure == [2.0, 3.0], "scritta saltata: la ricerca a un'altra misura", misure)
misure.clear()
ver("Altro" in S.leggi_testo({}) and misure == [2.0], "senza «cerca»: una lettura sola", misure)
pc_testo.righe = vere
finta["zona"] = None
ver("Altro programma" in S.leggi_testo({"schermo": 1}), "schermo chiesto: tutto")
finta["zona"] = (600, 200, 1500, 800)
try:
    S.leggi_testo({"cerca": "inesistente"}); ver(False, "scritta che non c'e'")
except S.ErroreSchermo as exc:
    ver("non leggo «inesistente»" in str(exc), "scritta che non c'e': lo dice", exc)

# --- la finestra che non si lascia leggere
def muta(*_a, **_k): raise elementi.NonSiLegge("non si legge")
veri = elementi.leggi, elementi._leggi_dati, posto.illeggibile
elementi.leggi, elementi._leggi_dati, posto.illeggibile = muta, muta, lambda: None
ver("Nuova partita" in S.leggi_elementi({}), "pc_elementi in un gioco: arrivano le scritte")
ver("Nuova partita" in elementi.dopo_azione(0), "e anche dopo un'azione, senza un altro passaggio")
def rotto(*_a, **_k): raise pc_testo.NonLetto("no")
righe, pc_testo.righe = pc_testo.righe, rotto
ver("pc_guarda_schermo" in elementi.dopo_azione(0), "senza lettore: come prima")
try:
    S.leggi_elementi({}); ver(False, "senza lettore: errore di prima")
except S.ErroreSchermo:
    ver(True, "senza lettore: errore di prima")
g = S.guarda()
ver("scritte" not in g and g["immagine"], "la foto arriva anche senza lettore")
pc_testo.righe = righe
elementi.leggi, elementi._leggi_dati, posto.illeggibile = veri

# --- la foto: con le scritte, da vicino, con una domanda
finta["zona"] = None
g = S.guarda()
ver("Nuova partita" in g["scritte"] and (g["larghezza"], "zona" in g) == (round(W / s), False), "la foto porta le scritte", g.get("scritte"))
g = S.guarda(None, "400,300,200,100")
im = Image.open(io.BytesIO(base64.b64decode(g["immagine"].split(",")[1])))
ver(g["zona"] == [400, 300, 200, 100] and im.width >= 800 and g["larghezza"] == round(W / s), "da vicino: ingrandita", (g["zona"], im.size))
for z in ("a,b", "5000,5000,10,10"):
    try:
        ver(S.guarda(None, z)["zona"][0] < W / s, f"zona {z}: dentro lo schermo")
    except S.ErroreSchermo as exc:
        ver("zona" in str(exc), f"zona {z}: errore chiaro")
chieste = []


async def chiama(messaggi, *_a, **_k):
    chieste.append(messaggi[0]["content"][0]["text"]); return {}
R._chiama_muta, R.provider_ai.testo_risposta = chiama, lambda _r: "E' rosso.\n- [500,500] semaforo"
d = asyncio.run(R._descrivi_schermo({**g, "finestre": []}, "Di che colore e' il semaforo?"))
ver("semaforo?" in chieste[0] and "Massimo 40" not in chieste[0] and "[500,350]" in d and "SCRITTE" in d, "domanda precisa, punto riportato sullo schermo", d)
asyncio.run(R._descrivi_schermo({"larghezza": 1280, "altezza": 720, "finestre": []}))
ver("Massimo 40" in chieste[1], "senza domanda (e coi PC di prima): la descrizione di sempre")

# --- le foto adesso non le guarda nessuno: una volta provato, lo strumento non c'e' piu' fino alla fine del lavoro (1/1/2027, l'AI lo richiamava cinque volte)
async def mai(*_a, **_k):
    raise R.AIRouterError("pieno")


async def lavora():
    visti = []

    async def subito(_messages, _model, tools):
        visti.append({t["function"]["name"] for t in tools or []})
        return {"choices": [{"message": {"role": "assistant", "content": "ok"}}]}
    R._chiama_con_riserve_subito, R._chiama_muta = subito, mai
    R._LAVORO_PC.set({"finestre": [], "cartella_sua": False})
    domanda = [{"role": "system", "content": "Sei Jack."}, {"role": "user", "content": "nel gestionale aperto sul pc quante righe ci sono?"}]
    await R._chiama_con_riserve(domanda, "m", R.TOOLS_SCHERMO)
    detto = await R._descrivi_schermo({"larghezza": 1280, "altezza": 720, "finestre": []}, "Quante righe?", stato=(st := {}))
    await R._chiama_con_riserve(domanda, "m", R.TOOLS_SCHERMO)
    return visti, detto, st
_suoi = R._chiama_con_riserve_subito, R._chiama_muta
visti, d, st = asyncio.run(lavora())
R._chiama_con_riserve_subito, R._chiama_muta = _suoi
ver("pc_guarda_schermo" in visti[0] and "pc_guarda_schermo" not in visti[1] and "pc_leggi_schermo" in visti[1] and len(visti[1]) >= len(visti[0]) - 1 and "non si riescono a guardare" in d and st["immagini_ferme"],
    "le foto non si leggono: da li' in poi pc_guarda_schermo non c'e', e tutto il resto si'", (sorted(visti[0] ^ visti[1]), d[:200]))

# --- dal server: lo strumento c'e', chiede l'azione giusta, e un clic su «Invia» letto cosi' si riconosce
fatte = []


async def chiedi(u, pc, azione, a=None, attesa=60):
    fatte.append((azione, a)); return {"ok": True, "testo": "SCRITTE SULLO SCHERMO, finestra «Gioco» (...).\n- [900,500] Invia"}
collegamento_pc.chiedi = chiedi
st = {"username": "u", "conv_id": "c", "modo": "auto", "schermo_ok": {"pc1"}, "luogo_pc": {"pc": "pc1", "pc_nome": "PC1", "cartella": ""}}
asyncio.run(R._esegui_schermo(st, "pc_leggi_schermo", {"cerca": "invia"}))
ver(fatte[-1][0] == "schermo_testo" and fatte[-1][1]["cerca"] == "invia" and R._etichetta_vicina(st, 902, 498) == "Invia",
    "il server legge le scritte e sa cosa c'e' in quel punto", (fatte, st.get("ultimo_schermo")))
for scritta, si in (("Paga ora", False), ("pulsante «Acquista ora»", False), ("Paganini, violino", True), ("Annulla", True)):
    st["ultimo_schermo"], prima = f"SCRITTE SULLO SCHERMO (...).\n- [500,300] {scritta}\n- [100,100] Nome", len(fatte)
    esito = asyncio.run(R._esegui_schermo(st, "pc_clicca", {"x": 505, "y": 296}))
    ver((len(fatte) > prima) == si and esito.startswith("NON PREMUTO") != si, f"un clic sul punto dove c'e' «{scritta}»: " + ("si'" if si else "mai"), esito[:200])
for scritta, si in (("Senden", True), ("pulsante «Enviar»", True), ("送信", True), ("Invia il modulo", True), ("Enviados", False), ("Annulla", False)):
    st["ultimo_schermo"] = f"SCRITTE SULLO SCHERMO (...).\n- [500,300] {scritta}"
    ver(R._azione_che_manda(st, "pc_clicca", {"x": 505, "y": 296}) is si, f"un clic sul punto di «{scritta}»: " + ("manda qualcosa, si chiede" if si else "non manda niente"))
ver([R._azione_che_manda(st, "pc_clicca_elemento", {"nome": n}) for n in ("Nachricht > Senden", "12. pulsante: Отправить", "Speichern", "Gesendet")] == [True, True, False, False],
    "e lo stesso per nome, in un'altra lingua")
ver(all(gesti_delicati.apre_terminale(n) for n in ("cmd", "Windows Terminal", "Terminale", "iTerm", "Konsole", "gnome-terminal", "GNOME Console", "xterm", "xfce4-terminal", "QTerminal",
                                         "kitty", "Ptyxis", "x-terminal-emulator", "ubuntu"))
    and not any(gesti_delicati.apre_terminale(n) for n in ("Termini e condizioni", "Terme di Saturnia", "Stampa", "Firefox", "Console di gioco", "Fogli", "xterminator film")),
    "un terminale si riconosce anche su Linux: li' quello che si scrive e' un comando, e si chiede")
nomi = {t["function"]["name"] for t in R.TOOLS_SCHERMO}
ver({"pc_leggi_schermo", "pc_guarda_schermo"} <= nomi <= set(R._AZIONI_SCHERMO) | nomi and "pc_leggi_schermo" in R._AZIONI_SCHERMO, "strumento registrato")
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
