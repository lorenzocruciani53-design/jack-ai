"""«Cartellini» cercato fra le icone del desktop, poi aperto in una finestra, e trenta clic su «New» senza un file (26/12/2026). Il computer finto ha il desktop davanti; i file sono veri."""
import casa_finta as c
from app import ai_router as R, cartella_aperta as f, collegamento_pc, strumento_giusto as s

ver, apri = c.ver, []
FINESTRA = "\n\nAdesso, finestra «{} - File Explorer» (usa questi numeri con pc_clicca_elemento):\n1. testo: 2 items\n2. scelta: Details (scelta)\n3. pulsante: New\n(Tabella, colonne: Name | Date modified)\n4. voce di elenco: mare d'inverno"


async def computer(utente, pc, azione, a=None, attesa=0, **k):
    if azione == "schermo_elementi":
        apri.append(("elementi", (a or {}).get("cerca")))
        return {"ok": False, "errore": f"In «Program Manager» non c'e' niente con «{a['cerca']}» (i numeri dell'ultimo elenco valgono ancora): se c'e' un avviso davanti chiudilo prima."} if (a or {}).get("cerca") else {"ok": True, "testo": "Finestra «Program Manager».\n1. voce di elenco: Cestino"}
    if azione == "schermo_apri":
        apri.append(("apri", a.get("cosa")))
        dove = c.DOC / "Mostra" / "Cartellini"
        return {"ok": True, "testo": f"Aperto Documenti/Mostra/Cartellini ({dove})." + FINESTRA.format("Cartellini")}
    if azione.startswith("schermo"):
        return {"ok": True, "testo": ""}
    return await c._chiedi(utente, pc, azione, a, attesa)


def casa():
    c.pulita()
    apri.clear()
    (c.DOC / "Mostra" / "Cartellini").mkdir(parents=True)
    (c.DOC / "Mostra" / "opere.txt").write_text("Il cortile | Aldo Renzi | acquerello | 30 x 40 cm", encoding="utf-8")
    (c.DOC / "Mostra" / "Cartellini" / "mare d'inverno.txt").write_text("Mare d'inverno\nLivia Sarti\nolio su tela\n50 x 70 cm", encoding="utf-8")


CHIESTO = "Per la mostra mi servono i cartellini da mettere sotto ai quadri: l'elenco e' in opere.txt, quelli gia' fatti sono in Cartellini"
collegamento_pc.chiedi = computer
casa()
r, volte = c.jack(CHIESTO, [("pc_elementi", {"cerca": "Cartellini"})], [("pc_apri", {"cosa": "Cartellini"})],
                  [("pc_file_cambia", {"azione": "scrivi", "file": ["Il cortile.txt"], "cartella": '["Cartellini"]', "testo": "Il cortile\nAldo Renzi\nacquerello\n30 x 40 cm"})], "Fatto: il cartellino «Il cortile» e' in Documenti/Mostra/Cartellini.")
esiti = [m["content"] for m in volte[-1] if m["role"] == "tool"]
trovata = next((x for x in esiti if "Program Manager" in x), "")
aperta = next((x for x in esiti if x.startswith("Aperto")), "")
ver("sta fra i file dell'utente" in trovata and "Documenti/Mostra/Cartellini" in trovata, "sul desktop non c'e': Jack la trova subito fra i file", trovata)
ver("mare d'inverno.txt" in aperta and "pc_file_cambia" in aperta and "Details" not in aperta and "pulsante: New" not in aperta, "aperta la cartella, si vedono i file e non i pulsanti della finestra", aperta)
nuovo = c.DOC / "Mostra" / "Cartellini" / "Il cortile.txt"
ver(nuovo.exists() and nuovo.read_text("utf-8").split("\n")[0].strip() == "Il cortile", "e il cartellino nasce li' dentro, anche con la cartella fra parentesi quadre", esiti[-1][:400])

import asyncio  # noqa: E402


def coi_file(esito, chiesto="mettimi a posto i cartellini", risponde="PC1: Documenti/X (C:\\X): 0 cartelle, 1 file.\n- a.txt — 6 byte"):
    visti = []

    async def guarda(a):
        visti.append(a)
        return risponde
    return asyncio.run(f.coi_file(esito, chiesto, guarda)), visti


