"""«La prima volta che siamo liberi tutti e quattro per due ore di fila» (app/buchi_liberi.py), 2/1/2027. Persone e agende inventate."""
import time
from datetime import date, datetime, time as ora

from casa_finta import fine, ver

from app import buchi_liberi as B

OGGI = date(2027, 1, 2)


def dt(g, h=0, m=0, mese=1, anno=2027):
    return datetime(anno, mese, g, h, m)


def ev(inizio, fine_="", titolo="Impegno", *altro, uid=""):
    """Un evento: «20270111T090000» e' ora di Roma, «…Z» e' UTC, «20270112» un giorno intero; «;TZID=…:…» e' gia' scritto com'e'."""
    def riga(nome, x):
        return f"{nome}{x}" if x[0] == ";" else f"{nome};VALUE=DATE:{x}" if "T" not in x else f"{nome}:{x}" if x[-1] == "Z" else f"{nome};TZID=Europe/Rome:{x}"
    return "\r\n".join(["BEGIN:VEVENT", *([f"UID:{uid}"] if uid else []), riga("DTSTART", inizio), *([riga("DTEND", fine_)] if fine_ else []), f"SUMMARY:{titolo}", *altro, "END:VEVENT"])


def agenda(*eventi, nome=""):
    return "\r\n".join(["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Prova//IT", *([f"X-WR-CALNAME:{nome}"] if nome else []), *eventi, "END:VCALENDAR", ""])


def quali(ics, da=dt(1), a=dt(1, mese=2)):
    return [(i, f) for i, f, _t in B.impegni(ics, da, a)]


# ------------------------------------------------------------------ la richiesta vera, a voce
CHIEDE = ("allora con altre tre persone organizzo la festa di primavera del quartiere e ci dobbiamo vedere due ore mi sono fatta mandare le agende … quattro file ics uno è il mio mi trovi la prima volta che siamo liberi "
          "tutti e quattro per due ore di fila nella settimana da lunedì undici a venerdì quindici gennaio deve essere fra le nove e le diciotto e dall'una alle due si mangia quindi quell'ora lasciala libera…")
ELVIRA = agenda(ev("20260914T090000", "20260914T111500", "Corso di ceramica", "RRULE:FREQ=WEEKLY;BYDAY=MO;UNTIL=20270531T215959Z", uid="corso"), ev("20270114T103000", "20270114T123000", "Parrucchiera", "STATUS:CANCELLED", uid="parr"), nome="Elvira")
RENZO = agenda(ev("20270111T113000", "20270111T130000", "Riunione"), ev("20270114T124500", "20270114T140000", "Pranzo con Ada"))
GIADA = agenda(ev("20270111T140000Z", "20270111T153000Z", "Chiamata"), ev("20270114T090000", "20270114T103000", "Dentista"), nome="Giada")
TOMMASO = agenda(ev("20270112", "20270114", "Ferie"), nome="Tommaso")
FILE = {"C:/Casa/agende/elvira.ics": ELVIRA, "C:/Casa/agende/renzo.ics": RENZO, "C:/Casa/agende/giada.ics": GIADA, "C:/Casa/agende/tommaso.ics": TOMMASO}

