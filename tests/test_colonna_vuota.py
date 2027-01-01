"""«Una colonna con entro quando va fatta la prossima revisione»: due colonne aggiunte vuote, e «fatto» (1/1/2027)."""
import datetime

import openpyxl
import casa_finta
from casa_finta import DOC, fine, jack, pulita, ver

from app import colonna_vuota as V, conti_a_programma, conti_a_programma as C

D = datetime.date
CHIEDE = ("Ho una ditta di traslochi. Nel foglio mezzi.xlsx, nei Documenti, c'è scritto quando li ho immatricolati e quando hanno fatto l'ultima revisione. Mi aggiungi una colonna con entro quando va fatta la prossima? La prima si fa dopo quattro anni, poi ogni due anni, "
          "sempre entro la fine del mese. E in un'altra colonna accanto scrivici URGENTE a quelli che scadono da gennaio a fine marzo 2027, e SCADUTA se ce n'è qualcuno già passato. Gli altri lasciali in bianco. Il resto del foglio non toccarlo.")
RIGHE = [("XX 1", D(2015, 5, 14), D(2025, 5, 20)), ("XX 2", D(2021, 3, 9), D(2025, 3, 11)), ("XX 3", D(2023, 2, 22), None), ("XX 4", D(2018, 10, 30), D(2024, 10, 18))]
GIUSTE, STATI = [D(2027, 5, 31), D(2027, 3, 31), D(2027, 2, 28), D(2026, 10, 31)], [None, "URGENTE", "URGENTE", "SCADUTA"]
PROG = '''```python
righe = []
for r in fogli["Mezzi"]:
    if r["Ultima revisione"] is not None:
        b = data(r["Ultima revisione"]); anno = b.year + 2
    else:
        b = data(r["Immatricolato il"]); anno = b.year + 4
    mese = b.month
    fine = data(anno + (mese == 12), mese % 12 + 1, 1) - timedelta(days=1)
    stato = "SCADUTA" if fine < data(2027, 1, 1) else "URGENTE" if fine <= data(2027, 3, 31) else None
    righe.append({"chi": r["Targa"], "Prossima revisione entro": fine, "Stato": stato})
totali = {}
note = ["la prima dopo quattro anni, poi ogni due, a fine mese"]
```'''
domande = []


def prepara():
    pulita()
    wb = openpyxl.Workbook()
    f = wb.active
    f.title = "Mezzi"
    f.append(["Traslochi Poli - i mezzi"])
    f.append(["Targa", "Immatricolato il", "Ultima revisione"])
    for r in RIGHE:
        f.append(r)
        for c in (2, 3):
            f.cell(f.max_row, c).number_format = "dd/mm/yyyy"
    wb.save(DOC / "mezzi.xlsx")


def riga(messaggi, *a, **k):
    if "Scrivi programmini Python" in str(messaggi[0]["content"]):
        domande.append(str(messaggi[-1]["content"]))
        return PROG
    return None


def foglio():
    return [[v.date() if isinstance(v, datetime.datetime) else v for v in r] for r in openpyxl.load_workbook(DOC / "mezzi.xlsx").active.iter_rows(min_row=2, values_only=True)]


LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/mezzi.xlsx"]})]
vuota = lambda nome: [("pc_foglio", {"file": "Documenti/mezzi.xlsx", "che": "colonna", "nome_colonna": nome, "valori": ""})]  # noqa: E731
casa_finta.RIGA[0] = riga
for nome, mosse in (("tutte e due vuote", [vuota("Prossima revisione entro"), vuota("Stato")]), ("con un altro nome", [vuota("Prossima revisione"), vuota("Urgenza")]), ("non le scrive proprio", [])):
    prepara()
    r, volte = jack(CHIEDE, LEGGI, *mosse, *["Ho aggiunto le due colonne."] * 4)
    t = foglio()
    ver([x[3] for x in t[1:]] == GIUSTE and [x[4] for x in t[1:]] == STATI and len(t[0]) == 5 and t[0][:3] == ["Targa", "Immatricolato il", "Ultima revisione"], f"le date e le parole giuste ({nome})", t)
    ver([tuple(x[:3]) for x in t[1:]] == RIGHE and "non l'ho" not in r["reply"], f"il resto com'era ({nome})", r["reply"][-300:])
ver("le date" in domande[0] and "«fogli»" in domande[0], "gli si chiedono anche le date e le parole")
casa_finta.RIGA[0] = None

