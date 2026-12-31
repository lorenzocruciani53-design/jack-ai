"""«Che treno prendo da Lecce a Bari domani mattina?»: i treni diretti di quel giorno li legge il server da una pagina dell'orario (app/treni_diretti.py, 31/12/2026).

Con un'AI vera, fra i treni di venerdi' c'era quello che circola solo il sabato: qui si prova che un treno esca solo nei giorni in cui c'e', che con una nota non capita resti fuori, e che al sito arrivino solo i nomi delle due stazioni.
Le pagine sono finte, fatte come quelle vere di e656.net, coi numeri di treno inventati. Senza AI, senza rete."""
from richiesta_intera import esci, oggi_e, ver  # noqa: I001 - per primo: svuota le chiavi

import asyncio
import datetime
import json
import re
import time

from app import cerca_bene as B, pagine_dirette, treni_diretti as T, webpage

oggi_e(2026, 12, 31, 12)   # un giovedi', a mezzogiorno


def g(testo):
    """«2/1»: quel giorno nell'orario 2026/27, che va dal 13 dicembre 2026 all'11 dicembre 2027."""
    giorno, mese = map(int, testo.split("/"))
    return datetime.date(2026 if (mese, giorno) >= (12, 13) else 2027, mese, giorno)


# ---- 1. che cosa vuole: da dove, a dove, che giorno, da che ora
for t, *atteso in (
    ("che treno prendo da Lecce a Bari domani mattina?", "Lecce", "Bari", "1/1", 6),
    ("ultimo treno da Bari a Lecce stasera", "Bari", "Lecce", "31/12", 18),
    ("treni da Lecce a Roma il 7 gennaio", "Lecce", "Roma", "7/1", None),
    ("trains from Rome to Florence tomorrow", "Rome", "Florence", "1/1", None),
    ("Treni Lecce Roma domani", "Lecce", "Roma", "1/1", None),
    ("quanto si spende per andare in treno da Milano a Roma il 7 gennaio?", "Milano", "Roma", "7/1", None),
    ("quanto viene il treno da Lecce a Bari sabato?", "Lecce", "Bari", "2/1", None),
    ("quanto pago di treno da Lecce a Bari domani?", "Lecce", "Bari", "1/1", None),
    ("costo biglietto treno Lecce Roma domani", "Lecce", "Roma", "1/1", None),
    ("treni da lecce a bari domani", "Lecce", "Bari", "1/1", None),
    ("treno Milano-Roma domani dopo le 18", "Milano", "Roma", "1/1", 18),
    ("a che ora parte il primo treno da Lecce per Bari sabato?", "Lecce", "Bari", "2/1", None),
    ("devo andare da Bari a Lecce domenica pomeriggio, che treno prendo?", "Bari", "Lecce", "3/1", 13),
    ("frecciarossa Lecce Roma dopodomani", "Lecce", "Roma", "2/1", None),
    ("treno Bari Roma domattina", "Bari", "Roma", "1/1", 6),   # apriva i treni di oggi
    ("primo treno da Lecce a Bari per domattina", "Lecce", "Bari", "1/1", 6),
    ("treno da Lecce a Bari domattina alle 8", "Lecce", "Bari", "1/1", 8),
    ("treni da Lecce a Bari domani l'altro", "Lecce", "Bari", "2/1", None),
    ("treni da Lecce a Bari posdomani", "Lecce", "Bari", "2/1", None),
    ("treni Lecce Roma venerdì 1 gennaio 2027", "Lecce", "Roma", "1/1", None),   # come la scrive un'AI
    ("treni da Lecce a Roma per l'Epifania", "Lecce", "Roma", "6/1", None),
    ("treno da Lecce a Bari domani e ritorno il 6 gennaio", "Lecce", "Bari", "1/1", None),   # l'andata
    ("treni da Lecce a Bari", "Lecce", "Bari", "31/12", None),   # non dice quando: oggi
    ("treni da Lecce a Roma il 25 aprile", "Lecce", "Roma", "25/4", None),
):
    atteso[2] = g(atteso[2])
    v = T._voluto(t)
    ver(v == tuple(atteso), f"«{t}»", v)
for t in ("autobus da Lecce a Bari domani", "un volo da Bari a Roma domani", "traghetto da Napoli a Capri domani", "un modellino di treno da regalare a mio nipote", "un gioco coi treni per mio figlio Fulvio di 6 anni", "che tempo fa domani da Lecce a Bari?",
          "a che ora parte il primo treno per Bari?", "treni da Lecce domani mattina", "ultimo treno stasera",   # manca una delle due citta'
          "treni da Lecce a Roma il 20 giugno", "treni da Lecce a Roma a febbraio", "treni da Lecce a Bari il 30 dicembre",   # dopo giugno l'orario cambia; un mese e basta; ieri, che sarebbe quello dell'anno dopo
          "c'è sciopero dei treni da Lecce a Bari domani?", "posso portare il cane in treno da Lecce a Bari domani?", "rimborso del treno Lecce Bari", "treno da Lecce a Matera con un cambio domani",
          "", "treno", None, 12, "treni da Lecce a Bari domani" + " e poi" * 60):
    ver(T._voluto(t) is None, f"non e' da guardare qui: «{str(t)[:70]}»", T._voluto(t))
B.ADESSO.set(datetime.datetime(2026, 12, 31, 14, 30))
ver([T._voluto(f"treni da Lecce a Bari{x}")[3] for x in ("", " oggi", " dopo le 19", " domani")] == [14, 14, 19, None], "oggi si parte da adesso, o dall'ora che ha detto; domani e' tutta la giornata")
B.ADESSO.set(datetime.datetime(2027, 1, 1, 0, 20))   # da chi scrive e' gia' il primo dell'anno, sul server no
ver([T._voluto(f"treni da Lecce a Bari {x}")[2] for x in ("oggi", "domani")] == [g("1/1"), g("2/1")], "il giorno e' quello di chi scrive, non del server")
B.ADESSO.set(None)

# ---- 2. i giorni festivi
sbagliati = [x for x in "25/12 26/12 1/1 6/1 3/1 28/3 29/3 25/4 1/5 2/6 15/8 4/10 1/11 8/12".split() if not T.festivo(g(x))]
ver(not sbagliati, "feste, domeniche, Pasqua e Pasquetta (29 marzo 2027)", sbagliati)
sbagliati = [x for x in "24/12 31/12 2/1 5/1 7/1 27/3 30/3 2/11".split() if T.festivo(g(x))]
ver(not sbagliati, "un sabato normale, la vigilia, il martedi' dopo Pasquetta: no", sbagliati)
ver(T.festivo(datetime.date(2026, 4, 6)) and T.festivo(datetime.date(2028, 4, 17)) and not T.festivo(datetime.date(2028, 3, 29)), "Pasquetta cambia ogni anno")

