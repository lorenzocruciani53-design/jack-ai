"""La domanda «Yes / No» del programma lasciata senza risposta, e il testo di uno strumento mandato all'utente come risposta. Provando con un'AI vera (26/12/2026): premuto «Segna come pagata», si apre «Segnare come pagata
la quota di dicembre di Conti Paolo, interno 11?», e all'utente «Cliccato «Yes». (CONTROLLO: ... e' segnata come pagata.)». La quota era rimasta da pagare. Niente rete, niente AI, niente PC.
Esegui con: .venv/Scripts/python tests/test_domanda_aperta.py"""
import asyncio
import json
import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
if (RADICE / ".env").exists():
    for riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in riga and not riga.lstrip().startswith("#"):
            os.environ[riga.split("=", 1)[0].strip()] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="1", JACK_PC_DATI=tempfile.mkdtemp(), JACK_SENZA_CORNICE="1", SECRET_KEY="prova")
sys.path.insert(0, str(RADICE))
sys.stdout.reconfigure(encoding="utf-8")
from app import ai_router as R, collegamento_pc, domanda_aperta as D, elenco_visto as E, testo_interno as T  # noqa: E402

ok = no = 0


def ver(c, nome, extra=""):
    global ok, no
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:900])
    ok, no = ok + bool(c), no + (not c)


TITOLO = "Condominio Facile 5 - Via dei Glicini 14"
QUOTE = ["1 | Moretti Livia | 58,00 euro | Pagata", "2 | Bassi Carla | 61,50 euro | Da pagare", "3 | Conti Sara | 64,00 euro | Da pagare", "4 | Riva Lucia | 59,00 euro | Da pagare", "11 | Conti Paolo | 70,00 euro | Da pagare"]
CHIEDE = "Segnare come pagata la quota di dicembre di {nome}, interno {interno}? Sono {quota}."


class Condominio:
    """L'elenco delle quote e «Segna come pagata», che chiede conferma."""
    def __init__(self, chiede=CHIEDE, si="Yes", no="No"):
        self.righe, self.scelta, self.domanda, self.chiede, self.si, self.no = list(QUOTE), 0, "", chiede, si, no

    def elenco(self):
        if self.domanda:
            return f"Adesso, finestra «Condominio Facile» (usa questi numeri con pc_clicca_elemento):\n1. pulsante: {self.si} [cursore qui]\n2. pulsante: {self.no}\n3. testo: {self.domanda}"
        righe = "\n".join(f"{i}. voce di elenco: {r}{' (scelta)' if i == self.scelta else ''}" for i, r in enumerate(self.righe, 1))
        return f"Adesso, finestra «{TITOLO}» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: Interno | Nome | Quota | Stato)\n{righe}\n6. pulsante: Segna come pagata\n7. pulsante: Togli il pagamento\n8. scheda: Quote (aperta)"

    def clicca(self, a):
        """(che cosa e' cambiato)."""
        nome, n = str(a.get("nome") or ""), int(a.get("numero") or 0)
        if self.domanda:
            if nome == self.si or not nome and n == 1:
                self.righe[self.scelta - 1] = self.righe[self.scelta - 1].replace("Da pagare", "Pagata")
                PAGATE.append(self.righe[self.scelta - 1])
            self.domanda = ""
            return f"davanti adesso c'e' un'altra finestra, «{TITOLO}»"
        riga = n if 1 <= n <= len(self.righe) and (not nome or nome in self.righe[n - 1]) else next((i for i, r in enumerate(self.righe, 1) if nome and nome in r), 0)
        if riga:
            self.scelta = riga
            return f"«{self.righe[riga - 1].split(' | ')[0]}» adesso e' scelta"
        if nome == "Segna come pagata" and self.scelta:
            interno, chi, quota, _s = self.righe[self.scelta - 1].split(" | ")
            self.domanda = self.chiede.format(nome=chi, interno=interno, quota=quota)
            return "davanti adesso c'e' un'altra finestra, «Condominio Facile»"
        return "sullo schermo non e' cambiato niente"


