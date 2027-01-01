"""Capitali, prefissi, sigle delle province (app/luoghi.py, 1/1/2027). Senza AI e senza rete."""
import pathlib
import re
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import luoghi as L  # noqa: E402

male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:600])


d = L._dati()
chk("i dati: 110 province, piu' di 140 paesi, piu' di 700 citta'", len(d["sigle"]) == 110 and len(d["stati"]) > 140 and len(d["prefissi"]) > 700, [len(d[k]) for k in d])
chk("i prefissi hanno la forma giusta", all(re.fullmatch(r"0\d{1,3}", v) for _k, v in d["prefissi"].values()) and all(re.fullmatch(r"(?:[1-9]\d{0,2})?", s[2]) for s in d["stati"].values()))
for q, atteso in (("qual è la capitale dell'Australia?", "La capitale dell'Australia è **Canberra**."), ("capitale della Turchia", "La capitale della Turchia è **Ankara**."), ("qual è la capitale degli USA?", "La capitale degli Stati Uniti è **Washington**."), ("capitale di Cuba", "La capitale di Cuba è **L'Avana**."),
                  ("capitale dell'Olanda", "La capitale dei Paesi Bassi è **Amsterdam**, ma governo e parlamento stanno all'Aia."), ("di che paese è capitale Ottawa?", "**Ottawa** è la capitale del Canada."), ("prefisso di Milano", "Il prefisso di Milano è **02**."), ("qual è il prefisso di Perugia?", "Il prefisso di Perugia è **075**."),
                  ("prefisso Verona", "Il prefisso di Verona è **045**."), ("prefisso internazionale della Germania", "Il prefisso della Germania è **+49** (o 0049)."), ("che prefisso è +44?", "**+44** è il prefisso del Regno Unito."), ("di che paese è il prefisso 0033?", "**0033** è il prefisso della Francia."), ("+1 di che paese è", "**+1** è il prefisso degli Stati Uniti e del Canada."),
                  ("che provincia è PG?", "**PG** è la provincia di **Perugia**, in Umbria."), ("sigla della provincia di Forlì-Cesena", "La sigla di Forlì-Cesena è **FC**."), ("in che regione è Macerata?", "Macerata è nelle **Marche**."), ("targa RI che provincia è", "**RI** è la provincia di **Rieti**, nel Lazio.")):
    chk(q, L.risposta(q) == atteso, L.risposta(q))
chk("0744: Terni e la sua zona", L.risposta("di dove è il prefisso 0744?").startswith("**0744** è il prefisso della zona di Terni, "), L.risposta("di dove è il prefisso 0744?"))
for q in ("qual è la capitale del Sudafrica?", "qual è la capitale di Israele?", "capitale della moda", "capitale sociale di una srl", "capitale della cultura 2027", "qual è la capitale della Padania?", "mi ha chiamato un +44, è una truffa?", "prefisso di Roccacannuccia", "prefisso in grammatica", "che provincia è?", "la sigla di Dallas",
          "sigla di Roma", "in che regione è Narnia?", "0744", "+44", "che targa mi dai", "prefisso 800 quanto costa", "in che regione si mangia meglio?", "che provincia è me", "capitale umano"):
    chk(f"tace: {q}", not L.risposta(q), L.risposta(q))
chk("ogni capitale torna al suo paese", all(L.risposta(f"capitale {L._di(s[0])}").endswith((f"**{s[1]}**.", "all'Aia.")) for s in d["stati"].values() if s[1]))
chk("ogni sigla torna alla sua provincia", all(f"**{s}**" in L.risposta(f"sigla della provincia di {n}") and n in L.risposta(f"che provincia è {s}") for s, (n, _r) in d["sigle"].items()))
# I comuni (ISTAT): in che provincia e' un posto
for q, dentro in (("in che provincia è Norcia", "**Perugia** (PG), in Umbria"), ("provincia di Assisi", "**Perugia**"), ("Livo in che provincia è?", "Ce ne sono due"), ("in che regione si trova Amalfi?", "**Campania**, in provincia di Salerno"), ("provincia di Reggio Calabria", "(**RC**)"), ("cortina d'ampezzo in che provincia si trova", "**Belluno**")):
    chk(q, dentro in L.risposta(q), L.risposta(q))
for q in ("in che provincia è casa mia", "provincia di Alghero", "provincia", "in che provincia conviene aprire", "provincia di Cortina"):
    chk(f"tace: {q}", not L.risposta(q), L.risposta(q))
chk("quasi ottomila comuni, e ogni sigla ha la sua provincia", 7800 < sum(len(v) for v in L._comuni().values()) < 8000 and all(s in L._dati()["sigle"] for v in L._comuni().values() for _n, s in v))
t0 = time.perf_counter()
for brutto in ("capitale di " + "a " * 38, "prefisso " * 9, "di che paese è " * 5, "a-' " * 22):
    L.risposta(brutto)
chk("testi strani: veloce", time.perf_counter() - t0 < .2, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
