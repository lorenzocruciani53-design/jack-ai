"""I limiti che tengono in piedi Jack qualunque cosa gli arrivi (app/argini.py, app/ufficio.py, main._LimiteCorpo): testi, conti,
risposte dalla rete, pagine web, foto, documenti, caricamenti, notifiche. E le cose vere passano come prima."""
import asyncio
import gzip
import io
import os
import pathlib
import struct
import sys
import threading
import time
import tracemalloc
import zipfile
import zlib

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
from esegui_tutti import CHIAVI_VUOTE  # noqa: E402

os.environ.update({k: "" for k in (*CHIAVI_VUOTE, "DATI_LOCALI", "RENDER_EXTERNAL_URL", "SITE_URL", "AMMINISTRATORI")})
os.environ["SECRET_KEY"] = "t"
import httpx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402
from app import allegati, argini, auth, documenti, main, push, search, strumenti, team, team_chat, ufficio, users, webpage  # noqa: E402
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702

MB = 1024 * 1024
ok = True


def chk(nome, c, extra=""):
    global ok
    print("OK  " if c else "FAIL", nome, "" if c else repr(extra)[:400])
    ok &= bool(c)


def errore(f, *a, **k) -> str:
    """Il nome dell'errore, o "" se va a buon fine."""
    try:
        f(*a, **k)
    except Exception as e:  # noqa: BLE001
        return type(e).__name__
    return ""


# ------------------------------------------------------------------ testi e conti
normale = "ciao\n\n\nmondo\r\n  - uno    due\nfine\n"
chk("un testo normale non cambia", argini.sfoltisci(normale) is normale)
chk("mille righe vuote diventano due", argini.sfoltisci("a" + "\n" * 1000 + "b") == "a\n\n\nb")
chk("trenta righe vuote restano", argini.sfoltisci("a" + "\n" * 31 + "b") == "a" + "\n" * 31 + "b")
chk("mille spazi di fila diventano venti", argini.sfoltisci("a" + " " * 1000 + "b") == "a" + " " * 20 + "b")
c = TestClient(main.app, base_url="https://testserver")
c.post("/registrati", data={"accetto": "1", "email": "prova@esempio.it", "password": "password-lunga"})
r = c.post("/api/chat", data={"message": "a" * (argini.MASSIMO_MESSAGGIO + 1)})
chk("un messaggio di oltre 100 pagine: si dice di allegarlo, e torna nella casella", r.status_code == 413 and r.json().get("limite_allegati")
    and "file" in r.json()["error"], (r.status_code, r.text[:200]))
t = time.process_time()
conti = [strumenti.calcola(x) for x in ("round(3.14159, 2)", "round(2.5)", "round(1234, -2)", "round(5, -90000000)", "9**9**9**9", "2**100000000")]
chk("gli arrotondamenti veri tornano", [x.split("=")[-1].strip().replace(",", ".") for x in conti[:2]] == ["3.14", "2"] and "1200" in conti[2].replace(".", ""), conti[:3])
chk("i conti fatti per non finire mai si fermano subito", time.process_time() - t < 1, time.process_time() - t)
chk("json_leggero: un JSON normale passa, milioni di pezzetti no", argini.json_leggero(b'{"a": [1, 2, "x"]}') and not argini.json_leggero(b"[" + b"1," * 3 * MB + b"1]"))

# ------------------------------------------------------------------ risposte dalla rete
CORPI = {"/buona": (gzip.compress(b"ciao " * 1000), "gzip"), "/zlib": (zlib.compress(b"ciao " * 1000), "deflate"), "/chiara": (b"ciao " * 1000, ""),
         "/bomba": (gzip.compress(b"\0" * 60_000_000, 9), "gzip"), "/doppia": (gzip.compress(gzip.compress(b"\0" * 60_000_000, 9)), "gzip, gzip"),
         "/lunga": (b"x" * 3_000_000, ""), "/altra": (b"zzz", "br")}


def servizio(richiesta):
    corpo, compressa = CORPI[richiesta.url.path]

    class Flusso(httpx.AsyncByteStream):
        async def __aiter__(self):
            for i in range(0, len(corpo), 4096):
                yield corpo[i:i + 4096]
    return httpx.Response(200, headers={"content-encoding": compressa} if compressa else {}, stream=Flusso())


