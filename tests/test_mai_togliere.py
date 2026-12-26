"""«La signora Grassi si ferma tre notti, non due»: l'AI ha eliminato la prenotazione e l'ha rifatta da capo (26/12/2026, app/mai_togliere.py). Programma, PC e AI finti: niente rete.

    python tests/test_mai_togliere.py
"""
import sys
import time

from locanda_finta import GRASSI, PRENOTATI, TITOLO, jack, letto
from app import elenco_visto, mai_togliere as M, quello_che_ha_gia as Q  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:1500]}", flush=True)


# ---- chi parla di togliere, e chi no
for detto in ("Togli la Grassi dall'elenco", "La signora Grassi non viene più", "Disdici la prenotazione di Riva", "Annulla la prenotazione di Riva", "Bassi ha disdetto", "Marini non è più socio, sistema il registro", "Svuota il carrello", "Tieni solo le prime tre righe",
              "Nel registro ci sono due righe doppie, lasciane una", "Leva Conti dalla lista", "Libera la camera 3", "Fai pulizia nel calendario", "Quel prodotto non lo vendiamo più", "Sposta Rosa dai Verdi ai Gialli", "Sostituisci Bassi con Verdolini nella lista",
              "Cancel Smith's booking", "Smith is no longer a member", "Smith isn't coming any more", "Storniere die Reservierung", "Schmidt kommt nicht mehr", "Annule le rendez-vous", "Elle ne vient plus", "Cancela la cita", "Ya no viene", "Exclui a reserva", "Ele não vem mais"):
    ver(M.vuole_togliere(detto), f"parla di togliere: «{detto[:70]}»")
for detto in (GRASSI, "Segna che Conti ha pagato la quota di dicembre", "Sposta la visita di Luna dal 28 al 29 dicembre", "Correggi il cognome: è Verdolini, non Verdoni", "La consegna non è più il 15 gennaio ma il 30", "Non mi ricordo più a chi ho prestato il trapano, guarda nel registro",
              "Segna restituito l'ombrello verde", "Fabbri ha venduto la Golf, segna le gomme consegnate", "Prenota il ritiro dei libri alla sede centrale", "Fai doppio clic sulla riga di Bassi", "I dati li ho buttati giù negli appunti, mettili nella scheda",
              "Fammi un cartello da attaccare al cancello", "La cartella Erasmus non la toccare", "Change Smith's booking to three nights", "Schmidt bleibt drei Nächte, ändere die Buchung", "Madame Dupont reste trois nuits, corrige sa réservation"):
    ver(not M.vuole_togliere(detto), f"e qui no: «{detto[:70]}»", M._NE_PARLA.search(detto.lower()))

# ---- il giro vero: sceglie la riga, «Elimina», «Yes», e la rifa' da capo
GIUSTI = [("pc_passi", {"dove": "schermo", "passi": [{"fai": "scrivi", "nome": "Notti", "testo": "3"}, {"fai": "clicca", "nome": "Culla in camera"}, {"fai": "clicca", "nome": "Salva"}]})]
RIFA = [("pc_passi", {"dove": "schermo", "passi": [{"fai": "clicca", "nome": PRENOTATI[3], "numero": 4}, {"fai": "clicca", "nome": "Elimina", "numero": 9}, {"fai": "clicca", "nome": "Nuova prenotazione", "numero": 7}, {"fai": "scrivi", "nome": "Nome", "testo": "Grassi Elena"},
                                                 {"fai": "scrivi", "nome": "Notti", "testo": "3"}, {"fai": "clicca", "nome": "Culla in camera"}, {"fai": "clicca", "nome": "Salva"}]})]
r, v, p = jack(GRASSI, RIFA, GIUSTI, "Fatto: Grassi Elena si ferma 3 notti, con la culla.")
ver("Elimina" not in p.gesti and len(p.righe) == 6 and p.righe[3].startswith("Grassi Elena | 3 | 08/01/2027 | 3 | 2 | Sì | Sì") and "preferisce il piano" in p.righe[3], "non elimina: apre la sua e la cambia, col resto com'era", (p.righe, p.gesti, r["reply"]))
ver("NON PREMUTO: «Elimina» toglie «Grassi Elena | 3" in letto(v) and "Ho aperto io la sua" in letto(v), "all'AI: perché no, e la scheda già aperta", letto(v)[:1500])
r, v, p = jack(GRASSI, [("pc_clicca_elemento", {"numero": 4})], *[[("pc_clicca_elemento", {"numero": 9, "nome": "Elimina"})]] * 4, "Ho corretto la prenotazione.", apre="")
ver("Elimina" not in p.gesti and p.righe == PRENOTATI, "anche se insiste quattro volte, e senza un pulsante che la apre", (p.gesti, p.righe))
r, v, p = jack("Nel programma della locanda togli la prenotazione della signora Grassi", [("pc_passi", {"dove": "schermo", "passi": [{"fai": "clicca", "nome": PRENOTATI[3], "numero": 4}, {"fai": "clicca", "nome": "Elimina", "numero": 9}]})], [("pc_clicca_elemento", {"numero": 1, "nome": "Yes"})], "Fatto: la prenotazione di Grassi Elena non c'è più.")
ver(len(p.righe) == 5 and not any("Grassi Elena" in x for x in p.righe), "se l'ha chiesto, la toglie", (p.righe, p.gesti, r["reply"]))
PROPOSTO = [{"role": "user", "content": GRASSI}, {"role": "assistant", "content": "La scheda non si può cambiare: dovrei eliminare la prenotazione e rifarla. Vuoi che faccia così?"}]
r, v, p = jack("Sì, procedi", [("pc_clicca_elemento", {"numero": 4})], [("pc_clicca_elemento", {"numero": 9, "nome": "Elimina"})], [("pc_clicca_elemento", {"numero": 1, "nome": "Yes"})], "Fatto.", prima=PROPOSTO)
ver("Elimina" in p.gesti, "se gliel'ha proposto e lui ha detto di sì, può", (p.gesti, r["reply"]))

