# Il traffico di Jack e' contato al mese ed e' di tutti: quello che esce (verso le persone, il database, le AI) e quello che si legge dal
# database. Una persona sola ne ha una parte al giorno, e chi gestisce Jack viene avvisato quando se ne usa tanto.
import os; os.environ.update(JACK_APERTO="1", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="", TRAFFICO_MESE_GB="")  # Niente servizi veri nelle prove
import asyncio, contextvars, pathlib, sys, tempfile, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ.update(SECRET_KEY="k", OPENROUTER_API_KEY="x", DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(), JACK_PERSONALE="", AMMINISTRATORI="capo@prova.it")
import httpx
from fastapi.testclient import TestClient
from app import argini, collegamento_pc, main, media, rotte_conversazioni, rotte_scarica, sentinella, users
from app.web_comune import STATIC

esce, legge, male = argini.IN_GIRO, argini.RILETTO, []
MB = 2**20


def chk(cosa, bene, visto=""):
    print(("OK  " if bene else "FAIL"), cosa, "" if bene else visto, flush=True)
    if not bene:
        male.append(cosa)


def azzera(a_testa=400 * MB, di_tutti=1000 * MB, poco=20 * MB):
    for c in (esce, legge):
        c.__init__(c.ogni, a_testa, di_tutti, c.perche, poco)


def da(rete):
    """Un browser che chiama da quella rete."""
    return TestClient(main.app, follow_redirects=False, base_url="https://testserver", headers={"x-forwarded-for": rete, "accept-encoding": "identity"})


def dentro(nome, rete):
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)
    c = da(rete)
    c.post("/login", data={"username": nome, "password": "segreta123"})
    return c


def senza_fine(c, dove, massimo=12):
    """Quante volte lo prende prima che Jack dica di no, e la risposta."""
    for i in range(massimo):
        r = c.get(dove)
        if r.status_code != 200:
            return i, r
    return massimo, r


chk("i numeri: a una persona 400 MB al giorno, a tutti un giga", 400 * MB < esce.a_testa < 420 * MB and esce.di_tutti == legge.di_tutti == 1024 * MB, (esce.a_testa, esce.di_tutti))
dora, elio, capo = dentro("dora", "8.8.8.8"), dentro("elio", "8.8.8.8"), dentro("capo", "9.9.9.9")

# ------------------------------------------------------------------ i file dell'app, che si scaricano anche senza un account
grosso = "/static/lingue/" + max((STATIC / "lingue").glob("*.js"), key=lambda f: f.stat().st_size).name
peso = (STATIC / "lingue" / grosso.rsplit("/", 1)[1]).stat().st_size
azzera(a_testa=2 * peso)
ladro = da("8.8.8.8")
quanti, r = senza_fine(ladro, grosso)
chk("chi scarica senza fine si ferma", quanti == 2 and r.status_code == 429 and r.json()["error"] == esce.perche, (quanti, r.status_code, r.text[:200]))
senza_fine(ladro, "/", 200)
esce.somma(peso, next(c for c in esce.di if c.startswith("rete:")))
chk("alla fine non apre piu' niente", ladro.get("/").status_code == 429 and ladro.get("/scarica").status_code == 429)
chk("chi chiama da un'altra rete non se ne accorge", da("7.7.7.7").get(grosso).status_code == 200)
chk("...e nemmeno chi e' entrato dalla stessa", dora.get(grosso).status_code == 200 and dora.get("/api/conversations").status_code == 200)
chk("il controllo di Render, Amazon e Stripe passano sempre", ladro.get("/salute").status_code == 200
    and 429 not in (ladro.post("/alexa", json={}).status_code, ladro.post("/api/pagamenti/webhook", content=b"{}").status_code))
quanti, r = senza_fine(dora, grosso)
chk("chi e' entrato conta per se'", 1 <= quanti <= 2 and r.status_code == 429 and dora.get("/media/x.png").status_code == 429, (quanti, r.status_code))
chk("...e gli altri no", elio.get(grosso).status_code == 200)
chk("chi gestisce Jack non si ferma", senza_fine(capo, grosso, 6)[0] == 6 and capo.get("/api/conversations").status_code == 200)
esce._quando = "2000-01-01"
chk("domani si riparte", ladro.get(grosso).status_code == 200 and dora.get(grosso).status_code == 200)

