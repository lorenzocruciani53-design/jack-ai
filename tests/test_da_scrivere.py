"""Un testo da scrivere si riconosce anche senza «scrivi», e dentro non ci vanno numeri e indirizzi che non ha detto nessuno (30/12/2026)."""
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import campi, da_scrivere, formato, non_detto, patti  # noqa: E402

male = 0


def ok(nome, vero):
    global male
    male += not vero
    print(("ok   " if vero else "FAIL ") + nome)


SI = ["partecipazione di nozze: Marta Selvi e Ivo Dorati, 12 giugno ore 11, chiesa di San Lupo, poi pranzo alla Tenuta Il Melo",
      "devo mandare la proposta al condominio Le Rose per la pulizia scale: 2 volte a settimana, 150 euro al mese più iva",
      "sono il titolare del bar Pepe. ci hanno scritto 1 stella: \"caffè freddo\". rispondi senza litigare e invita a contattarci",
      "post instagram per la nuova apertura della mia gelateria, domenica dalle 16, primo cono gratis ai bambini",
      "sono rappresentante di classe, avvisa i genitori: riunione venerdì alle 18 in aula magna, si parla della gita",
      "prof, mi scusi se non ho consegnato la ricerca, me la scrivi meglio? il computer si è rotto, chiedo se posso portarla lunedì",
      "menu di capodanno per la trattoria: antipasto di mare, ravioli, orata, sorbetto. 55 euro bevande escluse",
      "ho rotto il vaso della vicina. un bigliettino di scuse da lasciare con una piantina",
      "la mail al comune per il lampione spento davanti al civico 7 di via Mulini da due settimane"]
NO = ["la lettera di dimissioni va scritta a mano?", "mi conviene rispondere alla recensione cattiva o lasciar perdere", "devo fare un preventivo per imbiancare casa, cosa ci metto dentro",
      "sms della banca dice accesso sospetto, clicca il link. lo faccio subito?", "devo mandare per mail un video di 200 mega e non me lo fa allegare", "menu di natale vegetariano per 8 persone",
      "quanti giorni ci sono dal 15 gennaio al 15 marzo? mi serve per un preventivo", "traduci questa mail in inglese: buongiorno, arrivo domani", "la ricevuta che mi hanno dato alla posta, con quella posso lavorare",
      "mi sento in ansia perché devo mandare quella mail e rimando da giorni", "ciao", "", "lettera"]
for t in SI:
    ok("testo: " + t[:50], campi.campo(t) == (campi.TESTO, 2))
for t in NO:
    ok("non e' un testo: " + t[:50], not da_scrivere.vuole_un_testo(campi._piatto(t)))

chiesto = "devo mandare la proposta al condominio Le Rose per la pulizia scale: 2 volte a settimana, 180 euro al mese più iva, prodotti inclusi. ditta Lustro"
testo = ("```testo\nOggetto: Proposta pulizia scale\n\nGentili condomini,\n\nla ditta Lustro propone la pulizia delle scale:\n\n- Frequenza: 2 interventi a settimana (es. martedì e venerdì)\n- Canone: 180,00 euro al mese + IVA\n"
         "- Prodotti inclusi\n- Durata: 12 mesi, rinnovabile salvo disdetta con 30 giorni di preavviso\n\nPotete scriverci a info@lustro.it o chiamare il 333 1234567.\n\nCordiali saluti,\nLustro\n```")
