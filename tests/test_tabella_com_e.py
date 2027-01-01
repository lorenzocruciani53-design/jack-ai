"""Un CSV che diventa Excel (e il contrario): le righe le copia l'app. Una cartella vera su disco, l'AI finta."""
import base64
import datetime
import io
import time

from casa_finta import DOC, DOWN, esiti, jack, ver

from openpyxl import Workbook, load_workbook

from app import tabella_com_e as T

ARNIE = "Arnia;Postazione;Regina;Ultima visita;Miele kg\n007;uliveto;2025;03/10/2026;12,5\n012;uliveto;2026;03/10/2026;9\n015;bosco;2024;11/10/2026;14,2\n"


def righe(dati):
    return [list(r) for r in load_workbook(io.BytesIO(dati)).active.iter_rows(values_only=True)]


def fa(testo, nome="x.csv", codifica="utf-8"):
    r, segno = T.righe_csv(testo.encode(codifica))
    return righe(T.foglio(r, segno, nome)) if r else None


# ---- che cosa ha chiesto
for frase in ("nei download c'è arnie.csv, me lo fai diventare un file excel? lascialo pure lì", "converti clienti.csv in excel", "Trasformami questo csv in un foglio Excel", "mi serve ordini di marzo.csv in formato xlsx",
              "Prendi clienti.csv e fammelo in Excel", "salvami il csv come excel", "arnie.csv in excel, me lo fai?", "cambiami il formato di clienti.csv, mi serve excel", "convert clienti.csv to excel",
              "mi metti totale vendite.csv in excel che si vede tutto in una riga", "Prendi il file clienti.csv che ho nei download e trasformalo in Excel, lo devo mandare al commercialista", "mi serve in excel clienti.csv, serve alla segreteria", "clienti.csv non riesco ad aprirlo bene, me lo converti in excel per favore?",
              "Jack, puoi convertire l'elenco clienti.csv in un file Excel? Grazie mille"):
    ver("excel" in T.cambia_formato(frase, ["ordini di marzo.csv", "totale vendite.csv"]), f"solo il formato: {frase}", T.cambia_formato(frase))
for frase in ("fammi un excel da clienti.csv con solo quelli di Pesaro", "converti clienti.csv in excel e aggiungi il totale in fondo", "fammi un excel di clienti.csv in ordine alfabetico", "clienti.csv in excel, senza i doppioni",
              "metti ordini.csv in excel, un foglio per ogni mese", "quanti clienti ci sono in clienti.csv?", "apri clienti.csv", "leggi il csv e dimmi quanto ho speso", "uniscimi i due csv in un excel", "", None, 5,
              # un filtro si dice in mille modi (31/12/2026, controllo del codice)
              "Fammi un excel con i clienti di Milano, l'elenco è clienti.csv nei download", "Da clienti.csv nei download fammi un excel con nome e telefono", "fammi un excel dei clienti che non hanno pagato, da clienti.csv", "un excel coi nati dopo il 2014 da soci.csv",
              "fammi un excel con le prime 2 righe di clienti.csv", "fammi un excel da clienti.csv, una scheda per città", "clienti.csv in excel con il cognome in maiuscolo", "converti clienti.csv in excel perché mi servono quelli di Pesaro"):
    ver(not T.cambia_formato(frase), f"anche altro, o niente: {frase}", T.cambia_formato(frase))

