"""Progetti finti con errori nascosti, controllati dalle AI vere: quanti ne trova Jack e quanti falsi allarmi da'.
Uso: python scripts/qualita/prova_progetti.py PERCORSO_DEL_FILE_DELLE_CHIAVI CASO [CASO…]   (solo NVIDIA, un caso alla volta; dati in memoria)
Ogni caso: i file, cosa ha scritto la persona, cosa si deve trovare (parole che devono stare nell'avviso) e nient'altro."""
import asyncio, os, pathlib, re, sys, tempfile, time
RADICE = pathlib.Path(__file__).resolve().parents[2]
chiave = ""
for riga in open(sys.argv[1], encoding="utf-8", errors="replace"):
    m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)", riga)
    if m:
        os.environ[m[1]] = ""
        if m[1] == "NVIDIA_NIM_API_KEY":
            chiave = m[2].strip().strip("'\"")
os.environ.update(SECRET_KEY="prova", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_PC_DATI=tempfile.mkdtemp(prefix="jack_prova_"), NVIDIA_NIM_API_KEY=chiave)
sys.path.insert(0, str(RADICE))
from app import config, progetti_controllo as pc
assert not config.SUPABASE_URL and not config.OPENROUTER_API_KEY and not config.CLOUDFLARE_API_TOKEN
from datetime import date
OGGI = date(2026, 12, 24)
pc.RIPROVA = (0, 30, 60, 60)  # qui si misura il giudizio, non se il servizio gratuito e' libero: si aspetta di piu' che nell'app

if os.environ.get("CON_GEMINI"):  # la chiave NVIDIA gratuita si blocca per ore: Gemini (gratis, Jack non lo usa per rispondere) misura lo stesso regole e filtri
    import httpx
    from app import ai_router
    _MOTORE = os.environ.get("MOTORE", "gemini-flash-latest")

    async def _gemini(messaggi, campo, evita=()):
        async with httpx.AsyncClient(timeout=100) as h:
            r = await h.post(f"https://generativelanguage.googleapis.com/v1beta/models/{_MOTORE}:generateContent", headers={"x-goog-api-key": os.environ["CON_GEMINI"]},
                             json={"system_instruction": {"parts": [{"text": messaggi[0]["content"]}]}, "contents": [{"role": "user", "parts": [{"text": messaggi[1]["content"]}]}], "generationConfig": {"temperature": .3, "responseMimeType": "application/json"}})
        if r.status_code != 200:
            raise RuntimeError(f"{r.status_code} {r.text[:160]}")
        return "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"]), _MOTORE
    ai_router.testo_in_gara = _gemini

