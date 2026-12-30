"""Un'AI puo' rispondere qualunque cosa: migliaia di righe vuote, elenchi senza fine, riquadri mai chiusi. I controlli sulle risposte la guardano in un attimo, e chi ha scritto riceve una risposta.
Tempo di processore, che non cambia se il computer e' occupato. AI finte, niente rete, nomi inventati. Uso: python tests/test_risposte_strane.py"""
import asyncio
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

os.environ.update(SECRET_KEY="k", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  MISTRAL_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="", BRAVE_API_KEY="", AMMINISTRATORI="", SITE_URL="", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", SENZA_AI_DI_PROVA="")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import ai_router, caselle, correzioni, formato, misura, non_detto, patti, provider_ai, rime  # noqa: E402

male, UN_ATTIMO = 0, 1.2   # secondi: oggi mezzo al massimo


def ver(cosa, bene, *altro):
    global male
    if not bene:
        male += 1
        print("FAIL", cosa, *altro)


def con_calma(fai):
    """Quello che fa `fai`, e quanto ci ha messo. Su una macchina carica un giro solo puo' dire poco: se sembra lento si rifa' una volta, e conta il migliore."""
    for volta in (1, 2):
        da = time.process_time()
        r = fai()
        quanto = min(time.process_time() - da, quanto if volta == 2 else 1e9)
        if quanto <= UN_ATTIMO:
            break
    return r, quanto


STRANI = {p: (p * 12000)[:12000] for p in ("\n", " \n", "\t\n", "a\n", "- \n", "1. \n", "```\n", "```testo\n", "**", "«", "ciao ", "#", "| a | b |\n", "[", "[Nome] ", "(", "Ciao. ", "- a → b\n", " ", "a, ", "1", "12/12 ", "l'", "3 € ", "Aa ")}
TESTO, POESIA = "scrivi un messaggio a Marco per dirgli che domani non vengo a cena", "scrivi una poesia in rima di otto versi per i 60 anni di Marta"
MAIL = "scrivi una mail al capo senza scrivere «mi dispiace», massimo 60 parole: domani non ci sono"
BUONA = "Ciao Marco, domani non vengo a cena. Porto il vino la prossima volta."

# ---------------------------------------------------------------- un controllo alla volta
CONTROLLI = {
    "dove sta il testo": lambda r: (misura.dov_e(r), non_detto._dov_e(r)),
    "la lunghezza": lambda r: (misura.da_sistemare(MAIL, r, False), misura.conti_veri(MAIL, r), misura.scegli(MAIL, BUONA * 5, r)),
    "le cose inventate": lambda r: (non_detto.richiesta(TESTO, r, "", ""), non_detto.senza_aggiunte(TESTO, r, "", ""), non_detto.scegli(TESTO, BUONA, r, "", "")),
    "le parole vietate": lambda r: (patti.a_posto(MAIL, r), patti.una_volta_sola(r), patti.richiesta(MAIL, r), patti.scegli(MAIL, "Ciao capo, mi dispiace ma domani non vengo.", r)),
    "le caselle vuote": lambda r: (caselle.riempi(TESTO, r), caselle.togli(TESTO, r), caselle.richiesta(TESTO, r, ""), caselle.scegli(TESTO, "Ciao [Nome], domani non vengo.", r, "")),
    "i versi": lambda r: (rime.da_rifare(POESIA, r), rime.in_prosa(POESIA, r), rime.messa_in_versi(POESIA, "Marta sei brava e gentile con tutti.", r), rime.al_posto(r, "verso uno\nverso due")),
    "le correzioni": lambda r: (formato.blocchi_a_capo(r), formato.applica_correzioni(r, "correggi: qual'è il problema"), correzioni._uno_solo(r),
                                 correzioni._elenco(f"```testo\nQual è il problema?\n```\n\n- qual'è → qual è\n{r}", "correggi: qual'è il problema")),
}
for nome, controllo in CONTROLLI.items():
    lenti = []
    for pezzo, strano in STRANI.items():
        for r in (strano, f"{BUONA}\n{strano}\nA presto"):
            quanto = con_calma(lambda: controllo(r))[1]
            if quanto > UN_ATTIMO:
                lenti.append((repr(pezzo), round(quanto, 1)))
    ver(f"{nome}: un attimo con ogni risposta", not lenti, lenti[:6])

# ---------------------------------------------------------------- le righe vuote non arrivano ai controlli, da chiunque venga il testo
vuota = {"choices": [{"message": {"role": "assistant", "content": f"{BUONA}{STRANI[chr(10)]}A presto"}}]}
ver("il testo di un'AI arriva senza le righe vuote", provider_ai.testo_risposta(vuota).split() == f"{BUONA} A presto".split() and len(provider_ai.testo_risposta(vuota)) < 200)
normale = "Ecco:\n\n```testo\nCiao Marco,\n\n\ndomani non vengo.\n```\n\n- uno\n\n- due"
ver("e una risposta normale resta com'e'", provider_ai.testo_risposta({"choices": [{"message": {"content": normale}}]}) == normale)

# ---------------------------------------------------------------- quello che facevano prima lo fanno ancora
ver("il testo in un riquadro si trova", misura.dov_e(f"Ecco:\n\n```testo\n{BUONA}\n```") and misura.dov_e("Ecco:\n\n   1. uno\n   2. due") is None and misura.dov_e(BUONA) == (0, len(BUONA)))
ver("la frase nuova prende il posto di quella vietata", "mi dispiace" not in patti.scegli(MAIL, "Ciao capo, mi dispiace ma domani non vengo.", "\n\n  1. Ciao capo, purtroppo domani non vengo.\n"))
lettera = "Gentile Marta, le scrivo per dirle che domani non potrò venire alla riunione delle nove, perché ho una visita. Possiamo sentirci nel pomeriggio, se per lei va bene. Cordiali saluti, Anna"
ver("la lettera scritta due volte resta una", patti.una_volta_sola(f"{lettera}\n\n```testo\n{lettera}\n```").count("Gentile Marta") == 1 and patti.una_volta_sola(f"```testo\n{lettera}\n```\n\n```testo\n{lettera} Bis\n```").count("Gentile Marta") == 2)
ver("la correzione dimenticata si fa", "c'entra" in formato.applica_correzioni("```testo\nQuesto non centra niente.\n```\n\n- centra → c'entra", "correggi: questo non centra niente"))

# ---------------------------------------------------------------- la risposta intera, con le AI che la risistemano e scrivono cose strane
principale, appoggio, chiamate = [""], [""], [0]


async def ai_finta(messages, model, tools):
    return {"choices": [{"message": {"role": "assistant", "content": principale[0]}, "finish_reason": "stop"}], "usage": {}}


async def svelta(provider, messages, model, tools=None, **k):
    chiamate[0] += 1
    return {"choices": [{"message": {"role": "assistant", "content": appoggio[0]}, "finish_reason": "stop"}], "usage": {}}

ai_router._chiama_con_riserve_subito, provider_ai.chiama = ai_finta, svelta
ai_router._servizi_di_riserva = lambda *a, **k: [SimpleNamespace(id=i, nome=i) for i in ("groq", "nvidia_nim", "cloudflare", "gemini")]
LUNGA = ("Gentile capo,\n\nmi dispiace comunicarle che domani non potrò essere in ufficio per motivi personali che non posso rimandare. Mi dispiace molto per il disagio che questo può creare ai colleghi del reparto, e spero che "
         "la mia assenza non causi problemi. Resto a disposizione per telefono e per posta, e recupererò le ore perse nella prossima settimana secondo le esigenze del reparto. La ringrazio per la comprensione.\n\nCordiali saluti,\nAnna")
VERSI = "\n".join(("Marta compie sessant'anni e noi siamo qui a festeggiare.", "La vita è bella e piena di gioia.", "Ti auguriamo tanta felicità e salute.", "Sei una donna forte e generosa.",
                   "La tua casa è sempre aperta a tutti.", "I tuoi figli ti vogliono bene.", "Oggi brindiamo insieme a te.", "Auguri di cuore, cara Marta."))
COSI = "Ciao Marco, domani non vengo a cena perché mia madre sta male e devo portarla dal medico. Ti prometto che recuperiamo sabato prossimo al ristorante. Un abbraccio, Anna"
principale[0] = "Bene, grazie."
asyncio.run(ai_router.chat_completion([], "ciao, come va?", username=""))   # la prima volta carica il manuale
for domanda, buona in ((TESTO, COSI), (POESIA, VERSI), (MAIL, LUNGA)):
    prima, lenti, vuote = chiamate[0], [], []
    for pezzo, strano in STRANI.items():
        for principale[0], appoggio[0] in ((buona, f"1. Ciao Marco, domani non vengo.\n{strano}\n2. Via"), (f"{buona}\n{strano}\nA presto", f"x{strano}x")):
            r, quanto = con_calma(lambda: asyncio.run(ai_router.chat_completion([], domanda, username="")))
            if quanto > UN_ATTIMO:
                lenti.append((repr(pezzo), round(quanto, 1)))
            if not (r.get("reply") or r.get("risposta") or r.get("content") or "").strip():
                vuote.append(repr(pezzo))
    ver(f"«{domanda[:32]}…»: un attimo con ogni AI", not lenti, lenti[:6])
    ver(f"«{domanda[:32]}…»: arriva sempre una risposta", not vuote, vuote[:6])
    ver(f"«{domanda[:32]}…»: le AI di appoggio sono state chiamate", chiamate[0] > prima)

# ---------------------------------------------------------------- un'AI che risponde solo «a capo»: all'utente arrivava una risposta vuota (4 su 43 con le AI vere, 30/12/2026)
for vuota_cosi in ("\n\n", " \n \n", "\t", "\u200b\n" if not "\u200b".strip() else "\n"):
    chieste = []

    async def prima_vuota(messages, model, tools):
        chieste.append(1)
        return {"choices": [{"message": {"role": "assistant", "content": vuota_cosi if len(chieste) == 1 else "Il ponte di Brooklyn è lungo 1.834 metri."}, "finish_reason": "stop"}], "usage": {}}
    ai_router._chiama_con_riserve_subito, appoggio[0] = prima_vuota, "Il ponte di Brooklyn è lungo 1.834 metri."
    r = asyncio.run(ai_router.chat_completion([], "spiegami in una riga che cos'è un ponte sospeso", username=""))
    ver(f"una risposta di soli spazi {vuota_cosi!r} si chiede di nuovo", "Brooklyn" in r["reply"], repr(r["reply"][:120]), len(chieste))
ver("e quella vera resta com'e'", ai_router._asciutta({"choices": [{"message": {"content": "Sì."}}]})["choices"][0]["message"]["content"] == "Sì."
    and ai_router._asciutta({"choices": [{"message": {"content": "\n\n"}}]})["choices"][0]["message"]["content"] == "")

print(f"\n{male} NON VANNO" if male else "\nTUTTO OK")
sys.exit(1 if male else 0)
