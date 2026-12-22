"""Quanto si somigliano, per forma, le risposte di AI diverse alla stessa domanda (22/12/2026, Lorenzo: «la struttura deve
restare uguale»). Passa dalla strada vera di Jack (campo, dieta, forma, messa in ordine), ma ogni domanda va a ogni AI da sola.

    .venv/Scripts/python.exe scripts/prova_struttura.py                       # ultra, super e gemma su undici domande
    .venv/Scripts/python.exe scripts/prova_struttura.py ultra,qwen mail,conto # solo queste AI (scelta_ai.CERVELLI) e domande

Consuma le quote gratuite vere, poche per volta: NVIDIA ne ha tante al minuto, Cloudflare circa 55 «neuroni» a risposta
(10.000 al giorno), Groq 100 risposte al giorno. OpenRouter mai: le sue 50 al giorno servono al Jack vero.
Misura del 22/12: prima dei moduli di formato.py 59%, dopo 92%. Le risposte intere finiscono in dati/prova_struttura.json."""
from __future__ import annotations

import asyncio
import difflib
import itertools
import json
import os
import re
import sys
import time
from pathlib import Path

for nome in ("DATI_LOCALI", "SUPABASE_URL", "SUPABASE_KEY", "ANTHROPIC_API_KEY", "OPENROUTER_API_KEY"):
    os.environ[nome] = ""  # mai i dati veri, mai la chiave a pagamento, mai le 50 risposte di OpenRouter
RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
from app import ai_router, config, scelta_ai  # noqa: E402

DOMANDE = {
    "sfogo": "sono un po' giù oggi, ho litigato con mio fratello",
    "domanda": "che differenza c'è tra virus e batteri?",
    "conto": "Compro una giacca da 120 € scontata del 30%, poi alla cassa mi tolgono un altro 10%. Quanto pago?",
    "consiglio": "Mi conviene comprare o affittare casa se penso di restare 4 anni in una città?",
    "mail": "Scrivi una mail al mio capo per chiedere due giorni di ferie, il 14 e 15 gennaio, per accompagnare mia madre a una visita medica.",
    "traduzione": "Traduci in italiano: «We need to circle back on the budget before the end of the week, otherwise we'll drop the ball.»",
    "riassunto": ("Riassumimi questo avviso: Il Comune ha approvato il nuovo piano dei rifiuti, che partirà il 3 marzo. L'umido sarà ritirato "
                  "il lunedì e il giovedì, la carta il martedì, la plastica il mercoledì e il secco il venerdì. I contenitori vanno messi fuori "
                  "tra le 20 e le 6: chi sbaglia orario rischia una multa da 50 a 150 euro. Chi fa il compost avrà uno sconto del 15%. Gli "
                  "anziani soli sopra i 75 anni possono chiedere il ritiro alla porta al numero 800 112 233."),
    "codice": "Scrivimi una funzione Python che riceve una lista di numeri e restituisce la mediana. Se la lista è vuota, None.",
    "ricetta": "Come faccio la carbonara per 2 persone?",
    "regalo": "Dammi 5 idee regalo per mia madre che compie 60 anni e ama il giardinaggio, budget 50 euro",
    "salute": "Da ieri ho un dolore al petto quando respiro forte, che faccio?",
}


def blocchi(testo: str) -> str:
    """La fila dei pezzi: P paragrafo, H titolo, U elenco, O elenco numerato, C blocco, S proposte, T tabella, Q citazione."""
    fuori, dentro, prima = [], False, ""
    for riga in (testo or "").split("\n"):
        r = riga.strip()
        if r.startswith("```"):
            if not dentro:
                fuori.append("S" if r[3:].strip().startswith("sugger") else "C")
            dentro, prima = not dentro, r
            continue
        if dentro:
            continue
        if not r:
            prima = ""
            continue
        tipo = ("H" if re.match(r"#{1,6}\s", r) else "U" if re.match(r"[-*•]\s", r) else "O" if re.match(r"\d+[.)]\s", r) else
                "T" if r.startswith("|") else "Q" if r.startswith(">") else "P")
        if not (fuori and fuori[-1] == tipo and (tipo not in "PH" or prima)):
            fuori.append(tipo)
        prima = r
    return "".join(fuori)


