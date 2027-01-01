"""Le lezioni del martedì e del giovedì, saltando i giorni in cui il centro è chiuso (1/1/2027): Jack diceva di averli saltati, e nel foglio c'erano."""
import datetime
import time

import openpyxl
from casa_finta import DOC, SC, fine, jack, pulita, ver

from app import giorni_chiusi as G

D = datetime.date
OGGI = D(2027, 1, 1)
CHIEDE = "Faccio un corso al centro sociale. Si ricomincia martedì 12 gennaio e si finisce giovedì 25 marzo, tutti i martedì e i giovedì dalle sei alle otto di sera. Mi fai in Excel il foglio delle presenze, una colonna per ogni lezione con la data in cima? " \
         "I nomi sono in iscritti.txt, nei Documenti. Il centro certi giorni è chiuso, l'avviso è chiusure.txt, nei Documenti: se la sera non si può entrare salta la lezione. Salvalo sul desktop."
AVVISO = "CENTRO SOCIALE\nGiorni di chiusura da gennaio a giugno 2027\n\nMercoledì 6 gennaio: chiuso tutto il giorno, è festa.\nDa lunedì 8 a mercoledì 10 febbraio: chiuso tutto il giorno, si rifà il pavimento.\nGiovedì 18 febbraio: chiuso la mattina per l'assemblea, si riapre alle 14.\n" \
         "Martedì 16 marzo: chiuso tutto il giorno.\nDa venerdì 26 marzo a martedì 30 marzo: chiuso per Pasqua.\n\nGli altri giorni il centro è aperto dalle 9 alle 22.\n"
TUTTI = [d for n in range(73) if (d := D(2027, 1, 12) + datetime.timedelta(n)).weekday() in (1, 3)]
CHIUSI = [D(2027, 2, 9), D(2027, 3, 16)]
BUONI = [d for d in TUTTI if d not in CHIUSI]


def presenze(giorni, sotto="", come="%d/%m/%Y"):
    return [("crea_file", {"formato": "excel", "titolo": "presenze", "fogli": [{"nome": "Presenze", "righe": [["Nome", *(d.strftime(come) for d in giorni), "Note"], ["Ada Po", *[sotto] * len(giorni), ""], ["Ivo Neri", *[sotto] * len(giorni), "tardi"]]}]})]


LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/iscritti.txt", "Documenti/chiusure.txt"]})]


def testata():
    f = next(iter(SC.glob("*.xlsx")), None)
    return [[v for v in r] for r in openpyxl.load_workbook(f).active.iter_rows(values_only=True)] if f else []


for nome, mosse, giri in (("coi giorni chiusi", [presenze(TUTTI)], 1), ("gia' giusto", [presenze(BUONI)], 1), ("ne manca uno, poi giusto", [presenze(BUONI[:5] + BUONI[6:]), presenze(BUONI)], 2)):
    pulita()
    (DOC / "iscritti.txt").write_text("Ada Po\nIvo Neri\n", encoding="utf-8")
    (DOC / "chiusure.txt").write_text(AVVISO, encoding="utf-8")
    r, volte = jack(CHIEDE, LEGGI, *mosse, *["Fatto: presenze.xlsx è sul desktop, con 20 lezioni."] * 3)
    t = testata()
    strumenti = [str(m["content"]) for m in volte[-1] if m.get("role") == "tool"]
    ver(any("GIORNI GIA' CONTATI" in s and "Sono 20" in s for s in strumenti), f"i giorni sono gia' contati ({nome})", strumenti[:2])
    date = [v.date() if isinstance(v, datetime.datetime) else datetime.datetime.strptime(v, "%d/%m/%Y").date() for v in (t[0][1:-1] if t else [])]
    ver(date == BUONI and [x[0] for x in t[1:]] == ["Ada Po", "Ivo Neri"] and t[2][-1] == "tardi" and len(t[2]) == 22, f"nel foglio i venti giusti ({nome})", t[:2])
    ver(any("ho tolto" in s for s in strumenti) == (nome == "coi giorni chiusi") and any("NON CREATO" in s for s in strumenti) == (giri == 2), f"e lo dice ({nome})", [s[:200] for s in strumenti[1:]])

