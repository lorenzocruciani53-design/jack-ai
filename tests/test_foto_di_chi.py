"""Le foto prese da internet, quando qualcuno ha detto «solo foto fatte da voi» (2/1/2027)."""
from casa_finta import ver, fine
import json
import time
from app import foto_di_chi as F

REGOLE = "La tesina in diapositive\n3. Non più di trenta parole ognuna.\n4. Almeno tre foto. Solo foto fatte da voi: quelle prese da internet non le voglio.\n5. Tutte le parti."
BIGLIETTO = "Da dove vengono le foto\n\ntorre, portone e cortile: le ho fatte io a novembre\nveduta dall'alto e stemma: trovate su internet\n"
DETTA = "Mi fai le diapositive della tesina sulla rocca? Le regole della prof sono in un Word, le foto nella cartella rocca."


def prova(foto, chiesto=DETTA, testi=None, come="diapositive"):
    stato = {}
    stato["documenti_letti"] = testi if testi is not None else {"Documenti/regole.docx": REGOLE, "Immagini/rocca/da dove vengono.txt": BIGLIETTO}
    a = {"diapositive": [{"titolo": "La torre", "punti": ["È alta 30 metri", *(f"[foto: Immagini/rocca/{f}]" for f in foto)]}]} if come == "diapositive" else {"diapositive": [{"titolo": "La torre", "foto": [f"Immagini/rocca/{f}" for f in foto]}]} if come == "foto" else {"formato": "word", "sezioni": [{"titolo": "x", "testo": "".join(f"[foto: {f}]\n" for f in foto)}]}
    return F.fermo(stato, a, chiesto), F.fermo(stato, a, chiesto), stato


uno, due, _s = prova(["torre.jpg", "veduta dall'alto.jpg", "stemma.png"])
ver(uno.startswith("NON CREATO ANCORA") and "veduta dall'alto.jpg" in uno and "stemma.png" in uno and "torre.jpg" not in uno and "trovate su internet" in uno, "la veduta e lo stemma restano fuori, e si dice dov'e' scritto", uno)
ver(due == "", "una volta sola: la seconda passa")
for come in ("foto", "word"):
    ver("stemma.png" in prova(["stemma.png"], come=come)[0], f"anche scritte cosi': {come}")
ver(prova(["torre.jpg", "portone.jpg"])[0] == "", "le sue passano")
ver(prova(["stemma.png"], testi={"Immagini/rocca/da dove vengono.txt": BIGLIETTO})[0] == "", "se nessuno lo vieta, passa")
ver(prova(["stemma.png"], testi={"Documenti/regole.docx": REGOLE})[0] == "" and prova(["stemma.png"], testi={})[0] == "", "se nessuno dice da dove viene, passa")
ver("stemma.png" in prova(["stemma.png"], DETTA + " Non mettere le foto prese da internet.", {"Immagini/rocca/da dove vengono.txt": BIGLIETTO})[0], "il divieto lo dice lui")
for divieto in ("usa solo foto mie", "solo le foto fatte da me, mi raccomando", "niente foto scaricate da internet", "le foto trovate su google no, sono vietate", "non voglio immagini prese dal web", "Le foto devono essere solo vostre", "non usare foto di internet prese da google", "mai foto prese da internet", "solo immagini originali"):
    ver(F._vietate(divieto, {}), f"e' un divieto: {divieto}")
for altro in ("metti le foto che trovi nella cartella", "le foto le ho prese da internet, mettile pure", "cerca tre foto su internet", "metti solo le foto della torre", "se mancano, prendile da internet", "usa foto fatte da me e qualcuna presa da internet", "solo tre foto", "le foto prese da internet mettile in fondo", "non voglio foto sfocate", "quelle prese da internet non hanno la data, scrivila tu", "le foto trovate su internet non sono belle ma usale lo stesso", "le immagini prese da internet non vanno tagliate", "non solo foto nostre, anche quelle prese da internet",
              "nella prima diapositiva solo foto nostre, poi anche quelle di internet", "niente testi copiati da internet, le foto mettile tutte", "nessuna ricetta presa da internet", "le foto di casa mia non metterle"):
    ver(not F._vietate(altro, {}), f"non e' un divieto: {altro}")
