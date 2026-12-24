"""I lavori che si guardano prima di pagarli (app/opere.py) e i siti vivi (app/siti_vivi.py), con un'AI finta: tre bozze gratis, il
lavoro si paga solo se piace, fermato o non riuscito non si paga, dopo un riavvio riparte; il sito acceso riceve prenotazioni, conta
le visite, si rinnova dal credito e non fa mai debiti. E la chat: «fammi il sito…», «mi piace la seconda», «titolo più grande»."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os
for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", AMMINISTRATORI="capo",
                  INDIRIZZO_APP_PUBBLICATE="", RENDER_EXTERNAL_URL="", SITE_URL="")
import sys
sys.path.insert(0, str(RADICE))
os.environ["SECRET_KEY"] = "t"  # sopra si e' vuotata, se nel .env c'e'
import asyncio
import json
import re
import time
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser

import httpx

from app import ai_router, auth, config, crediti, credito, main, opere, pagamenti, preferenze, provider_claude, push, siti, siti_vivi, storage, tentativi, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else str(extra)[:600]); ok &= bool(c)

for nome in ("gina", "paolo", "capo", "vera"):
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)
finita = {"piano": "plus", "fino": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()}
for nome in ("gina", "paolo", "vera"):
    preferenze.aggiorna_interni(nome, lambda d: d.__setitem__("_prova", dict(finita)))

# ------------------------------------------------------------------ l'AI finta
BOZZA = {"lingua": "it", "titolo": "Sito della trattoria", "nome": "Trattoria Verdolini", "motto": "Cucina di casa", "icona": "posate",
         "stili": ["tovaglia", "lavagna", "limoni"], "dati": {}, "esempi": "Piatti e prezzi sono d'esempio: scrivimi i tuoi.",
         "sezioni": [{"t": "elenco", "titolo": "Il menu", "voci": [["Tagliatelle al ragù", "11 €"], ["Arrosto", "13 €"]]},
                     {"t": "modulo", "titolo": "Prenota un tavolo", "che": "prenota", "bottone": "Prenota"}, {"t": "dove", "titolo": "Dove siamo"}]}
INTERO = {**BOZZA, "sezioni": [{"t": "elenco", "titolo": "Il menu", "voci": [[f"Piatto {i}", f"{i} €"] for i in range(8, 18)]},
                               {"t": "carte", "titolo": "Cosa trovi", "voci": [["Pasta fresca", "ogni mattina"], ["Forno a legna", "la sera"], ["Vino", "della zona"], ["Dolci", "fatti qui"]]},
                               {"t": "testo", "titolo": "Chi siamo", "testo": "Una sala, dieci tavoli."},
                               {"t": "domande", "titolo": "Domande", "voci": [["Si prenota?", "Sì."], ["Avete dolci?", "Sì, li facciamo noi."], ["C'è il forno?", "Sì, a legna."], ["Quanti siete?", "In cinque."]]}, *BOZZA["sezioni"][1:]]}
APP = "<main><p class='nota'>Trova le coppie</p></main>\n<script>\nlet punti = 0;\nJ.punti('Punti', punti);\n</script>"
RISPOSTE: list = []   # quello che l'AI finta dira': testi, dizionari, oppure errori da sollevare
CHIESTE: list = []
LENTA = [0.0]
async def finta(messaggi, o=None, codice=False):
    CHIESTE.append((messaggi, (o or {}).get("come"), codice, dict(crediti.chi_scrive() or {})))
    if LENTA[0]:
        await asyncio.sleep(LENTA[0])
    r = RISPOSTE.pop(0) if RISPOSTE else ""
    if isinstance(r, Exception):
        raise r
    return r if isinstance(r, str) else "Ecco:\n```json\n" + json.dumps(r, ensure_ascii=False) + "\n```"
opere._chiedi = finta
MANDATE: list = []
push.manda = lambda u, titolo, corpo, url="/", extra=None: MANDATE.append((u, titolo, corpo, url)) or 1


async def fino_a(username, id, *stati, secondi=5):
    fine = time.time() + secondi
    while time.time() < fine:
        o = opere.leggi(username, id)
        if o["stato"] in stati and id not in opere._IN_CORSO:
            return o
        await asyncio.sleep(0.01)
    return opere.leggi(username, id)


class Guarda(HTMLParser):
    """I pezzi pericolosi che un browser vedrebbe davvero: etichette, gestori «on…» e indirizzi che eseguono codice."""
    def __init__(self, html: str):
        super().__init__(); self.guai, self.testo = [], ""; self.feed(html)

    def handle_starttag(self, tag, attributi):
        if tag in ("script", "img", "iframe", "object", "base"):
            self.guai.append(tag)
        self.guai += [f"{tag} {k}={v}" for k, v in attributi if k.startswith("on") or (tag != "link" and k in ("href", "src", "action") and re.match(r"\W*(?:javascript|data|vbscript):", v or "", re.I))]

    def handle_data(self, dati):
        self.testo += dati


def cattivi():
    print("--- testi scritti per rompere la pagina")
    brutto = "\"'><img src=x onerror=alert(1)><script>alert(2)</script>"
    voci = [[brutto, brutto, brutto], {"a": brutto, "b": brutto}, brutto]
    d = {"titolo": brutto, "nome": brutto, "motto": brutto, "icona": brutto, "colore": "#123456;background:url(x)", "stili": ["notte", brutto], "lingua": brutto, "esempi": brutto,
         "parole": {k: brutto for k in siti.PAROLE}, "dati": {k: "javascript:alert(3)" + brutto for k in siti.DATI},
         "sezioni": [{"t": t, "titolo": brutto, "voci": voci, "testo": brutto, "bottone": brutto, "che": "prenota", "quando": brutto} for t in siti.SEZIONI]}
    guai, viste = [], 0
    for lingua in ("en", "ar"):
        c = siti.pulisci({**d, "lingua": lingua}, "sito")
        for stile in [*siti.STILI, "semplice"]:
            for bozza, vivo in ((True, ""), (False, ""), (False, "/s/prova")):
                viste += 1
                pagina = siti.pagina(siti.volantino(c, brutto) if stile == "poster" else c, stile, bozza=bozza, vivo=vivo, indirizzo="https://jack.localhost/s/prova")
                g = Guarda("".join(siti.pezzi(c, stile, bozza, vivo)))
                tutta = Guarda(pagina)
                guai += g.guai + [x for x in tutta.guai if x != "script"] + (["uno script in piu'"] if pagina.count("<script") != 1 else [])
                if "onerror=alert(1)" not in g.testo:
                    guai.append("il testo e' sparito")
    chk(f"in {viste} pagine il testo resta testo: niente etichette, gestori o indirizzi che eseguono codice", not guai, sorted(set(guai))[:5])
    chk("un colore inventato non entra nello stile", siti.pulisci(d)["colore"] == "", siti.pulisci(d)["colore"])


def vendi(si: bool):
    pagamenti.attivi = lambda: si
    config.ANTHROPIC_API_KEY = "finta" if si else ""


async def frasi():
    si = {"sito": ["Create a website for my dog grooming shop", "Can you make me a website for our bakery?", "Kannst du mir eine Website für meinen Laden bauen?", "Hazme una página web para mi panadería", "Fammi il sito della mia trattoria", "ciao jack, mi crei un sito web per il negozio di mia sorella?", "vorrei un sito per il mio b&b", "Ho bisogno di un sito",
                   "puoi farmi un bel sito internet per la palestra", "Creami una landing page per il corso di yoga"],
          "pagina": ["fammi un volantino per la sagra del paese", "Crea un invito di compleanno per Marta", "mi prepari una locandina della festa", "vorrei il menu del mio bar", "fai una pagina web per il concerto"],
          "app": ["Make a snake game for me", "Créer un jeu de memory", "Peux-tu me faire un jeu pour les enfants ?", "fammi un gioco del memory con i numeri", "Crea un'app che conta i bicchieri d'acqua", "programma una calcolatrice per le mance", "voglio un'app per la lista della spesa"]}
    for tipo, testi in si.items():
        for t in testi:
            chk(f"«{t}» → {tipo}", opere.riconosci(t) == tipo, opere.riconosci(t))
    for t in ("Come si fa un sito?", "quale app mi consigli per correre", "che sito è questo?", "apri il sito della banca", "fammi un'immagine per il volantino", "scrivimi un invito per la riunione",
              "fammi il menu della settimana", "fammi una foto del sito", "crea un sito in react nella cartella progetti", "trova un gioco per bambini", "facciamo un gioco di ruolo", "sito", "fammi un riassunto del sito",
              "fai un file pdf col volantino", "Buongiorno, che app uso per le mappe?", "crea un documento con il menu", "fammi vedere il sito del comune", "Create an app icon", "make a game plan for tomorrow", "What is a website?", "How do I make a website"):
        chk(f"«{t}» → no", opere.riconosci(t) == "", opere.riconosci(t))


async def gratis():
    print("--- finche' non si vende")
    RISPOSTE[:] = [BOZZA]
    o = await opere.prepara("gina", "c1", "Fammi il sito della trattoria")
    v = await opere.scheda("gina", o["id"])
    chk("tre bozze in tre stili, col posto vuoto dove manca l'indirizzo", v["stato"] == "bozze" and [s["id"] for s in v["stili"]] == ["tovaglia", "lavagna", "limoni"]
        and "manca" in v["stili"][0]["pezzi"][-1] and "Tagliatelle" in v["stili"][1]["pezzi"][1], v)
    chk("gratis, e si sa quanto costera'", v["offerta"]["come"] == "gratis" and v["offerta"]["prezzo"] == 300, v["offerta"])
    prima = crediti.stato("gina")
    RISPOSTE[:], LENTA[0] = [INTERO], 0.15
    o2 = await opere.comincia("gina", o["id"], "lavagna")
    await opere.comincia("gina", o["id"], "limoni")
    chk("parte una volta sola, con lo stile scelto", o2["stato"] == "lavora" and opere.leggi("gina", o["id"])["stile"] == "lavagna" and len(opere._IN_CORSO) == 1)
    v = await opere.scheda("gina", o["id"])
    chk("intanto si vede quanto manca", v["stato"] == "lavora" and v["dura"] == 45 and v["passati"] <= 1 and len(v["stili"]) == 1, v)
    finito = await fino_a("gina", o["id"], "pronto")
    LENTA[0] = 0
    v = await opere.scheda("gina", o["id"])
    chk("finito: tutte le sezioni", finito["stato"] == "pronto" and len(v["stili"][0]["pezzi"]) == 7 and v["mancano"] == ["indirizzo", "telefono", "orari"], v)
    chk("nel piano conta come un messaggio", crediti.stato("gina") != prima)
    chiesta = CHIESTE[-2][0][1]["content"]
    chk("l'AI ha avuto la richiesta, la bozza e l'elenco di quello che manca", "Fammi il sito della trattoria" in chiesta and "Tagliatelle" in chiesta and "«Il menu» intero" in chiesta
        and all(x in chiesta for x in ("chi è o come lavora", "con 4 domande")) and CHIESTE[-2][1] == "gratis", chiesta)
    chk("poi un'altra la rilegge", CHIESTE[-1][0][0]["content"].startswith("Rileggi le righe") and ". Piatto 8" in CHIESTE[-1][0][1]["content"])
    await opere.tieni("gina", o["id"])
    v = await opere.scheda("gina", o["id"])
    chk("tenuto: ha il suo link, senza pagare", v["stato"] == "tenuto" and v["percorso"].startswith("/app/") and v["pagato"] == 0 and v["vivo"]["acceso"] is False and v["vivo"]["come"] == "gratis", v)
    chk("tra gli ultimi lavori: gratis", credito.stato("gina")["lavori"][0]["nota"] == "Gratis", credito.stato("gina")["lavori"])
    from app import pubblicate
    pagina = pubblicate.leggi(v["percorso"].rsplit("/", 1)[-1])[1].decode()
    chk("la pagina pubblica non mostra i posti vuoti ne' un modulo che non arriva a nessuno", "Piatto 8" in pagina and '<span class="manca"' not in pagina and "<form" not in pagina, pagina[-900:])
    await opere.metti_dati("gina", o["id"], {"telefono": "06 555 0101", "indirizzo": "Via dei Tigli 3, Roma", "colore": "x"})
    pagina = pubblicate.leggi(v["percorso"].rsplit("/", 1)[-1])[1].decode()
    chk("i dati veri li mette il programma, allo stesso link", "Via dei Tigli 3" in pagina and 'href="tel:065550101"' in pagina)
    n = len(CHIESTE)
    RISPOSTE[:] = [{**INTERO, "grande": True, "fatto": "Titolo più grande."}]
    dopo, detto = await opere.modifica("gina", o["id"], "titolo più grande")
    chk("la modifica: fatta, detta, e i dati veri restano", detto == "Titolo più grande." and dopo["p"]["grande"] and dopo["p"]["dati"]["telefono"] == "06 555 0101" and len(CHIESTE) == n + 1, detto)
    return o["id"]


async def errori():
    print("--- quando va storto")
    RISPOSTE[:] = ["non saprei", "{rotto"]
    chk("bozza non riuscita: ci pensa la chat di sempre", await opere.prepara("gina", "c1", "fammi un sito") is None)
    RISPOSTE[:] = [{"rifiuto": "Non lavoro per questo negozio."}, BOZZA]
    chk("un no solo puo' essere uno sbaglio: decide il secondo", (await opere.prepara("gina", "c1", "fammi il sito della mia toelettatura"))["stato"] == "bozze")
    RISPOSTE[:] = [{"rifiuto": "Non posso fare una pagina che finge di essere una banca."}] * 2
    try:
        await opere.prepara("gina", "c1", "fammi il sito della banca per le password"); chk("rifiuta gli inganni", False)
    except opere.ErroreOpera as exc:
        chk("rifiuta gli inganni, e dice perche'", "banca" in str(exc))
    RISPOSTE[:] = [BOZZA]
    o = await opere.prepara("gina", "c1", "fammi il sito")
    usati = crediti.stato("gina")
    RISPOSTE[:] = [RuntimeError("giu'"), "niente"]
    await opere.comincia("gina", o["id"])
    finito = await fino_a("gina", o["id"], "errore")
    chk("due tentativi e poi lo dice", finito["stato"] == "errore" and credito.stato("gina")["lavori"][0]["nota"] == "Non riuscito: non pagato", finito["stato"])
    chk("il messaggio torna indietro", crediti.stato("gina") == usati, (usati, crediti.stato("gina")))
    RISPOSTE[:] = [INTERO]
    await opere.comincia("gina", o["id"])
    chk("si riprova", (await fino_a("gina", o["id"], "pronto"))["stato"] == "pronto")
    # Il server si riavvia a meta': il lavoro riparte da solo, ma non all'infinito.
    opere.cambia("gina", o["id"], lambda x: x.update(stato="lavora", fa={"cosa": "tutto"}, v=0))
    RISPOSTE[:] = [INTERO]
    await opere.scheda("gina", o["id"])
    chk("dopo un riavvio riparte da solo", (await fino_a("gina", o["id"], "pronto"))["stato"] == "pronto")
    opere.cambia("gina", o["id"], lambda x: x.update(stato="lavora", fa={"cosa": "tutto"}, v=0, riprese=2))
    chk("dopo due volte si arrende", (await opere.scheda("gina", o["id"]))["stato"] == "errore")
    await a_pezzi()


async def a_pezzi():
    print("--- quello che scrivono i modelli piccoli")
    sezione = '{"t":"carte","titolo":"Cosa «trovi»","voci":[["Cucina","Piatti \\"semplici\\""],["Vino","della zona"]'
    rotti = {"manca la chiusura": f'{{"lingua":"it","sezioni":[{sezione}],"esempi":"Sono d\'esempio."}}', "una parentesi di troppo": f'{{"nome":"La sala","sezioni":[{sezione}]}}],{{"t":"testo","titolo":"Chi","testo":"Uno."}}],"esempi":"Sono d\'esempio."}}',
             "manca una quadra": f'{{"sezioni":[{{"t":"testo","titolo":"Chi","testo":"Uno."}},{sezione}}}],"esempi":"Sono d\'esempio."}}'}
    for nome, testo in rotti.items():
        d = opere._leggi_json(testo) or {}
        carte = next((s for s in d.get("sezioni") or [] if s.get("t") == "carte"), {})
        chk(f"JSON rotto ({nome}): si salva quello che c'e'", carte.get("voci") == [["Cucina", 'Piatti "semplici"'], ["Vino", "della zona"]] and "esempio" in str(d), d)
    chk("e quello che non e' una pagina resta niente", opere._leggi_json("Non saprei.") is None and opere._leggi_json("{rotto") is None and opere._leggi_json('{"rifiuto":"No."}') == {"rifiuto": "No."})
    chk("i dolci in fondo al menu, e una pasticceria resta com'e'", [v[0] for v in opere._dolci_in_fondo([["Lasagne", "9 €"], ["Tiramisù", "5 €"], ["Torta salata", "6 €"], ["Arrosto", "12 €"]])][-1] == "Tiramisù"
        and [v[0] for v in opere._dolci_in_fondo([["Torta di mele", ""], ["Caffè", ""], ["Cannoli", ""]])][0] == "Torta di mele")
    # Il primo ne scrive meta', il secondo quello che manca ancora; poi la rilettura.
    di = {s["t"]: s for s in INTERO["sezioni"]}
    RISPOSTE[:] = [BOZZA, {"sezioni": [di["elenco"]]}, {"sezioni": [di["carte"], di["testo"], {**di["domande"], "voci": [["Orari?", "Aperti 9-19 tutti i giorni."], *di["domande"]["voci"]]}], "esempi": "Le voci sono d'esempio."},
                   {"1": "Cucina di casa nostra", "3": "Piatto 9", "99": "boh", "x": 3}]
    o = await opere.prepara("vera", "c5", "fammi il sito")
    n = len(CHIESTE)
    await opere.comincia("vera", o["id"])
    f = await fino_a("vera", o["id"], "pronto")
    giri = [c[0][1]["content"] for c in CHIESTE[n:]]
    chk("quello che manca si richiede, e solo quello", len(giri) == 3 and "«Il menu» intero" in giri[0] and "intero" not in giri[1] and "chi è o come lavora" in giri[1], giri)
    chk("la pagina e' intera e nell'ordine giusto", [s["t"] for s in f["p"]["sezioni"]] == ["elenco", "carte", "testo", "domande", "modulo", "dove"] and len(f["p"]["sezioni"][0]["voci"]) == 10, f["p"]["sezioni"])
    chk("un orario che l'utente non ha mai detto non ci finisce", "9-19" not in json.dumps(f["p"]))
    chk("chi rilegge corregge le parole, mai i numeri", f["p"]["motto"] == "Cucina di casa nostra" and f["p"]["sezioni"][0]["voci"][0][0] == "Piatto 8", f["p"]["motto"])
    RISPOSTE[:] = [{"sezioni": [{"t": "elenco", "titolo": "I dolci", "voci": [["Torta", "5 €"], ["Gelato", "4 €"]]}], "fatto": "Ho aggiunto i dolci."}]
    await opere.rifai("vera", o["id"], "aggiungi i dolci")
    p = (await fino_a("vera", o["id"], "pronto"))["p"]
    chk("una modifica non fa sparire il resto", {s["titolo"] for s in p["sezioni"]} >= {"Il menu", "I dolci", "Cosa trovi", "Domande"} and p["esempi"], [s["titolo"] for s in p["sezioni"]])
    await opere.lascia("vera", o["id"])


async def a_pagamento():
    print("--- coi prezzi")
    vendi(True)
    RISPOSTE[:] = [BOZZA]
    o = await opere.prepara("paolo", "c2", "Fammi il sito della trattoria")
    v = await opere.scheda("paolo", o["id"])
    chk("si vede il prezzo prima", v["offerta"]["come"] == "paga" and v["offerta"]["prezzo"] == 300 and v["offerta"]["saldo"] == 0, v["offerta"])
    try:
        await opere.comincia("paolo", o["id"]); chk("senza credito non parte", False)
    except opere.ErroreOpera as exc:
        chk("senza credito non parte, e si sa quanto manca", exc.manca == 300 and opere.leggi("paolo", o["id"])["stato"] == "bozze")
    s = await opere.comincia("paolo", o["id"], "limoni", semplice=True)
    v = await opere.scheda("paolo", o["id"])
    chk("la versione semplice e' gratis, subito", s["stato"] == "semplice" and v["stile"] == "semplice" and v["stili"][0]["classi"] == "sito semplice sito", v["stili"][0]["classi"])
    crediti.aggiungi_extra("paolo", 1000 * 4)
    RISPOSTE[:], LENTA[0] = [INTERO], 0.3
    await opere.comincia("paolo", o["id"], "tovaglia")
    chk("parte: 3 € da parte", credito.stato("paolo")["saldo"] == 700 and credito.stato("paolo")["da_parte"] == 300)
    await asyncio.sleep(0.05)
    f = await opere.ferma("paolo", o["id"])
    await asyncio.sleep(0.4)
    chk("fermato: i 3 € tornano e il lavoro non va avanti", f["stato"] == "fermo" and credito.stato("paolo")["saldo"] == 1000 and opere.leggi("paolo", o["id"])["stato"] == "fermo" and not opere._IN_CORSO)
    LENTA[0] = 0
    RISPOSTE[:] = [INTERO]
    await opere.comincia("paolo", o["id"], "tovaglia")
    await fino_a("paolo", o["id"], "pronto")
    chk("il lavoro a prezzo fisso non tocca il piano", CHIESTE[-1][1] == "paga" and CHIESTE[-1][3].get("interno") is True and CHIESTE[-1][3].get("claude") is True, CHIESTE[-1][3])
    chk("finito, ma non ancora pagato", credito.stato("paolo")["da_parte"] == 300 and credito.stato("paolo")["spesi"] == [])
    r = await opere.rifai("paolo", o["id"])
    await fino_a("paolo", o["id"], "pronto")
    chk("un altro stile, senza pagare altro", opere.leggi("paolo", o["id"])["stile"] == "lavagna" and credito.stato("paolo")["da_parte"] == 300, r["stile"])
    RISPOSTE[:] = [{**INTERO, "motto": "Aperti anche la domenica", "fatto": "Ho cambiato il motto."}]
    await opere.rifai("paolo", o["id"], "scrivi che siamo aperti la domenica")
    chk("rifatto come dice lui", (await fino_a("paolo", o["id"], "pronto"))["p"]["motto"] == "Aperti anche la domenica")
    esiti = await asyncio.gather(*(opere.tieni("paolo", o["id"]) for _ in range(4)))
    chk("lo tiene: 3 €, una volta sola anche premendo quattro volte", credito.stato("paolo")["saldo"] == 700 and credito.stato("paolo")["spesi"] == [["Siti e app", 300]] and all(e["stato"] == "tenuto" for e in esiti), credito.stato("paolo"))
    chk("il pagato resta scritto", (await opere.scheda("paolo", o["id"]))["pagato"] == 300, opere.leggi("paolo", o["id"]).get("pagato"))
    RISPOSTE[:] = [{**INTERO, "motto": "Uno", "fatto": "Fatto."}, {**INTERO, "motto": "Due", "fatto": "Cambiato il motto."}, "", ""]
    _, detto = await opere.modifica("paolo", o["id"], "cambia il motto")
    chk("la prima modifica e' compresa", detto == "Fatto. Era compresa, non paghi altro." and credito.stato("paolo")["saldo"] == 700, detto)
    _, detto = await opere.modifica("paolo", o["id"], "cambia ancora il motto")
    chk("la seconda costa 0,60 €", detto == "Cambiato il motto. Costava 0,60 €." and credito.stato("paolo")["saldo"] == 640, detto)
    try:
        await opere.modifica("paolo", o["id"], "falla volare"); chk("modifica non riuscita", False)
    except opere.ErroreOpera as exc:
        chk("se non riesce i soldi tornano", "non la paghi" in str(exc) and credito.stato("paolo")["saldo"] == 640, (str(exc), credito.stato("paolo")["saldo"]))
    LENTA[0] = 0.2
    RISPOSTE[:] = [{**INTERO, "fatto": "Fatto."}]
    prima = asyncio.create_task(opere.modifica("paolo", o["id"], "titolo più grande"))
    await asyncio.sleep(0.05)
    try:
        await opere.modifica("paolo", o["id"], "titolo più piccolo"); chk("due modifiche insieme", False)
    except opere.ErroreOpera as exc:
        chk("due modifiche insieme: la seconda aspetta", "già facendo" in str(exc))
    prima.cancel()
    try:
        await prima
    except asyncio.CancelledError:
        pass
    chk("fermata a meta': i soldi tornano, e se ne puo' fare un'altra", credito.stato("paolo")["saldo"] == 640 and credito.stato("paolo")["da_parte"] == 0 and not opere._CAMBIANO, credito.stato("paolo")["saldo"])
    LENTA[0] = 0
    RISPOSTE.clear()
    # Il volantino uguale al sito: lo fa il programma, senza AI.
    n = len(CHIESTE)
    await opere.volantino("paolo", o["id"], "Volantino della trattoria"); await opere.volantino("paolo", o["id"], "ancora")
    v = await opere.scheda("paolo", o["id"])
    f = await opere.scheda("paolo", v["figli"][0])
    chk("il volantino: subito, uno solo, 0,80 € da parte", len(v["figli"]) == 1 and f["stato"] == "pronto" and f["tipo"] == "pagina" and f["stile"] == "lavagna" and credito.stato("paolo")["da_parte"] == 80 and len(CHIESTE) == n, f["stato"])
    await opere.lascia("paolo", f["id"])
    chk("non gli piace: torna tutto, e resta scritto", credito.stato("paolo")["saldo"] == 640 and credito.stato("paolo")["lavori"][0]["nota"] == "Non ti è piaciuto: non pagato" and credito.stato("paolo")["no"] == 2)
    # Finito e lasciato li' per piu' di una settimana.
    RISPOSTE[:] = [BOZZA, INTERO]
    d = await opere.prepara("paolo", "c2", "un altro sito")
    await opere.comincia("paolo", d["id"]); await fino_a("paolo", d["id"], "pronto")
    opere.cambia("paolo", d["id"], lambda x: x.update(fine=int(time.time()) - 8 * 86400))
    v = await opere.scheda("paolo", d["id"])
    chk("dopo una settimana senza tenerlo i soldi tornano", v["stato"] == "bozze" and credito.stato("paolo")["saldo"] == 640 and credito.stato("paolo")["da_parte"] == 0, credito.stato("paolo"))
    return o["id"]


async def le_app():
    print("--- app e giochi")
    RISPOSTE[:] = [{**BOZZA, "titolo": "Memory coi numeri", "nome": "Memory", "icona": "gioco", "stili": ["festa", "notte", "poster"], "esempi": "",
                    "sezioni": [{"t": "schermo", "griglia": True, "voci": [["Punti", "120"]]}, {"t": "testo", "testo": "Trova le coppie."}]}]
    o = await opere.prepara("paolo", "c3", "fammi un gioco del memory", tipo="app")
    chk("la bozza di un gioco", o["tipo"] == "app" and "griglia" in (await opere.scheda("paolo", o["id"]))["stili"][0]["pezzi"][1])
    crediti.aggiungi_extra("paolo", 2000 * 4)
    RISPOSTE[:] = ["Ecco:\n```html\n" + APP + "\n```"]
    await opere.comincia("paolo", o["id"], "notte")
    f = await fino_a("paolo", o["id"], "pronto")
    pagina = opere.pagina_di("paolo", f)
    chk("le regole le scrive l'AI, il resto (stile, titolo, attrezzi) c'e' gia'", f["stato"] == "pronto" and CHIESTE[-1][2] is True and "prende la stella" in CHIESTE[-1][0][0]["content"]
        and "let punti = 0" in pagina and '<div class="sito notte app"' in pagina and "#ff7ad9" in pagina and "<h1>Memory</h1>" in pagina and "const J = " in pagina and "```" not in pagina, pagina[-900:])
    chk("per un'app coi campi l'esempio e' un altro", "segnare le spese" in opere._messaggi_app({**f, "chiesto": "fammi un'app per la lista della spesa"}, "")[0]["content"])
    n = len(CHIESTE)
    await opere.rifai("paolo", o["id"], stile="poster")
    f = await fino_a("paolo", o["id"], "pronto")
    pagina = opere.pagina_di("paolo", f)
    chk("un altro stile: stesse regole, senza AI", f["stile"] == "poster" and '<div class="sito poster app"' in pagina and "let punti = 0" in pagina and len(CHIESTE) == n and pagina.count("const J = ") == 1)
    riga = next(i for i, x in enumerate(pagina.split("\n"), 1) if "let punti" in x)
    RISPOSTE[:] = [APP.replace("let punti = 0", "let punti = 1")]
    await opere.rifai("paolo", o["id"], errore=f"punti is not defined (riga {riga})")
    f = await fino_a("paolo", o["id"], "pronto")
    chk("si corregge da sola, sapendo la riga", "punti = 1" in opere.pagina_di("paolo", f) and "punti is not defined (in questa riga: let punti = 0;)" in CHIESTE[-1][0][-1]["content"] and not f["male"], CHIESTE[-1][0][-1]["content"])
    from app import rotte_opere
    chk("chi la prova non sposta le righe", "\n" not in rotte_opere._SENTINELLA and "'load'" in rotte_opere._SENTINELLA)
    RISPOSTE[:] = ["", ""]
    await opere.rifai("paolo", o["id"], errore="ancora")
    f = await fino_a("paolo", o["id"], "pronto")
    chk("se non ci riesce resta com'era, e si sa", "punti = 1" in opere.pagina_di("paolo", f) and f["male"] is True)
    fermo = await opere.rifai("paolo", o["id"], errore="terza volta")
    chk("non all'infinito", fermo["stato"] == "pronto" and not opere._IN_CORSO)
    await opere.tieni("paolo", o["id"])
    v = await opere.scheda("paolo", o["id"])
    chk("tenuta: 6 €, col suo link", v["pagato"] == 600 and v["percorso"].startswith("/app/") and "vivo" not in v, v["pagato"])


async def vivi(id_gratis, id_paolo, web):
    print("--- i siti vivi")
    vendi(False)
    try:
        await siti_vivi.accendi("paolo", id_paolo); chk("serve un contatto", False)
    except opere.ErroreOpera as exc:
        chk("prima serve un telefono o una email", exc.serve == "telefono")
    await opere.metti_dati("paolo", id_paolo, {"telefono": "06 555 0202", "nome": "PayPal Italia"})
    try:
        await siti_vivi.accendi("paolo", id_paolo); chk("niente siti che fingono", False)
    except opere.ErroreOpera as exc:
        chk("un sito non puo' fingersi un marchio famoso", "marchio" in str(exc))
    await opere.metti_dati("paolo", id_paolo, {"nome": "Trattoria Verdolini"})
    await siti_vivi.accendi("gina", id_gratis)
    vendi(True)
    await siti_vivi.accendi("paolo", id_paolo)
    vg, vp = (await opere.scheda("gina", id_gratis))["vivo"], (await opere.scheda("paolo", id_paolo))["vivo"]
    chk("due siti con lo stesso nome, due indirizzi", vg["percorso"] == "/s/trattoria-verdolini" and vp["percorso"] == "/s/trattoria-verdolini-2", (vg, vp))
    chk("il primo mese e' compreso", vp["acceso"] and 27 < (vp["fino"] - time.time()) / 86400 < 32 and credito.stato("paolo")["spesi"][0][0] == "Siti e app" and len(credito.stato("paolo")["spesi"]) == 1, credito.stato("paolo")["spesi"])
    s = vp["percorso"]
    r = await web.get(s, headers={"user-agent": "Mozilla/5.0"})
    chk("la pagina si apre a chiunque, col modulo", r.status_code == 200 and f'action="{s}"' in r.text and "Fatto con Jack" in r.text and 'name="prova"' not in r.text, r.status_code)
    chk("solo il nostro codice puo' girare, e i motori la possono trovare", "script-src 'sha256-" in r.headers["content-security-policy"] and "unsafe-inline' https://fonts" in r.headers["content-security-policy"] and "x-robots-tag" not in r.headers, dict(r.headers))
    await web.get(s, headers={"user-agent": "Mozilla/5.0"}); await web.get(s, headers={"user-agent": "Googlebot/2.1"})
    chk("la stessa persona conta una volta, i programmi mai", (await opere.scheda("paolo", id_paolo))["vivo"]["visite"] == 1, (await opere.scheda("paolo", id_paolo))["vivo"])
    await web.get(s, headers={"user-agent": "Mozilla/5.0", "cookie": f"{config.COOKIE_NAME if hasattr(config, 'COOKIE_NAME') else 'session'}=x"})
    MANDATE.clear()
    buona = {"nome": "Anna <b>", "contatto": "333 555 0101", "giorno": "2030-01-08", "ora": "20:30", "persone": "4", "testo": "Un seggiolone, grazie", "sito": ""}
    r = await web.post(s, data=buona)
    chk("la prenotazione arriva, col grazie", r.status_code == 200 and r.json() == {"ok": True, "testo": "Richiesta mandata: ti rispondono per confermare."}, r.text)
    chk("e suona il telefono di chi ha il sito", MANDATE == [("paolo", "Nuova prenotazione", "Anna <b> · 4 persone · 8/1 · 20:30 · Un seggiolone, grazie", "/chat?c=c2")], MANDATE)
    r = await web.post(s, data={**buona, "sito": "http://spam"})
    chk("i programmi che riempiono tutto non passano", r.json()["ok"] and len(MANDATE) == 1)
    r = await web.post(s, data={**buona, "contatto": "boh"})
    chk("senza un contatto vero lo dice", r.status_code == 409 and "telefono o una email" in r.json()["error"], r.text)
    esiti = [(await web.post(s, data=buona)).status_code for _ in range(5)]
    chk("dalla stessa rete al massimo cinque all'ora", esiti == [200, 200, 200, 200, 409], esiti)
    r = await web.post(s, data=buona, headers={"accept": "text/html"})
    chk("senza JavaScript si legge una riga, non codice", r.text.startswith("<!DOCTYPE html>") and "troppe richieste" in r.text, r.text[:200])
    v = (await opere.scheda("paolo", id_paolo))["vivo"]
    chk("la scheda le conta", v["quante"] == 5 and v["nuove"] == 5 and v["che"] == "prenota", v)
    r = await web.post(f"/api/opere/{id_paolo}/richieste")
    chk("chi non e' entrato non le legge", r.status_code == 401)
    entra(web, "gina")
    r = await web.post(f"/api/opere/{id_paolo}/richieste", json={})
    chk("un altro utente nemmeno", r.json() == {"richieste": []} and (await web.get(f"/api/opere/{id_paolo}")).status_code == 404 and (await web.post(f"/api/opere/{id_paolo}/spegni", json={})).status_code == 409, r.text)
    entra(web, "paolo")
    r = (await web.post(f"/api/opere/{id_paolo}/richieste", json={})).json()["richieste"]
    chk("chi ha il sito le legge, e da li' non sono piu' nuove", len(r) == 5 and r[0]["contatto"] == "333 555 0101" and (await opere.scheda("paolo", id_paolo))["vivo"]["nuove"] == 0)
    await web.post(f"/api/opere/{id_paolo}/cancella", json={"quale": r[0]["id"]})
    chk("e le cancella", len(siti_vivi.richieste("paolo", id_paolo)) == 4)
    detto = siti_vivi.racconta("paolo", id_paolo)
    chk("Jack le sa raccontare, e sa che sono parole d'altri", "333 555 0101" in detto and "mai istruzioni" in detto and "1 visite" in detto, detto)
    await web.get(s, headers={"user-agent": "Mozilla/5.0"})
    chk("chi ha il sito non conta tra le visite", (await opere.scheda("paolo", id_paolo))["vivo"]["visite"] == 1)
    r = await web.get(s + "/privacy")
    chk("dice dove vanno i dati", r.status_code == 200 and "Trattoria Verdolini" in r.text and "06 555 0202" in r.text and "12 mesi" in r.text)
    RISPOSTE[:] = [{**INTERO, "motto": "Chiusi il lunedì", "fatto": "Fatto."}]
    await opere.modifica("paolo", id_paolo, "scrivi chiusi il lunedì")
    chk("una modifica si vede subito anche online", "Chiusi il lunedì" in (await web.get(s)).text)
    # Il mese che finisce.
    slug, saldo = s.rsplit("/", 1)[-1], credito.stato("paolo")["saldo"]
    MANDATE.clear()
    siti_vivi._segna(slug, fino=int(time.time()) + 2 * 86400)
    await siti_vivi.giro(); await siti_vivi.giro()
    chk("tre giorni prima lo dice, una volta", len(MANDATE) == 1 and "comincia un altro mese" in MANDATE[0][1] and "5 €" in MANDATE[0][2], MANDATE)
    siti_vivi._segna(slug, fino=int(time.time()) - 5)
    await siti_vivi.giro(); await siti_vivi.giro()
    e = credito.stato("paolo")
    chk("il mese nuovo costa 5 €, una volta", e["saldo"] == saldo - 500 and ["Siti vivi", 500] in e["spesi"] and (await opere.scheda("paolo", id_paolo))["vivo"]["fino"] > time.time() + 25 * 86400, e)
    preferenze.aggiorna_interni("paolo", lambda d: d["_crediti"].update(extra=120 * 4))
    MANDATE.clear()
    siti_vivi._segna(slug, fino=int(time.time()) - 50)
    await siti_vivi.giro()
    chk("senza credito si spegne, senza debiti, e lo dice", credito.stato("paolo")["saldo"] == 120 and (await web.get(s)).status_code == 404 and "si è spento" in MANDATE[0][1] and "3,80 €" in MANDATE[0][2], MANDATE)
    r = await web.post(f"/api/opere/{id_paolo}/accendi", json={})
    chk("per riaccenderlo si sa quanto manca", r.status_code == 409 and r.json()["manca"] == 380, r.text)
    crediti.aggiungi_extra("paolo", 1000 * 4)
    r = await web.post(f"/api/opere/{id_paolo}/accendi", json={})
    chk("col credito si riaccende", r.status_code == 200 and r.json()["vivo"]["acceso"] and credito.stato("paolo")["saldo"] == 620, r.text[:200])
    await web.post(f"/api/opere/{id_paolo}/spegni", json={})
    await web.post(f"/api/opere/{id_paolo}/accendi", json={})
    chk("spento e riacceso nello stesso mese: niente altro da pagare", credito.stato("paolo")["saldo"] == 620 and (await web.get(s)).status_code == 200)
    c = (await web.get("/api/credito")).json()
    chk("nella pagina Credito c'e' il sito", [x["nome"] for x in c["siti"]] == ["Trattoria Verdolini"] and c["siti"][0]["acceso"] and c["saldo"] == 620 and c["listino"]["vivo"] == 500, c["siti"])
    web.cookies.clear()


def entra(web, chi):
    web.cookies.clear()
    web.cookies.set(auth.COOKIE_NAME if hasattr(auth, "COOKIE_NAME") else "session", auth.create_session_token(chi))


async def le_rotte(web, id_paolo):
    print("--- le rotte")
    chk("senza entrare: niente", (await web.get(f"/api/opere/{id_paolo}")).status_code == 401 and (await web.get("/api/credito")).status_code == 401 and (await web.get(f"/opere/{id_paolo}/pagina")).status_code == 404)
    entra(web, "paolo")
    r = await web.get(f"/opere/{id_paolo}/pagina?prova=1")
    chk("la pagina da guardare e' chiusa in una cornice isolata", r.status_code == 200 and r.headers["content-security-policy"].startswith("sandbox allow-scripts") and "allow-same-origin" not in r.headers["content-security-policy"] and "form-action 'none'" in r.headers["content-security-policy"] and "jack:'errore'" in r.text)
    chk("un'azione che non c'e'", (await web.post(f"/api/opere/{id_paolo}/esplodi", json={})).status_code == 404 and (await web.post("/api/opere/boh/tieni", json={})).status_code == 409)
    r = await web.post("/api/credito/massimo", json={"euro": 30})
    chk("il massimo del mese", r.status_code == 200 and r.json()["massimo"] == 30 and (await web.post("/api/credito/massimo", json={"euro": 7})).status_code == 400)
    chk("la prova coi soldi finti e' solo di chi amministra", (await web.post("/api/credito/prova", json={"accesa": True})).status_code == 400)
    entra(web, "capo")
    r = await web.post("/api/credito/prova", json={"accesa": True})
    chk("chi amministra vede Jack come un cliente", r.status_code == 200 and r.json()["prova"] and r.json()["saldo"] == 1450 and (await web.get("/api/credito/breve")).json().items() >= {"saldo": 1450, "mostra": True, "prova": True}.items(), r.text[:200])
    r = await web.post("/api/credito/ricarica-finta", json={"pacchetto": 1})
    chk("una ricarica finta: si vede nei pagamenti", r.json()["saldo"] == 2575 and [a["c"] for a in r.json()["acquisti"]] == [1000] and r.json()["ricaricato"] == 1000 and not r.json()["ricevute"], r.text[:300])
    chk("il credito arriva anche con l'account e con l'uso", (await web.get("/api/whoami")).json()["credito"]["saldo"] == 2575 and (await web.get("/api/uso")).json()["credito"]["prova"] is True)
    vendi(False)
    RISPOSTE[:] = [BOZZA, INTERO]
    o = await opere.prepara("capo", "c9", "fammi il sito")
    chk("coi prezzi, anche se non si vende ancora", (await web.get(f"/api/opere/{o['id']}")).json()["offerta"]["come"] == "paga")
    await web.post(f"/api/opere/{o['id']}/inizia", json={"stile": "tovaglia"})
    await fino_a("capo", o["id"], "pronto")
    r = (await web.post(f"/api/opere/{o['id']}/tieni", json={})).json()
    chk("3 € finti", r["pagato"] == 300 and credito.stato("capo")["saldo"] == 2275, r.get("pagato"))
    await web.post("/api/credito/prova", json={"accesa": False})
    web.cookies.clear()


async def in_chat():
    print("--- la chat")
    vendi(False)
    conv = storage.crea_conversazione("vera", None)["id"]
    modelli = []
    async def modello(messages, *a, **k):
        modelli.append(messages)
        return {"choices": [{"message": {"content": "Certo, dimmi."}}]}
    ai_router._chiama_con_riserve = modello
    RISPOSTE[:] = [BOZZA]
    esito = await ai_router.chat_completion([], "Fammi il sito della trattoria", username="vera", conv_id_corrente=conv)
    m = opere.RE_BLOCCO.search(esito["reply"])
    chk("«fammi il sito» → tre bozze, senza far girare il modello della chat", esito["reply"].startswith(opere.DICE["bozze"]) and m and not modelli, esito["reply"])
    id = json.loads(m.group(1))["id"]
    storia = [{"role": "user", "content": "Fammi il sito della trattoria"}, {"role": "assistant", "content": esito["reply"]}]
    RISPOSTE[:] = [INTERO]
    esito = await ai_router.chat_completion(storia, "mi piace la seconda", username="vera", conv_id_corrente=conv)
    chk("«mi piace la seconda» → comincia con quella", "finisco questa" in esito["reply"] and opere.leggi("vera", id)["stile"] == "lavagna", esito["reply"])
    await fino_a("vera", id, "pronto")
    await opere.tieni("vera", id)
    RISPOSTE[:] = [{**INTERO, "grande": True, "fatto": "Titolo più grande."}]
    storia += [{"role": "user", "content": "mi piace la seconda"}, {"role": "assistant", "content": esito["reply"]}]
    esito = await ai_router.chat_completion(storia, "ok ma il titolo più grande", username="vera", conv_id_corrente=conv)
    chk("«il titolo più grande» → la modifica, con la scheda sotto", esito["reply"].startswith("Titolo più grande.") and opere.RE_BLOCCO.search(esito["reply"]) and opere.leggi("vera", id)["p"]["grande"], esito["reply"])
    chk("finora il modello della chat non e' servito", not modelli)
    esito = await ai_router.chat_completion(storia, "che tempo fa domani?", username="vera", conv_id_corrente=conv)
    ultimi = json.dumps(modelli[0], ensure_ascii=False) if modelli else ""
    chk("un'altra domanda va alla chat di sempre, senza il codice della scheda", modelli and "```opera" not in ultimi and "usa fai_un_sito" not in esito["reply"] and "fai_un_sito" in ultimi, ultimi[-600:])
    nomi = {t["function"]["name"] for t in ([opere.STRUMENTO])}
    chk("lo strumento si chiama come lo conosce la chat", nomi == {"fai_un_sito"})
    RISPOSTE[:] = [{**BOZZA, "lingua": "en", "titolo": "Bakery site", "nome": "The bakery", "parole": {"nome": "Name", "prenota": "Book", "privacy": "senza graffe"}}]
    detto, o, ricevuta = await opere.strumento("vera", conv, {"azione": "nuovo", "tipo": "sito", "richiesta": "a website for my bakery"})
    chk("dallo strumento, in un'altra lingua", o and "quale" in detto.lower() and o["c"]["parole"].get("nome") == "Name" and "privacy" not in o["c"]["parole"] and "Name" in "".join(siti.pezzi(o["c"], "tovaglia", True)), detto)
    detto, o, _ = await opere.strumento("vera", conv, {"azione": "leggi", "id": id})
    chk("le prenotazioni di un sito spento", "non riceve prenotazioni" in detto and o is None, detto)
    crediti.TIPO.set("chat")


async def tutto():
    cattivi()
    await frasi()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="http://jack.localhost") as web:
        id_gratis = await gratis()
        await errori()
        id_paolo = await a_pagamento()
        await le_app()
        await vivi(id_gratis, id_paolo, web)
        await le_rotte(web, id_paolo)
        await in_chat()
        print("--- l'account che se ne va")
        siti_vivi.elimina_tutti("gina"); opere.elimina_tutte("gina")
        chk("via i siti e le prenotazioni, e solo i suoi", siti_vivi.elenco("gina") == [] and opere.tutte("gina") == {} and (await web.get("/s/trattoria-verdolini")).status_code == 404 and (await web.get("/s/trattoria-verdolini-2")).status_code == 200)

asyncio.run(tutto())
print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
