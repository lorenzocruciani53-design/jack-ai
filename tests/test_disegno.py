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
chk("dettaglio basso: meno colori e meno tratti", len(veloce["strati"]) <= disegno.DETTAGLI["basso"][0] and veloce["tratti"] < piano["tratti"],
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
chk("strumenti pc_disegna_foto, pc_disegna_testo e pc_trascina", {"pc_disegna_foto", "pc_disegna_testo", "pc_trascina"} <= nomi)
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

    # Disegno da un testo: si crea l'opera (conta come foto del piano), si mostra in chat e va al PC.
    from app import generatore, media, piani
    veri = (generatore.genera_opera, piani.prenota_foto, piani.restituisci_foto, media.salva_media)
    usati: dict = {}

    def genera_finta(prompt, formato="orizzontale"):
        usati["prompt"], usati["formato"] = prompt, formato
        if "ERRORE" in prompt:
            raise generatore.ImmagineError("servizio giu'")
        buf = io.BytesIO()
        Image.new("RGB", (576, 1024), (180, 40, 30)).save(buf, "PNG")
        return "image/png", buf.getvalue()
    restituite: list = []
    generatore.genera_opera = genera_finta
    piani.prenota_foto = lambda u, standard=False: {"modello": "", "nota": ""}
    piani.restituisci_foto = lambda u, s: restituite.append(s)
    media.salva_media = lambda u, t, d: "/media/opera.png"
    try:
        st = stato("chat-arte")
        prima = len(chiamate)
        asyncio.run(ai_router._esegui_schermo(st, "pc_disegna_testo", {
            "descrizione": "a red dragon over a castle at dusk", "stile": "olio", "formato": "verticale"}))
        azione, args, attesa = chiamate[-1]
        opera = Image.open(io.BytesIO(base64.b64decode(args.get("immagine") or "")))
        chk("da un testo: al PC arriva l'opera creata", len(chiamate) == prima + 1 and azione == "schermo_disegna"
            and abs(opera.width / opera.height - 576 / 1024) < 0.02 and attesa >= 900, (azione, opera.size, attesa))
        chk("l'opera ha la mano dell'artista e niente scritte", "oil painting" in usati["prompt"]
            and "red dragon" in usati["prompt"] and "no text" in usati["prompt"] and usati["formato"] == "verticale",
            usati)
        chk("l'opera si vede in chat e resta per «rifalla»", st.get("media") == ["/media/opera.png"]
            and ai_router._foto_da_disegnare(st) != "")
        prima = len(chiamate)
        esito = asyncio.run(ai_router._esegui_schermo(stato("chat-arte2"), "pc_disegna_testo", {"descrizione": "ERRORE"}))
        chk("se l'opera non si crea: lo dice, foto restituita, PC non toccato",
            "Non sono riuscito" in esito and restituite and len(chiamate) == prima, esito)
    finally:
        generatore.genera_opera, piani.prenota_foto, piani.restituisci_foto, media.salva_media = veri
    # Quale modello crea l'opera: prima il piu' economico buono, poi la riserva; mai il servizio col logo.
    import httpx as _httpx
    from app import config as _config
    vero_post, vere_chiavi = _httpx.post, (_config.CLOUDFLARE_ACCOUNT_ID, _config.CLOUDFLARE_API_TOKEN,
                                           _config.POLLINATIONS_API_KEY)
    provati: list = []

    class _Risposta:
        def __init__(self, codice, corpo):
            self.status_code, self._corpo = codice, corpo

        def json(self):
            return self._corpo

    def post_finto(url, **k):
        provati.append(url.rsplit("/", 1)[-1])
        if "klein" in url:
            return _Risposta(429, {"errors": [{"message": "neuroni finiti"}]})
        buf = io.BytesIO()
        Image.new("RGB", (1024, 1024), (10, 80, 160)).save(buf, "PNG")
        return _Risposta(200, {"result": {"image": base64.b64encode(buf.getvalue()).decode()}})
    _httpx.post = post_finto
    _config.CLOUDFLARE_ACCOUNT_ID, _config.CLOUDFLARE_API_TOKEN, _config.POLLINATIONS_API_KEY = "acc", "tok", ""
    try:
        tipo_o, dati_o = generatore.genera_opera("a lighthouse, oil painting", "orizzontale")
        opera_o = Image.open(io.BytesIO(dati_o))
        chk("opera: klein finito, si passa a schnell, ritagliata in orizzontale",
            provati == ["flux-2-klein-4b", "flux-1-schnell"] and abs(opera_o.width / opera_o.height - 1344 / 768) < 0.03,
            (provati, opera_o.size))
        _httpx.post = lambda url, **k: _Risposta(429, {})
        try:
            generatore.genera_opera("a lighthouse, oil painting")
            chk("quota finita e niente chiave: lo dice, niente logo", False)
        except generatore.ImmagineError as exc:
            chk("quota finita e niente chiave: lo dice, niente logo", "domani" in str(exc), exc)
    finally:
        _httpx.post = vero_post
        _config.CLOUDFLARE_ACCOUNT_ID, _config.CLOUDFLARE_API_TOKEN, _config.POLLINATIONS_API_KEY = vere_chiavi
    chk("stile fotografia: niente pennello", generatore.prompt_artistico("a cat", "fotografia") == "a cat")
    chk("stile sconosciuto: quadro d'artista", "fine art painting" in generatore.prompt_artistico("a cat", "boh"))
    try:
        generatore.prompt_artistico("  ", "olio")
        chk("descrizione vuota: errore", False)
    except generatore.ImmagineError:
        chk("descrizione vuota: errore", True)

    # In Jack Code una foto non spegne gli strumenti: il modello che lavora la riceve descritta e puo' disegnarla.
    async def descrivi_finta(urls, richiesta):
        return "Un tramonto arancione con il sole giallo."
    visti = {}

    async def modello_finto(messages, model, tools=None, **k):
        visti["tools"] = {t["function"]["name"] for t in tools or []}
        visti.setdefault("ultimo", messages[-1]["content"])  # la prima chiamata (poi «Fatto.» a vuoto viene rimandato)
        return {"choices": [{"message": {"content": "Fatto."}}]}
    ai_router._descrivi_foto = descrivi_finta
    ai_router._chiama_con_riserve = modello_finto
    ai_router._pc_dell_utente_vero = ai_router._pc_dell_utente
    ai_router._pc_dell_utente = lambda u: pc
    vero_prompt_pc = ai_router._prompt_pc

    async def prompt_pc_finto(u, l, chi=None):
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

# La foto del disegno finito va in chat: solo il quadro, preso dallo schermo (21/12: «mandamelo» da fuori casa).
schermo = Image.new("RGB", (800, 600), "white")
schermo.paste(Image.new("RGB", (100, 50), "red"), (210, 130))
ritaglio = Image.open(io.BytesIO(base64.b64decode(disegno._foto_disegno(schermo, 0, 0, 200, 120, [10, 10, 100, 50]))))
chk("foto del disegno: grande quanto il quadro", ritaglio.size == (100, 50), ritaglio.size)
r, g, b = ritaglio.getpixel((50, 25))
chk("foto del disegno: e' il quadro (rosso)", r > 200 and g < 60 and b < 60, (r, g, b))
chk("pc_foto_schermo c'e' e usa la foto dello schermo", ai_router._AZIONI_SCHERMO.get("pc_foto_schermo") == "schermo_guarda")
chk("«su Paint ricopia questa foto» = lavoro sul PC (modello forte)", ai_router._vuole_il_pc("su Paint ricopia questa foto"))

# «Fatto! Inviato con successo» senza aver mandato niente (21/12, WhatsApp a Verdolini): Jack viene rimandato a farlo.
_pc = lambda **k: {"pc_utente": [{"acceso": True}], **k}
chk("dice «inviato» senza invio: fermato", bool(ai_router._mandato_a_parole(_pc(), "Fatto! Inviato con successo.")))
chk("insiste «è stato inviato davvero»: fermato",
    bool(ai_router._mandato_a_parole(_pc(), "Non ti sto mentendo: il messaggio è stato inviato davvero.")))
chk("invio vero confermato: lascia dire", not ai_router._mandato_a_parole(_pc(mandato_davvero=True), "Inviato a Verdolini."))
chk("«Marco ti ha mandato una foto»: non e' Jack", not ai_router._mandato_a_parole(_pc(), "Marco ti ha mandato una foto."))
chk("«non e' stato inviato»: va bene", not ai_router._mandato_a_parole(_pc(), "Il messaggio non è stato inviato."))
chk("«Vuoi che continui e invii...?» a chi l'ha gia' chiesto: fallo",
    bool(ai_router._mandato_a_parole(_pc(), "Vuoi che continui e invii un messaggio a Verdolini dal PC?")))

chk("«non hai inviato nulla, perche' dici bugie»: Jack deve credere all'utente",
    bool(ai_router._CONTESTA.search("jack, non hai inviato nulla a verdolini, perche dici bugie")))
chk("«mandagli ciao» non e' una protesta", not ai_router._CONTESTA.search("mandagli ciao"))
chk("finta azione scritta «[clicca elemento whatsapp]»: rimandato a farla",
    bool(ai_router._annuncia_e_si_ferma(_pc(), "Se la finestra\n* [clicca elemento whatsapp] aprira' la chat.")))
chk("«[1]» di una nota non e' una finta azione", not ai_router._CHIAMATA_SCRITTA.search("come dice [1] e [2]"))

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
