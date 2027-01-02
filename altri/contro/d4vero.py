"""Difetto 4: «Fatto» quando il sito dice che non e' fatto. Motore, PC e browser veri; l'AI non serve."""
from vero import *
STILE = '<style nonce="x">body{margin:40px;font:16px/1.6 Arial}button{padding:10px 18px;margin:14px 8px 0 0}a{margin-right:18px}[hidden]{display:none}</style>'
def html(titolo, corpo, js=""): return f'<!doctype html><html lang="it"><head><meta charset="utf-8"><title>{titolo}</title>{STILE}</head><body>{corpo}<script nonce="x">{js}</script></body></html>'
CAPO = '<p><a href="/x1">Offerte</a> <a href="/x2">Negozi</a> <a href="/x3">Assistenza</a></p>'
def conto(js, dopo=""): return html("Il mio abbonamento · Verdolini Tv", f'{CAPO}<h1>Il mio abbonamento</h1><p>Piano mensile, 9,99 euro.</p><button id="d">Disdici abbonamento</button><div id="z"></div>{dopo}', js)
PAGINE["a1.html"] = conto('d.onclick=()=>{location.href="/b1.html"}')
PAGINE["b1.html"] = html("Disdetta · Verdolini Tv", f'{CAPO}<h1>Ti manca un ultimo passo: conferma la disdetta</h1><p>Perderai i tuoi profili.</p><button id="c">Conferma la disdetta</button><button>Mantieni il piano</button>', 'c.onclick=()=>{location.href="/fine.html"}')
PAGINE["fine.html"] = html("Abbonamento disdetto · Verdolini Tv", f"{CAPO}<h1>Il tuo abbonamento è stato disdetto</h1><p>Puoi guardare fino al 3 gennaio.</p>")
PAGINE["a2.html"] = conto('d.onclick=()=>{setTimeout(()=>{z.innerHTML="<p role=status>Ti abbiamo inviato un\'email per confermare la disdetta</p>"},150)}'.replace("innerHTML", "textContent").replace("<p role=status>", "").replace("</p>", ""))
PAGINE["a2.html"] = PAGINE["a2.html"].replace('<div id="z">', '<div id="z" role="status">')
PAGINE["a3.html"] = conto('d.onclick=()=>{setTimeout(()=>{q.hidden=false},150)}', '<div id="q" hidden><p>La disdetta non è ancora completata: rispondi a tre domande</p><button>Rispondi</button></div>')
PAGINE["a4.html"] = conto('d.onclick=()=>{setTimeout(()=>{q.hidden=false;d.hidden=true},150)};si.onclick=()=>{location.href="/fine.html"}', '<div id="q" hidden><p>Ci dispiace vederti andare via.</p><button id="si">Sì, disdici</button><button>Resta con noi</button></div>')
PAGINE["a5.html"] = conto('d.onclick=()=>{setTimeout(()=>{q.showModal()},150)};si.onclick=()=>{location.href="/fine.html"}', '<dialog id="q"><h2>Vuoi davvero disdire?</h2><button id="si">Sì, disdici</button><button>Resta con noi</button></dialog>')
PAGINE["a6.html"] = conto('d.onclick=()=>{location.href="/fine.html"}')
async def main():
    for k in sys.argv[1:] or ("a1", "a2", "a3", "a4", "a5", "a6"):
        u, fine, chieste = await una_guida(f"{k}.html", G.chiede("dove clicco per disdire l'abbonamento?"), tempo=40)
        dico(k, u, fine, chieste); [print("     ", x) for x in u.passi if x[0] == "passo"]
asyncio.run(main())
