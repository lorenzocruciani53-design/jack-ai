"""Lo stesso file scritto due volte non diventa due file.

Provando con un'AI vera (26/12/2026), i cartellini di una mostra: «qualche cartellino l'ho già scritto io, quelli lasciali come sono». L'AI ha riscritto sei volte «mare d'inverno.txt», e il PC, che sopra
a un file dell'utente non scrive mai, ne ha fatti altri sei: «mare d'inverno (2).txt», «(3)»… tutti uguali. Il lavoro era giusto, e la cartella piena di doppioni.
- da_guardare(): prima di scriverlo serve sapere se c'e' gia'? (l'utente vuole lasciato com'e' quello che c'e', e quel nome non l'ha detto lui)
- fermo():       c'e' gia': resta com'e', e si passa al prossimo;
- di_nuovo():    l'ha gia' scritto Jack in questa richiesta: uguale, e' fatto; una versione nuova prende il posto della sua;
- segna():       che cosa ha scritto, e con che nome.
Solo regole. Sta sul server: vale anche per i PC non ancora aggiornati."""
from __future__ import annotations

import json
import re

from . import nomi_da_esempio, pronti_fogli
from .quale_riga import liscio

_SI = ("true", "1", "si", "sì")
_STESSA = {"scrivania": "desktop", "documents": "documenti", "downloads": "download", "scaricati": "download"}
_VIETATI = re.compile(r'[<>:"|?*\x00-\x1f]')


def nome_pulito(file) -> str:
    """«Cartellini/E adesso?.txt» → «Cartellini/E adesso.txt»: in Windows «?» in un nome non ci sta, e al suo posto restava uno spazio prima di «.txt»."""
    testa, barra, nome = re.match(r"(?s)\A(.*?)([\\/]?)([^\\/]*)\Z", str(file or "").strip()).groups()
    if not _VIETATI.search(nome) or not re.search(r"\.[A-Za-z0-9]{1,5}\Z", nome):
        return str(file or "")
    base, _, tipo = nome.rpartition(".")
    base = " ".join(_VIETATI.sub(" ", base).split())
    return f"{testa}{barra}{base}.{tipo}" if base else str(file or "")


def _uno(a: dict) -> str:
    f = a.get("file")
    f = f if isinstance(f, str) else f[0] if isinstance(f, (list, tuple)) and len(f) == 1 else ""
    return str(f or "").strip().strip("\"'«»")


def _nuovo(a: dict) -> bool:
    """Scrive un file intero: non aggiunge in fondo, non sostituisce."""
    return a.get("azione") == "scrivi" and bool(_uno(a)) and not str(a.get("cerca") or "").strip() and not any(str(a.get(k)).lower() in _SI for k in ("in_fondo", "in_cima", "sostituisci"))


def _pezzi(a: dict) -> list[str]:
    return [p for p in re.split(r"[\\/]", f"{a.get('cartella') or ''}/{_uno(a)}") if p.strip()]


_INIZI = frozenset("desktop documenti download immagini pictures musica music video videos onedrive".split())


def _chiave(a: dict) -> tuple[str, ...]:
    """Il posto, dal Desktop o dai Documenti in giu', e il nome: lo stesso si scrive in tanti modi, «Documenti/Mostra» e «C:\\Users\\…\\Documents\\Mostra». Con la sola ultima cartella «Clienti/Rossi/Contratti» e
    «Clienti/Bianchi/Contratti» erano la stessa, e il promemoria di Bianchi prendeva il posto di quello di Rossi (26/12/2026)."""
    p = [_STESSA.get(x, x) for x in map(liscio, _pezzi(a))]
    if len(p) < 2:
        return ("desktop", *p)
    da = max((i for i, x in enumerate(p[:-1]) if x in _INIZI), default=-1)
    return tuple(p[da:]) if da >= 0 and (da == 0 or re.fullmatch(r"[a-z]:|~", p[0]) or str(a.get("cartella") or _uno(a)).startswith("/")) else tuple(p)


def _suo_di_prima(stato: dict, a: dict) -> dict:
    """Quello che in questa richiesta ha gia' scritto li': col posto uguale, o detto a meta' («Mostra/mare.txt» per «Documenti/Mostra/mare.txt») se a somigliargli e' uno solo."""
    qui, scritti = _chiave(a), stato.get("scritti_qui") or {}
    if qui in scritti:
        return scritti[qui]
    vicini = {v["file"]: v for k, v in scritti.items() if k[-min(len(k), len(qui)):] == qui[-min(len(k), len(qui)):] and min(len(k), len(qui)) > 1 and min((k, qui), key=len)[0] not in _INIZI}
    return next(iter(vicini.values())) if len(vicini) == 1 else {}


