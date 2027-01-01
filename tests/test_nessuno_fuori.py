"""Finito il lavoro, manca qualcuno? (nessuno_fuori.py, 26/12/2026): i moduli letti finiscono tutti da qualche parte, e il documento che l'utente ha chiesto per nome esiste davvero."""
import sys

src = open(__file__.replace("test_nessuno_fuori.py", "test_file_intere.py"), encoding="utf-8").read().split("# ---- 1. i nomi dei canti")[0]
exec(compile(src, "test_file_intere.py", "exec"))   # l'AI finta e la casa finta: jack(), guarda(), cambia(), nomi()
import datetime  # noqa: E402
import json  # noqa: E402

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
passi = [json.loads(c["function"]["arguments"]) for m in v[-1] for c in m.get("tool_calls") or ()]
ver({"azione": "scrivi", "file": ["Documenti/Escursionisti/da richiamare.txt"], "testo": "Marini Carla: manca telefono\nGalli Oreste: manca data di nascita (telefono: 333 5550346)"} in passi,
    "l'elenco chiesto per nome non c'e': lo scrive l'app, accanto al foglio, con chi non ha messo tutto", passi)
ver("Haddad" in n and not any(x in n for x in ("Marini", "Galli", "Longo", "Riva", "Testa", "Neri")), "chi non e' finito da nessuna parte: non chi e' appena entrato nell'elenco, ne' chi nel foglio c'era gia', ne' chi ha appena messo", n)
ver(soci(d) == ["Testa Bruno", "De Luca Pietro", "Neri Agata", "Haddad Samira"] and (d / "da richiamare.txt").is_file(), "e alla fine ci sono tutti", (soci(d), nomi(d)))
ver(len(note(v)) == 1, "un controllo solo, non uno per ognuno", note(v))

# ---- fatto bene al primo colpo: zitto
d = prepara()
r, v = jack(SOCI, *LEGGE, [compila(*TRE[1]["righe"], RIGA("Haddad", "Samira", "30/01/1995", "333 5550342")), cambia(azione="scrivi", file=["Documenti/Escursionisti/da richiamare.txt"], testo="Marini Carla: manca il telefono\nGalli Oreste: manca la data di nascita")],
            "Ho aggiunto quattro persone e segnato le altre due in «da richiamare».")
ver(not note(v), "tutto a posto: nessun controllo", note(v))

# ---- l'AI insiste a raccontarlo e l'elenco non lo scrive: lo scrive l'app, coi moduli davanti (26/12/2026: «sono stati segnati in «da richiamare»», e il file non c'era)
d = prepara()
r, v = jack(SOCI, *LEGGE, [compila(*TRE[1]["righe"], RIGA("Haddad", "Samira", "30/01/1995", "333 5550342"))], FINITO, FINITO, FINITO)
testo = (d / "da richiamare.txt").read_text(encoding="utf-8") if (d / "da richiamare.txt").exists() else ""
ver(testo.strip().splitlines() == ["Marini Carla: manca telefono", "Galli Oreste: manca data di nascita (telefono: 333 5550346)"], "l'elenco lo scrive l'app: chi, che cosa manca e il telefono se c'e'", (testo, note(v)))
ver("Attenzione" not in r["reply"], "e la risposta adesso e' vera", r["reply"][-200:])
ver(N.verita(st_ := {"scritti_davvero": [], "documenti_letti": {}}, "Fatto.", SOCI) == "Attenzione: «da richiamare» non l'ho ancora scritto.", "se proprio non si puo', l'utente lo sa", N.verita(st_, "Fatto.", SOCI))
MODULI_VUOTI = {f"Documenti/Gita/m{i}.txt": f"Modulo\nAlunno: {a}\nTelefono: {t}\nClasse: {c}\nFirma: ______" for i, (a, t, c) in enumerate((("Bini Carlotta", "333 5550101", "2A"), ("Conti Ada", "", "2A"), ("Greco Ivo", "333 5550103", "____"), ("Sala Nico", "333 5550104", "3B")), 1)}
for chiesto, voluto in (("Se manca il telefono segnalo a parte in un elenco, chiamalo «mancanti»", "Conti Ada: manca telefono"), ("I moduli incompleti mettili in un elenco, chiamalo «mancanti»", "Conti Ada: manca telefono\nGreco Ivo: manca classe (telefono: 333 5550103)"),
                        ("List the forms with something missing in a file called «mancanti»", "Conti Ada: missing telefono\nGreco Ivo: missing classe (telefono: 333 5550103)"), ("Fammi un elenco di tutti, chiamalo «mancanti»", "")):
    ver(N.chi_non_ha_messo_tutto({"documenti_letti": MODULI_VUOTI}, chiesto) == voluto, f"«{chiesto[:50]}»", N.chi_non_ha_messo_tutto({"documenti_letti": MODULI_VUOTI}, chiesto))

