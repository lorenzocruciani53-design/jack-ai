from serie13 import *
import base as B
B.esiti.clear()
def doc(quanti, alto=""):
    return pagina("Documento", STILE + (f"#doc{{height:{alto}px;overflow:auto}}" if alto else ""), '<h1>Relazione</h1><div id="doc" contenteditable="true" role="textbox" aria-multiline="true" aria-label="Testo della relazione">' + "".join(f"<p>Capoverso {i}: la riunione di condominio ha deciso di rifare il tetto, e i lavori cominciano quando arriva il preventivo.</p>" for i in range(quanti)) + "</div>", "")
for n in (20, 60, 90, 120, 200):
    PAGINE[f"doc{n}.html"] = doc(n)
PAGINE["docfisso.html"] = doc(3000, 400)


async def alti(u, apri, porta):
    for n in (20, 60, 90, 120, 200):
        r = await apri(f"doc{n}.html")
        dico(f"{n} capoversi, alto {await u.js('doc.offsetHeight')} px, finestra {await u.js('innerHeight')} px", [v["n"][:40] + " (" + v["t"] + ")" for v in [*r["pagina"]["voci"].values(), *r["pagina"].get("lontane", {}).values()]])


async def scrive(u, apri, porta):
    r = await apri("docfisso.html"); await u.manda("Performance.enable")
    dico("voci", [(v["n"][:50], v["t"]) for v in r["pagina"]["voci"].values()])
    async def tempi():
        return {x["name"]: x["value"] for x in (await u.manda("Performance.getMetrics"))["metrics"]}
    async def misura_(che, secondi=8):
        a = await tempi(); await asyncio.sleep(secondi); b = await tempi()
        dico(che, " ".join(f"{k} {100 * (b[k] - a[k]) / secondi:.1f}%" for k in ("TaskDuration", "ScriptDuration", "RecalcStyleDuration", "LayoutDuration")))
        return 100 * (b["TaskDuration"] - a["TaskDuration"]) / secondi
    async def batte(che):
        await u.js("doc.focus();getSelection().selectAllChildren(doc);getSelection().collapseToEnd();1")
        await asyncio.sleep(.5)
        a = await tempi(); t0 = time.time()
        for _ in range(40):
            await u.scrivi("a"); await asyncio.sleep(.1)
        b = await tempi(); dt = time.time() - t0
        dico(che, f"{100 * (b['TaskDuration'] - a['TaskDuration']) / dt:.0f}% del processore, {1000 * (b['TaskDuration'] - a['TaskDuration']) / 40:.0f} ms a lettera, {dt/40*1000:.0f} ms fra una e l'altra")
    zero = await misura_("senza passo")
    await batte("scrive 10 lettere al secondo, senza guida")
    quale = next((int(n), v["n"]) for n, v in r["pagina"]["voci"].items() if v["t"] == "area di testo")
    for valore in ("", "approvato"):
        k = asyncio.create_task(jackA("guida", che="passo", numero=quale[0], nome=quale[1], fai="scrivi", testo="Scrivi qui", avanti="Avanti", parole=PAROLE, secondi=28, **({"valore": valore} if valore else {})))
        await asyncio.sleep(4)
        piena = await misura_(f"passo «scrivi» fermo{', con un testo da scrivere' if valore else ''}")
        await batte("scrive, con la guida")
        difetto(piena > zero + 8, "un documento lungo in un riquadro: il processore lavora sempre anche se nessuno tocca niente", f"{zero:.1f}% -> {piena:.1f}%")
        await k
    await jackA("guida", che="fine")


if __name__ == "__main__":
    corri({"alti": alti, "scrive": scrive})
