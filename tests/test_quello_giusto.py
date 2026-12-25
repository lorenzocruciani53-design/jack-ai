"""La bici 12, non la 1 (app/quello_giusto.py, 25/12/2026). Tutto finto: niente rete, niente AI, niente schermo."""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import elenco_visto as V, fine_lavoro, quello_giusto as Q  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:900]}")


CHIESTO = "Bici 12, catena rotta: mettila in riparazione nel programma del noleggio."
RIGHE = ["1 | City uomo | grigia | Libera", "2 | City uomo | blu | Libera", "7 | Elettrica | rossa | Fuori", "12 | City donna | rossa | Libera", "13 | Bambino 20 | gialla | Libera"]


def tabella(righe, titolo="Ruote di Lago - Noleggio biciclette"):
    return f"Cliccato.\n\nAdesso, finestra «{titolo}» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: Numero | Modello | Colore | Stato)\n" + "\n".join(f"{i}. riga: {r}" for i, r in enumerate(righe, 1))


SCHEDA = ("Adesso, finestra «Manda in riparazione» (usa questi numeri con pc_clicca_elemento):\n1. menu a tendina: Bicicletta (si sceglie tra: 1 - City uomo, grigia, 2 - City uomo, blu, 3 - City donna, verde e altre 12) [cursore qui]\n"
          "2. pulsante: Open\n3. menu a tendina: Guasto (si sceglie tra: Gomma forata, Freni, Catena)\n4. campo di testo: Nota\n5. pulsante: Avanti\n6. pulsante: Annulla")
DOMANDA = "Adesso, finestra «Ruote di Lago» (usa questi numeri con pc_clicca_elemento):\n1. pulsante: Yes\n2. pulsante: No [cursore qui]\n3. testo: Mandare in riparazione la bici {} (City uomo, grigia)? Finché non torna in serviz"


def stato(testo, azione="schermo_elementi"):
    s = {"pc_id": "p1", "sul_pc": True}
    V.segna(s, "p1", azione, {}, {"ok": True, "testo": testo})
    return s


for detto, vale in ((CHIESTO, [("bici", "12")]), ("Chi ha la bici numero 7?", [("bici", "7")]), ("le camere 3, 4 e 5", [("camere", "3"), ("camere", "4"), ("camere", "5")]), ("alle 12 del 16 gennaio 2027", []), ("costa 12 euro", []),
                    ("per 3 persone", []), ("la fattura n. 118 e la 120", [("fattura", "118")]), ("Zimmer 14 bitte", [("zimmer", "14")]), ("invoice no. 118", [("invoice", "118")]), ("", []), (None, [])):
    ver(Q.numeri_detti(detto) == vale, f"«{str(detto)[:45]}»: {vale or 'nessun numero di qualcosa'}", Q.numeri_detti(detto))
ver(Q.stessa_cosa("bici", "bicicletta") and Q.stessa_cosa("camera", "camere") and not Q.stessa_cosa("bici", "biglietto") and not Q.stessa_cosa("cam", "camera"), "«bici» e' «bicicletta», «biglietto» no")

# ---- il menu a tendina
s = stato(SCHEDA)
s["tabelle_viste"] = {"x": {"prima": {}, "adesso": {"12": ("12", "City donna", "rossa", "Libera")}}}
A = ("pc_scrivi_testo", {"numero": 1, "nome": "Bicicletta", "testo": "1 - City uomo, grigia"})
no = Q.fermo(s, *A, CHIESTO)
ver(no.startswith("NON SCELTO") and "12" in no and "testo = «12»" in no and "City donna" in no, "nel menu si vedono solo le prime: la 1 non e' la 12, e si dice come averla", no)
ver(Q.fermo(s, *A, CHIESTO) == "", "se insiste passa")
ver(Q.fermo(stato(SCHEDA), "pc_scrivi_testo", {"numero": 1, "nome": "Bicicletta", "testo": "12 - City donna, rossa"}, CHIESTO) == "", "quella giusta si sceglie")
no = Q.fermo(stato(SCHEDA.replace("3 - City donna, verde", "12 - City donna, rossa")), *A, CHIESTO)
ver("«12 - City donna»" in no or "«12 - City donna, rossa»" in no, "se si vede, dice qual e'", no)
ver(Q.fermo(stato(SCHEDA), "pc_scrivi_testo", {"numero": 3, "nome": "Guasto", "testo": "Catena"}, CHIESTO) == "", "il guasto non c'entra col numero")
ver(Q.fermo(stato(SCHEDA), *A, "La bici 12 è rotta, dagliene un'altra") == "", "«un'altra»: un numero diverso e' quello che vuole")
ver(Q.fermo(stato(SCHEDA), *A, "metti in riparazione la bici grigia da uomo") == "", "se il numero non l'ha detto non si dice niente")
ver(Q.fermo(stato(SCHEDA), *A, "Bici 12", "Bici 12 in riparazione, e poi la 1") == "", "se la 1 sta nella richiesta intera va bene")

