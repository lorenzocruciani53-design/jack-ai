"""Le lettere che hanno delle regole (lettere.py, 24/12/2026): quando si chiede di scriverne una, quale voce del manuale serve e la frase da sapere prima di
mandarla, che ci dev'essere sempre. Frasi inventate, niente rete. Uso: python tests/test_lettere.py"""
import asyncio
import os
import re
import sys
import time
from datetime import date
from pathlib import Path

os.environ.update(SECRET_KEY="k", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", OPENROUTER_API_KEY="", GROQ_API_KEY="g", NVIDIA_NIM_API_KEY="n", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  MISTRAL_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="", BRAVE_API_KEY="", AMMINISTRATORI="", SITE_URL="", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", SENZA_AI_DI_PROVA="")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import ai_router as R, lettere as L, manuale  # noqa: E402

manuale.date = type("QuelGiorno", (manuale.date,), {"today": classmethod(lambda c: c(2026, 12, 25))})   # le schede hanno una scadenza: qui si prova con quelle di oggi

male = []


def ver(cosa, bene, *altro):
    if not bene:
        male.append(cosa)
        print("FAIL", cosa, *altro)


# ---------------------------------------------------------------------------------- vuole una lettera?
for f in ("scrivimi la disdetta della palestra", "scrivi una lettera di dimissioni", "mi prepari la raccomandata per contestare la multa?", "mail al padrone di casa: la caldaia è rotta da due settimane", "lettera per recedere dal contratto internet",
          "scrivi una mail per chiedere la rateizzazione della cartella", "scrivi al negozio che rivoglio i soldi, il telefono è difettoso", "mi scrivi la disdetta dell'affitto?", "fammi un reclamo per la bolletta della luce", "PEC al comune per la residenza",
          "devo mandare la disdetta a sky, mi prepari il testo?", "delega per ritirare gli esami del sangue di mia madre", "come scrivo la disdetta della palestra?", "disdetta contratto vodafone", "scrivi al negozio: il frullatore non si accende più, voglio che lo riparino",
          "scrivi all'amministratore: la luce delle scale è guasta da un mese", "mi dimetto, preparami la lettera", "preparami la diffida per la ditta che non finisce il bagno", "mi hanno mandato una multa sbagliata, scrivimi il ricorso", "mi serve un'autocertificazione di residenza"):
    ver(f"una lettera con delle regole: «{f}»", L.con_regole(f))
for f in ("scrivi un messaggio alla maestra: Luca domani esce prima", "scrivi una lettera di candidatura per la banca", "scrivi gli auguri per il condominio", "scrivi un annuncio per affittare casa", "come si scrive una pec?", "mi hanno mandato una raccomandata, che faccio?",
          "manda una mail al mio capo: sono in ferie dal 3 agosto", "scrivi una lettera d'amore a mia moglie", "quanto costa una raccomandata?", "disdici l'abbonamento della palestra", "ho ricevuto una lettera dell'inps, cosa vuol dire?", "scrivi a Marco che arrivo tardi",
          "disdetta della palestra quanto tempo prima?", "devo dare le dimissioni, quando conviene?", "scrivi a mio padre che la caldaia è rotta", "cosa rischio se non pago la multa?", "", None, 3):
    ver(f"niente regole da guardare: «{f}»", not L.con_regole(f))
# Quello che si racconta dopo non la fa diventare una domanda: «mi è arrivata», «che ho pagato», «dove non arriva», il cartello coperto (25/12/2026)
for f in ("reclamo alla compagnia aerea, la valigia è arrivata senza una ruota", "reclamo al negozio online, mi è arrivata una lampada con il vetro crepato", "ricorso per una multa, il cartello era nascosto da un ramo", "disdetta della linea internet perché vado in un paese dove non prende",
          "reclamo al gestore, hanno acceso un servizio che non ho mai chiesto", "richiesta di rimborso per il volo cancellato, ho dormito in aeroporto", "sollecito al falegname, l'armadio doveva essere finito a ottobre", "scrivi al negozio online: ho ordinato una valigia ed è arrivata rotta",
          "mail al venditore: il divano è di un colore diverso", "chiedi al proprietario di ridarmi la cauzione", "scrivi a un cliente che non ha ancora pagato la fattura", "delega per mia sorella che deve ritirare un pacco", "scrivi alla compagnia aerea: la valigia non mi è mai stata consegnata",
          "scrivi al proprietario: la invito a restituirmi la cauzione", "scrivi all'agenzia viaggi: rinuncio al viaggio in Grecia",
          "il noleggio auto mi ha preso 300 euro per un graffio che c'era già, contesta", "il telefono comprato in negozio si spegne da solo, non vogliono ripararlo, scrivi tu", "fammi un sollecito per un cliente che non paga la fattura", "richiesta di rateizzare una cartella esattoriale",
          "scrivi al sito di cancellare i miei dati personali", "infiltrazione dal bagno del vicino, lettera per chiedere i danni"):
    ver(f"una lettera, anche se racconta: «{f}»", L.con_regole(f))
