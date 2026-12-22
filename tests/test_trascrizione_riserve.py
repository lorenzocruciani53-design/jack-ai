"""Capire la voce anche quando il primo servizio si blocca (22/12). Prima un errore di rete del primo servizio usciva
come errore 500 dopo fino a due minuti, senza provare le riserve; le riserve non avevano ne' il secondo tentativo in
italiano per le frasi corte ne' il filtro delle frasi inventate sul silenzio; i vocali allegati usavano un servizio
solo, e se era al limite Jack diceva che nell'audio «non ci sono parole». Niente rete: i servizi sono finti."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", MISTRAL_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", AMMINISTRATORI="")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import json
import subprocess
import tempfile
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from app import allegati, attachments, config, main, rotte_voce, users, voce

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


# ---------------------------------------------------------------- frasi inventate: solo se sono tutto il testo
inventata = attachments._solo_inventata
chk("«Grazie a tutti.» da solo e' inventato", inventata("Grazie a tutti."))
chk("ma «Grazie a tutti, ci vediamo domani alle 8» e' una frase vera", not inventata("Grazie a tutti, ci vediamo domani alle 8."))
chk("«Sottotitoli e revisione a cura di QTSS» e' inventato", inventata("Sottotitoli e revisione a cura di QTSS"))
chk("ma «Sottotitoli in italiano per il film di stasera» resta", not inventata("Sottotitoli in italiano per il film di stasera"))
chk("solo puntini: niente parole", inventata("...") and inventata("…") and inventata(" ¿? "))
chk("il suggerimento ripetuto dal modello si butta", inventata(attachments._SUGGERIMENTO_VOCE))
chk("«Grazie.» e «Ciao Jack!» detti davvero restano", not inventata("Grazie.") and not inventata("Ciao Jack!"))
chk("«Thanks for watching!» si butta", inventata("Thanks for watching!"))
chk("una frase in un'altra scrittura resta", not inventata("Привет, Джек"))

# ---------------------------------------------------------------- i pezzi senza voce, secondo il modello stesso
parlato = attachments._testo_parlato
MUTO = {"text": " Grazie.", "no_speech_prob": 0.92, "avg_logprob": -1.4}
VERO = {"text": " Apri WhatsApp", "no_speech_prob": 0.02, "avg_logprob": -0.2}
chk("tutto silenzio: niente testo", parlato({"text": "Grazie.", "segments": [MUTO]}) == "")
chk("un pezzo muto e uno vero: resta quello vero",
    parlato({"text": "Apri WhatsApp Grazie.", "segments": [VERO, MUTO]}) == "Apri WhatsApp")
chk("senza pezzi: il testo com'e'", parlato({"text": "Ciao Jack"}) == "Ciao Jack")
chk("voce poco sicura ma testo probabile: resta",
    parlato({"text": "Sì", "segments": [{"text": "Sì", "no_speech_prob": 0.7, "avg_logprob": -0.3}]}) == "Sì")
chk("dati strani dal servizio: nessun errore", parlato({"text": "Ok", "segments": [{"no_speech_prob": "x"}, None]}) in ("Ok", ""))


# ---------------------------------------------------------------- tre servizi finti, scelti dall'indirizzo
class Servizi:
    def __init__(self):
        self.richieste: list[tuple[str, dict]] = []
        self.groq = self.cloudflare = self.mistral = None  # funzione(richiesta) -> Response, o eccezione

    def __call__(self, r: httpx.Request) -> httpx.Response:
        host = r.url.host
        nome = "groq" if "groq" in host else "cloudflare" if "cloudflare" in host else "mistral"
        corpo = {}
        if nome == "cloudflare":
            corpo = json.loads(r.content)
        elif nome == "groq":
            testo = r.read().decode("latin-1")
            corpo = {"language": "it"} if 'name="language"\r\n\r\nit' in testo else {}
        self.richieste.append((nome, corpo | {"_attesa": r.extensions.get("timeout", {}).get("read")}))
        risposta = getattr(self, nome)
        if risposta is None:
            return httpx.Response(500, text="non previsto")
        return risposta(r, corpo)


SERVIZI = Servizi()
_Reale = httpx.AsyncClient
httpx.AsyncClient = lambda *a, **k: _Reale(*a, **{**k, "transport": httpx.MockTransport(SERVIZI)})


def rete_giu(r, corpo):
    raise httpx.ConnectError("rete giu'", request=r)


def bloccato(r, corpo):
    raise httpx.ReadTimeout("nessuna risposta", request=r)


def groq_dice(testo, lingua="it", segmenti=None):
    def f(r, corpo):
        d = {"text": testo, "language": lingua}
        if segmenti is not None:
            d["segments"] = segmenti
        return httpx.Response(200, json=d)
    return f


def cloudflare_dice(testo, lingua="it", in_italiano=None):
    def f(r, corpo):
        if in_italiano is not None and corpo.get("language") == "it":
            return httpx.Response(200, json={"result": {"text": in_italiano, "transcription_info": {"language": "it"}}})
        return httpx.Response(200, json={"result": {"text": testo, "transcription_info": {"language": lingua}}})
    return f


def prova(nome_servizi: dict, dati=b"x" * 2000, lingua="auto"):
    SERVIZI.richieste.clear()
    SERVIZI.groq, SERVIZI.cloudflare, SERVIZI.mistral = (nome_servizi.get(k) for k in ("groq", "cloudflare", "mistral"))
    attachments._CLIENT_TRASCRIZIONE = None
    async def corri():
        try:
            return await voce.trascrivi(dati, "voce.webm", lingua)
        except voce.VoceError as exc:
            return exc
    return asyncio.run(corri())


config.GROQ_API_KEY, config.CLOUDFLARE_ACCOUNT_ID, config.CLOUDFLARE_API_TOKEN, config.MISTRAL_API_KEY = "g", "c", "t", "m"

esito = prova({"groq": rete_giu, "cloudflare": cloudflare_dice("Apri WhatsApp")})
chk("primo servizio senza rete: capisce la riserva", esito == "Apri WhatsApp", esito)
chk("e senza provare il terzo", [n for n, _ in SERVIZI.richieste] == ["groq", "cloudflare"], SERVIZI.richieste)

esito = prova({"groq": bloccato, "cloudflare": cloudflare_dice("Ciao Jack")})
chk("primo servizio bloccato: si passa alla riserva", esito == "Ciao Jack", esito)
chk("e per una frase detta si aspetta poco, non due minuti",
    SERVIZI.richieste and SERVIZI.richieste[0][1]["_attesa"] <= 15, SERVIZI.richieste[:1])

esito = prova({"groq": groq_dice("Ciao Jack")}, dati=b"x" * 3_000_000)
chk("un audio lungo ha piu' tempo", SERVIZI.richieste[0][1]["_attesa"] > 60, SERVIZI.richieste[:1])

esito = prova({"groq": rete_giu, "cloudflare": cloudflare_dice("Hola Jack", "es", in_italiano="Ciao Jack")})
chk("la riserva capisce spagnolo su una frase corta: si rifa' in italiano", esito == "Ciao Jack", esito)
chk("con una richiesta in piu', in italiano",
    [c.get("language") for n, c in SERVIZI.richieste if n == "cloudflare"] == [None, "it"], SERVIZI.richieste)

esito = prova({"groq": rete_giu, "cloudflare": cloudflare_dice("Grazie a tutti.")})
chk("la frase inventata sul silenzio si butta anche se arriva dalla riserva", esito == "", esito)

esito = prova({"groq": rete_giu, "cloudflare": lambda r, c: httpx.Response(200, json=["strano"]),
               "mistral": lambda r, c: httpx.Response(200, json={"text": "Ciao Jack"})})
chk("una risposta strana della riserva non fa cadere niente", esito in ("", "Ciao Jack"), esito)

esito = prova({"groq": rete_giu, "cloudflare": rete_giu,
               "mistral": lambda r, c: httpx.Response(200, json={"text": "...", "language": "it"})})
chk("anche l'ultima riserva ha il filtro", esito == "", esito)

esito = prova({"groq": groq_dice("Grazie.", segmenti=[MUTO])})
chk("«Grazie.» inventato sul rumore (il modello dice che non parlava nessuno): niente", esito == "", esito)

esito = prova({"groq": groq_dice("Grazie.", segmenti=[{"text": "Grazie.", "no_speech_prob": 0.01, "avg_logprob": -0.1}])})
chk("«Grazie.» detto davvero: resta", esito == "Grazie.", esito)

esito = prova({"groq": rete_giu, "cloudflare": rete_giu, "mistral": rete_giu})
chk("tutti giu': un errore chiaro, non un crollo", isinstance(esito, voce.VoceError), repr(esito))


# ---------------------------------------------------------------- la rotta: mai un 500 muto, e i secondi tornano
resi = []
_rendi_vero = rotte_voce._rendi_voce
rotte_voce._rendi_voce = lambda user, **k: resi.append(k)
async def imprevisto(*a, **k):
    raise RuntimeError("qualcosa di inatteso")
_trascrivi_vero = voce.trascrivi
main.voce.trascrivi = imprevisto
users.registra("bea.riserve", "bea.riserve@example.com", "password-bea-1", confermata=True)
bea = TestClient(main.app, follow_redirects=False, raise_server_exceptions=False)
bea.post("/login", data={"username": "bea.riserve@example.com", "password": "password-bea-1"})
r = bea.post("/api/voce/trascrivi", files={"audio": ("voce.webm", b"\x1aE\xdf\xa3" + b"0" * 4000, "audio/webm")},
             data={"lingua": "auto"})
chk("un imprevisto: 503 con un messaggio, non un 500", r.status_code == 503 and "riprova" in r.json().get("error", ""),
    (r.status_code, r.text[:200]))
chk("e i secondi tornano a chi parlava", len(resi) == 1, resi)
main.voce.trascrivi = _trascrivi_vero
rotte_voce._rendi_voce = _rendi_vero


# ---------------------------------------------------------------- vocali allegati: le stesse riserve, note giuste
def lungo(esiti: list):
    """trascrivi_lungo con due pezzi gia' pronti (ffmpeg finto) e voce.trascrivi che risponde con `esiti`."""
    copia_run, copia_ffmpeg, copia_trascrivi = subprocess.run, attachments._ffmpeg_exe, voce.trascrivi
    subprocess.run = lambda *a, **k: None
    attachments._ffmpeg_exe = lambda: "ffmpeg"
    coda = list(esiti)
    async def finta(dati, nome="voce.webm", lingua="auto"):
        e = coda.pop(0)
        if isinstance(e, Exception):
            raise e
        return e
    voce.trascrivi = finta
    try:
        with tempfile.TemporaryDirectory() as cartella:
            for i in range(len(esiti)):
                (Path(cartella) / f"pezzo{i:03d}.mp3").write_bytes(b"x" * 3000)
            return asyncio.run(attachments.trascrivi_lungo("audio.ogg", 1200, cartella))
    finally:
        subprocess.run, attachments._ffmpeg_exe, voce.trascrivi = copia_run, copia_ffmpeg, copia_trascrivi


