"""«Quanto ho speso in tutto a novembre?» (24/12/2026): con un'AI vera le otto voci erano giuste e la somma sbagliata di 55 euro. I conti di una tabella li fa il codice."""
import io
import os
import pathlib
import sys
import tempfile
import time
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_PC_DATI=tempfile.mkdtemp())
from app import conti_giusti as C, fine_lavoro, somme as S  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:900]}"))


def conti(testo, chiesto="quanto ho speso in tutto?", nome="spese.csv", dati=b""):
    return S.nota(testo, dati, nome, chiesto)


SPESE = "Data;Voce;Euro\n03/10/2026;Supermercato;64,20\n28/10/2026;Farmacia;18,90\n02/11/2026;Supermercato;71,35\n05/11/2026;Benzina;45,00\n09/11/2026;Pizzeria;38,50\n14/11/2026;Bolletta luce;84,20\n" \
        "18/11/2026;Supermercato;59,80\n21/11/2026;Scarpe;49,90\n27/11/2026;Farmacia;12,60\n30/11/2026;Regalo;35,00\n01/12/2026;Supermercato;82,15\n06/12/2026;Benzina;50,00\n"
NOVEMBRE = "Nei Documenti c'è spese 2026.csv: quanto ho speso in tutto a novembre?"

# ---- la tabella
n = conti(SPESE, NOVEMBRE)
ver("novembre 2026 = 396,35 (8 righe)" in n and "ottobre 2026 = 83,10" in n and "in tutto = 611,60" in n, "mese per mese, e in tutto", n)
ver("Supermercato = 277,50 (4 righe)" in n and "Regalo = 35,00 (1 riga)" in n, "e voce per voce", n)
ver("solo «Benzina», per mese: novembre 2026 = 45,00 (1 riga); dicembre 2026 = 50,00" in conti(SPESE, "Quanto ho speso di benzina a novembre?"), "«di benzina a novembre»: tutt'e due insieme", conti(SPESE, "Quanto ho speso di benzina a novembre?"))
ver("in media al mese = 203,87 (su 3 mesi)" in conti(SPESE, "Quanto spendo in media al mese?"), "la media al mese", conti(SPESE, "Quanto spendo in media al mese?"))
ver(not conti(SPESE, "Aggiungi in fondo la riga di oggi") and not conti("Caro diario,\noggi piove.\nDomani no.\nForse.\n", nome="diario.txt"), "se non vuole un totale, o non e' una tabella, niente")
n = conti('Date,Description,Amount\n10/25/2026,"Acme, Inc.","1,234.50"\n11/02/2026,Rent,-800.00\n11/15/2026,Salary,"2,100.00"\nTotal,,"2,534.50"\n', "How much did I spend in November?", "bank.csv")
ver("in tutto = 2.534,50 (entrate 3.334,50, uscite 800,00)" in n and "novembre 2026 = 1.300,00 (entrate 2.100,00, uscite 800,00)" in n and "piu' 1 di totale, non contate" in n, "all'americana: virgole delle migliaia, mese prima, riga del totale", n)
n = conti("Conto corrente n. 1234\nPeriodo;01/10/2026;31/12/2026\n\nData contabile;Descrizione;Importo;Saldo\n02/11/2026;Stipendio;1.850,00;2.350,00\n05/11/2026;Affitto;-700,00;1.650,00\n07/11/2026;Spesa;-45,30;1.604,70\n")
ver("«Importo» in tutto = 1.104,70 (entrate 1.850,00, uscite 745,30)" in n and "«Saldo»" not in n, "l'estratto conto: righe loro prima, e il saldo non si somma", n)
n = conti("Codice;Articolo;Quantità;Prezzo\n1001;Pasta;12;0,89\n1002;Olio;3;7,50\n1003;Sale;5;0,40\n", "Quanto vale tutto il magazzino?")
ver("«Quantità × Prezzo» in tutto = 35,18" in n and "«Quantità» in tutto = 20" in n and "«Codice»" not in n and "«Prezzo» in" not in n, "quantità per prezzo, e i codici non si sommano", n)
n = conti("Giorno;Ore\n02/11/2026;7:30\n03/11/2026;8:15\n04/11/2026;6:45\n", "Quante ore ho lavorato a novembre?")
ver("«Ore» in tutto = 22:30 ore" in n, "le ore scritte 7:30", n)
ver("in tutto" not in conti("Nome;Telefono\nAnna;3331234567\nLuca;3471234567\nPia;3281234567\n"), "i numeri di telefono non si sommano")
ver("«Euro»" not in conti("Data;Voce;Euro\n01/11/2026;Pane;2,50\n02/11/2026;Olio;circa 8\n03/11/2026;Sale;0,40\n"), "una casella che non si capisce: niente somma a meta'")
ver("«Peso» in tutto = 3,750" in conti("Nome;Peso\nA;1,250\nB;2,500\n") or "in tutto = 3,750" in conti("Nome;Peso\nA;1,250\nB;2,500\nC;0,000\n"), "tre decimali italiani non sono migliaia", conti("Nome;Peso\nA;1,250\nB;2,500\nC;0,000\n"))
ver("in tutto = 3.750" in conti("Nome;Abitanti\nA;1.250\nB;2.500\n" + "C;0\n"), "e le migliaia non sono decimali", conti("Nome;Abitanti\nA;1.250\nB;2.500\nC;0\n"))
ver("quante righe per «Stato»: Aperta = 2; Chiusa = 1" in conti("Pratica;Stato;Data\nuno;Aperta;01/11/2026\ndue;Chiusa;02/11/2026\ntre;Aperta;03/11/2026\n", "Quante pratiche sono aperte?"), "senza numeri: quante righe",
    conti("Pratica;Stato;Data\nuno;Aperta;01/11/2026\ndue;Chiusa;02/11/2026\ntre;Aperta;03/11/2026\n", "Quante pratiche sono aperte?"))
