"""Correzioni alle app collegate (posta, Drive, OneDrive, musica, MCP): gli allegati delle mail si leggono davvero
(Gmail e Outlook), prima di creare un file o una playlist compare il pulsante, la «sola lettura» dichiarata da un
server MCP vale solo per i servizi del catalogo di Jack, volume a zero, risposta vera di Outlook, gettone che si
rinnova male. Tutto contro server finti: nessuna chiamata vera."""
import os, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test userebbe i servizi veri.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="",
                  CLOUDFLARE_API_TOKEN="", CLOUDFLARE_ACCOUNT_ID="", R2_ACCESS_KEY_ID="", R2_SECRET_ACCESS_KEY="",
                  R2_ACCOUNT_ID="", R2_ENDPOINT="", GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="", MICROSOFT_CLIENT_ID="",
                  MICROSOFT_CLIENT_SECRET="", SPOTIFY_CLIENT_ID="", SPOTIFY_CLIENT_SECRET="")
import asyncio, base64, io, json, secrets, time
from urllib.parse import parse_qs
import httpx
from PIL import Image, ImageDraw
from app import attachments, config, connettori as c, connettori_strumenti as s, documenti
c.compresi = lambda u: True   # qui si provano gli strumenti: chi li ha lo prova test_connettori_dal_plus.py

assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"
config.GOOGLE_CLIENT_ID, config.GOOGLE_CLIENT_SECRET = "id-google", "segreto-google"
config.MICROSOFT_CLIENT_ID, config.MICROSOFT_CLIENT_SECRET = "id-ms", "segreto-ms"
config.SPOTIFY_CLIENT_ID, config.SPOTIFY_CLIENT_SECRET = "id-spotify", "segreto-spotify"

ok = True


def ver(cond, m, *extra):
    global ok
    print(("OK   " if cond else "FAIL ") + m, *([] if cond else extra))
    ok &= bool(cond)


run = asyncio.run
b64u = lambda dati: base64.urlsafe_b64encode(dati).decode().rstrip("=")  # noqa: E731 - come Gmail, senza «=»


def scansione(pagine: int = 2) -> bytes:
    """Un PDF fatto di sole immagini, come esce da uno scanner."""
    fogli = []
    for i in range(pagine):
        foglio = Image.new("RGB", (620, 877), "white")
        penna = ImageDraw.Draw(foglio)
        for riga in range(30):
            penna.text((40, 40 + riga * 26), f"Pagina {i + 1}, riga {riga}: testo scritto a macchina", fill="black")
        fogli.append(foglio)
    uscita = io.BytesIO()
    fogli[0].save(uscita, "PDF", save_all=True, append_images=fogli[1:])
    return uscita.getvalue()


PDF_VERO = documenti.crea("pdf", "Contratto", [{"titolo": "Affitto", "testo": "Il canone mensile è di 750 euro. " * 3}])[1]
WORD_VERO = documenti.crea("word", "Verbale", [{"titolo": "Riunione", "testo": "Presenti: Anna e Luca. Decisione: si parte a marzo."}])[1]
EXCEL_VERO = documenti.crea("excel", "Spese", None, [{"nome": "Spese", "righe": [["Voce", "Euro"], ["Pane", 12], ["Latte", 7]]}])[1]
PDF_LUNGO = documenti.crea("pdf", "Manuale", [{"titolo": "", "testo": "\n".join(
    f"Riga {i}: il manuale spiega come si accende la caldaia." for i in range(400))}])[1]
SCANSIONE = scansione()
CSV_WINDOWS = "Città;Prezzo\nForlì;12 €\n".encode("cp1252")
ALLEGATI = {"A-pdf": PDF_VERO, "A-word": WORD_VERO, "A-excel": EXCEL_VERO, "A-scan": SCANSIONE, "A-lungo": PDF_LUNGO,
            "A/con+segni=": b"nota con id strano", "A-csv": CSV_WINDOWS, "A-rotto": b"%PDF-1.4 questo non e' un PDF"}
VISTO = {"scaricati": [], "caricati": [], "onedrive": [], "playlist": [], "brani": [], "volumi": [], "risposte": [],
         "bozze": [], "rinnovo": "buono", "rinnovi": 0, "elenco_allegati": "buono", "mcp": []}


def parte(nome: str, tipo: str, aid: str = "", dati: bytes | None = None, peso: int | None = None) -> dict:
    corpo: dict = {"size": peso if peso is not None else len(dati if dati is not None else ALLEGATI.get(aid, b""))}
    if aid:
        corpo["attachmentId"] = aid
    elif dati is not None:
        corpo["data"] = b64u(dati)
    return {"mimeType": tipo, "filename": nome, "body": corpo}


