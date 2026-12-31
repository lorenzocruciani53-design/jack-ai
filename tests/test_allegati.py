"""Allegati per piano: limiti di ogni piano (peso, durata, file per messaggio e al giorno, spazio), archivio
Cloudflare R2 (qui finto, in memoria: niente servizi veri), file letti per intero e riletti dopo con
leggi_allegato, file cancellati con la chat e con l'account, e com'era prima quando l'archivio e' spento."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os, tempfile
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", STRIPE_SECRET_KEY="",
                  BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", R2_ACCESS_KEY_ID="", R2_SECRET_ACCESS_KEY="",
                  R2_ACCOUNT_ID="", R2_ENDPOINT="", PIANI_ASSEGNATI="pia.plus:plus,max.max:max",
                  SECRET_KEY="k", OPENROUTER_API_KEY="x", DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp())
import sys
sys.path.insert(0, str(RADICE))
import asyncio, json, subprocess, re, urllib.parse
from datetime import datetime, timedelta, timezone
import httpx
from fastapi.testclient import TestClient
from app import ai_router, allegati, archivio, attachments, config, main, media, piani, preferenze, storage, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra, flush=True); ok &= bool(c)

MB, GB = piani.MB, piani.GB

# ================================================================ 1. firma AWS (esempi ufficiali di S3)
CHIAVE, SEGRETO = "AKIAIOSFODNN7EXAMPLE", "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
QUANDO = datetime(2013, 5, 24, tzinfo=timezone.utc)
q, _ = archivio.firma("GET", "examplebucket.s3.amazonaws.com", "/test.txt", adesso=QUANDO, regione="us-east-1",
                      chiave_id=CHIAVE, segreto=SEGRETO, scadenza=86400)
chk("firma di un indirizzo (esempio AWS)", q["X-Amz-Signature"] == "aeeed9bbccd4d02ee5c0109b86d86835f995330da4c265957d157751f604d404", q)
_, h = archivio.firma("GET", "examplebucket.s3.amazonaws.com", "/test.txt", intestazioni={"Range": "bytes=0-9"},
                      hash_corpo="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", adesso=QUANDO,
                      regione="us-east-1", chiave_id=CHIAVE, segreto=SEGRETO)
chk("firma di una richiesta (esempio AWS)", h["authorization"].endswith("Signature=f0e8bdb87c964420e857bd35b5d6ed310bd44f0170aba48dd91039c6036bdb41"), h)

# ================================================================ 2. limiti dei piani
for nome in ("gia.gratis", "pia.plus", "max.max", "ugo.altro"):
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)
scaduta = {"piano": "plus", "iniziata": (datetime.now(timezone.utc) - timedelta(days=20)).isoformat(),
           "fino": (datetime.now(timezone.utc) - timedelta(days=13)).isoformat()}
for nome in ("gia.gratis", "ugo.altro"):  # prova di Plus gia' finita: piano Gratis
    preferenze.aggiorna_interni(nome, lambda d: d.__setitem__("_prova", dict(scaduta)))
chk("piani di prova", [piani.piano_di(u) for u in ("gia.gratis", "pia.plus", "max.max")] == ["gratis", "plus", "max"])

chk("pesi scritti bene", [piani.peso_leggibile(x) for x in (2048 * MB, 1.5 * GB, 500 * MB, 300 * 1024)] == ["2 GB", "1,5 GB", "500 MB", "300 KB"])
_, r = piani.regole_allegati("gia.gratis", archivio=False)
chk("senza archivio: tutto a 20 MB", (r["video_mb"], r["file_mb"], r["foto_mb"]) == (20, 20, 20), r)
_, r = piani.regole_allegati("gia.gratis", archivio=True)
chk("con l'archivio: Gratis video 500 MB e 5 minuti, file 100 MB", (r["video_mb"], r["video_minuti"], r["file_mb"]) == (500, 5, 100), r)
_, r = piani.regole_allegati("max.max", archivio=True)
chk("Max: 1000 file al giorno, 100 GB", (r["al_giorno"], r["spazio_gb"]) == (1000, 100), r)

def limite(user, elenco, archivio_on=True, spazio=None):
    try:
        piani.controlla_allegati(user, elenco, archivio_on, spazio)
    except piani.Limite as exc:
        return str(exc)
    return ""

m = limite("gia.gratis", [{"nome": "gita.mp4", "tipo": "video/mp4", "peso": 600 * MB}])
chk("video troppo pesante per Gratis, e cosa da Plus", "500 MB" in m and "Con Plus arrivano a 2 GB" in m, m)
m = limite("gia.gratis", [{"nome": "gita.mp4", "tipo": "video/mp4", "peso": 50 * MB, "durata": 600}])
chk("video troppo lungo per Gratis", "5 minuti" in m and "1 ora" in m, m)
m = limite("pia.plus", [{"nome": "film.mp4", "tipo": "video/mp4", "peso": 50 * MB, "durata": 7200}])
chk("Plus: video oltre l'ora", "fino a 1 ora" in m, m)
chk("Plus: video da 1,9 GB e 59 minuti va bene", not limite("pia.plus", [{"nome": "f.mov", "tipo": "video/quicktime", "peso": 1900 * MB, "durata": 3540}]))
m = limite("gia.gratis", [{"nome": f"f{i}.pdf", "tipo": "application/pdf", "peso": 1000} for i in range(11)])
chk("Gratis: 11 file in un messaggio sono troppi", "fino a 5 file" in m and "Con Plus ne hai 20" in m, m)
m = limite("gia.gratis", [{"nome": "a.pdf", "tipo": "application/pdf", "peso": 30 * MB}], archivio_on=False)
chk("senza archivio il messaggio dice 20 MB (e niente promesse di Plus)", "20 MB" in m and "Plus" not in m, m)
m = limite("gia.gratis", [{"nome": "a.pdf", "tipo": "application/pdf", "peso": 5 * MB}], spazio=GB - MB)
chk("spazio pieno", "spazio per i tuoi file è pieno" in m and "Con Plus hai 25 GB" in m, m)
chk("il genere viene anche dal nome", piani.genere_allegato("", "nota.m4a") == "audio" and piani.genere_allegato("application/octet-stream", "x.mkv") == "video")

uno = [{"nome": "a.txt", "tipo": "text/plain", "peso": 10}]
for _ in range(20):
    piani.prenota_allegati("gia.gratis", uno, True)
try:
    piani.prenota_allegati("gia.gratis", uno, True); m = ""
except piani.Limite as exc:
    m = str(exc)
chk("Gratis: il 21° file di oggi no", "20 file di oggi" in m and "mezzanotte" in m, m)
piani.restituisci_allegati("gia.gratis", 3)
chk("file mai arrivati: si restituiscono", piani.uso_allegati("gia.gratis", True)["usati_oggi"] == 17)
preferenze.aggiorna_interni("gia.gratis", lambda d: d.__setitem__("_uso_media", {}))

# ================================================================ 3. archivio finto (al posto di Cloudflare R2)
class FintoR2:
    def __init__(self):
        self.file: dict[str, tuple[bytes, str]] = {}
        self.bucket = False
        self.impostazioni: dict[str, str] = {}
        self.firmate = 0

    def __call__(self, req: httpx.Request) -> httpx.Response:
        parti = req.url.path.lstrip("/").split("/", 1)
        chiave = urllib.parse.unquote(parti[1]) if len(parti) > 1 else ""
        q = dict(urllib.parse.parse_qsl(req.url.query.decode(), keep_blank_values=True))
        if req.headers.get("authorization", "").startswith("AWS4-HMAC-SHA256 ") or "X-Amz-Signature" in q:
            self.firmate += 1
        else:
            return httpx.Response(403)
        if not chiave:
            if req.method == "HEAD":
                return httpx.Response(200 if self.bucket else 404)
            if req.method == "PUT" and not q:
                self.bucket = True
                return httpx.Response(200)
            if req.method == "PUT":
                self.impostazioni[next(iter(q))] = req.content.decode()
                return httpx.Response(200)
            if req.method == "GET" and q.get("list-type") == "2":
                voci = "".join(f"<Contents><Key>{k}</Key><Size>{len(v[0])}</Size></Contents>"
                               for k, v in sorted(self.file.items()) if k.startswith(q.get("prefix", "")))
                return httpx.Response(200, content=f'<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">{voci}<IsTruncated>false</IsTruncated></ListBucketResult>'.encode())
            if req.method == "POST" and "delete" in q:
                for k in re.findall(r"<Key>(.*?)</Key>", req.content.decode()):
                    self.file.pop(k, None)
                return httpx.Response(200, content=b"<DeleteResult/>")
            return httpx.Response(400)
        if req.method == "PUT":
            self.file[chiave] = (req.content, req.headers.get("content-type", ""))
            return httpx.Response(200)
        if chiave not in self.file:
            return httpx.Response(404)
        dati = self.file[chiave][0]
        if req.method == "HEAD":
            return httpx.Response(200, headers={"content-length": str(len(dati))})
        intervallo = re.match(r"bytes=(\d+)-(\d+)", req.headers.get("range", ""))
        if intervallo:
            return httpx.Response(206, content=dati[int(intervallo[1]):int(intervallo[2]) + 1])
        return httpx.Response(200, content=dati)

r2 = FintoR2()
archivio._trasporto = httpx.MockTransport(r2)
def accendi(acceso: bool):
    config.R2_ACCESS_KEY_ID, config.R2_SECRET_ACCESS_KEY = ("id-prova", "segreto-prova") if acceso else ("", "")
    config.R2_ACCOUNT_ID = ""
    config.R2_ENDPOINT = "https://127.0.0.1:9" if acceso else ""  # ffmpeg non arriva da nessuna parte: si scarica
    archivio._pronto["fatto"] = False
    media._SPAZIO.clear()
browser = httpx.Client(transport=archivio._trasporto)  # il telefono che carica il file

# --- Jack, finto: ricorda cosa riceve e, se gli si dice, chiede di rileggere un allegato.
visto = {"chiamate": []}
async def finto_modello(messages, model, tools):
    visto["chiamate"].append({"messaggi": messages, "strumenti": [t["function"]["name"] for t in (tools or [])]})
    ultimo = messages[-1]
    if ultimo.get("role") == "tool":
        visto["strumento"] = ultimo["content"]
        return {"choices": [{"message": {"role": "assistant", "content": "Ecco il resto."}}]}
    if visto.get("usa_strumento"):
        argomenti = visto.pop("usa_strumento")
        return {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
            {"id": "t1", "type": "function", "function": {"name": "leggi_allegato", "arguments": json.dumps(argomenti)}}]}}]}
    return {"choices": [{"message": {"role": "assistant", "content": "Letto."}}]}
ai_router._chiama_openrouter = finto_modello

def chiamata_chat() -> dict:
    """La risposta in chat (dopo, Jack sceglie anche il titolo della chat con un'altra chiamata)."""
    return visto["chiamate"][0] if visto["chiamate"] else {"messaggi": [{"content": ""}], "strumenti": []}

def testo_inviato(chiamata) -> str:
    contenuto = chiamata["messaggi"][-1]["content"]
    return contenuto if isinstance(contenuto, str) else " ".join(p.get("text", "") for p in contenuto if p.get("type") == "text")

def cliente(nome):
    c = TestClient(main.app); c.__enter__()
    chk(f"accesso di {nome}", c.post("/login", data={"username": nome, "password": "segreta123"}).status_code == 200)
    return c

accendi(True)
plus = cliente("pia.plus")
gratis = cliente("gia.gratis")

lim = plus.get("/api/allegati/limiti").json()
chk("limiti per la chat: archivio acceso, Plus a 2 GB", lim["archivio"] and lim["mio"]["video_mb"] == 2048 and lim["spazio_usato"] == 0, lim)

# --- Gratis: un video va nella cartella che si svuota da sola dopo un giorno
r = gratis.post("/api/allegati/prepara", json={"file": [{"nome": "gita.mp4", "tipo": "video/mp4", "peso": 300 * MB, "durata": 120}]})
d = r.json()
chk("prepara: indirizzo per caricare il video", r.status_code == 200 and d["file"][0]["url"].startswith("/media/rb"), d)
carica = d["file"][0]["carica"] if r.status_code == 200 else ""
qs = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(carica).query))
chk("indirizzo firmato, vale un'ora", qs.get("X-Amz-Expires") == "3600" and len(qs.get("X-Amz-Signature", "")) == 64, carica)
firmate = lambda url: urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["X-Amz-SignedHeaders"][0]
zero = gratis.post("/api/allegati/prepara", json={"file": [{"nome": "x.bin", "tipo": "", "peso": 0}, {"nome": "y.bin", "tipo": "", "peso": -5}]}).json()["file"]
chk("si carica solo un file del peso dichiarato, anche se dichiara zero", all(firmate(u) == "content-length;host" for u in [carica, *(f["carica"] for f in zero)]), zero)
gratis.post("/api/allegati/annulla", json={"file": [f["url"] for f in zero]})
chk("bucket creato con CORS e pulizia dei video Gratis dopo un giorno", r2.bucket and "<AllowedMethod>PUT</AllowedMethod>" in r2.impostazioni.get("cors", "")
    and "<Prefix>breve/</Prefix>" in r2.impostazioni.get("lifecycle", "") and "<Days>1</Days>" in r2.impostazioni.get("lifecycle", ""), r2.impostazioni)
