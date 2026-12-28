"""La scheda coi campi grigi (app/campi_spenti.py): la riga giusta, «Modifica» e poi si scrive; la tendina aperta non e' un'altra riga; «Salva», se manca solo quello, lo preme l'app. AI finta, programma finto, nomi inventati.

    python tests/test_campi_spenti.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from richiesta_intera import FATTI, esci, jack, ver, visti  # noqa: E402
from app import campi_spenti as C, elenco_visto as E, mai_salvato as M  # noqa: E402

TITOLO = "Costumi Verdolini - Noleggi"
RITIRO = ("In negozio", "Per corriere", "Già ritirato")
NOLEGGI = {"097": ["Arturo Belli", "333 5550151", "Il moschettiere", "52", "Già ritirato", "16/01/2027", False], "101": ["Elsa Sarti", "333 5550128", "La fata", "42", "Già ritirato", "09/01/2027", False],
           "104": ["Elsa Sartini", "333 5550157", "Il moschettiere", "44", "Per corriere", "16/01/2027", False], "110": ["Elsa Sarti", "333 5550182", "Il moschettiere", "46", "Per corriere", "16/01/2027", False],
           "113": ["Remo Sarti", "333 5550166", "Il moschettiere", "50", "Per corriere", "16/01/2027", True]}
NOMI = ("Nome", "Telefono", "Costume", "Taglia", "Ritiro", "Giorno", "Ridotto")
CHIESTO = ("Elsa Sarti, quella del moschettiere, ha cambiato numero: adesso è 333 5550128. E il costume lo ritira in negozio, non glielo spediamo più. È nel programma dei noleggi, che è già aperto: sistemami la "
           "sua scheda, il resto va bene così.")
APRI = [("pc_finestre", {"porta_davanti": TITOLO})]


class Costumi:
    """A sinistra l'elenco, a destra la scheda: i campi si accendono dopo «Modifica», si rispengono dopo «Salva»."""

    def __init__(self, sblocca="Modifica", salva="Salva", elenco_spento=True):
        self.dati, self.sblocca, self.salva, self.elenco_spento = {n: list(d) for n, d in NOLEGGI.items()}, sblocca, salva, elenco_spento
        self.aperta, self.cambia, self.tendina, self.campi = "", False, False, dict.fromkeys(NOMI, "") | {"Giorno": "26/12/2026", "Ridotto": False}

    def voci(self):
        g, fuori = "" if self.cambia else " (spento)", []
        if self.tendina:
            fuori += [f"voce di elenco: {v}" + (" (scelta)" if v == self.campi["Ritiro"] else "") for v in RITIRO]
        fuori += [f"testo: Noleggio {'n. ' + self.aperta if self.aperta else ''}".strip()]
        fuori += [f"campo di testo: {n}{g}" + (f" (contiene «{self.campi[n]}»)" if self.campi[n] else "") for n in NOMI[:4]]
        fuori += [f"menu a tendina: Ritiro{g}" + (f" (contiene «{self.campi['Ritiro']}»)" if self.campi["Ritiro"] else "") + f" (si sceglie tra: {', '.join(v for v in RITIRO if v != self.campi['Ritiro'])})",
                  f"campo di testo: Giorno (una data{', spento' if g else ''}) (contiene «{self.campi['Giorno']}»)",
                  f"casella: Ridotto ({'spuntata' if self.campi['Ridotto'] else 'non spuntata'}{', spento' if g else ''})",
                  f"pulsante: {self.sblocca}{' (spento)' if self.cambia else ''}", f"pulsante: {self.salva}{g}", f"pulsante: Annulla{g}"]
        if not self.tendina:
            fuori += [f"voce di elenco: {n} | {d[0]} | {d[2]} | {d[3]}" + (" (spento)" if self.cambia and self.elenco_spento else "") for n, d in self.dati.items()]
        return fuori

    def pagina(self):
        voci = self.voci()
        righe = [f"{i}. {v}" for i, v in enumerate(voci, 1)]
        if not self.tendina:
            righe.insert(len(voci) - len(self.dati), "(Tabella, colonne: N. | Nome | Costume | Taglia)")
        return (f"Adesso, finestra «{TITOLO}» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(righe)
                + (f"\n(Sopra la finestra e' aperto un menu o un riquadro: le voci da 1 a {len(RITIRO)}.)" if self.tendina else ""))

    def spento(self, nome, scrive):
        return (f"Errore: {f'non ho potuto cliccare il campo «{nome}», niente e' + chr(39) + ' stato scritto: ' if scrive else ''}NON CLICCATO: «{nome}» adesso e' spento (grigio), e non risponde. Di solito prima "
                "manca qualcosa: un campo da riempire, una scelta da fare, una cosa da selezionare.")

    def fai(self, azione, a):
        nome, numero, scrive = str(a.get("nome") or ""), a.get("numero"), azione == "schermo_scrivi_testo"
        if azione not in ("schermo_clicca_elemento", "schermo_scrivi_testo"):
            return self.pagina()
        if numero:   # il PC controlla che numero e nome vadano insieme
            voce = self.voci()[int(numero) - 1]
            if nome and nome.split(" (")[0] not in voce:
                return f"Errore: «{nome}» non c'e' in questa finestra. Numero e nome non corrispondono all'ultimo elenco."
            nome = nome or voce.split(": ", 1)[1]
        nome = nome.split(" (")[0]
        nome = nome.split(": ", 1)[1] if nome.split(": ")[0] in ("menu a tendina", "campo di testo", "pulsante", "voce di elenco", "casella") else nome
        FATTI.append((azione, nome, a.get("testo")))
        nota = ""
        if nome in NOMI:
            if not self.cambia:
                return self.spento(nome, scrive)
            if scrive or a.get("testo"):
                self.campi[nome], self.tendina = str(a["testo"]), False
                nota = f"il campo «{nome}» ora contiene «{a['testo']}»"
            elif nome == "Ritiro":
                self.tendina = not self.tendina
                nota = "comparsi " + ", ".join(f"«{v}»" for v in RITIRO)
            elif nome == "Ridotto":
                self.campi[nome] = not self.campi[nome]
                nota = f"«Ridotto» adesso e' {'spuntata' if self.campi[nome] else 'non spuntata'}"
        elif nome in RITIRO and self.tendina:
            self.campi["Ritiro"], self.tendina = nome, False
            nota = f"il campo «Ritiro» ora contiene «{nome}»"
        elif nome == self.sblocca:
            if self.cambia:
                return self.spento(nome, False)
            if not self.aperta:
                return f"Cliccato «{nome}». (CONTROLLO: il programma ha risposto «Scegli prima un noleggio nell'elenco.».)\n\n{self.pagina()}"
            self.cambia = True
            nota = "«Nome» non e' piu' spento; «Telefono» non e' piu' spento"
        elif nome == self.salva:
            if not self.cambia:
                return self.spento(nome, False)
            self.dati[self.aperta] = [self.campi[n] for n in NOMI]
            self.cambia, nota = False, f"comparso «Noleggio n. {self.aperta} salvato»"
        elif nome == "Annulla":
            self.cambia = False
        else:
            n = next((n for n, d in self.dati.items() if nome == f"{n} | {d[0]} | {d[2]} | {d[3]}"), "")
            if not n:
                return f"Errore: «{nome}» non c'e' in questa finestra («{TITOLO}»)."
            if self.cambia and self.elenco_spento:
                return self.spento(nome, False)
            self.aperta, self.campi = n, dict(zip(NOMI, self.dati[n]))
            nota = f"il campo «Telefono» ora contiene «{self.campi['Telefono']}»; il campo «Nome» ora contiene «{self.campi['Nome']}»"
        return f"Cliccato «{nome}». (CONTROLLO: {nota}.)\n\n{self.pagina()}"


