"""Un file nel formato voluto da un altro: le righe le trasforma un programma (1/1/2027)."""
import io
import csv
import time

from casa_finta import DOWN, RIGA, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

from app import file_preparato as F, programmino as P

ORDINI = """Ordine,Nome,Cognome,Indirizzo,CAP,Città,Provincia,Telefono,Peso (kg),Totale,Pagamento,Stato
1038,Olga,Marini,Via Dante 7,20135,Milano,Milano,333 5550110,1.1,36.00,Carta,Spedito
1041,Rita,Bassi,"Via dei Tigli 5, interno 3",4016,Sabaudia,Latina,+39 333 5550111,1.2,48.00,Carta,Da spedire
1043,Dina,Moro,Via del Porto 22,80133,Napoli,Napoli,333-555-0113,2.7,95.00,Contrassegno,Da spedire
1044,Ugo,Conti,Piazza Garibaldi 1,185,Roma,Roma,3335550114,0.6,27.90,Contrassegno,Da spedire
1045,Lea,Conti,Via Manzoni 40,20121,Milano,Milano,333 5550115,1.05,41.00,Carta,Annullato
"""
COME = """CORRIERE RONDINE - come si prepara il file delle spedizioni

Il file si chiama spedizioni.csv. I campi sono separati dal punto e virgola.
La prima riga ha i nomi dei campi, scritti così e in quest'ordine:

DESTINATARIO;INDIRIZZO;CAP;CITTA;PROV;TELEFONO;PESO_G;CONTRASSEGNO

CAP            sempre cinque cifre
PESO_G         il peso in grammi, numero intero
CONTRASSEGNO   quanto deve incassare il corriere alla consegna, con la virgola. Se il cliente ha già pagato lascialo vuoto
"""
CHIEDE = "Vendo ceramiche e devo caricare le spedizioni sul sito del corriere, ma il file che mi scarica il negozio me lo rifiuta. Nei Download ci sono ordini gennaio.csv e le istruzioni del corriere: me ne prepari uno come lo vogliono loro? Solo quelli da spedire."
PROG = """```python
sigle = {'Latina': 'LT', 'Napoli': 'NA', 'Roma': 'RM', 'Milano': 'MI'}
campi = ['DESTINATARIO', 'INDIRIZZO', 'CAP', 'CITTA', 'PROV', 'TELEFONO', 'PESO_G', 'CONTRASSEGNO']
righe, saltate = [], []
for r in fogli['dati']:
    chi = r['Nome'] + ' ' + r['Cognome']
    if r['Stato'] != 'Da spedire':
        saltate.append(chi + ': ' + r['Stato'])
        continue
    tel = ''.join(c for c in r['Telefono'] if c.isdigit())
    if tel.startswith('39') and len(tel) > 10:
        tel = tel[2:]
    soldi = f"{numero(r['Totale']):.2f}".replace('.', ',') if r['Pagamento'] == 'Contrassegno' else ''
    righe.append([chi, r['Indirizzo'], r['CAP'].zfill(5), r['Città'], sigle[r['Provincia']], tel, str(round(numero(r['Peso (kg)']) * 1000)), soldi])
note = ['chi ha pagato con la carta non ha contrassegno']
```"""
VERO = """DESTINATARIO;INDIRIZZO;CAP;CITTA;PROV;TELEFONO;PESO_G;CONTRASSEGNO
Rita Bassi;Via dei Tigli 5, interno 3;04016;Sabaudia;LT;3335550111;1200;
Dina Moro;Via del Porto 22;80133;Napoli;NA;3335550113;2700;95,00
Ugo Conti;Piazza Garibaldi 1;00185;Roma;RM;3335550114;600;27,90"""

ver(F._testa(COME) == (";", "DESTINATARIO INDIRIZZO CAP CITTA PROV TELEFONO PESO_G CONTRASSEGNO".split()), "i campi scritti nelle istruzioni", F._testa(COME))
ver(F._testa("Servono nome, cognome, indirizzo e telefono.\nCiao, come va, tutto bene?") is None, "una frase con le virgole non è un'intestazione")
ver(F._testa("La prima riga:\ncodice,descrizione,prezzo_eur,giacenza") == (",", ["codice", "descrizione", "prezzo_eur", "giacenza"]), "con le virgole")
r = F.righe_csv(ORDINI)
ver(len(r) == 5 and r[1]["Indirizzo"] == "Via dei Tigli 5, interno 3" and r[1]["CAP"] == "4016" and F.righe_csv(COME) == [] and F.righe_csv("a\nb\nc") == [], "il CSV letto com'è", r[1:2])
testi = {"Download/ordini.csv": ORDINI, "Download/istruzioni.txt": COME}
ver(F.serve({}, CHIEDE, testi) == ("Download/ordini.csv", "Download/istruzioni.txt"), "i dati e le istruzioni")
ver(F.serve({}, "dimmi quanti ordini ci sono", testi) is None and F.serve({}, CHIEDE, {"a.csv": ORDINI}) is None and F.serve({"file_preparato": {}}, CHIEDE, testi) is None and F.serve({}, CHIEDE, {"a.csv": ORDINI, "b.csv": ORDINI}) is None, "se non serve, niente")
tt = F.i_dati(ORDINI)
c = F.fai(F.codice(PROG), tt, COME)
ver(c["testo"] == VERO, "il file giusto, anche chi ha già pagato", c["testo"])
ver(c["saltate"] == ["Olga Marini: Spedito", "Lea Conti: Annullato"] and "3 righe" in F.nota(c) and "Olga Marini: Spedito" in F.nota(c), "chi è rimasto fuori si dice", F.nota(c))
for brutto, perche in ((PROG.replace("'PROV', ", ""), "«campi»"), (PROG.replace(", soldi])", "])"), "8 valori"), (PROG.replace("'Da spedire'", "'Boh'"), "vuota"), (PROG.replace("r['Nome']", "r['Nomi']"), "Nomi")):
    try:
        F.fai(F.codice(brutto), tt, COME)
        ver(False, f"non va: {perche}")
    except P.Fermo as e:
        ver(perche in str(e), f"non va, e si dice perché: {perche}", str(e))
