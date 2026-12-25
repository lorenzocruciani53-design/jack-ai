"""Usare una finestra senza mouse, e quelle da amministratore (22/12/2026). Le finestre sono finte."""
import asyncio, os, pathlib, sys, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="",
                  SECRET_KEY="t", JACK_PERSONALE="")
from app import ai_router as R, azioni_pc, collegamento_pc, cornice, dove_app, elementi, insieme, mac, pc_chiudi, pc_schermo, posto
from app import senza_mouse as M, turno_schermo

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)

F = [{"hwnd": 1, "titolo": "Fatture 2026 - Gestionale", "exe": "gest.exe"}, {"hwnd": 2, "titolo": "Fatture 2025 - Gestionale", "exe": "gest.exe"},
     {"hwnd": 3, "titolo": "Jack", "exe": "jack.exe"}, {"hwnd": 4, "titolo": "Prompt - prova", "exe": "cmd.exe"},
     {"hwnd": 5, "titolo": "Gestione attività", "exe": "taskmgr.exe"}, {"hwnd": 6, "titolo": "Calcolatrice", "exe": "calc.exe"}]
M.PREPARA = 0
E = [{"n": "Salva", "t": "Button", "x": 50, "y": 50, "p": False, "v": "", "c": False},
     {"n": "Cliente", "t": "Edit", "x": 50, "y": 90, "p": False, "v": "Rossi", "c": False},
     {"n": "Parola segreta", "t": "Edit", "x": 50, "y": 130, "p": True, "v": "", "c": False}]
fatte, stato = [], {"davanti": 99, "fermo": 100, "come": "bene"}


def agisci(hwnd, e, zona, testo):
    fatte.append((hwnd, e["n"], testo))
    if stato["come"] == "lento": time.sleep(0.6)
    if stato["come"] == "rotto": raise OSError("no")
    if stato["come"] == "col mouse": raise M.Errore("si preme solo col mouse")
    return "Scritto" if testo is not None else "Premuto"
scritto_vero, M._scritto = M._scritto, lambda hwnd, e, zona: e["v"]
mac.SU_MAC, posto.WINDOWS = False, True
M._finestre, M._ridotta, M._fermo_da, M._agisci = lambda: F, lambda h: h == 6, lambda: stato["fermo"], agisci
elementi._interroga = lambda **k: {"finestra": "x", "elementi": [dict(e) for e in E], "hwnd": k["finestra"]}
dove_app.da_amministratore = lambda h: h == 5
posto._zona, posto._davanti, posto._titolo = lambda h: (0, 0, 400, 300), lambda: stato["davanti"], lambda h: "Gestione attività"
turno_schermo.un_altro = lambda: None
cornice.fermato = lambda: False


def J(chat, azione, **a):
    return pc_strumenti.esegui(f"schermo_{azione}", {"chat": chat, "titolo": "", "entro": 30, **a})
from app import pc_strumenti

for quale, parola in (("Gestionale", "piu' d'una"), ("Jack", "nessuna finestra"), ("Prompt - prova", "esegui_comando"), ("inesistente", "nessuna finestra"),
                      ("Gestione attività", "amministratore"), ("Calcolatrice", "ridotta a icona"), ("", "Dimmi quale")):
    r = J("a", "finestra_leggi", finestra=quale)
    ver(not r["ok"] and parola in r["errore"], f"«{quale}»: {parola}", r)
r = J("a", "finestra_leggi", finestra="Fatture 2026")
ver(r["ok"] and "1. pulsante: Salva" in r["testo"] and "2026" in r["testo"], "legge quella giusta, anche dietro", r)
r = J("b", "finestra_usa", finestra="Fatture 2026", numero=1, nome="Salva")
ver(not r["ok"] and not fatte, "i numeri letti da un'altra chat non valgono", r)
r = J("a", "finestra_usa", finestra="Fatture 2025", numero=1, nome="Salva")
ver(not r["ok"] and not fatte, "ne' quelli di un'altra finestra", r)
r = J("a", "finestra_usa", finestra="Fatture 2026", numero=1, nome="Salva")
ver(r["ok"] and fatte == [(1, "Salva", None)] and "Premuto" in r["testo"], "preme una volta", (r, fatte)); fatte.clear()
r = J("a", "finestra_usa", finestra="Fatture 2026", numero=2, nome="Cliente", testo=" Mario")
ver(fatte == [(1, "Cliente", "Rossi Mario")], "scrive in aggiunta", fatte); fatte.clear()
J("a", "finestra_usa", finestra="Fatture 2026", numero=2, nome="Cliente", testo="Verdi", sostituisci=True)
ver(fatte == [(1, "Cliente", "Verdi")], "o al posto di quello che c'era", fatte); fatte.clear()
# una nota di piu' righe: nell'elenco gli «a capo» sono spazi, e aggiungendo una parola andavano persi (25/12/2026)
E.append({"n": "Note", "t": "Edit", "x": 50, "y": 170, "p": False, "v": "uova burro", "c": False})
J("a", "finestra_leggi", finestra="Fatture 2026")
campo = {"v": "uova\r\nburro"}
M._scritto, M._ritrova, U_vera = scritto_vero, lambda h, e, z: (types.SimpleNamespace(UIA_ValuePatternId=1, IUIAutomationValuePattern=2), types.SimpleNamespace(
    GetCurrentPattern=lambda n: types.SimpleNamespace(QueryInterface=lambda i: types.SimpleNamespace(CurrentValue=campo["v"])) if campo["v"] is not None else None)), M._ritrova
