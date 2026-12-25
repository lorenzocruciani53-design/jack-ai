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

# ---- un mese che e' il nome di qualcuno (25/12/2026): «prepara a Marco un elenco dei rifugi aperti» cercava quelli aperti a marzo, e ne toglieva due su tre
for detto in ("Prepara a Marco un elenco dei rifugi aperti", "Manda a Marco i rifugi aperti", "Elenco per Maggio Paola dei rifugi aperti", "Fai la lista del gruppo di Agosto Verdolini",
              "Scrivi al signor Marzo quali sono aperti", "Scrivi a April quali rifugi sono aperti",
              "Avril mi ha chiesto i rifugi aperti", "Paola Maggio vuole i rifugi aperti", "Tell June which huts are open", "Julio quiere los refugios abiertos", "Non lo dico mai, ma vorrei i rifugi",
                      "You may choose the huts"):
    ver(G.periodo(detto) is None, f"nessun mese: «{detto}»", G.periodo(detto))
for detto, mese in (("Marco e Anna vanno a luglio", 7), ("A Maggio quali rifugi sono aperti?", 5), ("per marzo quali sono aperti", 3), ("em março", 3), ("im Juli", 7), ("Which huts are open in June?",
        6), ("Per Luglio quali sono aperti?", 7), ("in August Anna and I", 8), ("a inizio Luglio Paola e io andiamo", 7),
                    ("early May", 5), ("im Mai", 5), ("en mars", 3), ("Marzo: quali rifugi sono aperti?", 3), ("nel mese di Aprile", 4), ("a luglio con Marco Verdolini", 7)):
    ver((G.periodo(detto) or ((0, 0),))[0][0] == mese, f"questo e' un mese: «{detto}»", G.periodo(detto))
s = {}
G.aggiungi(s, "Prepara a Marco un elenco dei rifugi della Val Serena aperti", schede())
ver(len(s["gruppo_letto"]["si"]) == 4, "per Marco restano tutti e quattro quelli della valle", s)

# ---- quando e' aperto: quello che non si capisce non si dice, e «chiuso» solo quando e' sicuro
QUANDO = {"gennaio": ((1, 1), (1, 31)), "marzo": ((3, 1), (3, 31)), "maggio": ((5, 1), (5, 31)), "giugno": ((6, 1), (6, 30)), "inizio luglio": ((7, 1), (7, 10)), "agosto": ((8, 1), (8, 31)),
          "novembre": ((11, 1), (11, 30))}
for scritto, casi in (("da giugno a settembre; a maggio e ottobre solo nel weekend", {"agosto": "si", "maggio": "", "gennaio": "no"}), ("da fine giugno ai primi di ottobre", {"agosto": "si",
        "inizio luglio": "si", "giugno": "in parte", "gennaio": "no"}),
                      ("giugno/settembre", {"agosto": "", "gennaio": "no"}), ("luglio/agosto", {"agosto": "si", "giugno": "no"}), ("da Pasqua a novembre", {"agosto": "si", "marzo": "in parte",
                              "gennaio": "no"}), ("da metà giugno a metà settembre", {"agosto": "si", "giugno": "in parte", "gennaio": "no"}),
                      ("tutto l'anno tranne novembre", {"novembre": "no", "agosto": "si"}), ("tutto l'anno escluso dal 10 al 30 novembre", {"novembre": "in parte", "agosto": "si"}),
                              ("dal 10 giugno a fine settembre", {"agosto": "si", "gennaio": "no"}), ("20/06 - 20/09", {"agosto": "si", "gennaio": "no"}),
                      ("dal 5 dicembre al 5 aprile", {"gennaio": "si", "agosto": "no"}), ("da dicembre a marzo e da giugno a settembre", {"gennaio": "si", "agosto": "si", "novembre": "no"}),
                              ("da aprile a ottobre, chiuso il martedì", {"agosto": "si", "gennaio": "no"}),
                      ("dal 20 giugno 2027 al 20 settembre 2027, tutti i giorni dalle 8.00 alle 22.00", {"agosto": "si", "gennaio": "no"}), ("May - September", {"agosto": "si", "gennaio": "no"}),
                              ("von Mai bis Oktober", {"agosto": "si", "gennaio": "no"}), ("mi-juin à mi-septembre", {"agosto": "si", "gennaio": "no"}),
                      ("de março a outubro", {"agosto": "si", "gennaio": "no"}), ("de junio a septiembre", {"agosto": "si", "gennaio": "no"}), ("chiuso per lavori", {"agosto": "no"}),
                              ("chiuso ad agosto", {"agosto": "no", "maggio": ""}), ("chiuso per lavori fino a settembre 2028", {"agosto": ""}),
                      ("chiuso il lunedì", {"agosto": ""}), ("da giugno", {"agosto": "", "gennaio": ""}), ("giu-set", {"agosto": "", "gennaio": ""}), ("estate", {"agosto": "", "gennaio": ""}),
                              ("da giugno a settembre per i soci", {"gennaio": ""}), ("prossima apertura: giugno 2028", {"agosto": ""}),
                      ("aperto da giugno a settembre, non chiude mai", {"gennaio": ""}), ("a richiesta da novembre a marzo", {"gennaio": "", "agosto": "no"})):
    ver(all(G._quando_aperto((*QUANDO[q], q), scritto) == c for q, c in casi.items()), f"«{scritto}»", {q: G._quando_aperto((*QUANDO[q], q), scritto) for q in casi})
