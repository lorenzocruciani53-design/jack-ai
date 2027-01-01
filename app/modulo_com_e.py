"""«Il modulo del centro estivo me lo compili per Viola?»: i dati erano tutti giusti, e il modulo non era piu' quello (1/1/2027).

Provando Jack con un'AI vera: ha letto il modulo Word, l'ha riscritto parola per parola in un documento nuovo coi dati al posto delle righe vuote, e l'ha salvato. Via l'intestazione del Comune, il pie' di pagina, la tabella
delle settimane, i caratteri: un foglio che allo sportello non prendono. L'app ha il modulo vero, e dal testo dell'AI sa che cosa va in ogni posto: lo riempie lei.
- testo_di(): quello che ha scritto l'AI, una riga di tabella per riga, con le caselle vuote al loro posto;
- quale():  fra i documenti letti ce n'e' uno con dei posti vuoti, e quello che sta per scrivere e' lui, riempito;
- fai():    il modulo vero, e cambiano solo i posti;
- detto():  che cosa ci ha messo.
Nel dubbio fai() torna None, e resta il documento dell'AI: una parola fissa cambiata (il canone da 550 a 600 euro), un valore che puo' stare in due posti, una casella segnata in un modo che non si capisce, una riga in piu' che
parla di un posto rimasto vuoto. Meglio un foglio senza intestazione che uno con dentro un dato sbagliato. Il modulo vuoto non si tocca. Solo regole, sul server: vale anche per i Jack non aggiornati."""
from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from typing import NamedTuple

from . import cambia_parole

_TIPI = {".docx": "word", ".docm": "word", ".odt": "libre"}
_VUOTO = r"_{3,400}|\.{5,400}|…{2,200}|(?:_ ){3,200}_?"
_CASELLE, _SEGNATE, _CROCI, _SPUNTE = "☐□◻▢❏❑", "☒☑⊠■✓✔✅🗹×x", "✗✘", "☑✓✔✅🗹"
_PER_LETTERA = r"(?:\|_{1,3}){3,40}\|?"   # «|__|__|__|»: il codice fiscale, una lettera per casella
_POSTO = re.compile(rf"(?P<lettere>{_PER_LETTERA})|(?P<vuoto>{_VUOTO})|(?P<casella>[{_CASELLE}]|\[ ?\])")
_UN_VUOTO = re.compile(_VUOTO)
_ETICHETTA = re.compile(r"[^\W\d_][^\n:]{0,80}:\s{0,20}\Z")   # «Allergie:», e niente dopo
_SOLO_SEGNI = re.compile(r"[\s_.…/|:\\-]*")
_DA_SCRIVERE = re.compile(r"(?i)[\[(](?:vuot\w|da \w{3,20}|firma|data)[^\])\n]{0,40}[\])]")   # «[da firmare]», e «(vuota)» come la scrive chi legge il Word
_DI_CHI_LEGGE = re.compile(r"\((?:In cima a ogni pagina|In fondo a ogni pagina|Nota a piè di pagina|Nota in fondo|Commento)\b")   # ufficio.py le aggiunge in coda: non sono righe del modulo
_LUNGO, _TANTI, _VALORE, _COPPIE = 60_000, 600, 300, 40_000
# Vuole un altro modulo, non quello riempito
_ALTRO_LAVORO = re.compile(r"(?i)\b(?:riscriv\w{1,8}|accorci\w{1,8}|semplific\w{1,8}|impagin\w{1,8}|traduc(?:i|ilo|imi|imelo|ere)|un altro formato|rifa\w{0,6} (?:il|da capo)|cambi(?:a|ami|are) (?:il|la) (?:testo|modulo|titolo|grafica)|(?:fa|fai|fammi|fare|crea|creami|prepara|preparami|scrivi|scrivimi) (?:un modulo nuovo|un nuovo modulo))\b"
                           r"|\b(?:togli|togliere|toglimi|leva|levare|levami|elimina|eliminare|eliminami|cancella|cancellare)\b[^.!?\n]{0,80}\b(?:dal|nel|del) (?:modulo|documento|foglio|word|contratto)\b")
