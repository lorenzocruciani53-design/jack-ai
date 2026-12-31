"""«Che cosa e' cambiato fra i due elenchi?»: il confronto lo fa il programma (che_e_cambiato.py, 31/12/2026)."""
import base64
import time

from richiesta_intera import R, jack  # prima di tutto: niente chiavi vere
from app import che_e_cambiato as C

esiti = []


def ver(cond, che, extra=""):
    esiti.append(bool(cond))
    print("ok  " if cond else "FAIL", che, "" if cond else repr(extra)[:900])


for frase in ("Mi dici che cosa è cambiato fra i due?", "Che differenza c'è tra il listino vecchio e quello nuovo?", "Confronta le due liste", "chi si è aggiunto e chi non viene più", "Quali nomi del primo elenco mancano nel secondo?", "chi c'è in tutti e due gli elenchi?",
              "What changed between the two lists?", "Was ist der Unterschied zwischen den beiden Listen?", "in che cosa sono diversi i due contratti", "Guarda chi manca rispetto all'altro foglio"):
    ver(C.vuole(frase), f"è un confronto: «{frase}»")
for frase in ("Confronta i preventivi e dimmi quale conviene", "Rinomina le foto per data", "Quale dei due costa meno?", "Scrivi una lettera a Marta", "Fammi un foglio con nome e telefono", "Cambia la data nel verbale"):
    ver(not C.vuole(frase), f"non è un confronto: «{frase}»")

PRIMA = [("Amati Lidia", "Piazza Roma"), ("Bruni Carlo", "Stazione"), ("Cappi Rosa", "Borgo"), ("Donati Elio", "Piazza Roma"), ("Espositi Nina", "Stazione"), ("Fontani Aldo", "Cimitero")]
DOPO = [("Espositi Nina", "Stazione"), ("Donati Elio", "Stazione"), ("Amati Lidia", "Piazza Roma"), ("Bruni Carlo", "Stazione"), ("Vitali Irma", "Stazione"), ("Zanelli Ugo", "Borgo"), ("Fontani Aldo", "Cimitero")]


def lista(voci, segno=" - ", numeri=False):
    return "Gita - nome e fermata\n\n" + "".join((f"{i}. " if numeri else "") + f"{a}{segno}{b}\n" for i, (a, b) in enumerate(voci, 1))


for segno in (" - ", ", ", "\t", "; ", ": "):
    t = C.confronto(lista(PRIMA, segno), lista(DOPO, segno), "prima", "dopo")
    ver("Solo in «dopo» (2): Vitali Irma" in t and "Zanelli Ugo" in t and "Solo in «prima» (1): Cappi Rosa" in t and "Donati Elio: in «prima» Piazza Roma, in «dopo» Stazione" in t and "7 in «dopo», 6 in «prima»" in t and "diverso (1)" in t, f"elenco con {segno!r}", t)
t = C.confronto(lista(PRIMA, " - ", True), lista(DOPO, " - ", True), "prima", "dopo")
ver("diverso (1)" in t and "7 in «dopo»" in t, "il numero davanti cambia, e non conta", t)
t = C.confronto("[Foglio: A]\nN. | Codice | Articolo | Prezzo\n1 | A1 | Vite | 12,50\n2 | A2 | Dado | 3\n3 | A3 | Rondella | 1,20", "[Foglio: A]\nN. | Codice | Articolo | Prezzo\n1 | A2 | Dado | 3.00\n2 | A1 | Vite | 13,50\n3 | A4 | Bullone | 2", "x", "y")
ver("A1 (Vite): Prezzo in «x» 12,50, in «y» 13,50" in t and "A2" not in t and "A4, Bullone, 2" in t, "un listino: 3 e 3.00 sono lo stesso prezzo", t)
t = C.confronto("Rossi Mario - 3\nVerdi Lea - 1\nNeri Pio - 1\nBianci Ugo - 4", "Rossi Maria - 3\nVerdi Lea - 1\nNeri Pio - 1\nBianchi Ugo - 4", "x", "y")
ver("Solo in «y» (1): Rossi Maria" in t and "Solo in «x» (1): Rossi Mario" in t and "Forse la stessa" in t and "Bianci" in t, "Mario e Maria sono due persone, Bianci forse è Bianchi", t)
t = C.confronto("Rossi Anna - 3\nVerdi Lea - 1\nNeri Pio - 1", "Anna Rossi - 3\nVerdi Lea - 1\nNeri Pio - 2", "x", "y")
ver("Solo in «y»: nessuna" in t and "Neri Pio: in «x» 1, in «y» 2" in t, "nome e cognome girati", t)
t = C.confronto("Anna\nUgo\nLia\nPia", "Ugo\nLia\nEva\nPia", "x", "y", True)
ver("Solo in «y» (1): «Eva»" in t and "Uguali in tutti e due: 3: Ugo; Lia; Pia" in t, "solo nomi, e chi c'è in tutti e due", t)
t = C.confronto("Contratto.\nIl canone è di 500 euro al mese, da pagare entro il 5. Il contratto dura quattro anni. Il cane non è ammesso in giardino.\nLe spese di condominio sono a carico del proprietario.",
                "Contratto.\nIl canone è di 550 euro al mese, da pagare entro il 5. Il contratto dura quattro anni.\nLe spese di condominio sono a carico dell'inquilino. La caparra è di due mesi.", "x", "y")