# ---- «compila», e nel foglio quelle righe non c'erano: il PC lo diceva, l'AI ha tirato dritto e ha risposto «inserite nel foglio» (26/12/2026, provando con un'AI vera)
SOTTO = "Nei Documenti, cartella Escursionisti, dentro Iscrizioni ci sono i moduli del 2027. Vanno riportati in soci.xlsx, che sta lì accanto: una riga per ognuno, sotto quelli che ci sono già, con nome, data di nascita e telefono."
LASCIA = " Se uno nell'elenco c'è già lascialo com'è, anche se nel modulo ha scritto cose diverse."
QUATTRO = [compila(*TRE[1]["righe"], RIGA("Haddad", "Samira", "30/01/1995", "333 5550342"))]
MESSE = "Inserite nel foglio le quattro persone (Testa Bruno, De Luca Pietro, Neri Agata, Haddad Samira), saltando chi aveva dati mancanti (Marini Carla, Galli Oreste). Longo e Riva c'erano già."
for chiesto, come in ((SOTTO + LASCIA, "detto di lasciare chi c'e' gia'"), (SOTTO, "senza dirlo")):
    d = prepara()
    r, v = jack(chiesto, *LEGGE, QUATTRO, MESSE)
    esito = next((str(m.get("content")) for m in reversed(v[-1]) if m.get("role") == "tool"), "")
    ver(soci(d) == ["Testa Bruno", "De Luca Pietro", "Neri Agata", "Haddad Samira"] and "Attenzione" not in r["reply"] and not note(v), f"«una riga per ognuno, sotto quelli che ci sono già», e l'AI dice «compila»: le righe entrano ({come})", (soci(d), r["reply"], note(v), esito[:300]))
    ver("non trovo" not in esito and "ggiunt" in esito, f"e all'AI si dice che ci sono ({come})", esito[:400])
d = prepara()
TELEFONI = "Leggi i moduli in Documenti/Escursionisti/Iscrizioni e completa il foglio soci.xlsx, che sta lì accanto, coi telefoni che mancano."
r, v = jack(TELEFONI, *LEGGE, QUATTRO, "Ho completato il foglio con i telefoni di Testa Bruno, De Luca Pietro, Neri Agata e Haddad Samira.", "Ho completato il foglio con i telefoni.")
ver(soci(d) == [] and any("queste righe non ci sono" in n and "«che»" not in n and '"che": "aggiungi"' in n and "Haddad Samira" in n for n in note(v)), "righe nuove non ne ha chieste: non si aggiungono, e Jack lo sa prima di rispondere", (soci(d), note(v)))
ver(r["reply"].endswith("Attenzione: in «soci.xlsx» queste righe non ci sono: Testa Bruno, De Luca Pietro, Neri Agata, Haddad Samira."), "se insiste, l'utente lo legge", r["reply"][-300:])
r, v = jack(TELEFONI, *LEGGE, QUATTRO, "Non ho cambiato niente: Testa Bruno, De Luca Pietro, Neri Agata e Haddad Samira nel foglio non ci sono. Vuoi che li aggiunga?")
ver(not note(v) and "Attenzione" not in r["reply"], "se lo dice lui, basta cosi'", (note(v), r["reply"][-200:]))

ESITO = lambda *no, resto="": "PC1: In Documenti/soci.xlsx ho compilato 1 casella" + (f"\nNON TROVATE nel foglio, e quindi non scritte: {', '.join(f'«{x}»' for x in no)}." if no else "") + resto  # noqa: E731
RIGHE = [{"Nome": "Rosa Valli", "Telefono": "333 5550131"}, {"Nome": "Ugo Berti", "Telefono": "333 5550132"}, {"Nome": "Ada Pini", "Telefono": "333 5550135"}]


def dopo(*volte, **x):
    s = dict(x)
    for righe, esito in volte:
        N.segna(s, "pc_foglio", {"file": ["Documenti/soci.xlsx"], "che": "compila", "righe": righe}, esito)
    return s