r = J("a", "finestra_usa", finestra="Fatture 2026", numero=4, nome="Note", testo="\r\nlatte")
ver(fatte == [(1, "Note", "uova\r\nburro\r\nlatte")], "aggiungendo a una nota di due righe, le due righe restano due", (fatte, r)); fatte.clear()
campo["v"] = None
r = J("a", "finestra_usa", finestra="Fatture 2026", numero=4, nome="Note", testo=" latte")
ver(not r["ok"] and not fatte and "non si legge" in r["errore"], "se quello che c'e' non si legge non lo cancella", (fatte, r)); fatte.clear()
M._scritto, M._ritrova = lambda hwnd, e, zona: e["v"], U_vera
E.pop(); J("a", "finestra_leggi", finestra="Fatture 2026")
r = J("a", "finestra_usa", finestra="Fatture 2026", numero=3, nome="Parola segreta", testo="x")
ver(not r["ok"] and not fatte and "password" in r["errore"], "le password no", r)
r = J("a", "finestra_usa", finestra="Fatture 2026", numero=1, nome="Elimina")
ver(not r["ok"] and not fatte, "numero e nome che non vanno d'accordo: niente", r)
stato.update(davanti=1, fermo=1)
r = J("a", "finestra_usa", finestra="Fatture 2026", numero=1, nome="Salva")
ver(not r["ok"] and not fatte and "L'utente sta usando il PC" in r["errore"], "l'utente ci sta scrivendo dentro: aspetta", r)
stato.update(davanti=99, come="col mouse")
r = J("a", "finestra_usa", finestra="Fatture 2026", numero=1, nome="Salva")
ver(not r["ok"] and "col mouse" in r["errore"] and len(fatte) == 1, "il programma non lo permette: lo dice", r); fatte.clear()
stato["come"], M.ASPETTA_PRESSIONE = "lento", 0.1
r = J("a", "finestra_usa", finestra="Fatture 2026", numero=1, nome="Salva")
ver(r["ok"] and "NON rifarlo" in r["testo"] and len(fatte) == 1, "non risponde subito: non ripete e non dice «fatto»", r)
time.sleep(0.7); stato["come"] = "bene"; fatte.clear()

# --- la finestrella ha lo stesso titolo del suo programma: non sono due programmi (24/12/2026)
F.append({"hwnd": 11, "titolo": "Fatture 2026 - Gestionale", "exe": "gest.exe"})
M._padrona = lambda h: 1 if h == 11 else h
r = J("a", "finestra_leggi", finestra="Fatture 2026 - Gestionale")
ver(r["ok"], "una domanda aperta col titolo del programma: vale il programma", r)
F[-1]["titolo"], M._padrona = "Fatture 2026 - Gestionale", lambda h: h
ver("piu' d'una" in str(J("a", "finestra_leggi", finestra="Fatture 2026 - Gestionale")), "due programmi uguali restano due", r)
F.pop()

# --- il programma ha un titolo piu' lungo della sua domanda: «Gestionale» e «Fatture 2026 - Gestionale» (24/12/2026)
F.append({"hwnd": 11, "titolo": "Fatture 2026", "exe": "gest.exe"})
M._padrona = lambda h: 1 if h == 11 else h
fatte.clear()
r = J("a", "finestra_usa", finestra="Fatture 2026", nome="Salva")
ver(r["ok"] and fatte == [(1, "Salva", None)], "risponde alla domanda con l'elenco che ha appena letto", (r, fatte)); fatte.clear()
r = J("c", "finestra_leggi", finestra="Fatture 2026")
ver(r["ok"] and "«Fatture 2026»" in r["testo"], "una chat che non ha letto niente legge la domanda", r)
r = J("c", "finestra_usa", finestra="Fatture 2026", nome="Salva")
ver(r["ok"] and fatte == [(11, "Salva", None)], "e risponde a quella", (r, fatte)); fatte.clear()
F.pop()
M._padrona = lambda h: h

