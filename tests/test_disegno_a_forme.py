"""Il disegno composto da Jack quando il generatore di immagini non risponde (app/disegno_a_forme.py e app/pezzi_disegno.py): le forme al loro posto, i pezzi pronti, che cosa capisce della richiesta, quando
serve un'AI e che cosa succede se non risponde. Poi il percorso intero: «apri Paint e disegna una casa» diventa un dipinto, mai una matita. Niente mouse vero e niente AI vera."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="", ANTHROPIC_API_KEY="", POLLINATIONS_API_KEY="")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import base64
import io
import re

from PIL import Image

from app import disegno_a_forme as D, fine_lavoro, lavoro_pc, pezzi_disegno as P

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


def foglio(dentro, vb="0 0 200 100"):
    """L'immagine di un SVG, senza i controlli su quanto e' ricco."""
    r = D.leggi(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">{dentro}</svg>')
    f = D._Foglio(r)
    f.disegna(r, f.stile(r, {}), f.base, entro=1e18)
    return f.img


def punto(img, x, y, largo=200, alto=100):
    return img.getpixel((min(img.width - 1, round(x * img.width / largo)), min(img.height - 1, round(y * img.height / alto))))


def simile(a, b, quanto=12):
    return all(abs(x - y) <= quanto for x, y in zip(a, b))


ROSSO, VERDE, BLU, BIANCO = (255, 0, 0), (0, 128, 0), (0, 0, 255), (255, 255, 255)

# ---- le forme
i = foglio('<rect x="10" y="10" width="40" height="30" fill="red"/><circle cx="100" cy="50" r="20" fill="#0000ff"/><polygon points="150,10 190,10 170,50" fill="green"/>')
chk("rettangolo, cerchio e triangolo dove devono stare", punto(i, 30, 25) == ROSSO and punto(i, 100, 50) == BLU and punto(i, 170, 20) == VERDE and punto(i, 60, 25) == BIANCO and punto(i, 100, 75) == BIANCO)
i = foglio('<path d="M10 10h40v40h-40Z M60 10 v40 h40 v-40 Z" fill="red"/>')
chk("due forme girate in versi opposti ci sono tutte e due (la scarpa che spariva)", punto(i, 30, 30) == ROSSO and punto(i, 80, 30) == ROSSO)
i = foglio('<path d="M10 10h60v60h-60Z M30 30 v20 h20 v-20 Z" fill="red"/><path fill-rule="evenodd" d="M110 10h60v60h-60Z M130 30h20v20h-20Z" fill="blue"/>')
chk("un contorno dentro l'altro e' un buco, nei due modi", punto(i, 40, 40) == BIANCO and punto(i, 15, 40) == ROSSO and punto(i, 140, 40) == BIANCO and punto(i, 115, 40) == BLU)
i = foglio('<g transform="translate(100 0) scale(2)"><rect x="5" y="5" width="10" height="10" fill="red"/></g><rect x="10" y="60" width="30" height="10" transform="rotate(90 25 65)" fill="blue"/>')
chk("spostare, ingrandire e girare", punto(i, 120, 20) == ROSSO and punto(i, 25, 55) == BLU and punto(i, 12, 65) == BIANCO)
i = foglio('<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff0000"/><stop offset="100%" stop-color="#0000ff"/></linearGradient></defs><rect width="200" height="100" fill="url(#g)"/>')
chk("la sfumatura va dal rosso in alto al blu in basso", simile(punto(i, 100, 1), ROSSO) and simile(punto(i, 100, 98), BLU) and simile(punto(i, 100, 50), (128, 0, 128)))
i = foglio('<rect width="200" height="100" fill="#000"/><rect width="100" height="100" fill="#fff" opacity=".5"/><rect x="100" width="100" height="100" style="fill:#fff;fill-opacity:.25"/>')
chk("la trasparenza", simile(punto(i, 50, 50), (128, 128, 128)) and simile(punto(i, 150, 50), (64, 64, 64)))
i = foglio('<style>.a{fill:#ff0000}</style><symbol id="s"><rect class="a" width="20" height="20"/></symbol><use href="#s" x="40" y="40"/><line x1="100" y1="50" x2="180" y2="50" stroke="blue" stroke-width="10"/>')
chk("classi, pezzi ripetuti e linee", punto(i, 50, 50) == ROSSO and punto(i, 140, 50) == BLU and punto(i, 140, 60) == BIANCO)
i = foglio('<path d="M20 50 A30 30 0 0 1 80 50 Z" fill="red"/><path d="M110 80 Q150 0 190 80 Z" fill="blue"/>')
chk("archi e curve", punto(i, 50, 30) == ROSSO and punto(i, 50, 60) == BIANCO and punto(i, 150, 60) == BLU and punto(i, 115, 20) == BIANCO)
chk("un disegno che si interrompe a meta' vale fin li'", punto(foglio('<rect x="10" y="10" width="40" height="30" fill="red"/><rect x="60" y="10" wid').convert("RGB"), 30, 25) == ROSSO
    if D.leggi('<svg viewBox="0 0 200 100"><rect x="10" y="10" width="40" height="30" fill="red"/><rect x="60" y=') is not None else False)
for nome, testo in (("senza <svg>", "Ecco il disegno!"), ("con un DOCTYPE", '<svg viewBox="0 0 9 9"><!DOCTYPE a [<!ENTITY b "c">]></svg>'), ("vuota", "")):
    try:
        D.dipingi(testo); chk(f"risposta {nome}: rifiutata", False)
    except D.Errore:
        chk(f"risposta {nome}: rifiutata", True)
try:
    D.dipingi('<svg viewBox="0 0 1344 768"><rect width="1344" height="768" fill="#88ccff"/></svg>'); chk("un foglio di un colore solo non e' un disegno", False)
except D.Errore as exc:
    chk("un foglio di un colore solo non e' un disegno", "forme" in str(exc), exc)

# ---- i pezzi pronti: si disegnano tutti, dentro il loro riquadro
fuori, vuoti = [], []
for nome, (w, h, colore, scena, dove, _svg) in P.PEZZI.items():
    i = foglio(f'<rect width="400" height="400" fill="#123456"/>{P.pezzo(nome, 200, 300, 200 if w <= h * 1.7 else 100)}', "0 0 400 400").resize((200, 200), Image.Resampling.NEAREST)
    alto = 100 if w <= h * 1.7 else 50
    largo = alto * w / h
    diversi = [(x, y) for y in range(200) for x in range(200) if i.getpixel((x, y)) != (0x12, 0x34, 0x56)]
    if len(diversi) < largo * alto * 0.12:
        vuoti.append(nome)
    if any(not (100 - largo / 2 - 3 <= x <= 100 + largo / 2 + 3 and 150 - alto - 3 <= y <= 153) for x, y in diversi):
        fuori.append(nome)
chk(f"i {len(P.PEZZI)} pezzi si disegnano tutti", len(P.PEZZI) >= 50 and not vuoti, vuoti)
chk("e nessuno esce dal suo riquadro", not fuori, fuori)
chk("ogni parola porta a un pezzo che c'e'", set(P.CHE_PEZZO.values()) <= set(P.PEZZI) and set(P._PAROLE) | {"albero di natale", "pupazzo di neve", "babbo natale", "luna piena"} == set(P.PEZZI),
    set(P.PEZZI) ^ (set(P._PAROLE) | {"albero di natale", "pupazzo di neve", "babbo natale", "luna piena"}))

# ---- che cosa capisce
def cose(t):
    c = P.capisci(t)
    return [(n, q) for n, q, _c, _m in c["cose"]], c["sfondo"], c["ignote"]


for t, voluto in (
        ("una casa con un albero e il sole", ([("casa", 1), ("albero", 1), ("sole", 1)], "", [])), ("a house with a tree and the sun", ([("casa", 1), ("albero", 1), ("sole", 1)], "", [])),
        ("due alberi di natale e babbo natale", ([("albero di natale", 2), ("babbo natale", 1)], "", [])), ("alberi e fiori", ([("albero", 3), ("fiore", 3)], "", [])),
        ("una barca a vela al mare", ([("barca", 1)], "mare", [])), ("due bambini che giocano a pallone", ([("bambino", 1), ("bambina", 1), ("pallone", 1)], "", [])),
        ("un cane e un pesce", ([("cane", 1), ("pesce", 1)], "", [])), ("three cats", ([("gatto", 3)], "", [])), ("l'arcobaleno sopra un castello", ([("arcobaleno", 1), ("castello", 1)], "", ["sopra"])),
        ("un prato pieno di fiori", ([("fiore", 5)], "prato", [])), ("un tramonto", ([], "tramonto", [])), ("un drago che sputa fuoco", ([], "", ["drago", "sputa", "fuoco"])),
        ("una farfalla che vola", ([("farfalla", 1)], "", [])), ("un cane che vola", ([("cane", 1)], "", ["vola"])), ("la luna piena di notte", ([("luna piena", 1)], "notte", []))):
    chk(f"«{t}»", cose(t) == voluto, cose(t))
c = P.capisci("una macchina rossa grande e un piccolo gatto nero")["cose"]
chk("colori e misure vanno con la cosa giusta", c == [("auto", 1, "#d93636", 1.2), ("gatto", 1, "#3a3a40", 0.72)], c)

# ---- le scene: tutto dentro il foglio, il cielo in alto e la terra in basso
def riquadri(svg):
    """(pezzo, x, y, largo, alto) di quello che c'e' nella scena."""
    trovati = []
    for x, y, s, dentro in re.findall(r'<g transform="translate\((-?[\d.]+) (-?[\d.]+)\) scale\(([\d.]+)\)" color="[^"]*">(.{60})', svg):
        nome = next((n for n, p in P.PEZZI.items() if p[5].startswith(dentro)), "?")
        trovati.append((nome, float(x), float(y), P.PEZZI[nome][0] * float(s), P.PEZZI[nome][1] * float(s)) if nome != "?" else ("?", 0, 0, 0, 0))
    return trovati


sbagliate = []
for t in ("una casa con un albero e il sole", "sette gatti", "cinque alberi e un castello grande", "un gatto", "un arcobaleno", "tre palloncini", "un treno", "un faro sul mare con una barca", "un pesce", "un razzo", "sette palloncini",
          "un tramonto", "il mare", "un paesaggio di montagna", "la notte", "lo spazio", "un prato", "la citta'", "la neve", "sott'acqua", "due palazzi, un autobus, tre auto e la luna", "un gelato e una torta"):
    for formato, (largo, alto) in D.FORMATI.items():
        h = P.foglio(largo, alto)
        svg = P.componi(P.capisci(t), h)
        r = [x for x in riquadri(svg) if x[0] != "montagna"]
        img = D.dipingi(svg)
        if not r or any(x < -12 or y < -12 or x + w > P.LARGO + 12 or y + a > h + 12 for _n, x, y, w, a in r) or abs(img.width / img.height - largo / alto) > 0.02:
            sbagliate.append((t, formato, r[:3], img.size))
chk("22 scene in tre formati: si dipingono, e niente esce dal foglio", not sbagliate, sbagliate[:4])
r = {n: (x, y, w, a) for n, x, y, w, a in riquadri(P.componi(P.capisci("una casa con un albero e il sole")))}
chk("il sole sta in alto, casa e albero poggiano per terra senza coprirsi", r["sole"][1] + r["sole"][3] < 768 * .45 and all(768 * .8 < r[n][1] + r[n][3] < 768 for n in ("casa", "albero"))
    and (r["casa"][0] + r["casa"][2] <= r["albero"][0] or r["albero"][0] + r["albero"][2] <= r["casa"][0]), r)
chk("la stessa richiesta fa lo stesso disegno", P.componi(P.capisci("tre fiori")) == P.componi(P.capisci("tre fiori")))

# ---- quando serve un'AI
chieste = []


def risponde(*testi):
    fila = list(testi)

    async def chiedi(m):
        chieste.append(m)
        t = fila.pop(0)
        if isinstance(t, Exception):
            raise t
        return t
    return chiedi


def fai(soggetto, *testi, descrizione="x", formato="orizzontale"):
    chieste.clear()
    try:
        tipo, dati, manca = asyncio.run(D.fai(descrizione, formato, soggetto, risponde(*testi)))
        return tipo, Image.open(io.BytesIO(dati)), manca
    except D.Errore as exc:
        return "errore", None, str(exc)


tipo, img, manca = fai("una casa con un albero e il sole")
chk("quello che Jack sa disegnare non chiede niente a nessuno", tipo == "image/png" and img.size == (1344, 768) and not chieste and not manca)
BUONO = ('Ecco:\n<svg viewBox="0 0 1344 768"><sfondo nome="prato"/><pezzo nome="casa" x="672" y="690" alto="420"/><pezzo nome="gatto" x="672" y="300" alto="150" colore="#3a3a40" specchio="si"/>'
         '<circle cx="1200" cy="100" r="60" fill="#ffcc33"/></svg> Spero ti piaccia')
tipo, img, manca = fai("un gatto nero che dorme sul tetto di una casa", BUONO)
chk("una richiesta strana la compone l'AI coi pezzi pronti", tipo == "image/png" and len(chieste) == 1 and not manca and simile(img.getpixel((1200, 100)), (255, 204, 51)))
chk("il gatto sul tetto e' nero, e la casa e' sotto", simile(img.getpixel((672, 200)), (0x3a, 0x3a, 0x40), 90) and simile(img.getpixel((560, 640)), (0xf5, 0xdc, 0xab), 40), (img.getpixel((672, 200)), img.getpixel((560, 640))))
testo = str(chieste[0])
chk("all'AI arrivano la richiesta, i pezzi e gli sfondi", all(x in testo for x in ("dorme sul tetto", "mongolfiera", "tartaruga", "sottacqua", "<pezzo nome=", "0 0 1344 768")), testo[:300])
tipo, img, manca = fai("un gatto che dorme sul tetto", "Non posso disegnare.", BUONO)
chk("se la prima volta non viene si riprova, e gli si dice perche'", tipo == "image/png" and len(chieste) == 2 and "Quello di prima non andava" in str(chieste[1]) and not manca)
tipo, img, manca = fai("un gatto che dorme sul divano", RuntimeError("nessuna AI libera"), "niente")
chk("se l'AI non ce la fa si disegna quello che si sa, e si dice che cosa manca", tipo == "image/png" and "divano" in manca and "dorme" in manca, manca)
INVENTATO = '<svg viewBox="0 0 1344 768"><sfondo nome="prato"/><pezzo nome="castello" x="672" y="660" alto="400"/><pezzo nome="dragon_body" x="350" y="250" alto="300"/></svg>'
DRAGO = '<svg viewBox="0 0 1344 768"><sfondo nome="prato"/><pezzo nome="castello" x="672" y="660" alto="400"/><path d="M200 200 L500 120 L460 300 Z" fill="#2ecc71"/></svg>'
tipo, img, manca = fai("un drago sopra un castello", INVENTATO, DRAGO)
chk("un pezzo inventato non si vede: glielo si dice e lo disegna", len(chieste) == 2 and "dragon body" in str(chieste[1]) and not manca and simile(img.getpixel((390, 210)), (0x2e, 0xcc, 0x71)), manca)
tipo, img, manca = fai("un drago sopra un castello", INVENTATO, INVENTATO)
chk("se insiste resta il castello, e si dice che il drago manca", tipo == "image/png" and "drago" in manca, manca)
MACCHIA = INVENTATO.replace("</svg>", '<path d="M900 500 h200 v100 h-200 Z"/></svg>')
tipo, img, manca = fai("un drago sopra un castello", MACCHIA, MACCHIA)
chk("ma una macchia nera al posto del drago no: la scena la fa Jack", simile(img.getpixel((1150, 550)), (0x82, 0xc7, 0x63), 60) and "drago" in manca, (img.getpixel((1150, 550)), manca))
tipo, img, manca = fai("un drago viola", "boh", RuntimeError("x"))
chk("se non si sa disegnare niente: errore", tipo == "errore")
tipo, img, manca = fai("un gatto", formato="verticale")
chk("il formato verticale", img.size == (768, 1344), img.size)
i = D.dipingi('<svg viewBox="0 0 1344 768"><sfondo nome="mare"/><pezzo nome="non esiste" x="1" y="1" alto="50"/><pezzo nome="delfino" x="abc" y="" alto="30%"/><pezzo nome="barca" x="50%" y="560" alto="400" colore="rosso"/></svg>')
chk("nomi sbagliati e numeri strani non rompono niente", i.size == (1344, 768))

# ---- la richiesta: che cosa si dipinge e che cosa no
for t, voluto in (
        ("Apri Paint e disegna una casa con un albero e il sole.", "una casa con un albero e il sole"), ("Apri Paint, disegna una casa con un albero e salva il disegno sul desktop come casa.png", "una casa con un albero"),
        ("Fammi un disegno di un drago verde su Paint, poi mandamelo", "un drago verde"), ("draw a house in Paint", "a house"), ("Usa Paint per disegnare un fiore rosso", "un fiore rosso"),
        ("disegna in Paint una barca al mare", "una barca al mare"), ("Zeichne mir ein Haus in Paint und speichere es", "ein Haus"), ("Open Paint and paint a sunset, then save it", "a sunset"),
        ("disegna un cerchio rosso in Paint", ""), ("ricopia questa foto in Paint", ""), ("disegna la foto che ti ho mandato", ""), ("disegna una casa a mano col mouse", ""), ("apri Krita e disegna un albero", ""),
        ("disegna un grafico delle vendite", ""), ("aggiungi un albero al disegno", ""), ("apri Paint", ""), ("chi ha disegnato la Gioconda?", ""), ("stampa il disegno di Marco", ""), ("disegna questo", ""),
        ("disegna in Paint un tramonto come una foto", "un tramonto come una foto"), ("Disegnami in Paint un gatto che sembri una vera fotografia", "un gatto che sembri una vera fotografia"), ("disegnami in Paint la foto allegata", ""),
        ("disegna in Paint questa casa come nella foto", "")):
    chk(f"soggetto di «{t[:60]}»", lavoro_pc.disegno_chiesto(t) == voluto, lavoro_pc.disegno_chiesto(t))

CASA = "Apri Paint e disegna una casa con un albero e il sole."
st = {}
no = lavoro_pc.da_dipingere(st, "pc_apri", {"cosa": "Paint"}, CASA, "Windows 11")
chk("aprire Paint per disegnarla a mano: gli si dice che la dipinge Jack", isinstance(no, str) and no.startswith("NON FATTO") and "pc_disegna_testo" in no and "una casa con un albero e il sole" in no, no)
si = lavoro_pc.da_dipingere(st, "pc_apri", {"cosa": "mspaint.exe"}, CASA, "Windows 11")
chk("la seconda volta la dipinge e basta", isinstance(si, dict) and si["descrizione"] == "una casa con un albero e il sole" and si["formato"] == "orizzontale", si)
chk("in una fila di gesti no: gli altri cadrebbero sul dipinto", isinstance(lavoro_pc.da_dipingere({"opera_ricordata": 1, "finestra_vista": "Senza titolo - Paint"}, "pc_trascina", {"serie": 1}, CASA, "Windows 11"), str))
chk("su un Mac, per un cerchio, o su un'altra finestra: come prima", not lavoro_pc.da_dipingere({}, "pc_apri", {"cosa": "Paint"}, CASA, "macOS 15") and not lavoro_pc.da_dipingere({}, "pc_apri", {"cosa": "Paint"}, "apri Paint e disegna un cerchio", "Windows 11")
    and not lavoro_pc.da_dipingere({"finestra_vista": "Senza titolo - Blocco note"}, "pc_trascina", {}, CASA, "Windows 11") and not lavoro_pc.da_dipingere({}, "pc_apri", {"cosa": "paint.net"}, CASA, "Windows 11"))
chk("se dipingerla non si puo', la mano torna libera", not lavoro_pc.da_dipingere({"opera_tentata": True, "finestra_vista": "Senza titolo - Paint"}, "pc_trascina", {}, CASA, "Windows 11"))
fatto = {"disegni_fatti": [{}], "opera_tentata": True, "finestra_vista": "Senza titolo - Paint"}
chk("a disegno finito niente tratti sopra, ma salvare si'", "gia' dipinto" in lavoro_pc.da_dipingere(fatto, "pc_trascina", {}, CASA, "Windows 11") and not lavoro_pc.da_dipingere(fatto, "pc_premi_tasti", {"tasti": "ctrl+s"}, CASA, "Windows 11"))

# ---- «ho completato il disegno», col foglio vuoto
def fine(**altro):
    return {"sul_pc": True, "chiesto": CASA, "user_message": CASA, "nomi_attivi": {"pc_disegna_testo", "pc_apri"}, **altro}


DETTO = "Fatto! Ho completato il disegno della casa con l'albero e il sole in Paint."
s = fine()
nota = fine_lavoro.manca(s, DETTO)
chk("foglio vuoto: rimandato a dipingerlo", "pc_disegna_testo" in nota and "non c'e' ancora niente" in nota, nota)
chk("se insiste, la verita' si aggiunge", not fine_lavoro.manca(s, DETTO) and "il foglio è rimasto vuoto" in fine_lavoro.la_verita(s, DETTO))
chk("se lo ammette, basta cosi'", fine_lavoro.la_verita(s, "Il disegno non è riuscito: adesso non posso crearlo.") == "Il disegno non è riuscito: adesso non posso crearlo.")
chk("dipinto, tirato a mano o arrivato in chat: niente da dire", not any(fine_lavoro.manca(fine(**x), DETTO) for x in ({"disegni_fatti": [{}]}, {"tratti": 3}, {"media": ["/media/a.png"]})))
s = fine()
fine_lavoro.gesto(s, "pc_trascina", {}, "NON DISEGNATO: i punti sono fuori dal foglio.")
chk("un tratto fuori dal foglio non conta", not s.get("tratti") and fine_lavoro.manca(s, DETTO))
fine_lavoro.gesto(s, "pc_trascina", {}, "Trascinato.")
chk("un tratto riuscito si'", s.get("tratti") == 1)

# ---- il percorso intero, col PC finto
from app import ai_router, collegamento_pc, disegni_chat, generatore, media, piani  # noqa: E402
chiamate, restituite = [], []


async def chiedi_finto(utente, pc_id, azione, args=None, attesa=0):
    chiamate.append((azione, args or {}))
    return {"ok": True, "testo": "Disegnato in Paint.", "foto": base64.b64encode(b"\xff\xd8finta").decode(), "disegno": {"id": "d1", "finestra": "Senza titolo - Paint"}} if azione == "schermo_disegna" else {"ok": True, "testo": "ok"}


async def consenti_finto(*a, **k):
    return True


def giu(*a, **k):
    raise generatore.ImmagineError("i servizi gratuiti di oggi sono finiti")


veri = (collegamento_pc.chiedi, collegamento_pc.chiedi_consenso, generatore.genera_opera, piani.prenota_foto, piani.restituisci_foto, media.salva_media, ai_router.testo_in_gara)
collegamento_pc.chiedi, collegamento_pc.chiedi_consenso, generatore.genera_opera = chiedi_finto, consenti_finto, giu
piani.prenota_foto, piani.restituisci_foto, media.salva_media = (lambda u, standard=False: {"modello": ""}), (lambda u, s: restituite.append(s)), (lambda u, t, d: "/media/opera.png")


async def nessuna_ai(m, campo, evita=()):
    raise RuntimeError("nessuna AI libera")
ai_router.testo_in_gara = nessuna_ai


def stato(chiesto, chat):
    return {"username": "pittore", "conv_id": chat, "modo": "autonomia", "user_message": chiesto, "chiesto": chiesto, "luogo_pc": {"pc": "p1", "cartella": ""}, "pc_code": [{"id": "p1", "nome": "PC1", "sistema": "Windows 11", "versione": "17"}],
            "pc_chat": [{"id": "p1", "nome": "PC1", "sistema": "Windows 11", "versione": "18"}], "sul_pc": True, "nomi_attivi": ai_router._NOMI_PC_TUTTI, "schermo_ok": {"p1"}}


try:
    st = stato(CASA, "forme-1")
    uno = asyncio.run(ai_router._esegui_schermo(st, "pc_apri", {"cosa": "Paint"}))
    chk("il PC non apre Paint per niente", uno.startswith("NON FATTO") and not chiamate, (uno[:200], chiamate))
    due = asyncio.run(ai_router._esegui_schermo(st, "pc_apri", {"cosa": "Paint"}))
    disegnate = [a for n, a in chiamate if n == "schermo_disegna"]
    img = Image.open(io.BytesIO(base64.b64decode(disegnate[0]["immagine"]))) if disegnate else None
    chk("la seconda volta al PC arriva la casa composta da Jack, da dipingere", img is not None and img.size == (1344, 768) and simile(img.getpixel((10, 760)), (0x5f, 0xae, 0x45), 40), (due[:300], [n for n, _a in chiamate]))
    chk("si dice che e' a forme semplici, e non conta nel piano", "forme semplici" in due and len(restituite) == 1 and not st.get("opera_nota"), due[-400:])
    chk("il disegno e' in chat", "/media/opera.png" in (st.get("media") or []))
    chiamate.clear()
    tre = asyncio.run(ai_router._esegui_schermo({**st, "finestra_vista": "Senza titolo - Paint"}, "pc_trascina", {"punti": [[10, 10], [50, 60]]}))
    chk("e poi nessun tratto a mano ci passa sopra", "gia' dipinto" in tre and not chiamate, (tre, chiamate))
    chiamate.clear()
    st = stato("Apri Paint e disegna un drago che sputa fuoco", "forme-2")
    esito = asyncio.run(ai_router._esegui_schermo(st, "pc_disegna_testo", {"descrizione": "a dragon breathing fire", "titolo": "Drago"}))
    chk("se non lo sa disegnare nessuno lo dice, e il PC non si muove", "Non sono riuscito" in esito and not chiamate, esito)
finally:
    collegamento_pc.chiedi, collegamento_pc.chiedi_consenso, generatore.genera_opera, piani.prenota_foto, piani.restituisci_foto, media.salva_media, ai_router.testo_in_gara = veri

print("\nTUTTO OK" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
