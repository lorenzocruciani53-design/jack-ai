"""Il file XML della fattura elettronica (app/team_fatture.py, crea_xml), correzioni del 20/12/2026.

1) STRUTTURA: ogni file che Jack produce viene confrontato con le regole dello schema FatturaPA 1.2.2 (formato
   FPR12) ricopiate qui a mano: quali campi stanno in ogni blocco, in che ordine, quali sono obbligatori, e che forma
   ha ogni valore (decimali, lunghezze, lettere ammesse). Poi i controlli sui conti che fa lo SDI (riepilogo per
   aliquota e natura, imposta, prezzo totale delle righe). Sei casi veri: ordinario, forfettario col bollo, ritenuta
   con cassa, nota di credito, cliente privato, cliente di un altro Paese UE.
   NON sostituisce la validazione con lo schema ufficiale dell'Agenzia delle Entrate: quel file (.xsd) qui non c'e'.
   Se lo si mette in tests/schema/ (vedi SCHEMA_UFFICIALE piu' sotto) questo test lo usa da solo.
2) Importo da pagare che non cambia dopo una nota di credito (il file si rifa' a ogni scaricamento).
3) Un solo riepilogo N1 quando ci sono righe N1 e il bollo e' a carico del cliente.
4) Partita IVA di un cliente estero senza il prefisso del Paese.
5) Unita' di misura come «m²» e quantita' col meno, che lo schema non ammette.

Niente rete e niente database: archivio in memoria."""
import os, pathlib, re, sys, tempfile
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", DATI_LOCALI_DIR=tempfile.mkdtemp(), SECRET_KEY="t",
                  RENDER_EXTERNAL_URL="", JACK_PERSONALE="", JACK_SFONDO="", PIANI_ASSEGNATI="", OPENROUTER_API_KEY="")
from xml.etree import ElementTree as ET

from app import config, push, team, team_fatture as F, team_schede as S, users
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"
push.manda = lambda *a, **k: 1  # nessuna notifica vera
F.partita_iva_nel_vies = lambda nazione, piva: None  # il registro europeo non si chiama: «non risponde»

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


