"""La guida intera (app/guida.py vero) attaccata al PC finto: chi sceglie quando il codice non sa e' un'AI finta."""
from base import *
import asyncio, json, time
from app import guida as G
from app import lingue


class Vera:
    def __init__(self, obiettivo, ai=None, attesa_ai=0.3, sue="", modo="guida"):
        self.registro, self.righe, self.domande_ai = [], [], []
        self.risposte = list(ai or [])
        self.attesa_ai = attesa_ai
        self.r = G.Richiesta(modo, obiettivo)

    async def usa(self, che, **a):
        t = time.time()
        x = await jackA("guida", che=che, **a)
        self.registro.append((round(t, 2), che, a, x))
        return x

    async def ai(self, messaggi):
        self.domande_ai.append(messaggi[-1]["content"])
        await asyncio.sleep(self.attesa_ai)
        r = self.risposte.pop(0) if self.risposte else {"numero": 0}
        return json.dumps(r(messaggi) if callable(r) else r, ensure_ascii=False)

    async def niente(self, *a, **k):
        return "no"

    async def parte(self, tempo=90):
        mani = G.Mani(self.usa, self.niente, self.niente, self.ai, self.righe.append)
        visto = await self.usa("vedi", parole_utili=G.parole_utili(self.r.obiettivo))
        self.g = G.Guida(mani, self.r, "it", ("prova", "c"), gia_vista=visto.get("pagina"))
        self.fine = await asyncio.wait_for(self.g.fai(), tempo)
        return self.fine

    def passi(self):
        """I passi mostrati: (testo, sotto, nome, esito, vuoto)."""
        return [(a.get("testo"), a.get("perche"), a.get("nome"), x.get("esito"), x.get("vuoto")) for _t, che, a, x in self.registro if che == "passo"]


async def quando(cosa, secondi=20):
    fine = time.time() + secondi
    while time.time() < fine:
        if cosa():
            return True
        await asyncio.sleep(.05)
    return False


def in_vista(testo):
    """E' il passo che si vede adesso?"""
    m = pc_browser._MANI.get(f"m{MIA.get()}") or {}
    q = m.get("guida")
    return bool(q and testo in str((q.get("a") or {}).get("testo") or ""))