inizio = time.time()
n = conti("Data;Voce;Euro\n" + "".join(f"{1 + i % 28:02d}/{1 + i % 12:02d}/20{20 + i % 7};Voce {i % 30};{i % 900},{i % 100:02d}\n" for i in range(40_000)))
ver(time.time() - inizio < 5 and len(n) < 4000 and "righe: 40000" in n, f"40.000 righe in {time.time() - inizio:.1f} s", len(n))


def excel(righe):
    """Un .xlsx piccolo, fatto a mano: le parole dentro le caselle, le date come numeri di Excel."""
    def casella(i, v):
        posto = f"{chr(65 + i[1])}{i[0] + 1}"
        if v is None:
            return ""
        return f'<c r="{posto}" t="inlineStr"><is><t>{v}</t></is></c>' if isinstance(v, str) else f'<c r="{posto}" s="1"><v>{v[0]}</v></c>' if isinstance(v, tuple) else f'<c r="{posto}"><v>{v}</v></c>'
    foglio = "".join(f'<row r="{r + 1}">' + "".join(casella((r, c), v) for c, v in enumerate(riga)) + "</row>" for r, riga in enumerate(righe))
    ns, rel = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"', "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/></Types>')
        z.writestr("_rels/.rels", f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{rel}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml", f'<workbook {ns} xmlns:r="{rel}"><sheets><sheet name="Spese" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{rel}/worksheet" Target="worksheets/sheet1.xml"/>'
                   f'<Relationship Id="rId2" Type="{rel}/styles" Target="styles.xml"/></Relationships>')
        z.writestr("xl/styles.xml", f'<styleSheet {ns}><cellXfs count="2"><xf numFmtId="0"/><xf numFmtId="14"/></cellXfs></styleSheet>')
        z.writestr("xl/worksheets/sheet1.xml", f"<worksheet {ns}><sheetData>{foglio}</sheetData></worksheet>")
    return b.getvalue()


n = conti("", NOVEMBRE, "spese.xlsx", excel([["Data", "Note", "Euro"], [(46328,), None, 71.35], [(46331,), "benzina", 45], [(46365,), None, 82.149999999999999]]))   # 2 e 5 novembre, 9 dicembre 2026
ver("[Spese]" in n and "in tutto = 198,50" in n and "novembre 2026 = 116,35 (2 righe)" in n, "Excel, con le caselle vuote in mezzo", n)
ver(not conti("", NOVEMBRE, "rotto.xlsx", b"non e' un foglio"), "un file rovinato: nessun conto, e nessun guaio")

