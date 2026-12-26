"""«Rimettimi l'ultima che ha ancora tutti e dieci i capitoli»: l'AI ne ha scelta una a cui ne mancava uno, l'ha messa accanto con un altro nome e il testo l'ha riscritto a mano (app/quale_versione.py, 25/12/2026)."""
from casa_finta import CHIESTE, DOC, DOMANDE, F, RISPOSTA, SC, fine, leggi, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

import os
import time

from app import collegamento_pc, quale_versione as V

RICORDI = ("Nel file dei ricordi, che sta nei Documenti dentro Nonno, ho cancellato dei capitoli senza accorgermene e poi ho salvato. Nella cartella Copie ci sono le versioni dei giorni scorsi: rimettimi "
           "l'ultima che ha ancora tutti e dieci i capitoli.")
FATTI = ("La casa sul fiume", "Il mulino", "La scuola", "Il primo lavoro", "Il treno", "La banda", "Il matrimonio", "La bottega", "I nipoti", "L'orto")


def testo(quali, in_piu=""):
    return "I miei ricordi\n\n" + "\n\n".join(f"Capitolo {n} - {FATTI[n - 1]}\n" + f"Quell'anno, {FATTI[n - 1].lower()}: si partiva presto e si tornava tardi. " * 6 for n in quali) + in_piu


def nonno(adesso=(1, 2, 3, 4, 5, 6), copie=None):
    pulita()
    d = DOC / "Nonno"
    (d / "Copie").mkdir(parents=True)
    (d / "ricordi.txt").write_text(testo(adesso), encoding="utf-8")
    for nome, quali in (copie or {"ricordi 12 dicembre": range(1, 10), "ricordi 15 dicembre": range(1, 11), "ricordi 17 dicembre": range(1, 11), "ricordi 20 dicembre": (1, 2, 3, 4, 5, 6, 8, 9, 10), "ricordi 22 dicembre": range(1, 7)}).items():
        (d / "Copie" / f"{nome}.txt").write_text(testo(quali, f"\n\nsalvato: {nome}"), encoding="utf-8")
    DOMANDE.clear(), CHIESTE.clear()
    return d


def contenuto(d, nome="ricordi.txt"):
    return (d / nome).read_text(encoding="utf-8")


GIUSTA = '"file": ["Documenti/Nonno/Copie/ricordi 17 dicembre.txt"], "in": "Documenti/Nonno/ricordi.txt", "sostituisci": true'

# ---- il confronto, sotto all'elenco e sotto ai documenti letti
d = nonno()
s = stato(RICORDI)
leggi(s, azione="elenca", cartella="Documenti/Nonno")
r = leggi(s, azione="elenca", cartella="Documenti/Nonno/Copie")
ver("LI HO GIA' LETTI IO" in r and "«ricordi 17 dicembre.txt»: Capitolo 1-10, c'e' tutto <- L'ULTIMA COMPLETA" in r and "Capitolo 1-6 e 8-10, MANCA 7" in r and GIUSTA in r, "sotto l'elenco delle copie: quale ha tutto, e la chiamata", r)
ver(not s.get("da_fare_lei"), "prende il posto di un file dell'utente: l'app da sola non la fa, lo ricorda quale_versione.manca", s.get("da_fare_lei"))
d = nonno()
s = stato(RICORDI)
r = leggi(s, azione="leggi", cartella="Documenti/Nonno/Copie", file=["ricordi 17 dicembre.txt", "ricordi 20 dicembre.txt", "ricordi 22 dicembre.txt"])
ver("Confronto fatto dall'app fra 4 versioni" in r and "MANCA 7-10" in r and "(il file di adesso)" in r and GIUSTA in r, "letti insieme: il confronto e' in fondo, e il file di adesso l'ha cercato l'app", r[-900:])
r = [leggi(s, azione="leggi", file=[f"Documenti/Nonno/{n}"]) for n in ("ricordi.txt", "Copie/ricordi 15 dicembre.txt")][-1]
ver("fra 5 versioni" in r and "(il file di adesso)" in r and GIUSTA in r, "e letti uno per volta si sommano", r[-1100:])

