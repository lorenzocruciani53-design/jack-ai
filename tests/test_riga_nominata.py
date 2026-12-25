"""Con «togli» se ne va dal foglio la riga che ha detto l'utente, e nessun'altra (app/riga_nominata.py, 25/12/2026). Il foglio e le chiamate sono quelli della prova andata male: «Marco sabato non viene a
giocare. Toglilo dal foglio del campo» ha tolto due Marco Grassi e un Paolo Neri. Con le cartelle vere (finte) di file_pc.py, senza AI.

    python tests/test_riga_nominata.py
"""
import datetime
import json
import os
import pathlib
import re
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_API_KEY="", ANTHROPIC_API_KEY="", R2_ACCOUNT_ID="", JACK_PC_DATI=tempfile.mkdtemp(), JACK_SENZA_CORNICE="1")
os.environ.setdefault("SECRET_KEY", "prova")

import asyncio  # noqa: E402

import openpyxl  # noqa: E402

from app import ai_router as R, cestino, collegamento_pc, estranei, file_pc as F, pc_strumenti, quale_dei_due as Q, ragionamento, riga_nominata as N  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:1800]}", flush=True)


BASE = pathlib.Path(tempfile.mkdtemp()).resolve()
CASA = BASE / "Marta"
SC, DOC = CASA / "Desktop", CASA / "Documenti"
for x in (SC, DOC, CASA / "Download"):
    x.mkdir(parents=True)
F.Path.home = staticmethod(lambda: CASA)
pc_strumenti.Path.home = F.Path.home
vere = pc_strumenti._di_sistema
pc_strumenti._di_sistema = lambda p: p != BASE and BASE not in p.parents and vere(p)
F._VERE.update(desktop=SC, download=CASA / "Download", documenti=DOC)
cestino.WINDOWS, cestino.SU_MAC, cestino._CESTINI = False, False, []
F._nel_cestino = lambda p: p.unlink()   # mai nel Cestino vero
domande, chieste = [], []


async def chiedi(utente, pc, azione, a=None, attesa=0, **_):
    chieste.append(dict(a or {}))
    return pc_strumenti.esegui(azione, dict(a or {}))


async def si(stato, *a, **k):
    domande.append(a)
    return ""


async def niente(*a, **k):
    return None

collegamento_pc.chiedi, R._autorizza, R._conferma_messaggio, R._al_via, collegamento_pc.consenti = chiedi, si, si, niente, niente


def stato(chiesto, *prima, versione="21"):
    """Come lo prepara ai_router: con i messaggi di prima, se ci sono."""
    s = {"username": "marta", "conv_id": "c1", "chi": None, "modo": "auto", "messages": [*({"role": c, "content": t} for c, t in prima), {"role": "user", "content": chiesto}], "media": [], "passi": [], "prefs": {},
         "chiesto": chiesto, "user_message": chiesto, "sul_pc": True, "quaderno": ragionamento.Quaderno(chiesto), "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": versione, "sistema": "Windows"}],
         "luogo_pc": {"pc": "pc1", "tipo": "sessione"}, "progetto_codice": None, "chieste": frozenset(), "chieste_pc": frozenset({"file"}), "nomi_attivi": "pc_foglio", "ricevute": [], "comincia": time.time()}
    if prima:
        s["detti_prima"] = list(prima)
    return s


def usa(s, nome="pc_foglio", **a):
    return asyncio.run(R._esegui_sistema(s, nome, a))


TENNIS = [["Giorno", "Ora", "Campo", "Giocatore", "Telefono"], ["venerdì 8 gennaio", "18:00", 1, "Paolo Neri", "333 5550401"], ["sabato 9 gennaio", "9:00", 1, "Giulia Orsini", "333 5550402"],
          ["sabato 9 gennaio", "10:00", 2, "Marco Testa", "333 5550403"], ["sabato 9 gennaio", "11:30", 1, "Elena Pace", "333 5550404"], ["sabato 9 gennaio", "15:00", 1, "Ivan Riva", "333 5550405"],
          ["sabato 9 gennaio", "17:00", 2, "Marco Grassi", "333 5550406"], ["domenica 10 gennaio", "10:00", 1, "Marco Testa", "333 5550403"], ["domenica 10 gennaio", "16:00", 2, "Sara Longo", "333 5550407"],
          ["lunedì 11 gennaio", "19:00", 1, "Marco Grassi", "333 5550406"]]
