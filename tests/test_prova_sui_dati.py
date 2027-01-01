"""Un programma si prova sui dati veri, ma i dati dell'utente alla fine sono com'erano (1/1/2027). Comandi veri, in una cartella di prova."""
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from casa_finta import BASE, fine, jack, ver  # noqa: E402

from app import pc_strumenti, prova_sui_dati  # noqa: E402

PY = f'"{sys.executable}"'
qui = BASE / "noleggio"
qui.mkdir()
DATI = "codice;stato\nSC01;fuori\nSC02;fuori\n"
PROGRAMMA = '''import sys
DOVE = "attrezzi.csv"
def righe():
    return open(DOVE, encoding="utf-8").read()
def elenco():
    print(righe())
COMANDI = {"elenco": elenco}
COMANDI[sys.argv[1]](*sys.argv[2:])
'''
NUOVO = '''def rientro(codice):
    nuove = righe().replace(codice + ";fuori", codice + ";libero")
    open(DOVE, "w", encoding="utf-8", newline="").write(nuove)
    print(codice, "rientrato")
COMANDI = {"elenco": elenco, "rientro": rientro}'''


def daccapo():
    (qui / "noleggio.py").write_text(PROGRAMMA, encoding="utf-8")
    (qui / "attrezzi.csv").write_text(DATI, encoding="utf-8", newline="")


def dati():
    return (qui / "attrezzi.csv").read_bytes().decode("utf-8")


def parte(testo, *mosse, **k):
    return jack(testo, *mosse, cartella=str(qui), **k)


CAMBIA = [("modifica_file", {"percorso": "noleggio.py", "vecchio": 'COMANDI = {"elenco": elenco}', "nuovo": NUOVO})]
LEGGI = [("leggi_file", {"percorso": "noleggio.py"})]
LANCIA = lambda *a: [("esegui_comando", {"comando": f"{PY} noleggio.py {' '.join(a)}"})]
CHIEDE = "Nel programma del noleggio sci mi manca la parte di quando la roba torna: vorrei scrivere noleggio.py rientro e il codice, e che rimetta l'attrezzo libero."
FATTO = "Ho aggiunto il comando rientro a noleggio.py. L'ho provato con SC02 e SC01 e funziona."

daccapo()
r, v = parte(CHIEDE, LEGGI, CAMBIA, LANCIA("rientro", "SC02"), LANCIA("elenco"), LANCIA("rientro", "SC01"), FATTO)
ver("rientro" in (qui / "noleggio.py").read_text("utf-8") and dati() == DATI, "il programma e' cambiato, e i dati dopo due prove sono com'erano prima della prima", dati())
ver("li ho rimessi com'erano: attrezzi.csv." in r["reply"], "e la risposta lo dice", r["reply"])
dette = [str(m["content"]) for m in v[-1] if m.get("role") == "tool"]
ver(any("questa prova ha scritto nei dati veri" in t for t in dette) and any("SC02;libero" in t for t in dette), "l'AI lo sa, e fra una prova e l'altra i dati restano quelli della prova", dette[-3:])

daccapo()
r, v = parte(CHIEDE + " Poi lancialo per SC02, che è appena tornato.", LEGGI, CAMBIA, LANCIA("rientro", "SC02"), "Ho aggiunto il comando rientro, e SC02 adesso è libero.")
ver("SC02;libero" in dati() and "com'erano" not in r["reply"], "se chiede di usarlo davvero, resta fatto", (dati(), r["reply"]))

daccapo()
r, v = parte("In attrezzi.csv metti tutto libero, sono tornati tutti", [("scrivi_file", {"percorso": "libera.py", "contenuto": "t = open('attrezzi.csv').read().replace('fuori', 'libero')\nopen('attrezzi.csv', 'w', newline='').write(t)\n"})],
             [("esegui_comando", {"comando": f"{PY} libera.py"})], "Ho messo tutto libero in attrezzi.csv.")
ver(dati().count("libero") == 2 and "com'erano" not in r["reply"], "uno script scritto per cambiare i dati: il lavoro e' quello", (dati(), r["reply"]))

daccapo()
r, v = parte(CHIEDE, LEGGI, CAMBIA, LANCIA("elenco"), "Ho aggiunto il comando rientro a noleggio.py.")
ver("com'erano" not in r["reply"] and dati() == DATI, "se la prova non scrive niente non si dice niente", r["reply"])

daccapo()
r, v = parte(CHIEDE, LEGGI, CAMBIA, LANCIA("rientro", "SC02"), [("ripristina_file", {"percorso": "attrezzi.csv"})], FATTO)
ver(dati() == DATI, "se li rimette l'AI va bene lo stesso", (dati(), r["reply"]))

