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
s = {**letti(), "quanto_chiedono": [("Serramenti Pontelungo", 1551.0, "1.551,00"), ("Officina Ferro Antico", 2150.0, "2.150,00")]}
no_ = [E.per_uno_scaduto(s, CF.PORTONCINO, BELSOLE, OGGI) for _ in range(5)]
ver(all(x.startswith("NON CREATA") and "«Serramenti Pontelungo» (1.551,00)" in x and "2231" in x for x in no_[:4]) and no_[4] == "", "se si sa chi costa meno, insistere non basta: dice per chi e', coi suoi dati", no_[1])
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

# ---- la ditta col preventivo scaduto l'ha detta lui, o dello scaduto parla apposta: la lettera passa (27/12/2026). Veniva fermata, con l'ordine di rifarla per un'altra ditta
RINNOVO = {"formato": "word", "titolo": "Lettera Belsole", "sezioni": [{"titolo": "", "testo": (
    "Spett.le Portoncini Belsole,\n\nil vostro preventivo n. 57 per il portoncino blindato color ciliegio (1.490,00 euro, montaggio e IVA compresi) è scaduto il 30 novembre 2026.\nVi chiedo se potete rinnovarlo alle stesse condizioni.\n\nCordiali saluti\nEttore Salvi")}]}
INIZIO = "Nei Documenti c'è la cartella Portoncino, coi preventivi per la porta nuova. Quelli scaduti spostali in una cartella Scaduti. Con quelli ancora validi fammi un foglio Excel con la ditta, il prezzo e fino a quando vale. "
for fine_ in ("Poi scrivi una lettera in Word alla Belsole per chiedere se rinnova il preventivo scaduto alle stesse condizioni.", "Poi scrivi una lettera in Word alla Belsole: il loro preventivo era il più basso ma è scaduto, chiedi se me lo rinnovano.",
              "Infine una lettera a Portoncini Belsole in cui chiedo di prorogare la loro offerta.", "Poi una lettera alla ditta Belsole: le chiedo se l'offerta di ottobre vale ancora, visto che costava meno delle altre.",
              "Poi una lettera in Word per la Belsole, che fra queste costava meno: le dico che accetto lo stesso il preventivo.", "Poi scrivi a quelle ditte una lettera in Word per chiedere se il preventivo di ottobre lo rinnovano."):
    chiesto = INIZIO + fine_
    for lettera in (RINNOVO, BELSOLE):
        ver(E.per_uno_scaduto(letti(chiesto), chiesto, lettera, OGGI) == "", f"zitto, quella ditta l'ha voluta lui: «{fine_[:80]}»", E.per_uno_scaduto(letti(chiesto), chiesto, lettera, OGGI))
for fine_ in ("Poi scrivimi la lettera in Word per la ditta che fra queste costa meno: le dico che accetto il preventivo.", "Poi scrivi una lettera in Word alla ditta col preventivo non scaduto che costa meno, per dire che accetto.",
              "Poi scrivi a quelle ditte una lettera in Word, la stessa per tutte: accetto il preventivo più basso."):
    chiesto = INIZIO + fine_
    no = E.per_uno_scaduto(letti(chiesto), chiesto, BELSOLE, OGGI)
    ver("NON CREATA" in no and "offerta_ottobre.pdf" in no, f"si ferma ancora: «{fine_[:80]}»", (no, E.del_documento(chiesto, "lettera", OGGI)))
ver(E.del_documento(INIZIO + "Poi scrivi una lettera in Word alle ditte per dire che ho scelto.", "lettera", OGGI) == (None, False), "«alle ditte»: «alle» e' una preposizione, e da sola non porta nella lettera la condizione del foglio",
    E.del_documento(INIZIO + "Poi scrivi una lettera in Word alle ditte per dire che ho scelto.", "lettera", OGGI))

