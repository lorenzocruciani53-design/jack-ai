"""Jack su un Linux con lo schermo nuovo (Wayland) e GNOME: il pezzo che Jack mette nella scrivania (app/linux_gnome.py) e i tasti (app/linux_tasti.py).
Qui GNOME e' finto e risponde come quello vero: niente finestre, mouse, tastiera o appunti veri. Quello vero sta sui PC finti di GitHub.
    python tests/test_linux_gnome.py
"""
import json, os, pathlib, sys, tempfile, types

DATI = pathlib.Path(tempfile.mkdtemp(prefix="jack_gnome_"))
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_PC_DATI=str(DATI), JACK_SENZA_CORNICE="1",
                  HOME=str(DATI), USERPROFILE=str(DATI), XDG_DATA_HOME=str(DATI / "suoi"), XDG_DATA_DIRS=str(DATI / "tutti"), LANG="it_IT.UTF-8", LANGUAGE="it", LC_ALL="",
                  XDG_SESSION_TYPE="wayland", XDG_CURRENT_DESKTOP="ubuntu:GNOME")
os.environ.pop("XDG_RUNTIME_DIR", None)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from PIL import Image  # noqa: E402

from app import linux, linux_gnome as G, linux_tasti as T, linux_x11  # noqa: E402
from app.mac import ErroreMac  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:700]}"))


def errore(fai, *a, **k):
    try:
        fai(*a, **k)
    except ErroreMac as exc:
        return str(exc)
    return ""


# ------------------------------------------------------------------ chi comanda lo schermo, qui
ver(linux._schermo() is G, "GNOME con Wayland: ci pensa il pezzo di Jack dentro GNOME")
os.environ["XDG_CURRENT_DESKTOP"] = "sway"
ver("X11" in errore(linux._schermo), "un'altra scrivania con Wayland: lo dice, e dice come si fa")
os.environ.update(XDG_SESSION_TYPE="x11"); os.environ.pop("WAYLAND_DISPLAY", None)
ver(linux._schermo() is linux_x11, "con X11 si va come sempre")
os.environ.update(XDG_SESSION_TYPE="wayland", XDG_CURRENT_DESKTOP="GNOME")

# ------------------------------------------------------------------ il pezzo dentro GNOME
ver({"46", "50", "57"} <= set(G._versioni(46)) and "44" not in G._versioni(46), "va bene anche per i GNOME che devono ancora uscire", G._versioni(46))
ver({"61", "71"} <= set(G._versioni(61)), "e quando uscira' il 61, anche per quelli dopo", G._versioni(61))
ver(G._versioni(43) == ["40", "41", "42", "43", "44"], "quelli fino al 44 vogliono l'altro modo di scriverlo", G._versioni(43))
nuovo, vecchio = G.codice(46), G.codice(43)
ver("export default class Jack {" in nuovo and "imports.misc" not in nuovo and "function init()" not in nuovo and "import Gio from 'gi://Gio';" in nuovo, "il codice per i GNOME di adesso")
ver("function init()" in vecchio and "export default" not in vecchio and "import Gio from" not in vecchio and "imports.gi;" in vecchio, "e quello per i GNOME di prima")
ver(not any(x in c for c in (nuovo, vecchio) for x in ("@BUS@", "@OGGETTO@", "@VERSIONE@")) and f"versione: {G.VERSIONE}," in nuovo and "'ai.jack.Scrivania'" in vecchio,
    "senza buchi da riempire")

comandi, risposte = [], {"--version": "GNOME Shell 46.2", "enabled-extensions": "['ubuntu-dock@ubuntu.com']", "disable-user-extensions": "false"}


def comando(*c):
    comandi.append(c)
    if c[:2] == ("gsettings", "set"):
        risposte[c[3]] = c[4]
        return ""
    return risposte.get(c[-1], "")


G._comando = comando
risposte["--version"] = ""
ver(G.metti() is False and not G._cartella().exists(), "senza GNOME non mette niente")
risposte["--version"] = "GNOME Shell 46.2"
ver(G.metti() is True and json.loads((G._cartella() / "metadata.json").read_text(encoding="utf-8"))["uuid"] == G.NOME == G._cartella().name
    and (G._cartella() / "extension.js").read_text(encoding="utf-8") == nuovo, "la prima volta mette il pezzo nella cartella dell'utente")
