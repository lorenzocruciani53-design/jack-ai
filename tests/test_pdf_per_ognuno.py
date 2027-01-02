"""Un PDF solo con le ricevute di tutti: uno per ogni bambino, col suo nome, senza spezzare quelle di due pagine (1/1/2027). Chi c'e' in ogni pagina lo legge l'app, e rifarlo non lascia copie «(2)»."""
import time

from casa_finta import DOWN, SC, fine, jack, pulita, ver
from app import pagine_pdf, pdf_per_ognuno as U


def pdf(p, pagine):
    """Un PDF vero, scritto a mano: una riga sotto l'altra."""
    pezzi, n = [], len(pagine)
    pezzi.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    pezzi.append(f"<< /Type /Pages /Count {n} /Kids [{' '.join(f'{4 + i * 2} 0 R' for i in range(n))}] >>".encode())
    pezzi.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    for i, testo in enumerate(pagine):
        righe = "".join(f"({r.replace(chr(92), '').replace('(', '').replace(')', '')}) Tj 0 -18 Td " for r in testo.split("\n"))
        dentro = f"BT /F1 12 Tf 50 780 Td {righe}ET".encode("cp1252", "replace")
        pezzi.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents {5 + i * 2} 0 R >>".encode())
        pezzi.append(b"<< /Length " + str(len(dentro)).encode() + b" >>\nstream\n" + dentro + b"\nendstream")
    uscita, posti = b"%PDF-1.4\n", []
    for i, x in enumerate(pezzi, 1):
        posti.append(len(uscita))
        uscita += f"{i} 0 obj\n".encode() + x + b"\nendobj\n"
    inizio = len(uscita)
    uscita += f"xref\n0 {len(pezzi) + 1}\n0000000000 65535 f \n".encode() + b"".join(f"{q:010d} 00000 n \n".encode() for q in posti) + f"trailer << /Size {len(pezzi) + 1} /Root 1 0 R >>\nstartxref\n{inizio}\n%%EOF".encode()
    p.write_bytes(uscita)


R = lambda chi, riga="Totale pagato: 386,00 euro", quale="1 di 1": f"ASILO IL GIROTONDO - Borgo Vecchio\nRicevuta del 31 dicembre 2026\nPer: {chi}\n{riga}\npagina {quale}"  # noqa: E731
SEGUE = lambda riga, quale="2 di 2": f"ASILO IL GIROTONDO - Borgo Vecchio\n{riga}\nTotale pagato: 412,00 euro\npagina {quale}"  # noqa: E731
RICEVUTE = [R("Anna Conti"), R("Leo Conti"), R("Mattia Ferri", "Le ore in più sono nella pagina che segue.", "1 di 2"), SEGUE("Ore in più del pomeriggio"), R("Sofia D'Amico"), R("Nina Greco", quale="1 di 2"), SEGUE("Ore in più"), R("Elia Longo")]
GIUSTI = [("Anna Conti", [1]), ("Leo Conti", [2]), ("Mattia Ferri", [3, 4]), ("Sofia D'Amico", [5]), ("Nina Greco", [6, 7]), ("Elia Longo", [8])]
T = lambda *pp: "\n".join(f"[Pagina {i}]\n{p}" for i, p in enumerate(pp, 1))  # noqa: E731

