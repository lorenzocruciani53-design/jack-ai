"""Un file finito nella cartella sbagliata lo rimette l'app, quando sa di sicuro dove va: «vecchio programma diritto.pdf» era in «Diritto privato», e lo si scriveva soltanto in fondo alla risposta (app/in_ordine.py, 26/12/2026)."""
from casa_finta import R, SC, fine, jack, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

from app import fine_lavoro
from app import in_ordine as O

SPA = ("Nella cartella Vivaio, sul desktop, metti le foto in Foto, i PDF in Carte e i fogli Excel in Conti. Se però nel nome c'è scritto vecchio va in Vecchi, di qualunque tipo sia. Il file orari.pdf non toccarlo.")
ROBA = {"ulivi.jpg": "Foto", "serra.png": "Foto", "vecchio vialetto.jpg": "Vecchi", "listino bulbi.pdf": "Carte", "listino vecchio.pdf": "Vecchi", "vecchio semine.xlsx": "Vecchi", "semine 2026.xlsx": "Conti", "orari.pdf": "RESTA", "note.txt": "RESTA"}
VIVAIO = "Desktop/Vivaio"
GUARDA = [("pc_file_leggi", {"azione": "elenca", "cartella": VIVAIO})]


def cartella(nome="Vivaio", file=ROBA):
    pulita()
    d = SC / nome
    d.mkdir(parents=True)
    for n in file:
        (d / n).write_text("x", encoding="utf-8")
    return d


def com_e(d):
    return {f.name: (f.parent.name if f.parent != d else "RESTA") for f in d.rglob("*") if f.is_file()}


def sposta(s, file, dove, da=VIVAIO, volte=1):
    for _ in range(volte):
        r = usa(s, "pc_file_cambia", azione="sposta", cartella=da, file=file, **{"in": dove})
    return r


def guardata(frase=SPA, dove=VIVAIO, **altro):
    s = stato(frase, **altro)
    usa(s, "pc_file_leggi", azione="elenca", cartella=dove)
    return s


def chiude(s, detto="Fatto, ho messo tutto in ordine."):
    """Quello che fa l'app da sola quando l'AI sta per chiudere."""
    fatte = []
    for _ in range(6):
        nota = fine_lavoro.manca(s, detto)
        c = R.al_posto_suo.chiamata(s, nota, detto)
        if not c:
            return fatte, nota
        for x in R.al_posto_suo.messaggio(s, c)["tool_calls"]:
            import json
            a = json.loads(x["function"]["arguments"])
            fatte.append(a)
            usa(s, x["function"]["name"], **a)
    return fatte, "troppi giri"


TUTTI = [(["ulivi.jpg", "serra.png"], "Foto"), (["listino bulbi.pdf"], "Carte"), (["semine 2026.xlsx"], "Conti"), (["vecchio vialetto.jpg", "vecchio semine.xlsx"], "Vecchi")]

# ---- non ne manca nessuno, e uno e' nel posto sbagliato: lo rimette l'app
d = cartella()
s = guardata()
for ff, c in TUTTI:
    sposta(s, ff, f"{VIVAIO}/{c}")
r = sposta(s, ["listino vecchio.pdf"], f"{VIVAIO}/Carte")
ver("NON SPOSTATO" in r and "«listino vecchio.pdf» va in «Vecchi»" in r, "la prima volta si ferma", r)
sposta(s, ["listino vecchio.pdf"], f"{VIVAIO}/Carte")
ver(com_e(d)["listino vecchio.pdf"] == "Carte", "rifatta uguale passa", com_e(d))
fatte, nota = chiude(s)
ver(com_e(d) == ROBA and len(fatte) == 1 and fatte[0]["file"] == [f"{VIVAIO}/Carte/listino vecchio.pdf"], "quando sta per chiudere lo rimette l'app, e solo quello", (com_e(d), fatte))
ver(not O.verita(s), "e in fondo non c'e' niente da dire", O.verita(s))