nomi_di = lambda s, t: [x["nome"] for x in N._raccontate(s, t)]  # noqa: E731
una = dopo((RIGHE, ESITO("Rosa Valli", "Ugo Berti")))
ver([f["testo"] for f in una["scritti_davvero"]] == ["Documenti/soci.xlsx\nAda Pini\n333 5550135"], "di tre righe ne e' entrata una: scritta e' quella", una["scritti_davvero"])
for risposta, restano in (("Fatto.", ["Rosa Valli", "Ugo Berti"]), ("Ho aggiornato il foglio con Rosa Valli, Ugo Berti e Ada Pini.", ["Rosa Valli", "Ugo Berti"]), ("Ho aggiornato Ada Pini. Non ho trovato Rosa Valli e Ugo Berti.", []),
                          ("Ho aggiornato il foglio, ma Rosa Valli e Ugo Berti non ci sono.", []), ("I'm done: Rosa Valli and Ugo Berti weren't in the sheet.", []),
                          ("I updated Rosa Valli, Ugo Berti and Ada Pini.", ["Rosa Valli", "Ugo Berti"]), ("Non ho ancora aggiunto Rosa Valli e Ugo Berti.", [])):
    ver(nomi_di(una, risposta) == restano, f"«{risposta[:60]}»", nomi_di(una, risposta))
ver(not dopo((RIGHE, ESITO("Rosa Valli")), ([RIGHE[0]], ESITO()))["mai_entrate"] and not dopo(([{"Nome": "Rosa Vali", "Telefono": "333 5550131"}], ESITO("Rosa Vali")), ([RIGHE[0]], ESITO()))["mai_entrate"]
    and not dopo(([{"Nome": "Rosa Vali", "Nota": ""}], ESITO("Rosa Vali")), ([RIGHE[0]], ESITO()))["mai_entrate"], "entrata la seconda volta, anche col nome corretto: non manca piu'")
tardi = dopo((RIGHE, ESITO("Rosa Valli")))
N.segna(tardi, "pc_scrivi_testo", {"testo": "Rosa Valli\t333 5550131"}, "Scritto.")
ver(not tardi["mai_entrate"], "o scritta in un altro modo", tardi["mai_entrate"])
fuori_lui = dopo((RIGHE, ESITO("Rosa Valli")), lasciati_fuori={"Rosa Valli": {"Telefono": ""}})
ver(not fuori_lui["mai_entrate"] and len(fuori_lui["scritti_davvero"]) == 1 and "Rosa" not in fuori_lui["scritti_davvero"][0]["testo"], "chi non ci va perche' gli manca un dato: ne' scritto, ne' dimenticato", fuori_lui)
ver("mai_entrate" not in dopo() and dopo(([["Rosa Valli", "333"], 5, None, {}], ESITO("Rosa Valli")))["mai_entrate"] == {"rosa valli": {"nome": "Rosa Valli", "file": "Documenti/soci.xlsx", "riga": ["Rosa Valli", "333"]}}, "righe scritte in ogni modo")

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

# ---- «se manca il telefono non aggiungerla»: l'AI vera le ha aggiunte tutte, con la casella vuota (26/12/2026)
d = prepara()
CON_TESSERA = lambda n, c, nome, g, t: {"Cognome e nome": f"{c} {nome}", "Tessera": str(n), **({"Data di nascita": g} if g else {}), **({"Telefono": t} if t else {})}  # noqa: E731
TUTTI = [CON_TESSERA(46, "Testa", "Bruno", "12/05/1988", "333 5550341"), CON_TESSERA(47, "Haddad", "Samira", "30/01/1995", "333 5550342"), CON_TESSERA(48, "Marini", "Carla", "23/09/1969", ""),
         CON_TESSERA(49, "De Luca", "Pietro", "08/11/1979", "333 5550344"), CON_TESSERA(50, "Galli", "Oreste", "", "333 5550346"), CON_TESSERA(51, "Neri", "Agata", "25/07/1966", "333 5550347")]
r, v = jack(SOCI, *LEGGE, [compila(*TUTTI)], [cambia(azione="scrivi", file="Documenti/Escursionisti/da_richiamare.txt", testo="Da richiamare:\n- Marini Carla: manca il telefono\n- Galli Oreste: manca la data di nascita")],
            "Ho aggiunto quattro persone, con le tessere dalla 46 alla 49; Marini e Galli sono in «da richiamare».")
