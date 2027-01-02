"""Una cartella per ognuno, con dentro quello che serve (app/cartelle_per_ognuno.py, 1/1/2027).

Un'AI vera, con trenta azioni da fare in fila, ne faceva una su sei e diceva che era tutto a posto. Senza AI e senza rete: il programma e' gia' scritto, le cartelle sono vere, nella casa finta."""
from __future__ import annotations

import casa_finta
from casa_finta import *  # noqa: F401,F403

import docx
import openpyxl

from app import cartelle_per_ognuno as K
from app import programmino

CHIEDE = ("I ragazzi del corso sono in corso teatro, un Excel nei Documenti. Per ogni iscritto che ha pagato fammi una cartella dentro ad Allievi 2027, nei Documenti, col numero e il cognome, tipo 01 Verdolini, "
          "e dentro mettici le due cartelle Foto e Copioni e una copia di liberatoria. Qualcuna l'avevo gia' fatta: li' aggiungi solo quello che manca.")
RIGHE = [(1, "Verdolini Ines", "si'"), (2, "Bini Fulvio", "no"), (3, "Conti/Rossi", "si'"), (4, "Tarli Ugo", "si'"), (5, "Zeni Ada", "si'")]
PROG = '''
dove = "Documenti/Allievi 2027"
cartelle, fuori = [], []
for r in fogli["Iscritti"]:
    nome = r["Nome"] if "/" in r["Nome"] else r["Nome"].split()[0]
    if r["Pagato"] == "si'":
        cartelle.append(str(int(numero(r["N."]))).zfill(2) + " " + nome)
    else:
        fuori.append(r["Nome"] + ": non ha pagato")
dentro = ["Foto", "Copioni"]
copie = ["liberatoria"]
note = []
'''
domande: list[str] = []


def risponde(messaggi, *_a, **_k):
    t = str(messaggi[1]["content"]) if len(messaggi) > 1 else ""
    if "decide quali cartelle servono" in t:
        domande.append(t)
        return f"```python\n{PROG}\n```"
    return None


def prepara():
    pulita()
    w = openpyxl.Workbook()
    f = w.active
    f.title = "Iscritti"
    f.append(["N.", "Nome", "Pagato"])
    for r in RIGHE:
        f.append(list(r))
    w.save(DOC / "corso teatro.xlsx")
    d = docx.Document()
    d.add_paragraph("Liberatoria. Io sottoscritto ____________ autorizzo le foto.")
    d.save(DOC / "liberatoria.docx")
    (DOC / "Allievi 2027" / "04 Tarli" / "Foto").mkdir(parents=True)
    (DOC / "Allievi 2027" / "04 Tarli" / "Foto" / "prova.jpg").write_bytes(b"foto")
    (DOC / "Allievi 2027" / "04 Tarli" / "liberatoria.docx").write_bytes(b"gia' firmata")
    (DOC / "Allievi 2027" / "05 Zeni").mkdir()


def prova(*mosse, **k):
    prepara()
    domande.clear()
    casa_finta.RIGA[0] = risponde
    r, volte = jack(CHIEDE, *mosse, *["Ho preparato le cartelle degli iscritti che hanno pagato. Bini Fulvio resta fuori."] * 3, **k)
    casa_finta.RIGA[0] = None
    base = DOC / "Allievi 2027"
    return r, volte, {x.name: sorted(y.name for y in x.iterdir()) if x.is_dir() else "file" for x in sorted(base.iterdir())}


for t, si in ((CHIEDE, True), (CHIEDE.replace("una copia di liberatoria", "una copia di liberatoria, che è il Word vuoto che poi riempio io"), True), (CHIEDE.replace("una copia di liberatoria", "la liberatoria da compilare"), True), (CHIEDE.replace("una copia di liberatoria", "la liberatoria non compilata"), True),
              (CHIEDE.replace("una copia di liberatoria", "la liberatoria compilata coi suoi dati"), False), (CHIEDE.replace("una copia di liberatoria", "una copia di liberatoria e riempila"), False), (CHIEDE.replace("una copia di liberatoria", "la liberatoria già riempita"), False)):
    ver(bool(K.serve({"sul_pc": True}, t, {"corso.xlsx": "a\nb\nc\nd"})) == si, f"{'vuote' if si else 'riempite: un altro lavoro'}: «{t[250:380]}»")