r = gratis.post("/api/allegati/prepara", json={"file": [{"nome": "film.mp4", "tipo": "video/mp4", "peso": 600 * MB}]})
chk("prepara: video da 600 MB no per Gratis", r.status_code == 400 and r.json().get("limite_allegati") and "500 MB" in r.json()["error"], r.text)
r = gratis.post("/api/allegati/annulla", json={"file": [d["file"][0]["url"]]})
chk("annulla: il file di oggi torna", r.status_code == 200 and gratis.get("/api/allegati/limiti").json()["usati_oggi"] == 0)

# --- Un video vero (pochi secondi, fatto con ffmpeg): Jack ne guarda i fotogrammi
import imageio_ffmpeg
cartella = tempfile.mkdtemp()
percorso_video = os.path.join(cartella, "prova.mp4")
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
                "testsrc=duration=8:size=320x240:rate=10", "-pix_fmt", "yuv420p", percorso_video], check=True, timeout=60)
video = open(percorso_video, "rb").read()
d = gratis.post("/api/allegati/prepara", json={"file": [{"nome": "prova.mp4", "tipo": "video/mp4", "peso": len(video), "durata": 8}]}).json()
chk("il telefono carica il video", browser.put(d["file"][0]["carica"], content=video, headers={"content-type": "video/mp4"}).status_code == 200)
visto["chiamate"].clear()
r = gratis.post("/api/chat", data={"message": "cosa vedi?", "allegati": json.dumps([{"url": d["file"][0]["url"], "nome": "prova.mp4"}])})
contenuto = chiamata_chat()["messaggi"][-1]["content"]
immagini_viste = [p for p in (contenuto if isinstance(contenuto, list) else []) if p.get("type") == "image_url"]
chk("video dall'archivio: Jack ne vede i fotogrammi", r.status_code == 200 and len(immagini_viste) >= 2, r.text[:300])
conv_video = r.json().get("conversation_id")