for riga, atteso in (("Deposito bici al chiuso", ""), ("Sauna chiusa per lavori", ""), ("La strada è chiusa da novembre ad aprile", ""), ("Il ristorante è chiuso il lunedì", ""),
                     ("Apertura piscina: da giugno a settembre", ""), ("Prenotazioni chiuse", ""), ("Chiuso per lavori", "no"), ("Il rifugio è chiuso per lavori.", "no"),
                     ("Corno Storto è chiuso per lavori", "no"), ("The hut is closed for maintenance", "no"), ("Chiusura | agosto", "no"), ("Aperto da giugno a settembre", "si")):
    a = G._apertura(["Rifugio Corno Storto", riga], "Rifugio Corno Storto")
    ver((G._quando_aperto((*QUANDO["agosto"], ""), a) if a else "") == atteso, f"«{riga}»: {atteso or 'non parla del rifugio'}", a)


# ---- il nome in una casella con altri, in mezzo a una frase, o fra i dintorni
def rifugi(**d):
    return {f"Rifugio {n}": [f"Rifugio {n}", *r] for n, r in d.items()}


APRE, VALLE = "Apertura | da giugno a settembre", "Fammi un file con i rifugi della Val Serena aperti ad agosto"
for nome, pagine, si, no, forse in (
        ("con un altro nome nella casella", rifugi(Corno=["Zona | Passo Lungo, Val Serena", APRE], Lago=["Zona | Val Bruna e Val Serena", APRE], Pian=["Val Serena. Si arriva a piedi.", APRE],
                                                   Gigli=["Zona | Val Bruna", APRE]), "Corno Lago Pian", "Gigli", ""),
        ("come arrivare e dintorni", rifugi(Corno=["Zona | Val Serena", APRE], Lago=["Zona | Val Serena", APRE], Gigli=["Zona | Val Bruna", "Come arrivare | Val Serena, Passo Lungo", APRE],
                                            Bocca=["Val Bruna, vicino alla Val Serena.", APRE]), "Corno Lago", "Bocca Gigli", ""),
        ("in mezzo a una frase", rifugi(Corno=["Zona | Val Serena", APRE], Lago=["Zona | Val Serena", APRE], Gigli=["Si trova nella splendida Val Serena, a due passi dal lago.", APRE],
                                        Bocca=["Zona | Val Bruna", APRE]), "Corno Lago", "Bocca", "Gigli"),
        ("nella casella ma con altre parole: non si sa", rifugi(Corno=["Zona | Val Serena", APRE], Lago=["Zona | Passo Lungo (Val Serena)", APRE], Gigli=["Zona | alta Val Serena", APRE],
                Bocca=["Zona | Val Bruna", "Panorama su tutta la Val Serena.", APRE]),
         "Corno Lago", "Bocca", "Gigli"),
        ("la sauna e il deposito non chiudono il rifugio", rifugi(Corno=["Zona | Val Serena", "Deposito bici al chiuso"], Lago=["Zona | Val Serena", "Sauna chiusa per lavori"],
                Pian=["Zona | Val Serena", APRE], Gigli=["Zona | Val Bruna", APRE]), "Pian", "Gigli", "Corno Lago"),
        ("weekend, giugno/settembre, tranne agosto", rifugi(Corno=["Zona | Val Serena", "Apertura | da giugno a settembre; a maggio e ottobre solo nel weekend"], Lago=["Zona | Val Serena",
                "Apertura | giugno/settembre"], Pian=["Zona | Val Serena", "Apertura | tutto l'anno tranne agosto"],
                                                           Gigli=["Zona | Val Bruna", APRE]), "Corno", "Gigli Pian", "Lago")):
    s = {}
    n, g = G.aggiungi(s, VALLE, pagine), s.get("gruppo_letto") or {"si": [], "no": {}}
    ver([" ".join(sorted(x.replace("Rifugio ", "") for x in l)) for l in (g["si"], g["no"], g.get("forse", []))] == [si, no, forse], nome, (g, n))
    ver(("Gli altri no." in n) != ("guarda tu se e' li'" in n), "«Gli altri no» solo quando e' vero", n)
