"""«La piega 22 euro e il taglio uomo 19», e l'AI scriveva 22 sulla riga «Barba» (app/numero_detto.py, 26/12/2026).

File veri in una casa finta, AI finta che rifa' lo sbaglio di quella vera. Nomi e prezzi inventati."""
import time

from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

from openpyxl import Workbook, load_workbook

from app import numero_detto as N

CHIESTO = "da gennaio la piega la faccio pagare 22 euro e il taglio uomo 19. aggiornami il listino.xlsx, sta nei documenti, gli altri prezzi restano quelli"
VOCI = [("Taglio donna", 28), ("Taglio uomo", 17), ("Taglio bambino", 14), ("Piega", 20), ("Taglio e piega", 44), ("Colore", 48), ("Colore e piega", 62), ("Meches", 65), ("Barba", 10)]
GIUSTO = {**dict(VOCI), "Piega": 22, "Taglio uomo": 19}


def prepara(voci=VOCI, teste=("Servizio", "Prezzo", "Con la tessera"), nome="listino.xlsx", sopra=()):
    pulita()
    w = Workbook()
    w.active.title = "Servizi"
    for r in sopra:
        w.active.append(r)
    w.active.append(list(teste))
    for i, (v, p) in enumerate(voci, len(sopra) + 2):
        w.active.append([v, p, f"=B{i}*0.9"][:len(teste)])
    p2 = w.create_sheet("Prodotti")
    for r in (["Prodotto", "Prezzo", "Pezzi"], ["Shampoo delicato", 9.5, 14], ["Spray per la piega", 12, 6], ["Cera da uomo", 8, 9]):
        p2.append(r)
    w.save(DOC / nome)


def prezzi(nome="listino.xlsx"):
    return {r[0].value: r[1].value for r in load_workbook(DOC / nome)["Servizi"].iter_rows(min_row=2) if r[0].value not in (None, "Servizio")}


def scrivi(quale, valore, **altro):
    return [("pc_foglio", {"file": "Documenti/listino.xlsx", "che": "scrivi", "quale": quale, "colonna": "Prezzo", "valore": valore, **altro})]


