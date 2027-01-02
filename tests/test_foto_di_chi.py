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
fine()
