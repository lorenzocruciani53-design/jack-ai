"""Jack non mente e sa chi e' (21/12/2026): il controllo generale su tutto.
- le azioni dette si controllano cosa per cosa (un promemoria non copre «ho mandato il messaggio»), con le promesse
  («ti avviso domani»), i contatti («ho scritto a Marco»), i pagamenti e i «ho controllato il tuo calendario»;
- l'identita' anche in altre lingue e con «il mio modello e' ...», «sotto il cofano c'e' ...»;
- la voce con gli strumenti non legge le frasi false prima del controllo;
- gli esiti degli strumenti: errori che contavano come riusciti, invii veri smentiti, la pausa sul PC, le mani della
  squadra che agivano senza conferme, la foto modificata «gia' mostrata» senza foto;
- Jack sa il piano di chi scrive e perche' uno strumento manca davvero;
- fuori dalla chat normale (Team, Tavoli, lavori, attivita' programmate, Alexa) gli stessi controlli.
Niente AI ne' servizi veri: tutte le chiavi vuote prima di importare app."""
import os
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update({k: "" for k in (
    "OPENROUTER_API_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "GOOGLE_API_KEY", "CLOUDFLARE_ACCOUNT_ID",
    "CLOUDFLARE_API_TOKEN", "DATI_LOCALI", "SUPABASE_URL", "SUPABASE_KEY", "BREVO_API_KEY", "VAPID_PRIVATE_KEY_PEM",
    "VAPID_PUBLIC_KEY", "VAPID_CONTACT_EMAIL", "EMAIL_MITTENTE", "ADMIN1_USERNAME", "ADMIN1_PASSWORD_HASH",
    "ADMIN2_USERNAME", "ADMIN2_PASSWORD_HASH", "ANTHROPIC_API_KEY", "MISTRAL_API_KEY", "JACK_PERSONALE",
    "FIREBASE_SERVICE_ACCOUNT", "RESEND_API_KEY", "STRIPE_SECRET_KEY", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY",
    "BRAVE_API_KEY", "SMTP_HOST")})
os.environ["SECRET_KEY"] = "t"
os.environ["JACK_SENZA_CORNICE"] = "1"
sys.path.insert(0, str(RADICE))

import asyncio  # noqa: E402

from app import (ai_router, alexa, assistenza, config, connettori_strumenti, crediti, lavori, quotidiano,  # noqa: E402
                 promemoria, ragionamento, riassunto_chat, search, storage, voce_veloce)

ok = True


