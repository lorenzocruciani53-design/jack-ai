"""Fra le schede lette in fila, quali sono quelle che ha chiesto lui; e quale colonna vale nel periodo che ha detto (25/12/2026)."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import del_gruppo as G, per_ognuno as O  # noqa: E402

esiti = []


def ver(c, n, extra=""):
    esiti.append(bool(c))
    print("OK  " if c else "FAIL", n, "" if c else str(extra)[:900])


CHIESTO = ("A inizio luglio vogliamo farci a piedi il giro della Val Serena, dormendo nei rifugi. Guarda su altaquota-verdolini.test e fammi un file sul desktop con i rifugi di quella valle: per ognuno a che "
           "altezza sta, quanto costa la mezza pensione nei giorni che ci andiamo noi e il telefono. Quelli che a luglio non sono aperti lasciali fuori.")
DATI = {"Bocca di Lupo": ("Val Bruna", "dal 5 giugno al 25 settembre", 50, 57), "Campo dei Gigli": ("Val Serenella", "dal 1 giugno al 30 settembre", 46, 51), "Corno Storto": ("Val Serena", "dal 19 giugno al 12 settembre", 55, 63),
        "Lago Sghembo": ("Val Serena", "dal 12 giugno al 26 settembre", 52, 58), "Malga Pierina": ("Val Serena", "dal 5 dicembre al 5 aprile", 60, 60), "Pian Ciliegio": ("Val Serena", "tutto l'anno", 45, 51),
        "Vetta Quieta": ("Val Serenella", "dal 19 giugno al 12 settembre", 54, 61)}


def schede(dati=None):
    return {f"Rifugio {n}": [f"Rifugio {n}", f"{v}. Si arriva a piedi" + (", anche dalla Val Serena." if n == "Bocca di Lupo" else "."), f"Apertura | {a}", "Prezzi a persona", "| Bassa stagione | Alta stagione", f"Solo pernottamento | {b - 20} € | {c - 20} €",
                             f"Mezza pensione | {b} € | {c} €", "Alta stagione: luglio e agosto. Bassa stagione: tutti gli altri mesi di apertura."] for n, (v, a, b, c) in (dati or DATI).items()}


r = G.con_le_colonne(schede()["Rifugio Corno Storto"])
ver("Mezza pensione | 55 € (Bassa stagione) | 63 € (Alta stagione)" in r and "| Bassa stagione | Alta stagione" in r and "Apertura | dal 19 giugno al 12 settembre" in r, "accanto a ogni prezzo c'e' di che stagione e'", r)
ver(G.con_le_colonne(["Taglia | S | M", "Prezzo | 10 € | 12 €", "Quota | 1.780 metri", "Tel | 333"]) == ["Taglia | S | M", "Prezzo | 10 € (S) | 12 € (M)", "Quota | 1.780 metri", "Tel | 333"], "anche con la prima casella piena; le righe di due caselle no",
    G.con_le_colonne(["Taglia | S | M", "Prezzo | 10 € | 12 €", "Quota | 1.780 metri", "Tel | 333"]))
insieme = O._insieme([(n, "", rr) for n, rr in schede().items()], "")
ver("63 € (Alta stagione)" in insieme.split("(Scritto uguale")[0], "nel giro delle schede le intestazioni non si perdono", insieme[:600])

s = {}
n = G.aggiungi(s, CHIESTO, schede())
ver("«Val Serena» ce ne sono 4 su 7: Rifugio Corno Storto, Rifugio Lago Sghembo, Rifugio Malga Pierina, Rifugio Pian Ciliegio" in n, "Val Serena non e' Val Serenella, e «dalla Val Serena si arriva» non conta", n)
ver("Per inizio luglio vale la colonna «Alta stagione»" in n, "la colonna del periodo che ha detto lui", n)
ver("NON sono aperti, o solo in parte: Rifugio Malga Pierina («dal 5 dicembre al 5 aprile»)" in n and "Mettendo insieme: Rifugio Corno Storto, Rifugio Lago Sghembo, Rifugio Pian Ciliegio." in n, "quelli chiusi, e i giusti messi insieme", n)
ver(s["gruppo_letto"]["si"] == ["Rifugio Corno Storto", "Rifugio Lago Sghembo", "Rifugio Pian Ciliegio"], "e se lo ricorda", s)

for detto, giusta in (("a settembre", "Bassa stagione"), ("ad agosto", "Alta stagione"), ("dal 3 al 10 luglio 2027", "Alta stagione"), ("early July", "Alta stagione"), ("im Juli", "Alta stagione"), ("en juillet", "Alta stagione"), ("a fine giugno", "Bassa stagione"), ("quando capita", ""), ("a luglio o a settembre", "")):
    q = G.periodo(f"Quanto costa la mezza pensione {detto}?")
    c = G.quale_colonna(q, schede()) if q else ""
    ver((f"«{giusta}»" in c) if giusta else c == "", f"«{detto}»: {giusta or 'non si sa'}", (q, c))
ver("«Luglio e agosto»" in G.quale_colonna(G.periodo("a luglio"), {"a": ["| Giugno e settembre | Luglio e agosto", "Camera | 50 € | 70 €"]}), "le colonne che si chiamano come i mesi")
ver("«Dal 15 giugno al 15 settembre»" in G.quale_colonna(G.periodo("il 3 agosto"), {"a": ["| Dal 15 giugno al 15 settembre | Dal 16 settembre al 14 giugno", "Camera | 70 € | 50 €"]}), "e quelle che passano per capodanno", G.quale_colonna(G.periodo("il 3 agosto"), {"a": ["| Dal 15 giugno al 15 settembre | Dal 16 settembre al 14 giugno", "Camera | 70 € | 50 €"]}))
for detto in ("You may choose, mars is a planet", "Prenota a nome Marzo Verdi", "", None):
    ver(G.periodo(detto) is None or detto and "Marzo" in detto, f"nessun periodo: {detto!r}", G.periodo(detto))

# ---- quello che scrive
def tabella(*nomi):
    return {"testo": "Rifugi\n\n| Rifugio | Mezza pensione |\n|---|---|\n" + "\n".join(f"| Rifugio {x} | 60 € |" for x in nomi)}


r = G.nel_file(s, tabella("Corno Storto", "Lago Sghembo", "Vetta Quieta"), CHIESTO)
ver(r.startswith("NON SCRITTO") and "«Rifugio Vetta Quieta» (non e' di «Val Serena»)" in r and "manca «Rifugio Pian Ciliegio»" in r, "uno di un'altra valle, e uno che manca: non si scrive", r)
ver(G.nel_file(s, tabella("Corno Storto", "Vetta Quieta"), CHIESTO) == "", "una volta sola")
s.pop("gruppo_detto")
ver(G.nel_file(s, tabella("Corno Storto", "Lago Sghembo", "Pian Ciliegio"), CHIESTO) == "", "quelli giusti si scrivono", G.nel_file(s, tabella("Corno Storto", "Lago Sghembo", "Pian Ciliegio"), CHIESTO))
ver(G.nel_file(s, {"testo": "Corno Storto 2.310 m\nLago Sghembo 2.075 m\nPian Ciliegio 1.500 m\nMalga Pierina: chiusa a luglio, esclusa"}, CHIESTO) == "", "raccontare chi si e' lasciato fuori va bene")
ver("Rifugio Vetta Quieta" in G.nella_risposta(s, "Ecco:\n- Corno Storto\n- Lago Sghembo\n- Pian Ciliegio\n- Vetta Quieta", CHIESTO) and G.nella_risposta(s, "Ho scritto il file con tre rifugi. Vetta Quieta e Corno Storto sono belli.", CHIESTO) == "", "e nella risposta, solo negli elenchi")
ver(G.nella_risposta(s, "- Corno Storto\n- Vetta Quieta", CHIESTO.replace("fammi un file", "dimmi quale costa meno, e fammi un file")) == "", "se ne vuole uno solo non si conta chi manca")

# ---- un nome detto per caso non decide niente
p = {"Parcheggio Cometa": ["Parcheggio Cometa", "A Sabaudia, vicino al terminal", "Prezzo | 7 €"], "Parcheggio Girandola": ["Parcheggio Girandola", "Navetta gratis", "Prezzo | 8 €"], "Parcheggio Quadrifoglio": ["Parcheggio Quadrifoglio", "Custodito", "Prezzo | 5 €"]}
s = {}
n = G.aggiungi(s, "Abito a Sabaudia. Confronta i parcheggi e scrivi un file.", p)
ver("gruppo_letto" not in s, "«abito a Sabaudia» non toglie gli altri dal file", s)
ver(G.aggiungi({}, "Confronta i parcheggi e dimmi quale conviene", p) == "" and G.aggiungi({}, CHIESTO, dict(list(schede().items())[:2])) == "", "se non c'e' niente da dire sta zitto", G.aggiungi({}, "Confronta i parcheggi e dimmi quale conviene", p))
ver(G.nel_file({}, tabella("Corno Storto"), CHIESTO) == G.nella_risposta({}, "- a", "") == "", "senza schede lette non dice niente")

t0 = time.time()
for x in ("Val Serena " * 5000, "a | " * 15000, "1 " * 30000, "dal 5 giugno al 25 settembre " * 2000, "luglio " * 8000, "A" * 50000, "Aa " * 15000):
    G.aggiungi({}, x[:50000], {f"Scheda {i}": [x[:400]] * 60 for i in range(12)}), G.con_le_colonne([x[:50000]]), G.nella_risposta({"gruppo_letto": {"si": ["Uno Due", "Tre"], "no": {"Quattro": "x"}}}, x, x)
ver(time.time() - t0 < 6, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")

print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
