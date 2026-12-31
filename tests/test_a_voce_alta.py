"""Fra i passaggi si vede quello che Jack dice all'utente, non quello che l'AI dice a se stessa. E la risposta nella lingua di chi scrive, coi giorni giusti (31/12/2026)."""
import datetime
import os
import re
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R))
for riga in (R / ".env").read_text(encoding="utf-8").splitlines() if (R / ".env").exists() else []:
    if m := re.match(r"\s*([A-Z0-9_]+)\s*=", riga):
        os.environ[m[1]] = ""
from app import a_voce_alta as a, fatto_lingue, giorno_giusto as g, voce_veloce  # noqa: E402

male = 0


def ver(vero, cosa, extra=""):
    global male
    male += not vero
    print("OK  " if vero else "FAIL", cosa, "" if vero else str(extra)[:300])


IT = "a che ora apre la biblioteca domani?"
for t in ("The user wants the opening hours, so I should search.", "Devo usare ricerca_web per trovare gli orari.", "I need to check the page first.", "Secondo le istruzioni devo cercare prima di rispondere.",
          "L'utente chiede gli orari.", "Hmm, the first result is not useful at all.", "Chiamo leggi_pagina_web con questo indirizzo.", "Lo strumento non ha dato risultati.",
          # di AI vere, dalle prove di Jack Code
          "Non diciamo niente all'utente finché non abbiamo fatto.", "Ora le organizzo per rispondere all'utente.", "Ragiono su cosa non va: il click sul link \"Cerca in tutta la provincia di Pescara\" non ha prodotto effetti (SENZA EFFETTO).",
          "L'obiettivo è completato: ho letto tutta la pagina principale di Cinelandia.it", "Il controllo ha ragione: nella pagina aperta del browser di Jack ho solo raggiunto la sezione biglietti", "Non insistere lì: cerco lo stesso contenuto su un altro canale",
          "Guardo ora la pagina di Verdolini Energia che hai davanti e che è ancora aperta nella mano 1.", "L'errore non significa che manca: `pc_leggi_schermo` con `cerca` trova solo le scritte… Devi leggere tutto i…",
          "L'utente dice che non ha lo SPID sul computer.", "Dobbiamo scorrere i film della mano 1 per il 31 dicembre", "Jack ha usato il browser su mymovies.it",
          "30 dicembre 2026\". So the weekend is Saturday and we should check the dates of it."):
    ver(a.pulito(t, IT) == "", f"non si vede: {t}", a.pulito(t, IT))
for t in ("Apro la pagina degli orari.", "Ho trovato il sito ufficiale, guardo se domani è festa.", "Leggo il file spese_casa.xlsx.", "Controllo anche il secondo negozio, così confrontiamo i prezzi.", "Cerco «The Dark Knight» nei cinema di Pisa.",
          "Adesso apro il sito nuvolaverdolini.it per inserire la chiave nelle variabili del server, chiamata MODELLI_API_KEY.", "Apro package.json per vedere quali librerie usa il progetto.", "Leggo il file dati.json e ne faccio una tabella.",
          "Correggo la query che legge gli ordini dal database.", "Aggiungo il parametro della data alla funzione che calcola il totale.", "Rinomino user_id in cliente_id dentro app.py.", "Imposto la variabile DATABASE_URL sul server.",
          "Il test test_ordini_vuoti non passa: guardo perché.", "Ho trovato l'errore: nella riga 40 manca il controllo su total_price.", "Quando l'utente preme «Salva» faccio comparire il messaggio.", "Aggiungo lo strumento gomma alla lavagna.",
          "Cerco The Space Cinema Bologna", "Apro The Space Cinema Bologna", "Imposto check-out 14 marzo 2027", "Secondo le istruzioni del README installo prima le librerie.", "Cerco sul web «Mimmo Rotella. On the road to the city»"):
    ver(a.pulito(t, IT) == t, f"si vede: {t}", a.pulito(t, IT))
ver(a.pulito("The user wants hours. Apro la pagina degli orari.", IT) == "Apro la pagina degli orari.", "resta solo la frase per lui")
ver(a.pulito("Queste sono le mostre aperte a Milano. L'utente vuole gli orari. Clicco sul link numero 28. Meglio vuoto se non so.", IT) == "Queste sono le mostre aperte a Milano.", "prima del pensiero resta, dopo no")
MOSTRE = ("Queste sono le mostre aperte a Milano. **Ultimo weekend (molte chiudono dopo).** *Palazzo Reale* - **Dalí e la Moda** – oltre 200 opere. Biglietti: Open 17 €, intero 15 €, ridotto 10-13 €. "
          "«Matisse» è al MUDEC. 10:00-19:30 gli orari di tutte. mediaworld.it non mi fa entrare: vado su idealo.it.")
