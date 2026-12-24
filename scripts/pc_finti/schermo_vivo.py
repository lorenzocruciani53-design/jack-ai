"""Lo schermo dal vivo sul telefono (app/pc_vivo.py), su un PC vero (24/12/2026).

Un telefono finto mette insieme i pezzi che arrivano mentre Jack lavora: alla fine deve avere davanti lo schermo com'e' davvero, col
puntatore al posto giusto. A giudicare e' una foto fatta senza passare da Jack. Da sola: PARTE=vivo (tre minuti)."""
import base64
import io
import threading
import time

from PIL import Image, ImageChops


class Telefono:
    """Quello che fa static/schermo.js: tiene l'ultimo «n», e mette ogni pezzo al suo posto."""

    def __init__(self, P, largo=960):
        self.P, self.largo, self.n, self.tela = P, largo, 0, None
        self.byte = self.pezzi = self.interi = self.clic = 0
        self.strada, self.tempi, self.guai = [], [], []
        self._basta, self._filo = threading.Event(), None

    def chiedi(self, aspetta=1.0):
        inizio = time.time()
        r = self.P.pc_strumenti.esegui("schermo_vivo", {"chi": "telefono", "n": self.n, "largo": self.largo, "aspetta": aspetta})
        self.tempi.append(time.time() - inizio)
        if not r.get("ok"):
            self.guai.append(r)
            return r
        self.n = r["n"]
        if r.get("intero"):
            self.interi += 1
            self.tela = Image.new("RGB", (r["w"], r["h"]))
        for x, y, w, h, dati in r["pezzi"]:
            self.pezzi, self.byte = self.pezzi + 1, self.byte + len(dati)
            pezzo = Image.open(io.BytesIO(base64.b64decode(dati))).convert("RGB")
            assert pezzo.size == (w, h), (pezzo.size, w, h)
            self.tela.paste(pezzo, (x, y))
        self.strada += r["strada"]
        self.clic += r.get("clic") is not None
        return r

    def __enter__(self):   # guarda, intanto che Jack lavora
        self._basta.clear()

        def segui():
            while not self._basta.is_set():
                self.chiedi()
                time.sleep(0.12)
        self._filo = threading.Thread(target=segui, daemon=True)
        self._filo.start()
        return self

    def __exit__(self, *_):
        self._basta.set()
        self._filo.join(30)

    def fermo(self, volte=8):
        """Finche' lo schermo cambia ancora (una finestra che finisce di disegnarsi)."""
        for _ in range(volte):
            if not self.chiedi(0.6).get("pezzi"):
                return


def _vero(P, dove, grande):
    """Lo schermo adesso, senza passare da Jack (con Wayland si puo' solo cosi': li' ci si accontenta della sua foto)."""
    from app import foto, pc_vivo
    if P.SU_WAYLAND:
        img = foto.prendi(*dove)
    else:
        import mss
        with getattr(mss, "MSS", mss.mss)() as s:
            g = s.grab({"left": dove[0], "top": dove[1], "width": dove[2], "height": dove[3]})
            img = Image.frombytes("RGB", g.size, g.bgra, "raw", "BGRX")
    return pc_vivo.riduci(img.convert("RGB"), grande[0]).resize(grande)


def _diversi(a, b):
    """Quanta parte dello schermo e' diversa, da 0 a 1. Rimpicciolite prima: quello che toglie la compressione non conta, un pezzo perso si'."""
    d = ImageChops.difference(a.reduce(4), b.reduce(4)).convert("L").point(lambda v: 255 if v > 36 else 0)
    return sum(1 for v in d.tobytes() if v) / (d.width * d.height)


