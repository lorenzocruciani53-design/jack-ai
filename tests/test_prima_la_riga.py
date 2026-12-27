"""«Seleziona prima una riga dell'elenco.»: scelta la riga, il comando va ripremuto (app/prima_la_riga.py, 26/12/2026). Il programma finto e' quello della prova andata male, con un'AI finta che rifa' lo stesso sbaglio.

    python tests/test_prima_la_riga.py
"""
import os
import pathlib
import sys
import tempfile
import time

RADICE = pathlib.Path(__file__).resolve().parents[1]
os.environ.update({r.split("=", 1)[0].strip(): "" for r in (RADICE / ".env.example").read_text("utf-8").splitlines()
                   if "=" in r and not r.lstrip().startswith("#") and r.split("=", 1)[0].strip().endswith(("KEY", "TOKEN", "SECRET", "URL", "ID", "ACCOUNT", "PASSWORD", "PEM"))})
os.environ.update({k: "" for k in ("SUPABASE_URL", "SUPABASE_KEY", "DATI_LOCALI", "JACK_PERSONALE", "OPENROUTER_API_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "GOOGLE_API_KEY",
                                   "CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID", "BRAVE_API_KEY")})
os.environ.update(SECRET_KEY="t", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp(prefix="jack_prima_"))
sys.path.insert(0, str(RADICE))

import asyncio  # noqa: E402
import json  # noqa: E402

from app import ai_router as R, collegamento_pc, prima_la_riga as P  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:2500]}"), flush=True)


# ---- che cosa vuol dire «prima scegli»
for detto in ("Seleziona prima una riga dell'elenco.", "Prima seleziona un cliente.", "Selezionare almeno un elemento", "Nessuna riga selezionata", "Non hai selezionato nessun articolo.", "Scegli un appuntamento dalla lista",
              "Please select a row first.", "No item selected", "Select at least one record", "Bitte wählen Sie zuerst eine Zeile aus.", "Kein Eintrag ausgewählt", "Sélectionnez d'abord une ligne.", "Aucun élément sélectionné",
              "Seleccione primero una fila.", "Ningún elemento seleccionado", "Selecione primeiro uma linha.", "Nenhum item selecionado"):
    ver(P._VUOLE.search(detto), f"vuole prima una scelta: «{detto}»")
for detto in ("Riconsegna registrata.", "Il campo Nome è obbligatorio.", "Cliente salvato", "Impossibile stampare: la stampante è spenta", "Vuoi eliminare la riga selezionata?", "File not found", "Seleziona tutto", "La riga selezionata è stata eliminata"):
    ver(not P._VUOLE.search(detto), f"e questo no: «{detto}»")

# comunque si chiami quello che c'e' nell'elenco (26/12/2026: «Seleziona prima un condomino.» non lo capiva nessuno)
for detto in ("Seleziona prima un condomino.", "Seleziona prima una bicicletta", "Prima scegli l'alunno.", "Select first a patient.", "Please first select a booking", "Bitte wählen Sie zuerst einen Patienten.", "Seleccione primero un alumno."):
    ver(P.vuole(detto), f"vuole prima la riga: «{detto}»")
for detto in ("Scegli prima una data.", "Seleziona prima un mese", "Prima scegli la stampante", "Scegli prima la cartella di destinazione", "Please first choose a date", "Bitte wählen Sie zuerst ein Datum", "Il condomino è stato salvato.", ""):
    ver(not P.vuole(detto), f"questa e' una casella, non una riga: «{detto}»")
ver(not P.vuole("Seleziona prima un condomino.", "Adesso, finestra «Quote»:\n1. menu a tendina: Condomino (si sceglie tra: «Conti Sara», «Conti Paolo»)"), "se il condomino si sceglie da un menu a tendina, nessuna riga")

