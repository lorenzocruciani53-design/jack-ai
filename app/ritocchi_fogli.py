"""I fogli Excel e i CSV mandati in chat: ordinare, togliere i doppioni, totali, medie, «per cliente», grafici, filtrare, dividere, unire, confrontare due elenchi, passare da CSV a Excel; e un Word in PDF o con una parola cambiata (1/1/2027).

Su venticinque richieste normali non ne partiva nessuna: l'AI leggeva un pezzo del foglio e rifaceva i conti a mente. Qui legge tutto il foglio il programma.
La richiesta si capisce solo guardando le colonne: se una parola non torna (una colonna che non c'e', una condizione in piu') si alza AllAI e decide l'AI, come prima.
Il file di prima non si tocca; in quello nuovo restano colori, larghezze, formati e formule della stessa riga."""
from __future__ import annotations

import copy
import csv
import io
import re
import unicodedata
import zipfile
from collections import Counter, OrderedDict
from datetime import date, datetime

RIGHE, APERTO, XLSX = 20_000, 12 * 2**20, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()


class AllAI(ValueError):
    """Non e' tutto chiaro, o il foglio non e' una tabella semplice: ci pensa l'AI."""


def piatto(t) -> str:
    t = "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^\w]+", " ", t).split())


_RE_NUM = re.compile(r"[-−+]?(?:\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d{1,3}(?:,\d{3})+\.\d+|\d+(?:[.,]\d+)?)")


def numero(v):
    """1234.5, «1.234,50 €», «12%». None se non e' un numero."""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return v if v == v else None
    t = re.sub(r"(?i)[€$£%\s\u00a0]|\beuro?\b", "", str(v))
    if not t or len(t) > 24 or not _RE_NUM.fullmatch(t):
        return None
    t = t.replace("−", "-")
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif re.fullmatch(r"[-+]?\d{1,3}(?:\.\d{3})+", t):
        t = t.replace(".", "")
    return float(t.replace(",", "."))


def giorno(v):
    if isinstance(v, datetime):
        return v
    if isinstance(v, date):
        return datetime(v.year, v.month, v.day)
    t = str(v or "").strip().lower()
    try:
        if m := re.fullmatch(r"(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4}|\d{2})(?: (\d{1,2}):(\d{2})(?::\d{2})?)?", t):
            a = int(m[3]) + (2000 if len(m[3]) == 2 else 0)
            return datetime(a, int(m[2]), int(m[1]), int(m[4] or 0), int(m[5] or 0))
        if m := re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})(?:[t ](\d{2}):(\d{2}).*)?", t):
            return datetime(int(m[1]), int(m[2]), int(m[3]), int(m[4] or 0), int(m[5] or 0))
        if (m := re.fullmatch(r"(\d{1,2})[° ]+([a-z]{3,9}) +(\d{4})", t)) and (q := [i for i, x in enumerate(MESI, 1) if x.startswith(m[2])]):
            return datetime(int(m[3]), q[0], int(m[1]))
    except ValueError:
        pass
    return None


def _scritto(v) -> str:
    if v is None:
        return ""
    if isinstance(v, (datetime, date)):
        return v.strftime("%d/%m/%Y %H:%M" if isinstance(v, datetime) and (v.hour or v.minute) else "%d/%m/%Y")
    if isinstance(v, bool):
        return "sì" if v else "no"
    if isinstance(v, float):
        return str(int(v)) if v == int(v) and abs(v) < 1e15 else str(round(v, 10)).replace(".", ",")
    return str(v)


def cifra(n, euro: bool = False) -> str:
    n = round(float(n), 2) + 0.0
    t = f"{n:,.2f}" if euro or n != int(n) else f"{n:,.0f}"
    return t.translate(str.maketrans(",.", ".,")) + (" €" if euro else "")