righe = [(x[0].value, x[1].value) for x in openpyxl.load_workbook(d / "soci.xlsx").active.iter_rows(min_row=6)]
ver([(str(a), b) for a, b in righe] == [("46", "Testa Bruno"), ("47", "Haddad Samira"), ("48", "De Luca Pietro"), ("49", "Neri Agata")], "chi ha un dato mancante nel foglio non ci va, e le tessere restano in fila", righe)
ver("Non ho messo nel foglio Marini Carla (manca: Telefono), Galli Oreste (manca: Data di nascita)" in str(v[-1]), "e l'AI lo sa", str(v[-1])[-900:])
ver([x.name for x in sorted(d.glob("*.txt"))] == ["da richiamare.txt"], "il nome e' quello che ha detto lui, senza trattini", nomi(d))
ver(not note(v), "e il documento c'e': nessun controllo a vuoto", note(v))
VUOTI = {"documenti_letti": {f"Documenti/Gita/m{i}.txt": f"Modulo\nAlunno: {a}\nTelefono: {t}" for i, (a, t) in enumerate((("Bini Carlotta", "333 5550101"), ("Conti Ada", ""), ("Greco Ivo", "333 5550103"), ("Sala Nico", "333 5550104")), 1)}}
FOGLIO = {"che": "aggiungi", "file": "Documenti/gita.xlsx", "righe": [{"N": 7, "Alunno": "Bini Carlotta"}, {"N": 8, "Alunno": "Ada Conti"}, {"N": 9, "Alunno": "Greco Ivo"}]}
for chiesto, no in (("Aggiungi gli alunni al foglio gita.xlsx. Se manca il telefono non metterli", True), ("Aggiungi gli alunni al foglio gita.xlsx, ma chi non ha il telefono lascialo fuori", True), ("Riporta i moduli nel foglio; quelli senza telefono saltali", True),
                    ("Add the pupils to the sheet. If the phone is missing, don't add them (telefono)", True), ("Trag die Schüler ein. Wenn das Telefono fehlt, nicht eintragen", True), ("Aggiungi gli alunni al foglio gita.xlsx, tutti", False),
                    ("Aggiungi gli alunni; se manca il telefono lascia la casella vuota", False), ("Aggiungi gli alunni al foglio. Non aggiungere colonne. Se manca il telefono scrivi «manca»", False), ("Chi non ha il telefono segnalo in un elenco, chiamalo «mancanti»", False)):
    a, dillo = N.senza_incompleti(VUOTI, FOGLIO, chiesto)
    ver((a["righe"] == [{"N": 7, "Alunno": "Bini Carlotta"}, {"N": 8, "Alunno": "Greco Ivo"}] and "Conti Ada" in dillo) if no else (a is FOGLIO and not dillo), f"«{chiesto[:70]}»", (a["righe"], dillo))
a, dillo = N.senza_incompleti(VUOTI, {**FOGLIO, "righe": [["Ada Conti", ""]]}, "Se manca il telefono non aggiungerli")
ver(dillo.startswith("NON SCRITTO: Conti Ada"), "se non resta nessuno non si scrive niente", dillo)
# «se manca la larghezza, o non c'è scritto di che cosa è fatto, nell'elenco non metterlo»: quello che manca si vede dalla riga che sta aggiungendo, anche se la domanda e' una lettera (26/12/2026)
PRESEPI = {"che": "aggiungi", "file": "Documenti/presepi.xlsx", "righe": [{"Nome": n, "Di che cosa è fatto": f, "Larghezza (cm)": c, "Telefono": t} for n, f, c, t in
                                                                        (("Rosa Valli", "terracotta", "80", "333 5550131"), ("Nello Ricci", "ceramica", "", "333 5550134"), ("Sara Lodi", "", 30, "333 5550138"), ("Ada Pini", "pasta di sale", 35, ""))]}
CONCORSO = "Una riga per ognuno. Se invece in una domanda manca la larghezza, o non c'è scritto di che cosa è fatto, nell'elenco non metterlo: scrivimi nome e telefono in incompleti.txt"
a, dillo = N.senza_incompleti({}, PRESEPI, CONCORSO)
ver([r["Nome"] for r in a["righe"]] == ["Rosa Valli", "Ada Pini"] and "Nello Ricci (manca: Larghezza (cm)), Sara Lodi (manca: Di che cosa è fatto)" in dillo, "le due incomplete restano fuori; a chi manca solo il telefono no, l'utente non l'ha detto", (a["righe"], dillo))
ver(N.senza_incompleti({}, PRESEPI, "Aggiungi i presepi al foglio, uno per riga")[0] is PRESEPI and N.senza_incompleti({}, {**PRESEPI, "che": "compila"}, CONCORSO)[1] == "" and
    N.senza_incompleti({}, {**PRESEPI, "righe": [{"Nome": "", "Di che cosa è fatto": "", "Larghezza (cm)": ""}]}, CONCORSO)[1] == "", "se non l'ha chiesto, se compila, o se la riga e' tutta vuota: niente")