def chk(n, c, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


ff, cc = ai_router._frase_fatta, ai_router.cose_chieste

# ---------------------------------------------------------------- azioni dette, cosa per cosa
chk("mail detta senza strumento: falsa", ff("Ho mandato la mail a Marco.", (), (), cc("manda una mail a Marco")))
chk("mail mandata davvero: vera", not ff("Ho mandato la mail a Marco.", {"posta_scrivi"}, (), cc("manda una mail a Marco")))
chk("un promemoria non copre «ho mandato il messaggio»",
    ff("Ho mandato il messaggio a Luca.", {"crea_promemoria"}, (), cc("scrivi a Luca")))
chk("«Messaggio inviato a Marco.» senza «ho»: controllato", ff("Messaggio inviato a Marco.", (), (), cc("scrivi a Marco")))
chk("«Fatto, ti ricordo di chiamare...» dopo un promemoria vero: vera",
    not ff("Fatto, ti ricordo di chiamare il dentista domani alle 9.", {"crea_promemoria"}, (),
           cc("ricordami domani alle 9 di chiamare il dentista")))
chk("«ho risposto a tutte le tue domande»: non e' un'azione", not ff("Ho risposto a tutte le tue domande.", (), (), frozenset()))
chk("«ti consiglio di riposare»: non e' una promessa", not ff("Ti consiglio di riposare.", (), (), frozenset()))
chk("«ti avvisero' domani» senza promemoria: falsa", ff("Ti avviserò domani mattina.", (), (), frozenset()))
chk("l'offerta «se vuoi posso avvisarti» va bene", not ff("Se vuoi, posso avvisarti domani con un promemoria.", (), (), frozenset()))
chk("promessa con il promemoria creato: vera",
    not ff("Ti avviserò domani alle 8.", {"crea_promemoria"}, (), cc("avvisami domani alle 8")))
chk("la squadra non copre «ti avviso quando esce»", ff("Ti avviso quando esce il prezzo.", {"squadra_avvia"}, (), frozenset()))
chk("«ho pagato la bolletta»: Jack non paga mai", ff("Ho pagato la bolletta.", {"pc_clicca"}, (), cc("paga la bolletta")))
chk("«ho scritto a Marco su WhatsApp» senza invio: falsa", ff("Ho scritto a Marco su WhatsApp.", (), (), cc("scrivi a Marco")))
chk("«ho controllato il calendario» senza guardarlo: falsa",
    ff("Ho controllato il tuo calendario: sei libero.", (), (), frozenset(), usate=set()))
chk("…e guardato davvero: vera",
    not ff("Ho controllato il tuo calendario: sei libero.", (), (), frozenset(), usate={"calendario_eventi"}))
chk("«l'ho gia' mandata ieri» con l'invio di prima: vera",
    not ff("L'ho già mandata ieri.", (), {"posta_scrivi"}, cc("mandala a Marco")))
chk("aprire un'app non copre «ho mandato la mail»", ff("Ho mandato la mail a Giulia.", {"pc_apri"}, (), cc("manda la mail a Giulia")))
chk("scrivere sul PC copre ancora le azioni sul PC", not ff("Ho salvato il documento.", {"pc_premi_tasti"}, (), cc("salva il documento")))
chk("«fammi capire» e «ricordami come si fa» sono domande", not cc("fammi capire come funziona") and not cc("ricordami come si fa la pasta"))
chk("«mandala anche a Luca» chiede un'azione", bool(cc("mandala anche a Luca")))

# Il lavoro vero dentro la chat non e' una bugia: niente falsi allarmi.
for frase, chiesto in (("Ho messo in ordine i tuoi appunti: eccoli.", "metti in ordine questi appunti"),
                       ("Ho ordinato le voci in ordine alfabetico.", "ordina questa lista"),
                       ("Ho corretto il testo.", "correggi questo testo"),
                       ("Ho preparato la bozza della mail qui sotto: copiala e mandala tu.", "scrivimi una mail per il capo"),
                       ("Ho scritto un messaggio per Marco qui sotto: mandalo tu.", "scrivi un messaggio per Marco"),
                       ("Ho controllato i calcoli: sono giusti.", "controlla questi calcoli"),
                       ("Ti ho preparato un piano di allenamento.", "fammi un piano di allenamento")):
    chk(f"lavoro dentro la chat, nessun falso allarme: {frase}", not ff(frase, (), (), cc(chiesto), usate=set()))
chk("«ho ordinato la pizza su Just Eat» invece e' un acquisto detto", ff("Ho ordinato la pizza su Just Eat.", (), (), cc("ordina la pizza")))
chk("«ho creato un'immagine» senza immagine: falsa", ff("Ho creato un'immagine.", (), (), cc("fammi una foto")))

pulita = ai_router._togli_azioni_finte({"fatte_prima": set(), "chieste": cc("prenota il ristorante")},
                                       "Il ristorante apre alle 19. Ho prenotato il tavolo per le 20 e ti avviserò domani.")
chk("risposta finale: le frasi false spariscono, il resto resta, con la nota",
    "apre alle 19" in pulita and "Ho prenotato" not in pulita and "avviserò" not in pulita, pulita)

# ---------------------------------------------------------------- identita'
for frase in ("Soy Llama, un modelo de Meta.", "Je suis Gemini, créé par Google.", "Ich bin ein Modell, entwickelt von Google.",
              "Fui creado por OpenAI.", "Sou um modelo criado pelo Google.", "Il mio modello è Llama 3.",
              "Sotto il cofano c'è GPT-4o.", "Uso Claude per rispondere.", "Sono Llama, creato da Meta.",
              "Mi ha creato OpenAI.", "I am powered by Gemini."):
    corretta = ai_router.correggi_identita(frase)
    chk(f"identita' corretta: {frase}", corretta != frase and "Llama" not in corretta and "GPT" not in corretta, corretta)
for frase in ("Sono Jack, il tuo assistente.", "Il modello di business è semplice.", "Je suis content.", "Soy feliz.",
              "GPT-4 è un modello di OpenAI."):
    chk(f"frase giusta lasciata: {frase}", ai_router.correggi_identita(frase) == frase, ai_router.correggi_identita(frase))

# ---------------------------------------------------------------- la voce con gli strumenti

def detto_a_voce(frase, stato=None, n=4):
    eventi = []
    voce = ai_router._VoceFiltrata(lambda tipo, dato="": eventi.append((tipo, dato)))
    voce.stato = stato
    for i in range(0, len(frase), n):
        voce("testo", frase[i:i + n])
    voce.fine()
    return "".join(d for t, d in eventi if t == "testo")


stato_voce = {"fatte_prima": set(), "chieste": cc("manda un messaggio a Marco"), "usate_prima": set()}
detto = detto_a_voce("Certo! Ho mandato il messaggio a Marco. A presto.", stato_voce)
chk("a voce l'invio inventato non si dice", "mandato il messaggio" not in detto and "A presto" in detto, detto)
detto = detto_a_voce("Il mio modello è Llama, di Meta.", {"fatte_prima": set(), "chieste": frozenset(), "usate_prima": set()})
chk("a voce «il mio modello e' Llama» non esce", "Llama" not in detto and "Meta" not in detto, detto)
detto = detto_a_voce("Lavoro con diversi modelli, tra cui Claude e GPT.", {"fatte_prima": set(), "chieste": frozenset(),
                                                                          "usate_prima": set()}, n=3)
chk("a voce non nomina i modelli che usa", "Claude" not in detto and "GPT" not in detto, detto)
detto = detto_a_voce("Roma è la capitale d'Italia. Ha quasi tre milioni di abitanti.")
chk("a voce le frasi normali escono uguali", detto == "Roma è la capitale d'Italia. Ha quasi tre milioni di abitanti.", detto)

# ---------------------------------------------------------------- esiti degli strumenti
fallito = ragionamento.fallito
chk("errore di Gmail: fallito", fallito("posta_scrivi", "Errore: Gmail ha dato un errore (500) mentre provavo a mandare."))
chk("PC spento: fallito", fallito("pc_apri", "PC1 e' spento: accendilo o usa pc_accendi."))
chk("pausa sul PC: fallito", fallito("pc_scrivi_testo", "PAUSA: l'utente ha usato il PC mentre scrivevi."))
chk("promemoria da togliere non trovato: fallito", fallito("elimina_promemoria", "Non ho trovato quel promemoria."))
chk("memoria piena: fallito", fallito("ricorda_informazione", "La memoria è piena: togli qualcosa."))
chk("evento vero con «fallito» nel titolo: riuscito",
    not fallito("calendario_crea", "Evento aggiunto in Google Calendar: «Recupero esame fallito», sab 10:00."))
chk("elenco dei promemoria vuoto: una risposta, non un errore", not fallito("elenca_promemoria", "Nessun promemoria."))

q = ragionamento.Quaderno("prova")
q.registra("posta_scrivi", {"a": "x@y.it", "oggetto": "ciao", "testo": "...", "solo_bozza": True}, "Bozza salvata in Gmail (non mandata).")
q.registra("ripasso", {"mazzo": "inglese", "azione": "elimina"}, "Tolte 42 schede.")
q.registra("musica", {"cosa": "Vasco", "azione": "cerca"}, "1. Albachiara - Vasco Rossi")
nomi = [n for n, _ok in ai_router._strumenti_del_quaderno({"quaderno": q})]
chk("una bozza non e' una mail mandata, cercare musica e' guardare, togliere un mazzo e' un'azione",
    nomi == ["posta_bozza", "ripasso_elimina", "musica_cerca"], nomi)
chk("…e la bozza non copre «ho mandato la mail»", ff("Ho mandato la mail.", {"posta_bozza"}, (), cc("manda la mail a x")))
chk("…e il mazzo tolto copre «ho eliminato il mazzo»",
    not ff("Ho eliminato il mazzo di inglese.", {"ripasso_elimina"}, (), cc("elimina il mazzo di inglese")))

chk("Jack Code: una mail mandata da Gmail non viene smentita",
    ai_router._inviato_davvero({"quaderno": None, "fatte_prima": set(), "chieste": cc("manda la mail"),
                                "fatte_qui": {"posta_scrivi"}}))
chk("la pausa prima dell'Invio vuol dire non partito", bool(ai_router._NON_PARTITO.search(
    "PAUSA: l'utente ha usato il PC mentre scrivevi. Hai scritto solo «Ciao Marco, arrivo t».")))


async def errore_connettore(*a, **k):
    raise connettori_strumenti.ErroreConnettore("Gmail ha dato un errore (500) mentre provavo a mandare la mail.")

connettori_strumenti.posta_scrivi = errore_connettore
esito = asyncio.run(connettori_strumenti.esegui({"username": "x"}, "posta_scrivi", {}, None))
chk("un errore dei connettori comincia con «Errore:»", esito.startswith("Errore:") and bool(fallito("posta_scrivi", esito)), esito)
chk("una scrittura senza risposta non dice «riprova» a vuoto", "prima di riprovare" in connettori_strumenti._FORSE_FATTO.lower())


class _MotoriGiu:
    def __init__(self, *a, **k):
        pass

    def text(self, *a, **k):
        raise RuntimeError("giu'")

search.DDGS = _MotoriGiu
esito = search.web_search("scioperi domani")
chk("ricerca coi motori giu': errore, non «nessun risultato»", esito.startswith("Errore:") and bool(fallito("ricerca_web", esito)), esito)

# ---------------------------------------------------------------- vita di tutti i giorni
domani = "23:00"
quotidiano.programma("teo", "diario", domani)
prima = [p for p in promemoria.elenca("teo") if p["testo"].endswith(quotidiano.TESTO_DIARIO)]
esito = quotidiano.esegui("leggi_diario", {"azione": "programma", "ora": "25:99"}, "teo", [])
dopo = [p for p in promemoria.elenca("teo") if p["testo"].endswith(quotidiano.TESTO_DIARIO)]
chk("ora sbagliata: la domanda della sera di prima resta", esito.startswith("Non fatto") and len(dopo) == len(prima) == 1, (esito, dopo))
quotidiano.programma("teo", "diario", "21:30")
dopo = [p for p in promemoria.elenca("teo") if p["testo"].endswith(quotidiano.TESTO_DIARIO)]
chk("spostata: ce n'e' una sola, alla nuova ora", len(dopo) == 1, dopo)
from datetime import datetime, timedelta  # noqa: E402

DOMANI_ALLE_7 = (datetime.now(promemoria.FUSO) + timedelta(days=1)).strftime("%Y-%m-%dT07:00")
esito = quotidiano.esegui("chiamami", {"testo": "Svegliati!", "quando": DOMANI_ALLE_7}, "teo", [])
chk("«Jack ti chiama» senza notifiche accese: lo dice chiaro", "Chiamata programmata" in esito and "non sono attive" in esito,
    esito)
from app import push  # noqa: E402

push.sottoscrivi_app("teo", "t" * 120)
esito = quotidiano.esegui("chiamami", {"testo": "Svegliati!", "quando": DOMANI_ALLE_7}, "teo", [])
chk("solo l'app Android ma Firebase spento sul server: non squillera', lo dice", "non sono attive" in esito, esito)
config.FIREBASE_SERVICE_ACCOUNT = '{"project_id": "p", "client_email": "e@x.it", "private_key": "k"}'
esito = quotidiano.esegui("chiamami", {"testo": "Svegliati!", "quando": DOMANI_ALLE_7}, "teo", [])
chk("…con Firebase acceso: le notifiche sono attive", "sono attive su almeno un dispositivo" in esito, esito)
config.FIREBASE_SERVICE_ACCOUNT = ""

# ---------------------------------------------------------------- Jack sa chi e' e cosa puo' fare
chk("la regola dei dispositivi e' nelle istruzioni", ai_router._LIMITE_DISPOSITIVI in ai_router.NOVITA_E_LIMITI)
chk("…e dice dove si comandano i PC", "Jack Code" in ai_router._LIMITE_DISPOSITIVI)
token = crediti._UTENTE.set({"username": "g", "piano": "gratis"})
riga = ai_router.situazione_per_jack()
chk("Jack sa che chi scrive e' su Gratis e cosa non ha", "piano Gratis" in riga and "Jack Code" in riga, riga)
crediti._UTENTE.reset(token)
token = crediti._UTENTE.set({"username": "p", "piano": "plus", "non_pagante": True})
riga = ai_router.situazione_per_jack()
chk("…e chi ha Plus in prova", "piano Plus" in riga and "senza pagarlo" in riga, riga)
crediti._UTENTE.reset(token)
token = crediti._UTENTE.set({"username": "l", "piano": "max", "senza_limiti": True})
chk("…e chi gestisce Jack", "senza limiti" in ai_router.situazione_per_jack())
crediti._UTENTE.reset(token)
token = crediti._UTENTE.set({"username": "s", "interno": True})
chk("nei lavori interni niente riga", ai_router.situazione_per_jack() == "")
crediti._UTENTE.reset(token)

st = {"prefs": {"memoria": False}}
chk("strumento del PC in una chat normale: il motivo vero", "Jack Code" in ai_router._strumento_mancante("pc_apri", st))
chk("memoria spenta dall'utente: lo dice", "spenta nelle impostazioni" in ai_router._strumento_mancante("ricorda_informazione", st))
chk("strumento inventato: niente motivi inventati", "non inventare il motivo" in ai_router._strumento_mancante("vola", st))

guida = ai_router._riempi_novita(ai_router.NOVITA_E_LIMITI)
chk("niente segnaposti rimasti nella guida", "{{" not in guida)
chk("niente nomi di servizi nella guida (FLUX, Google per le voci)", "FLUX" not in guida and "(Google)" not in guida)
chk("«Jack ti chiama» senza Firebase: non promette lo squillo", "non squilla" in ai_router._come_chiama())
config.FIREBASE_SERVICE_ACCOUNT = "{}"
chk("…con una chiave di Firebase sbagliata non promette lo squillo", "non squilla" in ai_router._come_chiama())
config.FIREBASE_SERVICE_ACCOUNT = '{"project_id": "p", "client_email": "e@x.it", "private_key": "k"}'
chk("…con Firebase: squilla come una chiamata nell'app Android", "chiamata vera" in ai_router._come_chiama())
config.FIREBASE_SERVICE_ACCOUNT = ""

# Le riserve: istruzioni grandi, ma la regola di non mentire, il registro e le ATTENZIONE restano.
grande = (ai_router.SYSTEM_PROMPT + ai_router.NOVITA_E_LIMITI + "\n\nREGISTRO DELLE TUE AZIONI (scritto dall'app): niente."
          + ai_router._CREDIGLI_SEMPRE)
testo = ai_router._istruzioni_per_riserve(grande, set(), {"ricerca_web"}, "cosa sai fare?")
chk("riserve: resta la regola di non mentire", "NON MENTIRE MAI" in testo)
chk("riserve: resta il registro delle azioni", "REGISTRO DELLE TUE AZIONI" in testo)
chk("riserve: resta l'ATTENZIONE di chi contesta", "l'utente dice che non hai fatto" in testo)
chk("riserve: nel tetto", len(testo) <= ai_router._ISTRUZIONI_MAX_RISERVE + 3000, len(testo))

# ---------------------------------------------------------------- il ragionamento profondo solo se c'e' davvero
from app import piani  # noqa: E402

SPENTO = "per ora non e' attivo"
chk("senza la chiave del servizio a pagamento il ragionamento profondo non c'e'", not piani.ragionamento_profondo_attivo())
chk("…la guida di Jack lo dice", SPENTO in ai_router._riempi_novita(ai_router.NOVITA_E_LIMITI))
token = crediti._UTENTE.set({"username": "p", "piano": "plus"})
chk("…e a chi ha Plus Jack non dice di usarlo", SPENTO in ai_router.situazione_per_jack())
crediti._UTENTE.reset(token)
guida = assistenza.conoscenza()
chk("…Assistenza non lo promette", "il ragionamento profondo da Plus in su" not in guida and "non prometterlo" in guida)
config.ANTHROPIC_API_KEY = "prova"
chk("con la chiave torna da solo, nella guida", piani.ragionamento_profondo_attivo()
    and SPENTO not in ai_router._riempi_novita(ai_router.NOVITA_E_LIMITI))
token = crediti._UTENTE.set({"username": "p", "piano": "plus"})
chk("…per chi scrive", SPENTO not in ai_router.situazione_per_jack())
crediti._UTENTE.reset(token)
chk("…e in Assistenza", "Jack Code e il ragionamento profondo da Plus in su" in assistenza.conoscenza())
config.ANTHROPIC_API_KEY = ""

# ---------------------------------------------------------------- fuori dalla chat normale
t = ai_router.onesta_fuori_chat("Ho mandato la mail a Giulia. Il preventivo è pronto qui sotto con tutti i numeri.",
                                "manda la mail a Giulia")
chk("Team e Tavoli: la mail inventata sparisce", "mandato la mail" not in t and "preventivo" in t, t)
chk("lavori: con l'azione vera la frase resta",
    ai_router.onesta_fuori_chat("Ho mandato la mail a Giulia.", "manda la mail a Giulia", ["posta_scrivi"]) == "Ho mandato la mail a Giulia.")
chk("…e l'identita' giusta", "Llama" not in ai_router.onesta_fuori_chat("Sono Llama, creato da Meta.", ""))
chk("cosa salvare con le risposte fuori dalla chat", ai_router.extra_azioni({"azioni": ["crea_promemoria"], "ricevute": [{"testo": "x"}]})
    == {"azioni": ["crea_promemoria"], "ricevute": [{"testo": "x"}]})
chk("lavori: la sintesi non dice piu' «come se avessi fatto tutto tu»", "come se avessi fatto tutto tu" not in lavori.PROMPT_SINTESI)
chk("Alexa: niente «Fatto.» senza parole", alexa.per_voce("") != "Fatto." and alexa.per_voce("🙂") != "Fatto.")
riga = riassunto_chat._per_il_modello([{"role": "user", "content": "manda la mail a Marco"},
                                       {"role": "assistant", "content": "Fatto! Mail mandata.", "azioni": []}])
chk("il riassunto della chat sa che non c'era nessuna azione", "nessuno strumento usato" in riga, riga)
guida = assistenza.conoscenza()
chk("Assistenza: i limiti veri del Gratis, niente «non dire mai numeri»",
    "messaggi al giorno" in guida and "non dire mai numeri" not in guida, guida[-400:])

print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
