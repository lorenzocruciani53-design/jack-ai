"""Quale foto è di quale posto (app/foto_sul_posto.py, file_pc.punto), 2/1/2027. Un paese e dei murales inventati."""
import json
import math
import time

from casa_finta import CASA, DOC, F, fine, jack, pulita, ver

from app import foto_sul_posto as S

CHIEDE = ("Faccio la guida e sto preparando il giro dei murales del paese. Le foto le ho fatte col telefono, sono nelle Immagini, cartella murales, e dentro ogni foto c'è scritto il punto dove l'ho scattata. In elenco murales, un Excel nei Documenti, c'è dove sta ogni murale. "
          "Mi rinomini le foto col numero e il titolo del murale, tipo «03 La lavandaia»? Se di uno ce ne sono due, in fondo mettici 1 e 2. E nell'elenco, nella colonna Foto, scrivi quante ce ne sono. Quelle che non sono di nessun murale lasciale come sono, e dimmi quali sono e che cosa mi manca ancora da fotografare.")
for t, atteso in ((CHIEDE, True), ("Dove ho scattato le foto delle vacanze?", True), ("dividimi le foto in base al luogo", True), ("le foto hanno le coordinate gps dentro, mettimele in un excel", True), ("Le foto in che posto sono state fatte?", True),
                  ("Mi rinomini le foto per data?", False), ("Mettimi la foto al posto di quella vecchia", False), ("Dove sta il file delle bollette?", False), ("", False), (None, False)):
    ver(S.vuole(t) is atteso, f"vuole: {str(t)[:50]}")

BASE = (44.3921, 10.3114)
POSTI = {1: ("Il volo delle rondini", 0, 0), 2: ("Mani nella terra", 210, 45), 3: ("La lavandaia", 330, -140), 4: ("Chi va là?", 120, -310), 5: ("Il pane di Ines", 128, -350), 6: ("Il treno che non passa", -610, -380)}
FOTO = {"IMG_1.jpg": (3, 9, -6), "IMG_2.jpg": (1, -5, 11), "IMG_3.jpg": (1, -12, 4), "IMG_4.jpg": (4, 2, 9), "IMG_5.jpg": (5, -3, 13), "IMG_6.jpg": (0, 5200, -3100), "IMG_7.jpg": None, "IMG_8.jpg": (2, -10, 3), "IMG_9.jpg": (0, 124, -331)}


def punto(nord, est):
    return BASE[0] + nord / 111195, BASE[1] + est / (111195 * math.cos(math.radians(BASE[0])))


def dove(x):
    q, n, e = x
    return punto(*((POSTI[q][1] + n, POSTI[q][2] + e) if q else (n, e)))


elenco = "Immagini/murales (C:\\x\\murales): 0 cartelle, 9 file.\n" + "\n".join(f"- {n} — 1,2 MB, 28/12/2026 11:07, " + ("scattata nel punto %.6f, %.6f" % dove(x) if x else "senza il punto dello scatto") for n, x in FOTO.items())
foglio = "[Foglio: Murales]\nNumero | Titolo | Dove | Latitudine | Longitudine | Foto\n" + "\n".join(f"{n} | {t} | via Roma {n} | {punto(a, b)[0]:.6f} | {punto(a, b)[1]:.6f} | (vuota)" for n, (t, a, b) in POSTI.items())
s = {}
ver(S.visto(s, elenco) and len(s["foto_coi_punti"]["Immagini/murales"]) == 9 and S.nota(s, CHIEDE) == ("", []), "le foto coi punti, e il foglio non c'è ancora", s)
ver(S.tabelle(s, {"Documenti/elenco murales.xlsx": foglio}) and s["posti_del_foglio"]["quali"] == (3, 4), "il foglio con le coordinate", s.get("posti_del_foglio"))
n, pronte = S.nota(s, CHIEDE)
ver("- 3 La lavandaia via Roma 3: IMG_1.jpg (11 m)" in n and "- 1 Il volo delle rondini via Roma 1: IMG_2.jpg (12 m), IMG_3.jpg (13 m)" in n, "ognuna al suo posto", n)
ver("IMG_6.jpg: il posto piu' vicino" in n and " km" in n and "IMG_7.jpg: dentro non ha il punto" in n and "IMG_9.jpg: sta fra" in n, "quelle che restano fuori, e perché", n)
ver("Senza nessuna foto, da dire nella risposta: 6 Il treno che non passa via Roma 6." in n, "a chi manca", n)
r = pronte[0][1]
ver(dict(zip(r["file"], r["nomi"])) == {"IMG_1.jpg": "03 La lavandaia.jpg", "IMG_2.jpg": "01 Il volo delle rondini 1.jpg", "IMG_3.jpg": "01 Il volo delle rondini 2.jpg", "IMG_4.jpg": "04 Chi va là.jpg", "IMG_5.jpg": "05 Il pane di Ines.jpg", "IMG_8.jpg": "02 Mani nella terra.jpg"}, "i nomi come nell'esempio", r)
ver([x["Foto"] for x in pronte[1][1]["righe"]] == [2, 1, 1, 1, 1, 0] and pronte[1][1]["righe"][2]["Titolo"] == "La lavandaia", "quante foto per ognuno", pronte[1])
ver(S.nota(s, CHIEDE) == ("", []), "una volta sola")
m = S.manca(s, "Fatto: ho rinominato le foto.")
ver("IMG_6.jpg, IMG_7.jpg, IMG_9.jpg" in m and "Il treno che non passa" in m and S.manca(s, "Fatto") == "", "la risposta che non dice che cosa resta", m)
s.pop("foto_ridette")
ver(S.manca(s, "Sono rimaste IMG_6, IMG_7 e IMG_9; manca Il treno che non passa.") == "", "l'ha detto")

