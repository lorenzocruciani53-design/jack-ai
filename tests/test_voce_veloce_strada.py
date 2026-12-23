"""Voce veloce (22/12): la scorciatoia che fa rispondere Jack a voce in un attimo non deve scattare sulle parole d'azione
dentro le parole normali («fotosintesi», «insegnami», «in generale», «domanda», «risposta»…), che mandavano sulla strada
lenta una frase su due; ma ogni richiesta d'azione o di notizie fresche deve continuare ad andarci (se no Jack
direbbe «fatto» senza aver fatto niente). Niente rete."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", MISTRAL_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", AMMINISTRATORI="")
import sys
sys.path.insert(0, str(RADICE))

from app import voce_veloce

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


# Frasi di tutti i giorni: le dice la voce veloce.
VELOCI = """Spiegami la fotosintesi
Insegnami a fare la pizza
In generale come stai?
Ultimamente sono stanco
Sei creativo?
Come si cucina un filetto?
Parlami di Salvador Dalì
Cos'è una reazione chimica?
Dimmi il risultato di 15 per 3
Facciamo una pausa
Come fa un aereo a volare?
Come funziona un telefono?
Mi scrivi una poesia sul mare?
Scrivimi una storia di draghi
Raccontami una storia
Che ore sono?
Quanto fa 7 per 8?
Raccontami una barzelletta
Ho una domanda per te
Posso farti una domanda?
Qual è la risposta giusta?
Sono un giornalista
Che giorno della settimana è il 3 aprile 2027?
Ciao Jack, come stai?
Grazie mille
Mi aiuti a scegliere un nome per il mio cane?
Cosa ne pensi dell'amicizia?
Dammi un consiglio per dormire meglio
Traduci buongiorno in inglese
Come si dice gatto in spagnolo?
Che differenza c'è tra un virus e un batterio?
Parliamo di filosofia
Sei simpatico
Mi sento triste oggi
Qual è la capitale dell'Australia?
Quanti anni ha la Terra?
Fammi un esempio di metafora
Come si calcola l'area di un cerchio?
Sono un pianista
Il mio colore preferito è il blu
Cosa posso cucinare con uova e zucchine?
Spiegami come funziona la fotosintesi clorofilliana
Che cos'è un fotone?
Qual è la generazione più giovane?
Dimmi una curiosità sugli animali
Aiutami a ripassare la storia romana
Buonanotte Jack
Mi fai ridere
È una proposta interessante
Perché il cielo è blu?
Come si chiama la capitale della Francia?
Sono stanco morto
Mi racconti qualcosa di bello?
Mi spieghi le equazioni di secondo grado?
Che cos'è la generosità?
Il turista e il realista
Ho visto un mandarino""".splitlines()

# Azioni, ricordi e notizie fresche: servono gli strumenti, quindi la strada lenta.
LENTE = """Ricordami di comprare il latte domani
Mettimi un promemoria alle 8
Svegliami alle 7
Segnati che lunedì ho il dentista
Segnamelo in agenda
Salvami questo numero
Salva questa nota
Cerca su internet il nuovo iPhone
Cercami un ristorante
Ultime notizie dall'Italia
Che tempo fa domani a Roma?
Piove a Milano?
Quanto costa un biglietto per Parigi?
Quanto vale un bitcoin oggi?
Come vanno le azioni di Apple?
Risultati delle elezioni americane
Com'è finita la partita della Roma?
A che ora apre il supermercato?
A che ora chiude la farmacia?
Crea un'immagine di un gatto
Creami un logo
Genera una foto di un tramonto
Generami delle immagini di montagne
Disegnami un cane
Fammi un video
Apri WhatsApp
Aprimi Chrome
Chiudi Spotify
Spegni il computer
Alza il volume
Manda un messaggio a Marco
Mandagli una mail
Invia la foto a Giulia
Scrivi a Marco che arrivo tardi
Scrivi un messaggio su WhatsApp a mia madre
Scrivigli che va bene
Elimina l'ultimo promemoria
Cancella la sveglia
Metti una canzone dei Coldplay
Metti in pausa
Pausa
Riproduci la mia playlist
Controlla la mia posta
Cosa ho in calendario domani?
Aggiungi un evento venerdì
Aggiungi il latte alla lista della spesa
Chiamami tra 2 minuti
Chiamami tra due minuti e dimmi ciao
Qual è il numero di telefono di Marco?
Cerca un volo per Londra
Trovami un hotel a Firenze
Apri YouTube
Prenota un tavolo per due
Di cosa abbiamo parlato ieri?
Ti ricordi cosa ti ho detto?
Annota questa idea
Fai una ricerca sui panda
Imposta una sveglia alle 6
Scrivimi una mail per il capo
Mandami il file
Apri la cartella documenti
Ho una riunione domani?
Dimmi l'ultima notizia
Accendi la luce
Fammi una foto
Che temperatura c'è fuori?
Spostami l'appuntamento
Leggi la mia ultima mail
Ricerca su Google le pizzerie aperte
Mandale un sms
Scrivi su Telegram a Luca
Telefona a mia madre
Salva il documento
Ultimo risultato della Juventus
Qual è il prezzo della benzina?
Quanto è aperto il museo?
Mi segni il compleanno di Anna?
Apri il file della tesi
Che risultati ha fatto l'Inter?
Ricordati che sono allergico
Dimentica quello che ti ho detto
Scrivi una nota
Metti la musica
Alza la luminosità""".splitlines()

lente_per_sbaglio = [f for f in VELOCI if voce_veloce.serve_strumento(f)]
chk(f"{len(VELOCI)} frasi normali: risponde la voce veloce", not lente_per_sbaglio, lente_per_sbaglio)
veloci_per_sbaglio = [f for f in LENTE if not voce_veloce.serve_strumento(f)]
chk(f"{len(LENTE)} richieste d'azione o di notizie: strada lenta, con gli strumenti", not veloci_per_sbaglio, veloci_per_sbaglio)
chk("niente messaggio: niente strumenti", not voce_veloce.serve_strumento("") and not voce_veloce.serve_strumento(None))

# Tanti ricordi: a voce restano lo stesso nome, tono, lingua e piano (sono le ultime righe delle istruzioni).
ricordi = "\n\nCose che sai su questo utente da conversazioni precedenti:\n" + "\n".join(
    f"- ricordo numero {i}: gli piace la cucina giapponese e il ciclismo" for i in range(80))
coda = ("\n\nChiamalo Dottore e dagli del Lei.\nRispondi sempre in inglese.\n\nCHI TI SCRIVE: piano Plus. "
        "Non parlarne se non serve.")
corto = voce_veloce._contesto_per_voce(ricordi + coda)
chk("tanti ricordi: le istruzioni per la voce restano corte", len(corto) <= 3000, len(corto))
chk("ma nome, tono, lingua e piano ci sono ancora",
    "Dottore" in corto and "Lei" in corto and "inglese" in corto and "piano Plus" in corto, corto[-300:])
chk("e anche l'inizio, con i primi ricordi", corto.startswith("\n\nCose che sai") and "ricordo numero 0:" in corto)
chk("nessuna riga tagliata a meta'", all(r.startswith(("- ricordo", "Cose", "Chiamalo", "Rispondi", "CHI", "…")) or not r
                                       for r in corto.split("\n")), [r for r in corto.split("\n") if r][:3])
chk("poche righe: tutto com'era", voce_veloce._contesto_per_voce(coda) == coda)

# Un modello con la quota finita non si richiama a ogni frase: la seconda volta si va subito al successivo.
import asyncio  # noqa: E402

import httpx  # noqa: E402

from app import config, quote_ai  # noqa: E402

config.GROQ_API_KEY = "chiave-finta"
quote_ai.azzera()
chiesti = []
def groq_finto(r):
    modello = __import__("json").loads(r.content)["model"]
    chiesti.append(modello)
    if "gpt-oss" in modello:
        return httpx.Response(429, headers={"retry-after": "120"}, json={"error": {"message": "Rate limit reached"}})
    return httpx.Response(200, text='data: {"choices":[{"delta":{"content":"Ciao! Tutto bene."}}]}\n\ndata: [DONE]\n\n')
async def due_turni():
    voce_veloce._client = httpx.AsyncClient(transport=httpx.MockTransport(groq_finto))
    detti = []
    a = await voce_veloce.rispondi([], "Come stai?", "", detti.append)
    b = await voce_veloce.rispondi([], "Come stai?", "", detti.append)
    return a, b
a, b = asyncio.run(due_turni())
chk("il primo modello e' al limite: risponde il prossimo", a == "Ciao! Tutto bene." and b == "Ciao! Tutto bene.", (a, b))
chk("e al turno dopo il primo non si richiama", chiesti == ["openai/gpt-oss-120b", "qwen/qwen3.8-27b", "qwen/qwen3.8-27b"], chiesti)

# Alle domande vere risponde prima chi ne sa di piu', alle chiacchiere chi parte subito; coi dati riservati mai chi addestra coi testi (23/12/2026).
def chi_risponde(guasto="", **k):
    provati = []
    def finto(r):
        corpo = __import__("json").loads(r.content)
        provati.append((r.url.host.split(".")[1], corpo["model"].split("/")[-1][:8], corpo.get("chat_template_kwargs")))
        if guasto == "lento" and "nvidia" in r.url.host:
            raise httpx.ReadTimeout("in coda", request=r)
        testo = guasto if guasto.startswith("[") else "Va bene."
        return httpx.Response(200, text='data: {"choices":[{"delta":{"content":"' + testo + '"}}]}\n\ndata: [DONE]\n\n')
    async def giro():
        voce_veloce._client = httpx.AsyncClient(transport=httpx.MockTransport(finto))
        return await voce_veloce.rispondi([], "Che vuol dire avere la testa fra le nuvole?", "", dette.append, **k)
    dette = []
    quote_ai.azzera()
    return asyncio.run(giro()), provati, dette
config.NVIDIA_NIM_API_KEY = "chiave-finta"
r, provati, _ = chi_risponde()
chk("una domanda vera va a chi ne sa di piu', senza farlo pensare", r == "Va bene." and provati == [("api", "nemotron", {"enable_thinking": False})], provati)
chk("le chiacchiere a chi parte subito", chi_risponde(chiacchiera=True)[1][0][1] == "gpt-oss-")
r, provati, _ = chi_risponde(guasto="lento")
chk("se e' in coda tocca subito al prossimo", r == "Va bene." and [p[1] for p in provati] == ["nemotron", "gpt-oss-"], provati)
chk("e per qualche minuto non lo si aspetta piu' a ogni frase", [p[1] for p in chi_risponde()[1]] == ["gpt-oss-"])
voce_veloce.LENTE.clear()
# L'attesa vera, col servizio che non risponde, e la pausa a meta' frase: quella si aspetta, se no la risposta restava mozza (24/12/2026).
def lento_davvero(prima, a_meta):
    partite = []
    async def righe():
        yield 'data: {"choices":[{"delta":{"content":"Sei mesi, "}}]}\n\n'.encode()
        await asyncio.sleep(a_meta)
        yield 'data: {"choices":[{"delta":{"content":"ma con giusta causa prima."}}]}\n\ndata: [DONE]\n\n'.encode()
    async def finto(r):
        partite.append(r.url.host.split(".")[1])
        if "nvidia" not in r.url.host:
            return httpx.Response(200, text='data: {"choices":[{"delta":{"content":"Va bene."}}]}\n\ndata: [DONE]\n\n')
        await asyncio.sleep(prima)
        return httpx.Response(200, content=righe())
    async def giro():
        voce_veloce._client = httpx.AsyncClient(transport=httpx.MockTransport(finto))
        return await voce_veloce.rispondi([], "Quanto preavviso serve?", "", lambda x: None)
    quote_ai.azzera(); voce_veloce.LENTE.clear()
    return asyncio.run(giro()), partite
di_prima, voce_veloce._PRIMA_PAROLA = voce_veloce._PRIMA_PAROLA, {"nvidia_nim": 0.15}
r, partite = lento_davvero(prima=3, a_meta=0)
chk("non comincia: tocca a un altro, e resta segnato", r == "Va bene." and len(partite) == 2 and len(voce_veloce.LENTE) == 1, (r, partite))
r, partite = lento_davvero(prima=0, a_meta=0.4)
chk("una pausa a meta' frase si aspetta", r == "Sei mesi, ma con giusta causa prima." and len(partite) == 1 and not voce_veloce.LENTE, (r, partite))
voce_veloce._PRIMA_PAROLA = di_prima
voce_veloce.LENTE.clear()
chk("«preavviso» non e' un avviso da dare", not voce_veloce.serve_strumento("Quanto preavviso devo dare?") and voce_veloce.serve_strumento("avvisami alle otto"))
chk("coi dati riservati mai chi addestra coi testi", all(p[1] != "nemotron" for p in chi_risponde(riservati=True)[1]))
r, provati, dette = chi_risponde(guasto="[Jewels_1]")
chk("un segnale scritto male non si dice: si passa alla strada normale", r is None and dette == [], (r, dette))
config.NVIDIA_NIM_API_KEY = ""
quote_ai.azzera()

# A voce Jack si ricorda anche di quello che gli si e' detto prima degli ultimi otto messaggi (22/12/2026).
from app import riassunto_chat  # noqa: E402

mandati = []
def groq_ascolta(r):
    mandati.append(__import__("json").loads(r.content)["messages"])
    return httpx.Response(200, text='data: {"choices":[{"delta":{"content":"Certo."}}]}\n\ndata: [DONE]\n\n')
def a_voce(storia, detto, contesto="", **k):
    mandati.clear()
    async def giro():
        voce_veloce._client = httpx.AsyncClient(transport=httpx.MockTransport(groq_ascolta))
        return await voce_veloce.rispondi(storia, detto, contesto, lambda x: None, **k)
    asyncio.run(giro())
    return mandati[0]
def u(x): return {"role": "user", "content": x}
def j(x): return {"role": "assistant", "content": x}
quote_ai.azzera()
favola = "C'era una volta un drago. " * 90 + "E il drago apri' la porta della grotta."
storia = [u("mi chiamo Anna e sono celiaca"), j("Piacere, Anna!"), u("ok"), j("Dimmi."), u("vivo a Frascati"), j("Bella!"), u("sì"), j("Bene."),
          u("che facciamo?"), j("Una passeggiata."), u("e poi?"), j("Un caffe'."), u("raccontami una favola"), j("Quale?"), u("quella del drago"), j(favola)]
m = a_voce(storia, "continua")
chk("a voce ricorda nome e citta' detti all'inizio", "«mi chiamo Anna e sono celiaca» «vivo a Frascati»" in m[0]["content"], m[0]["content"][-400:])
chk("«ok» e «sì» da soli non occupano posto", "«ok»" not in m[0]["content"] and "«sì»" not in m[0]["content"])
chk("gli ultimi otto messaggi e la domanda, nell'ordine", [x["role"] for x in m[1:]] == ["user", "assistant"] * 4 + ["user"] and m[1]["content"] == "che facciamo?"
    and m[-1]["content"] == "continua", [x["content"][:20] for x in m])
chk("«continua»: vede dov'era arrivata la favola", m[-2]["content"].endswith("apri' la porta della grotta.") and "[…]" in m[-2]["content"] and len(m[-2]["content"]) <= 1210, len(m[-2]["content"]))
m = a_voce([u(f"{i} mi piace " + "molto " * 40) for i in range(60)], "ciao")
prima = m[0]["content"].split("PRIMA, IN QUESTA CONVERSAZIONE", 1)[1]
chk("anche dopo un'ora di chiacchiere resta corto, e tiene le frasi piu' vicine", len(prima) < 900 and "«51 mi piace" in prima and "«0 mi piace" not in prima, prima)
m = a_voce([u("guarda ![cane.jpg](https://esempio.it/foto/" + "x" * 300 + "?token=segreto) si chiama Birba"), u("![](https://esempio.it/a.png)"),
            u("https://esempio.it/" + "y" * 200)] + storia[-8:], "ciao")
chk("di un allegato resta il nome, non l'indirizzo", "L'utente ha detto: «guarda cane.jpg si chiama Birba»\n" in m[0]["content"] and "esempio.it" not in m[0]["content"], m[0]["content"][-300:])
chk("conversazione appena cominciata: niente in piu'", "PRIMA, IN QUESTA" not in a_voce(storia[:4], "ciao")[0]["content"])
r = riassunto_chat.testo([u("ciao")] * 20, {"copre": 20, "ai_fino": 20, "testo": "Anna cerca un ristorante senza glutine a Frascati."}, breve=True)
m = a_voce(storia[-4:], "ciao", riassunto=r)
chk("nelle chat lunghe arriva il riassunto, senza le spiegazioni", "Com'e' cominciata: Anna cerca un ristorante senza glutine a Frascati." in m[0]["content"]
    and "non li vedi piu'" not in m[0]["content"], m[0]["content"][-300:])
m = a_voce(storia, "ciao", contesto=coda)
chk("l'ora, il piano e il tono ci sono come prima", m[0]["content"].startswith(voce_veloce.ISTRUZIONI + "\nAdesso: ") and "piano Plus" in m[0]["content"] and "Lei" in m[0]["content"])

quote_ai.azzera()
voce_veloce._client = None
config.GROQ_API_KEY = ""

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