GIUSTE = {"01 Verdolini": ["Copioni", "Foto", "liberatoria.docx"], "03 Conti-Rossi": ["Copioni", "Foto", "liberatoria.docx"], "04 Tarli": ["Copioni", "Foto", "liberatoria.docx"], "05 Zeni": ["Copioni", "Foto", "liberatoria.docx"]}
LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/corso teatro.xlsx"]})]


def com_era():
    return (DOC / "Allievi 2027" / "04 Tarli" / "liberatoria.docx").read_bytes() == b"gia' firmata" and (DOC / "Allievi 2027" / "04 Tarli" / "Foto" / "prova.jpg").read_bytes() == b"foto" and (DOC / "liberatoria.docx").is_file()


r, volte, ci = prova(LEGGI, [("pc_file_cambia", {"azione": "crea_cartella", "cartella": "Documenti/Allievi 2027", "file": [K.PAROLA]})])
strumenti = [str(m["content"]) for m in volte[-1] if m.get("role") == "tool"]
ver(ci == GIUSTE and com_era(), "la chiamata pronta le fa tutte, e quelle gia' cominciate restano com'erano", ci)
ver(len(domande) == 1 and "04 Tarli: Foto/, liberatoria.docx" in domande[0] and "liberatoria.docx" in domande[0].split("file: ")[1].split("\n")[0], "nella domanda c'e' quello che c'e' gia'", domande[:1])
ver("01 Verdolini (nuova)" in strumenti[0] and "04 Tarli (c'e' gia': ci manca Copioni)" in strumenti[0] and "Bini Fulvio: non ha pagato" in strumenti[0], "la nota dice nuove, cominciate e chi resta fuori", strumenti[0][-1500:])
ver("Create 2 cartelle" in strumenti[1] and "«04 Tarli» c'era gia': aggiunto solo Copioni" in strumenti[1] and "non l'ho toccata" in strumenti[1], "e com'e' andata", strumenti[1])

r, volte, ci = prova(LEGGI)
ver(ci == GIUSTE and com_era(), "risponde senza averle fatte: le fa l'app", ci)
r, volte, ci = prova(LEGGI, [("pc_file_cambia", {"azione": "crea_cartella", "cartella": "Documenti/Allievi 2027", "file": ["Documenti/Allievi 2027/01 Verdolini/Foto"]})], [("pc_file_cambia", {"azione": "copia", "file": ["Documenti/liberatoria.docx"], "in": "Documenti/Allievi 2027/01 Verdolini"})])
ver(ci == GIUSTE and com_era(), "ne fa una a modo suo: si fanno tutte, e una volta sola", ci)
ver(K.sua({"cartelle_per": {"fatto": "si", "dove": "Documenti/A", "cartelle": [("01 Bini", ["Foto"], [("Documenti/x.docx", "x.docx")])]}}, "copia", {"file": ["Documenti/x.docx"], "in": "Documenti/A/01 Bini"}), "rifatta: gia' fatto")
ver(not K.sua({"cartelle_per": {"fatto": "si", "dove": "Documenti/A", "cartelle": [("01 Bini", ["Foto"], [("Documenti/x.docx", "x.docx")])]}}, "copia", {"file": ["Documenti/y.pdf"], "in": "Documenti/A/01 Bini"}), "una cosa in piu' si fa")
# una copia d'altro, prima che le cartelle ci siano: si fanno le cartelle, e poi anche quella (ricontrollo del 1/1/2027: si perdeva, e «ho messo anche l'elenco» passava)
r, volte, ci = prova(LEGGI, [("pc_file_cambia", {"azione": "copia", "file": ["Documenti/corso teatro.xlsx"], "in": "Documenti/Allievi 2027/01 Verdolini"})])
ver(ci == {**GIUSTE, "01 Verdolini": ["Copioni", "Foto", "corso teatro.xlsx", "liberatoria.docx"]} and com_era(), "la copia d'altro si fa insieme alle cartelle", ci)
r, volte, ci = prova(LEGGI, [("pc_file_cambia", {"azione": "copia", "file": ["Documenti/liberatoria.docx", "Documenti/corso teatro.xlsx"], "in": "Documenti/Allievi 2027/01 Verdolini"})])
ver(ci == {**GIUSTE, "01 Verdolini": ["Copioni", "Foto", "corso teatro.xlsx", "liberatoria.docx"]} and com_era(), "e di due si copia solo quella che manca", ci)
# un file che si chiama come una cartella da creare: non nasce niente, e non lo si racconta come fatto
vera = prepara


def col_file():
    vera()
    (DOC / "Allievi 2027" / "03 Conti-Rossi").write_bytes(b"un file, non una cartella")


