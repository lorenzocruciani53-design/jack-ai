"""«Alza i prezzi del 10% e scrivi in alto che valgono dal primo febbraio» (app/scritta_nel_foglio.py e app/scritta_chiesta.py): una riga in cima o in fondo, e la tabella resta intera. Senza rete e senza Excel."""
import io
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from casa_finta import DOC, DOMANDE, F, R, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import openpyxl
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Font, PatternFill

from app import foglio, nel_foglio, pronti_fogli, scritta_chiesta as C, scritta_nel_foglio as S

T = "I prezzi valgono dal 1 febbraio 2027"
BASE = [["Voce", "Prezzo"], ["Tenda", 30], ["Sedia", 12], ["Tavolo", 50]]


def libro(righe, dopo=None) -> bytes:
    w = openpyxl.Workbook()
    for x in righe:
        w.active.append(x)
    if dopo:
        dopo(w, w.active)
    b = io.BytesIO()
    w.save(b)
    return b.getvalue()


def righe_di(b: bytes, quale=None):
    w = openpyxl.load_workbook(io.BytesIO(b))
    return [[c.value for c in r] for r in (w[quale] if quale else w.active).iter_rows()]


def con_tutto(w, f):
    f["A1"].font, f["A1"].fill, f.freeze_panes, f.auto_filter.ref = Font(bold=True), PatternFill("solid", fgColor="FFCFE2F3"), "A2", "A1:B4"
    f["A5"], f["B5"] = "Totale", "=SUM(B2:B4)"
    w.create_sheet("Conti")["A1"] = "=Sheet!B5*2"
    g = BarChart()
    g.add_data(Reference(f, min_col=2, min_row=1, max_row=4), titles_from_data=True)
    f.add_chart(g, "D2")


# ---- il foglio, riletto con openpyxl
for nome, b, dove, attese in (
        ("in cima", libro(BASE), "in cima", [[T, None], [None, None], *BASE]),
        ("in fondo", libro(BASE), "in fondo", [*BASE, [None, None], [T, None]]),
        ("sotto al titolo che c'è già", libro([["Listino"], [], *BASE]), "in cima", [["Listino", None], [T, None], [None, None], *BASE]),
        ("il titolo attaccato alla tabella", libro([["Listino"], *BASE]), "in cima", [["Listino", None], [T, None], *BASE]),
        ("due righe già vuote: non si sposta niente", libro([[None], [None], *BASE]), "in cima", [[T, None], [None, None], *BASE]),
        ("un foglio vuoto", libro([]), "in cima", [[T]]),
        ("senza dire dove: in cima", libro(BASE), None, [[T, None], [None, None], *BASE])):
    n, r = S.fai(b, "x.xlsx", {"che": "scritta", "valore": T, **({"dove": dove} if dove else {})})
    ver(righe_di(n) == attese, nome, righe_di(n))
    detto = S.racconto(r, "listino.xlsx")
    ver("riletto" in detto and T in detto, f"{nome}: dice dove l'ha messa", detto)

n, r = S.fai(libro(BASE, con_tutto), "x.xlsx", {"valore": T, "dove": "in cima"})
f = openpyxl.load_workbook(io.BytesIO(n))["Sheet"]
ver(f["B7"].value == "=SUM(B4:B6)" and righe_di(n, "Conti") == [["=Sheet!B7*2"]], "le formule seguono, anche quelle dell'altro foglio", (f["B7"].value, righe_di(n, "Conti")))
ver(f.freeze_panes == "A4" and f.auto_filter.ref == "A3:B6" and f["A3"].font.b and not f["A1"].font.b, "nomi fermi, filtro e grassetto restano delle colonne", (f.freeze_panes, f.auto_filter.ref))
ver(len(f._charts) == 1 and f._charts[0].series[0].val.numRef.f.replace("'", "").replace("$", "") == "Sheet!B4:B6", "il grafico guarda ancora gli stessi numeri", f._charts and f._charts[0].series[0].val.numRef.f)
n, _ = S.fai(libro([["Listino"], *BASE], lambda w, f: f.merge_cells("A1:B1")), "x.xlsx", {"valore": T, "dove": "in cima"})
ver(righe_di(n)[1][0] == T and righe_di(n)[2] == BASE[0], "un titolo in caselle unite", righe_di(n))
for valore, a in ((T, {"valore": T.upper()}), ("", {"valore": " "}), ("x" * 900, {"valore": "x" * 900})):
    try:
        S.fai(libro([[T], [], *BASE]), "x.xlsx", a)
        ver(False, f"non doveva scrivere «{valore[:20]}»")
    except foglio.Errore as e:
        ver(True, f"non la scrive: {str(e)[:60]}")