# ---- le caselle
t = fa(ARNIE)
ver(t[1] == ["007", "uliveto", 2025, datetime.datetime(2026, 10, 3), 12.5] and t[3][4] == 14.2 and len(t) == 4, "gli zeri davanti, le date e i decimali", t)
ver(fa("Codice;Pezzi\n00184;3\n20121;4\n")[2] == ["20121", 4], "un codice ha gli zeri: tutta la colonna resta scritta")
ver(fa("Nome;Telefono\nInes;3335550147\n")[1] == ["Ines", "3335550147"], "un telefono non e' un numero")
ver([r[1] for r in fa("Voce;Prezzo\na;1.234,50\nb;12,00 €\nc;980\nd;1.200\n")[1:]] == [1234.5, 12, 980, 1200], "i soldi all'italiana")
ver([r[1] for r in fa('Item,Price\na,"1,234.50"\nb,$12.00\nc,3.125\n')[1:]] == [1234.5, 12, 3.125], "i soldi all'americana, e 3.125 non diventa tremila")
ver([r[1] for r in fa("Voce;Kg\na;1,234\nb;0,5\n")[1:]] == [1.234, 0.5], "1,234 chili non sono milleduecento")
ver([r[0] for r in fa("Date,Total\n12/31/2026,5\n01/02/2026,6\n")[1:]] == [datetime.datetime(2026, 12, 31), datetime.datetime(2026, 1, 2)], "le date all'americana si capiscono da tutta la colonna")
ver([r[0] for r in fa("Quando;N\n31/12/2026 14:30;5\n2026-01-02;6\n99/99/2026;7\n")[1:]] == [datetime.datetime(2026, 12, 31, 14, 30), datetime.datetime(2026, 1, 2), "99/99/2026"], "data e ora; una data che non esiste resta com'e'")
ver([r[1] for r in fa("Nome;Carta\na;1234567890123456789\nb;12E3\nc;1-2\n")[1:]] == ["1234567890123456789", "12E3", "1-2"], "numeri lunghi e sigle non si rovinano")
ver(fa("Nome;Nota\nInes;=1+1\nFulvio;+39 333 5550147\n")[1:] == [["Ines", "=1+1"], ["Fulvio", "+39 333 5550147"]], "una casella che comincia con = resta un testo")
f = load_workbook(io.BytesIO(T.foglio([["A", "B"], ["x", "=1+1"]], ";"))).active["B2"]
ver(f.data_type == "s", "e non e' una formula neanche dentro al file", f.data_type)
ver(fa('Nome;Nota\nInes;"due\nrighe; e un punto e virgola"\n')[1][1] == "due\nrighe; e un punto e virgola", "a capo e separatore dentro una casella")
ver(fa("Città;Prezzo\nForlì;5 €\n", codifica="cp1252")[1] == ["Forlì", 5], "gli accenti di un CSV vecchio")
ver(fa("sep=;\nNome;N\nInes;2\n") == [["Nome", "N"], ["Ines", 2]], "la riga «sep=;» non e' un dato")
ver(fa("Nome\nInes\nFulvio\n") == [["Nome"], ["Ines"], ["Fulvio"]], "una colonna sola")
ver(T.righe_csv("Data,Euro\n01/12/2026,72,4\n02/12/2026,10,5\n".encode())[0][1:] == [["01/12/2026", "72,4"], ["02/12/2026", "10,5"]], "72,4 fra le virgole resta un numero solo")
ver([r[1] for r in fa("Voce;Sconto\na;10%\nb;12,5%\n")[1:]] == [0.1, 0.125], "le percentuali")
ver([r[1] for r in fa("Voce,Importo\nAffitto,1.200\nLuce,80\nAuto,2.500\n")[1:]] == [1200, 80, 2500], "«1.200» in un CSV con la virgola sono milleduecento")
ver([r[1] for r in fa("Frutto,Peso,Prezzo\nMele,1.200,2.10\nPere,2.500,3.40\n")[1:]] == [1.2, 2.5], "ma se i prezzi hanno il punto, 1.200 e' un chilo e due")
ver([r[1] for r in fa("Cosa,Dato\na,1.200\nb,2.500\n")[1:]] == ["1.200", "2.500"], "se non si capisce resta scritto com'era")
ver([r[0] for r in fa("Voce;Descrizione;Euro\n1.1;Scavo;100\n1.2;Muro;200\n1.10;Tetto;300\n")[1:]] == ["1.1", "1.2", "1.10"], "la voce 1.10 non e' la 1.1")
ver(fa("Nome;Entrata;Uscita\nAnna;8.30;12.30\n")[1] == ["Anna", "8.30", "12.30"], "le 8.30 restano le 8.30")
f = load_workbook(io.BytesIO(T.foglio([["Voce", "Prezzo"], ["a", "2,50"], ["b", "1.234,50"]], ";"))).active
ver((f["B2"].value, f["B2"].number_format, f["B3"].value, f["B3"].number_format) == (2.5, "0.00", 1234.5, "#,##0.00"), "2,50 e' un numero e si vede ancora 2,50", (f["B2"].number_format, f["B3"].number_format))
ver(len(fa('Nome;Nota\nAnna;"arriva tardi\nBea;ok\nCarla;ok\nDina;ok\n')) == 5, "una virgoletta mai chiusa non mangia le righe dopo", fa('Nome;Nota\nAnna;"arriva tardi\nBea;ok\nCarla;ok\nDina;ok\n'))
ver([T._come_si_vede(v, "") for v in (datetime.timedelta(hours=27, minutes=30), datetime.timedelta(hours=7, minutes=30), datetime.timedelta(minutes=-30), datetime.time(8, 30, 45), datetime.time(8, 30))] == ["27:30", "7:30", "-0:30", "08:30:45", "08:30"], "le ore del mese in un CSV: 27:30")
ver(fa("A;B\n;\nx;\n")[1:] == [[None, None], ["x", None]], "righe e caselle vuote restano al loro posto")
for storto in (b"", b"\n\n", b"\x00\x01", b'"', b"a;b\nc,d\ne\tf\n"):
    T.righe_csv(storto)
