"""Quando contano tutti i documenti di una cartella, l'app apre anche quelli che l'AI salta (app/mai_aperti.py, 26/12/2026). Cartelle vere (finte), AI finta, niente rete.

Con un'AI vera: otto preventivi, sette letti uno per volta, «scansione4.pdf» mai aperto (era il meno caro), e «ho letto tutti e 8 i file»."""
import casa_finta as H  # noqa: I001 - per prima: vuota le chiavi
from casa_finta import CHIESTE, DOC, SC, fine, jack, leggi, pulita, stato, usa, ver

import re
import time

from app import dentro_i_documenti, documento_detto, fine_lavoro, mai_aperti as M

PORTA = DOC / "Portoncino"
AMBRA = ("Nei Documenti c'è la cartella Portoncino, coi preventivi per la porta d'ingresso nuova. Ai nomi dei file non farci caso, ognuno li ha chiamati come gli pareva. Quali sono ancora validi a marzo, e qual è il meno caro col montaggio e l'IVA?")
DITTE = ("Serramenti Verdolini", "Porte Bruni", "Infissi Sala", "Legno e Luce", "Falegnameria Tesi", "Portoni Vieri", "Chiusure Renzi", "Scansione Ditta Sarti")
NOMI = ("doc1.txt", "porta x Ettore.txt", "offerta (2).txt", "senza titolo.txt", "invio.txt", "nuovo documento.txt", "prev def.txt", "scansione4.txt")


def porta(quanti=8, vuoti=()):
    pulita()
    PORTA.mkdir()
    for i in range(quanti):
        nome = NOMI[i] if i < len(NOMI) else f"altro {i:02d}.txt"
        ditta = DITTE[i] if i < len(DITTE) else f"Ditta numero {i:02d}"
        (PORTA / nome).write_text("" if nome in vuoti else f"PREVENTIVO n. {100 + i}\n{ditta}\nPorta blindata: {1500 - i * 10},00 euro\nValido fino al 1{i % 10}/03/2027\n", encoding="utf-8")


letti_dal_pc = lambda: [f for a in CHIESTE if a.get("azione") == "leggi" for f in ([a["file"]] if isinstance(a.get("file"), str) else a.get("file") or [])]  # noqa: E731
strumenti = lambda volta: [str(m.get("content")) for m in volta if m.get("role") == "tool"]  # noqa: E731
UNO = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/Portoncino/doc1.txt"]})]
ELENCA = [("pc_file_leggi", {"azione": "elenca", "cartella": "Portoncino"})]

# ---- ne legge uno, e gli altri sette li apre l'app
porta()
s = stato(AMBRA)
r = leggi(s, azione="leggi", file=["Documenti/Portoncino/doc1.txt"])
ver("LI HO GIA' APERTI IO" in r and all(d in r for d in DITTE) and r.count("Porta blindata") == 8, "aperto il primo, ci sono tutti e otto", r[-1500:])
ver(sorted(letti_dal_pc()) == sorted([*NOMI[1:], "Documenti/Portoncino/doc1.txt"]) and "mai aperti" not in r, "ognuno una volta sola", letti_dal_pc())
CHIESTE.clear()
r = leggi(s, azione="leggi", file=["Documenti/Portoncino/scansione4.txt"])
ver("LI HO GIA' APERTI IO" not in r and len(letti_dal_pc()) == 1, "riletto uno, gli altri non si riaprono", (r, letti_dal_pc()))
ver(M.manca(s) == "" and M.verita(s, "Il meno caro è Sarti.") == "" and not M.prima_del_foglio(s, "crea_file", {"formato": "excel"}), "letti tutti: niente da dire")
porta()
s = stato(AMBRA)
r = leggi(s, azione="leggi", cartella="Documenti/Portoncino", file=list(NOMI[:7]))
ver("LI HO GIA' APERTI IO" in r and "Scansione Ditta Sarti" in r and r.count("Porta blindata") == 8, "ne legge sette insieme: l'ottavo lo apre l'app", r[-900:])
porta()
# la richiesta vera: sotto all'elenco l'app non li apre, perche' «quelli scaduti spostali» non dice che la data sta scritta dentro
VERA = ("Nei Documenti c'è la cartella Portoncino, coi preventivi per la porta d'ingresso nuova. Ai nomi dei file non farci caso, ognuno li ha chiamati come gli pareva. Quelli scaduti spostali in una cartella Scaduti, sempre lì dentro. "
        "Con quelli ancora validi fammi un foglio Excel, salvato in Portoncino: la ditta, il prezzo finito, cioè col montaggio e l'IVA, e fino a quando vale, dal meno caro al più caro.")
