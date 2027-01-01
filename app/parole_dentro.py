"""In quale documento c'e' scritto? Le parole si cercano DENTRO i file dell'utente, sul suo PC (24/12/2026).

Provando Jack con un'AI vera: «in uno dei miei documenti c'è scritto fino a quando è in garanzia la caldaia: trovalo». Per nome non si trovava niente, e Jack apriva una cartella alla
volta, una domanda all'AI per ogni cartella. Qui i documenti li guarda il computer, tutti in una volta, e a Jack arriva gia' la riga giusta:
- testi, Word, Excel, PowerPoint, LibreOffice, RTF e PDF li legge da solo, i piu' recenti per primi, finche' c'e' tempo;
- quelli che non ha fatto in tempo a leggere li chiede all'indice che Windows e il Mac tengono gia' pronto.
Niente si scarica da OneDrive per guardarci dentro, e niente esce dal computer: a Jack va solo la riga con quelle parole.

Gira sul PC, dentro file_pc.cerca, su Windows, Mac e Linux."""
from __future__ import annotations

import html
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import zipfile
import zlib
from pathlib import Path

from .programmi import piatto

WINDOWS, SU_MAC = os.name == "nt", sys.platform == "darwin"
TESTI = ("txt", "md", "csv", "tsv", "log", "json", "xml", "html", "htm", "srt", "ics", "vcf", "rtf", "tex", "ini", "yaml", "yml")
UFFICIO = ("docx", "docm", "xlsx", "xlsm", "pptx", "pptm", "odt", "ods", "odp")
LEGGIBILI = frozenset((*TESTI, *UFFICIO, "pdf"))
MASSIMO_TESTO, MASSIMO_UFFICIO, MASSIMO_PDF = 2 * 1024 ** 2, 25 * 1024 ** 2, 12 * 1024 ** 2
TEMPO = 5.0            # secondi in tutto
TEMPO_INDICE = 2.5     # quanto si aspetta l'indice del sistema
RIGA = 240             # caratteri della riga che si fa vedere
_LONTANO = 0x1000 | 0x400000   # OFFLINE, RECALL_ON_DATA_ACCESS: sta solo su OneDrive, e aprirlo lo scaricherebbe


# ------------------------------------------------------------------ che cosa c'e' scritto in un file

def _dai_byte(b: bytes) -> str:
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return b.decode("utf-16", "replace")
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        return b.decode("utf-8-sig", "ignore") if exc.start > len(b) - 4 else b.decode("cp1252", "replace")


def _senza_segni(x: str) -> str:
    return html.unescape(re.sub(r"<[^<>]*>", "", x))


def _senza_codice(t: str) -> str:
    """Una pagina senza i suoi <script> e <style>. Uno mai chiuso si porta via il resto, come fanno i browser."""
    basso, fuori, da = t.lower(), [], 0
    if len(basso) != len(t):   # certe lettere turche minuscole sono piu' lunghe
        basso = t
    for m in re.finditer(r"(?i)<(script|style)\b", t):
        if m.start() < da:
            continue
        fuori.append(t[da:m.start()])
        fine = basso.find(f"</{m[1].lower()}", m.end())
        if fine < 0:
            return "".join(fuori)
        da = fine + len(m[1]) + 3
    return "".join([*fuori, t[da:]])


def _rtf(t: str) -> str:
    t = re.sub(r"\{\\(?:\*|fonttbl|colortbl|stylesheet|info|pict)(?:[^{}]|\{[^{}]*\})*\}", "", t)
    t = re.sub(r"\\'([0-9a-fA-F]{2})", lambda m: bytes.fromhex(m[1]).decode("cp1252", "replace"), t)
    t = re.sub(r"\\u(-?\d{1,5}) ?\??", lambda m: chr(int(m[1]) % 65536), t)
    t = re.sub(r"\\(?:par|line|row|pard)\b ?", "\n", t)
    return re.sub(r"\\[a-zA-Z]{1,32}-?\d{0,10} ?|[{}]", "", t)


