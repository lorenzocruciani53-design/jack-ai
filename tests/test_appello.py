"""«Dimmi chi non me l'ha ancora mandata», e «se l'ha mandata due volte vale l'ultima»: nome per nome (1/1/2027)."""
import casa_finta
from casa_finta import DOC, DOWN, fine, jack, pulita, ver

from app import appello as A
from app import documenti
from app import nomi_da_dentro as N

CLASSI = {"2C": ["Abete Lina", "Borsa Ugo", "Cedri Ivo", "Duna Pia"], "2D": ["Cedri Ada", "Faro Elio", "Golfo Rina"]}
ELENCO = "Classe;Cognome;Nome\n" + "".join(f"{c};{n.replace(' ', ';')}\n" for c, x in CLASSI.items() for n in x)
FILE = {"tema.docx": ("Borsa Ugo", 3), "tema (1).docx": ("Borsa Ugo", 9), "cedri.docx": ("Cedri Ada", 4), "IVO.docx": ("Cedri Ivo", 5), "senza nome.docx": ("Golfo Rina", 6)}
di = {n: c for c, x in CLASSI.items() for n in x}
testo = lambda chi, g: f"{' '.join(reversed(chi.split()))}, classe {di[chi]}\nConsegnato il {g} dicembre 2026\nTema: il mio paese\nIl mio paese ha una piazza e un fiume."  # noqa: E731
CHIEDE = ("Insegno italiano. I ragazzi mi hanno mandato il tema, sono tutti nella cartella Temi, nei Download. Me li sposti in due cartelle, 2C e 2D, sempre lì dentro, e a ogni file dai come nome cognome e nome del ragazzo? "
          "L'elenco delle classi è elenco classi, nei Documenti. Se qualcuno me l'ha mandato due volte vale l'ultimo, il vecchio lascialo lì dov'è. E poi dimmi chi non me l'ha ancora mandato.")


def prepara():
    pulita()
    (DOWN / "Temi").mkdir(parents=True, exist_ok=True)
    for n, (chi, g) in FILE.items():
        (DOWN / "Temi" / n).write_bytes(documenti.crea("docx", "", [{"titolo": "", "testo": testo(chi, g)}])[1])
    (DOC / "elenco classi.csv").write_text(ELENCO, encoding="utf-8")


prepara()
LEGGE = [[("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/elenco classi.csv"]})], [("pc_file_leggi", {"azione": "elenca", "cartella": "Download/Temi"})]]
r, volte = jack(CHIEDE, *LEGGE, [("pc_file_cambia", {"azione": "rinomina", "cartella": "Download/Temi", "file": ["tema (1).docx", "cedri.docx", "IVO.docx", "senza nome.docx"], "nomi": ["Borsa Ugo.docx", "Cedri Ada.docx", "Cedri Ivo.docx", "Golfo Rina.docx"]})],
                [("pc_file_cambia", {"azione": "sposta", "cartella": "Download/Temi", "file": ["tema.docx", "Borsa Ugo.docx", "Cedri Ivo.docx"], "in": "Download/Temi/2C"})], [("pc_file_cambia", {"azione": "sposta", "cartella": "Download/Temi", "file": ["Cedri Ada.docx", "Golfo Rina.docx"], "in": "Download/Temi/2D"})],
                *["Ho messo i temi nelle cartelle 2C e 2D. Non l'ha ancora mandato Abete Lina."] * 4)
strumenti = [str(m["content"]) for m in volte[-1] if m.get("role") == "tool"]
li = sorted(str(p.relative_to(DOWN / "Temi")).replace("\\", "/") for p in (DOWN / "Temi").rglob("*") if p.is_file())
ver(li == sorted(["tema.docx", "2C/Borsa Ugo.docx", "2C/Cedri Ivo.docx", "2D/Cedri Ada.docx", "2D/Golfo Rina.docx"]), "ognuno al suo posto col suo nome, e il vecchio resta li'", (li, [x[:300] for x in strumenti]))
ver(any("MANCANO, 3: Abete Lina (2C), Duna Pia (2C), Faro Elio (2D)" in x for x in strumenti), "chi manca l'ha contato il programma", [x[-900:] for x in strumenti[:3]])
ver(all(n in r["reply"] for n in ("Abete Lina", "Duna Pia", "Faro Elio")), "e nella risposta ci sono tutti e tre", r["reply"])

