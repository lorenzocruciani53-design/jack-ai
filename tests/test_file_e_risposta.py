"""Nel PDF 1.650 euro e nella risposta 2.040 (app/file_e_risposta.py); la tabella scritta come in un programma; la somma di due numeri dello stesso preventivo; i conti fatti prima del file (app/conti_dai_testi.py)."""
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from casa_finta import fine, ver  # noqa: I001 - per prima: vuota le chiavi

from app import conti_dai_testi as C, file_e_risposta as F, fine_lavoro, soldi_letti, strumento_giusto as G


def creato(a: dict, esito="PDF creato: il pulsante per scaricarlo compare sotto la risposta.") -> dict:
    return {"sul_pc": True, "messages": [{"role": "user", "content": "x"}, {"role": "assistant", "tool_calls": [{"id": "1", "function": {"name": "crea_file", "arguments": json.dumps(a)}}]}, {"role": "tool", "tool_call_id": "1", "content": esito}]}


TABELLA = {"formato": "pdf", "titolo": "Preventivi", "sezioni": [{"titolo": "Confronto", "tabella": [["Imbianchino", "Totale", "Giorni"], ["Sarti", "1.650 euro", "6"], ["Nuova Tinta", "1.969 euro", "4"], ["Alberti", "1.920 euro", "5"]]}]}
ELENCO = {"formato": "pdf", "titolo": "Preventivi", "sezioni": [{"titolo": "Confronto", "testo": "- Sarti: 1.650 euro, 6 giorni\n- Nuova Tinta: 1.969 euro\n- Alberti: 1.920 euro"}]}
DETTA = "| Imbianchino | Totale |\n|---|---|\n| **Alberti** | 1.920 euro |\n| Nuova Tinta | 1.969 euro |\n| Sarti | 2.040 euro |"
for nome, a in (("una tabella", TABELLA), ("un elenco", ELENCO)):
    n = F.manca(creato(a), DETTA)
    ver("Sarti, nel file 1.650 euro e nella risposta 2.040" in n and "Alberti" not in n, f"{nome}: dice qual è la riga diversa", n)
    ver(F.manca(creato(a), DETTA.replace("2.040", "1.650")) == "", f"{nome}: uguali, niente da dire")
ver(F.manca(creato(TABELLA, "Errore: non si puo'"), DETTA) == "", "il file non è nato: se ne occupano altri")

# ---- due cifre diverse, giuste tutte e due (ricontrollo dell'1/1/2027)
testo = lambda t: {"titolo": "Foglio", "sezioni": [{"testo": t}]}  # noqa: E731
MESE = {"titolo": "Abbonamenti", "righe": [["Nome", "Al mese"], ["Filmoteca Base", "12,99 €"], ["Palestra", "35 €"]]}
LISTINO = {"titolo": "Listino", "righe": [["Voce", "Prezzo nuovo"], ["Tenda grande", "33 €"], ["Sedia rossa", "13,20 €"]]}
SARTI = testo("- Sarti: 1.650 euro\n- Nuova Tinta: 1.969 euro")
for nome, a, r in (("all'anno", MESE, "- Filmoteca Base: 155,88 € all'anno\n- Palestra: 420 € all'anno"), ("all'anno, detto sopra", MESE, "In un anno spendi:\n- Filmoteca Base: 155,88 €\n- Palestra: 420 €"), ("all'anno, nella colonna", MESE, "| Nome | All'anno |\n|---|---|\n| Filmoteca Base | 155,88 € |\n| Palestra | 420 € |"),
                   ("a testa", testo("- Pullman: 900 euro\n- Museo: 300 euro"), "- Pullman: 30 euro a testa\n- Museo: 10 euro per persona"), ("quanto risparmi", SARTI, "- Sarti: risparmi 319 euro\n- Nuova Tinta: 319 euro in più"), ("la colonna del risparmio", SARTI, "| Ditta | Risparmio |\n|---|---|\n| Sarti | 319 euro |"),
                   ("quanto manca", testo("- Ada Verdolini: 200 euro\n- Bruno Neri: 200 euro"), "- Ada Verdolini: deve ancora 50 euro\n- Bruno Neri: ha pagato tutto"), ("prima e dopo", LISTINO, "- Tenda grande: prima 30 €\n- Sedia rossa: era 12 €"), ("prima, detto sopra", LISTINO, "I prezzi di prima:\n- Tenda grande: 30 €\n- Sedia rossa: 12 €"),
                   ("circa", testo("- Sarti: 1.649,90 euro"), "- Sarti: circa 1.700 euro"), ("arrotondato", testo("- Sarti: 1.649,90 euro"), "- Sarti: 1.650 euro"), ("senza iva", SARTI, "- Sarti: 1.352,46 euro senza IVA"), ("l'acconto", SARTI, "- Sarti: 500 euro di acconto"),
                   ("il file dice l'acconto", testo("- Sarti: acconto 500 euro"), "- Sarti: 1.650 euro"), ("dentro a una lettera", testo("Gentile Ada, la quota della gita di Pasqua in montagna con gli amici di Sarti e Nuova Tinta è 50 euro.\nA presto"), "- Nuova Tinta: 1.969 euro")):
    ver(F.manca(creato(a), r) == "", f"non è uno sbaglio: {nome}", F.manca(creato(a), r))
