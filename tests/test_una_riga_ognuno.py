"""Un foglio fatto coi documenti: una riga per ognuno (app/una_riga_ognuno.py, 26/12/2026). Sette attestati letti e cinque righe nel foglio, cinque preventivi validi e quattro righe: chi manca lo conta il codice.
File finti in una casa finta, nomi inventati, niente AI e niente rete."""
import copy
import json
import sys
import time

import casa_finta as C
import carte_finte as CF
from app import dentro_i_documenti, nessuno_fuori, note_tradotte, una_riga_ognuno as U

ver, OGGI = C.ver, CF.OGGI


def due_volte(carte, chiesto, righe, cartella="Carte", **altro):
    """Le stesse righe mandate due volte: (che cosa si sente dire la prima, il foglio della seconda, lo stato)."""
    s = {"documenti_letti": CF.lette(carte, cartella)}
    a = {"formato": "excel", "titolo": "Elenco", "fogli": [{"nome": "Foglio 1", "righe": righe}], **altro}
    _a, _nota, no = U.nel_foglio(s, chiesto, copy.deepcopy(a), OGGI)
    b, nota, ancora = U.nel_foglio(s, chiesto, copy.deepcopy(a), OGGI)
    return no, (b.get("fogli") or [{}])[0].get("righe"), nota + ancora, s


# ---- i due lavori veri

no, righe, nota, s = due_volte(CF.PREVENTIVI, CF.PORTONCINO, CF.FOGLIO_AMBRA["fogli"][0]["righe"], "Portoncino")
ver("NON CREATO" in no and "PREV_88.pdf" in no and "Officina Ferro Antico" in no and "2.150,00" in no, "il preventivo che manca: si dice qual e', e che cosa c'e' scritto", no)
ver('["Officina Ferro Antico", "2.150,00", "28/02/2027"]' in no, "la chiamata da rifare e' gia' scritta, coi numeri come gli altri", no)
ver(not any(x in no for x in ("Belsole", "Verdolini", "misure vano")), "gli scaduti e le misure del vano non c'entrano", no)
ver([r[0] for r in righe[1:]] == ["Serramenti Pontelungo", "Serramenti Acquachiara", "Infissi Verdalba", "Falegnameria Tre Querce", "Officina Ferro Antico"], "la seconda volta le righe le mette l'app, dal meno caro al piu' caro", righe)
ver(righe[3] == ["Infissi Verdalba", "1.780,00", "28/02/2027"], "«Vedralba» non esiste: nel documento c'e' Infissi Verdalba", righe)
ver("Le ho corrette io" in nota and "Officina Ferro Antico" in nota, "e all'AI si dice che cosa c'e' nel foglio adesso", nota)

no, righe, nota, s = due_volte(CF.ATTESTATI, CF.ATTESTATI_CHIESTO, None, "Attestati", fogli=None, sezioni=CF.FOGLIO_ACERO["sezioni"])
ver("scan0021.pdf" in no and "IMG_0098.pdf" in no and "calendario" not in no, "mancano due attestati, e il calendario dei corsi non e' uno di loro", no)
ver("«Marco Brini»" in no and "Denis Galli" in no, "e «Marco Brini» in quel documento non c'e'", no)
ver(righe == [CF.TESTA_ACERO, *CF.SETTE], "sette righe, dalla scadenza piu' vecchia, i nomi scritti tutti allo stesso modo", righe)
doppia = [CF.TESTA_ACERO, ["Marco Brini", "antincendio", "14/06/2027"], ["Denis Galli", "lavori in quota", "06/11/2026"], ["Michela Bruni", "primo soccorso", "18/03/2027"], ["Teresa Orsini", "primo soccorso", "21/01/2028"],
          ["Bruni Marco", "uso del carrello elevatore", "20/05/2028"], ["Marco Bruni", "uso del carrello elevatore", "20/05/2028"]]
ver(due_volte(CF.ATTESTATI, CF.ATTESTATI_CHIESTO, doppia, "Attestati")[1] == [CF.TESTA_ACERO, *CF.SETTE], "la stessa riga scritta due volte resta una volta sola")
sei = [CF.TESTA_ACERO, *[r for r in CF.SETTE if r[1] != "lavori in quota"]]
no, righe, _n, _s = due_volte(CF.ATTESTATI, CF.ATTESTATI_CHIESTO, sei, "Attestati")
ver("corso.pdf" in no and righe[1:] == CF.SETTE, "ne manca uno solo, quello gia' scaduto", (no, righe))
altra_ai = [["Ditta", "Prezzo finito (montaggio+IVA inclusi)", "Scadenza"], ["Serramenti Pontelungo", "1.551,00 €", "31/03/2027"], ["Serramenti Acquachiara", "1.620,00 €", "31/03/2027"], ["Verdalba", "1.780,00 €", "28/02/2027"]]
no, righe, _n, _s = due_volte(CF.PREVENTIVI, CF.PORTONCINO, altra_ai, "Portoncino")
ver("scansione4.pdf" in no and "PREV_88.pdf" in no and righe[-1] == ["Officina Ferro Antico", "2.150,00 €", "28/02/2027"] and len(righe) == 6, "un'altra AI, due che mancano, il prezzo scritto col suo segno", (no, righe))
ver(["Verdalba", "1.780,00 €", "28/02/2027"] in righe, "«Verdalba» da sola va bene: e' lei")
coi_scaduti = [*CF.FOGLIO_AMBRA["fogli"][0]["righe"], ["Portoncini Belsole", "1.490,00", "30/11/2026"], ["Officina Ferro Antico", "2.150,00", "28/02/2027"]]
no, righe, _n, _s = due_volte(CF.PREVENTIVI, CF.PORTONCINO, coi_scaduti, "Portoncino")
ver("offerta_ottobre.pdf" in no and "30/11/2026" in no and len(righe) == 6 and not any("Belsole" in str(r) for r in righe), "uno scaduto in mezzo a quelli validi va tolto", (no, righe))


# ---- gli altri mestieri: come lo direbbero loro, e come sono fatti i loro documenti

def carte(modello, *voci):
    return {n: modello.format(*v) for n, *v in voci}


