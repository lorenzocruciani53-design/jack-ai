"""Quando Jack usa il computer si vede: cornice colorata e animata sul bordo dello schermo, la
scritta «Jack sta usando il tuo PC», il suo cursore con il fumetto di cosa sta facendo, in alto a
destra il pannello trasparente con i passaggi, e il pulsante «Ferma Jack» (o il tasto Esc).
Anche quando lo schermo e' guardato o usato dal telefono (Jack Code › Schermo) si vede la cornice,
con la scritta «Schermo collegato al telefono»: chi e' davanti al PC lo sa sempre e puo' fermarlo.

Gira come programmino a parte (python -m app.cornice, o Jack.exe --cornice), solo su Windows.
Jack e la cornice si parlano con dei file nella cartella dei dati di Jack su questo PC: ultima
azione, lavoro finito, fermato. La cornice non compare negli screenshot che Jack guarda.

Con piu' chat al lavoro (22/12/2026) la cornice e' una sola: resta finche' ne lavora una. Esc e «Ferma Jack»
sul PC fermano tutte quelle al lavoro in quel momento; lo Stop di una chat ferma solo lei.
"""
from __future__ import annotations

import json
import math
import os
import re
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import insieme, turno_schermo
from .pc_strumenti import cartella_dati

PORTA_UNICA = 8798  # ne gira una sola
_CARTELLA = cartella_dati()
_AZIONE = _CARTELLA / "cornice_azione"
_FINE = _CARTELLA / "cornice_fine"
_FERMA = _CARTELLA / "cornice_ferma"
_PASSI = _CARTELLA / "cornice_passi.json"
_PAUSA = _CARTELLA / "cornice_pausa"  # "fino a quando|quanti secondi mancano": il cursore ce l'ha l'utente
_MUOVE = _CARTELLA / "cornice_muove"  # c'e' mentre Jack sta usando mouse o tastiera
_REMOTO = _CARTELLA / "cornice_remoto"  # lo schermo lo sta guardando (o usando) il telefono
_VELOCE = _CARTELLA / "cornice_veloce"  # l'utente ha chiesto di fare veloce (vale per il lavoro di adesso)
_QUALITA = _CARTELLA / "cornice_qualita"  # la qualita' del disegno scelta a lavoro cominciato: basso, medio, alto, massimo
_FRECCE = _CARTELLA / "cornice_frecce.json"  # le frecce aiutanti: [[x, y, colore, etichetta], ...] dove lavora ognuna
MAX_FRECCE = 20
# I colori delle mani (gli stessi del riquadro «Squadra» in chat, vedi squadra.COLORI).
COLORI_MANI = ("#4f8cff", "#ff6b6b", "#2ec27e", "#f5a623", "#a66cff", "#00b8d9", "#ff7ac6", "#8bc34a", "#ff8a3d",
               "#5c6bc0", "#26a69a", "#e53935", "#ffd23f", "#7e57c2", "#29b6f6", "#ec407a", "#9ccc65", "#ffa726",
               "#78909c", "#d4e157")
FERMO_PER = 60  # secondi in cui, dopo «Ferma», Jack non puo' fare niente
SENZA_AZIONI = 90  # la cornice se ne va da sola
# Strumenti che muovono qualcosa sullo schermo: con questi compare la cornice.
SI_VEDE = {"guarda", "clicca", "scrivi_testo", "premi_tasti", "scorri", "apri", "elementi", "clicca_elemento"}


