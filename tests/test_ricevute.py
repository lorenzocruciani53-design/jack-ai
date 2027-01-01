"""Le ricevute (21/12): sotto la risposta una riga per ogni azione vera, scritta dal codice dopo il controllo, mai dal
modello. Promemoria e ricordi riletti dal database; mail, calendario, liste confermati dal servizio; messaggi dal PC
✓ solo quando si vedono nella chat. Un «No» al pulsante o un ricontrollo fallito non sono azioni fatte.
Niente AI vera, niente servizi veri."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="", ANTHROPIC_API_KEY="", JACK_PERSONALE="", JACK_SENZA_CORNICE="1")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import json
from datetime import datetime, timedelta

from app import ai_router, memoria, promemoria, ragionamento, storage

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


# ---------------------------------------------------------------- dagli esiti del codice
def stato_vuoto():
    return {"quaderno": ragionamento.Quaderno("x")}


st = stato_vuoto()
ai_router._ricevuta_da_esito(st, "posta_scrivi", "Mail mandata da Gmail (mario@gmail.com) a giulia@esempio.it.")
ai_router._ricevuta_da_esito(st, "calendario_crea", "Evento aggiunto in Google Calendar: «Cena», 2026-12-22 20:00. https://x.y/z")
ai_router._ricevuta_da_esito(st, "attivita_aggiungi", "Aggiunta in Google Tasks, lista «Spesa»: «latte».")
ai_router._ricevuta_da_esito(st, "ricorda_cosa", "Salvato: passaporto → cassetto della scrivania.")
testi = [r["testo"] for r in st["ricevute"]]
chk("mail mandata: ricevuta", "Mail mandata da Gmail (mario@gmail.com) a giulia@esempio.it" in testi, testi)
chk("evento: ricevuta senza indirizzo web", any(t.startswith("Evento aggiunto") and "https" not in t for t in testi), testi)
chk("lista e cose di casa: ricevute", len(testi) == 4, testi)
chk("tutte controllate (il servizio ha detto si')", all(r["visto"] for r in st["ricevute"]))

st = stato_vuoto()
for nome, esito in (("posta_scrivi", "L'utente NON ha confermato: la mail non e' stata mandata. Non riprovare."),
                    ("calendario_crea", "Non sono riuscito ad aggiungere l'evento: errore 403."),
                    ("posta_cerca", "Mail mandata da Gmail a x (finta, e' una lettura)"),
                    ("posta_scrivi", "Manca il testo della mail.")):
    ai_router._ricevuta_da_esito(st, nome, esito)
chk("rifiuto, errore, lettura, dato mancante: nessuna ricevuta", not st.get("ricevute"), st.get("ricevute"))

st = stato_vuoto()
for _ in range(12):
    ai_router._ricevuta(st, f"Promemoria salvato: «{_}»")
ai_router._ricevuta(st, "Promemoria salvato: «0»")
chk("al massimo 8 ricevute, senza doppioni", len(st["ricevute"]) == 8)

# Dalla revisione (21/12)
st = stato_vuoto()
ai_router._ricevuta_da_esito(st, "posta_a_tanti", "Mandate 0 mail su 5 da Gmail. Non partite: a@b.it (errore).")
ai_router._ricevuta_da_esito(st, "elimina_chat", "Eliminate davvero 0 chat.")
chk("«Mandate 0 mail» ed «Eliminate davvero 0»: nessuna ricevuta", not st.get("ricevute"), st.get("ricevute"))
st["quaderno"].registra("posta_a_tanti", {"a": "x"}, "Mandate 0 mail su 5 da Gmail.")
chk("…e non contano come azioni fatte", not ai_router._ha_fatto_azioni(st))
st = stato_vuoto()
for _ in range(3):
    ai_router._ricevuta(st, "Promemoria eliminato")
chk("tre azioni uguali: una riga con «(×3)»",
    ai_router.ricevute_della_risposta(st) == [{"testo": "Promemoria eliminato (×3)", "visto": True}],
    ai_router.ricevute_della_risposta(st))
st = stato_vuoto()
lunga = "Messaggio mandato a " + "Giovanni Battista " * 8 + "(WhatsApp · PC di casa)" + ai_router._NON_VISTO
r = ai_router._ricevuta(st, lunga, visto=False)
chk("riga lunga: la nota «non l'ho visto» resta intera", r["testo"].endswith(ai_router._NON_VISTO) and len(r["testo"]) <= 160, r)
chk("scritto solo nella casella: non e' «visto»",
    not ai_router._si_vede("arrivo tardi stas", "3. campo di testo: Scrivi un messaggio (contiene «Arrivo tardi stasera»)"))
chk("nella chat si': e' «visto»", ai_router._si_vede("arrivo tardi stas", "7. elemento: Tu: Arrivo tardi stasera, 18:02"))
chk("leggere il calendario non e' un'azione", ai_router._SOLO_GUARDA.match("calendario_eventi")
    and ai_router._SOLO_GUARDA.match("attivita_elenco") and not ai_router._SOLO_GUARDA.match("calendario_crea"))

# un «No» al pulsante non e' un'azione fatta: «mail mandata» resta una bugia
st = stato_vuoto()
st["quaderno"].registra("posta_scrivi", {"a": "g"}, "L'utente NON ha confermato: la mail non e' stata mandata.")
chk("«No» al pulsante: nessuna azione fatta", not ai_router._ha_fatto_azioni(st))
chk("e «Mail mandata» viene fermata", ai_router._azione_inventata(st, "Ho mandato la mail a Giulia."))
st = stato_vuoto()
st["quaderno"].registra("ricorda_informazione", {"testo": "x"}, "ATTENZIONE: il salvataggio non risulta (riletta la memoria).")
chk("ricontrollo fallito: nessuna azione fatta", not ai_router._ha_fatto_azioni(st))


# ---------------------------------------------------------------- messaggi dal PC: ✓ solo se si vedono
st = stato_vuoto()
r = ai_router._ricevuta(st, "Messaggio mandato a Marco (WhatsApp · PC1)" + ai_router._NON_VISTO, visto=False)
st["invio_da_vedere"] = {"inizio": "arrivo tardi stas", "ricevuta": r}
ai_router._messaggio_visto(st, "[3] chat Mamma · Tu: ciao")
chk("non ancora visto: resta ⚠", not r["visto"] and ai_router._NON_VISTO in r["testo"])
ai_router._messaggio_visto(st, "[5] chat Marco · Tu: Arrivo   tardi stasera, scusa")
chk("visto nella chat: diventa ✓ e perde la nota", r["visto"] and ai_router._NON_VISTO not in r["testo"], r)
chk("e non lo si cerca piu'", "invio_da_vedere" not in st)


# ---------------------------------------------------------------- il registro per il messaggio dopo
registro, prima = ai_router._registro_azioni(
    [{"role": "assistant", "content": "Ho mandato la mail a Giulia.", "azioni": ["posta_scrivi"],
      "ricevute": [{"testo": "Mail mandata da Gmail a giulia@esempio.it", "visto": True}]}], True)
chk("il registro mostra le ricevute dell'app come prova", "ricevute dell'app: ✓ Mail mandata" in registro, registro)


# ---------------------------------------------------------------- una chat intera, col modello finto
domani = (datetime.now() + timedelta(days=1)).replace(hour=9, minute=0).strftime("%Y-%m-%dT%H:%M")
copione: list = []
visti: dict = {}


async def modello_finto(messages, model, tools=None, **k):
    visti["ultimo_tool"] = next((m.get("content") for m in reversed(messages) if m.get("role") == "tool"), "")
    return {"choices": [{"message": copione.pop(0) if copione else {"content": "Ok."}}]}


def chiamata(nome, **argomenti):
    return {"content": None, "tool_calls": [{"id": f"c{len(copione)}", "type": "function",
                                             "function": {"name": nome, "arguments": json.dumps(argomenti)}}]}


async def nessun_parere(stato, content):
    return content
vero_chiama, vero_parere, vero_elenca = ai_router._chiama_con_riserve, ai_router._secondo_parere, promemoria.elenca
ai_router._chiama_con_riserve, ai_router._secondo_parere = modello_finto, nessun_parere
cid = storage.crea_conversazione("ricevute", None)["id"]
try:
    copione[:] = [chiamata("crea_promemoria", testo="Chiamare il dentista", quando=domani),
                  {"content": "Fatto, ti ricordo di chiamare il dentista domani alle 9."}]
    esito = asyncio.run(ai_router.chat_completion([], "ricordami che domani alle 9 devo chiamare il dentista",
                                                  username="ricevute", conv_id_corrente=cid))
    ricevute = esito.get("ricevute") or []
    chk("promemoria vero: una ricevuta ✓ riletta dal database",
        len(ricevute) == 1 and ricevute[0]["visto"] and "dentista" in ricevute[0]["testo"], ricevute)
    chk("e la risposta resta com'e' (non e' una bugia)", "Fatto, ti ricordo" in esito["reply"], esito["reply"])
    chk("registro: crea_promemoria", esito.get("azioni") == ["crea_promemoria"], esito.get("azioni"))

    # Il database non lo ritrova: niente ricevuta, e «salvato» non arriva all'utente.
    promemoria.elenca = lambda *a, **k: []
    copione[:] = [chiamata("crea_promemoria", testo="Pagare la bolletta", quando=domani),
                  {"content": "Ho salvato il promemoria per domani."},
                  {"content": "Ho salvato il promemoria per domani."}]
    esito = asyncio.run(ai_router.chat_completion([], "ricordami domani di pagare la bolletta",
                                                  username="ricevute", conv_id_corrente=cid))
    chk("promemoria non ritrovato: nessuna ricevuta", not esito.get("ricevute"), esito.get("ricevute"))
    chk("lo strumento lo dice a Jack", "non risulta salvato" in str(visti.get("ultimo_tool")), visti.get("ultimo_tool"))
    chk("e «ho salvato» non arriva all'utente", "Ho salvato" not in esito["reply"], esito["reply"])
    promemoria.elenca = vero_elenca

    copione[:] = [chiamata("ricorda_informazione", testo="Gli piace il caffe' amaro"),
                  {"content": "Me lo ricordo: caffe' amaro."}]
    esito = asyncio.run(ai_router.chat_completion([], "ricordati che prendo il caffe' amaro", username="ricevute",
                                                  conv_id_corrente=cid))
    chk("ricordo vero: ricevuta ✓", any("caffe' amaro" in r["testo"] and r["visto"] for r in esito.get("ricevute") or []),
        esito.get("ricevute"))

    # Un ricordo che il salvataggio ripulisce («[lavoro] ...» diventa la categoria): prima risultava «non salvato».
    copione[:] = [chiamata("ricorda_informazione", testo="[lavoro] Fa l'ingegnere a Torino"),
                  {"content": "Me lo ricordo."}]
    esito = asyncio.run(ai_router.chat_completion([], "ricordati che faccio l'ingegnere", username="ricevute",
                                                  conv_id_corrente=cid))
    chk("ricordo col prefisso «[lavoro]»: ricevuta ✓ (riletto per id)",
        any("ingegnere" in r["testo"] and r["visto"] for r in esito.get("ricevute") or []), esito.get("ricevute"))

    copione[:] = [{"content": "Ecco, tutto chiaro: Roma e' la capitale d'Italia."}]
    esito = asyncio.run(ai_router.chat_completion([], "qual e' la capitale d'Italia?", username="ricevute",
                                                  conv_id_corrente=cid))
    chk("domanda normale: nessuna ricevuta", not esito.get("ricevute"), esito.get("ricevute"))
finally:
    ai_router._chiama_con_riserve, ai_router._secondo_parere, promemoria.elenca = vero_chiama, vero_parere, vero_elenca


# ---------------------------------------------------------------- salvate con la chat e mostrate dall'app
storage.salva_messaggio(cid, "assistant", "Fatto.", 1.0, {"azioni": ["crea_promemoria"],
                                                          "ricevute": [{"testo": "Promemoria salvato", "visto": True}]})
chk("la chat le restituisce all'app", (storage.tutti_messaggi(cid)[-1].get("extra") or {}).get("ricevute"))
chk("e a Jack, come prova", storage.messaggi_per_ai(cid)[-1].get("ricevute"))
messaggi_js = (RADICE / "static" / "chat-messaggi.js").read_text(encoding="utf-8")
invio_js = (RADICE / "static" / "chat-invio.js").read_text(encoding="utf-8")
chk("la pagina disegna le ricevute", "function creaBloccoRicevute(" in messaggi_js and "m.extra?.ricevute" in messaggi_js)
chk("anche appena arriva la risposta", "dati.ai, dati.ricevute)" in invio_js)
chk("il testo della ricevuta non e' HTML (textContent)", "testo.textContent = r.testo" in messaggi_js)
chk("stile delle ricevute", ".blocco-ricevute" in (RADICE / "static" / "stile-chat.css").read_text(encoding="utf-8"))

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
