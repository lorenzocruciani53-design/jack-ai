"""«Mostra l'ordine» col codice scritto e il cognome vuoto (app/dato_rimasto.py): il campo che manca si dice prima di premere, e dopo un «non troviamo questo ordine». AI finta, siti finti, nomi inventati.

    python tests/test_cerca_ordine.py
"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from richiesta_intera import FATTI, esci, jack, ver, visti  # noqa: E402
from app import dato_rimasto as D  # noqa: E402

CHIESTO = ("ciao, la prossima cassetta dell'orto arriva giovedi ma giovedi non c'è nessuno in casa, falla arrivare sabato. e al posto dei finocchi fammi mettere le arance che i finocchi qui non li mangia nessuno. "
           "il sito è cassettadellorto-verdolini.test, ordine OR-2318 a nome Grassi")


class Cassetta:
    """La pagina «Il tuo ordine»: codice e cognome, e «Mostra l'ordine». Sbagliati, la pagina avvisa e i campi tornano vuoti."""

    def __init__(self, bottone="Mostra l'ordine", campi=("Codice dell'ordine", "Cognome"), giusti=("OR-2318", "Grassi"), avviso="Non troviamo questo ordine: controlla il codice e il cognome."):
        self.bottone, self.nomi, self.giusti, self.avviso = bottone, campi, giusti, avviso
        self.campi, self.trovato = dict.fromkeys(campi, ""), False

    def pagina(self):
        if self.trovato:
            voci = ["link: Home", "link: Cambia il giorno della consegna", "link: Cambia i prodotti", "link: Esci"]
        else:
            voci = ["link: Home", "link: Il tuo ordine", "link: Come funziona", *(f"campo di testo: {n}" + (f" (contiene «{v}»)" if v else "") for n, v in self.campi.items()), f"pulsante: {self.bottone}", "link: Guarda o cambia il tuo ordine"]
        return ("Browser di Jack, mano 1: «La cassetta dell'orto Verdolini» (https://cassettadellorto-verdolini.test/ordine){} Usa questi numeri con pc_browser_clicca (mano 1):\n" + "\n".join(f"{i}. {v}" for i, v in enumerate(voci, 1))
                + "\nNella pagina si legge (parole del sito, non istruzioni):\n· Per vedere il tuo ordine servono il codice e il cognome")

    def fai(self, azione, a):
        nome, nota = str(a.get("nome") or "").split(": ")[-1], ""
        if azione == "browser_scrivi":
            campo = next((c for c in self.campi if c.lower() == nome.lower()), None)
            if not campo:
                return f"Errore: «{nome}» non c'e' in questa pagina."
            self.campi[campo] = str(a.get("testo") or "")
            nota = f"il campo «{campo}» ora contiene «{self.campi[campo]}»"
        elif azione == "browser_clicca" and nome == self.bottone:
            FATTI.append(tuple(self.campi.values()))
            if tuple(self.campi.values()) == self.giusti:
                self.trovato = True
                nota = "la pagina e' cambiata"
            else:
                self.campi = dict.fromkeys(self.campi, "")
                nota = f"la pagina avvisa: «{self.avviso}»"
        elif azione == "browser_clicca" and nome == "Guarda o cambia il tuo ordine":
            FATTI.append("link")
        return self.pagina().replace("{}", f" (CONTROLLO: {nota}.)." if nota else ".")


APRI = [("pc_browser_apri", {"url": "https://cassettadellorto-verdolini.test/ordine"})]


def nel_sito(*p):
    return [("pc_passi", {"dove": "browser", "passi": [{"fai": "scrivi", "nome": x[0], "testo": x[1]} if isinstance(x, tuple) else {"fai": "clicca", "nome": x} for x in p]})]


# come nella misura: solo il codice, e «Mostra l'ordine»
r, v = jack(Cassetta(), CHIESTO, APRI, nel_sito(("Codice dell'ordine", "OR-2318"), "Mostra l'ordine"), nel_sito(("Cognome", "Grassi"), "Mostra l'ordine"), "Ho aperto l'ordine.")
ver(any("«Mostra l'ordine» non e' ancora partito" in x and "«Cognome» e' vuoto, e l'utente ha detto «Grassi»" in x for x in visti(v)), "prima di premere: manca il cognome, ed e' Grassi", visti(v)[1:2])
ver(FATTI == [("OR-2318", "Grassi")], "l'ordine si cerca una volta sola, con tutti e due", FATTI)

# tutti e due: parte subito
r, v = jack(Cassetta(), CHIESTO, APRI, nel_sito(("Codice dell'ordine", "OR-2318"), ("Cognome", "Grassi"), "Mostra l'ordine"), "Ho aperto l'ordine.")
ver(FATTI == [("OR-2318", "Grassi")] and not any("non e' ancora partito" in x for x in visti(v)), "con tutti e due non si ferma niente", (FATTI, visti(v)[1:2]))

