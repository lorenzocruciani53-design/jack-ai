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
fine()
