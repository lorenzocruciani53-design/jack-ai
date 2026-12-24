"""«Chiudi tutte le finestre tranne il gestionale» (app/pc_chiudi.py, 24/12/2026): quello da tenere resta tutto intero, e quello che c'e' dentro di suo anche.
Le finestre sono finte: non si chiude niente di vero.

    python tests/test_chiudi_tranne.py
"""
import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp())
from app import azioni_pc, dove_app, pc_chiudi as C, pc_guardia  # noqa: E402

esiti, FIN, SCHEDE, CHIUSE = [], [], {}, []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:700]}"))


C._finestre = lambda: [f for f in FIN if f["hwnd"] not in CHIUSE]
dove_app.finestre = lambda ridotte=False: C._finestre()
C._schede = lambda h: [{"id": f"{h}.{i}", "nome": n} for i, n in enumerate(SCHEDE.get(h, []))]
C._manda_chiudi = lambda h: CHIUSE.append(h) or True
C._esiste = lambda h: h not in CHIUSE
C._di_servizio, C._ridotta, C._domanda = lambda h: False, lambda h: False, lambda h: ("", [])
C._processo = lambda h: next((f.get("pid", f["hwnd"]) for f in FIN if f["hwnd"] == h), 0)
C._padrona = lambda h: next((f.get("di", h) for f in FIN if f["hwnd"] == h), h)   # se stessa = e' lei la principale
pc_guardia.finestra = lambda h: next(((f["exe"], "TForm", f["titolo"]) for f in FIN if f["hwnd"] == h), ("", "", ""))


def w(hwnd, titolo, exe, **altro):
    return {"hwnd": hwnd, "titolo": titolo, "exe": exe, **altro}


def prova(nome, finestre, tranne, restano, schede=None, detto=""):
    CHIUSE.clear()
    FIN[:] = finestre
    SCHEDE.clear()
    SCHEDE.update(schede or {})
    comando = azioni_pc.veloce(f"chiudi tutte le finestre tranne {tranne}")
    r = C.chiudi({"cosa": "tutte le finestre", "tranne": comando["tranne"] if comando else [tranne]}, attesa=0.3)
    ver([f["hwnd"] for f in finestre if f["hwnd"] not in CHIUSE] == restano and detto in r["testo"], nome, (CHIUSE, r["testo"]))
    return r


# ------------------------------------------------------------------ «chiudi l'avviso»: il messaggio col solo OK che sta davanti
vere = C._davanti, C._classe, C.mac.altrove, C._solo_un_ok
C.mac.altrove, C._davanti = lambda: False, lambda: 77
C._solo_un_ok = lambda h: "Elenco esportato: 40 righe." if h == 77 and h not in CHIUSE else ""
for detto in ("OK", "l'avviso", "il messaggio"):
    CHIUSE.clear()
    FIN[:] = [w(10, "Gestionale Verdolini - Clienti", "gestverdolini.exe")]
    r = C.chiudi({"cosa": detto}, attesa=0.3)
    ver(r["esito"] == "chiuso" and r.get("avviso") and CHIUSE == [77] and "40 righe" in r["testo"], f"«{detto}»: si chiude l'avviso, e si dice che cosa diceva", r)
CHIUSE.clear()
r = C.chiudi({"cosa": "Spotify"}, attesa=0.3)
ver(r["esito"] == "non_aperto" and not CHIUSE, "un programma che non c'e' resta «non era aperto»: l'avviso davanti non c'entra", r)
C._solo_un_ok = lambda h: ""
r = C.chiudi({"cosa": "OK"}, attesa=0.3)
ver(r["esito"] == "non_aperto" and not CHIUSE, "davanti c'e' una domanda con due pulsanti, o una finestra vera: non si tocca", r)
C._davanti, C._classe, C.mac.altrove, C._solo_un_ok = vere

GEST = "gestverdolini.exe"
CALC = w(20, "Calcolatrice", "calc.exe")
prova("la fattura che si stava compilando e' un'altra finestra dello stesso gestionale: resta", [w(12, "Nuova fattura", GEST, pid=5), w(10, "Gestionale Verdolini - Clienti", GEST, pid=5), CALC], "il gestionale", [12, 10])
prova("«Salva con nome» aperto da un documento da tenere: resta anche lui", [w(31, "Salva con nome", "winword.exe", pid=6, di=30), w(30, "Relazione - Word", "winword.exe", pid=6), CALC], "la relazione", [31, 30])
prova("un altro documento dello stesso programma invece si chiude", [w(33, "Preventivo - Word", "winword.exe", pid=6), w(30, "Relazione - Word", "winword.exe", pid=6), CALC], "la relazione", [30])
prova("una cartella che si chiama come il programma: nel dubbio restano tutt'e due", [w(10, "Gestionale Verdolini - Clienti", GEST), w(40, "Gestionale - Esplora file", "explorer.exe"), CALC], "il gestionale", [10, 40])
r = prova("una scheda del browser con quel nome non fa chiudere il gestionale vero", [w(10, "Gestionale Verdolini - Clienti", GEST), w(50, "Meteo - Google Chrome", "chrome.exe"), CALC], "il gestionale", [10, 50],
          {50: ["Meteo", "Gestionale"]})
prova("la pagina dove l'utente parla con Jack Team resta", [w(60, "Oggi · Jack Team - Google Chrome", "chrome.exe"), CALC, w(21, "Blocco note", "notepad.exe")], "la calcolatrice", [60, 20], {60: ["Oggi · Jack Team"]})
r = prova("un browser di cui non si leggono le schede: non si chiude, e si dice perche'", [w(70, "YouTube — Mozilla Firefox", "firefox.exe"), CALC, w(21, "Blocco note", "notepad.exe")], "la calcolatrice", [70, 20], detto="non vedo tutte le loro schede")
ver(r.get("dubbie") and "Firefox" in r["dubbie"][0], "ed e' fra quelle da chiarire", r)
prova("niente che si chiami cosi': non chiude niente", [CALC, w(21, "Blocco note", "notepad.exe")], "Photoshop", [20, 21])
ver(C.e_jack("Oggi · Jack Team") and C.e_jack("Jack") and not C.e_jack("Jackson 5 - YouTube") and not C.e_jack("Giacca in saldo"), "si riconosce la pagina di Jack")
print("TUTTO OK" if all(esiti) else "CI SONO ERRORI")
sys.exit(0 if all(esiti) else 1)
