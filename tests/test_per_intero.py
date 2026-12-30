"""Un risultato vecchio si accorcia per l'AI, ma per i controlli quello che Jack ha letto resta letto (app/per_intero.py, 30/12/2026).
Dopo otto ricerche la pagina coi prezzi e gli orari diventava di settecento lettere, e gli orari giusti risultavano «mai letti». AI e ricerche finte, nomi inventati. Uso: python tests/test_per_intero.py"""
import copy
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import richiesta_intera as c  # noqa: E402

from app import cerco_ancora, giorno_giusto, mai_letti, orari_letti, per_intero, prezzi_letti, recapiti_inventati  # noqa: E402
from app import richieste_leggere as L  # noqa: E402

ver = c.ver
SCONTATO = "Benvenuti sul sito. " * 60   # quello che sta in cima a ogni pagina: qui si taglia
MUSEO = f"- Museo Verdolini di Bari: {SCONTATO}(https://museoverdolini.test)\nAperto dal martedì alla domenica 9:40-19:20. Biglietto intero 13,50 €. Tel. 080 555 0123. La mostra dei vasi chiude il 14 febbraio 2027."
ALTRO = f"- Un altro museo: {SCONTATO}(https://altro.test)\nNiente orari né prezzi in questa pagina."
CHIESTO = "che musei ci sono a Bari? dimmi orari, prezzi e telefono"


def dopo(quante, lungo=ALTRO):
    """Una richiesta con la pagina del museo e altre «quante» ricerche dopo, come la vede l'AI."""
    ms = [{"role": "user", "content": CHIESTO}, {"role": "assistant", "content": "", "tool_calls": [{"id": f"t{i}", "function": {"name": "ricerca_web", "arguments": "{}"}} for i in range(quante + 1)]}]
    ms += [{"role": "tool", "tool_call_id": f"t{i}", "content": lungo if i else MUSEO} for i in range(quante + 1)]
    L._alleggerisci(ms)
    return {"messages": ms, "chiesto": CHIESTO, "user_message": CHIESTO, "letto_web": True, "sul_pc": False}


# ---- 1. l'AI riceve il testo corto, e dietro c'e' quello intero
s = dopo(9)
corto, resto = s["messages"][2]["content"], [m["content"] for m in s["messages"][3:]]
ver(len(corto) < 800 and corto.endswith("rileggilo]") and "19:20" not in corto, "nove risultati lunghi dopo, il primo si accorcia per l'AI", corto[-90:])
ver(per_intero.di(corto) == MUSEO and per_intero.di(ALTRO) is ALTRO and per_intero.di(None) is None and per_intero.di([1]) == [1], "e com'era prima si sa ancora")
ver([len(x) < 800 for x in resto] == [True] + [False] * 8, "gli ultimi otto lunghi restano interi", [len(x) for x in resto])
ver(json.loads(json.dumps({"a": corto}))["a"] == corto and per_intero.di(copy.deepcopy({"a": corto})["a"]) == MUSEO and per_intero.di({**{"a": corto}}["a"]) == MUSEO, "parte come un testo qualunque, e una copia se lo porta dietro")
for _ in range(3):
    L._alleggerisci(s["messages"])
ver(per_intero.di(s["messages"][2]["content"]) == MUSEO and s["messages"][2]["content"].count("accorciato") == 1, "accorciare di nuovo non perde niente")

# ---- 2. i risultati corti non portano via la pagina
s = dopo(20, "- Un museo: chiuso per lavori. (https://corto.test)")
ver(s["messages"][2]["content"] == MUSEO, "venti ricerche da una riga: la pagina letta prima resta davanti", len(s["messages"][2]["content"]))

# ---- 3. orari, prezzi, telefoni e date letti all'inizio sono letti anche dopo
s = dopo(12)
GIUSTA = "**Museo Verdolini**: aperto dal martedì alla domenica 9:40–19:20, biglietto intero 13,50 €, tel. 080 555 0123. La mostra dei vasi chiude il 14 febbraio 2027."
ver(not orari_letti.inventati(s, GIUSTA) and orari_letti.togli(s, GIUSTA) == GIUSTA, "gli orari", orari_letti.inventati(s, GIUSTA))
ver(orari_letti.inventati(s, "**Museo Verdolini**: aperto dal martedì alla domenica 8:50–19:20."), "e uno mai letto si vede ancora")
ver(not prezzi_letti.inventati(s, GIUSTA), "i prezzi", prezzi_letti.inventati(s, GIUSTA))
ver(prezzi_letti.inventati(s, "**Museo Verdolini**: biglietto intero 17,30 €."), "e uno mai letto si vede ancora")
ver("0805550123" in recapiti_inventati._sa(s)[1] and not recapiti_inventati._non_si_sa(s), "il telefono", recapiti_inventati._non_si_sa(s))
ver(not cerco_ancora._inventati({**s, "mai_cercato": 1}, GIUSTA) and cerco_ancora._inventati({**s, "mai_cercato": 1}, GIUSTA.replace("0123", "0199")), "e quello sbagliato si vede ancora",
    (cerco_ancora._inventati({**s, "mai_cercato": 1}, GIUSTA), cerco_ancora._inventati({**s, "mai_cercato": 1}, GIUSTA.replace("0123", "0199"))))
ver(not orari_letti.date_inventate(s, GIUSTA) and giorno_giusto._anni_letti(s).get((2, 14)) == {2027}, "le date, col loro anno", giorno_giusto._anni_letti(s))
ver({"13", "50"} <= mai_letti._saputi(s, CHIESTO) or any("13" in x and "50" in x for x in mai_letti._saputi(s, CHIESTO)), "le cifre", sorted(mai_letti._saputi(s, CHIESTO))[:20])

# ---- 4. la chat intera: dodici ricerche, e la risposta coi dati della prima arriva com'e'
NOMI = ["Museo Verdolini Bari orari", *(f"museo numero {i} Bari orari" for i in range(1, 12))]
r, volte = c.in_chat([], CHIESTO, *[[("ricerca_web", {"query": q}) for q in NOMI[i:i + 4]] for i in (0, 4, 8)], GIUSTA, trovato=lambda q: MUSEO if "Verdolini" in q else ALTRO, poi=GIUSTA)
ver("9:40–19:20" in r["reply"] and "13,50" in r["reply"] and "080 555 0123" in r["reply"], "la risposta giusta arriva intera dopo dodici ricerche", r["reply"])
note = [m["content"] for v in volte for m in v if m.get("role") == "user" and "Controllo automatico" in str(m.get("content")) and ("orari" in m["content"] or "prezz" in m["content"]) and "9:40" in m["content"]]
ver(not note, "e non viene rimandata indietro perché «mai letta»", [n[:300] for n in note[:2]])
c.esci()