from app import pc_pagina as PP  # noqa: E402

BICI = [f"{i} - City uomo, {c}" for i, c in enumerate(("grigia", "blu", "verde", "nera"), 1)]
scritte = PP.si_sceglie(BICI, "", 60)
ver(scritte == " (si sceglie tra: «1 - City uomo, grigia», «2 - City uomo, blu» e altre 2)" and PP.voci_dette(scritte[18:-1]) == BICI[:2], "le voci con una virgola dentro restano intere", (scritte, PP.voci_dette(scritte[18:-1])))
ver(PP.voci_dette("1 - City uomo, grigia, 2 - City uomo, blu e altre 12") == BICI[:2] and PP.voci_dette("Latina, Terracina e altre 3") == ["Latina", "Terracina"] and PP.voci_dette("19:30, 20:00") == ["19:30", "20:00"] and PP.voci_dette("2, 3, 4") == ["2", "3", "4"],
    "anche come le scriveva il programma di prima", PP.voci_dette("1 - City uomo, grigia, 2 - City uomo, blu e altre 12"))
ver([PP.quanto_dire([{"o": ["a"]}] * n) for n in (1, 2, 4, 9)] == [800, 800, 420, 220] and len(PP.si_sceglie(BICI * 9, "", 800)) > 600, "con un menu solo si dicono quasi tutte le voci")
no = Q.nascosta(SCHEDA, CHIESTO)
ver("la 12 non si legge" in no and "testo = «12»" in no and "«Bicicletta»" in no and no in Q.segna(stato(SCHEDA), SCHEDA, CHIESTO), "la 12 non si legge: lo dice subito, prima che ne provi un'altra", no)
ver(Q.nascosta(SCHEDA, "Bici 3, catena rotta") == "" and Q.nascosta(SCHEDA, "metti la nota") == "" and Q.nascosta(None, CHIESTO) == "" and Q.nascosta(SCHEDA.replace(" e altre 12", ""), CHIESTO) == "", "se si legge, o non c'entra, niente")

# ---- la riga
s = stato(tabella(RIGHE))
no = Q.fermo(s, "pc_clicca_elemento", {"numero": 1, "nome": RIGHE[0]}, CHIESTO)
ver("quella e' la 1" in no and "riga 4" in no, "sta per scegliere la riga 1", no)
ver(Q.fermo(s, "pc_clicca_elemento", {"numero": 4, "nome": RIGHE[3]}, CHIESTO) == "", "la riga 12 si sceglie")
PRENOTATI = ["Grassi Elena | 3 | 08/01/2027", "Pace Dario | 6 | 18/01/2027", "Testa Bruno | 2 | 11/01/2027", "Orlando Rita | 5 | 12/01/2027"]
no = Q.fermo(stato(tabella(PRENOTATI)), "pc_clicca_elemento", {"numero": 2, "nome": PRENOTATI[1]}, "Alla signora Grassi serve anche la culla")
ver("«Grassi»" in no and "la riga 1" in no, "vuole la signora Grassi, e sta per scegliere Pace", no)
ver(Q.fermo(stato(tabella(PRENOTATI)), "pc_clicca_elemento", {"numero": 1, "nome": PRENOTATI[0]}, "Alla signora Grassi serve anche la culla") == "", "la sua riga va bene")
ver(Q.fermo(stato(tabella(PRENOTATI)), "pc_clicca_elemento", {"numero": 2, "nome": PRENOTATI[1]}, "Alla signora Grassi la culla", "Alla signora Grassi la culla, e Pace arriva dopo") == "", "Pace l'ha nominato in un'altra parte della richiesta")
ver(Q.fermo(stato(tabella(PRENOTATI)), "pc_clicca_elemento", {"numero": 2, "nome": PRENOTATI[1]}, "Segna il saldo a tutti") == "", "senza un nome si sceglie quello che si vuole")

