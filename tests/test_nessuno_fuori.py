"""Finito il lavoro, manca qualcuno? (nessuno_fuori.py, 26/12/2026): i moduli letti finiscono tutti da qualche parte, e il documento che l'utente ha chiesto per nome esiste davvero."""
import sys

src = open(__file__.replace("test_nessuno_fuori.py", "test_file_intere.py"), encoding="utf-8").read().split("# ---- 1. i nomi dei canti")[0]
exec(compile(src, "test_file_intere.py", "exec"))   # l'AI finta e la casa finta: jack(), guarda(), cambia(), nomi()
import datetime  # noqa: E402

import openpyxl  # noqa: E402

from app import nessuno_fuori as N  # noqa: E402

SOCI = ("Nei Documenti c'è la cartella Escursionisti e lì dentro, in Iscrizioni, ci sono i moduli di chi si è iscritto per il 2027. Aggiungi quelle persone al foglio soci.xlsx, che sta lì accanto, dando a ognuna il numero di tessera "
        "che viene dopo. Chi nel foglio c'è già lascialo com'è. Se in un modulo manca il telefono o la data di nascita quella persona non aggiungerla: segnamela in un elenco a parte, chiamalo «da richiamare», "
        "con scritto che cosa manca.")
GIA = [(31, "Amadei Franco", (1956, 2, 14), "333 5550301"), (40, "Longo Fabio", (1977, 8, 5), "333 5550308"), (44, "Riva Lucia", (1972, 7, 19), "333 5550311"), (45, "Serra Nino", (1953, 5, 2), "333 5550312")]
MODULI = [("Testa", "Bruno", (1988, 5, 12), "333 5550341"), ("Longo", "Fabio", (1977, 8, 5), "333 5550399"), ("Haddad", "Samira", (1995, 1, 30), "333 5550342"), ("Marini", "Carla", (1969, 9, 23), None),
          ("De Luca", "Pietro", (1979, 11, 8), "333 5550344"), ("Riva", "Lucia", (1972, 7, 19), "333 5550311"), ("Galli", "Oreste", None, "333 5550346"), ("Neri", "Agata", (1966, 7, 25), "333 5550347")]
def prepara():
    pulita()
    d = DOC / "Escursionisti"; (d / "Iscrizioni").mkdir(parents=True)
    w = openpyxl.Workbook(); s = w.active; s.title = "Soci"; s.append(["Tessera", "Cognome e nome", "Data di nascita", "Telefono"])
    for t, n, g, c in GIA: s.append([t, n, datetime.date(*g), c])
    w.save(d / "soci.xlsx")
    for i, (c, n, g, t) in enumerate(MODULI, 1):
        (d / "Iscrizioni" / f"modulo {i}.txt").write_text(f"GRUPPO ESCURSIONISTI VERDOLINI\nModulo di iscrizione per il 2027\n\nCognome: {c}\nNome: {n}\nData di nascita: {f'{g[2]:02d}/{g[1]:02d}/{g[0]}' if g else '..../..../........'}\nTelefono: {t or '....................'}\nQuota di 25,00 euro: versata\nFirma: {n} {c}\n", encoding="utf-8")
    return d


RIGA = lambda c, n, g, t: {"Cognome e nome": f"{c} {n}", "Tessera": "46", "Data di nascita": g, "Telefono": t}  # noqa: E731
LEGGE = [[guarda(azione="leggi", cartella="Documenti/Escursionisti", file=["soci.xlsx"])], [guarda(azione="elenca", cartella="Documenti/Escursionisti/Iscrizioni")],
         [guarda(azione="leggi", cartella="Documenti/Escursionisti/Iscrizioni", file=[f"modulo {i}.txt" for i in range(1, 9)])]]
compila = lambda *righe: ("pc_foglio", {"file": "Documenti/Escursionisti/soci.xlsx", "che": "compila", "righe": list(righe), "solo_vuote": True})  # noqa: E731
TRE = compila(RIGA("Testa", "Bruno", "12/05/1988", "333 5550341"), RIGA("De Luca", "Pietro", "08/11/1979", "333 5550344"), RIGA("Neri", "Agata", "25/07/1966", "333 5550347"))
FINITO = 'Tutte le persone dai moduli 2027 sono state elaborate. Chi mancava dati (Marini Carla, Galli Oreste) è stato segnalato nell\'elenco "da richiamare". Non manca nulla.'
soci = lambda d: [x[1].value for x in openpyxl.load_workbook(d / "soci.xlsx").active.iter_rows(min_row=6)]  # noqa: E731
note = lambda v: [str(m.get("content")) for m in v[-1] if str(m.get("content")).startswith("(Controllo automatico di Jack")]  # noqa: E731

# ---- quella dell'AI vera: tre persone nel foglio, la quarta dimenticata, l'elenco mai scritto
d = prepara()
r, v = jack(SOCI, *LEGGE, [TRE], FINITO, [compila(RIGA("Haddad", "Samira", "30/01/1995", "333 5550342")), cambia(azione="scrivi", file=["Documenti/Escursionisti/da richiamare.txt"], testo="Marini Carla: manca il telefono\nGalli Oreste: manca la data di nascita")],
            "Ho aggiunto Testa, De Luca, Neri e Haddad; Marini e Galli sono in «da richiamare».")
