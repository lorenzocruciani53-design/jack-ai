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


# ---- ricontrollato lo stesso giorno: un documento giusto resta com'e', e si corregge solo quello che e' dimostrato sbagliato
TE, BG = ["Nome", "Cognome", "Via", "CAP", "Città"], ["24121", "Bergamo"]
CASE = [["Ada", "Verdi", "via dei Tigli 14", *BG], ["Ivo", "Verdi", "via dei Tigli 14", *BG], ["Lia", "Neri", "viale Italia 31", *BG], ["Ugo", "Conti", "via Po 3", *BG], ["Eva", "Bassi", "via Adda 5", *BG]]
PER_BUSTE = "Mi prepari sul desktop un Word con gli indirizzi per le buste? "


def blocchi(*voci):
    """«Ada e Ivo Verdi/via dei Tigli 14» → la busta, con sotto 24121 Bergamo (se non c'e' gia' scritto un posto)."""
    return "\n\n".join("\n".join([*v.split("/"), *([] if v.count("/") > 1 else ["24121 Bergamo"])]) for v in voci)


def prova(nome, chiesto, testa, gente, doc, atteso=None, dentro=(), mai=(), come="sezioni"):
    """Il documento dell'AI passa di qui. atteso None = deve restare IDENTICO; se no il testo nuovo (o True: guardare «dentro» e «mai»)."""
    b = X.buste(chiesto, testo(gente, testa))
    a = {"formato": "word", "titolo": "Indirizzi", **({"testo": doc} if come == "testo" else {"tabella": doc} if come == "tabella" else {"sezioni": doc if isinstance(doc, list) else [{"titolo": "", "testo": doc}]})}
    n, nota, _no = X.metti({"stessa_casa": b} if b else {}, a)
    esce = n.get(come) if come != "sezioni" or isinstance(doc, list) else n["sezioni"][0]["testo"]
    ver((n == a and nota == "") if atteso is None else (atteso is True or esce == atteso) and "LI HA MESSI L'APP" in nota and all(x in str(esce) for x in dentro) and not any(x in str(esce) for x in mai), nome, esce if b else "niente buste")
    return b


def nomi(b):
    return [x["nomi"] for x in b["case"]] if b else None


# 4. civico, interno, scala, frazione in una colonna loro
CIV = ["Cognome", "Nome", "Via", "Civico", "CAP", "Città"]
b = prova("il civico nella sua colonna: via Roma 12 e via Roma 40 sono due case", "Una lettera per famiglia, mi prepari il Word con gli indirizzi?", CIV, [["Conti", "Ada", "via Roma", 12, *BG], ["Bassi", "Lia", "via Roma", 40, *BG], ["Neri", "Teo", "via Po", 3, *BG]],
          blocchi("Ada Conti/via Roma 12", "Lia Bassi/via Roma 40", "Teo Neri/via Po 3"))
ver(b and [x["via"] for x in b["case"]] == ["via Roma 12", "via Roma 40", "via Po 3"], "e nella nota c'e' il numero", b)
b = prova("due interni dello stesso palazzo sono due case", "Un avviso per ogni famiglia, fammi il foglio con gli indirizzi", ["Cognome", "Nome", "Indirizzo", "Interno", "CAP", "Città"], [["Conti", "Ada", "via Roma 12", "int. 3", *BG], ["Bassi", "Lia", "via Roma 12", 8, *BG], ["Neri", "Teo", "via Po 3", None, *BG]],
          blocchi("Ada Conti/via Roma 12, int. 3", "Lia Bassi/via Roma 12, int. 8", "Teo Neri/via Po 3"))
