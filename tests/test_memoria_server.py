"""Una persona sola non riempie la memoria di Jack e non lo tiene occupato per tutti: i turni (argini.Turni, main._InFila), le
risposte grandi, la compressione, i file del database che passano dal disco (media.apri), le chat senza fine, la cintura."""
import asyncio
import base64
import collections
import gc
import gzip
import json
import os
import pathlib
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
from esegui_tutti import CHIAVI_VUOTE  # noqa: E402

os.environ.update({k: "" for k in (*CHIAVI_VUOTE, "DATI_LOCALI", "RENDER_EXTERNAL_URL", "SITE_URL", "AMMINISTRATORI")})
os.environ["SECRET_KEY"] = "t"
from fastapi.testclient import TestClient  # noqa: E402
from app import allegati, argini, auth, main, media, piani, rotte_chat, storage, users  # noqa: E402

MB = 1024 * 1024
ok = True


def chk(nome, c, extra=""):
    global ok
    print("OK  " if c else "FAIL", nome, "" if c else repr(extra)[:400], flush=True)
    ok &= bool(c)


def corri(cosa):
    async def entro():
        async with asyncio.timeout(40):   # se qualcosa resta appeso si vede subito
            return await cosa
    return asyncio.run(entro())


def errore(f, *a):
    try:
        f(*a)
    except Exception as e:  # noqa: BLE001
        return e
    return None


# ------------------------------------------------------------------ i turni
async def turni():
    t = argini.Turni(2, in_fila=3)
    primo, secondo = await t.entra("dora"), await t.entra("dora")
    in_fila = [asyncio.create_task(t.entra("dora")) for _ in range(3)]
    await asyncio.sleep(0.02)
    chk("oltre i suoi turni una persona aspetta", not any(f.done() for f in in_fila))
    (await asyncio.wait_for(t.entra("elio"), 1))()
    chk("un'altra persona no", True)
    try:
        await t.entra("dora")
        chk("la fila ha una fine", False)
    except argini.TroppeInsieme:
        chk("la fila ha una fine", True)
    primo(), primo()   # due volte non regala un posto
    await asyncio.sleep(0.02)
    chk("chi lascia fa entrare il prossimo, uno solo", [f.done() for f in in_fila] == [True, False, False], in_fila)
    in_fila[1].cancel()   # se n'e' andato mentre aspettava
    secondo(), (await in_fila[0])(), (await asyncio.wait_for(in_fila[2], 1))()
    chk("alla fine non resta niente", not t._di, t._di)
corri(turni())

# ------------------------------------------------------------------ la porta d'ingresso (main._InFila)
for nome in ("dora", "elio"):
    users.registra(nome, f"{nome}@esempio.it", "password-123", confermata=True)


def richiesta(chi="dora", percorso="/api/prova", **testate):
    biscotto = [(b"cookie", f"{auth.COOKIE_NAME}={auth.create_session_token(chi, 'dispositivo-1')}".encode())] if chi else []
    return {"type": "http", "method": "GET", "path": percorso, "client": ("10.0.0.9", 1), "query_string": b"",
            "headers": biscotto + [(k.replace("_", "-").encode(), v.encode()) for k, v in testate.items()]}


