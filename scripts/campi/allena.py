"""Insegna a Jack a capire di che campo e' una richiesta (app/campi.py) e scrive app/campi_pesi.json.

Si rilancia quando si aggiungono frasi a esempi.txt. Serve numpy (solo qui, non sul server) e la chiave di Cloudflare nel
.env per i vettori di significato (circa 20 «neuroni» in tutto, dei 10.000 gratuiti del giorno):

    python -m pip install numpy
    python scripts/campi/allena.py            # impara, misura e scrive i pesi
    python scripts/campi/allena.py --misura   # solo la misura coi pesi di adesso (niente numpy ne' chiavi)

campione.json: 390 messaggi, 60 seguiti e 156 messaggi lunghi scritti da chi non ha visto le regole. Meta' («sviluppo») aiuta
a imparare, l'altra meta' («tenuta») serve SOLO a misurare: non va mai usata per insegnare ne' letta per correggere le
regole, se no la misura non dice piu' la verita'. I lunghi (110 lettere e piu', quasi tutti racconti con una domanda dentro)
ci sono dal 22/12/2026: coi soli messaggi corti la misura diceva 96% e intanto quelli lunghi finivano tra i riassunti."""
from __future__ import annotations

import asyncio
import base64
import json
import os
import sys
from pathlib import Path

QUI = Path(__file__).resolve().parent
RADICE = QUI.parent.parent
for nome in ("DATI_LOCALI", "SUPABASE_URL", "SUPABASE_KEY"):
    os.environ[nome] = ""  # mai i dati veri
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # con piu' fili su matrici piccole il PC si pianta
sys.path.insert(0, str(RADICE))
from app import campi  # noqa: E402

DIM_PAROLE = 8192


def esempi() -> list[tuple[str, str]]:
    righe, ora = [], ""
    for riga in (QUI / "esempi.txt").read_text(encoding="utf-8").splitlines():
        if riga.startswith("## "):
            ora = riga[3:].strip()
        elif riga.strip() and not riga.startswith("#"):
            righe.append((ora, riga.strip()))
    sbagliati = {c for c, _ in righe} - set(campi.CAMPI)
    if sbagliati:
        raise SystemExit(f"campi che non esistono in esempi.txt: {sbagliati}")
    return righe


def campione() -> dict:
    return json.loads((QUI / "campione.json").read_text(encoding="utf-8"))


def misura(vettori: dict | None = None) -> dict:
    """Quanti ne azzecca sulla meta' tenuta da parte: singoli (senza e con il significato) e seguiti."""
    tenuta = campione()["tenuta"]
    fuori = {}
    for come, vs in (("senza rete", None), ("col significato", vettori)):
        if come != "senza rete" and not vs:
            continue
        giusti, per_campo = 0, {}
        for x in tenuta["singoli"]:
            v = vs.get(campi.testo_per_il_significato(x["testo"])) if vs else None
            ok = campi.campo(x["testo"], vettore=v)[0] == x["campo"]
            giusti += ok
            fatti, tutti = per_campo.get(x["campo"], (0, 0))
            per_campo[x["campo"]] = (fatti + ok, tutti + 1)
        fuori[come] = giusti / len(tenuta["singoli"])
        print(f"{come}: {giusti} su {len(tenuta['singoli'])}  " + "  ".join(f"{c} {a}/{b}" for c, (a, b) in per_campo.items()))
        seguiti = sum(campi.campo(x["testo"], [x["prima"]], vettore=vs.get(campi.testo_per_il_significato(x["testo"])) if vs else None)[0]
                      == x["campo"] for x in tenuta["seguiti"])
        fuori[come + ", seguiti"] = seguiti / len(tenuta["seguiti"])
        print(f"   seguiti: {seguiti} su {len(tenuta['seguiti'])}")
        lunghi = sum(campi.campo(x["testo"], vettore=vs.get(campi.testo_per_il_significato(x["testo"])) if vs else None)[0]
                     in (x["campo"], *x["anche"]) for x in tenuta["lunghi"])
        fuori[come + ", lunghi"] = lunghi / len(tenuta["lunghi"])
        print(f"   lunghi: {lunghi} su {len(tenuta['lunghi'])}")
    return fuori


async def _vettori(testi: list[str]) -> dict[str, list[float]]:
    from app import memoria_semantica
    fuori: dict[str, list[float]] = {}
    for i in range(0, len(testi), 50):
        gruppo = testi[i:i + 50]
        vs = await memoria_semantica.vettori(gruppo, 40)
        if not vs:
            raise SystemExit("i vettori non arrivano: controlla CLOUDFLARE_ACCOUNT_ID e CLOUDFLARE_API_TOKEN nel .env")
        fuori.update({t: list(v) for t, v in zip(gruppo, vs)})
    return fuori


def _allena(np, X, y, l2: float, giri: int, passo: float):
    """Regressione logistica a piu' classi, a mano: poche righe e niente librerie in piu'."""
    k = len(campi.CAMPI)
    W, b = np.zeros((k, X.shape[1]), np.float32), np.zeros(k, np.float32)
    Y, vW, vb = np.eye(k, dtype=np.float32)[y], 0, 0
    for _ in range(giri):
        P = X @ W.T + b
        P = np.exp(P - P.max(1, keepdims=True))
        E = (P / P.sum(1, keepdims=True) - Y) / len(X)
        vW, vb = .9 * vW - passo * (E.T @ X + l2 * W), .9 * vb - passo * E.sum(0)
        W, b = W + vW, b + vb
    return W, b


def _stringi(np, W, b) -> dict:
    """Un numero da -127 a 127 per peso (un byte): il file resta piccolo e i voti cambiano di un niente."""
    scala = np.abs(W).max(1) / 127
    return {"dim": int(W.shape[1]), "base": [round(float(x), 5) for x in b], "scala": [float(f"{x:.6g}") for x in scala],
            "pesi": base64.b64encode(np.round(W / scala[:, None]).astype(np.int8).tobytes()).decode()}


def main() -> None:
    if "--misura" in sys.argv:
        misura()
        return
    import numpy as np
    dati = esempi() + [(x["campo"], x["testo"]) for x in campione()["sviluppo"]["singoli"]]
    y = np.array([campi.CAMPI.index(c) for c, _ in dati])
    parole = np.zeros((len(dati), DIM_PAROLE), np.float32)
    for n, (_, testo) in enumerate(dati):
        for i, x in campi.posti(testo, DIM_PAROLE).items():
            parole[n, i] = x
    chiavi = [campi.testo_per_il_significato(t) for _, t in dati]
    prova = [campi.testo_per_il_significato(x["testo"]) for g in ("singoli", "seguiti", "lunghi") for x in campione()["tenuta"][g]]
    vettori = asyncio.run(_vettori(list(dict.fromkeys(chiavi + prova))))
    significato = np.array([vettori[t] for t in chiavi], dtype=np.float32)
    print(f"{len(dati)} esempi")
    pesi = {"campi": list(campi.CAMPI), "esempi": len(dati),
            "parole": _stringi(np, *_allena(np, parole, y, 5e-5, 300, 12.0)),
            "significato": _stringi(np, *_allena(np, significato, y, 5e-5, 450, 8.0))}
    (RADICE / "app" / "campi_pesi.json").write_text(json.dumps(pesi, ensure_ascii=False), encoding="utf-8", newline="\n")
    campi._pesi.cache_clear()
    misura(vettori)


if __name__ == "__main__":
    main()