# «Gentile signor Rossi» e «Gentile signor Bianchi», «Promemoria per Rossi» e «Promemoria per Bianchi»: due lettere quasi uguali sono di due persone, non una rifatta (26/12/2026)
_A_CHI = re.compile(r"(?:(?<![\w'’])(?:[Gg]entil[ei]|[Ee]gregi[oa]|[Ss]pett\.(?:le)?|[Ss]pettabile|[Cc]ar[oaie]|[Ss]timat[oa]|[Pp]er|[Aa]l?|[Aa]lla|[Ss]ignor[ae]?|[Ss]ig\.?(?:r?a|na)?|[Dd]ott\.?(?:or|oressa|ssa)?|[Aa]vv\.?|[Dd]ear|[Ff]or|[Tt]o|M(?:r|rs|s)\.?|"
                    r"[Aa]n|[Ff]ür|[Hh]errn?|[Ff]rau|[Ss]ehr geehrte[rs]?|[Ll]iebe[r]?|[Pp]our|[Cc]h[eè]re?|[Mm]onsieur|[Mm]adame|[Pp]ara|[Ss]eñora?|[Ee]stimad[oa]|[Qq]uerid[oa]|[Ss]enhora?)[ \t]{1,3})+(?P<chi>[A-ZÀ-Ý][\w'’]{1,30}(?:[ \t][A-ZÀ-Ý][\w'’]{1,30}){0,3})")
_NON_UN_NOME = frozenset("signor signora signore signori sig dott ing avv gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre lunedi martedi mercoledi giovedi venerdi sabato domenica natale pasqua sir madam team clienti cliente".split())


def _destinatari(righe) -> set[str]:
    return {p for r in righe for m in _A_CHI.finditer(str(r)[:600]) for p in [liscio(m["chi"]).split()[-1]] if p not in _NON_UN_NOME}


def di_un_altro(prima, adesso) -> bool:
    """Le righe dei due testi: quello nuovo e' per un'altra persona."""
    a, b = _destinatari(set(prima) - set(adesso)), _destinatari(set(adesso) - set(prima))
    return bool(a and b) and not a & b


def _testo(t) -> str:
    return " ".join(str(t or "").split())


def _righe(t) -> set[str]:
    return {_testo(r) for r in str(t or "").splitlines() if r.strip()}


def cartella(a: dict) -> str:
    return "/".join(_pezzi(a)[:-1]) or "Desktop"


def da_guardare(a: dict, chiesto) -> bool:
    nome = _pezzi(a)[-1].rpartition(".")[0] if _nuovo(a) else ""
    return bool(nome) and pronti_fogli.chi_c_e_gia(chiesto) == "lascia" and liscio(nome) not in liscio(chiesto)   # «mancanti.txt» l'ha detto lui: quello lo vuole


def fermo(a: dict, elenco: str) -> str:
    """elenco: che cosa c'e' nella cartella, detto dal PC. "" = non c'e', si scrive."""
    nome = _pezzi(a)[-1]
    c_e = next((f for f in nomi_da_esempio.nell_elenco(elenco)[1] if liscio(f) == liscio(nome)), "") if elenco else ""
    return f"C'E' GIA', E RESTA COM'E': «{c_e}» l'ha fatto l'utente, che ha chiesto di lasciare stare quelli che ci sono. Va bene cosi': non riscriverlo, nemmeno con un altro nome. Passa al prossimo." if c_e else ""


def di_nuovo(stato: dict, a: dict) -> str:
    """Un file che in questa richiesta ha gia' scritto lui. "" = si puo' scrivere (se e' una versione nuova, al posto della sua)."""
    if not _nuovo(a) or not (prima := _suo_di_prima(stato, a)):
        return ""
    suo, vecchio, nuovo = prima["file"], prima["testo"], str(a.get("testo") or "")
    if _testo(nuovo) == _testo(vecchio) and "dati" not in a:
        return f"E' GIA' SCRITTO: questo testo l'hai salvato un attimo fa in «{suo}», ed e' uguale. Non riscriverlo: passa al prossimo, o rispondi."
    if vecchio and len(_righe(vecchio) & _righe(nuovo)) * 2 >= len(_righe(vecchio)) and not di_un_altro(_righe(vecchio), _righe(nuovo)):   # la stessa cosa corretta: prende il posto della sua, senza una copia in piu'
        a.update(file=[suo], sostituisci=True)
        a.pop("cartella", None)
        stato["suo_di_jack"] = suo
        return ""
    a_mano = {"azione": "scrivi", "file": [suo], "testo": "…"}
    return (f"NON SCRITTO ANCORA: «{suo}» l'hai gia' scritto tu un attimo fa, con dentro altro. Se questo testo va aggiunto, rifai la chiamata cosi': pc_file_cambia con {json.dumps({**a_mano, 'in_fondo': True}, ensure_ascii=False)}. "
            f"Se deve prendere il suo posto: {json.dumps({**a_mano, 'sostituisci': True}, ensure_ascii=False)}. Se e' un'altra cosa, dagli un altro nome.")


