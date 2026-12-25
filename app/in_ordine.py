"""«Mettimi in ordine la cartella: i certificati in Certificati, le ricevute in Ricevute…»: ogni file al posto suo, e nessuno dimenticato (25/12/2026).

Provando Jack con un'AI vera: ventinove file da dividere in cinque cartelle. «scan0031.pdf» era un certificato, e restava fuori perche' dal nome non si capisce; le foto del torneo finivano in Foto,
e lui aveva detto «tutto quello che riguarda il torneo, di qualsiasi tipo, insieme»; e alla fine «non c'e' altro da spostare», con sei file ancora li'.
Qui, senza AI:
- le regole si prendono dalle parole dell'utente (che cosa, in che cartella, che cosa non va toccato), in sei lingue;
- di ogni file si guarda il nome, il tipo e, se non basta, quello che c'e' scritto dentro;
- sotto l'elenco della cartella ci sono le chiamate gia' pronte, e quello che resta fuori con il perche';
- prima di dire «fatto» si confronta con quello che e' stato spostato davvero.
Se l'utente non ha dato regole le decide l'AI: qui si guarda solo che alla fine non resti fuori niente senza dirlo. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import json
import re

from . import nomi_da_esempio
from .quale_riga import liscio

_RIORDINA = re.compile(
    r"(?i)\b(?:(?:ri)?mett\w*(?: \w+){0,5} (?:in ordine|a posto)|(?:un po['’ ]+)?d['’]ordine|riordin\w+|ordina(?:re|mi|mel[aioe]|l[aioe])?\b|sistem(?:a|are|ami|al[aioe]|amel[aioe])\b|organizz\w+|smist\w+|raggrupp\w+|suddivid\w+|divid\w+|"
    r"separa\w*|archivi(?:a|are|ami|al[aioe])\b|tidy|sort\b|organi[sz]e|clean up|declutter|aufräum\w*|räum\w*|ordne\w*|sortier\w*|orden(?:a|ar|ame|e)\b|organiza\w*|range[rz]?\b|trie[rz]?\b|classe[rz]?\b|arrum\w+|spost\w+|move\b|verschieb\w*|"
    r"déplace\w*|mueve\w*|mova\w*|mett\w+|put\b)")
_IN = r"(?:in|nella|nel|nell['’]|dentro(?: (?:a|la|alla))?|into|inside|to|en|dans|em|na|no|nach|auf)"
_ART = r"(?:(?:una|un['’]?|la|l['’]|a|an|the|une?|le|eine[rnm]?|de[nrm]|die|das|el|uma|sua|its|own|their|propria|apposita|nuova|altra|new|separate|neue[nr]?|nouveau|nouvelle|nueva|nova)\s*)"
_CARTELLA = r"(?:cartella|sottocartella|cartelletta|directory|folder|subfolder|ordner|unterordner|dossier|sous-dossier|carpeta|subcarpeta|pasta|subpasta)"
_CHIAMATA = r"(?:chiamat[ao]|che si chiam[ai]|di nome|called|named|namens|appel[ée]e?|nomm[ée]e?|llamada|de nombre|chamada)"
_NOME = r"(?-i:[A-ZÀ-Ý0-9][\w'’&.-]*[\w])(?:\s+(?:(?:di|del|della|dei|delle|e|of|the|de|du|des|do|da|and|und|y|et)\s+)?(?-i:[A-ZÀ-Ý0-9][\w'’&-]*)){0,4}"
_DOVE = re.compile(rf"(?i)(?<![\w/\\]){_IN}\s+(?:{_ART}{{0,3}}(?:{_CARTELLA}\s+)?(?:{_CHIAMATA}\s+)?)(?:[«\"“„]\s*+(?P<a>[^\s»\"”“][^»\"”“\n]{{0,59}}?)\s*+[»\"”“]|(?P<b>{_NOME}))")
_NON_CARTELLE = re.compile(r"(?i)^(?:desktop|scrivania|escritorio|bureau|schreibtisch|download|downloads|scaricati|documenti|documents|pdf|word|excel|powerpoint|jpe?g|png|zip|italia\w*|ingles\w*|english|gennaio|febbraio|marzo|aprile|maggio|"
                           r"giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|january|february|march|april|june|july|august|september|october|november|december|\d{1,4}|"
                           r"internet|whatsapp|google|chrome|ordine|posto)$")
_RIGUARDA = re.compile(r"(?i)\b(?:riguard\w*|c['’]entra\w*|parl(?:a|ano|i|ino)\b(?: di)?|relativ\w*|(?:ha|hanno) (?:a che fare|a che vedere)(?: con)?|about|relat(?:ed|es|ing)(?: to)?|concern(?:s|ing)?|regarding|(?:has|have|is|are)? ?to do with|"
                       r"betr[ei]ff\w*|(?:zu )?tun hat|concerne\w*|parle\w*(?: de)?|sobre|acerca de|relacionad\w*(?: con)?|relacionad\w*(?: com)?|tiene\w* que ver(?: con)?)\b")
_TUTTO = re.compile(r"(?i)\btutt[oaie]\b|\bqualsiasi\b|\bqualunque\b|\bogni\b|\beverything\b|\banything\b|\bwhatever\b|\ball\b|\balles\b|\balle\b|\btout\w*\b|\btod[oa]s?\b|\btudo\b")
_IL_RESTO = re.compile(r"(?i)\b(?:(?:tutto )?il resto|gli altri|le altre|tutti gli altri|everything else|the rest|the others|alles andere|den rest|le reste|les autres|lo dem[aá]s|el resto|o resto|os outros)\b")
_VUOTE = frozenset(liscio("""
il lo la i gli le un uno una dei degli delle del dello della al allo alla ai agli alle nel nella con per tra fra che chi cui non come anche invece pero poi mentre insieme tutto tutta tutti tutte quello quella quelli
quelle questo questa questi queste ogni qualsiasi qualunque tipo cosa cose file files documento documenti roba li mettile mettili mettimi mettila mettilo metti mettere vanno va voglio vorrei sposta spostali spostale spostami spostare dividi
dividili ordine posto cartella cartelle sono stanno sta sia sul sulla suo sua suoi sue mio mia miei mie nostro nostri era the my our all any that which into put move goes want them they please folder folders and everything anything type kind
alle die der das den mir meine meinen alles leg verschiebe ordner und les des mes tous toutes mets deplace dossier los las mis todos todas pon mueve carpeta os as meus minhas todos coloca move pasta mi me ma ed solo proprio direttamente ci
quanto riguarda relativi relative dentro ecco allora ok grazie favore piacere scarica scaricati desktop scrivania mettimeli mettimele sistema sistemami riordina riordinami organizza raccogli raccogliere vorrei fammi crea creami cui""").split())
_TIPI = (
    (r"foto|fotograf|immagin|photo|pictur|imag|bild|screenshot|schermat|scatt", "jpg jpeg png heic heif gif bmp tif tiff webp raw cr2 nef dng"),
    (r"video|filmat|film|movie|clip", "mp4 mov avi mkv wmv webm m4v mpg mpeg 3gp"),
    (r"music|canzon|audio|bran|song|lied|chanson|cancion|registrazion", "mp3 wav m4a flac ogg aac wma opus"),
    (r"pdf", "pdf"), (r"word", "doc docx docm odt rtf"), (r"excel|spreadsheet|fogl", "xls xlsx xlsm ods csv"), (r"powerpoint|presentazion|slide|diaposit|present", "ppt pptx pps ppsx odp key"),
    (r"zip|compress", "zip rar 7z tar gz"), (r"programm|installat|installer|setup|eseguibil", "exe msi msix dmg pkg deb rpm appimage"),
)
_TENERE = re.compile(r"(?i)\b(?:non|senza|don['’]?t|do not|not|nicht|ne|no|n[ãa]o)\b[^.;\n]{0,60}?\b(?:spost\w*|tocc\w*|muov\w*|move|touch|verschieb\w*|anfass\w*|berühr\w*|d[ée]plac\w*|touch\w*|muev\w*|toc\w+|toques|mex\w+|mov\w+)|\blasci(?:a|ali|ale|ala|alo|arli|arle)\b|"
                     r"\btranne\b|\beccetto\b|\ba parte\b|\bescluso\b|\bexcept\b|\bleave\b|\baußer\b|\blass\w*\b|\bsauf\b|\blaisse\w*\b|\bexcepto\b|\bdeja\w*\b|\bexceto\b|\bdeixa\w*\b")
_COMINCIA = re.compile(r"(?i)\b(?:cominci\w*|inizi\w*|start\w*|begin\w*|anfang\w*|beginn\w*|commenc\w*|empiez\w*|come[cç]\w*)\s++(?:(?:con|per|da|with|mit|par|por|com)\b\s*+)?(?:le parole |la parola |the word )?[«\"“]?(?P<x>[\w.-]{1,40})")
_CON_SCRITTO = re.compile(r"(?i)\b(?:con (?:scritto|dentro|nel nome)|che (?:hanno|contengono)|named|called|containing|with)\s+[«\"“](?P<x>[^»\"”\n]{1,40})")
_CON_PAROLE = ("txt md rtf doc docx docm odt pdf csv xls xlsx xlsm ods ppt pptx odp htm html eml").split()
QUANTI_LEGGERE = 24


def _radice(parola: str) -> str:
    """«certificati» e «certificato», «ricevute» e «ricevuta», «invoices» e «invoice»: la stessa cosa."""
    p = liscio(parola)
    if len(p) >= 5:
        p = re.sub(r"(?:hes|ies|he|hi|es|en|s|[aeiou]{1,2})$", "", p) if len(re.sub(r"(?:hes|ies|he|hi|es|en|s|[aeiou]{1,2})$", "", p)) >= 4 else p
    return p


def _parole(testo: str) -> list[str]:
    return [p for p in re.findall(r"[^\W\d_]{2,}", liscio(testo).replace("'", " ")) if p not in _VUOTE and len(p) >= 3]


def _tipo(parole) -> set[str]:
    return {e for p in parole for come, quali in _TIPI if re.match(rf"(?:{come})", p) for e in quali.split()}


def _di_un_tipo(p: str) -> bool:
    return bool(_tipo([p]))


def regole(chiesto) -> list[dict]:
    """[{in, parole, tutte, tipo, tutto, resto}] nell'ordine in cui le ha dette: «i verbali in Verbali», «tutto quello che riguarda il torneo di Fondi in Torneo Fondi»."""
    testo, fuori, fine = str(chiesto or "")[:6000], [], 0
    for m in _DOVE.finditer(testo):
        nome = " ".join((m["a"] or m["b"] or "").split()).strip(" .,'’")
        prima = testo[fine:m.start()]
        che = re.split(r"[.;:!?\n]", prima)[-1]
        if not nome or _NON_CARTELLE.match(nome) or not che.strip():
            continue
        fine = m.end()
        tutto = bool(_TUTTO.search(che) and (r := _RIGUARDA.search(che)))
        if tutto:
            che = che[r.end():].split(",")[0]
        parole, del_nome = _parole(che), _parole(nome)
        if _IL_RESTO.search(che):
            fuori.append({"in": nome, "parole": [], "tutte": False, "tipo": set(), "tutto": False, "resto": True, "detto": prima.strip(" ,")})
            continue
        if not parole and not del_nome:
            continue
        tipo, altre = _tipo(parole), [_radice(p) for p in parole if not _di_un_tipo(p)]
        comuni = [p for p in altre if p in {_radice(x) for x in del_nome}]
        scelte = altre if tutto else comuni or altre[:1]
        if not scelte and not tipo:
            scelte = [_radice(p) for p in del_nome if not _di_un_tipo(p)]
        fuori.append({"in": nome, "parole": list(dict.fromkeys(scelte)), "nome": [_radice(p) for p in del_nome if not _di_un_tipo(p)], "tipo": tipo, "tutto": tutto, "resto": False, "detto": " ".join(prima.split()).strip(" ,.")[-160:]})
    return fuori


