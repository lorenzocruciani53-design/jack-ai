"""Quali spese mediche si portano al CAF (app/spese_mediche.py), 2/1/2027. Nomi e ricevute inventati."""
import datetime
import time
from decimal import Decimal as E

from casa_finta import fine, ver

from app import spese_mediche as M

D = datetime.date
for t, atteso in (("Devo portare al CAF le spese mediche del 2026, mi fai l'elenco in Excel?", True), ("mi sommi gli scontrini della farmacia per il 730", True), ("le ricevute del dentista sono da scaricare dalle tasse", True), ("quanto ho speso in tutto di spese mediche", True),
                  ("Mi prepari l'elenco delle fatture dell'officina?", False), ("fammi la richiesta di rimborso delle spese mediche per l'assicurazione, in un foglio", False), ("che medico mi consigli?", False), ("", False), (None, False)):
    ver(M.vuole(t) is atteso, f"vuole: {str(t)[:60]}")

FARMACIA = "FARMACIA DEL POZZO\nvia Lunga 3, Fontanella\n\nScontrino del 05/02/2026 - intestato a Ines Galli\n\nFarmaci   12,40\nDispositivo medico (termometro)   8,00\nIntegratore   15,00\nTOTALE euro 35,40\nPagato: contanti"
DENTISTA = "STUDIO DENTISTICO OLMI\n\nFattura n. 7 del 28 dicembre 2025\nPaziente: Ines Galli\n\nDevitalizzazione, euro 1.250,00\n\nPagato il 12 gennaio 2026 con bonifico"
CONTANTI = "DOTT. UGO PINI, OCULISTA\nRicevuta n. 3 del 4 marzo 2026\nPaziente: Renzo Galli\nVisita, euro 90,00\nPagato il 4 marzo 2026 in contanti"
SENZA = "ADA FONTI, FISIOTERAPISTA\nRicevuta n. 9 del 6 aprile 2026\nPaziente: Ines Galli\nSedute, euro 200,00\nPagato il 6 aprile 2026"
DA_PAGARE = "DOTT. IVO SERRA\nFattura n. 31 del 29 dicembre 2026\nPaziente: Renzo Galli\nVisita, euro 110,00\nDa pagare con bonifico entro il 20 gennaio 2027"
TICKET = "AZIENDA SANITARIA DELLA VALLE\nRicevuta del 10 maggio 2026\nAssistito: Renzo Galli\nTicket euro 22,50\nPagato il 10 maggio 2026 in contanti"
GATTO = "AMBULATORIO VETERINARIO LE QUERCE\nFattura n. 2 del 3 giugno 2026\nCliente: Ines Galli\nVaccino, euro 45,00\nPagato il 3 giugno 2026 con carta"
FIGLIA = "OTTICA VISTA\nFattura n. 14 del 7 luglio 2026\nCliente: Giada Galli\nOcchiali da vista, euro 180,00\nPagato il 7 luglio 2026 con bancomat"
VECCHIA = "OTTICA VISTA\nFattura n. 99 del 7 luglio 2025\nCliente: Ines Galli\nLenti, euro 80,00\nPagato il 7 luglio 2025 con carta"
for t, voluto in ((FARMACIA, ("farmacia", "Ines Galli", D(2026, 2, 5), "contanti", E("20.40"))), (DENTISTA, ("privato", "Ines Galli", D(2026, 1, 12), "bonifico", E("1250.00"))), (CONTANTI, ("privato", "Renzo Galli", D(2026, 3, 4), "contanti", E("90.00"))),
                  (SENZA, ("privato", "Ines Galli", D(2026, 4, 6), "", E("200.00"))), (DA_PAGARE, ("privato", "Renzo Galli", None, "", E("110.00"))), (TICKET, ("asl", "Renzo Galli", D(2026, 5, 10), "contanti", E("22.50"))), (GATTO, ("veterinario", "Ines Galli", D(2026, 6, 3), "carta", E("45.00"))),
                  (FIGLIA, ("ottico", "Giada Galli", D(2026, 7, 7), "bancomat", E("180.00")))):
    r = M.leggi(t)
    ver(r and (r["tipo"], r["per"], r["pagata"], r["come"], r["importo"]) == voluto, t.split("\n")[0], r)
ver(M.leggi(FARMACIA)["fuori"] == E("15.00") and M.leggi("Ciao Ada,\nci vediamo domani\na presto") is None and M.leggi("Istruzioni del CAF\nPortate le ricevute del 01/01/2026\ncon l'importo, per esempio 10,00") is None, "la crema fuori, e le altre carte non sono ricevute")
ver(M.leggi("FARMACIA BLU\nDocumento commerciale del 03/03/2026\nMedicinale 7,20\nTOTALE 7,20\nContanti 10,00\nResto 2,80")["importo"] == E("7.20"), "lo scontrino col resto", M.leggi("FARMACIA BLU\nDocumento commerciale del 03/03/2026\nMedicinale 7,20\nTOTALE 7,20\nContanti 10,00\nResto 2,80"))

CHIEDE = "Devo portare al CAF le spese mediche del 2026. Siamo io e mio marito Renzo. Giada no, che ormai lavora. Mi fai l'elenco in Excel e mi dici quali hai lasciato fuori?"
T = {f"Download/r/{n}.pdf": t for n, t in dict(a=FARMACIA, b=DENTISTA, c=CONTANTI, d=SENZA, e=DA_PAGARE, f=TICKET, g=GATTO, h=FIGLIA, i=VECCHIA, l=TICKET).items()}
s = {}
n = M.nota(s, CHIEDE, T)
x = s["spese_mediche"]
ver([f[-5] for f, _r in x["buone"]] == ["b", "a", "f"] and x["totale"] == E("1292.90") and "Totale: 1.292,90" in n, "le tre buone, in ordine di pagamento", (x["buone"], x["totale"]))
ver(all(p in n for p in ("«c.pdf»: DOTT. UGO PINI, OCULISTA, Renzo Galli, 90,00 euro: e' di un privato, pagata in contanti", "«d.pdf»: ADA FONTI, FISIOTERAPISTA, Ines Galli, 200,00 euro: non c'e' scritto come", "«e.pdf»", "non e' ancora stata pagata", "del veterinario", "e' di Giada Galli, che l'utente ha detto",
                         "pagata il 07/07/2025, non nel 2026", "«l.pdf»: AZIENDA SANITARIA DELLA VALLE, Renzo Galli, 22,50 euro: e' la stessa di «f.pdf»")), "le altre, ognuna col suo perché", n)
