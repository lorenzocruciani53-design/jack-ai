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
from app import fine_lavoro, somme as S  # noqa: E402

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
t0 = time.time()
S.a_mente({**stato, "letti_pc": ["37 km e " * 4000, "1 " * 20000] * 2}, RIMBORSO, "1 + " * 5000 + "2")
ver(time.time() - t0 < 1.5, "con testi enormi resta svelto", time.time() - t0)

print("TUTTO OK" if all(esiti) else "CI SONO ERRORI")
sys.exit(0 if all(esiti) else 1)