prepara()
r, volte = jack("Chi è che manca? I temi sono nella cartella Temi dei Download, e l'elenco è elenco classi.csv nei Documenti.", *reversed(LEGGE), *["Mancano ancora:\n- Abete Lina\n- Borsa Ugo\n- Duna Pia\n- Faro Elio"] * 2, *["Mancano ancora:\n- Abete Lina\n- Duna Pia\n- Faro Elio"] * 2)
ver("Borsa" not in r["reply"] and "Faro Elio" in r["reply"] and "**Chi manca" not in r["reply"], "prima la cartella e poi l'elenco; chi l'ha mandato non si accusa", r["reply"])

# ---- i nomi di un elenco
ver([p["nome"] for p in A.persone(ELENCO)][:2] == ["Abete Lina", "Borsa Ugo"] and A.persone(ELENCO)[4]["gruppo"] == "2D", "una tabella con cognome, nome e classe")
ver([(p["nome"], p["gruppo"]) for p in A.persone("Squadra rossa\n- Lina Abete\n- Ugo Borsa\n\nSquadra blu:\n- Pia Duna\n- Elio Faro\n- Ada Cedri")] == [("Lina Abete", "Squadra rossa"), ("Ugo Borsa", "Squadra rossa"), ("Pia Duna", "Squadra blu"), ("Elio Faro", "Squadra blu"), ("Ada Cedri", "Squadra blu")], "un nome per riga, sotto al suo gruppo")
ver([p["nome"] for p in A.persone("| Socio | Telefono |\n| Lina Abete | 333 5550101 |\n| Ugo Borsa | 333 5550102 |\n| Totale | 2 |")] == ["Lina Abete", "Ugo Borsa"], "una tabella col nome intero")
for no in ("Cara Lina,\nci vediamo domani.\nUn abbraccio\nUgo", "Prodotto;Prezzo\nPane;2\nLatte;1", "", None, 12):
    ver(not A.persone(no), "non e' un elenco di persone", no)

# ---- di chi e' un file
gente = A.persone(ELENCO)
chi = lambda f, t="": ([p["nome"] for p in A.di_chi(f, t, gente)[0]], A.di_chi(f, t, gente)[1])  # noqa: E731
ver(chi("x.docx", "Cognome: Faro\nNome: Elio\nTema") == (["Faro Elio"], True) and chi("foto abete.jpg") == (["Abete Lina"], False) and chi("cedri.jpg") == ([], True) and chi("lina_abete_2c.jpg") == (["Abete Lina"], True), "dal testo, dal nome del file, e due Cedri non si indovinano",
    (chi("x.docx", "Cognome: Faro\nNome: Elio\nTema"), chi("foto abete.jpg"), chi("cedri.jpg"), chi("lina_abete_2c.jpg")))
ver(chi("tema.docx", "Lina Abete, 2C\n" + "Il mio paese. " * 60 + "Con Ugo Borsa e Pia Duna vado al fiume.") == (["Abete Lina"], True) and chi("elenco.txt", "\n".join(p["nome"] for p in gente)) == ([], True), "nel tema nomina gli amici; un elenco non e' di nessuno")

# ---- quando serve
for si in (CHIEDE, "chi manca?", "Dimmi chi non ha ancora consegnato il modulo", "mi dici chi è che non mi ha mandato la liberatoria?", "Who hasn't sent me the form yet?"):
    ver(A.serve(si), "serve", si)
for no in ("Chi viene a cena?", "Non ho mandato la mail", "Dimmi chi ha vinto", "Manca il pane", "chi non ha il telefono segnalo a parte", None):
    ver(not A.serve(no), "non serve", no)

# ---- «vale l'ultima»
T = {n: testo(c, g) for n, (c, g) in FILE.items()}
f = N.forma(CHIEDE)
e = N.componi(f, list(T), T, CHIEDE, {(n, "cognome"): "Borsa" for n in ("tema.docx", "tema (1).docx")})
ver(e["nomi"].get("tema (1).docx") == "Borsa Ugo.docx" and "tema.docx" not in e["nomi"] and e["restano"]["tema.docx"][0] == "vecchio", "il nome lo prende l'ultimo, il vecchio resta col suo", (e["nomi"], e["restano"]))
for frase, a in (("Rinominali con cognome e nome, e se sono due uguali a quello più recente aggiungi bis", "recente"), ("Rinominali con cognome e nome. Se ce n'è due della stessa persona tieni l'ultima", "ultimo"), ("Rinominali con cognome e nome", None)):
    ver(((N.forma(frase) or {}).get("doppi") or {"a": None})["a"] == a, "la regola dei doppioni", frase)
