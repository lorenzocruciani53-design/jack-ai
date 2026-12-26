"""Tre cose viste con un'AI vera sui preventivi di un portoncino (26/12/2026): i nomi delle colonne scritti in fila sono una riga sola (app/tabelle_scritte.py), le righe dei preventivi scaduti non si aggiungono
a un foglio di quelli validi (app/una_riga_ognuno.py), e la lettera non va alla ditta col preventivo scaduto (app/entro_quando.py). Carte finte, nomi inventati, niente AI e niente rete.

    python tests/test_preventivi_validi.py
"""
from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import time

import carte_finte as CF
from app import documenti, entro_quando as E, tabelle_scritte as T, una_riga_ognuno as U

OGGI = CF.OGGI

# ---- i nomi delle colonne, in fila
for dato, una in ((["Ditta", "Prezzo finito", "Valido fino"], True), (["Data", "Negozio", "Importo"], True), (["Name", "Price"], True), (["Persona", "Corso", "Scadenza", "Note"], True),
                  (["Pane", "Latte 2 litri"], False), (["Anna", "Anna"], False), (["Solo uno"], False), (["Nome;Prezzo", "Pane;2"], False), (["a"] * 13, False), (["Ditta", ""], False),
                  (["Ditta", "una frase lunga che di sicuro non e' il nome di una colonna di un foglio"], False), (["Ditta", "Prezzo\nfinito"], False), ([["Ditta"], ["Prezzo"]], False), (["Ditta", 12], False), ("Ditta", False), (None, False)):
    ver(T.solo_nomi(dato) is una, f"solo nomi {una}: {str(dato)[:60]}")
ver(T.righe(["Ditta", "Prezzo finito", "Valido fino"]) == [["Ditta", "Prezzo finito", "Valido fino"]], "tre nomi: una riga con tre colonne")
ver(T.righe(["Pane", "Latte 2 litri"]) == [["Pane"], ["Latte 2 litri"]] and T.righe(["Nome;Prezzo", "Pane;2"]) == [["Nome", "Prezzo"], ["Pane", "2"]], "un elenco coi numeri, e le righe scritte coi punti e virgola: come prima")
VERA = {"formato": "excel", "titolo": "Preventivi Portoncino validi", "sezioni": [{"titolo": "Preventivi validi", "testo": "Ditta - Prezzo finito (montaggio + IVA) - Valido fino"}], "tabella": ["Ditta", "Prezzo finito", "Valido fino"]}
ver(documenti.solo_i_nomi(VERA), "la chiamata dell'AI vera: sono solo i nomi, e il foglio non nasce con una colonna sola")
ver(not documenti.solo_i_nomi({**VERA, "tabella": [["Ditta", "Prezzo finito"], ["Serramenti Pontelungo", "1.551,00"]]}) and documenti.solo_i_nomi({**VERA, "tabella": [["Ditta", "Prezzo finito"]]}), "con le righe sotto si crea; con la sola riga dei nomi no, come prima")

# ---- in una chat intera: al posto del foglio storto arriva «servono le righe», e il foglio nasce giusto alla seconda
pulita()
(DOC / "Portoncino").mkdir(parents=True)
r, volte = jack("Nel programma dei file, in Documenti/Portoncino, fammi un foglio Excel con la ditta e il prezzo: Serramenti Pontelungo 1551 euro, Infissi Verdalba 1780 euro.",
                [("crea_file", {"formato": "excel", "titolo": "Preventivi", "tabella": ["Ditta", "Prezzo"]})],
                [("crea_file", {"formato": "excel", "titolo": "Preventivi", "fogli": [{"nome": "Preventivi", "righe": [["Ditta", "Prezzo"], ["Serramenti Pontelungo", 1551], ["Infissi Verdalba", 1780]]}]})], "Fatto: il foglio è in Portoncino.")
