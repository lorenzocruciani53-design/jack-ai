"""Lo stesso formato con ogni modello AI (22/12/2026): le regole di scrittura arrivano a tutti i modelli nella chat
scritta (mai a voce) e il telefono e il PC mettono in ordine il testo prima di disegnarlo, sia mentre arriva sia
dopo. Nessuna chiamata AI: si leggono i file."""
import os
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="")
import pathlib, re, sys
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
from app import formato

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

leggi = lambda p: (RADICE / p).read_text(encoding="utf-8")

scritte = formato.istruzioni(False)
chk("chat scritta: ci sono le regole", "FORMATO DELLE RISPOSTE SCRITTE" in scritte)
chk("a voce: niente regole di formato (li' valgono quelle della telefonata)", formato.istruzioni(True) == "")
for parola in ("## ", "- ", "```", "---"):
    chk(f"le regole parlano di {parola.strip()!r}", parola in scritte)
chk("regole corte (non appesantiscono ogni domanda)", len(scritte) < 1400, len(scritte))
# Suggerimento, scelta e quiz (22/12): pulsanti sotto la risposta, solo dove l'app li disegna.
pulsanti = formato.istruzioni(False, pulsanti=True)
chk("chat vera: regole di formato + pulsanti", pulsanti.startswith(scritte) and "PULSANTI SOTTO LA RISPOSTA" in pulsanti)
chk("senza pulsanti: nessun blocco speciale", "```quiz" not in scritte and "```scelta" not in scritte)
chk("a voce niente pulsanti", formato.istruzioni(True, pulsanti=True) == "")
chk("regole con i pulsanti ancora corte", len(pulsanti) < 3250, len(pulsanti))  # dal 23/12 tre regole in piu', contro i dettagli sbagliati
NOMI_AI = ("claude", "gemini", "gpt", "grok", "llama", "mistral", "deepseek", "qwen", "openai", "anthropic")
chk("nessun nome di AI nelle regole", not any(n in pulsanti.lower() for n in NOMI_AI))

router = leggi("app/ai_router.py")
chk("ai_router aggiunge le regole al prompt", "formato.istruzioni(vocale, pulsanti=in_chat, quiz=formato.vuole_un_quiz(chiesto, history))" in router)
chk("pulsanti solo nelle chat vere (non nei lavori, nei compiti, tra le mani della squadra)",
    re.search(r'in_chat = crediti\.TIPO\.get\(\) in \("chat", "code"\) and not _IN_LAVORO\.get\(\) and not _MANO\.get\(\)', router))
chk("ai_router importa formato", re.search(r"^from \. import .*\bformato\b", router, re.M))

md = leggi("static/markdown.js")
chk("markdown.js ha normalizzaFormato", "window.normalizzaFormato = function" in md)
chk("le risposte salvate passano da normalizzaFormato", "normalizzaFormato(testo)" in leggi("static/chat-messaggi.js"))
invio = leggi("static/chat-invio.js")
chk("la risposta in arrivo passa da normalizzaFormato (a pezzi, col memo)", "normalizzaFormato(grezzo, vista.memoFormato" in invio)
chk("la risposta in arrivo esce a flusso (e finisce prima di diventare definitiva)",
    "vista.mostrato" in invio and "function finisciDiScrivere" in invio and "finisciDiScrivere(h.vista)" in leggi("static/diretta.js"))

# I blocchi che il prompt chiede sono quelli che il telefono e il PC sanno disegnare
inter = leggi("static/interattivi.js")
chk("i quiz hanno le loro istruzioni, solo per chi li chiede", "```quiz" in formato.QUIZ and "```quiz" not in formato.INTERATTIVI
    and len(formato.istruzioni(False, pulsanti=True, quiz=False)) < 2450, len(formato.istruzioni(False, pulsanti=True, quiz=False)))
# Finito un lavoro Jack propone la cosa dopo, spiegata e col suo pulsante (23/12: «ha finito e dopo non mi viene piu' niente»).
senza_quiz = formato.istruzioni(False, pulsanti=True, quiz=False)
chk("finito un lavoro si propone il passo dopo, coi pulsanti e mai a vuoto", all(p in senza_quiz for p in (
    "Il passo dopo", "proponi TU una", "che sai fare davvero", "```scelta", "- Sì, …", "- No, va bene così", "Mai «serve altro?»")))
chk("ma solo dove i pulsanti ci sono", "Il passo dopo" not in scritte)
for blocco in re.findall(r"```([a-z]+)", formato.INTERATTIVI + formato.QUIZ):
    chk(f"interattivi.js conosce il blocco {blocco!r}", re.search(rf"\b{blocco}: \"", inter))
chk("markdown.js disegna i pulsanti", "window.bloccoJack(" in md)
chk("a voce e nelle notifiche niente simboli dei blocchi", "testoSenzaBlocchiJack(testo, true)" in md)
chk("mentre arriva, un quiz non si vede come codice", "window.tipoBloccoJack?.(aperto.lingua)" in invio)
chk("la risposta porta con se' le proposte", "riga._proposte = window.proposteDi(" in leggi("static/chat-messaggi.js"))
chk("niente HTML preso dalla risposta (solo le freccette, scritte nel codice)", "innerHTML" not in inter
    and inter.count("insertAdjacentHTML") == len(re.findall(r'insertAdjacentHTML\("beforeend", (?:FRECCIA|SEGUI|MATITA)\)', inter)))
