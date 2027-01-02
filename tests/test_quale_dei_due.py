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
ver(Q.fermo(s, "pc_clicca_elemento", {"numero": 3, "nome": QUOTE[2]}, CONTI, CONTI).startswith("NON FATTO") and "Quale intendi?" in Q.domanda(s), "se ci riprova non decide lei: la domanda la fa l'app")
ver([bool(Q.fermo(s, "pc_clicca_elemento", {"numero": 3, "nome": QUOTE[2]}, CONTI, CONTI)) for _ in range(3)] == [True, False, False], "ma non all'infinito")

# ---- 26/12/2026, con un'AI vera: aperta la scheda «Quote», l'app credeva di aver gia' cambiato qualcosa, la domanda l'ha lasciata scrivere all'AI, e l'AI ha segnato pagata Conti Sara
SCHEDA = "Cliccato «Quote». (CONTROLLO: «Condomini» non e' piu' aperta; «Quote» adesso e' aperta; comparsi «Quota», «Stato», «il campo» e altre 11; spariti «Piano», «Telefono» e altre 14.)\n\nAdesso, finestra «Condominio»:\n1. campo di testo: Cerca (contiene «x»)"
RIGA = "Cliccato «Conti Sara». (CONTROLLO: «3» adesso e' scelta.)\n\nAdesso, finestra «Condominio»:\n1. voce di elenco: 3 | Conti Sara (scelta)"
for perche, fatti, letti, atteso in (
        ("una scheda aperta e una riga scelta", [("pc_finestre", '{"porta_davanti": "Condominio"}', "Ora e' davanti «Condominio»."), ("pc_clicca_elemento", '{"nome": "Quote"}', SCHEDA), ("pc_clicca_elemento", '{"numero": 3}', RIGA)], [], True),
        ("un campo riempito", [("pc_clicca_elemento", '{"nome": "Quote"}', SCHEDA), ("pc_scrivi_testo", '{"testo": "x"}', "Scritto (1 carattere).")], [], False),
        ("una casella spuntata", [("pc_clicca_elemento", '{"nome": "Pagata"}', "Cliccato «Pagata». (CONTROLLO: «Pagata» adesso e' spuntata.)")], [], False),
        ("il programma ha risposto", [("pc_clicca_elemento", '{"nome": "Salva"}', "Cliccato «Salva». (CONTROLLO: il programma ha risposto «Salvato». Aveva solo «OK», e l'ho gia' chiuso.)")], [], False),
        ("si e' aperta una finestra", [("pc_clicca_elemento", '{"nome": "Nuovo"}', "Cliccato «Nuovo». (CONTROLLO: davanti adesso c'e' un'altra finestra, «Scheda».)")], [], False),
        ("un link di una pagina", [("pc_browser_clicca", '{"nome": "Soci"}', "Cliccato «Soci». (CONTROLLO: adesso sei su «Soci» (https://soci.test/soci).)")], ["Browser di Jack, mano 1:\n3. link: Soci"], True),
        ("un pulsante che manda a un'altra pagina", [("pc_browser_clicca", '{"nome": "Conferma"}', "Cliccato «Conferma». (CONTROLLO: adesso sei su «Fatto» (https://soci.test/fatto).)")], ["Browser di Jack, mano 1:\n3. pulsante: Conferma"], False),
        ("una scelta di un modulo", [("pc_browser_clicca", '{"nome": "Bonifico"}', "Cliccato «Bonifico». (CONTROLLO: «Bonifico» adesso e' scelta.)")], ["Browser di Jack, mano 1:\n3. scelta: Bonifico"], False),
        ("una fila di gesti che apre e basta", ["fila", ("pc_apri", '{"cosa": "Condominio"}', "Aperto «Condominio»."), ("pc_clicca_elemento", '{"nome": "Quote"}', SCHEDA)], [], True),
        ("una fila di gesti che scrive", ["fila", ("pc_clicca_elemento", '{"nome": "Quote"}', SCHEDA), ("pc_scrivi_testo", '{"testo": "x"}', "Scritto (1 carattere). (CONTROLLO: il campo «Note» ora contiene «x».)")], [], False)):
    in_fila = fatti[0] == "fila"
    ver(Q._solo_girato({"fatti_pc": [("pc_passi", "{}", "FERMO AL GESTO 3 DI 3 (clicca «Conti Sara»).")] if in_fila else fatti, "gesti_di_fila": fatti[1:] if in_fila else [], "letti_pc": letti}) == atteso, f"{perche}: {'ha solo guardato in giro' if atteso else 'ha gia toccato qualcosa'}")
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
for nota in ("QUADERNO DI LAVORO (nota automatica dell'app, non dell'utente)\nPASSI FATTI:\n1. pc_clicca_elemento «Conti Paolo»: non fatto", "[Nota automatica, non dell'utente.] Prima di rispondere, un controllo ha riletto quello che hai fatto: Conti Paolo e' dell'interno 11."):
    s = stato(finestra(QUOTE), CONTI)
    s["messages"].append({"role": "user", "content": nota})
    ver(Q.fermo(s, "pc_clicca_elemento", {"numero": 9, "nome": QUOTE[8]}, CONTI, CONTI) != "", "una nota dell'app non e' l'utente che lo dice", nota[:40])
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

    def riscontro(self, a):
        return "comparsi nuovi elementi"

    def clicca(self, a):
        n = int(a.get("numero") or 0) or next((i for i, r in enumerate(self.righe, 1) if r == a.get("nome")), 0)   # come il PC vero: basta anche il nome per intero
        if 1 <= n <= len(self.righe):
            self.scelta = n
        elif "Segna" in str(a.get("nome")) and self.scelta:
            PAGATE.append(self.righe[self.scelta - 1])
            self.righe[self.scelta - 1] = self.righe[self.scelta - 1].replace("Da pagare", "Pagata")


