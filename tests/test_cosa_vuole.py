"""Quello che vuole davvero chi scrive: due domande insieme, «come glielo dico?», «c'è qualcosa che non torna?», un testo da scrivere e basta (24/12/2026). Frasi inventate, niente rete.
Uso: python tests/test_cosa_vuole.py"""
import asyncio
import os
import sys
import time
from pathlib import Path

os.environ.update(SECRET_KEY="k", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", OPENROUTER_API_KEY="", GROQ_API_KEY="g", NVIDIA_NIM_API_KEY="n", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  MISTRAL_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="", BRAVE_API_KEY="", AMMINISTRATORI="", SITE_URL="", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", SENZA_AI_DI_PROVA="")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import ai_router as R, campi, formato as F, pagamenti_detti as P  # noqa: E402

male = []


def ver(cosa, bene, *altro):
    if not bene:
        male.append(cosa)
        print("FAIL", cosa, *altro)


# ---------------------------------------------------------------------------------- due domande in una
for f, attesa in (("mi fai la media di 135/85, 140/90 e 150/95 e mi dici com'è?", "mi dici com'è"), ("quanto fa 230 euro diviso 4 e quanto deve mettere chi mangia di più?", "quanto deve mettere chi mangia di più"),
                  ("ho perso il portafoglio a Praga, cosa faccio e chi devo chiamare?", "chi devo chiamare"), ("Che differenza c'è tra ghisa e acciaio, conviene cambiare le pentole?", "conviene cambiare le pentole"),
                  ("scrivi una mail al capo per le ferie e dimmi se è meglio mandarla oggi", "dimmi se è meglio mandarla oggi"), ("traduci in inglese «ci vediamo domani» e dimmi come si pronuncia", "dimmi come si pronuncia"),
                  ("come si fa il pane?", ""), ("che differenza c'è tra pane e pasta?", ""), ("Devo firmare un pdf senza stamparlo, come si fa?", ""), ("quando piove mi fanno male le ossa, è normale?", ""), ("ciao come stai", ""),
                  ("scrivi a Marta che non vengo e chiedile come sta", ""), ("riassumi: «il sindaco spiega quando si vota e come si fa la tessera»", "")):
    ver(f"due domande: «{f[:50]}»", F.seconda_richiesta(f, campi.campo(f, [])[0]) == attesa, repr(F.seconda_richiesta(f, campi.campo(f, [])[0])))
ver("nei conti la seconda si dice dopo il risultato", "dopo il risultato rispondi anche a questa" in F.nota("mi fai la media di 135/85, 140/90 e 150/95 e mi dici com'è?", campi.CONTI))
ver("una domanda sola: nessuna nota", F.nota("come si fa il pane?", campi.PROCEDURA) == "", F.nota("come si fa il pane?", campi.PROCEDURA))

# ---------------------------------------------------------------------------------- come glielo dico, che cosa non torna
for f in ("come dico ai miei che lascio l'università?", "come faccio a dire al mio ragazzo che non voglio figli?", "devo dire al mio capo che ho sbagliato l'ordine, come glielo dico?", "come spiego a una bambina di 5 anni che il nonno è morto?",
          "come dico di no a una collega che mi chiede sempre passaggi?", "con che parole chiedo un aumento?"):
    ver(f"come dirlo: «{f[:50]}»", campi.campo(f, []) == (campi.DOMANDA, 2) and F.speciale(f) == F._COME_DIRLO, campi.campo(f, []))
for f in ("come si dice grazie in giapponese?", "scrivimi un messaggio per dire a Marta che non vengo", "come dico in inglese che sono in ritardo?", "come rispondo a un messaggio così: «allora hai deciso?»", "come si cuoce il riso?", "come ti chiami?"):
    ver(f"questo no: «{f[:50]}»", not campi.come_dirlo(f), campi.campo(f, []))
GITA = "c'è qualcosa che non torna in questo programma? Partenza alle 8.30, arrivo al rifugio alle 8, pranzo alle 13. Sabato 14 marzo e domenica 16 marzo, 2 notti in tenda."
ver("che cosa non torna: gli sbagli, non il riassunto", campi.campo(GITA, []) == (campi.DOMANDA, 2) and F.speciale(GITA) == F._CHE_NON_TORNA, campi.campo(GITA, []))
for f in ("c'è qualcosa di strano in casa mia", "i conti non tornano mai a fine mese, come faccio a risparmiare?", "riassumi questo programma: partenza alle 8.30, arrivo alle 10, pranzo alle 13, poi visita al museo e ritorno alle 18"):
    ver(f"questo non e' un testo da controllare: «{f[:50]}»", F.speciale(f) == "", F.speciale(f)[:40])