testo, nota = lungo([voce.VoceError("al limite"), "mai"])
chk("vocale non ascoltato: nessun testo e la nota giusta", testo is None and nota == attachments.NOTA_NON_ASCOLTATO, (testo, nota))
testo, nota = lungo(["Prima parte", voce.VoceError("al limite")])
chk("a meta': tiene la prima parte e lo dice", testo and "Prima parte" in testo and "primi 10 minuti" in nota, (testo, nota))
testo, nota = lungo(["Tutto", "bene"])
chk("tutto bene: due pezzi con i tempi", testo and "[0:00]" in testo and "bene" in testo and not nota, (testo, nota))

config.GROQ_API_KEY = config.CLOUDFLARE_ACCOUNT_ID = config.CLOUDFLARE_API_TOKEN = ""
config.MISTRAL_API_KEY = "m"
chk("basta una riserva per ascoltare i vocali allegati", voce.trascrizione_attiva())
config.MISTRAL_API_KEY = ""
chk("senza nessun servizio no", not voce.trascrizione_attiva())

sorgente = (RADICE / "app" / "allegati.py").read_text(encoding="utf-8")
chk("Jack non dice «non ci sono parole» quando non e' riuscito ad ascoltare",
    "attachments.NOTA_NON_ASCOLTATO in nota" in sorgente)

