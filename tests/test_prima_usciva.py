"""Lo stesso comando prima e dopo una correzione: se a tutte le righe manca un pezzo, Jack lo vede. python tests/test_prima_usciva.py"""
import time

from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

from app import prima_usciva as U

C0 = "Codice di uscita 0 (0.1 s).\n"
PRIMA = C0 + " 1. Gambero Storto         1:08:05  +0:00:00  15 punti\n 2. Tre Mozzi              1:08:59  +0:00:54  12 punti\n 3. Pane e Sarde           1:10:31  +0:02:26  10 punti\n 4. La Zia Pina            1:12:40  +0:04:35  8 punti\n"
SENZA = C0 + "Gambero Storto         1:08:05  +0:00:00\nTre Mozzi              1:08:59  +0:00:54\nPane e Sarde           1:10:31  +0:02:26\nLa Zia Pina            1:12:40  +0:04:35\n"
p = U.persi(PRIMA, SENZA)
ver(p and p[2] == "1 15 punti", "la posizione e i punti spariti a tutte", p)
ver(U.persi(PRIMA, PRIMA.replace("15 punti", "20 punti").replace("1:08:59", "1:09:59")) is None, "cambiano i valori: va bene")
ver(U.persi(PRIMA, PRIMA.replace(" 4. La Zia Pina            1:12:40  +0:04:35  8 punti", " 4. Nonna Elica            0:58:12  +0:00:00  15 punti\n    La Zia Pina            RIT")) is None, "una sola in fondo senza punti: va bene")
ver(U.persi(SENZA, PRIMA) is None, "aggiunge una colonna: va bene")
ver(U.persi(PRIMA, C0 + "Fatto.\n") is None and U.persi(C0 + "Totale: 12\n", C0 + "Totale: 13\n") is None and U.persi("", "") is None, "poche righe, o un'uscita tutta diversa: non si sa")
for nuova, come in (("ada 10,00€\nbea 20,00€\nivo 30,00€\n", "«€» al posto di «euro»"), ("ada;10;euro\nbea;20;euro\nivo;30;euro\n", "in csv"), ("| ada | 10 | euro |\n| bea | 20 | euro |\n| ivo | 30 | euro |\n", "in una tabella"), ("10 euro ada\n20 euro bea\n30 euro ivo\n", "in un altro ordine")):
    ver(U.persi(C0 + "ada 10 euro\nbea 20 euro\nivo 30 euro\n", C0 + nuova) is None, f"le stesse cose {come}: va bene")
ver(U.persi(C0 + "ada 10 euro\nbea 20 euro\nivo 30 euro\n", C0 + "ada 10\nbea 20\nivo 30\n"), "«euro» tolto a tutte si dice")
ver(U.persi(PRIMA, "\n".join(reversed(PRIMA.replace(C0, "").split("\n")))) is None, "le stesse righe in un altro ordine: va bene")
st = {}
ver(not U.dopo(st, "python c.py n.csv", PRIMA, "aggiusta dicembre") and "Manca: «1 15 punti»" in (n := U.dopo(st, "python  c.py n.csv", SENZA, "aggiusta dicembre")), "la seconda volta lo dice", st)
ver(not U.dopo(st, "python c.py n.csv", SENZA, "aggiusta dicembre") and "non è più quella di prima" in U.manca(st) and not U.manca(st), "non lo ripete a ogni giro; alla fine, una volta")
st = {}; U.dopo(st, "x", PRIMA, ""); U.dopo(st, "x", SENZA, "")
ver(not U.dopo(st, "x", PRIMA, "") and not U.manca(st), "rimesso: niente da dire")
for chiesto in ("Togli i punti dalla classifica", "Non mostrare più la posizione", "Rimuovi la colonna dei punti", "Semplifica quello che esce"):
    st = {}; U.dopo(st, "x", PRIMA, chiesto)
    ver(not U.dopo(st, "x", SENZA, chiesto) and not U.manca(st), f"l'ha chiesto lui: {chiesto}")