ver(F.codice("Non posso") == "" and F.metti({"file_preparato": c}, {"testo": "«FILE PREPARATO»"})["testo"] == VERO and F.metti({}, {"testo": "FILE PREPARATO"})["testo"] == "FILE PREPARATO", "le due parole diventano il contenuto")
st = {"file_preparato": c}
suo = VERO.replace("1200;", "1200;48,00")
no = F.fermo(st, {"testo": suo})
ver(no.startswith("NON FATTO") and "Rita Bassi" in no and "Dina" not in no and F.fermo(st, {"testo": suo}) == "", "se la riga sua è diversa glielo si dice, una volta", no)
ver(F.fermo({"file_preparato": c}, {"testo": VERO + "\n"}) == "" and F.fermo({"file_preparato": c}, {"testo": "Cara Rita, ecco il file."}) == "" and F.fermo({}, {"testo": suo}) == "", "uguale, o un'altra cosa: niente")

# ---- istruzioni e file come capitano
for come, campi in (("Attenzione; leggere bene; grazie\nCODICE;NOME;PREZZO;IVA\nA1;Miele;5,00;10", ["CODICE", "NOME", "PREZZO", "IVA"]), ("| Codice | Nome | Prezzo € |\n|---|---|---|\n| A1 | Miele | 5 |", ["Codice", "Nome", "Prezzo €"]), ("Intestazione: codice;nome;prezzo", ["codice", "nome", "prezzo"]),
                    ("I campi sono:\nNOME;COGNOME;CAP.", ["NOME", "COGNOME", "CAP"]), ("nome\tcognome\tcap", ["nome", "cognome", "cap"]), ("SKU|Nome prodotto|Q.tà|Sconto %", ["SKU", "Nome prodotto", "Q.tà", "Sconto %"])):
    ver((F._testa(come) or ("", []))[1] == campi, f"i campi: {come[:40]!r}", F._testa(come))
r = F.righe_csv('\ufeffNome;Note;CAP\r\n"Bassi; Rita";"uno\n\ndue ""tre""";00185\r\nMoro;;4016\r\n')
ver([x["Nome"] for x in r] == ["Bassi; Rita", "Moro"] and r[0]["Note"] == 'uno\n\ndue "tre"' and r[0]["CAP"] == "00185" and r[1]["Note"] is None, "BOM, virgolette, a capo dentro", r)
ver(F.righe_csv('Nome;Note;CAP\nAda;"mai chiusa;00185\nBea;x;00186\nCiro;y;00187') == [], "una virgoletta mai chiusa si mangerebbe le righe dopo: niente")
ver(F.righe_csv("a;b;c\n" + "1;2;3\n" * 5001) == [] and len(F.righe_csv("a;b;c\n" + "1;2;3\n" * 5000)) == 5000, "un file troppo lungo non si prepara a metà")
ver(F.righe_csv("Nome;;CAP;CAP\nAda;x;1;2\nBea;y;3;4")[0] == {"Nome": "Ada", "colonna 2": "x", "CAP": "1", "CAP (2)": "2"}, "colonne senza nome o doppie")
ver(F.serve({}, CHIEDE, {"ordini.csv": "Nome;Città;CAP\nAda;Roma;00185", "clienti.csv": ORDINI}) is None and F.serve({}, CHIEDE, {"modello corriere.csv": "Nome;Città;CAP\nAda;Roma;00185", "clienti.csv": ORDINI}) == ("clienti.csv", "modello corriere.csv"), "un file con un ordine solo non è un'istruzione, un modello sì")
pesi = F.i_dati("Nome;Peso;Totale\nAda;1.125;36.00\nBea;2.7;4.50")
PESI = "campi = ['A', 'B', 'C']\nrighe = [[r['Nome'], str(round(numero(r['Peso']) * 1000)), ''] for r in fogli['dati']]\nsaltate = []\nnote = []"
ver(F.fai(PESI, pesi, "A;B;C")["righe"] == [["Ada", "1125", ""], ["Bea", "2700", ""]], "«1.125» in un file col punto è un chilo e cento, non mille", F.fai(PESI, pesi, "A;B;C")["righe"])
ver(F.fai(PESI, F.i_dati("Nome;Peso;Totale\nAda;1.125;36,00\nBea;2;4,50"), "A;B;C")["righe"][0][1] == "1125000", "e in uno con la virgola è mille")
ver("FERMO" not in F.fermo({"file_preparato": c}, {"testo": VERO}) and "Dina Moro" in F.fermo({"file_preparato": c}, {"testo": VERO + "\n" + VERO.split("\n")[2]}), "una riga scritta due volte si vede")
ver("DESTINATARIO" in F.fermo({"file_preparato": c}, {"testo": VERO.replace("DESTINATARIO", "Destinatario")}), "e anche la testa scritta in un altro modo")
annidata = "x = [1]\nfor i in range(60):\n    x = [x, x]\ncampi = ['A', 'B', 'C']\nrighe = [['a', 'b', x]]"
prima = time.perf_counter()
try:
    F.fai(annidata, pesi, "A;B;C")
    no = ""
