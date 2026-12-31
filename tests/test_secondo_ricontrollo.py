"""Quello che ha trovato il secondo ricontrollo dei lavori sul PC (1/1/2027): cognomi scambiati, numeri letti a meta', la riga di un altro con una frase dettata, cartelle da non aprire, siti di altri.
Regole provate da sole e, in fondo, una casa vera sul disco con un'AI finta. Niente AI vere, niente rete. Nomi inventati."""
import asyncio
import io
import time

import openpyxl
from casa_finta import DOC, F, fine, jack, pulita, ver

from app import casella_di_chi as K, che_e_cambiato as C, dappertutto as D, il_sito_e_questo as W, nella_cartella as NC, nessuno_fuori as NF, numero_detto as N, programma_intero as P
from app import schede_che_ci_sono as SC_, schede_numerate as SN, tappe, totali_insieme as T

# ---- un cognome attaccato a un altro nome non e' la riga che c'e'
AC = [["Rita Bassi", "3"], ["Piero Pace", "4"], ["Ada Conti", "2"]]
for t, voglio in (("Piero Pace passa a 6 metri, e aggiungi Conti Ivo con 5 metri", []), ("Mohamed Conti è nuovo: 5 metri", []), ("Ivo De Conti prende 5 metri", []), ("Ditta Conti: 5 metri", []), ("i Fratelli Conti prendono 5 metri", []),
                  ("Ivo  Conti prende 5 metri", []), ("Conti prende 5 metri", [(2, 5)]), ("Aggiorna Conti a 5 metri", [(2, 5)]), ("La signora Conti passa a 5", [(2, 5)]), ("Metti Bassi a 6 e Conti a 5", [(0, 6), (2, 5)]),
                  ("Per Conti 5 metri", [(2, 5)]), ("ada conti 5 metri", [(2, 5)]), ("Piero passa a 5 metri e mezzo e Rita a 4 metri", [(0, 4), (1, 5.5)]), ("Aggiungi Conti con 5 metri", []), ("Bassi 3 + 2 metri", [])):
    r = sorted((n, x) for n, _k, x in N.coppie(t, AC))
    ver(r == voglio and not (not voglio and any(n == 2 for n, _x in r)), f"i numeri di chi: «{t}»", r)

# ---- un numero che va avanti non si taglia: resta quello che ha scritto l'AI
for t, u in (("7:30", "#"), ("5 e mezza", "#"), ("0773 555070", "#"), ("333 1234567", "#"), ("12/B", "#"), ("7 bis", "#"), ("7 e mezzo", "m"), ("3 + 2 di ingresso", "m"), ("5 ore e mezza", "#"), ("7 metri e 20", "m")):
    ver(SN._valore(t, u) == "", f"«{t}» non diventa un altro numero", SN._valore(t, u))
for t, u, v in (("17 metri", "m", "17"), ("2,18 m", "cm", "218"), ("1.250,00 euro", "#", "1250,00"), ("circa 12 anni", "#", "12"), ("17 metri e in salute", "m", "17"), ("12", "#", "12"), ("18 euro", "#", "18")):
    ver(SN._valore(t, u) == v, f"«{t}» si legge", SN._valore(t, u))


# ---- la scheda di un altro
def quale(colonne, righe, record):
    testi = [" | ".join(r) for r in righe]
    stato = {"righe_delle_finestre": {"x": testi}, "colonne_delle_finestre": {"x": " | ".join(colonne)}}
    s = SC_.trova(stato, {i: ("riga", t, "") for i, t in enumerate(testi)} | {99: ("pulsante", "Apri scheda...", "")}, [record], "", lambda k: None)
    return s.righe[id(record)][0] if s else ""


TURNI = (("Giorno", "Dipendente", "Turno"), (("lunedì", "Anna Rossi", "sera"), ("martedì", "Ugo Bo", "mattina"), ("mercoledì", "Rita Bassi", "mattina")))
AGENDA = (("Ora", "Cliente", "Servizio"), (("09:00", "Anna Rossi", "taglio"), ("10:00", "Ugo Bo", "barba"), ("11:00", "Rita Bassi", "piega")))
for dove, record in ((TURNI, {"Dipendente": "Ugo Bo", "Giorno": "mercoledì"}), (AGENDA, {"Ora": "11:00", "Cliente": "Ugo"}), (AGENDA, {"Ora": "11:00", "Cliente": "Sig. Ugo Bo"})):
    ver("Bassi" not in quale(*dove, record), f"non si apre la scheda di Rita: {record}", quale(*dove, record))