# ---- 3. le note: (com'e' scritta, i giorni in cui il treno c'e', quelli in cui non c'e')
for nota, si, no in (
    ("Circola sempre", "31/12 1/1 2/1 3/1 20/7", ""),
    ("Circola Sabato", "2/1 9/1", "31/12 1/1 3/1"),
    ("Circola Martedì e Mercoledì", "5/1 6/1", "4/1 7/1"),
    ("Circola dal Lunedì al Venerdì", "31/12 1/1 4/1", "2/1 3/1"),
    ("Circola nei giorni festivi", "1/1 3/1 6/1 29/3", "2/1 4/1"),
    ("Non circola nei giorni festivi", "31/12 2/1 4/1", "1/1 3/1 6/1 29/3"),
    ("Circola nei giorni feriali", "2/1 4/1", "1/1 3/1"),   # il sabato e' feriale…
    ("Circola nei giorni lavorativi", "31/12 4/1", "1/1 2/1 3/1 29/3"),   # …ma non lavorativo
    ("Circola Sabato e nei giorni festivi", "1/1 2/1 6/1", "31/12 4/1"),
    ("Non circola Sabato e nei giorni festivi", "31/12 4/1 7/1", "1/1 2/1 3/1 6/1 29/3"),
    ("Non circola Sabato e nei giorni festivi, nonché dal 18 Gennaio al 22 Gennaio", "15/1 25/1", "18/1 20/1 22/1 23/1 6/1"),
    ("Non circola Domenica, nonché il 9 e 16 Gennaio e dal 18 Gennaio al 22 Gennaio", "8/1 15/1 23/1", "9/1 10/1 16/1 18/1 22/1"),
    ("Circola dal 18 Gennaio al 24 Gennaio", "18/1 21/1 24/1", "17/1 25/1 18/2"),
    ("Non circola dal 18 Gennaio all'1 Febbraio", "1/1 17/1 2/2", "18/1 31/1 1/2"),
    ("Circola dal 18 Dicembre al 9 Gennaio, dal 25 Marzo al 29 Marzo, il 23, 24 e 25 Aprile e dal 13 Giugno al 12 Settembre", "18/12 31/12 1/1 9/1 29/3 23/4 24/4 25/4 12/9", "17/12 10/1 24/3 30/3 22/4 26/4 12/6 13/9"),   # a cavallo di Capodanno
    ("Non circola l'8 e 9 Gennaio", "7/1 10/1 8/2", "8/1 9/1"),
    ("Circola il 10, l'11 e 17 Gennaio", "10/1 11/1 17/1", "12/1 16/1 11/2"),
    ("Non circola il 18 e 19 Dicembre, 28 e 29 Marzo, 23, 24 e 25 Aprile, 12 Settembre", "20/12 18/1 23/3 30/3 12/4", "18/12 19/12 28/3 24/4 12/9"),
    # Un giorno della settimana davanti a un periodo: valgono tutti e due insieme.
    ("Circola Sabato dal 18 Gennaio all'1 Febbraio", "23/1 30/1", "16/1 20/1 6/2"),
    ("Circola Venerdì dal 20 Dicembre al 2 Gennaio", "25/12 1/1", "18/12 31/12 2/1 8/1"),
    ("Circola Sabato e nei giorni festivi dal 13 Giugno al 2 Ottobre", "13/6 19/6 2/10", "12/6 14/6 3/10"),
    ("Circola dal Lunedì al Giovedì e Domenica dal 24 Gennaio al 4 Marzo", "24/1 25/1 28/1 4/3", "21/1 29/1 30/1 7/3"),
    ("Circola il 14 e 15 Dicembre, dal Lunedì al Venerdì, dal 7 Gennaio al 5 Febbraio, giornalmente l'1, 2, 3, 4 e 5 Marzo", "14/12 7/1 8/1 5/2 1/3 5/3", "31/12 9/1 10/1 8/2 6/3"),
    ("Circola dal 23 Dicembre al 6 Gennaio, Venerdì e Sabato dal 23 Gennaio al 4 Marzo, giornalmente dal 5 Marzo all'11 Dicembre", "31/12 6/1 23/1 29/1 8/3", "7/1 22/1 24/1 1/3"),
    ("Circola Domenica dal 13 Dicembre al 27 Marzo, giornalmente il 29 Marzo, Domenica dal 4 Aprile al 30 Ottobre, giornalmente l'1 Novembre, Domenica dal 7 Novembre all'11 Dicembre", "3/1 29/3 4/4 24/10 1/11 7/11", "2/1 4/1 28/3 30/3 31/10 8/11"),
    ("Non circola Martedì e Mercoledì, nonché il 13, 14 e 17 Dicembre, il 3, 4 e 7 Gennaio, Lunedì, Giovedì e Domenica dall'8 Gennaio al 4 Marzo, nonché l'8, 9, 15, 16 e 22 Gennaio, il 12 e 13 Febbraio", "31/12 1/1 2/1 23/1 29/1 8/3", "3/1 5/1 6/1 7/1 8/1 9/1 11/1 14/1 13/2"),
    # Il giorno vale per tutti i periodi che seguono, e anche se in mezzo c'e' una virgola (treni veri 18111 e 754: uscivano in giorni in cui non ci sono).
    ("Circola dal Lunedì al Venerdì, dal 13 Giugno all'11 Settembre", "14/6 10/9", "31/12 4/1 19/6 13/9"),
    ("Circola dal Martedì al Sabato, dall'8 Gennaio al 6 Febbraio", "8/1 12/1 6/2", "11/1 3/3"),
    ("Circola Venerdì e Sabato dal 23 Gennaio al 6 Febbraio e dal 19 Febbraio al 27 Febbraio, giornalmente dal 5 Marzo al 25 Marzo", "23/1 19/2 8/3", "22/2 1/3"),
    ("Non circola il 29 e 30 Marzo, Sabato e Domenica dal 21 Giugno al 13 Agosto e dal 16 Agosto al 10 Settembre", "31/12 18/8", "21/8 29/3"),
    ("Non circola nei giorni festivi dal 13 Giugno al 18 Settembre, nei giorni prefestivi dal 13 Giugno all'11 Settembre", "31/12 2/1 4/1 14/6", "13/6 19/6"),
    ("  NON circola\u00a0dal 18 Gennaio  all’1 Febbraio. ", "17/1 2/2", "18/1 1/2"),   # spazi, maiuscole, l'apostrofo curvo
):
    sbagliati = [f"{x} doveva dire {c_e}" for c_e, giorni in ((True, si), (False, no)) for x in giorni.split() if T.circola(nota, g(x)) is not c_e]
    ver(not sbagliati, f"«{nota[:110]}»", sbagliati)
for nota in ("Circola quando c'è la fiera", "Circola Sabato fino a nuovo avviso", "Circola in base alle richieste di Ines", "Circola Sabato. Si ferma a Ostuni il 2 Gennaio", "Effettua servizio bici", "Vedi", "Circola", ""):
    ver(all(T.circola(nota, g(x)) is None for x in ("1/1", "2/1", "3/1")), f"non si capisce, e lo dice: «{nota}»", T.circola(nota, g("2/1")))
for nota, x in (("Circola Sabato escluso il 2 Gennaio", "2/1"), ("Circola Sabato tranne il 2 Gennaio", "2/1"), ("Circola Sabato. Non circola il 2 Gennaio", "2/1"), ("Circola nei giorni feriali eccetto Sabato", "2/1"), ("Non circola tutti i giorni", "2/1"), ("Circola nei giorni prefestivi dal 13 Giugno all'11 Settembre", "31/12")):
    ver(T.circola(nota, g(x)) is not True, f"quel giorno non c'e', e non dice di si': «{nota}»", T.circola(nota, g(x)))