_TOGLIE = re.compile(r"(?i)\b(?:togli\w{0,6}|lev(?:a|ami|are|ala|alo)|elimin(?:a|ami|are|ala|alo)|cancell(?:a|ami|are|ala|alo)|senza)\b")   # «leva la scala B» non tocca il modulo: conta solo se l'AI ha lasciato fuori delle righe


def _est(nome) -> str:
    return "." + str(nome or "").rsplit(".", 1)[-1].strip().lower()


def _posti(testo) -> int:
    return sum(1 for _ in _POSTO.finditer(str(testo or "")[:_LUNGO]))


# ------------------------------------------------------------------ le parole, e dov'erano

_UGUALI = str.maketrans("’‘“”–—\u00a0\t", "''\"\"-- \u0020")


def _liscia(t: str) -> tuple[str, list[int]]:
    """Minuscole, senza accenti, con uno spazio solo e solo fra due parole; e per ogni lettera il posto che aveva. «Nome :  ___» e «nome:___» sono la stessa cosa."""
    fuori, dove, spazio = [], [], False
    for i, c in enumerate(t.translate(_UGUALI)):
        if c.isspace():
            spazio = True
        elif c != "\ufe0f" and not unicodedata.combining(c):
            b = cambia_parole._base(c)
            if spazio and fuori and fuori[-1].isalnum() and b.isalnum():
                fuori.append(" ")
                dove.append(i - 1)
            fuori.append(b)
            dove.append(i)
            spazio = False
    return "".join(fuori), dove


def _parole(liscio: str) -> set[str]:
    return set(re.findall(r"[^\W\d_]{3,}|\d+", liscio))


def _staccate(p: str, s: int, e: int) -> bool:
    """Quel pezzo comincia e finisce dove comincia e finisce una parola: «il» non e' quello di «Milano» (1/1/2027: «Nato a M il ano»)."""
    return not (s and p[s - 1].isalnum() and p[s].isalnum()) and not (e < len(p) and p[e - 1].isalnum() and p[e].isalnum())


def _trova(p: str, che: str, da: int, a: int, ultimo: bool = False) -> int:
    while True:
        s = p.rfind(che, da, a) if ultimo else p.find(che, da, a)
        if s < 0 or _staccate(p, s, s + len(che)):
            return s
        da, a = (da, s + len(che) - 1) if ultimo else (s + 1, a)


# ------------------------------------------------------------------ quello che ha scritto l'AI

class _Pezzo(NamedTuple):
    celle: tuple[str, ...]       # una riga normale ne ha una
    tabella: bool
    lisce: tuple[tuple[str, list[int]], ...]


def _un_pezzo(celle, tabella: bool) -> _Pezzo:
    celle = tuple("" if c.strip().lower() == "(vuota)" else c.strip() for c in celle)
    return _Pezzo(celle, tabella, tuple(map(_senza_pallino, celle)))


def _senza_pallino(t: str) -> tuple[str, list[int]]:
    """Il trattino di un elenco lo mette e lo toglie chi scrive."""
    p, dove = _liscia(t)
    n = len(p) - len(p.lstrip("-*•·#"))
    return (p[n:], dove[n:]) if n < len(p) else (p, dove)


def _pezzi(testo) -> list[_Pezzo]:
    fuori = []
    for r in str(testo or "").split("\n"):
        if len(fuori) > _TANTI:   # fai() si tira indietro comunque
            break
        r = r.replace("**", "").strip()
        if not r.strip("|:- \t") or _DI_CHI_LEGGE.match(r):
            continue
        cornice = r.startswith("|") and r.endswith("|") and len(r) > 2
        celle = (r[1:-1] if cornice else r).split("|")
        tabella = " | " in f"{r} " if not cornice else any(len(c.strip()) > 1 for c in celle) and not _POSTO.match(r)
        fuori.append(_un_pezzo(celle if tabella else [r], tabella))
    return fuori