ver(M.nota(s, CHIEDE, T) == "" and M.nota({}, "che tempo fa?", T) == "" and M.nota({}, CHIEDE, {"a.pdf": FARMACIA}) == "", "una volta, e solo se serve")
s2 = {}
M.nota(s2, CHIEDE, {k: T[k] for k in list(T)[:3]})
ver("VANNO BENE, 3" in M.nota(s2, CHIEDE, {k: T[k] for k in list(T)[3:]}), "lette in due volte: si contano tutte")

giuste = [["Data", "Per chi", "Chi", "Importo"], ["12/01/2026", "Ines Galli", "Studio dentistico Olmi", 1250], ["05/02/2026", "Ines Galli", "Farmacia del Pozzo", 20.4], ["10/05/2026", "Renzo Galli", "Azienda sanitaria della Valle", "22,50 €"], ["Totale", "", "", 1292.9]]
ver(M.fermo(s, {"fogli": [{"nome": "Spese", "righe": giuste}]}) == "", "l'elenco giusto passa")
ver(M.fermo(s, {"fogli": [{"nome": "Spese", "righe": [*giuste[:2], ["05/02/2026", "Ines Galli", "Farmacia del Pozzo", 12.4], ["05/02/2026", "Ines Galli", "Farmacia del Pozzo", 8], giuste[3]]}]}) == "", "lo scontrino su due righe passa")
ver(M.fermo(s, {"tabella": [["Cosa", "Quanto"], ["Pane", 2], ["Latte", 3]]}) == "", "un altro documento non c'entra")
no = M.fermo(s, {"fogli": [{"nome": "Spese", "righe": [*giuste[:2], giuste[3], ["04/03/2026", "Renzo Galli", "Dott. Ugo Pini, oculista", 90]]}]})
ver(no.startswith("NON CREATO ANCORA") and "FARMACIA DEL POZZO, 20,40" in no and "DOTT. UGO PINI" in no and "1.292,90" in no, "manca la farmacia, e c'è il medico in contanti", no)
ver(M.fermo(s, {"fogli": [{"nome": "Spese", "righe": [*giuste, ["Lasciate fuori", "", "", ""], ["04/03/2026", "Renzo Galli", "Dott. Ugo Pini, oculista", 90]]}]}) == "", "quelle lasciate fuori, scritte sotto col loro titolo, passano")
M.fermo(s, {"fogli": [{"righe": giuste[:3]}]})
ver(M.fermo(s, {"fogli": [{"righe": giuste[:3]}]}) == "", "due volte al massimo")
m = M.manca(s, "Ho fatto l'elenco. Fuori: il dentista no, il dott. Pini pagato in contanti, la fisioterapista Fonti (200 euro), il veterinario delle Querce, l'ottica di Giada e la fattura del 2025.", CHIEDE)
ver("DOTT. IVO SERRA, 110,00" in m and "PINI" not in m and "FONTI" not in m and M.manca(s, "Fatto.", CHIEDE) == "", "una lasciata fuori, e non detta", m)
# ---- gli errori trovati da chi l'ha riletto (2/1/2027): ogni volta la ricevuta giusta spariva, o entrava quella sbagliata
CHIEDI = "Mi fai l'elenco delle spese mediche del 2026 da portare al CAF col totale?"


def ric(n_, giorno, importo, come, chi="Studio Dentistico Verdi", per="Anna Bruni"):
    return f"{chi}\nRicevuta n. {n_} del {giorno}\nPaziente: {per}\nVisita\nTotale: {importo} euro\n{come}"


def conti(chiesto, *testi):
    """(il totale, [i numeri dei testi che vanno bene], la nota)"""
    s_ = {}
    n_ = M.nota(s_, chiesto, {f"{k}.pdf": x_ for k, x_ in enumerate(testi)})
    return (s_["spese_mediche"]["totale"], sorted(int(f[:-4]) for f, _r in s_["spese_mediche"]["buone"]), n_) if n_ else (None, [], "")


A, B, C = ric(1, "10/02/2026", "80", "Pagato con bancomat il 10/02/2026"), ric(2, "11/03/2026", "120,00", "Pagato con bancomat il 11/03/2026"), ric(3, "11/04/2026", "50,00", "Pagato con bancomat il 11/04/2026")
ver(conti(CHIEDI, A, B, C)[0] == 250, "«Totale: 80 euro», senza centesimi, si conta", conti(CHIEDI, A, B, C))
ver(conti(CHIEDI, A + "\nGentili clienti, lo studio chiude ad agosto.", B, C)[0] == 250, "«Gentili clienti» in fondo a una ricevuta: resta una ricevuta", conti(CHIEDI, A + "\nGentili clienti, lo studio chiude ad agosto.", B, C))
for righe, voluto in (("Visita 80 euro", 80), ("Visita € 80", 80), ("TOTALE 80", 80), ("Totale € 1.250", 1250), ("Totale: 80.00 euro", 80), ("Totale 122 euro di cui bollo 2 euro\nTotale 122 euro", 122), ("Totale: 120,00 euro\nBollo da 2,00 euro per importo superiore a 77,47 euro", 120), ("Totale: 120 euro\nCapitale sociale euro 10.000", 120)):
    x = M.leggi(f"Studio Neri\nRicevuta n. 4 del 10/02/2026\nPaziente: Anna Bruni\n{righe}\nPagato con bancomat")
    ver(x and x["importo"] == voluto, f"importo {voluto}: «{righe[:50]}»", x)
