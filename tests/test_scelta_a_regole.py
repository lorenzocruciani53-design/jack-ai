"""«Qual è l'armadio che costa meno fra quelli che ci stanno davvero?» (1/1/2027): le regole le scrive l'AI, a provarle su ogni voce è il computer."""
import os
import time

os.environ["JACK_SENZA_BROWSER"] = "1"
import casa_finta
from casa_finta import DOC, fine, jack, pulita, ver

from app import con_calma, programmino
from app import scelta_a_regole as R

CHIESTO = "Devo comprare l'armadio per la camera. Le misure stanno in misure, nei Documenti, il catalogo è catalogo. Mi dici qual è quello che costa meno fra quelli che ci stanno davvero, anche con le ante aperte? E quanto spendo in tutto con la consegna."
MISURE = "camera\nparete 205 cm\nsoffitto 246 cm\ndal muro al letto 112 cm\n"
CATALOGO = ("Armadio Alba: largo 180 cm, alto 236 cm, profondo 60 cm, battenti, 389 euro\nArmadio Brezza: largo 200 cm, alto 240 cm, profondo 62 cm, scorrevoli, 449 euro\nArmadio Corallo: largo 200 cm, alto 230 cm, profondo 62 cm, scorrevoli, 529 euro\n"
            "Armadio Faggio: largo 150 cm, alto 201 cm, profondo 58 cm, battenti, 279 euro\nSopra ci vogliono 8 cm liberi.\nDavanti alle ante battenti ci vogliono 60 cm liberi.\nConsegna 35 euro.\n")
PROG = '''# sopra 8 cm liberi: alto + 8 <= soffitto
# ante battenti: profondo + 60 <= fondo
voci = [{"nome": "Armadio Alba", "l": 180, "a": 236, "p": 60, "b": True, "e": 389}, {"nome": "Armadio Brezza", "l": 200, "a": 240, "p": 62, "b": False, "e": 449},
        {"nome": "Armadio Corallo", "l": 200, "a": 230, "p": 62, "b": False, "e": 529}, {"nome": "Armadio Faggio", "l": 150, "a": 201, "p": 58, "b": True, "e": 279}]
parete, soffitto, fondo = 205, 246, 112
righe = []
for v in voci:
    no = []
    if v["l"] > parete:
        no.append("largo")
    if v["a"] + 8 > soffitto:
        no.append(f"alto {v['a']} + 8 sopra = {v['a'] + 8}, e ce ne sono {soffitto}")
    if v["b"] and v["p"] + 60 > fondo:
        no.append(f"profondo {v['p']} + 60 davanti = {v['p'] + 60}, e ce ne sono {fondo}")
    righe.append({"chi": v["nome"], "no": "; ".join(no), "totale": v["e"] + 35})
buone = sorted([r for r in righe if not r["no"]], key=lambda r: r["totale"])
totali = {"scelta": buone[0]["chi"] if buone else "nessuna", "totale": buone[0]["totale"] if buone else 0}
note = ["ho usato la camera"]
'''
f = R.fai(PROG)
ver((f["scelta"], f["totale"]) == ("Armadio Corallo", 564) and "118" in f["righe"][3]["no"], "le regole provate su ognuno", f)
ver(R.fai(PROG.replace('buone[0]["chi"] if', '"Corallo" if'))["scelta"] == "Armadio Corallo", "anche col nome corto")
for brutto, perche in ((PROG.replace('buone[0]["chi"] if', '"Faggio" if'), "ha un motivo"), (PROG.replace('buone[0]["chi"] if', '"Zafferano" if'), "il nome di una"), (PROG.replace("for v in voci:", "for v in voci[:1]:"), "tutte")):
    try:
        R.fai(brutto)
        ver(False, "doveva fermarsi", perche)
    except programmino.Fermo as exc:
        ver(perche in str(exc), "se non torna, torna indietro", str(exc))
LETTI = {"documenti_letti": {"Documenti/misure.txt": MISURE, "Documenti/catalogo.txt": CATALOGO}}
for si in (CHIESTO, "quale di queste tariffe mi conviene se faccio 200 minuti?", "qual è il furgone più economico in cui ci sta tutto?", "che corso posso fare se esco alle 18:30?", "Which one is the cheapest that fits?"):
    ver(R.serve(LETTI, si), "serve", si)
for no in ("quanto costa il Corallo?", "riassumimi il catalogo", "scrivi una mail al negozio", "quali sono le misure della camera?", "a che ora apre il negozio?"):
    ver(not R.serve(LETTI, no), "non serve", no)
ver(not R.serve({"documenti_letti": {"a.txt": "ciao"}}, CHIESTO) and not R.serve({"documenti_letti": {"a.xlsx": CATALOGO}}, CHIESTO), "senza voci da confrontare, o con un foglio, no")

# ---- la richiesta intera
CHI = []


def risponde(messaggi, *_a, **_k):
    t = messaggi[-1]["content"]
    if "Scrivi il programmino che trova quella giusta" in messaggi[1]["content"]:
        CHI.append("prog")
        return "```python\n" + PROG + "```"
    if "PROVATO DAL COMPUTER" in t:
        CHI.append("risposta")
        return "Il **Corallo**: 564 euro in tutto (529 più 35 di consegna). Il Faggio costa meno, ma con le ante aperte servono 118 cm e ne hai 112."
    return None


