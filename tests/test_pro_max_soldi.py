"""Vantaggi veri di Pro e Max e correzioni dei soldi (21/12/2026).

- Pro e Max ragionano a fondo piu' spesso (ragionamento.SOGLIA_PIANO), Plus e Gratis come prima.
- Pro e Max fanno piu' lavori in sottofondo insieme (lavori.MAX_ATTIVI_PIANO).
- Lo sforamento della settimana passa alla settimana nuova invece di sparire il lunedi'.
- I membri di un Team in prova contano come non paganti (freno sul tetto di spesa).
- Il rimborso di un Team cerca la fattura come i piani personali.
- I numeri scritti nelle pagine sono quelli veri del codice.
"""
import inspect
import os
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")

from app import crediti, lavori, ragionamento, squadra, team_pagamenti  # noqa: E402

FALLITI = []


def ver(cond, nome, dettaglio=""):
    print(("OK   " if cond else "FAIL ") + nome + (f" ({dettaglio})" if not cond and dettaglio else ""))
    if not cond:
        FALLITI.append(nome)


def con_utente(chi, funzione):
    gettone = crediti._UTENTE.set(chi)
    try:
        return funzione()
    finally:
        crediti._UTENTE.reset(gettone)


# Una domanda «di confine»: un punto solo (due parole lievi, «conviene» e «perche'»), sotto la soglia di Plus e di Pro.
CONFINE = "mi conviene prendere la macchina nuova o tenere quella vecchia, e perché?"
FACILE = "che ore sono a Tokyo adesso"
plus = {"username": "u", "piano": "plus", "claude": True}
pro = {"username": "u", "piano": "pro", "claude": True}
mx = {"username": "u", "piano": "max", "claude": True}

v_fuori = ragionamento.valuta(CONFINE)
ver(not v_fuori.profonda, "fuori da una risposta: soglia di sempre", v_fuori)
ver(not con_utente(plus, lambda: ragionamento.valuta(CONFINE)).profonda, "Plus: la domanda di confine resta veloce")
ver(con_utente(mx, lambda: ragionamento.valuta(CONFINE)).profonda, "Max: la domanda di confine si ragiona a fondo")
ver(not con_utente(mx, lambda: ragionamento.valuta("ciao")).profonda, "Max: un saluto resta un saluto")
ver(not con_utente(mx, lambda: ragionamento.valuta(FACILE)).profonda, "Max: una domanda facile resta veloce")
ver(not con_utente({**mx, "claude": False}, lambda: ragionamento.valuta(CONFINE)).profonda,
    "Max senza crediti per il modello forte: soglia di sempre")
ver(not con_utente({**mx, "non_pagante": True}, lambda: ragionamento.valuta(CONFINE)).profonda,
    "piano regalato o in prova: soglia di sempre")
ver(ragionamento.SOGLIA_PIANO["max"] < ragionamento.SOGLIA_PIANO["pro"] < ragionamento.SOGLIA_PROFONDA,
    "Max ragiona a fondo piu' di Pro, Pro piu' di Plus")
# Una domanda da un punto e mezzo («confronta» e «conviene»): Pro si', Plus no.
MEZZO = "confronta l'affitto con il mutuo: cosa mi conviene?"
p_plus = con_utente(plus, lambda: ragionamento.valuta(MEZZO))
p_pro = con_utente(pro, lambda: ragionamento.valuta(MEZZO))
ver(p_pro.profonda and not p_plus.profonda, "Pro: un indizio e mezzo basta, a Plus no", (p_plus, p_pro))

# ---- lavori in sottofondo insieme
ver(con_utente(plus, lambda: lavori.max_attivi("u")) == lavori.MAX_ATTIVI_PER_UTENTE == 3, "Plus: 3 lavori insieme")
ver(con_utente(pro, lambda: lavori.max_attivi("u")) == 5, "Pro: 5 lavori insieme")
ver(con_utente(mx, lambda: lavori.max_attivi("u")) == 8, "Max: 8 lavori insieme")
ver(con_utente(mx, lambda: lavori.max_attivi("altro")) == 3, "chi non e' quello della risposta: il numero di Plus")
ver(lavori.max_attivi("u") == 3, "fuori da una risposta (promemoria): il numero di Plus, senza letture")

# ---- sforamento della settimana
vecchia = {"piano": "plus", "settimana": "2000-W01", "settimana_usati": crediti.CREDITI["plus"]["settimana"] + 240,
           "batteria_usata": 0, "batteria_ora": crediti._ora(), "giorno": crediti._oggi()}
s = crediti._stato({crediti._CHIAVE: vecchia}, "plus")
ver(s["settimana_usati"] == 240 and s["settimana"] == crediti._settimana(), "lo sforamento passa alla settimana nuova",
    s["settimana_usati"])
normale = {**vecchia, "settimana_usati": 700}
ver(crediti._stato({crediti._CHIAVE: normale}, "plus")["settimana_usati"] == 0, "senza sforamento si riparte da zero")
ver(crediti._stato({}, "plus")["settimana_usati"] == 0, "account nuovo: da zero")

# ---- Team in prova: membri non paganti
src_chi = inspect.getsource(crediti._chi)
ver("team_pagamenti.in_prova(tid)" in src_chi and 'chi["non_pagante"] = True' in src_chi,
    "Team in prova: i membri contano come non paganti")
orig_leggi = team_pagamenti.team.leggi
try:
    team_pagamenti.team.leggi = lambda tid: {"id": tid, "abbonamento": {"stato": "trialing"}, "membri": {}}
    ver(team_pagamenti.in_prova("t1"), "abbonamento in prova su Stripe: in prova")
    team_pagamenti.team.leggi = lambda tid: None
    ver(not team_pagamenti.in_prova("t1"), "Team che non c'e': non in prova")
finally:
    team_pagamenti.team.leggi = orig_leggi

# ---- rimborso del Team: la fattura si cerca come per i piani personali
src = inspect.getsource(team_pagamenti)
ver("pg._fattura_del_pagamento(carica)" in src and 'pg._id(carica.get("invoice"))' not in src,
    "rimborso del Team: fattura cercata tra i pagamenti delle fatture")

# ---- le pagine dicono i numeri veri
impostazioni = (RADICE / "static" / "impostazioni.js").read_text(encoding="utf-8")
sito = (RADICE / "static" / "sito-piani.html").read_text(encoding="utf-8")
for piano in ("pro", "max"):
    n_lav, n_mani = lavori.MAX_ATTIVI_PIANO[piano], squadra.MANI[piano]
    ver(f"Fino a {n_lav} lavori in sottofondo insieme" in impostazioni and f"squadra di Jack con {n_mani} mani" in impostazioni,
        f"Impostazioni › Piano: i numeri di {piano} sono quelli veri")
    ver(f"Fino a {n_lav} lavori in sottofondo insieme e la squadra di Jack con {n_mani} mani" in sito,
        f"pagina dei piani: i numeri di {piano} sono quelli veri")
ver(f"{squadra.MANI['plus']} mani che lavorano insieme" in impostazioni and f"{squadra.MANI['plus']} mani che lavorano insieme" in sito,
    "Plus: le mani della squadra sono quelle vere")

print()
if FALLITI:
    print(f"FALLITI: {len(FALLITI)}")
    sys.exit(1)
print("TUTTO OK")