def giusto(p):
    altre = {n: d for n, d in p.dati.items() if n != "110"} == {n: d for n, d in NOLEGGI.items() if n != "110"}
    return p.dati["110"] == ["Elsa Sarti", "333 5550128", "Il moschettiere", "46", "In negozio", "16/01/2027", False] and altre


# ---- scrive subito nel campo grigio: riga, «Modifica» e gesto li fa l'app; «Salva» pure
p = Costumi()
r, volte = jack(p, CHIESTO, APRI, [("pc_scrivi_testo", {"nome": "Telefono", "testo": "333 5550128"})], [("pc_scrivi_testo", {"nome": "Ritiro", "testo": "In negozio"})],
                "La scheda di Elsa Sarti è a posto: telefono e ritiro sono aggiornati.", "Fatto: la scheda di Elsa Sarti è salvata.")
ver(giusto(p), "campo grigio: la riga giusta, «Modifica», il telefono, il ritiro e «Salva»", p.dati)
v = "\n".join(visti(volte))
ver("era spento, quindi ho scelto io «110 | Elsa Sarti | Il moschettiere | 46» nell'elenco e ho premuto «Modifica»" in v, "e gliel'ha detto", v)
ver([f[1] for f in FATTI].count("Salva") == 1, "«Salva» premuto una volta sola", FATTI)

