"""Lo stesso orario in cinque righe, e l'utente parla di una: cambia solo quella (app/una_sola_riga.py, 26/12/2026).

    python tests/test_una_sola_riga.py
"""
import sys

import casa_finta as C
from casa_finta import DOC, jack, ver
from app import una_sola_riga as U

import docx

CINE = """CINEFORUM VERDOLINI
Il giovedì, nella sala del municipio
Giovedì | Film | Ora
4 febbraio | Il faro spento | 21.00
11 febbraio | La zia di Torino | 21.00
18 febbraio | Due biglietti per Siena | 21.00
25 febbraio | Un cane di nome Lunedì | 20.45
4 marzo | Sei fratelli e un forno | 21.00
11 marzo | L'inverno dei pescatori | 21.00
Il biglietto costa 4 euro.
La tessera per tutte le serate costa 20 euro. Dopo il film del 25 febbraio si resta a parlarne insieme."""
PANE = "Voce | Euro\nPane di segale | 4,00\nPane ai cereali | 4,00\nPane bianco | 3,00\nFocaccia | 4,00\nTorta di mele | 4,00\nTorta di noci | 4,00\nTorta di mele e noci | 4,00"
TURNI = "Turni di gennaio\n- Ida: mattina, 8:00\n- Ugo: mattina, 8:00\n- Berta: pomeriggio, 14:00\n- Livio: mattina, 8:00"
CAMERE = "Camera | Letti | Prezzo\n12 | 2 | 80\n14 | 2 | 80\n21 | 3 | 95\n22 | 2 | 80"
riga = lambda t, *che: [r for r in t.split("\n") if any(c in r for c in che)]  # noqa: E731
for testo, cerca, nuovo, chiesto, voluto, perche in (
        (CINE, "21.00", "20.30", "In cineforum.docx, nei Documenti, c'è il programma dei film. Quello del 18 febbraio comincia alle 20.30, non più alle 21, e il biglietto adesso costa 5 euro. Cambia solo queste due cose.", riga(CINE, "18 febb"), "il 18 febbraio"),
        (CINE, "21.00", "20.30", "Il film di Siena parte alle 20.30 invece che alle 21", riga(CINE, "Siena"), "dal titolo"),
        (CINE, "21.00", "20.30", "nel cineforum quello del 18 comincia alle 20.30", riga(CINE, "18 febb"), "solo il giorno"),
        (CINE, "21.00", "20.30", "L'11 marzo e il 4 marzo si comincia alle 20.30", riga(CINE, "4 marzo", "11 marzo"), "due giorni"),
        (CINE, "21.00", "20.30", "On February 18 the film starts at 20:30, not at 21", [], "(in inglese il giorno viene dopo il mese: come prima)"),
        (CINE, "21.00", "20.30", "The film on the 18 February starts at 20:30, not at 21", riga(CINE, "18 febb"), "in inglese"),
        (CINE, "21.00", "20.30", "Cambia 21.00 in 20.30 nel cineforum", [], "non parla di una riga: tutte"),
        (CINE, "21.00", "20.30", "Tutti i film cominciano alle 20.30, anche quello del 18 febbraio", [], "tutti"),
        (CINE, "21.00", "20.30", "Le serate cominciano alle 20.30, tranne quella del 18 febbraio", [r for r in riga(CINE, "| 21.00") if "18 febb" not in r], "tranne una"),
        (CINE, "21.00", "20.30", "Il 18 febbraio si comincia alle 20.30, non quella del 4 marzo", riga(CINE, "18 febb"), "una, e l'altra no"),
        (CINE, "4 euro", "5 euro", "Quello del 18 febbraio comincia alle 20.30, e il biglietto adesso costa 5 euro", [], "una riga sola la dice: come sempre"),
        (PANE, "4,00", "4,50", "Il pane di segale adesso costa 4,50", riga(PANE, "segale"), "nel listino, dal nome"),
        (PANE, "4,00", "4,50", "La focaccia passa a 4 euro e 50, il resto lascialo com'è", riga(PANE, "Focaccia"), "il prezzo detto in un altro modo"),
        (PANE, "4,00", "4,50", "Nel listino la focaccia passa da 4 a 4,50, il resto lascialo com'è", riga(PANE, "Focaccia"), "dal prezzo vecchio e nuovo"),
        (PANE, "4,00", "4,50", "Il pane di segale e quello ai cereali costano 4,50", riga(PANE, "segale", "cereali"), "due voci"),
        (TURNI, "8:00", "9:00", "Domani Ida attacca alle 9 e non alle 8", riga(TURNI, "Ida"), "un nome di tre lettere"),
        (TURNI, "8:00", "9:00", "La mattina si comincia alle 9 e non alle 8", [], "vale per chi fa la mattina: come prima"),
        (CAMERE, "80", "85", "La camera 14 costa 85, non 80", riga(CAMERE, "14 |"), "il numero della camera"),
        (CAMERE, "80", "85", "Le camere da 2 letti costano 85 euro e non 80", [], "di tutte quelle da due letti"),
        ("Gentile signor Rossi,\nla casa di via Tigli 4 è del signor Rossi.\nSaluti", "Rossi", "Russo", "Nella lettera il signore si chiama Russo e non Rossi", [], "in una lettera: dappertutto"),
        ("1. Canone: 480 euro\n2. Caparra: 480 euro\n3. Spese: 60 euro", "480 euro", "510 euro", "Il canone passa da 480 a 510 euro", ["1. Canone: 480 euro"], "le voci di un contratto")):
    sue, forse = U.righe(testo, cerca, nuovo, chiesto)
    ver(sue == voluto and not forse, f"quale riga: {perche}", (sue, forse))