# ------------------------------------------------------------------ le regole dello schema, ricopiate a mano
# Per ogni blocco i campi NELL'ORDINE dello schema. «!» obbligatorio, «+» si puo' ripetere. Ci sono tutti i campi
# dello schema, anche quelli che Jack non usa: cosi' un campo messo nel posto sbagliato si vede.
ORDINE = {
    "": "FatturaElettronicaHeader! FatturaElettronicaBody!+",
    "FatturaElettronicaHeader": "DatiTrasmissione! CedentePrestatore! RappresentanteFiscale CessionarioCommittente! "
                                "TerzoIntermediarioOSoggettoEmittente SoggettoEmittente",
    "DatiTrasmissione": "IdTrasmittente! ProgressivoInvio! FormatoTrasmissione! CodiceDestinatario! "
                        "ContattiTrasmittente PECDestinatario",
    "IdTrasmittente": "IdPaese! IdCodice!",
    "IdFiscaleIVA": "IdPaese! IdCodice!",
    "CedentePrestatore": "DatiAnagrafici! Sede! StabileOrganizzazione IscrizioneREA Contatti RiferimentoAmministrazione",
    "CedentePrestatore/DatiAnagrafici": "IdFiscaleIVA! CodiceFiscale Anagrafica! AlboProfessionale ProvinciaAlbo "
                                        "NumeroIscrizioneAlbo DataIscrizioneAlbo RegimeFiscale!",
    "CessionarioCommittente": "DatiAnagrafici! Sede! StabileOrganizzazione RappresentanteFiscale",
    "CessionarioCommittente/DatiAnagrafici": "IdFiscaleIVA CodiceFiscale Anagrafica!",
    "Anagrafica": "Denominazione Nome Cognome Titolo CodEORI",
    "Sede": "Indirizzo! NumeroCivico CAP! Comune! Provincia Nazione!",
    "FatturaElettronicaBody": "DatiGenerali! DatiBeniServizi! DatiVeicoli DatiPagamento+ Allegati+",
    "DatiGenerali": "DatiGeneraliDocumento! DatiOrdineAcquisto+ DatiContratto+ DatiConvenzione+ DatiRicezione+ "
                    "DatiFattureCollegate+ DatiSAL+ DatiDDT+ DatiTrasporto FatturaPrincipale",
    "DatiGeneraliDocumento": "TipoDocumento! Divisa! Data! Numero! DatiRitenuta+ DatiBollo DatiCassaPrevidenziale+ "
                             "ScontoMaggiorazione+ ImportoTotaleDocumento Arrotondamento Causale+ Art73",
    "DatiRitenuta": "TipoRitenuta! ImportoRitenuta! AliquotaRitenuta! CausalePagamento!",
    "DatiBollo": "BolloVirtuale! ImportoBollo",
    "DatiCassaPrevidenziale": "TipoCassa! AlCassa! ImportoContributoCassa! ImponibileCassa AliquotaIVA! Ritenuta Natura "
                              "RiferimentoAmministrazione",
    "DatiFattureCollegate": "RiferimentoNumeroLinea+ IdDocumento! Data NumItem CodiceCommessaConvenzione CodiceCUP CodiceCIG",
    "DatiBeniServizi": "DettaglioLinee!+ DatiRiepilogo!+",
    "DettaglioLinee": "NumeroLinea! TipoCessionePrestazione CodiceArticolo+ Descrizione! Quantita UnitaMisura "
                      "DataInizioPeriodo DataFinePeriodo PrezzoUnitario! ScontoMaggiorazione+ PrezzoTotale! AliquotaIVA! "
                      "Ritenuta Natura RiferimentoAmministrazione AltriDatiGestionali+",
    "ScontoMaggiorazione": "Tipo! Percentuale Importo",
    "DatiRiepilogo": "AliquotaIVA! Natura SpeseAccessorie Arrotondamento ImponibileImporto! Imposta! EsigibilitaIVA "
                     "RiferimentoNormativo",
    "DatiPagamento": "CondizioniPagamento! DettaglioPagamento!+",
    "DettaglioPagamento": "Beneficiario ModalitaPagamento! DataRiferimentoTerminiPagamento GiorniTerminiPagamento "
                          "DataScadenzaPagamento ImportoPagamento! CodUfficioPostale CognomeQuietanzante NomeQuietanzante "
                          "CFQuietanzante TitoloQuietanzante IstitutoFinanziario IBAN ABI CAB BIC "
                          "ScontoPagamentoAnticipato DataLimitePagamentoAnticipato PenalitaPagamentiRitardati "
                          "DataDecorrenzaPenale CodicePagamento",
}
SEMPLICI = r"[\x20-\x7e]"            # solo lettere e cifre semplici (nello schema: BasicLatin)
LATINE = r"[\x20-\x7e\xa0-\xff]"     # anche le accentate dell'Europa occidentale (Latin-1)
IMPORTO = r"-?[0-9]{1,11}\.[0-9]{2}"
ALIQUOTA = r"[0-9]{1,3}\.[0-9]{2}"
GIORNO = r"(19[7-9][0-9]|20[0-9]{2})-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])"
FORMA = {  # la forma del valore di ogni campo che Jack scrive
    "IdPaese": r"[A-Z]{2}", "IdCodice": LATINE + r"{1,28}", "ProgressivoInvio": SEMPLICI + r"{1,10}",
    "FormatoTrasmissione": r"FPR12", "CodiceDestinatario": r"[A-Z0-9]{7}", "PECDestinatario": r"[^@\s]+@[^@\s]+\.[^@\s]+",
    "CodiceFiscale": r"[A-Z0-9]{11,16}", "Denominazione": LATINE + r"{1,80}", "RegimeFiscale": r"RF(0[124-9]|1[0-9])",
    "Indirizzo": LATINE + r"{1,60}", "CAP": r"[0-9]{5}", "Comune": LATINE + r"{1,60}", "Provincia": r"[A-Z]{2}",
    "Nazione": r"[A-Z]{2}", "TipoDocumento": r"TD(0[1-6]|1[6-9]|2[0-8])", "Divisa": r"[A-Z]{3}", "Data": GIORNO,
    "Numero": SEMPLICI + r"{1,20}", "TipoRitenuta": r"RT0[1-6]", "ImportoRitenuta": IMPORTO, "AliquotaRitenuta": ALIQUOTA,
    "CausalePagamento": r"[A-EG-IL-Y]|L1|M1|M2|O1|V1|V2|ZO", "BolloVirtuale": r"SI", "ImportoBollo": IMPORTO,
    "TipoCassa": r"TC(0[1-9]|1[0-9]|2[0-2])", "AlCassa": ALIQUOTA, "ImportoContributoCassa": IMPORTO,
    "ImponibileCassa": IMPORTO, "AliquotaIVA": ALIQUOTA, "Ritenuta": r"SI",
    "Natura": r"N1|N2\.[12]|N3\.[1-6]|N4|N5|N6\.[1-9]|N7", "ImportoTotaleDocumento": IMPORTO,
    "Causale": LATINE + r"{1,200}", "IdDocumento": SEMPLICI + r"{1,20}", "NumeroLinea": r"[1-9][0-9]{0,3}",
    "Descrizione": LATINE + r"{1,1000}", "Quantita": r"[0-9]{1,12}\.[0-9]{2,8}", "UnitaMisura": SEMPLICI + r"{1,10}",
    "PrezzoUnitario": r"-?[0-9]{1,11}\.[0-9]{2,8}", "Tipo": r"SC|MG", "Percentuale": ALIQUOTA,
    "PrezzoTotale": r"-?[0-9]{1,11}\.[0-9]{2,8}", "ImponibileImporto": IMPORTO, "Imposta": IMPORTO,
    "EsigibilitaIVA": r"[DIS]", "RiferimentoNormativo": LATINE + r"{1,100}", "CondizioniPagamento": r"TP0[1-3]",
    "ModalitaPagamento": r"MP(0[1-9]|1[0-9]|2[0-3])", "DataScadenzaPagamento": GIORNO, "ImportoPagamento": IMPORTO,
    "IBAN": r"[a-zA-Z]{2}[0-9]{2}[a-zA-Z0-9]{11,30}",
}


