"""Gli errori trovati rileggendo da fuori le regole del 26/12/2026: due lettere che diventavano una, gli ordini, chi restava fuori. AI finta, cartelle finte, nomi inventati.

    python tests/test_rilettura_file.py
"""
import datetime

import casa_finta as C
from casa_finta import DOC, SC, jack, ver
import docx
import openpyxl
from app import colonna_si_no as G, da_un_file, entro_quando as E, lavoro_pc, nessuno_fuori as N, nomi_copiati as M, ordine_chiesto as O, passi_pc, quale_file as Q, una_sola_riga as U

OGGI = datetime.date(2026, 12, 26)
leggi = lambda f: [("pc_file_leggi", {"azione": "leggi", "file": [f]})]  # noqa: E731
scrivi = lambda f, t: [("pc_file_cambia", {"azione": "scrivi", "file": [f], "testo": t})]  # noqa: E731
testi = lambda: {str(p.relative_to(DOC)).replace("\\", "/"): p.read_text("utf-8") for p in DOC.rglob("*.txt")}  # noqa: E731


def clienti():
    C.pulita()
    for c in ("Rossi", "Bianchi"):
        (DOC / "Clienti" / c / "Contratti").mkdir(parents=True)


# ---- 1. lo stesso file per due persone sono due file
clienti()
T = "Leggere prima di firmare.\nPortare un documento.\nPortare il codice fiscale."
jack("Nei Documenti, in Clienti, metti un file leggimi.txt nella cartella Contratti di Rossi e in quella di Bianchi, con scritto: Leggere prima di firmare. Portare un documento. Portare il codice fiscale.",
     scrivi("Documenti/Clienti/Rossi/Contratti/leggimi.txt", T), scrivi("Documenti/Clienti/Bianchi/Contratti/leggimi.txt", T), "Fatto: leggimi.txt è in tutte e due le cartelle.")
ver(sorted(testi()) == ["Clienti/Bianchi/Contratti/leggimi.txt", "Clienti/Rossi/Contratti/leggimi.txt"], "uguale in due cartelle «Contratti»: due file", testi())
clienti()
promemoria = lambda chi, e: f"Promemoria per {chi}\nIl contratto scade il 31 gennaio.\nPortare un documento.\nPortare il codice fiscale.\nDa pagare: {e} euro"  # noqa: E731
jack("Nei Documenti, in Clienti, scrivi un promemoria.txt nella cartella Contratti di Rossi (deve 480 euro) e uno in quella di Bianchi (deve 510 euro): il contratto scade il 31 gennaio, portare un documento e il codice fiscale.",
     scrivi("Documenti/Clienti/Rossi/Contratti/promemoria.txt", promemoria("Rossi", 480)), scrivi("Documenti/Clienti/Bianchi/Contratti/promemoria.txt", promemoria("Bianchi", 510)), "Fatto: un promemoria in ognuna delle due cartelle.")
ver("480" in testi().get("Clienti/Rossi/Contratti/promemoria.txt", "") and "510" in testi().get("Clienti/Bianchi/Contratti/promemoria.txt", ""), "quasi uguali, uno per cliente: ognuno col suo", testi())
SOLLECITO = lambda chi, e: {"formato": "word", "titolo": "Sollecito di pagamento", "sezioni": [{"titolo": "", "testo": f"Gentile {chi},\nle ricordiamo che la quota condominiale non risulta ancora pagata.\nLa preghiamo di versarla entro il 31 gennaio sul conto del condominio.\nL'importo è di {e} euro.\nCordiali saluti\nL'amministratore"}]}  # noqa: E731
for chiesto in ("Scrivi in Word un sollecito al signor Rossi, che deve 480 euro, e al signor Bianchi, che ne deve 510. Mettili sul desktop.", "Prepara il sollecito di pagamento in Word per Rossi (480 euro) e per Bianchi (510 euro), sul desktop."):
    C.pulita()
    r, _v = jack(chiesto, [("crea_file", SOLLECITO("signor Rossi", 480))], [("crea_file", SOLLECITO("signor Bianchi", 510))], "Fatto: i due solleciti sono sul desktop.")
    detti = sorted(q.text for p in SC.rglob("*.docx") for q in docx.Document(p).paragraphs if "Gentile" in q.text)
    ver(detti == ["Gentile signor Bianchi,", "Gentile signor Rossi,"], f"due solleciti a due persone restano due: {chiesto[:40]}", (detti, r["reply"]))