# di chi e' ogni pagina
ver(U.gruppi(T(*RICEVUTE)) == GIUSTI, "le due pagine di Mattia restano insieme", U.gruppi(T(*RICEVUTE)))
ver(U.gruppi(T("BUSTA PAGA\nDipendente: ROSSI ANNA     Matricola 12\nNetto 1.200", "BUSTA PAGA\nDipendente: ROSSI ANNA     Matricola 12\nNote", "BUSTA PAGA\nDipendente: BERTI UGO     Matricola 13\nNetto 1.100")) == [("Rossi Anna", [1, 2]), ("Berti Ugo", [3])], "buste paga senza «pagina 1 di 2»")
ver(U.gruppi(T("Fattura 1\nSpett.le Verdolini Infissi srl\nTotale 100", "Fattura 2\nSpett.le Bar Aurora\nTotale 50")) == [("Verdolini Infissi srl", [1]), ("Bar Aurora", [2])], "«Spett.le», senza i due punti")
due = T(R("Anna Conti"), R("Leo Conti"), R("Anna Conti"))
ver(U.gruppi(due) == [("Anna Conti", [1, 3]), ("Leo Conti", [2])] and U.gruppi(due, True) == [("Anna Conti", [1]), ("Leo Conti", [2]), ("Anna Conti", [3])], "la stessa persona due volte: un PDF per lei, o uno per ogni ricevuta", U.gruppi(due))
for male, come in ((T(R("Anna Conti"), "Una pagina senza nome\npagina 1 di 1", R("Leo Conti")), "di una pagina non si sa di chi e'"), (T(R("Anna Conti"), R("Anna Conti")), "e' tutto di una persona"), (T("Capitolo uno\nC'era una volta", "Capitolo due\nE poi"), "un libro"), (T(R("Anna Conti"), ""), "una pagina vuota"),
                   (T(*RICEVUTE) + "\n[Lette le prime 8 pagine su 40]", "letto a meta'"), ("Per: Anna Conti", "una pagina sola"), (None, "niente"), (T("Per: 12 euro\na", "Per: 13 euro\nb"), "«Per:» seguito da soldi")):
    ver(U.gruppi(male) == [], f"non si dice niente: {come}", U.gruppi(male))
ver(U.gruppi(T("Anna\nPer: Anna Conti\npagina 1 di 2", "Per: Leo Conti\npagina 2 di 2")) == [("Anna Conti", [1]), ("Leo Conti", [2])], "«pagina 1 di 2» di tutto il PDF non vuol dire che la seconda continua")

# quando serve
for si in ("me lo dividi in un PDF per ogni bambino, col nome come nome del file?", "dividimi le buste paga per dipendente", "separami le fatture del pdf", "fammi un pdf per ogni cliente", "spezzami il pdf delle pagelle, uno per alunno", "voglio un file per ognuno", "split this pdf into one file per employee", "un pdf per ciascuna ricevuta"):
    ver(U.serve(si), f"serve: {si}")
for no in ("dividi il pdf a pagine", "dividi il pdf ogni 2 pagine", "un pdf per ogni pagina", "riassumimi il pdf delle ricevute", "quanto ha pagato Anna Conti?", "dividi la spesa per persona", "dividimi le foto per mese", "", None):
    ver(not U.serve(no) or not U.nota({"sul_pc": True}, no, {"foto.xlsx": "a"}), f"non serve: {no}")

CHIEDE = "ricevute dicembre.pdf, nei Download, ha le ricevute di tutti i bambini. Me lo dividi in un PDF per ogni bambino, col nome e il cognome come nome del file? Mettimeli sul desktop in una cartella Ricevute dicembre. Qualcuna è di due pagine, non spezzarmele."
DIVIDI = lambda **k: [("pc_file_cambia", {"azione": "dividi", "file": ["Download/ricevute dicembre.pdf"], "in": "Desktop/Ricevute dicembre", **k})]  # noqa: E731
LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": ["Download/ricevute dicembre.pdf"]})]
TUTTE = DIVIDI(pagine="1; 2; 3-4; 5; 6-7; 8", nomi=[n for n, _p in GIUSTI])
QUI = SC / "Ricevute dicembre"
SONO = sorted(f"{n}.pdf" for n, _p in GIUSTI)


def prova(*mosse, testo=CHIEDE):
    pulita()
    pdf(DOWN / "ricevute dicembre.pdf", RICEVUTE)
    r, volte = jack(testo, LEGGI, *mosse, *["Fatto: un PDF per ogni bambino, in Ricevute dicembre sul desktop."] * 4)
    return sorted(x.name for x in QUI.glob("*")) if QUI.exists() else [], "\n".join(str(m.get("content")) for v in volte for m in v if m.get("role") == "tool"), r["reply"]


