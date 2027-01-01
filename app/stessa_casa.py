"""«Gli indirizzi per le buste: una sola per quelli che abitano insieme, e solo per chi c'è scritto posta» (1/1/2027).

Provando Jack con un'AI vera: di sedici invitati da spedire ha fatto una busta a testa, ci ha messo anche quelli «a mano», e ha detto «raggruppando quelli che abitano insieme». Chi sta con chi lo dice l'indirizzo, e a metterli
insieme ci arriva un programma:
- buste():   dalla tabella con nomi e indirizzi, una voce per casa: i nomi, la via, il cap e la città; solo le righe che vuole l'utente, e l'indirizzo nuovo se sta scritto nelle note;
- nota():    sotto al foglio appena letto, le buste già pronte;
- metti():   nel documento che sta per scrivere ci sono proprio quelle, ognuna una volta.
Solo regole. Sta sul server."""
from __future__ import annotations

import re

from . import conti_a_programma, nessuno_fuori
from .quale_riga import liscio

_COSA = r"(?:bust\w|letter\w|partecipazion\w|invit\w|etichett\w|cartolin\w|copi\w|pacc\w|bombonier\w|circolar\w|bollettin\w|fogli\w?|avvis\w|volantin\w|rig\w|biglietto|biglietti|indirizz\w|envelopes?|labels?|letters?|invitations?|cards?)"
_CASA = (r"(?:famigli\w|cas[ae]|nucle\w|indirizz\w|abitazion\w|coppi\w|appartament\w|household|address|family|(?:quell[ie]|chi|le persone|quanti|tutti quelli) (?:che )?(?:abit|sta|viv|convivono)\w*(?: insieme| nella stessa casa| allo stesso indirizzo)|"
         r"chi ha lo stesso indirizzo|(?:those|people) (?:who )?(?:live|living) together)")
_SERVE = re.compile(rf"\b(?:un[ao]?|1|one|single) (?:sol[ao] |single )?{_COSA}(?: sol[ao])?\b[^.;!?\n]{{0,40}}?\b(?:per|a|ad|for|to) (?:ogni |ciascun\w |tutta la |each |every )?{_CASA}\b"
                    r"|\b(?:abit|viv|stann|sta|live)\w* (?:insieme|nella stessa casa|allo stesso indirizzo|together)\b|\bstesso indirizzo\b|\braggrupp\w+ per (?:famigli\w|indirizz\w|cas[ae])\b")
_VIA, _CAP, _CITTA, _PROV = re.compile(r"indirizz|\bvia\b|address|street|domicili|residenz"), re.compile(r"\bcap\b|c\.a\.p|\bzip|postal|postcode"), re.compile(r"citta|comune|localita|\bcity|\btown|\bpaese\b"), re.compile(r"\bprov")
_COGNOME, _NOME = re.compile(r"cognom|surname|last name|famiglia"), re.compile(r"\bnom[ei]\b|nominativ|invitat|client|soci|destinatari|condomin|persona|\bname")
_NOTE = re.compile(r"\bnot[ae]\b|annotaz|osservaz|notes?\b|commenti")
_STRADA = r"(?:via|viale|v\.le|piazza|p\.za|piazzale|corso|c\.so|largo|vicolo|strada|contrada|localita|borgo|lungomare|salita|calle|traversa)"
_TRASLOCO = re.compile(r"\b(?:cambiat\w|trasferit\w|traslocat\w|nuov\w|adesso|ora|moved|new)\b")
_DA_QUANDO = re.compile(r"\b(?:da|dal|dall'|from) (?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|\d{1,2}[ /])|\b(?:cambiera|trasferira|andra|traslochera|forse)\b")
_INDIRIZZO = re.compile(rf"\b({_STRADA}\s[^,;\n\d]{{2,40}}?,?\s?(?:n\.?\s?)?\d{{1,4}}(?:\s?/\s?\w{{1,3}}|[a-zA-Z](?!\w))?)(?:[\s,;-]+(\d{{5}}))?(?:[\s,;-]+([A-ZÀ-Ý][\w'’ ]{{2,30}}?))?(?=\s*(?:\(|[,;.]|$))", re.I)
_SOLO = re.compile(r"\b(?:solo|soltanto|solamente|only|just)\b")
_TRANNE = re.compile(r"\b(?:tranne|esclus\w+|eccetto|except|meno che)\b")
_TIPI = ("word", "docx", "pdf", "testo", "txt", "odt", "documento", "")


def _piano(t) -> str:
    return " ".join(liscio(str(t or "")[:6000]).replace("’", "'").split())


def serve(chiesto) -> bool:
    return bool(_SERVE.search(_piano(chiesto)))


def _vale(v) -> str:
    return "" if v is None else str(int(v)) if isinstance(v, float) and v == int(v) else " ".join(str(v).split())