def _righe_di(x, dentro: int = 0) -> str:
    if dentro > 6 or x is None or isinstance(x, bool):
        return ""
    if isinstance(x, dict):
        return "\n".join(t for k, v in x.items() if k not in ("spiegazione", "azione", "pc", "cartella", "che", "formato", "file", "in") and (t := _righe_di(v, dentro + 1)))
    if isinstance(x, (list, tuple)):
        una_riga = lambda r: isinstance(r, (list, tuple)) and len(r) > 1 and not any(isinstance(c, (list, tuple, dict)) for c in r)  # noqa: E731
        return "\n".join(t for v in x if (t := " | ".join("" if c is None else " ".join(str(c).split()) for c in v) if una_riga(v) else _righe_di(v, dentro + 1)))
    return str(x)


def testo_di(a: dict) -> str:
    """Il testo della chiamata. Le caselle vuote restano: senza, «lunedì», «», «☒» metteva la crocetta del pomeriggio nella mattina (1/1/2027)."""
    return str(a.get("testo") or "") or _righe_di(a)


# ------------------------------------------------------------------ il modulo

class _Casella(NamedTuple):
    nodi: list
    testo: str
    fissi: tuple[str, ...]                    # le parole fra un posto e l'altro: una in piu' dei posti
    posti: tuple[tuple[int, int, str], ...]


class _Riga(NamedTuple):
    caselle: list[_Casella]
    tabella: bool
    ripete: tuple[str, ...]                   # casella unita a quella sopra: qui e' vuota, e chi legge il modulo ci riscrive quel testo


def _casella(nodi: list) -> _Casella:
    testo = "".join(n.testo for n in nodi)
    posti: list[tuple[int, int, str]] = []
    for m in _POSTO.finditer(testo):
        if posti and not testo[posti[-1][1]:m.start()].strip():   # «______   ______»: due posti e niente in mezzo, non si sa che cosa va in quale
            posti[-1] = (posti[-1][0], m.end(), "tanti")
        else:
            posti.append((m.start(), m.end(), str(m.lastgroup)))
    if not posti and _ETICHETTA.search(testo[-110:]):
        fine = len(testo.rstrip())
        posti = [(fine, fine, "fine")]
    bordi = [0, *(x for a, b, _c in posti for x in (a, b)), len(testo)]
    fissi = [_liscia(testo[bordi[i]:bordi[i + 1]])[0] for i in range(0, len(bordi), 2)]
    fissi[0] = fissi[0].lstrip("-*•·#") or ("" if posti else fissi[0])
    return _Casella(nodi, testo, tuple(fissi), tuple(posti))


_ALTRO_PARAGRAFO = {"word": re.compile(r"</w:p>|<w:p[ >/]|<w:(?:br|cr)\b"), "libre": re.compile(r"</?text:[ph][ >/]|<text:line-break\b")}


def _righe(x: str, gruppi, famiglia: str) -> list[_Riga]:
    """I paragrafi e le righe di tabella, in ordine. Un paragrafo con una tabulazione e' uno: «Nome: ____ → Cognome: ____» preso a meta' riempiva due volte il primo posto (1/1/2027)."""
    vivi = [nodi for nodi, riserva in gruppi if not riserva]
    tabelle = cambia_parole._tabelle(x, [(nodi, False) for nodi in vivi], famiglia)
    di = {id(nodi): (r, c) for r, cc in enumerate(tabelle) for c, pp in enumerate(cc) for nodi in pp}
    fuori: list[tuple[list[list], bool]] = []
    viste: dict[int, int] = {}
    for nodi in vivi:
        dove = di.get(id(nodi))
        if dove:
            if dove[0] not in viste:
                viste[dove[0]] = len(fuori)
                fuori.append(([[] for _ in tabelle[dove[0]]], True))
            casella = fuori[viste[dove[0]]][0][dove[1]]
        else:
            if not fuori or fuori[-1][1] or _ALTRO_PARAGRAFO[famiglia].search(x, fuori[-1][0][0][-1].fine, nodi[0].inizio):
                fuori.append(([[]], False))
            casella = fuori[-1][0][0]
        if casella:   # quello che li divide (una tabulazione, un a capo, un campo) non e' testo da cambiare, e conta come uno spazio
            tra = x[casella[-1].fine:nodi[0].inizio]
            casella.append(cambia_parole._Nodo(nodi[0].inizio, nodi[0].inizio, "", "-" if "noBreakHyphen" in tra else "" if "fldChar" in tra and "<w:tab" not in tra else " "))
        casella += nodi
    righe: list[_Riga] = []
    for cc, tabella in fuori:
        if any(n.testo.strip() for c in cc for n in c):
            sopra = righe[-1] if tabella and righe and len(righe[-1].caselle) == len(cc) else None
            ripete = tuple((sopra.ripete[k] or _liscia(sopra.caselle[k].testo)[0]) if sopra and not c and _unita(x, cc, k) else "" for k, c in enumerate(cc))
            righe.append(_Riga([_casella(c) for c in cc], tabella, ripete))
    return righe


