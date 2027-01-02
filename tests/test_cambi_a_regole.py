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
for male, perche in (("nuovi = {}", "nessun cambio"), ("nuovi = {('Corsi', 'C5'): 90}", "una formula"), ("nuovi = {('Boh', 'B4'): 'x'}", "un foglio che non c'e'"), ("nuovi = {'B4': 'x'}", "senza il foglio"), ("nuovi = {('Corsi', f'B{n}'): str(n) for n in range(2, 200)}", "troppe"), ("nuovi = 3", "non e' un dizionario")):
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
# l'AI non usa la chiamata pronta e fa a modo suo, una colonna alla volta: si scrivono quelli trovati, e basta
A_MODO_SUO = lambda colonna, chi, valore, **k: ("pc_foglio", {"file": "Documenti/orario musica.xlsx", "che": "scrivi", "quale": chi, "colonna": colonna, "valore": valore, "tutte": True, **k})   # noqa: E731
r, volte, com_e = prova(GUARDA, [A_MODO_SUO("B", "Ada", "Lea"), A_MODO_SUO("C", "Ada", "Ivo", foglio="Settimana")], [A_MODO_SUO("A", "Ada", "Lea")])
strumenti = [str(m["content"]) for m in volte[-1] if m.get("role") == "tool"]
ver(com_e == DOPO and "cambiate 6 caselle su 6" in strumenti[2] and len(strumenti) == 5 and all("GIA' FATTO" in x for x in strumenti[3:]), "a modo suo: si scrivono i cambi trovati, e non i suoi", ({k: (DOPO.get(k), com_e.get(k)) for k in DOPO | com_e if DOPO.get(k) != com_e.get(k)}, [x[:200] for x in strumenti]))
c_ = {"doc": "Documenti/orario musica.xlsx", "fatti": {"nuovi": {("S", "B2"): "Flauto - Lea"}}}
ver(K.di_quelli(c_, A_MODO_SUO("B", "Ada", "Lea")[1]) and not K.di_quelli(c_, A_MODO_SUO("B", "Ada", "Lea")[1]), "rifatta uguale: la vuole davvero")
RIGHE = {"file": "Documenti/orario musica.xlsx", "che": "scrivi", "foglio": "Settimana", "righe": [{"quale": "Lunedì", "Ora": "15:00", "C": "Flauto - Lea"}, {"quale": "Martedì", "D": "Piano - Ivo"}]}
r, volte, com_e = prova(GUARDA, [("pc_foglio", RIGHE)])
ver(com_e == DOPO, "a modo suo, tutti in una tabella con le colonne sbagliate", {k: (DOPO.get(k), com_e.get(k)) for k in DOPO | com_e if DOPO.get(k) != com_e.get(k)})
ver(K.di_quelli(dict(c_), {"file": "orario musica.xlsx", "che": "scrivi", "foglio": "S", "casella": "B2", "valore": "Flauto - Lea"}) and not K.di_quelli(dict(c_), {"file": "orario musica.xlsx", "che": "scrivi", "foglio": "S", "casella": "B2", "valore": "Flauto - Ivo"}), "una casella alla volta: gli stessi si', una correzione no")
for sua in ({"casella": "B9"}, {"valore": "333 5550101"}, {"file": "Documenti/altro.xlsx"}):
    ver(not K.di_quelli(dict(c_), {**A_MODO_SUO("B", "Ugo", "Lea")[1], **sua}), "una casella detta per nome, un valore che non c'entra, un altro foglio", sua)

storto = True
r, volte, com_e = prova(GUARDA, [("pc_foglio", {"file": "Documenti/orario musica.xlsx", "che": "scrivi", "valore": "CAMBI PRONTI"})])
ver(com_e == DOPO and domande == ["programma", "programma", "terzo"], "uno dei due ha sbagliato: decide il terzo", (domande, {k: (DOPO.get(k), com_e.get(k)) for k in DOPO | com_e if DOPO.get(k) != com_e.get(k)}))

# ---- quando serve
for chiede in (CHIEDE, "Il furgone B2 è dal meccanico: in tutte le pagine del foglio Lea usa il D4, e i giri di Ugo al mare li fa Ivo", "Scambiami i turni di Ada e Ugo in tutte le settimane, e dove c'è scritto sala A metti sala B",
               "Change every shift: wherever it says Ada put Lea instead of her, and swap Monday with Tuesday in the schedule"):
    ver(K.serve({}, chiede, "x.xlsx"), "serve", chiede)
