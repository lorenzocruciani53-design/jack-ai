"""«Prendi quella dei vulcani, anzi no, quella dei dinosauri, e me la sposti dentro Scuola. L'altra lasciala dove sta» (26/12/2026).

Provando Jack con un'AI vera, sono state spostate tutte e due, e nella risposta c'era scritto che quella dei vulcani era rimasta sul desktop. Chi detta si corregge anche sulle cose, non solo sui numeri
(si_corregge): vale l'ultima che ha detto, e quella di prima non si tocca.
- scelte(): (le parole scartate, quelle giuste). Si guarda la parola che corregge («anzi no», «no aspetta», «scusa») e se prima e dopo la frase e' fatta uguale: «quella dei… quella dei…», «la cartella…
  la cartella…», «la fattura di… quella di…»;
- nota(): che cosa vale, in fondo alla richiesta che legge l'AI;
- fermo(): sul PC non si sposta, rinomina, butta o comprime il file scartato, ne' «l'altro» che deve restare dov'e', se fra quelli visti c'e' quello giusto.
Nel dubbio non si ferma niente. Solo regole; gira sul server."""
from __future__ import annotations

import fnmatch
import json
import re

from . import si_corregge
from .quale_riga import liscio

_I = re.IGNORECASE
_QUELLO = r"(?:quell[aoie]|quel|the one|the ones|den|das|die|celui|celle|ceux|celles|el|la|los|las|o|a|os|as)"
_ARTICOLO = r"(?:il|lo|la|i|gli|le|un|una|uno|the|my|der|die|das|den|dem|le|la|les|el|los|las|o|a|os|as|mio|mia)"
_DI = r"(?:di|del|dello|della|dei|degli|delle|da|dal|dalla|con|col|per|of|from|with|for|von|vom|mit|fur|du|des|de|d|do|dos|das|avec|pour|con|para|com|su|sul|sulla|sui|about|uber|sur|sobre|in|nel|nella|at|im|au)"
_RIEMPIE = frozenset("ecco ehm eh uhm cioe ossia volevo dire intendevo dico prendi piglia metti quindi meglio i mean uh um also ich meine je veux quiero decir quer dizer".split())
_VUOTE = frozenset(("il lo la i gli le l un una uno di del dello della dei degli delle da dal dalla dai con col per su sul sulla sui in nel nella nei nelle a al alla ai alle e ed o che chi quella quello quelle quelli quel mia mio mie miei sua suo tua tuo "
                    "the of from with for my your one ones that this der die das den dem von vom mit fur im am du des de d les el los las do dos avec pour para com sobre uber about sur "
                    "cartella cartelle file files document documento documenti foto foglio folder ordner datei dossier fichier carpeta archivo pasta ficheiro no non scusa aspetta anzi").split())
# «venerdì alla stessa ora, anzi no, venerdì il dottore è fuori»: un giorno ripetuto non e' il nome della cosa. I numeri li guarda gia' si_corregge
_GIORNI = frozenset(("lunedi martedi mercoledi giovedi venerdi sabato domenica oggi domani dopodomani ieri mattina pomeriggio sera notte ora ore giorno giorni settimana mese anno monday tuesday wednesday thursday friday saturday sunday "
                     "montag dienstag mittwoch donnerstag freitag samstag sonntag lundi mardi mercredi jeudi vendredi samedi dimanche lunes martes miercoles jueves viernes domingo segunda terca quarta quinta sexta").split())
_QUANTO = re.compile(r"\d+|un[oa]?|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|undici|dodici|tredici|quattordici|quindici|sedici|venti|trenta|quaranta|cinquanta|cento|mille|primo|secondo|terzo|mezz[oa]|euro|stess[aoie]|or[ae]|"
                     r"one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|half|since|zwei|drei|vier|deux|trois|quatre|dos|tres|cuatro|dois")
