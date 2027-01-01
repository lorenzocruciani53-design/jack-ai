"""«Scritto bello grande, che ci vede poco»: lo fa il codice, in Word e in PDF (app/scritto_grande.py). Nomi inventati."""
import io
import os
import re
import sys
from pathlib import Path

os.environ.update({k: "" for k in ("SUPABASE_URL", "SUPABASE_KEY", "OPENROUTER_API_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "GOOGLE_API_KEY")}, SECRET_KEY="t")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from docx import Document  # noqa: E402

from app import ai_router as R, documenti, scritto_grande as G  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print(("OK   " if ok else "FAIL ") + nome + ("" if ok else f"   -> {str(extra)[:900]}"))


for t in ("Fai un foglietto coi numeri utili, scritto bello grande che nonno ci vede poco", "mettili in un Word con caratteri grandi", "scrivilo in grande", "Un cartello con lettere grandi", "un foglio in Word, mia zia non ci vede bene", "falla in large print",
          "stampato in grande", "un avviso che si legga da lontano", "mi fai la lista con le scritte più grandi?", "in großer Schrift bitte"):
    ver(G.vuole(t), f"vuole grande: {t}")
for t in ("Scrivi una lettera al grande magazzino", "Un testo sui grandi laghi", "Scritto non troppo grande", "il preventivo per la casa grande", "mi serve un documento di grande impatto", "Non vedo il file, dove sta?", "la foto è troppo grande", "Un Word con le ricette", None, 3):
    ver(not G.vuole(t), f"non lo vuole: {t}")
A = {"titolo": "Orari &lt;-&gt; mercato", "sezioni": [{"titolo": "Andata", "testo": "Scritto grande per chi ci vede poco.\n\n- 7.30 dalla piazza\n- 9.00 dal ponte"}], "tabella": [["Ora", "Da dove"], ["7.30", "Piazza &amp; ponte"]]}
S = lambda t: {"messages": [{"role": "user", "content": t}], "chiesto": t, "user_message": t}  # noqa: E731


def fatto(chiesto, formato):
    a, _nota, no = R._ripulito_prima(S(chiesto), {"formato": formato, **A})
    return a, documenti.crea(formato, a["titolo"], a["sezioni"], None, a["tabella"])[1]


a, dati = fatto("Un foglietto in Word con gli orari, scritto bello grande", "word")
d = Document(io.BytesIO(dati))
ver(d.styles["Normal"].font.size.pt == 20 and d.styles["Heading 1"].font.size.pt > 20 and all(r.font.size is None for p in d.paragraphs for r in p.runs), "in Word: 20 punti il testo, di più i titoli", d.styles["Normal"].font.size.pt)
ver(a["titolo"] == "Orari - mercato" and not any("Scritto grande" in p.text for p in d.paragraphs) and "7.30 dalla piazza" in "\n".join(p.text for p in d.paragraphs) and "Piazza & ponte" in d.tables[0].cell(1, 1).text, "il titolo è pulito e la richiesta non diventa una riga del foglio", a)
a, dati = fatto("Un foglietto in Word con gli orari", "word")
ver(Document(io.BytesIO(dati)).styles["Normal"].font.size.pt == 11, "senza chiederlo resta com'era, anche subito dopo")
_a, grande = fatto("Un PDF con gli orari, scritto grande", "pdf")
_a, normale = fatto("Un PDF con gli orari", "pdf")
misure = lambda x: sorted({float(m) for m in re.findall(rb"/F\d ([\d.]+) Tf", x)})  # noqa: E731
ver(misure(normale) == [9.5, 11, 14, 20] and min(misure(grande)) >= 17, "e in PDF", (misure(normale), misure(grande)))
lungo = {"titolo": "X", "sezioni": [{"titolo": "", "testo": "parola " * 4000}], "tabella": [["a", "b"], ["c " * 3000, "d"]]}
documenti.SCALA.set(1.8)
ver(len(documenti.crea("pdf", "X", lungo["sezioni"], None, lungo["tabella"])[1]) > 5000, "un testo lungo coi caratteri grandi va su più pagine")
documenti.SCALA.set(1.0)
a, *_ = G.pulito(S("scrivi un file html con la parola &lt;b&gt;"), {"testo": "&lt;b&gt;"})
ver(a["testo"] == "&lt;b&gt;", "se si parla di codice i segni restano")
for strano in ({}, {"testo": None, "sezioni": 3, "titolo": None}, {"sezioni": [[["x"]]]}):
    ver(G.pulito({}, strano)[2] == "", f"regge {strano}")
print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
