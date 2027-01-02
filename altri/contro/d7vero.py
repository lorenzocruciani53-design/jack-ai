"""Difetto 7: «Ecco: sei in…» davanti a un accesso, a una verifica, a un conto sospeso. Motore, PC e browser veri."""
from vero import *
STILE = '<style nonce="x">body{margin:40px;font:16px/1.6 Arial}label{display:block;margin:10px 0}input{display:block;padding:8px;width:260px}button{padding:10px 18px;margin-top:14px}a{margin-right:18px}</style>'
def html(titolo, corpo, js=""): return f'<!doctype html><html lang="it"><head><meta charset="utf-8"><title>{titolo}</title>{STILE}</head><body>{corpo}<script nonce="x">{js}</script></body></html>'
def casa(dove): return html("Verdolini Energia", f'<p><a href="/x1">Offerte</a> <a href="{dove}">Fatture</a> <a href="/x2">Consumi</a> <a href="/x3">Assistenza</a></p><h1>Luce e gas per la tua casa</h1>')
def accedi(dopo): return html("Accedi · Verdolini Energia", f'<h1>Accedi alla tua area</h1><form id="f"><label>Email<input type="email" autocomplete="email"></label><label>Password<input type="password" autocomplete="current-password"></label><button>Accedi</button></form>', f'f.onsubmit=(e)=>{{e.preventDefault();location.href="{dopo}"}}')
PAGINE["c1.html"] = casa("/accedi1.html"); PAGINE["accedi1.html"] = accedi("/fatture.html")
PAGINE["c2.html"] = casa("/controllo.html"); PAGINE["controllo.html"] = html("Solo un momento", '<h1>Conferma che non sei un robot</h1><p>Non sono un robot</p><button>Continua</button>')
PAGINE["fatture.html"] = html("Le tue fatture · Verdolini Energia", "<h1>Le tue fatture</h1><p>Gennaio 61,40 €</p>")
PAGINE["e1.html"] = accedi("/approva.html"); PAGINE["approva.html"] = html("Verdolini Energia", "<h1>Approva dall'app sul telefono</h1><p>Abbiamo mandato una richiesta al tuo telefono. Aprila e premi Sì.</p><button>Non ho il telefono</button>")
PAGINE["e2.html"] = accedi("/sospeso.html"); PAGINE["sospeso.html"] = html("Verdolini Energia", "<h1>Il tuo account è stato sospeso</h1><p>Contatta l'assistenza.</p><button>Contatta l'assistenza</button>")
PAGINE["e3.html"] = accedi("/sms.html"); PAGINE["sms.html"] = html("Verdolini Energia", "<h1>Verifica la tua identità</h1><p>Ti mandiamo un SMS al numero che finisce per 12.</p><button>Invia SMS</button>")
PAGINE["e4.html"] = accedi("/dentro.html"); PAGINE["dentro.html"] = html("Il mio conto · Verdolini Energia", '<h1>Ciao Marta</h1><p><a href="/x4">Dati personali</a> <a href="/x5">Esci</a></p>')
async def main():
    casi = {"c1": "vedere le fatture", "c2": "vedere le fatture", "e1": "accedere", "e2": "accedere", "e3": "accedere", "e4": "accedere"}
    for k in sys.argv[1:] or casi:
        r = G.chiede(f"dove clicco per {casi[k]}?")
        u, fine, chieste = await una_guida(f"{k}.html", r, valori={"Email": "marta@verdolini.example"}, tempo=40)
        dico(f"{k}: «dove clicco per {casi[k]}?» ob={r.obiettivo!r}", u, fine, chieste); [print("     ", x) for x in u.passi if x[0] == "passo"]
asyncio.run(main())