def errori_di_struttura(dati: bytes) -> list[str]:
    """Tutto quello che nel file non rispetta le regole qui sopra. Lista vuota = a posto."""
    errori = []
    if not dati.startswith(b'<?xml version="1.0" encoding="UTF-8"?>'):
        errori.append("la prima riga non dichiara UTF-8")
    radice = ET.fromstring(dati)
    if radice.tag != f"{{{F.NS}}}FatturaElettronica" or radice.get("versione") != "FPR12":
        errori.append(f"radice sbagliata: {radice.tag} versione {radice.get('versione')}")

    def visita(el, nome, genitore):
        figli = list(el)
        if not figli:
            forma = FORMA.get(nome)
            if forma is None:
                errori.append(f"{genitore}/{nome}: campo che non e' tra quelli previsti")
            elif not re.fullmatch(forma, el.text or ""):
                errori.append(f"{genitore}/{nome}: «{el.text}» non ha la forma giusta")
            return
        regola = ORDINE.get(f"{genitore}/{nome}") or ORDINE.get(nome)
        if regola is None:
            errori.append(f"{genitore}/{nome}: blocco che non e' tra quelli previsti")
            return
        voci = regola.split()
        nomi = [v.rstrip("!+") for v in voci]
        posti = []
        for f in figli:
            if "}" in f.tag:
                errori.append(f"{nome}/{f.tag}: i campi dentro non hanno il prefisso")
            elif f.tag not in nomi:
                errori.append(f"{nome}/{f.tag}: qui non e' previsto")
            else:
                posti.append(nomi.index(f.tag))
        if posti != sorted(posti):
            errori.append(f"{nome}: campi fuori ordine: {' '.join(f.tag for f in figli)}")
        for v in voci:
            quanti = sum(1 for f in figli if f.tag == v.rstrip("!+"))
            if "!" in v and not quanti:
                errori.append(f"{nome}: manca {v.rstrip('!+')}")
            if quanti > 1 and "+" not in v:
                errori.append(f"{nome}: {v.rstrip('!+')} c'e' {quanti} volte")
        for f in figli:
            visita(f, f.tag, nome)

    visita(radice, "", "")
    # Nello schema e' una scelta: o la denominazione, o nome e cognome.
    for an in radice.iter("Anagrafica"):
        if (an.find("Denominazione") is not None) == (an.find("Nome") is not None or an.find("Cognome") is not None):
            errori.append("Anagrafica: o Denominazione, o Nome e Cognome")
    if not re.search(r"[0-9]", radice.findtext(".//DatiGeneraliDocumento/Numero") or ""):
        errori.append("Numero: ci vuole almeno una cifra (controllo 00425 dello SDI)")
    return errori


