"""Ogni modo di dire «sopra 140» e un periodo, in sei lingue, e le condizioni che nella tabella non ci sono (26/12/2026): il numero giusto, contato a parte, o il silenzio. Mai un numero sbagliato."""
import collections
import datetime
import os
import pathlib
import re
import sys
import tempfile
from fractions import Fraction

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_PC_DATI=tempfile.mkdtemp())
from app import medie as M  # noqa: E402

D, OGGI, esiti = datetime.date, datetime.date(2026, 12, 25), []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:900]}"))


# ---- le soglie
V = [120, 135, 140, 140, 142, 151, 128, 139, 160]
TESTO = "Pressione\nData | Massima\n" + "\n".join(f"{g}/12/2026 | {v}" for g, v in zip(range(1, 10), V))
gt, ge, lt, le = (lambda n: lambda v: v > n), (lambda n: lambda v: v >= n), (lambda n: lambda v: v < n), (lambda n: lambda v: v <= n)
fra = lambda a, b: (lambda v: a <= v <= b)  # noqa: E731
eq = lambda n: (lambda v: v == n)  # noqa: E731
# None = non si puo' dire con un numero solo: deve tacere
SOGLIE = {
    "it": [("Quante volte la massima è stata {}?", [
        ("sopra 140", gt(140)), ("oltre 140", gt(140)), ("oltre i 140", gt(140)), ("più di 140", gt(140)), ("superiore a 140", gt(140)), ("maggiore di 140", gt(140)), ("più alta di 140", gt(140)), ("al di sopra di 140", gt(140)), ("al di sopra dei 140", gt(140)), ("sopra ai 140", gt(140)), ("sopra quota 140", gt(140)),
        ("almeno 140", ge(140)), ("almeno a 140", ge(140)), ("non meno di 140", ge(140)), ("da 140 in su", ge(140)), ("140 o più", ge(140)), ("di 140 o più", ge(140)), ("pari o superiore a 140", ge(140)), ("maggiore o uguale a 140", ge(140)), ("uguale o superiore a 140", ge(140)), ("superiore o uguale a 140", ge(140)), ("dai 140 in su", ge(140)), ("140 e oltre", ge(140)), ("minimo 140", ge(140)),
        ("sotto 140", lt(140)), ("sotto i 140", lt(140)), ("meno di 140", lt(140)), ("inferiore a 140", lt(140)), ("minore di 140", lt(140)), ("più bassa di 140", lt(140)), ("al di sotto di 140", lt(140)), ("sotto ai 140", lt(140)),
        ("al massimo 140", le(140)), ("al massimo a 140", le(140)), ("non più di 140", le(140)), ("fino a 140", le(140)), ("da 140 in giù", le(140)), ("140 o meno", le(140)), ("minore o uguale a 140", le(140)), ("pari o inferiore a 140", le(140)), ("non oltre 140", le(140)), ("non superiore a 140", le(140)), ("massimo 140", le(140)), ("entro i 140", le(140)),
        ("tra 130 e 140", fra(130, 140)), ("fra 130 e 140", fra(130, 140)), ("tra i 130 e i 140", fra(130, 140)), ("compresa tra 130 e 140", fra(130, 140)), ("da 130 a 140", fra(130, 140)), ("tra 140 e 130", fra(130, 140)), ("sopra 130 e sotto 140", lambda v: 130 < v < 140), ("sopra 130 ma sotto 140", lambda v: 130 < v < 140), ("più di 130 e meno di 140", lambda v: 130 < v < 140), ("sopra 150 o sotto 130", lambda v: v > 150 or v < 130), ("sotto 130 oppure sopra 150", lambda v: v > 150 or v < 130),
        ("esattamente 140", eq(140)), ("uguale a 140", eq(140)), ("pari a 140", eq(140)), ("140 precisa", eq(140)), ("di 140", eq(140)), ("diversa da 140", lambda v: v != 140), ("circa 140", None), ("intorno a 140", None), ("sui 140", None), ("vicina a 140", None), ("quasi 140", None), ("poco sopra 140", None), ("molto sopra 140", None), ("appena sopra 140", None),
        ("sopra 140 mmHg", gt(140)), ("sopra 140,5", gt(140.5)), ("sopra i 139", gt(139)), ("> 140", gt(140)), (">140", gt(140)), (">= 140", ge(140)), ("≥ 140", ge(140)), ("< 140", lt(140)), ("<= 140", le(140)), ("sopra i centoquaranta", gt(140)), ("sopra centoquaranta", gt(140)), ("10 punti sopra 140", None), ("sopra il 140", gt(140)), ("sopra la media", None), ("sopra la soglia di 140", gt(140)), ("sopra il limite di 140", gt(140))]),
        ("Quante volte la massima {}?", [("ha superato 140", gt(140)), ("ha superato i 140", gt(140)), ("supera 140", gt(140)), ("non ha superato 140", le(140)), ("non ha superato i 140", le(140)), ("non supera i 140", le(140)), ("ha passato i 140", gt(140)), ("è andata oltre 140", gt(140)), ("è andata sopra i 140", gt(140)), ("è salita sopra 140", gt(140)), ("è scesa sotto 140", lt(140)), ("non è scesa sotto 140", ge(140)), ("ha raggiunto 140", ge(140)),
            ("ha raggiunto i 140", ge(140)), ("è arrivata a 140", ge(140)), ("non è arrivata a 140", lt(140)), ("non ha raggiunto i 140", lt(140)), ("è rimasta sotto 140", lt(140)), ("è rimasta sotto i 140", lt(140)), ("non era sopra 140", le(140)), ("ha toccato i 140", None), ("ha sfiorato i 140", None), ("ha sforato i 140", gt(140))])],
    "en": [("How many times was the massima {}?", [("above 140", gt(140)), ("over 140", gt(140)), ("more than 140", gt(140)), ("higher than 140", gt(140)), ("greater than 140", gt(140)), ("at least 140", ge(140)), ("140 or more", ge(140)), ("140 or higher", ge(140)), ("140 or above", ge(140)), ("no less than 140", ge(140)), ("greater than or equal to 140", ge(140)), ("below 140", lt(140)), ("under 140", lt(140)), ("less than 140", lt(140)),
        ("lower than 140", lt(140)), ("at most 140", le(140)), ("no more than 140", le(140)), ("140 or less", le(140)), ("140 or lower", le(140)), ("up to 140", le(140)), ("between 130 and 140", fra(130, 140)), ("not above 140", le(140)), ("not over 140", le(140)), ("exactly 140", eq(140)), ("around 140", None), ("about 140", None), ("above 130 and below 140", lambda v: 130 < v < 140), ("above 150 or below 130", lambda v: v > 150 or v < 130), ("equal to 140", eq(140)), ("just over 140", None), ("well above 140", None)])],
    "de": [("Wie oft war die massima {}?", [("über 140", gt(140)), ("mehr als 140", gt(140)), ("höher als 140", gt(140)), ("größer als 140", gt(140)), ("mindestens 140", ge(140)), ("140 oder mehr", ge(140)), ("140 oder höher", ge(140)), ("unter 140", lt(140)), ("weniger als 140", lt(140)), ("niedriger als 140", lt(140)), ("höchstens 140", le(140)), ("nicht mehr als 140", le(140)), ("maximal 140", le(140)), ("bis 140", le(140)),
        ("zwischen 130 und 140", fra(130, 140)), ("nicht über 140", le(140)), ("genau 140", eq(140)), ("etwa 140", None), ("ab 140", ge(140)), ("von 130 bis 140", fra(130, 140)), ("knapp über 140", None), ("140 oder weniger", le(140))])],
    "fr": [("Combien de fois la massima a été {} ?", [("au-dessus de 140", gt(140)), ("supérieure à 140", gt(140)), ("à plus de 140", gt(140)), ("d'au moins 140", ge(140)), ("supérieure ou égale à 140", ge(140)), ("en dessous de 140", lt(140)), ("au-dessous de 140", lt(140)), ("inférieure à 140", lt(140)), ("à moins de 140", lt(140)), ("d'au plus 140", le(140)), ("entre 130 et 140", fra(130, 140)), ("égale à 140", eq(140)), ("environ 140", None), ("de 140 ou plus", ge(140)), ("de 140 ou moins", le(140)), ("inférieure ou égale à 140", le(140))]),
        ("Combien de fois la massima {} ?", [("a dépassé 140", gt(140)), ("dépasse 140", gt(140)), ("n'a pas dépassé 140", le(140)), ("a atteint 140", ge(140))])],
    "es": [("¿Cuántas veces la massima estuvo {}?", [("por encima de 140", gt(140)), ("encima de 140", gt(140)), ("a más de 140", gt(140)), ("por debajo de 140", lt(140)), ("a menos de 140", lt(140)), ("entre 130 y 140", fra(130, 140)), ("en 140 o más", ge(140)), ("en 140 o menos", le(140)), ("a 140 como máximo", le(140)), ("sobre 140", None)]),
        ("¿Cuántas veces la massima {}?", [("superó 140", gt(140)), ("superó los 140", gt(140)), ("no superó los 140", le(140)), ("fue mayor de 140", gt(140)), ("fue mayor que 140", gt(140)), ("fue menor de 140", lt(140)), ("fue de al menos 140", ge(140)), ("fue mayor o igual a 140", ge(140)), ("llegó a 140", ge(140)), ("pasó de 140", gt(140)), ("fue exactamente 140", eq(140)), ("fue superior a 140", gt(140)), ("fue inferior a 140", lt(140)), ("no pasó de 140", le(140))])],
    "pt": [("Quantas vezes a massima esteve {}?", [("acima de 140", gt(140)), ("abaixo de 140", lt(140)), ("entre 130 e 140", fra(130, 140)), ("a mais de 140", gt(140)), ("a menos de 140", lt(140)), ("em 140 ou mais", ge(140)), ("em 140 ou menos", le(140))]),
        ("Quantas vezes a massima {}?", [("ultrapassou 140", gt(140)), ("ultrapassou os 140", gt(140)), ("não ultrapassou os 140", le(140)), ("passou de 140", gt(140)), ("não passou de 140", le(140)), ("foi maior que 140", gt(140)), ("foi menor que 140", lt(140)), ("foi pelo menos 140", ge(140)), ("foi superior a 140", gt(140)), ("foi inferior a 140", lt(140)), ("chegou a 140", ge(140)), ("foi igual a 140", eq(140))])]}