def _leggi_passi() -> list:
    """Il diario dei passaggi: [[quando, frase, stato]], stato 0 in corso, 1 fatto, 2 non riuscito, 3 pensiero."""
    try:
        return json.loads(_PASSI.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _scrivi_passi(passi: list) -> None:
    try:
        _CARTELLA.mkdir(parents=True, exist_ok=True)
        nuovo = _PASSI.with_suffix(".tmp")
        nuovo.write_text(json.dumps(passi[-12:], ensure_ascii=False), encoding="utf-8")
        for _ in range(5):
            try:
                os.replace(nuovo, _PASSI)
                return
            except OSError:  # la cornice lo sta leggendo proprio adesso
                time.sleep(0.02)
    except OSError:
        pass


def passo(frase: str, stato: int = 0) -> float:
    """Scrive un passaggio nel diario; ritorna il suo segno, per chiuderlo con esito()."""
    frase = " ".join(str(frase or "").split())[:160]
    if not frase or os.environ.get("JACK_SENZA_CORNICE"):
        return 0.0
    passi = _leggi_passi()
    ora = time.time()
    if passi and ora - passi[-1][0] > 180:  # roba di un lavoro vecchio
        passi = []
    _scrivi_passi(passi + [[ora, frase, stato]])
    return ora


def esito(segno: float, stato: int) -> None:
    passi = _leggi_passi()
    for p in passi:
        if p[0] == segno:
            p[2] = int(stato)
            _scrivi_passi(passi)
            return


def pausa(restano: float) -> None:
    """Jack aspetta che l'utente lasci mouse e tastiera (0 = riparte)."""
    if os.environ.get("JACK_SENZA_CORNICE"):
        return
    if restano > 0:
        _segna(_PAUSA, f"{restano:.1f}")
    else:
        _PAUSA.unlink(missing_ok=True)


def muove(si: bool) -> None:
    if os.environ.get("JACK_SENZA_CORNICE"):
        return
    if si:
        _segna(_MUOVE)
    else:
        _MUOVE.unlink(missing_ok=True)


def in_pausa() -> float:
    """Secondi che mancano alla ripartenza, 0 se non e' in pausa."""
    try:
        quando, _, restano = _PAUSA.read_text(encoding="ascii").partition("|")
        return float(restano) if time.time() - float(quando) < 0.6 else 0.0
    except (OSError, ValueError):
        return 0.0


def veloce() -> None:
    """L'utente ha chiesto «fai veloce» (dalla chat). Per un disegno vuol dire la qualita' «basso»."""
    _segna(_VELOCE)
    qualita("basso")


def qualita(livello: str) -> None:
    """La qualita' scelta dall'utente mentre Jack disegna (la domanda in chat): vale per il lavoro di adesso."""
    _segna(_QUALITA, livello)


def qualita_chiesta(dal: float) -> str:
    """L'ultima qualita' scelta dopo l'istante «dal», o «»."""
    return _cosa(_QUALITA) if _quando(_QUALITA) > dal else ""


def veloce_chiesto(dal: float) -> bool:
    """«Fai veloce» chiesto dopo l'istante «dal» (l'inizio del lavoro di adesso)?"""
    return _quando(_VELOCE) > dal


def frecce(punti: list | None, di: str = "") -> None:
    """Dove lavorano le frecce aiutanti, una per mano o per zona del lavoro: (x, y) oppure
    {"x", "y", "colore", "etichetta"}. Senza colore, quello della mano col suo numero. None o [] = nessuna.
    «di»: chi le muove, se non e' il lavoro in corso col mouse («mani» = quelle del browser, che lavorano insieme a lui)."""
    if os.environ.get("JACK_SENZA_CORNICE"):
        return
    file = _FRECCE.with_name(f"{_FRECCE.stem}_{di}_{os.getpid()}.json") if di else _FRECCE
    try:
        if punti:
            righe = []
            for i, p in enumerate(punti[:MAX_FRECCE]):
                x, y, colore, etichetta = ((p.get("x"), p.get("y"), p.get("colore"), p.get("etichetta"))
                                           if isinstance(p, dict) else (p[0], p[1], None, None))
                colore = colore if isinstance(colore, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", colore) else \
                    COLORI_MANI[i % len(COLORI_MANI)]
                righe.append([int(x), int(y), colore, " ".join(str(etichetta or "").split())[:24]])
            file.write_text(json.dumps(righe, ensure_ascii=False), encoding="utf-8")
        else:
            file.unlink(missing_ok=True)
    except OSError:
        pass


def _leggi_frecce() -> list:
    tutte: list = []
    for file in (_FRECCE, *sorted(_FRECCE.parent.glob(f"{_FRECCE.stem}_*.json"))):
        try:
            vecchia = time.time() - file.stat().st_mtime
            if vecchia > 3:  # un lavoro finito o fermato non lascia frecce sullo schermo
                if vecchia > 3600 and file != _FRECCE:
                    file.unlink(missing_ok=True)  # di un Jack spento mentre le mani lavoravano
                continue
            # Anche [x, y] da solo: il Jack del PC acceso prima di un aggiornamento scrive ancora cosi'.
            tutte += [(int(p[0]), int(p[1]), str(p[2]) if len(p) > 2 else COLORI_MANI[i % len(COLORI_MANI)],
                       str(p[3]) if len(p) > 3 else "")
                      for i, p in enumerate(json.loads(file.read_text(encoding="utf-8"))[:MAX_FRECCE])]
        except (OSError, ValueError, TypeError, IndexError):
            continue
    return tutte[:MAX_FRECCE]


def pensiero(frase: str) -> None:
    """Quello che Jack dice tra un'azione e l'altra (solo se sta gia' usando il PC)."""
    if _leggi_passi():
        passo(frase, 3)


def frase(nome: str, a: dict) -> str:
    """Cosa sta facendo, in prima persona: la sua spiegazione se c'e', altrimenti una frase fatta."""
    detta = " ".join(str(a.get("spiegazione") or "").split()).rstrip(" .")
    if detta:
        return detta[:1].upper() + detta[1:]

    def corto(chiave: str, n: int = 40) -> str:
        v = " ".join(str(a.get(chiave) or "").split())
        return v if len(v) <= n else v[:n].rstrip() + "…"

    if nome == "scrivi_testo":
        return f"Scrivo «{corto('testo')}»"
    if nome == "premi_tasti":
        return f"Premo {corto('tasti', 30)}"
    if nome == "scorri":
        return "Scorro in su" if str(a.get("direzione", "")).lower().startswith("su") else "Scorro in giù"
    if nome == "apri":
        return f"Apro {corto('cosa')}"
    if nome == "chiudi":
        return f"Chiudo {corto('cosa')}"
    if nome == "finestre":
        return f"Porto davanti {corto('porta_davanti')}" if a.get("porta_davanti") else "Guardo le finestre aperte"
    if nome == "clicca_elemento" and a.get("nome"):
        return f"Clicco {str(a['nome'])[:40]}"
    fisse = {"guarda": "Guardo lo schermo", "clicca": "Clicco", "elementi": "Leggo i pulsanti", "testo": "Leggo lo schermo",
             "disegna": "Disegno in Paint", "salva_disegni": "Salvo i disegni", "trascina": "Trascino il mouse"}
    return fisse.get(nome, "Lavoro sul PC")


def _segna(file: Path, cosa: str = "") -> None:
    try:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(f"{time.time()}|{cosa}", encoding="ascii")
    except OSError:
        pass


def _quando(file: Path) -> float:
    try:
        return float(file.read_text(encoding="ascii").split("|")[0])
    except (OSError, ValueError):
        return 0.0


def _cosa(file: Path | None = None) -> str:
    """Lo strumento dell'ultima azione, per la scritta in alto (o quello che dice un altro dei file)."""
    try:
        return (file or _AZIONE).read_text(encoding="ascii").partition("|")[2]
    except (OSError, ValueError):
        return ""


_INIZI: dict[str, float] = {}      # chat -> quando e' cominciata la richiesta a cui sta lavorando
_AL_LAVORO: dict[str, float] = {}  # chat -> l'ultima cosa fatta sullo schermo (o nel browser di Jack)
_FERMATE: set[str] = set()         # le chat dove l'utente ha premuto Stop: ferme fino alla loro richiesta dopo


def fermato() -> bool:
    """L'utente ha fermato Jack? Esc e «Ferma Jack» sul PC valgono per tutte le chat che stavano lavorando, lo Stop di una
    chat solo per lei; per tutte, fino alla loro richiesta dopo. Chi non dice la chat (un Jack online di prima) resta fermo
    un minuto."""
    chat = insieme.chat_adesso()
    if chat and chat in _FERMATE:
        return True
    sul_pc, inizio = _quando(_FERMA), _INIZI.get(chat) if chat else None
    return time.time() - sul_pc < FERMO_PER if inizio is None else sul_pc >= inizio


def nuova_richiesta() -> None:
    """Una richiesta nuova dell'utente: per lei il «Ferma» di prima non vale piu'."""
    chat = insieme.chat_adesso()
    if chat:
        for ricordi in (_INIZI, _AL_LAVORO):
            while len(ricordi) > 200:
                ricordi.pop(next(iter(ricordi)))
        ora = time.time()   # su Windows va a scatti di 15 millesimi: nello stesso scatto di un «Ferma», la richiesta viene dopo
        _INIZI[chat] = ora + 0.001 if _quando(_FERMA) == ora else ora
        _FERMATE.discard(chat)
        if turno_schermo.in_corso():
            return  # pausa e movimento sono di un'altra chat che sta lavorando
    else:
        try:
            _FERMA.unlink()
        except OSError:
            pass
    for f in (_PAUSA, _MUOVE):  # rimasti da un lavoro interrotto
        f.unlink(missing_ok=True)


def ferma() -> None:
    """«Ferma» dato da lontano (pulsante Stop in chat): quella chat non tocca piu' niente. Senza chat (un Jack online di
    prima, il PC scollegato) si fermano tutte."""
    chat = insieme.chat_adesso()
    if not chat:
        _segna(_FERMA)
        return
    if len(_FERMATE) > 500:
        _FERMATE.clear()
    _FERMATE.add(chat)
    fine(fermata=True)


def remoto() -> None:
    """Il telefono sta guardando o usando lo schermo: la cornice lo dice (e si puo' fermare)."""
    _segna(_REMOTO)
    azione("remoto")


def _remoto_ora() -> bool:
    return time.time() - _quando(_REMOTO) < 6


def fine(fermata: bool = False) -> None:
    """La chat di adesso ha finito (o l'utente l'ha fermata): la cornice se ne va, se non sta lavorando un'altra."""
    chat, ora = insieme.chat_adesso(), time.time()
    _AL_LAVORO.pop(chat, None)
    if chat and (any(ora - t < turno_schermo.TIENE for t in _AL_LAVORO.values()) or turno_schermo.un_altro()):
        return
    if _quando(_AZIONE):
        _segna(_FINE, "fermato" if fermata else "")


def azione(cosa: str = "") -> None:
    """Jack sta per fare (o ha appena fatto) qualcosa: accende la cornice se serve."""
    _segna(_AZIONE, cosa)
    if cosa != "remoto":  # chi guarda dal telefono non e' una chat al lavoro
        _AL_LAVORO[insieme.chat_adesso()] = time.time()
    accendi()


def al_lavoro() -> bool:
    """Una chat sta usando lo schermo, anche se da un po' non tocca niente (sta pensando, o aspetta una risposta)?"""
    return any(time.time() - t < 600 for t in _AL_LAVORO.values())


def accendi() -> None:
    """La cornice, se non c'e' gia'."""
    if os.name != "nt" or os.environ.get("JACK_SENZA_CORNICE"):
        return
    prova = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        prova.bind(("127.0.0.1", PORTA_UNICA))
    except OSError:
        return  # gia' accesa
    finally:
        prova.close()
    eseguibile = Path(sys.executable)
    senza_finestra = eseguibile.with_name("pythonw.exe")
    if getattr(sys, "frozen", False):  # dentro Jack.exe: lo stesso programma, in modalita' cornice
        comando = [str(eseguibile), "--cornice"]
    else:
        comando = [str(senza_finestra if senza_finestra.exists() else eseguibile), "-m", "app.cornice"]
    try:
        subprocess.Popen(comando, cwd=Path(__file__).resolve().parent.parent, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=subprocess.CREATE_NO_WINDOW)
        time.sleep(0.7)  # il tempo di comparire prima che il mouse si muova
    except OSError:
        pass


# ------------------------------------------------------------------ i disegni

COLORI = [(62, 122, 255), (123, 92, 255), (198, 104, 255), (64, 190, 255)]
ROSSI = [(255, 72, 96), (255, 130, 80), (255, 72, 140), (255, 90, 90)]
AMBRA = [(255, 176, 46), (255, 214, 90), (255, 148, 60), (255, 196, 60)]
class Disegni:
    """Le immagini della cornice. Quello che non cambia si calcola una volta sola."""

    def __init__(self, larghezza: int, altezza: int, scala: float):
        from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

        self.Image, self.ImageChops, self.ImageDraw = Image, ImageChops, ImageDraw
        self.ImageFilter, self.ImageFont = ImageFilter, ImageFont
        self.w, self.h, self.s = larghezza, altezza, scala
        self.spessore = t = self.px(40)

        # Forma del bordo: filo pieno sul margine piu' un alone morbido, angoli interni tondi.
        def cornice(rientro: int, raggio: int):
            m = Image.new("L", (larghezza, altezza), 255)
            ImageDraw.Draw(m).rounded_rectangle(
                (rientro, rientro, larghezza - 1 - rientro, altezza - 1 - rientro), radius=raggio, fill=0)
            return m

        alone = cornice(self.px(7), self.px(30)).filter(ImageFilter.GaussianBlur(self.px(13)))
        alone = alone.point(lambda v: min(255, int(v * 1.25)))
        forma = ImageChops.lighter(alone.point(lambda v: v * 3 // 4), cornice(self.px(3), self.px(14)))
        # Gli angoli da mirino: quattro squadrette staccate dal bordo, lisce e con le punte tonde.
        lato, dentro, grosso, raggio = self.px(40), self.px(11), self.px(4), self.px(16)
        k = 3
        angolo = Image.new("L", (lato * k, lato * k), 0)
        g = ImageDraw.Draw(angolo)
        a, b, sp, r = dentro * k, (lato - grosso) * k, grosso * k, raggio * k
        g.arc((a, a, a + 2 * r, a + 2 * r), start=180, end=270, fill=255, width=sp)
        g.line((a + r, a + sp // 2, b, a + sp // 2), fill=255, width=sp)
        g.line((a + sp // 2, a + r, a + sp // 2, b), fill=255, width=sp)
        for x, y in ((b, a + sp // 2), (a + sp // 2, b)):
            g.ellipse((x - sp // 2, y - sp // 2, x + sp // 2, y + sp // 2), fill=255)
        angolo = angolo.resize((lato, lato), Image.LANCZOS)
        for pezzo, x, y in ((angolo, 0, 0), (angolo.transpose(Image.FLIP_LEFT_RIGHT), larghezza - lato, 0),
                            (angolo.transpose(Image.FLIP_TOP_BOTTOM), 0, altezza - lato),
                            (angolo.transpose(Image.ROTATE_180), larghezza - lato, altezza - lato)):
            zona = (x, y, x + lato, y + lato)
            forma.paste(ImageChops.lighter(forma.crop(zona), pezzo), zona)
        self.zone = [(0, 0, larghezza, t), (larghezza - t, t, larghezza, altezza - t),
                     (0, altezza - t, larghezza, altezza), (0, t, t, altezza - t)]
        self.forme = [forma.crop(z) for z in self.zone]
        # Un nastro di colori lungo tutto il perimetro: farlo scorrere muove la cornice.
        # Gli angoli hanno un colore solo, cosi' i quattro lati si uniscono senza stacchi.
        self.giro = 2 * (larghezza + altezza - 4 * t)
        self.nastri = {False: self._nastro(COLORI), True: self._nastro(ROSSI), "pausa": self._nastro(AMBRA)}
        self._pillole: dict[str, tuple] = {}
        self._cursori = None
        self._aiutanti: dict = {}
        self._righe: dict = {}
        self._fondi: dict = {}
        self._rotelle: list = []
        self._testata: tuple = (None, None)

    def px(self, v: float) -> int:
        return int(round(v * self.s))

    def pronta(self, immagine):
        """Come la vuole Windows: rosso e blu scambiati, e i colori gia' moltiplicati per la trasparenza."""
        r, g, b, a = immagine.split()
        m = self.ImageChops.multiply
        return self.Image.merge("RGBA", (m(b, a), m(g, a), m(r, a), a))

    def carattere(self, px: int, quale: str = "grassetto"):
        for nome in {"normale": ("segoeui.ttf", "arial.ttf"), "mono": ("consola.ttf", "cour.ttf"), "emoji": ("seguiemj.ttf",)}.get(quale, ("segoeuib.ttf", "arialbd.ttf")):
            try:
                return self.ImageFont.truetype(nome, px)
            except OSError:
                continue
        return self.ImageFont.load_default()

    def _nastro(self, colori):
        meta = self.giro // 2  # due giri di colori su tutto il perimetro
        punti = []
        for i in range(meta):
            q = i / meta * len(colori)
            a, b, f = colori[int(q) % len(colori)], colori[(int(q) + 1) % len(colori)], q % 1
            scia = 0.85 * math.exp(-(((i / meta) - 0.5) / 0.035) ** 2)  # la cometa che gira
            punti.append(tuple(round((x + (y - x) * f) * (1 - scia) + 255 * scia) for x, y in zip(a, b)))
        uno = self.Image.new("RGB", (meta, 1))
        uno.putdata(punti)
        # Ripetuto, per poter tagliare un lato intero partendo da qualsiasi punto.
        nastro = self.Image.new("RGB", (meta * 5, 1))
        for i in range(5):
            nastro.paste(uno, (i * meta, 0))
        return nastro

    def bordo(self, secondi: float, rosso: bool = False) -> list:
        """Le quattro strisce (alto, destra, basso, sinistra) in questo istante."""
        nastro = self.nastri[rosso]
        o = int(secondi * self.giro / 7) % (self.giro // 2)
        t = self.spessore
        largo, alto = self.w - 2 * t, self.h - 2 * t
        inizi = [o, o + largo, o + largo + alto, o + 2 * largo + alto]
        strisce = []
        for i, (inizio, forma) in enumerate(zip(inizi, self.forme)):
            riga = nastro.crop((inizio, 0, inizio + (alto if i % 2 else largo), 1))
            if i >= 2:  # sotto e a sinistra si va al contrario: il colore gira in tondo
                riga = riga.transpose(self.Image.FLIP_LEFT_RIGHT)
            if i % 2:
                striscia = riga.transpose(self.Image.ROTATE_270).resize((t, alto), self.Image.NEAREST)
            else:
                intera = self.Image.new("RGB", (self.w, 1), riga.getpixel((0, 0)))
                intera.paste(riga.getpixel((largo - 1, 0)), (self.w - t, 0, self.w, 1))
                intera.paste(riga, (t, 0))
                striscia = intera.resize((self.w, t), self.Image.NEAREST)
            striscia.putalpha(forma)
            strisce.append(striscia)
        return strisce

    def _liscio(self, w: int, h: int, disegna):
        """Disegna grande e poi rimpicciolisce: bordi senza scalini."""
        im = self.Image.new("RGBA", (w * 3, h * 3), (0, 0, 0, 0))
        disegna(self.ImageDraw.Draw(im), 3)
        return im.resize((w, h), self.Image.LANCZOS)

    def pillola(self, secondi: float, rosso=False, finito: bool = False, remoto: bool = False, chiede: bool = False):
        pausa = rosso == "pausa"
        frase = ("Jack ha bisogno di te" if chiede else "Cursore tuo: Jack aspetta" if pausa else "Fermato" if rosso else "Fatto" if finito
                 else "Schermo collegato al telefono" if remoto else "Jack sta usando il tuo PC")
        if frase not in self._pillole:
            f = self.carattere(self.px(16) * 3)
            piccolo = self.carattere(self.px(12) * 3)
            w = int(f.getlength(frase) / 3) + self.px(70) + (0 if (rosso and not pausa) or finito else self.px(50))
            h = self.px(46)

            def fondo(g, k):
                g.rounded_rectangle((0, 0, w * k - 1, h * k - 1), radius=h * k // 2, fill=(14, 18, 34, 240))
                g.text((self.px(46) * k, h * k // 2), frase, font=f, fill=(255, 255, 255, 255), anchor="lm")
                if not ((rosso and not pausa) or finito):  # il tasto Esc, disegnato come un tasto
                    x = (w - self.px(52)) * k
                    g.rounded_rectangle((x, self.px(12) * k, x + self.px(38) * k, (h - self.px(12)) * k),
                                        radius=self.px(6) * k, fill=(48, 55, 84, 255), outline=(130, 140, 180, 255), width=k)
                    g.text((x + self.px(19) * k, h * k // 2), "Esc", font=piccolo, fill=(225, 230, 255, 255), anchor="mm")

            def filo(g, k):
                g.rounded_rectangle((k, k, w * k - k - 1, h * k - k - 1), radius=h * k // 2, outline=(255, 255, 255, 255), width=self.px(2) * k)

            self._pillole[frase] = (self._liscio(w, h, fondo), self._liscio(w, h, filo).getchannel("A"))
        base, filo = self._pillole[frase]
        w, h = base.size
        nastro = self.nastri[rosso]
        o = int(secondi * 420) % (self.giro // 2)
        colore = nastro.crop((o, 0, o + w * 2, 1)).resize((w, h), self.Image.BILINEAR)
        colore.putalpha(filo)
        im = self.Image.alpha_composite(base, colore)
        # La sfera di Jack che respira.
        respiro = 0.5 + 0.5 * math.sin(secondi * 4.2)
        lato = self.px(30)
        tinta = nastro.getpixel((o, 0))

        def sfera(g, k):
            c = lato * k / 2
            for raggio, alfa in ((14, int(30 + 55 * respiro)), (10, int(80 + 60 * respiro))):
                r = self.px(raggio) * k * (0.82 + 0.18 * respiro)
                g.ellipse((c - r, c - r, c + r, c + r), fill=(*tinta, alfa))
            r = self.px(6) * k
            g.ellipse((c - r, c - r, c + r, c + r), fill=(255, 255, 255, 255))

        im.alpha_composite(self._liscio(lato, lato, sfera), (self.px(10), (h - lato) // 2))
        return im

    def cursore(self, secondi: float):
        """La freccia di Jack, grande quanto quella di Windows, con un alone che pulsa."""
        if self._cursori is None:
            lato = self.px(44)
            freccia = [(0, 0), (0, 17), (4.2, 13.2), (7.1, 19.6), (10.6, 18), (7.6, 11.8), (13.4, 11.8)]
            self._cursori = []
            for i in range(24):
                respiro = 0.5 + 0.5 * math.sin(i / 24 * 2 * math.pi)

                def alone(g, k, respiro=respiro):
                    r = self.px(7 + 3 * respiro) * k
                    c = self.px(14) * k
                    g.ellipse((c - r, c - r, c + r, c + r), fill=(96, 130, 255, int(140 - 55 * respiro)))

                def forma(g, k):
                    o = self.px(14)
                    punti = [((o + x * self.s) * k, (o + y * self.s) * k) for x, y in freccia]
                    g.polygon(punti, fill=(84, 108, 255, 255))
                    g.line(punti + punti[:2], fill=(255, 255, 255, 255), width=int(1.5 * self.s * k), joint="curve")

                im = self._liscio(lato, lato, alone).filter(self.ImageFilter.GaussianBlur(self.px(3)))
                sopra = self._liscio(lato, lato, forma)
                scura = self.Image.new("RGBA", (lato, lato), (0, 0, 20, 0))
                scura.putalpha(sopra.getchannel("A").point(lambda v: v * 2 // 5))
                im.alpha_composite(scura.filter(self.ImageFilter.GaussianBlur(self.px(2))), (self.px(1), self.px(2)))
                im.alpha_composite(sopra)
                self._cursori.append(im)
        return self._cursori[int(secondi * 12) % 24]

    @property
    def grande_aiutante(self) -> tuple[int, int]:
        return self.px(44) + self.px(150), self.px(56)

    def aiutante(self, colore: str, etichetta: str = ""):
        """La freccia di una mano: il suo colore, ferma (con 20 frecce che pulsano lo schermo non sarebbe calmo) e,
        se c'e', una piccola etichetta accanto alla punta. Una volta per colore ed etichetta."""
        chiave = (colore, etichetta)
        if chiave in self._aiutanti:
            return self._aiutanti[chiave]
        try:
            rgb = tuple(int(colore[i:i + 2], 16) for i in (1, 3, 5))
        except (TypeError, ValueError):
            rgb = (84, 108, 255)
        freccia = [(0, 0), (0, 17), (4.2, 13.2), (7.1, 19.6), (10.6, 18), (7.6, 11.8), (13.4, 11.8)]
        lato = self.px(44)

        def forma(g, k):
            o = self.px(14)
            punti = [((o + x * self.s) * k, (o + y * self.s) * k) for x, y in freccia]
            g.polygon(punti, fill=(*rgb, 255))
            g.line(punti + punti[:2], fill=(255, 255, 255, 255), width=int(1.5 * self.s * k), joint="curve")

        w, h = self.grande_aiutante
        im = self.Image.new("RGBA", (w, h), (0, 0, 0, 0))
        sopra = self._liscio(lato, lato, forma)
        ombra = self.Image.new("RGBA", (lato, lato), (0, 0, 20, 0))
        ombra.putalpha(sopra.getchannel("A").point(lambda v: v * 2 // 5))
        im.alpha_composite(ombra.filter(self.ImageFilter.GaussianBlur(self.px(2))), (self.px(1), self.px(2)))
        im.alpha_composite(sopra)
        if etichetta:
            font = self.carattere(self.px(11))
            largo = min(w - self.px(32), int(font.getlength(etichetta)) + self.px(14))
            x0, y0, alto = self.px(30), self.px(30), self.px(20)
            g = self.ImageDraw.Draw(im)
            g.rounded_rectangle((x0, y0, x0 + largo, y0 + alto), radius=alto // 2, fill=(*rgb, 235))
            chiaro = sum(rgb) > 560  # sui colori chiari (giallo) il testo scuro si legge meglio
            g.text((x0 + self.px(7), y0 + alto // 2), etichetta, font=font, anchor="lm",
                   fill=(20, 20, 30, 255) if chiaro else (255, 255, 255, 255))
        self._aiutanti[chiave] = im
        return im

    @property
    def punta(self) -> int:
        return self.px(14)  # dove sta la punta della freccia dentro il disegno

    # ---- il fumetto sotto il cursore e il pannello dei passaggi

    def a_capo(self, testo: str, font, largo: float, righe: int) -> list[str]:
        out, riga = [], ""
        for parola in testo.split():
            while font.getlength(parola) > largo and len(parola) > 4:  # un indirizzo lunghissimo
                parola = parola[: int(len(parola) * 0.85)].rstrip("…") + "…"
            prova = f"{riga} {parola}".strip()
            if font.getlength(prova) <= largo:
                riga = prova
                continue
            out.append(riga)
            riga = parola
            if len(out) == righe:
                out[-1] = out[-1][:-2].rstrip() + "…"
                return out
        return out + [riga] if riga else out

    def fumetto(self, testo: str, quanti: int, puntini: int = -1):
        """Il pensiero di Jack: le lettere compaiono man mano, la misura e' gia' quella finale."""
        f = self.carattere(self.px(12.5) * 2)
        righe = self.a_capo(testo, f, self.px(230) * 2, 2)
        larga = max(f.getlength(r) for r in righe) / 2 + (self.px(20) if puntini >= 0 else 0)
        alta_riga = self.px(17)
        w, h = int(larga) + self.px(24), len(righe) * alta_riga + self.px(13)

        def disegna(g, k):
            g.rounded_rectangle((1, 1, w * k - 2, h * k - 2), radius=self.px(12) * k, fill=(14, 18, 36, 225),
                                outline=(122, 140, 255, 235), width=max(1, int(1.4 * self.s * k)))
            restano = quanti
            for n, riga in enumerate(righe):
                y = (self.px(6.5) + n * alta_riga + alta_riga / 2) * k
                g.text((self.px(12) * k, y), riga[:max(0, restano)], font=f, fill=(238, 241, 255, 255), anchor="lm")
                restano -= len(riga)
            if puntini >= 0:
                for i in range(3):
                    x = self.px(12) * k + f.getlength(righe[-1]) + self.px(5 + i * 6) * k
                    y = (self.px(6.5) + (len(righe) - 0.5) * alta_riga) * k
                    r = self.px(1.8 if i == puntini % 3 else 1.1) * k
                    g.ellipse((x - r, y - r, x + r, y + r), fill=(170, 184, 255, 255))

        im = self.Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
        disegna(self.ImageDraw.Draw(im), 2)
        return im.resize((w, h), self.Image.LANCZOS)

    PANNELLO = 292  # larghezza del pannello

    def riga_passo(self, testo: str, stato: int):
        """Una riga del pannello: il segno a sinistra e la frase (il segno 'in corso' si aggiunge dopo)."""
        chiave = (testo, stato)
        if chiave not in self._righe:
            f = self.carattere(self.px(12.5) * 2)
            righe = self.a_capo(testo, f, self.px(self.PANNELLO - 58) * 2, 2)
            alta = self.px(17)
            w, h = self.px(self.PANNELLO), len(righe) * alta + self.px(11)
            im = self.Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
            g = self.ImageDraw.Draw(im)
            tinta = {0: (255, 255, 255, 255), 1: (176, 184, 214, 255), 2: (255, 160, 170, 255), 3: (190, 176, 255, 255)}[stato]
            for n, riga in enumerate(righe):
                g.text((self.px(38) * 2, (self.px(5.5) + n * alta + alta / 2) * 2), riga, font=f, fill=tinta, anchor="lm")
            cx, cy, s = self.px(22) * 2, (self.px(5.5) + alta / 2) * 2, self.s * 2
            if stato == 1:
                g.ellipse((cx - 7 * s, cy - 7 * s, cx + 7 * s, cy + 7 * s), fill=(52, 199, 123, 255))
                g.line((cx - 3.4 * s, cy + 0.2 * s, cx - 0.8 * s, cy + 2.8 * s, cx + 3.6 * s, cy - 2.4 * s),
                       fill=(255, 255, 255, 255), width=int(1.8 * s), joint="curve")
            elif stato == 2:
                g.ellipse((cx - 7 * s, cy - 7 * s, cx + 7 * s, cy + 7 * s), fill=(226, 70, 92, 255))
                for a, b in ((-1, -1), (-1, 1)):
                    g.line((cx + a * 2.8 * s, cy + b * 2.8 * s, cx - a * 2.8 * s, cy - b * 2.8 * s), fill=(255, 255, 255, 255), width=int(1.8 * s))
            elif stato == 3:
                for i in (-1, 0, 1):
                    g.ellipse((cx + i * 5 * s - 1.7 * s, cy - 1.7 * s, cx + i * 5 * s + 1.7 * s, cy + 1.7 * s), fill=(170, 150, 255, 255))
            self._righe[chiave] = im.resize((w, h), self.Image.LANCZOS)
        return self._righe[chiave]

    def rotella(self, secondi: float):
        if not self._rotelle:
            lato = self.px(18)
            for i in range(12):
                def disegna(g, k, a=i * 30):
                    m = self.px(2) * k
                    g.arc((m, m, lato * k - m, lato * k - m), 0, 360, fill=(255, 255, 255, 40), width=int(2.2 * self.s * k))
                    g.arc((m, m, lato * k - m, lato * k - m), a, a + 110, fill=(140, 160, 255, 255), width=int(2.2 * self.s * k))
                self._rotelle.append(self._liscio(lato, lato, disegna))
        return self._rotelle[int(secondi * 14) % 12]

    def pannello(self, voci: list, secondi: float, durata: float, titolo: str, rosso=False):
        """voci: [(testo, stato, eta' in secondi)]; le righe nuove entrano scivolando da destra."""
        w = self.px(self.PANNELLO)
        righe = [(self.riga_passo(t, s), s, eta) for t, s, eta in voci]
        testa = self.px(44)
        h = testa + sum(int(r.height * _morbido(eta / 0.3)) for r, _, eta in righe) + self.px(8)
        if (h, rosso) not in self._fondi:
            def fondo(g, k):
                g.rounded_rectangle((1, 1, w * k - 2, h * k - 2), radius=self.px(16) * k, fill=(12, 16, 32, 188),
                                    outline=(255, 186, 70, 215) if rosso == "pausa" else (255, 96, 118, 200) if rosso else (122, 140, 255, 150),
                                    width=max(1, int(1.3 * self.s * k)))
                g.line((self.px(14) * k, testa * k, (w - self.px(14)) * k, testa * k), fill=(255, 255, 255, 30), width=k)
            if len(self._fondi) > 40:
                self._fondi.clear()
            self._fondi[(h, rosso)] = self._liscio(w, h, fondo)
        im = self.Image.new("RGBA", (w, self.px(440)), (0, 0, 0, 0))
        im.paste(self._fondi[(h, rosso)], (0, 0))
        chiave = (titolo, int(durata))
        if chiave != self._testata[0]:
            def scritte(g, k):
                g.text((self.px(38) * k, testa * k // 2), titolo, font=self.carattere(self.px(13.5) * k), fill=(255, 255, 255, 255), anchor="lm")
                g.text(((w - self.px(16)) * k, testa * k // 2), f"{int(durata) // 60}:{int(durata) % 60:02d}",
                       font=self.carattere(self.px(11.5) * k), fill=(150, 160, 195, 255), anchor="rm")
            self._testata = (chiave, self._liscio(w, testa, scritte))
        im.alpha_composite(self._testata[1])
        pallino = self.px(9)
        tinta = self.nastri[rosso].getpixel((int(secondi * 420) % (self.giro // 2), 0))
        im.alpha_composite(self._liscio(pallino, pallino, lambda g, k: g.ellipse((0, 0, pallino * k - 1, pallino * k - 1), fill=(*tinta, 255))),
                           (self.px(18), (testa - pallino) // 2))
        y = testa + self.px(3)
        for riga, stato, eta in righe:
            q = _morbido(eta / 0.3)
            if q < 1:
                pezzo = riga.copy()
                pezzo.putalpha(pezzo.getchannel("A").point(lambda v, q=q: int(v * q)))
                im.alpha_composite(pezzo, (int((1 - q) * self.px(40)), y))
            else:
                im.alpha_composite(riga, (0, y))
                if stato == 0:
                    im.alpha_composite(self.rotella(secondi), (self.px(13), y + self.px(5)))
            y += int(riga.height * q)
        return im

    def onde(self) -> list:
        """L'onda del clic: due cerchi che si allargano e svaniscono."""
        lato, fotogrammi = self.px(120), []
        for i in range(18):
            q = i / 17

            def disegna(g, k, q=q):
                c = lato * k / 2
                for ritardo in (0.0, 0.28):
                    v = max(0.0, min(1.0, (q - ritardo) / (1 - ritardo)))
                    if v <= 0:
                        continue
                    r = self.px(6 + 50 * (1 - (1 - v) ** 3)) * k
                    g.ellipse((c - r, c - r, c + r, c + r), outline=(130, 150, 255, int(255 * (1 - v))),
                              width=max(1, int((4 - 2.5 * v) * self.s * k)))

            fotogrammi.append(self._liscio(lato, lato, disegna))
        return fotogrammi

    def fascio(self):
        """La lama di luce che scende quando Jack guarda lo schermo."""
        h = self.px(150)
        alfa = self.Image.new("L", (1, h))
        for y in range(h):
            alfa.putpixel((0, y), 190 if y >= h - self.px(3) else int(85 * (y / h) ** 2.4))
        im = self.Image.new("RGBA", (self.w, h), (120, 140, 255, 0))
        im.putalpha(alfa.resize((self.w, h), self.Image.NEAREST))
        return im

    def bottone(self, sopra: bool):
        w, h = self.px(178), self.px(48)

        def disegna(g, k):
            g.rounded_rectangle((k, k, w * k - k, h * k - k), radius=h * k // 2,
                                fill=(226, 54, 78, 255) if sopra else (14, 18, 34, 240),
                                outline=(255, 120, 140, 255), width=self.px(2) * k)
            x, y, q = self.px(32) * k, h * k // 2, self.px(7) * k
            g.rounded_rectangle((x - q, y - q, x + q, y + q), radius=self.px(3) * k,
                                fill=(255, 255, 255, 255) if sopra else (255, 90, 112, 255))
            g.text((self.px(52) * k, y), "Ferma Jack", font=self.carattere(self.px(17) * k), fill=(255, 255, 255, 255), anchor="lm")

        return self._liscio(w, h, disegna)


# ------------------------------------------------------------------ il programmino

def _morbido(q: float) -> float:
    q = max(0.0, min(1.0, q))
    return 1 - (1 - q) ** 3


def _schermi(u, principale: tuple) -> list:
    """(x, y, larghezza, altezza) di ogni schermo, il principale per primo."""
    finti = os.environ.get("JACK_CORNICE_SCHERMI")  # per le prove con un solo monitor: "x,y,w,h;x,y,w,h"
    if finti:
        return [tuple(int(v) for v in s.split(",")) for s in finti.split(";")]
    import ctypes
    from ctypes import wintypes
    trovati: list = []
    tipo = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HANDLE, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)

    def uno(_m, _dc, r, _d):
        q = r.contents
        trovati.append((q.left, q.top, q.right - q.left, q.bottom - q.top))
        return True

    u.EnumDisplayMonitors(None, None, tipo(uno), 0)
    altri = [s for s in trovati if s[:2] != (0, 0)]
    return [principale, *altri]


def main(clic_di_prova: bool = False) -> int:
    """clic_di_prova: solo per le prove, che non hanno una mano (scripts/pc_finti/prova_domanda.py)."""
    if os.name != "nt":
        return 0
    unico = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        unico.bind(("127.0.0.1", PORTA_UNICA))
    except OSError:
        return 0

    import ctypes
    from ctypes import wintypes as W

    u, g = ctypes.windll.user32, ctypes.windll.gdi32
    u.SetProcessDPIAware()
    from . import cornice_domanda, pc_schermo
    pc_schermo.pixel_veri()  # le frecce arrivano in pixel veri, anche con due schermi ingranditi in modo diverso
    u.CreateWindowExW.restype = W.HWND
    u.CreateWindowExW.argtypes = [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, ctypes.c_int, ctypes.c_int,
                                  ctypes.c_int, ctypes.c_int, W.HWND, W.HMENU, W.HINSTANCE, W.LPVOID]
    u.SetWindowPos.argtypes = [W.HWND, W.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.UINT]
    u.GetDC.restype = g.CreateCompatibleDC.restype = W.HDC
    g.CreateDIBSection.restype = g.SelectObject.restype = W.HANDLE
    g.CreateCompatibleDC.argtypes = [W.HDC]
    g.SelectObject.argtypes = [W.HDC, W.HANDLE]
    g.GetCurrentObject.restype = W.HANDLE

    class Intestazione(ctypes.Structure):
        _fields_ = [("biSize", W.DWORD), ("biWidth", W.LONG), ("biHeight", W.LONG), ("biPlanes", W.WORD),
                    ("biBitCount", W.WORD), ("biCompression", W.DWORD), ("biSizeImage", W.DWORD),
                    ("x", W.LONG), ("y", W.LONG), ("usati", W.DWORD), ("importanti", W.DWORD)]

    class Fusione(ctypes.Structure):
        _fields_ = [("op", ctypes.c_byte), ("flags", ctypes.c_byte), ("alfa", ctypes.c_ubyte), ("formato", ctypes.c_byte)]

    g.CreateDIBSection.argtypes = [W.HDC, ctypes.c_void_p, W.UINT, ctypes.POINTER(ctypes.c_void_p), W.HANDLE, W.DWORD]
    u.UpdateLayeredWindow.argtypes = [W.HWND, W.HDC, ctypes.c_void_p, ctypes.c_void_p, W.HDC,
                                      ctypes.c_void_p, W.DWORD, ctypes.c_void_p, W.DWORD]
    schermo = u.GetDC(None)

    class Strato:
        """Una finestrella trasparente, sempre sopra, che non ruba il fuoco."""

        def __init__(self, w: int, h: int, cliccabile: bool = False):
            self.w, self.h, self.alfa = w, h, -1
            stile = 0x00080000 | 0x00000008 | 0x00000080 | 0x08000000 | (0 if cliccabile else 0x00000020)
            self.hwnd = u.CreateWindowExW(stile & ~0x00080000, "STATIC", None,
                                          0x80000000 | (0x100 if cliccabile else 0), 0, 0, w, h, None, None, None, None)
            # Invisibile negli screenshot di Jack. Va detto PRIMA di renderla a strati, dopo Windows rifiuta.
            if not os.environ.get("JACK_CORNICE_FOTOGRAFABILE"):
                u.SetWindowDisplayAffinity(W.HWND(self.hwnd), 0x11)
            u.SetWindowLongW(W.HWND(self.hwnd), -20, stile)
            self.dc = g.CreateCompatibleDC(schermo)
            info = Intestazione(ctypes.sizeof(Intestazione), w, -h, 1, 32)
            self.punti = ctypes.c_void_p()
            g.SelectObject(self.dc, g.CreateDIBSection(self.dc, ctypes.byref(info), 0, ctypes.byref(self.punti), None, 0))
            self.visibile = self.passa = self.passa_ora = False

        def mostra(self, x: int, y: int, alfa: int = 255, immagine=None) -> None:
            if immagine is not None:
                dati = immagine if isinstance(immagine, bytes) else disegni.pronta(immagine).tobytes()
                ctypes.memmove(self.punti, dati, len(dati))
            dove, grande, origine = W.POINT(x, y), W.SIZE(self.w, self.h), W.POINT(0, 0)
            u.UpdateLayeredWindow(self.hwnd, schermo, ctypes.byref(dove), ctypes.byref(grande), self.dc,
                                  ctypes.byref(origine), 0, ctypes.byref(Fusione(0, 0, max(0, min(255, alfa)), 1)), 2)
            if not self.visibile:
                u.ShowWindow(W.HWND(self.hwnd), 8)
                self.visibile = True

        def nascondi(self) -> None:
            if self.visibile:
                u.ShowWindow(W.HWND(self.hwnd), 0)
                self.visibile = False

        def lascia_passare(self, si: bool) -> None:
            """Si vede, ma i clic arrivano a quello che c'e' sotto."""
            if getattr(self, "passa", False) != si:
                self.passa = si
                stile = u.GetWindowLongW(W.HWND(self.hwnd), -20)
                u.SetWindowLongW(W.HWND(self.hwnd), -20, stile | 0x20 if si else stile & ~0x20)

        def butta(self) -> None:
            vecchio = g.GetCurrentObject(W.HDC(self.dc), 7)
            u.DestroyWindow(W.HWND(self.hwnd))
            g.DeleteDC(W.HDC(self.dc))
            g.DeleteObject(W.HANDLE(vecchio))

    larghezza, altezza = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
    scala = max(1.0, u.GetDpiForSystem() / 96)
    disegni = Disegni(larghezza, altezza, scala)
    bordi = [Strato(z[2] - z[0], z[3] - z[1]) for z in disegni.zone]
    schermi = _schermi(u, (0, 0, larghezza, altezza))
    altri = []  # la cornice anche sugli schermi oltre il principale (scritte e pannello restano li')
    for sx, sy, sw, sh in schermi[1:]:
        d = Disegni(sw, sh, scala)
        altri.append((sx, sy, d, [Strato(z[2] - z[0], z[3] - z[1]) for z in d.zone]))
    fascio_img, onde = disegni.fascio(), disegni.onde()
    fascio = Strato(*fascio_img.size)
    onda = Strato(*onde[0].size)
    pillole: dict[tuple, Strato] = {}
    tasti_img = {False: disegni.bottone(False), True: disegni.bottone(True)}
    ferma = Strato(*tasti_img[False].size, cliccabile=True)
    freccia = Strato(*disegni.cursore(0).size)
    aiutanti: list = []      # le frecce aiutanti (spariscono quando il cursore e' dell'utente)
    dove_aiutanti: list = []   # dove stanno adesso (scivolano verso il punto nuovo)
    punti_aiutanti: list = []
    fumetto = Strato(disegni.px(270), disegni.px(62))
    pannello = Strato(disegni.px(disegni.PANNELLO), disegni.px(440))
    passi: list = []
    testo_ora, testo_da, chiave_fumetto, fumetto_dim = "", 0.0, None, (0, 0)
    bx = by = None
    pausa = 0.0              # secondi che mancano alla ripartenza
    tuo_fino = 0.0           # l'utente ha appena mosso il mouse mentre Jack non lo usava
    mosso, ultimo_punto, opacita_mia = 0.0, None, 1.0
    muove_jack, fermo_da = False, 0.0
    ultimo_pannello = 0.0
    chiave_pannello = posto_fumetto = None
    fx, fy = (larghezza - ferma.w) // 2, altezza - ferma.h - disegni.px(70)

    ctypes.windll.winmm.timeBeginPeriod(1)  # pause precise: senza, l'animazione va a scatti
    tasto = int(os.environ.get("JACK_CORNICE_TASTO") or "0x1B", 0)  # Esc (le prove ne usano uno che non fa niente)
    u.GetAsyncKeyState(tasto), u.GetAsyncKeyState(0x01)  # azzera i tasti premuti prima
    msg, punto = W.MSG(), W.POINT()

    class Origine(ctypes.Structure):
        _fields_ = [("dispositivo", ctypes.c_int), ("origine", ctypes.c_int)]

    origine = Origine()

    def clic_vero() -> bool:
        """Il clic appena letto l'ha fatto un mouse, un touchpad o un dito, non un programma: Jack il mouse lo muove davvero, e
        non deve poter premere «Consenti» da solo. Nel dubbio e' no: resta la chat."""
        return bool(u.GetCurrentInputMessageSource(ctypes.byref(origine))) and origine.origine == 1  # IMO_HARDWARE

    carta = strato_carta = None   # la domanda aperta (cornice_domanda.py)
    aperte: list = []
    in_arrivo, pronte = "", []    # quella che un thread sta disegnando: intanto cursore e cornice non si fermano
    risposte: set = set()
    ultima_domanda = 0.0
    pannello_alto = disegni.px(60)

    def prepara(domanda: dict, quante: int) -> None:
        try:
            pronte.append(cornice_domanda.Carta(disegni, domanda, altezza - disegni.px(62) - disegni.px(16), quante).scalda((pannello.w, pannello_alto)))
        except Exception:  # noqa: BLE001 - non si riesce a disegnarla: resta la chat, e la cornice va avanti
            pronte.append(domanda["id"])

    avvio = time.perf_counter()
    avvio_ora = time.time()
    ultimo_bordo = ultimo_file = ultima_carta = ultimo_sopra = 0.0
    disegno_cursore = None
    azione_t, cosa, finito = avvio_ora, _cosa(), 0.0
    vista_azione = 0.0
    scansione = clic_t = None
    clic_dove = (0, 0)
    premuto = sopra = False
    pillola_ora = None
    uscita = None  # (inizio, fermato)

    while True:
        while u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
            if carta and msg.message in (0x201, 0x202, 0x203) and msg.hWnd == strato_carta.hwnd:  # giu', su, giu' del doppio clic
                if not (clic_vero() or clic_di_prova):
                    carta.clic_finto()
                    continue
                scelta = carta.premuto(ctypes.c_short(msg.lParam & 0xFFFF).value, ctypes.c_short((msg.lParam >> 16) & 0xFFFF).value,
                                       msg.message != 0x202, time.perf_counter())
                if scelta is not None:
                    if cornice_domanda.rispondi(carta.domanda["id"], scelta):
                        risposte.add(carta.domanda["id"])
                    else:
                        carta.scelta = None  # non e' partita: la domanda resta li'
            u.TranslateMessage(ctypes.byref(msg))
            u.DispatchMessageW(ctypes.byref(msg))
        adesso = time.perf_counter()
        ora = time.time()
        t_ = adesso - avvio
        u.GetCursorPos(ctypes.byref(punto))

        if adesso - ultimo_file > 0.12:
            ultimo_file = adesso
            azione_t = max(_quando(_AZIONE), avvio_ora)
            cosa, finito = _cosa(), _quando(_FINE)
            passi = _leggi_passi()
            aperte = [d for d in cornice_domanda.leggi() if d["id"] not in risposte]
            if aperte or carta:
                ultima_domanda = ora  # aspettare te non e' stare senza far niente
            if carta and carta.scelta is None and not carta.chiude and carta.domanda["id"] not in {d["id"] for d in aperte}:
                carta.chiude = adesso  # risposto dalla chat, o non serve piu'
            if not carta and not in_arrivo and aperte and uscita is None:
                in_arrivo = aperte[0]["id"]
                threading.Thread(target=prepara, args=(aperte[0], len(aperte)), daemon=True).start()
            if pronte:
                carta, in_arrivo = pronte.pop(), ""
                if not isinstance(carta, cornice_domanda.Carta):
                    risposte.add(carta)
                    carta = None
                elif uscita or carta.domanda["id"] not in {d["id"] for d in aperte}:
                    carta = None  # intanto hai risposto dalla chat
                else:
                    carta.nata = adesso
                    strato_carta = Strato(carta.w, carta.h, cliccabile=True)
            pausa = in_pausa()
            punti_aiutanti = _leggi_frecce()
            if pausa:
                azione_t = ora  # aspettare l'utente non e' stare senza far niente
            if cosa == "guarda" and _quando(_AZIONE) - vista_azione > 0.6 and scansione is None:
                scansione = adesso
            vista_azione = _quando(_AZIONE)

        # Se il mouse si muove e non e' Jack a muoverlo, ce l'ha l'utente. (Il segno si legge a ogni
        # fotogramma: in ritardo, i movimenti di Jack sembrerebbero dell'utente.)
        muoveva, muove_jack = muove_jack, _MUOVE.exists()
        if muoveva and not muove_jack:
            fermo_da = adesso
        if ultimo_punto and not muove_jack and adesso - fermo_da > 0.15:
            mosso = mosso * 0.9 + abs(punto.x - ultimo_punto[0]) + abs(punto.y - ultimo_punto[1])
            if mosso > disegni.px(24):
                tuo_fino = adesso + 2.0
        else:
            mosso = 0.0
        ultimo_punto = (punto.x, punto.y)
        restano = pausa or max(0.0, tuo_fino - adesso)
        if muove_jack and not pausa:
            tuo_fino = restano = 0.0

        stato_tasto = u.GetAsyncKeyState(0x01)
        giu = bool(stato_tasto & 0x8000)
        cliccato = giu and not premuto  # solo la pressione di adesso, mai una vecchia
        premuto = giu
        if carta and not giu:
            carta.lasciato(adesso)
        sul_bottone = fx <= punto.x <= fx + ferma.w and fy <= punto.y <= fy + ferma.h
        if uscita and not uscita[1] and (aperte or _quando(_AZIONE) > avvio_ora + (uscita[0] - avvio)):
            uscita = None  # e' ripartito (o ti chiede qualcosa) mentre stava salutando
            azione_t = _quando(_AZIONE)
            ferma.nascondi()
        if uscita is None:
            esc = u.GetAsyncKeyState(tasto) & 0x8000
            # Subito dopo un'azione di Jack, Esc o il clic sono suoi, non dell'utente.
            if (esc or (cliccato and sul_bottone)) and ora - _quando(_AZIONE) > 0.9:
                _segna(_FERMA)
                uscita = (adesso, True)
            elif carta or aperte:
                pass  # c'e' una domanda aperta: resta
            elif ((finito > azione_t and ora - finito > 1.2) or ora - max(azione_t, ultima_domanda) > SENZA_AZIONI
                  or (cosa == "remoto" and ora - azione_t > 6)):  # il telefono ha smesso di guardare
                # Fermato dalla chat (Stop): la cornice lo dice subito, invece di restare accesa fino a 90 secondi.
                uscita = (adesso, finito > azione_t and _cosa(_FINE) == "fermato")
        su_carta = bool(carta and not strato_carta.passa_ora and larghezza - disegni.px(20) - carta.w <= punto.x < larghezza - disegni.px(20)
                        and disegni.px(62) <= punto.y < disegni.px(62) + carta.h)
        if carta:
            carta.sopra = carta.tasto_a(punto.x - (larghezza - disegni.px(20) - carta.w), punto.y - disegni.px(62)) if su_carta else None
            if su_carta and not carta.chiude and adesso - ultimo_sopra > 0.15:
                ultimo_sopra = adesso
                _segna(cornice_domanda._SOPRA)
        if su_carta:
            tuo_fino = max(tuo_fino, adesso + 0.5)  # stai leggendo o scegliendo: il cursore e' tuo anche se sta fermo
        if cliccato and not su_carta and not (sul_bottone and uscita):
            clic_t, clic_dove = adesso, (punto.x, punto.y)

        # Entrata e uscita: dissolvenza, la scritta scende, il pulsante sale.
        entra = _morbido(t_ / 0.55)
        rosso = bool(uscita and uscita[1])
        tuo = restano > 0 and not uscita
        aspetta_te = bool(carta and carta.domanda["ferma"] and carta.scelta is None and not carta.chiude and not uscita)
        tema = "pausa" if tuo or aspetta_te else rosso
        via = 0.0
        if uscita:
            via = max(0.0, (adesso - uscita[0] - (0.7 if rosso else 1.6)) / 0.4)
            if via >= 1:
                return 0
        forza = entra * (1 - via)
        concluso = bool(uscita) and not rosso
        # Cursore e fumetto se ne vanno subito; cornice e pannello restano un attimo a dire com'e' finita.
        mio = forza if not uscita else forza * max(0.0, 1 - (adesso - uscita[0]) / 0.25)

        if adesso - ultimo_bordo > 1 / 20:
            ultimo_bordo = adesso
            respiro = 0.88 + 0.12 * math.sin(t_ * 2.6)
            alfa = int(255 * forza * (1 if rosso else respiro))
            for strato, zona, striscia in zip(bordi, disegni.zone, disegni.bordo(t_, tema)):
                strato.mostra(zona[0], zona[1], alfa, striscia)
            for sx, sy, d, strati in altri:
                for strato, zona, striscia in zip(strati, d.zone, d.bordo(t_, tema)):
                    strato.mostra(sx + zona[0], sy + zona[1], alfa, striscia)
            immagine = disegni.pillola(t_, tema, concluso, remoto=_remoto_ora() and cosa == "remoto", chiede=aspetta_te)
            chiave = immagine.size
            if chiave not in pillole:
                pillole[chiave] = Strato(*chiave)
            if pillola_ora is not None and pillola_ora is not pillole[chiave]:
                pillola_ora.nascondi()
            pillola_ora = pillole[chiave]
            pillola_ora.mostra((larghezza - immagine.width) // 2,
                               int(disegni.px(14) - (1 - forza) * disegni.px(70)), int(255 * forza), immagine)
            if sul_bottone != sopra or not ferma.visibile or forza < 1:
                sopra = sul_bottone
                if uscita:
                    ferma.nascondi()
                else:
                    ferma.mostra(fx, int(fy + (1 - forza) * disegni.px(90)), int(255 * forza), tasti_img[sopra])

        # Quando il cursore e' dell'utente, la freccia di Jack sfuma via: resta il suo.
        opacita_mia += ((0.0 if tuo else 1.0) - opacita_mia) * 0.2
        opacita_mia = 1.0 if opacita_mia > 0.98 else opacita_mia

        # Spostare la finestra costa quasi niente: si ridisegna solo quando l'alone cambia davvero.
        nuovo = disegni.cursore(t_)
        xc, yc = punto.x - disegni.punta, punto.y - disegni.punta
        if nuovo is not disegno_cursore or mio < 1 or opacita_mia < 1:
            disegno_cursore = nuovo
            freccia.mostra(xc, yc, int(255 * mio * opacita_mia), nuovo)
        else:
            u.SetWindowPos(W.HWND(freccia.hwnd), W.HWND(-1), xc, yc, 0, 0, 0x0001 | 0x0010)

        # Le frecce aiutanti: una per zona del lavoro, scivolano dove lavora ognuna. Quando il cursore e' dell'utente
        # spariscono con la freccia di Jack: resta solo il suo.
        while len(aiutanti) < len(punti_aiutanti):
            aiutanti.append(Strato(*disegni.grande_aiutante))
            dove_aiutanti.append(None)
        for i, strato in enumerate(aiutanti):
            if i >= len(punti_aiutanti) or mio * opacita_mia < 0.05:
                strato.nascondi()
                dove_aiutanti[i] = None
                continue
            tx, ty, colore, etichetta = punti_aiutanti[i]
            px0, py0 = dove_aiutanti[i] or (tx, ty)
            px0, py0 = px0 + (tx - px0) * 0.35, py0 + (ty - py0) * 0.35
            dove_aiutanti[i] = (px0, py0)
            immagine = disegni.aiutante(colore, etichetta)
            strato.mostra(int(px0) - disegni.punta, int(py0) - disegni.punta, int(230 * mio * opacita_mia),
                          immagine if getattr(strato, "immagine", None) is not immagine else None)
            strato.immagine = immagine

        # Il fumetto: l'ultima cosa che ha detto o sta facendo; se tace da un po', sta pensando.
        ultimo = passi[-1] if passi else None
        pensa = not ultimo or (ultimo[2] in (1, 2) and ora - ultimo[0] > 3.5)
        testo = "Sto pensando" if pensa else ultimo[1]
        if aspetta_te:
            pensa, testo = False, "Rispondimi in alto a destra"
        elif tuo:
            pensa, testo = False, f"Il cursore è tuo · riparto tra {math.ceil(restano)} s"
        if testo != testo_ora:
            # il conto alla rovescia non si riscrive da capo ogni secondo
            testo_da = adesso - 9 if tuo and testo_ora.startswith("Il cursore è tuo") else adesso
            testo_ora = testo
        quanti = int((adesso - testo_da) * 55)
        chiave = (testo, min(quanti, len(testo)), int(t_ * 3) % 3 if pensa else -1)
        if chiave != chiave_fumetto:
            chiave_fumetto = chiave
            immagine = disegni.fumetto(testo, chiave[1], chiave[2])
            fumetto_dim = immagine.size
            tela = disegni.Image.new("RGBA", (fumetto.w, fumetto.h), (0, 0, 0, 0))
            tela.paste(immagine, (0, 0))
        else:
            tela = None
        # Sotto a destra della punta; vicino ai bordi passa dall'altra parte.
        destra, basso = next(((sx + sw, sy + sh) for sx, sy, sw, sh in schermi
                              if sx <= punto.x < sx + sw and sy <= punto.y < sy + sh), (larghezza, altezza))
        mx = punto.x + disegni.px(14)
        if mx + fumetto_dim[0] > destra - disegni.px(10):
            mx = punto.x - fumetto_dim[0] - disegni.px(8)
        my = punto.y + disegni.px(24)
        if my + fumetto_dim[1] > basso - disegni.px(10):
            my = punto.y - fumetto_dim[1] - disegni.px(10)
        bx, by = (mx, my) if bx is None else (bx + (mx - bx) * 0.3, by + (my - by) * 0.3)
        # Vicino alla domanda il fumetto si toglie: coprirebbe i pulsanti.
        vicino = bool(carta) and bx + fumetto_dim[0] > larghezza - disegni.px(36) - carta.w and by < disegni.px(78) + carta.h
        posto = (int(round(bx)), int(round(by)), 0 if vicino else int(255 * mio))
        if tela is not None or posto != posto_fumetto:
            posto_fumetto = posto
            fumetto.mostra(*posto, tela)

        # Il pannello in alto a destra con gli ultimi passaggi.
        if adesso - ultimo_pannello > 1 / 15:
            ultimo_pannello = adesso
            voci = [(p[1], p[2], ora - p[0]) for p in passi[-5:]]
            if rosso:  # quello che stava facendo non l'ha finito
                voci = [(a, 2 if s == 0 else s, e) for a, s, e in voci]
            if concluso:
                voci = [(a, 1 if s == 0 else s, e) for a, s, e in voci]
            titolo = ("In pausa: tocca a te" if tuo else "Fermato da te" if rosso else "Ho finito" if concluso
                      else "Dal telefono" if cosa == "remoto" else "Jack al lavoro")
            durata = (uscita[0] - avvio) if uscita else t_
            gira = any(s == 0 or e < 0.4 for _, s, e in voci)
            chiave = ([(a, s, min(e, 0.4)) for a, s, e in voci], int(durata), titolo, int(t_ * 10) if gira and not tuo else 0)
            quadro = None
            if chiave != chiave_pannello or forza < 1:
                chiave_pannello = chiave
                quadro = disegni.pannello(voci, t_, durata, titolo, tema)
            if quadro is not None:
                pannello_alto = quadro.getchannel("A").getbbox()[3]
            px_ = larghezza - pannello.w - disegni.px(20) + int((1 - forza) * disegni.px(90))
            pannello.mostra(px_, disegni.px(62), int(255 * forza * (1 - (min(1.0, max(0.0, carta.quanto(adesso) * 3)) if carta else 0))), quadro)

        # La domanda: il pannello si apre e diventa lei. Se Jack e' fermo ad aspettarti si tocca subito; se intanto lavora, i clic le
        # passano sotto (sono i suoi: sta disegnando) finche' il mouse non lo prendi tu.
        if carta and (carta.finita(adesso) or uscita):
            strato_carta.nascondi()
            strato_carta.butta()
            carta = strato_carta = None
        elif carta:
            mouse_tuo = in_pausa() > 0 or (tuo_fino > adesso and not muove_jack)
            strato_carta.passa_ora = bool(carta.chiude) or not mouse_tuo and (muove_jack or not carta.domanda["ferma"])
            strato_carta.lascia_passare(strato_carta.passa_ora)
            if adesso - ultima_carta > (0 if adesso - carta.nata < 1 or carta.chiude else 1 / 35):
                ultima_carta = adesso
                try:
                    punti_carta = carta.dati(adesso, (pannello.w, pannello_alto))
                except Exception as exc:  # noqa: BLE001 - la cornice non si ferma per una domanda: resta la chat
                    print(f"[cornice] domanda non disegnata: {exc!r}", file=sys.stderr)
                    risposte.add(carta.domanda["id"])
                    carta.chiude, punti_carta = adesso - 9, None
                strato_carta.mostra(larghezza - disegni.px(20) - carta.w, disegni.px(62), int(255 * entra) if punti_carta else 0, punti_carta)

        if scansione is not None:
            q = (adesso - scansione) / 1.1
            if q >= 1:
                scansione = None
                fascio.nascondi()
            else:
                liscio = q * q * (3 - 2 * q)
                fascio.mostra(0, int(-fascio.h + (altezza + fascio.h) * liscio),
                              int(255 * forza * min(1.0, (1 - q) * 3)), fascio_img if not fascio.visibile else None)
        if clic_t is not None:
            q = (adesso - clic_t) / 0.55
            if q >= 1:
                clic_t = None
                onda.nascondi()
            else:
                onda.mostra(clic_dove[0] - onda.w // 2, clic_dove[1] - onda.h // 2, int(255 * forza),
                            onde[int(q * len(onde))])
        time.sleep(max(0.0, 1 / 50 - (time.perf_counter() - adesso)))


if __name__ == "__main__":
    sys.exit(main())