r = B.capisci(CHIEDE, OGGI)
ver(r and (r["minuti"], r["da"], r["a"]) == (120, date(2027, 1, 11), date(2027, 1, 15)), "la richiesta a voce: due ore, dall'11 al 15 gennaio", r)
ver(r["dalle"] == ora(9) and r["alle"] == ora(18) and r["pause"] == [(ora(13), ora(14))], "fra le nove e le diciotto, e dall'una alle due si mangia", r)
ver(r["giorni"] == {0, 1, 2, 3, 4} and not r["tutte"] and not r["scelto"], "vuole solo la prima, e non c'è niente da scegliere per lui", r)
b = B.buchi({"Elvira": ELVIRA, "Renzo": RENZO, "Giada": GIADA, "Tommaso": TOMMASO}, r)
ver(b["primo"] == (dt(14, 10, 30), dt(14, 12, 30)), "giovedì 14 gennaio, 10:30-12:30", b["primo"])
ver(b["tutti"] == [(dt(14, 10, 30), dt(14, 12, 45)), (dt(14, 14), dt(14, 18)), (dt(15, 9), dt(15, 13)), (dt(15, 14), dt(15, 18))], "gli spazi interi, con la pausa in mezzo", b["tutti"])
ver([x["giorno"].day for x in b["perche"]] == [11, 12, 13, 14] and [c[0] for c in b["perche"][0]["chi"]] == ["Elvira", "Renzo", "Giada"] and [c[0] for c in b["perche"][1]["chi"]] == ["Tommaso"], "chi blocca i giorni prima", b["perche"])
n = B.nota(FILE, CHIEDE, OGGI)
ver(n.startswith("\n\nORE LIBERE IN COMUNE, gia' contate da un programma (impegni che tornano, ferie, annullati e fusi orari compresi): usa queste, non rifare il conto."), "la nota comincia così", n[:200])
ver("giovedì 14 gennaio 2027, dalle 10:30 alle 12:30" in n and "- venerdì 15 gennaio 2027, dalle 9:00 alle 13:00" in n, "la prima ora e le altre", n)
ver("\nDTSTART;TZID=Europe/Rome:20270114T103000\nDTEND;TZID=Europe/Rome:20270114T123000" in n, "le righe per il file .ics", n)
ver("lunedì 11 gennaio 2027: Elvira 9:00-11:15 «Corso di ceramica»; renzo 11:30-13:00 «Riunione»; Giada 15:00-16:30 «Chiamata»" in n and "mercoledì 13 gennaio 2027: Tommaso tutto il giorno «Ferie»" in n, "chi blocca, una riga per giorno; senza X-WR-CALNAME vale il nome del file", n)
ver("Parrucchiera" not in n and "ATTENZIONE" not in n and "non l'ha detto l'utente" not in n, "l'annullato non c'è, e niente avvisi a vuoto", n)
ver("ATTENZIONE: l'utente parla di 4 agende, e qui ce ne sono 3" in B.nota(dict(list(FILE.items())[:3]), CHIEDE, OGGI), "ne ha lette tre su quattro: lo dice")

# ------------------------------------------------------------------ gli impegni di un file
ver(quali(ELVIRA) == [(dt(g, 9), dt(g, 11, 15)) for g in (4, 11, 18, 25)], "il corso torna ogni lunedì, l'annullato no", quali(ELVIRA))
ver(quali(ELVIRA, dt(24, mese=5), dt(30, mese=6)) == [(dt(24, 9, mese=5), dt(24, 11, 15, mese=5)), (dt(31, 9, mese=5), dt(31, 11, 15, mese=5))], "fino a maggio compreso, e poi basta")
ver(quali(GIADA)[0] == (dt(11, 15), dt(11, 16, 30)), "le 14:00Z di gennaio sono le 15:00 a Roma", quali(GIADA))
ver(quali(agenda(ev("20270712T140000Z", "20270712T150000Z")), dt(1, mese=7), dt(1, mese=8)) == [(dt(12, 16, mese=7), dt(12, 17, mese=7))], "e a luglio le 16:00")
ver(quali(TOMMASO) == [(dt(12), dt(14))], "due giorni interi: la fine scritta è esclusa", quali(TOMMASO))
ver(quali(agenda(ev("20270112", "20270112"), ev("20270120"))) == [(dt(12), dt(13)), (dt(20), dt(21))], "un giorno intero con la fine sbagliata, o senza")
LEGALE = agenda(ev("20270322T090000", "20270322T100000", "Yoga", "RRULE:FREQ=WEEKLY;COUNT=3"))
ver([i.hour for i, _f in quali(LEGALE, dt(1, mese=3), dt(1, mese=5))] == [9, 9, 9], "le nove restano le nove anche dopo l'ora legale", quali(LEGALE, dt(1, mese=3), dt(1, mese=5)))
NY = agenda(ev(";TZID=America/New_York:20270308T090000", ";TZID=America/New_York:20270308T100000", "Call", "RRULE:FREQ=WEEKLY;COUNT=4"))
ver([i.hour for i, _f in quali(NY, dt(1, mese=3), dt(1, mese=5))] == [15, 14, 14, 15], "le nove di New York: là l'ora cambia due settimane prima", quali(NY, dt(1, mese=3), dt(1, mese=5)))
STRANI = agenda(ev(';TZID="(UTC+01:00) Amsterdam, Roma":20270111T090000', ';TZID="(UTC+01:00) Amsterdam, Roma":20270111T100000'), ev(";TZID=GMT Standard Time:20270112T090000", ";TZID=GMT Standard Time:20270112T100000"),
                ev(";TZID=/citadel.org/20210210_1/Asia/Tokyo:20270113T180000", ";TZID=/citadel.org/20210210_1/Asia/Tokyo:20270113T190000"), ev(":20270114T090000", ":20270114T100000"), ev(";TZID=../../segreto:20270115T090000", ";TZID=../../segreto:20270115T100000"))