for lingua, gruppi in SOGLIE.items():
    conto, brutte = collections.Counter(), []
    for modello, casi in gruppi:
        for pezzo, prova in casi:
            n, _s = M.nota(TESTO, b"", "", modello.format(pezzo), OGGI)
            dette = [int(x) for x in re.findall(r": (\d+) volt[ae]", n)]
            giusto = bool(prova) and dette == [sum(map(prova, V))]
            conto["zitto" if not n else "giusto" if giusto else "sbagliato"] += 1
            if n and not giusto:
                brutte.append((modello.format(pezzo), dette, sum(map(prova, V)) if prova else "zitto"))
    ver(not brutte and conto["giusto"] >= conto["zitto"], f"soglie in {lingua}: {conto['giusto']} giuste, {conto['zitto']} zitto", brutte or conto)

# ---- i periodi, con l'anno scritto e senza
giorni = [D(2026, 9, 1) + datetime.timedelta(days=k) for k in range(0, 115, 2)]   # un giorno si' e uno no, fino al 24 dicembre
valore = lambda g: 100 + (g.toordinal() * 37 % 61)  # noqa: E731
m = lambda *mm: (lambda g: g.month in mm)  # noqa: E731
tra = lambda a, b: (lambda g: a <= g <= b)  # noqa: E731
ultimi = lambda n: (lambda g: OGGI - datetime.timedelta(days=n) <= g < OGGI)  # noqa: E731   la riga di oggi non c'e' ancora: gli ultimi sette giorni sono i sette prima
# None = si puo' intendere in piu' modi: si mostra, coi giorni scritti, ma non si impone
PERIODI = {
    "it": ("media dei passi {}", [
        ("a novembre", m(11)), ("di novembre", m(11)), ("in novembre", m(11)), ("nel mese di novembre", m(11)), ("a novembre 2026", m(11)), ("novembre", m(11)), ("di ottobre e novembre", m(10, 11)), ("tra ottobre e novembre", m(10, 11)), ("da ottobre a novembre", m(10, 11)), ("a ottobre o novembre", None), ("da ottobre", m(10, 11, 12)), ("da ottobre in poi", m(10, 11, 12)), ("da ottobre a oggi", m(10, 11, 12)),
        ("fino a ottobre", m(9, 10)), ("fino a ottobre compreso", m(9, 10)), ("prima di ottobre", m(9)), ("dopo ottobre", m(11, 12)), ("escluso novembre", m(9, 10, 12)), ("senza novembre", m(9, 10, 12)), ("tranne novembre", m(9, 10, 12)), ("a parte novembre", m(9, 10, 12)), ("esclusi ottobre e novembre", m(9, 12)),
        ("dal 3 al 20 novembre", tra(D(2026, 11, 3), D(2026, 11, 20))), ("dal 3 novembre al 5 dicembre", tra(D(2026, 11, 3), D(2026, 12, 5))), ("dal 20 novembre", lambda g: g >= D(2026, 11, 20)), ("dal 20 novembre in poi", lambda g: g >= D(2026, 11, 20)), ("dal 20 novembre a oggi", lambda g: g >= D(2026, 11, 20)), ("fino al 20 novembre", lambda g: g <= D(2026, 11, 20)), ("prima del 20 novembre", lambda g: g < D(2026, 11, 20)),
        ("dopo il 20 novembre", lambda g: g > D(2026, 11, 20)), ("prima del 21 novembre", lambda g: g < D(2026, 11, 21)), ("dopo il 21 novembre", lambda g: g > D(2026, 11, 21)), ("tra il 3 e il 20 novembre", tra(D(2026, 11, 3), D(2026, 11, 20))), ("tra il 3 novembre e il 5 dicembre", tra(D(2026, 11, 3), D(2026, 12, 5))), ("dal 3/11 al 20/11", tra(D(2026, 11, 3), D(2026, 11, 20))), ("dal 3/11/2026 al 20/11/2026", tra(D(2026, 11, 3), D(2026, 11, 20))),
        ("del 20 novembre", lambda g: g == D(2026, 11, 20)), ("del 20 e del 22 novembre", lambda g: g in (D(2026, 11, 20), D(2026, 11, 22))), ("escluso il 20 novembre", lambda g: g != D(2026, 11, 20)), ("senza il 20 novembre", lambda g: g != D(2026, 11, 20)),
        ("negli ultimi 7 giorni", ultimi(7)), ("negli ultimi sette giorni", ultimi(7)), ("degli ultimi 30 giorni", ultimi(30)), ("dell'ultima settimana", ultimi(7)), ("nell'ultimo mese", None), ("degli ultimi due mesi", None), ("nelle ultime due settimane", ultimi(14)), ("di questa settimana", tra(D(2026, 12, 21), D(2026, 12, 27))), ("della settimana scorsa", tra(D(2026, 12, 14), D(2026, 12, 20))), ("della scorsa settimana", tra(D(2026, 12, 14), D(2026, 12, 20))),
        ("di questo mese", m(12)), ("del mese scorso", m(11)), ("dello scorso mese", m(11)), ("di quest'anno", lambda g: True), ("dell'anno scorso", lambda g: False), ("del 2026", lambda g: True), ("del 2025", lambda g: False), ("nel terzo trimestre", m(7, 8, 9)), ("del quarto trimestre", m(10, 11, 12)), ("dell'ultimo trimestre", m(10, 11, 12)), ("del secondo semestre", m(7, 8, 9, 10, 11, 12)), ("del primo semestre", m(1, 2, 3, 4, 5, 6)),
        ("in autunno", None), ("in inverno", None), ("nella prima metà di novembre", tra(D(2026, 11, 1), D(2026, 11, 15))), ("nella seconda metà di novembre", tra(D(2026, 11, 16), D(2026, 11, 30))), ("nella prima quindicina di novembre", tra(D(2026, 11, 1), D(2026, 11, 15))), ("nei primi 10 giorni di novembre", tra(D(2026, 11, 1), D(2026, 11, 10))), ("nei primi dieci giorni di novembre", tra(D(2026, 11, 1), D(2026, 11, 10))), ("negli ultimi 10 giorni di novembre", tra(D(2026, 11, 21), D(2026, 11, 30))),
        ("nella prima settimana di novembre", tra(D(2026, 11, 1), D(2026, 11, 7))), ("a inizio novembre", None), ("a fine novembre", None), ("a metà novembre", None), ("di ieri", lambda g: g == D(2026, 12, 24)), ("di oggi", lambda g: g == OGGI), ("da ieri", lambda g: g >= D(2026, 12, 24)), ("nel weekend", lambda g: g.weekday() >= 5), ("di lunedì", lambda g: g.weekday() == 0), ("dei lunedì", lambda g: g.weekday() == 0), ("da lunedì", lambda g: g >= D(2026, 12, 21)),
        ("nei giorni feriali", lambda g: g.weekday() < 5), ("dall'inizio dell'anno", lambda g: True), ("da settembre a oggi", lambda g: True), ("finora", lambda g: True), ("in totale", lambda g: True), ("di tutti i giorni", lambda g: True), ("di ogni mese", None), ("mese per mese", None), ("nel periodo natalizio", None), ("durante le vacanze", None), ("nei mesi di ottobre e dicembre", m(10, 12)), ("a ottobre, novembre e dicembre", m(10, 11, 12)), ("nei primi due mesi", None), ("negli ultimi tre mesi", None),
        ("di novembre fino al 10", tra(D(2026, 11, 1), D(2026, 11, 10))), ("di novembre dal 10 in poi", tra(D(2026, 11, 10), D(2026, 11, 30))), ("di novembre dopo il 10", tra(D(2026, 11, 11), D(2026, 11, 30))), ("nelle prime due settimane di novembre", tra(D(2026, 11, 1), D(2026, 11, 14))), ("nell'ultima settimana di novembre", tra(D(2026, 11, 24), D(2026, 11, 30))), ("da metà novembre", None), ("dal primo novembre", lambda g: g >= D(2026, 11, 1)), ("dal 1° novembre", lambda g: g >= D(2026, 11, 1)), ("dal primo al 10 novembre", tra(D(2026, 11, 1), D(2026, 11, 10)))]),
    "en": ("average passi {}", [
        ("in November", m(11)), ("for November", m(11)), ("in October and November", m(10, 11)), ("from October to November", m(10, 11)), ("between October and November", m(10, 11)), ("since October", m(10, 11, 12)), ("until October", m(9, 10)), ("before October", m(9)), ("after October", m(11, 12)), ("excluding November", m(9, 10, 12)), ("except November", m(9, 10, 12)), ("without November", m(9, 10, 12)),
        ("from 3 to 20 November", tra(D(2026, 11, 3), D(2026, 11, 20))), ("from November 3 to November 20", tra(D(2026, 11, 3), D(2026, 11, 20))), ("since November 20", lambda g: g >= D(2026, 11, 20)), ("since 20 November", lambda g: g >= D(2026, 11, 20)), ("before November 20", lambda g: g < D(2026, 11, 20)), ("after November 20", lambda g: g > D(2026, 11, 20)), ("until November 20", lambda g: g <= D(2026, 11, 20)), ("on November 20", lambda g: g == D(2026, 11, 20)), ("on November 20th", lambda g: g == D(2026, 11, 20)),
        ("in the last 7 days", ultimi(7)), ("over the last 30 days", ultimi(30)), ("in the last week", ultimi(7)), ("this week", tra(D(2026, 12, 21), D(2026, 12, 27))), ("last week", tra(D(2026, 12, 14), D(2026, 12, 20))), ("this month", m(12)), ("last month", m(11)), ("this year", lambda g: True), ("last year", lambda g: False), ("in 2026", lambda g: True), ("in the fourth quarter", m(10, 11, 12)), ("in Q4", m(10, 11, 12)), ("in Q3", m(7, 8, 9)),
        ("in the first half of November", tra(D(2026, 11, 1), D(2026, 11, 15))), ("in the first ten days of November", tra(D(2026, 11, 1), D(2026, 11, 10))), ("yesterday", lambda g: g == D(2026, 12, 24)), ("on Mondays", lambda g: g.weekday() == 0), ("at weekends", lambda g: g.weekday() >= 5), ("in autumn", None), ("so far", lambda g: True), ("in late November", None), ("in early November", None), ("in mid November", None)]),
    "de": ("Durchschnitt der passi {}", [
        ("im November", m(11)), ("im Oktober und November", m(10, 11)), ("von Oktober bis November", m(10, 11)), ("seit Oktober", m(10, 11, 12)), ("bis Oktober", m(9, 10)), ("vor Oktober", m(9)), ("nach Oktober", m(11, 12)), ("ohne November", m(9, 10, 12)), ("außer November", m(9, 10, 12)), ("vom 3. bis 20. November", tra(D(2026, 11, 3), D(2026, 11, 20))), ("seit dem 20. November", lambda g: g >= D(2026, 11, 20)), ("ab dem 20. November", lambda g: g >= D(2026, 11, 20)),
        ("bis zum 20. November", lambda g: g <= D(2026, 11, 20)), ("vor dem 20. November", lambda g: g < D(2026, 11, 20)), ("nach dem 20. November", lambda g: g > D(2026, 11, 20)), ("am 20. November", lambda g: g == D(2026, 11, 20)), ("in den letzten 7 Tagen", ultimi(7)), ("in den letzten 30 Tagen", ultimi(30)), ("diese Woche", tra(D(2026, 12, 21), D(2026, 12, 27))), ("letzte Woche", tra(D(2026, 12, 14), D(2026, 12, 20))), ("diesen Monat", m(12)), ("letzten Monat", m(11)), ("dieses Jahr", lambda g: True), ("letztes Jahr", lambda g: False), ("im Herbst", None), ("Anfang November", None), ("Ende November", None), ("im vierten Quartal", m(10, 11, 12))]),
    "fr": ("moyenne des passi {}", [
        ("en novembre", m(11)), ("au mois de novembre", m(11)), ("en octobre et novembre", m(10, 11)), ("d'octobre à novembre", m(10, 11)), ("entre octobre et novembre", m(10, 11)), ("depuis octobre", m(10, 11, 12)), ("jusqu'en octobre", m(9, 10)), ("avant octobre", m(9)), ("après octobre", m(11, 12)), ("sans novembre", m(9, 10, 12)), ("sauf novembre", m(9, 10, 12)), ("du 3 au 20 novembre", tra(D(2026, 11, 3), D(2026, 11, 20))), ("depuis le 20 novembre", lambda g: g >= D(2026, 11, 20)),
        ("jusqu'au 20 novembre", lambda g: g <= D(2026, 11, 20)), ("avant le 20 novembre", lambda g: g < D(2026, 11, 20)), ("après le 20 novembre", lambda g: g > D(2026, 11, 20)), ("le 20 novembre", lambda g: g == D(2026, 11, 20)), ("des 7 derniers jours", ultimi(7)), ("cette semaine", tra(D(2026, 12, 21), D(2026, 12, 27))), ("la semaine dernière", tra(D(2026, 12, 14), D(2026, 12, 20))), ("ce mois-ci", m(12)), ("le mois dernier", m(11)), ("cette année", lambda g: True), ("en automne", None), ("début novembre", None), ("fin novembre", None)]),
    "es": ("promedio de passi {}", [
        ("en noviembre", m(11)), ("de noviembre", m(11)), ("en octubre y noviembre", m(10, 11)), ("de octubre a noviembre", m(10, 11)), ("entre octubre y noviembre", m(10, 11)), ("desde octubre", m(10, 11, 12)), ("hasta octubre", m(9, 10)), ("antes de octubre", m(9)), ("después de octubre", m(11, 12)), ("sin noviembre", m(9, 10, 12)), ("excepto noviembre", m(9, 10, 12)), ("del 3 al 20 de noviembre", tra(D(2026, 11, 3), D(2026, 11, 20))), ("desde el 20 de noviembre", lambda g: g >= D(2026, 11, 20)),
        ("hasta el 20 de noviembre", lambda g: g <= D(2026, 11, 20)), ("antes del 20 de noviembre", lambda g: g < D(2026, 11, 20)), ("después del 20 de noviembre", lambda g: g > D(2026, 11, 20)), ("el 20 de noviembre", lambda g: g == D(2026, 11, 20)), ("en los últimos 7 días", ultimi(7)), ("esta semana", tra(D(2026, 12, 21), D(2026, 12, 27))), ("la semana pasada", tra(D(2026, 12, 14), D(2026, 12, 20))), ("este mes", m(12)), ("el mes pasado", m(11)), ("este año", lambda g: True), ("en otoño", None), ("a finales de noviembre", None), ("a principios de noviembre", None)]),
    "pt": ("média de passi {}", [
        ("em novembro", m(11)), ("de novembro", m(11)), ("em outubro e novembro", m(10, 11)), ("de outubro a novembro", m(10, 11)), ("entre outubro e novembro", m(10, 11)), ("desde outubro", m(10, 11, 12)), ("até outubro", m(9, 10)), ("antes de outubro", m(9)), ("depois de outubro", m(11, 12)), ("sem novembro", m(9, 10, 12)), ("exceto novembro", m(9, 10, 12)), ("de 3 a 20 de novembro", tra(D(2026, 11, 3), D(2026, 11, 20))), ("desde 20 de novembro", lambda g: g >= D(2026, 11, 20)),
        ("até 20 de novembro", lambda g: g <= D(2026, 11, 20)), ("antes de 20 de novembro", lambda g: g < D(2026, 11, 20)), ("depois de 20 de novembro", lambda g: g > D(2026, 11, 20)), ("nos últimos 7 dias", ultimi(7)), ("esta semana", tra(D(2026, 12, 21), D(2026, 12, 27))), ("na semana passada", tra(D(2026, 12, 14), D(2026, 12, 20))), ("este mês", m(12)), ("no mês passado", m(11)), ("este ano", lambda g: True), ("no outono", None), ("no fim de novembro", None), ("no início de novembro", None)])}
