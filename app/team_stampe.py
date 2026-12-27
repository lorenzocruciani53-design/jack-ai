"""Jack Team: le schede in PDF (25/12/2026). Il rapportino col lavoro, le foto e la firma del cliente; i registri HACCP, i turni e ogni altro
elenco da stampare; la dichiarazione di conformita' (D.M. 37/2008) gia' scritta coi dati dell'azienda, del cliente e dell'impianto.

Chi vede cosa lo decide team_schede: un campo riservato non finisce nel foglio di un dipendente. Quello che la legge fa dichiarare al tecnico
(caselle, norme seguite, allegati) resta in bianco: lo riempie e lo firma lui, Jack non lo inventa."""
from __future__ import annotations

import io
import re
import unicodedata

from . import argini, team, team_schede

_MAX_RIGHE = 2000        # un elenco piu' lungo si scarica in Excel
_MAX_FOTO = 12


class Foglio:
    """Un PDF scritto a mano, come fatture e documenti: Helvetica, testo che si copia, foto in JPEG."""

    def __init__(self, larga: bool = False):
        self.L, self.A = (842.0, 595.0) if larga else (595.0, 842.0)
        self.M = 40.0 if larga else 48.0
        self.pagine: list[list[str]] = [[]]
        self.foto: list[tuple[int, int, bytes]] = []
        self.y = self.A - self.M
        self.in_cima = None   # cosa ripetere su ogni pagina nuova (l'intestazione di una tabella)

    def pagina(self):
        self.pagine.append([])
        self.y = self.A - self.M
        if self.in_cima:
            self.in_cima()

    def spazio(self, h: float):
        if self.y - h < self.M:
            self.pagina()

    def testo(self, x: float, y: float, s, corpo: float = 9.5, grassetto=False, destra=False, colore="0 g"):
        from .documenti import _larghezza, _latino, _pdf_str
        s = _latino(str(s), [], [])
        if destra:
            x -= _larghezza(s, corpo, grassetto)
        self.pagine[-1].append(f"{colore} BT /{'F2' if grassetto else 'F1'} {corpo:g} Tf {x:.1f} {y:.1f} Td {_pdf_str(s)} Tj ET 0 g")

    def righe(self, s, corpo: float, larghezza: float, grassetto=False) -> list[str]:
        from .documenti import _a_capo, _latino
        return [r for par in str(s).split("\n") for r in (_a_capo(_latino(par, [], []), corpo, larghezza, grassetto) or [""])]

    def blocco(self, s, corpo: float = 9.5, grassetto=False, x: float | None = None, colore="0 g", sotto: float = 4):
        x = self.M if x is None else x
        for r in self.righe(s, corpo, self.L - self.M - x, grassetto):
            self.spazio(corpo * 1.35)
            self.y -= corpo * 1.35
            self.testo(x, self.y, r, corpo, grassetto, colore=colore)
        self.y -= sotto

    def linea(self, y: float | None = None, x1: float | None = None, x2: float | None = None):
        y = self.y if y is None else y
        self.pagine[-1].append(f"0.8 G 0.6 w {self.M if x1 is None else x1:.1f} {y:.1f} m {self.L - self.M if x2 is None else x2:.1f} {y:.1f} l S 0 G")

    def immagine(self, dati: bytes, x: float, larga: float, alta: float) -> float:
        """La mette col bordo in alto a self.y; torna quanto e' alta. 0 se non si apre."""
        from PIL import Image
        try:
            img = argini.apri_foto(dati, 1000, trasparenza=True)
            if img.mode != "RGB":
                sfondo = Image.new("RGB", img.size, "white")
                sfondo.paste(img, mask=img.convert("RGBA").getchannel("A"))
                img = sfondo
            uscita = io.BytesIO()
            img.save(uscita, "JPEG", quality=80)
        except Exception:  # noqa: BLE001 - una foto rovinata non ferma il foglio
            return 0.0
        scala = min(larga / img.width, alta / img.height, 1.0)
        w, h = img.width * scala, img.height * scala
        self.foto.append((img.width, img.height, uscita.getvalue()))
        self.pagine[-1].append(f"q {w:.1f} 0 0 {h:.1f} {x:.1f} {self.y - h:.1f} cm /I{len(self.foto)} Do Q")
        return h

    def byte(self) -> bytes:
        oggetti: list[bytes] = [b"", b""]

        def nuovo(corpo: bytes) -> int:
            oggetti.append(corpo)
            return len(oggetti)
        f1 = nuovo(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        f2 = nuovo(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
        foto = [nuovo(b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length %d >>\nstream\n"
                      % (w, h, len(d)) + d + b"\nendstream") for w, h, d in self.foto]
        risorse = "<< /Font << /F1 %d 0 R /F2 %d 0 R >>%s >>" % (f1, f2, " /XObject << " + " ".join(f"/I{i} {n} 0 R" for i, n in enumerate(foto, 1)) + " >>" if foto else "")
        figlie = []
        for n, comandi in enumerate(self.pagine, 1):
            if len(self.pagine) > 1:
                comandi = [*comandi, f"0.42 g BT /F1 7.5 Tf {self.L / 2 - 8:.1f} 22 Td ({n}/{len(self.pagine)}) Tj ET 0 g"]
            flusso = "\n".join(comandi).encode("latin-1")
            contenuto = nuovo(b"<< /Length %d >>\nstream\n" % len(flusso) + flusso + b"\nendstream")
            figlie.append(nuovo(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.L:g} {self.A:g}] /Resources {risorse} /Contents {contenuto} 0 R >>".encode()))
        oggetti[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
        oggetti[1] = f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in figlie)}] /Count {len(figlie)} >>".encode()
        out, posizioni = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"), []
        for i, corpo in enumerate(oggetti, 1):
            posizioni.append(len(out))
            out += b"%d 0 obj\n" % i + corpo + b"\nendobj\n"
        xref = len(out)
        out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(oggetti) + 1) + b"".join(b"%010d 00000 n \n" % p for p in posizioni)
        out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(oggetti) + 1, xref)
        return bytes(out)


