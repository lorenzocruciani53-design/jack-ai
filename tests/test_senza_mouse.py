"""Usare una finestra senza mouse, e quelle da amministratore (22/12/2026). Le finestre sono finte."""
import asyncio, os, pathlib, sys, time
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