class Tavola:
    """Una tabella: le teste, le righe (coi valori gia' calcolati), e come si riscrive."""

    def __init__(self, nome: str, dati: bytes, coi_buchi: bool = False):
        self.nome, self.dati, self.coi_buchi = nome, dati, coi_buchi
        self.excel = dati[:2] == b"PK"
        griglia = self._da_excel() if self.excel else self._da_csv()
        self._dividi(griglia)

    def _da_csv(self) -> list[list]:
        try:
            testo = self.dati.decode("utf-8-sig")
        except UnicodeDecodeError:
            testo = self.dati.decode("cp1252", "replace")
        if len(testo) > APERTO:
            raise AllAI("troppo grande")
        prime = [r for r in testo.splitlines()[:30] if r.strip()]
        self.sep = max(";,\t|", key=lambda s: (min((r.count(s) for r in prime), default=0), sum(r.count(s) for r in prime)))
        return [list(r) for r in csv.reader(io.StringIO(testo), delimiter=self.sep)]

    def _da_excel(self) -> list[list]:
        from openpyxl import load_workbook
        try:
            with zipfile.ZipFile(io.BytesIO(self.dati)) as z:
                nomi = z.namelist()
                if sum(i.file_size for i in z.infolist()) > APERTO:
                    raise AllAI("troppo grande")
        except zipfile.BadZipFile as exc:
            raise AllAI("non si apre") from exc
        self.perde = [cosa for cosa, r in (("i grafici", r"xl/charts/"), ("le tabelle pivot", r"xl/pivot"), ("le macro", r"vbaProject")) if any(re.search(r, n) for n in nomi)]
        libro = load_workbook(io.BytesIO(self.dati), data_only=True)
        pieni = [f for f in libro.worksheets if f.sheet_state == "visible" and any(c is not None for r in f.iter_rows(max_row=40, values_only=True) for c in r)]
        if not pieni:
            raise AllAI("vuoto")
        foglio = libro.active if libro.active in pieni else pieni[0]
        self.foglio, self.fogli = foglio.title, [f.title for f in pieni]
        self.formati = {}
        griglia = [list(r) for r in foglio.iter_rows(max_row=RIGHE + 50, values_only=True)]
        self._formato = lambda r, c: str(foglio.cell(r + 1, c + 1).number_format or "")
        return griglia

    def _dividi(self, g: list[list]) -> None:
        pieno = lambda v: v is not None and str(v).strip() != ""  # noqa: E731
        while g and not any(map(pieno, g[-1])):
            g.pop()
        if len(g) > RIGHE or len(g) < 2:
            raise AllAI("righe")
        larga = max(sum(map(pieno, r)) for r in g[:40])
        testa = next((i for i, r in enumerate(g[:12]) if sum(map(pieno, r)) >= max(1, larga * .6)), None)
        if testa is None or any(pieno(v) and (numero(v) is not None or giorno(v)) for v in g[testa]):
            raise AllAI("senza titoli")
        cols = [i for i, v in enumerate(g[testa]) if pieno(v)]
        if cols != list(range(cols[0], cols[-1] + 1)):
            raise AllAI("colonne a buchi")
        self.testa, self.cols = testa, cols
        self.teste = [" ".join(str(g[testa][c]).split()) for c in cols]
        if len({piatto(t) for t in self.teste}) != len(self.teste):
            raise AllAI("titoli doppi")
        corpo = [(i, r) for i, r in enumerate(g) if i > testa and (any(map(pieno, r)) or not self.coi_buchi)]
        self.buchi = len(g) - 1 - testa - len(corpo)
        fine = next((k for k, (_i, r) in enumerate(corpo) if not any(map(pieno, r))), len(corpo))
        if any(any(map(pieno, r)) for _i, r in corpo[fine:]):
            raise AllAI("due tabelle")
        corpo = corpo[:fine]
        self.totali = []
        while corpo and re.match(r"(?:totale|totali|tot|somma|media)\b", piatto(next((v for v in corpo[-1][1] if pieno(v)), ""))):
            self.totali.insert(0, corpo.pop()[0])
        if not corpo:
            raise AllAI("senza righe")
        self.dove = [i for i, _r in corpo]
        self.righe = [[(r + [None] * (cols[-1] + 1))[c] for c in cols] for _i, r in corpo]
        self._griglia = g

    # ------------------------------------------------------------ che cosa c'e' nelle colonne
    def colonna(self, c: int) -> list:
        return [r[c] for r in self.righe]

    def pieni(self, c: int) -> list:
        return [v for v in self.colonna(c) if v is not None and str(v).strip()]

    def di_numeri(self, c: int) -> bool:
        p = self.pieni(c)
        return bool(p) and sum(numero(v) is not None for v in p) >= len(p) * .6 and not self._codice(c)

    def _codice(self, c: int) -> bool:
        return bool(re.search(r"\b(?:id|cod|codice|cap|tel|telefono|cell|cellulare|anno|n|nr|num|numero|matricola|iva|fattura)\b", piatto(self.teste[c]))) or any(
            re.match(r"0\d", str(v)) for v in self.pieni(c)[:200] if isinstance(v, str))

    def di_date(self, c: int) -> bool:
        p = self.pieni(c)
        return bool(p) and sum(giorno(v) is not None for v in p) >= len(p) * .8

    def in_euro(self, c: int) -> bool:
        return bool("€" in self.teste[c] or re.search(r"\b(?:euro|importo|prezzo|costo|spesa|incasso|fatturato|stipendio|imponibile)\b", piatto(self.teste[c])) or any("€" in str(v) for v in self.pieni(c)[:20])
                    or self.excel and "€" in self._formato(self.dove[0], self.cols[c]))

    def quale(self, parole: str, solo=None) -> tuple[int, str] | None:
        """(colonna, parole usate): quella nominata in `parole`. La piu' lunga; due uguali = non si sa."""
        if self.excel and (m := re.search(r"\bcolonna ([a-z]{1,2})\b", parole)) and m[1] not in map(piatto, self.teste) and (n := sum((ord(x) - 96) * 26 ** k for k, x in enumerate(reversed(m[1]))) - 1) in self.cols:
            return (self.cols.index(n), m[1]) if not solo or solo(self.cols.index(n)) else None
        trovate = []
        for c, t in enumerate(self.teste):
            if solo and not solo(c):
                continue
            nomi = {piatto(re.sub(r"\([^()]*\)|[€%]", " ", t)), piatto(t)}
            for n in nomi - {""}:
                r = r"\b" + r" ".join(re.escape(p[:-1]) + r"\w{0,2}" if len(p) > 3 and p[-1] in "aeio" else re.escape(p) for p in n.split()) + r"\b"
                if m := re.search(r, parole):
                    trovate.append((len(n.split()), c, m[0]))
                    break
                if len(n.split()) > 1 and (lunga := max(n.split(), key=len)) and len(lunga) > 3 and sum(lunga in piatto(x).split() for x in self.teste) == 1 and (m := re.search(rf"\b{re.escape(lunga[:-1])}\w{{0,2}}\b", parole)):
                    trovate.append((.5, c, m[0]))
                    break
        if not trovate:
            return None
        trovate.sort(key=lambda x: -x[0])
        if len(trovate) > 1 and trovate[0][0] == trovate[1][0] and trovate[0][2] == trovate[1][2]:
            raise AllAI("due colonne")
        return trovate[0][1], trovate[0][2]

    def unica(self, che) -> int:
        q = [c for c in range(len(self.teste)) if che(c)]
        if len(q) != 1:
            raise AllAI("quale colonna")
        return q[0]

    # ------------------------------------------------------------ riscrivere
    def riscritta(self, ordine: list[int], via: int | None = None) -> bytes:
        """Lo stesso foglio con quelle righe, in quell'ordine; `via` = colonna da togliere."""
        return self._excel_riscritto(ordine, via) if self.excel else self._csv_riscritto(ordine, via)

    def _csv_riscritto(self, ordine, via) -> bytes:
        b = io.StringIO()
        w = csv.writer(b, delimiter=self.sep, lineterminator="\r\n")
        taglia = lambda r: [v for i, v in enumerate(r) if via is None or i != self.cols[via]]  # noqa: E731
        for i in (*range(self.testa + 1), *(self.dove[k] for k in ordine), *self.totali):
            w.writerow(taglia(self._griglia[i]))
        return b.getvalue().encode("utf-8-sig")

    def _excel_riscritto(self, ordine, via) -> bytes:
        from openpyxl import load_workbook
        from openpyxl.formula.translate import Translator
        from openpyxl.utils import get_column_letter
        libro = load_workbook(io.BytesIO(self.dati))
        f = libro[self.foglio]
        prima, ultima = self.dove[0] + 1, self.dove[-1] + 1
        if any(m.max_row > self.testa + 1 and m.min_row <= ultima + len(self.totali) for m in f.merged_cells.ranges):
            raise AllAI("celle unite")
        spazio = ultima - prima + 1
        meno = len(ordine) < spazio
        altrove = [c.value for g in libro.worksheets for r in g.iter_rows() for c in r if isinstance(c.value, str) and c.value.startswith("=") and (g is not f or not prima <= c.row <= ultima + len(self.totali))]
        if (meno or via is not None) and any(g is not f for g in libro.worksheets) and any(self.foglio in v for v in altrove):
            raise AllAI("altri fogli lo usano")
        larghe = range(1, f.max_column + 1)

        def presa(r):
            return [(c.value, copy.copy(c._style), c.hyperlink.target if c.hyperlink else None, c.comment) for c in (f.cell(r, k) for k in larghe)]
        righe = {k: presa(self.dove[k] + 1) for k in ordine}
        in_fondo = [presa(i + 1) for i in self.totali]
        for celle, r in [*((righe[k], self.dove[k] + 1) for k in ordine)]:
            for v, *_ in celle:
                if isinstance(v, str) and v.startswith("=") and any(int(n) != r and prima <= int(n) <= ultima for n in re.findall(r"\$?[A-Z]{1,3}\$?(\d+)\b", v)):
                    raise AllAI("formule fra righe diverse")
        nuova = prima + len(ordine) - 1

        def posa(celle, a, da, totale=False):
            for k, (v, stile, link, nota) in zip(larghe, celle):
                c = f.cell(a, k)
                if isinstance(v, str) and v.startswith("="):
                    if totale:
                        if re.sub(rf"\$?[A-Z]{{1,3}}\$?{prima}:\$?[A-Z]{{1,3}}\$?{ultima}\b", "", v) != v:
                            v = re.sub(rf"(\$?[A-Z]{{1,3}}\$?{prima}:\$?[A-Z]{{1,3}}\$?){ultima}\b", rf"\g<1>{nuova}", v)
                        elif a != da:
                            raise AllAI("totale fatto in un altro modo")
                    elif a != da:
                        v = Translator(v, origin=f"{get_column_letter(k)}{da}").translate_formula(f"{get_column_letter(k)}{a}")
                c.value, c._style = v, stile
                c.hyperlink = link
                c.comment = copy.copy(nota) if nota else None
        for n, k in enumerate(ordine):
            posa(righe[k], prima + n, self.dove[k] + 1)
        for n, celle in enumerate(in_fondo):
            posa(celle, nuova + 1 + n, self.totali[n] + 1, True)
        if meno:
            f.delete_rows(nuova + 1 + len(in_fondo), spazio - len(ordine))
        if via is not None:
            if any(isinstance(c.value, str) and c.value.startswith("=") for r in f.iter_rows() for c in r):
                raise AllAI("formule con una colonna in meno")
            q = self.cols[via] + 1
            misure = {k: f.column_dimensions[get_column_letter(k)].width for k in larghe}
            f.delete_cols(q)
            for k in larghe:
                if k > q:
                    f.column_dimensions[get_column_letter(k - 1)].width = misure[k]
        for t in list(f.tables):   # il riquadro «tabella» di Excel vuole le misure giuste, se no il file chiede di essere riparato
            if meno or via is not None:
                del f.tables[t]
        if meno or via is not None:
            f.auto_filter.ref = None
        b = io.BytesIO()
        libro.save(b)
        return b.getvalue()


_TESTO_SEMPRE = re.compile(r"\b(?:cap|tel|telefono|cell|cellulare|cod|codice|iva|iban|fiscale|matricola|ean|isbn)\b")


def un_excel(fogli: list[tuple[str, list, list]]) -> bytes:
    """[(nome, teste, righe)] -> un Excel con i titoli in grassetto, i numeri veri e le colonne larghe giuste."""
    from openpyxl import Workbook
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter
    libro = Workbook()
    libro.remove(libro.active)
    usati = set()
    for nome, teste, righe in fogli:
        n = base = re.sub(r"[\[\]:*?/\\']", " ", str(nome)).strip()[:28] or "Foglio"
        k = 2
        while n.lower() in usati:
            n, k = f"{base[:25]} {k}", k + 1
        usati.add(n.lower())
        f = libro.create_sheet(n)
        f.append([str(t) for t in teste])
        for c in f[1]:
            c.font = Font(bold=True)
        sempre = [bool(_TESTO_SEMPRE.search(piatto(t))) for t in teste]
        for r in righe:
            riga = []
            for k, v in enumerate(r):
                if isinstance(v, str):
                    s = v.strip()
                    if (g := giorno(s)) and not (k < len(sempre) and sempre[k]):
                        v = g
                    elif k < len(sempre) and not sempre[k] and not re.match(r"[-+]?0\d", s) and len(re.sub(r"\D", "", s)) <= 15:
                        v = numero(s) if numero(s) is not None and "%" not in s else s
                        v = int(v) if isinstance(v, float) and v == int(v) else v
                    elif s.startswith("="):
                        v = "'" + s
                riga.append(v if v != "" else None)
            f.append(riga)
            for c, v in zip(f[f.max_row], r):
                if isinstance(c.value, datetime):
                    c.number_format = "dd/mm/yyyy hh:mm" if c.value.hour or c.value.minute else "dd/mm/yyyy"
                elif isinstance(v, str) and "€" in v and isinstance(c.value, (int, float)):
                    c.number_format = '#,##0.00 "€"'
                elif isinstance(c.value, str) and c.value.startswith("="):
                    c.data_type = "s"
        for k in range(1, len(teste) + 1):
            f.column_dimensions[get_column_letter(k)].width = min(50, max([len(str(teste[k - 1])) + 2, *(len(_scritto(c.value)) + 2 for c in f[get_column_letter(k)][1:200])]))
        f.freeze_panes = "A2"
    b = io.BytesIO()
    libro.save(b)
    return b.getvalue()