C.pulita()
r, _v = jack("Scrivi in Word un sollecito al signor Rossi, che deve 480 euro. Mettilo sul desktop.", [("crea_file", SOLLECITO("signor Rossi", 480))], [("crea_file", SOLLECITO("signor Rossi", 490))], [("crea_file", SOLLECITO("signor Rossi", 480))], "Fatto.")
ver(len(list(SC.rglob("*.docx"))) == 1, "lo stesso sollecito rifatto resta uno", [p.name for p in SC.rglob("*.docx")])
ver(lavoro_pc.cartella_chiesta("Fammi un file col programma della festa: 9:30 accoglienza, 10:00 messa, sul desktop.") == "Desktop", "«…, sul desktop.» in fondo alla frase", lavoro_pc.cartella_chiesta("Fammi un file col programma della festa: 9:30 accoglienza, 10:00 messa, sul desktop."))

# ---- 2. in che ordine
for chiesto, testa, giusto in (("Fammi un foglio con il programma della giornata, in ordine di orario", "Orario", ["9:30", "10:00", "12:30", "15:00"]), ("Fammi una tabella con le spese in ordine di mese", "Mese", ["Gennaio", "Febbraio", "Marzo", "Aprile"]),
                               ("Mettimi le cose da fare in un foglio in ordine di priorità", "Priorità", ["Alta", "Media", "Bassa"]), ("Fammi l'elenco degli invitati in ordine di tavolo", "Tavolo", ["Tavolo 1", "Tavolo 2", "Tavolo 10"]),
                               ("Lista delle magliette in ordine di taglia", "Taglia", ["S", "M", "L", "XL"]), ("Elenco dei condomini in ordine di interno", "Interno", ["Int. 1", "Int. 2", "Int. 10"]), ("Classifica in ordine di posizione", "Posizione", ["1°", "2°", "10°"]),
                               ("Fammi il foglio dei turni in ordine di giorno", "Giorno", ["Lunedì", "Martedì", "Mercoledì"]), ("Elenco in ordine di piano", "Piano", ["Terra", "Primo", "Secondo"]), ("sorted by time please", "Time", ["9:30", "10:00", "14:00"])):
    for come, righe in (("già giusto", giusto), ("al contrario", giusto[::-1])):
        a = {"tabella": [[testa, "Che cosa"], *[[x, f"voce {i}"] for i, x in enumerate(righe)]]}
        O.nel_documento(a, chiesto)
        ver([r[0] for r in a["tabella"][1:]] == giusto, f"{testa.lower()}, {come}", [r[0] for r in a["tabella"][1:]])
for chiesto, testa, righe, giusto in (("Le presenze in ordine di mese", "Mese", ["Gennaio", "Dicembre", "Novembre"], ["Novembre", "Dicembre", "Gennaio"]), ("Le presenze in ordine di mese", "Mese", ["Giugno", "Dicembre", "Gennaio"], ["Gennaio", "Giugno", "Dicembre"]),
                                      ("Il programma in ordine di giorno", "Giorno", ["Venerdì", "Sabato", "Domenica", "Lunedì"], ["Venerdì", "Sabato", "Domenica", "Lunedì"]), ("Il programma in ordine di giorno", "Giorno", ["Giovedì", "Lunedì", "Martedì"], ["Lunedì", "Martedì", "Giovedì"]),
                                      ("I mesi in ordine di mese", "Mese", "Settembre Ottobre Novembre Dicembre Gennaio Febbraio Marzo Aprile Maggio Giugno Luglio Agosto".split(), "Settembre Ottobre Novembre Dicembre Gennaio Febbraio Marzo Aprile Maggio Giugno Luglio Agosto".split())):
    a = {"tabella": [[testa, "Che cosa"], *[[x, f"voce {i}"] for i, x in enumerate(righe)]]}
    O.nel_documento(a, chiesto)
    ver([r[0] for r in a["tabella"][1:]] == giusto, f"a cavallo dell'anno, o della settimana: {', '.join(giusto)[:40]}", [r[0] for r in a["tabella"][1:]])
