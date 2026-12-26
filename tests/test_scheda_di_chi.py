"""La scheda aperta e' di un altro (app/scheda_di_chi.py): «correggi la scheda del cappotto di Olga Ferrero», e davanti c'e' quella di Berta Colli. AI finta, programma finto, nomi inventati.

    python tests/test_scheda_di_chi.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from richiesta_intera import ARRIVATI, FATTI, esci, jack, ver, visti  # noqa: E402
from app import scheda_di_chi as S  # noqa: E402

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


GUARDA = [("pc_elementi", {})]
VITA, REGISTRA = [("pc_clicca_elemento", {"nome": "Vita (cm)", "testo": "78"})], [("pc_clicca_elemento", {"nome": "Registra"})]


def registrate():
    return [x[1:] for x in FATTI if x[0] == "registra"]


# il lavoro vero: davanti c'e' Berta, Olga Ferrero ne ha due, e c'e' anche Olga Ferreri col cappotto
s = Sartoria()
r, v = jack(s, CHIESTO, GUARDA, VITA, REGISTRA, "Fatto: la vita di Olga Ferrero adesso è 78.")
ver(registrate() and registrate()[0][:3] == ("Olga Ferrero", "Cappotto", "78"), "scrive nella scheda del cappotto di Olga Ferrero, non in quella aperta", (registrate(), visti(v)[-3:]))
ver(s.s[0] == list(SCHEDE[0]) and s.s[1] == list(SCHEDE[1]) and s.s[3] == list(SCHEDE[3]), "le schede degli altri, e la sua gonna, restano com'erano", s.s)
ver(any("ho cercato io" in x and "Olga Ferrero - Cappotto" in x for x in visti(v)), "e lo dice all'AI", visti(v))

# i gesti in fila
s = Sartoria()
r, v = jack(s, CHIESTO, GUARDA, [("pc_passi", {"dove": "schermo", "passi": [{"fai": "scrivi", "nome": "Vita (cm)", "testo": "78"}, {"fai": "clicca", "nome": "Lavoro"}, {"fai": "scrivi", "nome": "Prova il", "testo": "21/01/2027"},
                                                                             {"fai": "clicca", "nome": "Registra"}]})], "Fatto.")
ver(registrate() == [("Olga Ferrero", "Cappotto", "78", "21/01/2027")], "anche in una fila di gesti", (registrate(), visti(v)[-2:]))

# senza campo per cercare: gira le schede
s = Sartoria(cerca=False)
r, v = jack(s, CHIESTO, GUARDA, VITA, REGISTRA, "Fatto.")
ver(registrate() and registrate()[0][:3] == ("Olga Ferrero", "Cappotto", "78"), "senza «Trova» gira le schede una per una", (registrate(), visti(v)[-3:]))

# «Registra» senza aver scritto niente, sulla scheda di un altro
s = Sartoria()
r, v = jack(s, CHIESTO, GUARDA, REGISTRA, "Non ho ancora finito.")
ver(not registrate() and any("NON PREMUTO: davanti c'era la scheda di «Berta Colli - Tailleur»" in x for x in visti(v)), "non registra quella di un altro, e dice quale ha aperto", visti(v)[-2:])

# due schede uguali per quello che ha detto: lo chiede
s = Sartoria()
r, v = jack(s, "Nel programma della sartoria, di vita Olga Ferrero è 78: correggi la scheda.", GUARDA, VITA, "Fatto.")
ver(not [x for x in FATTI if x[1] == "Vita (cm)"] and "Gonna" in r["reply"] and "Cappotto" in r["reply"] and "Quale" in r["reply"], "se ne ha due e non ha detto quale, lo chiede", (r["reply"], FATTI))

# non c'e': non si scrive niente
s = Sartoria()
r, v = jack(s, "Nella scheda di Tullio Mancini metti vita 78.", GUARDA, VITA, "Non ho trovato la scheda di Tullio Mancini.")
ver(not [x for x in FATTI if x[1] == "Vita (cm)"] and any("Ho cercato io «Tullio Mancini», e fra le schede non l'ho trovata" in x for x in visti(v)), "se non c'è non scrive in quella di un altro", (FATTI, visti(v)[-2:]))

# la scheda giusta e' gia' aperta: non si cerca niente
s = Sartoria()
s.qui = 5
s.carica()
r, v = jack(s, CHIESTO, GUARDA, VITA, REGISTRA, "Fatto.")
ver(registrate() and registrate()[0][:3] == ("Olga Ferrero", "Cappotto", "78") and not s.scritto, "se è già quella giusta non cerca", (registrate(), s.scritto))

# dove non deve scattare
for testo, perche in (("In questa scheda la vita è 78, e il tecnico è Olga Ferrero: correggi.", "«questa scheda»"), ("Aggiungi una scheda nuova per Olga Ferrero, vita 78.", "una scheda nuova"),
                      ("Correggi la vita: è 78.", "non ha detto di chi"), ("Il tailleur di Berta Colli ha la vita di 78: correggi. Lo ha detto Olga Ferrero.", "è proprio quella")):
    s = Sartoria()
    jack(s, testo, GUARDA, VITA, "Fatto.")
    ver([x for x in FATTI if x[0] == "scrive"] and FATTI[0][1] == "Vita (cm)", f"non si mette in mezzo: {perche}", FATTI)

s = Sartoria()
r, v = jack(s, "Correggi la vita di Berta Colli: 78. Lo ha detto Olga Ferrero.", GUARDA, VITA, REGISTRA, "Fatto.")
ver(registrate() == [("Berta Colli", "Tailleur", "78", "12/01/2027")] and not any("ho cercato io" in x for x in visti(v)), "è già la sua, e di sue non ce ne sono altre: va avanti e non dice niente", (registrate(), visti(v)[-2:]))
s = Sartoria(cerca=False, schede=SCHEDE * 5)
r, v = jack(s, "Correggi la vita di Berta Colli: 78.", GUARDA, VITA, "Fatto.")
ver([x for x in FATTI if x[0] == "scrive"][:1] == [("scrive", "Vita (cm)", "78", "Berta Colli")] and s.qui == 0, "e non gira trentacinque schede per saperlo", (FATTI, s.qui))

# chi parla
ver(S.persone(CHIESTO) == ["Olga Ferrero"], "chi scrive («sono Adele») non è la persona della scheda", S.persone(CHIESTO))
for testo, chi in (("la scheda della signora Conti", ["Conti"]), ("Apri Excel e correggi la vita di Conti", ["Conti"]), ("la pratica di Dino Ferrero e quella di Ines Taddei", ["Dino Ferrero", "Ines Taddei"]), ("Correggi la vita di Olga Ferrero: Olga adesso è 78", ["Olga Ferrero"]),
                   ("Nella Sartoria Verdolini metti 78", [])):
    ver(S.persone(testo, "Sartoria Verdolini - Schede dei lavori") == chi, f"di chi parla: {testo}", S.persone(testo, "Sartoria Verdolini - Schede dei lavori"))
esci()