FATTURE = carte("{0}\nVia Roma 1\nFattura n. {1}\nData: {2}\nCliente: Trattoria Lucciola\nImponibile: {3} euro\nTotale fattura: {4} euro",
                ("a.pdf", "IDRO NORD SRL", "12", "03/11/2026", "300,00", "366,00"), ("b.pdf", "CARTOLERIA BLU", "7", "09/11/2026", "40,00", "48,80"),
                ("c.pdf", "ELETTRA IMPIANTI", "101", "15/11/2026", "1.000,00", "1.220,00"), ("d.pdf", "PANIFICIO LUNARDI", "55", "21/11/2026", "80,00", "83,20"))
TESTA_F, F = ["Fornitore", "Data", "Totale"], [["Idro Nord Srl", "03/11/2026", 366], ["Cartoleria Blu", "09/11/2026", 48.8], ["Elettra Impianti", "15/11/2026", 1220], ["Panificio Lunardi", "21/11/2026", 83.2]]
AFFITTI = carte("CONTRATTO DI LOCAZIONE\nInquilino: {0}\nAppartamento: {1}\nCanone mensile: {2} euro\nScadenza contratto: {3}",
                ("c1.docx", "Nives Paoli", "interno 2", "480,00", "31/08/2027"), ("c2.docx", "Remo Conti", "interno 3", "520,00", "30/06/2028"), ("c3.docx", "Ada Fumi", "interno 5", "610,00", "31/12/2027"), ("c4.docx", "Ugo Berti", "interno 7", "450,00", "28/02/2029"))
CURRICULUM = carte("Curriculum\nNome e cognome: {0}\nTelefono: {1}\nMansione: {2}\nDisponibile dal {3}",
                   ("cv (1).pdf", "Rosa Valli", "333 5550101", "cuoca", "07/01/2027"), ("cv (2).pdf", "Nello Grandi", "333 5550102", "lavapiatti", "18/01/2027"), ("cv.pdf", "Ines Moro", "333 5550103", "cameriera", "01/02/2027"))
ANIMALI = carte("Ambulatorio Le Betulle\nScheda n. {0}\nNome: {1}\nSpecie: {2}\nProprietario: {3}\nProssimo vaccino: {4}",
                ("s1.pdf", "10", "Birba", "gatto", "Lidia Costa", "14/02/2027"), ("s2.pdf", "11", "Argo", "cane", "Ivo Sala", "02/03/2027"), ("s3.pdf", "12", "Fiocco", "coniglio", "Dino Pace", "20/01/2027"), ("s4.pdf", "13", "Zoe", "cane", "Olga Riva", "05/04/2027"))
FURGONI = carte("Libretto di manutenzione\nTarga: {0}\nModello: {1}\nChilometri: {2}\nProssima revisione entro il {3}",
                ("f1.pdf", "AB123CD", "Furgone bianco", "120.000", "12/03/2027"), ("f2.pdf", "EF456GH", "Pick-up", "80.500", "30/01/2027"), ("f3.pdf", "IL789MN", "Furgone frigo", "210.300", "15/06/2027"))
QUOTES = carte("{0}\nQuote no. {1}\nFor: roof repair\nTotal incl. VAT: {2} euro\nValid until {3}",
               ("q1.pdf", "GREEN ROOFS LTD", "91", "2,300.00", "15/02/2027"), ("q2.pdf", "TOP TILES", "14", "1,950.00", "28/02/2027"), ("q3.pdf", "SKYLINE WORKS", "3", "2,780.00", "31/01/2027"), ("q4.pdf", "NORTH SLATE", "220", "2,120.00", "10/03/2027"))
BOLLETTE = carte("{0}\nBolletta di {1}\nImporto da pagare: {2} euro\nScadenza: {3}",
                 ("x.pdf", "ACQUA CHIARA", "novembre", "84,30", "12/01/2027"), ("y.pdf", "LUCE VIVA", "novembre", "131,75", "20/01/2027"), ("z.pdf", "GAS SERENO", "novembre", "212,00", "28/01/2027"))
OSPITI = carte("Prenotazione\nOspite: {0}\nArrivo: {1}\nNotti: {2}\nCamera: {3}",
               ("p1.txt", "Clara Neri", "02/01/2027", "3", "Lavanda"), ("p2.txt", "Pietro Fabbri", "05/01/2027", "2", "Glicine"), ("p3.txt", "Olga Riva", "09/01/2027", "5", "Lavanda"), ("p4.txt", "Tullio Serra", "11/01/2027", "1", "Rosa"))
SCONTRINI = carte("{0}\nPiazza Dante 3\n{1} ore 10:14\nTOTALE EURO {2}\nGrazie e arrivederci", ("1.txt", "Ferramenta Bullone", "04/12/2026", "18,90"), ("2.txt", "Vivaio Tuia", "06/12/2026", "42,00"), ("3.txt", "Colorificio Iride", "09/12/2026", "67,35"))

