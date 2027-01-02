"""Le diapositive: le foto vere accanto al testo, e le regole («non piu' di 30 parole», «almeno tre foto») contate dal programma. 2/1/2027, nomi inventati."""
import io
import shutil
import time

from casa_finta import CASA, DOC, SC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import docx
from PIL import Image
from pptx import Presentation

from app import diapositive_contate as D, documenti, file_pc, presentazioni as PR

REGOLE = ("Scuola media di Borgo Nuovo - Storia\nLe diapositive per presentare la tesina\n1. Al massimo sei diapositive, comprese la prima e l'ultima.\n2. Nella prima: il titolo, il vostro nome e la classe.\n"
          "3. Ogni diapositiva ha un titolo e non più di 12 parole (il titolo non si conta).\n4. Almeno due foto. Solo foto fatte da voi.\n5. Nell'ultima ci sono le fonti.")
CHIEDE = "Lunedì presento la tesina e mi servono le diapositive da far vedere con PowerPoint. È mulino, un Word nei Documenti. Le regole della prof stanno in regole, nei Documenti. Le foto le ho nelle Immagini, cartella mulino. Mettile sul desktop."

# ---- le regole
ver(D.regole("", {"a": REGOLE}) == {"parole": 12, "diapositive": 6, "foto": 2}, "lette dal foglio della prof", D.regole("", {"a": REGOLE}))
for t, r in (("Mi fai una presentazione sui vulcani? Massimo 20 parole per diapositiva", {"parole": 20}), ("Fammi le slide sul progetto: ogni slide al massimo venticinque parole, e non più di 10 slide", {"parole": 25, "diapositive": 10}), ("Una presentazione di 8 diapositive sui vulcani", {}),
             ("Preparami una presentazione con almeno 3 immagini in ogni diapositiva", {"foto": 3}), ("Scrivi un tema di non più di 300 parole", {}), ("Le diapositive devono avere non più di trenta parole l'una", {"parole": 30}), ("Scrivi un riassunto di massimo 100 parole e poi le diapositive", {})):
    ver(D.regole(t, {}) == r, f"{t[:60]}", D.regole(t, {}))
ver(D.regole("Massimo 20 parole per diapositiva", {"a": REGOLE})["parole"] == 20, "quello che dice lui vale di più")
ver(D.regole("", {"a": "Il tema: non più di 12 parole nel titolo, almeno due foto."}) == {}, "un documento che non parla di diapositive")


def pronto(**x):
    return {"documenti_letti": {"Documenti/regole.docx": REGOLE}, "cartelle_di_foto": {"Immagini/mulino": {"ruota.jpg", "macina.jpg"}}, **x}


LUNGA = {"titolo": "La ruota", "punti": ["La ruota del mulino la costruì nel 1786 il falegname del paese con il legno di quercia", "Gira ancora"]}
CORTA = {"titolo": "La ruota", "punti": ["Del 1786, in quercia", "Gira ancora", "[foto: Immagini/mulino/ruota.jpg]"]}
s = pronto()
n = D.fermo(s, {"titolo": "Il mulino", "diapositive": [LUNGA, CORTA]}, CHIEDE)
ver(n.startswith("NON CREATO ANCORA") and "«La ruota» 19" in n and "almeno 2 foto e ce ne sono 1" in n and "12 parole" in n, "troppe parole e poche foto", n)
ver(D.fermo(s, {"titolo": "Il mulino", "diapositive": [LUNGA, CORTA]}, CHIEDE) == "", "la stessa chiamata passa")
ver(D.fermo(pronto(), {"titolo": "Il mulino", "diapositive": [CORTA, CORTA]}, CHIEDE) == "", "quella giusta passa")
ver("sono 7, e il massimo e' 6" in D.fermo(pronto(), {"titolo": "x", "diapositive": [CORTA] * 6}, CHIEDE), "troppe diapositive")
ver(D.fermo({}, {"titolo": "x", "diapositive": [LUNGA]}, "Fammi una presentazione sui mulini") == "" and D.fermo(pronto(), {"diapositive": "x"}, CHIEDE) == "" and D.fermo(pronto(), {}, None) == "", "niente regole, o dati storti")
ver("foto" not in D.fermo({"documenti_letti": {"a": REGOLE}}, {"titolo": "x", "diapositive": [{"titolo": "a", "punti": ["b"]}]}, CHIEDE), "senza una cartella di foto non le chiede")
s = pronto()
ver([bool(D.fermo(s, {"titolo": str(k), "diapositive": [LUNGA]}, CHIEDE)) for k in range(4)] == [True, True, False, False], "due volte al massimo")