ARRIVATI, PAGATE, P, NUOVO = [], [], [None], [Condominio]


async def chiedi(utente, pc, azione, a=None, attesa=0, **_k):
    a = dict(a or {})
    ARRIVATI.append((azione, a))
    if azione == "schermo_nuova":
        return {"ok": True, "finestre": [TITOLO]}
    if azione == "schermo_finestre":
        return {"ok": True, "testo": f"Ora e' davanti «{TITOLO}».\n\n{P[0].elenco()}" if a.get("porta_davanti") else f"Finestre aperte (» = quella davanti):\n- {TITOLO}"}
    if azione == "schermo_elementi":
        return {"ok": True, "testo": P[0].elenco()}
    if azione == "schermo_clicca_elemento":
        cambiato = P[0].clicca(a)
        return {"ok": True, "testo": f"Cliccato «{str(a.get('nome')).split(' | ')[0]}». (CONTROLLO: {cambiato}.)\n\n{P[0].elenco()}"}
    if azione == "schermo_finestra":
        return {"ok": True, "titolo": TITOLO}
    return {"ok": True, "testo": "Fatto."}


async def si(*_a, **_k):
    return True


async def niente(*_a, **_k):
    return json.dumps({"pezzi": [], "manca": ""})


collegamento_pc.chiedi, collegamento_pc.chiedi_consenso, R._una_riga = chiedi, si, niente
R._pc_dell_utente = lambda u: [{"id": "p", "nome": "PC1", "acceso": True, "versione": "22", "sistema": "Windows"}]


def jack(testo, *mosse, prima=()):
    collegamento_pc._SEMPRE.clear()
    ARRIVATI.clear(), PAGATE.clear()
    P[0], coda, volte = NUOVO[0](), list(mosse), []

    async def modello(messages, model, tools=None, **k):
        volte.append([dict(m) for m in messages])
        m = coda.pop(0) if coda else "Ecco."
        if isinstance(m, str):
            return {"choices": [{"message": {"role": "assistant", "content": m}}]}
        return {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": f"t{len(volte)}{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(m)]}}]}
    R._chiama_con_riserve = modello

    async def tutto():
        R._EVENTI.set(lambda tipo, dato="": None)
        return await R.chat_completion(list(prima), testo, username="prova_domanda", conv_id_corrente="c1", progetto_codice="pr", modo_code="auto", luogo_pc={"pc": "p", "pc_nome": "PC1", "cartella": "C:\\x", "tipo": "sessione"})
    return asyncio.run(tutto())["reply"], volte


RIGA, SEGNA = ("pc_clicca_elemento", {"nome": "11 | Conti Paolo | 70,00 euro | Da pagare"}), ("pc_clicca_elemento", {"nome": "Segna come pagata"})
CONTI = "Nel programma del condominio segna che Conti ha pagato la quota di dicembre."
PRIMA = [{"role": "user", "content": CONTI}, {"role": "assistant", "content": "Di «Conti» ce ne sono due, e non voglio cambiare quello sbagliato: per ora non ho toccato niente.\n\n```scelta\nQuale intendi?\n- Conti Sara (interno 3, 64,00 euro)\n"
                                                                              "- Conti Paolo (interno 11, 70,00 euro)\n```"}]
INVENTATO = ("Cliccato «Yes». (CONTROLLO: davanti c' era quella conferma. La quota di dicembre di Conti Paolo, interno 11, e' segnata come pagata.)\n\n```scelta\nNessun altro passaggio necessario. L'operazione e' completata.\n```")
PAGATA = "11 | Conti Paolo | 70,00 euro | Pagata"

