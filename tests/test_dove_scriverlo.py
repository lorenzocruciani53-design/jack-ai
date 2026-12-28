"""Un file nuovo va nella cartella che ha detto l'utente, anche se l'AI non la scrive (app/dove_scriverlo.py, 26/12/2026). Con le cartelle vere (finte) di file_pc, senza AI."""
import casa_finta as H  # noqa: I001 - per prima: vuota le chiavi
from casa_finta import DOC, SC, fine, jack, pulita, stato, usa, ver

import time

from app import dove_scriverlo as D

M = ("Per la mostra mi servono i cartellini da mettere sotto i quadri. L'elenco delle opere è opere.xlsx, nella cartella Mostra dei Documenti. Per ogni opera fai un file di testo dentro la cartella Cartellini, che è già lì, "
     "con il titolo come nome del file e dentro quattro righe: titolo, autore, tecnica, misure. Se di un'opera manca la tecnica o mancano le misure, il cartellino non farlo: scrivi il titolo e che cosa manca in un file mancanti.txt, nella cartella Mostra.")
for a, chiesto, attese in (
        ({"file": "Il cortile.txt"}, M, ["Cartellini"]), ({"file": ["mancanti.txt"]}, M, ["Mostra"]), ({"file": "Desktop/Vento.txt"}, M, ["Cartellini"]), ({"file": "x.txt", "cartella": "Desktop"}, M, ["Cartellini"]),
        ({"file": "Documenti/Vento.txt"}, M, []), ({"file": "x.txt", "cartella": "Mostra"}, M, []), ({"file": "Desktop/Prove/Vento.txt"}, M, []),
        ({"file": "a.txt"}, "Leggi le ricevute nella cartella Buste paga dei Documenti e scrivi un file di testo nella cartella Conti di casa 2026", ["Conti di casa 2026", "Conti di casa", "Conti"]),
        ({"file": "torta.txt"}, "crea un file di testo nella cartella «Ricette della nonna» con la torta", ["Ricette della nonna", "Ricette"]), ({"file": "list.txt"}, "Write a text file with the list in the folder Trips", ["Trips"]),
        ({"file": "adressen.txt"}, "Schreib die Adressen in eine Textdatei im Ordner Kunden", ["Kunden"]), ({"file": "liste.txt"}, "Crée un fichier texte avec la liste dans le dossier Voyages", ["Voyages"]),
        ({"file": "elenco.txt"}, "Fammi un elenco dei file nella cartella Foto", []), ({"file": "riassunto.txt"}, "scrivi un riassunto dei verbali che stanno nella cartella Riunioni", []), ({"file": "nota.txt"}, "Scrivi una nota sul desktop con il codice del wifi", []),
        ({"file": "x.txt"}, "I verbali in un file nella cartella Verbali e le note in un file nella cartella Note", []), ({"file": "x.txt"}, "non scrivere il file nella cartella Vecchi", []),
        ({"file": "x.txt"}, "salvami questa ricetta in un file nella cartella che sta nei Documenti", []), ({"file": "Desktop/x.txt"}, "Scrivi un file sul desktop, non nella cartella Vecchi", []), ({"file": "x.txt"}, "che cosa c'è nella cartella Vecchi?", []),
        ({"file": "x.txt"}, "Scrivi un file sul desktop, non nella cartella Vecchi", []), ({"file": "bolle.txt"}, "Scrivimi sul desktop un file bolle.txt con il riassunto delle bolle, che sono nei Documenti nella cartella Consegne", []),
        ({"file": "x.py"}, "scrivi uno script che sposta i file della cartella documenti in sottocartelle per mese", []), ({"file": "conto.txt"}, "Crea un file di testo nella cartella Fatture nuove con il conto: 12 + 30", ["Fatture nuove con il conto", "Fatture nuove", "Fatture"]),
        ({"file": "x.txt"}, "salva il file nella cartella Lavoro sul desktop", ["Lavoro sul desktop", "Lavoro"])):
    ver(D.cartelle(a, chiesto) == attese, f"{a} «{chiesto[-60:]}»", D.cartelle(a, chiesto))