def _non_toccare(chiesto) -> list[tuple[str, str]]:
    """[("comincia"|"dentro", parola)]: «i file che cominciano con 2027 non spostarli»."""
    fuori = []
    for frase in re.split(r"[;\n]|\.(?=\s|$)|(?<=[,)])\s+(?=(?:e|ma|però|pero'|mentre|and|but|und|aber|et|mais|y|pero|mas)\b)", str(chiesto or "")[:6000]):
        if not _TENERE.search(frase):
            continue
        fuori += [("comincia", liscio(m["x"])) for m in _COMINCIA.finditer(frase)] + [("dentro", liscio(m["x"])) for m in _CON_SCRITTO.finditer(frase)]
        fuori += [("dentro", liscio(m[1])) for m in re.finditer(r"([^\s,;:«»\"“”]{1,80}\.[a-z]\w{1,4})(?!\w)", frase)]
        fuori += [("dentro", liscio(x)) for x in re.findall(r"[«\"“]([^»\"”\n]{2,60})[»\"”]", frase)]
    return list(dict.fromkeys(f for f in fuori if len(f[1]) >= 2))


def _vietato(nome: str, no: list[tuple[str, str]]) -> bool:
    n = liscio(nome)
    return any(n.startswith(x) if come == "comincia" else x in n for come, x in no)


