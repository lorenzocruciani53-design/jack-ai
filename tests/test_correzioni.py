"""«Correggi questo testo»: l'elenco di che cosa e' cambiato lo fa il programma, che ha davanti le due versioni (correzioni.py, 24/12/2026). Frasi inventate,
niente rete. Uso: python tests/test_correzioni.py"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import correzioni as C, formato  # noqa: E402

male = []


def ver(cosa, bene, *altro):
    if not bene:
        male.append(cosa)
        print("FAIL", cosa, *altro)


def righe(risposta, domanda):
    return [r[2:] for r in C.sistema(risposta, domanda).split("```")[-1].strip().split("\n") if r.startswith("- ")]


def testo(risposta, domanda):
    return C.sistema(risposta, domanda).split("```")[1].removeprefix("testo\n").strip()


# ---------------------------------------------------------------------------------- l'elenco dice la verita'
D = "correggi: ciao marco, ti scrivo perche non o ricevuto il pacco, sai dirmi qual'è il problema?"
R = "```testo\nCiao Marco, ti scrivo perché non ho ricevuto il pacco: sai dirmi qual è il problema?\n```\n\n"
fatte = righe(R + "- perche → perché (accento grave)\n- pacco → pacco (doppia c)", D)
ver("le parole cambiate ci sono tutte", all(any(p in r for r in fatte) for p in ("perché (manca l'accento)", "ho ricevuto", "qual è", "Marco")), fatte)
ver("quelle non cambiate no", not any(r.startswith("pacco → pacco") for r in fatte), fatte)
ver("«e» da sola non si ritrova: c'e' la parola accanto", any(r.startswith("o ricevuto → ho ricevuto") or r.startswith("non o → non ho") for r in fatte), fatte)
ver("il motivo che sa solo l'AI resta", righe("```testo\nSe io fossi ricco comprerei una barca.\n```\n\n- sarei → fossi (con «se» ci vuole il congiuntivo)", "mi correggi questa frase? se io sarei ricco comprerei una barca")[-1]
    .endswith("(con «se» ci vuole il congiuntivo)"))
ver("l'inglese: la riga dell'AI e' vera e dice di piu'", righe("```testo\nHe doesn't have a car\n```\n\n- don't has → doesn't have (terza persona)", "correggimi: He don't has a car") == ["don't has → doesn't have (terza persona)"])
senza = C.sistema("```testo\nDomani vado dal dentista alle nove.\n```\n\n- nove → nove (corretto)", "controlla se ci sono errori: Domani vado dal dentista alle nove.")
ver("se non c'era niente da correggere lo dice", senza.endswith("Non ho trovato errori: il testo è come l'avevi scritto."), senza)

# ---------------------------------------------------------------------------------- l'AI ci ripensa
due = "```testo\nSabato c'è la festa di Luca, portiamo i dolcie le bibite.\n```\n\nAspetta, devo essere preciso sul testo originale:\n\n```testo\nSabato c'è la festa di Luca, portiamo i dolci e le bibite.\n```\n\n- ce → c'è"
d2 = "mi trovi gli errori? Sabbato ce la festa di Luca, portiamo i dolci e le bibbite"
ver("resta una versione sola, l'ultima", C.sistema(due, d2).count("```") == 2 and "dolci e le" in testo(due, d2) and "Aspetta" not in C.sistema(due, d2), C.sistema(due, d2))
ver("e l'elenco e' completo", len(righe(due, d2)) == 3, righe(due, d2))

# ---------------------------------------------------------------------------------- quello che non si tocca
ver("il codice resta com'e'", C.sistema("```python\nprint('ciao')\n```\n- manca la parentesi → aggiunta", "correggi questo script python: print('ciao'") == "```python\nprint('ciao')\n```\n- manca la parentesi → aggiunta")
libera = "```testo\nHo comprato il pane.\n```\n\nSe vuoi lo scrivo più formale."
ver("senza elenco dell'AI non se ne aggiunge uno", C.sistema(libera, "correggilo") == libera, C.sistema(libera, "correggilo"))
ver("un consiglio sotto resta", "più formale" in C.sistema(R + "- perche → perché\n\nSe vuoi lo scrivo più formale.", D))
ver("senza riquadro non cambia niente", C.sistema("Non ci sono errori.", D) == "Non ci sono errori.")
for strano in (None, 3, "", "```", "```testo\n```", "- a → b"):
    C.sistema(strano, D), C.sistema(R, strano), C.sistema(strano, strano)
ver("un testo cambiato troppo non e' una correzione", C.cambi("vieni domani a cena da noi alle otto", "La invitiamo cortesemente presso la nostra abitazione domani sera") is None)
ver("due lettere bastano per togliere un errore rimasto", testo("```testo\nShe go to school every day.\n```\n- go → goes (terza persona)", "correggi: she go to school every day") == "She goes to school every day.")

# ---------------------------------------------------------------------------------- in fretta
da = time.perf_counter()
lungo = "la casa e bella, il cane dorme sul divano e il gatto no. " * 80
C.sistema("```testo\n" + lungo.replace(" e bella", " è bella") + "\n```\n- e → è", "correggi: " + lungo)
for x in ("a " * 3000, "→" * 3000, "- a → b\n" * 800, "```testo\n" * 400, "'" * 4000, "(" * 3000, "- ( → (\n" * 600):
    C.sistema(x, "correggi: " + x), C.sistema("```testo\n" + x + "\n```\n- a → b", "correggi: " + x)
ver("veloce anche coi testi strani", time.perf_counter() - da < 2.5, round(time.perf_counter() - da, 2))
router = (Path(__file__).resolve().parent.parent / "app" / "ai_router.py").read_text(encoding="utf-8")
ver("alla fine della risposta passa di qui", 'content = correzioni.sistema(content, stato["chiesto"])' in router and "formato.applica_correzioni(" not in router and callable(formato.applica_correzioni))

print("TUTTO OK" if not male else f"{len(male)} cose da sistemare")
sys.exit(bool(male))
