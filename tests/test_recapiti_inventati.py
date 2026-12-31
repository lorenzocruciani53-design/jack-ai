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

# ---- lo stesso recapito scritto in un altro modo: la pagina letta lo ha, e veniva accusato lo stesso (30/12/2026, trovati rileggendo)
def mai_visti(pagina, risposta):
    return "|".join(risposta[da:a].strip() for da, a in X._mai_visti(risposta, X._sa({"messages": [{"role": "tool", "content": pagina}]})))


for pagina, risposta in (
        ("Via Roma, n. 12", "in Via Roma, n. 12, a Lecce"), ("Via Roma, n. 12", "in via Roma 12"), ("Via Roma 12", "in via Roma, n. 12"), ("Via Roma, civico 12", "Via Roma 12"), ("VIA ROMA, 12/A", "Via Roma 12/a"), ("Via Roma 12 bis", "via Roma 12bis"), ("Via Roma 10-12", "Via Roma 12"), ("| Via Roma | 12 |", "Via Roma 12"),
        ("V.le Marche 14", "viale Marche 14"), ("viale Marche 14", "V.le Marche, 14"), ("P.zza Garibaldi n. 3", "piazza Garibaldi 3"), ("Piazza Garibaldi 3", "P.zza Garibaldi 3"), ("C.so Italia 25/A", "corso Italia 25"), ("Loc. Verdolino 7", "Località Verdolino 7"),
        ("Via G. Verdi, 40", "via Giuseppe Verdi 40"), ("Via G. Verdi, 40", "Via Verdi 40"), ("Via Giuseppe Verdi 40", "Via Verdi, 40"), ("Via S. Rocco 4", "Via San Rocco 4"), ("Via F.lli Cervi 8", "via Fratelli Cervi 8"), ("Via Alcide de Gasperi 12", "Via De Gasperi 12"),
        ("via XXV Aprile 8", "via 25 Aprile 8"), ("via 25 aprile, 8", "Via XXV Aprile 8"), ("Via Primo Maggio 3", "via 1° maggio 3"), ("Corso Vittorio Emanuele II, 10", "corso Vittorio Emanuele 10"), ("Via Papa Giovanni XXIII 5", "via Papa Giovanni 23, 5"), ("40, via Giuseppe Verdi, 71121 Foggia", "Via Verdi, 40"), ("Giuseppe Verdi Street 40", "Via Giuseppe Verdi 40"),
        ("tel. 0832/123456", "+39 0832 123456"), ("080.55512 34", "080 555 1234"), ("Tel 080 5551234", "080 5551234/5"), ("info [at] verdolini.it", "info@verdolini.it"), ("info chiocciola verdolini punto it", "info@verdolini.it"), ("mailto:INFO@verdolini.it", "Info@Verdolini.it")):
    ver(not mai_visti(pagina, risposta), f"e' lo stesso: {pagina!r} e {risposta!r}", mai_visti(pagina, risposta))
# e quello che non e' un recapito: un prezzo, un orario, una data, una strada detta cosi'
for risposta in ("Il corso costa 65 € al mese.", "Corso bambini: costa 65 €", "Corso Yoga 60 euro", "Il corso di Pilates è il martedì alle 19.", "Corso Excel 14 gennaio", "Prenoti via mail 3 giorni prima.", "Vai via subito, 5 minuti", "Segui la strada principale per 5 minuti.", "La strada è bianca per 2 km",
                 "La calle es peatonal y la estación queda a 5 minutos", "Largo circa 120 cm, alto 40", "In Piazza Garibaldi 3 concerti gratuiti", "Piazza Maggiore 31 dicembre", "in via Dante. Telefono 0881", "Via Roma, dalle 9 alle 13", "Via Roma 5 minuti a piedi", "borgo di 300 abitanti",
                 "aperto 09.00-13.00", "dalle 09.00-13.00 e 15.00-19.00", "13.00 / 15.00", "(20.12.2026 - 10.01.2027)", "20/12/2026 - 10/01/2027", "anno 2026-2027", "12.500.000 visitatori", "59 000 000 di abitanti", "Gli articoli 1571-1614 del codice civile.", "Latitudine 41.1171432, longitudine 16.8718715.", "Il router risponde su 192.168.1.1.", "lun-ven 08.30-12.30 14.30-18.00"):
    ver(not mai_visti("niente", risposta), f"non e' un recapito: {risposta!r}", mai_visti("niente", risposta))
