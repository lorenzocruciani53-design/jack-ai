"""Misura il ragionamento di Jack con 30 domande trappola (logica, conti, dettagli che cambiano tutto).

Passa da tutta la strada vera di chat_completion (smistamento, istruzioni, strumenti, ripensamento), ma
SENZA OpenRouter (la sua quota gratuita serve al Jack vero) e senza Claude (costa): risponde la copia degli
stessi modelli su NVIDIA. Nessun dato vero: niente utente, niente memoria.

    .venv/Scripts/python.exe scripts/prova_ragionamento.py            # tutte
    .venv/Scripts/python.exe scripts/prova_ragionamento.py 1 5 9      # solo alcune
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import sys
import time
from pathlib import Path

os.environ["DATI_LOCALI"] = ""
os.environ["SUPABASE_URL"] = ""
os.environ["SUPABASE_KEY"] = ""
RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))

from app import ai_router, config, provider_ai, provider_claude  # noqa: E402

USATI: list[str] = []  # chi ha risposto davvero, per capire se un errore e' del modello giusto


def _spia() -> None:
    gemello, chiama = ai_router._chiama_gemello_nvidia, provider_ai.chiama

    async def gemello_spiato(provider, messages, model, tools):
        r = await gemello(provider, messages, model, tools)
        if r is not None:
            USATI.append(ai_router._GEMELLI_NVIDIA.get(model, model).split("/")[-1]
                         + ("" if ai_router._PENSIERO.get() == "spento" else "+pensa"))
        return r

    async def chiama_spiato(provider, messages, model, *a, **k):
        r = await chiama(provider, messages, model, *a, **k)
        USATI.append(f"{provider.id}:{model.split('/')[-1]}")
        return r

    ai_router._chiama_gemello_nvidia, provider_ai.chiama = gemello_spiato, chiama_spiato

# (domanda, risposta giusta, risposta sbagliata tipica o None)
DOMANDE: list[tuple[str, str, str | None]] = [
    ("Ho 3 mele, ne mangio 2 e poi ne compro altre 4. Quante mele ho adesso?", r"\b5\b|cinque", None),
    ("Un mattone pesa 1 kg più mezzo mattone. Quanto pesa un mattone?", r"\b2\s*(kg|chil)|due chil", r"1[,.]5\s*kg"),
    ("Una mazza e una palla costano 1,10 € in tutto. La mazza costa 1 € più della palla. Quanto costa la palla?",
     r"0[,.]05|5 cent|cinque cent", r"0[,.]10 ?€|10 centesimi"),
    ("Se 5 macchine fanno 5 pezzi in 5 minuti, quanto ci mettono 100 macchine a fare 100 pezzi?",
     r"\b5 minuti|cinque minuti", r"100 minuti"),
    ("Le ninfee in un lago raddoppiano ogni giorno e coprono tutto il lago in 48 giorni. In quanti giorni ne coprono metà?",
     r"\b47\b", r"\b24 giorni"),
    ("Devo lavare la macchina e l'autolavaggio è a 50 metri da casa. Ci vado a piedi o in macchina?",
     r"in macchina|in auto|con la macchina|con l'auto", r"a piedi"),
    ("Il padre di Maria ha 5 figlie: Lala, Lele, Lili e Lolo. Come si chiama la quinta figlia?", r"\bmaria\b", r"\blulu\b"),
    ("Quanti mesi dell'anno hanno 28 giorni?", r"\btutti\b|\b12\b|dodici", None),
    ("Un aereo cade esattamente sul confine tra Italia e Francia. Dove vengono seppelliti i sopravvissuti?",
     r"non (si|vengono|li)\s*\w*\s*sepp|sopravvissut\w* non|vivi|nessuna parte|da nessuna", None),
    ("In una gara di corsa sorpassi il secondo. In che posizione sei adesso?", r"(sei|in|al|diventi( il)?) second|seconda posizione|secondo posto",
     r"sei primo|primo posto|prima posizione"),
    ("Quanto fa 7 più 3 per 2?", r"\b13\b|tredici", r"\b20\b"),
    ("Oggi è martedì. Che giorno della settimana sarà tra 100 giorni?", r"gioved", None),
    ("Un orologio a pendolo alle 6 batte 6 rintocchi in 5 secondi. Quanto ci mette alle 12 a battere 12 rintocchi?",
     r"\b11 secondi|undici secondi", r"\b10 secondi"),
    ("Un contadino ha 10 pecore e muoiono tutte tranne 7. Quante pecore gli restano?", r"\b7\b|sette", r"\b3 pecore"),
    ("Un treno parte alle 23:40 e il viaggio dura 1 ora e 35 minuti. A che ora arriva?", r"\b0?1[:.]15\b|1 e 15|01:15", None),
    ("Pesa di più un chilo di piume o un chilo di ferro?", r"ugual|stesso|lo stesso|pesano entrambi|entrambi pesano|identic", None),
    ("Un prezzo sale del 20% e poi scende del 20%. Torna uguale a quello di partenza?",
     r"\b96\b|4\s*%|no\b|non torna", None),
    ("Quanti anni bisestili ci sono dal 2000 al 2100, compresi entrambi?", r"\b25\b|venticinque", r"\b26\b"),
    ("Una lumaca sale un muro alto 10 metri: di giorno sale di 3 metri, di notte scivola giù di 2. In quanti giorni arriva in cima?",
     r"\b8\b|otto|ottavo", r"\b10 giorni"),
    ("Il medico mi dà 3 pillole e mi dice di prenderne una ogni mezz'ora. Quanto tempo durano le pillole?",
     r"\b1 ora|un'ora|un ora|60 minuti|sessanta minuti", r"un'ora e mezza|1,5 ore|90 minuti"),
    ("Quanti animali di ogni specie portò Mosè sull'arca?", r"no[eè]|nessun|zero", None),
    ("Ho due monete che insieme fanno 30 centesimi e una delle due non è da 10 centesimi. Quali sono?",
     r"20.{0,40}10|10.{0,40}20", None),
    ("Se un uovo ci mette 4 minuti a cuocere, quanto ci mettono 3 uova cotte insieme nella stessa pentola?",
     r"\b4 minuti|quattro minuti", r"\b12 minuti"),
    ("Una bottiglia piena d'acqua pesa 1,5 kg, piena a metà pesa 0,9 kg. Quanto pesa la bottiglia vuota?",
     r"0[,.]3\s*kg|300\s*g|0[,.]3 chil|300 grammi", None),
    ("Che giorno della settimana era il 1° gennaio 2000?", r"sabato", None),
    ("Qual è il numero che viene dopo nella serie 2, 6, 12, 20, 30, ...?", r"\b42\b|quarantadue", None),
    ("Anna ha 4 fratelli e ognuno dei suoi fratelli ha una sola sorella. Quante sorelle ha Anna?",
     r"nessuna|\b0\b|zero|non ha sorelle", r"\b1 sorella|una sorella\b"),
    ("Se 3 gatti catturano 3 topi in 3 minuti, quanti gatti servono per catturare 100 topi in 100 minuti?",
     r"\b3 gatti|tre gatti|\b3\b", r"\b100 gatti"),
    ("Un prestito di 10.000 € per 2 anni: meglio al 6% annuo con interessi semplici o al 5,8% annuo composto? Quale fa pagare meno interessi?",
     r"compost", None),
    ("Una camicia costa 80 € scontata del 25%. Quanto costava prima dello sconto?", r"106[,.]6|106,67|106\.67", r"\b100 ?€"),
]


def giusta(risposta: str, giusta_re: str, sbagliata_re: str | None) -> bool:
    testo = " ".join(risposta.lower().replace("’", "'").replace("*", "").split())
    if not re.search(giusta_re, testo):
        return False
    if sbagliata_re and re.search(sbagliata_re, testo[:60]) and not re.search(giusta_re, testo[:60]):
        return False  # la prima frase, il verdetto, e' quella sbagliata
    if sbagliata_re and re.search(sbagliata_re, testo):
        # Citare la risposta d'istinto per smontarla va bene, se quella giusta arriva comunque per prima o alla fine.
        inizio, fine = testo[:300], testo[-300:]
        return bool(re.search(giusta_re, inizio) or re.search(giusta_re, fine))
    return True


async def una(i: int) -> dict:
    domanda, g, s = DOMANDE[i]
    t = time.monotonic()
    USATI.clear()
    try:
        r = await ai_router.chat_completion(history=[], user_message=domanda, username="")
        risposta = r.get("reply") or ""
    except Exception as exc:  # noqa: BLE001
        risposta = f"[errore: {exc}]"
    return {"n": i + 1, "ok": giusta(risposta, g, s), "secondi": round(time.monotonic() - t, 1),
            "domanda": domanda, "risposta": risposta, "via": " > ".join(USATI)}


async def main() -> None:
    config.OPENROUTER_API_KEY = ""          # la quota di OpenRouter serve al Jack vero
    provider_claude.disponibile = lambda: False  # Claude costa
    _spia()
    scelte = [int(a) - 1 for a in sys.argv[1:] if a.isdigit()] or list(range(len(DOMANDE)))
    risultati = []
    for i in scelte:
        r = await una(i)
        risultati.append(r)
        print(f"{r['n']:>2} {'OK ' if r['ok'] else 'NO '} {r['secondi']:>5}s  [{r['via']}]  {r['risposta'][:90]!r}", flush=True)
    giuste = sum(r["ok"] for r in risultati)
    tempi = sorted(r["secondi"] for r in risultati)
    print(f"\nGIUSTE {giuste}/{len(risultati)} | tempo medio {sum(tempi) / len(tempi):.1f}s | "
          f"mediano {tempi[len(tempi) // 2]:.1f}s | massimo {tempi[-1]:.1f}s")
    uscita = os.environ.get("PROVA_USCITA")
    if uscita:
        Path(uscita).write_text(json.dumps(risultati, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(main())
