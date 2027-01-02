"""Il modulo riempito una casella per volta, e a meta' «tutto inserito» (2/1/2027)."""
import time

from casa_finta import DOC, F, fine, jack, pulita, ver  # noqa: F401

from app import una_casella_alla_volta as U

GIORNI = ["26 dicembre", "28 dicembre", "30 dicembre", "Da mandare"]
CONTA = {"Merlo": (2, 3, 0, 3), "Pettirosso": (1, 0, 1, 1), "Passero": (7, 9, 12, 12), "Tortora": (0, 2, 3, 3), "Gazza": (0, 1, 0, 1)}
CHIEDE = "Ho contato gli uccelli: merlo 2, 3 e 0; pettirosso 1, 0, 1; passero 7, 9, 12; tortora 0, 2, 3; gazza 0, 1, 0. Il modulo è conta.xlsx, nei Documenti: me lo riempi tu? Da mandare è il numero più alto."


def modulo():
    import openpyxl
    w = openpyxl.Workbook()
    f = w.active
    f.title = "Modulo"
    f.append(["Specie", *GIORNI])
    for s in CONTA:
        f.append([s])
    w.save(DOC / "conta.xlsx")


def com_e():
    import openpyxl
    return {r[0]: tuple(r[1:5]) for r in openpyxl.load_workbook(DOC / "conta.xlsx").active.iter_rows(values_only=True, min_row=2)}


def una(specie, k):
    return [("pc_foglio", {"file": "Documenti/conta.xlsx", "che": "scrivi", "quale": specie, "colonna": GIORNI[k], "valore": str(CONTA[specie][k])})]


LETTO = [("pc_file_leggi", {"azione": "leggi", "file": "Documenti/conta.xlsx"})]
TUTTE = [("pc_foglio", {"file": "Documenti/conta.xlsx", "che": "compila", "righe": [{"Specie": s, **dict(zip(GIORNI, v))} for s, v in CONTA.items()]})]
pulita()
modulo()
r, _ = jack(CHIEDE, LETTO, una("Merlo", 0), una("Merlo", 1), una("Merlo", 2), una("Merlo", 3), TUTTE, "Fatto: il modulo è pieno. Il numero più alto è quello del passero, 12.")
ver(com_e() == CONTA, "tutte insieme, e nessuna manca", com_e())
ver("vuot" not in r["reply"], "la risposta giusta resta com'e'", r["reply"])
pulita()
modulo()
FALSA = "Ecco il modulo già salvato:\n\n| Specie | 26 | 28 | 30 | Da mandare |\n|---|---|---|---|---|\n| Merlo | 2 | 3 | 0 | 3 |\n| Tortora | 0 | 2 | 3 | 3 |\n\nÈ tutto inserito."
r, _ = jack(CHIEDE, LETTO, una("Merlo", 0), una("Pettirosso", 0), una("Passero", 0), FALSA, TUTTE, "Adesso è pieno: il più alto è il passero, 12.")
ver(com_e() == CONTA, "diceva «tutto inserito»: il controllo glielo fa finire", (com_e(), r["reply"]))
pulita()
modulo()
r, _ = jack(CHIEDE, LETTO, una("Merlo", 0), una("Pettirosso", 0), una("Passero", 0), FALSA)
ver("queste caselle sono ancora vuote: 26 dicembre (Tortora, Gazza)" in r["reply"], "e se insiste, si dice quali", r["reply"])
# ---- quando non c'entra
pulita()
modulo()
r, _ = jack("In conta.xlsx, nei Documenti, segna che il merlo il 26 dicembre erano 2, il pettirosso 1 e il passero 7.", LETTO, una("Merlo", 0), una("Pettirosso", 0), una("Passero", 0), "Fatto: merlo 2, pettirosso 1 e passero 7.")
ver("ancora vuote" not in r["reply"], "ne aveva dette tre", r["reply"])
pulita()
modulo()
r, _ = jack("Riempi conta.xlsx, nei Documenti: il 26 dicembre il merlo 2, il pettirosso 1, il passero 7. Dove non te l'ho detto lascia vuoto.", LETTO, una("Merlo", 0), una("Pettirosso", 0), una("Passero", 0), "Fatto: merlo 2, pettirosso 1, passero 7.")
ver("ancora vuote" not in r["reply"], "vuote apposta", r["reply"])
T = "[Foglio: A]\nSpecie | Uno | Due\n" + "\n".join(f"Cosa{i} | (vuota) | (vuota)" for i in range(6)) + "\nTotale | (vuota) | (vuota)"
st = {"documenti_letti": {"Documenti/a.xlsx": T}}
for i in range(3):
    U.segna(st, {"che": "scrivi", "file": "Documenti/a.xlsx"}, {"ok": True, "quanti": 1, "testo": f"Cambiata 1 riga in Documenti/a.xlsx, foglio «A» (riga {i + 2}), riletta:\n- riga {i + 2}, com'era: Specie: Cosa{i}\n  adesso: Specie: Cosa{i} | Uno: {i}"})
n = U.fermo(st, {"che": "scrivi", "file": "Documenti/a.xlsx", "quale": "Cosa3", "colonna": "Uno", "valore": "3"}, "Riempi il modulo")
ver(n.startswith("NON SCRITTO ANCORA") and "Cosa3: Uno" in n and "Cosa0:" in n and "Totale" not in n, "che cosa resta", n)
ver(not U.fermo(st, {"che": "scrivi", "file": "Documenti/a.xlsx", "quale": "Cosa3", "colonna": "Uno", "valore": "3"}, "Riempi il modulo"), "una volta sola")
for brutto in ("- riga 3: " * 6000, "adesso: " * 8000, "foglio «" * 7000, "| " * 30_000, "a: b | " * 9000, "vuoto " * 9000):
    da = time.thread_time()
    U.segna({}, {"che": "scrivi", "file": "x.xlsx"}, {"quanti": 1, "testo": brutto}), U.manca(st, brutto, brutto), U.verita({**st, "caselle_rimaste": True}, brutto, "riempi")
    ver(time.thread_time() - da < 1, "testi enormi", (brutto[:12], round(time.thread_time() - da, 2)))
fine()