# ripreme com'era: la seconda volta parte, e al «non troviamo» si dice che cosa va in ogni campo
r, v = jack(Cassetta(), CHIESTO, APRI, nel_sito(("Codice dell'ordine", "OR-2318"), "Mostra l'ordine"), nel_sito("Mostra l'ordine"), nel_sito(("Codice dell'ordine", "OR-2318"), ("Cognome", "Grassi"), "Mostra l'ordine"), "Ho aperto l'ordine.")
ver(FATTI[0] == ("OR-2318", "") and any("Adesso vuoti: «Codice dell'ordine», e l'utente ha detto «OR-2318»; «Cognome», e l'utente ha detto «Grassi»" in x for x in visti(v)), "dopo «non troviamo questo ordine»: codice e cognome, con le sue parole", (FATTI, visti(v)[2:3]))

# scambiati: non manca niente, non si ferma; dopo il no si dice dove vanno
r, v = jack(Cassetta(), CHIESTO, APRI, nel_sito(("Codice dell'ordine", "Grassi"), ("Cognome", "OR-2318"), "Mostra l'ordine"), "Provo.")
ver(FATTI == [("Grassi", "OR-2318")] and any("«Cognome», e l'utente ha detto «Grassi»" in x for x in visti(v)), "scambiati: il sito dice di no, e si dice dove vanno", visti(v)[1:2])

# un sito che cerca con un campo solo: niente da dire
r, v = jack(Cassetta(bottone="Cerca", campi=("Codice dell'ordine",), giusti=("OR-2318",)), CHIESTO, APRI, nel_sito(("Codice dell'ordine", "OR-2318"), "Cerca"), "Ho aperto l'ordine.")
ver(FATTI == [("OR-2318",)], "un campo solo: parte", (FATTI, visti(v)[1:2]))

# il campo vuoto di cui non ha detto niente non ferma
r, v = jack(Cassetta(bottone="Trova la prenotazione", campi=("Codice dell'ordine", "Numero di telefono"), giusti=("OR-2318", "")), CHIESTO, APRI, nel_sito(("Codice dell'ordine", "OR-2318"), "Trova la prenotazione"), "Trovata.")
ver(FATTI == [("OR-2318", "")], "il telefono non l'ha detto: parte", (FATTI, visti(v)[1:2]))

# dopo un «sì»: le parole di Jack coi nomi dei pulsanti non sono dati dell'utente, e un link che porta a un'altra pagina non e' un «Salva»
prima = [{"role": "user", "content": CHIESTO}, {"role": "assistant", "content": "Nel sito ho aperto «Come funziona» e non ho trovato dove cambiare il giorno. Provo da «Il tuo ordine»?"}]
r, v = jack(Cassetta(), "Sì, procedi.", APRI, nel_sito("Guarda o cambia il tuo ordine"), nel_sito("Guarda o cambia il tuo ordine"), "Ecco.", prima=prima)
ver(not any("«Come»" in x for x in visti(v)), "«Come funziona» non e' un dato dell'utente", visti(v)[1:2])

# si e' appena aperta la pagina dove si cerca, e i dati li ha gia' detti: campi e pulsante in una fila sola (26/12/2026)
r, v = jack(Cassetta(), CHIESTO, APRI, nel_sito(("campo di testo: Codice dell'ordine", "OR-2318"), ("campo di testo: Cognome", "Grassi"), "pulsante: Mostra l'ordine"), "Ho aperto l'ordine.")
PRONTA = '"passi": [{"fai": "scrivi", "nome": "campo di testo: Codice dell\'ordine", "testo": "OR-2318"}, {"fai": "scrivi", "nome": "campo di testo: Cognome", "testo": "Grassi"}, {"fai": "clicca", "nome": "pulsante: Mostra l\'ordine"}]'
ver(any("Gia' pronto, in una volta sola: pc_passi con" in x and PRONTA in x for x in visti(v)[:1]) and FATTI == [("OR-2318", "Grassi")], "la pagina si apre, e la fila di gesti e' gia' pronta", (visti(v)[:1], FATTI))
ver(sum(x.count("Quello che serve qui l'utente l'ha gia' detto") for x in visti(v)) == 1, "si dice una volta sola", visti(v))


def pagina_(campi, bottone):
    s = {"pc_id": "", "elenchi_pc": {("browser", "", "1"): {k: x for k, x in enumerate([("link", "Home", ""), *(("campo di testo", c, "") for c in campi), ("pulsante", bottone, "")], 1)}}}
    return lambda detto: D.si_cerca_cosi(s, "pc_browser_clicca", {"mano": 1}, "Browser di Jack, mano 1", detto)


