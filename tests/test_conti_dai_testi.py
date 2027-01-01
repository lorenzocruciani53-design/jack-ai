"""I conti che escono da due documenti di testo li fa il computer, un giorno dopo l'altro (1/1/2027)."""
import asyncio

import casa_finta  # noqa: F401 - la casa di prova, senza chiavi vere
from casa_finta import fine, ver

from app import con_calma, prove_lette, tempo
from app import conti_dai_testi as T
from app import fine_lavoro, nella_cartella

CURA = "CURA DI ADA\nda lunedì 4 gennaio 2027\nAlfina: 1 pastiglia dopo pranzo e 1 dopo cena, scatola da 30\nBetina: mezza pastiglia la mattina, scatola da 20\nGammol: 1 pastiglia un giorno sì e uno no, scatola da 14"
CASA = "contate domenica 3 gennaio\nAlfina: due blister da 10\nBetina: 15\nGammol: 9"
CHIEDE = "La cura della nonna è in cura Ada e quello che ho in casa è in pastiglie, nei Documenti. Dal 4 al 31 gennaio quali non bastano, quante scatole prendo, e qual è la prima che finisce, e che giorno?"
st = lambda **k: {"documenti_letti": {"Documenti/cura Ada.docx": CURA, "Documenti/pastiglie.txt": CASA}, "chiesto": CHIEDE, "user_message": CHIEDE, "messages": [], **k}  # noqa: E731
PROG = '''# quali non bastano; quante scatole; la prima che finisce
voci = [{"chi": "Alfina", "al_giorno": 2, "ogni": 1, "casa": 2 * 10, "scatola": 30}, {"chi": "Betina", "al_giorno": 0.5, "ogni": 1, "casa": 15, "scatola": 20}, {"chi": "Gammol", "al_giorno": 1, "ogni": 2, "casa": 9, "scatola": 14}]
inizio, fine = data(2027, 1, 4), data(2027, 1, 31)
righe = []
for v in voci:
    resta, servono, giorno, n, ultimo = v["casa"], 0, inizio, 0, None
    while giorno <= fine:
        if n % v["ogni"] == 0:
            servono = servono + v["al_giorno"]
            if resta >= v["al_giorno"]:
                resta = resta - v["al_giorno"]
                ultimo = giorno
            else:
                resta = 0
        n = n + 1
        giorno = giorno + timedelta(days=1)
    manca = max(0, servono - v["casa"])
    righe.append({"chi": v["chi"], "servono": servono, "ci sono": v["casa"], "scatole": int(-(-manca // v["scatola"])), "ultimo": ultimo})
poche = [r for r in righe if r["scatole"] > 0]
prima = min(poche, key=lambda r: r["ultimo"])
totali = {"non bastano": ", ".join(r["chi"] for r in poche), "la prima che finisce": prima["chi"], "basta fino a tutto il giorno": prima["ultimo"], "manca dal giorno": prima["ultimo"] + timedelta(days=1)}
note = []'''
ver(T.serve(st(), CHIEDE) and not T.serve({"documenti_letti": {}}, CHIEDE) and not T.serve(st(), "Riassumimi la cura di Ada"), "serve con due conti e i documenti letti")
f = T.fai(PROG)
ver(f["totali"] == {"non bastano": "Alfina, Gammol", "la prima che finisce": "Alfina", "basta fino a tutto il giorno": "mercoledì 13 gennaio 2027", "manca dal giorno": "giovedì 14 gennaio 2027"}, "contate un giorno dopo l'altro", f)
ver(T.manca(f, "La prima è Alfina, il 31 gennaio.") and not T.manca(f, "La prima è Alfina: basta fino al 13 gennaio, dal 14/1 manca."), "il giorno calcolato dev'esserci")

visti = []


async def chiedi(m, come=con_calma, calore=0):
    visti.append((come.__name__.split(".")[-1], calore))
    t = str(m[-1]["content"])
    if come is T:
        return "```python\n" + (PROG if "Non va:" in t else PROG.replace("righe.append", "righe.appendi")) + "\n```"
    return "Non bastano Alfina e Gammol: una scatola per una. La prima che finisce è Alfina: basta fino al 13 gennaio, dal 14 gennaio manca." if "CONTATO DAL COMPUTER" in t else "Finisce il 31."


