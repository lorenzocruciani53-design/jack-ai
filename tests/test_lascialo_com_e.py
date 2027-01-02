"""«Il foglio e i modelli lasciali come sono»: quello che ha detto di non toccare non si tocca, e quello che ha chiesto di cambiare si cambia (2/1/2027)."""
import time

from casa_finta import DOC, fine, jack, pulita, ver
from app import non_toccarlo as N
import openpyxl

LETTI = {"Documenti/rate musica.xlsx": "Allievo | Pagato", "Documenti/Lettera soci.docx": "Cari soci", "Documenti/listino 2027.xlsx": "Voce | Prezzo", "Documenti/regole.txt": "Le regole"}


def ferma(frase, file="Documenti/rate musica.xlsx", azione="foglio", **altro):
    a = {"file": file, **({"che": "scrivi"} if azione == "foglio" else {}), **altro}
    return bool(N.fermo({"documenti_letti": LETTI}, azione, a, frase))


# ---- detto di non toccarlo
for frase in ("Dimmi chi deve pagare. Il foglio lascialo com'è.", "Prepara le lettere. Il foglio e i modelli lasciali come sono.", "L'Excel non me lo cambiare.", "Non toccare il foglio.", "Il foglio e le lettere restano così.", "Fammi i conti senza modificare l'Excel, mi raccomando.",
              "I file che ti ho detto non li cambiare.", "Il foglio non va toccato.", "non cambiare niente nel foglio, dimmelo e basta", "Lascia stare il foglio delle rate.", "lascia il foglio così com'è", "Guai a toccare il foglio!", "Il foglio non lo devi modificare.", "Non modificare il file rate musica.xlsx",
              "rate musica.xlsx non toccarlo", "Il foglio della musica deve restare com'è.", "Gli originali non li toccare.", "Non mi toccare l'excel", "Calcola quanto manca; il foglio non si tocca.", "Il foglio, mi raccomando, lascialo com'è."):
    ver(ferma(frase), f"ferma: {frase}", N.vietati(frase))
ver(ferma("Le lettere lasciale come sono.", "Documenti/Lettera soci.docx", "cambia_testo") and not ferma("Le lettere lasciale come sono."), "le lettere si', il foglio no")
ver(ferma("Il documento non lo modificare.", "Documenti/Lettera soci.docx", "cambia_testo") and not ferma("Il documento non lo modificare."), "«il documento» e' il Word, non il foglio")
ver(ferma("Il listino lascialo com'è.", "Documenti/listino 2027.xlsx") and not ferma("Il listino lascialo com'è."), "il listino, e non le rate")
ver(not ferma("Il foglio dei soci non toccarlo."), "il foglio dei soci e' un altro")
ver(ferma("Il file con le regole non toccarlo.", "Documenti/regole.txt", "scrivi", testo="x"), "anche riscritto da capo")

# ---- qui vuole proprio che si cambi: nessuno lo ferma
for frase in ("Segna nel foglio che Bruno ha pagato.", "Nel foglio aggiungi Ada, le altre righe lasciale come sono.", "Aggiorna il foglio, le formule non toccarle.", "Nel foglio non toccare le formule, cambia solo i prezzi.", "Il foglio lascialo com'è, aggiungi solo la riga di Ada nel foglio.",
              "Non toccare il foglio finché non te lo dico. Ecco, adesso segna Bruno nel foglio.", "Il resto del foglio lascialo com'è.", "Non cambiare il formato del foglio, aggiungi solo una riga.", "Compila il foglio e le caselle incerte lasciale vuote.",
              "Nel foglio delle rate non toccare la colonna Dovuto.", "Il foglio non lo cambiare tranne la riga di Bruno.", "Non toccare il foglio se non per segnare Bruno.", "Sistema il foglio: i nomi lasciali come sono.", "Il file non si apre, me lo sistemi?", "Il foglio non va, correggilo.",
              "Ho provato a non toccare il foglio ma i conti non tornano: correggi il foglio.", "Non cambiare il nome del file, aggiorna i prezzi.", "Non toccare i colori del foglio, aggiungi una riga.", "Lascia il foglio sul desktop quando hai finito di compilarlo.",
              "Il foglio nuovo lascialo nei Documenti.", "Ti lascio il foglio delle rate, segna chi ha pagato.", "Cambia nel foglio la data e non toccare altro.", "Metti la data nel foglio senza cambiare niente altro.", "Nel foglio segna i pagamenti, i file vecchi non toccarli."):
    ver(not ferma(frase), f"non ferma: {frase}", N.vietati(frase))
