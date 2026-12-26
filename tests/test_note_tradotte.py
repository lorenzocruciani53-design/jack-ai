"""«Attenzione: ho solo guardato…» in fondo a una risposta in inglese: la nota dell'app e' nella lingua della risposta (app/note_tradotte.py, 26/12/2026). Niente AI, niente rete."""
import ast
import os
import sys
from pathlib import Path

os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import note_tradotte as N, verita  # noqa: E402

RADICE, ok, fatte = Path(__file__).resolve().parent.parent, True, 0


def ver(cond, cosa, dettagli=""):
    global ok, fatte
    fatte += 1
    ok &= bool(cond)
    if not cond:
        print("FAIL", cosa, "  ->", str(dettagli)[:700])


RISPOSTE = {"en": "I opened the folder and I read the three files that you have on the desktop.", "de": "Ich habe den Ordner geöffnet und die drei Dateien gelesen, die auf dem Schreibtisch sind.",
            "fr": "J'ai ouvert le dossier et j'ai lu les trois fichiers que vous avez sur le bureau.", "es": "He abierto la carpeta y he leído los tres archivos que tienes en el escritorio.",
            "pt": "Abri a pasta e li os três ficheiros que você tem na área de trabalho, não há mais nada."}
IT = "Ho aperto la cartella e ho letto i tre file che hai sul desktop."


def piena(frase, valori=("Salva & chiudi", "relazione finale.txt", "Rossi | 12")):
    for v in valori:
        frase = frase.replace("«{}»", f"«{v}»", 1)
    return frase.replace("{}", "«12 €» e «13,5»")


# ---- ogni nota, in ogni lingua
for f in (*N.FRASI, *N.PEZZI):
    ver(len(f) == 6 and all(isinstance(x, str) and x for x in f) and len({x.count("{}") for x in f}) == 1, "sei lingue, con gli stessi valori da riempire", f)
for f in N.FRASI:
    it = piena(f[0])
    for lingua, risposta in RISPOSTE.items():
        t = N.nella_sua(risposta + "\n\n" + it, "")
        ver(t.startswith(risposta + "\n\n") and it not in t and "{}" not in t and all(v in t for v in ("Salva & chiudi", "relazione finale.txt", "Rossi | 12") if v in it), f"{lingua}: {f[0][:60]}", t[-300:])
    ver(N.nella_sua(IT + "\n\n" + it, "") == IT + "\n\n" + it, f"in italiano resta com'e': {f[0][:60]}")
ver(N.tradotta("Attenzione: «Glutine» non è spuntata, «Latte» è ancora spuntata.", "en") == "Note: “Glutine” isn't ticked; “Latte” is still ticked.", "due caselle insieme", N.tradotta("Attenzione: «Glutine» non è spuntata, «Latte» è ancora spuntata.", "en"))
misto = "Attenzione: restano da spostare in «Foto 2026»: «a.jpg», «b; c.jpg»; ho spostato anche «c.pdf», che non volevi toccati."
ver("“a.jpg”" in N.tradotta(misto.replace("b; c", "b"), "en") and "you didn't want touched" in N.tradotta(misto.replace("b; c", "b"), "en"), "file rimasti fuori e file toccati", N.tradotta(misto, "en"))
ver(N.nella_sua(verita._NON_FATTO, "rename the files in my folder please").startswith("I didn't do it"), "solo la nota: vale la lingua della richiesta", N.nella_sua(verita._NON_FATTO, "rename the files in my folder please"))
ver(N.nella_sua(verita._NON_FATTO, "rinomina i file della cartella") == verita._NON_FATTO, "chiesto in italiano: in italiano")
ver(N.nella_sua("Otworzyłem folder i przeczytałem trzy pliki, które masz na pulpicie, i to wszystko.\n\nAttenzione: ho solo guardato. Sul computer non ho cambiato niente.").endswith("on the computer."), "una lingua che non c'e': l'inglese")
ver(N.nella_sua("Открыл папку и прочитал три файла.\n\nAttenzione: ho solo guardato. Sul computer non ho cambiato niente.").endswith("on the computer."), "e per chi scrive in russo")
for strana in ("", None, "Attenzione: ", "Attenzione: qualcosa che non conosco.", "Attenzione: il cane morde.\n\nI read the file."):
    ver(N.nella_sua(strana, "please") == strana, "quello che non conosce non lo tocca", strana)

# ---- nessuna nota dimenticata: i pezzi scritti nel codice devono essere tutti qui
TUTTE = " ".join(f[0] for f in (*N.FRASI, *N.PEZZI))
for modulo in ("fine_lavoro", "ai_router", "mai_salvato", "nessuno_fuori", "quello_giusto", "spunte", "appunti_interi", "in_ordine", "quanti_nel_modulo", "due_colonne", "un_file_per_riga", "mai_aperti"):
    for nodo in ast.walk(ast.parse((RADICE / "app" / f"{modulo}.py").read_text(encoding="utf-8"))):
        if not isinstance(nodo, (ast.Return, ast.Assign)) or not nodo.value or not any(isinstance(x, ast.Constant) and isinstance(x.value, str) and "Attenzione: " in x.value for x in ast.walk(nodo.value)):
            continue
        for x in ast.walk(nodo.value):
            if isinstance(x, ast.Constant) and isinstance(x.value, str) and len(pezzo := x.value.replace("\n", "").replace("Attenzione: ", "").strip(" .,:;«»")) > 7 and " " in pezzo:
                ver(pezzo in TUTTE, f"{modulo}.py: questa nota manca in app/note_tradotte.py", pezzo)
for nome in ("_NOTA_ONESTA", "_NOTA_TOLTA", "_NOTA_PROMESSA", "_NON_FATTO", "_NON_HO_GUARDATO", "_FATTO_IN_PARTE", "_NON_ONLINE", "_NON_RISULTA"):
    ver(getattr(verita, nome) in {f[0] for f in N.FRASI}, f"verita.{nome} e' tradotta", getattr(verita, nome))
print(f"{fatte} controlli\n" + ("TUTTO OK" if ok else "CI SONO ERRORI"))
sys.exit(0 if ok else 1)
