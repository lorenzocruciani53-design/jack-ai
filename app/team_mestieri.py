"""Che cosa serve a ognuno dei 57 mestieri di Jack Team, dalle ricerche del 25/12/2026.

Per ogni settore: «figure» (chi si assume di solito e che cosa deve avere), «carte» (documenti che scadono e che il mestiere deve tenere
d'occhio), «app» (i connettori che gli servono di piu', dal catalogo di connettori.py). Piu' chi lavora senza preventivi (ristoranti, bar, negozi)
e chi ai privati non puo' mandare la fattura elettronica (la sanita').
Sono indicazioni di mestiere, non pareri di legge: Jack le da' dicendo di confermarle col consulente.
"""
from __future__ import annotations

import re

# Chi vende al banco: la pagina si chiama «Fatture» e i preventivi restano da parte (compaiono appena ne esiste uno).
SENZA_PREVENTIVI = frozenset(("ristoranti", "bar", "alimentari", "negozi", "abbigliamento", "ecommerce", "parrucchieri", "estetisti", "palestre", "associazioni"))
# La fattura elettronica per una cura a una persona e' vietata (D.L. 119/2018, reso stabile dal D.Lgs. 81/2025): carta o PDF, e la spesa al Sistema TS.
SANITA = frozenset(("studi_medici", "veterinari", "ottici"))
# L'IVA di partenza di una riga nuova, dove quella ordinaria sarebbe quasi sempre sbagliata: (aliquota, natura)
_IVA = {"ristoranti": (10, ""), "bar": (10, ""), "catering": (10, ""), "ospitalita": (10, ""), "studi_medici": (0, "N4"), "assicurazioni": (0, "N4")}

# Perche' un'app serve a chi lavora: una frase per app, uguale per tutti i mestieri.
PERCHE = {
    "gmail": "Le mail partono dalla vostra casella, scritte da Jack e confermate da voi",
    "outlook": "Le mail partono dalla vostra casella, e gli impegni stanno nel vostro calendario",
    "google_calendar": "Appuntamenti e scadenze anche nel vostro calendario",
    "google_drive": "Contratti, foto e fatture nei vostri file",
    "onedrive": "Contratti, foto e fatture nei vostri file",
    "dropbox": "Contratti, foto e disegni nei vostri file",
    "box": "Documenti dell'azienda in ordine e condivisi",
    "calendly": "I clienti scelgono da soli l'orario dell'appuntamento",
    "cal_com": "I clienti scelgono da soli l'orario dell'appuntamento",
    "canva": "Volantini, menu, cartelli e post pronti da stampare",
    "jotform": "Moduli da far compilare ai clienti: richieste, consensi, iscrizioni",
    "hubspot": "Contatti e trattative in un posto solo",
    "attio": "Contatti e trattative in un posto solo",
    "close": "Chiamate e trattative da seguire",
    "klaviyo": "Email ai clienti: novità, sconti, carrelli lasciati",
    "intercom": "Le domande dei clienti dal sito",
    "wix": "Il vostro sito, da aggiornare parlando",
    "wordpress": "Il vostro sito, da aggiornare parlando",
    "webflow": "Il vostro sito, da aggiornare parlando",
    "airtable": "Tabelle e archivi fatti su misura",
    "notion": "Procedure e appunti di tutti",
    "todoist": "Le cose da fare di ognuno",
    "monday": "I lavori aperti, chi li fa e a che punto sono",
    "clickup": "I lavori aperti, chi li fa e a che punto sono",
    "asana": "I lavori aperti, chi li fa e a che punto sono",
    "zapier": "Collega Jack ai programmi che usate già, anche al gestionale",
    "slack": "I messaggi del gruppo di lavoro",
    "miro": "Lavagne per progettare insieme",
    "lucid": "Schemi e piante",
    "figma": "I disegni dei progetti grafici",
    "gamma": "Presentazioni pronte per i clienti",
    "fireflies": "Riunioni trascritte e riassunte",
    "github": "Il codice dei vostri progetti",
    "linear": "Errori e lavori da fare sul codice",
    "atlassian": "Richieste e documentazione dei progetti",
    "sentry": "Gli errori dei vostri programmi",
    "vercel": "I siti pubblicati",
    "trivago": "I prezzi delle altre strutture nella vostra zona",
    "youtube": "I vostri video e come vanno",
    "excalidraw": "Schizzi veloci da mostrare al cliente",
}
_UFFICIO = ("gmail", "outlook", "google_calendar", "google_drive", "onedrive")   # la posta, il calendario e i file servono a tutti

