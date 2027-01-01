from vera import *
import base as B
STILE = "body{margin:0;font:16px/1.5 Arial;padding:24px}button,a.b{padding:10px 18px;font:16px Arial}"
B.LENTE["/lento6"] = (6, '{"ok":1}', "application/json")
PAGINE["paga.html"] = pagina("Riepilogo dell'ordine", STILE, '<h1>Riepilogo dell\'ordine</h1><p>Totale 49,90 €</p><button id="p">Paga ora</button>',
    'window.volte=0; p.onclick=async()=>{ window.volte++; const n=window.volte; await fetch("/lento6"); document.querySelector("h1").textContent="Pagamento riuscito, addebitato "+n+" volte"; }')
PAGINE["chiavi.html"] = pagina("Chiavi API", STILE, '<h1>Chiavi API</h1><p id="t"></p><button id="c">Crea una chiave API</button>',
    'c.onclick=()=>{ t.textContent="Chiave creata: qx9_Zr81LmTTq0vWn3KcPp77sEG2"; }')
def righe(quale, nome="Lista", quante=100):
    return "".join(f'<div class="riga"><b>{nome} {i}</b><button>{quale}</button></div>' for i in range(1, quante + 1))
RIGA = STILE + ".riga{display:flex;gap:20px;height:44px;width:520px}.riga b{flex:1}"
PAGINE["ordini100.html"] = pagina("I tuoi ordini", RIGA, "<h1>I tuoi ordini</h1>" + righe("Annulla ordine", "Ordine 40"), "")
PAGINE["ordini70.html"] = pagina("I tuoi ordini", RIGA, "<h1>I tuoi ordini</h1>" + righe("Annulla ordine", "Ordine 40", 70), "")
PAGINE["liste100.html"] = pagina("Le tue liste", RIGA, "<h1>Le tue liste</h1>" + righe("Elimina"), "")
PAGINE["canali100.html"] = pagina("Iscrizioni", RIGA, "<h1>Le tue iscrizioni</h1>" + righe("Annulla iscrizione", "Canale"), "")
PAGINE["fatture100.html"] = pagina("Le tue fatture", RIGA, "<h1>Le tue fatture</h1>" + righe("Scarica", "Fattura"), "")


async def paga(u, apri, porta):
    await apri("paga.html", vedi=False)
    v = Vera("pagare l'ordine", ai=[lambda m: {"numero": 1, "nome": "Paga ora", "sicuro": True}] * 6)
    t = asyncio.create_task(v.parte(60))
    await quando(lambda: in_vista("Paga ora"))
    await asyncio.sleep(1.2)
    dico("primo passo", v.righe[-1:])
    await u.clicca("Paga ora")
    t0 = time.time()
    visto = await quando(lambda: in_vista("Non è cambiato niente"), 12)
    dico(f"dopo {time.time()-t0:.1f}s dal clic nella pagina c'e' scritto", v.righe[-1:])
    dico("il sito intanto dice", await u.js("document.querySelector('h1').textContent"))
    await asyncio.sleep(.8)
    await scatta(u, "paga-riprova")
    difetto(visto, "«Paga ora», la banca ci mette 6 secondi: la guida indica di nuovo «Paga ora» e scrive «Non è cambiato niente. Riprova»", v.righe[-1:])
    if visto:   # l'utente ubbidisce
        await u.clicca("Paga ora")
    await asyncio.sleep(9)
    dico("alla fine il sito dice", await u.js("document.querySelector('h1').textContent"))
    dico("clic arrivati al sito", await u.js("window.volte"))
    t.cancel()


async def chiave(u, apri, porta):
    await apri("chiavi.html", vedi=False)
    v = Vera("creare una chiave API", ai=[lambda m: {"numero": 1, "nome": "Crea una chiave API", "sicuro": True}] * 4)
    t = asyncio.create_task(v.parte(60))
    await quando(lambda: in_vista("Crea una chiave"))
    await asyncio.sleep(1.2)
    await u.clicca("Crea una chiave API")
    fine = await t
    risposta = v.g.risposta(fine)
    dico("risposta in chat", risposta)
    difetto("qx9_Zr81" in risposta, "la chiave segreta appena creata finisce scritta nella chat (e nel database, e nelle domande dopo all'AI)", risposta)


async def cento(u, apri, porta):
    for nome, vuole in (("ordini70.html", "annullare l'ordine 4037"), ("ordini100.html", "annullare l'ordine 4037"), ("liste100.html", "eliminare la lista 37"), ("canali100.html", "annullare l'iscrizione al canale 37"), ("fatture100.html", "scaricare la fattura 37")):
        PAGINE.setdefault(nome, PAGINE.get(nome))
        r = await jackA("apri", url=f"http://127.0.0.1:{porta}/{nome}?z")
        r = await jackA("guida", che="vedi", parole_utili=G.parole_utili(vuole))
        vista = G.Vista(r["pagina"])
        g = G.Guida(G.Mani(None, None, None, None), G.Richiesta("guida", vuole), "it", ("p", "c"), gia_vista=r["pagina"])
        g.vista = vista
        p = g.dal_codice(vista)
        v = vista.di(p[0].numero) if isinstance(p, list) else {}
        e = pc_browser._mostrati(pc_browser._MANI[f"m{MIA.get()}"]).get(p[0].numero) if isinstance(p, list) else None
        # quale riga e' davvero
        riga = ""
        if e:
            riga = await asyncio.to_thread(pc_browser._js, pc_browser._MANI[f"m{MIA.get()}"], f"(() => {{ const J = globalThis.__jack28; const el = J.vivo({json.dumps(e['i'])}); return el && el.parentElement.innerText.replace(/\\s+/g,' '); }})()", 5)
        dico(f"{nome}: «{vuole}»", [type(p).__name__, p[0].testo if isinstance(p, list) else str(p)[:200], p[0].perche if isinstance(p, list) else "", "riga vera indicata: " + str(riga), len(vista.voci), len(vista.lontane)])
        if nome != "ordini70.html" and riga:
            difetto("37" not in riga, f"{nome}: voleva la riga 37, la guida indica un'altra", riga)
        if not isinstance(p, list):
            dico("   all'AI si manda", G.elenco_per_ai(vista, vuole=vuole)[:4])


corri({"paga": paga, "chiave": chiave, "cento": cento})