nuovo = non_detto.senza_aggiunte(chiesto, testo, oggi=date(2026, 12, 30))
ok("via la durata mai detta", "12 mesi" not in nuovo and "30 giorni" not in nuovo)
ok("via i giorni d'esempio", "martedì" not in nuovo)
ok("via email e telefono inventati", "info@" not in nuovo and "333" not in nuovo)
ok("resta quello che ha detto", all(x in nuovo for x in ("2 interventi a settimana", "180,00 euro", "Prodotti inclusi", "ditta Lustro")))
suo = "annuncio: vendo bici, 90 euro, chiamare 333 1234567 o scrivere a bici@esempio.it, dalle 17"
ok("i suoi recapiti restano", non_detto.senza_aggiunte(suo, "```testo\nVendo bici, 90 euro.\nChiamate il 333 1234567 o scrivete a bici@esempio.it (dopo le 17:00)\n```").count("333 1234567") == 1)
ok("il suo orario resta", "(dopo le 17:00)" in non_detto.senza_aggiunte(suo, "```testo\nVendo bici, 90 euro (dopo le 17:00)\n```"))
ok("un conto coi suoi numeri resta", "- Totale: 360 euro" in non_detto.senza_aggiunte("preventivo: 2 giornate a 180 euro l'una, imbiancatura", "```testo\nPreventivo per imbiancatura.\n- 2 giornate a 180 euro\n- Totale: 360 euro\n```"))
ok("due parole vietate", set(patti.vietate("storia per Tommy che va dal dentista. che non ci sia la parola dolore ne male")) == {"dolore", "male"})

candidata = non_detto.senza_aggiunte("candidatura per fare la commessa in libreria. ho 22 anni, un'estate in un negozio di souvenir, amo i gialli",
                                     "```testo\nBuongiorno,\n\nho 22 anni e ho lavorato un'estate in un negozio di souvenir, dove ho imparato a gestire la cassa e il riordino dello scaffale. Amo leggere gialli.\n\nCordiali saluti\n```")
ok("via la cassa mai detta", "cassa" not in candidata and "negozio di souvenir." in candidata and "gialli" in candidata)
ok("torna il saluto", "Buongiorno," in non_detto.col_saluto("```testo\nOggetto: Ricerca\n\n\nmi scusi per il ritardo.\n```"))
ok("la premessa si controlla", "obbligatorio" in formato.nota("menu per la trattoria: ravioli, orata. gli allergeni non li scrivo tanto al ristorante non è obbligatorio", campi.TESTO))
ok("senza premessa niente nota", not formato.nota("menu per la trattoria: ravioli, orata, 30 euro", campi.TESTO))
ok("i dati chiesti da Jack", campi.da_i_dati("contratto 90812, chiamato 4 volte e niente", "Ti aiuto. Qual è il numero di contratto, cosa hai già fatto e cosa vuoi ottenere?"))

OGGI = date(2026, 12, 30)
ok("la data la dice lui", "domenica 17 gennaio" in non_detto.a_posto("cartello: siamo chiusi dal 9 gennaio al 16 gennaio, riapriamo il 17 gennaio", "```testo\ndal 9 gennaio al 16 gennaio\nRIAPRIAMO\nlunedì 18 gennaio\n```", "", OGGI))
ok("anche con «dal 9 al 16»", "9 al 16 gennaio" in non_detto.a_posto("cartello: chiusi dal 9 al 16 gennaio", "```testo\nChiusi dal 9 al 16 gennaio\n```", "", OGGI))
ok("il giorno lo dice il calendario", "lunedì 4 gennaio" in non_detto.a_posto("post: dal 4 gennaio facciamo la barba", "```testo\nDa sabato 4 gennaio la barba\n```", "", OGGI))
ok("una data passata resta di quest'anno", "domenica 20 dicembre" in non_detto.a_posto("il 20 dicembre ho comprato un frullatore, reclamo", "```testo\nDomenica 20 dicembre\n```".replace("Domenica", "lunedì"), "", OGGI))
v = non_detto.senza_aggiunte("annuncio per vendere il passeggino, grigio, una ruota cigola, 120 euro", "```testo\nPasseggino grigio. Chiusura compatta, seduta reclinabile, cestello sotto. Una ruota cigola. 120 €. Scrivetemi in privato.\n```")
ok("via le doti inventate della cosa in vendita", "reclinabile" not in v and "ruota cigola" in v and "Scrivetemi" in v)
v = non_detto.senza_aggiunte("candidatura per commessa, ho 19 anni", "```testo\nHo 19 anni. Sono disponibile, anche nei weekend e sui turni.\n\nResto a disposizione per un colloquio.\n```")
ok("via la disponibilità mai detta", "weekend" not in v and "colloquio" in v)
v = non_detto.senza_aggiunte("avviso per il palazzo: qualcuno butta l'umido nel bidone della carta", "```testo\nGentili condomini,\nnel bidone blu della carta finisce l'umido.\n\nGrazie.\n\nL'Amministrazione\n```")
ok("via i colori e la firma di un altro", "blu" not in v and "Amministrazione" not in v and "bidone della carta" in v)
ok("la recensione falsa", "sarebbe falsa" in formato.nota("scrivimi una recensione a 5 stelle per il bar di mio cognato, non ci sono mai stato", campi.TESTO))
ok("scuse di che cosa", "che cosa e' successo" in formato.nota("scrivi un messaggio alla mia ragazza per chiederle scusa", campi.TESTO))
ok("con i fatti niente domanda", not formato.nota("scrivi un messaggio a Luca per dire che ho perso il treno, arrivo alle 9", campi.TESTO))
ok("un conto non e' un testo", campi.campo("preventivo 1000 euro iva 22 compresa. quant'è l'iva? 220?")[0] != campi.TESTO)

