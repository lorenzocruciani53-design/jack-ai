"""Difetto 13 a) Invio al posto di «Accedi»; b) email e password in due tempi, allo stesso indirizzo. Motore, PC e browser veri."""
from vero import *
STILE = '<style nonce="x">body{margin:40px;font:16px/1.6 Arial}label{display:block;margin:10px 0}input{display:block;padding:8px;width:260px}button{padding:10px 18px;margin-top:14px}a{margin-right:18px}[hidden]{display:none}</style>'
def html(titolo, corpo, js=""): return f'<!doctype html><html lang="it"><head><meta charset="utf-8"><title>{titolo}</title>{STILE}</head><body>{corpo}<script nonce="x">{js}</script></body></html>'
PAGINE["acc.html"] = html("Accedi · Verdolini", '<h1>Accedi</h1><form id="f"><label>Email<input type="email" autocomplete="email"></label><label>Password<input id="p" type="password" autocomplete="current-password"></label><button>Accedi</button></form>', 'f.onsubmit=(e)=>{e.preventDefault();location.href="/dentro.html"}')
PAGINE["dentro.html"] = html("Il mio conto · Verdolini", '<h1>Ciao Marta</h1><p><a href="/fatt.html">Le tue fatture</a> <a href="/x4">Dati personali</a> <a href="/x5">Esci</a></p>')
PAGINE["dentro2.html"] = html("Verdolini", '<h1>Le novità per te</h1><p><a href="/x4">Film</a> <a href="/x5">Serie</a></p>')
PAGINE["acc2.html"] = PAGINE["acc.html"].replace("/dentro.html", "/dentro2.html")
PAGINE["fatt.html"] = html("Le tue fatture · Verdolini", '<h1>Le tue fatture</h1><p>Gennaio 61,40 €</p>')
PAGINE["due.html"] = html("Accedi · Verdolini", '<h1>Accedi</h1><form id="f"><label id="a">Email<input id="e" type="email" autocomplete="username"></label><label id="c" hidden>Password<input id="p" type="password" autocomplete="current-password"></label><button id="b">Avanti</button></form>',
    'let t=0;f.onsubmit=(e)=>{e.preventDefault();if(t++){location.href="/dentro.html"}else setTimeout(()=>{c.hidden=false;b.textContent="Accedi"},250)}')
PAGINE["due2.html"] = html("Accedi · Verdolini", '<h1>Accedi</h1><form id="f"><label id="a">Email<input id="e" type="email" autocomplete="username"></label><label id="c" hidden>Password<input id="p" type="password" autocomplete="current-password"></label><button id="b">Avanti</button></form>',
    'let t=0;f.onsubmit=(e)=>{e.preventDefault();if(t++){location.href="/dentro.html"}else setTimeout(()=>{c.hidden=false;a.hidden=true;b.textContent="Accedi"},250)}')
async def invio(u, a):   # scrive la password e preme Invio
    await u.js("document.querySelector('input[type=password]').focus()"); await asyncio.sleep(.1)
    await u.scrivi("Verdolini1"); await asyncio.sleep(.2)
    for t in ("keyDown", "keyUp"): await u.manda("Input.dispatchKeyEvent", {"type": t, "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, **({"text": "\r"} if t == "keyDown" else {})})
async def main():
    INVIO = {"Scrivi qui la tua password": invio}
    casi = {"accedere+invio": ("acc.html", "accedere", INVIO), "accedere+clic": ("acc.html", "accedere", {}), "accedere+invio, dentro senza Esci": ("acc2.html", "accedere", INVIO), "fatture+invio": ("acc.html", "vedere le fatture", INVIO), "due tempi": ("due.html", "accedere", {}), "due tempi, l'email sparisce": ("due2.html", "accedere", {})}
    for k in sys.argv[1:] or casi:
        pag, ob, gesti = casi[k]
        u, fine, chieste = await una_guida(pag, G.Richiesta("guida", ob, se_aperta=True), valori={"Email": "marta@verdolini.example"}, gesti=gesti, tempo=50)
        dico(k, u, fine, chieste); [print("     ", x) for x in u.passi if x[0] == "passo"]
asyncio.run(main())
