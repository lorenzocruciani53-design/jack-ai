"""«Quante righe ERROR ci sono?», «quanti ordini annullati a Roma?», «quale utente ha avuto più errori?»: le righe le conta il codice (app/conta_righe.py, 26/12/2026). File inventati, niente AI vere, niente rete."""
import random
import re

from casa_finta import BASE, fine, jack, ver

from app import conta_righe as C, medie, somme

LOG = "\n".join(["2026-12-18 08:00:00 INFO utente=bruno azione=salva", "2026-12-18 08:07:00 WARN utente=dario azione=login", "2026-12-18 08:14:00 ERROR utente=carla azione=salva", "2026-12-18 08:21:00 ERROR utente=dario azione=login",
                 "2026-12-18 08:28:00 ERROR utente=dario azione=stampa", "2026-12-18 09:35:00 INFO utente=dario azione=stampa", "2026-12-18 09:42:00 ERROR utente=dario azione=login"]) + "\n"
ORDINI = "ordine,cliente,citta,stato\n1,Rossi,Roma,annullato\n2,Bianchi,Milano,spedito\n3,Rossi,Roma,annullato\n4,Verdi,Roma,spedito\n5,Bianchi,Napoli,annullato\n6,Rossi,Milano,in attesa\n"
SPESE = "data;voce;posto;importo\n03/11/2026;benzina;Roma;40,00\n05/11/2026;pranzo;Roma;12,50\n09/11/2026;benzina;Milano;55,00\n09/11/2026;benzina;Roma;30,00\n12/12/2026;pranzo;Milano;14,00\n"


def conti(testo, nome, chiesto):
    return medie.tutti(testo, testo.encode(), nome, chiesto)[0]


for testo, nome, chiesto, attesi in [
    (LOG, "server.log", "quante righe ERROR ci sono in server.log?", ["«ERROR»: 4"]), (LOG, "server.log", "in server.log quanti errori ha avuto l'utente dario?", ["«ERROR» e «dario» insieme: 3"]),
    (LOG, "server.log", "quale utente ha avuto più errori?", ["dario = 3; carla = 1"]), (LOG, "server.log", "quanti errori ha avuto l'utente anna?", ["«anna»: 0"]), (LOG, "server.log", "how many errors did dario have?", ["insieme: 3"]),
    (ORDINI, "ordini.csv", "quanti ordini annullati ci sono?", ["annullato = 3"]), (ORDINI, "ordini.csv", "quanti ordini annullati a Roma?", ["insieme: 2"]), (ORDINI, "ordini.csv", "quale cliente ha più ordini annullati?", ["Rossi = 2; Bianchi = 1"]),
    (ORDINI, "ordini.csv", "quanti ordini in attesa ci sono?", ["«in attesa»: 1"]), (ORDINI, "ordini.csv", "quanti clienti di Roma ci sono?", ["«cliente» diversi: 2"]), (ORDINI, "ordini.csv", "quanti ordini annullati a Milano?", ["insieme: 0"]),
    (SPESE, "spese.csv", "quanto ho speso di benzina a Roma?", ["benzina", "70,00"]), (SPESE, "spese.csv", "in che giorno ho speso di più?", ["09/11/2026 = 85,00"]), ("nome;gruppo\nAnna;Blu\nMarco;Rossi\nLia;Blu\nUgo;Verdi\nPia;Blu\n", "soci.csv", "quanti sono nel gruppo blu?", ["righe: 5", "Blu = 3"]),
    ("Mario Rossi\nAnna Neri\nLuca Bo\nSara Rossi\n", "lista.txt", "quanti Rossi ci sono in lista.txt?", ["«Rossi»: 2"]),
]:
    n = conti(testo, nome, chiesto)
    ver(all(a in n for a in attesi), f"{nome}: «{chiesto}»", n[-900:])
