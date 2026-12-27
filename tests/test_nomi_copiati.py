"""Un nome copiato male si rimette com'e' scritto nei documenti (app/nomi_copiati.py, 26/12/2026). Senza AI."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casa_finta as c  # noqa: E402

from app import nomi_copiati as N  # noqa: E402

ver = c.ver
DOCUMENTI = {"Documenti/Attestati/a.txt": "Si attesta che MICHELA BRUNI ha frequentato il corso", "Documenti/Attestati/b.txt": "Partecipante: Galli Denis\nCorso: antincendio", "Documenti/Attestati/c.txt": "Partecipante: Bruni Marco"}


def st(chiesto="Fammi un foglio con le persone", documenti=None, prima=()):
    return {"messages": [{"role": "user", "content": chiesto}, *prima], "documenti_letti": dict(DOCUMENTI if documenti is None else documenti), "user_message": chiesto}


# ---- quello che va rimesso a posto
for scritto, giusto in (("Michela Brini", "Michela Bruni"), ("MICHELA BRINI", "MICHELA BRUNI"), ("Brini Michela", "Bruni Michela"), ("Marco Brnui", "Marco Bruni"), ("Denis Gali", "Denis Galli"), ("Denis Gallli", "Denis Galli"), ("Denis Galli e Michela Brini", "Denis Galli e Michela Bruni")):
    a = N.rimetti(st(), "crea_file", {"titolo": "Corsi", "fogli": [{"nome": "x", "righe": [["Persona", "Corso"], [scritto, "antincendio"]]}]})
    ver(a["fogli"][0]["righe"][1][0] == giusto, f"«{scritto}» diventa «{giusto}»", a)
a = N.rimetti(st(), "pc_file_cambia", {"azione": "crea_cartella", "in": "Documenti/Attestati/Michela Brini"})
ver(a["in"].endswith("/Michela Bruni"), "anche nel nome della cartella", a)
a = N.rimetti(st(), "crea_file", {"righe": '[{"persona": "Michela Brini", "corso": "antincendio"}]'})
ver("Michela Bruni" in a["righe"], "anche se le righe sono scritte come testo", a)
a = N.rimetti(st(), "crea_file", {"tabella": [["Nome", "Cognome", "Corso"], ["Michela", "Brini", "Antincendio"], ["Denis", "Galli", "Quota"]]})
ver(a["tabella"][1] == ["Michela", "Bruni", "Antincendio"] and a["tabella"][2] == ["Denis", "Galli", "Quota"], "il nome in una colonna e il cognome in quella accanto", a)
a = N.rimetti(st(), "pc_ognuno", {"dove": "schermo", "righe": [{"Nome": "Michela", "Cognome": "Brini"}]})
ver(a["righe"][0] == {"Nome": "Michela", "Cognome": "Bruni"}, "anche nei campi di un programma", a)
s = st(prima=[{"role": "assistant", "content": "", "tool_calls": [{"id": "1", "function": {"name": "pc_file_cambia", "arguments": "{}"}}]}, {"role": "tool", "tool_call_id": "1", "content": "PC1: Creata la cartella Documenti/Attestati/Michela Brini, controllato."}])
ver(N.rimetti(s, "crea_file", {"testo": "Michela Brini"})["testo"] == "Michela Bruni", "se quel nome l'ha solo ripetuto il computer, resta sbagliato")
ver(N.nella_risposta(st(), "Ho messo l'attestato di Michela Brini nella sua cartella.") == "Ho messo l'attestato di Michela Bruni nella sua cartella.", "e nella risposta")

# ---- quello che non va toccato
for perche, s, scritto in (
        ("l'ha scritto l'utente", st("La collega si chiama Michela Brini, fammi un foglio"), "Michela Brini"), ("e' scritto in un documento", st(documenti={**DOCUMENTI, "d": "Partecipante: Brini Carlo"}), "Michela Brini"),
        ("gli somigliano in due", st(documenti={"a": "MICHELA BRUNI", "b": "Michela Brani"}), "Michela Brini"), ("due lettere diverse", st(), "Michela Brina"), ("un'altra iniziale", st(), "Michela Druni"),
        ("un altro nome", st(), "Paola Brini"), ("il nome e' di un'altra persona", st(documenti={"a": "Partecipante: Maria Rossi"}), "Mario Rossi"), ("una via", st(documenti={"a": "Marco Bruni, via Bruni 3"}), "Via Bruno"),
        ("una ditta", st(documenti={"a": "Falegnameria Ferri"}), "Falegnameria Ferro"), ("niente letto", st(documenti={}), "Michela Brini"), ("giusto", st(), "Michela Bruni"), ("un cognome corto", st(documenti={"a": "Anna Rho"}), "Anna Rha")):
    a = {"testo": scritto}
    ver(N.rimetti(s, "crea_file", a) == a and N.nella_risposta(s, f"Ecco {scritto}.") == f"Ecco {scritto}.", f"non si tocca: {perche}", N.rimetti(s, "crea_file", a))
ver(N.rimetti(st(), "ricerca_web", {"domanda": "Michela Brini"}) == {"domanda": "Michela Brini"} and N.rimetti(st(), "pc_file_cambia", {"file": ["Michela Brini.pdf"]}) == {"file": ["Michela Brini.pdf"]}, "chi cerca, e il file che deve trovare, restano com'erano")
ver(N.rimetti(st(), "crea_file", {"x": None, "n": 3, "v": [[], {}, "", 2.5, None]}) == {"x": None, "n": 3, "v": [[], {}, "", 2.5, None]}, "argomenti strani")

# ---- le ditte
import carte_finte as CF  # noqa: E402

DITTE = CF.lette(CF.PREVENTIVI, "Portoncino")
sd = lambda chiesto=CF.PORTONCINO, altri=None: st(chiesto, {**DITTE, **(altri or {})})  # noqa: E731
for scritto, giusto in (("Vedralba", "Verdalba"), ("VEDRALBA", "VERDALBA"), ("Infissi Vedralba", "Infissi Verdalba"), ("Serramenti Acquachiera", "Serramenti Acquachiara"), ("Acquachiera", "Acquachiara"), ("Serramenti Pontelugno", "Serramenti Pontelungo"),
                        ("Falegnamria Tre Querce", "Falegnameria Tre Querce"), ("Portoncini Belsoole", "Portoncini Belsole"), ("Porte Verdolni", "Porte Verdolini"), ("Vedralba Srl", "Verdalba Srl")):
    a = N.rimetti(sd(), "crea_file", {"titolo": "Preventivi", "fogli": [{"nome": "x", "righe": [["Ditta", "Prezzo"], [scritto, 1780]]}]})
    ver(a["fogli"][0]["righe"] == [["Ditta", "Prezzo"], [giusto, 1780]], f"una ditta: «{scritto}» diventa «{giusto}»", a)
ver(N.rimetti(sd(), "crea_file", CF.FOGLIO_AMBRA)["fogli"][0]["righe"][3][0] == "Verdalba", "nel foglio di un'AI vera")
for che, a, giusto in (("una tabella scritta come testo", {"sezioni": [{"testo": "Ditta;Prezzo\nVedralba;1.780,00\nSerramenti Acquachiera;1.620,00"}]}, "Ditta;Prezzo\nVerdalba;1.780,00\nSerramenti Acquachiara;1.620,00"),
                       ("una riga coi nomi delle colonne", {"righe": [{"Ditta": "Vedralba", "Prezzo": 1780}]}, "Verdalba"), ("il titolo di una lettera", {"titolo": "Lettera per Vedralba"}, "Lettera per Verdalba"),
                       ("il nome della cartella", {"in": "Documenti/Portoncino/Vedralba"}, "Documenti/Portoncino/Verdalba"), ("i nomi nuovi dei file", {"nomi": ["Preventivo Vedralba.pdf"]}, "Preventivo Verdalba.pdf"),
                       ("a chi e' la lettera", {"sezioni": [{"testo": "Spett.le Vedralba,\naccetto il preventivo."}]}, "Spett.le Verdalba,\naccetto"), ("in mezzo al testo, con la parola accanto", {"testo": "Ho scelto la Serramenti Acquachiera perché costa meno."}, "Serramenti Acquachiara perché")):
    ver(giusto in str(N.rimetti(sd(), "crea_file", a)).replace("\\n", "\n"), che, N.rimetti(sd(), "crea_file", a))
ver(N.nella_risposta(sd(), "La più conveniente è Serramenti Pontelugno.") == "La più conveniente è Serramenti Pontelungo.", "anche nella risposta, se la parola accanto e' la stessa")
etichetta = {"o1": "ORDINE\nn. 4\nCliente: Ristorante Lucertola\nTavoli 3", "o2": "ORDINE\nn. 5\nCliente: Hotel Miramonti\nSedie 12", "o3": "PREVENTIVO N. 8\nLavanderia Bollicina\nTende 4"}
for scritto, giusto in (("Ristorante Lucertolla", "Ristorante Lucertola"), ("Mirramonti", "Miramonti"), ("Lavanderia Bolicina", "Lavanderia Bollicina")):
    a = N.rimetti(st("fammi un foglio coi clienti", etichetta), "crea_file", {"tabella": [["Cliente", "Quanti"], [scritto, 3]]})
    ver(a["tabella"][1][0] == giusto, f"dopo «Cliente:», o sotto al titolo: «{scritto}»", a)

for perche, s, scritto in (
        ("cambia solo l'ultima lettera", st(documenti={"a": "FALEGNAMERIA FERRI\nPreventivo"}), "Falegnameria Ferro"), ("il singolare", sd(), "Portoncino"), ("l'ha detto l'utente", sd("Il preventivo di Vedralba non c'è, vero?"), "Vedralba"),
        ("sta scritto in un altro documento", sd(altri={"z": "Consegnato alla Vedralba"}), "Vedralba"), ("gli somigliano in due", sd(altri={"z": "INFISSI VERDELBA\nPreventivo"}), "Verdulba"), ("due lettere diverse", sd(), "Verdelbo"), ("un'altra iniziale", sd(), "Berdalba"),
        ("una parola qualunque", st(documenti={"a": "FORNITURE ELETTRICHE BLU\nlampade", "b": "IDRO NORD\ntubi", "c": "ELETTRA\ncavi"}), "Fornitore"), ("un nome di persona", st(documenti={"a": "MARTINO SRL\nx"}), "Martina"), ("una parola corta", st(documenti={"a": "BLUES\nx"}), "Blueh"),
        ("una parola che nei documenti c'e' anche in piccolo", st(documenti={"a": "MERCATO\nil mercato del giovedì"}), "Mercanto"), ("quella giusta", sd(), "Serramenti Acquachiara"), ("una ditta che non c'entra", sd(), "Vetreria Montalba")):
    a = {"titolo": "x", "tabella": [["Ditta", "Prezzo"], [scritto, 10]], "sezioni": [{"testo": f"Ho sentito {scritto} ieri."}]}
    ver(N.rimetti(s, "crea_file", a) == a and N.nella_risposta(s, f"Ecco {scritto}.") == f"Ecco {scritto}.", f"una ditta, non si tocca: {perche}", N.rimetti(s, "crea_file", a))
a = {"titolo": "Preventivi", "tabella": [["Vedralba", "Prezzo"], ["Tre Querce", 1859]]}
ver(N.rimetti(sd(), "crea_file", a) == a and N.rimetti(sd(), "crea_file", {"testo": "Da vedere: Vedralba è chiusa."})["testo"] == "Da vedere: Vedralba è chiusa.", "da sola in mezzo a una frase, o fra i nomi delle colonne, resta com'e'")
ver(N.rimetti(sd(), "pc_file_cambia", {"file": ["Vedralba.pdf"], "cerca": "Vedralba"}) == {"file": ["Vedralba.pdf"], "cerca": "Vedralba"}, "e il file da trovare anche")

# ---- una richiesta intera
c.pulita()
(c.DOC / "Attestati").mkdir(parents=True)
for n, t in DOCUMENTI.items():
    (c.DOC / "Attestati" / n.split("/")[-1]).write_text(t, encoding="utf-8")
r, volte = c.jack("Dentro Documenti c'è la cartella Attestati: leggili e fammi lì un foglio Excel con la persona e il corso", [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Attestati", "file": "a.txt, b.txt, c.txt"})],
                  [("crea_file", {"formato": "excel", "titolo": "Corsi", "tabella": [["Persona", "Corso"], ["Michela Brini", "sicurezza"], ["Denis Galli", "antincendio"], ["Marco Bruni", "altro"]]})], "Fatto: nel foglio ci sono Michela Brini, Denis Galli e Marco Bruni.")
import openpyxl  # noqa: E402

fogli = list(c.BASE.rglob("*.xlsx"))
righe = [x[0] for x in openpyxl.load_workbook(fogli[0]).active.iter_rows(values_only=True)] if fogli else []
ver("Michela Bruni" in righe and "Michela Brini" not in righe and "Brini" not in r["reply"], "nel foglio e nella risposta c'e' il nome vero", (righe, r["reply"]))

grande = {f"d{i}": f"Partecipante: Cognomea{chr(97 + i % 26)} Marco\n" * 400 for i in range(60)}
t0 = time.time()
N.rimetti(st(documenti=grande), "crea_file", {"righe": [["Marco Cognomeb"]] * 2000})
ver(time.time() - t0 < 2.5, "sessanta documenti e duemila righe in un attimo", f"{time.time() - t0:.1f} s")
for storto in ("Anna " * 3000, "A" * 9000, "Marco " + "B'" * 4000, "Marco  Bruni " * 1500):
    t0 = time.time()
    N.nella_risposta(st(storto), storto)
    ver(time.time() - t0 < 1, f"un testo enorme non rallenta: {storto[:14]!r}", f"{time.time() - t0:.2f} s")
c.fine()
