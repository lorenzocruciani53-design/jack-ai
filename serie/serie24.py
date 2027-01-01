from serie23 import *
import base as B
async def bolletta(u, apri, porta):
    i = 6; vuole, pulsante, dice = CASI[i]
    await apri(f"da{i}.html", vedi=False)
    v = Vera(vuole, ai=[lambda m, q=pulsante: {"numero": next((int(r.split(".")[0]) for r in m[-1]["content"].split("\n") if q in r and r.split(".")[0].isdigit()), 0), "nome": q, "sicuro": True}] + [lambda m: {"numero": 0, "nome": "", "perche": "", "poi": [], "scrivi": "", "finito": True, "sicuro": True}] * 3)
    t = asyncio.create_task(v.parte(60))
    await quando(lambda: (pc_browser._MANI.get(f"m{MIA.get()}") or {}).get("guida"), 10)
    await asyncio.sleep(1.2)
    n = len(v.righe)
    await u.clicca(pulsante)
    await quando(lambda: t.done() or len(v.righe) > n, 10); await asyncio.sleep(.5)
    for q, che, a, x in v.registro:
        dico(che, {"a": {k: a[k] for k in a if k in ("numero", "nome", "testo", "fai", "perche")}, "r": {k: w for k, w in x.items() if k != "pagina"}, "capo": (x.get("pagina") or {}).get("capo")})
    dico("fatti", [(p.testo, p.cosa, p.url) for p in v.g.fatti]); dico("strada", v.g.strada and v.g.strada.nome); dico("righe", v.righe)
    t.cancel()
if __name__ == "__main__":
    corri({"bolletta": bolletta})