CHIEDE = "Fammi il volantino col programma: gli orari in ordine, con che cosa si fa e dove."
a = {"testo": "Festa degli aquiloni\n- 10:00 Laboratorio (Prato)\n- 14:30 Gara di volo (Spiaggia)\n- 16:30 Premiazione (Palco)\n- 11:30 Volo degli aquiloni giganti (Spiaggia)\nVi aspettiamo!"}
O.nel_documento(a, CHIEDE)
ver(a["testo"].split("\n") == ["Festa degli aquiloni", "- 10:00 Laboratorio (Prato)", "- 11:30 Volo degli aquiloni giganti (Spiaggia)", "- 14:30 Gara di volo (Spiaggia)", "- 16:30 Premiazione (Palco)", "Vi aspettiamo!"], "le righe con l'ora di un volantino", a["testo"])

# ---- 3. una riga sola, o tutte
CONTRATTO = "Contratto di affitto\n1. Il presente contratto è stipulato con il signor Rossi per l'appartamento di via Tigli 4.\n2. Il signor Rossi versa 480 euro al mese.\n3. Il signor Rossi lascia una caparra di 960 euro.\n4. Le spese sono a carico del signor Rossi."
for chiesto in ("Nel contratto il signor Rossi in realtà si chiama Russo: correggilo.", "Cambia Rossi in Russo nel contratto", "In contratto.docx ho sbagliato il cognome, è Russo e non Rossi"):
    ver(U.righe(CONTRATTO, "Rossi", "Russo", chiesto) == ([], []), f"un cognome si cambia dappertutto: {chiesto[:40]}", U.righe(CONTRATTO, "Rossi", "Russo", chiesto))
TURNI = "Turni di gennaio\n- Ida: mattina, 8:00\n- Ugo: mattina, 8:00\n- Livio: mattina, 8:00\n- Berta: pomeriggio, 14:00"
for chiesto in ("Nei turni la mattina si comincia alle 8:30 e non alle 8, me l'ha detto Livio", "Livio dice che la mattina si attacca alle 8:30 invece che alle 8: correggi il foglio dei turni"):
    ver(U.righe(TURNI, "8:00", "8:30", chiesto) == ([], []), "chi l'ha detto non è la riga da cambiare", U.righe(TURNI, "8:00", "8:30", chiesto))
NOMI = "Turni\n- Carlo Neri: 8:00\n- Carla Neri: 8:00\n- Berta Galli: 8:00\n- Mario Sala: 8:00\n- Maria Riva: 8:00"
for chiesto, giusta in (("Carla comincia alle 9 e non alle 8", "- Carla Neri: 8:00"), ("Maria Riva comincia alle 9 e non alle 8", "- Maria Riva: 8:00"), ("Mario comincia alle 9 e non alle 8", "- Mario Sala: 8:00")):
    ver(U.righe(NOMI, "8:00", "9:00", chiesto) == ([giusta], []), f"Carla non è Carlo: {chiesto[:12]}", U.righe(NOMI, "8:00", "9:00", chiesto))
C.pulita()
d = docx.Document()
for x in CONTRATTO.split("\n"):
    d.add_paragraph(x)