ver(risposte["enabled-extensions"] == "['ubuntu-dock@ubuntu.com', 'jack@jack-ai']", "lo accende, e le altre estensioni restano com'erano", risposte)
comandi.clear()
ver(G.metti() is False and not [c for c in comandi if c[1] == "set"], "la seconda volta non tocca piu' niente", comandi)
ver(not [c for c in comandi if "disable-user-extensions" in c and c[1] == "set"], "e non riaccende mai le estensioni a chi le ha spente")
(G._cartella() / "extension.js").write_text("di un Jack di prima", encoding="utf-8")
ver(G.metti() is True and (G._cartella() / "extension.js").read_text(encoding="utf-8") == nuovo, "quello di un Jack di prima si cambia da solo")
prima = G.chiave()
ver(len(prima) >= 32 and G.chiave() == prima and (os.name == "nt" or (DATI / ".jack" / "scrivania.chiave").stat().st_mode & 0o077 == 0), "la parola d'ordine e' sempre quella e la legge solo l'utente")

# ------------------------------------------------------------------ un GNOME finto
IT = {97: (30, 0), 65: (30, 1), 98: (48, 0), 99: (46, 0), 118: (47, 0), 86: (47, 1), 0xE8: (26, 0), 64: (39, 2), 0x20AC: (18, 2), 43: (27, 0), 42: (27, 1), 49: (2, 0), 32: (57, 0),
      G._simbolo("\n"): (28, 0), T._ALTGR: (100, 0), T._MAIUSC: (42, 0)}
for nome, tasto in (("ctrl", 29), ("alt", 56), ("enter", 28), ("f5", 63), ("tab", 15)):
    IT[linux_x11.NOMI[nome]] = (tasto, 0)
RU = {**{s: v for s, v in IT.items() if s > 0xFE00}, G._simbolo("ф"): (30, 0), G._simbolo("Ф"): (30, 1), 32: (57, 0), G._simbolo("\n"): (28, 0)}
T.mappa = lambda lingua, variante="", opzioni="": {"it": IT, "us": {**IT, 39: (40, 0)}, "ru": RU}.get(lingua, {})
stato = {"lingua": "it", "tipo": "xkb", "maiuscole": False, "appunti": "quelli dell'utente", "finestre": [], "versione": G.VERSIONE, "guasto": None}
fatto = []


def domanda(fai, secondi, dati):
    if stato["guasto"]:
        g = stato["guasto"].pop(0) if isinstance(stato["guasto"], list) else stato["guasto"]
        if g:
            raise g
    fatto.append((fai, dati))
    if fai == "chi":
        return {"versione": stato["versione"]}
    if fai == "finestre":
        return {"finestre": stato["finestre"]}
    if fai == "tastiera":
        return {"lingua": stato["lingua"], "tipo": stato["tipo"], "opzioni": "", "maiuscole": stato["maiuscole"]}
    if fai == "leggi_appunti":
        return {"testo": stato["appunti"]}
    if fai == "appunti":
        stato["appunti"] = dati["testo"]
    if fai == "schermi":
        return {"schermi": [{"x": 1920, "y": 0, "w": 1280, "h": 1024, "primo": False, "k": 1}, {"x": 0, "y": 0, "w": 1920, "h": 1080, "primo": True, "k": 1}]}
    if fai == "davanti":
        for f in stato["finestre"]:
            f["davanti"] = f["numero"] == dati["numero"]
    if fai == "foto" and stato.get("foto", True):
        Image.new("RGBA", (dati["w"], dati["h"]), "#3366cc").save(dati["dove"])
    return {"ok": True}


G._domanda = domanda
G.time = types.SimpleNamespace(sleep=lambda s: None, monotonic=__import__("time").monotonic)

