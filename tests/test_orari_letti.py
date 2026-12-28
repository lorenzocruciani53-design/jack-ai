"""Gli orari che nessuna pagina diceva (28/12/2026): un'AI vera, su un sito di cinema, ne ha scritti quarantotto inventati accanto ai titoli veri. Senza AI e senza browser."""
from __future__ import annotations

import datetime
import os
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")
from app import al_posto_suo, lo_fa_jack, orari_letti as O  # noqa: E402

O._adesso = lambda: datetime.datetime(2026, 12, 28, 3, 33)   # che ore sono adesso Jack lo sa: alle 14:25 «14:10» e «14:20» non erano piu' inventati, e la prova cadeva

fatte = giuste = 0


def ver(ok, che, visto=""):
    global fatte, giuste
    fatte += 1
    giuste += bool(ok)
    if not ok:
        print("FAIL", che, "\n     visto:", str(visto)[:1200])


FILM = "guidami a vedere che film danno stasera su cinema-verdolini.it"
PAGINA = ("Browser di Jack, mano 1: «Verdolini» (https://www.cinema-verdolini.it/app). Usa questi numeri con pc_browser_clicca (mano 1):\n11. link: Dune - Parte III 2026 avventura, fantascienza 28 dic 2026\n"
          "12. link: Bentornati Al Sud 2026 commedia 28 dic 2026 31 dic 2026\n13. link: Salute! 2026 commedia 28 dic 2026")


def st(chiesto=FILM, letti=(PAGINA,), **altro):
    return {"chiesto": chiesto, "user_message": chiesto, "sul_pc": True, "nomi_attivi": {"pc_browser_apri"}, "modo": "auto", "browser_dove": {"1": "https://www.cinema-verdolini.it/app"}, "letti_pc": list(letti), **altro}


FALSI = ("Ecco gli orari completi delle proiezioni di stasera al cinema Verdolini, Via Verde 3, Milano.\n\n**Pomeriggio**\n\n- **Dune – Parte III** (avventura) – 28 dic 2026: 14:10, 16:30, 18:00\n"
         "- **Bentornati Al Sud** (commedia) – 28 dic 2026: 14:20, 16:20 e 18:10\n- **Salute!** (commedia): alle 21:05\n\nIl primo spettacolo comincia alle 14:10. Buona visione!")

# ---- quando sono inventati
ver(len(O.inventati(st(), FALSI)) == 7, "sette orari che nessuna pagina diceva", O.inventati(st(), FALSI))
VERI = PAGINA + "\nDune 14:10 16.30 18:00\nBentornati 14:20 ore 16,20 18:10\nSalute 9:05 PM"
ver(not O.inventati(st(letti=(VERI,)), FALSI), "scritti in un modo o nell'altro, se li ha letti vanno bene", O.inventati(st(letti=(VERI,)), FALSI))
ver(not O.inventati(st(detti_prima=[("assistant", "Dune 14:10, 16:30, 18:00; Bentornati 14:20, 16:20, 18:10; Salute 21:05")]), FALSI), "o se li aveva detti nel messaggio di prima")
ver(not O.inventati(st(), "Stasera al Verdolini danno Dune, Bentornati al Sud e Salute!. Gli orari sul sito non ci sono."), "una risposta senza orari non c'entra")
ver(not O.inventati(st(chiesto="trovami un treno da Bologna a Rimini per domani mattina", letti=("Bologna 08:10 Rimini durata 1h 50min",)), "Parte alle 08:10 e arriva alle 10:00."), "uno solo puo' essere un conto")
ver(O.inventati(st(chiesto="trovami un treno da Bologna a Rimini per domani mattina", letti=("Trenitalia: cerca il tuo treno",)), "Ci sono il 07:35 (arriva 08:41) e il 08:35 (arriva 09:41)."), "i treni inventati si vedono lo stesso")
ver(not O.inventati(st(chiesto="organizzami una giornata al museo e al cinema a Bologna", letti=("Musei di Bologna",)), "- 09:30 Museo\n- 12:45 pranzo\n- 15:10 cinema"), "un programma da inventare lo fa Jack")
ver(not O.inventati(st(chiesto="compila il modulo delle ore di lavoro"), "Ho scritto 08:30, 12:30, 13:30 e 17:30."), "un modulo non e' un orario che si legge in giro")
ver(not O.inventati({**st(), "browser_dove": {}}, FALSI) and not O.inventati({**st(), "letti_pc": []}, FALSI), "senza aver aperto un sito ci pensano gli altri controlli")
ver(not O.inventati(st(letti=("Orari: 9-13 / 15-19",), chiesto="che orari fa la biblioteca di Verdolini"), "- Mattina: 9:00–13:00\n- Pomeriggio: 15:00–19:00"), "«9-13 / 15-19» sono le 9:00 e le 13:00")
for storto in (None, "", 3, "14:10, 16:30, 18:00" * 4000):
    ver(isinstance(O.inventati(st(), storto), list) and (O.togli(st(), storto) == storto or isinstance(storto, str)), "un testo qualunque non lo rompe", str(storto)[:40])