r, volte = jack(VERA, ELENCA, UNO, "Il meno caro è la Scansione Ditta Sarti, 1.430 euro, valido fino al 17 marzo 2027. Li ho letti tutti e otto.")
ver(not dentro_i_documenti.serve(VERA) and "LI HO GIA' APERTI IO" not in strumenti(volte[1])[0] and all(d in strumenti(volte[2])[-1] for d in DITTE) and "Attenzione: quest" not in r["reply"], "la richiesta intera: con una lettura sola ha davanti tutti",
    (r["reply"], [x[:300] for x in strumenti(volte[-1])]))

porta()
CHIESTE.clear()
r, volte = jack(VERA, [("pc_file_leggi", {"azione": "leggi", "file": [f"Documenti/Portoncino/{n}"]}) for n in NOMI[:7]], "Il meno caro è la Scansione Ditta Sarti, 1.430 euro.")
porta()   # senza dire dove sta la cartella, invece, la trova l'AI
documento_detto._LETTI.clear()   # quelli della richiesta di prima li rileggerebbe l'app
CHIESTE.clear()
r2, volte2 = jack(VERA.replace("Nei Documenti c'è la cartella Portoncino, coi", "Ho una cartella, Portoncino, coi"), [("pc_file_leggi", {"azione": "leggi", "file": [f"Documenti/Portoncino/{n}"]}) for n in NOMI[:7]], "Il meno caro è la Scansione Ditta Sarti, 1.430 euro.")
ver(sorted(re.split(r"[\\/]", str(f))[-1] for f in letti_dal_pc()) == sorted(NOMI) and "Scansione Ditta Sarti" in " ".join(strumenti(volte2[-1])) and "Attenzione: quest" not in r2["reply"], "sette in un colpo solo, scelti dall'AI: l'ottavo dopo l'ultimo, e nessuno due volte", (letti_dal_pc(), r2["reply"]))
porta()
CHIESTE.clear()
r, volte = jack(VERA, [("pc_file_leggi", {"azione": "leggi", "file": [f"Documenti/Portoncino/{n}"]}) for n in NOMI[:7]], "Il meno caro è la Scansione Ditta Sarti, 1.430 euro.")
da_jack = letti_dal_pc()[:len(NOMI)]   # la cartella nominata la guarda e la legge l'app, prima ancora dell'AI (31/12/2026)
ver(sorted(re.split(r"[\\/]", str(f))[-1] for f in da_jack) == sorted(NOMI) and "Scansione Ditta Sarti" in " ".join(strumenti(volte[-1])) and "Attenzione: quest" not in r["reply"], "sette in un colpo solo: l'ottavo dopo l'ultimo, e nessuno due volte", (letti_dal_pc(), r["reply"]))

porta()
CHIESTE.clear()
r = leggi(stato(AMBRA), azione="leggi", cartella="Documenti/Portoncino")
ver(r.count("Porta blindata") == 8 and [a["azione"] for a in CHIESTE] == ["leggi"], "la cartella intera l'ha gia' chiesta lui: una domanda sola al computer", CHIESTE)

# ---- quando gli altri non c'entrano
for chiesto, file in (("Che cosa dice porta x Ettore.txt, nella cartella Portoncino dei Documenti?", "porta x Ettore.txt"), ("Leggimi il preventivo della Bruni, è nella cartella Portoncino", "porta x Ettore.txt"), ("Quanto costa la porta della Verdolini? Guarda nella cartella Portoncino", "doc1.txt"),
                      ("Leggimi solo il primo dei preventivi che stanno in Portoncino", "doc1.txt"), ("Fra i preventivi della cartella Portoncino c'è quello della Tesi: quanto viene?", "invio.txt")):
    porta()
    r = leggi(stato(chiesto), azione="leggi", file=[f"Documenti/Portoncino/{file}"])
    ver("LI HO GIA' APERTI IO" not in r and len(letti_dal_pc()) == 1 and "mai aperti" not in r, f"solo quello: «{chiesto}»", (letti_dal_pc(), r[-300:]))