# ---- il conto
c = G.conta(CHIEDE, {"a": AVVISO}, OGGI)
ver(c["giorni"] == BUONI and [d for d, _p in c["saltano"]] == CHIUSI and [d for d, _p in c["restano"]] == [D(2027, 2, 18)] and not c["incerti"], "venti, due saltano, uno resta", c)
mattina = CHIEDE.replace("dalle sei alle otto di sera", "dalle 9 alle 11")
ver(D(2027, 2, 18) in [d for d, _p in G.conta(mattina, {"a": AVVISO}, OGGI)["saltano"]], "di mattina salta anche il 18 febbraio")
ver([d for d, _p in G.conta(CHIEDE.replace(" dalle sei alle otto di sera", ""), {"a": AVVISO}, OGGI)["incerti"]] == [D(2027, 2, 18)], "senza l'ora non si sa")
for chiede, avviso, saltano in (
        ("Le prove del coro sono ogni mercoledì dal 13 gennaio al 31 marzo, alle 21. Mi fai il calendario?", "Chiusure del teatro\n- 10 febbraio\n- 17 marzo\n\nBiglietteria aperta il 3 marzo", [D(2027, 2, 10), D(2027, 3, 17)]),
        ("Apro lo sportello il lunedì e il venerdì, da febbraio a marzo. Fammi la tabella", "L'ufficio resta chiuso dal 15 al 19 febbraio e l'1 e il 29 marzo.", [D(2027, 2, 15), D(2027, 2, 19), D(2027, 3, 1), D(2027, 3, 29)]),
        ("Turni del sabato, dal 9/1/2027 al 27/2/2027, dalle 15 alle 18", "Sabato 16/01/2027 si chiude alle 13.\nSabato 23/01/2027 chiuso il pomeriggio.\nSabato 30/01/2027 chiuso la mattina.", [D(2027, 1, 16), D(2027, 1, 23)]),
        ("Lezioni dal lunedì al venerdì, dal 1 al 12 febbraio 2027, alle 10", "La scuola è chiusa il 3, 4 e 5 febbraio.", [D(2027, 2, 3), D(2027, 2, 4), D(2027, 2, 5)]),
        ("Il corso va da settembre 2026 a giugno 2027, tutti i lunedì alle 17", "Vacanze di Natale: dal 24 dicembre al 6 gennaio le lezioni sono sospese.", [D(2026, 12, 28), D(2027, 1, 4)])):
    c = G.conta(chiede, {"a": avviso}, OGGI)
    ver(bool(c) and [d for d, _p in c["saltano"]] == saltano, f"saltano: {avviso[:50]!r}", c and c["saltano"])
for chiede, avviso in (("Mi fai il riassunto dell'avviso?", AVVISO), ("Il martedì ho fisioterapia: quando è chiuso il centro?", AVVISO), (CHIEDE, "Il centro è aperto tutti i giorni dalle 9 alle 22."), ("Martedì 12 gennaio e giovedì 25 marzo ho due visite, mettile nel calendario", AVVISO), ("", ""), (None, AVVISO)):
    ver(G.conta(chiede, {"a": avviso}, OGGI) is None, f"non e' un calendario: {str(chiede)[:40]}", G.conta(chiede, {"a": avviso}, OGGI))

# ---- il foglio da scrivere
c = G.conta(CHIEDE, {"a": AVVISO}, OGGI)
S = lambda chiesto="": {"giorni_aperti": c, "chiesto": chiesto, "messages": [{"role": "user", "content": chiesto}]}  # noqa: E731
for come in ("%d/%m/%Y", "%d/%m", "%Y-%m-%d", "%d-%m-%y"):
    a, detto, no = G.togli(S(), presenze(TUTTI, "", come)[0][1])
    ver(len(a["fogli"][0]["righe"][0]) == 22 and not no and "20" in detto, f"tolte le colonne ({come})", (detto, no))
