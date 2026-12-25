"""Jack su un computer con Linux (app/linux*.py), provato senza un Linux: i programmi, l'accessibilita', le finestre e il lettore di scritte sono finti.
Quelli veri stanno sui PC finti di GitHub (scripts/pc_finti/prova.py). Niente mouse, tastiera o schermo veri.
    python tests/test_linux_pc.py
"""
import os, pathlib, sys, tempfile, time, types

DATI = pathlib.Path(tempfile.mkdtemp(prefix="jack_linux_"))
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_PC_DATI=str(DATI), JACK_SENZA_CORNICE="1",
                  HOME=str(DATI), USERPROFILE=str(DATI), XDG_DATA_HOME=str(DATI / "suoi"), XDG_DATA_DIRS=str(DATI / "tutti"), LANG="it_IT.UTF-8", LANGUAGE="it",
                  LC_ALL="", XDG_CURRENT_DESKTOP="XFCE")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.chdir(DATI)   # su Windows: gli elenchi di cartelle di Linux si dividono coi due punti, e «C:» perderebbe il disco
from PIL import Image  # noqa: E402

from app import linux, linux_programmi as P, linux_voci as V, linux_x11, pc_testo  # noqa: E402
from app.mac import ErroreMac  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:700]}"))


# ------------------------------------------------------------------ i programmi
def scheda(dove, nome, **righe):
    f = DATI / dove / "applications" / nome
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("[Desktop Entry]\nType=Application\n" + "\n".join(f"{k.replace('__', '[').replace('_', '-')}{']' if '__' in k else ''}={v}" for k, v in righe.items())
                 + "\n[Desktop Action altro]\nName=Altro\nExec=altro\n", encoding="utf-8")


scheda("tutti", "org.gnome.Calculator.desktop", Name="Calculator", Name__it="Calcolatrice", Exec="gnome-calculator", Categories="GNOME;Utility;Calculator;")
scheda("tutti", "org.xfce.mousepad.desktop", Name="Mousepad", Exec="mousepad %U", Categories="Utility;TextEditor;", StartupWMClass="Mousepad")
scheda("tutti", "thunar.desktop", Name="Thunar File Manager", Name__it="Gestore file Thunar", Exec="thunar %U", Categories="System;FileManager;")
scheda("tutti", "firefox.desktop", Name="Firefox Web Browser", Exec="firefox %u", Categories="Network;WebBrowser;")
scheda("tutti", "google-chrome.desktop", Name="Google Chrome", Exec="/usr/bin/google-chrome-stable %U", Categories="Network;WebBrowser;")
scheda("tutti", "htop.desktop", Name="Htop", Exec="htop", Categories="System;Monitor;", Terminal="true")
scheda("tutti", "nascosto.desktop", Name="Nascosto", Exec="x", NoDisplay="true")
scheda("tutti", "solo-kde.desktop", Name="Solo KDE", Exec="x", OnlyShowIn="KDE;")
scheda("suoi", "org.xfce.mousepad.desktop", Name="Mousepad mio", Exec="mousepad --mio %U", Categories="Utility;TextEditor;", StartupWMClass="Mousepad")

fatti = []
P._parti_vero, P.shutil = P._parti, types.SimpleNamespace(which=lambda n: f"/usr/bin/{n}" if n in ("google-chrome-stable", "x-terminal-emulator", "vlc") else None)
P._parti = lambda c: fatti.append(c)
nomi = {p["nome"] for p in P.app_installate()}
ver("Calcolatrice" in nomi and "Gestore file Thunar" in nomi, "i programmi hanno il nome nella lingua dell'utente", nomi)
ver("Mousepad mio" in nomi and "Mousepad" not in nomi, "la scheda dell'utente vale piu' di quella del sistema", nomi)
ver(not nomi & {"Nascosto", "Solo KDE", "Altro"}, "quelli nascosti, o di un'altra scrivania, non ci sono", nomi)
for detto, voluto in (("calcolatrice", "Calcolatrice"), ("Calculator", "Calcolatrice"), ("blocco note", "Mousepad mio"), ("esplora file", "Gestore file Thunar"),
                      ("finder", "Gestore file Thunar"), ("firefox", "Firefox Web Browser")):
    ver((P.trova(detto) or {}).get("nome") == voluto, f"«{detto}» e' {voluto}", P.trova(detto))
ver(P.trova("fotosciop") is None and P.apri_app("fotosciop") is None, "un programma che non c'e' non c'e'")
P.apri_app("calcolatrice"); P.lancia(P.trova("firefox")["id"], ["https://a.it"]); P.apri_app("htop"); P.apri_app("vlc")
ver(fatti == [["gnome-calculator"], ["firefox", "https://a.it"], ["x-terminal-emulator", "-e", "htop"], ["/usr/bin/vlc"]],
    "li apre col comando della loro scheda, e quelli da terminale nel terminale", fatti)