ver([i for i, _f in quali(STRANI)] == [dt(11, 9), dt(12, 10), dt(13, 10), dt(14, 9), dt(15, 9)], "i fusi di Outlook, quelli col prefisso, l'ora senza fuso e quello che non esiste", quali(STRANI))
PIEGATA = agenda(ev("20270111T090000", "", "Riunione con il comi\r\n tato di quar\r\n\ttiere\\, in sala", "DURATION:PT1H30M", "BEGIN:VALARM", "TRIGGER:-PT15M", "DURATION:PT9H", "END:VALARM"))
ver(B.impegni(PIEGATA, dt(1), dt(31)) == [(dt(11, 9), dt(11, 10, 30), "Riunione con il comitato di quartiere, in sala")], "righe piegate, DURATION, e quella dell'avviso non conta", B.impegni(PIEGATA, dt(1), dt(31)))


def giorni(regola, inizio="20270104T090000", altro=(), da=dt(1), a=dt(1, mese=3)):
    return [(i.month, i.day) for i, _f in quali(agenda(ev(inizio, inizio[:9] + "100000", "X", "RRULE:" + regola, *altro)), da, a)]


ver(giorni("FREQ=DAILY;INTERVAL=3;COUNT=4") == [(1, 4), (1, 7), (1, 10), (1, 13)], "ogni tre giorni, quattro volte")
ver(giorni("FREQ=DAILY;BYDAY=MO,TU,WE,TH,FR;UNTIL=20270112") == [(1, g) for g in (4, 5, 6, 7, 8, 11, 12)], "ogni giorno di lavoro, fino al 12 compreso")
ver(giorni("FREQ=WEEKLY;INTERVAL=2;BYDAY=MO,WE;COUNT=5") == [(1, 4), (1, 6), (1, 18), (1, 20), (2, 1)], "una settimana sì e una no", giorni("FREQ=WEEKLY;INTERVAL=2;BYDAY=MO,WE;COUNT=5"))
ver(giorni("FREQ=MONTHLY;BYDAY=1MO") == [(1, 4), (2, 1)] and giorni("FREQ=MONTHLY;BYDAY=-1FR", "20270129T090000") == [(1, 29), (2, 26)], "il primo lunedì e l'ultimo venerdì del mese")
ver(giorni("FREQ=MONTHLY;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-1", "20270129T090000") == [(1, 29), (2, 26)], "l'ultimo giorno lavorativo, come lo scrive Outlook")
ver(giorni("FREQ=MONTHLY", "20270131T090000", a=dt(1, mese=6)) == [(1, 31), (3, 31), (5, 31)] and giorni("FREQ=MONTHLY;BYMONTHDAY=-1", "20270131T090000") == [(1, 31), (2, 28)], "il 31 salta i mesi corti, l'ultimo del mese no")
ver(giorni("FREQ=YEARLY", "20150120T090000") == [(1, 20)] and giorni("FREQ=YEARLY;BYMONTH=2;BYDAY=2SU", "20200209T090000") == [(2, 14)], "ogni anno, anche cominciato nel 2015")
ver(len(giorni("FREQ=DAILY", "20100101T090000")) == 59 and giorni("FREQ=DAILY;COUNT=6213", "20100101T090000") == [(1, g) for g in (1, 2, 3, 4)], "ogni giorno dal 2010: le volte già passate si contano, e non finiscono il tetto", giorni("FREQ=DAILY;COUNT=6213", "20100101T090000"))
ver(giorni("FREQ=WEEKLY;BYDAY=TU,TH;COUNT=8", "20261224T090000") == [(1, 5), (1, 7), (1, 12), (1, 14), (1, 19)], "COUNT cominciato a metà settimana, l'anno prima", giorni("FREQ=WEEKLY;BYDAY=TU,TH;COUNT=8", "20261224T090000"))
ver(giorni("FREQ=WEEKLY", altro=("EXDATE;TZID=Europe/Rome:20270111T090000,20270118T090000", "EXDATE:20270125T080000Z", "RDATE;TZID=Europe/Rome:20270113T090000"), a=dt(10, mese=2)) == [(1, 4), (1, 13), (2, 1), (2, 8)], "EXDATE, anche in UTC, e RDATE")
SPOSTATO = agenda(ev("20270104T090000", "20270104T100000", "Coro", "RRULE:FREQ=WEEKLY;COUNT=4", uid="coro"), ev("20270112T170000", "20270112T180000", "Coro", "RECURRENCE-ID;TZID=Europe/Rome:20270111T090000", uid="coro"),
                  ev("20270118T090000", "20270118T100000", "Coro", "RECURRENCE-ID:20270118T080000Z", "STATUS:CANCELLED", uid="coro"))