numero = lambda x: Fraction(x.replace(".", "").replace(",", "."))  # noqa: E731
for come, scritta in ((lambda g: f"{g.day}/{g.month}/{g.year}", "con l'anno"), (lambda g: f"{g.day}/{g.month}", "senza l'anno")):
    testo = "Passi\nData | Passi\n" + "\n".join(f"{come(g)} | {valore(g)}" for g in giorni)
    for lingua, (modello, casi) in PERIODI.items():
        conto, brutte = collections.Counter(), []
        for pezzo, scegli in casi:
            n, s = M.nota(testo, b"", "", modello.format(pezzo), OGGI)
            sue = [g for g in giorni if scegli(g)] if scegli else None
            vera = Fraction(sum(map(valore, sue)), len(sue)) if sue else None
            dette, righe = [numero(x) for x in re.findall(r"«Passi»: (?:media|in media al giorno) ([\d.,]*\d)", n)], [int(x) for x in re.findall(r"\((\d+) rig[ah]e?\)", n)]
            if not n:
                esito = "zitto"
            elif "nessuna riga" in n and not dette:
                esito = "giusto" if sue == [] else "sbagliato"
            elif vera and any(abs(x - vera) <= Fraction(1, 200) for x in dette) and len(sue) in righe:
                esito = "giusto"
            else:   # piu' d'una, o si puo' intendere in due modi: solo se non la impone
                esito = "sbagliato" if s else "si vede e basta"
            conto[esito] += 1
            if esito == "sbagliato":
                brutte.append((modello.format(pezzo), [str(x) for x in dette[:3]], righe[:3], len(sue) if sue is not None else None))
        ver(not brutte and conto["giusto"] > conto["zitto"], f"periodi in {lingua}, {scritta}: {dict(conto)}", brutte or conto)

