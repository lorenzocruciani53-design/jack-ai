"""«Per ogni opera fai un file di testo dentro la cartella Cartellini», e l'AI scriveva «Il cortile.txt» senza dire dove: cinque cartellini sul Desktop (26/12/2026, con un'AI vera).

Un file nuovo senza cartella va dove ha detto l'utente. Qui si leggono le cartelle che nomina, dalla piu' lunga («Buste paga dei Documenti», «Buste paga», «Buste»); quale c'e' davvero lo dice il computer (ai_router.
_dove_ha_detto). Se non se ne trova una, resta tutto come prima. Il Desktop, i Documenti e le altre note li guardano gia' lavoro_pc.cartella_chiesta e non_chiesto.al_suo_posto.
E «Portoncino/Scaduti» da creare, con Portoncino che sta nei Documenti: un PC non ancora aggiornato rispondeva «non trovo una cartella Portoncino/Scaduti, scrivi dove, es. Desktop/Portoncino/Scaduti», e l'AI passava al
prompt dei comandi. Quale Portoncino e' lo dice il computer (ai_router._da_creare): da_creare_dentro() e col_percorso()."""
from __future__ import annotations

import re

from . import lavoro_pc
from .quale_riga import liscio

_I = re.IGNORECASE
_NOTE = "|".join(come for _n, come in lavoro_pc._CARTELLE)
_UNA_CARTELLA = r"(?:(?:sotto)?cartell(?:a|ina)|(?:sub)?folder|directory|ordner|dossier|carpeta|pasta)"
_IN = (r"(?:dentro(?:\s(?:la|alla|nella|una|quella|questa))?|(?:nell|all)[ae](?:\sstessa|\smia|\snuova)?|in(?:\s(?:una|un'altra|quella|the|a|my|den|dem|der))?|into(?:\s(?:the|a|my))?|inside(?:\sthe)?|im|"
       r"dans(?:\s(?:le|un|mon))?|en(?:\s(?:la|una|mi))?|na|no|numa)")
_QUALE = r"(?:«(?P<{0}a>[^»\n]{{1,80}})»|\"(?P<{0}b>[^\"\n]{{1,80}})\"|“(?P<{0}c>[^”\n]{{1,80}})”|(?P<{0}d>[^\W_][^,.;:!?()«»\"“”\n]{{0,60}}))"
_CHIAMATA = r"(?:\s(?:che\ssi\schiama|chiamata|di\snome|named|called|namens|appelée?|llamada|chamada))?"
_LI = re.compile(rf"\b(?={_IN}\s{{1,3}}{_UNA_CARTELLA}{_CHIAMATA}\s{{1,3}}{_QUALE.format('x')})", _I)   # solo uno sguardo: «nella cartella A e scrivi … nella cartella B» sono due
_DI_UN_FILE = re.compile(r"\w\.\w{2,5}[»\"”]?\s?,?\s?(?:(?:e|che|anche|va|da mettere|and)\s){0,3}\Z")   # «…in un file mancanti.txt, nella cartella Mostra»: li' ci va solo quello
_NON_UN_NOME = re.compile(r"(?i)(?:che|dove|cui|with|which|that|where|die|der|das|qui|que|o[uù]|onde)\b")
_FA = re.compile(r"\b(?:fa(?:i|mmi|mmene|cci|re|nne|rmi|rne)?|crea\w{0,5}|scriv(?:i|imi|ici|ere|ermi|ilo|ila|ili|ile|erlo)|prepar\w{1,5}|gener\w{1,5}|salv\w{1,6}|mett(?:i|ili|ile|ilo|ila|imi|ere|erli|erle)|vanno|va\b|raccogli\w{0,3}|"
                 r"write|create|make|save|put|prepare|generate|schreib\w{0,3}|erstell\w{0,3}|mach\w{0,3}|speicher\w{0,3}|leg(?:e|en)|[ée]cri\w{0,4}|cr[ée]e\w{0,4}|enregistre\w{0,3}|mets|escrib\w{1,4}|haz|guarda\w{0,3}|pon\w{0,3}|escrev\w{1,4}|faz\w{0,3}|salva)\b", _I)
_FILE = re.compile(r"\b(?:file|files|document[oi]|test[oi]|fogli[oa]?|cartellin[oi]|etichett[ae]|sched[ae]|lettere?|not[ae]|elenc[oh]i?|list[ae]|riassunt[oi]|promemoria|txt|documents?|texts?|labels?|notes?|letters?|datei(?:en)?|textdatei(?:en)?|"
                   r"fichiers?|archivos?|arquivos?)\b", _I)
# «Fammi un elenco dei file nella cartella Foto», «un riassunto dei verbali che stanno nella cartella Riunioni»: li' ci sono le cose da leggere, non ci va il file nuovo.
_LI_CI_STANNO = re.compile(r"\b(?:de(?:i|gli|lle|lla|ll['’]|l)|di (?:tutt[ie]|quell[ie]|quello)|dai|dagli|dalle|dalla|from|of (?:the|all)|aus|von|des|de (?:los|las|tous)|dos|das)\s[^,.;:!?\n]{0,80}\Z|"
                           r"\b(?:che|which|that|die|qui|que)\s(?:ci\s)?(?:sono|stanno|sta|trovi|ho|c['’]è|are|is|sind|sont|est[áa]n?|est[ãa]o)\s?(?:gi[aà]\s)?\Z", _I)
