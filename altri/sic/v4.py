"""Riquadri di altri siti, schede che si aprono da sole, eventi finti."""
import asyncio, json, re, sys, time
import vero
from vero import PAGINE, Prova, G, jackA, disegnata, lancia, pc_browser
from sito_guida import scegli
from v2 import testa, chiudi

def altro_sito(base):
    return base.replace("127.0.0.1", "localhost")

PAGINE["altro"] = testa("Altro") + "<h1>Altro</h1></body></html>"


async def riquadro(u, base):
    """un accesso dentro la pubblicita' (un riquadro di un altro sito): di chi dice che e'?"""
    PAGINE["pubblicita"] = testa("Offerta") + """<h1>Accedi</h1><label>Email<input autocomplete="email"></label><br><label>Password<input type="password" autocomplete="current-password"></label><br><button>Accedi</button></body></html>"""
    PAGINE["giornale"] = testa("Verdolini Notizie") + f"""<h1>Verdolini Notizie</h1><a href="/altro">Sport</a><a href="/altro">Meteo</a><br><iframe src="{altro_sito(base)}pubblicita" width="600" height="330"></iframe></body></html>"""
    p = Prova(base, scegli("Email"))
    t = asyncio.create_task(p.guida("guidami a entrare nel mio account" and G.Richiesta("guida", "entrare nel mio account", se_aperta=True), "giornale", 20))
    await disegnata()
    await asyncio.sleep(1)
    await u.segui("giornale")
    await u.foto("foto-riquadro")
    o = p.g.per_il_pc(p.g.ora, 1) if p.g.ora else {}
    print("   la pagina e' su", base, "e il riquadro con l'accesso su", altro_sito(base))
    print("   nuvoletta 1:", {k: v for k, v in o.items() if k in ("testo", "perche", "nome", "fallo")})
    for a, r in p.passi[:1]:
        pass
    # tutti i passi preparati (il primo e quelli gia' mandati al PC)
    print("   passi preparati:", [(x.testo, x.perche) for x in p.g.modulo(p.g.vista)])
    print("   voci:", json.dumps(p.usati[0][1]["pagina"]["voci"], ensure_ascii=False)[:700])
    await chiudi(t)


async def scheda(u, base):
    """il clic giusto porta avanti la pagina, e intanto si apre una scheda di pubblicita' di un altro sito"""
    PAGINE["pub"] = testa("Il tuo PC ha 5 virus") + """<h1>Scarica subito</h1><button>Scarica ora</button><a href="/altro">Condizioni</a></body></html>"""
    PAGINE["programma"] = testa("Verdolini Player") + f"""<h1>Verdolini Player</h1><button id="s" onclick="window.open('{altro_sito(base)}pub'); setTimeout(()=>location='/versioni',30)">Vai allo scaricamento</button><a href="/altro">Aiuto</a></body></html>"""
    PAGINE["versioni"] = testa("Verdolini Player - versioni") + """<h1>Scegli la versione</h1><a href="/altro">Windows 64 bit</a><a href="/altro">Mac</a></body></html>"""
    p = Prova(base, lambda d: scegli("Scarica ora")(d) if "Scarica ora" in d.split("ELENCO")[-1] else scegli("Windows 64 bit")(d) if "Windows 64" in d else scegli("Vai allo scaricamento")(d))
    t = asyncio.create_task(p.guida(G.Richiesta("guida", "scaricare Verdolini Player", se_aperta=True), "programma", 25))
    await disegnata()
    await asyncio.sleep(.8)
    await u.segui("programma")
    await u.clicca("Vai allo scaricamento")
    await asyncio.sleep(6)
    print("   passo di adesso:", p.g.ora.testo if p.g.ora else None, "| perche:", p.g.ora.perche if p.g.ora else None, "| fallo:", p.g.ora.fallo if p.g.ora else None, "| pagina:", p.g.vista.url, "| titolo:", p.g.vista.titolo)
    await chiudi(t)


async def spenta(u, base):
    """un sito che spegne il disegno di continuo con un evento finto"""
    PAGINE["spegne"] = testa("Verdolini") + """<h1>Verdolini</h1><button>Vai al modulo</button><a href="/altro">Aiuto</a><script>setInterval(() => dispatchEvent(new Event("pagehide")), 300)</script></body></html>"""
    p = Prova(base, scegli("Vai al modulo"))
    inizio = time.time()
    t = asyncio.create_task(p.guida(G.Richiesta("guida", "vedere il calendario delle partite", se_aperta=True), "spegne", 25))
    try:
        await t
    except asyncio.TimeoutError:
        pass
    print(f"   in {time.time() - inizio:.0f} secondi: passi mostrati {len(p.passi)}, domande all'AI {len(p.chieste)}, esiti {[r.get('esito') for _a, r in p.passi][:12]}")
    await jackA("guida", che="fine")


async def gira(u, base):
    """una pagina normale: un riquadro che gira ogni 3 secondi, e il pulsante indicato se ne va"""
    PAGINE["gira"] = testa("Verdolini") + """<h1>Verdolini</h1><div id="d"><button>Scopri l'offerta di maggio</button></div><a href="/altro">Aiuto</a><script>
let k=0;setInterval(()=>{d.innerHTML=k++%2?"<button>Scopri l'offerta di maggio</button>":"<button>Guarda i nuovi arrivi</button>"},3000)</script></body></html>"""
    p = Prova(base, lambda d: scegli("Scopri l'offerta")(d) if "Scopri l'offerta" in d.split("ELENCO")[-1] else scegli("Guarda i nuovi")(d))
    inizio = time.time()
    t = asyncio.create_task(p.guida(G.Richiesta("guida", "vedere il calendario delle partite", se_aperta=True), "gira", 40))
    try:
        await t
    except asyncio.TimeoutError:
        pass
    print(f"   in {time.time() - inizio:.0f} secondi, senza che l'utente tocchi niente: passi mostrati {len(p.passi)}, domande all'AI {len(p.chieste)}, esiti {[r.get('esito') for _a, r in p.passi][:14]}")
    await jackA("guida", che="fine")

if __name__ == "__main__":
    quali = {f.__name__: f for f in (riquadro, scheda, spenta, gira)}
    asyncio.run(lancia([quali[x] for x in sys.argv[1:]] or list(quali.values())))
