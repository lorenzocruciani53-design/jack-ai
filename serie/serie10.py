"""La finestra e' gia' aperta quando chiede la guida; due chat vere; processore a guida finita davvero; da destra a sinistra; quante volte si rilegge."""
from serie9 import *
import base as B
B.esiti.clear()
STILE = "body{margin:0;font:16px/1.5 Arial;padding:24px}button,a.b{padding:10px 18px;font:16px Arial}"
PAGINE["link.html"] = pagina("Link", STILE, '<h1>Link</h1><p><a class="b" href="/dopo.html?uno">Apri la pratica</a></p><button id="z">Aggiorna</button>', "")
PAGINE["dopo.html"] = pagina("La pratica", STILE, '<h1>La pratica</h1><button>Firma la pratica</button>', "")
PAGINE["rtl.html"] = '<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><title>الإعدادات</title><style nonce="x">body{margin:0;font:16px/1.5 Arial;padding:24px}button{padding:10px 18px;font:16px Arial}.l{width:2400px;height:60px;background:#eef;display:flex;gap:30px}</style></head><body><h1>الإعدادات</h1><p><button id="a">حفظ التغييرات</button></p><div class="l"><button>الأول</button><button id="k">الثاني</button></div><script nonce="x">a.onclick=()=>{document.title="ok"}</script></body></html>'


async def gia_aperta(u, apri, porta):
    await apri("registra.html", vedi=False)
    await u.clicca("Registrati"); await asyncio.sleep(.6)
    dico("prima di chiedere la guida", await u.js("[aperte, chiuse, d.className]"))
    r = await jackA("guida", che="vedi", parole_utili=G.parole_utili("registrarmi"))
    n = await u.js("[aperte, chiuse, d.className]")
    difetto(n[1] > 0, "la finestra dell'iscrizione e' gia' aperta, chiede «guidami a registrarmi»: la prima cosa che fa Jack e' chiuderla", n)


async def due_chat(u, apri, porta):
    from app import insieme
    r = await apri("link.html")
    m = pc_browser._MANI[f"m{MIA.get()}"]
    async def finestra():
        return (await asyncio.to_thread(pc_browser._cdp, "Browser.getWindowForTarget", {"targetId": m["target"]})).get("bounds")
    await asyncio.to_thread(pc_browser._cdp, "Browser.setWindowBounds", {"windowId": (await asyncio.to_thread(pc_browser._cdp, "Browser.getWindowForTarget", {"targetId": m["target"]}))["windowId"], "bounds": {"left": 0, "top": 0, "width": 1000, "height": 560}})
    await asyncio.sleep(.6)
    t = await mostra(u, r, "Apri la pratica", secondi=16)
    prima, dentro = await finestra(), await u.js("[innerWidth, innerHeight]")
    x = await asyncio.to_thread(pc_strumenti.esegui, "browser_apri", {"mano": 1, "chat": "un-altra-chat", "titolo": "Meteo", "url": f"http://127.0.0.1:{porta}/dopo.html?altra"})
    dico("l'altra chat ha aperto il suo sito", x.get("ok"))
    dico("mani", {k: (v["chat"], v.get("guidata")) for k, v in pc_browser._MANI.items()})
    await asyncio.sleep(1)
    difetto(prima != await finestra(), "un'altra chat apre un sito: la finestra dove l'utente segue la guida si sposta e si rimpicciolisce", [prima, dentro, await finestra(), await u.js("[innerWidth, innerHeight]")])
    await jackA("guida", che="fine"); await t


async def tempi(u):
    d = {x["name"]: x["value"] for x in (await u.manda("Performance.getMetrics"))["metrics"]}
    return {"compito": d["TaskDuration"], "script": d["ScriptDuration"], "stile": d["RecalcStyleDuration"], "misure": d["LayoutDuration"]}


async def pulita(u, apri, porta):
    """Passo fatto, guida finita col suo «Fatto», passati i 4 secondi della pillola: che cosa gira ancora nella pagina?"""
    PAGINE["vivace.html"] = pagina("Diretta", STILE + "#l{height:300px;overflow:auto}", '<h1>Diretta</h1><button id="b">Segui la partita</button><p id="t"></p><div id="l"></div>',
        'b.onclick=()=>{t.textContent="Stai seguendo la partita"};let n=0;setInterval(()=>{ for(let i=0;i<40;i++){ const d=document.createElement("i"); d.className="p"; l.append(d); if(l.childNodes.length>1500) l.firstChild.remove(); } n++; },50)')
    for f, nome in (("link.html", "Aggiorna"), ("vivace.html", "Segui la partita")):
        r = await apri(f, vedi=False); await u.manda("Performance.enable"); await asyncio.sleep(1.5)
        async def misura_(che, secondi=8):
            a = await tempi(u); await asyncio.sleep(secondi); b = await tempi(u)
            dico(f"{f}, {che}", " ".join(f"{k} {100 * (b[k] - a[k]) / secondi:.2f}%" for k in a))
        await misura_("mai guidata")
        r = await jackA("guida", che="vedi")
        k = asyncio.create_task(jackA("guida", che="passo", numero=numero(r, nome), nome=nome, fai="clicca", testo=f"Clicca «{nome}»", parole=PAROLE, tinta="#2563eb", secondi=40))
        await asyncio.sleep(3); await misura_("passo fermo")
        await u.clicca(nome); await k
        await jackA("guida", che="fine", testo="Fatto"); await asyncio.sleep(6)
        dico("resti nella pagina", await u.js("document.querySelectorAll('div[popover]').length"))
        await misura_("guida finita")


async def rtl(u, apri, porta):
    r = await apri("rtl.html")
    dico("voci", [v["n"] for v in r["pagina"]["voci"].values()])
    t = await mostra(u, r, "حفظ التغييرات", secondi=5)
    s, b = await segni(u), await rett(u, "#a")
    dico("pulsante e disegno", [b, s.get("segno"), s.get("nuvola")])
    await scatta(u, "rtl"); await t
    await u.js("scrollTo(-700,0);1"); await asyncio.sleep(.5)
    t = asyncio.create_task(jackA("guida", che="passo", numero=numero(r, "حفظ التغييرات"), nome="حفظ التغييرات", fai="clicca", testo="Clicca", parole=PAROLE, secondi=5)); await asyncio.sleep(2.2)
    s, b = await segni(u), await rett(u, "#a")
    dico("scorsa di 700 a sinistra: pulsante e disegno", [await u.js("scrollX"), b, s.get("segno"), s.get("nuvola"), s.get("pillola")])
    difetto(bool(s.get("segno") and s["segno"][0] and abs(s["segno"][0][0] + s["segno"][0][2] / 2 - (b[0] + b[2] / 2)) > 6), "pagina da destra a sinistra, scorsa di lato: il riquadro sta sul pulsante?", [b, s.get("segno")])
    await t


if __name__ == "__main__":
    corri({"gia_aperta": gia_aperta, "due_chat": due_chat, "pulita": pulita, "rtl": rtl})