ver("500 euro" in t and "550 euro" in t and "«La caparra è di due mesi.»" in t and "«Il cane non è ammesso in giardino.»" in t and "dell'inquilino" in t and "quattro anni" not in t, "due contratti, frase per frase", t)
ver(C.confronto("latte\npane\nuova", "Il gatto dorme. La luna.\nCiao.", "x", "y") == "", "due cose che non c'entrano: niente")
ver("Sono uguali" in C.confronto(lista(PRIMA), lista(PRIMA), "x", "y"), "identici")
ora = time.time()
C.confronto("\n".join(f"{i} pippo {i} pluto e altre parole" for i in range(5000)), "\n".join(f"{i * 7} pippo {i * 3} pluto e altre parole" for i in range(5000)), "x", "y")
C.confronto("|".join("a" * 50000), "|".join("b" * 50000), "x", "y"), C.vuole("che " + "x " * 5000)
ver(time.time() - ora < 4, "anche lunghissimi, in un attimo", time.time() - ora)


class Casa:
    """Un PC finto con dentro dei file veri."""
    def __init__(self, **file):
        self.tutti = {k.replace("_", " ") + ".txt": v for k, v in file.items()}

    def file(self, a):
        if a.get("azione") == "leggi":
            quali = a.get("file") if isinstance(a.get("file"), list) else [a.get("file")]
            letti = [{"ok": True, "nome": n, "dove": "Documenti\\" + n, "dati": base64.b64encode(self.tutti[n].encode()).decode()} for q in quali if (n := str(q).replace("/", "\\").split("\\")[-1]) in self.tutti]
            return {"ok": False, "errore": "non c'è"} if not letti else {"ok": True, "documenti": letti, "non_letti": []} if len(letti) > 1 else letti[0]
        return {"ok": True, "testo": "Documenti: " + ", ".join(self.tutti)}

    def fai(self, azione, a):
        return "Fatto."


CHIEDE = "Nei Documenti ci sono gita prima.txt e gita adesso.txt. Mi dici che cosa è cambiato? Chi si è aggiunto, chi non viene più, e quanti siamo adesso."
file = dict(gita_prima=lista(PRIMA), gita_adesso=lista(DOPO))
r, volte = jack(Casa(**file), CHIEDE, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/gita prima.txt", "Documenti/gita adesso.txt"]})], "Si sono aggiunti Irma Vitali e Ugo Zanelli, non viene più Rosa Cappi. Siete in 7.")
ver("CONFRONTO GIA' FATTO" in str(volte[1:]) and "Zanelli Ugo" in str(volte[1:]), "letti insieme, il confronto è già lì", volte[-1][-1])
r, volte = jack(Casa(**file), CHIEDE, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/gita prima.txt"]})], [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/gita adesso.txt"]})], "Si è aggiunta Irma Vitali, non viene più Rosa Cappi. Siete in 7.",
                "Si sono aggiunti Irma Vitali e Ugo Zanelli, non viene più Rosa Cappi. Siete in 7.")
