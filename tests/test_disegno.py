"""Jack ricopia una foto in Paint, visto dalla chat (il piano lo prova test_pittore.py, la mano test_disegno_mano.py): la tela si trova guardando lo
schermo, la foto arriva intera al PC, la qualita' la decide l'utente (se non l'ha detta si parte con «identica» e gliela si
chiede), i colori arrivano misurati e a lavoro finito Jack propone di salvare. Niente mouse vero e niente AI vera."""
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

from app import ai_router, attese, collegamento_pc, disegni_chat, disegno, passo_dopo, verita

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


img = foto_finta()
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

# ---------------------------------------------------------------- il foglio di Paint puo' essere piu' grande della finestra
class FinestraFinta:
    """Un Paint a tutto schermo: il foglio sta al centro se ci sta, se no si scorre con la rotella; la maniglia in basso a destra lo
    ridimensiona. (Visto davvero il 23/12/2026 su 1920x1080 al 175%: maniglia nascosta, disegno piccolo su un foglio mezzo bianco.)
    Nel Paint classico il foglio sta nell'angolo in alto a sinistra e la maniglia e' di 5 pixel a qualunque ingrandimento."""

    def __init__(self, schermo, foglio, scala, classico=False):
        self.w, self.h, self.foglio, self.scala, self.classico = *schermo, list(foglio), scala, classico
        self.margine, self.m = (5, 3) if classico else (20, max(2, round(3.6 * scala)))
        self.fondo = self.h - round(48 * scala)      # la barra di Windows
        self.vista = (0 if classico else round(100 * scala), round(174 * scala), self.w - round(20 * scala), self.fondo - round(38 * scala))
        self.scorso, self.preso, self.rotelle = [0, 0], None, 0

    def sta(self):
        """Dove comincia il foglio e quanto se ne puo' scorrere, per larghezza e altezza."""
        dove, resta = [], []
        for n in (0, 1):
            spazio = self.vista[n + 2] - self.vista[n]
            troppo = self.foglio[n] + 2 * self.margine - spazio
            self.scorso[n] = max(0, min(self.scorso[n], troppo))
            dove.append(self.vista[n] + (self.margine - self.scorso[n] if troppo > 0 or self.classico else (spazio - self.foglio[n]) // 2))
            resta.append(max(0, troppo))
        return dove, resta

    def maniglia(self):
        (x, y), m = self.sta()[0], self.m
        return x + self.foglio[0] - 1 + m, y + self.foglio[1] - 1 + m, m

    def foto(self):
        im = Image.new("RGB", (self.w, self.h), (243, 243, 243))
        d, (x, y), (mx, my, m) = ImageDraw.Draw(im), self.sta()[0], self.maniglia()
        d.rectangle((x, y, x + self.foglio[0] - 1, y + self.foglio[1] - 1), fill="white")
        d.rectangle((mx - m + 1, my - m + 1, mx + m, my + m), fill="white", outline=(0, 0, 0))
        sopra = Image.new("RGB", im.size, (243, 243, 243))      # comandi, cursori e barra coprono quello che esce
        sopra.paste(im.crop(self.vista), self.vista[:2])
        return sopra

    def mouse_event(self, cosa, x, y, dati, _):
        if cosa == 0x0800:
            self.scorso[1] -= dati; self.rotelle += 1
        elif cosa == 0x1000:
            self.scorso[0] += dati; self.rotelle += 1
        else:
            qui = round(x * (self.w - 1) / 65535), round(y * (self.h - 1) / 65535)
            mx, my, m = self.maniglia()
            if cosa & 2 and abs(qui[0] - mx) <= m and abs(qui[1] - my) <= m and qui[1] < self.vista[3]:
                self.preso = (qui, tuple(self.foglio))
            if cosa & 4 and self.preso:
                (px, py), (fw, fh) = self.preso
                self.foglio, self.preso = [max(1, fw + qui[0] - px), max(1, fh + qui[1] - py)], None

    def GetSystemMetrics(self, n):
        return {76: 0, 77: 0, 78: self.w, 79: self.h}[n]

    def GetDpiForWindow(self, _):
        return 96 * self.scala

    def GetForegroundWindow(self):
        return 1

    def IsZoomed(self, _):
        return 0

    def SetCursorPos(self, *_):
        pass


def adatta(schermo, foglio, scala, classico=False, rapporto=1.6):
    f = FinestraFinta(schermo, foglio, scala, classico)
    veri = (disegno._schermo, disegno._centro_finestra, disegno._guardia, disegno._misura_scritta, disegno.time)
    disegno._SCHERMO_VERO[:] = []
    disegno._schermo, disegno._centro_finestra = lambda: (f.foto(), 0, 0), lambda u: (0, 0, f.w, f.fondo)
    disegno._guardia, disegno._misura_scritta = lambda *a, **k: None, lambda: tuple(f.foglio)
    disegno.time = type("T", (), {"sleep": staticmethod(lambda s: None), "time": staticmethod(veri[4].time)})
    try:
        disegno._adatta_tela(f, rapporto, 900_000)
    finally:
        disegno._schermo, disegno._centro_finestra, disegno._guardia, disegno._misura_scritta, disegno.time = veri
        disegno._SCHERMO_VERO[:] = []
    (x, y), resta = f.sta()
    return f, resta == [0, 0] and abs(f.foglio[0] / f.foglio[1] - rapporto) < 0.03, f.foglio[1] / (f.vista[3] - f.vista[1])


for nome, dati, minimo in (("portatile piccolo", ((1366, 768), (1152, 648), 1.0), 0.8), ("1920x1080 al 175%", ((1920, 1080), (1152, 648), 1.75), 0.75),
                           ("foglio enorme rimasto da prima", ((1366, 768), (2600, 1900), 1.0), 0.8), ("schermo normale", ((1920, 1080), (1152, 648), 1.0), 0.8),
                           ("Paint classico al 150%", ((1920, 1080), (1152, 648), 1.5, True), 0.85), ("Paint classico, portatile piccolo", ((1366, 768), (1152, 648), 1.0, True), 0.85)):
    f, intero, quanto = adatta(*dati)
    chk(f"{nome}: il foglio si vede tutto, ha la forma della foto e usa lo spazio che c'e'", intero and quanto > minimo and
        bool(f.rotelle) == (nome not in ("schermo normale", "Paint classico al 150%")), (f.foglio, f.vista, round(quanto, 2), f.rotelle))

# ---------------------------------------------------------------- gli strumenti di Jack
nomi = {t["function"]["name"] for t in ai_router.TOOLS_SCHERMO}
chk("strumenti pc_disegna_foto, pc_disegna_testo e pc_trascina", {"pc_disegna_foto", "pc_disegna_testo", "pc_trascina"} <= nomi)
chk("arrivano al PC come schermo_disegna e schermo_trascina",
    ai_router._AZIONI_SCHERMO["pc_disegna_foto"] == "schermo_disegna" and ai_router._AZIONI_SCHERMO["pc_trascina"] == "schermo_trascina")

foto_url = "data:image/png;base64," + base64.b64encode((lambda b: (img.save(b, "PNG"), b.getvalue())[1])(io.BytesIO())).decode()
chiamate, eventi = [], []


async def chiedi_finto(utente, pc, azione, args=None, attesa=60):
    chiamate.append((azione, dict(args or {}), attesa))
    if azione == "schermo_disegna":
        buf = io.BytesIO(); Image.new("RGB", (30, 20), "orange").save(buf, "JPEG")
        return {"ok": True, "testo": "Disegno finito in Paint.", "foto": base64.b64encode(buf.getvalue()).decode(),
                "disegno": {"id": f"d{len(chiamate)}", "qualita": args.get("dettaglio"), "secondi": 500, "colori": "arancione 60%"}}
    if azione == "schermo_salva_disegni":
        cart = "C:\\Users\\u\\Pictures\\Disegni di Jack"
        return {"ok": True, "testo": "Salvati.", "cartella": cart, "file": [f"{cart}\\{d['nome']}.png" for d in args["disegni"]]}
    return {"ok": True, "testo": "Fatto."}

vero_chiedi = collegamento_pc.chiedi
collegamento_pc.chiedi = chiedi_finto
vero_descrivi, vero_chiama = ai_router._descrivi_foto, ai_router._chiama_con_riserve
try:
    luogo = {"pc": "pc-finto", "pc_nome": "PC2", "cartella": str(RADICE)}
    pc = [{"id": "pc-finto", "nome": "PC2", "acceso": True, "versione": "13"}]

    def stato(chat, chiesto="disegnala in Paint", **altro):
        return {"luogo_pc": luogo, "username": "pittore", "conv_id": chat, "modo": "auto", "pc_utente": pc,
                "schermo_ok": {"pc-finto"}, "model": ai_router.MODELLO_GENERICO, "chiesto": chiesto, "media": [], "prefs": {},
                "pulsanti": True, **altro}
    vero_salva_media = ai_router.media.salva_media
    ai_router.media.salva_media = lambda u, t, d: "/media/disegno.jpg"
    ai_router._EVENTI.set(lambda tipo, dato="": eventi.append((tipo, dato)))

    esito = asyncio.run(ai_router._esegui_schermo(stato("chat-vuota"), "pc_disegna_foto", {}))
    chk("senza foto nella chat: lo dice e non tocca il PC", "nessuna foto" in esito and not chiamate, esito)
    ai_router._ricorda_foto("pittore", "chat-1", [foto_url])
    st = stato("chat-1")
    esito = asyncio.run(ai_router._esegui_schermo(st, "pc_disegna_foto", {"dettaglio": "basso", "titolo": "Tramonto sul mare"}))
    azione, args, attesa = chiamate[-1]
    chk("con la foto: al PC arriva schermo_disegna con la foto", azione == "schermo_disegna" and args.get("immagine"), (azione, list(args)))
    chk("il modello non puo' scegliere «basso» da solo: identica alla foto", args.get("dettaglio") == "alto", args.get("dettaglio"))
    chk("il PC ha tutto il tempo per disegnare, anche se la qualita' cambia", attesa > 3600, attesa)
    scelte = [json.loads(d) for t, d in eventi if t == "scelta"]
    chk("e intanto gliela chiede, coi pulsanti", len(scelte) == 1 and [o["v"] for o in scelte[0]["opzioni"]] == ["alto", "medio", "basso"]
        and scelte[0]["consigliata"] == "alto" and scelte[0]["titolo"].endswith("?"), scelte)
    chk("l'app propone di salvarlo, non il modello", "NON proporre tu" in esito and st["disegni_fatti"][0]["nome"] == "Tramonto sul mare", esito)
    for frase, quale in (("ricopiala al massimo dettaglio", "massimo"), ("fammela veloce", "basso"), ("identica alla foto", "alto")):
        eventi.clear()
        asyncio.run(ai_router._esegui_schermo(stato("chat-1", frase), "pc_disegna_foto", {}))
        chk(f"«{frase}»: {quale}, senza chiedere", chiamate[-1][1].get("dettaglio") == quale and not any(t == "scelta" for t, _ in eventi),
            chiamate[-1][1].get("dettaglio"))
    eventi.clear()
    vecchio = stato("chat-1")
    vecchio["pc_utente"] = [{**pc[0], "versione": "12"}]
    asyncio.run(ai_router._esegui_schermo(vecchio, "pc_disegna_foto", {}))
    chk("un PC con Jack vecchio: si disegna, senza una domanda che non potrebbe seguire", chiamate[-1][1].get("dettaglio") == "alto"
        and not any(t == "scelta" for t, _ in eventi))
    eventi.clear()
    asyncio.run(ai_router._esegui_schermo(stato("chat-1", vocale=True, pulsanti=False), "pc_disegna_foto", {}))
    chk("a voce niente pulsanti", not any(t == "scelta" for t, _ in eventi))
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
        chk("l'opera si vede in chat e resta per «rifalla»", st.get("media")[:1] == ["/media/opera.png"]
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
    async def descrivi_finta(urls, richiesta, colori_veri=""):
        visti["colori"] = colori_veri
        return "Un tramonto rosso con il sole giallo."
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
    chk("e la descrizione della foto nel messaggio", "tramonto rosso" in str(visti.get("ultimo")), visti.get("ultimo"))
    chk("coi colori misurati, che valgono piu' dell'occhio", "arancione" in visti.get("colori", "") and "COLORI misurati" in str(visti.get("ultimo"))
        and "arancione" in str(visti.get("ultimo")).split("COLORI misurati")[1], visti)
    chk("la foto resta per il messaggio dopo («disegnala»)", ai_router._foto_da_disegnare({"username": "pittore", "conv_id": "chat-2"}))

    # A lavoro finito Jack propone di salvare: dove, con che nome, e i pulsanti. La scrive il codice, uguale con ogni AI.
    def finito(chat, titoli, testo, **altro):
        st = stato(chat, **altro)
        ai_router._ricorda_foto("pittore", chat, [foto_url] * len(titoli))
        for t in titoli:
            asyncio.run(ai_router._esegui_schermo(st, "pc_disegna_foto", {"titolo": t}))
        return ai_router._chiudi(st, testo)["reply"]
    due = finito("chat-due", ["Vespa 50 Special bianca", "Generale Lee arancione"], "Ho ricopiato le due foto.\n\n```suggerimenti\n- Rifalle\n```")
    chk("propone di salvarli: cartella e nomi veri", "Immagini › Disegni di Jack" in due and "«Vespa 50 Special bianca» e «Generale Lee arancione»" in due
        and "chiudendo Paint si perdono" in due, due)
    chk("coi pulsanti, una serie sola e per ultima", due.count("```") == 2 and due.rstrip().endswith("```") and "Li salvo sul PC?\n- Sì, salvali così" in due
        and due.index("![media]") < due.index("```scelta"), due)
    chk("in un'altra lingua o a voce la frase non e' in italiano a sorpresa",
        "```scelta" not in finito("chat-en", ["Red car"], "Done.", prefs={"lingua_app": "en"})
        and "```scelta" not in finito("chat-voce", ["Vespa"], "Fatto.", vocale=True, pulsanti=False))

    # Le risposte ai pulsanti: le esegue il codice, subito.
    def rispondi(chat, testo, di_jack):
        prima = len(chiamate)
        r = asyncio.run(ai_router._sui_disegni(testo, [{"role": "assistant", "content": di_jack}], "pittore", chat, luogo, {}, "auto", None))
        return r, chiamate[prima:]
    r, fatte = rispondi("chat-due", "Sì, ma con altri nomi", due)
    chk("«altri nomi»: li chiede, senza toccare il PC", r and "Come li chiamo?" in r["reply"] and not fatte, r)
    r, fatte = rispondi("chat-due", "Vespa di casa, Generale Lee", r["reply"])
    chk("i nomi scritti: salvati cosi', in ordine", [d["nome"] for d in fatte[0][1]["disegni"]] == ["Vespa di casa", "Generale Lee"]
        and "«Vespa di casa.png»" in r["reply"] and "Immagini › Disegni di Jack" in r["reply"], (fatte, r))
    chk("e risulta nel registro delle azioni", "pc_salva_disegni" in r["azioni"], r["azioni"])
    r, fatte = rispondi("chat-due", "Sì, salvali così", due)
    chk("gia' salvati: non si rifa'", r is None and not fatte, r)
    uno = finito("chat-uno", ["Vespa"], "Ecco.")
    chk("un disegno solo: al singolare", "Lo salvo sul PC?" in uno and "Il disegno è ancora aperto" in uno, uno)
    r, fatte = rispondi("chat-uno", "No, lascialo in Paint", uno)
    chk("«no»: lo lascia e basta", r and "resta aperto in Paint" in r["reply"] and not fatte, r)
    r, fatte = rispondi("chat-uno", "salvalo", "Va bene.")
    chk("«salvalo» anche dopo", r and fatte and fatte[0][0] == "schermo_salva_disegni", r)
    chk("un'altra cosa la capisce l'AI", rispondi("chat-uno", "com'è il tempo domani?", uno)[0] is None)
    r = asyncio.run(ai_router._esegui_schermo(stato("chat-uno", "chiamalo Vespa blu"), "pc_salva_disegni", {"nomi": ["Vespa blu"]}))
    chk("dopo, cambiare nome: stesso strumento, col nome nuovo", chiamate[-1][1]["disegni"][0]["nome"] == "Vespa blu" and "Vespa blu.png" in r, r)
    # Un messaggio vero, dall'inizio: la risposta al pulsante non passa da nessuna AI
    finito("chat-vera", ["Vespa"], "Ecco.")
    visti.pop("ultimo", None)
    ai_router._chiama_con_riserve = modello_finto
    r = asyncio.run(ai_router.chat_completion([{"role": "user", "content": "disegnala"}, {"role": "assistant", "content": uno}],
                                              "Sì, salvalo così", username="pittore", conv_id_corrente="chat-vera", luogo_pc=luogo, modo_code="auto"))
    chk("«Sì, salvalo così»: salvato senza chiamare l'AI", "Salvato in **Immagini › Disegni di Jack**: «Vespa.png»" in r["reply"] and "ultimo" not in visti, r)

    # Dirlo fatto e' vero solo dopo: niente «disegni salvati» inventato, niente correzione di una cosa vera
    chk("«ho salvato i disegni» dopo averli salvati: vero", not verita._frase_fatta("Ho salvato i disegni nella cartella Immagini.",
        {"pc_salva_disegni"}, set(), verita.cose_chieste("salvali")))
    chk("e senza averlo fatto: no", bool(verita._frase_fatta("Ho salvato i disegni nella cartella Immagini.", set(), set(), verita.cose_chieste("salvali"))))
    chk("salvare un disegno non copre una mail", bool(verita._frase_fatta("Ho mandato la mail a Marco.", {"pc_salva_disegni"})))
finally:
    collegamento_pc.chiedi = vero_chiedi
    ai_router._descrivi_foto, ai_router._chiama_con_riserve = vero_descrivi, vero_chiama
    ai_router.media.salva_media = vero_salva_media
    ai_router._EVENTI.set(None)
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
chk("Photoshop non c'e': «vuoi che lo faccia con Paint?» non si rimanda indietro", not ai_router._mandato_a_parole(_pc(programma_che_manca="Photoshop", chieste_pc=frozenset({"apri"})), "Photoshop non c'è. Vuoi che apra la foto con Paint?"))
chk("«Vuoi che continui e invii...?» a chi l'ha gia' chiesto: fallo",
    bool(ai_router._mandato_a_parole(_pc(), "Vuoi che continui e invii un messaggio a Verdolini dal PC?")))

chk("«non hai inviato nulla, perche' dici bugie»: Jack deve credere all'utente",
    bool(ai_router._CONTESTA.search("jack, non hai inviato nulla a verdolini, perche dici bugie")))
chk("«mandagli ciao» non e' una protesta", not ai_router._CONTESTA.search("mandagli ciao"))
chk("finta azione scritta «[clicca elemento whatsapp]»: rimandato a farla",
    bool(ai_router._annuncia_e_si_ferma(_pc(), "Se la finestra\n* [clicca elemento whatsapp] aprira' la chat.")))
chk("«[1]» di una nota non e' una finta azione", not ai_router._CHIAMATA_SCRITTA.search("come dice [1] e [2]"))

# Paint su un PC in un'altra lingua: gli attrezzi si trovano senza guardare come si chiamano. I due alberi sono quelli veri, letti su Windows 10 e 11.
from types import SimpleNamespace as _N  # noqa: E402
from app import elementi  # noqa: E402


class Voce:
    def __init__(self, tipo, nome="", chi="", dove=(0, 0, 10, 10), figli=()):
        self.CurrentControlType, self.CurrentName, self.CurrentAutomationId, self.figli = tipo, nome, chi, list(figli)
        self.CurrentBoundingRectangle = _N(left=dove[0], top=dove[1], right=dove[2], bottom=dove[3])

    def tutti(self):
        for v in self.figli:
            yield v
            yield from v.tutti()

    def FindAll(self, dove, cosa):
        trovati = [v for v in (self.figli if dove == "figli" else self.tutti()) if cosa(v)]
        return _N(Length=len(trovati), GetElement=trovati.__getitem__)

    def FindFirst(self, dove, cosa):
        return next((v for v in self.tutti() if cosa(v)), None)


_U = _N(UIA_ButtonControlTypeId="Button", UIA_RadioButtonControlTypeId="RadioButton", UIA_GroupControlTypeId="Group", UIA_ToolBarControlTypeId="ToolBar",
        UIA_SliderControlTypeId="Slider", TreeScope_Descendants="tutti", TreeScope_Children="figli", UIA_AutomationIdPropertyId="CurrentAutomationId",
        UIA_ControlTypePropertyId="CurrentControlType")
tavolozza = [Voce("ListItem", "Schwarz")] * 30
paint_11 = Voce("Window", "Unbenannt – Paint", figli=[
    Voce("Group", "Auswahl", figli=[Voce("RadioButton", "Auswahl", figli=[Voce("Button", "", "PrimaryButton"), Voce("Button", "Weitere", "SecondaryButton")])]),
    Voce("Group", "Tools", figli=[Voce("Button", "Stift", "PencilTool", (246, 72, 278, 104)), *[Voce("Button", n) for n in ("Füllen", "Text")],
                                  Voce("Button", "Radierer", "EraserTool"), Voce("Button", "Pipette", "", (286, 112, 318, 144)), Voce("Button", "Lupe"), Voce("Text", "Tools", "Label")]),
    Voce("Group", "Farben", figli=[Voce("RadioButton", "Farbe 1: Schwarz", "", (738, 71, 774, 107)), Voce("RadioButton", "Farbe 2: Weiß", "", (738, 109, 774, 145)),
                                   Voce("List", figli=tavolozza), Voce("Button", "Farben bearbeiten", "", (1028, 88, 1068, 128)), Voce("Text", "Farben", "Label")]),
    Voce("Slider", "Größe", "", (24, 397, 72, 858)), Voce("Slider", "Deckkraft", "", (96, 394, 144, 855)), Voce("Slider", "Zoom", "ZoomSliderControl", (1664, 200, 1858, 230))])
paint_10 = Voce("Window", "無題 - ペイント", figli=[
    Voce("ToolBar", "クイック アクセス", figli=[Voce("Button", n) for n in ("上書き保存", "元に戻す", "やり直し")]),
    Voce("ToolBar", "イメージ", figli=[Voce("Group", "選択"), Voce("Button", "トリミング"), Voce("Button", "サイズ変更"), Voce("SplitButton", "回転")]),
    Voce("ToolBar", "ツール", figli=[Voce("Button", "鉛筆", "", (233, 59, 256, 81)), *[Voce("Button", n) for n in ("塗りつぶし", "テキスト", "消しゴム")], Voce("Button", "色の選択", "", (256, 88, 280, 110)),
                                  Voce("Button", "拡大鏡")]),
    Voce("ToolBar", "色", figli=[Voce("Button", "色 1", "", (669, 51, 711, 117)), Voce("Button", "色 2", "", (711, 51, 753, 117)), Voce("Group", figli=tavolozza),
                                Voce("Button", "色の編集", "", (973, 51, 1015, 117))]),
    Voce("Slider", "ズーム", "53254")])
vera_uia, vera_lettura, vero_clic = elementi._uia, disegno._elementi_paint, disegno._clicca
for quale, albero, giusti, cursore in (("il Paint di Windows 11 in tedesco", paint_11, ((262, 88), (756, 89), (1048, 108), (302, 128)), "Größe"),
                                       ("il Paint di Windows 10 in giapponese", paint_10, ((244, 70), (690, 84), (994, 84), (268, 99)), None)):
    elementi._uia = lambda: (_U, _N(ElementFromHandle=lambda _h: albero, CreateTrueCondition=lambda: lambda _v: True,
                                    CreatePropertyCondition=lambda quale_, vale: lambda v: getattr(v, quale_) == vale), None)
    disegno._elementi_paint = lambda: [{"n": v.CurrentName, "t": v.CurrentControlType, "x": 1, "y": 1} for v in albero.tutti()]
    premuti = []
    disegno._clicca = lambda _u, x, y, *_a: premuti.append((x, y))
    try:
        posti = disegno._prepara_paint(None)
        trovati = (premuti[0], *((posti[k]["x"], posti[k]["y"]) for k in ("colore1", "colori", "contagocce")))
    except disegno.ErroreDisegno as e:
        trovati = str(e)
    chk(f"{quale}: matita, «Colore 1», «Modifica colori» e contagocce al posto giusto", trovati == giusti, trovati)
    c = disegno._cursore_spessore([v for v in albero.tutti() if v.CurrentControlType == "Slider"])
    chk(f"{quale}: il cursore dello spessore, non quello dello zoom", (c.CurrentName if c else None) == cursore, c and c.CurrentName)
elementi._uia, disegno._elementi_paint, disegno._clicca = vera_uia, vera_lettura, vero_clic

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
