"""«Mi prepari lo zip da mandare come dicono loro?» (1/1/2027).

Provando Jack con un'AI vera: il regolamento del concorso voleva i file chiamati «COGNOME_NOME_1.jpg», al massimo 1920 pixel e un «titoli.txt», l'aveva letto, e nello zip ha messo «faro di notte.jpg» da 2400. Poi ha detto
«fatto come dice il regolamento». Le regole sui file si riconoscono da come sono scritte: un nome in maiuscole coi trattini, «il lato piu' lungo», «un file che si chiama…».
- prima(): sta per fare lo zip. Il lato lo mette l'app; se i nomi, o un file che ci vuole, non ci sono, lo si dice a Jack una volta, con la chiamata gia' mezza scritta;
- manca(): dice di aver finito, e nello zip manca ancora qualcosa. Una volta.
Vale solo se l'utente vuole lo zip come dice quel documento. Solo regole, niente AI. Sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

DA_VERSIONE = 28   # pc_strumenti.VERSIONE: da qui lo zip prende i nomi e il lato
_PEZZI = r"(?:COGNOME|NOME|TITOLO|CLASSE|SEZIONE|MATRICOLA|DATA|ANNO|NUMERO|AUTORE|SQUADRA|CODICE|SURNAME|NAME|LASTNAME|FIRSTNAME|TITLE|DATE|NUMBER|AUTHOR|ID|N|NN|X|XX|\d{1,3})"
_MODELLO = re.compile(rf"(?<![\w/\\])((?i:{_PEZZI})(?:[_\-. ](?i:{_PEZZI})){{1,5}})\.([A-Za-z]{{2,5}})(?!\w)")
_LATO = re.compile(r"\blato (?:piu )?(?:lungo|maggiore)\b[^.;\n]{0,60}?\b(\d{3,5}) ?(?:pixel|px)\b|\b(?:massimo|al massimo|max\.?|non (?:piu di|oltre)|non deve superare (?:i )?|fino a) ?(\d{3,5}) ?(?:pixel|px)\b(?: (?:sul|di|per il) lato)?|\blong(?:est|er) (?:side|edge)\b[^.;\n]{0,60}?\b(\d{3,5}) ?(?:pixels?|px)\b")
_UN_FILE = re.compile(r"\b(?:file|documento|testo|foglio|elenco)\b[^.;\n]{0,60}?\b(?:si chiam\w+|chiamat[oa]|di nome|dal nome|called|named)\s{1,3}[«\"“']?([a-z0-9][\w\-]{1,40}\.[a-z]{2,4})\b")
_COME_LORO = re.compile(r"\bcome (?:dic\w+|vogli\w+|vuol\w+|chied\w+|c'e scritto|e scritto|prevede|da regolament\w+|richiest\w+|serve|indicat\w+)|\b(?:regolament|bando|istruzion|regol[ae]|concorso|consegn|indicazion|requisit|specific|guideline|instruction|rules?|submission)\w*")
_FOTO = (".jpg", ".jpeg", ".png", ".webp", ".heic", ".tif", ".tiff", ".bmp", ".gif")


def _regole(stato: dict) -> dict | None:
    """Quello che i documenti letti vogliono dei file: {nomi: [(modello, estensione)], lato, ci_vuole: [nomi], dove}. None = non dicono niente, o non e' di questo che si parla."""
    from . import estranei   # solo qui: si appoggia a tante altre
    if not _COME_LORO.search(liscio(estranei.intera(stato))):
        return None
    for dove, testo in (stato.get("documenti_letti") or {}).items():
        t = str(testo or "")[:60_000]
        modelli = list(dict.fromkeys((m[1], m[2].lower()) for m in _MODELLO.finditer(t) if not re.fullmatch(r"[\d_\-. ]+", m[1])))
        piano = liscio(re.sub(r"\s+", " ", t))
        lato = next((int(next(x for x in m.groups() if x)) for m in _LATO.finditer(piano)), 0)
        vuole = list(dict.fromkeys(m[1] for m in _UN_FILE.finditer(piano) if not any(m[1].rsplit(".", 1)[0] == liscio(x) for x, _e in modelli)))
        if modelli or lato and vuole:
            return {"nomi": modelli, "lato": lato, "ci_vuole": vuole[:4], "dove": str(dove)}
    return None