def _righe_xml(x: str, fine: str, cella: str = "") -> str:
    """Il testo di un XML: una riga per ogni «fine» (paragrafo o riga della tabella), con « | » fra una cella e l'altra."""
    if cella:
        x = re.sub(cella, " | ", x)
    return _senza_segni(re.sub(fine, "\n", x))


def _pezzi(x: str, nome: str) -> list[tuple[str, str]]:
    """Ogni <nome …>…</nome>: (quello che c'e' nel segno, quello che c'e' dentro). Una passata sola: con «.*?» un foglio di 11 KB con 4.000 righe vuote teneva fermo tutto Jack per
    venti secondi (24/12/2026)."""
    fuori = []
    for pezzo in x.split(f"</{nome}>")[:-1]:
        if (i := pezzo.rfind(f"<{nome}")) >= 0 and (j := pezzo.find(">", i)) >= 0:
            fuori.append((pezzo[i + len(nome) + 1:j], pezzo[j + 1:]))
    return fuori


def _foglio(z: zipfile.ZipFile, n: str) -> str:
    """L'XML senza le caselle e le righe vuote («<c r="A2" s="3"/>»: una colorata e basta si mangiava quella dopo) e senza i prefissi di certi gestionali («<x:row>»)."""
    x = re.sub(r"<(/?)[A-Za-z]\w{0,9}:", r"<\1", z.read(n).decode("utf-8", "replace"))
    return re.sub(r"<(?:c|row|si|v|t)\b[^<>]*/>", "", x)


def _excel(z: zipfile.ZipFile, nomi: list[str]) -> str:
    comuni = [_senza_segni(d) for _s, d in _pezzi(_foglio(z, "xl/sharedStrings.xml"), "si")] if "xl/sharedStrings.xml" in nomi else []
    fuori = []
    for n in [n for n in nomi if re.fullmatch(r"xl/worksheets/[^/]+\.xml", n)][:12]:
        for _segno, riga in _pezzi(_foglio(z, n), "row"):
            celle = []
            for segno, dentro in _pezzi(riga, "c"):
                v = re.search(r"<v\b[^<>]*>([^<]*)</v>", dentro)
                if 't="s"' in segno and v and v[1].isdigit() and int(v[1]) < len(comuni):
                    celle.append(comuni[int(v[1])])
                else:
                    celle.append(html.unescape(v[1]) if v else _senza_segni(dentro))
            fuori.append(" | ".join(x for x in celle if x.strip()))
    return "\n".join(fuori)


def _ufficio(p: Path, tipo: str) -> str:
    with zipfile.ZipFile(p) as z:
        nomi = [i.filename for i in z.infolist() if i.file_size < 40 * 1024 ** 2]
        leggi = lambda voluti: "\n".join(z.read(n).decode("utf-8", "replace") for n in nomi if re.fullmatch(voluti, n))   # noqa: E731
        if tipo.startswith("doc"):
            return _righe_xml(re.sub(r"<w:tab/>", "\t", leggi(r"word/(?:document|header\d*|footer\d*|footnotes)\.xml")), r"</w:p>|<w:br\b[^>]*/>")
        if tipo.startswith("ppt"):
            return _righe_xml(leggi(r"ppt/(?:slides|notesSlides)/[^/]+\.xml"), r"</a:p>")
        if tipo.startswith("xls"):
            return _excel(z, nomi)
        return _righe_xml(leggi(r"content\.xml"), r"</table:table-row>" if tipo == "ods" else r"</text:(?:p|h)>", r"</table:table-cell>" if tipo == "ods" else "")


# ---- PDF: le parole di quelli scritti al computer (non delle scansioni), quanto basta per trovarle. Per leggerli bene c'e' «leggi», sul server.