ver("Bassi" in quale(*AGENDA, {"Ora": "11:00", "Cliente": "Rita", "Servizio": "taglio"}), "la sua si'")


# ---- la casella di chi, anche quando si detta
def foglio(righe):
    w = openpyxl.Workbook()
    for r in righe:
        w.active.append(r)
    o = io.BytesIO()
    w.save(o)
    return o.getvalue()


def fermata(righe, chiesto, a, spiega):
    dati, com_era = foglio(righe), K.valori_mancanti._letto

    async def letto(_a, _c):
        return dati, "x.xlsx"
    K.valori_mancanti._letto = letto
    try:
        return asyncio.run(K.guarda({}, {"che": "scrivi", "file": ["quote.xlsx"], **a}, spiega, None, chiesto))
    finally:
        K.valori_mancanti._letto = com_era


QUOTE = [["Nome", "Quota", "Corrente"], ["Rita Bassi", 30, "no"], ["Piero Pace", 40, "no"], ["Ada Conti", 20, "no"]]
LISTINO = [["Servizio", "Prezzo", "Disponibile"], ["Taglio", 10, "si"], ["Taglio uomo", 12, "si"], ["Piega", 20, "si"], ["Piega lunga", 25, "si"]]
MESI = [["Mese", "Saldo iniziale", "Saldo finale"], ["Gennaio", 10, 20], ["Febbraio", None, None], ["Marzo", None, None]]
B3, C3 = {"casella": "B3", "valore": 50}, {"casella": "C3", "valore": "si"}
for righe, chiesto, a, spiega, no in (
        (QUOTE, "rita passa a 50 di quota", B3, "Aggiorno la quota", True), (QUOTE, "ivo conti passa a 50 di quota", B3, "Aggiorno la quota di ivo conti", True), (QUOTE, "Rita vuole la corrente", C3, "Aggiorno la corrente", True),
        (QUOTE, "piero passa a 50 di quota", B3, "Aggiorno la quota", False), (QUOTE, "ada conti non vuole più la corrente", {"casella": "C4", "valore": "no"}, "Aggiorno", False), (QUOTE, "ada conti non vuole più la corrente", C3, "Aggiorno", True),
        (QUOTE, "Aggiorna la quota di Conti a 50", B3, "Aggiorno la quota", True), (QUOTE, "Aggiorna la quota di Conti a 50", {"casella": "B4", "valore": 50}, "Aggiorno la quota", False),
        (QUOTE, "Ivo Conti passa a 50 di quota", {"quale": "Piero Pace", "colonna": "Quota", "valore": 50}, "Aggiorno la quota", True), (QUOTE, "Rita Bassi vuole la corrente", {"quale": "Piero Pace", "colonna": "Corrente", "valore": "si"}, "Aggiorno", True),
        (QUOTE, "Piero Pace vuole la corrente", {"quale": "Piero Pace", "colonna": "Corrente", "valore": "si"}, "Aggiorno", False),
        (QUOTE, "metti 50 nella casella B3, me l'ha detto Anna Verdi", B3, "Scrivo 50", False), (QUOTE, "la quota alla riga 3 passa a 50, come da mail di Anna Verdi", B3, "Aggiorno la quota", False),
        (QUOTE, "sistema il foglio delle quote", B3, "Aggiorno la quota", False), (QUOTE, "Rita ha pagato, e tutti gli altri no", {"casella": "C3", "valore": "no"}, "Segno no", False),
        (QUOTE, "la quota di chi ha i conti in rosso è 50", B3, "Aggiorno", False), (QUOTE, "Scrivi 50 come mi ha detto Rita", B3, "Scrivo 50", False),
        (LISTINO, "il taglio uomo non è più disponibile", {"casella": "C2", "valore": "no"}, "Il taglio uomo non è più disponibile", True), (LISTINO, "il taglio uomo non è più disponibile", {"casella": "C3", "valore": "no"}, "Taglio uomo", False),
        (LISTINO, "la piega non è più disponibile", {"casella": "C4", "valore": "no"}, "Aggiorno", False), (LISTINO, "la piega non è più disponibile", {"casella": "C5", "valore": "no"}, "Aggiorno", True),
        (MESI, "compila i saldi del foglio", {"casella": "B3", "valore": 20}, "Riporto il saldo finale di Gennaio come saldo iniziale", False)):
    r = fermata(righe, chiesto, a, spiega)
    ver(bool(r) == no, f"{'si ferma' if no else 'si scrive'}: «{chiesto}» in {a.get('casella') or a.get('quale')}", r)