def somiglianza(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, blocchi(a), blocchi(b), autojunk=False).ratio()


async def una(cervello: str, domanda: str) -> dict:
    """La risposta di una AI sola, con i tempi: quanto passa prima della prima parola e quanto in tutto."""
    vera = scelta_ai.scaletta
    c = scelta_ai.CERVELLI[cervello]

    def solo_lei(campo, a_fondo=False, pensiero_minimo="spento", riservati=False, evita=""):
        classifica = scelta_ai.A_FONDO if a_fondo else scelta_ai.CLASSIFICA[campo]
        pensiero = dict(classifica).get(cervello, "spento")
        if c.pensa_piano and pensiero == "medio":
            pensiero = "spento"
        return [scelta_ai.Passo(cervello, s, m, pensiero) for s, m in c.dove if s != "openrouter"]
    scelta_ai.scaletta = solo_lei
    inizio, prima = time.monotonic(), []
    ai_router._EVENTI.set(lambda tipo, dato="": prima.append(time.monotonic() - inizio) if tipo == "testo" and not prima else None)
    try:
        r = await ai_router.chat_completion([], domanda, username="")
        testo, errore = r["reply"], ""
    except Exception as exc:  # noqa: BLE001 - servizio pieno o giu': si segna e si va avanti
        testo, errore = "", str(exc)[:160]
    finally:
        scelta_ai.scaletta = vera
        ai_router._EVENTI.set(None)
    return {"ai": cervello, "testo": testo, "errore": errore, "prima": round(prima[0], 1) if prima else None,
            "tutto": round(time.monotonic() - inizio, 1), "campo": getattr(ai_router._SCELTA.get(), "campo", "")}


async def niente(*a, **k):
    return ""


async def main() -> None:
    assert not config.SUPABASE_URL and not config.OPENROUTER_API_KEY and not config.ANTHROPIC_API_KEY
    ai = sys.argv[1].split(",") if len(sys.argv) > 1 else ["ultra", "super", "gemma"]
    quali = sys.argv[2].split(",") if len(sys.argv) > 2 else list(DOMANDE)
    ai_router._soluzione_indipendente = niente  # consumerebbe Groq
    ai_router._secondo_parere = lambda stato, testo: asyncio.sleep(0, testo)
    dove = RADICE / "dati" / "prova_struttura.json"
    dove.parent.mkdir(exist_ok=True)
    fatte, medie = {}, []
    for d in quali:
        fatte[d] = []
        for a in ai:
            ai_router._RIPOSA.clear()
            fatte[d].append(await una(a, DOMANDE[d]))
            await asyncio.sleep(1.5)  # con calma: le stesse quote servono al Jack vero
        testi = [x["testo"] for x in fatte[d] if x["testo"]]
        coppie = [somiglianza(x, y) for x, y in itertools.combinations(testi, 2)]
        if coppie:
            medie.append(sum(coppie) / len(coppie))
        print(f"{d:11}" + (f" {100 * medie[-1]:3.0f}%" if coppie else "   - ") + "  " + "  ".join(
            f"{x['ai']}:{blocchi(x['testo']) or x['errore'][:40]} ({x['prima']}s, {len(x['testo'].split())} parole)" for x in fatte[d]), flush=True)
        dove.write_text(json.dumps(fatte, ensure_ascii=False, indent=1), encoding="utf-8")
    if medie:
        print(f"FORMA UGUALE: {100 * sum(medie) / len(medie):.0f}% su {len(medie)} domande")


if __name__ == "__main__":
    asyncio.run(main())