# ---- la tendina aperta: «Alla cassa» non e' un'altra riga
p = Costumi()
r, volte = jack(p, CHIESTO, APRI, [("pc_clicca_elemento", {"nome": "110 | Elsa Sarti | Il moschettiere | 46"})], [("pc_clicca_elemento", {"nome": "Modifica"})], [("pc_scrivi_testo", {"nome": "Telefono", "testo": "333 5550128"})],
                [("pc_clicca_elemento", {"nome": "Ritiro"})], [("pc_clicca_elemento", {"nome": "In negozio"})], [("pc_clicca_elemento", {"nome": "Salva"})], "Fatto.")
ver(giusto(p) and not any("NON CLICCATO" in x for x in visti(volte)), "la voce della tendina aperta si sceglie, senza «prima salva»", visti(volte))

# ---- il numero dell'elenco al posto della prima casella
p = Costumi()
r, volte = jack(p, CHIESTO, APRI, [("pc_clicca_elemento", {"nome": "15 | Elsa Sarti | Il moschettiere | 46"})], "Ecco.")
numero = next(i for i, x in enumerate(Costumi().voci(), 1) if "110 |" in x)
r, volte = jack(p, CHIESTO, APRI, [("pc_clicca_elemento", {"nome": f"{numero} | Elsa Sarti | Il moschettiere | 46"})], "Ecco.")
ver(p.aperta == "110", f"«{numero} | Elsa Sarti | …» e' la riga {numero}", visti(volte))

# ---- la fila di gesti nell'ordine sbagliato: «Modifica» c'e' gia'
p = Costumi()
r, volte = jack(p, CHIESTO, APRI, [("pc_passi", {"dove": "schermo", "passi": [{"fai": "scrivi", "nome": "Telefono", "testo": "333 5550128"}, {"fai": "clicca", "nome": "Modifica"}, {"fai": "scrivi", "nome": "Ritiro", "testo": "In negozio"},
                                                                              {"fai": "clicca", "nome": "Salva"}]})], "Fatto: telefono e ritiro aggiornati.")
ver(giusto(p), "la fila col «Modifica» dopo il primo campo arriva in fondo", visti(volte))

# ---- dopo «Salva» la scheda si rispegne: il cambio che mancava riparte da solo
p = Costumi()
r, volte = jack(p, CHIESTO, APRI, [("pc_scrivi_testo", {"nome": "Telefono", "testo": "333 5550128"})], [("pc_clicca_elemento", {"nome": "Salva"})], [("pc_scrivi_testo", {"nome": "Ritiro", "testo": "In negozio"})],
                "Ho aggiornato tutto. Non rimane che salvare: puoi considerare l'operazione conclusa.", "Fatto.")
ver(giusto(p), "dopo «Salva» si riapre la stessa scheda", (p.dati["110"], visti(volte)))

# ---- quale delle due? Non si tocca niente
p = Costumi()
r, volte = jack(p, "La signora Elsa ha cambiato numero, adesso è 333 5550199: sistemami la sua scheda nel programma dei noleggi, che è già aperto.", APRI, [("pc_scrivi_testo", {"nome": "Telefono", "testo": "333 5550199"})], "Quale Elsa?")
ver(p.dati == NOLEGGI and not p.aperta and "prima clicca nell'elenco la riga di cui parla l'utente, poi «Modifica», poi scrivi" in "\n".join(visti(volte)), "due righe possibili: non sceglie a caso", (p.aperta, visti(volte)))

