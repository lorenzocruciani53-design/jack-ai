"""I file allegati in chat, lavorati senza un PC: «unisci questi due PDF», «fai un PDF con queste foto», «togli la pagina 3», «girala», «pesa troppo per la mail», «mettila in PNG» (31/12/2026).

Jack lo sapeva fare solo sul computer collegato (converti.py, pagine_pdf.py): dal telefono non poteva, e chi non sa come fare carica il contratto o il referto sul primo sito che trova.
Qui si lavora sui file che l'utente ha gia' mandato: quelli di prima restano com'erano, quello nuovo si scarica dal pulsante. Le pagine si capiscono come sul computer (pagine_pdf.pagine_dette).
Il server e' piccolo: ogni file prende il suo posto in memoria (argini.posto), le foto si aprono gia' ridotte, e una cosa troppo grande si rifiuta dicendo il perche'."""
from __future__ import annotations

import contextlib
import io
import re
import unicodedata
import zipfile
from pathlib import Path

from . import argini, attachments, pagine_pdf, ritocchi_file, ritocchi_fogli, sottotitoli

AZIONI = ("unisci", "pagine", "gira", "alleggerisci", "converti", "ritaglia", "bianco_nero", "collage", "zip", *ritocchi_file.FA, *ritocchi_fogli.FA)
_ANCHE = {"merge": "unisci", "pdf": "unisci", "dividi": "pagine", "estrai": "pagine", "togli": "pagine", "split": "pagine", "ruota": "gira", "rotate": "gira", "comprimi": "alleggerisci",
          "rimpicciolisci": "alleggerisci", "ridimensiona": "alleggerisci", "compress": "alleggerisci", "convert": "converti", "comprimi in zip": "zip", "crop": "ritaglia", "bianco e nero": "bianco_nero"}
QUANTI, PESO, FUORI = 30, 40 * 2**20, 12   # file per volta, byte di tutti insieme, file che nascono al massimo (oltre: uno zip)
LATO, MASSIME = 2600, 1500
_FORMATI = {"jpg": ("JPEG", "image/jpeg"), "jpeg": ("JPEG", "image/jpeg"), "png": ("PNG", "image/png"), "webp": ("WEBP", "image/webp")}
Errore = pagine_pdf.Errore
NON_QUI = "Questo si fa solo col programma che l'ha creato, o con Jack sul PC collegato"


_RE_DETTO = re.compile(r"!\[([^\[\]]{0,200})\]\((/media/[^)\s]{1,200})\)|«([^«»]{0,200})» \((/media/[^)\s]{1,200})\)|\[📎 ([^\[\]]{0,200})\]\((/media/[^)\s]{1,200})\)")


def nella_chat(messaggi: list) -> list[list[tuple[str, str]]]:
    """Gli allegati di ogni messaggio che ne ha, dal piu' vecchio: [[(nome, indirizzo)]]. Anche i file fatti da Jack («adesso uniscilo a questo»)."""
    fuori, visti = [], set()
    for m in messaggi or []:
        testo = m.get("content") if isinstance(m, dict) and m.get("role") in ("user", "assistant") else ""
        if isinstance(testo, list):
            testo = "\n".join(str(p.get("text") or "") for p in testo if isinstance(p, dict))
        qui = []
        for a, b, c, d, e, f in _RE_DETTO.findall(testo if isinstance(testo, str) else ""):
            url = (b or d or f).split("?")[0]
            if url not in visti:
                visti.add(url)
                qui.append(((a or c or e).strip(), url))
        if qui:
            fuori.append(qui)
    return fuori


def scelti(messaggi: list, nomi) -> list[tuple[str, str]]:
    """Quelli detti, nell'ordine in cui sono detti; senza nomi, quelli dell'ultimo messaggio che ne ha. ValueError se uno non c'e'."""
    gruppi = nella_chat(messaggi)
    nomi = [str(n).strip() for n in (nomi if isinstance(nomi, (list, tuple)) else [nomi]) if str(n or "").strip()]
    if not nomi:
        return gruppi[-1] if gruppi else []
    tutti = [x for g in reversed(gruppi) for x in g]
    fuori = []
    for n in nomi:
        piano, solo = n.lower(), n.split("?")[0].rsplit("/", 1)[-1].lower()
        trovato = (next((x for x in tutti if x[1].rsplit("/", 1)[-1].lower() == solo), None) or next((x for x in tutti if x[0].lower() == piano and x not in fuori), None)
                   or next((x for x in tutti if x[0] and piano in x[0].lower() and x not in fuori), None))
        if not trovato:
            raise Errore(f"«{n[:80]}» non è fra gli allegati di questa chat. Ci sono: " + (", ".join(f"«{x[0] or x[1]}»" for x in tutti[:12]) or "nessuno") + ".")
        fuori.append(trovato)
    return fuori


