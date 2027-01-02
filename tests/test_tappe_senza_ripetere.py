"""Lo stesso lavoro raccontato da due tappe resta una volta sola (tappe.senza_ripetere), 2/1/2027. Nomi inventati."""
import time

from casa_finta import fine, ver

from app import tappe as T

F = T.FATTA


def dice(*righe):
    return T.racconto([{"stato": F if r[0] == "+" else T.NO, "riga": r[1:], "fai": "x"} for r in righe])


PRIMA = "-Ho confrontato i tre preventivi e ho creato il foglio: guarnizioni e faro da Officina Lume, cavo della frizione e cavalletto da Garage Olmi, sella da Ricambi Pini. Spedizioni 9,90 + 12 + 7,50 = 29,40 euro, in tutto 263,14 euro.\n\nAttenzione: «263,14» non l'ho trovato scritto da nessuna parte."
CHIEDE = "+Ho letto i preventivi di Officina Lume, Garage Olmi e Ricambi Pini. Per scriverla nel foglio devi dirmi tu il nome del file Excel (per esempio «pezzi moto - chi compra cosa.xlsx»).\n\nGuarnizioni e faro da Officina Lume, cavo frizione e cavalletto da Garage Olmi, sella da Ricambi Pini; spedizioni 9,90 + 12 + 7,50 = 29,40 euro, totale 263,14 euro."
DOPO = "+Ho scritto il foglio «pezzi moto - chi compra cosa.xlsx» nei Documenti: guarnizioni e faro davanti da Officina Lume, cavo della frizione e cavalletto da Garage Olmi, sella da Ricambi Pini. Le spedizioni sono 9,90 + 12 + 7,50 = 29,40 euro, in tutto 247,90 euro."
d = dice(PRIMA, CHIEDE, DOPO)
ver(d == "✓ " + DOPO[1:], "resta solo l'ultima volta", d)
d = dice(CHIEDE, DOPO.replace("+", "-", 1))
ver("devi dirmi" in d and "✗" in d, "se quella dopo non è riuscita restano tutte e due", d)
A, B = "+Ho scritto nel foglio «bollette» la riga di gennaio con 45,20 euro e ho aggiornato il totale", "+Ho scritto nel foglio «bollette» la riga di febbraio con 33,10 euro e ho aggiornato il totale"
ver(dice(A, B).count("✓") == 2, "due righe diverse restano due", dice(A, B))
A, B = "+Ho spostato 14 fatture in «Fatture 2026»", "+Ho mandato a Ines il riassunto delle fatture"
ver(dice(A, B) == "✓ " + A[1:] + "\n✓ " + B[1:], "due lavori diversi", dice(A, B))
A = "+Ho creato il foglio coi turni settimanali di Ugo, Ada, Renzo e Fulvio nei Documenti.\n\n[turni.xlsx](/media/a.xlsx)"
B = "+Ho creato il foglio coi turni settimanali di Ugo, Ada, Renzo e Fulvio nei Documenti, e l'ho anche colorato."
ver("[turni.xlsx](/media/a.xlsx)" in dice(A, B) and dice(A, B).count("coi turni settimanali di Ugo") == 1, "il file da scaricare resta", dice(A, B))
A, B = "-Non sono riuscito ad aprire il sito delle bollette perché chiede la password di Fulvio", "+Ho fatto il foglio con le spese di dicembre"
ver(dice(A, B).startswith("✗ Non sono riuscito"), "quello che non è riuscito si dice", dice(A, B))
ver(dice("+Fatto.") == "✓ Fatto." and T.racconto([]) == "", "una sola, o nessuna")
ver(dice("+" + PRIMA[1:], "+" + PRIMA[1:]).count("Ho confrontato") == 1, "la stessa frase due volte")
for a_, b_ in (("+Ho scritto la lettera di invito al matrimonio per Marta, in Word, e l'ho salvata nella cartella Inviti sul Desktop.", "+Ho scritto la lettera di invito al matrimonio per Luca, in Word, e l'ho salvata nella cartella Inviti sul Desktop."),
               ("-Non ho mandato la mail a Marta con il preventivo in allegato: il programma di posta era chiuso.", "+Ho mandato la mail a Luca con il preventivo in allegato dal programma di posta."),
               ("-Non ho spostato le foto del mare nella cartella Vacanze: la cartella delle foto non c'è sul computer.", "+Ho spostato le foto della montagna nella cartella Vacanze sul computer."),
               ("+Ho rinominato tutte le foto della cartella Mare con la data di scatto davanti al nome.", "+Ho rinominato tutte le foto della cartella Montagna con la data di scatto davanti al nome."),
               ("+Ho aggiunto la riga di gennaio nel foglio Spese della casa con 45,20 euro di luce.", "+Ho aggiunto la riga di febbraio nel foglio Spese della casa con 45,20 euro di luce.")):
    d = dice(a_, b_)
    ver(a_[1:] in d and b_[1:] in d, f"due cose diverse: {a_[1:60]}", d)

t0 = time.time()
for p in ("parola ", "1,0 ", "a", "\n\n", "devi dirmi "):
    dice("+" + p * 60_000, "+" + p * 60_000, "-" + p * 60_000)
ver(time.time() - t0 < 6, "testi enormi", time.time() - t0)

# ---- il secondo che ha riletto, 2/1/2027: un altro formato, un altro gesto, un nome scritto minuscolo, un avviso che l'altra non dice
for a_, b_ in (("+Ho salvato il riepilogo delle spese di dicembre in Excel nella cartella Conti dei Documenti.", "+Ho salvato il riepilogo delle spese di dicembre in PDF nella cartella Conti dei Documenti."),
               ("+Ho creato il cartello della festa di quartiere in Word nella cartella Festa sul Desktop.", "+Ho stampato in due copie il cartello della festa di quartiere in Word nella cartella Festa sul Desktop."),
               ("+Ho creato il foglio Excel con le spese di dicembre nella cartella Conti dei Documenti.", "+Ho mandato a Ines per mail il foglio Excel con le spese di dicembre nella cartella Conti dei Documenti."),
               ("+Ho messo le fatture del 2025 della ditta Verdolini nella cartella Archivio dei Documenti.", "+Ho cancellato le fatture del 2025 della ditta Verdolini che erano nella cartella Archivio dei Documenti."),
               ("+Ho fatto il foglio con le ricevute del dentista, della farmacia e dell'ottico nei Documenti. Attenzione: quella dell'ottico non ha la data.", "+Ho fatto il foglio con le ricevute del dentista, della farmacia e dell'ottico nei Documenti e l'ho messo in ordine."),
               ("+Ho rinominato le foto del compleanno di ada nella cartella foto del desktop con la data.", "+Ho rinominato le foto del compleanno di ugo nella cartella foto del desktop con la data.")):
    d = dice(a_, b_)
    ver(a_[1:] in d and b_[1:] in d, f"restano tutte e due: {a_[1:60]}", d)

fine()
