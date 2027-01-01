"""«Entro che giorno li devo avvisare?»: cinque giorni dal 29 dicembre è il 3 gennaio, e Jack diceva il 4 (1/1/2027)."""
import datetime
import time

from casa_finta import DOC, fine, jack, pulita, ver

from app import entro_giorni as E

D = datetime.date
OGGI = D(2027, 1, 1)
CHIEDE = "senti martedì ventinove dicembre mi si è rotto un tubo dentro al muro, io ho l'assicurazione della casa, il foglio è polizza.txt nei documenti. Mi dici entro che giorno li devo avvisare e come si fa"
POLIZZA = "POLIZZA CASA\nBisogna avvisarci entro 5 giorni da quando è successo.\nIl giorno in cui è successo non si conta. Si contano anche sabati, domeniche e feste.\nSi avvisa per iscritto, con una mail a danni@posta.test.\nPer informazioni: 333 5550718, dal lunedì al venerdì."
s = {}
n = E.nota(s, CHIEDE, {"Documenti/polizza.txt": POLIZZA}, OGGI)
ver("domenica 3 gennaio 2027" in n and "martedì 29 dicembre 2026" in n and "fra 2 giorni" in n and n.count("\n- ") == 1, "29 dicembre piu' cinque: domenica 3 gennaio", n)
ver("domenica 3 gennaio" in E.manca(s, "Devi avvisarli **entro lunedì 4 gennaio 2027** (5 giorni).") and not E.manca(s, "Devi avvisarli entro lunedì 4 gennaio 2027"), "il 4 si corregge, una volta sola")
for giusta in ("Avvisali entro domenica 3 gennaio 2027.", "Hai tempo fino al 3 gennaio.", "Avvisali entro il 3/1/2027", "La polizza vale fino al 28 febbraio 2027", "Il conto è del 4 gennaio", "", None):
    ver(E.manca({"entro_contati": s["entro_contati"]}, giusta) == "", f"va bene: {str(giusta)[:45]}", E.manca({"entro_contati": s["entro_contati"]}, giusta))

# ---- le altre regole
for chiesto, testo, fine_ in (("La fattura è arrivata il 3 dicembre 2026, entro quando la pago?", "Pagamento entro 30 giorni dal ricevimento della fattura", D(2027, 1, 2)), ("Il pacco è arrivato ieri, fino a quando posso renderlo?", "Hai quattordici giorni di tempo dalla consegna per restituire il prodotto", D(2027, 1, 14)),
                              ("Ho ricevuto la lettera il 23/12/2026, per quando devo rispondere?", "La risposta va data entro 5 giorni lavorativi dal ricevimento", D(2026, 12, 31)), ("Sono caduto sabato 26 dicembre, entro quando mando il certificato?", "Il certificato va inviato entro e non oltre tre giorni dall'infortunio", D(2026, 12, 29)),
                              ("la multa è del 30 novembre 2026, quanto tempo ho per il ricorso?", "Il ricorso si presenta entro due mesi dalla notifica", D(2027, 1, 30)), ("disdetta mandata il 31 dicembre 2026, quando scade?", "Il contratto cessa dopo 2 mesi dalla disdetta", D(2027, 2, 28)),
                              ("l'ho comprato oggi pomeriggio, entro quando lo cambio?", "Cambi entro due settimane dall'acquisto", D(2027, 1, 15))):
    s = {}
    n = E.nota(s, chiesto, {"a.txt": testo}, OGGI)
    ver(s.get("entro_contati") and s["entro_contati"][0]["fine"] == fine_, f"{testo[:55]} -> {fine_:%d/%m/%Y}", (n, s))
for chiesto, testo in (("Mi riassumi la polizza? Il tubo si è rotto il 29 dicembre", POLIZZA), ("Entro quando li devo avvisare?", POLIZZA), (CHIEDE, "La polizza vale 12 mesi.\nAperti 5 giorni su 7."), (CHIEDE, "Arrivo in 24 ore"), ("", ""), (None, None)):
    ver(E.nota({}, chiesto, {"a": testo}, OGGI) == "", f"niente da contare: {str(chiesto)[:40]}", E.nota({}, chiesto, {"a": testo}, OGGI))

# ---- tutto insieme
pulita()
(DOC / "polizza.txt").write_text(POLIZZA, encoding="utf-8")
oggi = datetime.date.today()
quando = oggi - datetime.timedelta(3)
chiede = CHIEDE.replace("martedì ventinove dicembre", f"il {quando.day} {E._MESI[quando.month - 1]}")
giusto, sbagliato = (E._bella(quando + datetime.timedelta(k)) for k in (5, 6))
r, volte = jack(chiede, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/polizza.txt"]})], f"Devi avvisarli entro {sbagliato}, per iscritto, con una mail a danni@posta.test.", f"Devi avvisarli entro {giusto}, per iscritto, con una mail a danni@posta.test.", "Devi avvisarli.")
ver(giusto in r["reply"] and sbagliato not in r["reply"], "la data sbagliata torna indietro, e arriva quella giusta", r["reply"][:300])
t0 = time.time()
for brutto in ("entro 5 giorni " * 20_000, "entro il termine di " * 20_000, "5 giorni da " * 30_000, "29 dicembre " * 20_000):
    E.nota({}, CHIEDE, {"a": brutto}, OGGI)
    E.nota({}, CHIEDE + brutto, {"a": POLIZZA}, OGGI)
    E.manca({"entro_contati": [{"da": OGGI, "fine": OGGI, "quanti": 5, "che": "giorni", "frase": "x"}]}, brutto)
ver(time.time() - t0 < 4, "svelto", round(time.time() - t0, 2))
fine()
