from base import *
import base as B

STILE = "body{margin:0;font:16px/1.5 Arial;padding:24px}button,a.b{padding:10px 18px;font:16px Arial}"
# B: «Paga ora» che manda i dati e aspetta la banca, senza cambiare niente nella pagina
B.LENTE["/lento6"] = (6, '{"ok":1}', "application/json")
B.LENTE["/lento12"] = (12, '{"ok":1}', "application/json")
B.LENTE["/lento-pagina"] = (20, "<!doctype html><title>Pagato</title><h1>Pagamento riuscito</h1>", "text/html; charset=utf-8")
PAGINE["paga.html"] = pagina("Riepilogo dell'ordine", STILE, '<h1>Riepilogo</h1><p>Totale 49,90 €</p><button id="p">Paga ora</button>',
    'window.volte=0; p.onclick=async()=>{ window.volte++; await fetch("/lento6"); document.querySelector("h1").textContent="Pagamento riuscito"; }')
PAGINE["paga2.html"] = pagina("Riepilogo dell'ordine", STILE, '<h1>Riepilogo</h1><p>Totale 49,90 €</p><form action="/lento-pagina" method="get"><button id="p">Paga ora</button></form>',
    'window.volte=0; p.addEventListener("click",()=>{ window.volte++; })')
# A: segreti nell'indirizzo e nella pagina
PAGINE["chiave.html"] = pagina("Le tue chiavi", STILE, '<h1>Chiavi</h1><p id="t"></p><a class="b" id="l" href="/arrivo.html?token=SEGRETISSIMO123&m1">Entra col link</a> <button id="c">Crea chiave</button>',
    'c.onclick=()=>{ t.textContent="La tua chiave: qx9_Zr81LmTTq0vWn3KcPp77sEG2"; }')
PAGINE["arrivo.html"] = pagina("Arrivo", STILE, "<h1>Sei dentro</h1><p>Ciao</p>", "")
# C: l'indirizzo che cambia mentre si scorre
PAGINE["spia.html"] = pagina("Manuale", STILE + "section{height:900px;border-bottom:1px solid #ccc}", "".join(f'<section id="s{i}"><h2>Capitolo {i}</h2></section>' for i in range(5)) + '<button id="b">Scarica il manuale</button><section></section>',
    'addEventListener("scroll",()=>{ const i=Math.round(scrollY/900); history.replaceState(null,"","#s"+i); },{passive:true}); b.onclick=()=>{ document.title="scaricato"; }')
# D: clic destro sulla cosa giusta, poi un'altra
PAGINE["due.html"] = pagina("Due link", STILE, '<h1>Due link</h1><p><a class="b" id="a1" href="/arrivo.html?uno">Vai al conto</a></p><p><a class="b" id="a2" href="/arrivo.html?due">Vai ai prestiti</a></p>', "")
# G: 1600 link e una finestrella in fondo
PAGINE["tanti.html"] = pagina("Tantissimi", STILE + "a.k{display:inline-block;width:80px}#d{position:fixed;left:200px;top:200px;width:400px;height:200px;background:#fff;border:2px solid #000;z-index:99;padding:20px}#v{position:fixed;inset:0;background:#0008;z-index:98}",
    "".join(f'<a class="k" href="/x{i}">Voce {i}</a> ' for i in range(1700)) + '<div id="v"></div><div id="d" role="dialog" aria-modal="true"><h2>Vuoi le notifiche?</h2><button id="s">Accetto</button> <button id="n">Non adesso</button></div>', "")
# H: cento righe uguali
PAGINE["cento.html"] = pagina("Le tue liste", STILE + ".riga{display:flex;gap:20px;height:40px;width:520px}.riga b{flex:1}", '<h1>Liste</h1><div id="e">' + "".join(f'<div class="riga"><b>Lista {i}</b><button>Elimina</button></div>' for i in range(1, 101)) + "</div>", "")
# I: riga col conto alla rovescia
PAGINE["conto-rovescia.html"] = pagina("Le aste", STILE + ".riga{display:flex;gap:20px;height:50px;width:620px}.riga b{flex:1}", '<h1>Aste</h1><div id="e">' + "".join(f'<div class="riga"><b>Vaso {n}</b><span class="t">Scade tra 00:59:{40+i}</span><button>Rilancia</button></div>' for i, n in enumerate(("rosso", "verde", "blu"))) + "</div>",
    'let c=59;setInterval(()=>{c--;document.querySelectorAll(".t").forEach((x,i)=>{x.textContent="Scade tra 00:58:"+String((c+i+60)%60).padStart(2,"0")})},1000);')


async def lento(u, apri, porta):
    r = await apri("paga.html")
    t = time.time()
    x = await passo(u, r, "Paga ora", chi=lambda: u.clicca("Paga ora"), secondi=20)
    dico(f"dopo {time.time()-t:.1f}s", {k: x.get(k) for k in ("esito", "vuoto", "cambi", "altra")})
    dico("titolo della pagina in quel momento", await u.js("document.querySelector('h1').textContent"))
    difetto(x.get("vuoto"), "«Paga ora» e il sito aspetta la banca 6 secondi: la guida dice che non e' cambiato niente", x.get("cambi"))


