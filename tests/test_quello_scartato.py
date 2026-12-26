"""«Prendi quella dei vulcani, anzi no, quella dei dinosauri… e l'altra lasciala dove sta»: spostate tutte e due (app/quello_scartato.py, 26/12/2026)."""
from casa_finta import DOC, SC, fine, jack, leggi, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

import json
import pathlib

from app import quello_scartato as Q

VOCE = ("allora senti sul desktop ci sono le ricerche di mia figlia no ecco prendi quella dei vulcani anzi no aspetta quella dei dinosauri e me la sposti nei documenti dentro scuola e poi ehm la chiami "
        "scienze seconda media anzi no che dico terza scienze terza media ecco e l'altra lasciala dove sta che ci sta ancora lavorando grazie")
SI = [(VOCE, "vulcani", "dinosauri"), ("Sposta la fattura di Rossi, anzi no, quella di Verdi nella cartella Pagate", "rossi", "verdi"), ("cancella il preventivo di marzo no aspetta di aprile", "marzo", "aprile"),
      ("Butta via la cartella Vecchi lavori, no, scusa, la cartella Bozze", "vecchi lavori", "bozze"), ("Apri il file dei turni, anzi quello delle ferie", "turni", "ferie"),
      ("Metti il documento di Anna, no aspetta, quello di Marta, nella cartella Scuola", "anna", "marta"), ("Move the Rossi folder, no wait, the Verdi folder to the archive", "rossi", "verdi"),
      ("sposta l'appuntamento di Rosa, anzi no quello di Carla, alle 17", "rosa", "carla"), ("Cancella la riga di gennaio, scusa, la riga di febbraio", "gennaio", "febbraio")]
for detto, no, si in SI:
    s = Q.scelte(detto)
    ver(len(s) == 1 and " ".join(s[0][0]) == no and " ".join(s[0][1]) == si, f"scartato «{no}», vale «{si}»", (detto[:80], s))
NO = ["Butta le foto di Roma, aspetta, quelle di Milano tienile", "Stampa la locandina, anzi no, prima correggi il titolo", "Mettici il sale, anzi no, il pepe", "rinomina foto mare in Sardegna, le altre lasciale stare",
      "Spostala a venerdì alla stessa ora, anzi no aspetta, venerdì il dottore è fuori: mettila lunedì 11", "il numero dell'officina è 0000 555 210, scusa, 0000 555 201: mettilo sul biglietto",
      "metti che la merenda è alle quattro e mezza anzi alle cinque", "Quella di Rossi è pagata, quella di Verdi no", "Sposta le foto di Roma e quelle di Milano", "", None, 7]
for detto in NO:
    ver(Q.scelte(detto) == [] and Q.nota(detto) == "", f"niente da scartare: {str(detto)[:70]}", Q.scelte(detto))
ver("«dinosauri», e non «vulcani»" in Q.nota(VOCE) and Q.nota("cancella il preventivo di marzo no aspetta di aprile") == "", "la nota per l'AI; i mesi li dice gia' l'altra", Q.nota(VOCE))
m = Q.dei_messaggi([{"role": "user", "content": "Sposta la fattura di Rossi, anzi no, quella di Verdi alle 10, anzi alle 11"}])
ver("verdi" in m, "in fondo alla richiesta che legge l'AI", m)


def casa():
    pulita()
    for n in ("Ricerca dinosauri", "Ricerca vulcani"):
        (SC / n).mkdir()
        (SC / n / "ricerca.txt").write_text(n, encoding="utf-8")
    (DOC / "Scuola").mkdir()


