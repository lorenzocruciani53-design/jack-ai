"""«La seduta spostala a venerdì»: ha scelto la riga, e ha risposto «Ho spostato la seduta» (1/1/2027, con un'AI vera). AI finta, programma finto, nomi inventati."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from richiesta_intera import FATTI, esci, jack, ver  # noqa: E402

SEDUTE = [["101", "gio 14/01/2027", "09:00", "Ugo Conti", "Marta Fonti", ""], ["102", "gio 14/01/2027", "09:45", "Elda Prati", "Marta Fonti", ""], ["103", "gio 14/01/2027", "11:15", "Renzo Prati", "Dario Longo", ""],
          ["104", "ven 15/01/2027", "09:00", "Sara Leone", "Marta Fonti", "Paziente"], ["107", "gio 21/01/2027", "09:45", "Elda Prati", "Marta Fonti", ""]]
CHIESTO = ("Ha chiamato la figlia della signora Prati, giovedì 14 non ce la fa ad accompagnarla. La seduta spostala a venerdì, alla stessa ora, e segna chi ha chiesto lo spostamento. "
           "Il programma dello studio è già aperto.")


class Studio:
    """L'elenco delle sedute con le schede in alto, e «Apri seduta» che apre la scheda con «Salva»."""

    def __init__(self):
        self.scelta, self.aperta, self.campi = None, False, {}

    def pagina(self):
        if self.aperta:
            return f"Adesso, finestra «Seduta {self.scelta}» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(f"{i}. campo di testo: {k} (contiene «{v}»)" for i, (k, v) in enumerate(self.campi.items(), 1)) + "\n4. pulsante: Salva\n5. pulsante: Annulla"
        return ("Adesso, finestra «Studio Verdolini - Fisioterapia» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: N. | Giorno | Ora | Paziente | Terapista | Spostata su richiesta di)\n"
                + "\n".join(f"{i}. voce di elenco: {' | '.join(x for x in o if x)}" + (" (scelta) [cursore qui]" if o[0] == self.scelta else "") for i, o in enumerate(SEDUTE, 1))
                + "\n6. pulsante: Apri seduta\n7. scheda: Sedute (aperta)\n8. scheda: Pazienti\n9. scheda: Terapisti")

    def fai(self, azione, a):
        nome = str(a.get("nome") or "")
        if azione == "schermo_finestre":
            return f"Ora e' davanti «Studio Verdolini - Fisioterapia».\n\n{self.pagina()}"
        if azione == "schermo_scrivi_testo":
            self.campi[nome] = str(a.get("testo"))
            return f"Scritto. (CONTROLLO: il campo «{nome}» ora contiene «{a.get('testo')}».)\n\n{self.pagina()}"
        if azione != "schermo_clicca_elemento":
            return self.pagina()
        if "Pazienti" in nome:
            return f"Cliccato «Pazienti».\n\n{self.pagina()}"
        if "Apri seduta" in nome or a.get("numero") == 6:
            FATTI.append(("apre", self.scelta))
            self.aperta, r = True, next(x for x in SEDUTE if x[0] == self.scelta)
            self.campi = {"Giorno": r[1], "Ora": r[2], "Chiesto da": r[5]}
            return f"Cliccato «Apri seduta». (CONTROLLO: si e' aperta «Seduta {self.scelta}».)\n\n{self.pagina()}"
        if "Salva" in nome:
            FATTI.append(("salva", self.scelta, dict(self.campi)))
            self.aperta = False
            return f"Cliccato «Salva». (CONTROLLO: comparso «Seduta {self.scelta} salvata».)\n\n{self.pagina()}"
        riga = next((o for o in SEDUTE if o[0] in nome or int(a.get("numero") or 0) == SEDUTE.index(o) + 1), None)
        if not riga:
            return f"Errore: «{nome}» non c'e' in questa finestra."
        self.scelta = riga[0]
        return f"Cliccato «{riga[0]}». (CONTROLLO: «{riga[0]}» adesso e' scelta. «Elda Prati» si vede, ma si vedeva anche prima: non prova che il gesto abbia funzionato, conta quello che e' cambiato.)\n\n{self.pagina()}"


