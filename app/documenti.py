"""File veri da scaricare: Word, Excel, PDF e testo, scritti da Jack in chat (strumento crea_file).

Word ed Excel con python-docx e openpyxl (gia' tra i componenti); il PDF e' scritto a mano, senza componenti
in piu': pagine A4, Helvetica, a capo automatico, titoli in grassetto, elenchi e tabelle semplici.

Il PDF scrive solo le lettere dell'Europa occidentale (Helvetica non ne ha altre, e per metterci un carattere
completo servirebbe un componente nuovo): un testo in russo, greco, arabo, cinese... non diventa piu' una fila
di «?», ma un errore che dice a Jack di farlo in Word, che scrive tutti gli alfabeti."""
from __future__ import annotations

import contextvars
import datetime
import io
import json
import re
import unicodedata

from . import file_per_app, tabelle_scritte

TIPI = {
    "word": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", "documento Word"),
    "excel": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "foglio Excel"),
    "pdf": ("application/pdf", "PDF"),
    "testo": ("text/plain", "file di testo"),
    "csv": ("text/csv", "file CSV"),
    "calendario": ("text/calendar", "file per il calendario"),
    "contatti": ("text/vcard", "file per la rubrica"),
}
SINONIMI = {"docx": "word", "doc": "word", "documento": "word", "xlsx": "excel", "xls": "excel", "foglio": "excel",
            "csv": "excel", "txt": "testo", "text": "testo", "md": "testo",   # csv: i controlli sulle righe sono quelli di un foglio, il file no (formato_di)
            "ics": "calendario", "ical": "calendario", "calendar": "calendario", "eventi": "calendario", "vcf": "contatti", "vcard": "contatti", "rubrica": "contatti", "contacts": "contatti"}
MAX_SEZIONI, MAX_RIGHE, MAX_COLONNE, MAX_CARATTERI = 60, 2000, 40, 200_000


def formato_di(valore: str) -> str:
    v = str(valore or "").strip().lower().lstrip(".")
    v = v if v in TIPI else SINONIMI.get(v, v)
    if v not in TIPI:
        raise ValueError("Formato non previsto: scegli tra word, excel, pdf, testo, csv, calendario e contatti.")
    return v


def quello_chiesto(formato, chiesto) -> str:
    """«In CSV»: l'AI sceglieva «excel», e chi doveva caricarlo in un altro programma riceveva un file che quello non apre (31/12/2026)."""
    detto = str(chiesto or "")[:3000]
    if formato_di(formato) == "excel" and re.search(r"(?i)\bcsv\b", detto) and not re.search(r"(?i)\b(?:excel|xlsx?)\b|\b(?:dal|del|nel|questo|quel|il mio|leggi|apri) (?:file )?csv\b", detto):
        return "csv"
    return formato


def separatore(chiesto) -> str:
    """Le colonne di un CSV: col punto e virgola, se non ha chiesto la virgola o la tabulazione."""
    detto = str(chiesto or "")[:3000]
    return "," if re.search(r"(?i)(?<!punto e )\bvirgol[ae]\b|\bcomma[- ]separat|google contacts|shopify|mailchimp", detto) else "\t" if re.search(r"(?i)\btabulazion", detto) else ";"


def _sezioni(sezioni) -> list[tuple[str, str]]:
    fuori, totale = [], 0
    for s in tabelle_scritte.parti(sezioni):
        titolo, testo = str(s.get("titolo") or "").strip()[:200], str(s.get("testo") or "").strip()
        testo = testo[: max(0, MAX_CARATTERI - totale)]
        totale += len(testo)
        if titolo or testo:
            fuori.append((titolo, testo))
        if len(fuori) >= MAX_SEZIONI or totale >= MAX_CARATTERI:
            break
    return fuori


def _numero(valore):
    """«1.234,50» o «12.5» diventano numeri veri in Excel (cosi' si possono sommare); il resto resta testo."""
    if isinstance(valore, (int, float)) and not isinstance(valore, bool):
        return valore
    t = str(valore if valore is not None else "").strip()
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", t):
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?\d+,\d+", t):
        t = t.replace(",", ".")
    if re.fullmatch(r"-?\d+", t) and len(t.lstrip("-")) <= 15 and not (len(t.lstrip("-")) > 1 and t.lstrip("-")[0] == "0"):
        return int(t)
    if re.fullmatch(r"-?\d+\.\d+", t):
        return float(t)
    return str(valore if valore is not None else "")[:2000]


# «132,75 €», «12%», «14/12/2026» in una casella di Excel: scritti come parole non si sommano e non si mettono in ordine. Diventano numeri e date veri, e si vedono come prima (25/12/2026).
_QUANTI = r"-?(?<!\d)(?:\d{1,3}(?:[.’' ]\d{3})+(?:,\d{1,2})?|\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d+(?:[.,]\d{1,2})?)"   # (?<!\d): un numero non comincia a meta' di un altro, e una fila lunghissima di cifre non rallenta
_SOLDI = re.compile(rf"(?i)(?:(?P<s1>€|\$|£|eur|usd|gbp|chf)\s?(?P<n1>{_QUANTI})|(?P<n2>{_QUANTI})\s?(?P<s2>€|\$|£|euro|eur|usd|gbp|chf))")
_PERCENTO = re.compile(r"(?P<n>-?\d{1,4}(?:[.,]\d{1,3})?)\s?%")
_GIORNO = re.compile(r"(?P<g>\d{1,2})(?P<s>[/.-])(?P<m>\d{1,2})(?P=s)(?P<a>(?:19|20)\d\d)|(?P<a2>(?:19|20)\d\d)-(?P<m2>\d{2})-(?P<g2>\d{2})")
_ORA = re.compile(r"(?P<h>[01]?\d|2[0-3]):(?P<m>[0-5]\d)")
_SENZA_CONTI = re.compile(r"(?i)telefon|cellular|\bcell\b|\btel\b|phone|mobile|handy|móvil|\bcap\b|\bzip\b|postal|\bplz\b|\biban\b|p\.? ?iva|partita iva|codice fiscale|\bvat\b|tesser|matricol")   # numeri che non si sommano: restano come sono
_SEGNI = {"€": '#,##0.00\\ "€"', "eur": '#,##0.00\\ "€"', "euro": '#,##0.00\\ "€"', "$": '"$"#,##0.00', "usd": '"$"#,##0.00', "£": '"£"#,##0.00', "gbp": '"£"#,##0.00', "chf": '#,##0.00\\ "CHF"'}


