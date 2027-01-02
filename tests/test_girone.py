"""Il calendario di un torneo tutti contro tutti, combinato dal codice (2/1/2027). Nomi inventati, niente rete, niente AI."""
import datetime
import itertools
import time

from casa_finta import fine, ver  # noqa: I001 - per prima: vuota le chiavi

from app import con_un_programma as G, girone as T, programmino as P

INIZIO = datetime.date(2027, 1, 22)
giorni = lambda k: [INIZIO + datetime.timedelta(days=7 * i) for i in range(k)]  # noqa: E731


def giusto(n, k, campi, no):
    """"" = tutte le partite, una volta, nessuno due volte nello stesso giorno, nessuno quando manca."""
    sq, gg = [f"S{i}" for i in range(n)], giorni(k)
    manca = {f"S{i}": [gg[j] for j in jj] for i, jj in no.items()}
    c = T.calendario(sq, gg, campi, manca)
    if len(c) != n * (n - 1) // 2 or len({frozenset(x[2:]) for x in c}) != len(c):
        return f"{len(c)} partite"
    for g, f in itertools.groupby(c, key=lambda x: x[0]):
        f = list(f)
        chi = [s for x in f for s in x[2:]]
        if len(chi) != len(set(chi)) or sorted(x[1] for x in f) != list(range(1, len(f) + 1)) or len(f) > campi or any(g in manca.get(s, ()) for s in chi):
            return f"il {g}: {f}"
    return "" if c == sorted(c, key=lambda x: (x[0], x[1])) else "non in ordine"


def non_va(*a):
    try:
        T.calendario(*a)
    except T.Impossibile as exc:
        return str(exc)
    return ""


da = time.thread_time()
for nome, n, k, campi, no in (("la briscola: sette coppie, due mancano una sera", 7, 7, 3, {0: [2], 3: [4]}), ("otto in sette giorni", 8, 7, 4, {}), ("otto in otto, due mancano", 8, 8, 4, {0: [2], 1: [5]}), ("tre campi soli", 8, 10, 3, {0: [2, 3], 1: [5]}), ("un campo solo", 6, 16, 1, {0: [2], 1: [5]}),
                              ("dodici, ognuna manca una volta", 12, 13, 6, {i: [i] for i in range(12)}), ("nove, ognuna manca una volta", 9, 9, 4, {i: [(i + 1) % 9] for i in range(9)}), ("venti", 20, 19, 10, {}), ("due che mancano la stessa sera", 5, 6, 2, {0: [1], 1: [1]}), ("due", 2, 1, 1, {}), ("tre", 3, 3, 1, {0: [0]})):
    ver(not (no_ := giusto(n, k, campi, no)), nome, no_)
ver(time.thread_time() - da < 8, "svelto", round(time.thread_time() - da, 2))
sq = [f"S{i}" for i in range(6)]
casa = [x[2] for x in T.calendario(sq, giorni(5), 3)]
ver(all(2 <= casa.count(s) <= 3 for s in sq), "in casa quasi lo stesso numero di volte", casa)
ver(len({x[0] for x in T.calendario(sq, giorni(12), 3)}) == 5, "si usano i primi giorni, non tutti")
ver(T.calendario(sq, giorni(9), 2, {"S1": giorni(2)}) == T.calendario(sq, giorni(9), 2, {"S1": giorni(2)}), "sempre lo stesso")
for dice, a in (("servono almeno 7 giorni", ([f"S{i}" for i in range(7)], giorni(6), 3)), ("deve giocare 5 partite", (sq, giorni(5), 3, {"S0": giorni(1)})), ("non e' fra le squadre", (sq, giorni(5), 3, {"Verdi": giorni(1)})), ("tutte diverse", (["Ada", "ada"], giorni(3), 1)), ("numero intero", (sq, giorni(5), 2.5)),
                ("giorni devono essere", (sq, [], 1)), ("servono altri giorni", ([f"S{i}" for i in range(5)], giorni(5), 2, {"S0": [giorni(5)[1]], "S1": [giorni(5)[1]]})), ("squadre devono essere", ([f"S{i}" for i in range(40)], giorni(50), 20))):
    ver(dice in non_va(*a), f"si ferma: {dice}", non_va(*a))
nomi = ["Ada Neri e Ugo Pace", "Bea Moro e Ivo Conti", "Lia Serra e Zoe Galli"]
c = T.calendario(nomi, giorni(3), 1, {"Bea Moro": [INIZIO]})
ver(all(nomi[1] not in x for x in c if x[0] == INIZIO) and len(c) == 3, "chi manca detto col solo primo nome", c)
ver("non e' fra le squadre" in non_va(["Ada Neri e Ugo Pace", "Ada Neri e Ivo Conti", "Zoe Galli"], giorni(3), 1, {"Ada Neri": [INIZIO]}), "un nome che va bene a due: non si sceglie")
d = T.messo_dentro(nomi, giorni(3), 1, {"Bea Moro": [INIZIO]})
ver(T.uguali(d, T.messo_dentro([x.split(" e ")[0] for x in reversed(nomi)], giorni(3), 1, {"Bea Moro": INIZIO})), "le stesse squadre, in un altro ordine e col solo primo nome")
for nome, altro in (("un giorno in piu'", T.messo_dentro(nomi, giorni(4), 1, {"Bea Moro": [INIZIO]})), ("nessuno manca", T.messo_dentro(nomi, giorni(3), 1, {})), ("manca un'altra", T.messo_dentro(nomi, giorni(3), 1, {"Ada Neri": [INIZIO]})), ("un'altra squadra", T.messo_dentro([*nomi[:2], "Pia Longo"], giorni(3), 1, {"Bea Moro": [INIZIO]})), ("niente", {})):
    ver(not T.uguali(d, altro), f"non sono uguali: {nome}")

