"""Un elenco che riusa gli stessi pezzi (React senza chiavi, Gmail, WhatsApp Web): arriva una riga nuova in cima e il testo scala di un posto."""
from serie8 import *
import base as B
B.esiti.clear()
STILE = "body{margin:0;font:16px/1.4 Arial;padding:20px}.riga{display:flex;gap:16px;align-items:center;height:46px;border-bottom:1px solid #ddd;width:760px}.riga b{width:170px}.riga span{flex:1}button{padding:6px 14px;font:15px Arial}input[type=number]{width:60px}"
CODICE = """
let voci=[["Condominio Rosa","Verbale"],["Enel","Fattura di dicembre"],["Scuola","Iscrizioni"],["Zia Carla","Foto di Natale"],["Banca Verde","Estratto conto"],["Comune","Avviso TARI"]];
const el=document.getElementById("e");
const righe=[];
const disegna=()=>{ voci.forEach((v,i)=>{ let r=righe[i]; if(!r){ r=document.createElement("div"); r.className="riga";
  const c=document.createElement("input"); c.type="checkbox"; c.setAttribute("aria-label","Seleziona"); const b=document.createElement("b"), s=document.createElement("span"), q=document.createElement("input"), k=document.createElement("button");
  q.type="number"; q.setAttribute("aria-label","Copie"); k.textContent="Elimina"; k.onclick=()=>{ document.title="eliminata: "+voci[i][0]; }; r.append(c,b,s,q,k); righe.push(r); el.append(r); }
  r.children[1].textContent=v[0]; r.children[2].textContent=v[1]; }); };
disegna();
window.arriva=()=>{ voci=[["Offerte Verdi","Solo oggi"],...voci]; disegna(); };
"""
PAGINE["elenco.html"] = pagina("Posta in arrivo", STILE, '<h1>Posta in arrivo</h1><div id="e"></div>', CODICE)


def di_riga(r, nome, riga):
    return next((int(n), v) for n, v in r["pagina"]["voci"].items() if v["n"] == nome and riga in str(v.get("g")))


async def riga_indicata(u):
    """Il testo della riga dove sta davvero il riquadro, adesso."""
    s = (await segni(u)).get("segno") or [None]
    if not s[0]:
        return None
    x, y = s[0][0] + s[0][2] / 2, s[0][1] + s[0][3] / 2
    su = await asyncio.to_thread(pc_browser._js, pc_browser._MANI[f"m{MIA.get()}"], "(()=>{const g=globalThis.__jackOspite;return g?[getComputedStyle(g).visibility]:null})()", 5)
    return await u.js(f"(()=>{{const r=[...document.querySelectorAll('.riga')].find(r=>{{const q=r.getBoundingClientRect();return {y}>=q.top&&{y}<=q.bottom}});return r?r.children[1].textContent:''}})()")


async def scala(u, apri, porta):
    for nome, fai in (("Elimina", "clicca"), ("Seleziona", "spunta"), ("Copie", "scrivi")):
        r = await apri("elenco.html")
        n, v = di_riga(r, nome, "Enel")
        k = asyncio.create_task(jackA("guida", che="passo", numero=n, nome=nome, fai=fai, testo=f"{nome} · nella riga «Enel»", parole=PAROLE, tinta="#2563eb", secondi=7, **({"avanti": "Avanti"} if fai == "scrivi" else {})))
        await asyncio.sleep(1.8)
        prima = await riga_indicata(u)
        await u.js("arriva();1"); await asyncio.sleep(1.6)
        dopo = await riga_indicata(u)
        await scatta(u, f"scala-{fai}")
        x = await k
        difetto(prima == "Enel" and dopo not in ("Enel", None, "") and x.get("esito") == "aspetto", f"passo «{nome}» ({fai}) nella riga di Enel; arriva una riga nuova in cima: il riquadro adesso sta su un'altra riga", [prima, dopo, x.get("esito")])


async def intanto(u, apri, porta):
    """La riga nuova arriva mentre l'AI sta scegliendo: fra la lettura e il disegno."""
    for nome, fai in (("Elimina", "clicca"), ("Seleziona", "spunta")):
        r = await apri("elenco.html")
        n, v = di_riga(r, nome, "Enel")
        await u.js("arriva();1"); await asyncio.sleep(.4)
        k = asyncio.create_task(jackA("guida", che="passo", numero=n, nome=nome, fai=fai, testo=f"Clicca «{nome}»", perche="nella riga «Enel»", parole=PAROLE, tinta="#2563eb", secondi=6))
        await asyncio.sleep(2.2)
        dove = await riga_indicata(u)
        await scatta(u, f"intanto-{fai}")
        x = await k
        difetto(dove not in ("Enel", None, ""), f"letta la pagina, arriva una riga nuova, e poi si disegna «{nome}» ({fai}) «nella riga «Enel»»: il riquadro sta su", [dove, {a: b for a, b in x.items() if a != "pagina"}])


async def intera(u, apri, porta):
    """La guida vera: l'AI ci pensa 3 secondi, e intanto arriva una mail."""
    await apri("elenco.html", vedi=False)
    v = Vera("eliminare la mail di Enel", ai=[lambda m: {"numero": next((int(r.split(".")[0]) for r in m[-1]["content"].split("\n") if "Elimina" in r and "Enel" in r), 0), "nome": "Elimina", "sicuro": True}] * 5, attesa_ai=3)
    t = asyncio.create_task(v.parte(40))
    await asyncio.sleep(1.6)
    await u.js("arriva();1")
    await quando(lambda: t.done() or (pc_browser._MANI.get(f"m{MIA.get()}") or {}).get("guida"), 15)
    await asyncio.sleep(2)
    q = (pc_browser._MANI[f"m{MIA.get()}"].get("guida") or {}).get("a") or {}
    dove = await riga_indicata(u)
    await scatta(u, "intera-elenco")
    dico("la guida dice", [q.get("testo"), q.get("perche")]); dico("il riquadro sta sulla riga", dove); dico("domande all'AI", len(v.domande_ai))
    difetto(dove not in ("Enel", None, ""), "«eliminare la mail di Enel»: mentre l'AI pensa arriva una mail, e la guida mette il riquadro su «Elimina» di un'altra riga", [q.get("testo"), q.get("perche"), dove])
    if dove and dove != "Enel":
        s = (await segni(u))["segno"][0]
        await u.clic(s[0] + s[2] / 2, s[1] + s[3] / 2); await asyncio.sleep(.5)
        dico("l'utente clicca dentro il riquadro", await u.js("document.title"))
    t.cancel()


if __name__ == "__main__":
    corri({"scala": scala, "intanto": intanto, "intera": intera})