CASI = (   # (che cosa, i documenti, come lo chiede, i nomi delle colonne, le righe giuste, quale manca)
    ("un ristoratore, le fatture", FATTURE, "Nella cartella Fatture ci sono le fatture dei fornitori. Fammi un foglio Excel con fornitore, data e totale", TESTA_F, F, 2),
    ("lo stesso, in ordine", FATTURE, "Mettimi in Excel le fatture che trovi nella cartella: fornitore, data e totale, in ordine di data", TESTA_F, F, 0),
    ("chi affitta case", AFFITTI, "Apri i contratti della cartella Affitti e preparami una tabella Excel con inquilino, canone e scadenza", ["Inquilino", "Canone", "Scadenza"],
     [["Nives Paoli", "480,00 €", "31/08/2027"], ["Remo Conti", "520,00 €", "30/06/2028"], ["Ada Fumi", "610,00 €", "31/12/2027"], ["Ugo Berti", "450,00 €", "28/02/2029"]], 3),
    ("chi assume", CURRICULUM, "Leggi i curriculum e fammi un excel con nome, telefono, mansione e da quando può iniziare", ["Nome", "Telefono", "Mansione", "Disponibile dal"],
     [["Rosa Valli", "333 5550101", "cuoca", "07/01/2027"], ["Nello Grandi", "333 5550102", "lavapiatti", "18/01/2027"], ["Ines Moro", "333 5550103", "cameriera", "01/02/2027"]], 1),
    ("un veterinario", ANIMALI, "Dalle schede degli animali tirami fuori un foglio con nome, proprietario e data del prossimo vaccino", ["Nome", "Proprietario", "Vaccino"],
     [["Birba", "Lidia Costa", "14/02/2027"], ["Argo", "Ivo Sala", "02/03/2027"], ["Fiocco", "Dino Pace", "20/01/2027"], ["Zoe", "Olga Riva", "05/04/2027"]], 2),
    ("un corriere coi furgoni", FURGONI, "Mi serve un file excel con targa, km e scadenza della revisione di ogni furgone, prendi i dati dai libretti nella cartella Furgoni", ["Targa", "Km", "Revisione"],
     [["AB123CD", 120000, "12/03/2027"], ["EF456GH", 80500, "30/01/2027"], ["IL789MN", 210300, "15/06/2027"]], 0),
    ("in inglese", QUOTES, "Read the quotes in the Roof folder and make me a spreadsheet with company, price and expiry date, sorted by price", ["Company", "Price", "Valid until"],
     [["Green Roofs Ltd", 2300, "15/02/2027"], ["Top Tiles", 1950, "28/02/2027"], ["Skyline Works", 2780, "31/01/2027"], ["North Slate", 2120, "10/03/2027"]], 3),
    ("le bollette di casa", BOLLETTE, "mi fai una tabella excel delle bollette? chi è, quanto devo pagare e entro quando", ["Bolletta", "Importo", "Scadenza"],
     [["Acqua Chiara", "84,30", "12/01/2027"], ["Luce Viva", "131,75", "20/01/2027"], ["Gas Sereno", "212,00", "28/01/2027"]], 1),
    ("un bed and breakfast", OSPITI, "Metti le prenotazioni in un foglio Excel: ospite, arrivo, notti e camera. Ordinale per data di arrivo", ["Ospite", "Arrivo", "Notti", "Camera"],
     [["Clara Neri", "2/1/2027", 3, "Lavanda"], ["Pietro Fabbri", "5/1/2027", 2, "Glicine"], ["Olga Riva", "9/1/2027", 5, "Lavanda"], ["Tullio Serra", "11/1/2027", 1, "Rosa"]], 3),
    ("gli scontrini", SCONTRINI, "Con gli scontrini della cartella fammi una tabella in Excel: negozio, data e importo", ["Negozio", "Data", "Importo"],
     [["Ferramenta Bullone", "04/12/2026", "18,90"], ["Vivaio Tuia", "06/12/2026", "42,00"], ["Colorificio Iride", "09/12/2026", "67,35"]], 2),
)
for che, letti, chiesto, testa, giuste, quale in CASI:
    no, righe, nota, s = due_volte(letti, chiesto, [testa, *[r for i, r in enumerate(giuste) if i != quale]])
    ver("NON CREATO" in no and list(letti)[quale] in no, f"{che}: ne manca uno, e si ferma", no)
    ver(sorted(righe[1:], key=str) == sorted(giuste, key=str) or all(any(r == g for g in giuste) for r in righe[1:]) and len(righe) == len(giuste) + 1, f"{che}: la seconda volta la riga e' giusta, scritta come le altre", righe)
    no, righe, nota, s = due_volte(letti, chiesto, [testa, *giuste])
    ver(not no and not nota and [r for r in righe[1:]] == giuste, f"{che}: se ci sono tutti passa subito, com'e'", (no, nota, righe))

coi_totali = [TESTA_F, *F[:3], ["Totale", "", "=SOMMA(C2:C4)"]]
ver(due_volte(FATTURE, CASI[0][2], coi_totali)[1] == [TESTA_F, *F, ["Totale", "", "=SOMMA(C2:C5)"]], "la riga del totale resta in fondo, e somma anche quella nuova", due_volte(FATTURE, CASI[0][2], coi_totali)[1])
a_mano = [TESTA_F, *F[:3], ["Totale", "", 1634.8]]
ver(due_volte(FATTURE, CASI[0][2], a_mano)[1][-1] == ["Totale", "", 1718.0], "e il totale scritto a mano si rifa'", due_volte(FATTURE, CASI[0][2], a_mano)[1])
strano = [TESTA_F, *F[:3], ["Totale", "", 1500]]
no, righe, nota, s = due_volte(FATTURE, CASI[0][2], strano)
ver("d.pdf" in no and righe == strano and s["righe_senza_posto"]["Elenco"][0][0] == "d.pdf", "un totale che non torna: non si tocca, e si dira' chi manca", (no, righe, s.get("righe_senza_posto")))
numerate = [["N.", *TESTA_F], *[[i + 1, *r] for i, r in enumerate(F[1:])]]
ver(due_volte(FATTURE, CASI[1][2], numerate)[1] == [["N.", *TESTA_F], *[[i + 1, *r] for i, r in enumerate(F)]], "i numeri 1, 2, 3 restano in fila", due_volte(FATTURE, CASI[1][2], numerate)[1])
con_note = [[*TESTA_F, "Note"], *[[*r, ""] for r in F[:3]]]
ver(due_volte(FATTURE, CASI[0][2], con_note)[1][-1] == [*F[3], ""], "una colonna vuota da riempire a mano resta vuota")
di_che = [[*TESTA_F, "Categoria"], [*F[0], "acqua"], [*F[1], "ufficio"], [*F[2], "luce"]]
no, righe, nota, s = due_volte(FATTURE, CASI[0][2], di_che)
ver("d.pdf" in no and "PANIFICIO LUNARDI" in no and righe == di_che and s["righe_senza_posto"], "una colonna che nei documenti non c'e' («Categoria»): l'app non la inventa", (no, righe))


# ---- la condizione, detta in tanti modi: nel foglio ci vanno quelli che la rispettano, e solo quelli