# ---- la riga l'ha scelta l'AI: vale quella
p = Costumi()
r, volte = jack(p, "Nel programma dei noleggi già aperto metti a Remo Sarti il telefono 333 5550177.", APRI, [("pc_clicca_elemento", {"nome": "113 | Remo Sarti | Il moschettiere | 50"})],
                [("pc_scrivi_testo", {"nome": "Telefono", "testo": "333 5550177"})], "Il telefono di Remo Sarti è aggiornato.", "Fatto.")
ver(p.dati["113"][1] == "333 5550177" and [f[1] for f in FATTI].count("113 | Remo Sarti | Il moschettiere | 50") == 1, "la riga già scelta non si riclicca", (p.dati["113"], FATTI))

# ---- dove NON deve scattare
p = Costumi(sblocca="Modifica password")
r, volte = jack(p, CHIESTO, APRI, [("pc_scrivi_testo", {"nome": "Telefono", "testo": "333 5550128"})], "Non riesco.")
ver(not any(f[1] == "Modifica password" for f in FATTI), "«Modifica password» non lo preme", FATTI)
p = Costumi()
r, volte = jack(p, "Che telefono ha Elsa Sarti, quella del moschettiere? È nel programma dei noleggi già aperto.", APRI, [("pc_clicca_elemento", {"nome": "110 | Elsa Sarti | Il moschettiere | 46"})], "Il telefono è 333 5550182.")
ver(not any(f[1] in ("Modifica", "Salva") for f in FATTI), "una domanda non apre la scheda alle modifiche", FATTI)
ver(all(C._SBLOCCA.match(x) and not C._ALTRO.search(x) for x in ("Modifica", "Modifica scheda", "Modifica la prenotazione", "Edit", "Edit record", "Bearbeiten", "Kunde bearbeiten", "Ändern", "Modifier", "Éditer la fiche", "Editar", "Modificar", "Alterar", "Sblocca")),
    "i nomi del pulsante in sei lingue")
ver(not any(C._SBLOCCA.match(x) and not C._ALTRO.search(x) for x in ("Modifica password", "Cambia utente", "Modifica tutti i prezzi", "Edit columns", "Change language", "Modificato", "Cambiamenti", "Elimina", "Salva", "Passwort ändern", "Modifica layout", "Nuovo")),
    "quelli che fanno altro no")

# ---- «Salva»: quando lo preme l'app, e quando no
p = Costumi()
r, volte = jack(p, "Nel programma dei noleggi già aperto aggiungi alla taglia di Remo Sarti quella che ci ha scritto lui.", APRI, [("pc_clicca_elemento", {"nome": "113 | Remo Sarti | Il moschettiere | 50"})],
                [("pc_clicca_elemento", {"nome": "Modifica"})], [("pc_scrivi_testo", {"nome": "Taglia", "testo": "58", "sostituisci": True})], "La taglia è aggiornata a 58.", "La taglia è aggiornata a 58.", "Fatto.")
v = "\n".join(str(m.get("content")) for m in volte[-1])
ver("Controllo automatico" in v, "un valore che non ha detto lui: prima gli si dice di controllare", v[-1500:])
p = Costumi(salva="Invia al cliente")
r, volte = jack(p, CHIESTO, APRI, [("pc_scrivi_testo", {"nome": "Telefono", "testo": "333 5550128"})], "Il telefono è aggiornato.", "Il telefono è aggiornato.", "Il telefono è aggiornato.")
ver(not any(f[1] == "Invia al cliente" for f in FATTI), "un pulsante che manda qualcosa non lo preme mai l'app", FATTI)
p = Costumi()
r, volte = jack(p, CHIESTO, APRI, [("pc_scrivi_testo", {"nome": "Telefono", "testo": "333 5550128"})], "Ho messo il telefono nuovo. Vuoi che salvi, o prima controlli tu?")
ver(p.dati == NOLEGGI, "se gli chiede davvero qualcosa aspetta lui", p.dati["110"])

