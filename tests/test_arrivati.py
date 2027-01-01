"""«Sono arrivati 24 pezzi, aggiornami la giacenza»: ce n'erano 17, e ci va 41 (app/arrivati.py, 1/1/2027).

File veri in una casa finta, AI finta che rifa' lo sbaglio di quella vera. Nomi e numeri inventati."""
from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

from openpyxl import Workbook, load_workbook

from app import arrivati as A

# ---- 1. che cosa e' arrivato e che cosa e' uscito
CORRIERE = "È arrivato il corriere con la merce: 24 pezzi del CT-118, 40 del CT-205, 12 del CT-305 e 6 del CT-350. Aggiornami le giacenze nel programma della cartoleria, l'ho lasciato aperto."
soli = lambda t: [(v, q) for v, q, _p in A.mosse(t)]  # noqa: E731
for detto, aspetta in ((CORRIERE, [(1, 24), (1, 40), (1, 12), (1, 6)]), ("Ho venduto 3 gomme e due colle stick, scala le giacenze", [(-1, 3), (-1, 2)]), ("24 quaderni arrivati, 3 penne vendute", [(1, 24), (-1, 3)]),
                       ("Ieri sono arrivati 24 quaderni, oggi ne ho venduti 3", [(1, 24), (-1, 3)]), ("Mi hanno consegnato 2,5 kg di farina", [(1, 2.5)]), ("Aggiungi 10 pezzi alla giacenza della colla", [(1, 10)]), ("We received 24 notebooks and sold 3 pens", [(1, 24), (-1, 3)]),
                       ("Se ne sono rotte 2, di tazzine", [(-1, 2)]), ("Abbiamo usato 4 rotoli di carta", [(-1, 4)])):
    ver(soli(detto) == aspetta, f"si capisce: {detto[:60]}", soli(detto))
for detto in ("Di quaderni adesso sono 24, aggiorna la giacenza", "Ho contato i quaderni: sono 24", "Sono arrivati i quaderni: in tutto sono 24", "Ho venduto delle penne, ne restano 24", "Metti la giacenza dei quaderni a 24", "La piega passa a 22 euro",
              "Il corriere è arrivato alle 15", "Arriva il 24 gennaio", "È arrivata la bolletta: 24 euro", "Dopo la consegna la giacenza è 24", "Ho fatto l'inventario, quaderni 24", "Sono arrivati, adesso ne abbiamo 24", "Ci sono rimasti 24 quaderni", ""):
    ver(not A.mosse(detto), f"non è arrivato niente: {detto}", A.mosse(detto))

# ---- 2. dentro a un programma
def scheda(campo, dentro, altre=()):  # noqa: E302
    return {"pc_id": "", "elenchi_pc": {("schermo", "", ""): {4: ("campo di testo", campo, dentro), 9: ("pulsante", "Salva", ""), **{20 + i: ("testo", x, "") for i, x in enumerate(altre)}}}}


def scrive(s, testo, detto=CORRIERE, campo="Giacenza"):
    return A.campo(s, "pc_scrivi_testo", {"numero": 4, "nome": campo, "testo": testo}, detto)


forma = A.elenco_visto._campo_scelto(scheda("Giacenza", "17"), "pc_scrivi_testo", A.elenco_visto._elenco(scheda("Giacenza", "17"), "pc_scrivi_testo", {}), {"numero": 4, "nome": "Giacenza"})
ver(forma[1:] == ("Giacenza", "17"), "il campo e quello che contiene", forma)
s = scheda("Giacenza", "17")
no = scrive(s, "24")
ver(no.startswith("NON SCRITTO") and "17 + 24 = 41" in no and "Scrivi 41" in no and "rifai questa stessa chiamata" in no, "24 al posto di 17: si ferma e dice 41", no)
ver(not scrive(s, "24"), "se insiste passa: l'utente può aver detto che in tutto sono 24")
ver(not scrive(scheda("Giacenza", "17"), "41"), "41 va bene subito")
ver("8 + 40 = 48" in scrive(scheda("Quantità", "8"), "40", campo="Quantità"), "anche se la casella si chiama «Quantità»")
ver("12 - 3 = 9" in scrive(scheda("Giacenza", "12"), "3", "Ho venduto 3 gomme, aggiorna la giacenza"), "venduti: si tolgono")
ver("sono piu' di quelli che ci sono" in scrive(scheda("Giacenza", "2"), "3", "Ho venduto 3 gomme, aggiorna la giacenza"), "venduti più di quelli che c'erano: lo si dice")
for campo, dentro, testo, altre, perche in (("Scorta minima", "25", "24", (), "la scorta minima non c'entra"), ("Quantità arrivata", "17", "24", (), "lì ci va proprio quella arrivata"), ("Quantità", "17", "24", ("Causale del carico",), "è un carico di merce"),
                                            ("Quantità", "1", "24", (), "il modulo nuovo parte da 1"), ("Quantità", "", "24", (), "vuota"), ("Giacenza", "24", "24", (), "c'è già 24"), ("Prezzo", "17", "24", (), "un prezzo"), ("Giacenza", "12", "24", (), "12 + 12 dell'altro articolo fa 24")):
    ver(not scrive(scheda(campo, dentro, altre), testo, campo=campo), f"non si ferma: {perche}", scrive(scheda(campo, dentro, altre), testo, campo=campo))
