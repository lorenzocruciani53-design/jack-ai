from vera import *
import base as B
STILE = "body{margin:0;font:16px/1.5 Arial;padding:24px}button,a.b{padding:10px 18px;font:16px Arial}"
MEZZO = '<h1>Il tuo profilo</h1><p style="height:260px"></p><div style="text-align:center"><button id="b">Salva le modifiche</button></div><p style="height:900px"></p>'
PAGINE["basso.html"] = pagina("Profilo", STILE, MEZZO.replace(' style="height:260px"', ' class="v"').replace('<div style="text-align:center">', '<div class="c">').replace(' style="height:900px"', ' class="w"'), 'window.volte=0;b.onclick=()=>{window.volte++}').replace("</style>", ".v{height:260px}.c{text-align:center}.w{height:900px}</style>")
for nome, regola in (("zoomhtml", "html{zoom:1.25}"), ("zoombody", "body{zoom:1.25}"), ("zoompezzo", ".c{zoom:1.5}"), ("scalabody", "body{transform:scale(.8);transform-origin:0 0}"), ("remhtml", "html{position:relative;margin-top:46px}")):
    PAGINE[nome + ".html"] = PAGINE["basso.html"].replace("</style>", regola + "</style>")
PAGINE["rtl.html"] = pagina("عربي", STILE + ".l{width:2400px;height:60px;background:linear-gradient(90deg,#eee,#ccd);text-align:left}", '<h1>صفحة</h1><div class="l"><button id="b">أقصى اليسار</button></div><p><button id="z">حفظ</button></p>', "").replace('<html lang="it">', '<html lang="ar" dir="rtl">')
PAGINE["bordo.html"] = pagina("Bordo", "body{margin:0;font:16px Arial}button{padding:10px 18px;font:16px Arial}.d{position:absolute;right:0;top:100px}.g{position:absolute;right:0;bottom:0}main{height:400px}", '<main><h1>Bordo</h1></main><button class="d" id="d">Carrello</button>', "")


async def mostra(u, r, nome, dopo=1.6, **o):
    t = asyncio.create_task(jackA("guida", che="passo", numero=numero(r, nome), nome=nome, fai=o.pop("fai", "clicca"), testo=o.pop("testo", f"Clicca «{nome}»"), parole=PAROLE, tinta="#2563eb", secondi=o.pop("secondi", 5), **o))
    await asyncio.sleep(dopo)
    return t


async def rett(u, sel):
    return await u.js(f"(()=>{{const r=document.querySelector({json.dumps(sel)}).getBoundingClientRect();return [Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)]}})()")


async def misura(u, w, h, scala=1):
    await u.manda("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": scala, "mobile": False})


async def bassa(u, apri, porta):
    for w, h in ((683, 312), (683, 360), (560, 400), (420, 420)):
        r = await apri("basso.html", vedi=False)
        await misura(u, w, h)
        await asyncio.sleep(.3)
        r = await jackA("guida", che="vedi")
        t = await mostra(u, r, "Salva le modifiche", testo="Clicca «Salva le modifiche»", perche="Dentro c'è quello che hai scritto prima", passo="Passo 3", fallo="Fallo tu")
        b, s = await rett(u, "#b"), await segni(u)
        chi = await u.js("(()=>{const r=b.getBoundingClientRect(),e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return e===b?'il pulsante':e.tagName+' '+e.getAttribute('popover')})()")
        await scatta(u, f"bassa-{w}x{h}")
        k = pc_browser._MANI[f"m{MIA.get()}"]["scala"]
        await u.clicca("Salva le modifiche")
        await asyncio.sleep(.4)
        volte = await u.js("window.volte")
        difetto(chi != "il pulsante" or not volte, f"finestra {w}x{h}: la nuvoletta sta sopra al pulsante da cliccare", {"pulsante": b, "nuvola": s.get("nuvola"), "al centro del pulsante c'e'": chi, "clic arrivati al sito": volte})
        x = await t
        await u.manda("Emulation.clearDeviceMetricsOverride")