for f in ("raccomandata mi è arrivata ieri, che faccio", "reclamo trenitalia entro quando", "ricorso al giudice di pace, quanto costa", "disdetta dell'affitto, devo farla con la ricevuta di ritorno", "disdetta palestra che documenti servono", "scrivi un cartello per il condominio: chiudere il portone",
          "scrivi un invito per l'assemblea del condominio", "mi è arrivata una valigia rotta, che faccio?", "Reclamo n. 12: gentile cliente, la informiamo che la sua richiesta è stata chiusa", "manda un reclamo al corriere", "scrivi una mail per ringraziare il comune", "ho litigato con mia sorella per i soldi, scrivi tu", "la torta è venuta bruciata, reclamo", "contestazione studentesca del sessantotto riassunto"):
    ver(f"non è una lettera da scrivere con le regole: «{f}»", not L.con_regole(f))
ver("si cerca di cosa parla, non «scrivi una lettera»", L.di_cosa_parla("mi prepari la raccomandata per contestare la multa?") == "per contestare la multa?", L.di_cosa_parla("mi prepari la raccomandata per contestare la multa?"))

# ---------------------------------------------------------------------------------- quale, e con che frase
CASI = {
    "Scrivi in Word una lettera di contestazione all'autista Verdolini per 3 ore di ritardo": "Lettera di contestazione: come rispondere",
    "scrivi al comune che vorrei l'esenzione dalla tassa sui rifiuti per la casa vuota di mio nonno": "TARI, la tassa sui rifiuti", "lettera per la riduzione della TARI, in quella casa non ci abita nessuno": "TARI, la tassa sui rifiuti",
    "scrivimi una lettera di dimissioni": "Dimissioni: come si danno",
    "mi licenzio, mi prepari la lettera per il capo?": "Dimissioni: come si danno",
    "scrivi al titolare che dal 7 gennaio non vengo più, sono ancora in prova": "Dimissioni: come si danno",
    "mail per il capo: lascio il lavoro a fine mese": "Dimissioni: come si danno",
    "ho una bimba di un anno, scrivimi le dimissioni": "Dimissioni: come si danno e come si ritirano + Dimettersi con un figlio",
    "lettera di dimissioni per una badante": "Dimissioni: come si danno",
    "scrivimi le dimissioni, sono un'infermiera dell'ospedale": None,
    "lettera per il canone rai, mia nonna ha 80 anni e una pensione bassa": "Canone Rai gratis",
    "delega inps per mio padre": "Delega INPS",
    "scrivi la querela contro chi mi ha insultato su facebook": "Denuncia e querela",
    "reclamo alle poste, hanno perso la mia raccomandata": "Reclamo alle Poste",
    "scrivi la mia lettera di dimissioni da presidente dell'associazione di pallavolo": "",
    "ho già dato le dimissioni online, scrivi una mail per salutare tutti in azienda": "",
    "preparami la lettera di licenziamento per la colf": "Licenziare la badante",
    "scrivi la lettera per impugnare il licenziamento": "Contestare un licenziamento",
    "mi hanno dato una contestazione disciplinare, preparami la risposta scritta": "Lettera di contestazione",
    "scrivi al datore che non mi ha pagato lo stipendio di ottobre e novembre": "Stipendio in ritardo",
    "lettera per chiedere l'anticipo del tfr per comprare casa": "Anticipo del TFR",
    "scrivi alla ditta vecchia che non mi hanno ancora pagato il tfr": "TFR: quando arriva",
    "mail al capo per il congedo parentale": "Congedo parentale",
    "scrivi la richiesta di aspettativa per assistere mio padre": "Aspettativa",
    "lettera per chiedere il part time": "Passare da tempo pieno",
    "scrivi una mail per chiedere due settimane di ferie": "Chi decide quando",
    "scrivi la disdetta dell'affitto, me ne vado a giugno": "Disdetta dell'affitto da parte",
    "scrivi la disdetta al mio inquilino, la casa serve a mia figlia": "Il proprietario vuole indietro",
    "lettera al proprietario che non mi ridà la cauzione": "Deposito cauzionale",
    "mail al padrone di casa: la caldaia è rotta da due settimane": "Casa in affitto: chi paga",
    "scrivi al vicino: dal suo bagno mi piove in cucina, c'è una perdita": "Infiltrazioni dal piano",
    "scrivi una lettera per contestare la delibera dell'assemblea": "Contestare una decisione",
    "delega per l'assemblea di condominio": "Assemblea di condominio",
    "scrivi all'amministratore: i vicini fanno rumore tutte le notti": "Rumori, fumo",
    "disdetta assicurazione della macchina": "Assicurazione auto scaduta",
    "devo mandare la disdetta a sky, mi prepari il testo?": "Disdire l'abbonamento a una TV",
    "scrivi la disdetta dell'abbonamento in palestra": "Palestra e abbonamenti",
    "disdetta contratto vodafone": "Disdire telefono",
    "mi arrivano bollette della luce di un contratto mai firmato, scrivimi il reclamo": "Contratto di luce o gas",
    "mi hanno mandato una fattura per un abbonamento mai chiesto, scrivi la lettera": "Merce, abbonamento",
    "ho pagato due volte la bolletta, scrivi per riavere i soldi": "Bolletta pagata due volte",
    "fammi un reclamo per la bolletta del gas troppo alta": "Reclamo su una bolletta",
    "scrivi al venditore: il pacco risulta consegnato ma non l'ho mai ricevuto": "Pacco segnato",
    "scrivi al negozio online, l'ordine è arrivato rotto": "Pacco arrivato rotto",
    "scrivi la mail di recesso, ho comprato le scarpe online": "Ripensarci dopo un acquisto",
    "ho comprato una giacca in negozio e ci ho ripensato, scrivimi la mail per il recesso": "Garanzia, ripensamento e cambio",
    "scrivi al negozio online che voglio fare il reso, non mi piace": "Ripensarci dopo un acquisto",
    "scrivi al negozio: il frullatore non si accende più, voglio che lo riparino": "Garanzia di legge",
    "scrivi per non pagare il canone, non ho la tv": "Canone Rai: non ho",
    "scrivi al sito di cancellare i miei dati": "Dati personali",
    "scrivi il ricorso, ho preso una multa in metro ma avevo l'abbonamento": "Multa sul bus",
    "mi prepari la raccomandata per contestare la multa?": "Ricorso contro una multa",
    "lettera per dire chi guidava, la multa toglie 3 punti": "Multa con punti",
    "lettera per chiedere le rate della cartella esattoriale": "Pagare una cartella",
    "scrivi alla banca: c'è un addebito che non riconosco": "Pagamento o prelievo mai fatto",
    "scrivi la richiesta di chiusura del conto corrente": "Chiudere il conto",
    "reclamo alla banca per le commissioni": "Reclamo alla banca",
    "scrivi all'assicurazione che non mi ha ancora liquidato il sinistro": "Assicurazione che non paga",
    "scrittura privata per un prestito a mio fratello": "Prestito fra parenti",
    "reclamo alla compagnia aerea, mi hanno rotto la valigia": "Valigia rotta",
    "scrivi alla compagnia: la valigia non è mai arrivata": "Valigia non arrivata",
    "scrivi il reclamo a trenitalia per il ritardo del treno": "Reclamo per treno",
    "scrivi la richiesta di rimborso per il volo cancellato": "Come chiedere il risarcimento di un volo",
    "scrivi la mail per annullare la prenotazione dell'hotel": "Disdire l'albergo",
    "scrivi all'agenzia che dobbiamo rinunciare alla crociera": "Non posso più fare il viaggio",
    "delega per guidare la macchina di mio padre in croazia": "Guidare all'estero",
    "delega per ritirare la pensione della nonna": "Delega per ritirare la pensione",
    "delega per ritirare gli esami del sangue di mia madre": "Delega per ritirare un documento",
    "delega per far prendere i bambini a scuola dalla nonna": "",
    "mi serve un'autocertificazione di residenza": "Autocertificazione",
    "scrivi la lettera per cambiare medico di base": "Cambiare o scegliere il medico",
    "scrivi la richiesta di nulla osta per cambiare scuola": "Cambiare scuola",
    "scrivi il ricorso contro la sospensione di mio figlio a scuola": "Sospensione a scuola",
    "scrivi alla scuola: hanno bocciato mia figlia e vogliamo vedere i verbali": "Bocciato a scuola",
    "scrivi il ricorso per il verbale di invalidità": "Verbale di invalidità",
    "mi scrivi un testamento semplice?": "Testamento scritto a mano",
    "preparami la querela, mi hanno truffato con una casa vacanze": "Denunciare una truffa",
    "scrivi al meccanico che la riparazione è sbagliata": "Meccanico",
    "preparami la diffida per la ditta che non finisce il bagno": "Lettera di diffida: come si scrive e che effetto ha + Ditta",
    "scrivi una lettera di diffida": "Lettera di diffida",
    "scrivi la convocazione dell'assemblea di condominio": "Assemblea di condominio",
    "scrivi all'inquilino che non paga l'affitto da due mesi": "Affitto non pagato",
    "scrivi al padrone di casa che sono in ritardo con l'affitto e chiedo due settimane": "Affitto non pagato",
    "scrivi alla banca di bloccare l'addebito dell'abbonamento della palestra": "Addebito automatico sul conto",
    "scrivi al mobilificio: la cucina doveva arrivare a novembre": "Mobili, cucina o auto nuova",
    "la tintoria mi ha rovinato una giacca, scrivi il reclamo": "Capo rovinato o perso",
    "reclamo alla parrucchiera, la tinta mi ha bruciato la testa": "Danni da parrucchiere",
    "scrivi al cliente, sollecito il pagamento della fattura di marzo": "Un cliente o un conoscente non paga",
    "scrivi all'hotel: rivoglio l'acconto, il matrimonio è saltato": "Caparra o acconto per l'albergo",
    "scrivi al noleggio auto: mi hanno addebitato un graffio che c'era già": "Addebito per danni dopo",
    "scrivi al teatro: chiedo il rimborso dei biglietti dello spettacolo annullato": "Concerto, corso o evento annullato",
    "scrivi al teatro: annullo i due biglietti comprati online e chiedo il rimborso": "Concerto, corso o evento annullato",
    "richiesta all'ospedale della cartella clinica di mio padre, mi scrivi la mail?": "Cartella clinica",
    "richiesta di voltura della luce per la casa nuova": "Voltura, subentro",
    "reclamo all'officina, il conto è il doppio del preventivo": "Conto più alto del preventivo, o senza preventivo + Meccanico",
    "scrivi all'idraulico: mi ha chiesto 300 euro in più del preventivo": "Conto più alto del preventivo",
    "scrivi all'imbianchino: il muro è fatto male e la vernice si stacca": "Lavori in casa fatti male",
    "scrivi al comune per il lampione spento in via Roma": "Segnalare al Comune",
    "scrivi al fotografo: rivoglio la caparra, il matrimonio è rinviato": "Caparra o acconto: cosa si perde",
    "scrivi al negozio online: nel pacco manca un pezzo": "Pacco arrivato rotto",
    "scrivi al venditore: la valigia ordinata online è arrivata rotta": "Pacco arrivato rotto",
    "lettera alle poste per una raccomandata mai arrivata": "Reclamo alle Poste",
    "scrivi alla compagnia aerea: il bagaglio non è mai stato consegnato": "Valigia non arrivata",
    "scrivi al capo che sono incinta": "Incinta",
    "disdetta della polizza della macchina, l'ho venduta a novembre": "Auto venduta",
    "pec al comune: la multa è di una macchina che avevo venduto": "Multa arrivata tardi",
    "reclamo all'albergo, la camera era sporca e senza vista mare": "Camera diversa dalle foto",
    "scrivi al b&b: siamo arrivati e la stanza non c'era": "L'albergo non ha la stanza",
    "scrivi al garage: mi hanno graffiato la macchina nel parcheggio": "Auto rubata o graffiata",
    "scrivi al mio datore di lavoro, lo stipendio di novembre non è ancora arrivato": "Stipendio in ritardo",
    "scrivi alla piscina, hanno annullato quattro lezioni del corso e non le recuperano": "Concerto, corso o evento",
    "mi hanno cambiato fornitore della luce senza che firmassi niente, fai il reclamo": "Contratto di luce o gas",
    "lettera all'inquilina, a fine contratto non lo rinnovo": "Il proprietario vuole indietro",
    "scrivi all'idraulico che il rubinetto gocciola di nuovo": "Lavori in casa fatti male",
    "il telefono comprato in negozio si spegne da solo, non vogliono ripararlo, scrivi tu": "Garanzia di legge",
    "scrivi all'assicurazione: mi hanno rubato il motorino, chiedo il rimborso": "Auto o moto rubata",
    "disdetta della polizza, mi hanno rubato la macchina": "Auto venduta",
    "mail all'assicurazione: ho avuto un incidente con la macchina, chiedo il risarcimento": "Incidente d'auto",
    "scrivi all'assicurazione: è passato un mese dall'incidente con la macchina e non mi hanno risposto": "Assicurazione che non paga",
    "scrivi all'agenzia viaggi: hanno annullato la crociera, rivoglio i soldi": "Non posso più fare il viaggio",
    "scrivi al tour operator: la stanza era diversa dalle foto e senza piscina": "Vacanza rovinata",
    "scrivi all'albergo: chiedo il rimborso della prenotazione, ho perso il volo": "Disdire l'albergo",
    "mail all'ospedale per la cartella clinica di mio padre morto a marzo": "Cartella clinica",
    "scrivi all'ospedale per avere la cartella clinica di mia madre": "Cartella clinica",
    "scrivi all'ospedale: vorrei una copia della mia cartella clinica": "Cartella clinica",
    "disdetta della pay tv intestata a mio marito": "Disdire l'abbonamento a una TV",
    "scrivi un testamento: lascio la casa a mia nipote": "Testamento",
    "scrivi all'assicurazione: l'offerta per l'incidente è troppo bassa": "Offerta dell'assicurazione",
    "scrivi all'hotel: abbiamo perso il volo e annullato la prenotazione, chiedo il rimborso": "Disdire l'albergo",
    "scrivi al fornitore: annullo l'ordine e rivoglio l'acconto": "Caparra o acconto",
    "scrivi al mio cliente: la fattura di ottobre non è pagata": "Un cliente o un conoscente",
    "scrivi all'elettricista: dopo una settimana la luce non funziona": "Lavori in casa",
    "scrivi al notaio per cui lavoro le mie dimissioni": "Dimissioni",
    "scrivi alla signora per cui faccio la badante che lascio il lavoro": "Dimissioni",
    "scrivi una delega a mio fratello per l'assemblea di condominio": "Assemblea di condominio",
}
for f, titolo in CASI.items():
    x = L.quale(f)
    trovato = " + ".join(x.schede) if x else None
    ver(f"la voce per «{f}»", trovato == titolo if not titolo else trovato is not None and all(any(s.startswith(p) for s in x.schede) for p in titolo.split(" + ")), trovato)
