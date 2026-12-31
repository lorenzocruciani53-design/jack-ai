"""«Me lo cambi nel sito?»: il sito sono quei file, e nessuno resta indietro senza dirlo (31/12/2026, dal lavoro del minigolf). Una casa vera sul disco e un'AI finta; niente rete."""
from casa_finta import DOC, F, fine, jack, ver

from app import cambia_parole as C, documenti_suoi as D

SITO = {"index.html": '<meta name="description" content="Minigolf Verdolini: 18 buche, ingresso ridotto 6 euro.">\n<p>Si gioca da <strong>6&nbsp;&euro;</strong> (ridotto), intero 9&nbsp;&euro;.</p>\n',
        "prezzi.html": "<tr><td>Ridotto</td><td>6,00 euro</td></tr>\n<tr><td>Mazza persa</td><td>6,00 euro</td></tr>\n<tr><td>Bambini sotto i 6 anni</td><td>gratis</td></tr>\n",
        "calcolo.js": "const PREZZI = {\n  intero: 9,\n  ridotto: 6,\n  mazza: 6\n};\n", "logo.png": "\x89PNG finto"}
CHI = "dal primo gennaio il biglietto ridotto del minigolf passa da 6 a 7 euro, me lo cambi nel sito? dappertutto dove sta, solo il ridotto eh, il resto non si tocca. I file sono nei Documenti, nella cartella sito minigolf"


def rifai():
    d = DOC / "sito minigolf"
    d.mkdir(parents=True, exist_ok=True)
    for n, t in SITO.items():
        (d / n).write_text(t, encoding="utf-8", newline="\n")
    return d


def cambia(**a):
    try:
        return F.cambia_testo({"cartella": "Documenti/sito minigolf", **a})["testo"]
    except F.Errore as exc:
        return f"NO: {exc}"


# ---- i file di un sito e di un programma si cambiano come gli altri
d = rifai()
r = cambia(file=["calcolo.js"], cerca="ridotto: 6", testo="ridotto: 7")
ver((d / "calcolo.js").read_text("utf-8") == SITO["calcolo.js"].replace("ridotto: 6", "ridotto: 7"), "il file .js cambia, e solo li'", r)
ver(all(e in C.TIPI for e in (".js", ".css", ".py", ".php")) and not any(e in C.TIPI for e in (".bat", ".cmd", ".ps1", ".vbs", ".exe", ".reg")), "quelli che partono da soli con due clic no")
rifai()
r = cambia(file=["index.html", "logo.png"], cerca="ingresso ridotto 6 euro", testo="ingresso ridotto 7 euro")
ver("«logo.png» e' rimasto com'era" in r and "7 euro" in (d / "index.html").read_text("utf-8"), "un file nominato e saltato si dice", r)
r = cambia(cerca="ingresso ridotto 7 euro", testo="ingresso ridotto 8 euro")
ver("logo.png" not in r, "in tutta la cartella le immagini non si nominano", r)

# ---- il numero da solo
rifai()
r = cambia(file=["index.html", "prezzi.html", "calcolo.js"], cerca="6", testo="7")
ver(r.startswith("NO:") and "cose diverse" in r and all((d / n).read_text("utf-8") == t for n, t in SITO.items() if n != "logo.png"), "«6» da solo vuol dire cose diverse: non si cambia niente, e si dice dove sta", r)
ver("Bambini sotto i 6 anni" in r and "ridotto: 6" in r, "con tutte le righe", r)
for righe, bene in ((["costa 6 euro", "sono € 6"], True), (["6 anni", "6 euro"], False), (["ridotto: 6,", "mazza: 6"], False), (["alle 6 del mattino", "alle 6 del mattino"], True), (["6"], True)):
    ver((F._cose_diverse("6", righe) == "") is bene, f"cose diverse? {righe}", F._cose_diverse("6", righe))
ver(F._cose_diverse("480", ["480 euro", "480 metri"]) == "" and F._cose_diverse("6 euro", ["6 euro", "6 euro l'ora"]) == "", "un numero lungo, o con le sue parole, passa")