# ------------------------------------------------------------------------------------------------ capire
_VUOTE = frozenset("il lo la i gli le l un uno una di del dello della dei delle degli a al allo alla ai agli alle in nel nella nelle su sul sulla per con mi me ci ti e ed o favore puoi potresti riesci vorrei voglio grazie jack ok questo questa questi queste quest "
                   "file foglio excel csv xlsx tabella elenco lista dati colonna colonne riga righe tutto tutta tutti tutte fammi fai fammelo fa fare rifallo dimmi dammi trova calcola calcolami mostrami sapere ogni ciascun ciascuno singolo che e' c qui qua ora adesso poi "
                   "vedere vedi mostra far solo soltanto quant quanto quanti quante e sono ha hanno metti mettimi mettilo mettila valore valori voce voci quale qual ordine base secondo euro complessivo complessiva".split())
_GIU = re.compile(r"\b(?:decrescente|discendente|dal(?:la|le|l|lo)? (?:\w+ )?piu (?:grand[ei]|alt[oaie]|recent[ei]|car[oaie]|nuov[oaie])(?: (?:al|alla|alle|agli|all)(?: piu)? \w+)?|dalla z(?: alla a)?|al contrario|prima (?:i|le|il|la|gli|l)? ?piu (?:alt[ie]|grand[ei]|recent[ei]|car[ie]))\b")
_SU = re.compile(r"\b(?:crescente|ascendente|dal(?:la|le|l|lo)? (?:\w+ )?piu (?:piccol[oaie]|bass[oaie]|vecchi[oaie]?|economic\w+|antic\w+)(?: (?:al|alla|alle|agli|all)(?: piu)? \w+)?|dalla a(?: alla z)?|prima (?:i|le|il|la|gli|l)? ?piu (?:bass[ie]|piccol[ie]|vecch\w+|economic\w+))\b")
_ORDINA = re.compile(r"\b(?:ri)?ordina\w*\b|\bmett\w* in ordine\b|\bin ordine\b")
_DOPPI = re.compile(r"\b(?:togli|elimina|cancella|leva|rimuovi)\w* (?:tutti )?(?:i |le )?(?:righe )?(?:doppion[ei]|duplicat[ei]|doppie|ripetut[ei]|uguali)\b|\bsenza (?:doppioni|duplicati)\b")
_CI_SONO_DOPPI = re.compile(r"\b(?:ci sono|trova\w*|cerca\w*|quali sono|quanti) (?:i |le |dei |delle )?(?:righe )?(?:doppion[ei]|duplicat[ei]|doppie)\b")
_FA = (("media", re.compile(r"\bmedi[ae]\b|\bin media\b")), ("massimo", re.compile(r"\b(?:massim[oa]|piu alt[oa]|piu car[oa]|piu grande|maggiore)\b")), ("minimo", re.compile(r"\b(?:minim[oa]|piu bass[oa]|piu economic[oa]|piu piccol[oa]|minore)\b")),
       ("totale", re.compile(r"\b(?:somm\w+|total[ei]|quanto (?:fa|viene|fanno|vengono|(?:ho|hai|ha|abbiamo|hanno) (?:speso|incassato|venduto|pagato|guadagnato|fatturato)))\b")))
_CHI = re.compile(r"\b(?:chi (?:e che )?|(?:qual e (?:il |la |l )?|quale |che )(\w+) (?:che )?)(?:ha|hanno) (?:speso|incassato|venduto|pagato|guadagnato|fatturato|comprato) (?:di )?(piu|meno)\b(?: di tutti)?")
_QUANTI = re.compile(r"\bquant[ei] (\w+)(?: (?:divers[ie]|different[ie]|unic[ih]e?))?(?: (?:ci sono|ho|abbiamo))?\b|\bconta\w*(?: le righe)?(?= per )|\bconta\w* quante volte (?:c e|compare|ci sono)?|\bquante volte (?:c e|compare|ci sono)")
_RINOMINA = re.compile(r"(?i)\b(?:rinomina|chiama|cambia (?:il )?nome (?:al)?la?)\s+(?:la\s+)?colonna\s+[«\"“']?(.{1,40}?)[»\"”']?\s+(?:in|con)\s+[«\"“']?(.{1,40}?)[»\"”']?[.!]?$")
_EVIDENZIA = re.compile(r"\b(?:evidenzia|colora|segna)\w* (?:i |le )?(?:righe )?(?:doppion[ei]|duplicat[ei]|doppie)\b(?: in giallo)?")
_RIGHE_VUOTE = re.compile(r"\b(?:togli|elimina|cancella|leva|rimuovi)\w* (?:tutte )?(?:le )?righe (?:vuote|bianche)\b")
_CONTA = re.compile(r"\bquant[ei] (?:righe|voci|record|element[oi])\b(?: (?:ci sono|ha|sono|contiene))?|\bconta\w* le righe\b")
_GRAFICO = re.compile(r"\bgrafic[oi]\b(?: (?:a |in )?(torta|linee|barre|linea|barra|colonne|istogramma))?|\b(torta|istogramma)\b")
_FILTRA = re.compile(r"\b(?:filtra\w*|tien\w* solo|lascia\w* solo|solo|estra\w+(?: solo)?)\b")
_PER = re.compile(r"\b(?:divis[oaie] )?per (?:(?:ogni|ciascun|ciascuna|singol[oa]) )?")
_DIVIDI = re.compile(r"\b(?:dividi\w*|separa\w*|spezza\w*)\b(?: in (?:tanti )?(?:piu |diversi )?file(?: divers[ie])?)?|\bun (?:file|excel) per (?:ogni )?")
_UN_FOGLIO_PER = re.compile(r"\bun foglio per (?:ogni |ciascun |ciascuna )?|\bin fogli divers[ie]\b")
_TOGLI_COL = re.compile(r"\b(?:togli|elimina|cancella|leva|rimuovi)\w* (?:la colonna|le colonne)\b")
_IN_CSV, _IN_EXCEL = re.compile(r"\b(?:in|un|come|formato) csv\b"), re.compile(r"\b(?:in|un|come|formato|a) (?:file |foglio )?(?:excel|xlsx)\b")
_UNISCI = re.compile(r"\bunisci\w*|\bmett\w* insieme\b|\buno solo\b|\bun (?:solo|unico) (?:file|excel|foglio|elenco)\b|\baccorpa\w*")
_CONFRONTA = re.compile(r"\bconfronta\w*|\bdifferenz[ae]\b|\bcosa (?:e )?cambia\w*|\bcos e cambiato\b|\bcosa e cambiato\b|\bchi manca\b|\bcosa manca\b")
_TUTTI = (_ORDINA, _DOPPI, _CI_SONO_DOPPI, *(r for _n, r in _FA), _CONTA, _GRAFICO, _FILTRA, _DIVIDI, _UN_FOGLIO_PER, _TOGLI_COL, _IN_CSV, _IN_EXCEL, _CHI, _QUANTI, _RINOMINA, _EVIDENZIA, _RIGHE_VUOTE)
_PAROLE_DOCX = re.compile(r"\bquante parole\b|\bconta\w* le parole\b|\bquanto e lungo\b(?= *(?:$|il |questo |documento|file|testo))")
_CAMBIA = re.compile(r"(?i)^(?:per favore )?(?:sostituisci|cambia|rimpiazza|metti)\s+(?:la parola |il nome |ogni |tutti i |tutte le )?[«\"“']?([^«»\"“”]{2,60}?)[»\"”']?\s+(?:con|in|al posto di)\s+[«\"“']?([^«»\"“”]{1,60}?)[»\"”']?(?:\s+(?:dappertutto|ovunque|in tutto il (?:documento|testo|file)))?[.!]?$")


def chiesto(testo: str, t: str, fini: list[str]) -> dict | None:
    """Solo se sembra una cosa da fare qui: se lo e' davvero si sa guardando le colonne (`foglio`)."""
    if len(t) > 140 or re.search(r"\b(?:come (?:si|faccio|posso|fare)|perche|traduc\w+|riassum\w+|spieg\w+|non|formula|grassetto)\b", t):
        return None
    if all(f in ("xlsx", "csv") for f in fini):
        if any(r.search(t) for r in ((_UNISCI, _CONFRONTA) if len(fini) > 1 else _TUTTI)):
            return {"azione": "foglio", "testo": testo}
    elif fini == ["docx"]:
        if re.search(r"\b(?:in|un|come|formato) pdf\b", t) and not [p for p in piatto(t).split() if p not in _VUOTE and not re.match(r"(?:pdf|word|docx?|documento|formato|trasform|convert|salva|esport|pass|cambia|port|fanne|farne|come)", p)]:
            return {"azione": "word_pdf"}
        if _PAROLE_DOCX.search(t) or re.match(r"\s*(?:sostituisci|cambia|rimpiazza)\b", t) and _CAMBIA.match(" ".join(testo.split())):
            return {"azione": "word_testo", "testo": testo}
    return None