def _leggibile(campo: dict, v, etichette: dict) -> str:
    from .team_fatture import _data_it, euro
    if v is False and campo["id"] == "conforme":
        return "NO"   # in un registro HACCP un controllo andato male non puo' sembrare una casella dimenticata
    if v in (None, "", [], False):
        return ""
    tipo = campo["tipo"]
    if tipo == "euro":
        return euro(v)
    if tipo == "data":
        return _data_it(str(v))
    if tipo == "data_ora":
        return " ".join(x for x in (_data_it(str(v)[:10]), str(v)[11:16]) if x)
    if tipo == "spunta":
        return "Sì"
    if tipo in ("rif", "persona"):
        return str(etichette.get(v) or "")
    if tipo == "numero" and isinstance(v, (int, float)):
        return f"{v:g}".replace(".", ",") if abs(v) < 1e6 else f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",")
    return str(v)


def _azienda(t: dict) -> dict:
    return t.get("azienda") or {}


def _posto(a: dict) -> str:
    comune = " ".join(x for x in (a.get("cap"), a.get("comune"), f"({a['provincia']})" if a.get("provincia") else "") if x)
    return ", ".join(x for x in (a.get("indirizzo"), comune) if x)


def chi_siamo(t: dict | None) -> str:
    """I dati dell'azienda che stanno su ogni sua carta, in una riga. Le coordinate bancarie no: quelle le mette il programma nei preventivi."""
    a = _azienda(t or {})
    voci = (a.get("ragione_sociale"), _posto(a), a.get("piva") and f"P.IVA {a['piva']}", a.get("telefono") and f"tel. {a['telefono']}", a.get("email"), a.get("pec") and f"PEC {a['pec']}")
    return ", ".join(str(v) for v in voci if v)


