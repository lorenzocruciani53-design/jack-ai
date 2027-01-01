"""I quindici errori trovati rileggendo il codice da capo il 1/1/2027: le copie, i conti dalla richiesta, i seguiti (gli articoli stanno in test_articoli_ricontrollo.py)."""
import docx

from casa_finta import DOC, DOWN, fine, jack, pulita, ver
import datetime

from app import conti_dalla_richiesta as C, originale_resta as O

# 1. una copia solo se l'ha detto
for t in ("Modifica direttamente l'originale, non mi serve una copia", "Aggiorna il documento originale, non fare copie", "Il vecchio file non mi serve più, cambia la data", "Il contratto che ho nei Documenti ha la data sbagliata, mettici 3 marzo e lascia tutto il resto", "Accorcia la lettera di adesso e tieni il saluto",
          "Nell'originale c'è un errore, lascia tutto e correggi solo la data", "Cambia l'originale: la data resta il 3 marzo ma l'ora è alle 18", "Il foglio di adesso, ore.xlsx: la domenica lasciala vuota", "Correggi la lettera senza perdere il vecchio formato", "In inventario.xlsx segna che il vecchio trapano resta in archivio",
          "Il contratto attuale resta valido fino al 2029: aggiungi questa frase in fondo", "Sistema il documento che ho nei Documenti, relazione.docx, e lascialo in formato word", "La versione attuale va bene, cambia solo il titolo e lascia il resto"):
    ver(not O.vuole(t), f"si cambia quello: {t}")
for t in ("Cambia la data in contratto.docx ma tieni l'originale", "Il file che ho lascialo com'è, fammene uno nuovo con la data giusta", "Non modificare il file che ho, creane uno nuovo con la data giusta", "Fai una copia di contratto.docx e lì cambia la data", "Duplica listino.xlsx e nella copia alza i prezzi del 10%",
          "salva le modifiche in un nuovo file e lascia stare il vecchio", "il file di partenza non va toccato, metti il risultato in un altro file", "fammelo in un file nuovo, che quello di adesso mi serve", "la lettera di adesso conservamela, e fanne una con la data di marzo", "correggi il verbale, ma l'originale lo voglio tenere"):
    ver(O.vuole(t), f"si lavora su una copia: {t}")


def word(nome, *righe):
    w = docx.Document()
    for r in righe:
        w.add_paragraph(r)
    w.save(DOC / nome)


leggo = lambda nome: "\n".join(p.text for p in docx.Document(DOC / nome).paragraphs)
pulita()
word("contratto.docx", "Canone 400 euro al mese.", "Scade il 3 marzo 2027.")
word("contratto (versione nuova).docx", "Canone 450 euro, deciso con Ines.", "Scade il 3 marzo 2027.")
F = "Documenti/contratto.docx"
jack("In contratto.docx, nei Documenti, sposta la scadenza dal 3 marzo al 9 aprile 2027, ma tieni l'originale", [("pc_file_leggi", {"azione": "leggi", "file": [F]})], [("pc_file_cambia", {"azione": "cambia_testo", "file": [F], "cerca": "3 marzo 2027", "testo": "9 aprile 2027"})],
     *["Fatto: la copia con la scadenza nuova è nei Documenti, l'originale è rimasto com'era."] * 3)
ver("3 marzo" in leggo("contratto.docx") and "3 marzo" in leggo("contratto (versione nuova).docx") and "450" in leggo("contratto (versione nuova).docx"), "la versione nuova di un altro giorno non si tocca", [p.name for p in DOC.glob("*.docx")])
terzi = [p.name for p in DOC.glob("*.docx") if p.name not in ("contratto.docx", "contratto (versione nuova).docx")]
ver(len(terzi) == 1 and "9 aprile 2027" in leggo(terzi[0]) and "400" in leggo(terzi[0]), "la modifica sta nella copia di oggi", [(x, leggo(x)) for x in terzi])

# 2. «PRONTE» non finisce mai nel file
G = datetime.date
FATTI = {"righe": [{"Data": G(2027, m, 5), "Rata": 150, "Resta": 600 - 150 * m} for m in (1, 2, 3, 4)], "totali": {}, "note": []}
st = lambda: {"conti_dalla_richiesta": FATTI}
for a, dove in (({"righe": [["Data", "Rata", "Resta"], ["PRONTE"]]}, lambda m: m["righe"]), ({"fogli": [{"nome": "Rate", "righe": [["Data", "Rata", "Resta"], "PRONTE"]}]}, lambda m: m["fogli"][0]["righe"]), ({"sezioni": [{"titolo": "Rate", "testo": "Ecco:\nPRONTE"}]}, lambda m: m["sezioni"][0]["tabella"]),
                ({"sezioni": '[{"titolo": "Rate", "tabella": "PRONTE"}]'}, lambda m: m["sezioni"][0]["tabella"])):
    s = st()
    m = C.metti(s, a)
    ver(dove(m)[0] == ["Data", "Rata", "Resta"] and len(dove(m)) == 5 and s.get("righe_pronte_usate") and not C.rimasta(s, m), f"le righe vere: {a}", m)
m = C.metti(st(), {"file": ["Desktop/rate.csv"], "testo": "Data;Rata;Resta\nPRONTE"})["testo"].split("\n")
ver(m[0] == "Data;Rata;Resta" and m[1] == "05/01/2027;150;450" and len(m) == 5, "in un .csv, sotto alla sua testata", m)
ver(C.metti(st(), {"file": ["Desktop/rate.txt"], "testo": "Le rate:\nPRONTE\nCiao"})["testo"].split("\n")[1:3] == ["Data | Rata | Resta", "05/01/2027 | 150 | 450"], "in un testo semplice")
for a in ({"righe": ["PRONTE", ["Totale", 12]]}, {"valori": "PRONTE"}):
    ver(C.rimasta(st(), C.metti(st(), a)).startswith("NON SCRITTO ANCORA"), f"dove non si sa mettere, ci si ferma: {a}")