ENTRO_MARZO, VALIDI = CF.SETTE[:3], CF.SETTE[1:]
for chiesto, giuste in (
        ("Mettimi in un foglio Excel solo i corsi già scaduti e quelli che scadono entro la fine di marzo 2027: persona, corso e scadenza", ENTRO_MARZO),
        ("Fammi un excel con chi ha il corso scaduto o in scadenza entro il 31 marzo 2027, mi servono nome, corso e data", ENTRO_MARZO),
        ("Una tabella Excel degli attestati ancora validi: chi, che corso e fino a quando", VALIDI),
        ("Vorrei un foglio di calcolo con quelli non scaduti, persona corso e scadenza, in ordine di scadenza", VALIDI),
        ("Make me a spreadsheet with the certificates that are still valid: person, course and expiry date", VALIDI),
        ("Metti in Excel tutti gli attestati della cartella: nome, corso, scadenza", CF.SETTE),
        ("Mi prepari un foglio Excel di riepilogo degli attestati? Una riga per ogni attestato, con persona, corso e scadenza", CF.SETTE),
        ("Dagli attestati tirami fuori una tabella excel, per ognuno la persona, il corso e quando scade", CF.SETTE),
        ("put all the certificates in an excel sheet: name, course, expiry", CF.SETTE),
        ("Archivia tutto in una cartella Vecchi. Fammi anche un Excel con persona, corso e scadenza di tutti", CF.SETTE)):
    for quale in range(len(giuste)):
        no, righe, nota, s = due_volte(CF.ATTESTATI, chiesto, [CF.TESTA_ACERO, *[r for i, r in enumerate(giuste) if i != quale]], "Attestati")
        nome = next(n for n, t in CF.ATTESTATI.items() if set(giuste[quale][0].lower().split()) <= set(t.lower().replace(":", " ").split()) and giuste[quale][1] in t.lower())
        if giuste is ENTRO_MARZO and nome == "doc-4471.pdf":   # le altre due sono scritte in un altro modo: da li' non si impara dove sta il nome, e si sta zitti
            ver(not no and not s.get("non_c_entrano", set()) & {"Documenti/Attestati/doc-4471.pdf"}, f"due righe sole, e un modulo mai visto: non si sa, e gli altri controlli lo cercano: «{chiesto[:50]}»", (no, s.get("non_c_entrano")))
            continue
        ver(nome in no and sorted(righe[1:]) == sorted(giuste), f"manca {nome}: «{chiesto[:70]}»", (no, righe))
    ver(not due_volte(CF.ATTESTATI, chiesto, [CF.TESTA_ACERO, *giuste], "Attestati")[0], f"ci sono tutti: «{chiesto[:70]}»", due_volte(CF.ATTESTATI, chiesto, [CF.TESTA_ACERO, *giuste], "Attestati")[0])

# ---- quando un valore non si legge con certezza non lo scrive l'app

SENZA_IVA = {**CF.PREVENTIVI, "PREV_88.pdf": "OFFICINA FERRO ANTICO\nPreventivo n. 88\nPortoncino in ferro battuto: 1.954,55 euro + IVA 10%, montaggio compreso\nValido fino al 28 febbraio 2027"}
sbagliato = CF.FOGLIO_AMBRA["fogli"][0]["righe"]
no, righe, nota, s = due_volte(SENZA_IVA, CF.PORTONCINO, sbagliato, "Portoncino")
ver("1.954,55 euro + IVA" in no and "«fogli»" not in no and righe == sbagliato and s["righe_senza_posto"], "«1.954,55 più IVA»: il prezzo finito non c'e' scritto, e l'app non lo mette", (no, righe))
contato = [*sbagliato[:3], ["Infissi Verdalba", "1.780,00", "28/02/2027"], sbagliato[4], ["Officina Ferro Antico", "2.150,00", "28/02/2027"]]
ver(not due_volte(SENZA_IVA, CF.PORTONCINO, contato, "Portoncino")[0], "se l'ha contato l'AI va bene: 2.150,00 nel documento non c'e', e non e' uno sbaglio", due_volte(SENZA_IVA, CF.PORTONCINO, contato, "Portoncino")[0])
IN_CIMA = {**CF.PREVENTIVI, "PREV_88.pdf": "PREVENTIVO\nOfficina Ferro Antico\nPortoncino in ferro battuto\nTotale con montaggio e IVA: 2.150,00 euro\nValido fino al 28 febbraio 2027"}
no, righe, nota, s = due_volte(IN_CIMA, CF.PORTONCINO, sbagliato, "Portoncino")
ver("PREV_88.pdf" in no and "«fogli»" not in no and righe == sbagliato, "la prima riga dice «PREVENTIVO»: non e' il nome della ditta", (no, righe))
GIORNI = {**CF.PREVENTIVI, "PREV_88.pdf": CF.PREVENTIVI["PREV_88.pdf"].replace("Valido fino al 28 febbraio 2027", "Valido 60 giorni dal 12/01/2027")}
no, righe, nota, s = due_volte(GIORNI, "Fammi un foglio Excel coi preventivi: ditta, prezzo e fino a quando valgono", [*sbagliato, ["Portoncini Belsole", "1.490,00", "30/11/2026"], ["Porte Verdolini", "1.930,00", "15/10/2026"]], "Portoncino")
ver("PREV_88.pdf" in no and "12/01/2027]" not in no and not any("12/01/2027" in str(r) for r in righe), "«valido 60 giorni dal 12/01»: la scadenza non e' il 12", (no, righe))
altre_parole = [CASI[3][3], ["Rosa Valli", "333 5550101", "aiuto in cucina", "07/01/2027"], *CASI[3][4][1:]]
ver(not due_volte(CURRICULUM, CASI[3][2], altre_parole)[0], "un mestiere detto con altre parole non e' uno sbaglio", due_volte(CURRICULUM, CASI[3][2], altre_parole)[0])
di_un_altro = [CASI[2][3], ["Nives Paoli", "480,00 €", "31/08/2027"], ["Remo Conti", "520,00 €", "30/06/2028"], ["Ada Fumi", "610,00 €", "31/12/2026"], ["Ugo Berti", "450,00 €", "28/02/2029"]]
no, righe, nota, s = due_volte(AFFITTI, CASI[2][2], di_un_altro)
ver("31/12/2027" in no and righe[3] == ["Ada Fumi", "610,00 €", "31/12/2027"], "una data che nel documento non c'e' da nessuna parte, coi documenti tutti uguali", (no, righe))