def _unita(x: str, cc: list[list], k: int) -> bool:
    """Se quella casella vuota continua quella sopra: lo dice il segno fra la casella prima e quella dopo."""
    prima, dopo = [n for c in cc[:k] for n in c], [n for c in cc[k + 1:] for n in c]
    da = prima[-1].fine if prima else max(x.rfind("<w:tr", 0, dopo[0].inizio), x.rfind("<table:table-row", 0, dopo[0].inizio), 0)
    a = dopo[0].inizio if dopo else min(z for z in (x.find("</w:tr>", da), x.find("</table:table-row>", da), len(x)) if z >= 0)
    return bool(re.search(r'<w:vMerge(?! w:val="restart")|<table:covered-table-cell', x[da:a]))


# ------------------------------------------------------------------ che cosa va in ogni posto

def _segnata(v: str, sola: bool, croce_e_no: bool) -> bool | None:
    """La casella segnata, o no; None = non si capisce. «sola»: in tabella ha la casella tutta per se', e puo' anche dire «sì»."""
    t = v.replace("\ufe0f", "").strip().lower()
    dentro = t[1:-1].strip() if len(t) > 1 and t[0] + t[-1] in ("[]", "()") else t
    if t and (dentro in _CASELLE or not dentro) or sola and dentro in ("", "no", "-"):
        return False
    if dentro in _CROCI and dentro:
        return None if croce_e_no else True
    return True if dentro and dentro in _SEGNATE or sola and dentro in ("si", "sì", "yes") else None


def _nel_posto(c: _Casella, k: int, v: str, sola: bool, croce_e_no: bool) -> tuple[int, int, str] | None | bool:
    """Il cambio da fare in quel posto; None = resta vuoto; False = li' quel testo non ci va."""
    a, b, che = c.posti[k]
    if che == "casella":
        si = _segnata(v, sola, croce_e_no)
        return False if si is None else (a, b, "[X]" if c.testo[a] == "[" else "☒") if si else None
    v = v.strip()
    if v.startswith(":") and not c.fissi[k].endswith(":"):   # «Nome e cognome ____», e l'AI ci mette i due punti
        v = v[1:].strip()
    if _SOLO_SEGNI.fullmatch(v) or _DA_SCRIVERE.fullmatch(v) or che == "tanti" and not v.strip(_CASELLE + " _.…"):
        return None
    if che == "tanti":
        return False
    if che == "lettere":
        lettere, quante = re.sub(r"[\s|_]", "", v), c.testo.count("|_", a, b)
        return (a, b, "".join(f"|{x}" for x in lettere) + ("|" if c.testo[b - 1] == "|" else "")) if len(lettere) == quante and lettere.isalnum() else False
    v = v.strip("_…").strip()
    if len(v) > _VALORE or _UN_VUOTO.search(v) or any(s in _CASELLE for s in v):   # ci e' finito dentro anche il posto dopo
        return False
    return (a - 1, b, f"{c.testo[a - 1]} {v}") if che == "fine" else (a, b, v)


