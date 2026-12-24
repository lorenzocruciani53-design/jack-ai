"""Un progetto nato da una frase (24/12/2026): «voglio rifare il bagno entro marzo, ho 8.000 euro» diventa nome, tappe, primo passo e i
documenti che servono. Il progetto si crea subito col nome preso dalla frase, e Jack lo prepara mentre la pagina e' gia' aperta: se le AI
non rispondono il progetto c'e' lo stesso. Le cifre e le date sono solo quelle dette dalla persona (progetti_controllo.pulisci_scheda)."""
from __future__ import annotations

import asyncio
import re
from datetime import datetime

from . import piani, preferenze, progetti_controllo as controllo, progetti_vivi as vivi, scelta_ai, storage

LUNGA = 1_500
AL_GIORNO = 20  # progetti preparati dall'AI in un giorno; oltre nascono lo stesso, senza tappe

NASCE = """Una persona ti racconta un progetto che vuole cominciare. Preparaglielo: semplice, concreto, su misura per quello che ha detto. Le cifre e le date sono solo quelle dette da lei: non inventarne e non stimarne.
Rispondi SOLO con questo JSON:
{"nome": "il nome del progetto, da una a cinque parole, senza virgolette",
 "cosa": "cosa vuole fare, col limite o la data che ha detto: una o due frasi brevi, dando del tu",
 "tappe": [{"nome": "una, due o tre parole", "fatta": false}],   (da 3 a 6, in ordine, le vere fasi di QUESTO progetto; "fatta": true solo se ha detto di averla già fatta)
 "prossimo": "la prima cosa da fare adesso, una sola, con un verbo all'infinito, massimo dodici parole",
 "servono": ["un documento o una foto che, messo nel progetto, aiuterebbe a controllare che tutto vada bene: due o cinque parole"]}   (da 1 a 4, solo cose che una persona ha davvero in un progetto così: un preventivo, un contratto, un regolamento, le misure)
Scrivi i giorni con la data, mai «ieri» o «domani».
""" + controllo._REGOLE


def nome_da(frase: str) -> str:
    """Un nome provvisorio, preso dalle sue parole."""
    f = re.split(r"[.,;:!?\n]", " ".join(frase.split()).strip())[0].strip()
    f = re.sub(r"(?i)^(?:ciao|allora|jack)\b[\s,]*", "", f)
    f = re.sub(r"(?i)^(?:(?:io )?(?:voglio|vorrei|devo|dobbiamo|vogliamo|vorremmo|ho intenzione di|sto per|mi piacerebbe|i (?:want|need|would like) to|we (?:want|need) to)\s+)", "", f)
    parole = f.split()
    corto = " ".join(parole[:6])[:48].strip() or " ".join(frase.split())[:40] or "Progetto"
    return corto[:1].upper() + corto[1:]


def pulisci(d: dict | None, frase: str) -> dict | None:
    fonte = controllo.Fonte("M", "Memoria", frase, "memoria")
    scheda, _ = controllo.pulisci_scheda(d, [fonte])
    if not scheda:
        return None
    nome = controllo._righello(d.get("nome"), 48).strip("«»\"' .")
    if len(nome) < 3 or {n for n in controllo.numeri(nome)} - controllo.numeri(frase):
        nome = ""
    servono = []
    for s in d.get("servono") if isinstance(d.get("servono"), list) else []:
        s = controllo._righello(s, 60).rstrip(".") if isinstance(s, str) else ""
        if len(s) >= 4 and not {n for n in controllo.numeri(s)} - controllo.numeri(frase) and s.lower() not in {x.lower() for x in servono}:
            servono.append(s[:1].upper() + s[1:])
    return {"nome": nome, "scheda": scheda, "servono": servono[:4]}


def _posto(user: str) -> bool:
    oggi, si = piani._oggi(), [False]

    def dentro(dati: dict) -> None:
        giorno, quanti = dati.get("_nascite") or [oggi, 0]
        quanti = quanti if giorno == oggi else 0
        if quanti < AL_GIORNO:
            si[0] = True
            dati["_nascite"] = [oggi, quanti + 1]
    preferenze.aggiorna_interni(user, dentro)
    return si[0]


def crea(user: str, frase: str, nome: str = "", istruzioni: str = "", lingua: str = "it") -> dict:
    """Il progetto, subito. Il resto lo prepara Jack in sottofondo. Va chiamata da una rotta async (avvia un lavoro)."""
    frase = frase.strip()[:LUNGA]
    p = storage.crea_progetto(user, (nome.strip() or nome_da(frase))[:60], istruzioni, "chat")
    vivi.cambia(p["id"], lambda d: d.update(_frase=frase))
    return p


def avvia(user: str, p: dict, da_chiamare: bool, lingua: str) -> None:
    controllo.avvia(user, p, lingua, lavoro=lambda: _prepara(user, p, da_chiamare, lingua))


async def _prepara(user: str, p: dict, da_chiamare: bool, lingua: str) -> str:
    frase = (await asyncio.to_thread(vivi.leggi, p["id"])).get("_frase") or ""
    if not frase or not await asyncio.to_thread(_posto, user):
        return ""
    oggi = datetime.now(piani._fuso()).date()
    d, _ = await controllo._chiedi(NASCE, f"Oggi è il {oggi:%d/%m/%Y}. {controllo.in_lingua(lingua)}\n\n<<<\n{frase}\n>>>", scelta_ai.PROGETTO, lingua=lingua)
    pronto = pulisci(d, frase)
    ora = await asyncio.to_thread(storage.ottieni_progetto, user, p["id"])
    if not pronto or not ora:  # nessuna AI, o eliminato intanto
        return "ai" if ora else ""

    def dentro(dati: dict) -> None:
        if not dati.get("_scheda"):  # l'ha gia' scritta lei: la sua resta
            dati["_scheda"] = pronto["scheda"]
        dati["_servono"] = pronto["servono"]
    await asyncio.to_thread(vivi.cambia, p["id"], dentro)
    if da_chiamare and pronto["nome"] and ora["name"] == p["name"]:
        await asyncio.to_thread(storage.aggiorna_progetto, user, p["id"], {"name": pronto["nome"]})
    return ""