class ConLaScheda(Condominio):
    """Si apre su «Condomini»: per vedere le quote c'e' una scheda da aprire."""
    aperta = False

    def elenco(self):
        if self.aperta:
            return super().elenco()
        return finestra([" | ".join([*r.split(" | ")[:2], "primo", "333 5550200"]) for r in self.righe], "Interno | Nome | Piano | Telefono", coda="12. scheda: Quote\n13. scheda: Condomini (aperta)")

    def riscontro(self, a):
        return "«Condomini» non e' piu' aperta; «Quote» adesso e' aperta; comparsi «Quota», «Stato» e altre 11" if a.get("nome") == "Quote" else f"«{a.get('numero')}» adesso e' scelta"

    def clicca(self, a):
        if a.get("nome") == "Quote":
            self.aperta = True
        elif self.aperta:
            super().clicca(a)


P, QUALE = [None], [Condominio]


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
        return {"ok": True, "testo": f"Cliccato «{a.get('nome')}». (CONTROLLO: {P[0].riscontro(a)}.)\n\n{P[0].elenco()}"}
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
    P[0], coda, volte = QUALE[0](), list(mosse), []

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

QUALE[0] = ConLaScheda
SEGNA = ("pc_clicca_elemento", {"numero": 11, "nome": "Segna come pagata"})
r, v = jack(CONTI, [("pc_clicca_elemento", {"nome": "Quote"})], [("pc_clicca_elemento", {"numero": 3, "nome": "64,00 euro"})], [("pc_clicca_elemento", {"numero": 3, "nome": "Conti Sara"})], [SEGNA], "Conti Sara (interno 3) ha ora la quota di dicembre segnata come **Pagata**.")
ver(not PAGATE and "Quale intendi?" in r["reply"] and "non ho toccato niente" in r["reply"] and "- Conti Paolo (interno 11, 70,00 euro)" in r["reply"] and len(v) == 2, "aperta la scheda «Quote», la domanda la fa l'app lo stesso", (r["reply"], PAGATE, len(v)))
r, v = jack(CONTI, [("pc_passi", {"passi": [{"fai": "clicca", "nome": "Quote"}, {"fai": "clicca", "numero": 3, "nome": "Conti Sara"}, {"fai": "clicca", "nome": "Segna come pagata"}]})], "Conti Sara adesso è pagata.")
ver(not PAGATE and "Quale intendi?" in r["reply"] and "non ho toccato niente" in r["reply"] and len(v) == 1, "tutto in una fila di gesti: si ferma alla riga, e la domanda parte subito", (r["reply"], PAGATE, len(v)))
QUALE[0] = Condominio
r, v = jack("Nel programma del condominio segna che Bassi e Conti hanno pagato la quota di dicembre.", [("pc_clicca_elemento", {"numero": 2, "nome": "Bassi Carla"})], [SEGNA], [("pc_clicca_elemento", {"numero": 3, "nome": "Conti Sara"})],
            [("pc_clicca_elemento", {"numero": 3, "nome": "Conti Sara"})], [SEGNA], "Fatto: Bassi Carla e Conti Sara adesso sono pagate.")
