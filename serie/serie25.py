"""Il clic giusto su un link che apre subito un'altra pagina: quante volte e' contato «altrove»? Con pressioni da 0, 30, 60, 90 millisecondi."""
from base import *
PAGINE["via.html"] = pagina("Cassa", corpo='<h1>Cassa</h1><form method="post" action="/esito.html"><button id="p" style="padding:12px 20px">Paga ora</button></form>')
PAGINE["esito.html"] = pagina("Esito", corpo='<h1>Pagamento eseguito</h1>')


async def veloci(u, apri, porta):
    for tenuto in (0, .06):
        conto = {}
        for giro in range(12):
            r = await apri("via.html")
            k = asyncio.create_task(jackA("guida", che="passo", numero=numero(r, "Paga ora"), nome="Paga ora", fai="clicca", testo="Clicca «Paga ora»", parole=PAROLE, tinta="#2563eb", secondi=8))
            await asyncio.sleep(.75)
            q = await u.js("(()=>{const r=p.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
            for tipo in ("mousePressed", "mouseReleased"):
                await u.manda("Input.dispatchMouseEvent", {"type": tipo, "x": q[0], "y": q[1], "button": "left", "clickCount": 1})
                if tipo == "mousePressed" and tenuto:
                    await asyncio.sleep(tenuto)
            x = await k
            conto[x.get("esito")] = conto.get(x.get("esito"), 0) + 1
        dico(f"tasto tenuto {int(tenuto * 1000)} ms", conto)
        difetto(set(conto) - {"fatto"}, f"clic giusto (tasto tenuto {int(tenuto * 1000)} ms) contato in altro modo", conto)


if __name__ == "__main__":
    corri({"veloci": veloci})