_OGGETTO = re.compile(rb"(?<!\d)(\d{1,7})\s{1,2}\d{1,5}\s{1,2}obj\b")
_GETTONE = re.compile(rb"\((?:[^()\\]|\\.|\((?:[^()\\]|\\.){0,2000}\)){0,4000}\)|<[0-9A-Fa-f\s]{0,8000}>|/[^\s/<>\[\]()%]{1,120}|[-+]?\d{0,9}\.?\d{1,9}|[A-Za-z'\"*]{1,6}|[\[\]]", re.S)
_SEGNI = {b"n": b"\n", b"r": b"\n", b"t": b" ", b"b": b"", b"f": b"", b"\n": b"", b"\r": b""}


_SPOSTATO = "\x1f"   # fra due pezzi della stessa riga: forse uno spazio, forse no
_UNA_ALLA_VOLTA = re.compile(r"(?:[^\x1f\n]\x1f){3,}[^\x1f\n]?(?=[\x1f\n]|$)")


def _aperto(corpo: bytes) -> tuple[bytes, bytes]:
    """(la descrizione dell'oggetto, quello che c'e' dentro gia' decompresso). Le immagini no."""
    i = corpo.find(b"stream")
    if i < 0:
        return corpo, b""
    descritto, dati = corpo[:i], corpo[i + 6:]
    if re.search(rb"/(?:DCT|JPX|CCITTFax|JBIG2)Decode|/Subtype\s*/Image|/FontFile|/Length1\b", descritto):
        return descritto, b""
    dati = dati[2:] if dati[:2] == b"\r\n" else dati[1:]
    if b"FlateDecode" in descritto:
        try:
            dati = zlib.decompressobj().decompress(dati, 6 * 1024 ** 2)
        except zlib.error:
            return descritto, b""
    return descritto, dati