# ---- quando deve stare zitto

ZITTI = (
    ("solo i tre meno cari", FATTURE, "Fammi un foglio Excel con le tre fatture più care: fornitore, data e totale", TESTA_F, F[:3]),
    ("solo alcuni", FATTURE, "Fammi un foglio Excel solo con le fatture di acqua e luce: fornitore, data e totale", TESTA_F, F[:3]),
    ("per mese", FATTURE, "Fammi un foglio Excel con le fatture di novembre: fornitore, data e totale", TESTA_F, F[:3]),
    ("sopra una cifra", FATTURE, "Fammi un foglio Excel con le fatture sopra i 100 euro: fornitore, data e totale", TESTA_F, [F[0], F[2]]),
    ("tranne uno", FATTURE, "Fammi un foglio Excel con fornitore, data e totale. Quella del panificio lasciala fuori, la pago io", TESTA_F, F[:3]),
    ("tranne, detto cosi'", FATTURE, "Metti in Excel tutte le fatture tranne quella del pane: fornitore, data e totale", TESTA_F, F[:3]),
    ("quelle di uno", FATTURE, "Fammi un foglio Excel con le fatture di Elettra Impianti e Idro Nord: fornitore, data e totale", TESTA_F, [F[0], F[2]]),
    ("quelle pagate", FATTURE, "Fammi un foglio Excel con quelle che ho già pagato: fornitore, data e totale", TESTA_F, [F[0], F[2]]),
    ("le ultime", FATTURE, "Fammi un foglio Excel con le ultime due fatture: fornitore, data e totale", TESTA_F, F[2:]),
    ("in inglese, le piu' economiche", QUOTES, "Make me a spreadsheet with the two cheapest quotes: company, price and expiry date", ["Company", "Price", "Valid until"], [["Top Tiles", 1950, "28/02/2027"], ["North Slate", 2120, "10/03/2027"]]),
    ("in inglese, meno uno", QUOTES, "Make me a spreadsheet with company, price and expiry date. Leave out Skyline, they never answer", ["Company", "Price", "Valid until"], [["Green Roofs Ltd", 2300, "15/02/2027"], ["Top Tiles", 1950, "28/02/2027"], ["North Slate", 2120, "10/03/2027"]]),
    ("un corso solo", CF.ATTESTATI, "Fammi un foglio Excel con chi ha fatto primo soccorso: persona, corso e scadenza", CF.TESTA_ACERO, [r for r in CF.SETTE if r[1] == "primo soccorso"]),
    ("per persona", CF.ATTESTATI, "Fammi un foglio Excel con una riga per ogni persona: i corsi che ha fatto e la prima scadenza", ["Persona", "Corsi", "Prima scadenza"],
     [["Denis Galli", "lavori in quota, antincendio", "06/11/2026"], ["Marco Bruni", "primo soccorso, uso del carrello elevatore", "12/02/2027"], ["Michela Bruni", "primo soccorso, antincendio", "18/03/2027"], ["Teresa Orsini", "primo soccorso", "21/01/2028"]]),
    ("per persona, senza dirlo", CF.ATTESTATI, "Fammi un foglio Excel con gli operai, i corsi fatti e la prima scadenza", ["Persona", "Corsi", "Prima scadenza"],
     [["Denis Galli", "lavori in quota e antincendio", "06/11/2026"], ["Marco Bruni", "primo soccorso e uso del carrello elevatore", "12/02/2027"], ["Michela Bruni", "primo soccorso e antincendio", "18/03/2027"], ["Teresa Orsini", "primo soccorso", "21/01/2028"]]),
    ("il foglio parla d'altro", FATTURE, "Fammi un foglio Excel con i turni della settimana", ["Giorno", "Chi", "Ore"], [["lunedì", "Ada", 8], ["martedì", "Ugo", 6], ["mercoledì", "Ada", 8]]),
    ("quanti per ognuno", CF.ATTESTATI, "Fammi un foglio Excel con quanti corsi ha fatto ognuno", ["Persona", "Corsi"], [["Denis Galli", 2], ["Marco Bruni", 2], ["Michela Bruni", 2]]),
    ("la condizione detta per un'altra cosa", CF.PREVENTIVI, "Quelli scaduti spostali in Scaduti. Poi fammi un foglio Excel con la ditta e il prezzo di quelli", ["Ditta", "Prezzo", "Scadenza"], CF.FOGLIO_AMBRA["fogli"][0]["righe"][1:]),
)
for che, letti, chiesto, testa, righe in ZITTI:
    no, dopo, nota, s = due_volte(letti, chiesto, [testa, *righe])
    ver(not no and not nota and dopo == [testa, *righe] and not s.get("righe_senza_posto"), f"zitto: {che}", (no, nota))

copia = {**FATTURE, "d (copia).pdf": FATTURE["d.pdf"] + "\n ", "e.pdf": FATTURE["d.pdf"].replace("Via Roma 1", "Via Roma, 1")}
ver(not due_volte(copia, CASI[0][2], [TESTA_F, *F])[0], "la copia di uno che c'e' gia' non manca")
rifatto = {**AFFITTI, "c4 nuovo.docx": AFFITTI["c4.docx"].replace("450,00", "470,00")}
ver(not due_volte({k: v for k, v in rifatto.items()}, "Fammi una tabella Excel con inquilino, appartamento e canone", [["Inquilino", "Appartamento", "Canone"], ["Nives Paoli", "interno 2", 480], ["Remo Conti", "interno 3", 520], ["Ada Fumi", "interno 5", 610], ["Ugo Berti", "interno 7", 470]])[0],
    "lo stesso contratto rifatto: quale vale l'ha gia' scelto chi li ha letti")
