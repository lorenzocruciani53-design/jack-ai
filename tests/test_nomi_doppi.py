"""Un nome definito due volte nello stesso file: il secondo cancella il primo senza dire niente, e chi chiamava il primo si trova un'altra cosa. Il 26/12/2026 una funzione nuova con lo
stesso nome di una vecchia fermava con un errore certi messaggi normali della chat. Lanciare: python tests/test_nomi_doppi.py"""
import ast
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
rotti = 0


def nomi(n) -> list[str]:
    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [] if any(isinstance(d, ast.Call) for d in n.decorator_list) else [n.name]   # @router.get(…): quella vive nel suo indirizzo, non nel nome
    if isinstance(n, ast.Assign):
        return [t.id for t in n.targets if isinstance(t, ast.Name)]
    return [n.target.id] if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name) else []


def doppi(testo: str) -> list[tuple]:
    """(nome, riga del primo, riga del secondo). «_PAROLE = compila(_PAROLE)» parte dal primo e va bene."""
    visti, fuori = {}, []
    for n in ast.parse(testo).body:
        for x in nomi(n):
            dal_primo = not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.value is not None and any(isinstance(y, ast.Name) and y.id == x for y in ast.walk(n.value))
            if x in visti and not dal_primo:
                fuori.append((x, visti[x], n.lineno))
            visti[x] = n.lineno
    return fuori


def ver(c, nome, extra=""):
    global rotti
    rotti += not c
    print("OK  " if c else "FAIL", nome, "" if c else extra)


ver(doppi("def a(x):\n    return 1\n\n\ndef a(y, z):\n    return 2\n") == [("a", 1, 5)], "due funzioni con lo stesso nome si vedono")
ver(doppi("X = 'a b'\nX = X.split()\n") == [], "un nome che riparte dal suo valore di prima va bene")
for f in sorted((RADICE / "app").rglob("*.py")):
    trovati = doppi(f.read_text(encoding="utf-8"))
    if trovati:
        ver(False, f"{f.name}: ogni nome e' definito una volta sola", [f"«{n}» alla riga {a} e alla riga {b}" for n, a, b in trovati])
ver(not rotti, "nessun nome si cancella da solo in tutta l'app")
print("\nTUTTO OK" if not rotti else f"\nNON VA: {rotti}")
sys.exit(bool(rotti))
