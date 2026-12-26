"""Il migliore per ogni campo (22/12/2026, Lorenzo: «fare scegliere a Jack il modello migliore per la cosa che chiedo»).

1. Jack capisce di che campo e' la richiesta (app/campi.py), misurato su messaggi scritti da chi non ha visto le regole.
2. Per ogni campo c'e' una scaletta di AI (app/scelta_ai.py): dati riservati, AI di prova, «Rigenera».
3. Dentro ai_router: risponde la prima che puo'; una piena, lenta o che risponde vuoto lascia il posto alla prossima; dopo
   uno strumento continua la stessa; le 50 risposte al giorno di OpenRouter non si toccano se non servono.
4. La forma della risposta va solo nella copia che parte.
Servizi tutti finti: niente rete, niente quote vere."""
import os
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="", ANTHROPIC_API_KEY="", MISTRAL_API_KEY="",
                  JACK_PERSONALE="", SECRET_KEY="t", SENZA_AI_DI_PROVA="")
sys.path.insert(0, str(RADICE))
import asyncio
import json
import time

import httpx

from app import ai_router as r, campi, config, formato, provider_ai, quote_ai, scelta_ai, smista, storage

smista.ACCESO = False  # qui si contano le chiamate all'AI: quella che decide se cercare ha le sue prove (test_smista.py)

ok = True


def ver(c, m, extra=""):
    global ok
    print(("OK   " if c else "FAIL ") + m, "" if c else str(extra)[:600])
    ok &= bool(c)


# ------------------------------------------------------------------ 1. che cosa vuole chi scrive
tenuta = json.loads((RADICE / "scripts" / "campi" / "campione.json").read_text(encoding="utf-8"))["tenuta"]
esiti = [(x["campo"], *campi.campo(x["testo"])) for x in tenuta["singoli"]]
giusti = sum(a == b for a, b, _ in esiti)
sicuri = [(a, b) for a, b, s in esiti if s == 2]
ver(giusti / len(esiti) >= 0.87, f"messaggi mai visti: {giusti} giusti su {len(esiti)} (senza il significato)")
ver(sum(a == b for a, b in sicuri) / len(sicuri) >= 0.94 and len(sicuri) >= 120, "quando si dice sicuro lo e' davvero", len(sicuri))
seguiti = sum(campi.campo(x["testo"], [x["prima"]])[0] == x["campo"] for x in tenuta["seguiti"])
ver(seguiti / len(tenuta["seguiti"]) >= 0.83, f"i seguiti («rendila piu' corta»): {seguiti} su {len(tenuta['seguiti'])}")
# I messaggi lunghi: chi racconta e poi chiede non ha incollato niente (l'esame del 22/12: ragionamenti trattati da riassunti).
lunghi = [(x, *campi.campo(x["testo"]), bool(campi._dividi(x["testo"])[1])) for x in tenuta["lunghi"]]
giusti = sum(c in (x["campo"], *x["anche"]) for x, c, _, _ in lunghi)
ver(giusti / len(lunghi) >= 0.72, f"messaggi lunghi mai visti: {giusti} giusti su {len(lunghi)} (senza il significato)")
ver(sum(s == 2 and c not in (x["campo"], *x["anche"]) for x, c, s, _ in lunghi) <= 6, "da lunghi, pochi quelli sicuri e sbagliati")
ver(sum(i for x, _, _, i in lunghi if not x["incollato"]) <= 2 and sum(i for x, _, _, i in lunghi if x["incollato"]) >= 19,
    "un racconto non passa per un testo incollato, e un testo incollato si riconosce")
for frase, giusto in (
        ("prendo 1.480 euro netti, di affitto ne pago 520, la rata della macchina è 189 e di spesa vado sui 300 al mese. quanto riesco a mettere da parte in un anno?", campi.CONTI),
        ("mi hanno preso sia a Padova che a Trento per ingegneria. a Padova conosco già gente e ho mia zia, a Trento dicono che si studia meglio e costa meno. tu dove andresti?", campi.DECISIONE),
        ("Il capo mi ha detto che da lunedì non devo più andare, senza niente di scritto. Ho un contratto a tempo indeterminato da quattro anni. può farlo? cosa devo fare subito?", campi.DELICATO),
        ("mercoledì prossimo alle 15:30 ho il colloquio con la maestra di Greta, avvisami un'ora prima e ricordami anche di portare il quaderno di matematica", campi.AZIONE),
        ("Il coinquilino mi ha scritto: oh ma i piatti li lavi tu o devo sempre farlo io?? che gli rispondo senza litigare, che poi viviamo insieme fino a giugno", campi.TESTO),
        ("l'albergo mi ha risposto così: Your reservation has been cancelled due to overbooking, we can offer a similar room in our partner hotel at the same price. che vuol dire?", campi.TRADUZIONE),
        ("mi è arrivata questa dalla banca e non ci capisco niente: Le comunichiamo la modifica unilaterale delle condizioni economiche ai sensi dell'art. 118 TUB, con decorrenza dal 1 marzo; il canone passa da 2 a 4,50 euro.", campi.RIASSUNTO),
        ("My car broke down yesterday: The mechanic wants 800 euros and says it could last another two years. I drive 60 km a day for work. Should I fix it or buy a used one?", campi.DECISIONE)):
    ver(campi.campo(frase)[0] == giusto, f"lungo: «{frase[:60]}…» -> {giusto}", campi.campo(frase))
for frase in ("Tengo una duda: Mi casero quiere subirme el alquiler 200 euros a partir de enero y el contrato dice que solo puede subirlo una vez al año. ¿Puede hacerlo o es ilegal?",
              "Bonjour Jack: Ma fille a de la fièvre depuis hier soir, 38,5, et elle refuse de manger. Je lui ai donné du paracétamol à midi. Est-ce que je dois appeler le médecin ?",
              "Ich habe eine Frage: Mein Vermieter will die Kaution nicht zurückzahlen, obwohl ich vor vier Monaten ausgezogen bin. Was kann ich machen, ohne gleich zum Anwalt zu gehen?",
              "У меня вопрос: Моя мама приезжает в Рим 28 декабря и не говорит по-итальянски. Как ей лучше доехать из аэропорта до вокзала Термини с большим чемоданом?"):
    ver(campi.campo(frase)[0] != campi.RIASSUNTO and not campi._dividi(frase)[1], f"nelle altre lingue: «{frase[:40]}…» non e' un testo incollato", campi.campo(frase))
