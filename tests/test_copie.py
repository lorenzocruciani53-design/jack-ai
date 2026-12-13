"""La cartella scripts/ e' una copia per chi installa: deve restare uguale all'originale."""
import filecmp, pathlib, sys
R = pathlib.Path(__file__).resolve().parent.parent
diversi = []
for nome in ("app", "static"):
    for f in (R / nome).rglob("*"):
        if f.is_file() and "__pycache__" not in f.parts:
            copia = R / "scripts" / f.relative_to(R)
            if not copia.exists() or not filecmp.cmp(f, copia, shallow=False):
                diversi.append(str(f.relative_to(R)))
print("OK   copie allineate" if not diversi else "FAIL copie diverse: " + ", ".join(diversi[:10]))
sys.exit(1 if diversi else 0)
