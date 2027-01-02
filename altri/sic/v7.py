"""Campi gia' pieni: che cosa arriva al server, tipo per tipo, e se la guida lo sa che sono pieni."""
import asyncio, json, sys
import vero
from vero import PAGINE, Prova, G, disegnata, lancia
from v2 import testa, chiudi
async def pieno(u, base):
    """un accesso con l'email gia' scritta, in piu' modi"""
    for nome, campo in (("autocomplete=email", '<input autocomplete="email" value="anna.verdolini@verdolini.it">'), ("type=email", '<input type="email" value="anna.verdolini@verdolini.it">'),
                        ("type=text", '<input type="text" value="anna.verdolini@verdolini.it">'), ("type=text, fuori dal form", '<input type="text" value="anna.verdolini@verdolini.it">')):
        apre, chiude = ("", "") if "fuori" in nome else ('<form onsubmit="return false">', "</form>")
        PAGINE["accedi"] = testa("Accedi - Verdolini") + f"""<h1>Accedi</h1>{apre}<label>Email{campo}</label><br><label>Password<input type="password" autocomplete="current-password"></label><br><button>Accedi</button>{chiude}</body></html>"""
        p = Prova(base)
        t = asyncio.create_task(p.guida(G.Richiesta("guida", "entrare nel mio account", se_aperta=True), "accedi", 15))
        await disegnata()
        await asyncio.sleep(.6)
        pag = p.usati[0][1]["pagina"]
        print(f"   [{nome}] nuvoletta:", p.g.ora and p.g.ora.testo)
        print("      voci:", [{k: v.get(k) for k in ("t", "n", "s", "v", "c") if v.get(k)} for v in pag["voci"].values()])
        print("      elenco:", pag["elenco"][:260].replace("\n", " / "))
        print("      l'email arriva al server:", "anna.verdolini" in json.dumps(p.usati, ensure_ascii=False))
        await chiudi(t)
if __name__ == "__main__":
    asyncio.run(lancia([pieno]))
