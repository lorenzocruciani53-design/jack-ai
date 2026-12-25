"""Jack disegna in qualunque programma da disegno (GIMP, Krita, Pinta, una lavagna nel browser…), su Windows, Mac e Linux. In Paint su Windows disegna app/disegno.py, che lo conosce a memoria.

Qui non si conosce nessun programma: si impara quello che c'e' davanti provando, come una persona che lo apre per la prima volta.
1. Apre il programma e prende un foglio nuovo; dove c'e' gia' il lavoro dell'utente non tocca niente.
2. Il foglio e' la zona grande tutta di un colore dove un tratto di prova lascia il segno. Il tratto si annulla e si guarda che torni tutto com'era.
3. Se non segna sceglie matita o pennello: per nome, poi coi tasti che usano quasi tutti, ognuno provato.
4. Misura quanto e' grosso il tratto, e se serve lo cambia.
5. I colori: il codice scritto nella finestra dei colori; se no i quadratini che si vedono; se no uno solo, a tratteggio.
6. Dipinge col piano di app/pittore.py: prima le macchie grandi, poi i particolari, e ogni pochi colori riguarda il foglio.
7. Alla fine confronta il foglio con l'immagine e dice com'e' andata davvero.
Esc, «Ferma» e il mouse nell'angolo fermano tutto; se l'utente prende il mouse Jack aspetta e riprende.

Gira sul PC dell'utente: Pillow e libreria standard."""
from __future__ import annotations

import base64
import contextlib
import io
import os
import re
import time

from . import disegno, foglio_da_disegno as occhi
from .strato import mac

WINDOWS = os.name == "nt"
Errore = disegno.ErroreDisegno
LAVAGNE = {"excalidraw": ("Excalidraw", "https://excalidraw.com"), "jspaint": ("JS Paint", "https://jspaint.app"), "tldraw": ("tldraw", "https://www.tldraw.com")}
# Se l'utente non dice dove: il primo di questi che c'e'.
PREFERITI = ("krita", "gimp", "pinta", "kolourpaint", "drawing", "disegno", "paintbrush", "paint.net", "mypaint", "photoshop", "affinity", "pixelmator", "aseprite", "medibang", "firealpaca",
             "clip studio", "sketchbook", "mtpaint")
# Le lavagne che tengono ogni tratto come un oggetto: con migliaia rallentano, quindi pochi e lunghi.
_VETTORI = re.compile(r"(?i)excalidraw|tldraw|whiteboard|lavagna|miro\b|figma|canva\b|inkscape|illustrator|draw\.io|onenote|freeform|jamboard|concepts|affinity designer|coreldraw")
MINUTI = {"basso": 3.0, "medio": 5.0, "alto": 9.0, "massimo": 25.0}   # per dipingere; in tutto circa uno in piu'

_MATITA = r"matita|pencil|bleistift|crayon|l[aá]piz|l[aá]pis|potlood|ołówek|карандаш|铅笔|鉛筆"
_PENNA = r"\bpenna\b|\bpen\b|free ?hand|mano libera|\bdraw\b|\bdisegna\b|scribble|\bstylo\b|\bfreies zeichnen\b|dibujar|dessiner|zeichnen"
_PENNELLO = r"pennello|paint ?brush|\bbrush\b|pinsel|pinceau|pincel|penseel|pędzel|кисть|画笔|ブラシ"
_NON_ATTREZZO = re.compile(r"(?i)colou?r|gomma|eras|size|dimension|preset|editor|setting|impostaz|histor|dynamic|opaci|select|selezion|clone|clona|heal|cerott|spray|aerograf|airbrush|calligra|recolor|"
                           r"smudge|sfum|path|tracciat|text|testo|layer|livell|docker|panel|pannell|finestr|window|menu|import|export")
_TASTI = ("b", "p", "n", "7", "f6", "d")       # Krita e Photoshop, paint.net e Excalidraw, GIMP, Excalidraw, Inkscape, altri
_GROSSO = re.compile(r"(?i)^\W*(?:(?:brush|stroke|pen|line|tool|pencil)\s+)?(?:size|width|thickness|spessore|dimension[ei]|grandezza|larghezza|taglia|tamaño|taille|größe|stärke|grosor|épaisseur)\b")
_COLORE = re.compile(r"(?i)(?:foreground|primary|main|active|stroke|pen|brush|current|front|choose|edit|pick|custom|primo piano|principale|primario|tratto|vordergrund|premier plan|primer plano|"
                     r"modifica|scegli)\W+(?:\w+\W+)?(?:colou?rs?|colore|colori|farbe|couleur|color)\b|\bcolore (?:di )?(?:primo piano|principale|primario|del tratto)|^\W*(?:colou?r|colore|stroke|tratto)\W*$")
_CODICE = re.compile(r"#?[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?")
_NOME_CODICE = re.compile(r"(?i)\bhex|html|esadecimal|codice|colou?r (?:code|value|name)|^#$")
_RGB = (r"(?i)^\W*(?:r|red|rosso|rouge|rot|rojo)\W*$", r"(?i)^\W*(?:g|green|verde|vert|gr[üu]n)\W*$", r"(?i)^\W*(?:b|blue|blu|bleu|blau|azul)\W*$")
_SALVARE = re.compile(r"(?i)non salvare|don['’]?t save|\bdiscard\b|save (?:the )?changes|salvare le modifiche|vuoi salvare|do you want to save|unsaved|scarta|nicht speichern|ne pas enregistrer|no guardar")
_ALTRO = re.compile(r"(?i)^\W*(?:more|altro|altri|mehr|plus|m[áa]s|mais)\s*>>")   # il pannello dei colori ridotto di paint.net
_NUOVO_COLORE = re.compile(r"(?i)^\W*(?:(?:create|add|new|pick|define|crea|aggiungi|nuovo|ajouter|créer|añadir|crear|neue)\W+(?:\w+\W+){0,2}(?:colou?r|colore|couleur|farbe)|custom|personalizzat[oi]|benutzerdefiniert|personnalisée?|personalizado)\W*$|^\s*+\+\s*+$")
_GROSSI = re.compile(r"(?i)^\W*(?:extra (?:bold|thick|large)|molto (?:spess|gross|grand)[oaie]|thick|bold|spess[oa]|gross[oa])\W*$")
# Qui non si dipinge: Ctrl+N e i trascinamenti farebbero altro (una mail nuova, un file spostato). Word e PowerPoint hanno una penna, ma un quadro non ci viene.
_NON_DISEGNA = re.compile(r"(?i)\b(?:(?:win)?word|excel|power ?p(?:oi)?nt|outlook|access|publisher|teams|blocco note|note ?pad(?:\+\+)?|word ?pad|esplora (?:file|risorse)|explorer|finder|nautilus|dolphin|thunar|nemo|terminal\w*|prompt|"
                          r"power ?shell|cmd|whats ?app|telegram|skype|zoom|discord|slack|spotify|steam|chrome(?! canvas)|chromium|(?:ms ?)?edge|firefox|safari|opera|brave|vivaldi|visual studio|vs ?code|acro(?:bat|rd32)|thunderbird|"
                          r"mail|posta|calcolatrice|calculator|text ?edit|pages|numbers|keynote|(?:libre|open) ?office(?! draw)|writer|calc|impress)\b")
# Nel titolo: un file gia' salvato, o il segno delle modifiche. Quel foglio e' il lavoro dell'utente.
_SUO_FILE = re.compile(r"(?i)\.(?:png|jpe?g|bmp|gif|tiff?|webp|heic|xcf|kra|psd|pdn|ora|ase(?:prite)?|clip|mdp|afphoto|pxd|svg)\b")
_MODIFICATO = re.compile(r"(?i)\*|•|\bmodifi(?:cat[oa]|ed|é)|\bedited\b|\bgeändert\b")
_OK = re.compile(r"(?i)^\W*(?:[o0]k|okay|select|seleziona|applica|apply|done|fatto|fine|conferma|confirm|choose|scegli)\W*$")
# La mano, dalla piu' svelta alla piu' lenta: secondi fermi a ogni angolo, secondi e pixel di ogni passo fra un angolo e l'altro, e quante volte ci trema sopra. Quale va bene per il programma
# lo dice la serpentina. Il tremolio serve a chi ammorbidisce i tratti (Excalidraw, Drawing): il segno segue il mouse in ritardo, e se intanto si riparte taglia l'angolo.
_ANDATURE = ((0.003, 0.0012, 70, 0), (0.009, 0.0015, 40, 0), (0.021, 0.002, 30, 0), (0.012, 0.003, 16, 3), (0.012, 0.003, 14, 6), (0.03, 0.005, 9, 6))
TREMITO = 0.017
_ALZATE = (0.014, 0.022, 0.04, 0.03, 0.04, 0.09)       # e quanto resta alzata fra una linea e l'altra: Pinta, se torna giu' troppo presto, le unisce
_NON_SUA = re.compile(r"(?i)terminal|conhost|\bcmd|powershell|console")   # GIMP per Windows, la prima volta, apre anche una finestra di comandi col suo nome
_TIPI = ("Button", "SplitButton", "RadioButton", "CheckBox", "ListItem", "TabItem")


# ------------------------------------------------------------------ mani e occhi (le prove ne mettono di finti)

