"""Difetto 6: i campi gia' scritti, e «non sono un robot» nello stesso modulo. Motore, PC e browser veri."""
from vero import *
STILE = '<style nonce="x">body{margin:40px;font:16px/1.6 Arial}label{display:block;margin:10px 0}input{display:block;padding:8px;width:260px}button{padding:10px 18px;margin-top:14px}iframe{display:block;border:0;margin-top:14px}</style>'
def html(titolo, corpo, js=""): return f'<!doctype html><html lang="it"><head><meta charset="utf-8"><title>{titolo}</title>{STILE}</head><body>{corpo}<script nonce="x">{js}</script></body></html>'
ROBOT = '<iframe id="q" src="/recaptcha/api2/anchor?k=1" width="304" height="78"></iframe><input type="hidden" name="g-recaptcha-response" id="gr">'
PAGINE["recaptcha/api2/anchor"] = f'<!doctype html><html lang="it"><head><meta charset="utf-8"><title>reCAPTCHA</title>{STILE}</head><body><label><input type="checkbox" id="c"> Non sono un robot</label><script nonce="x">c.onchange=()=>parent.postMessage("ok","*")</script></body></html>'
PIEDE = '<p><a href="/x1">Password dimenticata?</a> · <a href="/x2">Registrati</a> · <a href="/x3">Assistenza</a></p>'
MANDA = 'addEventListener("message",()=>{gr.value="ok"});f.onsubmit=(e)=>{e.preventDefault();if(gr.value)location.href="/dentro.html"}'
PAGINE["dentro.html"] = html("Il mio conto · Verdolini", '<h1>Ciao Marta</h1><p><a href="/boll.html">Le tue bollette</a> <a href="/x4">Dati personali</a> <a href="/x5">Esci</a></p>')
PAGINE["boll.html"] = html("Le tue bollette · Verdolini", '<h1>Le tue bollette</h1><p>Gennaio 61,40 €</p>')
PAGINE["con.html"] = html("Accedi · Verdolini", f'<h1>Accedi</h1><form id="f"><label>Email<input type="email" autocomplete="email"></label><label>Password<input type="password" autocomplete="current-password"></label>{ROBOT}<button>Accedi</button></form>{PIEDE}', MANDA)
PAGINE["senza.html"] = html("Accedi · Verdolini", f'<h1>Accedi</h1><form id="f"><label>Email<input type="email" autocomplete="email"></label><label>Password<input type="password" autocomplete="current-password"></label><button>Accedi</button></form>{PIEDE}', 'f.onsubmit=(e)=>{e.preventDefault();location.href="/dentro.html"}')
PAGINE["iscriviti.html"] = html("Crea il tuo account · Verdolini", f'<h1>Crea il tuo account</h1><form id="f"><label>Nome<input type="text" autocomplete="name"></label><label>Email<input type="email" autocomplete="email"></label><label>Password<input type="password" autocomplete="new-password"></label>{ROBOT}<button>Crea account</button></form>', MANDA)
async def robot(u, a):   # l'utente spunta la casella
    q = await u.js("(()=>{const r=q.getBoundingClientRect();return [r.left,r.top]})()")
    await u.clic(q[0] + 45, q[1] + 58)
async def main():
    casi = {"con": ("con.html", "vedere le bollette"), "senza": ("senza.html", "vedere le bollette"), "iscriviti": ("iscriviti.html", "creare un account")}
    for k in sys.argv[1:] or casi:
        pag, ob = casi[k]
        u, fine, chieste = await una_guida(pag, G.Richiesta("guida", ob, se_aperta=True), gesti={"Il sito controlla che tu non sia un robot": robot, "Spunta «Non sono un robot»": robot}, valori={"Email": "marta@verdolini.example", "Nome": "Marta"}, tempo=70)
        dico(f"{k}: {ob}", u, fine, chieste); [print("     ", x) for x in u.passi if x[0] == "passo"]
asyncio.run(main())