ver(b and [x["via"] for x in b["case"]] == ["via Roma 12, int. 3", "via Roma 12, int. 8", "via Po 3"], "con l'interno scritto", b)
b = X.buste("una busta per casa", testo([["Ada", "Conti", "via Roma", "12/A", "B", 3, "Valverde", *BG], ["Ivo", "Conti", "Via Roma", "12 a", "B", 3, "Valverde", *BG], ["Lia", "Bassi", "via Roma", "12/A", "C", 3, "Valverde", *BG], ["Teo", "Neri", "via Roma", "12/A", "B", 3, "Longuelo", *BG]], ["Nome", "Cognome", "Via", "N.", "Scala", "Piano", "Frazione", "CAP", "Città"]))
ver(nomi(b) == ["Ada e Ivo Conti", "Lia Bassi", "Teo Neri"] and b["case"][0]["via"] == "via Roma 12/A, scala B, piano 3, fraz. Valverde", "numero, scala, piano e frazione", b and b["case"])
b = X.buste("una busta per casa", testo([["Ada", "Conti", "via Roma 12", 3, *BG], ["Ivo", "Conti", "via Roma 12", None, *BG], ["Lia", "Bassi", "via Po 4", None, *BG]], ["Nome", "Cognome", "Via", "Interno", "CAP", "Città"]))
ver(nomi(b) == ["Ada Conti", "Ivo Conti", "Lia Bassi"] and "manca l'interno" in b["guarda"][0], "a uno manca l'interno: non si uniscono, e si dice", b)
ver(X.buste("una busta per casa", testo([["Ada", "Conti", "via Roma", *BG], ["Ivo", "Conti", "via Roma", *BG], ["Lia", "Bassi", "via Po", *BG]], TE)) is None, "le vie senza numero, e nessuna colonna che lo dica: niente")
ver(X.buste("una busta per casa", testo([["Ada", "via Roma 1", "via Po 1"], ["Ivo", "via Roma 1", "via Po 2"], ["Lia", "via Roma 3", "via Po 3"]], ["Nome", "Residenza", "Domicilio"])) is None, "due indirizzi a testa: quale, non si sa")
ver(X.buste("una busta per casa", testo([["Ada", "via Roma 1", "B/3"], ["Ivo", "via Roma 1", "B/4"], ["Lia", "via Roma 3", "A/1"]], ["Nome", "Via", "Scala/Interno"])) is None, "una colonna che non si capisce: niente")
b = X.buste("una busta per casa", testo([["Ada", "Conti", "via 25 Aprile", *BG], ["Ivo", "Neri", "via 25 Aprile", *BG], ["Lia", "Bassi", "via Po 4", *BG], ["Teo", "Galli", "via Po 9", *BG]], TE))
ver(nomi(b) == ["Ada Conti", "Ivo Neri", "Lia Bassi", "Teo Galli"] and "numero civico" in b["guarda"][0], "«via 25 Aprile» non ha il numero: non si sa se e' la stessa casa", b)

# 5. i nomi sono nomi, e non codici
SOCI = [[12, "Conti", "Ada", "via dei Tigli 14", *BG], [15, "Conti", "Ugo", "via dei Tigli 14", *BG], [18, "Bassi", "Lia", "viale Italia 31", *BG], [21, "Neri", "Teo", "via Po 3", *BG]]
b = prova("N. socio non e' un nome", "Mi fai un Word con gli indirizzi per le buste? Una busta per famiglia", ["N. socio", "Cognome", "Nome", "Indirizzo", "CAP", "Città"], SOCI, blocchi("Ada e Ugo Conti/via dei Tigli 14", "Lia Bassi/viale Italia 31", "Teo Neri/via Po 3"))
ver(nomi(b) == ["Ada e Ugo Conti", "Lia Bassi", "Teo Neri"], "coi nomi veri", nomi(b))
CLI = [["C001", "Ada Conti", "via Roma 2", *BG], ["C002", "Lia Neri", "via Po 3", *BG], ["C003", "Ugo Bassi", "via Adda 4", *BG]]
ver(nomi(prova("il codice cliente nemmeno", "una lettera per indirizzo", ["Codice cliente", "Nominativo", "Indirizzo", "CAP", "Comune"], CLI, blocchi("Ada Conti/via Roma 2", "Lia Neri/via Po 3", "Ugo Bassi/via Adda 4"))) == ["Ada Conti", "Lia Neri", "Ugo Bassi"], "il nominativo si'")
ver(X.buste("una lettera per indirizzo", testo([[r[0], *r[2:]] for r in CLI], ["Cliente", "Indirizzo", "CAP", "Comune"])) is None, "solo codici, nessun nome: niente")
ver(nomi(X.buste("una lettera per indirizzo", testo([["privato", *r[1:]] for r in CLI], ["Cliente", "Nominativo", "Indirizzo", "CAP", "Comune"]))) == ["Ada Conti", "Lia Neri", "Ugo Bassi"], "«Cliente: privato» non e' un nome")

