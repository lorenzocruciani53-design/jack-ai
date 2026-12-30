"""Rifiniture del 30/12/2026 alle funzioni nuove: il codice chiesto resta intero, chi chiede di riparare non riceve vetrine, le chat con le persone
non sono le chat di Jack, un video in una ricerca non si guarda, un computer che non risponde non fa aspettare gli altri. Senza rete.
Uso: python tests/test_rifiniture_funzioni_nuove.py"""
import asyncio
import datetime
import json
import os
import re
import sys
import threading
import time
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
for _file in (".env.example", "render.yaml"):
    _t = (RADICE / _file).read_text(encoding="utf-8") if (RADICE / _file).exists() else ""
    for _n in re.findall(r"(?m)^#?\s?([A-Z][A-Z0-9_]{3,})=|\bkey:\s*([A-Z][A-Z0-9_]{3,})", _t):
        if re.search(r"KEY|TOKEN|SECRET|URL|PEM|EMAIL|ACCOUNT|PASSWORD|AMMINISTRATORI|DATI_LOCALI|PERSONALE", "".join(_n)):
            os.environ["".join(_n)] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", GOOGLE_API_KEY="", GROQ_API_KEY="", OPENROUTER_API_KEY="", NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="", CLOUDFLARE_ACCOUNT_ID="",
                  FIREBASE_SERVICE_ACCOUNT="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", STRIPE_SECRET_KEY="", JACK_PERSONALE="", AMMINISTRATORI="", RENDER_EXTERNAL_URL="")
os.environ["SECRET_KEY"] = "prova-prova-prova-prova-prova-prova-prova"
sys.path.insert(0, str(RADICE))
sys.stdout.reconfigure(encoding="utf-8")

import httpx  # noqa: E402

from app import altre_chat, cerco_ora, chiamate_scritte, collegamento_pc, link_video, main, negozi, parla_di_jack, promemoria, push, ricerca_profonda, strumenti_ai, testo_interno, webpage  # noqa: E402

ko = fatti = 0


def ver(cond, cosa, extra=""):
    global ko, fatti
    fatti += 1
    if not cond:
        ko += 1
        print("FAIL", cosa, extra)


def prova(nome, fai):
    """Un guasto dentro una prova conta come una prova non passata, e le altre vanno avanti."""
    try:
        esito = fai()
        ver(esito is True, nome, esito if esito is not True else "")
    except Exception as exc:  # noqa: BLE001
        ver(False, nome, repr(exc))


# ------------------------------------------------------------------ 1. il codice resta intero, le chiamate vere partono
ATTREZZI = [t for t in strumenti_ai.TOOLS if t["function"]["name"] in ("meteo", "calcola", "ricerca_web", "musica", "ripasso")]
R = "```"


def giro(domanda, risposta, prima=()):
    chiamate_scritte.ricorda(domanda, prima)
    storia = [*prima, {"role": "user", "content": domanda}]
    f = testo_interno.Filtro(storia, ATTREZZI)
    visto = "".join(f.metti(risposta[i:i + 7]) for i in range(0, len(risposta), 7)) + f.fine()
    return visto, [c["function"]["name"] for c in f.chiamate()], testo_interno.per_una_persona(storia, risposta)