# ---- due in due posti sbagliati: tutti e due in un giro solo
d = cartella()
s = guardata()
for ff, c in TUTTI[:3]:
    sposta(s, ff, f"{VIVAIO}/{c}")
sposta(s, ["vecchio vialetto.jpg"], f"{VIVAIO}/Foto", volte=2)
sposta(s, ["vecchio semine.xlsx"], f"{VIVAIO}/Conti", volte=2)
sposta(s, ["listino vecchio.pdf"], f"{VIVAIO}/Vecchi")
fatte, nota = chiude(s)
ver(com_e(d) == ROBA and s.get("dall_app", 0) == 1, "due file, due cartelle sbagliate, un giro", (com_e(d), fatte, s.get("dall_app")))

# ---- l'AI li rimette dov'erano dopo che l'app li ha gia' sistemati: non si litiga, si dice
sposta(s, ["vecchio vialetto.jpg"], f"{VIVAIO}/Foto", da=f"{VIVAIO}/Vecchi", volte=2)
ver(com_e(d)["vecchio vialetto.jpg"] == "Foto", "ci ha insistito", com_e(d))
fatte, nota = chiude(s)
ver(com_e(d)["vecchio vialetto.jpg"] in ("Foto", "Vecchi") and nota != "troppi giri" and (com_e(d) == ROBA or "vecchio vialetto.jpg" in O.verita(s)), "o e' al suo posto o lo si dice, senza girare a vuoto", (com_e(d), fatte, O.verita(s)))

# ---- quello che non voleva toccato torna dov'era
d = cartella()
s = guardata()
for ff, c in [*TUTTI, (["listino vecchio.pdf"], "Vecchi")]:
    sposta(s, ff, f"{VIVAIO}/{c}")
sposta(s, ["orari.pdf"], f"{VIVAIO}/Carte", volte=2)
ver(com_e(d)["orari.pdf"] == "Carte", "l'ha spostato lo stesso", com_e(d))
chiude(s)
ver(com_e(d) == ROBA, "«orari.pdf non toccarlo»: torna dov'era", com_e(d))

# ---- da dove l'ha messo l'app non lo porta via nessuno, la prima volta
d = cartella()
s = guardata()
for c in R.al_posto_suo.messaggio(s, R.al_posto_suo.subito(s))["tool_calls"]:
    import json
    usa(s, c["function"]["name"], **json.loads(c["function"]["arguments"]))
ver(com_e(d) == ROBA, "li ha divisi l'app", com_e(d))
for a in ({"cartella": f"{VIVAIO}/Vecchi", "file": ["listino vecchio.pdf"], "in": f"{VIVAIO}/Carte"}, {"file": [f"{VIVAIO}/Vecchi/vecchio semine.xlsx"], "in": f"{VIVAIO}/Conti"}, {"cartella": f"{VIVAIO}/Vecchi", "file": ["*.jpg"], "in": f"{VIVAIO}/Foto"},
          {"cartella": f"{VIVAIO}/Foto", "file": ["ulivi.jpg"], "in": VIVAIO}):
    r = usa(s, "pc_file_cambia", azione="sposta", **a)
    ver("NON SPOSTATO: questi sono gia' al loro posto" in r and com_e(d) == ROBA, f"resta dov'e': {a}", (r, com_e(d)))
# in una sottocartella si', e alla fine non si dice che e' sbagliato
r = usa(s, "pc_file_cambia", azione="sposta", cartella=f"{VIVAIO}/Foto", file=["ulivi.jpg", "serra.png"], **{"in": f"{VIVAIO}/Foto/2026"})
ver((d / "Foto" / "2026" / "ulivi.jpg").exists() and not O.manca(s, "Fatto.") and not O.verita(s) and not O.da_rimettere(s), "«e dentro Foto dividile per anno»: va bene", (r, O.manca(s, "Fatto.")))
# e uno che non c'entra si puo' spostare
r = usa(s, "pc_file_cambia", azione="sposta", cartella=VIVAIO, file=["note.txt"], **{"in": f"{VIVAIO}/Appunti"})
ver((d / "Appunti" / "note.txt").exists(), "di quello che resta decide l'AI", r)