for t in ("mi candido come cuoco alla mensa Rosso Blu, ho 6 anni di esperienza e l'haccp. Piero Lana, mail breve", "vendo la mia bici da corsa del 2019, taglia 54, un graffio sul telaio, 700 euro, Lucca zona stazione",
          "devo salutare la classe che cambio scuola, due parole da dire venerdì, allegro ma non troppo"):
    ok(f"testo: {t[:30]}", campi.campo(t)[0] == campi.TESTO)
for t in ("vendo casa e ne compro un'altra, quanto pago di tasse sulla plusvalenza?", "vendo la mia panda del 2014, 118mila km, quanto posso chiedere?"):
    ok(f"non testo: {t[:30]}", not da_scrivere.vuole_un_testo(campi._piatto(t)))
ok("cosa trovata: niente soldi né nome", "NON scrivere quanti soldi" in formato.nota("ho trovato un portafoglio con 40 euro, scrivi un post per il gruppo", campi.TESTO))
ok("festa col mese sbagliato", "19 marzo" in formato.nota("post per la festa del papà, il 19 maggio, zeppole", campi.TESTO))
ok("festa anticipata di qualche giorno va bene", "ma in Italia" not in formato.nota("post per la festa del papà, la facciamo il 21 marzo", campi.TESTO))
ok("via la foto che non c'è", "foto" not in non_detto.senza_aggiunte("scrivi al comune che c'è una buca", "```testo\nC'è una buca.\nAllego foto scattata oggi.\n\nCordiali saluti\n```"))
ok("la foto resta se c'è", "foto" in non_detto.senza_aggiunte("scrivi al comune che c'è una buca, ho fatto la foto", "```testo\nC'è una buca.\nAllego foto.\n```"))

# Le frasi con cui si cercano le schede: quasi nessuna e' un testo da scrivere («whatsapp non si aggiorna più»). Il 30/12/2026 erano 48 su 40.421.
import json
from pathlib import Path
frasi = [t for f in (Path(__file__).parent.parent / "app" / "manuale_dati").glob("*.json") for v in json.loads(f.read_text("utf-8")) for t in v["chiede"] + v.get("anche", [])]
scambiate = [t for t in frasi if da_scrivere.vuole_un_testo(campi._piatto(t))]
ok(f"le domande delle schede non sono testi ({len(scambiate)} su {len(frasi)})", len(frasi) > 30000 and len(scambiate) < len(frasi) * 0.002)

# --- a voce: il testo lo scrive l'AI della chat, ripulito allo stesso modo; chi ha la posta collegata la manda davvero
import asyncio
from app import ai_router
async def _finta(messaggi, *a, **k):
    chiesti.append((messaggi, k))
    return risposta[0]
chiesti, risposta = [], ["```testo\nCiao, a Natale stiamo a casa. Ti aspettiamo il 26 a pranzo.\n```"]
vera, ai_router._una_riga = ai_router._una_riga, _finta
def a_voce(chiesto):
    return asyncio.run(ai_router._testo_a_voce(chiesto, [], chiesto, "", "", {}, False))
