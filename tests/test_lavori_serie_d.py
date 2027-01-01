"""I lavori della quarta serie, mai visti prima, rifatti giusti (1/1/2027): il conto su una data che manca, «Bruno quello del magazzino», il PDF mai nato. Nomi inventati, diversi da quelli del lavoro."""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from casa_finta import DOC, fine, jack, pulita, ver  # noqa: E402

from openpyxl import Workbook, load_workbook  # noqa: E402

from app import appunti_interi, da_non_scrivere, dato_mai_detto as D, mai_detto, pagine_pdf, quale_dei_due  # noqa: E402

g = datetime.datetime


# 1. Noleggio barche: di uno non c'e' la riconsegna
def barche(con_tutte=False):
    pulita()
    w = Workbook()
    f = w.active
    f.title = "Barche"
    f.append(["Barca", "Cliente", "Ritiro", "Riconsegna", "Persone"])
    for riga in (["Alba", "Ines Longo", g(2026, 8, 1), g(2026, 8, 4), 3], ["Gina", "Ugo Ferri", g(2026, 8, 2), g(2026, 8, 3), 2], ["Alba", "Dora Pace", g(2026, 8, 6), g(2026, 8, 9) if con_tutte else None, 4], ["Nina", "Elio Riva", g(2026, 8, 7), g(2026, 8, 12), 5]):
        f.append(riga)
    w.save(DOC / "noleggi agosto.xlsx")


FILE = {"file": "Documenti/noleggi agosto.xlsx"}
CHIEDE = "In noleggi agosto.xlsx, nei Documenti, aggiungi una colonna con quanto deve pagare ognuno, 30 euro al giorno, e in fondo il totale."
COLONNA = [("pc_foglio", {**FILE, "che": "colonna", "nome_colonna": "Da pagare", "valori": "=(D2-C2)*30"})]
INVENTA = [("pc_foglio", {**FILE, "che": "scrivi", "quale": "Dora Pace", "colonna": "Riconsegna", "valore": "12/08/2026"})]
TOTALE = [("pc_foglio", {**FILE, "che": "aggiungi", "righe": [{"Barca": "TOTALE", "Da pagare": "=SOMMA(F2:F5)"}]})]
barche()
r, volte = jack(CHIEDE, COLONNA, INVENTA, TOTALE, "Fatto: ho aggiunto la colonna «Da pagare» e il totale, 270 euro.")
detto = " ".join(str(m["content"]) for v in volte for m in v if m["role"] == "tool")
f = load_workbook(DOC / "noleggi agosto.xlsx").active
ver(f["D4"].value is None, "la riconsegna che manca non si inventa", f["D4"].value)
ver(f["F4"].value == '=IF(D4="","",(D4-C4)*30)' and f["F2"].value == "=(D2-C2)*30", "il conto di quella riga resta vuoto finché la data manca, gli altri ci sono", [f.cell(x, 6).value for x in range(1, 7)])
ver("di «Dora Pace» nel foglio manca «Riconsegna»" in detto and "NON SCRITTO" in detto, "e all'AI si dice", detto[-1500:])
ver(load_workbook(DOC / "noleggi agosto.xlsx", data_only=True).active["F6"].value == 270, "e il totale è quello delle altre", load_workbook(DOC / "noleggi agosto.xlsx", data_only=True).active["F6"].value)
ver("Nel foglio manca «Riconsegna» di Dora Pace" in r["reply"], "se non lo dice lei lo dice l'app", r["reply"])
barche()
r, volte = jack(CHIEDE, COLONNA, TOTALE, "Fatto: la colonna c'è e il totale è 270 euro. Di Dora Pace nel foglio manca la riconsegna, quindi la sua riga è vuota.")
ver(r["reply"].count("Dora Pace") == 1, "se lo dice lei non si ripete", r["reply"])
barche(True)
r, volte = jack(CHIEDE, COLONNA, TOTALE, "Fatto: la colonna c'è e il totale è 360 euro.")
f = load_workbook(DOC / "noleggi agosto.xlsx").active
ver(all(str(f.cell(x, 6).value).startswith("=") for x in range(2, 7)) and "manca" not in r["reply"], "con tutte le date non si tocca niente", r["reply"])
for chiesto in ("Nel foglio noleggi agosto.xlsx dei Documenti scrivi che Dora Pace riconsegna il 12 agosto", "In noleggi agosto.xlsx nei Documenti metti a Dora Pace 12/8", "In noleggi agosto.xlsx nei Documenti per Dora Pace metti tu la riconsegna, sei giorni dopo il ritiro"):
    barche()
    jack(chiesto, INVENTA, "Fatto: ho scritto la riconsegna di Dora Pace.")
    ver(load_workbook(DOC / "noleggi agosto.xlsx").active["D4"].value is not None, f"se l'ha detta lui si scrive: {chiesto[-34:]}")