for nome, a, r in (("al mese in tutti e due", MESE, "- Filmoteca Base: 12,99 € al mese\n- Palestra: 53 € al mese"), ("la stessa colonna", MESE, "| Nome | Al mese |\n|---|---|\n| Palestra | 53 € |"), ("il prezzo nuovo", LISTINO, "Ho aumentato del 10%. Adesso costano:\n- Tenda grande: 36 €"), ("un euro di differenza", SARTI, "- Sarti: 1.651 euro"),
                   ("coi soffitti", SARTI, "- Sarti: 2.040 euro, soffitti e IVA compresi"), ("il risparmio in tutti e due", testo("- Sarti: risparmi 319 euro"), "- Sarti: risparmi 419 euro")):
    ver(F.manca(creato(a), r) != "", f"questo sì: {nome}")
for pezzo in (" ", "\t", "a", "1", "1.", "- ", "| ", "al mese ", "in piu ", "1 € "):
    t0 = time.thread_time()
    F._OGNI_QUANTO.search((pezzo * 60_000)[:60_000])
    F._UN_ALTRA_COSA.search((pezzo * 60_000)[:60_000] + "§")
    F.manca(creato(SARTI), "- Sarti: 2 euro " + pezzo * 20_000)
    F.manca(creato(testo("- Sarti: 2 euro " + pezzo * 30_000)), "- Sarti: 3 euro")
    ver(time.thread_time() - t0 < 1.5, f"sessantamila volte {pezzo!r}", round(time.thread_time() - t0, 2))

ver(F.manca(creato(TABELLA), "Ecco il foglio: il più economico è Alberti con 1.920 euro.") == "", "senza elenco non si confronta")
ver(F.manca(creato(TABELLA), "- Sarti: 1.650 euro più 390 euro di soffitti") == "", "due cifre nella stessa riga: non si sa quale")
ver(F.manca(creato({"sezioni": "{storto"}), DETTA) == "" and F.manca({"messages": [None, {"role": "assistant", "tool_calls": [{}]}]}, DETTA) == "" and F.manca({}, None) == "", "cose storte")
st = creato(TABELLA)
ver("2.040" in fine_lavoro._file_e_risposta(st, DETTA) and not fine_lavoro._file_e_risposta(st, DETTA), "attaccato alla fine del lavoro, una volta sola")
t0 = time.thread_time()
F.manca(creato({"sezioni": [{"testo": "- a: 1 euro\n" * 4000}]}), "- Sarti 3 euro: 2 euro\n" * 3000)
ver(time.thread_time() - t0 < 2, "un file enorme non lo rallenta", round(time.thread_time() - t0, 2))

# ---- due elenchi sommati, come in un programma
s = '[{"titolo": "Prezzi + [x] + [y]", "tabella": [["Ditta", "Prezzo"]] + [["Sarti", "1.650"], ["Alberti", "1.920"]]}]'
ver(G._scritto(s) == [{"titolo": "Prezzi + [x] + [y]", "tabella": [["Ditta", "Prezzo"], ["Sarti", "1.650"], ["Alberti", "1.920"]]}], "la tabella torna intera, e nelle virgolette non si tocca niente", G._scritto(s))