# ---- torna indietro, con la strada per leggerli
s = st()
nota = O.manca(s, FALSI)
ver("«14:10»" in nota and "non si scrive mai" in nota and "mymovies.it/cinema/milano" in nota and s["dritto_pronto"].startswith("https://www.mymovies.it/cinema/milano"), "un film: i cinema di quella citta' sono in una pagina sola", nota)
fai = al_posto_suo.chiamata({**s, "fatti_pc": []}, nota, FALSI)
ver(fai and fai[0] == "pc_browser_apri" and "milano" in str(fai[1]), "e la apre l'app, senza aspettare che l'AI lo faccia", fai)
ver(O.manca(s, FALSI) and not O.manca(s, FALSI), "si rimanda due volte, poi basta", s)
s = st(diretti=["mymovies.it"])
ver("mymovies" not in O.manca(s, FALSI) and "cerca la stessa cosa in un altro sito" in O.manca(st(diretti=["mymovies.it"], elenco_davanti=("browser", "", "1")), FALSI), "se quella pagina l'ha gia' letta, un'altra strada", O.manca(st(diretti=["mymovies.it"]), FALSI))
ver("mymovies" not in O.manca(st(), FALSI.replace("Milano", "Milano o Bologna")), "due citta': non si tira a indovinare")
ver("mymovies.it/cinema/bologna" in O.manca(st(chiesto=FILM + " a Bologna"), FALSI), "la citta' che ha detto lui vince")
ver(not O.manca(st(schermo_fermato=True), FALSI) and not O.manca(st(letti=(VERI,)), FALSI), "fermato, o tutto vero: niente")

# ---- se insiste, spariscono
fuori = O.togli(st(), FALSI)
ver(not O._detti(fuori) and "**Dune – Parte III** (avventura) – 28 dic 2026\n" in fuori and "- **Salute!** (commedia)\n" in fuori and "Buona visione!" in fuori and "Il primo spettacolo" not in fuori, "restano i film, senza gli orari", fuori)
ver(fuori.endswith("Gli orari non li ho trovati scritti nelle pagine che ho letto, quindi non te li do a caso."), "e lo dice", fuori[-160:])
meta = O.togli(st(letti=(PAGINA + "\nDune 14:10",)), FALSI)
ver("28 dic 2026: 14:10\n" in meta and "16:30" not in meta and "Alcuni orari" in meta, "quelli letti restano", meta)
tab = "| Film | Sala | Orari |\n|---|---|---|\n| Dune | 1 | 14:10, 16:30 |\n| Salute! | 2 | 21:05 |"
ver(O.togli(st(), tab).startswith("| Film | Sala | Orari |\n|---|---|---|\n| Dune | 1 | — |\n| Salute! | 2 | — |"), "in una tabella resta la riga, con un trattino", O.togli(st(), tab))
ver(O.togli(st(letti=(VERI,)), FALSI) == FALSI, "una risposta vera non si tocca")
codice = "```\nora = '14:10'\n```\n- Dune: 14:10, 16:30, 18:00"
ver("ora = '14:10'" in O.togli(st(), codice), "dentro un blocco di codice non si tocca niente", O.togli(st(), codice))
from app import fine_lavoro  # noqa: E402
ver("16:30" not in fine_lavoro.la_verita(st(), FALSI), "e' l'ultima difesa prima dell'utente", fine_lavoro.la_verita(st(), FALSI)[:300])

