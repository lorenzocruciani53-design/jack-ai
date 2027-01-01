"""Altri tre lavori mai visti rifatti giusti (1/1/2027): il foglio delle vendite coi nomi com'erano, la data in fondo al posto di quella vecchia, la foto che non stava in nessuna cartella. Nomi inventati."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from casa_finta import DOC, DOWN, SC, fine, jack, pulita, ver  # noqa: E402

from docx import Document  # noqa: E402
from openpyxl import load_workbook  # noqa: E402

from app import data_in_fondo, gia_concluso, lavoro_pc, nella_cartella, pronti_fogli, rimasti_li, tabella_com_e, tabelle_scritte  # noqa: E402

# 1. le vendite: divise da «^», con una virgola e un punto e virgola dentro ai nomi
CSV = ("Order^Date^Item^Qty^Amount\n10451^12/19/2026^Candela al caffè^2^17.00\n10438^12/03/2026^Candela lavanda, grande^1^14.50\n10455^12/22/2026^Set regalo; tre pezzi^3^73.50\n")
Q = ("Dal sito dove vendo le candele ho scaricato le vendite di dicembre, vendite.csv nei Download, ma si apre tutto ammucchiato e le date sono scritte all'americana. "
     "Fammene un foglio Excel fatto bene sul desktop, dalla prima vendita all'ultima, col totale incassato in fondo.")
ver(nella_cartella.da_creare(Q) and nella_cartella.da_creare("fammene un Excel sul desktop") and not nella_cartella.da_creare("apri il foglio Excel e fammene vedere una riga"), "«fammene un foglio Excel» ne vuole uno nuovo")
for q in (Q, "Fammene un foglio Excel fatto bene sul desktop", "fammelo in Word sul desktop", "Preparami un foglio Excel fatto bene sul desktop"):
    ver(lavoro_pc.cartella_chiesta(q) == "Desktop", f"lo vuole sul desktop: {q[-60:]}", lavoro_pc.cartella_chiesta(q))
for q, dove in (("ho scaricato la bolletta: mettila nei Documenti", "Documenti"), ("ho salvato la lettera nei Documenti", ""), ("salva la lettera nei Documenti", "Documenti"), ("ho messo tutto nei Download, fammi un Excel sul desktop", "Desktop")):
    ver(lavoro_pc.cartella_chiesta(q) == dove, f"«{q}»: {dove or 'non dice dove'}", lavoro_pc.cartella_chiesta(q))
ver(tabella_com_e.righe_csv(CSV.encode())[1] == "^" and tabella_com_e.righe_csv(CSV.encode())[0][2][2] == "Candela lavanda, grande", "un file diviso da «^» si legge", tabella_com_e.righe_csv(CSV.encode()))
RIGHE = [["Ordine", "Data", "Articolo", "Quantità", "Importo"], ["10438", "03/12/2026", "Candela lavanda grande", "1", "14,50"], ["10451", "19/12/2026", "Candela al caffè", "2", "17,00"], ["10455", "22/12/2026", "Set regalo tre pezzi", "3", "73,50"], ["", "Totale", "", "", "105,00"]]
T = "Ordine;Data;Articolo;Quantità;Importo\n10455;22/12/2026;Set regalo; tre pezzi;3;73,50\n10458;28/12/2026;Candela al caffè;1;8,50\n10451;19/12/2026;Candela al caffè;2;17,00\n;Totale;;;99,00"
ver(tabelle_scritte.dal_testo(T)[1] == ["10455", "22/12/2026", "Set regalo; tre pezzi", "3", "73,50"] and len(tabelle_scritte.dal_testo(T)[4]) == 5, "«Set regalo; tre pezzi» è una casella sola", tabelle_scritte.dal_testo(T))
ver(tabelle_scritte.dal_testo("Nome; Città\nAda; Roma\nUgo; Pisa") == [["Nome", "Città"], ["Ada", "Roma"], ["Ugo", "Pisa"]], "e «Nome; Città» sono due")
for a in ({"file": "Desktop/vendite.xlsx", "testo": T}, {"file": "Desktop/vendite.xlsx", "testo": json.dumps(RIGHE, ensure_ascii=False)}):
    n = pronti_fogli.tutto_nuovo("pc_file_cambia", a, "NON SCRITTO: un foglio Excel non e' un file di testo: scritto cosi' non si apre.", Q, [])
    ver(n and n["formato"] == "excel" and len(n["fogli"][0]["righe"]) == 5, "il foglio scritto come testo nasce subito come Excel", n)
n = pronti_fogli.tutto_nuovo("pc_file_cambia", {"azione": "scrivi", "file": RIGHE, "cartella": "Desktop", "in": "vendite.xlsx"}, "Errore: Di' il nome del file da scrivere, es. «Desktop/spesa.txt».", Q, [])
ver(n and n["titolo"] == "vendite" and n["fogli"][0]["righe"] == RIGHE, "anche con le righe al posto del nome", n)
for come in (("file", "Desktop/vendite di dicembre.xlsx", "testo", json.dumps(RIGHE, ensure_ascii=False)), ("crea_file",)):
    pulita()
    (DOWN / "vendite.csv").write_text(CSV, encoding="utf-8")
    mossa = ("pc_file_cambia", {"azione": "scrivi", come[0]: come[1], come[2]: come[3]}) if len(come) > 1 else ("crea_file", {"formato": "excel", "titolo": "vendite di dicembre", "cartella": "Desktop", "fogli": [{"nome": "Vendite", "righe": RIGHE}]})
    r, volte = jack(Q, [("pc_file_leggi", {"azione": "leggi", "file": ["Download/vendite.csv"]})], [mossa], "Ecco il foglio «vendite di dicembre.xlsx» sul desktop, col totale in fondo: 105,00 €.")
    fogli = sorted(SC.glob("*.xlsx"))
    celle = [[c.value for c in riga] for riga in load_workbook(fogli[0]).active.iter_rows()] if fogli else []
    nomi = {c for riga in celle for c in riga if isinstance(c, str)}
    ver(len(fogli) == 1 and {"Candela lavanda, grande", "Set regalo; tre pezzi"} <= nomi and not {"Candela lavanda grande", "Set regalo tre pezzi"} & nomi, f"i nomi degli articoli sono com'erano ({mossa[0]})", celle or [m["content"][:300] for m in volte[-1] if m["role"] == "tool"])
SEGNI = lambda v, q="fammi un excel", csv_=CSV: tabella_com_e.coi_suoi_segni({"tabelle_aperte": {"v.csv": csv_.encode()}}, {"fogli": [{"nome": "x", "righe": [["Articolo"], [v]]}]}, q)["fogli"][0]["righe"][1][0]  # noqa: E731
ver(SEGNI("Set regalo tre pezzi", "fammi un excel e togli le virgole dai nomi") == "Set regalo tre pezzi" and SEGNI("SET REGALO TRE PEZZI") == "SET REGALO TRE PEZZI" and SEGNI("Set regalo") == "Set regalo" and SEGNI(12) == 12, "se li voleva senza virgole, o sono altre parole, restano")

# 2. la data in fondo al regolamento
REG = "Nel regolamento della sala prove, regolamento sala.docx, sta nei Documenti, la disdetta adesso bisogna darla 5 giorni prima, non più 2. Correggilo tu, e in fondo mettici la data del 4 gennaio 2027."


def regolamento(fine_="Sabaudia, 12 marzo 2024"):
    pulita()
    d = Document()
    for t in ("Regolamento della sala prove", "Approvato dall'assemblea del 12 marzo 2024.", "Articolo 1. Si prenota almeno 2 giorni prima.", "Articolo 2. La disdetta va data almeno 2 giorni prima.", "Articolo 3. La sala si lascia pulita.",
              "Articolo 4. Le chiavi si riportano al custode.", "Articolo 5. Chi rompe paga.", *([fine_] if fine_ else []), "Il presidente", "Oreste Marini"):
        d.add_paragraph(t)
    d.save(DOC / "regolamento sala.docx")


leggi = lambda: [p.text for p in Document(DOC / "regolamento sala.docx").paragraphs]  # noqa: E731
CAMBIO = [("pc_file_cambia", {"azione": "cambia_testo", "file": ["Documenti/regolamento sala.docx"], "cerca": "La disdetta va data almeno 2 giorni prima", "testo": "La disdetta va data almeno 5 giorni prima"})]
for scrive in ("Aggiornato il 4 gennaio 2027", "4 gennaio 2027", "Data: 04/01/2027", "Ultimo aggiornamento: 4 gennaio 2027"):
    regolamento()
    r, volte = jack(REG, CAMBIO, [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/regolamento sala.docx"], "in_fondo": True, "testo": scrive})], "Fatto: la disdetta adesso va data 5 giorni prima, e in fondo c'è la data del 4 gennaio 2027.")
    ver(leggi()[-3:] == ["Sabaudia, 4 gennaio 2027", "Il presidente", "Oreste Marini"] and "assemblea del 12 marzo 2024" in leggi()[1], f"«{scrive}» cambia la data che c'era", leggi()[-4:])
regolamento()
r, volte = jack(REG, CAMBIO, "Fatto: la disdetta adesso è a 5 giorni. Che cosa devo scrivere in fondo, «Aggiornato il 4 gennaio 2027» o solo la data?",
                [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/regolamento sala.docx"], "in_fondo": True, "testo": "4 gennaio 2027"})], "Fatto: la disdetta è a 5 giorni e in fondo c'è la data del 4 gennaio 2027.")
ver(leggi()[-3] == "Sabaudia, 4 gennaio 2027" and "?" not in r["reply"], "non gli chiede come la vuole: la mette", (leggi()[-3:], r["reply"]))
regolamento(fine_="")
r, volte = jack(REG, CAMBIO, [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/regolamento sala.docx"], "in_fondo": True, "testo": "4 gennaio 2027"})], "Fatto: la disdetta è a 5 giorni e in fondo c'è la data.")
ver(leggi()[-1] == "4 gennaio 2027", "se una data non c'era si aggiunge", leggi()[-2:])
ver(data_in_fondo._sola("Aggiornato il 4 gennaio 2027", "scrivi in fondo aggiornato il 4 gennaio 2027") == "Aggiornato il 4 gennaio 2027", "se «aggiornato» l'ha detto lui resta")
PASSO = lambda nome, a: {"role": "assistant", "tool_calls": [{"id": "x", "function": {"name": nome, "arguments": json.dumps(a)}}]}  # noqa: E731
for q, passi, perche in ((REG, [PASSO("pc_file_cambia", {"file": "regolamento sala.docx", "testo": "04/01/2027"})], "l'ha messa"), ("Correggi regolamento sala.docx: la disdetta è 5 giorni.", CAMBIO and [PASSO("pc_file_cambia", {"file": "regolamento sala.docx"})], "non l'ha chiesta"),
                         ("In fondo a soci.docx e a turni.docx metti la data del 4 gennaio 2027", [PASSO("pc_file_leggi", {"file": "soci.docx"}), PASSO("pc_file_leggi", {"file": "turni.docx"})], "i documenti sono due")):
    ver(data_in_fondo.manca({"messages": passi}, "Fatto.", q) == "", f"la data non si chiede: {perche}", data_in_fondo.manca({"messages": passi}, "Fatto.", q))

# 3. la foto che non sta in nessuna cartella
FOTO = "Nelle Immagini c'è la cartella Telefono mamma. Lei mi ha scritto quali sono in un file lì dentro, cosa sono.txt. Me le dividi in cartelle come dice lei?"
FOTO = FOTO.replace("Nelle Immagini", "Nei Documenti")
cartella = DOC / "Telefono mamma"
SPOSTA = lambda numeri, dove: ("pc_file_cambia", {"azione": "sposta", "cartella": "Documenti/Telefono mamma", "file": [f"IMG_{n}.jpg" for n in numeri], "in": f"Documenti/Telefono mamma/{dove}"})  # noqa: E731
GUARDA = [("pc_file_leggi", {"azione": "elenca", "cartella": "Documenti/Telefono mamma"})]
for risposta, atteso in (("Fatto: il battesimo in una cartella e il mare nell'altra. Vuoi che faccia altro con queste foto?", 1), ("Fatto: battesimo e mare. IMG_0438 nel biglietto non c'è, e l'ho lasciata dov'era.", 0)):
    pulita()
    cartella.mkdir(exist_ok=True)
    for n in ("0412", "0413", "0420", "0421", "0438"):
        (cartella / f"IMG_{n}.jpg").write_bytes(b"\xff\xd8" + n.encode() * 200)
    (cartella / "cosa sono.txt").write_text("412 e 413 il battesimo\n420 e 421 il mare\n", encoding="utf-8")
    r, volte = jack(FOTO, GUARDA, [SPOSTA(("0412", "0413"), "Battesimo")], [SPOSTA(("0420", "0421"), "Mare")], risposta)
    ver(r["reply"].count("«IMG_0438.jpg» non l'ho messo in nessuna cartella") == atteso and (cartella / "IMG_0438.jpg").exists(), "la foto rimasta fuori la dice Jack" if atteso else "se l'ha già detto no", r["reply"])
    ver(not atteso or r["reply"].rstrip().endswith("?"), "e la domanda resta in fondo")
for q in ("Sì, procedi.", "sì", "sì grazie, vai"):
    ver("che cosa ti serve" in gia_concluso.vuole_altro(q, "Fatto: ho diviso le foto.\n\nVuoi che faccia altro con queste foto?"), f"«{q}» dopo «vuoi che faccia altro con queste foto?»: che cosa?")
ver(gia_concluso.vuole_altro("sì", "Fatto. Vuoi che metta in ordine anche le altre foto?") == "", "una proposta vera si fa")
ver(rimasti_li.quali({"messages": [], "chiesto": "sposta IMG_0412.jpg in Mare"}) == [], "se non c'è niente da dividere no")
fine()