async def rete():
    async with httpx.AsyncClient(transport=httpx.MockTransport(servizio), headers=argini.INTESTAZIONI, event_hooks=argini.agganci(1_000_000)) as client:
        for p in ("/buona", "/zlib", "/chiara"):
            chk(f"risposta {p[1:]}: letta", (await client.get("https://a.it" + p)).text == "ciao " * 1000)
        for p in ("/bomba", "/doppia", "/lunga", "/altra"):
            tracemalloc.start()
            try:
                await client.get("https://a.it" + p)
                e = ""
            except httpx.HTTPError as exc:
                e = type(exc).__name__
            picco = tracemalloc.get_traced_memory()[1] / 1e6
            tracemalloc.stop()
            chk(f"risposta {p[1:]}: fermata, con {picco:.0f} MB", e and picco < 6, (e, picco))
        chk("un limite piu' largo per una richiesta sola", len((await client.get("https://a.it/lunga", extensions={"massimo": 5_000_000})).content) == 3_000_000)
asyncio.run(rete())
pagina = webpage.testo_html("<html><head><title>T</title><script>x()</script></head><body><h1>Ciao</h1><p>a &amp; b</p></body></html>")
chk("una pagina normale", pagina == "T\nCiao\na & b", pagina)
for nome, pezzo in (("tag mai chiusi", "<a "), ("commenti mai chiusi", "<!--"), ("virgolette", "<a b='"), ("e commerciali", "&"), ("tag uno nell'altro", "<div>")):
    t = time.process_time()
    webpage.testo_html(pezzo * (3 * MB // len(pezzo)))
    chk(f"una pagina da 3 MB di {nome} non lo tiene fermo", time.process_time() - t < 15, time.process_time() - t)


# ------------------------------------------------------------------ foto
def foto(formato, misura=(900, 600), modo="RGB", **k):
    b = io.BytesIO()
    Image.linear_gradient("L").resize(misura).convert(modo).save(b, formato, **k)
    return b.getvalue()


def png(larga, alta):
    pezzo = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))  # noqa: E731
    return b"\x89PNG\r\n\x1a\n" + pezzo(b"IHDR", struct.pack(">IIBBBBB", larga, alta, 8, 2, 0, 0, 0)) + pezzo(b"IDAT", zlib.compress(b"\0" * 1000)) + pezzo(b"IEND", b"")


def jpeg(larga, alta, **k):
    d = bytearray(foto("JPEG", (64, 64), **k))
    i = d.index(b"\xff\xc2" if k.get("progressive") else b"\xff\xc0")
    d[i + 5:i + 9] = struct.pack(">HH", alta, larga)
    return bytes(d)


for formato, modo in (("JPEG", "RGB"), ("PNG", "RGBA"), ("PNG", "P"), ("WEBP", "RGB"), ("GIF", "P"), ("BMP", "RGB"), ("TIFF", "CMYK")):
    chk(f"foto {formato} {modo}: aperta e rimpicciolita", argini.apri_foto(foto(formato, modo=modo), 300).size == (300, 200))
girata = Image.Exif()
girata[0x112] = 6
chk("la foto del telefono resta dritta", argini.apri_foto(foto("JPEG", exif=girata), 300).size == (200, 300))
for nome, dati in {"png 20000x20000": png(20000, 20000), "png 6500x6500": png(6500, 6500), "jpeg 65000x65000": jpeg(65000, 65000),
                   "jpeg progressivo 8000x8000": jpeg(8000, 8000, progressive=True),
                   "gif 60000x60000": b"GIF89a" + struct.pack("<HH", 60000, 60000) + b"\0\0\0," + struct.pack("<HHHH", 0, 0, 60000, 60000) + b"\0\x02\x02L\x01\0;"}.items():
    chk(f"{nome}: non si apre", errore(argini.apri_foto, dati, 1600) == "TroppoGrande", errore(argini.apri_foto, dati, 1600))
chk("una foto rovinata resta un errore normale", errore(argini.apri_foto, b"non una foto", 300) not in ("", "TroppoGrande"))
chk("nessun posto resta occupato", argini._occupata == 0, argini._occupata)

# ------------------------------------------------------------------ documenti
import docx  # noqa: E402
import openpyxl  # noqa: E402
import pptx  # noqa: E402


