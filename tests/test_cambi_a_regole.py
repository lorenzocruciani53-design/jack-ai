"""«La zumba la prende Milena, gli altri suoi corsi Dario»: una regola, tante caselle, in piu' pagine (1/1/2027)."""
import io

import casa_finta
import openpyxl
from casa_finta import DOC, fine, jack, pulita, ver

from app import cambi_a_regole as K
from app import programmino

PAGINE = {"Settimana": [["Scuola di musica"], [], ["Ora", "Lunedì", "Martedì"], ["15:00", "Flauto - Ada", "Piano - Ada"], ["16:00", "Tromba - Ugo", "Flauto - Ada"], ["17:00", "Piano - Ada", "Tromba - Ugo"]],
          "Corsi": [["Corso", "Con chi", "Euro"], ["Flauto", "Ada", 30], ["Piano", "Ada", 40], ["Tromba", "Ugo", 35], ["Totale", None, "=SUM(C2:C4)"]], "Telefoni": [["Nome", "Telefono"], ["Ada", "333 5550101"], ["Ugo", "333 5550102"]]}
CHIEDE = "Ada va in pensione: il flauto lo prende Lea, tutti gli altri corsi di Ada li fa Ivo. Sistemalo in tutte le pagine di orario musica, un Excel nei Documenti. Il resto non si muove."


def libro():
    w = openpyxl.Workbook()
    w.remove(w.active)
    for n, rr in PAGINE.items():
        f = w.create_sheet(n)
        for r in rr:
            f.append(r)
    b = io.BytesIO()
    w.save(b)
    return b.getvalue()


PROG = '''# il flauto a Lea, gli altri di Ada a Ivo; in Settimana e in Corsi
nuovi = {}
for c in caselle:
    if c["foglio"] == "Settimana" and c["testo"].endswith("- Ada"):
        corso = c["testo"].split(" - ")[0]
        nuovi[c["foglio"], c["casella"]] = f"{corso} - " + ("Lea" if corso == "Flauto" else "Ivo")
    if c["foglio"] == "Corsi" and c["colonna"] == "Con chi" and c["testo"] == "Ada":
        nuovi[c["foglio"], c["casella"]] = "Lea" if c["accanto"]["Corso"] == "Flauto" else "Ivo"
note = ["i telefoni restano com'erano"]'''
cc = K.celle(libro())
ver(cc["Settimana"]["titoli"] == {"A": "Ora", "B": "Lunedì", "C": "Martedì"} and cc["Settimana"]["testa"] == 3 and cc["Settimana"]["righe"][4]["B"] == "Flauto - Ada", "il foglio, casella per casella", cc["Settimana"])
f = K.fai(PROG, cc)
ver(f["nuovi"] == {("Settimana", "B4"): "Flauto - Lea", ("Settimana", "C4"): "Piano - Ivo", ("Settimana", "C5"): "Flauto - Lea", ("Settimana", "B6"): "Piano - Ivo", ("Corsi", "B2"): "Lea", ("Corsi", "B3"): "Ivo"}, "tutte e solo quelle", f["nuovi"])
for male, perche in (("nuovi = {}", "nessun cambio"), ("nuovi = {('Settimana', 'B3'): 'x'}", "un titolo"), ("nuovi = {('Corsi', 'C5'): 90}", "una formula"), ("nuovi = {('Boh', 'B4'): 'x'}", "un foglio che non c'e'"), ("nuovi = {'B4': 'x'}", "senza il foglio"), ("nuovi = {('Corsi', f'B{n}'): str(n) for n in range(2, 200)}", "troppe"), ("nuovi = 3", "non e' un dizionario")):
    try:
        K.fai(male, cc)
        ver(False, f"si ferma: {perche}")
    except programmino.Fermo as exc:
        ver(True, f"si ferma: {perche}", str(exc))