def _come(modello: str) -> re.Pattern:
    """«COGNOME_NOME_1» -> due parole e un numero, coi trattini di li'."""
    pezzi = re.split(r"([_\-. ])", modello)
    fuori = "".join(re.escape(p) if i % 2 else r"\d{1,3}" if re.fullmatch(r"\d{1,3}|N|NN|X|XX|(?i:numero|number)", p) else r"[^\W\d_](?:[^\W_]|['’ ])*" if not re.fullmatch(r"(?i)data|date|anno|id|codice|matricola|classe|sezione", p) else r"[^_]+" for i, p in enumerate(pezzi))
    return re.compile(fuori + r"\Z")


def _va_bene(nome: str, modelli: list, maiuscole: bool) -> bool:
    gambo, _, est = nome.rpartition(".")
    return any(_come(m).match(gambo) and est.lower().replace("jpeg", "jpg") == e.replace("jpeg", "jpg") and (not maiuscole or gambo == gambo.upper()) for m, e in modelli)


def _nudo(x) -> str:
    return re.split(r"[\\/]", str(x or ""))[-1].strip()


def _nello_zip(a: dict) -> list[str]:
    """I nomi che avranno i file li' dentro, per quel che si sa da qui."""
    suoi = [_nudo(x) for x in ([a["file"]] if isinstance(a.get("file"), str) else a.get("file") or [])]
    nomi = [_nudo(x) for x in ([a["nomi"]] if isinstance(a.get("nomi"), str) else a.get("nomi") or [])]
    if len(nomi) == 1 and (len(suoi) > 1 or "{n}" in nomi[0]):
        nomi = [(nomi[0] if "{n}" in nomi[0] else re.sub(r"(\.\w{1,5})?$", r" {n}\1", nomi[0], count=1)).replace("{n}", str(i)) for i in range(1, len(suoi) + 1)]
    return [n if "." in n else n + re.sub(r".*(?=\.)", "", s) for n, s in zip(nomi, suoi)] if len(nomi) == len(suoi) else suoi


def _non_va(a: dict, regole: dict) -> list[str]:
    zip_, dentro, no = [m for m in regole["nomi"] if m[1] == "zip"], _nello_zip(a), []
    altri = [m for m in regole["nomi"] if m[1] != "zip"]
    nome = _nudo(a.get("in"))
    if zip_ and not (nome.lower().endswith(".zip") and _va_bene(nome, zip_, zip_[0][0].isupper())):
        no.append(f"lo zip si deve chiamare «{zip_[0][0]}.zip», scritto proprio cosi' coi dati veri al posto delle parole, " + (f"e qui e' «{nome}»" if nome.lower().endswith(".zip") else "e qui il nome non c'e': mettilo in «in», dopo la cartella"))
    male = [n for n in dentro if n.lower().endswith(_FOTO if any("." + e in _FOTO for _m, e in altri) else tuple("." + e for _m, e in altri) or ("?",)) and not _va_bene(n, altri, altri[0][0].isupper())]
    if male:
        no.append(f"li' dentro i file si devono chiamare «{altri[0][0]}.{altri[0][1]}»" + (f", «{altri[1][0]}.{altri[1][1]}»" if len(altri) > 1 else "") + f" coi dati veri al posto delle parole, e qui ci sono {', '.join(f'«{x}»' for x in male[:6])}: i nomi di li' dentro "
                  "si danno con «nomi», uno per ognuno nello stesso ordine di «file» (i file dell'utente restano col loro; se l'estensione e' un'altra, la foto la converte lo zip)")
    if mancano := [x for x in regole["ci_vuole"] if x not in [liscio(d) for d in dentro]]:
        no.append(f"ci vuole anche {', '.join(f'«{x}»' for x in mancano)}: se non c'e' ancora scrivilo prima («scrivi»), con dentro quello che dice il regolamento, e mettilo in «file»")
    return no


