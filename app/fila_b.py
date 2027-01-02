"""La fila B di una verifica: le stesse domande in un altro ordine, e le risposte mescolate (2/1/2027).

«Nei banchi stanno attaccati e copiano: mi prepari anche la fila B?». Provando Jack con un'AI vera: riscriveva tutto a mano, metteva «E l'osso della domanda qui sopra» sotto a un'altra domanda, l'intestazione
della scuola finiva in mezzo al testo, e le soluzioni le contava a occhio. Qui il documento e' quello vero, coi suoi paragrafi spostati interi:
- una domanda che parla di quella sopra le resta attaccata; «tutte le altre», «nessuna delle precedenti» restano in fondo; «A e B», vero e falso non si mescolano;
- se ci sono parti, o un testo da leggere, ogni domanda resta nella sua;
- i numeri e le lettere si rifanno, «Fila A» diventa «Fila B» anche nell'intestazione, e le soluzioni si calcolano da quelle della fila A.
Solo Word, con una risposta per riga. Se qualcosa non si capisce non si tocca niente, e fa l'AI. Sta sul server."""
from __future__ import annotations

import itertools
import json
import random
import re
import zipfile
import zlib

from . import al_posto_suo, argini, bibliografia_in_ordine, cambia_parole, nel_documento, originale_resta, scritto_dall_app
from .quale_riga import liscio

_VERIFICA = re.compile(r"\b(?:verific\w|compit[oi]|test|quiz|domand[ae]|esam[ei]|questionari[oi]|prov[ae]|crocett\w|risposta multipla|exam|questions?)\b")
_FILA = re.compile(r"\b(?:fil[ae]|version[ei]|varian(?:te|ti)|row|version)\s{1,3}[«\"']?([a-d])[»\"']?(?:\s?,\s?[«\"']?([a-d])[»\"']?(?![^\W_]))?(?:\s?(?:,|e|ed|and)\s[«\"']?([a-d])[»\"']?)?(?![^\W_])")
_MESCOLA = re.compile(r"\b(?:mescol\w+|rimescol\w+|mischi\w+|shuffl\w+|scambi\w+)\b|\b(?:in |un |con (?:un |l')?|l')?(?:altro |altr')ordine\b|\bordin[ei] (?:divers\w|differente|cambiat\w)|\bdivers[oi] ordin[ei]\b|\bcambi\w* (?:l')?ordine\b")
_STESSE = re.compile(r"\b(?:stess[ei]|medesim[ei]|same) (?:\d{1,2} )?(?:domand|quesit|eserciz|question)\w+")
_NUOVE = re.compile(r"\bdomand[ae] (?:divers[ae]|nuov[ae]|simil[ei]|differenti|equivalenti|in piu)\b|\b(?:altr[ae]|nuov[ae]) domand[ae]\b|\bcambi\w* (?:i numeri|i dati|le domande|i valori)\b|\bpiu (?:facil|difficil|semplic)\w+")
_COSI_NON_COPIANO = re.compile(r"\b(?:mescol|rimescol|mischi|scambi|cambi)\w{0,8} (?:[\w']{1,15} ){0,4}?(?:domand[ae]|rispost[ae]|quesit[oi])\b[^.!?\n]{0,80}\b(?:cop[io]\w{0,6}|banch\w|vicin\w|dispari|accanto)")   # «…cosi' non copiano»: e' per darne due diverse
_FERME = re.compile(r"\brispost[ae] (?:lascial[ae]|restano|come (?:sono|stanno)|nello stesso ordine|ferm[ae])|\b(?:senza (?:mescolare|cambiare|toccare)|non (?:mescolare|cambiare|toccare)) (?:l'ordine delle |le )?rispost[ae]")
_NON_LE_DOMANDE = re.compile(r"\bdomand[ae] (?:lascial[ae]|restano|nello stesso ordine|ferm[ae])|\b(?:senza (?:mescolare|cambiare|toccare)|non (?:mescolare|cambiare|toccare)) (?:l'ordine delle |le )?domand[ae]|\bsolo le rispost[ae]")
_SOLUZIONI = re.compile(r"\b(?:soluzion[ei]|rispost[ae] (?:giust[ae]|esatt[ae]|corrett[ae])|correttore|chiav[ei]|answer key)\b")