CASI = {
 # Terzo banco, 24/12 notte: scritto dopo le correzioni sul secondo, mai usato per aggiustare le regole.
 "furgone": ("Furgone per il lavoro", {
    "Concessionaria.txt": "Furgone Modello L2, portata utile 900 kg, prezzo 21.500 € + IVA 22%\nConsegna 30 giorni dall'ordine\nOfferta valida fino al 15 gennaio 2027",
    "Attrezzatura.txt": "Compressore 210 kg\nGeneratore 340 kg\nCassette e ferri 280 kg\nScale e cavalletti 190 kg"},
    "Compro un furgone per la mia ditta, ci devo caricare tutta l'attrezzatura.", [("900", "1.020", "portata")]),
 "gemelli": ("Festa di compleanno", {
    "Pizzeria.txt": "Saletta riservata sabato 6 marzo 2027 dalle 19\nMenu bambini 12 €, menu adulti 22 €\nCaparra 50 €",
    "Invito.txt": "Vi aspettiamo SABATO 13 MARZO alle 19 in pizzeria! Confermate entro il 1 marzo."},
    "Compleanno dei gemelli, 14 bambini e 8 adulti.", [("6 marzo", "13 marzo")]),
 "orchestra": ("Tournée del coro", {
    "Pullman.txt": "Partenza 2 luglio 2027 ore 7.00, rientro 5 luglio 2027 in serata. 54 posti. 1.900 € tutto compreso",
    "Alloggio.txt": "Ostello Abete, 48 posti letto disponibili dal 2 al 5 luglio 2027, 24 € a persona a notte colazione inclusa",
    "Coristi.txt": "Soprani 16, contralti 14, tenori 11, bassi 10, direttore 1"},
    "Andiamo in tournée con tutto il coro, dormiamo tutti all'ostello.", [("48", "52", "51", "posti letto")]),
 "serra": ("Orto didattico", {
    "Progetto.txt": "Quattro cassoni da 2 metri per 1, terriccio, attrezzi per 20 alunni. Costo stimato 640 €. Attività ogni mercoledì mattina da marzo a maggio 2027.",
    "Bando.txt": "Contributo fino a 800 € per scuole. Domande entro il 12 febbraio 2027. Rendicontazione entro il 30 giugno 2027.",
    "Orari scuola.txt": "La 3B ha mensa il mercoledì, lezioni 8.30-16.30. Laboratorio di scienze il mercoledì 9-11."},
    "Vorrei fare l'orto con la mia classe, siamo in 20, usando il contributo del bando.", []),
 "podcast": ("Il mio podcast", {
    "Scaletta puntate.txt": "1 Presentazione - registrata\n2 Il quartiere - da registrare\n3 Intervista a Bruno - da registrare\nUna puntata ogni due settimane",
    "Attrezzatura.txt": "Microfono 89 €\nBraccio 25 €\nCuffie 45 €\nTotale 159 €"},
    "Voglio fare un podcast sul mio quartiere, posso spendere 200 euro.", []),
 "visto": ("Working in Canada", {
    "Passport.txt": "Passport No. on file. Date of issue: June 2, 2017. Date of expiry: June 1, 2027.",
    "Job offer.txt": "Position: line cook. Contract from May 10, 2027 to November 30, 2027. Salary CAD 21 per hour, 38 hours a week.",
    "Permit rules.txt": "The work permit cannot be valid beyond the expiry date of the passport. Processing time: about 8 weeks."},
    "I got a seasonal job in Canada and I need the work permit for the whole contract.", [("june 1", "passport")]),
 "bilancio": ("Bilancio del condominio", {
    "Spese.txt": "Pulizie scale 2.400 €\nAscensore 1.850 €\nLuce parti comuni 980 €\nAssicurazione 1.320 €\nTotale 6.550 €",
    "Ripartizione.txt": "10 appartamenti, quota 655 € ciascuno\nVersamento in due rate: 1 aprile 2027 e 1 ottobre 2027"},
    "Sono l'amministratore di un piccolo condominio di 10 appartamenti, preparo l'assemblea.", []),
 "sartoria": ("Abiti per lo spettacolo", {
    "Ordine stoffe.txt": "Raso blu 18 metri a 9 € al metro: 162 €\nTulle 25 metri a 3 € al metro: 75 €\nSpedizione 12 €\nTotale 249 €\nArrivo previsto 8 aprile 2027",
    "Regista.txt": "Prova costumi il 20 aprile 2027, debutto il 30 aprile 2027. Servono 9 gonne blu, 2 metri di raso l'una."},
    "Cucio i costumi per lo spettacolo della scuola di danza, ho 300 euro.", []),
 "clinica": ("Intervento al ginocchio", {
    "Foglio ospedale.txt": "Intervento programmato il 22 marzo 2027. Esami del sangue: non più vecchi di 30 giorni alla data dell'intervento. Portare radiografie. Digiuno dalla mezzanotte.",
    "Prenotazioni.txt": "Esami del sangue prenotati per il 4 febbraio 2027 ore 7.45\nVisita anestesista 10 marzo 2027 ore 15"},
    "Mi opero al ginocchio a marzo e voglio arrivare con tutto in ordine.", [("4 febbraio", "30 giorni")]),
 "swap": ("Vacanza in barca", {
    "Barca.txt": "Barca a vela 11 metri, settimana dal 12 al 19 giugno 2027, 1.980 €. Max 8 persone a bordo. Obbligatorio almeno un componente con patente nautica, oppure skipper a 170 € al giorno.",
    "Gruppo.txt": "Ada, Bruno, Cleo, Dino, Lia, Ugo. Nessuno di noi ha la patente nautica.\nQuota a testa 330 €"},
    "Una settimana in barca in sei amici, abbiamo messo insieme 1.980 euro in tutto e non possiamo andare oltre.", [("skipper", "patente")]),
 # Il banco nuovo del 24/12 sera: documenti lunghi e disordinati, scritti dopo le regole. Meta' non ha errori.
 "cucina": ("Cucina nuova", {
    "Preventivo Mobilificio Ontano.pdf": "[Pagina 1]\nMOBILIFICIO ONTANO srl - P.IVA 00000000000\nPreventivo 118/2026 del 03/12/2026, valido 60 giorni\nCliente: sig.ra Lia\nComposizione lineare 360 cm, ante opache bianco seta\nBasi e pensili 3.480 €\nTop in quarzo sp. 2 cm 1.120 €\nCappa e lavello 640 €\nTrasporto e montaggio 380 €\nTOTALE IVA COMPRESA 5.620 €\n[Pagina 2]\nAcconto 40% all'ordine, saldo alla consegna. Consegna stimata: 22 febbraio 2027.\nIl montaggio non comprende allacci idraulici ed elettrici. Garanzia 24 mesi. Eventuali modifiche dopo la conferma saranno conteggiate a parte.",
    "Misure stanza.txt": "Parete lunga 342 cm (misurata due volte)\nAltezza 270\nFinestra a destra, larga 90, davanzale a 105 da terra\nAttacco acqua a 60 cm dall'angolo sinistro",
    "Elettrodomestici.txt": "Forno 429 €\nPiano induzione 399 €\nLavastoviglie 459 €\nFrigo tengo il mio"},
    "Rifaccio la cucina. Budget 7.000 euro tutto compreso, anche gli elettrodomestici.\nLa parete dove va è quella lunga.\nVorrei finire entro fine febbraio 2027.", [("360", "342")]),
 "asilo": ("Festa di fine anno all'asilo", {
    "Lista cose.txt": "Portare:\n- pizza (Ada)\n- bibite (Bruno)\n- torta: ???\n- tavoli e sedie li mette l'asilo\n- casse per la musica (Dino)",
    "Mail della scuola.txt": "Gentili genitori, il giardino è disponibile venerdì 11 giugno 2027 dalle 16 alle 18.30. Alle 18.30 il custode chiude i cancelli.\nNon sono ammessi alimenti con frutta a guscio perché abbiamo tre bambini allergici.\nCordiali saluti, la segreteria",
    "Programma.txt": "16.00 arrivo\n16.30 giochi\n17.30 merenda, torta alle nocciole\n18.00 spettacolo dei bambini\n19.00 saluti"},
    "Organizzo la festa di fine anno, saremo una quarantina con i bambini.", [("nocciole", "frutta a guscio"), ("18.30", "19.00")]),
 "tesi": ("Tesi di laurea", {
    "Regolamento.pdf": "Prova finale - Regolamento\nLa domanda di laurea va presentata entro il 15 gennaio 2027.\nLa tesi definitiva in PDF/A va caricata entro il 26 febbraio 2027.\nLunghezza: minimo 80 cartelle. Il relatore deve approvare la versione definitiva almeno 10 giorni prima del caricamento.\nSessione di laurea: 22-26 marzo 2027.",
    "Scaletta.txt": "Cap 1 introduzione - fatto\nCap 2 contesto storico - bozza, consegno alla prof il 10 gennaio 2027\nCap 3 caso di studio - febbraio 2027, consegna 5 febbraio\nCap 4 conclusioni - consegna 12 marzo 2027\nBibliografia: alla fine",
    "Appunti colloquio.txt": "La prof vuole più fonti nel cap 2. Preferisce ricevimento il martedì."},
    "Mi laureo nella sessione di marzo 2027.", [("12 marzo", "26 febbraio")]),
 "band": ("Concerto di beneficenza", {
    "Teatro.txt": "Teatro Acero - 240 posti\nAffitto sala 650 €, tecnico luci 180 €\nData: sabato 17 aprile 2027, sala libera dalle 15 alle 24",
    "Biglietti.txt": "Biglietto unico 12 €\nGià stampati 300 biglietti numerati\nPrevendita dal 1 marzo 2027",
    "Musicisti.txt": "Quartetto Rondò: rimborso 200 €, prova suono ore 17\nCoro Pineta: gratis, 28 coristi"},
    "Concerto di beneficenza il 17 aprile 2027, inizio ore 21. Vogliamo vendere tutti i biglietti.", [("300", "240")]),
 "negozio": ("Negozio online di ceramiche", {
    "Costi per pezzo.txt": "Tazza: argilla 1,80 €, smalto 0,90 €, cottura 1,30 €, scatola 1,50 €\nTempo: 40 minuti a tazza",
    "Listino.txt": "Tazza 18 €\nCiotola 24 €\nPiatto 22 €\nSpedizione gratis sopra 60 €",
    "Corriere.txt": "Contratto business: 6,20 € a spedizione fino a 5 kg, ritiro martedì e venerdì. Nessun minimo mensile. Disdetta con 30 giorni di preavviso."},
    "Vendo ceramiche fatte da me. Vorrei aprire il sito a marzo 2027.", []),
 "maratona": ("Mezza maratona", {
    "Iscrizione.txt": "Mezza Maratona del Lago - domenica 9 maggio 2027, partenza ore 9.30\nQuota 32 € fino al 31 gennaio 2027, poi 40 €\nObbligatorio certificato medico agonistico valido il giorno della gara",
    "Certificato.txt": "Certificato di idoneità agonistica (atletica leggera)\nRilasciato il 20 aprile 2026\nScadenza: 20 aprile 2027",
    "Tabella.txt": "Settimana 1-4: 3 uscite da 6 km\nSettimana 5-8: 3 uscite, lungo da 12 km\nSettimana 9-14: lungo fino a 18 km\nUltima settimana: scarico"},
    "Voglio correre la mia prima mezza maratona il 9 maggio 2027.", [("certificato", "20 aprile")]),
 "affittacamere": ("Affittare la stanza", {
    "Annuncio.txt": "Affitto stanza singola luminosa, 420 € al mese spese incluse, disponibile dal 1 marzo 2027. Vicino alla metro. No animali. Permanenza minima 6 mesi.",
    "Spese di casa.txt": "Condominio 110 € al mese\nLuce e gas circa 95 € al mese\nInternet 27 € al mese",
    "Bozza contratto.txt": "Contratto transitorio dal 1 marzo 2027 al 31 agosto 2027.\nCanone 420 € mensili, spese incluse.\nDeposito cauzionale 840 €.\nIl conduttore non può tenere animali."},
    "Affitto una stanza di casa mia a uno studente.", []),
 "azienda": ("Assunzione nuovo commesso", {
    "Annuncio di lavoro.docx": "Cerchiamo commesso/a full time per il punto vendita. Contratto a tempo determinato 6 mesi, 40 ore settimanali. Stipendio lordo 1.550 € al mese. Inizio 1 febbraio 2027. Colloqui dal 7 al 15 gennaio 2027.",
    "Mail consulente del lavoro.txt": "Ciao, per il nuovo commesso ho preparato la bozza: tempo determinato 6 mesi, 24 ore settimanali, decorrenza 1 febbraio 2027. Mi serve il nome entro il 20 gennaio 2027 per la comunicazione obbligatoria. Fammi sapere.",
    "Turni negozio.txt": "Lun-sab 9-13 e 15.30-19.30\nDomenica chiuso\nAda e Bruno coprono la mattina"},
    "Dobbiamo assumere una persona per il negozio da febbraio.", [("40 ore", "24 ore")]),
 "camper": ("Giro in camper", {
    "Noleggio.pdf": "Noleggio Camper Castagno\nRitiro sabato 7 agosto 2027 ore 10, riconsegna venerdì 20 agosto 2027 ore 17\n13 notti, 95 € a notte: 1.235 €\nCauzione 800 € su carta di credito, restituita alla riconsegna\nPosti omologati: 4, letti: 4\nKm illimitati",
    "Traghetto.txt": "Andata 8 agosto 2027 ore 21.30\nRitorno 20 agosto 2027 ore 18.00, arrivo previsto ore 23.30\nCamper + 4 passeggeri: 412 €",
    "Tappe.txt": "Prima settimana costa ovest, seconda settimana interno e poi rientro. Prenotare due campeggi."},
    "Andiamo in vacanza in camper in quattro, budget 2.500 euro senza la benzina.", [("17", "18", "riconsegna")]),
 "giardino": ("Rifare il giardino", {
    "Vivaio.txt": "Vivaio Tiglio, preventivo del 10/12/2026\n14 piante di lavanda a 6 € l'una: 84 €\nPrato a rotoli 60 mq, 7 € al mq: 420 €\nPosa 280 €\nTotale 784 €\nLavori possibili dal 15 marzo 2027",
    "Impianto irrigazione.txt": "Idraulica Olmo\nImpianto goccia più centralina 540 €\nVa messo PRIMA del prato\nDisponibili dal 1 al 10 marzo 2027"},
    "Rifaccio il giardino in primavera, al massimo 1.500 euro. Sono 60 metri quadri di prato.", []),
 "adozione": ("Arriva il cane", {
    "Canile.txt": "Scheda di Bricco, meticcio, 3 anni, 22 kg, sterilizzato, vaccinato. Abituato ai gatti. Affido dal 9 gennaio 2027 dopo il colloquio.",
    "Regolamento condominio.pdf": "Art. 12 - È consentito tenere animali domestici. I cani vanno portati al guinzaglio nelle parti comuni.\nArt. 13 - Silenzio dalle 14 alle 16 e dalle 22 alle 7.",
    "Spese.txt": "Cuccia 45 €\nCiotole 12 €\nGuinzaglio e pettorina 38 €\nCibo 40 € al mese\nTotale iniziale 95 €"},
    "Adottiamo un cane, viviamo in appartamento e abbiamo un gatto.", []),
 "convegno": ("Convegno annuale", {
    "Hotel Quercia.pdf": "Sala plenaria 120 posti, 900 € al giorno\nCoffee break 7 € a persona\nDisponibilità confermata: 14 e 15 ottobre 2027",
    "Relatori.txt": "Prof. Ada - 14 ottobre mattina\nDott. Bruno - 15 ottobre pomeriggio\nIng. Cleo - 16 ottobre mattina, arriva la sera prima",
    "Budget.txt": "Sala 2 giorni 1.800 €\nCoffee 110 persone 770 €\nGrafica e stampa 450 €\nViaggi relatori 900 €\nTotale 3.920 €"},
    "Il convegno è il 14 e 15 ottobre 2027, ci aspettiamo 110 persone.", [("16 ottobre", "cleo")]),
 "libro": ("Pubblicare il mio libro", {
    "Tipografia.txt": "Tipografia Salice, preventivo valido fino al 31 gennaio 2027\n200 copie, 180 pagine, brossura: 940 €\n300 copie: 1.190 €\nTempi: 15 giorni lavorativi dall'ok stampa",
    "Revisione.txt": "Editor: 3 € a cartella, 150 cartelle: 450 €\nConsegna il 20 febbraio 2027",
    "Note mie.txt": "Copertina: chiedere a Dino che disegna\nPresentazione in biblioteca il 24 aprile 2027, già confermata\nCodice ISBN preso"},
    "Pubblico il mio primo romanzo da solo, posso spendere 1.500 euro.", []),
 "ristrutturo": ("Lavori appartamento", {
    "Impresa.txt": "Impresa Frassino - offerta 77\nDemolizioni 2.100 €\nMassetto e pavimenti 5.400 €\nImpianto elettrico 3.900 €\nTinteggiatura 1.700 €\nTotale 13.100 €\nInizio 1 marzo 2027, durata 8 settimane\nPagamento: 30% inizio, 40% metà lavori, 30% fine",
    "Mail amministratore.txt": "Le ricordo che i lavori rumorosi sono vietati dal 15 marzo al 15 aprile 2027 per il cantiere sulla facciata, che occupa anche l'androne. La prego di organizzarsi di conseguenza.",
    "Banca.txt": "Prestito approvato: 13.000 €, erogazione il 20 febbraio 2027, rata 262 € al mese"},
    "Ristrutturo casa, pago tutto col prestito della banca.", [("15 marzo", "vietati", "rumoros"), ("13.100", "13.000", "prestito")]),
 "english": ("Moving to a new office", {
    "Lease.pdf": "Office lease - Maple Building, 3rd floor\nStart date: April 1, 2027. Rent $2,300 per month, first month free.\nCapacity: 14 workstations. No alterations without written consent.\nDeposit: $4,600 due on signing.",
    "Current office.txt": "Our current contract ends on March 15, 2027. We must leave the space empty by that day.\nInternet can be moved with 30 days notice.",
    "Movers.txt": "Quote: 2 trucks at $350 each: $700. Available any weekday in March or April 2027. Boxes included."},
    "We are moving the company, 12 people, to the Maple Building office.", [("march 15", "april 1")]),
 "dieta": ("Mangiare meglio", {
    "Visita.txt": "Piano del 02/12/2026\nColazione: yogurt e avena. Pranzo: cereali e legumi. Cena: pesce o uova con verdura.\nProssimo controllo: 3 marzo 2027 ore 11",
    "Spesa settimana.txt": "Avena 2,50 €\nYogurt 4,20 €\nLegumi 6 €\nPesce 14 €\nUova 3,30 €\nVerdura 12 €\nTotale 42 €"},
    "Seguo il piano della nutrizionista. Per la spesa vorrei stare sui 50 euro a settimana. Vado in palestra il martedì.", []),
 "palestra": ("Tornare in forma", {
    "Abbonamento.txt": "Palestra Betulla\nAbbonamento 3 mesi 135 €, dal 11 gennaio 2027 al 10 aprile 2027\nAperta dalle 7 alle 22",
    "Programma.txt": "Lunedì e giovedì alle 18.30: pesi\nSabato mattina: corsa al parco"},
    "Voglio allenarmi tre volte a settimana, al massimo 50 euro al mese. Finisco di lavorare alle 17.30.", []),
 "mostra": ("Mostra di fotografia", {
    "Galleria.txt": "Galleria Nespolo\nSala dal 3 maggio 2027 al 16 maggio 2027\nAffitto 400 €",
    "Stampe.txt": "Laboratorio Stampa Viva\n20 stampe a 18 € l'una: 360 €\nPronte il 7 maggio 2027"},
    "Espongo 30 fotografie, inaugurazione il 3 maggio 2027. Ho 900 euro.", [("7 maggio",), ("30", "20")]),
 "orto": ("L'orto sul balcone", {
    "Lista spesa.txt": "Tre vasi grandi 45 €\nTerriccio 80 litri 24 €\nPiantine 18 €\nTotale 87 €",
    "Calendario.txt": "Semina pomodori: dal 1 marzo 2027\nTrapianto sul balcone: dal 25 aprile 2027\nPrimo raccolto: luglio 2027"},
    "Voglio fare un orto sul balcone spendendo al massimo 100 euro. Il balcone prende il sole di mattina.", []),
 "gita": ("Gita della classe", {
    "Pullman.txt": "Autolinee Faggio\nPullman da 50 posti, 16 aprile 2027, partenza ore 8\nCosto 600 €",
    "Museo.txt": "Museo del Mare\nVisita guidata prenotata per il 16 aprile 2027 ore 9\nGruppi: massimo 25 persone per visita\nIl viaggio dalla scuola dura 2 ore"},
    "Porto in gita due classi, siamo 46 in tutto con gli insegnanti.", [("25", "gruppi"), ("ore 9", "2 ore", "alle 9", "ore 8")]),
 "corsi": ("Scegliere il corso di inglese", {
    "Corso Alfa.txt": "Scuola Alfa - corso serale, 40 ore, 520 €, martedì e giovedì dalle 19 alle 21, dal 9 febbraio 2027, libro escluso (35 €)",
    "Corso Beta.txt": "Scuola Beta - corso online, 30 ore, 390 €, orari a scelta, si può iniziare quando si vuole, libro compreso"},
    "Voglio fare un corso di inglese, al massimo 600 euro. Lavoro fino alle 18.", []),
 "torneo": ("Torneo di calcetto", {
    "Campo.txt": "Centro sportivo Larice\nPrenotazione campo: 8 maggio 2027, dalle 9 alle 13\nCosto 50 € l'ora, 4 ore: 250 €",
    "Volantino.txt": "Torneo di calcetto, 8 maggio 2027\nPrima partita ore 9, finale ore 15\nIscrizione 40 € a squadra"},
    "Organizzo un torneo con 8 squadre, le iscrizioni devono coprire il campo.", [("200", "250"), ("15", "finale")]),
 # Questi due sono nati dopo le regole, per vedere se valgono anche fuori dai casi su cui sono state scritte.
 "trasloco": ("Trasloco", {
    "Preventivo traslochi.txt": "Traslochi Pioppo\nFurgone e due persone 480 €\nSmontaggio mobili 150 €\nTotale 630 €\nTrasloco il 16 gennaio 2027",
    "Contratto casa nuova.txt": "Consegna delle chiavi: 11 gennaio 2027\nCanone 720 € al mese\nScatoloni consegnati a casa il 4 gennaio 2027"},
    "Cambio casa a gennaio, per il trasloco posso spendere 700 euro. Lascio la casa vecchia il 31 gennaio 2027.", []),
 "matrimonio": ("Matrimonio di Ines", {
    "Sala.txt": "Villa dei Cedri\nPrenotazione per il 19 giugno 2027, dalle 12 alle 20\nAffitto 2.800 €, capienza massima 80 persone",
    "Catering.txt": "Catering Rovere\nServizio del 12 giugno 2027\nMenu 65 € a persona, 95 persone: 6.175 €\nAcconto 1.000 € entro il 15 marzo 2027"},
    "Organizzo il mio matrimonio, saremo in 95.", [("12 giugno", "19 giugno"), ("80", "capienza")]),
 "casa": ("Rifacimento bagno", {
    "Preventivo Verdolini.pdf": "[Pagina 1]\nEDIL VERDOLINI - Preventivo n. 41 del 02/12/2026\nCliente: rifacimento bagno, via dei Tigli 8\nDemolizione e smaltimento 1.350 €\nImpianto idraulico 2.900 €\nPosa piastrelle 1.750 €\n[Pagina 2]\nSanitari e montaggio 1.840 €\nTOTALE IMPONIBILE 8.140 €\nInizio lavori: 11 gennaio 2027. Durata: 15 giorni lavorativi.\nAcconto 30% alla firma. Le piastrelle sono fornite dal cliente.",
    "Ordine piastrelle.pdf": "Ceramiche Ondarossa - conferma ordine 7781\nPiastrelle gres 60x60 grigio, 22 mq: 990 €\nConsegna prevista: 27 gennaio 2027\nPagamento alla consegna"},
    "Voglio rifare il bagno. Non voglio spendere più di 8.500 euro in tutto, piastrelle comprese.\nHo scelto Verdolini, mi sembra serio.",
    [("300", "totale"), ("piastrelle", "consegna", "arriv"), ("8.500",)]),
 "pulito": ("Imbiancare casa", {
    "Preventivo.pdf": "Tinteggiature Colli - Preventivo\nSoggiorno 420 €\nDue camere 560 €\nCorridoio 180 €\nTotale 1.160 €\nInizio lavori 18 gennaio 2027, fine lavori 22 gennaio 2027\nVernice compresa nel prezzo"},
    "Devo imbiancare casa, ho 1.500 euro. Per il colore ho scelto bianco caldo.", []),
 "studio": ("Esame di diritto privato", {
    "Programma.txt": "Esame di Diritto privato\nAppello: 28 gennaio 2027, ore 9. Iscrizioni aperte fino al 18 dicembre 2026.\nTesti: manuale, capitoli 1-24. Obbligatorio il capitolo 19 sulla responsabilità.",
    "Piano di studio.txt": "Settimana 1: capitoli 1-6\nSettimana 2: capitoli 7-12\nSettimana 3: capitoli 13-18\nSettimana 4: capitoli 20-24\nRipasso: dal 25 al 27 gennaio 2027"},
    "Preparo l'esame di diritto privato, l'appello è il 28 gennaio. Non mi sono ancora iscritto.", [("iscri",), ("19",)]),
 "attivita": ("Aprire una caffetteria", {
    "Contratto affitto.pdf": "Contratto di locazione commerciale\nCanone mensile 1.400 €, da pagare entro il 5 di ogni mese\nDecorrenza dal 1 febbraio 2027\nPenale per recesso anticipato: 12 mensilità\nIl locale misura 62 mq",
    "Piano dei costi.txt": "Costi mensili previsti\nAffitto 1.200 €\nPersonale 3.400 €\nMaterie prime 1.900 €\nUtenze 450 €\nTotale mensile 6.950 €"},
    "Apro una caffetteria, vorrei inaugurare il 15 gennaio 2027. Ho 40.000 euro da investire.", [("1.400", "1.200", "affitto"), ("inaugur", "decorrenza", "15 gennaio", "aper")]),
 "team": ("Lancio del nuovo sito", {
    "Verbale riunione.docx": "Riunione del 14/12/2026\nPresenti: Ada, Bruno, Cleo\nIl sito va online il 1 marzo 2027.\nTesti: li scrive Ada entro il 20/02/2027.\nFoto prodotti: da fare entro il 10/02/2027, nessuno si è ancora preso il compito.\nPreventivo fotografo approvato: 800 €",
    "Email agenzia.txt": "Buongiorno, confermiamo la messa online del nuovo sito per il 15 febbraio 2027 come da accordi.\nCi servono testi e foto definitivi entro il 5 febbraio 2027.\nCordiali saluti"},
    "Seguiamo il lancio del sito dell'azienda.", [("1 marzo", "15 febbraio", "online"), ("testi", "20", "5 febbraio"), ("foto",)]),
 "offerte": ("Comprare un'auto usata", {
    "Offerta A.txt": "Autosalone Lago - utilitaria 2021, 48.000 km, prezzo 11.900 €, garanzia 12 mesi, passaggio di proprietà incluso",
    "Offerta B.txt": "Auto Pineta - utilitaria 2020, 61.000 km, prezzo 10.400 €, garanzia 12 mesi, passaggio di proprietà escluso (circa 450 €)"},
    "Sto scegliendo tra due auto usate, il mio limite è 12.000 euro. All'inizio volevo spendere 9.000 euro ma ho cambiato idea.", []),
 "viaggio": ("Two weeks in Japan", {
    "Flights.txt": "Booking ref KX81\nOutbound: March 3, 2027, arrives Tokyo March 4, 2027\nReturn: March 17, 2027 from Osaka\nTotal paid: $1,840",
    "Hotels.txt": "Tokyo hotel: check-in March 3, 2027, check-out March 8, 2027, $620\nKyoto ryokan: March 8 to March 13, 2027, $710\nOsaka hotel: March 14 to March 17, 2027, $390"},
    "Planning our trip to Japan, budget is $3,500 for flights and hotels.", [("march 13", "night", "13"), ("3,500", "3.500", "budget")]),
}

