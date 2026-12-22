import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", OPENROUTER_API_KEY="", SECRET_KEY="prova-guardami")  # Niente servizi veri nelle prove
"""«Guardami e rifallo»: sul PC le foto a ogni clic e Invio (schermo e tasti finti), online lo strumento
pc_guardami (inizia, fine col modello finto, rifai, elenca, correggi, elimina). Niente AI né PC veri."""
import asyncio, json, pathlib, sys, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from PIL import Image
from app import ai_router, collegamento_pc, guardami, pc_guardami, pc_schermo, provider_ai
ok = lambda cond, m: print(("OK  " if cond else "FAIL"), m) or (cond or sys.exit(1))

# --- Sul PC: schermo, cursore e tasti finti
colore = {"v": (240, 240, 240)}
pc_schermo._cattura = lambda *_: (Image.new("RGB", (1920, 1080), colore["v"]), (0, 0, 1920, 1080))
pc_schermo._cursore = lambda: (960, 540)
pc_schermo.finestra_davanti = lambda: "Fatture - Excel"
premuti = set()
pc_guardami._premuto = lambda codice: codice in premuti
pc_guardami.WINDOWS = True
pc_guardami.OGNI_SECONDI = 0.3


def premi(codice):
    premuti.add(codice); time.sleep(0.12); premuti.discard(codice); time.sleep(0.12)


ok(pc_guardami.esegui("guardami_inizia")["ok"], "inizia a guardare")
ok(pc_guardami.esegui("guardami_inizia").get("gia"), "una seconda volta non ne avvia due")
time.sleep(0.15)
premi(0x01)  # un clic
premi(0x01)
premi(0x0D)  # Invio
time.sleep(0.5)  # schermo uguale: nessuna foto «cambio»
fermo = len(pc_guardami._stato["foto"])
colore["v"] = (20, 90, 200)
time.sleep(0.5)  # schermo cambiato da solo: una foto
stato = pc_guardami.esegui("guardami_stato")
fine = pc_guardami.esegui("guardami_fine")
tipi = [f["tipo"] for f in fine["foto"]]
ok(tipi[0] == "inizio" and tipi.count("clic") == 2 and tipi.count("invio") == 1 and tipi[-1] == "fine", f"una foto a ogni clic e Invio ({tipi})")
ok(tipi.count("cambio") == 1 and fermo == 4, "una foto in più solo se lo schermo cambia da solo")
ok(all(f["img"].startswith("data:image/jpeg;base64,") and f["finestra"] == "Fatture - Excel" and "impronta" not in f for f in fine["foto"]),
   "foto JPEG con la finestra davanti")
ok(stato["attiva"] and not pc_guardami.esegui("guardami_stato")["attiva"] and not pc_guardami._stato["foto"], "finito: si ferma e non tiene niente")
ok(not any(k in pathlib.Path("app/pc_guardami.py").read_text(encoding="utf-8") for k in ("keyboard.on_press", "GetKeyNameText", "ToUnicode")),
   "non registra i tasti premuti (solo che c'è stato un Invio)")
pc_guardami.FOTO_MASSIME = 3
pc_guardami.esegui("guardami_inizia"); time.sleep(0.1)
for _ in range(4):
    premi(0x01)
ok(not pc_guardami._stato["attiva"] and len(pc_guardami.esegui("guardami_fine")["foto"]) <= 4, "si ferma da solo al massimo di foto")
pc_guardami.FOTO_MASSIME = 30
ok(pc_schermo.esegui("schermo_guardami_stato", {})["ok"], "le azioni arrivano da pc_schermo")

# --- La scelta delle foto per il modello
tante = [{"tipo": "inizio", "t": 0}] + [{"tipo": "clic" if i % 3 else "cambio", "t": i} for i in range(1, 40)] + [{"tipo": "fine", "t": 40}]
scelte = guardami.scegli_foto(tante)
ok(len(scelte) <= guardami.FOTO_AL_MODELLO and scelte[0]["tipo"] == "inizio" and scelte[-1]["tipo"] == "fine"
   and all(f["tipo"] != "cambio" for f in scelte[1:-1]), "al modello: prima, ultima e i clic")

# --- Online: lo strumento
CHIESTE = []