s = st()
r = asyncio.run(con_calma.ripensaci(s, "La prima che finisce è Betina, il 31 gennaio.", "Oggi è venerdì 1 gennaio 2027", chiedi))
ver("13 gennaio" in r and sorted(visti) == [("con_calma", 0), ("conti_dai_testi", 0), ("conti_dai_testi", 0), ("conti_dai_testi", .5), ("conti_dai_testi", .5)], "il programma storto si rifa', e la risposta ha i numeri del computer", (r, visti))
ver(any("CONTATO DAL COMPUTER" in x for x in s["letti_pc"]), "chi ricontrolla i numeri li trova")


async def niente(m, come=con_calma, calore=0):
    return "NIENTE" if come is T else "NON BASTA"

r = asyncio.run(con_calma.ripensaci(st(), "Risposta di prima, che resta com'è.", "Oggi è venerdì 1 gennaio 2027", niente))
ver(r == "Risposta di prima, che resta com'è.", "se non c'e' niente da contare resta la risposta di prima", r)

# ---- due programmi, e un terzo quando non vanno d'accordo
STORTO = PROG.replace('"casa": 2 * 10', '"casa": 26')


def con(primo, secondo, terzo=None):
    fatte = []

    async def chi(m, calore=0):
        fatte.append(calore)
        return {0: primo, .5: secondo, .3: terzo}[calore]
    return asyncio.run(T.prova(st(), CHIEDE, "Oggi è venerdì 1 gennaio 2027", chi)), fatte


ver(con(PROG, PROG.replace('"non bastano"', '"quali mancano"'))[0]["totali"]["basta fino a tutto il giorno"].startswith("mercoledì 13"), "d'accordo: due domande sole")
f, fatte = con(STORTO, PROG, PROG)
ver(f["totali"]["basta fino a tutto il giorno"].startswith("mercoledì 13") and sorted(fatte) == [0, .3, .5], "non d'accordo: decide il terzo", (f, fatte))
ver(con(STORTO, PROG, PROG.replace('"casa": 2 * 10', '"casa": 24'))[0] is None, "tre risposte diverse: nessuna")
ver(con("NIENTE", PROG, PROG)[0] and con("NIENTE", PROG, "NIENTE")[0] is None and con("NIENTE", "NIENTE")[1] == [0, .5], "uno solo non basta")
ver(con_calma.scelta("prima", "No, non basta tutto: le crocchette finiscono il 23 gennaio, prendine 600 g.").startswith("No, non") and con_calma.scelta("prima", "NON BASTA") == "prima" and con_calma.scelta("prima", "Mi spiace, ma qui il documento NON BASTA, serve l'altro.") == "prima", "«non basta tutto» e' una risposta, «NON BASTA» e' il segno")
UN_GIORNO = PROG.replace('"basta fino a tutto il giorno": prima["ultimo"], "manca dal giorno"', '"finisce il giorno"')
try:
    T.fai(UN_GIORNO)
    ver(False, "«finisce il giorno» da solo non basta")
except T.programmino.Fermo as e:
    ver("due voci" in str(e), "«finisce il giorno» si capisce in due modi", e)
ver(T.fai(PROG.split("\nrighe = []")[0] + '\nrighe = [{"chi": v["chi"]} for v in voci]\ntotali = {"il corso": "finisce a giugno"}')["totali"], "dove non c'e' un giorno non conta")
try:
    T.fai(PROG.replace('prima["ultimo"] + timedelta(days=1)', 'prima["ultimo"] - timedelta(days=1)'))
    ver(False, "basta fino al 13 e manca dal 12")
except T.programmino.Fermo as e:
    ver("gia' da prima" in str(e), "basta fino al 13 e manca dal 12: si rifa'", e)
VUOTO = PROG.split("\npoche = ")[0] + '\ntotali = {"non bastano": "no", "da prendere": 0, "basta fino a tutto il giorno": data(2027, 1, 9), "manca dal giorno": data(2027, 1, 10)}'
ver(not T.accordo(T.fai(PROG), T.fai(VUOTO)) and not T.accordo(T.fai(VUOTO), T.fai(PROG)), "un programma che conta zero non e' d'accordo con niente")
ver(T._valori("lunedì 4 gennaio 2027, 1.250,50 euro e 3 scatole") == {(4, "gennaio"), 1250.5, 3.0}, "i numeri scritti all'italiana", T._valori("lunedì 4 gennaio 2027, 1.250,50 euro e 3 scatole"))

