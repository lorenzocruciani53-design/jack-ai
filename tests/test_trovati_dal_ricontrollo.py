"""Quello che ha trovato chi ha ricontrollato il codice dei lavori sul PC (31/12/2026): righe scritte sopra a quelle di un altro, numeri letti a meta', richieste giuste fermate, cartelle sbagliate.
Una casa vera sul disco e un'AI finta; niente AI vere, niente rete. Nomi inventati."""
import re

import openpyxl
from casa_finta import CHIESTE, DOC, SC, fine, jack, pulita, ver

from app import che_e_cambiato as C, dappertutto as D, il_sito_e_questo as S, nella_cartella as NC, numero_detto as N, schede_che_ci_sono as SC_, schede_numerate as SN, tappe, totali_insieme as T

# ---- la riga di un altro: «sposta Ugo Bo alle 11:00», e alle 11:00 c'e' Rita Bassi
def quale(colonne, righe, record):
    testi = [" | ".join(r) for r in righe]
    stato = {"righe_delle_finestre": {"x": testi}, "colonne_delle_finestre": {"x": " | ".join(colonne)}}
    elenco = {i: ("riga", t, "") for i, t in enumerate(testi)} | {99: ("pulsante", "Apri scheda...", "")}
    s = SC_.trova(stato, elenco, [record], "", lambda k: None)
    return s.righe[id(record)][0] if s else ""


AGENDA = (("Ora", "Cliente", "Servizio"), (("09:00", "Anna Rossi", "taglio"), ("10:00", "Ugo Bo", "barba"), ("11:00", "Rita Bassi", "piega")))
for dove, record, voglio in ((AGENDA, {"Cliente": "Ugo Bo", "Ora": "11:00"}, ("", "10:00 | Ugo Bo | barba")), (AGENDA, {"Cliente": "Ugo Bo", "Ora": "12:00"}, ("", "10:00 | Ugo Bo | barba")), (AGENDA, {"Ora": "10:00", "Servizio": "piega"}, ("10:00 | Ugo Bo | barba",)),
                             ((("Tessera", "Nome", "Quota"), (("1", "Anna Rossi", "10"), ("2", "Ugo Bo", "20"), ("3", "Rita Bassi", "30"))), {"Nome": "Ugo Bo", "Tessera": "3"}, ("", "2 | Ugo Bo | 20")),
                             ((("Codice", "Prodotto", "Prezzo"), (("A1", "vite", "1"), ("A2", "dado", "2"), ("A3", "chiodo", "3"))), {"Prodotto": "dado", "Codice": "A3"}, ("", "A2 | dado | 2"))):
    ver(quale(*dove, record) in voglio, f"la scheda giusta, o nessuna: {record}", quale(*dove, record))

# ---- lo stesso cognome con un altro nome
AC = [["Rita Bassi", "3"], ["Piero Pace", "4"], ["Ada Conti", "2"]]
ver(N.coppie("Ivo Conti prende 5 metri", AC) == [] and all([x[0] for x in N.coppie(t, AC)] == [2] for t in ("Conti prende 5 metri", "Ada Conti prende 5 metri")), "«Ivo Conti» non e' «Ada Conti»", N.coppie("Ivo Conti prende 5 metri", AC))

