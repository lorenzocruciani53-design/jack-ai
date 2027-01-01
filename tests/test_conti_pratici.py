"""I conti pratici dati all'AI insieme alla domanda (app/conti_pratici.py, 1/1/2027): giusti, e zitti quando non sono sicuri."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_SFONDO="", AMMINISTRATORI="")
os.environ.setdefault("SECRET_KEY", "t")
import pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import conti_comuni as C, conti_detti, conti_pratici as P

male = []
def chk(nome, c, extra=""):
    print("OK  " if c else "FAIL", nome, "" if c else repr(extra)[:300])
    male.extend([] if c else [nome])

for chiesto, dentro in {
    "dividi 120 euro in 4 ma uno paga doppio": ("24 €", "48 € lui"), "dividi 300 euro tra 3 fratelli, al più piccolo la metà degli altri": ("120 €", "60 € lui"),
    "siamo in 5 e dobbiamo dividere 82 euro, 2 sono bambini e pagano la metà": ("20,50 €", "10,25 €"), "il prezzo scontato del 20% è 64 euro, quanto costava prima?": ("80 €",),
    "3x2 sui detersivi da 4,50, ne prendo 6 quanto spendo?": ("18 €", "27 €"), "se 3 operai fanno un muro in 8 ore, 4 operai quanto ci mettono?": ("6 ore",), "se 2 imbianchini finiscono in 6 giorni, 3 imbianchini?": ("4 giorni",),
    "media ponderata: 28 da 6 cfu e 24 da 12 cfu": ("25,33", "92,89"), "una piscina 8x4 profonda 1,5 metri quanti litri contiene?": ("48.000 litri",), "quante piastrelle 30x30 per una stanza di 4x5 metri?": ("223", "246"),
    "aumento del 10% e poi sconto del 10% su 200 euro, torno a 200?": ("198 €", "non si torna"), "parcheggio 2,50 la prima ora e 1,50 le successive, sto 4 ore": ("7 €",),
    "mio figlio ha 8 anni e io 41, tra quanti anni avrò il doppio della sua età?": ("fra 25 anni",),
}.items():
    note = C.fatti(chiesto)
    chk(chiesto[:70], note and all(d in note[0] for d in dentro), note)

for chiesto in ("devo imbiancare una stanza 4x5 alta 2,70, due mani, la pittura fa 10 mq al litro: quanti litri?", "dividi 120 euro in 4 rate", "compro 3 magliette a 15 euro l'una, la terza a metà prezzo", "dividi 90 euro in 3, a metà mese",
                "quanto costava prima il pane?", "3x2 metri di tappeto a 40 euro", "ha 8 anni e io 41"):
    chk(f"zitto: {chiesto[:60]}", P.fatti(C._liscia(chiesto)) == [], P.fatti(C._liscia(chiesto)))
for chiesto in ("dividi 120 euro in 4 ma uno paga doppio", "il 15% di mancia su 64 euro diviso in 2", "dividi 300 euro tra 3 fratelli, al più piccolo la metà degli altri"):
    chk(f"non dice la divisione secca: {chiesto[:50]}", not any("diviso" in n for n in conti_detti.fatti(chiesto)), conti_detti.fatti(chiesto))
t = time.time()
for x in ("dividi 9 in 4 " * 40, "1x1 " * 140, "sconto 5% poi " * 40, "28 da 6 " * 70 + "media cfu", "ha 8 anni io " * 45):
    C.fatti(x[:590])
chk("i testi strani non lo rallentano", time.time() - t < 1, time.time() - t)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