# ------------------------------------------------------------------ dentro un programma scritto dall'AI
MSG = """Messaggi per il torneo

Ada Neri, 28 dicembre
Ciao! Io e Ugo venerdì 5 febbraio non ci siamo, abbiamo un compleanno. Tutte le altre sere va bene.

Bea Moro, 29 dicembre
Mi dispiace tanto, ma io e Ivo ci dobbiamo ritirare.
Divertitevi!

Lia Serra (30/12/2026, 18:40)
Noi confermiamo, ci siamo sempre."""
mm = P.messaggi(MSG)
ver(P.sono_messaggi(MSG) and [(m["chi"], m["quando"]) for m in mm] == [("Ada Neri", "28 dicembre"), ("Bea Moro", "29 dicembre"), ("Lia Serra", "30/12/2026, 18:40")] and mm[1]["testo"].endswith("ritirare.\nDivertitevi!"), "i messaggi, ognuno con chi l'ha scritto", mm)
ver([m["testo"] for m in P.messaggi("Ada, 3 gennaio: io non ci sono\nUgo, 4 gennaio: ci sono sempre")] == ["io non ci sono", "ci sono sempre"] and P.sono_messaggi("Da: Ada Neri (12/01/2027)\nArrivo tardi stasera\n\nDa: Ugo (13/01/2027 ore 9:30)\nIo non vengo proprio"), "sulla stessa riga, o con «Da:»")
for no in ("Turni\nAda, 3 gennaio\nUgo, 4 gennaio\nBea, 5 gennaio", "Spesa\n3 uova\npane", "Nato a Roma, 3 gennaio 1971\nResidente a Latina da sempre", "", None, 7):
    ver(not P.sono_messaggi(no), f"non sono messaggi: {str(no)[:30]!r}", P.messaggi(no) if isinstance(no, str) else "")
COPPIE = [("Ada Neri", "Ugo Pace"), ("Bea Moro", "Ivo Conti"), ("Lia Serra", "Zoe Galli"), ("Pia Longo", "Teo Villa"), ("Eva Riva", "Leo Fonti"), ("Ida Bruni", "Gino Ferri")]
DD = {"documenti": {"messaggi.txt": MSG, "regole.docx": "Torneo a coppie. Ogni coppia gioca una volta sola contro tutte le altre."}, "fogli": {"iscritti.xlsx": {"Iscritti": [{"Giocatore": a, "Compagno": b} for a, b in COPPIE]}}}
PROG = """date = [data(2027, 1, 22) + timedelta(days=7 * i) for i in range(7)]
coppie = {r['Giocatore']: r['Giocatore'] + ' e ' + r['Compagno'] for r in fogli['iscritti.xlsx']['Iscritti']}
no = {}
for m in messaggi(documenti['messaggi.txt']):
    if 'ritira' in m['testo']:
        del coppie[m['chi']]
    elif 'non ci siamo' in m['testo']:
        no[coppie[m['chi']]] = [g for g in date if f'{g.day} febbraio' in m['testo'] and g.month == 2]
risultati = {'calendario': [{'Data': g, 'Tavolo': t, 'Coppia 1': a, 'Coppia 2': b} for g, t, a, b in girone(list(coppie.values()), date, 2, no)]}"""
a = G.fai(PROG, DD, "fammi il calendario del torneo")
righe = a["risultati"]["calendario"]
ver(len(righe) == 10 and not any("Bea" in str(r) for r in righe) and not any("Ada" in str(r) for r in righe if r["Data"] == datetime.date(2027, 2, 5)), "chi si e' ritirato non gioca, chi manca riposa", righe)
b = G.fai(PROG.replace("list(coppie.values())", "sorted(coppie.values(), reverse=True)"), DD, "fammi il calendario del torneo")
ver(b["risultati"] != a["risultati"] and G.in_comune(a, b, DD) == a["risultati"], "due programmi con le stesse coppie in un altro ordine vanno d'accordo")
storto = G.fai(PROG.replace("elif 'non ci siamo'", "elif 'boh'"), DD, "fammi il calendario del torneo")
ver(not G.in_comune(a, storto, DD), "uno non ha letto chi manca: non vanno d'accordo", G.in_comune(a, storto, DD))
testo = G.domanda("fammi il calendario del torneo", DD, "oggi")[1]["content"]
ver("- girone(squadre, giorni" in testo and "- messaggi(documenti['messaggi.txt'])" in testo, "all'AI si dice che ci sono")
altro = G.domanda("quanto ho speso?", {"documenti": {"spese.txt": "pane 3 euro"}, "fogli": {}}, "oggi")[1]["content"]
ver("girone(" not in altro and "messaggi(documenti" not in altro, "quando non servono non si dicono")
try:
    G.fai(PROG.replace("range(7)", "range(3)"), DD, "x")
    ver(False, "pochi giorni: si ferma")
except P.Fermo as exc:
    ver("girone:" in str(exc) and "giorni" in str(exc), "pochi giorni: si ferma, e dice perche'", str(exc))
da = time.thread_time()
for brutto in ("Ada, " * 50_000, "Ada, 3 gennaio\n" * 20_000, "A" * 200_000, "Da: " * 50_000, "a b c d e f g h " * 20_000, "Ada - 3" * 40_000):
    P.messaggi(brutto)
ver(time.thread_time() - da < 3, "testi enormi", round(time.thread_time() - da, 2))
da = time.thread_time()
non_va([f"S{i}" for i in range(24)], giorni(24), 12, {f"S{i}": [giorni(24)[3]] for i in range(0, 24, 3)})
ver(time.thread_time() - da < 12, "ventiquattro squadre, quasi impossibile: si arrende presto", round(time.thread_time() - da, 2))
fine()