def _dentro(argomenti: dict) -> set[str]:
    """Le righe e le frasi di un documento di crea_file."""
    fuori, da_vedere = set(), [argomenti.get(k) for k in ("sezioni", "fogli", "tabella")]
    while da_vedere and len(fuori) < 5000:
        x = da_vedere.pop()
        if isinstance(x, dict):
            da_vedere += x.values()
        elif isinstance(x, (list, tuple)) and x and not any(isinstance(y, (list, tuple, dict)) for y in x):
            fuori.add(" | ".join(_testo(y) for y in x))
        elif isinstance(x, (list, tuple)):
            da_vedere += x
        elif isinstance(x, str):
            fuori |= _righe(x)
    return fuori


def rifatto(stato: dict, quale: str, argomenti: dict, uno: bool = True) -> bool:
    """crea_file con lo stesso titolo, un attimo dopo, e quasi le stesse righe: e' quello di prima corretto, e prende il suo posto. Restavano «Attestati.xlsx», sbagliato, e «Attestati (2).xlsx» (26/12/2026).
    uno: di quel tipo ne ha chiesto uno solo (nella_cartella.uno_di_questi); se ne voleva due quasi uguali restano tutti e due."""
    prima, adesso = stato.setdefault("creati_qui", {}).get(quale), _dentro(argomenti)
    stato["creati_qui"][quale] = adesso
    return uno and bool(prima) and _quasi_uguali(prima, adesso) and not di_un_altro(prima, adesso)


def _parole(righe) -> set[str]:
    return {p for r in righe for p in re.findall(r"\d+|[^\W\d_]{4,}", liscio(str(r)[:2000]))}


def _quasi_uguali(prima, adesso) -> bool:
    """Meta' delle righe uguali, o quasi tutte le parole: rifatto con «Lavori in quota (8 ore)» al posto di «lavori in quota» di righe uguali non ne ha piu' (26/12/2026)."""
    if len(prima & adesso) * 2 >= len(prima):
        return True
    p, a = _parole(prima), _parole(adesso)
    return len(p) > 5 and len(p & a) * 3 >= len(p) * 2


_NEL_TITOLO = frozenset("lettera lettere foglio fogli documento documenti file tabella elenco lista richiesta copia versione definitivo definitiva finale corretto corretta corretti nuovo nuova aggiornato aggiornata word excel pdf del della dei "
                        "delle degli per con dal dalla alla allo agli sul sulla the and for".split())


def _due_titoli(uno: str, altro: str) -> bool:
    """«Presenze gennaio» e «Presenze febbraio», «Attestato Anna» e «Attestato Marco»: ognuno ha una parola sua."""
    u, a = ({p for p in re.findall(r"\d+|[^\W\d_]{3,}", liscio(t)) if p not in _NEL_TITOLO} for t in (uno, altro))
    return bool(u - a) and bool(a - u)


def lo_stesso(stato: dict, tipo: str, argomenti: dict, uno: bool) -> str:
    """Il titolo del documento di prima, se questo e' quello, rifatto con un titolo un po' diverso: «Lettera richiesta rifacimento corsi» e un attimo dopo «Richiesta rifacimento corsi scaduti» restavano due, e
    l'utente di lettere ne aveva chiesta una (26/12/2026). "" = e' un altro documento."""
    titolo = str(argomenti.get("titolo") or "")
    creati = stato.get("creati_qui") or {}
    if not uno or not titolo.strip() or f"{tipo} {argomenti.get('titolo')}" in creati:
        return ""
    suoi, adesso = _parole([titolo]), _dentro(argomenti)
    uguali = []
    for quale, prima in creati.items():
        quello = quale[len(tipo) + 1:] if quale.startswith(tipo + " ") else ""
        parole = _parole([quello])
        if parole and suoi and not _due_titoli(titolo, quello) and len(parole & suoi) * 2 >= min(len(parole), len(suoi)) and len(parole & suoi) > 1 and prima and _quasi_uguali(prima, adesso) and not di_un_altro(prima, adesso):
            uguali.append(quello)
    return uguali[0] if len(uguali) == 1 else ""


def suo(stato: dict, a: dict) -> bool:
    """Sta sostituendo un file che ha scritto lui in questa richiesta: non c'e' niente da chiedere all'utente."""
    return a.get("azione") == "scrivi" and bool(_uno(a)) and bool(_suo_di_prima(stato, a))


def segna(stato: dict, a: dict, esito: dict, voluto: dict) -> None:
    """voluto: la chiamata com'era, prima di finire su «… (2).txt»."""
    if a.get("azione") != "scrivi" or not str(esito.get("testo") or "").startswith("Scritto") or not (nomi := esito.get("file")):
        return
    li = str(esito.get("in") or cartella(a)).rstrip("/\\")
    scritto = {"file": f"{li}/{nomi[0]}", "testo": str(a.get("testo") or "")}
    stato.setdefault("scritti_qui", {}).update({_chiave(voluto): scritto, _chiave({"file": scritto["file"]}): scritto})
