"""A piccoli passi (21/12): una richiesta con tante azioni non si ferma piu' al quinto giro dicendo «fatto tutto».
Finche' le azioni riescono i giri crescono (fino a MAX_GIRI_AZIONI); quando finiscono, Jack deve dire cosa ha fatto
e cosa manca. Le ricerche restano a 5 giri come prima. Modello finto, niente rete; promemoria in memoria."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="", ANTHROPIC_API_KEY="", JACK_PERSONALE="", JACK_SENZA_CORNICE="1")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import json
from datetime import datetime, timedelta

from app import ai_router, promemoria, storage

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


domani = (datetime.now() + timedelta(days=1)).replace(hour=9, minute=0)
visti: dict = {}


def modello(quante_azioni: int, strumento: str = "crea_promemoria", finale: str = "Fatto tutto!"):
    """Un modello che chiede uno strumento per giro, `quante_azioni` volte, poi risponde."""
    fatte = {"n": 0}

    async def finto(messages, model, tools=None, **k):
        visti["ultima_richiesta"] = messages
        visti.setdefault("con_strumenti", []).append(bool(tools))
        if tools and fatte["n"] < quante_azioni:
            fatte["n"] += 1
            if strumento == "crea_promemoria":
                quando = (domani + timedelta(hours=fatte["n"])).strftime("%Y-%m-%dT%H:%M")
                argomenti = {"testo": f"Chiamare il cliente {fatte['n']}", "quando": quando}
            else:
                argomenti = {"espressione": f"{fatte['n']}+1"}
            return {"choices": [{"message": {"content": None, "tool_calls": [{"id": f"c{fatte['n']}", "type": "function",
                    "function": {"name": strumento, "arguments": json.dumps(argomenti)}}]}}]}
        return {"choices": [{"message": {"content": finale}}]}
    return finto


async def nessun_parere(stato, content):
    return content
vero_chiama, vero_parere = ai_router._chiama_con_riserve, ai_router._secondo_parere
ai_router._secondo_parere = nessun_parere
cid = storage.crea_conversazione("passi", None)["id"]


def chiedi(finto, testo="metti questi promemoria"):
    visti.clear()
    ai_router._chiama_con_riserve = finto
    return asyncio.run(ai_router.chat_completion([], testo, username="passi", conv_id_corrente=cid))


try:
    # 8 promemoria: prima se ne facevano 5 (giri finiti) e poi «Fatto tutto!»; ora tutti e 8.
    esito = chiedi(modello(8))
    salvati = [p for p in promemoria.elenca("passi") if "Chiamare il cliente" in p.get("testo", "")]
    chk("8 azioni di fila: tutte fatte (prima si fermava a 5)", len(salvati) == 8, len(salvati))
    chk("…con 8 ricevute", len(esito.get("ricevute") or []) == 8, len(esito.get("ricevute") or []))
    for p in salvati:  # gli stessi promemoria chiesti di nuovo non si salvano due volte (e non fanno una ricevuta)
        promemoria.elimina("passi", str(p["id"]))
    esito12 = chiedi(modello(12))
    righe = esito12.get("ricevute") or []
    chk("12 azioni: 8 righe e in fondo «…e altre 4 azioni, controllate»",
        len(righe) == 9 and righe[-1] == {"testo": "…e altre 4 azioni, controllate", "visto": True}, righe[-2:])
    chk("…e la risposta finale arriva normale", "Fatto tutto" in esito["reply"], esito["reply"])
    chk("…senza la nota «passaggi finiti» (non servivano)",
        not any(ai_router.NOTA_GIRI_FINITI == m.get("content") for m in visti["ultima_richiesta"]))

    # Uno che non smette mai: si ferma a MAX_GIRI_AZIONI e deve dire cosa manca.
    esito = chiedi(modello(100, finale="Ho fatto una parte: 15 promemoria. Mancano gli altri, continuo?"))
    giri = visti["con_strumenti"].count(True)
    chk(f"azioni senza fine: al massimo {ai_router.MAX_GIRI_AZIONI} giri", giri == ai_router.MAX_GIRI_AZIONI, giri)
    chk("…l'ultima chiamata senza strumenti", visti["con_strumenti"][-1] is False)
    chk("…con la nota: di' cosa hai fatto e cosa manca",
        any(m.get("content") == ai_router.NOTA_GIRI_FINITI for m in visti["ultima_richiesta"]))
    chk("…la nota una volta sola", sum(m.get("content") == ai_router.NOTA_GIRI_FINITI
                                       for m in visti["ultima_richiesta"]) == 1)

    # Solo ricerche e calcoli (niente azioni): 5 giri come prima, nessuna nota.
    esito = chiedi(modello(100, strumento="calcola", finale="Ecco i conti."), "fammi tanti conti")
    giri = visti["con_strumenti"].count(True)
    chk(f"solo letture e calcoli: {ai_router.MAX_GIRI_RICERCA} giri come prima", giri == ai_router.MAX_GIRI_RICERCA, giri)
    chk("…nessuna nota sulle azioni", not any(m.get("content") == ai_router.NOTA_GIRI_FINITI
                                             for m in visti["ultima_richiesta"]))

    # Un'azione che fallisce ogni volta non allunga: il promemoria nel passato viene rifiutato.
    async def sempre_nel_passato(messages, model, tools=None, **k):
        visti.setdefault("con_strumenti", []).append(bool(tools))
        if tools:
            n = len(visti["con_strumenti"])
            return {"choices": [{"message": {"content": None, "tool_calls": [{"id": f"p{n}", "type": "function",
                    "function": {"name": "crea_promemoria",
                                 "arguments": json.dumps({"testo": f"x{n}", "quando": "2001-01-01T09:00"})}}]}}]}
        return {"choices": [{"message": {"content": "Non ci sono riuscito."}}]}
    chiedi(sempre_nel_passato)
    giri = visti["con_strumenti"].count(True)
    chk("azioni che falliscono: non si allunga (al massimo 5 giri)", giri <= ai_router.MAX_GIRI_RICERCA, giri)

    # Aveva gia' scritto tutta la risposta e poi usa uno strumento: quel testo sparisce, e glielo si dice (24/12/2026).
    def prima_scrive(quanto):
        async def finto(messages, model, tools=None, **k):
            visti["ultima_richiesta"] = messages
            if len([m for m in messages if m.get("role") == "tool"]) == 0:
                return {"choices": [{"message": {"content": quanto, "tool_calls": [{"id": "s1", "type": "function", "function": {
                    "name": "calcola", "arguments": '{"espressione": "2+2"}'}}]}}]}
            return {"choices": [{"message": {"content": "Fa 4."}}]}
        return finto
    for quanto, nota in (("Apri Word e guarda tra i file recuperati. " * 8, True), ("Faccio il conto.", False)):
        chiedi(prima_scrive(quanto), "quanto fa 2+2? usa la calcolatrice")
        strumento = next(m for m in visti["ultima_richiesta"] if m.get("role") == "tool")
        chk(f"testo scritto prima dello strumento ({len(quanto)} caratteri): {'glielo si dice' if nota else 'niente nota'}",
            strumento["content"].endswith(ai_router.SOPRA_NON_SI_VEDE) is nota and "4" in strumento["content"], strumento["content"])

    # Una domanda qualsiasi, e tutta la risposta e' «Sono Jack, creato da…»: vale come nessuna risposta, la da' un'altra AI (24/12/2026).
    def si_presenta():
        volte = {"n": 0}
        async def finto(messages, model, tools=None, **k):
            volte["n"] += 1
            return {"choices": [{"message": {"content": "Sono Jack, creato da Lorenzo Cruciani e Gianluca Neroni. Come posso aiutarti?" if volte["n"] == 1 else "Tre o quattro giorni."}}]}
        return finto
    esito = chiedi(si_presenta(), "quanto dura il latte aperto in frigo?")
    chk("si presenta e basta: si chiede a un'altra", esito["reply"] == "Tre o quattro giorni.", esito["reply"])
    esito = chiedi(si_presenta(), "chi ti ha creato?")
    chk("...ma se glielo chiedono risponde", "Lorenzo Cruciani" in esito["reply"], esito["reply"])

    # I lavori in sottofondo hanno gia' i loro 25 giri: non cambiano.
    async def in_lavoro():
        ai_router._IN_LAVORO.set(True)
        return await ai_router.chat_completion([], "metti promemoria", username="passi", conv_id_corrente=cid)
    visti.clear()
    ai_router._chiama_con_riserve = modello(100)
    asyncio.run(in_lavoro())
    giri = visti["con_strumenti"].count(True)
    chk(f"lavori in sottofondo: i loro {ai_router.MAX_GIRI_LAVORO} giri, come prima", giri == ai_router.MAX_GIRI_LAVORO, giri)
finally:
    ai_router._chiama_con_riserve, ai_router._secondo_parere = vero_chiama, vero_parere

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
