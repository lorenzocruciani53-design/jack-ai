"""Foto e video per piano: quante al giorno / a settimana, qualita' del piano poi standard, video dal Plus in su,
nessun limite per gli amministratori, contatori che ripartono, e Jack che li rispetta quando crea foto e video."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", PIANI_ASSEGNATI="pietro:pro,mara:max", POLLINATIONS_API_KEY="")
os.environ["AMMINISTRATORI"] = "capo"
for v in ("FOTO_MODELLO_PLUS", "FOTO_MODELLO_PRO", "FOTO_MODELLO_MAX", "VIDEO_MODELLO_PLUS", "VIDEO_MODELLO_PRO", "VIDEO_MODELLO_MAX"):
    os.environ.pop(v, None)
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import threading
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from app import main, users, piani, preferenze, ai_router, generatore, config

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

for nome in ("gina", "paolo", "pietro", "capo", "gara", "mara"):
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)
finita = {"piano": "plus", "fino": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()}
for nome in ("gina", "gara"):
    preferenze.aggiorna_interni(nome, lambda d: d.__setitem__("_prova", dict(finita)))

def quante(nome, n):
    fatte, errore = [], None
    for _ in range(n):
        try:
            fatte.append(piani.prenota_foto(nome))
        except piani.Limite as exc:
            errore = str(exc); break
    return fatte, errore

# Gratis: 20 foto al giorno in qualita' standard, poi basta.
chk("gina e' su Gratis", piani.piano_di("gina") == "gratis")
fatte, errore = quante("gina", 22)
chk("Gratis: 20 foto", len(fatte) == 20, len(fatte))
chk("Gratis: tutte standard col modello gratuito, senza avvisi", all(f["qualita"] == "standard" and not f["modello"] and not f["nota"] for f in fatte))
chk("Gratis: la ventunesima no, e dice quando ripartono e cosa da' Plus", errore and "mezzanotte" in errore and "Plus" in errore and "100" in errore, errore)
# Senza un modello video vero i video sono spenti per tutti: niente strumento, niente promesse.
nomi = lambda: {t["function"]["name"] for t in ai_router._strumenti_attivi(ai_router.TOOLS, {})}
chk("video spenti senza modello vero", not piani.video_attivi() and "genera_video" not in nomi() and "genera_immagine" in nomi())
for chi in ("paolo", "capo"):
    try:
        piani.prenota_video(chi); chk(f"video spenti anche per {chi}", False)
    except piani.Limite as exc:
        chk(f"video spenti anche per {chi}: Jack propone un'immagine", "Per ora" in str(exc) and "immagine" in str(exc), str(exc))
chk("uso: video spenti", piani.uso_media("paolo")["video_attivi"] is False)
config.POLLINATIONS_API_KEY = "finta"
chk("solo la chiave non basta", not piani.video_attivi())
os.environ["VIDEO_MODELLO_PLUS"] = "video-plus"
chk("con chiave e modello video i video tornano da soli", piani.video_attivi() and "genera_video" in nomi() and piani.uso_media("paolo")["video_attivi"])
try:
    piani.prenota_video("gina"); chk("Gratis: niente video", False)
except piani.Limite as exc:
    chk("Gratis: niente video, Jack propone Plus", "Plus" in str(exc), str(exc))

# Plus (la prova che parte da sola): 20 in alta qualita', poi standard fino a 100.
os.environ["FOTO_MODELLO_PLUS"] = "modello-plus"
chk("paolo e' in prova Plus", piani.piano_di("paolo") == "plus")
fatte, errore = quante("paolo", 101)
chk("Plus: 100 foto", len(fatte) == 100, len(fatte))
chk("Plus: le prime 20 in alta qualita' col modello del piano", all(f["in_qualita"] and f["qualita"] == "alta" and f["modello"] == "modello-plus" for f in fatte[:20]))
chk("Plus: dalla ventunesima standard, col modello gratuito", all(not f["in_qualita"] and f["qualita"] == "standard" and not f["modello"] for f in fatte[20:]))
chk("Plus: l'avviso del passaggio a standard una volta sola, alla ventunesima", [i for i, f in enumerate(fatte) if f["nota"]] == [20], [i for i, f in enumerate(fatte) if f["nota"]])
chk("Plus: finite, propone Pro con 300", errore and "Pro" in errore and "300" in errore, errore)
uso = piani.uso_media("paolo")
chk("uso: 100 foto, 20 di qualita'", uso["foto_usate"] == 100 and uso["foto_qualita_usate"] == 20, uso)
piani.restituisci_foto("paolo", fatte[-1])
chk("una foto non riuscita non conta", piani.uso_media("paolo")["foto_usate"] == 99)

# Video Plus: 7 a settimana da 5 secondi.
video = []
for _ in range(8):
    try:
        video.append(piani.prenota_video("paolo"))
    except piani.Limite as exc:
        errore_video = str(exc)
chk("Plus: 7 video da 5 secondi", len(video) == 7 and all(v["secondi"] == 5 for v in video), video)
chk("Plus: l'ottavo no, ripartono lunedi' e Pro ne ha 10", "lunedì" in errore_video and "10" in errore_video, errore_video)
piani.restituisci_video("paolo")
chk("un video non riuscito non conta", piani.uso_media("paolo")["video_usati"] == 6)

# Pro: il modello del piano sotto se il suo non c'e'; 8 secondi.
chk("pietro e' Pro", piani.piano_di("pietro") == "pro")
f = piani.prenota_foto("pietro")
chk("Pro senza modello suo: usa quello di Plus", f["modello"] == "modello-plus" and f["qualita"] == "molto alta", f)
os.environ["FOTO_MODELLO_PRO"] = "modello-pro"
chk("Pro col modello suo", piani.prenota_foto("pietro")["modello"] == "modello-pro")
chk("Pro: video da 8 secondi", piani.prenota_video("pietro")["secondi"] == 8)

# Max: 15 in qualita' massima, poi 25 molto alta, poi standard; ogni qualita' col suo modello.
os.environ["FOTO_MODELLO_MAX"] = "modello-max"
fatte, errore = quante("mara", 42)
chk("Max: 15 massima col modello Max", all(f["qualita"] == "massima" and f["modello"] == "modello-max" for f in fatte[:15]))
chk("Max: poi 25 molto alta col modello Pro", all(f["qualita"] == "molto alta" and f["modello"] == "modello-pro" for f in fatte[15:40]))
chk("Max: poi standard", all(f["qualita"] == "standard" and not f["modello"] for f in fatte[40:]))
avvisi = [(i, f["nota"]) for i, f in enumerate(fatte) if f["nota"]]
chk("Max: un avviso a ogni cambio di qualita'", [i for i, _ in avvisi] == [15, 40] and "25" in avvisi[0][1] and "standard" in avvisi[1][1], avvisi)
chk("Max: 1000 al giorno", piani.FOTO["max"]["al_giorno"] == 1000 and errore is None)

# Amministratori: nessun limite, il meglio.
fatte, errore = quante("capo", 250)
chk("admin: nessun limite di foto", len(fatte) == 250 and errore is None)
chk("admin: qualita' massima", fatte[0]["qualita"] == "massima")
chk("admin: video da 10 secondi, senza limite", all(piani.prenota_video("capo")["secondi"] == 10 for _ in range(15)))

# Il giorno dopo le foto ripartono; la settimana dopo i video.
oggi, settimana = piani._oggi, piani._settimana
piani._oggi = lambda: "2099-01-01"
chk("giorno nuovo: Gina rifa' foto", piani.prenota_foto("gina")["qualita"] == "standard")
piani._settimana = lambda: "2099-W01"
chk("settimana nuova: Paolo rifa' video", piani.prenota_video("paolo")["secondi"] == 5)
piani._oggi, piani._settimana = oggi, settimana

# Richieste tutte insieme: non si va oltre il limite.
riuscite = []
def prova():
    try:
        piani.prenota_foto("gara"); riuscite.append(1)
    except piani.Limite:
        pass
fili = [threading.Thread(target=prova) for _ in range(25)]
[t.start() for t in fili]; [t.join() for t in fili]
chk("25 richieste insieme su Gratis: esattamente 20", len(riuscite) == 20, len(riuscite))

# Il generatore riceve il modello e la durata del piano.
chk("generatore: il modello del piano finisce nell'indirizzo", "model=modello-x" in generatore._url_con_chiave("gatto", 64, 64, None, "modello-x"))
visti = {}
def finto_vero(prompt, modello="", secondi=None):
    visti.update(modello=modello, secondi=secondi); return b"0" * 6000
vero_originale = generatore._video_vero
generatore._video_vero = finto_vero
tipo, dati, e_vero = generatore.genera_video("un gatto", None, "video-pro", 8)
chk("generatore: modello e durata del video passano al modello vero", visti == {"modello": "video-pro", "secondi": 8} and e_vero, visti)
generatore._video_vero = vero_originale

# Jack: crea la foto col modello del piano; al limite non la crea e lo dice; se fallisce non conta.
chiamate = []
def finta_immagine(prompt, formato="quadrato", modello=""):
    chiamate.append(modello); return "image/png", b"\x89PNG\r\n\x1a\n" + b"0" * 100
generatore.genera_immagine = finta_immagine
def esegui(nome_utente, strumento):
    stato = {"messages": [], "username": nome_utente, "prefs": {}, "user_message": "fammi un gatto",
             "nomi_attivi": {"genera_immagine", "genera_video"}, "media": [], "passi": []}
    call = {"id": "c1", "function": {"name": strumento, "arguments": '{"prompt": "a cat"}'}}
    asyncio.run(ai_router._esegui_chiamata(stato, call))
    return stato["messages"][-1]["content"], stato["media"]

users.registra("lia", "lia@prova.it", "segreta123", confermata=True)
testo, media_creati = esegui("lia", "genera_immagine")
chk("Jack crea la foto (Plus in prova) col modello del piano", media_creati and chiamate == ["modello-plus"] and "generata" in testo, testo)
testo, media_creati = esegui("gara", "genera_immagine")
chk("Jack al limite non crea la foto e riferisce il limite", not media_creati and "limite del piano" in testo and "mezzanotte" in testo, testo)
testo, media_creati = esegui("gina", "genera_video")
chk("Jack su Gratis non crea video e propone Plus", not media_creati and "Plus" in testo, testo)
def rotta(*a, **k):
    raise generatore.ImmagineError("servizio giu'")
generatore.genera_immagine = rotta
prima = piani.uso_media("lia")["foto_usate"]
testo, media_creati = esegui("lia", "genera_immagine")
chk("foto non riuscita: Jack lo dice e non conta", "Non sono riuscito" in testo and piani.uso_media("lia")["foto_usate"] == prima, testo)

# L'app riceve i numeri per la pagina Piano.
c = TestClient(main.app)
chk("login paolo", c.post("/login", data={"username": "paolo", "password": "segreta123"}).status_code == 200)
a = c.get("/api/whoami").json()
chk("whoami: uso e regole di foto e video", a.get("media", {}).get("foto", {}).get("plus", {}).get("al_giorno") == 100 and "video_usati" in a["media"], a.get("media"))

print("\nTUTTO OK" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
