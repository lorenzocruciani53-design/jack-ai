"""Il ragionamento grezzo di certi modelli gratuiti (<think>…</think>, <thought>…</thought>) non arriva mai
all'utente: ne' in diretta (a pezzi) ne' nelle risposte intere. Il testo normale esce subito."""
import os
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="")
import pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app.provider_ai import FiltroPensieri, togli_pensieri

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

CASI = {"<thought>calcolo 17*3\n= 51</thought>\n51": "51", "<think>hmm</think>Ciao!": "Ciao!",
        "  <THINK>a</THINK>  Ok": "Ok", "<thinking>x</thinking>Si'": "Si'", "Normale <b>html</b>": "Normale <b>html</b>",
        "Uso il tag <think> nel codice": "Uso il tag <think> nel codice", "51": "51", "<ul><li>x</li></ul>": "<ul><li>x</li></ul>",
        "<thought>mai chiuso": ""}
for testo, atteso in CASI.items():
    chk(f"intera: {testo[:30]!r}", togli_pensieri(testo) == atteso, togli_pensieri(testo))
    rotti = []
    for _ in range(30):
        f, fuori, i = FiltroPensieri(), "", 0
        while i < len(testo):
            n = random.randint(1, 5); fuori += f.metti(testo[i:i + n]); i += n
        fuori += f.fine()
        if fuori.strip() != atteso:
            rotti.append(fuori)
    chk(f"in diretta: {testo[:30]!r}", not rotti, rotti[:1])
chk("chiusura senza apertura", togli_pensieri("ragiono...</think>Risposta") == "Risposta")
f = FiltroPensieri()
chk("il testo normale esce subito", f.metti("Ciao") == "Ciao")
f = FiltroPensieri(); f.metti("<think>sto pensando")
chk("mentre pensa lo dice", f.pensa)
f.fine()
chk("pensiero mai chiuso: niente risposta, e si sa", f.aperto)
print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