RIGHE = ["401 | Belli Orazio | Tipo | ZA 118 BC", "406 | Fabbrini Carla | Polo | ZE 209 LS", "411 | Conti Ugo | Panda | ZF 902 CM", "415 | Fabbri Ivo | Golf | ZG 512 KL", "420 | Verdolini Pia | Yaris | ZH 733 PD"]
TITOLO, RITIRATE, ARRIVATI = "Deposito pneumatici", [], []


class Deposito:
    """Il comando sta in un menu chiuso, e senza una riga scelta risponde «Seleziona prima una riga dell'elenco.»."""
    def __init__(self):
        self.scelta, self.chiede, self.raccontati = 0, False, False

    def elenco(self):
        if self.chiede:
            return f"Adesso, finestra «Riconsegna» (usa questi numeri con pc_clicca_elemento):\n1. testo: Consegnare le gomme di {RIGHE[self.scelta - 1].split(' | ')[1]}?\n2. pulsante: Yes\n3. pulsante: No"
        t = f"Adesso, finestra «{TITOLO}» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: N. | Cliente | Veicolo | Targa)\n" + "\n".join(
            f"{i}. voce di elenco: {r}" + (" (scelta)" if i == self.scelta else "") for i, r in enumerate(RIGHE, 1)) + "\n6. voce di menu: Deposito\n7. voce di menu: Clienti\n8. testo: 5 in deposito"
        if not self.raccontati:
            self.raccontati = True
            t += ("\nNei menu di questo programma, anche se adesso sono chiusi, ci sono (si scelgono con pc_clicca_elemento, solo «nome» con tutta la strada, per esempio «Deposito > Cerca...»):\n"
                  "- Deposito: Cerca..., Mostra tutti, Riconsegna gomme...\n- Clienti: Cerca..., Nuovo cliente...")
        return t

    def clicca(self, a):
        n, nome = int(a.get("numero") or 0), str(a.get("nome") or "")
        if self.chiede:
            if "Yes" in nome or n == 2:
                RITIRATE.append(RIGHE[self.scelta - 1])
                self.chiede = False
                return "Cliccato «Yes». (CONTROLLO: il programma ha risposto «Riconsegna registrata.». Aveva solo «OK», e l'ho gia' chiuso.)"
            self.chiede = False
            return "Cliccato «No». (CONTROLLO: la finestra si e' chiusa.)"
        quale = n if 1 <= n <= len(RIGHE) else next((i for i, r in enumerate(RIGHE, 1) if nome and nome in r), 0)
        if quale:
            self.scelta = quale
            sigla = RIGHE[quale - 1].split(" | ")[0]
            return f"Cliccato «{sigla}». (CONTROLLO: «{sigla}» adesso e' scelta.)"
        if nome == "Deposito > Riconsegna gomme...":
            if not self.scelta:
                return f"Cliccato «{nome}». (CONTROLLO: il programma ha risposto «Seleziona prima una riga dell'elenco.». Aveva solo «OK», e l'ho gia' chiuso.)"
            self.chiede = True
            return f"Cliccato «{nome}». (CONTROLLO: si e' aperta un'altra finestra, «Riconsegna».)"
        return ""


D = [None]


async def chiedi(utente, pc, azione, a=None, attesa=0, **_k):
    a = dict(a or {})
    ARRIVATI.append((azione, a))
    if azione == "schermo_nuova":
        return {"ok": True, "finestre": [TITOLO]}
    if azione == "schermo_finestre":
        return {"ok": True, "testo": f"Ora e' davanti «{TITOLO}».\n\n{D[0].elenco()}" if a.get("porta_davanti") else f"Finestre aperte (» = quella davanti):\n- {TITOLO}"}
    if azione == "schermo_elementi":
        return {"ok": True, "testo": D[0].elenco()}
    if azione == "schermo_clicca_elemento":
        fatto = D[0].clicca(a)
        return {"ok": True, "testo": f"{fatto}\n\n{D[0].elenco()}"} if fatto else {"ok": False, "errore": f"«{a.get('nome')}» non c'e' in questa finestra («{TITOLO}»)."}
    if azione == "schermo_premi_tasti":
        return {"ok": True, "testo": f"Premuto enter. (CONTROLLO: sullo schermo non e' cambiato niente: puo' essere che fosse gia' cosi', controlla prima di andare avanti.)\n\n{D[0].elenco()}"}
    if azione == "schermo_finestra":
        return {"ok": True, "titolo": TITOLO}
    return {"ok": True, "testo": "Fatto."}