def _in_cifre(t: str) -> float:
    t = re.sub(r"[’' ]", "", t)
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif re.fullmatch(r"-?\d{1,3}([.,]\d{3})+", t):
        t = re.sub(r"[.,]", "", t)
    return float(t.replace(",", "."))


def casella(valore, colonna: str = ""):
    """(il valore vero, come si vede in Excel). «» = come viene."""
    if not isinstance(valore, str):
        return _numero(valore), ""
    t = " ".join(valore.replace("\u00a0", " ").split())
    if len(t) > 40 or not re.search(r"\d", t):
        return _numero(valore), ""
    if _SENZA_CONTI.search(colonna):
        return valore[:2000], "@" if re.fullmatch(r"\d+", t) else ""
    if m := _SOLDI.fullmatch(t):
        n = _in_cifre(m["n1"] or m["n2"])
        return n, _SEGNI[(m["s1"] or m["s2"]).lower()]
    if m := _PERCENTO.fullmatch(t):
        n = m["n"].replace(",", ".")
        return round(float(n) / 100, 8), "0%" if "." not in n else "0." + "0" * len(n.split(".")[1]) + "%"
    if m := _GIORNO.fullmatch(t):
        try:
            return datetime.date(int(m["a"] or m["a2"]), int(m["m"] or m["m2"]), int(m["g"] or m["g2"])), "yyyy\\-mm\\-dd" if m["a2"] else {"/": "dd/mm/yyyy", ".": "dd\\.mm\\.yyyy", "-": "dd\\-mm\\-yyyy"}[m["s"]]
        except ValueError:   # 12/31/2026: il mese non c'e', resta com'e' scritto
            return valore, ""
    if m := _ORA.fullmatch(t):
        return datetime.time(int(m["h"]), int(m["m"])), "hh:mm"
    return _numero(valore), ""


def _fogli(fogli, com_e: bool = True, in_fila: bool = False) -> list[tuple[str, list[list]]]:
    """[(nome, righe)]. «com_e»: per Word e PDF una casella resta scritta come l'ha scritta lui («132,75» diventava «132.75»). «in_fila»: solo in un Excel poche parole scritte in fila sono i nomi delle
    colonne; in un Word, in un PDF e in un file di testo sono un elenco, una voce per riga."""
    fuori = []
    for i, f in enumerate(tabelle_scritte.fogli(fogli, in_fila)):
        righe = f["righe"][:MAX_RIGHE]
        righe = [[(c[:2000] if isinstance(c, str) else _numero(c)) if com_e else c for c in r[:MAX_COLONNE]] for r in righe]
        if righe:
            nome = re.sub(r"[\[\]:*?/\\]", " ", str(f.get("nome") or f"Foglio {i + 1}")).strip()[:31] or f"Foglio {i + 1}"
            presi, base, n = {x.lower() for x, _r in fuori}, nome, 2
            while nome.lower() in presi:   # due nomi uguali nei primi 31 caratteri: la libreria ne scriveva uno da 32, e Excel diceva che il file e' rovinato
                nome, n = f"{base[:31 - len(f' ({n})')]} ({n})", n + 1
            fuori.append((nome, righe))
    return fuori[:20]


def _righe_di(testo: str) -> list[tuple[str, str]]:
    """(tipo, testo): «punto» per le righe che iniziano con - • *, «riga» per le altre, «vuota»."""
    fuori = []
    for r in testo.splitlines():
        s = r.strip()
        if not s:
            fuori.append(("vuota", ""))
        elif re.match(r"^([-•*]|\d+[.)])\s+", s):
            fuori.append(("punto" if s[0] in "-•*" else "numero", re.sub(r"^[-•*]\s+", "", s)))
        else:
            fuori.append(("riga", s.replace("**", "")))
    return fuori


# «Scritto bello grande»: quante volte i caratteri di sempre, per il documento che si sta creando (scritto_grande.py)
SCALA: contextvars.ContextVar[float] = contextvars.ContextVar("grandezza", default=1.0)
FOTO: contextvars.ContextVar[dict] = contextvars.ContextVar("foto", default={})   # {"3": (i byte del JPEG, largo, alto)}: vanno al posto di «[foto:3]» (foto_nei_documenti.py)
_UNA_FOTO = re.compile(r"\[foto:(\d{1,3})\]")
A_PAGINA: contextvars.ContextVar[bool] = contextvars.ContextVar("a_pagina", default=False)   # «ognuna su una pagina sua»: ogni parte comincia su una pagina nuova (parti_in_ordine.py)


# ------------------------------------------------------------------ Word
def _pezzi(testo) -> list[tuple[str, tuple | None]]:
    """Il testo e le foto che ci stanno in mezzo: [("Il molo", None), ("", (byte, largo, alto))]."""
    if not (foto := FOTO.get()) or "[foto:" not in str(testo):
        return [(str(testo), None)]
    fuori = []
    for i, x in enumerate(_UNA_FOTO.split(str(testo))):
        if i % 2 and x in foto:
            fuori.append(("", foto[x]))
        elif not i % 2 and x.strip():
            fuori.append((x.strip(), None))
    return fuori


