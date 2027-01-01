"""Due cartelle a confronto, e i file copiati ognuno nella sua sottocartella (1/1/2027). Con un'AI vera erano finiti tutti nella cartella principale, e la risposta diceva «nelle stesse sottocartelle» e «non ci sono
file diversi». Cartelle vere in un posto temporaneo; niente rete, niente AI, niente Cestino vero."""
import os
import time
import unicodedata

from casa_finta import DOC, DOWN, F, R, SC, fine, jack, leggi, pc_strumenti, pulita, stato, usa, ver

from app import due_cartelle as D, lavoro_pc, pronti_file, stesse_cartelle as S

VECCHIO = [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": "27", "sistema": "Windows"}]


def metti(base, **dentro):
    """metti(SC / "Tablet", **{"Canti/alba.txt": "testo"})"""
    for rel, testo in dentro.items():
        p = base / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(testo if isinstance(testo, bytes) else testo.encode("utf-8"))


def spartiti():
    """Il tablet del coro copiato sul desktop, e gli spartiti di casa."""
    pulita()
    metti(SC / "Tablet", **{"Canti/alba.txt": "nuovo di qui", "Canti/neve.txt": "uguale", "Organo/preludio.txt": "con le correzioni, piu' lungo", "Prove/marzo/turni.txt": "chi viene", "elenco.txt": "solo qui",
                            "Organo/fuga vecchia.txt": "la stessa fuga di casa"})
    metti(DOC / "Spartiti", **{"Canti/neve.txt": "uguale", "Organo/preludio.txt": "senza", "Archivio/fuga.txt": "la stessa fuga di casa", "di casa.txt": "solo a casa"})
    os.utime(SC / "Tablet/Organo/preludio.txt", (time.time(), time.time()))
    os.utime(DOC / "Spartiti/Organo/preludio.txt", (time.time() - 90000, time.time() - 90000))


def foto(base):
    return {p.relative_to(base).as_posix(): p.read_bytes() for p in base.rglob("*") if p.is_file()}


print("== il confronto")
spartiti()
prima = foto(SC), foto(DOC)
e = F.esegui({"azione": "confronta", "cartella": "Desktop/Tablet", "con": "Documenti/Spartiti"})
t = e["testo"]
ver(sorted(e["mancano"]) == ["Canti/alba.txt", "Prove/marzo/turni.txt", "elenco.txt"], "quelli che mancano, col percorso da li'", t)
ver(e["diversi"] == ["Organo/preludio.txt"], "stesso nome e stesso posto, dentro un'altra cosa", t)
ver("il piu' recente e' quello in Desktop/Tablet" in t, "   e dice qual e' il piu' recente", t)
ver("UGUALI: 1 (Canti/neve.txt)" in t, "gli uguali", t)
ver("Organo/fuga vecchia.txt → in Documenti/Spartiti e' Archivio/fuga.txt" in t and "fuga vecchia.txt —" not in t, "quello che c'e' gia' con un altro nome non «manca»", t)
ver("Solo in Documenti/Spartiti: 1" in t and "- di casa.txt" in t, "solo nell'altra", t)
ver('"stesse_cartelle": true' in t and "Canti/alba.txt" in t.split("pc_file_cambia con")[1] and "preludio" not in t.split("pc_file_cambia con")[1].split("}")[0], "la chiamata per copiarli e' gia' scritta, senza i diversi", t)
ver((foto(SC), foto(DOC)) == prima, "non ha toccato niente")

for a, nome in (({"cartella": "Desktop/Tablet"}, "una sola"), ({"cartella": "Desktop/Tablet", "con": "Desktop/Tablet"}, "la stessa due volte"), ({"cartella": "Desktop/Tablet", "con": "Documenti/Mai Vista"}, "una che non c'e'")):
    e = F.esegui({"azione": "confronta", **a})
    ver(not e.get("ok") and len(str(e.get("errore"))) > 30, f"{nome}: lo dice", e)

pulita()
(SC / "Vuota").mkdir()
metti(DOC / "Piena", **{"a.txt": "1"})
t = F.esegui({"azione": "confronta", "cartella": "Desktop/Vuota", "con": "Documenti/Piena"})["testo"]
ver("Desktop/Vuota (0 file)" in t and "MANCANO in Documenti/Piena (ci sono solo in Desktop/Vuota): 0." in t and "pc_file_cambia" not in t, "una cartella vuota", t)

pulita()
metti(DOC / "Ricette", **{"torta.txt": "uova", "Copia/torta.txt": "uova", "pane.txt": "farina"})
e = F.esegui({"azione": "confronta", "cartella": "Documenti/Ricette", "con": "Documenti/Ricette/Copia"})
ver(e["mancano"] == ["pane.txt"] and "Documenti/Ricette (2 file)" in e["testo"], "una dentro l'altra: quella di dentro non conta due volte", e["testo"])

pulita()
metti(SC / "Uno", **{unicodedata.normalize("NFD", "Perché/caffè.txt"): "x", "Città/più.txt": "y"})
metti(DOC / "Due", **{unicodedata.normalize("NFC", "Perché/caffè.txt"): "x"})
e = F.esegui({"azione": "confronta", "cartella": "Desktop/Uno", "con": "Documenti/Due"})
ver(e["mancano"] == ["Città/più.txt"] and not e["diversi"], "gli accenti salvati da un Mac sono gli stessi nomi", e["testo"])

pulita()
grosso = bytes(range(256)) * 2000
metti(SC / "Uno", **{"video.bin": grosso, "altro.bin": grosso})
metti(DOC / "Due", **{"video.bin": grosso[:250000] + b"Z" + grosso[250001:], "altro.bin": grosso})
e = F.esegui({"azione": "confronta", "cartella": "Desktop/Uno", "con": "Documenti/Due"})
ver(e["diversi"] == ["video.bin"] and "UGUALI: 1 (altro.bin)" in e["testo"], "stesso peso, e cambia solo in mezzo: diversi", e["testo"])
vero, D.TEMPO_CONFRONTO = D.TEMPO_CONFRONTO, -1
t = F.esegui({"azione": "confronta", "cartella": "Desktop/Uno", "con": "Documenti/Due"})["testo"]
ver("UGUALI: 0." in t and ("Quasi di certo uguali" in t or "NON LO SO" in t), "finito il tempo non dice «uguali» di quello che non ha letto", t)
D.TEMPO_CONFRONTO = vero
lontano, D._lontano = D._lontano, lambda st: True
t = F.esegui({"azione": "confronta", "cartella": "Desktop/Uno", "con": "Documenti/Due"})["testo"]
ver("NON LO SO" in t and "OneDrive" in t, "quelli che stanno solo su OneDrive non si scaricano, e lo dice", t)
D._lontano = lontano

print("== ognuno nella sua sottocartella")
spartiti()
casa = foto(DOC / "Spartiti")
e = F.esegui({"azione": "copia", "cartella": "Desktop/Tablet", "in": "Documenti/Spartiti", "stesse_cartelle": True})
t, dopo = e["testo"], foto(DOC / "Spartiti")
ver({"Canti/alba.txt", "Prove/marzo/turni.txt", "elenco.txt"} <= set(dopo) and not any("(2)" in x for x in dopo), "tutta la cartella: ognuno al suo posto, e nessun «(2)»", sorted(dopo))
ver(all(dopo[k] == v for k, v in casa.items()), "quello che c'era non e' cambiato")
ver("NON copiati 1" in t and "- Organo/preludio.txt" in t and e["diversi"] == ["Organo/preludio.txt"], "il diverso lo dice, e non lo copia", t)
ver("in Documenti/Spartiti/Canti: «alba.txt»" in t and "in Documenti/Spartiti/Prove/marzo (cartella creata adesso): «turni.txt»" in t, "dice dove sta ognuno", t)
ver(all((DOC / "Spartiti" / f).is_file() for f in e["file"]), "«in» piu' il nome e' il posto vero", e["file"])
F.esegui({"azione": "annulla"})
ver(foto(DOC / "Spartiti") == casa and not (DOC / "Spartiti/Prove").exists(), "un solo «annulla» rimette tutto, cartelle nuove comprese", sorted(foto(DOC / "Spartiti")))

spartiti()
da = foto(SC / "Tablet")
F.esegui({"azione": "sposta", "cartella": "Desktop/Tablet", "file": ["Canti/alba.txt", "Prove/marzo/turni.txt", "Organo/preludio.txt"], "in": "Documenti/Spartiti", "stesse_cartelle": True})
ver((DOC / "Spartiti/Canti/alba.txt").is_file() and not (SC / "Tablet/Canti/alba.txt").exists() and (SC / "Tablet/Organo/preludio.txt").is_file(), "sposta: quello diverso resta dov'era")
F.esegui({"azione": "annulla"})
ver(foto(SC / "Tablet") == da, "   e «annulla» li riporta")

spartiti()
e = F.esegui({"azione": "copia", "cartella": "Desktop/Tablet", "file": ["Desktop/Tablet/Canti/alba.txt"], "in": "Documenti/Spartiti/Canti", "stesse_cartelle": True})
ver((DOC / "Spartiti/Canti/alba.txt").is_file() and not (DOC / "Spartiti/Canti/Canti").exists(), "«in» che ha gia' la sottocartella: non due volte", e["testo"])
e = F.esegui({"azione": "copia", "cartella": "Desktop/Tablet", "file": ["Canti"], "in": "Documenti/Spartiti", "stesse_cartelle": True})
ver(not e["quanti"] and "identici (2)" in e["testo"] and not (DOC / "Spartiti/Canti (2)").exists(), "una cartella intera che c'e' gia': niente «Canti (2)»", e["testo"])
metti(DOC / "Minuscole", **{"canti/x.txt": "1"})
F.esegui({"azione": "copia", "cartella": "Desktop/Tablet", "file": ["Canti/alba.txt"], "in": "Documenti/Minuscole", "stesse_cartelle": True})
ver([p.name for p in (DOC / "Minuscole").iterdir()] == ["canti"], "«canti» e «Canti» sono la stessa cartella")
pr = F.esegui({"azione": "copia", "cartella": "Desktop/Tablet", "file": ["elenco.txt"], "in": "Documenti/Spartiti", "stesse_cartelle": True, "prova": True})
ver(pr.get("prova") and not (DOC / "Spartiti/elenco.txt").exists(), "l'anteprima non copia niente", pr)
for a, nome in (({"cartella": "Desktop/Tablet", "file": ["Canti/alba.txt"]}, "senza «in»"), ({"cartella": "Desktop/Tablet/Canti", "file": ["Desktop/Tablet/elenco.txt"], "in": "Documenti/Spartiti"}, "un file che non sta in «cartella»")):
    e = F.esegui({"azione": "copia", "stesse_cartelle": True, **a})
    ver(not e.get("ok") and len(str(e.get("errore"))) > 30, f"{nome}: lo dice", e)

print("== la richiesta intera")
CHIEDE = ("Ho copiato sul desktop il tablet del coro, la cartella si chiama Tablet. Guarda che cosa c'è lì dentro che nella cartella Spartiti dei Documenti non ho, e copiamelo al suo posto, nella stessa sottocartella. "
          "Se qualcuno è diverso non sovrascriverlo, dimmi solo quali sono.")
ver('pc_file_leggi con {"azione": "confronta", "cartella": "Desktop/Tablet", "con": "Documenti/Spartiti"}' in pronti_file.pronte(CHIEDE), "il primo passo e' gia' scritto", pronti_file.pronte(CHIEDE))
PIATTA = {"azione": "copia", "file": [f"Desktop/Tablet/{x}" for x in ("Canti/alba.txt", "Canti/neve.txt", "Organo/preludio.txt", "Prove/marzo/turni.txt", "elenco.txt")], "cartella": "Desktop/Tablet", "in": "Documenti/Spartiti"}
spartiti()
_r, volte = jack(CHIEDE, [("pc_file_leggi", {"azione": "confronta", "cartella": "Desktop/Tablet", "con": "Documenti/Spartiti"})], [("pc_file_cambia", PIATTA)], "Ho copiato alba, turni ed elenco al loro posto. Diverso: preludio.txt, lo guardi tu.")
m, _t = lavoro_pc.richiesta([{"role": "system", "content": "Sei Jack."}, {"role": "user", "content": CHIEDE}], R.TOOLS_PC + R.TOOLS_SISTEMA, [])
ver('"azione": "confronta"' in m[-1]["content"], "   e all'AI arriva accanto alla richiesta", m[-1]["content"][-600:])
ver("MANCANO in Documenti/Spartiti" in str(volte[1]), "il confronto arriva all'AI", str(volte[1])[-700:])
ver({"Canti/alba.txt", "Prove/marzo/turni.txt", "elenco.txt"} <= set(foto(DOC / "Spartiti")) and not (DOC / "Spartiti/alba.txt").exists(), "tutti insieme in una cartella sola: l'app li mette al loro posto", sorted(foto(DOC / "Spartiti")))
ver((DOC / "Spartiti/Organo/preludio.txt").read_text() == "senza", "   e quello diverso resta com'era")

for a, nome in (({**PIATTA, "cartella": ""}, "senza «cartella»"), ({"azione": "copia", "cartella": "Desktop/Tablet/Canti", "file": ["alba.txt"], "in": "Documenti/Spartiti"}, "una sottocartella per volta, messa nella principale"),
                ({"azione": "copia", "file": ["Desktop/Tablet/Canti/alba.txt"], "in": "Documenti/Spartiti"}, "un file per volta")):
    spartiti()
    s = stato(CHIEDE)
    leggi(s, azione="confronta", cartella="Desktop/Tablet", con="Documenti/Spartiti")
    t = usa(s, **a)
    ver((DOC / "Spartiti/Canti/alba.txt").is_file() and not (DOC / "Spartiti/alba.txt").exists(), nome, t)
spartiti()
t = usa(stato("Copia alba e i turni del tablet tutti insieme nella cartella Spartiti dei Documenti"), **{**PIATTA, "file": PIATTA["file"][:1] + PIATTA["file"][3:4]})
ver((DOC / "Spartiti/alba.txt").is_file() and (DOC / "Spartiti/turni.txt").is_file(), "se non l'ha chiesto restano tutti insieme, come prima", t)

print("== un Jack di prima sul computer")
nuovo, D_al, F_az = pc_strumenti.VERSIONE, D.al_suo_posto, F.AZIONI.pop("confronta")
D.al_suo_posto = lambda a, copia: F.sposta({k: v for k, v in a.items() if k != "stesse_cartelle"}, copia)   # quel parametro non lo conosce
spartiti()
casa = foto(DOC / "Spartiti")
s = stato(CHIEDE, pc_utente=VECCHIO)
t = leggi(s, azione="confronta", cartella="Desktop/Tablet", con="Documenti/Spartiti")
ver("versione vecchia" in t and "elenca" in t, "il confronto non lo sa fare, e dice come si fa intanto", t)
t = usa(s, **PIATTA)
dopo = foto(DOC / "Spartiti")
ver(set(dopo) - set(casa) == {"Canti/alba.txt", "Prove/marzo/turni.txt", "elenco.txt"} and all(dopo[k] == v for k, v in casa.items()), "una chiamata per sottocartella: ognuno al suo posto, niente «(2)»", sorted(dopo))
ver("NON copiati 1" in t and "- Organo/preludio.txt" in t and "Canti/neve.txt" in t, "   il diverso e l'uguale li dice", t)
ver("3 volte" in t, "   e quante volte serve «annulla»", t)
t = usa(stato(CHIEDE, pc_utente=VECCHIO), azione="copia", cartella="Desktop/Tablet", file=["*"], **{"in": "Documenti/Spartiti"})
ver("elenca" in t.lower() and "Sottocartella" in t and not any("(2)" in x for x in os.listdir(DOC / "Spartiti")), "una cartella intera: dice come rifarla, e non fa doppioni", t)
spartiti()
t = usa(stato("Copia alba e i turni nella cartella Spartiti dei Documenti", pc_utente=VECCHIO), **{**PIATTA, "cartella": "", "file": PIATTA["file"][:1] + PIATTA["file"][3:4], "stesse_cartelle": True})
ver((DOC / "Spartiti/Canti/alba.txt").is_file() and (DOC / "Spartiti/Prove/marzo/turni.txt").is_file() and not (DOC / "Spartiti/Desktop").exists(), "lo chiede l'AI senza dire «cartella»: la trova l'app", t)
spartiti()
t = usa(stato("Copia alba e i turni nella cartella Spartiti dei Documenti", pc_utente=VECCHIO), **{**PIATTA, "file": PIATTA["file"][:1] + PIATTA["file"][3:4], "stesse_cartelle": "false"})
ver((DOC / "Spartiti/alba.txt").is_file() and (DOC / "Spartiti/turni.txt").is_file(), "«false» scritto fra virgolette e' no", t)
D.al_suo_posto, F.AZIONI["confronta"] = D_al, F_az

print("== la risposta")
spartiti()
s = stato(CHIEDE)
leggi(s, azione="confronta", cartella="Desktop/Tablet", con="Documenti/Spartiti")
ver("Organo/preludio.txt" in S.manca(s, "Ho copiato i file nelle stesse sottocartelle. Non ci sono file diversi."), "«non ci sono file diversi», e ce n'e' uno", S.manca(s, "Non ci sono file diversi."))
ver(not S.manca(s, "Diverso c'è solo preludio.txt nella cartella Organo: il più recente è quello del tablet."), "se lo dice va bene")
ver(not S.manca(stato("ciao"), "Ciao! Sono nella stessa sottocartella."), "senza confronti non dice niente")
s = stato("Copia questi due file del tablet nella cartella Spartiti")
usa(s, **{**PIATTA, "file": PIATTA["file"][:1] + PIATTA["file"][3:4]})
ver("tutti insieme in Documenti/Spartiti" in S.manca(s, "Fatto: li ho messi nelle stesse sottocartelle."), "«nelle stesse sottocartelle», e sono tutti insieme", S.manca(s, "Li ho messi nelle stesse sottocartelle."))
ver(not S.manca(s, "Fatto: sono nella cartella Spartiti."), "   se non lo dice va bene")

print("== le parole")
for x in ("copiamelo al suo posto, nella stessa sottocartella", "mettili ognuno nella sua sottocartella", "tienili nelle stesse cartelle", "copiali lasciandoli come sono messi adesso", "mantenendo la struttura", "copy them into the same subfolders"):
    ver(S.serve(x), x)
for x in ("mettili tutti nella stessa cartella", "copiali nei Documenti", "sposta le foto in una cartella per anno", "togli la riga e al suo posto metti la nuova", ""):
    ver(not S.serve(x), f"no: {x}")
for x, una, altra in (("Che cosa manca nella cartella Copia sul desktop rispetto alla cartella Ricette dei Documenti?", "Documenti/Ricette", "Desktop/Copia"),
                      ("Le cartelle Gite e Gite vecchie sul desktop sono uguali?", "Desktop/Gite", "Desktop/Gite vecchie"),
                      ("Dalla cartella Tablet che sta nei Download copiami nella cartella Spartiti dei Documenti solo quelli che non ho", "Download/Tablet", "Documenti/Spartiti"),
                      ("Confronta la cartella Coro e Banda dei Documenti con la cartella Coro del desktop", "Documenti/Coro e Banda", "Desktop/Coro"),
                      ("Ho il backup nella cartella Copia sul desktop: che cosa manca rispetto ai Documenti?", "Documenti", "Desktop/Copia"),
                      ("What's in the folder Camera in Downloads that I don't have in the folder Trips in Pictures?", "Download/Camera", "Immagini/Trips")):
    p = S.pronta(x)
    ver(f'"cartella": "{una}", "con": "{altra}"' in p, x, p)
for x in ("Nella cartella Bollette dei Documenti manca la bolletta di marzo, me la cerchi?", "Confronta il preventivo della cartella Casa dei Documenti con quello della cartella Lavori del desktop",
          "Copia la cartella Mare delle Immagini nella cartella Ricordi dei Documenti", "Come faccio a confrontare la cartella Uno e la cartella Due?", "Dividi la cartella Foto in una cartella per anno"):
    ver(not S.pronta(x), f"no: {x}", S.pronta(x))
ver(all(R._azione_dei_file(x, {}) == "confronta" for x in ("confronta", "confronto", "compara", "compare", "differenze", "diff")), "«compara», «differenze»: e' confronta")

print("== tutti insieme, o al suo posto: che cosa ha chiesto")
INSIEME = ("Copiami le foto che stanno nelle sottocartelle dei Download in Documenti/Tutte, tutte insieme, non nelle loro sottocartelle", "copiami le foto dei download in documenti tutte insieme non nelle loro sottocartelle",
           "mettile tutte in una cartella sola, senza le stesse sottocartelle", "mettili in un'unica cartella, le loro sottocartelle non mi servono", "non metterli nelle loro sottocartelle", "non voglio che le metti nelle stesse sottocartelle",
           "copiale senza tenere le stesse sottocartelle", "invece di metterli nelle loro sottocartelle mettili in Foto", "non mettere le foto nelle loro sottocartelle, mettile tutte insieme", "nelle stesse sottocartelle, anzi no: tutte insieme", "sì, ma mettili tutti insieme\nVuoi che li copi nelle stesse sottocartelle?", "copy them all together, not in their own subfolders")
for x in INSIEME:
    ver(not S.serve(x) and not S.serve(x, True), f"insieme: {x}")
for x in ("non tutti insieme, ognuno nella sua sottocartella", "non metterli tutti insieme: ognuno nella sua sottocartella", "non sovrascriverli e mettili nelle stesse sottocartelle", "non sovrascriverli, mettili nelle stesse sottocartelle",
          "quelli che non ho mettili nelle stesse sottocartelle", "senza sovrascrivere niente mettili nelle stesse sottocartelle", "invece di metterli in una cartella sola, tieni la stessa struttura", "la chiavetta ha tutto in una cartella sola, copiala nelle stesse sottocartelle",
          "le foto della gita che abbiamo fatto tutti insieme copiale nelle stesse sottocartelle", "copiali nelle stesse sottocartelle, non serve che mi chiedi niente", "mettili tutti insieme, anzi no: ognuno nella sua sottocartella", "no, ognuno nella sua sottocartella\nLi metto tutti insieme?", "copiameli nelle stesse sottocartelle, no?", "don't put them all together, keep the same folder structure"):
    ver(S.serve(x), f"ognuno nella sua: {x}")
SE_CONFRONTATE = ("I contratti di Rossi e Verdi: spostali nelle rispettive cartelle in Documenti", "sposta il logo vecchio in Archivio e copia al suo posto quello nuovo", "nelle sottocartelle dei Download ci sono i contratti: spostali nelle rispettive cartelle",
                  "i contratti sono sparsi nelle sottocartelle dei Download: mettili nelle loro cartelle", "prendi i moduli dalle sottocartelle dei Download e mettili ognuno nella sua cartella")
for x in SE_CONFRONTATE:
    ver(not S.serve(x) and S.serve(x, True), f"solo fra le due cartelle confrontate: {x}")
for x in ("copiali al loro posto, sottocartelle comprese", "copiali al loro posto, anche quelli nelle sottocartelle", "copia al suo posto, nella sottocartella giusta", "mettili nelle rispettive sottocartelle", "rimettili al loro posto nelle stesse cartelle"):
    ver(S.serve(x), f"parla di sottocartelle: {x}")

pulita()
metti(DOWN, **{"a/1.jpg": "1", "b/2.jpg": "2"})
s = stato(INSIEME[0])
usa(s, azione="copia", cartella="Download", file=["a/1.jpg", "b/2.jpg"], **{"in": "Documenti/Tutte"})
ver(sorted(foto(DOC)) == ["Tutte/1.jpg", "Tutte/2.jpg"], "«tutte insieme, non nelle loro sottocartelle»: insieme", sorted(foto(DOC)))
ver(not S.manca(s, "Le ho copiate in Tutte, tutte insieme e non nelle loro sottocartelle."), "   e la risposta che lo dice va bene", S.manca(s, "Le ho copiate in Tutte, tutte insieme e non nelle loro sottocartelle."))
ver(not S.manca(s, "Le ho prese dalle loro sottocartelle e messe in Tutte."), "   anche «prese dalle loro sottocartelle»")
bugia = S.manca(s, "Fatto: sono nelle loro sottocartelle.")
ver("come ha chiesto" in bugia and "annulla" not in bugia, "   se dice il contrario corregge le parole, non i file", bugia)

pulita()
metti(DOWN, **{"Posta/rossi contratto.pdf": "1", "Posta/verdi contratto.pdf": "2"})
s = stato("Nei Download, dentro Posta, ci sono i contratti di Rossi e Verdi: spostali nelle rispettive cartelle in Documenti")
for chi in ("Rossi", "Verdi"):
    (DOC / chi).mkdir()
    usa(s, azione="sposta", cartella="Download", file=[f"Posta/{chi.lower()} contratto.pdf"], **{"in": f"Documenti/{chi}"})
ver(sorted(foto(DOC)) == ["Rossi/rossi contratto.pdf", "Verdi/verdi contratto.pdf"], "«nelle rispettive cartelle»: non «Rossi/Posta»", sorted(foto(DOC)))

pulita()
metti(SC, **{"Sito/img/logo.png": "1", "Nuovo/logo.png": "2"})
s = stato("Nella cartella Sito sposta il logo vecchio in Archivio e copia al suo posto quello nuovo che sta in Nuovo")
usa(s, azione="sposta", cartella="Desktop/Sito", file=["img/logo.png"], **{"in": "Desktop/Archivio"})
usa(s, azione="copia", file=["Desktop/Nuovo/logo.png"], **{"in": "Desktop/Sito/img"})
ver(sorted(foto(SC)) == ["Archivio/logo.png", "Nuovo/logo.png", "Sito/img/logo.png"] and foto(SC)["Sito/img/logo.png"] == b"2", "«al suo posto quello nuovo»: non «Archivio/img»", sorted(foto(SC)))
ver(not S.manca(s, "Fatto: quello vecchio è in Archivio, e al suo posto c'è quello nuovo."), "   e «al suo posto» nella risposta non e' una bugia", S.manca(s, "Fatto: quello vecchio è in Archivio, e al suo posto c'è quello nuovo."))

spartiti()
s = stato("Guarda che cosa c'è nella cartella Tablet del desktop che nella cartella Spartiti dei Documenti non ho, e copiamelo al suo posto")
leggi(s, azione="confronta", cartella="Desktop/Tablet", con="Documenti/Spartiti")
usa(s, azione="copia", file=[str(SC / "Tablet/Canti/alba.txt"), str(SC / "Tablet/Prove/marzo/turni.txt")], **{"in": str(DOC / "Spartiti")})
ver({"Canti/alba.txt", "Prove/marzo/turni.txt"} <= set(foto(DOC / "Spartiti")), "fra le due confrontate basta «al suo posto», anche coi percorsi interi", sorted(foto(DOC / "Spartiti")))
ver(S._da_dove({"file": ["/home/io/Tablet/Canti/alba.txt", "/home/io/Tablet/Prove/marzo/turni.txt"]}) == "/home/io/Tablet" and S._da_dove({"file": [r"\\nas\foto\mare\a.jpg", r"\\nas\foto\neve\b.jpg"]}) == "//nas/foto"
    and S._sotto("/home/io/Foto/a.jpg", "/home/io/Foto/") == "a.jpg" and S._liscio("/Documenti/Lavoro") == "Documenti/Lavoro" and S._in_o_sotto("/home/io/Documents/Lavoro/x", "Documenti/Lavoro"), "e il «/» davanti non si perde (Mac e Linux)", S._da_dove({"file": ["/home/io/Tablet/Canti/alba.txt", "/home/io/Tablet/Prove/marzo/turni.txt"]}))
usa(s, azione="copia", cartella="Desktop/Tablet", file=["Organo/preludio.txt"], **{"in": "Documenti/Da guardare"})
ver((DOC / "Da guardare/preludio.txt").is_file(), "   ma non per un'altra cartella", sorted(foto(DOC)))

spartiti()
s, uno = stato("Copia alba nella cartella Spartiti, nella stessa sottocartella"), {"azione": "copia", "cartella": "Desktop/Tablet", "file": ["Canti/alba.txt"], "in": "Documenti/Spartiti", "stesse_cartelle": False}
usa(s, **uno)
ver((DOC / "Spartiti/Canti/alba.txt").is_file(), "l'ha chiesto l'utente, e l'AI dice «false»: la prima volta conta l'utente", sorted(foto(DOC)))
usa(s, azione="annulla")
usa(s, **uno)
ver((DOC / "Spartiti/alba.txt").is_file() and not (DOC / "Spartiti/Canti/alba.txt").exists(), "   se l'ha visto e lo rifa' uguale ha ragione lei", sorted(foto(DOC)))

print("== «in» ha gia' un pezzo della strada")
for cartella, file, dentro, atteso, nome in (
        ("Desktop/Chiavetta", ["Clienti/Rossi/x.pdf", "Clienti/y.pdf"], "Documenti/Lavoro/Clienti", ["Clienti/Rossi/x.pdf", "Clienti/y.pdf"], "due sottocartelle con lo stesso inizio"),
        ("Desktop/Chiavetta", ["Clienti/Rossi/x.pdf"], "Documenti/Lavoro/Clienti", ["Clienti/Rossi/x.pdf"], "una sola, piu' in fondo"),
        ("Desktop/Chiavetta", ["Clienti/Rossi/x.pdf"], "Documenti/Lavoro/Clienti/Rossi", ["Clienti/Rossi/x.pdf"], "una sola, tutta"),
        ("Desktop/Chiavetta", ["Clienti/Rossi/x.pdf", "Clienti/y.pdf"], "Documenti/Lavoro", ["Clienti/Rossi/x.pdf", "Clienti/y.pdf"], "la principale resta la principale"),
        ("Desktop/Chiavetta", ["Clienti/y.pdf", "z.txt"], "Documenti/Lavoro", ["Clienti/y.pdf", "z.txt"], "   anche con uno fuori dalle sottocartelle"),
        ("Desktop/Chiavetta/Clienti", ["Rossi/x.pdf", "y.pdf"], "Documenti/Lavoro/Clienti", ["Clienti/Rossi/x.pdf", "Clienti/y.pdf"], "«cartella» e' gia' la sottocartella"),
        ("Desktop/Chiavetta", ["Clienti/Rossi/x.pdf"], "Documenti/Lavoro/Rossi", ["Rossi/Clienti/Rossi/x.pdf"], "un nome uguale piu' in basso non c'entra"),
        ("Desktop/Chiavetta", ["Clienti/y.pdf", "Altri/w.txt"], "Documenti/Lavoro/Clienti", ["Clienti/Altri/w.txt", "Clienti/Clienti/y.pdf"], "se non vanno tutti di li' non si toglie niente")):
    for vecchio in (False, True):
        pulita()
        metti(SC / "Chiavetta", **{"Clienti/Rossi/x.pdf": "1", "Clienti/y.pdf": "22", "Altri/w.txt": "333", "z.txt": "4444"})
        (DOC / dentro.partition("/")[2]).mkdir(parents=True)
        a = {"azione": "copia", "cartella": cartella, "file": file, "in": dentro, "stesse_cartelle": True}
        if vecchio:   # un PC col programma di prima: le chiamate le divide il server
            for _s, c in S.divise(a):
                F.esegui(c)
        else:
            F.esegui(a)
        ver(sorted(foto(DOC / "Lavoro")) == atteso, nome + (" (Jack di prima)" if vecchio else ""), sorted(foto(DOC / "Lavoro")))
pulita()
metti(SC / "Chiavetta", **{"Lavoro/x.pdf": "1"})
metti(DOC / "Lavoro", **{"Lavoro/gia.pdf": "2"})
F.esegui({"azione": "copia", "cartella": "Desktop/Chiavetta", "file": ["Lavoro/x.pdf"], "in": "Documenti/Lavoro", "stesse_cartelle": True})
ver((DOC / "Lavoro/Lavoro/x.pdf").is_file(), "«Lavoro/Lavoro» c'e' davvero: e' quella", sorted(foto(DOC)))

print("== spostata una cartella intera non ne resta una vuota")


def albero(d):
    return sorted(p.relative_to(d).as_posix() + ("/" if p.is_dir() else "") for p in d.rglob("*"))


def sposta(file, cartella="Download", **altro):
    return F.esegui({"azione": "sposta", "cartella": cartella, **({"file": file} if file else {}), "in": "Documenti/Foto", "stesse_cartelle": True, **altro})


VACANZE = {"Vacanze/mare/a.jpg": "1", "Vacanze/b.jpg": "22", "conto.txt": "333"}
pulita()
metti(DOWN, **VACANZE)
prima = albero(DOWN)
e = sposta(["Vacanze"])
ver(albero(DOWN) == ["conto.txt"] and "Foto/Vacanze/mare/a.jpg" in foto(DOC), "via anche «Vacanze» e «Vacanze/mare»", albero(DOWN))
ver("rimaste vuote: «Vacanze»" in e["testo"], "   e lo dice", e["testo"])
F.esegui({"azione": "annulla"})
ver(albero(DOWN) == prima and not albero(DOC), "   «annulla» rimette tutto com'era", (albero(DOWN), albero(DOC)))
pr = sposta(["Vacanze"], prova=True)
e = sposta(["Vacanze"], come_prova=pr["come_prova"])
ver(albero(DOWN) == ["conto.txt"], "anche dopo averlo chiesto all'utente", albero(DOWN))

pulita()
metti(DOWN, **VACANZE, **{"Vacanze/monti/.nota": "x", "Vacanze/monti/c.jpg": "4444"})
(DOWN / "Vacanze/da riempire").mkdir()
prima = albero(DOWN)
e = sposta(["Vacanze"])
ver(albero(DOWN) == ["Vacanze/", "Vacanze/da riempire/", "Vacanze/monti/", "Vacanze/monti/.nota", "conto.txt"], "resta quella che era gia' vuota, e quella con dentro un file nascosto", albero(DOWN))
ver("resta «Download/Vacanze»" in e["testo"], "   e dice che la cartella c'e' ancora", e["testo"])
F.esegui({"azione": "annulla"})
ver(albero(DOWN) == prima, "   «annulla» anche qui", albero(DOWN))

pulita()
metti(DOWN, **VACANZE)
metti(DOC, **{"Foto/Vacanze/b.jpg": "un'altra"})
e = sposta(["Vacanze"])
ver(albero(DOWN) == ["Vacanze/", "Vacanze/b.jpg", "conto.txt"] and e["diversi"] == ["Vacanze/b.jpg"], "resta quella col file diverso, che non si e' spostato", albero(DOWN))

for file, cartella, atteso, nome in ((["Vacanze/mare/a.jpg"], "Download", ["Vacanze/", "Vacanze/b.jpg", "Vacanze/mare/", "conto.txt"], "un file detto per nome: la sua cartella resta"),
                                     (["a.jpg"], "Download/Vacanze/mare", ["Vacanze/", "Vacanze/b.jpg", "Vacanze/mare/", "conto.txt"], "   anche se e' quella di partenza"),
                                     (["*"], "Download/Vacanze", ["Vacanze/", "conto.txt"], "tutto quello che c'e' dentro: la cartella di partenza resta, quelle dentro no"),
                                     (None, "Download/Vacanze", ["Vacanze/", "conto.txt"], "   anche senza dire i file"),
                                     (["mare"], "Download/Vacanze", ["Vacanze/", "Vacanze/b.jpg", "conto.txt"], "una cartella dentro un'altra: via solo lei")):
    pulita()
    metti(DOWN, **VACANZE)
    prima = albero(DOWN)
    e = sposta(file, cartella)
    ver(albero(DOWN) == atteso, nome, (albero(DOWN), e))
    F.esegui({"azione": "annulla"})
    ver(albero(DOWN) == prima, "   e «annulla» la rimette", albero(DOWN))
pulita()
metti(DOWN, **VACANZE)
prima = albero(DOWN)
F.esegui({"azione": "copia", "cartella": "Download", "file": ["Vacanze"], "in": "Documenti/Foto", "stesse_cartelle": True})
ver(albero(DOWN) == prima, "chi copia non toglie niente", albero(DOWN))

print("== lo stesso modulo in due cartelle")
pulita()
metti(SC / "Chiavetta", **{"Rossi/modulo.docx": "modulo in bianco", "Verdi/modulo.docx": "modulo in bianco", "Verdi/lettera.txt": "cara"})
metti(DOC / "Lavoro", **{"Rossi/modulo.docx": "modulo in bianco"})
e = F.esegui({"azione": "confronta", "cartella": "Desktop/Chiavetta", "con": "Documenti/Lavoro"})
ver(sorted(e["mancano"]) == ["Verdi/lettera.txt", "Verdi/modulo.docx"], "quello di Rossi e' gia' al suo posto: quello di Verdi manca", e["testo"])
ver('"Verdi/modulo.docx"' in e["testo"].split("pc_file_cambia con")[1], "   e sta nella chiamata pronta", e["testo"])
for dentro_a, dentro_b, mancano, altrove, nome in (
        ({"fuga.txt": "la fuga"}, {"Archivio/fuga.txt": "la fuga"}, [], "fuga.txt → in Documenti/Lavoro e' Archivio/fuga.txt", "spostato in un'altra sottocartella: non manca"),
        ({"fuga.txt": "la fuga"}, {"fuga di Bach.txt": "la fuga"}, [], "fuga.txt → in Documenti/Lavoro e' fuga di Bach.txt", "cambiato nome: non manca"),
        ({"elenco.csv": "nuovo", "elenco vecchio.csv": "prima"}, {"elenco.csv": "prima"}, [], "elenco vecchio.csv → in Documenti/Lavoro e' elenco.csv", "quello di la' allo stesso posto e' diverso: fa ancora da gemello"),
        ({"a/uno.txt": "1", "b/uno.txt": "1"}, {"a/uno.txt": "1", "b/uno.txt": "1"}, [], "", "tutti e due al loro posto"),
        ({"a/uno.txt": "1", "b/uno.txt": "1"}, {"a/uno.txt": "1", "Archivio/uno.txt": "1"}, [], "b/uno.txt → in Documenti/Lavoro e' Archivio/uno.txt", "il secondo c'e', in Archivio"),
        ({"a/uno.txt": "1"}, {"a/uno.txt": "2"}, [], "", "diverso e basta")):
    pulita()
    metti(SC / "Chiavetta", **dentro_a)
    metti(DOC / "Lavoro", **dentro_b)
    e = F.esegui({"azione": "confronta", "cartella": "Desktop/Chiavetta", "con": "Documenti/Lavoro"})
    ver(e["mancano"] == mancano and (altrove in e["testo"] if altrove else "CI SONO GIA'" not in e["testo"]), nome, e["testo"])

print("== in quale delle due mancano")
CERTE = (
    ("copia nella cartella Spartiti i file della cartella Tablet che mancano", "la destinazione e' «nella», e «che mancano» parla dei file"),
    ("nella cartella Spartiti copiami i file della cartella Tablet che non ci sono", "la destinazione prima del verbo"),
    ("metti nella cartella Spartiti tutto quello che c'è nella cartella Tablet e che lì non c'è", "«li'» e' l'altra"),
    ("porta nella cartella Spartiti le foto della cartella Tablet che ancora non ho", "«che ancora non ho»"),
    ("confronta la cartella Spartiti con la cartella Tablet e copiami quelli che mancano nella prima", "«nella prima»"),
    ("copy to the folder Spartiti the files of the folder Tablet that are missing", "in inglese"),
    ("guarda cosa c'è nella cartella Tablet che non ho e copialo nella cartella Spartiti", "«che non ho», e poi dove"),
    ("dalla cartella Tablet prendi i file che non ho e mettili nella cartella Spartiti", "due verbi"),
    ("le foto della cartella Tablet che mancano le copi nella cartella Spartiti", "senza virgole, come a voce"),
    ("copiami nella cartella Spartiti i file della cartella Tablet che non ho, quelli che ci sono già nella cartella Spartiti lasciali stare", "con quelli da lasciare stare"),
    ("rispetto alla cartella Tablet cosa manca? guarda la cartella Spartiti", "«rispetto alla»"),
    ("quali foto della cartella Tablet non ho ancora copiato nella cartella Spartiti", "«non ho ancora copiato» vuol dire che mancano"))
for x, nome in CERTE:
    ver(S._verso(x) == ("Tablet", "Spartiti", True), f"{nome}: {x}", S._verso(x))
for x in ("copia i file della cartella Tablet che mancano nella cartella Spartiti", "copia dalla cartella Tablet alla cartella Spartiti quello che manca", "aggiungi alla cartella Spartiti i file che mancano dalla cartella Tablet",
          "nella cartella Tablet ci sono dei file che mancano nella cartella Spartiti copiali", "guarda la cartella Spartiti e dimmi che cosa manca rispetto alla cartella Tablet", "dalla cartella Spartiti mancano dei file che ci sono nella cartella Tablet, copiameli",
          "che cosa manca nella cartella Spartiti che c'è nella cartella Tablet? copialo", "copiami nella cartella Spartiti quelli che mancano e dimmi quali sono diversi nella cartella Tablet", "nella cartella Spartiti mancano dei file della cartella Tablet, aggiungili",
          "copy from the folder Tablet to the folder Spartiti whatever is missing"):
    ver(S._verso(x) == ("Tablet", "Spartiti", True), f"come prima: {x}", S._verso(x))
for x in ("copia i file della cartella Spartiti che mancano nella cartella Tablet", "fai il backup: copia nella cartella Tablet i file della cartella Spartiti che mancano", "porta dalla cartella Spartiti alla cartella Tablet quello che manca",
          "ho la cartella Tablet e la cartella Spartiti, copia nella prima quello che manca", "cosa manca nella cartella Tablet che c'è nella cartella Spartiti"):
    ver(S._verso(x) == ("Spartiti", "Tablet", True), f"nell'altro verso, se lo dice: {x}", S._verso(x))
for x in ("copia le foto nella cartella Tablet che mancano nella cartella Spartiti", "copia i file della cartella Tablet nella cartella Spartiti e quelli della cartella Spartiti nella cartella Tablet se mancano"):
    ver(S._coppia(x) == ("", "") and not S.pronta(x), f"due pezzi dicono il contrario: non si indovina: {x}", S._coppia(x))
for x in ("guarda la cartella Tablet e la cartella Spartiti e copia i file che mancano", "confronta la cartella Tablet con la cartella Spartiti e copiami quelli che mancano", "copiami in una cartella nuova i file della cartella Tablet che mancano nella cartella Spartiti",
          "la cartella Tablet e la cartella Spartiti sono uguali? se manca qualcosa copialo"):
    ver(S._verso(x) == ("Tablet", "Spartiti", False), f"si confrontano, ma dove copiare non e' detto: {x}", S._verso(x))
ver("chiedi dove" in S.pronta("confronta la cartella Tablet con la cartella Spartiti e copiami quelli che mancano"), "   e all'AI si dice di chiederlo")
ver("chiedi dove" not in S.pronta("confronta la cartella Tablet con la cartella Spartiti") and "gia' scritta nell'esito" in S.pronta(CERTE[0][0]), "   solo se c'e' da copiare, e solo nel dubbio")

for x in ("copia nella cartella Clienti tutti i file della cartella Offerte che non ho ancora mandato", "copia nella cartella Clienti le foto della cartella Offerte che non ho ancora stampato", "metti nella cartella Clienti le fatture della cartella Offerte che non ho pagato",
          "sposta nella cartella Clienti i file della cartella Offerte che non ho mai aperto", "copia nella cartella Clienti i contratti della cartella Offerte che mancano da firmare", "copia nella cartella Clienti i contratti della cartella Offerte a cui manca la firma",
          "copy to the folder Clienti the files of the folder Offerte that are not paid yet"):
    ver(not S.confronta(x) and not S.pronta(x), f"non e' un confronto: {x}", S.pronta(x))
for x in ("copia nella cartella Clienti i file della cartella Offerte che non ho ancora", "copia nella cartella Clienti i file della cartella Offerte che non ho ancora copiato", "copia nella cartella Clienti i file della cartella Offerte che non ci sono",
          "copia nella cartella Clienti le foto della cartella Offerte che mancano da copiare", "quali file della cartella Offerte non ho nella cartella Clienti", "che cosa c'è nella cartella Offerte che nella cartella Clienti non ho trovato", "dimmi quali mancano nella cartella Clienti rispetto alla cartella Offerte", "nella cartella Clienti mancano certificati, prendi tutti quelli della cartella Offerte", "copy to the folder Clienti the files of the folder Offerte that are not there"):
    ver('"cartella": "Offerte", "con": "Clienti"' in S.pronta(x), f"e questo si': {x}", S.pronta(x))
fine()