# ---- la finestra che chiede conferma
s = stato(DOMANDA.format(1))
no = Q.fermo(s, "pc_clicca_elemento", {"numero": 1, "nome": "Yes"}, CHIESTO)
ver(no.startswith("NON PREMUTO") and "bici 1 " in no and "bici 12" in no and "«No»" in no, "«Mandare in riparazione la bici 1?»: non e' quella", no)
ver(Q.fermo(stato(DOMANDA.format(1)), "pc_clicca_elemento", {"numero": 2, "nome": "No"}, CHIESTO) == "", "«No» si preme")
ver(Q.fermo(stato(DOMANDA.format(12)), "pc_clicca_elemento", {"numero": 1, "nome": "Yes"}, CHIESTO) == "", "la bici 12: si'")
ver(Q.fermo(stato(DOMANDA.format(1)), "pc_clicca_elemento", {"numero": 1, "nome": "Yes"}, "Metti in riparazione quella grigia") == "", "se il numero non l'ha detto non si sa")
sito = stato("Browser di Jack, mano 1: «Hotel» (https://hotel-verdolini.test/riepilogo). Usa questi numeri:\n1. link: Home\n2. pulsante: Conferma\n3. pulsante: Indietro", "browser_elementi")
sito["letti_pc"] = ["Nella pagina si legge:\n· Riepilogo\n· Camera 6, dal 18 al 20 gennaio\n· Totale 140 €"]
no = Q.fermo(sito, "pc_browser_clicca", {"mano": 1, "numero": 2, "nome": "Conferma"}, "Prenota la camera 3 dal 18 al 20 gennaio")
ver("NON PREMUTO" in no and "«Indietro»" in no, "anche in un sito, nel riepilogo", no)
sito["letti_pc"] = ["Nella pagina si legge:\n· Camera 3\n· Camera 6\n· Camera 7"]
sito.pop("quello_giusto", None)
ver(Q.fermo(sito, "pc_browser_clicca", {"mano": 1, "numero": 2, "nome": "Conferma"}, "Prenota la camera 4") == "", "un elenco di camere non e' una conferma")

# ---- la riga cambiata
s = stato(tabella(RIGHE))
ver(Q.segna(s, tabella(RIGHE), CHIESTO) == "", "la prima volta non e' cambiato niente")
storta = ["1 | City uomo | grigia | In riparazione", *RIGHE[1:]]
no = Q.segna(s, tabella(storta), CHIESTO)
ver("ATTENZIONE" in no and "In riparazione" in no and "12 | City donna" in no and Q.segna(s, tabella(storta), CHIESTO) == "", "e' cambiata la 1: lo dice, una volta", no)
no = fine_lavoro._CONTROLLI["quella giusta"]({**s, "chiesto": CHIESTO}, "La bici 12 è in riparazione.")
ver("riga sbagliata" in no and "Rimetti la 1" in no, "e prima della risposta lo ricorda", no)
v = fine_lavoro.la_verita({**s, "chiesto": CHIESTO, "rimandato": {"quella giusta"}}, "La bici 12 è in riparazione.")
ver("Attenzione: ho cambiato la riga sbagliata" in v and "ancora «12 | City donna | rossa | Libera»" in v, "se resta cosi' l'utente lo sa", v)
giusta = [*RIGHE[:3], "12 | City donna | rossa | In riparazione", RIGHE[4]]
ver(Q.segna(s, tabella(giusta), CHIESTO) == "" and Q.rimasta(s, CHIESTO) == "" and Q.verita(s, CHIESTO) == "", "rimessa a posto la 1 e fatta la 12: tutto bene")
s = stato(tabella(RIGHE))
Q.segna(s, tabella(RIGHE), "Rimetti in servizio la bici 1, poi la bici 12")
ver(Q.segna(s, tabella(storta), "Rimetti in servizio la bici 1, poi la bici 12") == "", "la 1 l'aveva chiesta anche lei")
s = stato(tabella(RIGHE))
Q.segna(s, tabella(RIGHE), "La bici 12 è rotta: a Verdolini dagliene un'altra")
ver(Q.segna(s, tabella([*RIGHE[:4], "13 | Bambino 20 | gialla | Fuori"]), "La bici 12 è rotta: a Verdolini dagliene un'altra") == "", "«un'altra»: cambia la 13, e va bene")
ver(Q.segna({}, None, CHIESTO) == "" and Q.segna({}, "niente tabelle", CHIESTO) == "" and Q.fermo({}, "pc_clicca_elemento", {"nome": "x"}, CHIESTO) == "" and Q.fermo({}, "pc_clicca_elemento", None, None) == "", "dati strani: niente")

