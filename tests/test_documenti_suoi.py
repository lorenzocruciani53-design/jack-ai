"""«Mi servono due documenti, uno col programma e un altro con quello che dobbiamo ancora pagare», e l'AI ha scritto il programma dentro a «casa.docx», una prenotazione vera (app/documenti_suoi.py,
25/12/2026). Un documento nuovo si fa con crea_file; quelli dell'utente si cambiano solo se l'ha chiesto lui."""
from casa_finta import DOC, R, SC, fine, leggi, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

import asyncio

from app import documenti, documenti_suoi as D, nella_cartella as N


def word(p, *righe):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(documenti.crea("word", "", [{"titolo": "", "testo": "\n".join(righe)}])[1])


VIAGGIO = ("Sul desktop, nella cartella Viaggio, ci sono le prenotazioni della Sardegna. Rinominale mettendo davanti un numero, 1, 2, 3, in ordine di data. Poi mi servono due documenti, lasciali nella "
           "stessa cartella: uno col programma giorno per giorno e un altro con quello che dobbiamo ancora pagare.")
pulita()
V = SC / "Viaggio"
word(V / "casa.docx", "Prenotazione casa Verdolini", "Dal 12 al 19 giugno 2027", "Saldo da pagare all'arrivo: 480 euro")
word(V / "traghetto.docx", "Traghetto del 12 giugno 2027", "Pagato")
s = stato(VIAGGIO)
leggi(s, azione="elenca", cartella="Desktop/Viaggio")
leggi(s, azione="leggi", cartella="Desktop/Viaggio", file="*.docx")
prima = (V / "casa.docx").read_bytes()
r = usa(s, azione="cambia_testo", cartella="Desktop/Viaggio", file=["casa.docx"], cerca="Prenotazione casa Verdolini", testo="Programma giorno per giorno")
ver(r.startswith("NON CAMBIATO") and (V / "casa.docx").read_bytes() == prima, "la prenotazione dell'utente resta com'e'", r)
ver(r.count("crea_file con {") == 2 and '"titolo": "Programma giorno per giorno"' in r and '"titolo": "Quello che dobbiamo ancora pagare"' in r and r.count('"cartella": "Desktop/Viaggio"') == 2, "e ci sono le due chiamate giuste, coi titoli suoi", r)
for a in ({"azione": "scrivi", "file": ["Desktop/Viaggio/casa.docx"], "in_fondo": True, "testo": "Lunedì: spiaggia"}, {"azione": "scrivi", "file": ["casa.docx"], "cartella": "Desktop/Viaggio", "sostituisci": True, "testo": "Programma"},
          {"azione": "sposta_righe", "file": ["casa.docx"], "cartella": "Desktop/Viaggio", "righe": [{"riga": "Saldo da pagare all'arrivo: 480 euro", "dopo": "Prenotazione casa Verdolini"}]}):
    r = usa(s, **a)
    ver(r.startswith("NON CAMBIATO") and (V / "casa.docx").read_bytes() == prima, f"nemmeno con {a['azione']}", r)
r = usa(s, azione="scrivi", file=["Desktop/Viaggio/programma.txt"], testo="Lunedì: spiaggia\nMartedì: gita")
ver("Scritto" in r and (V / "programma.txt").exists(), "un file nuovo si scrive", r)
r = usa(s, azione="cambia_testo", file=["Desktop/Viaggio/programma.txt"], cerca="spiaggia", testo="mare")
ver("mare" in (V / "programma.txt").read_text("utf-8"), "e quello che ha fatto Jack si cambia quanto si vuole", r)
r = usa(s, azione="scrivi", file=["Desktop/Viaggio/programma.txt"], in_fondo=True, testo="Mercoledì: traghetto")
ver("Mercoledì" in (V / "programma.txt").read_text("utf-8"), "anche una riga in piu'", r)