# ---- un capitolo di due righe che poi e' cresciuto non e' «vuoto» (26/12/2026: «nessuna versione ha tutto», e quella giusta era li')
CORTA, LUNGA = "Che le cose si aggiustano quasi sempre, e che quando non si aggiustano ci si abitua.", "Che le cose si aggiustano quasi sempre. " + "Ho imparato anche a chiedere scusa per primo, che costa poco. " * 6
def libro(quali, ultimo):
    return "RICORDI\n\n" + "\n\n".join(f"Capitolo {n} - {FATTI[n - 1]}\n" + (ultimo if n == 10 else "Eravamo in quaranta in una stanza sola, dalla prima alla quinta.") for n in quali)
d = nonno()
for nome, quali, ultimo in (("Copie/ricordi 12 dicembre", range(1, 11), CORTA), ("Copie/ricordi 15 dicembre", range(1, 11), CORTA), ("Copie/ricordi 17 dicembre", range(1, 11), CORTA), ("Copie/ricordi 20 dicembre", (1, 2, 3, 5, 6, 7, 8, 9, 10), LUNGA),
                            ("Copie/ricordi 22 dicembre", (1, 2, 3, 5, 6, 7, 10), LUNGA), ("ricordi", (1, 2, 3, 5, 7, 10), LUNGA)):
    (d / f"{nome}.txt").write_text(libro(quali, ultimo), encoding="utf-8")
s = stato(RICORDI)
leggi(s, azione="elenca", cartella="Documenti/Nonno")
r = leggi(s, azione="elenca", cartella="Documenti/Nonno/Copie")
ver("«ricordi 17 dicembre.txt»: Capitolo 1-10, c'e' tutto <- L'ULTIMA COMPLETA" in r and GIUSTA in r and "Nessuna versione" not in r, "e' cresciuto dopo: quella del 17 ha tutto", r[-1100:])
(d / "Copie" / "ricordi 22 dicembre.txt").write_text(libro(range(1, 11), "Che"), encoding="utf-8")
s = stato(RICORDI)
leggi(s, azione="elenca", cartella="Documenti/Nonno")
r = leggi(s, azione="elenca", cartella="Documenti/Nonno/Copie")
ver("«ricordi 22 dicembre.txt»: Capitolo 1-10, 10: c'e' il titolo ma il testo quasi no" in r and "«ricordi 17 dicembre.txt»: Capitolo 1-10, c'e' tutto <- L'ULTIMA COMPLETA" in r, "svuotato dopo: quello si'", r[-1100:])

# ---- la versione sbagliata non si mette: senza averle lette, le legge l'app
for a in ({"azione": "copia", "file": ["Documenti/Nonno/Copie/ricordi 20 dicembre.txt"], "in": "Documenti/Nonno"},
          {"azione": "copia", "file": ["ricordi 20 dicembre.txt"], "cartella": "Documenti/Nonno/Copie", "in": "Documenti/Nonno/ricordi.txt", "sostituisci": True},
          {"azione": "copia", "file": ["ricordi 15 dicembre.txt"], "cartella": "Documenti/Nonno/Copie", "in": "Documenti/Nonno", "nomi": ["ricordi.txt"]},
          {"azione": "sposta", "file": ["Documenti/Nonno/Copie/ricordi 22 dicembre.txt"], "in": "Documenti/Nonno/ricordi.txt"}):
    d = nonno()
    s = stato(RICORDI)
    leggi(s, azione="elenca", cartella="Documenti/Nonno")
    r = usa(s, **a)
    ver(r.startswith("NON FATTO") and "L'ultima che ha tutto e' «ricordi 17 dicembre.txt»" in r and GIUSTA in r and contenuto(d) == testo((1, 2, 3, 4, 5, 6)) and len(list(d.iterdir())) == 2 and not DOMANDE, f"sbagliata: {a['file'][0][-24:]}", r)
ver("manca Capitolo 7" in usa(stato(RICORDI), azione="copia", file=["Documenti/Nonno/Copie/ricordi 20 dicembre.txt"], sostituisci=True, **{"in": "Documenti/Nonno/ricordi.txt"}), "e dice che cosa le manca")