_SICUREZZA = "formazione sulla sicurezza (attestato)"
_IMPIANTI = ("DURC", "Visura camerale con l'abilitazione D.M. 37/2008", "Formazione sulla sicurezza", "Assicurazione RC", "Taratura degli strumenti")
_CANTIERE = ("DURC", "Patente a crediti", "POS di ogni cantiere", "DVR", "Formazione sulla sicurezza", "Visite mediche", "Assicurazione RC")
_CIBO = ("Formazione HACCP di ognuno", "Manuale HACCP", "SCIA sanitaria", "Estintori", "Formazione sulla sicurezza")
_NEGOZIO = ("Verifica del registratore di cassa (ogni due anni)", "Licenza musica (SIAE)", "Estintori", "Formazione sulla sicurezza")
_OFFICINA = ("Registro dei rifiuti (RENTRI)", "Ritiro di oli, filtri e batterie", "Verifica dei ponti sollevatori", "Formazione sulla sicurezza", "Estintori")
_STUDIO = ("Assicurazione professionale", "Crediti formativi", "Privacy: registro e incarichi", "PEC e firma digitale")

# settore: (figure con le caratteristiche, carte che scadono, app)
_M: dict[str, tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]] = {
    "elettricisti": ((f"elettricista: esperienza su impianti civili o industriali, patente B, attestato PES o PAV per i lavori elettrici, {_SICUREZZA}", "apprendista: diploma o qualifica in elettrotecnica"), _IMPIANTI, ("calendly", "dropbox")),
    "idraulici": ((f"idraulico: saldatura e raccordi, lettura degli schemi, patente B, {_SICUREZZA}", "apprendista: manualità e qualifica termoidraulica"), (*_IMPIANTI, "Patentino F-Gas se si toccano i climatizzatori"), ("calendly", "dropbox")),
    "caldaie": ((f"tecnico caldaie: abilitazione sul gas, analisi dei fumi, patente B, {_SICUREZZA}", "addetto alle chiamate: agenda e telefono"), (*_IMPIANTI, "Taratura dell'analizzatore dei fumi", "Accesso al catasto degli impianti"), ("calendly", "jotform")),
    "condizionatori": ((f"frigorista: patentino F-Gas, vuoto e ricarica, lavori in quota, patente B, {_SICUREZZA}",), (*_IMPIANTI, "Patentino F-Gas di ognuno", "Certificazione F-Gas dell'impresa"), ("calendly", "dropbox")),
    "depuratori": (("tecnico: idraulica di base, analisi dell'acqua, patente B", "venditore a domicilio: tesserino, buona parlantina, patente B"), ("DURC", "Assicurazione RC", "Taratura degli strumenti", "Formazione sulla sicurezza"), ("calendly", "hubspot")),
    "fotovoltaico": ((f"installatore: lavori in quota, attestato PES o PAV, patente B, {_SICUREZZA}", "progettista: pratiche di connessione e GSE"), (*_IMPIANTI, "Formazione per i lavori in quota"), ("hubspot", "dropbox", "monday")),
    "tetti": ((f"copritetto o lattoniere: lavori in quota, uso delle linee vita e dei DPI di terza categoria, {_SICUREZZA}",), (*_CANTIERE, "Formazione per i lavori in quota", "Verifica delle linee vita"), ("dropbox", "monday")),
    "edilizia": ((f"muratore: esperienza di cantiere, lettura dei disegni, 16 ore di primo ingresso, {_SICUREZZA}", "escavatorista: abilitazione alle macchine", "capocantiere: corso da preposto"), (*_CANTIERE, "Abilitazioni alle macchine", "Notifica preliminare"), ("dropbox", "monday", "airtable")),
    "imbianchini": ((f"imbianchino o cartongessista: rasature e finiture, trabattello, patente B, {_SICUREZZA}",), _CANTIERE, ("canva", "dropbox")),
    "serramenti": ((f"posatore: qualifica di posa UNI 11673, uso di silicone e schiume, patente B, {_SICUREZZA}", "addetto alle misure: precisione e disegno"), ("DURC", "Patente a crediti", "Assicurazione RC", "Formazione sulla sicurezza", "Marcatura CE e dichiarazioni di prestazione"), ("dropbox", "hubspot")),
    "falegnami": ((f"falegname: macchine tradizionali o a controllo numerico, montaggio, {_SICUREZZA}",), ("DVR con polveri e rumore", "Visite mediche", "Verifica dell'aspirazione", "Formazione sulla sicurezza", "Estintori"), ("dropbox", "canva")),
    "giardinieri": ((f"giardiniere: potature, macchine a motore, patente B, {_SICUREZZA}", "chi tratta: patentino per i prodotti fitosanitari"), ("Qualifica di manutentore del verde", "Patentino fitosanitario", "DURC", "Assicurazione RC", "Formazione sulla sicurezza"), ("calendly", "dropbox")),
    "pulizie": ((f"addetto alle pulizie: affidabilità, orari presto o tardi, {_SICUREZZA}", "caposquadra: turni, patente B"), ("DURC", "Assicurazione RC", "Schede di sicurezza dei prodotti", "Visite mediche", "Formazione sulla sicurezza"), ("jotform", "calendly")),
    "sicurezza": ((f"tecnico di impianti di allarme: reti, cablaggi, telecamere, patente B, {_SICUREZZA}",), (*_IMPIANTI, "Nomina per la privacy sulle videoriprese"), ("calendly", "dropbox")),
    "piscine": ((f"manutentore: chimica dell'acqua, pompe e filtri, patente B, {_SICUREZZA}", "assistente bagnanti: brevetto valido"), ("DURC", "Assicurazione RC", "Schede di sicurezza dei prodotti chimici", "Formazione sulla sicurezza"), ("calendly", "jotform")),
    "ascensori": ((f"ascensorista: certificato di abilitazione prefettizio, reperibilità, patente B, {_SICUREZZA}",), (*_IMPIANTI, "Certificato di abilitazione di ognuno", "Verifica biennale di ogni impianto"), ("calendly", "dropbox")),
    "traslochi": ((f"traslocatore: forza e cura, montaggio mobili, {_SICUREZZA}", "autista: patente C e CQC"), ("Albo degli autotrasportatori", "DURC", "Assicurazione della merce", "Visite mediche", "Abilitazione alla piattaforma"), ("jotform", "calendly")),
    "ricambi": (("banconista: conoscenza dei ricambi e dei cataloghi, computer, contatto col pubblico", "magazziniere: carrello elevatore"), (*_NEGOZIO, "Ritiro di batterie e oli usati"), ("wix", "zapier")),
    "officine": ((f"meccanico: diagnosi elettronica, patente B, {_SICUREZZA}; attestato PES o PAV per ibride ed elettriche", "accettatore: preventivi e contatto col cliente"), (*_OFFICINA, "Responsabile tecnico"), ("calendly", "dropbox")),
    "carrozzerie": ((f"carrozziere o verniciatore: smontaggio, lattoneria, tintometro, {_SICUREZZA}",), (*_OFFICINA, "Emissioni della cabina di verniciatura", "Visite mediche"), ("dropbox", "calendly")),
    "gommisti": ((f"gommista: smontaggio ed equilibratura, assetto, velocità nei cambi stagione, {_SICUREZZA}",), (*_OFFICINA, "Ritiro degli pneumatici fuori uso"), ("calendly", "jotform")),
    "concessionari": (("venditore: trattativa, finanziamenti, patente B", "addetto alle pratiche: passaggi di proprietà"), ("Licenza e registro dell'usato", "Assicurazione dei veicoli in prova", "Targhe prova", "Privacy dei clienti"), ("hubspot", "canva", "wix")),
    "noleggio": (("addetto al banco: inglese, contratti, controllo dei danni, patente B", "preparatore: lavaggio e consegne"), ("SCIA noleggio", "Assicurazione di ogni veicolo", "Revisione di ogni veicolo", "Bollo di ogni veicolo"), ("jotform", "cal_com")),
    "trasporti": (("autista: patente C o CE, CQC, carta tachigrafica, disponibilità ai viaggi", "magazziniere: abilitazione al carrello elevatore", "addetto al traffico: pianificazione dei giri"), ("CQC e carta tachigrafica di ognuno", "Revisione dei mezzi", "Verifica del tachigrafo (ogni due anni)", "Assicurazione dei mezzi e della merce", "Iscrizione all'Albo", "DURC"), ("monday", "zapier")),
    "ncc": (("conducente: patente B con KB, iscrizione al ruolo, lingue, guida prudente",), ("Autorizzazione del Comune", "KB e ruolo di ogni conducente", "Revisione ogni anno", "Assicurazione dei mezzi", "Foglio di servizio elettronico"), ("cal_com", "jotform")),
    "abbigliamento": (("addetto vendita: accoglienza, vetrina e cassa, disponibilità nei fine settimana", "visual: allestimenti"), _NEGOZIO, ("canva", "wix", "klaviyo")),
    "ferramenta": ((f"banconista: conoscenza dei materiali, taglio e chiavi, {_SICUREZZA}", "magazziniere: carrello elevatore"), (*_NEGOZIO, "Abilitazione al carrello elevatore"), ("canva", "wix")),
    "ingrosso": (("magazziniere: carrello elevatore e lettore di codici", "agente: portafoglio clienti, patente B", "autista: patente adatta al mezzo"), ("Abilitazione al carrello elevatore", "Assicurazione della merce", "Verifica delle scaffalature", "Formazione sulla sicurezza"), ("hubspot", "airtable", "zapier")),
    "alimentari": (("banconista: taglio, igiene, attestato HACCP, cassa", "scaffalista: scadenze e rotazione della merce"), (*_CIBO, "Verifica delle bilance", "Verifica del registratore di cassa (ogni due anni)"), ("canva", "wix")),
    "ottici": (("ottico: abilitazione professionale", "addetto vendita: montature e accoglienza"), ("Abilitazione e formazione dell'ottico", "Registrazione al Sistema Tessera Sanitaria", "Taratura degli strumenti", "Privacy dei clienti"), ("cal_com", "canva")),
    "ecommerce": (("addetto agli ordini: imballo, resi, precisione", "assistenza clienti: scrittura chiara, inglese", "marketing: annunci e newsletter"), ("Condizioni di vendita e recesso", "Privacy e cookie", "Contratti con corrieri e pagamenti", "Registrazione OSS per le vendite in Europa"), ("klaviyo", "wix", "canva", "intercom")),
    "negozi": (("addetto vendita: accoglienza, cassa, disponibilità nei fine settimana",), _NEGOZIO, ("canva", "wix")),
    "ristoranti": (("cameriere: attestato HACCP, tre piatti, comande, un po' di inglese, sere e fine settimana", "cuoco o pizzaiolo: attestato HACCP, linea e preparazioni, allergeni", "lavapiatti: attestato HACCP, resistenza"), (*_CIBO, "Verifica del registratore di cassa (ogni due anni)", "Licenza musica (SIAE)", "Pulizia della canna fumaria"), ("canva", "wix", "jotform")),
    "bar": (("barista: attestato HACCP, caffetteria, velocità al banco, mattine o sere", "cameriere: comande e vassoio"), (*_CIBO, "Verifica del registratore di cassa (ogni due anni)", "Licenza musica (SIAE)", "Suolo pubblico per i tavolini"), ("canva", "wix")),
    "catering": (("cameriere per eventi: attestato HACCP, divisa, disponibilità a chiamata", "cuoco: grandi numeri e trasporto dei cibi"), (*_CIBO, "Assicurazione RC", "Mezzi per il trasporto degli alimenti"), ("canva", "gamma", "calendly")),
    "ospitalita": (("receptionist: inglese e un'altra lingua, prenotazioni, turni", "addetto ai piani: cura e velocità", "colazioni: attestato HACCP"), ("CIN esposto e negli annunci", "Schedine degli ospiti (Alloggiati Web)", "Rilevazione turistica per la Regione", "Imposta di soggiorno", "Antincendio ed estintori", "Assicurazione RC"), ("trivago", "canva", "wix")),
    "parrucchieri": (("parrucchiere: qualifica di acconciatore, colore e piega, cura del cliente", "apprendista: scuola di acconciatura"), ("Responsabile tecnico abilitato", "SCIA", "Schede dei prodotti", "Verifica del registratore di cassa (ogni due anni)", "Formazione sulla sicurezza"), ("cal_com", "canva")),
    "estetisti": (("estetista: qualifica di estetista, uso dei macchinari, riservatezza", "onicotecnica: corsi riconosciuti nella Regione"), ("Responsabile tecnico abilitato", "SCIA", "Schede e manutenzione dei macchinari", "Consensi delle clienti", "Verifica del registratore di cassa (ogni due anni)"), ("cal_com", "jotform", "canva")),
    "palestre": (("istruttore: laurea in scienze motorie o qualifica riconosciuta, primo soccorso e defibrillatore", "addetto alla reception: abbonamenti e cassa"), ("Certificati medici dei soci", "Defibrillatore e addetti formati", "Assicurazione", "Licenza musica (SIAE)", "Manutenzione delle macchine"), ("jotform", "canva", "cal_com")),
    "studi_medici": (("segretaria di studio: agenda, telefono, riservatezza", "assistente di studio odontoiatrico (ASO): attestato e aggiornamento annuale", "professionista sanitario: iscrizione all'albo"), ("Registrazione al Sistema Tessera Sanitaria", "Rifiuti sanitari", "Autorizzazione sanitaria", "Crediti ECM", "Assicurazione professionale", "Manutenzione degli apparecchi", "Privacy e consensi"), ("cal_com", "jotform")),
    "veterinari": (("veterinario: iscrizione all'albo", "tecnico veterinario: attestato, contenimento degli animali", "addetto alla reception: agenda e urgenze"), ("Registrazione al Sistema Tessera Sanitaria", "Rifiuti sanitari", "Registro dei farmaci", "Crediti formativi", "Assicurazione professionale"), ("cal_com", "jotform")),
    "commercialisti": (("contabile: prima nota, IVA, bilanci, programmi di studio", "praticante: laurea in economia"), (*_STUDIO, "Antiriciclaggio: verifiche dei clienti"), ("dropbox", "notion", "calendly")),
    "consulenti_lavoro": (("addetto paghe: cedolini, UNILAV, contratti collettivi", "praticante: laurea adatta all'esame"), (*_STUDIO, "Antiriciclaggio: verifiche dei clienti"), ("dropbox", "notion", "calendly")),
    "avvocati": (("segretaria legale: processo telematico, agenda delle udienze, riservatezza", "praticante: laurea in giurisprudenza"), (*_STUDIO, "Antiriciclaggio: verifiche dei clienti"), ("dropbox", "notion", "calendly")),
    "tecnici": (("disegnatore: CAD e BIM, computi", "tecnico: abilitazione, pratiche edilizie, patente B"), (*_STUDIO, "Aggiornamento da coordinatore della sicurezza", "Taratura degli strumenti"), ("dropbox", "miro", "monday")),
    "immobiliari": (("agente immobiliare: patentino e iscrizione, patente B, buona parlantina", "addetto agli annunci: foto e testi"), ("Tesserino e iscrizione alla Camera di commercio", "Assicurazione professionale", "Moduli depositati", "Antiriciclaggio: verifiche dei clienti", "Privacy dei clienti"), ("calendly", "hubspot", "canva")),
    "assicurazioni": (("collaboratore: iscrizione alla sezione E del RUI, 60 ore di formazione, vendita", "impiegato: polizze e sinistri"), ("Iscrizione al RUI", "Aggiornamento IVASS (30 ore l'anno)", "Assicurazione professionale", "Privacy dei clienti"), ("hubspot", "calendly")),
    "informatica": (("sviluppatore: linguaggi e progetti da mostrare, Git, inglese tecnico", "sistemista: reti, server, reperibilità"), ("Licenze dei programmi", "Domini e certificati dei clienti", "Nomine per la privacy", "Assicurazione professionale"), ("github", "linear", "sentry", "atlassian")),
    "marketing": (("social media manager: lavori da mostrare, testi e grafica", "grafico: programmi di impaginazione", "account: clienti e scadenze"), ("Licenze di foto, caratteri e programmi", "Contratti e canoni dei clienti", "Privacy delle campagne"), ("canva", "figma", "klaviyo", "monday")),
    "fotografi": (("assistente: luci, seconda macchina, patente B", "chi fa la postproduzione: ritocco e montaggio"), ("Liberatorie firmate", "Assicurazione dell'attrezzatura", "Attestato per il drone", "Privacy delle immagini"), ("dropbox", "calendly", "youtube")),
    "eventi": (("assistente agli eventi: organizzazione, fine settimana, patente B", "hostess o steward: lingue e presenza"), ("Permessi del Comune e SIAE", "Assicurazione dell'evento", "Contratti coi fornitori", "Piano di sicurezza"), ("canva", "monday", "gamma")),
    "formazione": (("docente: titoli ed esperienza sulla materia", "segreteria: iscrizioni e pagamenti"), ("Accreditamento", "Attestati dei docenti", "Privacy degli iscritti", "Estintori ed evacuazione"), ("jotform", "canva", "fireflies")),
    "tipografie": ((f"operatore di stampa: macchine offset o digitali, colore, {_SICUREZZA}", "grafico: prestampa e file di stampa"), ("Rifiuti di inchiostri e solventi", "Manutenzione delle macchine", "Formazione sulla sicurezza", "Estintori"), ("canva", "figma", "dropbox")),
    "produzione": ((f"operaio di produzione: macchine, turni, precisione, {_SICUREZZA}", "addetto al controllo qualità: strumenti di misura"), ("DVR", "Visite mediche", "Verifica di macchine e sollevatori", "Emissioni e rifiuti", "Certificazioni di qualità", "Estintori"), ("monday", "airtable", "zapier")),
    "agricoltura": ((f"operaio agricolo: raccolta e potatura, stagionalità, {_SICUREZZA}", "trattorista: abilitazione al trattore", "chi tratta: patentino fitosanitario"), ("Patentino fitosanitario di ognuno", "Controllo delle irroratrici", "Revisione dei trattori", "Quaderno di campagna", "Registri di cantina o olio (SIAN)", "Fascicolo aziendale"), ("canva", "wix", "klaviyo")),
    "associazioni": (("istruttore: qualifica della federazione, primo soccorso, certificato del casellario se lavora coi minori", "segreteria: tesseramenti e quote"), ("Certificati medici degli atleti", "Affiliazione e tesseramenti", "Assicurazione", "Defibrillatore", "Rendiconto da approvare ogni anno", "Safeguarding: responsabile e regole"), ("jotform", "canva")),
    "altro": ((), ("DURC", "Assicurazione RC", "Formazione sulla sicurezza", "Estintori"), ("canva", "zapier")),
}


