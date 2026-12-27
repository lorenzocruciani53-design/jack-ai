"""Chi rimanda righe che nel foglio ci sono gia' si ferma: la seconda volta glielo si dice, e lo strumento riposa un passo (giri_a_vuoto.py, 27/12/2026)."""
import casa_finta as H  # noqa: F401, I001 - per prima: vuota le chiavi
from casa_finta import fine, ver

from app import giri_a_vuoto as G

s, T = {}, [{"function": {"name": "pc_foglio"}}, {"function": {"name": "crea_file"}}]
no = lambda x: f"NON CAMBIATO: queste righe ci sono gia' nel foglio, e va bene cosi': {x}. Se anche il resto e' fatto rispondi."  # noqa: E731
ver(G.identico(s, "pc_foglio", {"che": "aggiungi", "righe": [1, 2]}, no("Rossi (riga 2), Verdi (riga 3)")) == "", "la prima volta: basta quello che dice")
due = G.identico(s, "pc_foglio", {"che": "aggiungi", "righe": [2, 1]}, no("Verdi (riga 3), Rossi (riga 2)"))
ver("FINITA" in due and [t["function"]["name"] for t in G.per_il_passo(s, T)] == ["crea_file"], "la seconda, in un altro ordine: e' finita, e lo strumento riposa", due)
ver("3a volta" in G.identico(s, "pc_foglio", {"che": "compila", "righe": [2, 1]}, "PC1: In Documenti/x.xlsx non c'era niente da cambiare: erano gia' scritte.") and not G.basta(s), "anche con «compila»; e non si chiude ancora")
G.identico(s, "crea_file", {"titolo": "Lettera"}, "Documento Word creato.")
ver(len(G.per_il_passo(s, T)) == 2, "fatta un'altra cosa, lo strumento torna")
ver(G.identico({}, "pc_foglio", {"che": "aggiungi"}, "PC1: In Documenti/x.xlsx ho aggiunto 2 righe.") == "", "righe nuove: niente")
fine()