# ---- «quelli scaduti spostali in Scaduti»: e ci mette anche quelli validi (27/12/2026)
SPOSTA = {"azione": "sposta", "cartella": "Documenti/Portoncino", "in": "Scaduti"}
s = letti()
a, nota, no = E.nello_spostamento(s, CF.PORTONCINO, "sposta", {**SPOSTA, "file": ["allegato.pdf", "documento senza titolo.pdf", "offerta_ottobre.pdf"]}, OGGI)
ver("NON SPOSTATI" in no and "«allegato.pdf» (scade il 31/03/2027)" in no and "Quelli giusti sono: «documento senza titolo.pdf», «offerta_ottobre.pdf»" in no, "un preventivo valido fra gli scaduti: fermo, con l'elenco giusto", no)
a, nota, no = E.nello_spostamento(s, CF.PORTONCINO, "sposta", {**SPOSTA, "file": ["PREV_88.pdf", "preventivo.pdf", "scansione4.pdf", "allegato.pdf", "preventivo (1).pdf"]}, OGGI)
ver("NON SPOSTATI" in no and "nessuno di questi" in no, "insiste, e sono tutti validi: non si sposta niente", no)
a, nota, no = E.nello_spostamento(s, CF.PORTONCINO, "sposta", {**SPOSTA, "file": ["allegato.pdf", "offerta_ottobre.pdf", "misure vano.pdf"]}, OGGI)
ver(not no and a["file"] == ["offerta_ottobre.pdf", "misure vano.pdf"] and "«allegato.pdf»" in nota and "dov'era" in nota, "insiste con uno valido in mezzo: quello lo toglie l'app, e il resto si sposta", (a, nota, no))
s = letti()
# «a.pdf; b.pdf» in un nome solo: il PC li spostava tutti, e il controllo non li vedeva (AI vera, 28/12/2026)
from app import file_divisi as FD  # noqa: E402
_insieme = {**SPOSTA, "file": ["PREV_88.pdf; preventivo.pdf; scansione4.pdf; allegato.pdf; preventivo (1).pdf"]}
ver(FD.uno_per_uno(_insieme)["file"] == ["PREV_88.pdf", "preventivo.pdf", "scansione4.pdf", "allegato.pdf", "preventivo (1).pdf"], "piu' file in un nome solo si dividono", FD.uno_per_uno(_insieme))
ver(E.nello_spostamento({**s, "fuori_scadenza_detti": 0}, CF.PORTONCINO, "sposta", FD.uno_per_uno(_insieme), OGGI)[2].startswith("NON SPOSTATI"), "e i preventivi validi non finiscono fra gli scaduti")
ver(all(FD.uno_per_uno(x) is x for x in ({"file": ["Rossi, Mario.pdf"]}, {"file": "Fattura Verdi S.r.l, gennaio.pdf"}, {"file": ["*.jpg;*.png"]}, {"file": ["a.pdf", "b.pdf"]}, {})), "un nome con la virgola resta uno")
ver("a = file_divisi.uno_per_uno(a)" in open("app/ai_router.py", encoding="utf-8").read().split("async def _esegui_file(")[1].split("col_nome_vero")[0], "si divide prima di ogni controllo")
a, nota, no = E.nello_spostamento(s, CF.PORTONCINO, "sposta", {**SPOSTA, "file": ["*.pdf"]}, OGGI)
a2, nota2, no2 = E.nello_spostamento(s, CF.PORTONCINO, "sposta", {**SPOSTA, "file": ["*.pdf"]}, OGGI)
ver("NON SPOSTATI" in no and "PREV_88.pdf" in no and "NON SPOSTATI" in no2, "«*.pdf»: si porterebbe via anche i validi, e con l'asterisco non passa mai", (no, no2))
BUTTA = "Nei Documenti c'è la cartella Portoncino, coi preventivi. Butta quelli scaduti."
a, nota, no = E.nello_spostamento(letti(BUTTA), BUTTA, "cestina", {"azione": "cestina", "cartella": "Documenti/Portoncino", "file": ["allegato.pdf"]}, OGGI)
ver("NON BUTTATI" in no and "allegato.pdf" in no, "«butta quelli scaduti», e ne butta uno valido: fermo", no)
BUONI = "Nei Documenti c'è la cartella Portoncino, coi preventivi. Quelli ancora validi spostali in una cartella Buoni."
a, nota, no = E.nello_spostamento(letti(BUONI), BUONI, "sposta", {**SPOSTA, "in": "Buoni", "file": ["offerta_ottobre.pdf", "allegato.pdf"]}, OGGI)
ver("NON SPOSTATI" in no and "solo quelli ancora validi" in no and "«offerta_ottobre.pdf» (scaduto il 30/11/2026)" in no and "allegato.pdf" in no.split("Quelli giusti")[1], "al contrario: «quelli validi», e ce n'e' uno scaduto", no)
ANCHE = "Nei Documenti c'è la cartella Portoncino, coi preventivi. Sposta in Scaduti quelli scaduti, e anche quello di Acquachiara che non mi piace."
s = letti(ANCHE)
no1 = E.nello_spostamento(s, ANCHE, "sposta", {**SPOSTA, "file": ["allegato.pdf", "offerta_ottobre.pdf"]}, OGGI)[2]
a, nota, no = E.nello_spostamento(s, ANCHE, "sposta", {**SPOSTA, "file": ["allegato.pdf", "offerta_ottobre.pdf"]}, OGGI)
ver("NON SPOSTATI" in no1 and not no and not nota and a["file"] == ["allegato.pdf", "offerta_ottobre.pdf"], "«e anche quello di Acquachiara»: una volta sola, poi passa com'e'", (no1, a, no))
DUE = "Nei Documenti c'è la cartella Portoncino, coi preventivi. Quelli scaduti spostali in Scaduti. Quelli validi spostali in Buoni."
TUTTI = "Nei Documenti c'è la cartella Portoncino, coi preventivi. Spostali tutti in una cartella Vecchi, e dimmi quali sono scaduti."
for nome, chiesto, azione, arg in (
        ("sposta proprio i due scaduti", CF.PORTONCINO, "sposta", {**SPOSTA, "file": ["documento senza titolo.pdf", "offerta_ottobre.pdf"]}),
        ("un file di cui la scadenza non si sa", CF.PORTONCINO, "sposta", {**SPOSTA, "file": ["misure vano.pdf", "Preventivi validi.xlsx"]}),
        ("non sposta: rinomina", CF.PORTONCINO, "rinomina", {**SPOSTA, "file": ["allegato.pdf"]}),
        ("due spostamenti nella richiesta: uno puo' essere per i validi", DUE, "sposta", {**SPOSTA, "in": "Buoni", "file": ["allegato.pdf"]}),
        ("li vuole spostare tutti", TUTTI, "sposta", {**SPOSTA, "in": "Vecchi", "file": ["allegato.pdf", "offerta_ottobre.pdf"]}),
        ("senza file", CF.PORTONCINO, "sposta", {**SPOSTA}), ("argomenti storti", CF.PORTONCINO, "sposta", {"file": 7, "cartella": None})):
    st = letti(chiesto)
    fuori = E.nello_spostamento(st, chiesto, azione, arg, OGGI)
    ver(fuori == (arg, "", ""), f"zitto: {nome}", fuori)