ver(campi.campo("alle 15:30 vedo Marco")[0] != campi.CONTI and campi.campo("il treno delle 18:45 per Bari c'è ancora?")[0] == campi.ATTUALITA, "un orario non e' un conto")
for frase, prima, giusto in (
        ("ciao!", (), campi.CHIACCHIERA), ("scrivi una mail al capo per le ferie", (), campi.TESTO), ("rendila più corta", ["scrivi una mail al capo"], campi.TESTO),
        ("e in francese?", ["scrivi una mail al capo"], campi.TRADUZIONE), ("ho un dolore al petto quando respiro", (), campi.DELICATO),
        ("mi hanno licenziato a voce, è valido?", (), campi.DELICATO), ("iphone o samsung?", (), campi.DECISIONE), ("come si fa la carbonara", (), campi.PROCEDURA),
        ("il programma di stasera in tv", (), campi.ATTUALITA), ("mi dà ancora errore", ["scrivimi una funzione python che ordina una lista"], campi.CODICE),
        ("ricordami domani alle 9 il dentista", ["idee regalo per mamma"], campi.AZIONE), ("quanto fa il 17,5% di 2389,40 euro?", (), campi.CONTI)):
    ver(campi.campo(frase, list(prima))[0] == giusto, f"«{frase}» -> {giusto}", campi.campo(frase, list(prima)))
for frase, giusto in (("migliora questa foto", campi.AZIONE), ("correggi la foto, è troppo scura", campi.AZIONE), ("mi ritagli la foto?", campi.AZIONE), ("puoi modificare l'immagine?", campi.AZIONE),
                      ("correggi la didascalia della foto", campi.TESTO), ("migliora questa frase per la foto profilo", campi.TESTO)):
    ver(campi.campo(frase)[0] == giusto, f"foto da sistemare o testo: «{frase}» -> {giusto}", campi.campo(frase))
for frase, giusto in (("due stanze: una costa 350 euro, l'altra 420 ma ha il balcone. che faresti?", campi.DECISIONE), ("e tu quale terresti?", campi.DECISIONE), ("Quale compreresti?", campi.DECISIONE),
                      ("rendi formale questa mail: ciao capo", campi.TESTO), ("puoi renderlo professionale? ciao a tutti", campi.TESTO)):
    ver(campi.campo(frase) == (giusto, 2), f"sicuro anche senza il significato: «{frase}» -> {giusto}", campi.campo(frase))
for frase in ("come faccio a migliorare le foto col telefono?", "quale app mi consigli per modificare le foto?", "come si ritaglia una foto con paint", "consigli per migliorare le foto al tramonto"):
    ver(campi.campo(frase)[0] != campi.AZIONE, f"chiede come si fa, non di farlo: «{frase}»", campi.campo(frase))
ver(campi.campo("spiegami meglio la seconda", ["idee per una cena veloce"]) == (campi.IDEE, 1) and campi.campo("rendila più corta", ["scrivi una mail al capo"])[1] == 2,
    "una spiegazione resta nel campo ma senza il suo modulo")
for frase in ("ho comprato un vestito online, è arrivato martedì: quanti giorni ho per renderlo?", "mi è arrivata la raccomandata il 10 dicembre, quanti giorni ho per ritirarla", "entro quando va pagata l'imu",
              "quanto tempo c'è per cambiare idea su un prestito"):
    ver(campi.campo(frase) == (campi.DELICATO, 2), f"quanto tempo c'e' non e' un conto e basta: «{frase}»", campi.campo(frase))

# «Codice» e' un programma solo se lo dice il resto, e senza numeri non c'e' un conto (24/12/2026). Il significato delle parole non deve poterlo cambiare: per questo anche coi vettori a caso.
import random  # noqa: E402
caso = random.Random(7)
a_caso = [[caso.gauss(0, 1) for _ in range(campi._pesi()["significato"]["dim"])] for _ in range(6)]
def mai(frase, campo, prima=(), **k):
    return campo not in {campi.campo(frase, list(prima), vettore=v, **k)[0] for v in (None, *a_caso)}
for frase in ("Il codice mi è scaduto mentre lo scrivevo, che faccio?", "ho perso sia il telefono sia i codici di riserva", "non mi arriva il codice a sei cifre", "quale codice metto sul modulo per non pagare la visita?",
              "il codice che mi avete mandato non è valido", "Il corriere vuole il codice per lasciarmi il pacco", "che cos'è il codice etico che mi fanno firmare in ditta?", "mia zia ha cambiato il codice del suo telefono e non lo sa più",
              "genera un codice sconto per i clienti della mia pizzeria", "mi serve il codice iban di Brambilla", "la cassaforte della stanza non si apre col codice che ho messo io", "codice di sblocco della scheda, dove lo trovo?",
              "gli ho letto il codice del programma di controllo a distanza", "genera i codici per i biglietti della lotteria del circolo", "spiegami il codice sull'etichetta del frigo", "cambia sul cartello il codice del garage da 1234 a 9087",
              "crea un codice sconto per il mio sito", "c'è un errore nel codice della prenotazione dell'albergo", "scrivimi una mail con il codice che ho perso", "codice rosso al pronto soccorso che vuol dire?",
              "mi serve il codice swift della banca", "lo swift per ricevere soldi dalla Svizzera qual è?"):
    ver(mai(frase, campi.CODICE), f"un codice che non e' un programma: «{frase}»", campi.campo(frase))