PROGRAMMA = f"Ecco:\n\n{R}python\nimport requests\n\ndef meteo(citta):\n    return requests.get(citta).text\n\nprint(meteo('Roma'))\n{R}\n\nSalvalo ed eseguilo."
INTERI = (("scrivimi un programma python che dice il meteo di una città", PROGRAMMA),
          ("fammi una calcolatrice in python", f"Ecco:\n\n{R}python\ndef calcola(espressione):\n    return eval(espressione)\n\nprint(calcola('2+3'))\n{R}\n\nFatto."),
          ("come faccio una funzione javascript per la musica?", f"Così:\n\n{R}javascript\nfunction musica(brano) {{\n  new Audio(brano).play();\n}}\nmusica('canzone.mp3');\n{R}\n\nNel browser."),
          ("scrivimi uno script che legge un file", f"Ecco:\n\n{R}python\ndef leggi_file(percorso):\n    return open(percorso).read()\n{R}\n\nPoi:\n\n{R}python\nprint(leggi_file('spese.csv'))\n{R}\n\nTutto qui."),
          ("scrivi un programma python per il meteo", f"Con la libreria:\n\n{R}python\nfrom previsioni import meteo\nprint(meteo('Roma'))\n{R}\n\nFatto."),
          ("scrivi un volantino per la festa", "Nome: Musica in piazza\nDati: 12 giugno, ore 21\nIngresso libero."),
          ("fammi un piano di studio", "Metodo: ripasso attivo\nDati: 20 minuti al giorno\n\nBuono studio."),
          ("fammi una tabella", "| Funzione | Meteo |\n|---|---|\n| dati | pioggia |"),
          ("quanto fa due più due?", "calcola(2+2) dà 4."))
for domanda, risposta in INTERI:
    visto, partiti, salvato = giro(domanda, risposta)
    ver(visto.strip() == risposta.strip() and salvato.strip() == risposta.strip(), f"resta tutto intero: {domanda}", (visto, salvato))
    ver(not partiti, f"non parte niente: {domanda}", partiti)
detti = [{"role": "user", "content": INTERI[0][0]}, {"role": "assistant", "content": PROGRAMMA}]
ver(giro("e adesso per Pisa?", "print(meteo('Pisa'))", detti)[:2] == ("print(meteo('Pisa'))", []), "il seguito di un programma e' ancora codice")
for domanda, risposta, chi, prima in (
        ("che tempo fa a Lecce?", "strumento: meteo\nparametri:\n  luogo: Lecce", "meteo", ()), ("che tempo fa a Lecce?", "strumento: meteo\nparametri:\n  luogo: Lecce", "meteo", detti),
        ("che tempo fa a Lecce?", "meteo(luogo=\"Lecce\")", "meteo", ()), ("che tempo fa a Lecce?", "funzione: meteo\nluogo: Lecce", "meteo", ()), ("che tempo fa a Lecce?", f"{R}python\nmeteo('Lecce')\n{R}", "meteo", ()),
        ("quanto fa 12*7?", f"{R}json\n{{\"funzione\": \"calcola\", \"parametri\": {{\"espressione\": \"12*7\"}}}}\n{R}", "calcola", ()), ("chi ha vinto ieri?", "ricerca_web(query=\"chi ha vinto ieri\")", "ricerca_web", ()),
        ("scrivimi un programma, ma prima dimmi il meteo", '{"name": "meteo", "arguments": {"luogo": "Lecce"}}', "meteo", ())):
    visto, partiti, _ = giro(domanda, risposta, prima)
    ver(partiti == [chi] and not visto.strip(), f"parte davvero: {risposta[:40]!r}", (visto, partiti))
chiamate_scritte.ricorda("ciao", ())

# ------------------------------------------------------------------ 3, 4, 7, 8. le altre chat
for attesa, frasi in {
        "guarda": ("dai un'occhiata alle altre chat", "un riassunto delle altre chat", "cosa è successo nelle altre conversazioni?", "quali chat sono in corso?", "come sta andando nelle altre chat?", "leggi l'altra chat",
                   "puoi leggere le altre chat e dirmi cosa manca?", "le altre chat hanno finito?", "cerca nelle altre chat il nome dell'hotel", "leggi la chat Orto"),
        "scrivi": ("scrivi all'altra chat che il volo è spostato", "di' alla chat Orto di aspettare", "fai ripartire l'altra chat", "chiedi alla chat Mobili quanto è lunga la libreria", "avverti l'altra chat che ho cambiato idea"),
        "": ("chi può leggere le mie chat?", "qualcuno può spiare le mie chat?", "leggi le mie chat?", "posso vedere le chat cancellate?", "scrivi nella chat di classe che arrivo tardi", "leggi la chat con mio fratello",
             "manda un vocale nella chat di famiglia", "rispondi alla chat dei colleghi", "voglio parlare in chat con l'assistenza", "cosa vuol dire chat di gruppo?", "quante chat posso avere?")}.items():
    for frase in frasi:
        ver(altre_chat.cosa_vuole(frase) == attesa, f"altre chat, «{attesa or 'niente'}»: {frase}", altre_chat.cosa_vuole(frase))