ver(str(volte[1:]).count("CONFRONTO GIA' FATTO") >= 1, "letti uno per volta, arriva col secondo")
ver("Zanelli" in str(r), "ne ha detto uno e ce n'erano due: rifà la risposta", r)
s = {}
ver(C.nota(s, "Fammi un foglio con tutti", {"a": lista(PRIMA), "b": lista(DOPO)}) == "" and C.nota(s, CHIEDE, {"a": lista(PRIMA)}) == "", "se non l'ha chiesto, o ce n'è uno solo, niente")
ver(C.nota({}, CHIEDE, {"a": lista(PRIMA), "b": lista(DOPO)}, ["b"]) == "", "di uno letto a metà non si dice niente")

# ---- dal controllo del codice (31/12/2026)
import random as _r  # noqa: E402
import time as _t  # noqa: E402

from app import che_e_cambiato as X  # noqa: E402

e = X.confronto("Pane, 1,50\nLatte, 1,20\nBurro, 2,50\nUova, 3,00\n", "Pane, 1,80\nLatte, 1,20\nBurro, 2,50\nUova, 3,00\n", "prima", "adesso")
ver("1,50" in e and "1,80" in e and "(1)" in e, "«Pane, 1,50»: il prezzo e' 1,50, non 50", e)
e = X.confronto("Rossi Anna, Pisa\nBo Ugo, Lucca\nSomma Luigi, Pisa\nRe Ada, Pisa\n", "Rossi Anna, Pisa\nBo Ugo, Lucca\nSomma Luigi, Lucca\nRe Ada, Pisa\nConti Ivo, Pisa\n", "prima", "adesso")
ver("Somma Luigi" in e and "5 in «adesso»" in e, "«Somma Luigi» e' una persona, non un totale", e)
s = {}
X.nota(s, "Chi ha cambiato fermata fra gita prima e gita adesso?", {"gita prima.txt": "Rossi Anna;Pisa;333 1\nBo Ugo;Lucca;333 2\nRe Ada;Pisa;333 3\nConti Ivo;Pisa;333 4\n", "gita adesso.txt": "Rossi Anna;Roma;333 1\nBo Ugo;Latina;333 2\nRe Ada;Pisa;333 9\nConti Ivo;Pisa;333 4\n"})
ver(X.saltate(s, "Hanno cambiato fermata Rossi Anna (ora Roma) e Bo Ugo (ora Latina).") == "", "chi ha cambiato solo il telefono non manca", X.saltate(s, "Hanno cambiato fermata Rossi Anna (ora Roma) e Bo Ugo (ora Latina)."))
ver("Bo Ugo" in X.saltate(s, "Ha cambiato fermata Rossi Anna (ora Roma)."), "chi ha cambiato proprio quello si'", X.saltate(s, "Ha cambiato fermata Rossi Anna (ora Roma)."))
ver("5 $" in X.confronto("Rossi Anna;5 €\nBo Ugo;10 €\nRe Ada;7\n", "Rossi Anna;5 $\nBo Ugo;10 €\nRe Ada;7\n", "a", "b"), "cinque euro e cinque dollari non sono uguali")
_r.seed(3)
V = "il la di del contratto parte giorno mese pagamento locale canone termine recesso euro entro spese uso bene danno legge".split()
w = [_r.choice(V) for _ in range(8000)]
w2 = [x if i % 50 else "nuovo" for i, x in enumerate(w)]
nomi_ = lambda n: [f"{''.join(_r.choice('abcdeilmnorstu') for _ in range(7)).title()} {''.join(_r.choice('abcdeilmnorstu') for _ in range(6)).title()};Pisa" for _ in range(n)]  # noqa: E731
comuni = nomi_(125)
q = _t.time()
X.confronto(" ".join(w), " ".join(w2), "a", "b")
X.confronto("\n".join(comuni + nomi_(5700)), "\n".join(comuni + nomi_(260)), "a", "b")
ver(_t.time() - q < 4, "due testi lunghi senza un punto e due elenchi enormi: pochi secondi", round(_t.time() - q, 1))

print(sum(esiti), "su", len(esiti))
raise SystemExit(0 if all(esiti) else 1)
