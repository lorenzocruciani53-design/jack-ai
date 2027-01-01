"""I conti e i confronti sui file allegati in chat li fa il programma (accanto_agli_allegati.py). Senza AI, senza rete."""
import io
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
for _n in ("SUPABASE_URL", "SUPABASE_KEY", "SUPABASE_SERVICE_KEY", "GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY", "NVIDIA_API_KEY"):
    os.environ[_n] = ""
from app import accanto_agli_allegati as a  # noqa: E402

fallite = 0


def prova(nome, ok, altro=""):
    global fallite
    fallite += not ok
    print("ok  " if ok else "FAIL", nome, "" if ok else str(altro)[:600])


D = a.Documento
SPESE = "Data;Cosa;Importo\n03/11/2026;spesa;71,35\n09/11/2026;benzina;45,00\n21/11/2026;dentista;280,00\n02/12/2026;regali;120,50\n15/12/2026;luce;88,20\n"
PRIMA = "Nome;Fermata\nGina;Piazza\nLuca;Stazione\nMara;Porto\nIvo;Piazza\n"
DOPO = "Nome;Fermata\nGina;Porto\nLuca;Stazione\nMara;Porto\nNora;Piazza\n"

n = a.note("quanto ho speso in tutto?", [D("spese.csv", SPESE)])
prova("il totale di un CSV", "605,05" in n, n)
n = a.note("quanto ho speso a novembre?", [D("spese.csv", SPESE)])
prova("il totale di un mese", "396,35" in n, n)
n = a.note("che cosa è cambiato fra i due elenchi?", [D("prima.csv", PRIMA), D("adesso.csv", DOPO)])
prova("che cosa è cambiato", "Nora" in n and "Ivo" in n and "Gina" in n, n)
n = a.note("che cosa è cambiato fra i due elenchi?", [D("elenco.csv", PRIMA), D("elenco.csv", DOPO)])
prova("lo stesso nome due volte", "Nora" in n and "Ivo" in n, n)
n = a.note("mio figlio è allergico alla frutta secca: quali ricette può mangiare?", [D("torta.docx", "Torta: farina, uova, nocciole"), D("riso.docx", "Riso, burro, zafferano")])
prova("l'allergia, parola per parola", "nocciole" in n and "riso.docx" in n, n)

prova("letto a metà: nessun conto", a.note("quanto ho speso in tutto?", [D("spese.csv", SPESE, a_meta=True)]) == "")
prova("uno dei due a metà: nessun confronto", "CONFRONTO" not in a.note("che cosa è cambiato?", [D("a.csv", PRIMA), D("b.csv", DOPO, a_meta=True)]))
for che in ("riassumimi questo file", "traducilo in inglese", "ciao", "", "di che parla?"):
    prova(f"«{che}»: niente da contare", a.note(che, [D("spese.csv", SPESE)]) == "", a.note(che, [D("spese.csv", SPESE)]))
prova("un testo senza numeri", a.note("quanto ho speso in tutto?", [D("lettera.txt", "Cara Gina, come stai? Qui tutto bene.")]) == "", a.note("quanto ho speso in tutto?", [D("lettera.txt", "Cara Gina, come stai? Qui tutto bene.")]))

try:
    import openpyxl
    wb = openpyxl.Workbook()
    for r in SPESE.strip().split("\n"):
        c = r.split(";")
        wb.active.append([c[0], c[1], float(c[2].replace(",", ".")) if c[2][0].isdigit() else c[2]])
    b = io.BytesIO()
    wb.save(b)
    from app import attachments
    testo, nota = attachments.parole_del_file(b.getvalue(), "spese.xlsx")
    n = a.note("quanto ho speso in tutto?", [D("spese.xlsx", testo, b.getvalue())])
    prova("il totale di un Excel", "605,05" in n, n)
except ImportError:
    print("salto Excel: manca openpyxl")

M = [{"role": "user", "content": "![spese.csv](/media/aaaa1111.csv) quanto ho speso a novembre?"}, {"role": "assistant", "content": "396,35 euro."}]
n = a.di_prima("e a dicembre quanto ho speso?", M, lambda url: SPESE)
prova("la domanda dopo, sul foglio di prima", "208,70" in n, n)
M2 = [{"role": "user", "content": "![prima.csv](/media/a.csv) ecco l'elenco"}, {"role": "assistant", "content": "Ok"}, {"role": "user", "content": "![adesso.csv](/media/b.csv)"}]
n = a.di_prima("che cosa è cambiato fra i due elenchi?", M2, lambda url: PRIMA if "/a." in url else DOPO)
prova("due file mandati uno dopo l'altro", "Nora" in n, n)
prova("nessun allegato in chat", a.di_prima("quanto ho speso a novembre?", [{"role": "user", "content": "ciao"}], lambda url: SPESE) == "")
chiesti = []
a.di_prima("raccontami una storia", M, lambda url: chiesti.append(url))
prova("se non chiede conti non si apre niente", not chiesti)


def _rotto(url):
    raise OSError("archivio giu'")


prova("l'archivio non risponde", a.di_prima("quanto ho speso?", M, _rotto) == "")
t = time.monotonic()
a.note("che cosa è cambiato, quanto ho speso in tutto e per ogni mese?", [D("a.csv", SPESE * 1500), D("b.csv", SPESE * 1400)])
prova("due fogli grandi restano svelti", time.monotonic() - t < 12, time.monotonic() - t)

# i sottotitoli fuori tempo
from app import file_allegati as f, ritocchi_fogli, sottotitoli  # noqa: E402
SRT = "1\n00:00:01,000 --> 00:00:02,500\nCiao\n\n2\n00:00:05,000 --> 00:00:07,000\nCome stai?\n"
nuovi, detto = f.lavora([("film.srt", "text/plain", SRT.encode())], {"azione": "sottotitoli", "secondi": sottotitoli.di_quanto("i sottotitoli arrivano 3 secondi in ritardo")})
prova("sottotitoli spostati", nuovi[0][0].endswith(".srt") and "00:00:02,000 --> 00:00:04,000" in nuovi[0][2].decode() and "Ciao" not in nuovi[0][2].decode() and "l'ho tolto" in detto, (nuovi, detto))
try:
    f.lavora([("lettera.txt", "text/plain", b"Cara Gina, sono in ritardo")], {"azione": "sottotitoli", "secondi": -3.0})
    prova("una lettera non e' un film", False)
except ritocchi_fogli.AllAI:
    prova("una lettera non e' un film", True)

print("\nTutto a posto." if not fallite else f"\n{fallite} da guardare")
sys.exit(bool(fallite))