# ---- 1.650 e 390 nello stesso preventivo fanno 2.040
letti = {"documenti_letti": {"sarti.pdf": "Ditta Sarti: 1.650 euro. Se volete anche i soffitti sono 390 euro in più.", "alberti.pdf": "Totale 1.920 euro"}, "letti_pc": ["Ditta Sarti: 1.650 euro. soffitti 390 euro", "Totale 1.920 euro"], "sul_pc": True}
ver(soldi_letti.verita(dict(letti), "Sarti viene 2.040 euro.", "quanto spendiamo in tutto?") == "", "la somma di due cifre dello stesso documento non è inventata", soldi_letti.verita(dict(letti), "Sarti viene 2.040 euro.", "quanto spendiamo in tutto?"))
ver("3.570" in soldi_letti.verita(dict(letti), "Sarti viene 3.571,30 euro e Alberti 3.570 euro.", "quanto spendiamo in tutto?") or "3.571,30" in soldi_letti.verita(dict(letti), "Sarti viene 3.571,30 euro.", "quanto spendiamo in tutto?"), "una cifra che non viene da niente si dice ancora")

# ---- i conti prima del file
Q = "Mi fai un foglio solo, in PDF, con una tabella da far vedere a mio marito? Per ognuno quanto spendiamo in tutto, coi soffitti e con l'IVA, quanti giorni ci mette. Per primo metti quello che costa meno."
T = {"a/alberti.pdf": "RINO ALBERTI\nTotale: 1.920 euro, IVA compresa.\nDurata dei lavori: 5 giorni.", "a/sarti.pdf": "Ditta Mauro Sarti\nper imbiancare 1.650 euro.\nanche i soffitti sono 390 euro in più.\nCi vogliono 6 giorni"}
for nome, st, q, t, si in (("sì", {}, Q, T, True), ("già fatti", {"contati_testi": {}}, Q, T, False), ("nessun file da fare", {}, "Quanto costa Alberti in tutto?", T, False), ("solo leggere", {}, "Leggimi i preventivi", T, False),
                           ("un documento solo", {}, Q, {"a/alberti.pdf": T["a/alberti.pdf"]}, False), ("senza soldi", {}, Q, {"a.pdf": "ciao", "b.pdf": "6 giorni"}, False), ("fogli Excel", {}, Q, {"a.xlsx": T["a/sarti.pdf"], "b.xlsx": T["a/alberti.pdf"]}, False)):
    ver(C.per_un_file(st, q, t) == si, f"i conti prima del file: {nome}")
DOMANDA = " Voglio sapere quanto costa ognuno in tutto, IVA compresa, e quanti giorni ci mette"
for chiede in ("Mi prepari un riepilogo?", "Mi crei una tabella?", "Puoi farmi un PDF?", "Prepariamo un foglio.", "Mi generi un Excel?", "Puoi prepararmi un documento?", "Mi compili una tabella?", "Mi serve un foglio da stampare.", "Mi fai un confronto?", "Fammi uno schema."):
    ver(C.per_un_file({}, chiede + DOMANDA, T), f"vuole un file: {chiede}")
for chiede in ("Leggimi i preventivi.", "Apri il PDF di Sarti.", "Che cosa c'è nel documento?"):
    ver(not C.per_un_file({}, chiede + DOMANDA.replace("Voglio sapere", "Dimmi"), T), f"non vuole un file: {chiede}")
# ---- «Da pagare: 30» nel foglio delle prenotazioni, e «pagano 39 euro» nella risposta (2/1/2027)
def nel_foglio(*aa, esito="Fatto: aggiunta una riga.") -> dict:
    mm = [{"role": "user", "content": "x"}]
    for k, a in enumerate(aa):
        mm += [{"role": "assistant", "tool_calls": [{"id": str(k), "function": {"name": "pc_foglio", "arguments": json.dumps(a)}}]}, {"role": "tool", "tool_call_id": str(k), "content": esito}]
    return {"sul_pc": True, "messages": mm}


