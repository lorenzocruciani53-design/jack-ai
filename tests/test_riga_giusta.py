"""La riga giusta, sempre (24/12/2026): quella col numero che ha detto l'utente (app/quale_riga.py), anche se non si vede, anche se intanto la tabella si e' mossa
(app/elementi.py, tabelle.py, elenchi_grandi.py, senza_mouse.py). I programmi sono finti: gira ovunque, senza toccare lo schermo.

    python tests/test_riga_giusta.py
"""
import os
import pathlib
import sys
import tempfile
from types import SimpleNamespace as N

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp())
from app import dove_app, elementi, elenchi_grandi as G, pc_guardia, pc_schermo, posto, quale_riga as Q, riscontro, senza_mouse as M, tabelle  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:700]}"))


# ---- il numero che ha detto l'utente
for detto, numeri in (("Quant'è l'importo della fattura 118?", ["118"]), ("apri l'ordine A-1021", ["A-1021"]), ("la pratica 33/2026 com'è messa?", ["33/2026"]), ("stampa le fatture 118, 119 e 120", ["118", "119", "120"]),
                      ("cerca il cliente n. 4471", ["4471"]), ("open invoice 118 please", ["118"]), ("die Rechnung Nr. 118", ["118"]), ("la factura 118", ["118"]), ("il ticket #4520", ["4520"]), ("fattura FT118", ["FT118"]),
                      ("le fatture del 2026", []), ("la fattura del 24/12/2026", []), ("la fattura da 118 euro", []), ("una fattura di 118,50", []), ("ordine 3 pezzi", []), ("i clienti di 30 giorni fa", []),
                      ("metti la sveglia alle 7", []), ("la fattura più vecchia", []), ("fattura 5", []), ("", []), (None, [])):
    ver(Q.codici(detto) == numeri, f"«{detto}»: {numeri}", Q.codici(detto))
for codice, riga, si in (("118", "FT-118 | Rossi | 890,00", True), ("118", "2026/118", True), ("118", "1118 | Rossi", False), ("118", "0118", False), ("118", "Rossi | 118,50", False), ("118", "Rossi | 1.118", False),
                         ("2026/118", "118/2026 | Rossi", True), ("2026/118", "2026/117 | Rossi", False), ("A-1021", "A1021", True), ("33/2026", "Pratica 33 del 2026", True), ("118", "", False), ("118", None, False)):
    ver(Q.c_e(codice, riga) == si, f"«{codice}» {'e' if si else 'non e'}' in «{riga}»", Q.c_e(codice, riga))