# --- Chiesto insieme al file: si fa subito, senza un'AI. Quella che guarda le foto non ha strumenti: «fanne un PDF» restava una risposta a parole, e «trasformala in
# PNG» la faceva ridisegnare (31/12/2026). Solo richieste corte e senz'altro dentro: il resto va all'AI, come sempre.
_ALTRO = re.compile(r"\b(?:riassu\w+|spieg\w+|tradu\w+|trascri\w+|corregg\w+|scritt\w+|cosa|perche|chi|quant[oaie]|quale|come (?:si|faccio|posso|fare)|sfond\w+|testo|parol\w+|righ\w+|word|docx?|excel|xlsx?|"
                    r"color\w+|stile|cartone|disegn\w+|logo|firm\w+|testa|pagin\w+|video|audio|zero|non)\b|\b(?:e|poi|dopo) (?:dimmi|manda|invia|spedisci|scrivi|aggiungi|togli|metti|salva|leggi|fammi|rispondi)")
_RIFIUTA = re.compile(r"\bnon (?:(?:me |ce |mi |ci )?(?:l[aoie]|l) ?)?(?:accett|prend|caric|pass|va\b|funzion|riesc|riesco|apr|legg|support)\w*")
_INSIEME = re.compile(r"\bunisc\w*|\bunir\w*|\b(?:mett|metti|metter)\w* insieme|\buniscimel\w+|\baccorp\w+|\b(?:un|uno|unico|solo|singolo) (?:unico |solo |singolo )?(?:pdf|file|documento)\b")
_LEGGERO = re.compile(r"\bpesa(?:no)? troppo|\btroppo pesant\w+|\bpiu legger\w+|\b(?:rend|fai|fall|famm|farl|fatt)\w* (?:\w+ ){0,2}piu piccol\w+|\balleggeri\w*|\bcomprimi\w*|\bcomprimer\w*|\brimpicciol\w+|\bridimension\w+|"
                      r"\bridu(?:ci|rre|r)(?:l[aeio]|mel[aeio])\b|\bridu(?:ci|cimi|rre) (?:l[ae] |il |i |quest\w+ )?(?:foto|immagin\w+|pdf|file|peso|dimension\w+|grandezza)\b")
_GIRA = re.compile(r"\b(?:gir|ruot|raddrizz)a(?:l[aeio]|mel[aeio])\b|^(?:(?:per favore|puoi|potresti|mi) )*(?:gir|ruot|raddrizz)(?:a|are|arla|armi|ami)\b")
_PESO = re.compile(r"(\d+(?:[.,]\d+)?) ?(mb|mega\w*|kb|kilobyte|kbyte)\b")
_PIXEL = re.compile(r"(\d{3,4})(?: ?[x×] ?(\d{3,4}))? ?(?:px|pixel)\b|(\d{3,4}) ?[x×] ?(\d{3,4})\b")


_PER_PAGINA = re.compile(r"\b(?:un|uno) (?:file|pdf|documento|foglio)? ?(?:per|a|ogni) (?:ogni |ciascuna )?pagina\b|\b(?:divid\w*|separa\w*|spezza\w*) (?:tutte |tutto )?(?:il |questo |i |le |il file |il pdf )?(?:file |pdf |pagine)? ?(?:in |per |una per |una )?(?:singole |ogni )?pagin[ae]\b|\bpagina per pagina\b")
_VIA = re.compile(r"\b(?:togli|toglier|tolga|leva|levar|elimina|cancella|rimuov)\w*\b")
_TIENI = re.compile(r"\b(?:estra(?:i|rre|imi)|tien\w*|ritaglia|prendi\w*|dammi|voglio|mi serv\w+|lascia\w*|separa\w*) (?:solo |soltanto |solamente )?(?:l[ae] |l |il |i )?")
_ORDINE = {"prima": 1, "seconda": 2, "terza": 3, "quarta": 4, "quinta": 5, "sesta": 6, "settima": 7, "ottava": 8, "nona": 9, "decima": 10, "ultima": "ultima", "penultima": "penultima"}
_LE_PAGINE = re.compile(r"\bpagin[ae] ((?:(?:da(?:lla)?|n|numero) )?\d{1,4}(?:(?: ?(?:,|-|e|a|alla|fino alla|al) ?| )(?:la )?\d{1,4}){0,12})(?=$|[ .,])|\b(prima|seconda|terza|quarta|quinta|sesta|settima|ottava|nona|decima|ultima|penultima)(?: (?:e|,) (?:l )?(?:la )?(ultima|seconda|terza))? pagina\b")