_FUNZIONE = _VUOTE - frozenset("cartella cartelle file files document documento documenti foto foglio folder ordner datei dossier fichier carpeta archivo pasta ficheiro".split())
_FINISCE = re.compile(r"[.;:!?\n]| (?:e|ed|ma|che|poi|quindi|perche|cosi|and|but|then|because|und|aber|dann|et|mais|puis|y|pero|luego|mas|depois) ")
_TIENI = re.compile(r"\b(?:tien|lasci|lascia|non (?:la|lo|le|li)? ?(?:tocc|spost|cancell)|rest[aoi]|keep|leave|behalt|lass|garde|laisse|deja|deixa|guarda)")
_CHE_COSE = re.compile(r"\b(?:sposta|spost|metti|mett|copi|rinomin|chiam|butt|cancell|elimin|cestin|comprim|zip|apri|prend|pigli|stamp|mand|port|archivi|move|put|copy|rename|delete|remove|open|take|print|verschieb|losch|umbenenn|nimm|druck|deplac|supprim|renomm|prends|imprim|"
                       r"muev|mover|borr|elimin|renombr|toma|apag|renome|pega|abre|abrir)\w*")


def _parole(t: str) -> list[str]:
    return [p for p in re.findall(r"[^\W_]{2,}", t) if p not in _VUOTE and p not in _RIEMPIE]


def _fino_a_li(pezzi: list[str]) -> list[str]:
    """«quella di Verdi nella cartella Pagate» -> «quella di Verdi»: quello che viene dopo e' il posto, non la cosa."""
    viste = False
    for i, p in enumerate(pezzi):
        if p not in _VUOTE:
            viste = True
        elif viste and p in _FUNZIONE:
            return pezzi[:i]
    return pezzi


def _allineate(prima: str, dopo: str) -> tuple[list[str], list[str]] | None:
    """Prima e dopo la parola che corregge la frase e' fatta uguale? «quella dei vulcani» / «quella dei dinosauri», «la fattura di Rossi» / «quella di Verdi», «il preventivo di marzo» / «di aprile»."""
    pp, dd = re.findall(r"[^\W_]+", prima)[-10:], re.findall(r"[^\W_]+", dopo)
    while dd and dd[0] in _RIEMPIE:
        dd.pop(0)
    dd = dd[:7]
    if len(dd) < 2 or not pp:
        return None
    uno, due = dd[0], dd[1]
    quello, articolo, di = (lambda w: re.fullmatch(r"quell[aoie]|quel|celui|celle|ceux|celles", w)), (lambda w: re.fullmatch(_ARTICOLO, w)), (lambda w: re.fullmatch(_DI, w))
    if quello(uno) and di(due) or uno == "the" and due in ("one", "ones"):   # «quella dei dinosauri»: prima c'e' «quella dei …», o «la ricerca dei …»
        i = next((k for k in range(len(pp) - 2, -1, -1) if quello(pp[k]) and di(pp[k + 1])), None)
        if i is None:
            i = next((k - 1 for k in range(len(pp) - 2, 0, -1) if di(pp[k]) and pp[k - 1] not in _FUNZIONE), None)
            if i is None:
                return None
            return pp[i + 1:], _fino_a_li(dd[1:])
        return pp[i:], _fino_a_li(dd)
    if di(uno) and uno not in ("in", "a", "da", "per", "for", "de", "con"):   # «di aprile»: prima c'e' «di marzo»
        i = next((k for k in range(len(pp) - 2, max(-1, len(pp) - 5), -1) if pp[k] == uno), None)
        return (pp[i:], _fino_a_li(dd)) if i is not None else None
    nome = 1 if articolo(uno) else 0   # «la cartella Bozze», «cartella Bozze»: prima c'e' «la cartella Vecchi lavori»
    if len(dd) > nome + 1 and len(dd[nome]) > 3 and dd[nome] in pp[:-1] and dd[nome] not in _GIORNI:
        i = len(pp) - 1 - pp[::-1].index(dd[nome])
        return (pp[i:], [dd[nome], *_fino_a_li(dd[nome + 1:])]) if i < len(pp) - 1 else None   # «la riga di gennaio, scusa, la riga di febbraio»
    if nome and len(dd) > 2 and len(dd[2]) > 3 and dd[2] in pp and dd[1] not in _VUOTE:   # «the Rossi folder, no wait, the Verdi folder»
        i = len(pp) - 1 - pp[::-1].index(dd[2])
        return (pp[i - 1:i + 1], dd[1:3]) if i and pp[i - 1] not in _FUNZIONE else None
    return None


