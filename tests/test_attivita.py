"""I programmi in sottofondo e il terminale di Jack Code (app/attivita.py): scritte lette mentre escono, risposte, fermare tutto,
ogni chat le sue. I divieti sono quelli di pc_strumenti: qui si controlla solo che vengano chiesti, con un comando innocuo."""
import os
import pathlib
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
casa = pathlib.Path.home() / "jack-prova-attivita"
casa.mkdir(exist_ok=True)
os.environ["JACK_PC_DATI"] = tempfile.mkdtemp()
from app import attivita, pc_strumenti  # noqa: E402

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


def usa(azione, chat="A", **a):
    return pc_strumenti.esegui(f"attivita_{azione}", {"cartella": str(casa), "chat": chat, **a})


def finche(cosa, secondi=10):
    fine = time.time() + secondi
    while not cosa() and time.time() < fine:
        time.sleep(0.1)


PY = f'"{sys.executable}"'
(casa / "server.py").write_text("import time\nprint('\\x1b[32mpronto\\x1b[0m su http://localhost:4567/', flush=True)\n"
                                "for i in range(600):\n    print('riga', i, flush=True); time.sleep(.1)\n")
(casa / "chiede.py").write_text("n = input('Come ti chiami? ')\nprint('Ciao', n)\nraise SystemExit(3)\n")
try:
    r = usa("avvia", comando=f"{PY} server.py", attesa=15)
    ver(r.get("ok") and r["accesa"] and r["indirizzo"] == "http://localhost:4567/", "un server resta acceso e dice il suo indirizzo", r)
    ver("pronto su" in r["testo"] and "\x1b" not in r["testo"], "le scritte arrivano senza i segni dei colori", r)
    n, dopo = r["n"], r["a"]
    inizio = time.time()
    r = usa("leggi", numero=n, da=dopo, attesa=8)
    ver("riga" in r["testo"] and "pronto" not in r["testo"] and time.time() - inizio < 3, "si legge solo il seguito, appena arriva", r)
    ver(not usa("leggi", chat="B", numero=n).get("ok") and usa("elenco", chat="B")["attivita"] == [], "un'altra chat non le vede")
    ver([x["n"] for x in usa("elenco")["attivita"]] == [n], "l'elenco della chat")
    ver(attivita.accese() == 1 and not usa("ferma", numero=usa("avvia", comando="echo x", di="utente")["n"], di="jack").get("ok"),
        "Jack non ferma e non scrive ai programmi dell'utente")
    usa("ferma", numero=n)
    finche(lambda: not usa("leggi", numero=n)["accesa"])
    r = usa("leggi", numero=n)
    ver(not r["accesa"] and r["fermata"], "si ferma", r)

    m = usa("avvia", comando=f"{PY} chiede.py")["n"]
    finche(lambda: "chiami" in usa("leggi", numero=m)["testo"])
    usa("scrivi", numero=m, testo="Verdolini")
    finche(lambda: not usa("leggi", numero=m)["accesa"])
    r = usa("leggi", numero=m)
    ver("Ciao Verdolini" in r["testo"] and r["codice"] == 3 and not r["fermata"], "risponde a chi fa una domanda, e dice com'e' finita", r)
    ver(not usa("scrivi", numero=m, testo="x").get("ok"), "a un programma finito non si scrive")
    ver(not usa("avvia", comando="").get("ok") and not usa("leggi", numero=999).get("ok"), "richieste sbagliate: errori chiari")

    # La cartella della scheda, che il Terminale mette davanti a ogni comando.
    WIN = os.name == "nt"
    CD, DOVE = ("cd /d", "cd") if WIN else ("cd", "pwd")
    via = casa / "via"
    r = usa("avvia", comando=f'{CD} "{via}" && echo x', di="utente")
    ver(not r.get("ok") and "non c'è più: adesso sei in quella della sessione" in r["errore"], "la cartella della scheda e' stata cancellata: lo dice", r)
    r = usa("avvia", comando=f'{CD} "{via}" && {DOVE}', di="utente")
    finche(lambda: not usa("leggi", numero=r["n"])["accesa"])
    ver(usa("leggi", numero=r["n"])["codice"] not in (0, None), "una cartella che non c'e' mai stata: risponde la shell", r)

    # I divieti: un controllo finto che dice di no, e un comando che comunque non farebbe niente.
    chiesti, vero = [], pc_strumenti._mai_sul_pc

    def no(testo, radice):
        chiesti.append(testo)
        raise pc_strumenti.ErrorePC("Vietato.")
    acceso = usa("avvia", comando=f"{PY} server.py", attesa=15)["n"]
    pc_strumenti._mai_sul_pc = no
    ver(usa("scrivi", numero=acceso, testo="riga").get("errore") == "Vietato.", "e nemmeno scritto dentro un terminale acceso")
    usa("ferma", numero=acceso)
    chiesti.clear()
    prima = len(attivita._TUTTE)
    r = usa("avvia", comando="echo ciao")
    pc_strumenti._mai_sul_pc = vero
    ver(r.get("errore") == "Vietato." and chiesti == ["echo ciao"] and len(attivita._TUTTE) == prima, "un comando vietato non parte", r)

    # «Stop» mentre parte: si ferma; dopo, il segno del comando non la tocca piu'.
    r = usa("avvia", comando=f"{PY} server.py", segno="s1", attesa=15)
    pc_strumenti.ferma_comandi("s1")
    ver(usa("leggi", numero=r["n"])["accesa"], "partita, «Stop» in chat non la spegne")
    usa("ferma", numero=r["n"])
    r = usa("avvia", comando=f"{PY} server.py", segno="s1")
    finche(lambda: not usa("leggi", numero=r["n"])["accesa"])
    ver(not usa("leggi", numero=r["n"])["accesa"], "«Stop» arrivato mentre partiva: si spegne")

    attivita._TUTTE[m]._aggiungi("a" * 300_000)
    ver(len(attivita._TUTTE[m].testo) == attivita.MAX_TESTO and len(usa("leggi", numero=m)["testo"]) == attivita.MAX_PEZZO,
        "le scritte infinite non riempiono la memoria")

    # Le scritte lunghe: tutte, un pezzo alla volta. Chi arriva quando ce ne sono gia' tante prende le ultime.
    (casa / "lungo.py").write_text("print('inizio')\nfor i in range(9000): print('riga numero', i)\n")
    n = usa("avvia", comando=f"{PY} lungo.py", di="utente")["n"]
    tutto, da, volte = "", 0, 0
    while volte < 60:
        r = usa("leggi", numero=n, da=da, attesa=8)
        ver(r["da"] == da, "nessun salto", (r["da"], da)) if r["da"] != da else None
        tutto, da, volte = tutto + r["testo"], r["a"], volte + 1
        if not r["accesa"] and not r["resta"]:
            break
    vero = "inizio\n" + "".join(f"riga numero {i}\n" for i in range(9000))
    ver(tutto == vero and volte < 40, "di un comando che scrive molto si legge tutto, dall'inizio", (len(tutto), len(vero), volte))
    r, jack = usa("leggi", numero=n, da=0, coda=True), usa("leggi", numero=n, da=0, di="jack")
    ver(r["testo"] == jack["testo"] == vero[-attivita.MAX_PEZZO:] and r["da"] == len(vero) - attivita.MAX_PEZZO and r["resta"] == 0,
        "chi arriva dopo, e Jack, leggono subito le ultime righe", (r["da"], r["a"], r["resta"]))

    # Un colore, un a capo o una barra che avanza arrivano a pezzi.
    x = attivita._TUTTE[n]
    x.testo = ""
    for pezzo in ("a\x1b", "[3", "2mverde\x1b[0", "m\r", "\nb\x1b]0;titolo", "\x1b", "\\c\r", "\n", "10%\r20%\r30%", "\r40%\r", "50%", "\r"):
        x._aggiungi(pezzo)
    x._aggiungi("", True)
    ver(x.testo == "averde\nbc\n10%\r30%\r40%\r50%\r", "i segni divisi fra due pezzi non restano scritti, e di una barra resta com'e' adesso", repr(x.testo))
finally:
    attivita.ferma_tutte()
    for f in ("server.py", "chiede.py", "lungo.py"):
        (casa / f).unlink(missing_ok=True)
    try:
        casa.rmdir()
    except OSError:
        pass
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
