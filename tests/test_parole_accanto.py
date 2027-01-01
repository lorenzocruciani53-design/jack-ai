"""«da 50,00 €», «12,00 € al kg», «3 pezzi»: un numero nuovo sopra a uno che ha le sue parole le tiene, e «+5%» parte da lui.

Il listino del calzolaio (1/1/2027): «da 50,00 €» aumentato del 5 per cento era diventato 52,5, senza «da» e senza euro, e nessuno lo diceva."""
import io
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent)]
import openpyxl  # noqa: E402
from app import foglio, nel_foglio  # noqa: E402

FATTE = PASSATE = 0


def ver(ok, nome, extra=""):
    global FATTE, PASSATE
    FATTE += 1
    PASSATE += bool(ok)
    print(("OK   " if ok else "FAIL ") + nome + ("" if ok else f" -> {extra}"))


def scrive(vecchi, nuovo, che="scrivi"):
    """(che cosa c'e' in B2 dopo, il racconto)."""
    w = openpyxl.Workbook()
    w.active.append(["Lavoro", "Prezzo"])
    for i, v in enumerate(vecchi):
        w.active.append([f"Lavoro {'abcdefgh'[i]}", v])
    b = io.BytesIO()
    w.save(b)
    a = {"che": "scrivi", "quale": "Lavoro a", "colonna": "Prezzo", "valore": nuovo} if che == "scrivi" else {"che": "compila", "righe": [{"Lavoro": "Lavoro a", "Prezzo": nuovo}]}
    try:
        dopo, r = foglio.fai(b.getvalue(), "x.xlsx", a)
    except foglio.Errore as exc:
        return f"ERRORE: {exc}", ""
    return openpyxl.load_workbook(io.BytesIO(dopo)).active["B2"].value, nel_foglio.racconto(che, r, "«x.xlsx»")


MISTA = ["da 50,00 €", 12.5, 8.0, 20.0]
for che in ("scrivi", "compila"):
    for vecchi, nuovo, atteso in [
        (MISTA, 52.5, "da 52,50 €"), (MISTA, "52", "da 52,00 €"), (MISTA, "52,50 €", "da 52,50 €"), (MISTA, 1350, "da 1.350,00 €"),
        (["12,00 € al kg", "8,00 € al kg"], 13, "13,00 € al kg"), (["circa 50", 12, 8], 52, "circa 52"), (["circa 50", 12, 8], "52 €", "circa 52 €"), (["3 pezzi", "5 pezzi"], 4, "4 pezzi"),
        (["50 €/h", 20], 52.5, "52,50 €/h"), (["12,50 €", "da 8 €"], 13, "13,00 €"), (["~ 30 €", 12], 35, "~ 35 €"), (["15 € l'uno", 3], 16, "16 € l'uno"), (["100,00 € + iva", 3], 110, "110,00 € + iva"),
        (["da 50,00 €", "non si fa"], "da 60 €", "da 60 €"), (MISTA, "non si fa", "non si fa"), (MISTA, "fino a 60 €", "fino a 60 €"),   # dice gia' tutto lui
        (["in attesa di 50 €", "pagato"], "52,50 €", "52,50 €"), (["00123", "00456"], "124", "124"), (["3 pezzi", "5 pezzi"], "52,50 €", "52,50 €"), (["50 $", "60 $"], "52,50 €", "52,50 €"),
            (["pagato 12/10", "no"], 5, "5"), (["50,00 €", 3], "", None)]:
        if nuovo == "" and che == "compila":
            continue
        com_e, _r = scrive(vecchi, nuovo, che)
        ver(com_e == atteso, f"{che}: «{vecchi[0]}» con {nuovo!r} e' {atteso!r}", repr(com_e))
for vecchi, nuovo, atteso in [(MISTA, "+5%", "da 52,50 €"), (MISTA, "-2 €", "da 48,00 €"), (MISTA, "x2", "da 100,00 €"), (["12,50 €", "8,00 €"], "+5%", "13,13 €"), (["12,00 € al kg", "8,00 € al kg"], "-10%", "10,80 € al kg"), (["1.200,00 €", "900,00 €"], "+10%", "1.320,00 €")]:
    com_e, _r = scrive(vecchi, nuovo)
    ver(com_e == atteso, f"«{vecchi[0]}» con «{nuovo}» e' «{atteso}»", repr(com_e))
com_e, _r = scrive(MISTA, "+5%", "compila")
ver(com_e.startswith("ERRORE") and "scrivi" in com_e, "con «compila» un «+5%» non diventa un 5: lo dice", com_e)
com_e, detto = scrive(MISTA, 52)
ver("«da»" in detto and "svuota la casella" in detto, "lo racconta: il «da» c'e' ancora, e come si toglie", detto)
ver("svuota" not in scrive([50, 12.5], 52)[1] and "svuota" not in scrive(["12,50 €", "8,00 €"], 13)[1], "dove non c'era niente accanto non dice niente")
# «238,50» scritto come testo, e la somma lo salta: scrivergli proprio 238,50 lo fa diventare un numero (prima: «c'e' gia' scritto»)
for vecchi, nuovo, atteso in [(["238,50", 20], 238.5, 238.5), (["238,50", 20], "238,50", 238.5), (["€ 48", 20], 48, 48), (["1.250,00 €", 20], "1250", 1250), (["48 euro", 20], 48, 48),
                              (["12,50 €", "8,00 €"], 13, "13,00 €")]:
    com_e, _r = scrive(vecchi, nuovo)
    ver(com_e == atteso and type(com_e) in (type(atteso), int, float), f"«{vecchi[0]}» con {nuovo!r} diventa {atteso!r}", repr(com_e))
for vecchi, nuovo in ((["da 50,00 €", 20], 50), (["3 pezzi", 5], 3), (["12,00 € al kg", 8], 12)):
    ver("c'e' gia' scritto" in scrive(vecchi, nuovo)[0], f"«{vecchi[0]}» con {nuovo}: ha le sue parole, resta com'e'", scrive(vecchi, nuovo)[0])
w = openpyxl.Workbook()
for r in (["Lavoro", "Prezzo"], ["Lavoro a", "238,50"], ["Lavoro b", 20]):
    w.active.append(r)
w.active["B2"].number_format = "@"
b = io.BytesIO()
w.save(b)
c = openpyxl.load_workbook(io.BytesIO(foglio.fai(b.getvalue(), "x.xlsx", {"che": "scrivi", "casella": "B2", "valore": 238.5})[0])).active["B2"]
ver(c.value == 238.5 and c.number_format != "@", "anche in una casella in formato «Testo»", (c.value, c.number_format))
ver(foglio._con_le_sue("da " + "9" * 200_000, 5) is None and foglio._con_le_sue(None, 5) is None and foglio._con_le_sue("da 50 €", None) is None and foglio._con_le_sue("da 50 €", True) is None, "testi enormi e valori strani non la fermano")
print(f"{PASSATE}/{FATTE} prove passate")
sys.exit(PASSATE != FATTE)
