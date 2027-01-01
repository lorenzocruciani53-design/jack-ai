"""«Le foto in una cartella per ogni anno», «i download per tipo»: le divide il PC, subito, e a un'AI non si chiede niente (app/divisa_dall_app.py, 26/12/2026).
Prima due modi di dividere si davano torto a vicenda: per «una cartella per ogni mese» l'AI diceva «giugno», l'app riscriveva la chiamata in «per mese», e un'altra parte dell'app la rimandava indietro perche' mancava «giugno». Otto
giri, e non si spostava niente. Per gli anni le foto andavano a posto, e in fondo c'era scritto che erano tutte da spostare."""
from casa_finta import CHIESTE, DOMANDE as PERMESSI, DOWN, R, RISPOSTA, SC, fine, jack, leggi, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

import datetime
import json
import os
import re
import time

from app import divisa_dall_app as D
from app import in_ordine as O
from app import in_quale_cartella as Q
from app import la_vuole_adesso as L
from app import pronti_file as F

ALBUM = {"gita.jpg": "2023-05-02", "torta.jpg": "2024-08-11", "gatto.png": "2024-01-20", "neve.jpg": "2025-02-03", "lista spesa.txt": "2025-03-01"}
ANNI = {f: g[:4] for f, g in ALBUM.items()} | {"lista spesa.txt": "RESTA"}


def cartella(nome, file, dove=SC, scritto=None):
    """file: {nome: giorno in cui e' stato fatto}. scritto: {nome: quello che c'e' dentro}."""
    pulita()
    d = dove / nome if nome else dove
    d.mkdir(parents=True, exist_ok=True)
    for n, g in file.items():
        (d / n).write_text((scritto or {}).get(n, "x"), encoding="utf-8")
        q = datetime.datetime.fromisoformat(g + "T12:00:00").timestamp()
        os.utime(d / n, (q, q))
    return d


def com_e(d):
    return {f.name: (f.parent.name if f.parent != d else "RESTA") for f in d.rglob("*") if f.is_file()}


LETTURE, _intera = [], R.chat_completion


def risponde(dove):
    """L'AI a cui si chiede in che cartella va ogni file. dove: {file: cartella}."""
    LETTURE.clear()

    async def con_la_sua(*a, **k):
        finta = R._una_riga

        async def riga(messaggi, *x, **y):
            if "in che cartella va" not in messaggi[0]["content"]:
                return await finta(messaggi, *x, **y)
            LETTURE.append(messaggi[1]["content"])
            return "\n".join(f"{n} = {dove.get(f, '?')}" for n, f in re.findall(r"(?m)^(\d+)\. (.+?\.\w{3,4})(?: \(|$| — )", messaggi[1]["content"].split("I FILE (")[1]))
        R._una_riga = riga
        return await _intera(*a, **k)
    R.chat_completion = con_la_sua


def guarda(dove):
    return [("pc_file_leggi", {"azione": "elenca", "cartella": dove})]


# ---- le foto per anno: un giro solo, nessuna domanda, e in fondo niente avvisi
TELEFONO = "Nella cartella Telefono, sul desktop, ci sono foto di anni diversi: mettile in una cartella per ogni anno."
risponde({f: a for f, a in ANNI.items()})
d = cartella("Telefono", ALBUM)
r, volte = jack(TELEFONO, guarda("Desktop/Telefono"), "Fatto: 1 foto nel 2023, 2 nel 2024 e 1 nel 2025.")
ver(com_e(d) == ANNI and len(volte) == 2 and not LETTURE, "le foto per anno: le divide il PC, e l'AI risponde", (com_e(d), len(volte), len(LETTURE)))
dopo = next((x for m in volte[1] if m["role"] != "system" and ("gia' divisi l'app" in (x := str(m["content"])) or "gia' spostati l'app" in x or "non si capisce dove vanno" in x)), "")
ver("li ha gia' divisi l'app" in dopo and "Non spostarli di nuovo" in dopo and "pc_file_cambia" not in dopo, "e lo sa", dopo)
ver("Attenzione" not in r["reply"] and r["reply"].startswith("Fatto: 1 foto") and not PERMESSI, "in fondo non c'e' scritto che restano da spostare", r["reply"])
# l'AI insiste: le foto non cambiano nome, e restano dove sono
for mossa in ({"azione": "sposta", "cartella": "Desktop/Telefono", "file": ["foto"], "per": "anno"}, {"azione": "sposta", "file": ["Desktop/Telefono/2024/torta.jpg"], "in": "Desktop/Telefono/2024"}):
    d = cartella("Telefono", ALBUM)
    r, volte = jack(TELEFONO, guarda("Desktop/Telefono"), [("pc_file_cambia", mossa)], "Fatto, divise per anno.")
    ver(com_e(d) == ANNI, f"rifatto dall'AI non rovina niente: {str(mossa)[:80]}", com_e(d))