# --- Plus: un documento lungo. Jack ne legge l'inizio, il resto quando serve.
righe = [f"Riga {i}: il bilancio del mese {i % 12 + 1} è in ordine." for i in range(6000)]
righe[4500] = "Riga 4500: PAROLA-SEGRETA nascosta in fondo al documento."
documento = "\n".join(righe).encode("utf-8")
d = plus.post("/api/allegati/prepara", json={"file": [{"nome": "bilancio.txt", "tipo": "text/plain", "peso": len(documento)}]}).json()
url_doc = d["file"][0]["url"]
browser.put(d["file"][0]["carica"], content=documento, headers={"content-type": "text/plain"})
visto["chiamate"].clear()
r = plus.post("/api/chat", data={"message": "riassumi", "allegati": json.dumps([{"url": url_doc, "nome": "bilancio.txt"}])})
chk("documento dall'archivio: risponde", r.status_code == 200 and r.json().get("reply") == "Letto.", r.text[:300])
inviato = testo_inviato(chiamata_chat())
chk("Jack legge i primi 100.000 caratteri (Plus) e sa come leggere il resto",
    "Riga 0:" in inviato and "Riga 2000:" in inviato and "PAROLA-SEGRETA" not in inviato and "parte=5" in inviato and "leggi_allegato" in inviato, inviato[-600:])