LUNGA = "Alfina: 56, ne avete 20, 2 scatole. Betina: 14, bastano le 15. Gammol: 14, ne avete 9, 1 scatola. Delle gocce non posso calcolarlo: si prendono solo se servono. La prima che finisce è Betina, il 31 gennaio."
ver(con_calma.serve(st(), LUNGA) and not con_calma.serve(st(), "Mi dispiace, non riesco a leggere il documento della cura, quindi non posso calcolarlo."), "una cosa sola che non si conta non ferma il conto delle altre")
ver(con_calma.serve({**st(), "chiesto": "Mi fai i conti della cura della nonna, in cura Ada? Quante scatole prendo, e quale finisce prima?"}, LUNGA), "«mi fai i conti…?» e' una domanda")
QUASI = T.fai('voci = [1]\nrighe = [{"chi": "Alfina", "da prendere": 2}, {"chi": "Gammol", "da prendere": 1}]\ntotali = {"da prendere Alfina": 2, "da prendere Gammol": 1, "scatole in tutto": 3}')
ver(con_calma.scelta("prima", "Ti servono 2 scatole di Alfina e 1 di Gammol; delle gocce non posso calcolarlo.", QUASI).startswith("Ti servono"), "e la risposta contata resta")
ver(con_calma.scelta("prima", "Non riesco a calcolarlo: nei documenti non c'è scritto quante pastiglie hai in casa.", QUASI) == "prima", "una rinuncia non prende il posto dei numeri del computer")

# ---- il ricontrollo dell'1/1 sera: quando due programmi dicono davvero la stessa cosa
def esce(totali: str, righe: str = '[{"chi": "Alfina"}, {"chi": "Gammol"}]', resto: str = "") -> dict:
    return T.fai(f"from_ = 1\n{resto}\nrighe = {righe}\ntotali = {totali}")


for uno, due, perche in (('{"bastano tutte": True}', '{"bastano tutte": False}', "si' e no"), ('{"non bastano": "Alfina"}', '{"non bastano": "Alfina, Gammol"}', "una medicina in meno"),
                         ('{"scatole Alfina": 2, "scatole Gammol": 1}', '{"scatole Alfina": 1, "scatole Gammol": 2}', "le scatole scambiate"), ('{"da pagare": 45.16}', '{"da pagare": 45.24}', "otto centesimi"),
                         ('{"differenza": -36}', '{"differenza": 36}', "il segno"), ('{"a": 31, "b": 9, "c": 12, "costo": 248}', '{"a": 31, "b": 9, "c": 12, "spesa": 310}', "il totale e' un altro")):
    ver(not T.accordo(esce(uno), esce(due)) and not T.accordo(esce(due), esce(uno)), "non vanno d'accordo: " + perche, (uno, due))
ver(not T.accordo(esce('{"ore in tutto": 6}', '[{"chi": "Lun", "ore": 6}, {"chi": "Mar", "ore": 24}]'), esce('{"ore in tutto": 24}', '[{"chi": "Lun", "ore": 6}, {"chi": "Mar", "ore": 24}]')), "«6 ore in tutto» non e' «24», anche se sta in una riga")
ver(not T.accordo(esce('{"vince": "Alfina"}', '[{"chi": "Alfina", "servono": 28}, {"chi": "Gammol", "servono": 9}]'), esce('{"vince": "Alfina"}', '[{"chi": "Alfina", "servono": 14}, {"chi": "Gammol", "servono": 9}]')), "le righe dicono un'altra cosa")
for uno, due, perche in (('{"scatole da prendere di Alfina": 2, "da pagare": 45.16}', '{"da prendere (scatole) Alfina": 2, "spesa": 45.17}', "un centesimo d'arrotondamento, e le parole in un altro ordine"), ('{"da prendere": 0, "non bastano": "Alfina"}', '{"da prendere": "nessuna", "non bastano": ["Alfina"]}', "zero e nessuna"),
                         ('{"scatole": {"Alfina": 2, "Gammol": 0}}', '{"scatole": {"Alfina": 2}}', "chi non ne ha bisogno, scritto e no"),
                         ('{"ore": 28, "euro": 292.5}', '{"ore": 28, "euro": 292.5, "di sera": 9}', "una risposta in piu'")):
    ver(T.accordo(esce(uno), esce(due)) and T.accordo(esce(due), esce(uno)), "d'accordo: " + perche, (uno, due))