# ---- 4. la pagina: i treni nel pezzo ld+json, le note nella tabella, una riga sotto a ogni treno
QUI = "Da LECCE a BARI CENTRALE"
SEMPRE = (QUI, "Circola sempre")


def voce(numero, parte, arriva, che, da="Lecce", a="Bari Centrale"):
    return {"@type": "ListItem", "item": {"@type": "TrainTrip", "name": f"Treno {che} {numero} {da} → {a}", "trainNumber": numero, "departureStation": {"@type": "TrainStation", "name": da}, "departureTime": parte, "arrivalStation": {"@type": "TrainStation", "name": a}, "arrivalTime": arriva}}


def riga(numero, note, parte="", arriva=""):
    sotto = "".join(f"<div><strong>{tratta}: </strong>{nota}</div>" for tratta, nota in note)
    return (f'<tr class="tt-fr tt-trenitalia" id="treno-{numero}"><td class="train-cell"><a href="/orario/treno/{numero}.html"> {numero}</a></td><td><strong>{parte}</strong></td><td><strong>{arriva}</strong></td><td><a href="#dettagli-{numero}" title="Note e periodicità">Vedi</a></td></tr>'
            f'<tr class="collapse" id="dettagli-{numero}"><td colspan="7" class="bg-info">{sotto}<div>Treno garantito in caso di sciopero nei soli giorni feriali.</div></td></tr>')


def pagina(*treni, voci=None):
    """treni: (numero, parte, arriva, che treno, (tratta, nota), …)."""
    dati = {"@context": "https://schema.org", "@graph": [{"@type": ["WebPage", "CollectionPage"], "name": "Collegamenti diretti", "mainEntity": {"@type": "ItemList", "numberOfItems": len(treni)}}, {"@type": "ItemList", "itemListElement": [voce(*t[:4]) for t in treni] if voci is None else voci}]}
    briciole = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Home", "item": "https://www.e656.net/"}]}
    return (f'<!DOCTYPE html><html><head><script type="application/ld+json">{json.dumps(dati, ensure_ascii=False)}</script><script type="application/ld+json" id="breadcrumbs">{json.dumps(briciole)}</script></head><body><h1>Orario</h1>'
            f'<table class="table train-list"><thead><tr><th>Treno</th></tr></thead><tbody>{"".join(riga(t[0], t[4:], *t[1:3]) for t in treni)}</tbody></table><a href="/orario/collegamenti/lecce/ostuni.html">Treni da Lecce a Ostuni</a></body></html>')


TRENI = (   # apposta non in ordine
    ("7011", "18:20", "19:55", "Regionale Veloce", SEMPRE),
    ("7003", "07:05", "08:40", "Regionale", (QUI, "Non circola Sabato e nei giorni festivi")),
    ("7005", "09:35", "11:02", "Frecciargento", (QUI, "Circola Sabato"), (QUI, "Non circola dal 18 Gennaio all'1 Febbraio")),
    ("7001", "05:10", "06:50", "Regionale", SEMPRE),
    ("7007", "12:44", "14:06", "Frecciarossa Alta Velocità", SEMPRE, ("Da BARI CENTRALE a ROMA TERMINI", "Circola Domenica")),   # li' e' gia' sceso
    ("7009", "16:58", "18:20", "Frecciarossa Alta Velocità", ("Da GALLIPOLI a LECCE", "Circola Domenica"), SEMPRE),   # li' non e' ancora salito
    ("7013", "19:15", "20:59", "Regionale", ("Da LECCE a BRINDISI", "Circola sempre"), ("Da BRINDISI a BARI CENTRALE", "Non circola l'1 Gennaio")),   # a Capodanno si ferma a Brindisi
    ("7015", "20:10", "21:50", "Regionale", (QUI, "Circola quando c'è la fiera")),
    ("7017", "22:15", "00:06", "Intercity Notte", SEMPRE),
    ("7001", "05:10", "06:50", "Regionale", SEMPRE),   # due volte
)
PAGINA = pagina(*TRENI)
OGNI_GIORNO = [("05:10", "06:50", "Regionale 7001"), ("12:44", "14:06", "Frecciarossa 7007"), ("16:58", "18:20", "Frecciarossa 7009"), ("18:20", "19:55", "Regionale Veloce 7011"), ("22:15", "00:06", "Intercity Notte 7017")]
FERIALE, SABATO, FINO_A_BARI = ("07:05", "08:40", "Regionale 7003"), ("09:35", "11:02", "Frecciargento 7005"), ("19:15", "20:59", "Regionale 7013")
for x, che, atteso in (("1/1", "Capodanno, un venerdi'", OGNI_GIORNO), ("2/1", "un sabato", [*OGNI_GIORNO, SABATO, FINO_A_BARI]), ("4/1", "un lunedi'", [*OGNI_GIORNO, FERIALE, FINO_A_BARI]), ("23/1", "un sabato coi lavori", [*OGNI_GIORNO, FINO_A_BARI])):
    r = T.leggi(PAGINA, g(x))
    ver(r == sorted(atteso), f"{che}: solo i treni di quel giorno, in ordine di partenza, una volta sola", r)
BUONA = pagina(("7001", "05:10", "06:50", "Regionale", SEMPRE))
SOLO_LUI = [("05:10", "06:50", "Regionale 7001")]
for che, p in (("vuota", ""), ("che non esiste", "<html><body><h1>Pagina non trovata</h1></body></html>"), ("senza il pezzo ld+json", re.sub(r"<script.*?</script>", "", BUONA)), ("col json rotto", BUONA.replace('"@graph":', '"@graph"')), ("tagliata a meta'", BUONA[:700]), ("senza la tabella", BUONA.split("<table")[0]),
               ("con l'elenco vuoto", pagina(voci=[])), ("con un altro treno nella tabella", BUONA.replace('id="treno-7001"', 'id="treno-7002"')), ("col json che e' una lista", '<script type="application/ld+json">[1, 2]</script>'), ("col json vuoto", '<script type="application/ld+json">{"@graph": null}</script>')):
    ver(T.leggi(p, g("1/1")) == [], f"una pagina {che}: nessun treno, e non cade", T.leggi(p, g("1/1")))
# L'Intercity Notte di domenica sera da Lecce, che dopo Bari «circola il Lunedì»: passata la mezzanotte la nota e' quella del giorno dopo. Il tratto da cui si sale vale per il giorno esatto.
NOTTE = pagina(("7021", "22:15", "06:11", "Intercity Notte", ("Da LECCE a BARI CENTRALE", "Circola Domenica"), ("Da BARI CENTRALE a ROMA TERMINI", "Circola Lunedì")), voci=[voce("7021", "22:15", "06:11", "Intercity Notte", a="Roma Termini")])
for x, che, c_e in (("3/1", "la domenica che parte", True), ("4/1", "il lunedi', quando e' gia' arrivato", False), ("2/1", "il sabato", False)):
    ver(bool(T.leggi(NOTTE, g(x))) is c_e, f"il treno che passa la mezzanotte: {che}", T.leggi(NOTTE, g(x)))