d.save(DOC / "contratto.docx")
r, _v = jack("Nei Documenti c'è contratto.docx: nel contratto il signor Rossi in realtà si chiama Russo, correggilo.", leggi("Documenti/contratto.docx"), [("pc_file_cambia", {"azione": "cambia_testo", "file": ["Documenti/contratto.docx"], "cerca": "Rossi", "testo": "Russo"})],
             "Fatto: nel contratto adesso c'è scritto Russo.")
tutto = " ".join(p.text for p in docx.Document(DOC / "contratto.docx").paragraphs)
ver(tutto.count("Russo") == 4 and "Rossi" not in tutto and "non l'ho ancora" not in r["reply"], "quattro volte Rossi, quattro volte Russo, e non dice che manca un file nuovo", (tutto, r["reply"]))

# ---- 4. nessuno resta fuori per sbaglio
ISCRITTI = [{"Nome": "Ada Conti", "Telefono": "333 5550101", "Email": "ada@esempio.it"}, {"Nome": "Ugo Neri", "Telefono": "", "Email": "ugo@esempio.it"}, {"Nome": "Ida Sala", "Telefono": "333 5550103", "Email": ""}]
for chiesto, quanti in (("Aggiungi gli iscritti al foglio: non aggiungere chi c'è già, e se manca il telefono lascia la casella vuota.", 3), ("Aggiungi gli iscritti al foglio. Se manca il telefono non mettere niente, lo chiedo io.", 3),
                        ("Aggiungi gli iscritti al foglio. Dove manca il telefono non mettere zero, lascia vuoto.", 3), ("Aggiungi gli iscritti al foglio. Se non c'è l'email non metterla, il resto sì.", 3), ("Aggiungi gli iscritti al foglio. Non mettere righe vuote in mezzo.", 3),
                        ("Add these people to the sheet. Don't add blank rows.", 3), ("Aggiungi gli iscritti al foglio. Se a qualcuno manca il telefono non metterlo.", 2), ("Aggiungi gli iscritti al foglio, ma chi non ha il telefono lascialo fuori.", 2)):
    a, _d = N.senza_incompleti({}, {"che": "aggiungi", "righe": [dict(x) for x in ISCRITTI]}, chiesto)
    ver(len(a["righe"]) == quanti, f"{quanti} su 3: {chiesto[33:110]}", a["righe"])
CONCORSO = ("Aggiungi i presepi al foglio, uno per riga. Se invece in una domanda manca la larghezza, nell'elenco non metterlo: scrivimi nome, telefono e che cosa manca in un file incompleti.txt, sempre nella cartella Presepi.")
s = {}
PRESEPI = [{"Nome": "Rosa Valli", "Materiale": "terracotta", "Larghezza (cm)": "80", "Telefono": "333 5550131"}, {"Nome": "Nello Ricci", "Materiale": "ceramica", "Larghezza (cm)": "", "Telefono": "333 5550134"}]
a, _d = N.senza_incompleti(s, {"che": "aggiungi", "righe": PRESEPI}, CONCORSO)
b = {"testo": "Nello Ricci: manca larghezza (cm)"}
detto = N.col_recapito(s, b, CONCORSO)
ver(len(a["righe"]) == 1 and b["testo"] == "Nello Ricci, 333 5550134: manca larghezza (cm)" and "telefono" in detto, "«scrivimi nome, telefono e che cosa manca»: il telefono ce lo mette l'app", (b, detto))
for testo in ("Nello Ricci, 333 5550134: manca larghezza", "Nello Ricci (333-5550134): manca larghezza", "Rosa Valli: tutto bene"):
    b = {"testo": testo}
    ver(N.col_recapito(s, b, CONCORSO) == "" and b["testo"] == testo, f"se c'è già, o parla d'altri, non tocca: {testo[:34]}", b)
b = {"testo": "Nello Ricci: manca larghezza (cm)"}
ver(N.col_recapito(s, b, "Aggiungi i presepi. Se manca la larghezza non metterlo: scrivimi il nome in incompleti.txt") == "" and "333" not in b["testo"], "se il telefono non l'ha chiesto non lo mette", b)