ver(P.nome_di("Mousepad") == "Mousepad mio" and P.nome_di("org.gnome.Calculator") == "Calcolatrice" and P.nome_di("Google-chrome", "google-chrome") == "Google Chrome"
    and P.nome_di("firefox", "Navigator") == "Firefox", "una finestra si chiama come nel menu", [P.nome_di("Mousepad"), P.nome_di("Google-chrome")])
ver(P.APP_ITALIANE.get("calcolatrice", "x") == "Calcolatrice" and P.APP_ITALIANE.get("whatsapp", "whatsapp") == "whatsapp", "e «chiudi la calcolatrice» sa quale chiudere")
ver(P.terminale("Gnome-terminal") and P.terminale("konsole") and not P.terminale("Mousepad"), "riconosce i terminali: li' si incolla in un altro modo")
veri = ["gnome-terminal-server", "org.gnome.Terminal", "org.gnome.Console", "org.gnome.Ptyxis", "Xfce4-terminal", "Mate-terminal", "Lxterminal", "Qterminal", "Deepin-terminal", "XTerm", "UXTerm", "URxvt", "Tilix", "Terminator", "Alacritty",
        "org.wezfurlong.wezterm", "com.mitchellh.ghostty", "kitty", "foot", "footclient", "st-256color", "Cool-retro-term", "Guake", "Yakuake", "Tilda", "com.raggesilver.BlackBox", "dev.warp.Warp", "tabby", "Hyper", "org.kde.konsole", "io.elementary.terminal"]
falsi = ["Foot Locker", "Football Manager", "Studio", "com.jgraph.drawio", "Konsolekalendar", "Terminus Viewer", "Steam", "Hyperspace", "Kittypad", "Riot", "Element", "Gimp", "Tabbycat", "Warpinator", "Rio Grande", "Stellarium", "firefox", "LibreOffice Writer", "org.gnome.TextEditor"]
ver(not [c for c in veri if not P.terminale(c)] and not [c for c in falsi if P.terminale(c)], "tutti quelli di oggi, e nessun programma che gli somiglia nel nome", ([c for c in veri if not P.terminale(c)], [c for c in falsi if P.terminale(c)]))

# I browser della famiglia di Chrome dicono i loro pulsanti solo se glielo si chiede quando si aprono.
P._parti = P._parti_vero
partiti, P.subprocess = [], types.SimpleNamespace(Popen=lambda c, **k: partiti.append(c), DEVNULL=-3)
cromo = DATI / "opt" / "google" / "chrome"
cromo.mkdir(parents=True)
for n in ("google-chrome", "chrome_100_percent.pak"):
    (cromo / n).write_text("x")
(DATI / "opt" / "bin").mkdir()
(DATI / "opt" / "bin" / "vlc").write_text("x")
P._parti([str(cromo / "google-chrome"), "--profile-directory=Lavoro"]); P._parti([str(DATI / "opt" / "bin" / "vlc")]); P._parti(["flatpak", "run", "com.discordapp.Discord"])
P._parti([str(cromo / "google-chrome"), P._DICE_TUTTO])
ver([c.count(P._DICE_TUTTO) for c in partiti] == [1, 0, 1, 1], "Chrome e i programmi fatti cosi' si aprono dicendo i loro pulsanti, gli altri come sempre", partiti)
# Con lo schermo nuovo (Wayland) i programmi fatti con Qt 5 dicono i loro pulsanti solo se trovano scritto dove: ce lo scrive Jack.
come, indirizzi, lascia_vero = [], [], V.lascia_indirizzo
P.subprocess, V.lascia_indirizzo = types.SimpleNamespace(Popen=lambda c, env=None, **k: come.append(env.get("QT_QPA_PLATFORM")), DEVNULL=-3), lambda: indirizzi.append(1)
for nome, dentro in (("vecchio", b"\x7fELF..libQt5Widgets.so.5"), ("nuovo", b"\x7fELF..libQt6Core.so.6"), ("gnome", b"\x7fELF..libgtk-4.so.1"), ("chissa", b"#!/bin/sh")):
    (DATI / "opt" / "bin" / nome).write_bytes(dentro)
suo_schermo = {k: os.environ.pop(k, None) for k in ("QT_QPA_PLATFORM", "XDG_SESSION_TYPE", "DISPLAY", "WAYLAND_DISPLAY")}
os.environ["DISPLAY"] = ":0"
quattro = [[str(DATI / "opt" / "bin" / n)] for n in ("vecchio", "nuovo", "gnome", "chissa")]
for c in quattro:
    P._parti(c)
ver(come == [None] * 4 and not indirizzi, "con X11 si aprono come sempre", (come, indirizzi))
os.environ["XDG_SESSION_TYPE"] = "wayland"; come.clear()
for c in [*quattro, [str(cromo / "google-chrome")]]:
    P._parti(c)
