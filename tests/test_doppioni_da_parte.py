"""«Trova i file proprio uguali e lasciamene uno solo; le copie in più mettile in una cartella Doppioni sul desktop» (1/1/2027): l'AI guardava i nomi, e spostava anche un file unico che si chiamava «lettura (1)»."""
from casa_finta import DOC, SC, fine, jack, pulita, ver
from app import pronti_file as P

CHIEDE = ("Faccio la maestra e la mia cartella Scuola, nei Documenti, è piena di file doppi, sparsi nelle sottocartelle e a volte con un altro nome. Mi trovi quelli che sono proprio uguali e me ne lasci uno solo per ognuno? "
          "Le copie in più non cancellarle, mettile in una cartella Doppioni sul desktop, che prima ci guardo io. Attenta che certi si chiamano uguali ma dentro sono diversi, quelli lasciali dove sono.")
ver(P.da_parte(CHIEDE) == {"cartella": "Documenti/Scuola", "in": "Desktop/Doppioni", "anche_dentro": True}, "si capisce dove stanno e dove vanno", P.da_parte(CHIEDE))
for t, vuole in (("Nella cartella Vacanze delle Immagini ci sono foto doppie: spostale in una cartella Copie sul desktop", ("Immagini/Vacanze", "Desktop/Copie")), ("cerca i duplicati nella cartella Musica e mettili nella cartella «Da buttare» nei Documenti", ("Musica", "Documenti/Da buttare")),
                 ("le foto doppie nei Download raccoglile in una cartella chiamata Ripetute", ("Download", "Download/Ripetute")), ("Butta i doppioni nella cartella Scuola dei Documenti", None), ("sposta la cartella Doppioni sul desktop", None), ("quali foto doppie ho nelle Immagini?", None),
                 ("togli i doppioni dall'elenco e mettili in una cartella Vecchi", None), ("nelle Immagini butta i file doppi e metti le foto di agosto in una cartella Mare", None), ("", None), (None, None)):
    d = P.da_parte(t)
    ver((d and (d["cartella"], d["in"])) == vuole, f"{t}", d)


def casa():
    pulita()
    d = DOC / "Scuola"
    for dove, che in {"Italiano/dettato.txt": "foglie", "Italiano/lettura.txt": "il gatto", "Italiano/lettura (1).txt": "il gatto e il topo", "Italiano/scheda.txt": "nomi", "Matematica/scheda.txt": "problemi", "Matematica/tabelline.txt": "6x7", "Matematica/tabelline (1).txt": "6x7", "Vecchi/tabelline - Copia.txt": "6x7",
                      "Vecchi/dettato.txt": "foglie", "Vecchi/da sistemare/scheda.txt": "problemi", "gita.txt": "museo", "elenco.txt": "anna", "elenco (1).txt": "anna"}.items():
        (d / dove).parent.mkdir(parents=True, exist_ok=True)
        (d / dove).write_text(che * 30, encoding="utf-8")
    return d


def prova(nome, *mosse):
    d = casa()
    r, volte = jack(CHIEDE, *mosse, *["Fatto: le copie in più sono nella cartella Doppioni sul desktop, in Scuola ne è rimasta una per ognuno."] * 4)
    resta = sorted(p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file())
    via = sorted(p.name for p in (SC / "Doppioni").iterdir()) if (SC / "Doppioni").is_dir() else []
    dentro = [(d / x).read_text(encoding="utf-8") for x in resta]
    ver(len(via) == 5 and len(resta) == 8 and len(set(dentro)) == 8 and "Italiano/lettura (1).txt" in resta and "Italiano/lettura.txt" in resta, f"{nome}: uno per ognuno, e quelli diversi fermi", (resta, via))
    return r, volte


S = "Documenti/Scuola/"
prova("l'AI guarda i nomi", [("pc_file_leggi", {"azione": "elenca", "cartella": "Documenti/Scuola"})], [("pc_file_cambia", {"azione": "sposta", "file": [S + "Italiano/lettura (1).txt", S + "Matematica/tabelline (1).txt"], "in": "Desktop/Doppioni"})])
prova("l'AI usa la chiamata pronta", [("pc_file_cambia", {"azione": "sposta", "cartella": "Documenti/Scuola", "file": ["doppioni"], "in": "Desktop/Doppioni", "anche_dentro": True})])
r, volte = prova("l'AI le butta nel cestino, poi no", [("pc_file_cambia", {"azione": "cestina", "file": [S + "Vecchi/dettato.txt"]})], [("pc_file_cambia", {"azione": "sposta", "cartella": "Documenti/Scuola", "file": ["doppioni"], "in": "Desktop/Doppioni", "anche_dentro": True})])
ver("le vuole da parte" in str(volte), "il cestino si ferma")
casa()
r, volte = jack("Butta i doppioni nella cartella Scuola dei Documenti", [("pc_file_cambia", {"azione": "cestina", "cartella": "Documenti/Scuola", "file": ["doppioni"]})], *["Fatto: il doppione è nel cestino."] * 3)
ver("non quelli nelle cartelle dentro" in str(volte), "se ha guardato solo lì, si dice", [m["content"][:300] for m in volte[-1] if m.get("role") == "tool"])
fine()