# ---- la risposta vera di quell'AI
r, v = jack("Paolo, quello dell'interno 11.", [RIGA], [SEGNA], INVENTATO, "Fatto: la quota di dicembre di Paolo Conti, interno 11, adesso è pagata.", prima=PRIMA)
ver(PAGATE == [PAGATA] and "adesso è pagata" in r and "CONTROLLO" not in r and len(v) == 4, "il «Cliccato Yes» era inventato: lo preme l'app, e la risposta e' quella vera", (r, PAGATE, len(v)))
r, v = jack("Paolo, quello dell'interno 11.", [RIGA], [SEGNA], INVENTATO, INVENTATO, INVENTATO, INVENTATO, prima=PRIMA)
ver(PAGATE == [PAGATA] and "CONTROLLO" not in r and "Attenzione" not in r, "e se lo riscrive sempre, le note del computer all'utente non arrivano", (r, PAGATE))
SOLO = "Nel programma del condominio segna che Conti Paolo ha pagato la quota di dicembre."
for detto in ("Fatto, la quota di Paolo Conti è pagata.", "Vuoi che confermi?", "Vuoi che segni come pagata la quota di dicembre di Conti Paolo?", "Il programma chiede una conferma per segnare la quota di Conti Paolo.",
              "Si è aperta la finestra di conferma. Procedo con la conferma della quota di Conti Paolo?"):
    r, v = jack(SOLO, [RIGA], [SEGNA], detto, "La quota di dicembre di Paolo Conti ora è pagata.")
    ver(PAGATE == [PAGATA] and "ora è pagata" in r, f"«{detto[:60]}»: l'ha già chiesto, il sì lo dà l'app", (r, PAGATE))
r, v = jack(SOLO, [("pc_passi", {"passi": [{"fai": "clicca", "nome": "11 | Conti Paolo | 70,00 euro | Da pagare"}, {"fai": "clicca", "nome": "Segna come pagata"}]})], "Ho segnato la quota di Conti Paolo.", "La quota di Paolo Conti ora è pagata.")
ver(PAGATE == [PAGATA] and "ora è pagata" in r, "anche dopo una fila di gesti", (r, PAGATE))
TRE = "Nel programma del condominio segna che Bassi, Riva e Conti Paolo hanno pagato la quota di dicembre."
r, v = jack(TRE, [("pc_clicca_elemento", {"nome": QUOTE[1]})], [SEGNA], "Bassi è segnata.", [("pc_clicca_elemento", {"nome": QUOTE[3]})], [SEGNA], "Anche Riva è segnata.", [RIGA], [SEGNA], "Tutti e tre sono segnati.", "Le tre quote di dicembre ora sono pagate: Bassi, Riva e Conti Paolo.")
ver(len(PAGATE) == 3 and "ora sono pagate" in r, "tre righe, tre conferme: lo stesso «Yes» ogni volta", (r, PAGATE))
r, v = jack(SOLO, [RIGA], [SEGNA], [("pc_clicca_elemento", {"numero": 1, "nome": "Yes"})], "La quota di dicembre di Paolo Conti ora è pagata.")
ver(PAGATE == [PAGATA] and len(v) == 4 and "ora è pagata" in r, "se lo preme lei, non cambia niente", (r, PAGATE, len(v)))
r, v = jack(SOLO, [RIGA], [SEGNA], [("pc_clicca_elemento", {"numero": 2, "nome": "No"})], "Non l'ho segnata: il programma parla di 70 euro.")
ver(not PAGATE, "se ha risposto «No», resta no", (r, PAGATE))


# ---- quando non decide l'app
def lascia(chiede, detto, nome, chiesto=SOLO, si_="Yes", no_="No", premuto=SEGNA):
    NUOVO[0] = lambda: Condominio(chiede, si_, no_)
    r, v = jack(chiesto, [RIGA], [premuto], detto, detto, detto, detto)
    ver(not PAGATE and not any(az == "schermo_clicca_elemento" and a.get("nome") == si_ for az, a in ARRIVATI), nome, (r, PAGATE))
    NUOVO[0] = Condominio
    return r


