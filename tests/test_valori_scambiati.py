"""La data giusta accanto al corso di un altro (valori_scambiati.py). Nomi di fantasia."""
import casa_finta as H  # noqa: I001 - per prima: vuota le chiavi
import datetime
from app import valori_scambiati as V

ver, OGGI = H.ver, datetime.date(2026, 12, 27)


def carta(chi, corso, fino):
    return f"CENTRO VERDOLINI\nVia Larga 4\nPartecipante: {chi}\nCorso: {corso}\nValido fino al {fino}"


L = {"D/a.pdf": carta("Neri Ada", "uso della gru", "20 maggio 2028"), "D/b.pdf": carta("Bini Ugo", "lavori sul tetto", "6 novembre 2026"), "D/c.pdf": carta("Bini Ugo", "antincendio", "14 giugno 2027"),
     "D/d.pdf": carta("Neri Ada", "antincendio", "12 febbraio 2027"), "D/e.pdf": carta("Conti Eva", "primo soccorso", "12 febbraio 2027")}
S = {"documenti_letti": L}


def prova(t):
    return V.nel_testo(S, {"formato": "word", "testo": t}, OGGI)["testo"]


A = "Buongiorno,\nchiedo questi corsi:\n\n1. Ugo Bini\n   - Corso frequentato: uso della gru\n   - Scadenza: 06/11/2026 (già scaduto)\n\n2. Ada Neri\n   - Corso: antincendio\n   - Scadenza: 12/02/2027\n\nCordiali saluti"
ver(prova(A) == A.replace("uso della gru", "lavori sul tetto"), "il corso di un altro torna quello di quella data", prova(A))
ver(prova("- Ugo Bini, Uso della gru, 6 novembre 2026\n- Ugo Bini, antincendio, 14/06/2027") == "- Ugo Bini, lavori sul tetto, 6 novembre 2026\n- Ugo Bini, antincendio, 14/06/2027", "anche su una riga sola")
v = V.nel_testo(S, {"sezioni": [{"titolo": "Corsi", "testo": "- Ugo Bini: uso della gru, scade il 06/11/2026"}]}, OGGI)
ver("lavori sul tetto" in str(v["sezioni"]), "e nelle sezioni", v)
for t, che in (("- Ugo Bini: lavori sul tetto (06/11/2026), poi uso della gru", "il valore giusto c'e' gia'"), ("- uso della gru, 06/11/2026", "la persona non c'e': la data da sola non basta"),
               ("- Ugo Bini: uso della gru 06/11/2026, antincendio 14/06/2027", "due date"), ("- Eva Conti: antincendio, 12/02/2027", "due documenti con quella data"),
               ("- Ugo Bini: corso nuovo, 06/11/2026", "un valore che non e' di nessuno"), ("Ugo Bini farà uso della gru dal 06/11/2026.", "una frase, non un elenco"), ("- Ugo Bini: uso della gru, 01/01/2030", "una data che non c'e' nei documenti")):
    ver(prova(t) == t, f"non si tocca: {che}", prova(t))
ver(V.nel_testo({}, {"testo": A}, OGGI)["testo"] == A, "senza documenti letti non si tocca niente")
# ---- dentro Jack, per davvero
import docx  # noqa: E402
li = H.DOC / "Attestati"
li.mkdir()
for n, t in L.items():
    (li / (n[2:-4] + ".txt")).write_text(t, "utf-8")
LETTERA = {"formato": "word", "titolo": "Lettera corsi", "in": "Documenti/Attestati", "sezioni": [{"titolo": "Corsi", "testo": A}]}
H.jack("Nei Documenti, cartella Attestati, ci sono gli attestati. Leggili e scrivimi una lettera Word, lì dentro, per il corso scaduto di Ugo Bini e per l'antincendio di Ada Neri.",
       [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Attestati", "file": [n[2:-4] + ".txt" for n in L]})], [("crea_file", LETTERA)], [("crea_file", LETTERA)], "La lettera è pronta.")
nate = list(li.glob("*.docx"))
dentro = "\n".join(p.text for p in docx.Document(nate[0]).paragraphs) if nate else ""
ver("lavori sul tetto" in dentro and "uso della gru" not in dentro, "nel Word c'e' il corso di quella data", dentro or [str(x) for x in li.iterdir()])
H.fine()