for esito, li in (({"ok": True, "testo": "PC1: Documenti/Mostra/Cartellini (C:\\Users\\x\\Documents\\Mostra\\Cartellini): 2 file.\n- a.txt"}, "Documenti/Mostra/Cartellini"), ({"ok": True, "testo": "Documenti/Mostra (/home/x/Documenti/Mostra): 1 cartella, 1 file."}, "Documenti/Mostra"),
                  ({"ok": True, "testo": "Desktop/Conti (di casa) (C:\\x): vuota."}, "Desktop/Conti (di casa)"), ({"ok": False, "errore": "Non trovo una cartella"}, ""), (None, ""), ({"ok": True, "testo": None}, "")):
    ver(D.percorso(esito) == li, f"dove sta davvero: {str(esito)[:60]}", D.percorso(esito))

# ---- col computer finto
pulita()
CARTELLINI = DOC / "Mostra" / "Cartellini"
CARTELLINI.mkdir(parents=True)
(CARTELLINI / "Notturno.txt").write_text("NOTTURNO", encoding="utf-8")
s = stato(M)
r = usa(s, azione="scrivi", file="Il cortile.txt", testo="Il cortile\nAldo Renzi\nacquerello\n30 x 40 cm")
ver((CARTELLINI / "Il cortile.txt").exists() and not list(SC.glob("*.txt")), "il cartellino va in Cartellini, e non sul Desktop", r)
r = usa(s, azione="scrivi", file="Desktop/E adesso?.txt", testo="E adesso?\nLivia Sarti\ntecnica mista")
ver(len(list(CARTELLINI.glob("E adesso*.txt"))) == 1 and not list(SC.glob("*.txt")), "anche con «Desktop» messo tanto per mettere, e col punto di domanda", r)
r = usa(s, azione="scrivi", file="mancanti.txt", testo="Ritratto di Nora: manca la tecnica")
ver((DOC / "Mostra" / "mancanti.txt").exists() and not (CARTELLINI / "mancanti.txt").exists(), "«mancanti.txt, nella cartella Mostra» va in Mostra", r)
r = usa(s, azione="scrivi", cartella="Documenti/Mostra", file="note.txt", testo="una cosa mia")
ver((DOC / "Mostra" / "note.txt").exists(), "se la dice la chiamata vale quella", r)
s = stato("Crea un file di testo nella cartella Fatture nuove con il conto: 12 + 30")
r = usa(s, azione="scrivi", file="conto.txt", testo="42")
ver((SC / "conto.txt").exists(), "se quella cartella non c'e' si fa come prima", r)
usa(s, azione="crea_cartella", **{"in": "Documenti/Fatture nuove"})
r = usa(s, azione="scrivi", file="conto due.txt", testo="42")
ver((DOC / "Fatture nuove" / "conto due.txt").exists(), "e appena c'e' ci va", r)
# ---- «mettili in una cartella Agende», e non c'e' ancora: nasce accanto ai file (26/12/2026)
(DOC / "agenda gennaio.txt").write_text("x", encoding="utf-8")
(DOC / "agenda febbraio.txt").write_text("y", encoding="utf-8")
s = stato("Metti le due agende dei Documenti in una cartella Agende")
r = usa(s, azione="sposta", file=["agenda gennaio.txt", "agenda febbraio.txt"], cartella="Documenti", **{"in": "Agende"})
ver(sorted(x.name for x in (DOC / "Agende").glob("*")) == ["agenda febbraio.txt", "agenda gennaio.txt"], "una cartella nuova detta dall'utente si crea da sola", r)
r = usa(stato("Metti a posto le agende dei Documenti"), azione="copia", file=["Documenti/Agende/agenda gennaio.txt"], **{"in": "Archivio vecchio"})
ver("Non trovo una cartella" in r and not (DOC / "Archivio vecchio").exists() and not (DOC / "Agende" / "Archivio vecchio").exists(), "se non l'ha detta lui, no", r)

# ---- «Portoncino/Scaduti», e Portoncino sta nei Documenti: un PC non ancora aggiornato non ci arrivava, e l'AI passava al prompt dei comandi (26/12/2026)
_vero, VECCHIO = H.collegamento_pc.chiedi, [False]
NOTE = ("desktop", "documenti", "download")


