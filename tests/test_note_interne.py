"""L'avviso della tombola da appendere in bacheca non ha la sezione «Note per l'allestimento» (2/1/2027, AI vera)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docx  # noqa: E402
from casa_finta import CASA, DOWN, fine, jack, ver  # noqa: E402

from app import note_interne as N  # noqa: E402

CHIEDE = "Ornella mi ha mandato un messaggio per la tombola dell'associazione, messaggio ornella.txt nei Download. Fai l'avviso in Word da appendere in bacheca, mettilo sul desktop."
SEZ = [{"titolo": "TOMBOLA DELL'ASSOCIAZIONE", "testo": "Sabato 16 gennaio 2027, dalle 18\nPalestra della scuola, cortile di via dei Tigli 4\nCartelle: 1 euro"},
       {"titolo": "Note per l'allestimento", "testo": "La palestra è occupata dalla pallavolo fino alle 17:30. Non mettere nulla prima di quell'orario."}]


def toglie(chiesto, a):
    nuovi, nota, no = N.pulito({"user_message": chiesto, "chiesto": chiesto}, a)
    return nuovi, nota, no


n, nota, no = toglie(CHIEDE, {"formato": "word", "sezioni": SEZ})
ver(len(n["sezioni"]) == 1 and "pallavolo" in nota and not no, "via la sezione per chi organizza", n)
ver(len(SEZ) == 2, "quella di partenza resta com'era")
import json  # noqa: E402

n, nota, _ = toglie(CHIEDE, {"formato": "word", "sezioni": json.dumps(SEZ)})
ver(len(n["sezioni"]) == 1 and nota, "anche scritta come testo")
for t in ("Note per gli organizzatori", "Note interne", "Appunti per l'organizzazione", "Promemoria per chi allestisce", "**Nota per lo staff**", "Note per te", "Indicazioni per chi monta"):
    ver(N._e_per_chi_organizza(t), f"per chi organizza: {t}")
for t in ("Note", "Note per i partecipanti", "Informazioni per i genitori", "Indicazioni per arrivare", "Note per chi viene in auto", "Informazioni utili", "Promemoria per i soci", "Appuntamento per lo staff e per tutti", "Note per teatro", "Organizzazione", "Per me: la pizza",
          "Note per chi ha bambini piccoli", "Note per chi prepara un dolce e vuole portarlo con se' alla festa di tutti i soci"):
    ver(not N._e_per_chi_organizza(t), f"per tutti: {t}")
for frase in ("Scrivimi un avviso con anche le note per lo staff", "Fammi una lettera per il condominio", "Prepara la scheda della riunione del direttivo", "fai l'avviso e sotto metti gli appunti per chi allestisce la sala", "Fai un volantino per cercare volontari"):
    ver(toglie(frase, {"formato": "word", "sezioni": SEZ})[1] == "", f"non si tocca: {frase}")
T = "# Tombola\nSabato 16, ore 18\n\n## Note per l'allestimento\nPalestra occupata fino alle 17:30.\n\n## Come arrivare\nVia dei Tigli 4"
n, nota, _ = toglie(CHIEDE, {"formato": "word", "testo": T})
ver("17:30" not in n["testo"] and "Come arrivare" in n["testo"] and "Via dei Tigli" in n["testo"], "nel testo unico: via solo quella parte", n)
n, nota, _ = toglie(CHIEDE, {"formato": "word", "sezioni": [SEZ[1]]})
ver(len(n["sezioni"]) == 1 and not nota, "se non resta niente, non si tocca")

DOWN.mkdir(exist_ok=True)
(DOWN / "messaggio ornella.txt").write_text("La tombola è sabato 16 gennaio alle 18, in palestra, via dei Tigli 4. Prima delle 17:30 c'è la pallavolo.", encoding="utf-8")
r, volte = jack(CHIEDE, [("pc_file_leggi", {"azione": "leggi", "file": ["Download/messaggio ornella.txt"]})], [("crea_file", {"formato": "word", "titolo": "Avviso tombola", "sezioni": SEZ})], *["Ecco l'avviso, è sul desktop."] * 4)
f = next(iter((CASA / "Desktop").glob("Avviso tombola*.docx")), None)
testo = "\n".join(p.text for p in docx.Document(f).paragraphs) if f else ""
ver(f and "16 gennaio" in testo and "allestimento" not in testo and "pallavolo" not in testo, "nel Word vero non c'e'", testo)
fine()
