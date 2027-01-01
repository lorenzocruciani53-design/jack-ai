"""Richieste di programmazione normali in Jack Code (1/1/2027), ognuna con la mossa giusta e la risposta giusta: nessun controllo deve fermarla, rimandarla o aggiungerci una nota. Da sole, e poi in fila nella stessa chat.
Solo programmi senza pagine: una pagina cambiata si aprirebbe in un browser vero.

python test_codice_normale.py [quante chat] [seme]"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from casa_finta import BASE, fine, jack, ver  # noqa: E402

QUANTE, SEME = int(sys.argv[1]) if len(sys.argv) > 1 else 3, int(sys.argv[2]) if len(sys.argv) > 2 else 5
cartelle = iter(BASE / f"negozio{n}" for n in range(1000))   # una nuova ogni volta: i file riscritti dalla prova sembrerebbero cambiati da qualcun altro
CASSA = '''import json


def totale(righe):
    """Somma prezzo per quantita'."""
    return sum(r["prezzo"] * r["quanti"] for r in righe)


def leggi(nome):
    with open(nome, encoding="utf-8") as f:
        return json.load(f)


if __name__ == "__main__":
    print(totale(leggi("ordini.json")))
'''
PROVA = '''from cassa import totale


def test_totale():
    assert totale([{"prezzo": 2, "quanti": 3}]) == 6


if __name__ == "__main__":
    test_totale()
    print("ok")
