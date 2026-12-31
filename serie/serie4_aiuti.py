from base import *
async def mostra(u, r, nome, dopo=1.6, **o):
    t = asyncio.create_task(jackA("guida", che="passo", numero=numero(r, nome), nome=nome, fai=o.pop("fai", "clicca"), testo=o.pop("testo", f"Clicca «{nome}»"), parole=o.pop("parole", PAROLE), tinta="#2563eb", secondi=o.pop("secondi", 5), **o))
    await asyncio.sleep(dopo)
    return t
async def rett(u, sel):
    return await u.js(f"(()=>{{const r=document.querySelector({json.dumps(sel)}).getBoundingClientRect();return [Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)]}})()")
async def misura(u, w, h, scala=1):
    await u.manda("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": scala, "mobile": False})