# ---- il disegno
def jpeg(w, h):
    b = io.BytesIO()
    Image.new("RGB", (w, h), "navy").save(b, "JPEG")
    return b.getvalue(), w, h


documenti.FOTO.set({"1": jpeg(1200, 800), "2": jpeg(600, 1200), "3": jpeg(900, 900)})
p = Presentation(io.BytesIO(PR.crea("Il mulino", [{"titolo": "La ruota", "punti": ["Del 1786", "[foto:1]"]}, {"titolo": "Le foto", "punti": ["[foto:1] [foto:2]", "[foto:3]"]}, {"titolo": "Senza", "punti": ["Testo e [foto:9]"]}], "Ines, terza B")))
foto = [[x for x in s.shapes if x.shape_type == 13] for s in p.slides]
testi = ["\n".join(x.text_frame.text for x in s.shapes if x.has_text_frame) for s in p.slides]
ver([len(x) for x in foto] == [0, 1, 3, 0], "le foto vere al loro posto", [len(x) for x in foto])
ver(all("[foto" not in t for t in testi) and "Del 1786" in testi[1], "i segni non si vedono", testi)
ver(all(x.left >= 0 and x.top > 1500000 and x.left + x.width <= p.slide_width and x.top + x.height <= p.slide_height for f in foto for x in f), "tutte dentro alla diapositiva")
ver(all(abs(x.width / x.height - w / h) < 0.02 for x, (w, h) in zip([*foto[1], *foto[2]], ((1200, 800), (1200, 800), (600, 1200), (900, 900)))), "non deformate")
testo = next(x for x in p.slides[1].shapes if x.has_text_frame and "Del 1786" in x.text_frame.text)
ver(testo.left + testo.width <= foto[1][0].left, "il testo non va sotto alla foto", (testo.left + testo.width, foto[1][0].left))
documenti.FOTO.set({})
ver(len(Presentation(io.BytesIO(PR.crea("x", [{"titolo": "a", "punti": ["b"]}]))).slides) == 2, "senza foto come prima")

# ---- una richiesta intera: la prima volta troppo lunga, poi giusta, con le foto del computer
pulita()
DOC.mkdir(parents=True, exist_ok=True)
SC.mkdir(parents=True, exist_ok=True)
li = CASA / "Immagini" / "mulino"
shutil.rmtree(li, ignore_errors=True)
li.mkdir(parents=True, exist_ok=True)
file_pc._VERE["immagini"] = CASA / "Immagini"   # di questa casa finta
for nome, misura in (("ruota.jpg", (1600, 1000)), ("macina.jpg", (900, 1400))):
    Image.new("RGB", misura, "brown").save(li / nome)
for nome, testo_ in (("regole", REGOLE), ("mulino", "Il mulino\nTesina di Ines Verdolini, terza B\nLa ruota è del 1786.")):
    d = docx.Document()
    for r in testo_.split("\n"):
        d.add_paragraph(r)
    d.save(DOC / f"{nome}.docx")
GIUSTA = {"titolo": "Il mulino", "sottotitolo": "Ines Verdolini, terza B", "diapositive": [CORTA, {"titolo": "La macina", "punti": ["Di pietra"], "foto": ["Immagini/mulino/macina.jpg"]}]}
r, volte = jack(CHIEDE, [("pc_file_leggi", {"azione": "elenca", "cartella": "Immagini/mulino"})], [("pc_file_leggi", {"azione": "leggi", "file": "Documenti/mulino.docx"}), ("pc_file_leggi", {"azione": "leggi", "file": "Documenti/regole.docx"})],
                [("crea_presentazione", {"titolo": "Il mulino", "diapositive": [LUNGA]})], [("crea_presentazione", GIUSTA)], "Le diapositive sono pronte, sul desktop.")
ver("fra i «punti» di quella diapositiva scrivi [foto: Immagini/mulino/" in str(volte), "l'AI sa come si mettono", str(volte)[:300])
fatte = list(SC.glob("*.pptx"))
ver(len(fatte) == 1 and sum(x.shape_type == 13 for s_ in Presentation(fatte[0]).slides for x in s_.shapes) == 2, "sul desktop, con le due foto vere", [x.name for x in SC.iterdir()])
ver("NON CREATO ANCORA" in str(volte) and "Dentro ci sono 2 foto vere" in str(volte), "quella lunga si ferma, quella giusta no", str(volte)[-900:])