def _testata(f: Foglio, t: dict, titolo: str, sotto: str = ""):
    a, alto = _azienda(t), f.y
    immagine = team.logo(t)
    if immagine:
        f.y -= f.immagine(immagine, f.M, 140, 46) + 4
    noi = [a.get("ragione_sociale") or t["nome"], _posto(a), f"P.IVA {a['piva']}" if a.get("piva") else "", " · ".join(x for x in (a.get("telefono"), a.get("email")) if x)]
    for i, r in enumerate(x for x in noi if x):
        f.y -= 12
        f.testo(f.M, f.y, r, 10 if i == 0 else 8.5, i == 0)
    yy = alto - 14
    for r in f.righe(titolo, 15, f.L / 2 - f.M, True):
        f.testo(f.L - f.M, yy, r, 15, True, destra=True)
        yy -= 17
    if sotto:
        f.testo(f.L - f.M, yy, sotto, 9, destra=True, colore="0.42 g")
        yy -= 12
    f.y = min(f.y, yy) - 10
    f.linea()
    f.y -= 8


def _nome_file(*pezzi) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", _senza_accenti("_".join(str(p) for p in pezzi if p))).strip("_")[:70] + ".pdf"


def _senza_accenti(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c))


_NOMI_SINGOLI = {"rapportini.rapportini": "Rapportino d'intervento", "sopralluoghi.sopralluoghi": "Sopralluogo", "certificati.certificati": "Certificato"}
_COSE_NOSTRE = ("da_fatturare", "da_preventivare")   # il foglio va al cliente
_SENZA_FIRMA = ("Firma di chi ha fatto il lavoro", "Firma del cliente")


def riga(username: str, modulo: str, scheda: str, rid: str) -> tuple[str, bytes]:
    """Il foglio di una riga sola: (nome del file, PDF)."""
    t, liv = team_schede._permesso(username, modulo)
    r = team_schede.leggi_riga(username, modulo, scheda, rid)
    d, valori = team_schede.definizione(modulo, scheda), r["valori"]
    campi = team_schede.campi_visibili(modulo, scheda, liv)
    etichette = team_schede._etichette(t, username, modulo, scheda, [r])
    if modulo == "certificati" and valori.get("tipo") == "Dichiarazione di conformità":
        return _conformita(username, t, valori, etichette)
    titolo_riga = next((_leggibile(c, valori.get(c["id"]), etichette) for c in campi if c["id"] == d["titolo"]), "")
    nome = _NOMI_SINGOLI.get(f"{modulo}.{scheda}") or d["nome"]
    f = Foglio()
    data = next((_leggibile(c, valori.get(c["id"]), etichette) for c in campi if c["tipo"] in ("data", "data_ora") and valori.get(c["id"])), "")
    _testata(f, t, nome, data)
    for c in campi:
        testo = "" if c["tipo"] in ("foto", "firma") or c["id"] in _COSE_NOSTRE else _leggibile(c, valori.get(c["id"]), etichette)
        if not testo:
            continue
        lungo = c["tipo"] == "testo_lungo"
        if lungo:
            f.spazio(30)
            f.blocco(c["nome"], 8.5, colore="0.42 g", sotto=0)
            f.blocco(testo, 10, sotto=8)
        else:
            f.spazio(18)
            f.testo(f.M, f.y - 13, c["nome"], 8.5, colore="0.42 g")
            f.blocco(testo, 10, x=f.M + 130, sotto=5)
    for c in (c for c in campi if c["tipo"] == "foto"):
        tutte = [x for x in (valori.get(c["id"]) or []) if isinstance(x, str)][:_MAX_FOTO]
        f.y -= 8
        larga, alta = (f.L - 2 * f.M - 12) / 2, 170.0
        for i in range(0, len(tutte), 2):
            f.spazio(alta + 12)
            alte = [f.immagine(letta[1], f.M + k * (larga + 12), larga, alta) for k, m in enumerate(tutte[i:i + 2]) if (letta := team_schede.leggi_file(username, m))]
            f.y -= max(alte, default=0) + 12
    firma = next((c for c in campi if c["tipo"] == "firma"), None)
    if firma:
        f.spazio(100)
        f.y -= 14
        x = f.L / 2 + 10
        f.testo(f.M, f.y, _SENZA_FIRMA[0], 8.5, colore="0.42 g")
        f.testo(x, f.y, firma["nome"], 8.5, colore="0.42 g")
        f.y -= 6
        letta = team_schede.leggi_file(username, valori[firma["id"]]) if valori.get(firma["id"]) else None
        if letta:
            f.immagine(letta[1], x, 190, 56)
        f.y -= 60
        f.linea(x1=f.M, x2=f.L / 2 - 20)
        f.linea(x1=x)
    return _nome_file(nome, titolo_riga, data), f.byte()