def _alfabeto(t: bytes) -> dict[bytes, str]:
    """La tabella «ToUnicode» di un carattere: quale lettera e' ogni codice."""
    lettera = lambda h: bytes.fromhex(h.decode()).decode("utf-16-be", "ignore")   # noqa: E731
    fuori: dict[bytes, str] = {}
    for blocco in re.findall(rb"beginbfchar(.*?)endbfchar", t, re.S):
        for a, u in re.findall(rb"<([0-9A-Fa-f]{2,8})>\s*<([0-9A-Fa-f]{4,64})>", blocco):
            fuori[bytes.fromhex(a.decode())] = lettera(u)
    for blocco in re.findall(rb"beginbfrange(.*?)endbfrange", t, re.S):
        for a, b, u, fila in re.findall(rb"<([0-9A-Fa-f]{2,8})>\s*<([0-9A-Fa-f]{2,8})>\s*(?:<([0-9A-Fa-f]{4,64})>|\[([^\]]*)\])", blocco):
            da, quanti = int(a, 16), min(int(b, 16) - int(a, 16) + 1, 4000)
            uni = [lettera(x) for x in re.findall(rb"<([0-9A-Fa-f]{4,64})>", fila)] if fila else []
            for n in range(max(0, quanti)):
                fuori[(da + n).to_bytes(len(a) // 2, "big")] = uni[n] if n < len(uni) else chr(int(u[-4:], 16) + n) if u and int(u[-4:], 16) + n < 0xD800 else ""
    return fuori


def _lettere(gettone: bytes, alfabeti: list[dict[bytes, str]]) -> str:
    if gettone[:1] == b"<":
        nudo = re.sub(rb"\s", b"", gettone[1:-1])
        grezzo = bytes.fromhex((nudo + b"0" * (len(nudo) % 2)).decode())
    else:
        grezzo = re.sub(rb"\\([0-7]{1,3}|.)", lambda m: bytes([int(m[1], 8) & 255]) if m[1][:1] in b"01234567" else _SEGNI.get(m[1], m[1]), gettone[1:-1], flags=re.S)
    for alfabeto in alfabeti:   # lo stesso nome («F1») in due pagine puo' essere un altro carattere: vale quello che ha tutte le sue lettere
        passo = len(next(iter(alfabeto)))
        pezzi = [grezzo[i:i + passo] for i in range(0, len(grezzo), passo)]
        if pezzi and all(x in alfabeto for x in pezzi):
            return "".join(alfabeto[x] for x in pezzi)
    return grezzo.decode("cp1252", "ignore").replace("\0", "")


def _pdf_da_solo(b: bytes, fine: float) -> str:
    oggetti, contenuti, inizi = {}, [], [(int(m[1]), m.end(), m.start()) for m in _OGGETTO.finditer(b)]
    if not inizi:
        return ""
    for (numero, da, _), prossimo in zip(inizi, [*[x[2] for x in inizi[1:]], len(b)], strict=True):
        if time.monotonic() > fine:
            return ""
        descritto, dentro = _aperto(b[da:prossimo])
        oggetti[numero] = (descritto, dentro)
        if re.search(rb"/Type\s*/ObjStm", descritto):   # dal PDF 1.5 gli oggetti piccoli stanno tutti insieme, compressi
            quanti, primo = re.search(rb"/N\s+(\d{1,6})", descritto), re.search(rb"/First\s+(\d{1,8})", descritto)
            if quanti and primo:
                testa = [int(x) for x in re.findall(rb"\d+", dentro[:int(primo[1])])][:2 * int(quanti[1])]
                posti = [*testa[1::2], len(dentro)]
                for k, n in enumerate(testa[::2]):
                    oggetti.setdefault(n, (dentro[int(primo[1]) + posti[k]:int(primo[1]) + posti[k + 1] if k + 2 < len(posti) else len(dentro)], b""))
        elif re.search(rb"T[jJ]\b", dentro) and b"BT" in dentro:
            contenuti.append(dentro)
    alfabeti = {n: _alfabeto(oggetti[int(m[1])][1]) for n, (d, _x) in oggetti.items() if (m := re.search(rb"/ToUnicode\s+(\d+)\s+\d+\s+R", d)) and int(m[1]) in oggetti}
    nomi: dict[bytes, list] = {}
    for d, _x in list(oggetti.values()):
        for m in re.finditer(rb"/Font\s*(?:<<([^<>]{0,8000})>>|(\d+)\s+\d+\s+R)", d):
            elenco = m[1] if m[1] is not None else oggetti.get(int(m[2]), (b"", b""))[0]
            for nome, n in re.findall(rb"(/[^\s/<>\[\]()%]{1,120})\s+(\d+)\s+\d+\s+R", elenco):
                if (alfabeto := alfabeti.get(int(n))) and alfabeto not in nomi.setdefault(nome, []):
                    nomi[nome].append(alfabeto)
    fuori: list[str] = []
    for c in contenuti:
        prima, carattere, riga, altezza = [], [], [], None
        for m in _GETTONE.finditer(c):
            g = m[0]
            if g[:1].isalpha() or g in (b"'", b'"', b"T*"):
                if g == b"Tf" and len(prima) >= 2:
                    carattere = nomi.get(prima[-2], [])
                elif g in (b"Tj", b"TJ", b"'", b'"'):
                    if g in (b"'", b'"'):
                        riga.append("\n")
                    for x in prima:
                        if x[:1] in b"(<":
                            riga.append(_lettere(x, carattere))
                        elif g == b"TJ" and x[:1] == b"-" and float(x) < -180:
                            riga.append(" ")
                elif g in (b"Td", b"TD", b"Tm") and len(prima) >= 2 and prima[-1][:1] not in b"(</[]":
                    ora = float(prima[-1])
                    riga.append("\n" if abs(ora - (altezza or 0.0) if g == b"Tm" else ora) > 0.5 else _SPOSTATO)
                    altezza = ora if g == b"Tm" else altezza
                elif g in (b"T*", b"ET"):
                    riga.append("\n")
                prima = []
            else:
                prima.append(g)
                if len(prima) > 6000:
                    prima = prima[-200:]
        fuori.append("".join(riga))
        if time.monotonic() > fine:
            break
    scritto = _UNA_ALLA_VOLTA.sub(lambda m: m[0].replace(_SPOSTATO, ""), "\n".join(fuori))   # i titoli grandi li scrivono una lettera alla volta
    return re.sub(r"\n[\n \t]*\n", "\n", scritto.replace(_SPOSTATO, " "))


def _pdf(p: Path, fine: float) -> str:
    try:
        if p.stat().st_size > MASSIMO_PDF:
            return ""
        if dove := not WINDOWS and shutil.which("pdftotext"):
            return subprocess.run([dove, "-q", "-l", "40", str(p), "-"], capture_output=True, timeout=max(0.3, min(3.0, fine - time.monotonic()))).stdout.decode("utf-8", "replace")
        return _pdf_da_solo(p.read_bytes(), min(fine, time.monotonic() + 1.5))
    except Exception:  # noqa: BLE001 - rovinato, protetto, o fatto in un modo che qui non si legge
        return ""


def testo(p: Path) -> str:
    """Le parole di quel file. "" = non si lasciano leggere da qui."""
    tipo = p.suffix.lower().lstrip(".")
    try:
        peso = p.stat().st_size
        if tipo in UFFICIO:
            return _ufficio(p, tipo) if peso <= MASSIMO_UFFICIO else ""
        if tipo not in TESTI:
            return ""
        with open(p, "rb") as f:
            t = _dai_byte(f.read(MASSIMO_TESTO))
        return _rtf(t) if tipo == "rtf" else _senza_segni(_senza_codice(t)) if tipo in ("html", "htm") else t
    except Exception:  # noqa: BLE001 - un file rovinato, o aperto da un programma che non lo lascia: si passa al prossimo
        return ""


# ------------------------------------------------------------------ l'indice del sistema

def _radice(w: str) -> str:
    return w[:-1] if len(w) > 4 else w   # «garanzie» per «garanzia»


def _indice_windows(basi: list[Path], parole: list[str], quanti: int) -> list[str]:
    import comtypes
    import comtypes.client
    comtypes.CoInitialize()
    try:
        dove = " OR ".join("SCOPE='file:{}'".format(str(b).replace("\\", "/").replace("'", "''")) for b in basi)
        cosa = " AND ".join(f"(CONTAINS(System.Search.Contents,'\"{_radice(w)}*\"') OR CONTAINS(System.FileName,'\"{_radice(w)}*\"'))" for w in parole)
        filo = comtypes.client.CreateObject("ADODB.Connection", dynamic=True)
        filo.Open("Provider=Search.CollatorDSO;Extended Properties='Application=Windows';")
        voci = comtypes.client.CreateObject("ADODB.Recordset", dynamic=True)
        voci.Open(f"SELECT TOP {quanti} System.ItemPathDisplay FROM SystemIndex WHERE ({dove}) AND {cosa} ORDER BY System.DateModified DESC", filo)
        fuori = []
        while not voci.EOF and len(fuori) < quanti:
            fuori.append(str(voci.Fields.Item(0).Value or ""))
            voci.MoveNext()
        voci.Close()
        filo.Close()
        return fuori
    finally:
        comtypes.CoUninitialize()


def _indice_mac(basi: list[Path], parole: list[str], quanti: int) -> list[str]:
    cosa = " && ".join(f'(kMDItemTextContent == "{_radice(w)}*"cd || kMDItemFSName == "*{_radice(w)}*"cd)' for w in parole)
    fuori = []
    for b in basi:
        r = subprocess.run(["mdfind", "-onlyin", str(b), cosa], capture_output=True, text=True, timeout=TEMPO_INDICE)
        fuori += r.stdout.splitlines()[:quanti]
    return fuori


def _dall_indice(basi: list[Path], parole: list[str], quanti: int = 60) -> tuple[threading.Thread, list[str]] | None:
    """Lo chiede in un filo a parte, mentre qui si leggono gli altri: (filo, dove mette quello che trova)."""
    quale = _indice_windows if WINDOWS else _indice_mac if SU_MAC else None
    if quale is None:
        return None
    trovati: list[str] = []

    def chiede():
        try:
            trovati.extend(quale(basi, parole, quanti))
        except Exception:  # noqa: BLE001 - l'indice e' spento, o non risponde: restano i file letti da qui
            pass
    filo = threading.Thread(target=chiede, daemon=True)
    filo.start()
    return filo, trovati


# ------------------------------------------------------------------ cercare

def _quante(testo_piatto: str, parole: list[str]) -> list[bool]:
    return [bool(re.search(rf"(?<![^\W_]){re.escape(_radice(w))}", testo_piatto)) for w in parole]


# Le parole di chi chiede che non dicono di quale documento parla: «non mi ricordo dove l'ho messo, me lo cerchi?».
_NON_DICONO = frozenset(piatto(x) for x in ("dello della delle degli nello nella nelle negli sulla sulle dalla dalle alla alle dove come quando quale quali quanto quanta quanti quante trovo trova trovare trovami cerca cerco cerchi cercami cercare ricordo ricorda ricordi chiamato chiamata chiama messo messa "
                                            "avevo aveva avevamo abbiamo hanno sono stato stata scritto scritta scrissi segnato segnata salvato salvata dimmi puoi potresti vorrei voglio devo deve fare fatto farmi "
                                            "aspetta aspetto grazie favore computer desktop scrivania download scaricati documenti documento cartella foglio file quello quella quelli quelle questo questa anche però pero "
                                            "nemmeno nome ancora proprio qualche sempre adesso ecco jack where what which when find search look remember called written wrote saved please could would have that this with "
                                            "from folder document sheet computer wo was wann finde suche geschrieben gespeichert bitte dokument ordner où quand trouve cherche écrit enregistré dossier donde cuando busca "
                                            "encuentra escrito guardado carpeta onde quando procura escrito guardado pasta").split())


def _sue_parole(parole) -> list[str]:
    """Di quello che ha scritto l'utente, le parole che possono stare nel documento."""
    piane = [piatto(w) for w in parole or () if isinstance(w, str)]
    return [w for w in dict.fromkeys(piane) if len(w) >= 4 and w not in _NON_DICONO][:40]


VICINA = 0.8   # «soggiorno» per «salotto» vale un po' meno della parola detta
_ACAPO = "\ue000"   # la fine di una riga, in un testo «piatto»


def ricerche(parole, vicine=None) -> list[tuple]:
    """Per ogni parola, come si cerca lei e come si cercano quelle che dicono la stessa cosa (parole_vicine, sul server): quelle si cercano intere, «auto» non e' «autore»."""
    fuori = []
    for w in parole:
        sue = vicine.get(w) if isinstance(vicine, dict) else None
        altre = [r for r in (_radice(piatto(x)) for x in sue[:8] if isinstance(x, str)) if len(r) > 1] if isinstance(sue, list) else []
        fuori.append((_radice(w), re.compile(rf"(?<![^\W_]){re.escape(_radice(w))}"), altre, re.compile(rf"(?<![^\W_])(?:{'|'.join(map(re.escape, altre))})\w{{0,2}}(?![^\W_])") if altre else None))
    return fuori


def punti(testo_piatto: str, come: list[tuple]) -> list[float]:
    """1 = c'e' quella parola, VICINA = ce n'e' una che dice lo stesso, 0 = niente."""
    return [1.0 if r in testo_piatto and detta.search(testo_piatto) else VICINA if vicina is not None and any(x in testo_piatto for x in altre) and vicina.search(testo_piatto) else 0.0
            for r, detta, altre, vicina in come]


def _riga(t: str, parole: list[str], sue: list[str] = (), come: list[tuple] | None = None, come_sue: list[tuple] | None = None) -> str:
    """Le una o due righe del testo che parlano di piu' di quelle parole, e fra quelle le piu' vicine a come l'ha detto l'utente."""
    voti, come, come_sue, ce = [], come or ricerche(parole), (come_sue or ricerche(sue)) if sue else [], {}
    for n, r in enumerate(t.splitlines()):
        r = " ".join(r.split())
        if not r:
            continue
        p = piatto(r)
        quante, vicino = sum(suoi := punti(p, come)), sum(punti(p[:600], come_sue)) if come_sue and len(voti) < 400 else 0
        if quante or vicino >= 2 * VICINA:   # senza nemmeno una delle parole cercate, ma con due di quelle dell'utente
            voti.append((-quante, -vicino, n, r))
            ce[n] = suoi
    voti.sort()
    if len(voti) > 2:   # la seconda riga e' quella con le parole che nella prima non ci sono: «ATTESTATO» l'hanno tutti, «HACCP» uno solo, e non si vedeva (1/1/2027: l'AI ha aperto quello sbagliato)
        prima = ce[voti[0][2]]
        voti[1:] = sorted(voti[1:], key=lambda v: (-sum(max(0.0, x - y) for x, y in zip(ce[v[2]], prima, strict=True)), v))
    scelte = sorted(((q, n, r) for q, _s, n, r in voti[:2]), key=lambda v: v[1])
    if len(scelte) == 2 and -scelte[0][0] != -scelte[1][0] and max(-v[0] for v in scelte) == len(parole):
        scelte = [max(scelte, key=lambda v: -v[0])]   # una sola le ha tutte: basta quella
    corte = []
    for _v, _n, r in scelte:
        if len(r) > RIGA:   # un paragrafo lungo: il pezzo intorno alla prima parola trovata
            m = next((m for _r, detta, _altre, vicina in [*come, *come_sue] if (m := detta.search(piatto(r)) or vicina is not None and vicina.search(piatto(r)))), None)
            da = max(0, (m.start() if m else 0) - RIGA // 3)
            r = ("…" if da else "") + r[da:da + RIGA] + "…"
        corte.append(r)
    return " / ".join(corte)


def lontano(p: Path) -> bool:
    """Sta solo su OneDrive: aprirlo lo scaricherebbe."""
    return bool(getattr(os.stat(p, follow_symlinks=False), "st_file_attributes", 0) & _LONTANO)


def _stessa_cosa(piano: str, come: list[tuple], parole: list[str]) -> list[str]:
    """«soggiorno» = salotto: quali parole vicine ha trovato, da dire a chi legge."""
    return [f"«{m[0]}» = {w}" for w, (r, detta, _altre, vicina) in zip(parole, come, strict=True) if vicina is not None and not (r in piano and detta.search(piano)) and (m := vicina.search(piano))]


def cerca(basi: list[Path], parole: list[str], tipi, file: list[dict], tempo: float = TEMPO, sue=(), mute: list | None = None, vicine=None) -> tuple[list[dict], bool]:
    """I documenti dove c'e' scritto: ([{p, t, b, riga, voto}], non ho fatto in tempo a guardarli tutti). «file»: quelli da aprire (file_pc._gira).
    Le parole possono stare un po' nel nome e un po' dentro («garanzia» nel file «caldaia.txt»), ma almeno una dev'essere dentro.
    «sue»: tutto quello che ha detto l'utente. L'AI cercava «finestra misure tende», e usciva solo il catalogo delle tende, che le ha tutte e tre: gli appunti con «Finestra della cucina: larga 118»
    di quelle parole ne hanno due, ma anche «cucina» e «larga», che aveva detto lui (26/12/2026).
    «mute»: ci finiscono i PDF senza nemmeno una parola, quelli dello scanner (file_pc._scritto_nelle_foto).
    «vicine»: {parola: [quelle che dicono lo stesso]}. L'AI cercava «vernice», e nel documento giusto c'era scritto «Pareti del soggiorno: due mani di avorio caldo, codice VC-2285»: di quello che aveva
    detto l'utente, nella stessa riga, c'erano il codice e il salotto. Le parole vicine fra loro, sulla stessa riga, contano piu' di quelle sparse in un documento lungo (26/12/2026)."""
    if not parole:
        return [], False
    fine, trovati, visti, sue = time.monotonic() + tempo, [], set(), _sue_parole(sue)
    come, come_sue = ricerche(parole, vicine), ricerche(sue, vicine)
    indice = _dall_indice(basi, parole)
    da_leggere = sorted((v for v in file if not v["d"] and (not tipi or v["p"].suffix.lower().lstrip(".") in tipi)), key=lambda v: -v["t"])
    a_meta = False
    for v in da_leggere:
        if time.monotonic() > fine:
            a_meta = True
            break
        try:
            if lontano(v["p"]):
                continue
        except OSError:
            continue
        t = _pdf(v["p"], fine) if v["p"].suffix.lower() == ".pdf" else testo(v["p"])
        if not t:
            if mute is not None and v["p"].suffix.lower() == ".pdf":
                mute.append(v)
            continue
        piano = piatto(t.replace("\n", f" {_ACAPO} "))
        dentro = punti(piano, come)
        tutte_sue = punti(piano[:400_000], come_sue) if len(trovati) < 200 else [0.0] * len(sue)
        if not any(dentro) and sum(map(bool, tutte_sue)) < 2:
            continue
        in_fila = [p for r in piano[:400_000].split(_ACAPO)[:2000] if any(p := punti(r[:800], come_sue))] if any(tutte_sue) and len(trovati) < 200 else []
        if not any(dentro) and max((sum(p) for p in in_fila), default=0) < 2 * VICINA:
            continue
        nome = punti(piatto(" ".join([v["n"], *v["p"].parent.parts[-3:]])), come)
        voto = sum(max(a, b) for a, b in zip(dentro, nome, strict=True)) / len(parole)
        trovati.append({**v, "riga": _riga(t, parole, sue, come, come_sue), "voto": max(voto, 0.5) if not any(dentro) or max((sum(p) for p in in_fila), default=0) >= 2 * VICINA else voto, "sue": tutte_sue, "in_fila": in_fila,
                        "cioe": _stessa_cosa(piano, come, parole) + [x for x in _stessa_cosa(piano, come_sue, sue) if x.partition(" = ")[2] not in parole]})
        visti.add(os.path.normcase(v["p"]))
    if indice:
        indice[0].join(max(0.0, min(TEMPO_INDICE, fine - time.monotonic() + 0.5)))
        per_nome = {os.path.normcase(v["p"]): v for v in file}
        for x in list(indice[1]):
            v = per_nome.get(os.path.normcase(x))
            if v and os.path.normcase(x) not in visti and (not tipi or v["p"].suffix.lower().lstrip(".") in tipi):
                trovati.append({**v, "riga": "", "voto": 1.0})
                visti.add(os.path.normcase(x))
    in_quanti = [sum(bool(v["sue"][n]) for v in trovati if v.get("sue")) for n in range(len(sue))]   # una parola che sta in un documento solo dice piu' di una che sta in tutti
    quanto = lambda p: sum(x / (in_quanti[n] or 1) for n, x in enumerate(p) if x)  # noqa: E731
    for v in trovati:
        v["vicino"] = quanto(v.get("sue") or ()) + max(map(quanto, v.pop("in_fila", ())), default=0)
    interi = sorted((v for v in trovati if v["voto"] >= 0.99), key=lambda v: (-v["vicino"], -v["t"]))
    a_pezzi = sorted((v for v in trovati if 0.5 <= v["voto"] < 0.99), key=lambda v: (-v["vicino"], -v["voto"], -v["t"]))
    if interi and sue:   # quelli che di quelle parole ne hanno solo una parte, ma sono piu' vicini a quello che ha detto l'utente
        a_pezzi = [v for v in a_pezzi if v["vicino"] > 0.75 * interi[0]["vicino"]][:4]
    return [*interi, *([] if interi and not sue else a_pezzi)], a_meta