# ---- quella giusta va al posto del file, comunque l'AI l'abbia chiesta; si chiede all'utente, e «annulla» la rimette
for a in ({"file": ["Documenti/Nonno/Copie/ricordi 17 dicembre.txt"], "in": "Documenti/Nonno"}, {"file": ["ricordi 17 dicembre.txt"], "cartella": "Documenti/Nonno/Copie", "in": "Documenti/Nonno/ricordi.txt", "sostituisci": True},
          {"file": ["Documenti/Nonno/Copie/ricordi 17 dicembre.txt"], "in": "ricordi.txt", "sostituisci": True}):
    d = nonno()
    s = stato(RICORDI)
    leggi(s, azione="elenca", cartella="Documenti/Nonno")
    r = usa(s, azione="copia", **a)
    ver("salvato: ricordi 17 dicembre" in contenuto(d) and len(list(d.iterdir())) == 2 and (d / "Copie" / "ricordi 17 dicembre.txt").exists() and len(DOMANDE) == 1 and "annulla" in r, f"giusta: {a}", (r, sorted(x.name for x in d.iterdir())))
    ver(V.manca(s, "Fatto.", RICORDI) == "" and "rimesso il contenuto di «ricordi 17 dicembre.txt»" in str(s["ricevute"]), "alla fine non manca niente, e la ricevuta lo dice", s["ricevute"])
ver("al posto di quello che c'è adesso in Documenti/Nonno/ricordi.txt" in str(DOMANDE[0]) and "c'e'" not in str(DOMANDE[0]), "la domanda all'utente dice che cosa prende il posto di che cosa", DOMANDE)
ver("Tornato com'era" in usa(stato("Annulla, rimetti com'era"), azione="annulla") and contenuto(d) == testo((1, 2, 3, 4, 5, 6)), "«annulla» rimette quella di prima", contenuto(d)[-80:])
d = nonno()
RISPOSTA[0] = "L'utente NON vuole."
r = usa(s := stato(RICORDI), azione="copia", file=["Documenti/Nonno/Copie/ricordi 17 dicembre.txt"], sostituisci=True, **{"in": "Documenti/Nonno/ricordi.txt"})
RISPOSTA[0] = ""
ver(contenuto(d) == testo((1, 2, 3, 4, 5, 6)) and "NON vuole" in r, "l'utente dice di no: non si tocca", r)

# ---- il testo riscritto a mano
d = nonno()
s = stato(RICORDI)
leggi(s, azione="elenca", cartella="Documenti/Nonno")
leggi(s, azione="elenca", cartella="Documenti/Nonno/Copie")
no = V.manca(s, "Ho rimesso la versione del 20 dicembre, che ha tutti i capitoli.", RICORDI)
ver(no.startswith("NON E' FINITA") and GIUSTA in no and V.manca(s, "Fatto.", RICORDI) == "", "sta per dire fatto e non e' vero (una volta sola)", no)
r = usa(s, azione="scrivi", file=["Documenti/Nonno/ricordi.txt"], testo="I miei ricordi\n\nCapitolo 1 - La casa sul fiume\n…", sostituisci=True)
ver(r.startswith("NON SCRITTO: il testo non si riscrive a mano") and GIUSTA in r and contenuto(d) == testo((1, 2, 3, 4, 5, 6)), "il testo non si riscrive a mano", r)

# ---- in inglese, coi Word, senza date nei nomi: conta quando sono stati salvati
d = nonno(copie={"ricordi v1": range(1, 11), "ricordi v2": range(1, 11), "ricordi v3": range(1, 10)})
s = stato("I deleted some chapters from ricordi.txt in Documents/Nonno and saved. Please restore the latest version in Copie that still has all ten chapters")
r = leggi(s, azione="elenca", cartella="Documenti/Nonno/Copie")
ver("«ricordi v2.txt»: Capitolo 1-10, c'e' tutto <- L'ULTIMA COMPLETA" in r, "in inglese, con v1 v2 v3", r)
d = nonno(copie={"ricordi": range(1, 11), "ricordi (2)": range(1, 11), "ricordi backup": range(1, 6)})
for i, n in enumerate(("ricordi (2)", "ricordi backup", "ricordi")):
    os.utime(d / "Copie" / f"{n}.txt", (time.time() - 90000 * (9 - i),) * 2)