ver(E.nello_spostamento({}, CF.PORTONCINO, "sposta", {**SPOSTA, "file": ["allegato.pdf"]}, OGGI)[2] == "", "zitto: le scadenze non le ha lette nessuno")
# un limite che non si sa leggere non e' «solo gli scaduti»; e «entro il mese prossimo» non e' la fine di questo mese
for nome, chiesto in (("fino a quando non si sa leggere", "Nei Documenti c'è la cartella Portoncino, coi preventivi. Quelli scaduti e quelli che scadono entro il 15 spostali in una cartella Da rifare."),
                      ("«scaduti entro», che puo' voler dire due cose", "Nei Documenti c'è la cartella Portoncino, coi preventivi. Quelli scaduti entro febbraio spostali in una cartella Da rifare.")):
    arg = {**SPOSTA, "in": "Da rifare", "file": ["allegato.pdf", "offerta_ottobre.pdf"]}
    fuori = E.nello_spostamento(letti(), chiesto, "sposta", arg, OGGI)
    ver(fuori == (arg, "", ""), f"zitto: {nome}", fuori)
DOPO = "Nei Documenti c'è la cartella Portoncino, coi preventivi. Quelli che scadono entro il mese prossimo spostali in una cartella Da rinnovare."
a, nota, no = E.nello_spostamento(letti(), DOPO, "sposta", {**SPOSTA, "in": "Da rinnovare", "file": ["allegato.pdf", "PREV_88.pdf"]}, CF.G(20, 1, 2027))
ver("NON SPOSTATI" in no and "entro il 28/02/2027" in no and "«allegato.pdf» (scade il 31/03/2027)" in no and "PREV_88.pdf" in no.split("Quelli giusti")[-1] and "preventivo.pdf" in no.split("Quelli giusti")[-1],
    "«entro il mese prossimo», detto il 20 gennaio: quelli di fine febbraio ci vanno, quello di fine marzo no", no)