GIORNO = pagina(("7023", "13:10", "20:00", "Regionale", ("Da LECCE a BRINDISI", "Circola Sabato"), ("Da BRINDISI a ROMA TERMINI", "Circola Domenica")), voci=[voce("7023", "13:10", "20:00", "Regionale", a="Roma Termini")])
ver(not T.leggi(GIORNO, g("2/1")), "di giorno no: quel sabato si ferma a Brindisi", T.leggi(GIORNO, g("2/1")))
ver(not T.leggi(pagina(("7025", "10:00", "11:00", "Regionale")), g("2/1")), "senza nessuna nota non si sa quando c'e': meglio non dirlo")
ver(T.leggi(BUONA, g("1/1"), ("lecce", "bari_centrale")) == SOLO_LUI and not T.leggi(BUONA, g("1/1"), ("trieste_centrale", "udine")), "la pagina di altre due stazioni non vale")

# «Forli'»: nella tabella l'apostrofo e' scritto &#039;. Il tratto prima che salga non conta nemmeno cosi'.
r = T.leggi(pagina(("7201", "", "", "", ("Da BOLOGNA CENTRALE a FORLI&#039;", "Circola Domenica"), ("Da FORLI&#039; a RIMINI", "Non circola dal 18 Gennaio all&#039;1 Febbraio")), voci=[voce("7201", "08:00", "08:50", "Regionale", "Forli'", "Rimini")]), g("1/1"))
ver(r == [("08:00", "08:50", "Regionale 7201")], "una stazione con l'apostrofo", r)
ver(T.leggi('<script type="application/ld+json">{rotto</script>' + BUONA, g("1/1")) == SOLO_LUI, "un pezzo rotto, e poi quello buono: si legge quello buono")
a_pezzi = [None, 7, "treno", {}, {"item": None}, {"item": []}, {"item": {"@type": "TrainTrip"}}]
for i, manca in enumerate(("departureTime", "arrivalTime", "trainNumber", "@type")):   # a ognuno manca una cosa
    a_pezzi.append(voce(f"710{i}", "08:00", "09:30", "Regionale"))
    del a_pezzi[-1]["item"][manca]
senza_stazione = voce("7120", "10:00", "11:30", "Regionale")
senza_stazione["item"] |= {"departureStation": None, "arrivalStation": None}
r = T.leggi(pagina(*((n, "", "", "", SEMPRE) for n in ("7100", "7101", "7102", "7103", "7120", "7001")), voci=[*a_pezzi, senza_stazione, voce("7001", "05:10", "06:50", "Regionale")]), g("1/1"))
ver(r == [*SOLO_LUI, ("10:00", "11:30", "Regionale 7120")], "voci coi pezzi mancanti: quelle restano fuori, le altre si leggono", r)

# ---- 5. le righe che legge l'AI: quelle che servono, e quanti altri ce ne sono
TANTI = [(f"{h:02d}:{m}", f"{h + 1:02d}:{m}", f"Regionale {h}{m}") for h in range(5, 23) for m in (10, 40)]   # trentasei, dalle 5:10 alle 22:40


def partenze(domanda, ora=None, treni=TANTI):
    return re.findall(r"(?m)^\s*(\d\d:\d\d) → ", T.scritti(treni, domanda, ora))


tutte = [t[0] for t in TANTI]
for domanda, ora, da, a, quanti in (("treni da Lecce a Bari domani", None, "05:10", "", T.QUANTI), ("treni da Lecce a Bari domani mattina", 6, "06:10", "", T.QUANTI), ("treni da Lecce a Bari dopo le 18", 18, "18:10", "22:40", 10),
                                    ("il primo treno da Lecce a Bari domani", None, "05:10", "", 9), ("first train from Lecce to Bari", None, "05:10", "", 9), ("il primo treno da Lecce a Bari dopo le 18", 18, "18:10", "", 9),
                                    ("l'ultimo treno da Lecce a Bari stasera", 18, "", "22:40", 9), ("last train from Lecce to Bari", None, "", "22:40", 9), ("treni da Lecce a Bari dopo le 23", 23, "", "22:40", 9)):   # dopo le 23 non ce n'e' piu': gli ultimi, non niente
    r = partenze(domanda, ora)
    ver(r and r[0] == (da or r[0]) and r[-1] == (a or r[-1]) and r == tutte[tutte.index(r[0]):][:len(r)] and len(r) <= quanti, f"«{domanda}»: {f'dalle {da}' if da else f'fino alle {a}'}, al massimo {quanti} righe", r)
ver(len(partenze("treni da Lecce a Bari domani")) == T.QUANTI <= 30, "tutta la giornata: le righe hanno un limite", T.QUANTI)
r = T.scritti(TANTI, "treni da Lecce a Bari dopo le 18", 18)
ver(all(x in r.split("\n")[-1] for x in ("36 in tutto", "05:10", "22:40")) and "36 in tutto" not in "\n".join(r.split("\n")[:-1]), "in fondo: quanti sono in tutto, il primo e l'ultimo", r)
r = T.scritti([("09:35", "11:02", "Frecciargento 7005"), ("22:15", "06:11", "Intercity Notte 7017")], "treni", None).split("\n")
ver(len(r) == 2 and "| 1 h 27 min | Frecciargento 7005" in r[0] and "| 7 h 56 min | Intercity Notte 7017" in r[1], "ci sono tutti: niente «in tutto»; e la durata e' giusta anche passando la mezzanotte", r)

TIPI = [("06:00", "07:00", "Regionale 7101"), ("07:00", "07:40", "Frecciarossa 7102"), ("08:00", "09:00", "Regionale Veloce 7103"), ("12:00", "13:05", "Regionale 7104"), ("16:00", "16:50", "Intercity 7105"), ("22:10", "05:55", "Intercity Notte 7106")]
for domanda, quali in (("regionali da Lecce a Bari domani", "7101 7103 7104"), ("Frecciarossa Lecce Bari domani", "7102"), ("treno notte da Lecce a Bari domani", "7106"), ("intercity notte da Lecce a Bari domani", "7106"), ("treni da Lecce a Bari domani", "7101 7102 7103 7104 7105 7106"),
                       ("frecciargento da Lecce a Bari domani", "7101 7102 7103 7104 7105 7106"), ("treno da Lecce a Bari domani che arrivi entro le 14", "7101 7102 7103 7104"), ("treno da Lecce a Bari domani per arrivare prima delle 8", "7101 7102")):
    r = T.scritti(TIPI, domanda, None)
    ver(re.findall(r"\b71\d\d\b", r) == quali.split(), f"«{domanda}»: solo quelli", r)

# ---- 6. tutta la strada, con una rete finta
CHIESTE, RISPONDE, AL_PREZZO, PREZZO = [], {}, [], [""]
CASA = "https://www.e656.net/orario/collegamenti/"
LECCE_BARI = CASA + "lecce/bari_centrale.html"