def risponde(corpo, tipo=b"application/json", pezzi=1, aspetta=None):
    async def app(scope, receive, send):
        testate = [(b"content-type", tipo)] + ([(b"content-length", str(len(corpo)).encode())] if pezzi == 1 else [])
        await send({"type": "http.response.start", "status": 200, "headers": testate})
        if aspetta:
            await aspetta.wait()
        passo = -(-len(corpo) // pezzi)
        for da in range(0, len(corpo), passo):
            await send({"type": "http.response.body", "body": corpo[da:da + passo], "more_body": da + passo < len(corpo)})
    return app


async def chiama(porta, scope, prendi=None):
    """(stato, testate, corpo). prendi: quanto ci mette chi riceve a prendere ogni pezzo."""
    arrivati = []

    async def send(m):
        if prendi:
            await prendi()
        arrivati.append(m)

    async def receive():
        await asyncio.sleep(3600)
    await porta(scope, receive, send)
    return (arrivati[0]["status"] if arrivati else 0, dict(arrivati[0].get("headers") or []) if arrivati else {},
            b"".join(m.get("body", b"") for m in arrivati[1:]))


async def porta():
    dentro = collections.Counter()

    async def app(scope, receive, send):
        chi = scope["path"]
        dentro[chi] += 1
        dentro["piu'"] = max(dentro["piu'"], dentro[chi])
        await asyncio.sleep(0.01)
        dentro[chi] -= 1
        await risponde(b"{}")(scope, receive, send)
    insieme = argini.RICHIESTE.insieme
    esiti = await asyncio.gather(*(chiama(main._InFila(app), richiesta()) for _ in range(insieme * 4)))
    chk("cento richieste insieme di una persona: poche alla volta, e arrivano tutte", dentro["piu'"] == insieme and {e[0] for e in esiti} == {200}, dentro)
    dentro.clear()
    await asyncio.gather(*(chiama(main._InFila(app), richiesta(percorso=f"/media/{'a' * 32}.jpg")) for _ in range(20)))
    chk("i file meno ancora", dentro["piu'"] == argini.DI_FILE.insieme, dentro)
    troppe = await asyncio.gather(*(chiama(main._InFila(app), richiesta("")) for _ in range(insieme + argini.RICHIESTE.in_fila + 10)))
    chk("chi non e' entrato conta per la rete da cui chiama; oltre la fila, un no gentile", collections.Counter(e[0] for e in troppe)[503] == 10
        and "riprova" in next(e for e in troppe if e[0] == 503)[2].decode(), collections.Counter(e[0] for e in troppe))

    grande = os.urandom(5 * MB)
    visti = []

    async def piano():
        visti.append((argini.IN_USCITA.usati, argini.IN_USCITA.di["dora"]))
        await asyncio.sleep(0)
    stato, testate, corpo = await chiama(main._InFila(risponde(grande)), richiesta(), piano)
    chk("una risposta grande arriva identica", stato == 200 and corpo == grande and testate[b"content-length"] == str(len(grande)).encode())
    chk("...e mentre parte e' contata, dopo no", visti[1] == (5 * MB, 5 * MB) and argini.IN_USCITA.usati == 0, (visti[:3], argini.IN_USCITA.usati))
    fermi = asyncio.Event()
    tante = [asyncio.create_task(chiama(main._InFila(risponde(grande)), richiesta(), fermi.wait)) for _ in range(12)]
    await asyncio.sleep(0.05)
    chk("chi non le riceve ne tiene ferme poche", argini.IN_USCITA.usati <= argini.IN_USCITA.a_testa, argini.IN_USCITA.usati)
    chk("un altro le sue le riceve", (await chiama(main._InFila(risponde(grande)), richiesta("elio")))[2] == grande)
    fermi.set()
    stati = collections.Counter(e[0] for e in await asyncio.gather(*tante))
    chk("alle altre si dice di riprovare", stati[200] == 4 and stati[503] == 8, stati)

    main._InFila.FERMA = 0.1
    t = time.monotonic()
    await chiama(main._InFila(risponde(b"x" * 1000)), richiesta(), asyncio.Event().wait)
    chk("chi non prende nemmeno un pezzo piccolo lascia il posto", time.monotonic() - t < 3 and not argini.RICHIESTE._di, argini.RICHIESTE._di)
    main._InFila.FERMA = 120

    finita = asyncio.Event()
    dirette = [asyncio.create_task(chiama(main._InFila(risponde(b"data: a\n\n", b"text/event-stream", 3, finita)), richiesta())) for _ in range(insieme + 5)]
    await asyncio.sleep(0.05)
    chk("le risposte in diretta, che durano minuti, non occupano i turni", (await asyncio.wait_for(chiama(main._InFila(risponde(b"{}")), richiesta()), 2))[0] == 200)
    finita.set()
    chk("...e arrivano", {e[2] for e in await asyncio.gather(*dirette)} == {b"data: a\n\n"})
corri(porta())

# ------------------------------------------------------------------ la compressione
compressi, vera = [], gzip.compress
main.gzip.compress = lambda dati, livello: compressi.append(len(dati)) or vera(dati, livello)


async def compressione():
    testo = json.dumps(["ciao, come va?"] * 5000).encode()
    porta = main._GzipSenzaStreaming
    stato, testate, corpo = await chiama(porta(risponde(testo)), richiesta(accept_encoding="gzip, br"))
    chk("un testo parte compresso", testate[b"content-encoding"] == b"gzip" and gzip.decompress(corpo) == testo and testate[b"content-length"] == str(len(corpo)).encode()
        and len(corpo) < len(testo) / 10 and b"accept-encoding" in testate[b"vary"].lower(), testate)
    for nome, app, chiesta in (("a chi non sa aprirlo", risponde(testo), richiesta()), ("una foto", risponde(testo, b"image/jpeg"), richiesta(accept_encoding="gzip")),
                               ("una risposta piccola", risponde(b"{}"), richiesta(accept_encoding="gzip")),
                               ("un file dal database", risponde(testo), richiesta(percorso="/media/a.txt", accept_encoding="gzip")),
                               ("una risposta che arriva a pezzi", risponde(testo, b"text/event-stream", 5), richiesta(accept_encoding="gzip"))):
        _, testate, corpo = await chiama(porta(app), chiesta)
        chk(f"{nome}: com'e'", b"content-encoding" not in testate and corpo in (testo, b"{}"), testate)
corri(compressione())
c = TestClient(main.app, base_url="https://testserver")
compressi.clear()
prime = [c.get("/static/chat-invio.js") for _ in range(3)]
chk("i file dell'app si comprimono una volta sola", len(compressi) == 1 and all(r.headers["content-encoding"] == "gzip" and r.content == prime[0].content for r in prime)
    and prime[0].content.replace(b"\r\n", b"\n") == (RADICE / "static/chat-invio.js").read_bytes().replace(b"\r\n", b"\n"), compressi)
main.gzip.compress = vera

# ------------------------------------------------------------------ i file del database passano dal disco
FILE = {"a" * 32: ("image/jpeg", "dora", os.urandom(5 * MB + 1)), "b" * 32: ("text/plain", "dora", b""), "c" * 32: ("image/png", "elio", b"abcd"),
        "d" * 32: ("image/png", "dora", b"rotto")}
GUASTI, RICHIESTE = {"cade": 0}, []


class Database(BaseHTTPRequestHandler):
    """Quel poco di Supabase che serve: una riga della tabella media."""
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        mid = self.path.split("id=eq.")[1][:32]
        RICHIESTE.append((mid, self.headers.get("apikey"), self.headers.get("authorization")))
        tipo, di_chi, dati = FILE.get(mid, ("", "", b""))
        riga = {"content_type": tipo, "username": di_chi, "dati_base64": base64.b64encode(dati).decode()}
        if len(RICHIESTE) % 2:   # l'ordine delle colonne non deve contare
            riga = dict(reversed(riga.items()))
        corpo = json.dumps([riga] if mid in FILE else []).encode()
        if mid == "d" * 32:
            corpo = corpo.replace(b'"}', b"") if corpo.endswith(b'"}]') else corpo[:30]
        compresso = len(RICHIESTE) % 3 == 0 and "gzip" in self.headers.get("accept-encoding", "")
        corpo = gzip.compress(corpo, 1) if compresso else corpo
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        if compresso:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        if GUASTI["cade"]:
            GUASTI["cade"] -= 1
            self.wfile.write(corpo[:len(corpo) // 2])
            self.close_connection = True
            return
        self.wfile.write(corpo)

    def log_message(self, *a):
        pass


class Server(ThreadingHTTPServer):
    request_queue_size, daemon_threads = 60, True

    def handle_error(self, *a):
        pass


database = Server(("127.0.0.1", 0), Database)
threading.Thread(target=database.serve_forever, daemon=True).start()
from supabase import create_client  # noqa: E402
finta = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJyb2xlIjoicHJvdmEifQ.c2VnbmF0dXJh"   # non e' una chiave: ne ha solo la forma
in_casa, media._backend = media._ottieni_backend(), media._BackendSupabase(create_client(f"http://127.0.0.1:{database.server_port}", finta))
intero = lambda nome, chi: (lambda t: t and (t[0], b"".join(t[1].pezzi())))(media.apri_media(nome, chi))  # noqa: E731


def lascia():
    media._ULTIMI.clear()
    gc.collect()


argini.conta_il_traffico(f"http://127.0.0.1:{database.server_port}")
for come, legge in (("un file che parte", media.apri_media), ("uno che si legge intero", media.ottieni_media)):
    lascia()
    prima = argini.RILETTO.tutti()
    legge("a" * 32 + ".jpg", "dora")
    chk(f"quello che si legge dal database conta: {come}", len(FILE["a" * 32][2]) < argini.RILETTO.tutti() - prima < 2 * len(FILE["a" * 32][2]), argini.RILETTO.tutti() - prima)
RICHIESTE.clear()
chk("un file grande arriva identico", all(intero("a" * 32 + ".jpg", "dora") == FILE["a" * 32][::2] for _ in range(6)))
chk("anche uno vuoto", intero("b" * 32 + ".txt", "dora") == ("text/plain", b""))
chk("quello di un'altra persona no, quello che non c'e' nemmeno", media.apri_media("c" * 32 + ".png", "dora") is None and media.apri_media("e" * 32 + ".png", "dora") is None)
chk("al database ci si presenta come sempre", all(k == finta and finta in a for _, k, a in RICHIESTE), RICHIESTE[:1])
lascia()
GUASTI["cade"] = 2
chk("se il collegamento cade si riprova da capo", intero("a" * 32 + ".jpg", "dora") == FILE["a" * 32][::2])
lascia()   # quello di prima: dopo un errore Python lo tiene in vita ancora un po'
GUASTI["cade"] = 9
chk("dopo tre volte si dice", errore(media.apri_media, "a" * 32 + ".jpg", "dora") is not None)
GUASTI["cade"] = 0
chk("un file arrivato a meta' non passa per intero", errore(media.apri_media, "d" * 32 + ".png", "dora") is not None)
gc.collect()
RICHIESTE.clear()
aperto = media.apri_media("a" * 32 + ".jpg", "dora")
chk("chi lo sta gia' guardando (un video chiede tanti pezzi) non torna fino al database", media.apri_media("a" * 32 + ".jpg", "dora")[1] is aperto[1] and len(RICHIESTE) == 1, len(RICHIESTE))
del aperto
gc.collect()
chk("resta l'ultimo di ognuno, per chi lo chiede a pezzi", argini.DAL_DISCO.usati == len(FILE["a" * 32][2]) and list(media._ULTIMI) == ["dora"], argini.DAL_DISCO.usati)
lascia()
chk("poi sparisce anche dal disco", argini.DAL_DISCO.usati == 0 and not argini.DAL_DISCO.di and not media._IN_USO, argini.DAL_DISCO.usati)
c.post("/login", data={"username": "dora", "password": "password-123"})
insieme, esiti = threading.Barrier(12), []


def guarda():
    insieme.wait()
    esiti.append(c.get("/media/" + "a" * 32 + ".jpg"))
tanti = [threading.Thread(target=guarda) for _ in range(12)]
[t.start() for t in tanti], [t.join() for t in tanti]
chk("dodici insieme: tutti interi", all(r.status_code == 200 and r.content == FILE["a" * 32][2] for r in esiti), [r.status_code for r in esiti])
lascia()
pieno = argini.SulDisco("dora")
argini.DAL_DISCO.somma(argini.DAL_DISCO.a_testa, "dora")
r = c.get("/media/" + "a" * 32 + ".jpg")
chk("troppi file aperti: si dice di riprovare", r.status_code == 503 and "Riprova" in r.json()["error"], (r.status_code, r.text[:200]))
argini.DAL_DISCO.togli(argini.DAL_DISCO.a_testa, "dora")
del pieno, r, esiti
media._backend = in_casa
lascia()
chk("e poi si torna a zero", argini.DAL_DISCO.usati == 0, argini.DAL_DISCO.usati)

# ------------------------------------------------------------------ un file servito a pezzi (i video sull'iPhone)
dati = os.urandom(700_000)
url = media.salva_media("dora", "video/mp4", dati)
for chiesto, da, a in (("bytes=0-1", 0, 2), ("bytes=5-", 5, 700_000), ("bytes=-100", 699_900, 700_000), ("bytes=699999-9999999", 699_999, 700_000), ("bytes=100-600000", 100, 600_001)):
    r = c.get(url, headers={"Range": chiesto})
    chk(f"a pezzi, {chiesto}", r.status_code == 206 and r.content == dati[da:a] and r.headers["content-range"] == f"bytes {da}-{a - 1}/700000"
        and r.headers["content-length"] == str(a - da), (r.status_code, dict(r.headers)))
r = c.get(url, headers={"Range": "bytes=700000-"})
chk("oltre la fine: 416", r.status_code == 416 and r.headers["content-range"] == "bytes */700000", r.status_code)

# ------------------------------------------------------------------ allegati richiamati, chat senza fine, troppe risposte insieme
voci, _ = corri(allegati._ricevi("dora", [], [{"url": url, "nome": "v.mp4"}] * 3, {}, False))
chk("gli allegati richiamati si contano", all(v["dati"] == dati for v in voci) and argini.IN_MEMORIA.usati == 3 * len(dati), argini.IN_MEMORIA.usati)
del voci
gc.collect()
chk("...finche' servono", argini.IN_MEMORIA.usati == 0, argini.IN_MEMORIA.usati)
occupato = argini.carico(109 * MB, "elio")
e = errore(lambda: corri(allegati._ricevi("dora", [], [{"url": url, "nome": "v.mp4"}] * 3, {}, False)))
chk("se non c'e' posto si dice", isinstance(e, allegati.ErroreAllegati) and e.stato == 503, e)
occupato.libera()

conv = storage.crea_conversazione("dora")["id"]
for _ in range(argini.MASSIMO_CHAT // 190_000 + 1):
    storage.salva_messaggio(conv, "user", "a" * 190_000)
quanti = len(storage.tutti_messaggi(conv))
r = c.post("/api/chat", data={"conversation_id": conv, "message": "ciao"})
chk("una chat lunghissima: si continua in una nuova, e il messaggio torna nella casella", r.status_code == 413 and r.json().get("limite_allegati")
    and "chat nuova" in r.json()["error"] and len(storage.tutti_messaggi(conv)) == quanti, (r.status_code, r.text[:200]))
rotte_chat._IN_PREPARAZIONE["dora"] = rotte_chat.RISPOSTE_INSIEME
r = c.post("/api/chat", data={"message": "ciao"})
chk("troppe risposte insieme: si aspetta", r.status_code == 429 and r.json().get("limite_allegati"), (r.status_code, r.text[:200]))
del rotte_chat._IN_PREPARAZIONE["dora"]
r = c.post("/api/chat", data={"message": "quanto fa 2+2?"})
chk("e poi Jack risponde come sempre", r.status_code != 429 and not rotte_chat._IN_PREPARAZIONE, (r.status_code, rotte_chat._IN_PREPARAZIONE))
gc.collect()
chk("i conti della memoria tornano tutti a zero", argini._contata == 0 and argini._occupata == 0 and argini.IN_MEMORIA.usati == 0, (argini._contata, argini._occupata))

# ------------------------------------------------------------------ quello che Python non ha ancora buttato
argini._ripulita, uno = float("-inf"), argini.Conto(100, disco=True)


class Dimenticato(list):
    pass


def dimentica(peso):
    d = Dimenticato()
    d.append(d)   # si tiene in vita da solo, come quello che resta dopo un errore
    uno.somma(peso, "dora")
    argini.weakref.finalize(d, uno.togli, peso, "dora")


gc.disable()
dimentica(90)
chk("prima di dire di no si butta quello che nessuno usa piu'", uno.usati == 90 and uno.aggiungi(20, "dora") and uno.usati == 20, uno.usati)
dimentica(80)
chk("...ma non di continuo", not uno.aggiungi(20, "dora"))
gc.enable()
gc.collect()
chk("e il conto torna", uno.usati == 20, uno.usati)

# ------------------------------------------------------------------ un totale solo per tutto quello che sta in memoria
uno, due = argini.Conto(10 ** 12, 10 ** 12), argini.Conto(10 ** 12, 10 ** 12)
chk("i conti insieme non superano il totale", uno.aggiungi(argini.INSIEME - 10, "a") and not due.aggiungi(11, "b") and due.aggiungi(10, "b"))


def entra(pesa, attesa):
    with argini.posto(pesa, attesa):
        return argini._occupata


with argini.posto(1):
    chk("un lavoro pesante aspetta che ci sia posto", isinstance(errore(entra, 1000, 0.1), argini.TroppoGrande))
    threading.Timer(0.2, uno.togli, (argini.INSIEME - 10, "a")).start()
    chk("...e parte appena si libera", errore(entra, 1000, 10) is None)
due.togli(10, "b")
chk("tutto a zero", argini._contata == 0 and argini._occupata == 0 and not uno.di and not due.di, (argini._contata, argini._occupata))

# ------------------------------------------------------------------ la cintura (solo su Linux, com'e' il server)
PROVA_CINTURA = """
import os, sys, time
sys.path.insert(0, sys.argv[1])
from app import argini
usata = int(open("/proc/self/statm").read().split()[1]) * os.sysconf("SC_PAGE_SIZE") // 2**20
os.environ["JACK_MEMORIA_MB"] = str(usata + 40 + 120)
cintura = argini.allaccia()
time.sleep(0.5)
assert cintura.allacciata
try:
    troppa = bytearray(300 * 2**20)
    print("PRESA")
except MemoryError:
    print("rifiutata")
buona = bytearray(60 * 2**20)
time.sleep(0.5)
altra = bytearray(5 * 2**20)
print("viva", len(buona) + len(altra), cintura.is_alive())
cintura.togli()
time.sleep(0.3)
bytearray(300 * 2**20)
print("slacciata")
"""
if sys.platform.startswith("linux"):
    r = subprocess.run([sys.executable, "-c", PROVA_CINTURA, str(RADICE)], capture_output=True, text=True, timeout=60)
    chk("la cintura: chi chiede troppa memoria riceve un errore, e Jack resta acceso", r.stdout.split() == ["rifiutata", "viva", str(65 * MB), "True", "slacciata"], (r.stdout, r.stderr[-1500:]))
else:
    chk("qui la cintura non serve", argini.allaccia() is None)
chk("e dove il massimo e' zero non si allaccia", piani is not None and errore(argini._massimo_del_server) is None or not sys.platform.startswith("linux"))

print("TUTTO OK" if ok else "QUALCOSA NON VA", flush=True)
sys.exit(0 if ok else 1)