for frase in ("scrivimi il codice per rinominare tutte le foto di una cartella", "Potresti aggiungere dei commenti al codice?", "cosa fa questo codice?", "il codice python mi dà errore alla riga 4", "ottimizza questo codice, è troppo lento",
              "mi scrivi il codice html di una pagina con due foto?", "mi serve il codice in swift per una app che conta i soldi",
              # Le parole di chi entra, paga o ritira ci sono anche nei programmi: conta che cosa chiede di fare (la prima versione della regola ne perdeva due su tre).
              "scrivimi il codice per controllare se una password è sicura", "fammi il codice per un bot telegram che manda le offerte", "scrivi il codice che genera una password a caso", "mi fai il codice di un negozio online con il carrello?",
              "scrivi il codice per il login con email e password", "aggiungi al codice la conferma della prenotazione", "il mio codice manda la stessa email dieci volte, sistemalo", "voglio il codice di un calcolatore di sconti",
              "puoi migliorare il codice che ordina le spedizioni?", "scusa, il codice che mi hai scritto ieri per la farmacia non parte", "c'è un errore nel codice, il cancello si apre da solo", "cambia il codice dell'abbonamento così avvisa prima della scadenza"):
    ver(campi.campo(frase) == (campi.CODICE, 2), f"un programma: «{frase}»", campi.campo(frase))
ver(campi.campo("e adesso il codice non parte più", ["scrivimi una funzione python che ordina una lista"])[0] == campi.CODICE, "se si parlava di un programma, il codice resta quello")
for frase in ("quanto ci vuole per rientrare nel mio account?", "quanto ci mettono i ceci secchi a cuocere?", "in quanto tempo guarisce una caviglia storta?", "ho 45 anni e parto tra 12 giorni, quanto ci vuole per il passaporto?",
              "salito in autobus senza biglietto, quanto pago?", "quanti metri quadri servono per un soppalco?", "quanto resta fermo il pacco in posta?"):
    ver(mai(frase, campi.CONTI), f"senza numeri non e' un conto: «{frase}»", campi.campo(frase))
for frase in ("quanto ci vuole a finire 300 pagine se ne leggo 20 al giorno?", "quanto ci metto a fare 120 km a 80 all'ora?", "ho undici finestre e per ognuna servono quindici minuti, quanto ci metto a pulirle tutte?",
              "quanto fa il venti per cento di ottanta euro?", "il mio turno va dalle 22:30 alle 6:15, quante ore sono?"):
    ver(campi.campo(frase)[0] == campi.CONTI, f"con i numeri invece si': «{frase}»", campi.campo(frase))
ver(campi.campo("e in tutto quanto spendo?", ["compro 3 magliette da 12 euro e un cappello da 9"])[0] == campi.CONTI and campi.campo("quanto spendo in tutto?", allegato=True)[0] == campi.CONTI and mai("quanto spendo in tutto?", campi.CONTI),
    "i numeri possono essere nel messaggio di prima o in una foto")
for frase, giusto in (("quanti giorni mancano a pasqua", campi.CONTI), ("quanti giorni ho di ferie se lavoro da 4 mesi", campi.CONTI), ("scrivimi un messaggio al fornitore per chiedere entro quando consegna", campi.TESTO)):
    ver(campi.campo(frase)[0] == giusto, f"qui no: «{frase}» -> {giusto}", campi.campo(frase))
ver(campi.campo("") == (campi.CHIACCHIERA, 0) and campi.campo(None, allegato=True)[0] == campi.RIASSUNTO, "messaggio vuoto e solo allegato: nessun errore")
inizio = time.perf_counter()
for x in tenuta["singoli"]:
    campi.campo(x["testo"] + " ")
ver((time.perf_counter() - inizio) / len(tenuta["singoli"]) < 0.02, "capirlo non fa aspettare")
inizio = time.perf_counter()
campi.campo("riassumi: " + "parola a caso, " * 40000)
ver(time.perf_counter() - inizio < 0.6, "un testo enorme non tiene fermo il server", time.perf_counter() - inizio)
inizio = time.perf_counter()
for brutto in ("a" * 100000, "questo " + "b" * 165 + ": " + "parola " * 900, "vado o " * 15000, "Mario Rossi, " * 9000, "come? " * 20000, "l'" * 50000):
    campi.campo(brutto)
ver(time.perf_counter() - inizio < 1.5, "nemmeno i messaggi fatti apposta per metterlo in difficolta'", time.perf_counter() - inizio)
pesi = campi._pesi()
ver(set(pesi) == {"parole", "significato"}, "i pesi imparati dagli esempi ci sono")
riga = list(pesi["significato"]["righe"][campi.CAMPI.index(campi.DELICATO)])
lungo = sum(x * x for x in riga) ** 0.5
ver(campi.campo("mia nonna sta così", vettore=[x / lungo for x in riga])[0] == campi.DELICATO, "col significato si capisce anche senza parole tipiche")
veri, campi._pesi = campi._pesi, lambda: {}
ver(campi.campo("scrivi una mail al capo")[0] == campi.TESTO and campi.campo("ciao")[0] == campi.CHIACCHIERA, "senza il file dei pesi restano le regole")
campi._pesi = veri

# ------------------------------------------------------------------ 2. la scaletta
nomi = lambda passi: list(dict.fromkeys(p.cervello for p in passi))
ver(set(campi.CAMPI) <= set(scelta_ai.CLASSIFICA) and all(n in scelta_ai.CERVELLI for v in (*scelta_ai.CLASSIFICA.values(), scelta_ai.A_FONDO) for n, _ in v),
    "ogni campo ha la sua classifica, con AI che esistono")
ver(all(len({scelta_ai.CERVELLI[n].dove[0][0] for n, _ in v}) >= 2 for c, v in scelta_ai.CLASSIFICA.items() if c != scelta_ai.RILEGGE),  # li' non aspetta nessuno
    "in ogni campo c'e' chi risponde da un altro servizio")
for c in campi.CAMPI:
    passi = scelta_ai.scaletta(c, riservati=True)
    ver(passi and not any(scelta_ai.CERVELLI[p.cervello].addestra for p in passi), f"dati riservati ({c}): solo chi non addestra", nomi(passi))