def _mod():
    from . import file_allegati
    return file_allegati


def _avanza(t: str, *usate: str) -> None:
    """Se resta una parola che non si e' usata, la richiesta dice altro: all'AI."""
    for u in sorted(filter(None, usate), key=len, reverse=True):
        t = re.sub(rf"\b{re.escape(u)}\b", " ", t, count=1)
    if resto := [p for p in t.split() if p not in _VUOTE]:
        raise AllAI("resta " + " ".join(resto)[:60])


def _esce(tav: Tavola, dati: bytes, suffisso: str) -> tuple[str, str, bytes]:
    F = _mod()
    return (f"{F._nome(tav.nome)} {suffisso}".strip() + (".xlsx" if tav.excel else ".csv"), XLSX if tav.excel else "text/csv", dati)


def _perso(tav: Tavola) -> str:
    return f" Attento: {' e '.join(tav.perde)} che c'erano nel file non passano in quello nuovo." if getattr(tav, "perde", None) else ""


def _quale_foglio(tav: Tavola) -> str:
    return f" (dal foglio «{tav.foglio}»: ce ne sono {len(tav.fogli)})" if tav.excel and len(tav.fogli) > 1 else ""


def _righe(n: int) -> str:
    return f"{cifra(n)} {'riga' if n == 1 else 'righe'}"


def _ordina(tav: Tavola, t: str) -> tuple[list, str]:
    m, giu, su = _ORDINA.search(t), _GIU.search(t), _SU.search(t)
    alfa = re.search(r"\balfabetic[oa](?:mente)?\b", t)
    resto = t
    for x in (m, giu, su, alfa):
        resto = resto.replace(x[0], " ", 1) if x else resto
    preso = tav.quale(resto)
    if preso:
        c, usata = preso
    else:
        c, usata = (next((k for k in range(len(tav.teste)) if not tav.di_numeri(k) and not tav.di_date(k) and not tav._codice(k)), None) if alfa
                    else tav.unica(tav.di_date) if re.search(r"recent|vecchi|nuov|antic", t) else tav.unica(tav.di_numeri) if giu or su else None), ""
        if c is None:
            raise AllAI("per quale colonna")
    _avanza(resto, usata, "per", "cronologico" if tav.di_date(c) else "")
    data, num = tav.di_date(c), tav.di_numeri(c) or all(numero(v) is not None for v in tav.pieni(c))

    def chiave(k):
        v = tav.righe[k][c]
        return (giorno(v) if data else numero(v) if num else piatto(v)) if v is not None and str(v).strip() else None
    buone = [k for k in range(len(tav.righe)) if chiave(k) is not None]
    vuote = [k for k in range(len(tav.righe)) if chiave(k) is None]   # senza valore: in fondo, mai perse
    buone.sort(key=chiave, reverse=bool(giu))
    come = ("dal più recente" if giu else "dal più vecchio") if data else ("dal più grande al più piccolo" if giu else "dal più piccolo al più grande") if num else ("dalla Z alla A" if giu else "dalla A alla Z")
    extra = f" {_righe(len(vuote)).capitalize()} senza {'una data' if data else 'un valore'} leggibile in quella colonna: {'è' if len(vuote) == 1 else 'sono'} in fondo." if vuote else ""
    return [_esce(tav, tav.riscritta(buone + vuote), "ordinato")], f"Ordinate {_righe(len(tav.righe))} per «{tav.teste[c]}», {come}{_quale_foglio(tav)}.{extra}{_perso(tav)}"


def _uguale(v) -> str:
    n = numero(v)
    return str(round(n, 6)) if n is not None and not re.match(r"0\d", str(v)) else _scritto(giorno(v)) if giorno(v) else piatto(v) if "@" not in str(v) else str(v).strip().lower()


def _doppioni(tav: Tavola, t: str) -> tuple[list, str]:
    solo_dire = _CI_SONO_DOPPI.search(t) and not _DOPPI.search(t)
    m = _CI_SONO_DOPPI.search(t) if solo_dire else _DOPPI.search(t)
    resto = re.sub(r"\b(?:stess[oaie]|guardando|in base|hanno|con)\b", " ", t.replace(m[0], " ", 1))
    preso = tav.quale(resto)
    _avanza(resto, preso[1] if preso else "")
    visti, tieni, via = {}, [], []
    for k, r in enumerate(tav.righe):
        chi = _uguale(r[preso[0]]) if preso else tuple(map(_uguale, r))
        if chi and chi in visti:
            via.append((k, visti[chi]))
        else:
            visti[chi] = k
            tieni.append(k)
    per = f" guardando «{tav.teste[preso[0]]}»" if preso else " (righe uguali in tutto)"
    if not via:
        vicini = "" if preso else _quasi_doppi(tav)
        return [], f"Non ci sono doppioni{per}: le righe sono {cifra(len(tav.righe))}.{vicini}"
    quali = "; ".join(f"riga {tav.dove[k] + 1} come la {tav.dove[p] + 1}" for k, p in via[:8]) + ("…" if len(via) > 8 else "")
    if solo_dire:
        return [], f"Sì: **{_righe(len(via))} {'ripetuta' if len(via) == 1 else 'ripetute'}**{per}: {quali}. Se vuoi le tolgo."
    return [_esce(tav, tav.riscritta(tieni), "senza doppioni")], f"{'Tolta una riga ripetuta' if len(via) == 1 else f'Tolte {_righe(len(via))} ripetute'}{per}, ne restano {cifra(len(tieni))}{_quale_foglio(tav)}. {'Era' if len(via) == 1 else 'Erano'}: {quali}.{_perso(tav)}"


def _quasi_doppi(tav: Tavola) -> str:
    for c, nome in enumerate(tav.teste):
        if re.search(r"\b(?:nome|cliente|email|mail|ragione|codice|telefono|prodotto|articolo)\b", piatto(nome)) and (n := sum(q - 1 for v, q in Counter(map(_uguale, tav.pieni(c))).items() if q > 1)):
            return f" Però in «{nome}» {'un valore torna' if n == 1 else f'{n} valori tornano'} più di una volta: se vuoi tolgo quelle righe, dimmi «togli i doppioni per {nome.lower()}»."
    return ""


_MESE = re.compile(rf"\b(?:(?:di|a|ad|in|nel mese di|del mese di|da) )?({'|'.join(MESI)})(?: (?:del )?(20\d\d))?\b|\b(?:del|nel|anno|nell anno) (20\d\d)\b")
_SOGLIA = re.compile(r"\b(?:(sopra|oltre|superior\w*|maggior\w*|piu (?:di|grand[ei] di|alt[ie] di)|almeno|da almeno)|(sotto|inferior\w*|minor\w*|meno di|piu (?:bass[ie]|piccol[ie]) di|al massimo|fino a))(?: (?:a|ai|i|di|agli|gli|il|ad))? (\d[\d.,]*)(?: ?(?:€|euro))?")