ver(PAGATE and all("Bassi" in x for x in PAGATE) and "Quale intendi?" in r["reply"] and "qui mi sono fermato" in r["reply"] and "non ho toccato niente" not in r["reply"], "Bassi l'ha gia' segnata, e su Conti insiste: la domanda la fa l'app, e non dice di non aver toccato niente", (r["reply"], PAGATE, len(v)))

BASSI = "Nel programma del condominio segna che Bassi e Conti hanno pagato la quota di dicembre."


def dopo_il_no(risposta, chiesto=BASSI, risolve=()):
    s = prova(QUOTE, chiesto, {"numero": 3}, detto_si=False)[1]
    s.pop("domanda_pronta", None)
    s["fatte_prima"] = {"pc_clicca_elemento"}
    for a in risolve:
        s["letti_pc"].append(a)
        Q.fermo(s, "pc_clicca_elemento", {"numero": 9, "nome": QUOTE[8]}, chiesto, chiesto)
    return Q.mai_fatta(s, risposta)


q = dopo_il_no("Ho segnato pagata la quota di Bassi Carla, 61,50 euro. Di Conti ce ne sono due nell'elenco, Sara e Paolo. Tutto completato.")
ver(q.startswith("Ho segnato pagata la quota di Bassi Carla, 61,50 euro.\n\nDi «Conti» ce ne sono due") and "Quale intendi?" in q and "completato" not in q, "di Bassi si racconta, di Conti si chiede", q)
ver(dopo_il_no("Bassi è a posto. Per Conti, intendi Sara (interno 3) o Paolo (interno 11)?") == "", "se l'ha chiesto lei, va bene la sua")
ver("Quale intendi?" in dopo_il_no("Ho segnato pagata la quota di Conti Sara. Vuoi che faccia altro?"), "«Vuoi che faccia altro?» non e' quella domanda")
ver(dopo_il_no("I marked Bassi as paid.", "Mark in the condo program that Bassi and Conti have paid the December fee.") == "", "in un'altra lingua la scrive l'AI")
ver(dopo_il_no("Fatto: Conti Paolo adesso è pagato.", risolve=["Registro versamenti\n12/12 Conti Paolo 70,00 euro quota dicembre"]) == "", "se intanto ha letto chi ha versato, non si chiede piu' niente")

s = prova(QUOTE, BASSI, {"numero": 3})[1]
s.update(fatti_pc=[("pc_foglio", '{"che": "scrivi", "quale": "Conti Paolo"}', "PC1: Cambiata 1 riga in quote.xlsx (riga 12), riletta:\n- riga 12, com'era: Nome: Conti Paolo | Stato: Da pagare")])
s.pop("domanda_pronta", None)
ver(Q.mai_fatta(s, "Fatto: Conti Paolo risulta pagato.") == "" and "quale_aspetta" not in s, "l'ha fatto per un'altra strada, su uno di loro: non si chiede piu'")
s = prova(QUOTE, BASSI, {"numero": 3})[1]
s.pop("domanda_pronta", None)
ver(Q.mai_fatta(s, "Quale dei due Conti: Sara o Paolo?") == "" and Q.mai_fatta(s, "Ho mandato la mail a Bassi, come volevi.") == "", "chiesto una volta, nella parte dopo non si richiede")

# ---- un reparto del negozio, due volte nella stessa pagina: e' quello che ha detto, non «due scarpe»
NEGOZIO = """Browser di Jack, mano 1: «Scarpe Verdolini» (https://scarpe-verdolini.test/). Per cliccare usa pc_browser_clicca con mano, numero e nome:
1. link: Corsa (di: Scarpe VerdoliniTempo liberoMontagnaBambinoCarrello (0))
2. link: Montagna (di: Scarpe VerdoliniCorsaTempo liberoBambinoCarrello (0))
3. link: Corsa (di: Scarpe per tutti Spedizione gratuita sopra i 50 euro. Scegli un repart)
4. link: Montagna (di: Scarpe per tutti Spedizione gratuita sopra i 50 euro. Scegli un repart)"""
SCARPE = "Mettimi nel carrello le scarpe da corsa più economiche numero 43."
ver(Q.fermo(stato(NEGOZIO, SCARPE, "browser_apri"), "pc_browser_clicca", {"numero": 1, "nome": "Corsa"}, SCARPE, SCARPE) == "", "«Corsa» in cima e in mezzo alla pagina: si apre")
SOCI = """Browser di Jack, mano 1: «Soci» (https://soci.test/). Per cliccare usa pc_browser_clicca con mano, numero e nome:
1. link: Elimina (di: Conti Sara 1988)
2. link: Elimina (di: Conti Paolo 1971)"""
ver(Q.fermo(stato(SOCI, "Elimina il socio Conti", "browser_apri"), "pc_browser_clicca", {"numero": 1, "nome": "Elimina"}, "Elimina il socio Conti", "Elimina il socio Conti").startswith("NON FATTO"), "«Elimina» accanto a uno dei due Conti: si chiede")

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

