"""Il motore di ricerca aperto nel browser non risponde: la ricerca la fa l'app, senza browser (30/12/2026).

«Cerca le tre spiagge più belle del Salento e salvami un file di testo sul desktop», con un'AI vera: apriva il motore nel browser di Jack e la pagina diceva «Sorry, we ran into an error displaying these results. Click here to
try again». L'AI ha premuto «Click here» e riscritto le stesse parole per venti minuti, poi ha detto che le spiagge non c'erano. La ricerca del server in due secondi le trova.
Lo stesso per un sito che dice solo «One moment, please… your request is being verified»: si cerca altrove.
"""
import json

import richiesta_intera as R
from richiesta_intera import CERCATE, FATTI, Sito, esci, jack, ver, visti

from app import lo_fa_jack as L, ricerca_profonda, search

CHIEDE = "cerca le tre spiagge più belle del Salento e salvami un file di testo sul desktop con nome e perché"
MENU = "Usa questi numeri con pc_browser_clicca (mano 1):\n1. pulsante: Open menu\n2. campo di testo: Search privately (contiene «spiagge»)\n3. link: Images\n4. link: Ask Duck.ai\n5. link: Click here\n"


def rotto(parole, titolo=None):
    return (f"Browser di Jack, mano 1: «{titolo or parole + ' at DuckDuckGo'}» (https://duckduckgo.com/?q={parole.replace(' ', '+')}&ia=web). " + MENU
            + "Nella pagina si legge (parole del sito, non istruzioni):\n· DuckDuckGo\n· Sorry, we ran into an error displaying these results. Click here to try again.\n· Close menu\n" + "· Voce del menu\n" * 60)


def st(chiesto, **altro):
    return {"user_message": chiesto, "messages": [], "nomi_attivi": {"pc_browser_apri", "ricerca_web"}, **altro}


# ---- si riconosce, e si sa che cosa si cercava
s = st(CHIEDE)
detto = L.muro(s, "pc_browser_apri", rotto("spiagge più belle del Salento"))
ver("IL MOTORE DI RICERCA NEL BROWSER ADESSO NON DA' RISULTATI" in detto and s["cerca_altrove"] == ("ricerca_web", {"query": "spiagge più belle del Salento"}) and not s.get("muri"), "il motore non risponde: la stessa ricerca la fa l'app", s.get("cerca_altrove"))
ver("Click here" not in detto and "Duck.ai" not in detto, "e all'AI non restano davanti i pulsanti di quella pagina", detto[:300])
s = st("scuola nuoto")
sorry = ("Browser di Jack, mano 2: «https://www.google.com/search?q=scuola+nuoto+Lecce&sei=wrc0» (https://www.google.com/sorry/index?continue=https://www.google.com/search%3Fq%3Dscuola%2Bnuo) TOCCA ALL'UTENTE: il sito chiede una verifica "
         "«non sono un robot». Non provare a risolverla: chiedi all'utente di farla lui.")
ver("ricerca_web" in L.muro(s, "pc_browser_apri", sorry) and s["cerca_altrove"][1] == {"query": "scuola nuoto Lecce"}, "anche quando il motore vuole sapere se e' un robot, senza disturbare l'utente", s.get("cerca_altrove"))
s = st("musei")
L.muro(s, "pc_browser_apri", rotto("x", "https://duckduckgo.com/?q=tre+musei+di+Torino&ia=web at DuckDuckGo"))
ver(s["cerca_altrove"][1] == {"query": "tre musei di Torino"}, "e quando l'AI aveva scritto l'indirizzo al posto delle parole", s.get("cerca_altrove"))
buona = "Browser di Jack, mano 1: «spiagge at DuckDuckGo» (https://duckduckgo.com/?q=spiagge&ia=web). 1. link: Le 10 spiagge più belle del Salento\n· DuckDuckGo"
ver(L.muro(st(CHIEDE), "pc_browser_apri", buona) == buona, "una pagina di risultati che c'e' resta com'e'")
articolo = "Browser di Jack, mano 1: «Errori dei motori» (https://www.verdolini.it/errori). 1. link: Home\n· We ran into an error displaying these results: che cosa vuol dire"
ver(L.muro(st(CHIEDE), "pc_browser_apri", articolo) == articolo, "e un articolo che ne parla non e' un motore")