def _condizioni(tav: Tavola, t: str, crudo: str) -> tuple[list[int], str, str]:
    """(righe che vanno bene, quel che resta della frase, come si dice): «Verdolini», «di marzo», «sopra 100»."""
    buone, detto = list(range(len(tav.righe))), []
    senza = "".join(c for c in unicodedata.normalize("NFD", crudo.lower()) if not unicodedata.combining(c))
    if m := _SOGLIA.search(senza):
        n = numero(m[3].rstrip(".,"))
        if n is None:
            raise AllAI("che numero")
        t = re.sub(r"\b" + re.escape(piatto(m[0])) + r"\b", " ", t, count=1)
        c = _valore(tav, t)[0]
        pari = re.search(r"almeno|al massimo|fino a", m[0])
        va = (lambda x: x > n or pari and x == n) if m[1] else (lambda x: x < n or pari and x == n)
        buone = [k for k in buone if (x := numero(tav.righe[k][c])) is not None and va(x)]
        detto.append(f"«{tav.teste[c]}» {'almeno' if m[1] and pari else 'sopra' if m[1] else 'al massimo' if pari else 'sotto'} {cifra(n)}")
    if (m := _MESE.search(t)) and not any(m[1] and m[1] in {piatto(_scritto(v)) for v in tav.pieni(c)} for c in range(len(tav.teste))):
        c = tav.unica(tav.di_date)
        mese, anno = MESI.index(m[1]) + 1 if m[1] else 0, int(m[2] or m[3] or 0)
        buone = [k for k in buone if (g := giorno(tav.righe[k][c])) and (not mese or g.month == mese) and (not anno or g.year == anno)]
        anni = sorted({giorno(tav.righe[k][c]).year for k in buone})
        t = t.replace(m[0], " ", 1)
        detto.append(f"{m[1] or ''} {anno or ' e '.join(map(str, anni))}".strip())
    interi, pezzi = [], {}
    for c in range(len(tav.teste)):
        if tav.di_numeri(c) or tav.di_date(c):
            continue
        for v in {piatto(_scritto(x)) for x in tav.pieni(c)}:
            if len(v) < 2 or v in _VUOTE:
                continue
            if re.search(rf"\b{re.escape(v)}\b", t):
                interi.append((c, v))
            for p in v.split():
                if len(p) > 2 and not p.isdigit():
                    pezzi.setdefault(p, set()).add((c, v))
    if interi:
        interi = [x for x in interi if not any(x is not y and re.search(rf"\b{re.escape(x[1])}\b", y[1]) and x[1] != y[1] for y in interi)]
    else:
        interi = [next(iter(chi)) for p in t.split() if len(chi := pezzi.get(p, ())) == 1]
        if any(len(pezzi.get(p, ())) > 1 for p in t.split() if p not in _VUOTE and not tav.quale(p)):
            raise AllAI("quale dei due")
    per_colonna = {}
    for c, v in dict.fromkeys(interi):
        per_colonna.setdefault(c, []).append(v)
    if any(v in vv for c, vs in per_colonna.items() for v in vs for d, vv in per_colonna.items() if d != c):
        q = tav.quale(t)   # lo stesso valore in due colonne: vale quella nominata
        if not q or q[0] not in per_colonna:
            raise AllAI("quale colonna")
        per_colonna = {q[0]: per_colonna[q[0]]}
    for c, vs in per_colonna.items():
        buone = [k for k in buone if piatto(_scritto(tav.righe[k][c])) in vs]
        detto.append(f"«{tav.teste[c]}» = " + " o ".join(next(_scritto(x) for x in tav.pieni(c) if piatto(_scritto(x)) == v) for v in vs))
        for v in vs:
            t = re.sub(r"\b(?:" + "|".join(map(re.escape, [v, *v.split()])) + r")\b", " ", t)
    return buone, " ".join(t.split()), ", ".join(detto)


def _valore(tav: Tavola, t: str, soldi: bool = False) -> tuple[int, str]:
    """La colonna dei numeri di cui si parla, e le parole che la nominano."""
    if preso := tav.quale(t, tav.di_numeri):
        return preso
    q = [c for c in range(len(tav.teste)) if tav.di_numeri(c)]
    if len(q) > 1 and (e := [c for c in q if tav.in_euro(c)]) and (soldi or len(e) == 1 and "euro" in t):
        q = [c for c in e if re.search(r"\b(?:totale|importo)\b", piatto(tav.teste[c]))] or e
    if len(q) != 1:
        raise AllAI("quale colonna")
    return q[0], ""


def _parte(tav: Tavola, buone: list[int]) -> Tavola:
    """La stessa tabella con meno righe, solo per contarci."""
    if not buone:
        raise _mod().Errore("nel foglio non c'è nessuna riga così.")
    p = copy.copy(tav)
    p.righe, p.dove = [tav.righe[k] for k in buone], [tav.dove[k] for k in buone]
    return p


def _gruppi(tav: Tavola, c: int, v: int, periodo: str) -> OrderedDict:
    fuori = OrderedDict()
    for r in tav.righe:
        if periodo:
            g = giorno(r[c])
            nome, ordine = ("senza data", (9999, 0)) if not g else (f"{MESI[g.month - 1][:3]} {g.year}", (g.year, g.month)) if periodo == "mese" else (str(g.year), (g.year, 0))
        else:
            nome = " ".join(_scritto(r[c]).split()) or "(vuoto)"
            ordine = None
        chi = nome if periodo else piatto(nome)
        fuori.setdefault(chi, [nome, ordine, []])[2].append(numero(r[v]) if v is not None else 1)
    voci = list(fuori.values())
    return OrderedDict((n, [x for x in val if x is not None]) for n, _o, val in (sorted(voci, key=lambda x: x[1]) if periodo else voci))


def _per_chi(tav: Tavola, t: str) -> tuple[int, str, str] | None:
    """«per cliente», «per mese»: (colonna, parole, periodo)."""
    if not (m := _PER.search(t)):
        return None
    dopo = t[m.end():]
    if p := re.match(r"(mese|mesi|anno|anni)\b", dopo):
        if (c := tav.quale(p[0], lambda k: not tav.di_date(k))) is None:
            return tav.unica(tav.di_date), m[0] + p[0], "mese" if p[0][0] == "m" else "anno"
        return c[0], m[0] + p[0], ""
    if (q := tav.quale(" ".join(dopo.split()[:4]))) and dopo.startswith(q[1]):
        return q[0], m[0] + q[1], ""
    raise AllAI("per che cosa")


def _conto(tav: Tavola, t: str, crudo: str) -> tuple[list, str]:
    che, r = next((n, r) for n, r in _FA if r.search(t))
    resto = r.sub(" ", t)   # «quanto fa il totale» lo dice due volte
    chi = _per_chi(tav, resto)
    if chi:
        resto = resto.replace(chi[1].strip(), " ", 1)
    buone, resto, solo = _condizioni(tav, resto, crudo)
    v, usata = _valore(tav, resto, bool(re.search(r"\bquanto (?:ho|hai|ha|abbiamo|hanno)\b", t)))
    _avanza(resto, usata, *piatto(tav.nome).split())
    tav = _parte(tav, buone) if solo else tav
    euro = tav.in_euro(v)
    fa = {"totale": sum, "media": lambda x: sum(x) / len(x), "massimo": max, "minimo": min}[che]
    nome = {"totale": "Totale", "media": "Media", "massimo": "Massimo", "minimo": "Minimo"}[che]
    tutti = [numero(x) for x in tav.colonna(v)]
    buoni = [x for x in tutti if x is not None]
    if not buoni:
        raise AllAI("senza numeri")
    strane = [tav.dove[k] + 1 for k, x in enumerate(tutti) if x is None and str(tav.righe[k][v] or "").strip()]
    nota = f" Non ho contato {'la riga' if len(strane) == 1 else 'le righe'} {', '.join(map(str, strane[:8]))}{'…' if len(strane) > 8 else ''}: lì non c'è un numero." if strane else ""
    solo = f" Solo {solo}." if solo else ""
    vuote = sum(x is None for x in tutti) - len(strane)
    nota += f" {_righe(vuote).capitalize()} senza valore." if vuote else ""
    if not chi:
        quale = ""
        if che in ("massimo", "minimo"):
            dove = [k for k, x in enumerate(tutti) if x == fa(buoni)]
            etichetta = next((c for c in range(len(tav.teste)) if c != v and not tav.di_numeri(c) and not tav._codice(c) and not tav.di_date(c)), None)
            quale = ": " + ", ".join((_scritto(tav.righe[k][etichetta]) + f" (riga {tav.dove[k] + 1})") if etichetta is not None else f"riga {tav.dove[k] + 1}" for k in dove[:5]) + ("…" if len(dove) > 5 else "")
        return [], f"{nome} di «{tav.teste[v]}»: **{cifra(fa(buoni), euro)}**{quale}, su {_righe(len(buoni))}{_quale_foglio(tav)}.{solo}{nota}"
    g = [(n, fa(x)) for n, x in _gruppi(tav, chi[0], v, chi[2]).items() if x]
    if not chi[2]:
        g.sort(key=lambda x: -x[1])
    righe = "\n".join(f"| {n.replace('|', '/')} | {cifra(x, euro)} |" for n, x in g[:25])
    resto_detto = f"\n\nSono {len(g)} in tutto: qui i primi 25, nel file ci sono tutti." if len(g) > 25 else ""
    fondo = f"\n\n{nome} di tutto: **{cifra(fa(buoni), euro)}**, su {_righe(len(buoni))}.{solo}{nota}"
    tab = f"{nome} di «{tav.teste[v]}» per {chi[2] or tav.teste[chi[0]].lower()}{_quale_foglio(tav)}:\n\n| {(chi[2] or tav.teste[chi[0]]).capitalize()} | {nome} |\n|---|---:|\n{righe}{resto_detto}{fondo}"
    file = [(f"{_mod()._nome(tav.nome)} {che} per {piatto(chi[2] or tav.teste[chi[0]])}.xlsx", XLSX, un_excel([(nome, [chi[2].capitalize() or tav.teste[chi[0]], nome], [[n, round(x, 2)] for n, x in g])]))] if len(g) > 25 else []
    return file, tab