# ---- una condizione che nella tabella non c'e': zitto, qualunque sia
IN_FONDO = {
    "it": ["quando piove", "nei giorni di scuola", "con Marta", "senza contare le feste", "di mattina presto", "all'ora", "al litro", "a persona", "in dollari", "rispetto all'anno scorso", "se tolgo il caffè", "dopo le otto di sera", "nei mesi freddi", "tra quelli pagati con la carta",
           "di chi ha più di 40 anni", "quando ero in ferie", "il martedì", "nel weekend", "nei giorni pari", "la seconda volta", "prima di mangiare", "al netto dell'IVA", "compresa la mancia", "per la zia Rosa", "a Milano", "da solo", "più del solito", "in percentuale", "ogni tre giorni",
           "a settimana", "in piedi", "al chilometro", "a turno", "nelle giornate di sole", "di lui", "fuori casa", "in un'ora", "con la febbre alta", "da quando ho cambiato lavoro", "in confronto a prima", "di notte", "senza la più alta", "tolti i primi due", "una volta su due", "ai tempi del liceo", "a parità di prezzo",
           "nei giorni in cui supero 3", "quelli di Brescia", "a stomaco vuoto", "arrotondando per eccesso", "in lire", "in once", "se fossi più giovane", "contando doppio l'ultimo", "di ognuno di loro", "per ciascun quartiere", "nella prima metà", "negli anni pari", "a giorni alterni"],
    "en": ["when it rains", "on school days", "with Marta", "without counting holidays", "per hour", "per litre", "per person", "in dollars", "compared to last year", "after 8 pm", "on Tuesdays", "at the weekend", "for people over 40", "before lunch", "in Paris", "excluding tax", "if I skip coffee",
           "at night", "without the highest one", "per kilometre", "every third day", "in the first half", "while on holiday", "in ounces", "for the ones paid by card", "in the cold months", "outdoors"],
    "de": ["wenn es regnet", "mit Marta", "ohne die Feiertage", "pro Stunde", "pro Liter", "pro Person", "in Dollar", "im Vergleich zum Vorjahr", "nach 20 Uhr", "dienstags", "am Wochenende", "vor dem Mittagessen", "in Berlin", "in der Nacht", "ohne den höchsten", "pro Kilometer", "in der ersten Hälfte"],
    "fr": ["quand il pleut", "avec Marta", "sans compter les fêtes", "par heure", "par litre", "par personne", "en dollars", "par rapport à l'an dernier", "après 20 heures", "le mardi", "le week-end", "avant le déjeuner", "à Paris", "la nuit", "sans le plus haut", "par kilomètre", "dans la première moitié"],
    "es": ["cuando llueve", "con Marta", "sin contar los festivos", "por hora", "por litro", "por persona", "en dólares", "comparado con el año pasado", "después de las ocho", "los martes", "el fin de semana", "antes de comer", "en Madrid", "de noche", "sin el más alto", "por kilómetro", "en la primera mitad"],
    "pt": ["quando chove", "com a Marta", "sem contar os feriados", "por hora", "por litro", "por pessoa", "em dólares", "em relação ao ano passado", "depois das oito", "às terças", "no fim de semana", "antes do almoço", "em Lisboa", "à noite", "sem o mais alto", "por quilómetro", "na primeira metade"]}
