"""«Dal mio computer si vede tutto, da internet mancano le foto e una pagina è senza colori» (2/1/2027).

Per Windows «Foto/Alba.jpg» e «foto/alba.jpg» sono lo stesso file, per il server di un sito no. Jack aveva corretto sei nomi su otto: restavano lo sfondo scritto nel foglio di stile e un collegamento del menu.
Guardare ogni nome contro i file che ci sono davvero è un lavoro per un programma:
- riferimenti(): i nomi di file scritti in una pagina, in un foglio di stile o in uno script, con la riga;
- controlla():   quelli che online non si trovano: maiuscole diverse, un percorso del computer, il file che sta in un'altra cartella, il file che non c'è proprio;
- nota():        l'elenco per chi corregge, con il pezzo com'è scritto e come va scritto;
- manca():       sta per dire che è a posto, e qualcuno è rimasto com'era.
Un nome costruito da un programma («"foto/" + n + ".jpg"») non si guarda: si dice solo quello che è scritto per intero."""
from __future__ import annotations

import html
import posixpath
from bisect import bisect_left
import re
from urllib.parse import quote, unquote

from .quale_riga import liscio

_I = re.I
PAGINE = re.compile(r"\.(?:html?|css|js|mjs)\Z", _I)
CARTELLE, FILE, QUANTI = 14, 2000, 40   # cartelle guardate, nomi tenuti, pagine lette
_DA_SALTARE = re.compile(r"(?:^|/)(?:node_modules|\.git|vendor|dist|build|__pycache__|\.[^/]+)(?:/|\Z)", _I)
_SITO = re.compile(r"\b(?:sit[oi]|pagin[ae]|web|html|css|homepage|online|website|page)\b")
_NON_VA = re.compile(r"\bonline\b|\binternet\b|\bserver\b|\bhosting\b|\bcaricat[oaie]\b|\bpubblicat[oaie]\b|\b404\b|\b(?:link|collegament[oi]|menu) (?:\w+ ){0,3}?(?:rott[oi]|non (?:va|vanno|funziona\w*|apr\w+)|sbagliat[oi])\b"
                     r"|\b(?:non|mancano|manca|sparit[oaie]|spariscono) (?:\w+ ){0,4}?(?:ved\w+|carica\w*|trov\w+|foto|immagin[ei]|sfondo|colori|stile|logo)\b|\bsenza (?:colori|stile|foto|immagini|sfondo|css)\b|\b(?:broken|missing) (?:link|image|photo)s?\b")
_HTML = re.compile(r"(?P<a>\s(?:src|href|poster|data-src|data-href|data-bg|background)\s{0,3}=\s{0,3})(?:\"(?P<b>[^\"\n]{1,500})\"|'(?P<c>[^'\n]{1,500})'|(?P<d>[^\s\"'>]{1,500}))", _I)
_SET = re.compile(r"\s(?:srcset|data-srcset)\s{0,3}=\s{0,3}[\"']([^\"'\n]{1,2000})[\"']", _I)
_CSS = re.compile(r"\burl\(\s{0,5}(?:\"([^\"\n)]{1,500})\"|'([^'\n)]{1,500})'|([^\"'\s)]{1,500}))\s{0,5}\)|@import\s{1,5}[\"']([^\"'\n]{1,500})[\"']", _I)
_EST = r"(?:jpe?g|png|gif|webp|avif|svg|ico|bmp|css|js|mjs|json|html?|pdf|mp[34]|webm|ogg|wav|woff2?|ttf|otf|csv|txt|zip|docx?|xlsx?)"
_JS = re.compile(rf"([\"'`])((?:[^\"'`\n\\$<>{{}}]{{1,300}})\.{_EST}(?:[?#][^\"'`\n]{{0,100}})?)\1", _I)
_COMMENTO = re.compile(r"<!--.*?(?:-->|\Z)|/\*.*?(?:\*/|\Z)", re.S)
_FUORI = re.compile(r"(?:https?:|//|mailto:|tel:|sms:|data:|blob:|javascript:|about:|whatsapp:|#|\?)|[{}<>]|\$\{|<\?|%%", _I)
_DEL_PC = re.compile(r"file:/*|[a-z]:[\\/]|\\\\", _I)