n = conti(CHIEDI, B, C, ric(9, "12/05/2026", "ottanta", "Pagato con bancomat"), "Ricevuta n. 5, studio Neri, Anna Bruni, 80,00 euro")[2]
ver("NON LE HO SAPUTE LEGGERE, 2" in n and "«2.pdf»: sembra una ricevuta, ma non si capisce l'importo" in n and "«3.pdf»: sembra una ricevuta, ma non c'e' scritto il giorno" in n and "Totale: 170,00" in n, "quelle che non si capiscono si dicono", n)
ver("NON LE HO" not in conti(CHIEDI, B, C, "CAF Nord\nCosa portare\nVanno bene le ricevute del 2026 pagate con carta", "Ciao Ada, ti mando la ricevuta domani alle 18", "LISTA\npane\nlatte")[2], "le istruzioni e le lettere non sono ricevute")
ver("forse e' una foto" in M.nota({}, CHIEDI, {"a.pdf": B, "scontrino_farmacia 3.pdf": ""}), "uno scontrino senza testo dentro: si dice")
for q, voluto in (("Mi fai l'elenco delle spese mediche per il 730 del 2027, col totale?", 170), ("le spese mediche per il 730/2027, in un elenco", 170), ("Mi fai l'elenco delle spese mediche da portare al CAF nel 2027?", 170), ("l'elenco delle spese mediche per la dichiarazione dei redditi 2027", 170), ("l'elenco delle spese mediche del 2026 per il 730 del 2027", 170),
                  ("Mi fai l'elenco delle spese mediche 2026 per il CAF?", 170), ("l'elenco delle spese mediche del 2025 e del 2026 per il CAF", 250), ("l'elenco delle spese mediche del 2026 per il CAF, non quelle del 2025", 170), ("l'elenco delle spese mediche del 2026 per il CAF, quelle del 2025 le ho già portate", 170), ("l'elenco delle spese mediche per il CAF", 250)):
    x = conti(q, ric(1, "10/02/2025", "80,00", "Pagato con bancomat il 10/02/2025"), B, C)
    ver(x[0] == voluto, f"{voluto}: «{q}»", x)
n = conti("Mi fai l'elenco delle spese mediche per il 730 del 2027?", B, C)[2]
ver("riguarda le spese pagate nel 2026" in n and "RESTANO FUORI" not in n, "e dice perché conta quelle del 2026", n)
x = conti("Mi fai l'elenco delle spese mediche per il 730 del 2026?", B, C)
ver(x[0] == 170 and "chiedi se va bene" in x[2], "«il 730 del 2026», e sono tutte del 2026: le conta, e chiede", x)
O = D(2027, 1, 2)
ver([M._anni(q, {2025, 2026}, O)[0] for q in ("le spese mediche dell'anno scorso", "le spese mediche, che quest'anno Giada lavora", "la fattura del 12 marzo 2025 e le spese mediche", "le spese mediche dal 1 gennaio 2026")] == [{2026}, set(), set(), {2026}], "l'anno scorso; e un anno detto per altro non conta")
ver("Nel 2027 non ne risulta pagata nessuna" in conti("l'elenco delle spese mediche del 2027 per il CAF", B, C)[2], "nessuna di quell'anno: si chiede")
for testa, voluto in (("Dott. Carlo Neri\nSpecialista in cardiologia, già primario Ospedale San Carlo", "privato"), ("Studio Neri\nvia Ospedale 3", "privato"), ("Dott. Neri\nLa ricetta si ritira in farmacia", "privato"), ("Regione Lombardia\nASST Papa Giovanni", "asl"), ("OSPEDALE SAN CARLO", "asl"), ("A.S.L. Sud 1", "asl"), ("Centro Alfa\nTicket sanitario", "asl"), ("Dott.ssa Rossi\nFarmacia Centrale", "farmacia")):
    x = M.leggi(f"{testa}\nRicevuta n. 4 del 10/02/2026\nPaziente: Anna Bruni\nTotale: 150,00 euro\nPagato in contanti")
    ver(x["tipo"] == voluto, f"{voluto}: {testa!r}", x)
x = conti(CHIEDI, "Dott. Carlo Neri\nSpecialista in cardiologia, già primario Ospedale San Carlo\nRicevuta n. 4 del 10/02/2026\nPaziente: Anna Bruni\nTotale: 150,00 euro\nPagato in contanti il 10/02/2026", C)
ver(x[0] == 50 and "pagata in contanti" in x[2], "il medico in contanti che cita l'ospedale resta fuori", x)
for nato in ("Paziente: Anna Bruni, nata il 12/03/1980", "Paziente: Anna Bruni nata a Parma il 12 marzo 1980", "Data di nascita: 12/03/1980\nPaziente: Anna Bruni", "Paziente: Anna Bruni (12/03/1980)"):
    x = M.leggi(f"Studio Medico Neri\n{nato}\nRicevuta n. 4 del 10/02/2026\nVisita\nTotale: 150,00 euro\nPagato con bancomat")
    ver((x["fatta"], x["pagata"], x["per"]) == (D(2026, 2, 10), D(2026, 2, 10), "Anna Bruni"), f"il giorno di nascita non è quello della ricevuta: {nato!r}", x)
