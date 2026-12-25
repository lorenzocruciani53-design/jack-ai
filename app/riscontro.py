"""Ha funzionato? Il controllo dopo ogni gesto sullo schermo, uguale per qualunque programma (23/12/2026).

Prima toccava all'AI accorgersi che un clic era andato a vuoto: confrontava a memoria due elenchi di pulsanti, e quella piccola
non se ne accorgeva quasi mai. Adesso lo guarda il codice, qui sul PC e senza chiamare nessuna AI:
- subito prima del gesto fotografa la finestra e tiene l'ultimo elenco letto (prima);
- dopo, confronta: niente di diverso, oppure che cosa e' comparso, sparito o cambiato (dopo);
- se Jack ha detto che cosa si aspetta di vedere («mi_aspetto»), lo cerca nei pulsanti, nei campi e nelle scritte;
- se dopo un clic si e' aperto qualcosa che l'elenco dei pulsanti non dice (certi menu del tasto destro), lo legge dall'immagine (comparse).
Se non e' cambiato niente propone la strada successiva, che dipende dal gesto appena fatto.

«Niente» si dice solo quando e' sicuro: stessa finestra, stesso elenco e stessa immagine. Nel dubbio si tace.
Le funzioni che parlano col computer (_scatta) sono separate, cosi' le prove le sostituiscono.
"""
from __future__ import annotations

import re
import time
import unicodedata
from collections import Counter, OrderedDict

from . import foto, insieme, pc_pagina, ricordo
from .strato import mac

GESTI = ("clicca", "clicca_elemento", "scrivi_testo", "premi_tasti", "scorri", "trascina")
LARGO = 640          # la finestra si confronta rimpicciolita cosi': una casella spuntata si vede ancora
DIVERSO = 14         # quanto deve cambiare un punto (su 255) per contare
PUNTI = 2            # punti cambiati che bastano: meglio non accorgersi di un «niente» che dirlo per sbaglio
MASSIMO_VOCI = 5
ATTESA_ATTESO = 1.5  # secondi in piu' per cio' che Jack si aspetta e non c'e' ancora
SENZA_EFFETTO = "SENZA EFFETTO"

# Tasti che di solito non cambiano niente sullo schermo: li' «non e' cambiato niente» non vuol dire «non ha funzionato».
_TASTI_MUTI = re.compile(r"(?i)^(ctrl|cmd|command)\s*\+\s*(c|s|insert)$|volume|playpause|nexttrack|prevtrack|^(ctrl|shift|alt|maiusc|stop)$|"
                         r"print|prtsc")

_VISTI: OrderedDict[str, dict | None] = OrderedDict()   # per chat: l'ultimo elenco letto (None = non si lasciava leggere)
_PRIMA: OrderedDict[str, dict] = OrderedDict()          # per chat: com'era subito prima del gesto in corso
_COMPARSO: OrderedDict[str, tuple | None] = OrderedDict()  # per chat: dove si e' aperto l'ultimo riquadro letto dall'immagine


def _metti(dove: OrderedDict, cosa) -> None:
    chat = insieme.chat_adesso() or ""
    dove[chat] = cosa
    dove.move_to_end(chat)
    while len(dove) > 50:
        dove.popitem(last=False)


def visto(dati: dict | None) -> None:
    """Jack ha appena letto la finestra davanti (elementi.py); None = non si lascia leggere."""
    _metti(_VISTI, dati)


# ------------------------------------------------------------------ il computer (le prove lo sostituiscono)

def _scatta() -> tuple | None:
    """(finestra, titolo, foto piccola in bianco e nero, dove sta) della finestra davanti. None = non si puo' fotografare."""
    from . import pc_schermo, posto
    try:
        from PIL import Image
        finestra = posto._davanti()
        zona = pc_schermo._zona_davanti()
        if zona:
            zona = [round(v) for v in zona]
            sx, sy, sw, sh = pc_schermo._geometria()
            if mac.SU_MAC:  # i menu del Mac si aprono dalla barra in alto, fuori dalla finestra: la barra no, c'e' l'orologio
                zona[0], zona[1] = sx, min(zona[1], sy + 40)
            x0, y0, x1, y1 = max(zona[0], sx), max(zona[1], sy), min(zona[2], sx + sw), min(zona[3], sy + sh)
        if not zona or x1 - x0 < 40 or y1 - y0 < 40:
            x0, y0, w, h = pc_schermo._geometria()
            x1, y1 = x0 + w, y0 + h
        img = foto.prendi(x0, y0, x1 - x0, y1 - y0).convert("L")
        if img.width > LARGO:
            img = img.resize((LARGO, max(1, round(img.height * LARGO / img.width))), Image.BOX)
        return finestra, posto._titolo(finestra) if finestra else "", img, (x0, y0, x1, y1)
    except Exception:  # noqa: BLE001 - PC bloccato, finestra protetta: senza foto non si dice «niente»
        return None


