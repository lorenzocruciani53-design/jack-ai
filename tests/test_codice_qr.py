"""«Fammi un QR code»: lo disegna il programma e si legge davvero (31/12/2026). Il disegno si controlla quadretto per quadretto. Niente servizi veri."""
import os, pathlib, re, sys
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
if (RADICE / ".env").exists():
    for riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines():
        if m := re.match(r"\s*([A-Z0-9_]+)\s*=", riga):
            os.environ[m[1]] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", OPENROUTER_API_KEY="", JACK_PERSONALE="", RENDER_EXTERNAL_URL="", SECRET_KEY="k")
import asyncio, io
import segno
from PIL import Image
from app import ai_router, codice_qr as q, config, generatore, media
assert not config.SUPABASE_URL
ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else str(extra)[:300])
    ok &= bool(c)


STORIA = [{"role": "assistant", "content": "Ecco il gioco: https://jack.space/app/abc"}]
for frase, dentro in (("mi fai un qr code che apre https://www.comune.pisa.it ?", "https://www.comune.pisa.it"), ("fammi un qr del sito trattoriaverdolini.it", "https://trattoriaverdolini.it"),
                      ("crea un codice qr per il wifi di casa, rete Verdolini password Segreta;2026", r"WIFI:T:WPA;S:Verdolini;P:Segreta\;2026;;"), ("mandami il qr code del gioco che mi hai fatto", "https://jack.space/app/abc"),
                      ("voglio un QR per whatsapp 333 1234567", "https://wa.me/393331234567"), ('fammi un qr con scritto "ciao nonna"', "ciao nonna"), ("QR code per info@prova.it", "mailto:info@prova.it"),
                      ("fammi il qr del wifi", ""), ("fammi un qr code", "")):
    ver((q.cosa_metterci(frase, STORIA) or ("?",))[0] == dentro, frase, q.cosa_metterci(frase, STORIA))
for frase in ("come leggo un qr code?", "il qr code di whatsapp non funziona", "fammi un programma che crea qr code", "fammi un excel con i qr", "che cos'è un codice qr", "ho inquadrato un qr, è una truffa?"):
    ver(q.cosa_metterci(frase, STORIA) is None, f"non lo vuole fatto: {frase}", q.cosa_metterci(frase, STORIA))
DOMANDA = [{"role": "assistant", "content": q.CHE_COSA}]
ver(q.cosa_metterci("www.prova.it", DOMANDA)[0] == "https://www.prova.it" and q.cosa_metterci("lascia stare", DOMANDA) is None, "la risposta alla sua domanda")

png = Image.open(io.BytesIO(q.disegna("https://www.comune.pisa.it"))).convert("L")
giusta = segno.make("https://www.comune.pisa.it", error="m", micro=False).matrix
passo = png.size[0] // (len(giusta) + 8)
letta = [[png.getpixel(((x + 4) * passo + passo // 2, (y + 4) * passo + passo // 2)) < 128 for x in range(len(giusta))] for y in range(len(giusta))]
ver(letta == [[bool(v) for v in r] for r in giusta] and png.size[0] >= 600 and png.getpixel((passo, passo)) > 200, "ogni quadretto e' al suo posto, col bordo bianco", png.size)


async def mai(*a, **k):
    raise AssertionError("un'AI non serve")
ai_router._chiama_con_riserve = mai
generatore.genera_immagine = mai
r = asyncio.run(ai_router.chat_completion([], "mi fai un qr code che apre https://www.comune.pisa.it ?", username="prova_qr"))
nome = re.search(r"/media/([\w.]+)", r["reply"])
tipo, dati = media.ottieni_media(nome[1], "prova_qr") if nome else ("", b"")
ver(tipo == "image/png" and dati == q.disegna("https://www.comune.pisa.it"), "in chat arriva il codice vero, senza AI", r["reply"])
ver(asyncio.run(ai_router.chat_completion([], "fammi un qr code", username="prova_qr"))["reply"] == q.CHE_COSA, "se non dice che cosa, lo chiede")
from app import programmi_pronti
r = asyncio.run(ai_router.chat_completion([], "mi fai un programma che rinomina tutte le foto di una cartella con la data in cui sono state fatte? ho windows e non so programmare", username="prova_qr"))["reply"]
ver("36867" in r and "Rename-Item -LiteralPath" in r and r.count("```") == 2, "il programma per le foto e' quello provato", r)
ver(not any(programmi_pronti.risposta(f) for f in ("fammi uno script python che rinomina le foto con la data", "rinomina le foto della cartella Mare con la data", "come cambio la data di una foto?")), "non per le altre richieste")
for chiesto, atteso in {"qr code per il wifi, rete Casa password ciao1234": "WIFI:T:WPA;S:Casa;P:ciao1234;;", "fammi un qr per il wifi: rete Casa Verdolini, password pippo12345": "WIFI:T:WPA;S:Casa Verdolini;P:pippo12345;;",
                        "qr del wifi: nome rete Fastweb-12AB e password abcdefgh99": "WIFI:T:WPA;S:Fastweb-12AB;P:abcdefgh99;;", "fammi il qr del wifi di casa": ""}.items():   # la rete «Casa» sembrava una parola qualunque (1/1/2027)
    ver(q.cosa_metterci(chiesto)[0] == atteso, f"il Wi-Fi: {chiesto[:50]}", q.cosa_metterci(chiesto))
ver(q.cosa_metterci("mi fai un qr? a cosa serve?") is None, "chi chiede a che serve non vuole il codice")
from app import codice_fiscale
ver("VRDDAA90E43H501V" in codice_fiscale.risposta("codice fiscale di Ada Verdolini nata a Roma il 3/5/1990") and not codice_fiscale.risposta("codice fiscale per mio figlio, dove lo chiedo?"), "il codice fiscale anche senza «calcola»")
print("TUTTO BENE" if ok else "FAIL: qualcosa non va")
sys.exit(not ok)