for f in ("scrivi al comune per la residenza", "scrivi una lettera al sindaco per il parco", "scrivi alla scuola che siamo in ritardo", "scrivi alla banca per sapere gli orari", "scrivi al condominio che vendo una bicicletta", "", None):
    ver(f"nessuna di quelle: «{f}»", L.quale(f) is None, L.quale(f))
# Le stesse parole in un'altra lettera: la frase in cima era quella sbagliata, per esempio «Paga il venditore» all'ospedale (25/12/2026)
for f, non_questa in {
    "scrivi al comune: la carta d'identità consegnata ha la data sbagliata": "Pacco", "scrivi all'ospedale: mi hanno consegnato gli esami di un'altra persona, sono sbagliati": "Pacco", "scrivi al costruttore: la casa consegnata ha le piastrelle rotte": "Pacco",
    "reclamo alla compagnia aerea, mi hanno consegnato la valigia rotta": "Pacco", "scrivi al fotografo: le foto consegnate sono sbagliate": "Pacco", "scrivi alla scuola: chiedo un permesso per mia figlia durante le ferie": "Chi decide", "scrivi all'albergo: rivoglio la cauzione": "Deposito",
    "scrivi al deposito bagagli: chiedo il rimborso": "Deposito", "scrivi al vicino: il padrone del cane deve ripararmi la rete": "Casa in affitto", "scrivi all'amministratore: manca l'acqua calda da ieri": "Infiltrazioni", "scrivi al ristorante: annullo la prenotazione fatta per telefono": "Disdire telefono",
    "scrivi al circolo: annullo la prenotazione del campo da tennis": "Disdire l'albergo", "scrivi al parcheggio dell'aeroporto: chiedo il rimborso di un giorno": "Come chiedere", "scrivi all'albergo: chiedo il rimborso, ho perso il volo": "Come chiedere",
    "scrivi alla scuola: chiedo il rimborso della mensa sospesa": "Sospensione", "scrivi al capo: chiedo il rimborso del treno per la trasferta": "Reclamo per treno", "scrivi al cliente: ho mandato la fattura due volte, annulla la seconda": "Bolletta pagata",
    "scrivi alla banca: annullate il bonifico partito dal mio conto per errore": "Chiudere", "scrivi all'asl: chiedo il rimborso della prestazione pagata per mio figlio": "Prestito", "reclamo per 104 euro di spesa addebitati due volte": "Verbale di invalidità",
    "scrivi al vicino: chi paga la rete? sollecito una risposta": "Stipendio", "scrivi un sollecito all'inquilino che non paga l'affitto": "Stipendio", "scrivi al padrone di casa: la bolletta che mi chiede è sbagliata": "Reclamo su una bolletta", "scrivi al notaio: chiedo la copia dell'atto e i dati del catasto": "Dati personali",
    "scrivi al sito del corso: disdico le lezioni online": "Ripensarci", "reclamo ai trasporti: mi hanno rubato la carta d'identità sul bus": "Pagamento", "scrivi alla scuola che contesto il voto, non mi sembra opportuno": "Contestare", "mail alla banca: fermate l'addebito dell'abbonamento": "Palestra",
    "scrivi al giornale: disdico l'abbonamento di mio padre, è morto": "Palestra", "reclamo alle poste: il mio libretto è bloccato": "Reclamo alle Poste", "scrivi a un cliente che la consegna dei mobili è in ritardo": "Mobili", "scrivi all'impresa: il preventivo è più alto degli altri": "Conto più alto",
    "delega per ritirare la cartella clinica di mia madre": "Cartella clinica", "scrivi alla parrucchiera per annullare l'appuntamento": "Danni", "scrivi all'elettricista che mi serve la fattura con il codice fiscale giusto": "Lavori in casa",
    "chiedi all'officina una fattura corretta, c'è la targa sbagliata": "Meccanico", "scrivi all'albergo: ho dimenticato un libro in camera, non funzionava il telefono": "Camera", "scrivi alla polizia locale: mi hanno rubato l'auto nel parcheggio, mi serve la denuncia": "Auto venduta",
    # la stessa parola, ma chi scrive sta dall'altra parte, o la lettera va a chi non c'entra
    "scrivi all'assicurazione: mi hanno rubato la macchina, chiedo il risarcimento": "Auto venduta", "scrivi all'assicurazione: ho avuto un incidente con la macchina, chiedo i danni": "Assicurazione che non paga",
    "scrivi all'hotel: la colazione era fredda, voglio un rimborso": "Disdire l'albergo", "scrivi all'hotel: mi avete annullato la prenotazione, rivoglio i soldi": "Disdire l'albergo", "scrivi a un'amica che ho disdetto l'albergo e ne ho trovato un altro": "Disdire l'albergo",
    "scrivi al mio capo: la mia collega è incinta e mi tocca fare tutto": "Incinta", "scrivi all'ufficio personale: rientro dalla gravidanza, chiedo il part time": "Incinta",
    "scrivi all'idraulico per chiedere quando viene a cambiare il rubinetto che gocciola": "Lavori in casa", "scrivi al meccanico: la macchina non parte, può venire a prenderla?": "Meccanico", "scrivi al carrozziere: mi serve il preventivo per il paraurti rotto": "Meccanico",
    "scrivi alla banca: non mi è arrivato lo stipendio sul conto": "Stipendio", "scrivi all'avvocato: il mio capo non mi paga lo stipendio": "Stipendio", "scrivi al sindacato: l'azienda non mi paga lo stipendio": "Stipendio",
    "scrivi al corriere: ho sbagliato l'indirizzo di consegna, si può cambiare?": "Pacco", "scrivi al veterinario: voglio la cartella clinica del cane": "Cartella clinica", "scrivi a mia sorella che il concerto è annullato e rivoglio i soldi del biglietto": "Concerto",
    "scrivi al cliente che il conto finale è più alto del preventivo": "Conto più alto", "scrivi a mio cugino: mi restituisci i soldi che ti ho prestato": "Prestito", "scrivi a chi ha affittato la mia casa vacanze: il vaso è rotto": "Casa in affitto",
    "scrivi all'elettricista: vorrei un lavoro nel garage, la luce non funziona": "Lavori in casa", "scrivi al falegname: la porta è rotta, può passare dopo le feste?": "Lavori in casa", "scrivi al fabbro: vorrei una serratura nuova, questa è rotta": "Lavori in casa",
    "scrivi all'inquilino che la cauzione gliela restituisco venerdì": "Deposito", "scrivi all'agenzia viaggi: hanno annullato il viaggio, rivoglio i soldi": "Vacanza rovinata", "scrivi alla polizia locale per la multa, guidava mio figlio e ho venduto l'auto dopo": "Multa arrivata tardi",
}.items():
    x = L.quale(f)
    ver(f"non è «{non_questa}…»: «{f}»", not (x and any(s.startswith(non_questa) for s in x.schede)), x and x.schede)