campo = SC / "prenotazioni tennis.xlsx"


def nuovo(righe=TENNIS, p=campo, foglio="Gennaio", formati=None):
    w = openpyxl.Workbook()
    f = w.active
    f.title = foglio
    for r in righe:
        f.append(r)
    for c, codice in (formati or {}).items():
        for casella in f[c][1:]:
            casella.number_format = codice
    w.save(p)
    domande.clear()
    chieste.clear()


def griglia(p=campo):
    return [[c.value for c in r] for r in openpyxl.load_workbook(p).active.iter_rows()]


def mancano(righe=TENNIS, p=campo):
    """Le righe che non ci sono piu', come numeri di prima."""
    g = griglia(p)
    return [n for n, r in enumerate(righe, 1) if r not in g]


FOGLIO = {"file": "Desktop/prenotazioni tennis.xlsx", "che": "togli"}
MARCO = "Marco sabato non viene a giocare, ha la febbre. Toglilo dal foglio del campo, è prenotazioni tennis.xlsx, sul desktop."
ASTA = "Di «Marco» ce ne sono due, e non ho toccato niente.\n\n```scelta\nQuale intendi?\n- Marco Testa (sabato 9 gennaio, 10:00)\n- Marco Grassi (sabato 9 gennaio, 17:00)\n```"

# ---------------------------------------------------------------- la prova andata male, con la risposta dell'utente
nuovo()
s = stato("Marco Grassi, quello delle cinque.", ("user", MARCO), ("assistant", ASTA))
r = usa(s, **FOGLIO, quale="riga 7")
ver(mancano() == [7] and "Tolta 1 riga" in r and not domande, "Marco Grassi di sabato alle cinque: tolto, senza altre domande", (r, domande))
for quale in ("Marco Grassi", "riga 9", "venerdì 8 gennaio", "sabato 9 gennaio 15:00", "Giulia Orsini", "Paolo Neri"):
    r = usa(s, **FOGLIO, quale=quale)
    ver(mancano() == [7] and r.startswith(("NON FATTO", "Errore")) and not domande, f"poi «{quale}» non si toglie", (r, mancano()))
ver("gia' fatto" in (r := usa(s, **FOGLIO, quale="riga 9")) and "17:00 | 2 | Marco Grassi" in r and "Adesso rispondi all'utente" in r and "lunedì 11 gennaio" in r, "e si dice quale e' gia' stata tolta, e che adesso si risponde", r)
nuovo()
s = stato("Marco Grassi, quello delle cinque.", ("user", MARCO), ("assistant", ASTA))
for quale in ("Marco Grassi di lunedì", "lunedì 11 gennaio", "riga 10", "riga 2", "Marco Testa sabato"):
    r = usa(s, **FOGLIO, quale=quale)
    ver(not mancano() and r.startswith(("NON FATTO", "Errore")), f"e se comincia da «{quale}» non si toglie niente", (r, mancano()))
r = usa(s, **FOGLIO, quale="riga 10")
ver('"quale": "riga 7"' in r and "17:00" in r and '"che": "togli"' in r, "ma si scrive la chiamata giusta", r)
pronta = json.JSONDecoder().raw_decode(r.split("pc_foglio con ", 1)[1])[0]
r = usa(s, **pronta)
ver(mancano() == [7] and "Tolta 1 riga" in r, "e quella chiamata funziona", (r, pronta))
r = usa(s, "pc_file_cambia", azione="annulla")
ver(not mancano() and not s.get("righe_tolte"), "con «annulla» la riga torna", (r, s.get("righe_tolte")))
r = usa(s, **FOGLIO, quale="riga 7")
ver(mancano() == [7], "e si puo' togliere di nuovo", r)

# ---- senza la risposta: di Marco, sabato, ce ne sono due
for quale in ("riga 7", "riga 4", "Marco Grassi sabato"):
    nuovo()
    s = stato(MARCO)
    r = usa(s, **FOGLIO, quale=quale)
    d = Q.domanda(s)
    ver(not mancano() and r.startswith("NON FATTO") and "Marco Testa" in d and "Marco Grassi" in d and "17:00" in d and "Quale intendi?" in d, f"«{quale}», e l'utente ha detto solo Marco: si chiede quale", (r, d, mancano()))
    r = usa(s, **FOGLIO, quale=quale)
    ver(not mancano() and r.startswith("NON FATTO"), "e se insiste non si toglie lo stesso", (r, mancano()))