DAVANTI = {"it": ["Quando piove,", "Nei giorni di scuola,", "Se tolgo il caffè,", "Senza contare le feste,", "Voglio solo i giorni di scuola.", "Guarda i giorni in cui piove.", "Mi interessano i martedì.", "Considera quelli pagati con la carta.", "Parlo dei giorni di scuola.", "Conta i giorni di scuola.", "Lascia perdere le feste.", "Voglio i giorni di scuola."],
           "en": ["When it rains,", "On school days,", "Only school days matter.", "Look at the rainy days.", "I want the school days."], "de": ["Wenn es regnet,", "An Schultagen,", "Ich will die Schultage."], "fr": ["Quand il pleut,", "Les jours d'école,", "Je veux les jours d'école."],
           "es": ["Cuando llueve,", "Los días de colegio,", "Quiero los días de colegio."], "pt": ["Quando chove,", "Nos dias de escola,", "Quero os dias de escola."]}
NUOVE = {
    "it": ["a cena", "a pranzo", "a colazione", "a riposo", "a digiuno", "a casa", "a scuola", "con la carta", "in contanti", "col bancomat", "della classe", "della squadra", "della famiglia", "di latte", "di caffè", "di birra", "al metro cubo", "al metro quadro", "in km/h", "all'andata", "per riunione", "per prenotazione",
           "dopo la riunione", "nelle riunioni", "di interessi", "di mancia", "senza IVA", "con lo sconto", "nei turni di notte", "sopra la media", "del gruppo", "per gruppo", "di mio fratello", "della nonna", "dei bambini", "con la pioggia", "col vento", "di corsa", "a nuoto", "in bici", "per pezzo", "a pezzo", "a tazza", "per notte", "a notte", "a trattamento", "nel soggiorno"],
    "en": ["at dinner", "at rest", "in cash", "by card", "for the class", "for the team", "of milk", "of coffee", "per cubic metre", "in km/h", "per meeting", "per booking", "per night", "per piece", "for my brother", "with a discount", "before VAT", "swimming", "when I dream"],
    "de": ["beim Abendessen", "in bar", "mit Karte", "in der Klasse", "Milch", "Kaffee", "pro Kubikmeter", "in km/h", "pro Nacht", "pro Stück", "im Schwimmbad", "an Schultagen", "im Monat März", "ohne Mehrwertsteuer"],
    "fr": ["au dîner", "en espèces", "par carte", "de la classe", "de lait", "de café", "par mètre cube", "en km/h", "par nuit", "par pièce", "à la piscine", "hors taxes"],
    "es": ["en la cena", "en efectivo", "con tarjeta", "de la clase", "de leche", "de café", "por metro cúbico", "en km/h", "por noche", "por pieza", "en la piscina", "sin IVA"],
    "pt": ["ao jantar", "em dinheiro", "com cartão", "da turma", "de leite", "de café", "por metro cúbico", "em km/h", "por noite", "por peça", "na piscina", "sem IVA"]}