ver(True, "un file storto non ferma niente")

# ---- tutto il giro, su una cartella vera
(DOWN / "arnie.csv").write_text(ARNIE, "utf-8-sig")
SBAGLIATO = {"formato": "excel", "titolo": "arnie", "fogli": [{"nome": "Arnie", "righe": [["Arnia", "Postazione", "Regina", "Ultima visita", "Miele kg"], [7, "uliveto", 2025, "03/10/2026", 12.5]]}]}
LEGGI = ("pc_file_leggi", {"azione": "leggi", "file": ["Download/arnie.csv"]})
jack("nei download c'è arnie.csv, me lo fai diventare un file excel? lascialo pure lì", [LEGGI], [("crea_file", SBAGLIATO)], "Fatto.")
nati = list(DOWN.glob("*.xlsx"))
ver(len(nati) == 1 and nati[0].name == "arnie.xlsx", "il foglio e' nei Download, uno solo", [str(p) for p in nati])
t = righe(nati[0].read_bytes()) if nati else []
ver(len(t) == 4 and [r[0] for r in t[1:]] == ["007", "012", "015"], "l'AI ne scriveva una e senza zeri: ci sono tutte, com'erano", t)
ver((DOWN / "arnie.csv").read_text("utf-8-sig") == ARNIE, "il CSV e' rimasto com'era")

for p in DOWN.glob("*.xlsx"):
    p.unlink()
tante = "Codice;Nome;Euro\n" + "".join(f"{i:05d};Cliente {i};{i},50\n" for i in range(1, 5001))
(DOWN / "clienti.csv").write_text(tante, "utf-8")
prima = time.process_time()
jack("convertimi clienti.csv in excel, è nei download", [("pc_file_leggi", {"azione": "leggi", "file": ["Download/clienti.csv"]})], [("crea_file", {"formato": "excel", "titolo": "clienti"})], "Fatto.")
nati = list(DOWN.glob("*.xlsx"))
t = righe(nati[0].read_bytes()) if nati else []
ver(len(t) == 5001 and t[-1] == ["05000", "Cliente 5000", 5000.5], "cinquemila righe: tutte (prima si fermava a duemila senza dirlo)", (len(t), t[-1:]))
ver(time.process_time() - prima < 25, "e in poco tempo", time.process_time() - prima)

for p in DOWN.glob("*.xlsx"):
    p.unlink()
CON_TOTALE = {"formato": "excel", "titolo": "arnie", "fogli": [{"nome": "Arnie", "righe": [["Arnia", "Miele kg"], [7, 12.5], [12, 9], [15, 14.2], ["Totale", 35.7]]}]}
jack("da arnie.csv nei download fammi un excel con l'arnia e il miele, e il totale in fondo", [LEGGI], [("crea_file", CON_TOTALE)], "Fatto.")
nati = list(DOWN.glob("*.xlsx")) + list(DOC.rglob("*.xlsx"))
t = righe(nati[0].read_bytes()) if nati else []
ver([r[0] for r in t] == ["Arnia", "007", "012", "015", "Totale"] and [r[1] for r in t[1:4]] == [12.5, 9, 14.2], "chiede anche altro: il foglio e' dell'AI, ma gli zeri tornano", t)

