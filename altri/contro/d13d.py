"""Difetto 13 d) la newsletter in fondo alla pagina dopo l'accesso; e difetto 8 (uscire). Motore, PC e browser veri."""
from vero import *
STILE = '<style nonce="x">body{margin:0;font:16px/1.6 Arial}header,main,footer{padding:18px 40px}main{min-height:1500px}label{display:block;margin:10px 0}input{padding:8px;width:260px}button{padding:10px 18px;margin-top:14px}a{margin-right:18px}</style>'
def html(titolo, corpo, js=""): return f'<!doctype html><html lang="it"><head><meta charset="utf-8"><title>{titolo}</title>{STILE}</head><body>{corpo}<script nonce="x">{js}</script></body></html>'
NEWS = '<footer><p>Resta aggiornato</p><form id="n"><input id="ne" type="email" placeholder="La tua email" aria-label="La tua email"><button id="nb">Iscriviti</button></form><p id="nt" role="status"></p><a href="/x8">Contatti</a><a href="/x9">Lavora con noi</a></footer>'
NJS = 'document.getElementById("n").onsubmit=(e)=>{e.preventDefault();setTimeout(()=>{nt.textContent="Iscrizione completata"},150)}'
PAGINE["neg.html"] = html("Accedi · Verdolini Negozio", '<main><h1>Accedi</h1><form id="f"><label>Email <input type="email" autocomplete="email"></label><label>Password <input type="password" autocomplete="current-password"></label><button>Accedi</button></form></main>', 'f.onsubmit=(e)=>{e.preventDefault();location.href="/conto1.html"}')
PAGINE["conto1.html"] = html("Il mio conto · Verdolini Negozio", '<header><a href="/x1">Offerte</a><a href="/fatt1.html">Fatture</a><a href="/x5">Esci</a></header><main><h1>Ciao Marta</h1><p>Bentornata.</p></main>' + NEWS, NJS)
PAGINE["fatt1.html"] = html("Le tue fatture · Verdolini Negozio", '<main><h1>Le tue fatture</h1></main>')
PAGINE["esco.html"] = html("Il mio account · Verdolini", '<header><a href="/x4">I miei ordini</a> <a href="/x5">Dati personali</a> <a href="/fuori1.html">Esci</a></header><main><h1>Il mio account</h1></main>')
PAGINE["fuori1.html"] = html("Verdolini", '<header><a href="/x1">Offerte</a> <a href="/neg.html">Accedi</a></header><main><h1>Le offerte di gennaio</h1></main>')
async def main():
    casi = {"news": ("neg.html", "vedere le fatture"), "esco": ("esco.html", "uscire dal mio account")}
    for k in sys.argv[1:] or casi:
        pag, ob = casi[k]
        u, fine, chieste = await una_guida(pag, G.Richiesta("guida", ob, se_aperta=True), valori={"Email": "marta@verdolini.example", "La tua email": "marta@verdolini.example"}, tempo=60)
        dico(f"{k}: {ob}", u, fine, chieste); [print("     ", x) for x in u.passi if x[0] == "passo"]
asyncio.run(main())
