"""Una fattura elettronica (.xml, anche firmata .p7m) letta come la leggerebbe una persona: chi l'ha fatta, a chi, quando, che cosa, quanto (27/12/2026).

Provando Jack con un'AI vera: «rinominale col fornitore e la data». Le otto fatture arrivavano come codice, duemila lettere l'una e tagliate prima della fine: l'AI ci ha messo venti domande, ha preso il nome dall'esempio
dell'utente e ne ha rinominata anche una fatta da lei. Qui il codice diventa una decina di righe: si capisce al volo chi e' il fornitore e chi il cliente, e costa un quinto.
Solo da leggere: il file dell'utente non si tocca. Se manca qualcosa o non e' una fattura, "" e si mostra com'era."""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET

MASSIMO, RIGHE = 5_000_000, 200
_TIPI = {"TD01": "Fattura", "TD02": "Acconto su fattura", "TD03": "Acconto su parcella", "TD04": "Nota di credito", "TD05": "Nota di debito", "TD06": "Parcella", "TD16": "Integrazione fattura reverse charge",
         "TD17": "Autofattura per servizi dall'estero", "TD18": "Integrazione per acquisto di beni intracomunitari", "TD19": "Autofattura per acquisto di beni", "TD20": "Autofattura", "TD24": "Fattura differita",
         "TD25": "Fattura differita", "TD26": "Cessione di beni ammortizzabili", "TD27": "Fattura per autoconsumo"}
_MODI = {"MP01": "contanti", "MP02": "assegno", "MP03": "assegno circolare", "MP05": "bonifico", "MP08": "carta di pagamento", "MP12": "RIBA", "MP15": "giroconto", "MP19": "addebito diretto SEPA", "MP20": "addebito diretto SEPA",
         "MP21": "addebito diretto SEPA", "MP22": "trattenuta su somme gia' riscosse", "MP23": "PagoPA"}
_DOCUMENTO = re.compile(rb"<(?:[\w.-]{1,30}:)?FatturaElettronica[\s>]")


def _xml(dati: bytes) -> bytes:
    """Il pezzo di XML, anche dentro a una busta firmata (.p7m) che lo tiene tutto intero. b"" = non c'e', o ha dentro definizioni che una fattura non ha mai."""
    inizio = _DOCUMENTO.search(dati)
    if not inizio or len(dati) > MASSIMO:
        return b""
    chiusa = list(re.finditer(rb"</(?:[\w.-]{1,30}:)?FatturaElettronica\s{0,5}>", dati))
    if not chiusa:
        return b""
    prima = dati.rfind(b"<?xml", 0, inizio.start())
    pezzo = dati[prima if prima >= 0 else inizio.start():chiusa[-1].end()]
    return b"" if b"<!DOCTYPE" in pezzo or b"<!ENTITY" in pezzo else pezzo


def _nome(tag) -> str:
    return str(tag).rsplit("}", 1)[-1]


def _uno(da, *via: str):
    for passo in via:
        da = next((x for x in da if _nome(x.tag) == passo), None) if da is not None else None
    return da


def _tutti(da, *via: str) -> list:
    sopra = _uno(da, *via[:-1]) if via[:-1] else da
    return [x for x in sopra if _nome(x.tag) == via[-1]] if sopra is not None else []


def _t(da, *via: str) -> str:
    x = _uno(da, *via)
    return " ".join(str(x.text or "").split())[:300] if x is not None else ""


def _data(t: str) -> str:
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)", t)
    return f"{m[3]}/{m[2]}/{m[1]}" if m else t


def _numero(t: str) -> str:
    """«1240.50» → «1.240,50», «3.10000000» → «3,10». Quello che non e' un numero resta com'e'."""
    if not re.fullmatch(r"-?\d{1,15}(?:\.\d{1,8})?", t):
        return t
    intero, _, resto = t.partition(".")
    resto = resto.rstrip("0")
    segno, intero = ("-", intero[1:]) if intero.startswith("-") else ("", intero)
    return segno + f"{int(intero):,}".replace(",", ".") + "," + resto.ljust(2, "0")


def _quanti(t: str) -> str:
    n = _numero(t)
    return n[:-3] if n.endswith(",00") else n


