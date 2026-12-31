"""Quello che in un testo da mandare non aveva detto nessuno (non_detto.py) e i siti che non esistono (indirizzi.py), 24/12/2026. Frasi inventate, niente rete.
Uso: python tests/test_non_detto.py"""
import asyncio
import os
import socket
import sys
import time
from datetime import date
from pathlib import Path

os.environ.update(SECRET_KEY="k", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", OPENROUTER_API_KEY="", GROQ_API_KEY="g", NVIDIA_NIM_API_KEY="n", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  MISTRAL_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="", BRAVE_API_KEY="", AMMINISTRATORI="", SITE_URL="", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", SENZA_AI_DI_PROVA="")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import ai_router as R, campi, indirizzi as I, non_detto as N  # noqa: E402

male, OGGI = [], date(2026, 12, 24)


def ver(cosa, bene, *altro):
    if not bene:
        male.append(cosa)
        print("FAIL", cosa, *altro)


# ---------------------------------------------------------------------------------- le date e il genitore
for chiesto, scritto, atteso in (
        ("tabella: Nadia prenota entro il 10 maggio, Remo preventivi entro il 15", "Nadia entro il 10 maggio 2026, Remo entro il 15 maggio 2026.", "Nadia entro il 10 maggio, Remo entro il 15 maggio."),
        ("mail al cliente: il piano arriva il 22 non il 15, montaggio 24 mattina 8.30", "Arriverà il 22 dicembre invece del 15 previsto; montaggio **24 dicembre alle ore 8.30**.", "Arriverà il 22 invece del 15 previsto; montaggio **24 alle ore 8.30**."),
        ("mail al cliente: il piano arriva il 22", "Entro martedì 22 dicembre arriva.", "Entro il 22 arriva."),
        ("lettera al comune per il lampione", "Roma, 24 dicembre 2026\n\nGentile ufficio, è spento.", "Roma, 24 dicembre 2026\n\nGentile ufficio, è spento."),
        ("avviso: chiusi domani", "Domani, 25 dicembre, siamo chiusi.", "Domani, 25 dicembre, siamo chiusi."),
        ("riunione il 3 marzo 2027", "La riunione è il 3 marzo 2027.", "La riunione è il 3 marzo 2027."),
        ("mail alla prof per un colloquio, mia figlia Lia ha preso due 4", "Gentile professoressa,\nsono il papà di Lia.\n\nLa mamma di Lia", "Gentile professoressa,\nsono un genitore di Lia.\n\nUn genitore di Lia"),
        ("mail alla prof, sono la mamma di Lia", "sono la mamma di Lia.", "sono la mamma di Lia."),
        ("mail alla prof, mia figlia va male e sono preoccupata", "sono la mamma di Lia.", "sono la mamma di Lia."),
        ("invito per la festa di mio padre", "Festeggiamo il papà di Marco!", "Festeggiamo il papà di Marco!")):
    ver(f"date e genitore: «{chiesto[:50]}»", N.a_posto(chiesto, scritto, "", OGGI) == atteso, N.a_posto(chiesto, scritto, "", OGGI))
ver("la scadenza calcolata dal programma tiene l'anno", "2027" in N.a_posto("disdetta da fine giugno", "Vale dal 30 giugno 2027.", "[Nota: 30 giugno 2027]", OGGI))
ver("se Jack sa gia' chi e', resta", "la mamma" in N.a_posto("mail alla maestra per mia figlia Lia", "sono la mamma di Lia", "", OGGI, "È la mamma di Lia, vive a Pisa"))