for chiede in ("Segna che Conti ha pagato", "Aggiungi una colonna con il totale e mettici la somma di tutte le righe", "Quanti corsi fa Ada in tutto? Gli altri li fa Ugo?", "Mettimi in ordine di data tutte le righe del foglio, al posto di come sono adesso", "Dimmi dove c'è scritto Ada in tutte le pagine, non cambiare niente", "Cambia il telefono di Ugo nel foglio: adesso è 333 5550109"):
    ver(not K.serve({}, chiede, "x.xlsx"), "non serve", chiede)
ver(not K.serve({}, CHIEDE, "x.docx") and not K.serve({"cambi_a_regole_visti": {"x.xlsx"}}, CHIEDE, "x.xlsx") and K.serve({"cambi_a_regole_visti": {"y.xlsx"}, "cambi_a_regole": {}}, CHIEDE, "x.xlsx") and not K.serve({"cambi_a_regole": {"fatti": 1}}, CHIEDE, "x.xlsx"), "solo i fogli, e ognuno una volta sola")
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
# ---- il ricontrollo dell'1/1 sera
def giro(pagine, chiede, programmi, *mosse, fine="Ho sistemato l'orario.", altri=None):
    """(risposta, le caselle dopo, le domande fatte). «programmi»: cosa rispondono il primo, il secondo e il terzo."""
    def scrivi(nome, pp):
        w = openpyxl.Workbook()
        w.remove(w.active)
        for n, rr in pp.items():
            f = w.create_sheet(n)
            [f.append(r) for r in rr]
        w.save(DOC / nome)
    pulita()
    for nome, pp in {"orario musica.xlsx": pagine, **(altri or {})}.items():
        scrivi(nome, pp)
    fatte = []

    def risponde(messaggi, *_a, **_k):
        t = str(messaggi[1].get("content")) if len(messaggi) > 1 else ""
        if "nuovi = {}" not in t:
            return None
        fatte.append(t)
        x = programmi(t, len(fatte)) if callable(programmi) else programmi[min(len(fatte), len(programmi)) - 1]
        return x if x == "NIENTE" else f"```python\n{x}\n```"
    casa_finta.RIGA[0] = risponde
    r, volte = jack(chiede, *(mosse or [[("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/orario musica.xlsx"]})]]), *[fine] * 3)
    casa_finta.RIGA[0] = None
    w = openpyxl.load_workbook(DOC / "orario musica.xlsx")
    return r["reply"], {(n, k.coordinate): k.value for n in w.sheetnames for riga in w[n] for k in riga if k.value is not None}, fatte


SETT = {"Settimana": [["Ora", "Lunedì", "Giovedì"], ["15:00", "Flauto - Ada", None], ["16:00", "Piano - Ada", "Tromba - Ugo"]]}
r, w, _ = giro(SETT, "Il flauto di Ada del lunedì passa al giovedì alla stessa ora, e tutte le altre lezioni di Ada le fa Ivo. Sistema orario musica, un Excel nei Documenti.",
               ["nuovi = {('Settimana', 'B2'): '', ('Settimana', 'C2'): 'Flauto - Ada', ('Settimana', 'B3'): 'Piano - Ivo'}\nnote = []"])
ver(("Settimana", "B2") not in w and w["Settimana", "C2"] == "Flauto - Ada" and w["Settimana", "B3"] == "Piano - Ivo", "la lezione spostata non resta anche dov'era", w)
SOST = 'nuovi = {}\nfor c in caselle:\n    if "Ada" in c["testo"]:\n        nuovi[c["foglio"], c["casella"]] = c["testo"].replace("Ada", "Ivo")\nnote = []'
for chiede in ("Ada va in pensione: se il flauto lo prende Lea e tutti gli altri corsi li fa Ivo, come diventa l'orario? Dimmelo prima, poi decido io se cambiare orario musica, un Excel nei Documenti.",
               "Se Ada fa cambio con Ugo, e tutti gli altri restano come adesso, che cosa cambia in orario musica, un Excel nei Documenti? Dimmi solo chi si sposta.",
               "Quali lezioni cambierebbero se al posto di Ada mettessimo Ivo in tutte le pagine di orario musica, un Excel nei Documenti?"):
    r, w, fatte = giro(SETT, chiede, [SOST], fine="Cambierebbero il flauto e il piano del lunedì, da Ada a Ivo. Li scrivo?")
    ver(len(fatte) == 2 and w["Settimana", "B2"] == "Flauto - Ada" and w["Settimana", "B3"] == "Piano - Ada", "una domanda: i cambi si trovano e non si scrivono", (chiede, w, r))