for p in [*DOWN.glob("*.xlsx"), *DOC.rglob("*.xlsx")]:
    p.unlink()
(DOWN / "clienti.csv").write_text("Nome;Città;Telefono\nAnna;Pesaro;333 5550101\nBea;Milano;333 5550102\nCarla;Milano;333 5550103\n", "utf-8")
_r, volte = jack("Fammi un excel con i clienti di Milano, l'elenco è clienti.csv nei download", [("pc_file_leggi", {"azione": "leggi", "file": ["Download/clienti.csv"]})],
                 [("crea_file", {"formato": "excel", "titolo": "clienti di Milano", "fogli": [{"nome": "Milano", "righe": [["Nome", "Città", "Telefono"], ["Bea", "Milano", "333 5550102"], ["Carla", "Milano", "333 5550103"]]}]})], "Fatto.")
nati = [*DOWN.glob("*.xlsx"), *DOC.rglob("*.xlsx")]
t = righe(nati[0].read_bytes()) if nati else []
ver([r[0] for r in t] == ["Nome", "Bea", "Carla"], "«i clienti di Milano»: solo quelli", t)
ver(any("2 righe delle 3" in str(m.get("content")) for m in volte[-1]), "e all'AI si dice quante sono")

wb = Workbook()
wb.active.append(["Codice", "Nome", "Euro", "Quando"])
wb.active.append([7, "Ines", 12.5, datetime.date(2026, 10, 3)])
wb.active["A2"].number_format = "000"
o = io.BytesIO()
wb.save(o)
ver(T.csv_da(T.righe_excel(o.getvalue())).decode("utf-8-sig") == "Codice;Nome;Euro;Quando\r\n007;Ines;12,5;03/10/2026\r\n", "da Excel a CSV, come si vede sullo schermo", T.righe_excel(o.getvalue()))
s = {"tabelle_aperte": {"Download/soci.xlsx": o.getvalue()}}
ver((T.da_sola(s, "trasforma soci.xlsx in csv", {"formato": "csv"}) or {}).get("che") == "csv", "la richiesta e' riconosciuta")
wb.active["C3"] = "=C2*2"
o = io.BytesIO()
wb.save(o)
ver(T.righe_excel(o.getvalue()) == [], "una formula senza risultato: non si inventa, lo fa l'AI")

# ---- quando non e' la copia
s = {"tabelle_aperte": {"Download/a.csv": ARNIE.encode(), "Download/b.csv": ARNIE.encode()}}
ver(T.da_sola(s, "convertimi i csv in excel", {"formato": "excel"}) is None, "due tabelle e non si sa quale")
ver((T.da_sola(s, "convertimi i csv in excel", {"formato": "excel", "titolo": "b"}) or {}).get("da") == "Download/b.csv", "il titolo dice quale")
s = {"tabelle_aperte": {"Download/a.csv": ARNIE.encode()}}
ver(T.da_sola(s, "converti a.csv in excel", {"formato": "excel", "fogli": [{"righe": [["Mese", "Spesa"], ["Marzo", 3]]}]}) is None, "sta scrivendo un altro foglio")
for storto in (None, 5, [], {"formato": None}, {"formato": "excel", "fogli": "x"}, {"formato": "excel", "fogli": [5, None], "titolo": 7}):
    T.da_sola(s, "converti a.csv in excel", storto)
    T.con_gli_zeri(s, storto)
T.tieni({}, {"dove": "a.csv", "dati": 5})
T.tieni(s, {"dove": "c.csv", "dati": base64.b64encode(b"a;b").decode(), "peso": 900})
ver("c.csv" not in s["tabelle_aperte"], "un file arrivato a meta' non si copia")

raise SystemExit(0 if all(esiti) else 1)