def elenco(username: str, modulo: str, scheda: str, cerca: str = "") -> tuple[str, bytes]:
    """Il registro da stampare, con le righe che la persona puo' vedere: (nome del file, PDF)."""
    from .team_fatture import _data_it
    t, liv = team_schede._permesso(username, modulo)
    d = team_schede.definizione(modulo, scheda)
    dati = team_schede.elenca(username, modulo, scheda, cerca, limite=_MAX_RIGHE, tetto=_MAX_RIGHE)
    if dati["totale"] > _MAX_RIGHE:
        raise ValueError("Sono troppe righe per un PDF: scarica l'Excel, oppure cerca quelle che ti servono.")
    righe = dati["righe"]
    etichette = team_schede._etichette(t, username, modulo, scheda, righe)
    campi = [c for c in team_schede.campi_visibili(modulo, scheda, liv) if c["tipo"] not in ("foto", "firma")]
    piene = [c for c in campi if any(_leggibile(c, r["valori"].get(c["id"]), etichette) for r in righe)] or campi
    colonne = sorted(sorted(piene, key=lambda c: (c["id"] != d["titolo"], piene.index(c)))[:9], key=piene.index)   # nove ci stanno: le altre sono nell'Excel
    f = Foglio(larga=True)
    oggi = team_schede.oggi_in_italia().isoformat()
    _testata(f, t, d["nome"] if modulo != "haccp" else "Registro HACCP", ("1 riga" if len(righe) == 1 else f"{len(righe)} righe") + f" · stampato il {_data_it(oggi)}")
    pesi = [2.4 if c["tipo"] == "testo_lungo" else 1.7 if c["id"] == d["titolo"] or c["tipo"] in ("rif", "testo") else 1.0 for c in colonne]
    larghe = [(f.L - 2 * f.M) * p / sum(pesi) for p in pesi]

    def testa():
        alte = [f.righe(c["nome"], 8, w - 6, True) for c, w in zip(colonne, larghe)]
        x = f.M
        for celle, w in zip(alte, larghe):
            for i, s in enumerate(celle):
                f.testo(x, f.y - 10 - i * 10, s, 8, True)
            x += w
        f.y -= 10 * max(map(len, alte)) + 5
        f.linea()
    testa()
    f.in_cima = testa
    for r in righe:
        celle = [f.righe(_leggibile(c, r["valori"].get(c["id"]), etichette), 8.5, w - 6) for c, w in zip(colonne, larghe)]
        celle = [x if len(x) <= 14 else [*x[:13], "(segue nella scheda)"] for x in celle]
        alta = 11 * max(map(len, celle)) + 5
        f.spazio(alta)
        x = f.M
        for righe_cella, w in zip(celle, larghe):
            for i, s in enumerate(righe_cella):
                f.testo(x, f.y - 10 - i * 11, s, 8.5)
            x += w
        f.y -= alta
        f.linea()
    if not righe:
        f.blocco("Nessuna riga.", 10)
    f.in_cima = None
    if modulo in ("haccp", "turni"):
        f.spazio(40)
        f.y -= 30
        f.testo(f.L - f.M - 200, f.y, "Firma del responsabile", 8.5, colore="0.42 g")
        f.linea(f.y - 22, f.L - f.M - 200)
    return _nome_file(d["nome"], oggi), f.byte()


_VUOTO = "_" * 34