primi = scelta_ai.scaletta(campi.CODICE)
ver([p.servizio for p in primi].index("openrouter") >= 1 and primi[0].servizio == "nvidia_nim", "OpenRouter (50 risposte al giorno) mai per primo", primi)
ver(nomi(scelta_ai.scaletta(campi.TESTO, evita="ultra"))[-1] == "ultra", "«Rigenera»: chi aveva risposto va in fondo")
ver(nomi(scelta_ai.scaletta(scelta_ai.BOZZE, evita=("oss", "qwen")))[-2:] == ["oss", "qwen"], "chi ha gia' provato a scrivere una bozza va in fondo, nell'ordine in cui ha provato")
ver({nomi(scelta_ai.scaletta(c))[0] for c in (scelta_ai.BOZZE, scelta_ai.APP)} == {"oss"} and nomi(scelta_ai.scaletta(scelta_ai.PAGINE))[0] == "super", "siti e app: ognuno comincia da chi li scrive meglio")
os.environ["SENZA_AI_DI_PROVA"] = "1"
ver(all(not scelta_ai.CERVELLI[p.cervello].di_prova for c in campi.CAMPI for p in scelta_ai.scaletta(c)) and scelta_ai.scaletta(campi.TESTO),
    "SENZA_AI_DI_PROVA=1: fuori le AI che si possono usare solo per provare")
# ...e da nessun'altra strada: riserve, gemello su NVIDIA, modelli di OpenRouter (22/12/2026: valeva solo per la scaletta).
_nim, config.NVIDIA_NIM_API_KEY = config.NVIDIA_NIM_API_KEY, "finta"
ver("nvidia_nim" not in [p.id for p in provider_ai.provider_configurati()], "SENZA_AI_DI_PROVA=1: NVIDIA non fa nemmeno da riserva")
_chiesti, _vero_modello, _or = [], r._chiama_modello, config.OPENROUTER_API_KEY
async def _segna_modello(messages, model, tools):
    _chiesti.append(model)
    raise r.AIRouterError("piena", puo_cambiare_modello=True)
r._chiama_modello, config.OPENROUTER_API_KEY = _segna_modello, "finta"
for _m in (r.MODELLO_GENERICO, r.MODELLO_FORTE, r.MODELLO_VISIONE):
    for _solo in (False, True):
        try:
            asyncio.run(r._chiama_openrouter([{"role": "user", "content": "ciao"}], _m, None, solo=_solo))
        except r.AIRouterError:
            pass
r._chiama_modello, config.OPENROUTER_API_KEY = _vero_modello, _or
ver(_chiesti and not any(m.startswith("nvidia/") for m in _chiesti), "SENZA_AI_DI_PROVA=1: su OpenRouter solo le altre", _chiesti)
os.environ["SENZA_AI_DI_PROVA"] = ""
ver("nvidia_nim" in [p.id for p in provider_ai.provider_configurati()], "senza l'interruttore NVIDIA c'e' come prima")
config.NVIDIA_NIM_API_KEY = _nim
ver(scelta_ai.scaletta(campi.CHIACCHIERA)[0].pensiero == "spento" and scelta_ai.scaletta(campi.CONTI)[0].pensiero == "medio", "un saluto non si pensa, un conto si'")
ver(scelta_ai.scaletta(campi.IDEE, a_fondo=True, pensiero_minimo="alto")[0].pensiero == "alto", "una domanda difficile alza il pensiero")
ver(all(p.pensiero != "medio" for p in scelta_ai.scaletta(campi.CONTI) if p.cervello in ("super", "gemma")), "chi pensando ci mette 14 secondi risponde diretto")
ver(scelta_ai.parametri("groq", "openai/gpt-oss-120b", "spento") == {"reasoning_effort": "low"}
    and scelta_ai.parametri("cloudflare", "@cf/google/gemma-4-26b-a4b-it", "spento") == {"chat_template_kwargs": {"enable_thinking": False}}
    and scelta_ai.parametri("nvidia_nim", "nvidia/nemotron-3-ultra-550b-a55b", "medio") == {}, "a ogni servizio si dice quanto pensare, come vuole lui")
ver(scelta_ai.parametri("cloudflare", "@cf/openai/gpt-oss-120b", "spento").get("max_tokens", 0) >= 4000
    and "max_tokens" not in scelta_ai.parametri("groq", "openai/gpt-oss-120b", "spento"), "su Cloudflare gpt-oss si tagliava dopo 256 token: gli si dice quanto puo' scrivere")
ver(scelta_ai.pensa_al_massimo("nvidia_nim", "nvidia/nemotron-3.5-super-vl-120b-a12b", 700) == {"reasoning_budget": 700}
    and scelta_ai.pensa_al_massimo("nvidia_nim", "nvidia/nemotron-3-ultra-550b-a55b", 700) == {} == scelta_ai.pensa_al_massimo("groq", "openai/gpt-oss-120b", 700), "il tetto al pensiero solo a chi lo capisce")
ver(scelta_ai.pensa_al_massimo("nvidia_nim", "nvidia/nemotron-3.5-lightning-30b-a3b", 400) == {"reasoning_budget": 400}, "e alla piu' piccola, che per una riga pensava due minuti")

# ------------------------------------------------------------------ 3. dentro ai_router
ULTRA, SUPER = "nvidia/nemotron-3-ultra-550b-a55b", "nvidia/nemotron-3.5-super-vl-120b-a12b"
GEMMA, OSS = "@cf/google/gemma-4-26b-a4b-it", "openai/gpt-oss-120b"
chiamate, pieni, vuoti, visti = [], set(), set(), []


def servizio(nome):
    return provider_ai.Provider(id=nome, nome=nome, base_url="http://finto.invalid", chiave=lambda: "x")


def risposta(messages, tools, modello):
    visti.append(messages)
    if modello in vuoti:
        return {"choices": [{"message": {"role": "assistant", "content": ""}}]}
    if tools and not any(m.get("role") == "tool" for m in messages) and "calcolatrice" in str(messages[-1].get("content")):
        return {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
            {"id": "c1", "type": "function", "function": {"name": "calcola", "arguments": '{"espressione": "2+2"}'}}]}}]}
    return {"choices": [{"message": {"role": "assistant", "content": f"Ciao da {modello}"}}]}


