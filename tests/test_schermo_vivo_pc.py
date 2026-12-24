"""Lo schermo dal vivo nella chat del telefono, la parte del PC (app/pc_vivo.py): solo i pezzi cambiati, la strada del puntatore, i clic.

Nessuno schermo vero: la foto e il puntatore sono finti, e chi guarda rimette insieme i pezzi come fa il telefono."""
import base64
import io
import os
import pathlib
import sys
import tempfile
import threading
import time

os.environ.update(JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp())
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from PIL import Image, ImageChops, ImageDraw, ImageStat  # noqa: E402

from app import cornice, foto, pc_schermo as ps, pc_strumenti, pc_vivo as vivo  # noqa: E402

ok = True


def chk(nome, condizione, extra=""):
    global ok
    print("OK  " if condizione else "FAIL", nome, "" if condizione else str(extra)[:600])
    ok &= bool(condizione)


# ---------------------------------------------------------------- uno schermo finto
SCHERMO = {"img": Image.new("RGB", (1920, 1080), "#dfe6ef"), "punto": (300, 300), "dove": (0, 0, 1920, 1080), "foto": 0}


def scrivania():
    img = Image.new("RGB", (1920, 1080), "#dfe6ef")
    d = ImageDraw.Draw(img)
    for i in range(12):
        d.rectangle((40, 60 + i * 78, 420, 120 + i * 78), fill="#ffffff", outline="#c6cfdb")
        d.text((60, 78 + i * 78), f"Verdolini numero {i}", fill="#1c1b19")
    d.rectangle((460, 60, 1880, 1020), fill="#ffffff", outline="#c6cfdb")
    return img


def prendi(x, y, w, h):
    SCHERMO["foto"] += 1
    return SCHERMO["img"].crop((x - SCHERMO["dove"][0], y - SCHERMO["dove"][1], x - SCHERMO["dove"][0] + w, y - SCHERMO["dove"][1] + h))


foto.prendi = prendi
ps._quali_schermi = lambda: [SCHERMO["dove"]]
ps._cursore = lambda: SCHERMO["punto"]
ps.mac.altrove = vivo.mac.altrove = lambda: False
SCHERMO["img"] = scrivania()


class Telefono:
    """Quello che fa il telefono: chiede, e rimette insieme i pezzi."""

    def __init__(self, chi="tel", largo=960):
        self.chi, self.largo, self.n, self.tela, self.peso = chi, largo, 0, None, 0

    def chiede(self, aspetta=0.0):
        e = pc_strumenti.esegui("schermo_vivo", {"chi": self.chi, "n": self.n, "largo": self.largo, "aspetta": aspetta})
        if e.get("ok"):
            self.n = e["n"]
            if e.get("intero"):
                self.tela = Image.new("RGB", (e["w"], e["h"]))
            for x, y, w, h, dati in e["pezzi"]:
                grezzo = base64.b64decode(dati)
                self.peso += len(grezzo)
                pezzo = Image.open(io.BytesIO(grezzo)).convert("RGB")
                assert pezzo.size == (w, h), (pezzo.size, w, h)
                self.tela.paste(pezzo, (x, y))
        return e

    def lontano(self):
        """Quanto e' diverso, in media, quello che vede da quello che c'e' davvero."""
        vero = vivo.riduci(SCHERMO["img"], self.largo)
        return max(ImageStat.Stat(ImageChops.difference(self.tela, vero)).mean)


# ---------------------------------------------------------------- la prima volta, poi solo quello che cambia
t = Telefono()
e = t.chiede()
chk("la prima volta: lo schermo intero, a meta' della grandezza vera", e.get("intero") and (e["w"], e["h"]) == (960, 540) and len(e["pezzi"]) == 1, {k: v for k, v in e.items() if k != "pezzi"})
chk("e pesa pochi KB", 1000 < t.peso < 40_000, t.peso)
chk("quello che si vede e' lo schermo vero", t.lontano() < 2, t.lontano())
primo = t.peso
e = t.chiede()
chk("non e' cambiato niente: nessuna immagine", e["ok"] and e["pezzi"] == [] and e["n"] == 1, e)