# ------------------------------------------------------------------ prima si fermano i file, poi il resto
for contatore in (esce, legge):
    azzera(a_testa=10 * MB)
    contatore.somma(11 * MB, "dora")
    conv = elio.post("/api/conversations").json()["id"]
    chk("finita la sua parte: i file e le chat intere no", dora.get("/media/x.png").status_code == 429 and dora.get(f"/api/conversations/{conv}/messages").status_code == 429
        and dora.get("/api/esporta").status_code == 429)
    chk("...le cose piccole ancora", dora.get("/api/conversations").status_code == 200 and dora.post("/api/conversations").status_code == 200)
    contatore.somma(2 * MB, "dora")
    r = dora.post("/api/chat", data={"message": "ciao"})
    chk("...poi basta, e il messaggio torna nella casella", r.status_code == 429 and r.json()["limite_allegati"] and "domani" in r.json()["error"], r.text[:200])
    azzera(di_tutti=100 * MB)
    contatore.somma(99 * MB, "altri")
    contatore.somma(21 * MB, "dora")
    chk("finita la parte di tutti, si ferma chi ne ha usata tanta", dora.get("/api/conversations").status_code == 429 and elio.get("/api/conversations").status_code == 200)


# ------------------------------------------------------------------ quello che Jack manda agli altri, e quello che legge dal database
class Altro(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        self.rfile.read(int(self.headers.get("content-length") or 0))
        self.send_response(200)
        self.send_header("Content-Length", str(300_000))
        self.end_headers()
        self.wfile.write(b"x" * 300_000)
    do_POST = do_GET

    def log_message(self, *a):
        pass


altro = ThreadingHTTPServer(("127.0.0.1", 0), Altro)
threading.Thread(target=altro.serve_forever, daemon=True).start()
qui = f"http://127.0.0.1:{altro.server_port}/"
argini.conta_il_traffico(qui)
argini.conta_il_traffico(qui)   # due volte non conta doppio


def come(chi, funzione):
    def fai():
        argini.CHI.set(chi)
        return funzione()
    return contextvars.copy_context().run(fai)


async def in_diretta():
    async with httpx.AsyncClient() as c:
        await c.post(qui, content=b"y" * 200_000)


azzera()
come("dora", lambda: httpx.post(qui, content=b"y" * 200_000))
chk("quello che parte conta per chi l'ha chiesto", 200_000 < esce.di["dora"] < 201_000 and set(esce.di) == {"dora"}, esce.di)
chk("...e quello che si legge dal database anche", 300_000 <= legge.di["dora"] < 301_000 and set(legge.di) == {"dora"}, legge.di)
come("elio", lambda: asyncio.run(in_diretta()))
chk("anche quello delle AI", 200_000 < esce.di["elio"] < 201_000 and not legge.di["elio"], esce.di)
come("elio", lambda: httpx.get(qui.replace("127.0.0.1", "localhost")))
chk("un altro sito non e' il database", not legge.di["elio"], legge.di)
azzera()
come("dora", lambda: rotte_conversazioni._in_parallelo(lambda: httpx.get(qui), lambda: httpx.get(qui)))
chk("anche le letture fatte insieme", 600_000 <= legge.di["dora"] < 602_000, legge.di)
httpx.get(qui)
chk("i lavori del server contano solo nel totale", legge.tutti() > 900_000 and not [c for c in legge.di if c not in ("dora", "")], legge.di)
azzera()
r = da("6.6.6.6").get(grosso)
chk("una risposta conta per quello che pesa", len(r.content) == peso and peso < esce.tutti() < peso + 2_000, (peso, esce.tutti()))

# ------------------------------------------------------------------ un video sull'iPhone: tanti pezzetti, una lettura sola
in_casa, lette = media._ottieni_backend(), []
vera = in_casa.apri
in_casa.apri = lambda *a: (lette.append(a[0]), vera(*a))[1]
video = os.urandom(700_000)
url = media.salva_media("dora", "video/mp4", video)
pezzi = [dora.get(url, headers={"Range": f"bytes={da_qui}-{da_qui + 99_999}"}).content for da_qui in range(0, 700_000, 100_000)]
chk("un video chiesto a pezzi si legge una volta sola", b"".join(pezzi) == video and len(lette) == 1, len(lette))
chk("ma un altro non lo vede", elio.get(url).status_code == 404)
media.elimina_media("dora", [url])
chk("cancellato, non si apre piu'", dora.get(url).status_code == 404 and "dora" not in media._ULTIMI)
for i in range(9):
    media.apri_media(media.salva_media(f"p{i}", "image/png", b"x" * 1000).rsplit("/", 1)[1], f"p{i}")
chk("se ne tengono pochi", len(media._ULTIMI) == media._ULTIMI_AL_MASSIMO, len(media._ULTIMI))

# ------------------------------------------------------------------ gli installatori: 30 MB l'uno
azzera()
rotte_scarica._APP_SCARICABILI = {**rotte_scarica._APP_SCARICABILI, "windows": qui + "Jack.exe"}
prende = lambda rete: da(rete).get("/scarica/windows/file").status_code
chk("i primi passano da qui, con la percentuale", [prende("5.5.5.5"), prende("5.5.5.5"), prende("5.5.5.5"), prende("4.4.4.4"), prende("3.3.3.3")] == [200, 200, 503, 200, 503], argini.INSTALLATORI.di)
pagina = da("3.3.3.3").get("/scarica").text
chk("gli altri li prende la pagina da dove sono", "location.href = href" in pagina and "if (!r.ok || !r.body) throw" in pagina and da("3.3.3.3").get("/scarica/windows").status_code == 302)

# ------------------------------------------------------------------ chi non e' entrato conta per la rete: di reti ce ne sono a miliardi
azzera()
esce.somma(50 * MB, "rete:tanto")
for i in range(45_000):
    esce.somma(100, f"rete:{i}")
chk("si tengono solo quelle che pesano", len(esce.di) <= argini.Crescita.NOMI and esce.di["rete:tanto"] == 50 * MB and esce.tutti() == 50 * MB + 4_500_000, (len(esce.di), esce.tutti()))

# ------------------------------------------------------------------ il Jack del PC e' di chi lo usa
azzera(a_testa=-1)
vero, stati = collegamento_pc.locale, []


async def risponde(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"x"})