# Ogni voce esiste, e i numeri della frase sono quelli della voce
A_PAROLE = {"due": "2", "tre": "3", "quattro": "4"}   # «sei» e' quasi sempre il verbo


def numeri(testo: str) -> set[str]:
    piano = testo.lower()
    return set(re.findall(r"\d+(?:\.\d{3})*", piano)) | {A_PAROLE[p] for p in re.findall(r"\w+", piano) if p in A_PAROLE}


for x in L.LETTERE:
    voci = [manuale.voce(s) for s in x.schede]
    ver(f"le voci ci sono: {x.schede}", all(voci))
    testo = " ".join(v["sapere"] + " " + v.get("mai", "") + " " + v["nome"] for v in voci if v)
    ver(f"i numeri della frase sono nella voce: {x.schede[:1]}", numeri(x.dillo) <= numeri(testo), sorted(numeri(x.dillo) - numeri(testo)))
    ver(f"una frase intera, non troppo lunga: {x.schede[:1]}", not x.dillo or x.dillo[0].isupper() and x.dillo[-1] == "." and len(x.dillo) <= 330, len(x.dillo))
    ver(f"senza voce non c'e' frase: {x.dillo[:40]}", bool(x.schede) or not x.dillo)
# Una scheda ha una scadenza («fino»): dopo quel giorno non si usa piu', nemmeno chiamandola per nome, e la sua frase non si dice.
CON_LA_SCADENZA = "Come chiedere il risarcimento di un volo"
oggi_vero = manuale.date
ver("prima della scadenza c'e'", manuale.voce(CON_LA_SCADENZA) is not None)
manuale.date = type("DopoLaScadenza", (manuale.date,), {"today": classmethod(lambda c: c(2099, 1, 1))})
ver("dopo la scadenza no", manuale.voce(CON_LA_SCADENZA) is None and manuale.voce("Dimissioni: come si danno e come si ritirano") is not None)
manuale.date = oggi_vero
ver("ogni voce della tabella ha una prova qui", not (senza := [x.schede[0] for x in L.LETTERE if x.schede and not any(L.quale(f) is x for f in CASI)]), senza)