for frase in ("leggi la chat di ieri", "a che punto è la chat di Marco?", "riassumi le chat di oggi", "ho finito la chat di prova, che tempo fa?", "cancella le chat di gennaio"):
    ver(not altre_chat.chiesto(frase), f"non ha chiesto di scriverci: {frase}")
for frase in ("di' alla chat Vacanze che partiamo", "scrivi alla chat Mobili", "di alla chat Orto di aspettare", "fai ripartire la chat Tasse", "avvisa la chat Mobili", "Vuoi che scriva alla chat Vacanze?\nsì"):
    ver(altre_chat.chiesto(frase), f"ha chiesto di scriverci: {frase}")

# ------------------------------------------------------------------ 5. i negozi
for frase in ("cerco una poltrona usata a Padova", "trovami una lavatrice sotto i 300 euro", "quale materasso mi conviene per il mal di schiena?", "mi serve un passeggino leggero per l'aereo", "la mia lavatrice non funziona più, quale mi consigli?",
              "devo regalare una borsa a mia zia, budget 80 euro", "che monitor prendo per lavorare da casa?", "cerco un kit per riparare la bici", "trovami un tablet ricondizionato con garanzia", "quanto costa un iphone 14 usato?", "iphone 13 usato"):
    ver(negozi.vuole(frase), f"vuole comprare: {frase}")
for frase in ("quanto costa riparare lo schermo di un iphone 13?", "quanto costa assicurare una bici elettrica?", "quanto costa smaltire un frigorifero a Roma?", "quanto costa un tagliando su un'auto usata?", "qual è il prezzo medio del trasporto di un divano?",
              "quanto costa la multa se guido il monopattino senza casco?", "c'è il bonus per la lavatrice? quanto è l'offerta?", "ho comprato un iphone usato e non si accende, che faccio?", "trovami un lavoro da commesso di scarpe a Milano",
              "qual è la lingua più usata al mondo?", "trovami una canzone che parla di scarpe rosse", "trovami il manuale della lavatrice", "quanto costa ricaricare un monopattino elettrico?", "consigliami esercizi con la bici", "Vinted è affidabile?"):
    ver(not negozi.vuole(frase), f"non vuole comprare: {frase}", negozi.vuole(frase))
ver(not negozi.vuole("installazione lavatrice", "ho comprato una lavatrice, come la installo?"), "contano le parole sue, non solo quelle scelte per cercare")
di_casa = negozi.vuole("devo regalare una borsa a mia zia, budget 80 euro")
ver(di_casa and di_casa.cosa == "borsa" and di_casa.massimo == 80, "al negozio va solo la cosa, mai per chi e'", di_casa)

# ------------------------------------------------------------------ 10, 11. pagine strane e pagine enormi
SCRIPT = '<script id="__NEXT_DATA__" type="application/json">{}</script>'
annunci = lambda voci: SCRIPT.format(json.dumps({"props": {"pageProps": {"seoLandingData": {"items": voci}}}}))  # noqa: E731
for nome, pagina in (("numero", annunci(7)), ("testo", annunci("niente")), ("vuoto", annunci(None)), ("annidato", SCRIPT.format("[" * 100_000)), ("prezzo", annunci([{"title": "Bici", "price": float("inf"), "slug": "bici-1"}]))):
    prova(f"wallapop, pagina strana ({nome}): nessun annuncio", lambda: negozi.da_wallapop(pagina) == [])


