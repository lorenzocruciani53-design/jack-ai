"""Sotto la firma niente telefoni, mail e indirizzi che nessuno ha detto (app/recapiti_inventati.py, 26/12/2026). Senza AI. Nomi, vie e numeri sono inventati."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casa_finta as c  # noqa: E402

from app import recapiti_inventati as X  # noqa: E402

ver = c.ver
CHIESTO = "Fammi una lettera in Word per il Centro Formazione Verdolini dove chiedo di rifare i corsi. La lettera la firmo io, Nadia Ferri, della Falegnameria Ferri."
LETTERA = ("Oggetto: rifacimento corsi\n\nGentile Centro Formazione Verdolini,\n\nvi chiedo di rifare i corsi di Denis Galli (06/11/2026) e Marco Bruni (12/02/2027).\n\nCordiali saluti,\nNadia Ferri\nTitolare, Falegnameria Ferri\n")


def st(chiesto=CHIESTO, **altro):
    return {"messages": [{"role": "user", "content": chiesto}], "chiesto": chiesto, "richiesta_intera": chiesto, "user_message": chiesto, **altro}


def fai(testo, s=None, **altro):
    a, nota, no = X.pulito(s or st(), {"formato": "word", "titolo": "Lettera", "sezioni": [{"titolo": "", "testo": testo}], **altro})
    return a["sezioni"][0]["testo"], nota, no


# ---- quello che va via
t, nota, no = fai(LETTERA + "Via dell'Artigianato 5\nTel. 0773 123456\n\nData: 26 dicembre 2026")
ver(t == LETTERA + "\nData: 26 dicembre 2026" and "0773 123456" in nota and "Via dell'Artigianato 5" in nota and not no, "la via e il telefono inventati sotto la firma", (t[-120:], nota))
for coda, resta in (("Tel: 333 1234567", ""), ("Cell. 333-1234567 - Email: nadia.ferri@esempio.it", ""), ("Email: info@falegnameriaferri.it", ""), ("Via Roma 12, 04100 Latina (LT)\nTelefono: 0773/654321", ""), ("Via dei Pini 3\n04100 Latina\nTel. +39 0773 654321", ""),
                    ("P. IVA 01234567890", ""), ("www.falegnameriaferri.it", ""), ("Falegnameria Ferri - Tel. 0773 654321", "Falegnameria Ferri"), ("Falegnameria Ferri, Via Roma 12 | Tel. 0773 654321 | info@ferri.it", "Falegnameria Ferri"),
                    ("Indirizzo: Viale Europa 7\nTelefono: 0773 654321\nE-mail: nadia@ferri.it", ""), ("📞 0773 654321", ""), ("**Tel.** 0773 654321", "")):
    t, nota, no = fai(LETTERA + coda)
    ver(t.rstrip(" \n*.📞") == (LETTERA + resta).rstrip() and nota and not no, f"sotto la firma: «{coda[:60]}»", (t[-90:], nota))
t, nota, no = fai("Nadia Ferri\nFalegnameria Ferri\nVia Roma 12\n04100 Latina\nTel. 0773 654321\n\nSpett.le Centro Formazione Verdolini\nVia dei Mille 14\n\n" + LETTERA)
ver(t.startswith("Nadia Ferri\nFalegnameria Ferri\n\nSpett.le") and "Via dei Mille 14" in t, "in cima, dove c'e' chi scrive; l'indirizzo di chi riceve resta", t[:160])
a, nota, no = X.pulito(st(), {"formato": "word", "sezioni": [{"titolo": "Oggetto", "testo": "Rifacimento corsi"}, {"titolo": "", "testo": "Vi chiedo i corsi.\n\nCordiali saluti"}, {"titolo": "", "testo": "Nadia Ferri\nTel. 0773 654321"}]})
ver(a["sezioni"][2]["testo"] == "Nadia Ferri", "i saluti in una parte e la firma in un'altra", a)
a, nota, no = X.pulito(st(), {"formato": "word", "sezioni": '[{"titolo": "", "testo": "Vi chiedo i corsi.\\n\\nCordiali saluti,\\nNadia Ferri\\nTel. 0773 654321"}]'})
ver("654321" not in str(a["sezioni"]) and "Nadia Ferri" in str(a["sezioni"]), "le sezioni scritte come testo", a)
a, nota, no = X.pulito(st(), {"azione": "scrivi", "file": "lettera.txt", "testo": "Vi chiedo i corsi.\n\nDistinti saluti\nNadia Ferri\nCell. 333 1234567"})
ver(a["testo"].endswith("Nadia Ferri") and nota, "anche in un file di testo", a)
t, nota, no = fai("Dear Sirs,\n\nplease send the certificates.\n\nKind regards,\nNadia Ferri\nPhone: +39 0773 654321\n12 High Street", st("Write a Word letter to the training centre, signed Nadia Ferri."))
ver(t.rstrip().endswith("Nadia Ferri"), "in inglese", t)

# ---- in mezzo a una frase: si ferma una volta sola
s = st()
t, nota, no = fai(LETTERA.replace("Cordiali", "Potete contattarmi al 0773 654321.\n\nCordiali"), s)
ver(no.startswith("NON SCRITTO") and "0773 654321" in no and "654321" in t, "«potete contattarmi al…» con un numero mai detto", no)
t, nota, no = fai(LETTERA.replace("Cordiali", "Potete contattarmi al 0773 654321.\n\nCordiali"), s)
ver(not no, "la seconda volta passa")

# ---- quello che resta
for nome, s in (("detto dall'utente", st(CHIESTO + " Il mio numero è 0773 654321.")), ("detto prima, scritto attaccato", st(detti_prima=[("user", "sono al 0773654321")])), ("in un documento letto", st(documenti_letti={"Documenti/carta intestata.txt": "Falegnameria Ferri\nTel. 0773/65 43 21"})),
                ("col prefisso", st(CHIESTO + " Chiamatemi al +39 0773 654321.")), ("nel suo profilo", st(prefs={"telefono": "0773 654321"})), ("letto dallo schermo", st(letti_pc=["Telefono: 0773 654321"])),
                ("con una foto in mezzo", {**st(), "messages": [{"role": "user", "content": [{"type": "text", "text": CHIESTO}, {"type": "image_url", "image_url": {"url": "data:"}}]}]}),
                ("se una lettura e' stata accorciata", {**st(), "messages": [{"role": "tool", "content": "Ferri\n[… risultato vecchio accorciato: se ti serve, rileggilo]"}]}),
                ("se l'utente vuole un modello", st("Fammi un modello di lettera per i clienti, firmata Nadia Ferri.")), ("se se lo deve inventare", st("Scrivi una lettera finta per la recita, con un indirizzo inventato."))):
    t, nota, no = fai(LETTERA + "Tel. 0773 654321", s)
    ver(t == LETTERA + "Tel. 0773 654321" and not nota and not no, f"resta: {nome}", (t[-60:], nota, no))
t, nota, no = fai(LETTERA + "Via Roma, 12 - 04100 Latina", st(CHIESTO + " Abito in via Roma 12."))
ver("Via Roma, 12" in t and not nota, "la via l'ha detta: col CAP va bene", t[-60:])
for testo in (LETTERA, LETTERA + "Latina, 26/12/2026", LETTERA + "Data: 26-12-2026\nFirma: ______________", LETTERA + "Allegati: attestato n. 1182, attestato n. 1219", LETTERA + "26 dicembre 2026", "Spett.le INPS\nVia Ciro il Grande 21\n00144 Roma\n\nChiedo il duplicato.\n\nCordiali saluti\nNadia Ferri",
              "Verbale del 12/02/2027, ore 18:30, quota 1.551,00 euro.\n\nNadia Ferri", LETTERA + "\nSpett.le Comune di Latina\nPiazza del Popolo 1\n\nChiedo il permesso.\n\nCordiali saluti\nNadia Ferri"):
    t, nota, no = fai(testo)
    ver(t == testo and not nota and not no, f"non si tocca: «…{testo[-44:]!r}»", (t[-80:], nota, no))
for a in ({"formato": "excel", "fogli": [{"nome": "x", "righe": [["Nome", "Telefono"], ["Ada Neri", "333 1234567"]]}]}, {"formato": "word"}, {}, {"testo": None}, {"sezioni": 7}, {"testo": ["a"]}):
    ver(X.pulito(st(), dict(a)) == (a, "", ""), f"un foglio o una chiamata storta: niente ({str(a)[:40]})")

# ---- testi enormi
for storto in ("Tel. " * 9000, "Cordiali saluti\n" * 4000, "Via " + "a " * 20000, "0773 " * 9000, "Cordiali saluti\n" + "x@" * 20000, "Cordiali saluti\nwww." + "a" * 40000, "p iva " * 7000, "Cordiali saluti\n" + "via roma 1 " * 5000, " -" * 30000):
    t0 = time.process_time()
    fai(storto)
    ver(time.process_time() - t0 < 1.5, f"un testo enorme non rallenta: {storto[:20]!r}", f"{time.process_time() - t0:.2f} s")
c.fine()