def _le_pagine(t: str) -> dict | None:
    """«Togli l'ultima pagina», «tieni solo le pagine 2-5», «un file per pagina»: solo se nel messaggio non c'e' altro da fare."""
    if re.search(r"\b(?:riassu\w+|spieg\w+|tradu\w+|trascri\w+|corregg\w+|scritt\w+|cosa|perche|chi|quant[oaie]|quale|word|excel|testo|parol\w+|righ\w+|firm\w+|spost\w+|gir\w+|ruot\w+|numer[io]|frase|riga|foto|non)\b"
                 r"|\b(?:e|poi|dopo) (?:dimmi|manda|invia|spedisci|scrivi|aggiungi|metti|salva|leggi|fammi|rispondi|unisci)|\b(?:nella|della|dalla|sulla|dalle|delle|nelle) (?:\w+ )?pagin", t):
        return None
    if _PER_PAGINA.search(t) and not re.search(r"\d", t):
        return {"azione": "pagine", "pagine": ""}
    trovate = list(_LE_PAGINE.finditer(t))
    if len(trovate) != 1:
        return None
    m = trovate[0]
    if m[1]:
        quali = re.sub(r"^(?:dalla|da|n|numero) ", "", m[1])
        quali = re.sub(r" ?(?:fino alla|alla|al|a|-) ?(?:la )?", "-", quali)
        quali = re.sub(r" ?(?:,|\be\b) ?(?:la )?|(?<=\d) (?=\d)", ", ", quali)
    else:
        quali = ", ".join(str(_ORDINE[x]) for x in (m[2], m[3]) if x)
    if _VIA.search(t[:m.start()]) and not _TIENI.search(t):
        return {"azione": "pagine", "pagine": quali, "togli": True}
    if _TIENI.search(t[:m.end()]) and not _VIA.search(t):
        return {"azione": "pagine", "pagine": quali}
    return None


def chiesto(testo, nomi: list[str]) -> dict | None:
    """Cosa fare dei file appena mandati, se il messaggio chiede solo questo: gli argomenti di `lavora`. nomi: come si chiamano i file."""
    if not isinstance(testo, str) or not nomi or not 3 <= len(testo.strip()) <= 200:
        return None
    piano = "".join(c for c in unicodedata.normalize("NFD", testo.lower()) if not unicodedata.combining(c))
    t = _RIFIUTA.sub(" ", re.sub(r"\s+", " ", re.sub(r"[^\w.,×–-]+", " ", piano).replace("–", "-")).strip())
    t = re.sub(r"^(?:(?:ok|perfetto|grazie|bene|adesso|ora|poi|e|anche)[ ,.]+)+", "", t)
    fini = [n.lower().split("?")[0].rsplit(".", 1)[-1] for n in nomi]
    foto = [f in ("jpg", "jpeg", "png", "webp", "gif", "bmp", "heic", "heif", "avif", "tif", "tiff") for f in fini]
    if all(n == "pdf" for n in fini) and "pagin" in t and (quali := _le_pagine(t)):
        return quali
    if altro := ritocchi_file.chiesto(testo, t, foto, fini):   # numeri di pagina, scritte, password, luce, misure, GIF... (1/1/2027)
        return altro
    if foglio := ritocchi_fogli.chiesto(testo, t, fini):   # «ordina per data», «totale per cliente»: se lo sa fare si vede aprendo il foglio (AllAI se no)
        return foglio
    if all(n == "pdf" for n in fini) and "pagin" in t:
        return None
    if _ALTRO.search(t):
        return None
    if re.search(r"\bzip\w*\b", t):
        return {"azione": "zip"}
    if all(foto):
        if len(nomi) > 1 and re.search(r"\bcollage\b", t):
            return {"azione": "collage"}
        if m := re.search(r"\britagli\w*\b.*?\b(quadrat[aoe]|fototessera|verticale|orizzontale|\d{1,2} ?[x×] ?\d{1,2})\b|\b(quadrat[ao]|fototessera)\b", t):
            quale = m[1] or m[2]
            return {"azione": "ritaglia", "formato": "quadrata" if quale.startswith("quadrat") else quale.replace(" ", "")}
        if re.search(r"\bin bianco e nero\b", t) and not re.search(r"\b(?:ma|tranne|solo|lasci\w+|con)\b", t):
            return {"azione": "bianco_nero"}
    if re.search(r"\bbianco e nero\b|\britagli", t) or not all(f or n == "pdf" for f, n in zip(foto, fini)):
        return None
    formato = re.search(r"\b(?:in|come|formato|diventare|un|uno) (?:formato |file |un |unico |solo |singolo )*(jpe?g|png|webp|pdf)\b", t)
    formato = formato[1].replace("jpeg", "jpg") if formato else ""
    if formato == "pdf" and any(foto):
        if len(nomi) > 1 and re.search(r"\b(?:separat\w+|divers[ie]|ognun\w|ciascun\w|per ogni|per foto|uno per)\b", t):
            return {"azione": "converti", "formato": "pdf", "separati": True}
        return {"azione": "unisci"}
    if formato and formato != "pdf" and all(foto):
        return {"azione": "converti", "formato": formato}
    if _INSIEME.search(t) and len(nomi) > 1 and (any(foto) or not re.search(r"\b(?:prima|poi|dopo|ordine|inizio|fondo)\b", t)):
        return {"azione": "unisci"}
    if _LEGGERO.search(t) or (_PESO.search(t) and re.search(r"\b(?:massimo|max|sotto|meno|entro|oltre|limite|superare)\b", t)):
        a = {"azione": "alleggerisci"}
        if p := _PESO.search(t):
            a["peso_mb"] = float(p[1].replace(",", ".")) / (1 if p[2].startswith("m") else 1024)
        if (p := _PIXEL.search(t)) and all(foto):
            a["lato"] = max(int(x) for x in p.groups() if x)
        return a
    if _GIRA.search(t):
        g = re.search(r"\b(90|180|270)\b", t)
        gradi = int(g[1]) if g else 180 if re.search(r"sottosopra|capovolt|testa in giu|a rovescio", t) else 90
        return {"azione": "gira", "gradi": (360 - gradi) % 360 if re.search(r"\bsinistra|\bantiorari", t) else gradi, "verso": bool(g or gradi == 180 or re.search(r"destra|sinistra|orari", t))}
    return None


