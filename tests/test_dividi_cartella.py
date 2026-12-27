"""«Le foto in Foto, i disegni dwg in Disegni… ma quello che riguarda la casa di Nocera va tutto insieme»: l'AI ha dimenticato i dwg, ha messo le cose di Nocera secondo il tipo e ha detto che era tutto a posto
(app/in_ordine.py, 25/12/2026)."""
from casa_finta import SC, fine, leggi, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

import time

from app import in_ordine as O

CANTIERI = ("Nella cartella Cantieri, sul desktop, ci butto dentro di tutto da mesi. Me la dividi? Le foto in Foto, che c'è già, i disegni dwg in Disegni, i PDF in Carte e i fogli Excel in Conti. Due cose però: quello che "
            "riguarda la casa di Nocera va tutto insieme in una cartella Nocera, di qualunque tipo sia. E «leggere prima» e gli zip non toccarli, restano dove sono.")
NOCERA = {"facciata nocera.jpg", "nocera scala.dwg", "contratto NOCERA.pdf", "conti nocera.xlsx", "relazione.txt"}
DOVE = {"Foto": {"vecchia.jpg", "IMG_2201.jpg", "tetto.png"}, "Disegni": {"pianta piano terra.dwg"}, "Carte": {"preventivo infissi.pdf"}, "Conti": {"ore operai.xlsx"}, "Nocera": NOCERA}
RESTANO = {"leggere prima.txt", "vecchie foto.zip", "appunti.txt"}


def cantieri():
    pulita()
    d = SC / "Cantieri"
    (d / "Foto").mkdir(parents=True)
    (d / "Foto" / "vecchia.jpg").write_bytes(b"x")
    for n in {*NOCERA, *RESTANO, "IMG_2201.jpg", "tetto.png", "pianta piano terra.dwg", "preventivo infissi.pdf", "ore operai.xlsx"}:
        (d / n).write_text({"relazione.txt": "Relazione sulla casa di Nocera, dopo il sopralluogo.", "appunti.txt": "Comprare il silicone e le viti lunghe."}.get(n, "x"), encoding="utf-8")
    return d


def com_e(d):
    return {x.name: {y.name for y in x.iterdir()} for x in d.iterdir() if x.is_dir()}, {x.name for x in d.iterdir() if x.is_file()}


# ---- sotto l'elenco ci sono le chiamate giuste, e bastano loro
d = cantieri()
s = stato(CANTIERI)
r = leggi(s, azione="elenca", cartella="Desktop/Cantieri")
ver("DIVISI DALL'APP" in r and "Non si toccano" in r and "leggere prima.txt" in r.split("Non si toccano")[1] and "appunti.txt" in r.split("Non sono niente")[1], "le chiamate gia' pronte, e che cosa resta", r)
for nome, a in list(s["da_fare_lei"]):
    usa(s, nome, **a)
ver(com_e(d) == (DOVE, RESTANO), "ognuno al posto suo; relazione.txt parla di Nocera dentro", com_e(d))
ver(O.manca(s, "Fatto: ho diviso tutto.") == "", "e alla fine non manca niente", O.manca(s, "Fatto."))

# ---- l'AI parte da sola, senza guardare, e mette le cose di Nocera secondo il tipo
for a in ({"cartella": "Desktop/Cantieri", "file": ["*.pdf"], "in": "Desktop/Cantieri/Carte"}, {"file": ["Desktop/Cantieri/contratto NOCERA.pdf", "Desktop/Cantieri/preventivo infissi.pdf"], "in": "Desktop/Cantieri/Carte"},
          {"cartella": "Desktop/Cantieri", "file": ["facciata nocera.jpg", "tetto.png"], "in": "Desktop/Cantieri/Foto"}):
    d = cantieri()
    prima = com_e(d)
    r = usa(stato(CANTIERI), azione="sposta", **a)
    ver(r.startswith("NON SPOSTATO") and "va in «Nocera»" in r and '"pianta piano terra.dwg"' in r and com_e(d) == prima, f"si ferma, con le chiamate giuste: {a['file']}", r)
d = cantieri()
r = usa(stato(CANTIERI), azione="sposta", cartella="Desktop/Cantieri", file=["vecchie foto.zip", "leggere prima.txt"], **{"in": "Desktop/Cantieri/Carte"})
ver(r.startswith("NON SPOSTATO: questi l'utente non li vuole toccati") and (d / "vecchie foto.zip").exists(), "quello che non voleva toccato", r)
r = usa(s := stato(CANTIERI), azione="sposta", cartella="Desktop/Cantieri", per="tipo", **{"in": "Desktop/Cantieri"})
ver(r.startswith("NON SPOSTATO") and com_e(d)[0] == {"Foto": {"vecchia.jpg"}}, "smistati per tipo, quando ha detto lui come", r)
r = usa(s, azione="sposta", cartella="Desktop/Cantieri", per="tipo", **{"in": "Desktop/Cantieri"})
ver(not r.startswith("NON SPOSTATO: da quello"), "rifatta uguale passa", r)

