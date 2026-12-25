"""«Sì, procedi»: Jack si ricorda che cosa gli era stato chiesto, e un sì e' un pagamento solo se quello che proponeva era pagare.

Provando con un'AI vera (25/12/2026): alla prima risposta Jack chiede il cognome dell'ordine, l'utente scrive «Sì, procedi» e da li' in poi per Jack la richiesta erano le parole sue
(«Non sono riuscito a trovare…»), senza il giorno, le arance e il codice; e in fondo la risposta vera spariva dietro «Non l'ho fatto: pagamenti, acquisti e abbonamenti li confermi sempre tu»."""
import os
import sys

for _n in ("SUPABASE_URL", "SUPABASE_KEY", "SUPABASE_SERVICE_KEY"):
    os.environ[_n] = ""
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from richiesta_intera import *   # noqa: E402,F401,F403
from app import estranei, pagamenti_detti  # noqa: E402

D = ("ciao, la prossima cassetta dell'orto arriva giovedi ma giovedi non c'è nessuno in casa, falla arrivare sabato. e al posto dei finocchi fammi mettere le arance. "
     "il sito è cassettadellorto-verdolini.test, ordine OR-2318 a nome Grassi")
A = "Non ho trovato l'ordine. Potresti dirmi il cognome esatto dell'ordine o controllare se ci sono altre pagine (es. «Come funziona») dove fare queste modifiche?"


class Orto(Sito):
    CASA, TIT = "https://cassettadellorto-verdolini.test", "Cassetta dell'orto"

    def pagine(self):
        return {"/": ("Cassetta dell'orto", [("Home", "/", ""), ("Il tuo ordine", "/ordine", "")], ["Fattura Edilmarche: 1.200 euro"])}


visto = []
vero = estranei.chiesto
estranei.chiesto = lambda stato: visto.append(vero(stato)) or visto[-1]


def dopo(detto, *mosse, prima):
    visto.clear()
    r, v = jack(Orto(), detto, *mosse, prima=prima)
    return r["reply"], (visto or [""])[0], v


APRI = [("pc_browser_apri", {"cosa": "cassettadellorto-verdolini.test"})]
PRIMA = [{"role": "user", "content": D}, {"role": "assistant", "content": A}]
for detto in ("Sì, procedi.", "ok", "vai pure"):
    r, c, _v = dopo(detto, APRI, "Ho aperto il sito dell'orto.", prima=PRIMA)
    ver("Grassi" in c and "OR-2318" in c and "sabato" in c and "arance" in c, f"«{detto}»: la richiesta resta quella dell'utente", c[:200])
    ver("[Nota automatica" not in c, f"«{detto}»: le note del programma non sono parole sue", c[-200:])
    ver("confermi sempre tu" not in r, f"«{detto}» a una domanda sul cognome non e' un pagamento", r)
# due «sì» di fila: la richiesta sta piu' indietro
r, c, _v = dopo("Sì", APRI, "Ho aperto il sito dell'orto.", prima=[*PRIMA, {"role": "user", "content": "Sì, procedi."}, {"role": "assistant", "content": "Ho cambiato il giorno. Passo ai prodotti?"}])
ver("OR-2318" in c and "arance" in c and "Passo ai prodotti?" in c, "due sì di fila: la richiesta non si perde", c[:300])
# una richiesta nuova non si porta dietro quella di prima
r, c, _v = dopo("adesso apri il sito della biblioteca comunale e cerca il romanzo di Moresca per il corso di lettura", APRI, "Aperto.", prima=PRIMA)
ver("OR-2318" not in c, "una richiesta nuova e intera resta da sola", c[:300])

# la risposta vera non sparisce
for dom, risp in (("Vuoi che controlli l'importo della fattura di Edilmarche?", "La fattura di Edilmarche è di 1.200 euro."), ("Ti faccio la somma?", "Fattura Edilmarche: 1.200 euro.")):
    r, _c, _v = dopo("Sì", APRI, risp, prima=[{"role": "user", "content": "guarda le fatture su cassettadellorto-verdolini.test"}, {"role": "assistant", "content": "Ne vedo una. " + dom}])
    ver("1.200" in r and "confermi sempre tu" not in r, f"«{dom}» «Sì»: resta la risposta", r)

NIENTE = ("Vuoi che controlli l'importo della fattura di Edilmarche?", "Vuoi che ti faccia la somma?", "Vuoi che mandi la fattura a Rosa?", "Potresti dirmi il cognome esatto dell'ordine?", "Vuoi che cambi l'ordine delle foto?",
          "Posso cambiare il giorno dell’ordine?", "Vuoi che apra il conto corrente per leggere il saldo?", "Vuoi che metta le bollette in una cartella?", "Vuoi che stampi il biglietto?", "Vuoi che scriva la spesa nel foglio?",
          "Aggiungo anche le rate al foglio?", "Vuoi che calcoli le tasse?", "Salvo la polizza nei Documenti?", "Vado avanti con l'ordine alfabetico?", "Vuoi che ordini i file per data?", "Procedo a mettere le bollette nella cartella?",
          "Completo la tabella delle fatture?", "Faccio il conto delle rate rimaste?", "Vuoi che invii la fattura al cliente?", "Confermo l'ordine delle righe?", "Vuoi che confermi l'invio?", "Lo stampo?")
PAGO = ("Vuoi che proceda con l'ordine?", "Vuoi che paghi la bolletta?", "Confermo l'acquisto?", "Vuoi che ordini la pizza?", "Vuoi che la ordini?", "Procedo con il pagamento?", "Vuoi che lo compri?", "Vuoi che completi il checkout?",
        "Faccio il bonifico adesso?", "Vuoi che faccia la ricarica da 10 euro?", "Vuoi che rinnovi l’abbonamento?", "Vuoi che lo disdica?", "Vuoi che disdica l'abbonamento?", "Vuoi che prenda il biglietto delle 9?", "Annullo l'ordine?",
        "Vuoi che saldi la fattura?", "Lo ordino?", "Effettuo il versamento?", "Vuoi che invii il bonifico?", "Vuoi che invii l'ordine?", "Passo al pagamento?", "Vuoi che confermi subito l'ordine?")
for d in NIENTE:
    ver(pagamenti_detti.genere("Sì, procedi.", ["dimmi una cosa"], "Ecco. " + d) == "", f"non e' un pagamento: «{d}»")
for d in PAGO:
    ver(pagamenti_detti.genere("Sì, procedi.", ["dimmi una cosa"], "Ecco. " + d) == pagamenti_detti.PAGA, f"e' un pagamento: «{d}»")
ver(pagamenti_detti.genere("Sì", ["ordina una pizza margherita"], "Che gusto?") == pagamenti_detti.PAGA, "se l'aveva chiesto lui, un sì resta un pagamento")
esci()