# 8. la forma l'ha chiesta l'utente
TEL = [*TE, "Telefono"]
G_TEL = [[*r, f"333 555 010{i}"] for i, r in enumerate(CASE)]
prova("«Famiglia e il cognome, senza i nomi» resta cosi'", PER_BUSTE + "Una busta per famiglia, e sopra scrivi «Famiglia» e il cognome, senza i nomi", TEL, G_TEL, blocchi("Famiglia Verdi/via dei Tigli 14", "Famiglia Neri/viale Italia 31", "Famiglia Conti/via Po 3", "Famiglia Bassi/via Adda 5"))
prova("cognome, indirizzo e telefono restano", "Mi fai un Word con l'elenco, una riga per famiglia: cognome, indirizzo e telefono", TEL, G_TEL,
      "Verdi, via dei Tigli 14, 24121 Bergamo, tel. 333 555 0100 e 333 555 0101\nNeri, viale Italia 31, 24122 Bergamo, tel. 333 555 0102\nConti, via Po 3, 24121 Bergamo, tel. 333 555 0103\nBassi, via Adda 5, 24121 Bergamo, tel. 333 555 0104")
DUE = [["Ada", "Verdi", "via Roma 2", *BG], ["Lia", "Neri", "via Roma 2", "33100", "Udine"], ["Ugo", "Conti", "via Po 3", *BG]]
MITT = "Mittente: Marta Galli, via Mazzini 4, Udine\n\n"
prova("il mittente in cima, e la stessa via in due citta'", "Un Word con gli indirizzi, una busta per famiglia, e in cima metti il mittente: Marta Galli, via Mazzini 4, Udine", TE, DUE, MITT + blocchi("Ada Verdi/via Roma 2", "Lia Neri/via Roma 2/33100 Udine", "Ugo Conti/via Po 3"))
prova("anche se il mittente l'ha messo l'AI da sola", "una busta per famiglia", TE, DUE, MITT + blocchi("Ada Verdi/via Roma 2", "Lia Neri/via Roma 2/33100 Udine", "Ugo Conti/via Po 3"))
A_TESTA = blocchi("Ada Verdi/via dei Tigli 14", "Ivo Verdi/via dei Tigli 14", "Lia Neri/viale Italia 31", "Ugo Conti/via Po 3", "Eva Bassi/via Adda 5")
GIUSTE = ("Ada e Ivo Verdi/via dei Tigli 14", "Lia Neri/viale Italia 31", "Ugo Conti/via Po 3", "Eva Bassi/via Adda 5")
prova("due buste per la stessa casa diventano una, e il mittente resta", "una busta per famiglia", TE, CASE, MITT + A_TESTA, MITT + blocchi(*GIUSTE))
prova("coi telefoni messi dall'AI: restano tutti e due", "una busta per famiglia", TEL, G_TEL, "\n".join(f"{r[0]} {r[1]}, {r[2]}, {r[3]} {r[4]}, tel. {r[5]}" for r in G_TEL),
      "\n".join(["Ada e Ivo Verdi, via dei Tigli 14, 24121 Bergamo, tel. 333 555 0100, tel. 333 555 0101", *(f"{r[0]} {r[1]}, {r[2]}, {r[3]} {r[4]}, tel. {r[5]}" for r in G_TEL[2:])]), come="testo")