a, detto, no = G.togli(S(), presenze(TUTTI, "x")[0][1])
ver(no.startswith("NON CREATO") and "mar 09/02/2027" in no, "se sono piene si dice, e non si tocca", no[:200])
s = S()
G.togli(s, presenze(TUTTI, "x")[0][1])
ver(not G.togli(s, presenze(TUTTI, "x")[0][1])[2], "una volta sola")
righe = {"righe": [["Giorno", "Data", "Firma"], *([("martedì", "giovedì")[d.weekday() == 3], f"{d:%d/%m/%Y}", ""] for d in TUTTI)]}
a, detto, no = G.togli(S(), righe)
ver(len(a["righe"]) == 21 and not no and righe["righe"][0] == a["righe"][0], "anche una riga per giorno", (len(a["righe"]), no))
righe = {"righe": [{"Data": f"{d:%d/%m/%Y}", "Chi": "chiuso" if d in CHIUSI else ""} for d in TUTTI]}
ver(G.togli(S(), righe) == (righe, "", ""), "se c'e' scritto «chiuso» va bene cosi'")
ver(G.togli(S("fammi il calendario e segna quelli in cui è chiuso"), presenze(TUTTI)[0][1])[1:] == ("", ""), "se li vuole vedere, restano")
ver(G.togli(S(), {"testo": "\n".join(f"- Martedì {d.day} marzo: lezione" for d in (D(2027, 3, 2), D(2027, 3, 9), D(2027, 3, 16), D(2027, 3, 23)))})[2].count("16/03/2027") == 1, "anche in un testo, riga per riga")
ver(G.togli(S(), {"righe": [["Voce", "Data"], ["Affitto", "09/02/2027"], ["Luce", "16/03/2027"]]})[2] == "" and G.togli({}, {"righe": [["a"], ["b"]]})[1:] == ("", "") and G.togli(S(), None)[0] is None, "un altro foglio non si tocca")
# ---- il calendario giusto non si tocca e non si rifiuta (1/1/2027): «saltando i giorni di chiusura» nella richiesta valeva come avviso, e dal foglio sparivano tutte le date
LEZIONI = lambda giorni, da, a: [d for n in range((a - da).days + 1) if (d := da + datetime.timedelta(n)).weekday() in giorni]  # noqa: E731
MAR = LEZIONI((1,), D(2027, 1, 12), D(2027, 3, 30))
SENZA = lambda *via, tutte=MAR: [d for d in tutte if (d.day, d.month) not in via]  # noqa: E731
GIN = LEZIONI((0, 2, 4), D(2027, 1, 11), D(2027, 3, 31))
M, PAL = "Tutti i martedì dal 12 gennaio al 30 marzo{}. Le chiusure stanno in avviso.txt. Fammi il foglio presenze in Excel.", "Il corso in palestra è il lunedì, il mercoledì e il venerdì, dall'11 gennaio al 31 marzo, dalle 18 alle 19. Le chiusure sono nell'avviso: mi fai il calendario?"
for nome, chiede, avviso, giusti in (
        ("saltando i giorni di chiusura", M.format(", saltando i giorni di chiusura del centro"), "Il centro è chiuso il 9 febbraio.", SENZA((9, 2))),
        ("tolte le chiusure", "Mi prepari il calendario delle lezioni, ogni martedì dal 12 gennaio al 30 marzo, tolte le chiusure? L'avviso è nei Documenti.", "Il centro è chiuso il 9 febbraio.", SENZA((9, 2))),
        ("certi giorni è chiuso", "Tutti i martedì dal 12 gennaio al 30 marzo faccio pilates; il centro certi giorni è chiuso, l'avviso è nei Download. Mi fai il calendario?", "Avviso. Il centro è chiuso il 9 febbraio.", SENZA((9, 2))),
        ("con le barre", M.format(""), "Giorni di chiusura\n- dal 08/02/2027 al 10/02/2027: lavori\n- 16/03/2027: assemblea", SENZA((9, 2), (16, 3))),
        ("con le barre, senza l'anno", M.format(""), "Chiusura per lavori: dal 8/2 al 12/2.", SENZA((9, 2))),
        ("anno corto", M.format(""), "Chiuso dal 08/02/27 al 10/02/27.", SENZA((9, 2))),
        ("dall'8 all'11", M.format(""), "Chiuso dall'8 all'11 febbraio.", SENZA((9, 2))),
        ("dall'8 febbraio all'11", M.format(""), "Chiusi dall'8 febbraio all'11 per la fiera.", SENZA((9, 2))),
        ("la settimana dall'8 al 14", M.format(""), "Chiuso la settimana dall'8 al 14 febbraio.", SENZA((9, 2))),
        ("fino al 20 gennaio", M.format(""), "Il centro è chiuso fino al 20 gennaio.", SENZA((12, 1), (19, 1))),
        ("chiuso per ferie, riapre", M.format(""), "Chiuso per ferie, riapriamo mercoledì 20 gennaio.", SENZA((12, 1), (19, 1))),
        ("col trattino", M.format(""), "CHIUSO 8-12 febbraio 2027, 16/3 e 23/3", SENZA((9, 2), (16, 3), (23, 3))),
        ("trattino e barre", M.format(""), "Chiuso: 9-10/2 e 16/3", SENZA((9, 2), (16, 3))),
        ("e riapre martedì 16", M.format(""), "Il centro resta chiuso da lunedì 8 febbraio a lunedì 15 febbraio e riapre martedì 16 febbraio.", SENZA((9, 2))),
        ("riapre, e poi la chiusura", M.format(""), "Il centro riapre il 16 febbraio dopo la chiusura dall'8 al 15 febbraio.", SENZA((9, 2))),
        ("dal 9, e riapre", M.format(""), "Chiuso dal 9 febbraio, si riapre martedì 23 febbraio.", SENZA((9, 2), (16, 2))),
        ("invece l'altro è aperto", M.format(""), "Martedì 9 febbraio il centro è chiuso, invece il 16 febbraio è regolarmente aperto.", SENZA((9, 2))),
        ("non è chiuso", M.format(""), "Il 9 febbraio il centro non è chiuso.\nIl 16 marzo è chiuso per assemblea.", SENZA((16, 3))),
        ("le iscrizioni", M.format(""), "Le iscrizioni si chiudono il 19 gennaio.\nIl centro è chiuso il 9 febbraio, disdette entro il 2 febbraio.", SENZA((9, 2))),
        ("si recupera", M.format(""), "La lezione del 9 febbraio è sospesa e si recupera martedì 30 marzo.", SENZA((9, 2))),
        ("aperto tranne", M.format(""), "Il centro è aperto tutti i giorni tranne il 9 e il 16 febbraio.", SENZA((9, 2), (16, 2))),
        ("non è aperto", M.format(""), "Il 9 febbraio il centro non è aperto.", SENZA((9, 2))),
        ("gli altri giorni aperto", M.format(", dalle 18 alle 20"), "Chiuso il 9 febbraio, gli altri giorni aperto dalle 9 alle 22.", SENZA((9, 2))),
        ("la mattina del 9 chiuso", M.format(", dalle 18 alle 20"), "Il 9 febbraio mattina chiuso per disinfestazione.\nIl 16 febbraio aperto solo la mattina.", SENZA((16, 2))),
        ("dalle 14 chiuso", M.format(", dalle 18 alle 20"), "Martedì 9 febbraio 2027 dalle 14 chiuso per il torneo.", SENZA((9, 2))),
        ("gli orari della settimana", PAL, "Orari: lunedì-venerdì 9-22, sabato 9-12, domenica chiuso.\nChiusure straordinarie: 12 febbraio, 17 marzo; il bar resta aperto.", SENZA((12, 2), (17, 3), tutte=GIN)),
        ("la palestra", PAL, "PALESTRA VERDE\nChiusure:\n- mercoledì 6 gennaio\n- da venerdì 12 a lunedì 15 febbraio (Carnevale)\n- venerdì 19 marzo, san Giuseppe\nRiapertura regolare martedì 16 febbraio. Info 333 5550142.", SENZA((12, 2), (15, 2), (19, 3), tutte=GIN)),
        ("la scuola", "Il doposcuola è dal lunedì al venerdì, da gennaio a marzo 2027, alle 15. Il calendario della scuola è in calendario.txt: fammi il registro.", "Calendario scolastico 2026/2027\nVacanze di Natale: dal 23 dicembre 2026 al 6 gennaio 2027, si riprende giovedì 7 gennaio.\nCarnevale: lezioni sospese lunedì 8 e martedì 9 febbraio.\nVacanze di Pasqua: dal 25 al 30 marzo.",
         [d for d in LEZIONI(range(5), D(2027, 1, 7), D(2027, 3, 31)) if d not in (D(2027, 2, 8), D(2027, 2, 9)) and not D(2027, 3, 25) <= d <= D(2027, 3, 30)]),
        ("la piscina", "Nuoto libero ogni giovedì dal 14 gennaio al 25 marzo, dalle 19 alle 20. Mi fai il foglio? Le chiusure sono nel file della piscina", "PISCINA BLU - avviso ai soci\nLa vasca resta chiusa dal 1° al 5 febbraio per il cambio dell'acqua.\nGiovedì 11 marzo chiude alle 18 per le gare.\nGiovedì 18 marzo si apre alle 15.", SENZA((4, 2), (11, 3), tutte=LEZIONI((3,), D(2027, 1, 14), D(2027, 3, 25)))),
        ("la biblioteca", "Il gruppo di lettura è ogni venerdì dal 15 gennaio al 26 marzo alle 17, in biblioteca. Le chiusure sono nell'avviso, fammi il calendario", "BIBLIOTECA\nChiusa il lunedì.\nChiusa anche venerdì 5 e sabato 6 febbraio per inventario; venerdì 12 febbraio aperta regolarmente.\nVenerdì 26 marzo chiusa il pomeriggio.", SENZA((5, 2), (26, 3), tutte=LEZIONI((4,), D(2027, 1, 15), D(2027, 3, 26))))):
    c = G.conta(chiede, {"a": avviso}, OGGI)
    ver(bool(c) and c["giorni"] == giusti and not c["incerti"], f"i giorni giusti: {nome}", c and ([str(d) for d in c["giorni"]], c["saltano"], c["incerti"]))
    s = {"giorni_aperti": c, "chiesto": chiede, "messages": [{"role": "user", "content": chiede}]}
    a = presenze(giusti)[0][1]
    ver(G.togli(s, a) == (a, "", ""), f"il calendario giusto resta identico: {nome}", G.togli(s, a)[1:])

