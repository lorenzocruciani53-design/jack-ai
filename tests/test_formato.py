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
NOMI_AI = ("claude", "gemini", "gpt", "grok", "llama", "mistral", "deepseek", "qwen", "openai", "anthropic")
chk("nessun nome di AI nelle regole", not any(n in scritte.lower() for n in NOMI_AI))

router = leggi("app/ai_router.py")
chk("ai_router aggiunge le regole al prompt", "formato.istruzioni(vocale)" in router)
chk("ai_router importa formato", re.search(r"^from \. import .*\bformato\b", router, re.M))

md = leggi("static/markdown.js")
chk("markdown.js ha normalizzaFormato", "window.normalizzaFormato = function" in md)
chk("le risposte salvate passano da normalizzaFormato", "normalizzaFormato(testo)" in leggi("static/chat-messaggi.js"))
invio = leggi("static/chat-invio.js")
chk("la risposta in arrivo passa da normalizzaFormato (a pezzi, col memo)", "normalizzaFormato(grezzo, vista.memoFormato" in invio)
chk("la risposta in arrivo esce a flusso (e finisce prima di diventare definitiva)",
    "vista.mostrato" in invio and "function finisciDiScrivere" in invio and "finisciDiScrivere(h.vista)" in leggi("static/diretta.js"))

print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