class Finto:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *_a):
        return False

    async def get(self, url, **altro):
        if url.startswith("https://www.thetrainline.com/"):   # il prezzo sta su un altro sito: vedi il punto 6 bis
            AL_PREZZO.append(url)
            if isinstance(PREZZO[0], Exception):
                raise PREZZO[0]
            return type("R", (), {"status_code": 200, "url": url, "content": PREZZO[0].encode(), "headers": {"content-type": "text/html; charset=utf-8"}})()
        CHIESTE.append((url, altro))
        r = {"stato": 200, "pagina": PAGINA, "url": url, "cade": None, "attesa": 0} | RISPONDE
        await asyncio.sleep(r["attesa"])
        if r["cade"]:
            raise r["cade"]
        return type("R", (), {"status_code": r["stato"], "url": r["url"], "content": r["pagina"].encode(), "headers": {"content-type": "text/html; charset=utf-8"}})()


webpage._cliente = lambda *_a, **_k: Finto()


def trova(domanda, **risponde):
    """Quello che torna, col sito che risponde cosi'. In CHIESTE restano gli indirizzi aperti."""
    CHIESTE.clear()
    RISPONDE.clear()
    RISPONDE.update(risponde)
    return asyncio.run(T.trova(domanda))


r = trova("treni da Lecce a Bari domani")
ver(isinstance(r, dict) and set(r) == {"titolo", "url", "testo", "elenco"} and all(isinstance(x, str) and x for x in r.values()), "la risposta e' fatta come una pagina trovata dal motore di ricerca", r)
ver(all(x in r["titolo"] for x in ("Lecce", "Bari", "venerdì 1 gennaio 2027")) and r["url"] == LECCE_BARI, "il titolo dice le due citta' e il giorno, l'indirizzo e' quello della pagina", r)
ver([x.split(" → ")[0].strip() for x in r["elenco"].split("\n")] == [t[0] for t in OGNI_GIORNO] and "7005" not in r["elenco"] and "7015" not in r["elenco"], "il treno del sabato e quello con la nota strana all'AI non arrivano", r["elenco"])
r = trova("treni da Lecce a Bari sabato")
ver("sabato 2 gennaio 2027" in r["titolo"] and "Frecciargento 7005" in r["elenco"] and "7003" not in r["elenco"], "di sabato il treno del sabato c'e'", r)
B.ADESSO.set(datetime.datetime(2026, 12, 31, 17, 30))
r = trova("treni da Lecce a Bari")
ver("giovedì 31 dicembre 2026" in r["titolo"] and "18:20 → 19:55" in r["elenco"] and "12:44 → " not in r["elenco"] and "05:10 → " not in r["elenco"], "oggi: da adesso in poi", r)
B.ADESSO.set(None)
for che, come in (("la rete cade", {"cade": ConnectionError("giu'")}), ("scade il tempo", {"cade": TimeoutError()}), ("la pagina non c'e'", {"stato": 404}), ("il sito e' rotto", {"stato": 500}), ("manda altrove", {"stato": 302}), ("risponde un altro sito", {"url": "https://www.verdolini.test/orario"}),
                  ("risponde un'altra pagina", {"pagina": "<html><head><title>Orari dei treni</title></head><body>Cerca una stazione</body></html>"}), ("la pagina e' vuota", {"pagina": ""}), ("quel giorno non ce n'e' nessuno", {"pagina": pagina(("7005", "09:35", "11:02", "Frecciargento", (QUI, "Circola Sabato")))}),
                  ("il json e' fatto in un altro modo", {"pagina": BUONA.replace('"departureStation": {"@type": "TrainStation", "name": "Lecce"}', '"departureStation": "Lecce"').replace('"@graph": [', '"@graph": 5, "altro": [')})):
    r = trova("treni da Lecce a Bari domani", **come)
    ver(r is None and CHIESTE, f"{che}: niente, e non cade", (r, CHIESTE))
vera, prima = asyncio.wait_for, time.monotonic()
asyncio.wait_for = lambda che, quanto: vera(che, quanto / 50)   # l'attesa vera, cinquanta volte piu' corta
r = trova("treni da Lecce a Bari domani", attesa=20)
asyncio.wait_for = vera
ver(r is None and CHIESTE and time.monotonic() - prima < 5, "il sito e' lento: non si aspetta", (r, time.monotonic() - prima))

# ---- 7. nell'indirizzo ci sono solo le due stazioni, e quello che non e' un treno non apre niente
for t in ("mia madre Ines Verdolini ha una visita oncologica a Bari domani, che treno prende da Lecce?", "devo portare Fulvio Verdolini in treno da Lecce a Bari domani per la chemio", "treno da Lecce a Bari domani per il concerto di Ines, siamo in 4, il mio numero è 0000000000"):
    trova(t)
    fuori = set(re.findall(r"[^\W_]{3,}", str(CHIESTE).lower())) & set(re.findall(r"[^\W_]{3,}", t.lower()))   # anche nelle intestazioni
    ver([u for u, _altro in CHIESTE] == [LECCE_BARI] and fuori == {"lecce", "bari"}, f"«{t[:60]}…»: una pagina sola, e niente di suo", (CHIESTE, fuori))
for t, strada in (("treni da Roma a Firenze domani", "roma_termini/firenze_santa_maria_novella"), ("trains from Rome to Florence tomorrow", "roma_termini/firenze_santa_maria_novella"), ("treni da Bari Centrale a Roma Tiburtina domani", "bari_centrale/roma_tiburtina"), ("treni da Reggio Calabria a Napoli domani", "reggio_di_calabria_centrale/napoli_centrale"),
                  ("treni da Forlì a La Spezia domani", "forli/la_spezia_centrale"), ("treno da Lecce a Ostuni domani", "lecce/ostuni")):
    trova(t)
    ver([u for u, _altro in CHIESTE] == [f"{CASA}{strada}.html"], f"«{t}»: le stazioni come le chiama il sito", CHIESTE)
for t in ("treno da Lecce a Bari/../../altro domani", "treno da Lecce? a Bari#x domani", "treno da Lecce a Bari%2F..%2Faltro domani", 'treno da "Lecce" a "Bari" domani'):
    trova(t)
    ver(all(re.fullmatch(re.escape(CASA) + r"[a-z0-9_]+/[a-z0-9_]+\.html", u) for u, _altro in CHIESTE), f"«{t}»: i segni non cambiano l'indirizzo", CHIESTE)
for t, strada in (("treni da Lecce a Venezia domani", "lecce/venezia_s_lucia"), ("treno regionale Lecce Brindisi domani", "lecce/brindisi"), ("regionale da Lecce a Brindisi domani", "lecce/brindisi"), ("treno da Polignano a Mare a Bari domani", "polignano_a_mare/bari_centrale"),
                  ("treni da Reggio nell'Emilia a Bologna domani", "reggio_emilia/bologna_centrale"), ("treni da Milano a Lecco domani", "milano_centrale/lecco"), ("treno da Desenzano a Milano domani", "desenzano_del_garda_sirmione/milano_centrale"), ("treni da Mestre a Udine domani", "venezia_mestre/udine")):
    trova(t)
    ver([u for u, _altro in CHIESTE] == [f"{CASA}{strada}.html"], f"«{t}»: la stazione vera", CHIESTE)