def scelte(chiesto) -> list[tuple[tuple[str, ...], tuple[str, ...]]]:
    """[(parole scartate, parole giuste)], solo quando si legge in un modo solo."""
    if not isinstance(chiesto, str) or not chiesto.strip():
        return []
    t, fuori, da = " ".join(liscio(chiesto[:6000]).replace("\n", " . ").split()), [], 0
    for m in si_corregge._MARCHE.finditer(t):
        prima, dopo = t[max(da, m.start() - 160):m.start()], t[m.end():m.end() + 120].lstrip(" ,.…–-")
        prima = re.split(r"[.;:!?] ", prima)[-1].rstrip(" ,.…–-")
        taglio = _FINISCE.search(dopo)
        dopo, resto = dopo[:taglio.start()] if taglio else dopo, dopo[taglio.start():][:60] if taglio else ""
        da = m.end()
        dopo = dopo.split(",")[0]
        if not _CHE_COSE.search(prima) and not _CHE_COSE.search(resto) and not _CHE_COSE.search(dopo) or _TIENI.search(dopo):
            continue
        if not (coppia := _allineate(prima, dopo)):
            continue
        scartate, giuste = _parole(" ".join(coppia[0])), _parole(" ".join(coppia[1]))
        solo_prima, solo_dopo = [p for p in scartate if p not in giuste][:3], [p for p in giuste if p not in scartate][:3]
        if solo_prima and solo_dopo and len(scartate) <= 5 and not all(_QUANTO.fullmatch(p) for p in solo_prima) and not all(_QUANTO.fullmatch(p) for p in solo_dopo):
            fuori.append((tuple(solo_prima), tuple(solo_dopo)))
    return fuori


def nota(chiesto) -> str:
    """Per chi legge la richiesta: quale vale. "" = non si e' corretto."""
    cc = [(s, g) for s, g in scelte(chiesto) if not all(p in si_corregge._N_MESE or p in _GIORNI for p in (*s, *g))]   # i mesi e i giorni li dice gia' si_corregge
    return "l'utente si e' corretto, e vale l'ultima cosa che ha detto: " + "; ".join(f"«{' '.join(g)}», e non «{' '.join(s)}», che non va toccato" for s, g in cc) + "." if cc else ""


def dei_messaggi(messages: list[dict]) -> str:
    """Tutte le correzioni dell'ultimo messaggio dell'utente: numeri, giorni e prezzi (si_corregge), e le cose."""
    from . import dieta
    sue = dieta._di_utente(messages)
    return " ".join(x for x in (si_corregge.dei_messaggi(messages), nota(sue[-1]) if sue else "") if x)


# ---- sul PC: il file scartato, e «l'altro» che resta dov'e'

_L_ALTRO = re.compile(r"\bl['’ ]?altr[oa] (?:lasci|non (?:l[oa] )?(?:tocc|spost|cancell|rinomin|muov)|rest[ai]|deve restare|stia|sta )|\b(?:lascia(?:mi)?(?: stare)?|non (?:toccare|spostare|cancellare|muovere)) l['’ ]?altr[oa]\b|"
                      r"\b(?:leave|don['’ ]?t touch|do not touch) the other(?: one)?\b|\bthe other(?: one)? (?:stays|should stay|leave)|\b(?:die|das|den) andere?n? (?:lass|bleibt|soll bleiben|nicht)|\bl['’ ]?autre,? (?:laisse|reste|ne (?:la|le) touche)|"
                      r"\b(?:la otra|el otro) (?:dejal|se queda|no (?:la|lo) toques)|\b(?:a outra|o outro) (?:deixa|fica|nao)", _I)
_TOCCANO = {"sposta": "SPOSTATO", "rinomina": "RINOMINATO", "cestina": "FATTO", "copia": "FATTO", "comprimi": "FATTO", "converti": "FATTO", "stampa": "FATTO"}
_VOCE = re.compile(r"(?m)^- ([^\n]{1,200}?)(?:/(?= \(|$)| — |, \d{1,2}/\d{1,2}/)")


def _radice(p: str) -> str:
    return p[:5] if len(p) > 5 else p


def _ha(nome: str, parole) -> bool:
    pezzi = re.findall(r"[^\W_]+", liscio(re.split(r"[\\/]", str(nome).rstrip("/\\"))[-1]))
    return any(x.startswith(_radice(p)) if len(p) > 3 else x == p for p in parole for x in pezzi)


