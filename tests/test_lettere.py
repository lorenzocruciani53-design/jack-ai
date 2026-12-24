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
ver("si cerca di cosa parla, non «scrivi una lettera»", L.di_cosa_parla("mi prepari la raccomandata per contestare la multa?") == "per contestare la multa?", L.di_cosa_parla("mi prepari la raccomandata per contestare la multa?"))

# ---------------------------------------------------------------------------------- quale, e con che frase
CASI = {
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
}
for f, titolo in CASI.items():
    x = L.quale(f)
    trovato = " + ".join(x.schede) if x else None
    ver(f"la voce per «{f}»", trovato == titolo if not titolo else trovato is not None and all(any(s.startswith(p) for s in x.schede) for p in titolo.split(" + ")), trovato)
for f in ("scrivi al comune per la residenza", "scrivi una lettera al sindaco per il parco", "scrivi alla scuola che siamo in ritardo", "scrivi alla banca per sapere gli orari", "scrivi al condominio che vendo una bicicletta", "", None):
    ver(f"nessuna di quelle: «{f}»", L.quale(f) is None, L.quale(f))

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