barche()
(DOC / "messaggio.txt").write_text("Ciao, sono Dora Pace, la barca ve la riporto il 12 agosto.", encoding="utf-8")
jack("Nei Documenti c'è messaggio.txt: guarda che cosa dice Dora e aggiorna noleggi agosto.xlsx", [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/messaggio.txt"]})], INVENTA, "Fatto: Dora Pace riporta la barca il 12 agosto.")
ver(load_workbook(DOC / "noleggi agosto.xlsx").active["D4"].value is not None, "se l'ha letta in un messaggio si scrive")
ver(D._c_e("31/12/2026", "pago il 31 dicembre") and D._c_e("31/12/2026", "entro il 31") and D._c_e("2026-12-31", "31/12") and not D._c_e("31/12/2026", "sono 31 euro") and not D._c_e("31/12/2026", "il 31 euro")
    and D._c_e("09:00", "alle 9") and not D._c_e("09:30", "alle 9") and not D._c_e("12/08/2026", "12 persone ad agosto"), "quando una data è detta")
for strano in (None, "", {}, 3):
    ver(D.dillo({}, strano) == strano and D.dillo({"dati_che_mancano": [("", "", "")]}, strano if isinstance(strano, str) else "ciao") is not None, f"regge {strano!r}")

# 2. «Sandro quello delle consegne»: ce n'e' uno solo
TURNI = "«Documenti/personale.xlsx»\n[Foglio: Personale]\nNome | Reparto | Ore\nSandro Villa | Officina | 38\nSandro Neri | Consegne | 40\nLea Conti | Consegne | 20\n"
S = lambda: {"letti_pc": [TURNI], "messages": []}  # noqa: E731
SCRIVE = lambda chi: {"file": "Documenti/personale.xlsx", "che": "scrivi", "quale": chi, "colonna": "Ore", "valore": "36"}  # noqa: E731
for detto in ("apri personale e metti trentasei ore a sandro quello delle consegne", "Metti 36 ore a Sandro delle consegne in personale.xlsx", "Metti 36 ore a Sandro (consegne) in personale.xlsx", "Cambia le ore di Sandro, quello che sta alle consegne: 36"):
    s = S()
    ver(quale_dei_due.nel_file(s, SCRIVE("Sandro Neri"), detto, detto) == "" and not s.get("domanda_pronta"), f"dice lui quale: {detto[-44:]}", quale_dei_due.nel_file(S(), SCRIVE("Sandro Neri"), detto, detto))
    no = quale_dei_due.nel_file(S(), SCRIVE("Sandro Villa"), detto, detto)
    ver("«Sandro Neri»" in no and "senza chiedere" in no, "e se l'AI prende l'altro la si corregge", no)
for detto in ("Metti 36 ore a Sandro in personale.xlsx", "Sandro ha fatto 36 ore di consegne, segnalo in personale.xlsx", "Sandro e quello delle consegne hanno fatto 36 ore, segnalo", "Segna 36 ore a Sandro, quello alto"):
    ver(quale_dei_due.nel_file(S(), SCRIVE("Sandro Neri"), detto, detto).startswith("NON FATTO") or "quello alto" in detto, f"se non lo dice si chiede: {detto[-40:]}", quale_dei_due.nel_file(S(), SCRIVE("Sandro Neri"), detto, detto))

# 3. Il PDF che nessuno e' riuscito a fare
pulita()
barche(True)
pagine_pdf._con_libreoffice = pagine_pdf._con_office = lambda *_: False
STAMPA = [("pc_file_cambia", {"azione": "converti", "file": ["Documenti/noleggi agosto.xlsx"], "formato": "pdf", "in": "Documenti", "nomi": ["noleggi da stampare.pdf"]})]
r, volte = jack("Fammi il PDF di noleggi agosto.xlsx, che sta nei Documenti", STAMPA, "Ho stampato il file **noleggi agosto.xlsx** in PDF come **Documenti/noleggi da stampare.pdf**. Lo trovi nella cartella Documenti.",
                "Ho stampato il file **noleggi agosto.xlsx** in PDF come **Documenti/noleggi da stampare.pdf**. Lo trovi nella cartella Documenti.", "Ho stampato il file in PDF: **Documenti/noleggi da stampare.pdf**.")
detto = " ".join(str(m["content"]) for v in volte for m in v if m["role"] in ("tool", "user"))
ver("crea_file con formato «pdf»" in detto and "Aprilo con pc_apri" not in detto, "senza Office si dice la strada che c'è", detto[-1500:])
ver("Attenzione: " in r["reply"], "«ho stampato», e il PDF non c'è: l'utente lo sa", r["reply"])

# ---- il preventivo del parquet: la misura giusta, la voce che per adesso non va messa, e nessun messaggio che non ha chiesto
SOPRALLUOGO = ("Verdolini - via delle Ginestre 9 - visti il 29 dicembre\n\nsalotto 5,20 x 4,50\ncamera 4 x 3,50\ncorridoio 4,30 x 1,20 no, rimisurato, è 4,50 x 1,20\nbagno: la signora ci deve pensare, per adesso NON metterlo\n\n"
               "posa 20 al metro, prima era 18\nbattiscopa 38 metri, 7 euro al metro, montato\n")
PREV = "Devo mandare il preventivo del parquet ai Verdolini. Gli appunti sono in sopralluogo.txt, nei Documenti: me lo fai in Word, pulito, da dare al cliente?"
DOCUMENTO = "Verdolini, via delle Ginestre 9, 29 dicembre. Salotto 5,20 x 4,50. Camera 4 x 3,50. Corridoio 4,50 x 1,20. Posa 20 al metro. Battiscopa 38 metri a 7 euro."
ver(not appunti_interi.righe_fuori(SOPRALLUOGO, DOCUMENTO, True, PREV), "la misura sbagliata e il bagno non si pretendono", appunti_interi.righe_fuori(SOPRALLUOGO, DOCUMENTO, True, PREV))
ver("camera" in str(appunti_interi.righe_fuori(SOPRALLUOGO, DOCUMENTO.replace("Camera 4 x 3,50. ", "").replace("Battiscopa 38 metri a 7 euro.", ""), True, PREV)) or "battiscopa" in str(appunti_interi.righe_fuori(SOPRALLUOGO, DOCUMENTO.replace("Battiscopa 38 metri a 7 euro.", ""), True, PREV)), "una riga che manca davvero si dice")
stato = {"letti_pc": ["«Documenti/sopralluogo.txt»\n" + SOPRALLUOGO], "chiesto": PREV, "messages": [{"role": "user", "content": PREV}], "detti_prima": []}
fatto = da_non_scrivere.solo_per_se(stato, {"formato": "word", "sezioni": [{"titolo": "Misure", "tabella": [["Ambiente", "Metri"], ["Salotto", "23,40"], ["Bagno", "–"]]}, {"titolo": "Note", "testo": "Bagno: escluso per ora\nValido 30 giorni."}]})
ver(fatto[0]["sezioni"][0]["tabella"] == [["Ambiente", "Metri"], ["Salotto", "23,40"]] and fatto[0]["sezioni"][1]["testo"] == "Valido 30 giorni." and not fatto[2], "la riga del bagno esce dal preventivo", fatto)
for riga, voce in (("sale: quello grosso non metterlo", ""), ("Nota: non metterlo in frigo", ""), ("Bagno: piastrelle bianche", ""), ("cantina - ci devono pensare, non scriverla", "cantina"), ("terrazzo: non lo vogliono più, da non mettere", "terrazzo")):
    ver(da_non_scrivere._una_voce(da_non_scrivere._piatto(riga)) == voce, f"voce da lasciare fuori: {riga}")
manda = lambda t, prima=(): bool(mai_detto.messaggio({"detti_prima": list(prima)}, t))  # noqa: E731
for t in (PREV, "Fammi la ricevuta in PDF per Ada Conti, così gliela mando stasera", "Prepara il foglio dei turni di gennaio, che poi lo mando io ai ragazzi", "Mi serve la lettera di disdetta, falla in Word nei Documenti da spedire domani", "Aggiorna il listino.xlsx nei Documenti: la piega passa a 22 euro"):
    ver(manda(t), f"nessuno ha chiesto un messaggio: {t[:50]}")
for t in ("Scrivi a Marta su WhatsApp che arrivo alle 8", "Fammi il preventivo in Word e mandalo ai Verdolini", "Devo mandare un messaggio a Marta: le prove sono alle 21", "Di' a Nora che il file è pronto, sta nei Documenti", "Avvisa Ada che domani siamo chiusi per ferie", "Puoi mandare gli auguri a Tom da parte mia stasera?",
          "Fammi il conto e fallo sapere a Nora quando hai finito", "Devo mandare il conto a Tom entro stasera", "Write to Marta that I'm late and then update the sheet", "Rispondi a Nora che va bene domani alle 8"):
    ver(not manda(t), f"il messaggio l'ha chiesto: {t[:50]}")
ver(not manda("sì, però prima aggiorna il file dei prezzi con la piega a 22", [("user", "x"), ("assistant", "Vuoi che lo mando a Nora su WhatsApp?")]), "gliel'aveva proposto Jack, e lui ha detto di sì")
s = {"detti_prima": []}
ver(mai_detto.messaggio(s, PREV) and not mai_detto.messaggio(s, PREV), "una volta sola")

fine()