except P.Fermo as e:
    no = str(e)
ver("non una lista" in no and time.perf_counter() - prima < 3, "una lista dentro l'altra sessanta volte non ferma il server", no)
for t in ("a" * 200_000, ";" * 200_000, "a;" * 100_000, " " * 200_000, '"' * 200_000, "a: " * 66_000):
    prima = time.perf_counter()
    F._testa(t), F.righe_csv(t), F.serve({}, CHIEDE, {"a": t, "b": t}), F.metti({"file_preparato": c}, {"testo": t}), F.fermo({"file_preparato": c}, {"testo": t})
    ver(time.perf_counter() - prima < 0.5, f"un testo enorme: {t[:4]!r}", time.perf_counter() - prima)
persi = F.i_dati("Nome;Peso;Totale\nAda;12,50-;36,00\nBea;2;4,50")
PERSO = "campi = ['A', 'B', 'C']\nrighe = [[r['Nome'], numero(r['Peso']) or '', ''] for r in fogli['dati']]"
try:
    F.fai(PERSO, persi, "A;B;C")
    no = ""
except P.Fermo as e:
    no = str(e)
F.domanda("x", persi, "A;B;C", no, PERSO)
ver("«12,50-» (in «Peso»)" in no and "Non letti" in F.nota(F.fai(PERSO, persi, "A;B;C")), "un importo che non si legge: prima si corregge, poi si dice", no)

# ---- con Jack, tutto intero
LEGGI = [("pc_file_leggi", {"azione": "leggi", "cartella": "Download", "file": ["ordini gennaio.csv"]})], [("pc_file_leggi", {"azione": "leggi", "cartella": "Download", "file": ["istruzioni corriere.txt"]})]
INSIEME = ([("pc_file_leggi", {"azione": "leggi", "cartella": "Download", "file": ["ordini gennaio.csv", "istruzioni corriere.txt"]})],)
SCRIVI = lambda t: [("pc_file_cambia", {"azione": "scrivi", "cartella": "Download", "file": ["spedizioni.csv"], "testo": t})]  # noqa: E731
RISPOSTA = "Ecco spedizioni.csv, nei Download: ci sono Rita Bassi, Dina Moro e Ugo Conti. Olga Marini era già spedita e Lea Conti annullata."


def riga(m, *_a, **_k):
    return PROG if "trasforma i dati" in str(m[-1].get("content")) else None


for come, mosse in (("letti uno per volta", (*LEGGI, SCRIVI("FILE PREPARATO"))), ("letti insieme", (*INSIEME, SCRIVI("FILE PREPARATO"))), ("scritto da lei e sbagliato, poi quello giusto", (*LEGGI, SCRIVI(suo), SCRIVI("FILE PREPARATO")))):
    pulita()
    DOWN.mkdir(parents=True, exist_ok=True)
    (DOWN / "ordini gennaio.csv").write_text(ORDINI, encoding="utf-8")
    (DOWN / "istruzioni corriere.txt").write_text(COME, encoding="utf-8")
    RIGA[0] = riga
    r, volte = jack(CHIEDE, *mosse, RISPOSTA)
    RIGA[0] = None
    p = DOWN / "spedizioni.csv"
    scritto = p.read_bytes().decode("utf-8-sig").replace("\r\n", "\n").strip() if p.is_file() else "non c'è"
    ver(scritto == VERO and len(list(csv.reader(io.StringIO(scritto), delimiter=";"))) == 4, come, scritto if scritto != VERO else "")
    ver(any("FILE GIA' PREPARATO" in str(m.get("content")) for v in volte for m in v), f"{come}: l'AI lo sa")
fine()