quiz = leggi("static/quiz.js")
chk("quiz: niente HTML preso dalla risposta", "innerHTML" not in quiz and quiz.count("insertAdjacentHTML")
    == len(re.findall(r'insertAdjacentHTML\("beforeend", (?:SPUNTA|CROCE|segno|bene \? SPUNTA : CROCE)\)', quiz)))
chk("quiz: i quattro tipi di domanda che il modello puo' scrivere", all(f'tipo: "{t}"' in quiz or f'"{t}"' in quiz for t in ("scelta", "piu", "ordina", "abbina")))
chk("quiz: Indietro sul telefono lo chiude", "dialog.qz[open]" in leggi("static/chat-avvio.js"))
for pagina in ("static/chat.html", "static/condiviso.html"):
    h = leggi(pagina)
    chk(f"{pagina} carica i pulsanti e poi i quiz", 0 < h.find("/static/interattivi.js") < h.find("/static/quiz.js") and "/static/quiz.css" in h)

# Il modulo ricopiato invece che seguito (24/12/2026): via quelle righe, il resto della risposta non si tocca.
from app import campi  # noqa: E402
P = formato.senza_copiature
for dopo_, prima_ in (
        ("Conviene il treno.\n\nGuarda l'orario del ritorno.", "Conviene il treno.\n\nChiudi con una frase: la cosa da controllare prima di decidere.\nGuarda l'orario del ritorno."),
        ("Conviene il treno.\n\nGuarda l'orario del ritorno.", "Conviene il treno.\n\nChiudi con una frase: guarda l'orario del ritorno."),
        ("Paga entro venerdì.\n\nChiedi al Comune.", "Paga entro venerdì.\n\nChiudi con una frase: a chi rivolgersi, se serve qualcuno. Chiedi al Comune."),
        ("Paga entro venerdì.", "Paga entro venerdì.\n\nChiudi con una frase: a chi rivolgersi, se serve qualcuno. Niente diagnosi; se di una legge o di una cifra non sei sicuro, dillo."),
        ("Meglio lunedì.\n\n```scelta\n- Sì, lunedì\n- No, va bene così\n```", "Meglio lunedì.\n\n```scelta\nla domanda\n- Sì, lunedì\n- No, va bene così\n```"),
        ("Meglio lunedì.\n\n```scelta\nTe lo segno?\n- Sì, lunedì\n- No, va bene così\n```", "Meglio lunedì.\n\n```scelta\nTe lo segno?\n- Sì, …\n- Sì, lunedì\n- una variante utile\n- No, va bene così\n```"),
        ("Fatto.\n\n```suggerimenti\n- Fallo più corto\n- Traducilo\n```", "Fatto.\n\n**Suggerimenti:**\n```suggerimenti\n- Fallo più corto\n- Traducilo\n```"),
        ("Il verbo è «mangia».", "Il verbo è «mangia».\n\nSuggerimenti:"), ("Il verbo è «mangia».", "Il verbo è «mangia».\n\n## Suggerimenti\n")):
    chk(f"modulo ricopiato: {prima_[-60:]!r}", P(prima_) == dopo_, P(prima_))
for intatta in ("La cosa da controllare prima di decidere è il meteo.", "## Suggerimenti\n- Parti presto\n- Porta l'acqua", "Suggerimenti:\n1. parti presto", "La domanda è: ti serve davvero?",
                "```testo\nChiudi con una frase: a chi rivolgersi, se serve qualcuno.\n```", "```scelta\nQual è la domanda?\n- Sì\n- No\n```", "Chiudi con una frase gentile, per esempio «A presto».",
                "Le opzioni sono due:\n\n```scelta\nQuale?\n- Rosso\n- Blu\n```", "", "  ", "Uno.\n\n\n\nDue."):
    chk(f"questa resta com'e': {intatta[:50]!r}", P(intatta) == intatta, P(intatta))
chk("nessun modulo passa per una frase qualunque", all(P(s) != s for k, s in formato.STAMPI.items() if k != campi.CHIACCHIERA))
import time  # noqa: E402
da = time.perf_counter()
for strano in ("Suggerimenti " * 2000, "\n" * 8000, "- " * 5000, "```scelta\n" * 900, "chiudi con una frase: " * 900, ". " * 6000, "**" * 6000, "la domanda\n" * 1500):
    P(strano)
chk("veloce anche coi testi strani", time.perf_counter() - da < 1.0, round(time.perf_counter() - da, 2))
chk("l'istruzione di chiusura copiata come una domanda", P("Ecco tre idee.\n\n1. **Lago**: fresco\n\nQuale sceglieresti tu e perche'?") == "Ecco tre idee.\n\n1. **Lago**: fresco"
    and P("Va bene il lago.\n\nQuale sceglieresti tu, e perché hai paura del mare?").endswith("mare?"))
chk("la risposta finita passa di qui prima di essere salvata", "content = formato.senza_copiature(content)" in router)

print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