# ---- le giuste passano, e quelle dimenticate si dicono
d = cantieri()
s = stato(CANTIERI)
for file, dove in ((["IMG_2201.jpg", "tetto.png"], "Foto"), (["preventivo infissi.pdf"], "Carte"), (["ore operai.xlsx"], "Conti"), (sorted(NOCERA), "Nocera")):
    r = usa(s, azione="sposta", cartella="Desktop/Cantieri", file=file, **{"in": f"Desktop/Cantieri/{dove}"})
    ver("Spostati in" in r, f"giusta: {dove}", r)
no = O.manca(s, "Ho diviso tutto, adesso è a posto.", CANTIERI)
ver("Restano fuori 1 file: «pianta piano terra.dwg»" in no and '"in": "Desktop/Cantieri/Disegni"' in no and "pianta piano terra.dwg" in O.verita(s), "ha dimenticato i dwg: si dice", no)

# ---- come lo direbbero altri
NOMI = ["IMG_2201.jpg", "facciata nocera.jpg", "pianta piano terra.dwg", "contratto NOCERA.pdf", "preventivo infissi.pdf", "conti nocera.xlsx", "ore operai.xlsx", "leggere prima.txt", "vecchie foto.zip"]
GIUSTO = {"IMG_2201.jpg": 0, "facciata nocera.jpg": 4, "pianta piano terra.dwg": 1, "contratto NOCERA.pdf": 4, "preventivo infissi.pdf": 2, "conti nocera.xlsx": 4, "ore operai.xlsx": 3}
for frase, cartelle in (
        ("Dividimi la cartella Cantieri: in Foto le foto, in Disegni i dwg, in Carte i pdf, in Conti gli excel. In Nocera tutto quello che riguarda la casa di Nocera. Il file leggere prima lascialo dov'è, e non toccare gli zip", "Foto Disegni Carte Conti Nocera"),
        ("Photos go into Photos, dwg drawings into Drawings, PDFs into Papers and Excel sheets into Accounts in the Cantieri folder. But anything about the Nocera house goes into a Nocera folder, whatever type it is. Don't touch \"leggere prima\" or the zip files.", "Photos Drawings Papers Accounts Nocera"),
        ("Sistema la cartella Cantieri: foto in Foto, dwg in Disegni, pdf in Carte, xlsx in Conti; tutto ciò che c'entra con Nocera, di qualsiasi tipo, in Nocera. Lascia stare gli zip e leggere prima.", "Foto Disegni Carte Conti Nocera"),
        ("Metti in ordine Cantieri: le foto in Foto, i dwg in Disegni, i PDF in Carte, gli Excel in Conti. Crea una cartella Nocera con tutto quello che riguarda Nocera. Non spostare gli zip né «leggere prima».", "Foto Disegni Carte Conti Nocera")):
    c, r = cartelle.split(), O.dividi(frase, NOMI)
    ver({f: c.index(k) for k, ff in r["piano"].items() for f in ff} == GIUSTO and r["fermi"] == ["leggere prima.txt", "vecchie foto.zip"] and O.capite(frase), f"«{frase[:70]}»", r)
r = O.dividi("Riordina la cartella: le foto in Foto, i documenti in Carte, il resto in Varie, e lascia stare le foto della facciata", NOMI)
ver(r["fermi"] == ["facciata nocera.jpg"] and "preventivo infissi.pdf" in r["piano"]["Carte"] and r["piano"]["Foto"] == ["IMG_2201.jpg"] and "vecchie foto.zip" in r["piano"]["Varie"], "«lascia stare le foto della facciata»: solo quelle", r)

