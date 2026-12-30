"""Meno scritture a ogni messaggio e niente coda nelle ondate di iscrizioni (22/12/2026).

- crediti.avvisi() riscrive la riga solo se cambia un avviso: la batteria che si ricarica col tempo si ricalcola
  uguale alla lettura dopo, e prima ogni risposta riscriveva la riga intera.
- Un account nuovo ha Gratis e non scrive niente: le prove gratuite, che segnavano ogni casella, sono state tolte.
"""
import os
import pathlib
import sys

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
proprio_vero = piani._piano_proprio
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

# ---------------------------------------------------------------- un'iscrizione non scrive niente per le prove gratis (tolte)
prima = len(archivio.scritture)
piani._piano_proprio = proprio_vero
ver(piani.piano_di("bea") == "gratis" and len(archivio.scritture) == prima, "chi e' nuovo ha Gratis, senza nessuna scrittura", archivio.scritture[prima:])

print()
print("FALLITI:", FALLITI if FALLITI else "nessuno")
sys.exit(1 if FALLITI else 0)