caldaia = {**CF.PREVENTIVI, "caldaia.pdf": "TERMICA SOLE\nVia Lunga 2\nPreventivo n. 12\nCaldaia a condensazione\nTotale, montaggio e IVA compresi: 2.400,00 euro\nValido fino al 31/03/2027"}
tutti_validi = [*CF.FOGLIO_AMBRA["fogli"][0]["righe"], ["Officina Ferro Antico", "2.150,00", "28/02/2027"]]
tutti_validi[3] = ["Infissi Verdalba", "1.780,00", "28/02/2027"]
ver(not due_volte(caldaia, CF.PORTONCINO, tutti_validi, "Portoncino")[0], "il preventivo della caldaia, in mezzo a quelli del portoncino, non c'entra")
ver(not due_volte({k: FATTURE[k] for k in ("a.pdf", "b.pdf")}, CASI[0][2], [TESTA_F, F[0]])[0], "due documenti soli: non si puo' sapere")
voci = {n: t + "\nTubo di rame 100,00 euro\nMano d'opera 200,00 euro" for n, t in FATTURE.items()}
ver(not due_volte(voci, "Fammi un Excel con le voci di ogni fattura: fornitore, voce, importo", [["Fornitore", "Voce", "Importo"], ["Idro Nord Srl", "Tubo di rame", 100], ["Idro Nord Srl", "Mano d'opera", 200], ["Cartoleria Blu", "Tubo di rame", 100], ["Cartoleria Blu", "Mano d'opera", 200]])[0], "piu' righe per ogni fattura: non e' una riga per documento")
s = {"documenti_letti": CF.lette(FATTURE, "Fatture")}
a = {"formato": "word", "titolo": "x", "tabella": [TESTA_F, *F[:3]]}
ver(U.nel_foglio(s, CASI[0][2], a, OGGI) == (a, "", ""), "un Word non e' un foglio")
due = {"formato": "excel", "titolo": "x", "fogli": [{"nome": "Acqua", "righe": [TESTA_F, *F[:2]]}, {"nome": "Luce", "righe": [TESTA_F, *F[2:3], F[0]]}]}
ver(U.nel_foglio(s, CASI[0][2], due, OGGI)[2] == "", "due fogli nello stesso file: qui non si giudica")


# ---- righe da aggiungere a un foglio che c'e' gia'

def aggiunge(righe, chiesto="Nella cartella Fatture ci sono le fatture nuove: aggiungile al foglio Spese.xlsx, con fornitore, data e totale", **altro):
    s = {"documenti_letti": CF.lette(FATTURE, "Fatture"), **altro}
    a = {"azione": "foglio", "che": "aggiungi", "file": ["Spese.xlsx"], "righe": righe}
    return U.da_aggiungere(s, chiesto, a, OGGI), U.da_aggiungere(s, chiesto, a, OGGI), s


come_dict = [dict(zip(TESTA_F, r)) for r in F]
no, dopo, s = aggiunge(come_dict[:3])
ver("NON SCRITTO" in no and "d.pdf" in no and '{"Fornitore": "Panificio Lunardi", "Data": "21/11/2026", "Totale": 83.2}' in no, "ne aggiunge tre su quattro: si ferma, con le righe pronte", no)
ver(not dopo, "una volta sola: se le rimanda uguali le scrive")
ver(aggiunge([list(r) for r in F[:3]])[0].startswith("NON SCRITTO"), "anche scritte come elenchi", aggiunge([list(r) for r in F[:3]])[0])
ver(not aggiunge(come_dict)[0] and not aggiunge(come_dict[:1])[0], "tutte e quattro, o una alla volta: passa")
ver(not aggiunge(come_dict[:3], letti_pc=["«Documenti/Spese.xlsx»\nFornitore | Data | Totale\nPanificio Lunardi | 21/11/2026 | 83,20"])[0], "quella che nel foglio c'e' gia' non manca")
ver(not aggiunge(come_dict[:3], scritti_davvero=[{"testo": "Panificio Lunardi\n21/11/2026 83,20 Panificio Lunardi", "detto": "", "file": "spese", "nuovo": False}])[0], "e nemmeno quella che ha scritto un momento fa")
ver(not aggiunge(come_dict[:3], "Aggiungi al foglio Spese.xlsx le tre fatture più vecchie: fornitore, data e totale")[0], "«le tre piu' vecchie»: zitto")

# ---- la frase in fondo

s = {"righe_senza_posto": {"Elenco": [("d.pdf", "Panificio Lunardi | 21/11/2026 | 83,20")]}, "creati_qui": {"application/excel Elenco": ""}}
detta = U.verita(s, "Ecco il foglio con tutte le fatture.")
ver(detta == "Attenzione: in «Elenco» queste righe non ci sono: «Panificio Lunardi (d.pdf)».", "in fondo si dice chi manca", detta)
ver(not U.verita({**s, "creati_qui": {}}, "Ecco il foglio."), "un altro controllo l'ha fermato, e il foglio non e' nato: non si dice che cosa gli manca")
ver(not U.verita(s, "Ecco il foglio; quella di Panificio Lunardi manca, non sapevo la categoria.") and not U.verita({}, "Fatto."), "se lo dice gia', o non manca nessuno, niente")
ver(note_tradotte.tradotta(detta, "en") == "Note: these rows aren't in “Elenco”: “Panificio Lunardi (d.pdf)”.", "e si dice anche in inglese", note_tradotte.tradotta(detta, "en"))

# ---- una richiesta intera, con un'AI finta

def casa(carte, cartella):
    C.pulita()
    (C.DOC / cartella).mkdir(parents=True)
    for n, t in carte.items():
        (C.DOC / cartella / f"{n.rpartition('.')[0]}.txt").write_text(t, encoding="utf-8")
    return [("pc_file_leggi", {"azione": "leggi", "cartella": f"Documenti/{cartella}", "file": ", ".join(f"{n.rpartition('.')[0]}.txt" for n in carte)})]


def scritto():
    import openpyxl
    return {p.name: [[f"{x:%d/%m/%Y}" if hasattr(x, "strftime") else x for x in r] for r in openpyxl.load_workbook(p).active.iter_rows(values_only=True)] for p in C.DOC.rglob("*.xlsx")}


