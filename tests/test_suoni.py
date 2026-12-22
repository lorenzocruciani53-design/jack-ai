import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GOOGLE_API_KEY="")  # Niente servizi veri nelle prove
"""Jack ascolta i suoni: quando serve, conversione dell'audio, richiesta a Gemini (finto) e testo per Jack."""
import asyncio, base64, io, json, math, pathlib, struct, sys, wave
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import httpx
from app import config, suoni
ok = lambda cond, m: print(("OK  " if cond else "FAIL"), m) or (cond or sys.exit(1))

ok(not suoni.serve_ascoltare("che rumore è questo?", ""), "senza chiave di Gemini non ascolta (e non si rompe)")
config.GOOGLE_API_KEY = "chiave-finta"
ok(suoni.serve_ascoltare("senti che rumore fa la moto quando accelero"), "domanda su un rumore: ascolta")
ok(suoni.serve_ascoltare("cosa si è rotto nella lavatrice?"), "domanda su un guasto: ascolta")
ok(suoni.serve_ascoltare("", ""), "audio senza parole: ascolta")
ok(not suoni.serve_ascoltare("riassumi", "oggi alla riunione abbiamo deciso di spostare la consegna a venerdì"), "messaggio vocale con parole: niente ascolto")
ok(not suoni.serve_ascoltare("cosa vedi in questo video?"), "video senza domande sui suoni: niente ascolto")
ok(not suoni.serve_ascoltare("", "Ok grazie, a dopo", 2), "vocale breve con parole: niente ascolto in piu'")
ok(suoni.serve_ascoltare("", "Grazie.", 20), "venti secondi di rumore con una parola inventata: ascolta")
ok(not suoni.serve_ascoltare("", None), "audio che non si e' potuto trascrivere: niente ascolto alla cieca")

# Un secondo di «motore»: 110 Hz con un colpo ogni tanto.
buf = io.BytesIO()
with wave.open(buf, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
    w.writeframes(b"".join(struct.pack("<h", int(9000 * math.sin(2 * math.pi * 110 * i / 16000) + (12000 if i % 4000 < 80 else 0)) // 2)
                           for i in range(16000)))
VISTO = []


def gemini(req: httpx.Request) -> httpx.Response:
    corpo = json.loads(req.content)
    VISTO.append((req.url, req.headers.get("x-goog-api-key"), corpo))
    return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "Ticchettio regolare che segue i giri: "}, {"text": "punterie (media)."}]}}]})


suoni.TRASPORTO = httpx.MockTransport(gemini)
testo = asyncio.run(suoni.descrivi(buf.getvalue(), "che rumore fa il motore?"))
ok(testo == "Ticchettio regolare che segue i giri: punterie (media).", "la descrizione torna intera")
url, chiave, corpo = VISTO[-1]
parti = corpo["contents"][0]["parts"]
audio = base64.b64decode(parti[1]["inline_data"]["data"])
ok("gemini-flash-latest:generateContent" in str(url) and "key=" not in str(url) and chiave == "chiave-finta",
   "Gemini con la chiave nell'intestazione (mai nell'indirizzo)")
ok(parti[1]["inline_data"]["mime_type"] == "audio/mp3" and (audio[:3] == b"ID3" or audio[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2")),
   "l'audio arriva convertito in mp3")
ok("che rumore fa il motore?" in parti[0]["text"] and "cause probabili" in parti[0]["text"], "la domanda e le istruzioni da tecnico")
blocco = suoni.per_jack("rumore.webm", testo)
ok("ASCOLTATO" in blocco and "probabile" in blocco and "sicurezza" in blocco, "per Jack: diagnosi probabile e attenzione alla sicurezza")

suoni.TRASPORTO = httpx.MockTransport(lambda req: httpx.Response(429, json={"error": "quota"}))
ok(asyncio.run(suoni.descrivi(buf.getvalue(), "rumore?")) == "", "quota finita: niente ascolto, nessun errore")
ok(asyncio.run(suoni.descrivi(b"non e' audio", "rumore?")) == "", "file non audio: niente ascolto, nessun errore")
print("tutto ok")