def _grafico(tav: Tavola, t: str, crudo: str) -> tuple[list, str]:
    from . import da_stampare
    m = _GRAFICO.search(t)
    resto = t.replace(m[0], " ", 1)
    if x := re.search(r"\ba (torta|linee|barre|colonne)\b", resto):
        resto = resto.replace(x[0], " ", 1)
    detto = (x[1] if x else "") or m[1] or m[2] or ""
    chi = _per_chi(tav, resto)
    if chi:
        resto = resto.replace(chi[1].strip(), " ", 1)
    buone, resto, solo = _condizioni(tav, resto, crudo)
    v, usata = _valore(tav, resto)
    _avanza(resto, usata, "andamento", *piatto(tav.nome).split())
    tav = _parte(tav, buone) if solo else tav
    c = chi[0] if chi else next((k for k in range(len(tav.teste)) if k != v and not tav.di_numeri(k)), None)
    if c is None:
        raise AllAI("senza nomi")
    g = [(n, sum(x)) for n, x in _gruppi(tav, c, v, chi[2] if chi else "").items() if x]
    tipo = "torta" if "torta" in detto else "linee" if "line" in detto or not detto and (chi and chi[2] or tav.di_date(c)) else "barre"
    if tipo == "barre" and not (chi and chi[2]):
        g.sort(key=lambda x: -x[1])
    tagliate = 0
    if len(g) > 20 and tipo != "linee":
        tagliate = len(g) - 19
        g = [*g[:19], ("Altri", sum(x for _n, x in g[19:]))]
    if not 2 <= len(g) <= 60:
        raise AllAI("troppe voci")
    titolo = f"{tav.teste[v]} per {chi[2] or tav.teste[c].lower()}" if chi else tav.teste[v]
    png = da_stampare.grafico(g, tipo, titolo, "€" if tav.in_euro(v) else "")
    alto, basso = max(g, key=lambda x: x[1]), min(g, key=lambda x: x[1])
    euro = tav.in_euro(v)
    return [(f"{titolo}.png", "image/png", png)], f"Il più alto è {alto[0]} con {cifra(alto[1], euro)}, il più basso {basso[0]} con {cifra(basso[1], euro)}. In tutto {cifra(sum(x for _n, x in g), euro)}{_quale_foglio(tav)}.{f' Solo {solo}.' if solo else ''}" + (
        f" I {tagliate} più piccoli stanno insieme in «Altri»." if tagliate else "")


def _filtra(tav: Tavola, t: str, crudo: str) -> tuple[list, str]:
    resto = re.sub(r"\b(?:quell[ieoa]|dove|uguale|hanno|con|di|da)\b", " ", t.replace(_FILTRA.search(t)[0], " ", 1)) if not _MESE.search(t) else t.replace(_FILTRA.search(t)[0], " ", 1)
    buone, resto, detto = _condizioni(tav, resto, crudo)
    if not detto:
        raise AllAI("quale valore")
    nominata = tav.quale(resto)
    _avanza(resto, nominata[1] if nominata else "", "quelli", "quelle", *piatto(tav.nome).split())
    if not buone:
        raise _mod().Errore(f"nel foglio non c'è nessuna riga così ({detto}).")
    nome = re.sub(r"^.*= |\s*\([^()]*\)", "", re.sub(r"[«»]", "", detto))[:40]
    return [_esce(tav, tav.riscritta(buone), nome)], f"{_righe(len(buone)).capitalize()} su {cifra(len(tav.righe))}: {detto}{_quale_foglio(tav)}.{_perso(tav)}"


def _chi_di_piu(tav: Tavola, t: str, crudo: str) -> tuple[list, str]:
    m = _CHI.search(t)
    buone, resto, solo = _condizioni(tav, t.replace(m[0], " ", 1), crudo)
    nomi = [c for c in range(len(tav.teste)) if not tav.di_numeri(c) and not tav.di_date(c) and not tav._codice(c)]
    c = q[0] if m[1] and (q := tav.quale(m[1])) else next((c for c in nomi if re.search(r"\b(?:cliente|nome|cognome|venditore|agente|fornitore|persona|ragione)\b", piatto(tav.teste[c]))), None) if not m[1] else None
    if c is None:
        raise AllAI("chi")
    v, usata = _valore(tav, resto, True)
    _avanza(resto, usata)
    tav = _parte(tav, buone) if solo else tav
    g = sorted(((n, sum(x)) for n, x in _gruppi(tav, c, v, "").items() if x), key=lambda x: -x[1] if m[2] == "piu" else x[1])
    euro = tav.in_euro(v)
    return [], f"**{g[0][0]}**, con {cifra(g[0][1], euro)}{_quale_foglio(tav)}." + (f" Poi {' e '.join(f'{n} ({cifra(x, euro)})' for n, x in g[1:3])}." if len(g) > 1 else "") + (f" Solo {solo}." if solo else "")


def _quanti(tav: Tavola, t: str, crudo: str) -> tuple[list, str]:
    """«Quanti clienti ci sono?», «quante vendite per cliente?», «quante volte c'e' Verdolini?»."""
    m = _QUANTI.search(t)
    resto = t.replace(m[0], " ", 1)
    chi = _per_chi(tav, resto)
    if chi:
        resto = resto.replace(chi[1].strip(), " ", 1)
    buone, resto, solo = _condizioni(tav, resto, crudo)
    cosa = m[1] or ""
    righe_dette = cosa in ("volte", "righe", "voci", "record", "ordini", "vendite", "fatture", "spese") or not cosa or cosa[:-1] in piatto(tav.nome)
    _avanza(resto)
    parte = _parte(tav, buone) if solo else tav
    extra = f" Solo {solo}." if solo else ""
    if chi:
        if not righe_dette:
            raise AllAI("che cosa contare")
        g = [(n, len(x)) for n, x in _gruppi(parte, chi[0], None, chi[2]).items()]
        g = g if chi[2] else sorted(g, key=lambda x: -x[1])
        if len(g) > 40:
            raise AllAI("troppi gruppi")
        testa = (chi[2] or tav.teste[chi[0]]).capitalize()
        return [], f"| {testa} | Quante |\n|---|---:|\n" + "\n".join(f"| {n.replace('|', '/')} | {cifra(x)} |" for n, x in g) + f"\n\nIn tutto {_righe(len(parte.righe))}{_quale_foglio(tav)}.{extra}"
    if cosa and (q := tav.quale(cosa)):
        diversi = list(OrderedDict.fromkeys(_uguale(v) for v in parte.pieni(q[0])))
        nomi = {_uguale(v): _scritto(v) for v in reversed(parte.pieni(q[0]))}
        return [], f"**{cifra(len(diversi))}** {'valore diverso' if len(diversi) == 1 else 'valori diversi'} in «{tav.teste[q[0]]}», su {_righe(len(parte.righe))}{_quale_foglio(tav)}: {', '.join(nomi[v] for v in diversi[:12])}{'…' if len(diversi) > 12 else ''}.{extra}"
    if not righe_dette or not solo and cosa not in ("righe", "voci", "record"):
        raise AllAI("che cosa contare")
    return [], f"**{_righe(len(parte.righe)).capitalize()}** su {cifra(len(tav.righe))}{_quale_foglio(tav)}.{extra}"


def _rinominata(tav: Tavola, crudo: str) -> tuple[list, str]:
    m = _RINOMINA.search(" ".join(crudo.split()))
    q = tav.quale(piatto(m[1]))
    if not q:
        raise AllAI("quale colonna")
    nuovo, r, c = m[2].strip(), tav.testa, tav.cols[q[0]]
    if tav.excel:
        from openpyxl import load_workbook
        libro = load_workbook(io.BytesIO(tav.dati))
        f = libro[tav.foglio]
        if f.tables:
            raise AllAI("tabella di Excel")
        f.cell(r + 1, c + 1).value = nuovo
        b = io.BytesIO()
        libro.save(b)
        dati = b.getvalue()
    else:
        tav._griglia[r][c] = nuovo
        dati = tav._csv_riscritto(list(range(len(tav.righe))), None)
    return [_esce(tav, dati, "")], f"La colonna «{tav.teste[q[0]]}» adesso si chiama «{nuovo}»{_quale_foglio(tav)}.{_perso(tav)}"