def _visti(stato: dict) -> list[str]:
    """I nomi dei file e delle cartelle che il PC ha gia' fatto vedere."""
    fuori = []
    for t in (stato.get("letti_pc") or ())[-8:]:
        fuori += [re.split(r"[\\/]", n.strip().rstrip("/\\"))[-1] for n in _VOCE.findall(str(t)[:60_000])]
    for f in stato.get("fatti_pc") or ():
        if f[0] == "pc_file_cambia":
            fuori += re.findall(r"«([^»\n]{1,160})»", str(f[2])[:4000])
    return list(dict.fromkeys(n for n in fuori if n))


def _quali(a: dict, visti: list[str]) -> list[str]:
    file = a.get("file")
    file = [file] if isinstance(file, str) else [str(x) for x in file or []]
    if not file and a.get("cartella"):   # la cartella intera
        file = [str(a["cartella"])]
    return list(dict.fromkeys(n for f in file for n in ([v for v in visti if fnmatch.fnmatch(liscio(v), liscio(re.split(r"[\\/]", f)[-1]))] if "*" in f else [f])))


def fermo(stato: dict, azione: str, a: dict, chiesto) -> str:
    """La frase per l'AI, "" = niente da dire."""
    if azione not in _TOCCANO or not isinstance(chiesto, str) or not (coppie := scelte(chiesto)) and not _L_ALTRO.search(liscio(chiesto[:6000])):
        return ""
    visti = _visti(stato)
    file = _quali(a, visti)
    if not file:
        return ""
    giusti = [v for v in visti if any(_ha(v, g) and not _ha(v, s) for s, g in coppie)]
    scartati = [f for f in file if any(_ha(f, s) and not _ha(f, g) for s, g in coppie)]
    detto = "; ".join(f"«{' '.join(g)}», e non «{' '.join(s)}»" for s, g in coppie)
    perche = f"l'utente si e' corretto: vuole {detto}"
    if not scartati and _L_ALTRO.search(liscio(chiesto[:6000])):   # «l'altra lasciala dove sta»: quella che ha nominato si', l'altra no
        comuni = {p for v in visti for p in _parole(liscio(v)) if sum(_ha(x, [p]) for x in visti) >= 2}
        if not giusti:
            sue = [p for p in _parole(liscio(chiesto[:6000])) if len(p) > 3 and p not in comuni]
            nominati = [v for v in visti if any(_ha(v, [p]) for p in sue)]
            giusti = nominati if len(nominati) == 1 else []
        if len(giusti) >= 1 and len(set(visti)) <= 12:
            scartati = [f for f in file if not any(liscio(re.split(r"[\\/]", f.rstrip("/\\"))[-1]) == liscio(g) for g in giusti) and any(liscio(re.split(r"[\\/]", f.rstrip("/\\"))[-1]) == liscio(v) for v in visti)
                        and not _ha(f, [p for g in giusti for p in _parole(liscio(g)) if p not in comuni])]
            perche = "l'utente ha detto di lasciare l'altro dove sta"
    if not scartati or coppie and not giusti and stato.get("scartato_detto"):
        return ""
    stato["scartato_detto"] = True
    resta = [f for f in file if f not in scartati]
    nomi = ", ".join(f"«{re.split(r'[\\/]', f.rstrip('/' + chr(92)))[-1]}»" for f in scartati[:6])
    fatti = [g for g in giusti if any(f[0] == "pc_file_cambia" and f"«{g}»" in str(f[2]) and not str(f[2]).startswith("NON") for f in stato.get("fatti_pc") or ())]
    poi = (" Rifai cosi': pc_file_cambia " + json.dumps({**{k: v for k, v in a.items() if k in ("azione", "cartella", "in", "nomi", "per")}, "file": resta}, ensure_ascii=False) if resta and azione != "rinomina" else
           f" Quello giusto e' «{fatti[0]}», e l'hai gia' sistemato: non spostare altro." if fatti else f" Quello giusto e' «{giusti[0]}»: fai la stessa cosa con lui, e basta." if giusti else " Cerca quello giusto.")
    return f"NON {_TOCCANO[azione]}: {perche}. {nomi} resta dov'e' e com'e'.{poi}"