APERTO = "Aperto Documenti/X (C:\\Users\\m\\Documents\\X)." + FINESTRA.format("X")
for che, esito, chiesto, risponde, cambia in (
        ("una cartella", APERTO, "metti a posto", None, True), ("un documento", "Aperto Documenti/x.docx (C:\\Users\\m\\Documents\\x.docx)." + FINESTRA.format("x"), "leggilo", None, False),
        ("una cartella con un punto nel nome", APERTO.replace("/X", "/Fatture.2024"), "metti a posto", None, True), ("un programma", "Aperto calc." + FINESTRA.format("calc"), "x", None, False),
        ("vuole proprio la finestra", APERTO, "apri la cartella X e trascina il file sul desktop", None, False), ("non si lascia leggere", APERTO, "metti a posto", "Errore: Documenti/X non c'e'.", False),
        ("sul Mac", "Aperto Documenti/X (/Users/m/Documents/X (vecchia)).", "metti a posto", None, True), ("non si e' aperto", "Errore: Non riesco ad aprire «X»", "x", None, False)):
    usciti, visti = coi_file(esito, chiesto, *([risponde] if risponde else []))
    ver(("a.txt" in usciti and "Details" not in usciti) == cambia and (cambia or usciti == esito), f"pc_apri, {che}", usciti)
ver("QUESTO COMPUTER: Windows 11" in coi_file(APERTO + "\n\nQUESTO COMPUTER: Windows 11.")[0], "quello che viene dopo l'elenco della finestra resta")


def fra(esito, cercato, intera, risponde="PC1: Trovati 1 con «Cartellini» in Desktop:\n- Documenti/Mostra/Cartellini/"):
    async def guarda(a):
        return risponde
    return asyncio.run(f.fra_i_file(esito, cercato, intera, guarda))


NO = "Errore: In «{}» non c'e' niente con «Cartellini» (i numeri dell'ultimo elenco valgono ancora)"
for che, usciti, serve in (("sul desktop", fra(NO.format("Program Manager"), "Cartellini", CHIESTO), True), ("in una finestra di cartelle", fra(NO.format("Mostra - Esplora file"), "cartellini", CHIESTO), True), ("in un programma", fra(NO.format("Gestionale Verdolini"), "Cartellini", CHIESTO), False),
                           ("una parola che l'utente non ha detto", fra(NO.format("Program Manager"), "Titolo", CHIESTO), False), ("non c'e' nemmeno li'", fra(NO.format("Program Manager"), "Cartellini", CHIESTO, "PC1: Nessun file con «Cartellini» nel nome"), False),
                           ("c'era, sullo schermo", fra("Finestra «Program Manager».\n1. Cartellini", "Cartellini", CHIESTO), False)):
    ver(bool(usciti) == serve, f"cercato {che}", usciti)

# ------------------------------------------------------------ «vecchio» e «nuovo», una cartella dentro a un'altra, un file piu' in fondo
casa()
r, volte = c.jack("Nel cartellino mare d'inverno le misure sono sbagliate: scrivi 50 x 75 cm al posto di 50 x 70 cm", [("pc_file_cambia", {"azione": "cambia_testo", "file": ["mare d'inverno.txt"], "vecchio": "50 x 70 cm", "nuovo": "50 x 75 cm"})], "Fatto: adesso c'e' scritto 50 x 75 cm.")
ver("50 x 75 cm" in (c.DOC / "Mostra" / "Cartellini" / "mare d'inverno.txt").read_text("utf-8"), "«vecchio» e «nuovo»: la parola cambia", volte[-1][-1])
TUTTI = R.TOOLS_SISTEMA
for nome, dati, giusti in (("pc_file_cambia", {"azione": "cambia_testo", "file": ["a.txt"], "cerca": "x", "nuovo": "y"}, {"cerca": "x", "testo": "y"}), ("pc_file_cambia", {"azione": "rinomina", "file": ["a.txt"], "nuovo_nome": "b.txt"}, {"nomi": ["b.txt"]}),
                           ("pc_file_cambia", {"azione": "rinomina", "file": ["a.txt"], "nuovo": "b.txt"}, {"nomi": ["b.txt"]}), ("pc_file_cambia", {"azione": "cambia_testo", "file": ["a.txt"], "cerca": "x", "testo": "y", "nuovo": "z"}, {"cerca": "x", "testo": "y", "nuovo": "z"})):
    usciti = s.con_i_nomi_giusti(nome, dati, TUTTI)
    ver(all(usciti.get(k) == v for k, v in giusti.items()), f"nomi dei dati: {dati}", usciti)
