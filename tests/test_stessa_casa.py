"""«Una busta sola per quelli che abitano insieme, e solo per chi c'è scritto posta» (1/1/2027)."""
import os
import time

os.environ["JACK_SENZA_BROWSER"] = "1"
import openpyxl
from casa_finta import DOC, SC, fine, jack, pulita, ver

from app import cambia_parole
from app import stessa_casa as X

CHIESTO = "Devo spedire gli inviti. L'elenco è invitati, un Excel, nei Documenti. Mi prepari un foglio Word con gli indirizzi da incollare sulle buste? Una busta sola per quelli che abitano insieme, e solo per chi c'è scritto posta, che agli altri gliele diamo a mano. Salvamelo sul desktop."
TESTA = ["Nome", "Cognome", "Via", "CAP", "Città", "Consegna", "Note"]
GENTE = [["Ada", "Verdi", "via dei Tigli 14", "24121", "Bergamo", "posta", None], ["Ivo", "Verdi", "Via dei Tigli, 14", "24121", "Bergamo", "posta", "vegetariano"], ["Pio", "Verdi", "via dei Tigli 16", "24121", "Bergamo", "a mano", None],
         ["Lia", "Neri", "viale Italia 31", "153", "Roma", "posta", None], ["Teo", "Bassi", "viale Italia n. 31", "153", "Roma", "posta", None], ["Ugo", "Conti", "via Roma 2", "33100", "Udine", "posta", "ha cambiato casa, adesso sta in via della Pace 9, 01100 Viterbo"],
         ["Eva", "Conti", "corso Cavour 5", "04100", "Latina", "posta", "viene in treno"], ["Noè", "Galli", "via Mazzini 4", "40137", "Bologna", "posta", "da giugno sta in via Po 3, 10100 Torino"]]


def testo(gente=GENTE, testa=TESTA):
    return "[Foglio: Invitati]\n" + "\n".join(" | ".join("(vuota)" if x is None else str(x) for x in r) for r in [testa, *gente])


b = X.buste(CHIESTO, testo())
ver([x["nomi"] for x in b["case"]] == ["Ada e Ivo Verdi", "Lia Neri e Teo Bassi", "Ugo Conti", "Eva Conti", "Noè Galli"], "una per casa, anche coi cognomi diversi e la via scritta in un altro modo", [x["nomi"] for x in b["case"]])
ver(b["case"][1]["luogo"] == "00153 Roma" and b["case"][2]["via"] == "via della Pace 9" and b["case"][2]["luogo"] == "01100 Viterbo", "il cap coi suoi zeri, e l'indirizzo nuovo dalle note", b["case"])
ver([n for n, _v in b["fuori"]] == ["Pio Verdi"] and b["case"][4]["via"] == "via Mazzini 4" and "via Po 3" in b["guarda"][0], "a mano no; il trasloco di giugno si dice e basta", b)
for chiede, quanti in (("Una lettera per famiglia", 6), ("una busta per ogni famiglia, tranne quelli a mano", 5), ("una busta sola per chi abita insieme", 6), ("una lettera sola per famiglia, solo a quelli di posta", 5)):
    ver(X.serve(chiede) and len(X.buste(chiede, testo())["case"]) == quanti, "quali", (chiede, [x["nomi"] for x in (X.buste(chiede, testo()) or {"case": []})["case"]]))
