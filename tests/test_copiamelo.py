"""«Guarda che cosa c'e' nella chiavetta che in Lavoro non ho, e copiamelo al suo posto»: confrontate le cartelle, un'AI vera chiedeva «vuoi che li copi?» (1/1/2027).
python tests/test_copiamelo.py"""
import sys
sys.stdout.reconfigure(encoding="utf-8")
from casa_finta import BASE, DOC, SC, fine, jack, pulita, ver  # noqa: F401
from app import stesse_cartelle as S

CHIEDE = ("Ho copiato sul desktop la chiavetta che uso in ufficio, la cartella si chiama Chiavetta. Guarda che cosa c'è lì dentro che nella cartella Lavoro dei Documenti non ho, e copiamelo al suo posto, nella stessa sottocartella. "
          "I file che ci sono già lasciali stare: se ce n'è qualcuno che nella chiavetta è diverso non me lo sovrascrivere, dimmi solo quali sono che li guardo io.")
CONFRONTA = [("pc_file_leggi", {"azione": "confronta", "cartella": "Desktop/Chiavetta", "con": "Documenti/Lavoro"})]
DOMANDA = ("Ecco il confronto.\n\n**Mancano in Lavoro:** `cantiere.jpg`, `Clienti/condizioni.txt`.\n\n**Diverso:** `Clienti/elenco.csv`, più recente nella Chiavetta.\n\n```scelta\nVuoi che copi i 2 file che mancano, ognuno nella sua "
           "sottocartella?\n- Sì, copia i 2 file\n- No, va bene così\n```")


def cartelle():
    pulita()
    for p, t in ((SC / "Chiavetta/cantiere.jpg", "foto"), (SC / "Chiavetta/Clienti/condizioni.txt", "60 giorni"), (SC / "Chiavetta/Clienti/elenco.csv", "nome\nRita\n"), (SC / "Chiavetta/listino.csv", "a;1\n"),
                 (DOC / "Lavoro/Clienti/elenco.csv", "nome\nRita\nUgo\n"), (DOC / "Lavoro/listino.csv", "a;1\n")):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(t, encoding="utf-8")


def copiati():
    return sorted(str(p.relative_to(DOC / "Lavoro")).replace("\\", "/") for p in (DOC / "Lavoro").rglob("*") if p.is_file())


PRIMA, DOPO = ["Clienti/elenco.csv", "listino.csv"], ["Clienti/condizioni.txt", "Clienti/elenco.csv", "cantiere.jpg", "listino.csv"]
FINE = "Ho copiato in Lavoro i due che mancavano: cantiere.jpg e Clienti/condizioni.txt. È diverso, e non l'ho toccato: Clienti/elenco.csv, più recente nella Chiavetta."
cartelle()
r, v = jack(CHIEDE, CONFRONTA, DOMANDA, FINE)
ver(copiati() == DOPO, "lo aveva già chiesto: i due che mancano vanno al loro posto", copiati())
ver((DOC / "Lavoro/Clienti/elenco.csv").read_text(encoding="utf-8") == "nome\nRita\nUgo\n", "e quello diverso resta com'era")
ver("vuoi che copi" not in r["reply"].lower(), "non chiede il permesso che ha già", r["reply"][:300])

# se li copia lei non si copiano due volte
cartelle()
r, v = jack(CHIEDE, CONFRONTA, [("pc_file_cambia", {"azione": "copia", "cartella": "Desktop/Chiavetta", "file": ["cantiere.jpg", "Clienti/condizioni.txt"], "in": "Documenti/Lavoro", "stesse_cartelle": True})], FINE)
ver(copiati() == DOPO and r["reply"].startswith("Ho copiato"), "e se li copia l'AI, una volta sola", (copiati(), r["reply"][:200]))

# quando vuole solo sapere, non si copia niente
for chiede in ("Ho copiato sul desktop la chiavetta, la cartella si chiama Chiavetta. Dimmi che cosa c'è lì dentro che nella cartella Lavoro dei Documenti non ho",
               "Guarda che cosa c'è nella cartella Chiavetta del desktop che nella cartella Lavoro dei Documenti non ho, poi ti dico io quali copiare",
               "Guarda che cosa c'è nella cartella Chiavetta del desktop che nella cartella Lavoro dei Documenti non ho. Non copiare niente",
               "Dimmi cosa c'è nella cartella Chiavetta del desktop che nella cartella Lavoro dei Documenti non ho, e prima di copiarli chiedimelo"):
    cartelle()
    r, v = jack(chiede, CONFRONTA, DOMANDA, DOMANDA, DOMANDA)
    ver(copiati() == PRIMA, "non si copia: " + chiede[-60:], copiati())