for risposta, giusta, sbagliata in (("Marco Testa (sabato 9 gennaio, 10:00)", 4, 7), ("il secondo", 7, 4), ("Quello delle 10", 4, 7), ("Grassi", 7, 4), ("alle cinque del pomeriggio", 7, 4), ("il primo", 4, 7), ("the one at 5 pm", 7, 4), ("No, quello di domenica", 8, 7),
                                    ("Quello che gioca alle 17:00 sul campo 2, scusa se non te l'avevo detto subito ma non ricordavo il cognome", 7, 4)):
    nuovo()
    s = stato(risposta, ("user", MARCO), ("assistant", ASTA))
    r = usa(s, **FOGLIO, quale=f"riga {sbagliata}")
    ver(not mancano() and r.startswith("NON FATTO"), f"risponde «{risposta[:40]}»: la riga {sbagliata} no", (r, mancano()))
    r = usa(s, **FOGLIO, quale=f"riga {giusta}")
    ver(mancano() == [giusta] and (not domande or len(risposta) > 60 or "pm" in risposta), f"risponde «{risposta[:40]}»: la riga {giusta} si'", (r, mancano(), domande))   # se la risposta e' lunga il permesso si chiede, come prima

# ---------------------------------------------------------------- quello che ha chiesto davvero si toglie, senza domande
for detto, chiamate, voluta in (
        ("Togli tutte le prenotazioni di Marco Grassi da prenotazioni tennis.xlsx", [{"quale": "Marco Grassi", "tutte": True}], [7, 10]), ("Togli tutte le prenotazioni di Marco Grassi da prenotazioni tennis.xlsx", [{"quale": "riga 7"}, {"quale": "riga 9"}], [7, 10]),
        ("Togli le prenotazioni di Marco Grassi dal foglio prenotazioni tennis.xlsx", [{"quale": "riga 10"}, {"quale": "riga 7"}], [7, 10]), ("In prenotazioni tennis.xlsx togli Giulia Orsini e Elena Pace", [{"quale": "Giulia Orsini"}, {"quale": "Elena Pace"}], [3, 5]),
        ("Da prenotazioni tennis.xlsx togli Paolo Neri", [{"quale": "Paolo Neri"}], [2]), ("Togli la prenotazione di lunedì in prenotazioni tennis.xlsx", [{"quale": "riga 10"}], [10]), ("Togli la riga 5 da prenotazioni tennis.xlsx", [{"quale": "riga 5"}], [5]),
        ("Togli le righe 5 e 8 da prenotazioni tennis.xlsx", [{"quale": "riga 5"}, {"quale": "riga 7"}], [5, 8]), ("Svuota la settimana in prenotazioni tennis.xlsx", [{"quale": [f"riga {n}" for n in range(2, 10)]}, {"quale": "riga 2"}], [2, 3, 4, 5, 6, 7, 8, 9, 10]),
        ("Togli da prenotazioni tennis.xlsx le prenotazioni di sabato", [{"quale": "sabato", "tutte": True}], [3, 4, 5, 6, 7]), ("Marco Grassi e Paolo Neri non vengono più: toglili da prenotazioni tennis.xlsx", [{"quale": "Marco Grassi", "tutte": True}, {"quale": "Paolo Neri"}], [2, 7, 10]),
        ("Remove Sara Longo from prenotazioni tennis.xlsx", [{"quale": "Sara Longo"}], [9]), ("Cancel the Saturday booking at 3 pm in prenotazioni tennis.xlsx, delete the row", [{"quale": "riga 6"}], [6]), ("Togli l'ultima riga di prenotazioni tennis.xlsx", [{"quale": "riga 10"}], [10]),
        ("Togli Marco Grassi di lunedì da prenotazioni tennis.xlsx e segna che Sara Longo ha pagato", [{"quale": "riga 10"}], [10]), ("elimina la prenotazione delle undici e mezza in prenotazioni tennis.xlsx", [{"quale": "Elena Pace"}], [5]),
        ("Togli Marco Testa di sabato e Marco Grassi di lunedì da prenotazioni tennis.xlsx", [{"quale": "riga 4"}, {"quale": "riga 9"}], [4, 10]), ("Togli Ivan Riba da prenotazioni tennis.xlsx", [{"quale": "Ivan Riva"}], [6])):
    nuovo()
    s = stato(detto)
    r = [usa(s, **FOGLIO, **a) for a in chiamate]
    ver(mancano() == voluta and (not domande or "Svuota" in detto), f"si toglie: «{detto[:75]}»", (r, mancano(), domande))   # «svuota» chiede il permesso, come prima