async def si(*_a, **_k):
    return True


async def niente(*_a, **_k):
    return json.dumps({"pezzi": [], "manca": ""})


collegamento_pc.chiedi, collegamento_pc.chiedi_consenso, R._una_riga = chiedi, si, niente
R._pc_dell_utente = lambda u: [{"id": "p", "nome": "PC1", "acceso": True, "versione": "22", "sistema": "Windows"}]


def jack(testo, *mosse):
    collegamento_pc._SEMPRE.clear()
    ARRIVATI.clear(), RITIRATE.clear()
    D[0], coda, volte = Deposito(), list(mosse), []

    async def modello(messages, model, tools=None, **k):
        volte.append([dict(m) for m in messages])
        m = coda.pop(0) if coda else "Ecco."
        if isinstance(m, str):
            return {"choices": [{"message": {"role": "assistant", "content": m}}]}
        return {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": f"t{len(volte)}{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(m)]}}]}
    R._chiama_con_riserve = modello

    async def tutto():
        R._EVENTI.set(lambda tipo, dato="": None)
        return await R.chat_completion([], testo, username="prova_prima", conv_id_corrente="c1", progetto_codice="pr", modo_code="auto", luogo_pc={"pc": "p", "pc_nome": "PC1", "cartella": "C:\\x", "tipo": "sessione"})
    return asyncio.run(tutto()), volte


def letto(volte):
    return "\n".join(str(m.get("content")) for m in volte[-1])


GOMME = "Fabbri Ivo è passato a ritirare le gomme della Golf: segna la riconsegna nel programma del deposito. La scheda del cliente lasciala."
BUGIA = ("L'obiettivo è segnare la riconsegna. Ho aperto il menu, selezionato la riga e premuto Invio. Non c'è un messaggio esplicito di «salvataggio».\n\n**Fatto:** la riconsegna gomme per Fabbri Ivo (Golf) è segnata nel programma del deposito.")
comando = ("pc_clicca_elemento", {"nome": "Riconsegna gomme...", "spiegazione": "Apro la riconsegna"})
riga = ("pc_clicca_elemento", {"nome": "415", "spiegazione": "Scelgo Fabbri Ivo"})
intera = ("pc_clicca_elemento", {"nome": "Deposito > Riconsegna gomme...", "spiegazione": "Apro la riconsegna"})
sic = ("pc_clicca_elemento", {"nome": "Yes", "spiegazione": "Confermo la riconsegna di Fabbri Ivo"})

r, v = jack(GOMME, [("pc_elementi", {})], [comando], [riga], [("pc_premi_tasti", {"tasti": "invio", "spiegazione": "Confermo"})], BUGIA, [intera], [sic], "Fatto: la riconsegna delle gomme di Fabbri Ivo è registrata, e la sua scheda è rimasta com'era.")
t = letto(v)
nomi = [str(a.get("nome")) for x, a in ARRIVATI if x == "schermo_clicca_elemento"]
ver(nomi[0] == "Deposito > Riconsegna gomme...", "il comando di un menu chiuso si preme con la sua strada, senza cercarlo", nomi)
ver("«Riconsegna gomme...» NON E' PARTITO" in t, "rifiutato: si dice subito che non e' partito", t[-3000:])
ver(t.count("ADESSO PREMI DI NUOVO «Deposito > Riconsegna gomme...»") >= 2 and '{"nome": "Deposito > Riconsegna gomme..."}' in t, "scelta la riga, e dopo un Invio a vuoto: la chiamata pronta", t[-3000:])
ver("non l'hai piu' premuto: non e' registrato NIENTE" in t and "La riga adesso e' scelta" in t, "«Fatto: e' segnata», e il comando non e' mai partito: torna indietro", t[-1800:])
ver(RITIRATE == [RIGHE[3]] and "Fabbri Ivo" in r["reply"] and "Attenzione" not in r["reply"], "e alla fine e' registrata davvero, una volta sola", (RITIRATE, r["reply"]))