# il PC: copie, file spariti, file cambiati intanto dall'utente
CHI = {"chat": "c9", "titolo": "Noleggio"}


def pc(azione, **a):
    return pc_strumenti.esegui(azione, {"cartella": str(qui), **CHI, **a})


def comanda(codice):
    (qui / "x.py").write_text(codice, encoding="utf-8")
    return pc("comando", comando=f"{PY} x.py")


daccapo()
r = comanda("import os\nopen('attrezzi.csv','a').write('SC09;libero\\n')\nos.remove('noleggio.py')\nopen('nuovo.csv','w').write('a')")
ver(r.get("salvati") == ["attrezzi.csv"] and ["nuovo.csv", "nato"] in r["cambiati"], "si tengono i dati che c'erano, non i programmi ne' i file nuovi", r)
r = pc("ripristina", percorso="attrezzi.csv", da_secondi=60)
ver(r.get("ok") and dati() == DATI, "e si rimettono", r)
r = pc("ripristina", percorso="attrezzi.csv", da_secondi=60)
ver(not r.get("ok"), "una volta sola", r)
comanda("import os\nos.remove('attrezzi.csv')")
r = pc("ripristina", percorso="attrezzi.csv", da_secondi=60)
ver(r.get("ok") and dati() == DATI, "anche uno fatto sparire", r)
r = comanda("t = open('attrezzi.csv').read()\nopen('attrezzi.csv','w', newline='').write(t)")
ver(r.get("salvati") == [], "riscritto identico: niente da rimettere", r)
comanda("open('attrezzi.csv','a').write('SC09;libero\\n')")
time.sleep(0.05)
(qui / "attrezzi.csv").write_text("quello che ha scritto l'utente\n", encoding="utf-8")
r = pc("ripristina", percorso="attrezzi.csv", da_secondi=60)
ver(not r.get("ok") and "utente" in dati(), "se intanto l'ha cambiato l'utente non si tocca", r)
daccapo()
pc("leggi", percorso="attrezzi.csv")
pc("scrivi", percorso="attrezzi.csv", contenuto="codice;stato\nSC01;libero\n")
comanda("open('attrezzi.csv','a').write('SC09;libero\\n')")
r = pc("ripristina", percorso="attrezzi.csv", da_secondi=60)
ver(r.get("ok") and dati().split() == ["codice;stato", "SC01;libero"], "si torna a prima della prova, non a prima di quello che ha scritto Jack", (r, dati()))
(qui / "grande.csv").write_bytes(b"a;b\n" * 300_000)
r = comanda("open('grande.csv','a').write('z')")
ver(r.get("salvati") == [] and ["grande.csv", "cambiato"] in r["cambiati"], "uno enorme non si copia", r)
os.remove(qui / "grande.csv")


def prova(chiesto, *scritti, dati=("noleggi.csv",)):
    msgs = [{"role": "user", "content": chiesto}]
    for i, (nome, p) in enumerate(scritti):
        msgs += [{"role": "assistant", "content": "", "tool_calls": [{"id": f"k{i}", "type": "function", "function": {"name": nome, "arguments": '{"percorso": "%s"}' % p}}]}, {"role": "tool", "tool_call_id": f"k{i}", "content": "Modificato."}]
    return bool(prova_sui_dati.dopo({"messages": msgs, "chiesto": chiesto, "user_message": chiesto}, {"salvati": list(dati)}))


M, S = ("modifica_file", "noleggio.py"), ("scrivi_file", "nuovo.py")
for q in ("Aggiungi al programma un comando che aggiorna il magazzino", "Il programma che registra i noleggi si rompe: correggilo e provalo", "Il pulsante Salva non salva, guarda perché", "Scrivi uno script che legge noleggi.csv e segna i rientri"):
    ver(prova(q, M), f"e' una prova: {q}")
for q, s in (("Aggiungi la colonna telefono a noleggi.csv", S), ("Correggi il programma e poi lancialo", M), ("Correggi lo script, poi rifai il riepilogo", M), ("Correggi la formula nel programma e aggiorna i totali", M), ("I prezzi del listino aumentali del 5%", S)):
    ver(not prova(q, s), f"non e' una prova: {q}")
ver(not prova("Correggi il programma", ("leggi_file", "noleggio.py")), "se non ha toccato il programma non si sa: non si tocca niente")
ver(prova_sui_dati.dopo({}, None) == "" and prova_sui_dati.dopo({"messages": None}, {"salvati": None}) == "", "e senza niente non cade")
fine()