for righe, voluto in (("Totale da pagare: 120,00 euro\nPagamento: bancomat", (False, "bancomat")), ("Totale da pagare 120,00\nBancomat 120,00", (False, "bancomat")), ("Importo da pagare 120,00 euro\nPagato il 12/02/2026 con carta", (False, "carta")), ("Totale da pagare: 120,00 euro", (True, "")), ("Totale da pagare 120,00\nPagamento: bonifico\nIBAN IT00X", (True, "")),
                      ("Totale 120,00 euro\nPagamento: bonifico entro 30 giorni", (True, "")), ("Totale 120,00 euro\nNon ancora pagata", (True, "")), ("Totale 120,00\nPagamento: contanti / bancomat", (False, "?"))):
    x = M.leggi(f"Studio Medico Neri\nFattura n. 12 del 10/02/2026\nPaziente: Anna Bruni\n{righe}")
    ver((x["da_pagare"], x["come"]) == voluto, f"{voluto}: {righe!r}", x)
asl = [ric(k, "10/02/2026", "36,15", "Pagato in contanti", "Azienda Sanitaria Sud") for k in (101, 102, 101)]
ver(conti(CHIEDI, asl[0], asl[1], C)[0] == E("122.30"), "due ticket uguali dello stesso giorno, n. 101 e n. 102, sono due", conti(CHIEDI, asl[0], asl[1], C))
ver(conti(CHIEDI, asl[0], asl[2], C)[0] == E("86.15"), "lo stesso numero due volte è uno")
x = conti(CHIEDI, asl[0].replace("n. 101 ", ""), asl[1], C)
ver(x[0] == E("86.15") and "sembra la stessa" in x[2] and "va chiesto" in x[2], "su una il numero non c'è: una volta, e si chiede", x)
DUE = {"Anna Bruni", "Luca Bruni"}
for q in ("Anna no", "Anna no, che ormai lavora", "Anna però no", "senza Anna", "non mettere Anna", "non mettere le ricevute di Anna", "tranne quelle di Anna", "ma non quelle di Anna", "escludi Anna", "Anna lasciala fuori", "quelle di Anna non servono", "Anna Bruni no", "Luca sì, Anna no", "Le spese di Anna non vanno messe", "tutti tranne mia figlia Anna"):
    ver(M._esclusi(q, DUE) == {"Anna Bruni"}, f"fuori Anna: «{q}»", M._esclusi(q, DUE))
for q in ("Non dimenticare quelle di Anna", "Non so se Anna ha speso di più di Luca", "non escludere Anna", "senza dimenticare Anna", "Hai messo quelle di Anna, no?", "non mettere due volte quelle di Anna", "non mettere solo Anna", "non mettere le creme di Anna", "non voglio dimenticare Anna", "Anna non va dimenticata", "i Bruni sono due", "Anna non so se ha speso"):
    ver(M._esclusi(q, DUE) == set(), f"non esce nessuno: «{q}»", M._esclusi(q, DUE))
ver(M._esclusi("Anna no", {"BRUNI ANNA", "Luca Bruni"}) == {"BRUNI ANNA"}, "anche col cognome davanti")
ver("un parente (figlia)" in conti(CHIEDI + " Mia figlia no, che lavora.", B, C)[2] and "parente" not in conti(CHIEDI + " Mia figlia Anna no, che lavora.", B, ric(3, "11/04/2026", "50,00", "Pagato con carta", per="Luca Bruni"))[2], "«mia figlia no» senza il nome: lo dice, perché non sa chi è")
BANCO = "Farmacia Centrale\nScontrino del 12/02/2026\n"
for righe, voluto in (("Tachipirina 6,50\nShampoo antiforfora 12,00\nTotale 18,50\nBancomat 18,50", ("6.50", "12.00", False)), ("Zirtox 6,50\nShampoo antiforfora 12,00\nTotale 18,50", ("6.50", "12.00", True)), ("Shampoo 12,00\nTotale 12,00", ("0", "12.00", False)), ("Farmaco 6,50\nCrema viso 20,00\nTotale 26,50\nDi cui IVA 2,00", ("6.50", "20.00", False)),
                      ("Ticket 3,10\nCrema viso 12,00\nTotale 15,10", ("3.10", "12.00", False)), ("Farmaci 12,40\nCerotti 3,00\nTotale 15,40", ("15.40", "0", True)), ("Totale 18,50", ("18.50", "0", True))):
    x = M.leggi(BANCO + righe)
    ver((x["importo"], x["fuori"], x["incerto"]) == (E(voluto[0]), E(voluto[1]), voluto[2]), f"{voluto}: {righe!r}", x)
n = conti(CHIEDI, BANCO + "Zirtox 6,50\nShampoo 12,00\nTotale 18,50", C)[2]
ver("non si capisce se si scalano, e sono contati: zirtox 6,50" in n and "ATTENZIONE: nel totale l'importo di «0.pdf» non e' sicuro" in n, "un prodotto che non si conosce si dice", n)

# ---- il foglio: quelle messe a parte perche' restano fuori non sono l'elenco, e il totale in fondo lo mette il programma (2/1/2027)
s3 = {}
M.nota(s3, CHIEDI, {"a.pdf": B, "b.pdf": ric(2, "11/03/2026", "80", "Pagato con carta", "Dott.ssa Ines Olmi"), "c.pdf": ric(3, "12/04/2026", "36,15", "Pagato in contanti", "Azienda Sanitaria Sud"), "d.pdf": ric(4, "13/05/2026", "90,00", "Pagato in contanti", "Dott. Ugo Pini"),
                     "e.pdf": ric(5, "14/06/2025", "70,00", "Pagato con carta", "Studio Ottico Lami"), "CAF.txt": "CAF Nord\nCosa portare\nVanno bene le ricevute pagate con carta.\nIn fondo il totale."})
