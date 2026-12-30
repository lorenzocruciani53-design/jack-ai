"""I prodotti nei negozi: chi li cerca riceve oggetti veri col prezzo, chi parla d'altro niente. Niente rete."""
import asyncio, json, os, sys
from pathlib import Path

for nome in ("SUPABASE_URL", "SUPABASE_KEY", "DATI_LOCALI", "GOOGLE_API_KEY", "BRAVE_API_KEY"):
    os.environ[nome] = ""
os.environ["SECRET_KEY"] = "prova"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import negozi, per_intero, ricerca_profonda, search  # noqa: E402

errori = 0


def ok(nome, vero, detto=""):
    global errori
    errori += not vero
    print(("ok   " if vero else "FAIL ") + nome, "" if vero else detto)


for frase, cosa, massimo, usato in (
        ("trovami un paio di nike air max 42 sotto i 50 euro su vinted", "nike air max 42", 50, True), ("cerco un iphone 13 usato a meno di 300 euro", "iphone 13", 300, True),
        ("consigliami una friggitrice ad aria sotto 80 euro", "friggitrice ad aria", 80, False), ("quanto costa una ps5 usata su wallapop", "ps5", 0, True),
        ("cerca su subito una lavatrice", "lavatrice", 0, False), ("miglior aspirapolvere senza fili per casa piccola", "aspirapolvere senza fili per casa piccola", 0, False)):
    v = negozi.vuole(frase)
    ok(frase, v and (v.cosa, v.massimo, v.usato) == (cosa, massimo, usato), v)
for frase in ("consigliami un film", "che tempo fa a Roma", "trovami un hotel a Rimini sotto 80 euro", "quanto costa il bitcoin", "voglio vendere la bici su subito", "cerco lavoro a Milano",
              "subito dopo pranzo vado a correre", "quanto costa la benzina", "dove sono i miei ordini amazon", "come si usa vinted?", "consigliami un ristorante", "consigliami un libro", "cerca cosa ho letto ieri", "cerca il numero di telefono del comune", ""):
    ok(f"niente negozi: {frase}", negozi.vuole(frase) is None, negozi.vuole(frase))
# Un lavoro da far fare, un posto, una persona: Amazon non li vende (30/12/2026)
for frase in ("trovami un tecnico per la lavatrice a Lecce e dimmi quanto costa", "quanto costa riparare il frigorifero?", "quanto costa lavare un divano?", "quanto costa far ritirare il materasso vecchio?", "quanto costa spedire una bici da Bari a Milano?",
              "trovami un calzolaio per riparare le scarpe a Bari", "trovami una sarta per accorciare i pantaloni", "quanto costa noleggiare una bici a Otranto?", "trovami un posto dove buttare il frigorifero vecchio", "quanto costa montare un condizionatore?",
              "trovami un mercatino dell'usato a Lecce", "quanto costa cambiare lo schermo di un iPhone 13?", "trovami un negozio di scarpe a Bari aperto adesso", "trovami una lezione di chitarra a Roma e dimmi quanto costa", "quanto costa la garanzia dell'iPhone?"):
    ok(f"niente negozi: {frase}", negozi.vuole(frase) is None, negozi.vuole(frase))
for frase, cosa in (("cerca un frigorifero sotto i 500 euro", "frigorifero"), ("scarpe da corsa numero 42 sotto i 60 euro", "scarpe da corsa numero 42"), ("consigliami un telefono sotto i 300 euro, a occhio", "telefono"), ("cercami una libreria usata", "libreria"),
                    ("trovami una carrozzina usata", "carrozzina"), ("consigliami un cellulare con i tasti grandi sotto i 60 euro", "cellulare con i tasti grandi")):
    v = negozi.vuole(frase)
    ok(f"questo si compra: {frase}", v and v.cosa == cosa, v)
v = negozi.vuole("iphone 13 usato prezzo", "me ne trovi uno per mia cugina Ofelia a meno di 300 euro?")
ok("il prezzo dalle sue parole, il resto non esce", v and v.massimo == 300 and "ofelia" not in v.cosa.lower() and "iphone 13" in v.cosa, v)

annuncio = lambda n, testo: f'<a href="/items/{n}-cosa?referrer=catalog" class="x"><span id="a" hidden="">,</span><span id="b" hidden="">{testo}</span></a>'
VINTED = "".join((annuncio(10000001, "Scarpe Nike Air Max, brand: Nike, condizioni: Buone, taglia: 42, 15.00 €, 16.45 €"), annuncio(10000002, "Stringhe air max 42, brand: Nike, taglia: 42, 1.00 €, 1.75 €"),
                  annuncio(10000003, "Nike Air Max 97, brand: Nike, condizioni: Ottime, taglia: 42, 1.060,00 €, 1.100,00 €"), annuncio(10000004, "Nike Air Max, brand: Nike, taglia: 38, 20.00 €, 21.70 €")))