def _col_nome_dello_zip(a: dict) -> dict:
    """«nomi»: [«Foto vacanze.zip»] e' il nome dello zip, non di quello che ci va dentro: va in «in». Cosi' va bene anche al programma di prima, che «nomi» non lo guarda."""
    nomi = [a["nomi"]] if isinstance(a.get("nomi"), str) else a.get("nomi") if isinstance(a.get("nomi"), list) else []
    if len(nomi) != 1 or not str(nomi[0]).lower().strip().endswith(".zip"):
        return a if nomi or "nomi" not in a else {k: v for k, v in a.items() if k != "nomi"}
    dove = str(a.get("in") or "").strip()
    return {**{k: v for k, v in a.items() if k != "nomi"}, "in": dove if dove.lower().endswith(".zip") else (dove.rstrip("/\\") + "/" if dove else "") + _nudo(nomi[0])}


def prima(stato: dict, a: dict, vecchio: bool = False) -> tuple[dict, str]:
    """(la chiamata, col lato se lo vuole il regolamento; il rifiuto, o ""). vecchio = su quel PC il programma e' quello di prima, e lo zip prende i file come sono."""
    if a.get("azione") != "comprimi":
        return a, ""
    a = _col_nome_dello_zip(a)
    regole, detti = _regole(stato), stato.setdefault("regole_dette", [])
    if regole and regole["lato"] and not a.get("lato"):
        a = {**a, "lato": regole["lato"]}
    no = _non_va(a, regole) if regole else []
    if vecchio:
        if "vecchio" in detti or not no and not a.get("lato") and not a.get("nomi"):
            return {k: v for k, v in a.items() if k not in ("lato", "nomi", "formato")}, ""
        detti.append("vecchio")
        return a, (f"NON FATTO: su quel PC Jack e' da aggiornare, e lo zip prende i file come sono, coi nomi che hanno. Fallo in tre passi: 1) «converti» le foto"
                   + (f" con «lato»: {a['lato']}" if a.get("lato") else "") + " in una cartella nuova («in»), le originali restano; 2) «rinomina» quelle nuove; 3) «comprimi» quelle, con «in» = il nome dello zip."
                   + (f" E «{_nudo(regole['dove'])}» dice che {'; '.join(no)}." if no else ""))
    if not regole:
        return a, ""
    if not no or len(detti) >= 2:
        return a, ""
    detti.append(no)
    return a, (f"NON FATTO: «{_nudo(regole['dove'])}» dice che {'; e '.join(no)}. Rimanda «comprimi» con tutto a posto" + (f" (le foto oltre {a['lato']} pixel le rimpicciolisce l'app da sola)" if a.get("lato") else "") + ". Se l'utente ha detto altro, ripeti questa stessa chiamata: passa.")


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    """Sotto al regolamento appena letto: che cosa si fa in una chiamata sola."""
    if not re.search(r"\bzip\w*|\bcompress\w*|\bcomprim\w*", liscio(str(chiesto or ""))) or not (regole := _regole({**stato, "documenti_letti": testi})) or not (regole["nomi"] or regole["lato"]):
        return ""
    return ("\n\n(Dall'app, non dall'utente: lo zip si fa con una chiamata sola a pc_file_cambia, «comprimi», coi file dell'utente cosi' come sono: «file» nell'ordine giusto, «nomi» = come si devono chiamare li' dentro"
            + (f" (come «{regole['nomi'][0][0]}.{regole['nomi'][0][1]}», coi dati veri)" if regole["nomi"] else "") + (f", «lato»: {regole['lato']}" if regole["lato"] else "") + ", «in» = la cartella e il nome dello zip. Converte e rimpicciolisce lei, e gli originali non si toccano."
            + (f" Prima scrivi {', '.join(f'«{x}»' for x in regole['ci_vuole'])}, e mettilo in «file»." if regole["ci_vuole"] else "") + ")")
