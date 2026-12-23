"""«Jack ha bisogno di te», sopra lo schermo (24/12/2026). Mentre Jack usa il computer la sua chat e' coperta dalle finestre, e un
permesso o una scelta restavano li' ad aspettare senza che nessuno li vedesse. Adesso il pannello in alto a destra della cornice si
apre e diventa la domanda, coi suoi pulsanti: si risponde li', e la scheda in chat si chiude da sola (e viceversa).

La domanda arriva dal server come ogni altra richiesta al PC, gia' nella lingua dell'app (attese.py -> «schermo_chiede»), e la
risposta torna per la stessa strada. Solo se Jack sta usando lo schermo: se no c'e' gia' la chat.

Quattro regole:
- Vale solo il clic di una mano vera: quelli fatti da un programma, Jack compreso, si ignorano (vedi clic_vero in cornice.py).
- Mai un si' a qualcosa che non si vede tutto: se il testo non ci sta, ha caratteri nascosti o e' in una scrittura che qui non si
  disegna bene, resta solo il «No» e si decide dalla chat.
- Delle chat col PIN si dice solo che c'e' una domanda.
- I clic nel primo mezzo secondo non contano: la scheda puo' comparire proprio mentre stai cliccando li' sotto.
"""
from __future__ import annotations

import json
import math
import os
import re
import socket
import threading
import time
import unicodedata

from . import cornice

_FILE = cornice._CARTELLA / "cornice_domande.json"
_SOPRA = cornice._CARTELLA / "cornice_sopra"      # il mouse dell'utente e' sulla domanda: Jack non glielo riprende
WINDOWS = os.name == "nt"
SUBITO = 0.5       # secondi: vedi la quarta regola
SALUTO = 0.85      # quanto resta «Va bene» prima di richiudersi
RIGHE = 26         # al massimo, del testo da approvare (meno se lo schermo e' basso)
ALLA_VOLTA = 5     # domande aperte insieme su un PC: le altre restano nella chat

_LOCK = threading.Lock()
_DOMANDE: dict[str, dict] = {}
_VIA: dict[str, float] = {}       # chiuse da un'altra parte: id -> quando
_FILO = {"volte": 0}              # quante volte e' caduto il collegamento


def _risposta(id: str):
    return cornice._CARTELLA / f"cornice_risposta_{id}"


def _posa(file, testo: str) -> bool:
    """Scrive un file tutto in una volta. Riprova: l'altro programma puo' starlo leggendo proprio adesso."""
    try:
        nuovo = file.with_suffix(".tmp")
        nuovo.write_text(testo, encoding="utf-8")
        for _ in range(10):
            try:
                os.replace(nuovo, file)
                return True
            except OSError:
                time.sleep(0.02)
    except OSError:
        pass
    return False


# ------------------------------------------------------------------ dalla parte di Jack (agente_pc, un thread per domanda)

def accesa() -> bool:
    """La cornice e' sullo schermo?"""
    prova = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        prova.bind(("127.0.0.1", cornice.PORTA_UNICA))
        return False
    except OSError:
        return True
    finally:
        prova.close()


def _scrivi() -> None:
    _posa(_FILE, json.dumps(list(_DOMANDE.values()), ensure_ascii=False))


def pulita(a: dict) -> dict | None:
    """La domanda arrivata dal server, pronta da disegnare. «intero» e' falso se una cosa da approvare e' stata tagliata, o se in un
    comando c'erano caratteri invisibili (o che girano il verso della scrittura): quello che si legge dev'essere quello che si fa."""
    id, mono, intero = str(a.get("id") or ""), bool(a.get("mono")), True
    if not re.fullmatch(r"[\w-]{4,60}", id):
        return None

    def pulito(valore, massimo: int, conta: bool = False) -> str:
        nonlocal intero
        testo = unicodedata.normalize("NFC", str(valore or "").replace("\r\n", "\n").replace("\t", "    "))
        buono = "".join(c for c in testo if c == "\n" or unicodedata.category(c) not in ("Cc", "Cf", "Co", "Cs"))
        if conta and (len(buono) > massimo or mono and len(buono) != len(testo)):
            intero = False
        return re.sub("[\ufe0e\ufe0f\u20e3]", "", buono)[:massimo].strip("\n")

    def riga(valore, massimo: int, conta: bool = False) -> str:
        return " ".join(pulito(valore, massimo, conta).split())

    parole = a.get("parole") if isinstance(a.get("parole"), dict) else {}
    return {"id": id, "da": time.time(), "mono": mono, "ferma": a.get("ferma") is not False,
            "titolo": riga(a.get("titolo"), 240, True), "testo": pulito(a.get("testo"), 4000, True), "dove": riga(a.get("dove"), 400, True),
            "perche": riga(a.get("perche"), 900, True), "avviso": riga(a.get("avviso"), 400, True), "rischio": riga(a.get("rischio"), 200),
            "pulsanti": [{"v": str(p.get("v"))[:40], "t": riga(p.get("t"), 60), "n": riga(p.get("n"), 160), "stile": str(p.get("stile") or "")}
                         for p in (a.get("pulsanti") or [])[:5] if isinstance(p, dict) and p.get("t")],
            "parole": {str(k): riga(v, 120) for k, v in parole.items()}, "intero": intero}


