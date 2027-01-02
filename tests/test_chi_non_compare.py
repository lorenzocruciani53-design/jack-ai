"""Il programma gira, e qualcuno dei dati non compare: lo dice l'app. python tests/test_chi_non_compare.py"""
import sys
import time

from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi
from app import chi_non_compare as C

GARA = "vela;barca;tempo\n3;Gambero Storto;1:01:44\n7;La Zia Pina;58:12\n14;Bugliolo;RIT\n5;Tre Mozzi;59:03\n11;Mezza Cima;1:20:09\n2;Pane e Sarde;1:00:00\n8;Vento Contro;RIT\n9;Il Sughero;1:04:27\n"
MALE = " 1. Pane e Sarde 1:00:00\n 2. Gambero Storto 1:01:44\n 3. Il Sughero 1:04:27\n 4. Mezza Cima 1:20:09"
chi = lambda testo, uscita: [x[0] for x in C.spariti(testo, uscita)]  # noqa: E731
ver(C.spariti(GARA, MALE) == [("La Zia Pina", "tempo", "58:12"), ("Bugliolo", "tempo", "RIT"), ("Tre Mozzi", "tempo", "59:03"), ("Vento Contro", "tempo", "RIT")], "quattro barche sparite", C.spariti(GARA, MALE))
ver(chi(GARA, MALE + "\n 5. La Zia Pina 0:58:12\n 6. Tre Mozzi 0:59:03") == ["Bugliolo", "Vento Contro"], "restano i ritirati")
ver(chi(GARA, MALE + "\nLa Zia Pina\nTre Mozzi\nBugliolo ritirata\nVENTO CONTRO ritirata") == [], "ci sono tutte")
ver(chi(GARA, "ciao") == [] and chi(GARA, "") == [] and chi("", MALE) == [], "non stampa le barche")
SOCI = "nome,quota,telefono\n" + "".join(f"{n},{q},333 {i}{i}{i}\n" for i, (n, q) in enumerate((("Ada Neri", 120), ("Bea Moro", 80), ("Ivo Conti", 150), ("Lia Verdi", 30), ("Ugo Pace", 200), ("Elio Riva", 45)), 1))
ver(chi(SOCI, "Ada Neri 120\nIvo Conti 150\nUgo Pace 200") == [], "sceglie quelli sopra 100: non c'entra")
ver(chi(SOCI.replace("Bea Moro,80", "Bea Moro,"), "Ada Neri\nIvo Conti\nUgo Pace\nLia Verdi\nElio Riva") == ["Bea Moro"], "la quota vuota")
ver(chi(SOCI.replace("Ugo Pace,200", "Ugo Pace,1.200"), "Ada Neri\nIvo Conti\nBea Moro\nLia Verdi\nElio Riva") == ["Ugo Pace"], "il punto delle migliaia")
PREZZI = "voce;prezzo\n" + "".join(f"{n};{p}\n" for n, p in (("pane", "2,10"), ("latte", "1,80"), ("olio", "9"), ("sale", "0,50"), ("vino", "12"), ("uova", "3,20"), ("riso", "2"), ("miele", "7,40"), ("burro", "2,90"), ("farina", "1,10")))
ver(chi(PREZZI, "pane 2,10\nlatte 1,80\nsale 0,50") == [], "i primi tre: ne mancano tanti scritti come gli altri")
ver(chi("nome;note\nada;bene\nbea;\nivo;ok\nlia;mah\n", "ada ivo lia") == [], "una colonna di parole non dice niente")
ver(C.dati_nel_comando('python classifica.py "gare/di cembre.csv" > uscita.csv') == ["gare/di cembre.csv"] and C.dati_nel_comando("python a.py x.csv --out y.csv") == ["x.csv"] and C.dati_nel_comando("python unisci.py") == [], "quale file legge", C.dati_nel_comando('python classifica.py "gare/di cembre.csv" > uscita.csv'))