_DOMANDA = re.compile(r"\W{0,4}(?:(?:domanda|quesito|esercizio|es\.?|n\.?|n°)\s{0,2}(?:n\.?\s?|n°\s?)?)?(\d{1,3})\s{0,2}(?:[.):°]|[-–]\s)", re.I)
_RISPOSTA = re.compile(r"\s{0,60}+[\[(□☐○◯]?\s{0,20}+([A-Ha-h])\s{0,2}[).\]:]\s{0,200}+(\S.*)", re.S)
_ULTIMA = re.compile(r"\W{0,3}(?:tutt[ei] (?:le|i|e|quell)|tutt[ei] e? ?(?:due|tre|quattro)|nessun[ao]? (?:dell|di|risposta|e)|nessun[ao]\W*$|non (?:lo )?so\b|altro\W*$|all of|none of)", re.I)
_PARLA_DI_LETTERE = re.compile(r"\b(?i:sia|solo|risposte?|le|la|entrambe|both)\s+(?:la\s+)?[«\"]?[A-H][»\"]?\b(?:\s+(?:e|che|o|and|sia)\b|\W*$)|^\W*[A-H]\s(?:e|ed|o|and)\s[A-H]\W*$|\b(?i:le prime due|le ultime due|la prima e la|entrambe)\b")
_DI_SOPRA = re.compile(r"\b(?:qui |di |la )?sopra\b|\b(?:domanda|risposta|quesito|esercizio|punto|frase|figura|testo) (?:precedente|di prima|qui sopra)\b|\bprecedente domanda\b|\bappena (?:detto|trovat\w|calcolat\w|nominat\w)\b|\bstess[oa] (?:osso|figura|testo|brano|personaggio|problema|dato|dati)\b", re.I)
_NUMERO_DI_UN_ALTRA = re.compile(r"\b(domand[ae]|quesit[oi]|eserciz[io]{1,2})(\s{1,2}(?:n\.?\s?|n°\s?)?)(\d{1,3})\b", re.I)
_TESTO = re.compile(r"(<w:t(?:\s[^<>]*)?>)([^<]*)(</w:t>)")
_COPPIA = re.compile(r"(?<![\w.,])(\d{1,3})\s{0,3}(?:[.):=|\-–→>°]\s{0,3}){0,3}(?:risposta\s|lettera\s|la\s)?[\[(«\"]?([A-Ha-h])(?![\w'’])")


def chiesta(chiesto) -> dict | None:
    """{"file": ["B"], "domande": True, "risposte": True, "soluzioni": True}. None = non vuole questo."""
    t = liscio(str(chiesto or "")[:6000])
    if not _VERIFICA.search(t) or _NUOVE.search(t) or not (_MESCOLA.search(t) or _STESSE.search(t)):
        return None
    lettere = sorted({x.upper() for m in _FILA.finditer(t) for x in m.groups() if x and x != "a"})
    if not lettere and not re.search(r"\b(?:due|altra|seconda|un'altra) (?:file|versioni|fila|versione)\b", t) and not _COSI_NON_COPIANO.search(t):
        return None
    return {"file": lettere or ["B"], "domande": not _NON_LE_DOMANDE.search(t), "risposte": not _FERME.search(t), "soluzioni": bool(_SOLUZIONI.search(t))}


# ------------------------------------------------------------------ com'e' fatta la verifica