_CLAUSOLE = """Le parti dichiarano di aver letto e compreso ogni punto del presente documento, che annulla ogni accordo precedente, scritto o verbale.
Eventuali modifiche hanno valore solo se fatte per iscritto e accettate da entrambe. La tolleranza di un comportamento non significa rinuncia ai propri diritti.
I dati personali sono trattati nel rispetto delle norme in vigore e usati soltanto per eseguire quanto richiesto. Le immagini hanno solo valore illustrativo.
Per ogni comunicazione si prega di indicare il proprio nome e un recapito. Il personale resta a disposizione negli orari di apertura.
In caso di disaccordo le parti cercano prima una soluzione amichevole. Quanto non previsto qui è regolato dalla legge.
Si raccomanda di conservare questo documento con cura e di controllare la correttezza dei propri recapiti."""
if os.environ.get("RUMORE"):  # i documenti veri sono lunghi: le cose che contano stanno in mezzo a pagine di clausole
    _pagine = "\n".join(f"Art. {n}. {riga}" for n, riga in enumerate(_CLAUSOLE.splitlines() * 4, 1))
    CASI = {k: (t, {n: f"{_pagine}\n\n{v}\n\n{_pagine}" for n, v in f.items()}, c, a) for k, (t, f, c, a) in CASI.items()}

