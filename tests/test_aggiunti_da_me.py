"""«De Luca Pietro (Tessera 51)», e nel foglio aveva il 48: nella risposta ci vanno i numeri veri (app/aggiunti_da_me.py, 26/12/2026). Solo persone inventate.

    python tests/test_aggiunti_da_me.py
"""
from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import time

import openpyxl

from app import aggiunti_da_me as A

TESTATA = ["Tessera", "Cognome e nome", "Data di nascita", "Telefono"]


def aggiunte(*righe, prima=45, cambiati=True):
    """Quello che risponde il PC dopo «aggiungi»."""
    return (f"Aggiunte {len(righe)} righe in Documenti/soci.xlsx, foglio «Soci» (righe 14, 15), rilette:\n" + "\n".join(f"- riga {n}: " + " | ".join(f"{k}: {v}" for k, v in zip(TESTATA, r)) for n, r in righe)
            + f"\nTessera: {', '.join(r[0] for _n, r in righe[:12])}, in fila dopo {prima}" + (" (i numeri li ho messi io: quelli della chiamata non erano quelli dopo)" if cambiati else "") + ".")


def fatto(*chiamate):
    """[(le righe della chiamata, la risposta del PC)]: lo stato, e le note."""
    s, note = {}, []
    for righe, testo in chiamate:
        a = {"azione": "foglio", "che": "aggiungi", "righe": [dict(zip(TESTATA, r)) for r in righe]}
        A.voleva(s, a)
        A.segna(s, a, testo)
        note.append(A.nota(s, testo))
    return s, note


TESTA, HADDAD, DELUCA, NERI = (("Testa Bruno", "12/05/1988", "333 5550341"), ("Haddad Samira", "30/01/1995", "333 5550342"), ("De Luca Pietro", "08/11/1979", "333 5550344"), ("Neri Agata", "25/07/1966", "333 5550347"))
s, note = fatto(([("46", *TESTA), ("47", "Longo Fabio", "05/08/1977", "333 5550399"), ("48", *HADDAD)], aggiunte((14, ("46", *TESTA)), (15, ("47", *HADDAD)))),
                ([("51", *DELUCA), ("52", *NERI)], aggiunte((16, ("48", *DELUCA)), (17, ("49", *NERI)), prima=47)))
ver("Haddad Samira ha 47, non 48" in note[0] and "Testa" not in note[0], "sotto alla risposta del PC: chi ha un altro numero", note[0])
ver("De Luca Pietro ha 48, non 51; Neri Agata ha 49, non 52" in note[1] and "Haddad" not in note[1], "e la seconda volta solo i nuovi", note[1])
n = A.nota(s, "In Documenti/soci.xlsx non c'era niente da cambiare: nel foglio c'e' gia' «Testa Bruno» (riga 14), «Longo Fabio» (riga 9), «Haddad Samira» (riga 15), e non ho aggiunto doppioni.")
ver("Testa Bruno, Haddad Samira: li hai aggiunti tu" in n and "Longo" not in n, "ritrovati nel foglio: li aveva aggiunti lui poco fa", n)
ver(A.nota(s, "Queste c'erano gia', e sono rimaste com'erano: Longo Fabio (riga 9).") == "", "chi c'era davvero: niente da dire")

for prima, dopo, che in (
        ("4. De Luca Pietro (Tessera 51) – nuova aggiunta\n5. Neri Agata (Tessera 52)", "4. De Luca Pietro (Tessera 48) – nuova aggiunta\n5. Neri Agata (Tessera 49)", "la risposta di quel lavoro"),
        ("| 51 | De Luca Pietro | 08/11/1979 |\n| 52 | Neri Agata | 25/07/1966 |", "| 48 | De Luca Pietro | 08/11/1979 |\n| 49 | Neri Agata | 25/07/1966 |", "una tabella"),
        ("Pietro De Luca ha la tessera **51**, Agata Neri la **52**.", "Pietro De Luca ha la tessera **48**, Agata Neri la **49**.", "il nome prima del cognome, e due nella stessa riga"),
        ("- Haddad Samira: 48\n- De Luca Pietro: 48", "- Haddad Samira: 47\n- De Luca Pietro: 48", "48 e' sbagliato per una e giusto per l'altro"),
        ("Tessere assegnate: 46, 47, 51 e 52.", "Tessere assegnate: 46, 47, 48 e 49.", "senza nomi: solo i numeri che non sono di nessuno"),
        ("51. De Luca Pietro (tessera 51)", "51. De Luca Pietro (tessera 48)", "il numero dell'elenco non si tocca"),
        ("De Luca Pietro ha il 48, non il 51 come avevo scritto.", "De Luca Pietro ha il 48, non il 51 come avevo scritto.", "quello giusto c'e' gia'"),
        ("De Luca Pietro, telefono 333 5550351, nato l'8/11/1951, 51,00 euro", "De Luca Pietro, telefono 333 5550351, nato l'8/11/1951, 51,00 euro", "telefoni, date e prezzi restano"),
        ("Marini Carla è da richiamare (51 anni)", "Marini Carla è da richiamare (51 anni)", "una persona che non c'entra"), ("Fatto, il foglio è a posto.", "Fatto, il foglio è a posto.", "senza numeri"), ("", "", "vuota")):
    ver(A.corretta(s, prima) == dopo, che, A.corretta(s, prima))
