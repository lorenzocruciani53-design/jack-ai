"""scripts/estrai_frasi.py legge i .js come il browser: un apice dentro un'espressione regolare, una stringa con
«/*» dentro (come «image/*»), un commento in coda alla riga con degli apostrofi, le stringhe dentro ${...} dei
template e i selettori CSS non gli fanno piu' perdere o inventare frasi. Legge soltanto: non scrive _frasi.json."""
import importlib.util
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True  # nella cartella scripts/ questa prova non lascia niente
spec = importlib.util.spec_from_file_location("estrai_frasi_aggancio", str(RADICE / "scripts" / "estrai_frasi.py"))
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)

conti = {"ok": 0, "fail": 0}


def ver(c, m, extra=""):
    conti["ok" if c else "fail"] += 1
    print("OK  " if c else "FAIL", m, "" if c else extra)


def frasi_di(src: str) -> set[str]:
    trovate = set()
    for _apice, s in E.stringhe_js(src):
        for p in E._pezzi(s):
            if E._buona(p):
                trovate.add(p)
    return trovate


# (1) apice rovescio e virgolette dentro un'espressione regolare
f = frasi_di('const r = /[`"\']/g;\nmostra("Prima frase dopo la regola.");\nconst x = a.replace(/"/g, "");\nmostra(`Seconda frase, ${n} volte.`);')
ver({"Prima frase dopo la regola.", "Seconda frase, {} volte."} <= f, "(1) dopo un'espressione regolare con apici le frasi si trovano", f)
f = frasi_di('if (!/^\\d+$/.test(v)) mostra("Scrivi solo numeri.");\nreturn /`/.test(t) ? "Ha un apice rovescio." : "Niente.";')
ver({"Scrivi solo numeri.", "Ha un apice rovescio."} <= f, "(1) regola dopo «!(» e dopo return", f)
f = frasi_di('const meta = larghezza / 2, terzo = altezza / 3;\nmostra("Divisione, non regola.");')
ver("Divisione, non regola." in f, "(1) una divisione non e' presa per una regola", f)

# (2) «/*» dentro una stringa non e' l'inizio di un commento
f = frasi_di('input.accept = "image/*";\nmostra("Scegli una foto dalla galleria.");\nconst t = "video/*"; // fine */\nmostra("Ancora una frase.");')
ver({"Scegli una foto dalla galleria.", "Ancora una frase."} <= f, "(2) dopo «image/*» le frasi non si perdono", f)

# (3) commenti in coda alla riga con apostrofi: niente frasi finte
f = frasi_di("x = 1; // l'utente non c'e' piu': e' uscito\nmostra(\"Frase vera.\"); /* un'altra nota com'e' */\n")
ver(f == {"Frase vera."}, "(3) i commenti in coda alla riga non diventano frasi", f)

# (4) le stringhe dentro ${...} dei template
f = frasi_di('el.innerHTML = `<b>${pronto ? "Tutto pronto." : `Mancano ${n} passi.`}</b> ${esc(nome || "Senza nome")}`;')
ver({"Tutto pronto.", "Mancano {} passi.", "Senza nome"} <= f, "(4) le frasi dentro ${...}, anche in un template dentro un template", f)
f = frasi_di('t = `Hai aperto Jack su ${pc ? `<b>${pc}</b>` : `un computer ${tipo}`.trim()}. Collegalo da qui.`;')
ver("Hai aperto Jack su {}. Collegalo da qui." in f and not any(".trim()" in x for x in f), "(4) il template intero resta una frase sola", f)

# (5) selettori e pezzi di codice non sono frasi
f = frasi_di('document.querySelector(".riga.utente:last-of-type .msg"); q("#btn-cerca kbd"); q(".imp-azioni .imp-btn:last-child");'
             'q("header .marchio"); q(":scope > .menu-mic-voce"); q(".tm-doc-riga:last-child input");')
ver(not f, "(5) i selettori CSS non sono frasi", f)
ver(E._buona("Vai su jack.it per scaricarla.") and E._buona("Nota: è gratis.") and E._buona("Ciao."),
    "(5) ma le frasi vere con punti e due punti restano")

# Il file vero: frasi note si trovano, i difetti di prima non ci sono piu'
tutte = set(E.frasi())
ver(len(tutte) > 3000, "la raccolta sui file veri trova migliaia di frasi", len(tutte))
finte = [x for x in tutte if x.startswith((").", "); ", ".trim()", ": esc(", ": \"\"}")) or x in ("#btn-cerca kbd", "header .marchio", "editor c")]
ver(not finte, "nessun pezzo di codice o selettore tra le frasi dei file veri", finte[:5])
ver("Hai aperto Jack su {}. Collegalo: Jack ci lavora anche quando gli scrivi da qui." in tutte,
    "il template con un template dentro (jackcode.js) e' una frase intera")
ver(not list((RADICE / "scripts" / "__pycache__").glob(f"estrai_frasi*.{sys.implementation.cache_tag}.pyc")),
    "la prova non lascia file")

print(f"\n{conti['ok']} ok, {conti['fail']} falliti")
sys.exit(1 if conti["fail"] else 0)
