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
chk("il primo modello e' al limite: risponde il secondo", a == "Ciao! Tutto bene." and b == "Ciao! Tutto bene.", (a, b))
chk("e al turno dopo il primo non si richiama", chiesti == ["openai/gpt-oss-120b", "qwen/qwen3.8-27b", "qwen/qwen3.8-27b"], chiesti)
quote_ai.azzera()
voce_veloce._client = None
config.GROQ_API_KEY = ""

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