ver(S.fai(libro([["Nota: =SUM(A1)"]]), "x.xlsx", {"valore": "=SUM(A1:A9)", "dove": "in fondo"})[0] is not None and not str(openpyxl.load_workbook(io.BytesIO(
    S.fai(libro(BASE), "x.xlsx", {"valore": "=1+1", "dove": "in fondo"})[0])).active["A6"].data_type) == "f", "una frase che comincia con «=» resta una frase")

# ---- che cosa chiede
for t, attesa in (
        ("Nel listino alza tutti i prezzi del 10% e scrivi in alto che i prezzi valgono dal 1 febbraio 2027.", (T, "in cima", "Nel listino alza tutti i prezzi del 10%.")),
        ("Alza i prezzi del 10% e scrivi in alto che valgono dal primo febbraio", ("I prezzi valgono dal primo febbraio", "in cima", "Alza i prezzi del 10%")),
        ("Scrivi in cima al foglio la scritta «Listino 2027», poi ordina per prezzo", ("Listino 2027", "in cima", "poi ordina per prezzo")),
        ('metti in fondo la nota "Prezzi IVA esclusa" e salvalo', ("Prezzi IVA esclusa", "in fondo", "e salvalo")),
        ("In alto scrivi che siamo chiusi ad agosto, e poi togli la riga delle sedie", ("Siamo chiusi ad agosto", "in cima", "e poi togli la riga delle sedie")),
        ("aggiungi «Torneo di Natale» in cima", ("Torneo di Natale", "in cima", "")),
        ("aggiungi una riga in cima con scritto Turni di febbraio", ("Turni di febbraio", "in cima", "")),   # dettate a voce, senza virgolette
        ("Apri i turni, e vorrei che in alto ci fosse scritto Turni di febbraio", ("Turni di febbraio", "in cima", "Apri i turni")),
        ("in testa al foglio scrivi TURNI FEBBRAIO 2027", ("TURNI FEBBRAIO 2027", "in cima", "")),
        ("scrivi in alto Turni di Febbraio e poi ordina per nome", ("Turni di Febbraio", "in cima", "e poi ordina per nome")),
        ("in basso aggiungi la scritta Grazie!", ("Grazie!", "in fondo", "")),
        ('Raise the prices by 10% and write at the top "Prices valid from 1 February"', ("Prices valid from 1 February", "in cima", "Raise the prices by 10% and")),
        *((t, None) for t in ("nel listino ci metti in alto la data di oggi", "in cima metti il nome del bar, Bar Centrale", "metti in alto i clienti nuovi", "Aggiungi in fondo: Ines Verdolini 30 euro", "scrivi in alto quanto fa il totale", "scrivi in fondo il totale", "Per primo metti quello che costa meno", "In cima, al posto di Caro Pietro, mettici Gentile dottor Salani", "aggiungi in fondo la riga Verdolini 30 euro",
                              "non scrivere in alto che i prezzi sono cambiati", "Nella lettera scrivi in alto che sono in ferie", "scrivi in alto che apriamo alle 9 e scrivi in fondo che chiudiamo alle 18", "", None))):
    c = C.chiesta(t)
    ver((c and (c["frase"], c["dove"], c["resto"])) == attesa, f"capita: {str(t)[:60]}", c)
for storto in ("scrivi in alto " * 6000, "scrivi in alto che il " + "e poi " * 9000, "«" * 20_000, "metti " + "in cima " * 9000):
    t0 = time.thread_time()
    C.chiesta(storto)
    ver(time.thread_time() - t0 < 1, "un testo storto non lo rallenta", round(time.thread_time() - t0, 2))

# ---- la chiamata
Q = "Alza i prezzi e scrivi in alto che i prezzi valgono dal 1 febbraio 2027"
for a, che in (({"che": "scrivi", "casella": "A1", "valore": "Prezzi validi dal 1 febbraio 2027"}, "scritta"), ({"che": "aggiungi", "righe": [{"Voce": T, "Prezzo": ""}]}, "scritta"), ({"che": "titolo", "titolo": T}, "scritta"),
               ({"che": "scritta"}, "scritta"), ({"che": "scrivi", "quale": "Tenda", "colonna": "Prezzo", "valore": "33"}, "scrivi"), ({"che": "aggiungi", "righe": [{"Voce": "Tenda", "Prezzo": "30"}]}, "aggiungi")):
    p = pronti_fogli.per_il_pc({"file": "listino.xlsx", **a}, chiesto=Q)
    ver(p["che"] == che and (che != "scritta" or p["dove"] == "in cima" and "febbraio" in p["valore"]), f"{a} → {che}", p)
