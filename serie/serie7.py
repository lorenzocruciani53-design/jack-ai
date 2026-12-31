from vera import *
from serie4_aiuti import *
import base as B
STILE = "body{margin:0;font:16px/1.5 Arial;padding:24px}button,a.b{padding:10px 18px;font:16px Arial}"
PAGINE["link.html"] = pagina("Link", STILE, '<h1>Link</h1><p><a class="b" href="/dopo.html?uno">Apri la pratica</a></p><button id="z">Aggiorna</button>', "")
PAGINE["dopo.html"] = pagina("La pratica", STILE, '<h1>La pratica</h1><button>Firma la pratica</button>', "")
PAGINE["spia.html"] = pagina("Manuale", STILE + "section{height:900px;border-bottom:1px solid #ccc}", "".join(f'<section id="s{i}"><h2>Capitolo {i}</h2><a class="b" href="/dopo.html?{i}">Leggi il capitolo {i}</a></section>' for i in range(6)) + '<button id="b">Stampa tutto</button><section></section>',
    'addEventListener("scroll",()=>{ const i=Math.round(scrollY/900); if(location.hash!=="#s"+i) history.replaceState(null,"","#s"+i); },{passive:true}); b.onclick=()=>{ document.title="stampato"; }')
PAGINE["esterno.html"] = pagina("Pagina col modulo", STILE + "iframe{width:600px;height:320px;border:1px solid #888}#v{position:fixed;inset:0;background:#0009;display:none}#d{position:fixed;left:60px;top:90px;width:560px;height:300px;background:#fff;display:none;padding:20px}.su{display:block!important}", '<h1>Modulo</h1><iframe id="q" src="about:blank"></iframe><div id="v"></div><div id="d" role="dialog"><h2>Vuoi le offerte?</h2><button>No grazie</button></div>', 'q.src=location.origin.replace("127.0.0.1","localhost")+"/modulo-dentro.html"')
PAGINE["modulo-dentro.html"] = pagina("Dentro", STILE, '<form id="f" action="/niente.html"><p><label>La tua email <input id="m" type="text"></label></p><p><label>Il tuo nome <input id="n" type="text"></label></p><button type="button" id="i">Iscriviti</button></form><p id="t"></p>',
    'window.invii=0;window.fermati=0;m.addEventListener("keydown",(e)=>{ if(e.key==="Enter") setTimeout(()=>{ if(e.defaultPrevented) window.fermati++; else window.invii++; document.title="invii "+window.invii+" fermati "+window.fermati; },0) });f.addEventListener("submit",(e)=>e.preventDefault())')
c_e = lambda u: u.js("document.querySelectorAll('div[popover]').length")