sul_desktop, in_scuola = lambda: sorted(p.name for p in SC.iterdir()), lambda: sorted(p.name for p in (DOC / "Scuola").iterdir())  # noqa: E731
casa()
s = stato(VOCE)
leggi(s, azione="elenca", cartella="Desktop")
r = usa(s, azione="sposta", cartella="Desktop", file=["Ricerca dinosauri", "Ricerca vulcani"], **{"in": "Documenti/Scuola"})
ver(r.startswith("NON SPOSTATO") and '"file": ["Ricerca dinosauri"]' in r and "Ricerca vulcani" in sul_desktop() and not in_scuola(), "tutte e due insieme: si ripropone la stessa chiamata, con quella giusta", r)
r = usa(s, azione="sposta", cartella="Desktop", file=["Ricerca dinosauri"], **{"in": "Documenti/Scuola"})
ver(in_scuola() == ["Ricerca dinosauri"], "quella giusta si sposta", r)
r = usa(s, azione="sposta", cartella="Desktop", file=["Ricerca vulcani"], **{"in": "Documenti/Scuola"})
ver(r.startswith("NON SPOSTATO") and "l'hai gia' sistemato: non spostare altro" in r and sul_desktop() == ["Ricerca vulcani"], "e l'altra resta sul desktop", r)
r = usa(s, azione="sposta", file=["Desktop/Ricerca vulcani"], **{"in": "Documenti/Scuola"})
ver(r.startswith("NON SPOSTATO") and sul_desktop() == ["Ricerca vulcani"], "anche se insiste", r)

casa()
s = stato("Sposta la ricerca dei dinosauri in Documenti, nella cartella Scuola. L'altra lasciala dove sta.")
leggi(s, azione="elenca", cartella="Desktop")
r = usa(s, azione="sposta", cartella="Desktop", file=["Ricerca*"], **{"in": "Documenti/Scuola"})
ver(r.startswith("NON SPOSTATO") and sul_desktop() == ["Ricerca dinosauri", "Ricerca vulcani"], "«l'altra lasciala dove sta», e le prendeva tutte con l'asterisco", r)
s = stato("Sposta le ricerche in Documenti, nella cartella Scuola.")
leggi(s, azione="elenca", cartella="Desktop")
r = usa(s, azione="sposta", cartella="Desktop", file=["Ricerca*"], **{"in": "Documenti/Scuola"})
ver(in_scuola() == ["Ricerca dinosauri", "Ricerca vulcani"], "se le vuole tutte e due si spostano tutte e due", r)
casa()
s = stato("Butta la ricerca dei vulcani, anzi no, quella dei dinosauri")
leggi(s, azione="elenca", cartella="Desktop")
r = usa(s, azione="cestina", cartella="Desktop", file=["Ricerca vulcani"])
ver(r.startswith("NON FATTO") and sul_desktop() == ["Ricerca dinosauri", "Ricerca vulcani"], "nel Cestino non ci va quella scartata", r)

# ---- una richiesta intera: la seconda chiamata sbagliata non passa, e nel resto non cambia niente
casa()
muovi = lambda *f: [("pc_file_cambia", {"azione": "sposta", "cartella": "Desktop", "file": list(f), "in": "Documenti/Scuola"})]  # noqa: E731
r, volte = jack(VOCE, [("pc_file_leggi", {"azione": "elenca", "cartella": "Desktop"})], muovi("Ricerca dinosauri"), muovi("Ricerca vulcani"),
                [("pc_file_cambia", {"azione": "rinomina", "file": ["Documenti/Scuola/Ricerca dinosauri"], "nomi": ["scienze terza media"]})], "Ho spostato la ricerca sui dinosauri in Scuola e l'ho chiamata scienze terza media. L'altra è rimasta sul desktop.")
ver(in_scuola() == ["scienze terza media"] and sul_desktop() == ["Ricerca vulcani"], "in una richiesta intera si sposta solo quella giusta", (in_scuola(), sul_desktop()))
ver("anzi" in str(volte[0][-1]["content"]), "la richiesta arriva all'AI com'e'")

# ---- le richieste scritte da chi non conosceva le regole (tests/frasi_lavori.jsonl): qui non deve scattare quasi mai
frasi = [json.loads(r) for r in (pathlib.Path(__file__).parent / "frasi_lavori.jsonl").read_text(encoding="utf-8").splitlines() if r.strip()]
ver(not [f["testo"] for f in frasi if Q.scelte(f["testo"])], f"su {len(frasi)} richieste varie non scarta niente per sbaglio", [f["testo"][:120] for f in frasi if Q.scelte(f["testo"])])
fine()
