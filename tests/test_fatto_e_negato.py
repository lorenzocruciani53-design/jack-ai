"""I file creati e poi negati, e quelli lasciati indietro (app/fatto_e_negato.py)."""
from casa_finta import BASE, fine, jack, pulita, ver
from app import fatto_e_negato as F

CREATO = "Foglio Excel creato: il pulsante per scaricarlo compare sotto la tua risposta. È già salvato anche sul computer: «{}» in Documenti, controllato. Digli dov'e'; non rifarlo e non spostarlo."
A, B, C = ("Ordine - Apicoltura Moro - gennaio.xlsx", "Ordine - Azienda Moro - gennaio.xlsx", "Ordine - Mulino Bassi - gennaio.xlsx")
SPOSTA = lambda *f: ("pc_file_cambia", '{"azione": "sposta", "file": ["' + '", "'.join(f) + '"], "in": "Desktop/Ordini"}', "PC1: Spostati in Desktop/Ordini: 1, controllato che ci siano. «" + "», «".join(f) + "».")  # noqa: E731
CHIESTO = "Un file per ogni produttore, nella cartella Ordini sul desktop. Chi non arriva al minimo niente file."


def stato(*fatti):
    return {"fatti_pc": [*(("crea_file", "{}", CREATO.format(f)) for f in (A, B, C)), *fatti], "richiesta_intera": CHIESTO, "chiesto": CHIESTO}


ver(set(F._dove_sono(stato(SPOSTA(A)))) == {A.lower(), B.lower(), C.lower()} and F._dove_sono(stato(SPOSTA(A)))[A.lower()] == "Desktop/Ordini", "dove sta ogni file", F._dove_sono(stato(SPOSTA(A))))
for r, quali in (("- **Azienda Moro**: 68,40 €\n- **Apicoltura Moro**: 35 €, sotto il minimo di 40 €, **non l'ho fatto**", [A.lower()]), ("- Azienda Moro: fatto\n- Apicoltura Moro: fatto", []), ("Ho fatto i file; per Lea non l'ho fatto, non aveva ordini.", []),
                 ("Apicoltura Moro: fatto. Il totale di Mulino Bassi non l'ho messo in grassetto.", []), ("Moro non l'ho fatto", [])):
    ver(F.negati(stato(), r) == quali, f"negati: {r[:50]!r}", F.negati(stato(), r))
ver(F.negati(stato(("pc_file_cambia", '{"azione": "cestina", "file": ["' + A + '"]}', f"PC1: Nel cestino, controllato: «{A}».")), "Apicoltura Moro: non l'ho fatto") == [], "se l'ha gia' tolto va bene")

pulita()
(BASE / "Desktop").mkdir(exist_ok=True)
RIGHE = lambda n: {"formato": "excel", "titolo": f"Ordine - {n} - gennaio", "fogli": [{"nome": "Ordine", "righe": [["Prodotto", "Quantità"], ["Mele", 3]]}]}  # noqa: E731
META = {"azione": "sposta", "cartella": "Documenti", "in": "Desktop/Ordini pronti"}
r, volte = jack("Mi serve un file Excel per Azienda Moro, uno per Mulino Bassi e uno per Forno Riva con dentro 3 kg di mele, nella cartella Ordini pronti sul desktop.",
                [("crea_file", RIGHE("Azienda Moro")), ("crea_file", RIGHE("Mulino Bassi")), ("crea_file", RIGHE("Forno Riva"))], [("pc_file_cambia", {**META, "file": ["Ordine - Azienda Moro - gennaio.xlsx"]})],
                "Ho messo i tre file nella cartella Ordini pronti sul desktop.", [("pc_file_cambia", {**META, "file": ["Ordine - Mulino Bassi - gennaio.xlsx", "Ordine - Forno Riva - gennaio.xlsx"]})], "I tre file sono nella cartella Ordini pronti sul desktop.")
trovati = sorted(p.name for p in BASE.rglob("Ordine - *.xlsx"))
dentro = sorted(p.name for p in BASE.rglob("Ordini pronti/*.xlsx"))
ver(len(trovati) == 3 and len(dentro) == 3, "due erano rimasti nei Documenti: ci vanno anche loro", (trovati, dentro))
fine()
