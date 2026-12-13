"""Codice del PC, conferme e comandi rapidi. Uso: PYTHONPATH=. python tests/test_collegamento.py"""
import os
import tempfile

os.environ.update(SECRET_KEY="prova-" * 8, DATI_LOCALI="1", DATI_LOCALI_DIR=tempfile.mkdtemp(), SUPABASE_URL="", SUPABASE_KEY="")

from app import collegamento_pc, comandi_rapidi, pc, users  # noqa: E402

ok = 0


def controlla(nome, condizione):
    global ok
    assert condizione, nome
    ok += 1


users.semina_sviluppatore("lorenzo.prova", users._hash_password("Password-di-prova-1"))
codice = collegamento_pc.nuovo_codice("lorenzo.prova")
controlla("codice valido", collegamento_pc.utente_da_codice(codice) == "lorenzo.prova")
controlla("stesso codice dopo riavvio", collegamento_pc.nuovo_codice("lorenzo.prova") == codice)
controlla("firma falsa", collegamento_pc.utente_da_codice(codice[:-1] + ("0" if codice[-1] != "0" else "1")) is None)
for brutto in ("", "jack-vecchio", "jack2..", "jack2.@@.x"):
    controlla("codice rifiutato " + brutto, collegamento_pc.utente_da_codice(brutto) is None)

r = comandi_rapidi.riconosci
controlla("luminosita", r("Imposta la luminosità del computer a 0.") == ("pc_imposta", {"cosa": "luminosita", "valore": 0}))
controlla("volume", r("jack metti il volume al 30% per favore") == ("pc_imposta", {"cosa": "volume", "valore": 30}))
controlla("apri", r("apri la calcolatrice") == ("pc_avvia_programma", {"nome": "calcolatrice"}))
for lungo in ("come si imposta la luminosità a 0?", "apri la calcolatrice e calcola 2+2", "metti la luminosità a 300",
              "non mettere il volume a 100", "apri il file di mia sorella"):
    controlla("non rapido: " + lungo, r(lungo) is None)

q = pc.richiede_conferma
cmd = "pc_esegui_comando"
controlla("lettura senza conferma", not q(cmd, "rischiose", {"comando": "Get-Process | Sort-Object CPU"}))
controlla("git status", not q(cmd, "rischiose", {"comando": "git status"}))
for c in ("Get-ChildItem; Remove-Item x", "dir | Remove-Item", "Get-Content (rm x)", "ls > a.txt", "npm install"):
    controlla("chiede: " + c, q(cmd, "rischiose", {"comando": c}))
controlla("approvato vale", not q(cmd, "rischiose", {"comando": "npm install"}, True))
controlla("cancellare chiede sempre", q(cmd, "rischiose", {"comando": "Remove-Item a.txt"}, True))
controlla("invio chiede sempre", q("pc_scrivi_testo", "rischiose", {"testo": "ciao", "invio": True}, True))
controlla("programma subito", not q("pc_avvia_programma", "rischiose", {"nome": "Word"}))
controlla("imposta subito", not q("pc_imposta", "rischiose", {"cosa": "volume", "valore": 1}))
controlla("sempre", q("pc_imposta", "sempre", {}))
print(f"{ok} controlli OK")

# --- giro completo: un solo "Consenti" per richiesta, ordini semplici senza modello ---
import asyncio  # noqa: E402
import json  # noqa: E402

from app import ai_router  # noqa: E402

eseguiti = []
pc.esegui = lambda nome, a, cartelle: (eseguiti.append(nome) or ("Fatto.", f"riga {nome}"))
pc.pre_controllo = lambda *a: None


def chiama(n, **a):
    return {"id": f"c{n}", "type": "function", "function": {"name": "pc_esegui_comando", "arguments": json.dumps(a)}}


copione = [
    {"content": "Installo le librerie.", "tool_calls": [chiama(1, comando="npm install")]},
    {"content": None, "tool_calls": [chiama(2, comando="npm test")]},
    {"content": None, "tool_calls": [chiama(3, comando="Remove-Item a.txt")]},
    {"content": "Finito."},
]


async def finto(messages, model, tools):
    return {"choices": [{"message": copione.pop(0)}]}


async def giro():
    ai_router._chiama_con_riserve = finto
    argomenti = dict(username="lorenzo.prova", e_sviluppatore=True, pc_attivo=True)
    import inspect
    firma = inspect.signature(ai_router.chat_completion).parameters
    argomenti = {k: v for k, v in argomenti.items() if k in firma}
    rapido = await ai_router.chat_completion([], "apri la calcolatrice", **argomenti)
    controlla("rapido senza modello", eseguiti == ["pc_avvia_programma"] and len(copione) == 4 and rapido["reply"].startswith("Fatto"))
    eseguiti.clear()
    r = await ai_router.chat_completion([], "sistema il progetto", **argomenti)
    controlla("in automatico va da solo, si ferma solo per cancellare",
              eseguiti == ["pc_esegui_comando"] * 2 and r["pausa_pc"]["argomenti"]["comando"] == "Remove-Item a.txt")
    r = await ai_router.riprendi_pc(r["stato"], True)
    controlla("finito", r["reply"].startswith("Finito") and "Installo le librerie." in r["passi"])


asyncio.run(giro())
print(f"{ok} controlli OK in tutto")