ver(T._valori("-36 euro, dal 4-10, 1.250,55") == {-36.0, 4.0, 10.0, 1250.55}, "il segno, e non il trattino fra due numeri", T._valori("-36 euro, dal 4-10, 1.250,55"))
ver(esce('{"primo giorno di malattia": data(2027, 1, 4), "ultimo giorno di malattia": data(2027, 1, 10)}') and esce('{"dal": data(2027, 1, 4), "fino al": data(2027, 1, 10)}') and esce('{"il contratto finisce": data(2027, 6, 30)}'), "due date che non sono una scorta passano")
DETTE = T.fai(PROG)
ver(not T.manca(DETTE, "Alfina basta fino a mercoledì 13, dal 14 gennaio manca.") and T.manca(DETTE, "Alfina finisce il 31 gennaio: 13 compresse e 14 gocce."), "il mese detto una volta sola")

uno, due, tre = (esce(x) for x in ('{"la prima": "Alfina", "manca dal giorno": data(2027, 1, 14)}', '{"la prima": f"Alfina il {data(2027, 1, 14)}"}', '{"la prima": f"Alfina il {data(2027, 1, 15)}"}'))
ver(T.accordo(uno, due) and T.accordo(due, uno) and not T.accordo(uno, tre) and not T.accordo(tre, uno) and due["totali"]["la prima"] == "Alfina il giovedì 14 gennaio 2027", "la data nella stessa voce, o in un'altra", due["totali"])
from app import quando_detto  # noqa: E402
chiede, dice = "qual è la prima che finisce e che giorno?", "La prima è Alfina: basta fino a mercoledì 13 gennaio 2027."
ver(quando_detto.mai_letto({}, chiede, dice) and not quando_detto.mai_letto({"letti_pc": ["basta fino a tutto il giorno: mercoledì 13 gennaio 2027"]}, chiede, dice) and quando_detto.mai_letto({"letti_pc": ["basta fino a tutto il giorno: martedì 12 gennaio 2027"]}, chiede, dice), "una data contata dall'app non e' inventata")
RIGHE = '[{"chi": "Alfina", "scatole": 2}, {"chi": "Gammol", "scatole": 1}]'
uno, due, tre = (esce('{"scatole": ' + x + ', "la prima": "Alfina"}', RIGHE) for x in ('{"Alfina": 2, "Gammol": 1}', "3", "4"))
ver(T.accordo(uno, due) and T.accordo(due, uno) and not T.accordo(uno, tre) and not T.accordo(tre, uno), "quante in tutto, e quante per ognuna")

# ---- le scorte le conta l'app
from app import programmino as PR, scorte  # noqa: E402