# ---- quando le regole non si capiscono tutte, nessuna chiamata pronta
d = cantieri()
s = stato("Dividi la cartella Cantieri: le foto in Foto e i PDF in Carte. Quello che riguarda la casa di Nocera invece tienilo tutto insieme come preferisci tu")
r = leggi(s, azione="elenca", cartella="Desktop/Cantieri")
ver("DIVISI DALL'APP" not in r and not s.get("da_fare_lei"), "dove va Nocera non l'ha detto: decide l'AI", r)
r = usa(s, azione="sposta", cartella="Desktop/Cantieri", file=["*.jpg"], **{"in": "Desktop/Cantieri/Foto"})
ver("Spostati in" in r, "e le sue non si fermano", r)
# una richiesta normale non cambia
d = cantieri()
r = usa(stato("Sposta contratto NOCERA nella cartella Carte dentro Cantieri"), azione="sposta", cartella="Desktop/Cantieri", file=["contratto NOCERA.pdf"], **{"in": "Desktop/Cantieri/Carte"})
ver((d / "Carte" / "contratto NOCERA.pdf").exists(), "un file solo, dove dice lui", r)
for frase, si in (("Smista i Download: le immagini in Immagini scaricate, i programmi in Programmi, i PDF in Documenti scaricati, gli zip lasciali", True),   # adesso «Immagini scaricate» si legge intero (26/12/2026)
                  ("Smista i Download: le immagini in Immagini scaricate dal sito della scuola, i programmi in Programmi", False), ("In Foto metti le foto, in Disegni i dwg, in Carte i pdf, e tutto ciò che è di Nocera in Nocera", True),
                  ("Metti in ordine: foto → Foto, dwg -> Disegni, pdf → Carte", True), ("In Foto vanno le foto, in Disegni vanno i dwg e in Carte vanno i pdf", True), ("Le foto in Foto anche quelle vecchie, i pdf in Carte grazie", True)):
    ver(O.capite(frase) is si and (not si or len(O.regole(frase)) >= 2), f"{'capite' if si else 'non del tutto capite: decide l AI'}: «{frase[:70]}»", [(r["in"], r["parole"], sorted(r["tipo"])[:2]) for r in O.regole(frase)])
mista = {r["in"]: (r["parole"], "pdf" in r["tipo"], r["tutto"]) for r in O.regole("In Foto metti le foto, in Disegni i dwg, in Carte i pdf, e tutto ciò che è di Nocera in Nocera")}
ver(mista.get("Carte") == ([], True, False) and mista.get("Nocera") == (["nocer"], False, True) and len(mista) == 4, "l'ultima detta nell'altro verso", mista)
ver(O.dividi("Dividi Cantieri: foto in Foto, pdf in Carte, e tutto quello di Nocera in Nocera", ["a.pdf", "b.pdf"], {"b.pdf": "Contratto per la casa di Nocera"})["piano"] == {"Carte": ["a.pdf"], "Nocera": ["b.pdf"]}, "«tutto quello di Nocera»: anche se sta scritto dentro")
# ---- «*» dopo aver fatto le cartelle li' dentro: se le porterebbe via, una dentro l'altra (26/12/2026, la cartella dell'uncinetto)
FILO = "Nella cartella Uncinetto sul desktop dividi per bene: gli schemi in Schemi, le fotografie in Foto. La cartella Mercatino non toccarla proprio."
CREATE = {"fatti_pc": [("pc_file_cambia", "{}", "PC1: Spostati in Desktop/Uncinetto/Schemi: 4, controllato che ci siano (cartella creata adesso). «a», «b»."), ("pc_file_cambia", "{}", "PC1: Creata la cartella Desktop/Uncinetto/Foto, controllato.")]}
no = O.con_l_asterisco(CREATE, {"cartella": "Desktop/Uncinetto", "file": ["*"], "in": "Desktop/Uncinetto/Foto"}, FILO)
ver(no.startswith("NON SPOSTATO") and "«Schemi»" in no and "«Foto»" not in no, "«*» verso Foto si porterebbe via Schemi: fermo", no)
ver(O.con_l_asterisco(CREATE, {"file": ["Desktop\\Uncinetto\\*"], "in": "Desktop/Uncinetto/Foto"}, FILO).startswith("NON SPOSTATO"), "lo stesso con la strada scritta nel nome")
ver(O.con_l_asterisco({}, {"cartella": "Desktop/Uncinetto", "file": ["*"], "in": "Desktop/Uncinetto/Foto"}, FILO).startswith("NON SPOSTATO"), "c'e' una cartella da non toccare: «*» prende anche quella")
for a, chiesto, come in (({"cartella": "Desktop/Uncinetto", "file": ["*.pdf"], "in": "Desktop/Uncinetto/Schemi"}, FILO, "«*.pdf» prende solo i pdf"), ({"cartella": "Desktop", "file": ["*"], "in": "Desktop/Vecchi"}, "crea la cartella Vecchi e mettici tutto", "«mettici tutto»"),
                         ({"cartella": "Desktop/A", "file": ["*"], "in": "Desktop/B"}, "sposta tutto da A a B", "«sposta tutto da A a B»"), ({"cartella": "Download", "file": ["*"], "per": "tipo"}, "dividi i download per tipo", "«per tipo» lo fa il PC")):
    ver(O.con_l_asterisco(CREATE if "Uncinetto" in str(a) else {"fatti_pc": [("pc_file_cambia", "{}", "PC1: Creata la cartella Desktop/Vecchi, controllato.")]}, a, chiesto) == "", f"si puo': {come}", O.con_l_asterisco(CREATE, a, chiesto))
