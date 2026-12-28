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

# ---- rinominarle col fornitore e la data: la data come nell'esempio, le sue lasciate stare, due dello stesso giorno col loro numero
d = casa_finta.DOWN / "Fatture"
d.mkdir()
for nome, forn, cli, giorno, num in (("IT1_a.xml", "Vetreria Pratobello Srl", "BAR ALBA", "2026-11-12", "1"), ("IT1_b.xml", "Vetreria Pratobello Srl", "BAR ALBA", "2026-12-03", "7/A"), ("IT1_c.xml", "Vetreria Pratobello Srl", "BAR ALBA", "2026-12-03", "8/A"),
                                     ("IT2_x.xml", "Moro Caffe", "BAR ALBA", "2026-11-27", "9"), ("IT9_27.xml", "BAR ALBA", "Studio Lume", "2026-12-14", "27")):
    x = (BASE % (CORPO % ("TD01", num))).replace("Vetreria Pratobello &amp; Figli", forn).replace("<Nome>Anna</Nome><Cognome>Riva</Cognome>", f"<Denominazione>{cli}</Denominazione>").replace("2026-03-09", giorno)
    if forn == "BAR ALBA":
        x = x.replace("01234567890", "09876543210").replace("RVINNA80A01H501X", "11111111111")
    else:
        x = x.replace("<CodiceFiscale>RVINNA80A01H501X</CodiceFiscale>", "<IdFiscaleIVA><IdPaese>IT</IdPaese><IdCodice>09876543210</IdCodice></IdFiscaleIVA>")
    (d / nome).write_text(x, "utf-8")
CHI = "nei Download, cartella Fatture, ci sono le fatture elettroniche: me le rinomini col nome del fornitore e la data della fattura? tipo Bianchi 28-11-2026. solo quelle che mi arrivano, quelle che faccio io lasciale stare"
s = casa_finta.stato(CHI)
casa_finta.leggi(s, azione="elenca", cartella="Download/Fatture")
r = casa_finta.usa(s, "pc_file_cambia", azione="rinomina", cartella="Download/Fatture", file=sorted(p.name for p in d.iterdir()), nomi=["Bianchi 1", "Bianchi 2", "Bianchi 3", "Bianchi 4", "Bianchi 5"])
ver(sorted(p.name for p in d.iterdir()) == ["IT9_27.xml", "Moro Caffe 27-11-2026.xml", "Vetreria Pratobello Srl 03-12-2026 n. 7-A.xml", "Vetreria Pratobello Srl 03-12-2026 n. 8-A.xml", "Vetreria Pratobello Srl 12-11-2026.xml"], "i nomi li fa il codice, e la sua resta com'era", (sorted(p.name for p in d.iterdir()), r))
from app import nomi_da_dentro as N  # noqa: E402

T = {n: "Fattura elettronica\nFornitore (chi l'ha fatta): %s\nCliente (chi la riceve): %s\n" % x for n, x in {"a": ("Uno", "Alba"), "b": ("Due", "Alba"), "c": ("Alba", "Tre")}.items()}
for detto, lasciate in (("solo quelle che mi arrivano", {"c"}), ("quelle emesse da me lasciale stare", {"c"}), ("non toccare quelle che faccio io", {"c"}), ("rinominale tutte", set()), ("quelle che faccio io chiamale col cliente", set())):
    ver(N._fatte_da_lui(detto, T) == lasciate, f"«{detto}»: {lasciate or 'tutte'}", N._fatte_da_lui(detto, T))
ver(N._fatte_da_lui("solo quelle che mi arrivano", {"a": T["a"], "c": T["c"]}) == set(), "con due sole non si capisce chi e' l'utente")
fine()
