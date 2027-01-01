"""Numeri di pagina, scritte, password, due pagine per foglio, Word, luce, misure, GIF, fototessere sui file mandati in chat (app/ritocchi_file.py, 1/1/2027). Senza AI e senza rete: i file si fanno qui e i risultati si riaprono."""
import io
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image  # noqa: E402
from pypdf import PdfReader, PdfWriter  # noqa: E402
from pypdf.generic import DictionaryObject, NameObject, StreamObject  # noqa: E402

from app import file_allegati as F, ritocchi_file as R  # noqa: E402

male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:300])


def un_pdf(pagine, giro=0, lati=(595, 842)) -> bytes:
    """Un PDF vero: una stringa per pagina, "" = pagina vuota."""
    w = PdfWriter()
    for t in pagine:
        p = w.add_blank_page(*lati)
        if t:
            p[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): DictionaryObject({
                NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"), NameObject("/BaseFont"): NameObject("/Helvetica")})})})
            s = StreamObject()
            s.set_data(f"BT /F1 12 Tf 60 700 Td ({t}) Tj ET".encode("cp1252"))
            p[NameObject("/Contents")] = w._add_object(s)
        if giro:
            p.rotate(giro)
    b = io.BytesIO()
    w.write(b)
    return b.getvalue()


def una_foto(l=800, h=600, modo="RGB", fine="JPEG", **k) -> bytes:
    im = Image.linear_gradient("L").resize((l, h)).convert(modo)
    im.paste((200, 30, 30) if modo == "RGB" else (200, 30, 30, 255), (0, 0, l // 4, h // 4))   # l'angolo rosso dice da che parte e' girata
    b = io.BytesIO()
    im.save(b, fine, **k)
    return b.getvalue()


def fa(file, **a):
    return F.lavora(file, a)


def pdf(dati):
    return PdfReader(io.BytesIO(dati))


def parole(dati):
    return [" ".join((p.extract_text() or "").split()) for p in pdf(dati).pages]


P = [("contratto.pdf", "application/pdf", un_pdf(["Alfa", "Beta", "Gamma", "Delta", "Omega"]))]

n, d = fa(P, azione="numera")
chk("numeri di pagina", [t.split()[-1] for t in parole(n[0][2])] == ["1", "2", "3", "4", "5"] and "Alfa" in parole(n[0][2])[0], parole(n[0][2]))
chk("numeri col totale", parole(fa(P, azione="numera", totale=True)[0][0][2])[1].endswith("2 di 5"))
chk("numeri su pagine girate", [t.split()[-1] for t in parole(fa([("g.pdf", "application/pdf", un_pdf(["Uno", "Due"], 90))], azione="numera")[0][0][2])] == ["1", "2"])
n, d = fa(P, azione="scritta", testo="BOZZA (è mia)")
chk("scritta di traverso", all("BOZZA" in t.replace(" ", "") for t in parole(n[0][2])) and "traverso" in d, (parole(n[0][2]), d))
chk("scritta in alto", "Riservato" in parole(fa(P, azione="scritta", testo="Riservato", dove="alto")[0][0][2])[4])
n, d = fa(P, azione="password", password="Girasole7")
r = pdf(n[0][2])
chk("password messa", r.is_encrypted and not r.decrypt("") and bool(r.decrypt("Girasole7")) and len(r.pages) == 5 and "Girasole7" not in d, d)
chiuso = [("chiuso.pdf", "application/pdf", n[0][2])]
chk("password tolta", parole(fa(chiuso, azione="senza_password", password="Girasole7")[0][0][2])[0] == "Alfa" and not pdf(fa(chiuso, azione="senza_password", password="Girasole7")[0][0][2]).is_encrypted)
for nome, file, a, atteso in (("password sbagliata", chiuso, {"azione": "senza_password", "password": "no"}, "giusta"), ("password che manca", P, {"azione": "password"}, "Quale password"),
                              ("senza password gia'", P, {"azione": "senza_password"}, "nessuna password"), ("pagina che non c'e'", P, {"azione": "sposta", "pagine": "9"}, "non c'è"),
                              ("nessuna pagina vuota", P, {"azione": "senza_bianche"}, "non ho trovato"), ("parti troppe", P, {"azione": "a_meta", "quanti": 7}, "non si divide"),
                              ("scansione", [("s.pdf", "application/pdf", un_pdf(["", ""]))], {"azione": "testo"}, "scansione"), ("niente immagini", P, {"azione": "immagini"}, "non ci sono immagini"),
                              ("foto al posto del PDF", [("a.jpg", "image/jpeg", una_foto())], {"azione": "numera"}, "non è un PDF"), ("PDF al posto della foto", P, {"azione": "seppia"}, "non è una foto")):
    try:
        fa(file, **a)
        chk(f"si rifiuta: {nome}", False)
    except F.Errore as exc:
        chk(f"si rifiuta: {nome}", atteso in str(exc), exc)
chk("al contrario", parole(fa(P, azione="inverti")[0][0][2]) == ["Omega", "Delta", "Gamma", "Beta", "Alfa"])
chk("la 3 all'inizio", parole(fa(P, azione="sposta", pagine="3", dove="inizio")[0][0][2]) == ["Gamma", "Alfa", "Beta", "Delta", "Omega"])
chk("l'ultima al posto 2", parole(fa(P, azione="sposta", pagine="ultima", dove="2")[0][0][2]) == ["Alfa", "Omega", "Beta", "Gamma", "Delta"])
chk("la 1 in fondo", parole(fa(P, azione="sposta", pagine="1", dove="fine")[0][0][2])[-1] == "Alfa")
chk("pagina doppia", parole(fa(P, azione="doppia", pagine="2")[0][0][2]) == ["Alfa", "Beta", "Beta", "Gamma", "Delta", "Omega"])
n, d = fa(P, azione="a_meta")
chk("a meta'", [parole(x[2]) for x in n] == [["Alfa", "Beta", "Gamma"], ["Delta", "Omega"]] and "pagine 4-5" in d, d)
n, d = fa(P, azione="due_per_foglio")
chk("due per foglio", ["Alfa" in (t := parole(n[0][2]))[0] and "Beta" in t[0], len(t), round(float(pdf(n[0][2]).pages[0].mediabox.width))] == [True, 3, 842], parole(n[0][2]))
misti = [("m.pdf", "application/pdf", un_pdf(["Alfa", "", "Beta", ""]))]
n, d = fa(misti, azione="senza_bianche")
chk("pagine bianche via", parole(n[0][2]) == ["Alfa", "Beta"] and "2, 4" in d, d)
n, d = fa(P, azione="testo", formato="word")
import docx  # noqa: E402
chk("in Word", "Gamma" in "\n".join(p.text for p in docx.Document(io.BytesIO(n[0][2])).paragraphs) and n[0][0] == "contratto.docx")
chk("testo", "Omega" in fa(P, azione="testo")[0][0][2].decode("utf-8-sig"))
chk("i paragrafi si riuniscono", R._a_paragrafi("Il presente contratto regola il rapporto tra\nle parti e dura dodici mesi dalla firma del\ndocumento.\nArticolo 2\n- primo punto") == [
    "Il presente contratto regola il rapporto tra le parti e dura dodici mesi dalla firma del documento.", "Articolo 2", "- primo punto"], R._a_paragrafi("Il presente contratto regola il rapporto tra\nle parti e dura dodici mesi dalla firma del\ndocumento.\nArticolo 2\n- primo punto"))
n, d = fa([("f.jpg", "image/jpeg", una_foto()), ("g.jpg", "image/jpeg", una_foto(500, 900))], azione="unisci")
n, d = fa([("foto.pdf", "application/pdf", n[0][2])], azione="immagini")
chk("le immagini di un PDF", len(n) == 2 and all(Image.open(io.BytesIO(x[2])).size for x in n), d)
n, d = fa(P, azione="com_e")
chk("quante pagine", not n and "5 pagine" in d and "A4" in d, d)


def aperta(x):
    return Image.open(io.BytesIO(x[2]))


J = [("mare.jpg", "image/jpeg", una_foto())]
T = [("logo.png", "image/png", una_foto(400, 400, "RGBA", "PNG"))]
rosso = lambda im, x, y: (p := im.convert("RGB").getpixel((x, y)))[0] > 150 and p[1] < 90  # noqa: E731
im = aperta(fa(J, azione="specchia")[0][0])
chk("specchiata", rosso(im, 780, 20) and not rosso(im, 20, 20) and im.size == (800, 600))
media = lambda im: sum(im.convert("L").resize((1, 1), Image.Resampling.BOX).get_flattened_data())  # noqa: E731
prima = media(Image.open(io.BytesIO(J[0][2])))
luci = {c: media(aperta(fa(J, azione="luce", come=c)[0][0])) for c in ("chiara", "scura")}
chk("chiara e scura", luci["chiara"] > prima + 8 > prima > luci["scura"] + 8, (prima, luci))
chk("poco e molto", media(aperta(fa(J, azione="luce", come="chiara", quanto="poco")[0][0])) < luci["chiara"] < media(aperta(fa(J, azione="luce", come="chiara", quanto="molto")[0][0])))
chk("la luce lascia il trasparente", aperta(fa(T, azione="luce", come="nitida")[0][0]).mode == "RGBA")
chk("seppia", (c := aperta(fa(J, azione="seppia")[0][0]).convert("RGB").getpixel((600, 300)))[0] > c[2])
for a, attesa in (({"largo": 400}, (400, 300)), ({"alto": 300}, (400, 300)), ({"largo": 400, "alto": 400}, (400, 300)), ({"per_cento": 50}, (400, 300)), ({"per_cento": 200}, (1600, 1200))):
    chk(f"misura {a}", aperta(fa(J, azione="misura", **a)[0][0]).size == attesa)
chk("ingrandita lo dice", "non compaiono" in fa(J, azione="misura", per_cento=200)[1] and "non compaiono" not in fa(J, azione="misura", largo=400)[1])
im = aperta(fa(J, azione="bordo", colore="bianco")[0][0])
chk("bordo", im.size == (856, 656) and min(im.getpixel((3, 3))) > 240 and rosso(im, 60, 60), im.size)
im = aperta(fa(J, azione="angoli")[0][0])
chk("angoli", im.mode == "RGBA" and im.getpixel((0, 0))[3] == 0 and im.getpixel((400, 300))[3] == 255)
im = aperta(fa(J, azione="angoli", tonda=True)[0][0])
chk("tonda", im.size == (600, 600) and im.getpixel((30, 30))[3] == 0)
im = aperta(fa(J, azione="scritta", testo="Saldi di gennaio fino al 31")[0][0])
chk("scritta sulla foto", max(im.convert("L").crop((0, 480, 800, 600)).get_flattened_data()) > 245 and min(im.convert("L").crop((200, 480, 600, 600)).get_flattened_data()) < 40)
n, d = fa([*J, ("due.jpg", "image/jpeg", una_foto(500, 900)), *T], azione="gif", secondi=2)
chk("GIF", aperta(n[0]).n_frames == 3 and aperta(n[0]).info.get("duration") == 2000 and n[0][1] == "image/gif", d)
im = aperta(fa([*J, ("due.jpg", "image/jpeg", una_foto(500, 900))], azione="affianca")[0][0])
chk("affiancate", im.width == 800 + 12 + round(500 * 600 / 900) and im.height == 600, im.size)
chk("una sotto l'altra", (im := aperta(fa([*J, *J], azione="affianca", sotto=True)[0][0])).height == 1212 and im.width == 800, im.size)
n, d = fa([("io.jpg", "image/jpeg", una_foto(900, 1200))], azione="fototessere", quanti=4)
im = aperta(n[0])
chk("fototessere", im.size == (1772, 1181) and round(im.info["dpi"][0]) == 300 and min(im.getpixel((886, 1100))) > 240, (im.size, im.info.get("dpi")))
ex = Image.Exif()
ex[271], ex[306] = "Telefono", "2027:01:01 09:00:00"
n, d = fa([("x.jpg", "image/jpeg", una_foto(exif=ex))], azione="senza_dati")
chk("senza dati nascosti", b"Telefono" not in n[0][2] and not dict(aperta(n[0]).getexif()) and b"Telefono" in una_foto(exif=ex))
chk("com'e' la foto", "800 × 600 pixel" in fa(J, azione="com_e")[1] and "JPG" in fa(J, azione="com_e")[1], fa(J, azione="com_e")[1])

# Quello che si capisce da solo, e quello che resta all'AI.
Un, Foto, Tre = ["a.pdf"], ["a.jpg"], ["a.jpg", "b.jpg", "c.jpg"]
for nomi, detto, atteso in (
        (Un, "mettici i numeri di pagina", {"azione": "numera"}), (Un, "numera le pagine per favore", {"azione": "numera"}), (Un, "ruota la pagina 3", {"azione": "gira", "pagine": "3", "gradi": 90, "verso": False}),
        (Un, "metti la pagina 3 all'inizio", {"azione": "sposta", "pagine": "3", "dove": "inizio"}), (Un, "sposta l'ultima pagina al posto 2", {"azione": "sposta", "pagine": "ultima", "dove": "2"}),
        (Un, "trasformalo in Word", {"azione": "testo", "formato": "word"}), (Un, "estrai il testo", {"azione": "testo"}), (Un, "elimina le pagine bianche", {"azione": "senza_bianche"}),
        (Un, "fanne 2 pagine per foglio", {"azione": "due_per_foglio"}), (Un, "dividilo in due", {"azione": "a_meta", "quanti": 2}), (Un, "Aggiungi la scritta «BOZZA»", {"azione": "scritta", "testo": "BOZZA"}),
        (Un, "metti la password Girasole7", {"azione": "password", "password": "Girasole7"}), (Un, "togli la password: Girasole7", {"azione": "senza_password", "password": "Girasole7"}),
        (Un, "aggiungi una password", {"azione": "password", "password": ""}), (Un, "quante pagine ha?", {"azione": "com_e"}), (Un, "togli la prima pagina", {"azione": "pagine", "pagine": "1", "togli": True}),
        (Foto, "specchiala", {"azione": "specchia"}), (Foto, "schiariscila un po'", {"azione": "luce", "come": "chiara"}), (Foto, "portala a 1080x1080", {"azione": "misura", "largo": 1080, "alto": 1080}),
        (Foto, "metti un bordo nero", {"azione": "bordo", "colore": "nero"}), (Foto, "8 fototessere su un foglio", {"azione": "fototessere", "quanti": 8}), (Foto, "togli i dati di posizione", {"azione": "senza_dati"}),
        (Foto, "ingrandiscila del doppio", {"azione": "misura", "per_cento": 200}), (Foto, "quanto è grande?", {"azione": "com_e"}), (Tre, "fanne una gif", {"azione": "gif"}),
        (Tre, "mettile una accanto all'altra", {"azione": "affianca"}), (Tre, "fanne un pdf", {"azione": "unisci"})):
    chk(f"capito: {detto}", F.chiesto(detto, nomi) == atteso, F.chiesto(detto, nomi))
for nomi, detto in ((Un, "riassumi il contratto"), (Un, "come si mette una password a un pdf?"), (Un, "trasformalo in word e traducilo in inglese"), (Un, "estrai il testo della prima clausola"), (Un, "quante pagine parlano del recesso?"),
                    (Un, "qual è la password del wifi scritta qui?"), (Un, "correggi la scritta in alto"), (Un, "dividi la spesa in due"), (Un, "ogni mese mi prelevano 9,99 con la dicitura apple com bill"), (Foto, "che cosa c'è in questa foto?"), (Foto, "toglile lo sfondo"),
                    (Foto, "fammi più bella"), (Foto, "cosa dice la scritta?"), (Foto, "togli la scritta"), (Foto, "cambia il colore della maglia in rosso"), (Foto, "traduci la scritta"), (Foto, "il bordo bianco è rovinato?"),
                    (Foto, "mettimi un cappello e schiariscila"), (Foto, "aggiungi un gatto accanto al bordo"), (Tre, "quale è più nitida?"), (Tre, "fai una gif di un gatto che balla")):
    chk(f"all'AI: {detto}", F.chiesto(detto, nomi) is None, F.chiesto(detto, nomi))

import time  # noqa: E402
t0 = time.perf_counter()
for brutto in ("metti " * 30, "scritta " * 24, "password " * 20, "a" * 200, "1" * 130, "x 1 " * 32, "sposta la pagina " * 8):
    F.chiesto(brutto, Un), F.chiesto(brutto, Foto), F.chiesto(brutto, Tre)
chk("testi strani: veloce", time.perf_counter() - t0 < .5, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