def prepara():
    pulita()
    (DOC / "misure.txt").write_text(MISURE, encoding="utf-8")
    (DOC / "catalogo.txt").write_text(CATALOGO, encoding="utf-8")
    CHI.clear()


FAGGIO = "L'armadio che costa meno e ci sta è il **Faggio**: 279 euro più 35 di consegna, in tutto 314 euro."
prepara()
casa_finta.RIGA[0] = risponde
r, volte = jack(CHIESTO, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/misure.txt", "Documenti/catalogo.txt"]})], [("pc_ogni", {"dove": "schermo"})], FAGGIO)
ver(r["reply"].startswith("Il **Corallo**: 564 euro") and CHI == ["prog", "risposta"], "vale quella provata dal computer, e uno strumento che non esiste non conta", (CHI, r["reply"][:300]))
prepara()
casa_finta.RIGA[0] = lambda m, *a, **k: "```python\n" + PROG + "```" if "Scrivi il programmino che trova" in m[1]["content"] else "Ti consiglio il Faggio, che costa meno di tutti quanti." if "PROVATO DAL COMPUTER" in m[-1]["content"] else None
r, volte = jack(CHIESTO, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/misure.txt", "Documenti/catalogo.txt"]})], FAGGIO)
ver("Armadio Corallo" in r["reply"] and "564" in r["reply"], "anche se chi scrive la risposta si distrae", r["reply"][:300])
prepara()
casa_finta.RIGA[0] = lambda m, *a, **k: "NIENTE" if "Scrivi il programmino che trova" in m[1]["content"] else None
r, volte = jack(CHIESTO, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/misure.txt", "Documenti/catalogo.txt"]})], FAGGIO)
ver("Faggio" in r["reply"], "se il programma non viene, resta la risposta di prima", r["reply"][:200])
# ---- «quali vanno bene?»: tutte, non una (ricontrollo dell'1/1/2027)
QUALI = "Le misure stanno in misure, nei Documenti, il catalogo è catalogo. Quali armadi ci stanno davvero, anche con le ante aperte?"
TUTTI = PROG.replace('"b": False, "e": 449', '"b": False, "e": 449').replace('"a": 240', '"a": 238')
ver(R.le_vuole_tutte(QUALI) and not R.le_vuole_tutte(CHIESTO) and not R.le_vuole_tutte("quale di questi corsi mi conviene?") and not R.le_vuole_tutte("fra quelli che ci stanno qual è il più economico?"), "tutte o una sola")
for calma, attesa in (("Ci sta il Corallo, 529 euro.", "Brezza"), ("Ci stanno il Brezza e il Corallo.", "Ci stanno il Brezza")):
    prepara()
    casa_finta.RIGA[0] = lambda m, *a, **k: "```python\n" + TUTTI + "```" if "Scrivi il programmino che trova" in m[1]["content"] else calma if "VANNO BENE TUTTE QUESTE: Armadio Brezza, Armadio Corallo" in m[-1]["content"] else None  # noqa: B023
    r, volte = jack(QUALI, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/misure.txt", "Documenti/catalogo.txt"]})], "Ci stanno il Brezza e il Corallo, gli altri due no.")
    ver("Brezza" in r["reply"] and "Corallo" in r["reply"] and attesa in r["reply"], "li dice tutti e due", r["reply"][:300])
f2 = {"scelta": "Armadio Corallo (2 ante)", "totale": 564, "righe": [{"chi": "Armadio Corallo (2 ante)", "no": "", "totale": 564}, {"chi": "Armadio Faggio (2 ante)", "no": "profondo", "totale": 314}]}
ver(R.sicura(f2, "Il **Corallo**: 564 euro.", "x") == "Il **Corallo**: 564 euro." and R.sicura(f2, "L'armadio Faggio a due ante.", "Faggio").startswith("**Armadio Corallo"), "la riconosce dalla parola che ha solo lei")
casa_finta.RIGA[0] = None
t0 = time.time()
for brutto in ("quale " * 30_000, "costa meno " * 20_000, "fra quelli che " * 15_000):
    R.serve(LETTI, brutto), R.serve({"documenti_letti": {"a.txt": "1 cm " * 4000 + "\n"}}, CHIESTO)
ver(time.time() - t0 < 3, "svelto", round(time.time() - t0, 2))
from app import scelta_a_regole as _S  # noqa: E402
_CAT = {"documenti_letti": {"catalogo.txt": "\n".join(f"Armadio {x} | {90 + i * 10} x {50 + i} cm | {100 + i * 20} €" for i, x in enumerate("abcdefgh"))}}
for chiede in ("Dimmi il modello più economico che ci sta nella stanza", "Trovami quello più grande che passa dalla porta"):   # 2/1/2027
    ver(_S.serve(_CAT, chiede), "chiesto in un altro modo", chiede)
for chiede in ("Scrivi il testo più corto che puoi, entro 50 parole", "Quanti armadi ci sono?", "Metti il più alto in cima"):
    ver(not _S.serve(_CAT, chiede), "e questa no", chiede)
fine()