ver(a.pulito(MOSTRE, IT) == MOSTRE, "una risposta buona resta intera", a.pulito(MOSTRE, IT))
ver(a.pulito(MOSTRE + " L'utente vuole altro.", IT) == MOSTRE, "e anche se poi viene un pensiero", a.pulito(MOSTRE + " L'utente vuole altro.", IT))
DUE = "Boldini a Palazzo Reale. Chiude il 10 gennaio. Fabro al MUDEC. Chiude il 10 gennaio."
ver(a.pulito(DUE, IT) == DUE, "due mostre con la stessa data la tengono tutte e due", a.pulito(DUE, IT))
ver(a.pulito("Il quaderno dice: se manca, cerca.", IT) == a.pulito("Vado a leggere la pagina davanti all'utente.", IT) == "", "gli appunti interni no")
ver(a.pulito("Devo decidere cosa fare. Leggo la pagina. Leggo la pagina per vedere i campi. Lascio vuoto.", IT) == "Leggo la pagina.", "dopo un pensiero, una frase sola")
ver(a.pulito("mediaworld.it non mi fa entrare: vado su idealo.it. mediaworld.it non mi fa entrare: vado su idealo.it.", IT).count("idealo") == 1, "la stessa frase una volta sola")
ver(a.pulito("Opening the official page to check the hours.", "what time does the library open tomorrow?") != "", "a chi scrive in inglese l'inglese va bene")
ver(a.pulito(None) == a.pulito("") == a.pulito(7) == "", "niente non rompe niente")

for t, l in (("que tiempo hara en Roma esta semana?", "es"), ("horario de los Museos Vaticanos esta semana?", "es"), ("onde comer em Roma?", "pt"), ("quanto costa un viaggio in Spagna", ""), ("hotel barato en Pisa", ""), ("che tempo fa a Madrid?", "")):
    ver(voce_veloce._che_lingua_vuole(t, {}, []) == l, f"la lingua di «{t}»", voce_veloce._che_lingua_vuole(t, {}, []))
ver(voce_veloce._che_lingua_vuole("que tiempo hara en Roma esta semana?", {"lingua": "it"}, []) == "", "la lingua scelta nelle impostazioni vince")
ver(fatto_lingue.chiara("") == "", "una domanda vuota")

O = datetime.date(2026, 12, 31)
for t, n in (("31 dic (mer): 8-15. 1 gen (gio): chiuso. 2–3 gen (ven–sab): normale", 3), ("31 dic (gio) e 2–3 gen (sab–dom)", 0), ("Venerdì 1 gennaio simile. Da lunedì 5 torna il sole", 1),
             ("Venerdì 1 gennaio: aperto. Lunedì 8-18, sabato 10 euro, lunedì 4 riapre", 0), ("sabato 5 arriva Marta", 0), ("mer 31 dic", 1), ("Fri 1 Jan (chiuso)", 0)):
    ver(len(g.sbagliati(t, O)) == n, f"{n} giorni sbagliati in «{t}»", g.sbagliati(t, O))
vera, g.cerca_bene.oggi_da_lui = g.cerca_bene.oggi_da_lui, lambda: O
S = {"chiesto": "que tiempo hara en Roma esta semana?", "messages": [{"role": "user", "content": "que tiempo hara en Roma esta semana?"}]}
ver("5 gennaio 2027 è martedì" in g.manca(dict(S), "Oggi giovedì 31 dicembre nuvoloso, venerdì 1 gennaio simile. A partire dal lunedì 5 gennaio tempo più stabile."), "«a partire dal lunedì 5 gennaio» torna indietro")
ver(g.manca(dict(S), "Oggi giovedì 31 dicembre nuvoloso, venerdì 1 gennaio simile. A partire dal lunedì 4 gennaio tempo più stabile.") == "", "col giorno giusto no")
g.cerca_bene.oggi_da_lui = vera
import time  # noqa: E402
t0 = time.process_time()
for t in ("31 dic ( " * 3000, "lunedi 5 " * 3000, "a_b " * 5000, ". " * 5000, "1 gen (" + " " * 9000):
    g.sbagliati(t, O), a.pulito(t, IT)
ver(time.process_time() - t0 < 3, "testi enormi", time.process_time() - t0)
print("TUTTO OK" if not male else f"FAIL {male}")
sys.exit(bool(male))
