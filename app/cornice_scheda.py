"""La scheda in alto a destra mentre Jack usa il computer (24/12/2026: «si può migliorare?», «sì, rifalla»). Una sola, chiara come
l'app: cosa sta facendo, dove, a che punto e', e il pulsante per fermarlo. Se gli serve qualcosa si apre e diventa la domanda
(cornice_domanda.py). Prima c'erano insieme una scritta in alto, un pannello, una nuvoletta accanto al cursore e un pulsantone in basso.

Qui c'e' come si disegna: i caratteri dell'app, il segno dell'orbita (lo stesso dell'elenco delle chat), i passaggi. Che cosa succede lo
decide cornice.main. Le misure sono in pixel con lo schermo al 100%.
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

# I colori dell'app, tema chiaro (static/stile-base.css).
BIANCO, NERO, MUTO, TENUE = (255, 255, 255), (18, 21, 29), (93, 101, 119), (128, 136, 154)   # quelli delle pagine di Jack (stile-base.css)
BORDO, BORDO_FORTE, RIQUADRO = (225, 230, 240), (203, 210, 225), (241, 244, 250)
BLU, AMBRA, ROSSO, VERDE = (37, 99, 235), (217, 119, 6), (217, 45, 32), (21, 128, 61)

K = 3  # si disegna tre volte piu' grande e poi si rimpicciolisce: niente scalini, e le lettere stanno alla distanza giusta
# Le emoji, una alla volta (il tono della pelle si perde: qui conta capire).
EMOJI = re.compile("([\U0001f000-\U0001faff\u2600-\u27bf\u2b00-\u2bff\u2300-\u23ff\u25aa-\u25fe])[\U0001f3fb-\U0001f3ff]?")
_INTER = ("latin", "latin-ext", "vietnamese", "greek", "greek-ext", "cyrillic", "cyrillic-ext")  # il carattere dell'app, un file per gruppo di lettere
_PESI = {"titolo": 620, "forte": 600, "testo": 430, "mono": 430}
_DI_WINDOWS = {"titolo": ("seguisb.ttf", "arialbd.ttf"), "forte": ("seguisb.ttf", "arialbd.ttf"), "testo": ("segoeui.ttf", "arial.ttf"),
               "mono": ("consola.ttf", "cour.ttf"), "emoji": ("seguiemj.ttf",)}


def morbido(q: float) -> float:
    q = max(0.0, min(1.0, q))
    return 1 - (1 - q) ** 3


def misto(a: tuple, b: tuple, q: float) -> tuple:
    """Da «a» a «b»: q=0 e' a, q=1 e' b."""
    return tuple(round(x + (y - x) * max(0.0, min(1.0, q))) for x, y in zip(a, b))


def _cartella_font() -> Path:
    if getattr(sys, "frozen", False):  # dentro Jack.exe
        return Path(getattr(sys, "_MEIPASS", ".")) / "font"
    return Path(__file__).resolve().parent.parent / "static" / "font"


def caratteri_a_posto() -> None:
    """Si aprono tutti? Se no, un errore (Jack.exe --prova, prima di pubblicarlo)."""
    from PIL import ImageFont
    for nome in _INTER:
        ImageFont.truetype(str(_cartella_font() / f"inter-{nome}.woff2"), 14).set_variation_by_axes([_PESI["titolo"]])


class Penna:
    """Scrive come l'app. Le lettere che Inter non ha si prendono dai caratteri di Windows, le emoji dal loro."""

    def __init__(self, d):
        self.d = d
        self._font: dict = {}     # (quale, quanti provati, grandezza) -> il carattere
        self._ha: dict = {}
        self._pronte: dict = {}   # le scritte gia' disegnate
        self._corte: dict = {}

    def _caratteri(self, quale: str, n: int, misura: float):
        """L'n-esimo carattere da provare; None quando sono finiti. Si aprono solo quando servono."""
        grande = max(1, round(misura * self.d.s * K))
        chiave = (quale, n, grande)
        if chiave not in self._font:
            f, suoi, inter = None, _DI_WINDOWS[quale], _INTER if quale in _PESI else ()
            try:
                nome = (*suoi, *inter)[n] if quale == "mono" else (*inter, *suoi)[n]   # un comando a spazi uguali, se il PC ha quei caratteri
                if nome in inter:
                    f = self.d.ImageFont.truetype(str(_cartella_font() / f"inter-{nome}.woff2"), grande)
                    f.set_variation_by_axes([_PESI[quale]])
                else:
                    f = self.d.ImageFont.truetype(nome, grande)
            except (OSError, ValueError, NotImplementedError):
                f = False  # questo non c'e': si prova il prossimo
            except IndexError:
                f = None
            self._font[chiave] = f
        return self._font[chiave]

    def _ce_l_ha(self, c: str, quale: str, n: int, font) -> bool:
        """Ha davvero quella lettera, o disegnerebbe un quadratino?"""
        chiave = (c, quale, n)
        if chiave not in self._ha:
            try:
                niente = self._ha.setdefault(("", quale, n, id(font)), bytes(font.getmask("\U0010fffe")))
                self._ha[chiave] = bytes(font.getmask(c)) != niente
            except Exception:  # noqa: BLE001 - nel dubbio no
                self._ha[chiave] = False
        return self._ha[chiave]

    def _chi(self, c: str, quale: str, misura: float):
        """(il carattere con cui si scrive quella lettera, ce l'ha davvero?)"""
        n, primo = 0, None
        while (f := self._caratteri(quale, n, misura)) is not None:
            if f:
                primo = primo or f
                if ord(c) < 0x100 or c.isspace() or self._ce_l_ha(c, quale, n, f):
                    return f, True
            n += 1
        return primo or self.d.ImageFont.load_default(), False

    def pezzi(self, testo: str, misura: float, quale: str) -> list[tuple]:
        """[(scritta, carattere, a colori, si disegna davvero)]."""
        fuori: list[tuple] = []
        for i, p in enumerate(EMOJI.split(testo)):
            if i % 2 and self._chi(p, "emoji", misura)[1]:
                fuori.append((p, self._chi(p, "emoji", misura)[0], True, True))
                continue
            for c in p:
                f, vero = self._chi(c, quale, misura)
                if fuori and fuori[-1][1] is f and not fuori[-1][2] and fuori[-1][3] == vero:
                    fuori[-1] = (fuori[-1][0] + c, f, False, vero)
                else:
                    fuori.append((c, f, False, vero))
        return fuori

    def lungo(self, testo: str, misura: float, quale: str) -> float:
        """Quanto e' larga, in pixel dello schermo."""
        return sum(f.getlength(p) for p, f, _, _ in self.pezzi(testo, misura, quale)) / K

    def corta(self, testo: str, misura: float, quale: str, largo: float) -> str:
        """La scritta su una riga sola: se non ci sta finisce coi puntini."""
        chiave = (testo, misura, quale, largo)
        corta = self._corte.get(chiave)
        if corta is None:
            meno, piu = (len(testo),) * 2 if self.lungo(testo, misura, quale) <= largo else (0, len(testo) - 1)
            while meno < piu:   # si dimezza: una frase lunga non si misura cento volte
                meta = (meno + piu + 1) // 2
                meno, piu = (meta, piu) if self.lungo(testo[:meta].rstrip() + "…", misura, quale) <= largo else (meno, meta - 1)
            corta = testo if meno == len(testo) else testo[:meno].rstrip(" ,.:;«") + "…"
            if len(self._corte) > 200:
                self._corte.clear()
            self._corte[chiave] = corta
        return corta

    def due_righe(self, testo: str, misura: float, quale: str, prima: float, dopo: float) -> list[str]:
        """La frase su una riga se ci sta, se no su due (larghe prima e dopo)."""
        if self.lungo(testo, misura, quale) <= prima:
            return [testo]
        parole, n = testo.split(" "), 0
        while n < len(parole) - 1 and self.lungo(" ".join(parole[:n + 1]), misura, quale) <= prima:
            n += 1
        if not n:   # una parola sola, lunghissima: un indirizzo, un file
            return [self.corta(testo, misura, quale, prima)]
        return [" ".join(parole[:n]), self.corta(" ".join(parole[n:]), misura, quale, dopo)]

    def scritta(self, testo: str, misura: float, quale: str, tinta: tuple, cifre_ferme: bool = False):
        """La scritta gia' disegnata, col fondo trasparente. cifre_ferme: ogni cifra occupa lo stesso posto (un orologio non balla)."""
        chiave = (testo, misura, quale, tinta)
        pronta = self._pronte.get(chiave)
        if pronta is None:
            pezzi, cella = self.pezzi(testo, misura, quale), 0.0
            if cifre_ferme:
                cella = self._chi("0", quale, misura)[0].getlength("0")
                pezzi = [(c, f, a, b) for p, f, a, b in pezzi for c in p]
            passi = [cella if cifre_ferme and p.isdigit() else f.getlength(p) for p, f, _, _ in pezzi]
            alto = self.d.px(misura * 1.7)
            im = self.d.Image.new("RGBA", ((int(sum(passi) / K) + 3) * K, alto * K), (*tinta, 0))
            g, x, base = self.d.ImageDraw.Draw(im), 0.0, alto * K / 2 + misura * self.d.s * K * 0.36
            for (p, f, colori, _), passo in zip(pezzi, passi):
                dentro = (passo - f.getlength(p)) / 2
                g.text((x + dentro, base), p, font=f, fill=(*tinta, 255), anchor="ls", embedded_color=colori)
                x += passo
            pronta = im.resize((im.width // K, alto), self.d.Image.LANCZOS)
            if len(self._pronte) > 200:
                self._pronte.clear()
            self._pronte[chiave] = pronta
        return pronta


# Il segno accanto alla frase, lo stesso dell'elenco delle chat (static/stato-chat.js): al lavoro una cometa gira attorno al pianeta; se
# Jack ha bisogno di te l'orbita si alza in piedi e il pianeta bussa; finito, il pianeta e' cresciuto e l'orbita e' il suo anello.
SEGNI = {
    "lavora": {"gira": -24.0, "nucleo": 2.7, "tinta": BLU, "orbita": 0.42, "cometa": 1.0, "bussa": 0.0},
    "serve": {"gira": -76.0, "nucleo": 3.5, "tinta": AMBRA, "orbita": 0.8, "cometa": 0.0, "bussa": 1.0},
    "finita": {"gira": -24.0, "nucleo": 4.4, "tinta": BLU, "orbita": 0.9, "cometa": 0.0, "bussa": 0.0},
    "fermo": {"gira": -24.0, "nucleo": 3.3, "tinta": ROSSO, "orbita": 0.4, "cometa": 0.0, "bussa": 0.0},
    "tuo": {"gira": -24.0, "nucleo": 2.7, "tinta": TENUE, "orbita": 0.35, "cometa": 0.0, "bussa": 0.0},
}
GIRI = {"lavora": 1.9, "serve": 2.6}   # secondi: il giro della cometa, e ogni quanto il pianeta bussa
LARGA, ALTA = 320, 88         # la scheda chiusa
MARGINE = 32                  # intorno, per l'ombra
FERMA = (293, 27, 13.5)       # il pulsante che ferma: centro e raggio
_SEGNO = (25, 27, 17)         # il posto dell'orbita: centro e meta' lato
_SCRITTE = 46                 # da dove partono le scritte
_RIGA = 21                    # una riga nell'elenco dei passaggi


def colpo(t: float) -> float:
    """Due colpetti ogni poco, come chi bussa: 0-1. Li fanno insieme il pianeta e l'alone della scheda."""
    q = (t % GIRI["serve"]) / GIRI["serve"]
    return max(math.exp(-((q - 0.07) / 0.035) ** 2), 0.8 * math.exp(-((q - 0.21) / 0.035) ** 2))


def scivola(ora: dict, voluti: dict, avanti: float) -> None:
    """Porta ogni valore (numero o colore) verso quello voluto; quando e' arrivato e' proprio lui."""
    for nome, voluto in voluti.items():
        era = ora[nome]
        if isinstance(voluto, tuple):
            ora[nome] = voluto if max(abs(a - b) for a, b in zip(era, voluto)) < 9 else misto(era, voluto, avanti)
        else:
            ora[nome] = voluto if abs(era - voluto) < 0.02 else era + (voluto - era) * avanti


def racconta(passi: list, ora: float, durata: float, dice, *, pausa: float = 0.0, remoto: bool = False, uscita: str = "", davanti: str = "",
             fatti: list | None = None, su_ferma: bool = False, elenco: bool = False, chiede: bool = False, lavora: bool = False) -> dict:
    """Che cosa c'e' scritto sulla scheda. passi: il diario di Jack, [quando, frase, stato, dove]; dice(frase, *valori): la frase nella
    lingua di chi la legge; davanti: il programma che si vede; remoto: lo schermo si vede dal telefono; lavora: una chat lo sta usando, anche
    se adesso pensa; uscita: «fatto», «fermato», «diretta» (ha smesso di guardare il telefono) o «»."""
    passi = [p for p, dopo in zip(passi, [*passi[1:], None]) if p[2] != 3 or not dopo or dopo[2] != 3]   # di piu' pensieri di fila, l'ultimo
    fatti = [p[2] for p in passi if p[2] != 3] if fatti is None else fatti
    tempo = f"{int(durata) // 60}:{int(durata) % 60:02d}"
    azioni, detti = [p for p in passi if p[2] != 3], [p for p in passi if p[2] == 3 and ora - p[0] < 90]
    detto, ultima = (detti[-1] if detti else None), (azioni[-1] if azioni else None)
    c = {"tempo": tempo, "segno": "serve" if chiede else "lavora", "pulsante": "ferma", "fatti": fatti, "meta": None, "elenco": elenco, "su_ferma": su_ferma,
         "una_riga": False, "vivo": True, "passi": []}
    if uscita == "fermato":
        return {**c, "titolo": dice("Fermato"), "sotto": dice("Non tocco più niente"), "segno": "fermo", "pulsante": "", "tempo": "",
                "fatti": [2 if s == 0 else s for s in fatti]}
    if uscita in ("fatto", "diretta"):
        quanti = len(fatti)
        sotto = dice("Lo schermo non si vede più") if uscita == "diretta" else dice("{} passaggi in {}", quanti, tempo) if quanti > 1 else dice("Ci ho messo {}", tempo)
        return {**c, "titolo": dice("Diretta finita" if uscita == "diretta" else "Fatto"), "sotto": sotto, "segno": "finita", "pulsante": "fatto", "tempo": "",
                "fatti": [1 if s == 0 else s for s in fatti]}
    if remoto and not lavora and (not ultima or ora - max(ultima[0], detto[0] if detto else 0) > 30):   # guarda soltanto: Jack non sta facendo niente
        c.update(titolo=dice("Schermo in diretta"), sotto=dice("Si vede sul tuo telefono"), una_riga=True, vivo=False)
    elif pausa > 0:   # il conto alla rovescia: solo quando Jack aspetta davvero che tu lasci il mouse
        c.update(titolo=dice("Il mouse è tuo"), sotto=dice("Riparto tra {} s", math.ceil(pausa)), segno="tuo", una_riga=True)
    else:
        # Quello che sta facendo; se ha finito da un po' o ha appena detto qualcosa, sta pensando. Sotto, il sito, quello che ha detto o il programma.
        al_lavoro = ultima and (ultima[2] == 0 or ora - ultima[0] < 3.5) and not (detto and ultima[2] and detto[0] > ultima[0])
        dove = ultima[3] if al_lavoro and len(ultima) > 3 else ""
        titolo = ultima[1] if al_lavoro else dice("Sto pensando")
        c["passi"] = [(p[1] + (f" · {p[3]}" if len(p) > 3 and p[3] else ""), p[2]) for p in passi if not (al_lavoro and p is ultima)][-6:]
        davanti = "" if davanti.lower() in titolo.lower() else davanti   # «Apro Paint», e sotto di nuovo «Paint»
        c.update(titolo=titolo, sotto=dove or (detto[1] if detto else "") or davanti or dice("Jack sta usando il tuo PC"))
        if al_lavoro and detto and (cento := re.search(r"\b(\d{1,3})%", detto[1])):   # un disegno: a che punto e' lo sa davvero
            c.update(meta=min(100, int(cento[1])) / 100, sotto=re.sub(r"[:,]?\s*\d{1,3}%", "", detto[1]))   # la percentuale c'e' gia' nella barra
        if remoto:   # Jack lavora e intanto lo schermo si vede dal telefono: chi e' davanti al PC lo deve sapere
            c.update(sotto=dice("Si vede sul tuo telefono"), una_riga=True)
        if durata < 4:
            c.update(sotto=dice("Per fermare Jack premi Esc"), una_riga=True)
    if su_ferma:
        c.update(sotto=dice("Ferma Jack · anche con Esc"), una_riga=True)
    return c


class Cambio:
    """Una cosa scritta che cambia: quella vecchia sale e svanisce, la nuova arriva da sotto."""

    def __init__(self, primo=""):
        self.ora, self.prima, self.quando = primo, "", -9.0

    def dice(self, cosa, adesso: float) -> None:
        if cosa != self.ora:
            self.prima, self.ora, self.quando = self.ora, cosa, adesso

    def adesso(self, t: float) -> list[tuple]:
        """[(cosa, quanto si vede, quanto e' spostata in giu')]."""
        q = morbido((t - self.quando) / 0.26)
        return ([(self.prima, 1 - q * 1.6, -5 * q)] if q < 0.62 and self.prima else []) + ([(self.ora, q, 6 * (1 - q))] if self.ora else [])


class Scheda:
    """Il disegno della scheda. «cosa» c'e' scritto lo dice racconta(). Quasi sempre si muovono solo l'orbita e un trattino: tutto il resto
    si tiene pronto, e un fotogramma costa quasi niente."""

    def __init__(self, d, massima: int = 0):
        """massima: quanto puo' essere alta al massimo (lo schermo)."""
        self.d, self.penna = d, d.penna
        self.w, self.alta, self.massima = d.px(LARGA), d.px(ALTA), massima or d.h
        self.titolo, self.sotto, self.pulsante = Cambio(), Cambio(), Cambio("ferma")
        self.par, self.mosse = {**SEGNI["lavora"]}, {"caldo": 0.0, "aperto": 0.0}
        self.ultimo = None
        self._cache: dict = {}
        self._base: tuple = (None, None)
        self.h = self.alta

    # ---- le parti

    def _piastra(self, h: int):
        """Il fondo bianco col suo filo, e la sagoma con gli angoli tondi: gli angoli si disegnano una volta, il resto si allunga."""
        if self._cache.get("piastra", (0,))[0] == h:
            return self._cache["piastra"][1].copy(), self._cache["piastra"][2]
        d, Image, r = self.d, self.d.Image, self.d.px(16)
        if "angoli" not in self._cache:
            def forma(g, k):
                g.rounded_rectangle((0, 0, self.w * k - 1, 2 * (r + 2) * k - 1), radius=r * k, fill=(*BIANCO, 255), outline=(*BORDO, 255), width=max(k, d.px(1) * k))
            self._cache["angoli"] = d._liscio(self.w, 2 * (r + 2), forma)
        a = self._cache["angoli"]
        intera = Image.new("RGBA", (self.w, h))
        intera.paste(a.crop((0, r, self.w, r + 1)).resize((self.w, h)), (0, 0))
        intera.paste(a.crop((0, 0, self.w, r)), (0, 0))
        intera.paste(a.crop((0, r + 4, self.w, 2 * r + 4)), (0, h - r))
        fondo = Image.new("RGB", (self.w, h), BIANCO)
        fondo.paste(intera, (0, 0), intera)
        self._cache["piastra"] = (h, fondo, intera.getchannel("A"))
        return fondo.copy(), self._cache["piastra"][2]

    def ombra(self, h: int, tinta: tuple = (12, 18, 34), forza: float = 0.3, giu: float = 7, sfuma: float = 9) -> bytes:
        """L'ombra per una scheda alta h (o l'alone d'ambra quando bussa), gia' pronta per Windows. Una finestrella a parte: i clic la attraversano."""
        d, m, r = self.d, self.d.px(MARGINE), self.d.px(16)
        lato, chiave = m + r + d.px(24), ("ombra", tinta)
        if chiave not in self._cache:
            base = d.Image.new("L", (self.w + 2 * m, 2 * lato + 2), 0)
            d.ImageDraw.Draw(base).rounded_rectangle((m, m + d.px(giu), m + self.w - 1, 2 * lato + 1 - m + d.px(giu)), radius=r, fill=int(255 * forza))
            alfa, dentro = base.filter(d.ImageFilter.GaussianBlur(d.px(sfuma))), d.Image.new("L", base.size, 255)
            d.ImageDraw.Draw(dentro).rounded_rectangle((m + 1, m + 1, m + self.w - 2, 2 * lato - m), radius=r, fill=0)
            im = d.Image.new("RGBA", base.size, (*tinta, 0))
            im.putalpha(d.ImageChops.multiply(alfa, dentro))   # sotto la scheda niente: cosi' non conta quale finestrella sta davanti
            self._cache[chiave] = d.pronta(im)
        a, alto = self._cache[chiave], h + 2 * m
        im = a.crop((0, lato, a.width, lato + 1)).resize((a.width, alto))
        su, sotto = min(lato, alto // 2), min(lato, alto - alto // 2)
        im.paste(a.crop((0, 0, a.width, su)), (0, 0))
        im.paste(a.crop((0, a.height - sotto, a.width, a.height)), (0, alto - sotto))
        return im.tobytes()

    def _segno(self, t: float, quale: str):
        """L'orbita di adesso. Quando ha finito di trasformarsi i disegni si ripetono: si fanno una volta e si tengono."""
        if self.par != SEGNI[quale]:
            return self._orbita(t)
        n = int(t % GIRI[quale] * 30) if quale in GIRI else 0
        if ("orbita", quale, n) not in self._cache:
            self._cache[("orbita", quale, n)] = self._orbita((n + 0.5) / 30)
        return self._cache[("orbita", quale, n)]

    def _orbita(self, t: float):
        d, lato, par = self.d, 2 * _SEGNO[2], self.par
        k = d.s * 4
        im = d.Image.new("RGB", (round(lato * k), round(lato * k)), BIANCO)
        g, c, a = d.ImageDraw.Draw(im), lato * k / 2, math.radians(par["gira"])
        onda = ((t % GIRI["serve"]) / GIRI["serve"] - 0.05) / 0.4

        def dove(gradi: float) -> tuple:
            x, y = 10 * math.cos(math.radians(gradi)), 4.1 * math.sin(math.radians(gradi))
            return c + (x * math.cos(a) - y * math.sin(a)) * k, c + (x * math.sin(a) + y * math.cos(a)) * k

        def tondo(x: float, y: float, r: float, tinta: tuple) -> None:
            g.ellipse((x - r * k, y - r * k, x + r * k, y + r * k), fill=tinta)
        testa = t / GIRI["lavora"] * 360 % 360
        scia = [((testa - 9 * i) % 360, 1 - i / 13) for i in range(12, -1, -1)] if par["cometa"] > 0.02 else []

        def meta(davanti: bool) -> None:  # prima quello che passa dietro il pianeta, poi quello davanti
            inizio = 0 if davanti else 180
            g.line([dove(inizio + v) for v in range(0, 181, 9)], fill=misto(BIANCO, par["tinta"], par["orbita"] * (1 if davanti else 0.7)), width=round(1.5 * k), joint="curve")
            for gradi, v in scia:
                if (gradi < 180) == davanti:
                    vicino = (math.sin(math.radians(gradi)) + 1) / 2
                    tondo(*dove(gradi), (0.5 + 1.9 * v ** 2) * (0.75 + 0.35 * vicino), misto(BIANCO, BLU, max(par["orbita"] * 0.8, par["cometa"] * v ** 1.3 * (0.55 + 0.45 * vicino))))
        if par["bussa"] > 0.02 and 0 < onda < 1:
            r = (5 + 10 * onda) * k
            g.ellipse((c - r, c - r, c + r, c + r), outline=misto(BIANCO, par["tinta"], 0.75 * (1 - onda) * par["bussa"]), width=round(1.5 * k))
        meta(False)
        tondo(c, c, par["nucleo"] + 1.3 * par["bussa"] * colpo(t), par["tinta"])
        meta(True)
        return im.resize((d.px(lato),) * 2, d.Image.LANCZOS)

    def _tondo(self, quale: str):
        """Il pulsante: nero col quadratino, rosso quando ci passi sopra, verde con la spunta quando ha finito."""
        if quale not in self._cache:
            lato = self.d.px(FERMA[2] * 2)

            def forma(g, k):
                m, u = lato * k / 2, self.d.s * k
                g.ellipse((0, 0, lato * k - 1, lato * k - 1), fill=(*{"ferma": NERO, "fatto": VERDE}.get(quale, ROSSO), 255))
                if quale == "fatto":
                    g.line((m - 4.6 * u, m + 0.3 * u, m - 1.3 * u, m + 3.6 * u, m + 4.8 * u, m - 3.2 * u), fill=(*BIANCO, 255), width=round(2 * u), joint="curve")
                else:
                    g.rounded_rectangle((m - 4.4 * u, m - 4.4 * u, m + 4.4 * u, m + 4.4 * u), radius=2.2 * u, fill=(*BIANCO, 255))
            self._cache[quale] = self.d._liscio(lato, lato, forma)
        return self._cache[quale]

    def _tratto(self, w: int, tinta: tuple):
        """Un trattino coi bordi tondi."""
        chiave = ("tratto", w, tinta)
        if chiave not in self._cache:
            if len(self._cache) > 400:
                self._cache = {k: v for k, v in self._cache.items() if k[0] not in ("tratto", "vivo")}
            alto = max(3, self.d.px(3.2))
            self._cache[chiave] = self.d._liscio(w, alto, lambda g, k: g.rounded_rectangle((0, 0, w * k - 1, alto * k - 1), radius=alto * k / 2, fill=(*tinta, 255)))
        return self._cache[chiave]

    def posa(self, im, pezzo, x: float, y: float, vede: float = 1.0) -> None:
        """Mette un pezzo sulla scheda; vede: 0 trasparente, 1 pieno."""
        if vede <= 0.02:
            return
        alfa = pezzo.getchannel("A")
        im.paste(pezzo, (round(x), round(y)), alfa if vede >= 0.99 else alfa.point([int(v * vede) for v in range(256)]))

    def scrivi(self, im, testo: str, x: float, y: float, misura: float, quale: str, tinta: tuple, vede: float = 1.0, da_destra: bool = False, cifre_ferme: bool = False) -> int:
        """Una riga col centro in y. Torna quanto e' larga."""
        s = self.penna.scritta(testo, misura, quale, tinta, cifre_ferme)
        self.posa(im, s, x - s.width if da_destra else x, y - s.height / 2, vede)
        return s.width

    # ---- quello che si vede

    def _passaggi(self, im, cosa: dict, vede: float) -> int:
        """In basso: se Jack sa a che punto e' (un disegno) una barra vera; se no un trattino per ogni cosa fatta, e quello di adesso si muove
        (_vivo): quante ne mancano non lo sa nessuno, e non si fa finta. Torna da dove comincia quello vivo."""
        px, y = self.d.px, self.d.px(75)
        x, fine = px(16), self.w - px(16)
        if cosa["meta"] is not None:
            self.posa(im, self._tratto(fine - x, BORDO), x, y, vede)
            self.posa(im, self._tratto(max(px(4), int((fine - x) * cosa["meta"])), BLU), x, y, vede)
            return 0
        fatti, uno, spazio = [s for s in cosa["fatti"] if s], px(15), px(4)
        for s in fatti[-((fine - x - px(28)) // (uno + spazio)):]:
            self.posa(im, self._tratto(uno, BLU if s == 1 else BORDO_FORTE), x, y, vede)
            x += uno + spazio
        return x

    def _vivo(self, t: float):
        """Il trattino della cosa di adesso: si riempie, e riparte."""
        n = int(t % 1.5 * 30)
        if ("vivo", n) not in self._cache:
            largo, q = self.d.px(28), n / 45
            im = self.d.Image.new("RGB", (largo, max(3, self.d.px(3.2))), BIANCO)
            self.posa(im, self._tratto(largo, misto(BIANCO, BLU, 0.18)), 0, 0)
            if (pieno := int(largo * morbido(q / 0.75))) >= self.d.px(3):
                self.posa(im, self._tratto(pieno, BLU), 0, 0, min(1.0, (1 - q) * 4))
            self._cache[("vivo", n)] = im
        return self._cache[("vivo", n)]

    def _elenco(self, im, passi: list, vede: float) -> None:
        """Quello che ha fatto finora: si apre passando sulla scheda col mouse."""
        px, d = self.d.px, self.d
        for n, (frase, stato) in enumerate(passi):
            y = px(ALTA + 4 + _RIGA * n + _RIGA / 2)
            if y > im.height - px(6):
                return
            tinta = NERO if stato == 0 else TENUE if stato == 3 else MUTO
            self.scrivi(im, self.penna.corta(frase, 11.6, "testo", self.w - px(_SCRITTE + 16)), px(_SCRITTE), y, 11.6, "testo", tinta, vede)
            chiave = ("riga", stato)
            if chiave not in self._cache:
                def forma(g, k, stato=stato):
                    u, m = d.s * k, px(16) * k / 2
                    if stato == 1:
                        g.line((m - 4 * u, m + 0.2 * u, m - 1.2 * u, m + 3 * u, m + 4.2 * u, m - 3 * u), fill=(*BLU, 255), width=round(1.6 * u), joint="curve")
                    elif stato == 2:
                        for a, b in ((-1, -1), (-1, 1)):
                            g.line((m + a * 3 * u, m + b * 3 * u, m - a * 3 * u, m - b * 3 * u), fill=(*TENUE, 255), width=round(1.6 * u))
                    elif stato == 0:
                        g.ellipse((m - 3 * u, m - 3 * u, m + 3 * u, m + 3 * u), fill=(*BLU, 255))
                    else:
                        for i in (-1, 0, 1):
                            g.ellipse((m + (i * 4.2 - 1.3) * u, m - 1.3 * u, m + (i * 4.2 + 1.3) * u, m + 1.3 * u), fill=(*TENUE, 255))
                self._cache[chiave] = d._liscio(px(16), px(16), forma)
            self.posa(im, self._cache[chiave], px(_SEGNO[0]) - px(16) / 2, y - px(16) / 2, vede)

    def _avanza(self, t: float, cosa: dict, carta) -> None:
        """Ogni cosa scivola verso com'e' adesso, alla stessa velocita' anche se i fotogrammi rallentano."""
        passato = 0.02 if self.ultimo is None else max(0.0, min(0.1, t - self.ultimo))
        self.ultimo, avanti = t, 1 - math.exp(-passato * 11)
        scivola(self.par, SEGNI[cosa["segno"]], avanti)
        scivola(self.mosse, {"caldo": float(cosa["su_ferma"] and cosa["pulsante"] == "ferma"), "aperto": float(cosa["elenco"] and not carta)}, avanti)
        righe = self._titolo(cosa)
        self.titolo.dice(righe, t)
        self.sotto.dice(cosa["sotto"] if len(righe) == 1 else "", t)
        self.pulsante.dice(cosa["pulsante"], t)
        lista = min(6, len(cosa["passi"]))
        chiusa = self.alta + int(self.d.px(_RIGA * lista + 12) * morbido(self.mosse["aperto"])) if lista else self.alta
        self.h = min(self.massima, max(self.d.px(40), round(chiusa + (carta.h - chiusa) * carta.quanto(t)) if carta else chiusa))

    def _titolo(self, cosa: dict) -> tuple:
        """Su una riga accanto al tempo, o su due (e allora la seconda riga di sotto non c'e')."""
        px, prima = self.d.px, self.d.px(FERMA[0] - FERMA[2] - 10 - _SCRITTE)
        if cosa["tempo"]:
            prima -= px(8) + self.penna.scritta(cosa["tempo"], 11.2, "testo", TENUE, True).width
        dopo = px(FERMA[0] - FERMA[2] - 6 - _SCRITTE)
        return (self.penna.corta(cosa["titolo"], 13.6, "titolo", prima),) if cosa["una_riga"] else tuple(self.penna.due_righe(cosa["titolo"], 13.6, "titolo", prima, dopo))

    def si_muove(self, t: float, carta=None) -> bool:
        """Sta cambiando qualcosa, oltre all'orbita e al trattino?"""
        return (t - max(self.titolo.quando, self.sotto.quando, self.pulsante.quando) < 0.3 or any(0 < v < 1 for v in self.mosse.values())
                or bool(carta) and carta.si_muove(t))

    def _fermo(self, t: float, cosa: dict, carta):
        """Tutto quello che non gira in continuazione: (l'immagine, la sagoma)."""
        px, q = self.d.px, carta.quanto(t) if carta else 0.0
        im, sagoma = self._piastra(self.h)
        vede = max(0.0, 1 - q * (4.6 if carta.chiude else 2.8)) if carta else 1.0
        if vede > 0:
            if cosa["tempo"]:
                self.scrivi(im, cosa["tempo"], px(FERMA[0] - FERMA[2] - 10), px(27), 11.2, "testo", TENUE, vede, da_destra=True, cifre_ferme=True)
            for righe, quanto, giu in self.titolo.adesso(t):
                for n, riga in enumerate(righe):
                    self.scrivi(im, riga, px(_SCRITTE), px(27 + 19 * n) + giu * self.d.s, 13.6, "titolo", NERO, vede * quanto)
            for testo, quanto, giu in self.sotto.adesso(t):
                self.scrivi(im, self.penna.corta(testo, 11.6, "testo", self.w - px(_SCRITTE + 16)), px(_SCRITTE), px(50) + giu * self.d.s, 11.6, "testo", MUTO, vede * quanto)
            x = self._passaggi(im, cosa, vede)
            if carta and x and cosa["vivo"]:   # sotto la domanda che si apre
                self.posa(im, self._vivo(t).convert("RGBA"), x, px(75), vede)
            if self.mosse["aperto"] > 0.02:
                self._elenco(im, cosa["passi"], vede * max(0.0, self.mosse["aperto"] * 1.5 - 0.5))
        if carta:
            carta.disegna(self, im, t)
        x, y, r = FERMA
        dove = (px(x) - px(2 * r) // 2, px(y) - px(2 * r) // 2)
        for quale, quanto, _ in self.pulsante.adesso(t):
            self.posa(im, self._tondo(quale), *dove, quanto)
            self.posa(im, self._tondo("sopra"), *dove, self.mosse["caldo"] * quanto if quale == "ferma" else 0.0)
        return im, sagoma

    def _vivi(self, t: float, cosa: dict, carta) -> list[tuple]:
        """Quello che gira sempre: [(pezzo, x, y)]."""
        px, (x, y, r) = self.d.px, _SEGNO
        fuori = [(self._segno(t, cosa["segno"]), px(x) - px(2 * r) // 2, px(y) - px(2 * r) // 2)]
        if not carta and cosa["vivo"] and cosa["segno"] == "lavora" and cosa["meta"] is None:
            fatti = min(len([s for s in cosa["fatti"] if s]), (self.w - 2 * px(16) - px(28)) // px(19))
            fuori.append((self._vivo(t), px(16) + fatti * (px(15) + px(4)), px(75)))
        return fuori

    def quadro(self, t: float, cosa: dict, carta=None):
        """(l'immagine, la sagoma) di adesso. carta: la domanda aperta (cornice_domanda.Carta): la scheda si allunga e le lascia il posto."""
        self._avanza(t, cosa, carta)
        im, sagoma = self._fermo(t, cosa, carta)
        for pezzo, x, y in self._vivi(t, cosa, carta):
            im.paste(pezzo, (x, y))
        return im, sagoma

    def dati(self, t: float, cosa: dict, carta=None) -> bytes:
        """I punti per la finestra, come li vuole Windows."""
        self._avanza(t, cosa, carta)
        chiave = None if self.si_muove(t, carta) else (self.h, *(str(v) for k, v in cosa.items() if k != "segno"), carta and carta.com_e())
        if chiave is None or self._base[0] != chiave:
            im, sagoma = self._fermo(t, cosa, carta)
            r, g, b = im.split()
            base, alto = self.d.Image.merge("RGBA", (b, g, r, sagoma)), self.d.px(18)
            im.putalpha(sagoma)
            for y in (0, im.height - alto):   # trasparenti sono solo gli angoli: il conto dei colori si fa li' e basta
                base.paste(self.d.pronta(im.crop((0, y, self.w, y + alto))), (0, y))
            self._base = (chiave, base)
        fuori = self._base[1].copy()
        for pezzo, x, y in self._vivi(t, cosa, carta):
            r, g, b = pezzo.split()
            fuori.paste(self.d.Image.merge("RGBA", (b, g, r, self.d.Image.new("L", pezzo.size, 255))), (x, y))
        return fuori.tobytes()

    def sul_pulsante(self, x: float, y: float) -> bool:
        """Il punto (dall'angolo della scheda) e' sul pulsante che ferma? Un po' piu' largo del disegno: col dito si prende lo stesso."""
        return math.hypot(x - self.d.px(FERMA[0]), y - self.d.px(FERMA[1])) <= self.d.px(FERMA[2] + 4)