async def zoom(u, apri, porta):
    for nome in ("basso", "zoomhtml", "zoombody", "zoompezzo", "scalabody", "remhtml"):
        r = await apri(nome + ".html")
        t = await mostra(u, r, "Salva le modifiche", secondi=3)
        b, s = await rett(u, "#b"), await segni(u)
        # dove sta davvero, come lo misura il browser (DOM.getBoxModel)
        doc = await u.manda("DOM.getDocument", {"depth": 0})
        n = await u.manda("DOM.querySelector", {"nodeId": doc["root"]["nodeId"], "selector": "#b"})
        q = (await u.manda("DOM.getBoxModel", {"nodeId": n["nodeId"]}))["model"]["border"]
        vero = [round(q[0]), round(q[1]), round(q[4] - q[0]), round(q[5] - q[1])]
        await scatta(u, f"zoom-{nome}")
        sg = (s.get("segno") or [None])[0]
        fuori = sg and (abs((sg[0] + sg[2] / 2) - (vero[0] + vero[2] / 2)) > 6 or abs((sg[1] + sg[3] / 2) - (vero[1] + vero[3] / 2)) > 6)
        difetto(bool(fuori) or not sg, f"{nome}: il riquadro sta attorno alla cosa giusta?", {"pulsante": vero, "riquadro": sg})
        await t


async def destra(u, apri, porta):
    r = await apri("rtl.html")
    dico("elenco", r["pagina"]["elenco"])
    for nome in ("أقصى اليسار", "حفظ"):
        t = await mostra(u, r, nome, secondi=4, dopo=2.4)
        s = await segni(u)
        doc = await u.manda("DOM.getDocument", {"depth": 0})
        n = await u.manda("DOM.querySelector", {"nodeId": doc["root"]["nodeId"], "selector": "#b" if nome != "حفظ" else "#z"})
        q = (await u.manda("DOM.getBoxModel", {"nodeId": n["nodeId"]}))["model"]["border"]
        vero = [round(q[0]), round(q[1]), round(q[4] - q[0]), round(q[5] - q[1])]
        sg = (s.get("segno") or [None])[0]
        await scatta(u, f"rtl-{'a' if nome != 'حفظ' else 'b'}")
        fuori = sg and (abs((sg[0] + sg[2] / 2) - (vero[0] + vero[2] / 2)) > 6 or abs((sg[1] + sg[3] / 2) - (vero[1] + vero[3] / 2)) > 6)
        difetto(bool(fuori) or not sg, f"da destra a sinistra, «{nome}»", {"cosa": vero, "riquadro": sg, "nuvola": s.get("nuvola"), "scrollX": await u.js("scrollX")})
        dico("esito", {k: v for k, v in (await t).items() if k != "pagina"})
        r = await jackA("guida", che="vedi")


async def bordo(u, apri, porta):
    r = await apri("bordo.html")
    prima = await u.js("[document.documentElement.scrollWidth, document.documentElement.clientWidth, document.documentElement.scrollHeight, document.documentElement.clientHeight, innerWidth]")
    t = await mostra(u, r, "Carrello", secondi=4, dopo=.2)
    viste = []
    for _ in range(30):
        viste.append(tuple(await u.js("[document.documentElement.scrollWidth, document.documentElement.clientWidth, document.documentElement.scrollHeight, document.documentElement.clientHeight, innerWidth]")))
        await asyncio.sleep(.08)
    dico("prima", prima)
    dico("durante (valori diversi)", [list(x) for x in dict.fromkeys(viste)])
    difetto(any(x[0] > prima[0] or x[2] > prima[2] for x in viste), "una cosa attaccata al bordo: il disegno allarga la pagina (compare la barra di scorrimento)", [prima, list(dict.fromkeys(viste))])
    await scatta(u, "bordo")
    await t


corri({"bassa": bassa, "zoom": zoom, "destra": destra, "bordo": bordo})