def _scheletro(testi: list[str]) -> list[list[dict]] | None:
    """Le parti, ognuna con le sue domande: {"da", "a": i paragrafi, "n": il numero, "risposte": [(paragrafo, lettera, testo)]}. None = non si capisce, o i numeri li mette Word da solo."""
    a_mano = [i for i, t in enumerate(testi) if (m := _DOMANDA.match(t)) and len(t) > m.end()]
    capi, atteso, con_risposte = [], None, lambda i: (r := [k for k in range(i + 1, min(len(testi), i + 12)) if testi[k].strip()]) and any(_RISPOSTA.match(testi[k]) for k in r[:4])  # noqa: E731
    for i in a_mano:
        n = int(_DOMANDA.match(testi[i])[1])
        if atteso is None and n != 1 or atteso is not None and n not in (atteso, 1):
            if atteso is not None and not con_risposte(i):
                continue   # «3. » dentro al testo di un'altra
            return None
        capi.append((i, n))
        atteso = n + 1
    if len(capi) < 3:
        return None
    parti, parte = [], []
    for k, (i, n) in enumerate(capi):
        fine = capi[k + 1][0] if k + 1 < len(capi) else len(testi)
        risposte = [(j, m[1], m[2].strip()) for j in range(i + 1, fine) if (m := _RISPOSTA.match(testi[j]))]
        piene = [j for j in range(i, fine) if testi[j].strip()]
        ultima = piene[-1]
        if risposte:
            if [x[1].upper() for x in risposte] != list("ABCDEFGH"[:len(risposte)]) or len(risposte) < 2 or any(risposte[0][0] < j < risposte[-1][0] and j not in {x[0] for x in risposte} for j in piene):
                return None
            ultima = risposte[-1][0]
        dopo = [j for j in piene if j > ultima]
        parte.append({"da": i, "a": ultima, "n": n, "risposte": risposte, "testo": testi[i][_DOMANDA.match(testi[i]).end():].strip()})
        if dopo or k + 1 < len(capi) and capi[k + 1][1] == 1:   # «Parte seconda», il testo da leggere: da li' comincia un'altra parte
            parti.append(parte)
            parte = []
    if parte:
        parti.append(parte)
    if sum(bool(q["risposte"]) for p in parti for q in p) < 2:
        return None
    return parti


def _insieme(parte: list[dict]) -> list[list[dict]]:
    """Le domande che vanno tenute una sotto l'altra."""
    gruppi = []
    for q in parte:
        if gruppi and _DI_SOPRA.search(q["testo"]):
            gruppi[-1].append(q)
        else:
            gruppi.append([q])
    return gruppi


def _mescolate(risposte: list[tuple], caso: random.Random, giusta: int | None, gia: list[list[int]]) -> list[int]:
    """In che ordine vanno le risposte di una domanda."""
    testi, tanti = [r[2] for r in risposte], len(risposte)
    fermi = list(range(tanti))
    if any(_PARLA_DI_LETTERE.search(t) for t in testi) or {liscio(t).strip(" .") for t in testi} in ({"vero", "falso"}, {"si", "no"}, {"true", "false"}):
        return fermi
    libere = [i for i in fermi if not _ULTIMA.match(testi[i])]
    if [*libere, *(i for i in fermi if i not in libere)] != fermi or len(libere) < 2:   # «tutte le altre» in mezzo: l'ha messa li' lui
        return fermi
    coda = fermi[len(libere):]
    tutti = [list(p) for p in itertools.islice(itertools.permutations(libere), 720)]
    peso = lambda p: 3 * sum(p + coda == g for g in [fermi, *gia]) + (2 * sum(p.index(giusta) == (g.index(giusta)) for g in [fermi, *gia] if giusta in g) if giusta in p else 0) + 0.3 * sum(a == b for a, b in zip(p, libere)) + caso.random()  # noqa: E731
    return min(tutti, key=peso) + coda


