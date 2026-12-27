"""«Le fatture in Fatture, ma solo quelle del 2025», «le foto in Foto, però non quelle di Anna»: quello che si precisa dopo aver detto la cartella (app/solo_quelle.py, 27/12/2026).
Quelli «sicuri» li sposta subito l'app: contava solo la prima meta' della frase, e ci finivano dentro tutte."""
from casa_finta import fine, ver  # noqa: I001 - per prima: vuota le chiavi

import time

from app import in_ordine as O
from app import solo_quelle as S

FATT = ["fattura Bellini.pdf", "fattura 12 Marchetti.pdf", "fattura 2024 Orsini.pdf", "fattura 2025 Orsini.pdf", "fattura pagata Bassetti.pdf"]
CONT = ["contratto Verdolini.pdf", "contratto firmato Orsini.pdf", "contratto affitto.docx"]
FOTO = ["IMG_1.jpg", "IMG_20240811.jpg", "foto 2023 mare.jpg", "anna 1.jpg", "luca 1.jpg"]
ALTRI = ["manuale.pdf", "luca pagella.pdf", "anna tema.docx"]
TUTTI = FATT + CONT + FOTO + ALTRI


def sicuri(detto, file=TUTTI, cartella="Desktop/Vari"):
    r = O.dividi(detto, file, cartella=cartella)
    return {f: c for c, ff in r["piano"].items() for f in ff if f in r["sicuri"]}, r


# ---- (la richiesta, quelli che l'app puo' spostare da sola)
F_, C_, I_, P_ = {f: "Fatture" for f in FATT}, {f: "Contratti" for f in CONT}, {f: "Foto" for f in FOTO}, {f: "Carte" for f in TUTTI if f.endswith(".pdf")}
for detto, giusti in (
    ("Le fatture in Fatture, ma solo quelle del 2025, e i contratti in Contratti.", {"fattura 2025 Orsini.pdf": "Fatture", **C_}),
    ("Le fatture in Fatture solo se sono di quest'anno, i contratti in Contratti.", C_),
    ("Le fatture in Fatture purché siano pagate, i contratti in Contratti.", C_),
    ("I contratti in Contratti (solo quelli firmati), le fatture in Fatture.", {"contratto firmato Orsini.pdf": "Contratti", **F_}),
    ("I contratti, ma solo quelli firmati, in Contratti e le fatture in Fatture.", {"contratto firmato Orsini.pdf": "Contratti", **F_}),
    ("Le foto in Foto, però non quelle di Anna, e i PDF in Carte.", {**{f: "Foto" for f in FOTO if f != "anna 1.jpg"}, **P_}),
    ("Le foto in Foto ma non quelle venute male, i contratti in Contratti.", C_),
    ("Le foto in Foto. Solo quelle del mare però.", {}),
    ("Le foto in Foto, quelle sfocate buttale, e i contratti in Contratti.", C_),
    ("Le foto in Foto. Quelle doppie cancellale. I contratti in Contratti.", C_),
    ("Le fatture in Fatture, quelle pagate in Pagate, i contratti in Contratti.", C_),
    ("Le foto in Foto, quelle di Anna in Anna, i contratti in Contratti.", C_),
    ("Le mie fatture in Mie, i contratti in Contratti.", C_),
    ("Le foto con me in Io, i contratti in Contratti.", C_),
    ("Le foto dove ci sono i bambini in Bambini, i contratti in Contratti.", C_),
    ("Le foto di prima del 2024 in Vecchie, i contratti in Contratti.", C_),
    ("Le fatture dal 2024 in poi in Recenti, i contratti in Contratti.", C_),
    ("Le fatture in Fatture 2025 e i contratti in Contratti.", {**{f: "Fatture 2025" for f in FATT if "2024" not in f}, **C_}),
    ("Le foto del 2023 in Vecchie e quelle del 2024 in Nuove.", {"foto 2023 mare.jpg": "Vecchie", "IMG_20240811.jpg": "Nuove"}),
    ("Le fatture del 2024 in Vecchie e quelle del 2025 in Nuove.", {"fattura 2024 Orsini.pdf": "Vecchie", "fattura 2025 Orsini.pdf": "Nuove"}),
    ("Le fatture del 2024 e del 2025 in Recenti, i contratti in Contratti.", {"fattura 2024 Orsini.pdf": "Recenti", "fattura 2025 Orsini.pdf": "Recenti", **C_}),
    ("Le foto di Anna in Anna, quelle di Luca in Luca.", {"anna 1.jpg": "Anna", "luca 1.jpg": "Luca"}),
    ("Dividi le foto: quelle di Anna in Anna e quelle di Luca in Luca.", {"anna 1.jpg": "Anna", "luca 1.jpg": "Luca"}),
    ("Put the invoices in Invoices, but only the ones from 2025.", {}),
    ("Put the photos in Photos, but not those of Anna, and the contracts in Contracts.", {}),
    ("Les photos dans Photos, mais seulement celles de 2024.", {"IMG_20240811.jpg": "Photos"}),
    # qui non precisa niente, o e' un'altra cosa: come prima
    ("Le fatture in Fatture, i contratti in Contratti e le foto in Foto.", {**F_, **C_}),
    ("Le foto in Foto, che c'è già, e i PDF in Carte.", {**I_, **P_}),
    ("Le foto in Foto, ma non le rinominare, e i PDF in Carte.", {**I_, **P_}),
    ("Le foto in Foto, ma non le ho ancora viste tutte, e i PDF in Carte.", {**I_, **P_}),
    ("Le foto in Foto, se non c'è creala, e i PDF in Carte.", {**I_, **P_}),
    ("Le foto in Foto, quelle di Anna non toccarle, i PDF in Carte.", {**{f: "Foto" for f in FOTO if f != "anna 1.jpg"}, **P_}),
    ("I file di Anna in Anna, quelli di Luca in Luca.", {"anna 1.jpg": "Anna", "anna tema.docx": "Anna", "luca 1.jpg": "Luca", "luca pagella.pdf": "Luca"}),
    ("Le foto le ho finite, quelle in Foto. I PDF in Carte.", {**I_, **P_}),
    ("Le mie foto in Foto e i miei PDF in Carte.", {**I_, **P_}),
    ("Le foto in Foto, quelle con scritto mare nel nome vanno però in Mare.", {f: "Foto" for f in FOTO if "mare" not in f}),
):
    si, r = sicuri(detto)
    ver(si == giusti, f"{detto}", ({f: (si.get(f), giusti.get(f)) for f in TUTTI if si.get(f) != giusti.get(f)}, O.regole(detto)))