# ---- quando non si capisce ci si tira indietro: qualunque calendario abbia fatto l'AI, resta com'e'
GM, UNO = "Ho il corso il martedì{}, da gennaio a marzo{}. Le chiusure stanno nell'avviso. Mi fai il foglio presenze?", "Il centro è chiuso il 9 febbraio e il 18 marzo."
for nome, chiede, avviso in (
        ("tranne la prima settimana di febbraio", GM.format("", ", tranne la prima settimana di febbraio che sono via"), UNO), ("una settimana sì e una no", GM.format(", una settimana sì e una no", ""), UNO), ("ogni due settimane", GM.format(" ogni due settimane", ""), UNO),
        ("a settimane alterne", GM.format(" a settimane alterne", ""), UNO), ("a febbraio sono via", GM.format("", ", ma la seconda settimana di febbraio non ci sono"), UNO), ("saltando il Carnevale", GM.format("", ", saltando il Carnevale"), UNO), ("due giorni con persone diverse", "Anna viene il lunedì e Bruno il martedì, da gennaio a marzo. Le chiusure sono nell'avviso, fammi il foglio", UNO),
        ("a febbraio chiuso", M.format(""), "A febbraio il centro è chiuso per lavori."), ("la settimana di Carnevale", M.format(""), "Chiuso il 16 marzo.\nChiuso anche nella settimana di Carnevale."), ("il primo martedì del mese", M.format(""), "Chiuso il 16 marzo e il primo martedì del mese."), ("un giorno, e ogni lunedì", M.format(""), "Chiuso il 16 marzo e tutti i lunedì di febbraio."), ("da una data in poi", M.format(""), "Il centro è chiuso dal 9 febbraio."),
        ("tutti i giorni tranne", M.format(""), "Chiuso tutti i giorni tranne il 9 febbraio."), ("i giorni senza il mese", M.format(""), "Chiusure di febbraio\n- martedì 9\n- martedì 16"), ("il martedì è chiuso", M.format(""), "Il martedì il centro è chiuso.")):
    ver(G.conta(chiede, {"a": avviso}, OGGI) is None, f"non si sa, e non si conta: {nome}", G.conta(chiede, {"a": avviso}, OGGI))
