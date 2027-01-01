"""«Abito in via dei Glicini 27: che cosa passano a prendere, e in che sera lo metto fuori?» (1/1/2027): un documento pieno di regole, e la risposta d'istinto era quella di un'altra zona."""
import time

from casa_finta import DOC, RIGA, fine, jack, pulita, ver
from app import con_calma as C

CARTA = """COMUNE DI BORGO VECCHIO
I sacchi si mettono fuori la sera prima del giorno della raccolta, dalle 20 in poi.
Via dei Glicini, numeri pari: zona A
Via dei Glicini, numeri dispari: zona C
ZONA A
Umido: martedì e venerdì
Secco: un lunedì sì e uno no. 4 e 18 gennaio
ZONA C
Umido: lunedì e giovedì
Secco: un martedì sì e uno no. 12 e 26 gennaio
Nei giorni di festa i camion non passano: la raccolta del 6 gennaio si fa sabato 9 gennaio."""
CHIEDE = "Ho il foglio del Comune, rifiuti.txt nei Documenti. Io abito in via dei Glicini 27. Mi dici che cosa passano a prendere la settimana da lunedì 4 a sabato 9 gennaio, e in che sera lo devo mettere fuori?"
LEGGE = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/rifiuti.txt"]})]
ISTINTO = "Abiti in zona C. Lunedì 4 passa il secco: mettilo fuori domenica 3 dalle 20. Giovedì 7 passa l'umido: mettilo fuori mercoledì 6 dalle 20."
GIUSTA = "Abiti in zona C. Lunedì 4 e giovedì 7 passa l'umido: mettilo fuori domenica 3 e mercoledì 6, dalle 20. Il secco quella settimana non passa."


def prova(risposta, calma, testo=CARTA, chiede=CHIEDE):
    pulita()
    (DOC / "rifiuti.txt").write_text(testo, encoding="utf-8")
    sentite = []

    def riga(messaggi, *a, **k):
        if "LA DOMANDA DELL'UTENTE:" in str(messaggi[-1]["content"]):
            sentite.append((messaggi, k))
            return calma
        return None
    RIGA[0] = riga
    return jack(chiede, LEGGE, risposta)[0]["reply"], sentite


r, sentite = prova(ISTINTO, GIUSTA)
ver("Il secco quella settimana non passa" in r and "Lunedì 4 passa il secco" not in r, "vale la risposta ragionata", r)
ver(len(sentite) == 1 and "ZONA C" in str(sentite[0][0]) and "Glicini 27" in str(sentite[0][0]) and ISTINTO[:30] not in str(sentite[0][0]), "una domanda a parte, coi documenti e senza la risposta di prima")
ver(sentite[0][1].get("pensa") == C.PENSA, "col tempo di pensarci", sentite[0][1])
r, _ = prova(GIUSTA, "Sei in zona C. L'umido passa lunedì 4 e giovedì 7: fuori domenica 3 e mercoledì 6, dalle 20. Niente secco.")
ver(r.startswith("Sei in zona C."), "gli stessi giorni possono stare accanto alla cosa sbagliata: vale sempre quella ragionata", r)
r, _ = prova(ISTINTO + "\n\n---\n\n```suggerimenti\n- Mettilo nel calendario\n```", GIUSTA)
ver("Il secco quella settimana non passa" in r and "```suggerimenti\n- Mettilo nel calendario\n```" in r and "---" not in r, "le proposte in fondo restano", r)
r, sentite = prova(GIUSTA.replace("7 passa", "7, e anche venerdì 8, passa") + "\n\n---\n\n```scelta\nVuoi che ti prepari un promemoria?\n- Sì\n- No, va bene così\n```", GIUSTA)
ver(len(sentite) == 1 and "venerdì 8" not in r and "```scelta\nVuoi che ti prepari un promemoria?" in r, "anche con una proposta a pulsanti in fondo", r)
ver(not prova("Le vie dei Glicini sono due.\n\n```scelta\nQuale è la tua?\n- Numeri pari\n- Vicolo\n```", GIUSTA)[1], "se chiede davvero non si ripensa")
for storta in ("NON BASTA", "", None, "<think>boh", "Non ho trovato il documento.", "Quale via?"):
    ver(prova(ISTINTO, storta)[0].startswith("Abiti in zona C. Lunedì 4 passa il secco"), f"se non risponde bene resta la prima: {storta!r}")
ver(not prova("Il foglio parla della raccolta dei rifiuti del comune di Borgo Vecchio, zona per zona.", GIUSTA, chiede="Che cos'è il file rifiuti.txt che ho nei Documenti?")[1], "«che cos'è questo file» non ha un caso suo da cercare")
ver(not prova("Costa 12 euro al mese, e si paga il primo di ogni mese in negozio.", GIUSTA, testo="Abbonamento\nCosta 12 euro al mese.\nSi paga in negozio.\n" + "Il negozio è in centro.\n" * 12, chiede="Mi dici quanto costa il mio abbonamento? È in rifiuti.txt nei Documenti.")[1], "senza regole si risponde e basta")
base = {"luogo_pc": {"pc": "p"}, "documenti_letti": {"Documenti/rifiuti.txt": CARTA}, "messages": [{"role": "user", "content": CHIEDE}], "chiesto": CHIEDE}
ver(C.serve(dict(base), ISTINTO), "serve", "")
ver(not C.serve({**base, "con_calma": True}, ISTINTO) and not C.serve({**base, "documenti_letti": {"a.xlsx": CARTA}}, ISTINTO) and not C.serve({**base, "documenti_letti": {"a.txt": CARTA * 200}}, ISTINTO), "una volta sola, non sui fogli, non su un libro intero")
inizio = time.process_time()
C.serve({**base, "documenti_letti": {"a.txt": ("se il entro 3 dopo un a a a " * 40 + "\n") * 30}}, ISTINTO)
ver(time.process_time() - inizio < 1.0, "svelto", time.process_time() - inizio)
# Ci ha gia' ripensato: il revisore che va d'istinto non ci mette piu' le mani (1/1/2027: aveva tolto il vaccino che mancava)
import asyncio  # noqa: E402

from app import ai_router as AR, ragionamento  # noqa: E402

chiesti = []


async def _rovina(*a, **k):
    chiesti.append(1)
    return "Il vaccino della tosse va bene."
vero, ragionamento.secondo_parere = ragionamento.secondo_parere, _rovina
for segno, quante in (("fatto", 0), (True, 1), (None, 1)):
    chiesti.clear()
    st = {"profonda": True, "user_message": CHIEDE, "messages": [], "passi": [], **({"con_calma": segno} if segno else {})}
    r = asyncio.run(AR._secondo_parere(st, "Manca il vaccino della tosse, fatto l'8 novembre 2025: va rifatto entro il 20 gennaio."))
    ver(len(chiesti) == quante and (r.startswith("Manca") or quante), f"revisore con «con_calma» = {segno!r}: {quante} volte", (len(chiesti), r))
ragionamento.secondo_parere = vero
for torna, atteso in (("Manca la tosse.", True), ("Va bene cosi'.", False)):
    st = {"con_calma": None}
    vera, C._ripensaci = C._ripensaci, lambda *a, t=torna: asyncio.sleep(0, t)
    asyncio.run(C.ripensaci(st, "Va bene cosi'.", "", None))
    C._ripensaci = vera
    ver(C.ragionata(st) == atteso, f"si segna solo se la risposta e' cambiata: {torna}")
fine()