TESTA = ["Data", "Per chi", "Chi ha emesso la ricevuta", "Importo (€)"]
ELENCO = [TESTA, ["11/03/2026", "Anna Bruni", "Studio Dentistico Verdi", 120], ["11/03/2026", "Anna Bruni", "Dott.ssa Ines Olmi", 80], ["12/04/2026", "Anna Bruni", "Azienda Sanitaria Sud", 36.15]]
PINI = ["13/05/2026", "Anna Bruni", "Dott. Ugo Pini", 90]
ESCLUSE = [["File", "Per chi", "Chi ha emesso la ricevuta", "Importo (€)", "Motivo"], ["d.pdf", "Anna Bruni", "Dott. Ugo Pini", 90, "Pagata in contanti"], ["e.pdf", "Anna Bruni", "Studio Ottico Lami", 70, "È del 2025"]]


def esce(**a):
    return M.fermo({**s3, "spese_mediche_dette": 0}, a)


def col(*in_piu):
    """L'elenco giusto, con una colonna in piu'."""
    return [[*r_, x_] for r_, x_ in zip(ELENCO, in_piu)]


TRE = [{"nome": "Spese mediche", "righe": ELENCO}, {"nome": "Totale", "righe": [["Totale da portare al CAF (€)", 236.15]]}, {"nome": "Spese escluse", "righe": ESCLUSE}]
for nome, a in (("il foglio «Spese escluse»", {"fogli": TRE}), ("un foglio con un altro nome, e la colonna «Motivo»", {"fogli": [TRE[0], {"nome": "Altre", "righe": ESCLUSE}]}), ("sotto una riga-titolo", {"fogli": [{"nome": "Spese", "righe": [*ELENCO, [], ["Lasciate fuori", "", "", ""], *ESCLUSE]}]}),
                ("una parte di un Word", {"sezioni": [{"titolo": "Vanno bene", "tabella": ELENCO}, {"titolo": "Da chiedere", "testo": ""}, {"titolo": "", "tabella": ESCLUSE}]}), ("la nota dice che non si scala", {"fogli": [{"nome": "Spese", "righe": [*col("Note", "", "", ""), [*PINI, "non si scala: contanti"]]}]}),
                ("la colonna «Detraibile»", {"fogli": [{"nome": "Spese", "righe": [*col("Detraibile", "sì", "sì", "sì"), [*PINI, "no"]]}]})):
    ver(esce(**a) == "", f"passa: {nome}", esce(**a))
for nome, a in (("le note vuote", {"fogli": [{"nome": "Spese", "righe": [*col("Note", "", "", ""), [*PINI, ""]]}]}), ("le note «pagata con carta»", {"fogli": [{"nome": "Spese", "righe": [*col("Note", *["pagata con carta"] * 3), [*PINI, "pagata con carta"]]}]}), ("il motivo della visita", {"fogli": [{"nome": "Spese", "righe": [*col("Motivo", *["visita"] * 3), [*PINI, "visita"]]}]}),
                ("«(escluse le veterinarie)» nel nome", {"fogli": [{"nome": "Spese (escluse le veterinarie)", "righe": [*ELENCO, PINI]}]}), ("fra quelle buone, e anche fra le escluse", {"fogli": [{"nome": "Spese", "righe": [*ELENCO, PINI]}, TRE[2]]})):
    ver("Ci sono, e non ci vanno: Dott. Ugo Pini" in esce(**a), f"fermata: {nome}", esce(**a))
ver("Mancano: Azienda Sanitaria Sud, 36,15" in esce(fogli=[{"nome": "Spese", "righe": ELENCO[:3]}, TRE[2]]), "ne manca una, e le escluse a parte non confondono")
ver(s3["spese_col_totale"] == 2, "«In fondo il totale», nel foglio del CAF")
a, nota, no = M.totale_in_fondo(s3, {"formato": "excel", "fogli": TRE})
ver([f["nome"] for f in a["fogli"]] == ["Spese mediche", "Spese escluse"] and a["fogli"][0]["righe"] == [*ELENCO, ["Totale", "", "", 236.15]] and "236,15" in nota and no == "" and len(TRE) == 3 and len(ELENCO) == 4, "il totale in fondo, e il foglio «Totale» non serve più", (a, nota))
ver(M.fermo({**s3, "spese_mediche_dette": 0}, a) == "", "e l'elenco col totale passa")
a = M.totale_in_fondo(s3, {"fogli": [{"nome": "Spese", "righe": [*ELENCO, [], ["Lasciate fuori"], *ESCLUSE]}]})[0]
ver(a["fogli"][0]["righe"][4:7] == [["Totale", "", "", 236.15], [], ["Lasciate fuori"]], "sotto all'elenco, prima di quelle lasciate fuori", a)
a = M.totale_in_fondo(s3, {"tabella": [TESTA, *[[*r_[:3], f"{r_[3]:.2f} €".replace(".", ",")] for r_ in ELENCO[1:]]]})[0]
ver(a["tabella"][-1] == ["Totale", "", "", "236,15 €"], "scritto come gli altri", a)
a = M.totale_in_fondo(s3, {"fogli": [{"nome": "Spese", "righe": [dict(zip(TESTA, r_)) for r_ in ELENCO[1:]]}]})[0]
ver(a["fogli"][0]["righe"][-1] == {"Data": "Totale", "Per chi": "", "Chi ha emesso la ricevuta": "", "Importo (€)": 236.15}, "righe coi nomi", a)
for nome, a, s_ in (("c'è già", {"fogli": [{"nome": "Spese", "righe": [*ELENCO, ["Totale", "", "", 236.15]]}]}, s3), ("manca una ricevuta", {"fogli": [{"nome": "Spese", "righe": ELENCO[:3]}]}, s3), ("ce n'è una di troppo", {"fogli": [{"nome": "Spese", "righe": [*ELENCO, PINI]}]}, s3), ("un altro documento", {"tabella": [["Cosa", "Quanto"], ["Pane", 2], ["Latte", 3]]}, s3),
                    ("non l'ha chiesto", {"fogli": [{"nome": "Spese", "righe": ELENCO}]}, {**s3, "spese_col_totale": 0}), ("finirebbe in mezzo", {"fogli": [{"nome": "Spese", "righe": [*col("Note", "", "", ""), [*PINI, "non si scala"]]}]}, s3), ("senza le ricevute", {"fogli": TRE}, {}), ("non ha detto «in fondo», e c'è nel suo foglio", {"fogli": TRE}, {**s3, "spese_col_totale": 1})):
    ver(M.totale_in_fondo(s_, a) == (a, "", ""), f"il totale non si tocca: {nome}", M.totale_in_fondo(s_, a))
