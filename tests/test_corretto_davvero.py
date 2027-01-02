"""«Ho corretto l'Excel», e non l'aveva toccato (app/corretto_davvero.py), 2/1/2027. Nomi inventati."""
import json
import time

from casa_finta import fine, ver

from app import corretto_davvero as K

CONTROLLO = {"role": "user", "content": "(Controllo automatico di Jack, non dell'utente) Di questi documenti non c'è niente in quello che hai scritto: «iscrizione.eml»."}


def storia(*pezzi) -> dict:
    """(nome, argomenti, esito) = una chiamata; una stringa = quello che dice Jack; un dizionario = un messaggio."""
    mm = [{"role": "user", "content": "Mi prepari un Excel nei Documenti con chi viene al corso?"}]
    for k, p in enumerate(pezzi):
        if isinstance(p, tuple):
            mm += [{"role": "assistant", "content": None, "tool_calls": [{"id": f"c{k}", "function": {"name": p[0], "arguments": json.dumps(p[1])}}]}, {"role": "tool", "tool_call_id": f"c{k}", "content": p[2]}]
        else:
            mm.append(p if isinstance(p, dict) else {"role": "assistant", "content": p})
    return {"messages": mm}


FATTO = ("crea_file", {"formato": "excel", "titolo": "Iscritti"}, "Foglio Excel creato: il pulsante per scaricarlo compare sotto la tua risposta.")
LETTO = ("pc_file_leggi", {"azione": "leggi", "file": "iscrizione.eml"}, "MAIL SALVATA\nDa: Bea Lanzi")
BOZZA = "Ho salvato «Iscritti.xlsx» nei Documenti, con dieci nomi."
for r in ("Il telefono c'era nella seconda mail. L'ho corretto nell'Excel: ora ha il 333 5550715.", "Ho letto di nuovo i documenti e ho sistemato l'Excel:\n- **Bea Lanzi** è stata aggiunta agli iscritti", "Ho corretto l'elenco: una fattura era doppia.",
          "L'ho rifatto per bene. L'elenco è pronto nei Documenti.", "Bea Lanzi è stata aggiunta al foglio «Iscritti».", "Ho aggiunto Bea Lanzi in **Iscritti.xlsx**.", "Il file è di nuovo nei Documenti: l'ho salvato di nuovo col nome Iscritti.xlsx."):
    n = K.manca(storia(FATTO, BOZZA, CONTROLLO), r)
    ver("il file non l'hai piu' toccato" in n and "rifallo adesso con lo stesso strumento" in n, f"non l'ha toccato: {r[:60]}", n)
    ver(K.manca(storia(FATTO, BOZZA, CONTROLLO, LETTO), r) != "", f"ha solo riletto: {r[:40]}")
    ver(K.manca(storia(FATTO, BOZZA, CONTROLLO, FATTO), r) == "", f"l'ha rifatto davvero: {r[:40]}")
R = "Ho corretto l'Excel: ora c'è anche Bea."
for nome, s, r in (("nessun controllo", storia(FATTO, BOZZA), R), ("lo diceva già prima", storia(FATTO, "Ho corretto l'Excel: 12 al posto di 10.", CONTROLLO), R), ("non ha mai scritto niente", storia(LETTO, BOZZA, CONTROLLO), R),
                   ("corregge la risposta", storia(FATTO, BOZZA, CONTROLLO), "Ho corretto la risposta qui sopra: vengono in dieci, e il file è nei Documenti."), ("non l'ha corretto", storia(FATTO, BOZZA, CONTROLLO), "Nel foglio non ho cambiato niente: era già giusto."),
                   ("racconta e basta", storia(FATTO, BOZZA, CONTROLLO), "Il file è nei Documenti. Bea Lanzi è in lista d'attesa."), ("con pc_foglio", storia(FATTO, BOZZA, CONTROLLO, ("pc_foglio", {"che": "aggiungi"}, "PC1: Aggiunta 1 riga")), R),
                   ("con un clic", storia(FATTO, BOZZA, CONTROLLO, ("pc_clicca_elemento", {"nome": "Salva"}, "Fatto")), R), ("vuota", storia(FATTO, BOZZA, CONTROLLO), None), ("senza storia", {}, R)):
    ver(K.manca(s, r) == "", f"niente da dire: {nome}", K.manca(s, r))