pronte = pronti_fogli.chiamate("In listino.xlsx aumenta tutti i prezzi del 10% e scrivi in alto che valgono dal primo febbraio", "Documenti/listino.xlsx", foglio.racconta(libro(BASE), "listino.xlsx", ""))
ver(len(pronte) == 2 and "+10%" in pronte[0] and '"scritta"' in pronte[1] and "I prezzi valgono dal primo febbraio" in pronte[1], "due chiamate pronte: l'aumento e la scritta", pronte)
ver(T in nel_foglio.racconto("scritta", {"foglio": "Sheet", "righe": [1], "scritta": T, "dopo": []}, "listino.xlsx", True), "la domanda prima di farlo dice la frase")

# ---- tutto il giro, con l'AI che la mette in A1
CHIESTO = "In listino.xlsx, nei Documenti, scrivi in alto che i prezzi valgono dal 1 febbraio 2027."
pulita()
DOC.mkdir(parents=True, exist_ok=True)
(DOC / "listino.xlsx").write_bytes(libro(BASE, con_tutto))
r, v = jack(CHIESTO, [("pc_foglio", {"file": ["Documenti/listino.xlsx"], "che": "scrivi", "casella": "A1", "valore": T})], "Ho scritto in alto che i prezzi valgono dal 1 febbraio 2027.")
righe = righe_di((DOC / "listino.xlsx").read_bytes())
ver(righe[0][0] == T and righe[2][:2] == BASE[0] and not DOMANDE, "voleva scriverla in A1, sopra a «Voce»: la tabella resta intera", (righe[:4], DOMANDE))
pulita()
(DOC / "listino.xlsx").write_bytes(libro(BASE))
GUARDA = [("pc_foglio", {"file": ["Documenti/listino.xlsx"], "che": "guarda"})]
r, v = jack(CHIESTO, GUARDA, *["Fatto, l'ho scritto in alto."] * 3)
ver(righe_di((DOC / "listino.xlsx").read_bytes()) == [[T, None], [None, None], *BASE], "l'ha solo guardato e dice fatto: lo fa l'app", (r["reply"], righe_di((DOC / "listino.xlsx").read_bytes())))
pulita()
(DOC / "listino.xlsx").write_bytes(libro(BASE))
AUMENTO = "In listino.xlsx, nei Documenti, alza tutti i prezzi del 10% e scrivi in alto che valgono dal 1 febbraio 2027."
r, v = jack(AUMENTO, GUARDA, [("pc_foglio", {"file": ["Documenti/listino.xlsx"], "che": "scrivi", "colonna": "Prezzo", "valore": "+10%", "tutte": True})], *["Ho alzato i prezzi e scritto la data in alto."] * 3)
ver(righe_di((DOC / "listino.xlsx").read_bytes()) == [[T, None], [None, None], ["Voce", "Prezzo"], ["Tenda", 33], ["Sedia", 13.2], ["Tavolo", 55]], "alza i prezzi e dimentica la scritta: la mette l'app, una volta", (r["reply"], righe_di((DOC / "listino.xlsx").read_bytes())))
pulita()
(DOC / "listino.xlsx").write_bytes(libro(BASE))
r, v = jack(AUMENTO, GUARDA, [("pc_foglio", {"file": ["Documenti/listino.xlsx"], "che": "scrivi", "colonna": "Prezzo", "valore": "+10%", "tutte": True}), ("pc_foglio", {"file": ["Documenti/listino.xlsx"], "che": "scritta", "valore": "Prezzi in vigore dal 1/2/2027", "dove": "in cima"})],
            *["Ho alzato i prezzi e scritto la data in alto."] * 3)
righe = righe_di((DOC / "listino.xlsx").read_bytes())
ver(righe[0][0] == "Prezzi in vigore dal 1/2/2027" and len(righe) == 6 and righe[3][1] == 33, "l'ha scritta lei con altre parole: non ce ne sono due", righe)
fine()
