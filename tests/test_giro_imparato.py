"""Il secondo giro uguale al primo lo fa l'app (app/giro_imparato.py), e la scheda cambiata non si butta via con «Annulla» (app/mai_salvato.py). AI finta, programma finto, nomi inventati.

    python tests/test_giro_imparato.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from richiesta_intera import FATTI, esci, jack, ver, visti  # noqa: E402
from app import giro_imparato as G  # noqa: E402

CHIESTO = ("è arrivata la merce: 24 quaderni CT-118, 40 penne CT-205 e 12 colle CT-305. Aggiorna le giacenze nel programma del magazzino, sommando quello che c'è già.")


class Magazzino:
    """Si cerca un codice, si sceglie la riga, si apre la scheda, si cambia la giacenza e si salva."""

    def __init__(self, bottone="Salva", due=()):
        self.merce = {"CT-118": ["Quaderno a righe A4", "17"], "CT-205": ["Penna a sfera blu", "8"], "CT-305": ["Colla stick", "5"]}
        self.cercato, self.trovato, self.scelto, self.aperta, self.campo, self.bottone, self.gesti, self.due = "", None, False, None, "", bottone, [], due

    def pagina(self):
        if self.aperta:
            voci = [f"testo: {self.aperta} - {self.merce[self.aperta][0]}", f"campo di testo: Giacenza (contiene «{self.campo}»)", "campo di testo: Scaffale (contiene «A1»)", f"pulsante: {self.bottone}", "pulsante: Annulla"]
            titolo = f"Scheda {self.aperta}"
        else:
            righe = [f"voce di elenco: {self.trovato} | {self.merce[self.trovato][0]} | {self.merce[self.trovato][1]}" + (" (scelta)" if self.scelto else "")] if self.trovato else []
            righe += [f"voce di elenco: {self.trovato} | {self.merce[self.trovato][0]} usato | 0"] if self.trovato in self.due else []
            voci = righe + [f"campo di testo: Codice articolo (contiene «{self.cercato}»)", "pulsante: Cerca", *(["testo: Nessun articolo con questo codice."] if self.cercato and not self.trovato else []), "pulsante: Apri scheda", "pulsante: Nuovo articolo"]
            titolo = "Cartoleria Verdolini - Magazzino"
        return f"Adesso, finestra «{titolo}» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(f"{i}. {v}" for i, v in enumerate(voci, 1))

    def fai(self, azione, a):
        nome, prima = str(a.get("nome") or "").split(": ")[-1], self.pagina()
        self.gesti.append((azione.replace("schermo_", ""), nome, str(a.get("testo") or "")))
        if azione == "schermo_scrivi_testo":
            dove = "Giacenza" if self.aperta else "Codice articolo"
            if nome != dove:
                return f"Errore: non ho potuto cliccare il campo «{nome}», niente e' stato scritto: «{nome}» non c'e' in questa finestra («{'Scheda ' + self.aperta if self.aperta else 'Cartoleria Verdolini - Magazzino'}»)."
            if self.aperta:
                self.campo = str(a["testo"])
            else:
                self.cercato = str(a["testo"])
                if a.get("invio"):
                    self.trovato, self.scelto = self.cercato if self.cercato in self.merce else None, False
            return f"Scritto ({len(str(a['testo']))} caratteri). (CONTROLLO: il campo «{nome}» ora contiene «{a['testo']}».)\n\n{self.pagina()}"
        if azione == "schermo_scrivi_testo" or azione == "schermo_premi_tasti" and not self.aperta:
            nome = "Cerca"
        elif azione != "schermo_clicca_elemento":
            return prima
        if nome == "Cerca":
            self.trovato, self.scelto = self.cercato if self.cercato in self.merce else None, False
            nota = f"comparsi «{self.trovato}»" if self.trovato else "comparsi «Nessun articolo con questo codice.»"
        elif nome == "Apri scheda" and self.scelto:
            self.aperta, self.campo = self.trovato, self.merce[self.trovato][1]
            nota = f"davanti adesso c'e' un'altra finestra, «Scheda {self.aperta}»"
        elif nome == "Apri scheda":
            nota = "il programma ha risposto «Seleziona prima un articolo.». Aveva solo «OK», e l'ho gia' chiuso"
        elif nome == self.bottone and self.aperta:
            self.merce[self.aperta][1] = self.campo
            FATTI.append((self.aperta, self.campo))
            self.aperta, self.trovato = None, self.trovato
            nota = "davanti adesso c'e' un'altra finestra, «Cartoleria Verdolini - Magazzino»"
        elif nome == "Annulla" and self.aperta:
            self.aperta = None
            nota = "davanti adesso c'e' un'altra finestra, «Cartoleria Verdolini - Magazzino»"
        elif self.trovato in self.due and nome == self.trovato:   # come risponde il PC vero (elementi.py)
            return f"Errore: Di «{nome}» ce n'e' piu' d'uno. Eccoli: 1. voce di elenco: {self.trovato} | {self.merce[self.trovato][0]}, 2. voce di elenco: {self.trovato} | {self.merce[self.trovato][0]} usato"
        elif self.trovato and nome.startswith(self.trovato):
            self.scelto = True
            nota = f"«{self.trovato}» adesso e' scelta"
        else:
            return f"Errore: «{nome}» non c'e' in questa finestra."
        return f"Cliccato «{nome}». (CONTROLLO: {nota}.)\n\n{self.pagina()}"


def scrivi(campo, testo):
    return [("pc_scrivi_testo", {"testo": testo, "nome": campo, "sostituisci": True, "spiegazione": "prova"})]


def clicca(nome):
    return [("pc_clicca_elemento", {"nome": nome, "spiegazione": "prova"})]


GUARDA = [("pc_elementi", {})]


def giro(codice, quanti, riga="1"):
    return [scrivi("Codice articolo", codice), clicca("Cerca"), clicca(riga), clicca("Apri scheda"), scrivi("Giacenza", quanti), clicca("Salva")]


# ---- il primo articolo lo fa l'AI, gli altri due li apre l'app
p = Magazzino()
r, v = jack(p, CHIESTO, GUARDA, *giro("CT-118", "41"), scrivi("Codice articolo", "CT-205"), scrivi("Giacenza", "48"), clicca("Salva"), scrivi("Codice articolo", "CT-305"), scrivi("Giacenza", "17"), clicca("Salva"),
            "Fatto: le giacenze adesso sono CT-118 41, CT-205 48 e CT-305 17.")
ver(FATTI == [("CT-118", "41"), ("CT-205", "48"), ("CT-305", "17")], "tre articoli aggiornati, e il secondo e il terzo li ha cercati e aperti l'app", (FATTI, p.gesti))
ver(any("gli stessi gesti di «CT-118»" in x and "Scheda CT-205" in x for x in visti(v)), "e l'AI sa che cosa e' stato fatto, e ha davanti la scheda", [x[:300] for x in visti(v)][7:9])
ver(len(v) <= 15, "con una domanda per gesto erano venti", len(v))
ver(sum(1 for g in p.gesti if g[1] == "Salva") == 3, "«Salva» l'app non lo preme mai da sola", p.gesti)

# ---- chi cerca con Invio, nello stesso gesto o subito dopo
p = Magazzino()
con_invio = lambda c: [("pc_scrivi_testo", {"testo": c, "nome": "Codice articolo", "sostituisci": True, "invio": True, "spiegazione": "prova"})]
r, v = jack(p, CHIESTO, GUARDA, con_invio("CT-118"), *giro("CT-118", "41")[2:], con_invio("CT-205"), scrivi("Giacenza", "48"), clicca("Salva"), "Fatto CT-118 e CT-205, manca CT-305.")
ver(FATTI[:2] == [("CT-118", "41"), ("CT-205", "48")] and any("gli stessi gesti" in x for x in visti(v)), "chi cerca con Invio nello stesso gesto: uguale", (FATTI, p.gesti))
p = Magazzino()
r, v = jack(p, CHIESTO, GUARDA, scrivi("Codice articolo", "CT-118"), [("pc_premi_tasti", {"tasti": "enter", "spiegazione": "prova"})], *giro("CT-118", "41")[2:], scrivi("Codice articolo", "CT-205"), scrivi("Giacenza", "48"), clicca("Salva"), "Fatto CT-118 e CT-205, manca CT-305.")
ver(FATTI[:2] == [("CT-118", "41"), ("CT-205", "48")] and any("«Invio»" in x for x in visti(v)), "e con Invio subito dopo", (FATTI, p.gesti, [x[:300] for x in visti(v)][-3:]))

# ---- il primo giro non salvato: non si sa se andava bene cosi'
p = Magazzino()
r, v = jack(p, CHIESTO, GUARDA, *giro("CT-118", "41")[:5], clicca("Annulla"), clicca("Annulla"), scrivi("Codice articolo", "CT-205"), "Non ho finito.")
ver(not any("gli stessi gesti" in x for x in visti(v)), "un giro mai salvato non si ripete", [x[:200] for x in visti(v)][-2:])

# ---- un codice che non c'e': ci si ferma li'
p = Magazzino()
r, v = jack(p, CHIESTO, GUARDA, *giro("CT-118", "41"), scrivi("Codice articolo", "CT-350"), "CT-350 nel programma non c'è.")
ver(FATTI == [("CT-118", "41")] and p.aperta is None and any("FERMO" in x for x in visti(v)), "se il codice non c'e' ci si ferma, e non si apre la scheda di prima", [x[:400] for x in visti(v)][-1:])

# ---- lo stesso codice di prima, per riguardarlo: niente fila
p = Magazzino()
r, v = jack(p, CHIESTO, GUARDA, *giro("CT-118", "41"), scrivi("Codice articolo", "CT-118"), "Ecco.")
ver(not any("gli stessi gesti" in x for x in visti(v)), "lo stesso codice si puo' solo riguardare")

# ---- cercare e basta, senza aver mai salvato niente
p = Magazzino()
r, v = jack(p, "quante penne CT-205 e quante colle CT-305 abbiamo nel programma del magazzino?", GUARDA, scrivi("Codice articolo", "CT-205"), clicca("Cerca"), scrivi("Codice articolo", "CT-305"), clicca("Cerca"), "CT-205 8, CT-305 5.")
ver(not any("gli stessi gesti" in x for x in visti(v)) and not FATTI, "una domanda e basta resta com'era")

# ---- due righe con lo stesso codice: la scelta resta all'AI
p = Magazzino(due=("CT-205",))
r, v = jack(p, CHIESTO, GUARDA, *giro("CT-118", "41"), scrivi("Codice articolo", "CT-205"), "Di CT-205 ce ne sono due.")
ver(FATTI == [("CT-118", "41")] and p.aperta is None, "due righe con lo stesso codice: l'app non ne sceglie una", (FATTI, p.gesti[-4:]))

# ---- «Annulla» con la scheda cambiata: prima si salva
p = Magazzino()
r, v = jack(p, CHIESTO, GUARDA, *giro("CT-118", "41")[:5], clicca("Annulla"), clicca("Salva"), "Fatto CT-118.")
ver(FATTI == [("CT-118", "41")] and any(x.startswith("NON CLICCATO: prima salva") and "«Giacenza» = «41»" in x for x in visti(v)), "«Annulla» con la giacenza cambiata non parte: si dice di salvare", [x[:300] for x in visti(v)][-2:])
p = Magazzino()
r, v = jack(p, CHIESTO, GUARDA, *giro("CT-118", "99")[:5], clicca("Annulla"), clicca("Annulla"), "Avevo sbagliato.")
ver(p.aperta is None and not FATTI, "se aveva sbagliato, la seconda volta «Annulla» parte")
p = Magazzino()
r, v = jack(p, "nel programma del magazzino apri CT-118, metti 41 per vedere come viene e poi annulla, non salvare", GUARDA, *giro("CT-118", "41")[:5], clicca("Annulla"), "Fatto, non ho salvato niente.")
ver(p.aperta is None and not FATTI, "se ha chiesto lui di annullare, «Annulla» parte subito", [x[:200] for x in visti(v)][-1:])
p = Magazzino()
r, v = jack(p, CHIESTO, GUARDA, *giro("CT-118", "41")[:4], clicca("Annulla"), "Niente da cambiare.")
ver(p.aperta is None, "una scheda solo guardata si chiude senza storie")

# ---- cerca il prossimo con la scheda di prima ancora aperta: gli si dice che cosa manca
p = Magazzino()
r, v = jack(p, CHIESTO, GUARDA, *giro("CT-118", "41")[:5], scrivi("Codice articolo", "CT-205"), clicca("Salva"), "Fatto CT-118.")
ver(any("non l'hai salvato. Premi «Salva»" in x for x in visti(v)) and FATTI == [("CT-118", "41")], "un campo che qui non c'e': la scheda davanti e' da salvare", [x[:400] for x in visti(v)][-2:])

# ---- lo stesso in un sito: il gestionale che si apre nel browser
class NelSito(Magazzino):
    def pagina(self):
        righe = super().pagina().split("\n")[1:]
        dove = f"articoli/{self.aperta}" if self.aperta else "articoli"
        return (f"Browser di Jack, mano 1: «{'Scheda ' + self.aperta if self.aperta else 'Magazzino'} - Verdolini» (https://magazzino.test/{dove}). Usa questi numeri con pc_browser_clicca (mano 1):\n"
                + "\n".join(r.replace("voce di elenco: ", "link: ") for r in righe))

    def fai(self, azione, a):
        if azione not in ("browser_scrivi", "browser_clicca"):
            return self.pagina()
        detto = super().fai(azione.replace("browser_scrivi", "schermo_scrivi_testo").replace("browser_clicca", "schermo_clicca_elemento"), a)
        return detto.replace("davanti adesso c'e' un'altra finestra,", "adesso sei su")


SCRIVI = lambda campo, testo: [("pc_browser_scrivi", {"testo": testo, "nome": campo, "sostituisci": True, "mano": 1})]
CLICCA = lambda nome: [("pc_browser_clicca", {"nome": nome, "mano": 1})]
CHIESTO_SITO = CHIESTO.replace("nel programma del magazzino", "sul sito magazzino.test")
p = NelSito()
r, v = jack(p, CHIESTO_SITO, [("pc_browser_apri", {"url": "https://magazzino.test/articoli"})], SCRIVI("Codice articolo", "CT-118"), CLICCA("Cerca"), CLICCA("CT-118"), CLICCA("Apri scheda"), SCRIVI("Giacenza", "41"), CLICCA("Salva"),
            SCRIVI("Codice articolo", "CT-205"), SCRIVI("Giacenza", "48"), CLICCA("Salva"), "Fatto CT-118 e CT-205, CT-305 manca ancora.")
ver(FATTI[:2] == [("CT-118", "41"), ("CT-205", "48")] and any("gli stessi gesti di «CT-118»" in x for x in visti(v)), "in un sito e' uguale", (FATTI, p.gesti, [x[:500] for x in visti(v)][-3:]))

# ---- pezzi strani
for strano in ({}, {"nome": None, "testo": "x"}, {"nome": "Codice", "testo": None}, {"nome": ["a"], "testo": "CT-1"}, {"nome": "Codice", "testo": "x" * 5000}, None, "x"):
    ver(G.fila({"messages": [{"role": "assistant", "tool_calls": [{"id": "1", "function": {"name": "pc_passi", "arguments": "[1]"}}]}, {"role": "tool", "tool_call_id": "1", "content": "ok"}]}, "pc_scrivi_testo", strano) is None, f"regge {str(strano)[:30]}")
esci()