ver((v := U.righe(PANE, "4,00", "4,50", "La torta di mele adesso costa 4,50")) == (["Torta di mele | 4,00"], []), "la torta di mele, e c'è anche quella di mele e noci", v)
for chiesto in ("La torta di mele e noci costa 4,50", "La torta di mele e quella di noci costano 4,50"):
    ver(not (v := U.righe(PANE, "4,00", "4,50", chiesto))[0] and len(v[1]) == 3, f"nel dubbio le elenca: {chiesto}", v)


def cineforum():
    D = docx.Document()
    t = D.add_table(1, 3)
    righe = [r.split(" | ") for r in CINE.split("\n") if " | " in r]
    for c, x in zip(t.rows[0].cells, righe[0]):
        c.text = x
    for r in righe[1:]:
        q = t.add_row()
        for i, x in enumerate(r):
            q.cells[i].text = x
    p = D.add_paragraph("Il biglietto costa ")
    p.add_run("4 euro").bold = True
    p.add_run(".")
    D.add_paragraph("La tessera per tutte le serate costa 20 euro. Dopo il film del 25 febbraio si resta a parlarne insieme.")
    D.save(DOC / "cineforum.docx")


def com_e():
    D = docx.Document(DOC / "cineforum.docx")
    return [[c.text for c in r.cells][2] for r in D.tables[0].rows][1:], D.paragraphs[0].text, [x.text for x in D.paragraphs[0].runs if x.bold]


LETTA = ("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/cineforum.docx"]})
CHIEDE = "In cineforum.docx, nei Documenti, c'è il programma dei film. Quello del 18 febbraio comincia alle 20.30, non più alle 21, e il biglietto adesso costa 5 euro. Cambia solo queste due cose."
GIUSTO = (["21.00", "21.00", "20.30", "20.45", "21.00", "21.00"], "Il biglietto costa 5 euro.", ["5 euro"])
cambia = lambda da, a: ("pc_file_cambia", {"azione": "cambia_testo", "file": ["Documenti/cineforum.docx"], "cerca": da, "testo": a})  # noqa: E731
for nome, mosse in (("le mosse vere dell'AI", (cambia("18 febbraio | Due biglietti per Siena | 21.00", "18 febbraio | Due biglietti per Siena | 20.30"), cambia("Il biglietto costa 4 euro.", "Il biglietto costa 5 euro."))),
                    ("l'orario da solo", (cambia("21.00", "20.30"), cambia("Il biglietto costa 4 euro.", "Il biglietto costa 5 euro."), cambia("Due biglietti per Siena", "Due biglietti per Siena | 20.30"))),
                    ("l'orario da solo, due volte", (cambia("21.00", "20.30"), cambia("21.00", "20.30"), cambia("4 euro", "5 euro")))):
    cineforum()
    r, volte = jack(CHIEDE, [LETTA], *[[m] for m in mosse], "Fatto: il film del 18 febbraio comincia alle 20.30 e il biglietto costa 5 euro.")
    ver(com_e() == GIUSTO, f"la richiesta intera, {nome}", (com_e(), [str(m.get("content"))[:300] for m in volte[-1] if m.get("role") == "tool"]))
ver(any("(Solo li'" in str(m.get("content")) and "rimast" in str(m.get("content")) for m in volte[-1] if m.get("role") == "tool"), "e dice che le altre righe con le 21.00 sono rimaste com'erano", [str(m.get("content"))[:400] for m in volte[-1] if m.get("role") == "tool"])
ver(any("gia' a posto" in str(m.get("content")) and "altre 4 righe" in str(m.get("content")) for m in volte[-1] if m.get("role") == "tool"), "la seconda volta dice che è già a posto")
r, volte = jack("Nel cineforum.docx che sta nei Documenti le serate cominciano tutte alle 20.30, non più alle 21: correggi gli orari.", [LETTA], [cambia("21.00", "20.30")], "Fatto: adesso cominciano tutte alle 20.30.")
ver(com_e()[0] == ["20.30", "20.30", "20.30", "20.45", "20.30", "20.30"], "«tutte»: le cambia tutte", com_e())
for riscritta, chiesto, voluto in ((("18 febbraio", "19 febbraio"), "Il film del 18 febbraio si sposta al 19 febbraio e comincia alle 20.30, non più alle 21.", ["19 febbraio", "Due biglietti per Siena", "20.30"]),):
    cineforum()
    r, volte = jack("In cineforum.docx, nei Documenti. " + chiesto, [LETTA], [cambia(*riscritta)], [cambia("21.00", "20.30")], "Fatto.")
    righe = [[c.text for c in x.cells] for x in docx.Document(DOC / "cineforum.docx").tables[0].rows]
    ver(voluto in righe and sum(x[2] == "21.00" for x in righe) == 4, "due cambi nella stessa riga, uno dopo l'altro", righe)
C.fine()
