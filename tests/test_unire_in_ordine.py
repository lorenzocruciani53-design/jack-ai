"""Quali PDF vanno uniti, e in che ordine, lo dice quello che c'e' scritto dentro (1/1/2027)."""
import casa_finta
from casa_finta import DOC, DOWN, SC, fine, jack, pulita, ver
from pypdf import PdfReader

from app import documenti
from app import unire_in_ordine as U

CANTI = {"alba soprani.pdf": "Alba chiara\nVoce: soprani", "alba tenori.pdf": "Alba chiara\nVoce: tenori", "ninna t.pdf": "Ninna nanna del mulino\nVoce: soprani", "scan 4.pdf": "Ninna nanna del mulino\nVoce: tenori", "festa tenori.pdf": "Festa grande\nVoce: tenori", "notte tenori.pdf": "Notte santa\nVoce: tenori"}
MAIL = "Cari coristi,\ndomenica cantiamo in quest'ordine:\n1. Alba chiara\n2. Ninna nanna del mulino\n3. Festa grande\nE per finire un'altra volta Alba chiara.\nNotte santa la teniamo per Natale.\nIl maestro"
CHIEDE = "Canto nel coro, sono un tenore. Mi metti i miei canti in un PDF unico, nell'ordine in cui li cantiamo? Sono nei Documenti, cartella Canti; l'ordine lo dice la mail del maestro nei Download. Il PDF mettimelo sul desktop."


def prepara():
    pulita()
    (DOC / "Canti").mkdir(parents=True, exist_ok=True)
    for n, t in CANTI.items():
        (DOC / "Canti" / n).write_bytes(documenti.crea("pdf", "", [{"titolo": "", "testo": t}])[1])
    DOWN.mkdir(exist_ok=True)
    (DOWN / "mail del maestro.txt").write_text(MAIL, encoding="utf-8")


def risponde(messaggi, *_a, **_k):
    t = str(messaggi[-1].get("content"))
    if "ORDINE | 4, 2, 7, 4" not in t:
        return None
    nomi = [r.split("] ", 1)[1] for r in t.split("\n") if r.startswith("[") and r.rstrip().endswith(".pdf")]
    viste.append(t)
    numero = lambda n: nomi.index(n) + 1  # noqa: E731
    giusti = ["alba tenori.pdf", "scan 4.pdf", "festa tenori.pdf"]
    return "\n".join(f"{i} | {CANTI[n].replace(chr(10), ', ')} | {'SI' if n in giusti else 'NO'} | {'la sua voce' if n in giusti else 'non va'}" for i, n in enumerate(nomi, 1)) + "\nORDINE | " + ", ".join(str(numero(n)) for n in [*giusti, giusti[0]])


pagine = lambda p: [" ".join((x.extract_text() or "").split()) for x in PdfReader(str(p)).pages]  # noqa: E731
viste = []
prepara()
casa_finta.RIGA[0] = risponde
r, volte = jack(CHIEDE, [("pc_file_leggi", {"azione": "leggi", "file": ["Download/mail del maestro.txt"]})], [("pc_file_leggi", {"azione": "elenca", "cartella": "Documenti/Canti"})],
                [("pc_file_cambia", {"azione": "unisci", "file": ["alba tenori.pdf", "ninna t.pdf", "festa tenori.pdf"], "cartella": "Documenti/Canti", "in": "Desktop/canti.pdf"})], *["Il PDF è sul desktop: Alba chiara, Ninna nanna, Festa grande, e alla fine ancora Alba chiara."] * 3)
casa_finta.RIGA[0] = None
p = SC / "canti.pdf"
ver(p.exists() and len(viste) == 1 and "un'altra volta Alba chiara" in viste[0], "una domanda sola, con la mail davanti", (len(viste), [str(m["content"])[:300] for m in volte[-1] if m.get("role") == "tool"][-1:]))
ver(p.exists() and [("tenori" in x, x.split(" Voce")[0]) for x in pagine(p)] == [(True, "Alba chiara"), (True, "Ninna nanna del mulino"), (True, "Festa grande"), (True, "Alba chiara")], "i suoi, in ordine, e quello che torna due volte", p.exists() and pagine(p))
ver(sorted(x.name for x in (DOC / "Canti").iterdir()) == sorted(CANTI), "la cartella e' com'era")

T = {n: t for n, t in CANTI.items()}
ver(U.letta("1 | a | SI | x\n2 | b | NO | y", {"a": "", "b": ""}) is None and U.letta("1 | a | SI | x\n2 | b | NO | y\nORDINE | 1, 2", {"a": "", "b": ""}) is None, "senza ordine, o con dentro uno che non va: non vale")
e = U.letta("1 | a | SI | x\n2 | b | NO | y\n3 | c | sì | z\n**ORDINE** | 3, 1, 3\nMANCA | il quarto | non c'e'", {"a": "", "b": "", "c": ""})
ver(e and e["ordine"] == ["c", "a", "c"] and e["manca"], "l'ordine, con uno due volte", e)
ver(U.al_posto({"azione": "unisci", "file": ["b"], "in": "x.pdf"}, "D", e, False)[0]["file"] == ["c", "a"] and "una volta sola" in U.al_posto({"azione": "unisci", "file": ["b"]}, "D", e, False)[1], "un Jack vecchio: una volta sola, e si dice")
for chiede in (CHIEDE, "Mettimi le relazioni in un solo PDF nell'ordine dell'indice", "Unisci in un pdf solo i certificati che chiede il bando", "Merge my sheets into one PDF in the order of the program"):
    ver(U.serve(chiede, 6, 3), "serve", chiede)
for chiede, li, detti in (("Unisci questi pdf: uno.pdf e due.pdf, in ordine", 6, 2), ("Mettimi tutti i pdf della cartella in un PDF unico", 6, 6), ("Mandami il programma della festa", 6, 3), (CHIEDE, 60, 3), (CHIEDE, 2, 2)):
    ver(not U.serve(chiede, li, detti), "non serve", chiede)
fine()