def vuole(chiesto) -> bool:
    """Parla di un sito dove qualcosa non si vede, o di quando lo si mette online."""
    t = " ".join(liscio(str(chiesto or "")[:6000]).replace("’", "'").split())
    return bool(_SITO.search(t) and _NON_VA.search(t))


def _bianco(m: re.Match) -> str:
    return re.sub(r"[^\n]", " ", m[0])


def _solo_gli_script(t: str) -> str:
    """Una pagina con in chiaro solo quello che sta dentro ai suoi <script>, ogni cosa al suo posto."""
    fuori, qui, minuscolo = [], 0, t.lower() if len(t.lower()) == len(t) else t
    while (apre := minuscolo.find("<script", qui)) >= 0 and (inizio := minuscolo.find(">", apre) + 1) and (fine := minuscolo.find("</script", inizio)) >= 0:
        fuori += [re.sub(r"[^\n]", " ", t[qui:inizio]), t[inizio:fine]]
        qui = fine
    return "".join(fuori) + re.sub(r"[^\n]", " ", t[qui:])


def riferimenti(nome: str, testo: str) -> list[tuple[int, str]]:
    """(riga, com'è scritto) di ogni nome di file."""
    t = str(testo or "")[:400_000]
    tipo = nome.rsplit(".", 1)[-1].lower()
    t = _COMMENTO.sub(_bianco, t) if tipo != "js" else re.sub(r"(?m)^\s{0,40}//[^\n]*", _bianco, t)
    fuori: list[tuple[int, str]] = []
    if tipo in ("html", "htm"):
        fuori += [(m.start(), m["b"] or m["c"] or m["d"]) for m in _HTML.finditer(t)]
        fuori += [(m.start(), p.split()[0]) for m in _SET.finditer(t) for p in m[1].split(",") if p.split()]
    if tipo in ("html", "htm", "css"):
        fuori += [(m.start(), next(x for x in m.groups() if x)) for m in _CSS.finditer(t)]
    if tipo in ("html", "htm", "js", "mjs"):
        script = t if tipo in ("js", "mjs") else _solo_gli_script(t)
        fuori += [(m.start(), m[2]) for m in _JS.finditer(script)]
    visti, buoni, a_capo = set(), [], [m.start() for m in re.finditer("\n", t)]
    for dove, scritto in sorted(fuori):
        scritto = scritto.strip()
        if not scritto or _FUORI.match(scritto) or re.search(r"[{}<>]|\$\{|<\?", scritto) or (chiave := (bisect_left(a_capo, dove), scritto)) in visti:
            continue
        visti.add(chiave)
        buoni.append((chiave[0] + 1, scritto))
    return buoni


def _nudo(scritto: str) -> str:
    """Il percorso e basta: senza «?v=3», «#prezzi», «%20», «&amp;»."""
    return unquote(re.split(r"[?#]", html.unescape(scritto), maxsplit=1)[0]).replace("\\", "/").strip()


def _unito(base: str, p: str) -> str:
    fatto = posixpath.normpath(posixpath.join(base, p) if not p.startswith("/") else p.lstrip("/"))
    return "" if fatto == "." else fatto


def _scritto_come(prima: str, nuovo: str) -> str:
    """Il percorso nuovo, con «?…» e «#…» di prima, e gli spazi come li scriveva."""
    coda = re.search(r"[?#].*\Z", prima, re.S)
    return (quote(nuovo, safe="/._-~()',+@!&=") if "%" in prima or " " not in prima and " " in nuovo else nuovo) + (coda[0] if coda and not _DEL_PC.match(prima) else "")


