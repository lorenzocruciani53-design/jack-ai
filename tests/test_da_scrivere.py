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

inizio = time.perf_counter()
for brutto in ("mail " * 5000, "«" * 5000, "a. " * 3000, "- 1 (" * 3000, "1.111" * 3000, "un messaggio per " * 1000):
    da_scrivere.vuole_un_testo(campi._piatto(brutto))
    da_scrivere.vuole_un_testo(campi._piatto(brutto)[:2500])
    non_detto.senza_numeri_nuovi("ciao 12", brutto)
    non_detto._senza_mestiere("lavoro", brutto + " ho imparato" * 500, "")
    formato._se_sbaglia(brutto)
durata = time.perf_counter() - inizio
ok(f"svelto anche coi testi strani ({durata:.2f} s)", durata < 1.5)
sys.exit(1 if male else 0)