# ---- lo stesso pulsante con un altro nome
MODIFICA = [("pc_passi", {"dove": "schermo", "passi": [{"fai": "clicca", "nome": PRENOTATI[3], "numero": 4}, {"fai": "clicca", "nome": "Modifica prenotazione"}, {"fai": "scrivi", "nome": "Notti", "testo": "3"}, {"fai": "clicca", "nome": "Culla in camera"}, {"fai": "clicca", "nome": "Salva"}]})]
r, v, p = jack(GRASSI, MODIFICA, "Fatto: Grassi Elena si ferma 3 notti, con la culla.")
ver(p.righe[3].startswith("Grassi Elena | 3 | 08/01/2027 | 3 | 2 | Sì | Sì") and p.gesti[1] == "Apri la scheda" and "FATTI 5 GESTI SU 5" in letto(v) and len(v) == 2, "«Modifica prenotazione» qui è «Apri la scheda»: la fila di gesti va fino in fondo", (p.righe, p.gesti, letto(v)[-900:]))
r, v, p = jack(GRASSI, [("pc_clicca_elemento", {"numero": 4})], [("pc_clicca_elemento", {"nome": "Modifica prenotazione"})], "Ecco.")
ver("«Modifica prenotazione» qui si chiama «Apri la scheda»: ho premuto io quello" in letto(v) and p.gesti[1:] == ["Apri la scheda"], "un gesto alla volta: gli si dice come si chiama qui", (letto(v)[-900:], p.gesti))
r, v, p = jack(GRASSI, [("pc_elementi", {"cerca": "Modifica"})], "Ecco.")
ver("Qui si chiama «Apri la scheda», il numero 8" in letto(v) and "Camere" not in p.gesti, "«cerca Modifica»: gli si dice come si chiama, e non si apre un'altra linguetta", (letto(v)[-900:], p.gesti))


def davanti(testo, azione="schermo_elementi", **altro):
    s = {"pc_id": "p", "user_message": "x", "messages": [], **altro}
    elenco_visto.segna(s, "p", azione, {"mano": 1} if azione.startswith("browser") else {}, {"ok": True, "testo": testo})
    return s


TESSERE = "Adesso, finestra «Soci» (usa questi numeri con pc_clicca_elemento):\n1. voce di elenco: Riva Lucia | 204\n2. voce di elenco: Testa Bruno | 208\n3. pulsante: Modifica tessera\n4. pulsante: Aggiungi socio\n5. pulsante: Elimina\n6. pulsante: Rimuovi filtri"
for voluto, atteso in (("Modifica prezzo", 0), ("Cambia tessera", 3), ("Nuovo socio", 4), ("Nuova fattura", 0), ("Modifica tessera", 0), ("Salva", 0), ("", 0), (None, 0), ("x" * 500, 0)):
    ver(Q.si_chiama(davanti(TESSERE), "pc_clicca_elemento", {}, voluto)[0] == atteso, f"«{str(voluto)[:30]}» → {atteso or 'non si sa'}", Q.si_chiama(davanti(TESSERE), "pc_clicca_elemento", {}, voluto))