ver(not scrive(scheda("Giacenza", "17"), "24", "Di quaderni ne ho contati 24, correggi la giacenza"), "contati: 24 è il numero giusto")

# ---- 3. dentro a un foglio
VOCI = [("CT-118", "Quaderno a righe", 17, 25), ("CT-205", "Penna blu", 8, 30), ("CT-305", "Colla stick", 5, 10), ("CT-400", "Gomma", 12, 5)]
F = "Documenti/magazzino.xlsx"
LEGGE = [("pc_file_leggi", {"azione": "leggi", "file": F})]


def prepara():
    pulita()
    w = Workbook()
    for r in (("Codice", "Articolo", "Giacenza", "Scorta minima"), *VOCI):
        w.active.append(list(r))
    w.save(DOC / "magazzino.xlsx")


ora = lambda: [r[2].value for r in load_workbook(DOC / "magazzino.xlsx").active.iter_rows(min_row=2)]  # noqa: E731
mette = lambda col, *cv: [("pc_foglio", {"file": F, "che": "compila", "righe": [{col: c, "Giacenza": v} for c, v in cv]})]  # noqa: E731
MERCE = "È arrivata la merce: 24 quaderni a righe, 40 penne blu e 12 colle stick. Aggiorna magazzino.xlsx nei documenti"
VENDUTE = "Ho venduto 3 gomme e 2 colle stick, scala le giacenze in magazzino.xlsx che sta nei documenti"
for detto, secco, giusto, fine_ in ((MERCE, mette("Articolo", ("Quaderno a righe", 24), ("Penna blu", 40), ("Colla stick", 12)), mette("Articolo", ("Quaderno a righe", 41), ("Penna blu", 48), ("Colla stick", 17)), [41, 48, 17, 12]),
                                    (VENDUTE, mette("Articolo", ("Gomma", 3), ("Colla stick", 2)), mette("Articolo", ("Gomma", 9), ("Colla stick", 3)), [17, 8, 3, 9])):
    prepara()
    r, v = jack(detto, LEGGE, giusto, "Ho aggiornato le giacenze.")
    ver(ora() == fine_ and not any("NON CAMBIATO" in str(m["content"]) for m in v[-1]), f"chi fa il conto giusto non viene fermato: {detto[:25]}", (ora(), len(v)))
    prepara()
    r, v = jack(detto, LEGGE, secco, giusto, "Ho aggiornato le giacenze.")
    ver(ora() == fine_ and any("NON CAMBIATO" in str(m["content"]) for x in v for m in x), f"chi scrive il numero secco si corregge: {detto[:25]}", ora())
    prepara()
    r, v = jack(detto, LEGGE, secco, "Ho aggiornato le giacenze.")
    ver(ora() == fine_, f"e se non lo rifà, lo fa l'app: {detto[:25]}", ora())
    prepara()
    r, v = jack(detto, secco, "Ho aggiornato le giacenze.")
    ver(ora() == fine_, f"anche senza averlo letto prima: {detto[:25]}", ora())
prepara()
r, v = jack(MERCE, LEGGE, [("pc_foglio", {"file": F, "che": "scrivi", "quale": "Quaderno a righe", "colonna": "Giacenza", "valore": 24})], "Fatto.")
ver(ora()[0] == 41, "una casella alla volta", ora())
prepara()
r, v = jack("Ho contato: i quaderni a righe sono 24, le penne blu 40. Correggi magazzino.xlsx nei documenti", LEGGE, mette("Articolo", ("Quaderno a righe", 24), ("Penna blu", 40)), "Ho corretto le giacenze.")
ver(ora()[:2] == [24, 40], "contati: si scrive il numero che ha detto", ora())
prepara()
r, v = jack("Sono arrivati 24 quaderni a righe, porta a 24 anche la scorta minima in magazzino.xlsx nei documenti", LEGGE, [("pc_foglio", {"file": F, "che": "compila", "righe": [{"Articolo": "Quaderno a righe", "Scorta minima": 24}]})], "Fatto.")
ver(load_workbook(DOC / "magazzino.xlsx").active["D2"].value == 24, "la scorta minima si scrive com'è")
# una correzione non e' una somma, e quello che esce non entra (1/1/2027, trovati rileggendo)
for t in ("la signora Ferri ha comprato 5 uova e non 3, correggi la quantità", "ne sono arrivate 24 non 42, correggi", "Riva alla fine ha acquistato 12 tulipani invece di 10", "ho venduto 3 gomme, non 5: correggi",
          "sono arrivati 24 anzi 26 quaderni", "ho ricevuto un ordine di 10 magliette", "mia sorella ha comprato 12 uova"):
    ver(not A.mosse(t), "non si somma: " + t[:60], A.mosse(t))
for t, v in (("Ho consegnato 15 bottiglie al bar Sport, aggiorna le giacenze", -1), ("Un cliente ha comprato 3 lampade", -1), ("abbiamo consegnato 4 sedie", -1), ("il corriere mi ha consegnato 15 bottiglie", 1), ("ho comprato 12 uova", 1),
             ("mi hanno consegnato 6 casse", 1), ("sono arrivate 6 casse", 1)):
    ver([x[0] for x in A.mosse(t)] == [v], f"{'entra' if v > 0 else 'esce'}: " + t[:60], A.mosse(t))
fine()