# ---- in quel campo c'e' gia' quello che ha detto lui
RITIRO = "Prenota il ritiro del divano per mercoledì 13 gennaio, al terzo piano senza ascensore. Il numero di casa è 0773 555 0110."


def modulo(*campi, rifiuta=True):
    s = {"pc_id": "p1", "sul_pc": True, **({"rifiutato": ("Prenota", "Il ritiro non può essere prenotato")} if rifiuta else {})}
    V.segna(s, "p1", "browser_apri", {"mano": 1}, {"ok": True, "testo": "Browser di Jack, mano 1: «Ritiro ingombranti» (https://comune.test/):\n" + "\n".join(f"{i}. {c}" for i, c in enumerate(campi, 1))})
    return s


GIORNO = "menu a tendina: Giorno del ritiro (contiene «mercoledì 13 gennaio») (si sceglie tra: lunedì 11 gennaio, mercoledì 13 gennaio, venerdì 15 gennaio)"
altro = {"mano": 1, "nome": "Giorno del ritiro", "testo": "lunedì 11 gennaio"}
r = Q.fermo(modulo(GIORNO), "pc_browser_scrivi", altro, RITIRO)
ver(r.startswith("NON CAMBIATO") and "13 gennaio" in r and "il motivo e' un altro" in r, "la pagina rifiuta: il giorno detto dall'utente non si cambia da soli", r)
ver(Q.fermo(modulo(GIORNO, rifiuta=False), "pc_browser_scrivi", altro, RITIRO) == "", "senza un rifiuto puo' essere un'altra riga: si scrive")
ver(Q.fermo(modulo(GIORNO), "pc_browser_scrivi", altro, RITIRO + " Se non c'è posto va bene anche un altro giorno.") == "", "«va bene anche un altro giorno»: puo' scegliere")
ver(Q.fermo(modulo(GIORNO), "pc_browser_scrivi", altro, RITIRO + " Anzi, lunedì 11 gennaio.") == "", "l'ha detto lui: si cambia")
TEL = "campo di testo: Telefono (contiene «0773 555 0110»)"
ver(Q.fermo(modulo(TEL), "pc_browser_scrivi", {"mano": 1, "nome": "Telefono", "testo": "07735550110", "sostituisci": True}, RITIRO) == "", "lo stesso numero senza spazi: si riscrive come lo vuole la pagina")
ver(Q.fermo(modulo(TEL), "pc_browser_scrivi", {"mano": 1, "nome": "Telefono", "testo": "0773 123456", "sostituisci": True}, RITIRO).startswith("NON CAMBIATO"), "un numero inventato al posto di quello suo: no")

# ---- nel giro vero
for f, dentro in (("ai_router.py", ("quello_giusto.fermo(stato, nome, argomenti", "quello_giusto.segna(stato, esito")), ("fine_lavoro.py", ("quello_giusto.rimasta(", "quello_giusto.verita("))):
    testo = (pathlib.Path(__file__).resolve().parent.parent / "app" / f).read_text(encoding="utf-8")
    ver(all(d in testo for d in dentro), f"e' collegato in {f}")
ver("quella giusta" in fine_lavoro._ANCHE_SE_CHIEDE, "vale anche se la risposta finisce con una domanda")

inizio = time.time()
for x in ("bici 12 " * 9000, "a" * 90000, "1 " * 40000, "12, " * 30000, "Grassi " * 9000, tabella([f"{i} | x | y" for i in range(3000)])):
    s = stato(tabella(RIGHE))
    Q.numeri_detti(x), Q.fermo(s, "pc_clicca_elemento", {"numero": 1, "nome": RIGHE[0]}, x), Q.segna(s, x, CHIESTO), Q.segna(s, tabella(storta), x)
ver(time.time() - inizio < 2.5, "testi enormi: in un attimo", round(time.time() - inizio, 2))

print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