STORTO = PROG.replace('"Lea" if corso == "Flauto" else "Ivo"', '"Ivo"')
g = K.fai(STORTO, cc)
ver(not K.uguali(f, g) and "«Flauto - Lea»" in K.diversi(f, g, cc) and K.decisi([g, f, f])[0]["nuovi"] == f["nuovi"] and not K.decisi([g, f, f])[1], "due su tre hanno ragione", K.diversi(f, g, cc))
h = {**f, "nuovi": {**f["nuovi"], ("Settimana", "B4"): "Flauto - Ugo"}}
ver(("Settimana", "B4") not in K.decisi([f, g, h])[0]["nuovi"] and len(K.decisi([f, g, h])[1]) == 1 and "B4" in K.nota(K.decisi([f, g, h])[0], cc, "x.xlsx").split("SU QUESTE NON E' SICURO")[1], "ognuno dice la sua: resta com'era, e si chiede")

# ---- dall'inizio alla fine: l'AI ci prova a modo suo, e i cambi li scrive l'app
domande, storto = [], False


def risponde(messaggi, *_a, **_k):
    t = str(messaggi[1].get("content")) if len(messaggi) > 1 else ""
    if "nuovi = {}" in t:
        domande.append("terzo" if "Due programmi, scritti prima" in t else "programma")
        return f"```python\n{STORTO if storto and domande == ['programma'] else PROG}\n```"
    return None


def prova(*mosse):
    pulita()
    (DOC / "orario musica.xlsx").write_bytes(libro())
    domande.clear()
    casa_finta.RIGA[0] = risponde
    r, volte = jack(CHIEDE, *mosse, *["Ho sistemato l'orario: il flauto lo fa Lea, il piano Ivo."] * 3)
    casa_finta.RIGA[0] = None
    w = openpyxl.load_workbook(DOC / "orario musica.xlsx")
    return r, volte, {(n, c.coordinate): c.value for n in w.sheetnames for riga in w[n] for c in riga if c.value is not None}


PRIMA = {(n, f"{'ABC'[j]}{i}"): v for n, rr in PAGINE.items() for i, r in enumerate(rr, 1) for j, v in enumerate(r) if v is not None}
DOPO = {**PRIMA, **f["nuovi"]}
GUARDA = [("pc_foglio", {"file": "Documenti/orario musica.xlsx", "che": "guarda"})]
r, volte, com_e = prova(GUARDA, [("pc_foglio", {"file": "Documenti/orario musica.xlsx", "che": "scrivi", "valore": "CAMBI PRONTI"})])
strumenti = [str(m["content"]) for m in volte[-1] if m.get("role") == "tool"]
ver(com_e == DOPO, "guarda il foglio, e poi la chiamata pronta", {k: (DOPO.get(k), com_e.get(k)) for k in DOPO | com_e if DOPO.get(k) != com_e.get(k)})
ver(domande == ["programma", "programma"] and "Flauto - Ada" in strumenti[0] and "CAMBI PRONTI" in strumenti[0] and "cambiate 6 caselle su 6" in strumenti[1], "le righe davanti anche guardando, e una scrittura sola", (domande, [x[:300] for x in strumenti]))
r, volte, com_e = prova([("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/orario musica.xlsx"]})])
ver(com_e == DOPO, "letto, e poi risponde senza scrivere: li scrive l'app", {k: (DOPO.get(k), com_e.get(k)) for k in DOPO | com_e if DOPO.get(k) != com_e.get(k)})

storto = True
r, volte, com_e = prova(GUARDA, [("pc_foglio", {"file": "Documenti/orario musica.xlsx", "che": "scrivi", "valore": "CAMBI PRONTI"})])
ver(com_e == DOPO and domande == ["programma", "programma", "terzo"], "uno dei due ha sbagliato: decide il terzo", (domande, {k: (DOPO.get(k), com_e.get(k)) for k in DOPO | com_e if DOPO.get(k) != com_e.get(k)}))