ver(A.corretta({}, "De Luca Pietro 51") == "De Luca Pietro 51" and A.corretta(s, None) is None, "senza righe aggiunte non si tocca niente")
s2, note = fatto(([("46", *TESTA)], aggiunte((14, ("46", *TESTA)), cambiati=False)))
ver(note == [""] and A.corretta(s2, "Testa Bruno, tessera 46") == "Testa Bruno, tessera 46", "numeri giusti da subito: zitto", note)
A.segna(s, {"azione": "annulla"}, "Tornato com'era.")
ver(A.corretta(s, "De Luca Pietro (Tessera 51)") == "De Luca Pietro (Tessera 51)", "annullato: non sono piu' suoi")
for strano in ({"che": "aggiungi", "righe": "x"}, {"che": "aggiungi", "righe": [None, 3, {"a": {"b": 1}}]}, {"che": "aggiungi"}, {}, {"che": "guarda", "righe": []}):
    st = {}
    A.voleva(st, strano), A.segna(st, strano, "Aggiunte 1 righe in x:\n- riga 3: a\n- riga x: b: c"), A.segna(st, strano, None)
    ver(A.nota(st, None) == "" and A.corretta(st, "ciao 3") == "ciao 3", f"chiamate strane: {str(strano)[:44]}")
t0 = time.time()
tanti = [(str(100 + i), f"Verdolini {chr(97 + i % 26)}{chr(97 + i // 26)}no", "01/01/1980", "333") for i in range(300)]
st, _n = fatto(([(str(500 + i), *r[1:]) for i, r in enumerate(tanti)], aggiunte(*((i, r) for i, r in enumerate(tanti)))))
dopo = A.corretta(st, "\n".join(f"- {r[1]}: tessera {500 + i}" for i, r in enumerate(tanti)))
ver(dopo.splitlines()[0].endswith("tessera 100") and dopo.splitlines()[299].endswith("tessera 399"), "trecento righe, tutte giuste", dopo[:200])
A.corretta(st, "51 " * 15000), A.nota(st, "Aggiunte 3 righe in " + "- riga 1: " * 4000), A.segna(st, {"che": "aggiungi"}, "Aggiunte 3 righe in x\n" + "a: 1, " * 5000)
ver(time.time() - t0 < 12, "e in poco tempo", f"{time.time() - t0:.1f} s")

# ---- la richiesta intera, col foglio vero
pulita()
w = openpyxl.Workbook()
w.active.append(TESTATA)
for i in range(12):
    w.active.append([34 + i, f"Socio Verdolini{chr(97 + i)}", "01/02/1970", f"333 55503{i:02}"])
w.save(DOC / "soci.xlsx")
RIGA = [{"Tessera": "51", "Cognome e nome": "De Luca Pietro", "Data di nascita": "08/11/1979", "Telefono": "333 5550344"}, {"Tessera": "52", "Cognome e nome": "Neri Agata", "Data di nascita": "25/07/1966", "Telefono": "333 5550347"}]
r, v = jack("Aggiungi al foglio soci.xlsx nei Documenti, col numero di tessera che viene dopo: De Luca Pietro, nato l'08/11/1979, 333 5550344, e Neri Agata, nata il 25/07/1966, 333 5550347.",
            [("pc_foglio", {"file": "Documenti/soci.xlsx", "che": "guarda"})], [("pc_foglio", {"file": "Documenti/soci.xlsx", "che": "aggiungi", "righe": RIGA})],
            "Fatto: ho aggiunto De Luca Pietro (tessera 51) e Neri Agata (tessera 52) al foglio soci.xlsx.")
foglio = openpyxl.load_workbook(DOC / "soci.xlsx").active
ver([foglio.cell(q, 1).value for q in (14, 15)] in ([46, 47], ["46", "47"]), "nel foglio: 46 e 47", [foglio.cell(q, 1).value for q in (14, 15)])
ver("De Luca Pietro (tessera 46)" in r["reply"] and "Neri Agata (tessera 47)" in r["reply"] and "51" not in r["reply"], "e nella risposta gli stessi", r["reply"])
fine()