porta()
(DOC / "Portoncino" / "ditte.txt").write_text("Elenco delle ditte sentite", encoding="utf-8")
r = leggi(stato(AMBRA + " Le ditte che ho sentito sono in ditte.txt, lì dentro."), azione="leggi", file=["Documenti/Portoncino/ditte.txt"])
ver("LI HO GIA' APERTI IO" not in r, "il foglio che ha nominato lui non e' uno dei preventivi", r[-300:])

# ---- piu' di dodici: a gruppi
porta(20)
s = stato(AMBRA)
r = leggi(s, azione="leggi", file=["Documenti/Portoncino/doc1.txt"])
ver(r.count("Porta blindata") == 12 and "ne restano 8 mai aperti" in r and 'pc_file_leggi {"azione": "leggi"' in r, "venti: dodici adesso, e la chiamata per gli altri otto", (r.count("Porta blindata"), r[-700:]))
r, volte = jack(AMBRA, UNO, "Il meno caro è il numero 112. Li ho letti tutti.", "Il meno caro è la Ditta numero 19, 1.310 euro.")
ver(sum(x.count("Porta blindata") for x in strumenti(volte[-1])) >= 7 and any("Ditta numero 19" in x for x in strumenti(volte[-1])) and r["reply"] == "Il meno caro è la Ditta numero 19, 1.310 euro.", "se vuole chiudere prima, gli altri li apre l'app e poi risponde", (r["reply"], [x[-300:] for x in strumenti(volte[-1])]))
porta(45)
r, volte = jack(AMBRA, UNO, "Il meno caro è la Verdolini. Li ho letti tutti.")
ver("Attenzione: questi documenti non li ho aperti: " in r["reply"] and r["reply"].count("«") == 8 and len(volte) < 9, "quarantacinque: si ferma, e quelli rimasti fuori li dice", (len(volte), r["reply"]))
porta(9, vuoti=("scansione4.txt",))
r, volte = jack(AMBRA, UNO, "Il meno caro è la Chiusure Renzi. Li ho letti tutti.")
ver(r["reply"].endswith("Attenzione: dentro a questi documenti non sono riuscito a leggere niente: «scansione4.txt»."), "quello che non si legge si dice", r["reply"])
r, volte = jack(AMBRA, UNO, "Il meno caro è la Chiusure Renzi. In scansione4 non si legge niente.")
ver("Attenzione" not in r["reply"], "se l'ha gia' detto Jack non si ripete", r["reply"])

porta()
(PORTA / "scansione4.txt").unlink()
(PORTA / "scansione4.pdf").write_bytes(b"%PDF-1.4 rovinato")
r, volte = jack(AMBRA, UNO, "Il meno caro è la Chiusure Renzi. Li ho letti tutti.")
ver("non sono riuscito a leggere niente: «scansione4.pdf»" in r["reply"], "anche un PDF rovinato", (r["reply"], strumenti(volte[-1])[-1][-600:]))

# ---- letti insieme: i conti e i confronti sono su tutti, e quello che ha chiesto lui si vede per esteso
pulita()
(SC / "Furgoni").mkdir()
for chi, giorno, assicura in (("alfa", 50, 2), ("beta", 45, 20), ("gamma", 60, 1)):
    (SC / "Furgoni" / f"{chi}.txt").write_text(f"Noleggi {chi.title()}\nPreventivo per un furgone\nNoleggio furgone al giorno: {giorno},00 €\nAssicurazione al giorno: {assicura},00 €\n" + "Condizioni generali: la merce viaggia a rischio del destinatario.\n" * 60, encoding="utf-8")