def scheda(settore: str) -> dict:
    figure, carte, app = _M.get(settore) or _M["altro"]
    return {"figure": list(figure), "carte": list(carte), "app": list(dict.fromkeys([*_UFFICIO, *app]))}


def app_consigliate(settore: str) -> list[dict]:
    """I connettori che servono di piu' a questo mestiere, prima quelli suoi. «attivo»: si puo' collegare adesso."""
    from . import connettori
    suoi = scheda(settore)["app"]
    ordine = [*suoi[:3], *suoi[len(_UFFICIO):], *suoi[3:len(_UFFICIO)]]
    return [{"id": s, "nome": connettori.CATALOGO[s]["nome"], "perche": PERCHE[s], "attivo": connettori.attivo(s)} for s in ordine if s in connettori.CATALOGO]


def iva_di_partenza(settore: str, regime: str = "ordinario") -> tuple[int, str]:
    return (0, "N2.2") if regime == "forfettario" else _IVA.get(settore, (22, ""))


def solo_carta(settore: str, doc: dict) -> bool:
    """Una cura fatta a una persona: niente fattura elettronica. Nello studio medico si riconosce dalla riga senza IVA (una vendita con l'IVA resta normale)."""
    c = doc.get("cliente") or {}
    if settore != "studi_medici" or c.get("piva") or doc.get("tipo") == "preventivo" or (c.get("nazione") or "IT") != "IT":
        return False
    if re.fullmatch(r"\d{11}", str(c.get("cf") or "").strip()):   # un codice fiscale di 11 cifre e' di un ente (condominio, associazione), non di una persona
        return False
    return any(int(r.get("iva") or 0) == 0 for r in doc.get("righe") or [])