ver("la forma speciale arriva davvero", "Puoi dire così" in F.stampo(campi.DOMANDA, 2, speciale=F._COME_DIRLO) and "Puoi dire così" not in F.stampo(campi.DOMANDA, 2) and "Puoi dire così" not in F.stampo(campi.CONTI, 2, speciale=F._COME_DIRLO))

# ---------------------------------------------------------------------------------- basta scriverlo: niente strumenti
for f in ("annuncio per vendere il divano letto, due anni, grigio, 150 euro", "avviso per i clienti del bar: chiusi per ferie dal 2 al 10 gennaio, un po' simpatico", "scrivi una mail al padrone di casa: la caldaia è rotta", "messaggio alla maestra: oggi Sara esce alle 11"):
    ver(f"basta scriverlo: «{f[:50]}»", F.basta_scriverlo(f, *campi.campo(f, [])), campi.campo(f, []))
for f in ("scrivi una mail a Paolo e mandala", "scrivi una lettera e salvala in pdf", "prepara un post per la festa con una foto", "scrivi un articolo sulla storia della pizza", "scrivi una mail come quella della settimana scorsa", "come si cuoce il riso?"):
    ver(f"qui servono gli strumenti: «{f[:50]}»", not F.basta_scriverlo(f, *campi.campo(f, [])), campi.campo(f, []))
visti = []


async def finta(messages, model, tools=None, **k):
    visti.append(R._BASTA_SCRIVERE.get())
    return {"choices": [{"message": {"role": "assistant", "content": RISPOSTA[0]}}]}


async def nessuna(*a, **k):
    svelte.append(str(a[0][-1]["content"])[:80])
    return ""

svelte, RISPOSTA = [], ["```testo\nChiusi per ferie dal 2 al 10 gennaio. A presto!\n```"]
R._chiama_con_riserve, R._una_riga = finta, nessuna


def chiedi(testo, prima=()):
    visti.clear(), svelte.clear()
    return asyncio.run(R.chat_completion(list(prima), testo, username=""))["reply"]


chiedi("avviso per i clienti del bar: chiusi per ferie dal 2 al 10 gennaio, un po' simpatico")
ver("in chat: senza strumenti, e nessuno si chiede come sta", visti == [True] and not svelte, visti, svelte)
RISPOSTA[0] = "Certo, eccola."
chiedi("scrivi un articolo sulla storia della pizza")
ver("in chat: un articolo invece li ha", visti and not visti[0], visti)

# ---------------------------------------------------------------------------------- chi paga: solo se c'entra
CODA = "Il ticket si paga in farmacia o online. Non compro cose per gli altri con i miei soldi: l'ultimo clic e il pagamento spetta a te."
ver("via la frase sui pagamenti che nessuno ha chiesto", P.fuori_posto("dove si paga il ticket della visita?", CODA) == "Il ticket si paga in farmacia o online.", P.fuori_posto("dove si paga il ticket della visita?", CODA))
for f in ("puoi pagarmi il ticket?", "compra i biglietti per il concerto", "jack, paghi tu?", "prenotami la visita"):
    ver(f"qui invece serve: «{f}»", P.fuori_posto(f, CODA) == CODA)
ver("un testo dentro il blocco non si tocca", "ultimo clic" in P.fuori_posto("scrivi una frase", "```testo\nAll'ultimo clic mi sono fermato.\n```"))
RISPOSTA[0] = CODA
ver("anche in chat", "ultimo clic" not in chiedi("dove si trova il codice della ricetta?"))

da = time.perf_counter()
for x in ("e come " * 700, "come glielo " * 500, "non torna " * 500, "«" * 4000, ", " * 2500, "ultimo clic. " * 400, "dico a " * 700, "\n" * 4000):
    F.seconda_richiesta(x[:480]), F.seconda_richiesta(x, campi.TESTO), F.speciale(x), F.basta_scriverlo(x, campi.TESTO, 2), P.fuori_posto("che ore sono", x), campi.campo(x[:900], [])
ver("veloce anche coi testi strani", time.perf_counter() - da < 3, round(time.perf_counter() - da, 2))

print("TUTTO OK" if not male else f"{len(male)} cose da sistemare")
sys.exit(bool(male))