async def _pc_vecchio(utente, pc, azione, a=None, attesa=0, **k):
    """Come rispondeva file_pc.py prima: una cartella dentro a un'altra la cercava solo sotto Desktop, Documenti e Download."""
    v = [str(x) for x in [a.get("in") or a.get("cartella"), *(a.get("nomi") if isinstance(a.get("nomi"), list) else [])] if x and ("/" in str(x) or "\\" in str(x))] if VECCHIO[0] and a and a.get("azione") in ("crea_cartella", "sposta", "copia") else []
    male = next((x for x in v if ":" not in x and x.replace("\\", "/").split("/")[0].lower() not in NOTE), None)
    if male:
        x = male.replace("\\", "/")
        return {"ok": False, "errore": f"Non trovo una cartella «{x}» in Desktop, Download, Documenti, Immagini, Musica, Video. Per crearla scrivi dove, es. «Desktop/{x}»."}
    return await _vero(utente, pc, azione, a, attesa=attesa, **k)

H.collegamento_pc.chiedi = _pc_vecchio
AMBRA = ("Nei Documenti c'è la cartella Portoncino, coi preventivi per la porta d'ingresso nuova. Quelli scaduti spostali in una cartella Scaduti, sempre lì dentro.")
for vecchio in (True, False):
    VECCHIO[0] = vecchio
    for a in ({"in": "Portoncino/Scaduti"}, {"in": "Portoncino\\Scaduti"}, {"nomi": ["Portoncino/Scaduti"]}, {"cartella": "Portoncino/Scaduti/"}):
        pulita()
        (DOC / "Portoncino").mkdir()
        r = usa(stato(AMBRA), azione="crea_cartella", **a)
        ver((DOC / "Portoncino" / "Scaduti").is_dir() and not (SC / "Portoncino").exists() and not list((DOC / "Portoncino" / "Scaduti").iterdir()), f"crea_cartella {a}: dentro a quella che c'e'{', col PC vecchio' if vecchio else ''}", r)
VECCHIO[0] = True
pulita()
(DOC / "Portoncino").mkdir()
(DOC / "Portoncino" / "preventivo.txt").write_text("x", encoding="utf-8")
r = usa(stato(AMBRA), azione="sposta", cartella="Portoncino", file=["preventivo.txt"], **{"in": "Portoncino/Scaduti"})
ver((DOC / "Portoncino" / "Scaduti" / "preventivo.txt").exists(), "anche spostandoci subito i file", r)
pulita()
(DOC / "Portoncino").mkdir()
(SC / "Portoncino").mkdir()
r = usa(stato(AMBRA), azione="crea_cartella", **{"in": "Portoncino/Scaduti"})
ver(r.startswith("Errore") and not list(DOC.rglob("Scaduti")) and not list(SC.rglob("Scaduti")), "due cartelle con quel nome: non si indovina", r)
pulita()
r = usa(stato(AMBRA), azione="crea_cartella", **{"in": "Portoncino/Scaduti"})
ver(r.startswith("Errore") and not list(DOC.rglob("*")) and not list(SC.rglob("*")), "se la prima non c'e' non si crea niente", r)
r = usa(stato("Crea una cartella Scaduti"), azione="crea_cartella", **{"in": "Scaduti"})
ver(not list(DOC.rglob("*")), "un nome solo non dice dove: decide il PC, come prima", r)
VECCHIO[0], H.collegamento_pc.chiedi = False, _vero
for errore, atteso in (("Non trovo una cartella «Casa/2026» in Desktop, Documenti. Per crearla scrivi dove, es. «Desktop/Casa/2026».", ("Casa/2026", "Casa")), ("Non trovo una cartella «Casa\\Bollette\\2026» in Desktop. Per crearla scrivi dove: «Documenti/Casa/Bollette/2026».", ("Casa\\Bollette\\2026", "Casa/Bollette")),
                       ("Non trovo una cartella «Casa» in Desktop. Per crearla scrivi dove, es. «Desktop/Casa».", None), ("Non trovo una cartella «Casa/2026» in Desktop, Documenti.", None), ("Ci sono piu' cartelle «Casa»: Desktop/Casa, Documenti/Casa.", None), ("Non trovo una cartella «../Casa» in Desktop. Per crearla scrivi dove, es. «x».", None)):
    ver(D.da_creare_dentro("crea_cartella", {"ok": False, "errore": errore}) == atteso, f"la cartella che ci deve essere gia': {atteso}", D.da_creare_dentro("crea_cartella", {"ok": False, "errore": errore}))
