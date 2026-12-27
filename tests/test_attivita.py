"""I programmi in sottofondo e il terminale di Jack Code (app/attivita.py): scritte lette mentre escono, risposte, fermare tutto,
ogni chat le sue. I divieti sono quelli di pc_strumenti: qui si controlla solo che vengano chiesti, con un comando innocuo."""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import types

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
casa = pathlib.Path.home() / f"jack-prova-attivita-{os.getpid()}"   # sua: piu' copie del progetto si provano insieme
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

    # Scritto mentre un programma lavora: quello che non legge lui sono i comandi dopo, come in un terminale vero.
    (casa / "lavora.py").write_text("import os, time\nriga = b''\nwhile not riga.endswith(b'\\n'): riga += os.read(0, 1)\nprint('letto', riga.decode().strip())\n"
                                    "while not os.path.exists('basta'): time.sleep(.05)\n")
    n = usa("avvia", "L", comando=f"{PY} lavora.py", di="utente")["n"]
    for una in ("perché", "npm run dev", "", "dir"):
        usa("scrivi", "L", numero=n, testo=una)
    (casa / "basta").write_text("")
    finche(lambda: not usa("leggi", "L", numero=n)["accesa"])
    r = usa("leggi", "L", numero=n)
    ver("letto perché" in r["testo"] and r.get("non_lette") == 3, "delle righe scritte a un programma si sa quante non ne ha lette", r)
    n, liberi = usa("avvia", "L", comando=f"{PY} lavora.py", di="utente")["n"], []

    def riempie():
        usa("scrivi", "L", numero=n, testo="ecco")
        while usa("scrivi", "L", numero=n, testo="a" * 4000).get("ok"):
            pass
        liberi.append(1)
    (casa / "basta").unlink()
    threading.Thread(target=riempie, daemon=True).start()
    finche(lambda: "letto" in usa("leggi", "L", numero=n)["testo"])
    time.sleep(0.5)
    usa("ferma", "L", numero=n)
    finche(lambda: liberi and not usa("leggi", "L", numero=n)["accesa"])
    ver(bool(liberi) and usa("leggi", "L", numero=n)["fermata"], "e fermandolo si libera anche chi gli stava ancora scrivendo", liberi)

    # La cartella della scheda, che il Terminale mette davanti a ogni comando.
    WIN = os.name == "nt"
    CD, DOVE = ("cd /d", "cd") if WIN else ("cd", "pwd")
    via = casa / "via"
    r = usa("avvia", comando=f'{CD} "{via}" && echo x', di="utente")
    ver(not r.get("ok") and "non c'è più: adesso sei in quella della sessione" in r["errore"], "la cartella della scheda e' stata cancellata: lo dice", r)
    r = usa("avvia", comando=f'{CD} "{via}" && {DOVE}', di="utente")
    finche(lambda: not usa("leggi", numero=r["n"])["accesa"])
    ver(usa("leggi", numero=r["n"])["codice"] not in (0, None), "una cartella che non c'e' mai stata: risponde la shell", r)
    sotto = casa / "sotto"
    sotto.mkdir(exist_ok=True)

    def scrive(comando, chat="A", **a):
        n = usa("avvia", chat, comando=comando, di="utente", **a)["n"]
        finche(lambda: not usa("leggi", chat, numero=n)["accesa"], 30)
        return usa("leggi", chat, numero=n)
    r = scrive(f'{CD} "{sotto}" && {PY} -c "import os; print(os.getcwd())"')
    ver(r["testo"].strip() == str(sotto) and r["comando"].startswith(PY) and r["cartella"] == str(sotto), "parte dalla cartella della scheda, e nell'elenco si legge il comando com'era scritto", r)
    r = scrive(f'{CD} "{sotto}" && {CD} ".." && {DOVE}')
    ver(r["testo"].strip() == str(casa), "un altro «cd» parte da li'", r)
    n = usa("avvia", comando=f'{CD} "{sotto}" && {PY} "{casa / "server.py"}"', di="utente")["n"]
    attivita.ferma_in(casa)
    finche(lambda: not usa("leggi", numero=n)["accesa"])
    ver(usa("leggi", numero=n)["fermata"], "resta un programma della cartella della sessione: quando quella sparisce si ferma")
    n = usa("avvia", comando=PY.strip('"') if " " not in PY else "python", di="utente")["n"]
    usa("scrivi", numero=n, testo="print(20 + 22)")
    finche(lambda: "42" in usa("leggi", numero=n)["testo"])
    r = usa("leggi", numero=n)
    ver("42" in r["testo"] and r["accesa"], "«python» da solo risponde a ogni riga", r)
    usa("scrivi", numero=n, testo="exit()")
    finche(lambda: not usa("leggi", numero=n)["accesa"])
    ver(not usa("leggi", numero=n)["accesa"], "e si chiude")
    if WIN:
        r = scrive(f'{CD} "{casa}" && Get-ChildItem -Name')
        ver(r["codice"] == 0 and "server.py" in r["testo"] and r["secondi"] < 25, "i comandi di PowerShell vanno, anche dopo un «cd», e finiscono da soli", r)
        (strade, os.environ["PATH"]), (registro, pc_strumenti._dal_registro) = (os.environ["PATH"], os.path.join(os.environ["SystemRoot"], "System32")), (pc_strumenti._dal_registro, lambda n: [])
        r = scrive("ls -la")
        os.environ["PATH"], pc_strumenti._dal_registro = strade, registro
        ver(r["codice"] and "su Windows si usa dir" in r["testo"], "di un comando che su Windows non c'e' si dice quello giusto", r)

    # Le variabili di un terminale aperto adesso, e non quelle di quando si e' acceso il computer.
    nuovi, segnaposto = casa / "nuovi", casa / "segnaposto"
    nuovi.mkdir(exist_ok=True)
    if WIN:
        segnaposto.mkdir(exist_ok=True)
        (nuovi / "appenamesso.cmd").write_text("@echo arrivo da %JACK_NUOVI%\n")
        (nuovi / "where.cmd").write_text("@echo quello sbagliato\n")
        (segnaposto / "appenamesso.cmd").write_text("@echo Non e' stato trovato: installalo dal Microsoft Store & exit /b 9009\n")
        impostazioni = {"Path": [r"%SystemRoot%\system32;%JACK_CHI_LO_SA%\x;relativa", f"%JACK_NUOVI%;{nuovi}\\;{segnaposto}"], "JACK_NUOVI": [str(nuovi)]}
        registro, pc_strumenti._dal_registro = pc_strumenti._dal_registro, lambda n: impostazioni.get(n, [])
        strade, os.environ["PATH"] = os.environ["PATH"], f"{segnaposto};C:\\solo-di-jack;" + os.environ["PATH"]
        r, jack, altro = scrive("appenamesso"), pc_strumenti.comando(casa, "appenamesso"), scrive("where where")
        sue = [v.lower() for v in pc_strumenti.ambiente_utente()["PATH"].split(";")]
        os.environ["PATH"], pc_strumenti._dal_registro = strade, registro
        ver(r["testo"].strip() == f"arrivo da {nuovi}" and str(nuovi) in jack, "un programma appena installato si trova subito, senza riaprire Jack: nel Terminale e nei comandi di Jack", (r, jack))
        ver(sue[:4] == [os.path.expandvars(r"%SystemRoot%\system32").lower(), str(nuovi).lower(), str(segnaposto).lower(), "c:\\solo-di-jack"] and len(set(sue)) == len(sue) and "sbagliato" not in altro["testo"],
            "nell'ordine di un terminale aperto adesso: il segnaposto del Microsoft Store non gli resta davanti, e quello che ha solo Jack va in fondo", sue[:6])
    else:
        guscio = casa / "guscio.sh"   # la shell dell'utente, che dice anche altro
        guscio.write_text(f"#!/bin/sh\necho Benvenuto\nPATH='{nuovi}':$PATH; export PATH\n/bin/sh -c \"$2\"\necho Ciao\n")
        (nuovi / "appenamesso").write_text("#!/bin/sh\necho arrivo da fuori\n")
        for f in (guscio, nuovi / "appenamesso"):
            f.chmod(0o755)
        shell, os.environ["SHELL"] = os.environ.get("SHELL"), str(guscio)
        pc_strumenti.leggi_strade()
        ver(scrive("appenamesso")["testo"] == "arrivo da fuori\n" and "da fuori" in pc_strumenti.comando(casa, "appenamesso"), "i programmi si trovano dove li trova la shell dell'utente", pc_strumenti._STRADE)
        guscio.write_text("#!/bin/sh\nsleep 60\n")
        inizio = time.time()
        pc_strumenti.leggi_strade()
        ver(time.time() - inizio < 10 and str(nuovi) in pc_strumenti._STRADE["utente"], "e una shell che non risponde non ferma niente", time.time() - inizio)
        pc_strumenti._STRADE.clear()
        os.environ.pop("SHELL") if shell is None else os.environ.update(SHELL=shell)
    finto = types.SimpleNamespace(name="posix", environ={"PATH": "/usr/bin:/bin"})
    veri = pc_strumenti.os, pc_strumenti.sys
    pc_strumenti.os, pc_strumenti.sys = finto, types.SimpleNamespace(platform="darwin")
    solo, pc_strumenti._STRADE["utente"] = pc_strumenti.ambiente_utente()["PATH"], "/Users/lia/.nvm/bin:node_modules/.bin:/opt/homebrew/bin:/usr/bin"
    con = pc_strumenti.ambiente_utente()["PATH"]
    (pc_strumenti.os, pc_strumenti.sys), _ = veri, pc_strumenti._STRADE.clear()
    ver(solo == "/usr/bin:/bin:/opt/homebrew/bin:/usr/local/bin" and con == "/Users/lia/.nvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/local/bin", "sul Mac anche Homebrew, e nell'ordine dell'utente", (solo, con))

    # «activate», «set PORT=4000»: valgono anche per i comandi dopo, nella loro scheda.
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(casa / ".venv")], check=True)
    QUI = str(casa / ".venv")

    def prepara(comando, scheda="s"):
        return usa("avvia", "V", comando=comando, di="utente", scheda=scheda, prepara=True)

    def dice(cosa, scheda="s"):   # con un «python» che si cerca nel PATH, come fa chi scrive «pip install»
        return scrive(f'python -c "import os, sys; print({cosa})"', "V", scheda=scheda)
    ATTIVA, SET = (".venv\\Scripts\\activate", "set {}={}") if WIN else (". .venv/bin/activate", "export {}='{}'")
    r = prepara(ATTIVA)
    ver(r.get("ok") and not r["n"] and r["codice"] == 0 and r["ambiente"] == ".venv" and not r["testo"], "«activate» dice quale ambiente e' acceso, e non e' un programma", r)
    r = dice("sys.prefix")
    ver(r["testo"].strip().lower() == QUI.lower() and r["ambiente"] == ".venv" and r["scheda"] == "s", "e il «python» del comando dopo e' il suo", r)
    ver(dice("sys.prefix", "t")["testo"].strip().lower() != QUI.lower() and dice("sys.prefix", "t")["ambiente"] is None, "solo in quella scheda")
    prepara(SET.format("SALUTO", "perché è così"))
    prepara(SET.format("PORT", "4000"))
    r = dice("sys.prefix.endswith('.venv'), ascii(os.environ['SALUTO']), os.environ['PORT']")
    ver(r["testo"].strip() == "True 'perch\\xe9 \\xe8 cos\\xec' 4000", "«set» si somma a quello di prima, con gli accenti e senza spazi in piu'", r)
    nell_elenco = str(usa("elenco", "V"))
    ver("PORT=" not in nell_elenco and "così" not in nell_elenco and "activate" not in nell_elenco, "fra le attivita' non compare, e i valori non si leggono", nell_elenco)
    r = usa("avvia", "V", comando=f'{PY} -c "import os; print(os.environ.get(\'PORT\'))"', scheda="s", attesa=10)
    ver(usa("leggi", "V", numero=r["n"], attesa=5)["testo"].strip() == "None", "i programmi di Jack non le hanno", r)
    r = prepara(("nonce\\Scripts\\activate" if WIN else ". nonce/bin/activate"))
    ver(r["codice"] and r["testo"].strip() and r["ambiente"] == ".venv" and "jack" not in r["testo"], "se va male si legge perche', e resta com'era", r)
    if WIN:
        ver(prepara(".\\.venv\\Scripts\\Activate.ps1", "ps")["ambiente"] == prepara("source .venv/Scripts/activate", "sh")["ambiente"] == ".venv", "anche scritto per PowerShell o per Git Bash")
        prepara('$env:PORT = "50" + "00"', "ps")
        ver(dice("sys.prefix.endswith('.venv'), os.environ['PORT']", "ps")["testo"].strip() == "True 5000", "e «$env:PORT = …»")
    r = prepara("deactivate")
    ver(r["codice"] == 0 and r["ambiente"] == "" and dice("sys.prefix.endswith('.venv'), os.environ['PORT']")["testo"].strip() == "False 4000", "«deactivate» toglie l'ambiente e basta", r)
    ver(prepara(("nonce\\Scripts\\activate" if WIN else ". nonce/bin/activate"), "nuova")["ambiente"] is None and prepara(f"set OS={os.environ['OS']}" if WIN else "export PATH", "nuova")["ambiente"] is None,
        "se non riesce, o non cambia niente, in una scheda nuova non c'e' niente di preparato")
    # «source installa.sh»: puo' lavorare per minuti e fare domande. E' un programma come gli altri, e alla fine lascia le sue variabili.
    (casa / "installa.bat").write_text("@echo off\necho passo 1\nset /p NOME=Nome? \nset FATTO=%NOME%\ncd sotto\n")
    (casa / "installa.sh").write_text("echo passo 1\nprintf 'Nome? '\nread NOME\nexport FATTO=$NOME\ncd sotto\n")
    INSTALLA = ".\\installa.bat" if WIN else ". ./installa.sh"
    inizio, r = time.time(), prepara(INSTALLA, "lunga")
    n = r["n"]
    ver(n and r["accesa"] and "passo 1" in r["testo"] and time.time() - inizio < 8 and n in [x["n"] for x in usa("elenco", "V")["attivita"]], "quello che dura si vede come ogni programma, e non si ferma da solo", r)
    usa("scrivi", "V", numero=n, testo="Verdolini")
    finche(lambda: not usa("leggi", "V", numero=n)["accesa"])
    r = usa("leggi", "V", numero=n)
    ver(r["codice"] == 0 and r["qui"] == str(sotto) and r["ambiente"] == "" and r["testo"].replace("\n", "") == "passo 1Nome? ", "gli si risponde, e delle sue variabili non si legge niente", r)
    ver(dice("os.environ['FATTO']", "lunga")["testo"].strip() == "Verdolini", "ma ai comandi dopo valgono")
    n = prepara(INSTALLA, "ferma")["n"]
    usa("ferma", "V", numero=n)
    finche(lambda: not usa("leggi", "V", numero=n)["accesa"])
    r = usa("leggi", "V", numero=n)
    ver(r["fermata"] and r["ambiente"] is None and ("V", "ferma") not in attivita._SCHEDE, "e si ferma con «Ferma»", r)
    subito, attivita.SUBITO = attivita.SUBITO, 0
    r = prepara(SET.format("CHIAVE", "segreta"), "lenta")
    attivita.SUBITO = subito
    finche(lambda: not usa("leggi", "V", numero=r["n"])["accesa"])
    ver(r["n"] and "segreta" not in str(usa("elenco", "V")) + str(usa("leggi", "V", numero=r["n"])) and attivita._SCHEDE["V", "lenta"]["CHIAVE"] == "segreta", "su un PC lento anche «set» compare, ma non il valore", r)
    # Il segno prima e dopo le variabili arriva a pezzi, e un programma che resta acceso dopo si legge.
    x = attivita._TUTTE[r["n"]]
    x.segno, x.dopo, letti = "jackabc\n", "", []
    for pezzo in ("ciao ja", "ck", " e ja", "cka", "bc\n" + str(casa), "\nCHIAVE=segreta\nja", "ckabc\nsono ", "acceso"):
        letti.append(x._fin_qui(pezzo))
    ver("".join(letti) == "ciao jack e sono acceso" and letti[0] == "ciao ", "anche se il segno arriva a pezzi", letti)
    x.segno = "jackabc\n"
    ver([x._fin_qui("finisce in ja"), x._fin_qui("", True)] == ["finisce in ", "ja"], "e chi finisce allo stesso modo si legge intero")
    # Una riga in piu' passi la porta in fondo il PC, anche se nessuno la guarda.
    (casa / "aspetta.py").write_text("import os, time\nprint('uno', flush=True)\nwhile not os.path.exists('via-libera'): time.sleep(.05)\n")
    DOVE_SONO = f'{PY} -c "import os; print(os.getcwd(), os.environ.get(\'PORT\'))"'

    def riga(primo, *passi, scheda, **a):
        return usa("avvia", "R", comando=primo, di="utente", scheda=scheda, passi=[{"comando": c, "prepara": p} for c, p in passi], **a)

    def finisce(n):
        finche(lambda: not attivita._TUTTE[n].accesa, 30)
        return usa("leggi", "R", numero=n)
    r = riga(f"{PY} aspetta.py", (f'{CD} "sotto"', True), (SET.format("PORT", "4000"), True), (DOVE_SONO, False), (f"{PY} -c \"print(input())\"", False), scheda="r")
    ver(r["accesa"] and r["passi"] == 4 and "&& " + DOVE_SONO in r["comando"] and "4000" not in r["comando"], "una riga in piu' passi e' un'attivita' sola, e i valori non si leggono", r)
    usa("scrivi", "R", numero=r["n"], testo="Verdolini")
    (casa / "via-libera").write_text("")
    r = finisce(r["n"])
    ver(r["codice"] == 0 and r["testo"].split("\n") == ["uno", f"{sotto} 4000", "Verdolini", ""] and r["qui"] == r["cartella"] == str(sotto) and r["ambiente"] == "" and not r["non_lette"],
        "va avanti da sola: cartella, variabili, e quello che le si scrive lo legge chi lo aspetta", r)
    r = riga(SET.format("PORT", "5000"), (f'{CD} "sotto"', True), (f"{PY} ../chiede.py", False), scheda="r2", prepara=True)
    ver(r["n"] and r["accesa"], "anche se comincia da «set»: il programma si vede appena parte", r)
    usa("scrivi", "R", numero=r["n"], testo="Verdolini")
    r = finisce(r["n"])
    ver(r["codice"] == 3 and "Ciao Verdolini" in r["testo"] and r["qui"] == str(sotto), "e finisce come l'ultimo passo", r)
    r = finisce(riga(f"{PY} -c \"print(1)\"", (f'{CD} "manca"', True), (DOVE_SONO, False), scheda="r3")["n"])
    ver(r["codice"] and r["testo"].startswith("1\n") and str(casa) not in r["testo"] and r["passi"] == 1 and not r["qui"], "dove sbaglia si ferma", r)
    (casa / "via-libera").unlink()
    n = riga(f"{PY} aspetta.py", (DOVE_SONO, False), scheda="r4")["n"]
    usa("ferma", "R", numero=n)
    r = finisce(n)
    ver(r["fermata"] and str(casa) not in r["testo"], "e «Ferma» ferma tutta la riga", r)
    attivita.MAX_ACCESE, tetto = 0, attivita.MAX_ACCESE
    r, r2 = riga(SET.format("PORT", "5000"), (DOVE_SONO, False), scheda="r4b", prepara=True), riga(SET.format("PORT", "5000"), scheda="r4b", prepara=True)
    attivita.MAX_ACCESE = tetto
    ver("programmi accesi in sottofondo" in r.get("errore", "") and r2["codice"] == 0, "troppi programmi accesi: anche dopo «set», ma «set» da solo si puo'", (r, r2))
    r = finisce(riga(f"{PY} -c \"print(1)\"", ("echo \0", False), scheda="r4c")["n"])
    ver(r["codice"] == 1 and r["testo"].startswith("1\nIl comando non parte"), "un passo che non puo' partire: lo dice, e non resta acceso per sempre", r)
    vero, prima = pc_strumenti._mai_sul_pc, len(attivita._TUTTE)

    def non_li(testo, radice):
        if f'"{sotto}" && {DOVE_SONO}' in testo or "proibito" in testo:
            raise pc_strumenti.ErrorePC("Vietato.")
    pc_strumenti._mai_sul_pc = non_li
    r, r2 = riga(f"{PY} -c \"print(1)\"", ("echo proibito", False), scheda="r5"), finisce(riga(f"{PY} -c \"print(1)\"", (f'{CD} "sotto"', True), (DOVE_SONO, False), scheda="r5")["n"])
    pc_strumenti._mai_sul_pc = vero
    ver(r.get("errore") == "Vietato." and len(attivita._TUTTE) <= prima + 1 and r2["testo"] == "1\nVietato.\n" and r2["codice"] == 1, "i divieti: la riga intera prima di cominciare, e ogni passo dalla cartella in cui e' arrivato", (r, r2))
    attivita._SCHEDE.clear()
    r = usa("avvia", "V", comando="echo x", di="utente", scheda="s", pronta=True)
    ver("attivalo di nuovo" in r.get("errore", "") and usa("avvia", "V", comando="echo x", di="utente", scheda="s").get("ok"), "Jack sul PC e' ripartito: lo dice, invece di usare il Python sbagliato", r)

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
    dopo_cd = f'{CD} "{casa}" && echo ciao'
    r = usa("avvia", comando="echo ciao")
    r2, r3 = usa("avvia", comando=dopo_cd), prepara(dopo_cd)
    pc_strumenti._mai_sul_pc = vero
    ver(r.get("errore") == r2.get("errore") == r3.get("errore") == "Vietato." and chiesti == ["echo ciao", dopo_cd, dopo_cd] and len(attivita._TUTTE) == prima, "un comando vietato non parte, e il controllo lo vede intero", (r, chiesti))

    # «Stop» mentre parte: si ferma; dopo, il segno del comando non la tocca piu'.
    r = usa("avvia", comando=f"{PY} server.py", segno="s1", attesa=15)
    pc_strumenti.ferma_comandi("s1")
    ver(usa("leggi", numero=r["n"])["accesa"], "partita, «Stop» in chat non la spegne")
    ora = time.monotonic()
    r2 = usa("leggi", numero=r["n"], da=50000, attesa=8)
    ver(r2["a"] < 50000 and r2["accesa"] and time.monotonic() - ora < 3, "chi aveva letto piu' di quanto c'e' guardava un altro programma, di prima che Jack ripartisse: lo sa subito", (r2["a"], time.monotonic() - ora))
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
    finite = []
    for pezzi in (("98%\r99%\r100%\r\r\nfatto\r\n",), ("98%\r99%\r100%", "\r", "\r", "\nfatto\r\n"), ("98%\r99%\r100%\r", "\r\nfatto\r", "\n")):   # print(…, end="\r"), e alla fine print()
        x.testo = ""
        for pezzo in pezzi:
            x._aggiungi(pezzo)
        finite.append(x.testo)
    ver(all(t.endswith("100%\nfatto\n") for t in finite), "una barra veloce che arriva al 100% resta al 100%", finite)
    inizio = time.time()
    x._aggiungi("\r" * 200_000 + "x")
    x._aggiungi("\r" * 200_000)
    x._aggiungi("", True)
    ver(time.time() - inizio < 2, "e mille ritorni a capo di fila non fermano niente", time.time() - inizio)
finally:
    attivita.ferma_tutte()
    shutil.rmtree(casa, ignore_errors=True)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