r = trova("treni da Lecce a Bari il primo gennaio")
ver(r and "venerdì 1 gennaio 2027" in r["titolo"], "«il primo gennaio» e' il primo gennaio, non oggi", r)
r = trova("treni da Lecce a Bari il primo gennaio", pagina=pagina(*((str(7200 + i), f"{6 + i:02d}:00", f"{7 + i:02d}:00", "Regionale", SEMPRE) for i in range(9))))
ver(r and r["elenco"].count("Regionale 72") == 9, "... e quel «primo» non vuol dire «il primo treno»", r)
# il nome di una persona non arriva al sito nemmeno quando sta al posto della citta'
for t in ("vado in treno da Ines a Lecce domani", "treno da Verdolini a Lecce domani", "treni da Lecce a Fulvio domani", "treno da Paola a Lecce domani", "treni da Lecce a Lecce domani"):
    ver(trova(t) is None and not CHIESTE, f"«{t}»: non si apre niente", CHIESTE)
ver(all(s in T.stazioni.NOMI for s in T._LA_SUA.values()), "le stazioni delle citta' ci sono tutte nell'elenco vero", [s for s in T._LA_SUA.values() if s not in T.stazioni.NOMI])
for t in ("autobus da Lecce a Bari domani", "treno per Bari domani", "treni da Lecce a Roma il 20 luglio", "cerco un modellino del treno Milano-Roma", "ciao", "", None):
    ver(trova(t) is None and not CHIESTE, f"«{t}»: non si apre niente", CHIESTE)

# ---- 9. rileggendo il codice (31/12/2026): un giorno non capito diventava oggi, «e il ritorno?» ridava l'andata, e alle 22 c'erano i treni del mattino
pagine_dirette.ACCESE = True
VERSI = pagina(("7001", "05:10", "06:50", "Regionale", SEMPRE), ("7002", "21:10", "22:50", "Regionale", ("Da BARI CENTRALE a LECCE", "Circola sempre")), voci=[voce("7001", "05:10", "06:50", "Regionale"), voce("7002", "21:10", "22:50", "Regionale", "Bari Centrale", "Lecce")])
ANDATA, RITORNO = ("lecce", "bari_centrale"), ("bari_centrale", "lecce")


def in_chat(detto, cerca=""):
    """Tutta la strada, come in una chat: quello che ha scritto lui, e le parole da cercare se sono diverse. ((da dove, a dove), il giorno), o None se non si apre niente."""
    CHIESTE.clear(), RISPONDE.clear(), RISPONDE.update(pagina=VERSI)
    pagine_dirette.DETTO.set(detto)
    r = [x for x in asyncio.run(pagine_dirette.trova(cerca or detto)) if "e656" in x["url"]]
    pagine_dirette.DETTO.set("")
    if not CHIESTE:
        return None
    titolo = re.search(r"(\d{1,2}) (\w+) 20\d\d$", r[0]["titolo"]) if r else None
    return tuple(CHIESTE[0][0].removesuffix(".html").split("/")[-2:]), g(f"{titolo[1]}/{T.tempo.MESI.index(titolo[2]) + 1}") if titolo else None


# il giorno: quello che ha scritto lui. Se non si capisce, o sono piu' d'uno, nessun elenco: mai oggi per sbaglio
storti = [(q, r) for q, x in {"a capodanno": "1/1", "il giorno di capodanno": "1/1", "il primo gennaio": "1/1", "1/1": "1/1", "5/1": "5/1", "il sei gennaio": "6/1", "il primo dell'anno": "1/1", "l'ultimo dell'anno": "31/12", "dopo domani": "2/1", "il secondo lunedì di gennaio": "11/1", "un sabato di febbraio": "13/2", "": "31/12"}.items()
          if (r := in_chat(f"treni da Lecce a Bari {q}".strip())) != (ANDATA, g(x))]
ver(not storti, "«a capodanno», «5/1», «il sei gennaio», «dopo domani»: il giorno giusto", storti)
storti = [(q, r) for q in ("dopo le feste", "per capodanno", "la notte di capodanno", "sabato e domenica", "oggi e domani", "il 2 e il 3 gennaio", "a gennaio", "la settimana prossima", "da domani", "entro sabato", "nei giorni festivi", "ogni sabato", "prima dell'epifania", "il giorno dopo Natale", "un giorno qualsiasi di febbraio", "per il ponte", "per il concerto di Ines", "dal 3 al 5", "entro il 3", "il 2 e il 3")
          if (r := in_chat(f"treni da Lecce a Bari {q}"))]
ver(not storti, "«dopo le feste», «sabato e domenica», «a gennaio»: che giorno non si sa, e non si apre niente", storti)
for detto, cerca, atteso in (("domani devo andare a Bari, che treni ci sono da Lecce?", "treni da Lecce a Bari", (ANDATA, g("1/1"))), ("mi serve un treno per domani da Lecce a Bari", "treni Lecce Bari", (ANDATA, g("1/1"))), ("sabato porto Ines al mare a Bari: che treni partono da Lecce?", "treni da Lecce a Bari", (ANDATA, g("2/1"))),
                             ("treni da Lecce a Bari dopo le feste", "treni Lecce Bari 2 gennaio", None), ("treni da Lecce a Bari per capodanno", "treni Lecce Bari 31 dicembre 2026", None), ("sì, grazie", "treni da Lecce a Bari", None),
                             # in due parole, come si scrive di fretta
                             ("treni Lecce Bari domani", "treni da Lecce a Bari domani", (ANDATA, g("1/1"))), ("Lecce Bari treno domani mattina", "treno da Lecce a Bari domani mattina", (ANDATA, g("1/1"))), ("treno lecce bari 2 gennaio", "treno da Lecce a Bari 2 gennaio", (ANDATA, g("2/1"))),
                             ("treno Lecce Bari Ines", "treno da Lecce a Bari", None), ("treno Ines Bari", "treno da Lecce a Bari", None), ("Fulvio Lecce Bari treno domani", "treno da Lecce a Bari domani", None), ("treno Lecce Bari wifi", "treno da Lecce a Bari", None),
                             # il ritorno: i due posti si scambiano, e il giorno e' l'ultimo che ha detto
                             ("e il ritorno?", "treni da Lecce a Bari domani il ritorno", (RITORNO, g("1/1"))), ("e per tornare domani?", "treni da Lecce a Bari per tornare domani", (RITORNO, g("1/1"))), ("e da Bari a Lecce?", "treni da Lecce a Bari domani da Bari a Lecce", (RITORNO, g("1/1"))),
                             ("e il 3?", "treni da Lecce a Bari domani il 3", (ANDATA, g("3/1"))), ("e sabato?", "treni da Lecce a Bari domani sabato", (ANDATA, g("2/1"))), ("e al ritorno, domenica?", "treni da Lecce a Bari sabato al ritorno, domenica", (RITORNO, g("3/1"))), ("treni da Bari a Lecce domani per tornare a casa", "", (RITORNO, g("1/1"))), ("treni da Lecce a Bari domani e ritorno domenica", "", (ANDATA, g("1/1"))), ("treni da Lecce a Bari, ritorno domenica", "", None)):
    r = in_chat(detto, cerca)
    ver(r == atteso, f"ha scritto «{detto}»{f', si cerca «{cerca}»' if cerca else ''}: {'nessun elenco' if atteso is None else ' > '.join(atteso[0])}", r)
