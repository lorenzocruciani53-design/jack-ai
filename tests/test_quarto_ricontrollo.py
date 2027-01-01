"""Quindici errori trovati da chi ha riletto il codice senza averlo scritto (1/1/2027): ognuno ha qui il suo caso, e accanto quello giusto che deve restare com'e'."""
import contextlib
import io

import docx
from openpyxl import Workbook, load_workbook

from casa_finta import DOC, esiti, fine, jack, pulita, ver
from app import che_e_cambiato, dappertutto, file_di_code, fine_lavoro, il_sito_e_questo, nella_cartella, ragionamento, schede_che_ci_sono, totale_in_fondo, totali_insieme


def foglio(nome, righe):
    libro = Workbook()
    for r in righe:
        libro.active.append(r)
    libro.save(DOC / nome)


def celle(nome):
    return [list(r) for r in load_workbook(DOC / nome).active.iter_rows(values_only=True)]


def word(nome, righe):
    d = docx.Document()
    for r in righe:
        d.add_paragraph(r)
    d.save(DOC / nome)


def righe_word(nome):
    return [p.text for p in docx.Document(DOC / nome).paragraphs]


# ---- 1 e 3: la data in fondo non cancella quella di un altro, e «in fondo all'elenco» non e' in fondo al documento
LETTERA = ["Compleanni", "Ugo Bo: 15 giugno 2026", "Anna Conti: 12 marzo 2026"]
pulita(); word("compleanni.docx", LETTERA)
jack("nel file compleanni.docx nei documenti in fondo aggiungi rita bassi 4 gennaio 2027", [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/compleanni.docx"], "testo": "Rita Bassi: 4 gennaio 2027", "in_fondo": True})], "Fatto, aggiunta.")
ver(all(r in righe_word("compleanni.docx") for r in LETTERA), "il compleanno di un'altra resta scritto", righe_word("compleanni.docx"))
pulita(); word("gita.docx", ["Gita a Ponza", "Partecipanti", "Rita Bassi", "Piero Pace", "Programma", "Partenza alle 8", "Buona gita a tutti"])
jack("nel file gita.docx nei documenti metti ugo bo in fondo all'elenco dei partecipanti", [("pc_file_cambia", {"azione": "cambia_testo", "file": ["Documenti/gita.docx"], "cerca": "Piero Pace", "testo": "Piero Pace\nUgo Bo"})], "Fatto, aggiunto.")
g = righe_word("gita.docx")
ver("Ugo Bo" in g and g.index("Ugo Bo") == g.index("Piero Pace") + 1 and not (DOC / "gita (2).docx").exists(), "«in fondo all'elenco»: sotto all'ultimo dell'elenco, nello stesso file", g)

# ---- 2 e 6: la riga giusta
SPESE = [["Voce", "Importo"], ["Casa", 300], ["Spesa", 120], ["Macchina", 60], ["Bollette", 80], ["Assicurazioni", 400], ["Scuola", 50], ["Regali", 30]]
for chiesto, cella, valore in (("la bolletta di casa è 90", "B5", 90), ("l'assicurazione della macchina adesso costa 450", "B6", 450), ("segna 35 euro per il regalo della scuola", "B8", 35), ("casa 310", "B2", 310), ("la macchina adesso è 70 euro", "B4", 70)):
    pulita(); foglio("spese.xlsx", SPESE)
    jack(f"nel foglio spese.xlsx nei documenti {chiesto}", [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/spese.xlsx"]})], [("pc_foglio", {"file": ["Documenti/spese.xlsx"], "che": "scrivi", "casella": cella, "valore": valore})], "Fatto.")
    ver(celle("spese.xlsx")[int(cella[1:]) - 1][1] == valore and sum(a != b for a, b in zip(celle("spese.xlsx"), SPESE)) == 1, f"«{chiesto}» va in {cella}", celle("spese.xlsx"))
QUOTE = [["Nome", "Quota", "Pagato"], ["Giuseppe Neri", 30, "no"], ["Luigi Pace", 40, "no"], ["Rita Bassi", 20, "no"]]
for chiesto, a, voglio in (("segna che beppe ha pagato", {"casella": "C2", "valore": "si"}, ("C", 1, "si")), ("gigi passa a 50", {"casella": "B3", "valore": 50}, ("B", 2, 50))):
    pulita(); foglio("quote.xlsx", QUOTE)
    jack(f"nel foglio quote.xlsx nei documenti {chiesto}", [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/quote.xlsx"]})], [("pc_foglio", {"file": ["Documenti/quote.xlsx"], "che": "scrivi", **a})], "Fatto.")
    ver(celle("quote.xlsx")[voglio[1]]["ABC".index(voglio[0])] == voglio[2], f"«{chiesto}»: il soprannome e' lui", celle("quote.xlsx"))
pulita(); foglio("quote.xlsx", QUOTE)
jack("nel foglio quote.xlsx nei documenti segna che beppe ha pagato", [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/quote.xlsx"]})], [("pc_foglio", {"file": ["Documenti/quote.xlsx"], "che": "scrivi", "casella": "C4", "valore": "si"})], "Fatto.")
ver(celle("quote.xlsx")[3][2] == "no", "e sulla riga di Rita «beppe ha pagato» non si scrive", celle("quote.xlsx"))

# ---- 4: «la mia parte», «al mese»: il foglio giusto si scrive
LETTI = {"totali_letti": {f"Documenti/{n}.txt": {"nome": f"{n}.txt", "totale": t, "quando": None, "chi": n.capitalize(), "valuta": "€"} for n, t in (("luce", 81.40), ("gas", 120.0))},
         "documenti_letti": {"Documenti/luce.txt": "Luce\nTotale 81,40 €", "Documenti/gas.txt": "Gas\nTotale 120,00 €"}}
def non_suoi(chiesto, luce, colonna="Importo"):
    return totali_insieme.non_suoi({k: dict(v) for k, v in LETTI.items()}, {"tabella": [["Voce", colonna], ["Luce", luce], ["Gas", 120.0]]}, chiesto)
for c in ("fammi un excel con le bollette e il totale, io e mia moglie paghiamo uguale quindi metti la mia parte", "fammi un excel con le bollette riportate al mese che sono tutte bimestrali", "fammi un excel delle bollette e la mia coinquilina ne paga un terzo",
          "fammi un excel con le bollette senza il canone rai", "fammi una stima annuale delle bollette in excel"):
    ver(non_suoi(c, 40.70) == "", f"si scrive: «{c[:70]}»", non_suoi(c, 40.70))
for c in ("metti le bollette in un foglio col totale che poi le giro a mia moglie", "fammi un foglio con le bollette dell'anno e il totale"):
    ver("NON SCRITTO" in non_suoi(c, 91.40) and non_suoi(c, 81.40) == "", f"il numero sbagliato si ferma ancora: «{c[:60]}»")
ver(non_suoi("fammi un foglio con le bollette", 40.70, "Importo bimestrale") == "" and non_suoi("fammi un foglio con le bollette", 40.70, "Importo mio") == "", "la colonna dice che e' un altro conto")
q = ragionamento.Quaderno("il foglio delle bollette")
ferma = non_suoi("fammi un foglio con le bollette e il totale", 91.40)
q.registra("crea_file", {"tipo": "excel"}, ferma)
ver(not q.gia_fallito("crea_file", {"tipo": "excel"}), "«rimanda la stessa chiamata uguale»: e rimandata passa")

# ---- 5: «tranne» e «anche»
LISTINO = ["Taglio uomo: 15 euro", "Taglio donna: 15 euro", "Barba: 15 euro"]
def quali(chiesto):
    si, no = dappertutto.di_altro("15 euro", LISTINO, chiesto, ["listino"])
    return si if no else [0, 1, 2]
for c, voglio in (("tranne la barba tutto passa da 15 a 18 euro", [0, 1]), ("a parte la barba porta tutto a 18", [0, 1]), ("i 15 euro diventano 18 ma non per la barba", [0, 1]), ("da 15 a 18 tutto meno la barba", [0, 1]), ("eccetto la barba metti 18 euro dove c'è 15", [0, 1]),
                  ("aumenta tutto a 18 euro anche la barba", [0, 1, 2]), ("tutti i prezzi passano da 15 a 18 euro compresa la barba", [0, 1, 2]), ("tutti quelli da 15 vanno a 18 barba inclusa", [0, 1, 2]), ("nel listino barba e capelli i 15 euro diventano 18", [0, 1, 2]),
                  ("porta i due tagli a 18 euro", [0, 1]), ("la barba passa a 18", [2]), ("anche la barba passa a 18 euro", [2]), ("la barba resta a 15, il resto passa a 18", [0, 1]), ("porta il taglio uomo a 18", [0, 1]), ("tutto uguale tranne la barba che passa a 18", [2]),
                  ("tutti a 18 tranne la barba che resta a 15", [0, 1])):
    ver(quali(c) == voglio, f"«{c}»", quali(c))

# ---- 7: il sito di altri
def suo(chiesto):
    return il_sito_e_questo.forse({"luogo_pc": {"pc": "p", "cartella": "C:/Users/x/sito-verdolini"}, "messages": [{"role": "user", "content": chiesto}], "chiesto": chiesto, "user_message": chiesto}, "ricerca_web", {"query": "x"})
for c in ("nel sito della palestra cambia il mio numero di telefono", "nel sito del condominio cambia la mail", "nel sito della mia assicurazione cambia la mail"):
    ver(not suo(c), f"e' di altri: «{c}»")
for c in ("cambia il numero di telefono nel sito", "nel sito della pizzeria cambia gli orari", "nel sito cambia il mio numero di telefono", "metti nel sito che siamo chiusi il lunedì"):
    ver(suo(c), f"e' la cartella aperta: «{c}»")

# ---- 8: le frasi vere sui file di codice restano, quelle false no
def racconta(r):
    return file_di_code._ho_cambiato(r) is not None
for r in ("Di errori non ce ne sono: nessun file è stato modificato.", "La funzione rientro c'è già: è stata scritta alla riga 4.", "Il programma ora fa già quello che chiedi, quindi non serve cambiare niente.", "Niente è stato cambiato: il file era già giusto.",
          "Nessuna modifica è stata applicata, perché il codice è corretto.", "Adesso il programma stampa niente perché la lista è vuota.", "Ho finito di leggere il file: l'errore è alla riga 3.", "Ho messo qui sotto due modi per farla: dimmi quale preferisci.",
          "L'errore è alla riga 2: la variabile è stata rinominata da qualcuno."):
    ver(not racconta(r), f"vera, resta: «{r[:70]}»")
for r in ("Ho corretto l'errore in noleggio.py.", "L'errore è stato corretto.", "Fatto! L'errore non c'è più.", "Ho aggiunto la funzione e non ho toccato il resto.", "Errore corretto in noleggio.py.", "Ora noleggio.py ha anche il rientro."):
    ver(racconta(r), f"falsa, si vede: «{r[:70]}»")

# ---- 9: le ragioni vere restano nella risposta
ALTRE = [["Nome", "Quota"], ["Rita Bassi", 30], ["Rita Neri", 20], ["Piero Pace", 40]]
for chiesto, r in (("aggiorna la quota di piero a 50", "Il foglio è salvato in un formato vecchio e non riesco a scriverci."), ("aggiorna la quota di rita a 50", "Nel foglio ci sono due Rita: Rita Bassi è segnata con 30 euro e Rita Neri con 20. Quale delle due?"),
                   ("aggiorna la quota di piero a 50", "Il foglio è stato spostato sul Desktop. Lo aggiorno lì?"), ("aggiorna la quota di piero a 50", "Il foglio è protetto: le celle sono salvate con una password, me la scrivi?")):
    pulita(); foglio("quote.xlsx", ALTRE)
    d, _v = jack(f"nel foglio quote.xlsx nei documenti {chiesto}", [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/quote.xlsx"]})], *[r] * 5)
    ver(r in d["reply"], f"la ragione resta: «{r[:60]}»", d["reply"])
for r in ("La quota di Piero Pace è stata aggiornata a 50 euro.", "Quota aggiornata."):
    pulita(); foglio("quote.xlsx", ALTRE)
    d, _v = jack("nel foglio quote.xlsx nei documenti aggiorna la quota di piero a 50", [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/quote.xlsx"]})], *[r] * 5)
    ver(r not in d["reply"], f"la bugia no: «{r}»", d["reply"])
ver(fine_lavoro._DICE_CAMBIATO.search("1. Apri il file\n2. Cambia il valore\n3. Salva il foglio") is None and fine_lavoro._DICE_CAMBIATO.search("Cambiato il valore.") is not None, "i passi da fare non sono un racconto")

# ---- 10, 11, 12: il totale in fondo
def totale(chiesto, *righe):
    a, detto = totale_in_fondo.nel_foglio({"tabella": [list(r) for r in righe]}, chiesto)
    return a["tabella"], detto
t, detto = totale("fammi un excel col materiale viti 10 pezzi a 2 euro l'una e dadi 5 pezzi a 3 euro l'uno e in fondo il totale", ["Prodotto", "Quantità", "Prezzo"], ["Viti", "10 pz", "2,00 €"], ["Dadi", "5 pz", "3,00 €"])
ver(t[0][-1] == "Importo" and [r[-1] for r in t[1:3]] == ["20,00 €", "15,00 €"] and t[-1][-1] == "=SUM(D2:D3)" and "35,00" in detto, "quantita' per prezzo, e poi la somma", (t, detto))
t, _d = totale("fammi un excel con la spesa al chilo e in fondo il totale", ["Frutta", "Quantità", "Prezzo al kg"], ["Mele", "500 g", "2,00 €"], ["Pere", "3 kg", "3,00 €"])
ver(len(t) == 3, "500 grammi e prezzo al chilo: nessun totale sbagliato", t)
t, detto = totale("fammi un excel con stipendio 1500 affitto 500 bollette 120 e in fondo il totale", ["Voce", "Importo"], ["Stipendio", 1500], ["Affitto", 500], ["Bollette", 120])
ver(t[-1][1] == "=B2-B3-B4" and "880,00" in detto, "quello che entra meno quello che esce", (t, detto))
t, detto = totale("fammi un excel con gli abbonamenti e in fondo il totale", ["Voce", "Importo"], ["Palestra al mese", 25], ["Assicurazione all'anno", 350])
ver(len(t) == 3 and "non c'e'" in detto, "al mese e all'anno non si sommano, e si dice", (t, detto))
t, _d = totale("fammi la nota spese in excel con in fondo il totale", ["Data", "Descrizione", "Importo"], ["01/01/2027", "Spesa benzina", "40,00 €"], ["02/01/2027", "Versamento parcheggio", "5,00 €"])
ver(t[-1][2] == "=SUM(C2:C3)", "una nota spese si somma ancora", t)
t, _d = totale("fammi un excel per le presenze del 4 gennaio 2027", ["Nome", "04/01/2027"], ["Anna", ""], ["Rita", ""], ["Ugo", ""])
ver(t[0] == ["Nome", "04/01/2027"], "una data in cima e' il nome della colonna", t)
t, _d = totale("fammi un excel coi rimborsi", ["Anna Conti", "04/01/2027", "40,00 €"], ["Ugo Bo", "05/01/2027", "12,50 €"], ["Rita Bassi", "06/01/2027", "9,00 €"])
ver(t[0] == ["Nome", "Data", "Importo"], "e se sono tutti dati i nomi si mettono ancora", t)

# ---- 13: un importo che sembra un anno
c = che_e_cambiato.confronto("Acconto | 2000\nAuto | 300\nCasa | 200", "Acconto | 1950\nAuto | 300\nCasa | 200", "prima", "dopo")
ver("2000" in c and "1950" in c, "«Acconto 2000» diventato 1950 si vede", c)
c = che_e_cambiato.confronto("Voce | 2025\nAuto | 300\nCasa | 200", "Voce | 2025\nAuto | 320\nCasa | 200", "prima", "dopo")
ver("300" in c and "320" in c and "Voce:" not in c, "«Voce | 2025» e' ancora la prima riga coi nomi", c)

# ---- 14: il nome intero della cartella
pulita()
for nome, dentro in (("fatture", {"vecchia.txt": "Totale 900,00 €"}), ("fatture da pagare", {"enel.txt": "Totale 50,00 €", "tim.txt": "Totale 30,00 €"})):
    (DOC / nome).mkdir()
    for n, x in dentro.items():
        (DOC / nome / n).write_text(x, encoding="utf-8")
_d, v = jack("nei documenti nella cartella fatture da pagare dimmi il totale", "Ecco.")
visto = "\n".join(str(m.get("content")) for m in v[0] if m["role"] == "tool")
ver("enel.txt" in visto and "vecchia.txt" not in visto, "si apre «fatture da pagare», non «fatture»", visto[:400])
_d, v = jack("nei documenti nella cartella fatture quanto fa il totale?", "Ecco.")
visto = "\n".join(str(m.get("content")) for m in v[0] if m["role"] == "tool")
ver("vecchia.txt" in visto, "e «fatture» e' ancora «fatture»", visto[:400])
ver(nella_cartella.nomi_piu_lunghi("Documenti/fatture", "nella cartella fatture, e poi") == [], "dopo la virgola il nome e' finito")

# ---- 15: la scheda della persona giusta
def scheda(colonne, righe, record):
    t = [" | ".join(r) for r in righe]
    s = schede_che_ci_sono.trova({"righe_delle_finestre": {"x": t}, "colonne_delle_finestre": {"x": " | ".join(colonne)}}, {i: ("riga", x, "") for i, x in enumerate(t)} | {99: ("pulsante", "Apri scheda...", "")}, [record], "", lambda _k: None)
    return s.righe[id(record)][0] if s else None
VISITE = ("Data", "Medico", "Paziente"), (("04/01/2027", "Dott. Neri", "Ugo Bo"), ("05/01/2027", "Dott. Pace", "Rita Bassi"), ("06/01/2027", "Dott. Conti", "Ada Testa"))
ver(scheda(*VISITE, {"Data": "07/01/2027", "Medico": "Dott. Pace", "Paziente": "Ugo Bo"}) == "04/01/2027 | Dott. Neri | Ugo Bo", "la visita e' di Ugo, non di chi ha lo stesso medico")
ver(scheda(*VISITE, {"Data": "04/01/2027", "Medico": "Dott. Pace", "Paziente": "Ugo Bo"}) == "04/01/2027 | Dott. Neri | Ugo Bo", "stesso giorno, medico nuovo: e' ancora la sua")
ver(scheda(*VISITE, {"Data": "05/01/2027", "Paziente": "Ugo Bo"}) is None, "e il giorno di un'altra non si tocca")

# ---- i testi enormi
import time  # noqa: E402
prima = time.time()
with contextlib.redirect_stdout(io.StringIO()):
    fine_lavoro._senza_il_racconto({}, "a" + "\n" * 60_000 + "b", "vero")
ver(time.time() - prima < 2, "sessantamila a capo non fermano niente", f"{time.time() - prima:.1f} s")

if __name__ == "__main__":
    fine()