COSTA = "Sul desktop, nella cartella Furgoni, ci sono i preventivi per il furgone: ci serve per due giorni. Quale costa meno in tutto?"
r = leggi(stato(COSTA), azione="leggi", file=["Desktop/Furgoni/beta.txt"])
conti = r.partition("CONTI GIA' FATTI")[2]
ver(r.count("CONTI GIA' FATTI") == 1 and all(x in conti for x in ("alfa", "beta", "gamma")), "aperto uno, il confronto e' fra tutti e tre", conti[:900])
lunghi = [len(p) for p in r.partition("CONTI GIA' FATTI")[0].split("\n\n«")[1:]]
ver(len(lunghi) == 3 and max(lunghi) > 3500, "quello che ha chiesto lo vede per esteso", lunghi)
s = stato(COSTA)
r = leggi(s, azione="leggi", file=["Desktop/Furgoni/beta.txt"], parte=2)
ver("LI HO GIA' APERTI IO" not in r, "la seconda parte di un documento lungo e' solo quella", r[-300:])

# ---- prima di scrivere il foglio
porta(20)
s = stato(AMBRA + " Fammi un foglio con la ditta e il prezzo di tutti.")
leggi(s, azione="leggi", file=["Documenti/Portoncino/doc1.txt"])
r = usa(s, azione="scrivi", cartella="Documenti/Portoncino", file=["confronto.csv"], testo="Ditta;Prezzo\nSerramenti Verdolini;1500")
ver(r.startswith("NON SCRITTO ANCORA") and all(d in r for d in DITTE[1:]) and not (PORTA / "confronto.csv").exists(), "quelli mai aperti si leggono prima di scrivere il foglio", r[:600])
r = usa(s, azione="scrivi", cartella="Documenti/Portoncino", file=["confronto.csv"], testo="Ditta;Prezzo\n" + "\n".join(f"Ditta numero {i};{1500 - i * 10}" for i in range(20)))
ver((PORTA / "confronto.csv").exists(), "e poi si scrive", r)
porta(30)
s = stato(AMBRA + " Fammi un foglio con la ditta e il prezzo di tutti.")
leggi(s, azione="leggi", file=["Documenti/Portoncino/doc1.txt"])
r = [usa(s, azione="scrivi", cartella="Documenti/Portoncino", file=["confronto.csv"], testo="Ditta;Prezzo\nSerramenti Verdolini;1500") for _ in range(3)]
ver(r[0].startswith("NON SCRITTO ANCORA") and "ne restano 6 mai aperti" in r[0] and r[1].startswith("NON SCRITTO ANCORA") and "ne restano" not in r[1] and (PORTA / "confronto.csv").exists(), "trenta: dodici per volta, e poi si scrive", [x[-400:] for x in r])
r = usa(stato("Scrivi un file note.txt nei Documenti con: chiamare il falegname"), azione="scrivi", cartella="Documenti", file=["note.txt"], testo="chiamare il falegname")
ver((DOC / "note.txt").exists(), "un file qualunque si scrive e basta", r)

# ---- sul Desktop, dove c'e' di tutto
pulita()
for i, n in enumerate(("bolletta luce.txt", "bolletta gas.txt", "ricetta torta.txt", "lettera a Marta.txt")):
    (SC / n).write_text(f"{n}: {i + 1} euro", encoding="utf-8")
r = leggi(stato("Sul desktop ci sono le bollette di casa: qual è la più cara?"), azione="leggi", file=["Desktop/bolletta luce.txt"])
ver("bolletta gas.txt: 2 euro" in r and "ricetta" not in r and "Marta" not in r, "solo quelle che si chiamano cosi'", r[-500:])

# ---- una cartella dove c'e' di tutto
def casa(nomi, quanti=27):
    pulita()
    (DOC / "Casa").mkdir()
    for i, n in enumerate((*nomi, *(f"varie {k:02d}.txt" for k in range(quanti)))):
        (DOC / "Casa" / n).write_text(f"{n}: {i + 1} euro, recesso entro 30 giorni" if "07" in n else f"{n}: {i + 1} euro", encoding="utf-8")


DENTISTA = "Nella cartella Casa ci sono le ricevute del dentista: quanto ho speso in tutto?"
casa(("dentista giugno.txt", "dentista marzo.txt", "dentista ottobre.txt"))
r = leggi(s := stato(DENTISTA), azione="leggi", file=["Documenti/Casa/dentista marzo.txt"])
ver("dentista giugno.txt: 1 euro" in r and "dentista ottobre.txt: 3 euro" in r and "varie 03.txt: " not in r and "altri 27 documenti, che dal nome non sembrano di questi" in r and M.manca(s) == "" and M.verita(s, "Sei euro.") == "",
    "contano quelli del dentista, e gli altri ventisette si dicono soltanto a Jack", r[-900:])