async def crea_file(st, **a):
    tipo, dati, _che = documenti.crea(a["formato"], a["titolo"], a["sezioni"])
    return await R._sul_suo_pc(st, a, tipo, dati)
r = asyncio.run(crea_file(s, formato="word", titolo="Quello che dobbiamo ancora pagare", sezioni=[{"titolo": "", "testo": "Casa: 480 euro"}], cartella="Desktop/Viaggio"))
nato = V / "Quello che dobbiamo ancora pagare.docx"
ver(nato.exists(), "la chiamata pronta mette il documento li'", (r, [p.name for p in V.iterdir()]))
r = usa(s, azione="cambia_testo", file=["Desktop/Viaggio/Quello che dobbiamo ancora pagare.docx"], cerca="Casa: 480 euro", testo="Casa: 480 euro, all'arrivo")
ver("NON CAMBIATO" not in r, "e quello fatto con crea_file si corregge", r)

# ---- quando l'ha chiesto lui, si cambia
for chiesto in ("Nel file casa.docx della cartella Viaggio sul desktop correggi il cognome Verdolini in Verdolino, poi mi serve un documento col programma.", "Aggiorna la prenotazione della casa col nome Verdolino e fammi un documento Word col programma",
                "Nei documenti della cartella Viaggio cambia Verdolini in Verdolino e poi scrivimi una relazione", "Leggi casa.docx e correggilo dove serve, poi fammi una lettera per l'agenzia",
                "In the house document change Verdolini to Verdolino, then write me a letter for the agency", "Cambia Verdolini in Verdolino in casa.docx"):
    word(V / "casa.docx", "Prenotazione casa Verdolini", "Dal 12 al 19 giugno 2027")
    s = stato(chiesto)
    leggi(s, azione="leggi", file="Desktop/Viaggio/casa.docx")
    r = usa(s, azione="cambia_testo", file=["Desktop/Viaggio/casa.docx"], cerca="Verdolini", testo="Verdolino")
    ver("NON CAMBIATO" not in r and "crea_file" not in r, f"l'ha chiesto lui: «{chiesto[:80]}»", r)
for chiesto in ("Fammi un documento Word con la disdetta, parti da casa.docx nella cartella Viaggio", "Mi servirebbero tre fogli per la gita, uno per ogni giorno. Le prenotazioni sono in Desktop/Viaggio", "Scrivimi una lettera per l'agenzia con le date della casa",
                "I need two documents: one with the day by day plan and another with what we still have to pay. The bookings are in Desktop/Viaggio", "Write me a letter to the agency about the house in Desktop/Viaggio",
                "Preparami un riassunto delle prenotazioni in Desktop/Viaggio e un elenco delle cose da pagare", "Cambia i nomi dei file in Desktop/Viaggio e poi mi serve un documento col programma"):
    word(V / "casa.docx", "Prenotazione casa Verdolini", "Dal 12 al 19 giugno 2027")
    s = stato(chiesto)
    leggi(s, azione="leggi", file="Desktop/Viaggio/casa.docx")
    r = usa(s, azione="cambia_testo", file=["Desktop/Viaggio/casa.docx"], cerca="Prenotazione casa Verdolini", testo="Programma")
    ver(r.startswith("NON CAMBIATO") and "crea_file con {" in r, f"non l'ha chiesto: «{chiesto[:80]}»", r)

for chiesto, si in (("Segna che Verdolini ha pagato e fammi una lettera di sollecito per gli altri", True), ("Fammi una lettera di sollecito per chi non ha pagato e segna che Verdolini ha pagato", True), ("Fammi un documento col programma e aggiungi in fondo i saluti", False),
                    ("Fammi un documento col programma e nel documento metti anche gli orari", False), ("Fammi un riassunto e aggiungi una riga nel file quote.xlsx", True), ("I need a complete list of the payments", False), ("Change the file names and write me a letter", False),
                    ("Aggiorna i prezzi e preparami un volantino, poi una lettera", True), ("Mi serve un documento col programma. Correggilo se ci sono errori", True)):
    ver(D.l_ha_chiesto(chiesto, "Documenti/quote.xlsx") is si, f"{'puo cambiare' if si else 'non ha chiesto di cambiare'} quel file: «{chiesto}»")
