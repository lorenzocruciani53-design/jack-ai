"""Quanti pezzi per il prezzo di uno (venduti_a_prezzo.py), e la somma dei prezzi che non dice niente."""
import casa_finta as H  # noqa: F401, I001 - per prima: vuota le chiavi
from casa_finta import fine, ver

from app import somme as S, venduti_a_prezzo as V

OTTOBRE = ("CASA ROSSA\nResoconto di ottobre 2026\nTazza grande: consegnate 10, vendute 6, rimaste 4. Prezzo 15,00 euro l'una\nCiotola: consegnate 8, vendute 5, rimaste 3. Prezzo 22,50 euro l'una\n"
           "Vaso alto: consegnati 3, venduti 1, rimasti 2. Prezzo 1.064,00 euro l'uno")
FRASE = "Cara Livia,\nabbiamo venduto 9 piastrelle decorate, a 14 euro l'una, e 2 fontanelle da muro, a 85 euro l'una.\nIn negozio restano 11 piastrelle."
TABELLA = "[Foglio: Foglio1]\nLa Credenza\nArticolo | Portati | Venduti | Rimasti | Prezzo\nZuccheriera | 6 | 4 | 2 | 26\nLampada | 2 | 1 | 1 | 120\nTazzina | 24 | 15 | 9 | 9.5"
ver([(n, int(q), float(p)) for n, q, p in V.vendite(OTTOBRE)] == [("Tazza grande", 6, 15.0), ("Ciotola", 5, 22.5), ("Vaso alto", 1, 1064.0)], "un elenco: le vendute, non le consegnate", V.vendite(OTTOBRE))
ver([(n, int(q), float(p)) for n, q, p in V.vendite(FRASE)] == [("piastrelle decorate", 9, 14.0), ("fontanelle da muro", 2, 85.0)], "in una frase", V.vendite(FRASE))
ver("In tutto: 366,50 €" in V.nota(TABELLA), "in una tabella", V.nota(TABELLA))
n = S.nota(OTTOBRE, OTTOBRE.encode(), "x.pdf", "quanto mi deve dare in tutto?")
ver("6 × 15,00 = 90,00 €" in n and "In tutto: 1266,50 €" in n and "Tutte insieme" not in n, "sotto al documento il conto giusto, e non la somma dei prezzi", n)
for no in ("Tazza: 18 euro l'una\nVaso: 64 euro l'uno\nPiatto: 45 euro l'uno", "Tazza: consegnate 12, rimaste 5. Prezzo 18 euro l'una", "1 dic - 48 km\n2 dic - 20 km\n3 dic - 30 km", "Articolo | Venduti | Prezzo | Totale\nA | 2 | 3 | 6",
           "Articolo | Venduti | Prezzo\nA | circa 2 | 3", ""):
    ver(V.vendite(no) == [], f"qui niente: {no[:40]!r}", V.vendite(no))
ver(S.riga_per_riga("Tazza: 18 euro l'una\nVaso: 64 euro l'uno\nPiatto: 45 euro l'uno") == "", "un listino: i prezzi non si sommano")
ver("Tutte insieme fanno 154,85 €" in S.riga_per_riga("- luce 71,35 €\n- gas 45 €\n- acqua € 38,50"), "le spese si'")
A = "CASA ROSSA\nResoconto di dicembre, mandato il 20 dicembre\nTazza grande: vendute 3. Prezzo 15,00 euro l'una"
B = "CASA ROSSA\nResoconto di dicembre, mandato il 23 dicembre\nAnnulla e sostituisce quello del 20 dicembre.\nTazza grande: vendute 4. Prezzo 15,00 euro l'una"
piano, testi = {"Conto/Casa Rossa": ["a.pdf", "b.pdf", "ott.pdf"], "Conto/Emporio Blu": ["f.docx"], "Conto/La Credenza": ["r.xlsx"]}, {"a.pdf": A, "b.pdf": B, "ott.pdf": OTTOBRE, "f.docx": FRASE, "r.xlsx": TABELLA}
CHI = "Di quello che hanno venduto, loro si tengono il 30 per cento e il resto è mio. L'Emporio Blu no, quello si tiene il 40."
p = V.per_cartella(piano, testi, CHI)
ver("Casa Rossa: 60,00 («b.pdf») + 1266,50 («ott.pdf») = 1326,50 €; se ne tiene il 30%, all'utente resta 928,55 €; «a.pdf» non e' contato, perche' «b.pdf» lo annulla e lo sostituisce" in p, "due resoconti, e quello annullato no", p)
ver("Emporio Blu: 296,00 €; se ne tiene il 40%, all'utente resta 177,60 €" in p and "La Credenza: 366,50 €; se ne tiene il 30%, all'utente resta 256,55 €" in p, "chi si tiene di piu'", p)
ver("se ne tiene" not in V.per_cartella(piano, testi, "Fammi un foglio con quanto mi deve ciascuno"), "se non l'ha detto, niente percentuali")
ver("Casa Rossa" not in V.per_cartella(piano, {**testi, "a.pdf": A.replace("20 dic", "19 dic")}, CHI), "non si capisce quale sostituisce: di quello non si dice niente")
ver("Casa Rossa" not in V.per_cartella(piano, {**testi, "ott.pdf": "Due righe a mano"}, CHI), "un documento che non si capisce: niente a meta'")
fine()