# ---- 5. due condizioni, due colonne
SOCI = "Socio | Quota | Pagato | Come | Tessera ritirata\nAda Ricci | 30 | sì | contanti | sì\nBruno Neri | 30 | no | | no\nCarla Bassi | 50 | sì | bonifico | no\nDino Galli | 30 | sì | bonifico | sì\nElsa Moro | 50 | sì | contanti | no"
for chiesto in ("Fammi un elenco di chi ha pagato in contanti", "Fammi un elenco di chi ha pagato ma non ha ritirato la tessera", "Fammi la lista di quelli che hanno pagato 50 euro", "Fammi un elenco di chi ha pagato con bonifico", "Fammi un elenco con chi ha pagato e chi no"):
    s = {}
    ver(G.nota(s, chiesto, {"a": SOCI}).strip() == "" and G.nel_file(s, {"testo": "- Ada Ricci\n- Elsa Moro"}, chiesto) == "", f"non impone un elenco a metà: {chiesto[14:]}", G.nota({}, chiesto, {"a": SOCI})[:200])
s = {}
ver("Sono 4 su 5" in G.nota(s, "Fammi un elenco di chi ha pagato", {"a": SOCI}) and s["righe_si_no"]["altre"] == ["Bruno Neri"], "una condizione sola: la regola c'è", s)

# ---- 6. le righe con «no» le toglie l'app
C.pulita()
w = openpyxl.Workbook()
w.active.title = "Programma"
for x in (("Ora", "Che cosa", "Dove", "Referente", "Telefono", "Aperto a tutti"), ("08:00", "Montaggio dei gazebo", "Ingresso", "Livio Ruggeri", "333 5550181", "no"), ("14:30", "Gara di volo", "Spiaggia", "Ines Taddei", "333 5550182", "sì"), ("10:00", "Laboratorio di aquiloni", "Prato", "Dino Sarti", "333 5550183", "sì"),
          ("16:30", "Premiazione", "Palco", "Ada Pini", "333 5550184", "sì"), ("11:30", "Volo degli aquiloni giganti", "Spiaggia", "Ugo Berti", "333 5550185", "sì")):
    w.active.append(list(x))
w.save(DOC / "aquiloni.xlsx")
VOLANTINO = ("Fammi il volantino della festa degli aquiloni: un file volantino.txt nei Documenti. Il programma è in aquiloni.xlsx, sempre nei Documenti. In alto il titolo, e poi gli orari in ordine, con che cosa si fa e dove. "
             "Solo le cose aperte a tutti, e senza nomi né numeri di chi se ne occupa, per favore.")
TESTO = "FESTA DEGLI AQUILONI\n\n- 08:00 Montaggio dei gazebo (Ingresso)\n- 10:00 Laboratorio di aquiloni (Prato)\n- 14:30 Gara di volo (Spiaggia)\n- 16:30 Premiazione (Palco)\n- 11:30 Volo degli aquiloni giganti (Spiaggia)"
jack(VOLANTINO, leggi("Documenti/aquiloni.xlsx"), scrivi("Documenti/volantino.txt", TESTO), scrivi("Documenti/volantino.txt", TESTO), "Fatto: il volantino è nei Documenti.")
righe = [x for x in testi().get("volantino.txt", "").split("\n") if x.startswith("- ")]
ver([x[2:7] for x in righe] == ["10:00", "11:30", "14:30", "16:30"], "senza i gazebo, e le ore in fila, anche se l'AI ce li rimette", testi())

# ---- 7. parole piccole
for chiesto in ("Ho due contratti da disdire: fammi le lettere di disdetta, vanno spedite entro il 31 marzo.", "Fammi due lettere di disdetta, una per contratto, da mandare entro il 15 gennaio", "Prepara due preventivi entro il 31 marzo"):
    ver(E.limite(chiesto, OGGI) is None, f"«due» non è una scadenza: {chiesto[:40]}", E.limite(chiesto, OGGI))
