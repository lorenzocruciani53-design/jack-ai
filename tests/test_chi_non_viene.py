"""Nel foglio per il ristorante non ci va chi ha detto di no; e «Ho creato il Word» detto da Jack non è una richiesta (1/1/2027)."""
from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

from app import chi_non_viene as N, documento_chiesto as D

PER_LORO = "Sabato facciamo la festa di Zeno e devo mandare al ristorante un foglio coi tavoli. Me lo fai in Word? Solo chi viene."
SCRIVE = {"azione": "scrivi", "file": "Documenti/tavoli.docx"}


def ferma(testo, chiesto=PER_LORO, **altro):
    return N.fermo({}, {**SCRIVE, "testo": testo, **altro}, chiesto)


for riga in ("Intolleranza al lattosio: Mia (tavolo 2, non viene)", "- Famiglia Sarti (2 adulti) - non vengono", "Ada Corti, assente", "Tavolo 3: Piero (ha disdetto)", "- Gino Valli (ha detto di no)", "Nora (non ci sarà)", "Rina and Tom (not coming)", "- Mia intollerante al lattosio non viene (Tavolo 2)", "Mia, intollerante al lattosio non viene (Tavolo 2)", "- Zio Alvaro non viene"):
    ver("chi non viene" in ferma(f"Tavoli per sabato\nTavolo 1: Nonni Galli, 2 adulti\n{riga}"), f"si ferma: {riga}")
for riga in ("Chi non viene avvisi entro venerdì", "Tavolo 2: Mia, intollerante al lattosio", "Ugo (allergico alle noci, non mangia pesce)", "Il dolce non viene servito prima delle 16", "Non ci saranno musica e balli", "Sala Verde (non viene usata la terrazza)", "Assenti: nessuno", "Domenica il parroco non ci sarà", "- Se piove la banda non verrà", "- Chi non viene", "Il pane non viene (dal forno)"):
    ver(not ferma(f"Tavoli per sabato\nTavolo 1: Nonni Galli, 2 adulti\n{riga}"), f"tace: {riga}", ferma(f"Tavoli\n{riga}"))
RIGA = "Ada Corti, assente"
for chiesto in ("Fammi in Word il foglio presenze da mandare alla scuola, segna anche chi è assente", "Prepara per il mister la lista con chi viene e chi non viene", "Scrivi il verbale da mandare ai soci e metti gli assenti", "Fammi un foglio per me coi tavoli della festa"):
    ver(not ferma(RIGA, chiesto), f"tace: {chiesto}", ferma(RIGA, chiesto))
ver(ferma(RIGA, "Devo mandare al ristorante il foglio coi tavoli, fammelo in Word. Quelli che hanno detto di no non metterli."), "«non metterli» non è volerli scritti")
ver(ferma("", tabella=[["Chi", "Tavolo"], ["Mia (non viene)", "2"]]), "anche nelle tabelle")
s = {}
ver(N.fermo(s, {**SCRIVE, "testo": RIGA}, PER_LORO) and not N.fermo(s, {**SCRIVE, "testo": RIGA}, PER_LORO), "una volta sola")
import time  # noqa: E402

for t in ("(" * 200_000, "a, " * 70_000, "non " * 50_000, "A" * 200_000):
    i = time.perf_counter()
    ferma(t)
    ver(time.perf_counter() - i < .8, f"non si impunta: {t[:6]}", time.perf_counter() - i)

pulita()
r, volte = jack(PER_LORO, [("pc_file_cambia", {**SCRIVE, "testo": "Tavoli per sabato\nTavolo 1: Nonni Galli, 2 adulti\nLattosio: Mia (tavolo 2, non viene)"})], [("pc_file_cambia", {**SCRIVE, "testo": "Tavoli per sabato\nTavolo 1: Nonni Galli, 2 adulti"})], "Ho fatto il foglio coi tavoli.")
import docx  # noqa: E402

dentro = "\n".join(p.text for p in docx.Document(DOC / "tavoli.docx").paragraphs)
ver("Galli" in dentro and "Mia" not in dentro, "giro intero: la riga di chi non viene se ne va", dentro)

DETTO = "Ho creato il Word: `Documenti/Tavoli festa Zeno.docx`.\n\nVuoi che lo stampi adesso per portarlo al ristorante?"
st = lambda dopo, prima: {"chiesto": dopo, "user_message": dopo, "detti_prima": [("user", PER_LORO), ("assistant", prima)], "fatti_pc": []}  # noqa: E731
ver(not D.verita(st("Sì, procedi.", DETTO), "Non c'è una stampante collegata.", f"{DETTO}\nSì, procedi."), "«Ho creato il Word» è un resoconto, non una richiesta", D.verita(st("Sì, procedi.", DETTO), "Non c'è.", f"{DETTO}\nSì, procedi."))
OFFRE = "Vuoi che ti prepari un documento Word coi tavoli?"
ver(D.manca(st("Sì, procedi.", OFFRE), "Ecco i tavoli: uno, due e tre.", f"{OFFRE}\nSì, procedi."), "un'offerta accettata resta una richiesta")
fine()
