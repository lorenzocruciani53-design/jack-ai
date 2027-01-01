"""Altri lavori sui file mandati in chat, fatti dal programma: numeri di pagina, scritte, password, due pagine per foglio, il testo in Word; e per le foto specchiare,
schiarire, misure precise, bordi, scritte, GIF, fototessere (1/1/2027).

Su cinquanta richieste normali ne partivano dodici: il resto finiva a un'AI che o diceva di non poterlo fare, o ridisegnava la foto cambiandola. Qui i punti sono i suoi.
Le funzioni hanno la stessa forma di file_allegati: (file, argomenti) -> (file nuovi, com'e' andata). `chiesto` capisce solo le richieste corte e senz'altro dentro."""
from __future__ import annotations

import io
import re

A4 = (595.28, 841.89)
_RIEMPITIVO = frozenset(
    "il lo la i gli le l un uno una di del della dei delle degli a al alla ai alle in nel nella su sul sulla per per' con mi me ci ti e ed o favore puoi potresti riesci vorrei voglio grazie jack ciao ok questo questa questi queste "
    "quest quello quella pdf file documento foto fotografia immagine immagini foto' allegato tutto tutta tutti tutte po poco piu un' bene solo ora adesso subito qui da metti mettici mettimi mettilo mettila fammi fai fallo falla rendi rendila "
    "rendilo aggiungi aggiungici inserisci che sia si fanne farne facci crea creami mettile mettili dimmi vorremmo anche insieme".split())


def _mod():
    from . import file_allegati   # ci chiama lui: qui dentro, per non rincorrersi
    return file_allegati


def _conta(n: int) -> str:
    return f"{n} {'pagina' if n == 1 else 'pagine'}"


# ------------------------------------------------------------------------------------------------ PDF
def _winansi(testo: str) -> bytes:
    """Il testo per il carattere di serie dei PDF; quello che non c'e' (emoji, altri alfabeti) si toglie."""
    b = testo.encode("cp1252", "ignore")
    return b.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


_LARGHE = {**dict.fromkeys("ijl.,:;'|!I ", .28), **dict.fromkeys("frt()-/", .34), **dict.fromkeys("mwMW@%", .86), **dict.fromkeys("ABCDEFGHKNOPQRSTUVXYZ&", .69)}


def _lunga(testo: str, alto: float) -> float:
    return sum(_LARGHE.get(c, .55) for c in testo) * alto


def _sopra(nuovo, pagina, comandi: bytes, opaco: float = 1.0) -> None:
    """Scrive sulla pagina, con l'origine in basso a sinistra di quello che si vede."""
    from pypdf import PageObject
    from pypdf.generic import DictionaryObject, FloatObject, NameObject, StreamObject
    if pagina.get("/Rotate"):
        pagina.transfer_rotation_to_content()
    x0, y0 = float(pagina.mediabox.left), float(pagina.mediabox.bottom)
    strato = PageObject.create_blank_page(None, float(pagina.mediabox.width), float(pagina.mediabox.height))
    strato[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/JkF"): DictionaryObject({
            NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"), NameObject("/BaseFont"): NameObject("/Helvetica"), NameObject("/Encoding"): NameObject("/WinAnsiEncoding")})}),
        NameObject("/ExtGState"): DictionaryObject({NameObject("/JkG"): DictionaryObject({NameObject("/ca"): FloatObject(opaco)})})})
    flusso = StreamObject()
    flusso.set_data(b"q /JkG gs " + comandi + b" Q")
    strato[NameObject("/Contents")] = flusso
    if x0 or y0:
        pagina.merge_translated_page(strato, x0, y0)
    else:
        pagina.merge_page(strato)


def _nuovo(pdf):
    from pypdf import PdfWriter
    n = PdfWriter()
    n.append(pdf, import_outline=False)
    return n


def _ogni_pdf(file, che: str, suffisso: str, lavoro) -> tuple[list, list]:
    """lavoro(pdf, nome) -> (scrittore, quante pagine deve avere)."""
    F = _mod()
    F._solo_pdf(file, che)
    fuori, nomi = [], []
    for nome, _t, dati in file:
        scritto, quante = lavoro(F._letto(dati, nome), nome)
        fuori.append((f"{F._nome(nome)} {suffisso}.pdf", "application/pdf", F._scritto(scritto, quante)))
        nomi.append(f"«{nome}»")
    return fuori, nomi


def numera(file: list, a: dict) -> tuple[list, str]:
    col_totale = bool(a.get("totale"))

    def lavoro(pdf, _nome):
        n = _nuovo(pdf)
        quante = len(n.pages)
        for i, p in enumerate(n.pages, 1):
            t = f"{i} di {quante}" if col_totale else str(i)
            giro = int(p.get("/Rotate") or 0) % 180
            larga = float(p.mediabox.height if giro else p.mediabox.width)
            _sopra(n, p, f"BT /JkF 10 Tf 0.25 g {(larga - _lunga(t, 10)) / 2:.1f} 22 Td ".encode() + b"(" + _winansi(t) + b") Tj ET")
        return n, quante
    fuori, nomi = _ogni_pdf(file, "numerare le pagine", "numerato", lavoro)
    return fuori, f"Ho messo i numeri in basso al centro di ogni pagina: {', '.join(nomi)}."


