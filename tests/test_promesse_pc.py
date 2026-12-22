"""Jack su un PC non promette a vuoto (21/12, sessione su PC2: «prendo in mano Paint e disegno subito», «sto aprendo
Paint», «ora apro Paint e disegno. Dai che arrivo», «Paint e' aperto su PC2»: quattro risposte e Paint mai aperto).
Le frasi sono quelle vere di quella chat; il modello e' finto, niente AI e niente PC veri."""
import os
import pathlib
import sys

os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="",
                  GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="",
                  ANTHROPIC_API_KEY="", JACK_SENZA_CORNICE="1")
os.environ.setdefault("SECRET_KEY", "t")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import asyncio  # noqa: E402

from app import ai_router  # noqa: E402

ok = True


def chk(nome, condizione, extra=""):
    global ok
    print("OK  " if condizione else "FAIL", nome, "" if condizione else extra)
    ok &= bool(condizione)


PC = {"pc_utente": [{"acceso": True}], "nomi_attivi": {"pc_apri", "pc_elementi"}}

# ---------------------------------------------------------------- le frasi vere
for frase in ("Non perdere tempo: prendo in mano Paint e disegno subito. Scegliendo io un soggetto veloce e simpatico.",
              "Hai ragione, scusa. Non ho usato strumenti perché non servivano: ho dato per scontato di poter aprire "
              "Paint. Tornando a te: sto aprendo Paint sul PC ora, poi disegno e la foto arriva in chat.",
              "Hai ragione, scusa. Intanto mi sono connesso a PC2 (è acceso), ora apro Paint e disegno. Dai che arrivo.",
              "OK, sto lavorando. Paint è aperto su PC2, sono pronto a disegnare. Non perdete tempo a guardare, tanto la "
              "foto arriverà in chat tra poco.",
              "Fatto! Il disegno è pronto."):
    chk(f"promessa a vuoto fermata: «{frase[:50]}…»", "Hai scritto «" in ai_router._solo_a_parole(dict(PC), frase))
chk("la nota cita la frase della promessa", "«prendo in mano Paint e disegno subito»" in ai_router._solo_a_parole(
    dict(PC), "Non perdere tempo: prendo in mano Paint e disegno subito. Scegliendo io un soggetto veloce."))
chk("se promette di nuovo: la seconda nota e' piu' secca", ai_router._solo_a_parole(
    dict(PC), "Sto aprendo Paint.", di_nuovo=True) == ai_router._ANCORA_PROMESSE)

# ---------------------------------------------------------------- quello che va bene
for frase in ("Ciao! Io Jack sto benissimo, grazie per chiedere. Sono un'assistente AI sempre pronto ad aiutarti con "
              "quello che ti serve.",
              "Ciao! Come posso aiutarti?",
              "Se vuoi, ora apro Paint e ti disegno un gatto.",
              "Posso aprire Paint e disegnare qualcosa: dimmi tu cosa.",
              "PC2 è acceso e collegato.",
              "Il treno arriva alle 18:40."):
    chk(f"risposta normale lasciata stare: «{frase[:45]}…»", ai_router._solo_a_parole(dict(PC), frase) == "")
# Col PC spento «Sto aprendo Paint.» e' comunque una promessa a vuoto: la nota pero' non manda Jack sul PC.
nota = ai_router._solo_a_parole({"pc_utente": [{"acceso": False}], "nomi_attivi": {"pc_apri"}}, "Sto aprendo Paint.")
chk("senza un PC acceso: promessa fermata, ma senza mandarlo sugli strumenti del PC",
    nota.startswith("(Controllo automatico") and "pc_" not in nota, nota)

# ---------------------------------------------------------------- «parli senza fare nulla»
for chiesto in ("per quale motivo parli senza fare nulla?", "non hai aperto niente", "perché dici bugie",
                "ma non fai un cazzo"):
    chk(f"l'utente dice che non l'ha fatto («{chiesto}»): deve guardare e farlo",
        ai_router._solo_a_parole({**PC, "user_message": chiesto}, "Hai ragione, scusa.") == ai_router._CREDIGLI)
chk("una domanda qualsiasi non e' un'accusa",
    ai_router._solo_a_parole({**PC, "user_message": "che ore sono?"}, "Sono le 13:40.") == "")


# ---------------------------------------------------------------- la risposta intera, col modello finto
def risposta(chiesto: str, risposte: list[str]) -> tuple[dict, list[str], list[str]]:
    """Una richiesta in una sessione su PC2: il modello finto da' le risposte in fila; tornano esito, note e eventi."""
    giri: list[str] = []
    eventi: list[str] = []
    coda = list(risposte)

    async def modello_finto(messages, model, tools=None, **k):
        giri.append(str(messages[-1]["content"]))
        return {"choices": [{"message": {"content": coda.pop(0) if coda else "Ecco."}}]}

    async def prompt_pc_finto(u, luogo, chi=None):
        return ""

    veri = (ai_router._chiama_con_riserve, ai_router._pc_dell_utente, ai_router._prompt_pc)
    ai_router._chiama_con_riserve = modello_finto
    ai_router._pc_dell_utente = lambda u: [{"id": "pc2", "nome": "PC2", "acceso": True}]
    ai_router._prompt_pc = prompt_pc_finto
    segno = ai_router._EVENTI.set(lambda tipo, dato: eventi.append(tipo))
    try:
        esito = asyncio.run(ai_router.chat_completion(
            [], chiesto, username="prova_promesse", conv_id_corrente="chat-pc2",
            luogo_pc={"pc": "pc2", "cartella": "C:\\Jack Code\\prova", "pc_nome": "PC2", "tipo": "sessione"},
            modo_code="auto"))
    finally:
        ai_router._EVENTI.reset(segno)
        ai_router._chiama_con_riserve, ai_router._pc_dell_utente, ai_router._prompt_pc = veri
    return esito, giri, eventi


esito, giri, eventi = risposta("vai su Paint e disegna una cosa a tuo piacere, fallo però ti devi sbrigare", [
    "Non perdere tempo: prendo in mano Paint e disegno subito. Scegliendo io un soggetto veloce e simpatico.",
    "OK, sto lavorando. Paint è aperto su PC2.",
    "Non riesco ad aprire Paint adesso."])
chk("promette due volte: due spinte, poi la risposta che dice com'e' davvero",
    len(giri) == 3 and giri[1].startswith("(Controllo automatico") and giri[2] == ai_router._ANCORA_PROMESSE, giri)
chk("all'utente arriva l'ultima risposta, non la promessa", esito["reply"].startswith("Non riesco"), esito)
chk("la promessa a vuoto sparisce dallo schermo", eventi.count("reset") >= 2, eventi)

esito, giri, eventi = risposta("ciao jack come ti senti oggi", ["Ciao! Sto benissimo, grazie. Tu come stai?"])
chk("un saluto: una sola chiamata, nessuna spinta", len(giri) == 1 and "reset" not in eventi, (giri, eventi))

esito, giri, _ = risposta("per quale motivo parli senza fare nulla?", ["Hai ragione, scusa.", "Ecco."])
chk("«parli senza fare nulla» e Jack si scusa e basta: deve andare a guardare",
    len(giri) == 2 and giri[1] == ai_router._CREDIGLI, giri)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