detto = str(volte[1][-1]["content"]) if len(volte) > 1 else ""
ver("NON CREATO" in detto and "servono le righe" in detto, "i nomi in fila: non nasce un foglio con una colonna sola, e si dice come si fa", detto[:400])
ver(len(volte) > 2 and "Foglio Excel creato" in str(volte[2][-1]["content"]), "rifatto con le righe, nasce", str(volte[2][-1]["content"])[:300] if len(volte) > 2 else volte)

# ---- le righe dei preventivi scaduti
RIGHE = [{"Ditta": "Serramenti Acquachiara", "Prezzo finito": "1.620,00", "Valido fino": "31/03/2027"}, {"Ditta": "Portovolta?", "Prezzo finito": "1.930,00", "Valido fino": "15/10/2026"},
         {"Ditta": "Belsole", "Prezzo finito": "1.490,00", "Valido fino": "30/11/2026"}, {"Ditta": "Officina Ferro Antico", "Prezzo finito": "2.150,00", "Valido fino": "28/02/2027"},
         {"Ditta": "Pontelungo", "Prezzo finito": "1.551,00", "Valido fino": "31/03/2027"}, {"Ditta": "Verdalba", "Prezzo finito": "1.780,00", "Valido fino": "28/02/2027"}, {"Ditta": "Tre Querce", "Prezzo finito": "1.859,00", "Valido fino": "15/03/2027"}]
VALIDE = [r for r in RIGHE if r["Ditta"] not in ("Portovolta?", "Belsole")]
s = {"documenti_letti": CF.lette(CF.PREVENTIVI, "Portoncino")}
no = U.da_aggiungere(s, CF.PORTONCINO, {"che": "aggiungi", "righe": RIGHE}, OGGI)
ver("NON SCRITTO ANCORA" in no and "offerta_ottobre.pdf" in no and "documento senza titolo.pdf" in no and "30/11/2026" in no, "sette righe, e due sono di preventivi scaduti: si dice quali", no[:500])
ver("Belsole" not in no.split("«righe»")[-1] and "1.930,00" not in no.split("«righe»")[-1] and all(x["Ditta"] in no.split("«righe»")[-1] for x in VALIDE), "le righe da rimandare sono le cinque valide", no[-700:])
ver(U.da_aggiungere(s, CF.PORTONCINO, {"che": "aggiungi", "righe": RIGHE}, OGGI) == "", "una volta sola")
for nome, chiesto, righe in (("solo le cinque valide", CF.PORTONCINO, VALIDE), ("non ha detto quali: ci stanno tutti", "Nei Documenti c'è la cartella Portoncino, coi preventivi. Fammi un foglio Excel con la ditta, il prezzo e fino a quando vale.", RIGHE),
                             ("vuole proprio gli scaduti", "Nei Documenti c'è la cartella Portoncino. Fammi un foglio Excel coi preventivi scaduti: ditta, prezzo e scadenza.", [r for r in RIGHE if r["Ditta"] in ("Portovolta?", "Belsole")] + VALIDE[:0])):
    s = {"documenti_letti": CF.lette(CF.PREVENTIVI, "Portoncino")}
    ver(U.da_aggiungere(s, chiesto, {"che": "aggiungi", "righe": righe}, OGGI) == "", f"zitto: {nome}", U.da_aggiungere({"documenti_letti": CF.lette(CF.PREVENTIVI, "Portoncino")}, chiesto, {"che": "aggiungi", "righe": righe}, OGGI)[:300])

# ---- la lettera per la ditta col preventivo scaduto
BELSOLE = {"formato": "word", "titolo": "Lettera accettazione preventivo Belsole", "sezioni": [{"titolo": "Lettera accettazione preventivo", "testo": (
    "OGGETTO: Accettazione preventivo n. 57 per portoncino blindato color ciliegio\n\nEgregio Sig. Franco,\n\ncon la presente desidero confermare l'accettazione del preventivo n. 57 proposto dalla Vostra ditta Belsole, "
    "Via delle Botteghe 17, Tel. 0773 555063.\n\nIl prezzo totale accettato è di € 1.490,00 (montaggio e IVA inclusi), valido fino al 30/11/2026.\n\nVi chiedo se potrete provvedere al montaggio entro la fine di marzo 2027.\n\nCordiali saluti\n\nEttore Salvi")}]}


