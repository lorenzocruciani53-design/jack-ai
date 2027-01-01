"""Difetto 2: spegnere una cosa accesa. Motore vero, PC vero, browser vero. Pagine mie, l'AI risponde come un'AI che ha capito."""
from vero import *
STILE = '<style nonce="x">body{margin:40px;font:16px/1.6 Arial}label{display:block;margin:12px 0}button{padding:10px 18px;margin-top:14px}a{margin-right:18px}.sw{width:52px;height:28px;border-radius:14px;border:1px solid #555;background:#bbb;margin:0 0 0 12px;padding:0}.sw[aria-checked=true]{background:#1a7f37}.r{display:flex;align-items:center;margin:14px 0}</style>'
def html(titolo, corpo, js=""): return f'<!doctype html><html lang="it"><head><meta charset="utf-8"><title>{titolo}</title>{STILE}</head><body>{corpo}<script nonce="x">{js}</script></body></html>'
CAPO = '<p><a href="/x1">Offerte</a> <a href="/x2">Negozi</a> <a href="/x3">Assistenza</a></p>'
GIRA = 'document.querySelectorAll(".sw").forEach(x=>x.onclick=()=>x.setAttribute("aria-checked",x.getAttribute("aria-checked")!=="true"));'
def sw(nome, acceso): return f'<div class="r"><span>{nome}</span><button class="sw" role="switch" aria-checked="{str(acceso).lower()}" aria-label="{nome}"></button></div>'
PAGINE["rinnovo.html"] = html("Abbonamento · Verdolini Tv", f'{CAPO}<h1>Il tuo abbonamento</h1><p>Il prossimo rinnovo e\' il 3 gennaio.</p>{sw("Rinnovo automatico", True)}', GIRA)
PAGINE["notifiche.html"] = html("Notifiche · Verdolini Tv", f'{CAPO}<h1>Notifiche</h1>{sw("Notifiche push", True)}{sw("Notifiche via SMS", False)}{sw("Tema scuro", False)}', GIRA)
SALVA = 's.onclick=()=>{setTimeout(()=>{t.textContent="Preferenze salvate"},200)}'
PAGINE["news.html"] = html("Preferenze · Verdolini Tv", f'{CAPO}<h1>Le tue preferenze</h1><label><input type="checkbox" checked> Voglio ricevere la newsletter</label><button id="s">Salva</button><div id="t" role="status"></div>', SALVA)
PAGINE["news2.html"] = html("Preferenze · Verdolini Tv", f'{CAPO}<h1>Le tue preferenze</h1><label><input type="checkbox" checked> Newsletter</label><label><input type="checkbox" checked> Offerte dei partner</label><button id="s">Salva</button><div id="t" role="status"></div>', SALVA)
STATO = "[...document.querySelectorAll('.sw,input[type=checkbox]')].map(x=>(x.getAttribute('aria-label')||x.parentNode.innerText).trim()+': '+((x.checked===true||x.getAttribute('aria-checked')==='true')?'ACCESO':'spento')).join(' · ')+' | '+((document.getElementById('t')||{}).textContent||'')"

def ai_brava(nomi, poi_finito=True):
    """L'AI che ha capito: indica la cosa giusta, una dopo l'altra; poi dice finito."""
    coda = list(nomi)
    def r(domanda, _n):
        elenco = domanda.split("ELENCO")[-1].splitlines()
        if coda:
            for riga in elenco:
                num, _, resto = riga.partition(". ")
                if num.strip().isdigit() and coda[0].lower() in resto.lower():
                    return {"numero": int(num), "nome": coda.pop(0), "perche": "", "poi": [], "sicuro": True}
        return {"numero": 0, "nome": "", "finito": True, "sicuro": True}
    return r

async def main():
    casi = {
     "rinnovo": ("rinnovo.html", "dove clicco per disattivare il rinnovo automatico?", ["Rinnovo automatico"]),
     "rinnovo2": ("rinnovo.html", "dove clicco per togliere il rinnovo automatico?", ["Rinnovo automatico"]),
     "push": ("notifiche.html", "dove clicco per disattivare le notifiche push?", ["Notifiche push"]),
     "scuro": ("notifiche.html", "dove clicco per attivare il tema scuro?", ["Tema scuro"]),
     "news": ("news.html", "dove clicco per disiscrivermi dalla newsletter?", ["Voglio ricevere la newsletter", "Salva"]),
     "news2": ("news2.html", "dove clicco per togliere la newsletter?", ["Newsletter", "Salva"]),
     "news3": ("news2.html", "dove clicco per non ricevere più la newsletter?", ["Newsletter", "Salva"]),
    }
    for k in sys.argv[1:] or casi:
        pag, frase, nomi = casi[k]
        r = G.chiede(frase); print(f"\n[{k}] «{frase}» -> {r.obiettivo if r else None!r}")
        letto = {}
        async def guarda(u, g):
            while not u.fermo:
                try: letto["x"] = await u.js(STATO)
                except Exception: pass
                await asyncio.sleep(.25)
        u, fine, chieste = await una_guida(pag, G.Richiesta("guida", r.obiettivo if r else frase, se_aperta=True), ai=ai_brava(nomi), tempo=45, prima_di=guarda)
        dico(k, u, fine, chieste); [print("     ", x) for x in u.passi if x[0] == "passo"]
        print("   DAVVERO:", letto.get("x"), flush=True)
asyncio.run(main())