# «Rosa Valli» restava fuori perche' nel foglio c'era «Rosa Vallini»; tre moduli in mezzo a sei messaggi passavano per riassunti; e «Ciao!» sembrava il nome di uno solo (lavoro con l'AI vera, 26/12/2026)
SCRITTE = {"01.pdf": "Concorso dei presepi\nNome e cognome: Rosa Valli\nDi che cosa è fatto: terracotta\nLarghezza in centimetri: 80\nTelefono: 333 5550131", "02.txt": "Buongiorno, sono Ugo Berti e il mio presepe è di vimini.\nÈ largo 50 centimetri.\nMi trovate al 333 5550132, anche la sera.",
           "03.docx": "Alla cortese attenzione degli organizzatori\nSono Franca Zanni e partecipo con un presepe di cartapesta.\nTelefono 333 5550171", "04.pdf": "Concorso dei presepi\nNome e cognome: Nello Ricci\nDi che cosa è fatto: ceramica\nLarghezza in centimetri: \nTelefono: 333 5550134",
           "05.txt": "Ada Pini, tel. 333 5550135\npresepe di pasta di sale\nlargo 35 cm", "06.docx": "Buonasera, vorrei partecipare con il mio presepe di sassi.\nÈ largo 110 centimetri.\nLucio Monaco\n333 5550136", "07.txt": "Ciao, sono Piera Dossi: presepe di stoffa, largo 70 centimetri.\nHo cambiato numero, adesso è 333 5550137.",
           "08.docx": "Buongiorno, sono Sara Lodi.\nAnche quest'anno porto un presepe, largo 30 centimetri.\nIl mio telefono è 333 5550138.\nGrazie!", "09.pdf": "Concorso dei presepi\nNome e cognome: Igor Basile\nDi che cosa è fatto: bottoni\nLarghezza in centimetri: 40\nTelefono: 333 5550139"}
TUTTO = ("Ciao! Le domande sono nei Documenti, una per file. Vanno riportate in presepi.xlsx: una riga per ognuno, sotto quelli che ci sono già, con il nome, di che cosa è fatto, quanti centimetri è largo e il telefono. Se uno nell'elenco c'è già lascialo com'è. "
         "Se invece in una domanda manca la larghezza, o non c'è scritto di che cosa è fatto, nell'elenco non metterlo: scrivimi nome, telefono e che cosa manca in un file incompleti.txt. Grazie!")
def presepi(*nomi):
    s = {"documenti_letti": {f"Documenti/Domande/{n}": t for n, t in SCRITTE.items()}, "letti_pc": ["«Documenti/presepi.xlsx»\n[Foglio: Presepi]\nNome | Di che cosa è fatto\nFranca Zanni | cartapesta\nRosa Vallini | legno d'ulivo\nPiera Dossi | stoffa"]}
    N.segna(s, "pc_foglio", {"che": "aggiungi", "file": "Documenti/presepi.xlsx", "righe": [{"Nome": n} for n in nomi]}, "PC: Aggiunte in Documenti/presepi.xlsx")
    N.segna(s, "pc_file_cambia", {"azione": "scrivi", "file": "Documenti/incompleti.txt", "testo": "Nello Ricci: manca la larghezza\nSara Lodi: manca di che cosa è fatto"}, "PC: Scritto Documenti/incompleti.txt, controllato.")
    return s
quali = lambda s, risposta="Ho aggiunto le righe.": [d.split("/")[-1] for d, _t in N._senza_posto(s, TUTTO, risposta)]  # noqa: E731
CINQUE = ("Rosa Valli", "Ugo Berti", "Ada Pini", "Lucio Monaco", "Igor Basile")
ver(len(N._letti(presepi())) == 9 and quali(presepi(*CINQUE[1:])) == ["01.pdf"], "«Rosa Vallini» c'era gia': Rosa Valli e' un'altra, e manca", quali(presepi(*CINQUE[1:])))
ver(quali(presepi(*CINQUE)) == [] and quali(presepi("Valli Rosa", *CINQUE[1:])) == [] and quali(presepi("Valli", *CINQUE[1:])) == [] and quali(presepi("Sig.ra Valli", *CINQUE[1:])) == [], "se c'e', anche col cognome davanti o da solo, niente",
    [quali(presepi(*x)) for x in (CINQUE, ("Valli Rosa", *CINQUE[1:]), ("Valli", *CINQUE[1:]), ("Sig.ra Valli", *CINQUE[1:]))])