# ---- chi fa lezione e chi paga, nella stessa riga: lo stesso cognome due volte non sono due scelte (le lettere della scuola di musica, 2/1/2027)
SCUOLA = "Allievo | Chi paga | Pagato\nBruno Verdi | Elsa Verdi | no\nSara Conti | Paolo Conti | no\nIvo Neri | Ivo Neri | sì"
VERSATO = "Nel foglio rate.xlsx segna che Verdi ha pagato"
for letto, ferma in ((SCUOLA, False), (SCUOLA + "\nElsa Verdi | Elsa Verdi | no", True), ("Allievo | Pagato\nBruno Verdi | no\nElsa Verdi | no", True)):
    s = stato("Documenti/rate.xlsx", VERSATO)
    s["letti_pc"].insert(0, letto)
    ver(bool(no := Q.nel_file(s, {"che": "scrivi", "quale": "Bruno Verdi", "colonna": "Pagato", "valore": "sì"}, VERSATO, VERSATO)) is ferma, f"{'sono due: si chiede' if ferma else 'e la stessa riga: si fa'}", no)

# ---- due persone con lo stesso cognome nella stessa riga, e il nome e' proprio quello da togliere, cambiare o aggiungere: li' si chiede (2/1/2027)
TURNI = "Giorno | Mattina | Pomeriggio\nLunedì | Ada Verdi | Ugo Verdi\nMartedì | Bea Moro | Ivo Conti\nMercoledì |  | "
COPPIE = "Coppia | Giocatore 1 | Giocatore 2 | Quota\n1 | Ada Verdi | Ugo Verdi | no\n2 | Bea Moro | Ivo Conti | no"
FAMIGLIE = "Allievo | Genitore | Telefono genitore\nIrene Verdi | Elsa Verdi | 333\nSara Conti | Paolo Conti | 334"
for letto, frase, a, si_chiede in (
        (TURNI, "Nel foglio dei turni togli Verdi da lunedì", {"azione": "cambia_testo", "cerca": "Ada Verdi", "testo": ""}, True),
        (TURNI, "Lunedì Verdi non c'è, al suo posto mettici Bea Moro", {"azione": "cambia_testo", "cerca": "Ada Verdi", "testo": "Bea Moro"}, True),
        (TURNI, "Mercoledì mattina ci va Verdi, segnalo nei turni", {"che": "compila", "righe": [{"Giorno": "Mercoledì", "Mattina": "Ada Verdi"}]}, True),
        (COPPIE, "Verdi si ritira dal torneo, al suo posto metti Leo Riva", {"azione": "cambia_testo", "cerca": "Ugo Verdi", "testo": "Leo Riva"}, True),
        (FAMIGLIE, "Nel foglio cambia Verdi in Verdolini", {"azione": "cambia_testo", "cerca": "Irene Verdi", "testo": "Irene Verdolini"}, True),
        (FAMIGLIE, "Aggiungi Verdi all'elenco della gita", {"che": "aggiungi", "righe": [{"Nome": "Elsa Verdi"}]}, True),
        (COPPIE, "Nel foglio segna che Verdi ha pagato", {"che": "scrivi", "quale": "Ada Verdi", "colonna": "Quota", "valore": "sì"}, False)):
    s = stato("Documenti/foglio.xlsx", frase)
    s["letti_pc"], s["documenti_letti"] = ["«Documenti/foglio.xlsx»\n" + letto], {"Documenti/foglio.xlsx": letto}
    ver(bool(no := Q.nel_file(s, {"file": ["Documenti/foglio.xlsx"], **a}, frase, frase)) is si_chiede, f"{'si chiede' if si_chiede else 'la riga e una sola'}: {frase}", no)

print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