s = stato(RICORDI)
r = leggi(s, azione="leggi", cartella="Documenti/Nonno/Copie")
ver("dalla piu' vecchia" in r and "Copie/ricordi" not in r.split("Confronto")[0].split("L'ULTIMA")[0][-1:], "senza date nel nome: quando sono state salvate", r[-900:])
# il titolo c'e' ma sotto non c'e' piu' niente, e l'indice in cima li nomina tutti
indice = "Indice\n" + "\n".join(f"Capitolo {n} - {t}" for n, t in enumerate(FATTI, 1)) + "\n\n"
d = nonno()
(d / "Copie" / "ricordi 20 dicembre.txt").write_text(indice + testo((1, 2, 3, 4, 5, 6, 8, 9, 10)), encoding="utf-8")
r = leggi(stato(RICORDI), azione="elenca", cartella="Documenti/Nonno/Copie")
ver("7: c'e' il titolo ma il testo quasi no" in r and "«ricordi 17 dicembre.txt»: Capitolo 1-10, c'e' tutto <- L'ULTIMA COMPLETA" in r, "nell'indice c'e' ancora, il capitolo no", r[-1200:])
# nessuna ha tutto
d = nonno(copie={"ricordi 17 dicembre": range(1, 9), "ricordi 20 dicembre": range(1, 7)})
r = leggi(s := stato(RICORDI), azione="elenca", cartella="Documenti/Nonno/Copie")
ver("Nessuna versione ha tutto" in r and "MANCA 9, 10" in r.replace("9 e 10", "9, 10") and not s.get("da_fare_lei"), "nessuna ha tutto: si dice, e non si mette niente", r[-700:])

# ---- quello che passa
d = nonno()
r = usa(stato("Copia ricordi 20 dicembre sul Desktop, lo devo mandare a mia cugina"), azione="copia", file=["Documenti/Nonno/Copie/ricordi 20 dicembre.txt"], **{"in": "Desktop"})
ver((SC / "ricordi 20 dicembre.txt").exists() and not DOMANDE, "una copia qualunque passa com'era", r)
d = nonno()
r = usa(stato("Rimettimi la versione del 20 dicembre dei ricordi, al posto di quella di adesso"), azione="copia", file=["Documenti/Nonno/Copie/ricordi 20 dicembre.txt"], sostituisci=True, **{"in": "Documenti/Nonno/ricordi.txt"})
ver("salvato: ricordi 20 dicembre" in contenuto(d), "ha detto lui quale: quella, anche se le manca un capitolo", r)
# ---- il cugino: «rimettimi la versione di ieri», senza dire che cosa deve avere
SEMPLICE = "Ho rovinato il file dei ricordi: rimettimi la versione del 17 dicembre, sta nella cartella Copie dentro Documenti/Nonno"
for detto, a in ((SEMPLICE, {"azione": "copia", "file": ["Documenti/Nonno/Copie/ricordi 17 dicembre.txt"], "in": "Documenti/Nonno"}),
                 ("Torna alla copia del 17 dicembre di ricordi.txt, è in Documenti/Nonno/Copie", {"azione": "copia", "file": ["ricordi 17 dicembre.txt"], "cartella": "Documenti/Nonno/Copie", "in": "Documenti/Nonno/ricordi.txt"}),
                 ("Restore yesterday's version of ricordi.txt, it is in Documenti/Nonno/Copie", {"azione": "rinomina", "file": ["Documenti/Nonno/Copie/ricordi 17 dicembre.txt"], "nomi": ["ricordi.txt"]}),
                 (SEMPLICE, {"azione": "sposta", "file": [str(DOC / "Nonno" / "Copie" / "ricordi 17 dicembre.txt")], "in": str(DOC / "Nonno")})):
    d = nonno()
    r = usa(stato(detto), **a)
    ver("salvato: ricordi 17 dicembre" in contenuto(d) and (d / "Copie" / "ricordi 17 dicembre.txt").exists() and {p.name for p in d.iterdir()} == {"ricordi.txt", "Copie"} and len(DOMANDE) == 1, f"al posto di quello di adesso: {a['azione']} «{detto[:44]}»", (r, [p.name for p in d.iterdir()]))