def _valori(c: _Casella, liscia: tuple[str, list[int]], pezzo: str, sola: bool, croce_e_no: bool) -> list[tuple[int, int, str]] | None:
    """I cambi da fare in quella casella perche' dica quello che dice «pezzo». None = non e' lei, o i valori si possono dividere in due modi («Residente a ____ in ____» con «Torino in via Po in fondo»)."""
    p, dove = liscia
    if not c.posti:
        return [] if p.rstrip(".;,") == c.fissi[0].rstrip(".;,") else None
    primo, ultimo, mezzo = c.fissi[0], c.fissi[-1], c.fissi[1:-1]
    fine = len(p) - len(ultimo)
    if fine < len(primo) or not p.startswith(primo) or not p.endswith(ultimo) or primo and not _staccate(p, 0, len(primo)) or ultimo and not _staccate(p, fine, len(p)):
        return None
    avanti, da = [], len(primo)
    for f in mezzo:
        if (s := _trova(p, f, da, fine)) < 0:
            return None
        avanti.append(s)
        da = s + len(f)
    a = fine
    for f, s in zip(reversed(mezzo), reversed(avanti)):   # dal fondo: se si divide in un altro posto, non si indovina
        if _trova(p, f, 0, a, True) != s:
            return None
        a = s
    bordi = [len(primo), *(x for f, s in zip(mezzo, avanti) for x in (s, s + len(f))), fine]
    cambi = []
    for k in range(len(c.posti)):
        da, a = bordi[2 * k], bordi[2 * k + 1]
        fatto = _nel_posto(c, k, pezzo[dove[da]:dove[a - 1] + 1] if a > da else "", sola, croce_e_no)
        if fatto is False:
            return None
        if fatto:
            cambi.append(fatto)
    return cambi


def _nella_riga(r: _Riga, p: _Pezzo, croce_e_no: bool) -> list[list] | None:
    """I cambi, casella per casella. Ogni casella vale per il suo posto: se l'AI ne ha scritte di piu' o di meno, non e' quella riga."""
    if not r.tabella:
        return None if p.tabella or (v := _valori(r.caselle[0], p.lisce[0], p.celle[0], False, croce_e_no)) is None else [v]
    quali, celle, lisce = list(range(len(r.caselle))), p.celle, p.lisce
    if len(celle) == len(quali) + 1 and not celle[-1]:
        celle, lisce = celle[:-1], lisce[:-1]
    if len(celle) != len(quali):   # chi legge il Word non scrive le caselle vuote, quando lo sono quasi tutte
        quali = [k for k in quali if r.caselle[k].testo.strip()]
    if len(celle) != len(quali):
        return None
    fuori: list[list] = [[] for _ in r.caselle]
    for k, cella, liscia in zip(quali, celle, lisce):
        c = r.caselle[k]
        if not c.testo.strip():
            if cella and liscia[0] != r.ripete[k]:
                return None
        elif not cella and c.posti and not any(c.fissi):
            continue   # lasciata vuota
        elif (v := _valori(c, liscia, cella, not any(c.fissi), croce_e_no)) is None:
            return None
        else:
            fuori[k] = v
    return fuori


def _rimesse_in_riga(righe: list[_Riga], pezzi: list[_Pezzo], croce_e_no: bool) -> list[_Pezzo]:
    """Una tabella scritta una casella per riga («lunedì», e sotto «☒»). Solo le righe senza parole da scrivere: li' dentro ci starebbe anche la riga dopo."""
    if any(p.tabella for p in pezzi):
        return pezzi
    capi: dict[str, list[_Riga]] = {}
    for r in righe:
        if r.tabella and len(r.caselle) > 1 and all(c.testo.strip() and all(x[2] == "casella" for x in c.posti) for c in r.caselle) and not r.caselle[0].posti:
            capi.setdefault(r.caselle[0].fissi[0], []).append(r)
    fuori, j = [], 0
    while j < len(pezzi):
        for r in capi.get(pezzi[j].lisce[0][0], ()):
            insieme = pezzi[j:j + len(r.caselle)]
            una = _un_pezzo([x.celle[0] for x in insieme], True)
            if len(insieme) == len(r.caselle) and _nella_riga(r, una, croce_e_no) is not None:
                fuori.append(una)
                j += len(insieme)
                break
        else:
            fuori.append(pezzi[j])
            j += 1
    return fuori