# ---- senza il programma: la colonna vuota si ferma una volta
ALTRA = "Nel foglio mezzi.xlsx, nei Documenti, aggiungi una colonna con chi guida ogni mezzo: XX 1 Sandro, XX 2 Mirco, XX 3 Ennio, XX 4 Duilio"
prepara()
r, volte = jack(ALTRA, LEGGI, vuota("Chi lo guida"), [("pc_foglio", {"file": "Documenti/mezzi.xlsx", "che": "colonna", "nome_colonna": "Chi lo guida", "valori": ["Sandro", "Mirco", "Ennio", "Duilio"]})], *["Fatto."] * 3)
ver([x[3] for x in foglio()] == ["Chi lo guida", "Sandro", "Mirco", "Ennio", "Duilio"] and any("NON AGGIUNTO" in str(m["content"]) for m in volte[-1] if m.get("role") == "tool"), "si ferma, e poi la riempie", foglio())
for chiede in ("aggiungi una colonna Note in mezzi.xlsx nei Documenti", "In mezzi.xlsx nei Documenti aggiungi una colonna vuota con scritto Firma", "aggiungi in mezzi.xlsx nei Documenti una colonna per le firme"):
    prepara()
    r, volte = jack(chiede, LEGGI, vuota("Note"), *["Fatto."] * 3)
    ver(foglio()[0][3:] == ["Note"] and not any("NON AGGIUNTO" in str(m["content"]) for m in volte[-1] if m.get("role") == "tool"), f"vuota perche' la vuole vuota: {chiede[:45]}", foglio()[0])
s = {}
ver(V.guarda(s, {"che": "colonna", "nome_colonna": "X", "file": "a.xlsx"}, CHIEDE)[2] and not V.guarda(s, {"che": "colonna", "nome_colonna": "X", "file": "a.xlsx"}, CHIEDE)[2], "la stessa chiamata, la seconda volta passa")
ver(V.guarda({}, {"che": "compila"}, CHIEDE)[1:] == ("", "") and V.guarda({}, None, None) == (None, "", "") and V.guarda({}, {"che": "colonna", "valori": "=A*B"}, CHIEDE)[1:] == ("", ""), "le altre chiamate non si toccano")

# ---- quando parte
for si in (CHIEDE, "aggiungi una colonna con la scadenza: l'abbonamento dura dodici mesi dal pagamento", "metti in una colonna SI a chi ha pagato e NO agli altri", "In palestra.xlsx mettimi una colonna col prossimo rinnovo, ogni 3 mesi dall'iscrizione", "aggiungi la colonna Esito: promosso se ha almeno 18, se no bocciato",
           "scrivi in una colonna DA RICHIAMARE a quelli che non vengono da sei mesi"):
    ver(C.a_regola(si), f"si': {si[:60]}")
for no in ("colora di rosso la colonna Scadenza", "ordina per la colonna Scadenza", "togli la colonna Note", "aggiungi una colonna Telefono", "che cosa c'è nella colonna Prezzo?", "Scrivi una lettera a quelli che non hanno pagato", "", None):
    ver(not C.a_regola(no), f"no: {str(no)[:60]}")
# ---- una la riempie lui, e una domanda non cambia il foglio (ricontrollo dell'1/1/2027)
PROG_UNA = """```python
righe = []
for r in fogli["Mezzi"]:
    b = data(r["Immatricolato il"])
    righe.append({"chi": r["Targa"], "Scadenza": data(b.year + 30, 1, 1), "Stato": "ok"})
totali = {"ok": 4}
note = []
```"""
DUE = "In mezzi.xlsx, nei Documenti, aggiungimi una colonna con la scadenza della prossima revisione, ogni due anni dall'ultima, e un'altra colonna Meccanico dove ci scrivo io chi la fa."
coi_valori = [("pc_foglio", {"file": "Documenti/mezzi.xlsx", "che": "colonna", "nome_colonna": "Scadenza", "valori": ["20/05/2027", "11/03/2027", "18/10/2026", "01/07/2027"]})]
casa_finta.RIGA[0] = lambda m, *a, **k: PROG_UNA.replace(', "Stato": "ok"', "") if "Scrivi programmini Python" in str(m[0]["content"]) else None
for mosse in ([coi_valori, vuota("Meccanico")], [vuota("Meccanico"), coi_valori]):
    prepara()
    jack(DUE, LEGGI, *mosse, *["Ho aggiunto le due colonne."] * 3)
    t = foglio()
    ver(all(x[t[0].index("Meccanico")] is None for x in t[1:]) and all(x[t[0].index("Scadenza")] for x in t[1:]), "quella del meccanico resta vuota", t)
casa_finta.RIGA[0] = lambda m, *a, **k: PROG_UNA if "Scrivi programmini Python" in str(m[0]["content"]) else None
for chiede in ("In mezzi.xlsx, nei Documenti, nella colonna Ultima revisione ci sono le date: chi è scaduto, se la revisione si fa ogni due anni? Non cambiare niente nel file.", "Guarda in mezzi.xlsx, nei Documenti, la colonna Ultima revisione: la revisione scade ogni due anni. Quali sono già scaduti?"):
    prepara()
    jack(chiede, LEGGI, *["È scaduto solo il terzo."] * 4)
    ver(foglio()[0] == ["Targa", "Immatricolato il", "Ultima revisione"], "una domanda non aggiunge colonne", (chiede, foglio()[0]))
ver(conti_a_programma.a_regola(DUE) and conti_a_programma.da_scrivere(DUE) and not conti_a_programma.a_regola("Stanno tutti e due nei Documenti. Riempimi la colonna «Dovevano esserci» e dimmi quali non tornano."), "«tutti e due» non e' una scadenza")
fine()
