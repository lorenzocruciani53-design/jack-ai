"""Il codice si scrive in chat, con ogni piano (2/1/2027, Lorenzo: «anche Jack normale può scrivere codice»).

La carta di Plus diceva «Jack Code: crei siti, giochi e programmi», l'Assistenza a «programmare» rispondeva «è compreso da Plus in su», e all'AI, insieme a «scrivimi un codice che rinomina
i file di una cartella», arrivavano i paragrafi su Jack Code. Chi ha Gratis veniva mandato la' per una cosa che Jack fa in chat."""
import os
import pathlib
import re
import sys

os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="prova", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="",
                  CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", SECRET_KEY="t")
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
from app import ai_router, assistenza, crediti  # noqa: E402

ok = True


def chk(nome, c, extra=""):
    global ok
    print("OK  " if c else "FAIL", nome, "" if c else extra)
    ok &= bool(c)


def titoli(testo):
    return [p.strip()[:60] for p in testo.split("\n\n") if re.match(r"\s*(?:JACK CODE|PIANI E JACK CODE)", p)]


for d in ("scrivimi un codice python che rinomina i file di una cartella", "sai scrivere codice?", "mi scrivi il codice html di una pagina con un timer?", "mi fai un programma per gestire il magazzino?",
          "correggi questo codice: for i in range(10) print(i)", "write me a python script that sorts the files in a folder"):
    chk(f"«{d[:45]}»: niente Jack Code", not titoli(ai_router.novita_per(d)), titoli(ai_router.novita_per(d)))
for d in ("cos'è Jack Code?", "come collego il mio pc a Jack Code?", "quali piani ci sono e quanto costano gli abbonamenti?"):
    chk(f"«{d[:45]}»: Jack Code c'e'", titoli(ai_router.novita_per(d)))
chk("in Jack Code le sue regole restano", len(titoli(ai_router.novita_per("scrivimi un codice che rinomina i file", in_code=True))) >= 4)

base = ai_router.novita_per("ciao")
chk("la chat lo sa: il codice con ogni piano", "qui in chat, con ogni piano (mai mandare a Jack Code o Plus)" in base)
code = ai_router._prompt_per_code(base)
chk("in Jack Code dice dei file veri", "in Jack Code scrivi i file" in code and "qui in chat, con ogni piano" not in code)

crediti._UTENTE.set({"username": "anna", "piano": "gratis", "claude": False})
chk("chi ha Gratis non viene mandato a Plus per il codice", "glieli fai tu qui in chat, anche con Gratis" in ai_router.situazione_per_jack(), ai_router.situazione_per_jack())
crediti._UTENTE.set(None)
chk("l'Assistenza lo sa", "si chiedono a Jack in chat, con ogni piano, anche Gratis" in assistenza.conoscenza())

pagina = (RADICE / "static" / "impostazioni.js").read_text(encoding="utf-8")
chk("la carta di Plus non si prende siti e programmi", "crei siti, giochi e programmi" not in pagina and "Uno spazio per creare siti" not in pagina)
gratis = pagina[pagina.index('{ id: "gratis", nome: "Gratis"'):pagina.index('{ id: "plus", nome: "Plus"')]
chk("la carta di Gratis dice del codice", "Scrive e corregge codice e programmi" in gratis)
code_faq = re.search(r'\{ id: "code", .*?parole: (\[.*?\])', pagina)[1]
chk("«programmare» nell'Assistenza non porta a Jack Code", "programm" not in code_faq and '{ id: "programmare"' in pagina, code_faq)
sito = (RADICE / "static" / "sito-piani.html").read_text(encoding="utf-8")
chk("anche sul sito", "Scrive e corregge codice e programmi" in sito[sito.index("<h3>Gratis</h3>"):sito.index("<h3>Plus</h3>")])
manca = [f.stem for f in (RADICE / "static" / "lingue").glob("*.js") if any(f'"{x}"' not in f.read_text(encoding="utf-8") for x in
         ("Scrive e corregge codice e programmi", "Jack può scrivere codice?", "Jack Code: lavora sul tuo computer, nei tuoi file"))]
chk("tradotto in tutte le lingue", not manca, manca)
sys.exit(0 if ok else 1)