# ---- dentro Jack Code
def prepara():  # noqa: E302
    pulita()
    qui = DOC / "regata"
    qui.mkdir(parents=True, exist_ok=True)
    (qui / "dicembre.csv").write_text(GARA, encoding="utf-8")
    (qui / "classifica.py").write_text(PRIMA, encoding="utf-8")
    return str(qui)
PRIMA = '''import csv, sys
def secondi(t):
    a, b, c = t.split(":")
    return int(a) * 3600 + int(b) * 60 + int(c)
with open(sys.argv[1], encoding="utf-8") as f:
    for r in sorted(csv.DictReader(f, delimiter=";"), key=lambda r: secondi(r["tempo"])):
        print(r["barca"], r["tempo"])
'''
SALTA = PRIMA.replace('    for r in sorted(csv.DictReader(f, delimiter=";"), key', '    for r in sorted([r for r in csv.DictReader(f, delimiter=";") if r["tempo"].count(":") == 2], key')
TUTTE = '''import csv, sys
def secondi(t):
    p = t.split(":")
    return sum(int(x) * 60 ** i for i, x in enumerate(reversed(p))) if len(p) > 1 else 10 ** 9
with open(sys.argv[1], encoding="utf-8") as f:
    for r in sorted(csv.DictReader(f, delimiter=";"), key=lambda r: secondi(r["tempo"])):
        print(r["barca"], r["tempo"])
'''
LANCIA = ("esegui_comando", {"comando": f'"{sys.executable}" classifica.py dicembre.csv'})
SCRIVI = lambda t: ("scrivi_file", {"percorso": "classifica.py", "contenuto": t})  # noqa: E731
CHIEDE = "La classifica di dicembre si blocca con un errore: python classifica.py dicembre.csv. Me lo metti a posto?"
def tutto(volte):  # noqa: E302
    return "\n".join(str(m.get("content")) for v in volte for m in v if isinstance(m, dict))
r, volte = jack(CHIEDE, [("leggi_file", {"percorso": "classifica.py"})], [LANCIA], [SCRIVI(SALTA)], [LANCIA], [SCRIVI(TUTTE)], [LANCIA], "Adesso escono tutte, le ritirate in fondo.", cartella=prepara())
t = tutto(volte)
ver("Non compaiono: «La Zia Pina» (tempo: «58:12»)" in t and "«Bugliolo» (tempo: «RIT»)" in t, "lo dice nel risultato del comando", t[-1200:])
ver("nella risposta non lo dici" not in t and r["reply"].startswith("Adesso escono tutte"), "corretto: basta", r["reply"])
r, volte = jack(CHIEDE, [("leggi_file", {"percorso": "classifica.py"})], [SCRIVI(SALTA)], [LANCIA], "Fatto, adesso funziona.", "Funziona. Restano fuori La Zia Pina, Tre Mozzi, Bugliolo e Vento Contro, perché il tempo è scritto diverso.", cartella=prepara())
ver("nella risposta non lo dici" in tutto(volte) and "Restano fuori" in r["reply"], "non lo dice: torna indietro una volta", (r["reply"], tutto(volte)[-500:]))
r, volte = jack(CHIEDE, [("leggi_file", {"percorso": "classifica.py"})], [SCRIVI(SALTA)], [LANCIA], "Funziona. Restano fuori La Zia Pina, Tre Mozzi, Bugliolo e Vento Contro: il tempo non si legge.", cartella=prepara())
ver("nella risposta non lo dici" not in tutto(volte), "l'ha detto: va bene così")

t0 = time.monotonic()
for a, b in (("a;b\n" * 90_000, "a" * 300_000), ("nome;n\n" + "\n".join(f"socio {chr(97 + i % 26) * 4}{i};{i}" for i in range(20_000)), "socio " * 60_000), ("\"" * 300_000, "x"), (";" * 300_000, "x")):
    C.spariti(a, b)
C.dati_nel_comando("a.csv " * 50_000), C.dati_nel_comando("\"" * 300_000)
ver(time.monotonic() - t0 < 4, "testi enormi", round(time.monotonic() - t0, 2))
fine()
