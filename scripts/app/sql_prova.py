"""SQL nel pannello di Jack Code: gira in un database in memoria, nuovo a ogni avvio.

Niente file, niente rete: si prova una query, si creano tabelle e si vedono i risultati. Si interrompe
dopo pochi secondi, e ATTACH / estensioni sono vietati.
"""
from __future__ import annotations

import sqlite3
import time

LIMITE_RIGHE = 200
LIMITE_SECONDI = 5


def _consenti(azione, *_args):
    if azione in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH):
        return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK


def _cella(v):
    if isinstance(v, bytes):
        return f"<{len(v)} byte>"
    return v


def esegui(testo: str) -> dict:
    """Ritorna {"risultati": [{"sql", "colonne", "righe", "troncato"} | {"sql", "messaggio"}], "errore"?}"""
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.set_authorizer(_consenti)
    fine = time.monotonic() + LIMITE_SECONDI
    conn.set_progress_handler(lambda: 1 if time.monotonic() > fine else 0, 10000)
    risultati: list[dict] = []
    errore = ""
    pezzo = ""
    try:
        for ch in testo:
            pezzo += ch
            if ch != ";" or not sqlite3.complete_statement(pezzo):
                continue
            comando, pezzo = pezzo.strip(), ""
            cur = conn.execute(comando)
            if cur.description:
                righe = cur.fetchmany(LIMITE_RIGHE + 1)
                risultati.append({
                    "sql": comando[:200], "colonne": [d[0] for d in cur.description],
                    "righe": [[_cella(v) for v in r] for r in righe[:LIMITE_RIGHE]], "troncato": len(righe) > LIMITE_RIGHE,
                })
            else:
                n = cur.rowcount
                risultati.append({"sql": comando[:200], "messaggio": f"Fatto{f' ({n} righe)' if n and n > 0 else ''}."})
        if pezzo.strip():
            errore = "L'ultima istruzione non finisce con «;»."
    except sqlite3.Error as e:
        errore = "Tempo massimo superato: interrotto." if "interrupted" in str(e).lower() else f"Errore SQL: {e}"
    finally:
        conn.close()
    return {"risultati": risultati, "errore": errore}