RIGA = {"file": "Documenti/posti.xlsx", "foglio": "Prenotazioni", "che": "aggiungi", "righe": [{"Nome": "Bonfanti", "Fila": "D", "Quanti": "5", "Da pagare": "30"}]}
CONTO = "- **Prenotazioni**: ho aggiunto Bonfanti, fila D, 5 persone.\n\n**Quanto pagano: 39 euro.**\n\nDue adulti 24 €, il nonno 9 €, il bambino 6 €. Totale: 24 € + 9 € + 6 € = **39 €**."
n = F.casella(nel_foglio(RIGA), CONTO)
ver("«posti.xlsx», nella colonna «Da pagare», hai scritto 30, e nella risposta il conto e' 39 euro" in n, "nel foglio 30 e nella risposta 39", n)
ver("39" in (fine_lavoro.manca(nel_foglio(RIGA), CONTO) or ""), "è fra i controlli di fine lavoro")
s = nel_foglio(RIGA)
ver(F.casella(s, CONTO) and F.casella(s, CONTO) == "", "una volta sola")
for nome, aa, r in (("uguali", [{**RIGA, "righe": [{"Nome": "Bonfanti", "Da pagare": 39}]}], CONTO), ("corretto dopo", [RIGA, {"file": "Documenti/posti.xlsx", "che": "scrivi", "quale": "Bonfanti", "colonna": "Da pagare", "valore": "39"}], CONTO),
                    ("la cifra del foglio la dice", [RIGA], "Ho aggiunto i 30 euro di Bonfanti. In tutto pagano 39 euro."), ("il totale del mese", [RIGA], "Ho aggiunto Bonfanti. Il totale del mese adesso è 390 euro."), ("nessuna cifra", [RIGA], "Ho aggiunto Bonfanti in fila D."),
                    ("più righe", [{**RIGA, "righe": [{"Nome": "Ada", "Da pagare": 12}, {"Nome": "Ugo", "Da pagare": 9}]}], "In tutto pagano 21 euro."), ("una formula", [{**RIGA, "righe": [{"Nome": "Bonfanti", "Da pagare": "=5*6"}]}], CONTO),
                    ("un'altra colonna", [{**RIGA, "righe": [{"Nome": "Bonfanti", "Quanti": 5}]}], CONTO), ("il totale della cassa", [{"file": "cassa.xlsx", "che": "aggiungi", "righe": [{"Data": "2/1/2027", "Importo": "45,50"}]}], "Fatto. Il saldo di cassa: in tutto 812,30 €.")):
    ver(F.casella(nel_foglio(*aa), r) == "", f"niente da dire: {nome}", F.casella(nel_foglio(*aa), r))
ver(F.casella(nel_foglio(RIGA, esito="NON SCRITTO ANCORA: …"), CONTO) == "", "non è stata scritta")

# ---- chi rilegge la risposta corregge il conto: la casella del foglio si corregge anche lei, e nessuno rilegge due volte (2/1/2027)
import openpyxl  # noqa: E402

from casa_finta import DOC, R, jack, pulita  # noqa: E402

pulita()
w = openpyxl.Workbook()
w.active.title = "Prenotazioni"
w.active.append(["Nome", "Quanti", "Da pagare"])
w.active.append(["Ada", 2, 24])
w.save(DOC / "posti.xlsx")
RILETTE, vero = [], R._secondo_parere


async def _rilegge(stato, testo):
    if stato.get("gia_riletta"):
        return await vero(stato, testo)
    RILETTE.append(testo)
    return testo.replace("30 euro", "39 euro")

R._secondo_parere = _rilegge
r, volte = jack("Aggiungi Bonfanti nelle prenotazioni di posti, nei Documenti: sono in 5, e dimmi quanto pagano in tutto", [("pc_file_leggi", {"azione": "leggi", "file": "Documenti/posti.xlsx"})],
                [("pc_foglio", {"file": "Documenti/posti.xlsx", "che": "aggiungi", "righe": [{"Nome": "Bonfanti", "Quanti": 5, "Da pagare": 30}]})], "Ho aggiunto Bonfanti. In tutto pagano 30 euro.",
                [("pc_foglio", {"file": "Documenti/posti.xlsx", "che": "scrivi", "quale": "Bonfanti", "colonna": "Da pagare", "valore": 39})], "Ho aggiunto Bonfanti e ho messo 39 euro anche nel foglio. In tutto pagano 39 euro.")