async def invio(u):
    for t in ("keyDown", "keyUp"):
        await u.manda("Input.dispatchKeyEvent", {"type": t, "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "text": "\r" if t == "keyDown" else ""})


async def fine(u, apri, porta):
    """«fine» mentre un passo aspetta: e' quello che manda il server quando la risposta viene fermata (guida.py, finally: _via)."""
    r = await apri("link.html")
    t = await mostra(u, r, "Apri la pratica", secondi=20)
    x = await jackA("guida", che="fine")
    dico("fine", x)
    viste = []
    for _ in range(12):
        await asyncio.sleep(.5); viste.append(await c_e(u))
    difetto(any(viste[2:]), "dopo «fine» il riquadro torna, e resta nella pagina", viste)
    t0 = time.time()
    x = await t
    dico("il passo in attesa", {k: v for k, v in x.items() if k != "pagina"})
    quanto = 0
    while await c_e(u) and quanto < 90:
        await asyncio.sleep(1); quanto += 1
    dico(f"il riquadro se ne va dopo altri {quanto} s dalla fine del passo")


async def mani(u, apri, porta):
    """L'utente segue la guida nella sua finestra; intanto un'altra chat di Jack apre un sito."""
    r = await apri("link.html")
    m = pc_browser._MANI[f"m{MIA.get()}"]
    async def finestra(k):
        return (await asyncio.to_thread(pc_browser._cdp, "Browser.getWindowForTarget", {"targetId": k["target"]})).get("bounds")
    t = await mostra(u, r, "Apri la pratica", secondi=14)
    prima = await finestra(m)
    pc_browser._MANI  # l'altra mano, come un'altra chat al lavoro nello stesso momento
    x = await asyncio.to_thread(pc_strumenti.esegui, "browser_apri", {"mano": MIA.get() + 10, "url": f"http://127.0.0.1:{porta}/dopo.html?altra"})
    dico("altra mano", x.get("ok"))
    await asyncio.sleep(1)
    dopo = await finestra(m)
    difetto(prima != dopo, "l'utente sta seguendo la guida, e la sua finestra cambia posto e misura da sola perche' un'altra chat ha aperto un sito", [prima, dopo])
    await t


async def spia(u, apri, porta):
    await apri("spia.html", vedi=False)
    v = Vera("stampare il manuale", ai=[lambda m: {"numero": next((int(r.split(".")[0]) for r in m[-1]["content"].split("\n") if "Stampa tutto" in r), 0), "nome": "Stampa tutto", "sicuro": True}] * 20)
    t = asyncio.create_task(v.parte(60))
    await asyncio.sleep(9)
    dico("passi mostrati senza che l'utente tocchi niente", v.passi())
    dico("domande all'AI", len(v.domande_ai))
    # l'utente scorre a leggere
    for _ in range(4):
        await u.manda("Input.dispatchMouseEvent", {"type": "mouseWheel", "x": 300, "y": 300, "deltaX": 0, "deltaY": -950}); await asyncio.sleep(2.2)
    dico("dopo quattro scorrimenti", v.passi())
    dico("domande all'AI", len(v.domande_ai))
    difetto(len(v.passi()) > 2, "scorrere la pagina vale come «e' andato altrove»: il passo si butta e si richiede all'AI, ogni volta", [len(v.passi()), "domande all'AI:", len(v.domande_ai)])
    t.cancel()


async def rotella(u, apri, porta):
    r = await apri("link.html")
    gia = {x["targetId"] for x in (await u.filo.manda("Target.getTargets"))["targetInfos"]}
    async def centrale():
        q = await u.dove("Apri la pratica")
        for t in ("mouseMoved", "mousePressed", "mouseReleased"):
            await u.manda("Input.dispatchMouseEvent", {"type": t, "x": q[0], "y": q[1], "button": "none" if t == "mouseMoved" else "left", "modifiers": 2, "clickCount": 0 if t == "mouseMoved" else 1})
    x = await passo(u, r, "Apri la pratica", chi=centrale)
    nuove = [t for t in (await u.filo.manda("Target.getTargets"))["targetInfos"] if t["targetId"] not in gia and t["type"] == "page"]
    dico("schede nuove", [{k: t.get(k) for k in ("url", "openerId", "attached")} for t in nuove])
    difetto(bool(nuove) and bool(x.get("vuoto")), "Ctrl+clic (o rotella) sul link giusto: la scheda si apre, e la guida dice «Non è cambiato niente. Riprova»", {k: v for k, v in x.items() if k != "pagina"})


async def tardi(u, apri, porta):
    r = await apri("esterno.html")
    x = await jackA("guida", che="passo", numero=numero(r, "La tua email"), nome="La tua email", fai="scrivi", testo="Scrivi la tua email", avanti="Avanti", parole=PAROLE, secondi=3)
    await jackA("guida", che="fine")
    await asyncio.sleep(40)   # molto dopo VIVA
    m = pc_browser._MANI[f"m{MIA.get()}"]
    q = pc_browser._riquadri(m)[1]
    d = await asyncio.to_thread(pc_browser._leggi_pagina, m)
    e = next(x for x in d["elementi"] if x["n"] == "La tua email")
    await u.clic(e["x"], e["y"]); await u.scrivi("piero@verdolini.example"); await asyncio.sleep(.2); await invio(u); await asyncio.sleep(.5)
    titolo = await asyncio.to_thread(pc_browser._js, m, "document.title", 5, q)
    difetto("fermati 1" in str(titolo), "guida finita da 40 secondi: nel riquadro di un altro sito il primo Invio lo mangia ancora lei", titolo)


async def coperto(u, apri, porta):
    r = await apri("esterno.html")
    t = await mostra(u, r, "La tua email", fai="scrivi", testo="Scrivi la tua email", avanti="Avanti", secondi=9)
    await u.js("document.getElementById('v').className='su';document.getElementById('d').className='su';1")
    await asyncio.sleep(4)
    await scatta(u, "coperto-riquadro")
    x = await t
    difetto(x.get("esito") == "aspetto", "il passo e' in un riquadro, e gli si apre davanti una finestrella della pagina: la guida resta li' e non lo dice", {k: v for k, v in x.items() if k != "pagina"})


corri({"fine": fine, "spia": spia, "rotella": rotella, "tardi": tardi, "coperto": coperto, "mani": mani})