def controlla(testi: dict[str, str], elenco) -> list[dict]:
    """I nomi che online non si trovano. testi: {percorso nel sito: testo}; elenco: i file che ci sono davvero, scritti come sono."""
    veri, minuscoli, soli, cartelle = set(elenco), {}, {}, {""}
    for p in veri:
        minuscoli.setdefault(p.casefold(), []).append(p)
        soli.setdefault(posixpath.basename(p).casefold(), []).append(p)
        while p := posixpath.dirname(p):
            cartelle.add(p)
    pagine = sorted({posixpath.dirname(p) for p in testi if re.search(r"\.html?\Z", p, _I)}) or [""]
    fuori = []
    for file, testo in sorted(testi.items()):
        programma = bool(re.search(r"\.m?js\Z", file, _I))
        basi = list(dict.fromkeys([*pagine, posixpath.dirname(file)])) if programma else [posixpath.dirname(file)]   # il percorso in uno script si conta dalla pagina che lo usa
        for riga, scritto in riferimenti(file, testo):
            del_pc, p = bool(_DEL_PC.match(scritto)), _nudo(scritto)
            if not p or p.startswith("~"):
                continue
            giusto, perche = "", ""
            if not del_pc:
                posti = [_unito(b, p) for b in basi]
                if any(x in veri or x.rstrip("/") in cartelle or x.startswith("..") for x in posti) or not posixpath.splitext(p)[1]:   # c'è; o è una cartella, o una strada del sito senza estensione
                    continue
                for b, x in zip(basi, posti):
                    if len(uguali := minuscoli.get(x.casefold(), [])) == 1:
                        giusto, perche = (("/" if p.startswith("/") else "") + uguali[0]) if p.startswith("/") else posixpath.relpath(uguali[0], b or "."), "il file si chiama così, con maiuscole e minuscole diverse"
                        if p.startswith("./"):
                            giusto = "./" + giusto
                        break
                if not giusto and programma and "/" not in p:   # una parola con un punto in uno script può essere qualunque cosa
                    continue
            if not giusto and len(stessi := soli.get(posixpath.basename(p).casefold(), [])) == 1:
                giusto, perche = posixpath.relpath(stessi[0], basi[0] or "."), "è un percorso del computer: su internet non esiste" if del_pc else "il file sta lì"
            fuori.append({"file": file, "riga": riga, "scritto": scritto, "giusto": _scritto_come(scritto, giusto) if giusto else "", "perche": perche or ("è un percorso del computer, e fra i file del sito quello non c'è" if del_pc else "fra i file del sito non c'è")})
    return fuori


def nota(stato: dict, guasti: list[dict], cambia: str, quante: int) -> str:
    """L'elenco per chi corregge. cambia: lo strumento con cui si fa."""
    if not guasti:
        return ""
    stato["nomi_nel_sito"] = {"guasti": guasti, "dette": 0}
    sicuri, persi = [g for g in guasti if g["giusto"]], [g for g in guasti if not g["giusto"]]
    righe = [f"- {g['file']}, riga {g['riga']}: «{g['scritto']}» → «{g['giusto']}» ({g['perche']})" for g in sicuri[:40]]
    fuori = (f"\n\n(Controllo fatto da Jack: ogni nome di file scritto nelle {quante} pagine, fogli di stile e script del sito, contro i file che ci sono davvero.) Su questo computer le maiuscole non contano, sul server di un sito sì.")
    if righe:
        fuori += f" Online questi non si trovano, e si correggono così, uno per uno, con {cambia}; il resto è giusto e non si tocca:\n" + "\n".join(righe)
    if persi:
        fuori += "\nDi questi il file non c'è proprio: non inventarlo, dillo all'utente.\n" + "\n".join(f"- {g['file']}, riga {g['riga']}: «{g['scritto']}» ({g['perche']})" for g in persi[:12])
    return fuori


