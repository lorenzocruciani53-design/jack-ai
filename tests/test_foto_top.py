"""Le foto top con FLUX e ChatGPT (qui simulati, nessuna chiamata vera): chi fa cosa, quanto si paga, cosa succede quando uno non
risponde o dice di no, e che le foto dell'utente e le chat riservate non arrivano mai a FLUX, che puo' addestrarsi con quello che riceve."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="", MISTRAL_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", POLLINATIONS_API_KEY="", BFL_API_KEY="", OPENAI_API_KEY="", JACK_PERSONALE="", PIANI_ASSEGNATI="", AMMINISTRATORI="capo", JACK_APERTO="1")
os.environ.setdefault("SECRET_KEY", "t")
for v in [v for v in os.environ if v.startswith(("FOTO_MODELLO_", "FOTO_CREDITI"))]:
    os.environ.pop(v)
import asyncio, base64, io, json, pathlib, sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import httpx
from fastapi.testclient import TestClient
from PIL import Image
from app import ai_router, config, crediti, foto_top, generatore, gestione, main, media, modifica_foto, piani, preferenze, temporanee, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

def foto(tipo="JPEG", misura=(64, 64), colore=(10, 120, 200)):
    f = io.BytesIO(); Image.new("RGB", misura, colore).save(f, tipo); return f.getvalue()

# ---------------------------------------------------------------- i due servizi finti
VISTE = []          # (servizio, corpo della richiesta)
COME = {"flux": "va", "openai": "va"}
GIRI = {"n": 0}
def servizi_finti(r: httpx.Request) -> httpx.Response:
    u = str(r.url)
    if u == "https://api.bfl.ai/v1/flux-3.1-image":
        assert r.headers["x-key"] == "chiave-flux"
        VISTE.append(("flux", json.loads(r.content)))
        if COME["flux"] in ("402", "500"):
            return httpx.Response(int(COME["flux"]), json={"detail": "no"})
        dove = "https://altrove.esempio/x" if COME["flux"] == "altrove" else "https://api.us2.bfl.ai/v1/get_result?id=1"
        GIRI["n"] = 0
        return httpx.Response(200, json={"id": "1", "polling_url": dove, "cost": 1.5})
    if u.startswith("https://api.us2.bfl.ai/"):
        GIRI["n"] += 1
        if GIRI["n"] == 1:
            return httpx.Response(200, json={"id": "1", "status": "Generating", "result": None})
        if COME["flux"] == "rifiuta":
            return httpx.Response(200, json={"id": "1", "status": "Request Moderated", "result": None})
        return httpx.Response(200, json={"id": "1", "status": "Ready", "result": {"sample": "https://delivery-us1.bfl.ai/foto.jpeg"}})
    if u == "https://delivery-us1.bfl.ai/foto.jpeg":
        assert "x-key" not in r.headers, "la chiave non va a chi consegna la foto"
        return httpx.Response(200, content=foto())
    if u.startswith("https://api.openai.com/v1/images/"):
        assert r.headers["authorization"] == "Bearer chiave-openai"
        corpo = json.loads(r.content)
        VISTE.append(("openai " + u.rsplit("/", 1)[-1], corpo))
        if COME["openai"] == "rifiuta":
            return httpx.Response(400, json={"error": {"code": "moderation_blocked", "message": "no"}})
        if COME["openai"] == "verifica":
            return httpx.Response(403, json={"error": {"code": None, "type": "invalid_request_error", "message": "Your organization must be verified"}})
        if COME["openai"] == "quota":
            return httpx.Response(429, json={"error": {"code": "insufficient_quota"}})
        if COME["openai"] == "piano" and sum(1 for s, _ in VISTE if s.startswith("openai")) == 1:
            return httpx.Response(429, headers={"retry-after": "0"}, json={"error": {"code": "rate_limit_exceeded"}})
        letta = 1500 if "images" in corpo else 0
        fatta = {"medium": 439, "high": 1756}[corpo["quality"]]
        return httpx.Response(200, json={"data": [{"b64_json": base64.b64encode(foto()).decode()}], "usage": {
            "input_tokens": 200 + letta, "output_tokens": fatta, "input_tokens_details": {"text_tokens": 200, "image_tokens": letta}}})
    raise AssertionError("chiamata inattesa: " + u)
cliente = httpx.Client(transport=httpx.MockTransport(servizi_finti))
foto_top.httpx = type("h", (), {"post": staticmethod(cliente.post), "get": staticmethod(cliente.get), "HTTPError": httpx.HTTPError, "Response": httpx.Response})
foto_top.time = type("t", (), {"sleep": staticmethod(lambda s: None), "time": staticmethod(__import__("time").time), "monotonic": staticmethod(__import__("time").monotonic)})
GRATIS = []
generatore._cloudflare = lambda prompt, *a: GRATIS.append(prompt) or ("image/png", foto("PNG"))
generatore._scarica = lambda url, h: (_ for _ in ()).throw(AssertionError("non doveva uscire: " + url))
generatore.FOTO_CLOUDFLARE_AL_GIORNO = 10_000

def chiavi(flux=True, openai=True):
    config.BFL_API_KEY, config.OPENAI_API_KEY = "chiave-flux" if flux else "", "chiave-openai" if openai else ""
def pulisci(**come):
    VISTE.clear(), GRATIS.clear(), foto_top._fermi.clear()
    COME.update({"flux": "va", "openai": "va", **come})
def prezzi(nome):
    return crediti.stato(nome)["settimana_rimasti"]

abbonata = {"piano": "max", "stato": "active", "fine": (datetime.now(timezone.utc) + timedelta(days=20)).isoformat()}
for nome in ("gina", "mara", "capo", "pina"):
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)
preferenze.aggiorna_interni("mara", lambda d: d.__setitem__("_abbonamento", dict(abbonata)))
preferenze.aggiorna_interni("pina", lambda d: d.__setitem__("_abbonamento", {**abbonata, "piano": "plus"}))

def chiedi(nome, strumento="genera_immagine", frase="fammi un gatto", altro=None, **argomenti):
    stato = {"messages": [{"role": "user", "content": frase}], "username": nome, "prefs": {}, "user_message": frase, "media": [], "passi": [], "fonti": [],
             "nomi_attivi": {"genera_immagine", "modifica_immagine"}, **(altro or {})}
    argomenti = argomenti or {"prompt": "a cat on a sofa"}
    asyncio.run(ai_router._esegui_chiamata(stato, {"id": "c", "function": {"name": strumento, "arguments": json.dumps(argomenti)}}))
    return stato["messages"][-1]["content"], stato["media"]

# ---------------------------------------------------------------- senza chiavi non cambia niente
chiavi(False, False); pulisci()
chk("senza chiavi: niente foto top, come prima", not piani.foto_qualita_attive() and foto_top.fila() == [] and not modifica_foto.disponibile())
strumenti = lambda: {t["function"]["name"]: t["function"]["parameters"]["properties"] for t in ai_router._strumenti_attivi(ai_router.TOOLS, {})}
chk("senza chiavi: lo strumento non parla di qualita'", "qualita" not in strumenti()["genera_immagine"])
r, m = chiedi("mara")
chk("senza chiavi: foto gratuita", m and GRATIS and not VISTE, (r, VISTE))

# ---------------------------------------------------------------- chi fa cosa, e quanto si paga
chiavi(); pulisci()
s = strumenti()
chk("con le chiavi: il cervello puo' scegliere", s["genera_immagine"]["qualita"]["enum"] == ["normale", "massima"] and "qualita" in s["modifica_immagine"])
chk("e la lista di tutti gli strumenti non e' stata toccata", all("qualita" not in t["function"]["parameters"]["properties"] for t in ai_router.TOOLS if t["function"]["name"] in foto_top._CAMPO))
prima = prezzi("mara")
r, m = chiedi("mara", prompt="a cat on a sofa", formato="orizzontale")
chk("foto di tutti i giorni: FLUX «fast», con le misure giuste", [x for x, _ in VISTE] == ["flux"] and VISTE[0][1]["mode"] == "fast" and (VISTE[0][1]["width"], VISTE[0][1]["height"]) == (1344, 768), VISTE)
chk("la descrizione arriva com'e' scritta", VISTE[0][1]["prompt"] == "a cat on a sofa")
chk("costa 15 crediti, quelli veri", m and "generata" in r and prima - prezzi("mara") == 15, prima - prezzi("mara"))
pulisci(); prima = prezzi("mara")
r, m = chiedi("mara", prompt="a flyer", formato="verticale", qualita="massima")
chk("il massimo: ChatGPT 2.6 «high»", [x for x, _ in VISTE] == ["openai generations"] and VISTE[0][1]["model"] == "gpt-image-2.6-sunburst" and VISTE[0][1]["quality"] == "high" and VISTE[0][1]["size"] == "1024x1536", VISTE)
chk("costa i suoi token: 54 crediti", prima - prezzi("mara") == 54, prima - prezzi("mara"))
pulisci(); chiedi("mara", frase="fammi un volantino per la pizzeria Verdolini", prompt="a flyer for a pizzeria")
chk("il cervello non lo dice, la richiesta si': massimo", VISTE[0][1].get("model") == "gpt-image-2.6-sunburst", VISTE)
pulisci(); chiedi("mara", frase="fammi un volantino", prompt="a flyer", qualita="normale")
chk("se il cervello dice normale, normale", VISTE[0][0] == "flux")
for t in ("un logo per il bar", "una locandina", "fammela al massimo", "un cartello con scritto CHIUSO", "il menù del ristorante"):
    chk(f"massimo: {t!r}", foto_top.vuole_massima({}, t))
for t in ("un gatto sul divano", "un tramonto sul mare", "logorata dal tempo, una barca", "disegna un drago"):
    chk(f"normale: {t!r}", not foto_top.vuole_massima({}, t))

# ---------------------------------------------------------------- una chiave sola
descr = lambda: next(t for t in ai_router._strumenti_attivi(ai_router.TOOLS, {}) if t["function"]["name"] == "genera_immagine")["function"]["description"]
chk("con ChatGPT il cervello sa che le scritte escono giuste", "volantini" in descr())
chiavi(openai=False); chk("senza ChatGPT non lo promette", "volantini" not in descr())
chk("le prime 90 lettere bastano a scegliere", all("«normale» quasi sempre" in d[:90] and "«massima» solo per" in d[:90] for d in foto_top._CAMPO.values()))
chiavi(openai=False); pulisci(); chiedi("mara", prompt="a flyer", qualita="massima")
chk("solo FLUX: fa anche il massimo", [x for x, _ in VISTE] == ["flux"])
chk("solo FLUX: le foto dell'utente restano al modello gratuito", foto_top.fila(modifica=True) == [] and foto_top.fila(riservata=True) == [])
chiavi(flux=False); pulisci(); prima = prezzi("mara"); chiedi("mara")
chk("solo ChatGPT: le foto di tutti i giorni con la 2.5 «medium», 15 crediti", VISTE[0][1]["model"] == "gpt-image-2.5-sunburst" and VISTE[0][1]["quality"] == "medium" and prima - prezzi("mara") == 15, (VISTE, prima - prezzi("mara")))

# ---------------------------------------------------------------- quando uno non risponde
chiavi(); pulisci(flux="500"); r, m = chiedi("mara")
chk("FLUX non risponde: la fa ChatGPT allo stesso prezzo", m and [x for x, _ in VISTE] == ["flux", "openai generations"] and VISTE[1][1]["quality"] == "medium", VISTE)
pulisci(flux="402", openai="verifica"); prima = prezzi("mara"); r, m = chiedi("mara")
chk("nessuno dei due: foto gratuita, e non si paga", m and GRATIS and prezzi("mara") == prima, r)
chk("la Gestione dice perche'", "credito di FLUX" in foto_top.problema(foto_top.FLUX) and "verifica" in foto_top.problema(foto_top.GPT))
voci = {v["nome"]: v for v in gestione.servizi()}
chk("e li segna spenti", any("FLUX" in n and not v["acceso"] and "finito" in v["serve"] for n, v in voci.items()), list(voci))
VISTE.clear(); chiedi("mara")
chk("per dieci minuti non si richiede a vuoto", not VISTE)
pulisci(openai="quota"); r, m = chiedi("mara", prompt="a logo", qualita="massima")
chk("credito di ChatGPT finito: il massimo lo fa FLUX", m and [x for x, _ in VISTE] == ["openai generations", "flux"], VISTE)
pulisci(openai="piano"); r, m = chiedi("mara", prompt="a logo", qualita="massima")
chk("troppe foto nello stesso minuto: aspetta un attimo e la fa", m and [x for x, _ in VISTE] == ["openai generations"] * 2, VISTE)
pulisci(flux="altrove"); r, m = chiedi("mara")
chk("un indirizzo che non e' di FLUX non si apre", m and [x for x, _ in VISTE] == ["flux", "openai generations"], VISTE)

# ---------------------------------------------------------------- il servizio dice di no
for come, arg in (({"flux": "rifiuta"}, {}), ({"openai": "rifiuta"}, {"qualita": "massima"})):
    pulisci(**come); prima, usate = prezzi("mara"), piani.uso_media("mara")["foto_usate"]
    r, m = chiedi("mara", prompt="x", **arg)
    chk(f"rifiutata ({come}): niente foto, nessun altro ci prova, non conta e non si paga", not m and len(VISTE) == 1 and not GRATIS and "sicurezza" in r
        and prezzi("mara") == prima and piani.uso_media("mara")["foto_usate"] == usate, (r, VISTE, GRATIS))

# ---------------------------------------------------------------- modificare la foto dell'utente: mai a FLUX
mia = media.salva_media("mara", "image/png", foto("PNG", (1600, 900), (255, 0, 0)))
con_foto = {"messages": [{"role": "user", "content": f"«gatto.png» ({mia}) ecco"}]}
pulisci(); prima = prezzi("mara")
r, m = chiedi("mara", "modifica_immagine", "togli il sole", con_foto, istruzioni="togli il sole")
chk("modifica: ChatGPT, con la foto dentro", m and r.startswith("Foto modificata") and [x for x, _ in VISTE] == ["openai edits"] and VISTE[0][1]["images"][0]["image_url"].startswith("data:image/png;base64,"), (r, [x for x, _ in VISTE]))
w, h = map(int, VISTE[0][1]["size"].split("x"))
chk("con le proporzioni della foto e le misure che vuole", abs(w / h - 16 / 9) < 0.05 and not w % 16 and not h % 16 and w * h >= 655_360, (w, h))
chk("si paga anche la foto mandata: 27 crediti", prima - prezzi("mara") == 27, prima - prezzi("mara"))
pulisci(openai="quota"); modifica_foto.modifica, vera = (lambda d, i: GRATIS.append(i) or ("image/png", foto("PNG"))), modifica_foto.modifica
prima = prezzi("mara"); r, m = chiedi("mara", "modifica_immagine", "togli il sole", con_foto, istruzioni="togli il sole")
chk("ChatGPT non va: la modifica gratuita, mai FLUX", m and GRATIS == ["togli il sole"] and prezzi("mara") == prima and not any(x == "flux" for x, _ in VISTE), (r, VISTE))
pulisci(openai="rifiuta"); r, m = chiedi("mara", "modifica_immagine", "x", con_foto, istruzioni="x")
chk("modifica rifiutata: niente, nemmeno col gratuito", not m and not GRATIS and "sicurezza" in r, r)
for larga, alta in ((4000, 100), (100, 4000), (1024, 1024), (1000, 700), (3, 2)):
    w, h = map(int, foto_top._misura_modifica(larga, alta).split("x"))
    chk(f"misura per {larga}x{alta}", not w % 16 and not h % 16 and 655_360 <= w * h <= 1_048_576 and max(w, h) <= 3 * min(w, h), (w, h))

# ---------------------------------------------------------------- le chat riservate non arrivano a FLUX
RISERVATE = {"con allegati o posta": {"delicata": True}, "col PIN": {"conv_protetta": True}, "del Team": {"riservato": True},
             "con la posta letta adesso": {"messages": [{"role": "assistant", "content": "", "tool_calls": [{"function": {"name": "posta_cerca"}}]}]}}
for quale, altro in RISERVATE.items():
    pulisci(); r, m = chiedi("mara", altro=altro)
    chk(f"chat {quale}: ChatGPT, mai FLUX", m and [x for x, _ in VISTE] == ["openai generations"], VISTE)
segno = temporanee.ADESSO.set({"chat": "x", "utente": "mara"})
chk("chat temporanea: riservata anche lei", ai_router._foto_riservata({"messages": []}))
temporanee.ADESSO.reset(segno)
chk("una chat qualunque no", not ai_router._foto_riservata({"messages": [{"role": "user", "content": "ciao"}]}))

# ---------------------------------------------------------------- chi puo', e quando l'uso sta finendo
preferenze.aggiorna_interni("gina", lambda d: d.__setitem__("_prova", {"piano": "plus", "fino": "2020-01-01T00:00:00+00:00"}))
pulisci(); r, m = chiedi("gina", prompt="a logo", qualita="massima")
chk("Gratis: sempre il generatore gratuito, niente spesa", m and GRATIS and not VISTE and piani.piano_di("gina") == "gratis", VISTE)
pulisci(); r, m = chiedi("capo", prompt="a logo", qualita="massima")
chk("amministratori: il massimo, senza crediti", m and VISTE[0][0] == "openai generations")
tutti = crediti.CREDITI["max"]["settimana"]
def restano(n):
    preferenze.aggiorna_interni("mara", lambda d: d.__setitem__(crediti._CHIAVE, {**d[crediti._CHIAVE], "settimana_usati": tutti - n}))
    preferenze.aggiorna_interni("mara", lambda d: (d.get("_uso_media") or {}).pop("avviso_top", None))
restano(40); pulisci(); r, m = chiedi("mara", prompt="a logo", qualita="massima")
chk("uso che basta solo per una normale: la fa FLUX", m and [x for x, _ in VISTE] == ["flux"] and prezzi("mara") == 25, (VISTE, prezzi("mara")))
restano(5); pulisci(); r, m = chiedi("mara")
chk("uso finito: foto gratuita, e lo dice", m and GRATIS and not VISTE and "standard" in r, r)

url = "data:image/png;base64," + base64.b64encode(foto("PNG")).decode()
restano(5); pulisci(); fine = asyncio.run(ai_router.chat_completion([], "rendila in bianco e nero", image_data_url=url, username="mara"))
chk("foto allegata, uso finito: modifica gratuita, e lo dice", "![media](/media/" in fine["reply"] and GRATIS and not VISTE and "standard" in fine["reply"], fine["reply"])
restano(5000); pulisci(); fine = asyncio.run(ai_router.chat_completion([], "rendila in bianco e nero", image_data_url=url, username="mara"))
chk("foto allegata, con l'uso: ChatGPT, subito", "![media](/media/" in fine["reply"] and [x for x, _ in VISTE] == ["openai edits"] and "standard" not in fine["reply"], (fine["reply"], VISTE))

# ---------------------------------------------------------------- cosa dicono l'app e le pagine
c = TestClient(main.app)
pagine = lambda: {p: c.get(f"/{p}").text for p in ("privacy", "termini")}
chiavi(); con = pagine()
chk("privacy: dice di FLUX, di ChatGPT e dell'addestramento", "BFL GmbH" in con["privacy"] and "OpenAI" in con["privacy"] and "per addestrare i propri modelli" in con["privacy"])
chk("termini: quanto usano le foto, e chi le fa", "circa 15 crediti" in con["termini"] and "circa 55" in con["termini"] and "OpenAI, Black Forest Labs, Anthropic e Pollinations" in con["termini"])
testo = ai_router.novita_per("quante foto posso fare col piano plus? e quanti crediti usano?")
chk("Jack sa com'e'", "TOP" in testo and "Anche modificare una foto" in testo and "{{" not in testo)
chiavi(openai=False); solo = pagine()
chk("solo FLUX: di OpenAI non si parla", "BFL GmbH" in solo["privacy"] and "OpenAI" not in solo["privacy"] + solo["termini"])
chiavi(False, False); senza = pagine()
chk("senza chiavi: le pagine non nominano nessuno dei due", not any(x in senza["privacy"] + senza["termini"] for x in ("OpenAI", "Black Forest", "BFL GmbH", "<!--SE:", "{{")))

print("\nTUTTO OK" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
