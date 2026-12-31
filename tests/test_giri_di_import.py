"""Due file di app che si importano a vicenda in cima (31/12/2026).

`solo_il_viaggio` importava in cima `in_che_citta`, che passando da altri quattro file importa `solo_il_viaggio`. Partendo dal server andava, partendo da un altro file no: «partially initialized module».
Nessuna prova se n'era accorta, perché tutte entravano dalla porta giusta. Qui si guardano gli import di tutti i file: un giro nuovo è sempre uno sbaglio, e si toglie mettendo l'import dentro alla funzione.
Legge soltanto i file: niente rete, niente AI.

    python tests/test_giri_di_import.py
"""
import ast
import importlib
import os
import pathlib
import sys

for _n in ("SUPABASE_URL", "SUPABASE_KEY"):
    os.environ[_n] = ""
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
sys.setrecursionlimit(5000)

# Quelli che c'erano già: da qualunque file si parta funzionano, e qui sotto si riprova.
SI_SA = ({"controllo_finale", "dopo_la_domanda", "dove_eravamo", "tappe"}, {"elementi", "occupati", "posto"},
         {"al_posto_suo", "da_riga_a_campi", "dagli_appunti", "dato_rimasto", "due_colonne", "fine_lavoro", "guarda_sul_sito", "la_sua_riga", "per_codice", "pezzi_per_prezzo", "quale_dei_due", "scheda_di_chi", "tariffa_per_righe"})
esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:900]}")


def in_cima(corpo):
    """Gli import che partono appena si apre il file: anche dentro a un if o a un try, mai dentro a una funzione."""
    for n in corpo:
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            yield n
        elif isinstance(n, (ast.If, ast.Try, ast.With)):
            for pezzo in (n.body, getattr(n, "orelse", []), getattr(n, "finalbody", []), *(h.body for h in getattr(n, "handlers", []))):
                yield from in_cima(pezzo)


def chi_chiama_chi(cartella: pathlib.Path) -> dict[str, list[str]]:
    nomi = {x.stem for x in cartella.glob("*.py")}
    grafo = {}
    for x in sorted(nomi):
        va = set()
        for n in in_cima(ast.parse((cartella / f"{x}.py").read_text(encoding="utf-8-sig")).body):
            if isinstance(n, ast.ImportFrom) and (n.level == 1 or (n.module or "").split(".")[0] == cartella.name):
                dentro = (n.module or "").split(".")[0 if n.level else 1:]
                va |= {dentro[0]} if dentro and dentro[0] else {a.name for a in n.names}
        grafo[x] = sorted(va & nomi - {x})
    return grafo


def giri(grafo: dict[str, list[str]]) -> list[set[str]]:
    """I gruppi di file da cui, di import in import, si torna al punto di partenza."""
    numero, basso, pila, trovati = {}, {}, [], []

    def vai(v):
        numero[v] = basso[v] = len(numero)
        pila.append(v)
        for w in grafo[v]:
            if w not in numero:
                vai(w)
                basso[v] = min(basso[v], basso[w])
            elif w in pila:
                basso[v] = min(basso[v], numero[w])
        if basso[v] == numero[v]:
            gruppo = set(pila[pila.index(v):])
            del pila[pila.index(v):]
            if len(gruppo) > 1:
                trovati.append(gruppo)
    for v in grafo:
        if v not in numero:
            vai(v)
    return trovati


ver(giri({"a": ["b"], "b": ["c"], "c": ["a"], "d": ["a"]}) == [{"a", "b", "c"}] and not giri({"a": ["b", "c"], "b": ["c"], "c": []}), "un giro si riconosce, una fila no")
grafo = chi_chiama_chi(RADICE / "app")
ver(len(grafo) > 500 and "da_cercare" in grafo["smista"], "gli import si leggono", (len(grafo), grafo.get("smista")))
nuovi = [sorted(g) for g in giri(grafo) if not any(g <= noto for noto in SI_SA)]
ver(not nuovi, "nessun giro nuovo: l'import va messo dentro alla funzione che lo usa", nuovi)

# Da qualunque file si parta, i giri che ci sono funzionano. E anche il file che non andava.
for nome in ("programma_film", *sorted(set().union(*(g for g in giri(grafo))))):
    for m in [m for m in sys.modules if m == "app" or m.startswith("app.")]:
        del sys.modules[m]
    try:
        importlib.import_module(f"app.{nome}")
        errore = ""
    except Exception as e:  # noqa: BLE001
        errore = f"{type(e).__name__}: {e}"
    ver(not errore, f"si puo' partire da {nome}", errore)

print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