def salvato(d) -> bytes:
    b = io.BytesIO()
    d.save(b)
    return b.getvalue()


d = docx.Document()
d.add_heading("Preventivo", 0)
d.add_paragraph("Totale 1.250,00 € & IVA <inclusa>")
tabella = d.add_table(2, 2)
for i in range(4):
    tabella.cell(i // 2, i % 2).text = f"c{i}"
word = salvato(d)
chk("Word: titolo, testo e tabella", ufficio.testo_word(word, 10_000) == ("Preventivo\nTotale 1.250,00 € & IVA <inclusa>\nc0 | c1\nc2 | c3", True), ufficio.testo_word(word, 10_000))
chk("Word: si ferma quando il testo basta", ufficio.testo_word(word, 12) == ("Preventivo\nT", False), ufficio.testo_word(word, 12))
w = openpyxl.Workbook()
w.active.title = "Conti"
for riga in (["Nome", "Quanto"], ["Verdolini", 12.5], [None, None], ["Bianchi", True]):
    w.active.append(riga)
fogli = ufficio.fogli_excel(salvato(w))
nome, righe = next(fogli)
chk("Excel: i valori al loro posto", nome == "Conti" and [r for r in righe if any(x is not None for x in r)] == [["Nome", "Quanto"], ["Verdolini", 12.5], ["Bianchi", True]])
p = pptx.Presentation()
s = p.slides.add_slide(p.slide_layouts[1])
s.shapes.title.text, s.placeholders[1].text = "Titolo", "uno\ndue"
testo = ufficio.testo_powerpoint(salvato(p), 10_000)
chk("PowerPoint: titolo e testo", testo[1] and "Titolo" in testo[0] and "uno\ndue" in testo[0], testo)


def gonfiato(vero: bytes, pezzo: str, dentro: bytes, compressa=zipfile.ZIP_DEFLATED) -> bytes:
    """Un documento vero, con al posto di un pezzo qualcos'altro."""
    b = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(vero)) as da, zipfile.ZipFile(b, "w", compressa) as a:
        for i in da.infolist():
            a.writestr(i.filename, dentro if i.filename == pezzo else da.read(i))
    return b.getvalue()


W = b'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
for nome, dati in {"cento milioni di spazi": gonfiato(word, "word/document.xml", W + b" " * 100_000_000),
                   "cinquanta milioni di paragrafi vuoti": gonfiato(word, "word/document.xml", W + b"<w:p/>" * 8_000_000),
                   "un nome lungo 50 MB": gonfiato(word, "word/document.xml", W + b"<" + b"a" * 50_000_000),
                   "istruzioni che si moltiplicano": gonfiato(word, "word/document.xml", b'<!DOCTYPE a [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;&a;">]><a>&b;</a>'),
                   "un altro modo di comprimere": gonfiato(word, "word/document.xml", b"\0" * 50_000_000, zipfile.ZIP_LZMA)}.items():
    tracemalloc.start()
    t = time.process_time()
    esito = errore(ufficio.testo_word, dati, 100_000, 5) or "letto"
    picco, t = tracemalloc.get_traced_memory()[1] / 1e6, time.process_time() - t
    tracemalloc.stop()
    chk(f"Word con {nome} ({len(dati) // 1000} KB): {esito}, {picco:.0f} MB, {t:.0f} s", picco < 60 and t < 20, (picco, t))
file_finto = b"PK\x03\x04" + b"x" * 1000
chk("un documento che non e' un documento: errore normale", errore(ufficio.testo_word, file_finto, 100) not in ("", "MemoryError", "TroppoGrande"))
try:
    allegati.controlla_peso("x.pdf", 10 ** 12)
    messaggio = ""
except Exception as exc:  # noqa: BLE001
    messaggio = str(exc)
chk("un allegato troppo pesante dice il suo nome", "x.pdf" in messaggio, messaggio)