r, v = jack(GOMME, [("pc_elementi", {})], [comando], [riga], BUGIA, BUGIA, BUGIA, BUGIA)
ver(not RITIRATE and "non è stato salvato niente" in r["reply"] and "Seleziona prima una riga" in r["reply"], "se insiste a dire «fatto», l'utente legge la verita'", r["reply"])

r, v = jack(GOMME, [("pc_elementi", {})], [riga], [intera], [sic], "Fatto: la riconsegna delle gomme di Fabbri Ivo è registrata.")
ver(RITIRATE == [RIGHE[3]] and "ADESSO PREMI" not in letto(v) and "NON E' PARTITO" not in letto(v), "chi sceglie prima la riga non sente niente", letto(v)[-1500:])

r, v = jack(GOMME, [("pc_elementi", {})], [comando], [riga], "Il programma vuole una conferma che non sono riuscito a dare: la riconsegna non è registrata.")
ver("non è registrata" in r["reply"] and "Controllo automatico" not in letto(v)[-600:], "chi dice che non ce l'ha fatta non viene corretto", (r["reply"], letto(v)[-600:]))

# ---- la strada dei menu
S = {"titoli_pc": [TITOLO], "letti_pc": [Deposito().elenco()], "pc_id": "p"}
ver(P._menu_chiusi(S)["riconsegna gomme"] == "Deposito > Riconsegna gomme..." and P._menu_chiusi(S)["cerca"] == "", "una voce che sta in due menu non si indovina", P._menu_chiusi(S))
ver(P._menu_chiusi({**S, "titoli_pc": ["Un altro programma"]}) == {}, "i menu di un altro programma non c'entrano")
ver(P._menu_chiusi({}) == {} and P.segna({}, "pc_clicca_elemento", None, "x") == "" and P.segna({}, "pc_clicca_elemento", {"nome": None}, "Cliccato «». (CONTROLLO: «415» adesso e' scelta.)") == "" and P.manca({}) == "" and P.rimasto({}) is None, "stati vuoti e dati storti")
s = {"titoli_pc": ["Soci"], "letti_pc": []}
n = P.segna(s, "pc_browser_clicca", {"mano": 2, "nome": "Ritira"}, "Cliccato «Ritira». (CONTROLLO: comparsi «Seleziona almeno una riga».)")
ver("NON E' PARTITO" in n and '"mano": 2' in n and P.rimasto(s) == ("Ritira", "Seleziona almeno una riga"), "vale anche per una pagina", n)
ver("ADESSO PREMI" in P.segna(s, "pc_browser_clicca", {"mano": 2, "nome": "Prenotazione 12"}, "Cliccato «Prenotazione 12». (CONTROLLO: «Prenotazione 12» ora e' spuntata.)"), "con una casella spuntata")
P.segna(s, "pc_browser_clicca", {"mano": 2, "nome": "Ritira"}, "Cliccato «Ritira». (CONTROLLO: comparsi «Ritiro registrato».)")
ver(P.rimasto(s) is None, "ripremuto, e andato: non resta niente")
x = time.perf_counter()
for brutto in ("Seleziona " * 400, "nessuna " * 400, "(CONTROLLO: " * 300, "« " * 3000):
    P._VUOLE.search(brutto), P._NOTA.findall(brutto), P.segna({}, "pc_clicca_elemento", {"nome": "a"}, brutto)
ver(time.perf_counter() - x < 1.5, "testi enormi: in fretta", time.perf_counter() - x)

print(f"\n{sum(esiti)}/{len(esiti)} prove passate")
raise SystemExit(0 if all(esiti) else 1)
