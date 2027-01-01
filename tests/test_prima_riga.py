"""Il comando che si ferma alla prima riga con quel codice (app/prima_riga.py). Programmi e nomi inventati."""
import json
import os
import sys
from pathlib import Path

os.environ.update({k: "" for k in ("SUPABASE_URL", "SUPABASE_KEY", "OPENROUTER_API_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "GOOGLE_API_KEY")}, SECRET_KEY="t")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import prima_riga as P  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print(("OK   " if ok else "FAIL ") + nome + ("" if ok else f"   -> {str(extra)[:900]}"))


PRIMA = '''import sys

import archivio


def presta(codice, cliente, dal):
    noleggi = archivio.leggi("noleggi.csv")
    noleggi.append({"codice": codice, "cliente": cliente, "dal": dal, "al": ""})
    archivio.scrivi("noleggi.csv", noleggi)


COMANDI = {"presta": presta}
'''
RIENTRO = '''def rientro(codice, al):
    noleggi = archivio.leggi("noleggi.csv")
    for n in noleggi:
        if n["codice"] == codice:
            if n["al"] != "":
                print(f"{codice} e' gia' rientrato il {n['al']}.")
                return
            n["al"] = al
            archivio.scrivi("noleggi.csv", noleggi)
            return
    print("non esiste")
'''


def stato(nuovo, prima=PRIMA, come="modifica_file", esito="Modificato noleggio.py (ora 75 righe, 1 sostituzioni).", percorso="noleggio.py"):
    numerato = f"{percorso} ({prima.count(chr(10))} righe; i numeri a sinistra NON fanno parte del file):\n" + "\n".join(f"{i:5}| {r}" for i, r in enumerate(prima.splitlines(), 1))
    chiama = lambda i, nome, a: {"role": "assistant", "tool_calls": [{"id": i, "function": {"name": nome, "arguments": json.dumps(a)}}]}  # noqa: E731
    return {"messages": [{"role": "user", "content": "aggiungi il rientro"}, chiama("1", "leggi_file", {"percorso": percorso}), {"role": "tool", "tool_call_id": "1", "content": numerato},
                         chiama("2", come, {"percorso": percorso, **({"vecchio": "x", "nuovo": nuovo} if come.startswith("modifica") else {"contenuto": nuovo})}), {"role": "tool", "tool_call_id": "2", "content": esito}]}


s = stato(RIENTRO)
nota = P.manca(s)
ver("«rientro»" in nota and "«presta»" in nota and "«al»" in nota and "«codice»" in nota, "si ferma alla prima riga, e «presta» ne aggiunge una ogni volta", nota)
ver(P.manca(s) == "", "si dice una volta sola")
ver(P.manca(stato(PRIMA + "\n\n" + RIENTRO, come="scrivi_file")) != "", "anche col file riscritto tutto")
ver(P.manca(stato('COMANDI = {"presta": presta,\n\n\n' + RIENTRO)) != "", "anche in un pezzo che da solo non si legge")
SIMILI = {"con get": RIENTRO.replace('n["al"] != ""', 'n.get("al")'), "con «if n[al]:»": RIENTRO.replace('n["al"] != ""', 'n["al"]'), "con strip": RIENTRO.replace('n["al"] != ""', 'n["al"].strip()'), "al contrario": RIENTRO.replace('n["codice"] == codice', 'codice == n["codice"]'),
          "con next": 'def rientro(codice, al):\n    righe = archivio.leggi("noleggi.csv")\n    suo = next((r for r in righe if r["codice"] == codice), None)\n    if suo["al"]:\n        print("gia rientrato")\n        return\n    suo["al"] = al\n',
          "trovato e break": 'def rientro(codice, al):\n    suo = None\n    for r in archivio.leggi("noleggi.csv"):\n        if r["codice"] == codice:\n            suo = r\n            break\n    if suo["al"] is not None:\n        sys.exit("gia rientrato")\n    suo["al"] = al\n'}
for nome, codice in SIMILI.items():
    ver(P.manca(stato(codice)) != "", f"lo stesso {nome}")
ver(P.manca(stato(RIENTRO, prima=PRIMA.replace('noleggi.append({"codice": codice, "cliente": cliente, "dal": dal, "al": ""})', 'riga = {"codice": codice, "cliente": cliente, "dal": dal, "al": ""}\n    noleggi.append(riga)'))) != "", "la riga fatta prima e aggiunta dopo")
GIUSTI = {"cerca quella aperta": RIENTRO.replace('if n["codice"] == codice:', 'if n["codice"] == codice and n["al"] == "":').replace('            if n["al"] != "":\n                print(f"{codice} e\' gia\' rientrato il {n[\'al\']}.")\n                return\n', ""),
          "salta quelle chiuse": RIENTRO.replace('                print(f"{codice} e\' gia\' rientrato il {n[\'al\']}.")\n                return\n', "                continue\n"),
          "parte dal fondo con next e le aperte": 'def rientro(codice, al):\n    suo = next((r for r in archivio.leggi("noleggi.csv") if r["codice"] == codice and not r["al"]), None)\n    if not suo:\n        return\n    suo["al"] = al\n',
          "guarda un altro campo": RIENTRO.replace('n["al"] != ""', 'n["cliente"] == ""'),
          "l'ultima che trova": 'def rientro(codice, al):\n    for r in archivio.leggi("noleggi.csv"):\n        if r["codice"] == codice:\n            suo = r\n    if suo["al"]:\n        return\n    suo["al"] = al\n',
          "una funzione qualunque": "def stima(tipo, giorni):\n    print(tipo, giorni)\n"}
for nome, codice in GIUSTI.items():
    ver(P.manca(stato(codice)) == "", f"{nome}: va bene", P.manca(stato(codice)))
ver(P.manca(stato(RIENTRO, prima=PRIMA.replace('"al": ""', '"al": al'))) == "" and P.manca(stato(RIENTRO, prima="def elenco():\n    print(1)\n")) == "", "se nessuno aggiunge righe ancora aperte, il codice è uno solo")
ver(P.manca(stato(RIENTRO, esito="Errore: il pezzo da cambiare non c'e'.")) == "", "se non l'ha scritto davvero no")
ver(P.manca(stato(RIENTRO, percorso="noleggio.js")) == "", "un altro linguaggio no")
# la funzione nuova che nessuno chiama
SOLA = "def sconto(codice):\n    print(codice, 10)\n"
DUE = PRIMA.replace('COMANDI = {"presta": presta}', 'def elenco():\n    print(1)\n\n\nCOMANDI = {"presta": presta, "elenco": elenco}\n\nif __name__ == "__main__":\n    COMANDI[sys.argv[1]](*sys.argv[2:])')
s = stato(SOLA, prima=DUE)
nota = P.manca(s)
ver("«sconto»" in nota and "«COMANDI»" in nota and P.manca(s) == "", "la funzione c'è, e nell'elenco dei comandi no: si dice, una volta", nota)
for nome, nuovo in {"l'ha messa nell'elenco": SOLA + '\n\nCOMANDI = {"presta": presta, "elenco": elenco, "sconto": sconto}\n', "la chiama un'altra funzione": SOLA + "\n\ndef elenco():\n    sconto(1)\n", "è una di servizio": SOLA.replace("sconto", "_sconto"), "è una prova": SOLA.replace("sconto", "test_sconto")}.items():
    ver(P.manca(stato(nuovo, prima=DUE)) == "", f"{nome}: va bene", P.manca(stato(nuovo, prima=DUE)))
ver(P.manca(stato(SOLA, prima="def a():\n    print(1)\n\n\na()\n")) == "", "un programma senza elenco dei comandi: non si sa, si sta zitti")
due_passi = stato(SOLA, prima=DUE)
due_passi["messages"] += [{"role": "assistant", "tool_calls": [{"id": "3", "function": {"name": "modifica_file", "arguments": json.dumps({"percorso": "noleggio.py", "vecchio": "x", "nuovo": '"elenco": elenco, "sconto": sconto}'})}}]}, {"role": "tool", "tool_call_id": "3", "content": "Modificato noleggio.py (ora 80 righe)."}]
ver(P.manca(due_passi) == "", "messa nell'elenco con un secondo cambiamento: va bene", P.manca(due_passi))
for strano in ({}, {"messages": None}, {"messages": [{"role": "assistant", "tool_calls": [{"id": None, "function": None}]}]}, {"messages": [{"role": "assistant", "tool_calls": [{"id": "1", "function": {"name": "scrivi_file", "arguments": "[1]"}}]}, {"role": "tool", "tool_call_id": "1", "content": None}]},
               stato("def " * 9000), stato("def f(:\n" * 2000), stato("(" * 5000 + "def x(): pass")):
    ver(P.manca(strano) == "", f"regge {str(strano)[:40]}")
print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