# --- un programma .NET che ha aperto una domanda non risponde finche' non si chiude (24/12/2026)
import threading  # noqa: E402

from app import occupati as O, elenchi_grandi, finestra_file  # noqa: E402
aperte, libera = [(1, 77), (99, 5)], threading.Event()
posto._processo, posto._pila = lambda h: {1: 77, 20: 77}.get(h, 5), lambda: [(h, p, 0, 0, 10, 10) for h, p in aperte]
MANDATI, SPENTE = [], {1}   # la finestra del programma, dietro alla sua domanda


class U:
    PostMessageW = staticmethod(lambda h, m, w, l: MANDATI.append((h, m)) or 1)
    IsWindowVisible = IsWindow = staticmethod(lambda h: 1)
    IsWindowEnabled = staticmethod(lambda h: h not in SPENTE)
    GetAncestor = staticmethod(lambda h, _che: h if h < 30 else 40 if h in (37, 38) else 9)   # la finestra di quel pulsante
    GetWindowLongW = staticmethod(lambda h, _che: {37: 0x50010001, 38: 0x50010003}.get(h, 0x50010000))   # 37 = il pulsante predefinito, 38 = una casella da spuntare
    GetDlgCtrlID = staticmethod(lambda h: {37: 2, 38: 5}.get(h, 0))


O._u = lambda: U
appeso = threading.Thread(target=libera.wait, daemon=True)
O.premendo(1, appeso)
appeso.start()
aperte.insert(0, (20, 77))
ver(not O.occupato(1), "appena premuto: un secondo glielo si da'")
O.ATTESA = 0.0
ver(O.occupato(1) and O.occupato(20) and not O.occupato(99), "poi e' appeso lui, con la sua finestrella, e nessun altro")
libera.set(); appeso.join(2)
ver(O.occupato(1), "Windows si e' arreso, ma la finestrella e' ancora aperta: e' ancora appeso")
SPENTE.clear()
ver(not O.occupato(1) and not O._IN_CORSO, "la domanda e' chiusa, e quella che resta e' una finestra sua qualunque: torna come gli altri")
libera.clear(); appeso, SPENTE = threading.Thread(target=libera.wait, daemon=True), {1}
aperte.pop(0); O.premendo(1, appeso); appeso.start(); aperte.insert(0, (20, 77))
O.occupato(1); libera.set(); appeso.join(2); aperte.pop(0)
ver(not O.occupato(1) and not O._IN_CORSO, "chiusa la finestrella, torna come gli altri")

POSTI = {31: ("WindowsForms10.BUTTON.app.0.1", "&Si", (100, 100, 180, 130)), 32: ("Button", "No", (200, 100, 280, 130)), 33: ("Static", "Si", (0, 0, 9, 9)),
         34: ("WindowsForms10.BUTTON.app.0.1", "Apri", (0, 0, 80, 30)), 35: ("Button", "Apri", (300, 0, 380, 30)), 36: ("WindowsForms10.EDIT.app.0.1", "Apri", (0, 0, 9, 9))}
elementi._riquadri, elenchi_grandi._figlie = lambda h: [(20, "#32770")], lambda h: [31, 32, 33] if h == 20 else [34, 35, 36]
elenchi_grandi._classe, finestra_file._testo, elenchi_grandi._posto = lambda h: POSTI.get(h, ("",))[0], lambda h: POSTI[h][1], lambda h: POSTI[h][2]
SPENTE.clear()
pul = lambda n, x, y: O.pulsante(1, {"n": n, "x": x, "y": y}, (0, 0, 400, 300))  # noqa: E731
ver(pul("Si", 0, 0) == 31 and pul("no", 0, 0) == 32, "i pulsanti della domanda, col nome che si legge (senza la &)")
ver(pul("Apri", 340, 15) == 35 and pul("Apri", 42, 15) == 34 and pul("Apri", 190, 200) == 0, "due uguali: quello che sta li'; se no, nessuno")
SPENTE.add(9)
ver(pul("Apri", 42, 15) == 0 and O.dietro_a_una_domanda(34), "dietro a una domanda aperta non si preme niente: il pulsante sembra acceso, ma la sua finestra non risponde")
SPENTE.clear()
ver(pul("Static", 0, 0) == 0 and not O.col_messaggio(33) and not O.col_messaggio(0) and not MANDATI, "una scritta non e' un pulsante")
ver(O.col_messaggio(31, solo_net=True) and not O.col_messaggio(32, solo_net=True) and O.col_messaggio(32) and MANDATI == [(31, 0xF5), (32, 0xF5)], "si premono col messaggio, che torna subito", MANDATI)
MANDATI.clear(); POSTI.update({37: ("Button", "OK", (0, 0, 9, 9)), 38: ("Button", "Non chiedermelo piu'", (0, 0, 9, 9)), 40: ("#32770", "Gestionale", (0, 0, 90, 90))})
ver(O.col_messaggio(37) and O.col_messaggio(38) and MANDATI == [(40, 0x111), (38, 0xF5)], "in un messaggio di Windows che sta dietro il clic si perde: «OK» si dice alla finestra; una casella invece si clicca", MANDATI)