ver(not ferma("Il foglio lascialo com'è.", azione="leggi") and not ferma("Il foglio lascialo com'è.", che="guarda"), "leggerlo si puo'")
ver(not ferma("Il foglio lascialo com'è.", "Documenti/quanto deve ognuno.xlsx", "scrivi", testo="x"), "un file nuovo si puo' fare")
ver(not N.fermo({"documenti_letti": LETTI, "scritti_davvero": [{"file": "Documenti/conto.xlsx", "nuovo": True}]}, "foglio", {"file": "Documenti/conto.xlsx", "che": "scrivi"}, "Il foglio lascialo com'è."), "quello che ha appena fatto lui si puo' ritoccare")

# ---- dal vero: prova a scriverci, e il foglio resta com'era
def foglio():
    w = openpyxl.Workbook(); f = w.active; f.title = "Rate"
    for r in (["Allievo", "Chi paga", "Dovuto", "Pagato"], ["Bruno Verdi", "Elsa Verdi", 100, 0], ["Sara Conti", "Paolo Conti", 80, 80]):
        f.append(r)
    DOC.mkdir(parents=True, exist_ok=True); w.save(DOC / "rate musica.xlsx")


SCRIVE = ("pc_foglio", {"file": "Documenti/rate musica.xlsx", "che": "scrivi", "quale": "Bruno Verdi", "colonna": "Pagato", "valore": 50})
for frase, cambia in (("Dimmi quanto deve ancora ognuno. Il foglio lascialo com'è.", False), ("Segnalo nel foglio e dimmi quanto deve ancora.", True)):
    pulita(); foglio(); prima = (DOC / "rate musica.xlsx").read_bytes()
    jack("Le rate sono in rate musica.xlsx nei Documenti. Elsa Verdi mi ha scritto che ha pagato 50 euro per Bruno. " + frase, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/rate musica.xlsx"]})], [SCRIVE], "Elsa Verdi deve ancora 50 euro.")
    ver(((DOC / "rate musica.xlsx").read_bytes() != prima) is cambia, f"il foglio {'cambia' if cambia else 'resta'}: {frase}")
# ---- la stessa chiamata, ripetuta uguale dopo aver riletto le parole dell'utente, passa: fermare per sempre era peggio
st, a = {"documenti_letti": LETTI}, {"file": "Documenti/rate musica.xlsx", "che": "scrivi", "riga": 2}
ver(N.fermo(st, "foglio", a, "Il foglio lascialo com'è.").startswith("NON FATTO") and not N.fermo(st, "foglio", dict(a), "Il foglio lascialo com'è.") and N.fermo(st, "foglio", {**a, "riga": 3}, "Il foglio lascialo com'è."), "una volta per ogni modifica")
ver(all(ferma("Il foglio delle rate non toccarlo.", azione=x) for x in ("cestina", "sposta", "rinomina", "riscrivi")) and ferma("Il foglio non toccarlo.", "rate musica"), "cestinato, spostato, o detto senza «.xlsx»")
M_ = lambda *detti: {"documenti_letti": LETTI, "user_message": detti[-1][1], "messages": [{"role": r, "content": c} for r, c in detti]}  # noqa: E731
SUO = {"file": "Documenti/rate musica.xlsx", "che": "scrivi"}
for detti, ferma_ in (((("user", "Chi deve pagare? Il foglio lascialo com'è."), ("assistant", "Bruno ha pagato 50 euro. Vuoi che li segni nel foglio?"), ("user", "sì, grazie")), False),
                      ((("user", "Chi deve pagare? Il foglio lascialo com'è."), ("assistant", "Bruno deve 50 euro. Ti serve altro?"), ("user", "ok")), True)):
    ver(bool(N.fermo(M_(*detti), "foglio", dict(SUO), "Chi deve pagare? Il foglio lascialo com'è.\n" + detti[-1][1])) is ferma_, f"dopo «{detti[1][1][-34:]}» e «{detti[-1][1]}»")
MAI = (("user", "Il foglio delle rate non lo devi toccare mai."), ("assistant", "Va bene."))
ver(N.fermo(M_(*MAI, ("user", "Bruno mi ha dato 50 euro")), "foglio", dict(SUO), "Bruno mi ha dato 50 euro") and not N.fermo(M_(*MAI, ("user", "Segna 50 euro a Bruno nel foglio delle rate")), "foglio", dict(SUO), "Segna 50 euro a Bruno nel foglio delle rate"), "«mai» vale anche dopo, finche' non lo chiede lui")
ver(not N.fermo({"documenti_letti": LETTI, "copie_fatte": {"lettera soci.docx": "Documenti/Lettera soci (copia).docx"}}, "cambia_testo", {"file": "Documenti/Lettera soci (copia).docx", "testo": "x"}, "L'originale lascialo com'è, fanne una copia."), "la copia si cambia")
# ---- in Jack Code: il file chiamato per nome, e i comandi che lo riscrivono
for nome, percorso, arg, frase, ferma_ in (("modifica_file", "dati/prezzi.csv", {}, "Correggi il totale, prezzi.csv non toccarlo.", True), ("modifica_file", "cassa.py", {}, "Correggi il totale, prezzi.csv non toccarlo.", False), ("scrivi_file", "prezzi.csv", {}, "Non modificare prezzi.csv.", True),
                                           ("elimina_file", "prezzi.csv", {}, "Non modificare prezzi.csv.", True), ("esegui_comando", "", {"comando": "python cassa.py prezzi.csv"}, "Non modificare prezzi.csv.", False), ("esegui_comando", "", {"comando": "echo ciao > prezzi.csv"}, "Non modificare prezzi.csv.", True),
                                           ("esegui_comando", "", {"comando": "Remove-Item dati\\prezzi.csv"}, "Non modificare prezzi.csv.", True), ("esegui_comando", "", {"comando": "python a.py > fuori.txt; type prezzi.csv"}, "Non modificare prezzi.csv.", False),
                                           ("modifica_file", "prezzi.csv", {}, "Aggiorna prezzi.csv con i nuovi, non toccare altro.", False), ("modifica_file", "stile.css", {}, "Il file non si apre, sistemalo", False)):
    ver(bool(N.nel_progetto({}, nome, percorso, arg, frase)) is ferma_, f"{nome} {percorso or arg['comando']}: {frase}")
for s in ("il foglio " * 9000, "non toccare " * 8000, "lascia il foglio e " * 6000, "aggiungi " * 9000, "il foglio della " * 6000, "a" * 90000):
    ini = time.time(); N.vietati(s); ver(time.time() - ini < 1, f"un testo enorme non blocca: {s[:12]!r}", round(time.time() - ini, 2))
# ---- trovati provando le 78.000 frasi scritte nelle altre prove (2/1/2027)
TURNI = ["turni gennaio.xlsx", "spese.xlsx", "altri lavori.xlsx", "numeri utili.txt"]
for frase, si in (
        ("Riportami i cambi in turni gennaio. Se un messaggio non torna lascia il turno com'è e dimmelo", False),
        ("Segna i cambi in turni gennaio, e se c'è un messaggio che non torna lascia il turno com'è", False),
        ("Se un prezzo manca lascia il listino com'è", False),
        ("Se non torna dimmelo, il foglio dei turni non toccarlo", True),
        ("Dimmi se i conti tornano, ma non toccare il foglio", True),
        ("Se puoi, non toccare il foglio", True),
        ("Guarda chi manca: il foglio lascialo com'è", True),
        ("In spese.xlsx crea una copia del foglio 2026 e chiamala 2027, non vuota: i numeri li correggo io", False),
        ("Nel foglio i pagamenti li segno io", True),
        ("Al posto dei finocchi non mettere niente", False),
        ("Dimmi chi deve pagare. Non toccare nulla.", True),
        ("Segna che Rosa ha pagato, gli altri lasciali così", False),
        ("In spese.xlsx cambia 480 in 510 e lascia i numeri vecchi come sono", False),
        ("Il §5 del regolamento dice 30 giorni: il foglio non toccarlo", True),
        ("§12 e §3", False)):
    ver(bool(N.vietati(frase, TURNI)) is si, f"{'vietato' if si else 'libero'}: {frase}", N.vietati(frase, TURNI))
# ---- i modi di dirlo che non capiva, e le eccezioni prese per divieti (un revisore, 2/1/2027)
TUTTI = ["presenze nuoto.xlsx", "listino parrucchiera.xlsx", "lettera genitori.docx", "elenco iscritti.xlsx", "modello ricevuta.docx", "inventario cantina.xlsx", "verbale assemblea.docx"]
for frase, file, si in (("Non toccare l'elenco iscritti", 3, True), ("non modificare l'inventario cantina", 5, True), ("aggiungi Carla nell'elenco iscritti e non toccare i file che ci sono già", 3, False), ("non toccarmi il listino", 1, True), ("non cambiarmi il listino, dimmi i prezzi", 1, True),
                        ("non modificarmi niente nel listino", 1, True), ("non toccare niente tranne la data della lettera", 2, False), ("non toccare niente a parte la lettera, lì correggi gli errori", 2, False), ("non toccare la lettera, dimmi solo se va bene", 2, True), ("non toccare la lettera, mi serve solo il totale", 2, True),
                        ("non toccare la lettera, l'ho già mandata ieri", 2, True), ("non toccare la lettera, se vuoi cambiare qualcosa chiedimelo", 2, True), ("non toccare la lettera, solo la data", 2, False), ("non toccare la lettera, correggi solo gli errori", 2, False), ("il verbale non si può più cambiare", 6, True),
                        ("la lettera va lasciata com'è", 2, True), ("quello delle presenze lascialo così com'è", 0, True), ("non mettere mano al listino", 1, True), ("non scrivere dentro al modello", 4, True), ("non fare modifiche alla lettera", 2, True), ("il listino è quello giusto, guai a te se lo cambi", 1, True),
                        ("usa l'elenco iscritti così com'è senza modificarlo per fare le etichette", 3, True), ("le presenze però vorrei che restassero come sono", 0, True), ("non devi assolutamente toccare nessuno dei file che ci sono", 0, True), ("il modello resta vuoto", 4, True), ("se non c'è nessuno l'elenco resta vuoto", 3, False)):
    v = N.fermo({"documenti_letti": dict.fromkeys(TUTTI, "x")}, "scrivi" if TUTTI[file].endswith("xlsx") else "correggi", {"file": TUTTI[file]}, frase)
    ver(bool(v) is si, f"{'fermo' if si else 'passa'}: {frase}", v[:200])
LETTO = {"messages": [{"role": "assistant", "content": "", "tool_calls": [{"id": "1", "function": {"name": "leggi_file", "arguments": '{"percorso": "uscita/prezzi.csv"}'}}]}, {"role": "tool", "tool_call_id": "1", "content": "prezzi.csv (3 righe)"}]}
C_ = lambda x: ("esegui_comando", "", {"comando": x})  # noqa: E731
NO = "prezzi.csv non toccarlo"
for st_, (nome, percorso, arg), frase, si in (({}, ("modifica_file", "dati/prezzi.csv", {}), "dati/prezzi.csv non toccarlo", True), ({}, ("modifica_file", "altri/prezzi.csv", {}), "dati/prezzi.csv non toccarlo", False), ({}, ("modifica_file", "prezzi 2027.csv", {}), "prezzi 2027.csv non toccarlo", True),
                                              ({}, ("modifica_file", "index.html", {}), "index.html va bene così non cambiarlo", True), ({}, C_("rm copia_prezzi.csv"), NO, False), ({}, C_("python fai.py > nuovi_prezzi.csv"), NO, False), ({}, C_("python fai.py > uscita/prezzi.csv"), NO, False),
                                              (LETTO, C_("python fai.py > uscita/prezzi.csv"), NO, True), ({}, C_("cp nuovo.csv prezzi.csv"), NO, True), ({}, C_("cp prezzi.csv copia.csv"), NO, False), ({}, C_("python fai.py > prezzi.csv"), NO, True), ({}, C_("rm dati/prezzi.csv"), NO, True)):
    ver(bool(N.nel_progetto({**st_}, nome, percorso, arg, frase)) is si, f"{'fermo' if si else 'passa'}: {percorso or arg['comando']} | {frase}")
fine()