# 9. chi e' escluso per nome resta fuori, e chi ci va ci resta
SENZA = blocchi("Ada e Ivo Verdi/via dei Tigli 14", "Lia Neri/viale Italia 31", "Eva Bassi/via Adda 5")
for s in ("Una busta per famiglia, tranne i Conti che li vedo di persona", "Una busta per famiglia, e i Conti saltali: li vedo domenica", "Una busta per famiglia. Ugo Conti no, gliel'ho già data", "una busta per famiglia, i Conti lasciali fuori", "una busta per famiglia, solo i Verdi, i Neri e i Bassi",
          "Una busta per famiglia, ai Conti non mandarla", "una busta per famiglia, tranne i conti"):
    b = prova(s, s, TE, CASE, SENZA)
    ver(b and nomi(b) == ["Ada e Ivo Verdi", "Lia Neri", "Eva Bassi"] and [n for n, _v in b["fuori"]] == ["Ugo Conti"], "  e nella nota non c'e'", b and (nomi(b), b["fuori"]))
b = prova("i Conti esclusi, e l'AI ce li ha messi", "Una busta per famiglia, tranne i Conti", TE, CASE, blocchi(*GIUSTE), SENZA)
GRUPPO = [[*r, "famiglia" if i % 3 == 0 else "amici"] for i, r in enumerate(CASE)]
b = prova("«solo una busta per famiglia» non vuol dire solo quelli del gruppo famiglia", "Mi fai gli indirizzi per le buste? Solo una busta per famiglia, mi raccomando", [*TE, "Gruppo"], GRUPPO, blocchi(*GIUSTE))
ver(b and not b["fuori"], "gli amici ci sono", b)
ver(nomi(X.buste("Una busta per casa, agli amici no", testo(GRUPPO, [*TE, "Gruppo"]))) == ["Ada Verdi", "Ugo Conti"], "«agli amici no»", X.buste("Una busta per casa, agli amici no", testo(GRUPPO, [*TE, "Gruppo"])))
ver(nomi(X.buste("Una busta per casa, solo agli amici e anche a Ugo Conti", testo(GRUPPO, [*TE, "Gruppo"]))) == ["Ivo Verdi", "Lia Neri", "Ugo Conti", "Eva Bassi"], "«solo agli amici, e anche a Ugo»", X.buste("Una busta per casa, solo agli amici e anche a Ugo Conti", testo(GRUPPO, [*TE, "Gruppo"])))
for s in ("una busta per famiglia; i Conti li vedo domenica", "una busta per famiglia, tranne mia cugina", "una busta per famiglia, i vicini saltali", "una busta per famiglia, tranne i Conti. Anzi no, metti anche loro", "una busta per famiglia, solo ai parenti stretti"):
    ver(X.buste(s, testo(CASE, TE)) is None, "non si capisce chi: niente nota e niente correzione", s)

# ---- persone normali
prova("gia' giuste, scritte su una riga sola", "una busta per famiglia", TE, CASE, "\n".join(x.replace("\n", ", ") for x in blocchi(*GIUSTE).split("\n\n")), come="testo")
prova("gia' giuste, numerate", "una busta per famiglia", TE, CASE, "\n\n".join(f"{i + 1}. {x}" for i, x in enumerate(blocchi(*GIUSTE).split("\n\n"))))
prova("numerate e una di troppo: i numeri e il totale tornano", "una busta per famiglia", TE, CASE, "\n\n".join(f"{i + 1}. {x}" for i, x in enumerate(A_TESTA.split("\n\n"))) + "\n\nTotale: 5 buste",
      "\n\n".join(f"{i + 1}. {x}" for i, x in enumerate(blocchi(*GIUSTE).split("\n\n"))) + "\n\nTotale: 4 buste")