CON = """
inizio, fine = data(2027, 1, 4), data(2027, 1, 31)
tutti = giorni(inizio, fine)
voci = [
    {"nome": "Alfina", "in_casa": 2 * 10, "al_giorno": 2, "quando": tutti, "scatola": 30},
    {"nome": "Betina", "in_casa": 16, "al_giorno": 1, "quando": giorni(inizio, fine, ogni=2), "scatola": 14},
    {"nome": "Ossina", "in_casa": 3, "al_giorno": 1, "quando": giorni(inizio, fine, solo=["domenica"]), "scatola": 4},
    {"nome": "Gocce", "in_casa": None, "al_giorno": None, "quando": tutti, "scatola": None},
]
righe = []
for v in voci:
    s = scorta(v["in_casa"], v["al_giorno"], v["quando"], v["scatola"])
    righe.append({"chi": v["nome"], "servono": s["servono"], "da prendere (scatole)": s["da prendere"], "basta fino a tutto il giorno": s["basta fino a tutto il giorno"], "manca dal giorno": s["manca dal giorno"]})
poche = [r for r in righe if r["manca dal giorno"]]
prima = min(poche, key=lambda r: r["manca dal giorno"])
totali = {"non bastano": [r["chi"] for r in poche], "scatole in tutto": sum(r["da prendere (scatole)"] for r in poche), "la prima che finisce": prima["chi"], "basta fino a tutto il giorno": prima["basta fino a tutto il giorno"], "manca dal giorno": prima["manca dal giorno"]}
"""
f = T.fai(CON)
ver(f["totali"] == {"non bastano": "Alfina, Ossina", "scatole in tutto": "3", "la prima che finisce": "Alfina", "basta fino a tutto il giorno": "mercoledì 13 gennaio 2027", "manca dal giorno": "giovedì 14 gennaio 2027"}, "due al giorno, una la domenica, un giorno si' e uno no", f)
ver("servono: 14; da prendere (scatole): 0" in f["righe"][1] and "servono: 4; da prendere (scatole): 1; basta fino a tutto il giorno: sabato 30 gennaio 2027; manca dal giorno: domenica 31" in f["righe"][2] and "servono: niente" in f["righe"][3], "ognuna col suo ritmo", f["righe"])
import datetime as D  # noqa: E402
g = scorte.giorni(D.date(2027, 1, 4), D.date(2027, 1, 17), tranne=["sabato", D.date(2027, 1, 6)])
ver(len(g) == 11 and D.date(2027, 1, 6) not in g and D.date(2027, 1, 9) not in g, "tranne il sabato e l'Epifania", g)
ver(scorte.scorta(21, [1] * 7 + [2] * 7, scorte.giorni(D.date(2027, 1, 4), D.date(2027, 1, 17)))["bastano"] is True and scorte.scorta(20, [1] * 7 + [2] * 7, scorte.giorni(D.date(2027, 1, 4), D.date(2027, 1, 17)))["manca dal giorno"] == D.date(2027, 1, 17), "la prima settimana una, poi due")
s = scorte.scorta(1.5, .25, scorte.giorni(D.date(2027, 1, 1), D.date(2027, 1, 10)), 2)
ver((s["servono"], s["mancano"], s["da prendere"], s["basta fino a tutto il giorno"].day) == (2.5, 1, 1, 6), "i chili coi decimali", s)
for storto, parola in (('giorni(data(2027, 1, 9), data(2027, 1, 4))', "viene dopo"), ('giorni(data(2027, 1, 1), data(2027, 1, 4), solo=["festa"])', "giorni della settimana"), ('scorta(3, 1, [])', "giorni(dal, al)"), ('scorta(-3, 1, giorni(data(2027, 1, 1), data(2027, 1, 4)))', "dev'essere un numero"),
                       ('scorta(3, [1, 2], giorni(data(2027, 1, 1), data(2027, 1, 4)))', "2 quantita' per 4 giorni"), ('scorta(3, 1, giorni(data(2027, 1, 1), data(2027, 1, 4)), 0)', "zero pezzi")):
    try:
        PR.esegui(f"x = {storto}", {})
        ver(False, "una scorta storta si dice", storto)
    except PR.Fermo as e:
        ver(parola in str(e), "una scorta storta si dice", (storto, str(e)))
for conto, giusto in (('durata("18:00", "22:30", dopo="20:00")', 2.5), ('durata("18:00", "22.30", prima="20:00")', 2), ('durata("19:00", "02:00", dopo="20:00")', 6), ('durata("16:00", "19:00", dopo="20:00")', 0), ('durata("21:00", "07:00", dopo="22:00", prima="06:00")', 8),
                      ('durata("01:00", "05:00", dopo="22:00", prima="06:00")', 4), ('durata("08:00", "18:00", dopo="12:00", prima="14:00")', 2), ('durata("18:00", "22:30")', 4.5)):
    ver(PR.esegui(f"x = {conto}", {})["x"] == giusto, "le ore di una fascia", (conto, PR.esegui(f"x = {conto}", {})))
ver(PR.esegui("x = [settimana(data(2026, 12, 9)), settimana(data(2026, 12, 30)), settimana(data(2026, 11, 30))]", {})["x"] == ["da lunedì 7 a domenica 13 dicembre 2026", "da lunedì 28 dicembre 2026 a domenica 3 gennaio 2027", "da lunedì 30 novembre a domenica 6 dicembre 2026"], "la settimana coi suoi giorni")
ver(PR.esegui('r = {"costo (euro)": 87, "ore (ore)": 4}\nx = r["costo"]', {})["x"] == 87, "«costo (euro)» cercato come «costo»")
for storto in ('r = {"costo (euro)": 87, "costo (ore)": 4}\nx = r["costo"]', 'r = {"spesa": 87}\nx = r["costo"]'):
    try:
        PR.esegui(storto, {})
        ver(False, "una chiave che non c'e' si dice", storto)
    except PR.Fermo as e:
        ver("le chiavi sono" in str(e), "una chiave che non c'e' si dice, con quelle che ci sono", str(e))