def in_fretta(leggi, testo):
    da = time.perf_counter()
    leggi(testo)
    return (passato := time.perf_counter() - da) < 0.5 or passato


prova("vinted, pagina enorme e strana: si legge in fretta", lambda: in_fretta(negozi.da_vinted, 'href="/items/123456-a" ' * 4000))
prova("wallapop, pagina enorme e strana: si legge in fretta", lambda: in_fretta(negozi.da_wallapop, 'id="__NEXT_DATA__">' * 4000))


class Risposta:
    def __init__(self, dati):
        self.dati, self.text, self.status_code, self.headers, self.url = dati, json.dumps(dati), 200, {}, "https://www.tiktok.com/@nina.prova/video/7300000000000000001"

    def json(self):
        return self.dati


for dati in ([], None, "testo", 5):
    async def da_fuori(*_a, _d=dati, **_k):
        return Risposta(_d)
    vero, link_video._scarica = link_video._scarica, da_fuori
    prova(f"tiktok, scheda strana ({dati!r}): risponde lo stesso", lambda: isinstance(asyncio.run(link_video.leggi_tiktok("https://www.tiktok.com/@nina.prova/video/7300000000000000001")), str))
    link_video._scarica = vero


class Cliente(httpx.AsyncClient):
    scritto = None

    async def post(self, *_a, **_k):
        return httpx.Response(200, json=Cliente.scritto, request=httpx.Request("POST", "https://prova.example"))


veri = httpx.AsyncClient, link_video.config.GOOGLE_API_KEY
httpx.AsyncClient, link_video.config.GOOGLE_API_KEY = Cliente, "finta"
for scritto in ({"candidates": [{"content": {"parts": [{"text": None}]}}]}, {"candidates": 5}, {"candidates": [{"content": None}]}, {"candidates": []}, []):
    Cliente.scritto = scritto
    prova(f"video, risposta strana {json.dumps(scritto)[:50]}: niente testo, nessun guasto", lambda: asyncio.run(link_video._chiedi([{"text": "x"}])) == "")
httpx.AsyncClient, link_video.config.GOOGLE_API_KEY = veri

# ------------------------------------------------------------------ 6. in una ricerca i video non si guardano
aperti = []


async def apre(url):
    aperti.append(url)
    return "Il museo apre alle nove. " * 20
vera, webpage.leggi_pagina = webpage.leggi_pagina, apre
for url in ("https://www.youtube.com/watch?v=abcdefghijk", "https://youtu.be/abcdefghijk", "https://www.tiktok.com/@nina.prova/video/7300000000000000001", "https://museo.example/orari"):
    asyncio.run(ricerca_profonda._leggi({"url": url}, "a che ora apre il museo?", 5))
webpage.leggi_pagina = vera
ver(aperti == ["https://museo.example/orari"], "una ricerca apre le pagine, non i video", aperti)

# ------------------------------------------------------------------ 9. «Cerco ora» e le domande su Jack
for frase in ("Fammi guardare sul sito. Un attimo.", "Lasciami verificare gli orari.", "Controllo se è aperto.", "Controllo sul sito."):
    ver(cerco_ora.dice(frase), f"promette di cercare: {frase}")
for frase in ("Controllo qualità: 5 punti su 5.", "Controllo inventario: ogni venerdì.", "Fammi vedere la foto.", "Fammi sapere se va bene."):
    ver(not cerco_ora.dice(frase), f"non promette niente: {frase}")
for frase in ("Jack conserva quello che gli scrivo?", "chi ha creato Jack?", "chi ti ha programmato, Jack?", "Jack salva le foto che mando?"):
    ver(parla_di_jack.di_lui(frase), f"parla di Jack: {frase}")