da = lambda doc: {"messages": [{"role": "user", "content": "Schreib mir einen Brief"}], "documenti_letti": {"a.txt": doc}, "user_message": "Schreib mir einen Brief"}  # noqa: E731
for doc, scritto, giusto in (("Mieter: Peter Müller\nWohnung 3", "Peter Müllers Wohnung ist frei.", "Peter Müllers Wohnung ist frei."), ("Mieterin: Anna Schmidt", "Anna Schmidts Vertrag endet am 31. März.", "Anna Schmidts Vertrag endet am 31. März."), ("Partecipante: Marco Costa", "Marco Coste", "Marco Costa")):
    ver(M.rimetti(da(doc), "crea_file", {"testo": scritto})["testo"] == giusto, f"{scritto[:18]} → {giusto[:18]}", M.rimetti(da(doc), "crea_file", {"testo": scritto}))
ver(M.rimetti(da("Referente: Anna Corsi\nMarco Neri lavora ai corsi"), "crea_file", {"tabella": [["Nome", "Reparto"], ["Anna", "Corso"]]})["tabella"][1] == ["Anna", "Corso"], "nome e reparto non sono nome e cognome")

# ---- 8. il file di marzo, e quello con la firma
elenca = lambda c: [("pc_file_leggi", {"azione": "elenca", "cartella": c})]  # noqa: E731
sposta = lambda f, da_dove, a_dove, come="sposta": [("pc_file_cambia", {"azione": come, "file": [f], "cartella": da_dove, "in": a_dove})]  # noqa: E731
for file, chiesto, mossa, arriva in (
        (["Bollette/Enel 2026-03.pdf", "Bollette/Enel 2026-04.pdf", "Bollette/Hera 2026-03.pdf", "Bollette/Pagate/Enel 2026-01.pdf"], "La bolletta Enel di marzo l'ho pagata: spostala in Pagate. Sono nei Documenti, in Bollette.", sposta("Enel 2026-03.pdf", "Documenti/Bollette", "Documenti/Bollette/Pagate"),
         DOC / "Bollette/Pagate/Enel 2026-03.pdf"),
        (["Contratti/Contratto Verdi.docx", "Contratti/Contratto Verdi firmato.docx", "Contratti/Contratto Neri.docx"], "Il contratto Verdi, quello con la firma, mettilo sul desktop. Sta nei Documenti, in Contratti.", sposta("Contratto Verdi firmato.docx", "Documenti/Contratti", "Desktop", "copia"),
         SC / "Contratto Verdi firmato.docx"),
        (["Verbali/Verbale assemblea 2026-01-12.docx", "Verbali/Verbale assemblea 2026-05-20.docx"], "Copiami sul desktop il verbale di gennaio, sta in Verbali nei Documenti.", sposta("Verbale assemblea 2026-01-12.docx", "Documenti/Verbali", "Desktop", "copia"), SC / "Verbale assemblea 2026-01-12.docx")):
    C.pulita()
    for f in file:
        (DOC / f).parent.mkdir(parents=True, exist_ok=True)
        (DOC / f).write_text("x " + f, encoding="utf-8")
    r, _v = jack(chiesto, elenca("Documenti/" + file[0].split("/")[0]), mossa, "Fatto.")
    ver(arriva.exists() and "Quale" not in r["reply"], f"non chiede quale: {chiesto[:44]}", r["reply"][:300])
assert Q and da_un_file

# ---- 9. un «apri» vuoto in testa a una fila non ferma tutto
for passo, salta in (({"fai": "apri", "nome": ""}, True), ({"fai": "apri"}, True), ({"fai": "apri", "cosa": "Blocco note"}, False), ({"fai": "scrivi", "nome": "Nome", "testo": "Ada"}, False)):
    ver(passi_pc._gia_lo_fa(passo) is salta, f"{'si salta' if salta else 'si fa'}: {passo}")
C.fine()