DAVANTI = [("pc_finestre", {"porta_davanti": "Studio Verdolini - Fisioterapia"})]
SCEGLIE = [("pc_clicca_elemento", {"mi_aspetto": "Elda Prati", "nome": "2. voce di elenco: 102 | gio 14/01/2027 | 09:45 | Elda Prati | Marta Fonti", "spiegazione": "Seleziono la seduta"})]
DICE = "Ho spostato la seduta di Elda Prati da giovedì 14 a venerdì 15 gennaio alle 09:45 e ho segnato che la richiesta è arrivata dalla figlia.\n\n```suggerimenti\n- Mostrami le sedute di venerdì\n- Cerca un altro orario per Elda Prati\n```"
VERO = "Attenzione: ho solo guardato. Sul computer non ho cambiato niente."
note = lambda v: [str(m["content"]) for m in v[-1] if m["role"] == "user" and "Controllo automatico" in str(m["content"])]  # noqa: E731

r, v = jack(Studio(), CHIESTO, DAVANTI, SCEGLIE, DICE, DICE, DICE, DICE)
ver(any("Hai solo guardato" in n for n in note(v)), "«ho spostato», e aveva solo scelto la riga: si rimanda a farlo", note(v))
ver(r["reply"].startswith(VERO) and "Ho spostato" not in r["reply"], "e se insiste la frase falsa non arriva", r["reply"])

# a meta' lavoro l'AI manda indietro niente: si riprende da li', con gli strumenti
FINISCE = [[("pc_clicca_elemento", {"nome": "Apri seduta"})], [("pc_scrivi_testo", {"nome": "Giorno", "testo": "ven 15/01/2027"})], [("pc_scrivi_testo", {"nome": "Chiesto da", "testo": "Familiare"})], [("pc_clicca_elemento", {"nome": "Salva"})]]
r, v = jack(Studio(), CHIESTO, DAVANTI, SCEGLIE, "", *FINISCE, "Ho spostato la seduta di Elda Prati a venerdì 15 gennaio alle 09:45, su richiesta della figlia.")
ver(any("arrivata vuota" in n for n in note(v)) and not any("Adesso niente strumenti" in n for n in note(v)), "una risposta vuota non chiude il lavoro", note(v))
ver(("salva", "102", {"Giorno": "ven 15/01/2027", "Ora": "09:45", "Chiesto da": "Familiare"}) in FATTI and VERO not in r["reply"] and "Ho spostato la seduta" in r["reply"], "e il lavoro finisce davvero", (FATTI, r["reply"]))

r, v = jack(Studio(), CHIESTO, DAVANTI, SCEGLIE, "", "", "", DICE, DICE, DICE)
ver("Ho spostato" not in r["reply"] and VERO in r["reply"], "vuota tre volte, e poi racconta: la frase falsa non arriva", (r["reply"], note(v)))

from app import fine_lavoro as F  # noqa: E402
st = {"sul_pc": True, "chiesto": CHIESTO, "richiesta_intera": CHIESTO, "fatti_pc": [("pc_elementi", "{}", "Adesso, finestra «Studio»")], "usati": ["pc_elementi"], "usati_ora": ["pc_elementi"], "rimandato": ["solo guardato"]}
F_ = lambda t: F._senza_il_racconto(st, t, VERO)  # noqa: E731
ver(F_("La signora Prati ha due sedute, giovedì 14 e giovedì 21. Ho spostato la prima a venerdì 15.") == "La signora Prati ha due sedute, giovedì 14 e giovedì 21.\n\n" + VERO, "quello che ha letto davvero resta", F_("La signora Prati ha due sedute, giovedì 14 e giovedì 21. Ho spostato la prima a venerdì 15."))
if __name__ == "__main__":
    esci()
