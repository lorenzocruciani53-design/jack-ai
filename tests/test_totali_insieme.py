"""Quattro scontrini, tre bollette, le fatture del mese: il totale di ognuno e quanto fa in tutto (app/totali_insieme.py, 26/12/2026). Documenti inventati.

    python tests/test_totali_insieme.py
"""
from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import time

from app import totali_insieme as T

FATTURA = "FATTURA n. 118 del 04/11/2026\nIdraulica Verdolini\nImponibile 250,00\nIVA 22% 55,00\nTotale fattura € 305,00\nScadenza 04/12/2026"
SCONTRINO = "FERRAMENTA BASSI\n12/11/2026 17:42\nVITI 4X40    3,50\nPENNELLO    7,34\nTOTALE EURO   10,84\nCONTANTI   20,00\nRESTO   9,16"
for testo, quanto, che in ((FATTURA, 305.0, "la fattura: ne' l'imponibile ne' l'IVA"), (SCONTRINO, 10.84, "lo scontrino: ne' i contanti ne' il resto"),
                           ("Bolletta luce\nTotale energia 31,20\nTotale trasporto 12,80\nTotale 44,00 euro", 44.0, "il totale che tiene tutti gli altri"), ("Ricevuta\nImporto: 25 euro", 25.0, "«importo», senza virgola"),
                           ("INVOICE 77\nSubtotal $90.00\nTax $7.20\nAmount due: $97.20", 97.2, "in inglese"), ("Rechnung 12\nNetto 100,00\nMwSt 19,00\nGesamtbetrag 119,00 €", 119.0, "in tedesco"), ("Facture\nTotal HT 80,00\nTVA 16,00\nNet à payer 96,00 €", 96.0, "in francese"),
                           ("Totale\n10,84", 10.84, "la cifra a capo"), ("TOTALE 1.250,00", 1250.0, "le migliaia"), ("Totale IVA inclusa 48,00", 48.0, "«IVA inclusa» e' il totale"),
                           ("Totale 12,00\nTotale 15,00", None, "due totali diversi: non si sa"), ("Lettera\nCi vediamo il 12/11/2026 alle 17.42", None, "nessun prezzo"), ("", None, "vuoto"), (None, None, "niente"), ("Totale punti 350\nTotale pezzi 4", None, "i punti e i pezzi non sono soldi")):
    ver(T.totale_di(testo) == quanto, f"{che}: {quanto}", T.totale_di(testo))

CHIESTO = "Quanto ho speso in tutto con queste ricevute? Dimmi anche mese per mese."


def nota(documenti, chiesto=CHIESTO):
    s = {}
    T.segna(s, chiesto, documenti)
    return T.insieme(s)


TRE = {"Documenti/idraulico.txt": FATTURA, "Documenti/ferramenta.txt": SCONTRINO, "Documenti/luce.txt": "Bolletta luce\nData: 03/12/2026\nTotale da pagare 44,00 euro"}
n = nota(TRE)
ver("359,84" in n and "315,84" in n and "44,00" in n and "novembre" in n and "dicembre" in n, "in tutto, e mese per mese", n)
n = nota({**TRE, "Documenti/copia di luce.txt": TRE["Documenti/luce.txt"]})
ver("stess" in n or "due volte" in n or "uguali" in n or "copia" in n.lower(), "la stessa bolletta due volte: si dice", n)
n = nota({**TRE, "Documenti/strana.txt": "Ricevuta\nTotale 12,00\nTotale 15,00"})
ver("strana.txt" in n, "quella che non si capisce e' nominata, non dimenticata", n)
n = nota({"a.txt": "Totale 10,00 €", "b.txt": "Total $20.00"})
ver("30" not in n, "euro e dollari non si sommano", n)
ver(nota(TRE, "Apri le ricevute") == "" and nota(TRE, "") == "" and nota({"a.txt": FATTURA}) == "" and T.insieme({}) == "", "non ha chiesto quanto, o ce n'e' una sola: zitto", (nota(TRE, "Apri le ricevute"), nota({"a.txt": FATTURA})))
ver(nota({"spese.csv": "Data;Euro\n1/11/2026;12,00", "altre.xlsx": "Totale 30,00"}) == "", "le tabelle le somma somme.py: qui no", nota({"spese.csv": "Data;Euro\n1/11/2026;12,00", "altre.xlsx": "Totale 30,00"}))
n = nota({**TRE, "Documenti/lungo.pdf": ""})   # letto solo a meta' (ai_router: a_meta): il suo totale non si sa, e si dice
ver("359,84" in n and "lungo.pdf" in n, "di uno letto a meta' il totale non si da' per buono", n)
for strano in ({"a": None, "b": 3}, {"": "", " ": " "}, {}):
    ver(isinstance(nota(strano), str), f"dati strani: {str(strano)[:30]}")
