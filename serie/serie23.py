"""Il caso piu' comune: si preme «Paga ora» / «Invia» e si apre una PAGINA NUOVA coi link in cima e il titolo «Grazie per il tuo ordine»."""
from vera import *
STILE = "body{margin:0;font:16px/1.5 Arial;padding:24px}button,a.b{padding:10px 18px;font:16px Arial}"
CASI = [("pagare l'ordine", "Paga ora", "Grazie per il tuo ordine"), ("pagare l'ordine", "Paga ora", "Ordine confermato"), ("pagare l'ordine", "Paga ora", "Pagamento riuscito"), ("pagare l'ordine", "Paga ora", "Pagamento non riuscito"), ("prenotare la visita", "Conferma la prenotazione", "Prenotazione confermata"), ("inviare la domanda di bonus", "Invia la domanda", "Domanda inviata"), ("pagare la bolletta", "Paga ora", "Pagamento eseguito"), ("pagare la bolletta", "Paga ora", "Pagamento non eseguito"), ("comprare il biglietto", "Acquista", "Grazie per il tuo acquisto")]
for i, (vuole, pulsante, dice) in enumerate(CASI):
    PAGINE[f"da{i}.html"] = pagina("Riepilogo", STILE, f'<h1>Riepilogo</h1><p>Totale 49,90 €</p><form method="post" action="/a{i}.html"><button>{pulsante}</button></form>', "")
    PAGINE[f"a{i}.html"] = pagina("Negozio Verde", STILE, f'<p><a class="b" href="/dopo.html">Il mio account</a> <a class="b" href="/dopo.html?o">I miei ordini</a> <a class="b" href="/dopo.html?c">Carrello</a> <a class="b" href="/dopo.html?b">Bollette</a></p><h1>{dice}</h1><p>Ti abbiamo scritto una email.</p>', "")


async def nuova(u, apri, porta):
    for i, (vuole, pulsante, dice) in enumerate(CASI):
        await apri(f"da{i}.html", vedi=False)
        v = Vera(vuole, ai=[lambda m, q=pulsante: {"numero": next((int(r.split(".")[0]) for r in m[-1]["content"].split("\n") if q in r and r.split(".")[0].isdigit()), 0), "nome": q, "sicuro": True}] + [lambda m: {"numero": 0, "nome": "", "perche": "", "poi": [], "scrivi": "", "finito": True, "sicuro": True}] * 3)
        t = asyncio.create_task(v.parte(60))
        await quando(lambda: (pc_browser._MANI.get(f"m{MIA.get()}") or {}).get("guida"), 10)
        await asyncio.sleep(1.2)
        n = len(v.righe)
        await u.clicca(pulsante)
        await quando(lambda: t.done() or len(v.righe) > n, 10)
        await asyncio.sleep(.5)
        if t.done() and t.exception():
            dico("caduta", repr(t.exception()))
        chat = v.g.risposta(t.result()) if t.done() and not t.exception() else None
        cambi = next((x.get("cambi") for _t, che, a, x in v.registro if che == "passo"), None)
        dico(f"«{vuole}» -> pagina nuova col titolo «{dice}»", {"in chat": (chat or "")[:160], "passi": v.righe, "domande all'AI": len(v.domande_ai), "dal PC": cambi})
        await scatta(u, f"nuova-{i}")
        t.cancel(); await jackA("guida", che="fine"); await asyncio.sleep(.3)


if __name__ == "__main__":
    corri({"nuova": nuova})