# quando non risponde
stato["guasto"] = G._Manca("non c'e'")
ver(errore(G.chiedi, "mouse") == G.ESCI_E_RIENTRA, "se il pezzo non c'e' ancora lo mette e dice di uscire e rientrare una volta")
risposte["disable-user-extensions"] = "true"
ver(errore(G.chiedi, "mouse") == G.SPENTE, "se l'utente ha spento le estensioni gli dice dove si riaccendono")
risposte["disable-user-extensions"] = "false"
stato["guasto"] = [OSError("caduta"), None, None]
ver(G.chiedi("mouse") == {"ok": True}, "se il collegamento cade se ne fa un altro, e la richiesta arriva")
stato["guasto"] = [TimeoutError(), None]
ver("non risponde" in errore(G.chiedi, "mouse") and len(stato["guasto"]) == 1, "se la scrivania e' bloccata lo dice, senza richiedere due volte la stessa cosa", stato["guasto"])
stato["guasto"] = None
(G._cartella() / "extension.js").write_text("di un Jack di prima", encoding="utf-8")
G._C.clear(); stato["versione"] = 0
G.chiedi("mouse"); G.chiedi("mouse")
ver((G._cartella() / "extension.js").read_text(encoding="utf-8") == nuovo and sum(f == "chi" for f, _ in fatto) >= 1, "se gira quello di un Jack di prima, dal prossimo accesso c'e' quello nuovo")
fatto.clear(); G.chiedi("mouse")
ver(fatto == [("mouse", {})], "e lo controlla una volta sola: poi una richiesta e' una richiesta", fatto)
stato["versione"] = G.VERSIONE

# ------------------------------------------------------------------ finestre
ver(G.schermi() == [(0, 0, 1920, 1080), (1920, 0, 1280, 1024)], "gli schermi, quello principale per primo", G.schermi())


def fin(numero, titolo, x=100, y=80, w=600, h=400, tipo=0, ombra=0, **k):
    return {"numero": numero, "titolo": titolo, "classe": k.pop("classe", "org.gnome.TextEditor"), "istanza": "", "app": "", "pid": 7, "tipo": tipo, "x": x, "y": y, "w": w, "h": h,
            "intera": [x - ombra, y - ombra, w + 2 * ombra, h + 2 * ombra], "ridotta": False, "davanti": False, "di": 0, "blocca": False, "wayland": True, **k}


stato["finestre"] = [fin(3, "Dietro"), fin(1, "Relazione", ombra=26, davanti=True), fin(4, "Ridotta", ridotta=True), fin(8, "", tipo=9, x=500, y=200, w=220, h=90),
                     fin(9, "sfondo", tipo=1), fin(10, "minuscola", w=20, h=20)]
fs = G.finestre()
ver([f["numero"] for f in fs] == [1, 3] and [f["numero"] for f in G.finestre(ridotte=True)] == [1, 3, 4], "prima quella davanti; lo sfondo e i menu non sono finestre, quelle ridotte solo se si chiedono", fs)
ver(fs[0]["dentro"] == (74, 54, 652, 452) and fs[0]["ombra"] == [26, 26, 26, 26] and (fs[0]["x"], fs[0]["w"]) == (100, 600), "dell'ombra attorno si tiene conto, ma non fa parte della finestra", fs[0])
ver(G.riquadri() == [(500, 200, 220, 90)], "i menu aperti", G.riquadri())
stato["finestre"].append(fin(6, "Salvare le modifiche?", tipo=4, di=1, x=250, y=200, w=300, h=150))
ver(G.finestre()[0]["numero"] == 6 and G.sua_domanda(1) == 6, "la domanda «vuoi salvare?» viene prima della finestra che blocca", [f["numero"] for f in G.finestre()])
ver(G.metti_davanti(1) and stato["finestre"][-1]["davanti"], "e quando si porta davanti la finestra, davanti ci va la domanda")
ver(G.metti_davanti(77) is False, "una finestra che non c'e' piu' non si porta davanti")
stato["finestre"].pop()

# ------------------------------------------------------------------ tastiera
fatto.clear()
G.batti("aB è@\n")
colpi = [x for f, d in fatto if f == "tasti" for x in d["tasti"]]
ver(G.si_batte("a è@€ 1") and not G.si_batte("a😀") and not G.si_batte("ф"), "sa che cosa c'e' sulla tastiera che l'utente sta usando")
ver([39, True] in colpi and colpi[colpi.index([39, True]) - 1] == [100, True] and [26, True] in colpi, "«@» e «è» si battono dove stanno sulla tastiera italiana", colpi)
giu = set()
for tasto, premuto in colpi:
    (giu.add if premuto else giu.discard)(tasto)