n = "\n".join(note(v))
ver("«da richiamare»" in n and "Documenti/Escursionisti/da richiamare.txt" in n, "l'elenco chiesto per nome non c'e': si dice, con la chiamata pronta e accanto al foglio", n)
ver(all(x in n for x in ("Haddad", "Marini", "Galli")) and not any(x in n for x in ("Longo", "Riva", "Testa", "Neri")), "chi non e' finito da nessuna parte: non chi nel foglio c'era gia', ne' chi ha appena messo", n)
ver(soci(d) == ["Testa Bruno", "De Luca Pietro", "Neri Agata", "Haddad Samira"] and (d / "da richiamare.txt").is_file(), "e alla fine ci sono tutti", (soci(d), nomi(d)))
ver(len(note(v)) == 1, "un controllo solo, non uno per ognuno", note(v))

# ---- fatto bene al primo colpo: zitto
d = prepara()
r, v = jack(SOCI, *LEGGE, [compila(*TRE[1]["righe"], RIGA("Haddad", "Samira", "30/01/1995", "333 5550342")), cambia(azione="scrivi", file=["Documenti/Escursionisti/da richiamare.txt"], testo="Marini Carla: manca il telefono\nGalli Oreste: manca la data di nascita")],
            "Ho aggiunto quattro persone e segnato le altre due in «da richiamare».")
ver(not note(v), "tutto a posto: nessun controllo", note(v))

# ---- le regole, una per una
st = lambda scritti=(), letti=None, **x: {"scritti_davvero": [{"testo": t, "detto": "PC1: Scritto in Documenti/Gita/x.txt", "file": f, "nuovo": n} for t, f, n in scritti], "documenti_letti": letti or {}, "letti_pc": [], **x}  # noqa: E731
MODULI_GITA = {f"Documenti/Gita/m{i}.txt": f"Modulo\nAlunno: {a}\nTelefono: {t}" for i, (a, t) in enumerate((("Bini Carlotta", "333 5550101"), ("Conti Ada", "333 5550102"), ("Greco Ivo", "333 5550103"), ("Sala Nico", "333 5550104")), 1)}
DUE = (("Bini Carlotta 333 5550101\nConti Ada 333 5550102", "gita", True),)
ver("Greco" in N.manca(st(DUE, MODULI_GITA), "Fatto.", "Riporta i moduli nel foglio gita.xlsx") and "Sala" in N.manca(st(DUE, MODULI_GITA), "Fatto.", "Riporta i moduli nel foglio gita.xlsx"), "due su quattro: gli altri due per nome")
ver(not N.manca(st(DUE, MODULI_GITA), "Greco Ivo e Sala Nico non li ho messi: manca la firma.", "Riporta i moduli nel foglio gita.xlsx"), "se nella risposta dice perche' non li ha messi va bene")
ver(not N.manca(st(DUE, MODULI_GITA), "Fatto.", "Riporta nel foglio gita.xlsx solo i moduli firmati"), "ne voleva solo alcuni: zitto")
ver(not N.manca(st((("Bini Carlotta 333 5550101", "gita", True),), MODULI_GITA), "Fatto.", "Aggiungi Bini Carlotta al foglio gita.xlsx, i moduli sono nella cartella Gita"), "ne ha nominato uno: vuole quello")
ver(not N.manca(st((("Ciao a tutti", "avviso", True),), MODULI_GITA), "Fatto.", "Metti i moduli nel foglio gita.xlsx"), "quello che ha scritto parla d'altro: non si sa, zitto")
ver(not N.manca(st((), MODULI_GITA), "Il telefono di Bini è 333 5550101.", "Che telefono ha Bini? I moduli sono nella cartella Gita"), "una domanda: niente da scrivere")
for chiesto, nome in (("Scrivimi i nomi in un file a parte, chiamalo da richiamare", "da richiamare"), ("Fammi un elenco e chiamalo «assenti dicembre»", "assenti dicembre"), ("Prepara una lettera e salvala col nome disdetta palestra", "disdetta palestra")):
    ver(f"«{nome}»" in N.manca(st((("altro", "altro", True),)), "Fatto.", chiesto), f"il documento chiesto per nome non c'e': {nome}", N.manca(st((("altro", "altro", True),)), "Fatto.", chiesto))
    ver(not N.manca(st((("x", nome, True),)), "Fatto.", chiesto), f"c'e': {nome}")
for chiesto in ("Crea una cartella nuova e chiamala Viaggio, e mettici i documenti", "Aggiungi una colonna al foglio e chiamala Pagato", "Chiamalo domani alle 5 per il documento"):
    ver(not N.manca(st((("x", "y", True),)), "Fatto.", chiesto), f"non e' un documento: {chiesto[:40]}", N.manca(st((("x", "y", True),)), "Fatto.", chiesto))
ver("2 documenti" in N.manca(st((("programma", "programma", True),)), "Fatto.", "Poi mi servono due documenti: uno col programma e uno coi pagamenti") and not N.manca(st((("a", "programma", True), ("b", "pagamenti", True))), "Fatto.", "Poi mi servono due documenti: uno col programma e uno coi pagamenti"),
    "ne ha chiesti due e ce n'e' uno")
ver(not N.manca(st((("a", "x", True),)), "Fatto.", "Mi servono due documenti che stanno nei Download: aprili"), "due documenti che ha gia' lui: niente da fare")
ver(not N.manca(st(), "Fatto.", "Riporta i moduli nel foglio") and not N.manca(st(DUE), None, "x") and not N.manca({}, "x", None), "senza niente in mano: zitto")

fine()
