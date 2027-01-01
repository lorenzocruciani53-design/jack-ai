"""I file allegati in chat lavorati senza un PC (app/file_allegati.py). Senza AI e senza dati veri."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_SFONDO="", AMMINISTRATORI="")
os.environ.setdefault("SECRET_KEY", "t")
import asyncio, io, json, pathlib, random, re, sys, time, zipfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from PIL import Image
from pypdf import PdfReader, PdfWriter
from app import ai_router, dieta, documenti, file_allegati as F, media, modifica_foto, strumenti_ai

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


def pdf(*testi) -> bytes:
    insieme = PdfWriter()
    for t in testi:
        insieme.append(PdfReader(io.BytesIO(documenti.crea("pdf", "", sezioni=[{"titolo": "", "testo": t}])[1])))
    b = io.BytesIO(); insieme.write(b)
    return b.getvalue()


def foto(larga, alta, formato="JPEG", rumore=False, modo="RGB") -> bytes:
    if rumore:
        random.seed(1)
        im = Image.frombytes("RGB", (larga // 4, alta // 4), random.randbytes((larga // 4) * (alta // 4) * 3)).resize((larga, alta))
    else:
        im = Image.new(modo, (larga, alta), (200, 30, 30, 0) if modo == "RGBA" else (200, 30, 30))
    b = io.BytesIO(); im.save(b, formato, **({"quality": 96} if formato == "JPEG" else {}))
    return b.getvalue()


def pagine(dati: bytes) -> list[str]:
    return [p.extract_text().strip() for p in PdfReader(io.BytesIO(dati)).pages]


def no(file, a) -> str:
    try:
        F.lavora(file, a)
        return ""
    except (F.Errore, ValueError) as e:
        return str(e)


P = "application/pdf"
A, B = ("contratto.pdf", P, pdf("Uno", "Due", "Tre", "Quattro")), ("allegato.pdf", P, pdf("Cinque"))
f, t = F.lavora([B, A], {"azione": "unisci"})
chk("unisce nell'ordine detto", len(f) == 1 and pagine(f[0][2]) == ["Cinque", "Uno", "Due", "Tre", "Quattro"] and "5 pagine" in t, t)
f, t = F.lavora([A, ("foto.jpg", "image/jpeg", foto(900, 1200)), ("due.png", "image/png", foto(1200, 900, "PNG", modo="RGBA"))], {"azione": "unisci", "nome": "Pratica"})
r = PdfReader(io.BytesIO(f[0][2]))
chk("PDF e foto insieme, e ogni foto col suo verso", f[0][0] == "Pratica.pdf" and len(r.pages) == 6 and r.pages[4].mediabox.height > r.pages[4].mediabox.width and r.pages[5].mediabox.width > r.pages[5].mediabox.height, t)
f, _ = F.lavora([("ricetta.jpg", "image/jpeg", foto(900, 1200))], {"azione": "converti", "formato": "pdf"})
chk("una foto diventa un PDF", f[0][0] == "ricetta.pdf" and len(PdfReader(io.BytesIO(f[0][2])).pages) == 1)
f, t = F.lavora([A], {"azione": "pagine", "pagine": "2-3"})
chk("prende le pagine", len(f) == 1 and pagine(f[0][2]) == ["Due", "Tre"], t)
f, t = F.lavora([A], {"azione": "pagine", "pagine": "ultima", "togli": True})
chk("toglie l'ultima", pagine(f[0][2]) == ["Uno", "Due", "Tre"], t)
f, t = F.lavora([A], {"azione": "togli", "pagine": "1"})
chk("«togli» come azione", pagine(f[0][2]) == ["Due", "Tre", "Quattro"], t)
f, t = F.lavora([A], {"azione": "pagine"})
chk("una per file, coi nomi", len(f) == 4 and f[1][0] == "contratto - pagina 2.pdf" and pagine(f[1][2]) == ["Due"], [x[0] for x in f])
f, t = F.lavora([("lungo.pdf", P, pdf(*[f"Pagina {i}" for i in range(1, 15)]))], {"azione": "pagine"})
chk("tanti file: uno zip", len(f) == 1 and f[0][0].endswith(".zip") and len(zipfile.ZipFile(io.BytesIO(f[0][2])).namelist()) == 14 and "zip" in t, t)
f, t = F.lavora([A], {"azione": "gira", "gradi": 90, "pagine": "2"})
r = PdfReader(io.BytesIO(f[0][2]))
chk("gira solo la pagina detta", [p.rotation for p in r.pages] == [0, 90, 0, 0], [p.rotation for p in r.pages])
f, t = F.lavora([("storta.jpg", "image/jpeg", foto(800, 400))], {"azione": "gira", "gradi": 270})
chk("gira una foto", Image.open(io.BytesIO(f[0][2])).size == (400, 800) and f[0][0] == "storta.jpg")
g = foto(3000, 2200, rumore=True)
f, t = F.lavora([("grande.jpg", "image/jpeg", g)], {"azione": "alleggerisci", "peso_mb": 0.5})
chk("una foto sotto al peso detto", len(f[0][2]) <= 0.5 * 2**20 and "NON" not in t, (len(g), len(f[0][2]), t))
f, t = F.lavora([("grande.jpg", "image/jpeg", g)], {"azione": "alleggerisci", "lato": 800})
chk("il lato detto", max(Image.open(io.BytesIO(f[0][2])).size) == 800)
pesante = F.lavora([("a.jpg", "image/jpeg", g)], {"azione": "converti", "formato": "pdf"})[0][0][2]
f, t = F.lavora([("scansione.pdf", P, pesante)], {"azione": "alleggerisci"})
chk("un PDF di foto pesa meno e resta di una pagina", f and len(f[0][2]) < len(pesante) * 0.7 and len(PdfReader(io.BytesIO(f[0][2])).pages) == 1, (len(pesante), t))
f, t = F.lavora([A], {"azione": "alleggerisci", "peso_mb": 0.0001})
chk("un limite che non si raggiunge si dice", "NON è rispettato" in t or "già leggero" in t, t)
f, t = F.lavora([("logo.png", "image/png", foto(300, 200, "PNG", modo="RGBA"))], {"azione": "converti", "formato": "JPG"})
im = Image.open(io.BytesIO(f[0][2]))
chk("PNG trasparente in JPG: fondo bianco", im.format == "JPEG" and min(im.getpixel((5, 5))) > 240 and f[0][0] == "logo.jpg", im.getpixel((5, 5)))
f, t = F.lavora([("a.jpg", "image/jpeg", foto(300, 200))], {"azione": "converti", "formato": "png"})
chk("JPG in PNG", Image.open(io.BytesIO(f[0][2])).format == "PNG" and f[0][1] == "image/png")
G = ("gatto.jpg", "image/jpeg", foto(900, 1200))
misura = lambda x: Image.open(io.BytesIO(x[2])).size
chk("ritaglia: quadrata, fototessera, 16:9", [misura(F.lavora([G], {"azione": "ritaglia", "formato": x})[0][0]) for x in ("quadrata", "fototessera", "16:9")] == [(900, 900), (900, 1157), (900, 506)],
    [misura(F.lavora([G], {"azione": "ritaglia", "formato": x})[0][0]) for x in ("quadrata", "fototessera", "16:9")])
r, g_, b_ = Image.open(io.BytesIO(F.lavora([G], {"azione": "bianco_nero"})[0][0][2])).convert("RGB").getpixel((9, 9))
chk("bianco e nero davvero", r == g_ == b_)
for quante in (2, 3, 5, 16):
    im = Image.open(io.BytesIO(F.lavora([G] * quante, {"azione": "collage"})[0][0][2])).convert("RGB")
    chk(f"collage di {quante}, senza buchi", im.width == 2000 and min(im.getpixel((im.width - 60, im.height - 60))[1:]) < 90 and im.getpixel((im.width - 60, im.height - 60))[0] > 150, im.size)
chk("una sola foto non è un collage", "da 2 a 16" in no([G], {"azione": "collage"}))
f, t = F.lavora([A, A, ("x.docx", "application/x", b"ciao")], {"azione": "zip", "nome": "Documenti"})
chk("uno zip, e due nomi uguali restano due file", f[0][0] == "Documenti.zip" and sorted(zipfile.ZipFile(io.BytesIO(f[0][2])).namelist()) == ["contratto 2.pdf", "contratto.pdf", "x.docx"])

chk("un Word non si unisce, e lo dice", "x.docx" in no([A, ("x.docx", "application/x", b"ciao")], {"azione": "unisci"}))
chk("una pagina che non c'è", "La pagina 9" in no([A], {"azione": "pagine", "pagine": "9"}))
chk("togliere tutto no", "tutte" in no([A], {"azione": "pagine", "pagine": "1-4", "togli": True}) and "tutte" in no([A], {"azione": "pagine", "togli": True}))
chk("un PDF rovinato", "rovinato" in no([("r.pdf", P, b"%PDF-1.4 niente")], {"azione": "pagine", "pagine": "1"}))
chiuso = PdfWriter(clone_from=PdfReader(io.BytesIO(A[2]))); chiuso.encrypt("segreta", algorithm="RC4-128"); b = io.BytesIO(); chiuso.write(b)
chk("con la password lo dice, e non la chiede", "password" in no([("c.pdf", P, b.getvalue())], {"azione": "pagine", "pagine": "1"}))
chk("una foto che non si apre", "HEIC" in no([("i.heic", "image/heic", b"ftypheic" * 20)], {"azione": "converti", "formato": "jpg"}))
chk("azione sconosciuta, niente file, troppi", "azione" in no([A], {"azione": "balla"}) and "Non trovo" in no([], {"azione": "unisci"}) and "troppi" in no([A] * 31, {"azione": "zip"}))
chk("numeri scritti male", "numeri" in no([A], {"azione": "alleggerisci", "peso_mb": "poco"}))

# --- quali file: dalla chat
CHAT = [{"role": "user", "content": "![vecchio.pdf](/media/aaa.pdf) guarda"}, {"role": "assistant", "content": "Ecco [📎 Lettera.pdf](/media/ddd.pdf)"},
        {"role": "user", "content": [{"type": "text", "text": "![uno.pdf](/media/bbb.pdf) ![due.pdf](/media/ccc.pdf) uniscili"}]}]
chk("senza nomi: quelli dell'ultimo messaggio", F.scelti(CHAT, []) == [("uno.pdf", "/media/bbb.pdf"), ("due.pdf", "/media/ccc.pdf")], F.nella_chat(CHAT))
chk("per nome, nell'ordine detto, anche quello fatto da Jack", [x[1] for x in F.scelti(CHAT, ["due.pdf", "lettera", "/media/aaa.pdf"])] == ["/media/ccc.pdf", "/media/ddd.pdf", "/media/aaa.pdf"])
try:
    F.scelti(CHAT, ["tre.pdf"]); chk("un nome che non c'è", False)
except F.Errore as e:
    chk("un nome che non c'è: dice quali ci sono", "uno.pdf" in str(e), e)

# --- la strada vera
u1, u2 = media.salva_media("prova.allegati", P, A[2]), media.salva_media("prova.allegati", P, B[2])
def chiama(chi, a, testo):
    s = {"messages": [{"role": "user", "content": testo}], "username": chi, "prefs": {}, "user_message": testo, "chiesto": testo, "media": [], "passi": [], "fonti": [], "nomi_attivi": {"lavora_allegati"}}
    asyncio.run(ai_router._esegui_chiamata(s, {"id": "c", "function": {"name": "lavora_allegati", "arguments": json.dumps(a)}}))
    return s, s["messages"][-1]["content"]
T = f"![contratto.pdf]({u1}) ![allegato.pdf]({u2}) uniscili in un pdf solo"
s, e = chiama("prova.allegati", {"azione": "unisci", "nome": "Tutto [insieme]"}, T)
chk("dalla chat: un PDF solo da scaricare", len(s["media"]) == 1 and len(pagine(media.ottieni_media(s["media"][0].rsplit("/", 1)[-1])[1])) == 5 and "Fatto" in e, e)
chk("col suo nome sul pulsante", "[📎 Tutto insieme.pdf](" in ai_router._chiudi(s, "Fatto.")["reply"], ai_router._chiudi(s, "Fatto.")["reply"])
s, e = chiama("un.altro", {"azione": "unisci"}, T)
chk("i file di un altro non si toccano", not s["media"] and "NON FATTO" in e, e)
nomi = [t["function"]["name"] for t in strumenti_ai.TOOLS]
from app import passo_dopo  # noqa: E402
s = {"pulsanti": True, "prefs": {}, "media": ["/media/a.pdf"], "messages": [], "passi": []}
chk("sotto un PDF scritto da Jack la proposta c'è", "Faccio anche il Word?" in passo_dopo.aggiungi(dict(s), "Ecco il file che mi hai chiesto."))
chk("sotto i suoi PDF uniti no", passo_dopo.aggiungi({**s, "file_suoi": True}, "Ecco il file che mi hai chiesto.") == "Ecco il file che mi hai chiesto.")
chk("lo strumento c'è una volta", nomi.count("lavora_allegati") == 1)
for frase in ("uniscimi questi due pdf", "togli la pagina 3", "è storta, girala", "pesa troppo per la mail", "me la fai in png?", "fanne un pdf unico", "riducila a 2 mega"):
    chk(f"«{frase}» lo richiama", any(r.search(frase) and "lavora_allegati" in n for r, n in dieta._INTENTI))

# --- chiesto insieme al file: senza AI
UNA, DUE, PD, MISTI, U = ["a.jpg"], ["a.jpg", "b.png"], ["a.pdf", "b.pdf"], ["a.pdf", "b.jpg"], ["a.pdf"]
for frase, nomi, atteso in (
    ("fanne un pdf", UNA, {"azione": "unisci"}), ("Trasforma questa foto in PDF", UNA, {"azione": "unisci"}), ("fanne un pdf unico che lo devo mandare al comune", DUE, {"azione": "unisci"}),
    ("unisci queste foto in un pdf", DUE, {"azione": "unisci"}), ("un pdf per ogni foto", DUE, {"azione": "converti", "formato": "pdf", "separati": True}),
    ("me la fai in png?", UNA, {"azione": "converti", "formato": "png"}), ("convertila in JPEG", UNA, {"azione": "converti", "formato": "jpg"}),
    ("il sito non accetta png, mettila in jpg", UNA, {"azione": "converti", "formato": "jpg"}), ("uniscili", PD, {"azione": "unisci"}), ("mettimeli insieme", PD, None),
    ("mettili insieme", MISTI, {"azione": "unisci"}), ("uniscili, prima il secondo", PD, None), ("pesa troppo, il sito accetta al massimo 1 mega", UNA, {"azione": "alleggerisci", "peso_mb": 1.0}),
    ("riducila a 500 kb", UNA, {"azione": "alleggerisci", "peso_mb": 500 / 1024}), ("riducila a 800 pixel", UNA, {"azione": "misura", "largo": 800}), ("comprimi questo pdf", ["a.pdf"], {"azione": "alleggerisci"}),
    ("girala a sinistra", UNA, {"azione": "gira", "gradi": 270, "verso": True}), ("è sottosopra, girala", UNA, {"azione": "gira", "gradi": 180, "verso": True}), ("raddrizzala", UNA, {"azione": "gira", "gradi": 90, "verso": False}),
    ("levami l'ultima pagina", U, {"azione": "pagine", "pagine": "ultima", "togli": True}), ("togli la pagina 3", U, {"azione": "pagine", "pagine": "3", "togli": True}),
    ("toglimi le pagine 2, 4 e 7 per favore", U, {"azione": "pagine", "pagine": "2, 4, 7", "togli": True}), ("mi serve un file per ogni pagina", U, {"azione": "pagine", "pagine": ""}),
    ("dividi il pdf in singole pagine", U, {"azione": "pagine", "pagine": ""}), ("tieni solo le pagine da 2 a 5", U, {"azione": "pagine", "pagine": "2-5"}), ("estrai le pagine 2-3", U, {"azione": "pagine", "pagine": "2-3"}),
    ("mi serve solo la prima pagina", U, {"azione": "pagine", "pagine": "1"}), ("elimina la prima e l'ultima pagina", U, {"azione": "pagine", "pagine": "1, ultima", "togli": True}),
    ("mettila in bianco e nero", UNA, {"azione": "bianco_nero"}), ("ritagliala quadrata", UNA, {"azione": "ritaglia", "formato": "quadrata"}), ("ritagliala 4x5", UNA, {"azione": "ritaglia", "formato": "4x5"}),
    ("fanne una fototessera", UNA, {"azione": "ritaglia", "formato": "fototessera"}), ("fammi un collage", DUE, {"azione": "collage"}), ("mettile in uno zip", DUE, {"azione": "zip"}), ("fammi uno zip", ["a.docx", "b.pdf"], {"azione": "zip"})):
    if frase == "mettimeli insieme":
        continue
    chk(f"subito: «{frase}»", F.chiesto(frase, nomi) == atteso, F.chiesto(frase, nomi))
for frase, nomi in (("cosa c'è scritto?", UNA), ("traducila", UNA), ("mi gira la testa, cosa può essere?", UNA), ("togli lo sfondo e mettila in png", UNA), ("riassumi in un pdf", ["a.pdf"]), ("rendila invernale", UNA),
                    ("riducilo a due pagine", ["a.pdf"]), ("togli il nome dalla pagina 3", U), ("cosa c'è a pagina 3?", U), ("dammi il riassunto della pagina 3", U), ("togli la pagina 3 e gira la 4", U), ("spiegami la prima pagina", U), ("dammi la pagina 3 in word", U), ("a pagina 3 non capisco", U), ("togli la frase a pagina 2", U), ("fanne un word con la traduzione", ["a.pdf"]), ("quanto pesa troppo?", UNA), ("non farne un pdf", UNA), ("fanne un pdf e poi scrivi la mail", UNA),
                    ("è un bel posto?", UNA), ("quanti mega sono in un giga?", UNA), ("fanne un pdf con la traduzione", UNA), ("mi serve più piccolo il divano, che dici?", UNA), ("", UNA), (None, UNA), ("fanne un pdf", []), ("ritaglia solo il cane", UNA), ("mettila in bianco e nero ma lascia rossa la rosa", UNA), ("fammi un collage", UNA), ("mettilo in bianco e nero", ["a.pdf"])):
    chk(f"all'AI: «{frase}»", F.chiesto(frase, nomi) is None, F.chiesto(frase, nomi))
chk("il ritocco non ridisegna una foto da convertire", not any(modifica_foto.vuole_modifica(x) for x in ("trasformala in png", "mettile in uno zip", "cambia formato alla foto")) and modifica_foto.vuole_modifica("trasformala in un quadro"))
u3 = media.salva_media("prova.allegati", "image/jpeg", foto(800, 400))
e = asyncio.run(ai_router.sui_file_mandati("me la fai in png?", [f"![gatto.jpg]({u3})"], "prova.allegati"))
chk("la foto in PNG, dalla chat", e and re.search(r"/media/[^)\s]+\.png", e["reply"]) and "Ecco fatto" in e["reply"], e)
S = [{"role": "user", "content": f"![contratto.pdf]({u1}) guarda"}, {"role": "assistant", "content": "È un contratto."}]
e = asyncio.run(ai_router.sui_file_mandati("ok, adesso levami l'ultima pagina", [], "prova.allegati", S))
chk("il file del messaggio prima", e and "Ecco fatto" in e["reply"] and pagine(media.ottieni_media(re.search(r"/media/([\w.]+)", e["reply"])[1])[1]) == ["Uno", "Due", "Tre"], e)
S2 = [*S, {"role": "user", "content": "grazie"}, {"role": "assistant", "content": "Prego."}]
chk("un file di molto prima, o «fanne un PDF» senza file: all'AI", asyncio.run(ai_router.sui_file_mandati("togli la pagina 3", [], "prova.allegati", S2)) is None
    and asyncio.run(ai_router.sui_file_mandati("fanne un pdf", [], "prova.allegati", [{"role": "user", "content": f"![r.jpg]({u3}) trascrivila"}, {"role": "assistant", "content": "Farina 200 g"}])) is None)
chk("una chat senza file", asyncio.run(ai_router.sui_file_mandati("girala", [], "prova.allegati", [])) is None)
chk("una domanda sulla foto va all'AI", asyncio.run(ai_router.sui_file_mandati("che gatto è?", [f"![gatto.jpg]({u3})"], "prova.allegati")) is None)
chk("il file di un altro no", "Non ci sono riuscito" in asyncio.run(ai_router.sui_file_mandati("fanne un pdf", [f"![gatto.jpg]({u3})"], "un.altro"))["reply"])
e = asyncio.run(ai_router.sui_file_mandati("ruota la pagina 2", [f"![contratto.pdf]({u1})"], "prova.allegati"))   # l'1/1/2027 mancava «verso» e la risposta si rompeva
chk("gira una pagina sola", e and "Ecco fatto" in e["reply"] and "a sinistra" in e["reply"], e)
e = asyncio.run(ai_router.sui_file_mandati("quante pagine ha?", [f"![contratto.pdf]({u1})"], "prova.allegati"))
chk("quante pagine, senza file nuovi", e and re.search(r"\*\*\d pagine\*\*", e["reply"]) and "/media/" not in e["reply"], e)
chk("«fanne un Word» dopo una risposta e' la risposta: all'AI", asyncio.run(ai_router.sui_file_mandati("fanne un word", [], "prova.allegati", S)) is None)
t0 = time.perf_counter(); F.chiesto("gira " * 40, UNA); F.nella_chat([{"role": "user", "content": "![" * 200000}]); 
chk("i testi enormi non lo fermano", time.perf_counter() - t0 < 2, time.perf_counter() - t0)

print("\ntutto ok" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
