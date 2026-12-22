"""Piu' chat di Jack (e l'utente nell'editor) sugli stessi file del PC: nessuna cancella il lavoro di un'altra, e se non
puo' fare una cosa lo dice con il motivo vero (app/insieme.py, app/pc_strumenti.py)."""
import os
import pathlib
import shutil
import sys
import tempfile
import threading
import time

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
PROVA = pathlib.Path(tempfile.mkdtemp(prefix="jack_insieme_")).resolve()
os.environ["JACK_PC_DATI"] = str(PROVA / "dati")
QUI = PROVA / "progetto"
QUI.mkdir()

from app import insieme, pc_strumenti as ps  # noqa: E402

ps._di_sistema = lambda p: False  # la cartella di prova sta tra quelle temporanee: qui non e' questo che si prova
ps.radice_valida = lambda cartella: pathlib.Path(cartella).resolve()
SUBITO, ps.SUBITO = ps.SUBITO, 0  # il testo di adesso insieme al «no» si prova a parte, piu' sotto

ok = True


def ver(cond, nome, extra=""):
    global ok
    print("OK  " if cond else "FAIL", nome, "" if cond else extra)
    ok &= bool(cond)


def chiedi(azione, chat="", titolo="", **a):
    """Come arriva dal server: con la chat che lo chiede."""
    return ps.esegui(azione, {"cartella": str(QUI), **({"chat": chat, "titolo": titolo} if chat else {}), **a})


def A(azione, **a):
    return chiedi(azione, "chat-a", "Sito del bar", **a)


def B(azione, **a):
    return chiedi(azione, "chat-b", "Colori nuovi", **a)


def testo(nome):
    return (QUI / nome).read_text(encoding="utf-8")


def metti(nome, contenuto):
    p = QUI / nome
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(contenuto if isinstance(contenuto, bytes) else contenuto.encode("utf-8"))


