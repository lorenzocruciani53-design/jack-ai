"""Ogni richiesta normale subito dopo ogni lavoro su un file (1/1/2027): 31 lavori per piu' di 200 richieste. Nessuna si porta dietro il lavoro di prima: ne' il file, ne' la ricerca sul web, ne' i controlli di fine lavoro.
Le chat lunghe a caso (test_chat_lunghe.py) ne trovavano uno ogni tanto; qui ci sono tutte le coppie, senza AI e in pochi secondi."""
import collections
import contextlib
import io
import pathlib
import sys

QUI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(QUI.parent), str(QUI)]
from casa_finta import fine, ver  # noqa: E402

from app import cambia_discorso, dopo_la_domanda, estranei, mai_cercato  # noqa: E402


def elenchi(nome: str, fin_qui: str) -> dict:
    testo = (QUI / nome).read_text(encoding="utf-8")
    spazio = {"__name__": "elenchi", "__file__": str(QUI / nome)}
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(testo[:testo.index(fin_qui)], nome, "exec"), spazio)
    return spazio


normali, lavori = elenchi("test_domande_normali.py", "\nSEGUITI = ["), elenchi("test_lavori_normali.py", "\nfrom app import documento_detto")
LAVORI = [(x[0], x[2]) for x in (*normali["SUI_FILE"], *normali["LAVORI"], *lavori["LAVORI"])]
DOPO = [x for x in dict.fromkeys([x[0] for x in normali["A_VOCE"]] + [x[0] for x in LAVORI]) if x != "non ho capito"]   # dopo un riassunto vuole che glielo rispieghi: li' il documento serve (test_cambia_discorso.py)
ver(len(LAVORI) > 60 and len(DOPO) > 150, f"{len(LAVORI)} lavori, {len(DOPO)} richieste dopo")
male = collections.defaultdict(list)
for sua, jack in LAVORI:
    prima = [("user", sua), ("assistant", jack)]
    if dopo_la_domanda._chiedeva(jack) or cambia_discorso._CHIEDEVA_SENZA_PUNTO.search(jack.lower()):   # ha chiesto lui qualcosa: quello che viene dopo puo' essere la risposta
        continue
    for detto in DOPO:
        if detto == sua or set(cambia_discorso._CHE_POSTO.findall(detto.lower())) & set(cambia_discorso._CHE_POSTO.findall(sua.lower())):   # lo stesso curriculum: un seguito va bene
            continue
        stato = {"detti_prima": prima, "chiesto": detto, "user_message": detto, "messages": []}
        if estranei._continua(stato, detto):
            male["si porta dietro il lavoro", detto].append(sua)
        if mai_cercato._richieste(stato)[1]:
            male["lo cerca insieme", detto].append(sua)
for (che, detto), dopo in sorted(male.items(), key=lambda x: -len(x[1])):
    ver(False, f"{che}: «{detto}»", f"dopo {len(dopo)} lavori, per esempio «{dopo[0]}»")
ver(not male, "nessuna richiesta si porta dietro il lavoro di prima", len(male))
fine()
