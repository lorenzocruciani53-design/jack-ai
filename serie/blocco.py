"""Dove si ferma la pagina? Rifa' «spia»; se la pagina non risponde piu', chiede al browser che cosa sta eseguendo."""
from base import *
import serie1  # le pagine
import time


async def spia(u, apri, porta):
    r = await apri("spia.html")
    voci = {**r["pagina"]["voci"]}
    n = next((k for k, v in voci.items() if v["n"] == "Scarica il manuale"), None) or next(k for k, v in r["pagina"]["lontane"].items() if v["n"] == "Scarica il manuale")
    for fai in ("clicca", "guarda", "clicca", "guarda"):
        x = await jackA("guida", che="passo", numero=int(n), nome="Scarica il manuale", fai=fai, testo="Clicca «Scarica il manuale»", parole=PAROLE, tinta="#2563eb", secondi=5)
        dico(f"fai={fai}", {k: x.get(k) for k in ("esito", "n", "cambi", "vuoto", "ok", "errore")})
        t = time.time()
        r = await jackA("guida", che="vedi")
        dico("vedi", [r.get("ok"), str(r.get("errore"))[:200], round(time.time() - t, 1)])
        t = time.time()
        try:
            await asyncio.wait_for(u.js("scrollTo(0,0)"), 6)
            dico("la pagina risponde in", round(time.time() - t, 2))
        except asyncio.TimeoutError:
            dico("LA PAGINA NON RISPONDE")
            await u.manda("Debugger.enable", {})
            visti = []
            u.fili = visti
            await u.manda("Debugger.pause", {})
            await asyncio.sleep(1.5)
            for e in getattr(u.filo, "eventi", [])[-30:]:
                if e.get("method") == "Debugger.paused":
                    for f in e["params"]["callFrames"][:8]:
                        dico("  ", [f["functionName"], f["location"]["lineNumber"], f["location"]["columnNumber"]])
            return
        await asyncio.sleep(.5)

if __name__ == "__main__":
    import base
    asyncio.run(base.tutto({"spia": spia}, sys.argv[1:])) if hasattr(base, "tutto") else None