file, detto, _r = prova(TUTTE)
ver(file == SONO and '"pagine": "1; 2; 3-4; 5; 6-7; 8"' in detto and "con piu' pagine: Mattia Ferri (pagine 3-4), Nina Greco (pagine 6-7)" in detto, "la chiamata pronta c'e', e fa tutto in una volta", (file, detto[-500:]))
ver([len(pagine_pdf._leggi(QUI / f"{n}.pdf").pages) for n, _p in GIUSTI] == [1, 1, 2, 1, 2, 1], "ognuno con le sue pagine")
file, detto, _r = prova(DIVIDI(pagine="3-4, 6-7"), TUTTE)
ver(file == SONO and "NON CREATO ANCORA" in detto and "Mattia Ferri, Nina Greco" in detto, "due bambini nello stesso PDF: si ferma prima", file)
file, detto, _r = prova(DIVIDI(), TUTTE)
ver(file == SONO and "chi ne ha due resta spezzato" in detto, "una pagina per file: si ferma prima", file)
file, detto, _r = prova(DIVIDI(pagine="3-4, 6-7"), DIVIDI(pagine="3-4, 6-7"))
ver(len(file) == 1, "se insiste passa: una volta sola", file)
# rifatto da capo, una persona per volta: nessuna copia «(2)»
UNA = [DIVIDI(pagine=p, nomi=[n]) for p, n in (("1", "Anna Conti"), ("2-2", "Leo Conti"), ("3-4", "Mattia Ferri"))]
file, detto, _r = prova(TUTTE, *UNA)
ver(file == SONO and "gia', uguale, e non l'ho rifatto" in detto and detto.count("non c'e' niente da rifare") >= 3, "rifatti uguali: nessuna copia", (file, detto[-400:]))
file, detto, _r = prova(UNA[0], TUTTE)
ver(file == SONO and "1 c'era gia', uguale" in detto, "uno c'era gia': si fanno gli altri", (file, detto[-500:]))
# lo stesso nome con altre pagine: quello che c'era non si tocca
file, detto, _r = prova(DIVIDI(pagine="1", nomi=["Anna Conti"]), DIVIDI(pagine="2", nomi=["Anna Conti"]))
ver(file == ["Anna Conti (2).pdf", "Anna Conti.pdf"], "due cose diverse con lo stesso nome restano due", file)
for lungo in (T(*["Per: Anna Conti\n" + "x" * 900] * 380), "[Pagina 1]\n" * 30_000, "Per:" + " " * 200_000, "dividi " * 3000, "[Pagina 1]\n" + "a:" * 90_000):
    t0 = time.perf_counter()
    U.gruppi(lungo), U.serve(lungo)
    ver(time.perf_counter() - t0 < 0.6, f"veloce: {lungo[:14]!r}", round(time.perf_counter() - t0, 2))
# I moduli, e piu' avanti i certificati senza etichetta: «Ho visitato Ines Verdolini» (1/1/2027)
MODULO = lambda chi, k=1, di=1, altro="": f"JUDO CLUB IL CILIEGIO\nModulo di iscrizione n. 3 - foglio {k} di {di}\n" + (f"Cognome e nome: {chi}\n" if k == 1 else "Chi altro puo' venire a prenderlo:\nla nonna\n") + altro  # noqa: E731
CERTO = lambda chi, altro="": f"CERTIFICATO MEDICO\nHo visitato {chi}, nato nel 2016.\nPuo' fare sport.\n{altro}Dottor Aldo Greco"  # noqa: E731
ISCRITTI = [MODULO("Verdolini Ines"), MODULO("Salici Fulvio", 1, 2), MODULO("", 2, 2), MODULO("Salici Irma")]
OGNUNO = "A me serve un PDF per ogni ragazzo, col suo modulo e il suo certificato insieme, e come nome del file cognome e nome."
ver(U.serve(OGNUNO), "col suo modulo e il suo certificato")
ver(U.gruppi(T(*ISCRITTI, CERTO("Irma Salici"), CERTO("Ines Verdolini"), CERTO("Fulvio Salici")), False, OGNUNO) == [("Verdolini Ines", [1, 6]), ("Salici Fulvio", [2, 3, 7]), ("Salici Irma", [4, 5])], "ogni certificato va col modulo suo", U.gruppi(T(*ISCRITTI, CERTO("Irma Salici"), CERTO("Ines Verdolini"), CERTO("Fulvio Salici")), False, OGNUNO))
ver(U._chiamata("x.pdf", U.gruppi(T(*ISCRITTI, CERTO("Irma Salici"), CERTO("Ines Verdolini"), CERTO("Fulvio Salici")), False, OGNUNO))["pagine"] == "1, 6; 2-3, 7; 4-5", "la chiamata con le pagine staccate")
# uno il certificato non l'ha portato: gli altri due sono la stessa carta, e vanno col loro
ver(U.gruppi(T(*ISCRITTI, CERTO("Irma Salici"), CERTO("Ines Verdolini")), False, OGNUNO) == [("Verdolini Ines", [1, 6]), ("Salici Fulvio", [2, 3]), ("Salici Irma", [4, 5])], "a uno manca il certificato", U.gruppi(T(*ISCRITTI, CERTO("Irma Salici"), CERTO("Ines Verdolini")), False, OGNUNO))
ver(U.gruppi(T(*ISCRITTI, CERTO("IRMA SALICI"), CERTO("la bambina Ines Verdolini"), CERTO("Fulvio Salici")), False, OGNUNO), "il nome in maiuscolo, o dopo «la bambina»")
for altra in ("RIEPILOGO AZIENDALE RISERVATO\nTotale 4.000 euro\nPreparato da Ines Verdolini", "Costo del mese\nStipendio piu' alto: Ines Verdolini\nRiepilogo", "Totale del mese\nUfficio paghe: Ines Verdolini", "Costi del mese\n4.000 euro\nRichiesti da Ines Verdolini"):
    ver(not U.gruppi(T(*ISCRITTI, altra), False, OGNUNO), "una carta di tutti non va a chi ci e' nominato", altra[:40])