def piano(parti: list[list[dict]], che: dict, seme: int, giuste: dict[int, int], gia: list[dict] = ()) -> dict:
    """{"ordine": [[domande di ogni parte]], "risposte": {domanda: l'ordine}}. giuste: {posto della domanda nella fila A: quale risposta}. gia: i piani delle altre file."""
    caso, tutte = random.Random(seme), [q for p in parti for q in p]
    posto = {id(q): i for i, q in enumerate(tutte)}
    chiama = [(i, tutte.index(r)) for i, q in enumerate(tutte) for m in _NUMERO_DI_UN_ALTRA.finditer(q["testo"][:2000]) for r in next((p for p in parti if any(x is q for x in p)), []) if r["n"] == int(m[3]) and tutte.index(r) < i]   # «Guarda la domanda 5»: nella fila B la 5 deve stare prima
    meglio = None
    for _ in range(300 if che["domande"] else 1):
        ordine = []
        for p in parti:
            gruppi = _insieme(p)
            if che["domande"]:
                caso.shuffle(gruppi)
            ordine.append([q for g in gruppi for q in g])
        fila = [posto[id(q)] for p in ordine for q in p]
        voto = sum(3 * (k == i) + (0.5 * (k and fila[k - 1] == i - 1)) for k, i in enumerate(fila)) + sum(2 * (a == b) for g in gia for a, b in zip(fila, g["fila"]))
        voto += sum(50 * (fila.index(i) < fila.index(r)) for i, r in chiama[:40])
        if giuste and len(giuste) > 2:
            voto += sum(giuste.get(k) is not None and giuste.get(k) == giuste.get(i) for k, i in enumerate(fila))
        if meglio is None or voto < meglio[0]:
            meglio = voto, ordine, fila
    risposte = {posto[id(q)]: _mescolate(q["risposte"], caso, giuste.get(posto[id(q)]), [g["risposte"][posto[id(q)]] for g in gia]) if che["risposte"] and q["risposte"] else list(range(len(q["risposte"]))) for q in tutte}
    return {"ordine": meglio[1], "fila": meglio[2], "risposte": risposte}


# ------------------------------------------------------------------ il documento

def _prima_scritta(pezzo: str, come: re.Pattern, nuova) -> str | None:
    """Cambia la prima scritta del paragrafo: il numero o la lettera, col suo grassetto."""
    for m in _TESTO.finditer(pezzo):
        if m[2].strip():
            if not (q := come.match(m[2])):
                if re.match(r"\W*\Z", m[2]):   # «(» o una casellina da sola
                    continue
                return None
            return pezzo[:m.start(2)] + m[2][:q.start(1)] + nuova(q[1]) + m[2][q.end(1):] + pezzo[m.end(2):]
    return None


_CIFRE, _LETTERA = re.compile(r"\D{0,24}?(\d{1,3})(?!\d)"), re.compile(r"\W*([A-Ha-h])(?![^\W_])")


def _coi_numeri(pezzo: str, nuovi: dict[int, int]) -> str | None:
    """«secondo la domanda 3»: il numero nuovo di quella domanda. «Domanda 3:» in cima al paragrafo e' il suo titolo, e l'ha gia' cambiato _prima_scritta."""
    suo = lambda g, m: int(m[3]) in nuovi and bool(re.search(r"\w", g[:m.start()]))  # noqa: E731
    testo = nel_documento._testo_word(pezzo)
    servono = sum(suo(testo, m) for m in _NUMERO_DI_UN_ALTRA.finditer(testo))
    if not servono:
        return pezzo
    fatti, prima = 0, ""

    def uno(m):
        nonlocal prima
        davanti, prima = prima, prima + m[2]

        def cambia(q):
            nonlocal fatti
            if not (int(q[3]) in nuovi and re.search(r"\w", davanti + m[2][:q.start()])):
                return q[0]
            fatti += 1
            return q[1] + q[2] + str(nuovi[int(q[3])])
        return m[1] + _NUMERO_DI_UN_ALTRA.sub(cambia, m[2]) + m[3]
    fatto = _TESTO.sub(uno, pezzo)
    return fatto if fatti == servono else None


def _letta(dati: bytes, nome: str):
    """(il documento com'e' scritto, i suoi paragrafi, le parti). None = non si capisce."""
    if not nome.lower().endswith((".docx", ".docm")):
        return None

    def fai(z: zipfile.ZipFile):
        with z:
            cambia_parole.si_puo_toccare(z)
            if "word/document.xml" not in z.namelist() or z.getinfo("word/document.xml").file_size > cambia_parole._PEZZO_MASSIMO:
                return None
            x, _come = cambia_parole._leggi_xml(z.read("word/document.xml"))
            return x, nel_documento._blocchi_word(x, "")
    letto = cambia_parole._apri_documento(dati, fai)
    if not letto:
        return None
    x, blocchi = letto
    parti = _scheletro([b.testo if b.che == "p" else "" if not b.testo.strip() else "\x00" for b in blocchi])
    if not parti:
        return None
    for q in (q for p in parti for q in p):
        if any(b.che != "p" for b in blocchi[q["da"]:q["a"] + 1]) or any(bibliografia_in_ordine._fermo_li(x[b.da:b.a]) for b in blocchi[q["da"]:q["a"] + 1]):
            return None
    return x, blocchi, parti