a = M.totale_in_fondo(s3, {"fogli": [TRE[0], {"nome": "Totale", "righe": [["Totale", 236.15], ["Ricevute", 3]]}]})[0]
ver(len(a["fogli"]) == 2 and a["fogli"][0]["righe"][-1][0] == "Totale", "un foglio «Totale» con altro dentro resta", a)
# ---- il secondo giro di chi l'ha riletto (2/1/2027): il foglio giusto fermato, la persona non letta, le ricevute scartate a torto, il totale messo due volte
TRE_P = {"Anna Bruni", "Luca Bruni", "Marta Galli"}
for q, voluto in (("quelle di Marta le fa suo marito, quindi non servono", {"Marta Galli"}), ("metti solo me e Luca, io sono Anna", {"Marta Galli"}), ("solo quelle di Anna", {"Luca Bruni", "Marta Galli"}), ("Marta quest'anno se le scala lei per conto suo", {"Marta Galli"}), ("né Luca né Marta", {"Luca Bruni", "Marta Galli"}), ("Luca e Marta no", {"Luca Bruni", "Marta Galli"}),
                  ("Marta no, scusa, Luca no, Marta sì", {"Luca Bruni"}), ("le ricevute di Luca vanno escluse, quelle di Marta no", {"Luca Bruni"}), ("non serve che metti Luca", {"Luca Bruni"}), ("le spese mediche di Anna e di Luca per il CAF", {"Marta Galli"}), ("solo quelle di Anna del 2026", {"Luca Bruni", "Marta Galli"}),
                  ("senza Anna non avrei saputo come fare", set()), ("se manca il nome scrivilo, tranne per Anna che la conosco", set()), ("non solo quelle di Anna, anche le altre", set()), ("solo Anna ha il bancomat", set()), ("ho solo Anna a carico", set()), ("nella cartella ci sono le ricevute di Anna, e quelle degli altri", set()), ("solo quelle dei Bruni", set()), ("solo le creme di Anna non metterle", set())):
    ver(M._esclusi(q, TRE_P) == voluto, f"fuori {sorted(voluto)}: «{q}»", M._esclusi(q, TRE_P))
A2, L2 = ric(1, "10/02/2026", "80,00", "Pagato con bancomat"), ric(2, "11/03/2026", "90,00", "Pagato con bancomat", "Ottica Lami", "Luca Bruni")
for scritta in ("Destinatario: Giada Bruni", "Sig.na Giada Bruni", "Nome e cognome: Giada Bruni", "GIADA BRUNI\nvia Lunga 3, Parma", "Intestazione: Giada Bruni", "a favore di Giada Bruni", "Per: Giada Bruni", "Bruni Giada nata il 12/03/2001"):
    x = conti(CHIEDI + " Giada no.", A2, L2, ric(3, "12/05/2026", "30,00", "Pagato con carta").replace("Paziente: Anna Bruni", scritta))
    ver(x[0] == 170 and "che l'utente ha detto di non mettere" in x[2] and "DA GUARDARE" not in x[2], f"«Giada no», e c'è scritto {scritta!r}", x)
x = conti(CHIEDI + " Giada no.", A2, L2, ric(3, "12/05/2026", "30,00", "Pagato con carta").replace("Paziente: Anna Bruni", "Occhiali di Giada"))
ver(x[0] == 170 and "DA GUARDARE, 1" in x[2] and "«Giada»" in x[2], "non si capisce di chi è, e il suo nome c'è: da guardare", x)
x = conti(CHIEDI, A2, "Studio Medico\nMARIO ROSSI\nVia Roma 3\nRicevuta n. 4 del 10/05/2026\nVisita 30,00 euro\nPagato con POS")
ver(x[0] == 110 and "Mario" not in x[2] and "MARIO" not in x[2], "il nome sopra l'indirizzo, in testa, è di chi la fa", x)
x = conti(CHIEDI + " Solo quelle di Anna.", A2, L2, ric(3, "12/05/2026", "30,00", "Pagato con carta").replace("Paziente: Anna Bruni", "Visita di controllo"))
ver(x[0] == 80 and "e' di Luca Bruni, e l'utente vuole solo quelle di Anna Bruni" in x[2] and "non c'e' scritto di chi e'" in x[2], "«solo quelle di Anna»: le altre fuori, e quella senza nome da guardare", x)
for righe, voluto in (("FARMACIA SAN MARCO\nOmeopatia - Dermocosmesi - Veterinaria\nScontrino del 12/02/2026\nTachipirina 5,00\nTotale 5,00", ("farmacia", "5.00")), (BANCO + "Dispositivo medico igiene nasale 11,00\nTotale 11,00", ("farmacia", "11.00")), (BANCO + "Farmaco da banco shampoo Nizoral 15,00\nTotale 15,00", ("farmacia", "15.00")),
                      (BANCO + "Shampoo 15,00\nTotale 15,00", ("farmacia", "0")), (BANCO + "Farmaco veterinario 9,00\nTachipirina 5,00\nTotale 14,00", ("farmacia", "5.00")), ("CLINICA VETERINARIA BAU\nFattura n. 2 del 12/02/2026\nFarmaci 9,00\nTotale 9,00", ("veterinario", "9.00")), ("Dott. Ivo Serra\nMedico veterinario\nFattura n. 2 del 12/02/2026\nVisita 9,00", ("veterinario", "9.00"))):
    x = M.leggi(righe)
    ver((x["tipo"], x["importo"]) == (voluto[0], E(voluto[1])), f"{voluto}: {righe[:60]!r}", x)