def _nome(nome: str) -> str:
    return re.sub(r"\.\w{1,5}$", "", str(nome or "")).strip() or "file"


def _e_foto(tipo: str) -> bool:
    return str(tipo).startswith("image/")


def _foto(dati: bytes, nome: str, lato: int = LATO, trasparenza: bool = False):
    try:
        return argini.apri_foto(dati, lato, trasparenza)
    except argini.TroppoGrande as exc:
        raise Errore(f"«{nome}» {exc}") from exc
    except Exception as exc:  # noqa: BLE001 - una HEIC, un file rovinato
        raise Errore(f"«{nome}» non si riesce ad aprire: se è una foto HEIC dell'iPhone, va mandata come JPG (nelle impostazioni della Fotocamera: Formati, «Più compatibile»).") from exc


def _foto_in_pdf(dati: bytes, nome: str) -> bytes:
    im = _foto(dati, nome).convert("RGB")
    larga, alta = (8.27, 11.69) if im.height >= im.width else (11.69, 8.27)   # al massimo un A4, per il verso della foto
    fuori = io.BytesIO()
    im.save(fuori, "PDF", resolution=max(im.width / larga, im.height / alta), quality=88)
    return fuori.getvalue()


def _letto(dati: bytes, nome: str):
    from pypdf import PdfReader
    try:
        pdf = PdfReader(io.BytesIO(dati))
        chiuso = pdf.is_encrypted and not pdf.decrypt("")
        quante = 0 if chiuso else len(pdf.pages)
    except Exception as exc:  # noqa: BLE001
        raise Errore(f"«{nome}» non si lascia leggere: forse è rovinato.") from exc
    if chiuso:
        raise Errore(f"«{nome}» è protetto da una password: va salvato senza password dal suo programma, poi si rimanda qui.")
    if quante > MASSIME:
        raise Errore(f"«{nome}» ha {quante} pagine: qui arrivo a {MASSIME}.")
    return pdf


def _scritto(nuovo, quante: int) -> bytes:
    """Il PDF finito, riletto: se le pagine non tornano non si da'."""
    from pypdf import PdfReader
    fuori = io.BytesIO()
    nuovo.write(fuori)
    dati = fuori.getvalue()
    if (venute := len(PdfReader(io.BytesIO(dati)).pages)) != quante:
        raise Errore(f"è venuto con {venute} pagine invece di {quante}: non l'ho tenuto.")
    return dati


def _solo_pdf(file: list, che: str) -> None:
    if altri := [n for n, t, _d in file if t != "application/pdf"]:
        raise Errore(f"«{altri[0]}» non è un PDF: {che} si può fare solo con un PDF. {NON_QUI}.")