def scritta(file: list, a: dict) -> tuple[list, str]:
    """La scritta sul PDF (di traverso e leggera, o in alto o in basso) o sulla foto."""
    F = _mod()
    testo = " ".join(str(a.get("testo") or "").split())[:120]
    if not testo:
        raise F.Errore("Che cosa devo scriverci sopra?")
    if all(F._e_foto(t) for _n, t, _d in file):
        return _scritta_foto(file, a, testo)
    dove = str(a.get("dove") or "traverso")
    if not _winansi(testo).strip():
        raise F.Errore("Quella scritta ha caratteri che sul PDF non si possono mettere: prova con le lettere normali.")

    def lavoro(pdf, _nome):
        import math
        n = _nuovo(pdf)
        for p in n.pages:
            giro = int(p.get("/Rotate") or 0) % 180
            w, h = float(p.mediabox.width), float(p.mediabox.height)
            w, h = (h, w) if giro else (w, h)
            if dove in ("alto", "basso"):
                alto = min(14.0, 14 * (w - 60) / max(1, _lunga(testo, 14)))
                _sopra(n, p, f"BT /JkF {alto:.1f} Tf 0.15 g {(w - _lunga(testo, alto)) / 2:.1f} {h - 30 if dove == 'alto' else 22:.1f} Td ".encode() + b"(" + _winansi(testo) + b") Tj ET")
                continue
            giu = math.atan2(h, w)
            alto = min(110.0, math.hypot(w, h) * .72 / max(.5, _lunga(testo, 1)))
            c, s, mezza = math.cos(giu), math.sin(giu), _lunga(testo, alto) / 2
            x, y = w / 2 - mezza * c + alto * .35 * s, h / 2 - mezza * s - alto * .35 * c
            _sopra(n, p, f"BT /JkF {alto:.1f} Tf 0.5 g {c:.4f} {s:.4f} {-s:.4f} {c:.4f} {x:.1f} {y:.1f} Tm ".encode() + b"(" + _winansi(testo) + b") Tj ET", .28)
        return n, len(n.pages)
    fuori, nomi = _ogni_pdf(file, "mettere una scritta", "con scritta", lavoro)
    return fuori, f"Ho messo «{testo}» {'in ' + dove if dove in ('alto', 'basso') else 'di traverso, leggera,'} su ogni pagina: {', '.join(nomi)}."


def password(file: list, a: dict) -> tuple[list, str]:
    F = _mod()
    chiave = str(a.get("password") or "")
    if not 1 <= len(chiave) <= 127:
        raise F.Errore("Quale password devo mettere? Scrivimela così: «password: …».")

    def lavoro(pdf, _nome):
        n = _nuovo(pdf)
        n.encrypt(chiave, algorithm="AES-256")
        return n, len(pdf.pages)
    F._solo_pdf(file, "mettere una password")
    fuori = []
    for nome, _t, dati in file:
        n, _q = lavoro(F._letto(dati, nome), nome)
        b = io.BytesIO()
        n.write(b)
        from pypdf import PdfReader
        prova = PdfReader(io.BytesIO(b.getvalue()))   # si tiene solo se senza password non si apre, e con quella si'
        if not prova.is_encrypted or prova.decrypt("") or not PdfReader(io.BytesIO(b.getvalue()), password=chiave).pages:
            raise F.Errore("la password non ha preso: non ho tenuto il file.")
        fuori.append((f"{F._nome(nome)} protetto.pdf", "application/pdf", b.getvalue()))
    return fuori, "Adesso si apre solo con la password che mi hai dato. Conservala: se la perdi non si recupera, e il file di prima resta senza."


def senza_password(file: list, a: dict) -> tuple[list, str]:
    from pypdf import PdfReader, PdfWriter
    F = _mod()
    F._solo_pdf(file, "togliere la password")
    fuori = []
    for nome, _t, dati in file:
        try:
            pdf = PdfReader(io.BytesIO(dati))
            chiuso = pdf.is_encrypted
            aperto = not chiuso or pdf.decrypt("") or a.get("password") and pdf.decrypt(str(a["password"]))
        except Exception as exc:  # noqa: BLE001
            raise F.Errore(f"«{nome}» non si lascia leggere: forse è rovinato.") from exc
        if not chiuso:
            raise F.Errore(f"«{nome}» non ha nessuna password.")
        if not aperto:
            raise F.Errore(f"{'la password non è quella giusta' if a.get('password') else 'mi serve la password con cui si apre'}: scrivimela così, «password: …».")
        n = PdfWriter()
        n.append(pdf, import_outline=False)
        fuori.append((f"{F._nome(nome)} senza password.pdf", "application/pdf", F._scritto(n, len(pdf.pages))))
    return fuori, "Ecco la copia che si apre senza password."


def _in_ordine(pdf, ordine: list[int]):
    from pypdf import PdfWriter
    n = PdfWriter()
    for i in ordine:
        n.append(pdf, pages=[i - 1], import_outline=False)
    return n, len(ordine)


def inverti(file: list, _a: dict) -> tuple[list, str]:
    fuori, nomi = _ogni_pdf(file, "invertire le pagine", "al contrario", lambda pdf, _n: _in_ordine(pdf, list(range(len(pdf.pages), 0, -1))))
    return fuori, f"Pagine in ordine contrario, dall'ultima alla prima: {', '.join(nomi)}."


def _quale(detta, quante: int) -> int:
    F = _mod()
    d = str(detta or "").strip().lower()
    n = quante if d == "ultima" else quante - 1 if d == "penultima" else int(d) if d.isdigit() else 0
    if not 1 <= n <= quante:
        raise F.Errore(f"la pagina {detta} non c'è: il file ha {_conta(quante)}.")
    return n


def sposta(file: list, a: dict) -> tuple[list, str]:
    """pagine: quale; dove: inizio, fine, o il numero del posto nuovo."""
    detto = []

    def lavoro(pdf, _nome):
        quante = len(pdf.pages)
        n, dove = _quale(a.get("pagine"), quante), str(a.get("dove") or "inizio")
        posto = 1 if dove == "inizio" else quante if dove == "fine" else _quale(dove, quante)
        ordine = [x for x in range(1, quante + 1) if x != n]
        ordine.insert(posto - 1, n)
        detto.append(f"La pagina {n} adesso è la {posto}")
        return _in_ordine(pdf, ordine)
    fuori, _ = _ogni_pdf(file, "spostare le pagine", "riordinato", lavoro)
    return fuori, "; ".join(detto) + "."


def doppia(file: list, a: dict) -> tuple[list, str]:
    def lavoro(pdf, _nome):
        n = _quale(a.get("pagine"), len(pdf.pages))
        return _in_ordine(pdf, [*range(1, n + 1), n, *range(n + 1, len(pdf.pages) + 1)])
    fuori, _ = _ogni_pdf(file, "ripetere una pagina", "con pagina doppia", lavoro)
    return fuori, f"La pagina {a.get('pagine')} adesso c'è due volte di fila."


