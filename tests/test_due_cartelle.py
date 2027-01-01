"""Due cartelle a confronto, e i file copiati ognuno nella sua sottocartella (1/1/2027). Con un'AI vera erano finiti tutti nella cartella principale, e la risposta diceva «nelle stesse sottocartelle» e «non ci sono
file diversi». Cartelle vere in un posto temporaneo; niente rete, niente AI, niente Cestino vero."""
import os
import time
import unicodedata

from casa_finta import DOC, F, R, SC, fine, jack, leggi, pc_strumenti, pulita, stato, usa, ver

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
fine()