def _unisci(file: list, a: dict) -> tuple[list, str]:
    from pypdf import PdfWriter
    if altri := [n for n, t, _d in file if t != "application/pdf" and not _e_foto(t)]:
        raise Errore(f"«{altri[0]}» non è un PDF né una foto: prima va salvato in PDF dal suo programma. {NON_QUI}.")
    insieme, dentro = PdfWriter(), []
    for nome, tipo, dati in file:
        pdf = _letto(dati if tipo == "application/pdf" else _foto_in_pdf(dati, nome), nome)
        insieme.append(pdf)
        dentro.append((nome, len(pdf.pages)))
    quante = sum(n for _n, n in dentro)
    titolo = _nome(a.get("nome") or (dentro[0][0] if len(dentro) == 1 else f"{_nome(dentro[0][0])} e altri {len(dentro) - 1}"))
    return [(titolo + ".pdf", "application/pdf", _scritto(insieme, quante))], f"Un PDF solo di {pagine_pdf._conta(quante)}, in quest'ordine: " + ", ".join(f"«{n}» ({pagine_pdf._conta(q)})" for n, q in dentro[:QUANTI]) + "."


def _girate(file: list, a: dict) -> tuple[list, str]:
    giro = pagine_pdf._giro(a.get("gradi") or 90)
    fuori, detto = [], []
    for nome, tipo, dati in file:
        if _e_foto(tipo):
            im = _foto(dati, nome, 4000, True).rotate(-giro, expand=True)
            fuori.append(_salvata(im, nome, "png" if tipo == "image/png" else "jpg"))
            detto.append(f"«{nome}»")
            continue
        _solo_pdf([(nome, tipo, dati)], "girare le pagine")
        pdf = _letto(dati, nome)
        quante = len(pdf.pages)
        quali = {n for g in pagine_pdf.pagine_dette(a.get("pagine"), quante) for n in g} if str(a.get("pagine") or "").strip() else set(range(1, quante + 1))
        fuori.append((f"{_nome(a.get('nome') or nome)}{'' if a.get('nome') else ' girato'}.pdf", "application/pdf", _pezzo(pdf, list(range(1, quante + 1)), giro, quali)))
        detto.append(f"«{nome}» ({'tutte le pagine' if len(quali) == quante else 'pagine ' + pagine_pdf._si_legge(sorted(quali))})")
    return fuori, f"Girato di {giro} gradi in senso orario: " + ", ".join(detto) + "."


def _pezzo(pdf, pagine: list[int], giro: int = 0, quali=frozenset()) -> bytes:
    from pypdf import PdfWriter
    nuovo = PdfWriter()
    nuovo.append(pdf, pages=[n - 1 for n in pagine], import_outline=False)
    if giro:
        for n, pagina in zip(pagine, nuovo.pages):
            if n in quali:
                pagina.rotate(giro)
    return _scritto(nuovo, len(pagine))


def _pagine(file: list, a: dict) -> tuple[list, str]:
    _solo_pdf(file, "prendere o togliere le pagine")
    fuori, detto = [], []
    togli = a.get("togli") is True or str(a.get("togli")).lower() in ("true", "si", "sì", "1", "yes")
    for nome, _tipo, dati in file:
        pdf = _letto(dati, nome)
        quante = len(pdf.pages)
        gruppi = pagine_pdf.pagine_dette(a.get("pagine"), quante)
        if togli:
            via = {n for g in gruppi for n in g}
            gruppi = [[n for n in range(1, quante + 1) if n not in via]]
            if not str(a.get("pagine") or "").strip() or not gruppi[0]:
                raise Errore("Di' in «pagine» quali togliere: non possono essere tutte.")
        base = _nome(a.get("nome") or nome)
        for g in gruppi:
            q = f"{base} - {'pagina' if len(g) == 1 else 'pagine'} {pagine_pdf._si_legge(g)}" if len(gruppi) > 1 or not a.get("nome") else base
            fuori.append((q.replace(", ", " ") + ".pdf", "application/pdf", _pezzo(pdf, g)))
        detto.append(f"«{nome}» aveva {pagine_pdf._conta(quante)}: " + "; ".join(f"un file con {'la pagina' if len(g) == 1 else 'le pagine'} {pagine_pdf._si_legge(g)}" for g in gruppi[:8]) + ("…" if len(gruppi) > 8 else ""))
    return fuori, " ".join(detto) + "."