def _ha(pezzi: list[str], intero: str, radice: str) -> bool:
    """C'e' quella parola? Anche abbreviata col punto: «ric. 118 Leone.pdf», «cert. medico»."""
    return any(p.startswith(radice) for p in pezzi) or any(len(x) >= 3 and radice.startswith(x) for x in re.findall(r"(?<!\w)([^\W\d_]{3,6})\.(?=\s)", intero))


def _livello(regola: dict, nome: str, testo: str) -> int:
    """Quanto quel file e' di quella cartella: 4 = «tutto quello che riguarda…», 3 = dal nome, 2 = dal tipo, 1 = da quello che c'e' scritto, 0 = no."""
    senza, _punto, est = nome.rpartition(".")
    intero, dentro = liscio(senza or nome), liscio(testo)
    pezzi, scritte = re.findall(r"[^\W\d_]+", intero), re.findall(r"[^\W\d_]+", dentro[:900])
    parole, tipo_giusto = regola["parole"], est.lower() in regola["tipo"]
    if regola["tutto"]:
        return 4 if parole and (all(_ha(pezzi, intero, p) for p in parole) or all(any(s.startswith(p) for s in scritte) for p in parole)) else 0
    if regola["tipo"]:
        if not tipo_giusto:
            return 0
        return 2 if not parole else 3 if any(_ha(pezzi, intero, p) for p in parole) else 0
    if parole and any(_ha(pezzi, intero, p) for p in parole) or regola["nome"] and all(_ha(pezzi, intero, p) for p in regola["nome"]):
        return 3
    inizio = re.findall(r"[^\W\d_]+", dentro[:260])
    return 1 if any(s.startswith(p) for p in parole for s in inizio) else 0