prova("i nomi scritti nell'altro verso, con Famiglia davanti e la sigla", "una busta per famiglia", TE, CASE, blocchi("Gent.ma Famiglia Verdi/Via dei Tigli, 14/24121 Bergamo (BG)", "Neri Lia/V.le Italia n. 31/24121 Bergamo (BG)", "Conti Ugo/Via Po 3/24121 Bergamo (BG)", "Sig.ra Eva Bassi/Via Adda 5/24121 BERGAMO"))
prova("una sezione per busta, gia' giuste", "una busta per famiglia", TE, CASE, [{"titolo": x.split("/")[0], "testo": x.split("/")[1] + "\n24121 Bergamo"} for x in GIUSTE])
prova("una sezione per persona: quelle della stessa casa si uniscono", "una busta per famiglia", TE, CASE, [{"titolo": x.split("\n")[0], "testo": x.split("\n", 1)[1]} for x in A_TESTA.split("\n\n")], [{"titolo": x.split("/")[0], "testo": x.split("/")[1] + "\n24121 Bergamo"} for x in GIUSTE])
prova("senza righe vuote fra l'una e l'altra", "una busta per famiglia", TE, CASE, A_TESTA.replace("\n\n", "\n"), blocchi(*GIUSTE).replace("\n\n", "\n"), come="testo")
CUGINI = [["Conti", "Ada", "via Roma 1", *BG], ["Conti", "Ugo", "via Po 7", *BG], ["Conti", "Pia", "via Roma 1", *BG], ["Sarti", "Leo", "via Po 7", *BG]]
prova("stesso cognome in case diverse, cognomi diversi nella stessa casa", "un invito per casa", ["Cognome", "Nome", "Indirizzo", "CAP", "Città"], CUGINI, blocchi("Ada e Pia Conti/via Roma 1", "Ugo Conti e Leo Sarti/via Po 7"))
prova("la stessa cosa fatta male: una per cognome, e uno manca del tutto", "un invito per casa", ["Cognome", "Nome", "Indirizzo", "CAP", "Città"], [*CUGINI, ["Galli", "Noè", "via Adda 9", *BG], ["Riva", "Zoe", "via Adda 2", *BG]], blocchi("Ada e Pia Conti/via Roma 1", "Ugo Conti/via Po 7", "Leo Sarti/via Po 7", "Noè Galli/via Adda 9"),
      blocchi("Ada e Pia Conti/via Roma 1", "Ugo Conti e Leo Sarti/via Po 7", "Noè Galli/via Adda 9", "Zoe Riva/via Adda 2"))
for s in ("Una riga per persona, anche se abitano insieme", "Mi fai le etichette? Un'etichetta a testa, pure se vivono nella stessa casa, una etichetta per persona"):
    ver(not X.serve(s), "una a testa l'ha chiesta apposta", s)
ver(X.serve("Una busta per invitato, ma una sola per quelli che abitano insieme"), "«ma una sola per chi abita insieme» invece si'")
NUOVO = [*CASE[:3], ["Ugo", "Conti", "via Po 3", *BG], ["Eva", "Bassi", "via Adda 5", *BG]]
NUOVO = [[*r, n] for r, n in zip(NUOVO, (None, None, "allergica alle noci", "si è trasferito, ora sta in via della Pace 9, 01100 Viterbo", "il nuovo studio è in via Mazzini 8, 33100 Udine"))]
b = prova("l'indirizzo vecchio diventa quello nuovo, e il telefono resta", "una busta per famiglia", [*TE, "Note"], NUOVO, blocchi(*GIUSTE[:2], "Ugo Conti/via Po 3/24121 Bergamo/Tel. 333 555 0199", GIUSTE[3]), blocchi(*GIUSTE[:2], "Ugo Conti/via della Pace 9/01100 Viterbo/Tel. 333 555 0199", GIUSTE[3]))
ver(b and b["case"][3]["via"] == "via Adda 5" and "studio" in b["guarda"][0], "lo studio non e' casa sua: si dice e basta", b)
ver(X.buste("una busta per casa", testo([[*CASE[0], "prima stava in via Po 9, 24100 Bergamo, ora qui"], *[[*r, None] for r in CASE[1:]]], [*TE, "Note"]))["case"][0]["nomi"] == "Ada e Ivo Verdi", "«prima stava in via Po 9»: quello giusto e' nella tabella")
prova("l'AI racconta in fondo l'indirizzo nuovo: non e' una busta in piu'", "una busta per famiglia", [*TE, "Note"], NUOVO, blocchi(*GIUSTE[:2], "Ugo Conti/via della Pace 9/01100 Viterbo", GIUSTE[3]) + "\n\nNota: il nuovo indirizzo di Ugo Conti è via della Pace 9, preso dalle note.")
PALAZZO = [["Ada", "Conti", "via Roma 12", 3, *BG], ["Ivo", "Conti", "via Roma 12", 3, *BG], ["Lia", "Bassi", "via Roma 12", 8, *BG], ["Teo", "Neri", "via Po 3", 1, *BG]]
prova("stesso palazzo: si uniscono solo quelli dello stesso interno", "un avviso per famiglia", ["Nome", "Cognome", "Via", "Interno", "CAP", "Città"], PALAZZO, blocchi("Ada Conti/via Roma 12, int. 3", "Ivo Conti/via Roma 12, int. 3", "Lia Bassi/via Roma 12, int. 8", "Teo Neri/via Po 3, int. 1"),
      blocchi("Ada e Ivo Conti/via Roma 12, int. 3", "Lia Bassi/via Roma 12, int. 8", "Teo Neri/via Po 3, int. 1"))