t0 = time.time()
for x in ("diapositiva non più di ", "ogni diapositiva ", "[foto: ", "a", "parole ", "massimo ", "(", " "):
    D.regole(x * 30_000, {"a": x * 30_000})
    D.fermo(pronto(), {"titolo": x, "diapositive": [{"titolo": x * 1000, "punti": [x * 30_000]}]}, CHIEDE)
ver(time.time() - t0 < 6, "testi enormi", time.time() - t0)
# ---- le fonti nell'ultima diapositiva sono quelle scritte nella tesina, non il nome di chi l'ha scritta (AI vera, 2/1/2027)
TESINA_ = "La rocca\nTesina di Agata Fonti, classe terza B\n\nDove si trova\nIn cima alla collina.\n\n%s\nEttore Salani, La rocca e il suo ponte, 1988\nIntervista al custode, signor Piero Longo, 14 novembre 2026\n"
for capo in ("Le mie fonti", "# Le mie fonti", "FONTI:", "Bibliografia"):
    ver(len(D.le_fonti({"a": TESINA_ % capo})) == 2, f"due fonti sotto «{capo}»", D.le_fonti({"a": TESINA_ % capo}))
ver(D.le_fonti({"a": "Agata Fonti\nclasse terza\n", "b": "Le fonti della collina sono tre\nacqua", "c": None}) == [], "un cognome, una sorgente: non sono fonti")
CON_ = {"regole.pdf": "Le diapositive\n6. Nell'ultima ci sono le fonti.", "t.docx": TESINA_ % "Le mie fonti"}
ULTIMA = lambda titolo, *punti: {"diapositive": [{"titolo": "Dove", "punti": ["collina"]}, {"titolo": titolo, "punti": list(punti)}]}  # noqa: E731
for a, documenti_, parola in ((ULTIMA("Le mie fonti", "Agata Fonti, classe terza B"), CON_, "Salani"), (ULTIMA("La rocca oggi", "museo"), CON_, "Salani"), (ULTIMA("Le mie fonti", "Salani 1988"), CON_, "Longo"), (ULTIMA("Le mie fonti", "Salani, La rocca, 1988", "custode Longo, 2026"), CON_, ""),
                              (ULTIMA("La rocca oggi", "museo"), {"t.docx": CON_["t.docx"]}, ""), (ULTIMA("Fonti", "il web"), {"t.docx": "Una tesina senza fonti"}, "")):
    detto = D.fermo({"documenti_letti": documenti_}, a, "mi fai le diapositive della tesina?")
    ver((parola in detto and detto.startswith("NON CREATO ANCORA")) if parola else detto == "", f"fonti: {a['diapositive'][1]}", detto)