# ---- quando serve
for chiede in (CHIEDE, "Il furgone B2 è dal meccanico: in tutte le pagine del foglio Lea usa il D4, e i giri di Ugo al mare li fa Ivo", "Scambiami i turni di Ada e Ugo in tutte le settimane, e dove c'è scritto sala A metti sala B",
               "Change every shift: wherever it says Ada put Lea instead of her, and swap Monday with Tuesday in the schedule"):
    ver(K.serve({}, chiede, "x.xlsx"), "serve", chiede)
for chiede in ("Segna che Conti ha pagato", "Aggiungi una colonna con il totale e mettici la somma di tutte le righe", "Quanti corsi fa Ada in tutto? Gli altri li fa Ugo?", "Mettimi in ordine di data tutte le righe del foglio, al posto di come sono adesso", "Dimmi dove c'è scritto Ada in tutte le pagine, non cambiare niente", "Cambia il telefono di Ugo nel foglio: adesso è 333 5550109"):
    ver(not K.serve({}, chiede, "x.xlsx"), "non serve", chiede)
ver(not K.serve({}, CHIEDE, "x.docx") and not K.serve({"cambi_a_regole": {}}, CHIEDE, "x.xlsx"), "solo i fogli, e una volta sola")
# ---- la riga e' quella, la casella no
CHIEDE_UNO = "In orario musica, un Excel nei Documenti, metti Ivo al posto di Ada il martedì alle 15."
ORA = {"file": "Documenti/orario musica.xlsx", "che": "scrivi", "foglio": "Settimana", "quale": "Ugo", "colonna": "Lunedì", "valore": "Lea", "tutte": True}
pulita()
(DOC / "orario musica.xlsx").write_bytes(libro())
r, volte = jack("Nell'orario, è orario musica, un Excel nei Documenti, Ugo è malato: il martedì la tromba la fa Lea.", GUARDA, [("pc_foglio", ORA)], [("pc_foglio", {"file": "Documenti/orario musica.xlsx", "che": "scrivi", "foglio": "Settimana", "casella": "C6", "valore": "Tromba - Lea"})], *["Il martedì la tromba la fa Lea."] * 3)
strumenti = [str(m["content"]) for m in volte[-1] if m.get("role") == "tool"]
w = openpyxl.load_workbook(DOC / "orario musica.xlsx")
ver(any(x.startswith("NON CAMBIATO ANCORA") and "Piano - Ada" in x for x in strumenti) and w["Settimana"]["B6"].value == "Piano - Ada" and w["Settimana"]["C6"].value == "Tromba - Lea", "«Piano - Ada» non diventa «Lea»", [x[:260] for x in strumenti])
from app import casella_di_altri as D  # noqa: E402

TESTO = "[Foglio: Settimana]\nOra | Lunedì | Martedì\n15:00 | Flauto - Ada | Piano - Ada\n16:00 | Tromba - Ugo | Flauto - Ada\n17:00 | Piano - Ada | Tromba - Ugo"
st = lambda t=TESTO: {"documenti_letti": {"Documenti/x.xlsx": t}}  # noqa: E731
a = {**ORA, "file": ["Documenti/x.xlsx"]}
s = st()
ver(D.fermo(s, a) and not D.fermo(s, a), "una volta sola: se insiste si fa", D.fermo(st(), a))
ver(not D.fermo(st(), {**a, "casella": "B4"}) and not D.fermo(st(), {**a, "quale": "16:00"}) and not D.fermo(st(), {**a, "foglio": "Boh"}) and not D.fermo({}, a), "la riga per ora, la casella detta, un foglio mai letto: niente")
ver(not D.fermo(st("Nome | Paga | Note\nAda Bini | no | \nUgo Neri | sì | ok\nLea Sala | no | amica di Ada"), {**a, "foglio": "", "quale": "Ugo", "colonna": "Paga", "valore": "no"}), "il nome di chi paga sta in una colonna sola")
fine()