def _salvata(im, nome: str, formato: str, qualita: int = 90) -> tuple[str, str, bytes]:
    tipo_pil, tipo = _FORMATI[formato]
    if tipo_pil == "JPEG" and im.mode != "RGB":
        from PIL import Image
        if im.mode in ("RGBA", "LA", "P"):   # il JPG non ha il trasparente: il fondo e' bianco, non nero
            sopra = im.convert("RGBA")
            sotto = Image.new("RGB", im.size, "white")
            sotto.paste(sopra, mask=sopra.getchannel("A"))
            im = sotto
        else:
            im = im.convert("RGB")
    fuori = io.BytesIO()
    im.save(fuori, tipo_pil, **({"optimize": True} if tipo_pil == "PNG" else {"quality": qualita}))
    return f"{_nome(nome)}.{'jpg' if formato == 'jpeg' else formato}", tipo, fuori.getvalue()


def _convertite(file: list, a: dict) -> tuple[list, str]:
    formato = str(a.get("formato") or "").strip().lower().lstrip(".")
    if formato == "pdf":
        return _unisci(file, a) if len(file) == 1 or not a.get("separati") else ([(f"{_nome(n)}.pdf", "application/pdf", _unisci([(n, t, d)], {})[0][0][2]) for n, t, d in file], "Un PDF per ogni file.")
    if formato not in _FORMATI:
        raise Errore("«formato»: qui si può fare jpg, png, webp o pdf. Per un Word o un Excel leggi il documento e usa crea_file.")
    if altri := [n for n, t, _d in file if not _e_foto(t)]:
        raise Errore(f"«{altri[0]}» non è una foto. Un PDF diventa un Word leggendolo (leggi_allegato) e riscrivendolo con crea_file; le pagine come immagini si fanno solo con Jack sul PC collegato.")
    return [_salvata(_foto(d, n, 5000, formato != "jpg"), n, formato) for n, _t, d in file], f"In {formato.upper()}: " + ", ".join(f"«{n}»" for n, _t, _d in file) + "."


def _mb(n: int) -> str:
    return f"{n / 2**20:.1f} MB".replace(".", ",") if n >= 100_000 else f"{max(1, round(n / 1024))} KB"


def _pdf_leggero(dati: bytes, nome: str, lato: int, quanto: int) -> bytes:
    from pypdf import PdfWriter
    nuovo, gia = PdfWriter(clone_from=_letto(dati, nome)), set()
    for pagina in nuovo.pages:
        with contextlib.suppress(Exception):   # una pagina coi comandi fatti male si lascia com'e'
            pagina.compress_content_streams()
        try:
            dentro = pagina["/Resources"]["/XObject"].get_object()
            chiavi = [k for k in dentro if dentro[k].get_object().get("/Subtype") == "/Image"]
        except Exception:  # noqa: BLE001 - una pagina senza immagini
            continue
        for k in chiavi:   # una alla volta: tutte quelle di una pagina insieme riempirebbero la memoria
            with contextlib.suppress(Exception):
                rif, o = dentro.raw_get(k), dentro[k].get_object()
                if getattr(rif, "idnum", None) in gia or "/SMask" in o or "/Mask" in o or not 250_000 < int(o["/Width"]) * int(o["/Height"]) < 26_000_000:
                    continue
                gia.add(getattr(rif, "idnum", None))
                im = pagina.images[k]
                if im.image is None or im.image.mode not in ("RGB", "L"):
                    continue
                prima, vecchia = len(o._data), (dict(o), o._data)
                piccola = im.image.copy()
                piccola.thumbnail((lato, lato))
                im.replace(piccola, quality=quanto)
                dopo = im.indirect_reference.get_object()
                if len(dopo._data) >= prima:   # era gia' piu' leggera: si rimette
                    dopo.clear()
                    dopo.update(vecchia[0])
                    dopo._data = vecchia[1]
    with contextlib.suppress(Exception):
        nuovo.compress_identical_objects(remove_identicals=True, remove_orphans=True)
    return _scritto(nuovo, len(nuovo.pages))


