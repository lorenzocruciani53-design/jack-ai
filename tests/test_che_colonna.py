"""A quale colonna appartiene ogni numero di una tabella (app/che_colonna.py, 25/12/2026)."""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import che_colonna as C  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:900]}")


RIFUGIO = "Nella pagina si legge:\n· Prezzi a persona\n· | Bassa stagione | Alta stagione\n· Solo pernottamento | 27 € | 32 €\n· Mezza pensione | 55 € | 63 €\n· Alta stagione: luglio e agosto."
r = C.nomi_accanto(RIFUGIO)
ver("· Mezza pensione | Bassa stagione: 55 € | Alta stagione: 63 €" in r and "· Solo pernottamento | Bassa stagione: 27 € | Alta stagione: 32 €" in r and r.count("\n") == RIFUGIO.count("\n") and "· Alta stagione: luglio e agosto." in r, "due prezzi per riga: ognuno col suo nome", r)
ver(C.nomi_accanto(r) == r, "passarci due volte non aggiunge niente", C.nomi_accanto(r))
r = C.nomi_accanto("· Camera | 1 notte | 2 notti | Settimana\n· Doppia | 80 € | 150 € | 480 €\n· Singola | 50 € | 95 € | non c'è")
ver("· Doppia | 1 notte: 80 € | 2 notti: 150 € | Settimana: 480 €" in r and "Settimana: non c'è" in r, "«1 notte | 2 notti» sono nomi, se sotto ci sono i prezzi", r)
r = C.nomi_accanto("· Data | Ora | Posti liberi\n· 16/01/2027 | 18:00 | 0\n· 16/01/2027 | 19:00 | 4")
ver("· 16/01/2027 | Ora: 18:00 | Posti liberi: 0" in r, "l'ora e i posti", r)
for uguale, che in (("· Voce | Prezzo\n· Un giorno | 5,50 €\n· Navetta | 4,00 €", "un prezzo per riga non si puo' sbagliare"), ("· Numero | Cliente | Telefono\n· 118 | Verdolini | 333 5550101", "un numero solo nella riga"),
                    ("· Home | Contatti | Chi siamo\n· Benvenuti", "il menu di un sito"), ("· 27 € | 32 € | 40 €\n· 28 € | 33 € | 41 €", "senza i nomi non si inventano"), ("", "vuoto"), ("niente tabelle", "niente"), (None, "None")):
    ver(C.nomi_accanto(uguale) == uguale, f"resta com'e': {che}", C.nomi_accanto(uguale))
grande = "· Nome | Uno | Due\n" + "\n".join(f"· r{i} | {i} € | {i + 1} €" for i in range(200))
ver(C.nomi_accanto(grande) == grande, "una tabella enorme non si allunga")
testo = (pathlib.Path(__file__).resolve().parent.parent / "app/ai_router.py").read_text(encoding="utf-8")
ver("return che_colonna.nomi_accanto(testo)" in testo, "e' collegato al browser di Jack")
t0 = time.time()
for x in ("· a | b | c\n" * 30000, "· " + "|" * 90000, "| " * 90000, "· a | " + "1 " * 200 + "| b\n" * 900, ("· | Uno | Due\n· x | 1 € | 2 €\n" * 9000)):
    C.nomi_accanto(x)
ver(time.time() - t0 < 3, "testi enormi: svelto", f"{time.time() - t0:.1f} s")
print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