class _Pc:
    """Mouse, tastiera e schermo, con le stesse funzioni su Windows, Mac e Linux. I punti sono quelli dello schermo."""

    def __init__(self):
        self.win = WINDOWS and not mac.altrove()
        self.del_mac = not self.win and bool(mac.SU_MAC)
        self.ctrl = "command" if self.del_mac else "ctrl"
        self.qui, self.premuto, self._occhio, self._matita = (0, 0), False, None, None
        if self.win:
            self.u = disegno._user32()
            self._matita = disegno._Matita(self.u, 0, 0)
        with contextlib.suppress(Exception):
            self._occhio = disegno._Occhio()

    # ---- occhi
    def foto(self, z: tuple):
        """Quel pezzo di schermo (sinistra, alto, destra, basso), un punto per pixel anche sul Mac Retina."""
        from PIL import Image
        x, y, w, h = int(z[0]), int(z[1]), max(1, int(z[2] - z[0])), max(1, int(z[3] - z[1]))
        img = None
        if self._occhio:
            try:
                img = self._occhio.zona(x, y, w, h)
            except Exception:  # noqa: BLE001 - la strada veloce qui non va
                self._occhio = None
        if img is None or img.getbbox() is None:
            from . import foto
            img = foto.prendi(x, y, w, h).convert("RGB")
        return img if img.size == (w, h) else img.resize((w, h), Image.BOX)

    def _una(self, h: int) -> dict | None:
        """Una finestra di Windows, com'e' adesso."""
        from . import dove_app, posto
        z = posto._zona(h) if h else None
        return {"numero": h, "titolo": posto._titolo(h), "app": dove_app._exe(h), "pid": disegno._processo(self.u, h), "zona": z} if z else None

    def _sullo_schermo(self, f: dict) -> dict:
        """Con lo schermo dove sta, e solo la parte che si vede."""
        from . import pc_schermo
        schermi = pc_schermo._quali_schermi()
        x, y, w, h = schermi[pc_schermo._con_la_finestra(schermi, f["zona"])]
        a, b, c, d = f["zona"]
        return {**f, "schermo": (x, y, x + w, y + h), "zona": (max(a, x), max(b, y), min(c, x + w), min(d, y + h))}

    def finestra(self) -> dict | None:
        """Quella davanti: numero, titolo, programma, processo e zona."""
        from . import posto
        f = self._una(posto._davanti()) if self.win else next(iter(self._altrove()), None)
        return self._sullo_schermo(f) if f else None

    def finestre(self) -> list[dict]:
        """Tutte quelle aperte."""
        from . import dove_app
        tutte = [self._una(int(f["hwnd"])) for f in dove_app.finestre()] if self.win else self._altrove()
        return [self._sullo_schermo(f) for f in tutte if f and f["zona"][2] - f["zona"][0] > 60 and f["zona"][3] - f["zona"][1] > 60]

    def _altrove(self) -> list[dict]:
        try:
            return [{"numero": w["numero"], "titolo": w.get("titolo") or "", "app": w.get("app") or "", "pid": w.get("pid") or 0,
                     "zona": (round(w["x"]), round(w["y"]), round(w["x"] + w["w"]), round(w["y"] + w["h"]))} for w in mac.finestre()]
        except Exception:  # noqa: BLE001 - il sistema per un attimo non risponde
            return []

    def e_un_cartello(self, f: dict) -> bool:
        """La schermata col marchio che si vede mentre il programma carica: non si puo' ingrandire."""
        try:
            if self.win:
                import ctypes
                classe = ctypes.create_unicode_buffer(80)
                self.u.GetClassNameW(int(f["numero"]), classe, 80)
                return classe.value != "gdkSurfaceToplevel" and not self.u.GetWindowLongW(int(f["numero"]), -16) & 0x00040000
            if not self.del_mac:
                from . import linux_x11
                with linux_x11._schermo() as d:
                    tipi = linux_x11._prop(d, d.create_resource_object("window", int(f["numero"])), "_NET_WM_WINDOW_TYPE") or ()
                    return linux_x11._atomo(d, "_NET_WM_WINDOW_TYPE_SPLASH") in tipi
        except Exception:  # noqa: BLE001 - non si sa: decide la grandezza
            pass
        a, b, c, d = f["zona"]
        x0, y0, x1, y1 = f["schermo"]
        return (c - a) * (d - b) < 0.2 * (x1 - x0) * (y1 - y0)

    def aperte(self) -> dict[int, str]:
        return {f["numero"]: f"{f['titolo']} {f['app']}" for f in self.finestre()}

    def elementi(self) -> list[dict]:
        from . import elementi
        try:
            return elementi._interroga().get("elementi") or []
        except Exception:  # noqa: BLE001 - una finestra che non si lascia leggere: si va a occhio
            return []

    def scritte(self, z: tuple) -> list[tuple]:
        """Le scritte che si leggono li' dentro: (testo, x, y del centro) sullo schermo. Una parola come «Hex» o «HTML» si porta dietro il suo campo."""
        from . import pc_testo
        try:
            img, fuori = self.foto(z), []
            for t, x, y, w, h in pc_testo.righe(img):
                fuori.append((t, round(z[0] + x + w / 2), round(z[1] + y + h / 2)))
                if _NOME_CODICE.search(t) and (c := pc_testo.casella(img, (t, x, y, w, h))):
                    fuori.append(("#codice", round(z[0] + (c[0] + c[2]) / 2), round(z[1] + (c[1] + c[3]) / 2)))
            return fuori
        except Exception:  # noqa: BLE001 - qui non c'e' un lettore di scritte
            return []

    # ---- mani
    def muovi(self, x: int, y: int) -> None:
        if self.win:
            self._matita._vai(int(x), int(y))
        elif self.del_mac:
            mac._evento_mouse("trascina" if self.premuto else "muovi", x, y)
        else:
            mac._schermo().muovi(int(x), int(y))
        self.qui = (int(x), int(y))

    def giu(self) -> None:
        self.premuto = True
        if self.win:
            self._matita._vai(*self.qui, 0x0002)
        elif self.del_mac:
            mac.premi_mouse(*self.qui)
        else:
            mac._schermo().tasto_mouse(1, True)

    def su(self) -> None:
        self.premuto = False
        if self.win:
            self._matita._vai(*self.qui, 0x0004)
        elif self.del_mac:
            mac.rilascia_mouse(*self.qui)
        else:
            mac._schermo().tasto_mouse(1, False)
        self.mio()

    def mio(self) -> None:
        from . import mano
        mano.mio(in_viaggio=True)

    def preso(self) -> bool:
        """Il cursore non e' dove l'ha messo Jack: l'ha preso l'utente. (Il Mac racconta la posizione in ritardo: li' lo dice solo «toccato».)"""
        if self.win:
            return self._matita._preso()
        if self.del_mac:
            return False
        for _ in range(3):
            x, y = mac.posizione()
            if abs(x - self.qui[0]) <= 3 and abs(y - self.qui[1]) <= 3:
                return False
            time.sleep(0.003)
        return True

    def toccato(self) -> bool:
        from . import mano
        return mano.toccato()

    def nell_angolo(self) -> bool:
        from . import mano
        qui = mano._cursore()
        return mano.mai_in_angolo(*qui) != tuple(qui)

    def vai(self, x: int, y: int, durata: float = 0.18) -> bool:
        """Il mouse che si vede andare. False = l'ha preso l'utente."""
        from . import mano
        bene = mano.vai(int(x), int(y), durata)
        self.qui = (int(x), int(y))
        return bene

    def clic(self, x: int, y: int, volte: int = 1) -> None:
        from . import cornice
        self.vai(x, y)
        time.sleep(0.04)
        for n in range(volte):
            cornice.clicco()
            self.giu()
            time.sleep(0.03)
            self.su()
            if n + 1 < volte:
                time.sleep(0.07)

    def tasti(self, *quali: str) -> None:
        from . import mano, pc_schermo
        pg = pc_schermo._pg()
        pg.PAUSE = 0
        if self.del_mac and quali == ("+",):       # sul Mac il «+» si fa col maiuscolo
            quali = ("shift", "=")
        with contextlib.suppress(mac.ErroreMac):   # un tasto che qui non c'e': come se non facesse niente
            pg.hotkey(*quali) if len(quali) > 1 else pg.press(quali[0])
        mano.mio()

    def scrivi(self, testo: str) -> None:
        from . import mano, pc_schermo, tastiera
        pg = pc_schermo._pg()
        pg.PAUSE = 0
        tastiera.scrivi(pg, testo) if self.win else pg.write(testo)
        mano.mio()

    # ---- finestre e programmi
    def chiudi_finestra(self, numero: int) -> None:
        """La X di una finestrella."""
        with contextlib.suppress(Exception):
            self.u.PostMessageW(numero, 0x0010, 0, 0) if self.win else mac.chiudi(numero)
        self.mio()

    def davanti(self, numero: int) -> bool:
        from . import pc_schermo
        return bool(pc_schermo._metti_davanti(numero))

    def ingrandisci(self, numero: int) -> None:
        with contextlib.suppress(Exception):
            if self.win:
                self.u.ShowWindow(numero, 3)
            else:
                mac.stato_finestra(numero, "schermo_intero")
        self.mio()

    def programmi(self) -> list[dict]:
        from . import dove_app
        return [a for a in dove_app.app_installate() if not dove_app._NON_PROGRAMMI.search(a["nome"])]

    def trova(self, nome: str):
        from . import dove_app
        return dove_app.trova_app(nome) or next((a for a in self.programmi() if _piatto(_bel_nome(a["nome"])) == _piatto(nome)), None)

    def lancia(self, app: dict) -> None:
        from . import dove_app, pc_schermo
        pc_schermo._non_un_terminale(app["nome"], False, app.get("id") or "")
        dove_app.apri_app(app)
        self.mio()

    def apri_sito(self, url: str) -> None:
        from . import pc_schermo
        pc_schermo.apri({"cosa": url})

    def chiudi(self) -> None:
        if self.premuto:
            with contextlib.suppress(Exception):
                self.su()
        with contextlib.suppress(Exception):
            self._occhio and self._occhio.chiudi()


# ------------------------------------------------------------------ dove

def _piatto(t) -> str:
    return " ".join(re.sub(r"[^\w.]+", " ", str(t or "").lower()).split())


def e_paint(programma) -> bool:
    """Il Paint di Windows, che ha la sua strada (disegno.py)."""
    return _piatto(programma).removesuffix(".exe") in ("", "paint", "mspaint", "ms paint", "microsoft paint", "il paint")


def tocca_a_me(a: dict) -> bool:
    """Con Paint su Windows non cambia niente: qui arrivano gli altri programmi, il Mac e Linux, e un Windows dove Paint non c'e' ma un altro si'."""
    if not WINDOWS or mac.altrove():
        return True
    if not e_paint(a.get("programma")):
        return True
    return not str(a.get("programma") or "").strip() and not disegno.paint_installato() and bool(_installati(_Pc().programmi()))


def _bel_nome(nome: str) -> str:
    """Come lo chiama la gente: «GIMP», non «GNU Image Manipulation Program»; «Krita», non «Krita (x64) 5.3»."""
    nome = re.sub(r"(?i)gnu image manipulation program", "GIMP", nome.removesuffix(".exe"))
    return re.sub(r"(?i)\s*+\((?:x64|x86|64.bit)\)|\s++v?\d[\d.]*+$", "", nome).strip() or nome


def _chiave(nome: str) -> str:
    """La parola che si ritrova nella sua finestra: «photoshop» per «Adobe Photoshop 2025», «gimp» per «GNU Image Manipulation Program»."""
    parole = _piatto(_bel_nome(nome)).split() or [""]
    return "gimp" if parole[:2] == ["gnu", "image"] else next((p for p in parole if p not in ("adobe", "autodesk", "corel", "microsoft", "the")), parole[0])


def _e_sua(f: dict, nome: str) -> bool:
    """Quella finestra e' del programma «nome»? Lo dice il suo file, o un pezzo del titolo fatto solo del nome («Senza nome - Krita»). Una pagina del browser o un documento che ne parla no: li' dentro Ctrl+N e i tratti farebbero danni."""
    if _NON_SUA.search(f["app"]) or _NON_DISEGNA.search(f["app"]):
        return False
    tutto = _piatto(_bel_nome(nome))
    pezzi = [_piatto(_bel_nome(p.strip())) for p in re.split(r"\s[-–—|]\s", " ".join(f["titolo"][:400].split()))]
    return bool(tutto) and (_chiave(nome) in re.split(r"[\s.]+", _piatto(f["app"])) or any(p == tutto or " " in tutto and p.startswith(tutto + " ") for p in pezzi))


def _installati(app: list[dict]) -> list[dict]:
    """I programmi da disegno di questo computer, dal piu' adatto."""
    def posto(nome: str) -> int:
        n = _bel_nome(nome).lower()
        return next((i for i, p in enumerate(PREFERITI) if p in n), 99)
    suoi = {a["nome"]: a for a in app if posto(a["nome"]) < 99 or disegno.DA_DISEGNO.search(_bel_nome(a["nome"]))}
    return sorted(suoi.values(), key=lambda a: (posto(a["nome"]), len(a["nome"])))


# ------------------------------------------------------------------ il disegno