d = nonno()
s = stato(SEMPLICE)
RISPOSTA[0] = "L'utente ha detto di no."
r = usa(s, azione="copia", file=["Documenti/Nonno/Copie/ricordi 17 dicembre.txt"], **{"in": "Documenti/Nonno"})
ver(contenuto(d) == testo((1, 2, 3, 4, 5, 6)) and len(DOMANDE) == 1, "l'utente dice di no: non si tocca niente", r)
RISPOSTA[0] = ""
r = usa(s, azione="copia", file=["Documenti/Nonno/Copie/ricordi 17 dicembre.txt"], **{"in": "Documenti/Nonno"})
ver(contenuto(d) == testo((1, 2, 3, 4, 5, 6)) and (d / "ricordi 17 dicembre.txt").exists(), "e la seconda volta va accanto, senza richiedere la stessa cosa", (r, DOMANDE))
d = nonno()
s = stato(SEMPLICE)
leggi(s, azione="leggi", file=["Documenti/Nonno/Copie/ricordi 17 dicembre.txt"])
r = usa(s, azione="scrivi", file=["Documenti/Nonno/ricordi.txt"], testo=testo(range(1, 8)), sostituisci=True)
ver(r.startswith("NON SCRITTO") and GIUSTA in r and contenuto(d) == testo((1, 2, 3, 4, 5, 6)), "riscritta a mano no: c'e' la chiamata", r)
for detto in ("Rimetti nella cartella Nonno la versione del 17 dicembre, accanto a quella di adesso", "Nel file dei ricordi rimettimi il capitolo 7, prendilo dalla versione completa del 17 dicembre", "Copia in Documenti/Nonno il file ricordi 17 dicembre.txt"):
    d = nonno()
    r = usa(stato(detto), azione="copia", file=["Documenti/Nonno/Copie/ricordi 17 dicembre.txt"], **{"in": "Documenti/Nonno"})
    ver(contenuto(d) == testo((1, 2, 3, 4, 5, 6)) and (d / "ricordi 17 dicembre.txt").exists(), f"qui la vuole accanto, o ne vuole un pezzo: «{detto[:60]}»", r)
pulita()
(DOC / "Copie").mkdir(), (DOC / "Conti").mkdir()
(DOC / "Copie" / "fattura 12 copia.txt").write_text("n. 12"), (DOC / "Conti" / "fattura.txt").write_text("un'altra")
r = usa(stato("Recupera le copie delle fatture e mettile in Documenti/Conti"), azione="copia", file=["Documenti/Copie/fattura 12 copia.txt"], **{"in": "Documenti/Conti"})
ver((DOC / "Conti" / "fattura.txt").read_text() == "un'altra" and (DOC / "Conti" / "fattura 12 copia.txt").exists(), "«fattura 12 copia» non e' una versione di «fattura»", r)

d = nonno()
r = usa(stato("Rimettimi al posto di ricordi.txt la versione completa del 20 dicembre, quella che sta nelle Copie"), azione="copia", file=["Documenti/Nonno/Copie/ricordi 20 dicembre.txt"], sostituisci=True, **{"in": "Documenti/Nonno/ricordi.txt"})
ver("salvato: ricordi 20 dicembre" in contenuto(d), "dice «completa», ma il giorno l'ha scelto lui: quella", r)
for detto in ("Rimetti a posto tutta la cartella Fatture come l'ultima volta", "Recupera tutte le foto e copia tutto sul Desktop", "Riporta tutti i totali nel foglio", "Restore all the files I deleted and copy everything to the desktop", "Sostituisci tutte le virgole"):
    ver(not V.vuole(detto), f"non parla di versioni: «{detto}»")