for chiesto, file, si in (("Ci sono l'elenco dei bambini e i moduli. Dovresti riportare nell'elenco, per ogni bambino, il telefono. Se a uno manca il modulo scrivimi il nome in un file a parte", "Documenti/Gita/elenco gita.xlsx", True),
                          ("Riporta nel registro le ore di ognuno e fammi un documento con quelli che mancano", "Documenti/ore 2027.xlsx", True), ("Copy the phone numbers into the members list, then write me a letter for the others", "Documenti/members.xlsx", True),
                          ("Trascrivi i telefoni nella rubrica e preparami una lettera", "Documenti/rubrica.docx", True), ("Mi servono due documenti, mettili nella cartella Casa", "Documenti/casa.docx", False),
                          ("Fammi un documento col programma e metti nel documento anche gli orari", "Documenti/casa.docx", False)):
    ver(D.l_ha_chiesto(chiesto, file) is si, f"{'ci va scritto dentro' if si else 'quello resta com e'}: «{chiesto[:80]}»")
s = stato("Fammi un foglio Excel con le spese di gennaio: 12 euro di pane e 30 di benzina")
s["fogli_visti"] = {str(DOC / "cassa.xlsx"): "Foglio «Dicembre»"}
r = D.fermo(s, "foglio", {"azione": "foglio", "che": "aggiungi", "file": ["Documenti/cassa.xlsx"], "righe": [{"Data": "x"}]})
ver(r.startswith("NON CAMBIATO") and '"formato": "excel"' in r, "nemmeno dentro a un foglio che c'era gia'", r)
ver(D.fermo(stato("Aggiungi a cassa.xlsx la spesa di oggi, pane 12 euro, e fammi un foglio Excel nuovo con quelle di gennaio"), "foglio", {"azione": "foglio", "che": "aggiungi", "file": ["cassa.xlsx"]}) == "", "se l'ha chiesto si")

# ---- il file dove metterli lo dice col suo nome, e quello nuovo e' un altro (26/12/2026)
PRESEPI = ("Ciao! Per il concorso dei presepi sono arrivate le domande di chi vuole partecipare: sono nei Documenti, cartella Presepi, dentro Domande, una per file. Vanno riportate in presepi.xlsx, che sta nella cartella Presepi: "
           "una riga per ognuno, sotto quelli che ci sono già. Se invece in una domanda manca la larghezza, nell'elenco non metterlo: scrivimi nome, telefono e che cosa manca in un file incompleti.txt, sempre nella cartella Presepi.")
for chiesto, file, si in ((PRESEPI, "Documenti/Presepi/presepi.xlsx", True), (PRESEPI, "presepi.xlsx", True), ("Fammi un riassunto delle bollette e mettilo in casa.docx", "Documenti/casa.docx", True),
                          ("Prepara una lettera per i soci. Le quote nuove vanno in quote 2027.xlsx", "quote 2027.xlsx", True), ("Make me a letter for the members, and put the new ones in members.xlsx", "Documents/members.xlsx", True),
                          ("Fammi una lettera e mettici le scadenze che trovi in casa.docx", "Documenti/casa.docx", False), ("Fammi un foglio nuovo: mettici i numeri presi da quelli in quote 2027.xlsx", "quote 2027.xlsx", False),
                          ("Fammi un foglio nuovo coi nomi di soci.xlsx", "soci.xlsx", False), ("Prepara un documento con il programma e mettilo in programma.docx", "Documenti/casa.docx", False)):
    ver(D.l_ha_chiesto(chiesto, file) is si, f"{'ci va scritto dentro' if si else 'quello resta com e'}: «{chiesto[:90]}» ({file})")