_NON = re.compile(r"\b(?:non|don['’]?t|do not|not|nicht|ne|no|pas|n[ãa]o|nie|mai|never)\s(?:\w+\s){0,2}\Z", _I)
_ALTROVE = re.compile(rf"\b(?:sul(?:la)?|nel(?:la)?|nei|on|auf|im|sur|dans|en|no|na)\s(?:(?:mio|mia|miei|my|the|meinem?|mon|mes|el|mi)\s)?(?:{_NOTE})\b", _I)   # «scrivimi sul desktop un file bolle.txt con…»: il posto l'ha gia' detto
_DOPO_IL_NOME = re.compile(rf"\A[»\"”]?\s{{0,3}},?\s{{0,3}}(?:(?:e|ma|che|and)\s)?(?:(?:va|vada|mettil[oa]|salval[oa]|tienil[oa]|lo voglio|la voglio|sempre|anche|anch['’]esso|da mettere|da salvare|put it|save it)\s){{0,2}}{_IN}\s{{1,3}}{_UNA_CARTELLA}{_CHIAMATA}\s{{1,3}}{_QUALE.format('y')}", _I)


_PER_CREARLA = re.compile(r"Non trovo una cartella «([^«»\n]{1,120})»[^\n]{0,300}Per crearla scrivi dove: «([^«»\n]{1,300})»")


def da_creare(azione: str, esito: dict, chiesto) -> str:
    """«Mettili in una cartella Agende», e non c'e' ancora: il PC dice dove starebbe, accanto ai file. Se quella cartella l'ha nominata l'utente si crea li'; "" = no."""
    m = _PER_CREARLA.search(str((esito or {}).get("errore") or "")) if azione in ("sposta", "copia") and not (esito or {}).get("ok") else None
    return m[2] if m and re.search(rf"(?<!\w){re.escape(liscio(m[1]).strip())}(?!\w)", liscio(str(chiesto or "")[:6000])) else ""


_LI_DENTRO = re.compile(rf"\b{_UNA_CARTELLA}{_CHIAMATA}\s{{1,3}}{_QUALE.format('z')}\s{{0,3}},?\s{{0,3}}(?:(?:sempre|ma|anche|pure|creata|da creare|e)\s{{1,3}}){{0,2}}(?:(?:l[iì]|l[aà]|qui|qua)\s{{1,3}}dentro|(?:nella|dentro (?:al)?la) stessa cartella)\b", _I)


def li_dentro(stato: dict, azione: str, a: dict, chiesto) -> dict:
    """«Spostali in una cartella Scaduti, sempre lì dentro»: li' dentro e' dove stanno i documenti. L'AI diceva «Scaduti» e basta, poi «Desktop/Scaduti», e i preventivi finivano sul Desktop (28/12/2026)."""
    campi = {"sposta": ("in",), "copia": ("in",), "crea_cartella": ("cartella", "in")}.get(azione, ())
    detta = next((k for k in campi if isinstance(a.get(k), str) and a[k].strip()), "")
    if not detta or detta == "in" and azione == "crea_cartella":   # «in: Portoncino, nome: Scaduti»: il posto l'ha gia' detto
        return a
    pezzi = [x for x in re.split(r"[\\/]+", a[detta].strip()) if x]
    if not pezzi or len(pezzi) > 2 or len(pezzi) == 2 and liscio(pezzi[0]) not in ("desktop", "scrivania") or azione == "crea_cartella" and any(a.get(k) for k in ("nome", "nomi", "in")):
        return a
    testo = str(chiesto or "")[:6000]
    if len(pezzi) == 2 and re.search(r"(?i)\b(?:desktop|scrivania)\b", testo) or liscio(pezzi[-1]) not in {liscio(_nome(m, "z")) for m in _LI_DENTRO.finditer(testo)}:
        return a
    di = {re.split(r"[\\/](?=[^\\/]*\Z)", str(d))[0].replace("\\", "/") for d in stato.get("documenti_letti") or () if re.search(r"[\\/]", str(d))}
    return {**a, detta: f"{di.pop()}/{pezzi[-1]}"} if len(di) == 1 else a


_DENTRO_A = re.compile(r"Non trovo una cartella «([^«»\n]{1,200})»[^\n]{0,300}Per crearla scrivi dove")


def da_creare_dentro(azione: str, esito: dict) -> tuple[str, str] | None:
    """«Portoncino/Scaduti», e il PC non la trova: (com'era scritta, «Portoncino», che ci deve essere gia'). None = non e' questo. Un nome solo non dice dove: resta l'errore del PC."""
    m = _DENTRO_A.search(str((esito or {}).get("errore") or "")) if azione in ("crea_cartella", "sposta", "copia") and not (esito or {}).get("ok") else None
    pezzi = [x.strip() for x in re.split(r"[\\/]+", m[1].strip().strip("\\/"))] if m else []
    return (m[1], "/".join(pezzi[:-1])) if len(pezzi) > 1 and all(pezzi) and ".." not in pezzi else None


