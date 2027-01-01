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
t0 = time.time()
for brutto in ("chiuso il " * 20_000, "dal 8 al " * 20_000, "1, 2, 3, " * 20_000, ("martedì " * 30 + "\n") * 2000, "chiuso 1 e 2 e 3 e " * 9000, "9/2 " * 50_000):
    G.conta(CHIEDE, {"a": brutto}, OGGI)
    G.conta("tutti i martedì dal 12 gennaio al 25 marzo " + brutto, {"a": AVVISO}, OGGI)
ver(time.time() - t0 < 4, "svelto anche coi testi enormi", round(time.time() - t0, 2))
fine()
