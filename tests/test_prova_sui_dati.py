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

# chi preme Stop mentre il programma e' in prova: i dati tornano com'erano lo stesso
import asyncio  # noqa: E402
import casa_finta  # noqa: E402

for come in (asyncio.CancelledError, MemoryError):
    daccapo()
    vero, prima_di = casa_finta.R.chat_completion, {}

    async def fermata(*a, **k):
        modello = casa_finta.R._chiama_con_riserve

        async def si_ferma(messages, *b, **c):
            if any(m.get("role") == "tool" and "questa prova ha scritto" in str(m.get("content")) for m in messages):
                prima_di["dati"] = dati()
                raise come()
            return await modello(messages, *b, **c)
        casa_finta.R._chiama_con_riserve = si_ferma
        try:
            return await vero(*a, **k)
        except (asyncio.CancelledError, MemoryError):
            return {"reply": "fermata"}
        finally:
            for _ in range(200):
                if not prova_sui_dati._IN_CORSO:
                    break
                await asyncio.sleep(.02)
    casa_finta.R.chat_completion = fermata
    r, v = parte(CHIEDE, LEGGI, CAMBIA, LANCIA("rientro", "SC02"), FATTO)
    casa_finta.R.chat_completion = vero
    ver("SC02;libero" in prima_di.get("dati", "") and dati() == DATI, f"{come.__name__} a meta' della prova: i dati tornano com'erano", (prima_di, dati(), r["reply"]))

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
    return "questa prova ha scritto" in prova_sui_dati.dopo({"messages": msgs, "chiesto": chiesto, "user_message": chiesto}, {"salvati": list(dati)}, f"python {scritti[-1][1]}" if scritti else "")


M, S = ("modifica_file", "noleggio.py"), ("scrivi_file", "nuovo.py")
for q in ("Aggiungi al programma un comando che aggiorna il magazzino", "Il programma che registra i noleggi si rompe: correggilo e provalo", "Il pulsante Salva non salva, guarda perché", "Scrivi uno script che legge noleggi.csv e segna i rientri"):
    ver(prova(q, M), f"e' una prova: {q}")
for q, s in (("Aggiungi la colonna telefono a noleggi.csv", S), ("Correggi il programma e poi lancialo", M), ("Correggi lo script, poi rifai il riepilogo", M), ("Correggi la formula nel programma e aggiorna i totali", M), ("I prezzi del listino aumentali del 5%", S)):
    ver(not prova(q, s), f"non e' una prova: {q}")
ver(not prova("Correggi il programma", ("leggi_file", "noleggio.py")), "se non ha toccato il programma non si sa: non si tocca niente")
ver(prova_sui_dati.dopo({}, None) == "" and prova_sui_dati.dopo({"messages": None}, {"salvati": None}) == "", "e senza niente non cade")

# il sesto ricontrollo (1/1/2027): un dato che voleva cambiato non si rimette mai com'era
from app import prova_sui_dati as PD  # noqa: E402
ROTTO = [("modifica_file", {"percorso": "noleggio.py", "vecchio": 'COMANDI = {"elenco": elenco}', "nuovo": NUOVO})]
for chiede in ("Segna che SC02 è rientrato", "SC02 è tornato, segnalo col programma del noleggio", "Metti SC02 come rientrato, usa noleggio.py", "il cliente ha riportato SC02, fallo rientrare", "fai rientrare SC02"):
    daccapo()
    r, v = parte(chiede, LEGGI, ROTTO, LANCIA("rientro", "SC02"), "Fatto: SC02 adesso è libero.")
    ver("SC02;libero" in dati() and "com'erano" not in r["reply"], f"resta fatto: «{chiede}»", (dati(), r["reply"]))
AGGIUNGE = "Il comando rientro di noleggio.py si blocca, correggilo."
daccapo()
r, v = parte(AGGIUNGE, LEGGI, CAMBIA, LANCIA("rientro", "SC02"), [("modifica_file", {"percorso": "attrezzi.csv", "vecchio": "SC02;libero", "nuovo": "SC02;fuori"})], FATTO)
ver(dati() == DATI, "li rimette l'AI a mano, e quella modifica non si annulla", (dati(), r["reply"]))
daccapo()
r, v = parte(AGGIUNGE + " E nell'elenco attrezzi.csv manca SC04, che è libero: mettilo.", LEGGI, CAMBIA, LANCIA("rientro", "SC02"), [("leggi_file", {"percorso": "attrezzi.csv"})],
             [("modifica_file", {"percorso": "attrezzi.csv", "vecchio": "SC01;fuori", "nuovo": "SC01;fuori\nSC04;libero"})], "Ho corretto il rientro, e SC04 adesso c'è.")
ver("SC04;libero" in dati(), "quello che scrive dopo la prova non sparisce", (dati(), r["reply"]))
daccapo()
r, v = parte(AGGIUNGE, LEGGI, CAMBIA, LANCIA("rientro", "SC02"), [("leggi_file", {"percorso": "attrezzi.csv"})], [("modifica_file", {"percorso": "attrezzi.csv", "vecchio": "SC01;fuori", "nuovo": "SC01;fuori\nSC04;libero"})], LANCIA("rientro", "SC01"),
             "Ho corretto il rientro, e SC04 adesso c'è.")
ver("SC04;libero" in dati() and "SC02;fuori" in dati() and "SC01;fuori" in dati() and "li ho rimessi com'erano" in r["reply"], "una prova, una riga in più, un'altra prova: resta solo la riga", (dati(), r["reply"]))