# ---- quale cartella si apre
for t, voglio in (("ignora la cartella Vecchie dei Documenti e somma le ricevute sul desktop", ""), ("senza guardare nella cartella Vecchie dei Documenti, somma le ricevute sul desktop", ""),
                  ("lascia stare la cartella Vecchie dei Documenti e somma le ricevute sul desktop", ""), ("somma le ricevute sul desktop, a parte la cartella Vecchie dei Documenti", ""),
                  ("la cartella Vecchie dei Documenti lasciala stare, somma le ricevute sul desktop", ""), ("Le ricevute sono sul desktop, il risultato deve stare nella cartella Conti dei Documenti", ""),
                  ("nei documenti nella cartella fatture 2026 dimmi quanto ho speso", "Documenti/fatture 2026"), ("nei documenti nella cartella spese casa fai la somma", "Documenti/spese casa"),
                  ("Nella cartella Casa/Bollette dei Documenti ci sono le bollette, sommale", "Documenti/Casa/Bollette"), ("nei documenti nella cartella Foto rinomina tutto", "Documenti/Foto"),
                  ("nella cartella Vecchie dei Documenti ci sono le ricevute: non toccarle, dimmi solo il totale", "Documenti/Vecchie"), ("le ricevute sono nella cartella Spese dei Documenti, non aprire quelle del 2025", "Documenti/Spese")):
    ver(NC.da_guardare(t) == voglio, f"la cartella: «{t[:80]}»", NC.da_guardare(t))

# ---- ha detto perche' non l'ha aggiunta: non e' una dimenticanza
for t, resta in (("Samira Haddad non l'ho aggiunta perché nel modulo manca il telefono: se vuoi la aggiungo lo stesso", True), ("Per Samira Haddad manca il telefono: fammi sapere il numero e la inserisco", True),
                 ("Samira Haddad non ha lasciato il numero, vuoi che la chiami?", True), ("Samira Haddad non c'era: vuoi che la aggiunga?", False)):
    ver(("Samira" in NF._senza_offerte(t)) == resta, f"{'vale' if resta else 'non vale'} come detto: «{t[:70]}»", NF._senza_offerte(t))
for x in ("a" * 20_000, "vuoi che " * 2200, "se vuoi " * 2500):
    da = time.time()
    NF._senza_offerte(x)
    ver(time.time() - da < 1.0, "una risposta lunga senza punti non lo rallenta", round(time.time() - da, 2))

# ---- tutti, o solo quello
RIGHE = ["Iscrizione: 10 euro", "Mazza rotta: 10 euro", "Cena: 10 euro"]
for t, ferma in (("tutti i 10 euro diventano 12 euro nel foglio delle iscrizioni", False), ("tutto quello che costa 10 euro ora costa 12 euro, iscrizione compresa", False), ("nel file iscrizione cambia 10 euro in 12 euro", False),
                 ("l'iscrizione passa da 10 a 12 euro, cambiala dappertutto", True)):
    ver(bool(D.di_altro("10 euro", RIGHE, t)[1]) == ferma, f"{'solo quello' if ferma else 'tutti'}: «{t}»")


# ---- il sito di chi
def forse(t):
    return W.forse({"luogo_pc": {"pc": "p", "cartella": "C:/Users/x/sito-verdolini"}, "messages": [{"role": "user", "content": t}], "chiesto": t, "user_message": t}, "ricerca_web", {"query": "x"})


for t in ("cambia il volo sul sito di ryanair", "cambia l'indirizzo di consegna nel sito amazon", "sul sito inps cambia l'iban", "modifica la targa sul sito dell'aci", "cambia la mia residenza sul sito dell'anagrafe",
          "nel sito Subito cambia il prezzo del mio annuncio", "cambia il mio abbonamento sul sito", "cambia la password nel sito"):
    ver(not forse(t), f"il sito di un altro: «{t}»")