voci = negozi.da_vinted(VINTED)
ok("Vinted: quattro annunci", len(voci) == 4 and voci[0]["prezzo"] == 16.45 and voci[2]["prezzo"] == 1100 and voci[0]["url"] == "https://www.vinted.it/items/10000001-cosa", voci)
scarpe = negozi.vuole("nike air max 42 sotto i 50 euro su vinted")
ok("solo la sua taglia, nel prezzo, niente stringhe", [x["prezzo"] for x in negozi.adatti(voci, scarpe)] == [16.45], negozi.adatti(voci, scarpe))


def walla(*cose):
    return '<script id="__NEXT_DATA__" type="application/json">' + json.dumps({"props": {"pageProps": {"seoLandingData": {"items": [
        {"title": t, "price": p, "currency": "EUR", "slugId": f"cosa-{i}", "description": d, "sold": venduto, "reserved": False} for i, (t, p, d, venduto) in enumerate(cose)]}}}}) + "</script>"


WALLA = walla(("PS5 con lettore", 400, "senza problemi", False), ("PS5 Digital", 380, "come nuova", False), ("PS5 Slim", 420, "", False), ("PS5 bianca", 390, "", False), ("PS5 venduta", 300, "", True),
              ("Joypad rosa PS5", 40, "", False), ("Gioco per PS5", 200, "", False), ("PS5 da sistemare", 350, "non si accende", False))
trovate = [x["nome"] for x in negozi.adatti(negozi.da_wallapop(WALLA), negozi.vuole("cerco una ps5 usata"))]
ok("console sì; vendute, accessori e rotte no", trovate == ["PS5 con lettore", "PS5 Digital", "PS5 Slim", "PS5 bianca"], trovate)
ok("una pagina cambiata non rompe niente", negozi.da_wallapop("<html>") == [] == negozi.da_vinted("<html>") and negozi.da_wallapop('<script id="__NEXT_DATA__">{"props":[]}</script>') == [])

chiesti = []


async def pagina(url):
    chiesti.append(url)
    return VINTED if "vinted.it" in url else WALLA


negozi._pagina = pagina
search.risultati_subito = lambda q, n=10, recenti=False: [{"titolo": "", "url": "https://it.wallapop.com/search?keywords=ps5", "testo": ""}, {"titolo": "", "url": "https://it.wallapop.com/console/ps5", "testo": ""}]


async def web(testo="- Titolo: testo (https://esempio.it/a)"):
    if testo is None:
        raise RuntimeError("giù")
    return testo