ver(quali(presepi(*CINQUE[1:]), "La signora Valli non l'ho messa: il modulo non si legge bene.") == [], "se lo dice nella risposta, l'utente lo sa")
ver(N._senza_posto(presepi(*CINQUE[1:]), TUTTO + " Per ora aggiungi solo Berti.", "Fatto.") == [], "se ne vuole uno solo, gli altri non mancano")
# «scrivimi nome, telefono e che cosa manca», e l'AI scrive solo il nome: il telefono sta nella domanda che ha gia' letto
for scritto, voluto in (("Nello Ricci | manca Larghezza (cm)\nSara Lodi | manca Di che cosa è fatto", "Nello Ricci | 333 5550134 | manca Larghezza (cm)\nSara Lodi | 333 5550138 | manca Di che cosa è fatto"),
                        ("Nello Ricci: manca la larghezza\nSara Lodi, 333 5550138: manca di che cosa è fatto", "Nello Ricci, 333 5550134: manca la larghezza\nSara Lodi, 333 5550138: manca di che cosa è fatto"),
                        ("Nello Ricci\n- manca: larghezza", "Nello Ricci, 333 5550134\n- manca: larghezza"), ("Ho aggiunto Ugo Berti e Ada Pini.", "Ho aggiunto Ugo Berti e Ada Pini."), ("Mario Verdi: manca la larghezza", "Mario Verdi: manca la larghezza")):
    a = {"testo": scritto}
    detto = N.col_recapito(presepi(), a, TUTTO)
    ver(a["testo"] == voluto and bool(detto) is (scritto != voluto), f"il telefono accanto al nome: «{scritto[:40]}»".replace("\n", " "), (a["testo"], detto))
a = {"testo": "Nello Ricci: manca la larghezza"}
senza_larghezza = {"azione": "scrivi", "testo": "Nello Ricci – telefono 333 5550134 – manca: Larghezza (cm)"}
ver(N.col_recapito({"lasciati_fuori": {"Nello Ricci": {"Nome": "Nello Ricci", "Di che cosa è fatto": "ceramica", "Telefono": "333 5550134"}}}, senza_larghezza, TUTTO) == "" and "ceramica" not in senza_larghezza["testo"], "«che cosa manca» non e' «di che cosa e' fatto»: accanto al nome solo quello che ha chiesto", senza_larghezza)
ver(N.col_recapito(presepi(), a, TUTTO.replace("nome, telefono e che", "il nome e che")) == "" and a["testo"] == "Nello Ricci: manca la larghezza", "se il telefono non l'ha chiesto, niente", a["testo"])
doppio = presepi(); doppio["documenti_letti"]["Documenti/Domande/10.txt"] = "Sono Nello Ricci, il mio telefono è 333 5550199."
ver(N.col_recapito(doppio, a, TUTTO) == "", "due domande della stessa persona, due numeri: non si sceglie", a["testo"])

ver(FOGLIO["righe"][2]["N"] == 9 and N.senza_incompleti({}, {"righe": 5}, None) == ({"righe": 5}, "") and N.senza_incompleti(VUOTI, {"che": "togli", "righe": [["Ada Conti"]]}, "se manca il telefono non aggiungerli")[1] == "", "la chiamata di prima resta com'era; il resto non si tocca")

# «Non ho aggiunto Rosa Valli: vuoi che lo faccia?»: nominarla per chiedere il permesso di fare quello che ha gia' chiesto non e' averlo fatto (31/12/2026)
for risposta, manca in (("Ho aggiunto le righe. Rosa Valli non c'era ancora: vuoi che la aggiunga?", True), ("Ho aggiunto le righe. Se vuoi aggiungo anche Rosa Valli.", True), ("Ho aggiunto le righe. Rosa Valli non l'ho messa: il modulo non si legge bene.", False)):
    ver(("01.pdf" in N.manca(presepi(*CINQUE[1:]), risposta, TUTTO)) is manca, f"{'manca' if manca else 'gia detto'}: {risposta[25:70]}", N.manca(presepi(*CINQUE[1:]), risposta, TUTTO)[:300])

fine()