LEGGE = [("pc_file_leggi", {"azione": "leggi", "file": "Documenti/listino.xlsx"})]
# ---- 1. come nella prova con l'AI vera
prepara()
r, v = jack(CHIESTO, LEGGE, scrivi("Barba", "22,00 €") + scrivi("Taglio uomo", "19,00 €"), "Ho aggiornato il listino: la piega ora costa 22 euro e il taglio uomo 19.")
detti = [str(m["content"]) for m in v[-1] if m["role"] == "tool"]
ver(any(d.startswith("NON CAMBIATO: 22") and "«Piega»" in d and "«Barba»" in d for d in detti), "il 22 non va sulla barba", detti)
ver(prezzi() == GIUSTO, "e il listino finisce giusto, anche se l'AI non rifa' niente", prezzi())
# ---- 2. senza averlo letto prima
prepara()
r, v = jack(CHIESTO, scrivi("Barba", 22), scrivi("Taglio uomo", 19), "Fatto.")
ver(prezzi() == GIUSTO, "lo stesso se il foglio non l'aveva letto", prezzi())
# ---- 3. scambiati, e tutti in una chiamata
prepara()
r, v = jack(CHIESTO, [("pc_foglio", {"file": "Documenti/listino.xlsx", "che": "compila", "righe": [{"Servizio": "Piega", "Prezzo": 19}, {"Servizio": "Taglio uomo", "Prezzo": 22}]})], "Fatto.")
ver(prezzi() == GIUSTO, "i due numeri scambiati", prezzi())
# ---- 4. chi fa bene non viene fermato
prepara()
r, v = jack(CHIESTO, [("pc_foglio", {"file": "Documenti/listino.xlsx", "che": "compila", "righe": [{"Servizio": "Piega", "Prezzo": 22}, {"Servizio": "Taglio uomo", "Prezzo": 19}]})], "Ho messo la piega a 22 euro e il taglio uomo a 19.")
ver(prezzi() == GIUSTO and len(v) == 2 and "Attenzione" not in r["reply"], "giusto alla prima: due domande e niente altro", (len(v), r["reply"]))
# ---- 5. uno scritto e uno dimenticato
prepara()
r, v = jack(CHIESTO, scrivi("Taglio uomo", 19), "Ho aggiornato i due prezzi.")
ver(prezzi() == GIUSTO, "la piega dimenticata: se ne accorge prima di rispondere", (prezzi(), r["reply"]))
prepara()
r, v = jack(CHIESTO, scrivi("Taglio uomo", 19), "Il taglio uomo adesso è a 19. La piega non l'ho cambiata: nel foglio ce ne sono tre.")
ver(prezzi() == GIUSTO, "«ce ne sono tre», e di Piega ce n'è una: la mette a posto l'app (caselle_dette.py)", (prezzi(), len(v)))
prepara()
r, v = jack(CHIESTO, scrivi("Taglio uomo", 19), "Il taglio uomo adesso è a 19. Di pieghe nel foglio ce ne sono tre: cambio solo «Piega», o anche le altre due?")
ver(prezzi()["Piega"] == 20 and len(v) == 2, "se invece lo chiede, aspetta l'utente", (prezzi(), len(v)))
# ---- 6. la barba non l'ha nominata nessuno: non passa nemmeno se insiste. Se l'ha nominata, sì
prepara()
r, v = jack(CHIESTO, LEGGE, scrivi("Barba", 22), scrivi("Barba", 22), "Fatto.")
ver(prezzi() == GIUSTO, "la barba non l'ha nominata nessuno: insistere non basta", prezzi())
prepara()
r, v = jack(CHIESTO + " E la barba uguale alla piega.", LEGGE, scrivi("Barba", 22), scrivi("Piega", 22) + scrivi("Taglio uomo", 19), "Fatto.")
ver(prezzi() == {**GIUSTO, "Barba": 22}, "«la barba uguale alla piega»: passa", prezzi())
# ---- 7. persone, e un titolo sopra alla tabella
prepara([("Rossi Mario", 0), ("Bianchi Anna", 0), ("Verdi Ugo", 0)], ("Socio", "Quota"), "quote.xlsx", (["Quote 2027", None], []))
D = "Segna in quote.xlsx, nei documenti, che Rossi ha versato 50 euro e Bianchi 30."
r, v = jack(D, [("pc_foglio", {"file": "Documenti/quote.xlsx", "che": "scrivi", "quale": "Verdi", "colonna": "Quota", "valore": 50})], "Segnato.")
q = {r[0].value: r[1].value for r in load_workbook(DOC / "quote.xlsx")["Servizi"].iter_rows(min_row=4)}
ver(q == {"Rossi Mario": 50, "Bianchi Anna": 30, "Verdi Ugo": 0}, "i soci detti col solo cognome", q)

# ---- 8. sul PC: la riga che si chiama «Piega» e basta non si confonde con «Taglio e piega»; fra «Rossi» e «Rossi Mario» invece si chiede
prepara()
r, v = jack(CHIESTO, scrivi("Piega", 22) + scrivi("Taglio uomo", 19), "Fatto: piega 22, taglio uomo 19.")
ver(prezzi() == GIUSTO and len(v) == 2, "«Piega» basta a dire quale", (prezzi(), [str(m["content"])[:200] for m in v[-1] if m["role"] == "tool"]))
prepara([("Rossi", 1), ("Rossi Mario", 2), ("Bianchi", 3)], ("Socio", "Quota"))
r, v = jack("nel listino.xlsx, nei documenti, metti 50 a Rossi", [("pc_foglio", {"file": "Documenti/listino.xlsx", "che": "scrivi", "quale": "Rossi", "colonna": "Quota", "valore": 50})], "Quale Rossi?")
ver(prezzi()["Rossi"] == 1 and prezzi()["Rossi Mario"] == 2, "«Rossi» e «Rossi Mario»: non sceglie da solo", prezzi())