st = c.stato("crea la cartella Schemi dentro a Mostra, e leggimi opere")
ver((c.usa(st, azione="crea_cartella", cartella="Documenti/Mostra", **{"in": "Schemi"}) or True) and (c.DOC / "Mostra" / "Schemi").is_dir(), "«cartella»: Mostra e «in»: Schemi: nasce dentro a Mostra", list(c.DOC.rglob("*")))
letto = c.leggi(st, azione="leggi", file=["Documenti/*opere.txt"])
ver("Il cortile" in letto and "Documenti/Mostra/opere.txt" in letto, "«Documenti/*opere.txt», e sta piu' in fondo: si legge", letto)
(c.DOC / "Mostra" / "altre opere.txt").write_text("x", encoding="utf-8")
detto = c.leggi(st, azione="leggi", file=["Documenti/*opere.txt"])
ver(detto.startswith("Errore") and "piu' dentro si'" in detto and "altre opere.txt" in detto, "se sono due li dice, e non sceglie", detto)
ver("piu' dentro" not in c.leggi(st, azione="leggi", file=["Documenti/*.pdf"]), "«*.pdf» non cerca dappertutto")
for come in ("mare dinverno.txt", "mare d inverno", "Mare_d-inverno.txt", "Documenti/Mostra/Cartellini/mare dinverno.txt"):
    ver("Livia Sarti" in c.leggi(st, azione="leggi", file=come), f"«{come}»: le stesse lettere, si trova", c.leggi(st, azione="leggi", file=come))
ver("Livia Sarti" in c.leggi(st, azione="leggi", file="mare dinverno.txt", cartella="Documenti/Mostra/Cartellini"), "anche con la cartella detta a parte")
(c.DOC / "foto 11 2.txt").write_text("undici e due", encoding="utf-8")
ver(c.leggi(st, azione="leggi", file="foto 1 12.txt").startswith("Errore"), "ma i numeri devono essere gli stessi", c.leggi(st, azione="leggi", file="foto 1 12.txt"))
(c.DOC / "mare d' inverno.txt").write_text("un altro", encoding="utf-8")
ver(c.leggi(st, azione="leggi", file="mare dinverno.txt").startswith("Errore"), "se vanno bene in due non ne sceglie uno")
ver("azione «scrivi»" in c.usa(st, azione="cambia_testo", file=["Documenti/Mostra/opere.txt"], testo="riga uno\nriga due\nriga tre\nriga quattro"), "il testo intero dato a cambia_testo: si dice come si fa")

# ---- «leggi_file» guarda solo la cartella di Jack Code: se li' non c'e', e' uno dei file dell'utente (AI vera, 26/12/2026)
c.pulita()
(c.DOC / "Mostra" / "Cartellini").mkdir(parents=True)
CARTELLINO = c.DOC / "Mostra" / "Cartellini" / "mare d'inverno.txt"
CARTELLINO.write_text("Mare d'inverno\nLivia Sarti, 2024\nolio su tela\n50 x 75 cm", encoding="utf-8")
vuota = c.BASE / "sessione vuota"
vuota.mkdir()
VOGLIO = "Nei Documenti c'è la cartella Mostra, e dentro Cartellini: correggi il cartellino di «Mare d'inverno», la misura giusta è 50 x 70 cm."
r, volte = c.jack(VOGLIO, [("elenca_cartella", {"percorso": "Documenti/Mostra/Cartellini"})], [("leggi_file", {"percorso": "Documenti/Mostra/Cartellini/mare d'inverno.txt"})],
                  [("modifica_file", {"percorso": "Documenti/Mostra/Cartellini/mare d'inverno.txt", "vecchio": "50 x 75 cm", "nuovo": "50 x 70 cm"})], "Ho corretto la misura: adesso è 50 x 70 cm.", cartella=str(vuota))
