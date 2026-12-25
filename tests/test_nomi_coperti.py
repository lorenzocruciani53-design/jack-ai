"""Un nome di sistema.js coperto da una variabile di un altro file: il pulsante che lo chiama si ferma senza dire niente.

Il 25/12 «Collega» dei connettori non faceva nulla per questo: `inCorso`, in impostazioni.js, era anche un elenco."""
import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"
FUNZIONI = re.findall(r"^(?:async )?function (\w+)\(", (STATIC / "sistema.js").read_text(encoding="utf-8"), re.M)
FATTE_PER_ESSERE_CHIAMATE = re.compile(r"\s*(?:async\b|function\b|\([^()]*\)\s*=>|\w+\s*=>|window\.|\w+\.\w+)")


def coperti(testo: str) -> list[str]:
    """I nomi dichiarati come valore in cima al file (rientro 0 o 2) e poi chiamati come funzioni."""
    fuori = []
    for nome in FUNZIONI:
        for m in re.finditer(rf"^(?: {{2}})?(?:const|let|var) {nome}\s*=", testo, re.M):
            if not FATTE_PER_ESSERE_CHIAMATE.match(testo, m.end()) and re.search(rf"(?<![\w.$]){nome}\(", testo):
                fuori.append(nome)
    return fuori


def main() -> None:
    assert "inCorso" in FUNZIONI, "sistema.js non ha più inCorso: la prova va aggiornata"
    assert coperti("  const inCorso = new Map();\n  inCorso(b);\n") == ["inCorso"]
    assert coperti("  const inCorso = (b) => b;\n  inCorso(b);\n") == []
    male = {f.name: c for f in sorted(STATIC.glob("*.js")) if f.name != "sistema.js" and (c := coperti(f.read_text(encoding="utf-8")))}
    assert not male, f"nomi di sistema.js coperti e poi chiamati: {male}"
    print("OK nomi coperti")


if __name__ == "__main__":
    main()