ver(come == ["xcb", None, None, None, None] and len(indirizzi) == 2, "con Wayland quelli fatti con Qt 5 si aprono dove si lasciano leggere, gli altri come sempre", (come, indirizzi))
P.subprocess, V.lascia_indirizzo = types.SimpleNamespace(Popen=lambda c, **k: partiti.append(c), DEVNULL=-3), lascia_vero
for k, v in suo_schermo.items():
    os.environ.pop(k, None)
    if v:
        os.environ[k] = v

os.environ["LD_LIBRARY_PATH"], os.environ["LD_LIBRARY_PATH_ORIG"], os.environ["QT_PLUGIN_PATH"] = "/dentro/jack", "/sua", "/dentro/jack/qt"
sys.frozen = True
a = P.ambiente()
del sys.frozen
ver(a.get("LD_LIBRARY_PATH") == "/sua" and "QT_PLUGIN_PATH" not in a, "ai programmi dell'utente non arrivano le librerie di Jack", {k: v for k, v in a.items() if "PATH" in k})
for n in ("LD_LIBRARY_PATH", "LD_LIBRARY_PATH_ORIG", "QT_PLUGIN_PATH"):
    os.environ.pop(n)

# ------------------------------------------------------------------ i pulsanti: un programma finto che risponde all'accessibilita'
ATTIVA, SPUNTATO, SI_SCRIVE, ACCESO, CURSORE, PIU_RIGHE, SCELTO, SENSIBILE, SI_VEDE, VISIBILE, APERTO, PRENDE = 1, 4, 7, 8, 12, 17, 23, 24, 25, 30, 10, 11
NIENTE = (":0", "/org/a11y/atspi/null")
ALBERO, conto = {}, [0]


class Ogg:
    def __init__(self, ruolo, nome="", zona=(0, 0, 0, 0), figli=(), stati=(), testo=None, **k):
        conto[0] += 1
        self.chi, self.ruolo, self.nome, self.zona, self.figli, self.testo = (":1.9", f"/o/{conto[0]}"), ruolo, nome, zona, list(figli), testo
        self.stati, self.k = ({ACCESO, SENSIBILE, SI_VEDE, VISIBILE} | {s for s in stati if s > 0}) - {-s for s in stati if s < 0}, k
        ALBERO[self.chi[1]] = self


def risponde(domande, secondi=1.5):
    fuori = []
    for programma, oggetto, interfaccia, cosa, firma, arg in domande:
        o = ALBERO.get(oggetto)
        if interfaccia.endswith("DBus") and cosa == "GetConnectionUnixProcessID":
            fuori.append((77,)); continue
        if o is None:
            fuori.append(None); continue
        if cosa == "Get":
            v = {"Name": ("s", o.nome), "ChildCount": ("i", len(o.figli)), "Description": ("s", o.k.get("nota", "")), "CharacterCount": ("i", len(o.testo or "")) if o.testo is not None else None,
                 "ToolkitName": ("s", "gtk"), "Version": ("s", "3.24")}.get(arg[1])
            fuori.append((v,) if v else None)
        elif cosa == "GetRole":
            fuori.append((o.ruolo,))
        elif cosa == "GetState":
            n = sum(1 << s for s in o.stati)
            fuori.append(([n & 0xFFFFFFFF, n >> 32],))
        elif cosa == "GetChildren":
            fuori.append(([f.chi for f in o.figli],))
        elif cosa == "GetExtents":
            fuori.append((o.zona,))
        elif cosa == "GetText":
            fuori.append(((o.testo if o.testo is not None else "")[arg[0]:arg[1]],) if o.testo is not None else None)
        elif cosa == "GetSelectedChild":
            s = next((f for e in o.figli for f in [e, *e.figli] if SCELTO in f.stati), None) if o.k.get("dice_scelta") else None
            fuori.append((s.chi if s else NIENTE,) if o.k.get("dice_scelta") else None)
        elif cosa == "GetRelationSet":
            fuori.append(([],))
        elif cosa == "GetAttributes":
            fuori.append((o.k.get("attributi", {}),))
        else:
            fuori.append(None)
    return fuori


