"""Memoria di pochi secondi davanti a Supabase: meno viaggi in rete, mai un dato vecchio scritto da qui."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import cache_breve
from app.cache_breve import Cache

conti = {"ok": 0, "fail": 0}


def ver(cond, nome):
    conti["ok" if cond else "fail"] += 1
    print(("OK  " if cond else "FAIL") + " " + nome)


class Finto:
    def __init__(self):
        self.righe = {"anna": {"nome": "Anna", "lista": [1]}}
        self.letture = 0

    def ottieni_utente(self, u):
        self.letture += 1
        r = self.righe.get(u)
        return dict(r, lista=list(r["lista"])) if r else None

    def aggiorna(self, u, campi):
        self.righe[u].update(campi)
        return True


f = Finto()
c = Cache(f, {"ottieni_utente"})
for _ in range(10):
    c.ottieni_utente("anna")
ver(f.letture == 1, "dieci letture, un solo viaggio")
copia = c.ottieni_utente("anna")
copia["lista"].append(99)
ver(c.ottieni_utente("anna")["lista"] == [1], "chi modifica il risultato non sporca la memoria")
ver(c.aggiorna("anna", {"nome": "Annina"}) is True and c.ottieni_utente("anna")["nome"] == "Annina", "dopo una scrittura si rilegge il dato nuovo")
ver(c.ottieni_utente("bea") is None and c.ottieni_utente("bea") is None, "anche «non c'e'» resta in memoria")
letture = f.letture
cache_breve.SECONDI = 0
c.ottieni_utente("anna")
ver(f.letture == letture + 1, "passato il tempo si rilegge")

print(f"\n{conti['ok']} ok, {conti['fail']} fail")
sys.exit(1 if conti["fail"] else 0)
