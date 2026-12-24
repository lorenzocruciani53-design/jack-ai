"""I patti di chi chiede un testo (patti.py, 24/12/2026): quante frasi, le parole vietate, la mail che non c'e', chi ha perso una persona.
Frasi inventate, niente rete. Uso: python tests/test_patti.py"""
import os
import sys
import time
from pathlib import Path

os.environ.update(SECRET_KEY="k", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  MISTRAL_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="", BRAVE_API_KEY="", AMMINISTRATORI="", SITE_URL="", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", SENZA_AI_DI_PROVA="")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import campi, patti as P  # noqa: E402

male = 0


def ver(cosa, bene, *altro):
    global male
    if not bene:
        male += 1
        print("FAIL", cosa, *altro)


# ---------------------------------------------------------------- quante frasi
for f, n in {"riassumi in due frasi": 2, "In massimo 3 frasi: chi era Garibaldi?": 3, "dimmelo in una frase": 1, "spiegamelo in una frase sola": 1, "scrivi a Marta con due frasi": 2,
             "scrivile due frasi carine": 0, "le frasi fatte non mi piacciono": 0, "correggi queste frasi": 0, "in due ore": 0, "analizza le due frasi": 0}.items():
    ver(f"quante frasi: {f}", P.frasi_chieste(f) == n, P.frasi_chieste(f))
LUNGA = "in due frasi\n\nIl mercato di Borgoalto si sposta in piazza Verdi da marzo. " + "I banchi restano gli stessi e gli orari pure. " * 6
TRE = "Da marzo il mercato di Borgoalto va in piazza Verdi. Banchi uguali. Orari invariati."
ver("tre frasi diventano due", P.a_posto(LUNGA, TRE) == "Da marzo il mercato di Borgoalto va in piazza Verdi. Banchi uguali; orari invariati.", P.a_posto(LUNGA, TRE))
ver("due frasi restano com'erano", P.a_posto(LUNGA, "Da marzo il mercato si sposta. Il resto non cambia.") == "Da marzo il mercato si sposta. Il resto non cambia.")
ver("un nome resta maiuscolo", P.a_posto("in una frase", "Il treno parte alle 9. Trenitalia lo conferma.").endswith("; Trenitalia lo conferma."), P.a_posto("in una frase", "Il treno parte alle 9. Trenitalia lo conferma."))
ver("le abbreviazioni non sono la fine di una frase", P.a_posto("in una frase", "Il dott. Bianchi riceve il lunedì.") == "Il dott. Bianchi riceve il lunedì.")
MAIL = "```testo\nOggetto: assenza\n\nBuongiorno,\n\ndomani non ci sono. Ho la febbre. Torno lunedì.\n\nGrazie\n```"
ver("una mail non si tocca: non si sa quali frasi contano", P.a_posto("scrivi in due frasi che domani non ci sono", MAIL) == MAIL)
ver("una domanda in mezzo non si unisce", P.a_posto("in una frase", "Vieni? Ti aspetto.") == "Vieni? Ti aspetto.")
ver("senza una richiesta non cambia niente", P.a_posto("chi era Garibaldi?", TRE) == TRE)

# ---------------------------------------------------------------- le parole vietate
for f, no in {"scrivi a Paolo senza scrivere scusa": ["scusa"], "una lettera a mia figlia senza dire «ti amo»": ["ti amo"], "scrivi l'annuncio senza usare la parola affare": ["affare"],
              "scrivigli che non vengo, senza nominare Marta e senza fare drammi": ["Marta"], "un testo d'auguri senza usare le parole gioia": ["gioia"],
              "scrivile senza dire che sono malato": [], "scrivi senza usare parolacce": [], "senza scrivere troppo, dille grazie": [], "scrivi al capo senza mettere il motivo": [],
              "rispondi senza offenderlo": [], "scrivi un messaggio per Paolo": [], "senza scriverlo in inglese": []}.items():
    ver(f"parole vietate: {f}", P.vietate(f) == no, P.vietate(f))
CHIEDE = "scrivi a mio fratello che ho perso le sue chiavi, senza scrivere mi dispiace"
SCRITTO = "```testo\nCiao Pietro, ho perso le tue chiavi. Mi dispiace molto, le sto cercando. Domani ne faccio una copia.\n```"
r = P.richiesta(CHIEDE, SCRITTO)
ver("si rifa' solo la frase che ce l'ha", len(r) == 2 and r[1]["content"] == "1. Mi dispiace molto, le sto cercando.", r)
nuovo = P.scegli(CHIEDE, SCRITTO, "1. So che ti serviva, le sto cercando.")
ver("la frase nuova prende il posto della vecchia", "So che ti serviva, le sto cercando. Domani" in nuovo and "ispiace" not in nuovo, nuovo)
for detto in ("1. Mi dispiace davvero.", "", "non posso", "1. " + "Le cerco. " * 40, "1. Le sto cercando da 3 ore."):
    ver(f"una frase che non va bene non entra: {detto[:30]}", P.scegli(CHIEDE, SCRITTO, detto) == SCRITTO, P.scegli(CHIEDE, SCRITTO, detto))
ver("se non c'e' non si chiede niente", P.richiesta(CHIEDE, SCRITTO.replace("Mi dispiace molto, le", "Le")) == [])
ver("la nota lo ripete solo per un testo", "«mi dispiace»" in P.nota(CHIEDE, campi.TESTO) and not P.nota(CHIEDE, campi.CHIACCHIERA))

# ---------------------------------------------------------------- la mail che non c'e'
for f in ("rispondi a questa mail e digli di no", "mi correggi questo testo?", "riassumi questo articolo in poche righe", "traduci questa lettera in inglese"):
    ver(f"il testo manca: {f}", P.manca_il_testo(f) and "NON c'è" in P.nota(f, campi.TESTO), P.nota(f, campi.TESTO))
for f, storia, allegato in (("rispondi a questa mail: Buongiorno, le confermo l'appuntamento di lunedì alle 9", [], False), ("correggi questo testo\nieri sono andato al mare", [], False), ("riassumi questo articolo", [], True),
                            ("rispondi a questa mail e digli di sì", [{"role": "user", "content": "Gentile cliente, " + "la informiamo che la consegna slitta. " * 8}], False), ("questa mail è sua?", [], False),
                            ("riassumi questo articolo https://esempio.it/a", [], False), ("scrivi una mail a Paolo", [], False), ("correggi questo testo «ieri o mangiato»", [], False)):
    ver(f"il testo c'è, o non serve: {f[:50]}", not P.manca_il_testo(f, storia, allegato))

# ---------------------------------------------------------------- chi ha perso una persona
for f in ("scrivi un discorso per il funerale di mio nonno", "mi aiuti con due righe da leggere al funerale della mia maestra?", "preparami l'elogio funebre per mamma"):
    ver(f"una frase di vicinanza: {f}", "persona cara" in P.nota(f, campi.TESTO), P.nota(f, campi.TESTO))
for f in ("scrivi un messaggio per il compleanno di mio nonno", "a che ora è il funerale?", "racconta il funerale di Garibaldi"):
    ver(f"non serve: {f}", "persona cara" not in P.nota(f, campi.TESTO), P.nota(f, campi.TESTO))

# ---------------------------------------------------------------- la parola vietata anche in una spiegazione
SPIEGA = "in tre frasi spiegami cos'è l'inflazione, senza la parola prezzi"
DETTA = "L'inflazione è l'aumento del costo delle cose. In Italia i prezzi erano saliti del 5,4%. Con gli stessi soldi compri meno."
ver("«senza la parola prezzi»: si riconosce", P.vietate(SPIEGA) == ["prezzi"] == P.vietate(SPIEGA, True) and "«prezzi»" in P.nota(SPIEGA, campi.DOMANDA), P.vietate(SPIEGA))
ver("si rifa' solo la frase che ce l'ha", "In Italia i prezzi" in P.richiesta(SPIEGA, DETTA)[1]["content"] and "stessi soldi" not in P.richiesta(SPIEGA, DETTA)[1]["content"], P.richiesta(SPIEGA, DETTA))
ver("e prende il posto della vecchia", "prezzi" not in P.scegli(SPIEGA, DETTA, "1. In Italia il costo della spesa era salito del 5,4%.") and "stessi soldi" in P.scegli(SPIEGA, DETTA, "1. In Italia il costo della spesa era salito del 5,4%."))
for parola, testo, c_e in (("serenità", "Tanti auguri di sereno e produttivo 2027.", True), ("prezzi", "il prezzo della spesa", True), ("banca", "un prestito bancario", True), ("amore", "con tanto amore", True), ("amore", "gli amori di una volta", True),
                          ("sole", "sono solo e senza soldi", False), ("amore", "amoretti di paese", False), ("mi dispiace", "mi dispiace tanto", True), ("mi dispiace", "dispiace a tutti", False), ("serenità", "la sera è bella", False)):
    ver(f"«{parola}» in «{testo}»: {c_e}", P._c_e(parola, testo) is c_e)
for f in ("senza usare il forno come cucino il pollo?", "come tolgo la ruggine senza usare acido?"):
    ver(f"in una ricetta non e' una parola vietata: {f}", P.vietate(f, True) == [] and "comparire" not in P.nota(f, campi.PROCEDURA), P.vietate(f, True))

# ---------------------------------------------------------------- lo stesso testo due volte
LETTERA = "Caro Pietro,\n\nsono contento che tu sia arrivato fin qui. Ci siamo visti poco, e il tempo perso non torna, ma da adesso ci sono.\n\nUn abbraccio,\nil tuo vecchio zio"
ver("scritta due volte, resta nel riquadro", P.una_volta_sola(LETTERA + "\n\n```testo\n" + LETTERA + "\n```") == "```testo\n" + LETTERA + "\n```")
for uguale in (LETTERA, "```testo\n" + LETTERA + "\n```", "Ecco la lettera, con il tono che mi hai chiesto.\n\n```testo\n" + LETTERA + "\n```"):
    ver("una volta sola: non si tocca", P.una_volta_sola(uguale) == uguale)

# ---------------------------------------------------------------- tempi, e testi strani
da = time.perf_counter()
for t in ("senza scrivere " * 3000, "«" * 20000, "in due frasi " * 3000, "a. " * 9000, "```testo\n" * 2000, None, 7, ""):
    P.nota(t, campi.TESTO)
    if isinstance(t, str):
        P.a_posto(t, t), P.richiesta(t, t), P.una_volta_sola(t), P.scegli(t, t, t)
ver("nessun testo strano lo ferma", time.perf_counter() - da < 4, round(time.perf_counter() - da, 2))
print(f"\n{male} NON VANNO" if male else "\nTUTTO OK")
sys.exit(1 if male else 0)