FINITA = "Ore totali: 28\n\nTotale da pagare: 292,50 euro\nRestano da pagare: 192,50 euro\n\nSettimana più costosa: dal 7 al 13 dicembre 2026, 87 euro"
ver(con_calma.scelta("prima", FINITA) == FINITA and con_calma.scelta("prima", "Ti servono due scatole di Alfina, una di Gammol e") == "prima" and con_calma.scelta("prima", "Da pagare: in tutto sono 292 euro, e poi c'è da contare il") == "prima", "finita senza il punto, e quella tagliata no")

ver(PR.esegui('x = data(2027, 1, 3).strftime("%A %-d %B %Y, %d/%m/%y")', {})["x"] == "domenica 3 gennaio 2027, 03/01/27", "i nomi dei giorni e dei mesi in italiano")
try:
    ver(not PR.esegui('x = data(2027, 1, 3).strftime("%99999999d")', {}), "una riga da un giga no")
except PR.Fermo:
    ver(True, "una riga da un giga no")

ver(PR.esegui("# prima\nv = [{'quando': giorni(dal, al)}]\ndal = data(2027, 1, 4)\nal = data(2027, 1, 31)\nx = len(v[0]['quando'])", {})["x"] == 28, "«dal» scritto sotto a dove serve")
ver(PR.esegui("a = 1\nb = a + 1\na = 5\nx = b", {})["x"] == 2, "un nome scritto due volte non si sposta")
ver(PR.esegui("r = []\nfor v in [1, 2]:\n    r.append({\n        'è': v,\n   ])\nx = [d['è'] for d in r]", {})["x"] == [1, 2] and PR.esegui("x = {'perché': [1, 2}, 'b': 3}", {})["x"] == {"perché": [1, 2], "b": 3}, "una parentesi al posto di un'altra")
for storto in ("x = (1, 2", "x = 1)", "x = [1, 2}}"):
    try:
        PR.esegui(storto, {})
        ver(False, "quello che non si capisce non si aggiusta", storto)
    except PR.Fermo:
        ver(True, "quello che non si capisce non si aggiusta", storto)

# ---- i giorni accanto a ogni cosa sono quelli del conto
ANIMALI = T.fai("""
tutti = giorni(data(2027, 1, 9), data(2027, 1, 24))
righe = []
for nome, di, c_e, al_giorno, quando in [["crocchette cane", "Argo", 5000, 350, tutti], ["crocchette gatti", "i tre gatti", 2500, 180, tutti], ["bustine gatti", "i tre gatti", 5, 3, giorni(data(2027, 1, 9), data(2027, 1, 24), solo=["domenica"])], ["fieno", "il coniglio", 1000, 50, tutti]]:
    s = scorta(c_e, al_giorno, quando)
    righe.append({"chi": di, "cosa": nome, "mancano": s["mancano"], "basta fino a tutto il giorno": s["basta fino a tutto il giorno"], "manca dal giorno": s["manca dal giorno"]})
poche = [r for r in righe if r["mancano"]]
totali = {"non bastano": [r["cosa"] for r in poche], "che giorno": min(r["manca dal giorno"] for r in poche)}
""")
ver(ANIMALI["totali"] == {"non bastano": "crocchette cane, crocchette gatti, bustine gatti", "che giorno: basta fino a tutto il giorno": "sabato 16 gennaio 2027", "che giorno: manca dal giorno": "domenica 17 gennaio 2027"}, "«che giorno» diventa due voci", ANIMALI["totali"])
BUONA = "- **Crocchette cane**: servono 5,6 kg. Bastano fino al 22 gennaio. Prendine 600 g.\n- **Crocchette gatti**: finiscono il **21 gennaio**, prendine 380 g.\n- **Bustine gatti**: da domenica 17 gennaio resti senza, prendine 4.\nResti senza crocchette per il cane e bustine per i gatti prima del 24 gennaio."
ver(not T.non_va(ANIMALI, BUONA), "giusta, e non si tocca", T.non_va(ANIMALI, BUONA))
MALE = T.storte(ANIMALI, BUONA.replace("**21 gennaio**", "**23 gennaio**"))
ver(len(MALE) == 1 and MALE[0].startswith("crocchette gatti: hai scritto il 23 gennaio") and "giovedì 21 gennaio" in MALE[0], "il giorno del cane messo ai gatti", MALE)
ver(T.non_va(ANIMALI, BUONA.replace("17 gennaio", "24 gennaio")), "e il giorno che ha chiesto non c'e' piu'")
domande = []


