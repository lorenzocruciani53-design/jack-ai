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
import re
import unicodedata
from bisect import bisect_left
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
_BASE = re.compile(r"<base\s[^>]{0,300}?\bhref\s{0,3}=\s{0,3}[\"']?([^\s\"'>]{1,300})", _I)
_LO_SCARICA = re.compile(r"(?:\bdownload\b[\"']?\s{0,3}[=,:]|\bsaveAs\([^()\n]{0,80},|\bnew File\([^()\n]{0,120},|\bfile_?name\b\s{0,3}[=:])\s{0,3}\Z", _I)   # «a.download = "ordine.csv"»: il nome di quello che nasce, non di un file del sito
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


def _senza_gli_script(t: str) -> str:
    """La pagina con gli <script> in bianco: lì dentro «'<img src="foto/' + n» è un programma, non un nome (un revisore, 2/1/2027)."""
    fuori, qui, minuscolo = [], 0, t.lower() if len(t.lower()) == len(t) else t
    while (apre := minuscolo.find("<script", qui)) >= 0 and (inizio := minuscolo.find(">", apre) + 1) and (fine := minuscolo.find("</script", inizio)) >= 0:
        fuori += [t[qui:inizio], re.sub(r"[^\n]", " ", t[inizio:fine])]
        qui = fine
    return "".join(fuori) + t[qui:]


def _attaccato(script: str, m: re.Match) -> bool:
    """«"foto/" + n + "_grande.jpg"»: un pezzo di nome, non un nome."""
    return script[max(0, m.start() - 12):m.start()].rstrip().endswith("+") or script[m.end():m.end() + 12].lstrip().startswith("+") or bool(_LO_SCARICA.search(script[max(0, m.start() - 160):m.start()]))


def riferimenti(nome: str, testo: str) -> list[tuple[int, str]]:
    """(riga, com'è scritto) di ogni nome di file."""
    t = str(testo or "")[:400_000]
    tipo = nome.rsplit(".", 1)[-1].lower()
    t = _COMMENTO.sub(_bianco, t) if tipo != "js" else re.sub(r"(?m)^\s{0,40}//[^\n]*", _bianco, t)
    fuori: list[tuple[int, str]] = []
    if tipo in ("html", "htm"):
        pagina = _senza_gli_script(t)
        fuori += [(m.start(), m["b"] or m["c"] or m["d"]) for m in _HTML.finditer(pagina)]
        fuori += [(m.start(), p.split()[0]) for m in _SET.finditer(pagina) for p in re.split(r",\s|(?<=\d[wx]),", m[1]) if p.split()]   # la virgola dentro a un indirizzo non divide
    if tipo in ("html", "htm", "css"):
        fuori += [(m.start(), next(x for x in m.groups() if x)) for m in _CSS.finditer(t if tipo == "css" else pagina)]
    if tipo in ("html", "htm", "js", "mjs"):
        script = t if tipo in ("js", "mjs") else _solo_gli_script(t)
        fuori += [(m.start(), m[2]) for m in _JS.finditer(script) if not _attaccato(script, m)]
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


def _parte_da(file: str, testo: str) -> str | None:
    """La cartella da cui si contano i nomi di una pagina: la sua, o quella di «<base href>». None = un altro sito."""
    sua = posixpath.dirname(file)
    if not (m := _BASE.search(_COMMENTO.sub(_bianco, testo[:60_000]))):
        return sua
    return None if _FUORI.match(m[1]) else _unito(sua, m[1] if m[1].endswith("/") else posixpath.dirname(m[1]) + "/")


def _e_lo_stesso_posto(pagina: str, p: str, vero: str) -> bool:
    """Manca o avanza un «../»: il percorso è quello, contato da una cartella più su."""
    p, su = re.sub(r"\A(?:\.\.?/|/)+", "", p), pagina
    while True:
        if _unito(su, p) == vero:
            return True
        if not su:
            return False
        su = posixpath.dirname(su)


