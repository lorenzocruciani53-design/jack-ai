"""Il manuale di Jack da riga di comando (le voci stanno in app/manuale_dati, le regole nel suo LEGGIMI.md).

  python scripts/manuale.py controlla [argomento …]   cosa non va nelle voci (una voce scaduta e' un errore solo se si dice l'argomento: chi la sta scrivendo)
  python scripts/manuale.py scadono [giorni]          le voci scadute o che scadono presto (45 giorni): Jack smette da solo di usarle, vanno rifatte o tolte
  python scripts/manuale.py cerca "domanda"           cosa troverebbe Jack (con le sole parole)
  python scripts/manuale.py significati               i significati delle voci nuove o cambiate (servono le chiavi di Cloudflare nel .env: costa quasi niente)
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
DATI = RADICE / "app" / "manuale_dati"
CAMPI = {"nome", "chiede", "anche", "sapere", "mai", "fonte", "fino", "detto", "vuole"}

SCADUTA = "«fino» e' gia' passato"


_COGNOME = re.compile(r"\b(?:[Ss]ignora?|[Dd]ott(?:or|oressa|\.ssa|\.)|[Gg]entile|[Ee]gregi[oa]|[Pp]rof(?:essor|essoressa|\.)|[Aa]vv(?:ocato|\.)|[Mm]i chiamo) (?!Rossi\b)(?:[Dd]ottor(?:essa)? |[Ss]ignora? )?[A-Z][a-zà-ù]{3,}")


def _voce_storta(v: dict, nomi: set[str]) -> list[str]:
    male = []
    if strani := set(v) - CAMPI:
        male.append(f"campi che non esistono: {', '.join(sorted(strani))}")
    nome, chiede, sapere, mai = v.get("nome"), v.get("chiede"), v.get("sapere"), v.get("mai", "")
    if not isinstance(nome, str) or not 4 <= len(nome) <= 90:
        male.append("nome mancante o troppo lungo (90 caratteri)")
    elif nome.lower() in nomi:
        male.append("nome gia' usato")
    if not isinstance(chiede, list) or not 4 <= len(chiede) <= 8 or not all(isinstance(c, str) and 6 <= len(c) <= 110 for c in chiede):
        male.append("«chiede»: da 4 a 8 frasi, corte")
    if not isinstance(anche := v.get("anche", []), list) or len(anche) > 20 or not all(isinstance(c, str) and 4 <= len(c) <= 120 for c in anche):
        male.append("«anche»: al massimo 20 frasi, corte")
    if not isinstance(sapere, str) or not 60 <= len(sapere) <= 600:
        male.append(f"«sapere»: da 60 a 600 caratteri (sono {len(sapere or '')})")
    if not isinstance(mai, str) or len(mai) > 200:
        male.append("«mai»: al massimo 200 caratteri")
    # Le parole delle schede sono per Jack parole come le altre, e non le toglie piu' dalle ricerche sul web: il cognome di un esempio ci finirebbe (1/1/2027).
    if m := _COGNOME.search(" ".join(str(x) for x in (nome, sapere, mai, *(chiede or ()), *(v.get("anche") or ())))):
        male.append(f"un cognome d'esempio («{m[0]}»): scrivere «e il cognome»")
    if "fonte" in v and not re.match(r"https?://\S+$", str(v["fonte"])):
        male.append("«fonte»: un indirizzo web")
    if "vuole" in v:
        sys.path.insert(0, str(RADICE))
        from app import manuale
        vuole = v["vuole"]
        if not isinstance(vuole, list) or not 1 <= len(vuole) <= 40 or not all(isinstance(c, str) and manuale.parole(c) for c in vuole):
            male.append("«vuole»: da 1 a 40 parole che dicono qualcosa")
        elif any(not {r for c in vuole for r in manuale.parole(c)} & set(manuale.parole(c)) for c in chiede or ()):
            male.append("«vuole»: ogni frase di «chiede» deve avere almeno una di quelle parole")
    if v.get("detto", True) is not True:
        male.append("«detto»: true, o niente")
    if "fino" in v:
        try:
            if date.fromisoformat(v["fino"]) <= date.today():
                male.append(SCADUTA)
        except (TypeError, ValueError):
            male.append("«fino»: AAAA-MM-GG")
    return male


def _scadute(giorni: int = -1) -> list[tuple[str, str, int, str]]:
    """(fino a quando, argomento, numero, nome) delle voci che scadono entro quei giorni; senza, solo quelle che Jack non usa gia' piu'."""
    limite, fuori = date.fromordinal(date.today().toordinal() + giorni).isoformat(), []
    for f in sorted(DATI.glob("*.json")):
        try:
            fuori += [(str(v["fino"]), f.stem, n, str(v.get("nome"))) for n, v in enumerate(json.loads(f.read_text("utf-8")), 1) if v.get("fino") and str(v["fino"]) <= limite]
        except ValueError:
            pass   # non si legge: lo dice «controlla»
    return sorted(fuori)


def scadono(giorni: int) -> int:
    voci = _scadute(giorni)
    for fino, argomento, n, nome in voci:
        print(f"{fino}  {argomento} {n} «{nome}»")
    print(f"{len(voci)} voci scadute o che scadono nei prossimi {giorni} giorni.")
    return 0


def _senza_significato(f: Path, voci: list[dict]) -> list[dict]:
    sys.path.insert(0, str(RADICE))
    from app import manuale
    gia = manuale.leggi_significati(f.with_suffix(".significati"))
    return [v for v in voci if isinstance(v.get("nome"), str) and isinstance(v.get("chiede"), list) and manuale.impronta(v) not in gia]


def significati() -> int:
    """Il significato di una voce: la media di quelli del suo nome e dei modi di chiederla."""
    import asyncio
    sys.path[:0] = [str(RADICE), str(RADICE / "scripts" / "qualita")]
    import mondo
    mondo.entra(vere=True)   # delle chiavi vere restano accese solo quelle delle AI
    from app import manuale, memoria_semantica

    async def tutti(testi: list[str]) -> list:
        fuori = []
        for i in range(0, len(testi), 90):
            for _ in range(4):
                if pezzo := await memoria_semantica.vettori(testi[i:i + 90], 40):
                    break
                await asyncio.sleep(5)
            else:
                raise SystemExit("Il servizio dei significati non risponde: riprova piu' tardi.")
            fuori += pezzo
        return fuori

    async def giro() -> None:
        for f in sorted(DATI.glob("*.json")):
            voci, dove = json.loads(f.read_text("utf-8")), f.with_suffix(".significati")
            gia = {chi: list(v) for chi, (_, v) in manuale.leggi_significati(dove).items()}
            nuove = _senza_significato(f, voci)
            vettori = iter(await tutti([t for v in nuove for t in (v["nome"], *v["chiede"])]))
            for v in nuove:
                gia[manuale.impronta(v)] = [sum(x) for x in zip(*(next(vettori) for _ in range(1 + len(v["chiede"]))))]
            servono = {chi: gia[chi] for v in voci if (chi := manuale.impronta(v)) in gia}
            if nuove or len(servono) != len(gia):
                manuale.scrivi_significati(dove, servono)
            print(f"{f.stem}: {len(nuove)} significati nuovi, {len(servono)} in tutto")
    asyncio.run(giro())
    return 0


def controlla(argomenti: list[str]) -> int:
    sbagli = 0
    for f in sorted(DATI.glob("*.json")):
        if argomenti and f.stem not in argomenti:
            continue
        try:
            voci = json.loads(f.read_text("utf-8"))
        except ValueError as exc:
            print(f"{f.name}: non si legge ({exc})")
            sbagli += 1
            continue
        nomi: set[str] = set()
        for n, v in enumerate(voci, 1):
            # Una voce che scade non e' un errore di chi pubblica altro: dal 18/1/2027 le prove sarebbero diventate rosse per tutti.
            for m in [m for m in _voce_storta(v, nomi) if argomenti or m != SCADUTA]:
                print(f"{f.stem} {n} «{str(v.get('nome'))[:50]}»: {m}")
                sbagli += 1
            nomi.add(str(v.get("nome")).lower())
        print(f"{f.stem}: {len(voci)} voci, {sum('fonte' in v for v in voci)} con la fonte, {sum('fino' in v for v in voci)} che scadono"
              + (f"; {n} senza il significato (python scripts/manuale.py significati)" if (n := len(_senza_significato(f, voci))) else ""))
    if not argomenti and (scadute := _scadute()):
        print(f"{len(scadute)} voci scadute, che Jack non usa più: da rifare o da togliere (python scripts/manuale.py scadono).")
    print("Tutto a posto." if not sbagli else f"{sbagli} cose da sistemare.")
    return 1 if sbagli else 0


def cerca(domanda: str) -> int:
    sys.path.insert(0, str(RADICE))
    from app import manuale
    for punti, argomento, v in manuale.trova(domanda, quante=5, tutte=True):
        print(f"{punti:5.2f}  [{argomento}] {v['nome']}\n       {v['sapere'][:160]}")
    print("\nNella chat:", manuale.nota(domanda) or "niente")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 1 and sys.argv[1] == "controlla":
        sys.exit(controlla(sys.argv[2:]))
    if len(sys.argv) > 1 and sys.argv[1] == "scadono":
        sys.exit(scadono(int(sys.argv[2]) if len(sys.argv) > 2 else 45))
    if len(sys.argv) > 1 and sys.argv[1] == "significati":
        sys.exit(significati())
    if len(sys.argv) > 2 and sys.argv[1] == "cerca":
        sys.exit(cerca(" ".join(sys.argv[2:])))
    print(__doc__)