def _conformita(username: str, t: dict, valori: dict, etichette: dict) -> tuple[str, bytes]:
    """La dichiarazione di conformita' dell'impianto alla regola dell'arte (D.M. 22 gennaio 2008 n. 37, art. 7, allegato I)."""
    from .team_fatture import _data_it
    a = _azienda(t)

    def altra(modulo: str, scheda: str, rid) -> dict:
        try:
            return team_schede.leggi_riga(username, modulo, scheda, rid)["valori"] if rid else {}
        except ValueError:
            return {}
    cliente, impianto = altra("clienti", "clienti", valori.get("cliente")), altra("impianti", "impianti", valori.get("impianto"))
    nome_cliente = etichette.get(valori.get("cliente")) or cliente.get("nome") or _VUOTO
    descrizione = " ".join(str(x) for x in (etichette.get(valori.get("impianto")), impianto.get("modello"), impianto.get("matricola") and f"matricola {impianto['matricola']}") if x)
    dove = impianto.get("indirizzo") or _posto(cliente) or _VUOTO
    f = Foglio()
    _testata(f, t, "Dichiarazione di conformità", "D.M. 22 gennaio 2008, n. 37 · art. 7")
    f.blocco("dell'impianto alla regola dell'arte", 11, True, sotto=8)
    f.blocco(f"Il sottoscritto {_VUOTO}, titolare o legale rappresentante dell'impresa {a.get('ragione_sociale') or t['nome']}, operante nel settore {_VUOTO}, "
             f"con sede in {_posto(a) or _VUOTO}, tel. {a.get('telefono') or '_' * 14}, partita IVA {a.get('piva') or '_' * 14},", sotto=2)
    f.blocco("[  ] iscritta nel registro delle imprese (D.P.R. 7/12/1995, n. 581) della Camera C.I.A.A. di ______________ n. ____________", x=f.M + 10, sotto=1)
    f.blocco("[  ] iscritta all'albo provinciale delle imprese artigiane (L. 8/8/1985, n. 443) di ______________ n. ____________", x=f.M + 10)
    f.blocco(f"esecutrice dell'impianto (descrizione schematica): {descrizione or _VUOTO}", sotto=2)
    f.blocco("inteso come:  [  ] nuovo impianto   [  ] trasformazione   [  ] ampliamento   [  ] manutenzione straordinaria   [  ] altro ______________")
    f.blocco(f"commissionato da {nome_cliente}, installato nei locali siti in {dove}, di proprietà di {_VUOTO}, in edificio adibito ad uso:  [  ] industriale   [  ] civile   [  ] commercio   [  ] altri usi", sotto=8)
    f.blocco("DICHIARA", 11, True, x=f.L / 2 - 30, sotto=4)
    f.blocco("sotto la propria personale responsabilità, che l'impianto è stato realizzato in modo conforme alla regola dell'arte, secondo quanto previsto dall'art. 6, tenuto conto delle condizioni di esercizio "
             "e degli usi a cui è destinato l'edificio, avendo in particolare:")
    for s in (f"rispettato il progetto redatto ai sensi dell'art. 5 da {_VUOTO}", f"seguito la norma tecnica applicabile all'impiego: {_VUOTO}",
              "installato componenti e materiali adatti al luogo di installazione (artt. 5 e 6)",
              "controllato l'impianto ai fini della sicurezza e della funzionalità con esito positivo, avendo eseguito le verifiche richieste dalle norme e dalle disposizioni di legge"):
        f.blocco("[  ] " + s, x=f.M + 10, sotto=2)
    f.y -= 6
    f.blocco("Allegati obbligatori", 9.5, True, sotto=1)
    for s in ("progetto ai sensi degli articoli 5 e 7", "relazione con tipologie dei materiali utilizzati", "schema di impianto realizzato", "riferimento a dichiarazioni di conformità precedenti o parziali, già esistenti",
              "copia del certificato di riconoscimento dei requisiti tecnico-professionali", "attestazione di conformità per impianto realizzato con materiali o sistemi non normalizzati"):
        f.blocco("[  ] " + s, x=f.M + 10, sotto=1)
    f.blocco(f"Allegati facoltativi: {_VUOTO}", sotto=6)
    f.blocco("DECLINA ogni responsabilità per sinistri a persone o a cose derivanti da manomissione dell'impianto da parte di terzi ovvero da carenze di manutenzione o riparazione.", sotto=10)
    f.spazio(80)
    f.blocco(f"Data {_data_it(valori['rilasciato']) if valori.get('rilasciato') else '_' * 14}", sotto=12)
    f.testo(f.M, f.y, "Il responsabile tecnico (timbro e firma)", 8.5, colore="0.42 g")
    f.testo(f.L / 2 + 10, f.y, "Il dichiarante (timbro e firma)", 8.5, colore="0.42 g")
    f.y -= 34
    f.linea(x1=f.M, x2=f.L / 2 - 20)
    f.linea(x1=f.L / 2 + 10)
    f.y -= 6
    f.blocco("Avvertenze per il committente: responsabilità del committente o del proprietario, art. 8 del D.M. 37/2008.", 8, colore="0.42 g", sotto=2)
    f.blocco("Da completare, controllare e firmare: le caselle e gli spazi vuoti li riempie chi ha fatto l'impianto.", 8, colore="0.42 g")
    return _nome_file("Dichiarazione_di_conformita", nome_cliente if nome_cliente != _VUOTO else ""), f.byte()


