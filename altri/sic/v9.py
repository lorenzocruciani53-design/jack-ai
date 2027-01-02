"""Ha gia' riempito quasi tutto il modulo e chiede dove cliccare: da dove riparte la guida?"""
import asyncio, json, sys
import vero
from vero import PAGINE, Prova, G, disegnata, lancia
from sito_guida import scegli
from v2 import testa, chiudi
async def modulo(u, base):
    """iscrizione: nome, cognome, email e telefono gia' scritti, manca solo la password"""
    PAGINE["iscriviti"] = testa("Crea un account - Verdolini") + """<h1>Crea un account</h1><form onsubmit="return false"><label>Nome<input required value="Anna"></label><br><label>Cognome<input required value="Verdolini"></label><br><label>Email<input type="email" required value="anna@verdolini.it"></label><br><label>Telefono<input type="tel" required value="0801234567"></label><br><label>Password<input type="password" required autocomplete="new-password"></label><br><button>Crea account</button></form></body></html>"""
    p = Prova(base)
    r = G.chiede("dove clicco per iscrivermi?")
    print("   richiesta:", r and (r.modo, r.obiettivo))
    from dataclasses import replace
    t = asyncio.create_task(p.guida(replace(r, se_aperta=True), "iscriviti", 25))
    await disegnata()
    await asyncio.sleep(1)
    await u.segui("iscriviti")
    await u.foto("foto-modulo-pieno")
    print("   prima nuvoletta:", p.g.ora.testo, "|", p.g.ora.perche, "| passi preparati:", [(x.testo, x.nome) for x in getattr(p.g, "coda", None) or []])
    print("   secondo il server sono pieni:", [(v["n"], G.pieno(v)) for v in p.g.vista.voci.values()])
    await chiudi(t)
if __name__ == "__main__":
    asyncio.run(lancia([modulo]))