ver(not giu, "e non resta premuto niente", giu)
fatto.clear(); stato["finestre"][1]["davanti"] = True
G.batti("ab 😀 ф")
ver([f for f, _ in fatto if f in ("tasti", "appunti")] == ["tasti", "appunti", "tasti", "appunti", "tasti", "appunti", "tasti", "appunti"] and stato["appunti"] == "quelli dell'utente",
    "quello che sulla tastiera non c'e' si incolla, e gli appunti tornano quelli dell'utente", ([f for f, _ in fatto], stato["appunti"]))
stato["maiuscole"] = True; fatto.clear()
G.batti("a1")
colpi = [x for f, d in fatto if f == "tasti" for x in d["tasti"]]
ver(colpi == [[42, True], [30, True], [30, False], [42, False], [2, True], [2, False]], "col blocco delle maiuscole acceso le lettere vengono giuste lo stesso", colpi)
stato["maiuscole"] = False
stato["tipo"] = "ibus"; fatto.clear()
G.batti("aa")
ver(not G.si_batte("aa") and [d["testo"] for f, d in fatto if f == "appunti"] == ["aa", "quelli dell'utente"], "con una tastiera cinese o giapponese si incolla tutto", fatto)
stato["tipo"] = "xkb"; stato["lingua"] = "ru"; fatto.clear()
G.premi(["ctrl", "a"])
ver(fatto[-1][1]["tasti"] == [[29, True], [30, True], [30, False], [29, False]], "con una tastiera russa «ctrl+a» e' lo stesso tasto di sempre", fatto[-1])
ver("fantasia" in errore(G.premi, ["ctrl", "fantasia"]), "un tasto che non esiste lo dice")
stato["lingua"] = "it"; fatto.clear()
G.premi(["ctrl", "+"]); uno = fatto[-1][1]["tasti"]; G.premi(["ctrl", "*"])
ver(uno == [[29, True], [27, True], [27, False], [29, False]] and [42, True] in fatto[-1][1]["tasti"], "«ctrl +» senza maiuscolo sulla tastiera italiana, «ctrl *» col maiuscolo", (uno, fatto[-1]))
fatto.clear(); stato["finestre"][1]["classe"] = "org.gnome.Terminal"
G.incolla("ciao")
ver([47, True] in fatto[-2][1]["tasti"] and [42, True] in next(d["tasti"] for f, d in fatto if f == "tasti"), "nei terminali si incolla con ctrl+maiuscolo+v", fatto)

# ------------------------------------------------------------------ foto
img = G.foto((10, 20, 64, 48))
ver(img.size == (64, 48) and img.mode == "RGB" and img.getpixel((5, 5)) == (0x33, 0x66, 0xCC), "la foto di un pezzo di schermo")
ver(not [f for f in pathlib.Path(tempfile.gettempdir()).glob("jack-*.png") if pathlib.Path(fatto[-1][1]["dove"]).name == f.name], "e il file non resta in giro")
stato["foto"] = False
ver("foto" in errore(G.foto, (0, 0, 20, 20)), "se la foto viene vuota lo dice, con parole sue", errore(G.foto, (0, 0, 20, 20)))
stato["foto"] = True

# ------------------------------------------------------------------ la tastiera vera, dove c'e' la libreria di Linux
import importlib  # noqa: E402
importlib.reload(T)
vera = T.mappa("it")
if vera:
    ver(vera[linux_x11._simbolo("è")] == (26, 0) and vera[linux_x11._simbolo("@")] in ((39, 2), (16, 2)) and vera[linux_x11._simbolo("+")] == (27, 0),
        "la tastiera italiana, chiesta alla libreria di Linux («@» c'e' due volte: AltGr+ò e AltGr+q)", [vera.get(linux_x11._simbolo(c)) for c in "è@+"])
    ver(T.mappa("us")[97] == (30, 0) and 97 not in T.mappa("ru") and T.mappa("non_esiste") == {}, "quella americana e quella russa; una che non esiste non fa danni")
else:
    ver(T.mappa("it") == {}, "senza quella libreria non si rompe niente: si incolla")

print(f"\n{sum(esiti)} su {len(esiti)}")
sys.exit(0 if all(esiti) else 1)