# ---- nella chat di prima l'aveva fatto Jack
word(V / "programma viaggio.docx", "Lunedì: spiaggia")
prima = [{"role": "user", "content": "Fammi un documento col programma del viaggio"}, {"role": "assistant", "content": "Ho creato «programma viaggio.docx» nella cartella Viaggio."}]
s = stato("Bene. Adesso mi serve un altro documento con le spese", prima)
leggi(s, azione="leggi", file="Desktop/Viaggio/programma viaggio.docx")
ver("NON CAMBIATO" not in usa(s, azione="cambia_testo", file=["Desktop/Viaggio/programma viaggio.docx"], cerca="spiaggia", testo="mare"), "quello fatto da Jack prima nella chat si cambia")

# ---- gli strumenti per farne di nuovi ci sono dal primo passo
for chiesto, si in (("Poi mi servono due documenti, lasciali nella stessa cartella", True), ("mi servono tre file Word per la riunione", True), ("Prepara due documenti: il verbale e la convocazione", True), ("I need two documents", True),
                    ("Unisci i due documenti in un PDF", False), ("Stampa i documenti", False), ("Apri il documento sul desktop", False), ("Cerca due documenti che parlano della caldaia", False)):
    ver(N.da_creare(chiesto) is si, f"{'documenti nuovi' if si else 'niente da creare'}: «{chiesto}»")
ver(D.titoli("Mi servono due documenti: uno col programma della festa e uno con la lista degli invitati.") == ["Programma della festa", "Lista degli invitati"], "i titoli", D.titoli("Mi servono due documenti: uno col programma della festa e uno con la lista degli invitati."))
for storto in ({"azione": "cambia_testo"}, {"azione": "cambia_testo", "file": [None]}, {"azione": "foglio", "che": None, "file": 3}, {}):
    ver(isinstance(D.fermo(stato(VIAGGIO), str(storto.get("azione")), storto), str), f"dati storti: {storto}")
# il documento da cui leggere, mentre si riempie un programma (27/12/2026, con un'AI vera: ha scritto dentro alla lettera di chi aveva regalato i giochi)
GIOCHI = "Una mamma ci ha regalato cinque giochi e nei Documenti c'è la lettera dove ha scritto com'è fatto ognuno. Me li metti nel catalogo? È il programma che ho aperto."
CAMBIO = {"azione": "cambia_testo", "file": "Documenti/lettera giochi.docx", "cerca": "Il gufo", "testo": "Il gufo, scaffale D"}
r = D.fermo(stato(GIOCHI), "cambia_testo", CAMBIO)
ver(r.startswith("NON CAMBIATO") and "pc_ognuno" in r, "la lettera resta com'e'", r)
for t in (GIOCHI + " E nella lettera correggi il nome della mamma.", "Nel file lettera giochi.docx sostituisci gufo con civetta", "Nei Documenti c'è la lettera: metti Ada al posto di Eva"):
    ver(D.fermo(stato(t), "cambia_testo", CAMBIO) == "", f"si puo': {t[-50:]}")
NUOVA = "Mi prepari la lettera di disdetta per Ugo? In Word, uguale a quelle di prima"   # un documento nuovo: quello di prima resta, ma se l'AI insiste tre volte con la stessa chiamata passa (2/1/2027)
s_ = stato(NUOVA)
volte_ = [D.fermo(s_, "cambia_testo", CAMBIO)[:13] for _k in range(4)]
ver(volte_ == ["NON CAMBIATO:"] * 2 + [""] * 2, "la stessa chiamata per la terza volta passa: non si dice no per sempre", volte_)
ver(all(D.fermo(stato(NUOVA), "cambia_testo", {**CAMBIO, "testo": str(k)}).startswith("NON CAMBIATO") for k in range(4)), "chiamate diverse: sempre no")

fine()