async def chiedi_finto(utente, pc_id, azione, argomenti=None, attesa=0):
    CHIESTE.append(azione)
    if azione == "schermo_guardami_fine":
        return {"ok": True, "foto": [{"tipo": "inizio", "t": 0, "finestra": "Excel", "img": "data:image/jpeg;base64,AAA"},
                                     {"tipo": "clic", "t": 2, "finestra": "Excel", "img": "data:image/jpeg;base64,BBB"}]}
    return {"ok": True}

VISTE = []


async def modello_finto(messaggi, modello, strumenti):
    VISTE.append((messaggi, modello))
    return {"testo": "1. Apri Excel.\n2. Clicca «Nuova fattura».\n3. Scrivi {CLIENTE}.\nDa chiedere ogni volta: CLIENTE\nRisultato: fattura salvata."}


collegamento_pc.chiedi = chiedi_finto
ai_router._chiama_con_riserve = modello_finto
provider_ai.testo_risposta = lambda r: r["testo"]
ai_router._evento = lambda *a: None
PC = [{"id": "pc1", "nome": "PC1", "acceso": True}]


def strumento(**argomenti):
    stato = {"messages": [], "username": "eva", "prefs": {}, "user_message": "", "nomi_attivi": {"pc_guardami"}, "pc_utente": PC}
    asyncio.run(ai_router._esegui_chiamata(stato, {"id": "c1", "function": {"name": "pc_guardami", "arguments": json.dumps(argomenti)}}))
    return stato["messages"][-1]["content"]


ok("pc_guardami" in {t["function"]["name"] for t in ai_router.TOOLS_SISTEMA}, "strumento tra quelli del PC")
r = strumento(azione="inizia")
ok(CHIESTE[-1] == "schermo_guardami_inizia" and "non registro i tasti" in r and "fatto" in r, "inizia: spiega all'utente cosa succede")
r = strumento(azione="fine", nome="fattura del mese", nota="la faccio per ogni cliente")
messaggio = VISTE[-1][0][0]["content"]
ok(VISTE[-1][1] == ai_router.MODELLO_VISIONE and sum(1 for c in messaggio if c["type"] == "image_url") == 2
   and "fattura del mese" in messaggio[0]["text"] and "{NOME DEL DATO}" in messaggio[0]["text"], "le foto vanno al modello che vede")
ok("«fattura del mese» salvata" in r and "Nuova fattura" in r, "procedura salvata e mostrata")
ok("fattura del mese" in strumento(azione="elenca"), "elenco delle procedure")
r = strumento(azione="rifai", nome="fattura", dati="cliente Rossi")
ok("PROCEDURA «fattura del mese»" in r and "cliente Rossi" in r and "Nuova fattura" in r and "pc_clicca_elemento" in r,
   "rifai: Jack riceve i passi e i dati di questa volta (anche col nome a metà)")
ok("corretta" in strumento(azione="correggi", nome="fattura del mese", passi="1. Apri Excel e basta.")
   and "Apri Excel e basta" in strumento(azione="rifai", nome="fattura del mese"), "correggi riscrive i passi")
ok("eliminata" in strumento(azione="elimina", nome="fattura del mese") and "Non ci sono" in strumento(azione="elenca"), "elimina")
ok("Non trovo" in strumento(azione="rifai", nome="boh"), "procedura inesistente: lo dice")


async def poche_foto(utente, pc_id, azione, argomenti=None, attesa=0):
    return {"ok": True, "foto": [{"tipo": "inizio", "img": "data:image/jpeg;base64,AAA"}]}

collegamento_pc.chiedi = poche_foto
ok("Non ho visto abbastanza" in strumento(azione="fine", nome="x"), "senza clic non salva niente")


async def vecchio(utente, pc_id, azione, argomenti=None, attesa=0):
    return {"ok": False, "errore": "Azione dello schermo sconosciuta: aggiorna Jack su questo PC."}

collegamento_pc.chiedi = vecchio
ok("versione vecchia" in strumento(azione="inizia"), "Jack vecchio sul PC: chiede di aggiornarlo")
PC[0]["acceso"] = False
ok("spento" in strumento(azione="inizia"), "PC spento: lo dice")
build = pathlib.Path(".github/workflows/build-windows.yml").read_text(encoding="utf-8")
ok("--hidden-import app.pc_guardami" in build, "pc_guardami è dentro Jack per Windows")
print("tutto ok")