def dividi(chiesto, file: list[str], testi: dict | None = None) -> dict:
    """{"piano": {cartella: [file]}, "fermi": quelli che non vuole toccati, "dubbi": {file: [cartelle]}, "fuori": che non c'entrano con niente}."""
    testi, no, regole_ = testi or {}, _non_toccare(chiesto), regole(chiesto)
    piano, fermi, dubbi, fuori = {r["in"]: [] for r in regole_}, [], {}, []
    resto = next((r["in"] for r in regole_ if r["resto"]), "")
    for f in file:
        if _vietato(f, no):
            fermi.append(f)
            continue
        voti = {r["in"]: _livello(r, f, str(testi.get(f) or "")) for r in regole_ if not r["resto"]}
        meglio = max(voti.values(), default=0)
        dove = [c for c, v in voti.items() if v == meglio] if meglio else []
        if len(dove) == 1:
            piano[dove[0]].append(f)
        elif dove:
            dubbi[f] = dove
        elif resto:
            piano[resto].append(f)
        else:
            fuori.append(f)
    return {"piano": {c: ff for c, ff in piano.items() if ff}, "fermi": fermi, "dubbi": dubbi, "fuori": fuori}


def vuole(chiesto) -> bool:
    """Vuole mettere in ordine una cartella (con o senza regole)."""
    t = str(chiesto or "")[:6000]
    return bool(_RIORDINA.search(t)) and (len(regole(t)) >= 2 or bool(re.search(r"(?i)\b(?:in ordine|d['’]ordine|riordin\w+|organi[zs]z?\w*|smist\w+|raggrupp\w+|suddivid\w+|divid\w+|tidy|sort\b|clean up|aufräum\w*|sortier\w*|ordena\w*|range[rz]?|trie[rz]?|classe[rz]?|arrum\w+|sistem\w+)\b", t)
                                          and re.search(r"(?i)\b(?:cartell\w*|file\w*|desktop|scrivania|download\w*|scaricat\w*|documenti|documents|folder\w*|ordner|dossier|carpeta|pasta|foto|macello|casino|mess)\b", t)))


def da_leggere(chiesto, file: list[str]) -> list[str]:
    """I documenti che dal nome non si capisce che cosa sono: quelli vanno aperti."""
    d = dividi(chiesto, file)
    return [f for f in [*d["fuori"], *d["dubbi"]] if f.rpartition(".")[2].lower() in _CON_PAROLE][:QUANTI_LEGGERE] if regole(chiesto) else []


# ---- quello che si dice a Jack

