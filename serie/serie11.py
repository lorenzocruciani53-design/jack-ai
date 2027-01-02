"""Spegnere una cosa accesa: la casella e' gia' spuntata, e va tolta."""
from serie8 import *
import base as B
B.esiti.clear()
STILE = "body{margin:0;font:16px/1.5 Arial;padding:24px}button,a.b{padding:10px 18px;font:16px Arial}label{display:block;padding:8px 0}.sw{width:52px;height:28px;border-radius:14px;border:1px solid #888;background:#ddd}.sw[aria-checked=true]{background:#2a7}"
SALVA = 's.onclick=()=>{ t.textContent="Preferenze salvate"; window.salvate=[...document.querySelectorAll("input[type=checkbox]")].map((x)=>x.checked); };'
PAGINE["avvisi.html"] = pagina("Le tue email", STILE, '<h1>Le tue email</h1><label><input type="checkbox" id="o" checked> Offerte e novità via email</label><label><input type="checkbox" id="r" checked> Ricevute degli acquisti</label><p><button id="s">Salva le modifiche</button></p><p id="t" role="status"></p>', SALVA)
PAGINE["interruttori.html"] = pagina("Notifiche", STILE, '<h1>Notifiche</h1><p>Email promozionali <button class="sw" role="switch" aria-checked="true" aria-label="Email promozionali" id="o"></button></p><p>Messaggi <button class="sw" role="switch" aria-checked="true" aria-label="Messaggi" id="r"></button></p><p id="t" role="status"></p>',
    'for(const x of [o,r]) x.onclick=()=>{ x.setAttribute("aria-checked", x.getAttribute("aria-checked")!=="true"); t.textContent="Aggiornato"; };')


async def spegni(u, apri, file, vuole, nomi, stato):
    await apri(file, vedi=False)
    v = Vera(vuole, ai=[scegli(n) for n in nomi] + [scegli(nomi[-1])] * 4)
    t = asyncio.create_task(v.parte(60))
    prima = await u.js(stato)
    for _ in range(4):
        def passo_nuovo(): return t.done() or ((pc_browser._MANI.get(f"m{MIA.get()}") or {}).get("guida") or {}).get("n")
        await quando(passo_nuovo, 14)
        await asyncio.sleep(1.4)
        if t.done():
            break
        q = pc_browser._MANI[f"m{MIA.get()}"].get("guida") or {}
        dico("si vede", [q.get("a", {}).get("testo"), q.get("n")])
        await u.clicca(q.get("n"))   # l'utente fa quello che c'e' scritto
        await quando(lambda: t.done() or (pc_browser._MANI[f"m{MIA.get()}"].get("guida") or {}) is not q, 8)
    await quando(t.done, 12)
    dico("passi", v.righe); dico("esiti dal PC", [(x[2], x[3], x[4]) for x in v.passi()]); dico("già fatti secondo il PC", [bool(x.get("gia")) for _t, che, a, x in v.registro if che == "passo"])
    dico("in chat", v.g.risposta(t.result()) if t.done() else "(va avanti)")
    dico("com'era e com'e'", [prima, await u.js(stato)])
    t.cancel()


async def caselle(u, apri, porta): await spegni(u, apri, "avvisi.html", "disattivare le offerte via email", ["Offerte e novità via email", "Salva le modifiche"], "[o.checked, r.checked, t.textContent]")
async def caselle2(u, apri, porta): await spegni(u, apri, "avvisi.html", "togliere la spunta alle offerte via email", ["Offerte e novità via email", "Salva le modifiche"], "[o.checked, r.checked, t.textContent]")
async def interruttori(u, apri, porta): await spegni(u, apri, "interruttori.html", "disattivare le email promozionali", ["Email promozionali"], "[o.getAttribute('aria-checked'), r.getAttribute('aria-checked'), t.textContent]")


if __name__ == "__main__":
    corri({"caselle": caselle, "caselle2": caselle2, "interruttori": interruttori})