# ---------------------------------------------------------------------------------- la frase c'e' sempre
DILLO = L.quale("scrivimi una lettera di dimissioni").dillo
TESTO = "```testo\nGentile direttore,\ncon la presente rassegno le dimissioni.\n[nome]\n```"
for nome, risposta, attesa in (
        ("manca", TESTO, f"{DILLO}\n\n{TESTO}"),
        ("c'e' gia'", f"{DILLO}\n\n{TESTO}", f"{DILLO}\n\n{TESTO}"),
        ("in grassetto", f"**{DILLO}**\n\n{TESTO}", f"**{DILLO}**\n\n{TESTO}"),
        ("detta a modo suo", f"Attenzione: le dimissioni valgono solo se le presenti online con SPID o CIE, la lettera non basta.\n\n{TESTO}", f"{DILLO}\n\n{TESTO}"),
        ("con un'altra riga che serve", f"Ho lasciato una casella per la data.\n\n{TESTO}", f"{DILLO}\n\nHo lasciato una casella per la data.\n\n{TESTO}"),
        ("senza blocco", "Gentile direttore, me ne vado.", f"{DILLO}\n\nGentile direttore, me ne vado."),
        ("niente da dire", "", "")):
    ver(f"la frase: {nome}", L.con_la_frase(risposta, DILLO) == attesa, repr(L.con_la_frase(risposta, DILLO)))
