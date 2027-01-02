"""«Devo sistemare subito», e la risposta finiva li' (app/da_sistemare_ancora.py): 2/1/2027. Nomi inventati."""
import time

from casa_finta import fine, ver

from app import da_sistemare_ancora as D

for t in ("Ho messo Bonfanti ai posti 7-11 della fila C, ma ho sovrascritto Pasini ai posti 7 e 8 che erano già presi. La famiglia resta lì.",
          "Tutto registrato.\n\nDevo sistemare subito.", "Devo solo togliere Bonfanti dai posti 7-8 e rimettere Pasini.", "Ho aggiunto le prime tre righe, ma devo ancora aggiungere le altre due.",
          "Il foglio è pronto. Resta da scrivere il totale in fondo.", "Per errore ho cancellato la riga di Ada Neri.", "**Nota:** ho sostituito per errore il telefono di Ugo.", "I have to add the last two rows.",
          "Fatto il primo foglio, ora devo completare il secondo."):
    ver(D.nota({}, t).startswith("Hai scritto «"), f"lo deve fare: {t}", D.nota({}, t))
for t in ("Ho registrato le tre lettere che mancavano: la 208 c'era già.", "Devo sapere in che cartella metterlo: Desktop o Documenti?", "Devo rimettere Pasini al suo posto?", "Ho sovrascritto il file di prima, come mi hai chiesto.",
          "Ho sostituito il vecchio prezzo col nuovo in tutte le righe.", "Avevo sovrascritto per errore Pasini: l'ho visto e ho rimesso tutto com'era.", "Ho cancellato i tre doppioni: erano uguali agli originali, come hai chiesto.",
          "Per finire devi firmare tu il modulo.", "Resta da firmare il contratto: puoi farlo dal telefono.", "Ecco la lettera:\n\nGentile signora Poli,\n\ndevo ancora completare la pratica e le scrivo per questo.\n\nCordiali saluti",
          "Nel testo c'è scritto «devo finire i compiti» due volte.", "> Devo sistemare subito la caldaia", "Il promemoria dice: \"devo aggiungere il sale\".", "Ho cambiato la data. Se vuoi, posso anche aggiungere il totale.",
          "Devo dirti una cosa: il file del 2024 è vuoto.", "Per errore ho prenotato cinque posti invece di quattro: scrivi al sito per farlo correggere.", "Non ho sovrascritto niente.", "", None):
    ver(D.nota({}, t) == "", f"non lo dice: {t}", D.nota({}, t))
t0 = time.time()
for z in ("devo ancora " * 20000, "ho " * 40000, "«" * 30000, "ho sovrascritto " * 10000, "```" * 9000, "ho cancellato a b c d e f " * 3000):
    D.nota({}, z)
ver(time.time() - t0 < 6, "testi enormi", time.time() - t0)
# ---- una richiesta intera: torna indietro, e poi finisce
import openpyxl
from casa_finta import DOC, jack, pulita

pulita()
DOC.mkdir(parents=True, exist_ok=True)
wb = openpyxl.Workbook()
for q in (["Nome", "Quota"], ["Ada Neri", 20], ["Ugo Bini", 25]):
    wb.active.append(q)
wb.save(DOC / "soci.xlsx")
metti = lambda n, q: [("pc_foglio", {"file": "Documenti/soci.xlsx", "che": "aggiungi", "righe": [{"Nome": n, "Quota": q}]})]  # noqa: E731
r, volte = jack("Nell'Excel soci nei Documenti aggiungi Ida Poli con 20 e Elio Ferri con 25.", [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/soci.xlsx"]})], metti("Ida Poli", 20),
                "Ho aggiunto Ida Poli. Devo ancora aggiungere Elio Ferri.", metti("Elio Ferri", 25), "Ho aggiunto Ida Poli (20) ed Elio Ferri (25).")
ver([c.value for c in openpyxl.load_workbook(DOC / "soci.xlsx").active["A"]] == ["Nome", "Ada Neri", "Ugo Bini", "Ida Poli", "Elio Ferri"] and "Devo ancora" not in r["reply"], "ha finito il lavoro", r["reply"])
fine()