t0 = time.time()
nota({f"{i}.txt": "Totale " * 300 + f"\nTotale {i},50 euro\n" + "riga 12,30 € di testo\n" * 2000 for i in range(30)})
ver(time.time() - t0 < 4, "svelta: trenta documenti lunghi", f"{time.time() - t0:.1f} s")

# ---- la richiesta intera
pulita()
(DOC / "Ricevute").mkdir()
for p, testo in TRE.items():
    (DOC / "Ricevute" / p.split("/")[1]).write_text(testo, encoding="utf-8")
r, v = jack("Quanto ho speso in tutto con le ricevute della cartella Ricevute, nei Documenti?", [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Ricevute", "file": ["idraulico.txt", "ferramenta.txt", "luce.txt"]})], "In tutto hai speso 359,84 euro.")
detti = [str(m["content"]) for m in v[-1] if m["role"] == "tool"]
ver("359,84" in detti[0] and "359,84" in r["reply"] and "Attenzione" not in r["reply"] and len(v) == 2, "il conto e' gia' sotto ai documenti, e la risposta passa subito", (detti[0][-500:], r["reply"], len(v)))
# ---- un foglio nuovo coi totali inventati, e le bollette le ha gia' davanti (31/12/2026)
from app import totali_insieme as TI  # noqa: E402

BOLLE = {"Documenti/Bollette/bolletta gennaio.txt": "Fornitura luce\nTotale da pagare: 81,40 euro", "Documenti/Bollette/bolletta febbraio.txt": "Fornitura gas\nTotale da pagare: 64,15 euro", "Documenti/Bollette/bolletta marzo.txt": "Fornitura acqua\nImponibile 35,00\nTotale da pagare: 39,90 euro"}
CHI_B = "nella cartella Bollette ci sono tre bollette: fammi una tabella excel con il totale di ognuna"


def letti(chiesto=CHI_B):
    s = {"documenti_letti": dict(BOLLE)}
    TI.segna(s, CHI_B, BOLLE)
    return s


def foglio(*righe, colonna="Totale"):
    return {"formato": "excel", "titolo": "bollette", "fogli": [{"nome": "Bollette", "righe": [["Bolletta", colonna], *righe]}]}


s = letti()
no = TI.non_suoi(s, foglio(["gennaio", 120.5], ["febbraio", 64.15], ["marzo", "45,75 €"]), CHI_B)
ver(no.startswith("NON SCRITTO") and "81,40" in no and "39,90" in no and "febbraio" not in no, "i totali inventati si fermano, coi giusti accanto", no)
ver(TI.non_suoi(s, foglio(["gennaio", 120.5], ["febbraio", 64.15], ["marzo", "45,75 €"]), CHI_B) == "", "una volta sola: se insiste avra' i suoi motivi")
for perche, a, chiesto in (("giusti", foglio(["gennaio", 81.4], ["febbraio", "64,15"], ["marzo", "€ 39,90"]), CHI_B), ("un numero di quel documento", foglio(["marzo", 35]), CHI_B), ("a testa", foglio(["gennaio", 40.7]), CHI_B + ", diviso per due a testa"),
                           ("un'altra colonna", foglio(["gennaio", 31], colonna="Giorni"), CHI_B), ("la riga del totale", foglio(["In tutto", 185.45]), CHI_B), ("una riga che ne nomina due", foglio(["gennaio e febbraio", 145.55]), CHI_B), ("una formula", foglio(["gennaio", "=B1*2"]), CHI_B),
                           ("niente", {}, CHI_B), ("righe storte", {"fogli": [None, {"righe": [1, None, ["a"]]}], "tabella": "x", "righe": {}}, CHI_B)):
    ver(TI.non_suoi(letti(), a, chiesto) == "", f"si scrive: {perche}", TI.non_suoi(letti(), a, chiesto))
ver("81,40" in TI.non_suoi(letti(), {"file": "spese.xlsx", "che": "aggiungi", "righe": [{"Che cosa": "bolletta di gennaio", "Importo": "18,40"}]}, CHI_B), "anche in un foglio che c'e' gia'")
fine()