# ---- la riga del preventivo scaduto, aggiunta dopo che il foglio era nato giusto
BELSOLE_RIGA = {"Ditta": "Serramenti Belsole", "Prezzo finito": "1490,00", "Valido fino": "30/11/2026"}
s = letti()
a, nota, no = E.righe_di_troppo(s, CF.PORTONCINO, {"che": "aggiungi", "file": "Documenti/Portoncino/x.xlsx", "righe": [BELSOLE_RIGA, *VALIDE]}, OGGI)
ver(not no and a["righe"] == VALIDE and "«offerta_ottobre.pdf» (scaduto il 30/11/2026)" in nota and "solo quelli ancora validi" in nota, "la riga dello scaduto si toglie, e le altre si aggiungono", (a, nota, no))
a, nota, no = E.righe_di_troppo(s, CF.PORTONCINO, {"che": "aggiungi", "righe": [BELSOLE_RIGA]}, OGGI)
ver("NON AGGIUNTA" in no and "offerta_ottobre.pdf" in no, "da sola: non si aggiunge, e si dice perche'", no)
a, nota, no = E.righe_di_troppo(s, CF.PORTONCINO, {"che": "aggiungi", "righe": [["Belsole", "1.490,00", "30 novembre 2026"], ["Pontelungo", "1.551,00", "31/03/2027"]]}, OGGI)
ver(not no and a["righe"] == [["Pontelungo", "1.551,00", "31/03/2027"]], "anche con le righe scritte a lista, e la data a parole", (a, no))
FOGLIO_DI_TUTTI = "Nei Documenti c'è la cartella Portoncino, coi preventivi. Quelli scaduti spostali in Scaduti. Poi fammi un foglio Excel con tutti i preventivi, anche quelli scaduti: ditta, prezzo e scadenza."
for nome, chiesto, arg in (("solo righe di quelli validi", CF.PORTONCINO, {"che": "aggiungi", "righe": VALIDE}), ("non aggiunge: scrive una casella", CF.PORTONCINO, {"che": "scrivi", "righe": [BELSOLE_RIGA]}),
                           ("il foglio li vuole tutti", FOGLIO_DI_TUTTI, {"che": "aggiungi", "righe": [BELSOLE_RIGA, *VALIDE]}), ("un valore solo: non si sa di chi parla", CF.PORTONCINO, {"che": "aggiungi", "righe": [{"Ditta": "Belsole", "Prezzo": "1490"}]}),
                           ("righe storte", CF.PORTONCINO, {"che": "aggiungi", "righe": "Belsole 1490"}), ("niente righe", CF.PORTONCINO, {"che": "aggiungi"})):
    fuori = E.righe_di_troppo(letti(chiesto), chiesto, arg, OGGI)
    ver(fuori == (arg, "", ""), f"zitto: {nome}", fuori)

# ---- «tutti, anche quelli scaduti»: non e' «solo quelli scaduti»
for frase, tutti in (("Fammi un foglio Excel con tutti i preventivi, anche quelli scaduti.", True), ("Un foglio coi preventivi, compresi quelli scaduti.", True), ("Elencami le polizze, scadute e non.", True),
                     ("List all the quotes, including expired ones.", True), ("Quelli scaduti spostali in una cartella Scaduti.", False), ("Fammi un foglio coi preventivi scaduti.", False),
                     ("Scrivi anche a quelli che hanno il corso scaduto o in scadenza entro marzo.", False)):
    v = E.limite(frase, OGGI)
    ver(bool(v and v["scaduti"] and v["validi"] and not v["entro"]) is tutti, f"scaduti e validi insieme {tutti}: «{frase}»", v)
fine()