V._chiedi, V._collega = risponde, lambda: None
APERTE = []
from app import linux_x11  # noqa: E402
linux_x11.finestre = lambda ridotte=False: APERTE
V._V.update(c=None, pid={}, finestre={})
voce = lambda n, x, y, **k: Ogg(35, n, (x, y, 180, 24), **k)
milano = Ogg(32, "Milano", (0, 0, 0, 0), stati=[SCELTO])
finestra = Ogg(23, "Modulo", (100, 100, 600, 500), stati=[ATTIVA], figli=[
    Ogg(34, "", (100, 125, 600, 24), figli=[Ogg(33, "File", (100, 125, 40, 24), figli=[voce("Salva", 0, 0, stati=[-SI_VEDE])])]),
    Ogg(39, "", (100, 150, 600, 400), figli=[
        Ogg(29, "Nome", (110, 160, 80, 20)), Ogg(79, "Nome", (200, 160, 200, 24), testo="Verdolini", stati=[SI_SCRIVE, CURSORE]),
        Ogg(40, "Password", (200, 190, 200, 24), testo="segreta", stati=[SI_SCRIVE]),
        Ogg(11, "Città", (200, 220, 200, 24), figli=[Ogg(33, "", (0, 0, 0, 0), figli=[Ogg(32, "Bari"), milano])]),
        Ogg(7, "Accetto", (110, 250, 100, 20)), Ogg(44, "Azienda", (110, 280, 100, 20), stati=[SPUNTATO]),
        Ogg(43, "Avanti", (110, 310, 100, 30), stati=[-ACCESO, -SENSIBILE], figli=[Ogg(29, "Avanti", (120, 315, 60, 20))]),
        Ogg(43, "Menu", (300, 310, 100, 30), figli=[Ogg(62, "Menu", (300, 310, 100, 30))]),
        Ogg(83, "Un paragrafo lungo", (110, 350, 300, 20), figli=[Ogg(116, "Un paragrafo lungo", (110, 350, 300, 20))]),
        Ogg(43, "", (110, 380, 30, 30), nota="Impostazioni"), Ogg(29, "scorso via", (110, 900, 100, 20))])])
programma = Ogg(75, "modulo", figli=[finestra])
ALBERO["/org/a11y/atspi/accessible/root"] = Ogg(14, "", figli=[programma])
F = {"numero": 5, "app": "Modulo", "titolo": "Modulo", "pid": 77, "classe": "modulo", "x": 100, "y": 100, "w": 600, "h": 500, "dentro": (100, 100, 600, 500), "ombra": [0, 0, 0, 0]}
letto = {(e["t"], e["n"]): e for e in V.interroga(F)["elementi"]}
ver(letto[("Edit", "Nome")]["v"] == "Verdolini" and letto[("Edit", "Nome")]["c"] and letto[("Edit", "Nome")]["x"] == 300, "un campo: che cosa contiene, dov'e', e il cursore", letto.get(("Edit", "Nome")))
ver(letto[("Edit", "Password")]["p"] and not letto[("Edit", "Password")]["v"], "una password non si legge", letto[("Edit", "Password")])
ver(letto[("ComboBox", "Città")]["v"] == "Milano", "una tendina che non dice che cosa c'e' scelto: lo dice la voce segnata", letto[("ComboBox", "Città")])
ver(letto[("CheckBox", "Accetto")]["s"] == "non spuntata" and letto[("RadioButton", "Azienda")]["s"] == "scelta" and letto[("Button", "Avanti")]["s"] == "spento",
    "caselle, scelte e pulsanti spenti con le parole di Windows", {k: v["s"] for k, v in letto.items()})
tutte = [(e["t"], e["n"]) for e in V.interroga(F)["elementi"]]
ver(tutte.count(("Button", "Menu")) == 1 and tutte.count(("Text", "Un paragrafo lungo")) == 1 and ("Text", "Avanti") not in tutte, "niente doppioni: la scritta dentro un pulsante, il pulsante dentro un pulsante", tutte)
riga = lambda n, y, *st: Ogg(56, n, (110, y, 300, 24), stati=st, figli=[Ogg(56, n, (110, y, 300, 24))])
finestra.figli[1].figli += [riga("conti.sh", 420, SCELTO), riga("elenco.txt", 446, SCELTO, CURSORE), riga("foto.jpg", 472)]
e = [(x["n"], x["s"], x["c"]) for x in V.interroga(F)["elementi"] if x["t"] == "DataItem"]
ver(e == [("conti.sh", "scelta", False), ("elenco.txt", "scelta", True), ("foto.jpg", "", False)], "le righe scelte di File di GNOME, dove lo dice solo la scatola fuori", e)
del finestra.figli[1].figli[-3:]
ver(("Button", "Impostazioni") in tutte and ("Text", "scorso via") not in tutte, "un'icona col suo suggerimento ha un nome, quello scorso via non c'e'", tutte)
ver(next(e for e in V.interroga(F)["elementi"] if e["n"] == "File").get("b") is True, "le voci della barra dei menu si riconoscono")