class _Disegno:
    def __init__(self, pc, foto, livello: str, avanza, minuti: float | None = None):
        self.pc, self.originale, self.livello, self.avanza = pc, foto, livello, avanza
        self.minuti = minuti or MINUTI[livello]
        self.nome, self.finestra, self.era_aperto, self.vettori, self.lavagna, self.grande = "", {}, False, False, False, False
        self.pannelli: set = set()         # finestre del programma che restano sempre aperte (GIMP a finestre separate)
        self._ferma_da: tuple | None = None
        self.anche_dietro = False
        self.foglio: occhi.Foglio | None = None
        self.zona = (0, 0, 0, 0)           # il foglio, sullo schermo
        self.segno: occhi.Segno | None = None
        self.rimetti = None                # come si riprende in mano l'attrezzo scelto
        self.come_colore = None            # {"apre", "campo", "ok", …}: la strada del codice
        self.quadratini: list[tuple] = []  # (colore, x, y)
        self.apre = None                   # dove si clicca per far comparire i quadratini, se stanno in una tendina
        self.in_mano, self.cambio = None, 1.0   # il colore messo per ultimo, e quanti secondi ci vogliono per cambiarlo
        self.usati: set = set()
        self.dipinge = False               # da qui in poi una finestrella del programma davanti al foglio e' un avviso, non una cosa che ha aperto Jack
        self.abbozzato = False             # il foglio e' gia' tutto coperto: da qui in poi fermarsi non lascia un disegno a meta'
        self.andatura, self.alzata = 3, 0.014
        self.tratti = self.persi = 0
        self.fermo = 0.0                   # secondi passati ad aspettare l'utente
        self._guardato = 0.0
        self.note: list[str] = []

    # ---- fermarsi, aspettare
    def ferma(self) -> None:
        from . import cornice
        if cornice.fermato():
            raise disegno._Fermato()

    def aspetta_utente(self) -> None:
        """L'utente ha il mouse o la tastiera. Nell'angolo e' uno stop, se no si riprende quando lo lascia."""
        from . import cornice
        da = time.time()
        if self.pc.nell_angolo():
            cornice.ferma()
            raise disegno._Fermato()
        disegno._aspetta_utente()
        self.fermo += time.time() - da
        if self.rimetti and self.pc.finestra() and not self._nostra(self.pc.finestra()):
            self.torna_davanti()

    def _nostra(self, f: dict | None) -> bool:
        return bool(f) and (f["numero"] == self.finestra.get("numero") or bool(f["pid"]) and f["pid"] == self.finestra.get("pid"))

    def torna_davanti(self) -> None:
        fine, sparita = time.time() + 45, 0
        while time.time() < fine:
            self.ferma()
            aperte = self.pc.aperte()
            sparita = sparita + 1 if aperte and self.finestra["numero"] not in aperte else 0
            if sparita > 2:
                raise Errore(f"NON FINITO: {self.nome} si è chiuso da solo mentre disegnavo, e il disegno e' andato perso. Dillo all'utente, e proponi di riprovare o di usare un altro programma.")
            self.pc.davanti(self.finestra["numero"])
            time.sleep(0.4)
            if self._nostra(self.pc.finestra()):
                self._guardato = time.time()
                return
            time.sleep(1.5)
        raise Errore(f"Un'altra finestra resta davanti a {self.nome}: mi sono fermato per non disegnare o scrivere altrove.")

    def guardia(self, subito: bool = False) -> None:
        """Prima di premere: davanti c'e' ancora il programma dove si disegna?"""
        if not subito and time.time() - self._guardato < (0.15 if self.pc.win else 0.3):
            return
        self._guardato = time.time()
        if self.finestra and not self._nostra(self.pc.finestra()):
            if self.pc.toccato():
                self.aspetta_utente()
            if not self._nostra(self.pc.finestra()):
                self.torna_davanti()
        if self.dipinge and self._avviso():
            self._togli_avviso()

    def _avviso(self) -> dict | None:
        """Una finestrella dello stesso programma che copre il disegno («Aggiornamento disponibile», «Salvataggio non riuscito»): i tratti premerebbero i suoi pulsanti."""
        f = self.pc.finestra()
        if not f or not self._nostra(f) or f["numero"] in (self.finestra.get("numero"), *self.pannelli):
            return None
        (a, b, c, d), (x0, y0, x1, y1) = f["zona"], self.dove
        return f if min(c, x1) - max(a, x0) > 4 and min(d, y1) - max(b, y0) > 4 else None

    def _togli_avviso(self) -> None:
        """Con Esc, che vuol dire «annulla»: niente viene scelto al posto dell'utente. Quello che non si e' visto sul foglio lo rifa' il ripasso."""
        for _ in range(3):
            self.ferma()
            titolo = " ".join(str((self._avviso() or {}).get("titolo") or "").split())[:60]
            self.pc.tasti("esc")
            time.sleep(0.6)
            if not self._avviso():
                if (nota := "ho chiuso con Esc un avviso del programma") not in self.note:
                    self.note.append(nota)
                self.rimetti and self.rimetti()
                self.in_mano = None
                return
        raise Errore(f"NON FINITO: {self.nome} ha aperto davanti al foglio una finestra{f' («{titolo}»)' if titolo else ''} che non si chiude: mi sono fermato per non premere i suoi pulsanti, e il disegno e' a meta'. "
                     "Dillo all'utente: quando l'ha chiusa si puo' rifare.")

    # ---- occhi
    def tutta(self):
        """La foto della finestra dove si disegna."""
        return self.pc.foto(self.finestra["zona"])

    def ferma_immagine(self, massimo: float = 6.0, z: tuple | None = None, calma: float = 0.35):
        """La foto quando ha smesso di cambiare."""
        z, fine = z or self.finestra["zona"], time.time() + massimo
        prima = self.pc.foto(z)
        while True:
            time.sleep(calma)
            dopo = self.pc.foto(z)
            if occhi.quanti(occhi.cambiato(prima, dopo)) < 40 or time.time() > fine:
                return dopo
            prima = dopo

    def parcheggia(self) -> None:
        """Il mouse fuori dal foglio: sotto il cursore molti programmi fanno vedere la punta, e in foto sembrerebbe un segno."""
        x0, y0, x1, y1 = self.zona
        a, b, c, d = self.finestra["zona"]
        posti = [(x0 - 14, (y0 + y1) // 2), (x1 + 14, (y0 + y1) // 2), ((x0 + x1) // 2, y1 + 14), ((x0 + x1) // 2, y0 - 14)]
        for x, y in posti:
            if a + 6 < x < c - 6 and b + 40 < y < d - 6:
                self.pc.muovi(x, y)
                self.pc.mio()
                return
        self.pc.muovi(x1 - 4, y1 - 4)
        self.pc.mio()

    # ---- la mano
    def linea(self, punti: list) -> None:
        """Una linea continua. Se l'utente prende il mouse si alza, si aspetta che lo lasci e si riprende da li'."""
        from . import cornice
        pc, i, n = self.pc, 0, len(punti)
        angolo, pausa, passo, scosse = _ANDATURE[self.andatura]
        while True:
            if pc.toccato():
                self.aspetta_utente()
            self.guardia()
            pc.muovi(*punti[i])
            time.sleep(max(0.005, angolo / 2))          # senza, c'e' chi comincia la linea dov'era il mouse prima
            pc.giu()
            time.sleep(max(0.003, angolo))
            j, preso, mosse = i, False, 0
            if n == 1:
                pc.muovi(punti[0][0] + 1, punti[0][1])
                time.sleep(pausa)
            while j + 1 < n and not preso:
                j += 1
                for x, y in _passi(punti[j - 1], punti[j], passo):
                    pc.muovi(x, y)
                    time.sleep(pausa)
                    mosse += 1
                    if (mosse % 6 == 0 or pc.win) and (preso := pc.preso()):
                        break
                    if mosse % 60 == 0 and cornice.fermato():
                        pc.su()
                        raise disegno._Fermato()
                for k in range(scosse if n > 2 and not preso else 0):
                    pc.muovi(punti[j][0] + 1 - k % 2, punti[j][1])
                    time.sleep(TREMITO)
                time.sleep(max(0.0, angolo - pausa))
            pc.su()
            if not preso:
                break
            self.aspetta_utente()
            i = max(i, j - 2)
        self.tratti += 1
        time.sleep(self.alzata)

    def _tempo(self, linee: list) -> float:
        """I secondi che ci vogliono per quelle linee con questa andatura."""
        angolo, pausa, passo, scosse = _ANDATURE[self.andatura]
        passi = sum(len(_passi(p, q, passo)) for li in linee for p, q in zip(li, li[1:]))
        return sum(len(li) for li in linee) * (angolo + scosse * TREMITO) + passi * (pausa + (0.0004 if self.pc.win else 0.0002)) + len(linee) * (self.alzata + angolo * 1.5 + 0.007)

    def taratura(self) -> None:
        """La mano piu' svelta che questo programma segue senza saltare gli angoli: si prova una serpentina, e se non viene come doveva si rallenta."""
        from . import cornice
        self.avanza(cornice.dice("Provo la mano"))
        x0, y0, x1, y1 = self.zona
        passo, largo = max(2, self.segno.spesso - (self.segno.spesso > 2)), min(640, (x1 - x0) * 3 // 5)      # righe lunghe come quelle vere: e' li' che la mano prende velocita' e scappa oltre l'angolo
        x, y = x0 + (x1 - x0 - largo) // 2, y0 + (y1 - y0) // 3
        linee = [occhi.serpentina(x, y, largo, passo), *occhi.trattini(x, y + 7 * passo + 6, largo, passo)]
        linee = linee if linee[-1][0][1] < y1 - 6 else linee[:1]
        prima_di, voti = self.andatura, [0.0, 0.0] if self.lavagna else []      # nel browser il mouse si legge a ogni fotogramma: sotto i 20 millesimi un angolo ogni tanto salta
        for quale in range(len(voti), len(_ANDATURE)):
            self.ferma()
            self.guardia(subito=True)
            self.andatura, self.alzata = quale, _ALZATE[quale]
            self.parcheggia()
            time.sleep(0.1)
            prima = self.pc.foto(self.zona)
            for una in linee:
                self.linea(una)
            self.tratti -= len(linee)
            self.parcheggia()
            voti.append(occhi.come_doveva(prima, self.ferma_immagine(1.5, self.zona, 0.2), linee, self.segno.spesso, self.zona))
            if not self.annulla(prima, self.zona, len(linee)):
                self.persi += 1
            if voti[-1] >= 0.985 or len(voti) > 2 and max(voti) >= 0.95 and max(voti[-2:]) < max(voti[:-2]) + 0.004 or len(voti) > 3 and max(voti[-2:]) < max(voti) - 0.01:
                break
        self.andatura = next(i for i, v in enumerate(voti) if v >= max(voti) - 0.012) if max(voti) > 0.4 else prima_di
        self.alzata = _ALZATE[self.andatura]

    def _punta_piu_grossa(self) -> None:
        """Con questa mano e questa punta non si farebbe in tempo a coprire il foglio? Una punta piu' grossa, e non righe rade col bianco in mezzo."""
        from . import pittore
        if self.vettori or not self.come_colore and not self.quadratini:
            return
        self.im = pittore.senza_grana(self._riquadro()[0])
        pronte, cambio = [[c for c, _, _ in self.quadratini]] if self.quadratini else None, max(0.2, self.cambio)
        for _ in range(2):
            era = self.segno.spesso
            piano = pittore.abbozzo(self.im, max(1, era - (era > 2)) + 1, self._tavole(pronte, cambio, 24))
            if self._tempo([li for s in piano["strati"] for li in s["linee"]]) + len(piano["strati"]) * cambio < self.minuti * 60 * 0.6 or era > 4:
                return
            self.spessore(era * 2)
            self.segno = self.prova(1) or self.segno       # si rimisura: il piano si fa sulla punta che c'e' davvero
            if self.segno.spesso <= era:
                return

    def annulla(self, prima, z: tuple, tratti: int = 1) -> bool:
        """I tratti di prova se ne vanno, e il foglio torna com'era."""
        for _ in range(tratti - 1):
            self.pc.tasti(self.pc.ctrl, "z")
            time.sleep(0.12)
        for volta in range(3):
            if occhi.quanti(occhi.cambiato(prima, self.pc.foto(z))) < 12:
                return True
            self.pc.tasti(self.pc.ctrl, "z")
            time.sleep(0.45 + 0.3 * volta)
        return occhi.quanti(occhi.cambiato(prima, self.pc.foto(z))) < 12

    def prova(self, quale: int = 0, tieni: bool = False) -> occhi.Segno | None:
        """Un tratto di prova sul foglio: che segno lascia? Poi si annulla."""
        self.guardia(subito=True)
        self.parcheggia()
        z, punti = self.zona, occhi.percorso(self.zona, quale)
        prima = self.ferma_immagine(1.5, z, 0.12)
        era, self.andatura = self.andatura, len(_ANDATURE) - 1     # piano, come una persona: a scatti una lavagna lo arrotonda, e non si riconosce
        self.linea(punti)
        self.andatura = era
        self.tratti -= 1
        self.parcheggia()
        visto, ultima = None, None
        for attesa in (0.18, 0.3, 0.6, 0.9):
            time.sleep(attesa)
            ora = self.pc.foto(z)
            segno = occhi.segno(prima, ora, punti, z)
            if segno and segno == visto:
                break
            if not segno and ultima is not None and attesa > 0.5 and occhi.quanti(occhi.cambiato(prima, ora)) < 12:
                break
            visto, ultima = segno, ora
        if not tieni and not self.annulla(prima, z):
            self.pc.tasti("esc")
            time.sleep(0.2)
            self.rimetti and self.rimetti()
            if not self.annulla(prima, z):
                self.persi += 1
        return segno

    # ---- 1. il programma
    def apri(self, programma: str) -> None:
        from . import cornice
        voluto = _piatto(programma)
        lavagna = next((v for k, v in LAVAGNE.items() if k in voluto.replace(" ", "")), None) or (LAVAGNE["excalidraw"] if re.search(r"\blavagna\b|\bwhiteboard\b", voluto) else None)
        sito = lavagna[1] if lavagna else programma.strip() if re.search(r"(?i)^https?://|^(?:www\.)?[\w-]+(?:\.[\w-]+)*\.(?:com|app|net|it|org|io)(?:/|$)", programma.strip()) and voluto != "paint.net" else ""
        prima = self.pc.aperte()
        if sito:
            self.nome, self.lavagna = lavagna[0] if lavagna else re.sub(r"^https?://(?:www\.)?|/.*$", "", sito), True
            self.avanza(cornice.dice("Apro {}", self.nome))
            self.pc.apri_sito(sito)
            time.sleep(2.5)
            self.finestra = self.pc.finestra() or {}
        else:
            app = self._quale(programma)
            self.nome = _bel_nome(app["nome"])
            self.avanza(cornice.dice("Apro {}", self.nome))
            if app.get("numero"):
                self.era_aperto = True
                self.pc.davanti(app["numero"])
            else:
                self.pc.lancia(app)
            self._aspetta_programma(prima, app)
            self.era_aperto = self.era_aperto or self.finestra.get("numero") in prima     # la finestra c'era gia': dentro puo' esserci il lavoro dell'utente
        if not self.finestra:
            raise Errore(f"NON DISEGNATO: {self.nome} non si e' aperto.")
        self.vettori = bool(_VETTORI.search(f"{self.nome} {sito}"))

    def _quale(self, programma: str) -> dict:
        """Il programma nominato, o quello davanti se e' da disegno, o il primo da disegno che c'e' su questo computer."""
        suoi = self.pc.programmi()
        da_disegno = _installati(suoi)
        ci_sono = ", ".join(_bel_nome(a["nome"]) for a in da_disegno[:8])
        qui = "questo Mac" if self.pc.del_mac else "questo computer"
        if programma.strip():
            if _NON_DISEGNA.search(programma) and not disegno.DA_DISEGNO.search(programma):
                raise Errore(f"NON DISEGNATO: «{programma.strip()[:60]}» non e' un programma da disegno, e non l'ho aperto. " + (f"Qui ci sono: {ci_sono}. Se l'utente non ha detto dove, richiama senza «programma»." if ci_sono
                             else "Se l'utente non ha detto dove, richiama senza «programma»."))
            app = self.pc.trova(programma)
            if isinstance(app, list):
                app = min(app, key=lambda a: len(a["nome"]))
            aperta = next((f["numero"] for f in self.pc.finestre() if _e_sua(f, app["nome"] if app else programma)), 0)
            if app or aperta:
                return {"nome": programma.strip(), **(app or {}), "numero": aperta}
            raise Errore(f"NON DISEGNATO: «{programma.strip()}» su {qui} non c'e'. " + (f"Programmi da disegno che ci sono: {ci_sono}. Dillo all'utente e proponigli uno di questi: senza il suo si' "
                         "non usarne un altro." if ci_sono else "Di programmi da disegno non ce n'e' nessuno: proponi all'utente la lavagna Excalidraw nel browser (programma «Excalidraw»), che non va installata."))
        davanti = self.pc.finestra()
        if davanti and not _NON_DISEGNA.search(davanti["app"]) and disegno.DA_DISEGNO.search(f"{davanti['app']} {davanti['titolo'].rsplit(' - ', 1)[-1]}"):
            return {"nome": davanti["app"].removesuffix(".exe") or davanti["titolo"], "numero": davanti["numero"]}
        if not da_disegno:
            raise Errore(f"NON DISEGNATO: su {qui} non c'e' un programma da disegno. Proponi all'utente la lavagna Excalidraw nel browser (programma «Excalidraw»), che non va installata.")
        app = da_disegno[0]
        return {**app, "numero": next((f["numero"] for f in self.pc.finestre() if _e_sua(f, app["nome"])), 0)}

    def _aspetta_programma(self, prima: dict, app: dict) -> None:
        """La sua finestra vera: non la schermata col marchio che si vede mentre carica (GIMP e Krita, la prima volta, anche due minuti)."""
        from . import cornice
        chiave, da, vista, detto, mai = _chiave(app["nome"]), time.time(), (0, 0.0), False, time.time()
        while time.time() < da + 200:
            self.ferma()
            time.sleep(0.4)
            if not detto and time.time() > da + 20:
                detto = True
                self.avanza(cornice.dice("Aspetto che {} finisca di aprirsi", self.nome))
            # Una finestra che c'era gia' dev'essere proprio la sua; a una appena comparsa basta il nome da qualche parte.
            sue = [f for f in self.pc.finestre() if f["numero"] == app.get("numero") or _e_sua(f, app["nome"])
                   or f["numero"] not in prima and chiave in _piatto(f"{f['titolo']} {f['app']}").replace("gnu image", "gimp") and not _NON_SUA.search(f["app"]) and not _NON_DISEGNA.search(f["app"])]
            if sue:
                mai = time.time()
            elif time.time() > max(da + 45, mai + 30):
                break                                   # non si e' aperto, o si e' richiuso da solo
            grandi = sorted((f for f in sue if self._area(f) > 0.05 * self._area({"zona": f["schermo"]})), key=self._area)
            grandi = [f for f in grandi if not self.pc.e_un_cartello(f)] or [f for f in grandi if self._immobile(f)]
            if not grandi:
                vista = (0, 0.0)
            elif vista[0] != grandi[-1]["numero"]:
                vista = (grandi[-1]["numero"], time.time())
            elif time.time() - vista[1] > 1.2:
                self.finestra = grandi[-1]
                if not self._nostra(self.pc.finestra()):
                    self.pc.davanti(self.finestra["numero"])
                    time.sleep(0.4)
                return

    def _immobile(self, f: dict) -> bool:
        """Sembra un cartello, ma sta li' uguale da quindici secondi: e' una finestra fatta a modo suo."""
        ora = self.pc.foto(f["zona"])
        numero, da, prima = self._ferma_da or (0, 0.0, None)
        if numero != f["numero"] or prima.size != ora.size or occhi.quanti(occhi.cambiato(prima, ora)) > 40:
            self._ferma_da = (f["numero"], time.time(), ora)
            return False
        return time.time() - da > 15

    @staticmethod
    def _area(f: dict) -> int:
        a, b, c, d = f["zona"]
        return max(0, c - a) * max(0, d - b)

    def _ingrandisci(self) -> None:
        """A tutto schermo: piu' foglio, e tavolozza e pannelli tutti in vista."""
        self.grande = True
        self.pc.ingrandisci(self.finestra["numero"])
        time.sleep(0.8)
        self.finestra = next((f for f in self.pc.finestre() if f["numero"] == self.finestra["numero"]), self.finestra)

    # ---- 2. il foglio
    def _domanda(self) -> dict | None:
        """La finestrella che il programma ha aperto davanti alla sua finestra grande."""
        f = self.pc.finestra()
        if f and f["numero"] == self.finestra["numero"] and self.anche_dietro:      # rimasta aperta, ma non e' piu' quella dove si scrive
            f = next((w for w in self.pc.finestre() if self._nostra(w) and w["numero"] not in (f["numero"], *self.pannelli)), None)
        if not f or f["numero"] == self.finestra["numero"] or f["numero"] in self.pannelli:
            return None
        a, b, c, d = f["zona"]
        x0, y0, x1, y1 = self.finestra["zona"]
        if self._nostra(f) and (c - a) * (d - b) > 0.55 * (x1 - x0) * (y1 - y0):   # un documento nuovo in una finestra sua
            self.finestra = f
            return None
        return f if self._nostra(f) else None

    def _parole(self, f: dict) -> str:
        nomi = " | ".join(str(e.get("n") or "") for e in self.pc.elementi())
        return nomi if len(nomi) > 30 else nomi + " | " + " | ".join(t for t, _, _ in self.pc.scritte(f["zona"]))

    def prendi_foglio(self) -> None:
        """Un foglio nuovo e vuoto dove il mouse segna. Il lavoro dell'utente non si tocca nemmeno per provare."""
        from . import cornice
        self.avanza(cornice.dice("Prendo un foglio nuovo"))
        chiesti, invii, tentati, fine, chiuse = 0, 0, [], time.time() + 100, {}
        com_era, nuovo, suo = None, False, False
        self.era_aperto = self.era_aperto or not self.lavagna and bool(_SUO_FILE.search(self._titolo()))    # sul Mac un programma riapre da solo i documenti di ieri
        while time.time() < fine:
            self.ferma()
            img = self.ferma_immagine()
            f = self._domanda()
            if f:
                chiuse[f["numero"]] = chiuse.get(f["numero"], 0) + 1
                if chiuse[f["numero"]] > 3:          # non si chiude: e' un pannello del programma
                    self.pannelli.add(f["numero"])
                    self.pc.davanti(self.finestra["numero"])
                    time.sleep(0.4)
                    continue
                parole = self._parole(f)
                if _SALVARE.search(parole):
                    self.pc.tasti("esc")
                    raise Errore(f"NON DISEGNATO: in {self.nome} c'e' un lavoro non salvato, e per avere un foglio nuovo chiede che cosa farne. {self._com_era()} Chiedi all'utente di salvarlo, poi riprova.")
                if chiesti and invii < 3:
                    self.pc.tasti("enter")
                    invii, nuovo = invii + 1, True
                else:
                    self.pc.tasti("esc")
                time.sleep(1.2)
                continue
            if not self.grande:
                self._ingrandisci()
                continue
            if chiesti or not self.era_aperto:
                buoni = [c for c in occhi.fogli(img) if (min(c.colore) >= 238 or chiesti) and c.zona not in tentati and (c.vuoto or self.lavagna)]
                for c in buoni[:2]:
                    if not self.lavagna and not self._libero(c, img, None if nuovo else com_era):
                        suo = True            # niente tratti di prova: si chiede un foglio nuovo, o ci si ferma
                        continue
                    if self._e_un_foglio(c):
                        return self._pronto()
                    if chiesti or self.lavagna:
                        tentati.append(c.zona)
                        if self.attrezzo():
                            return self._pronto()
            if self.lavagna:
                if chiesti >= 5:
                    break
                chiesti += 1          # le lavagne si aprono gia' pronte: si riguarda dopo un attimo
                tentati = []
                time.sleep(2.0)
            elif chiesti < 2:
                self.guardia(subito=True)
                com_era = com_era or self.era_aperto and (self.finestra["numero"], self._titolo(), img) or None
                self.pc.tasti(self.pc.ctrl, "n")
                chiesti += 1
                time.sleep(1.5)
            elif invii < 3:           # la domanda sulle misure puo' stare dentro alla finestra
                self.pc.tasti("enter")
                invii += 1
                time.sleep(1.5)
            else:
                break
        self.foglio = None
        if suo:
            raise Errore(f"NON DISEGNATO: in {self.nome} e' aperto un lavoro dell'utente, e un foglio nuovo non si e' aperto: sul suo non ci disegno. {self._com_era()} Chiedi all'utente di aprire li' un foglio vuoto, poi riprova.")
        raise Errore(f"NON DISEGNATO: in {self.nome} non ho trovato un foglio vuoto su cui il mouse lascia il segno. {self._com_era()} Dillo all'utente, e proponi un altro programma.")

    def _titolo(self) -> str:
        return next((f["titolo"] for f in self.pc.finestre() if f["numero"] == self.finestra["numero"]), "")

    def _libero(self, c: occhi.Foglio, img, com_era: tuple | None) -> bool:
        """Quel foglio e' vuoto davvero? Si guarda ogni punto: le righe sottili, a guardarne uno ogni quattro, sfuggono. E se Ctrl+N non ha cambiato niente («com_era»: il tasto non e' arrivato,
        o qui non esiste) il foglio e' ancora quello dell'utente: va bene solo se e' bianco per intero, non la parte libera di un suo disegno."""
        self._metti_foglio(c)
        self.parcheggia()
        time.sleep(0.15)
        ora = self.pc.foto(self.zona)
        segnati = ora.width * ora.height - occhi.quanti(occhi.simile(ora, c.colore, 60))
        if segnati > max(150, ora.width * ora.height // 1200):
            return False
        if not com_era:
            return True
        numero, titolo, prima = com_era
        if numero != self.finestra["numero"] or titolo != self._titolo() or prima.size != img.size or occhi.quanti(occhi.cambiato(prima.crop(c.zona), img.crop(c.zona))) > 40:
            return True
        x0, y0, x1, y1 = c.zona
        intorno = [img.crop(z).convert("RGB") for z in ((x0 - 12, y0, x0 - 6, y1), (x1 + 6, y0, x1 + 12, y1), (x0, y0 - 12, x1, y0 - 6), (x0, y1 + 6, x1, y1 + 12)) if z[0] >= 0 and z[1] >= 0 and z[2] <= img.width and z[3] <= img.height]
        grigi = lambda q: sum(max(p) - min(p) <= 24 for p in (q.getpixel((i, j)) for i in range(0, q.width, 3) for j in range(0, q.height, 3)))   # noqa: E731
        return segnati <= 40 and min(c.colore) >= 245 and not _SUO_FILE.search(titolo) and not _MODIFICATO.search(titolo) and all(grigi(q) >= 0.8 * len(range(0, q.width, 3)) * len(range(0, q.height, 3)) for q in intorno)

    def _com_era(self, rimasto: bool = False) -> str:
        """«Non ho toccato niente» si dice solo se i tratti di prova se ne sono andati davvero."""
        return ("Sul foglio pero' e' rimasto un mio tratto di prova che non si e' annullato: dillo all'utente, si toglie con Ctrl+Z o chiudendo senza salvare." if rimasto or self.persi
                else "Non ho toccato niente.")

    def _pronto(self) -> None:
        self._allarga()
        self._mai_sopra(self._riquadro()[1])

    def _mai_sopra(self, dove: tuple) -> None:
        """Una lavagna si riapre com'era l'ultima volta: se li' c'e' un disegno dell'utente Jack si ferma. Le scritte di benvenuto invece se ne vanno col primo tratto."""
        altro = lambda: occhi.simile(self.pc.foto(dove), self.foglio.colore, 60)   # noqa: E731
        tanti = (dove[2] - dove[0]) * (dove[3] - dove[1]) - 40
        if not self.lavagna or occhi.quanti(altro()) > tanti:
            return
        prima, punti = self.pc.foto(self.zona), occhi.percorso(self.zona, 1)
        self.prova(1, True)
        resta, k = altro(), self.segno.spesso // 2 + 8
        resta.paste(255, (min(x for x, _ in punti) - dove[0] - k, min(y for _, y in punti) - dove[1] - k, max(x for x, _ in punti) - dove[0] + k, max(y for _, y in punti) - dove[1] + k))
        tolto = self.annulla(prima, self.zona)
        if occhi.quanti(resta) <= tanti:
            raise Errore(f"NON DISEGNATO: sulla lavagna di {self.nome} c'e' gia' un disegno, e non ci disegno sopra. {self._com_era(not tolto)} Chiedi all'utente di svuotarla, poi riprova.")

    def _metti_foglio(self, c: occhi.Foglio) -> None:
        a, b = self.finestra["zona"][:2]
        x0, y0, x1, y1 = c.zona
        self.foglio, self.zona = c, (a + x0 + 4, b + y0 + 4, a + x1 - 4, b + y1 - 4)   # sul bordo certi programmi afferrano il foglio invece di disegnare

    def _allarga(self) -> None:
        """Si riguarda dov'e' libero: un avviso che copriva il foglio adesso e' chiuso, e su una lavagna le scritte di benvenuto se ne vanno col primo tratto e compaiono i pannelli dell'attrezzo."""
        era, zona, segno = self.foglio, self.zona, self.segno
        grande = lambda z: (z[2] - z[0]) * (z[3] - z[1])   # noqa: E731
        for c in occhi.fogli(self.ferma_immagine())[:2]:
            if max(abs(a - b) for a, b in zip(c.colore, era.colore)) <= 3 and c.zona != era.zona and (self.lavagna or grande(c.zona) > 1.15 * grande(era.zona)):
                self._metti_foglio(c)
                self.segno = self.prova(1)
                if self.segno:
                    return
        self.foglio, self.zona, self.segno = era, zona, segno

    def _e_un_foglio(self, c: occhi.Foglio) -> bool:
        self._metti_foglio(c)
        self.segno = self.prova()
        return bool(self.segno) and self.segno.pieno >= 0.55 or bool(self.segno) and self.attrezzo()

    # ---- 3. l'attrezzo
    def attrezzo(self) -> bool:
        """Matita o pennello, provati uno per uno finche' uno segna con un tratto pieno. True se alla fine il mouse segna."""
        from . import cornice
        self.avanza(cornice.dice("Cerco la matita"))
        migliore, come = self.segno, self.rimetti
        prove = [(lambda x=x, y=y: self.pc.clic(x, y)) for x, y in self._per_nome()]
        prove += [(lambda t=t: self.pc.tasti(t)) for t in _TASTI]
        for prendi in prove:
            self.ferma()
            self.guardia(subito=True)
            prendi()
            time.sleep(0.45)
            if self._domanda():                      # quel tasto apriva altro
                self.pc.tasti("esc")
                time.sleep(0.4)
                continue
            s = self.prova(1)
            if s and (not migliore or s.pieno > migliore.pieno + 0.1):
                migliore, come = s, prendi
                if s.pieno >= 0.7:
                    break
        if not migliore:
            return False
        if come and come is not self.rimetti:
            come()
            time.sleep(0.3)
        self.segno, self.rimetti = migliore, come
        return True

    def _per_nome(self, regole: tuple = (_MATITA, _PENNELLO, _PENNA)) -> list[tuple[int, int]]:
        voci, fuori = [e for e in self.pc.elementi() if e.get("t") in _TIPI and 2 < len(str(e.get("n") or "")) <= 48], []
        for regola in regole:
            for e in voci:
                n = str(e["n"])
                if re.search(regola, n, re.I) and not _NON_ATTREZZO.search(n) and not self._nel_foglio(e["x"], e["y"]) and (e["x"], e["y"]) not in fuori:
                    fuori.append((e["x"], e["y"]))
        return fuori[:6]

    def _tendina(self, e: dict) -> bool:
        """Un campo piccolo in mezzo al foglio: sta in una tendina che gli si e' aperta sopra."""
        z = e.get("z")
        return bool(z) and e.get("t") != "Document" and z[2] - z[0] < 360 and z[3] - z[1] < 60

    def _nel_foglio(self, x: int, y: int) -> bool:
        x0, y0, x1, y1 = self.zona
        return x0 <= x < x1 and y0 <= y < y1

    # ---- 4. quanto e' grosso il tratto
    def spessore(self, voluto: int) -> None:
        """Porta il tratto vicino a «voluto» pixel, se qui si puo': col campo che lo dice, poi coi tasti [ e ]."""
        va_bene = lambda s: s and voluto * 0.6 <= s.spesso <= voluto * 1.7   # noqa: E731
        if va_bene(self.segno):
            return
        for e in self.pc.elementi():
            if e.get("t") in ("Edit", "ComboBox", "Spinner") and _GROSSO.search(str(e.get("n") or "")) and not self._nel_foglio(e["x"], e["y"]):
                adesso = re.search(r"\d+(?:[.,]\d+)?", str(e.get("v") or ""))
                quanto = voluto / max(1, self.segno.spesso) * float(adesso[0].replace(",", ".")) if adesso else voluto
                self.pc.clic(e["x"], e["y"], 2)
                self.pc.tasti(self.pc.ctrl, "a")
                self.pc.scrivi(str(max(1, round(quanto))))
                self.pc.tasti("enter")
                time.sleep(0.4)
                self.rimetti and self.rimetti()
                s = self.prova(2)
                if self._domanda() or not s or max(abs(a - b) for a, b in zip(s.colore, self.segno.colore)) > 60:     # quel campo qui fa altro: si torna com'era
                    self._chiudi_domande()
                    self.segno = self.prova(2) or self.segno
                    break
                self.segno = s
                if va_bene(s):
                    return
                break
        if voluto > self.segno.spesso:
            for e in [e for e in self.pc.elementi() if e.get("t") in _TIPI and _GROSSI.search(str(e.get("n") or "")) and not self._nel_foglio(e["x"], e["y"])][:3]:
                self.pc.clic(e["x"], e["y"])
                time.sleep(0.3)
                s, era = self.prova(1), self.segno.spesso
                self.segno = s or self.segno
                if va_bene(s) or s and s.spesso > era * 1.5:
                    return
        for meno, piu in (("[", "]"), ("-", "+")):
            if self._coi_tasti(meno, piu, voluto, va_bene):
                return
        if self.segno.spesso * 2 < voluto:           # una matita da un pixel: meglio un pennello
            self._piu_grosso(voluto)

    def _coi_tasti(self, meno: str, piu: str, voluto: int, va_bene) -> bool:
        """I tasti che in quasi tutti i programmi cambiano la punta. True = adesso va bene. Se invece ingrandiscono la vista si torna indietro."""
        passo = 1.0
        for giro in range(5):
            era = self.segno.spesso
            tasto, contrario = (meno, piu) if era > voluto else (piu, meno)
            volte = min(6, max(1, abs(era - voluto))) if not giro else max(1, min(40, round(abs(era - voluto) / passo)))
            self.parcheggia()
            prima = self.tutta()
            for _ in range(volte):
                self.pc.tasti(tasto)
                time.sleep(0.02)
            time.sleep(0.3)
            mosso = occhi.quanti(occhi.cambiato(prima, self.tutta()))
            if not mosso and not giro:              # nemmeno un numero e' cambiato: qui quei tasti non fanno niente
                return False
            if mosso > 0.02 * prima.width * prima.height:
                for _ in range(volte):              # si e' mosso il foglio: qui quei tasti fanno altro
                    self.pc.tasti(contrario)
                    time.sleep(0.02)
                time.sleep(0.4)
                return False
            s = self.prova(giro % 4)
            if not s:
                self.pc.tasti(contrario)
                return False
            self.segno = s
            if va_bene(s):
                return True
            if s.spesso == era and giro:
                return False
            passo = max(0.05, abs(s.spesso - era) / volte)
        return True

    def _piu_grosso(self, voluto: int) -> None:
        """Gli altri attrezzi, se uno segna piu' grosso."""
        era, migliore, come, stesso = self.segno, self.segno, None, self.rimetti
        prove = [(lambda x=x, y=y: self.pc.clic(x, y)) for x, y in self._per_nome((_PENNELLO, _PENNA))]
        for prendi in [*prove, lambda: self.pc.tasti("b")]:
            self.ferma()
            prendi()
            time.sleep(0.4)
            if self._domanda():
                self.pc.tasti("esc")
                time.sleep(0.3)
                continue
            s = self.prova(1)
            lontano = lambda q: max((q.spesso / voluto) ** 2, voluto / q.spesso)   # noqa: E731 - troppo grosso perde i particolari, troppo sottile solo tempo
            if s and s.pieno >= 0.55 and lontano(s) < lontano(migliore):
                migliore, come = s, prendi
                if s.spesso * 2 >= voluto:
                    break
            elif s and s.spesso == era.spesso:       # e' quello di prima: se nessuno e' meglio si torna a lui
                stesso = stesso or prendi
        come = come or stesso
        if come:
            come()
            time.sleep(0.3)
        self.segno, self.rimetti = self.prova(2) or migliore, come

    # ---- 5. i colori
    def colori(self) -> None:
        """La strada migliore che qui funziona, provata con un tratto."""
        from . import cornice
        self.avanza(cornice.dice("Guardo quali colori ci sono"))
        self.pannelli |= {f["numero"] for f in self.pc.finestre() if self._nostra(f)} - {self.finestra["numero"]}
        self.anche_dietro = True           # da qui una finestra in piu' e' quella dei colori
        if self._col_codice():
            return
        self._coi_quadratini()

    def _col_codice(self) -> bool:
        """Una finestra (o una tendina) dei colori con un campo dove si scrive il codice, o almeno coi suoi quadratini."""
        img, z = self.tutta(), self.finestra["zona"]
        el, fine, tendina = self.pc.elementi(), time.time() + 60, None
        posti: list[tuple] = [(None, 1)] if self._campo(el) else []
        nomi = [(e["x"], e["y"]) for e in el if e.get("t") in _TIPI and _COLORE.search(str(e.get("n") or "")) and not self._nel_foglio(e["x"], e["y"])][:3]
        a_vista = [(z[0] + x, z[1] + y) for x, y in occhi.campioni(img, self.segno.colore, self._foglio_in_foto())[:3]]
        altro = [(e["x"], e["y"]) for e in el if e.get("t") in _TIPI and _ALTRO.search(str(e.get("n") or "")) and not self._nel_foglio(e["x"], e["y"])][:1]
        posti += [(p, 1) for p in dict.fromkeys(altro + nomi + a_vista)] + [(p, 2) for p in dict.fromkeys(a_vista + nomi)]
        for posto, volte in posti:
            if time.time() > fine:
                break
            self.ferma()
            self.guardia(subito=True)
            prima = self.tutta()
            if posto:
                self.pc.clic(*posto, volte)
                time.sleep(0.9)
            visti, piu = self.pc.elementi(), None
            campo = self._campo(visti) or self._campo_a_vista()
            apre, sua = None if posto in altro else posto, self._domanda()
            if not campo and posto:
                voci = [] if tendina else self._quadratini_nuovi(prima)
                tendina = tendina or voci and (posto, volte, voci, self._ok(visti) if sua else None, sua and sua["zona"][:2])
                erano = {(e["x"], e["y"], e.get("n")) for e in el}
                piu = self._nuovo_colore([e for e in visti if (e["x"], e["y"], e.get("n")) not in erano])
                if piu and self._premi_nuovo(piu):
                    visti = self.pc.elementi()
                    campo = self._campo(visti) or self._campo_a_vista()
            if campo and self._prova_codice({"apre": apre, "volte": volte, "tendina": bool(apre) and not sua, "angolo": sua and sua["zona"][:2], "piu": piu, **campo}):
                return True
            self._chiudi_domande()
        a_vista = max(map(len, occhi.tavolozze(self.tutta(), self._foglio_in_foto())), default=0)
        if tendina and len(tendina[2]) > a_vista * 1.5:
            self.apre, self.quadratini = (*tendina[:2], *tendina[3:]), tendina[2]
            if self._quadratini_buoni():
                return True
            self.apre, self.quadratini = None, []
        return False

    def _nuovo_colore(self, visti: list[dict]) -> tuple | None:
        """Una finestrella coi soli colori pronti ha quasi sempre un «+» (Colore nuovo, Personalizzato): il campo del codice sta li' dietro. (nome, spostamento)"""
        for e in sorted(visti, key=lambda e: e.get("t") not in _TIPI):
            if _NUOVO_COLORE.search(str(e.get("n") or "")):
                return (e["n"], 0, 0) if e.get("t") in _TIPI else (e["n"], round((e["z"][0] - e["z"][2]) / 2) + 24, 37) if e.get("z") else None     # la scritta sola: il «+» e' la' sotto
        return None

    def _premi_nuovo(self, piu: tuple) -> bool:
        e = next((e for e in self.pc.elementi() if e.get("n") == piu[0]), None)
        if e:
            self.pc.clic(e["x"] + piu[1], e["y"] + piu[2])
            time.sleep(0.5)
        return bool(e)

    def _foglio_in_foto(self) -> tuple:
        a, b = self.finestra["zona"][:2]
        return self.zona[0] - a, self.zona[1] - b, self.zona[2] - a, self.zona[3] - b

    def _prova_codice(self, come: dict) -> bool:
        """Scrive un colore mai visto e guarda se il tratto esce di quel colore. Come si chiude la finestra dei colori cambia da programma a programma: si prova."""
        if not self._campo_vero(come):
            self._ritrova()
            return False
        self._chiudi_domande()
        for chiudi in ((), ("esc",), ("esc", "attrezzo"))[1 if come["tendina"] else 0:]:    # una tendina rimasta aperta coprirebbe un pezzo del foglio
            self.come_colore = {**come, "chiudi": chiudi}
            for voluto in ((0x90, 0x20, 0x40), (0x20, 0x80, 0x90)):     # codici fatti di sole cifre: se finissero nel posto sbagliato le lettere sono comandi (in paint.net la E e' la gomma)
                da = time.time()
                self.in_mano = None
                if not self.prendi_colore(voluto):
                    break
                self.cambio = time.time() - da
                s = self.prova(3)
                if not s or max(abs(a - b) for a, b in zip(s.colore, voluto)) > 26:
                    break
            else:
                self.segno = s
                return True
        self.come_colore = None
        self._ritrova()
        return False

    def _campo_vero(self, come: dict) -> bool:
        """Con un clic e «seleziona tutto» quel campo si accende? Certi programmi elencano anche i campi di un pannello chiuso."""
        x, y = come.get("campo") or come["tre"][0]
        z = (x - 160, y - 11, x + 50, y + 11)
        prima = self.pc.foto(z)
        self.pc.clic(x, y, 2)
        self.pc.tasti(self.pc.ctrl, "a")
        time.sleep(0.2)
        return occhi.quanti(occhi.cambiato(prima, self.pc.foto(z))) > 25

    def _ritrova(self) -> None:
        """Dopo un tentativo andato male il mouse segna ancora come prima? Se no si riprende l'attrezzo."""
        self._chiudi_domande()
        s = self.prova(2)
        if not s or s.pieno < self.segno.pieno - 0.25 or max(abs(a - b) for a, b in zip(s.colore, self.segno.colore)) > 60:
            self.attrezzo()

    def _quadratini_nuovi(self, prima) -> list[tuple]:
        """I quadratini comparsi con quel clic: una tendina."""
        dopo, z = self.tutta(), self.finestra["zona"]
        dove = occhi.cambiato(prima, dopo).getbbox()
        gruppi = occhi.tavolozze(dopo.crop(dove)) if dove else []
        return [(c, z[0] + dove[0] + x, z[1] + dove[1] + y) for c, x, y in gruppi[0]] if gruppi else []

    def _chiudi_domande(self) -> None:
        for volta in range(4):
            if volta and (f := self._domanda()):       # una finestrella che non sente Esc si chiude dalla X
                self.pc.davanti(f["numero"])
                volta > 1 and self.pc.chiudi_finestra(f["numero"])
            self.pc.tasti("esc")
            time.sleep(0.35)
            if not self._domanda():
                break
        if self.rimetti:
            self.rimetti()
            time.sleep(0.2)

    def _campo(self, el: list[dict]) -> dict | None:
        """Il campo del codice (o i tre numeri) fra quelli che la finestra dice di avere."""
        sopra = bool(self._domanda())      # una finestrella: di solito copre il foglio, e li' sotto non si clicca sul disegno
        campi = [e for e in el if e.get("t") in ("Edit", "ComboBox", "Spinner", "Document") and not e.get("p") and (sopra or not self._nel_foglio(e["x"], e["y"]) or self._tendina(e))]
        ok = self._ok(el)
        for e in campi:
            nome, valore, x = str(e.get("n") or "").strip(), str(e.get("v") or "").strip(), e["x"]
            if _NOME_CODICE.search(nome) and re.search(r"[0-9a-fA-F]{6}$", nome) and e.get("z"):   # letto guardando: etichetta e campo tutt'uno
                x = round(e["z"][0] + 0.86 * (e["z"][2] - e["z"][0]))
            if _CODICE.fullmatch(valore) or _NOME_CODICE.search(nome):
                return {"campo": (x, e["y"]), "cancelletto": valore.startswith("#"), "ok": ok}
        tre = [next(((e["x"], e["y"]) for e in campi if re.search(r, str(e.get("n") or ""))), None) for r in _RGB]
        return {"tre": tre, "ok": ok} if all(tre) else None

    def _ok(self, el: list[dict]) -> tuple | None:
        """Il pulsante che dice «va bene»: fra gli elementi della finestrella, o letto guardandola."""
        detti = sorted((e for e in el if _OK.search(str(e.get("n") or ""))), key=lambda e: e.get("t") not in ("Button", "SplitButton"))
        if detti:
            return detti[0]["x"], detti[0]["y"]
        f = self._domanda()
        if not f:
            return None
        a, b, c, d = f["zona"]
        for z in (f["zona"], (a, (b + d) // 2, c, d), (a + 6, b + 6, c - 6, d - 6), (a, b + 3 * (d - b) // 4, c, d - 3), (a, b, c, b + (d - b) // 4)):    # due lettere sole: si leggono a seconda del ritaglio
            if letto := next(((x, y) for t, x, y in self.pc.scritte(z) if _OK.search(t)), None):
                return letto
        acceso = occhi.pulsante_acceso(self.pc.foto(f["zona"]))
        return acceso and (a + acceso[0], b + acceso[1])

    def _campo_a_vista(self) -> dict | None:
        """Un programma che non dice i suoi campi: si legge la finestra, e il campo e' dove c'e' scritto un codice di colore."""
        f = self.pc.finestra()
        if not f:
            return None
        scritte, sopra = self.pc.scritte(f["zona"]), bool(self._domanda())
        for t, x, y in scritte:
            netto = t.strip().replace(" ", "")
            if (sopra or not self._nel_foglio(x, y)) and (netto == "#codice" or _CODICE.fullmatch(netto) and (re.search(r"\d", netto) or netto.startswith("#"))):
                ok = next(((a, b) for s, a, b in scritte if _OK.search(s)), None)
                return {"campo": (x, y), "cancelletto": netto.startswith("#") and netto != "#codice", "ok": ok}
        return None

    def _scrivi_colore(self, c: tuple) -> bool:
        """Il colore con la strada trovata. False se la finestra dei colori non si e' aperta."""
        come = self.come_colore
        if come.get("apre"):
            come = self._aperta(come)
            if not come:
                return False
        codice = "%02x%02x%02x" % tuple(c)
        for (x, y), testo in ([(come["campo"], ("#" if come.get("cancelletto") else "") + codice)] if come.get("campo") else zip(come["tre"], map(str, c))):
            self.pc.clic(x, y, 2)
            time.sleep(0.05)
            self.pc.tasti(self.pc.ctrl, "a")
            self.pc.scrivi(testo)
            time.sleep(0.05)
        self.pc.tasti("enter")
        time.sleep(0.25)
        if come.get("apre") and self._domanda():      # Invio ha preso il codice ma la finestra e' ancora li'
            if come.get("ok"):
                self.pc.clic(*come["ok"])
            elif self.pc.del_mac:
                self.pc.tasti("enter")
            else:                                     # l'OK non si legge: la sua lettera sottolineata, e se no Invio
                self.pc.tasti("alt", "o")
                time.sleep(0.25)
                self._domanda() and self.pc.tasti("enter")
            time.sleep(0.3)
            if f := self._domanda():
                self.pc.tasti("esc")
                time.sleep(0.25)
                if self._domanda():
                    self.pc.chiudi_finestra(f["numero"])
                    time.sleep(0.25)
        return True

    def _aperta(self, come: dict) -> dict | None:
        """La finestrella (o la tendina) dei colori c'e', e dove sono adesso i suoi pezzi? None = non c'e': quelle cifre finirebbero sul foglio, dove sono comandi."""
        for _ in range(3):
            if come.get("piu") and not self._campo(self.pc.elementi()):
                self._premi_nuovo(come["piu"])
            if come["tendina"]:                    # quando ci sono i colori gia' usati il campo scende
                if campo := self._campo(self.pc.elementi()) or self._campo_a_vista():
                    return {**come, **campo, "ok": campo.get("ok") or come.get("ok")}
            elif f := self._domanda():
                if (self.pc.finestra() or f)["numero"] != f["numero"]:
                    self.pc.davanti(f["numero"])
                    time.sleep(0.3)
                x, y = self._spostata(come.get("angolo"))
                piu = lambda q: q and (q[0] + x, q[1] + y)   # noqa: E731
                return {**come, "campo": piu(come.get("campo")), "tre": [piu(q) for q in come.get("tre") or ()], "ok": piu(come.get("ok"))}
            time.sleep(0.35)
        return None

    def _spostata(self, angolo: tuple | None) -> tuple[int, int]:
        """Di quanto la finestrella dei colori si e' aperta piu' in la' della prima volta."""
        f = self._domanda()
        return (f["zona"][0] - angolo[0], f["zona"][1] - angolo[1]) if f and angolo else (0, 0)

    def _coi_quadratini(self) -> bool:
        """I quadratini della tavolozza che si vedono."""
        z = self.finestra["zona"]
        for gruppo in occhi.tavolozze(self.tutta(), self._foglio_in_foto())[:3]:
            self.quadratini = [(c, z[0] + x, z[1] + y) for c, x, y in gruppo]
            if self._quadratini_buoni():
                return True
        self.quadratini = []
        return False

    def _quadratini_buoni(self) -> bool:
        """Se ne provano due, fra i piu' accesi: il tratto esce di quel colore?"""
        accesi = sorted(self.quadratini, key=lambda v: min(v[0]) - max(v[0]))
        for c, _, _ in (accesi[0], accesi[len(accesi) // 3]):
            self.ferma()
            self.in_mano, da = None, time.time()
            self.prendi_colore(c)
            self.cambio = time.time() - da
            time.sleep(0.2)
            s = self.prova(3)
            if not s or max(abs(a - b) for a, b in zip(s.colore, c)) > 30:
                self.in_mano = None
                return False
        self.segno = s
        return True

    def prendi_colore(self, c: tuple) -> bool:
        """Da qui in poi si segna con quel colore. False se la finestra dei colori non si apre."""
        if c == self.in_mano:
            return True
        self.guardia(subito=True)
        if self.pc.toccato():
            self.aspetta_utente()
        if self.come_colore:
            come = self.come_colore
            for volta in range(3):
                if come.get("apre"):
                    self.pc.clic(*come["apre"], come["volte"])
                    time.sleep(0.45)
                if self._scrivi_colore(c):
                    break
                self._chiudi_domande()
            else:
                return False
            if "esc" in come["chiudi"]:
                self.pc.tasti("esc")
                time.sleep(0.2)
            if "attrezzo" in come["chiudi"] and self.rimetti:
                self.rimetti()
                time.sleep(0.15)
        elif self.quadratini:
            _, x, y = min(self.quadratini, key=lambda q: sum(abs(a - b) for a, b in zip(q[0], c)))
            dx = dy = 0
            if self.apre:
                self.pc.clic(*self.apre[0], self.apre[1])
                time.sleep(0.4)
                dx, dy = self._spostata(self.apre[3])
            self.pc.clic(x + dx, y + dy)
            time.sleep(0.08)
            if self.apre:
                time.sleep(0.1)
                self.pc.clic(self.apre[2][0] + dx, self.apre[2][1] + dy) if self.apre[2] else self.pc.tasti("esc")
                time.sleep(0.25)
        self.in_mano = c
        return True

    # ---- 6. dipingere
    def _riquadro(self) -> tuple:
        """L'immagine a misura, e dove va a finire sullo schermo."""
        x0, y0, x1, y1 = self.zona
        if self.vettori:                   # pochi tratti: un disegno grande quanto basta, nel mezzo
            largo, alto = min(x1 - x0, max(640, 80 * self.segno.spesso)), min(y1 - y0, max(480, 60 * self.segno.spesso))
            x0, y0 = (x0 + x1 - largo) // 2, (y0 + y1 - alto) // 2
            x1, y1 = x0 + largo, y0 + alto
        im, (dx, dy, w, h) = disegno.adatta(self.originale, x1 - x0, y1 - y0)
        return im, (x0 + dx, y0 + dy, x0 + dx + w, y0 + dy + h)

    def dipingi(self) -> None:
        from . import cornice, pittore
        im, self.dove = self._riquadro()
        self._mai_sopra(self.dove)
        self.dipinge = True
        self.im, self.bianco = pittore.senza_grana(im), self.pc.foto(self.dove)
        self.cella = max(1, self.segno.spesso - (self.segno.spesso > 2))
        self.inizio = time.time() - self.fermo
        if not self.come_colore and not self.quadratini:
            self.avanza(cornice.dice("Disegno con un colore solo"))
            return self._tratteggia()
        pronte = [[c for c, _, _ in self.quadratini]] if self.quadratini else None
        cambio = max(0.2, self.cambio)
        self.avanza(cornice.dice("Faccio l'abbozzo"))
        self.velocita = 1.0
        if self.vettori:
            piano = self._leggero(self._tavole(pronte, cambio, 16))
            self._strati(piano, "Disegno")
            return None
        # Le macchie grandi: il foglio c'e' gia' tutto. Quello che e' venuto male lo vede il giro dei particolari, che parte da com'e' il foglio davvero.
        grosso = self._abbozzo(pronte, cambio)
        linee = [li for s in grosso["strati"] for li in s["linee"]]
        self.velocita = max(1.0, self._tempo(linee) / max(0.1, pittore.durata(grosso, 0, 1.0, 0.0)))
        self._strati(grosso, "Faccio l'abbozzo", False)
        self.abbozzato = True
        resta = self.minuti * 60 - self._passati()
        if resta > 25:
            self.avanza(cornice.dice("Guardo i particolari della foto"))
            piano = self._piano(pronte, cambio, resta)
            if piano["strati"]:
                self._strati(piano, "Dipingo i particolari")
        return None

    def _tavole(self, pronte, cambio: float, massimo: int) -> list:
        """I colori per le macchie grandi: quelli che ci sono, o tanti quanti se ne possono mettere in un quarto del tempo."""
        from . import pittore
        return pronte or [pittore.tavolozza(self.im, max(8, min(massimo, int(self.minuti * 15 / cambio))))]

    def _abbozzo(self, pronte, cambio: float) -> dict:
        from . import pittore
        tavole, passo = self._tavole(pronte, cambio, 24), self.cella + 1
        while True:
            piano = pittore.abbozzo(self.im, passo, tavole)
            serve = self._tempo([li for s in piano["strati"] for li in s["linee"]]) + len(piano["strati"]) * cambio
            if serve < self.minuti * 60 * 0.6 or passo > 2 * self.segno.spesso:
                return piano
            passo = round(passo * 1.4) + 1          # la mano qui e' lenta: righe piu' rade

    def _passati(self) -> float:
        return time.time() - self.inizio - self.fermo

    def _leggero(self, pronte) -> dict:
        """Per le lavagne: caselle piu' larghe finche' le linee sono poche."""
        from . import pittore
        cella = max(4, self.cella + 1)
        while True:
            piano = pittore.abbozzo(self.im, cella, pronte)
            if piano["alzate"] <= 420 or cella >= 40:
                return piano
            cella = round(cella * 1.3) + 1

    def _piano(self, pronte, cambio: float, resta: float) -> dict:
        from . import pittore
        livello = self.livello
        vero = pittore.LIVELLI[livello]
        minuti = resta / 60
        try:   # i minuti che restano davvero, non quelli di Paint
            pittore.LIVELLI[livello] = vero._replace(promessi=minuti, minuti=minuti * 1.15, finestra=min(vero.finestra, 72 if self.come_colore else 250))
            return pittore.piano(self.im, self._foglio(), livello, self.velocita, self.cella, pronte, cambio)
        finally:
            pittore.LIVELLI[livello] = vero

    def _foglio(self):
        self.guardia(subito=True)
        self.parcheggia()
        return self.ferma_immagine(3.0, self.dove, 0.12)

    def _strati(self, piano: dict, frase: str, rifai: bool = True) -> None:
        """I colori del piano uno dopo l'altro; ogni pochi si riguarda il foglio, e quello che manca si ripassa piu' piano («rifai»)."""
        from . import cornice
        strati, x, y = piano["strati"], *self.dove[:2]
        tempo, limite, visti = self._passati(), self.minuti * 60 * 1.25, 0
        for i, s in enumerate(strati):
            self.ferma()
            if self._passati() > limite:
                self.note.append("mi sono fermato al tempo massimo")
                break
            c = tuple(int(s["colore"][k:k + 2], 16) for k in (1, 3, 5))
            if not self.prendi_colore(c):
                self.guardia(subito=True)             # si e' chiuso il programma? Allora lo dice lui
                if self.abbozzato:
                    self.note.append("sui particolari mi sono fermato prima: la finestra dei colori non si apriva piu'")
                    break
                raise Errore(f"Ho cominciato a disegnare in {self.nome}, ma la finestra dei colori non si apre piu': mi sono fermato, e il disegno e' a meta'.")
            self.usati.add(c)
            for linea in s["linee"]:
                self.linea([(x + a, y + b) for a, b in linea])
            fatto = (self._passati() - tempo)
            self.avanza(f"{cornice.dice(frase)}: {round(100 * (i + 1) / len(strati))}%" + (f", {disegno._quanto_manca(fatto / (i + 1) * (len(strati) - i - 1))}" if i > 2 else ""))
            if i - visti >= 6 or i == len(strati) - 1 or i == 0:
                self._ripassa(piano, visti, i + 1, rifai)
                visti = i + 1

    def _ripassa(self, piano: dict, da: int, a: int, rifai: bool = True) -> None:
        """Gli strati da «da» ad «a» si vedono sul foglio? Dove passa ogni linea ci dev'essere il suo colore, o quello di uno strato dopo: i pezzi che mancano, e solo quelli, si rifanno."""
        x, y = self.dove[:2]
        strati = piano["strati"][da:a]
        colori = [tuple(int(s["colore"][k:k + 2], 16) for k in (1, 3, 5)) for s in strati]
        for volta in range(2):
            foglio, rifare, tutti, persi = self._foglio(), [], 0, 0
            for n, s in enumerate(strati):
                pezzi, mancano, erano = [], 0, tutti
                for linea in s["linee"]:
                    quanti, vuoti, suoi = self._mancano(foglio, linea, colori[n:])
                    tutti, mancano = tutti + quanti, mancano + vuoti
                    # Su una lavagna ogni tratto in piu' la rallenta: li' si rifanno solo i pezzi lunghi, quelli che lasciano un buco.
                    pezzi += [q for q in suoi if not self.vettori or sum(max(abs(a - c), abs(b - d)) for (a, b), (c, d) in zip(q, q[1:])) >= 20 * self.segno.spesso]
                persi += mancano
                if pezzi if self.vettori else mancano >= (max(12, 0.01 * (tutti - erano)) if self.cambio > 0.8 else 2):     # per due puntini non si riapre la finestra dei colori
                    rifare.append((n, pezzi))
            if persi > tutti * 0.6 and tutti > 12:       # non e' un pezzo perso: l'attrezzo o il colore non sono piu' quelli
                if volta:
                    if da == 0:
                        raise Errore(f"Ho cominciato a disegnare in {self.nome}, ma i colori sul foglio non vengono come devono: mi sono fermato.")
                    return
                self.rimetti and self.rimetti()
                self.in_mano = None
            elif not rifare or not rifai or self.vettori and volta:
                return
            if persi > tutti * 0.04 and not self.vettori:
                self.andatura, self.alzata = min(len(_ANDATURE) - 1, self.andatura + 1), min(0.1, self.alzata * 1.5)
            era, self.andatura = self.andatura, max(self.andatura, 2)
            for n, pezzi in rifare:
                self.ferma()
                if not self.prendi_colore(colori[n]):
                    self.guardia(subito=True)
                    break
                for linea in pezzi:
                    self.linea([(x + q, y + r) for q, r in linea])
            self.andatura = era

    def _mancano(self, foglio, linea: list, buoni: list) -> tuple[int, int, list]:
        """(punti guardati, punti senza colore, i pezzi di linea da rifare)."""
        p, (w, h), passo = foglio.load(), foglio.size, max(2, self.cella)
        intorno = ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0)) if self.segno.spesso <= 3 else ((0, 0),)      # una riga sottile puo' cadere un pixel piu' in la'
        giusto = lambda q: any(0 <= q[0] + i < w and 0 <= q[1] + j < h and any(max(abs(m - v) for m, v in zip(p[q[0] + i, q[1] + j], b)) <= 46 for b in buoni) for i, j in intorno)   # noqa: E731
        punti = [linea[0]]
        for (a, b), (c, d) in zip(linea, linea[1:]):
            n = max(1, round(max(abs(c - a), abs(d - b)) / passo))
            punti += [(round(a + (c - a) * k / n), round(b + (d - b) * k / n)) for k in range(1, n + 1)]
        pezzi, aperto, vuoti = [], [], 0
        for q in punti:
            if not giusto(q):
                vuoti += 1
                aperto.append(q)
            elif aperto:
                pezzi.append(_dritto(aperto))
                aperto = []
        return len(punti), vuoti, pezzi + ([_dritto(aperto)] if aperto else [])

    def _tratteggia(self) -> None:
        """Una penna sola: le ombre sono righe piu' fitte."""
        from . import cornice, pittore
        cella = max(2, self.cella + 1, round(self.im.width / (150 if self.vettori else 260)))
        w, h = max(1, self.im.width // cella), max(1, self.im.height // cella)
        linee = [li for li in pittore.pezzi(occhi.tratteggio(self.im, w, h))]
        x, y = self.dove[0] + cella // 2, self.dove[1] + cella // 2
        for i, linea in enumerate(linee):
            self.ferma()
            if self._passati() > self.minuti * 75:
                self.note.append("mi sono fermato al tempo massimo")
                break
            self.linea([(x + a * cella, y + b * cella) for a, b in linea])
            if i % 25 == 0:
                self.avanza(f"{cornice.dice('Disegno')}: {round(100 * i / len(linee))}%")

    # ---- 7. com'e' andata
    def giudizio(self, inizio: float) -> str:
        from . import colori, cornice
        cornice.frecce(None)
        visto = self._foglio()
        solo = not self.come_colore and not self.quadratini
        voluto = self.im.convert("L").convert("RGB") if solo else self.im
        quanto = occhi.somiglia(visto.convert("L").convert("RGB") if solo else visto, voluto, self.bianco)
        if occhi.quanti(occhi.cambiato(self.bianco, visto)) < 0.01 * visto.width * visto.height:
            raise Errore(f"NON DISEGNATO: ho mosso il mouse sul foglio di {self.nome}, ma sul foglio non si vede niente.")
        secondi = int(time.time() - inizio)
        buf = io.BytesIO()
        visto.save(buf, "JPEG", quality=92)
        usati = 1 if solo else len(self.usati)
        nome = self.nome
        disegno.ULTIMA.update(foto=base64.b64encode(buf.getvalue()).decode(), id=disegno._ricorda_disegno(visto, False), qualita=self.livello, secondi=secondi,
                              colori=colori.a_parole(colori.principali(self.originale)), dove=nome, somiglia=quanto, quanti=usati)
        com_e = ("quasi uguale" if quanto >= 85 else "si riconosce bene" if quanto >= 65 else "si riconosce, ma e' semplificato" if quanto >= 45 else "somiglia poco")
        return ((f"Disegno finito in {nome}" if quanto >= 45 else f"Ho disegnato in {nome}, ma e' venuto male")
                + f": {'un colore solo, a tratteggio' if solo else f'{usati} colori'}, {self.tratti} tratti col mouse, in {secondi // 60} min {secondi % 60} s. "
                f"Confrontato con l'immagine: {quanto} su 100 ({com_e}). " + (f"({'; '.join(self.note)}.) " if self.note else "")
                + ("Qui ho trovato un colore solo: dillo all'utente. " if solo else "")
                + f"Non e' ancora salvato: resta aperto in {nome}.")

    def tutto(self, programma: str, inizio: float) -> str:
        self.apri(programma)
        self.prendi_foglio()
        x0, y0, x1, y1 = self.zona
        self.spessore(max(3, min(9, round(min(x1 - x0, y1 - y0) / 150))) if not self.vettori else 9)
        self.colori()
        self.taratura()
        self._punta_piu_grossa()
        self.dipingi()
        return self.giudizio(inizio)


def _dritto(punti: list) -> list:
    """Solo gli angoli: i punti in mezzo a una riga dritta non servono."""
    if len(punti) < 3:
        return punti
    verso = lambda p, q: ((q[0] > p[0]) - (q[0] < p[0]), (q[1] > p[1]) - (q[1] < p[1]))   # noqa: E731
    return [punti[0], *(q for p, q, r in zip(punti, punti[1:], punti[2:]) if verso(p, q) != verso(q, r)), punti[-1]]


def _passi(da: tuple, a: tuple, passo: int) -> list[tuple[int, int]]:
    """I punti per andare da un angolo all'altro: fitti vicino agli angoli, dove certi programmi arrotondano, e lunghi in mezzo, dove la riga e' dritta comunque."""
    (x, y), (u, v) = da, a
    lungo = max(abs(u - x), abs(v - y))
    if lungo <= 7 * passo:
        n = max(1, -(-lungo // passo))
        quote = [k / n for k in range(1, n + 1)]
    else:
        orlo, n = 2 * passo / lungo, max(1, -(-(lungo - 4 * passo) // (5 * passo)))
        quote = [orlo / 2, orlo, *(orlo + (1 - 2 * orlo) * k / n for k in range(1, n + 1)), 1 - orlo / 2, 1.0]
    return [(round(x + (u - x) * q), round(y + (v - y) * q)) for q in quote]


def disegna(a: dict, avanza=None) -> str:
    """Azione «schermo_disegna» fuori da Paint: a["immagine"] (base64), a["programma"], a["dettaglio"]."""
    from . import mano
    inizio, avanza = time.time(), avanza or (lambda frase: None)
    disegno.ULTIMA.clear()
    foto = disegno.apri_foto(str(a.get("immagine") or ""))
    livello = str(a.get("dettaglio") or "basso").lower()
    mano.prima_di_agire()
    pc = _Pc()
    disegno._PAINT.update(hwnd=0, processo=0, fermo=0.0)
    try:
        return _Disegno(pc, foto, livello if livello in MINUTI else "basso", avanza).tutto(str(a.get("programma") or ""), inizio)
    finally:
        pc.chiudi()
        mano.mio()