# ------------------------------------------------------------------ caricamenti (main._LimiteCorpo)
conto = argini.Conto(100)
chk("uno solo puo' mandare un file grande", conto.aggiungi(80, "a") and not conto.aggiungi(30, "b") and conto.aggiungi(20, "b"))
conto.togli(80, "a")
chk("chi ha gia' dei file non prende piu' di meta' posto", conto.aggiungi(30, "a") and not conto.aggiungi(25, "a") and conto.aggiungi(20, "a"))
conto.togli(50, "a"), conto.togli(20, "b")
chk("il conto torna a zero", conto.usati == 0 and not conto.di, (conto.usati, conto.di))
users.registra("dora", "dora@esempio.it", "password-123", confermata=True)
biscotto = f"{auth.COOKIE_NAME}={auth.create_session_token('dora', 'dispositivo-1')}".encode()


async def carica(pezzi, fermo=False, tipo=b"application/octet-stream", percorso="/api/chat"):
    """(stato, testo) di un caricamento che arriva a pezzi; fermo: a meta' non arriva piu' niente."""
    inviati, coda = [], list(pezzi)

    async def app_finta(scope, receive, send):
        while (await receive()).get("more_body"):
            pass
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    async def receive():
        await asyncio.sleep(0)
        if not coda and fermo:
            await asyncio.sleep(30)
        corpo = coda.pop(0)
        return {"type": "http.request", "body": corpo, "more_body": bool(coda) or fermo}

    async def send(m):
        inviati.append(m)
    await main._LimiteCorpo(app_finta)({"type": "http", "path": percorso, "headers": [(b"cookie", biscotto), (b"content-type", tipo)]}, receive, send)
    return inviati[0]["status"], inviati[1]["body"].decode()


async def caricamenti():
    pezzo = b"x" * MB
    chk("un file da 40 MB passa", (await carica([pezzo] * 40))[0] == 200)
    tanti = await asyncio.gather(*(carica([pezzo] * 40) for _ in range(6)))
    chk("sei file da 40 MB insieme: alcuni aspettano, col motivo", {s for s, _ in tanti} == {200, 503} and all("limite_allegati" in t for s, t in tanti if s == 503), [s for s, _ in tanti])
    main._LimiteCorpo.FERMO = 0.3
    t = time.monotonic()
    stato, testo = await carica([pezzo] * 3, fermo=True)
    chk("un caricamento che si pianta si chiude", stato == 408 and "riprova" in testo and time.monotonic() - t < 5, (stato, testo))
    chk("i moduli con file si contano a parte", (await carica([pezzo] * 40, tipo=b"multipart/form-data; boundary=x"))[0] == 200)
    chk("alla fine tutto il posto e' libero", argini.IN_MEMORIA.usati == 0 and argini.SU_DISCO.usati == 0, (argini.IN_MEMORIA.usati, argini.SU_DISCO.usati))
asyncio.run(caricamenti())
occupato = argini.carico(105 * MB, "un altro")
r = c.post("/api/chat", data={"message": "guarda"}, files={"file": ("a.txt", b"x" * 6 * MB, "text/plain")})
chk("memoria piena: la chat dice di riprovare", r.status_code == 503 and r.json().get("limite_allegati"), (r.status_code, r.text[:200]))
occupato.libera()
chk("e poi si libera", argini.IN_MEMORIA.usati == 0, argini.IN_MEMORIA.usati)
finiti = []
for _ in range(8):  # piu' lavori pesanti dei posti: fanno la fila, e finiscono tutti
    threading.Thread(target=lambda: finiti.append(argini.apri_foto(foto("PNG", (3000, 2000)), 100).size)).start()
fine = time.monotonic() + 30
while len(finiti) < 8 and time.monotonic() < fine:
    time.sleep(0.05)
chk("otto foto grandi insieme si aprono tutte", finiti == [(100, 67)] * 8, finiti)

# ------------------------------------------------------------------ testi senza fine, dove una persona scrive
def svelto(nome, f, secondi=2.0):
    """f() con un testo esagerato, in tempo di processore (prima: da mezzo minuto a ore)."""
    t = time.process_time()
    esito = f()
    t = time.process_time() - t
    chk(f"{nome}: subito", t < secondi and esito, (round(t, 1), esito))


fuori, spazi = TestClient(main.app, base_url="https://testserver"), "a" + " " * 60_000 + "a"
for rotta in ("/login", "/registrati", "/conferma/rimanda", "/password-dimenticata"):
    svelto(f"un'email di soli spazi a {rotta}", lambda: fuori.post(rotta, data={"email": spazi, "username": spazi, "password": "password-123", "accetto": "1"}).status_code < 500)
