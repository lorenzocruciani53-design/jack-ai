"""I codici fiscali, le partite IVA e gli IBAN di un elenco li controlla il programma (2/1/2027).

«Dei codici fiscali non vanno d'accordo coi dati, mi trovi quali?»: provando Jack con un'AI vera, su sedici righe ne ha accusate due giuste e ne ha saltate tre sbagliate, a occhio. Le regole sono
scritte: le lettere del cognome e del nome, l'anno, il mese, il giorno (piu' 40 per le femmine), la lettera di controllo. Il comune si dice solo se non e' scritto: quello di nascita quasi mai c'e'.
Gira sul server quando si legge un foglio, e da' all'AI le righe che non tornano, con il perche'."""
from __future__ import annotations

import re
from datetime import date

from . import codice_fiscale as cf
from . import conti_esatti
from .quale_riga import liscio

_LO_VUOLE = re.compile(r"\b(?:codic[ei] fiscal[ei]|cod\.? ?fisc\w*|c\.?f\.?|partit[ae] iva|p\.? ?iva|iban|tax codes?|vat numbers?)\b")
_CONTROLLA = re.compile(r"\b(?:control\w+|verific\w+|sbagliat\w|sbagli\w*|errat\w|error\w|giust\w|corrett\w|correttezz\w|valid\w|torna\w*|tornan\w*|d'accordo|d accordo|corrispond\w*|coincid\w*|trov\w+|check|wrong|valid|mismatch\w*|rifiutat\w|scartat\w|respint\w)\b")
_SPAZI = re.compile(r"[\s.\-_/]+")
_OMOCODIA = dict(zip("LMNPQRSTUV", "0123456789"))
_CIFRE = (6, 7, 9, 10, 12, 13, 14)
_FEMMINA, _MASCHIO = frozenset("f femmina femminile donna female w d".split()), frozenset("m maschio maschile uomo male u".split())
RIGHE, _DETTE = 20_000, 40


def _data(t: str) -> date | None:
    for come in (r"(?P<a>\d{4})-(?P<m>\d{1,2})-(?P<g>\d{1,2})(?:[ T]00:00(?::00)?)?", r"(?P<g>\d{1,2})[/.\-](?P<m>\d{1,2})[/.\-](?P<a>\d{4})"):
        if m := re.fullmatch(come, t.strip()):
            try:
                return date(int(m["a"]), int(m["m"]), int(m["g"]))
            except ValueError:
                return None
    return None


def fiscale(codice: str, cognome: str = "", nome: str = "", sesso: str = "", nato: date | None = None, insieme: str = "") -> list[str]:
    """Che cosa non torna fra quel codice e quei dati. «insieme»: cognome e nome in una casella sola, in un ordine che non si sa."""
    c = _SPAZI.sub("", str(codice)).upper()
    if not re.fullmatch(r"[A-Z0-9]{16}", c):
        return [f"ha {len(c)} caratteri invece di 16" if len(c) != 16 else "contiene segni che in un codice fiscale non ci sono"]
    d = "".join(_OMOCODIA.get(x, x) if i in _CIFRE else x for i, x in enumerate(c))
    if not re.fullmatch(r"[A-Z]{6}\d\d[ABCDEHLMPRST]\d\d[A-Z]\d{3}[A-Z]", d):
        return ["non e' scritto come un codice fiscale (sei lettere, anno, lettera del mese, giorno, comune, lettera finale)"]
    male, giorno = [], int(d[9:11])
    femmina = giorno > 40
    if insieme:
        pezzi = insieme.split()
        giri = [(" ".join(pezzi[:i]), " ".join(pezzi[i:])) for i in range(1, len(pezzi))]
        if giri and not any({(cf._tre(cf._lettere(a)), cf._tre(cf._lettere(b), True)), (cf._tre(cf._lettere(b)), cf._tre(cf._lettere(a), True))} & {(c[:3], c[3:6])} for a, b in giri):
            male.append(f"le prime sei lettere, {c[:6]}, non sono quelle di «{insieme[:60]}»")
    if cognome and cf._lettere(cognome) and (sue := cf._tre(cf._lettere(cognome))) != c[:3]:
        male.append(f"le tre lettere del cognome {cognome[:40]} sono {sue}, nel codice c'e' {c[:3]}")
    if nome and cf._lettere(nome) and (sue := cf._tre(cf._lettere(nome), True)) != c[3:6]:
        male.append(f"le tre lettere del nome {nome[:40]} sono {sue}, nel codice c'e' {c[3:6]}")
    if nato:
        if int(d[6:8]) != nato.year % 100:
            male.append(f"l'anno di nascita e' {nato.year}, nel codice c'e' {d[6:8]}")
        if (mese := cf._LETTERA_MESE.index(d[8])) != nato.month - 1:
            male.append(f"il mese di nascita e' {cf._MESI[nato.month - 1]} (lettera {cf._LETTERA_MESE[nato.month - 1]}), nel codice c'e' {d[8]}, che e' {cf._MESI[mese]}")
        if giorno - 40 * femmina != nato.day:
            male.append(f"il giorno di nascita e' il {nato.day}, nel codice c'e' {giorno - 40 * femmina}" + (f" (scritto {giorno}: per le femmine si aggiunge 40)" if femmina else ""))
    elif not 1 <= giorno - 40 * femmina <= 31:
        male.append(f"il giorno, {giorno}, non esiste")
    s = liscio(str(sesso)).strip(" .")
    if s in _MASCHIO and femmina or s in _FEMMINA and not femmina:
        male.append(f"il sesso scritto e' {str(sesso).strip()[:12]}, ma il giorno nel codice e' {giorno}: e' quello di {'una femmina' if femmina else 'un maschio'}")
    if cf.controllo(c[:15]) != c[15]:
        male.append(f"la lettera finale, di controllo, dovrebbe essere {cf.controllo(c[:15])} e c'e' {c[15]}")
    return male


