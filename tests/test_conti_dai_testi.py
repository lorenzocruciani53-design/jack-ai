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
ver(con_calma.scelta("prima", "Ti servono 2 scatole di Alfina e 1 di Gammol; delle gocce non posso calcolarlo.", True).startswith("Ti servono"), "e la risposta contata resta")

# ---- altre cose piccole dello stesso giorno
ver("20:33" in str(tempo.calcola('"2027-06-19 20:30" + 3 minuti')) and "20:33" in str(tempo.calcola("«2027-06-19 20:30» + 3 minuti")), "un'ora fra virgolette", tempo.calcola('"2027-06-19 20:30" + 3 minuti'))
grande = {"role": "tool", "content": "Scaletta\n" + "Coro | 12 minuti\n" * 60}
m = {"messages": [grande] + [{"role": "tool", "content": f"20:{n} + 4 minuti = 20:{n + 4}"} for n in range(10, 40)]}
ver(any("Scaletta" in t for t in prove_lette._testi(m)) and len(prove_lette._testi(m)) == 13, "trenta conti corti non spingono fuori il foglio da cui vengono", len(prove_lette._testi(m)))
ver(fine_lavoro._SOLO_SGUARDI.match("calcola") and fine_lavoro._SOLO_SGUARDI.match("altri_strumenti") and not fine_lavoro._SOLO_SGUARDI.match("crea_file"), "un conto non e' il lavoro fatto")
ver(nella_cartella.da_creare("mi prepari la scaletta della serata in PDF") and not nella_cartella.da_creare("ho letto una scaletta ieri"), "«in PDF» e' un documento da fare")
fine()