# «Sono proprietario» e «Saluto,» (24/12/2026)
for chiesto, scritto, atteso in (
        ("scrivi al comune che non voglio pagare la tassa rifiuti sulla casa vuota dei miei nonni", "Buongiorno,\n\nsono proprietario della casa dei miei nonni, vuota da tempo.", "Buongiorno,\n\nscrivo per la casa dei miei nonni, vuota da tempo."),
        ("scrivi al comune: sono la proprietaria di un box in via Po", "sono la proprietaria di un box in via Po", "sono la proprietaria di un box in via Po"),
        ("scrivi all'amministratore che la mia casa ha una crepa", "sono proprietaria della casa al terzo piano", "sono proprietaria della casa al terzo piano"),
        ("scrivi al vicino che cade acqua", "```testo\nOggetto: Acqua\n\nSaluto,\n\ncade acqua dal balcone.\n```", "```testo\nOggetto: Acqua\n\nBuongiorno,\n\ncade acqua dal balcone.\n```"),
        ("messaggio per il gruppo del calcetto: giovedì alle 21, chi viene?", "```testo\nOggetto: Calcetto\n\nCiao a tutti, giovedì alle 21, chi viene?\n\nGrazie,\nJack\n```", "```testo\nCiao a tutti, giovedì alle 21, chi viene?\n\nGrazie.\n```"),
        ("mail al capo: domani entro alle 11", "```testo\nOggetto: Domani\n\nBuongiorno,\n\nentro alle 11.\n\nCordiali saluti,\n```", "```testo\nOggetto: Domani\n\nBuongiorno,\n\nentro alle 11.\n\nCordiali saluti\n```"),
        ("biglietto per le nozze di Sara e Davide", "```testo\nCari Sara e Davide,\n\nvi auguriamo una vita felice.\n\nAuguri,\n```", "```testo\nCari Sara e Davide,\n\nvi auguriamo una vita felice.\n\nAuguri\n```"),
        ("scrivi a Jack: ci vediamo alle 9", "Ciao Jack,\nci vediamo alle 9.\nJack", "Ciao Jack,\nci vediamo alle 9.\nJack"),
        ("scrivi al vicino che cade acqua, sono Lia", "```testo\nCiao,\n\ncade acqua.\n\nUn saluto,\nLia\n```", "```testo\nCiao,\n\ncade acqua.\n\nUn saluto,\nLia\n```"),
        # i nomi che nessuno ha detto: mandato cosi', il vicino leggerebbe il nome di un altro
        ("due frasi di auguri al vicino del piano di sopra", "```testo\nCaro Mario,\ntanti auguri di buon Natale.\nA presto,\nLaura\n```", "```testo\nCaro vicino,\ntanti auguri di buon Natale.\nA presto\n```"),
        ("lettera alla maestra per l'assenza di Marco", "```testo\nGentile Maria,\nMarco era malato.\nCordiali saluti\n```", "```testo\nGentile maestra,\nMarco era malato.\nCordiali saluti\n```"),
        ("messaggio al meccanico: la macchina fa rumore", "```testo\nBuongiorno Luca,\nla macchina fa rumore.\nGrazie,\nAnna Rossi\n```", "```testo\nBuongiorno,\nla macchina fa rumore.\nGrazie.\n```"),
        ("rispondi a Paola che va bene giovedì", "```testo\nCiao Paola,\nva bene giovedì.\nA presto\n```", "```testo\nCiao Paola,\nva bene giovedì.\nA presto\n```"),
        ("scrivi a mamma che arrivo tardi", "```testo\nCiao Mamma,\narrivo tardi.\n```", "```testo\nCiao Mamma,\narrivo tardi.\n```"),
        ("fammi un esempio di mail di benvenuto", "```testo\nCiao Luca,\nbenvenuto!\nA presto,\nSara\n```", "```testo\nCiao Luca,\nbenvenuto!\nA presto,\nSara\n```")):
    ver(f"a posto: {chiesto[:40]}", N.a_posto(chiesto, scritto, "", OGGI) == atteso, N.a_posto(chiesto, scritto, "", OGGI))

ver("il suo nome, che Jack conosce, resta nella firma", N.a_posto("scrivi al vicino che cade acqua", "Ciao,\ncade acqua.\nUn saluto,\nLia", "", OGGI, "", "Lia Verdolini") == "Ciao,\ncade acqua.\nUn saluto,\nLia")

