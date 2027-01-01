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
# In maiuscolo anche con lo spazio; in minuscolo solo coi trattini e con due parole: «classe 3.pdf» e' un file vero, «cognome_nome.pdf» no
_MODELLO = re.compile(rf"(?<![\w/\\])({_PEZZI}(?:[_\-. ]{_PEZZI}){{1,5}}|(?i:{_PEZZI})(?:[_\-](?i:{_PEZZI})){{1,5}})\.([A-Za-z]{{2,5}})(?!\w)")
_LATO = re.compile(r"\blato (?:piu )?(?:lungo|maggiore)\b[^.;\n]{0,60}?\b(\d{3,5}) ?(?:pixel|px)\b|\b(?:massimo|al massimo|max\.?|non (?:piu di|oltre)|non deve superare (?:i )?|fino a) ?(\d{3,5}) ?(?:pixel|px)\b(?: (?:sul|di|per il) lato)?|\blong(?:est|er) (?:side|edge)\b[^.;\n]{0,60}?\b(\d{3,5}) ?(?:pixels?|px)\b")
_ALMENO = re.compile(r"\b(?:almeno|minim\w|non (?:\w+ ){0,3}?(?:inferior\w|meno|sotto|piu piccol\w|minor\w)|superior\w|maggior\w (?:di|a)\b|oltre i|piu di|piu grand\w (?:di|del)|at least|minimum|no less|not less)")
_UN_FILE = re.compile(r"\b(?:file|documento|testo|foglio|elenco)\b[^.;\n]{0,60}?\b(?:si chiam\w+|chiamat[oa]|di nome|dal nome|called|named)\s{1,3}[«\"“']?([a-z0-9][\w\-]{1,40}\.[a-z]{2,4})\b")
# «Il regolamento completo e' nel file chiamato regolamento.pdf sul sito» non lo chiede a lui (ricontrollo dell'1/1/2027)
_E_GIA_LI = re.compile(r"\bnel(?:l'apposito)? (?:file|documento|testo|foglio)\b|\b(?:sul sito|scaric\w+|disponibil\w+|pubblicat\w+|consult\w+|trov\w+|legg\w+|(?:regolamento|bando) (?:completo|intero)|download|available)\b")
_MAIUSCOLE = re.compile(r"\b(?:maiuscol\w+|stampatello|uppercase|capital letters|capitals)\b")
_GRANDI = re.compile(r"\b(?:grand\w+|misur\w+|dimension\w+|risoluzion\w+|qualita|formato|foto|immagini) (?:come sono|com'erano|com'e\b|original\w+|pien\w+|massim\w+|inter\w+)|\bnon (?:le |la |li |lo )?(?:rimpicciol|ridu|ridimension|tocc)\w+|\bpiena (?:risoluzione|qualita)|\b(?:full|original) (?:size|resolution)")
_COME_LORO = re.compile(r"\bcome (?:dic\w+|vogli\w+|vuol\w+|chied\w+|c'e scritto|e scritto|prevede|da regolament\w+|richiest\w+|serve|indicat\w+)|\b(?:regolament|bando|istruzion|regol[ae]|concorso|consegn|indicazion|requisit|specific|guideline|instruction|rules?|submission)\w*")
_FOTO = (".jpg", ".jpeg", ".png", ".webp", ".heic", ".tif", ".tiff", ".bmp", ".gif")


def _esempio_misto(testo: str, modelli: list) -> bool:
    """«…COGNOME_NOME_TITOLO.jpg, per esempio Rossi_Mario_Tramonto.jpg»: le maiuscole del modello erano solo per farsi capire."""
    return any(x[:x.rfind(".")] != x[:x.rfind(".")].upper() and (x.rpartition(".")[0], x.rpartition(".")[2].lower()) not in modelli and _va_bene(x, modelli, False) for x in re.findall(r"[^\s,;:«»\"“”()]{3,80}\.[A-Za-z]{2,5}\b", testo)[:200])


def _regole(stato: dict) -> dict | None:
    """Quello che i documenti letti vogliono dei file: {nomi: [(modello, estensione)], lato, ci_vuole: [nomi], dove}. None = non dicono niente, o non e' di questo che si parla."""
    from . import estranei   # solo qui: si appoggia a tante altre
    if not _COME_LORO.search(liscio(estranei.intera(stato))):
        return None
    for dove, testo in (stato.get("documenti_letti") or {}).items():
        t = str(testo or "")[:60_000]
        modelli = list(dict.fromkeys((m[1], m[2].lower()) for m in _MODELLO.finditer(t) if not re.fullmatch(r"[\d_\-. ]+", m[1])))
        piano = liscio(re.sub(r"\s+", " ", t))
        lato = next((int(next(x for x in m.groups() if x)) for m in _LATO.finditer(piano) if not _ALMENO.search(re.split(r"[.;\n]", piano[:m.end()])[-1][-90:])), 0)   # «lato lungo di almeno 2000 pixel» e' un minimo: rimpicciolirle era il contrario
        vuole = [m[1] for m in _UN_FILE.finditer(piano) if not any(m[1].rsplit(".", 1)[0] == liscio(x) for x, _e in modelli)
                 and not _E_GIA_LI.search(piano[max(piano.rfind(c, 0, m.start()) for c in ";:.") + 1:m.end() + 60])]
        if modelli or lato and vuole:
            return {"nomi": modelli, "lato": lato, "ci_vuole": list(dict.fromkeys(vuole))[:4], "dove": str(dove), "maiuscole": bool(_MAIUSCOLE.search(piano)) or any(m == m.upper() for m, _e in modelli) and not _esempio_misto(t, modelli), "testo": piano}
    return None