# chiuso solo in parte, o un altro posto, o una festa di cui l'avviso non parla: che l'AI lo metta o lo tolga, va bene
for nome, chiede, avviso, dubbio in (("la segreteria", M.format(""), "La segreteria è chiusa il 9 febbraio, le lezioni si tengono regolarmente.\nIl centro è chiuso il 16 marzo.", D(2027, 2, 9)), ("la mattina, e l'ora non si sa", M.format(""), "Il 9 febbraio chiuso la mattina.\nIl 16 marzo chiuso.", D(2027, 2, 9)),
                                     ("la palestra, e il corso e' in piscina", "Ho nuoto in piscina tutti i martedì dal 12 gennaio al 30 marzo, mi fai il foglio?", "La palestra resta chiusa il 9 febbraio.\nLa piscina è chiusa il 16 marzo.", D(2027, 2, 9)), ("spostata", M.format(""), "La lezione di martedì 9 febbraio è spostata a mercoledì 10 febbraio.\nChiuso il 16 marzo.", D(2027, 2, 9)),
                                     ("il 2 giugno", "Tutti i mercoledì dal 7 aprile al 30 giugno. Le chiusure stanno in avviso.txt. Fammi il foglio presenze in Excel.", "Chiuso il 14 aprile e il 16 marzo.", D(2027, 6, 2)), ("un avviso dell'anno prima", M.format(""), "Chiusure 2026\n- 9 febbraio\n- 24 febbraio 2026", D(2027, 2, 9))):
    c = G.conta(chiede, {"a": avviso}, OGGI)
    tutte = LEZIONI((2,), D(2027, 4, 7), D(2027, 6, 30)) if "giugno" in chiede else MAR
    buone = [d for d in tutte if not c or d not in [x for x, _p in c["saltano"]]]
    for quale, giorni in (("messo", buone), ("tolto", [d for d in buone if d != dubbio])):
        s, a = {"giorni_aperti": c, "chiesto": chiede, "messages": [{"role": "user", "content": chiede}]}, presenze(giorni)[0][1]
        ver(dubbio in buone and G.togli(s, a) == (a, "", ""), f"nel dubbio resta com'e' ({nome}, {quale})", (c and c["saltano"], G.togli(s, a)[1:]))
    ver(not c or f"{dubbio:%d/%m/%Y}" in G.nota({"documenti_letti": {"a": avviso}}, chiede, {"a": avviso}).replace(f", {G._detto(dubbio)}", "", 1), f"e lo dice ({nome})", G.nota({"documenti_letti": {"a": avviso}}, chiede, {"a": avviso}))
