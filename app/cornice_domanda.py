"""«Jack ha bisogno di te», sopra lo schermo (24/12/2026). Mentre Jack usa il computer la sua chat e' coperta dalle finestre, e un
permesso o una scelta restavano li' ad aspettare senza che nessuno li vedesse. Adesso la scheda in alto a destra (cornice_scheda.py) si
allunga e diventa la domanda, coi suoi pulsanti: si risponde li', e quella in chat si chiude da sola (e viceversa).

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

from . import cornice, cornice_scheda as cs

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
        return re.sub(r"[^\S\u00a0]+", " ", pulito(valore, massimo, conta)).strip()   # lo spazio che non va a capo resta (in francese, prima di «?»)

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


# Da destra a sinistra, o con le lettere che si legano: disegnate una accanto all'altra sarebbero sbagliate.
_LEGATE = re.compile("[\u0590-\u109f\u1700-\u18af\ufb1d-\ufdff\ufe70-\ufeff]")
AVVISO = (180, 83, 9)      # l'ambra dell'app, piu' scura: sul bianco si deve leggere
MISURE = {"titolo": (13.6, "titolo", 18), "testo": (12.4, "testo", 18), "mono": (10.8, "mono", 15), "nota": (11.4, "testo", 16), "forte": (11.4, "forte", 16),
          "piccolo": (10.8, "testo", 15)}   # grandezza, carattere, altezza della riga


class Carta:
    """Una domanda sulla scheda (cornice_scheda.py): che cosa vuole fare, il testo da approvare, i pulsanti. La scheda si allunga, le
    lascia il posto e, dopo la risposta, torna com'era."""

    def __init__(self, d, domanda: dict, altezza: int, quante: int = 1, adesso: float = 0.0):
        self.d, self.domanda, self.nata, self.quante = d, domanda, adesso, quante
        self.scelta, self.decisa, self.chiude = None, 0.0, 0.0
        self.sopra = self.giu = None
        self.giu_fino = 0.0
        self.finto = False
        self.altezza = altezza
        self.w = d.px(cs.LARGA)
        self._cache: dict = {}
        self._misura()

    def _misura(self) -> None:
        massimo = RIGHE
        self._disponi(massimo)
        while self.h > self.altezza and massimo > 3:  # schermo basso: meno righe, e se cosi' non ci sta tutto si decide dalla chat
            massimo = max(3, massimo - max(1, math.ceil((self.h - self.altezza) / self.d.px(18))))
            self._disponi(massimo)
        if self.h > self.altezza:
            raise ValueError  # troppo piccolo anche cosi': resta la chat

    def _parola(self, quale: str) -> str:
        return self.domanda["parole"].get(quale) or ""

    # ---- la disposizione: si fa una volta

    def _disponi(self, massimo: int) -> None:
        q, px = self.domanda, self.d.px
        bordo, largo = px(16), self.w - 2 * px(16)
        self.pezzi: list[tuple] = []
        self.tasti: list[tuple] = []  # (x, y, w, h, pulsante)
        y = px(18)

        def scrive(testo: str, nome: str, tinta, quante: int, x: int = bordo, dentro: int = largo, sotto: float = 6) -> bool:
            nonlocal y
            if not testo:
                return True
            righe, intere = self._righe(testo, nome, dentro, quante)
            self.pezzi.append(("scritta", x, y, righe, nome, tinta, px(MISURE[nome][2])))
            y += len(righe) * px(MISURE[nome][2]) + px(sotto)
            return intere

        # In una scrittura che qui non si sa disegnare: niente quadratini, si dice solo che c'e' una domanda.
        mono = "mono" if q["mono"] else "testo"
        chiara = self.si_legge(q["titolo"], "titolo") and self.si_legge(q["testo"], mono) and self.si_legge(q["dove"], "piccolo")
        if not chiara:
            q = {**q, "titolo": self._parola("generica"), "testo": "", "dove": "", "perche": "", "avviso": "", "rischio": ""}
        # Il titolo sta fra il segno dell'orbita e il pulsante che ferma, e comincia dove stava scritto cosa stava facendo.
        spazio = px(cs.FERMA[0] - cs.FERMA[2] - 10) - px(cs._SCRITTE) - (px(38) if self.quante > 1 else 0)
        intero = scrive(q["titolo"], "titolo", cs.NERO, 6, px(cs._SCRITTE), spazio, 4) and q["intero"] and chiara
        if not q["ferma"]:
            scrive(self._parola("avanti"), "nota", cs.MUTO, 2, px(cs._SCRITTE), self.w - px(cs._SCRITTE + 16), 4)
        y = max(y + px(4), px(50))   # sotto il pulsante che ferma
        scrive(q["rischio"], "forte", cs.ROSSO, 3)
        intero = scrive(q["avviso"], "forte", AVVISO, 6) and intero
        # Nella spiegazione ci puo' essere un avviso («la risposta va a un altro indirizzo»): anche quella o si legge tutta, o niente si'.
        intero = self.si_legge(q["perche"], "nota") and scrive(q["perche"], "nota", cs.MUTO, 8) and intero
        if q["testo"]:
            y += px(1)
            righe, intere = self._righe(q["testo"], mono, largo - 2 * px(11), massimo)
            intero = intero and intere
            alta = px(MISURE[mono][2])
            alto = len(righe) * alta + 2 * px(9)
            self.pezzi.append(("riquadro", bordo, y, largo, alto))
            self.pezzi.append(("scritta", bordo + px(11), y + px(9), righe, mono, cs.MUTO if q["mono"] else cs.NERO, alta))
            y += alto + px(7)
        intero = scrive(q["dove"], "piccolo", cs.TENUE, 3) and intero
        pulsanti = list(q["pulsanti"])
        if not intero and pulsanti:
            pulsanti = [p for p in pulsanti if p["v"] == "no"]
            if chiara:
                scrive(self._parola("lungo"), "forte", AVVISO, 3)
        if self.finto:  # un clic fatto da un programma, o da chi guida il PC da lontano: non vale, e invece di non fare niente lo si dice
            scrive(self._parola("finto"), "forte", AVVISO, 2)
        self.intero = intero
        y += px(4)
        if any(p["n"] for p in pulsanti):   # una scelta: una riga per opzione, con la sua spiegazione
            for p in pulsanti:
                righe = self._righe(p["n"], "piccolo", largo - px(28), 2)[0] if p["n"] else []
                alto = px(35) + len(righe) * px(15)
                self.tasti.append((bordo, y, largo, alto, {**p, "righe": righe}))
                y += alto + px(7)
        elif pulsanti:   # «No» a sinistra, quello che consente a destra e piu' largo; «Sempre…» sotto, come una scritta
            primo, resto, spazio = pulsanti[0], pulsanti[1:], px(8)
            no = next((p for p in resto if p["v"] == "no"), None)
            stretto = int((largo - spazio) / 2.6)
            if no:
                self.tasti.append((bordo, y, stretto, px(37), no))
            x = bordo + (stretto + spazio if no else 0)
            self.tasti.append((x, y, largo - (x - bordo), px(37), primo))
            y += px(37) + px(4)
            for p in resto:
                if p is not no:
                    self.tasti.append((bordo, y, largo, px(30), {**p, "piano": True}))
                    y += px(30)
        self.h = y + px(10 if self.tasti and not self.tasti[-1][4].get("piano") else 6)

    def _righe(self, testo: str, nome: str, dentro: float, massimo: int) -> tuple[list[str], bool]:
        fuori: list[str] = []
        for riga in testo.split("\n"):
            fuori += self._a_capo(riga, nome, dentro)
        if len(fuori) <= massimo:
            return fuori, True
        fuori = fuori[:massimo]
        while fuori[-1] and self._lungo(fuori[-1] + " …", nome) > dentro:
            fuori[-1] = fuori[-1][:-1]
        fuori[-1] = f"{fuori[-1].rstrip()} …"
        return fuori, False

    def _a_capo(self, testo: str, nome: str, largo: float) -> list[str]:
        """Come va a capo un comando: gli spazi restano, una parola lunghissima si spezza e non perde niente."""
        fuori, riga = [], ""
        for parola in re.findall(r"[^\S\u00a0]+|[\S\u00a0]+", testo):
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

    def _lungo(self, testo: str, nome: str) -> float:
        return self.d.penna.lungo(testo, *MISURE[nome][:2])

    def si_legge(self, testo: str, nome: str) -> bool:
        """Tutte le lettere si disegnano davvero?"""
        return not _LEGATE.search(testo) and all(vero for _, _, _, vero in self.d.penna.pezzi(testo, *MISURE[nome][:2]))

    # ---- i disegni

    def _come(self, i: int) -> str:
        if self.scelta is not None:
            return "scelto" if i == self.scelta else "spento"
        return "giu" if i == self.giu else "sopra" if i == self.sopra else ""

    def _tasto(self, i: int, come: str):
        """come: «» com'e', «sopra» col mouse, «giu» premuto, «scelto», «spento»."""
        if (i, come) not in self._cache:
            _, _, w, h, p = self.tasti[i]
            d, px, stile, opzione, piano, no = self.d, self.d.px, p["stile"], "righe" in p, p.get("piano"), p["v"] == "no"
            pieno = {"primario": cs.BLU, "pericolo": cs.ROSSO}.get(stile)
            fondo, tinta, filo = pieno or cs.BIANCO, cs.BIANCO if pieno else cs.NERO, None if pieno else cs.BLU if stile == "consigliata" else cs.BORDO_FORTE
            if piano:
                fondo, tinta, filo = cs.BIANCO, cs.MUTO, None
            if come == "scelto":
                fondo, tinta, filo = cs.MUTO if no else cs.VERDE, cs.BIANCO, None
            elif come in ("sopra", "giu"):
                fondo = cs.misto(fondo, cs.NERO, (0.14 if pieno else 0.05) * (1.8 if come == "giu" else 1))
                tinta = cs.NERO if piano else tinta
            m = px(1.5) if come == "giu" else 0

            def forma(g, k):
                g.rounded_rectangle((m * k, m * k, (w - m) * k - 1, (h - m) * k - 1), radius=px(10.5) * k, fill=(*fondo, 255),
                                    outline=(*filo, 255) if filo else None, width=round((1.5 if stile == "consigliata" else 1) * d.s * k))
            im, penna = d._liscio(w, h, forma), d.penna
            testo = p["t"] if opzione or come != "scelto" else self._parola("no" if no else "si") if w > px(150) else p["t"]

            def scrivi(cosa: str, x: float, y: float, misura: float, quale: str, colore: tuple, posto: float, ancora: str = "l") -> int:
                while misura > 9.5 and penna.lungo(cosa, misura, quale) > posto:   # prima si rimpicciolisce un po', poi si taglia
                    misura -= 0.5
                s = penna.scritta(penna.corta(cosa, misura, quale, posto), misura, quale, colore)
                im.alpha_composite(s, (int(max(0, x - {"l": 0, "m": s.width / 2 - 1, "r": s.width}[ancora])), int(max(0, y - s.height / 2))))
                return s.width
            if opzione:
                destra = scrivi(self._parola("consigliata"), w - px(12), px(18), 10.4, "forte", cs.BIANCO if come == "scelto" else cs.BLU, px(110), "r") if stile == "consigliata" else 0
                scrivi(testo, px(13), px(18), 12.4, "forte", tinta, w - px(28) - destra)
                for n, r in enumerate(p["righe"]):
                    scrivi(r, px(13), px(34) + n * px(15), 10.8, "testo", cs.BIANCO if come == "scelto" else cs.MUTO, w - px(24))
            else:
                scrivi(testo, w / 2, h / 2, 11.6 if piano else 12.8, "forte", tinta, w - px(16), "m")
            if come == "spento":
                im.putalpha(im.getchannel("A").point(lambda v: v * 3 // 10))
            self._cache[(i, come)] = im
        return self._cache[(i, come)]

    def si_muove(self, adesso: float) -> bool:
        return adesso - self.nata < 1.0 or bool(self.chiude)

    def com_e(self) -> tuple:
        """Cambia quando il disegno, a scheda ferma, va rifatto."""
        return self.domanda["id"], self.giu, self.sopra, self.scelta, self.finto

    def disegna(self, s, im, adesso: float) -> None:
        """La domanda sulla scheda che si allunga: prima il titolo, poi il resto, un pezzo dopo l'altro."""
        t, px = adesso - self.nata, self.d.px
        via = max(0.0, 1 - (adesso - self.chiude) / 0.13) if self.chiude else 1.0   # sparita prima che tornino le scritte della scheda

        def vede(tarda: float) -> float:
            return via if self.chiude or self.scelta is not None else cs.morbido((t - tarda) / 0.26)
        n = 0
        for p in self.pezzi:
            v = vede(0.08 + 0.05 * n)
            giu = (1 - v) * px(7) if not self.chiude else 0
            if p[0] == "riquadro":
                _, x, y, w, h = p
                if ("riquadro", h) not in self._cache:
                    self._cache[("riquadro", h)] = self.d._liscio(w, h, lambda g, k, w=w, h=h: g.rounded_rectangle((0, 0, w * k - 1, h * k - 1), radius=px(11) * k, fill=(*cs.RIQUADRO, 255)))
                s.posa(im, self._cache[("riquadro", h)], x, y + giu, v)
                continue   # il testo che ci sta dentro arriva insieme a lui
            _, x, y, righe, nome, tinta, alta = p
            for i, r in enumerate(righe):
                if r:
                    s.scrivi(im, r, x, y + giu + i * alta + alta / 2, *MISURE[nome][:2], tinta, v)
            n += 1
        if self.quante > 1:
            quante = self._parola("quante").replace("{}", "1", 1).replace("{}", str(self.quante), 1)
            s.scrivi(im, quante, px(cs.FERMA[0] - cs.FERMA[2] - 10), px(27), 10.8, "testo", cs.TENUE, vede(0.1), da_destra=True)
        for i, (x, y, _, _, _) in enumerate(self.tasti):
            v = vede(0.2 + 0.05 * i)
            s.posa(im, self._tasto(i, self._come(i)), x, y + (0 if self.chiude else (1 - v) * px(9)), v)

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
        if not self.finto:
            self.finto = True
            try:
                self._misura()
            except ValueError:  # non c'e' posto per dirlo
                self.finto = False
                self._misura()
            self._cache.clear()

    def finita(self, adesso: float) -> bool:
        """Da guardare a ogni fotogramma: dopo la risposta si richiude da sola. True quando non c'e' piu'."""
        if self.scelta is not None and not self.chiude and adesso - self.decisa > SALUTO:
            self.chiude = adesso
        return bool(self.chiude) and adesso - self.chiude > 0.34

    def quanto(self, adesso: float) -> float:
        """0 = la scheda e' ancora (o di nuovo) chiusa, 1 = aperta. Aprendosi passa appena oltre e torna."""
        if self.chiude:
            return 1 - cs.morbido((adesso - self.chiude) / 0.34)
        x = min(1.0, max(0.0, adesso - self.nata) / 0.5) - 1
        return 1 + 1.9 * x ** 3 + 0.9 * x ** 2

    def scalda(self) -> "Carta":
        """Disegna prima tutto quello che servira': mentre si apre, e quando ci passi sopra, non deve incepparsi niente."""
        for i in range(len(self.tasti)):
            for come in ("", "sopra", "giu", "scelto", "spento"):
                self._tasto(i, come)
        for p in self.pezzi:
            if p[0] == "scritta":
                for r in p[3]:
                    self.d.penna.scritta(r, *MISURE[p[4]][:2], p[5])
        return self