ver([i for i, _f in quali(SPOSTATO)] == [dt(4, 9), dt(12, 17), dt(25, 9)], "una volta spostata e una annullata", quali(SPOSTATO))
ver(quali(agenda(ev("20270111T090000", "20270111T100000", "Libero", "TRANSP:TRANSPARENT"))) == [], "segnato «disponibile»: non occupa")
VERSIONI = agenda(ev("20270111T090000", "20270111T100000", "Cena", "SEQUENCE:0", uid="a"), ev("20270112T090000", "20270112T100000", "Cena", "SEQUENCE:2", uid="a"), ev("20270113T090000", "20270113T100000", "Uno", uid="b"), ev("20270114T090000", "20270114T100000", "Due", uid="b"))
ver([i.day for i, _f in quali(VERSIONI)] == [12, 13, 14], "lo stesso evento mandato due volte: vale l'ultimo; due eventi con lo stesso UID restano due", quali(VERSIONI))
ver(quali(agenda(ev("20270110T220000", "20270112T080000")), dt(11), dt(12)) == [(dt(10, 22), dt(12, 8))] and quali(agenda(ev("20270111T090000", "20270111T100000")), dt(11, 10), dt(12)) == [], "un impegno lungo che tocca l'intervallo, e uno che finisce proprio lì")

# ------------------------------------------------------------------ che cosa ha chiesto
C = lambda q: B.capisci(q, OGGI) or {}   # noqa: E731
for q, minuti in (("quando siamo liberi tutti per un'ora e mezza?", 90), ("trova mezz'ora in cui siamo liberi tutti", 30), ("trovami tre quarti d'ora in cui siamo tutti liberi", 45), ("uno slot di 90 minuti in comune, trovalo", 90),
                  ("quando possiamo vederci tutti per un paio d'ore?", 120), ("quando siamo liberi tutti per due ore, con mezz'ora di viaggio prima?", 120)):
    ver(C(q).get("minuti") == minuti and "quanto dura" not in C(q)["scelto"], f"{minuti} minuti: «{q}»", C(q))
r = C("quando siamo liberi tutti?")
ver(r["minuti"] == 60 and "un'ora" in r["scelto"] and "9:00 alle 18:00" in r["scelto"] and "due settimane" in r["scelto"] and r["giorni"] == {0, 1, 2, 3, 4} and r["tutte"] and r["da"] == date(2027, 1, 3), "quello che non ha detto si sceglie, e si dice", r)
for q, da, a in (("la settimana prossima", 4, 10), ("tra il 12 e il 20", 12, 20), ("dall'11 al 15", 11, 15), ("il 14 gennaio", 14, 14), ("entro venerdì", 3, 8), ("la settimana dell'11 gennaio", 11, 17), ("fra due settimane", 11, 17), ("a gennaio", 2, 31), ("nei prossimi dieci giorni", 3, 12),
                 ("dal 12/1 al 20/1/2027", 12, 20), ("giovedì o venerdì", 7, 8)):
    r = C(f"trova un'ora in cui siamo liberi tutti {q}")
    ver(r and (r["da"], r["a"]) == (date(2027, 1, da), date(2027, 1, a)), f"i giorni: «{q}»", r)
