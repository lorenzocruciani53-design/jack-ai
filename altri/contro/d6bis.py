"""Difetto 6 senza captcha: quando nella pagina c'e' un'altra cosa con lo stesso nome (un link «Accedi» in cima, «Email» due volte). Motore, PC e browser veri."""
from vero import *
STILE = '<style nonce="x">body{margin:40px;font:16px/1.6 Arial}label{display:block;margin:10px 0}input{display:block;padding:8px;width:260px}button{padding:10px 18px;margin-top:14px}a{margin-right:18px}footer{margin-top:60px}</style>'
def html(titolo, corpo, js=""): return f'<!doctype html><html lang="it"><head><meta charset="utf-8"><title>{titolo}</title>{STILE}</head><body>{corpo}<script nonce="x">{js}</script></body></html>'
def accesso(testa="", piede="", bottone="Accedi"): return html("Accedi · Verdolini", f'<nav><a href="/x1">Prodotti</a>{testa}</nav><h1>Entra nel tuo conto</h1><form id="f"><label>Email<input type="email" autocomplete="email"></label><label>Password<input type="password" autocomplete="current-password"></label><button>{bottone}</button></form><footer>{piede}</footer>', 'f.onsubmit=(e)=>{e.preventDefault();location.href="/dentro.html"}')
PAGINE["dentro.html"] = html("Il mio conto · Verdolini", '<h1>Ciao Marta</h1><p><a href="/x4">Dati personali</a> <a href="/x5">Esci</a></p>')
PAGINE["semplice.html"] = accesso()
PAGINE["link.html"] = accesso('<a href="/link.html">Accedi</a>')
PAGINE["bottone.html"] = accesso('<button type="button">Accedi</button>')
PAGINE["news.html"] = accesso(piede='<form id="n"><label>Email<input type="email"></label><button>Iscriviti</button></form>')
PAGINE["linkepiede.html"] = accesso('<a href="/linkepiede.html">Accedi</a>', '<a href="/linkepiede.html">Accedi</a> <a href="/x7">Registrati</a>')
def iscrizione(*nomi): return html("Registrati · Verdolini", '<h1>Crea il tuo account</h1><form id="f">' + "".join(f'<label>{n}<input type="{"password" if "assword" in n else "email"}" autocomplete="{"new-password" if "assword" in n else "email"}"></label>' for n in nomi) + '<button>Crea account</button></form>', 'f.onsubmit=(e)=>{e.preventDefault();location.href="/dentro.html"}')
PAGINE["isc1.html"] = iscrizione("Email", "Password", "Conferma password")
PAGINE["isc2.html"] = iscrizione("Email", "Password", "Password")
PAGINE["isc3.html"] = iscrizione("Email", "Email", "Password")
# l'utente clicca proprio quella indicata, anche se ce ne sono due con lo stesso nome: la k-esima, nell'ordine della pagina
_fa = Auto.fa
async def fa(self, a, qui):
    m = pc_browser._MANI.get(f"m{self.mano}") or {}
    stesse = [e for e in (m.get("vista") or {}).get("elementi") or [] if e.get("n") == qui.get("n")]
    self.quale = next((k for k, e in enumerate(stesse) if e.get("i") == qui.get("i")), 0)
    self.scelte = getattr(self, "scelte", []) + [f"{qui.get('n')} n. {self.quale + 1} di {len(stesse)} ({qui.get('t')})"]
    await _fa(self, a, qui)
async def clicca_per_nome(self, nome):
    q = await self.js("(()=>{const q=%s,k=%d;const n=(x)=>(x.getAttribute('aria-label')||(x.labels&&x.labels[0]?[...x.labels[0].childNodes].filter(c=>c.nodeType===3).map(c=>c.data).join(' '):'')||x.innerText||x.placeholder||x.value||'').replace(/\\s+/g,' ').trim();"
                      "const t=[...document.querySelectorAll('a,button,input,select,textarea,[role=button]')].filter(x=>n(x)===q&&x.getClientRects().length);const e=t[k]||t[0];if(!e)return null;e.scrollIntoView({block:'nearest'});const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()" % (json.dumps(nome), getattr(self, "quale", 0)))
    if not q: raise RuntimeError(f"non trovo {nome!r}")
    await self.clic(*q)
Auto.fa, Auto.clicca_per_nome = fa, clicca_per_nome
async def main():
    casi = {"semplice": ("semplice.html", "accedere"), "un link «Accedi» in cima": ("link.html", "accedere"), "un pulsante «Accedi» in cima": ("bottone.html", "accedere"), "in cima e in fondo": ("linkepiede.html", "accedere"), "«Email» anche per la newsletter": ("news.html", "accedere"),
            "iscrizione, nomi diversi": ("isc1.html", "creare un account"), "iscrizione, «Password» due volte": ("isc2.html", "creare un account"), "iscrizione, «Email» due volte": ("isc3.html", "creare un account")}
    for k in sys.argv[1:] or casi:
        pag, ob = casi[k]
        u, fine, chieste = await una_guida(pag, G.Richiesta("guida", ob, se_aperta=True), valori={"Email": "marta@verdolini.example"}, tempo=50)
        dico(k, u, fine, chieste); print('   ha toccato:', getattr(u, 'scelte', []))
asyncio.run(main())
