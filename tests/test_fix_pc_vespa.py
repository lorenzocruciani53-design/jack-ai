"""Correzioni del 21/12 (la Vespa in Paint): Jack non chiede il dettaglio prima di disegnare (dal 23/12 lo chiede l'app coi
pulsanti mentre lui disegna, e da solo non sceglie mai «basso»: test_attese.py), non scrive i nomi dei
suoi strumenti nelle risposte, non dice «ho chiuso Paint» se Paint e' ancora aperto, e il primo colore in Paint
appena aperto ha piu' tentativi. Niente PC vero, niente AI vera."""
import asyncio, os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="",
                  NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="", CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="", SECRET_KEY="t",
                  JACK_PERSONALE="")
from app import ai_router, collegamento_pc, disegno, istruzioni

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


# --- niente domande sul dettaglio, si parte subito
dettaglio = ai_router._DETTAGLIO_DISEGNO["description"]
ver("lascialo VUOTO" in dettaglio and "Non sceglierlo mai tu e non chiederlo" in dettaglio, "il dettaglio del disegno l'AI non lo chiede e non lo sceglie", dettaglio)
ver("mettiti SUBITO al lavoro" in ai_router.SYSTEM_PROMPT_BASE if hasattr(ai_router, "SYSTEM_PROMPT_BASE")
    else "mettiti SUBITO al lavoro" in open(istruzioni.__file__, encoding="utf-8").read(), "regola: foto e disegni subito")

# --- i nomi degli strumenti non arrivano all'utente
s = ai_router.senza_nomi_strumenti
assert s("Vuoi usare la mail (posta_a_tanti) o il testo da copiare?") == "Vuoi usare la mail o il testo da copiare?", s("Vuoi usare la mail (posta_a_tanti) o il testo da copiare?")
ver(s("Ho chiuso Paint. Uso il comando `pc_premi_tasti` per chiudere.") == "Ho chiuso Paint.", "frase col comando tolta")
ver(s("Sto usando genera_immagine e poi te la mostro. Ecco la foto!") == "Ecco la foto!", "anche senza apici")
codice = "Ecco:\n```python\ndef genera_immagine():\n    pass\n```\nFatto."
ver(s(codice) == codice, "nel codice non si tocca niente")
ver(s("La variabile nome_file va bene.") == "La variabile nome_file va bene.", "parole con _ che non sono strumenti restano")
ver(s("Ciao!") == "Ciao!", "risposta normale uguale")
ver(s("Apro la pagina con `pc_finestre` e cerco lì.") == "Apro la pagina e cerco lì." and s("Lo guardo usando lo strumento pc_comando.") == "Lo guardo.", "via anche il «con» davanti al nome (28/12/2026)", (s("Apro la pagina con `pc_finestre` e cerco lì."), s("Lo guardo usando lo strumento pc_comando.")))
ver("pc_" not in ai_router._chiudi({"media": [], "messages": []}, "Chiudo Paint. (pc_premi_tasti alt+f4)\nFatto.")["reply"],
    "la risposta finale passa dalla pulizia")

# --- «ho chiuso Paint» solo se si e' chiuso
titoli = []


async def chiedi_finto(utente, pc_id, azione, a=None, attesa=60):
    return {"ok": True, "titolo": titoli[0]}

PAINT = {"ok": True, "titolo": "Senza titolo - Paint"}

collegamento_pc.chiedi = chiedi_finto
titoli[:] = ["Senza titolo - Paint"]
avviso = asyncio.run(ai_router._ancora_aperta({"username": "u"}, "pc", PAINT))
ver("ANCORA APERTA" in avviso and "salvare" in avviso, "Paint ancora davanti: il modello lo sa", avviso)
titoli[:] = ["Esplora file"]
ver(asyncio.run(ai_router._ancora_aperta({"username": "u"}, "pc", PAINT)) == "", "chiusa davvero: nessun avviso")
for t in ("alt+f4", "ctrl+w", "alt + f4", "cmd+q"):
    ver(ai_router._TASTI_CHIUDI.fullmatch(t), f"{t} e' una chiusura")
ver(not ai_router._TASTI_CHIUDI.fullmatch("ctrl+s"), "ctrl+s no")

# --- Paint appena aperto: il primo colore ha piu' tentativi
sorgente = open(disegno.__file__, encoding="utf-8").read()
ver("for prova in range(4):" in sorgente, "quattro tentativi per il colore")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