prepara = col_file
r, volte, ci = prova(LEGGI, [("pc_file_cambia", {"azione": "crea_cartella", "cartella": "Documenti/Allievi 2027", "file": [K.PAROLA]})])
prepara = vera
detto = " ".join(str(m["content"]) for m in volte[-1] if m.get("role") == "tool")
ver("01 Verdolini" in ci or "Create 2 cartelle" not in detto + str(r.get("ricevute")) and "NON FATTO: le cartelle" in detto, "non ce n'e' nessuna, e non dice «Create 2 cartelle»", (ci, detto[-700:], r.get("ricevute")))
ver("01 Verdolini" in ci or "non ho cambiato niente" in r["reply"], "e nemmeno la risposta", r["reply"])
ver((DOC / "Allievi 2027" / "03 Conti-Rossi").read_bytes() == b"un file, non una cartella", "e quel file resta com'era")
for riga, cc, ff in (("- 01 Verdolini — Tarli/", ["01 Verdolini — Tarli"], []), ("- 01 Verdolini — Tarli/ (3 file)", ["01 Verdolini — Tarli"], []), ("- Foto — mare.jpg — 2 MB, 3/12/2026", [], ["Foto — mare.jpg"]), ("- Foto (2)/ (vuota)", ["Foto (2)"], []),
                     ("- a.txt — 1 kB, ieri alle 10:20", [], ["a.txt"]), ("- a.txt", [], ["a.txt"]), ("- a.txt (1 kB)", [], ["a.txt"]), ("… altri 20: restringi", [], []), ("Il piu' grande: a.txt (2 MB).", [], [])):
    ver(K.voci("Documenti (C:/x): 1 cartella, 1 file.\n" + riga + "\nIdentici: - z.txt") == (cc, ff), f"l'elenco del PC: «{riga}»", K.voci(riga))
r, volte, ci = prova(LEGGI, modo="piano")
ver(ci == {"04 Tarli": ["Foto", "liberatoria.docx"], "05 Zeni": []} and not domande, "in piano non si tocca niente", (ci, domande))

# ---- il programma dell'AI
VICINO = {"dove": "Documenti", "cartelle": ["Allievi 2027"], "file": {"corso teatro.xlsx": "Documenti", "liberatoria.docx": "Documenti"}, "nominata": "Documenti/Allievi 2027", "gia": {}}
TT = {"Iscritti": [dict(zip(("N.", "Nome", "Pagato"), r)) for r in RIGHE]}


def sbaglia(prog: str, che: str, **k) -> bool:
    try:
        K.fai(prog, TT, {}, VICINO, **k)
    except programmino.Fermo as exc:
        return che in str(exc)
    return False


ver(sbaglia(PROG.replace('.zfill(2) + " " + nome', '[:0] + "Uno"'), "due cartelle si chiamano"), "due con lo stesso nome")
ver(sbaglia(PROG.replace('["liberatoria"]', '["contratto"]'), "non c'e' un file che si chiama 'contratto'"), "un file che non c'e'")
ver(sbaglia(PROG.replace('fuori.append(r["Nome"] + ": non ha pagato")', "pass"), "non ci sono tutte") and not sbaglia(PROG.replace('fuori.append(r["Nome"] + ": non ha pagato")', "pass"), "", seconda=True), "una riga sparita: lo si chiede una volta")
ver(sbaglia(PROG.replace('"Documenti/Allievi 2027"', '"C:/Users"'), "«dove»") and sbaglia(PROG.replace('"Documenti/Allievi 2027"', '"Documenti/../x"'), "«dove»"), "fuori dalle sue cartelle no")
c = K.fai(PROG.replace('"Documenti/Allievi 2027"', '"Allievi 2027"').replace('["liberatoria"]', '[("liberatoria.docx", "liberatoria firmata")]'), TT, {}, VICINO)
ver(c["dove"] == "Documenti/Allievi 2027" and c["cartelle"][0] == ("01 Verdolini", ["Foto", "Copioni"], [("Documenti/liberatoria.docx", "liberatoria firmata.docx")]), "il posto detto a meta', e la copia con un altro nome", c)
m = K.mancano(c, {"01 VERDOLINI": (["foto"], ["Liberatoria Verdolini.docx"])})
ver("01 VERDOLINI/Copioni" in m["crea"] and "01 VERDOLINI/Foto" not in m["crea"] and m["c_era"] == [("01 VERDOLINI", "Liberatoria Verdolini.docx")] and len(m["copia"]) == 3, "maiuscole diverse, e la scheda gia' cominciata con un altro nome", m)
ver(K.voci("Documenti/A (C:\\x): 1 cartella, 0 file.\n- 04 Fabbri/ (1 cartella, 1 file)\n\nDentro c'e': Documenti/A/04 Fabbri (C:\\x): 1 cartella, 1 file.\n- Foto/ (vuota)\n- a b (2).docx — 3,1 KB, 01/01/2027 18:51") == (["04 Fabbri"], []), "quello che c'e' dentro non e' li' accanto")