ver("senza frase non si tocca niente", L.con_la_frase(TESTO, "") == TESTO)

da = time.perf_counter()
for x in ("scrivi " * 120, "disdetta " * 90, "mi hanno mandato " * 50, "una lettera " * 70, "fammi " * 130 + "disdetta", "mail " * 150 + "ferie", "scrivi al negozio " * 45, "deleg" * 170, "non " * 220, "a" * 900):
    L.con_regole(x), L.di_cosa_parla(x), L.quale(x), L.con_la_frase(x, DILLO)
ver("veloce anche coi testi strani", time.perf_counter() - da < 0.6, round(time.perf_counter() - da, 2))

# ---------------------------------------------------------------------------------- in una chat vera
viste, chieste, RISPOSTA = [], [], [TESTO]


async def finta(messages, model, tools=None, **k):
    viste.append(R._con_la_forma(messages))
    return {"choices": [{"message": {"role": "assistant", "content": RISPOSTA[0]}}]}


async def sceglie(messaggi, *a, **k):
    chieste.append(str(messaggi[0]["content"]))
    if "chiede di scrivere una lettera" not in chieste[-1]:
        return ""
    n = next((r.split(".")[0] for r in chieste[-1].split("\n") if "Residenza" in r), "")
    return f"SCHEDA: {n}" if n else "NO"