async def gemello(provider, messages, model, tools):
    g = r._GEMELLI_NVIDIA.get(model)
    chiamate.append(("nvidia_nim", g, r._PENSIERO.get()))
    return None if g in pieni else risposta(messages, tools, g)


async def openrouter(messages, model, tools):
    chiamate.append(("openrouter", model, r._PENSIERO.get()))
    if "openrouter" in pieni:
        raise r.AIRouterError("troppe richieste", puo_cambiare_modello=True)
    return risposta(messages, tools, model)


async def riserva(provider, messages, model, tools, timeout=120, extra=None):
    chiamate.append((provider.id, model, r._PENSIERO.get()))
    if model in pieni:
        raise httpx.HTTPStatusError("429", request=httpx.Request("POST", "http://x"), response=httpx.Response(429, text="rate limit", request=httpx.Request("POST", "http://x")))
    return risposta(messages, tools, model)


async def modelli(provider):
    return {"groq": ["qwen/qwen3.8-27b", OSS], "cloudflare": ["@cf/qwen/qwen3.8-27b", "@cf/openai/gpt-oss-120b", GEMMA], "nvidia_nim": [ULTRA, SUPER]}[provider.id]


async def nessuno(*a, **k):
    return ""
r._chiama_gemello_nvidia, r._chiama_modello, provider_ai.chiama, provider_ai.modelli_disponibili = gemello, openrouter, riserva, modelli
r._servizi_di_riserva = lambda: [servizio("groq"), servizio("cloudflare"), servizio("nvidia_nim")]
r._soluzione_indipendente = nessuno
config.OPENROUTER_API_KEY = "finta"


def chiedi(frase, history=(), conv=None, **k):
    r._RIPOSA.clear(); quote_ai.azzera(); r._openrouter_fermo_fino = 0
    chiamate.clear(); visti.clear()
    cid = conv or storage.crea_conversazione("scelta", None)["id"]
    return asyncio.run(r.chat_completion(list(history), frase, username="scelta", conv_id_corrente=cid, **k))


e = chiedi("perché il mare è salato?")
ver(chiamate == [("nvidia_nim", ULTRA, "spento")], "domanda normale: la piu' brava, subito, senza passare da OpenRouter", chiamate)
chiedi("mi conviene comprare o affittare casa se resto 4 anni?")
ver(chiamate[0] == ("nvidia_nim", ULTRA, "medio"), "un consiglio: la stessa, ma ci pensa un attimo", chiamate)
pieni.add(ULTRA)
chiedi("ho un dolore al petto quando respiro forte, che faccio?")
ver([c[1] for c in chiamate[:2]] == [ULTRA, SUPER], "salute: se la prima e' piena tocca a Super", chiamate)
async def servizio_fermo(*_a, **_k):
    return ""
r.subito.risposta = servizio_fermo  # il tempo lo direbbe il programma (subito.py): qui si guarda a che AI tocca se il servizio non risponde
chiedi("che tempo fa domani a Milano?")
ver([c[1] for c in chiamate[:2]] == [ULTRA, GEMMA], "meteo: se la prima e' piena tocca a Gemma, che usa bene gli strumenti", chiamate)
pieni.update({SUPER, GEMMA, OSS, "@cf/openai/gpt-oss-120b", "qwen/qwen3.8-27b", "@cf/qwen/qwen3.8-27b"})
e = chiedi("perché il mare è salato?")
ver(e.get("reply", "").startswith("Ciao da nvidia/") and chiamate[-1][0] == "openrouter", "tutte piene: resta OpenRouter, come sempre", chiamate)
pieni.clear()
vuoti.add(ULTRA)
e = chiedi("perché il mare è salato?")
ver(SUPER in e["reply"] and [c[1] for c in chiamate] == [ULTRA, SUPER], "una risposta vuota vale come nessuna risposta: tocca alla prossima", (e["reply"], chiamate))
vuoti.clear()
chiedi("usa la calcolatrice: quanto fa 2+2?")
ver(len(chiamate) == 2 and {c[1] for c in chiamate} == {ULTRA} and {c[0] for c in chiamate} == {"nvidia_nim"},
    "dopo lo strumento continua la stessa AI, dallo stesso servizio (mai le 50 risposte di OpenRouter)", chiamate)
r._RISERVATO.set(False)
e = chiedi("riassumi la mail di Marco", riservata=True)
ver(all(c[1] in (GEMMA, OSS, "@cf/openai/gpt-oss-120b", "qwen/qwen3.8-27b", "@cf/qwen/qwen3.8-27b", "z-ai/glm-5.3:free") for c in chiamate) and e.get("reply"),
    "posta e Team: mai a chi addestra coi testi", chiamate)

# «Rigenera»
cid = storage.crea_conversazione("scelta", None)["id"]
chiedi("scrivi una mail al capo per le ferie", conv=cid)
prima = chiamate[0][1]


async def rifai():
    r.rifai_con_un_altra(cid)
    return await r.chat_completion([], "scrivi una mail al capo per le ferie", username="scelta", conv_id_corrente=cid)
chiamate.clear()
asyncio.run(rifai())
ver(prima == ULTRA and chiamate[0][1] != ULTRA, "«Rigenera»: risponde un'altra AI, non quella che non e' piaciuta", (prima, chiamate))
chiamate.clear()
chiedi("scrivi una mail al capo per le ferie", conv=cid)
ver(chiamate[0][1] == ULTRA, "…solo per quella volta", chiamate)
rotte = (RADICE / "app" / "rotte_chat.py").read_text(encoding="utf-8")
ver("ai_router.rifai_con_un_altra(conv_id)" in rotte, "la rotta della chat lo dice quando l'utente tocca «Rigenera»")



async def oltre_la_soglia():
    r.solo_riserve()
    return await r.chat_completion([], "perché il mare è salato?", username="scelta")
chiamate.clear()
asyncio.run(oltre_la_soglia())
ver(chiamate[0][1] == SUPER, "Gratis oltre i 100 messaggi di oggi: la piu' brava resta a chi ne ha usati pochi", chiamate)

