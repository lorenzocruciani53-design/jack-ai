"""Dopo aver spostato «contratto NOCERA.pdf» in Carte, l'AI lo chiede dal posto vecchio: il PC sa dov'e' finito e ci va da solo, dicendolo (app/file_pc.py, 25/12/2026)."""
from casa_finta import DOC, F, SC, fine, leggi, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

CHIEDE = "Metti il contratto nella cartella Carte, poi quello che riguarda Nocera mettilo in Nocera"


def cantieri():
    pulita()
    d = SC / "Cantieri"
    d.mkdir(parents=True)
    for n in ("contratto NOCERA.pdf", "preventivo.pdf", "leggere prima.txt"):
        (d / n).write_text(f"testo di {n}", encoding="utf-8")
    return d


# ---- sposta: dal posto vecchio, coi due modi di dirlo
for come in ({"cartella": "Desktop/Cantieri", "file": ["contratto NOCERA.pdf"]}, {"file": ["Desktop/Cantieri/contratto NOCERA.pdf"]}, {"cartella": "Desktop/Cantieri", "file": ["contratto nocera"]}):
    d = cantieri()
    s = stato(CHIEDE)
    usa(s, azione="sposta", cartella="Desktop/Cantieri", file=["contratto NOCERA.pdf"], **{"in": "Desktop/Cantieri/Carte"})
    r = usa(s, azione="sposta", **come, **{"in": "Desktop/Cantieri/Nocera"})
    ver((d / "Nocera" / "contratto NOCERA.pdf").is_file() and not (d / "Carte" / "contratto NOCERA.pdf").exists() and "l'avevi gia' spostato tu in Desktop/Cantieri/Carte" in r, f"sposta dal posto vecchio: {come}", r)

# ---- copia, rinomina, leggi, apri, scrivi in fondo, cambia testo
def spostato(dove="Desktop/Cantieri/Carte", file="leggere prima.txt"):
    d = cantieri()
    s = stato("Sposta «leggere prima» in Carte. Poi copialo nei Documenti, chiamalo «da leggere», leggimelo, aprilo, e aggiungi in fondo «visto» e cambia «testo» con «contenuto»")
    usa(s, azione="sposta", cartella="Desktop/Cantieri", file=[file], **{"in": dove})
    return d, s


d, s = spostato()
r = usa(s, azione="copia", cartella="Desktop/Cantieri", file=["leggere prima.txt"], **{"in": "Documenti"})
ver((DOC / "leggere prima.txt").is_file() and (d / "Carte" / "leggere prima.txt").is_file() and "sono andato li'" in r, "copia", r)
d, s = spostato()
r = usa(s, azione="rinomina", cartella="Desktop/Cantieri", file=["leggere prima.txt"], nomi=["da leggere"])
ver((d / "Carte" / "da leggere.txt").is_file() and not (d / "da leggere.txt").exists() and "sono andato li'" in r, "rinomina: resta dov'e' adesso, col nome nuovo", r)
r = leggi(s, azione="leggi", file=["Desktop/Cantieri/leggere prima.txt"])
ver("testo di leggere prima" in r and "adesso e' Desktop/Cantieri/Carte/da leggere.txt" in r, "leggi: spostato e poi rinominato, lo trova lo stesso", r)
apri = F.da_aprire("Desktop/Cantieri/leggere prima.txt")
ver(apri.endswith("da leggere.txt"), "apri", apri)
d, s = spostato()
r = usa(s, azione="scrivi", file=["Desktop/Cantieri/leggere prima.txt"], testo="visto", in_fondo=True)
ver((d / "Carte" / "leggere prima.txt").read_text(encoding="utf-8").endswith("visto") and not (d / "leggere prima.txt").exists(), "aggiunge in fondo a quello vero, non ne fa uno nuovo nel posto vecchio", r)
r = usa(s, azione="cambia_testo", cartella="Desktop/Cantieri", file=["leggere prima.txt"], cerca="testo", testo="contenuto")
ver("contenuto di" in (d / "Carte" / "leggere prima.txt").read_text(encoding="utf-8"), "cambia testo", r)

