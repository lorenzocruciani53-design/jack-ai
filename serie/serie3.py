from vera import *
import base as B
STILE = "body{margin:0;font:16px/1.5 Arial;padding:24px}button,a.b{padding:10px 18px;font:16px Arial}[contenteditable]{border:1px solid #999;min-height:80px;padding:8px;width:500px}"
PAGINE["posta.html"] = pagina("Nuovo messaggio", STILE, '<h1>Nuovo messaggio</h1><p><label>A <input id="a" type="email"></label></p><div id="c" contenteditable="true" role="textbox" aria-label="Corpo del messaggio" aria-multiline="true"></div><p><button id="i">Invia</button> <button id="s">Allega</button></p><p id="t"></p>',
    'i.onclick=()=>{ t.textContent="Messaggio inviato"; }')
PAGINE["posta2.html"] = pagina("Nota", STILE, '<h1>Nota</h1><div id="c" contenteditable="true"></div><p><button id="i">Salva</button></p><p id="t"></p>', 'i.onclick=()=>{ t.textContent="Salvata"; }')
PAGINE["conferma.html"] = pagina("Conferma", STILE, '<h1>Conferma</h1><button id="b">Disattiva il servizio</button><p id="t"></p>', 'b.onclick=()=>{ if(confirm("Vuoi davvero disattivare? Perderai lo sconto.")) t.textContent="Disattivato"; }')
PAGINE["esterno.html"] = pagina("Pagina col modulo", STILE + "iframe{width:600px;height:320px;border:1px solid #888}", '<h1>Modulo</h1><iframe id="q" src="about:blank"></iframe>', 'q.src=location.origin.replace("127.0.0.1","localhost")+"/modulo-dentro.html"')
PAGINE["modulo-dentro.html"] = pagina("Dentro", STILE, '<form id="f" action="/niente.html"><p><label>La tua email <input id="m" type="text"></label></p><p><label>Il tuo nome <input id="n" type="text"></label></p><button type="button" id="i">Iscriviti</button></form><p id="t"></p>',
    'window.invii=0;window.fermati=0;m.addEventListener("keydown",(e)=>{ if(e.key==="Enter") setTimeout(()=>{ if(e.defaultPrevented) window.fermati++; else window.invii++; document.title="invii "+window.invii+" fermati "+window.fermati; },0) });f.addEventListener("submit",(e)=>e.preventDefault())')
PAGINE["link.html"] = pagina("Link", STILE, '<h1>Link</h1><p><a class="b" href="/dopo.html?uno">Apri la pratica</a></p>', "")
PAGINE["dopo.html"] = pagina("La pratica", STILE, '<h1>La pratica</h1><button>Firma la pratica</button>', "")