def _misura(foto: tuple, largo: float, alto: float) -> tuple[float, float]:
    """Quanto viene grande: tutta intera dentro a quello spazio, senza allungarla."""
    quanto = min(largo / foto[1], alto / foto[2])
    return foto[1] * quanto, foto[2] * quanto


def _colonne_larghe(righe: list[list], utile: float, foto: float) -> list[float] | None:
    """Le colonne con le foto larghe «foto», le altre si dividono il resto. None = tutte uguali."""
    n = max(len(r) for r in righe)
    con = {j for r in righe for j, x in enumerate(r) if any(f for _t, f in _pezzi(x))} if FOTO.get() else set()
    if not con or len(con) == n or utile - len(con) * foto < (n - len(con)) * utile * 0.12:
        return None
    return [foto if j in con else (utile - len(con) * foto) / (n - len(con)) for j in range(n)]


def _word(titolo: str, sezioni, tabella) -> bytes:
    from docx import Document
    from docx.oxml import OxmlElement
    from docx.shared import Cm, Pt
    from docx.text.paragraph import Paragraph

    d = Document()
    d.styles["Normal"].font.name = "Calibri"
    grande = SCALA.get()
    d.styles["Normal"].font.size = Pt(round(11 * grande))
    if grande > 1:   # i titoli restano piu' grandi del testo
        for stile, quanto in (("Title", 30), ("Heading 1", 25)):
            d.styles[stile].font.size = Pt(quanto)
    if titolo:
        d.add_heading(titolo, level=0)
    # Come d.add_paragraph(riga, style=...), ma lo stile si mette col suo codice e la riga va dritta in fondo: la libreria a ogni
    # riga ripassava tutti gli stili e tutto il documento, e con migliaia di righe Jack restava occupato per decine di secondi.
    stili = {"punto": d.styles["List Bullet"].style_id, "numero": d.styles["List Number"].style_id}
    corpo = d.element.body
    fondo = corpo.sectPr

    def paragrafo(riga: str, stile: str = "") -> None:
        p = OxmlElement("w:p")
        fondo.addprevious(p)
        if riga:
            Paragraph(p, d._body).add_run(riga)
        if stile:
            p.style = stile

    def illustra(p: Paragraph, foto: tuple, largo: float, alto: float) -> None:
        w, h = _misura(foto, largo, alto)
        p.add_run().add_picture(io.BytesIO(foto[0]), width=Cm(w), height=Cm(h))

    def tavola(righe: list[list]) -> None:
        colonne = max(len(r) for r in righe)
        t = d.add_table(rows=len(righe), cols=colonne)
        t.style = "Light Grid Accent 1"
        larghe = _colonne_larghe(righe, 15.2, 5.6)
        t.autofit = not larghe
        for riga, r in zip(t.rows, righe):   # non t.cell(i, j): a ogni casella ripassava tutta la tabella (400 righe, 40 secondi)
            for j, casella in enumerate(riga.cells):
                pezzi = _pezzi(r[j]) if j < len(r) else []
                casella.text = "\n".join(x for x, foto in pezzi if x)
                for foto in (f for _x, f in pezzi if f):
                    illustra(casella.add_paragraph() if casella.text else casella.paragraphs[0], foto, (larghe[j] if larghe else 15.2 / colonne) - 0.5, 6.5)
                if larghe:
                    casella.width = Cm(larghe[j])
        for c in t.rows[0].cells:
            for p in c.paragraphs:
                for run in p.runs:
                    run.font.bold = True
    for quale, (nome, testo) in enumerate(_sezioni(sezioni)):
        prima = len(corpo)
        if nome:
            d.add_heading(nome, level=1)
        for che, blocco in tabelle_scritte.blocchi(testo):
            if che == "tabella":
                tavola(_fogli([{"righe": blocco}])[0][1])
                paragrafo("")   # senza una riga in mezzo due tabelle diventano una
                continue
            for tipo, riga in _righe_di(blocco):
                for pezzo, foto in _pezzi(riga) if tipo != "vuota" else ():
                    if foto:
                        illustra(d.add_paragraph(), foto, 14, 10)
                    else:
                        paragrafo(re.sub(r"^\d+[.)]\s+", "", pezzo) if tipo == "numero" else pezzo, stili.get(tipo, ""))
        if quale and A_PAGINA.get() and len(corpo) > prima:
            Paragraph(corpo[prima - 1], d._body).paragraph_format.page_break_before = True   # l'ultimo del corpo e' sempre la pagina (sectPr)
    righe = _fogli([{"righe": tabella}])[0][1] if _fogli([{"righe": tabella}]) else []
    if righe:
        tavola(righe)
    out = io.BytesIO()
    d.save(out)
    return out.getvalue()


# ------------------------------------------------------------------ Excel
def _i_fogli(titolo: str, fogli, tabella, sezioni, in_fila: bool = True) -> list[tuple[str, list[list]]]:
    """I fogli di un Excel. Una tabella con la sola riga dei nomi, e i dati nelle sezioni: valgono i dati (25/12/2026)."""
    modi = [_fogli(fogli, False, in_fila), _fogli([{"nome": titolo or "Foglio 1", "righe": tabella}], False, in_fila), _fogli(tabelle_scritte.dalle_parti(sezioni, titolo), False)]
    return next((m for m in modi if any(len(righe) > 1 for _n, righe in m)), None) or next((m for m in modi if m), [])


def solo_i_nomi(argomenti: dict) -> bool:
    """Un Excel con la riga delle colonne e sotto niente: non e' un lavoro finito."""
    a = argomenti if isinstance(argomenti, dict) else {}
    fogli = _i_fogli(str(a.get("titolo") or ""), a.get("fogli"), a.get("tabella"), a.get("sezioni"))
    return bool(fogli) and all(len([r for r in righe if any(re.search(r"[^\s.…_-]", str(c if c is not None else "")) for c in r)]) <= 1 for _n, righe in fogli)