prova("l'AI l'interno non l'ha scritto: sono comunque due case", "un avviso per famiglia", ["Nome", "Cognome", "Via", "Interno", "CAP", "Città"], PALAZZO, blocchi("Ada e Ivo Conti/via Roma 12", "Lia Bassi/via Roma 12", "Teo Neri/via Po 3"))
TAB = [["Nome", "Indirizzo", "CAP e città", "Telefono"], *([f"{r[0]} {r[1]}", r[2], f"{r[3]} {r[4]}", r[5]] for r in G_TEL)]
prova("una tabella, una riga a testa: si uniscono, coi due telefoni", "una busta per famiglia", TEL, G_TEL, TAB, [TAB[0], ["Ada e Ivo Verdi", "via dei Tigli 14", "24121 Bergamo", "333 555 0100, 333 555 0101"], *TAB[3:]], come="tabella")
prova("una tabella gia' giusta", "una busta per famiglia", TEL, G_TEL, [TAB[0], ["Ada e Ivo Verdi", "via dei Tigli 14", "24121 Bergamo", "333 555 0100"], *TAB[3:]], come="tabella")
prova("chi va a mano in un elenco a parte, scritto dall'AI", CHIESTO, TESTA, GENTE, blocchi("Ada e Ivo Verdi/via dei Tigli 14", "Lia Neri e Teo Bassi/viale Italia 31/00153 Roma", "Ugo Conti/via della Pace 9/01100 Viterbo", "Eva Conti/corso Cavour 5/04100 Latina", "Noè Galli/via Mazzini 4/40137 Bologna") + "\n\nDa consegnare a mano:\nPio Verdi, via dei Tigli 16")
prova("due comuni con lo stesso cap e la stessa via", "una busta per famiglia", TE, [["Ada", "Conti", "via Roma 2", "24020", "Ardesio"], ["Lia", "Neri", "via Roma 2", "24020", "Gromo"], ["Teo", "Bassi", "via Po 3", "24020", "Gromo"]], blocchi("Ada Conti/via Roma 2/24020 Ardesio", "Lia Neri/via Roma 2/24020 Gromo", "Teo Bassi/via Po 3/24020 Gromo"))
prova("un documento per uno: quelli che non ci sono non si aggiungono", "una busta per famiglia", TE, CASE, blocchi("Ada e Ivo Verdi/via dei Tigli 14"))
RIEPILOGO = "\n\nRiepilogo\n" + "\n".join(x.replace("/", ", ") for x in GIUSTE)
prova("le buste, e sotto il riepilogo con gli stessi indirizzi: non sono doppie", "una busta per famiglia", TE, CASE, blocchi(*GIUSTE) + RIEPILOGO)
prova("le lettere intere, una a testa: non e' il foglio degli indirizzi", "una lettera per famiglia", TE, CASE, "\n\n".join(x + "\n\nLa informiamo che l'assemblea si tiene giovedì alle 18 nella sala al piano terra.\n\nIl presidente" for x in A_TESTA.split("\n\n")))
SEDICI = [[n, c, v, *BG, "posta" if k < 12 else "a mano", None] for k, (n, c, v) in enumerate([("Ada", "Verdi", "via dei Tigli 14"), ("Ivo", "Verdi", "via dei Tigli 14"), ("Lia", "Neri", "viale Italia 31"), ("Teo", "Bassi", "V.le Italia, 31"), ("Ugo", "Conti", "via Po 3"), ("Eva", "Conti", "via Po 30"),
          ("Noè", "Galli", "via Adda 5/A"), ("Zoe", "Galli", "Via Adda 5/a"), ("Pia", "Sarti", "via Adda 5"), ("Leo", "Riva", "piazza Roma 1"), ("Dora", "Riva", "p.zza Roma n. 1"), ("Nino", "Moro", "corso Cavour 8"), ("Gino", "Costa", "via Po 3"), ("Rita", "Costa", "via Po 9"), ("Elio", "Lenti", "via Po 11"), ("Sara", "Lenti", "via Po 11")])]
