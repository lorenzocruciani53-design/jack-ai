"""Le fatture elettroniche lette come una persona (fattura_elettronica.py). Nomi e numeri di fantasia."""
import casa_finta
from casa_finta import fine, ver

from app import attachments, fattura_elettronica as F

BASE = """<?xml version="1.0" encoding="UTF-8"?><p:FatturaElettronica versione="FPR12" xmlns:p="http://ivaservizi.agenziaentrate.gov.it/docs/xsd/fatture/v1.2"><FatturaElettronicaHeader><DatiTrasmissione><ProgressivoInvio>1</ProgressivoInvio></DatiTrasmissione>
<CedentePrestatore><DatiAnagrafici><IdFiscaleIVA><IdPaese>IT</IdPaese><IdCodice>01234567890</IdCodice></IdFiscaleIVA><Anagrafica><Denominazione>Vetreria Pratobello &amp; Figli</Denominazione></Anagrafica></DatiAnagrafici><Sede><Indirizzo>Via Larga</Indirizzo><NumeroCivico>3</NumeroCivico><CAP>00000</CAP><Comune>Pratobello</Comune></Sede></CedentePrestatore>
<CessionarioCommittente><DatiAnagrafici><CodiceFiscale>RVINNA80A01H501X</CodiceFiscale><Anagrafica><Nome>Anna</Nome><Cognome>Riva</Cognome></Anagrafica></DatiAnagrafici></CessionarioCommittente></FatturaElettronicaHeader>%s</p:FatturaElettronica>"""
CORPO = """<FatturaElettronicaBody><DatiGenerali><DatiGeneraliDocumento><TipoDocumento>%s</TipoDocumento><Divisa>EUR</Divisa><Data>2026-03-09</Data><Numero>%s</Numero><ImportoTotaleDocumento>1512.80</ImportoTotaleDocumento></DatiGeneraliDocumento></DatiGenerali>
<DatiBeniServizi><DettaglioLinee><NumeroLinea>1</NumeroLinea><Descrizione>Vetro temperato</Descrizione><Quantita>4.00</Quantita><PrezzoUnitario>310.00000000</PrezzoUnitario><PrezzoTotale>1240.00</PrezzoTotale><AliquotaIVA>22.00</AliquotaIVA></DettaglioLinee>
<DatiRiepilogo><AliquotaIVA>22.00</AliquotaIVA><ImponibileImporto>1240.00</ImponibileImporto><Imposta>272.80</Imposta></DatiRiepilogo></DatiBeniServizi>
<DatiPagamento><DettaglioPagamento><ModalitaPagamento>MP05</ModalitaPagamento><DataScadenzaPagamento>2026-04-30</DataScadenzaPagamento><ImportoPagamento>1512.80</ImportoPagamento></DettaglioPagamento></DatiPagamento></FatturaElettronicaBody>"""
UNA = BASE % (CORPO % ("TD01", "88/A"))
t = F.letta(UNA.encode())
for pezzo in ("Fornitore (chi l'ha fatta): Vetreria Pratobello & Figli", "Cliente (chi la riceve): Anna Riva", "Fattura n. 88/A del 09/03/2026", "Vetro temperato | 4 | 310,00 | 1.240,00 | 22%", "Totale documento: 1.512,80 euro",
              "con bonifico entro il 30/04/2026"):
    ver(pezzo in t, pezzo, t)
ver("<" not in t and len(t) * 3 < len(UNA), "niente codice, e molto piu' corta", (len(t), len(UNA)))
ver(attachments.parole_del_file(UNA.encode(), "IT01_1.xml") == (t, ""), "e' quello che si legge dal PC")
ver(attachments.estrai_testo(UNA.encode(), "text/xml")[0] == t, "e da un allegato della chat")
ver(F.letta(b"0\x82\x10\x00\x06\x09" + UNA.encode() + b"\x00\x01firma") == t, "dentro a una busta firmata")
due = F.letta((BASE % (CORPO % ("TD01", "1") + CORPO % ("TD04", "2"))).encode())
ver("Fattura n. 1 " in due and "Nota di credito n. 2 " in due, "piu' fatture in un file, e la nota di credito si chiama cosi'", due)
ver(F.letta(UNA.replace("<FatturaElettronicaHeader>", "<!DOCTYPE x><FatturaElettronicaHeader>").encode()) == "", "con una definizione dentro non si legge")
for no in (b"", b"<html></html>", UNA.encode()[:900], b"<FatturaElettronica>", (BASE % "").encode(), b"<rss><a>FatturaElettronica</a></rss>", UNA.replace("<Data>2026-03-09</Data>", "").encode()):
    ver(F.letta(no) == "", "non e' una fattura intera: si mostra com'era", F.letta(no)[:80])
ver(attachments.parole_del_file(b"<note><a>ciao</a></note>", "note.xml")[0] == "<note><a>ciao</a></note>", "un altro .xml resta com'e'")
fine()