def _scritte(cerca: str) -> bool:
    """Quel testo si legge nell'immagine della finestra? (circa un secondo: solo se non c'e' tra pulsanti e campi)"""
    from . import pc_schermo
    try:
        img, geo = pc_schermo._cattura()
        return bool(pc_schermo._scritte(img, geo, cerca))
    except Exception:  # noqa: BLE001
        return False


# ------------------------------------------------------------------ prima e dopo

def prima() -> None:
    """Un attimo prima del gesto, col cursore gia' al suo posto e la finestra giusta davanti."""
    _metti(_PRIMA, {"foto": _scatta(), "dati": _VISTI.get(insieme.chat_adesso() or "")})


def posa(massimo: float = 0.45) -> None:
    """Dopo un gesto si va avanti appena la finestra e' cambiata e si e' fermata, non dopo un tempo fisso. Se non cambia niente si
    aspetta tutto: certi programmi rispondono tardi."""
    era, fine, ultima = (_PRIMA.get(insieme.chat_adesso() or "") or {}).get("foto"), time.time() + massimo, None
    time.sleep(min(0.08, massimo))
    while time.time() < fine:
        ora = _scatta() if era else None
        if not ora:
            time.sleep(max(0.0, fine - time.time()))
            return
        if _stessa_foto(era, ora) is False and _stessa_foto(ultima, ora):
            return
        ultima = ora
        time.sleep(0.05)


def scatto() -> tuple | None:
    return _scatta()


def ultimo_letto() -> dict | None:
    return _VISTI.get(insieme.chat_adesso() or "")


def com_era() -> dict | None:
    """L'elenco di prima del gesto appena fatto (solo finche' non lo si e' giudicato)."""
    return (_PRIMA.get(insieme.chat_adesso() or "") or {}).get("dati")


def basta_cosi(dati: dict, foto: tuple | None) -> bool:
    """L'elenco appena letto e' gia' quello nuovo? Si' se e' diverso da quello di prima del gesto e intanto («foto»: subito prima di
    leggere) lo schermo e' rimasto fermo: rileggerlo per sicurezza farebbe solo aspettare."""
    era = (_PRIMA.get(insieme.chat_adesso() or "") or {}).get("dati")
    return bool(era and foto and differenze(era, dati) and _stessa_foto(foto, _scatta()))


def _piano(testo) -> str:
    t = unicodedata.normalize("NFKD", str(testo or "")).lower().replace("\u200b", "")
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).split())


def _stessa_foto(a: tuple | None, b: tuple | None) -> bool | None:
    """None = non si sa."""
    if not a or not b:
        return None
    if a[0] != b[0] or a[2].size != b[2].size:
        return False
    from PIL import ImageChops
    diversi = ImageChops.difference(a[2], b[2]).point(lambda v: 255 if v > DIVERSO else 0)
    if diversi.histogram()[255] < PUNTI:
        return True
    x0, y0, x1, y1 = diversi.getbbox()
    largo, alto = x1 - x0, y1 - y0
    return largo <= 2 and 3 <= alto <= 30 or largo <= 4 and 4 * largo <= alto <= 40  # solo una lineetta in piedi: e' il cursore che lampeggia in un campo


def cambiata(a: tuple | None, b: tuple | None) -> bool:
    """Si e' visto che e' cambiata? (senza foto non si sa: no)"""
    return _stessa_foto(a, b) is False