def elenco_o_nomi(stato: dict, argomenti: dict, crudi: dict, chiesto) -> tuple[dict, str]:
    """Un Excel fatto di sole parole scritte in fila («righe»: ["Pane", "Latte", "Uova"]): le voci di un elenco o i nomi delle colonne? (gli argomenti che valgono, perche' non si crea ancora). Prese sempre per
    nomi di colonne, la lista degli invitati non nasceva piu', nemmeno rifatta uguale (27/12/2026). Se le voci stanno gia' nella richiesta e' un elenco, una voce per riga, come prima; se non si capisce si
    chiede una volta, con le due chiamate gia' scritte, e la stessa chiamata rifatta passa. crudi: gli argomenti prima di tabelle_scritte.sistemati(). La riga dei nomi scritta proprio come riga resta com'e'."""
    a = tabelle_scritte.sistemati(crudi, True, False) if isinstance(crudi, dict) else {}
    in_fila = _i_fogli(str(argomenti.get("titolo") or ""), argomenti.get("fogli"), argomenti.get("tabella"), argomenti.get("sezioni"))
    una_a_una = _i_fogli(str(a.get("titolo") or ""), a.get("fogli"), a.get("tabella"), a.get("sezioni"), False)
    if not una_a_una or una_a_una == in_fila:
        return argomenti, ""
    nuovi = {**{k: v for k, v in a.items() if k != "tabella"}, "fogli": [{"nome": n, "righe": righe} for n, righe in una_a_una]}
    voci = [r[0] for r in una_a_una[0][1]] if len(una_a_una) == 1 and all(len(r) == 1 for r in una_a_una[0][1]) else []
    if tabelle_scritte.gia_dette(voci, chiesto):
        return nuovi, ""
    if tabelle_scritte.parla_di_colonne(voci, chiesto):   # sono colonne: rifatta uguale non passa, servono le righe
        return argomenti, ""
    if stato.get("in_fila_detto") == (stessa := [righe for _n, righe in una_a_una]):   # la stessa chiamata, non un'altra lista
        return nuovi, ""
    stato["in_fila_detto"] = stessa
    if not voci:   # piu' fogli: le chiamate pronte sarebbero troppo lunghe
        return argomenti, ("NON CREATO ANCORA: le parole scritte in fila possono essere due cose. Se sono i nomi delle colonne, sotto servono le righe coi dati veri, una lista per ogni riga. Se invece sono le voci di un "
                           "elenco, ripeti la stessa chiamata: questa volta passa, con una voce per riga.")
    nome = una_a_una[0][0]
    colonne, elenco = json.dumps([{"nome": nome, "righe": [voci, ["…"] * len(voci)]}], ensure_ascii=False), json.dumps([{"nome": nome, "righe": [[v] for v in voci]}], ensure_ascii=False)
    return argomenti, (f"NON CREATO ANCORA: {', '.join(f'«{str(v)[:40]}»' for v in voci[:4])} sono scritti in fila, e possono essere due cose. Se sono i nomi delle colonne, sotto servono le righe coi dati veri: «fogli»: {colonne}, "
                       f"con una lista per ogni riga al posto dei puntini. Se invece sono le voci di un elenco, una per riga: «fogli»: {elenco}, oppure ripeti la stessa chiamata: questa volta passa, con una voce per riga.")


_TOTALE = re.compile(r"\s{0,9}(?:(?:sub|gran|grand|parziale)?[ -]?tot(?:al|\b)|somma\b|complessiv|saldo\b|media\b|sum\b|average\b|gesamt|summe\b|imponibile\b|iva\b)", re.I)


def _un_testo(v: str, nomi=()) -> bool:
    """«=== Totale ===», «= vedi sotto», «=> da pagare»: comincia con «=», ma e' un testo. «=Prezzo» e' un conto, se una colonna si chiama cosi'."""
    dentro = v.strip("= \t\r\n")
    if not dentro or v.startswith(("=>", "=<")) or v.startswith("==") and v.rstrip().endswith("="):
        return True
    return " " in dentro and not re.search(r"[\d()\[\]*/+^&<>:;,\"=!]", dentro) and " ".join(dentro.split()).lower() not in {" ".join(str(n or "").split()).lower() for n in nomi}


def formula_giusta(valore, nomi=(), r: int = 0, c: int = 0, ultima: int = 0, fogli=(), testa: int = 1) -> tuple[object, str]:
    """(che cosa va scritto nella casella, perche' non e' una formula). «=SOMMA(B2:B5)» → «=SUM(B2:B5)»: nel file le formule vanno scritte coi nomi inglesi, altrimenti Excel mostra #NOME?. Una che non sta in piedi («=B2+*3») e' un
    testo e basta: scritta come formula, Excel all'apertura dice che il file e' rovinato (25/12/2026)."""
    if not isinstance(valore, str) or not valore.startswith("="):
        return valore, ""
    if _un_testo(valore, nomi):
        return valore, "e' un testo"
    from . import foglio
    try:
        return "=" + foglio.formula_nuova(valore, nomi, r, c, ultima, fogli, testa), ""
    except foglio.Errore as exc:
        return valore, str(exc)
    except Exception as exc:  # noqa: BLE001 - scritta in un modo che non si capisce: meglio un testo che un file che non si apre
        print(f"[documenti] formula non capita: {type(exc).__name__}: {exc}")
        return valore, "non si capisce"