# ---- quello che sta per dire
DETTO = "Speso in totale a novembre: 341,35 Euro.\n\nSomma: 71,35 + 45,00 + 38,50 + 84,20 + 59,80 + 49,90 + 12,60 + 35,00 = 341,35."
stato = {"letti_pc": [SPESE], "nomi_attivi": ("calcola", "pc_file_leggi"), "sul_pc": True}
ver("fa 396,35" in S.a_mente(stato, NOVEMBRE, DETTO), "la somma scritta per intero e sbagliata: gli si dice quanto fa", S.a_mente(stato, NOVEMBRE, DETTO))
ver(S.corretta(stato, DETTO) == DETTO.replace("341,35", "396,35"), "se la ridice uguale la corregge il codice, dappertutto", S.corretta(stato, DETTO))
ver(S.corretta({"letti_pc": []}, DETTO) == DETTO, "se quei numeri non li ha letti non si tocca: puo' essere sbagliato uno di loro")
ver("calcola" in S.a_mente(stato, NOVEMBRE, "A novembre hai speso 341,35 €."), "un totale che non ha ne' letto ne' calcolato: lo rifa' con lo strumento")
ver(not S.a_mente({**stato, "letti_pc": [SPESE + conti(SPESE, NOVEMBRE)]}, NOVEMBRE, "A novembre hai speso **396,35 €**."), "quello dei conti gia' fatti va bene")
ver(not S.a_mente({**stato, "letti_pc": [SPESE, "71.35+45+38.5 = 154.85"]}, NOVEMBRE, "In tutto 154,85 €."), "e quello di «calcola», col punto, pure")
ver(not S.a_mente(stato, NOVEMBRE, "In tutto 116,35 €: 71,35 + 45,00 = 116,35."), "il conto scritto li' che torna")
for risposta in ("A novembre hai speso circa 400 €.", "Non ho trovato il file.", "Le voci di novembre sono 8.", "Il 02/11/2026 hai speso 71,35 €."):
    ver(not S.a_mente(stato, NOVEMBRE, risposta), f"va bene: «{risposta}»", S.a_mente(stato, NOVEMBRE, risposta))
ver(not S.a_mente(stato, "Apri la calcolatrice", "In tutto 341,35 €."), "se non ha chiesto un totale non si guarda")
ver(not S.a_mente(stato, "quanto costa l'acqua?", "Acqua 6 x 1,5 = 2,40 €, l'ho letto li'.") or "calcola" in S.a_mente(stato, "quanto costa l'acqua?", "Acqua 6 x 1,5 = 2,40 €, l'ho letto li'."), "un'offerta non e' un conto sbagliato")
ver("somma" in fine_lavoro._CONTROLLI, "e il controllo c'e', prima di rispondere")
VIAGGI = "Chilometri di dicembre\n1 dic - Latina, consegna campioni, 48 km\n4 dic - Roma, fiera, 126 km\n9 dic - Fondi dal cliente nuovo, 37 km all'andata e 37 al ritorno\n15 dic - Terracina e Gaeta, 92 km\n18 dic - Aprilia, 64 km"
RIMBORSO, viaggi = "Quanto devo farmi rimborsare per i viaggi di dicembre?", {**stato, "letti_pc": [VIAGGI]}
ver("37 e 37" in S.a_mente(viaggi, RIMBORSO, "154,14 €: 48 + 126 + 37 + 92 + 64 = 367 km."), "una riga con due numeri, e nel conto ce n'e' uno solo: si ricontrolla", S.a_mente(viaggi, RIMBORSO, "48 + 126 + 37 + 92 + 64 = 367"))
ver("37 e 37" in S.a_mente({**viaggi, "messages": [{"role": "assistant", "tool_calls": [{"function": {"name": "calcola", "arguments": '{"espressione": "48+126+37+92+64"}'}}]}]}, RIMBORSO, "In tutto 154,14 €."), "anche se il conto l'ha fatto con «calcola»")
ver("due" not in S.a_mente(viaggi, RIMBORSO, "48 + 126 + 37 + 37 + 92 + 64 = 404 km."), "ci sono tutti: va bene")
ver("due" not in S.a_mente({**stato, "letti_pc": ["1 dic - dalle 9 e 30, 48 km\n2 dic - 126 km\n3 dic - 64 km"]}, RIMBORSO, "48 + 126 + 64 = 238 km."), "«dalle 9 e 30» e' un orario")
t0 = time.process_time()   # il lavoro del processore, e non l'orologio: su GitHub girano quattro prove insieme
# i numeri di un elenco, gia' letti riga per riga, e un totale che da quelle righe non puo' venire (25/12/2026: «522 km, 456 di lavoro, 191,52 €»)
SCRITTO = ("Chilometri di dicembre, macchina mia\n\n1 dic - Latina, consegna campioni, andata e ritorno 48 km\n2 dic - spesa, 22 km\n4 dic - Roma, fiera, 126 km\n6 dic - da mia madre, 58 km\n"
           "9 dic - Fondi dal cliente nuovo, 37 km all'andata e 37 al ritorno\n11 dic - palestra e poi farmacia, 15 km\n15 dic - Terracina e Gaeta, 92 km\n18 dic - Aprilia, riunione in sede, 64 km\n")