ImageDraw.Draw(SCHERMO["img"]).text((520, 940), "Arrivo tra dieci minuti, tieni il tavolo.", fill="#1c1b19")
e, prima = t.chiede(), t.peso - primo
chk("una scritta nuova: solo quel pezzetto", 1 <= len(e["pezzi"]) <= 2 and not e.get("intero") and sum(p[2] * p[3] for p in e["pezzi"]) < 960 * 540 * 0.05, [p[:4] for p in e["pezzi"]])
chk("pesa meno di 2 KB", 0 < prima < 2048, prima)
chk("e sul telefono la scritta c'e'", t.lontano() < 2, t.lontano())

SCHERMO["img"].paste("#101828", (30, 950, 90, 1010))
SCHERMO["img"].paste("#d92d20", (1800, 70, 1860, 110))
e = t.chiede()
chk("due punti lontani: due pezzi, non tutto quello che c'e' in mezzo", len(e["pezzi"]) == 2, [p[:4] for p in e["pezzi"]])
chk("tutti e due al loro posto", t.lontano() < 2, t.lontano())

ImageDraw.Draw(SCHERMO["img"]).rectangle((200, 100, 1700, 1000), fill="#1b2a44")
e = t.chiede()
chk("si apre una finestra grande: lo schermo intero da capo", e.get("intero") and len(e["pezzi"]) == 1, [p[:4] for p in e["pezzi"]])
SCHERMO["img"].putpixel((900, 500), (34, 48, 76))
chk("un punto appena diverso non si vede: non si manda", t.chiede()["pezzi"] == [])
d = ImageDraw.Draw(SCHERMO["img"])
for i in range(40):
    d.ellipse((60 + (i * 397) % 1800, 40 + (i * 211) % 1000, 72 + (i * 397) % 1800, 52 + (i * 211) % 1000), fill="#ffd23f")
e = t.chiede()
chk("tanti puntini sparsi: un pezzo solo che li prende tutti", len(e["pezzi"]) == 1, [p[:4] for p in e["pezzi"]])
chk("e si vedono tutti", t.lontano() < 3, t.lontano())

# ---------------------------------------------------------------- se qualcosa si perde, si riparte da capo
t.n -= 1
e = t.chiede()
chk("un pezzo perso per strada: lo schermo da capo", e.get("intero") and t.lontano() < 3, t.n)
grande = Telefono(largo=1440)
grande.tela, grande.n = t.tela, t.n
e = grande.chiede()
chk("aperto a tutto schermo: da capo, piu' grande", e.get("intero") and e["w"] == 1440, e["w"])
altro = Telefono("tablet")
chk("il tablet guarda per conto suo", altro.chiede().get("intero") and t.chiede()["ok"] and t.chiede()["pezzi"] == [])
SCHERMO["img"], SCHERMO["dove"], SCHERMO["punto"] = Image.new("RGB", (1366, 768), "#334455"), (1920, 0, 1366, 768), (2000, 50)
e = t.chiede()
chk("la finestra passa su un altro schermo: da capo, con le sue misure", e.get("intero") and (e["w"], e["h"]) == (960, 540) and e["strada"][0][1:] == [round(80 / 1366, 4), round(50 / 768, 4)], (e["w"], e["h"], e["strada"]))
SCHERMO["punto"] = (10, 10)
e = t.chiede()
chk("il puntatore e' sull'altro schermo: qui non c'e', e lo dice", e["strada"] == [] and e.get("fuori") is True, e)
SCHERMO["img"], SCHERMO["dove"], SCHERMO["punto"] = Image.new("RGB", (1920, 1080), 0), (0, 0, 1920, 1080), (300, 300)
chk("schermo spento o bloccato: lo dice", t.chiede().get("nero") is True)
SCHERMO["img"] = scrivania()
chk("riacceso: si rivede", t.chiede().get("nero") is None and t.lontano() < 2, t.lontano())
for largo, vuole in ((5000, 1600), (10, 320), ("", 960)):
    g = Telefono("misure", largo)
    chk(f"larghezza {largo!r}: resta una misura sensata", g.chiede()["w"] == vuole, g.n)

