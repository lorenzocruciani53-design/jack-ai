"""«Togli il comma 3 dell'articolo 3» toglieva tutto l'articolo 3; «l'articolo 2, 5 euro a testa» diventava 4 euro (1/1/2027)."""
from casa_finta import fine, ver
from app import articoli_in_fila as A

R = " e rinumera gli altri"
for t in ("togli il comma 3 dell'articolo 3 e sistema la numerazione", "togli la parola gratis dall'articolo 5" + R, "cancella la riga 2 dell'articolo 5" + R, "togli l'ultimo paragrafo dell'articolo 4" + R, "togli i rimandi all'articolo 5" + R,
          "togli gli articoli 2-3" + R, "togli l'articolo 2 e l'articolo 4" + R, "togli l'articolo 2, che è doppio, e l'articolo 4, poi rinumera", "togli gli articoli dal 2 al 4" + R, "togli l'articolo 3 senza rinumerare gli altri", "togli l'articolo 3. Non rinumerare niente",
          "togli l'articolo 5 bis" + R, "togli il punto 2 dell'articolo 5" + R, "togli quello che dice l'articolo 5" + R, "nell'articolo 5 va tolta la frase sui cani, poi rinumera", "l'articolo 5 ha una parola da togliere, poi rinumera", "togli la data e sistema la numerazione dell'articolo 5",
          "togli la frase sull'articolo 5" + R, "nell'articolo 5 togli il comma 2" + R, "togli l'articolo 3 e la numerazione lasciala com'è"):
    ver(A.chiesto_via(t) is None, f"non l'articolo intero: {t}", A.chiesto_via(t))
for t, n in (("togli dallo statuto del circolo l'articolo 5" + R, 5), ("mi togli anche l'articolo 4 e rinumeri?", 4), ("Togli via dal regolamento della piscina comunale l'articolo 12" + R, 12), ("l'articolo 5 lo abbiamo deciso di togliere, rinumera quelli dopo", 5),
             ("togli tutto l'articolo 3" + R, 3), ("togli l'articolo 5, così l'articolo 6 diventa 5, e rinumera", 5), ("vorrei togliere l'articolo 5, quello sulla quota, e rimettere in fila i numeri", 5), ("please remove article 4 and renumber the others", 4)):
    ver(A.chiesto_via(t) == ("articolo", n), f"l'articolo intero: {t}", A.chiesto_via(t))


def dopo(riga, n=3, cima="Statuto del circolo"):
    fatto = A.senza([cima, "Articolo 1 - Sede", "a", "Articolo 2 - Soci", "b", "Articolo 3 - Quota", "c", "Articolo 4 - Soldi", "d", "Articolo 5 - Consiglio", riga], "articolo", n)
    return fatto and fatto[0][-1]


for era, adesso in (("Come dice l'articolo 2, 5 euro a testa.", "Come dice l'articolo 2, 5 euro a testa."), ("Vedi l'articolo 4, 5 giorni prima.", "Vedi l'articolo 3, 5 giorni prima."), ("Vale il codice civile, articolo 5.", "Vale il codice civile, articolo 5."),
                    ("Secondo l'articolo 4 del contratto con il Comune.", "Secondo l'articolo 4 del contratto con il Comune."), ("Gli articoli da 2 a 5 valgono sempre.", "Gli articoli da 2 a 4 valgono sempre."), ("Vale l'articolo quarto.", "Vale l'articolo terzo."),
                    ("Vale il quinto articolo.", "Vale il quarto articolo."), ("Valgono l'articolo 5 e, per il resto, la legge.", "Valgono l'articolo 4 e, per il resto, la legge."), ("Secondo l'articolo 5 del presente statuto.", "Secondo l'articolo 4 del presente statuto."),
                    ("Secondo l'articolo 5 dello statuto.", "Secondo l'articolo 4 dello statuto."), ("Secondo l'articolo 5 del regolamento interno.", "Secondo l'articolo 5 del regolamento interno."), ("L'art. 5, comma 2, lett. a), della legge 383 del 2000.", "L'art. 5, comma 2, lett. a), della legge 383 del 2000."),
                    ("Gli articoli 2, 4 e 5 non si toccano.", "Gli articoli 2, 3 e 4 non si toccano."), ("Art. 4 e 5 del codice civile.", "Art. 4 e 5 del codice civile."), ("La legge dice molto, ma vale l'articolo 5.", "La legge dice molto, ma vale l'articolo 4."), ("(art. 5)", "(art. 4)"), ("Vedi artt. 4-5.", "Vedi artt. 3-4.")):
    ver(dopo(era) == adesso, f"{era}", dopo(era))

f = A.senza(["Verbale", "1. Bilancio", "2. Gita a Lucca", "3. Varie", "Punto 1 - Bilancio", "a", "Punto 2 - Gita", "b", "Punto 3 - Varie", "c"], "punto", 2)
ver(f and any("2. Gita a Lucca" in r for r in f[1]), "l'ordine del giorno in cima ha ancora la voce tolta, e si dice", f)
fine()