def _leggeri(file: list, a: dict) -> tuple[list, str]:
    try:
        tetto = int(float(str(a.get("peso_mb") or 0).replace(",", ".")) * 2**20)
        lato = max(0, min(5000, int(float(a.get("lato") or 0))))
    except (TypeError, ValueError):
        raise Errore("«peso_mb» e «lato» sono numeri: 2 vuol dire al massimo 2 MB.") from None
    fuori, detto = [], []
    for nome, tipo, dati in file:
        if tipo == "application/pdf":
            meglio = dati
            for misura, quanto in ((1800, 70), (1300, 55), (900, 40)):
                fatto = _pdf_leggero(dati, nome, misura, quanto)
                meglio = min(meglio, fatto, key=len)
                if not tetto and len(meglio) < len(dati) * 0.7 or tetto and len(meglio) <= tetto:
                    break
            nuovo = (f"{_nome(nome)} leggero.pdf", tipo, meglio)
        elif _e_foto(tipo):
            nuovo = None
            for misura, quanto in (((lato, 88), (lato, 75), (lato, 60)) if lato else ((2000, 82), (1600, 75), (1200, 68), (900, 60), (600, 50))):
                prova = _salvata(_foto(dati, nome, misura), f"{_nome(nome)} piccola", "jpg", quanto)
                nuovo = prova if nuovo is None or len(prova[2]) < len(nuovo[2]) else nuovo
                if not tetto or len(nuovo[2]) <= tetto:
                    break
        else:
            raise Errore(f"«{nome}» non è un PDF né una foto: per mandarlo più leggero si può fare uno zip.")
        if len(nuovo[2]) >= len(dati) and not lato:
            detto.append(f"«{nome}» è già leggero ({_mb(len(dati))}): non si riesce a farlo pesare meno senza rovinarlo")
            continue
        detto.append(f"«{nome}» da {_mb(len(dati))} a {_mb(len(nuovo[2]))}" + (f" (più di così non scende: il limite di {_mb(tetto)} NON è rispettato, dillo)" if tetto and len(nuovo[2]) > tetto else ""))
        fuori.append(nuovo)
    return fuori, "; ".join(detto) + "."


def _zip(file: list, a: dict) -> tuple[list, str]:
    fuori, usati = io.BytesIO(), set()
    with zipfile.ZipFile(fuori, "w", zipfile.ZIP_DEFLATED) as z:
        for nome, _tipo, dati in file:
            n, k = re.sub(r"[\\/:*?\"<>|\x00-\x1f]+", " ", nome).strip(" .") or "file", 2
            base = Path(n)
            while n.lower() in usati:
                n, k = f"{base.stem} {k}{base.suffix}", k + 1
            usati.add(n.lower())
            z.writestr(n, dati)
    return [(_nome(a.get("nome") or "File") + ".zip", "application/zip", fuori.getvalue())], f"Uno zip con {len(file)} file."


_MISURE = {"quadrata": (1, 1), "quadrato": (1, 1), "fototessera": (35, 45), "verticale": (9, 16), "orizzontale": (16, 9)}


def _solo_foto(file: list) -> None:
    if altri := [n for n, t, _d in file if not _e_foto(t)]:
        raise Errore(f"«{altri[0]}» non è una foto: questo si fa solo con le foto.")


def _ritagliate(file: list, a: dict) -> tuple[list, str]:
    """Il centro della foto, nella forma detta. La foto non si ridisegna: i punti sono i suoi."""
    _solo_foto(file)
    detto = str(a.get("formato") or "quadrata").strip().lower()
    m = re.fullmatch(r"(\d{1,4}) ?[:x×/] ?(\d{1,4})", detto)
    forma = _MISURE.get(detto) or (m and (int(m[1]), int(m[2])))
    if not forma or not min(forma) or not 0.1 <= forma[0] / forma[1] <= 10:
        raise Errore("«formato» per ritagliare: quadrata, fototessera, verticale, orizzontale, o le proporzioni (4:5).")
    fuori = []
    for nome, tipo, dati in file:
        im = _foto(dati, nome, 4000, tipo == "image/png")
        larga = min(im.width, round(im.height * forma[0] / forma[1]))
        alta = min(im.height, round(larga * forma[1] / forma[0]))
        # Da una foto in piedi si tiene un po' piu' l'alto, dove stanno i visi.
        x, y = (im.width - larga) // 2, round((im.height - alta) * (0.35 if im.height > im.width else 0.5))
        fuori.append(_salvata(im.crop((x, y, x + max(1, larga), y + max(1, alta))), f"{_nome(nome)} ritagliata", "png" if tipo == "image/png" else "jpg", 93))
    nota = " Per i documenti controlla che il viso sia centrato e riempia la foto." if detto == "fototessera" else ""
    return fuori, f"Ritagliata al centro, {'quadrata' if forma == (1, 1) else f'{forma[0]}:{forma[1]}'}: " + ", ".join(f"«{n}»" for n, _t, _d in file) + "." + nota


def _bianco_nero(file: list, _a: dict) -> tuple[list, str]:
    _solo_foto(file)
    return [_salvata(_foto(d, n, 4000).convert("L"), f"{_nome(n)} bianco e nero", "jpg", 93) for n, _t, d in file], "In bianco e nero: " + ", ".join(f"«{n}»" for n, _t, _d in file) + "."