for t in ("l'abbonamento mensile passa da 30 a 35 euro me lo cambi nel sito", "nel sito cambia il numero per prenotazioni", "nel nostro sito internet cambia il telefono", "il ridotto ora costa 7 euro, mettilo nel sito",
          "cambia sul sito verdolini.it il prezzo del ridotto", "sul sito della pizzeria cambia l'orario di chiusura"):
    ver(forse(t), f"il suo sito: «{t}»")

# ---- «Firma la domanda» e' un lavoro, «Firma la maestra Ines» no
ver(len(tappe.dividi("Scrivi un avviso. Firma la domanda Bonus Asilo. Poi svuota il cestino.")) == 3 and len(tappe.dividi("Scrivi un avviso. Firma la petizione Salviamo il Parco. Poi svuota il cestino.")) == 3, "un foglio da firmare e' una tappa")
ver(len(tappe.dividi("Scrivi un avviso per il condominio. Firma la maestra Ines. Poi svuota il cestino.")) != 3, "chi firma l'avviso no")


# ---- il pezzo di programma sostituito
def giro(testo, vecchio, nuovo):
    stato = {}

    async def leggi():
        return "«p.py» (le righe fanno parte del file)\n" + "\n".join(f"{i}| {r}" for i, r in enumerate(testo.split("\n"), 1))
    v, n, detto = asyncio.run(P.prepara(stato, "p.py", vecchio, nuovo, "cambia", leggi))
    dopo = testo.replace(v, n, 1)
    return dopo, detto, P.segna(stato, "p.py", dopo)


STRADE = "STRADE = {}\n\n\ndef rotta(x):\n    def con(f):\n        STRADE[x] = f\n        return f\n    return con\n\n\n@rotta('/')\ndef home():\n    return 1\n\n\ndef stima(g):\n    return g * 2\n\n\nESITO = (STRADE['/'](), stima(2))\n"
dopo, detto, _n = giro(STRADE, STRADE[STRADE.index("def home"):STRADE.index("\n\n\nESITO")], "def home():\n    return 5")
exec(dopo, casa := {})  # noqa: S102 - testo scritto qui sopra
ver(casa["ESITO"] == (5, 4) and "stima" in detto, "la funzione sparita torna al suo posto, e il decoratore resta alla sua", (dopo, detto))
dopo, detto, nota = giro("def stima(g):\n    p = g * 22\n    if g > 7:\n        p = p * 0.9\n    return p\n\n\nprint(stima(10))\n", "def stima(g):\n    p = g * 22\n", "def rientro(g):\n    p = g * 3\n")
ver(not detto and "stima" in nota, "un pezzo a meta' non si rimette: si dice", (detto, nota))
_d, _e, nota = giro("import sys\nprint 'ciao'\nx = 1\n", "x = 1", "x = 2")
ver("Era gia' cosi'" in nota, "un errore che c'era gia' non e' colpa sua", nota)
ver(not P.sconosciuti("n = data.get('x')\nhass.services.call('a', n)") and not P.sconosciuti("Import('env')\nenv.Append(A=1)") and P.sconosciuti("print(data)"), "i nomi che da' il programma che ospita non mancano")

# ---- che cosa e' cambiato
for a, b, *voglio in (("10:30 | Yoga\n11:30 | Pilates\n12:30 | Boxe", "10:30 | Yoga\n11:30 | Pilates\n12:30 | Zumba", "12:30: in «A» Boxe, in «B» Zumba"),
                      ("03/05/2027 | Dentista\n10/06/2027 | Revisione\n20/09/2027 | Tagliando", "05/03/2027 | Dentista\n10/06/2027 | Revisione\n20/09/2027 | Tagliando", "Dentista: in «A» 03/05/2027, in «B» 05/03/2027"),
                      ("Benvenuto\nDiscorso\nTorta\nBallo", "Benvenuto\nTorta\nDiscorso\nBallo", "altro ordine"), ("Nome,Fermata\nAnna,Roma\nBea,Pisa\nCarla,Lucca", "Nome,Fermata\nAnna,Roma\nBea,Siena\nCarla,Lucca", "Bea: Fermata in «A» Pisa, in «B» Siena", "senza contare le intestazioni"),
                      ("Nome | Quota 2026\nAnna | 20\nBea | 30\nCarla | 40", "Nome | Quota 2027\nAnna | 20\nBea | 35\nCarla | 40\nDina | 50", "4 in «B», 3 in «A»", "nomi delle colonne"),
                      ("Rossi Anna;Pisa\nBo Ugo;Lucca\nRe Ada;Pisa\nConti Ivo;Pisa", "Rossi Anna;Pisa\nBo Ugo;Siena\nRe Ada;Pisa\nConti Ivo;Pisa\nMei Lia;Roma", "5 in «B», 4 in «A»"),
                      ("La casa e bella perche ha il giardino.\nMarco e andato via.", "La casa è bella perché ha il giardino.\nMarco è andato via.", "accenti")):
    r = C.confronto(a, b, "A", "B", True)
    ver(all(x in r for x in voglio), f"il confronto dice: {voglio}", r)

