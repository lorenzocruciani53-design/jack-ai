"""«Me lo cambi dappertutto?»: gli altri posti dove c'e' ancora li conta l'app (app/dappertutto.py, 31/12/2026, dal lavoro del minigolf). Una casa vera sul disco e un'AI finta; niente rete."""
from casa_finta import BASE, DOC, F, fine, jack, ver

from app import dappertutto as D

for t in ("me lo cambi nel sito? dappertutto dove sta", "Cambia il telefono in tutte le pagine", "correggi il nome ovunque compare", "aggiorna l'indirizzo in ogni documento", "Change it everywhere", "sostituisci la data in tutti i file", "Cambialo nelle pagine del sito"):
    ver(D.chiesto(t), f"dappertutto: {t}")
for t in ("Cambia il telefono in contatti.html", "Leggi il file e cambia la data", "", None, 7, "Tutte le mattine alle 8 mandami il meteo"):
    ver(not D.chiesto(t), f"non l'ha detto: {t}")
for a, b, voglio in (("ridotto 6 euro", "ridotto 7 euro", ("numero", "6")), ("Ridotto</td><td>6,00 euro", "Ridotto</td><td>7,00 euro", ("numero", "6")), ("ridotto: 6,", "ridotto: 7,", ("numero", "6")), ("Tel. 0773 555061", "Tel. 0773 555099", ("testo", "555061")),
                     ("0773 555061", "0773 555099", ("testo", "555061")), ("Via Roma 5, Gaeta", "Via Milano 8, Gaeta", ("testo", "roma 5")), ("da 6 a 9", "da 7 a 10", None), ("si", "no", None), ("", "x", None), (None, None, None), ("ciao", "ciao", None),
                     ("Vecchio slogan", "", ("testo", "vecchio slogan")), ("1.200 euro", "1.300 euro", ("numero", "1200")), ("6&nbsp;&euro;", "7&nbsp;&euro;", ("numero", "6"))):
    ver(D.che_cosa(a, b) == voglio, f"che cosa cambia: {a!r} -> {b!r}", D.che_cosa(a, b))
CHI = "dal primo gennaio il biglietto ridotto del minigolf passa da 6 a 7 euro, me lo cambi nel sito? dappertutto dove sta, che l'anno scorso ne ho dimenticato uno. solo il ridotto, il resto non si tocca"
SITO = {"index.html": '<meta name="description" content="Minigolf Verdolini: 18 buche, ingresso ridotto 6 euro.">\n<p>Si gioca da <strong>6&nbsp;&euro;</strong> (ridotto), intero 9&nbsp;&euro;.</p>\n',
        "prezzi.html": "<tr><td>Ridotto</td><td>6,00 euro</td></tr>\n<tr><td>Mazza persa</td><td>6,00 euro</td></tr>\n<tr><td>Bambini sotto i 6 anni</td><td>gratis</td></tr>\n",
        "calcolo.js": "const PREZZI = {\n  intero: 9,\n  ridotto: 6,\n  mazza: 6\n};\n", "stile.css": "p { margin: 6px; }\n"}
R_ = D.restano([(n, t.splitlines()) for n, t in SITO.items()], "Ridotto</td><td>6,00", "Ridotto</td><td>7,00", ["<td>Ridotto</td><td>7,00 euro</td>"], CHI)
ver([(f, n) for f, n, _r in R_] == [("index.html", 1), ("index.html", 2), ("prezzi.html", 1), ("calcolo.js", 3)], "tutte quelle del ridotto; la mazza, i bambini e i margini no", R_)
ver(D.restano([("a", ["Ridotto 6 euro"])], "6", "7", ["7 euro"], "cambia 6 in 7 dappertutto") == [], "senza una parola che dica di che cosa si parla non si indovina")
T_ = [("a.html", ["Tel. 0773 555061", "tel:+390773555061", "Fax 0773 555062"]), ("b.txt", ["0773-555061"]), ("c.txt", [None, "", "555061 e basta"])]
ver([(f, n) for f, n, _r in D.restano(T_, "0773 555061", "0773 555099", [], "cambia il telefono")] == [("a.html", 1), ("a.html", 2), ("b.txt", 1), ("c.txt", 3)], "un telefono scritto in tutti i modi", D.restano(T_, "0773 555061", "0773 555099", [], ""))


def rifai(d):
    d.mkdir(parents=True, exist_ok=True)
    for n, t in SITO.items():
        (d / n).write_text(t, encoding="utf-8", newline="\n")
    return d


