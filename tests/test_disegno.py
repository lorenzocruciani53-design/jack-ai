"""Jack ricopia una foto in Paint (app/disegno.py): il piano del disegno somiglia alla foto, la tela si trova
guardando lo schermo, e in Jack Code una foto non spegne gli strumenti. Niente mouse vero e niente AI vera."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="", JACK_PERSONALE="1", JACK_SENZA_CORNICE="1")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import base64
import io
import json

from PIL import Image, ImageDraw

from app import ai_router, collegamento_pc, disegno

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


def foto_finta() -> Image.Image:
    """Un tramonto disegnato: cielo arancio sfumato, sole giallo, terra scura."""
    img = Image.new("RGB", (300, 200))
    d = ImageDraw.Draw(img)
    for y in range(130):
        d.line((0, y, 300, y), fill=(255, 120 + y // 3, 40))
    d.ellipse((120, 80, 180, 140), fill=(255, 240, 120))
    d.rectangle((0, 130, 300, 200), fill=(40, 25, 20))
    return img


def errore_medio(a: Image.Image, b: Image.Image) -> float:
    a, b = a.convert("RGB").resize((60, 40)), b.convert("RGB").resize((60, 40))
    pa, pb = list(a.getdata()), list(b.getdata())
    return sum(abs(x - y) for p, q in zip(pa, pb) for x, y in zip(p, q)) / (len(pa) * 3)


# ---------------------------------------------------------------- il piano del disegno
img = foto_finta()
piano = disegno.pianifica(img, 600, 400, 2, "alto")
reso = disegno.rendi(piano)
x, y, w, h = piano["disegno"]
chk("il disegno sta nella tela, senza deformare la foto", 0 <= x and 0 <= y and x + w <= 600 and y + h <= 400
    and abs(w / h - 1.5) < 0.05, piano["disegno"])
chk("somiglia alla foto (errore medio piccolo)", errore_medio(reso.crop((x, y, x + w, y + h)), img) < 12,
    errore_medio(reso.crop((x, y, x + w, y + h)), img))
chk("colori in esadecimale", all(len(s["colore"]) == 7 and s["colore"].startswith("#") for s in piano["strati"]))
chk("il bianco non si passa (la tela e' gia' bianca)", all(min(int(s["colore"][i:i + 2], 16) for i in (1, 3, 5))
                                                           < disegno.BIANCO for s in piano["strati"]))
chk("tratti dentro la tela", all(0 <= t[0] <= t[1] < 600 and 0 <= t[2] < 400 for s in piano["strati"] for t in s["tratti"]))
veloce = disegno.pianifica(img, 600, 400, 5, "basso")
chk("dettaglio basso: meno colori e meno tratti", len(veloce["strati"]) <= 20 and veloce["tratti"] < piano["tratti"],
    (len(veloce["strati"]), veloce["tratti"], piano["tratti"]))
fine = disegno.pianifica(img, 1200, 900, 1, "alto")
chk("con la punta fine il disegno resta sotto il massimo dei tratti", fine["tratti"] <= disegno.MAX_TRATTI, fine["tratti"])
citta = Image.effect_noise((400, 260), 90).convert("RGB")  # piena di particolari, come una citta' di notte
alto = disegno.pianifica(citta, 1400, 800, 2, "alto")
massimo = disegno.pianifica(citta, 1400, 800, 1, "massimo")
chk("foto piena di particolari: «alto» resta sotto il massimo dei tratti (pochi minuti)", alto["tratti"] <= disegno.MAX_TRATTI, alto["tratti"])
chk("«massimo» usa tutta la tela, con piu' colori e piu' tratti", massimo["disegno"][3] > alto["disegno"][3] * 1.5
    and len(massimo["strati"]) > len(alto["strati"]) and massimo["tratti"] > alto["tratti"],
    (massimo["disegno"], alto["disegno"], len(massimo["strati"]), massimo["tratti"]))
chk("«massimo» chiede la punta piu' fine", disegno.PUNTA["massimo"] == 1)
chk("una stima del tempo", 10 < disegno.durata_stimata(piano) < 1200, disegno.durata_stimata(piano))
trasparente = Image.new("RGBA", (50, 50), (0, 0, 0, 0))
buf = io.BytesIO(); trasparente.save(buf, "PNG")
chk("PNG trasparente: lo sfondo diventa bianco", disegno.apri_foto(buf.getvalue()).getpixel((5, 5)) == (255, 255, 255))
try:
    disegno.apri_foto(b"non e' una foto")
    chk("foto rovinata: errore chiaro", False)
except disegno.ErroreDisegno as e:
    chk("foto rovinata: errore chiaro", "foto" in str(e))

# ---------------------------------------------------------------- la tela si trova guardando lo schermo
schermo = Image.new("RGB", (1280, 720), (243, 243, 243))
ImageDraw.Draw(schermo).rectangle((20, 140, 1259, 689), fill="white")
ImageDraw.Draw(schermo).rectangle((5, 5, 60, 60), fill="white")  # un pulsante bianco piccolo non e' la tela
tx, ty, tw, th = disegno._trova_tela(schermo)
chk("tela trovata", abs(tx - 20) <= 8 and abs(ty - 140) <= 8 and abs(tw - 1240) <= 16 and abs(th - 550) <= 16, (tx, ty, tw, th))

# ---------------------------------------------------------------- gli strumenti di Jack
nomi = {t["function"]["name"] for t in ai_router.TOOLS_SCHERMO}
chk("strumenti pc_disegna_foto e pc_trascina", {"pc_disegna_foto", "pc_trascina"} <= nomi)
chk("arrivano al PC come schermo_disegna e schermo_trascina",
    ai_router._AZIONI_SCHERMO["pc_disegna_foto"] == "schermo_disegna" and ai_router._AZIONI_SCHERMO["pc_trascina"] == "schermo_trascina")

foto_url = "data:image/png;base64," + base64.b64encode((lambda b: (img.save(b, "PNG"), b.getvalue())[1])(io.BytesIO())).decode()
chiamate = []


async def chiedi_finto(utente, pc, azione, args=None, attesa=60):
    chiamate.append((azione, dict(args or {}), attesa))
    return {"ok": True, "testo": "Disegno finito in Paint."}

vero_chiedi = collegamento_pc.chiedi
collegamento_pc.chiedi = chiedi_finto
vero_descrivi, vero_chiama = ai_router._descrivi_foto, ai_router._chiama_con_riserve
try:
    luogo = {"pc": "pc-finto", "pc_nome": "PC2", "cartella": str(RADICE)}
    pc = [{"id": "pc-finto", "nome": "PC2", "acceso": True}]

    def stato(chat):
        return {"luogo_pc": luogo, "username": "pittore", "conv_id": chat, "modo": "auto", "pc_utente": pc,
                "schermo_ok": {"pc-finto"}, "model": ai_router.MODELLO_GENERICO}

    esito = asyncio.run(ai_router._esegui_schermo(stato("chat-vuota"), "pc_disegna_foto", {}))
    chk("senza foto nella chat: lo dice e non tocca il PC", "nessuna foto" in esito and not chiamate, esito)
    ai_router._ricorda_foto("pittore", "chat-1", [foto_url])
    esito = asyncio.run(ai_router._esegui_schermo(stato("chat-1"), "pc_disegna_foto", {"dettaglio": "medio"}))
    azione, args, attesa = chiamate[-1]
    chk("con la foto: al PC arriva schermo_disegna con la foto", azione == "schermo_disegna" and args.get("immagine")
        and args.get("dettaglio") == "medio", (azione, list(args)))
    chk("il PC ha tutto il tempo per disegnare", attesa >= 900, attesa)
    asyncio.run(ai_router._esegui_schermo(stato("chat-1"), "pc_disegna_foto", {"dettaglio": "massimo"}))
    chk("al massimo dettaglio Jack aspetta piu' di un'ora", chiamate[-1][2] > 3600 and chiamate[-1][1].get("dettaglio") == "massimo",
        chiamate[-1][2])
    arrivata = Image.open(io.BytesIO(base64.b64decode(args["immagine"])))
    chk("arriva la foto vera (stesse proporzioni)", abs(arrivata.width / arrivata.height - 1.5) < 0.02, arrivata.size)
    chk("la foto e' solo di quella chat", ai_router._foto_da_disegnare({"username": "pittore", "conv_id": "altra"}) == ""
        and ai_router._foto_da_disegnare({"username": "altro", "conv_id": "chat-1"}) == "")
    asyncio.run(ai_router._esegui_schermo(stato("chat-1"), "pc_trascina", {"punti": [[10, 10], [50, 60]]}))
    chk("pc_trascina passa i punti", chiamate[-1][0] == "schermo_trascina" and chiamate[-1][1].get("punti") == [[10, 10], [50, 60]],
        chiamate[-1])

    # In Jack Code una foto non spegne gli strumenti: il modello che lavora la riceve descritta e puo' disegnarla.
    async def descrivi_finta(urls, richiesta):
        return "Un tramonto arancione con il sole giallo."
    visti = {}

    async def modello_finto(messages, model, tools=None, **k):
        visti["tools"] = {t["function"]["name"] for t in tools or []}
        visti["ultimo"] = messages[-1]["content"]
        return {"choices": [{"message": {"content": "Fatto."}}]}
    ai_router._descrivi_foto = descrivi_finta
    ai_router._chiama_con_riserve = modello_finto
    ai_router._pc_dell_utente_vero = ai_router._pc_dell_utente
    ai_router._pc_dell_utente = lambda u: pc
    vero_prompt_pc = ai_router._prompt_pc

    async def prompt_pc_finto(u, l):
        return ""
    ai_router._prompt_pc = prompt_pc_finto
    try:
        asyncio.run(ai_router.chat_completion([], "disegnamelo in Paint", image_data_url=foto_url, username="pittore",
                                               conv_id_corrente="chat-2", luogo_pc=luogo, modo_code="auto"))
    finally:
        ai_router._prompt_pc = vero_prompt_pc
        ai_router._pc_dell_utente = ai_router._pc_dell_utente_vero
    chk("foto in Jack Code: il modello ha gli strumenti del PC", "pc_disegna_foto" in visti.get("tools", set()), visti.get("tools"))
    chk("e la descrizione della foto nel messaggio", "tramonto arancione" in str(visti.get("ultimo")), visti.get("ultimo"))
    chk("la foto resta per il messaggio dopo («disegnala»)", ai_router._foto_da_disegnare({"username": "pittore", "conv_id": "chat-2"}))
finally:
    collegamento_pc.chiedi = vero_chiedi
    ai_router._descrivi_foto, ai_router._chiama_con_riserve = vero_descrivi, vero_chiama

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
