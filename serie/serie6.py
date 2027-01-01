"""Quanto costa: la pagina da 20.000 elementi, e il processore quando il riquadro sta fermo."""
from vera import *
from serie4_aiuti import *
STILE = "body{margin:0;font:14px/1.4 Arial;padding:24px}button,a.b{padding:6px 12px;font:14px Arial}td{padding:4px 10px;border-bottom:1px solid #ddd}"
def tabella(n):
    return "<table>" + "".join(f'<tr><td><span>{i}</span></td><td><b>Cliente {i}</b> <i>via dei Tigli {i}</i></td><td><a href="/c/{i}">Scheda {i}</a></td><td><button>Modifica {i}</button></td></tr>' for i in range(n)) + "</table>"
PAGINE["piccola.html"] = pagina("Piccola", STILE, '<h1>Piccola</h1><button id="b">Avanti tutta</button><p id="t"></p>', 'b.onclick=()=>{t.textContent="fatto davvero"}')
PAGINE["grande.html"] = pagina("Grande", STILE, '<h1>Grande</h1><button id="b">Avanti tutta</button><p id="t"></p>' + tabella(2000), 'b.onclick=()=>{t.textContent="fatto davvero"}')


async def tempi(u):
    d = {x["name"]: x["value"] for x in (await u.manda("Performance.getMetrics"))["metrics"]}
    p = (await u.filo.manda("SystemInfo.getProcessInfo"))["processInfo"]
    return {"compito": d["TaskDuration"], "script": d["ScriptDuration"], "stile": d["RecalcStyleDuration"], "misure": d["LayoutDuration"], "nodi": d["Nodes"], "tutti": sum(x["cpuTime"] for x in p), "gpu": sum(x["cpuTime"] for x in p if x["type"] == "GPU"), "memoria": d["JSHeapUsedSize"] / 1e6}


async def fermo(u, che, secondi=10):
    a = await tempi(u); t = time.time()
    await asyncio.sleep(secondi)
    b = await tempi(u); dt = time.time() - t
    dico(che, " ".join(f"{k} {100 * (b[k] - a[k]) / dt:.2f}%" for k in ("compito", "script", "stile", "misure", "tutti", "gpu")) + f" · nodi {b['nodi']:.0f} · memoria {b['memoria']:.1f} MB")
    return {k: 100 * (b[k] - a[k]) / dt for k in a}


async def costo(u, apri, porta):
    for nome in ("piccola", "grande"):
        t = time.time()
        await apri(nome + ".html", vedi=False)
        dico(f"{nome}: aprire", f"{time.time()-t:.1f}s")
        await u.manda("Performance.enable")
        dico("elementi", await u.js("document.querySelectorAll('*').length"))
        await asyncio.sleep(2)
        zero = await fermo(u, f"{nome}, senza guida")
        for i in range(2):
            t = time.time(); r = await jackA("guida", che="vedi"); dico(f"vedi n.{i+1}", f"{time.time()-t:.2f}s")
        m = pc_browser._MANI[f"m{MIA.get()}"]
        t = time.time(); await asyncio.to_thread(pc_browser._leggi_pagina, m); dico("una lettura sola (_leggi_pagina)", f"{time.time()-t:.2f}s")
        await fermo(u, f"{nome}, dopo «vedi»")
        t = time.time()
        k = asyncio.create_task(jackA("guida", che="passo", numero=numero(r, "Avanti tutta"), nome="Avanti tutta", fai="clicca", testo="Clicca «Avanti tutta»", parole=PAROLE, tinta="#2563eb", secondi=45))
        while not m.get("guida"):
            await asyncio.sleep(.02)
        dico("dal comando al disegno", f"{time.time()-t:.2f}s")
        await asyncio.sleep(6)
        q = await fermo(u, f"{nome}, passo fermo", 18)
        t = time.time()
        await u.clicca("Avanti tutta")
        x = await k
        dico("dal clic alla risposta", f"{time.time()-t:.2f}s {x.get('cambi')}")
        await jackA("guida", che="attesa", testo="Guardo la pagina…")
        await asyncio.sleep(1)
        await fermo(u, f"{nome}, «Guardo la pagina…»")
        r = await jackA("guida", che="vedi")
        k = asyncio.create_task(jackA("guida", che="passo", numero=numero(r, "Avanti tutta"), nome="Avanti tutta", fai="clicca", testo="Clicca «Avanti tutta»", parole=PAROLE, tinta="#2563eb", secondi=30))
        await asyncio.sleep(8)
        await fermo(u, f"{nome}, passo fermo dopo «Guardo la pagina…» (rotellina nascosta)", 18)
        await jackA("guida", che="fine")
        await k
        await asyncio.sleep(1.5)
        await fermo(u, f"{nome}, a guida finita")


corri({"costo": costo})