chk("ha lo strumento leggi_allegato", "leggi_allegato" in chiamata_chat()["strumenti"])
chiave_doc = media.chiave_di(url_doc)
chk("il testo letto si salva accanto al file", chiave_doc + ".txt" in r2.file and r2.file[chiave_doc + ".txt"][0].startswith(b"Riga 0:"))
conv_doc = r.json()["conversation_id"]
m = plus.get(f"/api/conversations/{conv_doc}/messages").json()["messages"]
chk("nella chat resta il file, non il suo testo", url_doc in m[0]["content"] and "Riga 0" not in m[0]["content"])

# Messaggio dopo: Jack chiede la parte 5 col nome del file, e la riceve.
visto["usa_strumento"] = {"file": "bilancio", "parte": 5}
r = plus.post("/api/chat", data={"message": "e il resto?", "conversation_id": conv_doc})
# Col modello da un milione di token (21/12) le parti arrivano diverse insieme: dalla 5 fino alla fine del file.
chk("messaggio dopo: Jack rilegge dalla parte 5", r.status_code == 200 and "Parti da 5 a 12 di 12" in visto.get("strumento", "") and "fine del file" in visto.get("strumento", ""), visto.get("strumento", "")[:200])
chk("una parte sola, se il modello ne regge poche (come prima)", allegati.leggi_parte("pia.plus", url_doc, 5).startswith("Parte 5 di 12 del file. Per continuare: parte=6."))
trovato = allegati.leggi_parte("pia.plus", url_doc, cerca="parola-segreta")
chk("cerca una parola nel file", "PAROLA-SEGRETA" in trovato and "parte" in trovato, trovato[:200])
chk("il file di un altro non si legge", "Non trovo" in allegati.leggi_parte("ugo.altro", url_doc, 1))