# «annulla» le rimette tutte
jack("annulla", [("pc_file_cambia", {"azione": "annulla"})], "Rimesse com'erano.", prima=[{"role": "user", "content": TELEFONO}, {"role": "assistant", "content": "Fatto."}])
ver(set(com_e(d).values()) == {"RESTA"}, "un «annulla» solo rimette tutto", com_e(d))

# ---- i download per tipo, le foto per mese e per giorno, in inglese
d = cartella("", {"a.jpg": "2025-01-01", "b.pdf": "2025-01-01", "c.pdf": "2025-01-01", "d.xlsx": "2025-01-01"}, DOWN)
r, volte = jack("Dividi i download per tipo.", guarda("Download"), "Fatto.")
ver("RESTA" not in com_e(d).values() and com_e(d)["b.pdf"] == com_e(d)["c.pdf"] != com_e(d)["a.jpg"] and not LETTURE and len(volte) == 2, "«dividi i download per tipo»", (com_e(d), len(volte)))
for detto, giuste in (("Le foto della cartella Telefono dividile in una cartella per ogni mese.", {"gita.jpg": "2023-05", "torta.jpg": "2024-08", "gatto.png": "2024-01", "neve.jpg": "2025-02", "lista spesa.txt": "RESTA"}),
                      ("Sort the photos in the Telefono folder by year, one folder for each year.", ANNI)):
    d = cartella("Telefono", ALBUM)
    r, volte = jack(detto, guarda("Desktop/Telefono"), "Fatto.")
    ver(com_e(d) == giuste and not LETTURE, detto, (com_e(d), len(LETTURE)))

# ---- le ricevute per mese: la data e' scritta dentro, e l'ha letta l'AI. «giugno» va bene cosi' com'e'
SPESE = dict.fromkeys(("idraulico.txt", "gomme.txt", "dentista.txt"), "2026-07-10")   # salvate tutte lo stesso giorno
DENTRO = {"idraulico.txt": "Idraulica Verdolini. Ricevuta n. 12 del 14/01/2026. Totale 80 euro.", "gomme.txt": "Gommista Orsini, 3 giugno 2026: cambio gomme, 60 euro.", "dentista.txt": "Studio Bassetti, visita del 21/06/2026, 95 euro."}
MESI = {"idraulico.txt": "gennaio", "gomme.txt": "giugno", "dentista.txt": "giugno"}
RICEVUTE = "Nella cartella Ricevute, sul desktop, ci sono le ricevute di quest'anno: mettile in una cartella per ogni mese, guardando la data che c'è scritta dentro."
risponde(MESI)
d = cartella("Ricevute", SPESE, scritto=DENTRO)
r, volte = jack(RICEVUTE, guarda("Desktop/Ricevute"), "Fatto: 1 a gennaio e 2 a giugno.")
ver(com_e(d) == MESI and len(volte) <= 3 and len(LETTURE) == 2, "decise dall'AI, spostate dall'app: niente avanti e indietro", (com_e(d), len(volte), len(LETTURE)))
ver("Attenzione" not in r["reply"] and "Non l'ho fatto" not in r["reply"], "e la risposta e' la sua", r["reply"])
s = {"in_ordine": {"decisa": True}, "sul_pc": True, "pc_utente": [{"id": "pc1", "acceso": True}], "nomi_attivi": "pc_file_cambia"}
a = {"azione": "sposta", "cartella": "Desktop/Ricevute", "file": ["gomme.txt"], "in": "Desktop/Ricevute/giugno"}
ver(F.sistema(s, "sposta", a, RICEVUTE) == "" and a["in"].endswith("giugno") and "per" not in a, "gia' decisa: la chiamata resta com'e'", a)
s, a = {**s, "in_ordine": {}}, dict(a)
F.sistema(s, "sposta", a, RICEVUTE)
ver(a.get("per") == "mese" and "in" not in a, "se nessuno ha deciso, le divide il PC, come prima", a)