def _filtro(piano: str, righe: list[dict], salta: set[str]) -> tuple[str, str, bool] | None | bool:
    """(la colonna, il valore, deve averlo). None = le vuole tutte; False = ne vuole solo alcune, e non si capisce quali."""
    tranne, solo = _TRANNE.search(piano), [m for m in _SOLO.finditer(piano) if not re.match(r" ?(?:per|a|ad) (?:quell[ie]|chi) (?:che )?(?:abit|sta|viv)", piano[m.end():])]
    for quale, vuole in ((solo, True), ([tranne] if tranne else [], False)):
        for m in quale:
            dopo, trovati = piano[m.end():m.end() + 110].split(". ")[0], []
            for k in righe[0]:
                valori = {_piano(r.get(k)) for r in righe} - {""}
                if k in salta or not 0 < len(valori) <= 8 or len(valori) * 2 > len(righe):
                    continue
                trovati += [(x.start(), -len(v), k, v) for v in valori if len(v) > 1 and v not in ("si", "no") and (x := re.search(rf"(?<!\w){re.escape(v)}(?!\w)", dopo))]
                if valori <= {"si", "no", "x", "1", "0", "vero", "falso"} and (x := re.search(rf"\b{re.escape(_piano(k)[:max(4, len(k) - 2)])}", dopo)):
                    trovati.append((x.start(), 0, k, next((v for v in ("si", "x", "1", "vero") if v in valori), "")))
            if trovati:
                _p, _l, k, v = min(trovati)
                return k, v, vuole
            if re.match(r" ?(?:per|a|ad|quell\w|chi|for|to|those)\b", dopo):
                return False
    return None


def _colonne(righe: list[dict]) -> dict[str, str] | None:
    c: dict[str, str] = {}
    for k in righe[0]:
        p = _piano(k)
        quale = ("note" if _NOTE.search(p) else "via" if _VIA.search(p) and not re.search(r"mail|web", p) else "cap" if _CAP.search(p) else "citta" if _CITTA.search(p) else "prov" if _PROV.search(p)
                 else "cognome" if _COGNOME.search(p) and not re.search(r"\be nome\b|nome e cognome", p) else "nome" if _NOME.search(p) else "")
        if quale and quale not in c:
            c[quale] = k
    return c if "via" in c and ("nome" in c or "cognome" in c) else None


def _insieme(chi: list[tuple[str, str]]) -> str:
    """[(Paolo, Conti), (Rita, Conti), (Emma, Sarti)] → «Paolo e Rita Conti, Emma Sarti»."""
    lista = lambda x: " e ".join(filter(None, [", ".join(x[:-1]), x[-1]]))  # noqa: E731
    per: dict[str, list[str]] = {}
    for nome, cognome in chi:
        per.setdefault(cognome, []).append(nome)
    pezzi = [f"{lista([n for n in nomi if n])} {cognome}".strip() if any(nomi) else cognome for cognome, nomi in per.items()] if any(c for _n, c in chi) else [n for n, _c in chi]
    return lista(pezzi) if all(" e " not in p for p in pezzi) else ", ".join(pezzi)


def buste(chiesto, testo) -> dict | None:
    """{"case": [{"chi", "nomi", "via", "luogo"}], "fuori": [nomi], "nuovi": [...], "guarda": [...]}."""
    piano = _piano(chiesto)
    for righe in conti_a_programma.tabelle(testo).values():
        if len(righe) < 3 or not (c := _colonne(righe)):
            continue
        filtro = _filtro(piano, righe, {k for x, k in c.items() if x != "prov"})
        if filtro is False:
            return None
        v = lambda r, x: _vale(r.get(c[x])) if x in c else ""  # noqa: E731
        case, fuori, nuovi, guarda = {}, [], [], []
        for r in righe:
            chi, via, cap, citta, nota = (v(r, "nome"), v(r, "cognome")), v(r, "via"), v(r, "cap"), v(r, "citta"), v(r, "note")
            intero = " ".join(filter(None, chi))
            if not intero:
                continue
            if filtro and (_piano(r.get(filtro[0])) == filtro[1]) != filtro[2]:
                fuori.append((intero, via))
                continue
            if m := _INDIRIZZO.search(nota):
                if not _TRASLOCO.search(_piano(nota)) or _DA_QUANDO.search(_piano(nota)) or not (m[2] or m[3]):
                    guarda.append(f"{intero}: nelle note c'e' scritto «{nota[:120]}»")
                else:
                    via, cap, citta = m[1].strip(" ,"), m[2] or "", (m[3] or "").strip() or citta
                    nuovi.append(f"{intero}: {via}, {cap} {citta}".strip())
            if not via:
                guarda.append(f"{intero}: non c'e' l'indirizzo")
                continue
            cap = cap.zfill(5) if cap.isdigit() and 3 <= len(cap) < 5 else cap
            luogo = " ".join(filter(None, (cap, citta, f"({v(r, 'prov')})" if v(r, "prov") and v(r, "prov") not in citta else "")))
            dove = (re.sub(r"\W+(?:n(?:umero|r|°|º)?\W+)?", " ", _piano(via)).strip(), _piano(cap or citta))
            case.setdefault(dove, {"chi": [], "via": via, "luogo": luogo})["chi"].append(chi)
        if len(case) < 2:
            continue
        return {"case": [{**x, "nomi": _insieme(x["chi"])} for x in case.values()], "fuori": fuori, "nuovi": nuovi, "guarda": guarda, "filtro": filtro, "quanti": sum(len(x["chi"]) for x in case.values())}
    return None