async def segna(messaggio):
    stati.append(messaggio.get("status"))
for del_pc in (False, True):
    collegamento_pc.locale = lambda: del_pc
    asyncio.run(main._InFila(risponde)({"type": "http", "method": "GET", "path": "/media/x.png", "headers": [], "client": ("127.0.0.1", 5000)}, None, segna))
collegamento_pc.locale = vero
chk("il Jack del PC non ha un massimo", [s for s in stati if s] == [429, 200], stati)

# ------------------------------------------------------------------ chi gestisce Jack lo viene a sapere
azzera(di_tutti=1024 * MB)
sentinella.azzera()
controllo = lambda: next(c for c in sentinella.riepilogo()["controlli"] if c["tipo"] == "traffico")
sentinella._controlla_traffico()
chk("un giorno normale: verde", controllo()["livello"] == "verde" and not sentinella.valuta(), controllo())
legge.somma(342 * MB, "dora")
sentinella._controlla_traffico()
avvisi = sentinella.valuta()
chk("tanto traffico: un avviso, senza dire di chi", len(avvisi) == 1 and "341 MB" in avvisi[0]["testo"] and "5 GB al mese" in avvisi[0]["testo"] and "dora" not in str(avvisi), avvisi)
esce.somma(1030 * MB, "elio")
sentinella._controlla_traffico()
chk("e nella pagina dei controlli si vede", controllo()["livello"] == "informativo" and "1024 MB" in controllo()["testo"], controllo())

print("TUTTO OK" if not male else f"MALE: {male}")
sys.exit(bool(male))
