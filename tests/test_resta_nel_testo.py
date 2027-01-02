"""Il dato di prima rimasto in un altro punto del documento, la riga da togliere con «togli», e il foglio dell'altro mese (1/1/2027)."""
import time

from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import docx

from app import documento_detto as DD, resta_nel_testo as R

FILE = "Documenti/programma sagra.docx"
TESTO = """Sagra della zucca, 16 e 17 ottobre
Sabato 16 ottobre
Ora | Che cosa | Dove
12:30 | Pranzo degli alpini | Tendone
15:00 | Lotteria | Piazza del Pozzo
Domenica 17 ottobre
Ora | Che cosa | Dove
12:30 | Pranzo della sagra | Tendone
16:30 | Concerto della banda | Piazza del Pozzo
Il pranzo della sagra comincia puntuale alle 12.30, si mangia su prenotazione. Il menu costa 15 euro.
Per prenotare: Fulvio, 333 5550101, entro giovedì.
Pro Loco - prenotazioni: Fulvio 333 5550101"""
CHIEDE = "la domenica va tutto un'ora dopo. e per le prenotazioni non c'è più fulvio ma ines, il numero è 333 5550102, cambialo dove c'è"


def dopo(*cambi, chiesto=CHIEDE, testo=TESTO):
    s, n = {"documenti_letti": {FILE: testo}}, ""
    for cerca, nuovo in cambi:
        a = {"azione": "cambia_testo", "file": [FILE], "cerca": cerca, "testo": nuovo}
        R.segna(s, "cambia_testo", a, {"quanti": 1})
        n = R.nota(s, a, chiesto)
    return n, s


n, s = dopo(("Fulvio, 333 5550101", "Ines, 333 5550102"))
ver("Pro Loco - prenotazioni" in n and "333 5550101" in n and "«Fulvio»" in n, "il nome e il telefono di prima, in fondo", n)
ver("Pro Loco" in R.manca(s, "Fatto: adesso c'è Ines.", CHIEDE) and not R.manca(s, "Fatto: adesso c'è Ines.", CHIEDE), "se risponde e c'è ancora si dice, una volta sola")
n, s = dopo(("Fulvio, 333 5550101", "Ines, 333 5550102"), ("Fulvio 333 5550101", "Ines 333 5550102"))
ver(not n and not R.manca(s, "Fatto.", CHIEDE), "cambiato dappertutto: niente da dire", n)
n, s = dopo(("12:30 | Pranzo della sagra | Tendone", "13:30 | Pranzo della sagra | Tendone"))
ver("comincia puntuale alle 12.30" in n and "alpini" not in n, "l'ora nella frase, non la riga di un altro giorno", n)
n, s = dopo(("12:30 | Pranzo della sagra | Tendone", "13:30 | Pranzo della sagra | Tendone"), ("comincia puntuale alle 12.30", "comincia puntuale alle 13.30"))
ver(not R.manca(s, "Fatto.", CHIEDE), "cambiata anche nella frase")
n, _s = dopo(("Menu adulti | 15 euro", "Menu adulti | 18 euro"), testo="Menu adulti | 15 euro\nMenu bimbi | 15 euro\nIl menu adulti costa 15 euro a testa.", chiesto="il menu adulti adesso costa 18 euro")
ver("a testa" in n and "bimbi" not in n, "il prezzo nella frase", n)

ZITTO = [
    (("16:30 | Concerto della banda | Piazza del Pozzo", "17:30 | Concerto della banda | Piazza del Pozzo"),),
    (("Lotteria", "Tombola"),),
    (("entro giovedì", "entro venerdì"),),
    (("Il menu costa 15 euro", "Il menu costa 15 euro, bibite escluse"),),
]
for cambi in ZITTO:
    n, s = dopo(*cambi)
    ver(not n and not R.manca(s, "Fatto.", CHIEDE), f"tace: {cambi[0]}", n)
TAVOLI = "Tavolo 1: Marco, Ada, Piero\nTavolo 2: Nora, Gino\nMarco porta il vino"
n, s = dopo(("Tavolo 1: Marco, Ada, Piero", "Tavolo 1: Ada, Piero"), ("Tavolo 2: Nora, Gino", "Tavolo 2: Nora, Gino, Marco"), testo=TAVOLI, chiesto="sposta Marco al tavolo 2")
ver(not n and not R.manca(s, "Fatto.", "sposta Marco al tavolo 2"), "«sposta Marco» non è «togli Marco da ogni parte»", n)
n, s = dopo(("Referente: Bruno, 333 5550103", "Referente: Carla"), testo="Referente: Bruno, 333 5550103\nCuoco: Bruno", chiesto="la referente della gita è Carla")
ver(not n, "un nome mai detto da sostituire si lascia", n)
ver(not R.manca(dopo(("Fulvio, 333 5550101", "Ines, 333 5550102"))[1], "Ho cambiato Ines. In fondo è rimasto il numero di prima, l'ho lasciato com'era.", CHIEDE), "se lo dice da sé, va bene")
s = {"documenti_letti": {FILE: TESTO}}
R.segna(s, "cambia_testo", {"file": FILE, "cerca": "Fulvio, 333 5550101", "testo": "Ines, 333 5550102"}, {"quanti": 1})
R.segna(s, "annulla", {"file": FILE}, {"quanti": 1})
ver(not R.manca(s, "Ho rimesso com'era.", CHIEDE), "annullato: non conta più")