def _blocco(x: dict) -> str:
    return "\n".join(filter(None, (x["nomi"], x["via"], x["luogo"])))


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    if "stessa_casa" in stato or not serve(chiesto):
        return ""
    b = next((b for t in testi.values() if (b := buste(chiesto, t))), None)
    if not b:
        return ""
    stato["stessa_casa"] = b
    fuori = (f"\n\nUNA PER CASA, GIA' PRONTE: {len(b['case'])} indirizzi per {b['quanti']} persone (l'ha fatto l'app dalla tabella, chi ha lo stesso indirizzo sta insieme):\n\n" + "\n\n".join(map(_blocco, b["case"]))
             + "\n\nNel documento vanno queste, cosi' come sono, ognuna una volta sola."
             + (f"\nFUORI, perche' in «{b['filtro'][0]}» non c'e' quello che vuole l'utente: " + ", ".join(n for n, _v in b["fuori"][:40]) + "." if b["fuori"] else "")
             + ("\nINDIRIZZO NUOVO, preso dalle note (dillo all'utente): " + "; ".join(b["nuovi"][:8]) + "." if b["nuovi"] else "") + ("\nDA DIRE ALL'UTENTE, lo decide lui: " + "; ".join(b["guarda"][:8]) + "." if b["guarda"] else ""))
    stato.setdefault("letti_pc", []).append(fuori)
    return fuori


def _segno(via: str) -> str:
    return re.sub(r"\W+(?:n(?:umero|r|°|º)?\W+)?", " ", _piano(via)).strip()


def metti(stato: dict, a: dict) -> tuple[dict, str, str]:
    """Il documento con gli indirizzi: se non sono quelli, ognuno una volta, ce li mette l'app. (gli argomenti, la nota, "")."""
    b = stato.get("stessa_casa")
    if not b or _piano(a.get("formato")) not in _TIPI or a.get("azione") not in (None, "", "scrivi", "crea_file"):
        return a, "", ""
    testo = " " + re.sub(r"\W+(?:n(?:umero|r)?\W+)?", " ", _piano_lungo(nessuno_fuori._tutto(a))) + " "
    volte = {_segno(x["via"]): testo.count(f" {_segno(x['via'])} ") for x in b["case"]}
    if sum(map(bool, volte.values())) * 2 < len(volte) or re.search(r"\b(?:caro|cara|gentil\w|vi aspettiamo|siamo lieti|abbiamo il piacere)\b", testo):   # non e' il foglio degli indirizzi: e' la lettera, o un'altra cosa
        return a, "", ""
    nomi = all(liscio(p) in testo for x in b["case"] for chi in x["chi"] for p in chi if p)
    di_troppo = [n for n, via in b["fuori"] if f" {_segno(via)} " in testo and _segno(via) not in volte or f" {_segno(n)} " in testo]
    if all(n == 1 for n in volte.values()) and nomi and not di_troppo:
        return a, "", ""
    nuovo = {k: v for k, v in a.items() if k not in ("sezioni", "testo", "tabella", "righe")}
    blocchi = "\n\n".join(map(_blocco, b["case"]))
    nuovo |= {"sezioni": [{"titolo": "", "testo": blocchi}]} if "sezioni" in a or "testo" not in a else {"testo": blocchi}
    return nuovo, (f"\nGLI INDIRIZZI LI HA MESSI L'APP, perche' non erano uno per casa: nel documento ce ne sono {len(b['case'])}, per {b['quanti']} persone, ognuno una volta"
                   + (f"; fuori restano {', '.join(n for n, _v in b['fuori'][:30])}" if b["fuori"] else "") + ". Racconta questo, e non quello che avevi scritto tu."
                   + (" L'indirizzo nuovo, dalle note: " + "; ".join(b["nuovi"][:5]) + "." if b["nuovi"] else "") + (" Da dire: " + "; ".join(b["guarda"][:5]) + "." if b["guarda"] else "")), ""


def _piano_lungo(t: str) -> str:
    return " ".join(liscio(t[:200_000]).replace("’", "'").split())
