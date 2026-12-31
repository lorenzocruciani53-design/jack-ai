"""«…e in fondo il totale?»: la riga che mancava, i nomi delle colonne, e i nomi con la nota accanto (app/totale_in_fondo.py, 1/1/2027). In fondo richieste intere con un'AI finta, compresa quella che in Jack Code
dice «ho aggiunto la funzione» senza aver scritto niente (app/file_di_code.py). Niente AI vere, niente rete. Nomi inventati."""
import openpyxl
from casa_finta import BASE, DOC, SC, fine, jack, pulita, ver

from app import totale_in_fondo as T

RIMBORSI = [["Anna Verdolini", "22/12/2026", 9.8], ["Luigi Verdolini", "07/12/2026", 15], ["Marta Verdolini", "03/12/2026", 23.4]]
CHIEDE = "Mi fai un foglio Excel sul desktop con chi è, la data della spesa e quanto gli devo ridare, e in fondo il totale?"


def dopo(righe, chiesto, come="fogli"):
    a = {"fogli": [{"nome": "x", "righe": righe}]} if come == "fogli" else {"tabella": righe}
    b, detto = T.nel_foglio(a, chiesto)
    return (b["fogli"][0]["righe"] if come == "fogli" else b["tabella"]), detto


for come in ("fogli", "tabella"):
    r, detto = dopo(RIMBORSI, CHIEDE, come)
    ver(r[0] == ["Nome", "Data", "Importo"] and r[-1] == ["Totale", "", "=SUM(C2:C4)"] and len(r) == 5 and "Totale" in detto, f"i nomi delle colonne e il totale ({come})", (r, detto))
CON = [["Negozio", "Importo"], ["Bottega", "12,50 €"], ["Ferramenta", "8,00 €"]]
for t in ("fammi un excel con le spese e in fondo il totale", "un foglio con le spese, col totale", "fammi un foglio delle spese con il totale", "metti il totale alla fine", "with the total at the bottom"):
    ver(dopo(CON, t)[0][-1] == ["Totale", "=SUM(B2:B3)"], f"il totale c'e': «{t}»", dopo(CON, t)[0])
for righe, t, perche in ((CON, "fammi un excel con le spese e dimmi quanto fa in tutto", "non l'ha chiesto nel foglio"), (CON, "fammi un excel con le spese, senza il totale in fondo", "non lo vuole"), ([*CON, ["Totale", "20,50 €"]], CHIEDE, "c'e' gia'"),
                         ([*CON, ["TOTALE COMPLESSIVO", 20.5]], CHIEDE, "c'e' gia', con un altro nome"), ([["Voce", "Entrate", "Uscite"], ["a", "1,00 €", "2,00 €"], ["b", "3,00 €", "4,00 €"]], CHIEDE, "due colonne di soldi"),
                         ([["Nome", "Telefono"], ["Anna", "333 5550111"], ["Ugo", "333 5550112"]], CHIEDE, "niente da sommare"), ([["Nome", "Anno"], ["Anna", 1990], ["Ugo", 1985]], CHIEDE, "gli anni non si sommano"),
                         (CON, "fammi un foglio col totale di ogni negozio", "il totale di ognuno"), ([["Voce", "Importo"], ["a", 1.5], ["b"]], CHIEDE, "righe lunghe diverse")):
    ver(dopo(righe, t)[0] == righe, f"resta com'e': {perche}", dopo(righe, t)[0])
for righe, t in (([["Anna", "sì"], ["Ugo", "no"], ["Rita", "sì"]], "un foglio con chi viene"), ([["Anna", 3], ["Ugo", 4], ["Rita", 5]], "un foglio coi posti"), ([["12/01/2027", "13/01/2027"], ["Anna", "Ugo"], ["Rita", "Bea"]], "i turni")):
    ver(T.coi_nomi({"tabella": righe}, t)["tabella"] == righe, "di una colonna non si capisce che cos'e': niente nomi inventati", T.coi_nomi({"tabella": righe}, t))