try:
    # ------------------------------------------------------------ riscrivere un file che un'altra chat ha cambiato
    metti("index.html", "<h1>Bar</h1>\n<p>uno</p>\n<p>due</p>\n")
    A("leggi", percorso="index.html")
    r = B("modifica", percorso="index.html", vecchio="<p>due</p>", nuovo="<p>due, in rosso</p>")
    ver(r["ok"], "l'altra chat cambia una riga", r)
    r = A("scrivi", percorso="index.html", contenuto="<h1>Bar Roma</h1>\n<p>uno</p>\n<p>due</p>\n")
    ver(not r["ok"] and r.get("conflitto") == "cambiato", "la riscrittura intera non parte", r)
    ver("in rosso" in testo("index.html"), "le modifiche dell'altra chat ci sono ancora", testo("index.html"))
    ver("«Colori nuovi»" in r["errore"] and "pochi secondi fa" in r["errore"] and "Rileggilo" in r["errore"],
        "si dice chi l'ha cambiato, quando e cosa fare", r["errore"])
    A("leggi", percorso="index.html")
    r = A("scrivi", percorso="index.html", contenuto="<h1>Bar Roma</h1>\n<p>uno</p>\n<p>due, in rosso</p>\n")
    ver(r["ok"] and not r["nuovo"] and testo("index.html").startswith("<h1>Bar Roma"), "riletto: adesso si riscrive", r)
    r = A("scrivi", percorso="index.html", contenuto="<h1>Bar Roma 2</h1>\n<p>uno</p>\n<p>due, in rosso</p>\n")
    ver(r["ok"], "la propria versione si riscrive senza rileggere", r)

    # ------------------------------------------------------------ con il «no» arriva subito il testo di adesso
    ps.SUBITO = SUBITO
    metti("orari.txt", "lun 9-18\nmar 9-18\nmer chiuso\n")
    A("leggi", percorso="orari.txt")
    B("modifica", percorso="orari.txt", vecchio="mer chiuso", nuovo="mer 9-13")
    r = A("scrivi", percorso="orari.txt", contenuto="lun 8-18\nmar 9-18\nmer chiuso\n")
    ver(not r["ok"] and "mer 9-13" in r.get("adesso", "") and "Rileggilo" not in r["errore"],
        "un file corto: il testo di adesso arriva insieme al «no», senza un'altra lettura", r)
    ver(testo("orari.txt").endswith("mer 9-13\n"), "e intanto il file resta com'e'")
    ver(A("scrivi", percorso="orari.txt", contenuto="lun 8-18\nmar 9-18\nmer 9-13\n")["ok"], "visto quello, si riscrive subito")
    metti("grosso.txt", "".join(f"riga {i} con un po' di testo\n" for i in range(2000)))
    r = A("scrivi", percorso="grosso.txt", contenuto="corto\n")
    ver(not r["ok"] and "adesso" not in r and "leggi_file" in r["errore"], "un file lungo no: va riletto", {k: str(v)[:200] for k, v in r.items()})
    ps.SUBITO = 0

    # ------------------------------------------------------------ mai letto, letto a pezzi, dopo un riavvio
    metti("lungo.txt", "".join(f"riga {i}\n" for i in range(1, 101)))
    r = A("scrivi", percorso="lungo.txt", contenuto="corto\n")
    ver(not r["ok"] and r.get("conflitto") == "mai" and "leggi_file" in r["errore"] and testo("lungo.txt").count("\n") == 100,
        "un file che esiste e non si e' letto non si riscrive", r)
    A("leggi", percorso="lungo.txt", da=1, a=40)
    r = A("scrivi", percorso="lungo.txt", contenuto="corto\n")
    ver(not r["ok"] and r.get("conflitto") == "a_pezzi", "letto solo in parte: il resto non si butta", r)
    A("leggi", percorso="lungo.txt", da=38, a=100)
    ver(A("scrivi", percorso="lungo.txt", contenuto="uno\ndue\n")["ok"], "letto in due volte, tutto: si riscrive")
    ps._VISTI = insieme.Visti()
    ps._CAMBIATI.clear()
    ver(A("scrivi", percorso="lungo.txt", contenuto="uno\ndue\ntre\n")["ok"], "Jack sul PC riavviato: la propria versione si riscrive")
    ps._VISTI = insieme.Visti()
    ps._CAMBIATI.clear()
    r = B("scrivi", percorso="lungo.txt", contenuto="x\n")
    ver(not r["ok"] and "«Sito del bar»" in r["errore"], "riavviato: di chi e' il file lo dice il registro", r)
    metti("vuoto.txt", b"")
    ver(A("scrivi", percorso="vuoto.txt", contenuto="ecco\n")["ok"], "un file vuoto non ha niente da perdere")
    r = A("scrivi", percorso="nuovo.txt", contenuto="uno\n")
    ver(r["ok"] and r["nuovo"] and r["righe"] == 1, "un file nuovo si crea come sempre", r)

    # ------------------------------------------------------------ modificare un pezzo vale sulla versione di adesso
    metti("stile.css", "a { color: red }\nb { color: blue }\nc { color: green }\n")
    A("leggi", percorso="stile.css")
    B("leggi", percorso="stile.css")
    r = B("modifica", percorso="stile.css", vecchio="color: green", nuovo="color: gold")
    ver(r["ok"] and "intanto" not in r, "una modifica normale non dice niente di piu'", r)
    r = A("modifica", percorso="stile.css", vecchio="color: red", nuovo="color: pink")
    ver(r["ok"] and testo("stile.css") == "a { color: pink }\nb { color: blue }\nc { color: gold }\n",
        "due chat su righe diverse: restano tutte e due le modifiche", testo("stile.css"))
    ver(r.get("intanto", {}).get("da") == "la chat «Colori nuovi»", "e chi modifica sa che intanto era cambiato", r)
    r = A("scrivi", percorso="stile.css", contenuto="tutto da capo\n")
    ver(not r["ok"] and r.get("conflitto") == "a_pezzi", "ma per riscriverlo tutto deve prima rileggerlo", r)
    r = B("modifica", percorso="stile.css", vecchio="color: red", nuovo="color: black")
    ver(not r["ok"] and "«Sito del bar»" in r["errore"], "il pezzo che non c'e' piu': si dice chi l'ha cambiato", r)
    A("leggi", percorso="stile.css")
    A("modifica", percorso="stile.css", vecchio="color: blue", nuovo="color: navy")
    ver(A("scrivi", percorso="stile.css", contenuto="a { color: pink }\n")["ok"], "letto tutto e poi modificato: lo conosce ancora tutto")

    # ------------------------------------------------------------ tutte insieme nello stesso momento
    metti("tanti.txt", "".join(f"posto {i} vuoto\n" for i in range(60)))
    guai = []

    def riempi(chat, numeri):
        for i in numeri:
            r = chiedi("modifica", chat, chat, percorso="tanti.txt", vecchio=f"posto {i} vuoto\n", nuovo=f"posto {i} di {chat}\n")
            if not r["ok"]:
                guai.append(r["errore"])

    fili = [threading.Thread(target=riempi, args=(f"chat-{k}", range(k, 60, 3))) for k in range(3)]
    [f.start() for f in fili]
    [f.join() for f in fili]
    ver(not guai and testo("tanti.txt") == "".join(f"posto {i} di chat-{i % 3}\n" for i in range(60)),
        "tre chat insieme sullo stesso file: nessuna modifica persa", (guai[:2], testo("tanti.txt")[:200]))
    ver(not list(QUI.glob("*.jack-tmp")), "nessun file di passaggio lasciato in giro", list(QUI.glob("*")))

    # ------------------------------------------------------------ l'utente nell'editor
    def ed(azione, **a):
        return chiedi(azione, insieme.editor_di("chat-a"), **a)

    metti("app.js", "let a = 1;\nlet b = 2;\nlet c = 3;\nlet d = 4;\n")
    aperto = ed("grezzo", percorso="app.js")["impronta"]
    base = testo("app.js")
    r = ed("grezzo", percorso="app.js", vista=aperto)
    ver(r.get("uguale") and "b64" not in r, "riaprire un file che non e' cambiato non lo rimanda", r)
    A("modifica", percorso="app.js", vecchio="let d = 4;", nuovo="let d = 40;")
    mio = base.replace("let a = 1;", "let a = 100;")
    r = ed("scrivi", percorso="app.js", contenuto=mio, vista=aperto)
    ver(not r["ok"] and r.get("conflitto") == "cambiato" and r["da"] == "la chat «Sito del bar»" and "= 40" in testo("app.js"),
        "salvare dall'editor non cancella cio' che Jack ha appena cambiato", r)
    r = ed("scrivi", percorso="app.js", contenuto=mio, vista=aperto, base=base)
    ver(r["ok"] and r.get("unito") and testo("app.js") == "let a = 100;\nlet b = 2;\nlet c = 3;\nlet d = 40;\n" == r["testo"],
        "righe diverse: le due modifiche si uniscono da sole", r)
    r = A("scrivi", percorso="app.js", contenuto="via tutto\n")
    ver(not r["ok"] and "l'utente, dall'editor" in r["errore"], "e Jack sa che l'ha cambiato l'utente dall'editor", r)
    aperto, base = r and ed("grezzo", percorso="app.js")["impronta"], testo("app.js")
    A("modifica", percorso="app.js", vecchio="let b = 2;", nuovo="let b = 20;")
    mio = base.replace("let b = 2;", "let b = 200;")
    r = ed("scrivi", percorso="app.js", contenuto=mio, vista=aperto, base=base)
    ver(not r["ok"] and r.get("conflitto") == "cambiato" and "= 20;" in testo("app.js"), "la stessa riga cambiata in due: decide l'utente", r)
    ver(r.get("testo") == testo("app.js") and r.get("impronta") == insieme.impronta(testo("app.js")) and r.get("chat") == "chat-a",
        "e nella finestra puo' scegliere l'altra: ce l'ha gia' davanti", r)
    ver(r.get("scontri") == [{"riga": 2, "mie": "let b = 200;", "altre": "let b = 20;"}], "con le due versioni delle righe", r)
    metti("due.js", testo("app.js"))
    aperto2 = ed("grezzo", percorso="due.js")["impronta"]
    A("modifica", percorso="due.js", vecchio="= 20;", nuovo="= 21;")
    A("modifica", percorso="due.js", vecchio="= 40;", nuovo="= 41;")
    mio2 = testo("app.js").replace("= 20;", "= 200;").replace("= 100;", "= 101;")
    r = ed("scrivi", percorso="due.js", contenuto=mio2, vista=aperto2, base=testo("app.js"), tieni="mie")
    ver(r["ok"] and testo("due.js") == "let a = 101;\nlet b = 200;\nlet c = 3;\nlet d = 41;\n" == r["testo"],
        "«Le tue»: valgono solo per quelle righe, il resto dell'altra chat rimane", (r, testo("due.js")))
    r = ed("scrivi", percorso="app.js", contenuto=mio, vista=aperto, forza=True)
    ver(r["ok"] and "= 200;" in testo("app.js"), "l'utente vuole la sua: si salva la sua", r)
    r = ed("scrivi", percorso="app.js", contenuto="nuovo\n", vista="")
    ver(not r["ok"] and r.get("conflitto") == "esiste", "«Nuovo file» col nome di uno che c'e' non lo cancella", r)
    A("leggi", percorso="app.js")
    A("elimina", percorso="app.js")
    r = ed("scrivi", percorso="app.js", contenuto=mio, vista=insieme.impronta(mio))
    ver(not r["ok"] and r.get("conflitto") == "eliminato" and "«Sito del bar»" in r["errore"], "eliminato mentre era aperto: lo si dice", r)
    ver(ed("scrivi", percorso="app.js", contenuto=mio, vista="x", forza=True)["ok"], "e si puo' salvare lo stesso")

    # ------------------------------------------------------------ annullare
    metti("nota.txt", "zero\nriga\n")
    A("leggi", percorso="nota.txt")
    A("modifica", percorso="nota.txt", vecchio="zero", nuovo="uno")
    A("modifica", percorso="nota.txt", vecchio="uno", nuovo="due")
    ver(A("ripristina", percorso="nota.txt")["ok"] and testo("nota.txt") == "uno\nriga\n", "annulla toglie l'ultima modifica", testo("nota.txt"))
    ver(A("ripristina", percorso="nota.txt")["ok"] and testo("nota.txt") == "zero\nriga\n", "annulla ancora: torna indietro di un'altra", testo("nota.txt"))
    r = A("ripristina", percorso="nota.txt")
    ver(not r["ok"] and "altro da annullare" in r["errore"], "finite le modifiche lo dice", r)
    A("leggi", percorso="nota.txt")
    A("modifica", percorso="nota.txt", vecchio="zero", nuovo="mio")
    B("leggi", percorso="nota.txt")
    B("modifica", percorso="nota.txt", vecchio="riga", nuovo="riga di B")
    r = A("ripristina", percorso="nota.txt")
    ver(not r["ok"] and "«Colori nuovi»" in r["errore"] and testo("nota.txt") == "mio\nriga di B\n",
        "annulla non cancella cio' che un'altra chat ha fatto dopo", r)
    r = A("ripristina", percorso="nota.txt", forza=True)
    ver(r["ok"] and testo("nota.txt") == "zero\nriga\n", "se l'utente e' d'accordo, si torna indietro lo stesso", (r, testo("nota.txt")))
    A("modifica", percorso="nota.txt", vecchio="zero", nuovo="quattro")
    metti("nota.txt", "quattro\nriga\nscritta a mano\n")
    r = A("ripristina", percorso="nota.txt")
    ver(not r["ok"] and "a mano" in testo("nota.txt"), "annulla non cancella cio' che l'utente ha scritto a mano", r)
    A("scrivi", percorso="creato.txt", contenuto="x\n")
    ver(A("ripristina", percorso="creato.txt")["ok"] and not (QUI / "creato.txt").exists(), "annullare una creazione toglie il file")
    A("scrivi", percorso="di_a.txt", contenuto="x\n")
    A("modifica", percorso="di_a.txt", vecchio="x", nuovo="y")
    r = B("ripristina", percorso="di_a.txt")
    ver(not r["ok"] and "ci sta lavorando adesso" in r["errore"], "non si annulla il lavoro di una chat che ci sta lavorando", r)
    vero = ps.ADESSO
    ps.ADESSO = -1
    r = B("ripristina", percorso="di_a.txt")
    ps.ADESSO = vero
    ver(r["ok"] and r.get("di") == "la chat «Sito del bar»" and testo("di_a.txt") == "x\n", "finito il suo lavoro si', e si dice di chi era", r)

    # ------------------------------------------------------------ «Modifiche» della sessione
    # Uno scatto dell'orologio dopo l'ultima cosa fatta: quello di Windows va a passi di 15 millisecondi, e l'annullamento qui
    # sopra finiva nello stesso istante dell'inizio della sessione (22/12, una volta su tante).
    time.sleep(0.05)
    da = time.time()
    metti("comune.txt", "1\n2\n3\n")
    A("leggi", percorso="comune.txt")
    A("modifica", percorso="comune.txt", vecchio="1", nuovo="uno")
    B("scrivi", percorso="solo_b.txt", contenuto="b\n")
    B("modifica", percorso="comune.txt", vecchio="3", nuovo="tre")
    m = {f["percorso"]: f for f in A("modifiche", da=da)["file"]}
    ver(set(m) == {"comune.txt"} and m["comune.txt"].get("anche") == ["la chat «Colori nuovi»"],
        "«Modifiche» mostra solo quelle di questa sessione, e dice se ci ha lavorato anche un'altra", m)
    m = {f["percorso"] for f in chiedi("modifiche", da=da)["file"]}
    ver(m == {"comune.txt", "solo_b.txt"}, "senza sapere la chat (Jack online di prima): tutte, come prima", m)
    r = A("riporta", percorso="comune.txt", da=da)
    ver(not r["ok"] and r.get("conflitto") and testo("comune.txt") == "uno\n2\ntre\n", "«Annulla» si ferma se cancellerebbe anche le altre", r)
    ver(A("differenze", percorso="comune.txt", da=da).get("anche") == ["la chat «Colori nuovi»"], "e il confronto lo dice")
    r = A("riporta", percorso="comune.txt", da=da, forza=True)
    ver(r["ok"] and testo("comune.txt") == "1\n2\n3\n", "se l'utente conferma, torna com'era", r)
    r = B("scrivi", percorso="comune.txt", contenuto="1\n2\ntre\n")
    ver(not r["ok"] and "l'utente, dall'editor" in r["errore"], "l'altra chat sa che l'ha rimesso com'era l'utente", r)
    r = A("scrivi", percorso="comune.txt", contenuto="uno\n2\n3\n")
    ver(not r["ok"] and "l'utente, dall'editor" in r["errore"], "e anche la chat da cui l'ha fatto deve rileggerlo", r)

    # ------------------------------------------------------------ eliminare
    metti("vecchio/a.txt", "a\n")
    metti("vecchio/b.txt", "b\n")
    B("leggi", percorso="vecchio/a.txt")
    B("modifica", percorso="vecchio/a.txt", vecchio="a", nuovo="aa")
    r = A("elimina", percorso="vecchio")
    ver(not r["ok"] and "vecchio/a.txt" in r["errore"] and (QUI / "vecchio/a.txt").exists(),
        "una cartella dove lavora un'altra chat non si elimina a occhi chiusi", r)
    A("elenca", percorso="vecchio")
    ver(A("elimina", percorso="vecchio")["ok"] and not (QUI / "vecchio").exists(), "dopo averla guardata si'")
    m = [f for f in A("modifiche", da=da)["file"] if f["percorso"] == "vecchio"]
    ver(m and m[0]["stato"] == "eliminato" and m[0].get("cartella"), "la cartella eliminata si vede in «Modifiche»", m)
    ver(A("ripristina", percorso="vecchio")["ok"] and testo("vecchio/a.txt") == "aa\n" and testo("vecchio/b.txt") == "b\n",
        "e si puo' rimettere, con dentro tutto")
    metti("tolto.txt", "x\n")
    A("leggi", percorso="tolto.txt")
    B("elimina", percorso="tolto.txt")
    r = A("scrivi", percorso="tolto.txt", contenuto="y\n")
    ver(not r["ok"] and r.get("conflitto") == "eliminato" and "«Colori nuovi»" in r["errore"] and not (QUI / "tolto.txt").exists(),
        "un file eliminato da un'altra chat non torna fuori per sbaglio", r)
    ver(A("scrivi", percorso="tolto.txt", contenuto="y\n")["ok"], "ma se serve davvero, al secondo tentativo si crea")

    # ------------------------------------------------------------ codifica e a capo restano quelli del file
    metti("vecchia.ini", "nome=Città\r\nvalore=1\r\n".encode("cp1252"))
    A("leggi", percorso="vecchia.ini")
    A("modifica", percorso="vecchia.ini", vecchio="valore=1", nuovo="valore=2\naltro=è")
    ver((QUI / "vecchia.ini").read_bytes() == "nome=Città\r\nvalore=2\r\naltro=è\r\n".encode("cp1252"),
        "un file nella codifica di Windows resta com'era", (QUI / "vecchia.ini").read_bytes())
    A("modifica", percorso="vecchia.ini", vecchio="altro=è", nuovo="altro=→")
    ver((QUI / "vecchia.ini").read_bytes().decode("utf-8") == "nome=Città\r\nvalore=2\r\naltro=→\r\n",
        "con un carattere che non ci sta passa a UTF-8, senza rovinare gli altri")
    metti("bom.csv", b"\xef\xbb\xbfa;b\r\n1;2\r\n")
    A("leggi", percorso="bom.csv")
    A("scrivi", percorso="bom.csv", contenuto="a;b\n3;4\n")
    ver((QUI / "bom.csv").read_bytes() == b"\xef\xbb\xbfa;b\r\n3;4\r\n", "il segno iniziale (Excel) e gli a capo restano", (QUI / "bom.csv").read_bytes())
    metti("misto.txt", b"uno\r\ndue\ntre\r\nquattro\n")
    A("modifica", percorso="misto.txt", vecchio="due\ntre", nuovo="DUE\nTRE")
    ver((QUI / "misto.txt").read_bytes() == b"uno\r\nDUE\r\nTRE\r\nquattro\n" or (QUI / "misto.txt").read_bytes() == b"uno\r\nDUE\nTRE\r\nquattro\n",
        "a capo mescolati: si toccano solo le righe del pezzo", (QUI / "misto.txt").read_bytes())
    r = A("modifica", percorso="misto.txt", vecchio="uno", nuovo="UNO")
    ver((QUI / "misto.txt").read_bytes().startswith(b"UNO\r\n") and (QUI / "misto.txt").read_bytes().endswith(b"quattro\n"), "", r)
    prima = len(ps._voci_registro(QUI))
    A("leggi", percorso="misto.txt")
    r = A("scrivi", percorso="misto.txt", contenuto=testo("misto.txt").replace("\r\n", "\n"))
    ver(r["ok"] and len(ps._voci_registro(QUI)) == prima, "riscrivere un file uguale non lo tocca", r)

    # ------------------------------------------------------------ chi altro lavora qui
    altri = A("schema")["altri"]
    ver([x["nome"] for x in altri if x["adesso"]][:1] == ["la chat «Colori nuovi»"] and "solo_b.txt" in altri[0]["file"],
        "Jack sa quali altre chat lavorano nella cartella e su quali file", altri)
    ver(all("Sito del bar" not in x["nome"] and "editor" not in x["nome"] for x in altri), "senza contare se stesso e l'editor", altri)

    # ------------------------------------------------------------ un Jack online di prima (senza la chat)
    metti("prima.txt", "a\n")
    ver(chiedi("scrivi", percorso="prima.txt", contenuto="b\n")["ok"] and testo("prima.txt") == "b\n", "senza la chat funziona come prima")
    ver(chiedi("ripristina", percorso="prima.txt")["ok"] and testo("prima.txt") == "a\n", "anche annullare")

    # ------------------------------------------------------------ unire due modifiche
    base = "\n".join("abcdefgh")
    ver(insieme.unisci(base, base.replace("a", "A"), base.replace("h", "H")) == "A\nb\nc\nd\ne\nf\ng\nH", "unisce due punti lontani")
    ver(insieme.unisci(base, base.replace("a\n", ""), base + "\ni") == "b\nc\nd\ne\nf\ng\nh\ni", "unisce una riga tolta e una aggiunta")
    ver(insieme.unisci(base, base.replace("d", "X"), base.replace("d", "Y")) is None, "la stessa riga: non decide da solo")
    ver(insieme.unisci(base, base.replace("d", "X"), base.replace("e", "Y")) == base.replace("d", "X").replace("e", "Y"), "righe vicine: si tengono tutte e due")
    ver(insieme.unisci(base, base.replace("d", "d\nnuova"), base.replace("e", "Y")) == base.replace("d", "d\nnuova").replace("e", "Y"),
        "una riga aggiunta accanto a una cambiata")
    ver(insieme.unisci(base, base.replace("d", "d\nuna"), base.replace("d", "d\ndue")) is None, "due aggiunte nello stesso punto: quale va prima?")
    ver(insieme.unisci(base, base.replace("d", "d\nuna"), base.replace("d", "d\nuna")) == base.replace("d", "d\nuna"), "la stessa aggiunta non raddoppia")
    mio, loro = base.replace("b", "B").replace("d", "X"), base.replace("d", "Y").replace("g", "G")
    ver(insieme.unisci(base, mio, loro) is None and insieme.unisci(base, mio, loro, "mie") == "a\nB\nc\nX\ne\nf\nG\nh"
        and insieme.unisci(base, mio, loro, "altre") == "a\nB\nc\nY\ne\nf\nG\nh", "chi sceglie decide solo per le righe uguali")
    ver(insieme.scontri(base, mio, loro) == [{"riga": 4, "mie": "X", "altre": "Y"}], "e vede solo quelle", insieme.scontri(base, mio, loro))
    mio, loro = base.replace("c\nd\ne", "tutto"), base.replace("d", "D").replace("e", "E")
    ver(insieme.scontri(base, mio, loro) == [{"riga": 3, "mie": "tutto", "altre": "c\nD\nE"}], "un pezzo grande contro due piccoli", insieme.scontri(base, mio, loro))
    ver(insieme.unisci(base, mio, loro, "altre") == "a\nb\nc\nD\nE\nf\ng\nh", "tenendo le altre", insieme.unisci(base, mio, loro, "altre"))
    ver(insieme.scontri(base, base.replace("d\n", ""), base.replace("d", "D")) == [{"riga": 4, "mie": "", "altre": "D"}], "tolta da una parte, cambiata dall'altra")
    import random
    caso = random.Random(22)
    for _ in range(3000):  # qualunque pasticcio: unire non perde e non inventa righe
        b = [caso.choice("abcde") for _ in range(caso.randint(0, 9))]
        def altra():
            t = list(b)
            for _ in range(caso.randint(0, 3)):
                i = caso.randint(0, len(t))
                t[i:i + caso.randint(0, 2)] = [caso.choice("xyz") for _ in range(caso.randint(0, 2))]
            return t
        m, l = altra(), altra()
        B_, M, L = "\n".join(b), "\n".join(m), "\n".join(l)
        u, i = insieme.unisci(B_, M, L), insieme.unisci(B_, L, M)
        if u != i or insieme.unisci(B_, M, B_) != M or insieme.unisci(B_, B_, L) != L or (u is None) != bool(insieme.scontri(B_, M, L)):
            ver(False, "unire a caso", (b, m, l, u, i))
            break
        mie, sue = insieme.unisci(B_, M, L, "mie"), insieme.unisci(B_, L, M, "altre")
        if mie is None or mie != sue or (u is not None and mie != u):
            ver(False, "scegliere a caso", (b, m, l, mie, sue))
            break
    else:
        ver(True, "3000 pasticci a caso: l'ordine delle due versioni non conta e si sceglie solo dove si scontrano")
    grande = [f"riga {i % 50}" for i in range(9000)]
    inizio = time.time()
    ver(insieme.unisci("\n".join(grande), "\n".join(["mia"] + grande), "\n".join(grande + ["sua"])) == "\n".join(["mia"] + grande + ["sua"])
        and insieme.unisci("\n".join(grande), "\n".join(grande[::-1]), "\n".join(grande + ["sua"])) is not None
        and time.time() - inizio < 3, "un file enorme non fa aspettare", time.time() - inizio)
    ver(insieme.unisci(base, base.replace("d", "X"), base.replace("d", "X")) == base.replace("d", "X"), "la stessa modifica fatta due volte")
finally:
    shutil.rmtree(PROVA, ignore_errors=True)

print("TUTTO A POSTO" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
