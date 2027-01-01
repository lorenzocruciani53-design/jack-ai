"""«Anna Ferri (30 €)», e nel foglio accanto ad Anna Ferri c'e' 45 (app/cifra_accanto.py, 1/1/2027). Nomi inventati."""
from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

from openpyxl import Workbook

from app import cifra_accanto as C

FOGLIO = "«Documenti/corso yoga.xlsx»\n[Foglio: Iscritti]\nNome | Quota | Pagato | Note\nAnna Ferrari | 45 | sì | (vuota)\nAnna Ferri | 45 | (vuota) | (vuota)\nElsa Monti | 30 | sì | (vuota)\nUgo Tozzi | 45 | (vuota) | porta i tappetini"
BANCA = "«Download/movimenti.csv»\nData;Descrizione;Importo\n10/12/2026;BONIFICO A FAVORE DI TOZZI UGO - RIMBORSO TAPPETINI;-38,00\n18/12/2026;BONIFICO DA MONTI ELSA - YOGA DICEMBRE;30,00"
S = lambda: {"letti_pc": [FOGLIO, BANCA]}  # noqa: E731
CHI = "guarda chi mi ha pagato il corso e dimmi chi manca"
for detto, aspetta in (("Chi manca:\n- **Anna Ferri** (30 €)\n- **Ugo Tozzi** (45 €)", [("Anna Ferri", 45)]), ("- Anna Ferri: 30 euro", [("Anna Ferri", 45)]), ("- Anna Ferri — € 45,00", []), ("- **Anna Ferrari** (45 €)", []), ("- Ugo Tozzi, 38 € di rimborso", []),
                       ("- Elsa Monti ha pagato 30 €", []), ("Anna Ferri e Ugo Tozzi: 90 €", []), ("Anna Ferri: in tutto 90 €", []), ("Anna Ferri: 45 € per 2 mesi, 90 €", []), ("Anna Ferri, con lo sconto 40 €", []), ("Tozzi Ugo (54 €)", []), ("Ugo Tozzi (54 €)", [("Ugo Tozzi", 45)]),
                       ("Anna Ferri manca ancora", []), ("| Anna Ferri | 30 € |", [("Anna Ferri", 45)]), ("Marco Serra (30 €)", [])):
    fatto = [(a, c) for a, _b, c in C.sbagliate(S(), detto, CHI)]
    ver(fatto == aspetta, f"{'sbagliata' if aspetta else 'va bene'}: {detto[:45]}", fatto)
ver(not C.sbagliate(S(), "- Anna Ferri (30 €)", CHI + ", la quota di Anna Ferri per questo mese è 30"), "30 l'ha detto l'utente")
ver(not C.sbagliate({"letti_pc": [FOGLIO.replace("Anna Ferri | 45 | (vuota) | (vuota)", "Anna Ferri | 45 | 15 | (vuota)")]}, "- Anna Ferri (30 €)", CHI), "ha dato un acconto: 30 può essere un conto")
ver(not C.sbagliate({}, "- Anna Ferri (30 €)", CHI) and not C.sbagliate(S(), None, CHI), "senza documenti letti, o senza risposta, niente")
pulita()
w = Workbook()
for r in (("Nome", "Quota", "Pagato"), ("Anna Ferrari", 45, "sì"), ("Anna Ferri", 45, None), ("Elsa Monti", 30, "sì"), ("Ugo Tozzi", 45, None)):
    w.active.append(list(r))
w.save(DOC / "corso yoga.xlsx")
LEGGE = [("pc_file_leggi", {"azione": "leggi", "file": "Documenti/corso yoga.xlsx"})]
for detto in ("Anna Ferri ha già dato 20 €", "Anna Ferri: 15 € di tessera", "Anna Ferri passa a 50 €", "Anna Ferri: le mancano 25 €", "Anna Ferri deve 9 € di IVA", "La quota di Anna Ferri è più alta di 15 €", "Anna Ferri verserà 22,50 € subito"):
    ver(not C.sbagliate(S(), detto, CHI), f"un'altra cifra: {detto}", C.sbagliate(S(), detto, CHI))
for detto in ("Anna Ferri deve 30 €", "- Anna Ferri: 30 € per dicembre", "Anna Ferri non ha pagato la quota di 30 euro"):
    ver(len(C.sbagliate(S(), detto, CHI)) == 1, f"la quota sbagliata: {detto}", C.sbagliate(S(), detto, CHI))
ORE = "Nome | Ore\nAnna Ferri | 12\nUgo Pace | 30\nIvo Riva | 8"
ver(not C.sbagliate({"letti_pc": [ORE]}, "- Anna Ferri: 120 €\n- Ugo Pace: 300 €\n- Ivo Riva: 80 €", "dimmi quanto devo dare a ognuno"), "accanto al nome ci sono le ore, non i soldi")
ver(not C.sbagliate({"letti_pc": [ORE.replace("Ore", "Quota")]}, "- Anna Ferri: 13,20 €\n- Ugo Pace: 33 €", "con l'aumento del dieci per cento quanto paga ognuno?"), "un aumento: è un conto")
ver(not C.sbagliate({"letti_pc": [ORE.replace("Ore", "Quota")]}, "- Anna Ferri: 24 €\n- Ugo Pace: 60 €\n- Ivo Riva: 16 €", "quanto devono darmi?"), "tutte diverse allo stesso modo: è un conto")
r, v = jack("Nei documenti c'è corso yoga: dimmi chi non ha ancora pagato e quanto mi deve", LEGGE, "Mancano:\n- Anna Ferri (30 €)\n- Ugo Tozzi (45 €)", "Mancano:\n- Anna Ferri (45 €)\n- Ugo Tozzi (45 €)")
ver("30 €" not in r["reply"] and r["reply"].count("45 €") == 2, "nel giro intero la cifra si corregge", r["reply"][:300])
r, v = jack("Nei documenti c'è corso yoga: dimmi chi non ha ancora pagato e quanto mi deve", LEGGE, "Mancano:\n- Anna Ferri (45 €)\n- Ugo Tozzi (45 €)")
ver(len(v) == 2, "quella giusta non fa un giro in più", len(v))
# Il conto l'ha chiesto lui: «120» non e' scritto da nessuna parte, ed e' giusto. Un prezzo inventato invece si dice ancora
from app import soldi_letti as SL  # noqa: E402
for chiede, letto, detto, avvisa in (("dimmi quanto devo dare a ognuno, sono dieci euro l'ora", ORE, "- Anna Ferri: 120 €\n- Ugo Pace: 300 €\n- Ivo Riva: 80 €", False), ("con l'aumento del dieci per cento quanto paga ognuno?", ORE.replace("Ore", "Quota"), "- Anna Ferri: 13,20 €\n- Ugo Pace: 33 €", False),
                                     ("quanto paga ognuno, 60 euro a notte, due notti tutti", "Camera | Nome\n12 | Anna Ferri\n14 | Ugo Pace", "- Anna Ferri: 120 €\n- Ugo Pace: 120 €", False), ("dimmi quanto devo dare a ognuno, sono 10 euro l'ora", ORE, "- Anna Ferri: 137 €", True),
                                     ("quanto costa l'escursione?", "Escursione a Sintra: 70 euro", "L'escursione costa 38,50 euro", True)):
    st = {"letti_pc": [letto], "documenti_letti": {"foglio.xlsx": letto}, "chiesto": chiede, "sul_pc": True}
    ver(bool(SL.verita(st, detto, chiede)) == avvisa, f"{'avvisa' if avvisa else 'non avvisa'}: {chiede[:50]} -> {detto[:30]}", SL.verita(st, detto, chiede))
fine()