# ---- la richiesta dopo, senza riaprire niente
import time  # noqa: E402
from app import dove_eravamo  # noqa: E402
TRENI = "guidami a trovare un treno da Milano a Roma per domani mattina"
PRIMA = "Ecco i treni:\n| 1 | 6:34 | 9:40 |\n| 2 | 7:09 | 10:49 |\n\nVuoi altro?"
NUOVI = "Dopo le 8 ci sono questi:\n\n| Partenza | Arrivo |\n|---|---|\n| 8:09 | 11:52 |\n| 8:29 | 11:40 |\n| 8:59 | 12:12 |"
dove_eravamo._ULTIME[("verdolini", "c9")] = {"quando": time.time(), "pc": "", "chiesto": TRENI, "passi": ["pc_browser_apri"], "pagina": ("Soluzioni", "https://www.lefrecce.it/#/search-results"), "aperto": "https://www.lefrecce.it/handoff?x=1", "scaricati": {}}
dopo = {"chiesto": "e quelli dopo le 8?", "user_message": "e quelli dopo le 8?", "sul_pc": True, "nomi_attivi": {"pc_browser_apri"}, "modo": "auto", "username": "verdolini", "conv_id": "c9", "detti_prima": [("user", TRENI), ("assistant", PRIMA)]}
nota = O.manca(dict(dopo), NUOVI)
ver("«8:09»" in nota and "https://www.lefrecce.it/handoff?x=1" in nota, "«dopo le 8»: i treni nuovi si rileggono, non si inventano", nota)
ver(not O.inventati(dict(dopo), PRIMA) and "8:09" not in O.togli(dict(dopo), NUOVI), "quelli gia' detti vanno bene, gli altri spariscono", O.togli(dict(dopo), NUOVI))
ver(not O.inventati({**dopo, "chiesto": "scrivimi una poesia sul mare e sulla luna", "user_message": "scrivimi una poesia sul mare e sulla luna"}, NUOVI), "un'altra richiesta non c'entra")

# ---- «Jumanji: Open World» non e' «open world», detto all'utente
ver(not lo_fa_jack.lasciate({"sul_pc": True}, "- **Jumanji: Open World** (avventura, commedia, fantasy)\n- **Select** (dramma)\n- **Visit** (horror)"), "i titoli in inglese non sono ordini", lo_fa_jack.lasciate({"sul_pc": True}, "- **Jumanji: Open World** (avventura)"))
for ordine in ("Open the website and click Films.", "Visit www.verdolini.it to see the times.", "Select «Bologna» from the list.", "Click Films in the top bar."):
    ver(lo_fa_jack.lasciate({"sul_pc": True}, ordine), f"un ordine vero si vede: {ordine}")

# ---- la citta' dei cinema non si prende dal titolo di un film: con «Napoli - New York» in programma apriva i cinema di Napoli
for risposta, citta in (("Stasera danno:\n\n- **Napoli - New York**: 21:00\n- **Il faro**: 20:30", ""), ("Stasera danno «Notte a Trieste» alle 21:10.", ""), ("Nei cinema di Trieste stasera danno:\n- **Il faro**: 21:00", "Trieste"),
                        ("- **Multisala Verdolini Trieste**: Il faro 21:00", "Trieste")):
    ver(O._citta({"chiesto": "che film danno stasera?", "user_message": "che film danno stasera?"}, risposta) == citta, f"la citta' dei cinema: {risposta[:50]!r}", O._citta({"chiesto": "che film danno stasera?", "user_message": "che film danno stasera?"}, risposta))

print(f"{giuste}/{fatte}")
sys.exit(giuste != fatte)