def _arrivo(chiesto, cartella: str, dove: str) -> str:
    return f"{_posto(chiesto, dove) or cartella.rstrip(chr(92) + '/')}/{dove}"


def _chiamata(chiesto, cartella: str, dove: str, file: list[str]) -> str:
    return "pc_file_cambia " + json.dumps({"azione": "sposta", "cartella": cartella, "file": file, "in": _arrivo(chiesto, cartella, dove)}, ensure_ascii=False)


def _posto(chiesto, dove: str) -> str:
    """«in una cartella Fatture nei Documenti»: la cartella sta la', non dove sono adesso i file."""
    m = re.search(rf"(?i)(?-i:{re.escape(dove)})[»\"”]?\s*,?\s+(?:(?:che (?:sta|c['’]è|ho)|dentro|a?i|nei|nelle|sul|sulla|in|on|inside|under|im|auf|dans|sur|en|nos|nas)\s+)+(?:(?:i|il|la|the|my|dem|mes|le|mis|los|meus|mio|miei)\s+)*(?P<x>desktop|scrivania|"
                  r"documenti|documents|dokumente|documentos|downloads?|scaricati|immagini|pictures)\b", str(chiesto or ""))
    x = liscio(m["x"]) if m else ""
    return "Desktop" if x in ("desktop", "scrivania") else "Download" if x.startswith(("download", "scaric")) else "Immagini" if x.startswith(("immag", "pict")) else "Documenti" if x else ""


def _inizio(testo) -> str:
    return " ".join(str(testo or "").split())[:110]


def _virgolette(file, quanti: int = 25) -> str:
    file = list(file)
    return ", ".join(f"«{f}»" for f in file[:quanti]) + (f" e altri {len(file) - quanti}" if len(file) > quanti else "")


def sotto_l_elenco(stato: dict, chiesto, testo: str, testi: dict) -> str:
    """Le chiamate gia' pronte, sotto l'elenco della cartella. "" = l'utente non ha dato regole, o qui non c'e' niente da dividere."""
    cartella, file = nomi_da_esempio.nell_elenco(testo)
    prima = stato.get("in_ordine") or {}
    if not cartella or prima and prima["cartella"] != cartella and (prima["dove"] or not file):   # sta guardando com'e' venuta una delle cartelle nuove
        return ""
    prima = prima if prima.get("cartella") == cartella else {}
    d = dividi(chiesto, file, testi)
    stato["in_ordine"] = {"cartella": cartella, "chiesto": str(chiesto or ""), "file": file, "va_in": {**prima.get("va_in", {}), **{f: c for c, ff in d["piano"].items() for f in ff}}, "fermi": sorted({*prima.get("fermi", []), *d["fermi"]}),
                          "dove": prima.get("dove", {}), "con_regole": bool(regole(chiesto))}
    if not d["piano"]:
        return ""
    lette = [f for f in file if testi.get(f)]
    return ("\n\nDIVISI DALL'APP con le regole dell'utente" + (f" (di {_virgolette(lette, 6)} il nome non dice niente: ho guardato dentro)" if lette else "") + ". Se vanno bene falle tutte insieme, cosi' come sono:\n"
            + "\n".join(_chiamata(chiesto, cartella, c, ff) for c, ff in d["piano"].items())
            + (f"\nNon si toccano, l'ha detto l'utente: {_virgolette(d['fermi'])}." if d["fermi"] else "")
            + (f"\nPossono andare in due posti, decidi tu da quello che ha detto: {'; '.join(f'«{f}» ({' o '.join(c)})' for f, c in list(d['dubbi'].items())[:10])}." if d["dubbi"] else "")
            + (f"\nNon sono niente di quello che ha detto: {'; '.join(f'«{f}»' + (f' (dentro: «{_inizio(testi[f])}»)' if testi.get(f) else ' (dentro non ci sono parole: e una scansione, per capirla guardala con pc_apri)' if f in testi else '') for f in d['fuori'][:15])}. Restano dove sono, e alla fine dillo." if d["fuori"] else ""))


def segna(stato: dict, azione: str, a: dict, esito: dict) -> None:
    """Dove sono finiti davvero, detto dal PC."""
    o = stato.get("in_ordine")
    if not o:
        return
    if azione == "annulla":
        o["dove"] = {}
    elif azione == "sposta" and int(esito.get("quanti") or 0):
        o["dove"].update({str(f): str(esito.get("in") or "") for f in esito.get("file") or []})
    elif azione in ("rinomina", "cestina", "comprimi"):   # i nomi non sono piu' quelli: il confronto non vale
        stato.pop("in_ordine", None)