# ---- chi rifiutava: «me lo cambi nel sito?» e quei file SONO il sito
S = {"chiesto": CHI, "user_message": CHI, "messages": [{"role": "user", "content": CHI}]}
for f in ("index.html", "calcolo.js", "Documenti/sito minigolf/stile.css"):
    ver(D.fermo(S, "cambia_testo", {"file": [f]}) == "", f"si cambia: {f}", D.fermo(S, "cambia_testo", {"file": [f]}))
LETTERA = "Nei Documenti c'è la lettera dove ha scritto le caratteristiche dei giochi. Me li metti nel catalogo? È il programma che ho aperto"
S = {"chiesto": LETTERA, "user_message": LETTERA, "messages": [{"role": "user", "content": LETTERA}]}
ver("NON CAMBIATO" in D.fermo(S, "cambia_testo", {"file": ["lettera.docx"]}), "la lettera da cui si prendono i dati no", D.fermo(S, "cambia_testo", {"file": ["lettera.docx"]}))

# ---- la richiesta intera
rifai()
K = lambda f, a, b: ("pc_file_cambia", {"azione": "cambia_testo", "cartella": "Documenti/sito minigolf", "file": [f], "cerca": a, "testo": b})  # noqa: E731
r, volte = jack(CHI, [K("index.html", "ridotto 6 euro", "ridotto 7 euro"), K("index.html", "<strong>6&nbsp;&euro;</strong> (ridotto)", "<strong>7&nbsp;&euro;</strong> (ridotto)"), K("prezzi.html", "Ridotto</td><td>6,00", "Ridotto</td><td>7,00"),
                      K("calcolo.js", "ridotto: 6", "ridotto: 7")], "Fatto: il ridotto adesso costa 7 euro nella pagina principale, nei prezzi e nel calcolo.")
ver([(d / n).read_text("utf-8") for n in ("index.html", "prezzi.html", "calcolo.js")] == [SITO["index.html"].replace("ridotto 6", "ridotto 7").replace(">6&nbsp;", ">7&nbsp;"), SITO["prezzi.html"].replace("Ridotto</td><td>6", "Ridotto</td><td>7"),
                                                                                         SITO["calcolo.js"].replace("ridotto: 6", "ridotto: 7")], "tutti e tre i file, e solo il ridotto", [str(m.get("content"))[-400:] for m in volte[-1] if m.get("role") == "tool"])
# ---- dal controllo del codice (31/12/2026): l'esempio e' copiato com'e' nel file, e una cartella intera non tocca i programmi
import re as _re  # noqa: E402

from app import file_pc as _F  # noqa: E402

_qui = DOC / "parole"
_qui.mkdir(parents=True, exist_ok=True)
(_qui / "index.html").write_text("<p>Ingresso 6 euro</p>\n<p>Bambini sotto i 6 anni gratis</p>\n<p>Ridotto 6&nbsp;&euro;</p>", encoding="utf-8")


def _prova_f(**a):
    try:
        return str(_F.cambia_testo({"azione": "cambia_testo", **a}).get("testo"))
    except _F.Errore as exc:
        return str(exc)


_e = _prova_f(file=["index.html"], cartella="Documenti/parole", cerca="6", testo="7")
_s = (_re.search(r"per esempio «([^»]*)»", _e) or [None, "?"])[1]
ver(_s in (_qui / "index.html").read_text(encoding="utf-8") and "6 anni" in (_qui / "index.html").read_text(encoding="utf-8"), "«6» sta in frasi che dicono cose diverse: l'esempio si puo' cercare com'e'", _e[:500])
(_qui / "lavoro").mkdir()
(_qui / "lavoro" / "lettera.txt").write_text("Gentile Verdolini, a presto", encoding="utf-8")
(_qui / "lavoro" / "conti.py").write_text("class Verdolini:\n    pass\n", encoding="utf-8")
_e = _prova_f(cartella="Documenti/parole/lavoro", cerca="Verdolini", testo="De Verdolini")
ver("De Verdolini" in (_qui / "lavoro" / "lettera.txt").read_text(encoding="utf-8") and "class Verdolini:" in (_qui / "lavoro" / "conti.py").read_text(encoding="utf-8") and "conti.py" in _e, "in una cartella intera i programmi non si toccano, e si dice", _e[:500])
fine()
