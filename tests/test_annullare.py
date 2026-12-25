"""L'AI aveva aggiunto sei righe a un foglio; poi una crea_cartella senza nome non e' riuscita, ha chiamato «annulla» per togliere «l'errore», e ha disfatto le sei righe (app/annullare.py, 25/12/2026)."""
from casa_finta import DOC, SC, fine, leggi, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

import openpyxl

from app import annullare as A, controllo_finale as C, fine_lavoro, pronti_file, verita


def foglio(p, righe):
    w = openpyxl.Workbook()
    for r in righe:
        w.active.append(r)
    w.save(p)


def quante(p):
    return openpyxl.load_workbook(p).active.max_row


CHIESTO = "Sul desktop c'è spese.xlsx: aggiungi le due spese di ieri, pane 3,20 e benzina 40. Poi fammi una cartella per gli scontrini nei Documenti."
pulita()
foglio(SC / "spese.xlsx", [["Data", "Cosa", "Importo"], ["23/12/2026", "Latte", 1.8]])
s = stato(CHIESTO)
usa(s, "pc_foglio", che="guarda", file=["Desktop/spese.xlsx"])
r = usa(s, "pc_foglio", che="aggiungi", file=["Desktop/spese.xlsx"], righe=[{"Data": "24/12/2026", "Cosa": "Pane", "Importo": "3,20"}, {"Data": "24/12/2026", "Cosa": "Benzina", "Importo": "40"}])
ver(quante(SC / "spese.xlsx") == 4, "le due righe ci sono", r)
no = usa(s, azione="crea_cartella")
ver(no.startswith("Errore") or "NON" in no, "una crea_cartella senza nome non riesce", no)
r = usa(s, azione="annulla", spiegazione="annullo l'errore del tentativo di crea_cartella")
ver(quante(SC / "spese.xlsx") == 4 and r.startswith("NON FATTO: non c'e' niente da annullare") and "crea_cartella" in r and "spese.xlsx" in r, "«annulla» non disfa le righe buone, e dice qual e' l'ultima cosa fatta davvero", r)
ver(usa(s, azione="annulla").startswith("NON FATTO") and quante(SC / "spese.xlsx") == 4, "nemmeno la seconda volta")
ver(any(C._ha_cambiato(*f) for f in s["fatti_pc"]) and "foglio" in s["fatto_ai_file"], "e le righe contano ancora come fatte", s["fatti_pc"])
r = usa(s, azione="crea_cartella", **{"in": "Documenti/Scontrini"})
ver((DOC / "Scontrini").is_dir(), "la cartella giusta si fa", r)

# ---- ci ripensa dopo una cosa riuscita: si disfa quella, e non conta piu'
pulita()
(SC / "gita.txt").write_text("Anna\nMarco\n", encoding="utf-8")
s = stato("Metti gita.txt nella cartella Scuola dei Documenti")
r = usa(s, azione="sposta", file=["Desktop/gita.txt"], **{"in": "Documenti/Lavoro"})
ver((DOC / "Lavoro" / "gita.txt").exists() and s["messi_in"] and any("gita.txt" in x["testo"] for x in s["ricevute"]) and any(C._ha_cambiato(*f) for f in s["fatti_pc"]), "spostato (nel posto sbagliato)", (r, s["ricevute"]))
r = usa(s, azione="annulla", spiegazione="cartella sbagliata")
ver((SC / "gita.txt").exists() and "Niente di fatto" in r and "Tornato com'era" in r and "rifalla" in r, "ci ripensa: torna com'era, e l'AI sa che adesso non e' fatto", r)
ver(not any(C._ha_cambiato(*f) for f in s["fatti_pc"]) and not s.get("messi_in") and not s["ricevute"] and not ({"sposta", "annulla"} & s["fatto_ai_file"]), "e quella cosa non conta piu' come fatta", (s["fatti_pc"], s.get("messi_in"), s["ricevute"], s["fatto_ai_file"]))
ver(not verita._ha_fatto_azioni(s) if s["quaderno"].passi else True, "nemmeno per il quaderno", s["quaderno"].passi)
ver(any(ok is False for ok, _t in s["file_provati"]) and s["file_provati"][-1][0] is False, "e i file risultano com'erano", s["file_provati"])
ver(C.serve(s, "Ho spostato gita.txt nella cartella Scuola.") is False and C.confermato(s) == "", "niente da confermare", C.confermato(s))
r = usa(s, azione="annulla")
ver(r.startswith("NON FATTO") and (SC / "gita.txt").exists(), "un altro «annulla» andrebbe su un lavoro di prima: no", r)
r = usa(s, azione="sposta", file=["Desktop/gita.txt"], **{"in": "Documenti/Scuola"})
ver((DOC / "Scuola" / "gita.txt").exists() and any(C._ha_cambiato(*f) for f in s["fatti_pc"]), "rifatta giusta conta", r)