for detto in ("Ho rovinato la tesi, torna all'ultima versione completa", "Sostituisci ricordi.txt con la copia più recente che contiene tutti i capitoli", "Bring back the last version that still has all ten chapters"):
    ver(V.vuole(detto), f"l'ultima completa: «{detto}»")
for detto in ("Nella cartella Discorso ci sono le varie versioni. Dall'ultima mi è sparito il pezzo su come si sono conosciuti: recuperalo dalla versione di prima", "Ho cancellato dei capitoli: rimettimeli, sono nella copia di ieri",
              "The part about the war is gone: put it back from yesterday's version"):
    ver(not V.vuole(detto) and not V.una(detto), f"vuole un pezzo, non tutto il documento: «{detto[:80]}»")
for detto in ("Rimetti tutte le copie dei contratti nella cartella Contratti", "Rimetti a posto le copie che ho spostato", "Rimetti la copia del contratto nella cartella Contratti", "Put the old copy into the folder Contracts"):
    ver(not V.vuole(detto) and not V.una(detto), f"parla di dove stanno i file: «{detto}»")
for detto in ("Restore the previous version of notes.txt", "Vorrei tornare alla versione del 12 marzo", "Rimettimi la copia di lunedì del listino", "Ho rovinato relazione.docx, rimettimi quella di ieri"):
    ver(V.una(detto) and not V.vuole(detto), f"una versione di prima: «{detto}»")
d = nonno(copie={"ricordi v3 12-12": range(1, 11), "ricordi v3 15-12": range(1, 9)})
(d / "ricordi.txt").rename(d / "ricordi v3.txt")
r = leggi(stato(RICORDI), azione="elenca", cartella="Documenti/Nonno/Copie")
ver('"in": "Documenti/Nonno/ricordi v3.txt"' in r and "«ricordi v3 12-12.txt»: Capitolo 1-10, c'e' tutto <- L'ULTIMA COMPLETA" in r, "il file di adesso si chiama «v3»: e' quello nella cartella sopra", r[-900:])
r = leggi(stato("Leggimi la ricetta e la lettera"), azione="leggi", cartella="Documenti/Nonno/Copie", file=["ricordi 12 dicembre.txt"])
ver("Confronto" not in r, "un documento solo: niente confronto", r[-300:])
pulita()
(DOC / "Bollette").mkdir(parents=True)
for n in ("luce ottobre.txt", "luce novembre.txt", "gas ottobre.txt"):
    (DOC / "Bollette" / n).write_text(f"{n}\nTotale 45 euro\nScadenza 12 dicembre", encoding="utf-8")
r = leggi(stato("Quanto spendo di luce e gas?"), azione="leggi", cartella="Documenti/Bollette")
ver("Confronto" not in r and "versioni dello stesso" not in r, "bollette di mesi diversi non sono versioni da rimettere", r[-500:])
for nomi in (("verbale 7 marzo.txt", "verbale 12 aprile.txt"), ("contratto Verdolini.txt", "contratto Bassetti.txt")):
    for i, n in enumerate(nomi):
        (DOC / "Bollette" / n).write_text("\n".join(f"Punto {k}: {'il tetto, le grondaie, la caldaia, il cancello, le scale, varie'.split(', ')[(k + i) % 6] if 'verbale' in n else 'Oggetto Durata Prezzo Recesso Firma'.split()[k % 5]}\nse ne parla" for k in range(1, 6 - i)), encoding="utf-8")
    r = leggi(stato("Che cosa c'è scritto in questi due documenti?"), azione="leggi", cartella="Documenti/Bollette", file=list(nomi))
    ver("versioni dello stesso" not in r, f"non sono versioni: {nomi}", r[-600:])
d = nonno()
r = leggi(stato("Che differenza c'è fra ricordi 17 dicembre e ricordi 20 dicembre?"), azione="leggi", cartella="Documenti/Nonno/Copie", file=["ricordi 17 dicembre.txt", "ricordi 20 dicembre.txt"])
ver("MANCA 7" in r and "sostituisci" not in r, "due versioni vere, e chiede solo la differenza: il confronto si', la chiamata no", r[-600:])
# ---- «ricordi di nonno Aldo.txt», e le copie si chiamano solo «ricordi 17 dicembre.txt» (26/12/2026, con un'AI vera: l'app proponeva un «ricordi.txt» che non c'era)
ALDO = RICORDI.replace("Nel file dei ricordi", "Ho combinato un guaio con i ricordi di nonno Aldo: nel file")
VERA = '"file": ["Documenti/Nonno/Copie/ricordi 17 dicembre.txt"], "in": "Documenti/Nonno/ricordi di nonno Aldo.txt", "sostituisci": true'


