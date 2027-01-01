"""alert() del sito, Annulla nella conferma, una pagina che non risponde per un po' (la finestra di stampa), un documento lungo da scrivere."""
from serie8 import *
import base as B
B.esiti.clear()
STILE = "body{margin:0;font:16px/1.5 Arial;padding:24px}button,a.b{padding:10px 18px;font:16px Arial}label{display:block;padding:8px 0}#doc{border:1px solid #888;padding:14px;width:680px}"
PAGINE["domanda.html"] = pagina("Domanda di contributo", STILE, '<h1>Domanda di contributo</h1><p><button id="b">Invia la domanda</button></p>', 'window.volte=0;b.onclick=()=>{ volte++; alert("Manca il codice fiscale del richiedente"); }')
PAGINE["conferma.html"] = pagina("Le tue liste", STILE, '<h1>Lista spesa</h1><p><button id="b">Elimina la lista</button></p><p id="t"></p>', 'window.volte=0;b.onclick=()=>{ volte++; if(confirm("Eliminare la lista per sempre?")) t.textContent="Lista eliminata"; }')
PAGINE["stampa.html"] = pagina("Ricevuta", STILE, '<h1>Ricevuta n. 12</h1><p><button id="b">Stampa la ricevuta</button></p>', 'window.volte=0;b.onclick=()=>{ volte++; setTimeout(()=>{ const da=performance.now(); while(performance.now()-da<25000); },30); }')
PAGINE["doc.html"] = pagina("Documento", STILE, '<h1>Relazione</h1><div id="doc" contenteditable="true" role="textbox" aria-multiline="true" aria-label="Testo della relazione">' + "".join(f"<p>Capoverso {i}: la riunione di condominio ha deciso di rifare il tetto, e i lavori cominciano quando arriva il preventivo.</p>" for i in range(3000)) + "</div>", "")


async def inizia(u, apri, file, vuole, nomi, porta_tempo=70):
    await apri(file, vedi=False)
    v = Vera(vuole, ai=[scegli(n) for n in nomi] + [scegli(nomi[-1])] * 6)
    t = asyncio.create_task(v.parte(porta_tempo))
    await quando(lambda: t.done() or (pc_browser._MANI.get(f"m{MIA.get()}") or {}).get("guida"), 15)
    await asyncio.sleep(1.4)
    return v, t


async def risponde(u, si):
    for _ in range(60):
        try:
            await u.manda("Page.handleJavaScriptDialog", {"accept": si}); return True
        except RuntimeError:
            await asyncio.sleep(.1)
    return False


async def avviso(u, apri, porta):
    v, t = await inizia(u, apri, "domanda.html", "inviare la domanda", ["Invia la domanda"])
    dico("primo passo", v.righe)
    k = asyncio.create_task(u.clicca("Invia la domanda")); await asyncio.sleep(1.5)
    dico("l'utente legge e preme OK", await risponde(u, True)); await k
    await quando(lambda: t.done() or len(v.righe) > 1, 10); await asyncio.sleep(.8)
    q = (pc_browser._MANI[f"m{MIA.get()}"].get("guida") or {}).get("a") or {}
    dico("dal PC", [{k: x.get(k) for k in ("esito", "vuoto", "cambi")} for _t, che, a, x in v.registro if che == "passo"])
    dico("la guida adesso", [q.get("testo"), q.get("perche"), v.g.risposta(t.result()) if t.done() else ""])
    tutto = json.dumps([v.righe, q.get("testo"), q.get("perche"), str(v.registro)], ensure_ascii=False)
    difetto("Manca il codice fiscale" not in tutto, "il sito risponde con alert(«Manca il codice fiscale del richiedente»): la guida dice solo «Non è cambiato niente. Riprova»", v.righe)
    t.cancel()


async def annulla(u, apri, porta):
    v, t = await inizia(u, apri, "conferma.html", "eliminare la lista della spesa", ["Elimina la lista"])
    dico("primo passo", v.righe)
    k = asyncio.create_task(u.clicca("Elimina la lista")); await asyncio.sleep(1.5)
    dico("l'utente ci ripensa e preme Annulla", await risponde(u, False)); await k
    await quando(lambda: t.done() or len(v.righe) > 1, 10); await asyncio.sleep(.8)
    q = (pc_browser._MANI[f"m{MIA.get()}"].get("guida") or {}).get("a") or {}
    dico("la guida adesso", [q.get("testo"), q.get("perche"), v.g.risposta(t.result()) if t.done() else ""])
    difetto("Riprova" in str(q.get("testo")), "ha premuto Annulla: la guida insiste con «Non è cambiato niente. Riprova» su «Elimina la lista»", [q.get("testo"), q.get("perche")])
    t.cancel()


async def stampa(u, apri, porta):
    v, t = await inizia(u, apri, "stampa.html", "stampare la ricevuta", ["Stampa la ricevuta"], 100)
    dico("primo passo", v.righe)
    t0 = time.time()
    asyncio.create_task(u.clicca("Stampa la ricevuta"))
    await quando(lambda: t.done() or len(v.righe) > 1, 60)
    dico(f"dopo {time.time()-t0:.0f}s", [v.righe, v.g.risposta(t.result()) if t.done() else "(va avanti)"])
    dico("dal PC", [{k: (x.get(k) if k != "errore" else str(x.get(k))[:200]) for k in ("ok", "esito", "vuoto", "cambi", "errore")} | {"che": che} for _t, che, a, x in v.registro])
    await asyncio.sleep(26 - min(26, time.time() - t0))
    t.cancel()


async def documento(u, apri, porta):
    r = await apri("doc.html"); await u.manda("Performance.enable")
    async def tempi():
        return {x["name"]: x["value"] for x in (await u.manda("Performance.getMetrics"))["metrics"]}
    async def misura_(che, secondi=8):
        a = await tempi(); await asyncio.sleep(secondi); b = await tempi()
        dico(che, " ".join(f"{k} {100 * (b[k] - a[k]) / secondi:.1f}%" for k in ("TaskDuration", "ScriptDuration", "RecalcStyleDuration", "LayoutDuration")))
        return 100 * (b["TaskDuration"] - a["TaskDuration"]) / secondi
    zero = await misura_("senza passo")
    nome = next(v["n"] for v in r["pagina"]["voci"].values() if v["t"] == "area di testo")
    k = asyncio.create_task(jackA("guida", che="passo", numero=numero(r, nome), nome=nome, fai="scrivi", testo="Scrivi qui", avanti="Avanti", valore="approvato", parole=PAROLE, secondi=30))
    await asyncio.sleep(4)
    piena = await misura_("passo «scrivi» fermo su un documento di 3000 capoversi")
    difetto(piena > zero + 8, "un documento lungo da scrivere: il processore lavora sempre anche se nessuno tocca niente", f"{zero:.1f}% -> {piena:.1f}%")
    await jackA("guida", che="fine"); await k


if __name__ == "__main__":
    corri({"avviso": avviso, "annulla": annulla, "documento": documento, "stampa": stampa})