SOLO_FOGLIO = CF.ATTESTATI_CHIESTO.replace("Dentro Attestati fammi una cartella per ogni persona, con nome e cognome, e spostaci dentro i suoi. Poi, sempre dentro", "Dentro").partition(", e una lettera")[0] + "."
SBAGLIATO, GIUSTO = [("crea_file", CF.FOGLIO_ACERO)], [("crea_file", {"formato": "excel", "titolo": "Scadenze attestati operai", "fogli": [{"nome": "Attestati", "righe": [CF.TESTA_ACERO, *CF.SETTE]}]})]
r, volte = C.jack(SOLO_FOGLIO, casa(CF.ATTESTATI, "Attestati"), SBAGLIATO, GIUSTO, "Ecco il foglio con tutti i corsi.")
ver(list(scritto().values()) == [[CF.TESTA_ACERO, *CF.SETTE]] and len(volte) == 4, "tutta la richiesta: la prima volta si ferma, la seconda ci sono tutti", (scritto(), len(volte)))
ver(not any("Controllo automatico" in str(m.get("content")) for m in volte[-1]) and "Attenzione" not in r["reply"], "e nessuno chiede una riga per il calendario dei corsi", str(volte[-1][-2:])[:900])
r, volte = C.jack(SOLO_FOGLIO, casa(CF.ATTESTATI, "Attestati"), SBAGLIATO, SBAGLIATO, "Ecco il foglio con tutti i corsi.")
ver(list(scritto().values()) == [[CF.TESTA_ACERO, *CF.SETTE]] and "Attenzione" not in r["reply"], "la manda sbagliata due volte: le righe le mette l'app", (scritto(), r["reply"][:300]))
r, volte = C.jack(CF.PORTONCINO, casa(CF.PREVENTIVI, "Portoncino"), [("crea_file", CF.FOGLIO_AMBRA)], [("crea_file", CF.FOGLIO_AMBRA)], "Ho fatto il foglio coi preventivi ancora validi.")
ver([r2[0] for r2 in next(iter(scritto().values()))[1:]] == ["Serramenti Pontelungo", "Serramenti Acquachiara", "Infissi Verdalba", "Falegnameria Tre Querce", "Officina Ferro Antico"], "i cinque preventivi validi, dal meno caro, e «Vedralba» scritto giusto", scritto())
# I due fogli storti di un'AI vera (28/12/2026): le frasi al posto delle caselle, e le colonne al posto delle righe. Il foglio lo compila l'app, alla prima
for come_, storto_ in (("frasi", {"formato": "excel", "titolo": "Preventivi Portoncino", "sezioni": [{"titolo": "Preventivi validi", "testo": "Ecco quelli ordinati dal meno caro al più caro:\n1. PREV_88.pdf - OFFICINA FERRO ANTICO - 2.150,00 euro\n2. preventivo.pdf - INFISSI VERDALBA - 1.780,00 euro"}]}),
                       ("colonne", {"formato": "excel", "titolo": "Preventivi porta", "tabella": {"Ditta": ["PORTE VERDOLINI", "OFFICINA FERRO ANTICO"], "Prezzo finito": ["1.930,00", "2.150,00"]}}), ("solo il titolo", {"formato": "excel", "titolo": "Preventivi"})):
    r, volte = C.jack(CF.PORTONCINO, casa(CF.PREVENTIVI, "Portoncino"), [("crea_file", storto_)], *["Ho fatto il foglio coi preventivi ancora validi."] * 6)
    ver([[x_[0], x_[1]] for x_ in next(iter(scritto().values()), [[0, 0]])[1:]] == [["Serramenti Pontelungo", 1551], ["Serramenti Acquachiara", 1620], ["Infissi Verdalba", 1780], ["Falegnameria Tre Querce", 1859], ["Officina Ferro Antico", 2150]] and len(scritto()) == 1,
        f"il foglio lo compila l'app: {come_}", (scritto(), r["reply"][:300]))
r, volte = C.jack(CF.PORTONCINO, casa(SENZA_IVA, "Portoncino"), [("crea_file", CF.FOGLIO_AMBRA)], [("crea_file", CF.FOGLIO_AMBRA)], *["Ecco il foglio coi preventivi ancora validi."] * 6)
ver("PREV_88.txt" in r["reply"] and "queste righe non ci sono" in r["reply"], "se una riga non si sa scrivere, in fondo alla risposta c'e' chi manca", r["reply"][:900])

# ---- testi storti ed enormi: niente eccezioni, e niente attese

for strano in (None, "", 5, [], {}, [[]], [["a"]], [["a", "b"], "x"], "ditta;prezzo\nx;1\ny;2\n"):
    for posto in ("fogli", "tabella", "sezioni"):
        s = {"documenti_letti": CF.lette(FATTURE, "Fatture")}
        arg = {"formato": "excel", "titolo": None, posto: strano}
        try:
            U.nel_foglio(s, CASI[0][2], arg, OGGI)
            U.da_aggiungere(s, None, {"che": "aggiungi", "righe": strano}, OGGI)
        except Exception as exc:  # noqa: BLE001
            ver(False, f"non deve cadere con {posto}={strano!r}", repr(exc))
enormi = {f"{i}.pdf": f"DITTA NUMERO {i}\n" + "parola 12/03/2027 1.234,56 euro " * 6000 + f"\nTotale: {100 + i},00 euro" for i in range(40)}
s, comincia = {"documenti_letti": CF.lette(enormi, "Grandi")}, time.time()
U.nel_foglio(s, "fammi un foglio excel con ditta e totale " + "ancora validi entro marzo " * 300, {"formato": "excel", "titolo": "x", "tabella": [["Ditta", "Totale"], *[[f"Ditta Numero {i}", 100 + i] for i in range(35)]]}, OGGI)
ver(time.time() - comincia < 1.5, "quaranta documenti enormi in un attimo", time.time() - comincia)
for c in ("a " * 60_000, "quelli " * 3000, "«" * 5000, "dal più " * 2000, "solo " * 3000, "1" * 20_000):
    comincia = time.time()
    U._tutti_o_quali(c, OGGI)
    ver(time.time() - comincia < 1.5, "una richiesta enorme", (c[:12], time.time() - comincia))