def formule_da_dire(guai) -> str:
    """Le formule rimaste come testo: l'AI le corregge, o lo dice."""
    if not guai:
        return ""
    return (" ATTENZIONE: " + "; ".join(f"in {dove} «{str(v)[:80]}» non e' una formula che sta in piedi ({perche})" for dove, v, perche in guai[:8]) + (f"; e altre {len(guai) - 8}" if len(guai) > 8 else "")
            + (". Le ho lasciate scritte come testo, e li' i conti non ci sono: rifai il file con le formule giuste, o dillo all'utente." if len(guai) > 1 else ". L'ho lasciata scritta come testo, e li' il conto non c'e': rifai il file con la formula giusta, o dillo all'utente."))


_IN_PIEDI, _TROPPO_LARGO, _RIGHE_IN_UN_FOGLIO = 88, 230, 45   # quanti caratteri ci stanno in larghezza su un A4 in piedi, e dove rimpicciolendo non si legge piu'


def _come_si_stampa(ws, righe: int) -> None:
    """Su carta la tabella sta in un foglio solo di larghezza, sdraiato se e' larga, e i nomi delle colonne tornano in ogni pagina (2/1/2027: un grafico accanto ai dati usciva tagliato in due)."""
    larga = sum(d.width for d in ws.column_dimensions.values())
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = "landscape" if larga > _IN_PIEDI else "portrait"
    if larga <= _TROPPO_LARGO:
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    if righe > _RIGHE_IN_UN_FOGLIO:
        ws.print_title_rows = "1:1"


def _excel(titolo: str, fogli, tabella, sezioni=None, guai: list | None = None) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    elenco = _i_fogli(titolo, fogli, tabella, sezioni)
    if not elenco:
        raise ValueError(tabelle_scritte.COME_SI_FA)
    wb = Workbook()
    wb.remove(wb.active)
    for nome, righe in elenco:
        ws = wb.create_sheet(nome)
        testa = [str(c or "") for c in righe[0]]
        piene = [[str(c) for c in r if str(c if c is not None else "").strip()] for r in righe]
        cima = next((i for i, r in enumerate(piene, 1) if len(r) > 1), 1)   # sopra ai nomi delle colonne ci puo' essere il titolo, da solo
        totali = {i for i, r in enumerate(piene, 1) if i > cima and r and _TOTALE.match(r[0])}
        ultima = max((i for i in range(cima + 1, len(righe) + 1) if i not in totali), default=cima + 1)   # l'ultima riga di dati: «=SOMMA(Prezzo)» arriva fin li'
        colonne = ["" if str(q or "").startswith("=") else str(q or "") for q in righe[cima - 1]]
        nomi = not any(isinstance(c, str) and (_SOLDI.fullmatch(c.strip()) or _GIORNO.fullmatch(c.strip())) for c in righe[0])   # senza la riga dei nomi, anche la prima e' di dati
        for i, r in enumerate(righe, 1):
            for j, c in enumerate(r, 1):
                valore, come = (c, "") if i == 1 and isinstance(c, str) and nomi else casella(c, testa[j - 1] if j <= len(testa) else "")
                if valore is None or valore == "":
                    continue
                giusta, perche = formula_giusta(valore, colonne if nomi else (), i, j, min(ultima, i - 1) if i in totali and i > cima + 1 else ultima, [n for n, _righe in elenco], cima)
                posto = ws.cell(i, j, giusta)
                if perche:   # un testo che comincia con «=»
                    posto.data_type, posto.quotePrefix = "s", True
                    if guai is not None and perche != "e' un testo":
                        guai.append((f"{get_column_letter(j)}{i}" + (f" del foglio «{nome}»" if len(elenco) > 1 else ""), valore, perche))
                if come:
                    posto.number_format = come
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="2563EB")
        ws.freeze_panes = "A2"
        for j in range(1, max(len(r) for r in righe) + 1):
            larga = max(len(str(r[j - 1])) if j - 1 < len(r) else 0 for r in righe[:200])
            ws.column_dimensions[get_column_letter(j)].width = min(max(10, larga + 2), 60)
        _come_si_stampa(ws, len(righe))
    out = io.BytesIO()
    wb.save(out)
    dati = out.getvalue()
    if any(isinstance(c, str) and c.startswith("=") for _n, righe in elenco for r in righe for c in r):
        try:   # il risultato gia' scritto accanto alla formula: si vede anche nell'anteprima del telefono, dove Excel non c'e'
            from . import foglio
            dati = foglio.riempi_conti(dati)
        except Exception as exc:  # noqa: BLE001 - senza risultati il file si apre lo stesso, e li fa Excel
            print(f"[documenti] conti del foglio non scritti: {type(exc).__name__}: {exc}")
    return dati


# ------------------------------------------------------------------ testo
def _testo(titolo: str, sezioni, tabella) -> bytes:
    parti = [titolo, "=" * min(len(titolo), 80), ""] if titolo else []
    for nome, testo in _sezioni(sezioni):
        if nome:
            parti += [nome, "-" * min(len(nome), 80)]
        for che, blocco in tabelle_scritte.blocchi(testo):
            if che == "tabella":   # in un testo le colonne si vedono dritte
                larghe = [min(40, max(len(r[j]) for r in blocco)) for j in range(len(blocco[0]))]
                blocco = "\n".join("  ".join(x.ljust(n) for x, n in zip(r, larghe)).rstrip() for r in blocco)
            parti.append(blocco)
        parti.append("")
    for r in (_fogli([{"righe": tabella}])[0][1] if _fogli([{"righe": tabella}]) else []):
        parti.append("\t".join(str(c) for c in r))
    return ("\r\n".join(parti).strip() + "\r\n").encode("utf-8-sig")