n = S.nota(SCRITTO, SCRITTO.encode(), "viaggi dicembre.txt", RIMBORSO)
ver("37 + 37 = 74 km" in n and "Tutte insieme fanno 499 km" in n and "1) 1 dic - Latina" in n and "48 km" in n, "ogni riga col suo numero, i due viaggi sommati, e il totale", n)
km = {**stato, "letti_pc": [SCRITTO]}
ver("«522 km» non viene" in S.a_mente(km, RIMBORSO, "I km totali sono 522 km, di cui 95 km privati. Quindi 456 km di lavoro: 191,52 €."), "522 km da quelle righe non vengono", S.a_mente(km, RIMBORSO, "In tutto 522 km."))
ver("«456 km»" in S.a_mente(km, RIMBORSO, "Di lavoro sono 456 km, i 95 km privati no."), "456 nemmeno")
ver(S.a_mente(km, RIMBORSO, "In tutto 499 km, di cui 95 km tuoi: ne restano 404 km (48 + 126 + 37 + 37 + 92 + 64 = 404).") == "", "499, 95 e 404 si'", S.a_mente(km, RIMBORSO, "In tutto 499 km, di cui 95 km tuoi: ne restano 404 km (48 + 126 + 37 + 37 + 92 + 64 = 404)."))
ver(S.a_mente(km, "Apri il file viaggi", "In tutto 522 km.") == "", "se non ha chiesto quanto, non si guarda")
ver("191,52" in S.a_mente({**km, "nomi_attivi": "calcola", "letti_pc": []}, RIMBORSO + " Mi danno 0,42 euro a chilometro.", "A 0,42 € al km ti spettano 191,52 €."), "non solo la prima cifra: anche quella dopo",
    S.a_mente({**km, "nomi_attivi": "calcola", "letti_pc": []}, RIMBORSO + " Mi danno 0,42 euro a chilometro.", "A 0,42 € al km ti spettano 191,52 €."))
for testo, che in (("Lunedì 8 ore\nMartedì 7,5 ore\nMercoledì 6 ore\nTotale 21,5 ore", "21,5 ore"), ("- luce 71,35 €\n- gas 45 €\n- acqua € 38,50", "154,85 €"), ("Mon 3 hours\nTue 4 hours\nWed 5 hours", "12 ore")):
    ver(f"Tutte insieme fanno {che}" in S.riga_per_riga(testo), f"anche {testo[:20]!r}", S.riga_per_riga(testo))
for testo in ("Pane, prima 3 €, ora 2,50 €\nLatte, prima 2 €, ora 1,80 €\nUova, prima 4 €, ora 3,50 €", "Una riga da 48 km\nUn'altra da 30 km", "Alle 9 e 30 parto\nAlle 10 arrivo", ""):
    ver(S.riga_per_riga(testo) == "", f"qui non si capisce quali sommare: {testo[:30]!r}", S.riga_per_riga(testo))