# ---- le schede numerate
def numerate(foglio, schede, righe, chiesto):
    pulita()
    q = DOC / "Lavoro"
    q.mkdir()
    w = openpyxl.Workbook()
    for r in foglio:
        w.active.append(r)
    w.save(q / "elenco.xlsx")
    for n, t in schede.items():
        (q / n).write_text(t, encoding="utf-8")
    jack(chiesto, [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Lavoro", "file": ["elenco.xlsx", *schede]})], [("pc_foglio", {"file": "Documenti/Lavoro/elenco.xlsx", "che": "aggiungi", "righe": righe})], "Fatto.")
    return [tuple(str(c) for c in r) for r in openpyxl.load_workbook(q / "elenco.xlsx").active.iter_rows(values_only=True)][1:]


r = numerate([("N.", "Specie", "Altezza (m)"), (1, "platano", 17), (2, "tiglio", 12)], {"rilievo 2025.txt": "Specie: leccio\nAltezza: 9 metri", "rilievo 2026.txt": "Specie: pino\nAltezza: 21 metri"},
             [{"N.": "3", "Specie": "leccio", "Altezza (m)": "9"}, {"N.": "4", "Specie": "pino", "Altezza (m)": "21"}], "Nella cartella Lavoro, nei Documenti, aggiungi a elenco.xlsx gli alberi dei due rilievi")
ver(r[2:] == [("3", "leccio", "9"), ("4", "pino", "21")], "l'anno nel nome del file non e' il numero della riga", r)
r = numerate([("N.", "Cliente", "Importo", "Indirizzo"), (1, "Verdi", 300, "via Pia 1, Lucca"), (2, "Bo", 450, "via Po 2, Pisa")],
             {"lavori.txt": "Lavoro 3\nCliente: Bassi\nImporto: 1.250,00 euro\nIndirizzo: via Roma 12, Pisa\n\nLavoro 4\nCliente: Conti\nImporto: 12.345,50 euro\nIndirizzo: via Mare 8, Lucca\n"},
             [{"N.": "3", "Cliente": "Bassi", "Importo": "1250", "Indirizzo": "via Roma 12, Pisa"}, {"N.": "4", "Cliente": "Conti", "Importo": "12345,50", "Indirizzo": "via Mare 8, Lucca"}],
             "Nella cartella Lavoro, nei Documenti, aggiungi a elenco.xlsx i lavori 3 e 4 che trovi in lavori.txt")
ver([(x[2], x[3]) for x in r[2:]] == [("1250", "via Roma 12, Pisa"), ("12345.5", "via Mare 8, Lucca")], "«12.345,50 euro» e «via Roma 12, Pisa» restano interi", r)
CAMPI = SN._colonne(("Nome", "Indirizzo", "Stato"))
ver(SN._campi("Indirizzo: via Roma 12, Pisa\nNome: Anna", CAMPI)["Indirizzo"] == "via Roma 12, Pisa" and SN._campi("Nome: Anna, stato: da rifare, la vernice e' andata", CAMPI).get("Stato") == "da rifare", "la citta' dopo la virgola e' dell'indirizzo, il resto no")
ver(SN._continuano({12, 15}, {1: {}, 2: {}}) == set() and SN._continuano({3, 4, 6}, {1: {}, 2: {}}) == {3, 4, 6}, "«visita 12» in un foglio di due righe e' un giorno")

# ---- che cosa e' cambiato
for prima, dopo, c_e in (("Nome\tPagato\nVerdi\t✓\nBo\t✗", "Nome\tPagato\nVerdi\t✓\nBo\t✓", "✗"), ("Bar Aurora | ★★★\nBar Luna | ★★", "Bar Aurora | ★\nBar Luna | ★★", "★★★"), ("- [x] pane\n- [ ] latte\n- [ ] uova", "- [x] pane\n- [x] latte\n- [ ] uova", "latte"),
                         ("Verdi Anna | 00184\nBo Ugo | 007\nRe Ada | 5", "Verdi Anna | 184\nBo Ugo | 7\nRe Ada | 5", "00184"), ("1. Verdi Anna\n2. Bo Ugo\n3. Re Ada", "1. Bo Ugo\n2. Verdi Anna\n3. Re Ada", "dal posto 1 al 2")):
    d = C.confronto(prima, dopo, "a", "b")
    ver(c_e in d and "Sono uguali" not in d, f"si vede: {prima[:30]!r}", d)
d = C.confronto("Verdi Anna, Pisa\nBo Ugo, Lucca\nRe Ada, Pisa", "Verdi Anna, Pisa\nBo Ugo, Lucca, vegetariano\nRe Ada, Pisa", "a", "b")
ver("In tutto: 3 in «b», 3 in «a»" in d and "vegetariano" in d, "una virgola in piu' non perde la riga", d)
d = C.confronto("Gas Verdolini | 50\nTotale Energia | 60\nLuce Blu | 70", "Gas Verdolini | 50\nTotale Energia | 65\nLuce Blu | 70", "a", "b")
ver("In tutto: 3 in «b», 3 in «a»" in d and "Totale Energia" in d, "«Totale Energia» in mezzo agli altri e' un fornitore", d)

# ---- i totali: quello che ha chiesto lui si scrive
L = {"Documenti/bolletta gennaio.txt": "Bolletta luce\nEnergia Rosa\nData 10/01/2026\nTotale da pagare 81,40 €\n", "Documenti/bolletta febbraio.txt": "Bolletta luce\nEnergia Rosa\nData 10/02/2026\nTotale da pagare 70,00 €\n"}
FV = {"Documenti/fattura Verdolini.txt": "Fattura 12\nIdraulica Verdolini\n10/01/2026\nManodopera 1.000,00 €\nMateriale 220,00 €\nTotale fattura 1.220,00 €\n", "Documenti/fattura Rossini.txt": "Fattura 7\nVetreria Rossini\n12/01/2026\nTotale fattura 500,00 €\n"}
DUE = {"Documenti/fattura 1.txt": "Fattura 1\nIdraulica Verdolini\n10/01/2026\nTotale fattura 120,00 €\n", "Documenti/fattura 2.txt": "Fattura 2\nVetreria Rossini\n12/01/2026\nTotale fattura 500,00 €\n", "Documenti/fattura 3.txt": "Fattura 3\nIdraulica Verdolini\n10/02/2026\nTotale fattura 30,00 €\n"}


def totali(docs, chiesto, righe):
    s = {"documenti_letti": dict(docs)}
    T.segna(s, chiesto, docs)
    return T.non_suoi(s, {"fogli": [{"righe": righe}]}, chiesto)


for docs, chiesto, righe in ((L, "Fammi un foglio con le bollette e la somma progressiva", [["Mese", "Importo", "Totale progressivo"], ["gennaio", 81.4, 81.4], ["febbraio", 70, 151.4]]), (L, "Fammi un foglio con le bollette e il totale", [["Mese", "Totale progressivo"], ["gennaio", 81.4], ["febbraio", 151.4]]),
                             (FV, "Fammi un foglio con le fatture, il totale e quanto manca: a Verdolini ho gia' dato 200 euro", [["Fornitore", "Da pagare"], ["Idraulica Verdolini", 1020.0], ["Vetreria Rossini", 500]]),
                             (FV, "Fammi un foglio con le fatture, il totale e il costo al mese se pago in 4 rate", [["Fornitore", "Costo al mese"], ["Idraulica Verdolini", 305.0], ["Vetreria Rossini", 125.0]]),
                             (FV, "Fammi un foglio con le voci delle fatture e il totale", [["Voce", "Importo"], ["Verdolini, manodopera", 1000.0], ["Verdolini, materiale", 220.0], ["Rossini", 500.0]]),
                             (DUE, "Fammi un foglio con quanto ho speso in totale per ogni fornitore", [["Fornitore", "Totale"], ["Idraulica Verdolini", 150.0], ["Vetreria Rossini", 500]])):
    ver(totali(docs, chiesto, righe) == "", f"si scrive: {chiesto[:60]}", totali(docs, chiesto, righe))
ver("81,40" in totali(L, "Fammi un foglio con le bollette e il totale", [["Mese", "Importo"], ["gennaio", 120.5], ["febbraio", 70]]), "un numero che non sta da nessuna parte no")

# ---- dappertutto
ver([n for _f, n, _r in D.restano([("a", ["Ditta Verdi Srl", "Ditta Verdi, Pisa"])], "Ditta Verdi", "Ditta Verdi Srl", ["Ditta Verdi Srl"], "")] == [2], "«Ditta Verdi» diventata «Ditta Verdi Srl»: resta quella senza Srl")
ver(all(map(D.chiesto, ("cambialo in tutti e tre i file", "cambialo in tutta la cartella", "cambialo in tutto il documento"))) and not D.chiesto("cambialo nel file dei turni"), "«in tutti e tre i file», «in tutta la cartella»")
MINI = "il biglietto ridotto del minigolf passa da 6 a 7 euro, me lo cambi nel sito? solo il ridotto, il resto non si tocca"
RIGHE = ["Ridotto (sotto i 12 anni) 6,00 euro", "Mazza persa o rotta 6,00 euro"]
ver(D.di_altro("6,00 euro", RIGHE, MINI) == ([0], [1]) and D.di_altro("6,00 euro", RIGHE, "da 6 a 7 euro dappertutto") == ([], []) and D.di_altro("0773 555061", RIGHE, MINI) == ([], []) and D.di_altro("6,00 euro", ["Ridotto 6,00 euro", "<td>6,00 euro</td>"], MINI) == ([], []),
    "il ridotto si', la mazza no; se ha detto solo la cifra, tutte", D.di_altro("6,00 euro", RIGHE, MINI))
pulita()
(DOC / "listino.txt").write_text("\n".join(["Intero 9,00 euro", *RIGHE]), encoding="utf-8")
_r, volte = jack(MINI, [("pc_file_cambia", {"azione": "cambia_testo", "file": ["Documenti/listino.txt"], "cerca": "6,00 euro", "testo": "7,00 euro"})], [("pc_file_cambia", {"azione": "cambia_testo", "file": ["Documenti/listino.txt"], "cerca": RIGHE[0], "testo": RIGHE[0].replace("6,00", "7,00")})], "Fatto.")
t = (DOC / "listino.txt").read_text("utf-8")
ver("anni) 7,00" in t and "rotta 6,00" in t, "nel file vero la mazza resta com'era", t)

# ---- il sito e' questo?
def forse(chiesto, cartella="C:/x"):
    return S.forse({"luogo_pc": {"pc": "pc1", "cartella": cartella}, "messages": [{"role": "user", "content": chiesto}], "chiesto": chiesto, "user_message": chiesto}, "ricerca_web", {"query": "x"})


for t in ("Nel sito cambia l'ordine delle foto: prima il mare", "Nel sito cambia la scritta «Compra adesso» in «Prenota»", "Cambia nel sito l'email in info@verdolini.it", "Aggiungi al sito una pagina con gli abbonamenti", "Cambia gli orari nel sito della pizzeria"):
    ver(forse(t), f"e' la cartella aperta: {t}")
for t in ("Nel sito del comune cambia il mio indirizzo di residenza", "Aggiorna il codice con l'esempio che trovi sul sito di Leaflet", "Cambia il piano tariffario nel sito dell'operatore", "Correggi la funzione come dice il sito di Python"):
    ver(not forse(t), f"e' il sito di un altro: {t}")

# ---- quale cartella si guarda per prima
for t, dove in (("Non quelle nella cartella Vecchie dei Documenti, quelle nella cartella Nuove dei Documenti: sommale", "Documenti/Nuove"), ("Apri la cartella Bollette nei Documenti e dimmi quanto ho speso", "Documenti/Bollette"),
                ("Nella nuova cartella Preventivi, nei Documenti, ci sono tre file: qual è il più basso?", "Documenti/Preventivi"), ("Nella cartella Ricevute di casa, nei Documenti, fai la somma", "Documenti/Ricevute di casa"),
                ("Nella cartella Ricevute e scontrini dei Documenti fai la somma", "Documenti/Ricevute e scontrini"), ("nella cartella ricevute dei documenti fai la somma", "Documenti/ricevute"), ("Le bollette sono nella cartella Bollette dentro Casa, nei Documenti", "Documenti/Casa/Bollette"),
                ("Nella cartella Casa dei Documenti c'è la cartella Bollette: fai la somma", "Documenti/Casa/Bollette"), ("Nella cartella Download/Fatture fai la somma", "Download/Fatture"), ("Metti in un Excel le ricevute della cartella Casa, nei Documenti", "Documenti/Casa"),
                ("Salvami il totale nella cartella Conti dei Documenti: le bollette stanno nella cartella Casa dei Documenti", "Documenti/Casa"), ("Fammi un Excel coi turni e tienilo nella cartella Turni dei Documenti", ""), ("Creami un foglio nella cartella Turni dei Documenti", ""),
                ("Metti le ricevute che ho sul desktop nella cartella Spese dei Documenti", ""), ("Le ricevute sul desktop vanno nella cartella Spese dei Documenti", ""), ("Fammi un riassunto del contratto, lo voglio nella cartella Contratti dei Documenti", ""), ("Crea la cartella Voli sul desktop", ""),
                ("Salva la lettera nella cartella Assistenza dei Documenti", "")):
    ver(NC.da_guardare(t) == dove, f"{dove or 'niente'}: {t}", NC.da_guardare(t))
pulita()
for n in ("Vecchie", "Nuove"):
    (DOC / n).mkdir()
    (DOC / n / "scontrino.txt").write_text(f"Bar {n}\nTotale 12,00 euro", encoding="utf-8")
CHIESTE.clear()
jack("Non quelle nella cartella Vecchie dei Documenti, quelle nella cartella Nuove dei Documenti: sommale", "Fatto.")
ver([c.get("cartella") for c in CHIESTE if c.get("azione") == "elenca"][:1] == ["Documenti/Nuove"], "e sul PC si apre quella giusta", CHIESTE[:4])

# ---- l'aggiornamento di Firma Digitale non e' la firma della lettera
ver(len(tappe.dividi("Scrivi una lettera al condominio. Firma Digitale: installa l'aggiornamento. Poi rinomina le foto per data.")) == 3 and len(tappe.dividi("Scrivi una lettera al condominio e salvala sul desktop. Firma Tiziana Leoni. Poi rinomina le foto del mare per data. Poi spegni il computer.")) == 3, "la firma e' della lettera, «Firma Digitale:» no")
assert re and SC
fine()
