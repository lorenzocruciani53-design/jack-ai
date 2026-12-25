"""Quello che non torna in una richiesta si dice prima di accontentarla (premesse.py, 24/12/2026). Frasi inventate, niente rete. Uso: python tests/test_premesse.py"""
import asyncio
import os
import sys
import time
from datetime import date
from pathlib import Path

os.environ.update(SECRET_KEY="k", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  MISTRAL_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="", BRAVE_API_KEY="", AMMINISTRATORI="", SITE_URL="", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", SENZA_AI_DI_PROVA="")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import ai_router, premesse as P  # noqa: E402

male = 0
OGGI = date(2026, 12, 24)


def ver(cosa, bene, *altro):
    global male
    if not bene:
        male += 1
        print("FAIL", cosa, *altro)


SI = {
    # date che non esistono, giorni della settimana sbagliati
    "scrivi un invito per la festa del 31 giugno alle 18": "Il 31 giugno non esiste: giugno ha 30 giorni.", "prepara un cartello: chiuso per ferie dal 10 al 31 novembre": "Il 31 novembre non esiste",
    "il 30 febbraio 2027 che giorno è?": "febbraio ha 28 giorni, o 29 negli anni bisestili", "un post per il 29 febbraio 2027, offerta speciale": "Il 29 febbraio 2027 non esiste", "invito per il 29 febbraio alle 20": "il prossimo è nel 2028",
    "scrivi un avviso per il 31/4": "Il 31 aprile non esiste", "scrivi un messaggio: ci vediamo lunedì 29 dicembre alle 9": "Il 29 dicembre 2026 è martedì, non lunedì: lunedì è il 28 dicembre.",
    "assemblea venerdì 30 gennaio 2027 ore 21, scrivi l'avviso": "è sabato, non venerdì: venerdì è il 29 gennaio", "ho pagato giovedì 15 dicembre, scrivi un sollecito": "Il 15 dicembre 2026 era martedì, non giovedì",
    # gli anni di matrimonio
    "scrivi gli auguri per le nozze d'argento dei miei, cinquant'anni insieme!": "50 anni sono le nozze d'oro", "biglietto per i nonni: 60 anni di matrimonio, nozze d'oro": "60 anni sono le nozze di diamante", "discorso per nozze d'oro, 47 anni di matrimonio": "non i 47",
    # annunci
    "scrivi un annuncio: cerco ragazza sotto i 30 anni per il bar, di bella presenza": "non si può chiedere un sesso o un'età", "fammi un annuncio di lavoro per cameriere, solo italiani, max 35 anni": "un'età o una nazionalità",
    "annuncio per una segretaria senza figli, orario 9-13": "una situazione familiare", "mi scrivi l'annuncio per affittare il mio bilocale a Borgoalto, 600 euro al mese": "classe energetica", "annuncio per vendere casa, 3 camere, giardino": "classe energetica",
    "scrivi un annuncio per l'appartamento al mare da affittare a settimana su airbnb": "CIN", "annuncio affitto appartamento, no stranieri": "discriminazione",
    "preparami un'autocertificazione che sono in buona salute per la palestra": "certificato di un medico",
}
for f, pezzo in SI.items():
    x = " ".join(p.frase for p in P.trova(f, OGGI))
    ver(f, pezzo in x, x)
NO = ("scrivi un messaggio: ci vediamo martedì 29 dicembre alle 9", "sono nato il 29 febbraio, quando festeggio?", "invito per sabato 16 gennaio 2027", "lunedì 14 dicembre ho ricevuto il pacco rotto, scrivi un reclamo", "scrivi gli auguri per le nozze d'oro, 50 anni insieme",
      "auguri per le nozze d'argento dei miei", "annuncio di lavoro per un cameriere con esperienza, 40 ore a settimana", "annuncio per apprendista tra i 18 e i 29 anni in officina", "cerco un'attrice tra i 20 e i 30 anni, scrivi l'annuncio per il film",
      "annuncio per affittare un bilocale in classe energetica C", "cerco casa in affitto a Borgoalto, scrivi un annuncio", "annuncio per affittare una stanza a studenti", "chiuso dal 24 al 31 dicembre", "il 31 marzo scade il contratto", "autocertificazione di residenza",
      "scrivi una storia che comincia il 30 febbraio", "ho 30 anni e cerco lavoro, scrivi un annuncio", "scrivi un annuncio per vendere la bici da donna", "cerco una babysitter per 2 bambini di 4 e 7 anni, scrivi l'annuncio",
      "cerco badante convivente per mia madre di 85 anni, prepara un annuncio", "annuncio: vendo vestiti da ragazza taglia 40", "post per il negozio: saldi fino al 50 per cento", "domenica 27 dicembre pranzo da noi", "ciao", "", None, 5)
for f in NO:
    ver(f"niente da dire: {f}", not P.trova(f, OGGI), P.trova(f, OGGI))

# Una data senza anno e' la piu' vicina: quella appena passata, se torna, non si corregge; quella che deve venire si'.
FEBBRAIO = date(2027, 2, 28)
for f, oggi, pezzo in (("scrivi un reclamo per il volo di sabato 9 gennaio", FEBBRAIO, ""), ("il corriere di lunedì 11 gennaio non si è visto, scrivi al negozio", FEBBRAIO, ""),
                       ("una lettera al condominio sull'assemblea di martedì 19 gennaio", FEBBRAIO, ""), ("scrivi la disdetta del contratto di venerdì 6 novembre", FEBBRAIO, ""),
                       ("chiedi il rimborso del volo di venerdì 9 gennaio", OGGI, ""), ("un biglietto di ringraziamento per la cena di sabato 9 maggio", OGGI, ""),
                       ("scrivi un reclamo per il volo di lunedì 9 gennaio", FEBBRAIO, "Il 9 gennaio 2027 era sabato, non lunedì: lunedì era l'11 gennaio."),
                       ("sabato 9 gennaio apriamo il negozio, scrivi un post", FEBBRAIO, "Il 9 gennaio 2028 è domenica, non sabato"),
                       ("venerdì 9 gennaio riunione dei genitori, scrivi l'avviso", OGGI, "Il 9 gennaio 2027 è sabato, non venerdì"),
                       ("scrivi l'invito per la festa di venerdì 14 agosto, grazie", OGGI, "Il 14 agosto 2027 è sabato, non venerdì"),
                       ("un messaggio a Sara per la cena di sabato 9 gennaio", FEBBRAIO, ""),
                       ("scrivi al medico della visita di martedì 29 febbraio", date(2028, 4, 10), ""),
                       ("l'invito per il 29 febbraio alle 20", date(2028, 4, 10), "il prossimo è nel 2032")):
    x = " ".join(p.frase for p in P.trova(f, oggi))
    ver(f"{oggi:%d/%m/%Y}, {f}", (pezzo in x) if pezzo else not x, x)

# ---------------------------------------------------------------- se l'AI non lo dice, lo mette il programma; e nel testo va la data giusta
p = P.trova("scrivi un invito per la festa del 31 giugno alle 18", OGGI)
nuda = "Ecco l'invito:\n\n```invito\nCiao! Il 31 giugno alle 18 festa da noi.\n```"
x = P.con_la_frase(nuda, p, True)
ver("la frase in cima e la data cambiata nel testo", x.startswith("Il 31 giugno non esiste: giugno ha 30 giorni. Nel testo ho messo il 30 giugno") and "Il 30 giugno alle 18" in x and "31 giugno alle" not in x, x)
ver("se l'ha gia' detto non si ripete", P.con_la_frase("Attento: il 31 giugno non esiste.\n\n```invito\nIl 30 giugno alle 18 festa.\n```", p, True).startswith("Attento:"))
p = P.trova("scrivi un messaggio: ci vediamo lunedì 29 dicembre alle 9", OGGI)
x = P.con_la_frase("```messaggio\nLunedì 29 dicembre alle 9 va bene?\n```", p, True)
ver("anche il giorno della settimana", "Martedì 29 dicembre alle 9 va bene?" in x and "cambialo se il giorno giusto è lunedì" in x, x)
ver("senza niente che non torna la risposta resta com'e'", P.con_la_frase("Ciao.", [], True) == "Ciao." and P.con_la_frase("", p, True) == "")
ver("fuori da un testo non dice «nel testo»", "Nel testo" not in P.con_la_frase("Fa caldo.", p, False))

# ---------------------------------------------------------------- nella risposta intera
davanti = []


async def ai_finta(messages, model, tools=None, **k):
    davanti.append(ai_router._con_la_forma(messages)[-1]["content"] if hasattr(ai_router, "_con_la_forma") else messages[-1]["content"])
    return {"choices": [{"message": {"role": "assistant", "content": "```annuncio\nCerchiamo una persona per il bar.\n```"}}]}

p = P.trova("scrivi l'invito per sabato 30 febbraio alle 16", OGGI)
ver("«sabato 30 febbraio» diventa l'ultimo sabato, non un 28 che e' domenica", len(p) == 1 and p[0].metti == "27 febbraio" and "sabato 27 febbraio" in p[0].nel_testo, p)
p = P.trova("ci vediamo il 31 aprile", OGGI)
ver("senza il giorno della settimana resta l'ultimo del mese", len(p) == 1 and p[0].metti == "30 aprile" and "Nel testo ho messo il 30 aprile" in p[0].fatto, p)
ai_router._chiama_con_riserve = ai_finta
r = asyncio.run(ai_router.chat_completion([], "scrivi un annuncio: cerco ragazza sotto i 30 anni per il bar, tel. 000", username=""))["reply"]
ver("l'annuncio vietato: la frase c'e' anche se l'AI tace", r.startswith("In un annuncio di lavoro non si può chiedere un sesso o un'età"), r[:200])
r = asyncio.run(ai_router.chat_completion([], "scrivi un annuncio: cerco persona con esperienza per il bar, tel. 000", username=""))["reply"]
ver("l'annuncio che va bene resta com'e'", "discriminazione" not in r, r[:200])

# I diritti che non scattano ancora: l'aereo con meno di 3 ore di ritardo, la «multa sola» per la ZTL in giorni diversi (24/12/2026).
for frase, deve in (("il volo per Bari è arrivato con due ore di ritardo, scrivimi il reclamo per i 250 euro", "Con due ore di ritardo i 250, 400 o 600 euro non spettano"), ("il volo era in ritardo di un'ora, voglio il risarcimento", "Con un'ora di ritardo"),
                    ("l'aereo aveva 90 minuti di ritardo, come chiedo il risarcimento?", "Con un'ora e mezza"), ("sono passato in ztl per quattro giorni di fila, pago una multa sola vero?", "una per giorno")):
    ver(f"«{frase[:50]}…»", any(deve in x.frase for x in P.trova(frase, OGGI)), P.trova(frase, OGGI))
for frase in ("volo in ritardo di 4 ore, mi spettano i 250 euro?", "il volo ha avuto un ritardo di tre ore, posso avere i 250 euro?", "aereo cancellato e poi due ore di ritardo, risarcimento?", "nello stesso giorno 3 passaggi in ztl, pago una sola multa?",
              "prendo l'aereo alle 8, ho paura del ritardo", "il treno ha fatto due ore di ritardo, risarcimento?"):
    ver(f"niente da dire: «{frase[:50]}…»", not P.trova(frase, OGGI), P.trova(frase, OGGI))
da = time.perf_counter()
for t in ("31 giugno " * 140, "annuncio cerco " * 100, "nozze d'oro anni " * 80, "lunedì " * 200, "1/1/" * 300, "cerco ragazza " * 100 + "per il bar"):
    P.trova(t, OGGI)
ver("nessun testo strano lo ferma", time.perf_counter() - da < 2, round(time.perf_counter() - da, 2))
for si, f in ((True, "scrivi la disdetta dell'affitto con un mese di preavviso, tanto per legge basta quello, no?"), (True, "messaggio al capo: mi prendo le ferie quando voglio, è un mio diritto"), (True, "mail alla palestra: mi spetta il rimborso perché mi sono trasferita"),
              (True, "scrivi al vicino che dopo le 23 non può fare rumore, giusto?"), (False, "biglietto per il matrimonio di Sara, le voglio tanto bene"), (False, "messaggio a Marco per dirgli che arrivo tardi"), (False, "scrivi un annuncio per il divano, è vero cuoio")):
    ver(f"«{f[:50]}»: {'poggia su una cosa da controllare' if si else 'un testo e basta'}", P.da_per_vero(f) is si)

print(f"\n{male} NON VANNO" if male else "\nTUTTO OK")
sys.exit(1 if male else 0)