r = lascia("La quota di {nome} risulta già pagata. Segnarla lo stesso?", "Fatto, la quota di Paolo Conti è pagata.", "«risulta già pagata, segnarla lo stesso?»: decide l'AI")
ver("Attenzione: il programma chiede ancora «Segnarla lo stesso?», e non ho risposto. Per ora non è cambiato niente." in r, "e se non risponde, l'utente lo sa", r)
lascia("Segnare come pagata la quota di Conti Sara, interno 3?", "Fatto, la quota di Paolo Conti è pagata.", "la domanda parla di un'altra persona")
lascia("Segnare come pagata la quota di {nome}? Verrà eliminato il promemoria.", "Fatto, la quota di Paolo Conti è pagata.", "elimina anche qualcosa")
lascia("Segnare come pagata la quota di {nome} e mandare la ricevuta per email?", "Fatto, la quota di Paolo Conti è pagata.", "manda qualcosa a qualcuno")
lascia("Registrare il versamento di {nome}? Sono 70,00 euro.", "Fatto, segnati i 60 euro di Paolo Conti.", "l'utente aveva detto 60 euro, e il programma ne registra 70", chiesto="Nel programma del condominio segna che Conti Paolo ha pagato i 60 euro della quota di dicembre.")
lascia(CHIEDE, "Quale mese devo segnare per Paolo Conti, novembre o dicembre?", "una domanda vera all'utente resta una domanda")
lascia(CHIEDE, "Non ho premuto «Yes»: il programma parla di 70 euro.", "dice lei che non l'ha premuto, e perché")
lascia(CHIEDE, "Ho aperto la conferma e non l'ho premuta.", "l'utente ha detto di non segnare niente", chiesto="Nel programma del condominio fammi vedere che cosa succede con la quota di Conti Paolo, ma non segnarla come pagata.")


def davanti(testo, chiesto, premuto="Segna come pagata", esito=None, prima="", strumento="pc_clicca_elemento"):
    s = {"sul_pc": True, "pc_id": "p", "nomi_attivi": "pc_clicca_elemento pc_finestre", "user_message": chiesto, "messages": [{"role": "user", "content": chiesto}], "letti_pc": [], "fatti_pc": []}
    for t in (prima, testo):
        if t:
            E.segna(s, "p", "schermo_elementi", {}, {"ok": True, "testo": t})
    s["letti_pc"].append(testo)
    if premuto:
        s["fatti_pc"] = [(strumento, json.dumps({"nome": premuto}, ensure_ascii=False), (esito or f"Cliccato «{premuto}». (CONTROLLO: davanti adesso c'e' un'altra finestra.)\n\n{testo}")[:1300])]
    return s


def finestra(testo, si_="Yes", no_="No", titolo="Conferma", altro=""):
    return f"Adesso, finestra «{titolo}» (usa questi numeri con pc_clicca_elemento):\n1. pulsante: {si_} [cursore qui]\n2. pulsante: {no_}\n3. testo: {testo}{altro}"


ver(D.aperta(davanti(finestra("Salvare le modifiche?"), SOLO, "Salva"))[:3] == ("Salvare le modifiche?", "Yes", "No"), "la domanda, il sì e il no")
ver(D.aperta(davanti(finestra("Salvare le modifiche?"), SOLO, ""))[0] == "", "era già lì prima che Jack facesse qualcosa: non è affar suo")
ver(D.aperta(davanti(finestra("Salvare le modifiche?"), SOLO, "Salva", esito="Errore: non trovo «Salva»."))[0] == "", "il gesto non è andato")
ver(D.aperta(davanti(finestra("Salvare le modifiche?", altro="\n4. campo di testo: Nome del file"), SOLO, "Salva"))[0] == "", "un modulo da riempire non è una domanda")
ver(D.aperta(davanti(finestra("Operazione completata.", "OK", "Annulla"), SOLO, "Salva"))[0] == "", "un avviso senza domanda")

