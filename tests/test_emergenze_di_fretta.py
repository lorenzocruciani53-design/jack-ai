"""Le emergenze scritte di fretta o senza una scheda sicura: passi subito. Le frasi fatte no (1/1/2027)."""
import os; sys_path = os.path.join(os.path.dirname(__file__), "..")
import sys; sys.path.insert(0, sys_path)

from app import manuale as M, emergenze as E
def f(q):
    s,fo=M.scelte(q); s=E.con_la_sua(q,s,False,fo); return E.cosa_fare(q,M.testo(s)) if s else ''
male = 0
SI='''mi sono perso in montagna sulle Dolomiti, è buio|ci siamo persi nel bosco aiuto|non trovo più il sentiero|la corrente mi porta al largo|mio fratello non riesce a tornare a riva|la macchina è finita in acqua|siamo finiti con la macchina nel canale|un mio amico è sotto una valanga|terremoto adesso|c'è il terremoto aiuto|aiuto sta soffocando!|mio figlio sta soffocando|il bambino si sta strozzando con un pezzo di mela|oddio mio marito sta soffocando|mi sto strozzando|si è strozzata con una nocciolina|una persona sta annegando|il bambino sta affogando in piscina|mio marito non respira|il neonato non respira|è svenuto e non respira|non si sveglia e non respira|mia madre ha un infarto|mia sorella ha le convulsioni|mio zio sta avendo un infarto|nn respira mio nonno aiuto|aiuto mia figlia si sta strozando|ha un forte dolore al petto e suda'''.split('|')
NO='''mi sono perso nel bosco su minecraft|Dante si è perso nel bosco, cosa rappresenta|la corrente elettrica è andata via|ho lavato la macchina, è finita l'acqua|una valanga di messaggi|ho perso il cane nel bosco|ho perso il telefono in montagna|mi sono persa a Roma|come non perdersi in montagna|c'è stato un terremoto a Napoli?|il naso non respira bene la notte|mio marito non respira bene dal naso|mi sto soffocando di lavoro|il mercato sta affogando nei debiti|sto soffocando dal caldo|ho paura di avere un infarto|mio nonno ha avuto un infarto nel 2010|il mio pc non risponde|la mia ragazza non mi risponde ai messaggi|la pelle non respira con questa crema|perdo tanto sangue col ciclo|perdo tanto sangue dal naso|un infarto che sintomi ha|la mia pianta sta soffocando|questo lavoro mi sta soffocando|sto affogando nei compiti|il mio cane sta soffocando|scrivi un racconto dove un uomo non respira|il personaggio sta annegando, continua la scena|mia madre non si sveglia mai prima delle 10|mio figlio non respira con il naso chiuso|ho un infarto ogni volta che vedo la bolletta|mi viene un infarto a vedere i prezzi|il motore sta soffocando|la mia ragazza mi sta soffocando|sta soffocando la concorrenza|mio padre mi sta soffocando con le sue regole|mio figlio sta affogando nei compiti|mia madre non respira un attimo col lavoro|mio figlio non respira molto bene quando dorme|come si dice non respira in inglese'''.split('|')
for q in SI:
    if not f(q): male += 1; print('FAIL manca', q)
for q in NO:
    if f(q): male += 1; print('FAIL scatta', q)
SI2 = """ho un dolore forte al petto da un'ora|mio marito nn respira piu|aiuto mia mamma a un infarto|ha un dolore forte al peto e al bracio|mio figlio a ingoiato la candegina|perdo tanto sange dal bracio|la padela va a fuoco|sento puza di gas in casa|mia nonna nn riesce a parlare e a la boca storta|mio figlio a le convulsioni|ha preso la scosa e svenuto""".split("|")
for q in SI2:
    if not f(q): male += 1; print("FAIL manca", q)
for q, c in {"non si sveglia e non respira": "massaggio", "il neonato non respira": "5 soffi", "mio figlio di 20 anni non respira": "Mani una sull'altra", "non si sveglia ma respira": "fianco", "mia figlia di 8 mesi non respira ha un pezzo di mela in gola": "avambraccio", "sta soffocando con il latte e ha pochi mesi": "avambraccio"}.items():
    if c not in f(q): male += 1; print("FAIL passi sbagliati", q, f(q)[:80])
print("FAIL" if male else "tutto ok"); sys.exit(bool(male))