# Prima di toccare qualcosa Jack guarda che cosa c'e' davvero li' (pc_guardia.py): dove sta il cursore, e in quel punto dello schermo.
campo, parola = finestra.figli[1].figli[1], finestra.figli[1].figli[2]
V._V["cursore"] = None
chi = V.chi_ha_il_cursore(F)
ver(chi and chi[0] == {"t": "Edit", "n": "Nome", "p": False, "v": "Verdolini"} and len(chi) > 1 and not any(e["v"] for e in chi[1:]), "chi ha il cursore: il campo, che cosa contiene, e chi lo contiene", chi)
campo.stati.discard(CURSORE); parola.stati.add(CURSORE)
chi = V.chi_ha_il_cursore(F)
ver(chi and chi[0]["n"] == "Password" and chi[0]["p"] and not chi[0]["v"], "il cursore si e' spostato in una password: si sa che lo e', mai che cosa c'e' scritto", chi)
parola.stati.discard(CURSORE)
righe_di_comandi = Ogg(23, "Terminale", (100, 100, 600, 500), stati=[ATTIVA], figli=[Ogg(60, "Terminale", (100, 130, 600, 470), testo="utente@pc:~$ ls", stati=[CURSORE, SI_SCRIVE])])
T7 = {**F, "numero": 7, "titolo": "Terminale"}
programma.figli.append(righe_di_comandi)
APERTE[:] = [T7, F]
V._V["finestre"] = {}
chi = V.chi_ha_il_cursore(T7)
ver(chi and chi[0]["n"] == "Terminale" and not chi[0]["v"], "in un terminale non si ripete tutto lo schermo", chi)
programma.figli.remove(righe_di_comandi)
# Kate e KWrite (visto sul Plasma 6.8, 25/12/2026): i pulsanti in basso dicono di avere il cursore anche loro, e stanno prima del testo. «Il cursore non e' in un testo», e un «a capo» di troppo.
testo_kde = Ogg(79, "invitati.txt", (100, 140, 600, 400), testo="Invitati\nMario Rossi\n", stati=[SI_SCRIVE, PIU_RIGHE, PRENDE, CURSORE])
kwrite = Ogg(23, "invitati.txt — KWrite", (100, 100, 600, 500), stati=[ATTIVA], figli=[Ogg(43, "2:3", (500, 570, 40, 24), stati=[PRENDE, CURSORE]), Ogg(43, "INSERT", (540, 570, 60, 24), stati=[PRENDE, CURSORE]),
                                                                                           Ogg(39, "", (100, 130, 600, 430), figli=[Ogg(37, "invitati.txt", (100, 130, 90, 20), stati=[PRENDE, CURSORE]),
                                                                                                                                    Ogg(39, "", (100, 130, 600, 430), figli=[testo_kde])])])
T8 = {**F, "numero": 8, "titolo": "invitati.txt — KWrite"}
programma.figli.append(kwrite)
APERTE[:] = [T8, F]
V._V.update(finestre={}, cursore=None)
chi = V.chi_ha_il_cursore(T8)
ver(chi and chi[0]["t"] == "Document" and V.testo_col_cursore(T8, 5000) == testo_kde.testo, "il cursore e' nel testo, non nei pulsanti che glielo prestano", chi)
ver([(e["n"], e["t"], e["c"]) for e in V.interroga(T8)["elementi"]] == [("2:3", "Button", False), ("INSERT", "Button", False), ("invitati.txt", "TabItem", False), ("invitati.txt", "Document", True)],
    "e nell'elenco «cursore qui» c'e' una volta sola", V.interroga(T8)["elementi"])
basso = kwrite.figli[:2]
kwrite.figli = kwrite.figli[2:]
V._V["cursore"] = None
ver(V.chi_ha_il_cursore(T8)[0]["t"] == "Document", "nemmeno nella scheda del file, da sola", V.chi_ha_il_cursore(T8))
kwrite.figli = basso + kwrite.figli
testo_kde.stati.discard(CURSORE)
ver(V.chi_ha_il_cursore(T8)[0]["n"] == "2:3", "se non c'e' nessun testo vale il primo che lo dice", V.chi_ha_il_cursore(T8))
programma.figli.remove(kwrite)
APERTE[:] = [F]
V._V["finestre"] = {}
ver(V.chi_ha_il_cursore(F) == [], "nessuno ha il cursore: non si sa", V.chi_ha_il_cursore(F))
campo.stati.add(CURSORE)
sotto = linux.puntato(150, 320)
ver(sotto and sotto[0]["n"] == "Avanti" and sotto[0]["t"] == "Button", "in quel punto dello schermo c'e' quel pulsante", sotto)
ver(linux.puntato(250, 200)[0]["p"] is True and linux.puntato(5000, 5000) == [], "o una password, o niente", (linux.puntato(250, 200), linux.puntato(5000, 5000)))
APERTE.clear()
V._V["finestre"] = {}