# ---------------------------------------------------------------------------------- le aggiunte tipiche: le toglie il programma
for chiesto, scritto, atteso in (
        ("annuncio cappotto nero, usato due volte, 35 euro", "Cappotto nero, usato due volte, condizioni eccellenti. Prezzo 35 euro leggermente trattabile. Spedizione a carico dell'acquirente.", "Cappotto nero, usato due volte. Prezzo 35 euro."),
        ("annuncio affitto bilocale arredato a Lodi, 600 euro", "Bilocale luminoso e arredato a Lodi, vicino ai mezzi. La casa è luminosa, arredata e silenziosa. 600 euro, spese escluse.", "Bilocale arredato a Lodi. La casa è arredata. 600 euro."),
        ("candidatura commessa, ho fatto la barista due anni", "Ho lavorato due anni come barista e sono disponibile da subito.", "Ho lavorato due anni come barista e sono disponibile."),
        ("candidatura barista, ho 20 anni", "Ho 20 anni. Sono disponibile da subito e nei prossimi giorni per un colloquio.", "Ho 20 anni. Sono disponibile nei prossimi giorni per un colloquio."),
        ("presentazione: idraulico da 15 anni a Bergamo", "Idraulico da 15 anni a Bergamo. Interventi rapidi, lavori a regola d'arte e preventivi chiari. Contattami!", "Idraulico da 15 anni a Bergamo. Contattami!"),
        ("annuncio: vendo auto, non trattabile, 3000 euro", "Vendo auto a 3000 euro, prezzo non trattabile.", "Vendo auto a 3000 euro, prezzo non trattabile."),
        ("annuncio bici in buone condizioni 80 euro", "Bici in buone condizioni, 80 euro.", "Bici in buone condizioni, 80 euro.")):
    fatto = N.senza_aggiunte(chiesto, f"```testo\n{scritto}\n```")[9:-4]
    ver(f"via le aggiunte tipiche: «{chiesto[:45]}»", fatto == atteso, fatto)
ver("in una favola restano", "vicino alla stazione" in N.senza_aggiunte("scrivimi una favola", "```testo\nC'era una casa vicino alla stazione, luminosa e silenziosa.\n```"))
ver("quelle che non sa tagliare le mostra all'AI svelta", "di sicuro non ha detto «ottimo stato»" in N.richiesta("annuncio tavolo di noce", "```testo\nTavolo che si presenta in un ottimo stato grazie alle cure di noce.\n```")[1]["content"],
    N.richiesta("annuncio tavolo di noce", "```testo\nTavolo che si presenta in un ottimo stato grazie alle cure di noce.\n```"))

# ---------------------------------------------------------------------------------- i fatti in piu': li trova un'AI, li toglie il programma
BICI = "annuncio per vendere la bici da uomo, marca Zefiro, 26 pollici, un graffio, 80 euro, ritiro a Terni"
SCRITTO = "```testo\nVendo bici da uomo Zefiro\n\nBici da uomo, marca Zefiro, ruote da 26 pollici. Usata poco e tenuta benissimo. Ha un graffio.\n\nPrezzo: 80 euro, leggermente trattabile.\nRitiro a mano a Terni (no spedizione).\n\nContattami per informazioni.\n```"
chiede = N.richiesta(BICI, SCRITTO)
ver("si fanno controllare solo le frasi che dicono qualcosa in piu'", chiede and "Usata poco" in chiede[1]["content"] and "leggermente trattabile" in chiede[1]["content"] and "Ha un graffio" not in chiede[1]["content"].split("scritte per lei:")[1].split("Cerca i fatti")[0], chiede)
numeri = {f.split(". ", 1)[1].split("  [non dette")[0]: f.split(". ", 1)[0] for f in chiede[1]["content"].split("scritte per lei:\n")[1].split("\n\n")[0].split("\n")}
pulito = N.scegli(BICI, SCRITTO, f"{numeri['Usata poco e tenuta benissimo.']}: VIA\n{numeri['Prezzo: 80 euro, leggermente trattabile.']}: Prezzo: 80 euro.")
ver("via i fatti inventati, resta il resto", "Usata poco" not in pulito and "trattabile" not in pulito and "Prezzo: 80 euro.\n" in pulito and "Ha un graffio." in pulito and pulito.startswith("```testo\n") and pulito.endswith("\n```"), pulito)
n = numeri["Prezzo: 80 euro, leggermente trattabile."]
for cosa, detto in (("una parola nuova", f"{n}: Prezzo: 80 euro, spedizione gratuita e pagamento anche a rate."), ("un numero cambiato", f"{n}: Prezzo: 90 euro."), ("un fatto suo buttato", f"{n}: VIA"), ("va tutto bene", "0"), ("l'AI tace", ""), ("un discorso", "Il testo mi sembra corretto."),
                    ("un numero che non c'e'", "14: VIA")):
    ver(f"non si accetta: {cosa}", N.scegli(BICI, SCRITTO, detto) == SCRITTO, N.scegli(BICI, SCRITTO, detto))