def chiede(a: dict, limite: float = 620) -> str:
    """Mostra la domanda nella cornice e aspetta. Il valore del pulsante toccato; «» se non si puo' chiedere qui, se ha gia' risposto
    altrove o se nessuno tocca niente."""
    d = pulita(a)
    if not d or not WINDOWS or os.environ.get("JACK_SENZA_CORNICE") or d["id"] in _VIA or len(_DOMANDE) >= ALLA_VOLTA:
        return ""
    if not accesa():
        if not cornice.al_lavoro():
            return ""  # Jack non sta usando lo schermo: c'e' gia' la chat
        cornice.accendi()  # se n'era andata mentre pensava
    id, valori, filo = d["id"], {p["v"] for p in d["pulsanti"]}, _FILO["volte"]
    vista = guardata = riaccesa = time.time()
    _risposta(id).unlink(missing_ok=True)
    with _LOCK:
        _DOMANDE[id] = d
        _scrivi()
    try:
        while time.time() - d["da"] < limite and id not in _VIA and filo == _FILO["volte"]:
            try:
                scelta = _risposta(id).read_text(encoding="utf-8")
            except (OSError, ValueError):
                scelta = ""
            if scelta and scelta in valori:
                return scelta
            if cornice._quando(cornice._FERMA) > d["da"]:  # «Ferma Jack» o Esc: e' un no
                return "no" if "no" in valori else ""
            ora = time.time()
            if ora - guardata > 2:
                guardata = ora
                if accesa():
                    vista = ora
                elif ora - vista > 25 or not cornice.al_lavoro():
                    return ""
                elif ora - vista > 5 and ora - riaccesa > 8:  # stava salutando proprio quando e' arrivata la domanda
                    riaccesa = ora
                    cornice.accendi()
            time.sleep(0.1)
        return ""
    finally:
        with _LOCK:
            _DOMANDE.pop(id, None)
            _scrivi()
        _risposta(id).unlink(missing_ok=True)


def via(id: str) -> None:
    """Ha gia' risposto da un'altra parte, o non serve piu'."""
    ora = time.time()
    for k in [k for k, t in list(_VIA.items()) if ora - t > 900]:
        _VIA.pop(k, None)
    _VIA[str(id or "")] = ora


def via_tutte() -> None:
    """Il collegamento con Jack e' caduto: una risposta data qui non arriverebbe a nessuno. Se torna, le domande ancora aperte le
    rimanda il server (attese.di_nuovo)."""
    _FILO["volte"] += 1


def sotto_il_mouse() -> bool:
    """L'utente ha il mouse sulla domanda: anche se sta fermo a leggere, il cursore e' suo."""
    return time.time() - cornice._quando(_SOPRA) < 0.5


# ------------------------------------------------------------------ dalla parte della cornice

def leggi() -> list[dict]:
    """Le domande aperte, la piu' vecchia per prima."""
    try:
        return [d for d in json.loads(_FILE.read_text(encoding="utf-8")) if time.time() - d["da"] < 640]
    except (OSError, ValueError, TypeError, KeyError):
        return []


def rispondi(id: str, valore: str) -> bool:
    return _posa(_risposta(id), valore)


# Le emoji, una alla volta (il tono della pelle si perde: qui conta capire).
_EMOJI = re.compile("([\U0001f000-\U0001faff\u2600-\u27bf\u2b00-\u2bff\u2300-\u23ff\u25aa-\u25fe])[\U0001f3fb-\U0001f3ff]?")
# Da destra a sinistra, o con le lettere che si legano: disegnate una accanto all'altra sarebbero sbagliate.
_LEGATE = re.compile("[\u0590-\u109f\u1700-\u18af\ufb1d-\ufdff\ufe70-\ufeff]")

BIANCO, GRIGIO, AMBRA, ROSSO, VERDE, BLU = (255, 255, 255), (176, 184, 214), (255, 186, 70), (255, 116, 134), (52, 199, 123), (84, 108, 255)
FONDO, RIQUADRO, TASTO, PERICOLO = (12, 16, 32), (38, 44, 70), (40, 47, 76), (214, 48, 72)


