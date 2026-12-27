"""Quello che un comando scrive arriva a Jack con le sue lettere, e un comando scritto per PowerShell parte (26/12/2026). Prima su Windows «dir» dava «perch\ufffd pi\ufffd.txt», e Jack poi
cercava un file che non c'e'; e «Get-ChildItem» scritto da solo non partiva. Lanciare: python tests/test_uscita_comandi.py"""
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.pop("NODEFAULTCURRENTDIRECTORYINEXEPATH", None)   # chi lancia le prove puo' averla gia' accesa
for k in ("SUPABASE_URL", "SUPABASE_KEY"):
    os.environ[k] = ""
from app import pc_strumenti as S  # noqa: E402

rotti = 0


def ver(c, nome, extra=""):
    global rotti
    rotti += not c
    print("OK  " if c else "FAIL", nome, "" if c else extra)


vere = S._lettere_vecchie
FRASE = "perché più è così, città già"
for tabelle, frasi in {(850, 1252): (FRASE, "PERCHÉ PIÙ È COSÌ", "Café Zürich, año 2026", "è già ora"), (866, 1251): ("Привет, мир", "ДОКУМЕНТЫ и файлы"), (737, 1253): ("Καλημέρα κόσμε",),
                       (437, 1252): ("è così già", "città già", "La società è già lì, perché no", "Zürich, año 2026"), (852, 1250): ("Dzień dobry",), (857, 1254): ("Günaydın dünya",)}.items():
    S._lettere_vecchie = lambda t=tabelle: t
    for f in frasi:
        for n in tabelle:
            try:
                scritta = f.encode(f"cp{n}")
            except UnicodeEncodeError:
                continue
            ver(S._in_chiaro(b"riga uno\r\n" + scritta + b"\r\nfine") == f"riga uno\r\n{f}\r\nfine", f"cp{n}: «{f}» si legge", S._in_chiaro(scritta))
S._lettere_vecchie = lambda: (932, 932)
ver(S._in_chiaro("書類フォルダー".encode("cp932")) == "書類フォルダー", "giapponese")
S._lettere_vecchie = lambda: (850, 1252)
ver(S._in_chiaro(FRASE.encode()) == FRASE and S._in_chiaro(FRASE.encode() + b"\n" + FRASE.encode("cp850")) == FRASE + "\n" + FRASE, "UTF-8 resta com'e', anche insieme a una riga vecchia")
ver(S._in_chiaro(b"") == "" and S._in_chiaro(None) == "", "niente resta niente")
S._lettere_vecchie = lambda: ()
ver(S._in_chiaro(b"citt\x85") == "citt\ufffd", "dove le lettere vecchie non ci sono, come prima")
S._lettere_vecchie = lambda: (850, 1252)
t = time.perf_counter()
S._in_chiaro(b"citt\x85 " * 4_000_000)
S._in_chiaro(b"citt\x85\n" * 4_000_000)
ver(time.perf_counter() - t < 2, "un'uscita enorme non ferma il computer", time.perf_counter() - t)
for scritta, tabella in ((FRASE + " €\r\n完了 🙂 fine", "utf-8"), (FRASE + "\r\nPERCHÉ PIÙ È COSÌ\r\nciao", "cp850"), (FRASE + "\r\nciao", "cp1252")):
    for passo in (1, 2, 3, 5, 7, 1000):   # man mano, a pezzi: anche una lettera spezzata a meta'
        mano, dati = S.ManMano(), scritta.encode(tabella)
        letto = "".join(mano.decode(dati[i:i + passo]) for i in range(0, len(dati), passo)) + mano.decode(b"", True)
        ver(letto == scritta or tabella != "utf-8" and passo < 1000 and len(letto) == len(scritta), f"man mano, {tabella} a pezzi di {passo}", letto)   # di una lettera vecchia sola non si sa la tabella