def controlla(testi: dict[str, str], elenco, non_viste=()) -> list[dict]:
    """I nomi che online non si trovano. testi: {percorso nel sito: testo}; elenco: i file che ci sono davvero, scritti come sono; non_viste: le cartelle non guardate, di cui non si dice niente."""
    accenti = {unicodedata.normalize("NFC", p).casefold(): p for p in elenco if not p.isascii()}
    veri, minuscoli, soli, cartelle = set(elenco), {}, {}, {""}
    for p in veri:
        minuscoli.setdefault(p.casefold(), []).append(p)
        soli.setdefault(posixpath.basename(p).casefold(), []).append(p)
        while p := posixpath.dirname(p):
            cartelle.add(p)
    da_dove = {p: _parte_da(p, t) if re.search(r"\.html?\Z", p, _I) else posixpath.dirname(p) for p, t in testi.items()}
    pagine = sorted({d for p, d in da_dove.items() if d is not None and re.search(r"\.html?\Z", p, _I)}) or [""]
    fuori = []
    for file, testo in sorted(testi.items()):
        programma = bool(re.search(r"\.m?js\Z", file, _I))
        if da_dove[file] is None:
            continue
        basi = list(dict.fromkeys([*pagine, da_dove[file]])) if programma else [da_dove[file]]   # il percorso in uno script si conta dalla pagina che lo usa
        for riga, scritto in riferimenti(file, testo):
            del_pc, p = bool(_DEL_PC.match(scritto)), _nudo(scritto)
            if not p or p.startswith("~"):
                continue
            giusto, perche, forse = "", "", False
            if re.match(r"www\.[\w-]+\.", p, _I):
                fuori.append({"file": file, "riga": riga, "scritto": scritto, "giusto": "https://" + scritto, "perche": "è l'indirizzo di un altro sito, e senza «https://» viene cercato fra i file di questo"})
                continue
            if not del_pc:
                posti = [_unito(b, p) for b in basi]
                if any(x == c or x.startswith(c + "/") for x in posti for c in non_viste):   # «vendor/stile.css»: lì non si è guardato
                    continue
                if any(x in veri or x.rstrip("/") in cartelle or x.startswith("..") for x in posti) or not posixpath.splitext(p)[1]:   # c'è; o è una cartella, o una strada del sito senza estensione
                    continue
                for b, x in zip(basi, posti):
                    if len(uguali := minuscoli.get(x.casefold(), [])) == 1:
                        giusto, perche = (("/" if p.startswith("/") else "") + uguali[0]) if p.startswith("/") else posixpath.relpath(uguali[0], b or "."), "il file si chiama così, con maiuscole e minuscole diverse"
                        if p.startswith("./"):
                            giusto = "./" + giusto
                        break
                if not giusto and (con := next((accenti[k] for x in posti if (k := unicodedata.normalize("NFC", x).casefold()) in accenti), "")):
                    fuori.append({"file": file, "riga": riga, "scritto": scritto, "giusto": "", "accento": True, "perche": f"il file c'è («{con}»), ma le lettere con l'accento lì sono scritte in un altro modo"})
                    continue
                if not giusto and programma and "/" not in p:   # una parola con un punto in uno script può essere qualunque cosa
                    continue
            if not giusto and len(stessi := soli.get(posixpath.basename(p).casefold(), [])) == 1:
                giusto, perche = posixpath.relpath(stessi[0], basi[0] or "."), "è un percorso del computer: su internet non esiste" if del_pc else "il file sta lì"
                forse = not del_pc and (bool(re.search(r"\.html?\Z", stessi[0], _I)) or not _e_lo_stesso_posto(basi[0], p, stessi[0]))   # «contatti.html» c'è solo in «en/»: è la pagina inglese
            fuori.append({"file": file, "riga": riga, "scritto": scritto, "giusto": _scritto_come(scritto, giusto) if giusto else "", "perche": perche or ("è un percorso del computer, e fra i file del sito quello non c'è" if del_pc else "fra i file del sito non c'è")} | ({"forse": True} if forse else {}))
    return fuori


def nota(stato: dict, guasti: list[dict], cambia: str, quante: int) -> str:
    """L'elenco per chi corregge. cambia: lo strumento con cui si fa."""
    if not guasti:
        return ""
    stato["nomi_nel_sito"] = {"guasti": guasti, "dette": 0}
    sicuri, persi = [g for g in guasti if g["giusto"] and not g.get("forse")], [g for g in guasti if not g["giusto"] and not g.get("accento")]
    forse, accento = [g for g in guasti if g.get("forse")], [g for g in guasti if g.get("accento")]
    righe = [f"- {g['file']}, riga {g['riga']}: «{g['scritto']}» → «{g['giusto']}» ({g['perche']})" for g in sicuri[:40]]
    fuori = (f"\n\n(Controllo fatto da Jack: ogni nome di file scritto nelle {quante} pagine, fogli di stile e script del sito, contro i file che ci sono davvero.) Su questo computer le maiuscole non contano, sul server di un sito sì.")
    if righe:
        fuori += f" Online questi non si trovano, e si correggono così, uno per uno, con {cambia}; il resto è giusto e non si tocca:\n" + "\n".join(righe)
    if forse:
        fuori += ("\nQuesti lì non ci sono, e un file con lo stesso nome sta in un'altra cartella. Guarda se è proprio quello: se sì si corregge così, se no (la pagina in un'altra lingua, una copia vecchia) non inventare, e dillo all'utente.\n"
                  + "\n".join(f"- {g['file']}, riga {g['riga']}: «{g['scritto']}» → «{g['giusto']}»?" for g in forse[:20]))
    if accento:
        fuori += "\nE questi: dai al file un nome senza accenti, e scrivi lo stesso nome nella pagina.\n" + "\n".join(f"- {g['file']}, riga {g['riga']}: «{g['scritto']}»: {g['perche']}" for g in accento[:12])
    if persi:
        fuori += "\nDi questi il file non c'è proprio: non inventarlo, dillo all'utente.\n" + "\n".join(f"- {g['file']}, riga {g['riga']}: «{g['scritto']}» ({g['perche']})" for g in persi[:12])
    return fuori