def letti(chiesto=CF.PORTONCINO, carte=CF.PREVENTIVI):
    st = {"documenti_letti": CF.lette(carte, "Portoncino")}
    E.segna(st, chiesto, list(st["documenti_letti"].items()), OGGI)
    return st


s = letti()
no = E.per_uno_scaduto(s, CF.PORTONCINO, BELSOLE, OGGI)
ver("NON CREATA" in no and "offerta_ottobre.pdf" in no and "30/11/2026" in no and "preventivo (1).pdf" in no and "documento senza titolo" not in no, "la lettera accetta il preventivo scaduto: non nasce, e si dice quali sono validi", no)
ver(E.per_uno_scaduto(s, CF.PORTONCINO, BELSOLE, OGGI) == "", "una volta sola: se insiste avra' i suoi motivi")
for nome, lettera in (("per Pontelungo", CF.LETTERA_AMBRA), ("per Pontelungo, scritta in un altro modo", CF.LETTERA_AMBRA_2), ("non e' una lettera: e' un foglio", {**BELSOLE, "formato": "excel"}),
                      ("senza numeri: non si sa di chi parla", {"formato": "word", "titolo": "Lettera", "sezioni": [{"titolo": "", "testo": "Gentile ditta,\naccetto il vostro preventivo.\nEttore Salvi"}]}),
                      ("un numero solo: non basta", {"formato": "word", "titolo": "Lettera", "sezioni": [{"titolo": "", "testo": "Gentile ditta,\naccetto il preventivo da 1.490,00 euro.\nEttore Salvi"}]}),
                      ("parla di due ditte", {"formato": "word", "titolo": "Lettera", "sezioni": [{"titolo": "", "testo": "Fra il preventivo n. 57 da 1.490,00 euro e il n. 2231 da 1.551,00 euro scelgo il secondo.\nEttore Salvi"}]})):
    ver(E.per_uno_scaduto(letti(), CF.PORTONCINO, lettera, OGGI) == "", f"zitto: {nome}", E.per_uno_scaduto(letti(), CF.PORTONCINO, lettera, OGGI))
for nome, chiesto in (("non parla di validi", "Nei Documenti c'è la cartella Portoncino, coi preventivi. Scrivimi la lettera in Word per la ditta che costa meno: le dico che accetto il preventivo."),
                      ("vuole scrivere proprio a chi è scaduto", "Nei Documenti c'è la cartella Portoncino. I preventivi scaduti spostali in Scaduti. Poi scrivimi una lettera in Word per le ditte coi preventivi scaduti: chiedo se li rinnovano.")):
    ver(E.per_uno_scaduto(letti(chiesto), chiesto, BELSOLE, OGGI) == "", f"zitto: {nome}", E.per_uno_scaduto(letti(chiesto), chiesto, BELSOLE, OGGI))
ver(E.per_uno_scaduto({"documenti_letti": CF.lette(CF.PREVENTIVI, "Portoncino")}, CF.PORTONCINO, BELSOLE, OGGI) == "", "zitto: le scadenze non le ha mai lette nessuno")
ver(E._suoi_valori("Preventivo n. 57\nTotale: 1.490,00 euro\nValido fino al 30 novembre 2026, anno 2026", OGGI) >= {"57", "1490", OGGI.replace(month=11, day=30)} and "2026" not in E._suoi_valori("anno 2026", OGGI), "i valori di un testo: numeri e giorni, non l'anno da solo")
for storto in ("1.490,00 " * 4000, "30/11/2026 " * 3000, "9" * 30000, "1 " * 15000):
    t = time.process_time()
    E._suoi_valori(storto, OGGI), T.solo_nomi([storto[:39], storto[40:79]]), E.per_uno_scaduto(letti(), CF.PORTONCINO, {"formato": "word", "titolo": "x", "sezioni": [{"titolo": "", "testo": storto}]}, OGGI)
    ver(time.process_time() - t < 1.5, f"testi storti: {storto[:14]!r}", time.process_time() - t)
fine()
