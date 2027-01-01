"""Lavori precisi su un testo o un elenco (app/testi_piccoli.py, 1/1/2027)."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_SFONDO="", AMMINISTRATORI="")
os.environ.setdefault("SECRET_KEY", "t")
import itertools, pathlib, re, sys, time
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
from app import a_caso, testi_piccoli as T

male = []
def chk(nome, c, extra=""):
    print("OK  " if c else "FAIL", nome, "" if c else repr(extra)[:300])
    male.extend([] if c else [nome])

blocco = lambda x: f"```testo\n{x}\n```"
for chiesto, atteso in {
    "sostituisci la parola cane con gatto: il cane dorme. Cane e canestro": blocco("il gatto dorme. Gatto e canestro") + "\nL'ho cambiata 2 volte.", "quante volte c'è la parola casa in: casa mia, casale e Casa tua": "**2** volte, e altre 1 dentro parole più lunghe.",
    "estrai le email da questo testo: scrivi a ada@esempio.it o leo@esempio.it.": blocco("ada@esempio.it\nleo@esempio.it"), "estrai i numeri da: ho 3 cani, 12 gatti e 1.250,50 euro": blocco("3\n12\n1.250,50"),
    "estrai i numeri di telefono da: chiama 333 1234567 o 06 1234567": blocco("333 1234567\n06 1234567"), "estrai i link da: vedi https://esempio.it/a, grazie": blocco("https://esempio.it/a"), "estrai le email da: nessuna qui": "Lì dentro non ce ne sono.",
    "togli gli accenti: perché così": blocco("perche cosi"), "togli gli a capo: uno\ndue\n\ntre": blocco("uno due tre"), "togli la punteggiatura: ciao, come stai?": blocco("ciao come stai"), "togli le emoji: ciao 😀 bello": blocco("ciao bello"),
    "maiuscola a ogni parola: ada d'ambra": blocco("Ada D'Ambra"), "inverti l'ordine delle parole: io vado a casa": blocco("casa a vado io"), "numera queste righe: pane, latte, uova": blocco("1. pane\n2. latte\n3. uova"),
}.items():
    r = T.risposta(chiesto)
    chk(chiesto[:60].replace("\n", "|"), r == atteso, r)
r = T.risposta("qual è la percentuale di ogni voce: affitto 650, spesa 320,50, bollette 110")
chk("le quote", "| Spesa | 320,50 € | 29,7% |" in r and "**1.080,50 €**" in r, r)
chk("la tabella delle spese ha il totale", "**1.080 €**" in T.risposta("fammi una tabella con le spese: affitto 650, spesa 320, bollette 110"))
r = T.risposta("mescola questi nomi: Ada, Leo, Mia")
chk("mescolare non perde nessuno", sorted(r.split("\n")[1:-1]) == ["Ada", "Leo", "Mia"], r)
for nomi in (["Ada", "Leo", "Mia"], ["Ada", "Leo", "Mia", "Ugo"], ["Ada", "Leo", "Mia", "Ugo", "Eva", "Tea", "Ivo"]):
    r = T.risposta(f"calendario torneo tra {', '.join(nomi)} tutti contro tutti")
    partite = [frozenset(x) for x in re.findall(r"- (\w+) – (\w+)", r)]
    giornate = [re.findall(r"- (\w+) – (\w+)", g) for g in r.split("**Giornata")[1:]]
    chk(f"il girone a {len(nomi)}: ognuno con tutti una volta, mai due partite insieme", sorted(map(sorted, partite)) == sorted(map(sorted, itertools.combinations(nomi, 2)))
        and all(len(set(sum(g, ()))) == 2 * len(g) for g in giornate), r)
for altro in ("sostituisci il latte con l'acqua nella ricetta", "torneo tra 8 squadre", "estrai le email dal pdf", "numera le pagine", "togli i numeri", "fammi una tabella delle spese", "quante volte c'è il sole?", "abbinamenti tra vino, pesce e carne", None, 3, ""):
    chk(f"non e' suo: {altro!r}", T.risposta(altro) == "", T.risposta(altro))
chk("estrarre da un testo non e' un sorteggio", a_caso.risposta("estrai i numeri da: ho 3 cani e 12 gatti") == "" and a_caso.risposta("estrai le date da: 3 maggio, 4 giugno") == "")
chk("i sorteggi restano", all(a_caso.risposta(x) for x in ("estrai un nome da: Ada, Leo, Mia", "estrai a sorte: Ada, Leo, Mia", "estrai un numero tra 1 e 90", "estrai il vincitore tra Ada, Leo e Mia")),
    [x for x in ("estrai un nome da: Ada, Leo, Mia", "estrai a sorte: Ada, Leo, Mia", "estrai un numero tra 1 e 90", "estrai il vincitore tra Ada, Leo e Mia") if not a_caso.risposta(x)])
frasi = set()
for f in [*RADICE.glob("scripts/**/*.json"), *RADICE.glob("app/manuale_dati/*.json")]:
    frasi |= set(re.findall(r'"((?:[^"\\]|\\.){8,300})"', f.read_text(encoding="utf-8", errors="replace")))
prese = [x for x in frasi if T.risposta(x)]
chk(f"su {len(frasi)} frasi vere ne prende poche", len(prese) < 25, prese[:12])
print("   ", [x[:80] for x in prese[:12]])
t = time.process_time()
for x in ("estrai le email da: " + "a.b" * 1800, "estrai i numeri di telefono da: " + "333 " * 1400, "togli gli a capo: " + " \n" * 2900, "sostituisci a con b: " + "a " * 2900, "fammi una tabella delle spese: " + "a 1, " * 1100 + "!",
          "torneo tra " + "a, " * 390, "numera queste righe: " + " " * 5900, "sostituisci " + " " * 5900, "togli le emoji: " + " " * 5900):
    T.risposta(x)
chk("i testi strani non lo rallentano", time.process_time() - t < 3, time.process_time() - t)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