SEDICI[11][6] = "ha cambiato casa, adesso sta in via della Pace 9, 01100 Viterbo"
OTTO = ["Ada e Ivo Verdi/via dei Tigli 14", "Lia Neri e Teo Bassi/viale Italia 31", "Ugo Conti/via Po 3", "Eva Conti/via Po 30", "Noè e Zoe Galli/via Adda 5/A", "Pia Sarti/via Adda 5", "Leo e Dora Riva/piazza Roma 1", "Nino Moro/via della Pace 9/01100 Viterbo"]
OTTO = "\n\n".join(x.replace("/via", "\nvia").replace("/viale", "\nviale").replace("/piazza", "\npiazza").replace("/01100", "\n01100") + ("" if "01100" in x else "\n24121 Bergamo") for x in OTTO)
b = prova("sedici invitati, uno a testa e anche quelli a mano: diventano le otto buste", CHIESTO, TESTA, SEDICI, "\n\n".join(f"{r[0]} {r[1]}\n{r[2]}\n{r[3]} {r[4]}" for r in SEDICI), OTTO)
ver(b and "\n\n".join(map(X._blocco, b["case"])) == OTTO and [n for n, _v in b["fuori"]] == ["Gino Costa", "Rita Costa", "Elio Lenti", "Sara Lenti"], "e la nota ha le stesse otto", nomi(b))
prova("le otto gia' giuste restano com'erano", CHIESTO, TESTA, SEDICI, OTTO)
ver(X.metti({"stessa_casa": X.buste("una busta per famiglia", testo(CASE, TE))}, {"titolo": "Invitati", "diapositive": [{"titolo": "Chi", "testo": A_TESTA}]})[1] == "", "una presentazione non si tocca")
st = {}
ver("ognuna una volta sola" in X.nota(st, "una busta per famiglia, tranne i Conti", {"a": testo(CASE, TE)}) and "FUORI, perche' l'ha detto l'utente" in st["letti_pc"][0] and "Ugo Conti" in st["letti_pc"][0].split("FUORI")[1] and "Ugo Conti" not in st["letti_pc"][0].split("FUORI")[0], "la nota dice chi resta fuori e perche'", st)
ver("fai come ha detto lui" in X.nota({}, PER_BUSTE + "Una busta per famiglia, con sopra il cognome e basta", {"a": testo(CASE, TE)}), "e se la forma l'ha detta lui, la nota non gliela cambia")
ver(X.nota({}, "una busta per famiglia", {"a": testo(CASE, TE), "b": testo(CUGINI, ["Cognome", "Nome", "Indirizzo", "CAP", "Città"])}) == "", "due elenchi diversi: quale, lo sa l'utente")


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
for chiede, si in (("Fammi le buste, una per famiglia", True), ("Fammi le etichette per i soci, una a famiglia", True), ("Prepara gli inviti: uno per casa", True), ("Le mele, una per famiglia", False), ("Fammi le buste, una a testa", False)):
    ver(X.serve(chiede) is si, "«le buste, una per famiglia»", chiede)
# ---- dette in un altro modo (2/1/2027)
for q_, si_ in (('una busta per famiglia, non una per persona', 1), ('raggruppa gli invitati per indirizzo', 1), ('una lettera per persona', 0), ('raggruppa le foto per indirizzo', 0), ('metti in ordine per indirizzo la rubrica', 0)):
    ver(bool(X.serve(q_)) is bool(si_), f"{'parte' if si_ else 'non e per lui'}: {q_}")
fine()