r, _v = jack(DENTISTA, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/Casa/dentista marzo.txt"]})], "In tutto 6 euro.")
ver("Attenzione: quest" not in r["reply"], "e all'utente non si dice niente", r["reply"])
nomi_ = [f"contratto {n}.txt" for n in ("Bianchi", "Rossi", *(f"Verdolini {k:02d}" for k in range(24)))]
casa(nomi_, 0)
r = leggi(s := stato("I contratti di Rossi e di Bianchi, nella cartella Casa, quando scadono?"), azione="leggi", cartella="Documenti/Casa", file=["contratto Rossi.txt", "contratto Bianchi.txt"])
ver("LI HO GIA' APERTI IO" not in r and "mai aperti" not in r and M.manca(s) == "" and M.verita(s, "Il 3 marzo e il 5 aprile.") == "", "quei due li ha nominati lui: gli altri ventiquattro no", r[-500:])
r, volte = jack("Guarda i contratti nella cartella Casa: ce n'è uno che parla di recesso, che cosa dice?", [("pc_file_leggi", {"azione": "cerca", "cartella": "Documenti/Casa", "cerca": "recesso"})], [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/Casa/contratto Verdolini 07.txt"]})], "Il recesso va dato 30 giorni prima.")
ver("Attenzione: quest" not in r["reply"] and not any("LI HO GIA' APERTI IO" in x for x in strumenti(volte[-1])), "trovato cercando dentro a tutti: gli altri li ha gia' guardati la ricerca", (r["reply"], [x[:300] for x in strumenti(volte[-1])]))
porta()
s = stato(AMBRA)
leggi(s, azione="leggi", file=["Documenti/Portoncino/doc1.txt"])
(PORTA / "Scaduti").mkdir()
for n in NOMI[:3]:
    (PORTA / n).rename(PORTA / "Scaduti" / n)
r = leggi(s, azione="leggi", file=["Documenti/Portoncino/Scaduti/doc1.txt"])
ver("LI HO GIA' APERTI IO" not in r and "mai aperti" not in r, "spostati in Scaduti: sono gli stessi, gia' letti", r[-400:])

# ---- quando contano tutti, e quando no
for t in ("Nella cartella Portoncino, nei Documenti, ci sono i preventivi per la porta: qual è il meno caro?", "Guarda i contratti nella cartella Casa e dimmi quali scadono entro giugno", "Fammi un foglio coi dati di tutte le fatture della cartella Dicembre",
          "Ho messo i cedolini del 2026 in una cartella sul desktop: quanto ho preso in tutto?", "Nella cartella Gita ci sono le autorizzazioni dei genitori. Chi non ha firmato?", "Leggi i file della cartella Riunioni e dimmi chi mancava", "Nella cartella Referti, quali esami devo rifare? Apri tutti i pdf",
          "Rinomina le buste paga che stanno nei Documenti, nella cartella Buste paga, con l'anno e il mese", "In Iscrizioni ci sono i moduli di chi si è iscritto: aggiungi quelle persone a soci.xlsx", "Ai nomi non farci caso, sono a caso: trovami chi scade prima, è tutto nella cartella Patenti",
          "Il frigorifero non raffredda più. Le carte che ho stanno tutte nei Documenti, cartella Elettrodomestici. Guardaci tu: che numero devo chiamare?", "Le carte sono nei Documenti, nella cartella cucina: fammi la storia dei fatti",
          "Which of the quotes in the Kitchen folder is the cheapest?", "Read the files in the Trips folder and make a table with dates and prices", "Welche Rechnungen im Ordner Büro sind noch offen?", "Quels contrats du dossier Maison se terminent cette année ?",
          "¿Cuál de los presupuestos de la carpeta Cocina es el más barato?", "Quais contratos da pasta Casa terminam este ano?", "Fammi un elenco delle fatture della cartella Dicembre", "Nella cartella Contratti quale scade prima?", "Quanto ho speso in tutto nella cartella Scontrini?", "Apri la cartella delle fatture e dimmi qual è la più cara", "Which one is the cheapest in the Quotes folder?",
          "Nella cartella Casa guarda i contratti e dimmi quali scadono", "Nella cartella Portoncino coi preventivi della porta, qual è il meno caro?", "Fammi il foglio delle bollette che sono nella cartella Casa",
          "Make me a list of the invoices in the December folder", "Nei Documenti c'è l'elenco dei bambini e, nella cartella Gita, i moduli dei genitori: riporta le allergie"):
    ver(M.contano_tutti(t), f"contano tutti: «{t[:90]}»")
for t in ("Leggimi quella dell'idraulico, sta nella cartella Fatture", "Nella cartella Contratti, quando scade il contratto di Rossi?", "Dal gestionale esporta l'elenco delle fatture e salvalo sul desktop col nome «fatture dicembre»", "Nel foglio delle fatture segna pagata la 123", "Aggiungi una riga al registro delle ricevute", "Quante righe ha l'elenco dei preventivi?", "Nel file con le prenotazioni sposta Marco a sabato", "In the invoices spreadsheet mark number 123 as paid",
          "In my list of quotes change the price of the second one", "Aggiungi la bolletta del gas nel foglio delle bollette", "Apri solo il primo dei preventivi", "Leggi i primi tre contratti della cartella Casa", "Leggimi gli ultimi due verbali", "Read the first two invoices", "Lis les trois premiers contrats",
          '"verbale 7 marzo 2024" deve diventare "2024-03-07 verbale": fallo per tutti i file della cartella Verbali', "Fra le fatture della cartella Casa c'è quella dell'idraulico: quanto ho pagato?", "Riassumimi il verbale di marzo, è nella cartella Verbali",
          "Quando scade la polizza dell'auto? Sta nei Documenti, cartella Assicurazioni", "Che cosa dice contratto.pdf nei Documenti?", "Nel file diario.txt aggiungi una riga", "Apri la cartella Fatture", "Read the first of the invoices", "What does the contract in my Documents folder say?",
          "Aprimi l'ultima bolletta della luce", "Nella cartella Ricette leggimi la torta di mele", "Il programma è in aquiloni.xlsx, nei Documenti", "Toglilo dal foglio del campo, è prenotazioni tennis.xlsx, sul desktop", "La pratica Marchetti è finita: spostala fra quelle chiuse. Sta nei Documenti, in Pratiche.",
          "Nella cartella Buste paga leggimi la busta di marzo", "Quanto ho pagato la bolletta del gas? È nella cartella Bollette", "Nella cartella Verbali chi c'era a marzo?", "Quanti anni ha Marta? È nella cartella Scuola", "Nella cartella Verbali 2026 Condominio che cosa dice il verbale di marzo?", "In the Invoices folder open the one from March", "Mettimi in ordine la cartella Segreteria: i certificati in Certificati, le ricevute in Ricevute, le foto in Foto e i verbali in Verbali", None, 5, "", "   "):
    ver(not M.contano_tutti(t), f"non contano tutti: «{str(t)[:90]}»")

for storto in ("i preventivi " * 500, "la cartella " * 600, "fra le " * 900, "leggimi solo " * 500, "a" * 6000, "«" * 6000, "i miei documenti " * 400, "the files " * 700, " " * 9000, "doc.txt " * 900, "nomi " + "x " * 3000):
    t = time.process_time()
    s = {"documenti_letti": {}}
    M.contano_tutti(storto), M.cartella(s, storto, {"Documenti/A/b.txt": "x"}), M.elenco(s, storto, "Documenti/A", "PC1: Documenti/A (C:\\A): 3 file.\n" + "".join(f"- documento numero {i}.txt — 1 KB\n" for i in range(400)), [storto]), M.segna(s, "Documenti/A", {storto: storto}), M.nota(s, "Documenti/A"), M.manca(s), M.verita(s, storto)
    ver(time.process_time() - t < 1.5, f"testi enormi: {storto[:20]!r}", time.process_time() - t)
ver(fine_lavoro.manca(stato("Ciao, come va?"), "Bene, grazie!") == "", "una chiacchiera non c'entra")
fine()