# Mostrare il file: si va all'archivio con un indirizzo che scade.
r = plus.get(url_doc, follow_redirects=False)
chk("/media/… manda all'archivio (indirizzo firmato)", r.status_code == 302 and "X-Amz-Signature=" in r.headers["location"] and "response-content-type=text%2Fplain" in r.headers["location"], r.headers.get("location"))
altro = cliente("ugo.altro")
chk("il file di un altro account non si apre", altro.get(url_doc, follow_redirects=False).status_code == 404)
strano, _ = media.nuovo_nel_archivio("pia.plus", "image/svg+xml")
indirizzo = media.indirizzo_lettura(strano)
chk("un file di tipo pericoloso dall'archivio si scarica soltanto", "response-content-disposition=attachment" in indirizzo
    and "response-content-type=application%2Foctet-stream" in indirizzo, indirizzo)
spazio = plus.get("/api/allegati/limiti").json()["spazio_usato"]
chk("spazio usato contato (file e testo)", spazio == len(documento) + len(r2.file[chiave_doc + ".txt"][0]), spazio)
media._SPAZIO.clear()
chk("e ricontato dall'archivio torna uguale", plus.get("/api/allegati/limiti").json()["spazio_usato"] == spazio)

# Un riferimento a un file di un altro non passa.
ugo = cliente("ugo.altro")
r = ugo.post("/api/chat", data={"message": "leggi", "allegati": json.dumps([{"url": url_doc, "nome": "bilancio.txt"}])})
chk("allegare il file di un altro: no", r.status_code == 400 and "Non trovo" in r.json().get("error", ""), r.text)

# --- Cancellare la chat cancella i suoi file (anche il testo).
r = plus.delete(f"/api/conversations/{conv_doc}")
chk("chat cancellata", r.status_code == 200, r.text)
chk("con la chat se ne vanno il file e il suo testo", chiave_doc not in r2.file and chiave_doc + ".txt" not in r2.file, list(r2.file))