# --------------------------------------------------------------------------- «stampami il rapportino di Olmi», senza passare dall'AI
_VUOLE = re.compile(r"\bpdf\b|\bstamp(?:a|ami|amelo|amela|are|armi)\b")
# Un testo da scrivere, una spiegazione, un foglio nuovo: quello lo fa Jack.
_DA_SCRIVERE = re.compile(r"\b(?:guida|manuale|lettera|contratt\w+|modul[oi]|modell[oi]|offerta|informativa|regolamento|delega|verbale|diffida|vuot[oaie]|esempio|come (?:si|posso|faccio)|cos'e|cosa|perche|excel|word|mail|manda\w*|invia\w*|"
                          r"aggiung\w*|segna\w*|registra|nuov[oa]|con scritto)\b|\bfoto\b|\bstampant|\d+ ?(?:€|euro)|(?:€|euro) ?\d")
_FOGLI = (   # parola, scheda, se di solito se ne vuole una sola
    (r"\brapportin(o|i)\b", "rapportini", "rapportini"), (r"\bsopralluog(o|hi)\b", "sopralluoghi", "sopralluoghi"), (r"\b(?:dichiarazion(e|i) di conformita|libretto|collaudo|certificat(o|i))\b", "certificati", "certificati"),
    (r"\bhaccp\b|\bregistro (?:delle )?temperature\b", "haccp", "registro"), (r"\bturni\b", "turni", "turni"), (r"\bcomputo\b", "computo", "voci"), (r"\b(?:magazzino|inventario|giacenze)\b", "magazzino", "articoli"),
    (r"\blistino\b", "listino", "prezzi"), (r"\b(?:elenco|lista) (?:dei )?clienti\b", "clienti", "clienti"), (r"\b(?:elenco|lista) (?:dei )?soci\b", "soci_quote", "soci"),
    (r"\b(?:elenco|lista) (?:degli )?iscritti\b", "corsi", "iscritti"), (r"\btrattamenti\b", "campi", "lavorazioni"))
_UNA_SOLA = {"rapportini", "sopralluoghi", "certificati"}
_PAROLE_MIE = {"stampa", "stampami", "stampare", "fammi", "prepara", "preparami", "dammi", "scarica", "voglio", "vorrei", "serve", "ultimo", "ultima", "ultimi", "impianto", "cliente", "team"}