async def prove():
    r = await negozi.unisci(web(), "nike air max 42 sotto i 50 euro su vinted")
    # chi controlla «questo prezzo l'ha letto?» conta gli annunci e le pagine, non le istruzioni coi numeri di quello che ha chiesto lui (30/12/2026)
    ok("quello che e' stato letto davvero", "16,45 € su Vinted" in per_intero.di(r) and "esempio.it/a" in per_intero.di(r) and "Consiglia due o tre cose" not in per_intero.di(r) and "NEGOZI" not in per_intero.di(r), per_intero.di(r))
    nuovo = await negozi.unisci(web(""), "consigliami una friggitrice ad aria sotto 80 euro")
    ok("«sotto i 80 €» detto all'AI non e' un prezzo trovato", "80 €" in nuovo and "80 €" not in per_intero.di(nuovo) and "https://www.amazon.it/" in per_intero.di(nuovo), per_intero.di(nuovo))
    from app import ragionamento, search as motori
    vuoto = await negozi.unisci(web(motori.NON_RISPONDONO), "consigliami una friggitrice ad aria sotto 80 euro")
    ok("i motori non rispondono: coi soli link pronti la ricerca non e' riuscita", vuoto.startswith("NEGOZI") and ragionamento.fallito("ricerca_web", vuoto).startswith("Errore"), ragionamento.fallito("ricerca_web", vuoto))
    ok("e nemmeno se il web non trova niente", ragionamento.fallito("ricerca_web", await negozi.unisci(web(""), "consigliami una friggitrice ad aria sotto 80 euro")) == "nessun risultato")
    ok("col web che risponde si'", ragionamento.fallito("ricerca_web", nuovo + "\n\nDAL WEB:\n- Una (https://esempio.it/a)") == "" and ragionamento.fallito("ricerca_web", r) == "")
    ok("annuncio con prezzo e link, e il web sotto", "16,45 € su Vinted" in r and r.index("NEGOZI") < r.index("DAL WEB") < r.index("esempio.it/a"), r)
    ok("a Vinted solo la cosa e il prezzo", len(chiesti) == 1 and "price_to=50" in chiesti[0], chiesti)
    r = await negozi.unisci(web(), "cerco una ps5 usata")
    ok("Wallapop dalla sua pagina, mai dalla ricerca vietata", chiesti[-1] == "https://it.wallapop.com/console/ps5" and "400 € su Wallapop" in r, chiesti)
    ok("Subito ed eBay pronti da aprire", "https://www.subito.it/" in r and "https://www.ebay.it/" in r and "NON hai letto" in r, r)
    ok("di Roma lo dice Subito", "NON sono solo di Roma" in await negozi.cerca("cerco una ps5 usata a Roma"))
    quanti = len(chiesti)
    r = await negozi.unisci(web(), "consigliami una friggitrice ad aria sotto 80 euro")
    ok("il nuovo: Amazon, idealo, eBay e nessun annuncio usato", "amazon.it" in r and "idealo.it" in r and len(chiesti) == quanti, r)
    guide = []

    async def subito(domanda, consentiti=None, recente=False):
        guide.append(domanda)
        return "- Guida: modello Alfa (https://esempio.it/guida)"
    ricerca_profonda.subito = subito
    r = await negozi.cerca("consigliami delle cuffie bluetooth su amazon")
    ok("un negozio che non si legge: anche le guide", "modello Alfa" in r and guide == ["migliori cuffie bluetooth guida all'acquisto"], (guide, r))
    ok("chi non compra riceve la ricerca com'era", await negozi.unisci(web(), "che tempo fa a Roma") == await web())
    ok("solo i siti consentiti dall'utente", await negozi.unisci(web(), "cerco una ps5 usata", ["ansa.it"]) == await web())
    ok("ricerca vuota: restano i negozi", (await negozi.unisci(web(""), "cerco una ps5 usata")).startswith("NEGOZI"))
    ok("niente di niente", await negozi.unisci(web(""), "ciao") == "")
    try:
        await negozi.unisci(web(None), "ciao")
        ok("il guasto della ricerca si vede", False)
    except RuntimeError:
        ok("il guasto della ricerca si vede", True)

    async def rotta(url):
        raise ValueError
    negozi._pagina = rotta
    negozi._TENUTI.clear()
    r = await negozi.unisci(web(), "cerco una ps5 usata")
    ok("un negozio giù: restano gli altri e il web", "subito.it" in r and "esempio.it/a" in r and "Annunci letti" not in r, r)


asyncio.run(prove())
from app import solo_la_cosa  # noqa: E402
for frase, cosa, mai in (("cerca un materasso per l'ernia", "materasso", "ernia"), ("trovami un materasso per l'ernia sotto i 300 euro", "materasso", "ernia"), ("cerca una sedia da ufficio per il mal di schiena sotto i 150 euro", "sedia da ufficio", "schiena"),
                         ("scarpe per l'alluce valgo numero 38 sotto i 70 euro", "scarpe", "alluce"), ("un regalo per i 40 anni di Verdolini sotto i 50 euro", "regalo per i 40 anni", "verdolini"), ("cerca un tostapane per la cucina sotto i 30 euro", "tostapane per la cucina", ""),
                         ("trovami una coperta per il cane sotto i 20 euro", "coperta per il cane", "")):   # al negozio va la cosa, senza il perché e senza nomi (30/12/2026)
    v = negozi.vuole(frase)
    ok(f"ai negozi solo la cosa: {frase}", v is not None and cosa in v.cosa.lower() and not (mai and mai in v.cosa.lower()), v and v.cosa)
for detta, resta in (("materasso per l'ernia", "materasso"), ("calze per le vene varicose", "calze"), ("per l'ernia", "per l'ernia"), ("tavolo per il giardino", "tavolo per il giardino")):
    ok(f"la cosa senza il perché: {detta}", solo_la_cosa.per_chi_vende(detta).strip() == resta, solo_la_cosa.per_chi_vende(detta))
ok("la pubblicità non è un risultato", "bing.com/aclick" not in search._formatta([{"title": "a", "href": "https://www.bing.com/aclick?x=1", "body": "b"}, {"title": "c", "href": "https://esempio.it", "body": "d"}], 5))
ok("una pagina di Vinted mandata da lui", negozi.della_pagina("https://www.vinted.it/catalog?search_text=x", VINTED).count("\n") == 3 and negozi.della_pagina("https://vinted.it.finto.com/", VINTED) == "")
print("TUTTO OK" if not errori else f"FAIL: {errori}")
sys.exit(bool(errori))