def a_meta(file: list, a: dict) -> tuple[list, str]:
    F = _mod()
    F._solo_pdf(file, "dividere")
    parti = max(2, min(12, int(a.get("quanti") or 2)))
    fuori, detto = [], []
    for nome, _t, dati in file:
        pdf = F._letto(dati, nome)
        quante = len(pdf.pages)
        if quante < parti:
            raise F.Errore(f"«{nome}» ha {_conta(quante)}: non si divide in {parti}.")
        da = 0
        for k in range(parti):
            fino = da + quante // parti + (k < quante % parti)
            n, q = _in_ordine(pdf, list(range(da + 1, fino + 1)))
            fuori.append((f"{F._nome(nome)} - parte {k + 1}.pdf", "application/pdf", F._scritto(n, q)))
            detto.append(f"parte {k + 1}: {'pagina ' + str(fino) if fino == da + 1 else f'pagine {da + 1}-{fino}'}")
            da = fino
    return fuori, f"Diviso in {parti}. " + "; ".join(detto)[:400] + "."


def due_per_foglio(file: list, _a: dict) -> tuple[list, str]:
    def lavoro(pdf, _nome):
        from pypdf import PdfWriter, Transformation
        n = PdfWriter()
        pagine = _nuovo(pdf).pages
        alto, largo = A4
        for i in range(0, len(pagine), 2):
            foglio = n.add_blank_page(largo, alto)
            for k, p in enumerate(pagine[j] for j in range(i, min(i + 2, len(pagine)))):
                if p.get("/Rotate"):
                    p.transfer_rotation_to_content()
                w, h = float(p.mediabox.width), float(p.mediabox.height)
                scala = min((largo / 2 - 24) / w, (alto - 36) / h)
                x = k * largo / 2 + (largo / 2 - w * scala) / 2 - float(p.mediabox.left) * scala
                y = (alto - h * scala) / 2 - float(p.mediabox.bottom) * scala
                foglio.merge_transformed_page(p, Transformation().scale(scala).translate(x, y))
        return n, (len(pagine) + 1) // 2
    fuori, nomi = _ogni_pdf(file, "mettere due pagine per foglio", "2 per foglio", lavoro)
    return fuori, f"Due pagine affiancate su ogni foglio A4 in orizzontale: {', '.join(nomi)}."


def _vuota(p) -> bool:
    if (p.extract_text() or "").strip():
        return False
    segni = p.get_contents()
    dati = segni.get_data() if segni is not None else b""
    return not re.search(rb"(?<![\w/])(?:Do|BI|S|s|f\*?|F|B\*?|b\*?|sh|Tj|TJ)(?![\w])", dati)   # niente immagini, linee, riempimenti o scritte


def senza_bianche(file: list, _a: dict) -> tuple[list, str]:
    F, detto = _mod(), []

    def lavoro(pdf, nome):
        piene = [i for i, p in enumerate(pdf.pages, 1) if not _vuota(p)]
        tolte = len(pdf.pages) - len(piene)
        if not tolte:
            raise F.Errore(f"in «{nome}» non ho trovato pagine vuote. Se sono scansioni di fogli bianchi dimmi i numeri e le tolgo.")
        if not piene:
            raise F.Errore(f"in «{nome}» tutte le pagine risultano vuote: non l'ho toccato.")
        detto.append(f"«{nome}»: tolte {_conta(tolte)} ({', '.join(str(i) for i in range(1, len(pdf.pages) + 1) if i not in piene)[:120]})")
        return _in_ordine(pdf, piene)
    fuori, _ = _ogni_pdf(file, "togliere le pagine bianche", "senza bianche", lavoro)
    return fuori, "; ".join(detto) + "."


def _testo_del(pdf, nome: str) -> list[str]:
    F = _mod()
    pagine = [re.sub(r"[\x00-\x08\x0b-\x1f]", "", p.extract_text() or "").strip() for p in pdf.pages]
    parole = sum(map(len, pagine))
    if not parole or parole < 10 * len(pagine) and any("/XObject" in (p.get("/Resources") or {}) for p in pdf.pages):
        raise F.Errore(f"«{nome}» è una scansione: dentro ci sono immagini, non parole. Mandami le pagine come foto e leggo quello che c'è scritto.")
    return pagine


def testo(file: list, a: dict) -> tuple[list, str]:
    """Le parole del PDF, in un .txt o in un Word."""
    F = _mod()
    F._solo_pdf(file, "prendere il testo")
    word = str(a.get("formato") or "") == "word"
    fuori = []
    for nome, _t, dati in file:
        pagine = _testo_del(F._letto(dati, nome), nome)
        if not word:
            fuori.append((f"{F._nome(nome)}.txt", "text/plain", "\n\n".join(pagine).encode("utf-8-sig")))
            continue
        from docx import Document
        d = Document()
        for i, p in enumerate(pagine):
            if i:
                d.add_page_break()
            for blocco in _a_paragrafi(p):
                d.add_paragraph(blocco)
        b = io.BytesIO()
        d.save(b)
        fuori.append((f"{F._nome(nome)}.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", b.getvalue()))
    return fuori, ("Ecco il Word, da modificare. Ci sono tutte le parole, pagina per pagina; immagini, colonne e tabelle dal PDF non passano uguali: dai un'occhiata prima di usarlo." if word
                   else "Ecco tutto il testo, in un file da aprire e copiare.")