mano = S.ManMano()
ver(mano.decode(b"Continuare? ") == "Continuare? " and mano.decode("perché".encode()[:-1]) == "perch" and mano.decode("perché".encode()[-1:]) == "é", "una domanda si vede subito, e la lettera a meta' aspetta")
S._lettere_vecchie = vere

# Il PATH su Mac e Linux: in coda le cartelle che ci sono e che mancavano, cosi' «python» e «git» restano quelli di prima.
ver(S._percorsi("/usr/bin:/bin", "/Users/verdolini", lambda c: c != "/usr/local/bin") == "/usr/bin:/bin:/opt/homebrew/bin:/Users/verdolini/.local/bin", "Mac: «node» di Homebrew si trova")
ver(S._percorsi("/usr/local/bin:/usr/bin", "/home/verdolini", lambda c: c != "/opt/homebrew/bin") == "/usr/local/bin:/usr/bin:/home/verdolini/.local/bin", "quello che c'e' gia' resta dov'era, una volta sola")
ver(S._percorsi("", "/home/verdolini", lambda c: False) == "/usr/bin:/bin:/usr/sbin:/sbin", "senza PATH i programmi del sistema ci sono lo stesso")

nt = os.name
for testo, voluto in {"Get-ChildItem": True, "Get-Process | sort CPU": True, "(Get-Date).Year": True, "$x = 3; $x + 1": True, "[Math]::Round(2.5)": True, "Remove-Item nota.txt": True, "dir": False, "git status": False,
                      "start-storybook -p 6006": False, "npm run build": False, "Get-Cose.exe": False, "powershell -Command \"Get-Date\"": False, "echo Get-Date": False, "": False}.items():
    ver(bool(S._PER_POWERSHELL.match(testo)) == voluto, f"«{testo}» {'e' if voluto else 'non e'}' per PowerShell")

if nt == "nt":
    with tempfile.TemporaryDirectory(prefix="prova_uscita_") as dove:
        d = Path(dove).resolve()
        (d / "perché più è così.txt").write_text("ciao", encoding="utf-8")
        (d / "hostname.bat").write_text("@echo FINTO", encoding="ascii")
        (d / "vecchia.txt").write_bytes("città già\r\n".encode("cp1252"))
        ver("perché più è così.txt" in S.comando(d, "dir /b"), "i nomi con gli accenti dalla cartella vera", S.comando(d, "dir /b"))
        ver("città già" in S.comando(d, "type vecchia.txt"), "un file di anni fa")
        ver("perché più è così.txt" in S.comando(d, "Get-ChildItem | Select-Object -ExpandProperty Name"), "un comando per PowerShell scritto da solo parte", S.comando(d, "Get-ChildItem"))
        r = S.comando(d, "Get-Content non_c_e.txt")
        ver("Codice di uscita 1" in r and "non_c_e.txt" in r and "CLIXML" not in r, "e se non riesce si legge perche'", r[:400])
        ver("«x»" in S.comando(d, "Write-Output '«x» \"virgolette\"'") and '"virgolette"' in S.comando(d, "Write-Output 'una \"virgolette\"'"), "virgolette e accenti arrivano interi")
        r = S.comando(d, "hostname")
        ver("FINTO" not in r and "Codice di uscita 0" in r, "un comando che guarda parte dal computer, non da un file della cartella con lo stesso nome", r)
        ver("FINTO" in S.comando(d, "hostname.bat"), "quel file, chiamato col suo nome, parte ancora")
ver("si usa dir" in S._come_si_dice_qui("ls -la", '"ls" non è riconosciuto come comando interno') if nt == "nt" else S._come_si_dice_qui("ls", '"ls"') == "", "«ls» su Windows: detto quello giusto")
ver(S._come_si_dice_qui("dir /x", "\"dir\" errore") == "" and S._come_si_dice_qui("", "") == "", "e per gli altri niente")
print("\nTUTTO OK" if not rotti else f"\nNON VA: {rotti}")
sys.exit(bool(rotti))