def _evidenziati(tav: Tavola, t: str) -> tuple[list, str]:
    if not tav.excel:
        raise _mod().Errore("un CSV non tiene i colori: chiedimi prima di farne un Excel.")
    from openpyxl import load_workbook
    from openpyxl.styles import PatternFill
    resto = t.replace(_EVIDENZIA.search(t)[0], " ", 1)
    q = tav.quale(resto)
    _avanza(resto, q[1] if q else "")
    chi = [_uguale(r[q[0]]) if q else tuple(map(_uguale, r)) for r in tav.righe]
    volte = Counter(chi)
    doppie = [k for k, x in enumerate(chi) if x and volte[x] > 1]
    if not doppie:
        return [], f"Non ci sono doppioni{f' guardando «{tav.teste[q[0]]}»' if q else ' (righe uguali in tutto)'}: non c'è niente da evidenziare.{'' if q else _quasi_doppi(tav)}"
    libro = load_workbook(io.BytesIO(tav.dati))
    for k in doppie:
        for c in tav.cols:
            libro[tav.foglio].cell(tav.dove[k] + 1, c + 1).fill = PatternFill("solid", fgColor="FFF2A8")
    b = io.BytesIO()
    libro.save(b)
    return [_esce(tav, b.getvalue(), "evidenziato")], f"In giallo {_righe(len(doppie))} che si ripetono{f' guardando «{tav.teste[q[0]]}»' if q else ''}{_quale_foglio(tav)}. Non ho tolto niente.{_perso(tav)}"


def _dividi_per(tav: Tavola, t: str) -> tuple[list, str]:
    fogli = _UN_FOGLIO_PER.search(t)
    resto = t.replace(fogli[0], " ", 1) if fogli else t
    if m := _DIVIDI.search(resto):
        resto = resto.replace(m[0], " ", 1)
    if not (q := tav.quale(resto)):
        raise AllAI("per quale colonna")
    _avanza(resto, q[1], "base")
    gruppi = OrderedDict()
    for k, r in enumerate(tav.righe):
        n = " ".join(_scritto(r[q[0]]).split()) or "senza " + tav.teste[q[0]].lower()
        gruppi.setdefault(piatto(n), [n, []])[1].append(k)
    if not 2 <= len(gruppi) <= 60:
        raise _mod().Errore(f"in «{tav.teste[q[0]]}» c'è {'un valore solo' if len(gruppi) < 2 else f'troppa roba diversa ({len(gruppi)} valori)'}: non si divide per quella colonna.")
    detto = ", ".join(f"{n} ({len(k)})" for n, k in list(gruppi.values())[:12]) + ("…" if len(gruppi) > 12 else "")
    if fogli:
        return [(f"{_mod()._nome(tav.nome)} diviso.xlsx", XLSX, un_excel([(n, tav.teste, [tav.righe[k] for k in ks]) for n, ks in gruppi.values()]))], f"Un foglio per ogni «{tav.teste[q[0]]}», {len(gruppi)} in tutto: {detto}."
    return [_esce(tav, tav.riscritta(ks), "- " + re.sub(r'[\\/:*?"<>|]', " ", n)[:40]) for n, ks in gruppi.values()], f"Un file per ogni «{tav.teste[q[0]]}»: {detto}.{_perso(tav)}"


def _converti(tav: Tavola, verso_csv: bool, t: str) -> tuple[list, str]:
    F = _mod()
    _avanza(re.sub(r"\b(?:trasform|convert|salva|cambia|passa|esporta|apri|port|mett)\w*\b|\b(?:formato|file|come)\b", " ", (_IN_CSV if verso_csv else _IN_EXCEL).sub(" ", t)))
    if verso_csv == (not tav.excel):
        raise F.Errore(f"«{tav.nome}» è già un {'CSV' if verso_csv else 'Excel'}.")
    if not verso_csv:
        return [(f"{F._nome(tav.nome)}.xlsx", XLSX, un_excel([("Dati", tav.teste, [*tav.righe, *([(tav._griglia[i] + [None] * 99)[c] for c in tav.cols] for i in tav.totali)])]))], f"Ecco l'Excel: {_righe(len(tav.righe))} e {len(tav.teste)} colonne, coi numeri e le date veri."
    b = io.StringIO()
    w = csv.writer(b, delimiter=";", lineterminator="\r\n")
    for r in tav._griglia:
        w.writerow([_scritto(v) for v in r])
    return [(f"{F._nome(tav.nome)}.csv", "text/csv", b.getvalue().encode("utf-8-sig"))], f"Ecco il CSV, con il punto e virgola: {_righe(len(tav.righe))}{_quale_foglio(tav)}. Colori e formule non ci stanno, restano i valori."


def _insieme(tavole: list[Tavola], t: str) -> tuple[list, str]:
    prima = [piatto(x) for x in tavole[0].teste]
    if any(sorted(map(piatto, x.teste)) != sorted(prima) for x in tavole[1:]):
        raise AllAI("colonne diverse")
    righe = [[r[[piatto(x) for x in tav.teste].index(n)] for n in prima] for tav in tavole for r in tav.righe]
    doppie = len(righe) - len({tuple(map(_uguale, r)) for r in righe})
    detto = " + ".join(f"«{x.nome}» ({cifra(len(x.righe))})" for x in tavole)
    return [("Uniti.xlsx", XLSX, un_excel([("Dati", tavole[0].teste, righe)]))], f"Un elenco solo di {_righe(len(righe))}: {detto}." + (f" {_righe(doppie).capitalize()} {'è' if doppie == 1 else 'sono'} ripetut{'a' if doppie == 1 else 'e'}: se vuoi dimmi «togli i doppioni»." if doppie else "")


def _a_confronto(tavole: list[Tavola], t: str) -> tuple[list, str]:
    a, b = tavole
    ta, tb = [piatto(x) for x in a.teste], [piatto(x) for x in b.teste]
    comuni = [x for x in ta if x in tb]
    chiavi = [x for x in comuni if not any(v is None or not str(v).strip() for v in a.colonna(ta.index(x)) + b.colonna(tb.index(x)))
              and all(len({_uguale(v) for v in tav.colonna(i)}) == len(tav.righe) for tav, i in ((a, ta.index(x)), (b, tb.index(x))))]
    if not chiavi:
        raise AllAI("senza una colonna che distingue le righe")
    k = max(chiavi, key=lambda x: (len({_uguale(v) for v in a.colonna(ta.index(x))} & {_uguale(v) for v in b.colonna(tb.index(x))}), -ta.index(x)))
    ra, rb = ({_uguale(r[tt.index(k)]): r for r in tav.righe} for tav, tt in ((a, ta), (b, tb)))
    if not set(ra) & set(rb):
        raise AllAI("niente in comune")
    nome = lambda r, tt: _scritto(r[tt.index(k)])  # noqa: E731
    solo_a, solo_b = [x for x in ra if x not in rb], [x for x in rb if x not in ra]
    cambi = [(nome(ra[x], ta), a.teste[ta.index(c)], _scritto(ra[x][ta.index(c)]), _scritto(rb[x][tb.index(c)])) for x in ra if x in rb for c in comuni if c != k and _uguale(ra[x][ta.index(c)]) != _uguale(rb[x][tb.index(c)])]
    detto = [f"Confrontati per «{a.teste[ta.index(k)]}»: {cifra(len(ra))} righe in «{a.nome}», {cifra(len(rb))} in «{b.nome}»."]
    if not (solo_a or solo_b or cambi):
        return [], detto[0] + " **Sono uguali**" + ("." if sorted(ta) == sorted(tb) else " nelle colonne che hanno tutti e due.")
    for chi, righe, tt, n in ((a.nome, solo_a, ta, ra), (b.nome, solo_b, tb, rb)):
        if righe:
            detto.append(f"- Solo in «{chi}» (**{cifra(len(righe))}**): " + ", ".join(nome(n[x], tt) for x in righe[:10]) + ("…" if len(righe) > 10 else "") + ".")
    if cambi:
        detto.append(f"- {'Un valore cambiato' if len(cambi) == 1 else f'**{cifra(len(cambi))}** valori cambiati'}: " + "; ".join(f"{n}, {c.lower()}: {p or 'vuoto'} → {d or 'vuoto'}" for n, c, p, d in cambi[:8]) + ("…" if len(cambi) > 8 else "") + ".")
    file = []
    if len(solo_a) + len(solo_b) + len(cambi) > 12:
        file = [("Differenze.xlsx", XLSX, un_excel([(f"Solo in {n[:18]}", tav.teste, [m[x] for x in s]) for n, tav, s, m in ((a.nome, a, solo_a, ra), (b.nome, b, solo_b, rb)) if s]
                                                   + ([("Cambiati", [a.teste[ta.index(k)], "Colonna", "Prima", "Dopo"], [list(x) for x in cambi])] if cambi else [])))]
        detto.append("Nel file ci sono tutte.")
    return file, "\n".join(detto)