ver("se dovesse togliere quasi tutto resta com'era", N.scegli("annuncio per il gatto", "```testo\nRegalo un gatto. Vaccinato e sterilizzato da poco. Abituato ai bambini e agli altri animali di casa. Molto affettuoso e tranquillo.\n```", "1: VIA\n2: VIA\n3: VIA\n4: VIA").count("Vaccinato") == 1)
for f in ("scrivimi una favola su un drago", "un tema sulla primavera", "discorso per il matrimonio di mio fratello", "auguri per zia Pina", "scrivi la disdetta della palestra", "un modello di mail per i clienti", "una poesia per la nonna"):
    ver(f"qui non si controlla: «{f}»", N.richiesta(f, "```testo\nC'era un drago verde che viveva su una montagna altissima.\n```") == [])
ver("se dice solo quello che ha detto lui non si chiede niente", N.richiesta("messaggio alla maestra: oggi Sara esce alle 11 per il dentista", "```testo\nBuongiorno maestra,\noggi Sara esce alle 11 per il dentista.\nGrazie\n```") == [])
ver("«sì, scrivilo»: quello che aveva detto prima vale", N.richiesta("sì, scrivilo", "```testo\nVendo un tavolo di noce da sei posti.\n```", "vendo un tavolo di noce da sei posti") == [])

# ---------------------------------------------------------------------------------- chiede un testo?
for f in ("annuncio affitto monolocale 30 mq a Pisa, 480 euro", "candidatura per fare il barista, ho 20 anni", "trasforma questi appunti in una mail: riunione giovedì alle 15, firmo Paolo", "fanne un post per facebook: sabato mercatino in piazza"):
    ver(f"e' un testo da scrivere: «{f[:45]}»", campi.campo(f, []) == (campi.TESTO, 2), campi.campo(f, []))
for f in ("annuncio falso di una casa vacanze, ho già pagato 200 euro", "annuncio di lavoro trovato online, mi chiedono 50 euro", "trasforma 5 km in metri", "candidatura per il concorso entro quando va mandata"):
    ver(f"questo no: «{f[:45]}»", campi.campo(f, []) != (campi.TESTO, 2), campi.campo(f, []))
ver("i dati chiesti da Jack", campi.da_i_dati("ho 24 anni, due stagioni in pizzeria, parlo tedesco", "Certo. Mi dici età, esperienze e lingue?") and not campi.da_i_dati("e quanto costa?", "Mi dici l'età?") and not campi.da_i_dati("bello, grazie", "Ecco. Vuoi che lo accorci?")
    and not campi.da_i_dati("lascia stare", "Mi dici l'età?"))

# ---------------------------------------------------------------------------------- i siti
cercati = []


async def rete(nome, porta):
    cercati.append(nome)
    if nome in ("inps.it", "www.inps.it", "www.solocolwww.it"):
        return [1]
    raise socket.gaierror(socket.EAI_AGAIN if "lento" in nome else socket.EAI_NONAME, "no")


async def prova(testo, saputi=""):
    asyncio.get_running_loop().getaddrinfo = rete
    return await I.veri(testo, saputi)


for testo, atteso in (("Vai sul Portale (portale.inventato.gov.it) e cerca la targa.", "Vai sul Portale e cerca la targa."), ("Apri www.sito-che-non-ce.it/pagina e scrivi.", "Apri il sito ufficiale e scrivi."), ("Prenota su sito-che-non-ce.it oggi.", "Prenota sul sito ufficiale oggi."),
                      ("Il modulo è [qui](https://sito-che-non-ce.it/modulo).", "Il modulo è qui."), ("Vai su inps.it.", "Vai su inps.it."), ("Vai su solocolwww.it.", "Vai su www.solocolwww.it."), ("Vai su lento.it.", "Vai su lento.it."),
                      ("Scrivi a info@sito-che-non-ce.it.", "Scrivi a info@sito-che-non-ce.it."), ("```python\nu = 'https://sito-che-non-ce.it'\n```", "```python\nu = 'https://sito-che-non-ce.it'\n```"), ("Usa node.js.", "Usa node.js.")):
    ver(f"i siti: «{testo[:50]}»", asyncio.run(prova(testo)) == atteso, asyncio.run(prova(testo)))