svelto("un'email di soli punti", lambda: not users.email_valida("a@" + "a." * 30_000 + "@"))
svelto("un'email finta e lunghissima", lambda: not users.email_valida("a" * 300 + "@esempio.it") and users.email_valida("dora.verdolini+casa@posta.esempio.it"))
svelto("una pagina di cifre alla calcolatrice", lambda: "troppo lunga" in strumenti.calcola("1" * 60_000) and strumenti.calcola("12*3").endswith("= 36"))
chk("ai motori di ricerca va una ricerca, non una pagina", len(search._corta("che tempo fa  a\nRoma " * 5_000)) == 400 and search._corta(" che tempo\nfa ") == "che tempo fa")

righe = documenti._a_capo("m" * 200_000 + " fine", 11, 483)
chk("una parola senza fine va a capo da sola", "".join(righe).replace(" ", "") == "m" * 200_000 + "fine" and len(righe) > 1000, len(righe))
chk("le parole vere vanno a capo intere", " ".join(documenti._a_capo("uno due tre quattro cinque sei sette otto " * 5, 11, 120)).split() == "uno due tre quattro cinque sei sette otto".split() * 5)
svelto("un PDF di parole senza fine", lambda: documenti.crea("pdf", "Prova", [{"titolo": "a", "testo": "m" * 200_000}], None, None)[1].startswith(b"%PDF"), 5)


def word(testo, tabella=None):
    """Il documento che Jack crea, riletto da Jack."""
    return ufficio.testo_word(io.BytesIO(documenti.crea("word", "Prova", [{"titolo": "Uno", "testo": testo}], None, tabella)[1]), 500_000)[0]


svelto("un Word con una tabella di 400 righe", lambda: "\n".join(" | ".join(f"{i}-{j}" for j in range(4)) for i in range(400)) in word("b", [[f"{i}-{j}" for j in range(4)] for i in range(400)]), 5)
svelto("un Word di 6.000 righe", lambda: word("- una riga\n" * 6_000).count("una riga") == 6_000, 6)
u = "dora"
team.crea(u, "Prova", "azienda", "elettricisti")
for i in range(300):
    team_chat.manda(u, "tutti", f"Domani si va in cantiere da Verdolini alle {i} " + "e si porta la scala " * 100)
svelto("un testo intero nella ricerca del Team", lambda: team_chat.cerca(u, "scala cantiere " * 100_000))
chk("la ricerca del Team trova le parole in qualunque ordine", len(team_chat.cerca(u, "VERDOLINI  cantiere 299")) == 1, len(team_chat.cerca(u, "VERDOLINI  cantiere 299")))

# ------------------------------------------------------------------ notifiche
buoni = ("https://fcm.googleapis.com/fcm/send/abc:APA91b_x-1", "https://updates.push.services.mozilla.com/wpush/v2/gAAA", "https://web.push.apple.com/QGp",
         "https://wns2-par02p.notify.windows.com/w/?token=BQYA%2bx%3d", "https://fcm.googleapis.com:443/fcm/send/a")
cattivi = ("http://fcm.googleapis.com/x", "https://fcm.googleapis.com.trappola.example/x", "https://trappola.example/fcm.googleapis.com", "https://fcm.googleapis.com:8080/x",
           "https://a@fcm.googleapis.com/x", "https://trappola.example\\@fcm.googleapis.com/x", "https://trappola.example#@fcm.googleapis.com/x", "https://127.0.0.1/x",
           "https://fcm.googleapis.com/x\r\nHost: a", "https://fcm.googleapis.com", "", None, 3)
chk("notifiche: gli indirizzi veri", all(push.indirizzo_valido(x) for x in buoni), [x for x in buoni if not push.indirizzo_valido(x)])
chk("notifiche: gli altri no", not any(push.indirizzo_valido(x) for x in cattivi), [x for x in cattivi if push.indirizzo_valido(x)])
for i in range(25):
    push.sottoscrivi("dora", f"https://fcm.googleapis.com/fcm/send/{i}", "a" * 87, "b" * 22)
chk("notifiche: al massimo 20 dispositivi, restano i piu' nuovi", len(push.sottoscrizioni_di("dora")) == 20 and push.sottoscrizioni_di("dora")[-1]["endpoint"].endswith("/24"))

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
