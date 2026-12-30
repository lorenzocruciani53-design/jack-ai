"""La classe energetica scritta senza averla letta (28/12/2026): un'AI vera, da un elenco che non la diceva, ha scritto E, E, F. Senza AI e senza browser."""
from __future__ import annotations

import os
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")
from app import classi_lette as K, note_tradotte  # noqa: E402

fatte = giuste = 0


def ver(ok, che, visto=""):
    global fatte, giuste
    fatte += 1
    giuste += bool(ok)
    if not ok:
        print("FAIL", che, "\n     visto:", str(visto)[:900])


FRASE = "trovami tre frigoriferi sotto i 500 euro e fammi una tabella con prezzo e classe energetica"
ELENCO = "Verdolini Freddo 85\n148,99 €\n98 kWh/anno\nVerdolini Gelo 200\n199,00 €\n120 kWh/anno"
TABELLA = "Ecco i modelli:\n\n| Modello | Prezzo | Classe energetica |\n|---|---|---|\n| Verdolini Freddo 85 | 148,99 € | E |\n| Verdolini Gelo 200 | 199,00 € | **F** |\n\nIl primo è di classe E."


def st(*letti, **altro):
    return {"chiesto": FRASE, "user_message": FRASE, "sul_pc": True, "nomi_attivi": {"pc_browser_apri"}, "browser_dove": {"1": "https://www.verdolini.it/"}, "letti_pc": list(letti or (ELENCO,)), **altro}


s = st()
nota = K.manca(s, TABELLA)
ver("«E», «F»" in nota and "scheda di ogni modello" in nota, "torna indietro, con la strada per leggerla", nota)
ver(K.manca(s, TABELLA) == "", "una volta sola")
fuori = K.togli(s, TABELLA)
ver("| Verdolini Freddo 85 | 148,99 € | — |" in fuori and "| **—** |" in fuori and "classe E" not in fuori and fuori.endswith(K.NON_C_E), "se resta, al suo posto c'e' un trattino, e si dice", fuori)
ver(K.togli(st(), TABELLA + "\n\n```scelta\nQuale?\n- Il primo\n- Il secondo\n```").endswith("```") and K.NON_C_E in K.togli(st(), TABELLA + "\n\n```scelta\nQuale?\n- Il primo\n- Il secondo\n```"), "i pulsanti restano in fondo")
for letta in ("Verdolini Freddo 85\nClasse E\n148,99 €\nVerdolini Gelo\nClasse F", "Etichetta energetica: E\nEtichetta energetica: F", "Classe di efficienza energetica\nE\n…\nClasse di efficienza energetica\nF\n", "Energy class E … energy class F"):
    ver(K.manca(st(letta), TABELLA) == "" and K.togli(st(letta), TABELLA) == TABELLA, f"se c'e' scritta va bene: {letta[:40]!r}", K.manca(st(letta), TABELLA)[:200])
ver(K.togli({**st(ELENCO), "chiesto": "il mio frigo è di classe energetica E, e quello di mia zia di classe F"}, TABELLA) == TABELLA, "o se l'ha detta l'utente")
for senza in ("Nell'elenco la classe energetica non c'è.", "La carne di classe A costa di più.", "È un treno di classe economica, A posto?", "| Modello | Prezzo |\n|---|---|\n| E | 100 € |", "", None, 7):
    ver(K.manca(st(), senza) == "" and K.togli(st(), senza) == senza, f"qui non c'entra: {str(senza)[:40]!r}", K.togli(st(), senza))
ver(K.manca({**st(), "letti_pc": []}, TABELLA) == "" and K.manca({**st(), "browser_dove": {}}, TABELLA) == "", "senza aver letto pagine non si dice niente")
# «Vuoi che cerchi modelli con classe A o B?» usciva «con classe — o B?», con la nota sotto (30/12/2026, trovato rileggendo le risposte di un'AI vera): li' la lettera non dice che classe ha un modello
SU, COSI = "Prezzo e classe energetica dei tre.\n\n", ELENCO.replace("Classe", "")
for resta in ("Vuoi che approfondisca uno di questi tre, o che cerchi modelli con classe A o B?", "Vuoi che apro una di queste pagine, o che cerchi frigoriferi con classe A o B (anche se costano di più)?", "Vuoi che cerchi un modello di classe A?", "Posso mostrarti quelli con classe energetica A.", "Cerca almeno la classe C.",
              "La scala va dalla classe A alla G.", "Dalla classe A alla classe G.", "Prendine uno di classe C o superiore.", "Quelli di classe **A** o **B** costano di più.", "Se vuoi spendere poco di corrente scegli un modello di classe A.", "Do you want me to look for class A models?", "Con 500 euro trovi al massimo la classe E."):
    ver(K.togli(st(COSI), SU + resta) == SU + resta and K.manca(st(COSI), SU + resta) == "", f"non dice la classe di un modello: {resta[:60]!r}", K.togli(st(COSI), SU + resta))
for via in ("Il Verdolini Freddo 85 è di classe E.", "Il primo è di classe E, il secondo di classe F.", "Puoi vedere che il primo è di classe E.", "Vuoi vedere il Verdolini Freddo 85 di classe E?", "Verdolini Freddo 85 (classe E, 148,99 €)", "Ti ho trovato un frigo di classe E.", "Preferisci il Verdolini Freddo (classe E) o il Verdolini Gelo (classe D)?"):
    ver("—" in K.togli(st(COSI), SU + via) and K.manca(st(COSI), SU + via), f"questa invece sì: {via[:60]!r}", K.togli(st(COSI), SU + via))
cercata = {**st(COSI), "messages": [{"role": "tool", "content": "Verdolini Freddo 85: classe efficienza energetica: E, 98 kWh. Verdolini Gelo 200: classe energetica F"}]}
ver(K.togli(cercata, TABELLA) == TABELLA and K.manca(cercata, TABELLA) == "", "letta con una ricerca, e non nel browser: e' letta", K.togli(cercata, TABELLA))
for lingua in note_tradotte.LINGUE:
    ver(note_tradotte.tradotta(K.NON_C_E, lingua) not in ("", K.NON_C_E), f"in {lingua}")
da = time.perf_counter()
for storto in ("classe energetica " * 20_000, "| E " * 30_000, "energ classe " + " " * 60_000 + "E", "classe\n" * 40_000):
    K.manca(st(storto), storto), K.togli(st(storto), storto)
ver(time.perf_counter() - da < 4, "i testi enormi non lo fermano", time.perf_counter() - da)
print(f"{giuste}/{fatte}")
sys.exit(giuste != fatte)