# ---- «per mese, ma quelle del battesimo lasciale lì»: con «foto» il PC le prenderebbe tutte
BATTESIMO = "Le foto della cartella Telefono dividile per anno, ma quelle del battesimo lasciale lì."
FOTO = {"battesimo 1.jpg": "2024-05-02", "battesimo 2.jpg": "2024-05-02", "gita.jpg": "2023-05-02", "mare.jpg": "2024-08-11"}
GIUSTE = {"battesimo 1.jpg": "RESTA", "battesimo 2.jpg": "RESTA", "gita.jpg": "2023", "mare.jpg": "2024"}
risponde(GIUSTE)
for mosse in ([], [[("pc_file_cambia", {"azione": "sposta", "cartella": "Desktop/Telefono", "file": ["foto"], "per": "anno"})]], [[("pc_file_cambia", {"azione": "sposta", "cartella": "Desktop/Telefono", "per": "anno"})]]):
    d = cartella("Telefono", FOTO)
    r, volte = jack(BATTESIMO, guarda("Desktop/Telefono"), *mosse, "Fatto: 1 nel 2023 e 1 nel 2024. Quelle del battesimo sono rimaste lì.")
    ver(com_e(d) == GIUSTE, f"quelle del battesimo restano li': {str(mosse)[:120]}", (com_e(d), str(volte[-1][-2:])[:700]))
    ver("Attenzione" not in r["reply"], "e non c'e' niente da avvisare", r["reply"])
o = {"cartella": "Desktop/Telefono", "chiesto": BATTESIMO, "file": list(FOTO), "va_in": {"gita.jpg": "2023", "mare.jpg": "2024"}, "fermi": ["battesimo 1.jpg", "battesimo 2.jpg"], "restano": [], "dove": {}, "con_regole": True}
for a, no in (({"file": ["foto"], "per": "anno"}, True), ({"file": ["video"], "per": "anno"}, False), ({"file": ["gita.jpg", "mare.jpg"], "in": "Desktop/Telefono/2023"}, True), ({"file": ["gita.jpg"], "in": "Desktop/Telefono/2023"}, False),
              ({"file": ["foto"], "per": "anno", "cartella": "Desktop/Altro"}, False)):
    detto = O.prima({"in_ordine": json.loads(json.dumps(o))}, {"azione": "sposta", "cartella": "Desktop/Telefono", **a})
    ver(bool(detto) == no and (not no or "NON SPOSTATO" in detto), f"{'si ferma' if no else 'passa'}: {a}", detto)
s = {"in_ordine": json.loads(json.dumps(o))}
O.segna(s, "sposta", {"azione": "sposta", "file": ["foto"], "per": "anno"}, {"quanti": 4, "file": [], "in": "Desktop/Telefono"})
ver("in_ordine" not in s, "divise dal PC, i conti dell'app non valgono piu'", s)
s = {"in_ordine": json.loads(json.dumps(o))}
O.segna(s, "sposta", {"azione": "sposta", "file": ["foto"], "per": "anno"}, {"quanti": 0, "file": []})
ver("in_ordine" in s, "se non ne ha mosso nessuno, valgono ancora")

# ---- dove parte, e dove c'e' dell'altro e decide l'AI
VARI, MISTI = ["a.jpg", "b.JPG", "c.heic", "giro.mp4", "d.mov", "nota.txt"], ["a.jpg", "b.pdf", "c.xlsx", "d.zip"]
SI = (("Nella cartella Da ordinare delle Immagini ci sono foto di anni diversi: mettile in una cartella per ogni anno.", "Immagini/Da ordinare"), ("Dividi le foto della cartella Vacanze per anno", "Immagini/Vacanze"),
      ("Ho un casino di foto nella cartella Telefono, me le dividi per mese?", "Immagini/Telefono"), ("Puoi mettere le foto della cartella Mare in cartelle per anno?", "Immagini/Mare"),
      ("Le foto della cartella Cantiere dividile per giorno, una cartella per ogni giorno.", "Desktop/Cantiere"), ("Dividi i file della cartella Varie per tipo", "Desktop/Varie"), ("Mi organizzi i video della cartella Riprese per anno?", "Video/Riprese"),
      ("Sort the photos in the Trips folder by year, one folder for each year.", "Pictures/Trips"), ("Please put the pictures in the Holidays folder into folders by month.", "Pictures/Holidays"),
      ("Smista le foto della cartella Da ordinare in una sottocartella per ogni mese, grazie", "Immagini/Da ordinare"), ("Ciao Jack, nella cartella Gita 2024 ci sono tantissime foto: me le metti in una cartella per ogni giorno?", "Immagini/Gita 2024"),
      ("Dividimi i file della cartella Download per tipo", "Download"), ("Organize the files in my Stuff folder by type", "Desktop/Stuff"), ("dividi i download per tipo", "Download"))