ver(K.manca(storia(FATTO, BOZZA, CONTROLLO, ("pc_foglio", {"che": "aggiungi"}, "Errore: non trovo il foglio")), R) != "", "ci ha provato e non è riuscito")
ver(K.manca(storia(FATTO, BOZZA, CONTROLLO, ("pc_foglio", {"che": "leggi"}, "Nome | Bea")), R) != "", "ha solo letto il foglio")
ver("con una chiamata vera" in K.manca(storia(("pc_foglio", {"che": "aggiungi"}, "PC1: Aggiunta 1 riga"), "Ho segnato Bea.", CONTROLLO), "Ho corretto il foglio: adesso sono 39 euro."), "un foglio suo, non creato da Jack")
s = storia(FATTO, BOZZA, CONTROLLO)
ver([bool(K.manca(s, R)) for _ in range(4)] == [True, True, False, False], "due volte al massimo")
t0 = time.time()
for pezzo in ("ho ", "ho corretto ", "l'ho rifatto ", "è stata ", "excel ", "a", " ", "ho x y ", "*", "file."):
    K.manca(storia(FATTO, BOZZA, CONTROLLO), pezzo * 40_000)
ver(time.time() - t0 < 6, "testi enormi", time.time() - t0)# ---- chi ha riletto, 2/1/2027: «ho aggiunto il latte» racconta quello che ha appena fatto, e a dirgli di rifarlo il latte finiva due volte nel foglio
for passo_, prima_, dopo_ in ((("pc_foglio", {"che": "aggiungi"}, "PC1: Aggiunta 1 riga"), "Ho segnato il latte.", "Ho aggiunto il latte al foglio spese: in tutto 7 euro."), (("pc_file_cambia", {"azione": "sposta"}, "PC1: Spostati 12 file"), "Ho messo le fatture nella cartella.", "Ho spostato 12 file in Fatture."),
                              (("pc_file_cambia", {"azione": "cambia_testo"}, "PC1: Cambiato 1 volta"), "Nella lettera adesso c'è il 3 marzo.", "Ho cambiato la data nel documento."), (("pc_foglio", {"che": "togli"}, "PC1: Tolta 1 riga"), "La riga del pane non c'è più.", "Ho tolto la riga del pane dal foglio.")):
    ver(K.manca(storia(passo_, prima_, CONTROLLO), dopo_) == "", f"racconta: {dopo_}", K.manca(storia(passo_, prima_, CONTROLLO), dopo_))
ver(K.manca(storia(("pc_foglio", {"che": "aggiungi"}, "PC1: Aggiunta 1 riga"), "Ho segnato il latte, 2 euro.", CONTROLLO), "Ho corretto il foglio: il latte adesso è a 3 euro.") != "", "«ho corretto il foglio» invece va fatto")

# ---- il secondo che ha riletto, 2/1/2027: quello che racconta sta davvero in quello che ha scritto, o non si puo' sapere
LATTE = ("pc_foglio", {"che": "scrivi", "quale": "sella", "colonna": "Prezzo", "valore": "30"}, "PC1: Scritta 1 casella")
SPESE = ("crea_file", {"formato": "excel", "titolo": "Spese", "fogli": [{"righe": [["Ada", 12.5], ["Renzo", 30]]}]}, "Foglio Excel creato: il pulsante compare sotto.")
for passo_, dopo_, si in ((LATTE, "Ho corretto il prezzo nel foglio: era 20, adesso è 30.", False), (LATTE, "Ho sistemato il foglio come volevi: il prezzo della sella adesso è 30 euro.", False), (LATTE, "Ho corretto il prezzo nel foglio: adesso è 35 euro.", True),
                          (("pc_file_cambia", {"azione": "scrivi", "file": "lettera.docx"}, "PC1: Scritto"), "Ho riscritto la lettera nel documento «lettera.docx», più corta.", False),
                          (SPESE, "Ho creato il foglio con le spese e ho aggiunto una colonna col totale.", False), (SPESE, "Nel foglio ho tolto i doppioni, come mi hai chiesto: restano 12 righe.", False), (SPESE, "Il foglio è pronto: ho spostato le date vecchie in fondo e ho aggiunto i totali.", False),
                          (SPESE, "Ho aggiunto Renzo al foglio, con 30 euro.", False), (SPESE, "Mancava Bea: l'ho inserita nel foglio.", True), (SPESE, "Ho corretto il totale nel foglio: sono 312 euro.", True), (SPESE, "Ho corretto il foglio.", True),
                          (SPESE, "Dal foglio ho tolto Renzo, che non c'entrava.", True), (SPESE, "Dal foglio ho tolto Bea, che non c'entrava.", False), (SPESE, "Non ho corretto niente nel file: era giusto.", False)):
    n = K.manca(storia(passo_, "Fatto, ecco qui.", CONTROLLO), dopo_)
    ver(bool(n) == si, f"{'non l\'ha fatto' if si else 'vero, o non si sa'}: {dopo_[:70]}", n)

fine()
