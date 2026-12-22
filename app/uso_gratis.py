"""Il contatore del piano Gratis (Impostazioni › Gestione): quanto manca al limite delle AI gratuite.

Le risposte del Gratis vengono da quote in comune per tutto Jack (OpenRouter, Groq, Cloudflare: vedi quote_ai.py).
Con pochi utenti bastano; oltre un certo numero di persone attive al giorno finiscono e il Gratis rallenta. Qui:

- quanti con Gratis hanno scritto oggi (dal database: crediti.py segna il giorno a ogni messaggio);
- quante richieste hanno fatto oggi i servizi gratuiti (in memoria, da quando il server e' ripartito) e chi e' a
  riposo, per esempio OpenRouter con la quota del giorno finita;
- una stima di quante richieste al giorno reggono le quote gratuite, e quindi a che punto si e'.

Quando ci si avvicina al limite (persone attive oltre la soglia, o la quota del giorno di OpenRouter finita) parte
un'email all'assistenza, al massimo una al giorno: e' il momento di decidere il budget per il Gratis.

Impostazioni sul server (facoltative):
- OPENROUTER_GRATIS_AL_GIORNO: 50, oppure 1000 dopo aver comprato una volta almeno 10 $ di credito su OpenRouter;
- GRATIS_SOGLIA_ATTIVI: oltre quante persone attive al giorno avvisare (predefinito 80)."""
from __future__ import annotations

import os
import sys
from datetime import datetime

from . import config, email_sender, piani, preferenze, quote_ai, scelta_ai

# Quante richieste al giorno reggono le riserve, oltre a OpenRouter (stime del 21/12/2026: Groq circa 100 al giorno
# per modello, due modelli; Cloudflare 10.000 «neuroni», circa 100 risposte). Per sapere a che punto si e', non limiti.
RISERVE_AL_GIORNO = {"mistral": 2000, "nvidia_nim": 1000, "groq": 200, "cloudflare": 100}  # Mistral: stima prudente (1 al secondo)
# NVIDIA: 40 richieste al minuto, nessun tetto del giorno dichiarato; 1.000 e' una stima prudente, per non promettere troppo.
# Richieste per ogni messaggio, in media: una domanda semplice ne usa una, con gli strumenti (ricerca, file) 2 o 3.
RICHIESTE_PER_MESSAGGIO = 2
# Nomi generici: nell'app niente nomi di altre AI (Lorenzo, 21/12). Il nome del servizio resta solo dove serve per
# agire (la nota sui 10 $ e «Stato del server», con le chiavi da mettere su Render).
NOMI = {"openrouter": "Cervello principale", "mistral": "Riserva grande", "nvidia_nim": "Riserva gemella",
        "groq": "Riserva veloce", "cloudflare": "Riserva di scorta"}
_STATO = "_uso_gratis"  # riga interna: {"_avvisato": "2026-12-21"}


def _numero(nome: str, predefinito: int) -> int:
    try:
        return max(0, int(os.environ.get(nome, "") or predefinito))
    except ValueError:
        return predefinito


def capacita() -> dict:
    """Richieste al giorno dei servizi gratuiti accesi (stima)."""
    voci = {}
    if config.OPENROUTER_API_KEY:
        voci["openrouter"] = _numero("OPENROUTER_GRATIS_AL_GIORNO", 50)
    if config.MISTRAL_API_KEY:
        voci["mistral"] = RISERVE_AL_GIORNO["mistral"]
    if config.NVIDIA_NIM_API_KEY and scelta_ai.permessa("nvidia_nim"):
        voci["nvidia_nim"] = RISERVE_AL_GIORNO["nvidia_nim"]
    if config.GROQ_API_KEY:
        voci["groq"] = RISERVE_AL_GIORNO["groq"]
    if config.CLOUDFLARE_ACCOUNT_ID and config.CLOUDFLARE_API_TOKEN:
        voci["cloudflare"] = RISERVE_AL_GIORNO["cloudflare"]
    # Chi ha risposto «serve un piano a pagamento» non regge nessuno: il conto deve dire la verita'.
    return {s: n for s, n in voci.items() if quote_ai.a_riposo(s) != quote_ai.SERVE_PAGARE}


def _oggi() -> str:
    return datetime.now(piani._fuso()).strftime("%Y-%m-%d")


