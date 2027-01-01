from serie12 import *
import base as B
B.esiti.clear()
B.LENTE["/manda1"] = (.6, '{"ok":1}', "application/json")
PAGINE["riuscita.html"] = pagina("Domanda di contributo", STILE, '<h1>Domanda di contributo</h1><p><button id="b">Invia la domanda</button></p>', 'window.volte=0;b.onclick=async()=>{ volte++; await fetch("/manda1",{method:"POST"}); alert("Domanda n. "+(400+volte)+" inviata correttamente"); }')


async def riuscita(u, apri, porta):
    v, t = await inizia(u, apri, "riuscita.html", "inviare la domanda di contributo", ["Invia la domanda"])
    dico("primo passo", v.righe)
    for giro in (1, 2):
        k = asyncio.create_task(u.clicca("Invia la domanda")); await asyncio.sleep(2.2)
        dico("l'utente preme OK", await risponde(u, True)); await k
        n = len(v.righe)
        await quando(lambda: t.done() or len(v.righe) > n, 7); await asyncio.sleep(.9)
        q = (pc_browser._MANI[f"m{MIA.get()}"].get("guida") or {}).get("a") or {}
        dico(f"giro {giro}: la guida adesso", [q.get("testo"), q.get("perche"), v.g.risposta(t.result()) if t.done() else ""])
        if giro == 1:
            await scatta(u, "alert-riuscita")
            difetto("Riprova" in str(q.get("testo")), "il sito dice con alert() «Domanda n. 401 inviata correttamente», l'utente preme OK: la guida scrive «Non è cambiato niente. Riprova» sullo stesso pulsante", [q.get("testo"), q.get("perche")])
        if t.done():
            break
    dico("domande arrivate al sito", await u.js("volte"))
    t.cancel()


async def documento2(u, apri, porta):
    r = await apri("doc.html"); await u.manda("Performance.enable")
    dico("voci", [(v["n"][:50], v["t"]) for v in r["pagina"]["voci"].values()])
    async def tempi():
        return {x["name"]: x["value"] for x in (await u.manda("Performance.getMetrics"))["metrics"]}
    async def misura_(che, secondi=8):
        a = await tempi(); await asyncio.sleep(secondi); b = await tempi()
        dico(che, " ".join(f"{k} {100 * (b[k] - a[k]) / secondi:.1f}%" for k in ("TaskDuration", "ScriptDuration", "RecalcStyleDuration", "LayoutDuration")))
        return 100 * (b["TaskDuration"] - a["TaskDuration"]) / secondi
    zero = await misura_("senza passo")
    quale = next(((int(n), v["n"]) for n, v in r["pagina"]["voci"].items() if "area" in v["t"] or "campo" in v["t"]), None)
    if not quale:
        return
    k = asyncio.create_task(jackA("guida", che="passo", numero=quale[0], nome=quale[1], fai="scrivi", testo="Scrivi qui", avanti="Avanti", valore="approvato", parole=PAROLE, secondi=40))
    await asyncio.sleep(4)
    piena = await misura_("passo «scrivi» fermo")
    # e mentre scrive
    await u.js("doc.focus();getSelection().selectAllChildren(doc);getSelection().collapseToEnd();1")
    a = await tempi(); t0 = time.time()
    for _ in range(40):
        await u.scrivi("a"); await asyncio.sleep(.1)
    b = await tempi(); dt = time.time() - t0
    dico("mentre scrive (10 lettere al secondo), con la guida", f"{100 * (b['TaskDuration'] - a['TaskDuration']) / dt:.0f}% del processore, {1000 * (b['TaskDuration'] - a['TaskDuration']) / 40:.0f} ms a lettera")
    await jackA("guida", che="passo", numero=quale[0], nome=quale[1], fai="guarda", testo="x", parole=PAROLE, secondi=3)
    await jackA("guida", che="fine"); await k; await asyncio.sleep(2)
    a = await tempi(); t0 = time.time()
    for _ in range(40):
        await u.scrivi("a"); await asyncio.sleep(.1)
    b = await tempi(); dt = time.time() - t0
    dico("mentre scrive, senza guida", f"{100 * (b['TaskDuration'] - a['TaskDuration']) / dt:.0f}% del processore, {1000 * (b['TaskDuration'] - a['TaskDuration']) / 40:.0f} ms a lettera")


if __name__ == "__main__":
    corri({"riuscita": riuscita, "documento2": documento2})