def _corretto(g: dict, passi) -> bool:
    """Com'è scritto adesso, dopo tutte le modifiche fatte a quel file: «Foto/» e poi «Alba.JPG», in due volte, è corretto."""
    nome, adesso = posixpath.basename(g["file"]).casefold(), g["scritto"]
    for strumento, a, esito in passi:
        if re.match(r"\s*(?:Errore|NON )", str(esito)):
            continue
        dove = a.get("percorso") or a.get("file") or ""
        dove = [str(x) for x in dove] if isinstance(dove, list) else [str(dove)]
        nuovo = str(a.get("nuovo") or a.get("contenuto") or a.get("testo") or "")
        vecchio = str(a.get("vecchio") or a.get("cerca") or "")
        if any(nome in x.casefold() for x in dove) and strumento.startswith(("modifica_file", "scrivi_file", "pc_file_cambia")):
            if g["giusto"] in nuovo:
                return True
            if vecchio and vecchio in adesso:
                adesso = adesso.replace(vecchio, nuovo)
            elif vecchio and adesso in vecchio or not vecchio and strumento.startswith("scrivi_file"):
                if adesso not in nuovo:   # quel nome lì non c'è più
                    return True
    return _nudo(adesso) == _nudo(g["giusto"])


def manca(stato: dict, passi) -> str:
    """Sta per dire che è a posto, e qualche nome è rimasto com'era."""
    c = stato.get("nomi_nel_sito") or {}
    if not c or c["dette"] >= 2 or stato.get("modo") == "piano" or stato.get("detto_no") or not any(s.startswith(("modifica_file", "scrivi_file", "pc_file_cambia")) for s, _a, _e in passi):   # non ha cambiato niente: voleva solo sapere perché
        return ""
    if not (resta := [g for g in c["guasti"] if g["giusto"] and not g.get("forse") and not _corretto(g, passi)]):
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
        nome = (re.match(r"(.+) — \d.*", r) or re.match(r"(.+?) — ", r) if trattini else re.match(r"(.+?)\s{2}\d[\d.,]* ?(?:[kmg]?b|byte)\b", r, _I) or re.match(r"(.+?)  ", r))
        nome = nome[1].rstrip() if nome else r   # «mare  blu.jpg  12 KB»: due spazi anche nel nome
        if m := re.match(r"([^/]{1,200})/(?:\Z|[\s(])", r):
            sotto.append(m[1])
        elif nome:
            file.append(nome)
    return file, sotto


async def guarda(elenca, leggi) -> tuple[list[dict], int]:
    """(i nomi sbagliati, quante pagine lette). elenca(cartella) -> l'elenco scritto dal PC; leggi(percorso) -> testo: li sa fare chi chiama."""
    da_vedere, file, non_viste = [""], [], []
    for _ in range(CARTELLE):
        if not da_vedere:
            break
        qui = da_vedere.pop(0)
        if (trovate := voci(await elenca(qui))) is None:
            return [], 0
        suoi, sotto = trovate
        file += [posixpath.join(qui, f) for f in suoi]
        for c in (posixpath.join(qui, s) for s in sotto):
            (non_viste if _DA_SALTARE.search(c) or c.count("/") >= 4 else da_vedere).append(c)
    if da_vedere or len(file) > FILE:   # non si è visto tutto: dire «non c'è» sarebbe un'invenzione
        return [], 0
    pagine = [p for p in file if PAGINE.search(p) and not re.search(r"\.min\.", p, _I)]
    if not any(re.search(r"\.html?\Z", p, _I) for p in pagine) or len(pagine) > QUANTI:
        return [], 0
    testi = {p: t for p in pagine if (t := await leggi(p))}
    return (controlla(testi, file, non_viste), len(testi)) if len(testi) == len(pagine) else ([], 0)
