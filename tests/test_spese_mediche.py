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
t0 = time.time()
for p in ("ricevuta 1,00 ", "1.000", "Paziente: ", "1/1/", "spese ", "pagato il ", "Ab ", "1,0"):
    M.vuole(p * 50_000), M.leggi("a\nb\nricevuta 01/01/2026 1,00\n" + p * 50_000), M._esclusi(p * 50_000, {"Giada Galli"})
ver(time.time() - t0 < 8, "testi enormi", time.time() - t0)
fine()
