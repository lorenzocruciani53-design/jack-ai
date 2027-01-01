"""Due lavori mai visti rifatti giusti (1/1/2027): le foto «dalla 420 alla 424», e nel regolamento solo la disdetta, con la firma una volta sola. Nomi inventati."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from casa_finta import DOC, fine, jack, pulita, ver  # noqa: E402

from docx import Document  # noqa: E402

from app import dappertutto, data_in_fondo, rimasti_li  # noqa: E402

# 1. le foto
FOTO = "Nei Documenti c'è la cartella Telefono mamma. Lei mi ha scritto quali sono in un file lì dentro, cosa sono.txt. Me le dividi in cartelle come dice lei? E se ce n'è qualcuna doppia tienine una sola."
BIGLIETTO = ("Ciao tesoro, allora le foto sono queste\n\n412 413 e 414 il battesimo di Leo\ndalla 420 alla 424 il mare, però la 422 no, quella è la festa di nonna Pina\n431 e 432 nonna Pina, la torta e i regali\n433 ancora il battesimo\n"
             "440 il mare, l'ultima sera\n\nbaci mamma\n")
cartella = DOC / "Telefono mamma"
CI_SONO = ("0412", "0413", "0414", "0420", "0421", "0422", "0423", "0424", "0431", "0432", "0433", "0438", "0440")
SPOSTA = lambda numeri, dove: ("pc_file_cambia", {"azione": "sposta", "cartella": "Documenti/Telefono mamma", "file": [f"IMG_{n}.jpg" for n in numeri], "in": f"Documenti/Telefono mamma/{dove}"})  # noqa: E731
GUARDA = [("pc_file_leggi", {"azione": "elenca", "cartella": "Documenti/Telefono mamma"})]
LEGGE = [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Telefono mamma", "file": ["cosa sono.txt"]})]


def foto(biglietto=BIGLIETTO):
    pulita()
    cartella.mkdir(exist_ok=True)
    for n in CI_SONO:
        (cartella / f"IMG_{n}.jpg").write_bytes(b"\xff\xd8" + n.encode() * 200)
    (cartella / "cosa sono.txt").write_text(biglietto, encoding="utf-8")


dentro = lambda c: sorted(p.stem[-4:] for p in (cartella / c).glob("*.jpg"))  # noqa: E731
DIVIDE = [SPOSTA(("0412", "0413", "0414", "0433"), "Battesimo di Leo")], [SPOSTA(("0420", "0421", "0440"), "Mare")], [SPOSTA(("0422", "0431", "0432"), "Nonna Pina")]
foto()
r, volte = jack(FOTO, GUARDA, LEGGE, *DIVIDE, "Fatto: ho diviso le foto in tre cartelle.", [SPOSTA(("0423", "0424"), "Mare")], "Fatto: battesimo 4 foto, mare 5, nonna Pina 3.")
chiesto = " ".join(str(m["content"]) for v in volte for m in v if m["role"] == "user")
ver(dentro("Mare") == ["0420", "0421", "0423", "0424", "0440"], "«dalla 420 alla 424»: anche la 423 e la 424 finiscono nel mare", dentro("Mare"))
ver("«IMG_0423.jpg», «IMG_0424.jpg»" in chiesto and '"in": "Documenti/Telefono mamma/Mare"' in chiesto and "IMG_0438" not in chiesto.split("Questi file sono rimasti", 1)[-1][:900], "e all'AI si dice quali, e dove", chiesto[-900:])
ver("«IMG_0438.jpg» non l'ho messo in nessuna cartella" in r["reply"], "quella che nel biglietto non c'è si dice e basta", r["reply"])
foto()
r, volte = jack(FOTO, GUARDA, LEGGE, DIVIDE[0], [SPOSTA(("0420", "0421", "0423", "0424", "0440"), "Mare")], DIVIDE[2], "Fatto: battesimo 4 foto, mare 5, nonna Pina 3.")
ver("Questi file sono rimasti" not in str(volte), "se le ha messe tutte non si dice niente")
for riga, detti, tratto in (("412 413 e 414 il battesimo di Leo", {412, 413, 414}, set()), ("dalla 420 alla 424 il mare, però la 422 no", set(), {420, 421, 423, 424}), ("420-424 mare, tranne la 421 e la 422", set(), {420, 423, 424}), ("da IMG_420 a IMG_422 il mare", set(), {420, 421, 422}),
                            ("la 440 non c'entra", set(), set()), ("il 10/12/2026 alle 18:30, 25,50 euro", set(), set()), ("from 420 to 423 the sea, not 421", set(), {420, 422, 423})):
    ver(rimasti_li._della_riga(riga) == (detti, tratto), f"«{riga}»", rimasti_li._della_riga(riga))
foto("la 412 e la 413 il battesimo\n420 e 421 il mare, 431 la nonna\nle altre non lo so\n")
r, volte = jack(FOTO, GUARDA, LEGGE, [SPOSTA(("0412", "0413"), "Battesimo")], [SPOSTA(("0420", "0421"), "Mare")], "Fatto: battesimo e mare.")
ver("«IMG_0431.jpg»" in str(volte) or "0431" in r["reply"], "una dimenticata si rivede o si dice", r["reply"])

# 2. il regolamento
REG = "Nel regolamento della sala prove, regolamento sala.docx, sta nei Documenti, la disdetta adesso bisogna darla 5 giorni prima, non più 2. Correggilo tu, e in fondo mettici la data del 4 gennaio 2027."
PRENOTA, DISDICE = "La sala si prenota almeno 2 giorni prima, scrivendo il nome del gruppo sul registro o con un messaggio al custode.", "Chi ha prenotato e non può venire deve dare la disdetta almeno 2 giorni prima, con un messaggio al custode."
pulita()
d = Document()
for t in ("Regolamento della sala prove", "Approvato dall'assemblea del 12 marzo 2024.", PRENOTA, "Non si possono tenere feste o cene.", DISDICE, "La sala si lascia pulita.", "Letto e approvato.", "Sabaudia, 12 marzo 2024", "Il presidente", "Oreste Marini"):
    d.add_paragraph(t)
d.save(DOC / "regolamento sala.docx")
FILE = {"file": ["Documenti/regolamento sala.docx"]}
r, volte = jack(REG, [("pc_file_cambia", {"azione": "cambia_testo", **FILE, "cerca": "2 giorni prima", "testo": "5 giorni prima"})],
                [("pc_file_cambia", {"azione": "cambia_testo", **FILE, "cerca": "dare la disdetta almeno 2 giorni prima", "testo": "dare la disdetta almeno 5 giorni prima"})],
                [("pc_file_cambia", {"azione": "scrivi", **FILE, "in_fondo": True, "testo": "\nSabaudia, 4 gennaio 2027\nIl presidente\nOreste Marini"})], "Fatto: la disdetta adesso va data 5 giorni prima, e in fondo c'è la data del 4 gennaio 2027.")
righe = [p.text for p in Document(DOC / "regolamento sala.docx").paragraphs]
ver(righe[2] == PRENOTA and righe[4] == DISDICE.replace("2 giorni", "5 giorni"), "cambia la disdetta, e la prenotazione resta com'era", righe[2:5])
ver(righe[-4:] == ["Letto e approvato.", "Sabaudia, 4 gennaio 2027", "Il presidente", "Oreste Marini"], "la firma ricopiata non si ripete: cambia la data che c'era", righe[-6:])
SUE = "la disdetta va data 5 giorni prima, non più 2"
for cerca in ("2 giorni prima", "almeno 2 giorni prima", "2 giorni", "almeno 2 giorni"):
    ver(dappertutto.di_altro(cerca, [PRENOTA, DISDICE], SUE) == ([1], [0]), f"«{cerca}» sta in due cose diverse", dappertutto.di_altro(cerca, [PRENOTA, DISDICE], SUE))
for cerca, sue in (("2 giorni prima", "tutti i 2 giorni diventano 5"), ("Chi ha prenotato", SUE), ("2 giorni prima", "nel regolamento cambia 2 giorni prima in 5 giorni prima")):
    ver(dappertutto.di_altro(cerca, [PRENOTA, DISDICE], sue) == ([], []), f"«{sue}» ({cerca}): si cambia dove sta", dappertutto.di_altro(cerca, [PRENOTA, DISDICE], sue))
DOCUMENTO = "\n".join(righe).replace("4 gennaio 2027", "12 marzo 2024")
for testo, va in (("Sabaudia, 4 gennaio 2027\nIl presidente\nOreste Marini", True), ("Oreste Marini\nSabaudia, 4 gennaio 2027", True), ("Sabaudia, 4 gennaio 2027\nLa segretaria\nAda Ferri", False), ("Articolo 9. La disdetta.\nSabaudia, 4 gennaio 2027", False)):
    a = {"azione": "scrivi", **FILE, "in_fondo": True, "testo": testo}
    ver(bool(data_in_fondo.solo_una_data(a, REG) and data_in_fondo.la_vecchia(a, DOCUMENTO, REG)) is va, f"«{testo[:60]}»: " + ("è la firma che c'è già" if va else "è un'altra cosa, si aggiunge"))
fine()
