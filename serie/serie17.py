"""Ultime: lista da 100 «Elimina» con l'AI, la mail che arriva dopo 3,5 s, la fine di un passo ancora in attesa, doppio passaggio."""
from serie15 import *
import base as B
B.esiti.clear()
RIGA = "body{margin:0;font:16px/1.5 Arial;padding:24px}button{padding:10px 18px;font:16px Arial}.riga{display:flex;gap:20px;height:44px;width:520px}.riga b{flex:1}"
PAGINE["liste100.html"] = pagina("Le tue liste", RIGA, "<h1>Le tue liste</h1>" + "".join(f'<div class="riga"><b>Lista {i}</b><button id="b{i}">Elimina</button></div>' for i in range(1, 101)), "")
PAGINE["elencob.html"] = PAGINE["elenco.html"]


async def cento_elimina(u, apri, porta):
    await apri("liste100.html", vedi=False)
    v = Vera("eliminare la lista 37", ai=[lambda m: {"numero": next((int(r.split(".")[0]) for r in m[-1]["content"].split("\n") if ". Elimina (" in r), 0), "nome": "Elimina", "sicuro": True}] * 5)
    t = asyncio.create_task(v.parte(40))
    await quando(lambda: t.done() or (pc_browser._MANI.get(f"m{MIA.get()}") or {}).get("guida"), 15); await asyncio.sleep(2)
    q = (pc_browser._MANI[f"m{MIA.get()}"].get("guida") or {}).get("a") or {}
    dico("quello che vede l'AI", [r for r in v.domande_ai[0].split("\n") if re.match(r"\d+\. ", r)] if v.domande_ai else "nessuna domanda")
    s = (await segni(u)).get("segno") or [None]
    dove = await u.js(f"(()=>{{const y={s[0][1] + s[0][3] / 2};const r=[...document.querySelectorAll('.riga')].find(r=>{{const q=r.getBoundingClientRect();return y>=q.top&&y<=q.bottom}});return r?r.children[0].textContent:''}})()") if s[0] else None
    await scatta(u, "elimina-100")
    dico("la guida dice", [q.get("testo"), q.get("perche")]); difetto(bool(dove) and dove != "Lista 37", "«eliminare la lista 37» in un elenco di 100: il riquadro sta su", dove)
    t.cancel()


async def dopo(u, apri, porta):
    await apri("elencob.html", vedi=False)
    v = Vera("eliminare la mail di Enel", ai=[lambda m: {"numero": next((int(r.split(".")[0]) for r in m[-1]["content"].split("\n") if ". Elimina (" in r and "Enel" in r), 0), "nome": "Elimina", "sicuro": True}] * 5, attesa_ai=5)
    t = asyncio.create_task(v.parte(40))
    await quando(lambda: v.domande_ai, 6); await asyncio.sleep(3.5); await u.js("arriva();1")
    await quando(lambda: t.done() or (pc_browser._MANI.get(f"m{MIA.get()}") or {}).get("guida"), 20); await asyncio.sleep(2)
    q = (pc_browser._MANI[f"m{MIA.get()}"].get("guida") or {}).get("a") or {}
    dove = await riga_indicata(u)
    difetto(dove not in ("Enel", None, ""), "la mail arriva 3,5 secondi dopo la domanda all'AI (ha gia' riguardato): il riquadro sta su", [q.get("testo"), q.get("perche"), dove])
    t.cancel()


if __name__ == "__main__":
    corri({"cento_elimina": cento_elimina, "dopo": dopo})