# ---- e quello che non ha chiesto no
for detto, a, dice in (("Togli le prenotazioni di sabato di Marco Testa da prenotazioni tennis.xlsx", {"quale": "Marco Testa", "tutte": True}, "sabato"), ("Togli la riga 5 da prenotazioni tennis.xlsx", {"quale": "riga 6"}, '"quale": "riga 5"'),
                       ("Togli Paolo Neri da prenotazioni tennis.xlsx", {"quale": "Ivan Riva"}, "Paolo Neri"), ("Togli Marco Grassi, non quello di lunedì, da prenotazioni tennis.xlsx", {"quale": "riga 10"}, "lasciare"),
                       ("Togli Marco Grassi da prenotazioni tennis.xlsx", {"quale": "Marco Grassi", "tutte": True}, "Marco Grassi"), ("Togli la prenotazione di sabato alle 15 da prenotazioni tennis.xlsx", {"quale": "riga 7"}, "Ivan Riva")):
    nuovo()
    s = stato(detto)
    r = usa(s, **FOGLIO, **a)
    ver(not mancano() and r.startswith("NON FATTO") and dice in r + Q.domanda(s), f"non si toglie: «{detto[:60]}» con {json.dumps(a)[:60]}", (r, mancano()))
nuovo()
s = stato("Togli le righe 5 e 8 da prenotazioni tennis.xlsx")
usa(s, **FOGLIO, quale="riga 5")
r = usa(s, **FOGLIO, quale="riga 8")
ver(mancano() == [5] and "scalati" in r and '"quale": "riga 7"' in r, "tolta la 5, la 8 di prima e' la 7", (r, mancano()))

# ---- una riga che non ha nominato: prima la vede lui
nuovo()
s = stato("Togli mia sorella da prenotazioni tennis.xlsx, sul desktop")
r = usa(s, **FOGLIO, quale="Sara Longo")
ver(len(domande) == 1 and "Sara Longo" in str(domande[0]) and mancano() == [9], "«mia sorella» non e' scritta nel foglio: si chiede il permesso, con davanti la riga", (r, domande))
nuovo()
s = stato("Ok, toglilo da prenotazioni tennis.xlsx", ("user", "Chi c'è sabato alle 11 e mezza?"), ("assistant", "Sabato alle 11:30 sul campo 1 c'è Elena Pace."))
r = usa(s, **FOGLIO, quale="Elena Pace")
ver(mancano() == [5] and not domande, "l'aveva appena nominata Jack: si toglie e basta", (r, domande))
nuovo()
s = stato("Togli la prenotazione di Sara Longo di sabato da prenotazioni tennis.xlsx")
r = usa(s, **FOGLIO, quale="Sara Longo")
ver(len(domande) == 1 and "domenica 10 gennaio" in str(domande[0]), "ha detto sabato, e la sua e' di domenica: la vede prima", (r, domande))

# ---- date vere, numeri, altri fogli, chi non ha pagato
QUOTE = [["Tessera", "Cognome e nome", "Scadenza", "Quota", "Pagata"], [31, "Longo Fabio", datetime.date(2026, 12, 28), 40, "sì"], [32, "Riva Lucia", datetime.date(2027, 1, 9), 40, "no"], [34, "Longo Fabio", datetime.date(2027, 1, 9), 25.5, "no"], [40, "Neri Agata", datetime.date(2027, 2, 1), 40, "sì"]]
quote = DOC / "quote.xlsx"
for detto, chiamate, voluta, ferma in (("Togli chi non ha pagato da quote.xlsx nei Documenti", [{"quale": "no", "tutte": True}], [3, 4], 0), ("Togli il socio 34 da quote.xlsx nei Documenti", [{"quale": "34"}], [4], 0), ("Togli il socio 34 da quote.xlsx nei Documenti", [{"quale": "riga 2"}], [], 1),
                                       ("Togli Longo Fabio, quello che scade il 9 gennaio, da quote.xlsx nei Documenti", [{"quale": "riga 4"}], [4], 0), ("Togli Longo Fabio, quello che scade il 9 gennaio, da quote.xlsx nei Documenti", [{"quale": "riga 2"}], [], 1),
                                       ("Togli Longo Fabio da quote.xlsx nei Documenti, quello da 25,50", [{"quale": "riga 4"}], [4], 0), ("Togli Longo Fabio da quote.xlsx nei Documenti", [{"quale": "riga 4"}], [], 1), ("Togli Neri Agata e il socio 32 da quote.xlsx nei Documenti", [{"quale": "Neri Agata"}, {"quale": "riga 3"}], [3, 5], 0)):
    nuovo(QUOTE, quote, "Soci", {"C": "DD/MM/YYYY"})
    s = stato(detto)
    r = [usa(s, file="Documenti/quote.xlsx", che="togli", **a) for a in chiamate]
    g = [x[0] for x in griglia(quote)]
    ver([n for n, x in enumerate(QUOTE, 1) if x[0] not in g] == voluta and any(x.startswith("NON FATTO") for x in r) is bool(ferma) and not domande, f"{'si ferma' if ferma else 'si toglie'}: «{detto[:75]}»", (r, g, domande))