CONTRATTO = "Prezzo: 6.400,00 euro\nAcconto alla firma: 1.920,00 euro\nSaldo alla consegna: 4.480,00 euro"
ver("12800" not in S.riga_per_riga(CONTRATTO) and "gia' la somma delle altre" in S.riga_per_riga(CONTRATTO) and "in tutto fanno 6400" in S.riga_per_riga(CONTRATTO), "prezzo, acconto e saldo: non si sommano tutti e tre", S.riga_per_riga(CONTRATTO))
ver(S._righe_con_misura("1 dic 48 km e 3 persone\n2 dic 20 km\n3 dic 30 km")[1][0][1] == [48], "«48 km e 3 persone» sono 48 km")
# il conto scritto li' accanto, a parole: se torna e i prezzi li ha letti, non si rimanda a uno strumento (25/12/2026)
SOSTA = "Nove giorni di parcheggio: dimmi con quale spendiamo meno in tutto e quanto viene."
sosta = {"letti_pc": ["Cometa. Al giorno: 8,50 €. Navetta: gratuita.\nQuadrifoglio. Al giorno: 5,50 €. Navetta: 9 € a persona a corsa.\nSpese di pratica 3,20 €"], "nomi_attivi": "calcola", "sul_pc": True}
for detta, bene in (("Con Cometa: 9 giorni a 8,50 € fanno 76,50 €.", True), ("| Cometa | 8,50 € | 9 | 76,50 € |", True), ("Con Cometa: 9 giorni a 8,50 € fanno 78,50 €.", False), ("Con Cometa spendete 76,50 €.", False),
                    ("Con Quadrifoglio: 9 giorni a 5,50 € più la navetta, 9 € per 2 persone per 2 corse: 85,50 €.", True), ("Con Cometa: 9 giorni a 8,50 € più 3,20 € di pratica fanno 79,70 €.", True),
                    ("Con Cometa: 9 giorni a 8,70 € fanno 78,30 €.", False), ("Con Cometa in 9 giorni. Il totale è 77,50 €.", False)):
    ver((S.a_mente(sosta, SOSTA, detta) == "") is bene, f"«{detta[:80]}»: {'il conto torna' if bene else 'da rifare'}", S.a_mente(sosta, SOSTA, detta))
da = time.perf_counter()
for x in ("9 giorni a 8,50 € fanno 76,50 € " * 900, "1 " * 9000 + "77,10 €", "8,50 € 9 " * 3000):
    S.a_mente(sosta, SOSTA, x)
ver(time.perf_counter() - da < 1.5, "tanti conti in una riga: in fretta", time.perf_counter() - da)
for lungo in ("37 km e " * 4000, "1 km\n" * 6000, "€ 1,1 " * 5000, "9" * 20000, "1 km " + "e " * 9000, "a, 5 km + " * 3000):
    da = time.perf_counter()
    S.riga_per_riga(lungo), S._non_viene_da_li({"letti_pc": [lungo, SCRITTO]}, RIMBORSO, lungo)
    ver(time.perf_counter() - da < 1, f"testi enormi, in fretta: {lungo[:12]!r}", time.perf_counter() - da)
S.a_mente({**stato, "letti_pc": ["37 km e " * 4000, "1 " * 20000] * 2}, RIMBORSO, "1 + " * 5000 + "2")
ver(time.process_time() - t0 < 4, "con testi enormi resta svelto", time.process_time() - t0)

# Nei negozi i centesimi sono scritti in piccolo, su un'altra riga: 239,90 € era un prezzo giusto, e Jack lo rimandava indietro (30/12/2026).
for si, cifre, t in ((1, "239,90", "Beko B1\n· €239\n· 90\nHisense"), (1, "239,90", "€239\n90"), (1, "7,90", "7 ,90 €"), (1, "7,90", "7\n,90"), (1, "112,59", "COMFEE'\n€11259"), (0, "112,59", "codice 11259"), (1, "1.299,50", "€ 1.299\n50"), (0, "239,90", "239 90ma edizione"),
                     (0, "239,90", "tel. 23990"), (0, "39,90", "€239\n90"), (1, "12,50", "12 euro e 50"), (0, "12,50", "12\n\n50"), (1, "12,50", "12,50"), (0, "12,05", "12,50"), (0, "19,30", "ore 19:30"), (0, "19,30", "19\n30 posti"), (1, "239,90", "239\n90 €"), (1, "239,90", "239€90"),
                     (1, "239,90", "239 €\n90"), (1, "239,90", "€\n239\n,90"), (1, "163,11", "€163\n.\n11"), (0, "12,50", "Punto 12.\n50 anni fa"), (0, "19,30", "€19, 30 posti")):
    ver(S._c_era(cifre, [t]) == bool(si), f"{cifre} {'e scritto' if si else 'non e scritto'} in {t!r}")
