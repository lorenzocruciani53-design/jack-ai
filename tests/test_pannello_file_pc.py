"""Jack Code, le sezioni File e Modifiche: la parte che gira sul PC (app/pc_strumenti.py), su una cartella finta. La pagina la prova
test_pannello_file.py."""
import base64
import json
import os
import pathlib
import shutil
import sys
import tempfile
import threading
import time

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
PROVA = pathlib.Path(tempfile.mkdtemp(prefix="jack_file_pc_")).resolve()
os.environ["JACK_PC_DATI"] = str(PROVA / "dati")
QUI = PROVA / "progetto"
QUI.mkdir()

from app import attivita, pc_strumenti as ps  # noqa: E402

ps._di_sistema = lambda p: False  # la cartella di prova sta tra quelle temporanee: qui non e' questo che si prova
ps.radice_valida = lambda cartella: pathlib.Path(cartella).resolve()
ok = True


def ver(cond, nome, extra=""):
    global ok
    print("OK  " if cond else "FAIL", nome, "" if cond else extra)
    ok &= bool(cond)


def chiedi(azione, chat="chat-a", titolo="Sito del bar", **a):
    """Come arriva dal server: Jack in una chat, o l'utente dal pannello (editor:chat)."""
    return ps.esegui(azione, {"cartella": str(QUI), "chat": chat, "titolo": titolo, **a})


def metti(nome, testo):
    p = QUI / nome
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(testo if isinstance(testo, bytes) else testo.encode("utf-8"))


def testo(nome):
    return (QUI / nome).read_bytes().decode("utf-8")


def cambiati(chat="chat-a"):
    return {v["percorso"]: v for v in chiedi("modifiche", chat)["file"]}


def comanda(codice, chat="chat-a", titolo="Sito del bar"):
    """Un comando di Jack: un programma che lavora sui file della cartella."""
    return chiedi("comando", chat, titolo, comando=f'"{sys.executable}" -c "{codice}"')