async def lento_pagina(u, apri, porta):
    r = await apri("paga2.html")
    t = time.time()
    x = await passo(u, r, "Paga ora", chi=lambda: u.clicca("Paga ora"), secondi=30)
    dico(f"dopo {time.time()-t:.1f}s", {k: x.get(k) for k in ("esito", "vuoto", "cambi", "altra", "ok", "errore")})
    difetto(x.get("vuoto"), "«Paga ora» col modulo classico, la pagina arriva dopo 20 secondi: la guida dice che non e' cambiato niente", x.get("cambi"))


async def segreti(u, apri, porta):
    r = await apri("chiave.html")
    x = await passo(u, r, "Crea chiave", chi=lambda: u.clicca("Crea chiave"))
    tutto = json.dumps(x, ensure_ascii=False)
    difetto("qx9_Zr81" in tutto, "la chiave appena creata, scritta nella pagina, esce verso il server", x.get("cambi"))
    r = await jackA("guida", che="vedi", col_testo=True)
    difetto("qx9_Zr81" in json.dumps(r), "e nel testo della pagina (vedi)", r["pagina"]["testo"][:200])
    x = await passo(u, r, "Entra col link", chi=lambda: u.clicca("Entra col link"))
    difetto("SEGRETISSIMO" in json.dumps(x), "il gettone nell'indirizzo esce verso il server", [x.get("cambi"), x["pagina"]["url"]])


async def spia(u, apri, porta):
    r = await apri("spia.html")
    dico("voci", [v["n"] for v in r["pagina"]["voci"].values()] + [str(r["pagina"]["lontane"])[:300]])
    voci = {**r["pagina"]["voci"]}
    n = next((k for k, v in voci.items() if v["n"] == "Scarica il manuale"), None)
    if n is None:
        lont = r["pagina"]["lontane"]
        n = next((k for k, v in lont.items() if v["n"] == "Scarica il manuale"), None) if isinstance(lont, dict) else None
    for fai in ("clicca", "guarda"):
        x = await jackA("guida", che="passo", numero=int(n), nome="Scarica il manuale", fai=fai, testo="Clicca «Scarica il manuale»", parole=PAROLE, tinta="#2563eb", secondi=6)
        dico(f"fai={fai}, senza toccare niente", {k: x.get(k) for k in ("esito", "n", "cambi", "vuoto", "ok", "errore")})
        difetto(x.get("esito") not in ("aspetto",), f"l'indirizzo cambia da solo mentre la pagina scorre (fai={fai}): esito senza che l'utente abbia fatto niente", x.get("esito"))
        r = await jackA("guida", che="vedi")
        await u.js("scrollTo(0,0)")
        await asyncio.sleep(.5)


async def destro(u, apri, porta):
    r = await apri("due.html")
    async def fa():
        q = await u.dove("Vai al conto")
        for t in ("mouseMoved", "mousePressed", "mouseReleased"):
            await u.manda("Input.dispatchMouseEvent", {"type": t, "x": q[0], "y": q[1], "button": "none" if t == "mouseMoved" else "right", "clickCount": 0 if t == "mouseMoved" else 1})
        await asyncio.sleep(1.5)
        await u.clicca("Vai ai prestiti")
    x = await passo(u, r, "Vai al conto", chi=fa)
    dico("indirizzo", await u.js("location.href"))
    difetto(x["esito"] == "fatto", "tasto destro sul link giusto, poi clic su un ALTRO link: detto «fatto»", {k: x.get(k) for k in ("esito", "n", "cambi")})


async def tanti(u, apri, porta):
    r = await apri("tanti.html")
    nomi = [v["n"] for v in r["pagina"]["voci"].values()]
    difetto("Non adesso" not in nomi, "1700 link e poi una finestrella in fondo alla pagina: i suoi pulsanti non si leggono", [len(nomi), nomi[:6], r["pagina"].get("davanti")])


async def cento(u, apri, porta):
    r = await apri("cento.html")
    righe = r["pagina"]["elenco"].split("\n")
    dico("elenco", righe[:5])
    dico("voce", list(r["pagina"]["voci"].items())[:3])
    difetto("Lista 3" not in r["pagina"]["elenco"], "cento righe con «Elimina»: non si sa di chi e' ogni pulsante", righe[2:4])


async def rovescia(u, apri, porta):
    r = await apri("conto-rovescia.html")
    dico("elenco", r["pagina"]["elenco"][:400])
    voci = [(k, v) for k, v in r["pagina"]["voci"].items() if "Rilancia" in v["n"]]
    dico("voci", voci)
    k, v = voci[1]
    t = time.time()
    async def fa():
        await asyncio.sleep(2.5)
        await scatta(u, "rovescia")
        dico("disegno dopo 3,5 s", await segni(u))
    task = asyncio.create_task(jackA("guida", che="passo", numero=int(k), nome=v["n"], fai="clicca", testo="Clicca «Rilancia»", parole=PAROLE, tinta="#2563eb", secondi=8))
    await asyncio.sleep(1); await fa()
    x = await task
    dico(f"dopo {time.time()-t:.1f}s", {q: x.get(q) for q in ("esito", "n", "cambi", "ok", "errore")})
    difetto(x.get("esito") != "aspetto", "una riga che si aggiorna ogni secondo (conto alla rovescia): la guida perde la cosa da cliccare", x.get("esito") or x.get("errore"))


corri({"lento": lento, "segreti": segreti, "spia": spia, "destro": destro, "tanti": tanti, "cento": cento, "rovescia": rovescia, "lento_pagina": lento_pagina})