st = {}; U.dopo(st, "x", "Codice di uscita 1 (0.1 s).\nTraceback", ""); U.dopo(st, "y", PRIMA, "")
ver(not U.dopo(st, "x", SENZA, "") and not U.dopo({}, "", PRIMA, ""), "prima era un errore: la prima uscita buona e' questa")
for s in ("ada bea ivo\n" * 20_000, "a" * 300_000, "1 2 3\n" * 50_000, "\n" * 300_000, "Tre Mozzi 12\n" * 20_000, " ".join(f"parola{n}" for n in range(30_000))):
    ini = time.time(); U.persi(C0 + s, C0 + s[: len(s) // 2]); U.dopo({"uscite_di": {"x": C0 + s[:50_000]}}, "x", C0 + s[:50_000], s); ver(time.time() - ini < 1, f"un'uscita enorme non blocca: {s[:10]!r}", round(time.time() - ini, 2))

# ---------------------------------------------------------------- dentro a Jack
pulita()
qui = DOC / "regata"; qui.mkdir(parents=True, exist_ok=True)
(qui / "n.csv").write_text("barca;punti\nTre Mozzi;12\nPane e Sarde;10\nLa Zia Pina;8\nMezza Cima;6\n", "utf-8")
TUTTO = 'import csv\nfor n, r in enumerate(csv.DictReader(open("n.csv", encoding="utf-8"), delimiter=";"), 1):\n    print(f"{n}. {r[\'barca\']} {r[\'punti\']} punti")\n'
MENO = TUTTO.replace('f"{n}. {r[\'barca\']} {r[\'punti\']} punti"', 'r["barca"]')
(qui / "c.py").write_text(TUTTO, "utf-8")
GIRA = ("esegui_comando", {"comando": "python c.py"})
r, volte = jack("La classifica deve andare anche con dicembre: sistema c.py.", [("leggi_file", {"percorso": "c.py"})], [GIRA], [("scrivi_file", {"percorso": "c.py", "contenuto": MENO})], [GIRA],
                "Ho sistemato c.py: novembre esce come prima.", [("scrivi_file", {"percorso": "c.py", "contenuto": TUTTO})], [GIRA], "Ho sistemato c.py: novembre esce come prima, con posizione e punti.", cartella=str(qui))
dato = "\n".join(str(m.get("content")) for v in volte for m in v if isinstance(m, dict))
ver("lo stesso comando, prima e adesso" in dato and "non è più quella di prima" in dato and "con posizione e punti" in r["reply"] and "punti\")" in (qui / "c.py").read_text("utf-8"), "in Jack: lo dice dopo il comando, e non lascia chiudere", (r["reply"], dato[-900:]))

# ---- il revisore (2/1/2027): quello che la correzione doveva togliere, le richieste di mostrare meno, i titoli sopra la tabella
CHI = ["Ada Rossi", "Bea Moro", "Ivo Conti", "Ugo Verdi", "Lia Neri"]


def righe(f):
    return C0 + "\n".join(f(i, n) for i, n in enumerate(CHI, 1))


def scatta(a, b, chiesto=""):
    st_ = {}
    U.dopo(st_, "python c.py", a, chiesto)
    return bool(U.dopo(st_, "python c.py", b, chiesto))


euro = lambda i, n: f"{n} {i}0,00 euro"  # noqa: E731
tutto = lambda i, n: f"{i}. {n} 1:0{i}:05 {i}0 punti"  # noqa: E731
for che, a, b, chiesto in (
        ("l'ora a zero", lambda i, n: f"{n} 2027-01-0{i} 00:00:00 {i}0,00 euro", lambda i, n: f"{n} 0{i}/01/2027 {i}0,00 euro", "Le date escono con 00:00:00 in fondo, sistemale"), ("il nome doppio", lambda i, n: f"{n} {n} {i}0", lambda i, n: f"{n} {i}0", ""),
        ("due volte la moneta", lambda i, n: f"{n} {i}0 € euro", lambda i, n: f"{n} {i}0 €", ""), ("due volte il numero", lambda i, n: f"{i}. {i}. {n} 7{i}", lambda i, n: f"{i}. {n} 7{i}", ""), ("None in fondo", lambda i, n: euro(i, n) + " None", euro, ""),
        ("Decimal", lambda i, n: f"{n} Decimal('{i}0.50')", lambda i, n: f"{n} {i}0,50", ""), ("il dizionario com'e'", lambda i, n: str({"nome": n, "prezzo": i * 10}), lambda i, n: f"{n} {i * 10}", ""), ("le migliaia staccate", lambda i, n: f"{n} {i} 234,50", lambda i, n: f"{n} {i}234,50", ""),
        ("l'errore su ogni riga", lambda i, n: euro(i, n) + " ERRORE prezzo mancante", euro, "Su ogni riga esce errore prezzo mancante"), ("il ritardo che non c'era", lambda i, n: euro(i, n) + f" in ritardo di {i} giorni", euro, "dice che sono tutti in ritardo ma non è vero"),
        ("attaccati", lambda i, n: f"{n} 1{i} kg", lambda i, n: f"{n} 1{i}kg", "")):
    ver(not scatta(righe(a), righe(b), chiesto), f"andava tolto, o c'e' ancora: {che}")
for q in ("Nella classifica voglio vedere solo il nome e i punti", "Stampa le ore senza i secondi", "I secondi non servono", "Basta il nome e il totale", "Stampami soltanto nomi e totali", "Niente prezzo al pezzo, mi interessa il totale", "Via la colonna degli sconti", "Togli lo sconto"):
    ver(not scatta(righe(tutto), righe(lambda i, n: f"{n} {i}0"), q), f"l'ha chiesto: {q}")
for q in ("il file di dicembre ha un formato diverso", "se una squadra è stata eliminata va in fondo", "riscrivi la funzione del tempo", "Correggi solo classifica.py", "Con la gara di dicembre esce un errore", "le ritirate vanno in fondo, senza posizione e senza punti"):
    ver(scatta(righe(tutto), righe(lambda i, n: f"{n} 1:0{i}:05"), q), f"parlava d'altro: {q}")
for cima, fondo in (("Classifica di novembre\n", ""), ("", "\nTotale 5"), ("", "\nFatto in 0.1 s"), ("-----------\n", "\n-------")):
    for g in (lambda i, n: f"{n} 1:0{i}:05", lambda i, n: f"{n} 1:0{i}:05 {i}0 punti"):
        ver(scatta(C0 + cima + righe(tutto)[len(C0):] + fondo, C0 + cima + righe(g)[len(C0):] + fondo), f"con un titolo o un totale: {(cima + fondo).strip()}")
ver(scatta(righe(lambda i, n: f"{n} {'Bari Roma Como Pisa Asti'.split()[i - 1]} {i}0 euro"), righe(lambda i, n: f"{n} {i}0 euro")), "sparita una colonna di parole")
ver(scatta(righe(lambda i, n: f"SC0{i} {i + 1} giorni 1{i},00"), righe(lambda i, n: f"SC0{i} 1{i},00")), "righe che si riconoscono dalla sigla")
st = {}
for u_ in (righe(tutto), righe(euro), righe(tutto)):
    U.dopo(st, "python c.py n.csv" if u_ != righe(tutto) or not st else "python ./c.py n.csv", u_, "")
ver(not U.manca(st), "rimessa, e rilanciata scritta in un altro modo")
st = {}
U.dopo(st, "python c.py", righe(tutto), ""); U.dopo(st, "python c.py", righe(lambda i, n: f"{n} 1:0{i}:05"), "")
ver(not U.manca(dict(st), [("esegui_comando", {"comando": "python c.py"}, C0), ("modifica_file", {"percorso": "c.py"}, "Modificato c.py.")]) and U.manca(dict(st), [("modifica_file", {"percorso": "c.py"}, "Modificato c.py."), ("esegui_comando", {"comando": "python c.py"}, C0)]), "dopo ha cambiato ancora: non si sa piu'")
ver(U.persi(None, None) is None and U.dopo({}, "x", None, "") == "", "senza uscita")
n_, m_ = (" ".join(str(x + da) for x in range(3800)) for da in (0, 20_000))
da_ = time.perf_counter(); U.persi(C0 + "\n".join(f"{x} {n_}" for x in CHI[:3]), C0 + "\n".join(f"{x} {m_}" for x in CHI[:3]))
ver(time.perf_counter() - da_ < 1, "righe lunghissime", time.perf_counter() - da_)

fine()