# ---- l'altra riga, con la scheda cambiata e l'elenco acceso: li' si ferma ancora
p = Costumi(elenco_spento=False)
r, volte = jack(p, CHIESTO, APRI, [("pc_scrivi_testo", {"nome": "Telefono", "testo": "333 5550128"})], [("pc_clicca_elemento", {"nome": "104 | Elsa Sartini | Il moschettiere | 44"})], "Ecco.")
ver("NON CLICCATO" in "\n".join(visti(volte)) and p.dati == NOLEGGI, "un'altra riga con la scheda da salvare: si ferma", visti(volte)[-1][:400])

# ---- a pezzi
st = {"pc_id": "p"}
E.segna(st, "p", "schermo_elementi", {}, {"ok": True, "testo": Costumi().pagina()})
ver(len(E.spenti(st, "pc_elementi", {})) == 9, "campi, casella, «Salva» e «Annulla» spenti", E.spenti(st, "pc_elementi", {}))
ver(C.gia_aperta(st, "pc_clicca_elemento", {"nome": "Modifica"}, "Errore: NON CLICCATO: «Modifica» adesso e' spento (grigio), e non risponde.") == "", "«Modifica» spento e campi spenti: non è già aperta")
ver(M._toccato({1: ("voce di elenco", "Alla cassa", "")}, {}, "pc_clicca_elemento", {"nome": "Alla cassa"}, "") == ("", ""), "senza stato non si rompe")

# ---- nessun «Modifica»: la scheda si accende scegliendo la riga (la mensa dei bambini, AI vera, 27/12/2026)
import asyncio  # noqa: E402
MENSA = ("Farouk Amina | 1B", "Riva Martina | 2A | Senza uova", "Riva Matteo | 2A | Senza uova", "Rivi Matteo | 2B", "Riva Matteo | 4B")


def _mensa(chiesto, nome="Senza latte", accende=True):
    s, chi, fatti = {"pc_id": "p"}, [""], []

    def vista():
        g = "" if chi[0] and accende else ", spento"
        righe = ["(Tabella, colonne: Nome | Classe | Dieta)", *(f"{i}. voce di elenco: {r}" for i, r in enumerate(MENSA, 1)), f"6. campo di testo: Telefono di casa{' (spento)' if g else ''}", f"7. casella: Senza latte (non spuntata{g})",
                 f"8. casella: Senza uova (non spuntata{g})", f"9. pulsante: Salva scheda{' (spento)' if g else ''}"]
        E.segna(s, "p", "schermo_elementi", {}, {"ok": True, "testo": "Adesso, finestra «Mensa» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(righe)})
        return "\n".join(righe)

    async def gesto(n, a):
        fatti.append((a.get("numero"), a.get("nome")))
        chi[0] = a["nome"] if "|" in str(a.get("nome")) else chi[0]
        return f"Cliccato «{a.get('nome')}».\n{vista()}"

    vista()
    esito = asyncio.run(C.sblocca(s, "pc_clicca_elemento", {"nome": nome}, f"Errore: NON CLICCATO: «{nome}» adesso e' spento (grigio), e non risponde.", chiesto, gesto))[0]
    return fatti, esito


DIETA = "Matteo Riva di 2A, quello delle uova: è il latte che non può prendere. Sistemagli la scheda nel programma della mensa e salva."
f_, e_ = _mensa(DIETA)
ver(f_ == [(3, MENSA[2]), (7, "Senza latte")] and "ho scelto io «Riva Matteo" in e_ and not e_.startswith("Errore"), "senza «Modifica» sceglie la riga giusta e rifa' il gesto", (f_, e_[-300:]))
f_, e_ = _mensa("Matteo Riva non può prendere il latte: sistemagli la scheda e salva.")
ver(f_ == [] and "Puo' essere" in e_, "due bambini uguali: non sceglie a caso, e dice quali", (f_, e_))
ver(_mensa("Sistema la scheda e salva")[0] == [] and _mensa(DIETA, "Salva scheda")[0] == [], "non si sa chi, o «Salva» spento: non tocca niente")
f_, e_ = _mensa(DIETA, accende=False)
ver(f_ == [(3, MENSA[2])] and e_.startswith("Errore") and "ancora spenti" in e_, "la riga non basta: lo dice, e non insiste", (f_, e_[:300]))

if __name__ == "__main__":
    esci()
