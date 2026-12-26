"""Un programma che non risponde, o che ha una sua domanda aperta, non deve fermare Jack ne' farsi premere due volte lo stesso pulsante (24/12/2026). E tre gesti che finivano sulla cosa
sbagliata: il «No» di una tendina, il clic sopra una tendina rimasta aperta, i minuti detti a parole. Tutto finto: niente finestre vere, niente mouse.

    python tests/test_occupati.py
"""
import asyncio
import os
import pathlib
import sys
import tempfile
import time
from types import SimpleNamespace as N

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
for nome in list(os.environ):
    if "SUPABASE" in nome or nome.endswith(("_KEY", "_TOKEN")):
        os.environ[nome] = ""
os.environ.update(SECRET_KEY="prova", DATI_LOCALI="", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp())
from app import elementi, elenchi_grandi, finestre_pc, impostazioni_pc, mac, mano, menu, occupati, passi_pc, pc_guardia, pc_schermo as S, posto, riscontro  # noqa: E402
from app import senza_mouse as M  # noqa: E402

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else f"  -> {str(extra)[:600]}")
    ok &= bool(c)


def errore(che, *a, **k):
    try:
        return "", che(*a, **k)
    except Exception as exc:  # noqa: BLE001
        return str(exc), None


# ------------------------------------------------------------------ un Windows finto, dove ogni domanda al programma davanti resta segnata
CHIESTE = []


class Auto:
    ControlViewWalker = N(GetParentElement=lambda e: None)

    def __getattr__(self, nome):
        return lambda *a: (CHIESTE.append(nome), N(AddProperty=lambda *_: None))[1]

    def ElementFromPoint(self, _p):
        return N(CurrentControlType="UIA_ButtonControlTypeId", CurrentName="Paga ora", CurrentIsPassword=False)


class Costanti:
    def __getattr__(self, nome):
        return nome