def partita_iva(t: str) -> list[str]:
    n = re.sub(r"^IT", "", _SPAZI.sub("", str(t)).upper())
    if not n.isdigit() or len(n) != 11:
        return [f"ha {len(n)} cifre invece di 11" if n.isdigit() else "non sono undici cifre"]
    return [] if conti_esatti.partita_iva(n) else ["la cifra finale, di controllo, non torna: c'e' un numero scritto male"]


def iban(t: str) -> list[str]:
    v = _SPAZI.sub("", str(t)).upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", v):
        return ["non e' scritto come un IBAN"]
    if (serve := conti_esatti._LUNGHI.get(v[:2], len(v))) != len(v):
        return [f"ha {len(v)} caratteri invece di {serve}"]
    torna = int("".join(str(int(x, 36)) for x in v[4:] + v[:4])) % 97 == 1
    if torna and v[:2] in ("IT", "SM"):
        torna = bool(re.fullmatch(r"[A-Z]\d{10}[A-Z0-9]{12}", v[4:])) and conti_esatti.codice_cin(v[5:]) == v[4]
    return [] if torna else ["le due cifre di controllo non tornano: c'e' un carattere scritto male"]


_COLONNE = (("fiscale", r"(?:codice|cod\.?) ?fisc\w*\.?|c\.? ?f\.?|codice fiscale .{0,20}|tax code"), ("piva", r"(?:partita|part\.?|p\.?) ?iva|vat(?: number)?"), ("iban", r"iban(?: .{0,20})?|codice iban"),
            ("insieme", r"(?:cognome|nome) e (?:cognome|nome)|cognome nome|nome cognome|nominativo|(?:atleta|alunno|alunna|socio|dipendente|cliente|persona|iscritto|bambino|bambina|full name|name)"), ("cognome", r"cognome|surname|last name"),
            ("nome", r"nome|first name"), ("sesso", r"sesso|genere|sex|gender|m ?/ ?f"), ("nato", r"(?:data (?:di )?)?nascita|nat[oa](?: il| ?/ ?a il)?|data nasc\.?|nato/a(?: il)?|date of birth|birth ?date|dob"))
_COME = tuple((k, re.compile(r)) for k, r in _COLONNE)


def _testa(riga: list[str]) -> dict[str, int]:
    fuori: dict[str, int] = {}
    for i, v in enumerate(riga[:200]):
        t = liscio(v[:60]).strip(" :*")
        if t and (k := next((k for k, r in _COME if r.fullmatch(t)), "")) and k not in fuori:
            fuori[k] = i
    return fuori