# ---- due copertine, e «Grazie per l'attenzione» quando sono contate: le sistema l'app (AI vera, 2/1/2027)
CONTATE = {"regole.pdf": "Le diapositive\n1. Al massimo otto diapositive, comprese la prima e l'ultima.\n6. Nell'ultima ci sono le fonti.", "t.docx": TESINA_ % "Le mie fonti"}
MIE = [{"titolo": t_, "punti": [f"Parole su {t_}"]} for t_ in ("Dove si trova", "Chi l'ha costruita", "L'assedio", "La vita", "Oggi")]
COPERTINA, SUE_FONTI, GRAZIE = {"titolo": "La rocca", "punti": ["Agata Fonti, 3 B", "[foto: Immagini/torre.jpg]"]}, {"titolo": "Fonti", "punti": ["Salani 1988", "Longo 2026"]}, {"titolo": "Grazie per l'attenzione", "punti": ["Domande?"]}
CH_ = "mi fai le diapositive della tesina?"
b, detto = D.a_posto({"documenti_letti": CONTATE}, {"titolo": "La rocca di Fontanella", "sottotitolo": "Tesina di storia", "diapositive": [COPERTINA, *MIE, SUE_FONTI, GRAZIE]}, CH_)
ver(len(b["diapositive"]) == 7 and b["diapositive"][-1] == SUE_FONTI and "con la copertina sono 8" in detto, "tolti i ringraziamenti: sono otto, e le fonti per ultime", (detto, [d["titolo"] for d in b["diapositive"]]))
b, detto = D.a_posto({"documenti_letti": CONTATE}, {"titolo": "La rocca di Fontanella", "sottotitolo": "Tesina di storia", "diapositive": [COPERTINA, *MIE, MIE[0], SUE_FONTI, GRAZIE]}, CH_)
ver(len(b["diapositive"]) == 7 and b["sottotitolo"] == "Tesina di storia — Agata Fonti, 3 B" and "torre.jpg" in str(b["diapositive"][0]) and b["diapositive"][0]["titolo"] == "Dove si trova", "e le due copertine diventano una, senza perdere il nome e la foto", b)
ver("torre.jpg" not in str(MIE[0]) and COPERTINA["punti"][1] in COPERTINA["punti"], "quello che aveva mandato l'AI non si tocca")
for a, docs_, chiesto_ in (({"titolo": "I mulini", "diapositive": [*MIE, GRAZIE]}, {}, "fammi una presentazione sui mulini"), ({"titolo": "La rocca", "diapositive": [COPERTINA, *MIE]}, {}, "presentazione sulla rocca, nella prima la foto della torre"), ({"titolo": "x", "diapositive": [*MIE, SUE_FONTI, GRAZIE]}, CONTATE, "fammi le diapositive, in fondo metti grazie per l'attenzione"),
                           ({"titolo": "La rocca", "diapositive": [{"titolo": "La rocca", "punti": ["Sta in cima alla collina di San Lupo, a 312 metri."]}, *MIE]}, {}, CH_), ({"diapositive": "x"}, {}, CH_), ({"diapositive": [1, 2, 3]}, {}, CH_), (None, {}, None)):
    ver(D.a_posto({"documenti_letti": docs_}, a, chiesto_) == (a, ""), f"qui non c'e' niente da sistemare: {str(a)[:80]}", D.a_posto({"documenti_letti": docs_}, a, chiesto_)[1])
b, detto = D.a_posto({}, {"titolo": "La rocca", "diapositive": [{"titolo": "La rocca", "punti": ["Agata, 3 B"]}, *MIE]}, CH_)
ver(len(b["diapositive"]) == 5 and b["sottotitolo"] == "Agata, 3 B", "due copertine senza foto diventano una anche senza un massimo", b)
b, detto = D.a_posto({"documenti_letti": CONTATE}, {"titolo": "x", "diapositive": [*MIE, SUE_FONTI, GRAZIE]}, "mi fai le diapositive della tesina entro la fine del mese? Grazie!")
ver(b["diapositive"][-1] == SUE_FONTI, "«entro la fine del mese, grazie!» non chiede una diapositiva coi ringraziamenti", detto)
# ---- le fonti vere, e non «le fonti di energia»: i casi del revisore (2/1/2027)
from app import dentro_i_documenti as DI_, diapositive_contate as DC_  # noqa: E402


def fo(tit, dd, testo, chiesto, atteso):
    vero, DI_.interi = DI_.interi, lambda s: {"t.docx": testo}
    try:
        r = DC_.fermo({}, {"diapositive": dd}, chiesto)
    finally:
        DI_.interi = vero
    ver(bool(r) is atteso, f"fonti, {'si ferma' if atteso else 'passa'}: {tit}", r)