r = B.capisci("quando siamo liberi tutti dal 28 al 3?", date(2027, 12, 20))
ver((r["da"], r["a"]) == (date(2027, 12, 28), date(2028, 1, 3)), "a cavallo dell'anno", r)
for q, dalle, alle, pause in (("dopo le cinque", ora(17), ora(22), []), ("di mattina", ora(9), ora(13), []), ("di pomeriggio", ora(14), ora(18), []), ("dalle due alle sei", ora(14), ora(18), []), ("fra le 9:30 e le 17, pausa pranzo", ora(9, 30), ora(17), [(ora(13), ora(14))]),
                              ("dalle 9 alle 18 pausa pranzo dalle 12:30 alle 13:30", ora(9), ora(18), [(ora(12, 30), ora(13, 30))]), ("dalle 9 alle 12 o dalle 15 alle 19", ora(9), ora(19), [(ora(12), ora(15))]), ("non prima delle 10 e non oltre le 17", ora(10), ora(17), []),
                              ("dalle otto alle undici di sera", ora(20), ora(23), []), ("tra le nove e diciotto", ora(9), ora(18), [])):
    r = C(f"trova un'ora in cui siamo liberi tutti la settimana prossima {q}")
    ver(r and (r["dalle"], r["alle"], r["pause"]) == (dalle, alle, pause), f"le ore: «{q}»", r)
ver(C("quando siamo liberi tutti la settimana prossima tranne il venerdì, anche il sabato?")["giorni"] == {0, 1, 2, 3, 5} and C("quando siamo liberi un giovedì di gennaio?")["giorni"] == {3}, "tranne il venerdì, anche il sabato, un giovedì")
r = C("quando siamo liberi tutti la settimana prossima, niente lunedì, da mercoledì in poi?")
ver(r["giorni"] == {1, 2, 3, 4} and r["da"] == date(2027, 1, 6), "niente lunedì, e da mercoledì in poi", r)
ver(C("quando siamo liberi tutti domani o lunedì 11?").get("da") and C("quando siamo liberi tutti domani o dopodomani?")["a"] == date(2027, 1, 4), "domani o dopodomani")
r = C("trova due ore in cui siamo liberi tutti, la festa è sabato 20 marzo")
ver(r["a"] == date(2027, 3, 19) and "20 marzo" in r["scelto"], "il giorno della festa non è quello in cui vedersi", r)
ver(C("trovami un giorno intero in cui siamo liberi tutti a febbraio")["minuti"] == 540, "un giorno intero")
for q, dalle, alle, pause in (("un'ora e mezza la mattina, non prima delle 10", ora(10), ora(13), []), ("il pomeriggio, entro le 16", ora(14), ora(16), []), ("a pranzo", ora(12), ora(15), []), ("per una cena di due ore", ora(19), ora(23), []), ("per pranzo", ora(12), ora(15), []),
                              ("una sera per una cena di due ore", ora(19), ora(23), []), ("dopo cena", ora(9), ora(18), []), ("dalle 9 alle 18, a pranzo no", ora(9), ora(18), None), ("pausa pranzo esclusa", ora(9), ora(18), None), ("non prima delle 10", ora(10), ora(18), []), ("la mattina o il pomeriggio, dopo le 11", ora(11), ora(18), [])):
    c = B.capisci(f"Quando siamo liberi tutti e due la settimana prossima {q}? Guarda le agende", date(2027, 1, 2))
    ver(c and (c["dalle"], c["alle"]) == (dalle, alle) and (pause is None or c["pause"] == pause), f"l'orario: «{q}»", c)
for q in ("che impegni ho domani?", "sposta la riunione", "sposta la riunione di giovedì alle 15", "quanti posti liberi ci sono?", "aggiungi al calendario la cena di sabato", "quando è la riunione?", "sono un libero professionista: quando pago le tasse?", "guarda se sono libero domani alle 15",
          "quando possiamo vedere il film?", "dimmi quando non sono libero", "lasciami libera la mattina di giovedì", "metti la riunione per le 15 e dimmi se è libero",
          "quando la roba torna scrivi il codice, e che rimetta l'attrezzo libero", "quanti giga sono liberi sul disco? dimmi quando finiscono", ""):
    ver(B.capisci(q, OGGI) is None and B.nota(FILE, q, OGGI) == "", f"non è questa richiesta: «{q}»", B.capisci(q, OGGI))