def errori_nei_conti(dati: bytes) -> list[str]:
    """I controlli che lo SDI fa sui numeri (codici 004xx delle specifiche tecniche)."""
    errori = []
    radice = ET.fromstring(dati)
    n = lambda el, campo: float(el.findtext(campo) or 0)  # noqa: E731
    somme: dict[tuple, float] = {}
    for corpo in radice.iter("FatturaElettronicaBody"):
        linee = corpo.findall(".//DettaglioLinee")
        if [ln.findtext("NumeroLinea") for ln in linee] != [str(i) for i in range(1, len(linee) + 1)]:
            errori.append("NumeroLinea: non vanno da 1 in su senza salti")
        for ln in linee:
            aliquota, natura = n(ln, "AliquotaIVA"), ln.findtext("Natura") or ""
            if (aliquota == 0) != bool(natura):
                errori.append(f"riga {ln.findtext('NumeroLinea')}: la natura ci vuole solo senza IVA (00400, 00401)")
            atteso = n(ln, "Quantita") * n(ln, "PrezzoUnitario")
            for sm in ln.findall("ScontoMaggiorazione"):
                atteso *= 1 - n(sm, "Percentuale") / 100 if sm.findtext("Tipo") == "SC" else 1 + n(sm, "Percentuale") / 100
            if abs(atteso - n(ln, "PrezzoTotale")) > 0.011:
                errori.append(f"riga {ln.findtext('NumeroLinea')}: PrezzoTotale non e' quantita' x prezzo (00423)")
            somme[(aliquota, natura)] = somme.get((aliquota, natura), 0) + n(ln, "PrezzoTotale")
        for cp in corpo.iter("DatiCassaPrevidenziale"):
            aliquota, natura = n(cp, "AliquotaIVA"), cp.findtext("Natura") or ""
            if (aliquota == 0) != bool(natura):
                errori.append("cassa: la natura ci vuole solo senza IVA (00413, 00414)")
            somme[(aliquota, natura)] = somme.get((aliquota, natura), 0) + n(cp, "ImportoContributoCassa")
        riepiloghi = corpo.findall(".//DatiRiepilogo")
        chiavi = [(n(rp, "AliquotaIVA"), rp.findtext("Natura") or "") for rp in riepiloghi]
        if len(set(chiavi)) != len(chiavi):
            errori.append(f"piu' riepiloghi con la stessa aliquota e natura: {chiavi}")
        if set(chiavi) != set(somme):
            errori.append(f"riepiloghi {sorted(set(chiavi))} diversi da righe e cassa {sorted(somme)} (00419, 00443, 00444)")
        for rp, chiave in zip(riepiloghi, chiavi):
            if (chiave[0] == 0) != bool(chiave[1]):
                errori.append("riepilogo: la natura ci vuole solo senza IVA (00429, 00430)")
            if abs(n(rp, "ImponibileImporto") - somme.get(chiave, 0)) > 0.011:
                errori.append(f"riepilogo {chiave}: imponibile {rp.findtext('ImponibileImporto')}, le righe fanno {somme.get(chiave)} (00422)")
            if abs(n(rp, "Imposta") - n(rp, "ImponibileImporto") * chiave[0] / 100) > 0.011:
                errori.append(f"riepilogo {chiave}: imposta sbagliata (00421)")
        totale = sum(n(rp, "ImponibileImporto") + n(rp, "Imposta") for rp in riepiloghi)
        if abs(totale - n(corpo, ".//ImportoTotaleDocumento")) > 0.011:
            errori.append(f"ImportoTotaleDocumento {corpo.findtext('.//ImportoTotaleDocumento')}, i riepiloghi fanno {totale:.2f}")
        ritenuta = corpo.find(".//DatiRitenuta")
        con_ritenuta = [x for x in corpo.iter("Ritenuta")]
        if con_ritenuta and ritenuta is None:
            errori.append("righe o cassa con la ritenuta, ma manca DatiRitenuta (00411, 00415)")
        pagamento = corpo.find(".//DettaglioPagamento")
        if pagamento is not None:
            netto = n(corpo, ".//ImportoTotaleDocumento") - (n(ritenuta, "ImportoRitenuta") if ritenuta is not None else 0)
            netto = max(0.0, netto)  # un documento col totale sotto zero non ha niente da farsi pagare
            if abs(n(pagamento, "ImportoPagamento") - netto) > 0.011:
                errori.append(f"ImportoPagamento {pagamento.findtext('ImportoPagamento')}: doveva essere totale meno ritenuta, {netto:.2f}")
    return errori


# Il controllo e' vero solo se si accorge degli errori: tre file rovinati apposta devono essere scoperti.
AZIENDA = {"ragione_sociale": "Rossi Impianti srl", "piva": "01234567897", "cf": "01234567897", "regime": "ordinario",
           "indirizzo": "Via Roma 1", "cap": "00100", "comune": "Roma", "provincia": "RM",
           "iban": "IT60X0542811101000000123456", "email": "info@rossi.it"}