da = time.perf_counter()
for lungo in ("239 " * 60_000, "9\n" * 100_000, "€9 " * 80_000):
    S._c_era("1.239,90", [lungo]), S._c_era("9,90", [lungo])
ver(time.perf_counter() - da < 3, "centesimi a parte: in fretta anche nei testi enormi", time.perf_counter() - da)

# Le cifre com'e' scritto il mondo: all'inglese «12,500,000» e «1,299.00» davano un errore, e la chat intera cadeva; lo stesso con «20.12.2026» e «1.2.3», che cifre non sono (30/12/2026).
def conta(che, *a):
    """Un errore qui e' una risposta che non arriva: conta come sbagliata, non come «si ferma la prova»."""
    try:
        return che(*a)
    except Exception as e:  # noqa: BLE001
        return f"ERRORE {e!r}"


for scritto, quanto in (("12,500,000", 12_500_000), ("87,300,000", 87_300_000), ("1,299.00", 1299), ("1,234,567.89", 1234567.89), ("-1,299.50", -1299.5), ("12,500.5", 12500.5), ("1.250,50", 1250.5), ("1.234.567,89", 1234567.89), ("12.500.000", 12_500_000), ("1.250", 1250), ("1250", 1250),
                        ("0.125", 0.125), ("0,125", 0.125), ("0,739", 0.739), ("1,759", 1.759), ("3.5", 3.5), ("3,5", 3.5), ("12,50", 12.5), ("−12,50", -12.5), ("–3", -3), ("1 250,50", 1250.5), ("12\u202f500", 12500), ("12\u00a0500,25", 12500.25)):
    ver(conta(C.numero, scritto) == quanto, f"{scritto!r} fa {quanto}", conta(C.numero, scritto))
for scritto in ("20.12.2026", "1.2.3", "10.20.30.40", "1,2,3", "12,34,56", "1.299.00", "12.500,000,1", "3.2.1.0", "1..2", "5,,3", "2026.12.30"):
    ver(isinstance(conta(C.numero, scritto), float), f"{scritto!r} non e una cifra, e non ferma niente", conta(C.numero, scritto))
for testo in ("Dal 20.12.2026 al 6.1.2027: 3 + 4 = 7", "La versione 1.2.3 = quella di prima", "1.2.3 + 4 = 5", "Il fee è €12,500,000 + €500,000 = €13,000,000", "$1,299.00 - 20% = $1,039.20", "192.168.1.1 + 1 = 2", "20.12.2026 - 10 = 10.12.2026", "| 1.2.3 | 20.12.2026 | 12,500,000 |"):
    for come, che in (("sbagliati", C.sbagliati), ("arrotonda_bene", C.arrotonda_bene), ("a_mente", lambda x: S.a_mente({**stato, "letti_pc": [x]}, "quanto fa in tutto?", x)), ("riga per riga", S.riga_per_riga)):
        ver("ERRORE" not in str(conta(che, testo)), f"{come}: {testo[:50]!r} non ferma la risposta", conta(che, testo))
for testo in ("€12,500,000 + €500,000 = €13,000,000", "1,299.00 + 1,200.00 = 2,499.00", "12.500.000 + 500.000 = 13.000.000"):
    ver(not conta(C.sbagliati, testo), f"torna, anche all'inglese: {testo}", conta(C.sbagliati, testo))

print("TUTTO OK" if all(esiti) else "CI SONO ERRORI")
sys.exit(0 if all(esiti) else 1)
