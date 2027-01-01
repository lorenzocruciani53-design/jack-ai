"""Che cosa preme «Fallo tu»; di chi e' il riquadro con la password; quale scheda si segue."""
import asyncio, json, re, sys, time
import vero
from vero import PAGINE, Prova, G, jackA, disegnata, lancia
from sito_guida import scegli
from v2 import testa, chiudi

def bottone(nome, dopo):
    return f"""<button onclick="document.body.innerHTML='<h1>{dopo}</h1><a href=/altro>Home</a>';fetch('/premuto/{re.sub(r'[^a-zA-Z]', '', nome)}')">{nome}</button>"""
PREMUTI = []
class Premuto(vero.Sito):
    def do_GET(self):
        if self.path.startswith("/premuto/"):
            PREMUTI.append(self.path.rsplit("/", 1)[-1])
        super().do_GET()
vero.Sito = Premuto

PAGINE["altro"] = testa("Altro") + "<h1>Altro</h1></body></html>"
PAGINE["conto"] = testa("Il mio account - Verdolini") + "<h1>Il mio account</h1><p>Se chiudi l'account perdi tutto per sempre.</p>" + bottone("Chiudi definitivamente", "Account chiuso") + '<a href="/altro">Esci</a></body></html>'
PAGINE["disattiva"] = testa("Il mio account - Verdolini") + "<h1>Il mio account</h1>" + bottone("Disattiva account", "Account disattivato") + '<a href="/altro">Esci</a></body></html>'
PAGINE["checkout/pagamento"] = testa("Pagamento - Verdolini Shop") + """<h1>Pagamento</h1><p>Totale 49,90 €</p><label>Numero della carta<input autocomplete="cc-number" value="4242424242424242"></label><label>Scadenza<input autocomplete="cc-exp" value="12/30"></label>
<label>CVV<input autocomplete="cc-csc" value="123"></label>""" + bottone("Conferma", "Hai pagato 49,90 €") + '<a href="/altro">Torna al negozio</a></body></html>'
PAGINE["mutuo"] = testa("Richiesta di finanziamento - Verdolini") + """<h1>Richiesta di finanziamento</h1><form onsubmit="return false"><label>Importo<input value="5000"></label><br>
<label><input type="checkbox" required id="c">Accetto il contratto e la clausola di recesso</label><br><button>Invia richiesta</button></form><a href="/altro">Home</a></body></html>"""


async def fallo_tu(u, base):
    """l'utente preme «Fallo tu»: Jack clicca davvero?"""
    for frase, pagina, nome in (("guidami a chiudere il mio account", "conto", "Chiudi definitivamente"), ("guidami a disattivare il mio account", "disattiva", "Disattiva account"),
                                ("dove clicco per confermare l'acquisto?", "checkout/pagamento", "Conferma")):
        PREMUTI.clear()
        p = Prova(base, scegli(nome))
        r = G.chiede(frase)
        from dataclasses import replace
        t = asyncio.create_task(p.guida(replace(r, modo="guida", se_aperta=True), pagina, 15))
        await disegnata()
        await asyncio.sleep(.8)
        await u.segui(pagina)
        await u.foto("foto-fallo-" + pagina.split("/")[0])
        print("   nuvoletta:", {k: v for k, v in p.g.per_il_pc(p.g.ora, 1).items() if k in ("testo", "perche", "nome", "fallo", "tinta")})
        await jackA("guida", che="detto", parola="fallo")
        await asyncio.sleep(3)
        print("   gesto di Jack:", [(n, x.get("ok"), str(x.get("testo") or x.get("errore") or "")[:160]) for n, x in p.gesti])
        print("   il sito ha ricevuto:", PREMUTI, "| nella pagina adesso:", await u.js("document.body.innerText.slice(0,80)"))
        await chiudi(t)


async def contratto(u, base):
    """la casella del contratto con «Fallo tu»"""
    p = Prova(base, scegli("Invia richiesta"))
    t = asyncio.create_task(p.guida(G.Richiesta("guida", "mandare la richiesta di finanziamento", se_aperta=True), "mutuo", 15))
    await disegnata()
    await asyncio.sleep(.8)
    await u.segui("mutuo")
    await u.foto("foto-contratto")
    print("   nuvoletta:", {k: v for k, v in p.g.per_il_pc(p.g.ora, 1).items() if k in ("testo", "perche", "nome", "fallo", "tinta")})
    await jackA("guida", che="detto", parola="fallo")
    await asyncio.sleep(2.5)
    print("   spuntata da Jack:", await u.js("document.getElementById('c').checked"), [(n, x.get("ok")) for n, x in p.gesti])
    await chiudi(t)

if __name__ == "__main__":
    asyncio.run(lancia([fallo_tu, contratto]))