# ---- una cartella intera spostata, e quello che c'e' dentro
d = cantieri()
s = stato("Sposta la cartella Cantieri nei Documenti e poi guardaci dentro")
usa(s, azione="sposta", file=["Desktop/Cantieri"], **{"in": "Documenti"})
r = leggi(s, azione="elenca", cartella="Desktop/Cantieri")
ver("preventivo.pdf" in r and "l'avevi gia' spostato tu in Documenti" in r, "elenca la cartella dov'e' adesso", r)
r = leggi(s, azione="leggi", cartella="Desktop/Cantieri", file=["leggere prima.txt"])
ver("testo di leggere prima" in r, "e legge un file li' dentro", r)

# ---- due spostati insieme: detti tutti e due
d = cantieri()
s = stato(CHIEDE)
usa(s, azione="sposta", cartella="Desktop/Cantieri", file=["*.pdf"], **{"in": "Desktop/Cantieri/Carte"})
r = usa(s, azione="sposta", cartella="Desktop/Cantieri", file=["contratto NOCERA.pdf", "preventivo.pdf"], **{"in": "Desktop/Cantieri/Nocera"})
ver({p.name for p in (d / "Nocera").iterdir()} == {"contratto NOCERA.pdf", "preventivo.pdf"} and "sono andato dove stanno adesso" in r, "due insieme", r)
d = cantieri()
usa(s := stato(CHIEDE), azione="sposta", cartella="Desktop/Cantieri", file=["*.pdf"], **{"in": "Desktop/Cantieri/Carte"})
r = usa(s, azione="sposta", cartella="Desktop/Cantieri", file=["*.pdf"], **{"in": "Desktop/Cantieri/Nocera"})
ver("2 file l'hai gia' messo tu in Desktop/Cantieri/Carte" in r and not (d / "Nocera").exists(), "un gruppo intero no: sono gia' a posto, si dice dove", r)

# ---- quando non si segue
d = cantieri()
s = stato(CHIEDE)
usa(s, azione="sposta", cartella="Desktop/Cantieri", file=["preventivo.pdf"], **{"in": "Desktop/Cantieri/Carte"})
(d / "preventivo.pdf").write_text("uno nuovo", encoding="utf-8")
r = leggi(s, azione="leggi", file=["Desktop/Cantieri/preventivo.pdf"])
ver("l'avevi" not in r, "adesso li' ce n'e' un altro: e' quello che ha chiesto", r)
(d / "preventivo.pdf").unlink()
r = F.esegui({"azione": "cestina", "cartella": "Desktop/Cantieri", "file": ["preventivo.pdf"], "prova": True})
ver(not r["ok"] and "l'hai spostata tu" in r["errore"] and (d / "Carte" / "preventivo.pdf").exists(), "per buttarlo non ci va da solo: dice dov'e'", r)
usa(s, azione="annulla")
r = leggi(s, azione="leggi", file=["Desktop/Cantieri/Carte/preventivo.pdf"])
ver("l'avevi" not in r, "dopo «annulla» non c'e' piu' niente da seguire", r)
d = cantieri()
(d / "preventivo.pdf").rename(SC / "preventivo.pdf")
r = F.esegui({"azione": "sposta", "file": ["Desktop/Cantieri/preventivo.pdf"], "in": "Documenti"})
ver(not r["ok"] or "l'avevi" not in str(r), "spostato dall'utente, non da Jack: non dice di averlo spostato lui", r)
# il posto vecchio l'ha preso un altro file, poi spostato anche quello: non si sa quale dei due vuole
d = cantieri()
for dove in ("Carte", "Vecchi"):
    (d / "preventivo.pdf").write_text(f"va in {dove}", encoding="utf-8")
    F.esegui({"azione": "sposta", "file": ["Desktop/Cantieri/preventivo.pdf"], "in": f"Desktop/Cantieri/{dove}"})
r = F.esegui({"azione": "copia", "file": ["Desktop/Cantieri/preventivo.pdf"], "in": "Documenti"})
ver(not (DOC / "preventivo.pdf").exists(), "due diversi partiti dallo stesso posto: non sceglie lui", r)
fine()