ver(X.buste("una busta per famiglia, solo per chi ha risposto all'invito", testo()) is None, "se non si capisce chi, decide l'AI")
si = [[*r[:5], "sì" if i % 2 else "no", None] for i, r in enumerate(GENTE)]
ver([x["nomi"] for x in X.buste("una busta per famiglia, solo a chi ha confermato", testo(si, [*TESTA[:5], "Confermato", "Note"]))["case"]] == ["Ivo Verdi", "Lia Neri", "Ugo Conti", "Noè Galli"], "una colonna di sì e no", X.buste("una busta per famiglia, solo a chi ha confermato", testo(si, [*TESTA[:5], "Confermato", "Note"])))
soli = [[f"{r[0]} {r[1]}", f"{r[2]}, {r[3]} {r[4]}"] for r in GENTE]
ver(X.buste("un avviso per casa", testo(soli, ["Condomino", "Indirizzo"]))["case"][0]["nomi"] == "Ada Verdi e Ivo Verdi", "nome e cognome in una colonna sola", X.buste("un avviso per casa", testo(soli, ["Condomino", "Indirizzo"])))
for no in ("mi fai una lettera per il condominio?", "prepara una busta per ogni invitato", "quanto costa una casa a Udine?", "scrivi una mail a tutti", "cerca un appartamento con due camere"):
    ver(not X.serve(no), "non c'entra", no)
ver(X.nota({}, CHIESTO, {"a": "Cara Ada, ci vediamo in via dei Tigli 14."}) == "", "senza tabella, niente")


# ---- la richiesta intera: l'AI ne fa una a testa, e ci mette anche quelli a mano
def prepara():
    pulita()
    wb = openpyxl.Workbook()
    f = wb.active
    for r in [TESTA, *GENTE]:
        f.append(r)
    wb.save(DOC / "invitati.xlsx")


UNA_A_TESTA = "Indirizzi per le buste\n\n" + "\n\n".join(f"{r[0]} {r[1]}\n{r[2]}\n{r[3]} {r[4]}" for r in GENTE)
LEGGE = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/invitati.xlsx"]})]
prepara()
r, volte = jack(CHIESTO, LEGGE, [("crea_file", {"formato": "word", "titolo": "Indirizzi inviti", "sezioni": [{"titolo": "", "testo": UNA_A_TESTA}], "cartella": "Desktop"})], "Fatto: il foglio è sul desktop.")
righe = [x for p in SC.glob("*.docx") for x in cambia_parole.righe_di(p.read_bytes(), p.name) if x.strip()]
ver(len(list(SC.glob("*.docx"))) == 1 and righe.count("Ada e Ivo Verdi") == 1 and righe.count("via dei Tigli 14") == 1 and "Lia Neri e Teo Bassi" in righe and "via della Pace 9" in righe and not any("Pio" in x or "via Roma 2" in x for x in righe), "nel Word ce n'e' una per casa", righe)
detti = [str(m["content"]) for v in volte for m in v if m.get("role") == "tool"]
ver(any("UNA PER CASA, GIA' PRONTE: 5" in x for x in detti) and any("LI HA MESSI L'APP" in x for x in detti), "e Jack lo sa", [x[-300:] for x in detti])
BUONO = X.buste(CHIESTO, testo())
a = {"formato": "word", "titolo": "Buste", "sezioni": [{"titolo": "", "testo": "\n\n".join(map(X._blocco, BUONO["case"]))}]}
ver(X.metti({"stessa_casa": BUONO}, a) == (a, "", ""), "se sono gia' giuste non si tocca niente", X.metti({"stessa_casa": BUONO}, a)[1])
for altro in ({"formato": "word", "titolo": "Lettera", "testo": "Cara Ada, vi aspettiamo in via dei Tigli 14"}, {"formato": "excel", "testo": UNA_A_TESTA}, {"azione": "cambia_testo", "testo": UNA_A_TESTA}):
    ver(X.metti({"stessa_casa": BUONO}, altro) == (altro, "", ""), "un altro documento non si tocca", altro)
t0 = time.time()
for brutto in ("una busta per " * 20_000, "via " * 50_000, "solo per " * 20_000, "via a 1 " * 30_000):
    X.serve(brutto), X.buste(brutto, testo([[*r[:6], brutto[:3000]] for r in GENTE]))
ver(time.time() - t0 < 4, "svelto", round(time.time() - t0, 2))
fine()
