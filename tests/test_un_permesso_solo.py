"""«La richiesta e' gia' il permesso, al massimo una conferma»: due caselle dello stesso foglio, per la stessa cosa chiesta, sono un permesso solo (1/1/2027). Senza AI vera, nella casa finta."""
from __future__ import annotations

import casa_finta
from casa_finta import *  # noqa: F401,F403

import io

import openpyxl


def foglio() -> bytes:
    w = openpyxl.Workbook()
    f = w.active
    f.title = "Conti"
    f.append(["Voce", "Importo"])
    for x in (("luce", 80), ("acqua", 40), ("gas", 95), ("internet", 29)):
        f.append(x)
    b = io.BytesIO()
    w.save(b)
    return b.getvalue()


def prova(testo: str, mosse: list, modo: str) -> tuple[int, list]:
    pulita()
    DOC.mkdir(parents=True, exist_ok=True)
    for n in ("casa.xlsx", "ufficio.xlsx"):
        (DOC / n).write_bytes(foglio())
    jack(testo, *mosse, "Fatto.", modo=modo)
    return len(casa_finta.DOMANDE), [openpyxl.load_workbook(DOC / n).active[f"B{i}"].value for n in ("casa.xlsx", "ufficio.xlsx") for i in range(2, 6)]


metti = lambda casella, v, file="casa": [("pc_foglio", {"file": f"Documenti/{file}.xlsx", "che": "scrivi", "foglio": "Conti", "casella": casella, "valore": v})]  # noqa: E731
CHIESTO = "Nei conti di casa, un Excel nei Documenti, c'è qualcosa che non va: guarda le bollette e sistemalo"
DUE = [metti("B2", "85"), metti("B4", "99")]
for modo, attese in (("auto", 0), ("accetta", 1), ("manuale", 2)):
    quante, adesso = prova(CHIESTO, DUE, modo)
    ver((quante, adesso) == (attese, [85, 40, 99, 29, 80, 40, 95, 29]), f"{modo}: {attese} conferme per due caselle dello stesso foglio", (quante, adesso))
quante, adesso = prova(CHIESTO + ", e anche in quelli di ufficio", [metti("B2", "85"), metti("B2", "86", "ufficio"), metti("B3", "41", "ufficio")], "accetta")
ver((quante, adesso) == (2, [85, 40, 95, 29, 86, 41, 95, 29]), "un altro foglio e' un altro permesso", (quante, adesso))
SENZA = "Guarda i conti di casa, un Excel nei Documenti, e dimmi se c'è qualcosa che non va, senza cambiare niente"
quante, adesso = prova(SENZA, DUE, "accetta")
ver((quante, adesso[:4]) == (0, [80, 40, 95, 29]), "ha detto di non cambiare niente: la prima volta non si chiede nemmeno, e non si tocca (non_toccarlo.py)", (quante, adesso))
quante, _adesso = prova(SENZA, [DUE[0], DUE[0], DUE[1], DUE[1]], "accetta")
ver(quante >= 2, "se insiste si chiede ogni volta", quante)
quante, _adesso = prova(CHIESTO, [DUE[0], [("pc_foglio", {"file": "Documenti/casa.xlsx", "che": "togli", "foglio": "Conti", "quale": "internet"})]], "accetta")
ver(quante == 2, "togliere una riga si chiede a parte", quante)
fine()