# ------------------------------------------------------------------ PDF (a mano)
# Larghezze dei caratteri di Helvetica (millesimi del corpo) per i caratteri piu' comuni: servono per andare a
# capo senza uscire dal foglio. Gli altri contano come una «n».
_LARGHE = {" ": 278, "!": 278, '"': 355, "'": 191, "(": 333, ")": 333, ",": 278, "-": 333, ".": 278, "/": 278,
           ":": 278, ";": 278, "I": 278, "i": 222, "j": 222, "l": 222, "f": 278, "t": 278, "r": 333, "m": 833,
           "w": 722, "M": 833, "W": 944, "€": 556}
_LARGHE_GRASSETTO = {"i": 278, "j": 278, "l": 278, "r": 389, "t": 333, "m": 889, "w": 778}


def _larga(ch: str, grassetto=False) -> int:
    """Un carattere, in millesimi del corpo."""
    w = (_LARGHE_GRASSETTO.get(ch) if grassetto else None) or _LARGHE.get(ch)
    if w is None:
        w = 667 if ch.isupper() else (556 if ch.isalnum() else 500)
        if grassetto:
            w += 30
    return w


def _larghezza(testo: str, corpo: float, grassetto=False) -> float:
    return sum(_larga(ch, grassetto) for ch in testo) * corpo / 1000


def _a_capo(testo: str, corpo: float, larghezza: float, grassetto=False) -> list[str]:
    """Ogni carattere si misura una volta sola: rimisurando da capo a ogni riga, una parola lunghissima (un codice, una fila di
    lettere) teneva occupato Jack per minuti."""
    righe, riga, lunga = [], "", 0   # lunga: quanto e' larga la riga, in millesimi
    spazio = _larga(" ", grassetto)
    for parola in testo.split(" "):
        larghe = [_larga(ch, grassetto) for ch in parola]
        resta = sum(larghe)
        if (lunga + spazio + resta if riga else resta) * corpo / 1000 <= larghezza:
            riga, lunga = (f"{riga} {parola}", lunga + spazio + resta) if riga else (parola, resta)
            continue
        if riga:
            righe.append(riga)
        da = 0
        while resta * corpo / 1000 > larghezza and len(parola) - da > 1:  # parola lunghissima
            a, presa = da + 1, larghe[da]
            while a < len(parola) and (presa + larghe[a]) * corpo / 1000 <= larghezza:
                presa += larghe[a]
                a += 1
            righe.append(parola[da:a])
            resta -= presa
            da = a
        riga, lunga = parola[da:], resta
    righe.append(riga)
    return righe


def _pdf_str(testo: str) -> str:
    dati = testo.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("—", "-") \
        .replace("–", "-").replace("…", "...").replace("•", "-")
    dati = dati.encode("cp1252", "replace").decode("latin-1")  # WinAnsi: accenti italiani ed euro
    return "(" + dati.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ")"


# Quello che il PDF sa scrivere: Helvetica con la codifica WinAnsi, cioe' Windows-1252.
_SCRIVIBILI = frozenset(bytes(range(256)).decode("cp1252", "ignore"))
# Segni che Helvetica non ha: si scrivono con quello che c'e' (prima uscivano come «?»).
_SEGNI_PDF = {"→": "->", "←": "<-", "↔": "<->", "⇒": "=>", "≥": ">=", "≤": "<=", "≠": "!=", "≈": "~", "−": "-",
              "‐": "-", "‑": "-", "‒": "-", "―": "-", "′": "'", "″": '"', "ʼ": "'", "ʻ": "'", "✓": "v", "✔": "v",
              "✅": "v", "☑": "[x]", "✗": "x", "✘": "x", "❌": "x", "☒": "[x]", "☐": "[ ]", "★": "*", "☆": "*",
              "∙": "·", "⋅": "·", "◦": "-", "‣": "-", "▪": "-", "■": "-", "●": "-", "○": "-",
              "ə": "*", "Ə": "*", "ɜ": "*", "μ": "µ"}
# Lettere latine che non si scompongono da sole in «lettera + segno»: la lettera piu' vicina.
_LETTERE_PDF = {"ł": "l", "Ł": "L", "đ": "d", "Đ": "D", "ı": "i"}
_SOLO_LATINO = ("In PDF so scrivere solo le lettere dell'Europa occidentale: questo testo ne ha altre (per esempio "
                "{esempi}) che uscirebbero sbagliate. Crea lo stesso file in formato word, che scrive tutti gli "
                "alfabeti, e di' all'utente in una frase che per questa lingua il PDF non lo sai fare e che può "
                "salvarlo lui in PDF dal programma con cui lo apre. Non riprovare in PDF con lo stesso testo.")
_POCHE_LETTERE = ("In PDF so scrivere solo le lettere dell'Europa occidentale, e qui ce ne sono altre ({esempi}) che "
                  "uscirebbero sbagliate. Rifai il PDF scrivendole in lettere latine (per esempio «alfa» al posto di "
                  "«α»), oppure crea il file in formato word, che le scrive tutte.")


def _latino(testo: str, perse: list[str], ritoccate: list[str]) -> str:
    """Il testo come lo sa scrivere il PDF. I segni che mancano prendono il piu' vicino (→ diventa ->), le
    faccine spariscono, le lettere con un accento che Helvetica non ha restano senza (ř diventa r, e finiscono
    in «ritoccate»); quelle di un altro alfabeto diventano «?» e finiscono in «perse»."""
    if _SCRIVIBILI.issuperset(testo):
        return testo  # il caso di sempre
    fuori, tolti = [], False
    for ch in testo:
        if ch in _SCRIVIBILI:
            fuori.append(ch)
        elif ch in _SEGNI_PDF:
            fuori.append(_SEGNI_PDF[ch])
        elif ch.isspace():
            fuori.append(" ")  # spazi stretti e simili
        elif unicodedata.category(ch)[0] in "CM" or unicodedata.category(ch) in ("So", "Sk"):
            tolti = True  # invisibili, accenti staccati, faccine e disegnini
        else:
            base = _LETTERE_PDF.get(ch) or "".join(
                c for c in unicodedata.normalize("NFKD", ch) if c in _SCRIVIBILI and not c.isspace())
            fuori.append(base or "?")
            if base and ch.isalpha():
                ritoccate.append(ch)
            elif not base and ch.isalnum():
                perse.append(ch)
    pulito = "".join(fuori)
    if tolti:  # dove c'era una faccina non restano due spazi di fila, ne' uno in cima alla riga
        pulito = "\n".join(re.sub(r" {2,}", " ", riga).strip() for riga in pulito.split("\n"))
    return pulito


