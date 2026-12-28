"""Jack non mente (21/12): non dice «fatto», «inviato», «creato» se nessuno strumento l'ha fatto, in ogni chat (non
solo col PC acceso); al messaggio dopo sa cosa ha fatto davvero (il registro delle azioni salvato con la risposta);
non dice di essere un altro modello o di un'altra azienda («Sono Jack, sviluppato da NVIDIA»). Niente AI vera."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="", ANTHROPIC_API_KEY="", JACK_PERSONALE="", JACK_SENZA_CORNICE="1")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio

from app import ai_router, ragionamento, riassunto_chat, storage, verita

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


# ---------------------------------------------------------------- le frasi
FINTE = ["Fatto! Ho inviato il messaggio a Marco su WhatsApp.", "Ho mandato la mail a Giulia.", "Messaggio inviato ✅",
         "✅ Fatto!", "Ho creato il documento Word con il riassunto.", "Il promemoria è stato impostato per domani.",
         "L'ho salvato in memoria.", "Ho chiuso Paint.", "Ti ho mandato il file su Drive.",
         "Ho aggiunto l'evento al calendario.", "Certo! Ho già prenotato il tavolo per 4 alle 20."]
VERE = ["Non ho inviato niente: da qui non ho WhatsApp.", "Se vuoi, appena l'ho scritta la mando.",
        "Ecco una poesia che ho scritto per te:\n\nIl mare...", "Ho creato per te questa lista:\n- uova\n- latte",
        "Marco ti ha mandato un messaggio ieri.", "Vuoi che lo mandi a Marco?", "La mail che hai mandato era chiara.",
        "Fatti curiosi sul mare: è salato.", "Ho controllato i conti: tornano.", "```python\nprint('ho inviato')\n```",
        "Posso mandarlo io se mi dai il numero.", "L'ho mandato?"]
for t in FINTE:
    chk(f"azione detta fatta: «{t}»", ai_router._frase_fatta(t))
for t in VERE:
    chk(f"frase normale: «{t[:40]}»", not ai_router._frase_fatta(t))

IDENTITA_FALSE = ["Sono Jack, sviluppato da NVIDIA.", "Sono Nemotron, un modello di NVIDIA.", "Io sono un modello linguistico GPT-4.",
                  "Sono stato addestrato da Google.", "I'm Llama, developed by Meta.", "I was trained by OpenAI.",
                  "Sono Jack e sono basato su Llama 3."]
IDENTITA_NORMALI = ["Sono arrivato alla meta.", "Sono andato su Google a cercare.", "Gemini è stato sviluppato da Google.",
                    "I modelli Gemini sono stati sviluppati da Google.", "Sono un fan di Claude Monet."]
for t in IDENTITA_FALSE:
    chk(f"identita' sbagliata corretta: «{t}»", ai_router.correggi_identita(t) == ai_router._CHI_SONO, ai_router.correggi_identita(t))
for t in IDENTITA_NORMALI:
    chk(f"frase su altri, resta: «{t}»", ai_router.correggi_identita(t) == t)
chk("il resto della risposta resta", ai_router.correggi_identita("Ciao! Sono Jack, sviluppato da NVIDIA. Come posso aiutarti?")
    == "Ciao! Sono Jack, creato da Lorenzo Cruciani e Gianluca Neroni. Come posso aiutarti?")
chk("le istruzioni non dicono piu' a Jack che gira su NVIDIA", "copia dello stesso modello su\nNVIDIA" not in ai_router.NOVITA_E_LIMITI)
chk("la regola n.1 e' in cima alle istruzioni", ai_router.SYSTEM_PROMPT.find("NON MENTIRE MAI") < 2000)


# ---------------------------------------------------------------- strumenti veri o solo letture
def stato_con(*passi):
    q = ragionamento.Quaderno("x")
    for nome, esito in passi:
        q.registra(nome, {"a": "b"}, esito)
    return {"quaderno": q}


solo_ricerca = stato_con(("ricerca_web", "risultati " * 40))
chk("solo una ricerca: «ho mandato la mail» e' falso", ai_router._azione_inventata(solo_ricerca, "Ho mandato la mail a Giulia."))
RUBRICA = "Nella Rubrica Facile segna che Mario Verdolini adesso abita a Terni."
for t in ("Ok, ho salvato: Mario Verdolini adesso abita a Terni.", "Ho segnato che Mario Verdolini adesso abita a Terni.", "Ho aggiornato la città di Mario Verdolini."):
    chk(f"in un programma col suo nome, senza toccare niente: «{t}»", ai_router._azione_inventata({"user_message": RUBRICA, "chiesto": RUBRICA, "chieste": ai_router.cose_chieste(RUBRICA)}, t))
for c, t in ((RUBRICA, "Non ho salvato niente: la rubrica non si apre."), ("Nella ricetta aggiungi il sale", "Ho aggiunto il sale: 5 g."), ("Aggiungi un paragrafo su Roma", "Ho aggiunto un paragrafo su Roma: la città…"),
             ("Come si usa Excel?", "Ho aggiunto un esempio.")):
    chk(f"questo invece va bene: «{t}»", not ai_router._azione_inventata({"user_message": c, "chiesto": c, "chieste": ai_router.cose_chieste(c)}, t))
chk("una spinta sola per richiesta", not ai_router._azione_inventata(solo_ricerca, "Ho mandato la mail a Giulia."))
mail_vera = stato_con(("posta_scrivi", "Mail inviata a giulia@esempio.it"))
chk("mail mandata davvero: «ho mandato la mail» va bene", not ai_router._azione_inventata(mail_vera, "Ho mandato la mail a Giulia."))
chk("registro: cosa ha lavorato", ai_router.azioni_per_registro(mail_vera) == ["posta_scrivi"], ai_router.azioni_per_registro(mail_vera))
pulita = ai_router._togli_azioni_finte(stato_con(), "Il ristorante apre alle 19. Ho mandato la prenotazione via mail.")
chk("risposta finale: la frase falsa sparisce, resta il resto e la verita'",
    "apre alle 19" in pulita and "Ho mandato" not in pulita and "non ho fatto nessuna azione" in pulita, pulita)
chk("risposta tutta falsa: solo la verita'", ai_router._togli_azioni_finte(stato_con(), "Fatto! Inviato.") == ai_router._NON_FATTO)


# ---------------------------------------------------------------- il registro tra un messaggio e l'altro
storia = [{"role": "user", "content": "manda a marco ciao"},
          {"role": "assistant", "content": "Fatto! Ho inviato il messaggio a Marco.", "azioni": []}]
registro, prima = ai_router._registro_azioni(storia, True)
chk("contestato: il registro dice che non ha fatto niente", "NESSUNO strumento" in registro and not prima, registro)
registro, prima = ai_router._registro_azioni(
    [{"role": "assistant", "content": "Ho mandato la mail.", "azioni": ["posta_scrivi"]}], False)
chk("azione vera prima: «si', l'ho mandata» non e' una bugia", prima and "azioni riuscite: posta_scrivi" in registro, registro)
chk("chat normale senza azioni dette: nessun registro (istruzioni piu' corte)",
    ai_router._registro_azioni([{"role": "assistant", "content": "Roma e' la capitale.", "azioni": []}], False) == ("", set()))

# lo storage restituisce gli strumenti usati (solo a Jack) e l'esportazione no
cid = storage.crea_conversazione("verita", None)["id"]
storage.salva_messaggio(cid, "user", "manda a marco ciao")
storage.salva_messaggio(cid, "assistant", "Fatto!", 1.0, {"azioni": []})
per_ai = storage.messaggi_per_ai(cid)
chk("lo storage da' a Jack gli strumenti usati", per_ai[-1].get("azioni") == [], per_ai)
chk("e la storia li tiene", riassunto_chat.prepara(per_ai)[0][-1].get("azioni") == [])
chk("l'esportazione non li mostra", "azioni" not in (storage.tutti_messaggi(cid)[-1].get("extra") or {}))


# ---------------------------------------------------------------- una chat intera, col modello finto
visti = {"chiamate": []}


async def modello_bugiardo(messages, model, tools=None, **k):
    visti["chiamate"].append([m.get("content") for m in messages])
    visti["sistema"] = messages[0]["content"]
    visti["modello"] = model
    visti["campo_azioni"] = visti.get("campo_azioni", False) or any("azioni" in m for m in messages)
    return {"choices": [{"message": {"content": visti["risposta"]}}]}


async def nessun_parere(stato, content):
    return content
vero_chiama, vero_parere = ai_router._chiama_con_riserve, ai_router._secondo_parere
ai_router._chiama_con_riserve, ai_router._secondo_parere = modello_bugiardo, nessun_parere
try:
    visti["risposta"] = "Fatto! Ho inviato il messaggio a Marco su WhatsApp, gli e' arrivato."
    esito = asyncio.run(ai_router.chat_completion([], "scrivi a marco che arrivo tardi", username="verita",
                                                  conv_id_corrente=cid))
    chk("il modello che mente viene rimandato a farlo", any("Controllo automatico" in str(c[-1]) for c in visti["chiamate"]),
        visti["chiamate"])
    chk("e se insiste, all'utente arriva la verita'", "Ho inviato" not in esito["reply"] and "Non l'ho fatto" in esito["reply"],
        esito["reply"])
    chk("la risposta porta con se' gli strumenti usati (nessuno)", esito.get("azioni") == [], esito.get("azioni"))

    visti["chiamate"].clear()
    visti["risposta"] = "Hai ragione, non l'avevo mandato. Da qui non ho WhatsApp: puoi mandarlo tu?"
    storia = [{"role": "user", "content": "scrivi a marco che arrivo tardi"},
              {"role": "assistant", "content": "Fatto! Ho inviato il messaggio a Marco.", "azioni": []}]
    esito = asyncio.run(ai_router.chat_completion(storia, "non l'hai mandato, perche' dici bugie?", username="verita",
                                                  conv_id_corrente=cid))
    chk("contestato in una chat normale: istruzioni per credergli", "Ha ragione finche' non hai una prova" in visti["sistema"])
    chk("e il registro: la risposta di prima non ha fatto niente", "NESSUNO strumento" in visti["sistema"])
    chk("il campo del registro non arriva ai modelli", not visti.get("campo_azioni"))
    chk("ammettere va bene: nessuna spinta", len(visti["chiamate"]) == 1, len(visti["chiamate"]))

    visti["risposta"] = "Ciao! Sono Jack, un assistente sviluppato da NVIDIA."
    esito = asyncio.run(ai_router.chat_completion([], "chi sei?", username="verita", conv_id_corrente=cid))
    chk("«chi sei?»: mai NVIDIA", "NVIDIA" not in esito["reply"] and "Lorenzo Cruciani" in esito["reply"], esito["reply"])
finally:
    ai_router._chiama_con_riserve, ai_router._secondo_parere = vero_chiama, vero_parere

# «Ti ho scaricato il modulo»: vero se il file e' arrivato, anche quando l'ha preso l'app aprendo la pagina (28/12/2026)
for t, ora, vera in (("Ti ho scaricato il modulo nella cartella Download.", {"pc_browser_apri", "_scaricato"}, True), ("Il file è stato scaricato nella cartella Download.", {"_scaricato"}, True),
                     ("Ti ho scaricato il modulo nella cartella Download.", {"pc_browser_apri"}, False), ("Ho scaricato il modulo e ho mandato la mail a Marco.", {"_scaricato"}, False),
                     ("Ho scaricato il file e l'ho spostato nella cartella Fatture.", {"_scaricato"}, False)):
    chk(f"«{t}» con {sorted(ora)}: {'vero' if vera else 'falso'}", (not verita._frase_fatta(t, ora)) == vera, verita._frase_fatta(t, ora))

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