# gia' partiti: alle 22 non si elencano quelli del mattino, e quando sono finiti si dice
for ora, domanda, ci, non_ci, scritto in ((22, "che treni ci sono adesso da Lecce a Bari?", ["22:15"], ["05:10", "18:20", "19:15"], "devono ancora partire"), (21, "ultimo treno da Lecce a Bari stasera", ["22:15"], ["18:20", "19:15"], "devono ancora partire"), (17, "il prossimo treno da Lecce a Bari", ["18:20", "22:15"], ["05:10", "16:58"], "devono ancora partire"), (23, "treni da Lecce a Bari oggi", [], ["05:10", "22:15 →"], "nessuno: per oggi l'ultimo diretto è partito alle 22:15")):
    B.ADESSO.set(datetime.datetime(2026, 12, 31, ora, 5))
    r = trova(domanda)
    tutto = f"{r['testo']}\n{r['elenco']}" if r else ""
    ver(r and all(f"{x} → " in tutto for x in ci) and not any(x in tutto for x in (y if "→" in y else f"{y} → " for y in non_ci)) and scritto in tutto, f"alle {ora}:05, «{domanda}»: solo quelli che devono ancora partire", r)
B.ADESSO.set(None)
# un treno con una nota che non si sa leggere non si elenca, ma si dice che c'e': e allora «in tutto» e «l'ultimo alle» non si possono scrivere
SENZA = pagina(*(x for x in TRENI if x[0] != "7015"))
for domanda in ("il primo treno da Lecce a Bari domani", "l'ultimo treno da Lecce a Bari domani", "treni da Lecce a Bari domani che arrivi entro le 7"):
    con, senza = trova(domanda), trova(domanda, pagina=SENZA)
    ver("1 diretto ha una nota particolare" in con["testo"] and "in tutto" not in con["elenco"] and "l'ultimo alle" not in con["elenco"] and "nota particolare" not in senza["testo"], f"«{domanda}»: di uno non si sa se c'e', e si dice", (con, senza))
DUBBI = pagina(*TRENI, *((f"705{n}", f"2{n}:30", f"2{n}:59", "Regionale", (QUI, f"Circola secondo l'avviso {n}")) for n in range(3)))
ver("altri 4 diretti hanno una nota particolare" in trova("treni da Lecce a Bari domani", pagina=DUBBI)["testo"], "quattro note strane: quattro", trova("treni da Lecce a Bari domani", pagina=DUBBI))
ver(trova("treni da Lecce a Bari domani", pagina=pagina(("7015", "20:10", "21:50", "Regionale", (QUI, "Circola quando c'è la fiera")))) is None, "nessuno sicuro: resta la ricerca normale")
UNO_SENZA_RIGA = pagina(*TRENI[:4]).replace('id="treno-7011"', 'id="altro-7011"')   # nei dati c'e', nella tabella no: la pagina e' arrivata a meta'
ver("7011" not in trova("treni da Lecce a Bari domani", pagina=UNO_SENZA_RIGA)["elenco"] and "1 diretto ha" in trova("treni da Lecce a Bari domani", pagina=UNO_SENZA_RIGA)["testo"], "un treno senza la sua riga non e' sicuro, e si dice")
for nota, si, no in (("Circola tutti i giorni escluso il 25 Dicembre", "31/12 1/1 2/1", "25/12"), ("Circola nei giorni feriali escluso il Sabato", "31/12 4/1", "1/1 2/1 3/1"), ("Circola tutti i giorni tranne Sabato e Domenica", "31/12 1/1 4/1", "2/1 3/1"), ("Circola sempre eccetto dal 18 Gennaio al 22 Gennaio", "17/1 23/1", "18/1 20/1 22/1"), ("Circola dal Lunedì al Venerdì, esclusi l'1 e il 6 Gennaio", "31/12 4/1 7/1", "1/1 2/1 6/1")):
    male = [x for x in si.split() if T.circola(nota, g(x)) is not True] + [x for x in no.split() if T.circola(nota, g(x)) is not False]
    ver(not male, f"«{nota}»: si legge", male)
storti = [n for n in ("Circola Sabato escluso dal 3 Gennaio al 9 Gennaio e nei giorni festivi", "Circola tutti i giorni escluso il Sabato escluso il 2 Gennaio", "Circola escluso il bus") if T.circola(n, g("2/1")) is not None]
ver(not storti, "dopo «escluso» due cose diverse: a chi si riferisce non si sa, e non si indovina", storti)

# ---- 10. l'orario solo a chi vuole un treno: se resta una parola che non si capisce, c'e' la ricerca normale (31/12/2026: «c'e' il wifi sul treno da Lecce a Bari?» dava l'orario)
storti = [(f, r) for f in ("incidente treno da Lecce a Bari oggi", "c'è il wifi sul treno da Lecce a Bari?", "quanto inquina il treno da Lecce a Bari?", "il treno da Lecce a Bari di ieri è arrivato tardi", "sto andando in treno da Lecce a Bari, che leggo?", "un treno parte da Lecce per Bari a 100 km/h, quando arriva?",
                           "ho perso l'ombrello sul treno da Lecce a Bari", "multa sul treno da Lecce a Bari, la devo pagare?", "chi guidava il primo treno da Lecce a Bari?", "quante carrozze ha il treno da Lecce a Bari?", "sul treno da Lecce a Bari si mangia?", "perché il treno da Lecce a Bari è fermo?", "la storia del treno da Lecce a Bari",
                           "scrivi a Ines che prendo il treno da Lecce a Bari domani", "treni da Lecce a Bari domani passando per Brindisi", "treni da Lecce a Bari e a Foggia domani", "avvisami quando parte il treno da Lecce a Bari", "treno da Lecce a Bari domani vicino a Ines", "treni da Lecce a Bari domani, di Ines Verdolini", "treno da Lecce dai Verdolini a Bari domani", "treno da Ines Verdolini a Bari domani") if (r := in_chat(f))]
ver(not storti, "wifi, incidenti, multe, una persona di mezzo: nessun orario", storti)
storti = [(f, r) for f, x in {"dimmi tutti i treni da Lecce a Bari domani": "1/1", "mi fai una lista dei treni da Lecce a Bari di domani?": "1/1", "sto cercando un treno da Lecce a Bari per sabato": "2/1", "io e Ines andiamo in treno da Lecce a Bari domani, che orari ci sono?": "1/1", "il 2 gennaio mia madre va da Lecce a Bari in treno, a che ora parte il primo?": "2/1",
                              "domani circolano i treni da Lecce a Bari?": "1/1", "un treno da Lecce a Bari domani per andare in ospedale da mia madre": "1/1", "un treno da Lecce a Bari il 2 gennaio e poi un albergo a Bari per due notti": "2/1", "un hotel a Bari e un treno da Lecce a Bari il 2 gennaio": "2/1", "vorrei un foglio sul desktop con gli orari dei treni da Lecce a Bari di domani": "1/1",
                              "senti ma se domani volessi andare da Lecce a Bari col treno a che ora ce ne sono?": "1/1", "treno da Lecce a Bari domani intorno alle 8, siamo in 3": "1/1"}.items() if (r := in_chat(f)) != (ANDATA, g(x))]
