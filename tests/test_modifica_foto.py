"""Modificare una foto (FLUX.2 klein su Cloudflare, qui simulato): quando la richiesta e' una modifica e quando e'
una domanda, la foto allegata insieme al messaggio, quella «di prima» trovata nella chat, e mai quella di un altro."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="",
                  JACK_SFONDO="", AMMINISTRATORI="", CLOUDFLARE_ACCOUNT_ID="prova", CLOUDFLARE_API_TOKEN="prova")
os.environ.setdefault("SECRET_KEY", "t")
import asyncio, base64, io, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from PIL import Image
from app import ai_router, media, modifica_foto

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

for t in ["rendila invernale", "Togli il sole e metti un arcobaleno", "puoi togliere lo sfondo?", "metti un cappello al gatto",
          "cambia il colore della macchina in rosso", "falla diventare un disegno", "Per favore rimuovi la persona a destra"]:
    chk(f"modifica: {t!r}", modifica_foto.vuole_modifica(t))
for t in ["cosa vedi?", "descrivi la foto", "che macchina è?", "cambieresti qualcosa in questa foto?", "", "leggi lo scontrino"]:
    chk(f"non modifica: {t!r}", not modifica_foto.vuole_modifica(t))

def png(colore):
    f = io.BytesIO(); Image.new("RGB", (300, 200), colore).save(f, "PNG"); return f.getvalue()

chiamate = []
def finta(dati, istruzioni):
    chiamate.append((Image.open(io.BytesIO(dati)).getpixel((5, 5)), istruzioni))
    return "image/png", png((0, 0, 255))
modifica_foto.modifica = finta

mia = media.salva_media("carla.prova", "image/png", png((255, 0, 0)))
altrui = media.salva_media("dario.prova", "image/png", png((0, 255, 0)))

def strumento(argomenti, messaggi, utente="carla.prova"):
    stato = {"messages": messaggi, "username": utente, "prefs": {}, "user_message": "", "media": [], "passi": [],
             "fonti": [], "nomi_attivi": {"modifica_immagine"}}
    asyncio.run(ai_router._esegui_chiamata(stato, {"id": "c", "function": {"name": "modifica_immagine", "arguments": json.dumps(argomenti)}}))
    return stato, stato["messages"][-1]["content"]

stato, r = strumento({"istruzioni": "rendila blu"}, [{"role": "user", "content": f"«gatto.png» ({mia}) ecco"}])
chk("la foto «di prima» si trova e si modifica", r.startswith("Foto modificata") and len(stato["media"]) == 1
    and chiamate[-1][0] == (255, 0, 0) and chiamate[-1][1] == "rendila blu", (r, chiamate))
stato, r = strumento({"istruzioni": "x"}, [{"role": "user", "content": f"![media]({altrui})"}])
chk("la foto di un altro no", r.startswith("Non trovo") and not stato["media"], r)
stato, r = strumento({"istruzioni": "x"}, [{"role": "user", "content": "ciao"}])
chk("nessuna foto: lo dice", r.startswith("Non trovo"), r)

stato = {"messages": [{"role": "user", "content": f"«gatto.png» ({mia}) ecco"}], "username": "carla.prova", "prefs": {},
         "user_message": "rendila blu", "media": [], "passi": [], "fonti": [], "nomi_attivi": {"modifica_immagine"}}
for i in range(3):
    asyncio.run(ai_router._esegui_chiamata(stato, {"id": f"c{i}", "function": {"name": "modifica_immagine", "arguments": "{}"}}))
chk("una sola modifica per richiesta", len(stato["media"]) == 1 and "non rifarla" in stato["messages"][-1]["content"])
stato["user_message"] = "fammi tre versioni diverse"; stato["media"] = []; stato["foto_modificate"] = 0
for i in range(5):
    asyncio.run(ai_router._esegui_chiamata(stato, {"id": f"d{i}", "function": {"name": "modifica_immagine", "arguments": "{}"}}))
chk("tre se ne chiede tre", len(stato["media"]) == 3, len(stato["media"]))
vecchia = "/media/vecchia123.jpg"
fine = ai_router._chiudi({"messages": [{"role": "assistant", "content": f"![media]({vecchia})"}], "media": ["/media/nuova.jpg"]},
                         f"Fatto!\n\n![media]({vecchia})")
chk("il segno di una foto vecchia ricopiato si toglie", vecchia not in fine["reply"] and "/media/nuova.jpg" in fine["reply"]
    and fine["reply"].startswith("Fatto!"), fine["reply"])

async def niente_ai(*a, **k):
    raise AssertionError("non doveva chiamare l'AI")
ai_router._chiama_con_riserve = niente_ai
url = "data:image/png;base64," + base64.b64encode(png((255, 255, 0))).decode()
fine = asyncio.run(ai_router.chat_completion([], "rendila in bianco e nero", image_data_url=url, username="carla.prova"))
chk("foto allegata + «rendila…»: modificata subito", "![media](/media/" in fine["reply"] and chiamate[-1][0] == (255, 255, 0), fine)
chiamate.clear()
async def guarda(*a, **k):
    return {"choices": [{"message": {"role": "assistant", "content": "Vedo un rettangolo giallo."}}]}
ai_router._chiama_con_riserve = guarda
fine = asyncio.run(ai_router.chat_completion([], "cosa vedi?", image_data_url=url, username="carla.prova"))
chk("foto allegata + domanda: la guarda e basta", fine["reply"] == "Vedo un rettangolo giallo." and not chiamate, fine)
chk("strumento offerto (servizio attivo)", any(t["function"]["name"] == "modifica_immagine"
    for t in ai_router._strumenti_attivi(ai_router.TOOLS, {})))
modifica_foto.config.CLOUDFLARE_API_TOKEN = ""
chk("senza Cloudflare non si offre", not any(t["function"]["name"] == "modifica_immagine"
    for t in ai_router._strumenti_attivi(ai_router.TOOLS, {})))
print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