def _chi(da) -> str:
    a = _uno(da, "DatiAnagrafici") if da is not None else None
    nome = _t(a, "Anagrafica", "Denominazione") or " ".join(x for x in (_t(a, "Anagrafica", "Nome"), _t(a, "Anagrafica", "Cognome")) if x)
    iva, cf = _t(a, "IdFiscaleIVA", "IdCodice"), _t(a, "CodiceFiscale")
    sede = ", ".join(x for x in (" ".join(y for y in (_t(da, "Sede", "Indirizzo"), _t(da, "Sede", "NumeroCivico")) if y), " ".join(y for y in (_t(da, "Sede", "CAP"), _t(da, "Sede", "Comune")) if y)) if x)
    return " - ".join(x for x in (nome, f"P. IVA {iva}" if iva else "", f"C.F. {cf}" if cf and cf != iva else "", sede) if x)


def _corpo(c) -> list[str]:
    g = _uno(c, "DatiGenerali", "DatiGeneraliDocumento")
    tipo, valuta = _t(g, "TipoDocumento"), _t(g, "Divisa")
    soldi = "" if valuta in ("", "EUR") else f" {valuta}"
    fuori = [f"{_TIPI.get(tipo, 'Documento')} n. {_t(g, 'Numero')} del {_data(_t(g, 'Data'))}"]
    if causale := " ".join(" ".join(str(x.text or "").split()) for x in _tutti(g, "Causale"))[:400]:
        fuori.append(f"Causale: {causale}")
    linee = _tutti(c, "DatiBeniServizi", "DettaglioLinee")
    if linee:
        fuori.append("Descrizione | Quantita' | Prezzo | Totale senza IVA | IVA")
    for x in linee[:RIGHE]:
        aliquota = _t(x, "AliquotaIVA")
        fuori.append(" | ".join((_t(x, "Descrizione").replace("|", "/"), _quanti(_t(x, "Quantita")), _numero(_t(x, "PrezzoUnitario")), _numero(_t(x, "PrezzoTotale")), f"{_quanti(aliquota)}%" if aliquota else "")))
    if len(linee) > RIGHE:
        fuori.append(f"(… e altre {len(linee) - RIGHE} righe)")
    for r in _tutti(c, "DatiBeniServizi", "DatiRiepilogo"):
        fuori.append(f"Imponibile al {_quanti(_t(r, 'AliquotaIVA'))}%: {_numero(_t(r, 'ImponibileImporto'))}{soldi}, IVA {_numero(_t(r, 'Imposta'))}{soldi}")
    for r in _tutti(g, "DatiRitenuta"):
        fuori.append(f"Ritenuta d'acconto: {_numero(_t(r, 'ImportoRitenuta'))}{soldi}")
    if bollo := _t(g, "DatiBollo", "ImportoBollo"):
        fuori.append(f"Bollo: {_numero(bollo)}{soldi}")
    if totale := _t(g, "ImportoTotaleDocumento"):
        fuori.append(f"Totale documento: {_numero(totale)} {valuta if soldi else 'euro'}")
    for p in _tutti(c, "DatiPagamento"):
        for d in _tutti(p, "DettaglioPagamento"):
            modo, scade, iban = _t(d, "ModalitaPagamento"), _t(d, "DataScadenzaPagamento"), _t(d, "IBAN")
            fuori.append(f"Da pagare: {_numero(_t(d, 'ImportoPagamento'))} {valuta if soldi else 'euro'}" + (f" con {_MODI[modo]}" if modo in _MODI else "") + (f" entro il {_data(scade)}" if scade else "") + (f", IBAN {iban}" if iban else ""))
    return fuori


def letta(dati: bytes) -> str:
    """La fattura in parole. "" = non e' una fattura elettronica, o non si capisce."""
    if not (pezzo := _xml(dati)):
        return ""
    try:
        radice = ET.fromstring(pezzo)
    except (ET.ParseError, ValueError, LookupError):
        return ""
    testa, corpi = _uno(radice, "FatturaElettronicaHeader"), _tutti(radice, "FatturaElettronicaBody")
    fa, riceve = _chi(_uno(testa, "CedentePrestatore")), _chi(_uno(testa, "CessionarioCommittente"))
    if not fa or not riceve or not corpi or not all(_t(c, "DatiGenerali", "DatiGeneraliDocumento", "Data") for c in corpi):
        return ""
    testo = ["Fattura elettronica", f"Fornitore (chi l'ha fatta): {fa}", f"Cliente (chi la riceve): {riceve}"]
    for c in corpi[:100]:
        testo += _corpo(c)
    return "\n".join(testo)
