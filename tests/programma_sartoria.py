"""Il programma finto di una sartoria: una scheda per volta, tre linguette (test_scheda_di_chi.py, test_sotto_quale_scheda.py). Nomi inventati."""
from richiesta_intera import FATTI

SCHEDE = [("Berta Colli", "Tailleur", "80", "12/01/2027"), ("Olga Ferrero", "Gonna", "78", "19/01/2027"), ("Livio Ruggeri", "Panciotto", "99", "14/01/2027"), ("Olga Ferreri", "Cappotto", "74", "14/01/2027"),
          ("Dino Ferrero", "Giacca", "91", "26/01/2027"), ("Olga Ferrero", "Cappotto", "74", "14/01/2027"), ("Renzo Pavan", "Pantaloni", "88", "28/01/2027")]
CHIESTO = ("Buongiorno, sono Adele. Nel programma della sartoria bisogna correggere la scheda del cappotto di Olga Ferrero: stamattina le ho ripreso le misure e di vita è 78, non 74. "
           "E la prova non la fa più il 14 gennaio, viene giovedì 21.")


class Sartoria:
    """Una scheda per volta: si cerca col nome, o si gira. «cerca», «gira», «titolo» dicono che cosa si vede."""

    def __init__(self, schede=SCHEDE, cerca=True, gira=True, titolo=True, linguetta="Misure", conta=True):
        self.s = [list(x) for x in schede]
        self.qui, self.scritto, self.l = 0, "", linguetta
        self.cerca, self.gira, self.titolo, self.conta = cerca, gira, titolo, conta
        self.carica()

    def carica(self):
        self.ora = list(self.s[self.qui])

    def voci(self):
        n, c, v, p = self.ora
        mezzo = {"Cliente": [f"campo di testo: Nome (contiene «{n}»)", "campo di testo: Telefono (contiene «333 5550161»)"], "Misure": [f"campo di testo: Vita (cm) (contiene «{v}»)"],
                 "Lavoro": [f"campo di testo: Capo (contiene «{c}»)", f"campo di testo: Prova il (una data) (contiene «{p}»)"]}[self.l]
        return [*mezzo, *(f"scheda: {x}" + (" (aperta)" if x == self.l else "") for x in ("Cliente", "Misure", "Lavoro")),
                *([f"campo di testo: Cerca cliente (contiene «{self.scritto}»)" if self.scritto else "campo di testo: Cerca cliente", "pulsante: Trova"] if self.cerca else []),
                *(["pulsante: < Precedente", "pulsante: Successiva >"] if self.gira else []), *([f"testo: {self.s[self.qui][0]} - {self.s[self.qui][1]}"] if self.titolo else []),
                "pulsante: Registra", "pulsante: Rimetti com'era", *([f"testo: Scheda {self.qui + 1} di {len(self.s)}"] if self.conta else [])]

    def pagina(self):
        return "Adesso, finestra «Sartoria Verdolini - Schede dei lavori» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(f"{i}. {v}" for i, v in enumerate(self.voci(), 1))

    def fai(self, azione, a):
        if azione == "file_pc":
            return f"Errore: Non trovo «{(a.get('file') or ['?'])[0]}» nelle cartelle dell'utente: cercalo con «cerca», o di' in quale «cartella» sta."
        if azione not in ("schermo_clicca_elemento", "schermo_scrivi_testo"):
            return self.pagina()
        voci = [v.split(" (contiene")[0].replace(" (una data)", "").replace(" (aperta)", "") for v in self.voci()]
        n = int(a.get("numero") or 0)
        nome = str(a.get("nome") or "").split(": ")[-1]
        voce = next((v for v in voci if v.split(": ")[-1] == nome), None) or (voci[n - 1] if 1 <= n <= len(voci) and not nome else None)
        if voce is None:
            return f"Errore: «{nome}» non c'e' in questa finestra («Sartoria Verdolini - Schede dei lavori»)."
        suo = voce.split(": ")[-1]
        if a.get("testo") is not None and voce.startswith("campo"):
            FATTI.append(("scrive", suo, a["testo"], self.s[self.qui][0]))
            if suo == "Cerca cliente":
                self.scritto = a["testo"]
            else:
                self.ora[{"Nome": 0, "Capo": 1, "Vita (cm)": 2, "Prova il": 3}[suo]] = a["testo"]
            return f"Messo «{a['testo']}» in «{suo}». (CONTROLLO: il campo «{suo}» ora contiene «{a['testo']}».)\n\n{self.pagina()}"
        if voce.startswith("scheda"):
            self.l = suo
        elif suo == "Trova":
            for i in range(1, len(self.s) + 1):
                k = (self.qui + i) % len(self.s)
                if self.scritto and self.scritto.lower() in self.s[k][0].lower():
                    self.qui = k
                    self.carica()
                    break
            else:
                return f"Cliccato «Trova». (CONTROLLO: il programma ha risposto «Nessuna scheda col nome {self.scritto}.». Aveva solo «OK», e l'ho gia' chiuso.)\n\n{self.pagina()}"
        elif suo == "Successiva >":
            self.qui = (self.qui + 1) % len(self.s)
            self.carica()
        elif suo == "Registra":
            self.s[self.qui] = list(self.ora)
            FATTI.append(("registra", *self.ora))
        return f"Cliccato «{suo}». (CONTROLLO: e' cambiato qualcosa.)\n\n{self.pagina()}"