def stato() -> dict:
    """Per la Gestione. «livello»: ok, attenzione (vicino al limite) o pieno (quote del giorno finite)."""
    try:
        attivi = preferenze.gratis_attivi(_oggi())
    except Exception as exc:  # noqa: BLE001 - database irraggiungibile: il resto si mostra lo stesso
        print(f"[uso-gratis] conto degli attivi non riuscito: {exc!r}", file=sys.stderr)
        attivi = None
    soglia = _numero("GRATIS_SOGLIA_ATTIVI", 80)
    quote = capacita()
    totale = sum(quote.values())
    usate = {s: quote_ai.usati_oggi(s) for s in quote}
    finiti = [s for s in quote if quote_ai.a_riposo(s) == "quota del giorno finita"]
    # Quante persone reggono le quote, se ognuno scrive una decina di messaggi.
    persone = totale // (10 * RICHIESTE_PER_MESSAGGIO) if totale else 0
    if "openrouter" in finiti or (totale and sum(usate.values()) >= totale):
        livello = "pieno"
    elif attivi is not None and (attivi >= soglia or (persone and attivi >= persone * 0.8)):
        livello = "attenzione"
    else:
        livello = "ok"
    return {
        "attivi_oggi": attivi, "soglia": soglia, "livello": livello,
        "richieste_al_giorno": totale, "persone_che_reggono": persone,
        "servizi": [{"servizio": s, "nome": NOMI.get(s, s), "usate": usate[s], "al_giorno": quote[s], "finito": s in finiti} for s in quote],
        "openrouter_al_giorno": quote.get("openrouter"),
        # Solo in Gestione (chi gestisce Jack): qui il nome del servizio serve, come in «Stato del server».
        "nota": ("OpenRouter dà 50 risposte gratuite al giorno: comprando una volta 10 $ di credito diventano 1.000 "
                 "(poi su Render metti OPENROUTER_GRATIS_AL_GIORNO=1000).") if quote.get("openrouter") == 50 else "",
        "riposano": quote_ai.riepilogo()["riposano"],
    }


async def controlla() -> bool:
    """Dal giro di ogni ora del server: vicini al limite? Un'email all'assistenza, al massimo una al giorno.
    True se l'ha mandata."""
    import asyncio

    s = await asyncio.to_thread(stato)
    if s["livello"] == "ok" or not (config.SUPPORTO_EMAIL and email_sender.servizio_configurato()):
        return False
    oggi = _oggi()
    try:
        if (await asyncio.to_thread(preferenze.interni, _STATO)).get("_avvisato") == oggi:
            return False
        attivi = "non disponibile" if s["attivi_oggi"] is None else str(s["attivi_oggi"])
        righe = [f"Persone con Gratis che hanno scritto oggi: {attivi} (soglia {s['soglia']}).",
                 f"Le quote gratuite reggono circa {s['richieste_al_giorno']} richieste al giorno, "
                 f"cioè circa {s['persone_che_reggono']} persone attive."]
        righe += [f"{v['nome']}: {v['usate']} richieste oggi su circa {v['al_giorno']}"
                  + (" — quota del giorno finita" if v["finito"] else "") for v in s["servizi"]]
        if s.get("openrouter_al_giorno") == 50:
            righe.append("OpenRouter è ancora a 50 risposte al giorno: comprando una volta 10 $ di credito si passa a "
                         "1.000 (poi su Render OPENROUTER_GRATIS_AL_GIORNO=1000).")
        await email_sender.invia_avviso(
            config.SUPPORTO_EMAIL, "Il Gratis si avvicina al limite", "Gratis vicino al limite",
            "Oggi gli utenti Gratis stanno usando quasi tutte le risposte gratuite di Jack. Quando finiscono, Jack "
            "passa alle riserve più lente e poi chiede di riprovare più tardi. È il momento di decidere: un budget "
            "per il Gratis (un modello economico a pagamento oltre le quote gratuite), oppure un tetto al giorno più basso.",
            righe=[email_sender.sicuro(r) for r in righe],
            nota="Lo vedi anche in Impostazioni › Gestione. Questa email arriva al massimo una volta al giorno.")
        await asyncio.to_thread(preferenze.aggiorna_interni, _STATO, lambda d: d.__setitem__("_avvisato", oggi))
        return True
    except Exception as exc:  # noqa: BLE001 - si riprova al prossimo giro
        print(f"[uso-gratis] avviso non partito: {exc!r}", file=sys.stderr, flush=True)
        return False