ANCORA = {"it": ["A cena,", "A riposo,", "Con la carta,", "Nella squadra,", "Quando nuoto,", "Voglio solo i pagamenti in contanti."], "en": ["At dinner,", "At rest,", "When paying in cash,"], "de": ["Beim Abendessen,", "In bar,"], "fr": ["Au dîner,", "En espèces,", "À midi,", "À Paris,", "A la maison,"], "es": ["En la cena,", "En efectivo,", "En casa,", "De noche,"], "pt": ["Ao jantar,", "Em dinheiro,", "Em casa,", "À noite,"]}
PRESSIONE = "Pressione\nData | Massima | Minima\n" + "\n".join(f"{g}/12/2026 | {a} | {b}" for g, a, b in ((1, 132, 80), (2, 141, 88), (3, 128, 79), (4, 150, 95), (5, 138, 84), (6, 165, 97)))
BOLLETTE = "Bollette\nMese | Importo\nGennaio | 80\nFebbraio | 100\nMarzo | 90\nAprile | 40\n"
PESI = "Peso\nData | Peso (kg)\n1/12/2026 | 72,4\n8/12/2026 | 72,1\n15/12/2026 | 71,8\n22/12/2026 | 72,0\n"
BASI = {"it": ((PRESSIONE, "Qual è la media della massima"), (PRESSIONE, "Quante volte la massima è stata sopra 140"), (BOLLETTE, "Qual è l'importo medio"), (PESI, "Qual è il mio peso medio")),
        "en": ((PRESSIONE, "What is the average of the Massima"), (PESI, "What is my average weight")), "de": ((PESI, "Wie hoch ist mein Gewicht im Durchschnitt"),), "fr": ((PESI, "Quel est mon poids moyen"),), "es": ((PESI, "¿Cuál es mi peso promedio"),), "pt": ((PESI, "Qual é o meu peso médio"),)}