nuovo()
nuovo(QUOTE, quote, "Soci", {"C": "DD/MM/YYYY"})
s = stato("Paolo Neri si è trasferito: toglilo da prenotazioni tennis.xlsx sul desktop e da soci tennis.xlsx nei Documenti")
nuovo([["Nome", "Telefono"], ["Paolo Neri", "333 5550401"], ["Ivan Riva", "333 5550405"]], DOC / "soci tennis.xlsx", "Soci")
r = [usa(s, **FOGLIO, quale="Paolo Neri"), usa(s, file="Documenti/soci tennis.xlsx", che="togli", quale="Paolo Neri")]
ver(mancano() == [2] and [x[0] for x in griglia(DOC / "soci tennis.xlsx")] == ["Nome", "Ivan Riva"] and not domande, "lo stesso, da due file: vanno via tutte e due", (r, domande))

# ---- con «Ignora autorizzazioni» le domande non si fanno, ma la riga sbagliata non si toglie nemmeno li'
nuovo()
s = {**stato("Togli mia sorella da prenotazioni tennis.xlsx"), "modo": "ignora"}
usa(s, **FOGLIO, quale="Sara Longo")
ver(mancano() == [9] and not domande, "Ignora autorizzazioni: come prima", domande)
s = {**stato("Togli Paolo Neri da prenotazioni tennis.xlsx"), "modo": "ignora"}
r = usa(s, **FOGLIO, quale="Ivan Riva")
ver(mancano() == [9] and "Paolo Neri" in r, "ma la riga di un altro no", r)

# ---- la richiesta intera, con le chiamate della prova andata male: se ne va una riga sola
async def nessuno(*_a, **_k):
    return json.dumps({"pezzi": [], "manca": ""})