PASSI = [("modifica_file", {"percorso": "x.py", "vecchio": "a", "nuovo": "b"}, "Modificato x.py")]


def prova(chiede, dato="noleggi.csv", comando="python x.py", programma="", nome="x.py"):
    passi = [("leggi_file", {"percorso": nome}, programma), ("modifica_file", {"percorso": nome, "vecchio": "a", "nuovo": "b"}, f"Modificato {nome}")]
    ms = [{"role": "user", "content": chiede}]
    for k, (s, a, e) in enumerate(passi):
        ms += [{"role": "assistant", "tool_calls": [{"id": f"c{k}", "type": "function", "function": {"name": s, "arguments": __import__("json").dumps(a)}}]}, {"role": "tool", "tool_call_id": f"c{k}", "content": e}]
    return PD._e_una_prova({"messages": ms, "chiesto": chiede, "user_message": chiede}, [dato], comando)


for t in ("mi lanci x.py? a me dà errore", "puoi eseguire x.py?", "fai partire x.py, che mi dà errore", "run x.py and fix it", "Cancella da noleggi.csv quelli del 2024, lo script x.py dà errore", "aumenta tutti i prezzi del 5% con lo script x.py",
          "correggilo e togli quelli doppi", "lo script x.py è rotto: correggilo e sistema i dati", "registra l'uscita di SC01 col gestionale", "il programma non va: sistemalo e poi importami i clienti nuovi", "aggiorna le giacenze usando x.py"):
    ver(not prova(t), f"lo vuole davvero: {t}", prova(t))
for t in ("Nel programma x.py mi manca il comando per quando la roba torna", "il comando rientro di x.py si blocca, correggilo", "aggiungi a x.py una funzione per segnare chi ha pagato", "vorrei che il programma mi chiedesse la data prima di salvare", "lo script x.py dà errore quando il codice non c'è: sistemalo",
          "metti nel programma il pulsante per cancellare un noleggio", "x.py non funziona, aggiustalo e provalo", "add a return command to x.py"):
    ver(prova(t) == ["noleggi.csv"], f"era una prova: {t}", prova(t))
# Il settimo ricontrollo (1/1/2027): la iscriveva e poi la toglieva, e la risposta diceva tutte e due le cose
for t in ("Il programma x.py non salva il telefono dei soci, sistemalo e poi iscrivi Anna Neri, telefono 333", "correggi x.py e poi inserisci la vendita di oggi, 40 euro", "sistema il programma, poi chiudi il noleggio di Ugo", "aggiusta x.py e fai il reso di SC02", "x.py si blocca: correggilo e archivia i soci del 2024",
          "correggi il programma e puliscimi i doppioni", "fix x.py and then import the new members", "sistema x.py e carica gli ordini di ieri"):
    ver(not prova(t), f"lo vuole davvero: {t}", prova(t))
for t in ("Nel programma x.py il telefono non viene salvato. Sistemalo.", "Lo script x.py non stampa il totale. Correggilo per favore", "Il comando rientro di x.py è sbagliato. Cambialo tu", "Il programma x.py si blocca quando inserisco un socio, correggilo", "il programma x.py mi dà errore quando chiudo un noleggio"):
    ver(prova(t) == ["noleggi.csv"], f"era una prova: {t}", prova(t))
ver("se era solo una prova, rimetti tu" in prova_sui_dati.dopo({"messages": [{"role": "user", "content": (_q := "sistema x.py e poi iscrivi Anna Neri")}, {"role": "assistant", "tool_calls": [{"id": "c0", "type": "function", "function": {"name": "modifica_file", "arguments": '{"percorso": "x.py"}'}}]},
                                                                                    {"role": "tool", "tool_call_id": "c0", "content": "Modificato x.py"}], "chiesto": _q, "user_message": _q}, {"salvati": ["soci.csv"]}, "python x.py"), "se ha chiesto tutte e due le cose lo decide l'AI, e lo sa")
ver(not prova("Nel programma app.js aggiungi un grafico delle vendite con Chart.js", "package.json", "npm install chart.js", nome="app.js"), "un'installazione resta")
ver(not prova("aggiungi il comando per le ore a x.py", "requirements.txt", "python x.py"), "quello che serve al programma resta")
ver(not prova("Nel programma dei clienti (x.py) vorrei anche il telefono di ogni cliente", "clienti.csv", "python migra.py"), "un altro script che prepara i dati non è una prova")
ver(not prova("Lo script x.py non mette il totale in fondo: aggiungilo", "riepilogo.csv", "python x.py", "FUORI = 'riepilogo.csv'\nr = open('vendite.csv').read()\nwith open(FUORI, 'w') as f:\n    f.write(r)"), "il riepilogo che il programma scrive e basta è il risultato")
ver(prova("Lo script x.py non mette il totale in fondo: aggiungilo", "vendite.csv", "python x.py", "DOVE = 'vendite.csv'\nr = open(DOVE).read()\nwith open(DOVE, 'w') as f:\n    f.write(r)"), "un registro che legge e riscrive no")
import time as _t  # noqa: E402
q = _t.time()
for t in ("aggiungi il ", "con il ", "metti ", "x.py ", "mi manca ", "vorrei, "):
    prova((t * 9000)[:60000])
ver(_t.time() - q < 4, "testi enormi", f"{_t.time() - q:.1f} s")

fine()