ver(not storti, "chi vuole il treno lo chiede in tanti modi, e l'orario c'e'", storti)
usciti = {in_chat(f"treni da {a.format(p=p)} a {b.format(p=p)} domani") for p in ("Ines", "Ines Verdolini", "fulvio verdolini", "Rosa", "mia zia Ines") for a, b in (("{p}", "Bari"), ("Lecce", "{p}"), ("Lecce di {p}", "Bari"), ("Lecce", "Bari da {p}"), ("casa di {p}", "Bari"), ("Lecce", "Bari vicino a {p}"), ("Lecce {p}", "Bari"), ("{p}", "{p}"))}
ver(usciti == {None}, "quaranta frasi con una persona al posto della citta', o accanto: non si apre niente", usciti)

# ---- 8. un testo enorme non ferma il server: il tempo del processore, non l'orologio
TANTISSIMI = pagina(*((str(10_000 + i), f"{i % 24:02d}:{i % 60:02d}", "23:59", "Regionale", SEMPRE) for i in range(500)))
for che, fai in (("una domanda", lambda: trova("treni da Lecce a Bari domani " + "x" * 300_000)), ("«treno» cinquantamila volte", lambda: trova("treno " * 50_000)), ("una pagina di sole lettere", lambda: T.leggi("a" * 300_000, g("1/1"))), ("righe aperte e mai chiuse", lambda: T.leggi("<tr" * 100_000, g("1/1"))),
                 ("righe senza niente dentro", lambda: T.leggi(BUONA + '<tr id="treno-7001">' * 15_000, g("4/1")) and None), ("note aperte e mai chiuse", lambda: T.leggi(BUONA.replace("Circola sempre</div>", "<strong>Da " * 27_000), g("1/1"))), ("una nota lunghissima", lambda: T.leggi(BUONA.replace("Circola sempre", "Circola " + "Sabato e " * 33_000), g("4/1")) and None),
                 ("i dati aperti e mai chiusi", lambda: T.leggi('<script type="application/ld+json">' * 8_571, g("1/1"))), ("i dati aperti tre milioni di caratteri", lambda: T.leggi('<script type="application/ld+json">' * 85_000, g("1/1"))),
                 *((f"un milione e mezzo di caratteri: {x[:34]}", lambda x=x: T.leggi(BUONA.split("</table>")[0] + x * (1_500_000 // len(x)), g("4/1")) and None) for x in ('<tr id="treno-7001"><strong>Da ', "<tr ", '<tr id="treno-', "</script>", '<script type="application/ld+json">{', '<tr id="treno-7001"><strong>Da Lecce a Bari: </strong>' + "<" * 800 + "</div>")),
                 ("un json senza fine", lambda: trova("treni da Lecce a Bari domani", pagina='<script type="application/ld+json">' + '{"a":[' * 50_000 + "</script>"))):
    prima = time.process_time()
    r = fai()
    ver(not r and time.process_time() - prima < 1, f"{che}: meno di un secondo", (r, time.process_time() - prima))
prima = time.process_time()
r = T.leggi(TANTISSIMI, g("1/1"))
ver(len(TANTISSIMI) > 300_000 and len(r) == 500 and time.process_time() - prima < 1, "una pagina con cinquecento treni: li legge tutti, in meno di un secondo", (len(TANTISSIMI), len(r), time.process_time() - prima))

# ---- col racconto accanto (31/12/2026): la pagina giusta non si apriva, e i treni li scriveva a memoria
B.ADESSO.set(datetime.datetime(2026, 12, 31, 12, 0))
for detto, cerca, atteso in (("domani mattina vado a Bari da mia madre che è malata, che treni ci sono da Lecce?", "che treni ci sono da Lecce domani mattina a Bari", (ANDATA, g("1/1"))),
                             ("domani vado a Bari a trovare mio figlio, che treni ci sono da Lecce?", "che treni ci sono da Lecce domani a Bari", (ANDATA, g("1/1"))),
                             ("train from Lecce to Bari the day after tomorrow", "train from Lecce to Bari January 2", (ANDATA, g("2/1"))), ("trains from Lecce to Bari on January 2nd", "", (ANDATA, g("2/1"))), ("trains from Lecce to Bari on the 2nd of January", "", (ANDATA, g("2/1"))),
                             ("train Lecce Bari 3 january", "", (ANDATA, g("3/1"))), ("treno Lecce Bari dopo domani", "treno da Lecce a Bari dopodomani", (ANDATA, g("2/1"))),
                             # quello che aggiunge non e' un racconto, e quella parola non si sa che cos'e': niente elenco
                             ("treno Lecce Bari domani, di mia zia Ines", "treno da Lecce a Bari domani", None), ("treno Lecce Bari Ines domani", "treno da Lecce a Bari domani", None), ("I may take 2 trains from Lecce to Bari tomorrow", "", None)):
    r = in_chat(detto, cerca)
    ver(r == atteso, f"ha scritto «{detto}»: {'nessun elenco' if atteso is None else ' > '.join(atteso[0]) + f' il {atteso[1]}'}", r)
    ver(not any(x in str(CHIESTE).lower() for x in ("madre", "malat", "figlio", "ines", "zia")), "... e di quello che ha raccontato al sito non arriva niente", CHIESTE)
B.ADESSO.set(None)

# ---- 6 bis. il prezzo: «da quanto parte» quella tratta, detto per quello che e' (31/12/2026)
ver(AL_PREZZO and all(re.fullmatch(r"https://www\.thetrainline\.com/it/orari-treni/[a-z0-9-]+", u) for u in AL_PREZZO) and not re.search(r"ines|fulvio|verdolini|paola|visita|chemio|concerto|madre|figlio", " ".join(AL_PREZZO)), "in tutta la prova al sito dei prezzi arrivano solo le due citta'", AL_PREZZO)
titolo = "<html><head><title>Treni Lecce - Bari da 12.30€ | Orari e biglietti</title></head></html>"
PREZZO[0] = titolo
r = trova("treni da Lecce a Bari domani")
fondo = r["elenco"].split("\n")[-1]
ver("parte da 12,30 €" in fondo and "NON c'è" in fondo and "venerdì 1 gennaio 2027" in fondo and "thetrainline.com/it/orari-treni/lecce-a-bari" in fondo and "12,30" not in r["testo"], "il prezzo piu' basso della tratta, e si dice che quello di quel giorno non c'e'", r)
for che, x in (("un'altra tratta", titolo.replace("Lecce", "Pisa")), ("senza prezzo", "<title>Treni Lecce - Bari</title>"), ("vuota", ""), ("il sito cade", ConnectionError("giu'"))):
    PREZZO[0] = x
    r = trova("treni da Lecce a Bari domani")
    ver(r and "€" not in r["elenco"] and "PREZZO" not in r["elenco"] and "I prezzi qui non ci sono" in r["testo"], f"{che}: gli orari restano, il prezzo non si inventa", r)

esci()