# A voce, sul PC e in Jack Code: come prima (li' contano la prontezza e gli strumenti del PC).
r._SCELTA.set(None)

# ------------------------------------------------------------------ 4. la forma
e = chiedi("mi conviene comprare o affittare casa se resto 4 anni?")
mandato = visti[0][-1]["content"]
ver("COME SCRIVERE LA RISPOSTA" in mandato and "## Quando cambia" in mandato and mandato.startswith("mi conviene comprare"), "accanto alla domanda parte la forma del campo", mandato[:200])
ver("COME SCRIVERE LA RISPOSTA" not in str(visti[0][0]), "le istruzioni di sistema restano uguali")
chiedi("mi conviene comprare o affittare casa? rispondi solo con una parola")
ver("COME SCRIVERE LA RISPOSTA" not in str(visti[0]), "se l'utente vuole un'altra forma, comanda lui")
chiedi("ciao!")
ver("Da 1 a 3 frasi" in str(visti[0][-1]["content"]), "anche un saluto ha la sua forma")


async def servizio_muto():
    r._FORMA.set(("ciao", " [forma]"))
    await r._chiama_muta([{"role": "user", "content": "ciao"}], r.MODELLO_GENERICO, None)
visti.clear()
asyncio.run(servizio_muto())
ver("[forma]" not in str(visti), "titoli e controlli non la ricevono")


async def certo(provider, messages, model, tools):
    return {"choices": [{"message": {"role": "assistant", "content": "Certo! Ecco la spiegazione:\n\n### Perché:\n* uno\n\n* due\n\nFammi sapere se hai domande!"}}]}
r._chiama_gemello_nvidia = certo
e = chiedi("perché il mare è salato?")
ver(e["reply"] == "## Perché\n- uno\n- due", "nella chat si salva gia' in ordine, cosi' l'AI dopo continua uguale", json.dumps(e["reply"], ensure_ascii=False))

# ------------------------------------------------------------------ 5. un servizio in coda non tiene fermo l'utente


class Appeso:
    status_code = 200
    headers = {}

    async def __aenter__(self):
        await asyncio.sleep(30)
        return self

    async def __aexit__(self, *a):
        return False


class Client:
    def __init__(self, *a, **k): pass
    async def __aenter__(self): return self
    async def __aexit__(self, *a): return False
    def stream(self, *a, **k): return Appeso()


async def in_fretta():
    r._FRETTA.set(0.2)
    await r._chiama_openrouter_stream({"model": "x"}, {}, url="https://integrate.api.nvidia.com/v1")
vero = r.httpx.AsyncClient
r.httpx.AsyncClient = Client
inizio = time.perf_counter()
try:
    asyncio.run(in_fretta())
    ver(False, "un servizio muto si lascia")
except r.AIRouterError as exc:
    ver(exc.puo_cambiare_modello and time.perf_counter() - inizio < 5, "un servizio muto si lascia dopo pochi secondi e si passa alla prossima", time.perf_counter() - inizio)
finally:
    r.httpx.AsyncClient = vero
ver(max(scelta_ai.PAZIENZA.values()) <= 6 and max(scelta_ai.ATTESA.values()) <= 45, "attese corte: prima erano 75 secondi")
glm = "z-ai/glm-5.3:free"
r._PENSIERO.set("medio")
ver(r._parametro_pensiero(glm) == {"effort": "low"}, "GLM: poco pensiero (da solo andava al massimo, 44 secondi)")
r._PENSIERO.set("alto")
ver(r._parametro_pensiero(glm) == {"effort": "high"}, "…tanto solo quando serve")



class Numeri:
    """Un servizio che manda i numeri come numeri invece che come testo (Llama su Cloudflare)."""
    status_code, headers = 200, {}
    async def __aenter__(self): return self
    async def __aexit__(self, *a): return False
    async def aiter_lines(self):
        for p in ("Fa ", 0, 12, " euro"):
            yield "data: " + json.dumps({"choices": [{"delta": {"content": p}}]})
Appeso.stream = Client.stream = lambda self, *a, **k: Numeri()
r.httpx.AsyncClient = Client
r._EVENTI.set(None)
testo = asyncio.run(r._chiama_openrouter_stream({"model": "x"}, {}, url="https://api.cloudflare.com/x"))["choices"][0]["message"]["content"]
r.httpx.AsyncClient = vero
ver(testo == "Fa 012 euro", "i numeri mandati come numeri non si perdono", testo)
ver([p.cervello for p in scelta_ai.scaletta(scelta_ai.FOTO)][0] == "gemma" and [p.cervello for p in scelta_ai.scaletta(scelta_ai.SCHERMO)][0] == "super"
    and all(scelta_ai.CERVELLI[n].vede for v in (scelta_ai.CLASSIFICA[scelta_ai.FOTO], scelta_ai.CLASSIFICA[scelta_ai.SCHERMO]) for n, _ in v), "le foto vanno a chi le vede")

# ------------------------------------------------------------------ 6. la gara: chi comincia prima risponde
fermate, schermo = [], []


async def a_velocita(provider, messages, model, tools):
    g = r._GEMELLI_NVIDIA.get(model)
    chiamate.append(("nvidia_nim", g, r._PENSIERO.get()))
    if g in lente:
        try:
            r._evento("testo", "") if False else None
            await asyncio.sleep(20)
        except asyncio.CancelledError:
            fermate.append(g)
            raise
    r._VIVA.get()()
    r._evento("testo", f"Ciao da {g}. ")
    await asyncio.sleep(0.05)
    if g in cade:
        r._evento("reset")
        return None
    r._evento("testo", "Fine.")
    return {"choices": [{"message": {"role": "assistant", "content": f"Ciao da {g}. Fine."}}]}


async def guardata(frase, durata=None):
    """Come nella chat vera, con qualcuno che guarda la risposta mentre arriva."""
    chiamate.clear(); fermate.clear(); schermo.clear()
    r._RIPOSA.clear(); quote_ai.azzera(); r._openrouter_fermo_fino = 0
    r._EVENTI.set(lambda tipo, dato="": schermo.append((tipo, dato)))
    compito = asyncio.create_task(r.chat_completion([], frase, username="scelta"))
    if durata:
        await asyncio.sleep(durata)
        compito.cancel()
        await asyncio.gather(compito, return_exceptions=True)
        await asyncio.sleep(0.05)
        return None
    return await compito