ver(N.senza_le_vecchie({"versioni_vecchie": {"download/temi": {"tema.docx": "x"}}}, {"azione": "sposta", "cartella": "Download/Temi", "file": ["tema.docx"], "in": "Z"})[2].startswith("NON SPOSTATO"), "solo il vecchio: non si sposta")
# ---- il ricontrollo dell'1/1 sera
from app import appello as P2  # noqa: E402

TEMA = lambda n, altro="": f"{n}\nTema: il mio paese\nIl mio paese ha una piazza e un fiume.{altro}"  # noqa: E731
CLASSI = "Classe;Cognome;Nome\n2C;Abete;Lina\n2C;Borsa;Ugo\n2C;Cedri;Ivo\n2C;Duna;Pia\n2D;Faro;Elio\n"


def conta(file, elenco=CLASSI, chiede="Dimmi chi non me l'ha ancora mandato", altri=None, dentro=None):
    s = {"documenti_letti": {"Documenti/elenco.csv": elenco, **(altri or {}), **{f"Download/Temi/{n}": t for n, t in file.items()}}}
    P2.ricorda(s, "Download/Temi", list(file), dentro)
    return P2.nota(s, chiede), s


CINQUE = {"a.docx": TEMA("Lina Abete"), "b.docx": TEMA("Ugo Borsa"), "c.docx": TEMA("Ivo Cedri"), "d.docx": TEMA("Pia Duna"), "e.docx": TEMA("Elio Faro")}
senza = lambda *n: {k: v for k, v in CINQUE.items() if k not in n}  # noqa: E731
n, _ = conta({**senza("b.docx"), "a.docx": TEMA("Lina Abete", " La domenica gioco a pallone con Ugo Borsa.")})
ver("MANCANO, 1: Borsa Ugo (2C)." in n, "un amico nominato nel tema non l'ha mandato", n)
n, _ = conta({**senza("b.docx", "a.docx"), "ab.docx": TEMA("Lavoro di Lina Abete e Ugo Borsa")})
ver("CI SONO TUTTI" in n, "un lavoro fatto in due vale per tutti e due", n)
n, _ = conta({**senza("b.docx"), "b.docx": TEMA("Compito di Ugo")})
ver("MANCANO, 1: Borsa Ugo" in n and "In «b.docx» non c'e' il nome intero" in n, "firmato solo Ugo: si dice il file", n)
n, _ = conta({**senza("b.docx"), "b.docx": TEMA("Ugo D' Amico")}, CLASSI.replace("Abete;Lina", "Abete;Lina Maria").replace("Borsa;Ugo", "D'Amico;Ugo"))
ver("CI SONO TUTTI" in n, "il secondo nome, e l'apostrofo staccato", n)
DUE_FOGLI = "[Foglio: 2C]\nCognome | Nome\nAbete | Lina\nBorsa | Ugo\nCedri | Ivo\n[Foglio: 2D]\nCognome | Nome\nDuna | Pia\nFaro | Elio"
n, _ = conta(CINQUE, DUE_FOGLI)
ver("CI SONO TUTTI" in n and "Duna Pia (2D)" in n and "Cognome Nome" not in n, "un foglio per classe: i titoli non sono persone", n)
ver([(p["nome"], p["gruppo"]) for p in P2.persone("Scuola Media Verdolini\nSquadra Rossa\nLina Abete\nUgo Borsa\nSquadra Blu\nIvo Cedri\nPia Duna")] == [("Lina Abete", "Squadra Rossa"), ("Ugo Borsa", "Squadra Rossa"), ("Ivo Cedri", "Squadra Blu"), ("Pia Duna", "Squadra Blu")], "la scuola no, la squadra e' il gruppo")
for testo, quanti in (("Nome;Telefono\nLina Abete;333\nUgo Borsa;334\nIvo Cedri;335\nPia Duna;336", 4), ("Allievo;Classe\nAbete Lina;2C\nBorsa Ugo;2C", 2), ("Abete Lina 2C\nBorsa Ugo 2C\nCedri Ivo 2D\nDuna Pia 2D", 4), ("Cognome alunno;Nome alunno\nAbete;Lina\nBorsa;Ugo", 2),
                      ("Nome;Prezzo\nPane;2\nLatte;1\nUova;3\nBurro;2", 0)):
    ver(len(P2.persone(testo)) == quanti, "l'elenco in un'altra forma", (testo[:30], P2.persone(testo)))