def _uguale(P, t, nome):
    from app import pc_vivo
    esito, vera = 1.0, None
    for _ in range(4):   # l'orologio, il cursore che lampeggia, una finestra che si apre da sola: si riprova
        t.fermo()
        vera = _vero(P, pc_vivo._schermo()[1], t.tela.size)
        esito = _diversi(t.tela, vera)
        if esito < 0.004:
            break
    if not P.ver(esito < 0.004, nome, f"diverso per {esito:.2%}"):
        t.tela.save(P.USCITA / f"vivo_{len(P.esiti)}_telefono.png")
        vera.save(P.USCITA / f"vivo_{len(P.esiti)}_vero.png")


def prova(P, f, dove, altra=None):
    from app import pc_schermo, pc_vivo
    ver, J = P.ver, P.J
    J("nuova")
    J("finestre", porta_davanti=f.titolo)
    t = Telefono(P)
    r = t.chiedi(0)
    senza = {k: v for k, v in r.items() if k != "pezzi"}
    if not ver(r.get("ok") and r.get("intero") and t.tela, f"{dove}: il telefono vede lo schermo", senza):
        return
    ver(t.tela.width <= 1040 and f.dove(t.tela), f"{dove}: quello con la finestra dove Jack lavora", (senza, t.tela.size))
    _uguale(P, t, f"{dove}: ed e' lo schermo com'e' davvero")
    t.tela.save(P.USCITA / f"telefono_{dove.replace(' ', '_').replace(',', '')}.png")

    def clic(quanti):
        p, tempi = f.dove(J("guarda")["img"]), []
        for k in range(quanti):
            inizio = time.time()
            J("clicca", x=round(p[0]) + 6 * k, y=round(p[1]))
            tempi.append(time.time() - inizio)
        return sum(tempi) / len(tempi)
    da_solo, prima = clic(3), (t.byte, t.pezzi, t.interi, len(t.strada))
    with t:
        guardato = clic(3)
        J("clicca_elemento", nome="Nome")
        J("scrivi_testo", testo="Ciao, dal telefono si vede?", sostituisci=True)
        time.sleep(0.5)
    ver(not t.guai, f"{dove}: intanto che Jack lavora il telefono riceve sempre", t.guai[:2])
    _uguale(P, t, f"{dove}: coi soli pezzi cambiati resta uguale allo schermo vero")
    byte, pezzi = t.byte - prima[0], t.pezzi - prima[1]
    ver(pezzi > 0 and t.interi - prima[2] <= 1 and byte < 260_000, f"{dove}: e ha mandato solo quelli", (pezzi, t.interi - prima[2], byte))
    ver(t.clic >= 1, f"{dove}: si vedono i clic di Jack", t.clic)
    punto, (_, qui) = pc_schermo._cursore(), pc_vivo._schermo()
    vero = ((punto[0] - qui[0]) / qui[2], (punto[1] - qui[1]) / qui[3])
    ultimo = t.strada[-1][1:] if t.strada else None
    ver(ultimo and len(t.strada) > prima[3] and max(abs(a - b) for a, b in zip(ultimo, vero)) < 0.01, f"{dove}: il puntatore e' dov'e' davvero", (ultimo, vero))
    ver(guardato < da_solo * 1.6 + 0.5, f"{dove}: guardarlo non rallenta Jack", (da_solo, guardato))
    print(f"     la prima immagine in {t.tempi[0]:.2f} s; un clic {da_solo:.2f} s, guardato {guardato:.2f}; {pezzi} pezzi, {byte // 1024} KB", flush=True)

    if altra:   # Jack passa a una finestra sull'altro schermo: si vede quello
        J("finestre", porta_davanti=altra.titolo)
        t.fermo()
        ver(altra.dove(t.tela), f"{dove}: Jack passa all'altro schermo e il telefono lo segue", t.tela.size)
        _uguale(P, t, f"{dove}: e anche li' e' lo schermo com'e' davvero")
        t.tela.save(P.USCITA / f"telefono_{dove.replace(' ', '_').replace(',', '')}_altro.png")
    J("fine")
    ver(not pc_vivo._VISTE, f"{dove}: finito il lavoro non resta niente in memoria", list(pc_vivo._VISTE))