def _come(modello: str) -> re.Pattern:
    """«COGNOME_NOME_1» -> due cose qualunque e un numero, coi trattini di li': «ROSSI-BIANCHI_ANNA_1», «ROSSI_L'ALBA, DAL MOLO» vanno bene."""
    pezzi = re.split(r"([_\-. ])", modello)
    segni = "".join(dict.fromkeys(pezzi[1::2]))
    una = "[^_]+" if "_" in segni else r".*?[^\W_].*?"
    fuori = "".join(re.escape(p) if i % 2 else r"\d{1,6}" if re.fullmatch(r"\d{1,3}|N|NN|X|XX|(?i:numero|number)", p) else r".+" if i == len(pezzi) - 1 else una for i, p in enumerate(pezzi))
    return re.compile(fuori + r"\Z")


def _va_bene(nome: str, modelli: list, maiuscole: bool) -> bool:
    gambo, _, est = nome.rpartition(".")
    return any(_come(m).match(gambo) and est.lower().replace("jpeg", "jpg") == e.replace("jpeg", "jpg") and (not maiuscole or gambo == gambo.upper()) for m, e in modelli)


def _nudo(x) -> str:
    return re.split(r"[\\/]", str(x or ""))[-1].strip()


def _nello_zip(a: dict) -> list[str]:
    """I nomi che avranno i file li' dentro, per quel che si sa da qui."""
    suoi, nomi = ([_nudo(x) for x in ([a[k]] if isinstance(a.get(k), str) else a[k] if isinstance(a.get(k), list) else [])] for k in ("file", "nomi"))
    if len(nomi) == 1 and (len(suoi) > 1 or "{n}" in nomi[0]):   # come fa file_pc.comprimi: «COGNOME_{n}.jpg» con dentro anche titoli.txt, che non e' una foto e resta com'e'
        modello = nomi[0] if "{n}" in nomi[0] else re.sub(r"(\.\w{1,5})?$", r" {n}\1", nomi[0], count=1)
        una_foto, k = modello.lower().endswith(_FOTO), iter(range(1, len(suoi) + 1))
        nomi = ["" if una_foto and "." in s and not s.lower().endswith(_FOTO) else modello.replace("{n}", str(next(k))) for s in suoi]
    return [s if not n else n if "." in n else n + re.sub(r".*(?=\.)", "", s) for n, s in zip(nomi, suoi)] if len(nomi) == len(suoi) else suoi   # una casella vuota: quel file tiene il suo nome


def _non_va(a: dict, regole: dict) -> list[str]:
    zip_, dentro, no = [m for m in regole["nomi"] if m[1] == "zip"], _nello_zip(a), []
    altri = [m for m in regole["nomi"] if m[1] != "zip"]
    nome = _nudo(a.get("in"))
    if zip_ and not (nome.lower().endswith(".zip") and _va_bene(nome, zip_, regole["maiuscole"])):
        no.append(f"lo zip si deve chiamare «{zip_[0][0]}.zip», scritto proprio cosi' coi dati veri al posto delle parole, " + (f"e qui e' «{nome}»" if nome.lower().endswith(".zip") else "e qui il nome non c'e': mettilo in «in», dopo la cartella"))
    liberi = {*regole["ci_vuole"], *(liscio(d) for d in dentro if "." in d and liscio(d) in regole["testo"])}   # detti per nome dal regolamento: «ricevuta.pdf», o l'esempio «Rossi_Mario_Tramonto.jpg»
    male = [n for n in dentro if liscio(n) not in liberi and n.lower().endswith(_FOTO if any("." + e in _FOTO for _m, e in altri) else tuple("." + e for _m, e in altri) or ("?",)) and not _va_bene(n, altri, regole["maiuscole"])]
    if male and not any(m.lower().endswith(_FOTO) for m in male) and any(_va_bene(n, altri, regole["maiuscole"]) for n in dentro):   # il documento col nome c'e', e accanto «carta d'identita.pdf»: il modello era per quello
        male = []
    if male:
        no.append(f"li' dentro i file si devono chiamare «{altri[0][0]}.{altri[0][1]}»" + (f", «{altri[1][0]}.{altri[1][1]}»" if len(altri) > 1 else "") + f" coi dati veri al posto delle parole, e qui ci sono {', '.join(f'«{x}»' for x in male[:6])}: i nomi di li' dentro "
                  "si danno con «nomi», uno per ognuno nello stesso ordine di «file» (i file dell'utente restano col loro; se l'estensione e' un'altra, la foto la converte lo zip)")
    if (mancano := [x for x in regole["ci_vuole"] if x not in [liscio(d) for d in dentro]]) and all("." in d for d in dentro):   # una cartella intera, o «*»: che cosa c'e' dentro da qui non si vede
        no.append(f"ci vuole anche {', '.join(f'«{x}»' for x in mancano)}: se non c'e' ancora scrivilo prima («scrivi»), con dentro quello che dice il regolamento, e mettilo in «file»")
    return no


