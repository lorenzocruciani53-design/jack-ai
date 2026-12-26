"""Le finestre che Windows dichiara aperte e nessuno vede (26/12/2026): «Windows Widgets», «Esperienza input di Windows», un'app dello Store chiusa e tenuta pronta.
Jack le diceva aperte all'utente, e provava a portarle davanti. Senza AI, e senza toccare le finestre vere: si leggono e basta."""
import os
import sys
import types

os.environ.update({k: "" for k in ("SUPABASE_URL", "SUPABASE_KEY")})
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from app import dove_app, mac, parole_pc, pc_schermo  # noqa: E402

FAIL = []


def ver(ok, che, perche=""):
    print("OK  " if ok else "FAIL", che, "" if ok else f"  -> {str(perche)[:600]}")
    if not ok:
        FAIL.append(che)


for nome in ("Program Manager", "» Program Manager", "PopupHost", "Windows Widgets", "Windows-Widgets", "Widget di Windows", "Widgets de Windows", "Esperienza input di Windows", "Esperienza di input di Windows", "Windows Input Experience",
             "Windows-Eingabeerfahrung", "Expérience d'entrée Windows", "Experiencia de entrada de Windows", "Experiência de Entrada do Windows", "Microsoft Text Input Application"):
    ver(parole_pc.FINESTRA_FINTA.match(nome), f"finta: «{nome}»")
for nome in ("Widgets.xlsx - Excel", "Program Manager di Rosa - Word", "Esperienza lavorativa - Word", "Windows Update", "Posta in arrivo - Outlook", "Impostazioni", "Widget di Windows: come si tolgono - Edge", "", "»"):
    ver(not parole_pc.FINESTRA_FINTA.match(nome), f"vera: «{nome}»")


class Finta:
    def __init__(self, numero, title, visible=True):
        self._hWnd, self.title, self.visible = numero, title, visible
        self.left = self.top = 0
        self.width = self.height = 500
        self.isMinimized = False


TUTTE = [Finta(1, "Listino - Excel"), Finta(2, "Windows Widgets"), Finta(3, "Calcolatrice"), Finta(4, "Impostazioni"), Finta(5, "Mensa scolastica"), Finta(6, "Program Manager")]
sys.modules["pygetwindow"] = types.SimpleNamespace(getAllWindows=lambda: TUTTE, getActiveWindow=lambda: TUTTE[0])
vere = dove_app.nascoste, dove_app.doppie, dove_app._exe
dove_app.nascoste, dove_app.doppie, dove_app._exe = lambda quali: {4} & set(quali), lambda quali: set(), lambda h: "x"   # 4: chiusa, e tenuta pronta da Windows
if not mac.altrove():
    ver(pc_schermo.finestre_aperte() == ["» Listino - Excel", "Calcolatrice", "Mensa scolastica"], "nell'elenco per l'AI ci sono solo quelle vere", pc_schermo.finestre_aperte())
    ver([w["titolo"] for w in dove_app.finestre()] == ["Listino - Excel", "Calcolatrice", "Mensa scolastica"], "e anche in quello con cui si cercano", dove_app.finestre())
dove_app.nascoste, dove_app.doppie, dove_app._exe = vere

ver(dove_app.nascoste([]) == set(), "nessuna finestra, nessuna nascosta")
prima, mac.altrove = mac.altrove, lambda: True
ver(dove_app.nascoste([1, 2, 3]) == set(), "sul Mac e su Linux non si guarda")
mac.altrove = prima
if os.name == "nt":
    ver(dove_app.nascoste([1, 2, 3]) == set(), "maniglie che non esistono: non si perde niente", dove_app.nascoste([1, 2, 3]))
    vera = dove_app._scrivanie
    dove_app._scrivanie = lambda: (_ for _ in ()).throw(OSError("Windows non risponde"))
    ver(dove_app._su_un_altra_scrivania(1) is True, "se Windows non lo sa dire, la finestra resta")
    dove_app._scrivanie = vera

# un programma sul PC di prima le manda ancora: le toglie il server
from app import ai_router  # noqa: E402
import inspect  # noqa: E402
for f in (ai_router._finestre_di_adesso, ai_router._al_via):
    ver("FINESTRA_FINTA" in inspect.getsource(f), f"anche {f.__name__} le salta")

print(f"\n{'TUTTO OK' if not FAIL else 'CI SONO ERRORI: ' + ', '.join(FAIL)}")
sys.exit(1 if FAIL else 0)