scelta_ai.PAZIENZA = {k: 0.3 for k in scelta_ai.PAZIENZA}
r._chiama_gemello_nvidia = a_velocita
lente, cade = set(), set()
e = asyncio.run(guardata("perché il mare è salato?"))
ver([c[1] for c in chiamate] == [ULTRA] and ULTRA in e["reply"], "la prima parte subito: nessuna gara", chiamate)
lente.add(ULTRA)
inizio = time.perf_counter()
e = asyncio.run(guardata("perché il mare è salato?"))
ver(SUPER in e["reply"] and time.perf_counter() - inizio < 4, "la prima e' lenta: dopo un attimo parte la seconda e risponde lei", (e["reply"], time.perf_counter() - inizio))
ver([d for t, d in schermo if t == "testo"] == [f"Ciao da {SUPER}. ", "Fine."], "a schermo una risposta sola", schermo)
ver(fermate == [ULTRA], "quella lenta si ferma (non consuma per niente)", fermate)
e = asyncio.run(guardata("e come mai le balene ci vivono?"))
ver([c[1] for c in chiamate] == [SUPER], "per qualche minuto quella lenta va in fondo: niente attesa alla domanda dopo", chiamate)
r._LENTE.clear(); lente.clear(); cade.add(ULTRA)
e = asyncio.run(guardata("perché il mare è salato?"))
ver(SUPER in e["reply"] and ("reset", "") in schermo and schermo[-1] == ("testo", "Fine."), "se cade a meta' la riga sparisce e ricomincia la prossima", schermo)
cade.clear(); lente.update({ULTRA, SUPER})
asyncio.run(guardata("perché il mare è salato?", durata=0.9))
ver(set(fermate) == {ULTRA, SUPER}, "«Stop» ferma tutte quelle in gara", fermate)
r._LENTE.clear(); lente.clear()

ver(all(campi.e_un_saluto(f) for f in ("sei un robot?", "ma sei una persona vera?", "sei un robot o una persona", "sei umano")) and not any(campi.e_un_saluto(f) for f in (
    "sei un computer da gaming in vendita a 300 euro?", "un robot aspirapolvere conviene?")), "«sei un robot?» non cerca il robot aspirapolvere nel manuale")
ver(all(campi.e_un_saluto(f) for f in ("bravo", "Bravo Jack!", "ottimo lavoro", "sei un genio", "parli inglese?", "sai il napoletano?", "come ti chiami", "chi sei?", "how are you", "ciao, come stai?")) and not any(campi.e_un_saluto(f) for f in (
    "bravo, adesso fammi il riassunto", "ottimo ristorante a Roma", "sai l'inglese dei verbi modali?", "come va cotta la lonza", "grande guerra", "quanti anni hai per rinnovare la patente")),
    "«bravo» non cerca i bravi di don Abbondio, «parli inglese?» non cerca i verbi modali")
# «Più deciso. mi scuso sempre» e sotto il messaggio: e' un testo da rifare, non una chiacchiera (24/12/2026).
for f in ("più gentile: Marco, mandami i documenti entro oggi", "più deciso. mi scuso sempre\n\nCiao Paolo, scusa se ti disturbo, volevo sapere se hai visto il preventivo.", "troppo lungo, accorcialo: Gentile signora Brambilla, le scrivo per il corso.",
          "meno formale\nBuongiorno Marta, con la presente le comunico che domani non potrò venire.", "lo vorrei più fermo\n\nBuonasera, se riuscisse a passare per la perdita del bagno mi farebbe un favore", "puoi renderlo meno freddo? \nBuongiorno, il corso è annullato. Saluti"):
    ver(campi.campo(f) == (campi.TESTO, 2) and campi.in_altro_tono(f), f"da rifare in un altro tono: {f[:50]!r}", campi.campo(f))
for f in ("più semplice: come si calcola la media ponderata?", "più caldo: Palermo o Catania a gennaio?", "troppo caldo in casa: come abbasso il riscaldamento?", "sistemo il giardino\nche piante metto al sole pieno e quali all'ombra?", "troppo freddo in camera\nla caldaia parte e si spegne dopo due minuti",
          "Sistema solare: caratteristiche dei pianeti dal più vicino al più lontano", "mi sento più calma oggi\nieri invece ho pianto tutto il giorno e non so perché", "", None):
    ver(not campi.in_altro_tono(f), f"parla d'altro: {str(f)[:50]!r}")
# Il comando da solo, sopra o sotto il testo: «dimezzalo» faceva un riassunto, «lo mando così?» pure (24/12/2026).
A_PAOLO = "Ciao Paolo, scusa se ti rompo ancora ma non mi hai ridato i soldi della cena, sono passati due mesi e ogni volta trovi una scusa nuova. Fammi sapere quando passi"
TAVOLO = "Vendo tavolo in legno di noce, sei posti, usato poco e tenuto benissimo. Ha un piccolo graffio su una gamba che si vede appena. Ritiro a mano in zona stazione, prezzo 180 euro"
for che, comandi in (("rifare", ("dimezzalo", "riducilo a metà", "taglialo un po'", "mettilo in bella", "toglimi le ripetizioni", "versione corta", "lo puoi accorciare?", "togli la parte sul graffio", "aggiungi che possono chiamarmi la sera", "in terza persona")),
                     ("correggere", ("correggi", "me lo correggi?", "ci sono errori?", "me lo controlli?", "è scritto giusto?")), ("parere", ("come suona?", "lo mando così?", "è troppo aggressivo?", "posso mandarlo?", "cambieresti qualcosa?")),
                     ("rispondere", ("cosa rispondo?", "come gli rispondo?", "aiutami a rispondere", "mi prepari una risposta?")), ("", ("riassumi", "traduci in inglese", "in tre righe", "di che parla?", "è una truffa?", "mettilo in una tabella"))):
    for f in comandi:
        esce = [campi.sul_suo_testo(q) for corpo in (A_PAOLO, TAVOLO) for q in (f"{f}\n\n{corpo}", f"{corpo}\n\n{f}", f"{f}: {corpo}")]
        ver(set(esce) == {che}, f"da solo, sopra o sotto: {f!r} -> {che or 'niente'}", esce)