R._chiama_con_riserve, R._una_riga = finta, sceglie
for f, scheda, chiede in (("scrivi una mail al padrone di casa: la caldaia è rotta da due settimane e non la ripara", "Casa in affitto: chi paga", False),
                          ("preparami la lettera per disdire l'assicurazione della macchina che scade a marzo", "Assicurazione auto scaduta", False),
                          ("scrivi una mail al comune per spostare la residenza dove sto in affitto", "Residenza", True), ("scrivi un messaggio alla maestra: Luca domani esce prima", "", False)):
    viste.clear(), chieste.clear()
    r = asyncio.run(R.chat_completion([], f, username=""))
    detto, x = str(viste[0][-1]["content"]) if viste else "", L.quale(f)
    ver(f"in chat: «{f[:60]}»", (scheda in detto and "chiede un testo da scrivere" in detto if scheda else "Dal manuale di Jack" not in detto) and any("scrivere una lettera" in y for y in chieste) == chiede, detto[-500:])
    ver(f"la frase in cima alla risposta: «{f[:40]}»", r["reply"].startswith(x.dillo) if x else r["reply"].startswith("```testo"), r["reply"][:200])

VOLO = "scrivi la richiesta di rimborso per il volo cancellato"
for quando, si in ((date(2026, 12, 25), True), (date(2099, 1, 1), False)):
    manuale.date = type("UnAltroGiorno", (date,), {"today": classmethod(lambda c, g=quando: c(g.year, g.month, g.day))})
    r = asyncio.run(R.chat_completion([], VOLO, username=""))
    ver(f"la frase di una scheda, il {quando}: {'si dice' if si else 'è scaduta, non si dice'}", r["reply"].startswith(L.quale(VOLO).dillo) == si, r["reply"][:200])
manuale.date = oggi_vero


# Il giorno gia' contato (24/12/2026): Jack diceva «6 mesi» a chi voleva andarsene a fine giugno, e restavano sei giorni.
VIGILIA = date(2026, 12, 24)
for f, deve in (("mi scrivi la disdetta dell'affitto? vorrei andare via a fine giugno", "Per andare via il 30 giugno 2027 deve arrivare entro il 30 dicembre 2026."),
                ("scrivimi la disdetta dell'affitto, lascio casa il 31 marzo", "Se arriva oggi, i 6 mesi finiscono il 24 giugno 2027"),
                ("scrivi la disdetta all'inquilino, il contratto scade il 31 agosto", "deve arrivare entro il 28 febbraio 2027."),
                ("disdetta al mio inquilino, il contratto scade il 1 aprile 2027", "il termine era il 1° ottobre 2026: è passato"),
                ("lettera per avvisare il datore del congedo parentale dal 1 febbraio", "avvisalo entro il 27 gennaio 2027."),
                ("lettera di rinuncia al viaggio organizzato, si parte il 31 dicembre", "avvisa entro il 24 dicembre 2026, cioè oggi.")):
    x = L.quale(f)
    ver(f"il giorno: «{f[:50]}»", x and deve in L.col_giorno(x, f, VIGILIA) and L.col_giorno(x, f, VIGILIA).startswith(x.dillo.split(". ")[0]), x and L.col_giorno(x, f, VIGILIA))