try:
    # ------------------------------------------------------------ F12: quante righe
    metti("dati.sql", "-- vecchio\nSELECT 1;\n-- altro\n")
    chiedi("leggi", percorso="dati.sql")
    chiedi("scrivi", percorso="dati.sql", contenuto="SELECT 1;\n++i;\n")
    v = cambiati()["dati.sql"]
    ver((v["piu"], v["meno"]) == (1, 2), "i commenti «--» tolti e le righe «++» aggiunte si contano", v)
    d = chiedi("differenze", percorso="dati.sql")
    ver((d["piu"], d["meno"]) == (1, 2) and "--- vecchio" in d["righe"] and "+++i;" in d["righe"], "anche nel confronto", d)

    # ------------------------------------------------------------ F7: «Annulla» e quello che hai scritto con un altro programma
    metti("app.js", "uno\ndue\n")
    chiedi("modifica", percorso="app.js", vecchio="uno", nuovo="UNO")
    r = chiedi("riporta", percorso="app.js")
    ver(r["ok"] and testo("app.js") == "uno\ndue\n", "se l'ha cambiato solo Jack si torna indietro subito", r)
    chiedi("modifica", percorso="app.js", vecchio="uno", nuovo="UNO")
    metti("app.js", "UNO\ndue\nmia\n")
    r = chiedi("riporta", percorso="app.js")
    ver(not r["ok"] and r.get("conflitto") == "cambiato" and r.get("fuori") is True and not r.get("anche") and testo("app.js") == "UNO\ndue\nmia\n",
        "se dopo l'ha cambiato un altro programma si ferma e lo dice", r)
    r = chiedi("riporta", percorso="app.js", forza=True)
    ver(r["ok"] and r.get("rimettibile") is True and testo("app.js") == "uno\ndue\n" and "app.js" not in cambiati(), "se va bene lo stesso torna indietro", r)
    r = chiedi("rimetti", percorso="app.js")
    ver(r["ok"] and testo("app.js") == "UNO\ndue\nmia\n" and "app.js" in cambiati(), "e quello che hai tolto si rimette", r)
    r = chiedi("rimetti", percorso="app.js")
    ver(not r["ok"] and testo("app.js") == "UNO\ndue\nmia\n", "una volta sola", r)
    r = chiedi("riporta", percorso="app.js")
    ver(not r["ok"] and r.get("fuori") is True, "le righe di fuori restano di fuori: la volta dopo si chiede di nuovo", r)
    r = chiedi("ripristina", percorso="app.js")
    ver(not r["ok"] and testo("app.js") == "UNO\ndue\nmia\n", "anche se lo chiedi in chat", r)
    metti("app.js", "UNO\ndue\n")
    r = chiedi("riporta", percorso="app.js")
    ver(r["ok"] and testo("app.js") == "uno\ndue\n", "riportato a una versione che aveva scritto Jack non c'e' niente da perdere", r)

    chiedi("rimetti", percorso="app.js")
    chiedi("modifica", percorso="app.js", vecchio="due", nuovo="DUE")
    passi = [(chiedi("ripristina", percorso="app.js")["ok"], testo("app.js")) for _ in range(3)]
    ver(passi == [(True, "UNO\ndue\n"), (True, "uno\ndue\n"), (False, "uno\ndue\n")], "ripensandoci in chat si torna ancora indietro un passo alla volta", passi)
    r = chiedi("rimetti", percorso="app.js")
    ver(not r["ok"] and testo("app.js") == "uno\ndue\n", "quello che annulli in chat non si rimette da qui", r)

    chiedi("scrivi", percorso="nuovo.js", contenuto="a\n")
    metti("nuovo.js", "a\nmia\n")
    r = chiedi("riporta", percorso="nuovo.js")
    ver(not r["ok"] and r.get("fuori") is True and testo("nuovo.js") == "a\nmia\n", "un file creato da Jack e cambiato da te non si toglie senza dirlo", r)
    r = chiedi("riporta", percorso="nuovo.js", forza=True)
    ver(r["ok"] and r.get("rimettibile") is True and not (QUI / "nuovo.js").exists(), "confermato si toglie", r)
    r = chiedi("rimetti", percorso="nuovo.js")
    ver(r["ok"] and testo("nuovo.js") == "a\nmia\n" and cambiati()["nuovo.js"]["stato"] == "nuovo", "e si rimette", r)
    chiedi("riporta", percorso="nuovo.js", forza=True)
    metti("nuovo.js", "un altro\n")
    r = chiedi("rimetti", percorso="nuovo.js")
    ver(not r["ok"] and r.get("conflitto") == "cambiato" and testo("nuovo.js") == "un altro\n", "se intanto ce n'e' un altro col suo nome non si tocca", r)

    metti("foto.bin", b"\x00\x01")
    chiedi("elimina", percorso="foto.bin")
    r = chiedi("riporta", percorso="foto.bin")
    ver(r["ok"] and r.get("rimettibile") is False and (QUI / "foto.bin").read_bytes() == b"\x00\x01", "un file eliminato torna, e non c'e' niente da rimettere", r)

    metti("due.txt", "uno\ndue\n")
    chiedi("modifica", percorso="due.txt", vecchio="uno", nuovo="UNO")
    chiedi("modifica", "chat-b", "Colori nuovi", percorso="due.txt", vecchio="due", nuovo="DUE")
    r = chiedi("riporta", percorso="due.txt")
    ver(not r["ok"] and r.get("anche") == ["la chat «Colori nuovi»"] and not r.get("fuori"), "un'altra chat: si dice quale", r)
    metti("due.txt", "UNO\nDUE\nmia\n")
    r = chiedi("riporta", percorso="due.txt")
    ver(not r["ok"] and r.get("anche") == ["la chat «Colori nuovi»"] and r.get("fuori") is True, "tutt'e due: si dicono tutt'e due", r)

    # ------------------------------------------------------------ F13: gli accenti di una volta
    metti("clienti.csv", "città;€ 5\r\n".encode("cp1252"))
    d = chiedi("grezzo", percorso="clienti.csv")
    letto = base64.b64decode(d["b64"]).decode("cp1252")
    r = chiedi("scrivi", "editor:chat-a", percorso="clienti.csv", contenuto=letto.replace("\r\n", "\n") + "Forlì;€ 1\n", vista=d["impronta"], base=letto.replace("\r\n", "\n"))
    ver(r["ok"] and (QUI / "clienti.csv").read_bytes() == "città;€ 5\r\nForlì;€ 1\r\n".encode("cp1252"), "salvato dall'editor resta con gli accenti e gli a capo che aveva", (QUI / "clienti.csv").read_bytes())
    r = chiedi("scrivi", "editor:chat-a", percorso="clienti.csv", contenuto="città;€ 5 😀\n", vista=r["impronta"])
    ver(r["ok"] and (QUI / "clienti.csv").read_bytes() == "città;€ 5 😀\r\n".encode("utf-8"), "se ci scrivi una faccina passa agli accenti di oggi, senza punti interrogativi", (QUI / "clienti.csv").read_bytes())

    # Un .bat del Prompt dei comandi: «ì» li' e' il byte 8D, che negli accenti di Windows non c'e'. La pagina lo legge col suo numero.
    di_windows = lambda dati: "".join(chr(b) if b in (0x81, 0x8d, 0x8f, 0x90, 0x9d) else bytes([b]).decode("cp1252") for b in dati)
    for nome, scritto in (("avvisa.bat", "echo Così è finita\r\necho chiuso di lunedì\r\n".encode("cp850")), ("tutti.txt", bytes(range(32, 256)) + b"\r\n")):
        metti(nome, scritto)
        d = chiedi("grezzo", percorso=nome)
        letto = di_windows(base64.b64decode(d["b64"])).replace("\r\n", "\n")
        r = chiedi("scrivi", "editor:chat-a", percorso=nome, contenuto=letto + "pause\n", vista=d["impronta"], base=letto)
        ver(r["ok"] and (QUI / nome).read_bytes() == scritto + b"pause\r\n", f"{nome} salvato dall'editor resta byte per byte com'era, con la riga in piu'", (QUI / nome).read_bytes())
        chiedi("leggi", percorso=nome)
        r = chiedi("modifica", percorso=nome, vecchio="pause", nuovo="pausa")
        ver(r["ok"] and (QUI / nome).read_bytes() == scritto + b"pausa\r\n", f"{nome} cambiato da Jack anche", (QUI / nome).read_bytes())
    r = chiedi("scrivi", "editor:chat-a", percorso="avvisa.bat", contenuto="echo Così ✓\n", vista=chiedi("grezzo", percorso="avvisa.bat")["impronta"])
    ver(r["ok"] and (QUI / "avvisa.bat").read_bytes() == "echo Così ✓\r\n".encode("utf-8"), "un segno che negli accenti di Windows non c'e' lo fa passare a quelli di oggi", (QUI / "avvisa.bat").read_bytes())

    # ------------------------------------------------------------ F11: quello che cambiano i comandi
    metti("vecchio.js", "uno\ndue\n")
    metti("altro.js", "a\n")
    r = comanda("import os; os.rename('vecchio.js','main.js'); open('risultato.csv','w').write('x\\ny\\n'); os.makedirs('node_modules'); open('node_modules/m.js','w'); open('.env','w')")
    ver(r["ok"] and "Codice di uscita 0" in r["testo"] and sorted(r.get("cambiati") or []) == [["main.js", "nato"], ["risultato.csv", "nato"], ["vecchio.js", "sparito", "main.js"]],
        "un comando dice quali file ha fatto nascere, rinominato (e come si chiamano adesso) e tolto (non quelli delle cartelle che si rifanno, ne' i riservati)", r)
    c = cambiati()
    ver(c.get("risultato.csv", {}).get("stato") == "nuovo" and c["risultato.csv"]["piu"] == 2 and c["risultato.csv"].get("comando") is True, "un file nato da un comando e' in Modifiche", c)
    ver("risultato.csv" not in cambiati("chat-b"), "di un'altra chat no")
    ver(c.get("main.js", {}).get("stato") == "spostato" and "piu" not in c["main.js"] and c.get("vecchio.js", {}).get("stato") == "eliminato", "anche uno rinominato, e il nome che non c'e' piu'", c)
    d, r = chiedi("differenze", percorso="main.js"), chiedi("riporta", percorso="main.js", forza=True)
    ver(d.get("comando") is True and d.get("era") == "vecchio.js" and not r["ok"] and testo("main.js") == "uno\ndue\n", "uno rinominato non si toglie: sarebbe perso", [d, r])
    ver(chiedi("differenze", percorso="vecchio.js").get("ora") == "main.js", "e del nome di prima si dice dov'e' adesso")
    ver(chiedi("grezzo", percorso="vecchio.js")["errore"].endswith(" non esiste."), "la pagina riconosce cosi' un file aperto che non c'e' piu' (leggiFileEd in jackcode.js)")
    ver(c["vecchio.js"].get("sparito") is True and "sparito" not in c["main.js"], "e non ne chiude la scheda")
    metti("via.js", "x\n")
    r = comanda("import os; os.remove('via.js')")
    ver(r["cambiati"] == [["via.js", "sparito"]] and chiedi("differenze", percorso="via.js").get("ora") == "", "di uno tolto e basta no", r)
    metti("lista.js", "x\n")
    chiedi("modifica", percorso="lista.js", vecchio="x", nuovo="y")
    (QUI / "lista.js").unlink()
    ver(cambiati()["lista.js"]["stato"] == "eliminato" and cambiati()["lista.js"].get("sparito") is True, "cambiato da Jack e poi tolto da te: nemmeno di questo c'e' una copia uguale, e la scheda non si chiude", cambiati()["lista.js"])
    metti("lista.js", "y\n")
    chiedi("elimina", percorso="lista.js")
    ver(cambiati()["lista.js"]["stato"] == "eliminato" and "sparito" not in cambiati()["lista.js"], "eliminato da Jack si'", cambiati()["lista.js"])
    r = chiedi("riporta", percorso="vecchio.js", forza=True)
    ver(chiedi("differenze", percorso="vecchio.js").get("comando") is True and not r["ok"] and "un comando" in r["errore"], "di uno tolto da un comando non c'e' una copia, e si dice", r)
    r = chiedi("riporta", percorso="risultato.csv")
    ver(r["ok"] and r.get("rimettibile") is True and not (QUI / "risultato.csv").exists() and "risultato.csv" not in cambiati(), "uno nato si puo' togliere", r)
    r = chiedi("rimetti", percorso="risultato.csv")
    ver(r["ok"] and testo("risultato.csv").split() == ["x", "y"] and cambiati()["risultato.csv"]["stato"] == "nuovo", "e rimettere", r)
    r = chiedi("scrivi", percorso="risultato.csv", contenuto="z\n")
    ver(not r["ok"] and r.get("conflitto") == "mai", "prima di riscriverlo Jack lo deve leggere", r)

    chiedi("scrivi", percorso="bozza.js", contenuto="1\n2\n3\n")
    comanda("import os; os.makedirs('src'); os.rename('bozza.js','src/fatto.js')")
    c = cambiati()
    ver(c.get("src/fatto.js", {}).get("stato") == "nuovo" and c["src/fatto.js"]["piu"] == 3 and "bozza.js" not in c, "creato da Jack e poi spostato: e' nuovo, con le sue righe", c)
    comanda("import os; os.remove('src/fatto.js')")
    ver("src/fatto.js" not in cambiati(), "nato e tolto nella stessa sessione: niente")
    chiedi("scrivi", percorso="src/vuoto.py", contenuto="")
    ver(cambiati().get("src/vuoto.py", {}).get("stato") == "nuovo", "uno nuovo e vuoto c'e'", cambiati())
    metti("rapporto.txt", "di ieri\n")
    comanda("import os; os.remove('rapporto.txt')")
    comanda("open('rapporto.txt','w').write('di oggi\\n')")
    c, r = cambiati().get("rapporto.txt", {}), chiedi("riporta", percorso="rapporto.txt", forza=True)
    ver(c.get("stato") == "modificato" and "piu" not in c and not r["ok"] and testo("rapporto.txt").split() == ["di", "oggi"], "tolto da un comando e rifatto da un altro: non e' un file nuovo da togliere", [c, r])

    metti("listino.txt", "uno\ndue\n")
    comanda("open('listino.txt','a').write('tre\\n')")
    c, r = cambiati(), chiedi("riporta", percorso="listino.txt")
    ver(c.get("listino.txt", {}).get("stato") == "modificato" and "piu" not in c["listino.txt"] and not r["ok"], "uno cambiato da un comando c'e', senza un prima da mostrare", [c, r])
    chiedi("modifica", percorso="listino.txt", vecchio="uno", nuovo="UNO")
    c = cambiati()["listino.txt"]
    ver((c.get("piu"), c.get("meno")) == (1, 1), "quello che ci cambia Jack dopo si vede", c)
    r = chiedi("riporta", percorso="listino.txt")
    ver(r["ok"] and testo("listino.txt").split() == ["uno", "due", "tre"] and "resta" in r["esito"] and "piu" not in cambiati()["listino.txt"], "e si annulla, senza toccare quello del comando", r)

    metti("stile.css", "a{}\nb{}\n")
    chiedi("modifica", percorso="stile.css", vecchio="a{}", nuovo="c{}")
    comanda("open('stile.css','a').write('d{}\\n')")
    r = chiedi("ripristina", percorso="stile.css")
    ver(not r["ok"] and "un comando di questa chat" in r["errore"] and "d{}" in testo("stile.css"), "in chat si torna indietro solo se va bene perdere anche quello che ha cambiato il comando", r)
    r = chiedi("riporta", percorso="stile.css")
    ver(r["ok"] and testo("stile.css") == "a{}\nb{}\n", "«Annulla» in Modifiche riporta a com'era all'inizio, comando compreso: e' della stessa sessione", r)

    chiamate, vera = [], ps._foto
    ps._foto = lambda radice: chiamate.append(1) or vera(radice)
    r = chiedi("comando", comando="dir" if os.name == "nt" else "ls")
    ver(r["ok"] and r["cambiati"] == [] and not chiamate, "un comando che guarda e basta non costa niente", [r.get("cambiati"), chiamate])

    aspetta = "import os,time; n={!r}; open(n,'w'); fine=time.time()+20\nwhile len([x for x in os.listdir() if x.startswith('insieme-')])<{} and time.time()<fine: time.sleep(.05)"
    for (nome, chat_due, quanti), quale in (((("insieme-1", "insieme-2"), "chat-b", 2), "di due sessioni"), ((("insieme-3", "insieme-4"), "chat-a", 4), "della stessa")):
        for i, n in enumerate(nome):
            metti(f"{n}.py", aspetta.format(n, quanti))
        fatti = [None, None]
        fili = [threading.Thread(target=lambda i=i, n=n, c=c: fatti.__setitem__(i, chiedi("comando", c, "Due", comando=f'"{sys.executable}" {n}.py')))
                for i, (n, c) in enumerate(zip(nome, ("chat-a", chat_due)))]
        [f.start() for f in fili], [f.join() for f in fili]
        a, b = chiedi("modifiche"), chiedi("modifiche", "chat-b")
        nomi = {v["percorso"] for x in (a, b) for v in x["file"]}
        if chat_due == "chat-b":
            ver(not nomi & set(nome) and a["mancano"] and b["mancano"], f"due comandi insieme {quale}: non si sa di chi sono i file, e si dice", [fatti, nomi])
        else:
            ver(set(nome) <= nomi, f"due comandi insieme {quale}: ci sono tutt'e due", [fatti, nomi])

    ver(not chiedi("modifiche", "chat-c")["mancano"], "in una sessione senza comandi non si dice niente")
    r = comanda("[open(f'tanti-{i}','w') for i in range(101)]", "chat-c")
    d = chiedi("modifiche", "chat-c")
    ver(r["ok"] and r["cambiati"] is None and d["mancano"] is True and d["file"] == [], "un comando che ne crea centinaia non riempie l'elenco: si dice", d)
    ps.MAX_FOTO, chiamate[:] = 3, []
    r, d = comanda("open('uno-solo','w')", "chat-d"), chiedi("modifiche", "chat-d")
    comanda("open('uno-solo','a')", "chat-d")
    ver(r["ok"] and d["mancano"] is True and d["file"] == [] and len(chiamate) == 1, "nemmeno una cartella con troppi file, e non ci si riprova ogni volta", [d, chiamate])
    ps.MAX_FOTO = 20_000
    ps._IMMENSE.clear()
    ps.DURA_POCO, poco = 0, ps.DURA_POCO
    comanda("1", "chat-f")
    ver(not chiedi("modifiche", "chat-f")["mancano"], "un programma rimasto acceso a lungo che non ha cambiato niente: niente")
    r, d = comanda("open('diario.txt','w').write('1')", "chat-f"), chiedi("modifiche", "chat-f")
    ver(r["cambiati"] is None and d["mancano"] is True and d["file"] == [], "se ha cambiato qualcosa non si elenca, e si dice", d)
    ps.DURA_POCO = poco
    ps._voci_registro, vere_voci = lambda *a: 1 / 0, ps._voci_registro
    r = comanda("open('rotto','w')", "chat-d")
    ps._voci_registro = vere_voci
    ver(r["ok"] and "Codice di uscita 0" in r["testo"], "se il confronto non riesce il comando e' riuscito lo stesso", r)

    r = ps.esegui("attivita_avvia", {"cartella": str(QUI), "chat": "chat-e", "di": "utente", "attesa": 20, "comando": f'"{sys.executable}" -c "open(\'punteggi.json\',\'w\').write(\'1\')"'})
    v = cambiati("chat-e").get("punteggi.json", {})
    ver(r["ok"] and not r["accesa"] and v.get("stato") == "nuovo" and v.get("comando") is True, "un file creato da un tuo programma, dal Terminale o con «Esegui»", [r, v])
    metti("scarica.py", "import sys, time\nopen(sys.argv[1], 'w').write('1')\nprint('pronto', flush=True)\ntime.sleep(60)\n")
    for chat, file, ferma in (("chat-g", "scaricati.csv", None), ("chat-h", "copiati.csv", attivita.ferma_in)):
        su = {"cartella": str(QUI), "chat": chat}
        n = ps.esegui("attivita_avvia", {**su, "di": "utente", "comando": f'"{sys.executable}" scarica.py {file}'})["n"]
        for _ in range(60):
            if "pronto" in ps.esegui("attivita_leggi", {**su, "numero": n, "attesa": 1})["testo"]:
                break
        ferma(QUI) if ferma else ps.esegui("attivita_ferma", {**su, "numero": n})
        for _ in range(200):
            if not (r := ps.esegui("attivita_leggi", {**su, "numero": n}))["accesa"]:
                break
            time.sleep(0.05)
        v = cambiati(chat).get(file, {})
        ver(r["fermata"] and (QUI / file).exists() and (not v if ferma else v.get("stato") == "nuovo"),
            "se la cartella sta per sparire (una copia temporanea) non si segna niente" if ferma else "un programma che fermi tu: quello che ha scritto intanto si vede", [r, v])
    r = chiedi("elimina", "chat-e", percorso="punteggi.json")
    ver(not r["ok"] and "un comando dell'utente" in r["errore"], "Jack non te lo elimina senza averlo guardato", r)
    ver(all(v.get("toglie") == [] for v in ps._voci_registro(QUI) if v["azione"] in ("nato", "cambiato", "sparito", "comando")), "un Jack di prima queste righe del registro le salta")

    # Le azioni di prima che si segnassero le versioni: non si sa, e non si chiede.
    metti("prima.txt", "uno\n")
    chiedi("modifica", percorso="prima.txt", vecchio="uno", nuovo="UNO")
    reg = ps._registro(QUI)
    voci = [json.loads(x) for x in reg.read_text(encoding="utf-8").splitlines()]
    reg.write_text("".join(json.dumps({k: x for k, x in v.items() if k != "segno"}) + "\n" for v in voci), encoding="utf-8")
    metti("prima.txt", "UNO\nmia\n")
    r = chiedi("riporta", percorso="prima.txt")
    ver(r["ok"] and testo("prima.txt") == "uno\n", "con un registro vecchio come prima", r)
finally:
    shutil.rmtree(PROVA, ignore_errors=True)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