RIGA = "15:00 | Lotteria | Piazza del Pozzo"
for testo in ("rimuovi questa riga", "", "togli la riga", "15:00 || Piazza del Pozzo", "| |", "remove this row", "(vuoto)"):
    a = R.togli_e_basta({"azione": "cambia_testo", "togli": True, "cerca": RIGA, "testo": testo})
    ver(not a.get("testo"), f"da togliere: «{testo}»", a)
for a in ({"azione": "cambia_testo", "togli": True, "cerca": RIGA, "testo": "16:00 | Lotteria | Piazza del Pozzo"}, {"azione": "cambia_testo", "cerca": RIGA, "testo": "15:00 || Piazza del Pozzo"}, {"azione": "cambia_testo", "togli": True, "cerca": "togli la tombola", "testo": "togli la lotteria"}):
    ver(R.togli_e_basta(dict(a)) == a, f"resta com'è: «{a['testo']}»")

for nome, detto, altro in (("Documenti/ore Rita gennaio.xlsx", "In ore Rita febbraio metti le ore", True), ("Documenti/ore Rita gennaio.xlsx", "nel foglio di prima metti anche il totale", False), ("Documenti/spese 2026.xlsx", "e le spese del 2027?", True),
                           ("Documenti/ore Rita gennaio.xlsx", "copia quelle di gennaio in febbraio", False), ("Documenti/clienti.xlsx", "e quelli di marzo?", False), ("Documenti/ore settembre.xlsx", "e a settembre quante?", False)):
    ver(DD._altro_periodo(nome, detto) == altro, f"altro periodo? «{detto}»: {altro}")

for t in ("333 " * 50_000, "a | " * 50_000, "12.30 " * 30_000, "A" * 200_000, "x\n" * 100_000):
    i = time.perf_counter()
    dopo((t[:600], "b"), (t, "13.30 c"), testo=t)
    R.togli_e_basta({"azione": "cambia_testo", "togli": True, "cerca": t, "testo": t})
    DD._altro_periodo(t, t)
    ver(time.perf_counter() - i < 1, f"non si impunta: {t[:6]!r}", time.perf_counter() - i)


def casa():
    pulita()
    DOC.mkdir(parents=True, exist_ok=True)
    d = docx.Document()
    d.add_paragraph("Sagra della zucca")
    t = d.add_table(rows=0, cols=3)
    for r in (("12:30", "Pranzo della sagra", "Tendone"), ("15:00", "Lotteria", "Piazza del Pozzo")):
        for c, x in zip(t.add_row().cells, r):
            c.text = x
    d.add_paragraph("Il pranzo comincia puntuale alle 12.30, si mangia su prenotazione.")
    d.add_paragraph("Per prenotare: Fulvio, 333 5550101, entro giovedì.")
    d.sections[0].footer.paragraphs[0].text = "Pro Loco - prenotazioni: Fulvio 333 5550101"
    d.save(DOC / "programma sagra.docx")


def adesso():
    d = docx.Document(DOC / "programma sagra.docx")
    return "\n".join([*(p.text for p in d.paragraphs), *(" | ".join(c.text for c in r.cells) for r in d.tables[0].rows), d.sections[0].footer.paragraphs[0].text])


SUO = {"azione": "cambia_testo", "file": FILE}
INTERA = "nel programma sagra.docx che sta nei documenti il pranzo va un'ora dopo, la lotteria non si fa più, e per le prenotazioni non c'è più fulvio ma ines, il numero è 333 5550102, cambialo dove c'è"
casa()
r, volte = jack(INTERA, [("pc_file_leggi", {"azione": "leggi", "file": FILE})],
                [("pc_file_cambia", {**SUO, "cerca": "12:30 | Pranzo della sagra | Tendone", "testo": "13:30 | Pranzo della sagra | Tendone"}), ("pc_file_cambia", {**SUO, "cerca": "Fulvio, 333 5550101", "testo": "Ines, 333 5550102"})],
                [("pc_file_cambia", {**SUO, "cerca": "15:00 | Lotteria | Piazza del Pozzo", "testo": "rimuovi questa riga", "togli": True})],
                [("pc_file_cambia", {**SUO, "cerca": "alle 12.30", "testo": "alle 13.30"}), ("pc_file_cambia", {**SUO, "cerca": "Fulvio 333 5550101", "testo": "Ines 333 5550102"})],
                "Fatto: pranzo alle 13:30, lotteria tolta, e per prenotare c'è Ines, 333 5550102.")