n, _ = conta(senza("d.docx"), altri={"Documenti/elenco 2D.csv": "Classe;Cognome;Nome\n2D;Lago;Zoe\n2D;Monte;Elio"})
ver("MANCANO, 3: Duna Pia (2C), Lago Zoe (2D), Monte Elio (2D)" in n and "«elenco 2D.csv»" in n, "due elenchi con le stesse colonne sono uno", n)
n, _ = conta(CINQUE, CLASSI + "2D;Abete;Lina\n")
ver("MANCANO, 2: Abete Lina (2C), Abete Lina (2D)" in n and "In «a.docx»" in n, "due Lina Abete e un file solo: non si sa quale", n)
n, _ = conta({**CINQUE, "a.docx": TEMA("Lina Abete, 2D")}, CLASSI + "2D;Abete;Lina\n")
ver("MANCANO, 1: Abete Lina (2C)" in n, "lo dice la classe, se l'ha scritta", n)
n, _ = conta(senza("d.docx"), dentro={"2D": 3})
ver("Non ho guardato nelle cartelle li' dentro: «2D» (3 file)" in n, "le cartelle dentro non guardate si dicono", n)
ver(P2.sottocartelle("PC1: Download/Temi: 1 cartella, 3 file.\n- 2D/ (3 file)\n- a.docx — 3 KB") == {"2D": 3}, "le cartelle dell'elenco")
_, s = conta({k: v for k, v in CINQUE.items() if k not in ("a.docx", "d.docx")})
for giusta in ("Ecco chi manca e chi c'è:\n- Abete Lina: manca\n- Duna Pia: manca\n- Borsa Ugo: consegnato\n- Cedri Ivo: consegnato", "Mancano Abete Lina e Duna Pia: Borsa Ugo l'ha mandato due volte.", "Non manca più Borsa Ugo. Restano Abete Lina e Duna Pia.",
               "Mancano Abete Lina e Duna Pia, Borsa Ugo e Cedri Ivo l'hanno mandato.", "Non l'hanno mandato Abete Lina e Duna Pia (Borsa Ugo e Cedri Ivo sì).", "Mancano in due: Abete Lina e Duna Pia. Il tema di Borsa Ugo c'è, ma manca la data.",
               "Mancano Abete Lina e Duna Pia. Manca la classe di Borsa Ugo, l'ho lasciato fuori.", "| Nome | Chi manca |\n|---|---|\n| Abete Lina | manca |\n| Duna Pia | manca |\n| Borsa Ugo | sì |"):
    s["appello"].pop("ricordato", None)
    ver(not P2.manca(s, giusta) and P2.aggiungi(s, giusta) == giusta, "una risposta giusta non si tocca", (giusta, P2.manca(s, giusta), P2.aggiungi(s, giusta)))
for storta in ("Mancano: Abete Lina, Duna Pia e Borsa Ugo.", "Chi manca:\n- Abete Lina\n- Duna Pia\n- Borsa Ugo"):
    s["appello"].pop("ricordato", None)
    ver("Borsa Ugo" in P2.manca(s, storta), "e una sbagliata si'", storta)
for chiede in ("Quali ragazzi non hanno ancora consegnato il tema?", "Fammi la lista di quelli che non hanno mandato il certificato", "Chi deve ancora consegnare?", "Dimmi quali mancano", "Who's still missing?", "C'è qualcuno che non ha consegnato?", "Hanno consegnato tutti?",
               "Controlla se ci sono tutti e dimmi i nomi di quelli che mancano", "Dimmi chi ancora mi deve mandare la liberatoria", "Which students haven't submitted yet?"):
    ver(P2.serve(chiede), "chiesto in un altro modo", chiede)
ver(not any(P2.serve(x) for x in ("Chi deve portare il dolce sabato?", "Quali sono i mesi più caldi?", "Chi ha mandato il file?", "Ho consegnato tutto", "Chi deve pagare di più?")), "e queste no")
for chiede in ("A chi devo sollecitare la scheda? L'elenco è in iscritti.xlsx, le schede nella cartella schede", "A chi devo ancora ricordare di consegnare il modulo?"):   # 2/1/2027
    ver(P2.serve(chiede), "chiesto in un altro modo ancora", chiede)
ver(not any(P2.serve(x) for x in ("A chi devo chiedere il permesso?", "A chi devo mandare la scheda?", "A chi posso ricordare questa storia?")), "e queste nemmeno")
fine()