for come in ("Pagamento effettuato con mezzo tracciabile", "Pagato con sistemi di pagamento tracciabili", "Pagamento tracciato", "Pagato con debito", "Pagato con moneta elettronica", "Pagato con Nexi", "Pagato con c.c.", "Pagato con Maestro", "Pagato tramite home banking", "Pagato con postepay", "POS", "Carta **** 1234", "Pagamento: carta"):
    ver(conti(CHIEDI, A2, ric(3, "12/05/2026", "30,00", come))[0] == 110, f"è tracciato: «{come}»", conti(CHIEDI, A2, ric(3, "12/05/2026", "30,00", come)))
for come in ("", "Si accettano bancomat e carte", "IBAN per bonifici: IT00X", "Pagamento: contanti / bancomat"):
    x = conti(CHIEDI, A2, L2, ric(3, "12/05/2026", "30,00", come, "Dott. Carlo Neri"))
    ver(x[0] == 170 and "DA GUARDARE, 1" in x[2] and "RESTANO FUORI" not in x[2], f"non si sa come è stata pagata, e va guardata: «{come}»", x)
x = conti(CHIEDI, A2, L2, ric(3, "12/05/2026", "30,00", "Pagato in contanti", "Dott. Carlo Neri"))
ver("RESTANO FUORI, 1" in x[2] and "DA GUARDARE" not in x[2], "in contanti da un privato resta fuori, e basta", x)
x = conti(CHIEDI, A2, L2, ric(3, "12/05/2026", "30,00", "Pagato con carta", "Dott. Carlo Neri\nvia Lunga 3, sopra la clinica veterinaria"))
ver("DA GUARDARE, 1" in x[2] and "persona o per un animale" in x[2] and "RESTANO FUORI" not in x[2], "il medico sopra la clinica veterinaria: da guardare, non fuori", x)
ver([M._anni(q, {2025, 2026}, O)[0] for q in ("le spese mediche dal 2024 al 2026", "elenco spese mediche 2026, che il 2025 l'ho già consegnato", "nel 2025 mi hanno bocciato le spese mediche, rifammi quelle del 2026 per il CAF", "le ricevute sono nella cartella CAF 2027, mi fai l'elenco delle spese mediche?", "le spese mediche, sono nella cartella CAF 2026")] == [{2024, 2025, 2026}, {2026}, {2026}, {2026}, {2026}],
    "dal 2024 al 2026, e gli anni nominati per altro")


def ferma(q, righe, *testi, **in_piu):
    s_ = {}
    M.nota(s_, q, {f"{k}.pdf": x_ for k, x_ in enumerate(testi)})
    return M.fermo(s_, {"fogli": [{"nome": "Spese", "righe": [TESTA, *righe]}], **in_piu})


OLMI, NERI = ric(4, "12/02/2026", "35,00", "Pagato con bancomat", "Dott.ssa Ines Olmi"), ric(9, "13/05/2026", "60,00", "Pagato in contanti", "Dott. Carlo Neri")
R_A, R_O, R_L, R_N = ["10/02/2026", "Anna Bruni", "Studio Dentistico Verdi", 80], ["12/02/2026", "Anna Bruni", "Dott.ssa Ines Olmi", 35], ["11/03/2026", "Luca Bruni", "Ottica Lami", 90], ["13/05/2026", "Anna Bruni", "Dott. Carlo Neri", 60]
PER = "Mi fai l'elenco delle spese mediche per il CAF? "
for q in ("Solo quelle di Anna", "Comincia con quelle di Anna", "Due fogli separati, uno per persona", "Solo il dentista e la dottoressa Olmi", "Solo da gennaio a febbraio", "Solo quelle sotto i 90 euro", "Le ricevute del primo trimestre", "Quelle mie, per ora", "Tranne gli occhiali"):
    ver(ferma(PER + q, [R_A, R_O], A2, OLMI, L2) == "", f"c'è un limite, e il foglio non si ferma: «{q}»", ferma(PER + q, [R_A, R_O], A2, OLMI, L2))
ver(ferma("l'elenco delle spese mediche dal 2025 al 2026 per il CAF", [["10/02/2025", *R_A[1:]], ["12/02/2025", *R_O[1:]], R_L], A2.replace("2026", "2025"), OLMI.replace("2026", "2025"), L2) == "", "dal 2025 al 2026: tutte")
for q in ("", "Io sono Anna, e Luca è mio marito.", "Lascia fuori quelle che non si possono scalare e dimmi perché.", "Metti solo quelle che vanno bene.", "Il 12 marzo ho l'appuntamento.", "Senza inventare niente."):
    ver("Mancano: Ottica Lami" in ferma(PER + q, [R_A, R_O], A2, OLMI, L2), f"nessun limite, e ne manca una: «{q}»")
ver("sembra esserci un limite" in conti(PER + "Solo il dentista.", A2, L2)[2] and "sembra esserci" not in conti(PER, A2, L2)[2], "e nella nota lo dice")
for nome in ("Queste no", "Ricevute con problemi", "Pagate in contanti", "Anno sbagliato", "Le altre", "Da rivedere"):
    ver(ferma(PER, [R_A, R_O, R_L, [nome], R_N], A2, OLMI, L2, NERI) == "", f"sotto il titolo «{nome}» non fanno parte dell'elenco")
    ver(ferma(PER, [R_A, R_O, R_L], A2, OLMI, L2, NERI, sezioni=[{"titolo": nome, "tabella": [TESTA, R_N]}]) == "", f"in una parte «{nome}» neanche")
for a in ([R_A, R_O, R_L, R_N], [["Spese mediche 2026"], R_A, R_O, R_L, R_N], [["Farmacia e medici"], R_A, R_O, R_L, R_N]):
    ver("Ci sono, e non ci vanno: Dott. Carlo Neri" in ferma(PER, a, A2, OLMI, L2, NERI), f"in mezzo alle altre si ferma: {a[0]}")
