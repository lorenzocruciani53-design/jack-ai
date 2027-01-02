"""Le note dell'utente non si coprono se nessuno le ha nominate (app/gia_scritto_li.py): 2/1/2027. Nomi inventati."""
import time

import openpyxl
from casa_finta import DOC, fine, jack, ver

from app import gia_scritto_li as G

FOGLIO = "[Foglio: Iscritti]\nNome | Quota | Pagato dicembre | Note\nAnna Ferri | 45 | (vuota) | (vuota)\nCarla Neri | 30 | sì | contanti\nUgo Tozzi | 45 | (vuota) | porta i tappetini"
CHIEDE = "guardi chi mi ha pagato il corso di yoga di dicembre e glielo segni con un sì nel foglio corso yoga? poi dimmi chi manca che gli scrivo"
st = lambda testo=FOGLIO: {"documenti_letti": {"Documenti/corso yoga.xlsx": testo}}  # noqa: E731
a = lambda *righe, **k: {"che": "compila", "file": ["Documenti/corso yoga.xlsx"], "righe": list(righe), **k}  # noqa: E731
UGO = {"Nome": "Ugo Tozzi", "Note": "da scrivere - mancante dicembre"}
s = st()
m = G.fermo(s, a({"Nome": "Anna Ferri", "Note": "da scrivere"}, UGO), CHIEDE)
ver(m.startswith("NON SCRITTO ANCORA") and "Ugo Tozzi: «porta i tappetini»" in m and "Anna" not in m, "ferma, e dice che cosa si perderebbe", m)
ver(G.fermo(s, a({"Nome": "Anna Ferri", "Note": "da scrivere"}, UGO), CHIEDE) == "", "la stessa ripetuta passa")
for che, righe, chiesto in (("la casella è vuota", [{"Nome": "Anna Ferri", "Note": "da scrivere"}], CHIEDE), ("la colonna l'ha nominata", [UGO], "scrivi nelle note chi devo ancora sentire"), ("vuole aggiornare", [UGO], "aggiorna il foglio yoga"),
                            ("quello che c'era resta", [{"Nome": "Ugo Tozzi", "Note": "porta i tappetini; da scrivere"}], CHIEDE), ("sono parole sue", [{"Nome": "Ugo Tozzi", "Note": "viene col fratello"}], "segna che Ugo viene col fratello"),
                            ("un sì o un numero", [{"Nome": "Carla Neri", "Pagato dicembre": "no", "Quota": 45}], CHIEDE), ("la riga non si trova", [{"Nome": "Ugo Tozzo", "Note": "x y z"}], CHIEDE)):
    ver(G.fermo(st(), a(*righe), chiesto) == "", f"zitto: {che}", G.fermo(st(), a(*righe), chiesto))
ver(G.fermo(st(), a(UGO, solo_vuote=True), CHIEDE) == "" and G.fermo({}, a(UGO), CHIEDE) == "" and G.fermo(st(), {"che": "aggiungi", "righe": [UGO]}, CHIEDE) == "", "solo le vuote, foglio mai letto, righe nuove: niente")

wb = openpyxl.Workbook()
for r in (["Nome", "Quota", "Pagato dicembre", "Note"], ["Anna Ferri", 45, None, None], ["Carla Neri", 30, "sì", "contanti"], ["Ugo Tozzi", 45, None, "porta i tappetini"]):
    wb.active.append(r)
wb.save(DOC / "corso yoga.xlsx")
F = "Documenti/corso yoga.xlsx"
r, _v = jack("Nel foglio corso yoga, nei Documenti, segna sì a dicembre ad Anna Ferri, e dimmi chi manca che gli scrivo", [("pc_file_leggi", {"azione": "leggi", "file": F})], [("pc_foglio", {"file": F, "che": "compila", "righe": [{"Nome": "Anna Ferri", "Pagato dicembre": "sì"}]})],
           [("pc_foglio", {"file": F, "che": "compila", "righe": [UGO]})], "Ho segnato Anna Ferri. Manca Ugo Tozzi.")
ora = [[c.value for c in x] for x in openpyxl.load_workbook(DOC / "corso yoga.xlsx").active.iter_rows(min_row=2)]
ver(ora[0][2] == "sì" and ora[2][3] == "porta i tappetini", "in Jack intero la nota resta", ora)
t0 = time.time()
for storto in (None, [], [None], [[1]], [{"Nome": None}], [{"Nome": "x" * 90000}] * 300):
    G.fermo(st(), {"che": "compila", "file": storto, "righe": storto}, CHIEDE), G.fermo(st("a | b\n" * 4000), a({"a": "b"}), "x" * 90000)
ver(time.time() - t0 < 3, "svelto", round(time.time() - t0, 2))
fine()
