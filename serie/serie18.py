"""Che cosa scrive la nuvoletta quando ci sono tanti pulsanti uguali: di quale riga e'? Anche quando non si annulla?"""
from serie15 import *
import base as B
B.esiti.clear()
RIGA = "body{margin:0;font:16px/1.5 Arial;padding:24px}button{padding:10px 18px;font:16px Arial}.riga{display:flex;gap:20px;height:44px;width:620px}.riga b{flex:1}"
PAGINE["agenda.html"] = pagina("Rubrica", RIGA, "<h1>Rubrica</h1>" + "".join(f'<div class="riga"><b>{n}</b><button>Modifica</button><button>Elimina</button></div>' for n in ("Anna Verdi", "Bruno Bianchi", "Carla Neri", "Dario Gialli")), "")


async def dice(u, apri, porta):
    for obiettivo, nome in (("modificare il contatto di Carla", "Modifica"), ("eliminare il contatto di Carla", "Elimina")):
        await apri("agenda.html", vedi=False)
        v = Vera(obiettivo, ai=[lambda m: {"numero": next((int(r.split(".")[0]) for r in m[-1]["content"].split("\n") if f". {nome} (" in r and "Carla" in r), 0), "nome": nome, "sicuro": True}] * 5)
        t = asyncio.create_task(v.parte(30))
        await quando(lambda: t.done() or (pc_browser._MANI.get(f"m{MIA.get()}") or {}).get("guida"), 15); await asyncio.sleep(1.5)
        q = (pc_browser._MANI[f"m{MIA.get()}"].get("guida") or {}).get("a") or {}
        await scatta(u, f"dice-{nome}")
        dico(obiettivo, {"testo": q.get("testo"), "perche": q.get("perche"), "domande all'AI": len(v.domande_ai)})
        difetto("Carla" not in f"{q.get('testo')} {q.get('perche')}", f"«{obiettivo}»: la nuvoletta non dice di quale riga e'", [q.get("testo"), q.get("perche")])
        t.cancel(); await jackA("guida", che="fine"); await asyncio.sleep(.4)


if __name__ == "__main__":
    corri({"dice": dice})