T = {"id": "prova", "nome": "Rossi Impianti", "azienda": AZIENDA}
BIANCHI = {"nome": "Officina Bianchi srl", "piva": "12345678903", "indirizzo": "Via Verdi 5", "cap": "20100",
           "comune": "Milano", "provincia": "MI", "nazione": "IT", "sdi": "ABC1234"}
FILE: list[tuple[str, bytes]] = []  # (caso, file): alla fine passano anche dallo schema ufficiale, se c'e'


def documento(**campi) -> dict:
    doc = {"id": "d" + str(len(FILE)), "tipo": "fattura", "stato": "emessa", "numero": 7, "anno": 2026, "data": "2026-11-30",
           "scadenza": "2026-12-30", "cliente": BIANCHI, "pagamenti": [], "oggetto": "Lavori di novembre", "regime": "ordinario"}
    doc.update(campi)
    doc["righe"] = F._pulisci_righe(doc["righe"])  # come le salva l'app
    return doc


def prova(caso: str, **campi) -> ET.Element:
    nome, dati = F.crea_xml(T, documento(**campi))
    FILE.append((caso, dati))
    struttura, numeri = errori_di_struttura(dati), errori_nei_conti(dati)
    ver(not struttura, f"{caso}: struttura secondo lo schema", struttura)
    ver(not numeri, f"{caso}: conti come li controlla lo SDI", numeri)
    ver(re.fullmatch(r"IT01234567897_[A-Z0-9]{5}\.xml", nome), f"{caso}: nome del file", nome)
    return ET.fromstring(dati)


RIGHE = [{"descrizione": "Sostituzione caldaia a condensazione", "quantita": 1, "prezzo": 1500, "iva": 22},
         {"descrizione": "Manodopera", "quantita": 3.5, "unita": "ore", "prezzo": 40, "iva": 22, "sconto": 10},
         {"descrizione": "Tubo in rame Ø 22 – posato", "quantita": 12.125, "unita": "m", "prezzo": 7.3333, "iva": 10}]
buono = F.crea_xml(T, documento(righe=RIGHE))[1]
ver(not errori_di_struttura(buono) and not errori_nei_conti(buono), "il file di partenza e' a posto")
rotto = buono.replace(b"<Divisa>EUR</Divisa>", b"").replace(b"<TipoDocumento>TD01</TipoDocumento>",
                                                          b"<Divisa>EUR</Divisa><TipoDocumento>TD01</TipoDocumento>")
ver(any("fuori ordine" in e for e in errori_di_struttura(rotto)), "il controllo vede due campi scambiati di posto")
ver(any("manca Divisa" in e for e in errori_di_struttura(buono.replace(b"<Divisa>EUR</Divisa>", b""))),
    "il controllo vede un campo obbligatorio che manca")
ver(any("forma giusta" in e for e in errori_di_struttura(buono.replace(b"<Quantita>1.00</Quantita>", b"<Quantita>-1.00</Quantita>"))),
    "il controllo vede una quantita' col meno")
ver(any("00422" in e for e in errori_nei_conti(buono.replace(b"<PrezzoTotale>1500.00</PrezzoTotale>", b"<PrezzoTotale>1400.00</PrezzoTotale>"))),
    "il controllo vede un riepilogo che non torna con le righe")

# ------------------------------------------------------------------ 1) sei casi veri (piu' quelli delle correzioni)
x = prova("ordinario", righe=RIGHE)
ver(x.findtext(".//CodiceDestinatario") == "ABC1234" and x.findtext(".//RegimeFiscale") == "RF01"
    and len(x.findall(".//DatiRiepilogo")) == 2 and x.find(".//DatiBollo") is None, "ordinario: due aliquote, niente bollo")
ver(x.findtext(".//DettaglioLinee[2]/ScontoMaggiorazione/Percentuale") == "10.00"
    and x.findtext(".//DettaglioLinee[2]/PrezzoTotale") == "126.00", "ordinario: lo sconto della riga")
ver(x.findtext(".//DettaglioLinee[3]/Quantita") == "12.125" and x.findtext(".//DettaglioLinee[3]/PrezzoUnitario") == "7.3333",
    "ordinario: quantita' e prezzo con i loro decimali")