R._secondo_parere = vero
ver(openpyxl.load_workbook(DOC / "posti.xlsx").active["C3"].value in (39, "39") and "39 euro" in r["reply"] and len(RILETTE) == 1, "nella casella c'è il conto corretto, e una rilettura sola", (openpyxl.load_workbook(DOC / "posti.xlsx").active["C3"].value, r["reply"], RILETTE))# ---- chi ha riletto, 2/1/2027: il totale del foglio, il resto da pagare, l'IVA e la quota per quattro non sono la cifra della riga
for riga_, risp_ in (({"Cosa": "pane", "Spesa": "3"}, "Ho segnato il pane. In tutto adesso hai speso 42 euro."), ({"Cosa": "bolletta", "Importo": "84,50"}, "Ho aggiunto la bolletta. Il totale delle bollette è 312 euro."), ({"Cliente": "Ada", "Prezzo": "200"}, "Ho segnato Ada: deve pagare ancora 150 euro in tutto."),
                     ({"Cliente": "Ada", "Prezzo": "200"}, "Ho segnato il lavoro di Ada. Con l'IVA in tutto sono 244 euro."), ({"Nome": "Ada", "Quota": "25"}, "Ada è segnata. Sono in quattro, e in tutto fanno 100 euro."), ({"Nome": "Ada", "Persone": "4", "Quota": "25"}, "Ada è segnata: in tutto pagano 100 euro."),
                     ({"Cosa": "pane", "Costo": "3"}, "Ho segnato il pane. Il conto corrente adesso è a 1.240 euro.")):
    s_ = nel_foglio({"file": "Documenti/spese.xlsx", "che": "aggiungi", "righe": [riga_]})
    ver(F.casella(s_, risp_) == "", f"due cose diverse: {risp_}", F.casella(s_, risp_))

# ---- il secondo che ha riletto, 2/1/2027: il totale di tutti, della settimana, della cena non e' la cifra della riga; il conto fatto vedere pezzo per pezzo si'
for riga_, risp_, si in (({"Cliente": "Ugo", "Importo": "200"}, "Ho messo Ugo. Il totale ora è di 1.450 euro.", False), ({"Cliente": "Ugo", "Importo": "200"}, "Ho messo Ugo nel foglio. Totale clienti: 1.450 euro.", False), ({"Cosa": "Luce", "Importo": "84"}, "Ho aggiunto la luce. Totale bollette: 312 €.", False),
                         ({"Ospite": "Ada", "Quota": "15"}, "Ada è in lista. La cena costa in tutto 480 euro.", False), ({"Ospite": "Ada", "Quota": "15"}, "Ada è in lista. Gli altri devono pagare 45 euro.", False), ({"Cosa": "pane", "Spesa": "3"}, "Fatto. Totale di oggi: 27,40 euro.", False),
                         ({"Cosa": "pane", "Spesa": "3"}, "Fatto. Totale della settimana: 61 euro.", False), ({"Cliente": "Ugo", "Acconto euro": "50"}, "Ho segnato l'acconto di Ugo. Il lavoro in tutto è 300 euro.", False), ({"Cliente": "Ugo", "Quota": "40"}, "Segnato Ugo. Il totale raccolto è 320 euro.", False),
                         ({"Cliente": "Ugo", "Da pagare": "40"}, "Segnato Ugo. Gli altri pagano 320 euro.", False),
                         ({"Nome": "Ugo", "Da pagare": "30"}, "Ugo è nel foglio. In tutto paga 36 euro: due adulti da 15 e un bambino da 6.", True), ({"Nome": "Ugo", "Totale": "48"}, "Ho messo la prenotazione di Ugo. Il conto viene 54 euro.", True), ({"Nome": "Ugo", "Importo": "30"}, "Ugo è segnato. In tutto sono 36 euro: 30,50 di stanza e 5,50 di tassa.", True)):
    s_ = nel_foglio({"file": "Documenti/spese.xlsx", "che": "aggiungi", "righe": [riga_]})
    ver(bool(F.casella(s_, risp_)) == si, f"{'e\' il suo conto' if si else 'un altro totale'}: {risp_[:70]}", F.casella(s_, risp_))

fine()