volante = Ogg(69, "", (300, 300, 180, 80), stati=[ATTIVA], figli=[Ogg(33, "", (300, 300, 180, 80), figli=[voce("Taglia", 300, 304), voce("Incolla", 300, 330)])])
programma.figli.append(volante)
e = V.interroga(F)["elementi"]
ver([x["n"] for x in e[:2]] == ["Taglia", "Incolla"] and all(x.get("su") for x in e[:2]) and not e[2].get("su"), "il menu del tasto destro sta in cima, e si sa che sta sopra", e[:3])
programma.figli.remove(volante)
tendina = ALBERO[finestra.figli[1].figli[3].chi[1]]
tendina.figli[0].zona, milano.zona, tendina.figli[0].figli[0].zona = (200, 244, 200, 60), (200, 274, 200, 24), (200, 246, 200, 24)
e = [x for x in V.interroga(F)["elementi"] if x.get("su")]
ver([x["n"] for x in e] == ["Bari", "Milano"], "una tendina aperta sta sopra a tutto", e)
DOPPIA = {**F, "w": 1200, "h": 1000, "dentro": (100, 100, 1200, 1000)}
ver(V._come_misura(finestra.chi, programma.chi, DOPPIA)[1] == 2.0, "uno schermo ingrandito al doppio si riconosce", V._come_misura(finestra.chi, programma.chi, DOPPIA))
# I numeri veri presi su GNOME con Wayland il 23/12/2026: (bordo della finestra, con l'ombra), che cosa dice il programma di se', dove comincia a contare davvero.
for chi, bordo, intera, sua, voluto in (
        ("Firefox, che conta dall'ombra e lo dice", (319, 57, 1280, 972), (293, 34, 1332, 1024), (26, 23, 1280, 972), (1, 1.0, 293.0, 34.0)),
        ("Firefox a tutto schermo", (0, 32, 1920, 1048), (0, 32, 1920, 1048), (0, 0, 1920, 1048), (1, 1.0, 0.0, 32.0)),
        ("GTK 3, che conta dall'ombra", (319, 188, 640, 577), (293, 165, 692, 629), (0, 0, 692, 629), (1, 1.0, 293.0, 165.0)),
        ("GTK 3 con lo schermo al doppio", (638, 376, 1280, 1154), (586, 330, 1384, 1258), (0, 0, 692, 629), (1, 2.0, 586.0, 330.0)),
        ("GTK 4, che conta dal bordo", (610, 296, 700, 520), (584, 273, 752, 572), (0, 0, 700, 520), (1, 1.0, 610.0, 296.0)),
        ("Qt, che conta da sotto la sua barra del titolo", (313, 190, 646, 573), (313, 190, 646, 573), (0, 0, 640, 540), (1, 1.0, 316.0, 220.0)),
        ("Qt con lo schermo al doppio", (626, 380, 1292, 1146), (626, 380, 1292, 1146), (0, 0, 640, 540), (1, 2.0, 632.0, 440.0))):
    w = Ogg(23, "W", sua)
    (x, y, l, h), (ix, iy, il, ih) = bordo, intera
    r = V._come_misura(w.chi, programma.chi, {**F, "x": x, "y": y, "w": l, "h": h, "dentro": intera, "ombra": [x - ix, ix + il - x - l, y - iy, iy + ih - y - h]})
    ver(r == voluto, f"dove sono i pulsanti: {chi}", (r, voluto))
barra = Ogg(75, "mutter-x11-frames", figli=[Ogg(23, "Vecchio", (0, 0, 640, 577), figli=[Ogg(43, "Close", (600, 5, 20, 20))])])
ALBERO["/org/a11y/atspi/accessible/root"].figli.append(barra)
V._V.update(finestre={})
ver(V._la_finestra({**F, "numero": 99, "titolo": "Vecchio", "pid": 555}) is None, "la barra che GNOME disegna ai programmi vecchi non e' la loro finestra")
ALBERO["/org/a11y/atspi/accessible/root"].figli.remove(barra)
ver([V._tasti_del_menu(t) for t in ("s;<Alt>f:s;<Primary><Shift>s", "Ctrl+Shift+S", "Ctrl++", "F5", "s")] == ["ctrl+maiusc+s", "ctrl+maiusc+s", "ctrl++", "f5", ""],
    "le scorciatoie dei menu, dei programmi GTK e di quelli Qt", [V._tasti_del_menu(t) for t in ("Ctrl+Shift+S", "Ctrl++", "F5")])

# La domanda «vuoi salvare?» e' una finestra a parte, di un tipo suo: non si scambia per quella che le sta sotto.
domanda = Ogg(2, "Salvare?", (250, 250, 300, 120), figli=[Ogg(29, "Vuoi salvare le modifiche?", (260, 260, 200, 20)), Ogg(43, "Non salvare", (260, 300, 90, 30)), Ogg(43, "Salva", (400, 300, 90, 30))])
D = {**F, "numero": 6, "titolo": "Salvare?", "x": 250, "y": 250, "w": 300, "h": 120, "dentro": (250, 250, 300, 120)}
APERTE[:] = [D, F]
V._V["finestre"] = {}
ver(V.interroga(D) is None, "finche' il programma non l'ha presentata non si leggono i pulsanti della finestra sotto", V.interroga(D))
programma.figli.append(domanda)
ver([e["n"] for e in V.interroga(D)["elementi"]] == ["Vuoi salvare le modifiche?", "Non salvare", "Salva"], "la domanda «vuoi salvare?» si legge, coi suoi pulsanti", V.interroga(D))
programma.figli.remove(domanda)
APERTE.clear()

# ------------------------------------------------------------------ i menu che non dicono le loro voci
from app import foto  # noqa: E402
foto.prendi = lambda x, y, w, h: Image.new("RGB", (w, h), "#eee")
# Due foto aperte nello stesso istante: la libreria di X cadeva, e tutto Jack con lei.
import threading  # noqa: E402
dentro, insieme = [], []


