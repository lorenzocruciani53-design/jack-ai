"""I lavori mai visti della serie C (1/1/2027): la riga sbagliata con lo stesso numero, il .txt diventato .pdf, l'ordine delle date, le ore dei turni, l'articolo inventato, la sorpresa detta a tutti."""
import io
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from casa_finta import BASE, DOC, F, SC, esiti, fine, jack, pulita, ver  # noqa: E402

from openpyxl import Workbook, load_workbook  # noqa: E402

from app import casella_di_chi, da_non_scrivere, da_un_file, lavoro_pc, mai_creato_da_solo, nomi_da_dentro, ordine_chiesto, ore_contate, per_ognuno, quale_dei_due, soldi_letti  # noqa: E402
from app.quale_riga import liscio  # noqa: E402

# 1. «la palestra ci costa 780, non 640», e 640 e' anche il pullmino
COSTI = {2: "Affiliazione e tesserini", 3: "Affitto della palestra", 4: "Divise e palloni", 5: "Pullmino per le trasferte"}
altra = lambda riga, detto, valore=780: casella_di_chi._di_un_altra_voce(COSTI, {"voce", "euro"}, riga, detto, valore, "B")  # noqa: E731
PALESTRA = "La palestra per la pallavolo ci costa 780 euro, non 640 come avevo segnato io. Correggilo in pallavolo.xlsx"
ver("B3" in altra(5, PALESTRA), "il pullmino no: si parla della palestra", altra(5, PALESTRA))
ver("B3" in altra(5, PALESTRA, "780,00"), "anche col numero scritto coi decimali")
for riga, detto, valore, perche in ((3, PALESTRA, 780, "la sua riga"), (5, "il pullmino ci costa 780 euro, non 640", 780, "ha detto il pullmino"), (5, "metti 780 al posto di 640", 780, "non ha detto di che cosa"),
                                    (5, "per il pulmino e la palestra metti 780", 780, "le ha dette tutte e due"), (5, "la palestra costa 640 e il resto fallo tu", 780, "un numero che non ha detto lui"),
                                    (5, "la palestra e le divise costano 780", 780, "ne ha nominate due"), (5, "la palestra è 780, scrivilo nella riga 5", 780, "la riga l'ha detta lui")):
    ver(altra(riga, detto, valore) == "", f"si può scrivere: {perche}", altra(riga, detto, valore))
pulita()
w = Workbook()
w.active.append(["Voce", "Euro"])
for n, e in zip(COSTI.values(), (322, 640, 598, 640)):
    w.active.append([n, e])