# ---------------------------------------------------------------- «Rigenera» non ritrascrive, e i suoni si ascoltano giusti
from app import media, piani, suoni  # noqa: E402

chiamate = {"trascrivi": 0, "suoni": 0}
VOCALE = {"nome": "vocale.ogg", "tipo": "audio/ogg", "url": "/media/vocale1.ogg", "dati": None, "chiave": None, "peso": 9000}


def leggi_con(salvato, trascrizione=(None, ""), domanda=""):
    copie = (media.leggi_testo, piani.regole_allegati, allegati._ricevi, allegati._sorgente_media, attachments.durata,
             attachments.trascrivi_lungo, suoni.descrivi, media.archivio_attivo)
    media.leggi_testo = lambda url: salvato
    media.archivio_attivo = lambda: False
    piani.regole_allegati = lambda user, archivio: ("gratis", {"per_messaggio": 5, "leggi_subito": 60000,
                                                               "audio_minuti": 10, "video_minuti": 1})
    async def ricevi(*a, **k):
        return [dict(VOCALE)], 0
    async def sorgente(v, cartella):
        return "vocale.ogg"
    async def trascrivi(*a, **k):
        chiamate["trascrivi"] += 1
        return trascrizione
    async def descrivi(*a, **k):
        chiamate["suoni"] += 1
        return "Il ronzio di una lavatrice."
    allegati._ricevi, allegati._sorgente_media = ricevi, sorgente
    attachments.durata = lambda sorgente: 20.0
    attachments.trascrivi_lungo, suoni.descrivi = trascrivi, descrivi
    chiamate.update(trascrivi=0, suoni=0)
    try:
        return asyncio.run(allegati.leggi("bea.riserve", [], [{"url": VOCALE["url"], "nome": VOCALE["nome"]}],
                                          domanda=domanda))
    finally:
        (media.leggi_testo, piani.regole_allegati, allegati._ricevi, allegati._sorgente_media, attachments.durata,
         attachments.trascrivi_lungo, suoni.descrivi, media.archivio_attivo) = copie