ver(not C.rimasta(st(), {"testo": "Le PIZZE PRONTE sono due"}) and not C.rimasta({}, {"testo": "PRONTE"}), "«pizze pronte» è un'altra cosa")
f = C.fai("righe=[{'Mese':1,'Tasso interesse':0.0345,'Interessi':0.345},{'Mese':2,'Tasso interesse':0.0312,'Interessi':0.312}]\ntotali={}\nnote=[]")
ver([r["Tasso interesse"] for r in f["righe"]] == [0.0345, 0.0312] and f["righe"][0]["Interessi"] == 0.35, "il tasso resta 3,45%, i soldi ai centesimi", f["righe"])
ver("tondo" not in str(C.domanda("x", G(2027, 1, 1))), "all'AI non si promette una funzione che non c'è")

# 3. il seguito di una ricerca resta con la sua domanda
from app import cambia_discorso as CD, il_documento_c_e as I, mai_cercato as M  # noqa: E402


def seguito(prima, risposta, adesso):
    return M._richieste({"detti_prima": [("user", prima), ("assistant", risposta)], "chiesto": adesso, "user_message": adesso, "messages": [{"role": "user", "content": adesso}]})[1]


for prima, risposta, adesso in (("Qual è il listino prezzi della Fiat Panda?", "Da 15.000 euro.", "e quella ibrida?"), ("Cosa prevede il contratto nazionale del commercio per le ferie?", "Sono 26 giorni.", "e per il part time?"), ("Cosa dice il regolamento della Serie A sui cambi?", "Cinque per squadra.", "e in Coppa Italia?"),
                                ("Che ore chiude il registro delle imprese a Pavia?", "Alle 12.30.", "e il sabato?")):
    ver(seguito(prima, risposta, adesso) == prima, f"«{adesso}» vuole la domanda di prima", seguito(prima, risposta, adesso))
for prima in ("Chi non ha pagato la quota? Guarda soci.xlsx", "Nel mio contratto quanto è il canone?", "Nei documenti ho il listino, quanto costa la piega?"):
    ver(seguito(prima, "Ugo.", "come unisco due pdf?") == "", f"stava in un file suo: {prima}", seguito(prima, "Ugo.", "come unisco due pdf?"))
ver(CD.su_un_file("Nel listino togli la piega") and not CD.su_un_file("Qual è il listino della Fiat Panda?", proprio=True), "per gli altri usi il listino resta un documento")

# 4. «togli 2 uova» parla della lista di prima
H = [("user", "Aggiungi 6 uova e 3 litri di latte a spesa.txt, nei Documenti"), ("assistant", "Fatto: ho aggiunto 6 uova e 3 litri di latte.")]
for t in ("togli 2 uova", "togli 1 litro di latte", "togli i 3 litri di latte", "nel verbale scrivi chi non ha pagato"):
    ver(not CD.nuovo(t, H) and not CD.un_conto(t), f"e' il seguito: {t}")
for t in ("togli 30 a 100", "togli il 20% da 150", "togli 15 euro da 80 euro", "dividi 100 euro tra me, Ines e Ugo", "quanto fa 12 per 9?"):
    ver(CD.un_conto(t), f"e' un conto: {t}")

# 5. un documento da fare da capo non si cerca
st = lambda t: {"sul_pc": True, "chiesto": t, "user_message": t, "detti_prima": [], "messages": [{"role": "user", "content": t}]}  # noqa: E731
for t in ("Compila la domanda di ferie: dal 3 al 10 agosto, scrivila in un file word", "Completa la scheda della torta: ingredienti uova e farina, falla in pdf", "Compila il registro presenze di gennaio, in excel, con i nomi Ugo e Ines"):
    ver(I.fermo(st(t), "crea_file", {"formato": "word"}) == "", f"lo fa Jack: {t}")
for t in ("Mi devi riempire il modulo della piscina, è nei documenti, si chiama delega ritiro, è un word", "Compila il modulo che mi hanno mandato, è in word", "riempi la delega per la piscina", "compila il modulo di iscrizione scaricato, poi fammelo anche in pdf"):
    ver(I.fermo(st(t), "crea_file", {"formato": "word"}).startswith("NON CREATO ANCORA"), f"c'è già: {t}")

# 6. «tutto il resto dividilo per tipo»
for t, tutti in (("Nella cartella Roba, nei Download, metti le foto in Foto e i PDF in Carte; tutto il resto dividilo per tipo.", True), ("Metti in ordine la cartella Roba, nei Download: le foto in Foto, i PDF in Carte.", False)):
    pulita()
    d = DOWN / "Roba"
    d.mkdir()
    for n in ("mare.jpg", "bolletta.pdf", "appunti.txt", "canzone.mp3"):
        (d / n).write_bytes(n.encode() * 20)
    jack(t, [("pc_file_leggi", {"azione": "elenca", "cartella": "Download/Roba"})], [("pc_file_cambia", {"azione": "sposta", "cartella": "Download/Roba", "per": "tipo"})], *["Fatto: la cartella Roba è in ordine."] * 4)
    sciolti = sorted(p.name for p in d.iterdir() if p.is_file())
    ver(sciolti == ([] if tutti else ["appunti.txt", "canzone.mp3"]), f"{t[-45:]}", sciolti)
fine()
