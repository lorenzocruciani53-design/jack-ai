"""«Fai tu» vuol dire tante cose. Dopo «trovamene una sotto i 400 euro», «da 8 kg, fai tu» e' una lavatrice da scegliere: davanti c'erano i filtri del negozio («Prezzo minimo», «Salva nei preferiti»), Jack li
prendeva per un modulo da riempire e una risposta giusta e' stata rifatta cinque volte (AI vera, 30/12/2026). Dopo «bisogna iscriversi», «pensaci tu» e' proprio il modulo. Senza AI e senza browser."""
from __future__ import annotations

import os
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")
import richiesta_intera as I  # noqa: E402
from app import modulo_vuoto as M  # noqa: E402
from app.quale_riga import liscio  # noqa: E402

fatte = giuste = 0


def ver(ok, che, visto=""):
    global fatte, giuste
    fatte += 1
    giuste += bool(ok)
    if not ok:
        print("FAIL", che, "\n     visto:", str(visto)[:1200])


# ---- quando «fai tu» e' un modulo
for frase, si in (("da 8 kg, fai tu la lavatrice non va più, trovamene una sotto i 400 euro", False), ("un regalo per mia madre, fai tu", False), ("che film danno stasera a Bari? fallo tu", False), ("cercami un volo per Londra, ci pensi tu?", False),
                  ("confronta questi due telefoni, pensaci tu", False), ("quale prendo? fai tu", False), ("cambia il colore del logo, fallo tu", False),
                  ("bisogna iscriversi, pensaci tu", True), ("siamo in tre, per la gita serve la prenotazione: fai tu", True), ("compila il modulo, fallo tu", True), ("mandagli la richiesta tu, pensaci tu", True), ("iscrivimi al corso", True),
                  ("prenotami il tavolo", True), ("devo compilare la domanda", True), ("book me a table", True)):
    ver(M._l_ha_chiesto(liscio(frase).replace("’", "'")) == si, f"«{frase}»: {'e un modulo' if si else 'non e un modulo'}")


def pagina(campi, pulsanti):
    return {"pagine_link": {("browser", "p", "1"): {"https://negozio.test/": {"campi": [("campo di testo", c) for c in campi], "voci": {i: {"t": "pulsante", "n": n} for i, n in enumerate(pulsanti, 1)}}}}}


for campi, pulsanti, si in ((["Prezzo minimo", "Prezzo massimo"], ["Submit price range", "Vista elenco"], False), (["Cerca ...", "Prezzo max"], ["Salva prodotto nei Preferiti"], False), (["Quantità"], ["Aggiungi al carrello"], False), (["Min price", "Max price"], ["Apply filter", "Add to cart"], False),
                            (["Preis von", "Preis bis"], ["In den Warenkorb", "Auf den Merkzettel speichern"], False), (["Nome", "Prezzo minimo"], ["Salva la ricerca"], False),
                            (["Nome e cognome", "Telefono"], ["Invia"], True), (["Nome", "Email", "Quantità"], ["Aggiungi al carrello", "Prenota"], True), (["In quanti siete?"], ["Avanti"], True), (["Name", "Phone"], ["Submit"], True), (["Offerta massima", "Nome"], ["Invia la proposta"], True)):
    ver(bool(M._il_suo_modulo(pagina(campi, pulsanti))) == si, f"{campi} con {pulsanti}: {'e un modulo' if si else 'e il negozio'}")


# ---- la richiesta intera
class Lavatrici(I.Sito):
    CASA, TIT, MENU = "https://prezziverdolini.test", "Prezzi Verdolini", [("Home", "/", ""), ("Lavatrici", "/lavatrici", "")]

    def pagine(self):
        righe = ["Indesit IM 862, 8 kg, 1.200 giri: 254,99 €", "Candy EY 28SB8, 8 kg, 1.200 giri: 240,99 €", "Whirlpool FFB 846, 8 kg, 1.351 giri: 229,00 €", "Samsung WW80, 8 kg, 1.400 giri: 359,00 €"]
        return {"/": (self.TIT, self.MENU, ["Confronta i prezzi"]), "/lavatrici": ("Lavatrici da 8 kg - Prezzi Verdolini", [*self.MENU, ("Whirlpool FFB 846 (costa 229,00 €)", "/w", ""), ("Candy EY 28SB8 (costa 240,99 €)", "/c", "")], righe)}

    def pagina(self):
        return super().pagina().replace("\nNella pagina si legge", "\n5. campo di testo: Prezzo minimo (contiene «0»)\n6. campo di testo: Prezzo massimo (contiene «400»)\n7. pulsante: Submit price range\n8. pulsante: Salva prodotto nei Preferiti (di: Whirlpool FFB 846)\n9. pulsante: Vista elenco\nNella pagina si legge")


PRIMA = [{"role": "user", "content": "la lavatrice non va più, trovamene una sotto i 400 euro"}, {"role": "assistant", "content": "Ecco le lavatrici sotto i 400 euro:\n- OK OWM 6114, 6 kg: 199,99 €\n- Candy EY 28S8, 8 kg: 279,00 €\n\nLa preferisci da quanti kg?"}]
BUONA = ("Ecco le lavatrici da 8 kg sotto i 400 euro:\n\n| Modello | Centrifuga | Prezzo |\n|---|---|---|\n| Whirlpool FFB 846 | 1.351 giri | 229,00 € |\n| Candy EY 28SB8 | 1.200 giri | 240,99 € |\n| Indesit IM 862 | 1.200 giri | 254,99 € |\n| Samsung WW80 | 1.400 giri | 359,00 € |\n\n"
         "La meno cara è la Whirlpool FFB 846, a 229,00 €. Vuoi che proceda con una di queste?")
r, volte = I.jack(Lavatrici(), "da 8 kg, fai tu", [("pc_browser_apri", {"url": "https://prezziverdolini.test/lavatrici", "mano": 1})], BUONA, BUONA, BUONA, prima=PRIMA)
ver(not any("il modulo non l'ha ancora riempito" in str(m["content"]) for v in volte for m in v), "nessuno gli parla di un modulo", [str(v[-1]["content"])[:200] for v in volte])
ver(len(volte) <= 3 and "229,00" in r["reply"] and "359,00" in r["reply"], "la risposta giusta non si rifa'", (len(volte), r["reply"][:300]))


class Corso(I.Sito):
    CASA, TIT, MENU = "https://corsoverdolini.test", "Corso Verdolini", [("Home", "/", "")]

    def pagine(self):
        return {"/": (self.TIT, self.MENU, ["Per iscriversi basta riempire il modulo qui sotto"])}

    def pagina(self):
        return super().pagina().replace("\nNella pagina si legge", "\n2. campo di testo: Nome e cognome\n3. campo di testo: Telefono\n4. pulsante: Invia iscrizione\nNella pagina si legge")


r, volte = I.jack(Corso(), "sul sito corsoverdolini.test bisogna iscriversi al corso di ceramica: sono Ines Verdolini, telefono 333 0000000, pensaci tu", [("pc_browser_apri", {"url": "https://corsoverdolini.test/", "mano": 1})],
                  "Per iscriverti devi compilare il modulo con nome e telefono e premere Invia iscrizione.", "Per iscriverti devi compilare il modulo con nome e telefono e premere Invia iscrizione.", "Fatto.")
ver(any("Controllo automatico" in str(m["content"]) for v in volte for m in v), "e chi l'ha chiesto davvero ha chi glielo riempie", [str(v[-1]["content"])[:200] for v in volte])

print(f"{giuste}/{fatte}")
sys.exit(giuste != fatte)