# ------------------------------------------------------------------------------------------ assumere una persona
_ASSUMERE = re.compile(r"\bassum(?:ere|iamo|o|i|ete|erl[oaie])\b|\bassunzion\w*|\bannunci[oa]? (?:di|per un lavoro|di lavoro|per (?:un|una|cercare|trovare|assumere))\b.{0,40}|\bcandidat[oiae]\b|\bcolloqui[oa]?\b|\bcurricul\w+|"
                       r"\bcerc(?:o|hiamo|are) (?:del )?personale\b|\b(?:nuov[oa]|un altro|un'altra) (?:dipendente|collega|camerier[ea]|commess[oa]|operai[oa]|segretari[oa])\b|\bofferta di lavoro\b|\bcost\w*\b.{0,80}\blord[oi] al mese\b|\bcost\w*\b.{0,80}\bal mese lord[oi]\b|\bcost\w*\b.{0,60}\b\d{3,5}\b.{0,12}\blord[oi]\b|\bstipendio lordo\b")
_ANNUNCIO_VENDITA = re.compile(r"\bannunci[oa]?\b(?!.{0,60}\b(?:lavoro|personale|assum|cerc|camerier|commess|operai|autist|barist|cuoc|cuoch|segretari|tecnic|dipendent|collaborator|apprendist))")
_SCRIVE_RIGA = re.compile(r"\b(?:segna|aggiungi|registra|inserisci|sposta|aggiorna|scarta|modifica|cancella)\b")