class Carta:
    """Una domanda disegnata: il pannello che si apre, i pulsanti, la risposta, il pannello che si richiude."""

    LARGA = 348

    def __init__(self, d, domanda: dict, altezza: int, quante: int = 1, adesso: float = 0.0):
        self.d, self.domanda, self.nata, self.quante = d, domanda, adesso, quante
        self.scelta, self.decisa, self.chiude = None, 0.0, 0.0
        self.sopra = self.giu = None
        self.giu_fino = 0.0
        self.w = d.px(self.LARGA)
        self.testa = self._parola("testa" if domanda["ferma"] else "avanti")
        self._cache: dict = {}
        self._glifi: dict = {}
        px = d.px
        self.f = {"titolo": d.carattere(px(15) * 2), "testo": d.carattere(px(12.5) * 2, "mono" if domanda["mono"] else "normale"),
                  "piccolo": d.carattere(px(11.5) * 2, "normale")}
        self.emoji = {k: d.carattere(px(v) * 2, "emoji") for k, v in (("titolo", 15), ("testo", 12.5), ("piccolo", 11.5))}
        massimo = RIGHE
        self._disponi(massimo)
        while self.h > altezza and massimo > 3:  # schermo basso: meno righe, e se cosi' non ci sta tutto si decide dalla chat
            massimo = max(3, massimo - max(1, math.ceil((self.h - altezza) / px(17))))
            self._disponi(massimo)
        if self.h > altezza:
            raise ValueError  # troppo piccolo anche cosi': resta la chat
        self._bordo()

    def _parola(self, quale: str) -> str:
        return self.domanda["parole"].get(quale) or ""

    # ---- la disposizione: si fa una volta

    def _disponi(self, massimo: int) -> None:
        q, px = self.domanda, self.d.px
        largo, y = self.w - px(36), px(50)
        self.pezzi: list[tuple] = []
        self.tasti: list[tuple] = []  # (x, y, w, h, pulsante)

        def scrive(testo: str, nome: str, tinta, quante: int, alta: float) -> bool:
            nonlocal y
            if not testo:
                return True
            righe, intere = self._righe(testo, nome, largo, quante)
            self.pezzi.append(("scritta", px(18), y, righe, nome, tinta, px(alta)))
            y += len(righe) * px(alta) + px(6)
            return intere

        # In una scrittura che qui non si sa disegnare: niente quadratini, si dice solo che c'e' una domanda.
        chiara = self.si_legge(q["titolo"], "titolo") and self.si_legge(q["testo"], "testo") and self.si_legge(q["dove"], "piccolo")
        if not chiara:
            q = {**q, "titolo": self._parola("generica"), "testo": "", "dove": "", "perche": "", "avviso": "", "rischio": ""}
        intero = scrive(q["titolo"], "titolo", BIANCO, 5, 20) and q["intero"] and chiara
        if q["testo"]:
            righe, intere = self._righe(q["testo"], "testo", largo - px(22), massimo)
            intero = intero and intere
            alto = len(righe) * px(17) + px(16)
            self.pezzi.append(("riquadro", px(18), y, largo, alto))
            self.pezzi.append(("scritta", px(29), y + px(8), righe, "testo", (232, 236, 255), px(17)))
            y += alto + px(8)
        intero = scrive(q["dove"], "piccolo", GRIGIO, 3, 16) and intero
        # Nella spiegazione ci puo' essere un avviso («la risposta va a un altro indirizzo»): anche quella o si legge tutta, o niente si'.
        intero = self.si_legge(q["perche"], "piccolo") and scrive(q["perche"], "piccolo", GRIGIO, 8, 16) and intero
        intero = scrive(q["avviso"], "piccolo", AMBRA, 5, 16) and intero
        scrive(q["rischio"], "piccolo", ROSSO, 3, 16)
        pulsanti = list(q["pulsanti"])
        if not intero and pulsanti:
            pulsanti = [p for p in pulsanti if p["v"] == "no"]
            if chiara:
                scrive(self._parola("lungo"), "piccolo", AMBRA, 3, 16)
        self.intero = intero
        y += px(5)
        if any(p["n"] for p in pulsanti):   # una scelta: una riga per opzione, con la sua spiegazione
            for p in pulsanti:
                righe = self._righe(p["n"], "piccolo", largo - px(28), 2)[0] if p["n"] else []
                alto = px(33) + len(righe) * px(15)
                self.tasti.append((px(18), y, largo, alto, {**p, "righe": righe}))
                y += alto + px(7)
        elif pulsanti:
            primo, resto, spazio = pulsanti[0], pulsanti[1:], px(8)
            no = next((p for p in resto if p["v"] == "no"), None)
            altri = [p for p in resto if p is not no]
            stretto = int(largo * 0.32)
            if no and not altri:   # «No» accanto a quello che consente
                self.tasti += [(px(18), y, stretto, px(38), no), (px(18) + stretto + spazio, y, largo - stretto - spazio, px(38), primo)]
                y += px(38) + px(7)
            else:
                self.tasti.append((px(18), y, largo, px(38), primo))
                y += px(38) + spazio
                for p in altri:
                    if no:
                        self.tasti.append((px(18), y, stretto, px(34), no))
                    x = px(18) + (stretto + spazio if no else 0)
                    self.tasti.append((x, y, largo - (x - px(18)), px(34), p))
                    y, no = y + px(34) + px(7), None
        self.h = y + px(11)

    def _righe(self, testo: str, nome: str, dentro: float, massimo: int) -> tuple[list[str], bool]:
        fuori: list[str] = []
        for riga in testo.split("\n"):
            fuori += self._a_capo(riga, nome, dentro * 2)
        if len(fuori) <= massimo:
            return fuori, True
        fuori = fuori[:massimo]
        while fuori[-1] and self._lungo(fuori[-1] + " …", nome) > dentro * 2:
            fuori[-1] = fuori[-1][:-1]
        fuori[-1] = f"{fuori[-1].rstrip()} …"
        return fuori, False

    def _a_capo(self, testo: str, nome: str, largo: float) -> list[str]:
        """Come va a capo un comando: gli spazi restano, una parola lunghissima si spezza e non perde niente."""
        fuori, riga = [], ""
        for parola in re.findall(r"\s+|\S+", testo):
            if self._lungo(riga + parola, nome) <= largo:
                riga += parola
                continue
            if riga.strip():
                fuori.append(riga.rstrip())
            riga = parola.lstrip()
            while self._lungo(riga, nome) > largo:
                n = max(1, int(len(riga) * largo / self._lungo(riga, nome)) + 2)
                while n > 1 and self._lungo(riga[:n], nome) > largo:
                    n -= 1
                fuori.append(riga[:n])
                riga = riga[n:]
        return [*fuori, riga]

    # ---- le lettere

    def _ha(self, c: str, font) -> bool:
        """Il carattere ce l'ha davvero, o disegnerebbe un quadratino?"""
        chiave = (id(font), c)
        if chiave not in self._glifi:
            try:
                niente = self._glifi.setdefault((id(font), ""), bytes(font.getmask("\U0010fffe")))
                self._glifi[chiave] = bytes(font.getmask(c)) != niente
            except Exception:  # noqa: BLE001 - nel dubbio no
                self._glifi[chiave] = False
        return self._glifi[chiave]

    def _pezzi(self, testo: str, nome: str) -> list[tuple]:
        """[(testo, carattere, e' a colori)]: le emoji si disegnano col loro carattere."""
        fuori = []
        for i, p in enumerate(_EMOJI.split(testo)):
            if p:
                colori = bool(i % 2) and self._ha(p, self.emoji[nome])
                fuori.append((p, self.emoji[nome] if colori else self.f[nome], colori))
        return fuori

    def si_legge(self, testo: str, nome: str) -> bool:
        """Tutte le lettere si disegnano davvero?"""
        if _LEGATE.search(testo):
            return False
        return all(self._ha(c, font) for p, font, _ in self._pezzi(testo, nome) for c in set(p) if ord(c) > 0x17F and not c.isspace())

    def _lungo(self, testo: str, nome: str) -> float:
        return sum(font.getlength(p) for p, font, _ in self._pezzi(testo, nome))

    def _scrive(self, g, x: float, y: float, testo: str, nome: str, tinta) -> None:
        for p, font, colori in self._pezzi(testo, nome):
            g.text((x, y), p, font=font, fill=(*tinta, 255), anchor="lm", embedded_color=colori)
            x += font.getlength(p)

    def _entra(self, testo: str, misura: float, largo: float, k: int, quale: str = "grassetto"):
        """(testo, carattere) che stanno in quella larghezza: prima si rimpicciolisce un po', poi si taglia."""
        while True:
            font = self.d.carattere(self.d.px(misura) * k, quale)
            if font.getlength(testo) <= largo * k or misura <= 10:
                break
            misura -= 0.5
        while len(testo) > 3 and font.getlength(testo) > largo * k:
            testo = testo[:-2].rstrip("… ") + "…"
        return testo, font

    # ---- i disegni

    def _bordo(self) -> None:
        """Il filo intorno e la cometa che ci corre sopra. Di ogni punto vicino al bordo si calcola una volta quanta strada c'e' dall'inizio
        del giro (0-255): poi spostare la luce e' solo una tabella diversa, e la cometa va sempre alla stessa velocita', angoli compresi."""
        Image, Draw, px, k, w, h = self.d.Image, self.d.ImageDraw, self.d.px, 2, self.w, self.h
        r, fascia, m = px(18), px(10), self.d.ImageChops

        def forma(**come):
            im = Image.new("L", (w * k, h * k), 0)
            Draw.Draw(im).rounded_rectangle((k, k, w * k - k - 1, h * k - k - 1), radius=r * k, **come)
            return im.resize((w, h), Image.LANCZOS)
        self.filo, dentro = forma(outline=255, width=max(2, int(1.9 * self.d.s * k))), forma(fill=255)
        largo = forma(outline=255, width=int(4 * self.d.s * k)).filter(self.d.ImageFilter.GaussianBlur(px(3)))
        self.alone = m.multiply(largo.point(lambda v: min(255, v * 2)), dentro)
        dritto_w, dritto_h, curva = w - 2 * r, h - 2 * r, math.pi * r / 2
        inizi = self._inizi = (0, dritto_w + curva, dritto_w + dritto_h + 2 * curva, 2 * dritto_w + dritto_h + 3 * curva)  # alto, destra, basso, sinistra
        giro = self.giro = 2 * (dritto_w + dritto_h) + 4 * curva
        self.strada = Image.new("L", (w, h), 0)
        punti, vicino = self.strada.load(), Image.new("L", (w, h), 0)  # vicino: dove la strada si sa, il resto della carta non si accende
        for zona in ((r, 0, w - r, fascia), (r, h - fascia, w - r, h), (0, r, fascia, h - r), (w - fascia, r, w, h - r),
                     (0, 0, r, r), (w - r, 0, w, r), (0, h - r, r, h), (w - r, h - r, w, h)):
            vicino.paste(255, zona)
        self.alone = m.multiply(self.alone, vicino)

        def passo(s: float) -> int:
            return int(s / giro * 256) % 256
        for i in range(dritto_w):
            su, giu = passo(i), passo(inizi[2] + i)
            for j in range(fascia):
                punti[r + i, j], punti[w - 1 - r - i, h - 1 - j] = su, giu
        for i in range(dritto_h):
            destra, sinistra = passo(inizi[1] + i), passo(inizi[3] + i)
            for j in range(fascia):
                punti[w - 1 - j, r + i], punti[j, h - 1 - r - i] = destra, sinistra
        for i in range(r):
            for j in range(r):
                a = math.atan2(i + 0.5, r - j - 0.5) / (math.pi / 2) * curva   # quanto dell'angolo e' gia' fatto
                punti[w - r + i, j] = passo(dritto_w + a)
                punti[w - 1 - j, h - r + i] = passo(inizi[1] + dritto_h + a)
                punti[r - 1 - i, h - 1 - j] = passo(inizi[2] + dritto_w + a)
                punti[j, r - 1 - i] = passo(inizi[3] + dritto_h + a)
        # La testa della cometa: un punto quasi bianco col suo alone.
        tonda = Image.radial_gradient("L")
        self.testa_larga = tonda.point(lambda v: int(225 * (1 - v / 255) ** 1.7)).resize((2 * px(9),) * 2, Image.LANCZOS)
        self.testa_viva = tonda.point(lambda v: int(255 * min(1.0, (1 - v / 255) * 1.9))).resize((2 * px(3.4),) * 2, Image.LANCZOS)
        self.sagoma = dentro
        # Le parti che cambiano a ogni fotogramma, quando la carta e' aperta e ferma: il bordo a pezzi, e il segno nell'angolo.
        a, b, c, f = px(46), px(44), px(19), fascia + 2
        self.zone = [(0, 0, a, b), (a, 0, w - c, f), (w - c, 0, w, c), (w - f, c, w, h - c), (w - c, h - c, w, h),
                     (c, h - f, w - c, h), (0, h - c, c, h), (0, b, f, h - c)]
        self.fette = [tuple(im.crop(z) for im in (self.filo, self.alone, self.strada)) for z in self.zone]

    def _dove(self, s: float) -> tuple[float, float]:
        """Il punto del bordo dopo «s» pixel di strada, partendo dall'alto a sinistra."""
        r, w, h = self.d.px(18), self.w, self.h
        curva, filo = math.pi * r / 2, self.d.s
        for n, (inizio, dritto) in enumerate(zip(self._inizi, (w - 2 * r, h - 2 * r) * 2)):
            if s < inizio + dritto + curva or n == 3:
                avanti, angolo = min(s - inizio, dritto), max(0.0, s - inizio - dritto) / curva * math.pi / 2
                x, y = r + avanti + (r - filo) * math.sin(angolo), r - (r - filo) * math.cos(angolo)
                return ((x, y), (w - y, x), (w - x, h - y), (y, h - x))[n]
        return 0.0, 0.0

    def _accendi(self, im, zona: tuple, fette: tuple, t: float, tabelle: tuple, testa: tuple) -> None:
        """Il filo e la cometa su un pezzo della carta."""
        m, tinta = self.d.ImageChops, ROSSO if self.domanda["rischio"] else AMBRA
        filo, alone, strada = fette
        im.paste((*tinta, 255), (0, 0), m.lighter(m.multiply(filo, strada.point(tabelle[0])), m.multiply(alone, strada.point(tabelle[1]))))
        for macchia, colore in ((self.testa_larga, tinta), (self.testa_viva, tuple((c + 510) // 3 for c in tinta))):
            meta = macchia.width // 2
            x, y = int(testa[0]) - meta, int(testa[1]) - meta
            if x < zona[2] and y < zona[3] and x + 2 * meta > zona[0] and y + 2 * meta > zona[1]:
                im.paste((*colore, 255), (x - zona[0], y - zona[1]), m.multiply(macchia, self.sagoma.crop((x, y, x + macchia.width, y + macchia.height))))

    def _cometa(self, t: float) -> tuple[tuple, tuple]:
        """Le tabelle della coda (filo e alone) e dov'e' la testa, in questo istante."""
        fatta = t * self.d.px(300) % self.giro
        qui = fatta / self.giro * 256
        dietro = [(qui - p) % 256 for p in range(256)]
        coda = [max(0.0, 1 - d / 88) ** 1.7 for d in dietro]
        piena = self.d.px(26) / self.giro * 256   # vicino alla testa l'alone della coda lascia il posto al suo, tondo
        return ([int(70 + 185 * v) for v in coda], [int(125 * v * min(1.0, d / piena)) for v, d in zip(coda, dietro)]), self._dove(fatta)

    def _piastra(self, w: int, h: int):
        """Il fondo a ogni misura intermedia: gli angoli si disegnano una volta, il resto si allunga."""
        r = self.d.px(18)
        if "angoli" not in self._cache:
            self._cache["angoli"] = self.d._liscio(3 * r, 3 * r, lambda g, k: g.rounded_rectangle((0, 0, 3 * r * k - 1, 3 * r * k - 1), radius=r * k, fill=(*FONDO, 242)))
        a, im = self._cache["angoli"], self.d.Image.new("RGBA", (w, h), (*FONDO, 242))
        for x, y in ((0, 0), (1, 0), (0, 1), (1, 1)):
            im.paste(a.crop((x * 2 * r, y * 2 * r, x * 2 * r + r, y * 2 * r + r)), (x * (w - r), y * (h - r)))
        return im

    def _contenuto(self):
        """Scritte e riquadri, senza i pulsanti: una volta sola."""
        if "contenuto" not in self._cache:
            px, k = self.d.px, 2
            im = self.d.Image.new("RGBA", (self.w * k, self.h * k), (0, 0, 0, 0))
            g = self.d.ImageDraw.Draw(im)
            quante = self._parola("quante").replace("{}", "1", 1).replace("{}", str(self.quante), 1) if self.quante > 1 else ""
            testo, font = self._entra(self.testa, 12.5, self.w - px(50) - px(18) - (px(52) if quante else 0), k)
            g.text((px(50) * k, px(26) * k), testo, font=font, fill=(*AMBRA, 255), anchor="lm")
            if quante:
                g.text(((self.w - px(18)) * k, px(26) * k), quante, font=self.f["piccolo"], fill=(*GRIGIO, 255), anchor="rm")
            for p in self.pezzi:
                if p[0] == "riquadro":
                    _, x, y, w, h = p
                    g.rounded_rectangle((x * k, y * k, (x + w) * k, (y + h) * k), radius=px(10) * k, fill=(*RIQUADRO, 255))
                else:
                    _, x, y, righe, nome, tinta, alta = p
                    for n, r in enumerate(righe):
                        self._scrive(g, x * k, (y + n * alta + alta / 2) * k, r, nome, tinta)
            self._cache["contenuto"] = im.resize((self.w, self.h), self.d.Image.LANCZOS)
        return self._cache["contenuto"]

    def _come(self, i: int) -> str:
        if self.scelta is not None:
            return "scelto" if i == self.scelta else "spento"
        return "giu" if i == self.giu else "sopra" if i == self.sopra else ""

    def _tasto(self, i: int, come: str):
        """come: «» com'e', «sopra» col mouse, «giu» premuto, «scelto», «spento»."""
        if (i, come) not in self._cache:
            _, _, w, h, p = self.tasti[i]
            px, stile, opzione, no = self.d.px, p["stile"], "righe" in p, p["v"] == "no"
            fondo = {"primario": BLU, "pericolo": PERICOLO}.get(stile, TASTO)
            if come == "scelto":
                fondo = (74, 82, 112) if no else VERDE
            elif come == "sopra":
                fondo = tuple(min(255, c + 24) for c in fondo)
            elif come == "giu":
                fondo = tuple(int(c * 0.8) for c in fondo)
            testo = p["t"] if opzione or come != "scelto" else self._parola("no" if no else "si") if w > px(200) else p["t"]
            piccola = GRIGIO if come != "scelto" else BIANCO

            def forma(g, k):
                m = px(1.5) * k if come == "giu" else k
                g.rounded_rectangle((m, m, w * k - m - 1, h * k - m - 1), radius=px(11) * k, fill=(*fondo, 255), width=k,
                                    outline=(*(min(255, c + 46) for c in fondo), 255) if opzione or stile not in ("primario", "pericolo") else None)
                if not opzione:
                    scritta, font = self._entra(testo, 13, w - px(16), k)
                    g.text((w * k / 2, h * k / 2), scritta, font=font, fill=(*BIANCO, 255), anchor="mm")
                    return
                destra = 0
                if stile == "consigliata":
                    scritta, font = self._entra(self._parola("consigliata"), 10.5, px(110), k)
                    destra = font.getlength(scritta) / k + px(10)
                    g.text(((w - px(13)) * k, px(17) * k), scritta, font=font, fill=(*(BIANCO if come == "scelto" else AMBRA), 255), anchor="rm")
                scritta, font = self._entra(testo, 13, w - px(28) - destra, k)
                g.text((px(14) * k, px(17) * k), scritta, font=font, fill=(*BIANCO, 255), anchor="lm")
                font = self.d.carattere(px(11.5) * k, "normale")
                for n, r in enumerate(p["righe"]):
                    g.text((px(14) * k, (px(34) + n * px(15)) * k), r, font=font, fill=(*piccola, 255), anchor="lm")
            im = self.d._liscio(w, h, forma)
            if come == "spento":
                im.putalpha(im.getchannel("A").point(lambda v: v * 3 // 10))
            self._cache[(i, come)] = im
        return self._cache[(i, come)]

    def _segno(self, t: float):
        """Lo stesso segno dell'elenco delle chat (stato-chat.css): l'orbita in piedi e il pianeta che bussa due volte."""
        i = int(t * 20) % 52
        if ("segno", i) not in self._cache:
            px, lato, q = self.d.px, self.d.px(34), i / 52
            colpo = max(math.exp(-((q - 0.07) / 0.035) ** 2), 0.8 * math.exp(-((q - 0.21) / 0.035) ** 2))
            onda = min(1.0, max(0.0, (q - 0.05) / 0.4))

            def pianeta(g, k):
                c, r = lato * k / 2, px(6 + 10 * onda) * k
                if 0 < onda < 1:
                    g.ellipse((c - r, c - r, c + r, c + r), outline=(*AMBRA, int(210 * (1 - onda))), width=max(1, int(1.6 * self.d.s * k)))
                r = px(4.4 + 1.5 * colpo) * k
                g.ellipse((c - r, c - r, c + r, c + r), fill=(*AMBRA, 255))

            def orbita(g, k):
                c, a, b = lato * k / 2, px(12) * k, px(4.8) * k
                g.ellipse((c - a, c - b, c + a, c + b), outline=(*AMBRA, 215), width=max(1, int(1.7 * self.d.s * k)))
            im = self.d._liscio(lato, lato, pianeta)
            im.alpha_composite(self.d._liscio(lato, lato, orbita).rotate(76, self.d.Image.BICUBIC))
            self._cache[("segno", i)] = im
        return self._cache[("segno", i)]

    # ---- quello che succede

    def tasto_a(self, x: float, y: float) -> int | None:
        return next((i for i, (a, b, w, h, _) in enumerate(self.tasti) if a <= x < a + w and b <= y < b + h), None)

    def premuto(self, x: float, y: float, giu: bool, adesso: float) -> str | None:
        """Un clic vero: vale se comincia e finisce sullo stesso pulsante. Il valore scelto, o None."""
        i = self.tasto_a(x, y) if self.scelta is None and not self.chiude and adesso - self.nata > SUBITO else None
        self.giu_fino = 0.0
        if giu:
            self.giu = i
            return None
        era, self.giu = self.giu, None
        if i is None or i != era:
            return None
        self.scelta, self.decisa = i, adesso
        return self.tasti[i][4]["v"]

    def lasciato(self, adesso: float) -> None:
        """Il pulsante del mouse non e' piu' premuto. Il clic di Windows puo' arrivare un attimo dopo: si aspetta un momento."""
        if self.giu is not None:
            self.giu_fino = self.giu_fino or adesso + 0.3
            if adesso > self.giu_fino:
                self.giu, self.giu_fino = None, 0.0

    def clic_finto(self) -> None:
        """L'ha fatto un programma (o chi guida il PC da lontano): non vale, e invece di non fare niente lo si dice."""
        if self.testa != self._parola("finto"):
            self.testa = self._parola("finto")
            for k in ("contenuto", "pronta"):
                self._cache.pop(k, None)

    def finita(self, adesso: float) -> bool:
        """Da guardare a ogni fotogramma: dopo la risposta si richiude da sola. True quando non c'e' piu'."""
        if self.scelta is not None and not self.chiude and adesso - self.decisa > SALUTO:
            self.chiude = adesso
        return bool(self.chiude) and adesso - self.chiude > 0.34

    def quanto(self, adesso: float) -> float:
        """0 = e' ancora (o di nuovo) il pannello dei passaggi, 1 = aperta. Aprendosi passa appena oltre e torna."""
        if self.chiude:
            return 1 - cornice._morbido((adesso - self.chiude) / 0.34)
        x = min(1.0, (adesso - self.nata) / 0.52) - 1
        return 1 + 2.1 * x ** 3 + 1.1 * x ** 2

    # ---- fotogramma per fotogramma

    def scalda(self, dentro: tuple[int, int]) -> "Carta":
        """Disegna prima tutto quello che servira': mentre si apre, e quando ci passi sopra, non deve incepparsi niente."""
        for i in range(len(self.tasti)):
            for come in ("", "sopra", "giu", "scelto", "spento"):
                self._tasto(i, come)
        for i in range(52):
            self._segno((i + 0.5) / 20)
        self.quadro(self.nata + 0.4, dentro)
        self.dati(self.nata + 1.1, dentro)
        return self

    def dati(self, adesso: float, dentro: tuple[int, int]) -> bytes:
        """I punti per la finestra, come li vuole Windows. Aperta e ferma si rifanno solo il bordo e il segno: costa quasi niente."""
        t = adesso - self.nata
        if self.chiude or self.scelta is not None or t <= 1.0:
            return self.d.pronta(self.quadro(adesso, dentro)).tobytes()
        come = (self.giu, self.sopra)
        if self._cache.get("pronta", (None,))[0] != come:
            fondo = self._ferma()
            self._cache["pronta"] = (come, self.d.pronta(fondo), [fondo.crop(z) for z in self.zone])
        _, intera, fondi = self._cache["pronta"]
        tabelle, testa = self._cometa(t)
        for n, (zona, fette, fondo) in enumerate(zip(self.zone, self.fette, fondi)):
            im = fondo.copy()
            if n == 0:
                im.alpha_composite(self._segno(t), (self.d.px(11), self.d.px(9)))
            self._accendi(im, zona, fette, t, tabelle, testa)
            intera.paste(self.d.pronta(im), zona[:2])
        return intera.tobytes()

    def _ferma(self):
        """La carta aperta, senza le parti che si muovono."""
        fondo = self._piastra(self.w, self.h)
        fondo.alpha_composite(self._contenuto())
        for i, (x, y, _, _, _) in enumerate(self.tasti):
            fondo.alpha_composite(self._tasto(i, self._come(i)), (x, y))
        return fondo

    def quadro(self, adesso: float, dentro: tuple[int, int]):
        """L'immagine di adesso, larga e alta come la carta, col pannello che cresce dall'angolo in alto a destra.
        dentro: larghezza e altezza del pannello dei passaggi, da cui nasce."""
        Image, px, q, t = self.d.Image, self.d.px, self.quanto(adesso), adesso - self.nata
        if not self.chiude and t > 1.0:
            im = self._ferma()
            im.alpha_composite(self._segno(t), (px(11), px(9)))
            return self._col_filo(im, t)
        w = min(self.w, max(px(40), int(dentro[0] + (self.w - dentro[0]) * q)))
        h = min(self.h, max(px(44), int(dentro[1] + (self.h - dentro[1]) * q)))
        im = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        im.paste(self._piastra(w, h), (self.w - w, 0))
        vede = max(0.0, min(1.0, (q - 0.55) / 0.4))
        if vede > 0:
            sopra = self._contenuto().copy()
            sopra.alpha_composite(self._segno(t), (px(11), px(9)))
            for i, (x, y, _, _, _) in enumerate(self.tasti):
                # Entrano uno dopo l'altro, salendo appena.
                tarda = 1.0 if self.scelta is not None or self.chiude else cornice._morbido((t - 0.26 - 0.06 * i) / 0.3)
                pezzo = self._tasto(i, self._come(i))
                if tarda < 1:
                    pezzo = pezzo.copy()
                    pezzo.putalpha(pezzo.getchannel("A").point(lambda v, a=tarda: int(v * a)))
                sopra.alpha_composite(pezzo, (x, min(self.h - pezzo.height, y + int((1 - tarda) * px(10)))))
            if vede < 1:
                sopra.putalpha(sopra.getchannel("A").point(lambda v, a=vede: int(v * a)))
            if (w, h) != (self.w, self.h):  # mentre si apre non esce dal fondo
                taglio = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
                taglio.paste(sopra.crop((self.w - w, 0, self.w, h)), (self.w - w, 0))
                sopra = taglio
            im.alpha_composite(sopra)
        return self._col_filo(im, t) if (w, h) == (self.w, self.h) else im

    def _col_filo(self, im, t: float):
        if self.scelta is not None:  # risposto: il giro si e' chiuso, il filo e' tutto acceso
            tinta = GRIGIO if self.tasti[self.scelta][4]["v"] == "no" else VERDE
            im.paste((*tinta, 255), (0, 0), self.d.ImageChops.lighter(self.filo, self.alone.point(lambda v: v // 3)))
        else:
            self._accendi(im, (0, 0, self.w, self.h), (self.filo, self.alone, self.strada), t, *self._cometa(t))
        return im