# ---------------------------------------------------------------- aspettare un cambiamento
t0, prima = time.monotonic(), SCHERMO["foto"]
e = t.chiede(1.2)
passati, foto_fatte = time.monotonic() - t0, SCHERMO["foto"] - prima
chk("tutto fermo: aspetta, poi dice che e' uguale", e["pezzi"] == [] and 1.1 < passati < 2.5, passati)
chk("e intanto fotografa poco: al massimo cinque volte al secondo", foto_fatte <= passati * 5 + 2, (foto_fatte, passati))


def tra(secondi, cosa):
    threading.Timer(secondi, cosa).start()


tra(0.4, lambda: SCHERMO["img"].paste("#12b76a", (600, 300, 700, 360)))
t0 = time.monotonic()
e = t.chiede(4)
chk("cambia qualcosa mentre aspetta: lo dice subito", e["pezzi"] and time.monotonic() - t0 < 1.6 and t.lontano() < 2, time.monotonic() - t0)


def muovi():
    for i in range(25):
        SCHERMO["punto"] = (300 + i * 40, 300 + i * 10)
        time.sleep(0.02)
    cornice.clicco()


threading.Thread(target=muovi).start()
strade, clic = [], None
for _ in range(4):
    e = t.chiede(1.0)
    strade.append(e["strada"])
    clic = e.get("clic", clic)
punti = [p for s in strade for p in s]
chk("il puntatore si muove: arriva la strada che ha fatto, non solo dov'e'", len(punti) >= 6 and punti[-1][1:] == [round(1260 / 1920, 4), round(540 / 1080, 4)], punti)
chk("in ordine e senza tornare indietro", all(a[1] <= b[1] for a, b in zip(punti, punti[1:])) and all(a[0] <= b[0] for s in strade for a, b in zip(s, s[1:])), punti)
chk("Jack ha cliccato: si sa quanto fa", clic is not None and 0 <= clic < 3000, clic)
chk("e non si ripete", "clic" not in t.chiede())

# ---------------------------------------------------------------- due richieste insieme, di chi si e' ricollegato
esiti = []
vecchia = threading.Thread(target=lambda: esiti.append(pc_strumenti.esegui("schermo_vivo", {"chi": "tel", "n": t.n, "largo": 960, "aspetta": 4})))
vecchia.start()
time.sleep(0.3)
e = t.chiede(0)
vecchia.join(3)
chk("ricollegandosi la richiesta di prima si arrende", not vecchia.is_alive() and esiti and not esiti[0]["ok"], esiti)
chk("e quella nuova va", e["ok"] and t.lontano() < 2, t.lontano())
for i in range(12):
    Telefono(f"tanti-{i}").chiede()
chk("non tiene a mente chiunque sia passato", len(vivo._VISTE) <= vivo.CHI_GUARDA, len(vivo._VISTE))
pc_strumenti.esegui("schermo_fine", {})
chk("finito il lavoro dimentica tutto", not vivo._VISTE)


vero = foto.modo
foto.modo = lambda: "gnome-screenshot"
quante = SCHERMO["foto"]
e = pc_strumenti.esegui("schermo_vivo", {"chi": "tel", "aspetta": 0})
chk("un Linux che a ogni foto fa un lampo: niente schermo dal vivo, e nemmeno una foto", e["ok"] is False and e.get("mai") and SCHERMO["foto"] == quante, e)
foto.modo = vero


def rotto(*_a):
    raise OSError("schermo spento")


foto.prendi = rotto
e = pc_strumenti.esegui("schermo_vivo", {"chi": "tel", "aspetta": 0})
chk("se lo schermo non si vede lo dice, senza cadere", e["ok"] is False and e.get("errore"), e)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