def parla_di_assumere(piatta: str) -> bool:
    if re.search(r"\b(?:mi serve|ci serve|cerco|cerchiamo) un[oa]?'?.{0,40}\b(?:barist|camerier|cuoc|cuoch|lavapiatt|commess|cassier|operai|muratore|idraulic|elettricist|meccanic|autist|magazzinier|segretari|impiegat|receptionist|estetist|parrucchier|tecnic|apprendist|dipendent|collaborator|aiutant|add?ett)", piatta) and re.search(r"\bannuncio\b", piatta):
        return True
    return bool(_ASSUMERE.search(piatta)) and not (_ANNUNCIO_VENDITA.search(piatta) and not re.search(r"\bassum|\bcandidat|\bcolloqui", piatta))


def ordine_di_scrivere(piatta: str) -> bool:
    return bool(_SCRIVE_RIGA.search(piatta))


def _costo(piatta: str) -> str:
    """Quanto costa una persona all'azienda: il conto lo fa il programma, e solo da un lordo detto da lui."""
    m = re.search(r"(\d{1,3}(?:\.\d{3})+|\d{3,5})(?:,\d{1,2})?\s*(?:euro|€)?\s*(?:lord[oi]|al mese lord[oi])", piatta) if "lord" in piatta else None
    if not m:
        return ("- IL COSTO: non sai lo stipendio, quindi non dire nessuna cifra, nemmeno indicativa, e nessuna percentuale. Di' che dipende da lordo mensile, livello, ore e contributi, chiedi il lordo e le ore per fare il conto, "
                "e che la cifra precisa la dà il consulente del lavoro")
    lordo = float(m[1].replace(".", ""))
    basso, alto = lordo * 13 * 1.35 / 12, lordo * 14 * 1.42 / 12
    cifra = lambda x: f"{round(x / 10) * 10:,.0f}".replace(",", ".")   # noqa: E731
    return (f"- IL COSTO, conto già fatto da {cifra(lordo)} € lordi al mese: all'azienda circa {cifra(basso)}-{cifra(alto)} € al mese in media su 12 mesi (13 o 14 mensilità, contributi intorno al 28-34% e liquidazione), "
            f"cioè circa {cifra(basso * 12)}-{cifra(alto * 12)} € l'anno. È una stima: quella precisa la dà il consulente del lavoro, e ci possono essere sgravi. Usa queste cifre, non rifarle")