# --- un programma che sta lavorando non ascolta nessuno: lo si dice in pochi secondi (24/12/2026)
import ctypes  # noqa: E402
risposte = []
elenchi_grandi._manda = lambda h, m, *a, **k: risposte.pop(0) if risposte else None
codice, ctypes.get_last_error = getattr(ctypes, "get_last_error", None), lambda: 1460
risposte[:] = [None, None, 0]
ver(elementi._ascolta(9, 2.0) and not risposte, "ci ha messo un attimo: lo si aspetta")
prima = time.time()
ver(not elementi._ascolta(9, 0.5) and time.time() - prima < 2, "non risponde: dopo poco si smette di chiedere")
ctypes.get_last_error = lambda: 5
ver(elementi._ascolta(9, 0.5), "di un amministratore non si sa: lo dira' chi la legge")
if codice:
    ctypes.get_last_error = codice


def impegnato(**k):
    raise elementi.Impegnato("«Fatture» adesso non risponde: sta lavorando (o si e' bloccato).")


solito, elementi._interroga, stato["come"] = elementi._interroga, impegnato, "bene"
r = J("a", "finestra_leggi", finestra="Fatture 2026")
ver(not r["ok"] and "non risponde" in r["errore"], "anche senza mouse lo dice in chiaro", r)
r = J("a", "finestra_usa", finestra="Fatture 2026", numero=1, nome="Salva")
ver(r["ok"] and "Premuto" in r["testo"] and "non risponde" in r["testo"] and "si e' chiusa" not in r["testo"], "ha premuto, e il programma si e' messo a lavorare: non si dice che si e' chiuso", r)
elementi._interroga = solito
fatte.clear()

# --- amministratore: con mouse e tastiera non si finge
pc_schermo.WINDOWS = True
for h, atteso in ((5, False), (1, True)):
    try:
        pc_schermo._si_lascia_usare(h); passa = True
    except pc_schermo.ErroreSchermo as exc:
        passa = False; ver("Non ho toccato niente" in str(exc) and "senza riprovare" in str(exc), "amministratore: lo dice in chiaro", exc)
    ver(passa is atteso, f"finestra {h}: si puo' usare = {atteso}")

# --- il server: messaggi e pagamenti mai da qui; il PC di prima non rischia di cliccare altrove
chieste, risposta = [], {"ok": True, "testo": "Premuto: «Salva», senza mouse."}


async def chiedi(u, pc, azione, a=None, attesa=60):
    chieste.append((azione, a)); return {"ok": True} if azione == "schermo_nuova" else dict(risposta)
collegamento_pc.chiedi = chiedi


def S(strumento, **a):
    chieste.clear()
    st = {"username": "u", "conv_id": "c", "modo": a.pop("modo", "auto"), "schermo_ok": {"pc1"}, "luogo_pc": {"pc": "pc1", "pc_nome": "PC1", "cartella": ""}}
    return asyncio.run(R._esegui_schermo(st, strumento, {"finestra": "Gest", **a}))
r = S("pc_finestra_usa", numero=1, nome="1. pulsante: Salva")
ver(chieste[-1][0] == "schermo_finestra_usa" and chieste[-1][1]["nome"] == "Salva" and r.startswith("Premuto"), "arriva al PC", chieste)
for nome in ("Invia", "Acquista ora", "Paga"):
    ver(S("pc_finestra_usa", numero=1, nome=nome).startswith("NON PREMUTO") and not chieste, f"«{nome}»: non da qui")
ver(S("pc_finestra_usa", numero=1, nome="Salva", modo="piano") and not chieste, "in modalita' Piano non tocca")
risposta = {"ok": False, "errore": "Azione dello schermo sconosciuta: aggiorna Jack su questo PC."}
ver("versione vecchia" in S("pc_finestra_leggi"), "PC di prima: lo dice")
ver(azioni_pc.famiglie("pc_finestra_usa(finestra=x, numero=1, nome=Cliente, testo=ciao)") == {"scrivi"}
    and "clicca" in azioni_pc.famiglie("pc_finestra_usa(finestra=x, numero=1, nome=Salva)")
    and not azioni_pc.famiglie("pc_finestra_leggi(finestra=x)") and R._SOLO_GUARDA.match("pc_finestra_leggi"), "leggere non conta come aver fatto")
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
