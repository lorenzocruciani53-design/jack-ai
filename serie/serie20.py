"""Pagamento veloce (1 secondo): riconosce da sola che e' andato? Con parole diverse."""
from vera import *
import base as B
B.esiti.clear()
B.LENTE["/lento1"] = (1, '{"ok":1}', "application/json")
STILE = "body{margin:0;font:16px/1.5 Arial;padding:24px}button,a.b{padding:10px 18px;font:16px Arial}"
PAGINE["cassa.html"] = pagina("Riepilogo dell'ordine", STILE, "<h1>Riepilogo dell'ordine</h1><p>Totale 49,90 €</p><form method=\"post\" action=\"/esito.html\"><button>Paga ora</button></form>", "")
PAGINE["esito.html"] = pagina("Negozio Verde", STILE, "<h1>Pagamento eseguito</h1><p>Ti abbiamo mandato la ricevuta per email.</p>", "")
PAGINE["cassa2.html"] = PAGINE["cassa.html"].replace("/esito.html", "/esito2.html")
PAGINE["esito2.html"] = pagina("Negozio Verde", STILE, "<p><a class=\"b\" href=\"/dopo.html\">Il mio account</a> <a class=\"b\" href=\"/dopo.html?c\">Carrello</a></p><h1>Pagamento eseguito</h1><p>Ti abbiamo mandato la ricevuta per email.</p>", "")
def paga_con(testo, via):
    return pagina("Riepilogo dell'ordine", STILE, '<h1>Riepilogo dell\'ordine</h1><p>Totale 49,90 €</p><button id="p">Paga ora</button>',
                  f'window.volte=0; p.onclick=async()=>{{ window.volte++; await fetch("/lento1"); document.querySelector("h1").textContent="{testo}"; {"p.remove();" if via else ""} }}')
CASI = {"p1.html": ("Pagamento riuscito", True), "p2.html": ("Grazie per il tuo ordine", True), "p3.html": ("Pagamento riuscito", False), "p4.html": ("Ordine confermato", False)}
for f, (t, via) in CASI.items():
    PAGINE[f] = paga_con(t, via)


CASI.update({"cassa.html": ("Pagamento eseguito (pagina nuova, senza link)", True), "cassa2.html": ("Pagamento eseguito (pagina nuova, coi link in cima)", True)})


async def veloce(u, apri, porta):
    for f, (testo, via) in CASI.items():
        await apri(f, vedi=False)
        v = Vera("pagare l'ordine", ai=[lambda m: {"numero": 1, "nome": "Paga ora", "sicuro": True}] * 3)
        t = asyncio.create_task(v.parte(60))
        await quando(lambda: in_vista("Controlla la cifra"), 10)
        await asyncio.sleep(1.2)
        n = len(v.righe)
        await u.clicca("Paga ora")
        await quando(lambda: t.done() or len(v.righe) > n, 10)
        dico(f"«{testo}», pulsante {'tolto' if via else 'ancora li'}", {"in chat": v.g.risposta(t.result()) if t.done() and not t.exception() else None, "passi": v.righe, "domande all'AI": len(v.domande_ai)})
        if len(v.domande_ai) > 1:
            dico("l'AI legge", v.domande_ai[-1][-420:])
        await scatta(u, "esito-" + f.split(".")[0])
        t.cancel(); await jackA("guida", che="fine"); await asyncio.sleep(.4)


if __name__ == "__main__":
    corri({"veloce": veloce})