def _in_fila(righe: list[_Riga], pezzi: list[_Pezzo], croce_e_no: bool) -> dict[int, tuple[int, list[list]]] | None:
    """{riga del modulo: (quale pezzo del testo, i cambi)}, nello stesso ordine: «Nome e cognome» c'e' tre volte. None = un valore puo' stare in due posti."""
    n, m = len(righe), len(pezzi)
    primi = [next((x[0] for x in p.lisce if x[0]), "") for p in pezzi]
    valgono: list[dict[int, tuple[int, list[list]]]] = []
    provate = 0
    for i, r in enumerate(righe):
        capo = next((c for c in r.caselle if c.testo.strip()), r.caselle[0]).fissi[0].rstrip(".;,")
        punti = 4 if sum(c.isalpha() for x in r.caselle for f in x.fissi for c in f) >= 3 else 1
        unita = not r.caselle[0].testo.strip()   # la prima casella e' vuota: chi legge ci ha scritto quella sopra
        forse = [j for j in range(m) if unita or primi[j].startswith(capo)]
        provate += len(forse)
        if provate > _COPPIE:   # centinaia di righe tutte uguali: quattro secondi, e quale e' quale non si sa lo stesso
            return None
        valgono.append({j: (punti, v) for j in forse if (v := _nella_riga(r, pezzi[j], croce_e_no)) is not None})
    meglio = [[0] * (m + 1)]
    for i in range(n - 1, -1, -1):
        sotto, qui = meglio[-1], valgono[i]
        if not qui:
            meglio.append(sotto)
            continue
        riga = [0] * (m + 1)
        for j in range(m - 1, -1, -1):
            x = max(sotto[j], riga[j + 1])
            riga[j] = max(x, qui[j][0] + sotto[j + 1]) if j in qui else x
        meglio.append(riga)
    meglio.reverse()

    def cammina(presto: bool) -> dict[int, int]:
        fuori, i, j = {}, 0, 0
        while i < n and j < m:
            lui = j in valgono[i] and meglio[i][j] == valgono[i][j][0] + meglio[i + 1][j + 1]
            salta = meglio[i][j] == meglio[i + 1][j]
            if lui and (presto or not salta and meglio[i][j] != meglio[i][j + 1]):
                fuori[i], i, j = j, i + 1, j + 1
            elif salta:
                i += 1
            else:
                j += 1
        return fuori
    prima, dopo = cammina(True), cammina(False)
    scritti = lambda f: {(i, j) for i, j in f.items() if any(valgono[i][j][1])}  # noqa: E731
    if scritti(prima) != scritti(dopo):
        return None
    for i, j in scritti(prima):   # una riga vuota senza parole («________») prende qualunque cosa: vale se sopra e sotto c'e' quello che ci dev'essere
        if not any(c.fissi != ("",) * len(c.fissi) for c in righe[i].caselle) and not ((i == 0 or prima.get(i - 1) == j - 1) and (i == n - 1 or prima.get(i + 1) == j + 1)):
            return None
    return {i: (j, valgono[i][j][1]) for i, j in prima.items()}


# ------------------------------------------------------------------ quale modulo, e riempirlo

@lru_cache(maxsize=64)
def _da_cercare(letto: str) -> tuple[tuple[str, bool], ...]:
    """Le caselle di un modulo letto che hanno delle parole: (le parole, ha dei posti)."""
    fuori = []
    for p in _pezzi(letto[:_LUNGO])[:_TANTI]:
        for t in p.celle:
            c = _casella([cambia_parole._Nodo(0, 0, "", t)])
            capo = max(c.fissi, key=len)
            if sum(x.isalpha() for x in capo) >= 3:
                fuori.append((capo.rstrip(".;,"), bool(c.posti)))
    return tuple(fuori)