def _collage(file: list, a: dict) -> tuple[list, str]:
    from PIL import Image, ImageOps
    _solo_foto(file)
    if not 2 <= len(file) <= 16:
        raise Errore("Per un collage servono da 2 a 16 foto.")
    colonne = 2 if len(file) <= 4 else 3 if len(file) <= 9 else 4
    righe = [file[i:i + colonne] for i in range(0, len(file), colonne)]
    larga, spazio = 2000, 16
    foglio, y = Image.new("RGB", (larga, spazio + sum((larga - spazio) // len(r) * (3 if len(r) == 1 else 5) // 5 for r in righe)), "white"), spazio
    for r in righe:   # l'ultima riga, se e' corta, si allarga: niente buchi
        passo = (larga - spazio) // len(r)
        alto = passo * 3 // 5 if len(r) == 1 else passo
        for i, (nome, _tipo, dati) in enumerate(r):
            foglio.paste(ImageOps.fit(_foto(dati, nome, 1400), (passo - spazio, alto - spazio), centering=(0.5, 0.4)), (spazio + i * passo, y))
        y += alto
    return [_salvata(foglio, _nome(a.get("nome") or "Collage"), "jpg", 92)], f"Un collage con {len(file)} foto."


def _sottotitoli(file: list, a: dict) -> tuple[list, str]:
    """«Arrivano 3 secondi in ritardo»: i tempi si spostano tutti, il testo non si tocca (sottotitoli.py)."""
    nome, _tipo, dati = file[0]
    if not (f := sottotitoli.sposta(attachments.decodifica_testo(dati), float(a["secondi"]))):
        raise ritocchi_fogli.AllAI()
    di = abs(float(a["secondi"]))
    quanto = f"{di:g}".replace(".", ",") + (" secondo" if di == 1 else " secondi")
    detto = f"I sottotitoli ora arrivano {quanto} {'prima' if float(a['secondi']) < 0 else 'dopo'}: {f['quanti']} in tutto, il testo è quello di prima."
    if f["via"]:
        detto += f" {len(f['via'])} finivano prima dell'inizio del video e li ho tolti." if len(f["via"]) > 1 else " Uno finiva prima dell'inizio del video e l'ho tolto."
    fine = ".vtt" if f["testo"].lstrip().upper().startswith("WEBVTT") else ".srt"
    return [(f"{_nome(nome)} a tempo{fine}", "text/plain", f["testo"].encode("utf-8"))], detto


_FA = {"sottotitoli": _sottotitoli, "ritaglia": _ritagliate, "bianco_nero": _bianco_nero, "collage": _collage, "unisci": _unisci, "pagine": _pagine, "gira": _girate, "alleggerisci": _leggeri, "converti": _convertite, "zip": _zip, **ritocchi_file.FA, **ritocchi_fogli.FA}


def lavora(file: list[tuple[str, str, bytes]], a: dict) -> tuple[list[tuple[str, str, bytes]], str]:
    """([(nome, tipo, dati)] nuovi, com'e' andata). file: [(nome, tipo, dati)] nell'ordine giusto. ValueError con quello che non va."""
    che = str(a.get("azione") or "").strip().lower()
    che = che if che in _FA else _ANCHE.get(che, "")
    if not che:
        raise Errore("«azione»: una fra " + ", ".join(AZIONI) + ".")
    if che == "pagine" and str(a.get("azione")).strip().lower() == "togli":
        a = {**a, "togli": True}
    if not file:
        raise Errore("Non trovo file allegati in questa chat: chiedi all'utente di mandarli qui.")
    if len(file) > QUANTI or (peso := sum(len(d) for _n, _t, d in file)) > PESO:
        raise Errore(f"Sono troppi per volta: al massimo {QUANTI} file e {_mb(PESO)} in tutto.")
    # Le foto si prendono il loro posto da sole (argini.apri_foto): contarle anche qui le farebbe aspettare se stesse.
    with argini.posto(min((60 if che in ritocchi_fogli.FA else 2) * sum(len(d) for _n, t, d in file if not _e_foto(t)), 60_000_000)):   # un Excel aperto pesa decine di volte il file
        try:
            fuori, detto = _FA[che](file, a)
        except (Errore, argini.TroppoGrande, ritocchi_fogli.AllAI):
            raise
        except Exception as exc:  # noqa: BLE001 - un file fatto male non ferma la risposta
            raise Errore(f"Non ci sono riuscito ({type(exc).__name__}): uno dei file è fatto in un modo che non si lascia lavorare.") from exc
        if len(fuori) > FUORI:
            quanti = len(fuori)
            fuori, _ = _zip(fuori, {"nome": a.get("nome") or f"{_nome(file[0][0])} diviso"})
            detto += f" Sono {quanti} file: stanno tutti in uno zip."
    return fuori, detto