ver(B.nota({"C:/Casa/spesa.txt": "pane, latte"}, CHIEDE, OGGI) == "" and B.nota({}, CHIEDE, OGGI) == "", "senza agende non dice niente")

# ------------------------------------------------------------------ quando non c'e', e quando c'e' un dubbio
PIENA = agenda(ev("20270111T080000", "20270111T200000", "Trasloco", "RRULE:FREQ=DAILY;COUNT=4"), ev("20270115T080000", "20270115T130000", "Visita"), nome="Elvira")
CORTA = agenda(ev("20270115T150000", "20270115T190000", "Turno"), nome="Renzo")
n = B.nota({"a.ics": PIENA, "b.ics": CORTA}, CHIEDE.replace("quattro", "due"), OGGI)
ver("NESSUNA ORA VA BENE A TUTTI" in n and "Le due migliori, con chi manca:" in n and "dalle 9:00 alle 11:00: manca Elvira" in n and "DTSTART" not in n, "nessun buco: lo dice, coi due migliori e chi manca", n)
ver("un'ora libera per tutti non c'e'" in B.sbagliato(n, agenda(ev("20270115T140000", "20270115T160000"))), "e se l'AI crea lo stesso l'evento, prima si chiede")
r = {"minuti": 60, "da": date(2027, 1, 11), "a": date(2027, 1, 11), "dalle": ora(9), "alle": ora(12), "pause": [], "giorni": {0}}
ver(B.buchi({"Elvira": agenda(ev("20270111T090000", "20270111T102930"))}, r)["primo"] == (dt(11, 10, 30), dt(11, 11, 30)), "finisce alle 10:29 e mezzo: si parte alle 10:30")
ver("segnato come disponibile" in str(B.buchi({"Elvira": agenda(ev("20270111", "20270112", "Ferie", "TRANSP:TRANSPARENT"))}, r)["attenti"]) and "non dice quanto dura" in str(B.buchi({"Elvira": agenda(ev("20270111T091500", "", "Idraulico"))}, r)["attenti"]), "ferie segnate «disponibile», e un impegno senza la fine: si dicono")
ver("non e' arrivato tutto" in str(B.buchi({"Elvira": ELVIRA[:-40]}, r)["attenti"]) and "«Turni»" in str(B.buchi({"Elvira": agenda(ev("20270101T090000", "20270101T100000", "Turni", "RRULE:FREQ=HOURLY;INTERVAL=36"))}, r)["attenti"]), "un file tagliato e una regola che non si sa contare: si dicono")
r = {**r, "dalle": ora(21), "alle": ora(0), "minuti": 120}
ver(B.buchi({"Elvira": agenda(ev("20270111T210000", "20270111T213000"))}, r)["tutti"] == [(dt(11, 21, 30), dt(12))], "fino a mezzanotte")
n = B.nota({"x/casa.ics": agenda(nome="Calendario"), "x/lavoro.ics": agenda(ev("20270106T090000", "20270106T100000"), nome="Calendario")}, "quando siamo liberi tutti mercoledì?", OGGI)
ver("Calendario (casa), Calendario (lavoro)" in n and "non c'e' nessun evento" in n and "giorno di festa" in n, "due agende con lo stesso nome, una vuota, e il 6 gennaio è festa", n)
ver("Agende contate: 1 (Giada)" in B.nota(FILE, "quando è libera Giada giovedì 14 gennaio?", OGGI), "chiede solo di Giada: le altre non contano")