def _testi_pdf(titolo: str, sezioni, tabella) -> tuple[str, list[tuple[str, str]], list[list[str]]]:
    """Titolo, sezioni e tabella come li sa scrivere il PDF. ValueError (per Jack) se il testo e' in un alfabeto
    che il PDF non ha, o in una lingua con tante lettere che non ha (polacco, turco, vietnamita...)."""
    perse: list[str] = []
    ritoccate: list[str] = []

    def pulito(valore) -> str:
        return _latino(str(valore), perse, ritoccate)

    titolo = pulito(titolo)
    parti = [(pulito(nome), pulito(testo)) for nome, testo in _sezioni(sezioni)]
    righe = [[pulito(c) for c in r] for r in (_fogli([{"righe": tabella}])[0][1] if _fogli([{"righe": tabella}]) else [])]
    if perse or len(ritoccate) >= 5:
        tutto = [titolo] + [t for parte in parti for t in parte] + [c for r in righe for c in r]
        lettere = sum(ch.isalpha() for t in tutto for ch in t) + len(perse)
        esempi = ", ".join(f"«{ch}»" for ch in list(dict.fromkeys(perse or ritoccate))[:3])
        if perse and len(perse) * 10 <= lettere:  # poche (una formula, un nome): Jack le puo' riscrivere
            raise ValueError(_POCHE_LETTERE.format(esempi=esempi))
        # Qualche nome straniero (Dvořák, Łódź) si scrive senza quei segni; una lingua intera no.
        if perse or len(ritoccate) * 50 > lettere:
            raise ValueError(_SOLO_LATINO.format(esempi=esempi))
    return titolo, parti, righe


def _pdf(titolo: str, sezioni, tabella) -> bytes:
    L, A, M = 595.0, 842.0, 56.0  # A4 in punti, margine 2 cm
    utile = L - 2 * M
    grande = SCALA.get()
    pagine: list[list[str]] = [[]]
    y = [A - M]
    titolo, parti, righe = _testi_pdf(titolo, sezioni, tabella)

    def spazio(h: float) -> None:
        if y[0] - h < M:
            pagine.append([])
            y[0] = A - M

    usate: dict[int, tuple] = {}   # le foto: ogni JPEG una volta sola nel file

    def metti(foto: tuple, x: float, sopra: float, largo: float, alto: float) -> None:
        w, h = _misura(foto, largo, alto)
        usate[id(foto)] = foto
        pagine[-1].append(f"q {w:.1f} 0 0 {h:.1f} {x:.1f} {sopra - h:.1f} cm /I{list(usate).index(id(foto))} Do Q")

    def scrivi(testo: str, corpo: float, grassetto=False, rientro=0.0, prima=0.0, dopo=4.0) -> None:
        if any(f for _t, f in _pezzi(testo)):
            for t, f in _pezzi(testo):
                if not f:
                    scrivi(t, corpo, grassetto, rientro, prima, dopo)
                    continue
                spazio((h := _misura(f, utile - rientro, 283)[1]) + 6)
                metti(f, M + rientro, y[0] - 2, utile - rientro, 283)
                y[0] -= h + 8
            return
        y[0] -= prima
        for r in _a_capo(testo, corpo, utile - rientro, grassetto):
            spazio(corpo * 1.35)
            y[0] -= corpo * 1.35
            font = "F2" if grassetto else "F1"
            pagine[-1].append(f"BT /{font} {corpo:g} Tf {M + rientro:.1f} {y[0]:.1f} Td {_pdf_str(r)} Tj ET")
        y[0] -= dopo

    def tavola(righe: list[list[str]]) -> None:
        colonne = max(len(r) for r in righe)
        larghe = _colonne_larghe(righe, utile, 160) or [utile / colonne] * colonne
        corpo = 9.5 * (grande if colonne <= 4 else min(grande, 1.3))   # una tabella larga, coi caratteri grandi, andrebbe a capo a ogni parola
        passo = 12 * corpo / 9.5
        insieme = max(8, int(55 * 12 / passo))
        y[0] -= 8
        for i, r in enumerate(righe):
            pezzi = [_pezzi(r[j]) if j < len(r) else [] for j in range(colonne)]
            testi = [_a_capo(" ".join(x for x, f in pezzi[j] if x), corpo, larghe[j] - 6, i == 0) for j in range(colonne)]
            illustrate = [[f for _x, f in p if f] for p in pezzi]
            for da in range(0, max(len(t) for t in testi), insieme):   # tutto il testo della casella; se non sta in una pagina continua in quella dopo
                parte = [t[da:da + insieme] for t in testi]
                sotto = [sum(_misura(f, larghe[j] - 8, 180)[1] + 4 for f in ff) if not da else 0 for j, ff in enumerate(illustrate)]
                alta = max(len(t) * passo + (s and s + 2) for t, s in zip(parte, sotto)) + 6
                spazio(alta)
                for j, t in enumerate(parte):
                    x = M + sum(larghe[:j])
                    pagine[-1].append(f"0.8 G {x:.1f} {y[0] - alta:.1f} {larghe[j]:.1f} {alta:.1f} re S 0 G")
                    cima = y[0] - len([r_ for r_ in t if r_]) * passo - 4
                    for f in illustrate[j] if not da else ():
                        metti(f, x + 4, cima, larghe[j] - 8, 180)
                        cima -= _misura(f, larghe[j] - 8, 180)[1] + 4
                    for k, pezzo in enumerate(t):
                        pagine[-1].append(f"BT /{'F2' if i == 0 else 'F1'} {corpo:g} Tf {x + 3:.1f} {y[0] - passo - k * passo:.1f} Td "
                                          f"{_pdf_str(pezzo)} Tj ET")
                y[0] -= alta

    if titolo:
        scrivi(titolo, 20 if grande <= 1 else 28, True, dopo=10)
    for quale, (nome, testo) in enumerate(parti):
        if quale and A_PAGINA.get() and pagine[-1]:
            pagine.append([])
            y[0] = A - M
        if nome:
            scrivi(nome, 14 if grande <= 1 else 24, True, prima=6, dopo=4)
        for che, blocco in tabelle_scritte.blocchi(testo):
            if che == "tabella":
                tavola(blocco)
                y[0] -= 8
                continue
            for tipo, riga in _righe_di(blocco):
                if tipo == "vuota":
                    y[0] -= 6
                elif tipo in ("punto", "numero"):
                    scrivi("- " * (tipo == "punto") + riga, 11 * grande, rientro=12, dopo=1)
                else:
                    scrivi(riga, 11 * grande)
    if righe:
        tavola(righe)

    oggetti: list[bytes] = []

    def nuovo(corpo: bytes) -> int:
        oggetti.append(corpo)
        return len(oggetti)

    nuovo(b"")  # 1: catalogo (dopo)
    nuovo(b"")  # 2: pagine (dopo)
    f1 = nuovo(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    f2 = nuovo(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    figlie = []
    immagini = " ".join(f"/I{i} " + str(nuovo(b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length %d >>\nstream\n" % (f[1], f[2], len(f[0])) + f[0] + b"\nendstream")) + " 0 R"
                        for i, f in enumerate(usate.values()))
    for num, comandi in enumerate(pagine, 1):
        if len(pagine) > 1:
            comandi = comandi + [f"BT /F1 8 Tf {L / 2 - 8:.1f} 28 Td ({num}/{len(pagine)}) Tj ET"]
        flusso = "\n".join(comandi).encode("latin-1")
        contenuto = nuovo(b"<< /Length %d >>\nstream\n" % len(flusso) + flusso + b"\nendstream")
        figlie.append(nuovo(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {L:g} {A:g}] /Resources << /Font << /F1 "
                            f"{f1} 0 R /F2 {f2} 0 R >>{f' /XObject << {immagini} >>' if immagini else ''} >> /Contents {contenuto} 0 R >>".encode()))
    oggetti[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    oggetti[1] = f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in figlie)}] /Count {len(figlie)} >>".encode()
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    posizioni = []
    for i, corpo in enumerate(oggetti, 1):
        posizioni.append(len(out))
        out += b"%d 0 obj\n" % i + corpo + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(oggetti) + 1)
    out += b"".join(b"%010d 00000 n \n" % p for p in posizioni)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(oggetti) + 1, xref)
    return bytes(out)