D=lambda *p: [{"titolo":"Le api","punti":["a"]},{"titolo":"Fonti","punti":list(p)}]
TT="Le api\nLe api fanno il miele.\n\nFonti\nAda Conti, Il libro delle api, 2019\nwww.apicoltori-esempio.it\nIntervista a Ugo Neri, apicoltore\n\nFine"
fo("tutte",D("Ada Conti, Il libro delle api","apicoltori-esempio.it","Intervista a Ugo Neri"),TT,"fai la presentazione, nell'ultima metti le fonti",False)
fo("mancano",D("Lia Moro"),TT,"fai la presentazione, nell'ultima metti le fonti",True)
fo("sito con https",D("Conti, Il libro delle api","https://www.apicoltori-esempio.it/","Ugo Neri"),TT,"nell'ultima metti le fonti",False)
fo("fonti dell'acqua",[{"titolo":"Le fonti del fiume","punti":["nasce in montagna"]},{"titolo":"Fine","punti":["ciao"]}],"Il fiume\n\nFonti\nAda Conti, I fiumi d'Italia","fai la presentazione sul fiume",False)
fo("fonti di energia",[{"titolo":"Le fonti di energia","punti":["sole","vento"]},{"titolo":"Bibliografia","punti":["Ada Conti, L'energia"]}],"L'energia\n\nLe fonti\nSole: gratis e pulito\nVento: dipende dal tempo\nCarbone: inquina\n\nBibliografia\nAda Conti, L'energia","fai la presentazione sulle fonti di energia",False)
fo("energia: capitolo Fonti",[{"titolo":"Energia pulita","punti":["Il sole scalda","Il vento spinge"]},{"titolo":"Bibliografia","punti":["Ada Conti, L'energia"]}],"L'energia\n\nFonti\nSole, gratis e pulito\nCarbone, che inquina\n\nBibliografia\nAda Conti, L'energia","fai la presentazione, in fondo metti la bibliografia",False)
fo("fonti nelle note / altra diapositiva in piu'",[{"titolo":"Fonti","punti":["Ada Conti, Il libro delle api","apicoltori-esempio.it","Ugo Neri"]},{"titolo":"Grazie","punti":["ciao"]}],TT,"metti le fonti",False)
fo("senza titolo: testo",[{"titolo":"Le api","punti":["a"]},{"titolo":"Da dove vengono le notizie","testo":"Ada Conti, apicoltori-esempio.it, Ugo Neri"}],TT,"metti le fonti in fondo",False)
fo("campo tabella",[{"titolo":"Fonti","tabella":[["Chi","Che"],["Ada Conti","Il libro delle api"],["Ugo Neri","intervista"],["apicoltori-esempio.it","sito"]]}],TT,"metti le fonti in fondo",False)
# 2/1/2027, AI vera: fermata tre volte per le troppe parole, alla quarta le parole erano ancora 35 e le foto non c'erano piu'
def giri(*liste):
    s, fuori, vero = {"cartelle_di_foto": ["Immagini/rocca"]}, [], DI_.interi
    DI_.interi = lambda _s: {"t.docx": "La rocca sta in alto."}
    regola_ = "Fai le diapositive: ogni diapositiva al massimo 10 parole, almeno due foto"
    try:
        for dd in liste:
            a, _ = DC_.a_posto(s, {"titolo": "La rocca", "diapositive": dd}, regola_)
            fuori.append((DC_.fermo(s, a, regola_), a))
    finally:
        DI_.interi = vero
    return fuori


dia = lambda n, foto=True: [{"titolo": t, "punti": ["parola " * n], **({"foto": f"Immagini/rocca/{t}.jpg"} if foto else {})} for t in ("Dove", "Chi", "Oggi")]  # noqa: E731
g_ = giri(dia(40), dia(25), dia(15), dia(9, False))
ver([bool(no) for no, _ in g_] == [True, True, True, False], "si insiste finché le parole calano", [no[:80] for no, _ in g_])
ver(all("[foto: Immagini/rocca/" in str(d["punti"]) for d in g_[3][1]["diapositive"]), "le foto perse accorciando tornano al loro posto", g_[3][1])
g_ = giri(dia(40), dia(39), dia(38), dia(38))
ver([bool(no) for no, _ in g_] == [True, True, False, False], "se non calano, dopo due volte basta", [no[:80] for no, _ in g_])
g_ = giri(dia(40), [{"titolo": "Dove", "punti": ["a"], "foto": "Immagini/rocca/altra.jpg"}, {"titolo": "Chi", "punti": ["b"]}, {"titolo": "Nuova", "punti": ["c"]}])
ver("altra.jpg" in str(g_[1][1]) and "rocca/Dove.jpg" not in str(g_[1][1]) and "rocca/Chi.jpg" in str(g_[1][1]), "la foto scelta adesso resta quella", g_[1][1])
fo("non le vuole",[{"titolo":"Le api","punti":["a"]}],TT,"fai la presentazione, non mettere le fonti alla fine",False)
fo("non le vuole 2",[{"titolo":"Le api","punti":["a"]}],TT,"fai la presentazione senza citare le fonti",False)
fo("solo tre fonti",D("Ada Conti, Il libro delle api"),TT,"metti nell'ultima solo la fonte principale fra le fonti",False)
fo("fonti e sotto un capitolo",D("Ada Conti, Il libro delle api"),"Api\nFonti\nAda Conti, Il libro delle api\nCapitolo 2\nLe regine vivono a lungo e depongono uova","metti le fonti in fondo",False)
fine()