for riga, si in (("stemma: presa da internet", 1), ("stemma.png (Google)\nscaricato da google", 0), ("torre: mia; stemma: presa da internet", 1), ("stemma: l'ho fatta io; torre: presa da internet", 0), ("stemma: non l'ho fatta io", 1), ("lo stemma e' del 1400, notizie prese da internet", 0), ("stemma (da internet)", 1), ("stemma | internet", 1), ("Prese da internet: stemma, veduta", 1), ("Nessuna di queste viene da internet: stemma, torre", 0), ("stemma scattato dalla zia Ada, veduta trovata su internet", 0),
                 ("stemma: descrizione copiata da Wikipedia", 0), ("stemma: salvata su Google foto dal telefono di Ada", 0), ("stemma vecchio.jpg preso da internet", 0), ("stemma: presa dal sito del comune", 1), ("lo stemma e la veduta le ho trovate su internet", 1), ("stemmario preso da internet", 0), ("stemma, fatta da me, non presa da internet", 0), ("la storia dello stemma", 0)):
    ver(bool(F._di_rete("Immagini/rocca/stemma.png", {"a.txt": riga})) is bool(si), f"viene da internet? {riga!r}", F._di_rete("Immagini/rocca/stemma.png", {"a.txt": riga}))
ver(not F._di_rete("1.jpg", {"a.txt": "1 presa da internet"}) and not F._di_rete("IMG_2031.jpg", {"a.txt": "le foto prese da internet sono due"}), "un numero da solo non basta a riconoscerla")
for a in (None, [], {"diapositive": "x"}, {"diapositive": [None, 3, {"punti": None}]}, {"sezioni": 4, "tabella": [1]}, {"diapositive": [{"foto": {"a": 1}}]}):
    ver(F.fermo({}, a, DETTA) == "", f"niente si rompe con {json.dumps(a)}")
t0 = time.thread_time()
for x in ("solo foto ", "stemma presa da internet ", "non voglio foto prese da ", "foto " * 50, "solo " * 50, "a" * 300 + " "):
    prova(["stemma.png"] * 40, x * 4000, {"a.txt": x * 20000, "b.txt": (x + "\n") * 20000})
ver(time.thread_time() - t0 < 5, "testi enormi", time.thread_time() - t0)
# ---- elenchi sotto un titolo, tabelle, «prima era…» (il revisore, 2/1/2027)
SOPRA_ = "Prese da internet:\n- stemma\n- torre\n\nFatte da noi:\n- cortile"
for nome, testo_, si in (("torre.jpg", "torre: presa da Ada col telefono, stemma: presa da internet", 0), ("stemma.jpg", "torre: presa da Ada col telefono, stemma: presa da internet", 1), ("torre.jpg", "torre | nostra | stemma | internet", 0), ("stemma.jpg", "torre | nostra | stemma | internet", 1),
                         ("torre.jpg", "torre: prima era presa da internet, adesso è di Ada", 0), ("torre.jpg", SOPRA_, 1), ("cortile.jpg", SOPRA_, 0), ("cortile.jpg", SOPRA_.replace("\n\n", "\n").replace("- ", ""), 0), ("torre.jpg", "torre. Presa da internet.", 1),
                         ("torre.jpg", "torre, piazza e stemma: prese da internet", 1), ("torre.jpg", "Nome | Da dove viene\ntorre | internet", 1), ("torre.jpg", "torre | scattata da noi | da internet la descrizione", 0)):
    ver(bool(F._di_rete(nome, {"a.txt": testo_})) is bool(si), f"{nome} {'viene' if si else 'non viene'} da internet: {testo_!r}", F._di_rete(nome, {"a.txt": testo_}))
# ---- i casi del revisore: dove finisce l'elenco, e «prima era nostra, adesso e' presa da internet» (2/1/2027)
from app import dentro_i_documenti as DI_  # noqa: E402


def prova_rev(tit, testi, foto, atteso, chiesto="Fai una presentazione sul paese. Solo foto fatte da noi, quelle prese da internet non le voglio"):
    vero, DI_.interi = DI_.interi, lambda s: testi
    try:
        r = F.fermo({}, {"diapositive": [{"titolo": "a", "foto": f} for f in foto]}, chiesto)
    finally:
        DI_.interi = vero
    ver(bool(r) is atteso, f"{'resta fuori' if atteso else 'va bene'}: {tit}", r)