for pagine, perche in ((ISCRITTI + [CERTO("Irma Salici"), CERTO("Maria Ines Verdolini"), CERTO("Fulvio Salici")], "«Maria Ines Verdolini» e' un'altra"),
                       (ISCRITTI + [CERTO("Irma Salici"), CERTO("Ines Verdolini Tarli"), CERTO("Fulvio Salici")], "«Ines Verdolini Tarli» e' un'altra"),
                       (ISCRITTI + [CERTO("Irma Salici"), CERTO("MARIA INES VERDOLINI"), CERTO("Fulvio Salici")], "«MARIA INES VERDOLINI» e' un'altra"),
                       (ISCRITTI + [CERTO("Irma Salici"), CERTO("Ada Conti, accompagnata da Ines Verdolini"), CERTO("Fulvio Salici")], "chi accompagna non e' chi e' stato visitato"),
                       (ISCRITTI + [CERTO("Irma Salici"), CERTO("Ada Brugoli")], "uno che non c'e', e uno senza"),
                       (ISCRITTI + [CERTO("Irma Salici"), CERTO("Ines Verdolini"), CERTO("Ada Brugoli")], "un certificato di uno che non c'e'"),
                       (ISCRITTI + [CERTO("Irma Salici e Ines Verdolini"), CERTO("Ines Verdolini"), CERTO("Fulvio Salici")], "un certificato che parla di due"),
                       (ISCRITTI + [CERTO("Irma Salici"), CERTO("Ines Verdolini"), CERTO("Ines Verdolini")], "a uno due e a uno nessuno"),
                       ([MODULO("Verdolini Ines"), MODULO("Salici Irma"), "REGOLAMENTO\nLa presidente\nfirmato: Ines Verdolini", "Ringraziamenti\nPresidente: Irma Salici"], "chi firma non e' di chi parla")):
    ver(not U.gruppi(T(*pagine), False, OGNUNO), f"si tace: {perche}", U.gruppi(T(*pagine), False, OGNUNO))
for chiede in ("Da questo pdf con le pagelle di tutta la classe fammi un file per alunno", "Nel pdf ci sono le fatture di tutti i clienti una dopo l'altra, me le separi?", "Dividi bollettini.pdf per famiglia"):   # 2/1/2027
    ver(U.serve(chiede), "chiesto in un altro modo", chiede)
for chiede in ("Nel pdf ci sono le fatture di tutti i clienti: me le separi da quelle dei fornitori?", "Fammi un pdf con le ricevute", "Un file per cortesia", "Dividi il pdf in due parti", "Mi fai un pdf per la cena di sabato?"):
    ver(not U.serve(chiede), "e questa no", chiede)
fine()