for testo, nome, chiesto in [(LOG, "server.log", "quanti errori dopo le 9?"), (LOG, "server.log", "quanti errori non di dario?"), (LOG, "server.log", "che cosa c'è in server.log?"), (LOG, "server.log", "quanti utenti diversi ci sono?"),
                             ("Gentile cliente,\nle scrivo per la fattura.\nQuanto manca?\nSaluti\nAnna\n", "lettera.txt", "quanti giorni ho per pagare?")]:
    ver(not C.nota(testo, b"", nome, chiesto), f"nel dubbio non conta niente: «{chiesto}»", C.nota(testo, b"", nome, chiesto))
ver("gruppo = 1" not in conti("nome;gruppo\nAnna;Blu\nMarco;Rossi\nLia;Blu\n", "soci.csv", "quanti soci ha ogni gruppo?"), "i nomi delle colonne non si contano come una riga")
ver(somme.testata([["Mario", "Rossi"], ["Anna", "Neri"], ["Luca", "Bo"]]) == -1, "un elenco di persone senza intestazione: la prima riga e' una persona")
rnd, giuste, sbagliate = random.Random(3), 0, []
for _ in range(60):   # il numero vero, contato in un altro modo
    righe = [(rnd.choice(["Rossi", "Verdi", "Serra"]), rnd.choice(["Roma", "Reggio Emilia", "Napoli"]), rnd.choice(["annullato", "spedito", "pagato"]), rnd.choice([1.5, 20.0, 7.25])) for _ in range(rnd.randint(5, 40))]
    t = "cliente;citta;stato;importo\n" + "\n".join(f"{a};{b};{c};{d:.2f}".replace(".", ",") for a, b, c, d in righe) + "\n"
    citta, stato = rnd.choice(["Roma", "Reggio Emilia", "Napoli"]), rnd.choice(["annullato", "spedito", "pagato"])
    vere = [d for a, b, c, d in righe if b == citta and c == stato]
    n = conti(t, "ordini.csv", f"quanti ordini {stato[:-1]}i a {citta}, e per quanto?")
    m = re.search(r"solo le righe con [^:]+: (\d+)(?:; «importo» = ([\d.,]+))?", n)
    ok = bool(m) and int(m[1]) == len(vere) and (not vere or abs(float(m[2].replace(".", "").replace(",", ".")) - sum(vere)) < 0.005)
    giuste += ok
    if not ok and {citta, stato} <= {x for r in righe for x in r[:3]}:
        sbagliate.append((citta, stato, len(vere), sum(vere), n[:500]))
ver(not sbagliate and giuste > 40, f"tabelle inventate: {giuste} conti giusti, nessuno sbagliato", sbagliate[:2])

# ---- in Jack Code: letto il file, il conto e' gia' li'
qui = BASE / "registri"
qui.mkdir()
(qui / "server.log").write_text(LOG, encoding="utf-8")
(qui / "vendite.csv").write_text("data,prodotto,quantita,prezzo\n2026-11-01,penne,3,1.20\n2026-11-02,zaini,2,24.90\n2026-11-02,penne,5,1.20\n", encoding="utf-8")


def visto(testo, file):
    volte = jack(testo, [("leggi_file", {"percorso": file})], "Ecco.", cartella=str(qui))[1]
    return next((str(m["content"]) for m in volte[-1] if m.get("role") == "tool"), "")


v = visto("in server.log quanti errori (ERROR) ha avuto l'utente dario?", "server.log")
ver("insieme: 3" in v and "1| 2026-12-18" in v, "Jack Code: sotto al registro c'e' il conto giusto", v[-600:])
v = visto("qual è l'incasso totale (quantità per prezzo) in vendite.csv?", "vendite.csv")
ver("59,40" in v, "Jack Code: sotto alla tabella c'e' il totale", v[-900:])
v = visto("che cosa c'è in server.log?", "server.log")
ver("CONTATE" not in v and "GIA' FATTI" not in v, "se non chiede quanti, il file e' com'e'", v[-300:])
ver(not C.del_codice("a.log (900 righe; i numeri a sinistra NON fanno parte del file), righe 1-300:\n    1| ERROR", "a.log", "quanti ERROR ci sono?"), "un pezzo solo del file: niente conti")
fine()