def voce(nome, tipo, z, **altro):
    return {"n": nome, "t": tipo, "x": (z[0] + z[2]) // 2, "y": (z[1] + z[3]) // 2, "z": z, "p": False, "v": "", "c": False, "s": "", **altro}


GESTIONALE, NEGOZIO = 100, 300
mac.altrove = lambda: False
posto.WINDOWS = finestre_pc.WINDOWS = True
elementi._uia = lambda: (Costanti(), Auto(), N(GetForegroundWindow=lambda: GESTIONALE))
elenchi_grandi.tutti = lambda U, auto, h, *a, **k: (CHIESTE.append(f"cerca dentro {h}"), [])[1]
elenchi_grandi.trova = lambda h: []
menu._voci_windows = lambda *a: []
if os.name != "nt":   # le stesse prove anche su Linux e Mac: li' i menu di Windows non si chiedono
    menu.voci, menu.os = (lambda *a, **k: menu._voci_windows()), N(name="nt")
VOCI = [voce("Stampa elenco", "Button", (0, 0, 90, 20), su=True), voce("File", "MenuItem", (0, 30, 40, 50))]
elementi._interroga = lambda **k: {"finestra": "Gestionale", "hwnd": GESTIONALE, "elementi": [dict(v) for v in VOCI], "antica": True, "tick": 0, "app": "gest.exe"}
FERMO = [True]
occupati.occupato = lambda h: FERMO[0] and h == GESTIONALE

# --- un programma con una sua domanda aperta: non gli si chiede niente al modo di adesso, che resterebbe appeso un minuto
testo, _ = errore(elementi.leggi, "esporta")
ver("non c'e' niente con «esporta»" in testo and not any("cerca dentro" in c or c == "ElementFromHandle" for c in CHIESTE), "cercare in un programma occupato non lo interroga", (testo, CHIESTE))
CHIESTE.clear()
ver(menu.cerca("esporta") == [] and not CHIESTE, "e nemmeno per i suoi menu", CHIESTE)
ver(elementi.campo_col_cursore() is None and elementi.cursore_in("Edit", "Nome") is False and not CHIESTE, "ne' per sapere dov'e' il cursore, o per rimettercelo", CHIESTE)

# --- la prima volta che si guarda un programma si dice che cosa c'e' nei suoi menu, anche chiusi (25/12/2026: «chi ha la bici 7?» stava in «Noleggi > Noleggi di oggi», e Jack diceva di non trovarlo)
def nei_menu(*righe):
    return [{"via": r.split(" > "), "tasti": "", "s": "spento" if r.endswith("(no)") else ""} for r in righe]


BICI = nei_menu("File > Esci", "Noleggi > Noleggi di oggi...", "Noleggi > Nuovo noleggio...", "Biciclette > Metti in riparazione...", "Aiuto > Informazioni")
vere, menu._voci_windows, FERMO[0] = menu._voci_windows, (lambda *a: BICI), False
testo, r = errore(elementi.leggi)
ver(r and menu.I_SUOI_MENU in r[0] and "- Noleggi: Noleggi di oggi..., Nuovo noleggio...\n- Biciclette: Metti in riparazione..." in r[0] and "«Noleggi > Noleggi di oggi...»" in r[0] and "Esci" not in r[0] and "Informazioni" not in r[0],
    "i menu chiusi si raccontano, senza le voci che hanno tutti", testo or r)
_, r = errore(elementi.leggi)
ver(menu.I_SUOI_MENU not in r[0], "una volta sola")
menu.da_capo("")
_, r = errore(elementi.leggi, "stampa")
ver(menu.I_SUOI_MENU not in r[0], "cercando una parola no: li' ci sono gia' le voci che la dicono", r)
ver(menu.I_SUOI_MENU in elementi.dopo_azione(0.0), "a una richiesta nuova si dicono un'altra volta, anche dopo un gesto")
for tutte, voluto, nome in ((nei_menu("File > Nuovo", "File > Esporta in CSV...", "Modifica > Copia"), "- File: Esporta in CSV...", "di «File» solo quello che non hanno tutti"),
                            (nei_menu(*(f"Plugin > Voce {i}" for i in range(60))), "", "troppe voci: li' si cerca"),
                            (nei_menu("Apple > Informazioni su questo Mac", "Bici > Preferenze…", "File > Apri recenti > lettera di Anna.pdf", "Noleggi > Di oggi"), "- Noleggi: Di oggi", "sul Mac: non il menu della mela, non quello del programma, non gli ultimi file aperti"),
                            (nei_menu("Pratiche > Chiudi pratica(no)", "Pratiche > Nuova"), "- Pratiche: Chiudi pratica(no) (adesso spento), Nuova", "una voce spenta si dice spenta"), ([], "", "nessun menu")):
    ver(menu.riassunto(tutte) == voluto, nome, menu.riassunto(tutte))
ver(menu.in_vista({"hwnd": 9, "app": "chrome.exe", "elementi": []}, "") == "" and menu.in_vista({"elementi": []}, "") == "", "nei browser no: ci sono la cronologia e i preferiti")
menu._voci_windows, FERMO[0] = vere, True
menu.da_capo("")

# --- una finestra che si sta ancora riempiendo («Servizi», 26/12/2026: 77 secondi): la domanda sui menu ha un tempo massimo, e finche' resta aperta non se ne fanno altre
import threading  # noqa: E402
import time  # noqa: E402

FERMO[0], libera, LEGGE = False, threading.Event(), []


def adagio(h):
    LEGGE.append(h)
    libera.wait(8)
    return [{"via": ["Azione", "Riavvia il servizio..."], "tasti": "", "s": "", "net": h}]


vere, vera_voci, menu._leggi_net, menu.TEMPO_MENU, menu.voci = menu._leggi_net, menu.voci, adagio, 0.4, (lambda: menu._voci_net())
DATI = {"hwnd": GESTIONALE, "app": "mmc.exe", "elementi": [voce("File", "MenuItem", (0, 30, 40, 50))]}
t = time.time()
ver(menu.in_vista(DATI, "") == "" and time.time() - t < 2 and LEGGE == [GESTIONALE], f"i menu di una finestra che non risponde: dopo {time.time() - t:.1f} s si va avanti", LEGGE)
t = time.time()
ver(menu.in_vista(DATI, "") == "" and time.time() - t < 0.3 and LEGGE == [GESTIONALE], "e finche' quella domanda e' aperta non se ne fa un'altra", (time.time() - t, LEGGE))
ver(elementi._APPESE.get(GESTIONALE) is not None, "la finestra e' segnata: intanto si legge guardandola")
libera.set()
elementi._APPESE[GESTIONALE].wait(3)
ver("- Azione: Riavvia il servizio..." in menu.in_vista(DATI, ""), "quando ha finito di riempirsi i menu si dicono", LEGGE)
menu._leggi_net, menu.TEMPO_MENU, menu.voci, FERMO[0] = vere, 3.0, vera_voci, True
elementi._APPESE.clear()
menu.da_capo("")

# --- la guardia dei pagamenti guarda la finestra che c'e' in quel punto, non quella davanti
pc_guardia._sotto = lambda x, y: NEGOZIO
pc_guardia.finestra = lambda h: ("chrome.exe", "Chrome_WidgetWin_1", "Cassa - Negozio Verdolini - Google Chrome")
for FERMO[0] in (False, True):
    pc_guardia._CLIC[:] = [0, 0, 0.0]
    testo, _ = errore(pc_guardia.clicca, 500 + 50 * FERMO[0], 300, {})
    ver("NON PREMUTO: «Paga ora»" in testo, f"«Paga ora» in un negozio non si preme, col gestionale davanti {'occupato' if FERMO[0] else 'libero'}", testo)

# --- dietro a una domanda: il pulsante di sotto si dice acceso, ma premerlo ripeterebbe il comando
PREMUTI, SPENTA = [], [True]


class Finestre:
    def IsWindow(self, h):
        return True

    def IsWindowEnabled(self, h):
        return not SPENTA[0]

    def GetAncestor(self, h, _quale):
        return GESTIONALE


occupati._u, occupati.col_messaggio, occupati.pulsante = Finestre, lambda h, **k: bool(h) and (PREMUTI.append(h), True)[1], lambda h, e, z: 0
elimina = voce("Elimina", "Button", (20, 20, 100, 44))
posto._zona = lambda h: (0, 0, 500, 400)
elenchi_grandi.tutti = lambda *a, **k: [N(CurrentBoundingRectangle=N(left=20, top=20, right=100, bottom=44), CurrentIsEnabled=True, CurrentNativeWindowHandle=41,
                                          GetCurrentPattern=lambda n: None)]
FERMO[0] = False
testo, _ = errore(M._agisci, GESTIONALE, elimina, (0, 0, 500, 400), None)
ver(testo == occupati.ASPETTA_LUI and not PREMUTI, "«Elimina» non si preme una seconda volta mentre il programma chiede «Sei sicuro?»", (testo, PREMUTI))
SPENTA[0] = False
testo, fatto = errore(M._agisci, GESTIONALE, elimina, (0, 0, 500, 400), None)
ver(fatto == "Premuto" and PREMUTI == [41], "e chiusa la domanda si preme, una volta sola", (testo, fatto, PREMUTI))

# --- un programma bloccato: non si sposta (Windows aspetterebbe lui), e lo schermo torna subito libero per le altre chat
MOSSE = []
finestre_pc._davanti = finestre_pc._disponi = lambda *a: MOSSE.append(a)
elementi._ascolta = lambda h, secondi=5.0: False
prima = time.time()
testo, _ = errore(finestre_pc.metti, {"numero": GESTIONALE, "titolo": "Gestionale Verdolini", "ridotta": False}, "sinistra", {})
ver("non risponde" in testo and "non ho spostato niente" in testo and not MOSSE and time.time() - prima < 1, "un programma bloccato non si sposta, e si dice", (testo, MOSSE))

# ------------------------------------------------------------------ «scegli No in Consenso privacy»: in una tendina Si'/No vuol dire scegliere quella voce, non «toglila»
ver(passi_pc.chiamata({"fai": "scegli", "nome": "Consenso privacy", "testo": "No"}, "schermo", 1) == ("pc_clicca_elemento", {"nome": "Consenso privacy", "acceso": False, "voce": "No"}),
    "«scegli No» porta con se' la voce, non solo «spento»")
SCRITTE, CLIC, vera = [], [], S.scrivi_testo
tendina = voce("Consenso privacy", "ComboBox", (100, 90, 300, 110), v="Sì")
casella = voce("Newsletter", "CheckBox", (100, 130, 300, 150), s="spuntata")
QUI = [tendina]
S._pg, S._porta_su, S._dopo, menu.strada = lambda: N(click=lambda x, y, **k: CLIC.append((x, y))), lambda a, scrivere=False: (QUI[0], QUI[0]["x"], QUI[0]["y"]), lambda s=0: "", lambda n: []
S.scrivi_testo = lambda a: (SCRITTE.append((a["nome"], a["testo"])), "Scelto")[1]
riscontro.prima, riscontro.posa, riscontro.ultimo_letto = lambda *a: None, lambda *a: None, lambda: {"elementi": [tendina, casella]}
pc_guardia.premi, mano.mio, S._segna_aperto, posto._davanti = lambda *a, **k: None, lambda: None, lambda *a: None, lambda: 1


def gesti(*passi):
    async def uno(_stato, nome, a):
        return S.clicca_elemento(dict(a)) if nome == "pc_clicca_elemento" else f"Scritto «{a.get('testo')}» in «{a.get('nome')}»."
    return asyncio.run(passi_pc.esegui({}, {"dove": "schermo", "passi": list(passi), "gesti": list(passi)}, uno))


testo, r = errore(gesti, {"fai": "scegli", "nome": "Consenso privacy", "testo": "No"})
ver(SCRITTE == [("Consenso privacy", "No")] and not CLIC, "nella tendina sceglie «No»", (testo, r, SCRITTE, CLIC))
SCRITTE.clear(); QUI[0] = casella
testo, r = errore(gesti, {"fai": "scegli", "nome": "Newsletter", "testo": "No"})
ver(CLIC == [(200, 140)] and not SCRITTE, "e in una casella spuntata «No» toglie la spunta", (testo, r, SCRITTE, CLIC))
S.scrivi_testo = vera

# ------------------------------------------------------------------ una tendina rimasta aperta copre il campo di sotto: il clic sceglierebbe una sua voce
persone = voce("Persone", "ComboBox", (100, 100, 200, 120), s="aperta")
voci = [voce(str(n), "ListItem", (100, 100 + 20 * n, 200, 120 + 20 * n), su=True) for n in (1, 2, 3)]
giorno, lontano = voce("Giorno", "Edit", (100, 150, 200, 170)), voce("Note", "Edit", (100, 400, 200, 420))
riscontro.ultimo_letto = lambda: {"elementi": [persone, *voci, giorno, lontano]}
posto._sotto = posto._davanti = lambda *a: 1
ver(S._coperto_da_una_tendina(giorno, 150, 160), "il campo sotto la tendina aperta e' coperto")
ver(not S._coperto_da_una_tendina(lontano, 150, 410), "quello lontano no")
ver(not S._coperto_da_una_tendina(voci[1], 150, 150) and not S._coperto_da_una_tendina(persone, 150, 110), "una sua voce, o lei stessa, si clicca")
persone["s"] = ""
riscontro.ultimo_letto = lambda: {"elementi": [persone, giorno, lontano]}
ver(not S._coperto_da_una_tendina(giorno, 150, 160), "chiusa la tendina, niente e' coperto")

# ------------------------------------------------------------------ lo spegnimento dello schermo, detto come lo dice una persona
for detto, minuti in (("mai", 0), ("10 minuti", 10), ("mezz'ora", 30), ("mezzora", 30), ("un'ora", 60), ("2 ore", 120), ("due ore", 120), ("un'ora e mezza", 90), ("1h30", 90), ("1 ora e 15", 75),
                      ("un quarto d'ora", 15), ("tre quarti d'ora", 45), ("30 secondi", 1), ("90 secondi", 2), ("5", 5), ("half an hour", 30), ("never", 0)):
    testo, m = errore(impostazioni_pc.minuti, detto)
    ver(m == minuti, f"«{detto}» = {minuti} minuti", (m, testo))
ver(errore(impostazioni_pc.minuti, "quando vuoi")[0], "una frase senza tempi: chiede, non inventa")

print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