# ---- quando la cartella giusta non e' sicura: «corso.pdf» l'app l'avrebbe messo in Carte, ma puo' essere un attestato
SEGRE = "Nella cartella Vivaio, sul desktop, metti gli attestati in Attestati, i PDF in Carte e le foto in Foto."
d = cartella(file={"attestato bonsai.pdf": 1, "corso.pdf": 1, "gruppo.jpg": 1, "listino.pdf": 1})
s = guardata(SEGRE)
ver("corso.pdf" not in s["in_ordine"]["sicuri"], "non e' sicuro", s["in_ordine"])
for ff, c in ((["attestato bonsai.pdf", "corso.pdf"], "Attestati"), (["gruppo.jpg"], "Foto"), (["listino.pdf"], "Carte")):
    sposta(s, ff, f"{VIVAIO}/{c}", volte=2)
fatte, nota = chiude(s)
ver(com_e(d)["corso.pdf"] == "Attestati" and not fatte and not O.verita(s), "ha deciso l'AI, e non le si dice che ha sbagliato", (com_e(d), fatte, nota, O.verita(s)))
# in una cartella che non ha chiesto nessuno: non lo sposta l'app, ma si dice
d = cartella(file={"attestato bonsai.pdf": 1, "corso.pdf": 1, "gruppo.jpg": 1, "listino.pdf": 1})
s = guardata(SEGRE)
for ff, c in ((["attestato bonsai.pdf"], "Attestati"), (["corso.pdf"], "Lezioni"), (["gruppo.jpg"], "Foto"), (["listino.pdf"], "Carte")):
    sposta(s, ff, f"{VIVAIO}/{c}", volte=2)
fatte, nota = chiude(s)
ver(com_e(d)["corso.pdf"] == "Lezioni" and not fatte and "corso.pdf" in O.verita(s), "«Lezioni» non l'ha chiesta nessuno, ma l'app non e' sicura: lo dice soltanto", (com_e(d), fatte, O.verita(s)))

# ---- finito fuori di li': forse ci doveva andare
d = cartella()
s = guardata(SPA + " Poi le foto spostale sul desktop.")
for ff, c in [*TUTTI, (["listino vecchio.pdf"], "Vecchi")]:
    sposta(s, ff, f"{VIVAIO}/{c}", volte=2)
sposta(s, ["ulivi.jpg", "serra.png"], "Desktop", da=f"{VIVAIO}/Foto", volte=2)
ver((SC / "ulivi.jpg").exists() and not any("ulivi" in str(a) for _n, a in O.da_rimettere(s)), "sul Desktop, dopo: l'app non le riporta indietro", O.da_rimettere(s))

# ---- la richiesta intera: l'app ha gia' diviso, e l'AI insiste a metterne uno altrove
d = cartella()
male = [("pc_file_cambia", {"azione": "sposta", "cartella": f"{VIVAIO}/Vecchi", "file": ["listino vecchio.pdf"], "in": f"{VIVAIO}/Carte"})]
r, volte = jack(SPA, GUARDA, male, male, "Ho messo tutto in ordine: 2 file in Foto, 2 in Carte, 1 in Conti, 2 in Vecchi.", "Ho messo tutto in ordine: 2 file in Foto, 1 in Carte, 1 in Conti e 3 in Vecchi. orari.pdf non l'ho toccato, note.txt è rimasto lì.")
ver(com_e(d) == ROBA and "Attenzione" not in r["reply"], "alla fine e' al suo posto, e non c'e' nessun avviso", (com_e(d), r["reply"]))

fine()
