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
fine()