for testo, atteso in (("Prenoti sul sito ufficiale **a.it**, alla pagina dei biglietti.", "Prenoti sul sito ufficiale, alla pagina dei biglietti."), ("Vai sul sito ufficiale del Parco: a.it. Poi scegli.", "Vai sul sito ufficiale del Parco. Poi scegli."),
                      ("Il sito ufficiale è a.it.", "Cerca il sito ufficiale su internet."), ("Il sito è a.it, gratis.", "Cerca il sito ufficiale su internet, gratis."), ("Vai su a.it, che è il sito ufficiale.", "Vai sul sito ufficiale."),
                      ("Apri il sito ufficiale. Il sito ufficiale è in inglese.", "Apri il sito ufficiale. Il sito ufficiale è in inglese.")):
    ver(f"tolto il sito la frase sta in piedi: «{testo}»", I.togli(testo, ["a.it"]) == atteso, I.togli(testo, ["a.it"]))
cercati.clear()
ver("quelli che ha scritto lui, o letti sul web, non si toccano", asyncio.run(prova("Vai su nuovo-sito-mai-visto.it.", "ho visto nuovo-sito-mai-visto.it")) == "Vai su nuovo-sito-mai-visto.it." and not cercati, cercati)

# ---------------------------------------------------------------------------------- in chat, e in fretta
RISPOSTA = [SCRITTO]


async def finta(messages, model, tools=None, **k):
    return {"choices": [{"message": {"role": "assistant", "content": RISPOSTA[0]}}]}


async def svelta(messaggi, *a, **k):
    chiesto = str(messaggi[-1]["content"])
    if "scritte per lei" not in chiesto:
        return ""
    riga = next((r for r in chiesto.split("\n") if "trattabile" in r and r[:1].isdigit()), "")
    return f"{riga.split('.')[0]}: Prezzo: 80 euro." if riga else "0"


R._chiama_con_riserve, R._una_riga = finta, svelta
r = asyncio.run(R.chat_completion([], BICI, username=""))
ver("in chat: il prezzo non e' piu' trattabile", "Prezzo: 80 euro.\n" in r["reply"] and "trattabile" not in r["reply"], r["reply"])
RISPOSTA[0] = "```testo\nGentile professoressa,\nsono il papà di Lia.\n```"
r = asyncio.run(R.chat_completion([], "mail alla prof per un colloquio, mia figlia Lia ha preso due 4", username=""))
ver("in chat: «un genitore»", "sono un genitore di Lia" in r["reply"], r["reply"])
da = time.perf_counter()
for x in ("a. " * 1500, "10 maggio " * 500, "il papà di " * 400, "1: VIA\n" * 600, "www." * 1200, "a.it " * 800, "```" * 1000, "[a](https://a.it) " * 200, "\n" * 3000):
    N.a_posto(x[:900], x, "", OGGI), N.senza_aggiunte("annuncio", x), N.richiesta(x[:900], x), N.scegli(x[:900], x, x), I.da_cercare(x, ""), I.togli(x, ["a.it"]), campi.da_i_dati(x[:900], x[:1200])
    campi.campo(x[:900], [])
ver("veloce anche coi testi strani", time.perf_counter() - da < 3, round(time.perf_counter() - da, 2))

ver("un prefisso inventato coi segni al posto delle cifre", "081" not in N.senza_numeri_nuovi("rispondi alla recensione", "Ci chiami allo 081 XXXXXXX."), N.senza_numeri_nuovi("rispondi alla recensione", "Ci chiami allo 081 XXXXXXX."))
ver("le taglie restano", N.senza_numeri_nuovi("annuncio felpa", "Taglia XXL o XXXL.") == "Taglia XXL o XXXL.", "")
ver("un esempio senza piu' i nomi dei siti si toglie", I.togli("Ogni Regione ha il suo (es. *a.it* per la Lombardia, *b.it* per la Toscana).", ["a.it", "b.it"]) == "Ogni Regione ha il suo.", I.togli("Ogni Regione ha il suo (es. *a.it* per la Lombardia, *b.it* per la Toscana).", ["a.it", "b.it"]))
print("TUTTO OK" if not male else f"{len(male)} cose da sistemare")
sys.exit(bool(male))