ver(not any(K.solo_saperlo(x) for x in (CHIEDE, "Al posto di Ada metti Ivo in tutte le pagine", "Ada passa al giovedì e le sue le fa Ivo, sistemalo", "Mi cambi l'orario? Tutte le lezioni di Ada le fa Ivo", "ok, scrivili")), "chi vuole il cambio lo ottiene")
TUTTI_IVO = PROG.replace('"Lea" if corso == "Flauto" else "Ivo"', '"Ivo"')
r, w, fatte = giro(PAGINE, CHIEDE, lambda t, n: {1: TUTTI_IVO, 2: PROG}.get(n, "NIENTE"))
ver(len(fatte) == 3 and w["Settimana", "B4"] == "Flauto - Ada" and w["Settimana", "C4"] == "Piano - Ivo", "il terzo non risponde: dove i due non sono d'accordo resta com'era", w)
r, w, fatte = giro(PAGINE, CHIEDE, lambda t, n: PROG if n == 1 else "NIENTE")
ver(len(fatte) == 3 and w["Settimana", "B4"] == "Flauto - Ada" and w["Settimana", "C4"] == "Piano - Ada", "uno solo su tre vuole cambiare: non si cambia", w)
LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/orario musica.xlsx"]})]
r, w, fatte = giro(PAGINE, CHIEDE + " I cognomi di tutti sono in personale.xlsx, nei Documenti.", lambda t, n: "NIENTE" if "«personale.xlsx»" in t else PROG, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/personale.xlsx"]})], LEGGI,
                   altri={"personale.xlsx": {"Personale": [["Nome", "Ruolo"], ["Ada Bini", "maestra"], ["Ivo Serra", "maestro"], ["Lea Sala", "maestra"], ["Ugo Neri", "maestro"]]}})
ver(w["Settimana", "B4"] == "Flauto - Lea" and openpyxl.load_workbook(DOC / "personale.xlsx")["Personale"]["A2"].value == "Ada Bini", "con due Excel si prova su quello giusto", w)
TURNI = {"Turni": [["Giorno", "Ada", "Ugo"], ["lunedì", "mattina", "sera"], ["martedì", "sera", "mattina"]], "Riassunto": [["Chi fa il lunedì mattina"], ["=Turni!B1"]]}
r, w, _ = giro(TURNI, "Al posto di Ada da adesso c'è Ivo: cambialo in tutte le pagine di orario musica, un Excel nei Documenti.", [SOST])
ver(w["Turni", "B1"] == "Ivo" and w["Riassunto", "A2"] == "=Turni!B1", "il nome nel titolo di una colonna si cambia, la formula si aggiorna da sola", w)
RIGHE = {"Settimana": [["Ora", "Lunedì"], ["15:00", "Flauto\nAda"], ["16:00", "Coro\nUgo"]], "Misure": [["Pezzo", "Peso"], ["Uno", 7.125], ["Due", 6.333]]}
cc = K.celle((lambda b: (lambda w: ([setattr(w["Misure"][k], "number_format", "0.0") for k in ("B2", "B3")], w.save(b), b.getvalue())[-1])((lambda w: ([[w.create_sheet(n).append(x) if j == 0 else w[n].append(x) for j, x in enumerate(rr)] for n, rr in RIGHE.items()], w.remove(w["Sheet"]), w)[-1])(openpyxl.Workbook())))(io.BytesIO()))
f = K.fai("nuovi = {('Settimana', 'B2'): 'Flauto Lea', ('Misure', 'B2'): '6,3', ('Misure', 'B3'): '7,1'}\nnote = []", cc)
valori = {x["casella"] + x["foglio"][0]: x["valore"] for x in K.chiamate(f, "x.xlsx", cc)}
ver(valori["B2S"] == "Flauto\nLea" and {str(valori["B2M"]), str(valori["B3M"])} == {"6.333", "7.125"}, "gli a capo e i decimali restano", (valori, cc["Misure"]))
ver(K._a_capo("Yoga\nAda Bini\nsala 2", "Yoga Lea sala 2") == "Yoga\nLea\nsala 2" and K._a_capo("Uno due", "Uno tre") == "Uno tre", "anche se il nome e' piu' corto", K._a_capo("Yoga\nAda Bini\nsala 2", "Yoga Lea sala 2"))
for chiede in ("Ada passa al giovedì e le sue le fa Ivo. Sistemalo nel foglio turni.", "Al posto di Ada c'è Ivo, tutti i corsi suoi: sistemalo, ma non toccare il foglio Telefoni.", "Al posto di Ada metti Ivo, tutte le lezioni, e non cambiare niente altro.",
               "I turni da sommelier li prende Lea, tutti gli altri Ivo: aggiorna il foglio.", "Sostituisci Ada con Lea nei turni di mattina, e con Ivo in quelli di sera, nel file turni."):
    ver(K.serve({}, chiede, "x.xlsx"), "detto in un altro modo", chiede)
