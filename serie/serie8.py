"""Il riquadro che l'utente ha appena aperto col suo clic: Jack lo chiude da solo?"""
from vera import *
from serie4_aiuti import *
STILE = """body{margin:0;font:16px/1.5 Arial;padding:24px}button,a.b{padding:10px 18px;font:16px Arial}#v{position:fixed;inset:0;background:#0009;display:none}
#d{position:fixed;left:140px;top:110px;width:480px;height:330px;background:#fff;display:none;padding:22px;box-sizing:border-box}.su{display:block!important}#x{position:absolute;right:12px;top:12px}"""
APRE = 'window.aperte=0;window.chiuse=0;ap.onclick=()=>{ aperte++; v.className=d.className="su"; };x.onclick=()=>{ chiuse++; v.className=d.className=""; };'
def con_finestra(titolo, corpo, pulsante, dentro, chiudi="Chiudi"):
    return pagina(titolo, STILE, f'<h1>{titolo}</h1>{corpo}<p><button id="ap">{pulsante}</button></p><p><a class="b" href="/dopo.html">Chi siamo</a></p><div id="v"></div><div id="d" role="dialog" aria-modal="true"><button id="x" aria-label="{chiudi}">×</button>{dentro}</div>', APRE)
PAGINE["app.html"] = con_finestra("Banca Verde", "<p>Il tuo conto sempre con te.</p>", "Scarica l'app", '<h2>Scarica l\'app sul telefono</h2><p>Inquadra il codice, oppure apri il negozio.</p><p><a class="b" href="/a.html">App Store</a> <a class="b" href="/g.html">Google Play</a></p>')
PAGINE["registra.html"] = con_finestra("Cucina facile", "<p>Mille ricette.</p>", "Registrati", '<h2>Iscriviti gratis</h2><p>Ti mandiamo un codice.</p><p><label>La tua email <input type="email" id="em"></label></p><p><button>Continua</button></p>')
PAGINE["registra-en.html"] = con_finestra("Reading club", "<p>Stories for everyone.</p>", "Get started", '<h2>Join the club</h2><p><button>Sign up with Google</button></p><p><button>Sign up with email</button></p><p>Already have an account? <a href="/in.html">Sign in</a></p>', "close")
PAGINE["dona.html"] = con_finestra("Il canile di Borgo", "<p>Viviamo di quello che ci date.</p>", "Dona ora", '<h2>Scegli il tuo contributo</h2><p>Con una donazione di 10 € mangiano in tre.</p><p><button>5 €</button> <button>10 €</button> <button>20 €</button></p>')
PAGINE["sconti.html"] = con_finestra("Scarpe Verdi", "<p>Scarpe per tutti.</p>", "Promozioni", '<h2>Sconto del 20%</h2><p>Copia il codice VERDE20 e mettilo nel carrello.</p><p><button>Copia il codice</button></p>')


def scegli(nome):
    return lambda m: {"numero": next((int(r.split(".")[0]) for r in m[-1]["content"].split("\n") if nome in r and r.split(".")[0].isdigit()), 0), "nome": nome, "sicuro": True}


async def uno(u, apri, file, vuole, pulsante, ai):
    await apri(file, vedi=False)
    v = Vera(vuole, ai=[scegli(pulsante)] * 8)
    t = asyncio.create_task(v.parte(70))
    if not await quando(lambda: v.passi() or (pc_browser._MANI.get(f"m{MIA.get()}") or {}).get("guida"), 15):
        dico("nessun passo", [v.righe, str(getattr(v, "fine", ""))]); t.cancel(); return
    await asyncio.sleep(1.3)
    dico("primo passo", v.righe[-1:])
    for giro in (1, 2):
        if t.done():
            break
        await u.clicca(pulsante)
        await asyncio.sleep(4.6)
        n = await u.js("[aperte, chiuse, d.className]")
        dico(f"dopo il clic n.{giro}: finestre aperte dall'utente, chiuse da Jack, com'e' adesso", n)
        dico("la guida dice", v.righe[-1:])
    n = await u.js("[aperte, chiuse, d.className]")
    if giro == 2:
        await scatta(u, "chiusa-" + file.split(".")[0])
    difetto(n[1] > 0, f"«{vuole}»: l'utente clicca «{pulsante}», si apre la finestra giusta, e Jack gliela chiude", [n, v.righe])
    t.cancel()


async def app(u, apri, porta): await uno(u, apri, "app.html", "scaricare l'app", "Scarica l'app", None)
async def registra(u, apri, porta): await uno(u, apri, "registra.html", "registrarmi", "Registrati", None)
async def registra_en(u, apri, porta): await uno(u, apri, "registra-en.html", "registrarmi", "Get started", None)
async def dona(u, apri, porta): await uno(u, apri, "dona.html", "donare al canile", "Dona ora", None)
async def sconti(u, apri, porta): await uno(u, apri, "sconti.html", "vedere gli sconti", "Promozioni", None)


if __name__ == "__main__":
    corri({"app": app, "registra": registra, "registra_en": registra_en, "dona": dona, "sconti": sconti})
