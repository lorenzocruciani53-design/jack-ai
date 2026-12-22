"""Quando il servizio del significato ha finito la quota, Jack non lo richiama a ogni messaggio: risponde subito senza (22/12/2026)."""
import asyncio
import os
import sys
import tempfile
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SECRET_KEY="t", CLOUDFLARE_ACCOUNT_ID="finto", CLOUDFLARE_API_TOKEN="finto", SUPABASE_URL="", SUPABASE_KEY="",
                  JACK_DATI_LOCALI=tempfile.mkdtemp())
import httpx  # noqa: E402

from app import memoria_semantica as mem, quote_ai  # noqa: E402

ok = True


def ver(nome, condizione, extra=""):
    global ok
    ok &= bool(condizione)
    print(("OK   " if condizione else "FAIL ") + nome, "" if condizione else str(extra)[:300])


chiamate, risposta, _Vero = [], [200, ""], httpx.AsyncClient


def servizio(richiesta: httpx.Request) -> httpx.Response:
    chiamate.append(str(richiesta.url))
    stato, testo = risposta
    return httpx.Response(200, json={"result": {"data": [[3.0, 4.0]]}}) if stato == 200 else httpx.Response(stato, text=testo)


mem.httpx.AsyncClient = lambda **k: _Vero(**{**k, "transport": httpx.MockTransport(servizio)})


def chiedi(testo: str):
    return asyncio.run(mem.vettori([testo], 1.5))


ver("il vettore arriva, normalizzato", [round(x, 2) for x in chiedi("uno")[0]] == [0.6, 0.8])
risposta[:] = [500, "errore"]
ver("un errore del server: senza vettore", chiedi("due") is None)
risposta[:] = [200, ""]
ver("...ma al messaggio dopo si riprova", chiedi("tre") is not None and len(chiamate) == 3, chiamate)
risposta[:] = [429, "you have used up your daily free allocation of 10,000 neurons"]
ver("quota del giorno finita: senza vettore", chiedi("quattro") is None and len(chiamate) == 4)
ver("...e non si chiama piu'", chiedi("cinque") is None and len(chiamate) == 4, chiamate)
ver("...neanche le AI dello stesso servizio", not quote_ai.disponibile("cloudflare", "@cf/google/gemma-4-26b-a4b-it"))
ver("quello che si sa gia' resta", chiedi("uno") is not None and len(chiamate) == 4)
quote_ai.azzera()
risposta[:] = [200, ""]
ver("passata la mezzanotte si ricomincia", chiedi("cinque") is not None and len(chiamate) == 5)
risposta[:] = [429, "Too Many Requests"]
ver("troppe richieste insieme: riposa solo lui", chiedi("sei") is None and chiedi("sette") is None and len(chiamate) == 6
    and quote_ai.disponibile("cloudflare", "@cf/google/gemma-4-26b-a4b-it"))
quote_ai.azzera()
sys.exit(0 if ok else 1)