# --- Account eliminato: via tutti i suoi file.
chk("Gratis ha ancora il suo video", any(k.startswith(f"breve/{media.codice_utente('gia.gratis')}/") for k in r2.file))
main._elimina_tutto_di("gia.gratis")
chk("account eliminato: nessun file rimasto", not any(media.codice_utente("gia.gratis") in k for k in r2.file), list(r2.file))

# ================================================================ 4. senza archivio: come prima, a 20 MB
accendi(False)
c = cliente("max.max")
chk("prepara senza archivio: si manda col messaggio", c.post("/api/allegati/prepara", json={"file": [{"nome": "a.txt", "peso": 10}]}).status_code == 409)
lim = c.get("/api/allegati/limiti").json()
chk("limiti senza archivio: 20 MB anche per Max", not lim["archivio"] and lim["mio"]["video_mb"] == 20 and lim["spazio_usato"] is None, lim)
visto["chiamate"].clear()
r = c.post("/api/chat", data={"message": "leggi"}, files=[("file", ("note.txt", documento, "text/plain"))])
chk("file col messaggio: letto", r.status_code == 200 and "Riga 0:" in testo_inviato(chiamata_chat()), r.text[:200])
conv = r.json()["conversation_id"]
url_db = media.indirizzi_in(c.get(f"/api/conversations/{conv}/messages").json()["messages"][0]["content"])[0]
chk("il testo si rilegge anche dal database", "Parte 2 di" in allegati.leggi_parte("max.max", url_db, 2))
chk("il file si vede", c.get(url_db).status_code == 200)
c.delete(f"/api/conversations/{conv}")
chk("chat cancellata: via anche il file nel database", c.get(url_db).status_code == 404 and media.leggi_testo(url_db) is None)
r = c.post("/api/chat", data={"message": "leggi"}, files=[("file", ("grande.pdf", b"%PDF" + b"0" * (21 * MB), "application/pdf"))])
chk("oltre 20 MB senza archivio: no", r.status_code == 400 and "20 MB" in r.json().get("error", ""), r.text[:200])
chk("e la chat non resta vuota", not c.get("/api/conversations").json()["conversations"])

# Sicurezza e iPhone: un SVG (con uno script dentro) si scarica soltanto; video e audio a pezzi.
svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
r = c.post("/api/chat", data={"message": "guarda [bozza] finale"}, files=[("file", ("logo [v2].svg", svg, "image/svg+xml")),
                                                                       ("file", ("musica.mp3", b"ID3" + bytes(range(256)) * 40, "audio/mpeg"))])
chk("SVG e audio allegati", r.status_code == 200, r.text[:300])
primo = c.get(f"/api/conversations/{r.json()['conversation_id']}/messages").json()["messages"][0]["content"]
chk("nome con parentesi quadre: il segnaposto resta valido", "![logo (v2).svg](/media/" in primo, primo)
url_svg, url_mp3 = media.indirizzi_in(primo)[:2]
r = c.get(url_svg)
chk("SVG: si scarica, non si apre dentro Jack", r.headers["content-type"] == "application/octet-stream" and r.headers.get("content-disposition") == "attachment"
    and r.headers.get("x-content-type-options") == "nosniff", dict(r.headers))
r = c.get(url_mp3, headers={"Range": "bytes=0-9"})
chk("audio a pezzi (Range): 206", r.status_code == 206 and r.content == (b"ID3" + bytes(range(7))) and r.headers["content-range"].endswith(f"/{3 + 256 * 40}")
    and r.headers.get("accept-ranges") == "bytes", (r.status_code, dict(r.headers)))
chk("Range oltre la fine: 416", c.get(url_mp3, headers={"Range": "bytes=999999-"}).status_code == 416)
chk("il file di un altro account non si apre (database)", cliente("pia.plus").get(url_mp3).status_code == 404)