# --- la richiesta di consenso si legge in italiano; il tecnico sta a parte ---
a = {"comando": "Get-ChildItem | Where-Object {$_.Length}", "spiegazione": "Trovare i file più grandi."}
controlla("frase semplice", pc.descrivi_azione("pc_esegui_comando", a) == "Eseguire un comando per trovare i file più grandi")
controlla("comando nei dettagli", pc.dettagli_azione("pc_esegui_comando", a) == a["comando"])
controlla("file senza percorso", pc.descrivi_azione("pc_modifica_file", {"percorso": r"C:\x\y\note.txt"}).startswith("Modificare il file «note.txt»"))
print(f"{ok} controlli OK con le descrizioni")

# --- segreti, file, spegnimento (file veri in una cartella di prova) ---
import importlib  # noqa: E402
from pathlib import Path  # noqa: E402

from app import segreti  # noqa: E402

importlib.reload(pc)  # toglie le finzioni messe sopra
prova = tempfile.TemporaryDirectory(dir=Path.home(), prefix="jack-prova-")
base = Path(prova.name).resolve()
C = [base]
CHIAVE = "gsk_" + "a1B2" * 8
(base / ".env").write_text(f"ADMIN_PASSWORD=ciao-mondo-99\nGROQ_API_KEY={CHIAVE}\nSITO=jack\n", encoding="utf-8")
letto, _ = pc.esegui("pc_leggi_file", {"percorso": str(base / ".env")}, C)
controlla("il .env si apre", "GROQ_API_KEY=[[SEGRETO_" in letto)
controlla("i valori non escono", CHIAVE not in letto and "ciao-mondo-99" not in letto)
segno = segreti.SEGNAPOSTO.findall(letto.split("GROQ_API_KEY=")[1])[0]
esito, _ = pc.esegui("pc_scrivi_file", {"percorso": str(base / "nuovo.env"), "contenuto": f"K={segno}\n"}, C)
controlla("copia la chiave senza leggerla", (base / "nuovo.env").read_text(encoding="utf-8") == f"K={CHIAVE}\n" and CHIAVE not in esito)
esito, _ = pc.esegui("pc_modifica_file", {"percorso": str(base / ".env"), "cerca": "SITO=jack", "sostituisci": "SITO=jack2"}, C)
controlla("modifica senza mostrare", "ciao-mondo-99" not in esito and "SITO=jack2" in (base / ".env").read_text(encoding="utf-8"))
esito, _ = pc.esegui("pc_scrivi_file", {"percorso": str(base / "x.txt"), "contenuto": "[[SEGRETO_deadbeef]]"}, C)
controlla("segnaposto sconosciuto non si scrive", esito.startswith("ERRORE") and not (base / "x.txt").exists())
esito, _ = pc.esegui("pc_esegui_comando", {"comando": f"echo {segno}"}, C)
controlla("mai nei comandi", esito.startswith("ERRORE"))
esito, _ = pc.esegui("pc_esegui_comando", {"comando": "Get-Content .env", "cartella": str(base)}, C)
controlla("nemmeno dal terminale", CHIAVE not in esito and "ciao-mondo-99" not in esito and "SEGRETO" in esito)
controlla("codice normale intatto", segreti.maschera('key = item.id\nif x == 1: pass') == 'key = item.id\nif x == 1: pass')

g = lambda **a: pc.esegui("pc_gestisci_file", a, C)[0]
g(operazione="copia", percorso=str(base / "nuovo.env"), destinazione=str(base / "sub" / "copia.env"))
controlla("copia", (base / "sub" / "copia.env").exists())
controlla("non sovrascrive", g(operazione="copia", percorso=str(base / "nuovo.env"), destinazione=str(base / "sub" / "copia.env")).startswith("ERRORE"))
g(operazione="rinomina", percorso=str(base / "sub" / "copia.env"), destinazione="altro.env")
controlla("rinomina", (base / "sub" / "altro.env").exists())
g(operazione="cestino", percorso=str(base / "sub" / "altro.env"))
controlla("cestino", not (base / "sub" / "altro.env").exists())
controlla("tutto il PC se non scegli", Path("C:\\") in pc.cartelle_effettive([]) or os.name != "nt")

controlla("spegnere chiede anche con 'mai'", q("pc_alimentazione", "mai", {"azione": "spegni"}))
controlla("bloccare no", not q("pc_alimentazione", "rischiose", {"azione": "blocca"}))
controlla("amministratore chiede sempre", q(cmd, "mai", {"comando": "dir", "amministratore": True}))
controlla("scrivere un segreto chiede", q("pc_scrivi_file", "rischiose", {"contenuto": segno}, True))
controlla("cestino chiede", q("pc_gestisci_file", "rischiose", {"operazione": "cestino"}, True))
from app import pc_avanzato as av  # noqa: E402

for buono in ("Get-Process | Format-List", "Get-Service | Format-Table -AutoSize", 'tasklist /FO LIST'):
    controlla("non e' una formattazione: " + buono, av.controlla_comando(buono) is None)
for cattivo in ("format c:", "format.com d: /q", "Format-Volume -DriveLetter D"):
    controlla("formattazione bloccata: " + cattivo, av.controlla_comando(cattivo) is not None)
controlla("codice che guarda i processi", not pc.azione_delicata("pc_esegui_codice", {"codice": "import subprocess; subprocess.run(['tasklist'])"}))
controlla("codice che cancella", pc.azione_delicata("pc_esegui_codice", {"codice": "import os; os.remove('a')"}))
controlla("reg query libero", not pc.azione_delicata(cmd, {"comando": "reg query HKCU"}))
print(f"{ok} controlli OK con i file")