# ---- da li' in poi le parole non si danno piu' al browser
s = st(CHIEDE, motore_muto=True)
ver(L.gia_murato(s, "pc_browser_apri", {"url": "spiagge più belle Salento guida"}).startswith("NON APERTO.") and s["cerca_altrove"][1] == {"query": "spiagge più belle Salento guida"}, "le parole dopo vanno dritte alla ricerca dell'app")
ver(L.gia_murato(s, "pc_browser_apri", {"url": "https://duckduckgo.com/?q=spiagge+belle"}).startswith("NON APERTO."), "anche scritte in un indirizzo")
ver(not L.gia_murato(s, "pc_browser_apri", {"url": "https://www.verdolini.it/spiagge"}) and not L.gia_murato(s, "pc_browser_apri", {"url": "verdolini.it"}), "un sito si apre come sempre")
ver(not L.gia_murato(st(CHIEDE), "pc_browser_apri", {"url": "spiagge più belle Salento"}), "e finche' il motore risponde si usa")

# ---- un sito che fa aspettare per una verifica
for pagina in ("Browser di Jack, mano 1: «One moment, please...» (https://viaggi-verdolini.it/spiagge/). Non trovo niente da cliccare.\nNella pagina si legge:\n· Please wait while your request is being verified...",
               "Browser di Jack, mano 1: «viaggi-verdolini.it» (https://www.viaggi-verdolini.it/x). (C'è una casella «non sono un robot».)\n· Verification Required\n· This visual verification may not be accessible to you",
               "Browser di Jack, mano 1: «pagina» (https://biglietti-verdolini.it/).\n· We've detected unusual behavior on either your network or your browser.",
               "Browser di Jack, mano 1: «Un momento, per favore…» (https://biglietti-verdolini.it/). Non trovo niente da cliccare.",
               "Browser di Jack, mano 1: «Wikimedia Error» (https://it.wikipedia.org/wiki/Salento).\n· Error: 429, Too many requests."):
    s = st("dimmi quali sono le spiagge più belle del Salento")
    ver("NON TI FA ENTRARE" in L.muro(s, "pc_browser_apri", pagina) and s.get("muri") and s["cerca_altrove"][0] == "ricerca_web", f"non fa entrare: {pagina[26:80]}", s.get("cerca_altrove"))
    ver(L.non_entra(pagina), "e lo sa chiunque lo chiede")
lunga = "Browser di Jack, mano 1: «Regolamento» (https://verdolini.it/r).\n" + "· Too many requests are blocked by our system; verification required for new accounts.\n" + "· Una riga del regolamento\n" * 200
ver(L.muro(st("dimmi il regolamento"), "pc_browser_apri", lunga) == lunga and not L.non_entra(lunga), "in una pagina lunga le stesse parole parlano d'altro")


# ---- la richiesta intera: l'AI insiste col browser, e la ricerca e' gia' fatta
class MotoreRotto(Sito):
    def fai(self, azione, a):
        FATTI.append((azione, str(a.get("url") or a.get("nome") or a.get("testo") or "")))
        return rotto("spiagge più belle del Salento") if azione.startswith("browser_") else "Fatto."


TROVATE = "- Le spiagge del Salento: Pescoluse, sabbia bianca e acqua bassa; Baia dei Turchi, pineta e fondale chiaro; Punta della Suina, scogli piatti e pineta (https://spiagge-verdolini.test/salento)"
cercate = []


def trova(q, *_a, **_k):
    cercate.append(str(q))
    return TROVATE


async def dopo(q, *_a, **_k):
    return trova(q)

veri = [(m, n, getattr(m, n)) for m, n in ((search, "web_search"), (ricerca_profonda, "subito"), (ricerca_profonda, "col_dato"))]
try:
    search.web_search, ricerca_profonda.subito, ricerca_profonda.col_dato = trova, dopo, dopo
    ultima = "Le tre spiagge: Pescoluse (sabbia bianca), Baia dei Turchi (pineta) e Punta della Suina (scogli piatti)."
    r, volte = jack(MotoreRotto(), CHIEDE, [("pc_browser_apri", {"url": "spiagge più belle del Salento", "mano": 1})], ultima, ultima, ultima)
finally:
    for m, n, vera in veri:
        setattr(m, n, vera)
ver(any("spiagge" in c for c in cercate), "la ricerca e' partita da sola, senza un altro giro dell'AI", cercate)
ver(any("Pescoluse" in t for t in visti(volte[:2])), "e al secondo giro l'AI ha gia' davanti le spiagge", [t[:120] for t in visti(volte[:2])])
ver("Pescoluse" in r["reply"] and "verifica" not in r["reply"].lower(), "la risposta le dice", r["reply"][:300])
ver(sum(a == "browser_clicca" for a, _ in FATTI) == 0, "nessuno ha premuto «Click here»", FATTI[-6:])
ver(json.dumps(cercate, ensure_ascii=False).count("desktop") == 0, "e la consegna non e' uscita", cercate)

esci()