# ---- sul PC: il risultato del cambio dice dove c'e' ancora
d = rifai(DOC / "sito minigolf")
K = {"cartella": "Documenti/sito minigolf", "file": ["prezzi.html"], "cerca": "Ridotto</td><td>6,00", "testo": "Ridotto</td><td>7,00", "parole_sue": CHI.split()}
r = F.cambia_testo({**K, "dappertutto": True})["testo"]
ver(D.SEGNO in r and all(x in r for x in ("index.html, riga 1", "index.html, riga 2", "calcolo.js, riga 3")) and "mazza" not in r.partition(D.SEGNO)[2].lower() and "stile.css" not in r, "si dicono gli altri posti, con la riga", r)
rifai(DOC / "sito minigolf")
ver(D.SEGNO not in F.cambia_testo(K)["testo"], "se non l'ha chiesto non si dice niente")
(DOC / "contatti.txt").write_text("Tel. 0773 555061\n", encoding="utf-8")
(DOC / "volantino.txt").write_text("Chiama lo 0773-555061\n", encoding="utf-8")
r = F.cambia_testo({"file": ["Documenti/contatti.txt"], "cerca": "0773 555061", "testo": "0773 555099", "dappertutto": True, "parole_sue": []})["testo"]
ver("volantino.txt, riga 1" in r, "anche fra i documenti sciolti", r)

# ---- la richiesta intera: cambia una pagina sola, e vuole chiudere
rifai(DOC / "sito minigolf")
C_ = lambda f, a, b: ("pc_file_cambia", {"azione": "cambia_testo", "cartella": "Documenti/sito minigolf", "file": [f], "cerca": a, "testo": b})  # noqa: E731
r, volte = jack(CHI, [C_("prezzi.html", "Ridotto</td><td>6,00", "Ridotto</td><td>7,00")], "Fatto: ho cambiato il ridotto nel listino.",
                [C_("index.html", "ridotto 6 euro", "ridotto 7 euro"), C_("index.html", "<strong>6&nbsp;&euro;</strong> (ridotto)", "<strong>7&nbsp;&euro;</strong> (ridotto)"), C_("calcolo.js", "ridotto: 6", "ridotto: 7")],
                "Fatto: il ridotto adesso costa 7 euro nel listino, nella pagina principale e nel calcolo.")
detto = [str(m.get("content")) for m in volte[2] if m.get("role") == "user" and D.SEGNO in str(m.get("content"))]
ver(len(detto) == 1 and "calcolo.js, riga 3" in detto[0], "prima di rispondere gli si dice dove c'e' ancora", detto)
ver(not any("ridotto: 6" in (d / n).read_text("utf-8") or "ridotto 6" in (d / n).read_text("utf-8") for n in SITO) and "mazza: 6" in (d / "calcolo.js").read_text("utf-8") and "calcolo" in r["reply"], "e il lavoro finisce davvero", r["reply"][:400])
ver(D.SEGNO not in r["reply"], "all'utente non arriva la nota", r["reply"][:600])
rifai(DOC / "sito minigolf")
r, volte = jack(CHI, [C_("prezzi.html", "Ridotto</td><td>6,00", "Ridotto</td><td>7,00")], "Ho cambiato solo il listino.")
ver(len([1 for m in volte[-1] if m.get("role") == "user" and D.SEGNO in str(m.get("content"))]) == 1, "se insiste lo stesso elenco si ripete una volta sola", len(volte))

# ---- la cartella aperta in Jack Code, con modifica_file
q = rifai(BASE / "sito")
r, volte = jack(CHI, [("modifica_file", {"percorso": "prezzi.html", "vecchio": "Ridotto</td><td>6,00", "nuovo": "Ridotto</td><td>7,00"})], "Fatto.", cartella=str(q))
strumento = "\n".join(str(m.get("content")) for m in volte[1] if m.get("role") == "tool")
ver(all(x in strumento for x in (D.SEGNO, "index.html, riga 1", "index.html, riga 2", "calcolo.js, riga 3")) and "prezzi.html, riga" not in strumento.partition(D.SEGNO)[2], "anche nella cartella aperta", strumento[-900:])
r, volte = jack("Cambia il ridotto da 6 a 7 euro in index.html", [("modifica_file", {"percorso": "index.html", "vecchio": "ridotto 6 euro", "nuovo": "ridotto 7 euro"})], "Fatto.", cartella=str(q))
ver(not any(D.SEGNO in str(m.get("content")) for v in volte for m in v), "un file solo, detto per nome: niente altro")
fine()
