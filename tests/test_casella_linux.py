"""Le caselle che su Linux si mettono sopra a tutto (dmenu, rofi…): non sono nell'elenco delle finestre, ma quello che si scrive arriva li' (26/12/2026). Uno schermo X11 finto."""
import contextlib
import pathlib
import sys
import types

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.modules.setdefault("Xlib", types.SimpleNamespace(error=types.SimpleNamespace(XError=RuntimeError)))

from app import linux_x11 as X  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:900]}", flush=True)


class Finestra:
    def __init__(self, numero, classe=b"", largo=640, alto=480, sopra=False, vista=True, titolo=""):
        self.id, self.dati = numero, {"WM_CLASS": classe, "_NET_WM_NAME": titolo.encode(), "_NET_WM_PID": [numero], "_NET_WM_DESKTOP": [0]}
        self.forma, self.come = types.SimpleNamespace(x=0, y=0, width=largo, height=alto), types.SimpleNamespace(map_state=2 if vista else 0, override_redirect=int(sopra))

    def get_geometry(self):
        return self.forma

    def get_attributes(self):
        return self.come


lista = Finestra(7, b"mousepad\0Mousepad\0", titolo="Lista")
altra = Finestra(8, b"gedit\0Gedit\0", titolo="Altra")
sullo_schermo = [lista, altra]
radice = Finestra(1)
radice.dati = {"_NET_CLIENT_LIST_STACKING": [8, 7], "_NET_CURRENT_DESKTOP": [0], "_NET_ACTIVE_WINDOW": [7]}
radice.query_tree = lambda: types.SimpleNamespace(children=list(sullo_schermo))
radice.translate_coords = lambda w, x, y: types.SimpleNamespace(x=w.forma.x, y=w.forma.y)
schermo = types.SimpleNamespace(create_resource_object=lambda che, n: next(w for w in (lista, altra) if w.id == n))
X._schermo, X._radice = (lambda: contextlib.nullcontext(schermo)), (lambda d: radice)
X._prop, X._atomo = (lambda d, w, nome: w.dati.get(nome)), (lambda d, nome: nome)
X._X["fisse"] = {}

nomi = lambda: [f["classe"] for f in X.finestre()]  # noqa: E731
ver(nomi() == ["Mousepad", "Gedit"], "senza caselle: la finestra attiva, e poi le altre", nomi())
bordo, suggerimento = Finestra(30, b"", 5, 5, sopra=True), Finestra(31, b"gedit\0Gedit\0", 90, 20, sopra=True)
sullo_schermo += [bordo, suggerimento]
ver(nomi() == ["Mousepad", "Gedit"], "un suggerimento o un bordo non sono una finestra", nomi())
dmenu = Finestra(40, b"dmenu\0dmenu\0", 1600, 19, sopra=True)
sullo_schermo.append(dmenu)
f = X.finestre()[0]
ver((f["numero"], f["classe"], f["h"], f["ridotta"]) == (40, "dmenu", 19, False) and nomi()[1:] == ["Mousepad", "Gedit"], "dmenu, alta 19 punti: e' lei davanti", X.finestre())
dmenu.come.map_state = 0
ver(nomi() == ["Mousepad", "Gedit"], "chiusa: torna davanti la finestra di prima", nomi())
sullo_schermo[-1] = Finestra(41, b"rofi\0Rofi\0", 800, 400, sopra=True, titolo="rofi - run")
ver(nomi()[0] == "Rofi" and X.finestre()[0]["titolo"] == "rofi - run", "rofi, col suo titolo", X.finestre())

from app import mac, pc_guardia, posto  # noqa: E402
pc_guardia.mac = types.SimpleNamespace(altrove=lambda: True, SU_MAC=False, finestre=lambda ridotte=False: X.finestre(ridotte))
pc_guardia.puntato = lambda: []
ver(pc_guardia.finestra(41)[1] == pc_guardia.gesti_delicati.TERMINALE, "e quello che ci si scrive vale come in un terminale", pc_guardia.finestra(41))
try:
    pc_guardia.scrivi(41, "xterm", {"invio": True})
    ver(False, "scriverci e premere Invio chiede il permesso")
except pc_guardia.Permesso as exc:
    ver(True, "scriverci e premere Invio chiede il permesso", exc)

print(f"\n{sum(esiti)} su {len(esiti)}")
sys.exit(0 if all(esiti) else 1)