# ---- se non si vede si cerca anche fra le righe nascoste
def casella(n, x0, y, x1, v=None, **altro):
    return {"n": n, "t": "DataItem", "x": (x0 + x1) // 2, "y": y + 10, "z": (x0, y, x1, y + 20), "p": False, "v": n if v is None else v, "c": False, "s": "", "l": False, "casella": v is None, **altro}


def finestra(righe, *altri):
    return {"finestra": "Fatture", "hwnd": 1, "elementi": [*altri, *tabelle.componi([casella(v, x0, 100 + 20 * k, x1) for k, r in enumerate(righe) for v, (x0, x1) in zip(r, ((0, 100), (100, 300), (300, 400)))])]}


VISTE = [("099", "Rossi", "1.240,00"), ("100", "Bianchi", "300,00")]
SOTTO = {"118": ["118 | Rossi | 890,00"]}
nascoste, chieste = tabelle.nascoste, []
tabelle.nascoste = lambda _h, cerca, *_a, **_k: (chieste.append(cerca), (SOTTO.get(cerca, []), False, True))[1]
elementi.cercati(["118"])
d, detto = elementi._quella_chiesta(finestra(VISTE))
ver("118 | Rossi | 890,00" in detto and "sta piu' giu'" in detto, "la fattura 118 non si vede: la trova fra le righe nascoste e la dice", detto)
elementi._quella_chiesta(finestra(VISTE))
ver(chieste == ["118"], "e non la ricerca a ogni gesto", chieste)
elementi.cercati(["777"])
d, detto = elementi._quella_chiesta(finestra(VISTE, {"n": "Cerca cliente", "t": "Edit", "x": 9, "y": 9, "z": (0, 0, 90, 20), "p": False, "v": "", "c": False, "s": ""}))
ver("NON c'e'" in detto and "non prendere un'altra riga" in detto and "«Cerca cliente»" in detto, "una che non c'e' da nessuna parte: si dice, e dove provare", detto)
elementi.cercati(["100"])
ver(elementi._quella_chiesta(finestra(VISTE))[1] == "" and chieste == ["118", "777"], "se e' gia' in vista non si cerca niente")
elementi.cercati(None)
ver(elementi._quella_chiesta(finestra(VISTE))[1] == "", "nessun numero chiesto: niente")

# ---- la riga trovata sta in cima all'elenco, e si usa col numero che ha detto l'utente
import contextlib  # noqa: E402

FINESTRA = [lambda: finestra(VISTE)]
elementi._leggi_dati, elementi._interroga, tabelle.continua = lambda *_a, **_k: FINESTRA[0](), lambda **_k: FINESTRA[0](), lambda _h: False
elementi._GIA_CERCATO.clear()
elementi.cercati(["118"])
prime = elementi.leggi()[0].splitlines()[:4]
ver("«118»" in prime[1] and "118 | Rossi | 890,00" in prime[2] and "non serve cliccare" in prime[3] and "«nome» = «118»" in prime[3], "subito sotto il nome della finestra, non in fondo", prime)
prime = elementi.dopo_azione().strip().splitlines()[:3]
ver("«118»" in prime[1], "anche nell'elenco che arriva dopo un gesto", prime)
elementi.cercati(None)
portate, vera = [], tabelle.porta_in_vista
SOTTO.clear()
SOTTO.update({"118": ["2026/118 | Rossetti Srl | 1.240,50"], "119": ["2026/119 | Verdi | 1,00", "FT-119 | Neri | 2,00"]})
UNA = [("2026/099", "Rossetti Srl", "383,87"), ("2026/100", "Bianchi", "300,00")]
FINESTRA[0] = lambda: finestra(UNA)


def scorre(_h, nome):
    if " | " not in nome:   # «118» da solo non e' il nome di nessuna riga
        return False
    portate.append(nome)
    FINESTRA[0] = lambda: finestra([("2026/118", "Rossetti Srl", "1.240,50"), ("2026/120", "Neri", "7,00")])
    return True
tabelle.porta_in_vista = scorre


def prova(nome, **k):
    elementi._elenco()[:] = elementi._scegli(FINESTRA[0](), "")
    try:
        return elementi.elemento(0, nome, **k).get("riga", "")
    except elementi.Errore as exc:
        return f"{type(exc).__name__}: {exc}"
ver(prova("100") == "2026/100 | Bianchi | 300,00", "«100» e' la riga 2026/100, che si vede", prova("100"))
ver(prova("fattura 118") == "2026/118 | Rossetti Srl | 1.240,50" and portate == ["2026/118 | Rossetti Srl | 1.240,50"], "«fattura 118» e' piu' giu': la porta in vista e prende quella", (portate, FINESTRA[0]()))
FINESTRA[0], doppia = lambda: finestra(UNA), prova("119")
ver(doppia.startswith("Tanti") and "2026/119 | Verdi" in doppia and "FT-119 | Neri" in doppia, "due con quel numero: chiede quale, non tira a indovinare", doppia)
ver(prova("555").startswith("Errore") and "corrispondono" in prova("555"), "una che non c'e' resta un errore", prova("555"))
ver(prova("118", scrivere=True).startswith("Errore"), "e un campo dove scrivere non si cerca cosi'", prova("118", scrivere=True))
for nome in ("Fattura 118 Rossi.pdf", "2026", "12/03/2026", "Salva", "F5", "118,50", "Rossetti 118"):
    ver(not Q.solo_codice(nome), f"«{nome}» non e' solo un numero", Q.solo_codice(nome))
tabelle.porta_in_vista, tabelle.nascoste = vera, nascoste

# ---- la prima casella (la data) si ripete, e intanto arriva una riga nuova
PRIMA = [("24/12/2026", "Rossetti Srl", "120,00"), ("24/12/2026", "Bianchi Spa", "900,00"), ("24/12/2026", "Verdi Snc", "45,00")]
DOPO = [("24/12/2026", "Nuovo Cliente", "7.500,00"), *PRIMA]
elenco = elementi._scegli(finestra(PRIMA), "")
elementi._elenco()[:] = elenco
righe = [e for e in elenco if e.get("riga")]
for r in righe:
    e = elementi.elemento(elenco.index(r) + 1, r["riga"], dati=finestra(DOPO))
    ver((e.get("riga") or e["n"]) == r["riga"], f"«{r['riga']}» resta lei anche se la tabella e' scesa di una riga", e)

# ---- un elenco lunghissimo letto senza portarlo davanti, e una riga nuova in cima
RIGHE = [(f"2026/{n:03d}", c) for n, c in zip(range(400, 0, -1), ["Rossetti Srl", "Bianchi Spa", "Verdi Snc", "Neri Sas"] * 100)]
SCELTA = []


class Lista:
    """Il minimo di quello che un elenco classico di Windows dice di se'."""
    accChildCount = property(lambda s: len(RIGHE))

    def accName(self, i):
        return RIGHE[i - 1][0]

    def accDescription(self, i):
        return "Cliente: " + RIGHE[i - 1][1]

    def accLocation(self, i):
        return (100, 100, 600, 400) if i == 0 else (100, 100 + 20 * (i - 1), 600, 20)

    def accState(self, i):
        return 0x2 if SCELTA and SCELTA[-1] == i else 0

    def accSelect(self, _segni, i):
        SCELTA.append(i)


def finto_programma(leggi):
    M._finestre, M._ridotta, M._fermo_da, M.PREPARA = lambda: [{"hwnd": 1, "titolo": "Fatture - Gestionale", "exe": "gest.exe"}], lambda h: False, lambda: 99, 0
    posto.WINDOWS, posto._zona, posto._davanti, posto._titolo = True, lambda h: (0, 0, 800, 600), lambda: 99, lambda h: "Fatture"
    posto._processo, posto._pila, posto._programma = lambda h: 77, lambda: [], lambda h: "gest.exe"
    dove_app.da_amministratore, pc_guardia.finestra = lambda h: False, lambda h: ("gest.exe", "TForm1", "Fatture")
    elementi._interroga = leggi


if os.name == "nt":   # questo pezzo parla con Windows
    e = {"h": 555, "tipo": "lista", "quante": len(RIGHE), "z": (100, 100, 700, 500)}
    G._antico, G._classe = lambda h: Lista(), lambda h: "SysListView32"
    G._colonne = lambda e: [{"n": "Numero", "z": (100, 80, 300, 100)}, {"n": "Cliente", "z": (300, 80, 700, 100)}]
    G._manda = lambda h, m, *a, **k: {0x1027: 0, 0x1028: 18}.get(m, 0)
    finto_programma(lambda **k: {"finestra": "Fatture", "hwnd": 1, "elementi": tabelle.componi(G.righe({**e, "quante": len(RIGHE)}))})
    ver("2026/400" in M.leggi({"finestra": "Fatture"}), "un elenco di quattrocento righe letto da dietro")
    RIGHE.insert(0, ("2026/401", "Nuovo Cliente"))   # l'utente, o un collega in rete, registra una fattura mentre Jack pensa
    try:
        detto = M.usa({"finestra": "Fatture", "numero": 1, "nome": "2026/400"})
    except Exception as exc:  # noqa: BLE001 - fermarsi va bene, sbagliare riga no
        detto = str(exc)
    ver(not SCELTA or RIGHE[SCELTA[-1] - 1][0] == "2026/400", "sceglie la 2026/400, non quella che ha preso il suo posto", (detto, SCELTA and RIGHE[SCELTA[-1] - 1]))

    # una tabella di .NET: la casella si chiama «Numero Riga 0», quello che c'e' scritto sta nel valore
    RIGHE[:] = [("2026/118", "Rossetti Srl", "1.240,50"), ("2026/117", "Bianchi Spa", "300,00"), ("2026/116", "Verdi Snc", "99,00")]
    PREMUTE = []

    def caselle():
        return [(f"{nome} Riga {k}", v, (x0, 100 + 20 * k, x1, 120 + 20 * k), k) for k, r in enumerate(RIGHE) for (nome, x0, x1), v in zip((("Numero", 0, 100), ("Cliente", 100, 300), ("Importo", 300, 400)), r)]

    class Finto:
        def __init__(self, n, v, z, k):
            self.n, self.v, self.k, self.CurrentBoundingRectangle = n, v, k, N(left=z[0], top=z[1], right=z[2], bottom=z[3])
            self.CurrentIsEnabled, self.CurrentNativeWindowHandle = True, 0

        def GetCurrentPattern(self, quale):
            return self if quale == "UIA_SelectionItemPatternId" else None

        def QueryInterface(self, _i):
            return self

        def Select(self):
            PREMUTE.append(self.k)

    class U:
        def __getattr__(self, n):
            return n
    elementi._uia = lambda: (U(), N(CreatePropertyCondition=lambda p, v: (p, v), CreateAndCondition=lambda a, b: dict([a, b])), None)
    G.tutti = lambda _U, _auto, _h, cond, *_a, **_k: [Finto(*c) for c in caselle() if c[0] == cond["UIA_NamePropertyId"]]
    finto_programma(lambda **k: {"finestra": "Fatture", "hwnd": 1, "elementi": tabelle.componi([casella(n, z[0], z[1], z[2], v, l=True) for n, v, z, _k in caselle()])})
    M.leggi({"finestra": "Fatture"})
    for nome in ("2026/118 | Rossetti Srl | 1.240,50", "2026/118"):
        PREMUTE.clear()
        detto = M.usa({"finestra": "Fatture", "numero": 1, "nome": nome})
        ver(PREMUTE and RIGHE[PREMUTE[-1]][0] == "2026/118", f"va bene sia il numero che la riga intera: «{nome}»", detto)
    M.leggi({"finestra": "Fatture"})
    PREMUTE.clear()
    RIGHE.insert(0, ("2026/119", "Nuovo Cliente", "7.500,00"))
    detto = M.usa({"finestra": "Fatture", "numero": 2, "nome": "2026/117"})
    ver(PREMUTE and RIGHE[PREMUTE[-1]][0] == "2026/117", "e ritrova la sua riga anche se ne e' arrivata una in cima", (detto, PREMUTE))

# ---- una colonna «Note» con romanzi dentro non riempie la testa dell'AI
riscontro.visto = posto.letto = lambda d: None
pc_schermo.dove_disegnare = lambda d: ""
nota = ("Il cliente ha chiesto di essere richiamato dopo le feste. " * 100)[:4000]
voci = [casella(f"{q} Riga {k}", x0, 100 + 20 * k, x1, v, l=True) for k in range(30) for q, x0, x1, v in (("Numero", 0, 100, f"2026/{k}"), ("Cliente", 100, 300, "Rossetti Srl"), ("Note", 300, 600, nota))]
voci += [{"n": n, "t": "Button", "x": 50, "y": 900, "z": (0, 890, 100, 910), "p": False, "v": "", "c": False, "s": ""} for n in ("Salva", "Stampa")]
testo = elementi.formatta({"finestra": "Clienti", "hwnd": 1, "elementi": tabelle.componi(voci)})
ver(len(testo) < 8000 and "2026/29" in testo and "pulsante: Salva" in testo, "trenta righe con note di quattromila lettere: l'elenco resta corto, con tutte le righe e i pulsanti", len(testo))

print("TUTTO OK" if all(esiti) else "CI SONO ERRORI")
sys.exit(0 if all(esiti) else 1)