# ------------------------------------------------------------------ l'evento creato dall'AI
NOTA = B.nota(FILE, CHIEDE, OGGI)
ver(B.sbagliato(NOTA, agenda(ev("20270114T103000", "20270114T123000", "Incontro"))) == "" and B.sbagliato(NOTA, agenda(ev("20270114T093000Z", "20270114T113000Z", "Incontro"))) == "", "l'evento giusto, anche scritto in UTC")
e = B.sbagliato(NOTA, agenda(ev("20270112T100000", "20270112T120000", "Incontro")))
ver("non e' fra quelle libere" in e and "giovedì 14 gennaio 2027, dalle 10:30 alle 12:30" in e and "20270114T103000" in e, "martedì Tommaso è in ferie", e)
ver("non e' la prima" in B.sbagliato(NOTA, agenda(ev("20270115T090000", "20270115T110000"))) and "non dura" in B.sbagliato(NOTA, agenda(ev("20270114T103000", "20270114T113000"))) and "giorno intero" in B.sbagliato(NOTA, agenda(ev("20270114"))), "libera ma non la prima, troppo corta, senza ora")
TUTTE = B.nota(FILE, CHIEDE.replace("la prima volta che", "quando"), OGGI)
ver("Le vuole tutte" in TUTTE and B.sbagliato(TUTTE, agenda(ev("20270115T150000", "20270115T170000"))) == "" and B.sbagliato(TUTTE, agenda(ev("20270112T150000", "20270112T170000"))), "le vuole tutte: ne può scegliere una qualunque, ma libera", TUTTE)
ver(B.sbagliato(NOTA, agenda(ev("20270112T100000", "20270112T120000"), ev("20270113T100000", "20270113T120000"))) == "" and B.sbagliato("", agenda(ev("20270112T100000", "20270112T120000"))) == "" and B.sbagliato(NOTA, "pane") == "" and B.sbagliato(NOTA[:400], agenda(ev("20270112T100000", "20270112T120000"))) == "", "più eventi, niente nota, una nota tagliata, niente agenda: zitto")

# ------------------------------------------------------------------ file ostili e testi enormi
OSTILI = {"INTERVAL=0": "FREQ=DAILY;INTERVAL=0", "COUNT enorme": "FREQ=DAILY;COUNT=999999999999", "mai": "FREQ=MONTHLY;BYMONTHDAY=31;BYMONTH=2", "INTERVAL enorme": "FREQ=YEARLY;INTERVAL=999999999", "secondi": "FREQ=SECONDLY", "a caso": "FREQ=;;=;BYDAY=99XX,,;UNTIL=ieri"}
t0 = time.process_time()
for nome, regola in OSTILI.items():
    for inizio in ("16010101T090000", "20270104T090000", "89991231T235900"):
        quali(agenda(ev(inizio, "", "X", "DURATION:P9999W", "RRULE:" + regola)))
ver(time.process_time() - t0 < 2, "regole che non finiscono, che non tornano mai o scritte a caso", time.process_time() - t0)
tanti = agenda(*(f"BEGIN:VEVENT\r\nDTSTART:20000101T{k % 24:02d}0000\r\nRRULE:FREQ=DAILY;BYMONTH=2;COUNT=99999\r\nEND:VEVENT" for k in range(25_000)))
t0 = time.process_time()
b = B.buchi({f"p{k}": tanti for k in range(3)}, {**r, "a": date(2027, 1, 31), "giorni": set(range(7))})
ver(time.process_time() - t0 < 15 and b["attenti"], "tre file da venticinquemila eventi che tornano: ha un tetto, e lo dice", (time.process_time() - t0, b["attenti"][:3]))
print(f"     tre file enormi: {time.process_time() - t0:.2f} s")
for nome, testo in {"una riga": "A" * 200_000, "virgolette": "BEGIN:VEVENT\nDTSTART;X=\"" + '":;' * 70_000, "a capo": "\n " * 100_000, "BEGIN": "BEGIN:VEVENT\n" * 15_000, "date": "BEGIN:VEVENT\nDTSTART:20270111T090000\nEXDATE:" + "20270111T090000," * 12_000, "BYDAY": "BEGIN:VEVENT\nDTSTART:20270111T090000\nRRULE:FREQ=WEEKLY;BYDAY=" + "MO," * 60_000}.items():
    t0 = time.process_time()
    B.impegni(testo, dt(1), dt(31))
    B.nota({"a.ics": testo}, CHIEDE, OGGI)
    B.sbagliato(NOTA, testo)
    ver(time.process_time() - t0 < 1.5, f"un file enorme: {nome}", time.process_time() - t0)