for lingua, basi in BASI.items():
    provate, brutte = 0, []
    for testo, base in basi:
        ver(M.nota(testo, b"", "", base + "?", OGGI)[1] != [], f"senza condizioni risponde: «{base}?»", M.nota(testo, b"", "", base + "?", OGGI))
        for q in [f"{base} {c}?" for c in (*IN_FONDO[lingua], *NUOVE[lingua])] + [f"{c} {base}?" for c in (*DAVANTI[lingua], *ANCORA[lingua])]:
            provate += 1
            n, _s = M.nota(testo, b"", "", q, OGGI)
            if n and "nessuna riga di quel periodo" not in n:   # «im Monat März», e marzo non c'e': e' la risposta giusta
                brutte.append((q, n.split("a mente.")[-1].strip()[:120]))
    ver(not brutte, f"{provate} domande in {lingua} con una condizione che la tabella non sa: zitto", brutte)

# ---- due persone nella stessa domanda, e un cognome che e' anche una parola qualunque
PAGELLA = "Alunno | Italiano | Matematica | Storia\nBianchi Sara | 7,5 | 6 | 8\nConti Ugo | 5 | 4,5 | 6\nLeone Ada | 9 | 8 | 8,5\nMarini Teo | 6 | 5,5 | 7"
for q, ci, no in (("la media di Conti e quella di Leone", ("5,17", "8,5"), "7,17"), ("la media di Bianchi, Leone e Marini", ("7,17", "8,5", "6,17"), "5,17"), ("che media ha Conti?", ("5,17",), "7,17"),
                  ("la media di Sara e di Ada", ("7,17", "8,5"), "6,17"), ("Jack, che media hanno Marini e Leone?", ("6,17", "8,5"), "7,17")):
    n = M.nota(PAGELLA, b"", "pagella.docx", q, OGGI)[0]
    ver(all(f"e' {x}" in n for x in ci) and f"e' {no}" not in n, f"«{q}»: la media di ognuno, e di nessun altro", n)
n = M.nota(PAGELLA, b"", "pagella.docx", "fammi i conti: la media di matematica", OGGI)[0]
ver("«Matematica»: media 6;" in n and "Conti Ugo»:" not in n, "«fammi i conti» non e' il signor Conti", n)

# ---- un documento letto a meta': niente conti, sarebbero quelli di un pezzo
for com_e in ("Lette le prime 40 pagine su 90", "Le pagine 2, 4 sono immagini (scansioni, o foto): quello che c'e' scritto li' NON e' in questo testo."):
    ver(M.tutti(PAGELLA, b"", "pagella.pdf", "la media di matematica", com_e) == ("", []), f"«{com_e[:40]}…»: zitto", M.tutti(PAGELLA, b"", "pagella.pdf", "la media di matematica", com_e))
ver(M.tutti(PAGELLA, b"", "pagella.pdf", "la media di matematica", "Letto dall'immagine: controlla i numeri")[0] != "", "letto tutto: si conta")

print(f"\n{sum(esiti)} su {len(esiti)}")
sys.exit(0 if all(esiti) else 1)