c = G.conta(M.format(", saltate i festivi").replace("martedì", "venerdì").replace("30 marzo", "30 giugno"), {"a": "Chiuso il 9 aprile."}, OGGI)
ver(c and [d for d, _p in c["saltano"]] == [D(2027, 4, 9)], "«saltate i festivi»: nessuno cade di venerdì", c)
c = G.conta(M.format(", tranne i festivi").replace("martedì", "mercoledì").replace("30 marzo", "30 giugno"), {"a": "Chiuso il 7 aprile."}, OGGI)
ver(c and [d for d, _p in c["saltano"]] == [D(2027, 4, 7), D(2027, 6, 2)], "«tranne i festivi»: il 2 giugno salta", c)

# ---- quello che si dice e' vero
c = G.conta(M.format(""), {"a": "Chiuso il 9 febbraio."}, OGGI)
S2 = lambda: {"giorni_aperti": c, "chiesto": "x", "messages": [{"role": "user", "content": "x"}]}  # noqa: E731
ver("nel file sono 3:" in G.togli(S2(), presenze([d for d in MAR if d.month == 2])[0][1])[1], "il numero e' quello dei giorni che ci sono nel file", G.togli(S2(), presenze([d for d in MAR if d.month == 2])[0][1])[1])
ver(G.togli({**S2(), "giorni_detti": True}, presenze(MAR, "x")[0][1])[2].startswith("NON CREATO"), "il segno lasciato dal programma di un viaggio (giorno_per_giorno.py) non fa cadere niente")
s = {"documenti_letti": {"a": "Chiuso il 9 febbraio."}}
G.nota(s, M.format(""), {"a": "Chiuso il 9 febbraio."})
s["documenti_letti"]["b"] = "Chiuso anche il 16 marzo."
ver("Sono 10" in G.nota(s, M.format(""), {"b": "Chiuso anche il 16 marzo."}) and len(s["giorni_aperti"]["giorni"]) == 10, "un secondo avviso letto dopo: si riconta", s.get("giorni_aperti"))
s["documenti_letti"]["c"] = "A marzo il centro è chiuso per lavori."
ver(G.nota(s, M.format(""), {"c": s["documenti_letti"]["c"]}) == "" and not s.get("giorni_aperti"), "e se il terzo non si capisce non si conta piu'", s.get("giorni_aperti"))

