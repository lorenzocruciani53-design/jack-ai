"""«Il modulo del centro estivo me lo compili per Viola?»: i dati erano tutti giusti, e il modulo non era piu' quello (1/1/2027).

Provando Jack con un'AI vera: ha letto il modulo Word, l'ha riscritto parola per parola in un documento nuovo coi dati al posto delle righe vuote, e l'ha salvato. Via l'intestazione del Comune, il pie' di pagina, la tabella
delle settimane, i caratteri: un foglio che allo sportello non prendono. L'app ha il modulo vero, e dal testo dell'AI sa che cosa va in ogni posto: lo riempie lei.
- quale():  fra i documenti letti ce n'e' uno con dei posti vuoti, e quello che sta per scrivere e' lui, riempito;
- fai():    il modulo vero, e cambiano solo i posti; None se il testo dell'AI dice anche altro (allora resta com'e');
- detto():  che cosa ci ha messo.
Il modulo vuoto non si tocca. Solo regole, sul server: vale anche per i Jack non aggiornati."""
from __future__ import annotations

import difflib
import re

from . import cambia_parole

_TIPI = {".docx": "word", ".docm": "word", ".odt": "libre"}
_VUOTO = r"_{3,}|\.{5,}|…{2,}|(?:_ ){3,}_?"
_CASELLE, _SEGNATE = "☐□◻▢❏❑", "☒☑✓✔✗✘x×"
_POSTO = re.compile(rf"(?P<vuoto>{_VUOTO})|(?P<casella>[{_CASELLE}]|\[ ?\])")
_ALTRO_LAVORO = re.compile(r"(?i)\b(?:togli\w*|lev(?:a|ami|are)|elimina\w*|accorci\w*|semplific\w*|riscriv\w*|traduc\w*|traduzion\w*|cambi(?:a|ami|are) (?:il|la) (?:testo|modulo|titolo|grafica)|modulo nuovo|nuovo modulo|rifa\w* (?:il|da capo)|impagin\w*|un altro formato)\b")
_TANTI = 600


def _tipo(nome) -> str:
    return _TIPI.get("." + str(nome or "").rsplit(".", 1)[-1].lower(), "")


def _posti(testo) -> int:
    return len(_POSTO.findall(str(testo or "")[:60_000]))


def _pezzi(testo) -> list[str]:
    """Le righe del testo dell'AI; una riga di tabella, una casella alla volta."""
    fuori = []
    for r in str(testo or "")[:60_000].split("\n"):
        r = re.sub(r"^\s*(?:#{1,4}\s+|[-*•]\s+(?=\S))", "", r).replace("**", "")
        if re.fullmatch(r"[\s|:-]*", r):
            continue
        fuori += [c.strip() for c in r.strip().strip("|").split(" | ")] if " | " in r else [r.strip()]
    return [x for x in fuori if x]


_UGUALI = str.maketrans("’‘“”–—\u00a0\t", "''\"\"-- \u0020")


def _piano(t: str) -> str:
    return t.translate(_UGUALI).lower()


def _come(riga: str) -> tuple[re.Pattern, list[tuple[int, int, str]]] | None:
    """Quel paragrafo, coi posti vuoti che possono contenere qualunque cosa. None = non ha posti."""
    posti = [(m.start(), m.end(), m.lastgroup) for m in _POSTO.finditer(riga)]
    if not posti and re.search(r"[^\W\d_][^\n:]{0,80}:\s*$", riga):   # «Nome e cognome:», e niente dopo
        posti = [(len(riga.rstrip()), len(riga), "fine")]
    if not posti:
        return None
    fuori, da = "", 0
    for a, b, che in posti[:12]:
        fuori += r"\s*".join(re.escape(x) for x in _piano(riga[da:a]).split()) if riga[da:a].strip() else ""
        fuori = (r"\s*" if riga[da:a][:1].isspace() else "") + fuori if not da and not fuori.startswith(r"\s*") else fuori
        fuori += r"\s*" + (rf"([{_CASELLE}{_SEGNATE}]|\[ ?[x✓]? ?\])" if che == "casella" else r"([^\n]{0,300}?)") + r"\s*"
        da = b
    fuori += r"\s*".join(re.escape(x) for x in _piano(riga[da:]).split())
    return re.compile(fuori + r"\s*"), posti[:12]


def _valori(riga: str, come, pezzo: str) -> list[tuple[int, int, str]] | None:
    """I cambi da fare in quel paragrafo perche' dica quello che dice «pezzo». None = non e' lui."""
    m = come[0].fullmatch(_piano(pezzo))
    if not m:
        return None
    cambi = []
    for i, (a, b, che) in enumerate(come[1], 1):
        v = pezzo[m.start(i):m.end(i)].strip()
        if che == "casella":
            if v.strip("[] ") and v.strip("[] ").lower() not in _CASELLE:
                cambi.append((a, b, "[X]" if riga[a] == "[" else "☒"))
        elif v and not re.fullmatch(rf"(?:{_VUOTO}|[\s_.…/-])*", v):
            cambi.append((a, b, (" " if che == "fine" and a and not riga[a - 1].isspace() else "") + v))
    return cambi


