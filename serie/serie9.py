"""Come finisce, e con quali parole."""
from serie8 import *
import base as B
B.esiti.clear()
PAGINE["registra-hai.html"] = con_finestra("Cucina facile", "<p>Mille ricette.</p>", "Registrati", '<h2>Iscriviti gratis</h2><p><label>La tua email <input type="email" id="em"></label></p><p><button>Continua</button></p><p>Hai già un account? <a href="/in.html">Accedi</a></p>')
PAGINE["registra-pw.html"] = con_finestra("Cucina facile", "<p>Mille ricette.</p>", "Registrati", '<h2>Iscriviti gratis</h2><p><label>La tua email <input type="email" id="em"></label></p><p><label>Password <input type="password"></label></p><p><button>Continua</button></p>')


async def fino(u, apri, file, vuole, pulsante, clic=3):
    await apri(file, vedi=False)
    v = Vera(vuole, ai=[scegli(pulsante)] * 8)
    t = asyncio.create_task(v.parte(70))
    await quando(lambda: (pc_browser._MANI.get(f"m{MIA.get()}") or {}).get("guida"), 15)
    await asyncio.sleep(1.3)
    for giro in range(clic):
        if t.done():
            break
        if (await u.js("d.className")) == "su":
            break
        await u.clicca(pulsante)
        await asyncio.sleep(4.8)
    n = await u.js("[aperte, chiuse, d.className]")
    fine = v.g.risposta(t.result()) if t.done() else "(la guida va avanti)"
    dico(f"{file} «{vuole}»", {"aperte": n[0], "chiuse da Jack": n[1], "adesso": n[2], "in chat": fine, "passi": v.righe})
    t.cancel()


async def app2(u, apri, porta): await fino(u, apri, "app.html", "scaricare l'app", "Scarica l'app")
async def reg1(u, apri, porta): await fino(u, apri, "registra.html", "registrarmi", "Registrati")
async def reg2(u, apri, porta): await fino(u, apri, "registra.html", "creare un account", "Registrati")
async def reg3(u, apri, porta): await fino(u, apri, "registra-hai.html", "creare un account", "Registrati")
async def reg4(u, apri, porta): await fino(u, apri, "registra-pw.html", "registrarmi", "Registrati")
async def reg5(u, apri, porta): await fino(u, apri, "registra-en.html", "registrarmi", "Get started")
if __name__ == "__main__":
    corri({"app2": app2, "reg1": reg1, "reg2": reg2, "reg3": reg3, "reg4": reg4, "reg5": reg5})
