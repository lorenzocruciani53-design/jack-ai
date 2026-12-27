"""Lo stesso file scritto due volte non diventa due file (app/copie_inutili.py, 26/12/2026). Cartelle vere in un posto temporaneo, niente AI, niente rete.

Con un'AI vera: sei «mare d'inverno (2).txt», «(3)»… tutti uguali, in una cartella dove l'utente aveva detto di lasciare stare i cartellini gia' fatti."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import casa_finta as H  # noqa: E402
from casa_finta import DOC, DOMANDE, SC, fine, pulita, stato, usa, ver  # noqa: E402

from app import copie_inutili as C  # noqa: E402

MOSTRA = ("Sul desktop c'è la cartella Mostra con l'elenco delle opere. Per ogni opera fammi un cartellino, cioè un file di testo, nella cartella Cartellini. Qualcuno l'ho già fatto: quelli lasciali come sono. "
          "Se di un'opera manca qualcosa scrivimelo in mancanti.txt, dentro Mostra.")
MARE, VENTO = "Mare d'inverno\nOlio su tela\n60 x 80 cm\n2019", "Vento\nAcquerello\n30 x 40 cm\n2021"


def cartellini(**fatti):
    pulita()
    d = SC / "Mostra" / "Cartellini"
    d.mkdir(parents=True)
    for n, t in fatti.items():
        (d / f"{n.replace('_', ' ')}.txt").write_text(t, encoding="utf-8")
    return d


def ci_sono(d):
    return sorted(p.name for p in d.iterdir() if p.is_file())


def scrivi(s, file, testo, **altro):
    return usa(s, azione="scrivi", file=[file] if isinstance(file, str) else file, testo=testo, **altro)


# ---- quello che ha gia' fatto l'utente resta com'e'
d = cartellini(**{"Mare_d'inverno": "il mio, con la mia firma"})
s = stato(MOSTRA)
for file in ("Desktop/Mostra/Cartellini/Mare d'inverno.txt", "Desktop/Mostra/Cartellini/mare d'inverno.txt"):
    r = scrivi(s, file, MARE)
    ver(r.startswith("C'E' GIA', E RESTA COM'E'") and ci_sono(d) == ["Mare d'inverno.txt"], f"«{file[-18:]}» c'e' gia': niente copia", (r, ci_sono(d)))
r = usa(s, azione="scrivi", file=["mare d'inverno.txt"], cartella="Desktop/Mostra/Cartellini", testo=MARE)
ver(ci_sono(d) == ["Mare d'inverno.txt"], "con la cartella a parte", (r, ci_sono(d)))
ver((d / "Mare d'inverno.txt").read_text(encoding="utf-8") == "il mio, con la mia firma", "e il suo non e' cambiato")
r = scrivi(s, "Desktop/Mostra/Cartellini/Vento.txt", VENTO)
ver(ci_sono(d) == ["Mare d'inverno.txt", "Vento.txt"], "quello che manca si scrive", (r, ci_sono(d)))
(SC / "Mostra" / "mancanti.txt").write_text("vecchio", encoding="utf-8")
r = scrivi(s, "Desktop/Mostra/mancanti.txt", "Ritratto di Nora: manca la tecnica")
ver("C'E' GIA', E RESTA" not in r, "«mancanti.txt» l'ha detto lui: quello lo vuole", r)

# ---- scritto da Jack un attimo fa, e riscritto
d = cartellini()
s = stato("Sul desktop, nella cartella Mostra/Cartellini, fammi un file di testo per ogni opera dell'elenco")
r = scrivi(s, "Desktop/Mostra/Cartellini/Mare d'inverno.txt", MARE)
for i in range(3):
    r = scrivi(s, "Desktop/Mostra/Cartellini/Mare d'inverno.txt", MARE + ("\n" if i else ""))
    ver("GIA' SCRITTO" in r or "hai gia' provato" in r, f"uguale, la {i + 2}a volta: e' gia' fatto", r)
ver(ci_sono(d) == ["Mare d'inverno.txt"], "un file solo", ci_sono(d))
DOMANDE.clear()
r = scrivi(s, "Desktop/Mostra/Cartellini/Mare d'inverno.txt", MARE.replace("2019", "2020"))
ver(ci_sono(d) == ["Mare d'inverno.txt"] and "2020" in (d / "Mare d'inverno.txt").read_text(encoding="utf-8"), "una riga corretta: al posto di quello di prima", (r, ci_sono(d)))
ver(not DOMANDE, "senza chiederlo all'utente: il file e' di Jack", DOMANDE)
r = scrivi(s, "Desktop/Mostra/Cartellini/Mare d'inverno.txt", "Note di Anna\nda chiamare lunedì")
ver(r.startswith("NON SCRITTO ANCORA") and '"in_fondo": true' in r and '"sostituisci": true' in r and ci_sono(d) == ["Mare d'inverno.txt"], "tutt'altro testo: si dice come aggiungerlo", (r, ci_sono(d)))
r = scrivi(s, "Desktop/Mostra/Cartellini/Mare d'inverno.txt", "Note di Anna", in_fondo=True)
ver("Note di Anna" in (d / "Mare d'inverno.txt").read_text(encoding="utf-8") and "2020" in (d / "Mare d'inverno.txt").read_text(encoding="utf-8"), "e in fondo si aggiunge", r)

# ---- un file dell'utente con lo stesso nome, e nessuno ha detto di lasciarlo: come prima se ne fa uno nuovo accanto, uno solo
pulita()
(DOC / "lista.txt").write_text("la mia", encoding="utf-8")
s = stato("Scrivimi nei Documenti una lista della spesa per una cena di quattro persone, chiamala lista.txt")
for _ in range(3):
    r = scrivi(s, "Documenti/lista.txt", "pasta\npomodori")
ver(ci_sono(DOC) == ["lista (2).txt", "lista.txt"] and (DOC / "lista.txt").read_text(encoding="utf-8") == "la mia", "il suo resta, e la copia e' una", (r, ci_sono(DOC)))
r = scrivi(s, "Documenti/lista.txt", "pasta\npomodori\nbasilico")
ver(ci_sono(DOC) == ["lista (2).txt", "lista.txt"] and "basilico" in (DOC / "lista (2).txt").read_text(encoding="utf-8"), "corretta: cambia quella di Jack, non la sua", (r, ci_sono(DOC)))

# ---- due file con lo stesso nome in due cartelle non sono lo stesso file
pulita()
s = stato("Fai due cartelle sul desktop, Rossi e Bianchi, e in ognuna un file note.txt")
for chi in ("Rossi", "Bianchi"):
    r = scrivi(s, f"Desktop/{chi}/note.txt", "Note")
ver((SC / "Rossi" / "note.txt").exists() and (SC / "Bianchi" / "note.txt").exists(), "lo stesso testo in due cartelle: sono due", (r, [str(p) for p in SC.rglob("*")]))

# ---- un punto di domanda nel nome
d = cartellini()
s = stato("Fammi il cartellino di «E adesso?» sul desktop, in Mostra/Cartellini")
r = scrivi(s, "Desktop/Mostra/Cartellini/E adesso?.txt", "E adesso?\nOlio")
ver(ci_sono(d) == ["E adesso.txt"], "«E adesso?.txt» diventa «E adesso.txt», senza uno spazio in piu'", (r, ci_sono(d)))
for prima, dopo in (("Cartellini/E adesso?.txt", "Cartellini/E adesso.txt"), ("C:\\Users\\Marta\\Che ora: è?.md", "C:\\Users\\Marta\\Che ora è.md"), ("note.txt", "note.txt"), ("a / b.txt", "a / b.txt"), ("lista", "lista"), ("???.txt", "???.txt"), ("", "")):
    ver(C.nome_pulito(prima) == dopo, f"{prima!r}", C.nome_pulito(prima))
from app import file_pc as F  # noqa: E402

for prima, dopo in (("E adesso?.txt", "E adesso.txt"), ("Che dici ?.docx", "Che dici.docx"), ("a: b.txt", "a b.txt"), ("Relazione .txt", "Relazione .txt")):
    ver(F._nome_buono(prima) == dopo, f"sul PC {prima!r}", F._nome_buono(prima))
# ---- lo stesso documento con un altro titolo, nato in due tappe (26/12/2026): «Lettera accettazione preventivo - Pontelungo» e «Lettera di accettazione preventivo», due file e due pulsanti
import carte_finte as CF  # noqa: E402
import docx  # noqa: E402

from app import documenti, nella_cartella  # noqa: E402

WORD, EXCEL, PDF = (documenti.TIPI[k][0] for k in ("word", "excel", "pdf"))


def due(chiesto, primo, secondo, tipo=WORD, letti=None, altro_tipo=None):
    """(il secondo prende il posto del primo, con che titolo si salva)"""
    s = {"documenti_letti": letti or {}, "messages": [{"role": "user", "content": chiesto}], "user_message": chiesto}
    for t, (titolo, dentro) in ((tipo, primo), (altro_tipo or tipo, secondo)):
        a = {"titolo": titolo, **({"sezioni": [{"titolo": "", "testo": dentro}]} if isinstance(dentro, str) else {"fogli": [{"nome": "x", "righe": dentro}]})}
        uno = nella_cartella.uno_di_questi(chiesto, nella_cartella.EST[t])
        r = C.rifatto(s, C.quale(s, t, a, uno, chiesto), a, uno, chiesto)
    return r, a["titolo"]


lett = lambda a_chi, corpo, firma="Teresa Orsini": f"{a_chi},\n{corpo}\nCordiali saluti\n{firma}"  # noqa: E731
PREV = [["Ditta", "Prezzo", "Scade"], ["Serramenti Pontelungo", "1.551,00 €", "31/03/2027"], ["Serramenti Acquachiara", "1.620,00 €", "31/03/2027"], ["Infissi Verdalba", "1.780,00 €", "28/02/2027"]]
STESSO = {
    "le due lettere di ambra": (CF.PORTONCINO, *((x["titolo"], x["sezioni"][0]["testo"].replace("\\n", "\n")) for x in (CF.LETTERA_AMBRA, CF.LETTERA_AMBRA_2)), WORD, CF.lette(CF.PREVENTIVI, "Portoncino")),
    "una disdetta": ("Scrivimi in Word la disdetta della palestra Olimpia, la tessera è la 4471", ("Disdetta abbonamento", lett("Spett.le Palestra Olimpia", "con la presente disdico l'abbonamento, tessera n. 4471.")),
                     ("Lettera di disdetta abbonamento", lett("Gentile Palestra Olimpia", "vi comunico che non intendo rinnovare. La mia tessera è la 4471, vi chiedo una conferma scritta."))),
    "un sollecito": ("Prepara un sollecito in Word a Bianchi per la fattura 118 di 480 euro", ("Sollecito fattura 118", lett("Gentile signor Bianchi", "la fattura 118 di 480,00 euro risulta ancora aperta.")),
                     ("Sollecito di pagamento fattura 118", lett("Egregio signor Bianchi", "le ricordo che non ci è arrivato il saldo di 480 euro, fattura n. 118. La prego di provvedere."))),
    "in inglese": ("Write a letter in Word to Verdolini Gym to cancel my membership 88213", ("Cancellation letter", lett("Dear Verdolini Gym", "please cancel my membership number 88213 from next month.")),
                   ("Membership cancellation letter", lett("Dear Verdolini Gym", "I am writing to end my membership (88213). Please confirm in writing."))),
    "una richiesta alla scuola": ("Scrivimi una lettera per la preside Ferri: chiedo un permesso il 12/01/2027 per Denis", ("Richiesta permesso", lett("Gentile preside Ferri", "chiedo un permesso per Denis il 12/01/2027.")),
                                  ("Richiesta di permesso per Denis", lett("Gentile Dott.ssa Ferri", "la prego di autorizzare l'uscita anticipata di mio figlio Denis nel giorno 12/01/2027, per una visita medica."))),
    "una relazione senza destinatario, con la firma": ("Fammi una relazione in Word del sopralluogo di via Lunga 214", ("Relazione sopralluogo", "Sopralluogo in via Lunga 214.\nIl tetto perde.\nMarco Bruni"),
                                                       ("Relazione del sopralluogo", "Ho visto la casa di via Lunga 214: il tetto perde da due punti e va rifatto.\nMarco Bruni")),
    "in PDF": ("Fammi un PDF con la richiesta di rimborso ad Assicura, polizza 77120", ("Richiesta rimborso", lett("Spett.le Assicura", "chiedo il rimborso, polizza 77120.")), ("Richiesta di rimborso polizza", lett("Gentile Assicura", "in riferimento alla polizza 77120 vi chiedo il rimborso del danno.")), PDF),
    "un foglio coi numeri scritti in un altro modo": ("Fammi un foglio Excel coi preventivi", ("preventivi_portoncino", PREV), ("Preventivi validi", [["ditta", "prezzo", "scade"], ["Serramenti Pontelungo", 1551, "2027-03-31"], ["Serramenti Acquachiara", 1620, "2027-03-31"], ["Infissi Verdalba", 1780, "2027-02-28"]]), EXCEL),
    "stesso titolo, e i prezzi sono tutti altri: li ha corretti": ("Fammi un foglio Excel coi preventivi", ("Preventivi", PREV[:3]), ("Preventivi", [PREV[0], ["Serramenti Pontelungo", "1.705,00 €", "31/03/2027"], ["Serramenti Acquachiara", "1.782,00 €", "31/03/2027"]]), EXCEL),
    "stesso titolo, una riga sola col prezzo corretto": ("Fammi un foglio Excel coi preventivi", ("Preventivi", PREV[:2]), ("Preventivi", [PREV[0], ["Serramenti Pontelungo", "1.705,00 €", "15/04/2027"]]), EXCEL),
    "stesso titolo, senza numeri: i ruoli corretti": ("Fammi un foglio Excel coi soci", ("Soci", [["Nome", "Ruolo"], ["Marta", "cassiera"], ["Denis", "magazziniere"]]), ("Soci", [["Nome", "Ruolo"], ["Marta", "segretaria"], ["Denis", "autista"]]), EXCEL),
    "stesso titolo, senza numeri, e una riga su due e' un'altra": ("Fammi un foglio Excel coi soci", ("Soci", [["Nome", "Ruolo"], ["Marta", "cassiera"], ["Denis", "magazziniere"]]), ("Soci", [["Nome", "Ruolo"], ["Marta", "cassiera"], ["Elsa", "autista"]]), EXCEL),
    "stesso titolo, il numero in testa e il prezzo corretto": ("Fammi un foglio Excel coi preventivi", ("Preventivi", [["N.", "Ditta", "Prezzo"], [1, "Pontelungo", "1.551,00"]]), ("Preventivi", [["N.", "Ditta", "Prezzo"], [1, "Pontelungo", "1.705,00"]]), EXCEL),
    "stesso titolo, senza numeri: il nome per intero": ("Fammi un foglio Excel coi soci", ("Soci", [["Nome", "Ruolo"], ["Marta", "cassiera"]]), ("Soci", [["Nome", "Ruolo"], ["Marta Verdolini", "tesoriera"]]), EXCEL),
    "stesso titolo, un elenco di una colonna": ("Fammi un foglio Excel con la spesa", ("Spesa", [["Cosa"], ["Pane"], ["Latte"]]), ("Spesa", [["Cosa"], ["Pane"], ["Latte fresco"]]), EXCEL),
    "un foglio con una riga in piu'": ("Fammi una tabella Excel con le spese", ("Spese", [["Cosa", "Euro"], ["Luce", 80], ["Gas", 120]]), ("Elenco spese", [["Cosa", "Euro"], ["Luce", 80], ["Gas", 120], ["Acqua", 40]]), EXCEL),
    "stesso titolo, tutt'altre parole": ("Scrivimi in Word la disdetta della palestra Olimpia, la tessera è la 4471", ("Disdetta", lett("Spett.le Palestra Olimpia", "con la presente disdico l'abbonamento, tessera n. 4471.")), ("Disdetta", lett("Gentile Palestra Olimpia", "vi comunico che non rinnovo: tessera 4471, aspetto conferma."))),
}
for che, (chiesto, primo, secondo, *resto) in STESSO.items():
    r = due(chiesto, primo, secondo, *resto)
    ver(r == (True, primo[0]), f"e' lo stesso, col nome di prima: {che}", r)

OLIMPIA = lett("Spett.le Palestra Olimpia", "con la presente disdico l'abbonamento, tessera n. 4471.")
DUE = {
    "due persone": ("Scrivimi una lettera di sollecito", ("Sollecito Rossi", lett("Gentile signor Rossi", "la fattura 118 di 480,00 euro è aperta.")), ("Sollecito", lett("Gentile signor Bianchi", "la fattura 118 di 480,00 euro è aperta."))),
    "ne ha chieste due versioni": ("Fammi due versioni in Word della disdetta della palestra Olimpia, tessera 4471", ("Disdetta", OLIMPIA), ("Disdetta breve", OLIMPIA)),
    "una al comune e una alla scuola": ("Scrivi una lettera al comune e una alla scuola, pratica 4471", ("Lettera comune", lett("Spett.le Comune", "pratica 4471")), ("Lettera scuola", lett("Spett.le Scuola", "pratica 4471"))),
    "stessa ditta, ma un'altra cosa": ("Scrivimi la disdetta della palestra Olimpia, tessera 4471", ("Disdetta palestra", OLIMPIA), ("Richiesta rimborso palestra", lett("Spett.le Palestra Olimpia", "chiedo il rimborso della quota versata, tessera n. 4471."))),
    "un altro anno nel titolo": ("Fammi la relazione in Word", ("Relazione 2025", "Sopralluogo in via Lunga 214.\nIl tetto perde.\nMarco Bruni"), ("Relazione 2026", "Sopralluogo in via Lunga 214.\nIl tetto perde.\nMarco Bruni")),
    "un'altra fattura": ("Scrivi il sollecito a Bianchi", ("Sollecito fattura 118", lett("Gentile signor Bianchi", "manca il saldo di 480,00 euro.")), ("Sollecito fattura 131", lett("Gentile signor Bianchi", "manca il saldo di 480,00 euro."))),
    "un appunto al posto della lettera": ("Scrivimi la disdetta della palestra Olimpia, tessera 4471", ("Disdetta palestra", OLIMPIA + "\n" + "Vi chiedo inoltre di restituirmi il deposito e di confermare per iscritto la data di chiusura dell'abbonamento. " * 2), ("Disdetta", "Spett.le Palestra Olimpia\n4471\nTeresa Orsini")),
    "nessun numero in comune": ("Scrivimi una lettera per la palestra Olimpia", ("Lettera palestra", lett("Spett.le Palestra Olimpia", "vi ringrazio per la prova di ieri.")), ("Lettera", lett("Spett.le Palestra Olimpia", "vorrei sapere gli orari del nuoto."))),
    "un confronto e la lettera": ("Leggi i preventivi e scrivimi la lettera per chi costa meno", ("Confronto preventivi", "Pontelungo 1.551,00\nVerdalba 1.780,00\nAcquachiara 1.620,00"), ("Lettera accettazione", lett("Spett.le Serramenti Pontelungo", "accetto il preventivo da 1.551,00 euro."))),
    "un foglio con altre righe": ("Fammi un foglio Excel con le spese", ("Spese casa", [["Mese", "Che cosa", "Euro"], ["Gennaio", "Luce", 50], ["Febbraio", "Luce", 60]]), ("Spese ufficio", [["Mese", "Che cosa", "Euro"], ["Gennaio", "Luce", 210], ["Febbraio", "Luce", 190]]), EXCEL),
    "un foglio per un altro anno": ("Fammi un foglio Excel con le spese", ("Spese 2025", [["Cosa", "Euro"], ["Luce", 80], ["Gas", 120]]), ("Spese 2026", [["Cosa", "Euro"], ["Luce", 80], ["Gas", 120]]), EXCEL),
    "un foglio per ogni mese": ("Fammi un foglio Excel per ogni mese", ("Turni gennaio", PREV), ("Turni", PREV), EXCEL),
    "il titolo dice che e' un altro": ("Fammi un file coi conti", ("Conti", PREV), ("Altri conti", PREV), EXCEL),
    "una seconda lettera, uguale": ("Scrivimi la disdetta della palestra Olimpia, tessera 4471", ("Disdetta", OLIMPIA), ("Seconda disdetta", OLIMPIA)),
    "another copy": ("Write me a letter to the gym, card 4471", ("Letter", OLIMPIA), ("Another letter", OLIMPIA)),
    "solo una parte delle righe": ("Fammi un foglio Excel coi preventivi", ("Preventivi", PREV), ("Il meno caro", PREV[:2]), EXCEL),
}
for che, (chiesto, primo, secondo, *resto) in DUE.items():
    r = due(chiesto, primo, secondo, *resto)
    ver(r == (False, secondo[0]), f"restano tutti e due: {che}", r)
r = due("Scrivimi la disdetta della palestra Olimpia, tessera 4471", ("Disdetta palestra", OLIMPIA), ("Disdetta", OLIMPIA), WORD, None, PDF)
ver(r == (False, "Disdetta"), "uno in Word e uno in PDF: due file", r)
s = {"righe_senza_posto": {"Vecchio": [("a.pdf", "x")]}, "creati_qui": {f"{EXCEL} Vecchio": {"Luce | 80", "Gas | 120"}}}
a = {"titolo": "Nuovo", "fogli": [{"righe": [["Luce", 80], ["Gas", 120]]}]}
ver(C.quale(s, EXCEL, a, True, "un foglio") == f"{EXCEL} Vecchio" and a["titolo"] == "Vecchio" and not s["righe_senza_posto"], "chi mancava nel foglio di prima non si dice piu'", s["righe_senza_posto"])
s = {"creati_qui": {f"{EXCEL} None": {"Luce | 80", "Gas | 120"}}}
ver(C.quale(s, EXCEL, a := {"titolo": "Nuovo", "fogli": [{"righe": [["Luce", 80], ["Gas", 120]]}]}, True, "un foglio") == f"{EXCEL} None" and not a["titolo"], "il primo era senza titolo", a)
import time  # noqa: E402

for storto in ("", None, 7, [], {"a": 1}, "1" * 60_000, "a | " * 20_000, "Gentile " * 20_000, "12/12/2026 " * 9000, "\n".join(f"{i} | Rossi {i} | {i},50 | 12/01/2027" for i in range(4000))):
    s, prima = {}, time.time()
    for titolo in ("Uno", "Due"):
        a = {"titolo": titolo, "sezioni": storto, "fogli": storto}
        C.rifatto(s, C.quale(s, EXCEL, a, True, str(storto)), a, True, str(storto)), C.rifatto(s, C.quale(s, WORD, a, True, str(storto)), a, True, str(storto))
    ver(time.time() - prima < 1.5, f"testo storto o enorme: {str(storto)[:14]!r}", time.time() - prima)

# ---- le richieste intere
import re  # noqa: E402


def metti(carte, cartella):
    pulita()
    (DOC / cartella).mkdir(parents=True, exist_ok=True)
    for n, t in carte.items():
        (DOC / cartella / re.sub(r"\.\w+$", ".txt", n)).write_text(t, encoding="utf-8")
    return [("pc_file_leggi", {"azione": "leggi", "cartella": f"Documenti/{cartella}", "file": ", ".join(re.sub(r"\.\w+$", ".txt", n) for n in carte)})]


word = lambda: {p.name: "\n".join(x.text for x in docx.Document(p).paragraphs) for p in DOC.rglob("*.docx")}  # noqa: E731
LEGGE = metti(CF.PREVENTIVI, "Portoncino")
r, volte = H.jack(CF.PORTONCINO, LEGGE, [("pc_file_cambia", {"azione": "sposta", "cartella": "Documenti/Portoncino", "file": ["offerta_ottobre.txt", "documento senza titolo.txt"], "dove": "Scaduti"})],
                  [("crea_file", CF.FOGLIO_AMBRA)], [("crea_file", CF.FOGLIO_AMBRA)], [("crea_file", CF.LETTERA_AMBRA)], [("crea_file", CF.LETTERA_AMBRA_2)], "Fatto: foglio e lettera sono in Portoncino.")
ver(list(word()) == ["Lettera accettazione preventivo - Pontelungo.docx"] and "riuscite a eseguire il montaggio" in "".join(word().values()), "ambra: una lettera sola, col nome di prima e dentro l'ultima", word())
ver(r["reply"].count("📎") == 2, "e due pulsanti: il foglio e la lettera", r["reply"])
FAI = "Leggi i preventivi nella cartella Portoncino dei Documenti. Scrivimi una lettera in Word a Serramenti Pontelungo, dove accetto il preventivo 2231, e una a Infissi Verdalba, dove dico di no. Salvale in Portoncino."
A, B = [("crea_file", {"formato": "word", "titolo": t, "sezioni": [{"testo": lett(chi, corpo, "Ettore Salvi")}]}) for t, chi, corpo in (("Accettazione", "Spett.le Serramenti Pontelungo", "accetto il preventivo 2231 da 1.551,00 euro."), ("Rifiuto", "Spett.le Infissi Verdalba", "ho scelto un'altra ditta, che chiede 1.551,00 euro."))]
H.jack(FAI, metti(CF.PREVENTIVI, "Portoncino"), [A], [B], "Ecco le due lettere.")
ver(sorted(word()) == ["Accettazione.docx", "Rifiuto.docx"], "due lettere chieste: restano due", word())
assert H
fine()