for pagina, risposta, inventato in (
        ("Via Roma 12", "Via Roma 14", "Via Roma 14"), ("Via Roma 12", "via Roma 1, Lecce", "via Roma 1"), ("Via Umberto I 44", "Via Umberto I 4", "Via Umberto I 4"), ("Corso Garibaldi 3", "Via Garibaldi 3", "Via Garibaldi 3"), ("Via Dante 5, Corso Garibaldi 3", "in Via Garibaldi 3.", "Via Garibaldi 3"), ("Via XX Aprile 8", "via 25 Aprile 8", "via 25 Aprile 8"),
        ("40, via Giuseppe Verdi", "via Giuseppe Verdi 4", "via Giuseppe Verdi 4"), ("alle 18:40 via Verdi chiude", "via Verdi 40", "via Verdi 40"), ("40 posti, via Verdi 3", "via Verdi 40", "via Verdi 40"),
        ("niente", "Si trova in Via dei Mille 14, a Lecce.", "Via dei Mille 14"), ("niente", "in V.le Marche 14", "V.le Marche 14"), ("niente", "P.zza Garibaldi, n. 3", "P.zza Garibaldi, n. 3"), ("niente", "in via XXV aprile 8", "via XXV aprile 8"), ("niente", "in via roma 12, a Lecce", "via roma 12"), ("niente", "Via G. Verdi 40", "Via G. Verdi 40"),
        ("niente", "- **Indirizzo:** Via Roma, 12 – 73100 Lecce", "Via Roma, 12 – 73100 Lecce"), ("niente", "12 High Street", "12 High Street"), ("niente", "Hauptstraße 12", "Hauptstraße 12"), ("080 5551234", "080 5551235", "080 5551235"), ("niente", "aperto 09.00-13.00, tel. 080 5551234", "080 5551234"),
        ("aperto 09.00-13.00", "tel 080.5551234", "080.5551234"), ("niente", "Numero verde 800.123.456", "800.123.456"), ("info@verdolini.it", "museo@verdolini.it", "museo@verdolini.it")):
    ver(mai_visti(pagina, risposta) == inventato, f"questo invece non l'ha letto: {risposta!r}", mai_visti(pagina, risposta))

ver(not __import__("app.recapiti_inventati", fromlist=["x"]).telefoni("usa la carta 4242 4242 4242 4242") and len(__import__("app.recapiti_inventati", fromlist=["x"]).telefoni("chiama 050 123 4567 o 333 1234567")) == 2, "una carta di prova non e' un telefono")

# ---- testi enormi
for pagina, riga in (("via via " * 100_000, "Via Roma 12 e V.le Marche 14"), ("via roma 1 " * 100_000, "Via Roma 12"), ("12 " * 300_000, "tel. 080 5551234"), ("niente", "via Roma 1/1 " * 45), ("niente", "Via " + "A " * 300), ("niente", "09.00-" * 100)):
    t0 = time.process_time()
    mai_visti(pagina, riga[:600])
    ver(time.process_time() - t0 < 1.5, f"una pagina enorme non rallenta: {pagina[:12]!r} {riga[:12]!r}", f"{time.process_time() - t0:.2f} s")
for storto in ("Tel. " * 9000, "Cordiali saluti\n" * 4000, "Via " + "a " * 20000, "0773 " * 9000, "Cordiali saluti\n" + "x@" * 20000, "Cordiali saluti\nwww." + "a" * 40000, "p iva " * 7000, "Cordiali saluti\n" + "via roma 1 " * 5000, " -" * 30000):
    t0 = time.process_time()
    fai(storto)
    ver(time.process_time() - t0 < 1.5, f"un testo enorme non rallenta: {storto[:20]!r}", f"{time.process_time() - t0:.2f} s")
c.fine()