E = lambda *r: {"foto.txt": "\n".join(r)}  # noqa: E731
prova_rev("elenco sotto un titolo",E("Prese da internet:","- stemma","- veduta","","Fatte da noi:","- torre"),["torre.jpg"],False)
prova_rev("elenco sotto un titolo 2",E("Prese da internet:","- stemma","- veduta","","Fatte da noi:","- torre"),["stemma.jpg"],True)
prova_rev("elenco senza riga vuota",E("Prese da internet:","- stemma","Fatte da noi:","- torre"),["torre.jpg"],False)
prova_rev("due titoli senza i due punti",E("Prese da internet:","- stemma","FATTE DA NOI","- torre","- piazza"),["torre.jpg"],False)
prova_rev("dopo l'elenco, altro discorso",E("Prese da internet:","- stemma","Le altre sono nostre, per esempio torre"),["torre.jpg"],False)
prova_rev("dopo l'elenco, frase",E("Da internet ho preso solo:","- stemma","Per la copertina userei torre, è la più bella"),["torre.jpg"],False)
prova_rev("dopo l'elenco, frase 2",E("Foto prese da internet:","stemma","Ordine delle foto","1. torre","2. piazza"),["torre.jpg"],False)
prova_rev("titolo grassetto markdown",E("**Prese da internet:**","- stemma","**Nostre:**","- torre"),["torre.jpg"],False)
prova_rev("titolo markdown",E("## Prese da internet","- stemma","## Nostre","- torre"),["stemma.jpg"],True)
prova_rev("testi sulle foto",E("Notizie trovate su internet:","torre: costruita nel 1200"),["torre.jpg"],False)
prova_rev("cose prese da internet",E("Prese da internet:","stemma","","Ordine: torre, stemma"),["torre.jpg"],False)
prova_rev("prima era, adesso",E("torre: prima era presa da internet, adesso è di Ada"),["torre.jpg"],False)
prova_rev("prima era nostra, adesso da internet",E("torre: prima era nostra, adesso è presa da internet"),["torre.jpg"],True)
prova_rev("prima era mossa, poi presa da internet",E("torre: la prima era mossa, poi l'abbiamo presa da internet"),["torre.jpg"],True)
prova_rev("prima era storta",E("torre: prima era storta, ora ne abbiamo scaricata una da internet"),["torre.jpg"],True)
prova_rev("tabella due coppie",E("Foto | Chi | Foto | Chi","torre | nostra | stemma | internet"),["torre.jpg"],False)
prova_rev("tabella due coppie 2",E("Foto | Chi | Foto | Chi","torre | nostra | stemma | internet"),["stemma.jpg"],True)
prova_rev("tabella nome, di chi, da dove",E("Foto | Autore | Da dove","stemma | mia sorella | presa da internet"),["stemma.jpg"],True)
prova_rev("punto",E("torre. Presa da internet."),["torre.jpg"],True)
prova_rev("punto 2",E("Mi piace torre. Presa da internet è invece stemma."),["torre.jpg"],False)
prova_rev("punto 3",E("In copertina torre. Scattata da Ada, stampata da Ugo."),["torre.jpg"],False)
prova_rev("due nella riga",E("torre: presa da Ada col telefono, stemma: presa da internet"),["stemma.jpg"],True)
prova_rev("due nella riga 1",E("torre: presa da Ada col telefono, stemma: presa da internet"),["torre.jpg"],False)
for tit, righe, foto, si in (("elenco, una voce lunga", ("Prese da internet:", "- torre del castello al tramonto con la luna piena sopra il fiume", "- stemma"), "stemma.jpg", True), ("pallino e poi trattino", ("Prese da internet:", "• stemma", "- veduta"), "veduta.jpg", True), ("riga vuota dopo il titolo", ("Prese da internet:", "", "- stemma", "- veduta"), "veduta.jpg", True),
                             ("titoli e righe vuote", ("# Foto", "## Prese da internet", "", "- stemma", "", "## Fatte da noi", "", "- torre"), "stemma.jpg", True), ("titoli e righe vuote, la nostra", ("# Foto", "## Prese da internet", "", "- stemma", "", "## Fatte da noi", "", "- torre"), "torre.jpg", False),
                             ("adesso e' di internet", ("torre: prima era nostra, adesso è di internet",), "torre.jpg", True), ("adesso viene da internet", ("torre: prima era nostra, adesso viene da internet",), "torre.jpg", True), ("adesso e' nostra", ("torre: prima era presa da internet, adesso è nostra, non presa da internet",), "torre.jpg", False),
                             ("il punto", ("torre. Presa da internet, è la più bella.",), "torre.jpg", True), ("il punto e il perche'", ("torre. Presa da internet perché la nostra era mossa.",), "torre.jpg", True), ("il punto, la nostra", ("torre. Scattata da Ada, è la più bella.",), "torre.jpg", False)):
    prova_rev(tit, {"foto.txt": "\n".join(righe)}, [foto], si)
from app import foto_di_chi as _F2
for si_, frase_ in ((False, "Solo foto nostre; se non bastano usa quelle di internet."), (False, "Ci sono solo foto nostre o anche prese da internet?"), (False, "Il sito del paese ha solo foto nostre. Fai la presentazione con tutte le foto."),
                    (False, "Solo foto fatte da voi, al limite quelle di internet se mancano"), (True, "Fai la presentazione con solo foto nostre"), (True, "Solo foto nostre, quelle di internet non le voglio"),
                    (True, "Usa solo foto nostre. Se non bastano, chiedimi."), (True, "Ci sono solo foto nostre? Quelle prese da internet non le voglio")):
    ver(_F2._vietate(frase_, {}) is si_, f"{'vietate' if si_ else 'non vietate'}: {frase_}")
fine()