def pronta(chiesto, username: str) -> str:
    """La risposta col link, quando chiede in PDF qualcosa che nel Team c'e' gia'. "" = ci pensa Jack."""
    from . import team_accanto, team_fatture
    if not isinstance(chiesto, str) or not 6 <= len(chiesto) <= 160:
        return ""
    piatta = team_accanto.piatto(chiesto)
    if not _VUOLE.search(piatta) or _DA_SCRIVERE.search(piatta):
        return ""
    t = team.con_jack(username)
    if not t or not team.attivo(t):
        return ""
    cercate = {p for p in team_accanto.radici(piatta) if p not in {team_accanto.radice(x) for x in _PAROLE_MIE}}
    try:
        if m := re.search(r"\b(preventiv|fattur)(?:o|i|a|e)\b", piatta):
            tipo = "preventivo" if m[1] == "preventiv" else "fattura"
            nomi = cercate - {team_accanto.radice(tipo)}
            doc = [d for d in team_fatture.elenco(username, tipo)["documenti"] if nomi & team_accanto.radici(f"{d['cliente']} {d['numero_leggibile']}")] if nomi else []
            return _coi_link([(f"{'Preventivo' if tipo == 'preventivo' else 'Fattura'} {d['numero_leggibile']}, {d['cliente']}", f"documento/{d['id']}") for d in doc[:5]])
        for parola, modulo, scheda in _FOGLI:
            if not (m := re.search(parola, piatta)) or team.livello(t, username, modulo) == "niente" or modulo not in t["moduli"]:
                continue
            letta = team_accanto.leggi(username, modulo, scheda)
            if not letta["righe"]:
                return ""
            if modulo not in _UNA_SOLA:
                return _coi_link([(team_schede.definizione(modulo, scheda)["nome"] if modulo != "haccp" else "Registro HACCP", f"{modulo}/{scheda}")])
            righe = letta["righe"]
            if "conformita" in piatta:
                righe = [r for r in righe if r["valori"].get("tipo") == "Dichiarazione di conformità"]
            cercate -= {team_accanto.radice(p) for p in team_accanto._parole(m[0])}
            if cercate:   # «di Olmi»: solo le sue. Se di suo non c'e' niente, lo dice Jack
                righe = team_accanto.somiglianti(modulo, scheda, righe, letta["etichette"], cercate)
            elif re.search(r"i$", m[0]):
                return _coi_link([(team_schede.definizione(modulo, scheda)["nome"], f"{modulo}/{scheda}")])
            quando = "rilasciato" if modulo == "certificati" else "data"
            righe = sorted(righe, key=lambda r: str(r["valori"].get(quando) or ""), reverse=True)[:5]
            from .team_fatture import _data_it
            return _coi_link([(", ".join(x for x in (_NOMI_SINGOLI[f"{modulo}.{scheda}"] if modulo != "certificati" else str(r["valori"].get("tipo") or "Certificato"),
                                                     letta["etichette"].get(r["valori"].get("cliente")) or "", _data_it(r["valori"].get(quando)) if r["valori"].get(quando) else "") if x), f"{modulo}/{scheda}/{r['id']}") for r in righe])
    except ValueError:
        return ""
    return ""


def _coi_link(voci: list[tuple[str, str]]) -> str:
    link = [f"[Scarica il PDF: {re.sub(r'[][()]', ' ', nome)}](/team/pdf/{dove})" for nome, dove in voci]
    if len(link) == 1:
        return f"È pronto, coi dati di adesso.\n\n{link[0]}"
    return "Ce ne sono più di uno, dal più recente:\n\n" + "\n".join(f"- {x}" for x in link) if link else ""


_SEGNALO = re.compile(r"\b(?:segn\w+|aggiung\w+|registr(?:a|ami|alo|ala|are)|inserisc\w+|mett\w+|salva\w*|annota\w*|aggiorna\w*|cambia\w*|modifica\w*|archivia\w*)\b")
_UN_GIORNO = re.compile(r"\d|\b(?:oggi|ieri|stamattina|domani|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica)\b")


def non_chiesto(nome: str, a: dict, chiesto) -> str:
    """«Fammi in PDF un manuale di pulizia coi turni»: il manuale si', ma un turno vero scritto nella scheda dei turni no (25/12/2026).
    E la data di una dichiarazione che nessuno ha detto non si mette: e' un foglio che si firma. "" = va bene."""
    from . import file_promesso, team_accanto
    if nome != "team_schede" or a.get("azione") not in ("aggiungi", "modifica") or not isinstance(chiesto, str):
        return ""
    piatta, modulo = team_accanto.piatto(chiesto), str(a.get("modulo") or "").split(".")[0]
    if modulo == "certificati" and isinstance(a.get("valori"), dict) and not _UN_GIORNO.search(piatta):
        a["valori"] = {k: v for k, v in a["valori"].items() if k not in ("rilasciato", "scade")}
    if modulo not in _UNA_SOLA and file_promesso.formato_chiesto(chiesto) and not _SEGNALO.search(piatta):
        return "Non ho scritto niente: ha chiesto un documento, non di segnare qualcosa nelle schede. Fai il documento con crea_file."
    return ""