# ---- pagine, tasti, domande, e quello che non e' suo
CAMBIA = "Cambia il telefono di Riva: 333 5550102"
f = lambda testo, a, detto=CAMBIA, nome="pc_clicca_elemento", azione="schermo_elementi", **k: M.fermo(davanti(testo, azione, chiesto=detto, **k), nome, a, detto)  # noqa: E731
SCELTA = TESSERE.replace("Riva Lucia | 204", "Riva Lucia | 204 (scelta)")
ver(f(SCELTA, {"numero": 5, "nome": "Elimina"}).startswith("NON PREMUTO: «Elimina» toglie «Riva Lucia | 204»"), "un elenco di soci", f(SCELTA, {"numero": 5, "nome": "Elimina"}))
ver(f(SCELTA, {"numero": 6, "nome": "Rimuovi filtri"}) == "" and f(SCELTA, {"numero": 3, "nome": "Modifica tessera"}) == "", "«Rimuovi filtri» e «Modifica» si premono")
ver(f(SCELTA, {"tasti": "canc"}, nome="pc_premi_tasti").startswith("NON PREMUTO") and f(TESSERE, {"tasti": "canc"}, nome="pc_premi_tasti") == "" and f(SCELTA, {"tasti": "ctrl+c"}, nome="pc_premi_tasti") == "", "Canc su una riga scelta no; in una casella si'")
CHIEDE = "Adesso, finestra «Soci» (usa questi numeri con pc_clicca_elemento):\n1. pulsante: Sì [cursore qui]\n2. pulsante: No\n3. testo: Vuoi eliminare il socio Riva Lucia?"
ver("Premi «No», il numero 2" in f(CHIEDE, {"numero": 1, "nome": "Sì"}) and "Premi «No»" in f(CHIEDE, {"tasti": "invio"}, nome="pc_premi_tasti") and f(CHIEDE, {"numero": 2, "nome": "No"}) == "", "«Vuoi eliminare il socio?»: si preme «No»", f(CHIEDE, {"numero": 1, "nome": "Sì"}))
ver(f(CHIEDE.replace("eliminare il socio Riva Lucia", "salvare le modifiche"), {"numero": 1, "nome": "Sì"}) == "" and f(CHIEDE.replace("il socio Riva Lucia", "le modifiche"), {"numero": 1, "nome": "Sì"}) == "", "le altre domande non c'entrano")
CARRELLO = "Browser di Jack, mano 1: «Carrello» (https://negozio.test/carrello). Per cliccare usa pc_browser_clicca con mano, numero e nome:\n1. pulsante: Rimuovi (di: Zaino Verdolini 30 litri 45,00 euro)\n2. link: Elimina account\n3. pulsante: Vai alla cassa"
ZAINO = "Mettimi nel carrello la borraccia da un litro"
web = dict(nome="pc_browser_clicca", azione="browser_elementi", detto=ZAINO)
ver("Zaino Verdolini" in f(CARRELLO, {"mano": 1, "numero": 1, "nome": "Rimuovi"}, **web) and f(CARRELLO, {"mano": 1, "numero": 2, "nome": "Elimina account"}, **web).startswith("NON PREMUTO"), "nel carrello c'era già uno zaino suo: resta", f(CARRELLO, {"mano": 1, "numero": 1, "nome": "Rimuovi"}, **web))
messo = [("pc_browser_clicca", '{"nome": "Aggiungi al carrello"}', "Cliccato «Aggiungi al carrello». (CONTROLLO: comparsi «Carrello (1)».)")]
ver(f(CARRELLO, {"mano": 1, "numero": 1, "nome": "Rimuovi"}, fatti_pc=messo, **web) == "", "quello che ha messo Jack per sbaglio, Jack lo toglie")
CALCOLA = "Adesso, finestra «Calcolatrice» (usa questi numeri con pc_clicca_elemento):\n1. pulsante: Cancella\n2. pulsante: Uno\n3. voce di elenco: 3 + 4 = 7\n4. voce di elenco: 9 x 2 = 18"
ver(f(CALCOLA, {"numero": 1, "nome": "Cancella"}, detto="Fammi il conto con la calcolatrice") == "", "«Cancella» della calcolatrice si preme")
for a in (None, {}, {"nome": None}, {"numero": "x"}, {"nome": ["Elimina"]}, {"numero": 5, "testo": "x"}):
    ver(M.fermo(davanti(SCELTA), "pc_clicca_elemento", a, CAMBIA) == "", f"dati storti: {a}")
ver(M.fermo({}, "pc_clicca_elemento", {"nome": "Elimina"}, CAMBIA) == "" and M.fermo(davanti(SCELTA), "pc_clicca_elemento", {"numero": 5, "nome": "Elimina"}, None) == "" and M.fermo(davanti(SCELTA), "pc_clicca_elemento", {"numero": 5, "nome": "Elimina"}, "Zmień numer telefonu Riva") == "",
    "senza elenco, senza richiesta o in una lingua che qui non si riconosce: come sempre")
t0 = time.time()
for lungo in ("non " * 4000, "sposta la " * 3000, "a" * 40000, "elimina " * 5000, "« > " * 9000, "butta un " * 4000, "ne a " * 6000):
    M.vuole_togliere(lungo), M._TOGLIE.match(lungo), M._SOLO_IL_VERBO.match(lungo), Q._OGNI_COSA.match(lungo), Q._NON_C_E.match("Errore: «" + lungo)
ver(time.time() - t0 < 2, "svelta coi testi enormi", f"{time.time() - t0:.2f} s")

print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