for nome, pezzo in {"parole": "parola ", "liberi": "quando siamo liberi tutti ", "giorni": "da lunedì undici a ", "ore": "dalle nove alle ", "una parola": "a", "numeri": "1", "apostrofi": "l'", "spazi": " ", "due ore": "due ore e ", "settimane": "la prima settimana di "}.items():
    t0 = time.process_time()
    B.nota({"a.ics": GIADA}, "quando siamo liberi tutti " + pezzo * (200_000 // len(pezzo)), OGGI)
    ver(time.process_time() - t0 < 1, f"una richiesta enorme: {nome}", time.process_time() - t0)

# ---- la richiesta intera: l'AI sceglie l'ora a occhio, l'app la ferma e le dice quella giusta
from casa_finta import DOWN, F, SC, jack, pulita  # noqa: E402

pulita()
(DOWN / "agende").mkdir(parents=True, exist_ok=True)
for n_, t_ in FILE.items():
    (DOWN / "agende" / n_.rsplit("/", 1)[1]).write_bytes(t_.encode("utf-8"))
ICS = "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Jack//IT\r\nBEGIN:VEVENT\r\nUID:festa@jack\r\nDTSTAMP:20270101T080000Z\r\nDTSTART;TZID=Europe/Rome:%s00\r\nDTEND;TZID=Europe/Rome:%s00\r\nSUMMARY:Riunione festa di primavera in biblioteca\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
F._VERE["download"] = DOWN
leggile = ("pc_file_leggi", {"azione": "leggi", "cartella": "Download/agende", "file": [n_.rsplit("/", 1)[1] for n_ in FILE]})
scrivilo = lambda da, a: ("pc_file_cambia", {"azione": "scrivi", "file": "Desktop/riunione.ics", "testo": ICS % (da, a)})  # noqa: E731
nota_vera = B.nota
B.nota = lambda testi, chiesto, oggi: nota_vera(testi, chiesto, OGGI)   # la prova vale anche fra un anno
r, volte = jack(CHIEDE.replace("…", "sono nei download nella cartella agende"), [leggile], [scrivilo("20270112T1400", "20270112T1600")], [scrivilo("20270114T1030", "20270114T1230")], "La prima volta è giovedì 14 gennaio, dalle 10:30 alle 12:30. Il file è sul desktop.")
s_ = str(volte)
ver("ORE LIBERE" in s_.upper() or "LA PRIMA ORA BUONA" in s_, "il conto è sotto alle agende", s_[-1500:])
ver("NON SCRITTO ANCORA" in s_ and "20270114T103000" in s_, "l'ora sbagliata non si scrive", s_[-1500:])
f_ = next(iter(SC.glob("*.ics")), None)
ver(f_ and "20270114T1030" in f_.read_text("utf-8") and len(list(SC.glob("*.ics"))) == 1, "nel file c'è l'ora giusta", [p.name for p in SC.iterdir()])
ver("14 gennaio" in r["reply"], "e la risposta la dice", r["reply"])
ver(B.fermo({}, {"testo": ICS % ("20270112T1400", "20270112T1600")}) == "", "senza il conto non si ferma niente")
st = {"ore_libere": NOTA}
ver([bool(B.fermo(st, {"testo": ICS % (x, y)})) for x, y in (("20270112T1400", "20270112T1600"), ("20270112T1400", "20270112T1600"), ("20270113T1400", "20270113T1600"), ("20270111T1400", "20270111T1600"))] == [True, False, True, False], "la stessa ripetuta passa, e dopo due volte basta")
# ---- «trova una sera per una cena», coi calendari di tutti (2/1/2027)
for q, si in (("Trova una sera per una cena con Ada e Ugo, i calendari sono nei Download", 1), ("trovaci una sera per cenare tutti insieme, le agende sono nella cartella agende", 1), ("troviamo un pomeriggio per vederci, i tre calendari sono sul desktop", 1), ("Trova un giorno per la riunione guardando le agende di tutti", 1),
              ("ci serve una sera per la cena di classe: i calendari sono in agende, nei Documenti", 1), ("trova una data per la riunione: c'è il calendario di Ada e quello di Ugo nei Documenti", 1), ("trova una ricetta per una cena", 0), ("trova un ristorante per la sera di sabato", 0), ("trova una data per il matrimonio dei miei", 0),
              ("guarda il mio calendario e dimmi che faccio sabato", 0), ("cerca una sera in cui c'è il concerto nel calendario", 0), ("trova una sera per una cena fuori", 0), ("stampa i calendari e trova una ricetta per la cena", 0)):
    ver(bool(B.capisci(q, date(2027, 1, 2))) is bool(si), f"{'si cerca' if si else 'e un altra cosa'}: {q}")
fine()