# «Fanne un PDF» insieme a una foto: il giro intero, senza chiamare un'AI per rispondere (file_allegati.py, 31/12/2026).
from PIL import Image as _Im
import io as _io, re as _re
_b = _io.BytesIO(); _Im.new("RGB", (600, 900), (10, 90, 200)).save(_b, "JPEG")
visto["chiamate"].clear()
r = c.post("/api/chat", data={"message": "fanne un pdf"}, files=[("file", ("ricevuta.jpg", _b.getvalue(), "image/jpeg"))])
fatto = _re.search(r"\((/media/[^)\s]+\.pdf)", r.json().get("reply", ""))
chk("una foto con «fanne un pdf»: ecco il PDF", r.status_code == 200 and fatto and "Ecco fatto" in r.json()["reply"], r.text[:400])
giu = c.get(fatto[1] + "?come=ricevuta.pdf")
chk("si scarica, è un PDF e ha il suo nome", giu.content[:4] == b"%PDF" and "ricevuta.pdf" in giu.headers.get("content-disposition", ""), dict(giu.headers))
chk("nessuna AI ha guardato la foto", not any("image_url" in str(x["messaggi"]) for x in visto["chiamate"]), len(visto["chiamate"]))
r2 = c.post("/api/chat", data={"message": "adesso giralo a sinistra", "conversation_id": r.json()["conversation_id"]})
chk("e il messaggio dopo lavora quel PDF", "Girato di 270 gradi" in r2.json().get("reply", "") and _re.search(r"/media/[^)\s]+\.pdf", r2.json()["reply"]), r2.text[:400])

# Testi di Excel e Blocco note: accenti ed euro anche in Windows-1252 e UTF-16.
visto["chiamate"].clear()
r = c.post("/api/chat", data={"message": "leggi"}, files=[("file", ("spese.csv", "Caffè;1,20 €\nPerché;è vero".encode("cp1252"), "text/csv"))])
chk("CSV di Excel (Windows-1252): accenti ed euro giusti", "Caffè;1,20 €" in testo_inviato(chiamata_chat()), testo_inviato(chiamata_chat())[-200:])
chk("testo UTF-16 col BOM", attachments.decodifica_testo("Città €".encode("utf-16")) == "Città €")
chk("UTF-8 tagliato a metà di una lettera", attachments.decodifica_testo("abcè".encode("utf-8")[:-1]) == "abc")
chk("PDF e Word mandati senza tipo: si riconoscono dal nome", allegati.tipo_da("a.pdf", "application/octet-stream") == "application/pdf"
    and allegati.tipo_da("b.docx", "").endswith("wordprocessingml.document"))

# ================================================================ 5. PDF lunghi: si leggono fino al limite di pagine
def pdf(pagine: int) -> bytes:
    oggetti = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    figli = []
    for i in range(pagine):
        flusso = f"BT /F1 18 Tf 72 700 Td (Pagina numero {i + 1}) Tj ET".encode()
        oggetti.append(f"<< /Length {len(flusso)} >>\nstream\n{flusso.decode()}\nendstream")
        oggetti.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {len(oggetti)} 0 R >>")
        figli.append(f"{len(oggetti)} 0 R")
    oggetti[1] = f"<< /Type /Pages /Kids [{' '.join(figli)}] /Count {pagine} >>"
    uscita, posizioni = b"%PDF-1.4\n", []
    for n, o in enumerate(oggetti, 1):
        posizioni.append(len(uscita))
        uscita += f"{n} 0 obj\n{o}\nendobj\n".encode()
    xref = len(uscita)
    uscita += f"xref\n0 {len(oggetti) + 1}\n0000000000 65535 f \n".encode() + b"".join(f"{p:010d} 00000 n \n".encode() for p in posizioni)
    return uscita + f"trailer\n<< /Size {len(oggetti) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()

vecchio = attachments.PAGINE_MASSIME
attachments.PAGINE_MASSIME = 3
testo, nota = attachments.estrai_testo(pdf(5), "application/pdf")
attachments.PAGINE_MASSIME = vecchio
chk("PDF: si leggono le pagine fino al limite, e lo dice", "Pagina numero 3" in testo and "Pagina numero 4" not in testo and "3" in nota and "5" in nota, (testo[-200:], nota))
testo, nota = attachments.estrai_testo(pdf(40), "application/pdf")
chk("PDF di 40 pagine: tutte", "Pagina numero 40" in testo and "[Pagina 40]" in testo and not nota, nota)

print("\nTUTTO OK" if ok else "\nQUALCOSA NON VA")
sys.exit(0 if ok else 1)
