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

CASI = {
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

async def uno(nome: str) -> tuple[int, int, int]:
    titolo, file, chat, attesi = CASI[nome]
    lingua = "en" if nome == "viaggio" else "it"
    fonti = [pc.Fonte("C1", titolo, chat, "chat")] + [pc.Fonte(f"F{n}", k, v, "file") for n, (k, v) in enumerate(file.items(), 1)]
    foglio, testa = pc._foglio(fonti, {}), f"Oggi è il {OGGI:%d/%m/%Y}. Il progetto si chiama «{titolo}». {pc.in_lingua(lingua)}{pc.date_passate(fonti, OGGI)}"
    vero, detti = pc._chiedi, []
    async def ascolta(istruzioni, dentro, campo, evita=(), riservato=False, lingua=""):
        t = time.time(); d, chi = await vero(istruzioni, dentro, campo, evita, riservato, lingua)
        detti.append(f"   [{ {pc.TROVA: 'trova', pc.RILEGGI: 'rilegge', pc.SCHEDA: 'scheda'}.get(istruzioni)} {chi} {time.time() - t:.0f}s] {str(d)[:2500]}")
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