x = prova("forfettario col bollo", regime="forfettario", righe=[{"descrizione": "Consulenza", "prezzo": 500, "iva": 22}],
          ritenuta={"aliquota": 20, "base": 100, "tipo": "RT01", "causale": "A"})
ver(x.findtext(".//RegimeFiscale") == "RF19" and x.findtext(".//DatiBollo/ImportoBollo") == "2.00"
    and x.find(".//DatiRitenuta") is None and x.findtext(".//ImportoTotaleDocumento") == "502.00",
    "forfettario: RF19, bollo, niente ritenuta, totale col bollo")
ver([(e.findtext("Natura"), e.findtext("ImponibileImporto")) for e in x.findall(".//DatiRiepilogo")] == [("N2.2", "500.00"), ("N1", "2.00")],
    "forfettario: riepilogo N2.2 e riepilogo N1 del bollo")
x = prova("forfettario, bollo a carico nostro", regime="forfettario", bollo_al_cliente=False,
          righe=[{"descrizione": "Consulenza", "prezzo": 500, "iva": 0}])
ver(x.findtext(".//DatiBollo/BolloVirtuale") == "SI" and x.findtext(".//ImportoTotaleDocumento") == "500.00"
    and len(x.findall(".//DettaglioLinee")) == 1, "bollo a carico nostro: segnato, ma non nelle righe ne' nel totale")

x = prova("ritenuta e rivalsa INPS", righe=[{"descrizione": "Progetto", "prezzo": 1000, "iva": 22}],
          cassa={"tipo": "TC22", "aliquota": 4}, ritenuta={"aliquota": 20, "base": 100, "tipo": "RT01", "causale": "A"})
ver(x.findtext(".//DatiRitenuta/ImportoRitenuta") == "208.00" and x.findtext(".//DatiCassaPrevidenziale/Ritenuta") == "SI"
    and x.findtext(".//DettaglioLinee/Ritenuta") == "SI", "ritenuta sui compensi e sulla rivalsa")
ver(x.findtext(".//ImportoTotaleDocumento") == "1268.80" and x.findtext(".//ImportoPagamento") == "1060.80",
    "ritenuta: il cliente paga il totale meno la ritenuta")
x = prova("ritenuta e cassa professionale", righe=[{"descrizione": "Progetto", "prezzo": 1000, "iva": 22}],
          cassa={"tipo": "TC04", "aliquota": 4}, ritenuta={"aliquota": 20, "base": 100, "tipo": "RT01", "causale": "A"})
ver(x.findtext(".//DatiRitenuta/ImportoRitenuta") == "200.00" and x.find(".//DatiCassaPrevidenziale/Ritenuta") is None,
    "cassa professionale: niente ritenuta sul contributo")

x = prova("nota di credito", tipo="nota", numero=8, oggetto="Storno fattura 7/2026",
          rif_fattura={"id": "d0", "numero": "7/2026", "data": "2026-11-30"}, righe=RIGHE[:1])
ver(x.findtext(".//TipoDocumento") == "TD04" and x.findtext(".//DatiFattureCollegate/IdDocumento") == "7/2026"
    and x.find(".//DatiPagamento") is None, "nota di credito: TD04, la fattura a cui si riferisce, niente pagamento")

MARIO = {"nome": "Mario Rossi", "cf": "RSSMRA80A01H501U", "indirizzo": "Via Garibaldi 3", "cap": "50100",
         "comune": "Firenze", "provincia": "FI", "nazione": "IT", "pec": "mario.rossi@pec.it"}
x = prova("cliente privato", cliente=MARIO, righe=RIGHE[:2])
ces = x.find(".//CessionarioCommittente")
ver(ces.find(".//IdFiscaleIVA") is None and ces.findtext(".//CodiceFiscale") == "RSSMRA80A01H501U"
    and x.findtext(".//CodiceDestinatario") == "0000000" and x.findtext(".//PECDestinatario") == "mario.rossi@pec.it",
    "privato: codice fiscale, sette zeri e la sua PEC")

# ------------------------------------------------------------------ 4) cliente estero: la partita IVA senza prefisso
MUSTER = {"nome": "Muster GmbH", "piva": "DE123456789", "nazione": "DE", "indirizzo": "Hauptstraße 1", "cap": "10115", "comune": "Berlin"}
x = prova("cliente UE", cliente=MUSTER, righe=[{"descrizione": "Consulenza", "prezzo": 900, "iva": 0, "natura": "N2.1"}])
ces = x.find(".//CessionarioCommittente")
ver(ces.findtext(".//IdPaese") == "DE" and ces.findtext(".//IdCodice") == "123456789",
    "cliente tedesco: «DE» in IdPaese e il numero senza «DE» in IdCodice", ces.findtext(".//IdCodice"))
