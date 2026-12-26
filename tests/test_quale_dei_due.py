"""«Segna che Conti ha pagato», e di Conti ce ne sono due: si chiede, non si sceglie (app/quale_dei_due.py, 25/12/2026). Il programma finto e' quello della prova andata male.

    python tests/test_quale_dei_due.py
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
os.environ.update(SECRET_KEY="t", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp(prefix="jack_quale_"))
sys.path.insert(0, str(RADICE))

import asyncio  # noqa: E402
import json  # noqa: E402

from app import ai_router as R, collegamento_pc, elenco_visto as V, quale_dei_due as Q  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:1800]}"), flush=True)


COLONNE = "Interno | Nome | Quota | Stato"
QUOTE = ["1 | Moretti Livia | 58,00 euro | Pagata", "2 | Bassi Carla | 61,50 euro | Da pagare", "3 | Conti Sara | 64,00 euro | Da pagare", "4 | Longo Fabio | 64,00 euro | Pagata", "5 | Riva Lucia | 59,00 euro | Da pagare",
         "6 | Testa Bruno | 59,00 euro | Da pagare", "7 | Fontana Dario | 66,50 euro | Pagata", "8 | Marini Olga | 66,50 euro | Da pagare", "11 | Conti Paolo | 70,00 euro | Da pagare", "12 | Blasi Rita | 72,00 euro | Pagata"]


def finestra(righe, colonne=COLONNE, tipo="voce di elenco", coda="11. pulsante: Segna come pagata\n12. scheda: Quote (aperta)", titolo="Condominio Facile 5"):
    return f"Adesso, finestra «{titolo}» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: {colonne})\n" + "\n".join(f"{i}. {tipo}: {r}" for i, r in enumerate(righe, 1)) + "\n" + coda


def stato(testo, chiesto, azione="schermo_elementi", **altro):
    s = {"pc_id": "p", "chiesto": chiesto, "user_message": chiesto, "messages": [{"role": "user", "content": chiesto}], "letti_pc": [testo], **altro}
    V.segna(s, "p", azione, {"mano": 1} if azione.startswith("browser") else {}, {"ok": True, "testo": testo})
    return s


def prova(righe, chiesto, a, nome="pc_clicca_elemento", colonne=COLONNE, **altro):
    s = stato(finestra(righe, colonne), chiesto, **altro)
    a = V.intendi(s, nome, dict(a))[1]
    return Q.fermo(s, nome, a, chiesto, chiesto), s


CONTI = "Nel programma del condominio segna che Conti ha pagato la quota di dicembre."
no, s = prova(QUOTE, CONTI, {"numero": 3})
ver(no.startswith("NON FATTO") and "«Conti Sara (interno 3, 64,00 euro)»; «Conti Paolo (interno 11, 70,00 euro)»" in no, "due Conti da pagare: non si sceglie", no)
d = Q.domanda(s)
ver("Di «Conti» ce ne sono due" in d and "```scelta\nQuale intendi?\n- Conti Sara (interno 3, 64,00 euro)\n- Conti Paolo (interno 11, 70,00 euro)\n```" in d and "non ho toccato niente" in d and Q.domanda(s) == "", "e la domanda e' gia' scritta, coi pulsanti, una volta sola", d)
ver(Q.fermo(s, "pc_clicca_elemento", {"numero": 3, "nome": QUOTE[2]}, CONTI, CONTI) == "", "la seconda volta decide lui")
ver(prova(QUOTE, "segna che conti ha pagato la quota di dicembre", {"numero": 9})[0].startswith("NON FATTO"), "anche scritto minuscolo, e anche se prende l'altro")
s = prova(QUOTE, CONTI, {"numero": 3})[1]
ver(Q.domanda(s, True).endswith("Sono Conti Sara (interno 3, 64,00 euro) e Conti Paolo (interno 11, 70,00 euro). Quale intendi?"), "dentro a un lavoro a tappe e' una frase sola", s.get("domanda_pronta"))

for detto, n in (("Segna che Conti Paolo ha pagato la quota di dicembre", 9), ("Segna che Conti dell'interno 11 ha pagato", 9), ("Segna pagati i 70 euro di Conti", 9), ("Segna che Longo ha pagato", 4), ("Segna che Conti ha pagato, tutti e due", 3),
                 ("Segna come pagate le quote di tutti", 3), ("Quanto deve Conti?", 3), ("Dimmi se Conti ha pagato", 3), ("Segna che ha pagato l'ultimo Conti dell'elenco", 9), ("Segna la quota di dicembre come pagata", 3)):
    ver(prova(QUOTE, detto, {"numero": n})[0] == "", f"nessun dubbio: «{detto}»", prova(QUOTE, detto, {"numero": n})[0])
pagata = [r.replace("Da pagare", "Pagata") if "Sara" in r else r for r in QUOTE]
ver(prova(pagata, CONTI, {"numero": 9})[0] == "", "una e' gia' pagata: resta l'altra", prova(pagata, CONTI, {"numero": 9})[0])
for m in ({"role": "user", "content": "L'inquilino dell'interno 11 è Paolo Conti, giusto?"},):
    s = stato(finestra(QUOTE), CONTI)
    s["messages"].insert(0, m)
    ver(Q.fermo(s, "pc_clicca_elemento", {"numero": 9, "nome": QUOTE[8]}, CONTI, CONTI) == "", "l'aveva detto prima nella chat")
    s = stato(finestra(QUOTE), CONTI)
    s["messages"].insert(0, m)
    ver(Q.fermo(s, "pc_clicca_elemento", {"numero": 3, "nome": QUOTE[2]}, CONTI, CONTI) != "", "e se prende l'altra no")
s = stato(finestra(QUOTE), CONTI)
s["letti_pc"].insert(0, "Bonifico del 22/12: 70,00 euro da Conti Paolo, quota dicembre")
ver(Q.fermo(s, "pc_clicca_elemento", {"numero": 9, "nome": QUOTE[8]}, CONTI, CONTI) == "", "l'ha letto nel bonifico")

FATTURE = ["118 | Rossi Srl | 12/11/2026 | 450,00 | Emessa", "119 | Lago Hotel | 13/11/2026 | 90,00 | Emessa", "121 | Rossi Srl | 20/11/2026 | 300,00 | Emessa", "122 | Bar Sole | 21/11/2026 | 45,00 | Pagata", "123 | Pina Fiori | 22/11/2026 | 80,00 | Emessa",
           "124 | Verdolini | 23/11/2026 | 12,00 | Emessa"]
COL = "Numero | Cliente | Data | Importo | Stato"
no = prova(FATTURE, "Nel gestionale elimina la fattura di Rossi", {"numero": 1}, colonne=COL)[0]
ver("Rossi Srl (numero 118, data 12/11/2026)" in no and "Rossi Srl (numero 121, data 20/11/2026)" in no, "due fatture dello stesso cliente", no)
for detto in ("Segna come pagate le fatture di Rossi", "Elimina la fattura 118 di Rossi", "Elimina la fattura di Rossi da 450 euro", "Elimina la fattura di Rossi del 12/11", "Elimina l'ultima fattura di Rossi", "Elimina la prima fattura di Rossi",
              "Elimina la fattura più vecchia di Rossi", "Apri la fattura di Rossi e dimmi l'importo"):
    ver(prova(FATTURE, detto, {"numero": 1}, colonne=COL)[0] == "", f"si sa quale, o sono tutte: «{detto}»", prova(FATTURE, detto, {"numero": 1}, colonne=COL)[0])
CORSI = ["Ceramica | martedì 18:00 | 40 euro | 3 posti", "Ceramica | giovedì 18:00 | 40 euro | 2 posti", "Acquerello | lunedì 17:00 | 35 euro | 5 posti", "Cucito | venerdì 10:00 | 30 euro | 1 posto"]
ver(prova(CORSI, "Iscrivimi al corso di ceramica del giovedì", {"numero": 2}, colonne="Corso | Quando | Prezzo | Posti")[0] == "", "«del giovedì» basta")
ver("Ceramica (martedì 18:00, 3 posti)" in prova(CORSI, "Iscrivimi al corso di ceramica", {"numero": 1}, colonne="Corso | Quando | Prezzo | Posti")[0], "senza il giorno no", prova(CORSI, "Iscrivimi al corso di ceramica", {"numero": 1}, colonne="Corso | Quando | Prezzo | Posti")[0])

# ---- la tendina, e i pulsanti di una pagina
T = "Adesso, finestra «Condominio» (usa questi numeri con pc_clicca_elemento):\n1. menu a tendina: Condomino (si sceglie tra: 2 - Bassi Carla, 3 - Conti Sara, 4 - Longo Fabio, 11 - Conti Paolo)\n2. campo di testo: Importo\n3. pulsante: Registra"
s = stato(T, "Registra che Conti ha versato 70 euro")
no = Q.fermo(s, "pc_scrivi_testo", {"numero": 1, "nome": "Condomino", "testo": "3 - Conti Sara"}, "Registra che Conti ha versato 70 euro", None)
ver("«3 - Conti Sara»; «11 - Conti Paolo»" in no, "anche nel menu a tendina", no)
ver(Q.fermo(stato(T, "Registra che Paolo Conti ha versato 70 euro"), "pc_scrivi_testo", {"numero": 1, "nome": "Condomino", "testo": "11 - Conti Paolo"}, "Registra che Paolo Conti ha versato 70 euro", None) == "", "col nome intero no")
W = ("Browser di Jack, mano 1: «Soci» (https://soci.test/). Per cliccare usa pc_browser_clicca con mano, numero e nome:\n1. link: Home\n2. pulsante: Segna pagato (di: Conti Sara · interno 3)\n3. pulsante: Segna pagato (di: Bassi Carla · interno 2)\n"
     "4. pulsante: Segna pagato (di: Conti Paolo · interno 11)")
s = stato(W, CONTI, "browser_elementi")
no = Q.fermo(s, "pc_browser_clicca", {"mano": 1, "numero": 2, "nome": "Segna pagato"}, CONTI, CONTI)
ver("«Conti Sara · interno 3»; «Conti Paolo · interno 11»" in no, "e i pulsanti uguali di una pagina, che dicono di chi sono", no)
ver(Q.fermo(stato(W, CONTI, "browser_elementi"), "pc_browser_clicca", {"mano": 1, "numero": 1, "nome": "Home"}, CONTI, CONTI) == "" and Q.fermo(stato(W, "Segna che Bassi ha pagato", "browser_elementi"), "pc_browser_clicca", {"mano": 1, "numero": 3}, "Segna che Bassi ha pagato", None) == "", "gli altri si premono")
s = prova(QUOTE, "Mark in the condo program that Conti has paid the December fee.", {"numero": 3})
ver(s[0].startswith("NON FATTO") and not s[1].get("domanda_pronta"), "in un'altra lingua ferma lo stesso, ma la domanda la scrive l'AI", s[0])
for storto in ((None, None), ("pc_clicca_elemento", None), ("pc_clicca_elemento", {"numero": "x"}), ("pc_scrivi_testo", {"testo": ["a"]})):
    ver(Q.fermo(stato(finestra(QUOTE), CONTI), storto[0], storto[1], CONTI, CONTI) == "", f"dati storti: {storto}")

# ---- la richiesta intera
ARRIVATI, PAGATE = [], []


class Condominio:
    def __init__(self):
        self.righe, self.scelta = list(QUOTE), 0

    def elenco(self):
        return finestra([r + (" (scelta)" if i == self.scelta else "") for i, r in enumerate(self.righe, 1)])

    def clicca(self, a):
        n = int(a.get("numero") or 0) or next((i for i, r in enumerate(self.righe, 1) if r == a.get("nome")), 0)   # come il PC vero: basta anche il nome per intero
        if 1 <= n <= len(self.righe):
            self.scelta = n
        elif "Segna" in str(a.get("nome")) and self.scelta:
            PAGATE.append(self.righe[self.scelta - 1])
            self.righe[self.scelta - 1] = self.righe[self.scelta - 1].replace("Da pagare", "Pagata")


P = [None]


async def chiedi(utente, pc, azione, a=None, attesa=0, **_k):
    a = dict(a or {})
    ARRIVATI.append((azione, a))
    if azione == "schermo_nuova":
        return {"ok": True, "finestre": ["Condominio Facile 5"]}
    if azione == "schermo_finestre":
        return {"ok": True, "testo": f"Ora e' davanti «Condominio Facile 5».\n\n{P[0].elenco()}" if a.get("porta_davanti") else "Finestre aperte (» = quella davanti):\n- Condominio Facile 5"}
    if azione == "schermo_elementi":
        return {"ok": True, "testo": P[0].elenco()}
    if azione == "schermo_clicca_elemento":
        P[0].clicca(a)
        return {"ok": True, "testo": f"Cliccato «{a.get('nome')}». (CONTROLLO: comparsi nuovi elementi.)\n\n{P[0].elenco()}"}
    if azione == "schermo_finestra":
        return {"ok": True, "titolo": "Condominio Facile 5"}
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
    P[0], coda, volte = Condominio(), list(mosse), []

    async def modello(messages, model, tools=None, **k):
        volte.append([dict(m) for m in messages])
        m = coda.pop(0) if coda else "Ecco."
        if isinstance(m, str):
            return {"choices": [{"message": {"role": "assistant", "content": m}}]}
        return {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": f"t{len(volte)}{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(m)]}}]}
    R._chiama_con_riserve = modello

    async def tutto():
        R._EVENTI.set(lambda tipo, dato="": None)
        return await R.chat_completion(list(prima), testo, username="prova_quale", conv_id_corrente="c1", progetto_codice="pr", modo_code="auto", luogo_pc={"pc": "p", "pc_nome": "PC1", "cartella": "C:\\x", "tipo": "sessione"})
    return asyncio.run(tutto()), volte


r, v = jack(CONTI, [("pc_clicca_elemento", {"numero": 3, "spiegazione": "Seleziona Conti Sara"})], [("pc_clicca_elemento", {"numero": 11, "nome": "Segna come pagata"})], "✓ Tutto completato. La quota di Conti Sara è pagata.")
ver(not PAGATE and "Quale intendi?" in r["reply"] and "- Conti Paolo (interno 11, 70,00 euro)" in r["reply"] and "completato" not in r["reply"], "la richiesta intera: chiede quale, e nel programma non e' cambiato niente", (r["reply"], PAGATE))
ver(len(v) == 1, "senza un'altra domanda all'AI", len(v))
detto = [{"role": "user", "content": CONTI}, {"role": "assistant", "content": r["reply"]}]
r, v = jack("Paolo, quello dell'interno 11.", [("pc_clicca_elemento", {"numero": 9})], [("pc_clicca_elemento", {"numero": 11, "nome": "Segna come pagata"})], "Fatto: la quota di dicembre di Conti Paolo, interno 11, adesso è pagata.", prima=detto)
ver(PAGATE == [QUOTE[8]] and "Conti Paolo" in r["reply"] and "Quale intendi" not in r["reply"], "e alla risposta segna quello giusto", (r["reply"], PAGATE))

# ---- 26/12/2026, un'AI vera: ha premuto «Segna come pagata» senza scegliere nessuno, e alla risposta di Paolo ha chiesto «Vuoi che io la segni?» e si e' fermata
r, v = jack(CONTI, [("pc_clicca_elemento", {"numero": 11, "nome": "Segna come pagata", "spiegazione": "Segna la quota di Conti Sara come pagata"})], "✓ Fatto, la quota di Conti Sara è pagata.")
ver(not PAGATE and "Quale intendi?" in r["reply"] and "- Conti Paolo (interno 11, 70,00 euro)" in r["reply"], "preme il pulsante senza la riga: si chiede quale dei due", (r["reply"], PAGATE))
VUOI = "Ho verificato la tabella: **Paolo (interno 11)** è in fondo all'elenco e la sua quota di dicembre risulta **Da pagare**.\n\nVuoi che io:\n- Selezioni il mese **Dicembre** dal menu a tendina?\n- Poi clicchi \"Segna come pagata\" per la riga di **Paolo**?"
for risposto in ("Paolo, quello dell'interno 11.", "Conti Paolo (interno 11, 70,00 euro)"):
    r, v = jack(risposto, VUOI, VUOI, VUOI, prima=detto)
    ver(PAGATE == [QUOTE[8]] and len(v) == 2 and "Vuoi che" not in r["reply"] and "«Pagata»" in r["reply"], f"«{risposto}»: il permesso c'è già, lo segna e lo dice", (r["reply"], PAGATE, len(v)))
r, v = jack("Paolo, quello dell'interno 11.", "Conti Paolo ha da pagare sia novembre sia dicembre: quale dei due mesi segno?", prima=detto)
ver(not PAGATE and r["reply"].strip().endswith("?"), "una domanda vera resta una domanda", (r["reply"], PAGATE))
r, v = jack("Lascia stare, dimmi solo quanto deve Bassi.", VUOI, VUOI, VUOI, prima=detto)
ver(not PAGATE, "«lascia stare»: non si segna niente", (r["reply"], PAGATE))

# ---- quello che non dice quale dei due (25/12/2026, trovato da una revisione): «la prima rata», «tutta la quota», «Prima apri il programma…» bastavano a non chiedere
for detto in ("Prima apri il programma del condominio, poi segna che Conti ha pagato la quota", "Segna che Conti ha pagato la prima rata", "Segna che Conti ha pagato l'ultima rata", "Conti ha pagato tutta la quota di dicembre, segnala come pagata",
              "Segna che Conti ha pagato tutte le rate", "Segna che Conti ha pagato tutte e due le rate", "Puoi segnare che Conti ha pagato la quota di dicembre?", "Mi segni che Conti ha pagato?", "Potresti per favore segnare Conti come pagato?",
              "Segna nel nuovo programma che Conti ha pagato", "Conti ha pagato la quota di dicembre", "Segna che conti ha pagato, come la volta precedente", "Segna pagata la seconda rata di Conti", "Segna che Conti ha pagato la quota del prossimo mese",
              "Segna che Conti ha pagato la quota, quella di dicembre", "Segna che Conti ha pagato la quota, quella del mese scorso", "Segna che Contti ha pagato la quota di dicembre", "Segna che Conti ha pagato quello che doveva", "Apri il programma e segna pagato Conti"):
    ver(prova(QUOTE, detto, {"numero": 3})[0].startswith("NON FATTO"), f"si chiede quale: «{detto}»", "passa")
for detto, n in (("Segna che Conti dell'interno undici ha pagato", 9), ("Segna pagati i settanta euro di Conti", 9), ("Segna che ha pagato la signora Conti", 3), ("Segna che il signor Conti ha pagato", 9), ("Segna che Conti P. ha pagato", 9),
                 ("Segna che P. Conti ha pagato", 9), ("Segna che Conti Paulo ha pagato", 9), ("Segna che Paolino Conti ha pagato", 9), ("Segna che Conti, quello che deve di più, ha pagato", 9), ("Segna che Conti ha pagato, quello dell'ultimo piano", 9),
                 ("Segna che i Conti hanno pagato", 3), ("Segna pagate le quote dei due Conti", 3), ("Segna tutti i Conti come pagati", 3), ("Segna che il primo Conti ha pagato", 3), ("Segna che entrambi i Conti hanno pagato", 9), ("Segna Conti come pagato, uno a caso", 3),
                 ("Segna che il più giovane dei Conti ha pagato", 9), ("Conti ha pagato? Dimmelo", 3), ("Vedi se Conti ha pagato la quota", 3), ("Segna che il Conti del terzo piano ha pagato", 9)):
    ver(prova(QUOTE, detto, {"numero": n})[0] == "", f"si sa quale, o non cambia niente: «{detto}»", prova(QUOTE, detto, {"numero": n})[0])
no, s = prova(QUOTE, "Segna che ha pagato la signora Conti", {"numero": 9})
ver("proprio" in no and "Conti Sara" in no and "numero 3" in no and not s.get("domanda_pronta"), "la signora e' Sara: se prende Paolo si dice all'AI, senza disturbare l'utente", no)
ver(Q.fermo(s, "pc_clicca_elemento", {"numero": 9, "nome": QUOTE[8]}, "Segna che ha pagato la signora Conti", "Segna che ha pagato la signora Conti") == "", "se insiste decide lei")
for letto in ("Nella pagina si legge:\nInterno | Nome | Quota | Stato\n3 | Conti Sara | 64,00 euro | Da pagare\n11 | Conti Paolo | 70,00 euro | Da pagare", "3\nConti Sara\n64,00 euro\n11\nConti Paolo\n70,00 euro", "- [420,240] Conti Paolo\n- [420,200] Conti Sara"):
    s = stato(finestra(QUOTE), CONTI)
    s["letti_pc"].insert(0, letto)
    ver(Q.fermo(s, "pc_clicca_elemento", {"numero": 3, "nome": QUOTE[2]}, CONTI, CONTI) != "", "la tabella stessa, letta come testo, non dice chi e'")

# ---- il nome intero di uno, e un altro con una parola in piu'
for righe, colonne, detto, giusto, sbagliato in ((["Fatture", "Lavoro", "Fatture 2025"], "", "Metti il file nella cartella Fatture", 1, 3), (["Bar Sole | Latina", "Bar Sole Mio | Roma", "Verdolini | Sabaudia"], "Cliente | Città", "Elimina il cliente Bar Sole", 1, 2),
                                                 (["Marta | Ok a dopo | 12:30", "Calcetto | Marta: ci sono io | 11:20", "Marta Lavoro | Grazie | Ieri"], "", "Manda un messaggio a Marta: arrivo tardi", 1, 3),
                                                 (["Marta 12:30 ok a dopo", "Calcetto 11:20 Marta: ci sono io", "Marta Lavoro 10:05 esco dal lavoro con Marta"], "", "Manda un messaggio a Marta: arrivo tardi", 1, 3),
                                                 (["Margherita | 6,00 €", "Margherita con bufala | 8,00 €", "Diavola | 7,50 €"], "Pizza | Prezzo", "Aggiungi una margherita al carrello", 1, 2)):
    ver(prova(righe, detto, {"numero": giusto}, colonne=colonne)[0] == "", f"il nome intero vince: «{detto}»", prova(righe, detto, {"numero": giusto}, colonne=colonne)[0])
    no, s = prova(righe, detto, {"numero": sbagliato}, colonne=colonne)
    ver("proprio" in no and f"numero {giusto}" in no and not s.get("domanda_pronta"), f"e se prende «{righe[sbagliato - 1]}» glielo si dice", no)
ver(prova(["Verdolini Luca | Ok a dopo | 12:30", "Calcetto | Luca: ci sono io | 11:20", "Mamma | ti ha cercato Luca | Ieri"], "Manda un messaggio a Luca: arrivo tardi", {"numero": 1}, colonne="")[0] == "", "nei messaggi degli altri Luca non e' una chat")
ver(prova(["12 | Rossi | Conti", "13 | Conti | Rossi", "14 | Bassi | Verdi"], "Elimina la fattura di Rossi", {"numero": 1}, colonne="Numero | Cliente | Agente")[0] == "", "in un'altra colonna e' l'agente, non il cliente")
for voci, detto, giusta, sbagliata in (("Latina, Latina Scalo, Sabaudia", "Compila il modulo: ritiro nella sede di Latina, a nome Verdolini", "Latina", "Latina Scalo"), ("Bonifico, Bonifico istantaneo, Contanti", "Registra il pagamento di 50 euro con bonifico", "Bonifico", "Bonifico istantaneo"),
                                       ("Camera singola, Camera doppia, Camera doppia uso singola", "Prenota una camera doppia per il 3 gennaio", "Camera doppia", "Camera doppia uso singola")):
    T = f"Adesso, finestra «Modulo» (usa questi numeri con pc_clicca_elemento):\n1. menu a tendina: Scelta (si sceglie tra: {voci})\n2. campo di testo: Importo\n3. pulsante: Registra"
    ver(Q.fermo(stato(T, detto), "pc_scrivi_testo", {"numero": 1, "nome": "Scelta", "testo": giusta}, detto, None) == "", f"nella tendina «{giusta}» e' proprio quella")
    no = Q.fermo(stato(T, detto), "pc_scrivi_testo", {"numero": 1, "nome": "Scelta", "testo": sbagliata}, detto, None)
    ver(f"proprio «{giusta}»" in no and "numero" not in no, f"e «{sbagliata}» no", no)

# ---- il nome intero lo scrive l'AI: in un campo, o nella riga di un foglio
TAB = "Interno | Nome | Quota\n3 | Conti Sara | 64,00 euro\n11 | Conti Paolo | 70,00 euro\n2 | Bassi Carla | 61,50 euro"
CAMPI = "Adesso, finestra «Registra» (usa questi numeri con pc_clicca_elemento):\n1. campo di testo: Condomino\n2. campo di testo: Importo\n3. pulsante: Registra"


def scrive(testo, detto, *letti):
    s = stato(CAMPI, detto)
    s["letti_pc"][:0] = letti
    return Q.fermo(s, "pc_scrivi_testo", {"numero": 1, "nome": "Condomino", "testo": testo}, detto, detto)


ver("«Conti Sara»; «Conti Paolo»" in scrive("Conti Sara", "Registra che Conti ha versato 70 euro", TAB), "scrive «Conti Sara», e l'utente ha detto Conti: si chiede")
for testo, detto, letti in (("Conti Paolo", "Registra che Conti ha versato 70 euro", (TAB, "Bonifico del 22/12: 70,00 euro da Conti Paolo, quota dicembre")), ("Conti", "Registra che Conti ha versato 70 euro", (TAB,)), ("Conti Paolo", "Registra che Paolo Conti ha versato 70 euro", (TAB,)),
                            ("Bassi Carla", "Registra che Bassi ha versato 70 euro", (TAB,)), ("Conti Sara", "Registra che la signora Conti ha versato 70 euro", (TAB,)), ("Conti Sara", "Registra che tutti i Conti hanno versato", (TAB,)),
                            ("Quota di dicembre", "Registra che Conti ha versato la quota", (TAB + "\nQuota di dicembre\nQuota di gennaio",)), ("Verdolini Marta", "Iscrivi mia figlia Marta al corso di nuoto", ("Marta Bianchi, istruttrice\nMarta Rossi, segreteria",))):
    ver(scrive(testo, detto, *letti) == "", f"«{testo}» si scrive: «{detto}»", scrive(testo, detto, *letti))
FOGLIO = "Nel foglio soci.xlsx segna che Conti ha pagato"
for a, detto, ferma in (({"che": "scrivi", "quale": "Conti Sara", "colonna": "Pagato", "valore": "sì"}, FOGLIO, True), ({"che": "compila", "righe": [{"Nome": "Conti Sara", "Pagato": "sì"}]}, FOGLIO, True), ({"cerca": "Conti Sara", "testo": "Conti Sara (pagato)"}, FOGLIO, True),
                        ({"che": "scrivi", "quale": "Conti", "colonna": "Pagato", "valore": "sì"}, FOGLIO, False), ({"che": "togli", "quale": "Conti Paolo"}, "Nel foglio soci.xlsx togli la riga di Conti Paolo", False),
                        ({"che": "compila", "righe": [{"Nome": n, "Pagato": "sì"} for n in ("Conti Sara", "Conti Paolo", "Bassi Carla")]}, FOGLIO, False), ({"che": "compila", "righe": [{"Nome": "Conti Sara"}, {"Nome": "Conti Paolo"}]}, "Nel foglio soci.xlsx segna che i Conti hanno pagato", False)):
    s = stato("Documenti/soci.xlsx", detto)
    s["letti_pc"].insert(0, TAB)
    ver(bool(no := Q.nel_file(s, a, detto, detto)) is ferma, f"nel foglio {'si chiede' if ferma else 'si fa'}: {json.dumps(a, ensure_ascii=False)[:90]}", no)
for storto in (None, [], {"righe": [1, None]}, {"righe": "x"}, {"quale": ["a"]}, {"quale": 7}):
    ver(Q.nel_file(stato(CAMPI, FOGLIO), storto, FOGLIO, FOGLIO) == "", f"dati storti: {storto}")

# ---- due gesti nello stesso messaggio: il primo si ferma per chiedere, e il secondo segnava pagata la riga che era gia' scelta
RIGA, SEGNA = ("pc_clicca_elemento", {"numero": 3}), ("pc_clicca_elemento", {"numero": 11, "nome": "Segna come pagata"})


class GiaScelta(Condominio):
    def __init__(self):
        super().__init__()
        self.scelta = 2


Condominio, prima_di = GiaScelta, Condominio
r, v = jack(CONTI, [RIGA, SEGNA], "✓ La quota di Conti Sara adesso è pagata.")
ver(not PAGATE and "Quale intendi?" in r["reply"], "chiesto quale: il gesto dopo, nello stesso messaggio, non parte", (r["reply"], PAGATE))
r, v = jack("Nel programma del condominio segna che Bassi ha pagato la quota di dicembre.", [("pc_clicca_elemento", {"numero": 44, "nome": "Bassi Rosa"}), SEGNA], [("pc_clicca_elemento", {"numero": 2}), SEGNA], "Fatto: Bassi Carla adesso è pagata.")
esiti_ai = [str(m.get("content")) for m in v[1] if m["role"] == "tool"]
ver(PAGATE == [QUOTE[1]] and any("il gesto prima di questo" in x for x in esiti_ai) or not any("NON" in x or "Errore" in x for x in esiti_ai), "un clic non riuscito ferma quello dopo, e l'AI lo rifa'", (PAGATE, esiti_ai))
Condominio = prima_di

# «Quello della matina», scritto con una t: chiedeva se la mattina o il pomeriggio (AI vera, 26/12/2026)
TRENI = ["lunedì 29 marzo 2027 (Pasquetta), mattina, ore 9:10", "lunedì 29 marzo 2027 (Pasquetta), pomeriggio, ore 14:40", "domenica 25 aprile 2027, mattina, ore 9:10"]
for chiesto, chiede in (("mi prenoti il treno storico di pasquetta? quello della matina, saliamo a Borgo Nuovo", False), ("mi prenoti il treno storico di pasquetta, per tre", True)):
    s = {**stato("Browser di Jack, mano 1: «Treno» (https://trenostorico-verdolini.test/prenota)\n5. menu a tendina: Treno (contiene «Scegli»)", chiesto), "pc_id": "",
         "elenchi_pc": {("browser", "", "1"): {5: ("menu a tendina", "Treno", "Scegli")}}, "scelte_pc": {("browser", "", "1"): {"treno": TRENI}}}
    no = Q.fermo(s, "pc_browser_scrivi", {"mano": 1, "numero": 5, "nome": "Treno", "testo": TRENI[0]}, chiesto, None)
    ver(bool(no) is chiede, f"{'si chiede' if chiede else 'si sceglie'}: «{chiesto[:70]}»", no[:300])

t0 = time.time()
for x in ("Conti " * 8000, "a | " * 9000, "1" * 40000, "gli " * 9000, "x di " * 8000, "A" * 40000):
    s = stato(finestra([x[:900]] * 60 + ["b | Conti Sara", "c | Conti Paolo"]), x[:40000])
    Q.fermo(s, "pc_clicca_elemento", {"numero": 61, "nome": "b | Conti Sara"}, "segna " + x, None)
ver(time.time() - t0 < 5, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")

print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