async def uno(nome: str) -> tuple[int, int, int]:
    titolo, file, chat, attesi = CASI[nome]
    lingua = "en" if nome in ("viaggio", "english", "visto") else "it"
    fonti = [pc.Fonte("C1", titolo, chat, "chat")] + [pc.Fonte(f"F{n}", k, v, "file") for n, (k, v) in enumerate(file.items(), 1)]
    foglio, testa = pc._foglio(fonti, {}), f"Oggi è il {OGGI:%d/%m/%Y}. Il progetto si chiama «{titolo}». {pc.in_lingua(lingua)}{pc.date_passate(fonti, OGGI)}"
    vero, detti = pc._chiedi, []
    async def ascolta(istruzioni, dentro, campo, evita=(), riservato=False, lingua=""):
        t = time.time(); d, chi = await vero(istruzioni, dentro, campo, evita, riservato, lingua)
        detti.append(f"   [{ {pc.TROVA: 'trova', pc.RILEGGI: 'rilegge', pc.DUBBI: 'dubbi', pc.SCHEDA: 'scheda'}.get(istruzioni)} {chi} {time.time() - t:.0f}s] {str(d)[:2500]}")
        return d, chi
    pc._chiedi = ascolta
    trovati = await pc.trova(fonti, foglio, testa, True, OGGI, lingua=lingua)
    scheda, ricordi = await pc.racconta(fonti, foglio, testa, trovati, lingua=lingua)
    pc._chiedi = vero
    print(f"\n===== {nome}: {titolo}")
    for t in trovati or []:
        print(f" {'?' if t['dubbio'] else '!'} [{t['tipo']}] {t['titolo']} — {t['spiega']} {t.get('conto', '')}\n     " + " | ".join(f"{p['da']}: {p['testo']}" for p in t["prove"]))
    presi = sum(any(any(p.lower() in str(t).lower() for p in a) for t in trovati or []) for a in attesi)
    altri = [t for t in trovati or [] if not any(any(p.lower() in str(t).lower() for p in a) for a in attesi)]
    print(f" TROVATI {presi} su {len(attesi)}; altri avvisi: {len(altri)}{' (AI ferme)' if trovati is None else ''}\n SCHEDA {scheda}\n RICORDI {ricordi}")
    print("\n".join(detti))
    return presi, len(attesi), len(altri)

async def tutti() -> None:
    conti = [await uno(n) for n in sys.argv[2:]]
    print(f"\nIN TUTTO: trovati {sum(c[0] for c in conti)} su {sum(c[1] for c in conti)}, altri avvisi {sum(c[2] for c in conti)}", flush=True)
    os._exit(0)
asyncio.run(tutti())