esiti_ = [m["content"] for m in volte[-1] if m["role"] == "tool"]
ver(any("mare d'inverno.txt" in x and "Documenti/Mostra/Cartellini" in x for x in esiti_) and any("Livia Sarti" in x for x in esiti_) and not any("non esiste" in x for x in esiti_), "lo strumento dei progetti trova i file dell'utente", [x[:200] for x in esiti_])
ver("50 x 70 cm" in CARTELLINO.read_text(encoding="utf-8") and "50 x 75" not in CARTELLINO.read_text(encoding="utf-8") and "50 x 70" in r["reply"], "e li corregge", CARTELLINO.read_text(encoding="utf-8"))
from app import strumento_giusto as G  # noqa: E402
TUTTI = {"pc_file_leggi", "pc_file_cambia", "leggi_file", "modifica_file", "elenca_cartella"}
for perche, nome, a, esito, attivi in (("c'e'", "leggi_file", {"percorso": "a.txt"}, "a.txt (3 righe)…", TUTTI), ("e' codice", "leggi_file", {"percorso": "src/app.py"}, "Errore: src/app.py non esiste.", TUTTI), ("la cartella di adesso", "elenca_cartella", {"percorso": "."}, "Errore: . non esiste.", TUTTI),
                                       ("lo strumento non c'e'", "leggi_file", {"percorso": "a.txt"}, "Errore: a.txt non esiste.", {"leggi_file"}), ("un file nuovo", "scrivi_file", {"percorso": "a.txt", "testo": "x"}, "Errore: a.txt non esiste.", TUTTI),
                                       ("un altro errore", "leggi_file", {"percorso": "a.txt"}, "Errore: a.txt e' aperto in un programma.", TUTTI), ("senza il testo nuovo", "modifica_file", {"percorso": "a.txt", "vecchio": "x"}, "Errore: a.txt non esiste.", TUTTI)):
    ver(G.fra_i_suoi(nome, a, esito, attivi) is None, f"qui resta com'e': {perche}", G.fra_i_suoi(nome, a, esito, attivi))

# ---- «scrivi_file» con «Documenti/Presepi/incompleti.txt»: ci va davvero, non in una cartella «Documenti» dentro a Jack Code (AI vera, 26/12/2026)
c.pulita()
(c.DOC / "Presepi").mkdir(parents=True)
r, volte = c.jack("Nella cartella Presepi dei Documenti scrivimi un file incompleti.txt con nome e telefono di chi manca: Nello Ricci, 333 5550134.",
                  [("scrivi_file", {"percorso": "Documenti/Presepi/incompleti.txt", "contenuto": "Nello Ricci, 333 5550134: manca la larghezza"})], "Fatto: è in incompleti.txt.", cartella=str(vuota))
ver((c.DOC / "Presepi" / "incompleti.txt").exists() and not list(vuota.rglob("incompleti*")), "un file per l'utente va nelle sue cartelle", ([str(x) for x in vuota.rglob("*")], [str(m.get("content"))[:200] for m in volte[-1] if m["role"] == "tool"]))
for p, voluto in (("C:\\Users\\Marta\\Documents\\Presepi\\a.txt", "Documents/Presepi/a.txt"), ("C:/Users/Marta/OneDrive/Desktop/a.txt", "Desktop/a.txt"), ("~/Scrivania/a.txt", "Scrivania/a.txt"), ("Documenti/a.txt", "Documenti/a.txt")):
    v = G.scritto_fuori("scrivi_file", {"percorso": p, "contenuto": "x"}, TUTTI)
    ver(v == ("pc_file_cambia", {"azione": "scrivi", "file": [voluto], "testo": "x"}), f"«{p}» è fra i file dell'utente", v)
for p, nome, attivi in (("a.txt", "scrivi_file", TUTTI), ("progetto/note.txt", "scrivi_file", TUTTI), ("Documenti/sito/index.html", "scrivi_file", TUTTI), ("Documenti/script.py", "scrivi_file", TUTTI), ("Documenti/a.txt", "leggi_file", TUTTI), ("Documenti/a.txt", "scrivi_file", {"scrivi_file"}), ("", "scrivi_file", TUTTI)):
    ver(G.scritto_fuori(nome, {"percorso": p, "contenuto": "x"}, attivi) is None, f"questo resta in Jack Code: {nome} «{p}»")
ver(G.scritto_fuori("scrivi_file", {"percorso": r"C:\Users\ada\Documents\Jack Code\Scrivimi la disdetta\disdetta.txt", "contenuto": "x"}, TUTTI) is None, "la cartella di Jack Code col percorso intero resta la sua")
c.fine()
