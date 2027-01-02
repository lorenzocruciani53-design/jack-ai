from vera import *
import base as B
from serie4_aiuti import *
STILE = "body{margin:0;font:16px/1.5 Arial;padding:24px}button,a.b{padding:10px 18px;font:16px Arial}"
PAGINE["campo.html"] = pagina("Pagamento", STILE + ".v{height:260px}.c{text-align:center}.w{height:900px}input{width:260px;padding:10px;font:16px Arial}", '<h1>Bollettino</h1><p class="v"></p><div class="c"><label>Codice avviso<br><input id="b"></label></div><p class="w"></p>', "")
PAGINE["sedici.html"] = pagina("Testata", "body{margin:0;font:16px Arial}header{display:flex;justify-content:flex-end;gap:12px;padding:16px;background:#eef}button{padding:10px 18px;font:16px Arial}main{height:420px;padding:20px}", '<header><button>Aiuto</button><button id="d">Accedi</button></header><main><h1>Benvenuto</h1><p>Testo della pagina.</p></main>', "")
PAGINE["app100.html"] = pagina("Chat", "html,body{height:100%}body{margin:0;font:16px Arial;display:flex;flex-direction:column}main{flex:1;padding:20px}footer{display:flex;gap:8px;padding:10px;background:#eef}input{flex:1;padding:10px;font:16px Arial}button{padding:10px 18px;font:16px Arial}", '<main><h1>Chat con l\'assistenza</h1></main><footer><input aria-label="Messaggio"><button id="d">Manda</button></footer>', "")


async def misure(u):
    return tuple(await u.js("[document.documentElement.scrollWidth, document.documentElement.clientWidth, document.documentElement.scrollHeight, document.documentElement.clientHeight, Math.round(document.querySelector('#d').getBoundingClientRect().left), Math.round(document.querySelector('#d').getBoundingClientRect().top)]"))


async def balla(u, apri, porta):
    for nome, chi in (("sedici", "Accedi"), ("app100", "Manda")):
        r = await apri(nome + ".html")
        prima = await misure(u)
        t = asyncio.create_task(jackA("guida", che="passo", numero=numero(r, chi), nome=chi, fai="clicca", testo=f"Clicca «{chi}»", parole=PAROLE, tinta="#2563eb", secondi=16))
        viste, t0 = [], time.time()
        while time.time() - t0 < 14.5:
            x = await misure(u)
            if not viste or viste[-1][1] != x:
                viste.append((round(time.time() - t0, 1), x))
            await asyncio.sleep(.02)
        dico("prima (scrollW, clientW, scrollH, clientH, x e y del pulsante)", prima)
        dico(f"{len(viste)} misure diverse in 14 secondi, con le barre", sorted({(x[1], x[3], x[4], x[5]) for _t, x in viste}))
        quando_ = [q for q, x in viste if x[1] != prima[1] or x[3] != prima[3]]
        volte = sum(1 for (a, x), (b, y) in zip(viste, viste[1:]) if (x[1], x[3]) != (y[1], y[3]))
        difetto(bool(quando_), f"{nome}: con la guida la barra di scorrimento compare e sparisce (cambi: {volte})", quando_[:12])
        await t


async def bassa(u, apri, porta):
    for w, h in ((683, 312), (640, 330)):
        r = await apri("campo.html", vedi=False)
        await jackA("guida", che="vedi")
        await u.manda("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": 2, "mobile": False})
        await asyncio.sleep(1.2)
        r = await jackA("guida", che="vedi")
        dico("finestra", await u.js("[innerWidth, innerHeight]"))
        t = await mostra(u, r, "Codice avviso", fai="scrivi", valore="302000001234567890", testo="Scrivi qui: 302000001234567890", perche="Lo trovi in alto a destra nell'avviso", passo="Passo 3", avanti="Avanti", dopo=2.6)
        b, s = await rett(u, "#b"), await segni(u)
        chi = await u.js("(()=>{const r=b.getBoundingClientRect(),q=[];for(const x of [.1,.3,.5,.7,.9]){const e=document.elementFromPoint(r.left+r.width*x,r.top+r.height/2);q.push(e===b?'campo':'guida')}return q.join(' ')})()")
        await scatta(u, f"bassa2-{w}x{h}")
        q = await u.js("(()=>{const r=b.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
        await u.clic(*q); await asyncio.sleep(.3)
        ha = await u.js("document.activeElement===b")
        difetto("guida" in chi or not ha, f"finestra {w}x{h} (portatile con la pagina ingrandita al 200%): la nuvoletta copre il campo da riempire", {"campo": b, "nuvola": s.get("nuvola"), "cinque punti del campo": chi, "cliccando al centro il cursore ci va": ha})
        await t
        await u.manda("Emulation.clearDeviceMetricsOverride")


corri({"balla": balla, "bassa": bassa})