NO = (("Dividi le foto di Anna della cartella Vacanze per anno", "Immagini/Vacanze"), ("Dividi le foto della cartella Vacanze per anno, solo quelle del 2024", "Immagini/Vacanze"), ("Dividi le foto della cartella Vacanze per anno, ma quelle del battesimo lasciale lì", "Immagini/Vacanze"),
      ("Dividi le foto della cartella Vacanze per anno, tranne quelle di Anna", "Immagini/Vacanze"), ("Fammi vedere come divideresti le foto della cartella Mare per anno", "Immagini/Mare"), ("Prima rinomina con la data le foto della cartella Mare, poi dividile per anno", "Immagini/Mare"),
      ("Copia le foto della cartella Mare in cartelle per anno", "Immagini/Mare"), ("Dividi le foto della cartella Mare per persona", "Immagini/Mare"), ("Ho diviso le foto della cartella Mare per anno, dov'è quella del cane?", "Immagini/Mare"),
      ("Quante foto per anno ci sono nella cartella Mare?", "Immagini/Mare"), ("Conviene dividere le foto della cartella Mare per anno?", "Immagini/Mare"), ("Dividi le foto della cartella Mare per anno e mandami quelle di Anna", "Immagini/Mare"),
      ("Non dividere le foto della cartella Mare per anno", "Immagini/Mare"), ("Dividi le foto della cartella Mare per anno", "Desktop"), ("Dividi le foto della cartella Mare per anno", "Immagini/Montagna"), ("Dividi le foto della cartella Mare per anno, quelle col cane in Cane", "Immagini/Mare"),
      ("Dividi le foto per anno e per luogo, nella cartella Mare", "Immagini/Mare"), ("Crea nella cartella Mare una cartella per ogni mese dell'anno", "Immagini/Mare"), ("Put the photos in the Trips folder into folders by year, except the ones from Rome.", "Pictures/Trips"),
      ("Le foto della cartella Mare dividile per anno, dal 2020 in poi", "Immagini/Mare"), ("Le foto sfocate della cartella Mare mettile in una cartella per ogni anno", "Immagini/Mare"), ("Dividi le foto della cartella Mare per anno: prima però fammi vedere come viene", "Immagini/Mare"),
      ("Le foto della cartella Mare le divido io per anno", "Immagini/Mare"), ("Divido le foto della cartella Mare per anno o per mese? Tu che dici?", "Immagini/Mare"), ("Come faccio a dividere le foto della cartella Mare per anno?", "Immagini/Mare"),
      ("Dividi le foto della cartella Mare per anno, e i doppioni cestinali", "Immagini/Mare"), ("Dividi i documenti della cartella Ricevute per mese", "Documenti/Ricevute"))
for giusto, casi in ((True, SI), (False, NO)):
    for detto, li in casi:
        fai = D.le_divide_il_pc({"chiesto": detto, "user_message": detto, "detti_prima": []}, detto, li, MISTI if "tipo" in detto or "type" in detto else VARI)
        ver(bool(fai) == giusto, f"{'le divide il PC' if giusto else 'decide l AI'}: {detto}", fai)
detto = SI[1][0]
for perche, s, file in (("un file solo", {}, ["a.jpg", "b.pdf"]), ("solo cartelle", {}, ["2023", "2024"]), ("gia' divise", {"pronti_partiti": {"gruppi"}}, VARI), ("ne ha gia' spostate", {"fatto_ai_file": ["sposta"]}, VARI), ("ha appena annullato", {"fatto_ai_file": ["annulla"]}, VARI)):
    ver(D.le_divide_il_pc({"chiesto": detto, "user_message": detto, "detti_prima": [], **s}, detto, "Immagini/Vacanze", file) == {}, f"non parte: {perche}")

# ---- quando non si puo': in modo piano, fermato, senza permesso
for perche, altro in {"in modo piano": {"modo": "piano"}, "fermato con Esc": {"schermo_fermato": True}, "ha detto di no": {"detto_no": True}, "senza lo strumento": {"nomi_attivi": "pc_file_leggi"}, "si puo'": {}}.items():
    cartella("Telefono", ALBUM)
    s = stato(TELEFONO)
    leggi(s, azione="elenca", cartella="Desktop/Telefono")
    s.update(altro)
    fai = R.al_posto_suo.subito(s)
    ver(bool(fai and fai[1].get("per") == "anno") == (perche == "si puo'"), f"parte da sola? {perche}", fai)
d = cartella("Telefono", ALBUM)
RISPOSTA[0] = "L'utente NON ha dato il permesso."
s = stato(TELEFONO, modo="chiedi")
leggi(s, azione="elenca", cartella="Desktop/Telefono")
m = R.al_posto_suo.messaggio(s, R.al_posto_suo.subito(s))
for c in m["tool_calls"]:
    usa(s, c["function"]["name"], **json.loads(c["function"]["arguments"]))