ver(campi.sul_suo_testo(f"{A_PAOLO}\n\nva bene così?") == "parere" and campi.campo(f"{A_PAOLO}\n\nva bene così?") == (campi.DOMANDA, 2), "«va bene così?» sotto un messaggio a qualcuno: vuole un parere")
# Un messaggio senza «ciao» ne' «saluti»: lo dicono la firma, o una parola per chiamare e il «tu» (24/12/2026).
for corpo in ("Senti, è un mese che ti cerco e non rispondi mai. Se hai cambiato idea dimmelo e basta, non mi offendo. Paolo", "La rata di condominio la paghiamo tutti, la paghi anche lei. Non lo ripeto più.\nFranco Verdolini",
              "Ascolta, ieri mi hai lasciato al ristorante come uno stupido e non hai nemmeno chiamato, non farlo mai più"):
    for f in ("è troppo duro?", "sono troppo secco?", "va bene così?", "è troppo lungo?"):
        for q in (f"{corpo}\n\n{f}", f"{f}\n\n{corpo}"):
            ver(campi.sul_suo_testo(q) == "parere", f"un messaggio a qualcuno: {f} / {corpo[:30]!r}", campi.sul_suo_testo(q))
for q in ("Senti Jack, ho dimenticato il pane fuori tutta la notte e adesso sembra un sasso, puoi dirmi se si recupera\n\nè troppo duro?", "ho cotto l'arrosto per due ore a 180 gradi e quando lo taglio si sbriciola tutto\n\nè troppo secco?",
          "Ho scelto il materasso più rigido del negozio perché ho mal di schiena e dormo di lato\n\nè troppo duro?",
          "Senti, puoi aiutarmi? Ho fatto il pane in casa e la crosta sembra un sasso, dimmi che cosa ho sbagliato\n\nè troppo duro?", "Senti, ti ricordi il materasso che ti dicevo ieri, l'ho provato stanotte e mi fa male la schiena\n\nè troppo duro?",
          "Ho cotto l'arrosto due ore come diceva la ricetta e quando lo taglio si sbriciola tutto. Aiuto\n\nè troppo secco?"):
    ver(campi.sul_suo_testo(q) == "", f"qui è la cosa, non il messaggio: {q[:40]!r}", campi.sul_suo_testo(q))
for f in ("ho un divano in pelle bianca che si è macchiato di vino rosso, ho provato con il sapone e non va via. come lo sistemo", "ho una tenda troppo lunga, è due metri e ottanta e a me serve di due metri e mezzo perché tocca per terra\npiù corta",
          "troppo freddo\nla caldaia parte e si spegne dopo due minuti, i termosifoni restano tiepidi e in casa ci sono 16 gradi", "Ho comprato una giacca online, è arrivata piccola e il venditore dice che non fa cambi. va bene così?",
          "mia figlia ha 38 di febbre da ieri sera, le ho dato la tachipirina e adesso dorme tranquilla. va bene?", "aggiungi latte e uova alla lista della spesa\ne ricordami di passare in farmacia a prendere lo sciroppo per la bambina prima delle sette",
          "correggi il tiro: ieri mi hai detto che il museo era aperto e invece era chiuso, adesso trovane uno aperto per domani mattina", "ho fatto 12 x 14 e mi viene 168, poi ho diviso per 3 e mi viene 56, alla fine ho aggiunto 9. è giusto?",
          "posso mandarlo indietro?\nho preso un frullatore su internet tre giorni fa, l'ho provato una volta e fa troppo rumore", "scrivi la risposta giusta: quale di questi pianeti è il più grande tra Marte, Giove, Venere e Saturno", "accorcialo", "", None):
    ver(campi.sul_suo_testo(f) == "", f"non e' un comando su un testo: {str(f)[:50]!r}", campi.sul_suo_testo(f))
ver(campi.campo(f"guarda qua\n\n{TAVOLO}")[1] < 2, "un testo con una richiesta che non conosce: niente forma tirata a indovinare", campi.campo(f"guarda qua\n\n{TAVOLO}"))
inizio = time.perf_counter()
for f in ("più corto " * 3000, "a: " * 5000, ("ciao a tutti. " * 1500) + "\naccorcialo", "\n" * 9000 + "va bene?", "me lo puoi " * 2000):
    campi.sul_suo_testo(f), campi.campo(f)
ver(time.perf_counter() - inizio < 1.5, "veloce anche coi testi strani (comandi)", round(time.perf_counter() - inizio, 2))
# «Che gli scrivo?» vuole un testo; «quello che scrivo», «il commerciale che risponde» no: usciva una lettera da copiare (24/12/2026).
for f in ("chi può leggere quello che scrivo a Jack?", "i messaggi che ti scrivo li conservi?", "le parole che scrivo escono tutte maiuscole", "il commerciale che risponde al telefono è maleducato",
          "ho trovato nel diario di mia sorella che scrive di volersi fare del male", "ogni cosa che scrivo sul telefono sparisce", "posso ritirare l'offerta prima che rispondano?"):
    ver(campi.campo(f) not in ((campi.TESTO, 1), (campi.TESTO, 2)), f"non chiede un testo: «{f}»", campi.campo(f))
for f in ("che gli rispondo?", "ma che scrivo a mia suocera?", "non so che scrivere sul biglietto", "mi ha chiesto scusa, che le rispondo", "aiuto che gli scrivo", "cosa scrivo nel biglietto di auguri?",
          "che cosa rispondo a chi mi chiede uno sconto?", "e adesso che ti rispondo a uno così?", "che posso scrivere a un amico che sta male?"):
    ver(campi.campo(f)[0] == campi.TESTO and campi.campo(f)[1] >= 1, f"chiede un testo: «{f}»", campi.campo(f))
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