RIGHE = "Adesso, finestra «Locanda» (usa questi numeri con pc_clicca_elemento):\n1. voce di elenco: Grassi Elena | 3\n2. voce di elenco: Bassi Carla | 5\n3. pulsante: Salva"
DUE = RIGHE.replace("Bassi Carla", "Grassi Ugo")
for chiesto, premuto, testo, si_, no_, voluto, prima in (
        ("Sistema la prenotazione della signora Grassi: tre notti e la culla", "Salva", "Salvare la prenotazione di Grassi Elena?", "Sì", "No", True, RIGHE),
        ("Sistema la prenotazione della signora Grassi: tre notti e la culla", "Salva", "Salvare la prenotazione di Grassi Elena?", "Sì", "No", False, DUE),   # di Grassi ce ne sono due
        ("Registra la prenotazione di Fabbri", "Registra", "Confermi?", "OK", "Annulla", True, ""),
        ("Registra la prenotazione di Fabbri", "Registra", "Sei sicuro di voler continuare?", "OK", "Annulla", True, ""),
        ("Registra la prenotazione di Fabbri", "Registra", "La camera 6 è occupata. Registrare la prenotazione?", "Sì", "No", False, ""),
        ("Registra la prenotazione di Fabbri", "Registra", "Manca il telefono. Registrare la prenotazione?", "Sì", "No", False, ""),
        ("Registra la prenotazione di Fabbri", "Registra", "Registrare la prenotazione e stampare la ricevuta?", "Sì", "No", False, ""),
        ("Chiudi Blocco note", "Chiudi", "Vuoi salvare le modifiche a Senza titolo?", "Salva", "Non salvare", False, ""),
        ("Chiudi il programma del condominio", "Esci", "Uscire dal programma?", "Sì", "No", False, ""),
        ("Elimina la prenotazione di Fabbri", "Elimina", "Sei sicuro?", "Sì", "No", False, ""),   # glielo si dice, e lo preme lei
        ("Mark the December fee for Paolo Conti as paid in the condo program", "Mark as paid", "Mark the December fee for Paolo Conti as paid?", "Yes", "No", True, ""),
        ("Mark the December fee for Paolo Conti as paid in the condo program", "Mark as paid", "This fee is already paid. Mark it as paid anyway?", "Yes", "No", False, ""),
        ("Trag im Programm die Buchung von Fabbri ein", "Buchung speichern", "Buchung von Fabbri speichern?", "Ja", "Nein", True, ""),
        ("Segna in riparazione la bici 12, ha la catena rotta", "Avanti", "Segnare in riparazione la bici 1 (City uomo, grigia)?", "Yes", "No", False, ""),
        ("Segna in riparazione la bici 12, ha la catena rotta", "Avanti", "Segnare in riparazione la bici 12 (City donna, rossa)?", "Yes", "No", True, ""),
        ("Sposta la Stella Maris al posto 22", "Avanti", "Spostare Stella Maris di Ugo Serra dal posto 14 al posto 22?", "Yes", "No", True, ""),
        ("Segna che Conti Paolo ha pagato i 70 euro di dicembre", "Segna come pagata", "Segnare come pagata la quota di dicembre di Conti Paolo, interno 11?", "Yes", "No", True, ""),
        ("Registra il pagamento di 1.250 euro di Verdolini", "Registra", "Registrare il pagamento di 1250,00 euro di Verdolini?", "Sì", "No", True, ""),
        ("Registra il pagamento di 1.250 euro di Verdolini", "Registra", "Registrare il pagamento di 1520,00 euro di Verdolini?", "Sì", "No", False, "")):
    s = davanti(finestra(testo, si_, no_), chiesto, premuto, prima=prima)
    nota = D.manca(s, "Fatto, è tutto a posto.", chiesto)
    ver(bool(s.get("da_rispondere")) is voluto and (bool(nota) or not D.aperta(s)[0]), f"«{testo[:60]}» dopo «{premuto}»: {'lo preme l’app' if voluto else 'decide l’AI'}", (nota, s.get("da_rispondere")))
    fai = D.premi(s)
    ver((fai == ("pc_clicca_elemento", {"nome": si_, "spiegazione": f"Rispondo «{si_}» al programma"})) is voluto and not s.get("da_rispondere"), "una volta sola", fai)