for chiede in ("Al posto di Ada c'è Ivo, tutti i corsi: ma non cambiare il foglio, dimmi solo se è possibile", "Al posto di tutte le altre righe aggiungi una colonna con la somma, per favore grazie"):
    ver(not K.serve({}, chiede, "x.xlsx"), "qui no", chiede)
ASSENZE = {"Settimana": [["Ora", "Lunedì", "Martedì"], ["15:00", "Flauto - Ada", "Piano - Ada"]], "Assenze": [["Chi", "Quando"], ["Ada", "lunedì 15:00"]], "Corsi": [["Corso", "Chi", "Quando"], ["Flauto", "Ada", "lunedì 15:00"]]}
cc = {n: {"titoli": dict(zip("ABC", rr[0])), "testa": 1, "formule": set(), "righe": {i + 1: {"ABC"[k]: x for k, x in enumerate(r)} for i, r in enumerate(rr)}} for n, rr in ASSENZE.items()}
male = K.incoerenti(K.fai("nuovi = {('Settimana', 'B2'): 'Tromba - Ivo'}\nnote = []", cc), cc)
ver("'Corsi', C2" in male and "Assenze" not in male, "la pagina dei corsi si', le assenze no", male)
st = lambda t: {"documenti_letti": {"Documenti/x.xlsx": "[Foglio: F]\n" + t}}  # noqa: E731
ver(not D.fermo(st("Nome | Pagato | Note\nAda Bini | no | \nUgo Neri | no | viene con Ada Bini"), {"che": "scrivi", "file": "Documenti/x.xlsx", "quale": "Ada Bini", "colonna": "Pagato", "valore": "sì"})
    and not D.fermo(st("Codice | Articolo | Pezzi\n12 | Viti | 40\n15 | Dadi | 12"), {"che": "scrivi", "file": "Documenti/x.xlsx", "quale": "12", "colonna": "Pezzi", "valore": "50"}), "il nome nella prima colonna: la riga e' la sua")
for chiede in ("Ada non lavora più con noi: i suoi corsi passano a Ugo, e tutti gli yoga del lunedì vanno alle 18", "Nel foglio dei turni metti Ugo al posto di Ada e sposta tutte le riunioni dal martedì al mercoledì",
               "Cambia in tutto il foglio: la sala A diventa la sala Blu, la sala B la sala Verde", "La zumba la fa Milena invece di Sara, e il pilates comincia mezz'ora dopo, in tutti i giorni"):   # 2/1/2027
    ver(K.serve({}, chiede, "x.xlsx"), "detto in un altro modo ancora", chiede)
for chiede in ("Scrivimi una mail per dire che Ada va in maternità e che la sostituisce Ugo dal lunedì al venerdì", "La riunione va alle 10 invece delle 9: aggiorna solo quella riga", "Chi lavora dal lunedì al venerdì? Conta le ore in turni.xlsx", "Il corso comincia alle 18 e finisce alle 19: mettilo nel calendario",
               "Quanto costa il corso di yoga invece di quello di pilates? Guarda in listino.xlsx"):
    ver(not K.serve({}, chiede, "x.xlsx"), "e questa no", chiede)
fine()