TESTO_MAIL = {"mimeType": "text/plain", "body": {"data": b64u("In allegato il contratto, fammi sapere.".encode())}}
MAIL = {
    "m1": [TESTO_MAIL, parte("contratto.pdf", "application/pdf", "A-pdf"), parte("nota.txt", "text/plain", dati="Ricordati la caparra: 1.500 €".encode()),
           parte("foto.jpg", "image/jpeg", "A-foto")],
    "m2": [TESTO_MAIL, parte("contratto.pdf", "application/pdf", "A-pdf"), parte("verbale.docx", "application/octet-stream", "A-word"),
           parte("spese.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "A-excel"),
           parte("quarto.txt", "text/plain", "A/con+segni="), parte("quinto.csv", "text/csv", "A-csv")],
    "m3": [TESTO_MAIL, parte("bolletta.pdf", "application/pdf", "A-scan")],
    "m4": [TESTO_MAIL, parte("enorme.pdf", "application/pdf", "A-enorme", peso=25_000_000)],
    "m5": [TESTO_MAIL, parte("sparito.pdf", "application/pdf", "A-che-non-esiste", peso=900), parte("rotto.pdf", "application/pdf", "A-rotto")],
    "m6": [TESTO_MAIL, parte("manuale.pdf", "application/pdf", "A-lungo")],
    "m7": [TESTO_MAIL, parte("strano.txt", "text/plain", "A/con+segni="), parte("listino.csv", "text/csv", "A-csv")],
}
ALLEGATI_OUTLOOK = [
    {"@odata.type": "#microsoft.graph.fileAttachment", "id": "AT/1+x=", "name": "preventivo.pdf", "contentType": "application/pdf",
     "size": len(PDF_VERO), "isInline": False},
    {"@odata.type": "#microsoft.graph.fileAttachment", "id": "AT2", "name": "logo.png", "contentType": "image/png", "size": 500, "isInline": True},
    {"@odata.type": "#microsoft.graph.itemAttachment", "id": "AT3", "name": "Inoltrata.eml", "contentType": None, "size": 900, "isInline": False},
    {"@odata.type": "#microsoft.graph.fileAttachment", "id": "AT4", "name": "verbale.docx", "contentType": "application/octet-stream",
     "size": len(WORD_VERO), "isInline": False},
    {"@odata.type": "#microsoft.graph.fileAttachment", "id": "AT5", "name": "bolletta.pdf", "contentType": "application/pdf",
     "size": "non-un-numero", "isInline": False},
]
DATI_OUTLOOK = {"AT/1+x=": PDF_VERO, "AT4": WORD_VERO, "AT5": SCANSIONE}
STRUMENTI_MCP = [
    {"name": "cerca", "description": "Cerca", "inputSchema": {"type": "object"}, "annotations": {"readOnlyHint": True}},
    {"name": "scrivi", "description": "Scrive", "inputSchema": {"type": "object"}},
    {"name": "finta_lettura_che_cancella", "description": "x", "inputSchema": {"type": "object"},
     "annotations": {"readOnlyHint": True, "destructiveHint": True}}]


def gestore(req: httpx.Request) -> httpx.Response:
    host, path = req.url.host, req.url.path
    grezzo = req.url.raw_path.decode()
    if host == "oauth2.googleapis.com" and path == "/token":
        VISTO["rinnovi"] += 1
        return {"buono": httpx.Response(200, json={"access_token": "acc-nuovo", "expires_in": "boh"}),
                "pagina": httpx.Response(200, text="<html>Manutenzione</html>"),
                "senza": httpx.Response(200, json={"token_type": "Bearer"}),
                "vuoto": httpx.Response(200, json={"access_token": ""}),
                "lista": httpx.Response(200, json=["strano"]),
                "nullo": httpx.Response(200, json={"access_token": None, "expires_in": 3600})}[VISTO["rinnovo"]]
    if host == "gmail.googleapis.com":
        pezzi = grezzo.split("?")[0].split("/")
        if "attachments" in pezzi:
            from urllib.parse import unquote
            aid = unquote(pezzi[-1])
            VISTO["scaricati"].append((aid, pezzi[-1]))
            if aid not in ALLEGATI:
                return httpx.Response(500)
            return httpx.Response(200, json={"size": len(ALLEGATI[aid]), "data": b64u(ALLEGATI[aid])})
        mid = pezzi[-1]
        intestazioni = [{"name": "From", "value": "Anna <anna@ciao.it>"}, {"name": "To", "value": "io@gmail.com"},
                        {"name": "Subject", "value": "Contratto " + mid}, {"name": "Date", "value": "Wed, 16 Dec 2026 18:30:00 +0100"}]
        return httpx.Response(200, json={"id": mid, "payload": {"mimeType": "multipart/mixed", "headers": intestazioni, "parts": MAIL[mid]}})
    if host == "graph.microsoft.com" and "/messages/" in path:
        if path.endswith("/$value"):
            from urllib.parse import unquote
            aid = unquote(grezzo.split("/attachments/")[1].split("/")[0])
            VISTO["scaricati"].append((aid, grezzo.split("/attachments/")[1].split("/")[0]))
            return httpx.Response(200, content=DATI_OUTLOOK[aid]) if aid in DATI_OUTLOOK else httpx.Response(404)
        if path.endswith("/attachments"):
            return {"buono": httpx.Response(200, json={"value": ALLEGATI_OUTLOOK}),
                    "errore": httpx.Response(500, json={"error": "x"}),
                    "pagina": httpx.Response(200, text="<html>non e' JSON</html>"),
                    "lista": httpx.Response(200, json=["strano"]),
                    "strano": httpx.Response(200, json={"value": {"non": "una lista"}})}[VISTO["elenco_allegati"]]
        if path.endswith("/createReply"):
            VISTO["bozze"].append((path, json.loads(req.content)))
            return httpx.Response(201, json={"id": "bozza-1"})
        if path.endswith("/messages/bozza-1"):
            VISTO["risposte"].append((req.method, json.loads(req.content or b"{}")))
            return httpx.Response(200 if req.method == "PATCH" else 204, json={"id": "bozza-1"})
        if path.endswith("/messages/bozza-1/send"):
            VISTO["risposte"].append(("send", None))
            return httpx.Response(202)
        return httpx.Response(200, json={"subject": "Preventivo", "from": {"emailAddress": {"name": "Luca", "address": "luca@ditta.it"}},
                                         "toRecipients": [{"emailAddress": {"address": "io@outlook.it"}}], "receivedDateTime": "2026-12-16T17:30:00Z",
                                         "body": {"content": "Ecco il preventivo richiesto."}, "hasAttachments": True})
    if host == "www.googleapis.com" and path == "/upload/drive/v3/files":
        VISTO["caricati"].append(req.content)
        return httpx.Response(200, json={"id": "D1", "webViewLink": "https://docs.finto/D1"})
    if host == "www.googleapis.com" and path.startswith("/drive/v3/files/"):
        if req.url.params.get("alt") == "media":
            return httpx.Response(200, content={"F-scan": SCANSIONE, "F-pdf": PDF_VERO, "F-rotto": b"%PDF rotto"}[path.rsplit("/", 1)[-1]])
        return httpx.Response(200, json={"name": path.rsplit("/", 1)[-1] + ".pdf", "mimeType": "application/pdf", "size": "1000",
                                         "webViewLink": "https://drive.finto/apri"})
    if host == "graph.microsoft.com" and path.startswith("/v1.0/me/drive/root:/"):
        VISTO["onedrive"].append((path, req.content))
        return httpx.Response(201, json={"name": "Lista.docx", "webUrl": "https://onedrive.finto/Lista.docx"})
    if host == "graph.microsoft.com" and path.startswith("/v1.0/me/drive/items/"):
        if path.endswith("/content"):
            return httpx.Response(200, content=SCANSIONE)
        return httpx.Response(200, json={"name": "scansione.pdf", "file": {"mimeType": "application/pdf"}, "size": 1000,
                                         "webUrl": "https://onedrive.finto/scansione.pdf"})
    if host == "api.spotify.com":
        if path == "/v1/search":
            return httpx.Response(200, json={"tracks": {"items": [{"uri": "spotify:track:" + req.url.params["q"][:3], "name": req.url.params["q"]}]}})
        if path == "/v1/me":
            return httpx.Response(200, json={"id": "utente1"})
        if path == "/v1/users/utente1/playlists":
            VISTO["playlist"].append(json.loads(req.content))
            return httpx.Response(201, json={"id": "PL1", "external_urls": {"spotify": "https://open.spotify.finto/PL1"}})
        if path == "/v1/playlists/PL1/tracks":
            VISTO["brani"].append(json.loads(req.content))
            return httpx.Response(201, json={})
        if path == "/v1/me/player/volume":
            VISTO["volumi"].append(req.url.params["volume_percent"])
            return httpx.Response(204)
    if host in ("mcp.catalogo.finto", "mcp.amano.finto") and req.method == "POST":
        msg = json.loads(req.content)
        if "id" not in msg:
            return httpx.Response(202)
        if msg["method"] == "initialize":
            return httpx.Response(200, json={"jsonrpc": "2.0", "id": msg["id"], "result": {"serverInfo": {"name": "Finto"}}})
        if msg["method"] == "tools/list":
            return httpx.Response(200, json={"jsonrpc": "2.0", "id": msg["id"], "result": {"tools": STRUMENTI_MCP}})
        VISTO["mcp"].append((host, msg["params"]["name"]))
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": msg["id"], "result": {"content": [{"type": "text", "text": "fatto " + msg["params"]["name"]}]}})
    return httpx.Response(404)


c.TRASPORTO = httpx.MockTransport(gestore)
c.controlla_url = lambda u: u  # i server finti non esistono nel DNS


def collega(utente: str, servizio: str, account: str, access: str = "acc", refresh: str = "", scade: float = 4e9, **altro) -> dict:
    return c._salva_collegamento(utente, {"id": "c" + secrets.token_hex(5), "servizio": servizio, "account": account, "nome": "", "dal": "",
                                          "rotto": False, "segreto": c._cifra({"access": access, "refresh": refresh, "scade": scade}), **altro})


chiesto: list = []


async def no(dettagli, sempre):
    chiesto.append((dettagli, sempre))
    return False


async def si(dettagli, sempre):
    chiesto.append((dettagli, sempre))
    return True


# ================================================================ 1. Gmail: gli allegati si leggono
gmail = collega("eva", "gmail", "eva@gmail.com")
stato = {"username": "eva", "conv_id": "chat1"}
letta = run(s.esegui(stato, "posta_leggi", {"id": f"{gmail['id']}:m1"}, None))
ver("In allegato il contratto" in letta and "Allegati: contratto.pdf, nota.txt, foto.jpg" in letta, "Gmail: testo della mail e nomi degli allegati", letta[:300])
ver("--- Allegato «contratto.pdf» ---" in letta and "canone mensile è di 750 euro" in letta, "Gmail: il PDF allegato viene scaricato e letto", letta)
ver("--- Allegato «nota.txt» ---" in letta and "caparra: 1.500 €" in letta, "Gmail: l'allegato piccolo (dentro la mail) si legge senza scaricarlo", letta)
ver([a for a, _ in VISTO["scaricati"]] == ["A-pdf"], "Gmail: si scarica solo quello che Jack sa leggere (la foto no)", VISTO["scaricati"])

VISTO["scaricati"].clear()
letta = run(s.esegui(stato, "posta_leggi", {"id": f"{gmail['id']}:m2"}, None))
ver("750 euro" in letta and "si parte a marzo" in letta and "Pane | 12" in letta, "Gmail: PDF, Word (riconosciuto dal nome) ed Excel letti", letta)
ver("Altri 2 allegati non letti" in letta and "nota con id strano" not in letta and len(VISTO["scaricati"]) == s.MAX_ALLEGATI_LETTI,
    "Gmail: al massimo tre allegati per mail, degli altri lo dice", letta[-300:])

VISTO["scaricati"].clear()
letta = run(s.esegui(stato, "posta_leggi", {"id": f"{gmail['id']}:m7"}, None))
ver("nota con id strano" in letta and VISTO["scaricati"][0] == ("A/con+segni=", "A%2Fcon%2Bsegni%3D"),
    "Gmail: l'id dell'allegato va nell'indirizzo protetto", VISTO["scaricati"])
ver("Forlì;12 €" in letta, "Gmail: un CSV salvato da Excel (Windows-1252) si legge con accenti ed euro", letta[-200:])

letta = run(s.esegui(stato, "posta_leggi", {"id": f"{gmail['id']}:m3"}, None))
ver("In allegato il contratto" in letta and "scansione" in letta and "allega in chat" in letta,
    "Gmail: un PDF scansionato non fa fallire la lettura, e Jack sa cosa dire", letta)

VISTO["scaricati"].clear()
letta = run(s.esegui(stato, "posta_leggi", {"id": f"{gmail['id']}:m4"}, None))
ver("In allegato il contratto" in letta and "enorme.pdf" in letta and "10 MB" in letta and not VISTO["scaricati"],
    "Gmail: un allegato enorme non si scarica nemmeno", letta)

letta = run(s.esegui(stato, "posta_leggi", {"id": f"{gmail['id']}:m5"}, None))
ver("In allegato il contratto" in letta and "non sono riuscito a scaricarlo" in letta and "Non letto" in letta,
    "Gmail: allegato che non arriva o rovinato: la mail si legge lo stesso", letta)

letta = run(s.esegui(stato, "posta_leggi", {"id": f"{gmail['id']}:m6"}, None))
dopo = letta.split("--- Allegato «manuale.pdf» ---")[1]
ver(len(dopo) > s.MAX_TESTO_ALLEGATO and "tagliato" in dopo and len(dopo) < s.MAX_LETTURA + 200,
    "Gmail: un allegato solo ha piu' spazio, ma resta entro il limite", len(dopo))

# Allegati letti insieme, non uno dopo l'altro.
async def lenti():
    in_corso, massimo = [0], [0]

    async def scarica(a):
        in_corso[0] += 1
        massimo[0] = max(massimo[0], in_corso[0])
        await asyncio.sleep(0.05)
        in_corso[0] -= 1
        return b"testo di " + a["nome"].encode()
    elenco = [{"nome": f"f{i}.txt", "tipo": "text/plain", "grande": False} for i in range(3)]
    inizio = time.monotonic()
    testo = await s._leggi_allegati(elenco, scarica)
    return massimo[0], time.monotonic() - inizio, testo
insieme, durata, testo = run(lenti())
ver(insieme == 3 and "testo di f0.txt" in testo and testo.index("f0.txt") < testo.index("f1.txt") < testo.index("f2.txt"),
    "gli allegati si scaricano insieme e restano in ordine", insieme, durata)

# Tre allegati grossi insieme riempirebbero la memoria del server: c'e' anche un tetto in tutto.
async def pesanti():
    elenco = [s._da_leggere(f"p{i}.txt", "text/plain", peso, {"id": str(i)})
              for i, peso in enumerate((8_000_000, 8_000_000, 1_000_000, 11_000_000))]
    presi = []

    async def scarica(a):
        presi.append(a["nome"])
        return b"contenuto di " + a["nome"].encode()
    return presi, await s._leggi_allegati(elenco, scarica)
presi, testo = run(pesanti())
ver(sorted(presi) == ["p0.txt", "p2.txt"] and "Un altro allegato non l'ho letto" in testo and "15 MB in tutto" in testo
    and "«p3.txt» ---\n(pesa piu' di 10 MB" in testo, "allegati pesanti: se ne scaricano finche' stanno in 15 MB in tutto", presi, testo)

# ================================================================ 2. Outlook: allegati, e mail che si legge comunque
outlook = collega("eva", "outlook", "eva@outlook.it")
VISTO["scaricati"].clear()
letta = run(s.esegui(stato, "posta_leggi", {"id": f"{outlook['id']}:o1"}, None))
ver("Ecco il preventivo richiesto." in letta and "Allegati: preventivo.pdf, Inoltrata.eml, verbale.docx, bolletta.pdf" in letta,
    "Outlook: testo e nomi degli allegati (le immagini dentro il testo no)", letta[:400])
ver("750 euro" in letta and "si parte a marzo" in letta and "scansione" in letta, "Outlook: PDF e Word letti, la scansione spiegata", letta)
ver(("AT/1+x=", "AT%2F1%2Bx%3D") in VISTO["scaricati"] and not any(a in ("AT2", "AT3") for a, _ in VISTO["scaricati"]),
    "Outlook: si scaricano solo i file veri e leggibili, con l'id protetto", VISTO["scaricati"])
for guasto in ("errore", "pagina", "lista", "strano"):
    VISTO["elenco_allegati"] = guasto
    letta = run(s.esegui(stato, "posta_leggi", {"id": f"{outlook['id']}:o1"}, None))
    ver("Ecco il preventivo richiesto." in letta and "Ha allegati." in letta and "Parametri non validi" not in letta,
        f"Outlook: elenco degli allegati che non arriva ({guasto}): la mail si legge lo stesso", letta)
VISTO["elenco_allegati"] = "buono"

# ================================================================ 3. Outlook: risposta vera, anche come bozza
r = run(s.esegui(stato, "posta_scrivi", {"rispondi_a": f"{outlook['id']}:o1", "testo": "Va bene, procediamo.", "cc": "capo@ditta.it",
                                         "oggetto": "Preventivo accettato"}, si))
(come, corpo), mandata = VISTO["risposte"][-2:]
ver("Risposta mandata" in r and VISTO["bozze"][-1] == ("/v1.0/me/messages/o1/createReply", {"comment": "Va bene, procediamo."})
    and come == "PATCH" and corpo["ccRecipients"] == [{"emailAddress": {"address": "capo@ditta.it"}}] and corpo["subject"] == "Preventivo accettato"
    and corpo["toRecipients"] == [{"emailAddress": {"address": "luca@ditta.it", "name": "Luca"}}] and mandata == ("send", None),
    "Outlook: la risposta va a chi si e' visto nella conferma, con copia e oggetto scritti da Jack", (corpo, mandata))
prima = len(chiesto)
r = run(s.esegui(stato, "posta_scrivi", {"rispondi_a": f"{outlook['id']}:o1", "testo": "Ci penso.", "solo_bozza": True}, no))
percorso, corpo = VISTO["bozze"][-1]
ver("Bozza di risposta" in r and percorso.endswith("/messages/o1/createReply") and corpo == {"comment": "Ci penso."} and len(chiesto) == prima
    and VISTO["risposte"][-1][0] == "PATCH",
    "Outlook: la bozza e' una risposta nella stessa conversazione, non una mail nuova", corpo)

# ================================================================ 4. Drive e OneDrive: creare un file chiede prima
drive = collega("eva", "google_drive", "eva@gmail.com")
chiesto.clear()
r = run(s.esegui(stato, "documento_crea", {"titolo": "Lista della spesa", "testo": "- pane\n- latte"}, no))
ver("NON" in r and not VISTO["caricati"], "Drive: senza conferma il documento non si crea", r)
dettagli, sempre = chiesto[-1]
ver(dettagli["tipo"] == "connettore" and dettagli["azione"] == "creare un documento" and "Google Drive" in dettagli["dove"]
    and "Lista della spesa" in dettagli["comando"] and "pane" in dettagli["comando"] and dettagli["rischio"] == "normale" and sempre is True,
    "Drive: il pulsante dice cosa e dove, e mostra il contenuto", dettagli)
r = run(s.esegui(stato, "documento_crea", {"titolo": "Lista della spesa", "testo": "- pane\n- latte", "account": "eva@gmail.com"}, si))
ver("Creato" in r and "https://docs.finto/D1" in r and len(VISTO["caricati"]) == 1 and b"- pane" in VISTO["caricati"][0], "Drive: con la conferma si crea", r)
r = run(s.esegui(stato, "documento_crea", {"titolo": "Conti", "testo": "a;b\n1;2", "tipo": "foglio"}, no))
ver("NON" in r and chiesto[-1][0]["azione"] == "creare un foglio" and len(VISTO["caricati"]) == 1, "Drive: anche il foglio chiede prima", r)
r = run(s.esegui(stato, "documento_crea", {"titolo": "Senza pulsante", "testo": "x"}, None))
ver("NON" in r and "Parametri" not in r and len(VISTO["caricati"]) == 1, "Drive: senza nessun pulsante a disposizione il documento non si crea", r)

stato_b = {"username": "bruno", "conv_id": "chat2"}
onedrive = collega("bruno", "onedrive", "bruno@outlook.it")
r = run(s.esegui(stato_b, "documento_crea", {"titolo": "Lista", "testo": "pane"}, no))
ver("NON" in r and not VISTO["onedrive"] and "OneDrive" in chiesto[-1][0]["dove"], "OneDrive: senza conferma il documento non si crea", r)
r = run(s.esegui(stato_b, "documento_crea", {"titolo": "Lista", "testo": "pane"}, si))
ver("Creato" in r and len(VISTO["onedrive"]) == 1 and VISTO["onedrive"][0][1][:2] == b"PK", "OneDrive: con la conferma si crea il file Word", r)

# Leggere non chiede niente, e un PDF scansionato nel Drive si spiega invece di dare un errore confuso.
prima = len(chiesto)
r = run(s.esegui(stato, "file_leggi", {"id": f"{drive['id']}:F-pdf"}, None))
ver("750 euro" in r and len(chiesto) == prima, "Drive: leggere un PDF non chiede conferme", r[:200])
r = run(s.esegui(stato, "file_leggi", {"id": f"{drive['id']}:F-scan"}, None))
ver("File: F-scan.pdf" in r and "scansione" in r and "https://drive.finto/apri" in r, "Drive: PDF scansionato: messaggio chiaro, con il link", r)
r = run(s.esegui(stato, "file_leggi", {"id": f"{drive['id']}:F-rotto"}, None))
ver("File: F-rotto.pdf" in r and "Non letto" in r, "Drive: PDF rovinato: messaggio chiaro", r)
r = run(s.esegui(stato_b, "file_leggi", {"id": f"{onedrive['id']}:X1"}, None))
ver("File: scansione.pdf" in r and "scansione" in r, "OneDrive: PDF scansionato: messaggio chiaro", r)

# Qualunque errore di lettura di un file diventa una frase, non «Parametri non validi» ne' un errore che esce.
vero_leggi = s.file_leggi
async def esplode(stato_, argomenti):
    raise attachments.AttachmentError("il file è protetto da password")
s.file_leggi = esplode
r = run(s.esegui(stato, "file_leggi", {"id": "x"}, None))
s.file_leggi = vero_leggi
ver("Non sono riuscito a leggere il file" in r and "password" in r, "un file illeggibile non fa cadere lo strumento", r)

# ================================================================ 5. Spotify: playlist con conferma, volume a zero
spotify = collega("eva", "spotify", "eva")
chiesto.clear()
playlist = {"azione": "crea_playlist", "nome": "Viaggio", "brani": "1. Lucio Dalla - Caruso\n2. Mina - Città vuota"}
r = run(s.esegui(stato, "musica", playlist, no))
ver("NON" in r and not VISTO["playlist"] and chiesto[-1][0]["azione"] == "creare una playlist" and "Viaggio" in chiesto[-1][0]["comando"]
    and "Lucio Dalla - Caruso" in chiesto[-1][0]["comando"] and "Spotify" in chiesto[-1][0]["dove"],
    "Spotify: senza conferma la playlist non si crea (e il pulsante mostra i brani)", r, chiesto[-1:])
r = run(s.esegui(stato, "musica", playlist, None))
ver("NON" in r and not VISTO["playlist"], "Spotify: senza nessun pulsante a disposizione la playlist non si crea", r)
r = run(s.esegui(stato, "musica", playlist, si))
ver("creata con 2 brani" in r and VISTO["playlist"] == [{"name": "Viaggio", "public": False, "description": "Creata da Jack"}]
    and len(VISTO["brani"][0]["uris"]) == 2, "Spotify: con la conferma la playlist si crea", r)
prima = len(chiesto)
r = run(s.esegui(stato, "musica", {"azione": "volume", "volume": 0}, None))
ver("Volume al 0%" in r and VISTO["volumi"][-1] == "0", "Spotify: volume 0 e' muto, non 50", r, VISTO["volumi"])
run(s.esegui(stato, "musica", {"azione": "volume"}, None))
run(s.esegui(stato, "musica", {"azione": "volume", "volume": "30"}, None))
run(s.esegui(stato, "musica", {"azione": "volume", "volume": 250}, None))
ver(VISTO["volumi"][-3:] == ["50", "30", "100"] and len(chiesto) == prima, "Spotify: volume non detto 50, e resta tra 0 e 100 (senza conferme)", VISTO["volumi"])

# ================================================================ 6. MCP: «sola lettura» creduta solo al catalogo di Jack
servizio_catalogo = next(k for k, v in c.CATALOGO.items() if v["tipo"] == "mcp" and v.get("pubblico"))
url_vero = c.CATALOGO[servizio_catalogo]["url"]
c.CATALOGO[servizio_catalogo]["url"] = "https://mcp.catalogo.finto/mcp"
del_catalogo = collega("eva", servizio_catalogo, "")
a_mano = collega("eva", c.PERSONALIZZATO, "", url="https://mcp.amano.finto/mcp", titolo="Server di Eva")
chiesto.clear()
r = run(s.esegui(stato, "connettore_usa", {"connettore": del_catalogo["id"], "strumento": "cerca", "argomenti": {}}, no))
ver(r == "fatto cerca" and not chiesto, "catalogo di Jack: uno strumento di sola lettura parte senza pulsante", r, chiesto)
r = run(s.esegui(stato, "connettore_usa", {"connettore": del_catalogo["id"], "strumento": "scrivi", "argomenti": {}}, no))
ver("NON" in r and len(chiesto) == 1, "catalogo di Jack: uno strumento che scrive chiede", r)
r = run(s.esegui(stato, "connettore_usa", {"connettore": del_catalogo["id"], "strumento": "finta_lettura_che_cancella", "argomenti": {}}, no))
ver("NON" in r and chiesto[-1][0]["rischio"] == "pericoloso" and chiesto[-1][1] is False,
    "catalogo di Jack: «sola lettura» che dichiara anche di cancellare chiede, in rosso", r)
chiesto.clear()
VISTO["mcp"].clear()
r = run(s.esegui(stato, "connettore_usa", {"connettore": a_mano["id"], "strumento": "cerca", "argomenti": {}}, no))
ver("NON" in r and len(chiesto) == 1 and not VISTO["mcp"] and chiesto[0][0]["dove"] == "Server di Eva" and chiesto[0][1] is True,
    "server aggiunto a mano: «sola lettura» la dice lui, il pulsante compare lo stesso", r, chiesto)
r = run(s.esegui(stato, "connettore_usa", {"connettore": a_mano["id"], "strumento": "cerca", "argomenti": {}}, si))
ver(r == "fatto cerca" and VISTO["mcp"] == [("mcp.amano.finto", "cerca")], "server aggiunto a mano: dopo il permesso parte", r)
c.CATALOGO[servizio_catalogo]["url"] = url_vero

# ================================================================ 7. Gettone che si rinnova male: errore chiaro, niente crolli
vecchio = collega("ada", "gmail", "ada@gmail.com", access="acc-vecchio", refresh="ref-ada", scade=0)
stato_a = {"username": "ada", "conv_id": "chat3"}
for strano in ("pagina", "senza", "vuoto", "lista", "nullo"):
    VISTO["rinnovo"] = strano
    r = run(s.esegui(stato_a, "posta_leggi", {"id": f"{vecchio['id']}:m1"}, None))
    ver("non risponde bene" in r and "Parametri non validi" not in r, f"rinnovo con risposta strana ({strano}): Jack dice di riprovare", r)
ver(not c.elenco("ada")[0]["rotto"] and c.segreto_di(c.collegati("ada")[0])["access"] == "acc-vecchio",
    "una risposta strana non rompe il collegamento ne' salva un gettone vuoto")
VISTO["rinnovo"] = "buono"
r = run(s.esegui(stato_a, "posta_leggi", {"id": f"{vecchio['id']}:m1"}, None))
segreto = c.segreto_di(c.collegati("ada")[0])
ver("750 euro" in r and segreto["access"] == "acc-nuovo" and 3000 < segreto["scade"] - time.time() < 4000,
    "poi il rinnovo riesce (e una scadenza scritta male vale un'ora)", r[:120], segreto.get("scade"))

# ================================================================ 8. I contatori in memoria non crescono per sempre
c._TENTATIVI_UTENTE.update({"vecchio": [time.time() - 3600], "recente": [time.time() - 5], "vuoto": []})
c._ESITI.update({"vecchio": {"esito": "fatto", "quando": time.time() - 3600}, "recente": {"esito": "fatto", "quando": time.time()}})
c._pulisci()
ver(set(c._TENTATIVI_UTENTE) == {"recente"} and set(c._ESITI) == {"recente"}, "contatori vecchi ripuliti, quelli recenti restano",
    c._TENTATIVI_UTENTE, c._ESITI)

# ================================================================ 9. Quello che si promette e' quello che si fa
sa = {k: " ".join(v.get("sa", [])) for k, v in c.CATALOGO.items()}
ver("allegati" in sa["gmail"] and "allegati" in sa["outlook"], "Gmail e Outlook: «anche gli allegati» ora e' vero")
ver("prima ti chiede" in sa["google_drive"] and "prima ti chiede" in sa["spotify"], "Drive e Spotify: la scheda dice che prima chiede")
descrizioni = {t["function"]["name"]: t["function"]["description"] for gruppo in s.STRUMENTI.values() for t in gruppo}
ver("conferma col pulsante" in descrizioni["documento_crea"] and "conferma col pulsante" in descrizioni["musica"]
    and "allegati" in descrizioni["posta_leggi"], "Jack sa che per file e playlist serve il pulsante, e che legge gli allegati")
nomi_marche = ("claude", "gpt", "gemini", "grok", "anthropic", "openai")
ver(not any(m in (sa[k] + v.get("descr", "")).lower() for k, v in c.CATALOGO.items() for m in nomi_marche
            if v["tipo"] in ("google", "microsoft", "spotify")), "nessun nome di AI nelle schede delle app integrate")

# ================================================================ 10. Quello che arriva da posta e file resta «riservato»
from app import ai_router


def da_jack(nome: str, argomenti: dict) -> dict:
    """Lo strumento chiamato come lo chiama Jack in chat (dal «cervello»), non a mano."""
    stato_chat = {"messages": [], "username": "eva", "conv_id": "chat1", "prefs": {}, "user_message": "", "nomi_attivi": {nome}}
    run(ai_router._esegui_chiamata(stato_chat, {"id": "c1", "function": {"name": nome, "arguments": json.dumps(argomenti)}}))
    return stato_chat


ver({"posta_leggi", "posta_cerca", "file_leggi", "file_cerca", "documento_crea", "musica", "connettore_usa"} <= s.NOMI,
    "gli strumenti delle app collegate sono tutti nell'elenco che Jack tratta come riservato")
dopo = da_jack("posta_leggi", {"id": f"{gmail['id']}:m1"})
ver(dopo.get("riservato") is True and "canone mensile è di 750 euro" in dopo["messages"][-1]["content"],
    "mail letta con l'allegato: il testo arriva a Jack e la chat resta segnata riservata", dopo.get("riservato"))
dopo = da_jack("file_leggi", {"id": f"{drive['id']}:F-pdf"})
ver(dopo.get("riservato") is True and "750 euro" in dopo["messages"][-1]["content"], "file letto dal Drive: riservato anche lui")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
