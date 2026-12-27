"""Jack Code, le sezioni File e Modifiche: la parte che gira sul PC (app/pc_strumenti.py), su una cartella finta. La pagina la prova
test_pannello_file.py."""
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
finally:
    shutil.rmtree(PROVA, ignore_errors=True)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
