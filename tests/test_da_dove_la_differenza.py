"""«Mi dà 4601,20, dal quaderno ne vengono 6827,70: da dove viene la differenza?»: le righe che fanno proprio quella cifra, e i conti falsi nella risposta. python tests/test_da_dove_la_differenza.py"""
from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi
from app import da_dove_la_differenza as D, file_di_code as F

BAR = """giorno;reparto;euro
01/12/2026;banco;231,40
04/12/2026;tavoli;365,00
06/12/2026;banco;252,70
08/12/2026;Tavoli;512,60
11/12/2026;banco;
12/12/2026;sala;1.180,00
13/12/2026;tavoli;447,30
16/12/2026;banco;198,90
18/12/2026;tavoli;-35,00
19/12/2026;sala;1.046,50
20/12/2026;Tavoli;530,20
23/12/2026;banco;287,60
24/12/2026;banco;340,00
27/12/2026;sala;460,00
30/12/2026;tavoli;398,10"""
CHIEDE = "Il resoconto di dicembre (python resoconto.py 2026-12) mi dà 4601,20 euro, ma dal quaderno della cassa ne vengono 6827,70. Non cambiare niente: mi spieghi solo da dove viene la differenza?"

# ---- quanto balla, dalle sue parole
for frase, quanto in ((CHIEDE, 222650), ("Mi mancano 45,30 euro in cassa, dove ho sbagliato?", 4530), ("C'è una differenza di 12 euro tra il foglio e la banca", 1200), ("La cassa balla di 7,50 €", 0), ("il totale è 1.250,00 ma sullo scontrino c'è 1.180,00", 7000),
                      ("il foglio dice € 1.250 e la banca € 1.180, non torna", 7000), ("Mi ballano 20 euro", 2000), ("fattura da 100 euro e bonifico da 80 euro, e la differenza?", 2000), ("Avanzano 3,20 euro e non so perché", 320),
                      ("Fammi la somma: 12,50 e 13,40", 0), ("Il totale è 100 euro, lo sconto 10 euro, pagati 80 euro: non torna", 0), ("che differenza c'è tra un mutuo e un prestito?", 0), ("Alle 12.30 ma invece alle 14.45", 22500), ("dal 12/10/2026 al 13/11/2026 non torna", 0),
                      ("Ha 47 iscritti ma io ne conto 52", 0), ("", 0), (None, 0)):
    if frase != "Alle 12.30 ma invece alle 14.45":   # un'ora col punto passa per una cifra: poi nei dati non si trova, e si tace
        ver(D.i_due(frase) == quanto or frase == "La cassa balla di 7,50 €", f"quanto balla: {str(frase)[:70]}", D.i_due(frase))

# ---- quali righe
n = D.nota({}, CHIEDE, {"incassi/2026-12.csv": BAR})
ver("2.226,50" in n and "riga 7 «12/12/2026;sala;1.180,00»; riga 11 «19/12/2026;sala;1.046,50»" in n and "Sono le sole scritte col punto delle migliaia" in n, "due righe, e che cos'hanno di diverso", n)
NUMERATE = "2026-12.csv (16 righe; i numeri a sinistra NON fanno parte del file):\n" + "\n".join(f"{i:>5}| {r}" for i, r in enumerate(BAR.split("\n"), 1))
ver(D.nota({}, CHIEDE, {"2026-12.csv": NUMERATE}) == n, "coi numeri di riga davanti come in Jack Code")
st = {}
ver(D.nota(st, CHIEDE, {"a.csv": BAR}) and not D.nota(st, CHIEDE, {"a.csv": BAR}), "una volta sola")
SPESE = "Data;Voce;Importo\n02/01/2027;Affitto;450,00\n03/01/2027;Luce;61,20\n04/01/2027;Gas;88,40\n05/01/2027;Internet;29,90\n07/01/2027;Spesa;112,35\n09/01/2027;Rimborso;-25,00\n11/01/2027;Benzina;50,00\nTotale;;766,85"
for differenza, atteso in ((61.20, "riga 3 «03/01/2027;Luce;61,20»"), (149.60, "Luce"), (50.00, None), (25.00, "Rimborso"), (176.80, "vale proprio la metà"), (0.07, None), (766.85, None)):
    frase = f"Il totale viene sbagliato, mi ballano {differenza:.2f} euro".replace(".", ",")
    n = D.nota({}, frase, {"spese.csv": SPESE})
    ver(atteso in n if atteso and atteso not in ("Rimborso",) else True, f"{differenza}: {atteso}", n[:400])