for nome, chiesto, si, no, scritte, atteso in (
        ("«Alpe Nera» non e' «Alpe»", VALLE, "Alpe Nera,Bosco,Corno", "Alpe", "- Rifugio Alpe Nera,- Rifugio Bosco,- Rifugio Corno", ""), ("e se c'e' anche «Alpe» si vede", VALLE,
                "Alpe Nera,Bosco,Corno", "Alpe", "- Alpe Nera,- Bosco,- Corno,- Alpe", "non c'entrano «Rifugio Alpe» "),
        ("una nota sulla riga non lo toglie dall'elenco", VALLE, "Corno,Lago,Pian", "Vetta", "| Corno | 63 € | non accetta carte |,| Lago | 58 € | chiuso il lunedì |,| Pian | 51 € |", ""),
                ("raccontare l'escluso va bene", VALLE, "Corno,Lago,Pian", "Vetta", "Corno,Lago,Pian,Vetta: un'altra valle; escluso", ""),
        ("i due piu' economici", "Fammi un file coi due rifugi più economici della Val Serena", "Corno,Lago,Pian", "Vetta", "Lago,Pian", ""), ("sopra i 2000 metri", VALLE + " sopra i 2000 metri",
                "Corno,Lago,Pian", "Vetta", "Corno,Lago", ""),
        ("ma uno di un'altra valle si vede", VALLE + " sopra i 2000 metri", "Corno,Lago,Pian", "Vetta", "Corno,Lago,Vetta", "non c'entrano «Rifugio Vetta»"), ("ne manca uno", VALLE, "Corno,Lago,Pian",
                "Vetta", "Corno,Lago", "manca «Rifugio Pian»")):
    r = G._sbagliati({"gruppo_letto": {"si": [f"Rifugio {x}" for x in si.split(",")], "no": {f"Rifugio {no}": "non e' di «Val Serena»"}}}, scritte.split(","), chiesto)
    ver(atteso in r if atteso else r == "", nome, r)

t0 = time.time()
for x in ("da giugno a " * 4000, "20/06 - " * 6000, "chiuso il lunedì e " * 3000, "tutto l'anno tranne " * 2500, "dal 10 al 20 agosto e " * 2500, "Val Serena, Val Bruna, " * 2500,
          "il rifugio e la malga " * 2500):
    G._quando_aperto(((7, 1), (7, 31), ""), x), G._apertura([x[:399]] * 300, "Rifugio Corno"), G.periodo(x), G._dove_sta("val serena", x.lower()[:20000])
ver(time.time() - t0 < 6, "anche i periodi con testi enormi", f"{time.time() - t0:.1f} s")
t0 = time.time()
for x in ("Val Serena " * 5000, "a | " * 15000, "1 " * 30000, "dal 5 giugno al 25 settembre " * 2000, "luglio " * 8000, "A" * 50000, "Aa " * 15000):
    G.aggiungi({}, x[:50000], {f"Scheda {i}": [x[:400]] * 60 for i in range(12)}), G.con_le_colonne([x[:50000]]), G.nella_risposta({"gruppo_letto": {"si": ["Uno Due", "Tre"], "no": {"Quattro": "x"}}}, x, x)
ver(time.time() - t0 < 6, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")

print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