ver(x.findtext(".//CodiceDestinatario") == "XXXXXXX" and ces.findtext(".//CAP") == "00000" and ces.find(".//Provincia") is None
    and ces.find(".//CodiceFiscale") is None, "cliente estero: sette X, CAP di zeri, niente provincia")
x = prova("cliente greco", cliente={**MUSTER, "nome": "Elliniki AE", "piva": "EL 123456789", "nazione": "GR"},
          righe=[{"descrizione": "Consulenza", "prezzo": 50, "iva": 0, "natura": "N2.1"}])
ver(x.findtext(".//CessionarioCommittente//IdCodice") == "123456789", "Grecia: il prefisso delle partite IVA e' «EL»")
ver(F._piva_senza_prefisso("DE", "123456789") == "123456789" and F._piva_senza_prefisso("IT", "IT01234567897") == "01234567897"
    and F._piva_senza_prefisso("FR", "fr 12 345678901") == "12345678901" and F._piva_senza_prefisso("DE", "DE") == "DE",
    "senza prefisso resta com'e'; spazi e minuscole si sistemano")
ver(F._piva_senza_prefisso("CH", "CHE-123.456.789 MWST") == "CHE123456789MWST" and F._piva_senza_prefisso("AT", "ATU12345678") == "U12345678"
    and F._piva_senza_prefisso("GR", "GR123456789") == "123456789",
    "Svizzera: «CHE» fa parte del numero e resta intero (prima diventava «E123456789MWST»); Austria: via solo «AT»",
    F._piva_senza_prefisso("CH", "CHE-123.456.789 MWST"))

# ------------------------------------------------------------------ 3) righe N1 piu' bollo al cliente: un riepilogo solo
x = prova("righe escluse e bollo", righe=[{"descrizione": "Spese anticipate per vostro conto", "prezzo": 100, "iva": 0, "natura": "N1"},
                                          {"descrizione": "Onorario", "prezzo": 200, "iva": 22}])
n1 = [e for e in x.findall(".//DatiRiepilogo") if e.findtext("Natura") == "N1"]
ver(len(n1) == 1 and n1[0].findtext("ImponibileImporto") == "102.00", "righe N1 e bollo: un solo riepilogo N1, con dentro il bollo",
    [e.findtext("ImponibileImporto") for e in n1])
ver(x.findtext(".//ImportoTotaleDocumento") == "346.00" and len(x.findall(".//DettaglioLinee")) == 3, "il bollo resta una riga sua")
ver(len(F.totali(documento(righe=[{"descrizione": "x", "prezzo": 100, "iva": 0, "natura": "N1"}]))["riepilogo"]) == 1,
    "i conti del documento non vengono toccati da chi fa il file")

# ------------------------------------------------------------------ 5) «m²» e quantita' col meno
x = prova("metri quadri e reso", righe=[{"descrizione": "Posa piastrelle", "quantita": 10, "unita": "m²", "prezzo": 25, "iva": 22},
                                        {"descrizione": "Reso piastrelle", "quantita": -2, "unita": "m²", "prezzo": 30, "iva": 22},
                                        {"descrizione": "Sconto", "quantita": 1, "unita": "€", "prezzo": -10, "iva": 22}])
linee = x.findall(".//DettaglioLinee")
ver(linee[0].findtext("UnitaMisura") == "m2", "«m²» nel file diventa «m2»", linee[0].findtext("UnitaMisura"))
ver(linee[1].findtext("Quantita") == "2.00" and linee[1].findtext("PrezzoUnitario") == "-30.00" and linee[1].findtext("PrezzoTotale") == "-60.00",
    "quantita' col meno: nel file il meno passa al prezzo, il totale e' lo stesso")
ver(linee[2].find("UnitaMisura") is None and linee[2].findtext("PrezzoUnitario") == "-10.00", "unita' che non si puo' scrivere: non si mette")
ver(F._dec(-0.0) == "0.00" and F._dec(0.125) == "0.125" and F._dec(-2.5) == "-2.50", "lo zero non ha mai il meno")

# ------------------------------------------------------------------ 2) dopo una nota di credito il file non cambia
for u in ("capo",):
    users.registra(u, f"{u}@esempio.it", "password-123", confermata=True)