ver(len(m["tool_calls"]) == 1 and PERMESSI and set(com_e(d).values()) == {"RESTA"} and D.nota(s) == "" and D.adesso(s) == [], "ha detto di no: non si sposta niente, non si dice fatto e non si riprova", (com_e(d), PERMESSI))
RISPOSTA[0] = ""

# ---- «metti le foto in una cartella per ogni cliente»: vuole le foto spostate, e non solo le cartelle
for detto, vuole in (("Metti le foto in una cartella per ogni cliente", True), ("Me le metti in una cartella per ogni cliente?", True), ("Mi metti le fatture in una cartella per ogni fornitore?", True), ("Metti i file in due cartelle, una per Anna e una per Bruno", True),
                     ("Nella cartella Gita ci sono tante foto, me le metti in una cartella per ogni anno?", True), ("Mettimi nei Documenti una cartella per ogni anno", False), ("Mettimi sul desktop tre cartelle: Casa, Lavoro e Varie", False),
                     ("Metti sul desktop una cartella per ogni cliente", False), ("Mettici una cartella per ogni mese", False), ("Metti dentro una cartella per ogni anno", False), ("Mettimi nella cartella Clienti una cartella per ogni cliente", False),
                     ("Mettimi in Documenti una cartella per ogni mese", False), ("Mettimi la fattura Bellini in una cartella Pagate nei Documenti, non in quella delle fatture. È nei Documenti, in Fatture.", False),
                     ("Metti la roba in una cartella per ogni cliente", True), ("Metti le foto in una cartella Foto sul desktop e i PDF in una cartella Carte sul desktop, stanno tutti in Documenti.", True)):
    ver(Q.vuole(detto) == vuole and L.divide(detto) == vuole, f"{'li divide' if vuole else 'solo le cartelle, o un file solo'}: {detto}", (Q.vuole(detto), L.divide(detto)))
for detto, chiede in (("Sistemami i download: le foto in Foto e i PDF in Carte.", True), ("dividi i download: i pdf nella cartella PDF Vari, i programmi in Installatori", True), ("dividi i download per tipo", True), ("I download li divido io", False),
                      ("How do I sort my downloads?", False), ("Le ricevute le ha già messe in ordine Marta.", False)):
    ver(L.la_ordina(detto) == chiede, f"{'l ha chiesto' if chiede else 'non lo chiede'}: {detto}")

# ---- «gennaio»: una ricevuta del 14/01/2026 e' di gennaio, e prima quel nome non si ammetteva
for nome, file, scritto, si in (("gennaio", "a.pdf", "Ricevuta del 14/01/2026", True), ("giugno", "a.pdf", "Ricevuta del 14/01/2026", False), ("Giugno 2026", "a.pdf", "del 3.6.2026, scade il 30.7.2026", True), ("January", "r.pdf", "Date 2026-01-14", True),
                                ("février", "r.pdf", "le 14/02/2026", True), ("marzo", "ricevuta_20260314.pdf", "", True), ("marzo", "2026-03 luce.pdf", "", True), ("maggio", "luce.pdf", "periodo 05/2026", True), ("maggio", "luce.pdf", "importo 2026,05 euro", False),
                                ("aprile", "a.pdf", "IP 192.168.4.10", False), ("ottobre", "fattura 2010.pdf", "", False), ("gennaio 2025", "a.pdf", "Ricevuta del 14/01/2026", False), ("agosto", "a.pdf", "", False)):
    ver(bool(Q._ammessa(nome, "Mettile in una cartella per ogni mese.", file, scritto, "", [])) == si, f"«{nome}» {'va bene' if si else 'non si sa da dove viene'}: {file} «{scritto}»")

# ---- testi enormi
for grande in ("dividi le foto della cartella Mare per anno " * 4000, "a " * 60000, "cartella " * 20000, "2024 foto per anno, " * 8000):
    t = time.perf_counter()
    D.le_divide_il_pc({"chiesto": grande, "user_message": grande, "detti_prima": []}, grande, "Immagini/Mare", VARI)
    L.la_ordina(grande), Q.vuole(grande), Q._ammessa("gennaio", "per mese", "a.pdf", grande, "", [])
    ver(time.perf_counter() - t < 1.5, f"in fretta: {grande[:30]}…", round(time.perf_counter() - t, 2))
ver(all(c.get("azione") != "cestina" for c in CHIESTE), "niente nel cestino")
fine()