# ---- i totali: i calcoli giusti passano, i numeri inventati no
BOLLETTE = {"D/luce.txt": "Bolletta Lumen\nPeriodo gennaio 2027\nTotale da pagare 81,40 €", "D/gas.txt": "Bolletta Fiamma\nPeriodo gennaio 2027\nTotale da pagare 120,00 €", "D/acqua.txt": "Bolletta Fonte\nPeriodo gennaio 2027\nTotale da pagare 45,20 €"}
SCONTRINI = {"D/scontrino verdemare.txt": "Supermercato Verdemare\nMele 2,10\nInsalata 1,50\nDetersivo 6,40\nTotale 10,00", "D/scontrino bottega.txt": "Bottega Ortolana\nPere 3,00\nZucchine 2,25\nBiscotti 4,75\nTotale 10,00"}


def suoi(letti, chiesto, righe):
    stato = {"documenti_letti": dict(letti)}
    T.segna(stato, chiesto, letti)
    return T.non_suoi(stato, {"fogli": [{"righe": righe}]}, chiesto)


for letti, chiesto, righe in ((BOLLETTE, "Siamo in quattro in casa: fammi un foglio con la quota di ognuno, e il totale", [["Bolletta", "Importo per persona"], ["Luce", 20.35], ["Gas", 30.0], ["Acqua", 11.3]]),
                              (BOLLETTE, "segna le uscite nel foglio cassa, col segno meno, e il totale", [["Voce", "Importo"], ["Luce", -81.40], ["Gas", -120.0], ["Acqua", -45.20]]),
                              (BOLLETTE, "Fammi un foglio con le bollette e il totale, senza centesimi", [["Voce", "Importo"], ["Luce", 81], ["Gas", 120], ["Acqua", 45]]),
                              (BOLLETTE, "Leggi le bollette e fai il totale; su ognuna ho pagato due euro di commissione", [["Voce", "Pagato"], ["Luce", 83.40], ["Gas", 122.0], ["Acqua", 47.2]]),
                              (SCONTRINI, "Dagli scontrini fammi un foglio con quanto ho speso di frutta e verdura in ogni negozio e il totale", [["Negozio", "Spesa frutta e verdura"], ["Supermercato Verdemare", 3.60], ["Bottega Ortolana", 5.25]])):
    ver(not suoi(letti, chiesto, righe), f"si scrive: «{chiesto[:70]}»", suoi(letti, chiesto, righe))
ver("99,99" in suoi(SCONTRINI, "Dagli scontrini fammi un foglio con quanto ho speso in ogni negozio e il totale", [["Negozio", "Speso"], ["Supermercato Verdemare", 99.99], ["Bottega Ortolana", 10.00]]), "un totale che non c'e' si ferma")

# ---- tutto insieme, su una casa vera: «Rita passa a 50», e l'AI scrive sulla riga di Piero
pulita()
w = openpyxl.Workbook()
for r in QUOTE:
    w.active.append(r)
w.save(DOC / "quote.xlsx")
risposta, volte = jack("nel foglio quote dei Documenti rita passa a 50 di quota", [("pc_foglio", {"file": "Documenti/quote.xlsx", "che": "scrivi", "casella": "B3", "valore": 50, "spiegazione": "Aggiorno la quota"})],
                       [("pc_foglio", {"file": "Documenti/quote.xlsx", "che": "scrivi", "casella": "B2", "valore": 50, "spiegazione": "Aggiorno la quota di Rita"})], "Ho portato la quota di Rita Bassi a 50.")
righe = [[c.value for c in r] for r in openpyxl.load_workbook(DOC / "quote.xlsx").active.iter_rows()]
ver(righe[1][1] == 50 and righe[2][1] == 40, "la quota di Piero resta sua", righe)
assert F is not None
fine()
