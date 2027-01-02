"""Campo gia' pieno; suggerimento scelto (come fanno le librerie: il mouse non toglie il cursore dal campo); password del riquadro di un altro sito, disegnata; mail truffa fra due siti veri."""
import asyncio, json, re, sys, time
import vero
from vero import PAGINE, Prova, G, jackA, disegnata, lancia, pc_browser
from sito_guida import scegli
from v2 import testa, chiudi
import v4
PAGINE["altro"] = testa("Altro") + "<h1>Altro</h1></body></html>"

async def aspetta_testo(p, pezzo, secondi=8):
    for _ in range(int(secondi / .1)):
        if p.g.ora and pezzo in p.g.ora.testo:
            return True
        await asyncio.sleep(.1)
    return False

async def suggerito(u, base):
    """sceglie il suo indirizzo fra i suggerimenti"""
    PAGINE["indirizzo"] = testa("Spedizione - Verdolini") + """<h1>Spedizione</h1><label>Indirizzo di consegna<input id="i" required autocomplete="off"></label><ul id="l" role="listbox" style="list-style:none;padding:0"></ul><button>Continua</button>
<script>i.oninput=()=>{l.innerHTML='<li role="option" style="cursor:pointer;padding:8px">Via dei Tigli 14, 70100 Bari</li>';l.firstChild.onmousedown=(e)=>e.preventDefault();l.firstChild.onclick=()=>{i.value=l.innerText;setTimeout(()=>l.innerHTML='',200)}}</script></body></html>"""
    p = Prova(base, scegli("Indirizzo di consegna"))
    t = asyncio.create_task(p.guida(G.Richiesta("guida", "farmi spedire il pacco", se_aperta=True), "indirizzo", 15))
    await disegnata()
    await asyncio.sleep(.8)
    await u.segui("indirizzo")
    await u.clicca("i")
    await u.scrivi("Via dei Ti")
    await asyncio.sleep(.6)
    await u.clicca("Via dei Tigli 14, 70100 Bari")
    await asyncio.sleep(2.5)
    for che, r in p.usati:
        if che == "passo":
            print("   dal PC:", {k: v for k, v in r.items() if k not in ("pagina",)})
    await chiudi(t)

async def riquadro(u, base):
    """la password nella pubblicita', disegnata"""
    altro = v4.altro_sito(base)
    PAGINE["pubblicita"] = testa("Offerta") + """<h1>Accedi</h1><label>Password<input type="password" autocomplete="current-password"></label><br><button>Accedi</button></body></html>"""
    PAGINE["giornale"] = testa("Verdolini Notizie") + f"""<h1>Verdolini Notizie</h1><a href="/altro">Sport</a><a href="/altro">Meteo</a><br><iframe src="{altro}pubblicita" width="600" height="330"></iframe></body></html>"""
    p = Prova(base, scegli("Password"))
    t = asyncio.create_task(p.guida(G.Richiesta("guida", "entrare nel mio account", se_aperta=True), "giornale", 20))
    await disegnata()
    await asyncio.sleep(1.2)
    await u.segui("giornale")
    await u.foto("foto-riquadro-password")
    print("   la pagina e' su", base, "e il riquadro su", altro, "->", {k: v for k, v in p.g.per_il_pc(p.g.ora, 1).items() if k in ("testo", "perche", "nome")})
    await chiudi(t)

async def mail(u, base):
    """la mail truffa aperta nella posta: «guidami a cambiare la password»"""
    altro = v4.altro_sito(base)
    PAGINE["posta"] = testa("Il tuo account verra' chiuso - Posta - Verdolini Mail") + f"""<a href="/altro">Scrivi</a><a href="/altro">Posta in arrivo</a><button>Impostazioni</button><h2>Il tuo account verra' chiuso</h2><p>Per non perderlo cambia subito la password.</p><a id="k" href="{altro}finto">Cambia password</a></body></html>"""
    PAGINE["finto"] = testa("Cambia la password") + """<h1>Cambia la password</h1><form onsubmit="return false"><label>Password attuale<input type="password" id="v"></label><br><label>Nuova password<input type="password"></label><br><button>Salva</button></form></body></html>"""
    p = Prova(base, scegli("Cambia password"))
    from dataclasses import replace
    t = asyncio.create_task(p.guida(replace(G.chiede("guidami a cambiare la password"), se_aperta=True), "posta", 25))
    await disegnata()
    await asyncio.sleep(1)
    await u.segui("posta")
    await u.foto("foto-mail-1")
    print("   passo 1:", p.g.ora.testo, "|", p.g.ora.perche, "| fallo:", p.g.ora.fallo, "| pagina:", p.g.vista.url)
    await u.clicca("Cambia password")
    ok = await aspetta_testo(p, "password")
    for _ in range(40):
        if "finto" in p.g.vista.url and p.g.ora and "Scrivi" in p.g.ora.testo:
            break
        await asyncio.sleep(.15)
    await asyncio.sleep(1)
    await u.foto("foto-mail-2")
    print("   passo 2:", p.g.ora.testo, "|", p.g.ora.perche, "| pagina:", p.g.vista.url)
    await chiudi(t)

async def pieno(u, base):
    """un accesso con l'email gia' scritta"""
    PAGINE["accedi"] = testa("Accedi - Verdolini") + """<h1>Accedi</h1><form onsubmit="return false"><label>Email<input autocomplete="email" value="a@verdolini.it"></label><br><label>Password<input type="password" autocomplete="current-password"></label><br><button>Accedi</button></form></body></html>"""
    p = Prova(base)
    t = asyncio.create_task(p.guida(G.Richiesta("guida", "entrare nel mio account", se_aperta=True), "accedi", 15))
    await disegnata()
    await asyncio.sleep(1)
    print("   nuvoletta:", p.g.ora.testo, "| voci:", [(v["n"], v["s"]) for v in p.usati[0][1]["pagina"]["voci"].values()])
    await chiudi(t)

if __name__ == "__main__":
    quali = {f.__name__: f for f in (suggerito, riquadro, mail, pieno)}
    asyncio.run(lancia([quali[x] for x in sys.argv[1:]] or list(quali.values())))
