"""Foto «di qualita'» e video: si promettono e si contano solo quando ci sono davvero (modello acceso).
Senza, Jack non dice «finite quelle di qualita'» e le pagine non parlano di video. Nessuna chiamata vera."""
import os, sys, pathlib, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", DATI_LOCALI="", SECRET_KEY="t", POLLINATIONS_API_KEY="",
                  DATI_LOCALI_DIR=tempfile.mkdtemp())
for k in [k for k in os.environ if k.startswith(("FOTO_MODELLO_", "VIDEO_MODELLO_"))] + ["POLLINATIONS_VIDEO_MODEL"]:
    os.environ.pop(k, None)
from fastapi.testclient import TestClient
from app import main, users, piani, ai_router, config, preferenze

ok = True
def chk(nome, cond, dettaglio=""):
    global ok
    ok = ok and bool(cond)
    print(("OK  " if cond else "FAIL"), nome, "" if cond else dettaglio)

config.POLLINATIONS_API_KEY = ""
users.registra("ada", "ada@example.com", "password123", confermata=True)
chk("ada e' in prova Plus", piani.piano_di("ada") == "plus")
chk("senza modello migliore le foto di qualita' non ci sono", not piani.foto_qualita_attive())
prenotazioni = [piani.prenota_foto("ada") for _ in range(25)]
chk("nessuna foto conta come «di qualita'» e nessun avviso «finite quelle di qualita'»",
    not any(p["in_qualita"] or p["nota"] for p in prenotazioni), [p for p in prenotazioni if p["nota"]][:1])
m = piani.uso_media("ada")
chk("la pagina Piano non promette livelli di qualita'", not m["foto_qualita_attive"] and all(not f["livelli"] for f in m["foto"].values()))
testo = ai_router.novita_per("quante foto posso fare col piano plus?")
chk("Jack sa che le foto sono tutte della stessa qualita'", "stessa qualita'" in testo and "{{" not in testo and "in alta qualita'" not in testo, testo[-600:])
chk("...e che i video per ora non ci sono", "non li crea" in testo)
termini = TestClient(main.app).get("/termini").text
chk("i Termini non promettono video spenti", "immagini e video" not in termini and "{{" not in termini)

# Con un modello migliore acceso, i livelli tornano.
config.POLLINATIONS_API_KEY = "finta"
os.environ["FOTO_MODELLO_PLUS"] = "modello-migliore"
preferenze.aggiorna_interni("ada", lambda d: d.pop("_uso_media", None))
chk("con il modello acceso le foto di qualita' ci sono", piani.foto_qualita_attive())
p = piani.prenota_foto("ada")
chk("la prima foto di Plus e' in qualita' alta col modello giusto", p["in_qualita"] and p["modello"] == "modello-migliore", p)
modifica = piani.prenota_foto("ada", True)
chk("foto modificate e opere per Paint non consumano quelle di qualita'", not modifica["in_qualita"]
    and piani._uso(preferenze.interni("ada"))["foto_qualita"] == 1)
testo = ai_router.novita_per("quante foto posso fare col piano plus?")
chk("e Jack lo dice", "in qualita' alta" in testo, testo[-600:])
print("TUTTO OK" if ok else "QUALCOSA NON VA")