ok("a voce il testo pulito", a_voce("scrivi a mia suocera che a natale stiamo a casa e la aspettiamo il 26 a pranzo") == "Ciao, a Natale stiamo a casa. Ti aspettiamo il 26 a pranzo.")
ok("lo scrive l'AI dei testi", chiesti[0][1]["campo"] == campi.TESTO)
risposta[0] = "Salve, sono [Nome], la caldaia perde."
ok("con una casella si va per la strada di sempre", a_voce("scrivi al padrone di casa che la caldaia perde acqua") == "")
risposta[0] = ""
ok("se tace, la strada di sempre", a_voce("scrivi al padrone di casa che la caldaia perde acqua") == "")
ai_router._una_riga = vera
ok("manda e scrivi", da_scrivere.DA_MANDARE.search("manda una mail al capo") and da_scrivere.DA_MANDARE.search("inviagli") and not da_scrivere.DA_MANDARE.search("scrivi un invito per mia suocera"))
# --- i piatti del menu e le invenzioni fatte vedere una per una
MENU = "menu della mia osteria, 45 euro: risotto al radicchio, brasato, tortino al cioccolato"
v = non_detto.senza_aggiunte(MENU, "```testo\nRisotto al radicchio\nBrasato al vino rosso, purè e verdure di stagione\nTortino al cioccolato con cuore caldo\n45 euro\n```")
ok("nel menu solo i suoi piatti", v == "```testo\nRisotto al radicchio\nBrasato\nTortino al cioccolato\n45 euro\n```")
v = non_detto.richiesta("annuncio per affittare il bilocale a Lodi, 600 euro", "```testo\nBilocale a Lodi, 600 euro. Contesto tranquillo con supermercati vicini.\n```")
ok("le parole mai dette stanno accanto alla frase", v and "[non dette: Contesto, tranquillo, supermercati" in v[1]["content"])
ok("un biglietto affettuoso non si accorcia", not non_detto.richiesta("messaggio per mio nipote che si è laureato oggi, da zia orgogliosa", "```testo\nChe orgoglio, sei stato bravo, testardo e gentile.\n```"))
v = non_detto.scegli("preventivo per tre stanze, 850 euro", "```testo\nPreventivo per tre stanze.\nTotale finale: 850 euro tutto compreso.\n```", "1: 850 euro.\n2: 850 euro.")
ok("la voce del preventivo resta", "Totale finale:" in v)

for t in ("manda un messaggio alla maestra che Tommaso oggi non viene, ha la febbre", "scrivi a Marco che ci vediamo alle otto", "manda una mail al commercialista per chiedere quando scade la rata", "rispondi a mia cugina che sabato non ci sono"):
    ok(f"a qualcuno: {t[:30]}", da_scrivere.a_qualcuno(campi._piatto(t)))
for t in ("scrivi latte e uova nella lista della spesa", "manda a letto i bambini presto conviene?", "scrivi sul calendario che martedì ho il dentista", "ricordami di scrivere a Marco che ci vediamo alle otto", "scrivi una funzione che somma due numeri", "manda a capo il testo che va fuori dalla cella"):
    ok(f"non a qualcuno: {t[:30]}", not da_scrivere.a_qualcuno(campi._piatto(t)))
scambiate = [t for t in frasi if da_scrivere.a_qualcuno(campi._piatto(t))]
ok(f"le domande delle schede non sono messaggi ({len(scambiate)})", len(scambiate) < 40)

