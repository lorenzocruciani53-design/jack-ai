from serie15 import *
import base as B
B.esiti.clear()
async def intera2(u, apri, porta):
    for quando_arriva in (1.0, 3.5):
        await apri("elenco.html", vedi=False)
        def ai(m):
            return {"numero": next((int(r.split(".")[0]) for r in m[-1]["content"].split("\n") if ". Elimina (" in r and "Enel" in r), 0), "nome": "Elimina", "sicuro": True}
        v = Vera("eliminare la mail di Enel", ai=[ai] * 5, attesa_ai=5)
        t = asyncio.create_task(v.parte(40))
        await quando(lambda: v.domande_ai, 6)
        await asyncio.sleep(quando_arriva)
        await u.js("arriva();1")
        await quando(lambda: t.done() or (pc_browser._MANI.get(f"m{MIA.get()}") or {}).get("guida"), 20)
        await asyncio.sleep(2)
        if t.done():
            dico("finita", v.g.risposta(t.result()) if not t.exception() else repr(t.exception()))
        q = (pc_browser._MANI[f"m{MIA.get()}"].get("guida") or {}).get("a") or {}
        dove = await riga_indicata(u)
        await scatta(u, f"intera-{quando_arriva}")
        dico("chiesto all'AI", v.domande_ai[0][-700:] if v.domande_ai else "")
        dico("la guida dice", [q.get("testo"), q.get("perche")]); dico("il riquadro sta sulla riga", dove); dico("domande all'AI", len(v.domande_ai)); dico("chiamate al PC", [(che, x.get("esito"), x.get("errore")) for _t, che, a, x in v.registro])
        difetto(dove not in ("Enel", None, ""), f"«eliminare la mail di Enel»: {quando_arriva}s dopo la domanda all'AI arriva una mail, e la guida mette il riquadro su «Elimina» di un'altra riga", [q.get("testo"), q.get("perche"), dove])
        if dove and dove != "Enel":
            s = (await segni(u))["segno"][0]
            await u.clic(s[0] + s[2] / 2, s[1] + s[3] / 2); await asyncio.sleep(.5)
            dico("l'utente clicca dentro il riquadro", await u.js("document.title"))
        t.cancel(); await jackA("guida", che="fine"); await asyncio.sleep(.5)


if __name__ == "__main__":
    corri({"intera2": intera2})