si, r = sicuri("I PDF in Carte, quelli di Word in Testi, quelli di Excel in Conti.", ["manuale.pdf", "anna tema.docx", "conti.xlsx"])
ver(si == {"manuale.pdf": "Carte", "anna tema.docx": "Testi", "conti.xlsx": "Conti"}, "«quelli di Word» non sono una parte dei PDF", (si, r))

# ---- «quelle del 2025»: quelle che dicono un altro anno non ci vanno nemmeno alla fine
r = O.dividi("Le fatture del 2025 in Nuove, i contratti in Contratti.", FATT, cartella="Desktop/Vari")
ver("fattura 2024 Orsini.pdf" in r["fuori"] and "fattura Bellini.pdf" in r["piano"]["Nuove"] and "fattura Bellini.pdf" not in r["sicuri"], "quella del 2024 no, quella che non lo dice la guarda l'AI", r)
r = O.dividi("Le fatture del 2025 in Nuove.", ["fattura 2024-2025 Orsini.pdf"], cartella="Desktop/Vari")
ver(r["sicuri"] == ["fattura 2024-2025 Orsini.pdf"], "li dice tutti e due", r)
r = O.dividi("Le foto del 2024 in Foto, i PDF in Carte.", ["IMG_20230101.jpg", "IMG_1.jpg"], cartella="Immagini/Gita 2024")
ver(r["sicuri"] == ["IMG_20230101.jpg", "IMG_1.jpg"], "l'anno e' nel nome della cartella da dividere: le vuole tutte", r)

# ---- testi enormi
for nome, testo in (("solo quelle", "le foto in Foto, ma solo quelle del 2025, " * 160), ("quelle", "quelle di Anna in Anna, " * 260), ("però", "le foto in Foto però non quelle " * 200), ("virgole", "le foto in Foto" + ", " * 3000), ("non", "le foto in Foto " + "non " * 1500), ("anni", "le foto del " + "2025 " * 1200 + "in Foto"),
                    ("prima", "le foto di prima " * 380 + "in Foto"), ("parentesi", "le foto in Foto (" * 380)):
    da = time.time()
    O.dividi(testo, TUTTI, cartella="Desktop/Vari")
    ver(time.time() - da < 1.5, f"enorme, {nome}: sotto un secondo e mezzo", round(time.time() - da, 2))
for coda in ("", ",", "(", "solo", " ma non", "quelle", ", quelle", " solo quelle", "\n\n", "e" * 5000, ", ma solo quelle " * 400):
    ver(isinstance(S.dopo(coda, "Altro", "le foto", O.regole("le foto in Foto")[0]), dict), f"regge anche {coda[:20]!r}")

fine()