# ---- due cose fatte, se ne disfa una: l'altra resta fatta
pulita()
for n in ("a.txt", "b.txt"):
    (SC / n).write_text("x", encoding="utf-8")
s = stato("Metti a.txt e b.txt nella cartella Lettere dei Documenti")
usa(s, azione="sposta", file=["Desktop/a.txt"], **{"in": "Documenti/Lettere"})
usa(s, azione="sposta", file=["Desktop/b.txt"], **{"in": "Documenti/Letere"})
usa(s, azione="annulla")
ver((SC / "b.txt").exists() and (DOC / "Lettere" / "a.txt").exists() and "sposta" in s["fatto_ai_file"] and sum(C._ha_cambiato(*f) for f in s["fatti_pc"]) == 1 and len(s["messi_in"]) == 1 and len(s["ricevute"]) == 1, "resta fatta solo la prima", (s["fatti_pc"], s["messi_in"], s["ricevute"]))

# ---- l'ha chiesto lui: si annulla, e quello e' il lavoro
for chiesto in ("Rimettili com'erano", "Annulla", "no, torna indietro", "Undo that please", "Put them back where they were", "Rimetti a posto i file, come prima", "Hai sbagliato cartella, non dovevi spostarli", "Mach das rückgängig"):
    pulita()
    (SC / "gita.txt").write_text("Anna\n", encoding="utf-8")
    prima = stato("Metti gita.txt nei Documenti")
    usa(prima, azione="sposta", file=["Desktop/gita.txt"], **{"in": "Documenti"})
    s = stato(chiesto, [{"role": "user", "content": "Metti gita.txt nei Documenti"}, {"role": "assistant", "content": "Fatto."}])
    r = usa(s, azione="annulla")
    ver((SC / "gita.txt").exists() and not r.startswith("NON FATTO"), f"«{chiesto}»: si torna indietro", r)
r = r if (SC / "gita.txt").exists() else ""
pulita()
(SC / "gita.txt").write_text("Anna\n", encoding="utf-8")
usa(stato("Metti gita.txt nei Documenti"), azione="sposta", file=["Desktop/gita.txt"], **{"in": "Documenti"})
s = stato("Rimettili com'erano")
r = usa(s, azione="annulla")
ver("Tornato com'era" in r and "Niente di fatto" not in r and any(C._ha_cambiato(*f) for f in s["fatti_pc"]) and any("com'erano" in x["testo"] for x in s["ricevute"]) and "annulla" in s["fatto_ai_file"], "chiesto da lui, «annulla» e' il lavoro fatto", (r, s["fatti_pc"], s["ricevute"]))
pulita()
(SC / "gita.txt").write_text("Anna\n", encoding="utf-8")
usa(stato("Metti gita.txt nei Documenti"), azione="sposta", file=["Desktop/gita.txt"], **{"in": "Documenti"})
s = stato("Adesso crea una cartella Foto sul desktop")
r = usa(s, azione="annulla")
ver(r.startswith("NON FATTO") and (DOC / "gita.txt").exists() and "non ha chiesto" in r, "un'altra richiesta: il lavoro di prima non si tocca", r)