def _senza_invisibili(x):
    """Via i caratteri di controllo: l'AI scrive «\\frac» e arriva un salto pagina con «rac», che Word ed Excel non accettano (il file non nasceva)."""
    if isinstance(x, str):
        return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]", "", x)
    if isinstance(x, dict):
        return {k: _senza_invisibili(v) for k, v in x.items()}
    return [_senza_invisibili(v) for v in x] if isinstance(x, (list, tuple)) else x


def _per_un_app(f: str, titolo: str, sezioni, fogli, tabella, separatore: str) -> bytes:
    """Calendario, rubrica e CSV: nascono da una tabella sola (file_per_app.py)."""
    tutti = _i_fogli(titolo, fogli, tabella, sezioni)
    if not tutti:
        raise ValueError("Il file è vuoto: scrivi la «tabella», con i nomi delle colonne nella prima riga.")
    if f == "csv":
        if len(tutti) > 1:
            raise ValueError("un CSV ha una tabella sola: fai un file per ogni tabella, o un Excel con più fogli.")
        return file_per_app.csv(tutti[0][1], separatore)
    righe = tutti[0][1] + [r for _n, altre in tutti[1:] for r in (altre[1:] if altre[0] == tutti[0][1][0] else altre)]
    return file_per_app.calendario(righe, titolo) if f == "calendario" else file_per_app.contatti(righe)


def crea(formato: str, titolo: str = "", sezioni=None, fogli=None, tabella=None, guai: list | None = None, separatore: str = ";") -> tuple[str, bytes, str]:
    """(content_type, dati, descrizione). ValueError se manca il contenuto. In «guai» le formule che non stavano in piedi (formule_da_dire)."""
    f = formato_di(formato)
    titolo, sezioni, fogli, tabella = map(_senza_invisibili, (str(titolo or "").strip()[:200], sezioni, fogli, tabella))
    if f == "excel":
        dati = _excel(titolo, fogli, tabella, sezioni, guai)
    elif f in ("csv", "calendario", "contatti"):
        dati = _per_un_app(f, titolo, sezioni, fogli, tabella, separatore)
    else:
        if not _sezioni(sezioni) and not _fogli([{"righe": tabella}]):
            raise ValueError("Il file è vuoto: scrivi tu il contenuto completo (sezioni con titolo e testo).")
        dati = {"word": _word, "pdf": _pdf, "testo": _testo}[f](titolo, sezioni, tabella)
    tipo, descrizione = TIPI[f]
    return tipo, dati, descrizione