def quale(stato: dict, a: dict, chiesto) -> str:
    """Il modulo letto che sta per riscrivere, o "". Qui si guarda solo se e' lui: se si riempie davvero lo dice fai()."""
    nuovo = next((str(x) for x in (a["file"] if isinstance(a.get("file"), list) else [a.get("file")]) if x), "")
    testo, chiesto = testo_di(a), str(chiesto or "")[:3000]
    if stato.get("dal_modello") or not 80 <= len(testo) <= _LUNGO or a.get("sostituisci") or a.get("in_fondo") or a.get("in_cima") or _ALTRO_LAVORO.search(chiesto):
        return ""
    vuoti, toglie, meglio, detti, tutto = _posti(testo), _TOGLIE.search(chiesto), ("", 0.0), None, ""
    for dove, letto in (stato.get("documenti_letti") or {}).items():
        if _est(dove) not in _TIPI or _est(dove) != (_est(nuovo) if nuovo else ".docx") or _posti(letto) < 3 or vuoti >= _posti(letto):   # un .odt salvato col nome .docx non si apre (1/1/2027)
            continue
        if detti is None:
            detti = {x[0].rstrip(".;,") for p in _pezzi(testo) for x in p.lisce}
            tutto = "\n".join(detti)
        cose = _da_cercare(str(letto))
        quanto = sum(capo in tutto if posti else capo in detti for capo, posti in cose) / max(1, len(cose))
        if quanto >= .7 and quanto > meglio[1] and not (toglie and quanto < 1):
            meglio = (str(dove), quanto)
    return meglio[0]


def _resta_fuori(righe: list[_Riga], fila: dict, pezzi: list[_Pezzo], altrove: list[str]) -> list[str] | None:
    """Quello che l'AI ha scritto e nel modulo non ha un posto. None = e' tanto, o un posto ce l'aveva: il suo documento dice di piu'."""
    fisse = {tuple(t for c in r.caselle if (t := c.fissi[0].rstrip(".;,"))) for r in righe if not any(c.posti for c in r.caselle)}
    dette = _parole(" ".join([*(f for r in righe for c in r.caselle for f in c.fissi), *(v for _j, cc in fila.values() for c in cc for _a, _b, v in c)]).lower())
    sopra_e_sotto, fuori, usati = _parole(" ".join(altrove)), [], {j for j, _c in fila.values()}
    mancate = [(_parole(" ".join(f for c in r.caselle for f in c.fissi)), any(c.posti or not c.testo.strip() for c in r.caselle)) for i, r in enumerate(righe) if i not in fila] + [(_parole(t), True) for t in altrove if _POSTO.search(t)]
    for j, p in enumerate(pezzi):
        intero = " ".join(x[0] for x in p.lisce if x[0])
        sue = _parole(intero)
        if j in usati or _SOLO_SEGNI.fullmatch(intero) or tuple(t for x in p.lisce if (t := x[0].rstrip(".;,"))) in fisse or sue and sue <= sopra_e_sotto:
            continue
        if j == 0 and sue and sue <= dette and not any(x.isdigit() for x in sue):   # il titolo col nome accanto: «Richiesta di tessera - Fulvio Bassi»
            continue
        if p.tabella or len(intero) > 90 or any(s in _CASELLE + _CROCI + _SEGNATE[:-1] for s in intero) or not sue:
            return None
        if any(posti and (not parole or parole & sue) or len(parole & sue) * 2 >= min(len(parole), len(sue)) > 0 for parole, posti in mancate):
            return None
        fuori.append(p.celle[0])
    return fuori if len(fuori) <= 2 else None


def _torna(c: _Casella, scritta: str, cella: str) -> bool:
    """Nella casella riempita ci sono le stesse lettere, nello stesso ordine, di quella dell'AI: niente di doppio e niente di perso."""
    lettere = lambda t: [x for x in _liscia(_DA_SCRIVERE.sub("", t))[0] if x.isalnum()]  # noqa: E731
    return not c.testo.strip() or any(che in ("casella", "lettere") for _a, _b, che in c.posti) or lettere(scritta) == lettere(cella)


def _scritta(c: _Casella, cambi: list) -> str:
    t = c.testo
    for a, b, nuovo in sorted(cambi, reverse=True):
        t = t[:a] + nuovo + t[b:]
    return t