def _a_paragrafi(t: str) -> list[str]:
    """Le righe del PDF vanno a capo dove finiva il foglio: si riuniscono finche' la frase non e' finita."""
    righe, fuori = [r.strip() for r in t.split("\n")], []
    larga = sorted((len(r) for r in righe if r), reverse=True)
    piena = larga[len(larga) // 4] * .8 if larga else 0
    for i, r in enumerate(righe):
        if not r:
            continue
        prima = righe[i - 1] if i else ""
        if fuori and prima and len(prima) >= piena and not re.search(r"[.:;!?]\Z", prima) and not re.match(r"[-•*·]|\d+[.)]\s", r):
            fuori[-1] = fuori[-1][:-1] + r if re.search(r"[a-zà-ù]-\Z", fuori[-1]) and r[:1].islower() else f"{fuori[-1]} {r}"
        else:
            fuori.append(r)
    return fuori


def immagini(file: list, _a: dict) -> tuple[list, str]:
    F = _mod()
    F._solo_pdf(file, "prendere le immagini")
    fuori, viste = [], set()
    for nome, _t, dati in file:
        for i, p in enumerate(F._letto(dati, nome).pages, 1):
            for im in p.images:
                if len(im.data) < 1500 or (chi := hash(im.data)) in viste:   # righe, puntini, lo stesso logo su ogni pagina
                    continue
                viste.add(chi)
                fine = im.name.rsplit(".", 1)[-1].lower()
                if fine not in ("jpg", "jpeg", "png", "webp"):
                    fuori.append(F._salvata(F._foto(im.data, im.name), f"{F._nome(nome)} pagina {i} immagine {len(fuori) + 1}", "png"))
                else:
                    fuori.append((f"{F._nome(nome)} pagina {i} immagine {len(fuori) + 1}.{fine}", F._FORMATI[fine][1], im.data))
                if len(fuori) >= 200:
                    break
    if not fuori:
        raise F.Errore("dentro non ci sono immagini da tirare fuori.")
    return fuori, f"Ho trovato {len(fuori)} {'immagine' if len(fuori) == 1 else 'immagini'}."


def com_e(file: list, _a: dict) -> tuple[list, str]:
    F, detto = _mod(), []
    for nome, tipo, dati in file:
        if tipo == "application/pdf":
            p = F._letto(dati, nome).pages
            larga, alta = sorted((round(float(p[0].mediabox.width) / 72 * 2.54, 1), round(float(p[0].mediabox.height) / 72 * 2.54, 1))) if p else (0, 0)
            detto.append(f"«{nome}» ha **{_conta(len(p))}** e pesa {F._mb(len(dati))}" + (", formato A4." if abs(larga - 21) < .3 and abs(alta - 29.7) < .3 else f", fogli di {larga} × {alta} cm.".replace(".", ",", 2) if p else "."))
        elif F._e_foto(tipo):
            from PIL import Image
            with Image.open(io.BytesIO(dati)) as im:
                l, h = im.size
                if (im.getexif() or {}).get(274) in (5, 6, 7, 8):
                    l, h = h, l
                detto.append(f"«{nome}» è **{l} × {h} pixel** ({l * h / 1e6:.1f} megapixel), {(im.format or '').upper().replace('JPEG', 'JPG')}, {F._mb(len(dati))}, così come è arrivata qui. ".replace(".", ",", 1)
                             + f"Si stampa bene fino a circa {round(l / 254 * 2.54)} × {round(h / 254 * 2.54)} cm.")
        else:
            detto.append(f"«{nome}» pesa {F._mb(len(dati))}.")
    return [], "\n".join(detto)


# ------------------------------------------------------------------------------------------------ foto
def _ogni_foto(file, suffisso: str, lavoro, lato: int = 4000, png: bool = False) -> tuple[list, str]:
    F = _mod()
    F._solo_foto(file)
    fuori = []
    for nome, tipo, dati in file:
        trasparente = tipo == "image/png"
        im = lavoro(F._foto(dati, nome, lato, trasparente))
        fuori.append(F._salvata(im, f"{F._nome(nome)} {suffisso}", "png" if png or trasparente else "jpg", 93))
    return fuori, ", ".join(f"«{n}»" for n, _t, _d in file)


def _sui_colori(im, lavoro):
    """Ritocca i colori e lascia stare la trasparenza."""
    if im.mode != "RGBA":
        return lavoro(im.convert("RGB"))
    nuova = lavoro(im.convert("RGB"))
    nuova.putalpha(im.getchannel("A"))
    return nuova


def specchia(file: list, _a: dict) -> tuple[list, str]:
    from PIL import ImageOps
    fuori, nomi = _ogni_foto(file, "specchiata", ImageOps.mirror)
    return fuori, f"Specchiata, la destra è diventata la sinistra: {nomi}."


_LUCE = {"chiara": ("Brightness", 1.25, "Più chiara"), "scura": ("Brightness", .78, "Più scura"), "contrasto": ("Contrast", 1.25, "Con più contrasto"), "morbida": ("Contrast", .8, "Con meno contrasto"),
         "colori": ("Color", 1.35, "Coi colori più accesi"), "spenta": ("Color", .65, "Coi colori più spenti"), "nitida": ("Sharpness", 2.2, "Più nitida")}


def luce(file: list, a: dict) -> tuple[list, str]:
    from PIL import ImageEnhance
    F = _mod()
    if a.get("come") not in _LUCE:
        raise F.Errore("«come»: una fra " + ", ".join(_LUCE) + ".")
    che, quanto, detto = _LUCE[a["come"]]
    molto = a.get("quanto")
    quanto = 1 + (quanto - 1) * (1.8 if molto == "molto" else .5 if molto == "poco" else 1)
    fuori, nomi = _ogni_foto(file, detto.lower().replace("coi ", "").replace("con ", ""), lambda im: _sui_colori(im, lambda x: getattr(ImageEnhance, che)(x).enhance(quanto)))
    return fuori, f"{detto}: {nomi}. Se ne vuoi di più o di meno dimmelo."


def seppia(file: list, _a: dict) -> tuple[list, str]:
    from PIL import ImageOps
    fuori, nomi = _ogni_foto(file, "seppia", lambda im: _sui_colori(im, lambda x: ImageOps.colorize(x.convert("L"), "#1e1308", "#fff3dc", mid="#a07c52")))
    return fuori, f"Color seppia, come una foto antica: {nomi}."


def misura(file: list, a: dict) -> tuple[list, str]:
    """largo, alto: pixel (uno dei due basta). per_cento: 50 = la meta'. La foto non si deforma."""
    F, detto = _mod(), []
    largo, alto, scala = int(a.get("largo") or 0), int(a.get("alto") or 0), float(a.get("per_cento") or 0) / 100

    def lavoro(im):
        from PIL import Image
        q = scala or min([x / y for x, y in ((largo, im.width), (alto, im.height)) if x] or [0])
        w, h = max(1, round(im.width * q)), max(1, round(im.height * q))
        if not q or max(w, h) > 6000 or w * h > 24_000_000:
            raise F.Errore("quella misura non si può fare: al massimo 6000 pixel per lato.")
        detto.append(f"{w} × {h} pixel")
        detto.append("ingrandita" if q > 1.01 else "")
        return im.resize((w, h), Image.Resampling.LANCZOS)
    fuori, nomi = _ogni_foto(file, "ridimensionata", lavoro, 6000)
    return fuori, f"{nomi}: adesso {'è' if len(file) == 1 else 'sono'} {', '.join(dict.fromkeys(detto[::2]))}." + (
        " Ingrandendo i dettagli che non c'erano non compaiono: è solo più grande." if any(detto[1::2]) else "") + (
        " Non l'ho deformata per farla entrare." if largo and alto and not any(f"{largo} × {alto}" in d for d in detto[::2]) else "")


_COLORI = {"bianco": "#ffffff", "nero": "#111111", "rosso": "#d22f27", "blu": "#1f4fbf", "azzurro": "#4aa3df", "verde": "#2f8f4e", "giallo": "#f2c230", "grigio": "#8a8f98", "oro": "#c9a24b", "rosa": "#ec8fb0", "arancione": "#ee7d2b", "viola": "#7a4fb5"}


def bordo(file: list, a: dict) -> tuple[list, str]:
    from PIL import ImageOps
    colore = str(a.get("colore") or "bianco").lower()
    fuori, nomi = _ogni_foto(file, f"bordo {colore}", lambda im: ImageOps.expand(im.convert("RGB"), max(8, round(max(im.size) * .035)), _COLORI.get(colore, "#ffffff")))
    return fuori, f"Col bordo {colore if colore in _COLORI else 'bianco'}: {nomi}."


def angoli(file: list, a: dict) -> tuple[list, str]:
    from PIL import Image, ImageChops, ImageDraw, ImageOps
    tonda = bool(a.get("tonda"))

    def lavoro(im):
        im = im.convert("RGBA")
        if tonda:
            im = ImageOps.fit(im, (min(im.size),) * 2, centering=(.5, .4 if im.height > im.width else .5))
        grande = Image.new("L", (im.width * 2, im.height * 2), 0)
        q = min(grande.size)
        ImageDraw.Draw(grande).rounded_rectangle((0, 0, grande.width - 1, grande.height - 1), q // 2 if tonda else round(q * .09), fill=255)
        im.putalpha(ImageChops.multiply(im.getchannel("A"), grande.resize(im.size)))
        return im
    fuori, nomi = _ogni_foto(file, "tonda" if tonda else "angoli tondi", lavoro, 3000, True)
    return fuori, f"{'Tonda' if tonda else 'Con gli angoli arrotondati'}, in PNG col fondo trasparente: {nomi}."


def _scritta_foto(file: list, a: dict, testo: str) -> tuple[list, str]:
    from PIL import ImageDraw

    from .da_stampare import _a_capo, _font, _leggibile
    F, dove = _mod(), str(a.get("dove") or "basso")
    dove = dove if dove in ("alto", "basso", "centro") else "basso"
    if not (pulito := _leggibile(testo)):
        raise F.Errore("Quella scritta ha caratteri che non so mettere sulla foto: prova con le lettere normali.")

    def lavoro(im):
        d = ImageDraw.Draw(im)
        alto = max(14, round(min(im.size) * (.13 if len(pulito) < 16 else .085)))
        while True:
            f = _font(alto, 800)
            righe = _a_capo(d, pulito, f, im.width * .9)
            if len(righe) * alto * 1.2 <= im.height * .5 or alto <= 14:
                break
            alto = round(alto * .85)
        tutto = len(righe) * alto * 1.2
        y = im.height * .05 if dove == "alto" else (im.height - tutto) / 2 if dove == "centro" else im.height * .95 - tutto
        for r in righe:
            d.text(((im.width - d.textlength(r, font=f)) / 2, y), r, font=f, fill="white", stroke_width=max(2, alto // 14), stroke_fill="#111111")
            y += alto * 1.2
        return im
    fuori, nomi = _ogni_foto(file, "con scritta", lavoro)
    return fuori, f"Ho scritto «{pulito}» {'al centro' if dove == 'centro' else 'in ' + dove}: {nomi}."


def gif(file: list, a: dict) -> tuple[list, str]:
    from PIL import Image, ImageOps
    F = _mod()
    F._solo_foto(file)
    if not 2 <= len(file) <= 20:
        raise F.Errore("Per una GIF servono da 2 a 20 foto.")
    prima = F._foto(file[0][2], file[0][0], 640)
    tempo = max(.1, min(5, float(a.get("secondi") or 1)))
    scene = [ImageOps.pad(F._foto(d, n, 640), prima.size, color="white").quantize(128, method=Image.Quantize.MEDIANCUT) for n, _t, d in file]
    b = io.BytesIO()
    scene[0].save(b, "GIF", save_all=True, append_images=scene[1:], duration=round(tempo * 1000), loop=0, disposal=2)
    return [(f"{F._nome(a.get('nome') or 'Animazione')}.gif", "image/gif", b.getvalue())], f"Una GIF con {len(file)} foto, {str(round(tempo, 1)).replace('.0', '').replace('.', ',')} {'secondo' if tempo == 1 else 'secondi'} l'una, che ricomincia da sola."


def affianca(file: list, a: dict) -> tuple[list, str]:
    from PIL import Image
    F = _mod()
    F._solo_foto(file)
    if not 2 <= len(file) <= 8:
        raise F.Errore("Per affiancarle servono da 2 a 8 foto.")
    giu, foto = bool(a.get("sotto")), [F._foto(d, n, 1600) for n, _t, d in file]
    q = min(im.width if giu else im.height for im in foto)
    foto = [im.resize((q, round(im.height * q / im.width)) if giu else (round(im.width * q / im.height), q)) for im in foto]
    spazio = 12
    larga = q if giu else sum(im.width for im in foto) + spazio * (len(foto) - 1)
    alta = sum(im.height for im in foto) + spazio * (len(foto) - 1) if giu else q
    foglio, qui = Image.new("RGB", (larga, alta), "white"), 0
    for im in foto:
        foglio.paste(im, (0, qui) if giu else (qui, 0))
        qui += (im.height if giu else im.width) + spazio
    foglio.thumbnail((6000, 6000))
    return [F._salvata(foglio, "Una sotto l'altra" if giu else "Una accanto all'altra", "jpg", 92)], f"{len(file)} foto {'una sotto l’altra' if giu else 'una accanto all’altra'}, intere e non tagliate.".replace("’", "'")


def fototessere(file: list, a: dict) -> tuple[list, str]:
    """Su una stampa 10 x 15 cm, 35 x 45 mm l'una, a 300 punti per pollice: in negozio costa come una foto."""
    from PIL import Image, ImageDraw, ImageOps
    F = _mod()
    F._solo_foto(file)
    quante = max(1, min(8, int(a.get("quanti") or 8)))
    larga, alta, fuori = 413, 531, []
    for nome, _t, dati in file:
        una = ImageOps.fit(F._foto(dati, nome, 2600), (larga, alta), centering=(.5, .35))
        foglio = Image.new("RGB", (1772, 1181), "white")
        d = ImageDraw.Draw(foglio)
        for k in range(quante):
            x, y = 42 + (k % 4) * (larga + 12), 46 + (k // 4) * (alta + 27)
            foglio.paste(una, (x, y))
            d.rectangle((x - 1, y - 1, x + larga, y + alta), outline="#c8ccd2")
        b = io.BytesIO()
        foglio.save(b, "JPEG", quality=95, dpi=(300, 300))
        fuori.append((f"{F._nome(nome)} fototessere.jpg", "image/jpeg", b.getvalue()))
    return fuori, (f"{quante} fototessere da 35 × 45 mm su una stampa 10 × 15: falla stampare «10 × 15, senza adattare» e taglia sulle righe. Per un documento il viso deve occupare quasi tutta l'altezza, "
                   "di fronte, su fondo chiaro: se qui è piccolo o storto rifai la foto più da vicino.")


def senza_dati(file: list, _a: dict) -> tuple[list, str]:
    """La foto si riscrive dai soli punti: posizione, telefono, data e ora non passano."""
    fuori, nomi = _ogni_foto(file, "senza dati", lambda im: im, 6000)
    return fuori, f"Dentro non c'è più niente oltre alla foto, né posizione, né telefono, né data: {nomi}."


FA = {"numera": numera, "scritta": scritta, "password": password, "senza_password": senza_password, "inverti": inverti, "sposta": sposta, "doppia": doppia, "a_meta": a_meta, "due_per_foglio": due_per_foglio,
      "senza_bianche": senza_bianche, "testo": testo, "immagini": immagini, "com_e": com_e, "specchia": specchia, "luce": luce, "seppia": seppia, "misura": misura, "bordo": bordo, "angoli": angoli, "gif": gif,
      "affianca": affianca, "fototessere": fototessere, "senza_dati": senza_dati}


# ------------------------------------------------------------------------------------------------ capire la richiesta
_N = {"due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "otto": 8, "dieci": 10}
_Q = r"(\d{1,4}|ultima|penultima|prima|seconda|terza|quarta|quinta)"
_ORDINE = {"prima": "1", "seconda": "2", "terza": "3", "quarta": "4", "quinta": "5"}
_MET = r"(?:metti\w*|aggiungi\w*|inserisci\w*|scrivi\w*|stampa\w*|voglio|vorrei|con)"


def _num(x) -> int:
    return int(x) if str(x).isdigit() else _N.get(str(x), 0)


def _resta(t: str, m: re.Match) -> list[str]:
    """Le parole che la regola non ha spiegato: se ce n'e' anche una sola, la richiesta la capisce l'AI."""
    return [p for p in re.findall(r"[a-z0-9]+", t[:m.start()] + " " + t[m.end():]) if p not in _RIEMPITIVO]


_PDF: tuple = (
    (r"\b(?:numer(?:a|are|ami)(?:l[oe]|mel[oe])?(?: l[ea] pagin[ae])?|(?:numeri|numero) (?:di |alle |delle |sulle |in ogni |su ogni )?pagin[ae])\b(?: in basso| in fondo| al centro)*(?P<tot> (?:1|uno) di \w+| col totale)?",
     lambda m: {"azione": "numera", **({"totale": True} if m["tot"] else {})}),
    (r"\b(?:inverti\w*|capovolgi|rovescia|metti al contrario|al contrario)\b(?: l ordine)?(?: d?elle)?(?: l?e)?(?: pagine)?(?: al contrario)?", lambda m: {"azione": "inverti"}),
    (rf"\b(?:metti|sposta|porta)\b (?:l |la )?(?:pagina )?{_Q}(?: pagina)? (?:come |al |all |alla |in |per |a )?(?:(inizio|principio|prima|fine|fondo|ultima|ultimo posto)|(?:posto |pagina |posizione )?(\d{{1,4}}))(?: pagina)?\b",
     lambda m: {"azione": "sposta", "pagine": _ORDINE.get(m[1], m[1]), "dove": m[3] or ("inizio" if m[2] in ("inizio", "principio", "prima") else "fine")}),
    (rf"\b(?:duplica|raddoppia|ripeti|copia)\w* (?:l |la )?(?:pagina )?{_Q}(?: pagina)?\b(?: due volte)?", lambda m: {"azione": "doppia", "pagine": _ORDINE.get(m[1], m[1])}),
    (r"\b(?:2|due) pagine (?:per|in un|su un|in ogni|a|su ogni) (?:solo )?foglio\b(?: a4)?", lambda m: {"azione": "due_per_foglio"}),
    (r"\b(?:togli|elimina|cancella|leva|rimuovi)\w* (?:tutte )?(?:le )?pagine (?:bianche|vuote)\b(?: o (?:bianche|vuote))?", lambda m: {"azione": "senza_bianche"}),
    (r"\b(?:dividi\w*|spezza\w*|separa\w*|taglia\w*) (?:il |questo )?(?:pdf |file )?(?:in |a )(?:(due|tre|quattro|cinque|sei|[2-9])(?: (?:parti|file|pezzi|pdf))?(?: ugual[ie])?|meta)\b", lambda m: {"azione": "a_meta", "quanti": _num(m[1]) or 2}),
    (r"\b(?:(?:trasform|convert|mett|cambi|pass|fa|salva|diventa|esporta|porta)\w* )?(?:in |come |un )(?:formato |file |documento )*(?:word|docx?)\b(?: (?:modificabile|da modificare|editabile))?", lambda m: {"azione": "testo", "formato": "word"}),
    (r"\b(?:estra\w+|tira\w* fuori|prendi\w*|copia\w*|dammi|ricava\w*) (?:tutto )?(?:il |solo il )?testo\b(?: (?:dal|del|di questo) pdf)?", lambda m: {"azione": "testo"}),
    (r"\b(?:estra\w+|tira\w* fuori|prendi\w*|dammi|salva\w*|scarica\w*) (?:tutte )?(?:le |solo le )?(?:immagini|foto|figure)\b(?: (?:dal|del|nel|di questo|che ci sono nel|dentro il|contenute nel) pdf)?", lambda m: {"azione": "immagini"}),
    (rf"\b(?:gira|ruota|raddrizza)\w* (?:solo )?(?:l |la )?(?:pagina )?{_Q}(?: pagina)?\b(?: di (90|180|270)(?: gradi)?)?(?: (?:a|verso|in senso) (destra|sinistra|orario|antiorario))?(sottosopra)?",
     lambda m: {"azione": "gira", "pagine": _ORDINE.get(m[1], m[1]), "gradi": (lambda g: (360 - g) % 360 if m[3] in ("sinistra", "antiorario") else g)(int(m[2] or (180 if m[4] else 90))), "verso": bool(m[2] or m[3] or m[4])}),
    (r"\bquant[ei] pagin[ae] (?:ha|ci sono|sono|contiene|e lungo)\b|\bquante pagine\b|\bquanto (?:pesa|e pesante)\b", lambda m: {"azione": "com_e"}),
)
_FOTO: tuple = (
    (r"\b(?:specchia\w*|rifletti\w*|(?:gira|capovolgi|ribalta)\w* (?:in )?(?:orizzontale|orizzontalmente|a specchio|come allo specchio)|effetto specchio|ribalta\w*)\b(?: in orizzontale| orizzontalmente)?", lambda m: {"azione": "specchia"}),
    (r"\bcapovolgi\w*\b|\b(?:mettila|girala|ruotala) (?:sottosopra|a testa in giu)\b", lambda m: {"azione": "gira", "gradi": 180, "verso": True}),
    (r"\b(?:(?P<poco>un po|leggermente|poco) |(?P<molto>molto|tanto|parecchio) )?(?:schiari\w+|piu (?:chiara|luminosa|chiare|luminose)|piu luce|piu luminosita|aumenta\w* (?:la )?luminosita|illumina\w*)\b", lambda m: {"azione": "luce", "come": "chiara"}),
    (r"\b(?:(?P<poco>un po|leggermente|poco) |(?P<molto>molto|tanto|parecchio) )?(?:scuri\w+|piu scur[ae]|meno luce|meno luminos[ae]|(?:diminuisci|abbassa|riduci)\w* (?:la )?luminosita)\b", lambda m: {"azione": "luce", "come": "scura"}),
    (r"\b(?:piu contrast\w+|aumenta\w* (?:il )?contrasto|contrasta\w*)\b", lambda m: {"azione": "luce", "come": "contrasto"}),
    (r"\b(?:meno contrast\w+|(?:diminuisci|abbassa|riduci)\w* (?:il )?contrasto)\b", lambda m: {"azione": "luce", "come": "morbida"}),
    (r"\b(?:colori piu (?:accesi|vivaci|forti|intensi|vivi)|piu (?:colorat|satur|vivac)\w+|aumenta\w* (?:la saturazione|i colori)|piu (?:colore|colori|saturazione))\b", lambda m: {"azione": "luce", "come": "colori"}),
    (r"\b(?:colori (?:piu|meno) (?:spenti|tenui|accesi)|meno (?:colorat|satur)\w+|(?:diminuisci|abbassa|riduci)\w* (?:la saturazione|i colori))\b", lambda m: {"azione": "luce", "come": "spenta"}),
    (r"\b(?:piu nitid\w+|aumenta\w* (?:la )?nitidezza)\b", lambda m: {"azione": "luce", "come": "nitida"}),
    (r"\b(?:color |effetto |in |tono )?seppia\b", lambda m: {"azione": "seppia"}),
    (rf"\b(?:{_MET} )?(?:un |il )?bordo(?: (?:di )?(?:colore )?({'|'.join(_COLORI)}))?\b(?: intorno| attorno)?", lambda m: {"azione": "bordo", "colore": m[1] or "bianco"}),
    (r"\b(?:arrotonda\w* (?:gli )?(?:angoli|spigoli|bordi)|(?:angoli|spigoli|bordi) (?:arrotondati|tondi|rotondi))\b", lambda m: {"azione": "angoli"}),
    (r"\b(?:tonda|rotonda|circolare|a cerchio|in (?:un )?cerchio|ritaglia\w* (?:a|in) (?:un )?(?:cerchio|tondo))\b", lambda m: {"azione": "angoli", "tonda": True}),
    (r"\b(?:(1|2|3|4|5|6|7|8|due|quattro|sei|otto) )?fototesser[ae]\b(?: (?:su|in) (?:un |una )?(?:solo |sola )?(?:foglio|pagina|stampa|foto))?(?: (?:10 ?x ?15|da stampare|per la stampa))*", lambda m: {"azione": "fototessere", "quanti": _num(m[1]) or 8} if m[1] or " su " in m[0] or "stamp" in m[0] or m[0].endswith("tessere") else None),
    (r"\b(?:togli|elimina|cancella|rimuovi|leva|senza)\w* (?:i |tutti i |la )?(?:dati (?:di posizione|della posizione|nascosti|gps|exif|personali)|metadati|exif|posizione|gps|geolocalizzazione)\b", lambda m: {"azione": "senza_dati"}),
    (r"\b(?:(?:port|mett|ridimension|ridu|fa|ingrand|rimpicciol)\w* )?(?:a |in |di |da )?(?:(\d{2,4}) ?(?:x|×|per) ?(\d{2,4})(?: ?(?:px|pixel))?|(\d{2,4}) ?(?:px|pixel)(?: (?:di )?(larg\w+|alt\w+|lato lungo))?)\b",
     lambda m: {"azione": "misura", "largo": int(m[1]), "alto": int(m[2])} if m[1] else {"azione": "misura", "alto" if (m[4] or "").startswith("alt") else "largo": int(m[3])}),
    (r"\bingrandi\w* (?:del |al |di )?(doppio|triplo|(\d) volte)\b|\b(?:il )?(doppio|triplo) piu grande\b", lambda m: {"azione": "misura", "per_cento": 100 * (int(m[2]) if m[2] else 3 if "triplo" in m[0] else 2)}),
    (r"\b(?:rimpicciolisci|riduci|ridimensiona|porta|ingrandisci)\w* (?:al |a |di )?(?:(\d{1,3}) ?(?:%|per ?cento)|(?:la )?meta)", lambda m: {"azione": "misura", "per_cento": int(m[1]) if m[1] else 50} if " di " not in m[0] else None),
    (r"\b(?:dimmi )?(?:quanto e grande|quant e grande|che (?:misura|misure|dimensioni|formato|risoluzione) (?:ha|e)|quanti pixel(?: ha| e)?|quanto pesa|le dimensioni|la risoluzione)\b", lambda m: {"azione": "com_e"}),
)
_TANTE: tuple = (
    (r"\b(?:una |un )?gif\b(?: animata)?(?: (?:con|da) queste(?: foto)?)?(?: (?:di|da|con) (\d)(?: secondi| secondo)?(?: l una| ciascuna)?)?", lambda m: {"azione": "gif", **({"secondi": int(m[1])} if m[1] else {})}),
    (r"\b(?:affianca\w*|(?:una|l una) (?:accanto|vicino|di fianco|a fianco) (?:all|a l|al|alla|dell)? ?altra|fianco a fianco|di fianco|prima e dopo)\b", lambda m: {"azione": "affianca"}),
    (r"\b(?:una|l una) sotto (?:all|a l|l)? ?altra\b|\bin colonna\b|\bin verticale\b", lambda m: {"azione": "affianca", "sotto": True}),
)
_FILIGRANA = re.compile(r"(?i)(?:^|\b(?:metti\w*|aggiungi\w*|scrivi\w*|inserisci\w*|stampa\w*|voglio|vorrei|puoi|per favore)\s{1,2}|^con\s)(?:sopra\s|su ogni pagina\s|in ogni pagina\s)?(?:(?:la |una |come |in )?(?:filigrana|scritta|timbro|dicitura|testo)|scrivi(?:ci|mi)?(?: sopra)?)\b\s{0,2}:?\s{0,2}(?:con (?:scritto|su scritto)\s)?[«\"“']?(.{1,80}?)[»\"”']?"
                        r"(?:\s(?:in|al|di|su|sulla|sul|a)\s(alto|basso|fondo|centro|traverso|cima|ogni pagina|tutte le pagine|foto|pdf))?(?:,? (?:per favore|grazie))?[.!]?$")
_PAROLA_CHIAVE = re.compile(r"(?i)\bpassword\b(?:\s(?:è|e'|e|di|del pdf))?\s{0,2}[:=]?\s{0,2}[«\"“']?([^\s«»\"“”]{1,127})[»\"”']?[.!]?$")


def chiesto(testo: str, t: str, foto: list[bool], fini: list[str]) -> dict | None:
    """testo: com'e' scritto. t: minuscolo, senza accenti ne' segni (file_allegati.chiesto). Gli argomenti di `lavora`, None se non e' tutto chiaro."""
    pdf, solo_foto = all(f == "pdf" for f in fini), all(foto)
    if not (pdf or solo_foto) or len(t) > 130 or re.search(r"\b(?:come (?:si|faccio|posso|fare)|perche|traduc\w+|riassum\w+|spieg\w+|non)\b", t):
        return None
    if pdf and re.search(r"\bpassword\b", t):
        chiave = _PAROLA_CHIAVE.search(" ".join(testo.split()))
        chiave = chiave[1] if chiave and chiave[1].lower() not in ("a", "al", "dal", "da", "per", "sul", "password", "questo", "pdf", "sicura") else ""
        via = re.search(r"\b(?:togli|leva|elimina|rimuovi|sblocca|senza)\w*\b", t)
        if via:
            return {"azione": "senza_password", "password": chiave}
        return {"azione": "password", "password": chiave} if re.search(r"\b(?:metti|aggiungi|proteggi|blocca|imposta|inserisci|con)\w*\b", t) else None
    if pdf and re.search(r"\b(?:sblocca\w*|togli\w* (?:la )?protezione)\b", t):
        return {"azione": "senza_password", "password": ""}
    for regola, cosa in (*((_TANTE + _FOTO) if solo_foto and len(fini) > 1 else _FOTO if solo_foto else ()), *(_PDF if pdf else ())):
        if (m := re.search(regola, t)) and not _resta(t, m) and (a := cosa(m)):
            if a["azione"] == "luce" and (m.groupdict().get("poco") or m.groupdict().get("molto")):
                a["quanto"] = "poco" if m["poco"] else "molto"
            return a
    if re.search(r"\b(?:filigrana|scritta|timbro|dicitura|scrivici|scrivi sopra)\b", t) and (m := _FILIGRANA.search(" ".join(testo.split()))) and not re.search(r"(?i)\b(?:togli|cancella|elimina|leggi|che|cosa|quale|font|carattere|colore|rosso|rossa)\b", t):
        scritto = m[1].strip(" «»\"“”'")
        dove = {"cima": "alto", "fondo": "basso"}.get((m[2] or "").lower(), (m[2] or "").lower())
        if scritto and len(scritto.split()) <= 12:
            return {"azione": "scritta", "testo": scritto, **({"dove": dove} if dove in ("alto", "basso", "centro", "traverso") else {})}
    return None