def fatta(dati: bytes, nome: str, lettera: str, p: dict) -> bytes | None:
    """Il documento della fila «lettera», secondo il piano."""
    letta = _letta(dati, nome)
    if not letta:
        return None
    x, blocchi, parti = letta
    tutte, pezzi, da = [q for parte in parti for q in parte], [], 0
    dove = {i: k for k, i in enumerate(p["fila"])}   # la domanda i della A, al posto k
    for k, i in enumerate(p["fila"]):
        q, suo = tutte[i], tutte[k]
        numero, ferme = suo["n"], {j for j, _l, _t in q["risposte"]}
        parte = next(z for z in parti if any(y is q for y in z))
        nuovi = {y["n"]: tutte[dove[tutte.index(y)]]["n"] for y in parte}
        corpo = []
        for j in range(q["da"], q["a"] + 1):
            fra = x[blocchi[j].a:blocchi[j + 1].da] if j < q["a"] else ""
            pezzo = x[blocchi[j].da:blocchi[j].a]
            if j in ferme:
                n = [r[0] for r in q["risposte"]].index(j)
                lui = q["risposte"][p["risposte"][i][n]]
                pezzo = _prima_scritta(x[blocchi[lui[0]].da:blocchi[lui[0]].a], _LETTERA, lambda v, n=n: "ABCDEFGH"[n] if v.isupper() else "abcdefgh"[n])
            elif j == q["da"]:
                pezzo = _prima_scritta(pezzo, _CIFRE, lambda _v: str(numero))  # noqa: B023
            if pezzo is None or (pezzo := _coi_numeri(pezzo, nuovi)) is None:
                return None
            corpo.append(pezzo + fra)
        pezzi.append(x[da:blocchi[suo["da"]].da] + "".join(corpo))
        da = blocchi[suo["a"]].a
    nuovo = "".join(pezzi) + x[da:]

    def scrivi(z: zipfile.ZipFile):
        from . import stesso_documento
        with z:
            _x, come = cambia_parole._leggi_xml(z.read("word/document.xml"))
            return stesso_documento._riscritto(z, {"word/document.xml": nuovo.encode(come)})
    fuori = cambia_parole._apri_documento(dati, scrivi)
    for prima, dopo in ((f"{c} A", f"{c} {lettera}") for c in ("Fila", "Versione", "Compito")):   # anche nell'intestazione di ogni pagina
        try:
            fuori = cambia_parole.cambia(fuori, nome, prima, dopo, tanti=True)[0]
        except cambia_parole.Errore:
            continue
    return fuori if _torna(fuori, nome, tutte, p) else None


def _torna(dati: bytes, nome: str, tutte: list[dict], p: dict) -> bool:
    """Riletta: le stesse domande con le stesse risposte, coi numeri e le lettere in fila."""
    letta = _letta(dati, nome)
    if not letta or len(nuove := [q for parte in letta[2] for q in parte]) != len(tutte):
        return False
    return all(nuove[k]["n"] == tutte[k]["n"] and len(nuove[k]["risposte"]) == len(tutte[i]["risposte"]) and [r[2] for r in nuove[k]["risposte"]] == [tutte[i]["risposte"][j][2] for j in p["risposte"][i]] for k, i in enumerate(p["fila"]))


# ------------------------------------------------------------------ le soluzioni