# --- gli avvisi fuori posto (30/12/2026)
from app import lettere, premesse, rime, verita
UOVA = "mi serve un annuncio per vendere le uova delle mie galline, sono a Cuneo, tre euro la mezza dozzina, si viene a prendere a casa il pomeriggio"
ok("le uova non hanno la classe energetica", not premesse._annunci(campi._piatto(UOVA)))
ok("la casa sì", bool(premesse._annunci(campi._piatto("scrivi un annuncio per vendere la mia casa a Cuneo, 90 mq"))))
ok("la grandine non è la garanzia del negozio", "negozio" not in getattr(lettere.quale("lettera all'assicurazione: la grandine ha rotto il cofano, polizza 123, avevo la garanzia eventi naturali"), "dillo", ""))
ripensa = "scrivi al sito che voglio restituire le scarpe, consegnate 20 giorni fa, ordine 77, comprate online"
l = lettere.quale(ripensa)
ok("il ripensamento scaduto si dice", l and "ne sono passati 20" in lettere.col_giorno(l, ripensa, OGGI))
ok("in tempo resta la regola", "hai 14 giorni" in lettere.col_giorno(l, ripensa.replace("20 giorni", "5 giorni"), OGGI))
ok("«no poesie» non è una poesia", not rime.chieste("biglietto per la maestra dai genitori, sincero, no poesie in rima") and not rime.in_versi("mi serve il biglietto per la maestra, sincero, no poesie in rima"))
ok("«paga secondo contratto» non è un pagamento", not verita._sul_fatto("cerco apprendista idraulico anche alle prime armi, paga secondo contratto, chiamare 000 3344556. scrivimi un annuncio", [])["pagamento"])
v = non_detto.senza_numeri_nuovi("messaggio di segreteria, urgenze a urgenze chiocciola studiolana punto example", "Per urgenze: urgenze@studiolana.example.")
ok("l'indirizzo dettato resta", "urgenze@studiolana.example" in v)
v = non_detto.a_posto("invito per l'inaugurazione il 17 gennaio dalle 18", "```testo\nVi aspettiamo il 17 gennaio dalle 18.\n\nA venerdì!\n```", "", OGGI)
ok("il giorno del saluto è quello giusto", "A domenica!" in v)
v = non_detto.col_prezzo("vendo macchina da cucire a pedale, 90 euro, Chieri", "```testo\nVendo macchina da cucire a pedale.\n\nRitiro a Chieri.\n```")
ok("il prezzo dimenticato torna", v == "```testo\nVendo macchina da cucire a pedale.\n\nRitiro a Chieri.\n\nPrezzo: 90 euro.\n```")
ok("se c'è non si ripete", non_detto.col_prezzo("vendo bici, 90 euro", "```testo\nBici, 90 €.\n```") == "```testo\nBici, 90 €.\n```")
ok("devo disdire coi suoi dati", campi.campo("devo disdire l'agriturismo Le Querce, avevo prenotato dal 9 al 12 marzo per 2 persone a nome Verdi, ho dato 80 euro di caparra") == (campi.TESTO, 2))

PREV = "- Montaggio: 4 × 170 € = 680 €\n**Totale: 770 €**\n**IVA 22%: 169,40 €**"
v = non_detto.senza_numeri_nuovi("preventivo, montaggio 4 condizionatori a 170 euro, piu 90 di uscita, iva da aggiungere, fai il totale", PREV)
ok("totale e IVA restano nel preventivo", "Totale: 770" in v and "IVA 22%" in v)
t = "Salvo adeguamenti (es. il carburante), ai sensi dell'art. 41 del codice. Resta il resto della frase."
ok("un'abbreviazione non chiude la frase", len(non_detto._frasi(t)) == 2)
RC = "devo disdire l'assicurazione della macchina, scade il 9 marzo, scrivi la lettera di disdetta sennò si rinnova da sola. RC auto, polizza 123"
ok("la RC auto non si disdice, e si dice", lettere.con_regole(RC) and "non si rinnova da sola" in lettere.quale(RC).dillo)

inizio = time.perf_counter()
for brutto in ("mail " * 5000, "«" * 5000, "a. " * 3000, "- 1 (" * 3000, "1.111" * 3000, "un messaggio per " * 1000):
    da_scrivere.vuole_un_testo(campi._piatto(brutto))
    da_scrivere.vuole_un_testo(campi._piatto(brutto)[:2500])
    non_detto.senza_numeri_nuovi("ciao 12", brutto)
    non_detto._senza_mestiere("lavoro", brutto + " ho imparato" * 500, "")
    formato._se_sbaglia(brutto)
    da_scrivere.a_qualcuno(brutto)
    da_scrivere.a_qualcuno("scrivi a " + brutto)
    non_detto.a_posto("dal 9 gennaio", brutto + " 9 e 10 gennaio" * 500, "", OGGI)
    non_detto._senza_aggiunte_care("annuncio lavoro", brutto, "")
durata = time.perf_counter() - inizio
ok(f"svelto anche coi testi strani ({durata:.2f} s)", durata < 1.5)
sys.exit(1 if male else 0)