def _ultima(dove: str) -> str:
    return liscio(re.split(r"[\\/]", dove.rstrip("\\/"))[-1])


def fuori_posto(stato: dict) -> tuple[dict, dict, list[str]]:
    """({cartella: ancora da spostare}, {cartella: messi in un altro posto}, spostati anche se non voleva)."""
    o = stato.get("in_ordine") or {}
    dove, mancano, altrove = o.get("dove") or {}, {}, {}
    for f, c in (o.get("va_in") or {}).items():
        if f in dove:
            if _ultima(dove[f]) != _ultima(c):
                altrove.setdefault(c, []).append(f"{dove[f]}/{f}")
        elif f in o["file"]:
            mancano.setdefault(c, []).append(f)
    return mancano, altrove, [f"{dove[f]}/{f}" for f in o.get("fermi") or [] if f in dove]


_LO_DICE = re.compile(r"(?i)\b(?:rest(?:a|ano|ati|ate|ato)|rimast\w*|rimang\w*|ho lasciat\w*|lasciat\w*|non ho (?:toccat|spostat)\w*|left|remain\w*|übrig|geblieben|rest(?:e|ent|és|ées)|quedan?|qued[oó]|ficaram|ficou)\b")


def manca(stato: dict, risposta: str) -> str:
    """Sta per dire «fatto»: quelli rimasti fuori o finiti nella cartella sbagliata, con le chiamate per rimediare. "" = tutto a posto."""
    o = stato.get("in_ordine")
    if not o or not o["dove"]:
        return ""
    if not o["con_regole"]:   # le cartelle le ha decise l'AI: basta che quello che resta fuori lo dica
        restano = [f for f in o["file"] if f not in o["dove"]]
        if len(o["dove"]) < 3 or not restano or _LO_DICE.search(risposta) or any(liscio(f.rpartition(".")[0]) in liscio(risposta) for f in restano if len(f) > 6):
            return ""
        return (f"In «{o['cartella']}» restano fuori {len(restano)} file, e non ne hai parlato: {_virgolette(restano, 20)}. Se vanno in una delle cartelle che hai fatto spostali adesso; se no lasciali li', e nella risposta di' quali sono "
                "rimasti e perche'.")
    mancano, altrove, toccati = fuori_posto(stato)
    if not (mancano or altrove or toccati):
        return ""
    chiamate = [_chiamata(o["chiesto"], o["cartella"], c, ff) for c, ff in mancano.items()]
    chiamate += ["pc_file_cambia " + json.dumps({"azione": "sposta", "file": ff, "in": _arrivo(o["chiesto"], o["cartella"], c)}, ensure_ascii=False) for c, ff in altrove.items()]
    chiamate += ["pc_file_cambia " + json.dumps({"azione": "sposta", "file": toccati, "in": o["cartella"]}, ensure_ascii=False)] if toccati else []
    quanti = sum(map(len, mancano.values()))
    return ("Non e' ancora in ordine. " + (f"Restano fuori {quanti} file: {_virgolette((f for ff in mancano.values() for f in ff), 12)}. " if quanti else "")
            + (f"Sono nella cartella sbagliata, da quello che ha detto l'utente: {_virgolette((f for ff in altrove.values() for f in ff), 12)}. " if altrove else "") + (f"Questi non li voleva toccati: {_virgolette(toccati, 8)}. " if toccati else "")
            + "Fai adesso queste chiamate, tutte insieme:\n" + "\n".join(chiamate) + "\nPoi racconta com'e' andata, con i numeri veri.")


def verita(stato: dict) -> str:
    """Se dopo il richiamo e' ancora cosi', lo dice il codice."""
    o = stato.get("in_ordine") or {}
    mancano, altrove, toccati = fuori_posto(stato) if o.get("dove") and o.get("con_regole") else ({}, {}, [])
    pezzi = [f"restano da spostare in «{c}»: {_virgolette(ff, 8)}" for c, ff in mancano.items()] + [f"sarebbero da mettere in «{c}»: {_virgolette((f.rsplit('/', 1)[-1] for f in ff), 8)}" for c, ff in altrove.items()]
    pezzi += [f"ho spostato anche {_virgolette((f.rsplit('/', 1)[-1] for f in toccati), 8)}, che non volevi toccati"] if toccati else []
    return "Attenzione: " + "; ".join(pezzi) + "." if pezzi else ""