async def rifa(m, come=con_calma, calore=0):
    if come is T:
        return PROG
    domande.append(m)
    return "Alfina basta fino a lunedì 11 gennaio: prendi 2 scatole di Alfina e 1 di Gammol." if len(domande) == 1 else "Alfina basta fino a mercoledì 13 gennaio: prendi 2 scatole di Alfina e 1 di Gammol."

r = asyncio.run(con_calma.ripensaci(st(), "La prima che finisce è Betina, il 31 gennaio.", "Oggi è venerdì 1 gennaio 2027", rifa))
ver("13 gennaio" in r and len(domande) == 2 and "mancano dei giorni calcolati" in domande[1][-1]["content"], "un giorno sbagliato si rifa' una volta", (r, [x[-1]["content"][-400:] for x in domande]))

testo = T.domanda(st(), CHIEDE, "Oggi è venerdì 1 gennaio 2027")[1]["content"]
ver('solo=["domenica"]' in testo and "scorta(ci_sono, al_giorno, giorni, confezione)" in testo and '{"chi": v["nome"], "servono": s["servono"], …}' in testo, "l'AI sa che ci sono", testo[-3000:])

# ---- altre cose piccole dello stesso giorno
ver("20:33" in str(tempo.calcola('"2027-06-19 20:30" + 3 minuti')) and "20:33" in str(tempo.calcola("«2027-06-19 20:30» + 3 minuti")), "un'ora fra virgolette", tempo.calcola('"2027-06-19 20:30" + 3 minuti'))
grande = {"role": "tool", "content": "Scaletta\n" + "Coro | 12 minuti\n" * 60}
m = {"messages": [grande] + [{"role": "tool", "content": f"20:{n} + 4 minuti = 20:{n + 4}"} for n in range(10, 40)]}
ver(any("Scaletta" in t for t in prove_lette._testi(m)) and len(prove_lette._testi(m)) == 13, "trenta conti corti non spingono fuori il foglio da cui vengono", len(prove_lette._testi(m)))
ver(fine_lavoro._SOLO_SGUARDI.match("calcola") and fine_lavoro._SOLO_SGUARDI.match("altri_strumenti") and not fine_lavoro._SOLO_SGUARDI.match("crea_file"), "un conto non e' il lavoro fatto")
ver(nella_cartella.da_creare("mi prepari la scaletta della serata in PDF") and not nella_cartella.da_creare("ho letto una scaletta ieri"), "«in PDF» e' un documento da fare")
# quanto vale una cosa: mai 365 giorni, e mezzo anno si puo' dire (1/1/2027)
for prog, atteso in (("x = piu_tempo(data(2026, 8, 31), mesi=6)", D.date(2027, 2, 28)), ("x = piu_tempo(data(2026, 7, 4), anni=1.5)", D.date(2028, 1, 4)), ("x = piu_tempo(data(2027, 1, 30), giorni=-10)", D.date(2027, 1, 20)),
                     ("x = piu_tempo(data(2028, 2, 29), anni=1)", D.date(2029, 2, 28)), ("x = piu_tempo('14/03/2026', anni=1) > data(2027, 1, 30)", True)):
    ver(PR.esegui(prog, {})["x"] == atteso, prog, PR.esegui(prog, {})["x"])
for prog, dice in (("x = piu_tempo('boh', mesi=1)", "data("), ("x = piu_tempo(data(2026, 1, 1), mesi=0.3)", "intero"), ("x = piu_tempo(data(2026, 1, 1), anni=9000)", "data("), ("a = None\nb = 3\nx = a + b", "alla riga 3: x = a + b"), ("t = {\n  'x': min([]),\n}", "alla riga 1: t = { 'x': min([]), }")):
    try:
        PR.esegui(prog, {})
        ver(False, prog)
    except PR.Fermo as exc:
        ver(dice in str(exc), f"{prog!r} dice dove", str(exc))
fine()