def vuota(foto_: tuple | None) -> bool:
    """La finestra c'e', ma dentro e' ancora tutta di un colore: quello che ci va deve arrivare."""
    if not foto_:
        return False
    img = foto_[2]
    dentro = img.crop((4, img.height // 6, img.width - 4, img.height - 4))
    return max(dentro.histogram()) > 0.997 * dentro.width * dentro.height


def _dove_e_cambiata(a: tuple, b: tuple) -> tuple[int, int, int, int] | None:
    """Il pezzo di schermo dove le due foto sono diverse: il piu' grande, senza badare a un orologio o a un cursore che lampeggia da un'altra parte."""
    if len(a) < 4 or len(b) < 4 or a[0] != b[0] or a[2].size != b[2].size:
        return None
    from PIL import Image, ImageChops
    diversi = ImageChops.difference(a[2], b[2]).point(lambda v: 255 if v > DIVERSO else 0)
    largo, alto = max(1, -(-diversi.width // 8)), max(1, -(-diversi.height // 8))
    tela = Image.new("L", (largo * 8, alto * 8))
    tela.paste(diversi)
    celle = tela.resize((largo, alto), Image.BOX).load()
    piene, migliore = {(x, y) for x in range(largo) for y in range(alto) if celle[x, y] > 6}, set()
    while piene:
        coda = [piene.pop()]
        gruppo = set(coda)
        while coda:
            x, y = coda.pop()
            vicine = {(x + i, y + j) for i in (-2, -1, 0, 1, 2) for j in (-2, -1, 0, 1, 2)} & piene
            piene -= vicine
            gruppo |= vicine
            coda += vicine
        migliore = gruppo if len(gruppo) > len(migliore) else migliore
    if not migliore:
        return None
    x0, y0, x1, y1 = b[3]
    f, xs, ys = (x1 - x0) * 8 / b[2].width, [c[0] for c in migliore], [c[1] for c in migliore]
    return (round(x0 + min(xs) * f), round(y0 + min(ys) * f), min(x1, round(x0 + (max(xs) + 1) * f)), min(y1, round(y0 + (max(ys) + 1) * f)))


def _leggi_pezzo(pezzo: tuple) -> list[str]:
    from . import pc_testo
    x0, y0, x1, y1 = pezzo
    return [r[0] for r in pc_testo.righe(foto.prendi(x0, y0, x1 - x0, y1 - y0))]


def comparse(era: tuple | None, ora: tuple | None, dati: dict | None, destro: bool = False) -> list[str]:
    """Si e' aperto un riquadro che l'elenco dei pulsanti non dice (il menu del tasto destro di certi programmi, una tendina disegnata)? Le sue scritte,
    lette dall'immagine: poi si cliccano per nome."""
    from . import pc_schermo
    pezzo = _dove_e_cambiata(era, ora) if era and ora else None
    if not pezzo or not dati:
        return []
    x0, y0, x1, y1 = ora[3]
    largo, alto = pezzo[2] - pezzo[0], pezzo[3] - pezzo[1]
    if largo < 60 or alto < 36 or largo * alto > 0.45 * (x1 - x0) * (y1 - y0):
        return []
    sx, sy, sw, sh = pc_schermo._geometria()  # un menu puo' uscire dal bordo della finestra
    pezzo = (pezzo[0], pezzo[1], min(sx + sw, pezzo[2] + 320) if pezzo[2] >= x1 - 4 else pezzo[2], min(sy + sh, pezzo[3] + 500) if pezzo[3] >= y1 - 4 else pezzo[3])
    note = " | ".join(_piano(e.get(k)) for e in dati.get("elementi") or [] for k in ("n", "v"))
    nuove = [t for t in dict.fromkeys(_leggi_pezzo(pezzo)) if len(re.sub(r"\W", "", t)) > 1 and _piano(t) not in note]
    if len(nuove) < (1 if destro else 2):
        return []
    _metti(_COMPARSO, pezzo)
    return nuove


def riquadro() -> tuple | None:
    """Dove si e' aperto l'ultimo riquadro letto dall'immagine per questa chat: (x0, y0, x1, y1)."""
    return _COMPARSO.get(insieme.chat_adesso() or "")


def _voci(dati: dict) -> Counter:
    return Counter((e.get("t"), " ".join(str(e.get("n") or "").split())) for e in dati.get("elementi") or []
                   if str(e.get("n") or "").strip() and e.get("t") != "ProgressBar")


def _stati(dati: dict) -> dict:
    """Come stanno le caselle, le scelte, le schede e i pulsanti: solo quelli che si riconoscono dal nome."""
    voci = [((e.get("t"), " ".join(str(e.get("n") or "").split())), str(e.get("s") or "")) for e in dati.get("elementi") or [] if e.get("n")]
    quanti = Counter(k for k, _s in voci)
    return {k: s for k, s in voci if quanti[k] == 1}


def _campi(dati: dict) -> dict:
    """I campi per nome; mai le password."""
    from . import elementi
    return {" ".join(str(e.get("n") or "").split()): str(e.get("v") or "") for e in dati.get("elementi") or []
            if e.get("t") in elementi._CAMPI and not e.get("p")}


def _cursore(dati: dict):
    return next(((e.get("t"), e.get("n"), e.get("x"), e.get("y")) for e in dati.get("elementi") or [] if e.get("c")), None)


def _rifatte(nuove: list, sparite: list) -> set:
    """«comparsi «Documenti»; spariti «Documenti»»: la stessa cosa detta di un altro tipo (la barra di «Salva con nome» lo fa), e un clic andato perso sembrava riuscito (24/12/2026).
    Un campo comparso al posto di una scritta invece e' una novita': li' adesso si puo' scrivere."""
    from . import elementi
    pulito = lambda n: re.sub("[\u200e\u200f\u202a-\u202e]", "", n)  # noqa: E731
    di_qua, di_la = ({pulito(n): t for t, n in voci if t not in elementi._CAMPI} for voci in (nuove, sparite))
    return {n for voci in (nuove, sparite) for t, n in voci if t not in elementi._CAMPI and pulito(n) in di_qua.keys() & di_la.keys()}


def _elenco(voci: list) -> str:
    nomi = list(dict.fromkeys(n[:50] for _t, n in voci))
    return ", ".join(f"«{n}»" for n in nomi[:MASSIMO_VOCI]) + (f" e altre {len(nomi) - MASSIMO_VOCI}" if len(nomi) > MASSIMO_VOCI else "")


def differenze(a: dict | None, b: dict | None) -> list[str] | None:
    """Che cosa e' cambiato fra due elenchi, a parole. [] = niente; None = non si possono confrontare."""
    if not a or not b:
        return None
    if a.get("hwnd") != b.get("hwnd"):
        return [f"davanti adesso c'e' un'altra finestra, «{str(b.get('finestra') or '')[:70]}»"]
    va, vb, ca, cb = _voci(a), _voci(b), _campi(a), _campi(b)
    out = []
    if str(a.get("finestra") or "") != str(b.get("finestra") or ""):
        out.append(f"il titolo ora e' «{str(b.get('finestra') or '')[:70]}»")
    for nome in ca.keys() & cb.keys():
        if ca[nome] != cb[nome]:
            out.append(f"il campo «{nome[:40] or 'senza nome'}» ora " + (f"contiene «{cb[nome][:60]}»" if cb[nome] else "e' vuoto"))
    sa, sb = _stati(a), _stati(b)
    for voce in [v for v in sb if v in sa and sa[v] != sb[v]][:3]:
        out.append(f"in «{voce[1][:40]}» adesso {sb[voce]}" if sb[voce].startswith("c'e' ") else f"«{voce[1][:40]}» adesso e' {sb[voce]}" if sb[voce] else f"«{voce[1][:40]}» non e' piu' {sa[voce]}")
    nuove, sparite = list((vb - va).keys()), list((va - vb).keys())
    if rifatte := _rifatte(nuove, sparite):   # si e' solo ridisegnato: se qualcosa e' cambiato davvero lo dice la foto
        nuove, sparite = [v for v in nuove if v[1] not in rifatte], [v for v in sparite if v[1] not in rifatte]
    if nuove:
        out.append("comparsi " + _elenco(nuove))
    if sparite:
        out.append("spariti " + _elenco(sparite))
    if not out and _cursore(a) != _cursore(b):
        out.append("si e' spostato il cursore")
    return out


_NUMERO = re.compile(r"[-+]?\d[\d.,' ]*")
_SEGNI = (r"[×*÷^+]", r"[×x*+\-−–÷/:^]")   # di un conto di sicuro; se la riga finisce con «=» anche quelli che altrove sono date, misure o intervalli


def _presente(cercato: str, testo) -> bool:
    """«cercato» si legge in «testo»? Un numero deve esserci intero («28» non e' in «2800»), scritto coi punti o senza («9716» = «9.716»), e non come pezzo di un
    conto: «9716 × 28 =» sopra al display non vuol dire che il risultato e' 9716."""
    t = _piano(testo)
    if not t or not _NUMERO.fullmatch(cercato):
        return bool(t) and cercato in t
    cifre, segno = re.sub(r"\D", "", cercato), _SEGNI[t.endswith("=")]
    for m in re.finditer(r"\d[\d.,' ]*\d|\d", t):
        if re.sub(r"\D", "", m.group(0)) == cifre and not re.match(rf"\s*{segno}\s*\d", t[m.end():]) and not re.search(rf"\d\s*{segno}\s*$", t[:m.start()]):
            return True
    return False


def _c_e(atteso: str, foto: tuple | None, dati: dict | None) -> bool:
    cercato = _piano(atteso)
    if foto and _presente(cercato, foto[1]):
        return True
    if dati and _presente(cercato, dati.get("finestra")):
        return True
    return any(_presente(cercato, e.get("n")) or _presente(cercato, e.get("v")) for e in (dati or {}).get("elementi") or [])


def _aspetta(atteso: str, foto: tuple | None, dati: dict | None) -> bool:
    """Quello che Jack si aspetta c'e'? Se no si da' ancora un attimo al programma, e si guarda anche nell'immagine."""
    from . import elementi
    if _c_e(atteso, foto, dati):
        return True
    fine = time.time() + ATTESA_ATTESO
    while dati and time.time() < fine:
        time.sleep(0.4)
        try:
            if _c_e(atteso, None, elementi._interroga()):
                return True
        except Exception:  # noqa: BLE001
            break
    return _scritte(atteso)


def _era_gia(a: dict, prima_: dict | None, ora: dict | None) -> str:
    """Ha cliccato «Matita», che era gia' in mano: «attivo» com'era. Non e' un gesto andato a vuoto (24/12/2026: in Paint la fila si fermava li', e l'AI girava in tondo). "" = no."""
    voluto = _piano(a.get("nome"))
    suo = lambda dati: [str(e.get("s") or "") for e in (dati or {}).get("elementi") or [] if voluto and _piano(e.get("n")) in (voluto, voluto[:80]) and e.get("t") != "Text"]  # noqa: E731
    era, e_ora = suo(prima_), suo(ora)
    if len(era) != 1 or era != e_ora:
        return ""
    return next((s for s in e_ora[0].split(", ") if s in ("attivo", "scelta", "aperta")), "")


def _gia_cosi(nome: str, a: dict, dati: dict | None) -> bool:
    """Gesti che possono essere riusciti senza cambiare niente: il cursore in un campo dov'era gia', la scheda gia' aperta, il testo
    che nel campo c'era gia'."""
    if nome == "scrivi_testo":
        pezzo, file = _piano(a.get("testo"))[:30], _piano(re.split(r"[\\/]", str(a.get("testo") or "").strip())[-1])[:30]   # nel nome del file puo' restare il nome senza la cartella
        return not pezzo or any(pezzo in _piano(e.get("v")) or e.get("nome_file") and file and file in _piano(e.get("v")) for e in (dati or {}).get("elementi") or [])
    if nome == "clicca_elemento":
        voluto = _piano(a.get("nome"))
        suoi = [e for e in (dati or {}).get("elementi") or [] if voluto and _piano(e.get("n")) in (voluto, voluto[:80])]
        tipi = {e.get("t") for e in suoi}
        if len(suoi) == 1 and "non scelta" in str(suoi[0].get("s") or ""):  # una scelta che dopo il clic non e' scelta
            return False
        return not tipi or bool(tipi & {"Edit", "Document", "ComboBox", "TabItem", "RadioButton", "ListItem", "DataItem", "TreeItem"})
    return False


_STRADE = {
    "clicca_elemento": ("un doppio clic («doppio»), la tastiera (tab fino a li' e invio, o la scorciatoia del programma), il menu, "
                        "oppure pc_leggi_schermo e pc_clicca sul punto esatto"),
    "clicca": ("pc_elementi per cliccarlo per nome, pc_leggi_schermo per rileggere il punto esatto, un doppio clic, o la "
               "scorciatoia da tastiera"),
    "scrivi_testo": "indica il campo con «numero» e «nome» (cosi' viene cliccato prima), e riscrivi con «sostituisci»",
    "trascina": ("controlla che lo strumento giusto sia scelto e che la partenza sia sopra la cosa da muovere o dentro il foglio "
                 "(pc_guarda_schermo), poi riprova da un altro punto"),
}


def dopo(nome: str, a: dict) -> dict:
    """Il giudizio sul gesto appena fatto: {"effetto": "niente" | "cambiato" | "ignoto", "atteso": True | False | None,
    "nota": la riga per Jack}. «dati» e' l'elenco che elementi.dopo_azione ha appena letto."""
    chat = insieme.chat_adesso() or ""
    era = _PRIMA.pop(chat, None)
    if era is None:
        return {}
    ora = {"foto": _scatta(), "dati": _VISTI.get(chat)}
    diverse = differenze(era["dati"], ora["dati"]) if ora["dati"] is not era["dati"] else None
    uguale = _stessa_foto(era["foto"], ora["foto"])
    effetto = "cambiato" if diverse or uguale is False else "niente" if uguale and not diverse else "ignoto"
    muto = nome == "premi_tasti" and bool(_TASTI_MUTI.search(" ".join(str(a.get("tasti") or "").split())))
    righe, a_vuoto = [], False
    if effetto == "niente" and not muto:
        if nome == "scorri":
            righe.append("non si e' mosso niente: sei gia' in fondo (o in cima), oppure questa parte non scorre. Non continuare a "
                         "scorrere da questo lato: usa «cerca», o scorri sopra un altro punto con x e y")
        elif nome == "clicca_elemento" and not a.get("doppio") and not str(a.get("tasto") or "").lower().startswith("destr") and (com_e := _era_gia(a, era["dati"], ora["dati"])):
            righe.append(f"«{str(a.get('nome'))[:50]}» era gia' {com_e}: va bene cosi', vai avanti")
        elif nome in _STRADE and not _gia_cosi(nome, a, ora["dati"]):
            a_vuoto = True
            righe.append("sullo schermo non e' cambiato niente: quasi sempre vuol dire che il gesto e' andato a vuoto. Se puo' aver "
                         "funzionato senza farlo vedere controllalo, se no non dirlo fatto e prova un'altra strada: "
                         + _STRADE[nome])
        else:
            righe.append("sullo schermo non e' cambiato niente: puo' essere che fosse gia' cosi', controlla prima di andare avanti")
    elif diverse:
        righe.append("; ".join(diverse[:4]))
    if uguale is False and nome in ("clicca", "clicca_elemento") and diverse in ([], ["si e' spostato il cursore"]):
        voci = comparse(era["foto"], ora["foto"], ora["dati"], str(a.get("tasto") or "").lower().startswith("destr"))
        if voci:
            righe.append("si e' aperto qualcosa che il programma non dice, letto dall'immagine: " + ", ".join(f"«{v[:50]}»" for v in voci[:14])
                         + ". Per sceglierne una: pc_clicca_elemento, solo «nome»")
    atteso, trovato = " ".join(str(a.get("mi_aspetto") or "").split())[:80], None
    if len(atteso) >= 2 and not a_vuoto:
        suo = a.get("_elemento") or {}
        adesso = [e for e in (ora["dati"] or {}).get("elementi") or [] if suo.get("t") == e.get("t") and suo.get("n") == e.get("n")]
        trovato = len(adesso) == 1 and pc_pagina.com_e_adesso(atteso, adesso[0]) or _aspetta(atteso, ora["foto"], ora["dati"])
        # Cliccata la riga della fattura 118 aspettandosi «118»: quel 118 era la riga stessa, si vedeva anche prima e non dice niente (24/12/2026)
        cera = bool(trovato) and _c_e(atteso, None, era["dati"]) and not _presente(_piano(atteso), a.get("testo"))
        righe.append(f"«{atteso}» si vede, ma si vedeva anche prima: non prova che il gesto abbia funzionato, conta quello che e' cambiato" if cera else
                     f"«{atteso}» si vede, come ti aspettavi" if trovato else
                     f"«{atteso}», che ti aspettavi, NON si vede: guarda cosa c'e' adesso prima del prossimo passo, e se sei nel posto "
                     "sbagliato torna indietro (esc) e prova un'altra strada")
        trovato = None if cera else trovato
    return {"effetto": "ignoto" if muto and effetto == "niente" else effetto, "atteso": trovato, "a_vuoto": a_vuoto, "era": era["dati"], "detto": ". ".join(righe),
            "nota": f"({SENZA_EFFETTO if a_vuoto else 'CONTROLLO'}: " + ". ".join(righe) + ".)" if righe else ""}


def aggiungi(nome: str, a: dict, testo: str) -> tuple[str, dict]:
    """Mette il giudizio in testa a quello che Jack riceve. Un guasto qui non deve mai rovinare un gesto riuscito."""
    try:
        esito = dopo(nome, a)
    except Exception:  # noqa: BLE001
        return testo, {}
    if not esito or testo.startswith("PAUSA"):
        return testo, {}
    nota, era = esito.pop("nota"), esito.pop("era", None)
    ricordo.segna(nome, a, esito, era)
    esito.pop("detto", None)
    if nota:
        prima_riga, _, resto = testo.partition("\n")
        testo = f"{prima_riga} {nota}" + (f"\n{resto}" if resto else "")
    return testo, esito