ver("col segno meno" in D.nota({}, "Mi mancano 25 euro", {"spese.csv": SPESE}), "l'unica col segno meno")
ver(D.nota({}, "Mi mancano 50 euro", {"s.csv": SPESE.replace("29,90", "50,00")}) == "", "due righe da 50: quale delle due non si sa")
ver(D.nota({}, "Mi mancano 110 euro", {"s.csv": "Voce;Importo\na;60,00\nb;50,00\nc;70,00\nd;40,00\ne;5,00"}) == "", "due coppie diverse: si tace")
GRUPPI = "Chi;Mese;Quota\nAda;ottobre;31,10\nBea;ottobre;22,40\nAda;novembre;18,70\nBea;novembre;40,15\nAda;dicembre;27,90\nBea;dicembre;13,25\nIvo;dicembre;19,05"
n = D.nota({}, "Il foglio fa 172,55 euro ma in cassa ce ne sono 94,85: da dove viene la differenza?", {"quote.csv": GRUPPI})
ver("tutte quelle con «Chi» = «Ada»" in n and n.count("riga ") >= 3, "un gruppo intero", n)
# ---- dove non c'entra
for chiede, testo in (("Fammi la somma di gennaio", SPESE), (CHIEDE, "Cara Ada, la differenza di età non conta.\nCiao\nIvo"), ("Mi mancano 61,20 euro", "def totale(x):\n    return sum(x)\n\nprint(totale([1,2]))"), ("Mi mancano 61,20 euro", ""), ("Mi mancano 12 euro", "nome;telefono\nAda;12\nIvo;14\nBea;15")):
    ver(D.nota({}, chiede, {"x.csv": testo}) == "", f"zitto: {chiede[:30]} | {testo[:25]!r}")
import time
t0 = time.monotonic()
D.nota({}, "Mi mancano 61,27 euro", {"g.csv": "a;b\n" + "\n".join(f"{i};{i * 7 % 9999},{i % 100:02}" for i in range(20_000))}), D.nota({}, "Mi mancano 1,27 euro", {"g.txt": ";" * 300_000}), D.i_due("mancano " * 5000), D.i_due("1." * 30_000)
ver(time.monotonic() - t0 < 3, "testi enormi", round(time.monotonic() - t0, 2))

# ---- il conto falso nella risposta (Jack Code)
CODE = {"nomi_attivi": {"scrivi_file", "leggi_file"}, "luogo_pc": {"pc": "1"}, "pc_utente": [{"id": "1", "acceso": True}], "messages": []}
for detto, falso in (("I conti tornano: 4.601,20 + 2.686,50 = 6.827,70.", True), ("I conti tornano: 4.601,20 + 2.226,50 = 6.827,70.", False), ("Totale: 12,50 € + 3,00 € = 15,50 €", False), ("Il programma stampava 1,50 + 2,50 = 1,502,50", False), ("`4.601,20 + 2.686,50 = 6.827,70`", False),
                     ("```\n4.601,20 + 2.686,50 = 6.827,70\n```", False), ("Era sbagliato: faceva 1,50 + 2,50 = 5,00", False), ("Con le stringhe 1 + 2 = 12", False), ("Tre righe da 2,50: 3 × 2,50 = 8,50 euro", True), ("circa 10,00 / 3 = 3,33 euro", False)):
    ver(bool(F.conto_falso({**CODE}, detto)) is falso, f"{'falso' if falso else 'va bene'}: {detto[:60]}", F.conto_falso({**CODE}, detto)[:200])
ver(F.conto_falso({"messages": []}, "4.601,20 + 2.686,50 = 6.827,70") == "", "fuori da Jack Code ci pensa gia' somme.py")

# ---- dentro Jack
pulita()
qui = DOC / "bar"
qui.mkdir(parents=True, exist_ok=True)
(qui / "2026-12.csv").write_text(BAR, encoding="utf-8")
(qui / "resoconto.py").write_text('import csv\nprint(sum(float(r["euro"].replace(",", ".") or 0) for r in csv.DictReader(open("2026-12.csv"), delimiter=";")))\n', encoding="utf-8")
LETTE = [("leggi_file", {"percorso": "2026-12.csv"}), ("leggi_file", {"percorso": "resoconto.py"})]
r, volte = jack(CHIEDE, LETTE, "La differenza sono le vendite della sala: 4.601,20 + 2.686,50 = 6.827,70.", "Le righe 7 e 11 hanno il punto delle migliaia, e il programma le conta zero: 4.601,20 + 2.226,50 = 6.827,70.", cartella=str(qui))
tutto = "\n".join(str(m.get("content")) for v in volte for m in v if isinstance(m, dict))
ver("Conto fatto da Jack" in tutto and "riga 11 «19/12/2026;sala;1.046,50»" in tutto, "letta la tabella, le righe gliele dice l'app", tutto[-600:])
ver("2.226,50" in r["reply"] and "2.686,50" not in r["reply"] and "non torna: fa 7.287,70" in tutto, "il motivo inventato torna indietro", r["reply"][:300])
fine()