def fai(dati: bytes, nome: str, testo: str) -> tuple[bytes, list[str], list[str]] | None:
    """(il modulo riempito, che cosa c'e' nei posti, quello che l'AI aveva aggiunto e li' non ha posto). None = non si puo' di sicuro."""
    famiglia, pezzi = _TIPI.get(_est(nome), ""), _pezzi(testo)
    if not famiglia or not pezzi or len(str(testo)) > _LUNGO or len(pezzi) > _TANTI:
        return None
    croce_e_no = any(s in str(testo) for s in _CROCI) and any(s in str(testo) for s in _SPUNTE)   # «✓» e «✗» insieme: li' la croce vuol dire no

    def dentro(z):
        cambia_parole.si_puo_toccare(z)
        tutti = cambia_parole._pezzi(z, famiglia)
        corpo = next((k for k in tutti if k.endswith(("word/document.xml", "content.xml"))), "")
        if not corpo:
            return None
        x, come, gruppi = tutti[corpo]
        righe = _righe(x, gruppi, famiglia)
        if len(righe) > _TANTI:
            return None
        miei = _rimesse_in_riga(righe, pezzi, croce_e_no)
        if (fila := _in_fila(righe, miei, croce_e_no)) is None:
            return None
        parole = {i: n for i, r in enumerate(righe) if (n := sum(sum(y.isalpha() for y in c.testo) >= 3 for c in r.caselle))}
        if sum(parole.values()) < 4 or sum(n for i, n in parole.items() if i in fila) < sum(parole.values()) * .7:
            return None
        altrove = [_liscia("".join(n.testo for n in nodi))[0] for k, (_x, _c, gg) in tutti.items() if k != corpo for nodi, _r in gg]
        if (in_piu := _resta_fuori(righe, fila, miei, altrove)) is None:
            return None
        valori = " \n ".join(_liscia(v)[0] for _j, cc in fila.values() for c in cc for _a, _b, v in c)
        if any(c.posti and len(f := c.fissi[0]) >= 3 and _trova(valori, f, 0, len(valori)) >= 0 for i, r in enumerate(righe) if i not in fila for c in r.caselle):   # due righe del modulo scritte in una sola: «Nome: Fulvio Cognome: Bassi»
            return None
        messi, attese = [], []
        for i, r in enumerate(righe):
            cambi = fila[i][1] if i in fila else [[] for _ in r.caselle]
            attese.append([_scritta(c, v) for c, v in zip(r.caselle, cambi)])
            if any(cambi):
                if len(r.caselle) == len(miei[fila[i][0]].celle) and not all(map(_torna, r.caselle, attese[-1], miei[fila[i][0]].celle)):
                    return None
                messi.append(" | ".join(" ".join(t.split()) for t in attese[-1])[:160])
                for c, v in zip(r.caselle, cambi):
                    cambia_parole._segna(c.nodi, v)
        if sum(len(v) for _j, cc in fila.values() for v in cc) < 2:
            return None
        nuovo = cambia_parole._riscritto(x, gruppi, " ")
        passo = cambia_parole._DOVE[famiglia][1]
        if [[" ".join(c.testo.split()) for c in r.caselle] for r in _righe(nuovo, cambia_parole._gruppi(nuovo, passo), famiglia)] != [[" ".join(t.split()) for t in r] for r in attese]:   # riletto: se non dice quello che deve, non si usa
            return None
        return {corpo: nuovo.encode(come)}, messi, in_piu
    try:
        fatto = cambia_parole._apri_documento(dati, dentro)
        return (_coi_pezzi(dati, fatto[0]), fatto[1], fatto[2]) if fatto else None
    except (cambia_parole.Errore, ValueError, KeyError, LookupError):
        return None


def _coi_pezzi(dati: bytes, nuovi: dict[str, bytes]) -> bytes:
    import io
    import zipfile
    fuori = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(dati)) as z, zipfile.ZipFile(fuori, "w", zipfile.ZIP_DEFLATED) as n:
        for v in z.infolist():
            n.writestr(v, nuovi.get(v.filename, z.read(v)), compress_type=v.compress_type)
    return fuori.getvalue()


def detto(dove: str, messi: list[str], in_piu: list[str]) -> str:
    solo = re.split(r"[\\/]", dove)[-1]
    return (f"\n(Dall'app: e' il modulo vero, «{solo}», con la sua intestazione, le tabelle e i caratteri; riempiti solo i posti: " + "; ".join(messi[:30]) + f". Il modulo vuoto e' rimasto com'era."
            + (" Questo nel modulo non aveva un posto e non c'e': «" + "», «".join(in_piu) + "»." if in_piu else "") + " Di' all'utente dov'e', e che cosa resta da scrivere a mano. Non rifarlo.)")