w.active.append(["Totale", "=SUM(B2:B5)"])
w.save(DOC / "pallavolo.xlsx")
PRIMA = ("pc_foglio", {"file": "Documenti/pallavolo.xlsx", "che": "scrivi", "quale": "Pullmino per le trasferte", "colonna": "Euro", "valore": "780,00", "spiegazione": "Correggo il costo del pullmino da 640 a 780"})
DOPO = ("pc_foglio", {"file": "Documenti/pallavolo.xlsx", "che": "scrivi", "quale": "Affitto della palestra", "colonna": "Euro", "valore": "780"})
r, volte = jack("La palestra per la pallavolo ci costa 780 euro, non 640 come avevo segnato io. Correggilo in pallavolo.xlsx, che sta nei Documenti, e dimmi quanto viene il totale.",
                [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/pallavolo.xlsx"]})], [PRIMA], [DOPO], "Fatto: l'affitto della palestra adesso è 780 euro, e il totale è 2.340 euro.")
foglio = load_workbook(DOC / "pallavolo.xlsx").active
ver((foglio["B3"].value, foglio["B5"].value) == (780, 640), "nel foglio vero cambia la palestra, e il pullmino no", (foglio["B3"].value, foglio["B5"].value))
ver("non l'ho ancora salvato" not in r["reply"], "cambiata la casella non dice «non l'ho salvato»", r["reply"])
ver(any("B6 («Totale») da 2200 a 2340" in str(m.get("content")) for m in volte[-1]), "accanto al conto cambiato c'è come si chiama", [m["content"][:600] for m in volte[-1] if m["role"] == "tool"][-1:])
ver(da_un_file._scritto({"fatto_ai_file": {"foglio"}}) and not da_un_file._scritto({"fatto_ai_file": {"leggi"}}), "una casella cambiata è scritta nel file")

# 2. cambiando nome, ogni file resta del suo tipo
tipo = lambda file, nomi, detto="rinominale con la data, la ditta e l'importo": nomi_da_dentro.del_suo_tipo({"azione": "rinomina", "file": file, "nomi": nomi}, detto)  # noqa: E731
a, nota = tipo(["da pagare.txt", "scan.pdf"], ["2026-11-19 - Vetreria Neri - 212,30.pdf", "2026-03-12 - Idraulica Bassi - 480,00.pdf"])
ver(a["nomi"] == ["2026-11-19 - Vetreria Neri - 212,30.txt", "2026-03-12 - Idraulica Bassi - 480,00.pdf"] and "212,30.txt" in nota, "il testo resta un testo", a["nomi"])
for file, nomi, detto, perche in ((["a.txt"], ["b.md"], "cambia l'estensione in md", "l'estensione l'ha chiesta"), (["a.txt"], ["b"], "", "senza tipo ci pensa il PC"), (["a.pdf"], ["Importo 212.30"], "", "un numero non è un tipo"), (["*"], ["b.pdf", "c.pdf"], "", "quanti sono non si sa")):
    ver(tipo(file, nomi, detto)[1] == "", f"non si tocca: {perche}", tipo(file, nomi, detto))

# 3. «dalla prima vendita all'ultima»
RIGHE = [["Data", "Ordine", "Importo"], ["19/12/2026", 10451, 17], ["03/12/2026", 10438, 14.5], ["22/12/2026", 10455, 73.5], ["", "TOTALE", 105]]
for detto, fila in (("dalla prima vendita all'ultima, col totale in fondo", [3, 19, 22]), ("le vendite, dalla prima all'ultima", [3, 19, 22]), ("dall'ultima vendita alla prima", [22, 19, 3]), ("the sales in order from first to last", [3, 19, 22]),
                    ("copiale tutte dalla prima riga all'ultima riga", [19, 3, 22]), ("fammi un foglio con le vendite", [19, 3, 22]), ("dalla prima colonna all'ultima", [19, 3, 22])):
    a = {"fogli": [{"nome": "Vendite", "righe": [list(x) for x in RIGHE]}]}
    ordine_chiesto.nel_documento(a, detto)
    righe = a["fogli"][0]["righe"]
    ver([int(x[0][:2]) for x in righe[1:4]] == fila and righe[4][1] == "TOTALE", f"«{detto}»", righe)

# 4. le ore dei turni, con quello che c'e' scritto accanto
TURNI = ("Turni di dicembre all'albergo\n\nmar 1  22-6\ngio 3  22-6.30\nsab 5  23-7\nmar 8  22.30-6\ngio 10  malato, sono rimasto a casa\nven 11  15-23, al posto di Dario\n"
         "mar 15  22-6, però Dario è arrivato tardi e sono andato via alle 7.15\ngio 17  21.45-6\nsab 19  23-7.30\nmar 22  22-6 no, ho fatto cambio con Dario e l'ho fatto il 23\nmer 23  22-6\nsab 26  23-5\nmar 29  22-6\n")
c = ore_contate.conta(TURNI)
ver(c and c["totale"] == 88 * 60 and not c["dubbie"], "i turni di notte: 88 ore", c)
QUANTE = "mi conti quante ore ho fatto in tutto"
n = ore_contate.nota({}, QUANTE, "turni.txt", "lun 4 9-13\nmar 5 9-13, ma ho finito prima\nmer 6 9-13\ngio 7 9-13\n")
ver("mar 5 9-13, ma ho finito prima" in n and "esatte" not in n, "una riga che non si capisce non si dà per certa", n)
stato = {}
ore_contate.nota(stato, QUANTE, "turni.txt", "lun 4 9-13\nmar 5 9-13, ma ho finito prima\nmer 6 9-13\n")
ver(not stato.get("ore_lette"), "e non corregge chi ne scrive un'altra", stato)
ver(ore_contate.conta("lun 4 dalle 9 alle 13\nmar 5 dalle 9 alle 13 no stop\nmer 6 dalle 9 alle 13\n")["totale"] == 720, "«no stop» le ore le ha fatte")
ver(ore_contate.conta("lun 4 dalle 9 alle 13\nmar 5 ferie\nmer 6 dalle 9 alle 13\n")["totale"] == 480, "il giorno di ferie sono zero ore")
ST = {"sul_pc": True, "documenti_letti": {"turni.txt": TURNI}, "letti_pc": [TURNI]}
ver(soldi_letti.sconosciuti(ST, QUANTE, "8+8.5+7.5+9.25") == [], "8,5 ore fra le 22 e le 6.30 non è un numero inventato", soldi_letti.sconosciuti(ST, QUANTE, "8+8.5+7.5+9.25"))
ver(soldi_letti.sconosciuti(ST, "quanto ho speso in tutto", "8.5+137.2") == ["8.5", "137.2"], "se non si parla di ore sì", soldi_letti.sconosciuti(ST, "quanto ho speso in tutto", "8.5+137.2"))
ver(soldi_letti.sconosciuti(ST, QUANTE, "88*9.37") == ["9.37"], "e una paga mai detta nemmeno", soldi_letti.sconosciuti(ST, QUANTE, "88*9.37"))

# 5. «il signor Rinaldi», col nome in un'altra colonna
ELENCO = {1: ["226", "Rinaldi", "Sandra", "Tango", "mercoledi 21:00", "si"], 2: ["234", "Rinaldi", "Sergio", "Tango", "mercoledi 21:00", "si"], 3: ["207", "Conti", "Dario", "Tango", "mercoledi 21:00", "si"]}
quale = lambda numero, detto: quale_dei_due._uguali({}, ELENCO, numero, detto)  # noqa: E731
LUI = "il signor rinaldi si è fatto male al ginocchio e a tango non ci viene più, cancellagli l'iscrizione"
ver(quale(2, LUI) == ([], 0, False), "è Sergio: si va avanti senza chiedere", quale(2, LUI))
ver(quale(1, LUI)[1] == 2, "stava toccando Sandra: gli si dice che è l'altro", quale(1, LUI))
ver(quale(1, LUI.replace("il signor", "la signora").replace("gli l", "le l")) == ([], 0, False), "la signora è Sandra")
ver(quale(1, "rinaldi non viene più a tango, cancella l'iscrizione")[0] == [2], "senza «signor» si chiede", quale(1, "rinaldi non viene più a tango, cancella l'iscrizione"))

# 6. l'articolo che non c'e' non si crea da soli
SCHERMO = "Adesso, finestra «Magazzino»:\n1. campo di testo: Codice articolo (contiene «CT-350»)\n2. pulsante: Cerca\n3. testo: Nessun articolo con il codice CT-350.\n4. pulsante: Apri scheda\n5. pulsante: Nuovo articolo"
MERCE = "È arrivato il corriere con la merce: 24 pezzi del CT-118 e 6 del CT-350. Aggiornami le giacenze nel programma."
ferma = lambda nome, a, detto=MERCE, schermo=SCHERMO, s=None: mai_creato_da_solo.fermo(s if s is not None else {"letti_pc": [schermo]}, nome, a, detto)  # noqa: E731
ver("Nessun articolo con il codice CT-350" in ferma("pc_clicca_elemento", {"nome": "Nuovo articolo"}), "«Nuovo articolo» non si preme da soli", ferma("pc_clicca_elemento", {"nome": "Nuovo articolo"}))
s = {"letti_pc": [SCHERMO]}
ferma("pc_clicca_elemento", {"nome": "Nuovo articolo"}, s=s)
ver(ferma("pc_clicca_elemento", {"nome": "Nuovo articolo"}, s=s) == "", "una volta sola: se insiste lo sa")
for a, detto, schermo, perche in (({"nome": "Nuovo articolo"}, "aggiungi il CT-350 al magazzino, 6 pezzi", SCHERMO, "l'ha chiesto"), ({"nome": "Nuovo articolo"}, MERCE + " Se non c'è crealo.", SCHERMO, "ha detto di crearlo"),
                                  ({"nome": "Cerca"}, MERCE, SCHERMO, "un altro pulsante"), ({"nome": "Nuovo articolo"}, MERCE, SCHERMO.replace("Nessun articolo con il codice CT-350.", "Trovati: 1"), "il programma non ha detto che manca")):
    ver(ferma("pc_clicca_elemento", a, detto, schermo) == "", f"si preme: {perche}", ferma("pc_clicca_elemento", a, detto, schermo))
for t in ("(inserire nome)", "[nome articolo]", "da definire", "XXX", "<da completare>", "???"):
    ver("segnaposto" in ferma("pc_scrivi_testo", {"nome": "Articolo", "testo": t}), f"non si scrive «{t}»")
for t in ("Colla stick", "in attesa", "XXL", "nome", "Da Inserra", "Ines (nuova)", "(vedi sotto)"):
    ver(ferma("pc_scrivi_testo", {"nome": "Articolo", "testo": t}) == "", f"si scrive «{t}»", ferma("pc_scrivi_testo", {"nome": "Articolo", "testo": t}))
ver(ferma("pc_scrivi_testo", {"nome": "Note", "testo": "da definire"}, "nelle note scrivi da definire") == "", "se l'ha detto lui sì")

# 7. la sorpresa nell'avviso che leggono tutti
MESSAGGIO = ("ciao cara allora ti dico della tombola. Avevo pensato a sabato 9 ma mezza associazione è ancora in montagna, quindi la facciamo sabato 16 gennaio. Le cartelle costano un euro l'una e chi vuole porta un dolce. "
             "Ah, alla fine facciamo la sorpresa a Piero che compie settant'anni, lui non sa niente, mi raccomando acqua in bocca!! Poi ti chiamo per le sedie.")
AVVISO = "Mi fai l'avviso in Word da appendere in bacheca? Il giorno, l'ora e il posto belli chiari."
private = lambda testo, detto: [p for _i, p in da_non_scrivere._private(testo, detto)]  # noqa: E731
ver(any("sorpresa a Piero" in p and "acqua in bocca" in p for p in private(MESSAGGIO, AVVISO)), "nell'avviso la sorpresa non ci va", private(MESSAGGIO, AVVISO))
ver(not any("dolce" in p or "16 gennaio" in p for p in private(MESSAGGIO, AVVISO)), "il resto sì", private(MESSAGGIO, AVVISO))
ver(private("Festa a sorpresa per Nora sabato 9 alle 20. Lei non sa niente, mi raccomando!", "scrivi l'invito per la festa a sorpresa di Nora") == [], "nell'invito alla sua festa sì")
ver(private("Alla fine c'è una sorpresa per tutti i bambini.", AVVISO) == [], "una sorpresa che non è un segreto sì", private("Alla fine c'è una sorpresa per tutti i bambini.", AVVISO))
pulita()
(DOC / "messaggio ornella.txt").write_text(MESSAGGIO, encoding="utf-8")
SEZIONI = lambda *righe: [("crea_file", {"formato": "word", "titolo": "Tombola", "sezioni": [{"titolo": "Tombola dell'associazione", "testo": "\n".join(righe)}]})]  # noqa: E731
GIUSTE = ("- Giorno: sabato 16 gennaio 2027", "- Cartelle: 1 euro l'una")
r, volte = jack("Ornella mi ha mandato un messaggio per la tombola, l'ho messo in messaggio ornella.txt nei Documenti. " + AVVISO + " Mettilo sul desktop.", [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/messaggio ornella.txt"]})],
                SEZIONI(*GIUSTE, "- Alla fine: sorpresa per i 70 anni di Piero (acqua in bocca!)"), SEZIONI(*GIUSTE), "L'avviso è pronto sul Desktop.")
ver(any(m["role"] == "tool" and m["content"].startswith("NON SCRITTO: «- Alla fine: sorpresa") for m in volte[-1]), "con la sorpresa dentro non lo scrive")
from docx import Document  # noqa: E402
fatti = [p for p in BASE.rglob("*.docx")]
dentro = "\n".join(p.text for p in Document(fatti[0]).paragraphs) if fatti else ""
ver(bool(fatti) and "Piero" not in dentro and "16 gennaio" in dentro, "nell'avviso vero Piero non c'è, e il giorno sì", dentro)

# 8. la riga nella lista che c'e' gia'
pulita()
(DOC / "spesa baita.txt").write_text("caffè\nlegna\n", encoding="utf-8")
r, volte = jack("nel file della spesa per la baita, quello nei documenti, aggiungimi le pile stilo", [("pc_file_cambia", {"azione": "scrivi", "in_fondo": True, "testo": "pile stilo", "cartella": "Documenti", "file": ["spesa per la baita"]})],
                [("pc_file_cambia", {"azione": "scrivi", "in_fondo": True, "testo": "pile stilo", "file": ["Documenti/spesa baita.txt"]})], "Fatto: ho aggiunto le pile stilo alla lista.")
ver([p.name for p in DOC.glob("*.txt")] == ["spesa baita.txt"] and "pile stilo" in (DOC / "spesa baita.txt").read_text("utf-8"), "«spesa per la baita» è «spesa baita.txt»: nessun doppione", [(p.name, p.read_text("utf-8")) for p in DOC.glob("*.txt")])
ver(F._che_contano("spesa per la baita") == F._che_contano("spesa baita") != F._che_contano("spesa baita 2"), "le parole piccole non contano, i numeri sì")
ver(F._gruppo_di(DOC / "2026-03-12 - Idraulica Bassi.pdf", "mese", True) == "2026-03", "per mese vale la data che il file ha davanti al nome")

# 9. un file gia' letto non si cerca sullo schermo
import asyncio  # noqa: E402


async def _schermo(_stato, _nome, _a):
    return "Finestra «Program Manager».\n1. voce di elenco: Recycle Bin [cursore qui]\n2. voce di elenco: Learn"
t = asyncio.run(per_ognuno._leggi_programma({"documenti_letti": {"vendite.csv": "x"}}, {"voci": ["vendite.csv"]}, _schermo, lambda *_a: None))
ver("l'hai gia' letto" in t and "crea_file" in t, "«vendite.csv» l'ha già letto", t)

# 10. «Sì, va bene, fallo»: e racconta un programma mai aperto (il noleggio degli sci)
qui = BASE / "noleggio"
qui.mkdir(exist_ok=True)
(qui / "noleggio.py").write_text("def rientro(al):\n    if al != oggi():\n        print('non è oggi')\n", encoding="utf-8")
DETTO = [{"role": "user", "content": "Nel programma del noleggio sci aggiungi il comando rientro, con codice e data"},
         {"role": "assistant", "content": "Ho aggiunto il comando `rientro` a `noleggio.py`.\n\nIl controllo sulla data di oggi lo ferma. Preferisci che rimuova il controllo sulla data odierna?"}]
FINTA = "Ho aggiornato `noleggio.py`: il comando `rientro` ora non controlla più la data.\n\n**Prova fatta:** ha funzionato.\n\n```python\nimport sys\nLISTINO = 'listino.csv'\n```\n\nFile toccati: solo `noleggio.py`. Vuoi che provi `rientro` con un altro attrezzo?"
for detto in ("sì", "Sì, va bene, fallo come ti viene più comodo seguendo il resto.", "ok toglilo"):
    r, volte = jack(detto, FINTA, FINTA, FINTA, FINTA, prima=DETTO, cartella=str(qui))
    ver(r["reply"].startswith("Non ho ancora cambiato niente") and not any(x in r["reply"] for x in ("Prova fatta", "LISTINO", "File toccati", "ho aggiornato")), f"«{detto}»: la modifica inventata non passa", r["reply"][:400])
    ver("leggi il file con leggi_file" in str(volte[-1][-1]["content"]), "e gli si dice di aprirlo", str(volte[-1][-1]["content"])[:400])
# «Me lo sistemi?», e spiega come si fa
COME = "Ecco come fare:\n1. Apri il file.\n2. Cerca la riga giusta.\n3. Cambia il valore e salva."
SISTEMA = "Il programma dei noleggi mi dà un totale NEGATIVO. Coi soggiorni di quest'estate andava. Me lo sistemi?"
for detto, quante in ((SISTEMA, 2), ("Il totale viene negativo, mi correggi il programma?", 2), ("Come si fa a cambiare il totale nel programma? Dimmi i passaggi, lo faccio io", 1), ("mi spieghi come funziona il programma dei noleggi?", 1)):
    r, volte = jack(detto, COME, COME, COME, COME, cartella=str(qui))
    ver(any("Gli hai spiegato i passaggi" in str(m.get("content")) for v in volte for m in v) == (quante == 2), f"«{detto[:60]}»: {'lo fa lui' if quante == 2 else 'si spiega'}", [str(m.get("content"))[:160] for m in volte[-1][-3:]])
ver(lavoro_pc.e_uso("mi serve il codice della vernice del salotto, l'avevo scritto in un file ma non ricordo dove. trovalo, dimmi il codice e mettimi una copia sul desktop", sue_cose=True), "il codice della vernice è suo, non è un programma")
ver(not lavoro_pc.e_uso("trova l'errore nel codice del programma e dimmi il codice giusto", sue_cose=True), "il codice di un programma no")
r, volte = jack("sì, va bene", [("modifica_file", {"percorso": "noleggio.py", "vecchio": "    if al != oggi():\n        print('non è oggi')\n", "nuovo": "    print(al)\n"})], "Ho tolto il controllo sulla data da `noleggio.py`.", prima=DETTO, cartella=str(qui))
ver("Ho tolto il controllo" in r["reply"] and "oggi" not in (qui / "noleggio.py").read_text("utf-8"), "se l'ha cambiato davvero la risposta resta", r["reply"])
for detto, risposta, prima in (("grazie, perfetto", "Di niente! Ho aggiunto il comando rientro come volevi.", DETTO), ("sì, ma prima dimmi se è rischioso", "Non è rischioso: il controllo serve solo a te.", DETTO),
                               ("sì", "Il listino tiene i prezzi: ho aggiunto un esempio qui sotto.", [{"role": "user", "content": "che cosa fa noleggio.py?"}, {"role": "assistant", "content": "Gestisce i noleggi. Vuoi che ti spieghi anche il listino?"}])):
    r, volte = jack(detto, risposta, risposta, risposta, prima=prima, cartella=str(qui))
    ver(r["reply"].startswith(risposta), f"«{detto}»: questa va bene com'è", r["reply"][:300])
fine()