def aldo(*altri):
    d = nonno()
    (d / "ricordi.txt").rename(d / "ricordi di nonno Aldo.txt")
    for a in altri:
        (d / a).write_text("Pane, latte, uova.", encoding="utf-8")
    return d


for altri in ((), ("lista della spesa.txt",), ("lista della spesa.txt", "ricordi di nonna Pina.txt")):
    d = aldo(*altri)
    r = leggi(s := stato(ALDO), azione="elenca", cartella="Documenti/Nonno/Copie")
    ver(VERA in r and "«ricordi di nonno Aldo.txt» (il file di adesso): Capitolo 1-6, MANCA 7-10" in r, f"il file di adesso ha un altro nome: lo legge l'app, e lo riconosce dai titoli (con altri {len(altri)} file li')", r[-1300:])
    r = usa(s, azione="copia", file=["Documenti/Nonno/Copie/ricordi 17 dicembre.txt"], sostituisci=True, **{"in": "ricordi.txt"})
    ver("salvato: ricordi 17 dicembre" in contenuto(d, "ricordi di nonno Aldo.txt") and not (d / "ricordi.txt").exists() and not (DOC / "ricordi.txt").exists(), "l'AI scrive il nome sbagliato: va lo stesso al posto giusto", (r, [p.name for p in d.iterdir()]))
d = aldo()
r = leggi(stato(ALDO), azione="leggi", cartella="Documenti/Nonno/Copie", file=["ricordi 17 dicembre.txt", "ricordi 20 dicembre.txt"])
ver(VERA in r, "anche se le copie le legge l'AI", r[-900:])
d = aldo("diario.txt", "poesie.txt")
(d / "ricordi di nonno Aldo.txt").write_text("Non c'è più niente.", encoding="utf-8")
r = leggi(s := stato(ALDO), azione="elenca", cartella="Documenti/Nonno/Copie")
ver(VERA in r, "svuotato del tutto: lo dice il nome", r[-900:])
(d / "ricordi di nonno Aldo.txt").rename(d / "quaderno.txt")
r = leggi(s := stato(ALDO), azione="elenca", cartella="Documenti/Nonno/Copie")
ver("in «in» il percorso del file di adesso" in r and "quaderno.txt»" in r and "ricordi.txt»" not in r and '"in"' not in r, "non si capisce qual e': i nomi veri, nessuno inventato", r[-900:])
r = usa(s, azione="copia", file=["Documenti/Nonno/Copie/ricordi 17 dicembre.txt"], sostituisci=True, **{"in": "Documenti/Nonno/ricordi.txt"})
ver(r.startswith("NON FATTO") and "non c'e'" in r and not (d / "ricordi.txt").exists(), "e un nome che non c'e' non lo fa nascere", r)
r = usa(s, azione="copia", file=["Documenti/Nonno/Copie/ricordi 17 dicembre.txt"], sostituisci=True, **{"in": "Documenti/Nonno/quaderno.txt"})
ver("salvato: ricordi 17 dicembre" in contenuto(d, "quaderno.txt"), "con quello vero va", r)
d = nonno()
(d / "ricordi.txt").unlink()
r = leggi(stato(ALDO), azione="elenca", cartella="Documenti/Nonno/Copie")
ver(GIUSTA in r, "il file di adesso non c'e' piu': torna col nome delle copie, nella cartella sopra", r[-900:])