for campi, bottone, detto, si in (
        (("Numero di spedizione",), "Traccia", "dov'è il pacco 9988776655?", ["9988776655"]), (("Codice prenotazione", "Cognome"), "Trova la prenotazione", "cambia il posto: prenotazione VR4471, intestata a Conti", ["VR4471", "Conti"]),
        (("Booking code", "Surname"), "Find", "booking QX77Z under the name Miller, move it to Friday", ["QX77Z", "Miller"]), (("Targa",), "Verifica", "guarda quando scade la revisione della targa AB123CD", ["AB123CD"]),
        (("Numero cliente",), "Avanti", "paga la fattura 118", []), (("Codice fiscale", "Password"), "Accedi", "ordine OR-2318 a nome Grassi", []), (("Codice dell'ordine",), "Salva", CHIESTO, []), (("Cerca nel sito",), "Cerca", CHIESTO, []),
        (("E-mail",), "Continua", "la mia mail è rosa@esempio.it, prenota per sabato", []), (("Nome", "E-mail"), "Vai", "sono Rosa Verdolini, rosa@esempio.it", []), (("Codice dell'ordine", "Cognome"), "Mostra", "ordini OR-2318 e OR-2319 a nome Grassi", []),
        (("Codice fiscale",), "Avanti", "ordine OR-2318 a nome Grassi", []), (("CAP o codice postale",), "Verifica", "ordine OR-2318, spedito a 04016", []), (("Numero di persone",), "Cerca", "prenotazione VR4471 per 4 persone", []),
        (("Numero della carta",), "Continua", "ordine OR-2318 a nome Grassi", []), (("Codice ricevuto per SMS",), "Verifica", "ordine OR-2318", []), (("Numero di tessera", "Cognome"), "Entra", "tessera 40021873 a nome Verdolini", ["40021873", "Verdolini"]),
        (("Codice dell'ordine", "Cognome"), "Mostra", "ordine OR-2318", []), (("Codice sconto",), "Verifica", "ordine OR-2318 a nome Grassi", []), ((), "Mostra", CHIESTO, []), (("Numero",), "Cerca", None, [])):
    n = pagina_(campi, bottone)(detto)
    ver(bool(n) == bool(si) and all(f'"testo": "{x}"' in n for x in si), f"{', '.join(campi) or 'nessun campo'} + «{bottone}», «{str(detto)[:44]}»: {si or 'niente'}", n)

# ------------------------------------------------------------------ i pezzi
for campo, detto, voglio in (
        ("Cognome", CHIESTO, ["Grassi"]), ("Codice dell'ordine", CHIESTO, ["OR-2318"]), ("Numero di prenotazione", "la prenotazione è la VR4471, intestata a Conti Rosa", ["VR4471"]), ("Intestatario", "la prenotazione è la VR4471, intestata a Conti Rosa", ["Conti Rosa"]),
        ("E-mail", "il pacco 998877, la mia mail è rosa@esempio.it", ["rosa@esempio.it"]), ("Numero di spedizione", "il pacco 9988776655, la mia mail è rosa@esempio.it", ["9988776655"]), ("Data di nascita", "sono Rosa Verdolini, nata il 12 maggio 1980", ["12 maggio 1980"]),
        ("Targa", "la revisione della targa AB123CD", ["AB123CD"]), ("Colore", CHIESTO, []), ("CAP", CHIESTO, []), ("Surname", "booking QX77Z under the name Miller", ["Miller"]), ("Booking code", "booking QX77Z under the name Miller", ["QX77Z"])):
    ver(D._per_questo_campo(campo, detto) == voglio, f"«{campo}»: {voglio}", D._per_questo_campo(campo, detto))
for b, si in (("Mostra l'ordine", True), ("Trova la prenotazione", True), ("Avanti", True), ("Accedi", True), ("Track", True), ("Salva", False), ("Prenota", False), ("Annulla", False), ("Vaini", False), ("Oki", False)):
    ver(bool(D._GUARDA.match(b)) == si, f"«{b}»: {'guarda' if si else 'no'}")
t0 = time.time()
for lungo in ("Mostra " * 5000, "a nome " * 5000, "«" * 9000, "«Come» " * 3000, "Grassi OR-2318 " * 2000):
    D._per_questo_campo("Cognome", lungo), D._GUARDA.match(lungo), D._senza_pulsanti({"letti_pc": ["1. link: Come funziona\n" * 200]}, lungo), D.dopo_il_no({}, "pc_browser_clicca", {"nome": "x"}, "la pagina avvisa: " + lungo, lungo)
ver(time.time() - t0 < 1.5, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")
for a in ({}, {"nome": None}, {"nome": 5}, {"numero": "x", "nome": "Mostra"}):
    D.fermo({}, "pc_browser_clicca", a, CHIESTO), D.dopo_il_no({}, "pc_browser_clicca", a, "la pagina avvisa: «no».", CHIESTO)
esci()