config.GOOGLE_API_KEY = "chiave-finta"  # l'ascolto dei suoni e' acceso
letti = leggi_con("Ciao Marco, ci vediamo alle 8.")
chk("«Rigenera» su un vocale gia' trascritto: niente seconda trascrizione", chiamate["trascrivi"] == 0, chiamate)
chk("e Jack ha lo stesso il testo", any("ci vediamo alle 8" in p for p in letti.pezzi), letti.pezzi)
chk("senza ascoltare i suoni se non li chiedi", chiamate["suoni"] == 0, chiamate)
letti = leggi_con("Ciao Marco.", domanda="che rumore si sente dietro?")
chk("ma se la domanda nuova parla di rumori, li ascolta", chiamate["suoni"] == 1 and chiamate["trascrivi"] == 0, chiamate)
letti = leggi_con(None, (None, attachments.NOTA_NON_ASCOLTATO))
chk("vocale non ascoltato: Jack non dice che e' muto", not any("non ci sono parole" in p for p in letti.pezzi)
    and any("al limite" in p for p in letti.pezzi), letti.pezzi)
chk("e non si ascoltano i suoni alla cieca", chiamate["suoni"] == 0, chiamate)
letti = leggi_con(None, (None, ""))
chk("audio senza parole (una lavatrice): si ascoltano i suoni", chiamate["suoni"] == 1, chiamate)
letti = leggi_con(None, ("Ok grazie, a dopo, ci sentiamo stasera per la cena con tutti quanti", ""))
chk("vocale con parole: niente ascolto in piu'", chiamate["suoni"] == 0, chiamate)
config.GOOGLE_API_KEY = ""

httpx.AsyncClient = _Reale
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