def foglio(file: list, a: dict) -> tuple[list, str]:
    t = piatto(a.get("testo"))
    if _RIGHE_VUOTE.search(t) and len(file) == 1:
        tav = Tavola(file[0][0], file[0][2], True)
        _avanza(_RIGHE_VUOTE.sub(" ", t))
        if not tav.buchi:
            return [], "Non ci sono righe vuote in mezzo ai dati."
        return [_esce(tav, tav.riscritta(list(range(len(tav.righe)))), "senza righe vuote")], f"{'Tolta una riga vuota' if tav.buchi == 1 else f'Tolte {tav.buchi} righe vuote'}, ne restano {cifra(len(tav.righe))} di dati{_quale_foglio(tav)}.{_perso(tav)}"
    tavole = [Tavola(n, d) for n, _tipo, d in file]
    if len(tavole) > 1:
        if _CONFRONTA.search(t) and len(tavole) == 2:
            return _a_confronto(tavole, t)
        if _UNISCI.search(t):
            return _insieme(tavole, t)
        raise AllAI("uno alla volta")
    tav, crudo = tavole[0], str(a.get("testo") or "")
    if _RINOMINA.search(" ".join(crudo.split())):
        return _rinominata(tav, crudo)
    if _EVIDENZIA.search(t):
        return _evidenziati(tav, t)
    if _CHI.search(t):
        return _chi_di_piu(tav, t, crudo)
    if _IN_CSV.search(t) or _IN_EXCEL.search(t) and not tav.excel:
        return _converti(tav, bool(_IN_CSV.search(t)), t)
    if _DOPPI.search(t) or _CI_SONO_DOPPI.search(t):
        return _doppioni(tav, t)
    if _TOGLI_COL.search(t):
        resto, via, teste, dati = t.replace(_TOGLI_COL.search(t)[0], " ", 1), [], len(tav.teste), b""
        ora = tav
        while (q := ora.quale(resto)) and len(ora.teste) > 1:
            via.append(ora.teste[q[0]])
            resto = re.sub(rf"\b{re.escape(q[1])}\b", " ", resto, count=1)
            dati = ora.riscritta(list(range(len(ora.righe))), q[0])
            ora = Tavola(tav.nome, dati)
        if not via:
            raise AllAI("quale colonna")
        _avanza(resto)
        return [_esce(tav, dati, f"senza {piatto(via[0])}" + (" e altre" if len(via) > 1 else ""))], f"{'Tolta la colonna' if len(via) == 1 else 'Tolte le colonne'} {', '.join(f'«{x}»' for x in via)}: ne restano {teste - len(via)}{_quale_foglio(tav)}.{_perso(tav)}"
    if _ORDINA.search(t):
        return _ordina(tav, t)
    if _GRAFICO.search(t):
        return _grafico(tav, t, crudo)
    if _DIVIDI.search(t) or _UN_FOGLIO_PER.search(t):
        return _dividi_per(tav, t)
    if _CONTA.search(t) and not [p for p in _CONTA.sub(" ", t).split() if p not in _VUOTE]:
        _avanza(t.replace(_CONTA.search(t)[0], " ", 1))
        return [], f"**{_righe(len(tav.righe)).capitalize()}** di dati, senza contare quella dei titoli{' e quella del totale' if tav.totali else ''}, e {len(tav.teste)} colonne: {', '.join(tav.teste[:15])}{_quale_foglio(tav)}."
    if _QUANTI.search(t):
        return _quanti(tav, t, crudo)
    if any(r.search(t) for _n, r in _FA):
        return _conto(tav, t, crudo)
    if _FILTRA.search(t):
        return _filtra(tav, t, crudo)
    raise AllAI("che cosa fare")


# ------------------------------------------------------------------------------------------------ Word
def _docx(dati: bytes):
    from docx import Document
    try:
        with zipfile.ZipFile(io.BytesIO(dati)) as z:
            if sum(i.file_size for i in z.infolist() if i.filename.endswith(".xml")) > APERTO:
                raise AllAI("troppo grande")
        return Document(io.BytesIO(dati))
    except (zipfile.BadZipFile, KeyError) as exc:
        raise _mod().Errore("il Word non si lascia aprire: forse è rovinato.") from exc


def word_pdf(file: list, _a: dict) -> tuple[list, str]:
    from docx.oxml.ns import qn
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    from . import documenti
    F, fuori, manca = _mod(), [], set()
    for nome, _t, dati in file:
        d = _docx(dati)
        if d.inline_shapes or d.element.body.iter(qn("w:drawing")) and any(True for _ in d.element.body.iter(qn("w:drawing"))):
            manca.add("le immagini")
        parti = [["", []]]
        for e in d.element.body.iterchildren():
            if e.tag == qn("w:p"):
                p = Paragraph(e, d)
                testo, stile = " ".join(p.text.split()), (p.style.name or "").lower() if p.style is not None else ""
                if not testo:
                    continue
                livello = re.match(r"(?:heading|titolo|title) ?(\d)?", stile)
                lista = e.find(qn("w:pPr")) is not None and e.find(qn("w:pPr")).find(qn("w:numPr")) is not None or "list" in stile or "elenco" in stile
                if livello:
                    parti.append([testo, []])
                else:
                    parti[-1][1] += ["- " + testo] if lista else [testo, ""]
            elif e.tag == qn("w:tbl"):
                celle = [[" ".join(c.text.split()).replace("|", "/") for c in r.cells] for r in Table(e, d).rows]
                if celle:
                    manca.add("i riquadri delle tabelle (le righe ci sono, scritte una sotto l'altra)")
                    testa = celle[0] if len(celle) > 1 and len(celle[0]) > 2 and all(celle[0]) and not any(numero(x) is not None for x in celle[0]) else None
                    parti[-1][1] += ["", *("- " + (" · ".join(f"{t}: {x}" for t, x in zip(testa, r) if x) if testa else ": ".join(x for x in r if x)) for r in (celle[1:] if testa else celle) if any(r)), ""]
        if not any(t or r for t, r in parti):
            raise F.Errore(f"in «{nome}» non c'è testo: il PDF verrebbe vuoto.")
        if any(s.header.paragraphs and any(p.text.strip() for p in s.header.paragraphs) or any(p.text.strip() for p in s.footer.paragraphs) for s in d.sections):
            manca.add("intestazione e piè di pagina")
        col_nome, pdf, tipo = documenti.crea("pdf", "", [{"titolo": t, "testo": "\n".join(r).strip()} for t, r in parti if t or r])
        fuori.append((f"{_mod()._nome(nome)}.pdf", tipo, pdf))
    return fuori, ("Ecco il PDF: ci sono tutto il testo, i titoli e gli elenchi, con un'impaginazione semplice" + (f"; {' e '.join(sorted(manca))} del Word non ci sono" if manca else "")
                   + ". Se ti serve identico al Word, aprilo in Word e scegli «Salva con nome», PDF.")


def _tutti_i_paragrafi(d):
    from docx.oxml.ns import qn
    from docx.text.paragraph import Paragraph
    parti = [d.element.body, *(x._element for s in d.sections for x in (s.header, s.footer) if not x.is_linked_to_previous)]
    for radice in parti:
        for p in radice.iter(qn("w:p")):
            yield Paragraph(p, d)


def word_testo(file: list, a: dict) -> tuple[list, str]:
    """Quante parole ha; una parola cambiata dappertutto, coi suoi caratteri e colori."""
    F = _mod()
    nome, _t, dati = file[0]
    d = _docx(dati)
    if _PAROLE_DOCX.search(piatto(a.get("testo"))):
        testo = " ".join(p.text for p in _tutti_i_paragrafi(d))
        n = len(re.findall(r"\w+(?:['’]\w+)?", testo))
        return [], f"«{nome}» ha **{cifra(n)} parole** e {cifra(len(testo))} caratteri, spazi compresi: si legge in circa {max(1, round(n / 200))} {'minuto' if round(n / 200) <= 1 else 'minuti'}."
    m = _CAMBIA.match(" ".join(str(a.get("testo") or "").split()))
    if not m:
        raise AllAI("che cosa cambiare")
    vecchio, nuovo = m[1].strip(), m[2].strip()
    if re.search(r"(?i)\bal posto di\b", m[0]):
        vecchio, nuovo = nuovo, vecchio
    cerca, volte = re.compile(rf"(?<!\w){re.escape(vecchio)}(?!\w)", re.I if vecchio.islower() else 0), 0
    for p in _tutti_i_paragrafi(d):
        for trovata in reversed(list(cerca.finditer("".join(r.text for r in p.runs)))):
            volte += 1
            messo = nuovo[:1].upper() + nuovo[1:] if trovata[0][:1].isupper() and vecchio.islower() else nuovo
            qui = 0
            for r in p.runs:   # una parola puo' essere divisa in piu' pezzi: il nuovo va nel primo, gli altri si accorciano
                da, al = max(trovata.start() - qui, 0), min(trovata.end() - qui, len(r.text))
                lunga = len(r.text)
                if da < al:
                    r.text = r.text[:da] + messo + r.text[al:]
                    messo = ""
                qui += lunga
    if not volte:
        raise F.Errore(f"«{vecchio}» in «{nome}» non c'è: controlla come è scritto (maiuscole comprese).")
    b = io.BytesIO()
    d.save(b)
    return [(f"{F._nome(nome)} corretto.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", b.getvalue())], f"«{vecchio}» è diventato «{nuovo}» {'una volta' if volte == 1 else f'{volte} volte'}. Il resto è com'era."


FA = {"foglio": foglio, "word_pdf": word_pdf, "word_testo": word_testo}