ver(D.da_creare_dentro("leggi", {"ok": False, "errore": "Non trovo una cartella «Casa/2026» in Desktop. Per crearla scrivi dove, es. «x»."}) is None and D.da_creare_dentro("crea_cartella", {"ok": True}) is None and D.da_creare_dentro("crea_cartella", None) is None, "solo per chi le crea, e solo se non e' riuscito")
ver(D.col_percorso({"azione": "crea_cartella", "in": "Desktop"}, "Casa/2026", "Documenti/Casa") is None, "se nella chiamata non c'e', non si tocca")
for storto in ("Non trovo una cartella «" * 3000, "Non trovo una cartella «a/b»" + " x" * 20000, "/" * 9000, "«" * 9000 + "»"):
    t = time.process_time()
    D.da_creare_dentro("crea_cartella", {"ok": False, "errore": storto}), D.col_percorso({"in": storto, "nomi": [storto] * 5}, storto, "x")
    ver(time.process_time() - t < 1.5, f"errori storti: {storto[:24]!r}", time.process_time() - t)
_PO = "Nei Documenti c'è la cartella Portoncino, coi preventivi. Quelli scaduti spostali in una cartella Scaduti, sempre lì dentro. Con quelli validi fammi un foglio."
_LE = {"documenti_letti": {"Documenti/Portoncino/a.pdf": "x", "Documenti/Portoncino/b.pdf": "y"}}
for azione_, a_, chiesto_, st_, atteso_ in (
        ("crea_cartella", {"cartella": "Scaduti"}, _PO, _LE, {"cartella": "Documenti/Portoncino/Scaduti"}), ("crea_cartella", {"cartella": "Desktop/Scaduti"}, _PO, _LE, {"cartella": "Documenti/Portoncino/Scaduti"}),
        ("sposta", {"in": "Desktop/Scaduti", "file": ["a.pdf"]}, _PO, _LE, {"in": "Documenti/Portoncino/Scaduti", "file": ["a.pdf"]}), ("sposta", {"in": "Scaduti"}, _PO, _LE, {"in": "Documenti/Portoncino/Scaduti"}),
        ("sposta", {"in": "Documenti/Scaduti"}, _PO, _LE, None), ("sposta", {"in": "Desktop/Vecchi"}, _PO, _LE, None), ("crea_cartella", {"cartella": "Portoncino", "nome": "Scaduti"}, _PO, _LE, None),
        ("sposta", {"in": "Desktop/Scaduti"}, "Quelli scaduti spostali in una cartella Scaduti sul desktop, lì dentro ci metto anche gli altri.", _LE, None), ("sposta", {"in": "Desktop/Scaduti"}, "Quelli scaduti spostali in una cartella Scaduti.", _LE, None),
        ("sposta", {"in": "Desktop/Scaduti"}, _PO, {"documenti_letti": {"Documenti/A/a.pdf": "x", "Download/b.pdf": "y"}}, None), ("sposta", {"in": "Desktop/Scaduti"}, _PO, {}, None), ("cestina", {"in": "Desktop/Scaduti"}, _PO, _LE, None), ("sposta", {"in": ["Scaduti"]}, None, _LE, None)):
    ver(D.li_dentro(st_, azione_, a_, chiesto_) == (atteso_ or a_), f"«sempre li' dentro»: {azione_} {a_} {str(chiesto_)[-50:]}", D.li_dentro(st_, azione_, a_, chiesto_))
for storto in (None, 5, "nella cartella " * 400, "fai un file nella cartella A " * 250, "«" * 6000):
    t = time.process_time()
    D.cartelle({"file": "x.txt"}, storto), D.cartelle({"file": storto}, M), D.cartelle({"file": "x.txt", "cartella": storto}, M), D.percorso({"ok": True, "testo": str(storto)})
    ver(time.process_time() - t < 1.5, f"dati storti: {str(storto)[:24]!r}", time.process_time() - t)
fine()