# ---- quando serve
S, T = {"sul_pc": 1}, {"Documenti/lavori.xlsx": "a\nb\nc\nd"}
for chiede in (CHIEDE, "Creami una cartella per ogni cliente della lista", "fammi le cartelle per tutti gli alunni della 2B, e dentro mettici le sottocartelle Verifiche e Compiti", "Create a folder for each client in the list", "per ogni fornitore crea una cartella sul desktop col suo nome"):
    ver(K.serve(dict(S), chiede, T), "serve", chiede)
for chiede in ("Metti le foto di ogni cliente in una cartella", "Dividi i pdf: fai una cartella per ogni anno", "Crea una cartella Foto sul desktop", "Per ogni alunno preparami una cartella con dentro il contratto compilato", "Quante cartelle ci sono per ogni cliente?",
               "Fammi la somma per ogni cliente e salvala nella cartella Conti", "Spostami le fatture: una cartella per ogni fornitore", "Crea un foglio con una riga per ogni cartella"):
    ver(not K.serve(dict(S), chiede, T), "non serve", chiede)
# il nome al posto del cognome: l'esempio dell'utente e' una prova (1/1/2027: «01 Olga» accanto a «04 Fabbri» che c'era gia')
COL_NOME = PROG.replace(".split()[0]", ".split()[-1]")
for prog, gia, seconda, che in ((PROG, {"04 Tarli": []}, False, ""), (COL_NOME, {}, False, "01 Verdolini"), (COL_NOME, {}, True, "01 Verdolini")):
    try:
        K.fai(prog, TT, {}, {**VICINO, "gia": gia}, seconda, CHIEDE)
        no = ""
    except programmino.Fermo as exc:
        no = str(exc)
    ver(che in no and bool(no) is bool(che), "col suo esempio", no)
SENZA = CHIEDE.replace(", tipo 01 Verdolini", "")
for seconda in (False, True):
    try:
        K.fai(COL_NOME, TT, {}, {**VICINO, "gia": {"04 Tarli": [], "Vecchie": []}}, seconda, SENZA)
        no = ""
    except K.Strano as exc:
        no = str(exc)
    ver(("04 Tarli" in no and "04 Ugo" in no) is not seconda, "lo stesso numero di una che c'e' gia': lo chiede una volta", no)
for frase, detto in ((CHIEDE, "01 Verdolini"), ("una cartella per ognuno, per esempio «Bini Fulvio»", "Bini Fulvio"), ("tipo 03 Conti-Rossi.", "03 Conti-Rossi"), ("fammi le cartelle come Marzo 2026", ""), ("col cognome, come ti ho detto ieri", ""), ("tipo 01 Cartella", ""), ("", ""), ("tipo " * 3000, "")):
    ver(K.esempio(frase, TT) == detto, f"l'esempio: {frase[:50]}", K.esempio(frase, TT))
ver(not K.serve({}, CHIEDE, T) and not K.serve({**S, "cartelle_per": {}}, CHIEDE, T) and not K.serve(dict(S), CHIEDE, {"a.xlsx": "una riga"}), "solo sul PC, una volta, e con un elenco")
from app import cartelle_per_ognuno as _C  # noqa: E402
_EL = {"clienti.xlsx": "Cliente | Stato\nBassani | accettato\nVerdolini | accettato\nSalici | no"}
for chiede in ("Per ciascun alunno voglio una cartella col suo nome", "Mi prepari una cartella a cliente?", "Fammi le cartelle dei clienti, una a testa, con le sottocartelle Fatture e Disegni"):   # 2/1/2027
    ver(_C.serve({"sul_pc": True}, chiede, _EL), "chiesto in un altro modo", chiede)
for chiede in ("Voglio sapere quali clienti hanno una cartella", "Fammi vedere le cartelle per cliente Bassani", "Mi serve una cartella per il corso di yoga"):
    ver(not _C.serve({"sul_pc": True}, chiede, _EL), "e questa no", chiede)
casa_finta.fine()