note = [str(m.get("content")) for v in volte for m in v if "c'e' ancora «" in str(m.get("content"))]
ver(any("12.30" in n for n in note) and any("Pro Loco" in n for n in note), "giro intero: l'AI lo sa subito, anche del piè di pagina", [n[-400:] for n in note][:2])
t = adesso()
ver("Fulvio" not in t and "5550101" not in t and "12.30" not in t and "12:30" not in t and "Lotteria" not in t and "Piazza del Pozzo" not in t and t.count("Ines") == 2, "e il documento è giusto dappertutto", t)
casa()
r, volte = jack(INTERA, [("pc_file_leggi", {"azione": "leggi", "file": FILE})], [("pc_file_cambia", {**SUO, "cerca": "Fulvio, 333 5550101", "testo": "Ines, 333 5550102"})], "Fatto.", [("pc_file_cambia", {**SUO, "cerca": "Fulvio 333 5550101", "testo": "Ines 333 5550102"})], "Fatto: adesso c'è Ines dappertutto.")
ver("Fulvio" not in adesso(), "risponde troppo presto: torna a cambiarlo", adesso())
# «togli il servizio audio»: in tabella e' il nome della riga, e se ne va la riga (1/1/2027)
ERR = "«preventivo.docx» «Servizio audio» e' una casella di una tabella, e toglierla da sola lascerebbe il buco. Sta in questa riga: «Servizio audio | 1 | 280,00 €». Per togliere una riga intera ripeti con «cerca» = tutta quella riga"
VIA = {"azione": "cambia_testo", "file": ["p.docx"], "cerca": "Servizio audio", "togli": True}
for detto in ("togli il servizio audio", "il servizio audio non lo vogliono più", "leva l'audio dal preventivo", "remove the audio service"):
    ver((R.la_riga_intera(VIA, ERR, detto) or {}).get("cerca") == "Servizio audio | 1 | 280,00 €", f"tutta la riga: {detto}")
ver(R.la_riga_intera({**VIA, "cerca": "280,00 €"}, ERR, "togli il prezzo dell'audio") is None, "una casella in mezzo alla riga no")
ver(R.la_riga_intera(VIA, ERR, "il servizio audio lo fa Ugo") is None, "se non ha chiesto di togliere no")
ver(R.la_riga_intera({**VIA, "togli": None}, ERR, "togli il servizio audio") is None and R.la_riga_intera(VIA, "Errore: il PC e' spento", "togli il servizio audio") is None and R.la_riga_intera({}, None, None) is None, "un altro errore no, e non cade")

# più parole in una chiamata sola (2/1/2027)
for a, n in (({"cerca": ["{{nome}}", "{{corso}}"], "testo": ["Ferri", "yoga"]}, 2), ({"cerca": ["a", "b"], "togli": True}, 2), ({"cerca": ["a"], "testo": "b"}, 1), ({"cerca": ["a", "b"], "testo": ["x"]}, 0), ({"cerca": ["a", "b"], "testo": "x"}, 0),
             ({"cerca": "a", "testo": "b"}, 0), ({"cerca": ["a", ""], "testo": ["x", "y"]}, 0), ({"cerca": ["a", None], "testo": ["x", "y"]}, 0), ({"cerca": []}, 0), ({}, 0), ({"cerca": ["x"] * 31, "testo": ["y"] * 31}, 0)):
    ver(len(R.una_per_una(a)) == n, f"una per una: {str(a)[:60]}", R.una_per_una(a))
pulita()
d = docx.Document()
for t in ("Gentile {{nome}},", "il corso di {{corso}} comincia il {{giorno}}."):
    d.add_paragraph(t)
d.save(DOC / "lettera.docx")
r, v = jack("Nella lettera nei Documenti metti Ferri al posto di {{nome}}, yoga al posto di {{corso}} e 7 gennaio al posto di {{giorno}}", [("pc_file_leggi", {"azione": "leggi", "file": "Documenti/lettera.docx"})],
            [("pc_file_cambia", {"azione": "cambia_testo", "file": ["Documenti/lettera.docx"], "cerca": ["{{nome}}", "{{corso}}", "{{giorno}}"], "testo": ["Ferri", "yoga", "7 gennaio"]})], "Fatto.")
ver([p.text for p in docx.Document(DOC / "lettera.docx").paragraphs] == ["Gentile Ferri,", "il corso di yoga comincia il 7 gennaio."], "tutte e tre nella lettera", ([p.text for p in docx.Document(DOC / "lettera.docx").paragraphs], [m["content"][:500] for m in v[-1] if m.get("role") == "tool"]))
fine()