t = team.crea("capo", "Rossi Impianti", "azienda", "caldaie", AZIENDA)
cliente = S.aggiungi("capo", "clienti", "clienti", {"nome": "Officina Bianchi", "tipo": "Azienda", "piva": "12345678903",
                                                     "indirizzo": "Via Verdi 5, 20100 Milano (MI)", "sdi": "ABC1234"})
f = F.crea("capo", "fattura", {"cliente_id": cliente["id"], "righe": [{"descrizione": "Lavoro A", "prezzo": 1000, "iva": 22},
                                                                       {"descrizione": "Lavoro B", "prezzo": 500, "iva": 22}],
                               "ritenuta": {"aliquota": 20}})
f = F.emetti("capo", f["id"])
nome_prima, prima = F.xml("capo", f["id"])
ver(ET.fromstring(prima).findtext(".//ImportoPagamento") == "1530.00", "appena emessa: da pagare il totale meno la ritenuta",
    ET.fromstring(prima).findtext(".//ImportoPagamento"))
F.segna_pagamento("capo", f["id"], 300)
nota = F.nota_di_credito("capo", f["id"])
F.modifica("capo", nota["id"], {"righe": [{"descrizione": "Lavoro B non fatto", "prezzo": 500, "iva": 22}]})
nota = F.emetti("capo", nota["id"])
ver(F.leggi("capo", f["id"])["totali"]["da_pagare"] == 1020.0, "nell'app la nota abbassa quello che resta da pagare")
nome_dopo, dopo = F.xml("capo", f["id"])
ver(ET.fromstring(dopo).findtext(".//ImportoPagamento") == "1530.00", "nel file l'importo resta quello mandato allo SDI",
    ET.fromstring(dopo).findtext(".//ImportoPagamento"))
ver((nome_dopo, dopo) == (nome_prima, prima), "dopo nota parziale e incasso il file e' identico, byte per byte")
resto = F.nota_di_credito("capo", f["id"])
F.modifica("capo", resto["id"], {"righe": [{"descrizione": "Lavoro A annullato", "prezzo": 1000, "iva": 22}]})
F.emetti("capo", resto["id"])
ver(F.leggi("capo", f["id"])["stato_attuale"] == "stornata" and F.xml("capo", f["id"])[1] == prima,
    "stornata del tutto: il file e' ancora quello (prima l'importo diventava 0.00)")
x_nota = F.xml("capo", nota["id"])[1]
FILE.append(("nota di credito emessa dall'app", x_nota))
ver(not errori_di_struttura(x_nota) and not errori_nei_conti(x_nota), "la nota emessa dall'app: struttura e conti",
    errori_di_struttura(x_nota) + errori_nei_conti(x_nota))
FILE.append(("fattura emessa dall'app", prima))
ver(not errori_di_struttura(prima) and not errori_nei_conti(prima), "la fattura emessa dall'app: struttura e conti",
    errori_di_struttura(prima) + errori_nei_conti(prima))

# ------------------------------------------------------------------ lo schema ufficiale, se qualcuno lo mette qui
# Si scarica dal sito dell'Agenzia delle Entrate (fatturapa.gov.it, «Schema del file xml FatturaPA versione 1.2.2»)
# e si salva con questo nome. Chiama da internet lo schema della firma: i file di Jack non sono firmati, si toglie.
SCHEMA_UFFICIALE = RADICE / "tests" / "schema" / "Schema_del_file_xml_FatturaPA_v1.2.2.xsd"
if SCHEMA_UFFICIALE.exists():
    from lxml import etree
    testo = SCHEMA_UFFICIALE.read_text(encoding="utf-8-sig")
    testo = re.sub(r"<xs:import\b[^>]*xmldsig[^>]*?(/>|>\s*</xs:import>)", "", testo)
    testo = re.sub(r"<xs:element\b[^>]*ref=\"ds:Signature\"[^>]*?(/>|>\s*</xs:element>)", "", testo)
    try:
        schema = etree.XMLSchema(etree.fromstring(testo.encode("utf-8")))
    except etree.LxmlError as exc:
        schema = None
        ver(False, "lo schema ufficiale si carica", exc)
    for caso, dati in FILE if schema is not None else []:
        ver(schema.validate(etree.fromstring(dati)), f"schema ufficiale: {caso}", schema.error_log)
else:
    print(f"SALTO la validazione con lo schema ufficiale: manca {SCHEMA_UFFICIALE.relative_to(RADICE)}")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
