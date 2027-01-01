"""Tre movimenti di cassa dimenticati, «in ordine di data insieme agli altri»: erano finiti in fondo (1/1/2027)."""
import datetime

import openpyxl
from casa_finta import DOC, fine, jack, pulita, ver

from app import righe_in_ordine as R

D = datetime.date
C_ERANO = [(D(2026, 10, 1), "In cassa a inizio ottobre", None, None), (D(2026, 10, 3), "Tessera Nello", 25, None), (D(2026, 11, 14), "Castagnata", 143.5, None), (D(2026, 11, 14), "Castagne e vino", None, 62.8), (D(2026, 12, 19), "Panettoni", None, 40), (D(2026, 12, 29), "Bolletta luce", None, 74.2)]
NUOVE = [{"Data": "20/12/2026", "Che cosa": "Gesso e palline", "Uscite": 38.5}, {"Data": "28/12/2026", "Che cosa": "Gara di briscola", "Entrate": 126}, {"Data": "30/12/2026", "Che cosa": "Tessera Armando", "Entrate": 25}]
CHIEDE = "Tengo i conti della bocciofila in cassa.xlsx, nei Documenti. Mi ci scrivi questi che sono rimasti indietro? Il 20 dicembre spesi 38 euro e 50 di gesso e palline, il 28 incassati 126 euro con la gara di briscola, il 30 Armando ha dato i 25 euro della tessera."
IN_ORDINE = CHIEDE + " Vanno in ordine di data insieme agli altri, e il saldo e i totali in fondo devono tornare."


def prepara(al_contrario=False, saldo=True, mischiate=False, da_tre=False):
    pulita()
    wb = openpyxl.Workbook()
    f = wb.active
    f.title = "Cassa"
    f.append(["Data", "Che cosa", "Entrate", "Uscite"] + (["Saldo"] if saldo else []))
    righe = C_ERANO[::-1] if al_contrario else [C_ERANO[i] for i in (3, 0, 5, 1, 4, 2)] if mischiate else C_ERANO
    for i, r in enumerate(righe, 2):
        f.append([*r] + ([318.6 if i == 2 else f"=E{i - 1}+C{i}-D{i}"] if saldo else []))
        f.cell(i, 1).number_format = "dd/mm/yyyy"
    n = len(righe) + 1
    f.append([])
    da = 3 if da_tre else 2   # il saldo d'inizio fuori dalla somma, com'era nel foglio vero della prova
    f.append([None, "Totale", f"=SUM(C{da}:C{n})", f"=SUM(D{da}:D{n})"])
    if saldo:
        f.append([None, "In cassa", None, None, f"=E2+C{n + 2}-D{n + 2}" if da_tre else f"=E{n}"])
    wb.save(DOC / "cassa.xlsx")


def foglio(valori=True):
    return [[v.date() if isinstance(v, datetime.datetime) else v for v in r] for r in openpyxl.load_workbook(DOC / "cassa.xlsx", data_only=valori).active.iter_rows(min_row=2, values_only=True)]


LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/cassa.xlsx"]})]
AGGIUNGI = [("pc_foglio", {"file": "Documenti/cassa.xlsx", "che": "aggiungi", "foglio": "Cassa", "righe": NUOVE})]
GIUSTO = [D(2026, 10, 1), D(2026, 10, 3), D(2026, 11, 14), D(2026, 11, 14), D(2026, 12, 19), D(2026, 12, 20), D(2026, 12, 28), D(2026, 12, 29), D(2026, 12, 30)]
for nome, chiede in (("lo chiede", IN_ORDINE), ("non lo dice, ma era in ordine", CHIEDE), ("la somma parte dalla seconda", IN_ORDINE)):
    prepara(da_tre="seconda" in nome)
    r, volte = jack(chiede, LEGGI, AGGIUNGI, *["Fatto, le ho aggiunte al loro posto."] * 3)
    t = foglio()
    ver([x[0] for x in t[:9]] == GIUSTO and [x[1] for x in t[5:9]] == ["Gesso e palline", "Gara di briscola", "Bolletta luce", "Tessera Armando"], f"al loro posto ({nome})", t)
    saldi, s = [], 318.6
    for x in t[:9]:
        s = round(s + (x[2] or 0) - (x[3] or 0), 2)
        saldi.append(s)
    ver([round(x[4], 2) for x in t[:9]] == saldi and [x for x in t if x[1] == "In cassa"][0][4] is not None and round([x for x in t if x[1] == "In cassa"][0][4], 2) == saldi[-1], f"il saldo riga per riga, e in cassa ({nome})", ([x[4] for x in t], saldi))
    ver([x for x in t if x[1] == "Totale"][0][2:4] == [319.5, 215.5] and foglio(False)[5][4] == "=E6+C7-D7", f"i totali, e le formule restano formule ({nome})", ([x for x in t if x[1] == "Totale"], foglio(False)[5]))
    ver(any("al loro posto" in str(m["content"]) for m in volte[-1] if m.get("role") == "tool"), f"e Jack lo sa ({nome})")
prepara(saldo=False, al_contrario=True)
jack(IN_ORDINE, LEGGI, AGGIUNGI, *["Fatto."] * 3)
ver([x[0] for x in foglio()[:9]] == GIUSTO[::-1], "dal piu' nuovo, se era cosi'", foglio())
prepara(mischiate=True, saldo=False)
jack(CHIEDE, LEGGI, AGGIUNGI, *["Fatto."] * 3)
ver([x[1] for x in foglio()[6:9]] == ["Gesso e palline", "Gara di briscola", "Tessera Armando"] and foglio()[0][1] == "Castagne e vino", "se non era in ordine, restano in fondo", foglio())
prepara()
jack(CHIEDE + " Mettili in fondo.", LEGGI, AGGIUNGI, *["Fatto."] * 3)
ver([x[1] for x in foglio()[6:9]] == ["Gesso e palline", "Gara di briscola", "Tessera Armando"], "se le vuole in fondo, in fondo", foglio())
prepara(al_contrario=True)   # il saldo parte da sotto: li' non si puo'
r, volte = jack(IN_ORDINE, LEGGI, AGGIUNGI, *["Fatto."] * 3)
ver(any("IN FONDO" in str(m["content"]) for m in volte[-1] if m.get("role") == "tool") or [x[0] for x in foglio()[:9]] == GIUSTO[::-1], "se non si puo', Jack sa che sono in fondo", foglio())
ver(R.fuori_posto("", None, 2) is None and R.fuori_posto("[Foglio: A]\nNome | Anni\nAda | 3\nIvo | 4", "A", 1) is None, "senza date, niente")
fine()
