"""Jack Code, le sezioni File e Modifiche: la parte che gira sul PC (app/pc_strumenti.py), su una cartella finta. La pagina la prova
test_pannello_file.py."""
import base64
import json
import os
import pathlib
import shutil
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
PROVA = pathlib.Path(tempfile.mkdtemp(prefix="jack_file_pc_")).resolve()
os.environ["JACK_PC_DATI"] = str(PROVA / "dati")
QUI = PROVA / "progetto"
QUI.mkdir()

from app import pc_strumenti as ps  # noqa: E402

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