# ---- «Ivo Verdolini (modificato)»
ver(T.senza_note([{"Nome": "Ivo Verdolini (modificato)", "Metri": 5}, ["Ugo (nuovo)", 3]], "ivo verdolini passa a 5") == [{"Nome": "Ivo Verdolini", "Metri": 5}, ["Ugo", 3]], "la nota accanto al nome va via")
ver(T.senza_note([{"Modello": "Lampada (nuova)"}, {"Modello": "Vaso (rosso)"}, {"Modello": "(nuovo)"}], "la lampada (nuova) e il vaso") == [{"Modello": "Lampada (nuova)"}, {"Modello": "Vaso (rosso)"}, {"Modello": "(nuovo)"}], "se l'ha scritta lui, o non e' una nota, resta")

# ---- richieste intere
pulita()
(DOC / "Rimborsi").mkdir()
for i, (n, g, e) in enumerate((("Anna Verdolini", "22/12/2026", "9,80"), ("Luigi Verdolini", "07/12/2026", "15,00"), ("Marta Verdolini", "03/12/2026", "23,40"))):
    (DOC / "Rimborsi" / f"foglietto{i}.txt").write_text(f"{n}\nSpesa del {g}\nTotale {e} euro", encoding="utf-8")
risposta, volte = jack("Nella cartella Rimborsi, nei Documenti, ci sono i foglietti dei volontari. " + CHIEDE, [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Rimborsi"})],
                       [("crea_file", {"formato": "excel", "titolo": "Rimborsi dicembre", "fogli": [{"nome": "Rimborsi", "righe": RIMBORSI}]})], "Ho creato il foglio sul desktop, col totale di 48,20 euro.")
fatti = list(SC.glob("*.xlsx"))
righe = [[c.value for c in r] for r in openpyxl.load_workbook(fatti[0], data_only=True).active.iter_rows()] if fatti else []
ver(len(righe) == 5 and righe[0] == ["Nome", "Data", "Importo"] and righe[-1][0] == "Totale" and round(righe[-1][2] or 0, 2) == 48.2, "sul desktop il foglio ha i nomi e il totale gia' fatto", righe)

# ---- «Ho aggiunto la funzione», e niente era cambiato
qui = BASE / "noleggio"
qui.mkdir(exist_ok=True)
(qui / "noleggio.py").write_text("def elenco():\n    print('niente')\n\n\nelenco()\n", encoding="utf-8")
CHIEDO = "Nel programma del noleggio mi manca la parte di quando la roba torna indietro: vorrei scrivere python noleggio.py rientro"
LETTO, DICE = [("leggi_file", {"percorso": "noleggio.py"})], "Ho aggiunto la funzione di rientro nel programma di noleggio, con lo sconto e i controlli."
SCRIVE = [("modifica_file", {"percorso": "noleggio.py", "vecchio": "elenco()\n", "nuovo": "elenco()\nprint('rientro')\n"})]
risposta, volte = jack(CHIEDO, LETTO, DICE, [("scrivi_file", {"percorso": "noleggio.py", "contenuto": "def elenco():\n    print('niente')\n\n\nelenco()\nprint('rientro')\n"})], DICE, cartella=str(qui))
ver("rientro" in (qui / "noleggio.py").read_text(encoding="utf-8") and "nessuno strumento ha scritto niente" in str(volte[2][-1].get("content")), "rimandata a farlo davvero, e lo fa", (risposta, [str(v[-1].get("content"))[:200] for v in volte]))
ver("Non ho ancora cambiato" not in str(risposta), "la risposta adesso e' vera", risposta)
(qui / "noleggio.py").write_text("def elenco():\n    print('niente')\n\n\nelenco()\n", encoding="utf-8")
risposta, volte = jack(CHIEDO, LETTO, DICE, DICE, DICE, DICE, cartella=str(qui))
ver("Non ho ancora cambiato niente" in str(risposta), "se insiste senza farlo, all'utente si dice la verita'", risposta)
risposta, volte = jack("che cosa hai aggiunto prima in noleggio.py?", LETTO, "Ho aggiunto la funzione di rientro, prima.", cartella=str(qui))
ver("Non ho ancora" not in str(risposta) and len(volte) <= 3, "raccontare quello fatto prima va bene", (risposta, len(volte)))
risposta, volte = jack("come mai noleggio.py stampa niente?", LETTO, "Perché la funzione elenco stampa solo quella parola: non ho cambiato niente.", cartella=str(qui))
ver("Non ho ancora" not in str(risposta) and len(volte) <= 3, "una spiegazione non viene fermata", (risposta, len(volte)))
assert SCRIVE
fine()