def nota_assumere(settore: str, azienda: str, posizioni: list[str], candidati: list[str], resta: float | None, piatta: str) -> str:
    """Quello che Jack deve sapere per dare una mano ad assumere: il mestiere, i dati del Team e le regole."""
    s = scheda(settore)
    righe = ["ASSUMERE UNA PERSONA:"]
    if azienda:
        righe.append(f"- l'azienda: {azienda}")
    if s["figure"]:
        righe.append("- chi si cerca di solito in questo mestiere, e che cosa deve avere:\n  " + "\n  ".join(s["figure"]))
    if posizioni:   # se non ce ne sono si tace: un'AI cominciava l'annuncio con «non ho trovato posizioni nella scheda»
        righe.append("- posizioni aperte (scheda personale.posizioni):\n  " + "\n  ".join(posizioni[:10]))
    if candidati:
        righe.append("- candidati (scheda personale.candidati):\n  " + "\n  ".join(candidati[:25]))
    if resta is not None:
        righe.append(f"- quello che resta all'azienda in media ogni mese, prima di questa persona: {resta:.0f} €")
    if re.search(r"\bcost|\bquanto\b|\bpermett|\bspend|\bconvien", piatta):
        righe.append(_costo(piatta))
    righe.append("- REGOLE: nell'annuncio vanno scritti per obbligo la retribuzione iniziale o la fascia e il nome del contratto collettivo: quello che non sai mettilo tra [parentesi quadre] e chiedilo a chi scrive, dandogli del tu. Nell'annuncio non citare leggi. L'annuncio è rivolto a persone "
                 "di ogni sesso, senza età, nazionalità o aspetto. Al colloquio non si chiede: quanto prendeva prima, figli, gravidanza o matrimonio, salute, religione, politica, sindacato. Si chiede solo quello che serve al lavoro. "
                 "I curriculum si tengono solo per il tempo della selezione")
    righe.append("- PRIMA CHE COMINCI: scegliere contratto collettivo e livello; avere dalla persona codice fiscale, documento e IBAN; comunicazione UNILAV entro il giorno prima; lettera di assunzione con le informazioni sul rapporto di lavoro; formazione sulla sicurezza; visita medica se il lavoro la richiede. "
                 "Le pratiche le fa il consulente del lavoro")
    if re.search(r"\bchi\b|\bquale\b|\bconfront|\bmigliore\b", piatta) and candidati:
        righe.append("- confronta i candidati solo su esperienza, requisiti e disponibilità; la scelta è di chi assume")
    return "\n".join(righe)


def carte(settore: str) -> str:
    return ", ".join(scheda(settore)["carte"])
