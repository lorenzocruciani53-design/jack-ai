"""Un ordine a Jack («manda una mail a Marco») o una domanda con lo stesso verbo («chi paga?», «il capo non mi paga», «come si registra»): alle domande
servono il manuale e il web (verita.ordina, 24/12/2026). Frasi inventate, niente rete. Uso: python tests/test_ordini.py"""
import asyncio
import os
import sys
import time
from pathlib import Path

os.environ.update(SECRET_KEY="k", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", OPENROUTER_API_KEY="", GROQ_API_KEY="g", NVIDIA_NIM_API_KEY="n", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  MISTRAL_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="", BRAVE_API_KEY="", AMMINISTRATORI="", SITE_URL="", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", SENZA_AI_DI_PROVA="")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import ai_router as R, manuale, verita  # noqa: E402

manuale.date = type("QuelGiorno", (manuale.date,), {"today": classmethod(lambda c: c(2026, 12, 25))})   # le schede hanno una scadenza: qui si prova con quelle di oggi

male = []


def ver(cosa, bene, *altro):
    if not bene:
        male.append(cosa)
        print("NO ", cosa, *altro)


for f in """manda una mail a Marco
mandala anche a Luca
scrivi a Marco che arrivo tardi
mi mandi la foto del gatto?
puoi prenotare un tavolo per stasera?
domani alle 8 ricordami di pagare la bolletta
aggiungi il latte alla lista della spesa
ok manda
sì, manda
sì manda pure
cancella la chat di ieri
imposta la sveglia alle 7
programma un promemoria per lunedì
crea un file excel con le spese
fammi un pdf con questi dati
metti un timer di dieci minuti
salva questa foto nella memoria
per domani prepara una scaletta in word
con questi dati crea una tabella in excel
jack chiama Marco
ricordati che sono allergico alle noci
segnati che lunedì ho il dentista
me lo mandi per mail?
rispondi a Paolo che va bene
spedisci il messaggio
poi sposta l'appuntamento a venerdì
togli il promemoria di domani
disegnami un gatto
genera un'immagine di un tramonto
vorrei che scrivessi una mail al capo
fai un promemoria per la bolletta
registra che ho bevuto due litri d'acqua
quando arrivo a casa ricordami il pane
avvisami quando piove
paga la bolletta della luce
comprami il biglietto del treno
rinomina il file in relazione
su whatsapp scrivi a Marco che faccio tardi
e mandagli anche il pdf
fallo adesso
condividi la nota con Marta
sì manda pure
cancelli tutte le chat di ieri?
mandi una mail a Marco?
ok, sposti l'appuntamento a venerdì?
segnalo tra le mie cose""".split("\n"):
    ver(f"un ordine: «{f}»", verita.ordina(f))
for f in """chi paga la caldaia che si rompe, il proprietario o l'inquilino
il mio capo non mi paga lo stipendio da due mesi
mio marito non mi paga gli alimenti da tre mesi
l'assicurazione paga se mi rigano la macchina?
come si registra un contratto di affitto
la scuola pubblica è gratuita?
i concorsi pubblici hanno un limite di età?
che imposta si paga sulla prima casa
imposta di registro sulla prima casa quanto è
i farmaci generici sono uguali agli altri?
quante pagine deve avere la tesi?
in generale quanto costa un dentista?
il segnale del wifi è debole
quali programmi servono per montare un video
programma gratis per modificare i pdf
le chiamate non mi arrivano
ho delle scarpe comprate online che mi stanno strette
chi mi chiama con questo prefisso?
il telefono non si carica
a chi segnalo una buca?
il mio orologio segna l'ora sbagliata
la busta paga è sbagliata
quanto si paga di bollo
se non pago la multa cosa succede
chi chiama il medico se sto male di notte?
mi avvisa la banca se il conto va in rosso?
il comune mi manda le cartelle vecchie
gli acquisti online si possono restituire?
gli ordini di Zalando quanto ci mettono?
ho disegni di mia figlia ovunque, come li conservo?
segni di un infarto nelle donne
le password salvate in Chrome dove sono
il frigo segna 8 gradi, è normale?
a chi la segnalo una perdita d'acqua in strada?
ordini di Zalando non arrivati, che faccio?
acquisti sotto i 150 euro: si paga la dogana?""".split("\n"):
    ver(f"una domanda: «{f}»", not verita.ordina(f))
ver("cose che non sono testo", not any(verita.ordina(x) for x in (None, "", 3, [])))

da = time.perf_counter()
for x in ("manda " * 500, "la casa " * 400, "il " + "x " * 1500 + "paga", "mi " * 1000, "pubblica " * 300, "devi " * 600, "a" * 4000):
    verita.ordina(x)
ver("veloce anche coi testi strani", time.perf_counter() - da < 1, round(time.perf_counter() - da, 2))

# Dentro una chat, con un'AI finta: alla domanda arriva la scheda del manuale, all'ordine no.
viste = []


async def finta(messages, model, tools=None, **_):
    viste.append(messages)
    return {"choices": [{"message": {"role": "assistant", "content": "Va bene."}}]}


async def svelta(*a, **k):
    return ""


R._chiama_con_riserve, R._una_riga = finta, svelta
for f, scheda in (("il mio capo non mi paga lo stipendio da due mesi", "Stipendio in ritardo o non pagato"), ("l'inquilino non paga l'affitto da quattro mesi, che faccio?", "Affitto non pagato"), ("manda una mail al mio capo: sono malato", "")):
    viste.clear()
    asyncio.run(R.chat_completion([], f, username=""))
    detto = str(viste[0][-1]["content"]) if viste else ""
    ver(f"in chat: «{f}»", viste and (scheda in detto if scheda else "Dal manuale di Jack" not in detto), detto[-300:])

print("tutto ok" if not male else f"{len(male)} cose da sistemare")
sys.exit(bool(male))