# ---- le regole
RIGHE = [[v, str(p), ""] for v, p in VOCI]
nomi = lambda cc: {RIGHE[n][0]: v for n, _k, v in cc}  # noqa: E731
for detto, voglio in ((CHIESTO, {"Piega": 22, "Taglio uomo": 19}), ("la piega ventidue euro e il taglio uomo diciannove", {"Piega": 22, "Taglio uomo": 19}), ("22 euro la piega e 19 il taglio uomo", {"Piega": 22, "Taglio uomo": 19}), ("Barba 12, colore 50,50, meches 70", {"Barba": 12, "Colore": 50.5, "Meches": 70}),
                      ("porta la piega da 20 a 22 euro", {"Piega": 22}), ("Taglio e piega a 46", {"Taglio e piega": 46}), ("dal 9 gennaio la barba 12 euro", {"Barba": 12}), ("La barba costa 12.\nIl colore 50.", {"Barba": 12, "Colore": 50}),
                      # nel dubbio niente
                      ("piega e taglio uomo a 19", {}), ("alza la piega di 2 euro", {}), ("la piega 22 euro, 18 con la tessera", {}), ("alza tutto del 10%", {}), ("aumenta la piega del 5 per cento", {}), ("il taglio a 20", {}), ("la barba alle 16", {}), ("togli la barba, riga 10", {}),
                      ("la piega era 22 e il taglio uomo 19, lascia così", {}), ("la piega 22 euro e anche la barba", {}), ("la piega 22. Anzi la piega 24.", {}), ("quanto costa la barba?", {}), ("la barba dura 20 minuti", {}), ("", {}), (None, {}), ("la barba 2027", {})):
    ver(nomi(N.coppie(detto, RIGHE)) == voglio, f"«{str(detto)[:52]}»: {voglio or 'niente'}", nomi(N.coppie(detto, RIGHE)))
ver(N.coppie("la piega 22", RIGHE + [["Piega", "30", ""]]) == [], "due righe che si chiamano Piega: non si sceglie")
LETTO = "«Documenti/listino.xlsx»\n[Foglio: Servizi]\nServizio | Prezzo | Tessera\n" + "\n".join(f"{v} | {p} | (vuota)" for v, p in VOCI) + "\n\n(Dall'app: questo foglio si cambia…)"
S = {"letti_pc": [LETTO]}
A = {"azione": "foglio", "file": ["Documenti/listino.xlsx"], "che": "compila"}
for righe, detto, voglio, perche in (([{"Servizio": "Barba", "Prezzo": 22}], CHIESTO, True, "di un altro"), ([{"Servizio": "Barba", "Prezzo": 12}], CHIESTO, False, "un numero che non ha legato a nessuno"), ([{"Servizio": "Piega", "Prezzo": "22,00 €"}], CHIESTO, False, "il suo"),
                                     ([{"Servizio": "Barba", "Prezzo": 22}], "la piega 22 euro. Lo stesso prezzo per la barba.", False, "la barba l'ha nominata"), ([{"Servizio": "Barba", "Prezzo": 22}], "aggiorna il listino", False, "numeri non detti")):
    no = N.fermo({**S}, {**A, "righe": righe}, detto)
    ver(bool(no) == voglio, f"compila: {perche}", no)
for strano in (None, 3, "x", [], {"righe": "[["}, {"righe": [None, 4, {"a": None}]}, {"righe": [{"Servizio": ["Barba"], "Prezzo": 22}]}):
    N.fermo({**S}, {**A, **strano} if isinstance(strano, dict) else {**A, "righe": strano}, CHIESTO)
N.serve({}, {}, None), N.fermo({}, {}, None), N.manca({}, None, None), N.segna({}, {}, None, "x"), N.fogli(None), N.fogli("[Foglio: ]\n | \n"), N.manca({"foglio_adesso": {"a": ({}, "x")}}, "Fatto", CHIESTO)
t0 = time.time()
GROSSO = "«Documenti/listino.xlsx»\n[Foglio: A]\nNome | Prezzo\n" + "\n".join(f"Voce numero {i} | {i}" for i in range(6000))
N.fermo({"letti_pc": [GROSSO] * 20}, {**A, "righe": [{"Nome": f"Voce numero {i}", "Prezzo": 22} for i in range(200)]}, "la voce numero 7 a 22 euro, " * 140), N.coppie("piega " * 900, RIGHE), N.coppie("9" * 4000, RIGHE), N.coppie("Barba 1.234 " * 400, RIGHE)
N._lo_dice("non " * 5000, "Piega"), N.fogli("a | b\n" * 60_000)
ver(time.time() - t0 < 4, "svelta coi fogli grandi", f"{time.time() - t0:.1f} s")
fine()