class MssFinto:
    def __init__(self):
        dentro.append(1); time.sleep(0.03); insieme.append(len(dentro)); dentro.pop()


vero_mss, sys.modules["mss"] = sys.modules.get("mss"), types.SimpleNamespace(MSS=MssFinto)
fili = [threading.Thread(target=foto._apri_mss) for _ in range(4)]
[f.start() for f in fili]; [f.join() for f in fili]
sys.modules.pop("mss"); vero_mss and sys.modules.update(mss=vero_mss)
ver(insieme == [1] * 4, "lo schermo si apre a uno alla volta", insieme)
linux.riquadri = lambda: [(500, 200, 220, 90)]
letture = []
pc_testo.righe = lambda img: letture.append(1) or [("Annulla", 30, 10, 60, 14), ("Ctrl+Z", 150, 10, 50, 14), ("Copia", 30, 40, 50, 14), ("Copia tutto", 30, 66, 70, 14)]
linux._MUTI.clear()
muto = linux._con_i_riquadri([{"n": "Nome", "t": "Edit", "x": 20, "y": 20}])
ver([e["n"] for e in muto] == ["Annulla", "Copia", "Copia tutto", "Nome"] and muto[0]["su"] and (muto[0]["x"], muto[0]["y"]) == (610, 217),
    "un menu che non risponde si legge dall'immagine, senza le scorciatoie", muto)
senza_nome = [{"n": "", "t": "MenuItem", "x": 600, "y": y, "su": True} for y in (217, 247, 273)]
ver([e["n"] for e in linux._con_i_riquadri(senza_nome)] == ["Annulla", "Copia", "Copia tutto"] and len(letture) == 1, "uno che ha le voci ma senza nome prende i nomi, e la stessa immagine non si rilegge", senza_nome)

# ------------------------------------------------------------------ mouse, tasti, finestre
gesti = []
linux_x11.muovi = lambda x, y: gesti.append(("muovi", x, y))
linux_x11.tasto_mouse = lambda q, giu: gesti.append((q, giu))
linux.posizione = lambda: (50, 50)
linux_x11.premi = lambda t: gesti.append(("tasti", *t)) or t
linux.time = types.SimpleNamespace(sleep=lambda s: None, time=time.time, monotonic=time.monotonic)
m = linux.Mano()
m.PAUSE = 0
m.click(10, 20, clicks=2); m.scroll(-240); m.hotkey("win", "r"); m.hotkey("ctrl", "shift", "s")
ver(gesti == [("muovi", 10, 20), (1, True), (1, False), (1, True), (1, False), (5, True), (5, False), (5, True), (5, False), ("tasti", "alt", "f2"), ("tasti", "ctrl", "shift", "s")],
    "doppio clic, rotella, e «Esegui» di Windows e' alt+f2", gesti)
linux.posizione = lambda: (0, 0)
try:
    m.click(5, 5); ver(False, "mouse nell'angolo: si ferma")
except linux.FailSafeException:
    ver(True, "mouse nell'angolo: si ferma")
gesti.clear()
linux.posizione = lambda: (50, 50)
m.dragTo(90, 50, duration=0.1)
ver(gesti[0] == (1, True) and gesti[-1] == (1, False) and gesti[-2] == ("muovi", 90, 50), "trascina a piccoli passi e lascia sempre il tasto", gesti)
ver(linux.nome_finestra({"titolo": "Relazione", "app": "LibreOffice Writer"}) == "Relazione — LibreOffice Writer"
    and linux.nome_finestra({"titolo": "Relazione - Mousepad", "app": "Mousepad"}) == "Relazione - Mousepad", "una finestra si chiama col titolo e il programma")
os.environ["XDG_SESSION_TYPE"] = "wayland"
ver(linux.wayland(), "lo schermo nuovo (Wayland) si riconosce")
os.environ["XDG_SESSION_TYPE"] = "x11"; os.environ.pop("WAYLAND_DISPLAY", None)
ver(not linux.wayland(), "e quello di sempre anche")
ver("a" in linux_x11.NOMI_TASTI and "è" in linux_x11.NOMI_TASTI and "f5" in linux_x11.NOMI_TASTI and "fantasia" not in linux_x11.NOMI_TASTI, "i nomi dei tasti")
ver(linux_x11._simbolo("€") == 0x20AC and linux_x11._simbolo("è") == 0xE8 and linux_x11._simbolo("😀") == 0x0101F600, "ogni carattere ha il suo codice, emoji comprese")

# ------------------------------------------------------------------ le scritte dentro un'immagine
chiamate = []