# ---- a meta' di un lavoro a tappe: la tappa di prima resta fatta
s = stato("Metti gita.txt nei Documenti, poi crea sul desktop la cartella Foto")
s.update(richiesta_intera=s["chiesto"], fatti_prima=[("pc_file_cambia", '{"azione": "sposta", "file": ["Desktop/gita.txt"], "in": "Documenti"}', "PC1: Spostati in Documenti 1 file: «gita.txt».")])
r = usa(s, azione="annulla")
ver(r.startswith("NON FATTO") and "gita.txt" in r and (DOC / "gita.txt").exists(), "nemmeno quello della tappa di prima", r)
s = stato("Metti gita.txt nei Documenti, poi ho cambiato idea: rimettila com'era")
s.update(richiesta_intera=s["chiesto"], fatti_prima=[("pc_file_cambia", '{"azione": "crea_cartella", "in": "Desktop/Foto"}', "PC1: Creata Desktop/Foto."), ("pc_file_cambia", '{"azione": "sposta", "file": ["Desktop/gita.txt"], "in": "Documenti"}', "PC1: Spostati in Documenti 1 file: «gita.txt».")])
r = usa(s, azione="annulla")
ver((SC / "gita.txt").exists() and [f[1] for f in s["fatti_prima"]] == ['{"azione": "crea_cartella", "in": "Desktop/Foto"}'], "se l'ha chiesto lui si', e quella della tappa di prima non conta piu'", (r, s["fatti_prima"]))

# ---- un cambio di parole al contrario lo decide l'app: resta il testo di sempre
pulita()
(SC / "nota.txt").write_text("Saldo: 100 euro\n", encoding="utf-8")
s = stato("In nota.txt cambia 100 euro in 120 euro")
usa(s, azione="cambia_testo", file=["Desktop/nota.txt"], cerca="100 euro", testo="120 euro")
r = usa(s, azione="cambia_testo", file=["Desktop/nota.txt"], cerca="120 euro", testo="100 euro")
ver((SC / "nota.txt").read_text("utf-8") == "Saldo: 100 euro\n" and "Era il contrario" in r and not s.get("parole_cambiate"), "il contrario dell'ultimo cambio torna com'era, e non conta piu'", (r, s.get("parole_cambiate")))

for frase, si in (("Riporta nel foglio le ore di tutti", False), ("Ho annullato il viaggio: segna i soldi persi", False), ("Annulla l'ultima modifica", True), ("Rimetti i nomi com'erano", True), ("Riporta i file dov'erano", True), ("Prima crea la cartella, poi sposta i file", False), ("Take it back to how it was", True),
                  ("Write down the refund", False)):
    ver(bool(A._INDIETRO.search(frase)) is si, f"{'torna indietro' if si else 'non chiede di annullare'}: «{frase}»")
# ---- «annulla» detto in un altro modo: e' chiesto, e si fa
pulita()
(SC / "gita.txt").write_text("Anna\n", encoding="utf-8")
usa(stato("Metti gita.txt nei Documenti"), azione="sposta", file=["Desktop/gita.txt"], **{"in": "Documenti"})
r = usa(stato("Togli l'ultima modifica"), azione="annulla")
ver((SC / "gita.txt").exists() and not (DOC / "gita.txt").exists(), "«togli l'ultima modifica» annulla la richiesta di prima", r)
FALLITA = [("pc_file_cambia", '{"azione": "crea_cartella"}', "PC1: Errore: manca il nome della cartella.")]
for frase in ("Cancella l'ultima modifica che hai fatto", "Elimina quello che hai appena scritto", "Cancella le ultime modifiche", "Torna alla versione precedente del file", "Remove the last change", "Take out what you just wrote", "Ctrl+Z",
              "Anulează ultima modificare", "Cofnij ostatnią zmianę", "Отмени последнее изменение", "撤销刚才的修改", "Maak de laatste wijziging ongedaan"):
    ver(not A.a_sproposito({**stato(frase)}, "annulla") and not A.a_sproposito({**stato(frase), "fatti_pc": list(FALLITA)}, "annulla"), f"chiesto: «{frase}»")
for frase in ("Ho cambiato idea, lascia stare quei nomi", "Ripensandoci stavano meglio divisi", "I changed my mind about the names"):
    ver(not A.a_sproposito({**stato(frase)}, "annulla"), f"ci ripensa: «{frase}»")
for frase in ("Ordina i file per data di ultima modifica", "Cancella l'ultima riga del foglio e crea la cartella Ricevute", "Togli dall'elenco le righe che ho aggiunto ieri", "Add the two expenses and create a folder"):
    ver(A.a_sproposito({**stato(frase), "fatti_pc": list(FALLITA)}, "annulla").startswith("NON FATTO"), f"non chiede di annullare: «{frase}»")
for storto in ({}, {"testo": None}, {"testo": "Tornato com'era: x", "quanti": "1"}):
    ver(isinstance(A.disfatto({"fatti_pc": []}, "annulla", {}, storto), str), f"dati storti: {storto}")
fine()