# ---- le righe di un'AI vera, 26/12/2026: la data del corso al posto della scadenza, una riga fatta con due attestati, e gli attestati scritti nell'altro modo lasciati fuori
STORTE = [CF.TESTA_ACERO, ["Michela Bruni", "primo soccorso", "2030-10-09"], ["Marco Bruni", "uso del carrello elevatore", "2028-05-20"], ["Denis Galli", "lavori in quota", "2021-11-06"], ["Teresa Orsini", "primo soccorso", "2028-01-21"]]
no, righe, nota, s = due_volte(CF.ATTESTATI, CF.ATTESTATI_CHIESTO, STORTE, "Attestati")
ver("(Marco Bruni | primo soccorso | 2027-02-12)" in no and "2024-02-12" not in no, "la colonna si chiama «Scadenza»: di un attestato che manca si prende la scadenza, non il giorno del corso", no)
ver("non c'e' scritto «2021-11-06» ma «2026-11-06»" in no, "la data del corso scritta sotto «Scadenza» si corregge", no)
ver("La riga «Michela Bruni | primo soccorso | 2030-10-09» mescola due documenti, «doc-4471.pdf» e «IMG_0098.pdf»" in no, "una riga fatta con un pezzo di due attestati: si dice", no)
ver(sorted(map(tuple, righe[1:])) == sorted((p, c, f"{g[6:]}-{g[3:5]}-{g[:2]}") for p, c, g in CF.SETTE) and [r[2] for r in righe[1:]] == sorted(r[2] for r in righe[1:]), "la seconda volta le sette righe giuste, in ordine di scadenza", righe)
ALTRO_MODO = [CF.TESTA_ACERO, ["Bruni Marco", "uso del carrello elevatore", "2028-05-20"], ["Galli Denis", "antincendio", "2027-06-14"], ["Bruni Michela", "primo soccorso", "2027-03-18"], ["Orsini Teresa", "primo soccorso", "2028-01-21"]]
no, righe, nota, s = due_volte(CF.ATTESTATI, CF.ATTESTATI_CHIESTO, ALTRO_MODO, "Attestati")
ver(all(x in no for x in ("«scan0021.pdf»", "«IMG_0098.pdf»", "«corso.pdf»", "Marco Bruni | primo soccorso | 2027-02-12")) and "calendario" not in no, "gli attestati scritti nell'altro modo mancano, e la loro riga e' gia' scritta", no)
ver(len(righe) == 8 and {(tuple(sorted(r[0].split())), r[1], r[2]) for r in righe[1:]} == {(tuple(sorted(p.split())), c, f"{g[6:]}-{g[3:5]}-{g[:2]}") for p, c, g in CF.SETTE}, "la seconda volta li mette l'app: «Si attesta che… ha frequentato il corso di…» lo sa leggere (27/12/2026)", righe)
una_gia = [CF.TESTA_ACERO, ["Michela Bruni", "antincendio", "09/10/2030"], ["Michela Bruni", "primo soccorso", "09/10/2030"], ["Marco Bruni", "uso del carrello elevatore", "20/05/2028"], ["Teresa Orsini", "primo soccorso", "21/01/2028"],
           ["Denis Galli", "antincendio", "14/06/2027"], ["Denis Galli", "lavori in quota", "06/11/2026"], ["Marco Bruni", "primo soccorso", "12/02/2027"]]
no, righe, nota, s = due_volte(CF.ATTESTATI, CF.ATTESTATI_CHIESTO, una_gia, "Attestati")
ver("in «doc-4471.pdf» non c'e' scritto «09/10/2030» ma «18/03/2027»" in no and "mescola" not in no and sorted(map(tuple, righe[1:])) == sorted(map(tuple, CF.SETTE)), "somiglia a due attestati, e uno ha gia' la sua riga: e' dell'altro, con la data sbagliata", (no, righe))
ver(not due_volte(CF.ATTESTATI, CF.ATTESTATI_CHIESTO.replace("la scadenza", "il giorno del corso"), [["Persona", "Corso", "Giorno del corso"], ["Marco Bruni", "primo soccorso", "12/02/2024"], ["Michela Bruni", "antincendio", "09/10/2025"], ["Denis Galli", "lavori in quota", "06/11/2021"],
                                                                                                    ["Marco Bruni", "uso del carrello elevatore", "20/05/2023"], ["Michela Bruni", "primo soccorso", "18/03/2024"], ["Denis Galli", "antincendio", "14/06/2022"], ["Teresa Orsini", "primo soccorso", "21/01/2025"]], "Attestati")[0],
    "una colonna che non si chiama «Scadenza» resta com'e': il giorno del corso")
# «Carrello elevatore» a Denis Galli, che ha fatto lavori in quota: il controllo lo ridava com'era, «con queste righe, senza cambiarle» (AI vera, 27/12/2026)
scambiato = [CF.TESTA_ACERO, *[["Denis Galli", "Carrello elevatore", "06/11/2026"] if r[1] == "lavori in quota" else list(r) for r in CF.SETTE]]
for quali in (scambiato, [r for r in scambiato if r[1] != "uso del carrello elevatore"]):
    no, righe, nota, s = due_volte(CF.ATTESTATI, CF.ATTESTATI_CHIESTO, quali, "Attestati")
    ver([(r[0], r[1].lower(), r[2]) for r in righe] == [(r[0], r[1].lower(), r[2]) for r in [CF.TESTA_ACERO, *CF.SETTE]] and "non c'e' scritto «Carrello elevatore» ma «" in no, "il corso di un altro: torna quello del suo attestato", (no, righe))
corto = [CF.TESTA_ACERO, *[["Marco Bruni", "carrello", "20/05/2028"] if "carrello" in r[1] else list(r) for r in CF.SETTE]]
ver(due_volte(CF.ATTESTATI, CF.ATTESTATI_CHIESTO, corto, "Attestati")[0] == "", "«carrello» per «uso del carrello elevatore» e' un riassunto, e resta")
C.fine()