ORDINI = ("copiamelo al suo posto", "e copia quelli che mancano", "se manca qualcosa copialo", "me li copi nella stessa cartella", "aggiungili", "copiali di là", "and copy them over", "mettimeli al loro posto", "copia solo i file nuovi")
NO = ("ho copiato sul desktop la chiavetta", "la copia di sicurezza è sul desktop", "fai il confronto senza copiare niente", "ho fatto una copia ieri", "ti dico io cosa copiare")
for x in ORDINI:
    ver(bool(S._COPIALI.search(x)) and not S._PRIMA_CHIEDI.search(x), "un ordine: " + x)
for x in NO:
    ver(not S._COPIALI.search(x) or bool(S._PRIMA_CHIEDI.search(x)), "non è un ordine: " + x)

print("== mai al contrario")


def tutti(d):
    return sorted(p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file())


def prova(chiede, da, a, *poi):
    """Il confronto fatto in quel verso, con un file solo dell'utente in Lavoro."""
    cartelle()
    (DOC / "Lavoro/privato.txt").write_text("solo mio", encoding="utf-8")
    la = tutti(SC / "Chiavetta")
    r, _v = jack(chiede, [("pc_file_leggi", {"azione": "confronta", "cartella": da, "con": a})], *(poi or ("Fatto, ho copiato quelli che mancavano.",)))
    return tutti(SC / "Chiavetta") == la, [x for x in copiati() if x != "privato.txt"], r["reply"]


CHIAVETTA, LAVORO = "Desktop/Chiavetta", "Documenti/Lavoro"
for chiede in ("Copia nella cartella Lavoro dei Documenti i file della cartella Chiavetta del desktop che mancano", "Nella cartella Lavoro dei Documenti copiami i file della cartella Chiavetta del desktop che non ci sono",
               "Metti nella cartella Lavoro dei Documenti tutto quello che c'è nella cartella Chiavetta del desktop e che lì non c'è"):
    sana, li, _r = prova(chiede, LAVORO, CHIAVETTA)
    ver(sana and li in (PRIMA, DOPO), "confrontate al contrario: i file dell'utente non finiscono nella chiavetta: " + chiede, (sana, li))
    sana, li, _r = prova(chiede, CHIAVETTA, LAVORO)
    ver(sana and li == (DOPO if "opia" in chiede else PRIMA), "   e nel verso giusto, se ha detto di copiarli, arrivano", (sana, li))   # «metti» lo fa l'AI
for chiede, nome in (("Copia nella cartella Lavoro dei Documenti tutti i file della cartella Chiavetta del desktop che non ho ancora mandato", "solo quelli non mandati: quali siano il confronto non lo sa"),
                     ("Guarda la cartella Chiavetta del desktop e la cartella Lavoro dei Documenti e copia i file che mancano", "dove copiarli non l'ha detto"),
                     ("Guarda che cosa c'è nella cartella Chiavetta del desktop che nella cartella Lavoro dei Documenti non ho, e copiamelo sul desktop", "li vuole in un altro posto"),
                     ("Guarda che cosa c'è nella cartella Chiavetta del desktop che nella cartella Lavoro dei Documenti non ho, e copiameli tutti insieme in una cartella sola", "li vuole tutti insieme"),
                     ("Copia nella cartella Lavoro dei Documenti le foto della cartella Chiavetta del desktop che ancora non ho", "solo le foto, e fra quelli che mancano c'e' un testo")):
    sana, li, _r = prova(chiede, CHIAVETTA, LAVORO, DOMANDA, DOMANDA, DOMANDA)
    ver(sana and li == PRIMA, "l'app da sola non copia: " + nome, (sana, li))
    sana, li, _r = prova(chiede, LAVORO, CHIAVETTA, DOMANDA, DOMANDA, DOMANDA)
    ver(sana and li == PRIMA, "   nemmeno al contrario", (sana, li))

print("== solo quelli che ha chiesto")
for x, file, tutti_ok in (("porta in Lavoro le foto della cartella Chiavetta che non ho", ["a.jpg", "Mare/b.PNG"], True), ("porta in Lavoro le foto della cartella Chiavetta che non ho", ["a.jpg", "nota.txt"], False),
                          ("porta in Lavoro le foto della cartella Chiavetta che non ho", ["*"], False), ("copiami i contratti della cartella Chiavetta che mancano", ["a.pdf"], False), ("quali fatture della cartella Chiavetta mancano? copiamele", ["a.pdf"], False),
                          ("copiami solo i pdf che mancano", ["a.pdf", "b/c.pdf"], True), ("copiamelo al suo posto, e dimmi quali sono diversi", ["a.pdf", "b.txt"], True), ("copia nella cartella Lavoro tutti i file della cartella Chiavetta che mancano", ["a.pdf", "b.txt"], True),
                          ("copia nella cartella Lavoro i file nuovi", ["a.pdf", "b.txt"], True), ("quali file mancano? copiali", ["a.pdf", "b.txt"], True), ("copia nella cartella Lavoro le cose che mancano", ["*"], True), ("copy to the folder Work the missing files", ["*"], True)):
    ver(S._non_tutti(x, file) is not tutti_ok, f"{'vanno tutti' if tutti_ok else 'ce ne sono altri'}: {x} {file}")
fine()