def _corretto(g: dict, passi) -> bool:
    nome = posixpath.basename(g["file"]).casefold()
    for strumento, a, esito in passi:
        if re.match(r"\s*(?:Errore|NON )", str(esito)):
            continue
        dove = a.get("percorso") or a.get("file") or ""
        dove = [str(x) for x in dove] if isinstance(dove, list) else [str(dove)]
        nuovo = str(a.get("nuovo") or a.get("contenuto") or a.get("testo") or "")
        vecchio = str(a.get("vecchio") or a.get("cerca") or "")
        if any(nome in x.casefold() for x in dove) and strumento.startswith(("modifica_file", "scrivi_file", "pc_file_cambia")):
            if g["giusto"] in nuovo or vecchio and nuovo and g["scritto"].replace(vecchio, nuovo) == g["giusto"]:
                return True
    return False


def manca(stato: dict, passi) -> str:
    """Sta per dire che è a posto, e qualche nome è rimasto com'era."""
    c = stato.get("nomi_nel_sito") or {}
    if not c or c["dette"] >= 2 or stato.get("modo") == "piano" or stato.get("detto_no") or not any(s.startswith(("modifica_file", "scrivi_file", "pc_file_cambia")) for s, _a, _e in passi):   # non ha cambiato niente: voleva solo sapere perché
        return ""
    if not (resta := [g for g in c["guasti"] if g["giusto"] and not _corretto(g, passi)]):
        return ""
    c["dette"] += 1
    return ("Nel sito questi nomi sono ancora sbagliati, e online non si vedono: " + "; ".join(f"in «{g['file']}», riga {g['riga']}, «{g['scritto']}» deve diventare «{g['giusto']}»" for g in resta[:20])
            + ". Correggili adesso, ognuno nel suo file, poi racconta tutto quello che hai sistemato. La risposta di prima l'utente non l'ha vista, e di questo controllo non parlare.")


def voci(testo: str) -> tuple[list[str], list[str]] | None:
    """(file, cartelle) da un elenco scritto dal PC: «- foto/ (6 file)», «- alba.jpg — 12 KB, 2/1/2027»; o, in Jack Code, «foto/», «alba.jpg  12 KB». None = l'elenco non è intero."""
    righe = [r.rstrip("\r") for r in str(testo or "").split("\n")]
    if any(r.startswith("… altri ") for r in righe) or len(righe) > 500:
        return None
    file, sotto = [], []
    trattini = any(r.startswith("- ") for r in righe)
    for r in righe[1:]:
        if trattini and not r.startswith("- ") or not r.strip() or r == "(vuota)":
            continue
        r = r.removeprefix("- ") if trattini else r
        nome = re.split(r" — " if trattini else r"  ", r)[0]
        if m := re.match(r"([^/]{1,200})/(?:\Z|[\s(])", r):
            sotto.append(m[1])
        elif nome:
            file.append(nome)
    return file, sotto


async def guarda(elenca, leggi) -> tuple[list[dict], int]:
    """(i nomi sbagliati, quante pagine lette). elenca(cartella) -> l'elenco scritto dal PC; leggi(percorso) -> testo: li sa fare chi chiama."""
    da_vedere, file = [""], []
    for _ in range(CARTELLE):
        if not da_vedere:
            break
        qui = da_vedere.pop(0)
        if (trovate := voci(await elenca(qui))) is None:
            return [], 0
        suoi, sotto = trovate
        file += [posixpath.join(qui, f) for f in suoi]
        da_vedere += [c for s in sotto if not _DA_SALTARE.search(c := posixpath.join(qui, s)) and c.count("/") < 4]
    if da_vedere or len(file) > FILE:   # non si è visto tutto: dire «non c'è» sarebbe un'invenzione
        return [], 0
    pagine = [p for p in file if PAGINE.search(p) and not re.search(r"\.min\.", p, _I)]
    if not any(re.search(r"\.html?\Z", p, _I) for p in pagine) or len(pagine) > QUANTI:
        return [], 0
    testi = {p: t for p in pagine if (t := await leggi(p))}
    return (controlla(testi, file), len(testi)) if len(testi) == len(pagine) else ([], 0)
