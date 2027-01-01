"""«Mi fai lì dentro un grafico a colonne dei consumi?» (1/1/2027, AI vera): il grafico è finito in chat, e nel file no."""
import datetime
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import openpyxl  # noqa: E402
from casa_finta import DOC, fine, jack, ver  # noqa: E402

from app import grafico_li_dentro as G  # noqa: E402

LETTURE = [48210, 49085, 49873, 50702, 51496, 52391, 53466]
CONSUMI = [None, 875, 788, 829, 794, 895, 1075]


def foglio(coi_consumi=False):
    w = openpyxl.Workbook()
    w.active.title = "Contatore"
    w.active.append(["Bar Aurora - contatore della luce"])
    w.active.append([])
    w.active.append(["Giorno", "Lettura (kWh)", *(["Consumo (kWh)"] if coi_consumi else [])])
    for i, x in enumerate(LETTURE):
        giorno = datetime.datetime(2026, i + 1, 1) - datetime.timedelta(1)
        w.active.append([giorno, x, *([CONSUMI[i]] if coi_consumi else [])])
    w.save(DOC / "luce bar.xlsx")


def grafici():
    with zipfile.ZipFile(DOC / "luce bar.xlsx") as z:
        return [z.read(n).decode("utf-8") for n in z.namelist() if "charts/chart" in n]


CHIEDE = "Le letture della luce stanno in luce bar.xlsx, nei Documenti. Mi metti accanto a ogni mese quanto ho consumato, e mi fai lì dentro un grafico a colonne dei consumi?"
LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/luce bar.xlsx"]})]
COLONNA = [("pc_foglio", {"file": "Documenti/luce bar.xlsx", "che": "colonna", "nome_colonna": "Consumo (kWh)", "valori": str(CONSUMI).replace("None", "null")})]
IN_CHAT = [("disegna_grafico", {"tipo": "barre", "titolo": "Consumi del bar", "unita": "kWh", "voci": [{"nome": m, "valore": v} for m, v in zip(("Gennaio", "Febbraio", "Marzo", "Aprile", "Maggio", "Giugno"), CONSUMI[1:])]})]
NEL_FILE = [("pc_foglio", {"file": "Documenti/luce bar.xlsx", "che": "grafico", "tipo": "colonne", "valori": "Consumo (kWh)"})]
DETTO = "Ho messo accanto a ogni mese il consumo, e il grafico a colonne è nello stesso foglio, in luce bar.xlsx."
note = lambda volte: [str(m["content"])[50:300] for v in volte for m in v if m.get("role") == "user" and "Jack, non dell'utente" in str(m.get("content"))]  # noqa: E731
foglio()
r, volte = jack(CHIEDE, LEGGI, COLONNA, IN_CHAT, *[DETTO] * 4)
g = grafici()
ver(len(g) == 1 and "$C$" in g[0] and 'barDir val="col"' in g[0], "il grafico e' nel file, sulla colonna dei consumi", ([x[:200] for x in g], [str(m.get("content"))[:200] for m in volte[-1] if m.get("role") == "tool"][-1:]))
ver(r["reply"] == DETTO and "/media/" not in r["reply"], "e non in chat", r["reply"][-200:])
foglio()
r, volte = jack(CHIEDE, LEGGI, IN_CHAT, COLONNA, NEL_FILE, *[DETTO] * 4)
ver(any("dentro a «Documenti/luce bar.xlsx», non in chat" in str(m.get("content")) for m in volte[-1] if m.get("role") == "tool") and len(grafici()) == 1, "se i numeri nel foglio non ci sono ancora, si dice come si fa", [str(m.get("content"))[:200] for m in volte[-1] if m.get("role") == "tool"])
foglio()
r, volte = jack(CHIEDE, LEGGI, COLONNA, DETTO, NEL_FILE, *[DETTO] * 3)
ver(len(grafici()) == 1 and any("non c'e' ancora" in n for n in note(volte)), "dice di averlo messo, e non c'e': lo mette", note(volte))
foglio()
r, volte = jack(CHIEDE, LEGGI, COLONNA, NEL_FILE, *[DETTO] * 4)
ver(len(grafici()) == 1 and not any("grafico" in n for n in note(volte)) and r["reply"] == DETTO, "fatto giusto subito: niente da dire", note(volte))
foglio(True)
r, volte = jack("In luce bar.xlsx, nei Documenti, ci sono i consumi: me li fai vedere in un grafico?", LEGGI, IN_CHAT, *["Ecco il grafico: il mese in cui hai consumato di più è giugno, con 1.075 kWh."] * 4)
ver(not grafici() and any("già sotto la tua risposta" in str(m.get("content")) for m in volte[-1] if m.get("role") == "tool"), "«me li fai vedere in un grafico»: resta in chat", [str(m.get("content"))[:300] for m in volte[-1] if m.get("role") == "tool"][-1:])

for frase, si in ((CHIEDE, True), ("aggiungi un grafico a torta nel file spese.xlsx", True), ("Dentro all'excel delle spese metti un istogramma", True), ("mettici accanto ai dati un grafico", True), ("add a chart to the spreadsheet", True), ("fammi un grafico delle spese", False),
                  ("leggi il file spese.xlsx. poi fammi un grafico", False), ("nel foglio correggi il totale e poi fammi vedere un grafico qui in chat", False), ("fammi un nuovo file con un grafico", False), ("metti il grafico nella presentazione", False), ("aggiungi una riga nel foglio", False),
                  ("metti un grafico in un altro file", False)):
    ver(G.lo_vuole(frase) is si, f"«{frase[:60]}»", G.lo_vuole(frase))
TESTO = "[Foglio: Casa]\nMese | Entrate | Uscite\nGennaio | 1.500,00 | 900\nFebbraio | 1400 | 1.100,50\n\n[Foglio: Bar]\nMese | Uscite\nGennaio | 12\nFebbraio | 13"
ver(G._colonna(TESTO, [{"valore": 900}, {"valore": 1100.5}]) == ("Casa", "Uscite") and G._colonna(TESTO, [["Gennaio", 12], ["Febbraio", 13]]) == ("Bar", "Uscite") and G._colonna(TESTO, [{"valore": 1}, {"valore": 2}]) == ("", ""), "quale colonna", G._colonna(TESTO, [{"valore": 900}, {"valore": 1100.5}]))
ver(G._colonna("", [None, 3, "x"]) == ("", "") and G._colonna(TESTO, [None, {"valore": None}, [], ()]) == ("", ""), "argomenti strani")
fine()