def tesseract(c, **k):
    if "--list-langs" in c:
        return types.SimpleNamespace(stdout="List\neng\nita\nosd\n", stderr="")
    chiamate.append((c[c.index("-l") + 1], k["input"][:20]))
    testa = k["input"].split(b"\n")[1].split()
    alto = int(testa[1])
    return types.SimpleNamespace(stdout=("level\t...\n5\t1\t1\t1\t1\t1\t20\t%d\t60\t14\t91\tCarica\n5\t1\t1\t1\t1\t2\t90\t%d\t60\t14\t88\tpartita\n5\t1\t1\t1\t2\t1\t5\t5\t9\t9\t10\t~\n" % (alto // 2, alto // 2)).encode())


linux.subprocess = types.SimpleNamespace(run=tesseract, DEVNULL=-3)
linux.shutil = types.SimpleNamespace(which=lambda n: "/usr/bin/tesseract")
linux._LETTORE.clear()
righe = linux.parole(bytes(300 * 120), 300, 120)
ver([p[0] for p in righe[0]] == ["Carica", "partita"] and len(righe) == 1 and chiamate[0][0] == "ita+eng", "legge le scritte riga per riga, nella lingua dell'utente", (righe, chiamate))
linux._LETTORE.clear()
linux.shutil = types.SimpleNamespace(which=lambda n: None)
try:
    linux.parole(bytes(100), 10, 10); ver(False, "senza lettore di scritte lo dice")
except ErroreMac as exc:
    ver("tesseract" in str(exc), "senza lettore di scritte lo dice", exc)

# ------------------------------------------------------------------ un programma chiuso e riaperto subito prende lo stesso numero di finestra di prima (25/12/2026)
sys.modules.setdefault("Xlib", types.SimpleNamespace(error=types.SimpleNamespace(XError=RuntimeError)))
finestra_x = {"WM_CLASS": b"mousepad\0Mousepad\0", "_NET_WM_PID": [100], "_NET_WM_NAME": "Lista".encode(), "_NET_WM_DESKTOP": [0]}
linux_x11._X["fisse"] = {}
linux_x11._prop, linux_x11._atomo = lambda d, w, nome: finestra_x.get(nome), lambda d, nome: nome
linux_x11._radice = lambda d: types.SimpleNamespace(translate_coords=lambda w, x, y: types.SimpleNamespace(x=10, y=20))
schermo_x = types.SimpleNamespace(create_resource_object=lambda che, n: types.SimpleNamespace(get_geometry=lambda: types.SimpleNamespace(width=400, height=300)))
prima = linux_x11._una(schermo_x, 7, 0)
finestra_x.update(_NET_WM_PID=[200], WM_CLASS=b"firefox\0Firefox\0")
dopo = linux_x11._una(schermo_x, 7, 0)
ver((prima["pid"], prima["app"]) == (100, "Mousepad mio") and (dopo["pid"], dopo["app"]) == (200, "Firefox"), "stesso numero di finestra ma un altro programma: e' quello di adesso", (prima, dopo))

# ------------------------------------------------------------------ una finestrella blocca quella che ha sotto? (KDE non sempre lo sa)
MODALE = 16
sue = [Ogg(23, "Iscritti", (0, 0, 600, 400)), Ogg(16, "Trova", (50, 50, 200, 100))]
V._programmi, veri = lambda: [((":1.9", app_finta.chi[1]), 41)], (V._programmi, V._chiedi)
app_finta = Ogg(75, "iscritti", (0, 0, 0, 0), figli=sue)
ver(V.tiene_ferma(41, "Trova") is False and V.tiene_ferma(99, "Trova") is False, "«Trova» non blocca nessuno")
sue[1].stati.add(MODALE)
ver(V.tiene_ferma(41, "Trova") is True and V.tiene_ferma(41, "Altra") is False, "una che blocca lo dice il suo programma")
messaggio = Ogg(2, "", (50, 50, 200, 100))
app_finta.figli.append(messaggio)
ver(V.tiene_ferma(41, "") is True, "e un messaggio blocca sempre")
V._chiedi = lambda domande, *a, **k: [None] * len(domande)
ver(V.tiene_ferma(41, "") is None, "un programma che non risponde a nessuno: non si sa")
V._programmi, V._chiedi = veri

# ------------------------------------------------------------------ il Cestino, dove «gio» non c'e' (chi ha installato solo KDE)
from app import linux_programmi  # noqa: E402
linux_programmi.shutil = types.SimpleNamespace(which=lambda n: f"/usr/bin/{n}" if n in ("kioclient5", "xdg-open") else None)
ver(linux_programmi.nel_cestino("/home/marta/nota.txt") == ["kioclient5", "--noninteractive", "move", "/home/marta/nota.txt", "trash:/"], "senza «gio» un file lo butta KDE")
linux_programmi.shutil = types.SimpleNamespace(which=lambda n: f"/usr/bin/{n}")
ver(linux_programmi.nel_cestino("/home/marta/nota.txt")[0] == "gio", "se c'e' «gio» e' lui")

print(f"\n{sum(esiti)} su {len(esiti)}")
sys.exit(0 if all(esiti) else 1)
