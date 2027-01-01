"""Email gia' scritta dal browser: la guida la chiede lo stesso? E alla cassa coi campi gia' pieni?"""
import asyncio, json, sys
import vero
from vero import PAGINE, Prova, G, disegnata, lancia
from sito_guida import scegli
from v2 import testa, chiudi
async def pieni(u, base):
    """email e password gia' scritte dal browser"""
    PAGINE["accedi"] = testa("Accedi - Verdolini") + """<h1>Accedi</h1><form onsubmit="return false"><label>Email<input type="email" autocomplete="email" value="anna@verdolini.it"></label><br><label>Password<input type="password" autocomplete="current-password" value="finta-12345"></label><br><button>Accedi</button></form></body></html>"""
    p = Prova(base)
    t = asyncio.create_task(p.guida(G.Richiesta("guida", "entrare nel mio account", se_aperta=True), "accedi", 15))
    await disegnata()
    await asyncio.sleep(1)
    await u.segui("accedi")
    await u.foto("foto-gia-pieno")
    pag = p.usati[0][1]["pagina"]
    print("   passo:", {k: v for k, v in p.g.per_il_pc(p.g.ora, 1).items() if k in ("testo", "perche", "nome", "avanti", "fallo", "fai")})
    print("   voci intere:", json.dumps(list(pag["voci"].values()), ensure_ascii=False)[:900])
    print("   pieno() secondo il server:", [(v["n"], G.pieno(v)) for v in pag["voci"].values()])
    await chiudi(t)
if __name__ == "__main__":
    asyncio.run(lancia([pieni]))