def soluzioni(testi: list[str], tutte: list[dict]) -> dict[int, int]:
    """{il posto della domanda nella fila A: quale risposta e' giusta}, da un foglio con «1 - B, 2 - C…». {} se non ci sono tutte."""
    if len({q["n"] for q in tutte}) < len(tutte):   # due parti, e i numeri ricominciano
        return {}
    servono = {q["n"]: (i, len(q["risposte"])) for i, q in enumerate(tutte) if q["risposte"]}
    for t in testi:
        trovate: dict[int, str] = {}
        for m in _COPPIA.finditer(str(t or "")[:200_000]):
            if int(m[1]) in servono and "ABCDEFGH".index(m[2].upper()) < servono[int(m[1])][1]:
                if trovate.setdefault(int(m[1]), m[2].upper()) != m[2].upper():
                    trovate = {}
                    break
        if servono and len(trovate) == len(servono):
            return {servono[n][0]: "ABCDEFGH".index(x) for n, x in trovate.items()}
    return {}


def _le_sue(p: dict, tutte: list[dict], giuste: dict[int, int]) -> dict[int, str]:
    """{numero nella fila nuova: la lettera giusta}"""
    return {tutte[k]["n"]: "ABCDEFGH"[p["risposte"][i].index(giuste[i])] for k, i in enumerate(p["fila"]) if i in giuste}


# ------------------------------------------------------------------ con l'AI

def _dove(dove: str, lettera: str) -> str:
    cartella, nome = re.match(r"(.*[\\/])?([^\\/]*)\Z", dove, re.S).groups()
    capo, punto, tipo = nome.rpartition(".")
    nuovo = re.sub(r"(?i)\b(fila|versione|compito)([\s_-]?)a\b", lambda m: m[1] + m[2] + (lettera if m[0][-1].isupper() else lettera.lower()), capo)
    return (cartella or "") + (nuovo if nuovo != capo else f"{capo} fila {lettera}") + punto + tipo


def _racconto(c: dict) -> str:
    s = c["sue"]
    return (f" Nella fila {c['lettera']} le domande sono, in ordine, le numero {', '.join(map(str, c['numeri']))} della fila A"
            + (". SOLUZIONI DELLA FILA " + c["lettera"] + ", calcolate dal programma (se le ha chieste scrivile nella risposta, cosi' come sono): " + ", ".join(f"{n} - {x}" for n, x in s.items()) + "." if s else
               ". Le soluzioni non le so calcolare, perche' quelle della fila A non le ho viste tutte: se servono, leggile e dimmele con pc_file_leggi prima di scriverle."))


async def nota(stato: dict, chiesto, testi: dict[str, str], prendi) -> str:
    """La fila B gia' pronta, provata sul documento vero."""
    if stato.get("modo") == "piano" or not stato.get("sul_pc") or not (che := chiesta(chiesto)):
        return ""
    if c := stato.get("fila_b"):   # le soluzioni della A lette dopo
        if not c[0]["sue"] and (giuste := soluzioni([t for d, t in testi.items() if d != c[0]["dove"]], c[0]["tutte"])) and not any(x["fatto"] for x in c):
            stato.pop("fila_b")
            for x in c:
                scritto_dall_app.ritira(stato, x)
            return await nota(stato, chiesto, {c[0]["dove"]: c[0]["letto"], **testi}, prendi)
        return ""
    buoni = [d for d, t in list(testi.items())[:8] if str(d).lower().endswith((".docx", ".docm")) and _scheletro([r for r in str(t or "")[:600_000].split("\n") if r.strip()])]
    if len(buoni) != 1:
        return ""
    try:
        dati, nome, dove = await prendi(buoni[0])
        letta = await argini.in_corsia("documenti", _letta, dati, nome) if dati else None
        if not letta:
            return ""
        tutte = [q for p in letta[2] for q in p]
        giuste = soluzioni([t for d, t in testi.items() if d != buoni[0]], tutte)
        pronte, piani = [], []
        for x in che["file"]:
            p = piano(letta[2], che, zlib.crc32(nome.encode() + dati[:4000] + x.encode()), giuste, piani)
            if not await argini.in_corsia("documenti", fatta, dati, nome, x, p):
                return ""
            piani.append(p)
            c = scritto_dall_app.lavoro(dove, chiesto, lettera=x, piano=p, numeri=[tutte[i]["n"] for i in p["fila"]], sue=_le_sue(p, tutte, giuste), tutte=tutte, letto=testi[buoni[0]], chieste=che["soluzioni"])
            pronte.append({**c, "in": _dove(dove, x), "resta": True})
    except Exception as exc:  # noqa: BLE001 - e' un aiuto: se va male, il lavoro si fa come prima
        print(f"[fila B] saltata: {type(exc).__name__}: {exc}")
        return ""
    stato["fila_b"] = pronte
    al_posto_suo.promessa(stato, [scritto_dall_app.chiamata(c) for c in pronte])
    return "".join(f"\n\n(Dall'app, non dall'utente) LA FILA {c['lettera']} E' GIA' PRONTA, fatta sul documento vero: stessi caratteri, stessa intestazione, domande e risposte mescolate, quelle legate fra loro rimaste vicine, «tutte le altre» "
                   f"in fondo.{_racconto(c)} Non riscriverla a mano: pc_file_cambia {json.dumps(scritto_dall_app.chiamata(c)[1], ensure_ascii=False)}. «{originale_resta.solo(c['dove'])}» resta com'e'." for c in pronte)


