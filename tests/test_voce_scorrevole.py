"""Voce senza attese inutili (22/12): la connessione con le voci di Google si apre una volta e si riusa frase dopo
frase; se Google l'aveva chiusa dopo una pausa si riprova subito con una nuova (prima si passava alla voce di riserva
per mezzo minuto); mentre si trascrive quello che hai detto la connessione si apre in anticipo, senza toccare la
quota. Niente rete: Google e' finto (httpx.MockTransport)."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", MISTRAL_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", AMMINISTRATORI="")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import base64

import httpx
from fastapi.testclient import TestClient

from app import attachments, config, main, users, voce

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


PCM = b"\x00\x01" * 2400  # un decimo di secondo a 24 kHz
RISPOSTA_AUDIO = {"candidates": [{"content": {"parts": [{"inlineData": {
    "mimeType": "audio/L16;codec=pcm;rate=24000", "data": base64.b64encode(PCM).decode()}}]}}]}


def google_finto(gestore):
    """Mette al posto della connessione vera una che risponde con `gestore` (nel ciclo che gira adesso)."""
    voce._CLIENT_VOCE = (asyncio.get_running_loop(), httpx.AsyncClient(transport=httpx.MockTransport(gestore)))


# ---------------------------------------------------------------- senza chiave non si chiama nessuno
async def senza_chiave():
    config.GOOGLE_API_KEY = ""
    chiamate = []
    google_finto(lambda r: chiamate.append(r) or httpx.Response(200, json=RISPOSTA_AUDIO))
    audio = await voce._parla_gemini("Ciao", "gemini-Sulafat")
    await voce.scalda()
    return audio, chiamate
audio, chiamate = asyncio.run(senza_chiave())
chk("senza chiave: nessuna voce di Google e nessuna richiesta", audio is None and not chiamate, chiamate)

config.GOOGLE_API_KEY = "chiave-finta-di-prova"


# ---------------------------------------------------------------- una connessione sola, riusata
async def due_frasi():
    voce._gemini_fermo_fino = 0.0
    chiamate = []
    google_finto(lambda r: chiamate.append(r) or httpx.Response(200, json=RISPOSTA_AUDIO))
    primo = voce._client_voce()
    a = await voce._parla_gemini("Prima frase.", "gemini-Sulafat")
    b = await voce._parla_gemini("Seconda frase.", "gemini-Kore")
    return primo, voce._client_voce(), a, b, chiamate
primo, dopo, a, b, chiamate = asyncio.run(due_frasi())
chk("due frasi: la stessa connessione", primo is dopo)
chk("e due wav veri", a[:4] == b"RIFF" and b[:4] == b"RIFF" and len(chiamate) == 2, (a[:4], len(chiamate)))
chk("con la voce giusta", b'"voiceName":"Kore"' in chiamate[1].content.replace(b" ", b""), chiamate[1].content[:300])
chk("e la chiave nell'intestazione, mai nell'indirizzo", chiamate[0].headers.get("x-goog-api-key") == "chiave-finta-di-prova"
    and "key=" not in str(chiamate[0].url), str(chiamate[0].url))


async def chiusa_e_riaperta():
    vecchio = voce._client_voce()
    await vecchio.aclose()
    return vecchio, voce._client_voce()
vecchio, nuovo = asyncio.run(chiusa_e_riaperta())
chk("se la connessione e' chiusa (o il ciclo e' un altro) se ne apre una nuova", vecchio is not nuovo and not nuovo.is_closed)
chk("e resta aperta piu' di quanto passa tra due risposte", nuovo._transport._pool._keepalive_expiry >= 60,
    getattr(nuovo._transport._pool, "_keepalive_expiry", None))


# ---------------------------------------------------------------- Google aveva chiuso la connessione: si riprova
async def connessione_vecchia():
    voce._gemini_fermo_fino = 0.0
    giri = []
    def gestore(r):
        giri.append(r)
        if len(giri) == 1:
            raise httpx.RemoteProtocolError("Server disconnected without sending a response.", request=r)
        return httpx.Response(200, json=RISPOSTA_AUDIO)
    google_finto(gestore)
    return await voce._parla_gemini("Eccomi.", "gemini-Sulafat"), giri
audio, giri = asyncio.run(connessione_vecchia())
chk("connessione chiusa da Google: si riprova subito e Jack parla con la sua voce", audio and audio[:4] == b"RIFF"
    and len(giri) == 2, len(giri))
chk("e non si passa alla voce di riserva", voce._gemini_fermo_fino == 0.0, voce._gemini_fermo_fino)


async def rete_giu():
    voce._gemini_fermo_fino = 0.0
    giri = []
    def gestore(r):
        giri.append(r)
        raise httpx.ConnectTimeout("lento", request=r)
    google_finto(gestore)
    return await voce._parla_gemini("Eccomi.", "gemini-Sulafat"), giri
audio, giri = asyncio.run(rete_giu())
chk("Google irraggiungibile: niente secondo tentativo che fa aspettare", audio is None and len(giri) == 1, len(giri))
chk("e per mezzo minuto parla la riserva, come prima", voce._gemini_fermo_fino > 0)


async def testo_lungo_lento():
    voce._gemini_fermo_fino = 0.0
    attese = []
    def gestore(r):
        attese.append(r.extensions.get("timeout", {}).get("read"))
        raise httpx.ReadTimeout("troppo lungo", request=r)
    google_finto(gestore)
    audio = await voce._parla_gemini("Una frase da leggere. " * 60, "gemini-Sulafat")
    return audio, attese, voce._gemini_fermo_fino
audio, attese, fermo = asyncio.run(testo_lungo_lento())
chk("un testo lungo ha piu' tempo per prepararsi", attese and attese[0] > 12, attese)
chk("ma con un tetto (mai un'attesa infinita)", attese and attese[0] <= 90, attese)
chk("e se non ce la fa, la riserva vale solo per lui: le voci non si fermano per tutti", audio is None and fermo == 0.0,
    (audio, fermo))


async def frase_corta_lenta():
    voce._gemini_fermo_fino = 0.0
    attese = []
    def gestore(r):
        attese.append(r.extensions.get("timeout", {}).get("read"))
        raise httpx.ReadTimeout("lento", request=r)
    google_finto(gestore)
    audio = await voce._parla_gemini("Ciao!", "gemini-Sulafat")
    return audio, attese, voce._gemini_fermo_fino
audio, attese, fermo = asyncio.run(frase_corta_lenta())
chk("una frase corta ha i 12 secondi di sempre", attese == [12.1] or (attese and 12 <= attese[0] < 13), attese)
chk("e se Google non risponde nemmeno a quella, si passa alla riserva per mezzo minuto", audio is None and fermo > 0)
voce._gemini_fermo_fino = 0.0


async def due_volte_chiusa():
    voce._gemini_fermo_fino = 0.0
    giri = []
    def gestore(r):
        giri.append(r)
        raise httpx.RemoteProtocolError("chiusa", request=r)
    google_finto(gestore)
    return await voce._parla_gemini("Eccomi.", "gemini-Sulafat"), giri
audio, giri = asyncio.run(due_volte_chiusa())
chk("chiusa anche la seconda volta: riserva, senza un terzo giro", audio is None and len(giri) == 2, len(giri))


# ---------------------------------------------------------------- aprire la connessione prima, gratis
async def scaldata():
    voce._gemini_fermo_fino = 0.0
    chiamate = []
    google_finto(lambda r: chiamate.append(r) or httpx.Response(404, text="Not Found"))
    await voce.scalda()
    return chiamate
chiamate = asyncio.run(scaldata())
chk("scalda: una sola richiesta, alla radice del server", len(chiamate) == 1 and chiamate[0].method == "GET"
    and chiamate[0].url.path == "/", [str(c.url) for c in chiamate])
chk("senza chiave e senza chiedere voci (non conta sulla quota)", chiamate and "x-goog-api-key" not in chiamate[0].headers
    and b"generateContent" not in chiamate[0].content)


async def scalda_con_google_fermo():
    voce._gemini_fermo_fino = 10 ** 12
    chiamate = []
    google_finto(lambda r: chiamate.append(r) or httpx.Response(404))
    await voce.scalda()
    voce._gemini_fermo_fino = 0.0
    return chiamate
chk("con le voci ferme (quota finita) non si scalda niente", not asyncio.run(scalda_con_google_fermo()))


async def scalda_senza_rete():
    voce._gemini_fermo_fino = 0.0
    def gestore(r):
        raise httpx.ConnectError("niente rete", request=r)
    google_finto(gestore)
    await voce.scalda()  # non deve sollevare niente
    return voce._gemini_fermo_fino
chk("scalda senza rete: nessun errore e nessuna pausa delle voci", asyncio.run(scalda_senza_rete()) == 0.0)


# ---------------------------------------------------------------- anche la trascrizione resta aperta
async def trascrizione_aperta():
    attachments._CLIENT_TRASCRIZIONE = None
    return attachments._client_trascrizione()
cl = asyncio.run(trascrizione_aperta())
chk("la connessione delle trascrizioni resta aperta tra una frase e l'altra",
    cl._transport._pool._keepalive_expiry >= 60, cl._transport._pool._keepalive_expiry)


# ---------------------------------------------------------------- /api/voce/trascrivi scalda la voce dopo aver capito
scaldate = []
async def finta_scalda():
    scaldate.append(1)
async def finta_trascrivi(dati, nome="voce.webm", lingua="auto"):
    return "" if dati.endswith(b"zitto") else "ciao Jack"
main.voce.scalda = finta_scalda
main.voce.trascrivi = finta_trascrivi
users.registra("ada.scorre", "ada.scorre@example.com", "password-ada-1", confermata=True)
ada = TestClient(main.app, follow_redirects=False)
ada.post("/login", data={"username": "ada.scorre@example.com", "password": "password-ada-1"})
AUDIO = b"\x1aE\xdf\xa3" + b"0" * 400
r = ada.post("/api/voce/trascrivi", files={"audio": ("voce.webm", AUDIO, "audio/webm")}, data={"lingua": "auto"})
chk("trascrive come prima", r.status_code == 200 and r.json().get("testo") == "ciao Jack", (r.status_code, r.text[:200]))
chk("e intanto apre la connessione della voce, una volta", len(scaldate) == 1, scaldate)
ada.post("/api/voce/trascrivi", files={"audio": ("voce.webm", AUDIO, "audio/webm")}, data={"lingua": "auto", "richiamo": "1"})
chk("«Ehi Jack» che ascolta in sottofondo non scalda niente", len(scaldate) == 1, scaldate)
ada.post("/api/voce/trascrivi", files={"audio": ("voce.webm", AUDIO + b"zitto", "audio/webm")}, data={"lingua": "auto"})
chk("se non hai detto niente, niente", len(scaldate) == 1, scaldate)

# --- un elenco letto ad alta voce: una pausa tra una voce e l'altra (prima «latte uova pane», tutto attaccato)
for scritto, detto, nome in (
        ("Ti servono:\n- latte\n- uova\n- pane\n\nPoi vai alla cassa.", "Ti servono: latte, uova, pane. Poi vai alla cassa.",
         "voci corte: una virgola, e un punto all'ultima"),
        ("1. Mescola la farina con le uova finché diventa liscio\n2. Inforna a 180 gradi",
         "1. Mescola la farina con le uova finché diventa liscio. 2. Inforna a 180 gradi.", "un passaggio lungo: un punto"),
        ("- **Latte**\n- *Uova*", "Latte, Uova.", "la virgola prima degli asterischi"),
        ("- latte;\n- uova.", "latte; uova.", "una voce gia' chiusa resta com'e'"),
        ("Prima\n\n* * *\n\nDopo", "Prima Dopo", "una riga di separazione non diventa una voce"),
        ("Frutta:\n- mele\n  - rosse\n  - verdi\n- pere", "Frutta: mele, rosse, verdi, pere.", "un elenco dentro l'altro")):
    chk(f"elenco a voce: {nome}", voce.testo_parlabile(scritto) == detto, voce.testo_parlabile(scritto))

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