async def invio(u):
    for t in ("keyDown", "keyUp"):
        await u.manda("Input.dispatchKeyEvent", {"type": t, "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "text": "\r" if t == "keyDown" else ""})


async def posta(u, apri, porta):
    SEGRETO = "Caro Piero, sono incinta ma non dirlo a nessuno"
    r = await apri("posta.html")
    dico("elenco", r["pagina"]["elenco"])
    async def scrive():
        q = await u.js("(()=>{const r=c.getBoundingClientRect();return [r.left+40,r.top+30]})()")
        await u.clic(*q); await u.scrivi(SEGRETO); await asyncio.sleep(.6); await u.clic(700, 20)
    x = await passo(u, r, "Corpo del messaggio", fai="scrivi", testo="Scrivi qui il messaggio", avanti="Avanti", chi=scrive)
    difetto("incinta" in json.dumps(x), "quello che l'utente scrive nel messaggio (area «contenteditable», come Gmail) esce dal suo PC dopo il passo", [x.get("esito"), x.get("cambi"), x["pagina"]["elenco"] if x.get("pagina") else ""])
    r = await jackA("guida", che="vedi", col_testo=True)
    difetto("incinta" in json.dumps(r), "e con una domanda in chat (vedi col testo)", r["pagina"]["testo"])
    x = await passo(u, r, "Invia", chi=lambda: u.clicca("Invia"))
    difetto("incinta" in json.dumps(x), "e dopo il clic su «Invia»", x.get("cambi"))
    r = await apri("posta2.html")
    dico("elenco senza nome", r["pagina"]["elenco"])
    await u.js("c.focus()&&1"); await u.scrivi(SEGRETO); await asyncio.sleep(.3)
    r = await jackA("guida", che="vedi")
    difetto("incinta" in json.dumps(r), "area senza etichetta: il testo scritto diventa il suo nome, ed esce", r["pagina"]["elenco"])


async def domanda(u, apri, porta):
    r = await apri("conferma.html")
    t = asyncio.create_task(jackA("guida", che="passo", numero=numero(r, "Disattiva il servizio"), nome="Disattiva il servizio", fai="clicca", testo="Clicca", parole=PAROLE, secondi=60))
    await asyncio.sleep(1.5)
    asyncio.create_task(u.clicca("Disattiva il servizio"))
    await asyncio.sleep(1.5)
    t0 = time.time()
    x = await jackA("guida", che="vedi", col_testo=True)   # e' quello che fa il server quando l'utente scrive «che cosa devo rispondere?»
    dico(f"vedi con la finestrella OK/Annulla aperta: {time.time()-t0:.1f}s", {k: str(v)[:200] for k, v in x.items()})
    difetto(time.time() - t0 > 20, "con la finestrella OK/Annulla aperta, una domanda in chat resta senza risposta per quaranta secondi", f"{time.time()-t0:.0f}s {str(x)[:200]}")
    await u.manda("Page.handleJavaScriptDialog", {"accept": True})
    dico("passo", {k: v for k, v in (await t).items() if k != "pagina"})


async def riquadro(u, apri, porta):
    r = await apri("esterno.html")
    dico("elenco", r["pagina"]["elenco"])
    fili = lambda: [t.name for t in threading.enumerate() if t.name.startswith("jack-guida")]
    # il passo nel riquadro si vede; poi il server si ferma («tardi», «basta così»): che="fine"
    x = await jackA("guida", che="passo", numero=numero(r, "La tua email"), nome="La tua email", fai="scrivi", testo="Scrivi la tua email", avanti="Avanti", parole=PAROLE, secondi=3)
    dico("esito", x.get("esito"))
    await jackA("guida", che="fine")
    await asyncio.sleep(3)
    dico("fili", fili())
    await u.clicca_dentro("La tua email")
    await u.scrivi("piero@verdolini.example")
    await asyncio.sleep(.2)
    await invio(u)
    await asyncio.sleep(.5)
    m = pc_browser._MANI[f"m{MIA.get()}"]
    q = pc_browser._riquadri(m)[1]
    titolo = await asyncio.to_thread(pc_browser._js, m, "document.title", 5, q)
    difetto("fermati 1" in str(titolo), "guida finita, e nel riquadro di un altro sito Invio non funziona piu': lo ferma ancora la guida", titolo)
    await asyncio.sleep(20)   # oltre VIVA
    await invio(u); await asyncio.sleep(.5)
    difetto("fermati" in str(await asyncio.to_thread(pc_browser._js, m, "document.title", 5, q)) and "fermati 0" not in str(await asyncio.to_thread(pc_browser._js, m, "document.title", 5, q)), "e anche venti secondi dopo", await asyncio.to_thread(pc_browser._js, m, "document.title", 5, q))


async def rotella(u, apri, porta):
    r = await apri("link.html")
    async def centrale():
        q = await u.dove("Apri la pratica")
        for t in ("mouseMoved", "mousePressed", "mouseReleased"):
            await u.manda("Input.dispatchMouseEvent", {"type": t, "x": q[0], "y": q[1], "button": "none" if t == "mouseMoved" else "left", "modifiers": 2, "clickCount": 0 if t == "mouseMoved" else 1})
    x = await passo(u, r, "Apri la pratica", chi=centrale)
    dico("ctrl+clic", {k: v for k, v in x.items() if k != "pagina"})
    if x.get("pagina"):
        dico("pagina dove lavora adesso la guida", x["pagina"]["titolo"])
        t = asyncio.create_task(jackA("guida", che="passo", numero=numero(x, "Firma la pratica"), nome="Firma la pratica", fai="clicca", testo="Clicca «Firma la pratica»", parole=PAROLE, secondi=4))
        await asyncio.sleep(2)
        dico("la scheda che l'utente ha davanti e' visibile?", [await u.js("document.visibilityState"), await u.js("document.title")])
        dico("disegno nella scheda dell'utente", await segni(u))
        m = pc_browser._MANI[f"m{MIA.get()}"]
        dico("la scheda dove si e' disegnato", await asyncio.to_thread(pc_browser._js, m, "[document.title, document.visibilityState]", 5))
        dico("passo 2", {k: v for k, v in (await t).items() if k != "pagina"})


async def fuoco(u, apri, porta):
    """La finestra dei file si riconosce da «la pagina ha perso il fuoco»: ma Jack finge sempre il fuoco."""
    r = await apri("link.html")
    m = pc_browser._MANI[f"m{MIA.get()}"]
    altra = await u.filo.manda("Target.createTarget", {"url": "about:blank"})
    await u.filo.manda("Target.activateTarget", {"targetId": altra["targetId"]})
    await asyncio.sleep(.8)
    con = await asyncio.to_thread(pc_browser._js, m, "[document.hasFocus(), document.visibilityState]", 5)
    await asyncio.to_thread(pc_browser._cdp, "Emulation.setFocusEmulationEnabled", {"enabled": False}, m["sessione"], 5)
    await asyncio.sleep(.4)
    senza = await asyncio.to_thread(pc_browser._js, m, "[document.hasFocus(), document.visibilityState]", 5)
    dico("con un'altra scheda davanti: document.hasFocus()", {"come lavora Jack (fuoco finto acceso)": con, "senza il fuoco finto": senza})
    difetto(con and con[0] and not senza[0], "document.hasFocus() dice sempre di si' perche' Jack finge il fuoco: conFile non puo' accorgersi della finestra dei file", [con, senza])
    await u.filo.manda("Target.closeTarget", {"targetId": altra["targetId"]})


async def chiusa(u, apri, porta):
    r = await apri("link.html")
    t = asyncio.create_task(jackA("guida", che="passo", numero=numero(r, "Apri la pratica"), nome="Apri la pratica", fai="clicca", testo="Clicca", parole=PAROLE, secondi=40))
    await asyncio.sleep(1.5)
    m = pc_browser._MANI[f"m{MIA.get()}"]
    t0 = time.time()
    await u.filo.manda("Target.closeTarget", {"targetId": m["target"]})
    x = await t
    dico(f"scheda chiusa a meta': {time.time()-t0:.1f}s", {k: v for k, v in x.items() if k != "pagina"})
    x = await jackA("guida", che="vedi")
    dico("e poi vedi", {k: str(v)[:200] for k, v in x.items()})
    await asyncio.sleep(2)
    dico("fili rimasti", [t.name for t in threading.enumerate() if t.name.startswith("jack-guida")])


corri({"posta": posta, "riquadro": riquadro, "rotella": rotella, "fuoco": fuoco, "chiusa": chiusa, "domanda": domanda})