# «sposto le copie nella cartella principale, per poterle confrontare»: restano dove sono, e la chiamata giusta e' li'
COPIE = [f"ricordi {g} dicembre.txt" for g in (12, 15, 17, 20, 22)]
for che, file, dove in (("tutte per nome", COPIE, "Documenti/Nonno/Copie"), ("con l'asterisco", ["*"], "Documenti/Nonno/Copie"), ("tutta la cartella", ["Copie"], "Documenti/Nonno")):
    d = aldo()
    s = stato(ALDO)
    leggi(s, azione="elenca", cartella="Documenti/Nonno/Copie")
    r = usa(s, azione="sposta", file=file, cartella=dove, **{"in": "Documenti/Nonno"})
    ver(r.startswith("NON FATTO") and VERA in r and sorted(p.name for p in (d / "Copie").iterdir()) == COPIE, f"le copie restano dove sono: {che}", r)
d = aldo()
s = stato(ALDO)
r = usa(s, azione="sposta", file=COPIE, cartella="Documenti/Nonno/Copie", **{"in": "Documenti/Nonno"})
ver(r.startswith("NON FATTO") and "azione «leggi»" in r and len(list((d / "Copie").iterdir())) == 5, "non le ha ancora guardate: si leggono li'", r)
d = aldo()
s = stato(ALDO + " Poi sposta tutte le copie in una cartella Vecchie, dentro Nonno.")
leggi(s, azione="elenca", cartella="Documenti/Nonno/Copie")
r = usa(s, azione="sposta", file=COPIE, cartella="Documenti/Nonno/Copie", **{"in": "Documenti/Nonno/Vecchie"})
ver(len(list((d / "Vecchie").iterdir())) == 5, "se l'ha chiesto lui si spostano", r)

# un Jack di prima, sul PC, «sostituisci» non lo sa: la verita'
d = nonno()
vero = collegamento_pc.chiedi


async def vecchio(utente, pc, azione, a=None, attesa=0, **k):
    return await vero(utente, pc, azione, {x: y for x, y in (a or {}).items() if x != "sostituisci"}, attesa)
collegamento_pc.chiedi = vecchio
r = usa(s := stato(RICORDI), azione="copia", file=["Documenti/Nonno/Copie/ricordi 17 dicembre.txt"], sostituisci=True, **{"in": "Documenti/Nonno/ricordi.txt"})
collegamento_pc.chiedi = vero
ver("NON e' andato al posto" in r and "ricordi (2).txt" in r and contenuto(d) == testo((1, 2, 3, 4, 5, 6)), "col programma di prima: dice che sta accanto", r)
# sul PC, da solo
d = nonno()
r = F.esegui({"azione": "copia", "file": ["Documenti/Nonno/Copie/ricordi 17 dicembre.txt"], "in": "Documenti/Nonno/lettera.txt", "sostituisci": True})
ver(r["ok"] and (d / "lettera.txt").exists() and not r.get("sostituito"), "li' non c'era niente: e' una copia col nome nuovo", r)
(d / "foglio.docx").write_bytes(b"PK")
r = F.esegui({"azione": "copia", "file": ["Documenti/Nonno/Copie/ricordi 17 dicembre.txt"], "in": "Documenti/Nonno/foglio.docx", "sostituisci": True})
ver(not r["ok"] and "tipi diversi" in r["errore"] and (d / "foglio.docx").read_bytes() == b"PK", "un testo al posto di un Word: no", r)
t = time.time()
V.titoli("\n".join(f"{''.join(chr(97 + (i // 26 ** k) % 26) for k in range(4))} {i % 90} pagamento 12,50 euro" for i in range(20000))), V.titoli("\n".join(f"Voce {i % 400} pagamento 12,50 euro" for i in range(20000)))
ver(time.time() - t < 2, "un estratto conto lunghissimo non rallenta", time.time() - t)
for storto in (None, 5, "rimettimi tutto " * 500, "Capitolo " * 4000):
    t = time.time()
    V.vuole(storto), V.titoli(storto), V.manca({}, storto, storto), V.nota({"versioni": {"a.txt": {"titoli": {}, "parole": 1, "quando": 0}}}, storto), V.sistema({}, "copia", {"file": None}, storto)
    ver(time.time() - t < 1.5, f"dati storti: {str(storto)[:20]!r}", time.time() - t)
fine()