for frase in ("chi ha creato Jack Sparrow?", "Jack, chi ha inventato la radio?", "chi ha fatto il cavo jack?"):
    ver(not parla_di_jack.di_lui(frase), f"non parla di Jack: {frase}")

# ------------------------------------------------------------------ 12. un computer che non risponde non fa aspettare gli altri
adesso = datetime.datetime.now(datetime.timezone.utc)
scaduti = [{"id": f"{chi}{n}", "username": chi, "testo": f"promemoria {n}", "quando": (adesso - datetime.timedelta(seconds=n)).isoformat()} for n, chi in enumerate(("lento", "anna", "lento", "bruno"))]
quando, fatte, insieme, massimo = {}, [], {}, {}
da = time.monotonic()


def manda(utente, _titolo, corpo, **_k):
    insieme[utente] = insieme.get(utente, 0) + 1
    massimo[utente] = max(massimo.get(utente, 0), insieme[utente])
    if utente == "lento":
        time.sleep(0.6)
    insieme[utente] -= 1
    quando.setdefault(utente, []).append(time.monotonic() - da)
    return 0 if utente == "lento" else 1


veri = push.manda, promemoria.scaduti, promemoria.completa, promemoria.da_eseguire, main.quotidiano.promemoria_speciale, main.proattivo.segna_evento
push.manda, promemoria.scaduti, promemoria.completa, promemoria.da_eseguire = manda, lambda: list(scaduti), lambda p: fatte.append(p["id"]) or True, lambda p: ""
main.quotidiano.promemoria_speciale, main.proattivo.segna_evento = lambda p: None, lambda p: None
main._manda_promemoria_scaduti()
ver(max(quando["anna"] + quando["bruno"]) < 0.4, "la medicina di Anna non aspetta il computer di un altro", quando)
ver({u: len(t) for u, t in quando.items()} == {"lento": 2, "anna": 1, "bruno": 1} and sorted(fatte) == ["anna1", "bruno3"], "ognuna parte una volta sola, e chi non l'ha ricevuta resta in attesa", (quando, fatte))
ver(massimo == {"lento": 1, "anna": 1, "bruno": 1} and time.monotonic() - da > 1.1, "quelle di uno stesso utente in fila, e il giro finisce solo a lavoro finito: quello dopo non le riprende")
push.manda, promemoria.scaduti, promemoria.completa, promemoria.da_eseguire, main.quotidiano.promemoria_speciale, main.proattivo.segna_evento = veri

anello = asyncio.new_event_loop()
threading.Thread(target=anello.run_forever, daemon=True).start()
spediti = []


class Muto:
    async def send_text(self, testo):
        spediti.append(json.loads(testo))


async def collega():
    from app import pc_strumenti
    return collegamento_pc.registra("anna", "a" * 32, "Mac", "macOS", Muto(), versione=pc_strumenti.VERSIONE)


agente = asyncio.run_coroutine_threadsafe(collega(), anello).result(5)
collegamento_pc.ATTESA_AVVISO = 0.4
da = time.monotonic()
esiti = [collegamento_pc.avvisa("anna", "a" * 32, {"titolo": str(n)}) for n in range(4)]
ver(esiti == [""] * 4 and time.monotonic() - da < 0.9 and len(spediti) == 1, "un Mac che non risponde si aspetta una volta, non quattro", (esiti, time.monotonic() - da, len(spediti)))
agente.avvisi_dopo = 0
collegamento_pc.avvisa("anna", "a" * 32, {"titolo": "dopo"})
ver(len(spediti) == 2 and 0 < getattr(collegamento_pc, "PAUSA_AVVISI", 0) < main._INTERVALLO_PROMEMORIA_SECONDI, "e al giro dopo ci si riprova", len(spediti))

print("TUTTO OK" if not ko else f"{ko} non passate", f"({fatti - ko} su {fatti})")
sys.exit(1 if ko else 0)
