"""Le prove divise su piu' macchine di GitHub (esegui_tutti.py --pezzo 2/4): messe insieme devono essere tutte, e nessuna due volte. Senza server e senza AI.

Su una macchina sola, dal 30/12/2026, non finivano nei quaranta minuti e GitHub le interrompeva: la spunta non diventava mai verde. Con una macchina che manca, o contata male, un quarto delle prove non girerebbe piu' e non se
ne accorgerebbe nessuno."""
import pathlib
import re
import sys

QUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))
import esegui_tutti as E  # noqa: E402

sbagliate = []


def ver(giusto, che_cosa, extra=""):
    print(("OK   " if giusto else "FAIL ") + che_cosa + ("" if giusto else f"   -> {extra}"))
    if not giusto:
        sbagliate.append(che_cosa)


TUTTE = sorted(p.stem for p in QUI.glob("test_*.py"))
for quante in (1, 2, 4, 7):
    pezzi = [E.il_pezzo(TUTTE, f"{n}/{quante}") for n in range(1, quante + 1)]
    ver(sorted(sum(pezzi, [])) == TUTTE, f"su {quante} macchine: tutte, e nessuna due volte", [len(p) for p in pezzi])
    ver(max(map(len, pezzi)) - min(map(len, pezzi)) <= 1, f"su {quante} macchine: divise in parti uguali", [len(p) for p in pezzi])
for sbagliato in ("0/4", "5/4"):
    try:
        E.il_pezzo(TUTTE, sbagliato)
        ver(False, f"«{sbagliato}»: non c'e', e si ferma")
    except SystemExit:
        ver(True, f"«{sbagliato}»: non c'e', e si ferma")

lavoro = (QUI.parent / ".github" / "workflows" / "test.yml").read_text(encoding="utf-8")
macchine = [int(n) for n in re.search(r"pezzo: \[([\d, ]+)\]", lavoro)[1].split(",")]
quante = int(re.search(r"esegui_tutti\.py --pezzo \$\{\{ matrix\.pezzo \}\}/(\d+)", lavoro)[1])
ver(macchine == list(range(1, quante + 1)), "GitHub: c'e' una macchina per ogni pezzo", (macchine, quante))
ver("fail-fast: false" in lavoro, "GitHub: una prova rossa non ferma le altre macchine, cosi' si vedono tutte insieme")

print(f"{len(TUTTE)} prove divise in {quante}: " + ("TUTTO OK" if not sbagliate else f"{len(sbagliate)} da guardare"))
sys.exit(bool(sbagliate))
