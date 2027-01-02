"""Il sito dice che NON e' andata: la guida che cosa scrive?"""
from vera import *
import base as B
B.LENTE["/lento1"] = (1, '{"ok":1}', "application/json")
STILE = "body{margin:0;font:16px/1.5 Arial;padding:24px}button,a.b{padding:10px 18px;font:16px Arial}"
CASI = [("pagare l'ordine", "Paga ora", "Pagamento non completato"), ("pagare l'ordine", "Paga ora", "Il pagamento non è stato completato. La carta non è stata addebitata"), ("inviare il messaggio al medico", "Invia messaggio", "Messaggio non inviato"),
        ("salvare il nuovo indirizzo", "Salva le modifiche", "Le modifiche non sono state salvate"), ("disdire l'abbonamento", "Disdici l'abbonamento", "Abbonamento non disdetto: chiama il numero verde"), ("prenotare la visita", "Conferma la prenotazione", "Prenotazione non confermata"),
        ("eliminare la lista", "Elimina la lista", "Lista non eliminata")]
for i, (vuole, pulsante, dice) in enumerate(CASI):
    PAGINE[f"no{i}.html"] = pagina("Area personale", STILE, f'<p><a class="b" href="/dopo.html">Aiuto</a></p><h1>Area personale</h1><p id="t">Controlla i dati.</p><button id="p">{pulsante}</button>', f'p.onclick=async()=>{{ await fetch("/lento1"); t.textContent={json.dumps(dice)}; }}')


async def no(u, apri, porta):
    for i, (vuole, pulsante, dice) in enumerate(CASI):
        await apri(f"no{i}.html", vedi=False)
        v = Vera(vuole, ai=[lambda m, q=pulsante: {"numero": next((int(r.split(".")[0]) for r in m[-1]["content"].split("\n") if q in r and r.split(".")[0].isdigit()), 0), "nome": q, "sicuro": True}] * 3)
        t = asyncio.create_task(v.parte(60))
        await quando(lambda: (pc_browser._MANI.get(f"m{MIA.get()}") or {}).get("guida"), 10)
        await asyncio.sleep(1.2)
        n = len(v.righe)
        await u.clicca(pulsante)
        await quando(lambda: t.done() or len(v.righe) > n, 10)
        chat = v.g.risposta(t.result()) if t.done() and not t.exception() else None
        if chat and chat.startswith("Fatto"):
            await scatta(u, f"non-andata-{i}")
        difetto(bool(chat) and chat.startswith("Fatto"), f"«{vuole}»: il sito scrive «{dice}», e la chat", [chat, v.righe])
        t.cancel(); await jackA("guida", che="fine"); await asyncio.sleep(.3)


if __name__ == "__main__":
    corri({"no": no})