s_ = {}
M.nota(s_, PER, {"a.pdf": A2, "b.pdf": OLMI, "c.pdf": L2})
a = {"nome": "Spese mediche", "fogli": [{"nome": "Spese", "righe": [TESTA, R_A, R_O]}]}
no = M.fermo(s_, a)
ver("Se invece l'utente ha chiesto proprio cosi', ripeti la chiamata com'era" in no and M.fermo(s_, a) == "" and M.fermo(s_, {**a, "fogli": [{"nome": "Spese", "righe": [TESTA, R_O, R_A]}]}) == "", "una volta sola per documento, e ripetuta passa", no)
IN_FONDO = "Mi fai l'elenco delle spese mediche del 2026 per il CAF"
for q, voluto in ((", col totale in fondo?", True), ("? In fondo il totale, e scrivimelo anche qui", True), (", non dimenticare il totale in fondo", True), ("? il totale in fondo non serve", False), (", senza il totale in fondo", False), (", col totale in alto?", False), (", e il totale me lo scrivi qui in chat?", False), ("? Non mettere il totale in fondo", False), ("? Il totale in fondo no, lo faccio io", False)):
    s_ = {}
    M.nota(s_, IN_FONDO + q, {"a.pdf": A2, "b.pdf": OLMI, "c.pdf": L2, "CAF.txt": "CAF Nord\nCosa portare\nIn fondo il totale."})
    x = M.totale_in_fondo(s_, {"fogli": [{"nome": "Spese", "righe": [TESTA, R_A, R_O, R_L]}]})[0]["fogli"][0]["righe"]
    ver((x[-1] == ["Totale", "", "", 205.0]) is voluto, f"{'col' if voluto else 'senza'} totale: «{q}»", x[-1])
BASE = [TESTA, R_A, R_O, R_L]
s_ = {}
M.nota(s_, IN_FONDO + ", col totale in fondo?", {"a.pdf": A2, "b.pdf": OLMI, "c.pdf": L2})
for nome, a in (("=SUM senza scritto niente", {"fogli": [{"nome": "S", "righe": [*BASE, ["", "", "", "=SUM(D2:D4)"]]}]}), ("=SOMMA", {"fogli": [{"nome": "S", "righe": [*BASE, ["", "", "", "=SOMMA(D2:D4)"]]}]}), ("=D2+D3+D4", {"fogli": [{"nome": "S", "righe": [*BASE, ["", "", "", "=D2+D3+D4"]]}]}), ("sotto la tabella, in un Word", {"sezioni": [{"titolo": "Spese", "tabella": BASE}, {"titolo": "", "testo": "Totale: 205,00 euro"}]}),
                ("nel titolo della parte", {"sezioni": [{"titolo": "Totale: 205,00", "tabella": BASE}]}), ("«In tutto 205 euro»", {"sezioni": [{"titolo": "Spese", "tabella": BASE, "testo": "In tutto sono 205 euro."}]})):
    ver(M.totale_in_fondo(s_, a) == (a, "", ""), f"il totale c'è già: {nome}", M.totale_in_fondo(s_, a))
for nome, a in (("il testo parla d'altro", {"sezioni": [{"titolo": "Spese", "tabella": BASE, "testo": "Ricevute del 2026, pagate con bancomat. Il totale è in fondo."}]}), ("un altro importo", {"sezioni": [{"titolo": "Spese", "tabella": BASE, "testo": "Totale delle escluse: 60,00 euro"}]})):
    ver(M.totale_in_fondo(s_, a)[0]["sezioni"][0]["tabella"][-1] == ["Totale", "", "", 205.0], f"il totale ci va: {nome}", M.totale_in_fondo(s_, a))
t0 = time.process_time()
for p in ("ricevuta 1,00 ", "1.000", "Paziente: ", "1/1/", "spese ", "pagato il ", "Ab ", "1,0", "non mettere ", "di ", "Giada ", "non ", "euro 1", "euro ", "nata ", "2026 ", "730 ", "da pagare ", "figlia ", "n. 1 ", "farmaco 1,00\n", "escluse ", "solo ", "spese di Giada ", "dal 2024 ", "senza ", "totale non ", "Giada e ", "=D2+"):
    M.vuole(p * 50_000), M.leggi("a\nb\nricevuta 01/01/2026 1,00\n" + p * 50_000), M._esclusi(p * 50_000, {"Giada Galli"}), M.leggi("a\nricevuta 01/01/2026 1,00\n" + p * (5900 // len(p))), M.non_capita("a.pdf", p * 50_000)
    M._anni(p * 50_000, {2026}), M._parente_fuori((p * 50_000)[:6000]), M._limite_non_sicuro((p * 50_000)[:6000], TRE_P | {"Giada Galli"}, frozenset({2026})), M.fermo({**s3, "spese_mediche_dette": 0}, {"fogli": [{"nome": p * 50_000, "righe": [[p * 5_000, 3]] * 300}]}), M.totale_in_fondo(s3, {"fogli": [{"nome": p, "righe": [[p * 5_000, 3]] * 300}]})
ver(time.process_time() - t0 < 16, "testi enormi", time.process_time() - t0)
# ---- dette in un altro modo (2/1/2027)
for q_, si_ in (('devo portare al caf le spese dei dottori, me le sistemi?', 1), ('metti insieme per il 730 le ricevute dal dentista', 1), ('somma gli scontrini in farmacia per la dichiarazione dei redditi', 1), ('quanto costa una visita medica?', 0), ('prenotami una visita dal medico', 0), ("fammi l'elenco delle spese di casa", 0)):
    ver(bool(M.vuole(q_)) is bool(si_), f"{'parte' if si_ else 'non e per lui'}: {q_}")
fine()