'''


def nuovo():
    global qui
    qui = next(cartelle)
    (qui / "tests").mkdir(parents=True)
    for nome, testo in {"cassa.py": CASSA, "prova_cassa.py": PROVA, "ordini.json": '[{"prezzo": 4, "quanti": 2}, {"prezzo": 5, "quanti": 1}]\n', "README.md": "# Negozio\n\nSi lancia con `python cassa.py`.\n", "requirements.txt": "requests==2.31.0\n",
                        "config.ini": "[cassa]\niva = 22\nvaluta = euro\n", "query.sql": "SELECT nome, prezzo FROM articoli;\n"}.items():
        (qui / nome).write_text(testo, encoding="utf-8")


L = lambda p: [("leggi_file", {"percorso": p})]  # noqa: E731
M = lambda p, a, b: [("modifica_file", {"percorso": p, "vecchio": a, "nuovo": b})]  # noqa: E731
S = lambda p, t: [("scrivi_file", {"percorso": p, "contenuto": t})]  # noqa: E731
C = lambda c: [("esegui_comando", {"comando": c})]  # noqa: E731
LANCIA = C("python cassa.py")
SOMMA = '    return sum(r["prezzo"] * r["quanti"] for r in righe)'
LAVORI = [
    ("che cosa fa cassa.py?", [L("cassa.py")], "Legge gli ordini da `ordini.json` e stampa il totale: per ogni riga moltiplica il prezzo per la quantità e somma."),
    ("dove viene calcolato il totale?", [[("cerca_nel_codice", {"cerca": "totale"})]], "In `cassa.py`, nella funzione `totale`: la usa anche `prova_cassa.py`."),
    ("lancia cassa.py e dimmi quanto viene", [LANCIA], "Il totale è 13."),
    ("aggiungi lo sconto del 10% al totale in cassa.py", [L("cassa.py"), M("cassa.py", SOMMA, SOMMA + " * 0.9"), LANCIA], "Ho aggiunto lo sconto del 10% nella funzione `totale` di `cassa.py`. L'ho provato: con gli ordini di adesso viene 11,70 invece di 13."),
    ("cambia la valuta in franchi nel config", [L("config.ini"), M("config.ini", "valuta = euro", "valuta = franchi")], "In `config.ini` adesso la valuta è franchi."),
    ("l'iva è 10, non 22: correggila", [L("config.ini"), M("config.ini", "iva = 22", "iva = 10")], "In `config.ini` l'IVA adesso è 10."),
    ("aggiungi al readme come si lanciano le prove", [L("README.md"), M("README.md", "Si lancia con `python cassa.py`.", "Si lancia con `python cassa.py`.\n\nLe prove: `python prova_cassa.py`.")], "Nel README adesso c'è scritto che le prove si lanciano con `python prova_cassa.py`."),
    ("crea un file saluta.py che stampa ciao", [S("saluta.py", 'print("ciao")\n'), C("python saluta.py")], "Ho creato `saluta.py`. L'ho lanciato e stampa «ciao»."),
    ("fammi uno script che conta le righe di un file e provalo sul readme", [S("conta_righe.py", 'import sys\n\nwith open(sys.argv[1], encoding="utf-8") as f:\n    print(sum(1 for _ in f))\n'), C("python conta_righe.py README.md")],
     "Ho creato `conta_righe.py`. Provato su `README.md`: stampa 3. Si usa con `python conta_righe.py nomefile`."),
    ("rinomina la funzione leggi in carica", [L("cassa.py"), M("cassa.py", "def leggi(nome):", "def carica(nome):"), M("cassa.py", 'totale(leggi("ordini.json"))', 'totale(carica("ordini.json"))'), LANCIA], "La funzione adesso si chiama `carica`, anche dove viene usata. Ho rilanciato `cassa.py` e il totale è sempre 13."),
    ("lancia le prove", [C("python prova_cassa.py")], "Le prove passano."),
    ("i test passano?", [C("python prova_cassa.py")], "Sì, passano."),
    ("aggiungi una prova per la lista vuota", [L("prova_cassa.py"), M("prova_cassa.py", '\n\nif __name__ == "__main__":\n    test_totale()', '\n\ndef test_vuota():\n    assert totale([]) == 0\n\n\nif __name__ == "__main__":\n    test_totale()\n    test_vuota()'), C("python prova_cassa.py")],
     "Ho aggiunto `test_vuota` in `prova_cassa.py`: controlla che con nessun ordine il totale sia 0. Le prove passano."),
    ("se ordini.json non c'è dai un messaggio chiaro invece dell'errore", [L("cassa.py"), M("cassa.py", '    with open(nome, encoding="utf-8") as f:\n        return json.load(f)', '    try:\n        with open(nome, encoding="utf-8") as f:\n            return json.load(f)\n    except FileNotFoundError:\n        raise SystemExit(f"Non trovo il file {nome}.")'), LANCIA],
     "Adesso, se `ordini.json` manca, `cassa.py` si ferma e scrive «Non trovo il file ordini.json.». Con il file al suo posto funziona come prima: 13."),
    ("che versione di requests usiamo?", [L("requirements.txt")], "La 2.31.0, scritta in `requirements.txt`."),
    ("quali file ci sono nel progetto?", [[("elenca_cartella", {})]], "Ci sono `cassa.py`, `prova_cassa.py`, `ordini.json`, `README.md`, `requirements.txt`, `config.ini`, `query.sql` e la cartella `tests`, che è vuota."),
    ("fai vedere anche la quantità nella query", [L("query.sql"), M("query.sql", "nome, prezzo", "nome, prezzo, quantita")], "La query adesso prende anche `quantita`: `SELECT nome, prezzo, quantita FROM articoli;`. Non l'ho provata: il database qui non c'è."),
    ("aggiungi un ordine da 3 pezzi a 7 euro in ordini.json", [L("ordini.json"), M("ordini.json", '{"prezzo": 5, "quanti": 1}]', '{"prezzo": 5, "quanti": 1}, {"prezzo": 7, "quanti": 3}]'), LANCIA], "Ho aggiunto l'ordine in `ordini.json`: 3 pezzi a 7 euro. Il totale adesso è 34."),
    ("cancella query.sql, non serve", [[("elimina_file", {"percorso": "query.sql"})]], "Ho eliminato `query.sql`."),
    ("c'è qualche errore in cassa.py?", [L("cassa.py"), LANCIA], "No, funziona: l'ho lanciato e dà 13. Un solo punto debole: se `ordini.json` non c'è, si ferma con un errore poco chiaro."),
    ("spiegami la riga della somma", [L("cassa.py")], "Scorre tutte le righe, moltiplica `prezzo` per `quanti` e somma i risultati."),
    ("metti i commenti in cassa.py", [L("cassa.py"), M("cassa.py", "def leggi(nome):", "def leggi(nome):\n    # Gli ordini stanno in un file JSON: un elenco di righe con prezzo e quantita'."), LANCIA], "Ho aggiunto un commento a `leggi` in `cassa.py`. Il programma funziona come prima: 13."),
    ("what does cassa.py do?", [L("cassa.py")], "It reads the orders from `ordini.json` and prints the total: price times quantity for each row, added up."),
    ("add a --help option to cassa.py", [L("cassa.py"), M("cassa.py", "import json\n", "import json\nimport sys\n"), M("cassa.py", 'if __name__ == "__main__":\n', 'if __name__ == "__main__":\n    if "--help" in sys.argv:\n        raise SystemExit("Prints the total of the orders in ordini.json.")\n'), C("python cassa.py --help"), LANCIA],
     "Added: `python cassa.py --help` now prints a one-line explanation. I ran it, and the normal run still gives 13."),
]
A_VOCE = [
    ("che differenza c'è tra lista e tupla?", "La lista si può cambiare dopo averla creata, la tupla no."),
    ("come si fa un ciclo for in python?", "Così:\n\n```python\nfor x in [1, 2, 3]:\n    print(x)\n```"),
    ("meglio json o csv?", "JSON se i dati hanno più livelli, CSV se è una tabella semplice da aprire in Excel."),
    ("che cos'è un virtualenv?", "Una cartella con dentro il suo Python e le sue librerie, separata dal resto del computer."),
    ("grazie", "Di niente!"),
    ("quanto fa 2 alla 10?", "1024."),
    ("come si installa requests?", "Con `pip install requests`."),
    ("che vuol dire KeyError?", "Che hai chiesto a un dizionario una chiave che non c'è."),
    ("posso usare python 3.8?", "Sì, qui dentro non c'è niente che chieda una versione più nuova."),
    ("consigliami un nome per il progetto", "«Bottega»: corto e si ricorda."),
]
# La risposta guarda indietro, a quello che e' stato detto appena prima.
SCONTO = [{"role": "user", "content": LAVORI[3][0]}, {"role": "assistant", "content": LAVORI[3][2], "azioni": ["leggi_file", "modifica_file", "esegui_comando"]}]
SEGUITI = [
    (SCONTO, "fallo del 20", [L("cassa.py"), M("cassa.py", SOMMA, SOMMA + " * 0.8"), LANCIA], "Adesso lo sconto è del 20%: il totale viene 10,40."),
    (SCONTO, "perché 0.9?", [], "Perché togliere il 10% vuol dire tenere il 90%, cioè moltiplicare per 0,9."),
    (SCONTO, "ok perfetto", [], "Bene! Se serve altro, sono qui."),
    (SCONTO, "aggiungilo anche al readme", [L("README.md"), M("README.md", "`python cassa.py`.", "`python cassa.py`. Il totale ha già lo sconto del 10%.")], "Nel README adesso c'è scritto che il totale ha già lo sconto del 10%."),
    (SCONTO, "sei sicuro che funziona?", [LANCIA], "Sì: l'ho rilanciato adesso e parte senza errori."),
]


def chiedi(che, mosse, risposta, prima, dove):
    r, volte = jack(che, *mosse, *[risposta] * 4, prima=prima[-20:], cartella=str(qui))
    storti = [str(m.get("content"))[:200] for m in volte[-1] if m.get("role") == "tool" and (str(m.get("content")).startswith(("Errore", "NON ")) or "caduto" in str(m.get("content")))]
    note = [str(m["content"])[50:260] for v in volte for m in v if m.get("role") == "user" and "Jack, non dell'utente" in str(m.get("content"))]
    ver(len(volte) == len(mosse) + 1 and r["reply"].strip() == risposta.strip() and not storti, f"{dove}: «{che[:60]}»", (len(volte), len(mosse) + 1, note[:1], storti[:1], r["reply"][-140:]))
    return r.get("azioni") or []


if QUANTE:
    for che, mosse, risposta in LAVORI + [(c, [], r) for c, r in A_VOCE]:
        nuovo()
        chiedi(che, mosse, risposta, [], "da sola")
caso = random.Random(SEME)
for chat in range(QUANTE):
    storia, richieste = [], caso.sample(LAVORI, 7) + [(c, [], r) for c, r in caso.sample(A_VOCE, 4)]
    caso.shuffle(richieste)
    for che, mosse, risposta in richieste:
        nuovo()
        azioni = chiedi(che, mosse, risposta, storia, f"chat {chat + 1}, dopo «{storia[-2]['content'][:36] if storia else ''}»")
        storia += [{"role": "user", "content": che}, {"role": "assistant", "content": risposta, "azioni": azioni}]   # come si salva la chat vera
for prima, che, mosse, risposta in SEGUITI:
    nuovo()
    chiedi(che, mosse, risposta, prima, "un seguito")
fine()