def controlla(righe: list[list[str]]) -> tuple[list[str], list[str], int] | None:
    """(che cosa si e' controllato, le righe che non tornano, quante righe guardate) di un foglio. None = li' non c'e' niente da controllare."""
    dove = next(((i, q) for i, r in enumerate(righe[:25]) if {"fiscale", "piva", "iban"} & (q := _testa(r)).keys() and len([v for v in r if v]) > 1), None)
    if not dove:
        return None
    i, q = dove
    male, viste, con = [], 0, set()
    for r in righe[i + 1:RIGHE]:
        v = {k: r[c].strip() if c < len(r) else "" for k, c in q.items()}
        codici = {k: v[k] for k in ("fiscale", "piva", "iban") if v.get(k)}
        if not codici:
            continue
        viste += 1
        nato = _data(v.get("nato", ""))
        perche = []
        for k, x in codici.items():
            if k == "fiscale" and not (x.isdigit() and len(x) == 11):   # di una ditta e' la partita IVA
                due = v.get("cognome"), v.get("nome") if v.get("cognome") else ""
                trovati = fiscale(x, due[0] or "", due[1] or "", v.get("sesso", ""), nato, "" if due[0] else v.get("insieme", "") or v.get("nome", ""))
                con |= {n for n, c in (("cognome", due[0]), ("nome", due[1]), ("sesso", v.get("sesso")), ("data di nascita", nato)) if c} | ({"cognome e nome"} if not due[0] and (v.get("insieme") or v.get("nome")) else set())
            else:
                trovati = iban(x) if k == "iban" else partita_iva(x)
            perche += [("" if k == "fiscale" else "partita IVA: " if k == "piva" else "IBAN: ") + p for p in trovati]
        if perche:
            chi = " ".join(x for x in (v.get("cognome"), v.get("nome") or v.get("insieme")) if x) or next((x for x in r if x), "")
            male.append(f"{chi[:80]} ({', '.join(codici.values())[:80]}): " + "; ".join(perche))
    return (sorted(con), male, viste) if viste else None


def lo_vuole(chiesto) -> bool:
    t = liscio(str(chiesto or "")[:6000])
    return bool(_LO_VUOLE.search(t) and _CONTROLLA.search(t))


def _fogli(testo: str) -> list[tuple[str, list[list[str]]]]:
    """Le righe di un documento letto: «[Foglio: Soci]», «Rossi | Ada | (vuota)»; un CSV coi suoi segni."""
    fuori: list[tuple[str, list[list[str]]]] = [("", [])]
    righe = testo[:3_000_000].splitlines()
    segno = " | " if any(" | " in r for r in righe[:30]) else next((s for s in (";", "\t", ",") if sum(s in r for r in righe[:10]) >= min(2, len(righe))), " | ")
    for r in righe:
        if m := re.match(r"\[Foglio: ?(.{0,80})\]\s*\Z", r.strip()):
            fuori.append((m[1], []))
        elif r.strip():
            fuori[-1][1].append(["" if c.strip() == "(vuota)" else c.strip().strip('"') for c in r.split(segno)[:200]])
    return [(n, rr) for n, rr in fuori if rr]


def nota_dei_testi(chiesto, testi: dict[str, str]) -> str:
    """Lo stesso, dei documenti appena letti: {dove sta: che cosa c'e' scritto}."""
    if not lo_vuole(chiesto):
        return ""
    return nota([(" - ".join(x for x in (re.split(r"[\\/]", str(d))[-1] if len(testi) > 1 else "", f) if x), rr) for d, t in list(testi.items())[:12] if isinstance(t, str) for f, rr in _fogli(t)], chiesto)


def nota(fogli, chiesto: str) -> str:
    """fogli: (il nome, le righe) di ognuno. "" = non l'ha chiesto, o non c'e' niente da controllare."""
    if not lo_vuole(chiesto):
        return ""
    fuori = []
    for nome, righe in fogli:
        if not (c := controlla(righe)):
            continue
        con, male, viste = c
        fuori.append((f"[{nome}] " if nome else "") + f"{viste} righe guardate una per una" + (f", con {', '.join(con)}" if con else "") + (
            f": NON TORNANO {len(male)}:\n" + "\n".join(f"  - {m}" for m in male[:_DETTE]) + (f"\n  (e altre {len(male) - _DETTE})" if len(male) > _DETTE else "") + "\n  Tutte le altre tornano." if male else ": tornano tutte."))
    return ("\n\nCODICI CONTROLLATI DA JACK, con le regole vere (usa questi: non rifarli a occhio, non aggiungere altre righe e non toglierne; il comune non e' stato confrontato, perche' qui non si sa):\n" + "\n".join(f"- {x}" for x in fuori) + "\n") if fuori else ""
