"""Un percorso detto a meta', una cartella nuova dentro una che c'e' gia', «Ricerca*» che sono cartelle (app/file_pc.py, 26/12/2026)."""
from casa_finta import DOC, SC, F, fine, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

fai = lambda azione, **a: F.esegui({"azione": azione, **a})  # noqa: E731
pulita()
(DOC / "Casa/2025").mkdir(parents=True)
(DOC / "Casa/2025/pittura scale.txt").write_text("codice VC-1120", encoding="utf-8")
for detto in ("Casa/2025/pittura scale.txt", "2025/pittura scale.txt", "Documenti/pittura scale.txt", "Documenti/Casa/pittura scale.txt", "pittura scale.txt"):
    r = fai("leggi", file=[detto])
    ver(r.get("dove") == "Documenti/Casa/2025/pittura scale.txt", f"«{detto}» e' quello che sta in Casa/2025", r)
r = fai("leggi", file=["Desktop/pittura scale.txt"])
ver(not r["ok"] and "Desktop" in r["errore"], "in un'altra cartella no: non si va a cercarlo altrove", r)
(DOC / "Casa/2024").mkdir()
(DOC / "Casa/2024/pittura scale.txt").write_text("codice VC-9", encoding="utf-8")
r = fai("leggi", file=["Documenti/pittura scale.txt"])
ver(not r["ok"] and "piu' d'uno" in r["errore"] and "Casa/2024" in r["errore"] and "Casa/2025" in r["errore"], "se piu' dentro sono due, si chiede quale", r)

r = fai("crea_cartella", nomi=["Casa/2026"])
ver((DOC / "Casa/2026").is_dir() and not (SC / "Casa").exists(), "«Casa/2026» si crea nella Casa che c'e' gia'", r)
r = fai("sposta", file=["Documenti/Casa/2024/pittura scale.txt"], **{"in": "Casa/Vecchie"})
ver((DOC / "Casa/Vecchie/pittura scale.txt").is_file(), "e anche spostandoci dentro qualcosa", r)
r = fai("crea_cartella", nomi=["Mare/2026"])
ver(not r["ok"] and not (SC / "Mare").exists(), "se la prima cartella non c'e' da nessuna parte non si inventa", r)

(DOC / "Condominio/Assemblea 14 gennaio").mkdir(parents=True)
(SC / "tetto.txt").write_text("x", encoding="utf-8")
r = fai("sposta", file=["Desktop/tetto.txt"], **{"in": "Assemblea 21 gennaio"})
ver(not r["ok"] and "«Documenti/Condominio/Assemblea 21 gennaio»" in r["errore"], "una cartella nuova si propone accanto a quella che si chiama quasi uguale", r)
r = fai("sposta", file=["Documenti/Casa/Vecchie/pittura scale.txt"], **{"in": "Sardegna"})
ver(not r["ok"] and "«Documenti/Casa/Vecchie/Sardegna»" in r["errore"], "se no accanto ai file", r)

pulita()
for n in ("Ricerca uno", "Ricerca due", "Altro"):
    (SC / n).mkdir()
(SC / "nota.txt").write_text("x", encoding="utf-8")
r = fai("sposta", cartella="Desktop", file=["Ricerca*"], **{"in": "Documenti/Scuola"})
ver(sorted(p.name for p in (DOC / "Scuola").iterdir()) == ["Ricerca due", "Ricerca uno"] and (SC / "Altro").is_dir(), "«Ricerca*» vale anche per le cartelle", r)
r = fai("sposta", cartella="Desktop", file=["*.pdf"], **{"in": "Documenti/Scuola"})
ver(not r["ok"] and (SC / "Altro").is_dir(), "«*.pdf» no: non prende le cartelle", r)
(SC / "Altro.txt").write_text("x", encoding="utf-8")
r = fai("sposta", cartella="Desktop", file=["Altro*"], **{"in": "Documenti/Scuola"})
ver((SC / "Altro").is_dir() and not (SC / "Altro.txt").exists(), "e se c'e' un file che si chiama cosi', solo quello", r)
fine()
