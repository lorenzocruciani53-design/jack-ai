"""La pubblicità fra le carte di un reclamo, e chi ha riscritto «le ho ritrovate io» (app/mail_da_pesare.py): 2/1/2027. Nomi inventati."""
import time

from casa_finta import fine, ver

from app import mail_da_pesare as M

mail = lambda da, a, data, oggetto, corpo: f"MAIL SALVATA\nDa: {da} <x@posta.test>\nA: {a} <y@posta.test>\nData: {data}\nOggetto: {oggetto}\n\n{corpo}\n\nNon ha allegati."  # noqa: E731
OFFERTE = mail("Mobilificio Il Tasso", "Nora Bassi", "01/12/2026, 07:00", "Offerte di Natale", "Gentile cliente,\n\nfino al 24 dicembre tutti i divani al 30 per cento in meno!\n\nMobilificio Il Tasso")
CONSEGNA = mail("Mobilificio Il Tasso", "Nora Bassi", "29/10/2026, 16:40", "Consegna cucina", "Gentile signora Bassi,\n\nci dispiace ma domani non riusciamo a consegnare la cucina.")
CHIAVI = mail("Silvia Moro", "Piscina", "16/12/2026, 08:05", "chiavi", "Buongiorno, non trovo più le chiavi di casa, ieri sono stata da voi. Mi fate sapere?")
TROVATE = mail("Silvia Moro", "Piscina", "17/12/2026, 12:30", "Re: chiavi", "Scusate il disturbo, le chiavi le ho ritrovate io, erano nella tasca del cappotto. Grazie lo stesso!")
STORIA = "L'associazione mi ha chiesto la storia dei fatti in fila, dal primo all'ultimo: una tabella, una riga per ogni fatto"

n = M.nota({}, STORIA, {"D/offerte.eml": OFFERTE, "D/consegna.eml": CONSEGNA, "D/appunti.txt": "Cucina\nMancano le ante"})
ver("«offerte.eml»: e' pubblicita'" in n and "consegna" not in n, "la pubblicità non è un fatto", n)
ver(not M.nota({}, "Fammi la storia delle offerte che mi hanno mandato", {"D/offerte.eml": OFFERTE, "D/consegna.eml": CONSEGNA}), "se chiede delle offerte niente")
ver(not M.nota({}, "Quante mail ho ricevuto dal mobilificio?", {"D/offerte.eml": OFFERTE, "D/consegna.eml": CONSEGNA}), "se non racconta dei fatti niente")
ver(not M.nota({}, STORIA, {"D/offerte.eml": OFFERTE}), "se c'è solo quella, è quella che vuole")
for che, t in (("lo sconto promesso a lei", mail("Il Tasso", "Nora Bassi", "20/12/2026, 10:00", "Sconto", "Gentile signora Bassi, per scusarci le facciamo uno sconto di 200 euro.")),
               ("lo sconto sul suo ordine", mail("Il Tasso", "Nora Bassi", "20/12/2026, 10:00", "Sconto", "Gentile cliente, sul suo ordine n. 88 le riconosciamo lo sconto del 10 % in meno.")),
               ("una risposta", mail("Il Tasso", "Nora Bassi", "20/12/2026, 10:00", "Re: Offerta", "Gentile cliente, l'offerta è ancora valida, tutti i prodotti sono scontati.")),
               ("l'offerta per il lavoro", mail("Edil Ponte", "Nora Bassi", "20/12/2026, 10:00", "Offerta per il tetto", "Buongiorno, in allegato l'offerta per il tetto."))):
    ver(M.pubblicita({"a.eml": t, "b.eml": CONSEGNA}) == [], f"non è pubblicità: {che}", M.pubblicita({"a.eml": t}))
s = {}
n = M.nota(s, "Scrivi nel foglio di chi sono gli oggetti trovati", {"D/chiavi.eml": CHIAVI, "D/Re chiavi.eml": TROVATE, "D/foglio.xlsx": "[Foglio: Trovati]\nNumero | Che cosa"})
ver("Silvia Moro ha riscritto dopo, in «Re chiavi.eml»" in n and "«chiavi.eml» non vale piu'" in n, "chi ha ritrovato le chiavi non va avvisato", n)
ver(not M.nota(s, "x", {"D/chiavi.eml": CHIAVI, "D/Re chiavi.eml": TROVATE}), "detto una volta basta")
ver(M.ci_ripensa({"a.eml": CHIAVI, "b.eml": mail("Silvia Moro", "Piscina", "17/12/2026, 12:30", "Re: chiavi", "Le avete trovate? Hanno una tartaruga.")}) == [], "se chiede ancora, vale ancora")
ver(M.ci_ripensa({"a.eml": CHIAVI, "b.eml": TROVATE.replace("Silvia Moro", "Ivo Tozzi")}) == [], "l'ha ritrovate un altro: la sua resta")
ver(M.ci_ripensa({"a.eml": TROVATE.replace("17/12", "10/12"), "b.eml": CHIAVI}) == [], "quella di prima non cancella quella dopo")
ver(M.ci_ripensa({"a.eml": CHIAVI, "b.eml": TROVATE.replace("Re: chiavi", "occhiali")}) == [], "un'altra cosa persa è un'altra cosa")
t0 = time.time()
for storto in (None, 3, "", "MAIL SALVATA\n" + "Da: a\n" * 50000, "MAIL SALVATA\nDa: a\nA: b\nData: 99/99/2026, 99:99\nOggetto: x\n\n" + "offerta sconto " * 30000, "MAIL SALVATA\nDa: a\nA: " + "b " * 50000 + "\n\n" + "a" * 90000):
    M.nota({}, STORIA, {"a": storto, "b": storto})
ver(time.time() - t0 < 3, "testi storti e lunghissimi", round(time.time() - t0, 2))
fine()