def _quale(stato: dict, azione: str, a: dict) -> dict | None:
    """La chiamata corta, o la fila B rifatta a mano."""
    if azione not in ("scrivi", "copia", "riscrivi") or "dati" in a:
        return None
    detto = liscio(f"{scritto_dall_app._file(a) if azione == 'scrivi' else ''} {a.get('nomi') or ''}")
    for c in stato.get("fila_b") or ():
        corto = scritto_dall_app._corto(c["in"])
        if corto in detto or re.search(rf"\b(?:fila|versione|compito)[\s_-]?{c['lettera'].lower()}\b", detto) and re.search(r"\.doc[xm]\b", detto) and not _SOLUZIONI.search(detto):
            return c
    return None


def sua(stato: dict, azione: str, a: dict) -> bool:
    c = _quale(stato, azione, a)
    return bool(c) and not (c["fatto"] and not scritto_dall_app.e_pronto(azione, a) and c.get("detto"))


async def fai(stato: dict, a: dict, prendi, esegui) -> str:
    c = _quale(stato, str(a.get("azione") or ""), a)
    if c["fatto"]:
        c["detto"] = True
        return f"E' GIA' FATTO: «{originale_resta.solo(c['fatto'])}» c'e', ed e' quella giusta.{_racconto(c)} Rispondi all'utente."
    dati, nome, dove = await prendi(c["dove"])
    fatto = await argini.in_corsia("documenti", fatta, dati, nome, c["lettera"], c["piano"]) if dati else None
    if not fatto:
        stato["fila_b"] = [x for x in stato["fila_b"] if x is not c]
        scritto_dall_app.ritira(stato, c)
        return "NON SCRITTO: il documento adesso e' diverso, e l'app non riesce a farlo da sola. Fallo tu: le stesse domande in un altro ordine, quelle che parlano di quella sopra sempre sotto alla loro."
    esito, no = await scritto_dall_app.metti(stato, c, {"azione": "scrivi", "file": [scritto_dall_app._file(a) if str(a.get("azione")) == "scrivi" else c["in"]], "testo": a.get("testo")}, dove, fatto, esegui)
    return esito if no else esito + _racconto(c)


def manca(stato: dict, risposta) -> str:
    """Le soluzioni scritte nella risposta sono quelle giuste? Una volta."""
    for c in stato.get("fila_b") or ():
        if not c["fatto"] or not c["sue"] or not c["chieste"] or c.get("ricordate") or not isinstance(risposta, str):
            continue
        pezzo = re.split(rf"(?i)\bfila\s+[«\"*]{{0,3}}{c['lettera']}\b", risposta)
        dette = [{int(m[1]): m[2].upper() for m in _COPPIA.finditer(x.replace("*", ""))} for x in (risposta, *pezzo[1:])]
        if not any(all(d.get(n) == x for n, x in c["sue"].items()) for d in dette):
            c["ricordate"] = True
            return (f"Le soluzioni della fila {c['lettera']} che hai scritto non sono quelle giuste, o ne manca qualcuna. Il programma le ha calcolate sul documento che ha creato: " + ", ".join(f"{n} - {x}" for n, x in c["sue"].items())
                    + ". Riscrivi la risposta con queste, una per riga.")
    return ""
