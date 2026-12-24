"""Il pittore di Jack (app/pittore.py, app/colori.py): il piano del disegno, senza la mano (quella la prova test_disegno_mano.py).
- il disegno somiglia alla foto, e «basso» non e' piu' sgranato ne' coi colori sbagliati (23/12/2026: una macchina arancione);
- le linee continue coprono esattamente il piano, senza passare dove non devono;
- la tavolozza accanto al foglio: quattro fasce con mille colori in tutto (24/12/2026);
- la grana delle foto di sera non si insegue, i contorni e le foglie restano;
- i minuti promessi, con un PC svelto e con uno lento;
- i colori detti in italiano, misurati sui pixel."""
import random

from PIL import Image, ImageChops, ImageDraw

from paint_finto import bianca, cielo, colori, fine, foto_finta, im, pittore, scarto, ver

# --- il piano
piani = {li: pittore.piano(im, bianca, li) for li in ("basso", "medio", "alto")}
resi = {li: pittore.rendi(p) for li, p in piani.items()}
for li, p in piani.items():
    ver(pittore.diversi(resi[li], p["voluto"])[1] == 0, f"{li}: le linee fanno esattamente il piano",
        pittore.diversi(resi[li], p["voluto"])[1])
scarti = {li: scarto(im, r) for li, r in resi.items()}
ver(scarti["alto"] <= scarti["medio"] + 0.05 <= scarti["basso"], "piu' qualita', piu' vicino alla foto", scarti)
ver(scarti["alto"] < 0.5, "«alto»: quasi la foto", scarti["alto"])
asfalto = {li: r.getpixel((5, 140)) for li, r in resi.items()}
ver(asfalto["medio"] == asfalto["alto"] == im.getpixel((5, 140)), "una tinta piatta resta esatta, non quella accanto (prima con 250 colori si')", asfalto)
ver(scarto(im, resi["basso"], 1) < 3, "«basso»: nitido, non sgranato", scarto(im, resi["basso"], 1))
quadretti = im.resize((im.width // 5, im.height // 5), Image.BOX).resize(im.size, Image.NEAREST)  # com'era «basso» prima
ver(scarto(im, resi["basso"]) < scarto(im, quadretti) / 1.5, "«basso» molto meglio dei quadretti di prima",
    (scarto(im, resi["basso"]), scarto(im, quadretti)))
ver([len(p["strati"]) for p in piani.values()] == sorted(len(p["strati"]) for p in piani.values()), "piu' qualita', piu' colori")
ver(all(0 <= x < im.width and 0 <= y < im.height for p in piani.values() for s in p["strati"] for li in s["linee"]
        for x, y in li), "le linee stanno dentro la tela")
ver(pittore.durata(piani["basso"]) < pittore.durata(piani["alto"]), "e piu' tempo", [pittore.durata(p) for p in piani.values()])
fretta = pittore.piano(im, bianca, "alto", velocita=60)
ver(pittore.durata(fretta, cambio=pittore.CAMBIO) < pittore.durata(piani["alto"]) and pittore.diversi(pittore.rendi(fretta), fretta["voluto"])[1] == 0,
    "su un PC lentissimo: meno tratti, per finire comunque", (pittore.durata(fretta, cambio=pittore.CAMBIO), pittore.durata(piani["alto"])))
# Foto con la grana: se i minuti non bastano si toglie solo quel che serve (prima si dimezzava, e «identica» finiva in 7 minuti).
caso, larga = random.Random(7), im.resize((480, 300), Image.LANCZOS)
grana = ImageChops.add(larga, Image.merge("RGB", [Image.frombytes("L", larga.size, bytes(caso.randrange(118, 139) for _ in range(480 * 300)))] * 3), 1, -128)
sotto, cambio, pittore.CAMBIO = pittore.rendi(pittore.abbozzo(grana, 8), Image.new("RGB", (480, 300), "white"), spessore=8), pittore.CAMBIO, 0.02
tinte = pittore.tavolozza(grana, 250)   # (CAMBIO quasi zero: come su un foglio grande, dove contano i tratti)
intero = pittore.durata(pittore._da_scelta(pittore.scegli(grana, sotto, tinte, pittore.LIVELLI["alto"].costo, sfuma=pittore.SFUMA,
                                                          mosso=pittore._mosso(grana)), tinte, sotto)) / 60
minuti = {k: pittore.durata(pittore.piano(grana, sotto, "alto", 13 * k / intero), 0, 13 * k / intero) / 60 for k in (1.2, 1.5)}
pittore.CAMBIO = cambio
ver(all(9.8 <= m <= 13.7 for m in minuti.values()), "foto con la grana: usa i minuti promessi, senza sforare", minuti)
for k, giusti in ((0.7, (0, 11)), (3.0, (7, 13.4)), (12.0, (7, 13.4))):   # un PC svelto, uno lento, uno lentissimo: i minuti promessi, mai oltre il massimo
    quanti = pittore.durata(pittore.piano(grana, sotto, "alto", k), 0, k) / 60
    ver(giusti[0] <= quanti <= giusti[1], f"PC {k} volte piu' lento: il disegno finisce nei minuti giusti", quanti)
lento = pittore.piano(im, bianca, "alto", velocita=4.0)
ver(len(lento["strati"]) * pittore.CAMBIO * 4 < 13 * 60 * 0.45, "su un PC lento cambiare colore non si mangia tutto il tempo", len(lento["strati"]))
bianco = Image.new("RGB", (80, 60), "white")
ver(pittore.piano(bianco, bianco, "alto")["strati"] == [], "un foglio bianco: niente da dipingere")
grigio = Image.new("RGB", (80, 60), (120, 120, 120))
ver(len(pittore.piano(grigio, Image.new("RGB", (80, 60), "white"), "alto")["strati"]) == 1, "una tinta sola: un colore solo")
ver(max(map(len, [li for s in piani["alto"]["strati"] for li in s["linee"]])) <= 610, "linee mai infinite (Ferma risponde subito)")

# --- l'arancione resta arancione, con qualunque qualita' (prima con pochi colori diventava rosso)
punto = (im.width // 2 - 50, im.height // 2 - 5)
for li, r in resi.items():
    ver(colori.nome(r.getpixel(punto)) == "arancione", f"{li}: la carrozzeria e' arancione", r.getpixel(punto))
schizzo = pittore.rendi(pittore.abbozzo(im, 8), bianca, spessore=8)
ver(colori.nome(schizzo.getpixel(punto)) == "arancione", "anche nell'abbozzo", schizzo.getpixel(punto))
ver(scarto(im, schizzo, 3) < 12, "l'abbozzo ha gia' tutto il quadro", scarto(im, schizzo, 3))

# --- da un foglio a meta': si riparte da li'
da_meta = pittore.piano(im, schizzo, "medio")
ver(pittore.diversi(pittore.rendi(da_meta, schizzo), da_meta["voluto"])[1] == 0, "sopra l'abbozzo: viene come nel piano")
rovinato = resi["alto"].copy()
ImageDraw.Draw(rovinato).line((10, 10, 200, 120), fill="black", width=3)
rit = pittore.ritocchi(piani["alto"], rovinato)
ver(rit["sbagliati"] > 300 and rit["punti"] < piani["alto"]["punti"] / 5, "uno sbaffo: si ritocca solo quello", rit["sbagliati"])
ver(pittore.diversi(pittore.rendi(rit, rovinato), piani["alto"]["voluto"])[1] < 30, "e sparisce",
    pittore.diversi(pittore.rendi(rit, rovinato), piani["alto"]["voluto"])[1])

# --- la tavolozza accanto al foglio: quattro fasce, ognuna coi suoi colori (24/12/2026: con 250 nei riflessi e nei cieli si vedevano i gradini)
for quale, foto in (("la macchina", im), ("un cielo sfumato", cielo)):
    tavole = pittore.tavole(foto)
    pronte = ["#%02X%02X%02X" % c for t in tavole for c in t]
    con, senza = pittore.piano(foto, bianca, "alto", pronte=tavole), pittore.piano(foto, bianca, "alto")
    ver(len(tavole) == pittore.FASCE and max(map(len, tavole)) <= 250 and {s["colore"] for s in con["strati"]} <= set(pronte),
        f"{quale}: si dipinge solo coi colori della tavolozza", [len(t) for t in tavole])
    ver(pittore.diversi(pittore.rendi(con), con["voluto"], None, 0)[1] == 0, f"{quale}: con quattro fasce le linee fanno esattamente il piano")
    ver(scarto(foto, con["voluto"], 1) <= scarto(foto, senza["voluto"], 1) + 0.02, f"{quale}: piu' vicino alla foto che con la finestra dei colori",
        (scarto(foto, con["voluto"], 1), scarto(foto, senza["voluto"], 1)))
    ver(all(pittore.dove(con, i, i).histogram()[255] for i in (1, len(con["strati"]) // 2, len(con["strati"]))) and
        ImageChops.difference(pittore.dove(con, 1, len(con["strati"])), pittore.diversi(con["voluto"], bianca, None, 0)[0]).histogram()[255] < 40,
        f"{quale}: di ogni colore si sa quali pixel sono i suoi")
ver(len(con["strati"]) > 400 > 250 >= len(senza["strati"]), "un cielo: molti piu' colori di prima", (len(con["strati"]), len(senza["strati"])))
meta_ = [s["fascia"] for s in con["strati"][:40]]
ver(len(set(meta_)) == pittore.FASCE, "i colori delle fasce si alternano: il quadro cresce tutto insieme", meta_)
poco = pittore.piano(cielo, bianca, "basso", pronte=tavole)
ver({s["colore"] for s in poco["strati"]} <= set(pronte) and len(poco["strati"]) <= pittore.LIVELLI["basso"].foglio, "anche «basso» usa quelli gia' pronti")
rovinato = con["voluto"].copy()
ImageDraw.Draw(rovinato).line((10, 10, 200, 120), fill="black", width=3)
rit = pittore.ritocchi(con, rovinato)
ver(rit["sbagliati"] > 300 and pittore.diversi(pittore.rendi(rit, rovinato), con["voluto"])[1] < 30 and {s["colore"] for s in rit["strati"]} <= set(pronte),
    "uno sbaffo a cavallo delle fasce sparisce, coi colori della tavolozza", rit["sbagliati"])
for rapporto, larga_, alta_, sotto_ in ((1.6, 1760, 754, False), (0.6, 1760, 754, False), (3.2, 1246, 498, True), (1.5, 700, 420, False)):
    w_, h_, giu = pittore.misure_foglio(rapporto, larga_, alta_, 1000, 900_000)
    tinte_ = [(i % 250, i // 250 * 60, 77) for i in range(1000)]
    foglio_, posti_ = pittore.foglio_pronto(w_, h_, tinte_, giu)
    ver(giu == sotto_ and foglio_.width <= larga_ and foglio_.height <= alta_ and abs(w_ / h_ - rapporto) < 0.01 and w_ * h_ <= 900_000 and
        len(posti_) == 1000 and all("#%02X%02X%02X" % foglio_.getpixel(p_) == c_ for c_, p_ in posti_.items()),
        f"foto {rapporto} in {larga_}x{alta_}: ci sta con la tavolozza, e ogni colore e' al suo posto", (w_, h_, giu, foglio_.size))
    ver(foglio_.crop((0, 0, w_, h_)).getcolors() == [(w_ * h_, (255, 255, 255))] and
        all(7 <= x < foglio_.width - 7 and 7 <= y < foglio_.height - 7 for x, y in posti_.values()), "il foglio e' bianco, e i colori stanno lontani dal bordo")

# --- la grana delle foto di sera: non si insegue, e i contorni restano (24/12/2026: una strada scura veniva a strisce)
dado = random.Random(5)
notte = cielo.point(lambda v: v // 3 + 10)
ImageDraw.Draw(notte).rectangle((60, 40, 150, 100), fill=(228, 84, 28))
ImageDraw.Draw(notte).line((20, 120, 200, 128), fill=(250, 240, 200))
sporca = notte.copy()
for y in range(notte.height):
    for x in range(notte.width):
        g_ = dado.gauss(0, 5)
        sporca.putpixel((x, y), tuple(min(255, max(0, round(v + g_))) for v in notte.getpixel((x, y))))
netta = pittore.senza_grana(sporca)
ver(scarto(netta, notte) < scarto(sporca, notte) / 2.5, "la grana sparisce", (scarto(netta, notte), scarto(sporca, notte)))
ver(all(netta.getpixel((x, 70))[0] > 190 for x in range(61, 150)) and all(netta.getpixel((x, 70))[0] < 90 for x in (*range(40, 59), *range(152, 170))),
    "e il contorno di una cosa resta netto", [netta.getpixel((x, 70))[0] for x in range(56, 66)])
ver(min(netta.getpixel((x, 120 + round((x - 20) * 8 / 180)))[1] for x in range(25, 195)) > 150, "una riga sottile resta")
for nome, foto in (("la macchina", im), ("il cielo", cielo)):
    ver(scarto(pittore.senza_grana(foto), foto) < 0.05, f"{nome}: una foto pulita resta com'e'", scarto(pittore.senza_grana(foto), foto))
foglie = Image.new("RGB", (240, 150), (40, 90, 30))
for _ in range(4000):
    x, y, v = dado.randrange(240), dado.randrange(150), dado.randrange(30, 170)
    ImageDraw.Draw(foglie).ellipse((x, y, x + dado.randrange(2, 7), y + dado.randrange(2, 5)), fill=(v // 2, v, v // 4))
ver(scarto(pittore.senza_grana(foglie), foglie) < 0.5, "le foglie non sono grana", scarto(pittore.senza_grana(foglie), foglie))
con_, senza_ = (pittore.piano(x, bianca, "alto", pronte=pittore.tavole(x)) for x in (sporca, netta))
ver(pittore.durata(senza_) < pittore.durata(con_) * 0.7 and scarto(senza_["voluto"], notte, 1) < scarto(con_["voluto"], notte, 1),
    "senza inseguirla il disegno somiglia di piu' e costa meno tempo",
    (pittore.durata(senza_), pittore.durata(con_), scarto(senza_["voluto"], notte, 1), scarto(con_["voluto"], notte, 1)))

# --- pezzi(): copre i pixel sbagliati e nessun altro
m = Image.new("L", (60, 40), 0)
ImageDraw.Draw(m).ellipse((10, 5, 45, 33), fill=255)
fatto = Image.new("L", m.size, 0)
for linea in pittore.pezzi(m):
    ImageDraw.Draw(fatto).line(linea, fill=255)
ver(ImageChops.difference(m, fatto).getbbox() is None, "ripasso: solo i pixel che mancano")

# --- i nomi dei colori
for rgb, giusto in (((228, 84, 28), "arancione"), ((235, 84, 31), "arancione"), ((205, 20, 20), "rosso"), ((178, 24, 30), "rosso"),
                    ((245, 245, 242), "bianco"), ((20, 20, 22), "nero"), ((95, 95, 98), "grigio"), ((130, 185, 235), "azzurro"),
                    ((25, 50, 160), "blu"), ((250, 210, 30), "giallo"), ((60, 140, 50), "verde"), ((110, 66, 35), "marrone")):
    ver(colori.nome(rgb) == giusto, f"{rgb} e' {giusto}", colori.nome(rgb))
visti = colori.principali(foto_finta())
ver(visti[0]["quota"] > 0.1 and colori.del_soggetto(visti) == "arancione", "il soggetto della foto e' arancione",
    (visti, colori.del_soggetto(visti)))
ver("arancione" in colori.a_parole(visti) and "rosso " not in colori.a_parole(visti).replace("rosso scuro", ""),
    "a parole: arancione, non rosso", colori.a_parole(visti))

fine()