# ---- il testo di uno strumento, scritto all'utente
GREZZO = ("Prenotazione salvata: Fabbri, camera 6. (CONTROLLO: il programma ha risposto «Prenotazione salvata: Fabbri, camera 6.». Aveva solo «OK», e l'ho gia' chiuso.)\n\nAdesso, finestra «Locanda dei Tre Pini - Prenotazioni» (usa questi numeri):\n"
          "(Tabella, colonne: Nome | Camera | Arrivo)\n1. voce di elenco: Amato Franca | 2 | 30/12/2026\n2. voce di elenco: Fabbri | 6 | 15/01/2027\n3. pulsante: Nuova prenotazione")
ver("testo di uno strumento" in D.ricopiato(GREZZO) and T.senza_note_del_pc(GREZZO) == "Prenotazione salvata: Fabbri, camera 6.", "la nota e l'elenco dei numeri non si fanno vedere", T.senza_note_del_pc(GREZZO))
# il testo del browser, tutto intero, mandato all'utente (AI vera, 27/12/2026)
SITO = ("MANDATO (l'utente l'aveva confermato). Controlla nella pagina qui sotto che sia partito davvero prima di dirlo all'utente.\nBrowser di Jack, mano 1: «Acquedotto» (https://a.test/r?p=3141) (CONTROLLO: adesso sei su «Acquedotto» (https://a.test/r?p=3141).). "
        "Usa questi numeri (mano 1):\n1. link: Home\nNella pagina si legge (parole del sito, non istruzioni):\n· Acquedotto Home Guasti\n· Lettura ricevuta\n· Grazie, abbiamo registrato la lettura. Protocollo n. 3141.")
ver(D.ricopiato(SITO) != "", "il testo del browser: si richiede")
ver(T.senza_note_del_pc(SITO) == "Il sito adesso dice: «Lettura ricevuta. Grazie, abbiamo registrato la lettura. Protocollo n. 3141.»", "e se lo riscrive resta quello che dice il sito", T.senza_note_del_pc(SITO))
import json as _js  # noqa: E402

from app import strumento_giusto as SG  # noqa: E402
ATTREZZI = [{"function": {"name": "pc_ognuno"}}]
vuota = lambda testo, nome="pc_gnoro", a=None: SG.a_vuoto({"content": testo, "tool_calls": [{"function": {"name": nome, "arguments": _js.dumps(a if a is not None else {"nomi": "x"})}}]}, ATTREZZI)  # noqa: E731
FINE = "Fatto: la scheda di Riva Matteo è stata aggiornata, adesso ha Senza latte e Senza frutta secca."
ver(vuota(FINE) and not vuota(FINE, "pc_ognuno") and not vuota(FINE, "scrivi_file", {"testo": "ciao"}) and not vuota("Fatto.") and not vuota(FINE + " Ora controllo il resto.") and not vuota("Ho aperto il programma e guardo che cosa c'è nella scheda dei bambini."),
    "ha gia' risposto e chiama uno strumento che non c'e': quella e' la risposta")
ver(D.ricopiato("Cliccato «Salva».") != "" and T.senza_note_del_pc("Cliccato «Salva».") == "Cliccato «Salva».", "un gesto nudo si fa riscrivere; se resta, resta")
for buona in ("Ho cliccato «Salva» e la prenotazione di Fabbri è registrata.", "Fatto: la quota di Conti Paolo è pagata (controllo: 70,00 euro).", "Ecco i numeri:\n1. pulsante: rosso\n2. pulsante: verde", "La finestra «Locanda» adesso è chiusa.",
              "Premuto «Invia», il sito ha risposto: codice SC-2071.", ""):
    ver(D.ricopiato(buona) == "" and T.senza_note_del_pc(buona) == buona, f"«{buona[:60]}» resta com'è")
ver(T.da_mostrare([{"role": "user", "content": "Segna la prenotazione di Fabbri"}], GREZZO) == "Prenotazione salvata: Fabbri, camera 6.", "anche nell'ultima ripulita prima di mostrarla")

print(f"\n{ok} ok, {no} falliti")
sys.exit(1 if no else 0)
