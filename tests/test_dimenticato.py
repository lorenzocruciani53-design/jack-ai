"""Quello che lui aveva detto e nel testo non c'e' (app/dimenticato.py). Senza AI."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_SFONDO="", AMMINISTRATORI="")
os.environ.setdefault("SECRET_KEY", "t")
import pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import dimenticato as D

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


VENDO = "vendo macchina da cucire di mia nonna, a pedale, col mobiletto in legno. la cinghia è da cambiare. 90 euro, si ritira a Chieri che pesa un botto."
A = "Vendo macchina da cucire a pedale con mobiletto in legno. La cinghia è da cambiare. Si ritira a Chieri: pesa molto."
R = f"```testo\n{A}\n```"
chk("manca il prezzo", D.manca(VENDO, A) == ["90 euro"], D.manca(VENDO, A))
chk("la richiesta porta il testo e quello che manca", "«90 euro»" in D.richiesta(VENDO, R)[1]["content"] and A in D.richiesta(VENDO, R)[1]["content"])
B = A + " Prezzo: 90 euro."
chk("il testo completato passa, dentro al suo riquadro", D.scegli(VENDO, R, B) == f"```testo\n{B}\n```", D.scegli(VENDO, R, B))
chk("anche se torna dentro a un riquadro", D.scegli(VENDO, R, f"```testo\n{B}\n```") == f"```testo\n{B}\n```")
chk("c'e' tutto: niente da chiedere", D.richiesta(VENDO, f"```testo\n{B}\n```") == [] and D.manca(VENDO, A + " Novanta euro.") == [], D.manca(VENDO, A + " Novanta euro."))
for nome, detto in (("«0»", "0"), ("niente", ""), ("un altro testo", "Bellissima macchina d'epoca perfetta per collezionisti e appassionati, 90 euro, spedizione inclusa ovunque."), ("un numero in piu'", B + " Tel. 333 1234567."),
                    ("ancora senza prezzo", A + " Affare."), ("una spiegazione lunga", B + " " + "Ho aggiunto il prezzo perché serve a chi compra. " * 6), ("mezzo testo", "Vendo macchina da cucire, 90 euro.")):
    chk(f"non passa: {nome}", D.scegli(VENDO, R, detto) == R, D.scegli(VENDO, R, detto))
PROF = "mail alla prof Lodi, il capitolo 2 della tesi che dovevo mandarle il 28 dicembre non è pronto, voglio scusarmi. glielo mando entro il 5 gennaio"
chk("mancano le scuse", D.manca(PROF, "Gentile professoressa Lodi, il capitolo 2 che dovevo inviarle il 28 dicembre non è pronto: glielo mando entro il 5 gennaio.") == ["le scuse"])
chk("le scuse ci sono", D.manca(PROF, "Gentile professoressa Lodi, mi dispiace: il capitolo 2, atteso il 28 dicembre, arriva entro il 5 gennaio.") == [])
chk("manca il paese", D.manca("mi candido x fare la receptionist in un hotel a Riccione, hotel Conchiglia, ho fatto 2 stagioni", "Mi candido all'hotel Conchiglia: ho fatto due stagioni.") == ["Riccione"])
for nome, q, t in (("quante frasi e quante versioni", "scrivi un messaggio ai vicini in 3 frasi, massimo 50 parole, dammi 2 versioni: domani lavori", "Domani ci saranno dei lavori: scusate il disturbo."),
                   ("quello che non si deve dire", "messaggio alla vicina che ha annaffiato le piante, senza dire che il basilico di Genova da 12 euro è morto", "Grazie di cuore per le piante!"),
                   ("la recensione di un altro", "rispondi a questa recensione: 'Camera pulita ma alle 6 di mattina il camion di Napoli sotto la finestra' 3 stelle. ho un albergo", "Grazie della segnalazione, ci dispiace per il rumore."),
                   ("l'ora scritta in un altro modo", "invito alla cena di classe, 3 febbraio alle 20.30 in pizzeria", "Cena di classe il 3 febbraio alle 20:30 in pizzeria."),
                   ("«118mila»", "vendo la mia panda del 2014, 118mila km, 4.300 trattabili", "Vendo Panda del 2014, 118.000 km, 4300 euro trattabili."),
                   ("una cosa falsa", "lettera di referenze che dice che ho lavorato 5 anni da lui, in realtà erano 8 mesi", "Ha lavorato con noi con serietà e puntualità."),
                   ("il giorno col mese a numeri", "disdetta della palestra dal 12 marzo 2027, grazie davvero", "Disdico l'abbonamento dal 12/03/2027.")):
    chk(f"non conta: {nome}", D.manca(q, t) == [], D.manca(q, t))
LEGGE = "scrivi al sito Scarpamia che voglio restituire le scarpe, consegnate 20 giorni fa e per legge ho 30 giorni di ripensamento. ordine 7718. Ilaria Corti"
chk("una legge che crede lui non si rimette", D.manca(LEGGE, "Gentile Scarpamia, recedo dall'ordine 7718, consegnato 20 giorni fa. Ilaria Corti") == [], D.manca(LEGGE, "Gentile Scarpamia, recedo dall'ordine 7718, consegnato 20 giorni fa. Ilaria Corti"))
CASA = "scrivi al padrone di casa che lascio l'appartamento, ho un 4+4 e basta avvisare un mese prima quindi me ne vado il 29 gennaio. Andrea Conti"
chk("nemmeno il preavviso", D.manca(CASA, "Lascio la casa con 6 mesi di preavviso, vorrei andare via il 29 gennaio. Andrea Conti") == [], D.manca(CASA, "Lascio la casa con 6 mesi di preavviso, vorrei andare via il 29 gennaio. Andrea Conti"))
chk("ma il giorno sì", D.manca(CASA, "Lascio la casa. Andrea Conti") == ["29 gennaio"], D.manca(CASA, "Lascio la casa. Andrea Conti"))
chk("il portafoglio trovato: soldi e nome non si dicono", D.manca("ho trovato un portafoglio al parco, voglio mettere un post: dentro ci sono 70 euro e una tessera a nome Bianchi", "Ho trovato un portafoglio al parco: ditemi com'è fatto.") == [])
chk("«non ho scuse» non chiede di scusarsi", D.manca("mail alla prof, il capitolo non è pronto, non ho scuse sono rimasto indietro e basta", "Gentile prof, il capitolo non è pronto: sono rimasto indietro.") == [])
chk("un numero che c'era non si cambia", D.scegli(VENDO, "```testo\n" + A + " Pesa 30 chili.\n```", A + " Prezzo: 90 euro.") == "```testo\n" + A + " Pesa 30 chili.\n```")
chk("un consiglio non è un testo da mandare", D.richiesta(VENDO, "Dipende da dove lo metti.\n\n- **Scegli** il gruppo di Chieri.") == [])
prima = time.process_time()
for t in ("9 " * 750, "'" * 1500, "a'b " * 370, "Anna " * 300, "«" * 1400, "12.30 " * 250, "senza " * 250):
    D.manca(t, t * 3); D.manca(t, "x"); D.scegli(t, f"```testo\n{t}\n```", t + " 7")
chk("i testi lunghi non rallentano", time.process_time() - prima < 3, time.process_time() - prima)
print("\ntutto ok" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