def col_percorso(a: dict, detta: str, madre: str) -> dict | None:
    """La stessa chiamata, con «Documenti/Portoncino/Scaduti» al posto di «Portoncino/Scaduti». None = nella chiamata non c'e'."""
    pari = lambda x: "/".join(liscio(y).strip() for y in re.split(r"[\\/]+", str(x).strip().strip("\"'«»").strip("\\/")))  # noqa: E731
    nuova = madre + "/" + re.split(r"[\\/]+", detta.strip().strip("\\/"))[-1].strip()
    cambia = lambda v: nuova if isinstance(v, str) and pari(v) == pari(detta) else [cambia(x) for x in v] if isinstance(v, list) else v  # noqa: E731
    giusta = {k: cambia(v) if k in ("in", "cartella", "nomi", "file") else v for k, v in a.items()}
    return giusta if giusta != a else None


def _nome(m, quale: str) -> str:
    return next((" ".join(m[quale + k].split()) for k in "abcd" if m[quale + k]), "").strip(" '’.")


def _piu_corti(nome: str) -> list[str]:
    """«Buste paga dei Documenti»: con tutte le parole, poi con meno. Una cartella chiamata solo «dei» non esiste."""
    parole = [] if _NON_UN_NOME.match(nome) else nome.split()[:6]
    return [x for n in range(len(parole), 0, -1) if len(x := " ".join(parole[:n])) >= 2 and not re.fullmatch(rf"(?i)(?:{_NOTE}|che|dove|e|di|del|dei|della|su|sul|nel|nei|gi[aà]|stessa|apposta|a parte|nuova|condivisa|principale)", x)
            and not re.search(r"(?i)\s(?:che|dove|e|di|del|dei|della|delle|degli|su|sul|sulla|nel|nei|nella|già|gia|con|per|in|on|of|the|and|with|il|lo|la|i|gli|le|un|una|uno|al|alla|a)\Z", x)][:4]


def cartelle(a: dict, chiesto) -> list[str]:
    """Le cartelle dove puo' andare questo file nuovo, dalla piu' probabile; [] = la dice gia' la chiamata, o l'utente non ne parla."""
    file = [str(x) for x in ([a["file"]] if isinstance(a.get("file"), str) else a.get("file") if isinstance(a.get("file"), list) else []) if str(x).strip()]
    if len(file) != 1 or not isinstance(chiesto, str) or not chiesto.strip():
        return []
    nome, testo = file[0].strip().strip("\"'«»"), chiesto[:6000]
    detta = liscio(str(a.get("cartella") or a.get("in") or "")).strip("/\\ ") or liscio(re.split(r"[\\/]", nome)[0] if re.search(r"[\\/]", nome) else "")
    if detta and (re.fullmatch(rf"(?:{_NOTE})", detta, _I) is None or re.search(r"[\\/].*[\\/]", nome) or re.search(rf"\b{re.escape(detta)}\b", liscio(testo)) or not re.fullmatch(r"desktop|scrivania|escritorio|schreibtisch|bureau", detta)):
        return []   # l'ha detta l'AI, e non e' il solito «Desktop» messo tanto per mettere
    solo = re.split(r"[\\/]", nome)[-1]
    radice = solo.rsplit(".", 1)[0]
    if len(radice) >= 3:   # «…in un file mancanti.txt, nella cartella Mostra»: quella di questo file
        for m in re.finditer(rf"(?<!\w){re.escape(radice)}(?:\.\w{{2,5}})?(?!\w)", testo, _I):
            if (dopo := _DOPO_IL_NOME.match(testo[m.end():m.end() + 200])):
                return _piu_corti(_nome(dopo, "y"))
    trovate = []
    for m in _LI.finditer(testo):
        frase = re.split(r"[;!?\n]|[.:]\s", testo[max(0, m.start() - 260):m.start()])[-1]
        fa = [frase[x.end():] for x in _FA.finditer(frase) if not _NON.search(frase[:x.start()])]
        if _DI_UN_FILE.search(frase) or _NON.search(frase) or not any(_FILE.search(dopo) and not _LI_CI_STANNO.search(dopo) and not _ALTROVE.search(dopo) for dopo in fa[-8:]):
            continue
        trovate.append(_nome(m, "x"))
    diverse = {liscio(x.split()[0]) for x in trovate if x}
    return _piu_corti(trovate[0]) if len(diverse) == 1 else []


_TESTA = re.compile(r"\A(?:[^\n:]{1,40}: )?(?P<x>[^\n]{1,300}?) \((?:[A-Za-z]:[\\/]|[/~\\])[^\n]{0,400}?\): ")


def percorso(esito) -> str:
    """«PC1: Documenti/Mostra/Cartellini (C:\\…): 2 file.»: Documenti/Mostra/Cartellini."""
    testo = str((esito or {}).get("testo") or "") if isinstance(esito, dict) and esito.get("ok") else ""
    m = _TESTA.match(testo)
    return m["x"].strip() if m else ""