for strano in ({}, {"file": None}, {"file": 5, "in": 7}, {"file": ["*"], "cartella": None, "in": None}, {"file": [None, "*"], "in": ["x"]}):
    ver(isinstance(O.con_l_asterisco({"fatti_pc": [("x", None, None)]}, strano, None), str), f"dati storti: {strano}")

# ---- «sposta» con la sola «cartella», ed era l'arrivo (24/12/2026: la stessa chiamata sbagliata quattro volte di fila)
VISTO = {"fatti_pc": [("pc_file_leggi", "{}", "PC1: Desktop/Uncinetto (C:\\Users\\x\\Desktop\\Uncinetto): 1 cartella, 3 file.\n- Foto/ — vuota\n- borsa foto.jpg — 2 KB, oggi\n- presine foto.png — 2 KB, oggi\n- lista.txt — 1 KB, oggi")]}
for a, voluto, come in (({"file": ["borsa foto.jpg", "presine foto.png"], "cartella": "Desktop/Uncinetto/Foto"}, ("Desktop/Uncinetto", "Desktop/Uncinetto/Foto"), "«cartella» era l'arrivo"),
                        ({"file": "Lista.txt", "cartella": "Documenti"}, ("Desktop/Uncinetto", "Documenti"), "anche in un posto tutto diverso"),
                        ({"file": ["borsa foto.jpg"], "cartella": "Desktop/Uncinetto"}, ("Desktop/Uncinetto", None), "stanno proprio li': manca l'arrivo, e lo si chiede"),
                        ({"file": ["borsa foto.jpg"], "cartella": "Uncinetto"}, ("Uncinetto", None), "stanno proprio li', detta corta"),
                        ({"file": ["borsa foto.jpg"], "cartella": "Desktop/Uncinetto", "in": "Desktop/Foto"}, ("Desktop/Uncinetto", "Desktop/Foto"), "c'e' gia' tutto"),
                        ({"file": ["mai vista.jpg"], "cartella": "Desktop/Foto"}, ("Desktop/Foto", None), "un file mai visto: non si indovina"), ({"file": ["*.jpg"], "cartella": "Desktop/Foto"}, ("Desktop/Foto", None), "un gruppo: non si indovina"),
                        ({"cartella": "Desktop/Uncinetto", "per": "tipo"}, ("Desktop/Uncinetto", None), "«per tipo» lo divide il PC"), ({"file": 5, "cartella": None}, (None, None), "dati storti")):
    r = O.con_l_arrivo(VISTO, "sposta", a)
    ver((r.get("cartella"), r.get("in")) == voluto, come, r)
ver(O.con_l_arrivo(VISTO, "cestina", {"file": ["lista.txt"], "cartella": "Documenti"}) == {"file": ["lista.txt"], "cartella": "Documenti"} and O.con_l_arrivo({}, "sposta", {"file": ["lista.txt"], "cartella": "Documenti"}) == {"file": ["lista.txt"], "cartella": "Documenti"},
    "solo per spostare o copiare, e solo se quei file li ha visti")
pulita()
d = SC / "Uncinetto"
d.mkdir(parents=True)
for n in ("borsa foto.jpg", "presine foto.png", "lista.txt"):
    (d / n).write_text("x", encoding="utf-8")
s = stato("Le foto della cartella Uncinetto mettile in Foto, lì dentro")
leggi(s, azione="elenca", cartella="Desktop/Uncinetto")
r = usa(s, azione="sposta", cartella="Desktop/Uncinetto/Foto", file=["borsa foto.jpg", "presine foto.png"])
ver((d / "Foto" / "borsa foto.jpg").exists() and (d / "Foto" / "presine foto.png").exists() and (d / "lista.txt").exists(), "e le due foto ci vanno davvero, al primo colpo", r)

for storto in (None, 5, "in Foto " * 700, "cartella Nocera con " * 300, "tutto quello che riguarda " * 200):
    t = time.time()
    O.regole(storto), O.capite(storto), O.dividi(storto, ["a.pdf"]), O.da_elencare({}, {"file": None}, storto), O.prima({"in_ordine": {"con_regole": True, "va_in": {"a": "B"}, "fermi": [], "file": ["a"], "cartella": "x"}}, {"file": 5 and None})
    ver(time.time() - t < 1.5, f"dati storti: {str(storto)[:24]!r}", time.time() - t)
fine()