s = {}
S.visto(s, elenco)
S.tabelle(s, {"a.xlsx": "[Foglio: A]\nPosto | Coordinate\n" + "\n".join(f"{t} | {punto(a, b)[0]:.6f}, {punto(a, b)[1]:.6f}" for _n, (t, a, b) in POSTI.items())})
n, pronte = S.nota(s, "Mi dici le foto dove sono state scattate? I posti sono nel foglio.")
ver("- La lavandaia: IMG_1.jpg" in n and not pronte, "una colonna sola, e nessun nome chiesto", (n, pronte))
ver(not S.tabelle({}, {"a.xlsx": "[Foglio: A]\nNome | Prezzo\nPane | 2\nLatte | 3"}) and not S.visto({}, "Immagini (C:\\x): 0 cartelle, 1 file.\n- a.jpg — 1 KB, 01/01/2027 10:00"), "fogli e foto senza coordinate")

# ---- col PC vero (finto): foto col punto dentro, e un'AI che si dimentica di rinominarle
from PIL import Image  # noqa: E402
from PIL.TiffImagePlugin import IFDRational  # noqa: E402
import openpyxl  # noqa: E402


def gradi(x):
    x = round(abs(x) * 360000)
    return tuple(IFDRational(a, b) for a, b in ((x // 360000, 1), (x % 360000 // 6000, 1), (x % 6000, 100)))


def prepara():
    pulita()
    li = CASA / "Immagini" / "murales"
    li.mkdir(parents=True, exist_ok=True)
    for k, (n, x) in enumerate(FOTO.items()):
        e = Image.Exif()
        e[0x0132] = f"2026:12:28 1{k}:00:00"
        if x:
            a, b = dove(x)
            e[0x8825] = {1: "N", 2: gradi(a), 3: "E", 4: gradi(b)}
        Image.new("RGB", (60, 40), (20 * k, 90, 120)).save(li / n, "JPEG", exif=e.tobytes())
    w = openpyxl.Workbook()
    f = w.active
    f.title = "Murales"
    f.append(["Numero", "Titolo", "Dove", "Latitudine", "Longitudine", "Foto"])
    for n, (t, a, b) in POSTI.items():
        f.append([n, t, f"via Roma {n}", *(round(v, 6) for v in punto(a, b))])
    w.save(DOC / "elenco murales.xlsx")
    return li


F._VERE["immagini"] = CASA / "Immagini"
li = prepara()
ver(abs(F.punto(li / "IMG_1.jpg")[0] - dove(FOTO["IMG_1.jpg"])[0]) < 1e-5 and F.punto(li / "IMG_7.jpg") is None and F.punto(DOC / "elenco murales.xlsx") is None, "il punto dentro alla foto", F.punto(li / "IMG_1.jpg"))
t = F.elenca({"cartella": str(li), "punti": True})["testo"]
ver("scattata nel punto 44.39" in t and "IMG_7.jpg" in t and "senza il punto dello scatto" in t, "l'elenco col punto", t)
ver("scattata" not in F.elenca({"cartella": str(li)})["testo"], "senza chiederlo non si dice")
r, volte = jack(CHIEDE, [("pc_file_leggi", {"azione": "elenca", "cartella": "Immagini/murales"})], [("pc_file_leggi", {"azione": "leggi", "file": "Documenti/elenco murales.xlsx"})], "Ho finito.", "Ho finito, restano IMG_6, IMG_7 e IMG_9, e manca Il treno che non passa.")
nomi = sorted(p.name for p in li.iterdir())
ver(nomi == sorted(["03 La lavandaia.jpg", "01 Il volo delle rondini 1.jpg", "01 Il volo delle rondini 2.jpg", "04 Chi va là.jpg", "05 Il pane di Ines.jpg", "02 Mani nella terra.jpg", "IMG_6.jpg", "IMG_7.jpg", "IMG_9.jpg"]), "l'AI non le aveva rinominate: le mette l'app", (nomi, str(volte)[-1500:]))
f = openpyxl.load_workbook(DOC / "elenco murales.xlsx").active
ver([f.cell(i, 6).value for i in range(2, 8)] == [2, 1, 1, 1, 1, 0], "e quante sono, nell'elenco", [f.cell(i, 6).value for i in range(2, 8)])
ver("IMG_7" in r["reply"] and "treno" in r["reply"], "la risposta", r["reply"])

t0 = time.time()
for p in ("- a.jpg — ", "scattata nel punto ", "foto dove ", "1.1 ", " ", "a | ", "«", "tipo «a"):
    S.vuole(p * 50_000), S.visto({}, "x (y)\n" + p * 50_000), S._esempio(p * 50_000, ["a"], [["1", "abc"]], ())
    S.tabelle({}, {"a": "[Foglio: A]\nlat | lon\n" + p * 50_000})
ver(time.time() - t0 < 8, "testi enormi", time.time() - t0)
json.dumps(s, default=str)

# ---- chi ha riletto, 2/1/2027: «dimmi quante» non e' «scrivilo», una foto sola, piu' di 120 foto
for q in ("Dove hai messo le foto che ho fatto ieri?", "Mi trovi dove sono le foto fatte a Natale?", "Metti le foto fatte al mare al posto di quelle vecchie", "Fatto il backup, dove sono le foto?"):
    ver(not S.vuole(q), f"non e' il posto dello scatto: {q}")
for q in ("Dove sono state scattate queste foto?", "Queste foto dove le ho fatte?", "In che posto ho fatto le foto?", "Dividi le foto per il posto dove sono state fatte"):
    ver(S.vuole(q), f"e' il posto dello scatto: {q}")


def _con(chiesto, tabella=foglio, lista=elenco):
    s_ = {}
    S.visto(s_, lista)
    S.tabelle(s_, {"Documenti/elenco murales.xlsx": tabella})
    return s_, *S.nota(s_, chiesto)


QUANTE = "Le foto dei murales sono nelle Immagini, e dentro c'è il punto dove le ho scattate. In elenco murales c'è dove sta ogni murale. Mi dici quante foto ho fatto per ognuno?"
s_, n_, p_ = _con(QUANTE)
ver(n_ and not p_, "«mi dici quante?»: niente nel foglio", p_)
s_, n_, p_ = _con(CHIEDE, foglio.replace("(vuota)", "da rifare"))
ver(len(p_) == 1 and p_[0][0] == "pc_file_cambia", "nella colonna Foto c'è scritto altro: non ci si scrive sopra", p_)
s_, n_, p_ = _con(CHIEDE, foglio.replace("(vuota)", "4"))
ver(len(p_) == 2, "un conto vecchio si aggiorna", p_)
s_, n_, p_ = _con("Nelle Immagini c'è IMG_3.jpg: in che punto l'ho scattata questa foto, davanti a quale murale?")
ver("IL POSTO DI «IMG_3.jpg»" in n_ and "Il volo delle rondini" in n_ and "IMG_6" not in n_ and not p_ and S.manca(s_, "È davanti al Volo delle rondini.") == "", "una foto sola: si parla di quella", n_)
ver(_con(CHIEDE, lista=elenco + "\n… altri 7: restringi con «cerca».")[1:] == ("", []) and _con(CHIEDE, lista=elenco.replace("senza il punto dello scatto", "punto non ancora letto"))[1:] == ("", []), "un elenco a metà non si conta")
pulita()
tante = CASA / "Pictures" / "tante"
tante.mkdir(parents=True, exist_ok=True)
for k in range(F.MOSTRATI + 9):
    Image.new("RGB", (8, 8), (k, 90, 120)).save(tante / f"A_{k:04d}.jpg")
ver(F.elenca({"cartella": str(tante), "punti": True})["testo"].count("senza il punto dello scatto") == F.MOSTRATI + 9 and "restringi con" in F.elenca({"cartella": str(tante)})["testo"], "coi punti si elencano tutte", F.elenca({"cartella": str(tante), "punti": True})["testo"][-300:])

# ---- dette in un altro modo (2/1/2027)
for q_, si_ in (('abbina le foto ai punti del percorso', 1), ('quale foto è stata scattata in quale tappa?', 1), ('assegna ogni foto alla fontana più vicina', 1), ('rinomina le foto con il nome della tappa dove sono state fatte', 1), ('fammi una foto', 0), ('metti le foto in ordine di data', 0), ('trova un posto per fare foto', 0), ('cancella le foto doppie', 0)):
    ver(bool(S.vuole(q_)) is bool(si_), f"{'parte' if si_ else 'non e per lui'}: {q_}")
fine()