for f in ("scrivi la disdetta dell'affitto", "scrivimi la disdetta dell'affitto, devo mandarla entro il 10 gennaio", "disdetta dell'affitto: sono entrato il 1 marzo 2024", "scrivi le dimissioni dal 15 gennaio"):
    x = L.quale(f)
    ver(f"senza una data sicura la frase resta com'è: «{f[:50]}»", x and L.col_giorno(x, f, VIGILIA) == x.dillo, x and L.col_giorno(x, f, VIGILIA))
for f in ("scrivi al capo che alla cena di venerdì non vengo più", "mail al responsabile: dal 7 gennaio non vado più in ufficio il venerdì", "scrivi al titolare della palestra che da lunedì non vengo più al corso"):
    ver(f"non sono dimissioni: «{f}»", not (L.con_regole(f) and (x := L.quale(f)) and "Dimissioni" in " ".join(x.schede)))

# ---------------------------------------------------------------------------------- il preavviso giusto anche dentro la lettera
for f, corto in (("scrivi al proprietario che lascio la casa in affitto a fine mese, basta un mese di preavviso vero?", True), ("disdetta dell'affitto con preavviso di 30 giorni, scrivila tu", True),
                 ("scrivi la disdetta dell'affitto, vado via tra due mesi", True), ("scrivi la disdetta dell'affitto con 6 mesi di preavviso", False), ("scrivi la disdetta dell'affitto", False),
                 ("scrivi la disdetta dell'affitto: il contratto prevede un mese di preavviso", False), ("scrivi la disdetta dell'affitto della stanza, sono studente fuori sede, un mese di preavviso", False)):
    giusto, nota = L.preavviso(L.quale(f), f, VIGILIA)
    ver(f"{'sei mesi anche nel testo' if corto else 'il preavviso resta com' + chr(39) + 'è'}: «{f[:60]}»", (giusto == "6 mesi" and "con 6 mesi di preavviso" in nota) if corto else (giusto, nota) == ("", ""), (giusto, nota))
SBAGLIATA = "Servono 6 mesi.\n\n```testo\nLascio la casa con un mese di preavviso.\nCon un preavviso di 30 giorni.\n```\n\nCon un mese di preavviso non basta."
ver("l'app mette quello giusto, solo nel testo", L.col_preavviso(SBAGLIATA, "6 mesi") == "Servono 6 mesi.\n\n```testo\nLascio la casa con 6 mesi di preavviso.\nCon un preavviso di 6 mesi.\n```\n\nCon un mese di preavviso non basta.", L.col_preavviso(SBAGLIATA, "6 mesi"))
ver("quello giusto o più lungo non si tocca", L.col_preavviso("```testo\nCon 6 mesi di preavviso, anzi 200 giorni di preavviso.\n```", "6 mesi") == "```testo\nCon 6 mesi di preavviso, anzi 200 giorni di preavviso.\n```")
ver("senza niente da correggere resta uguale", L.col_preavviso(SBAGLIATA, "") == SBAGLIATA and L.preavviso(None, "ciao", VIGILIA) == ("", ""))
ver("il saluto non è una casella", L.con_la_frase(f"{DILLO}\n\n```testo\n[Saluto]\n\nLe comunico…\n[Firma]\n```", DILLO) == f"{DILLO}\n\n```testo\nBuongiorno,\n\nLe comunico…\n[Firma]\n```")
for f, quando in (("disdetta dell'affitto, scrivila: vado via il mese prossimo", "già il mese prossimo:"), ("scrivi la disdetta dell'affitto, me ne vado subito", "andare via il prima possibile:"), ("scrivi la disdetta dell'affitto, vado via tra due mesi", "già tra due mesi:")):
    ver(f"quando vuole andarsene: «{f}»", quando in L.preavviso(L.quale(f), f, VIGILIA)[1], L.preavviso(L.quale(f), f, VIGILIA))
ver("si disdice, non si «disdetta»", L.con_la_frase("```testo\nCon la presente disdetto il contratto.\n```", "") == "```testo\nCon la presente disdico il contratto.\n```"
    and L.con_la_frase("Con la presente recesso dal contratto. Ho disdetto il gas.", "") == "Con la presente recedo dal contratto. Ho disdetto il gas.")


async def tace(*a, **k):
    return ""


R._una_riga = tace
viste.clear()
asyncio.run(R.chat_completion([], "scrivi una mail al comune per spostare la residenza dove sto in affitto", username=""))
ver("se l'AI svelta tace la lettera si scrive lo stesso, senza schede a caso", viste and "Dal manuale di Jack" not in str(viste[0][-1]["content"]), str(viste[0][-1]["content"])[-300:])

print("TUTTO OK" if not male else f"{len(male)} cose da sistemare")
sys.exit(bool(male))