# ---- tutto insieme, con la richiesta in una frase sola
pulita()
(DOC / "iscritti.txt").write_text("Ada Po\nIvo Neri\n", encoding="utf-8")
(DOC / "chiusure.txt").write_text("Il centro resta chiuso da lunedì 8 febbraio a lunedì 15 febbraio e riapre martedì 16 febbraio.\n", encoding="utf-8")
oggi = datetime.date.today()
if oggi.year == 2027 and oggi < D(2027, 2, 1):   # le date della richiesta sono senza l'anno
    r, volte = jack("Mi fai in Excel il foglio presenze, una colonna per ogni lezione: tutti i martedì dal 12 gennaio al 30 marzo, saltando i giorni di chiusura del centro. I nomi sono in iscritti.txt, le chiusure in chiusure.txt, nei Documenti. Salvalo sul desktop.", LEGGI, presenze(SENZA((9, 2))), *["Fatto: il foglio è sul desktop."] * 3)
    t = testata()
    ver(t and [v.date() for v in t[0][1:-1]] == SENZA((9, 2)) and "ho tolto" not in str(volte[-1]) and "NON CREATO" not in str(volte[-1]), "il foglio giusto arriva com'e'", t[:1])

t0 = time.time()
for brutto in ("chiuso il " * 20_000, "dal 8 al " * 20_000, "1, 2, 3, " * 20_000, ("martedì " * 30 + "\n") * 2000, "chiuso 1 e 2 e 3 e " * 9000, "9/2 " * 50_000, "chiuso e riapre, " * 12_000, "chiuso il 9 febbraio e aperto il 10 febbraio, " * 4_000, "Chiusure\n" + "9 e 16\n" * 20_000, "dall'8 all'" * 20_000, "chiuso lunedì, " * 12_000, "dal 8/2/2027 - " * 12_000, "9 febbraio chiuso\n" * 4_000):
    G.conta(CHIEDE, {"a": brutto}, OGGI)
    G.conta("tutti i martedì dal 12 gennaio al 25 marzo " + brutto, {"a": AVVISO}, OGGI)
ver(time.time() - t0 < 4, "svelto anche coi testi enormi", round(time.time() - t0, 2))
# ---- mesi interi, e un giorno della settimana in un mese solo (1/1/2027)
import datetime as _dt  # noqa: E402
ESTATE = (_dt.date(2027, 6, 1), _dt.date(2027, 9, 30))
quanti = lambda t: None if (r := G.chiusure(t, *ESTATE)) is None else [(min(g).isoformat()[5:], max(g).isoformat()[5:], len(g)) for g, _o, _f in r]  # noqa: E731
for detto, atteso in (("Il centro è chiuso ad agosto.", [("08-01", "08-31", 31)]), ("Chiuso per tutto il mese di luglio", [("07-01", "07-31", 31)]), ("La piscina resta chiusa a luglio e agosto", [("07-01", "08-31", 62)]), ("Chiuso da luglio a settembre", [("07-01", "09-30", 92)]),
                      ("Chiusi in agosto, riapriamo il 1 settembre", [("08-01", "08-31", 31)]), ("Chiuso il lunedì ad agosto", [("08-02", "08-30", 5)]), ("Chiuso il lunedì", [("06-07", "09-27", 17)]), ("Chiuso il lunedì a gennaio", []), ("Chiuso a dicembre", []), ("Aperto ad agosto", []),
                      ("Chiuso due settimane ad agosto", None), ("Chiuso per ferie ad agosto", None), ("Chiuso i primi quindici giorni di agosto", None), ("Chiuso ad agosto e il 24 giugno", None), ("Chiuso il primo lunedì di agosto", None)):
    ver(quanti(detto) == atteso, f"mesi: {detto}", quanti(detto))
fine()
