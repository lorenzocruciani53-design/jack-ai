"""Per provare le chiamate che un'AI scrive nella risposta (chiamate_scritte.py, comando_esatto.py): gli strumenti veri di Jack, la risposta intera o a pezzetti, e un PC finto coi file in memoria."""
from richiesta_intera import P, R, Sito, _senza_rete, collegamento_pc, gia_concluso  # noqa: E402  (vuota le chiavi: va per primo)

import asyncio
import contextvars
import json
import random
import sys

from app import chiamate_scritte as C, lavoro_pc, search, testo_interno as I  # noqa: E402

search.web_search = lambda query, *a, **k: "- Risultato finto (https://www.giornaleverdolini.test/x)"   # le prove non escono in rete
if hasattr(R, "web_search"):
    R.web_search = search.web_search
TUTTI = {}   # tutti gli strumenti di Jack, coi dati veri: dovunque stiano nel programma


def _giro(x, giu=0):
    if giu > 7:
        return
    if isinstance(x, dict):
        if isinstance(x.get("function"), dict) and x["function"].get("name") and "parameters" in x["function"]:
            TUTTI.setdefault(x["function"]["name"], x)
        for v in x.values():
            _giro(v, giu + 1)
    elif isinstance(x, (list, tuple)):
        for v in x:
            _giro(v, giu + 1)


for _nome, _modulo in list(sys.modules.items()):
    if _nome.startswith("app."):
        for _k, _v in list(vars(_modulo).items()):
            if isinstance(_v, (list, tuple, dict)) and not _k.startswith("__"):
                _giro(_v)
T = [TUTTI[n] for n in ("pc_browser_apri", "pc_browser_clicca", "pc_browser_leggi", "pc_browser_scrivi", "pc_apri", "pc_passi", "ricerca_web", "meteo", "pc_comando", "pc_file_cambia", "scrivi_file")]
TT = list(TUTTI.values())
FILM = [{"role": "user", "content": "guidami a vedere che film danno stasera su ucicinemas.it"}]


def u(testo):
    return [{"role": "user", "content": testo}]


def intera(testo, messaggi=FILM, tools=T, tagliata=False):
    m = {"role": "assistant", "content": testo}
    I.sistema(m, messaggi, tools, tagliata)
    return m


def a_pezzi(testo, messaggi=FILM, tools=T, seme=0):
    """(che cosa si e' visto in chat mentre arrivava, il messaggio finito)."""
    r, f, visto, i = random.Random(seme), I.Filtro(messaggi, tools), [], 0
    while i < len(testo) and not f.finita:
        n = r.choice((1, 2, 3, 4, 5, 7, 11))
        visto.append(f.metti(testo[i:i + n]))
        i += n
    visto.append(f.fine())
    m = {"role": "assistant", "content": "".join(visto) or None}
    I.aggiungi(m, f)
    return "".join(visto), m


def partite(m):
    return [(c["function"]["name"], json.loads(c["function"]["arguments"])) for c in m.get("tool_calls") or ()]


def in_richiesta(chiesto, che, tools=T):
    def giro():
        C.ricorda(chiesto, [])
        C.STATO.set({"tools": tools, "nomi_attivi": {t["function"]["name"] for t in tools}})
        return che()
    return contextvars.copy_context().run(giro)


DISCO, CHIESTI, _DEL_SITO = {}, [], collegamento_pc.chiedi


async def _consenso(utente, chat, avvisa, dettagli, sempre_in=""):
    CHIESTI.append(dettagli)
    return True


async def _pc(utente, pc, azione, a=None, attesa=0, **k):
    a, p = dict(a or {}), str((a or {}).get("percorso") or "")
    if azione == "scrivi":
        nuovo, DISCO[p] = p not in DISCO, a["contenuto"]
        return {"ok": True, "percorso": p, "righe": a["contenuto"].count("\n") + 1, "nuovo": nuovo}
    if azione == "elimina":
        return {"ok": True, "percorso": p} if DISCO.pop(p, None) is not None else {"ok": False, "errore": f"{p} non esiste."}
    if azione == "leggi":
        return {"ok": True, "testo": DISCO[p], "percorso": p} if p in DISCO else {"ok": False, "errore": f"{p} non esiste."}
    if azione == "elenca":
        return {"ok": True, "testo": "\n".join(DISCO) or "(vuota)"}
    return await _DEL_SITO(utente, pc, azione, a, attesa, **k)
collegamento_pc.chiedi, collegamento_pc.chiedi_consenso = _pc, _consenso


def chiedi(domanda, *mosse, sempre="Ecco.", sito=None, disco=None, storia=(), modo="accetta"):
    """Una richiesta intera in Jack Code: (la risposta, quante volte ha chiamato l'AI, quello che l'AI ha visto). Le mosse: testo scritto dall'AI, o [(strumento, dati)] chiamati davvero; finite quelle, dice «sempre»."""
    coda, volte = list(mosse), []
    CHIESTI.clear(), DISCO.clear(), collegamento_pc._SEMPRE.clear(), gia_concluso._FATTI.clear()
    DISCO.update(disco or {})
    P[0] = sito or Sito()

    async def modello(messages, model, tools=None, **k):
        volte.append([dict(m) for m in messages])
        x = coda.pop(0) if coda else sempre
        m = {"role": "assistant", "content": x if isinstance(x, str) else ""}
        if not isinstance(x, str):
            m["tool_calls"] = [{"id": f"t{len(volte)}{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(d)}} for i, (n, d) in enumerate(x)]
        else:   # come fa provider_ai quando la risposta arriva
            I.sistema(m, lavoro_pc._con_le_finestre(messages, ["Deposito pneumatici - Gomme Verdolini"]), tools)
        return {"choices": [{"message": m}]}
    R._chiama_con_riserve = modello

    async def tutto():
        R._EVENTI.set(lambda tipo, dato="": None)
        return await R.chat_completion(list(storia), domanda, username="prova_scritto", conv_id_corrente="c1", progetto_codice="pr", modo_code=modo,
                                       luogo_pc={"pc": "p", "pc_nome": "PC1", "cartella": "C:\\x", "tipo": "sessione"})
    a_posto = _senza_rete()   # anche la ricerca che l'app fa da sola prima della risposta (30/12/2026: a «fai tu», dopo tre idraulici, partiva davvero)
    try:
        return asyncio.run(tutto()), len(volte), volte
    finally:
        a_posto()