def jack(testo, *mosse, prima=()):
    collegamento_pc._SEMPRE.clear()
    coda, volte = list(mosse), []

    async def modello(messages, model, tools=None, **k):
        volte.append([dict(m) for m in messages])
        m = coda.pop(0) if coda else "Ho tolto Marco Grassi di sabato 9 gennaio alle 17:00."
        if isinstance(m, str):
            return {"choices": [{"message": {"role": "assistant", "content": m}}]}
        return {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": f"t{len(volte)}{i}", "type": "function", "function": {"name": "pc_foglio", "arguments": json.dumps({**FOGLIO, **a})}} for i, a in enumerate(m)]}}]}
    R._chiama_con_riserve, R._una_riga = modello, nessuno
    R._pc_dell_utente = lambda u: [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": "21", "sistema": "Windows"}]

    async def tutto():
        R._EVENTI.set(lambda tipo, dato="": None)
        return await R.chat_completion([{"role": c, "content": t} for c, t in prima], testo, username="marta", conv_id_corrente="c1", progetto_codice="pr", modo_code="auto", luogo_pc={"pc": "pc1", "pc_nome": "PC1", "cartella": "C:\\x", "tipo": "sessione"})
    return asyncio.run(tutto()), volte


nuovo()
r, v = jack(MARCO, [{"quale": "riga 7"}], [{"quale": "Marco Grassi"}], "Fatto!")
ver(not mancano() and "Quale intendi?" in r["reply"] and "Marco Testa" in r["reply"] and "17:00" in r["reply"], "la richiesta intera: di Marco ce ne sono due, e lo chiede", r["reply"])
nuovo()
r, v = jack("Marco Grassi, quello delle cinque.", [{"quale": "Marco Grassi"}], [{"quale": "riga 7"}], [{"quale": "riga 9"}], [{"quale": "Marco Grassi"}], [{"quale": "venerdì 8 gennaio"}], prima=(("user", MARCO), ("assistant", r["reply"])))
ver(mancano() == [7] and "Marco Grassi" in r["reply"] and "Quale intendi" not in r["reply"], "e alla risposta se ne va solo quella", (r["reply"], mancano()))

# ---- codici, numeri e ore detti in altri modi
ordini = DOC / "ordini.xlsx"
CODICI = [["Ordine", "Cliente", "Totale"], ["A-101", "Verdolini", 120], ["A-102", "Bassi", 80], ["B-7", "Neri", 45]]
FATTURE = [["Numero", "Cliente", "Importo"], ["44/2026", "Verdolini", 100], ["45/2026", "Bassi", 200], ["7/2026", "Neri", 50]]
NUMERI = [["Numero", "Cliente", "Importo"], [44, "Verdolini", 100], [45, "Bassi", 200], [7, "Neri", 50]]
for righe, testo, giusta, sbagliata in ((CODICI, "Togli l'ordine A-102 da ordini.xlsx nei Documenti", "A-102", 2), (CODICI, "Togli l'ordine a102 da ordini.xlsx nei Documenti", "riga 3", 4), (FATTURE, "Togli la fattura 45/2026 da ordini.xlsx nei Documenti", "45/2026", 2),
                                        (NUMERI, "Togli la fattura quarantacinque da ordini.xlsx nei Documenti", "45", 4)):
    nuovo(righe, ordini, "Foglio1")
    r = usa(stato(testo), file="Documenti/ordini.xlsx", che="togli", quale=giusta)
    ver(mancano(righe, ordini) == [3] and not domande, f"«{testo[:44]}»: se ne va lui, senza chiedere il permesso", (r, domande))
    nuovo(righe, ordini, "Foglio1")
    r = usa(stato(testo), file="Documenti/ordini.xlsx", che="togli", quale=f"riga {sbagliata}")
    ver(r.startswith("NON FATTO") and "E' la riga 3" in r and not mancano(righe, ordini), "un'altra riga no, e si dice qual e'", r)
nuovo(NUMERI, ordini, "Foglio1")
r = usa(stato("Togli la fattura 7 da ordini.xlsx nei Documenti"), file="Documenti/ordini.xlsx", che="togli", quale="Neri")
ver(mancano(NUMERI, ordini) == [4] and not domande, "la fattura 7 e' quella col numero 7", (r, domande))
for testo in ("Remove the one at 5pm from prenotazioni tennis.xlsx on the desktop", "Togli quello delle cinque in punto da prenotazioni tennis.xlsx, sul desktop", "Togli la prenotazione delle 17,00 da prenotazioni tennis.xlsx, sul desktop"):
    nuovo()
    r = usa(stato(testo), **FOGLIO, quale="riga 7")
    ver(mancano() == [7] and not domande, f"«{testo[:44]}»: la riga delle 17:00", (r, domande))
    nuovo()
    r = usa(stato(testo), **FOGLIO, quale="riga 2")
    ver("E' la riga 7" in r and not mancano(), "e non un'altra", r)

for quale in ({"Giocatore": "Marco Grassi", "Giorno": "sabato 9 gennaio"}, "Marco Grassi riga 7", "sabato 9 gennaio | 17:00 | 2 | Marco Grassi"):
    nuovo()
    r = usa(stato("Togli Marco Grassi di sabato da prenotazioni tennis.xlsx, sul desktop"), **FOGLIO, quale=quale)
    ver(mancano() == [7] and not domande, f"la riga detta cosi': {str(quale)[:50]}", (r, domande))

# ---- due mesi, due fogli
FEBBRAIO = [TENNIS[0], ["lunedì 8 febbraio", "19:00", 1, "Marco Grassi", "333 5550406"], ["sabato 13 febbraio", "17:00", 2, "Sara Longo", "333 5550407"]]


def due_mesi():
    nuovo()
    w = openpyxl.load_workbook(campo)
    f = w.create_sheet("Febbraio")
    for r in FEBBRAIO:
        f.append(r)
    w.save(campo)


def febbraio():
    return [[c.value for c in r] for r in openpyxl.load_workbook(campo)["Febbraio"].iter_rows()]


due_mesi()
s = stato("Togli Marco Grassi di sabato alle cinque da prenotazioni tennis.xlsx, sul desktop")
r = usa(s, **FOGLIO, foglio="Gennaio", quale="riga 7")
ver(mancano() == [7], "dal foglio di gennaio se ne va la sua", r)
r = usa(s, **FOGLIO, foglio="Febbraio", quale="Marco Grassi")
ver(r.startswith("NON FATTO") and "gia' fatto" in r and febbraio() == FEBBRAIO, "e da quello di febbraio, che non ha nominato, nessuna", r)
due_mesi()
s = stato("Togli Marco Grassi da prenotazioni tennis.xlsx, sul desktop: quello di lunedì 11 gennaio e quello di lunedì 8 febbraio")
r = usa(s, **FOGLIO, foglio="Gennaio", quale="riga 10")
ver(mancano() == [10], "due mesi detti: prima gennaio", r)
r = usa(s, **FOGLIO, foglio="Febbraio", quale="Marco Grassi")
ver(len(febbraio()) == 2 and febbraio()[1] == FEBBRAIO[2], "poi febbraio", r)

# ---- «togli il telefono di Rossi»: si svuota una casella, e la riga resta
RUBRICA = [["Nome", "Telefono", "Email", "Note", "Quota"], ["Paolo Neri", "333 5550401", "paolo@esempio.it", None, 30], ["Marco Grassi", "333 5550406", "marco@esempio.it", "chiama la sera", 30], ["Bice Mori", "333 5550409", "bice@esempio.it", None, 25]]
rubrica = DOC / "rubrica.xlsx"
for testo, colonna in (("Togli il telefono di Marco Grassi da rubrica.xlsx nei Documenti", "Telefono"), ("Nella rubrica.xlsx cancella il numero di telefono a Marco Grassi", "Telefono"), ("Marco Grassi ha cambiato casa: leva la mail dalla rubrica.xlsx", "Email"), ("Elimina la nota su Marco Grassi in rubrica.xlsx", "Note"),
                       ("Remove Grassi's phone number from rubrica.xlsx", "Telefono"), ("Delete the phone of Marco Grassi in rubrica.xlsx", "Telefono"), ("A Marco Grassi togli l'email, è vecchia. rubrica.xlsx", "Email"), ("togli il vecchio cellulare di Marco Grassi da rubrica.xlsx", "Telefono"),
                       ("cancella mail di Marco Grassi, rubrica.xlsx nei Documenti", "Email"), ("Remove the email address of Marco Grassi from rubrica.xlsx", "Email"), ("Togli il numero di Marco Grassi da rubrica.xlsx", "Telefono")):
    nuovo(RUBRICA, rubrica, "Foglio1")
    s = stato(testo)
    r = usa(s, file="Documenti/rubrica.xlsx", che="togli", quale="Marco Grassi")
    ver(r.startswith("NON FATTO") and f"solo «{colonna}»" in r and '"che": "scrivi"' in r and not mancano(RUBRICA, rubrica), f"«{testo[:60]}»: la riga resta", r)
    pronta = json.loads(re.search(r"pc_foglio con (\{.*?\})(?:$|, poi)", r)[1]) if r.startswith("NON FATTO") else {}
    r = usa(s, **pronta) if pronta else r
    g = griglia(rubrica)
    ver(len(g) == 4 and not g[2][RUBRICA[0].index(colonna)] and g[2][0] == "Marco Grassi" and [x for x in g if x[0] != "Marco Grassi"] == [x for x in RUBRICA if x[0] != "Marco Grassi"], "e la chiamata pronta svuota solo quella casella", (r, g))
nuovo(RUBRICA, rubrica, "Foglio1")
r = usa(stato("Togli la mail e il telefono di Marco Grassi da rubrica.xlsx nei Documenti"), file="Documenti/rubrica.xlsx", che="togli", quale="Marco Grassi")
ver("«Email» e «Telefono»" in r and "poi lo stesso con «Telefono»" in r and not mancano(RUBRICA, rubrica), "due caselle insieme", r)
for testo in ("Togli Marco Grassi da rubrica.xlsx nei Documenti", "Togli Marco Grassi e il suo telefono da rubrica.xlsx nei Documenti", "Cancella i dati di Marco Grassi da rubrica.xlsx nei Documenti", "Togli il nome di Marco Grassi da rubrica.xlsx nei Documenti", "Togli il numero 333 5550406 da rubrica.xlsx nei Documenti",
              "Togli la riga col telefono di Marco Grassi, rubrica.xlsx nei Documenti", "Marco Grassi non risponde al telefono: toglilo da rubrica.xlsx nei Documenti", "Togli chi ha il telefono 333 5550406, rubrica.xlsx nei Documenti", "Togli la nota spese di Marco Grassi da rubrica.xlsx nei Documenti",
              "Remove Marco Grassi's row from rubrica.xlsx"):
    nuovo(RUBRICA, rubrica, "Foglio1")
    r = usa(stato(testo), file="Documenti/rubrica.xlsx", che="togli", quale="Marco Grassi")
    ver(mancano(RUBRICA, rubrica) == [3], f"«{testo[:60]}»: la riga se ne va", r)
OGGETTI = [["Oggetto", "Dove", "Telefono"], ["Telefono di Marco Grassi", "cassetto", None], ["Chiavi", "ingresso", "333 5550411"]]
nuovo(OGGETTI, rubrica, "Foglio1")
r = usa(stato("Togli il telefono di Marco Grassi da rubrica.xlsx nei Documenti, l'ha ripreso"), file="Documenti/rubrica.xlsx", che="togli", quale="Telefono di Marco Grassi")
ver(mancano(OGGETTI, rubrica) == [2], "se «il telefono di Marco» e' la voce della riga, si toglie la riga", r)

# ---- i giri verso il PC: detta col nome, e ce n'e' una sola, non si cerca un'altra volta
nuovo()
r = usa(stato("Togli Sara Longo da prenotazioni tennis.xlsx, sul desktop"), **FOGLIO, quale="Sara Longo")
ver(mancano() == [9] and len([c for c in chieste if c.get("azione") == "foglio"]) == 2, "due giri: prima la guarda, poi la toglie", (r, chieste))
nuovo()
r = usa(stato("Togli Sara Longo da prenotazioni tennis.xlsx, sul desktop"), **FOGLIO, quale="riga 9")
ver(mancano() == [9] and len([c for c in chieste if c.get("azione") == "foglio"]) == 3, "col numero se ne fa uno in piu', per sapere se ce n'e' un'altra", (r, chieste))

# ---- in fretta anche su un foglio grande, e dati storti
grande = [["Giorno", "Ora", "Campo", "Giocatore", "Telefono"]] + [[datetime.date(2026, 1, 1) + datetime.timedelta(i % 700), f"{8 + i % 12}:00", i % 4 + 1, f"{('Marco', 'Paolo', 'Giulia', 'Elena', 'Ivan')[i % 5]} Verdolini{i // 5}", f"333 {i:07d}"] for i in range(20000)]
nuovo(grande, DOC / "grande.xlsx", "Anno", {"A": "DD/MM/YYYY"})
s = stato("Togli Giulia Verdolini1500 da grande.xlsx nei Documenti")
via = time.process_time()   # non l'orologio: insieme girano altre prove
r = usa(s, file="Documenti/grande.xlsx", che="togli", quale="Giulia Verdolini1500")
quanto = time.process_time() - via
ver("Tolta 1 riga" in r and quanto < 15, f"20.000 righe: {quanto:.1f} secondi", (r[:300], quanto))
via = time.process_time()
r = usa(stato("Giulia Verdolini1501 gioca sul campo 3, segnalo in grande.xlsx nei Documenti"), file="Documenti/grande.xlsx", che="scrivi", quale="Giocatore: Giulia Verdolini1501 | Ora: 15:00 | Telefono: 333 0007507", colonna="Campo", valore=3)
quanto = time.process_time() - via
ver("333 0007507" in r and not r.startswith("NON") and quanto < 10, f"e la riga copiata dall'elenco si trova in {quanto:.1f} secondi", (r[:300], quanto))
for storto in ({}, {"quale": None}, {"quale": 7}, {"quale": ["riga 7", None]}, {"quale": {"a": 1}}, {"righe": "x"}):
    nuovo()
    r = usa(stato(MARCO), **FOGLIO, **storto)
    ver(isinstance(r, str) and (not mancano() or len(mancano()) == 1), f"dati storti: {storto}", r)
for x in (None, "", 7, "- riga 7: ", "- riga 7: a | b: c | "):
    ver(isinstance(N.righe_dette(x), list), f"testo storto: {x!r}")

print(f"\n{sum(esiti)}/{len(esiti)} superati")
sys.exit(0 if all(esiti) else 1)