def _col_nome_dello_zip(a: dict) -> dict:
    """«nomi»: [«Foto vacanze.zip»] e' il nome dello zip, non di quello che ci va dentro: va in «in». Cosi' va bene anche al programma di prima, che «nomi» non lo guarda."""
    nomi = [a["nomi"]] if isinstance(a.get("nomi"), str) else a.get("nomi") if isinstance(a.get("nomi"), list) else []
    if len(nomi) != 1 or not str(nomi[0]).lower().strip().endswith(".zip"):
        return a if nomi or "nomi" not in a else {k: v for k, v in a.items() if k != "nomi"}
    dove = str(a.get("in") or "").strip()
    return {**{k: v for k, v in a.items() if k != "nomi"}, "in": dove if dove.lower().endswith(".zip") else (dove.rstrip("/\\") + "/" if dove else "") + _nudo(nomi[0])}


def _un_altro_zip(stato: dict, a: dict, regole: dict) -> bool:
    """Lo zip del regolamento c'e' gia', o questo lo vuole con le foto grandi e si chiama in un altro modo."""
    from . import estranei
    from .ragionamento import fallito
    if (zip_ := [m for m in regole["nomi"] if m[1] == "zip"]) and _va_bene(_nudo(a.get("in")), zip_, regole["maiuscole"]):
        return False
    gia = any(n == "pc_file_cambia" and '"comprimi"' in str(x) and not fallito(n, str(esito)) for n, x, esito in stato.get("fatti_pc") or ())
    return gia or bool(a.get("in")) and "lato" in a and not a["lato"] and bool(_GRANDI.search(liscio(estranei.intera(stato))))


def prima(stato: dict, a: dict, vecchio: bool = False) -> tuple[dict, str]:
    """(la chiamata, col lato se lo vuole il regolamento; il rifiuto, o ""). vecchio = su quel PC il programma e' quello di prima, e lo zip prende i file come sono."""
    if a.get("azione") != "comprimi":
        return a, ""
    a = _col_nome_dello_zip(a)
    regole, detti = _regole(stato), stato.setdefault("regole_dette", [])
    questa = repr(sorted((k, v) for k, v in a.items() if k in ("file", "nomi", "in", "lato", "formato")))
    if regole and _un_altro_zip(stato, a, regole):   # «e poi un secondo zip con le foto grandi, per lo stampatore»: li' il regolamento non c'entra
        regole = None
    if regole and regole["lato"] and a.get("lato") is None and "lato" not in a:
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
    if not no or len(detti) >= 2 or questa in detti:
        return a, ""
    detti.append(questa)
    return a, (f"NON CREATO ANCORA: «{_nudo(regole['dove'])}» dice che {'; e '.join(no)}. Rimanda «comprimi» con tutto a posto" + (f" (le foto oltre {a['lato']} pixel le rimpicciolisce l'app da sola)" if a.get("lato") else "") + ". Se l'utente ha detto altro, ripeti questa stessa chiamata: passa.")


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    """Sotto al regolamento appena letto: che cosa si fa in una chiamata sola."""
    if not re.search(r"\bzip\w*|\bcompress\w*|\bcomprim\w*", liscio(str(chiesto or ""))) or not (regole := _regole({**stato, "documenti_letti": testi})) or not (regole["nomi"] or regole["lato"]):
        return ""
    return ("\n\n(Dall'app, non dall'utente: lo zip si fa con una chiamata sola a pc_file_cambia, «comprimi», coi file dell'utente cosi' come sono: «file» nell'ordine giusto, «nomi» = come si devono chiamare li' dentro"
            + (f" (come «{regole['nomi'][0][0]}.{regole['nomi'][0][1]}», coi dati veri)" if regole["nomi"] else "") + (f", «lato»: {regole['lato']}" if regole["lato"] else "") + ", «in» = la cartella e il nome dello zip. Converte e rimpicciolisce lei, e gli originali non si toccano."
            + (f" Prima scrivi {', '.join(f'«{x}»' for x in regole['ci_vuole'])}, e mettilo in «file»." if regole["ci_vuole"] else "") + ")")