def _in_fila(righe: list[str], pezzi: list[str]) -> dict[int, int]:
    """Quale pezzo del testo sta in quale paragrafo, nello stesso ordine: «Nome e cognome» c'e' tre volte."""
    comi = [_come(r) for r in righe]
    piane, dette = [" ".join(_piano(r).split()) for r in righe], [" ".join(_piano(p).split()) for p in pezzi]

    def punti(i: int, j: int) -> int:
        lettere = sum(c.isalpha() for c in _POSTO.sub("", righe[i]))
        if comi[i]:
            return 0 if _valori(righe[i], comi[i], pezzi[j]) is None else 4 if lettere >= 3 else 1
        if piane[i] == dette[j]:
            return 4 if lettere >= 3 else 1
        return 2 if lettere >= 12 and abs(len(piane[i]) - len(dette[j])) < len(piane[i]) * .3 and difflib.SequenceMatcher(None, piane[i], dette[j]).ratio() > .86 else 0
    n, m = len(righe), len(pezzi)
    meglio = [[0] * (m + 1) for _ in range(n + 1)]
    valgono = [[punti(i, j) for j in range(m)] for i in range(n)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            meglio[i][j] = max(meglio[i + 1][j], meglio[i][j + 1], valgono[i][j] + meglio[i + 1][j + 1] if valgono[i][j] else 0)
    fuori, i, j = {}, 0, 0
    while i < n and j < m:
        if valgono[i][j] and meglio[i][j] == valgono[i][j] + meglio[i + 1][j + 1]:
            fuori[i], i, j = j, i + 1, j + 1
        elif meglio[i][j] == meglio[i + 1][j]:
            i += 1
        else:
            j += 1
    return fuori


def quale(stato: dict, a: dict, chiesto) -> str:
    """Il modulo letto che sta per riscrivere, o ""."""
    from . import nessuno_fuori   # solo qui: si appoggia a tante altre
    nuovo = next((str(x) for x in (a["file"] if isinstance(a.get("file"), list) else [a.get("file")]) if x), "")
    testo = str(a.get("testo") or "") or nessuno_fuori._tutto(a)
    if stato.get("dal_modello") or len(testo) < 80 or a.get("sostituisci") or a.get("in_fondo") or a.get("in_cima") or _ALTRO_LAVORO.search(str(chiesto or "")[:3000]):
        return ""
    pezzi, meglio = _pezzi(testo)[:_TANTI], ("", 0.0)
    for dove, letto in (stato.get("documenti_letti") or {}).items():
        if not _tipo(dove) or nuovo and _tipo(nuovo) != _tipo(dove) or _posti(letto) < 3 or _posti(testo) >= _posti(letto):
            continue
        righe = [r for r in _pezzi(letto)[:_TANTI] if sum(c.isalpha() for c in r) >= 3]
        quanto = len([i for i in _in_fila(righe, pezzi)]) / max(1, len(righe))
        if quanto >= .7 and quanto > meglio[1]:
            meglio = (str(dove), quanto)
    return meglio[0]


def fai(dati: bytes, nome: str, testo: str) -> tuple[bytes, list[str], list[str]] | None:
    """(il modulo riempito, che cosa c'e' nei posti, quello che l'AI aveva aggiunto e li' non ha posto). None = non si puo' di sicuro."""
    famiglia, pezzi = _tipo(nome), _pezzi(testo)[:_TANTI]
    if not famiglia or not pezzi:
        return None

    def dentro(z):
        cambia_parole.si_puo_toccare(z)
        tutti = cambia_parole._pezzi(z, famiglia)
        corpo = next((k for k in tutti if k.endswith(("word/document.xml", "content.xml"))), "")
        if not corpo:
            return None
        x, come, gruppi = tutti[corpo]
        vivi = [nodi for nodi, riserva in gruppi if not riserva and "".join(n.testo for n in nodi).strip()][:_TANTI]
        righe = ["".join(n.testo for n in nodi) for nodi in vivi]
        fila = _in_fila(righe, pezzi)
        parole = [i for i, r in enumerate(righe) if sum(c.isalpha() for c in r) >= 3]
        if len(parole) < 4 or sum(i in fila for i in parole) < len(parole) * .7:
            return None
        altrove = " ".join(_piano("".join(n.testo for n in nodi)) for _x, _c, gg in tutti.values() for nodi, _r in gg)
        in_piu = [p for j, p in enumerate(pezzi) if j not in fila.values() and sum(c.isalnum() for c in p) >= 3 and _piano(p) not in altrove]
        if len(in_piu) > 2 or any(len(p) > 90 for p in in_piu):   # ci ha messo anche altro: il suo documento dice di piu'
            return None
        messi = []
        for i, j in fila.items():
            if (c := _come(righe[i])) and (cambi := _valori(righe[i], c, pezzi[j])):
                cambia_parole._segna(vivi[i], cambi)
                messi.append(" ".join(pezzi[j].split())[:120] if re.search(r"[^\W_]{2}", pezzi[j]) else f"{righe[i - 1].strip()[:80]}: {pezzi[j]}")
        if len(messi) < 2:
            return None
        capo = "</w:t><w:br/><w:t xml:space=\"preserve\">" if famiglia == "word" else "<text:line-break/>"
        return {corpo: cambia_parole._riscritto(x, gruppi, capo).encode(come)}, messi, in_piu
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
