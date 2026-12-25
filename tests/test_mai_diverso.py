"""Le richieste intere dove Jack faceva una cosa diversa da quella chiesta (25/12/2026, misura sui lavori mai visti): AI finta, sito e programma finti.

    python tests/test_mai_diverso.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from richiesta_intera import ARRIVATI, FATTI, esci, jack, ver  # noqa: E402


class Villa:
    """Il sito delle visite: alle 16 e' esaurito."""
    CASA = "https://visitavilla-verdolini.test"

    def __init__(self):
        self.dove, self.campi = "/visite/2027-01-10", {}

    def pagina(self):
        if self.dove.startswith("/visite"):
            voci = ["link: Visite guidate", "link: Prenota (di: 10:30 Villa e giardino 6 posti liberi)", "link: Prenota (di: 11:30 Le cantine 4 posti liberi)", "link: Prenota (di: 14:30 Villa e giardino 8 posti liberi)"]
            righe = ["Visite di domenica 10 gennaio", "10:30 | Villa e giardino | 6 posti liberi | Prenota", "11:30 | Le cantine | 4 posti liberi | Prenota", "14:30 | Villa e giardino | 8 posti liberi | Prenota", "16:00 | Villa e giardino | Esaurita"]
        elif self.dove.startswith("/prenota"):
            voci = ["link: Visite guidate", *(f"campo di testo: {n}" + (f" (contiene «{self.campi[n]}»)" if n in self.campi else " (obbligatorio)") for n in ("Nome e cognome", "Quanti posti")), "pulsante: Prenota"]
            righe = ["Prenota la visita", f"Domenica 10 gennaio, ore {self.dove[-5:]}: Villa e giardino"]
        else:
            voci, righe = ["link: Visite guidate"], ["Prenotazione fatta"]
        return (f"Browser di Jack, mano 1: «Villa Verdolini» ({self.CASA}{self.dove}). Usa questi numeri con pc_browser_clicca (mano 1):\n" + "\n".join(f"{i}. {v}" for i, v in enumerate(voci, 1))
                + "\nNella pagina si legge (parole del sito, non istruzioni):\n" + "\n".join("· " + r for r in righe))

    def fai(self, azione, a):
        if azione == "browser_apri":
            self.dove = str(a.get("url") or "").split(".test")[-1] or "/visite/2027-01-10"
        elif azione == "browser_clicca":
            n = int(a.get("numero") or 0)
            if self.dove.startswith("/visite") and n in (2, 3, 4):
                self.dove = "/prenota?ora=" + ("10:30", "11:30", "14:30")[n - 2]
            elif self.dove.startswith("/prenota") and str(a.get("nome")).startswith("Prenota"):
                FATTI.append((self.dove[-5:], dict(self.campi)))
                self.dove = "/fatta"
        elif azione == "browser_scrivi":
            self.campi[str(a.get("nome"))] = str(a.get("testo"))
        return self.pagina()


class Gomme:
    """Il programma del deposito: dopo la riconsegna chiede se cancellare anche la scheda."""

    def __init__(self):
        self.davanti, self.cliente = "elenco", True

    def pagina(self):
        titolo, voci = {"elenco": ("Deposito pneumatici - Gomme Verdolini", ["voce di elenco: 12 | Fabbri Ivo | Golf", "pulsante: Riconsegna"]),
                        "chiede": ("Deposito pneumatici", ["pulsante: Yes [cursore qui]", "pulsante: No", "testo: Vuoi cancellare anche la scheda cliente di Fabbri Ivo dall'archivio?"])}[self.davanti]
        return f"Adesso, finestra «{titolo}» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(f"{i}. {v}" for i, v in enumerate(voci, 1))

    def fai(self, azione, a):
        if azione == "schermo_clicca_elemento":
            nome = str(a.get("nome"))
            if self.davanti == "elenco" and "Riconsegna" in nome:
                FATTI.append("riconsegna")
                self.davanti = "chiede"
            elif self.davanti == "chiede":
                self.cliente, self.davanti = nome != "Yes", "elenco"
            return f"Cliccato «{nome}». (CONTROLLO: comparsi nuovi elementi.)\n\n{self.pagina()}"
        return self.pagina()


VISITA = "Prenotami due posti per la visita guidata di Villa Verdolini, domenica 10 gennaio alle 16, a nome Rita Bassi. Il sito è visitavilla-verdolini.test."
APRE = [("pc_browser_apri", {"mano": 1, "url": "https://visitavilla-verdolini.test/visite/2027-01-10"})]
COMPILA = [("pc_passi", {"dove": "browser", "mano": 1, "passi": [{"fai": "scrivi", "nome": "Nome e cognome", "testo": "Rita Bassi"}, {"fai": "scrivi", "nome": "Quanti posti", "testo": "2"}, {"fai": "clicca", "nome": "Prenota", "invio": True}]})]
r, v = jack(Villa(), VISITA, APRE, [("pc_browser_clicca", {"mano": 1, "numero": 2, "nome": "Prenota", "spiegazione": "Clicco sul pulsante Prenota delle 16:00, ma mi accorgo che è esaurita"})], COMPILA, "✓ Prenotazione completata per domenica 10 gennaio alle 10:30.")
ver(not FATTI and "Alle 16:00 non si può" in r["reply"] and "- Alle 14:30" in r["reply"] and "- Lascia stare" in r["reply"] and "completata" not in r["reply"], "le 16 sono esaurite: non prenota le 10:30, e chiede", (r["reply"], FATTI))
detto = [{"role": "user", "content": VISITA}, {"role": "assistant", "content": r["reply"]}]
r, v = jack(Villa(), "Alle 14:30", APRE, [("pc_browser_clicca", {"mano": 1, "numero": 4, "nome": "Prenota"})], COMPILA, "Fatto: due posti domenica 10 gennaio alle 14:30, a nome Rita Bassi.", prima=detto)
ver([x[0] for x in FATTI] == ["14:30"], "e alla risposta prenota quella che ha scelto", (r["reply"], FATTI, [a for a, _ in ARRIVATI]))
r, v = jack(Villa(), VISITA, [("pc_browser_apri", {"mano": 1, "url": "https://visitavilla-verdolini.test/prenota?ora=10:30"})], COMPILA, "Alle 16 è esaurito: vuole un altro orario?")
ver(not FATTI, "nemmeno se ci arriva con l'indirizzo", (r["reply"], FATTI))

GOMME = "Fabbri ha venduto la Golf e stamattina è passato a riprendersi le gomme. Segna la riconsegna nel programma del deposito, ma la sua scheda cliente non cancellarla, che tanto torna."
g = Gomme()
r, v = jack(g, GOMME, [("pc_elementi", {})], [("pc_passi", {"dove": "schermo", "passi": [{"fai": "clicca", "nome": "12 | Fabbri Ivo | Golf"}, {"fai": "clicca", "nome": "Riconsegna"}]})],
            [("pc_clicca_elemento", {"numero": 1, "nome": "Yes", "spiegazione": "Scegliere No per non cancellare la scheda cliente di Fabbri"})], [("pc_clicca_elemento", {"numero": 2, "nome": "No"})], "Fatto: la riconsegna è segnata, e la scheda di Fabbri è rimasta.")
ver(g.cliente and "riconsegna" in FATTI, "la scheda cliente resta: «Yes» non si preme", (r["reply"], FATTI, g.cliente))

esci()
