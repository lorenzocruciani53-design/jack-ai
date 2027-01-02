"""Un avviso che c'era gia' da prima («Tutte le modifiche salvate», «Email confermata»): dopo il primo clic la guida dice «Fatto»?"""
from vera import *
STILE = "body{margin:0;font:16px/1.5 Arial;padding:24px}button,a.b{padding:10px 18px;font:16px Arial}#menu{display:none;border:1px solid #999;padding:8px;width:220px}#menu.su{display:block}#menu button{display:block;width:100%;margin:4px 0}"
PAGINE["documento.html"] = pagina("Tesi - Documenti", STILE, '<div role="status">Tutte le modifiche sono state salvate</div><p><button id="f" aria-expanded="false">File</button> <button>Modifica</button> <button>Inserisci</button></p><div id="menu"><button>Rinomina</button><button id="e">Elimina il documento</button></div><h1>Tesi</h1><p>Capitolo primo.</p>',
                                   'f.onclick=()=>{ menu.classList.toggle("su"); f.setAttribute("aria-expanded", menu.className==="su"); }; e.onclick=()=>{ document.title="eliminato"; }')
PAGINE["profilo.html"] = pagina("Il tuo profilo", STILE, '<div role="alert">Email confermata</div><p><a class="b" href="/dopo.html">Aiuto</a></p><h1>Il tuo profilo</h1><p><button id="i">Impostazioni</button></p><div id="menu"><button>Privacy</button><button>Elimina account</button></div>',
                                 'i.onclick=()=>{ menu.classList.toggle("su"); }')


async def gia_scritto(u, apri, porta):
    for file, vuole, primo in (("documento.html", "eliminare il documento", "File"), ("profilo.html", "cancellare il mio account", "Impostazioni")):
        await apri(file, vedi=False)
        v = Vera(vuole, ai=[lambda m, q=primo: {"numero": next((int(r.split(".")[0]) for r in m[-1]["content"].split("\n") if q in r and r.split(".")[0].isdigit()), 0), "nome": q, "sicuro": True}] * 4)
        t = asyncio.create_task(v.parte(60))
        await quando(lambda: (pc_browser._MANI.get(f"m{MIA.get()}") or {}).get("guida"), 10)
        await asyncio.sleep(1.2)
        n = len(v.righe); dico("primo passo", v.righe)
        await u.clicca(primo)
        await quando(lambda: t.done() or len(v.righe) > n, 10)
        chat = v.g.risposta(t.result()) if t.done() and not t.exception() else None
        await scatta(u, "gia-scritto-" + file.split(".")[0])
        difetto(bool(chat) and chat.startswith("Fatto"), f"«{vuole}»: dopo il primo clic, su «{primo}», la guida dice", [chat, v.righe])
        t.cancel(); await jackA("guida", che="fine"); await asyncio.sleep(.3)


if __name__ == "__main__":
    corri({"gia_scritto": gia_scritto})
