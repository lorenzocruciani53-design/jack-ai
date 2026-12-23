"""Meno scritture a ogni messaggio e niente coda nelle ondate di iscrizioni (22/12/2026).

- crediti.avvisi() riscrive la riga solo se cambia un avviso: la batteria che si ricarica col tempo si ricalcola
  uguale alla lettura dopo, e prima ogni risposta riscriveva la riga intera.
- La prova gratuita una volta per casella email: una riga per casella (prima una riga sola con una serratura
  sola, letta e riscritta intera a ogni iscrizione). Le impronte salvate prima valgono ancora.
"""
import os
import pathlib
import sys
import threading
import time

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")

from app import crediti, piani, preferenze  # noqa: E402

FALLITI = []


def ver(cond, nome, dettaglio=""):
    print(("OK   " if cond else "FAIL ") + nome + (f" ({dettaglio})" if not cond and dettaglio else ""))
    if not cond:
        FALLITI.append(nome)


class Contatore(preferenze._BackendMemoria):
    def __init__(self):
        super().__init__()
        self.scritture: list[str] = []

    def scrivi(self, username, dati):
        self.scritture.append(username)
        super().scrivi(username, dati)


archivio = Contatore()
preferenze._backend = archivio
piani._piano_proprio = lambda u: "plus"
piani._senza_limiti = lambda u: False
crediti._piano = lambda u: "plus"

# ---------------------------------------------------------------- avvisi: niente scritture inutili
crediti.prenota_messaggio("anna")
prima = len(archivio.scritture)
for _ in range(5):
    crediti.avvisi("anna")
ver(len(archivio.scritture) == prima, "avvisi senza niente da dire: nessuna scrittura",
    archivio.scritture[prima:])
s0 = dict(archivio.leggi("anna")["_crediti"])

# Le sei ore ripartono anche senza salvare: la lettura dopo le ricalcola uguali.
vero_ora = crediti._ora
crediti._ora = lambda: vero_ora() + 6 * 3600 + 1
s1 = crediti._stato(archivio.leggi("anna"), "plus")
ver(s1["batteria_usata"] == 0 < float(s0["batteria_usata"]), "le sei ore ripartono da zero anche senza salvare niente")
crediti._ora = vero_ora

# Un avviso vero si salva (e una volta sola).
regola = crediti.CREDITI["plus"]


def pieno(d):
    s = crediti._stato(d, "plus")
    s["settimana_usati"] = int(regola["settimana"] * 0.92)
    d["_crediti"] = s


preferenze.aggiorna_interni("anna", pieno)
prima = len(archivio.scritture)
detti = crediti.avvisi("anna")
ver(any("90%" in x["testo"] for x in detti), "al 90% della settimana arriva l'avviso", detti)
ver(len(archivio.scritture) == prima + 1, "l'avviso nuovo si salva", archivio.scritture[prima:])
ver(not any("90%" in x["testo"] for x in crediti.avvisi("anna")), "l'avviso non si ripete")

# Gli avvisi dei pagamenti da dire una volta sola si tolgono (scrittura necessaria).
preferenze.aggiorna_interni("anna", lambda d: d.__setitem__(crediti._DA_DIRE, [{"tipo": "crediti", "testo": "x"}]))
ver([x["testo"] for x in crediti.avvisi("anna")] == ["x"], "l'avviso di pagamento si dice")
ver(crediti._DA_DIRE not in archivio.leggi("anna"), "e poi si toglie")

# ---------------------------------------------------------------- prova una volta per casella email
EMAIL = {"bea": "Bea.Rossi+1@gmail.com", "bea2": "bearossi@gmail.com", "carlo": "carlo@example.com",
         "dino": "dino@example.com", "dino2": "dino@example.com"}
piani._profilo = lambda u: {"email": EMAIL.get(u, f"{u}@example.com")}

ver(piani._prova_gia_usata("bea") is False, "prima volta: la prova c'e'")
ver(piani._prova_gia_usata("bea") is False, "stessa persona di nuovo: sempre sua")
ver(piani._prova_gia_usata("bea2") is True, "stessa casella con un altro account: gia' usata")
ver(not any(u == piani._PROVE_USATE for u in archivio.scritture), "non si scrive piu' nella riga comune")
righe = [u for u in archivio._dati if u.startswith(piani._PROVA_EMAIL)]
ver(len(righe) == 1, "una riga per casella", righe)
ver("bea" not in "".join(righe) and "gmail" not in "".join(righe), "nella riga solo l'impronta, non l'email")

# Le impronte salvate col sistema di prima valgono ancora.
archivio._dati[piani._PROVE_USATE] = {"impronte": {piani._impronta_email("dino@example.com"): "dino"}}
piani._impronte_di_prima = None
ver(piani._prova_gia_usata("dino2") is True, "impronta di prima, altro account: gia' usata")
ver(piani._prova_gia_usata("dino") is False, "impronta di prima, stesso account: sua")

# Ondata: 200 iscrizioni insieme non si aspettano a vicenda (ognuna ha la sua serratura).
vero_leggi = archivio.leggi


def leggi_lento(u):
    if u.startswith(piani._PROVA_EMAIL):
        time.sleep(0.02)  # come un viaggio al database
    return vero_leggi(u)


archivio.leggi = leggi_lento
esiti = {}
fili = [threading.Thread(target=lambda i=i: esiti.__setitem__(i, piani._prova_gia_usata(f"nuovo{i}"))) for i in range(200)]
t0 = time.monotonic()
for f in fili:
    f.start()
for f in fili:
    f.join()
durata = time.monotonic() - t0
archivio.leggi = vero_leggi
ver(all(v is False for v in esiti.values()) and len(esiti) == 200, "200 iscritti nuovi: tutti con la prova")
ver(durata < 2.0, "200 iscrizioni insieme non fanno la fila", f"{durata:.2f} s (in fila sarebbero 4 s)")

# Due account con la stessa casella nello stesso istante: la prova va a uno solo.
EMAIL.update({f"gemello{i}": "gemelli@example.com" for i in range(20)})
esiti = {}
fili = [threading.Thread(target=lambda i=i: esiti.__setitem__(i, piani._prova_gia_usata(f"gemello{i}"))) for i in range(20)]
for f in fili:
    f.start()
for f in fili:
    f.join()
ver(sum(1 for v in esiti.values() if v is False) == 1, "stessa casella insieme: la prova va a uno solo", esiti)

print()
print("FALLITI:", FALLITI if FALLITI else "nessuno")
sys.exit(1 if FALLITI else 0)
