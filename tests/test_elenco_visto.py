"""«5» vuol dire la riga 5 dell'elenco, e «clicca» con un testo vuol dire scrivere (app/elenco_visto.py, 24/12/2026). Il PC e' finto.

    python tests/test_elenco_visto.py
"""
import asyncio
import os
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
for riga in (ROOT / ".env").read_text(encoding="utf-8").splitlines() if (ROOT / ".env").exists() else ():
    if "=" in riga and not riga.lstrip().startswith("#"):
        os.environ[riga.split("=", 1)[0].strip()] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1")

from app import elementi, elenco_visto as V, passi_pc, pc_browser, pc_pagina, ragionamento, riscontro  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:700]}"))


PAGINA = """Browser di Jack, mano 1: «Trattoria» (https://trattoria.test/prenota). Usa questi numeri con pc_browser_clicca (mano 1):
1. link: Home
2. link: Menù
3. link: Prenota un tavolo
4. link: Dove siamo
5. campo di testo: Nome e cognome (obbligatorio) [cursore qui]
6. campo di testo: Telefono (obbligatorio)
7. menu a tendina: Persone (contiene «1») (si sceglie tra: 2, 3, 4, 5)
8. campo di testo: Giorno (obbligatorio, una data)
9. menu a tendina: Ora (contiene «19:00») (si sceglie tra: 19:30, 20:00, 20:30)
10. area di testo: Note (contiene «vicino alla finestra»)
11. casella: Ho letto l'informativa (non spuntata)
12. pulsante: Prenota
(Ci sono piu' campi vuoti: riempili tutti in una volta con pc_passi, dove = browser.)"""


def con(testo=PAGINA, azione="browser_clicca", a=None, stato=None, ok=True):
    s = stato or {"pc_id": "p1", "quaderno": ragionamento.Quaderno("prenota"), "messages": []}
    V.segna(s, "p1", azione, a or {"mano": 1}, {"ok": ok, ("testo" if ok else "errore"): testo})
    return s


s = con()
el = s["elenchi_pc"][("browser", "p1", "1")]
ver(len(el) == 12 and el[5] == ("campo di testo", "Nome e cognome", "") and el[7] == ("menu a tendina", "Persone", "1") and el[11][0] == "casella", "l'elenco si tiene com'e': numero, tipo, nome, che cosa c'e' dentro", el)

# --- il caso vero: tutti i campi giusti, detti male
VERA = [{"fai": "clicca", "nome": "5", "testo": "Mario Verdolini", "invio": False}, {"fai": "clicca", "nome": "6", "testo": "0773 555 0199", "invio": False},
        {"fai": "clicca", "nome": "7", "testo": "4", "invio": False}, {"fai": "clicca", "nome": "8", "testo": "09/01/2027", "invio": False},
        {"fai": "clicca", "nome": "9", "testo": "20:30", "invio": False}, {"fai": "clicca", "nome": "11", "testo": "", "invio": False}, {"fai": "clicca", "nome": "12", "testo": "Prenota", "invio": False}]
fatte = []


async def uno(_st, nome, a):
    fatte.append((nome, a))
    return "Fatto. (CONTROLLO: il campo contiene «x».)\n1. pulsante: Avanti"
testo = asyncio.run(passi_pc.esegui(s, {"dove": "browser", "mano": 1, "passi": VERA}, uno))
ver([n for n, _a in fatte] == ["pc_browser_scrivi"] * 5 + ["pc_browser_clicca"] * 2, "«clicca 5, testo Mario Verdolini»: scrive nel campo 5, spunta la 11, preme la 12", [n for n, _a in fatte])
ver([(a["numero"], a["nome"]) for _n, a in fatte] == [(5, "Nome e cognome"), (6, "Telefono"), (7, "Persone"), (8, "Giorno"), (9, "Ora"), (11, "Ho letto l'informativa"), (12, "Prenota")],
    "col numero e il nome veri", [(a.get("numero"), a.get("nome")) for _n, a in fatte])
ver(testo.startswith("FATTI 7 GESTI SU 7."), "e la fila arriva in fondo", testo)
ver("sostituisci" not in fatte[0][1] and all(not a.get("sostituisci") for _n, a in fatte[2:5]), "in un campo vuoto e in una tendina non c'e' niente da cancellare", fatte)

# --- una scelta messa fra i campi, senza dire quale
SCELTE = "Finestra «Clienti»:\n1. campo di testo: Nome\n2. scelta: Privato (scelta)\n3. scelta: Azienda (non scelta)\n4. pulsante: Salva"


def compila(chiesto, *passi):
    fatte.clear()
    st = con(SCELTE, "schermo_elementi", {}, {"pc_id": "p1", "quaderno": ragionamento.Quaderno(chiesto), "messages": [], "chiesto": chiesto, "user_message": chiesto})
    return asyncio.run(passi_pc.esegui(st, {"dove": "schermo", "passi": [{"fai": "scrivi", "nome": "Nome", "testo": "Verdolini"}, *passi, {"fai": "clicca", "nome": "Salva"}]}, uno))


t = compila("Aggiungi il cliente Verdolini", {"fai": "scrivi", "nome": "Azienda", "testo": ""})
ver(t.startswith("Errore") and "«Azienda»" in t and "e' una scelta" in t and not fatte, "nessuno ha detto quale: si chiede prima di salvare", (t, fatte))
t = compila("Aggiungi il cliente Verdolini, è un'azienda", {"fai": "scrivi", "nome": "Privato", "testo": ""}, {"fai": "scrivi", "nome": "Azienda", "testo": ""})
ver(t.startswith("FATTI 3") and [a.get("nome") for _n, a in fatte] == ["Nome", "Azienda", "Salva"], "l'ha detto lui: si sceglie quella", (t, fatte))
t = compila("Aggiungi il cliente Verdolini", {"fai": "scrivi", "nome": "Note", "testo": ""})
ver(t.startswith("FATTI 2") and "Lasciati com'erano" in t, "un campo vuoto resta vuoto, come prima", t)

# «apri Città, testo Sabaudia»: e' la tendina, non un programma (24/12/2026: cercava un programma chiamato Sabaudia, e poi ne ha fatto una cartella)
CITTA = "Finestra «Nuovo cliente»:\n1. campo di testo: Nome\n2. menu a tendina: Città\n3. pulsante: Salva"


def in_fila(chiesto, *passi, dove="schermo"):
    fatte.clear()
    st = con(CITTA, "schermo_elementi", {}, {"pc_id": "p1", "quaderno": ragionamento.Quaderno(chiesto), "messages": [], "chiesto": chiesto, "user_message": chiesto})
    return asyncio.run(passi_pc.esegui(st, {"dove": dove, "passi": list(passi)}, uno))


t = in_fila("cliente nuovo a Sabaudia", {"fai": "scrivi", "nome": "Nome", "testo": "Mario"}, {"fai": "apri", "nome": "Città", "testo": "Sabaudia"}, {"fai": "clicca", "nome": "Salva"})
ver([(n, a.get("nome"), a.get("testo")) for n, a in fatte] == [("pc_scrivi_testo", "Nome", "Mario"), ("pc_scrivi_testo", "Città", "Sabaudia"), ("pc_clicca_elemento", "Salva", None)], "«apri Città, testo Sabaudia»: sceglie Sabaudia in Città", (t, fatte))
in_fila("apri il blocco note", {"fai": "apri", "nome": "Programma", "testo": "Blocco note"})
ver([n for n, _a in fatte] == ["pc_apri"], "se «Programma» non e' un campo che si vede, apre il programma", fatte)
t = in_fila("guarda", {"fai": "clicca", "nome": "Salva"}, {"fai": "pc_browser_leggi", "cerca": "43"})
ver(t.startswith("Fatto") and [n for n, _a in fatte] == ["pc_clicca_elemento"], "«pc_browser_leggi» in fondo a una fila non la butta via: la pagina arriva gia' letta", (t, fatte))

# --- da solo
i = lambda nome, a, st=None, dopo=None: V.intendi(st or con(), nome, a, dopo)  # noqa: E731
ver(i("pc_browser_clicca", {"mano": 1, "numero": 10, "nome": "Note", "testo": "compleanno"}) == ("pc_browser_scrivi", {"mano": 1, "numero": 10, "nome": "Note", "testo": "compleanno"}),
    "nelle note gia' scritte si aggiunge, non si cancella quello che c'era")
ver(i("pc_browser_clicca", {"mano": 1, "nome": "Prenota", "testo": "Prenota"})[0] == "pc_browser_clicca", "«clicca Prenota, testo Prenota» e' un clic")
ver(i("pc_browser_clicca", {"mano": 1, "nome": "Persone", "mi_aspetto": "4"}) == ("pc_browser_scrivi", {"mano": 1, "nome": "Persone", "testo": "4"}), "«clicca Persone, mi aspetto 4»: vuole il 4")
r = i("pc_browser_clicca", {"mano": 1, "nome": "Persone", "mi_aspetto": "4"}, dopo={"nome": "4"})
ver(r[0] == "pc_browser_scrivi" and r[1]["testo"] == "4", "se il gesto dopo clicca il 4, lo sceglie gia' qui: una tendina di una pagina col clic non si apre", r)
for detto in ("Persone 4", "Persone: 4", "menu a tendina: Persone 4"):   # 25/12/2026: «clicca Interno 6 - Testa Bruno», e non c'era
    ver(i("pc_browser_clicca", {"mano": 1, "nome": detto}) == ("pc_browser_scrivi", {"mano": 1, "nome": "Persone", "testo": "4", "numero": 7}), f"il nome della tendina e la voce insieme: «{detto}»", i("pc_browser_clicca", {"mano": 1, "nome": detto}))
ver(i("pc_browser_clicca", {"mano": 1, "nome": "Persone 9"})[0] == "pc_browser_clicca", "una voce che non c'e' non si inventa")
ver(i("pc_browser_clicca", {"mano": 1, "nome": "Persone", "acceso": True, "voce": "4"}) == ("pc_browser_scrivi", {"mano": 1, "nome": "Persone", "testo": "4"}), "«scegli 4 in Persone»: la voce della tendina")
ver(i("pc_browser_clicca", {"mano": 1, "nome": "5. campo di testo: Nome e cognome (obbligatorio) [cursore qui]"})[1]["numero"] == 5, "ha copiato tutta la riga: il numero e' quello")
ver(i("pc_browser_clicca", {"mano": 1, "numero": 12}) == ("pc_browser_clicca", {"mano": 1, "numero": 12, "nome": "Prenota"}) and i("pc_browser_clicca", {"mano": 1, "numero": 12, "nome": ""})[1]["nome"] == "Prenota",
    "solo il numero: insieme va il nome che c'era scritto accanto", i("pc_browser_clicca", {"mano": 1, "numero": 12}))
for detto in ("n. 6", "numero 6", "#6", " 6. "):
    ver(i("pc_browser_scrivi", {"mano": 1, "nome": detto, "testo": "0773"})[1].get("numero") == 6, f"«{detto}» e' il numero 6", i("pc_browser_scrivi", {"mano": 1, "nome": detto, "testo": "0773"}))
ver(i("pc_browser_clicca", {"mano": 1, "nome": "44"}) == ("pc_browser_clicca", {"mano": 1, "nome": "44"}), "un numero che nell'elenco non c'e' resta un nome")
ver(i("pc_browser_clicca", {"mano": 2, "nome": "5"}) == ("pc_browser_clicca", {"mano": 2, "nome": "5"}), "un'altra finestra ha un altro elenco")
ver(i("pc_browser_clicca", {"mano": 1, "numero": 5, "nome": "Nome e cognome", "testo": "x", "tasto": "destro"})[0] == "pc_browser_clicca", "il clic destro resta un clic")
ver(i("pc_premi_tasti", {"tasti": "5"}) == ("pc_premi_tasti", {"tasti": "5"}) and V.intendi({}, "pc_browser_clicca", {"nome": "5"}) == ("pc_browser_clicca", {"nome": "5"}), "gli altri strumenti, e chi non ha un elenco, non si toccano")
prima = {"mano": 1, "nome": "5", "testo": "Mario"}
i("pc_browser_clicca", prima)
ver(prima == {"mano": 1, "nome": "5", "testo": "Mario"}, "i dati dell'AI non si cambiano di nascosto", prima)

# --- «mi aspetto: Deselezionata», detto di una casella: e' come deve restare, non una scritta da cercare (26/12/2026: «NON si vede», e la prenotazione ferma a un passo dalla fine)
from app import fine_lavoro as _FL, ha_risposto as _HR, pc_pagina as _PP  # noqa: E402

TRENO_ = ("Browser di Jack, mano 1: «Prenota» (https://trenostorico-verdolini.test/prenota). Usa questi numeri con pc_browser_clicca (mano 1):\n1. campo di testo: Telefono (contiene «333 5550142»)\n2. casella: Mandatemi le novità del treno storico (spuntata)\n"
          "3. scelta: Mattina (non scelta)\n4. scelta: Pomeriggio (scelta)\n5. casella: Seggiolino (non spuntata)\n6. pulsante: Prenota i posti")
NOV = "Mandatemi le novità del treno storico"
tr = lambda nome, aspetta, **altro: i("pc_browser_clicca", {"mano": 1, "nome": nome, "mi_aspetto": aspetta, **altro}, con(TRENO_))[1]  # noqa: E731
for detto in ("Deselezionata", "deselezionata.", "non spuntata", "Non selezionata", "senza spunta", "spunta tolta", "la spunta non c'è più", "casella non spuntata", "casella: deselezionata", "è deselezionata", "tolta", "unchecked", "not checked", "deselected", "off", f"{NOV}: non spuntata", "novità deselezionata",
              "(non spuntata)", "nicht angekreuzt", "décochée", "desmarcada"):
    r = tr(f"casella: {NOV}", detto)
    ver(r.get("acceso") is False and "mi_aspetto" not in r, f"va tolta: «{detto}»", r)
for detto in ("Spuntata", "selezionata", "con la spunta", "spunta attiva", "la casella è spuntata", "checked", "yes", "Sì", "Seggiolino spuntato", "Seggiolino: spuntata", "cochée", "marcada", "angekreuzt"):
    r = tr("Seggiolino", detto)
    ver(r.get("acceso") is True and "mi_aspetto" not in r, f"va messa: «{detto}»", r)
for nome, detto in (("Seggiolino", "Seggiolino"), ("Seggiolino", "Prenota i posti"), ("Seggiolino", "Prezzo totale"), ("Seggiolino", "Scegli l'età"), ("Prenota i posti", "OK"), ("Prenota i posti", "Posti prenotati"), ("Pomeriggio", "non scelta"), ("Seggiolino", "Età del bambino"), ("Seggiolino", "118")):
    r = tr(nome, detto)
    ver("acceso" not in r and r["mi_aspetto"] == detto, f"questa e' una scritta da cercare (o una cosa che non si puo' chiedere): «{detto}» dopo «{nome}»", r)
ver(tr("Mattina", "scelta").get("acceso") is True and tr("Seggiolino", "non spuntata", acceso=True).get("mi_aspetto") == "non spuntata" and "mi_aspetto" not in tr("Seggiolino", "spuntata", acceso=True), "una scelta tonda si prende; se si contraddice si lascia com'e'")
for e, detto, bene in (({"n": NOV, "s": "non spuntata"}, "Deselezionata", True), ({"n": NOV, "s": "spuntata"}, "Deselezionata", False), ({"n": NOV, "s": "spuntata"}, f"{NOV} spuntata", True), ({"n": NOV, "s": "spuntata"}, NOV, None), ({"n": "Prenota"}, "spuntata", None)):
    ver(_PP.com_e_adesso(detto, e) is bene, f"e sul PC lo stesso: «{detto}», ed e' {e.get('s')}", _PP.com_e_adesso(detto, e))
for nome in (NOV, "Prenoto anche il pranzo", "Confermo di aver letto le condizioni", "Iscrivimi alla newsletter", "Salva i miei dati per la prossima volta", "Aggiungi il seggiolino", "Sign up for our news"):
    st = con(TRENO_.replace(NOV, nome))
    r = i("pc_browser_clicca", {"mano": 1, "nome": nome}, st)[1]
    _FL.gesto(st, "pc_browser_clicca", r, "Browser di Jack, mano 1: «Prenota» (https://trenostorico-verdolini.test/prenota) (CONTROLLO: ora e' non spuntata.)")
    ver(r["nome"] == f"casella: {nome}" and not _HR.finale(r["nome"]) and not st.get("concluso"), f"«{nome}» comincia come il pulsante che chiude, ed e' una casella: non ha finito niente", (r, st.get("concluso")))
ver(i("pc_browser_clicca", {"mano": 1, "nome": "Prenota i posti"}, con(TRENO_))[1]["nome"] == "Prenota i posti" and _HR.finale("Prenota i posti") and i("pc_browser_clicca", {"mano": 1, "nome": "Seggiolino"}, con(TRENO_))[1]["nome"] == "Seggiolino", "gli altri nomi restano come sono")

# --- quando «5» e' proprio il cinque
CALENDARIO = "Finestra «Calendario»:\n" + "\n".join(f"{n}. pulsante: {n - 2}" for n in range(3, 33))
CALCOLATRICE = "Adesso, finestra «Calcolatrice»:\n" + "\n".join(f"{n}. pulsante: {x}" for n, x in enumerate(["Cancella", "Diviso", "Sette", "Otto", "Nove", "Per", "Quattro", "Cinque", "Sei", "Uno", "Due", "Tre"], 1))
ver(i("pc_clicca_elemento", {"nome": "9"}, con(CALENDARIO, "schermo_elementi", {})) == ("pc_clicca_elemento", {"nome": "9"}), "il giorno 9 del calendario e' il giorno 9")
ver(i("pc_clicca_elemento", {"nome": "5"}, con(CALCOLATRICE, "schermo_elementi", {})) == ("pc_clicca_elemento", {"nome": "5"}), "il 5 della calcolatrice e' il 5, anche se si chiama «Cinque»")
ver(i("pc_clicca_elemento", {"nome": "12"}, con(CALCOLATRICE, "schermo_elementi", {}))[1].get("numero") == 12, "un numero di due cifre no")

# --- sullo schermo, e gli elenchi cercati
SCHERMO = "Adesso, finestra «Clienti» (usa questi numeri con pc_clicca_elemento):\n1. pulsante: Salva\n2. testo: Persone\n3. menu a tendina: Persone (contiene «1»)\n4. campo di testo: Telefono (contiene «06 1»)\n5. scelta: Azienda (non scelta)"
s = con(SCHERMO, "schermo_clicca_elemento", {})
ver(i("pc_clicca_elemento", {"nome": "Telefono", "testo": "333"}, s) == ("pc_scrivi_testo", {"nome": "Telefono", "testo": "333", "sostituisci": True}), "anche nei programmi")
ver(i("pc_clicca_elemento", {"nome": "Persone", "testo": "4"}, s)[0] == "pc_scrivi_testo", "fra la scritta «Persone» e la tendina, per scrivere vale la tendina")
ver(i("pc_clicca_elemento", {"nome": "5"}, s)[1] == {"nome": "Azienda", "numero": 5}, "«5» e' la scelta Azienda")
s = con("Browser di Jack, mano 1: «T» (https://t). Per cliccare usa:\n6. campo di testo: Telefono (obbligatorio)", "browser_elementi", {"mano": 1, "cerca": "tel"}, con())
ver(len(s["elenchi_pc"][("browser", "p1", "1")]) == 12, "un elenco cercato non fa dimenticare gli altri numeri, se sono gli stessi")
s = con("Browser di Jack, mano 1: «T» (https://t). Per cliccare usa:\n1. campo di testo: Telefono (obbligatorio)", "browser_elementi", {"mano": 1, "cerca": "tel"}, con())
ver(len(s["elenchi_pc"][("browser", "p1", "1")]) == 1, "con un Jack di prima, che ricomincia da 1, vale solo l'ultimo")
s = con("Browser di Jack, mano 1: «Altra» (https://t/altra):\n1. link: Torna", "browser_clicca", {"mano": 1}, con())
ver(s["elenchi_pc"][("browser", "p1", "1")] == {1: ("link", "Torna", "")}, "una pagina nuova sostituisce tutto")
s = con("Di «Salva» ce n'e' piu' d'uno. Eccoli:\n1. pulsante: Salva — nel punto 10, 20\n4. pulsante: Salva — nel punto 90, 20", "schermo_clicca_elemento", {"nome": "Salva"}, con(SCHERMO, "schermo_elementi", {}), ok=False)
ver(4 in s["elenchi_pc"][("schermo", "p1", "")] and s["elenchi_pc"][("schermo", "p1", "")][4][0] == "pulsante", "anche l'elenco che sta dentro un errore", s["elenchi_pc"])

# --- il clic nel campo, e il passo dopo
s = con()
a = {"mano": 1, "numero": 5, "nome": "Nome e cognome"}
ver(V.gia_li(s, "pc_browser_clicca", a) == "", "il primo clic si fa")
n = V.nota(s, "pc_browser_clicca", a, "Browser di Jack, mano 1: …")
ver("pc_browser_scrivi con mano 1, numero 5" in n and "«Nome e cognome»" in n, "e si dice subito come ci si scrive", n)
ver(V.gia_li(s, "pc_browser_clicca", a).startswith("NON RIFATTO") and "adesso scrivici" in V.gia_li(s, "pc_browser_clicca", a).lower(), "il secondo di fila no: il cursore e' gia' li'", V.gia_li(s, "pc_browser_clicca", a))
ver(V.gia_li(s, "pc_browser_clicca", {"mano": 1, "numero": 6, "nome": "Telefono"}) == "" and V.gia_li(s, "pc_browser_clicca", {**a, "doppio": True}) == "", "un altro campo, o un doppio clic, si'")
V.nota(s, "pc_browser_scrivi", {**a, "testo": "Mario"}, "Fatto.")
ver(V.gia_li(s, "pc_browser_clicca", a) == "", "dopo averci scritto si puo' tornare a cliccarlo")
ver(V.nota(s, "pc_browser_clicca", {"mano": 1, "numero": 12, "nome": "Prenota"}, "Fatto.") == "" and V.nota(s, "pc_browser_clicca", a, "Errore: non c'e'") == "", "niente note dopo un pulsante o un errore")
ver(V.gia_li(s, "pc_browser_clicca", a) == "", "un clic non riuscito si puo' rifare")

# --- i numeri del browser di Jack restano gli stessi
el = lambda i, n, t="link", **k: {"i": i, "t": t, "n": n, "v": "", "s": "", **k}  # noqa: E731
tutta = [el(100, "Home"), el(101, "Menù"), el(102, "Nome", "campo di testo"), el(103, "Telefono", "campo di testo"), el(104, "Prenota", "pulsante")]
m = {"numero": 1, "elementi": [], "vista": None}
righe = lambda dati, **k: [r for r in pc_browser._mostra(m, {"url": "https://t/p", "parte": 7, **dati}, **k).splitlines() if r[:1].isdigit()]  # noqa: E731
ver(righe({"elementi": tutta})[2] == "3. campo di testo: Nome", "il primo elenco conta da 1")
ver(righe({"elementi": [tutta[3]]}, cerca="tel") == ["4. campo di testo: Telefono"], "in un elenco cercato ognuno tiene il suo numero", righe({"elementi": [tutta[3]]}, cerca="tel"))
ver(pc_browser._trova(m, 3, "")["n"] == "Nome" and pc_browser._trova(m, 5, "Prenota")["n"] == "Prenota", "e valgono ancora anche gli altri")
errore = el(200, "Il nome e' obbligatorio", "pulsante")
ver(righe({"elementi": [*tutta[:3], errore, *tutta[3:]]}) == ["1. link: Home", "2. link: Menù", "3. campo di testo: Nome", "6. pulsante: Il nome e' obbligatorio", "4. campo di testo: Telefono", "5. pulsante: Prenota"],
    "quello che compare in mezzo prende un numero nuovo e non sposta gli altri")
rifatta = [{**e, "i": e["i"] + 500} for e in tutta]
ver([r.split(".")[0] for r in righe({"elementi": rifatta})] == ["1", "2", "3", "4", "5"], "se il sito ridisegna tutto, le stesse cose tengono i loro numeri", righe({"elementi": rifatta}))
ver(pc_browser._trova(m, 3, "")["i"] == 602, "e il numero porta a quella che c'e' adesso")
doppi = [el(1, "Aggiungi", "pulsante"), el(2, "Aggiungi", "pulsante"), el(3, "Aggiungi", "pulsante")]
m2, m = m, {"numero": 1, "elementi": [], "vista": None}
righe({"elementi": doppi}); righe({"elementi": [{**e, "i": e["i"] + 50} for e in doppi]})
ver([pc_browser._trova(m, k, "")["i"] for k in (1, 2, 3)] == [51, 52, 53], "anche tre cose con lo stesso nome, nello stesso ordine")
ver(righe({"elementi": [el(9, "Torna")], "parte": 8}) == ["1. link: Torna"], "una pagina nuova ricomincia da 1")
try:
    pc_browser._trova(m, 3, ""); ver(False, "un numero della pagina di prima non vale piu'")
except pc_browser.ErroreBrowser as exc:
    ver("non c'è il numero 3" in str(exc), "un numero della pagina di prima non vale piu'", exc)
m = m2
pc_browser._in_fila(m, "s1")
righe({"elementi": [el(900, "Grazie")], "parte": 9})
ver(pc_browser._trova(m, 3, "", m["di_allora"])["n"] == "Nome", "dentro una fila valgono i numeri di quando e' cominciata")

# --- «clicca» con un testo, sul PC (l'elemento e' comparso dopo: il server non lo conosceva)
ver(pc_browser._da_scriverci(el(1, "Persone", "menu a tendina"), {"numero": 1, "voce": "No", "acceso": False, "invio": True}) == {"numero": 1, "testo": "No"}, "la tendina prende la voce, e senza Invio")
ver(pc_browser._da_scriverci(el(1, "Nome", "campo di testo"), {"testo": "Mario", "invio": True}) == {"testo": "Mario"}, "il campo prende il testo")
ver(pc_browser._da_scriverci(el(1, "Accetto", "casella"), {"testo": "sì"}) is None and pc_browser._da_scriverci(el(1, "Cerca", "campo di testo"), {"testo": "Cerca"}) is None and
    pc_browser._da_scriverci(el(1, "Consenso", "casella"), {"voce": "No", "acceso": False}) is None, "una casella, o il nome ripetuto, no")

# --- «mi aspetto: spuntata»
ver(pc_pagina.com_e_adesso("spuntata", {"s": "spuntata"}) is True and pc_pagina.com_e_adesso("spuntata", {"s": "non spuntata"}) is False and pc_pagina.com_e_adesso("non spuntata", {"s": "non spuntata"}) is True,
    "«spuntata» si guarda nella casella")
ver(pc_pagina.com_e_adesso("Riepilogo", {"s": "spuntata"}) is None and pc_pagina.com_e_adesso("spuntata", {"s": ""}) is None and pc_pagina.com_e_adesso("spuntata", None) is None, "il resto si cerca nella pagina, come sempre")

# --- un campo gia' pieno: scriverci vuol dire metterci questo al suo posto (24/12/2026: «333 5550101333 5550142», salvato e detto fatto)
RUBRICA = """Adesso, finestra «Scheda di Anna Verdolini» (cambiata). Usa questi numeri con pc_clicca_elemento:
1. campo di testo: Nome (contiene «Anna»)
2. campo di testo: Telefono (contiene «333 5550101»)
3. campo di testo: Email (contiene «anna@posta.test»)
4. campo di testo: Note (contiene «chiamare la sera»)
5. campo di testo: Indirizzo
6. area di testo: Messaggio (contiene «ciao»)
7. pulsante: Salva"""


def scheda(chiesto="Nella rubrica cambia il numero di Anna Verdolini: adesso e' 333 5550142"):
    return con(RUBRICA, "schermo_clicca", {}, {"pc_id": "p1", "quaderno": ragionamento.Quaderno(chiesto), "messages": [], "user_message": chiesto})


def al_posto(a, s=None):
    return V.intendi(s or scheda(), "pc_scrivi_testo", a)[1].get("sostituisci") is True


ver(al_posto({"numero": 2, "nome": "Telefono", "testo": "333 5550142"}) and al_posto({"nome": "Telefono", "testo": "333 5550142", "sostituisci": False}), "il numero nuovo va al posto del vecchio")
ver(al_posto({"numero": 3, "testo": "a.verdolini@posta.test"}) and al_posto({"numero": 1, "testo": "Annamaria"}), "anche una mail, o un nome")
ver(not al_posto({"numero": 5, "testo": "via dei Tigli 9"}), "in un campo vuoto si scrive e basta")
ver(not al_posto({"numero": 4, "testo": "o il sabato"}) and not al_posto({"numero": 6, "testo": "come stai?"}), "nelle note e nei messaggi quello che c'e' resta")
ver(not al_posto({"numero": 1, "testo": " Maria"}) and not al_posto({"numero": 1, "testo": ", detta Nina"}), "uno spazio o una virgola davanti: va in coda")
ver(al_posto({"numero": 2, "testo": "+39 333 5550142"}), "«+39…» e' un numero, non un'aggiunta")
ver(not al_posto({"numero": 1, "testo": "Maria"}, scheda("al nome di Anna aggiungi Maria")) and al_posto({"numero": 2, "testo": "333 5550142"}, scheda("aggiungi il numero nuovo di Anna, 333 5550142")), "«aggiungi»: un nome si allunga, un numero no")
s = scheda()
V.segna(s, "p1", "schermo_scrivi_testo", {"nome": "Nome"}, {"ok": True, "testo": "PAUSA: l'utente ha mosso il mouse. Hai scritto solo «An».\n\n" + RUBRICA})
ver(not al_posto({"numero": 1, "testo": "namaria"}, s), "interrotto a meta': il resto va in coda")
s = scheda()
V.intendi(s, "pc_clicca_elemento", {"numero": 2, "nome": "Telefono"})
s["clic_nel_campo"] = ("pc_clicca_elemento", "1", pc_pagina.corto("Telefono"))
ver(al_posto({"testo": "333 5550142"}, s), "senza dire dove: nel campo appena cliccato", s.get("clic_nel_campo"))

# --- l'indirizzo e' quello scritto dall'utente, anche se l'AI lo copia male
C = "Sul sito corsi-verdolini.test guarda quando comincia il corso di ceramica"
for scritto, giusto in (("cors-verdolini.test", "corsi-verdolini.test"), ("https://cors-verdolini.test/corsi", "https://corsi-verdolini.test/corsi"), ("www.corsi-verdollini.test", "www.corsi-verdolini.test"),
                        ("corsi-verdolini.test", "corsi-verdolini.test"), ("https://www.corsi-verdolini.test/ceramica", "https://www.corsi-verdolini.test/ceramica"), ("prenota.corsi-verdolini.test", "prenota.corsi-verdolini.test"),
                        ("https://altrosito.test/", "https://altrosito.test/")):
    ver(V.indirizzo(scritto, C) == giusto, f"«{scritto}» → «{giusto}»", V.indirizzo(scritto, C))
ver(V.indirizzo("facebook.com", "apri facebok.com") == "facebook.com", "se ha sbagliato l'utente un nome famoso, vale quello giusto", V.indirizzo("facebook.com", "apri facebok.com"))
ver(V.indirizzo("https://posta.test", "manda una mail a mario@poste.test") == "https://posta.test", "una mail non e' un sito")

# --- i numeri degli elenchi dei programmi
S = lambda n, t="Button", x=10, y=10, **k: {"n": n, "t": t, "x": x, "y": y, "p": False, "v": "", "s": "", **k}  # noqa: E731
finestra = {"finestra": "Clienti", "hwnd": 0, "elementi": [S("Nuovo"), S("Salva", x=60), S("Nome", "Edit", y=40), S("Telefono", "Edit", y=70), S("Salva", x=200)]}
riscontro.visto = lambda _d: None
from app import posto  # noqa: E402
posto.letto = lambda _d: None
num = lambda testo: [r.strip() for r in testo.splitlines() if r[:1].isdigit()]  # noqa: E731
ver(num(elementi.formatta(finestra))[3] == "4. campo di testo: Telefono", "l'elenco intero", num(elementi.formatta(finestra)))
ver(num(elementi.formatta(finestra, "tel")) == ["4. campo di testo: Telefono"], "quello cercato ha gli stessi numeri", num(elementi.formatta(finestra, "tel")))
elementi._interroga = lambda *_a, **_k: finestra
ver(elementi.elemento(2, "Salva")["x"] == 60 and elementi.elemento(3, "")["n"] == "Nome", "e valgono tutti")
try:
    elementi.elemento(None, "Salva"); ver(False, "due con lo stesso nome")
except elementi.Tanti as exc:
    ver(num(str(exc))[0].startswith("2. pulsante: Salva") and num(str(exc))[1].startswith("5. pulsante: Salva"), "due con lo stesso nome: si dicono coi numeri che hanno gia'", exc)

# --- «clicca Ceramica», e Ceramica sta nel menu a tendina «Corso» ancora chiuso (25/12/2026: rifatta uguale tre volte)
CORSI = ("Browser di Jack, mano 1: «Corsi Verdolini» (https://corsi-verdolini.test/iscrizione). Usa questi numeri con pc_browser_clicca (mano 1):\n1. link: Home\n3. link: Iscriviti\n"
         "5. menu a tendina: Corso (obbligatorio) (contiene «Scegli un corso») (si sceglie tra: Inglese base, Yoga, Ceramica, Fotografia)\n9. scelta: Giovedì 20:30 (non scelta)\n13. pulsante: Iscriviti")
SCELTA = ("pc_browser_scrivi", {"mano": 1, "numero": 5, "nome": "Corso", "testo": "Ceramica"})
for a in ({"numero": 5, "nome": "Ceramica"}, {"nome": "Ceramica"}, {"nome": "ceramica", "acceso": True}, {"numero": 7, "nome": "Ceramica"}):
    r = V.intendi(con(CORSI), "pc_browser_clicca", {"mano": 1, **a})
    ver(r == SCELTA, f"una voce della tendina chiusa si sceglie: {a}", r)
for a in ({"nome": "Iscriviti"}, {"nome": "Corso", "numero": 5}, {"nome": "Pittura"}, {"nome": "Ceramica", "acceso": False}, {"nome": "Ceramica", "doppio": True}):
    r = V.intendi(con(CORSI), "pc_browser_clicca", {"mano": 1, **a})
    ver(r[0] == "pc_browser_clicca", f"questo resta un clic: {a}", r)
DUE = CORSI + "\n14. menu a tendina: Secondo corso (contiene «Nessuno») (si sceglie tra: Ceramica, Yoga)"
ver(V.intendi(con(DUE), "pc_browser_clicca", {"mano": 1, "nome": "Ceramica"})[0] == "pc_browser_clicca", "due tendine con la stessa voce: non si tira a indovinare")
ver(V.intendi(con(DUE), "pc_browser_clicca", {"mano": 1, "nome": "Ceramica", "numero": 14})[1].get("numero") == 14, "col numero, quella")
ver(V.intendi(con(CORSI + "\n15. link: Ceramica"), "pc_browser_clicca", {"mano": 1, "nome": "Ceramica"})[0] == "pc_browser_clicca", "se c'e' un link con quel nome, e' quello")
scelto = CORSI.replace("Scegli un corso»", "Ceramica»").replace("Yoga, Ceramica,", "Yoga, Scegli un corso,")
ver(V.intendi(con(scelto), "pc_browser_clicca", {"mano": 1, "nome": "Ceramica"}) == SCELTA, "gia' scelta: sceglierla di nuovo non cambia niente")
fatte.clear()
asyncio.run(passi_pc.esegui(con(CORSI), {"dove": "browser", "mano": 1, "passi": [{"fai": "clicca", "nome": "Corso"}, {"fai": "clicca", "nome": "Ceramica"}, {"fai": "clicca", "nome": "Giovedì 20:30"}]}, uno))
ver([(n, a.get("nome"), a.get("testo")) for n, a in fatte] == [("pc_browser_scrivi", "Corso", "Ceramica"), ("pc_browser_clicca", "Giovedì 20:30", None)], "«clicca Corso» e poi «clicca Ceramica»: la sceglie, con un gesto solo", fatte)
ver(V.intendi(con(CORSI), "pc_browser_clicca", {"mano": 1, "nome": "Corso"}, {"nome": "Iscriviti"})[0] == "pc_browser_clicca", "se dopo c'e' un'altra cosa, no")

# --- «scrivi 333 5550142, nome Telefono», senza numero: il testo finiva dov'era il cursore, in «Nome» (25/12/2026)
SCHEDA = "Finestra «Modifica contatto»:\n1. campo di testo: Nome (contiene «Anna Verdolinl»)\n2. campo di testo: Telefono (contiene «333 5550101»)\n3. campo di testo: Città (contiene «Viterbo»)\n4. pulsante: Salva"
sc = lambda t=SCHEDA, **k: con(t, "schermo_elementi", {}, {"pc_id": "p1", "quaderno": ragionamento.Quaderno("x"), "messages": [], **k})  # noqa: E731
d = lambda a, s=None: V.dove_scrivere(s or sc(), "pc_scrivi_testo", a)  # noqa: E731
ver(d({"testo": "333 5550142", "nome": "Telefono"}) == {"testo": "333 5550142", "nome": "Telefono", "numero": 2}, "col solo nome: il campo dell'elenco", d({"testo": "333 5550142", "nome": "Telefono"}))
ver(d({"testo": "Terni", "nome": "campo di testo: citta"})["numero"] == 3, "anche col tipo davanti e senza accento", d({"testo": "Terni", "nome": "campo di testo: citta"}))
for a in ({"testo": "x"}, {"testo": "x", "nome": "Note"}, {"testo": "x", "nome": "Salva"}, {"testo": "x", "nome": "Telefono", "serie": "s1"}, {"testo": "x", "nome": "Telefono", "numero": 1}):
    ver(d(dict(a)) == a, f"questo resta com'e': {a}", d(dict(a)))
ver(V.dove_scrivere(sc(), "pc_clicca_elemento", {"nome": "Telefono"}) == {"nome": "Telefono"}, "un clic resta un clic")
NOTE = "Finestra «Senza titolo - Blocco note»:\n1. area di testo: Editor di testo\n2. voce di menu: File"
ver(V.tanti_campi(sc()) and not V.tanti_campi(sc(NOTE)) and not V.tanti_campi(sc(clic_nel_campo=("pc_clicca_elemento", "1", "nome"))) and not V.tanti_campi({}),
    "con piu' campi il nome conta; con uno solo, o appena cliccato, basta il cursore")


# --- quello che c'e' gia' scritto non si perde, e quello che si aggiunge va in coda (25/12/2026)
PIENA = ("Finestra «Cliente»:\n1. campo di testo: Nome (contiene «Anna»)\n2. campo di testo: Note (contiene «chiamare la sera»)\n3. area di testo: Descrizione (contiene «un testo lungo»)\n"
         "4. campo di testo: Indirizzo (contiene «via Roma 12, 04016 Sabaudia»)\n5. campo di testo: Telefono (contiene «333 5550101»)\n6. pulsante: Salva")
clic = lambda numero, testo, chiesto="metti a posto la scheda": V.intendi(con(PIENA, "schermo_elementi", {}, {"pc_id": "p1", "quaderno": ragionamento.Quaderno(chiesto), "messages": [], "user_message": chiesto}),  # noqa: E731
                                                                           "pc_clicca_elemento", {"numero": numero, "testo": testo})
for numero, testo, chiesto, via in ((2, "vuole la fattura", "metti a posto la scheda", False), (3, "vuole la fattura", "metti a posto la scheda", False), (4, "via Verdi 3, 04016 Sabaudia", "ha cambiato casa", True),
                                    (5, "333 5550142", "ha cambiato numero", True), (1, "Maria", "al nome aggiungi Maria", False), (5, "333 5550142", "aggiungi il numero nuovo, 333 5550142", True), (1, "Annamaria", "si chiama Annamaria", True)):
    r = clic(numero, testo, chiesto)
    ver(r[0] == "pc_scrivi_testo" and bool(r[1].get("sostituisci")) == via, f"un clic con un testo, campo {numero}: {'al posto di quello che c e' if via else 'quello che c e resta'}", r)
LISTA = "Finestra «spesa.txt - Blocco note»:\n1. area di testo: Editor di testo (contiene «pane latte»)\n2. scheda: spesa.txt (aperta)\n3. voce di menu: File"
in_coda = lambda chiesto, a=None, t=LISTA, **k: V.dove_scrivere(con(t, "schermo_elementi", {}, {"pc_id": "p1", "quaderno": ragionamento.Quaderno(chiesto), "messages": [], "user_message": chiesto, **k}),  # noqa: E731
                                                                 "pc_scrivi_testo", a or {"testo": "uova"})
for chiesto in ("Aggiungi uova alla lista che ho aperto nel blocco note", "nella lista aperta aggiungi anche le uova", "add eggs to the list I have open", "Füge Eier hinzu", "aggiungi uova in fondo alla lista e dopo salva",
                "aggiungi uova e, prima di chiudere, salva", "add eggs and after that save"):
    ver(in_coda(chiesto) == {"testo": "uova", "numero": 1, "nome": "Editor di testo"}, f"«{chiesto}»: nel testo aperto, che va in fondo", in_coda(chiesto))
for chiesto in ("aggiungi uova in cima alla lista", "aggiungi uova qui", "aggiungi uova dopo latte", "add eggs here", "aggiungi uova sotto a pane", "scrivi uova", "cosa c'è nella lista?"):
    r = in_coda(chiesto)
    ver(r == {"testo": "uova"} or "in cima" in chiesto and r == {"testo": "uova", "numero": 1, "nome": "Editor di testo", "in_cima": True}, f"«{chiesto}»: il posto lo sceglie lui, o l'AI (in cima ci pensa il PC)", r)
ver(in_coda("aggiungi uova", t=LISTA.replace(" (contiene «pane latte»)", "")) == {"testo": "uova"} and in_coda("aggiungi uova", t=PIENA) == {"testo": "uova"}, "un foglio vuoto, o piu' campi: com'era")
ver(in_coda("aggiungi uova e burro", testo_scritto="uova") == {"testo": "uova"} and in_coda("aggiungi uova", {"testo": "uova", "sostituisci": True}) == {"testo": "uova", "sostituisci": True}, "se ha gia' cominciato a scrivere va avanti da li'")
ver(in_coda("aggiungi uova", t=LISTA.replace("Editor di testo", "(senza nome)")).get("numero") == 1, "un testo senza nome si trova col numero", in_coda("aggiungi uova", t=LISTA.replace("Editor di testo", "(senza nome)")))


async def al_pc(versione, a, t=SCHEDA, **k):
    """Dall'ordine dell'AI a quello che arriva al computer."""
    from app import ai_router
    arrivati, vero, elenco = [], ai_router.collegamento_pc.chiedi, ai_router.collegamento_pc.elenco

    async def finto(utente, pc, azione, dati=None, attesa=0):
        arrivati.append((azione, {x: y for x, y in (dati or {}).items() if x in ("numero", "nome", "testo", "sostituisci")}))
        return {"ok": True, "testo": "Scritto (11 caratteri).\n\nAdesso, " + t[0].lower() + t[1:], "finestre": []}
    ai_router.collegamento_pc.chiedi = finto
    ai_router.collegamento_pc.elenco = lambda utente: [{"id": "p1", "nome": "PC1", "acceso": True, "versione": versione}]
    k = {"chiesto": "Cambia il numero di Anna: adesso è 333 5550142", "user_message": "Cambia il numero di Anna: adesso è 333 5550142", **k}
    s = sc(t, username="u", luogo_pc={"pc": "p1", "pc_nome": "PC1"}, modo="auto",
           schermo_ok={"p1"}, schermo_usato=True, pc_utente=[{"id": "p1", "nome": "PC1", "acceso": True, "versione": versione}], **k)
    try:
        return arrivati, await asyncio.wait_for(ai_router._esegui_schermo(s, "pc_scrivi_testo", a), 20)
    finally:
        ai_router.collegamento_pc.chiedi, ai_router.collegamento_pc.elenco = vero, elenco


az, r = asyncio.run(al_pc("18", {"testo": "333 5550142", "nome": "Telefono"}))
ver(az == [("schermo_scrivi_testo", {"testo": "333 5550142", "nome": "Telefono", "numero": 2, "sostituisci": True})], "al computer il nome del campo arriva, e il numero nuovo va al posto del vecchio", (az, r))
az, r = asyncio.run(al_pc("18", {"testo": "333 5550142", "nome": "Cellulare"}))
ver([x[1].get("nome") for x in az] == ["Cellulare"] and "ho scritto dov'era il cursore" not in r, "un nome che nell'elenco non c'e', con piu' campi: lo cerca il computer", (az, r))
az, r = asyncio.run(al_pc("9", {"testo": "333 5550142", "nome": "Telefono"}))
ver([x[0] for x in az] == ["schermo_clicca_elemento", "schermo_scrivi_testo"] and az[0][1]["numero"] == 2, "anche con un Jack di prima sul computer", az)
az, r = asyncio.run(al_pc("18", {"testo": "latte", "nome": "Blocco note"}, NOTE))
ver("nome" not in az[-1][1] and "«Blocco note» non c'era: ho scritto dov'era il cursore" in r, "un campo solo: scrive li', e lo dice", (az, r))
FOGLIO = "Finestra «spese.xlsx - Excel»:\n(Tabella, colonne: A | B)\n1. riga: A1 Voce | B1 Quanto\n2. riga: A2 Pane | B2 3\n3. pulsante: Salva"
az, r = asyncio.run(al_pc("18", {"testo": "12,50", "nome": "B7"}, FOGLIO))
ver([x[1].get("nome") for x in az] == ["B7"], "in un foglio «B7» arriva al computer: prima il testo finiva nella casella dov'era il cursore", (az, r))
az, r = asyncio.run(al_pc("18", {"testo": "latte"}, NOTE))
ver("nome" not in az[-1][1] and "dov'era il cursore" not in r, "senza nome, come sempre", (az, r))
UOVA = "Aggiungi uova alla lista che ho aperto nel blocco note"
az, r = asyncio.run(al_pc("18", {"testo": "uova"}, LISTA, chiesto=UOVA, user_message=UOVA))
ver(az == [("schermo_scrivi_testo", {"testo": "uova", "nome": "Editor di testo", "numero": 1})], "«aggiungi uova alla lista aperta»: al computer arriva in quale testo, e che si aggiunge", (az, r))

# ---- «cambia la descrizione in Filtro olio»: quella di prima va via, anche se e' un campo dove di solito si aggiunge
PRODOTTO = "Finestra «Magazzino»:\n1. campo di testo: Codice (contiene «FLT-2040»)\n2. area di testo: Descrizione (contiene «Filtro aria»)\n3. campo di testo: Note (contiene «Cliente dal 2019»)\n4. pulsante: Salva"
LUNGA = PRODOTTO.replace("Cliente dal 2019", "Cliente dal 2019, preferisce essere chiamato la mattina presto e non il sabato")
for chiesto, campo, testo, si, t in (
        ("Cambia la descrizione del prodotto in Filtro olio", "Descrizione", "Filtro olio", True, PRODOTTO), ("Correggi le note di Anna: vuole la fattura", "Note", "Vuole la fattura", True, PRODOTTO),
        ("Al posto della nota di prima metti: vuole la fattura", "Note", "Vuole la fattura", True, PRODOTTO), ("Replace the description with Oil filter", "Descrizione", "Oil filter", True, PRODOTTO),
        ("Cambia il telefono di Anna e nelle note scrivi che vuole la fattura", "Note", "Vuole la fattura", False, PRODOTTO), ("Cambia il telefono, note: vuole la fattura", "Note", "Vuole la fattura", False, PRODOTTO),
        ("Nelle note di Anna scrivi che vuole la fattura", "Note", "Vuole la fattura", False, PRODOTTO), ("Modifica le note di Anna aggiungendo che vuole la fattura", "Note", "Vuole la fattura", False, PRODOTTO),
        ("Correggi le note di Anna: vuole la fattura", "Note", "Vuole la fattura", False, LUNGA)):
    az, r = asyncio.run(al_pc("18", {"testo": testo, "nome": campo}, t, chiesto=chiesto, user_message=chiesto))
    ver(len(az) == 1 and bool(az[0][1].get("sostituisci")) is si, f"«{chiesto[:52]}»: {'prende il posto di quello di prima' if si else 'quello di prima resta'}", (az, r))
    nome_, a_ = V.intendi(sc(t, chiesto=chiesto, user_message=chiesto), "pc_clicca_elemento", {"nome": campo, "testo": testo})
    ver(nome_ == "pc_scrivi_testo" and bool(a_.get("sostituisci")) is si, "e lo stesso se arriva come un clic con un testo", (nome_, a_))

# ---- «aggiungi luca@… ai partecipanti»: quello che c'e' resta (25/12/2026: il campo pieno si svuotava)
for chiesto, campo, dentro, testo, voluto in (
        ("Aggiungi luca@verdolini.test ai partecipanti della riunione", "Partecipanti", "anna@verdolini.test", "luca@verdolini.test", "anna@verdolini.test, luca@verdolini.test"),
        ("Aggiungi luca@verdolini.test ai partecipanti", "Partecipanti", "anna@verdolini.test; ugo@verdolini.test", "luca@verdolini.test", "anna@verdolini.test; ugo@verdolini.test; luca@verdolini.test"),
        ("Aggiungi anche la stanza 14 alla prenotazione", "Stanze", "12", "14", "12, 14"),
        ("Aggiungi un secondo numero ad Anna: 333 5550142", "Telefono", "333 5550101", "333 5550142", "333 5550101, 333 5550142"),
        ("Aggiungi il contatto Anna Verdolini, telefono 333 5550142", "Telefono", "333 5550101", "333 5550142", "333 5550142"),
        ("Cambia il numero di Anna: adesso è 333 5550142", "Telefono", "333 5550101", "333 5550142", "333 5550142"),
        ("Aggiungi 2 bambini alla prenotazione", "Persone", "4", "2", "2")):
    for a in ({"numero": 1, "nome": campo, "testo": testo}, {"nome": "1", "testo": testo}):
        s = {"pc_id": "PC1", "chiesto": chiesto, "user_message": chiesto}
        V.segna(s, "PC1", "schermo_clicca_elemento", {}, {"ok": True, "testo": f"Cliccato.\n\nAdesso, finestra «Prova»:\n1. campo di testo: {campo} (contiene «{dentro}»)\n2. campo di testo: Altro\n3. pulsante: Salva"})
        nome, r = V.intendi(s, "pc_scrivi_testo", a)
        ver(r["testo"] == voluto and r.get("sostituisci") is True, f"«{chiesto[:52]}» dove c'e' «{dentro}»: «{voluto}»", r)
# ---- il testo nuovo ha gia' dentro quello che c'e': e' il valore intero, non un'aggiunta (25/12/2026: «preferisce il piano alto preferisce il piano alto; culla»)
for dentro, testo, si in (("preferisce il piano alto", "preferisce il piano alto; culla necessaria", True), ("Preferisce  il piano alto", "preferisce il piano alto, culla", True), ("2", "3", True), ("08/01/2027", "09/01/2027", True),
                          ("12,50 €", "13,00 €", True), ("21:00", "20:30", True), ("piano alto", "Culla. Preferisce il piano alto", True), ("latte", "latte", True), ("333 5550101", "333 5550142", False), ("latte", "uova", False),
                          ("", "uova", False), ("al", "altro", False), ("piano alto", "culla", False), ("333", "5550142", False), ("pane e latte", "latte", False)):
    ver(V.pc_pagina.tutto_intero(testo, dentro) is si, f"«{dentro}» → «{testo}»: {'prende il suo posto' if si else 'non si decide da qui'}")
CULLA = "La signora Grassi si ferma una notte in più e vuole la culla: sistema la sua prenotazione"
az, r = asyncio.run(al_pc("18", {"testo": "preferisce il piano alto; culla", "nome": "Note"}, PRODOTTO.replace("Cliente dal 2019", "preferisce il piano alto"), chiesto=CULLA, user_message=CULLA))
ver(az[0][1].get("sostituisci") is True, "e al computer arriva cosi', anche con un Jack di prima", (az, r))
t0 = time.time()
for a, b in (("a" * 20000, "a" * 20000), ("1" * 9000, "1." * 4000), ("ciao " * 4000, "ciao " * 3999)):
    V.pc_pagina.tutto_intero(a, b)
ver(time.time() - t0 < 0.5, "con testi enormi resta svelto", time.time() - t0)
# ---- un menu col nome accentato: «Città» si sceglie come «Provincia»
for menu in ("Città", "Provincia"):
    s = {"pc_id": "PC1", "chiesto": "scegli Latina", "user_message": "scegli Latina"}
    V.segna(s, "PC1", "schermo_clicca_elemento", {}, {"ok": True, "testo": f"Cliccato.\n\nAdesso, finestra «Prova»:\n1. campo di testo: Nome\n2. menu a tendina: {menu} (contiene «Roma») (si sceglie tra: Roma, Latina, Viterbo)\n3. pulsante: Salva"})
    nome, r = V.intendi(s, "pc_clicca_elemento", {"nome": "Latina"})
    ver(nome == "pc_scrivi_testo" and r.get("testo") == "Latina" and r.get("numero") == 2, f"«Latina» nel menu «{menu}»", (nome, r))

# --- il blocco note di Windows 11 riapre da solo gli appunti di ieri: una cosa nuova va in un foglio nuovo, se l'utente non ha chiesto di continuare quelli (25/12/2026)
BLOCCO = "Aperto blocco note.\n\nAdesso, finestra «*appunto di ieri - Blocco note» (usa questi numeri con pc_clicca_elemento):\n1. area di testo: Editor di testo (contiene «appunto di ieri: chiamare Anna») [cursore qui]\n" \
         "2. scheda: appunto di ieri. Modificato. (aperta)\n3. scheda: conti\n4. pulsante: OK"


def aperto(chiesto, cosa="blocco note", ok=True):
    s = {"pc_id": "p1", "user_message": chiesto, "quaderno": ragionamento.Quaderno(chiesto), "messages": []}
    V.segna(s, "p1", "schermo_apri", {"cosa": cosa}, {"ok": ok, ("testo" if ok else "errore"): BLOCCO})
    return s


s = aperto("Clicca Salva", ok=False)
ver(s["elenchi_pc"][("schermo", "p1", "")][4] == ("pulsante", "OK", "") and s["blocco_aperto"] is False, "il primo elenco di tutti arriva con un gesto non riuscito: si tiene, e non si ferma niente", s)
SPESA = {"testo": "Spesa:\n- latte\n- pane"}
for frase in ("Apri il blocco note e scrivi la lista della spesa: latte, pane, uova", "apri blocco note, scrivi ciao e salvalo sul desktop come prova.txt", "Apri il Blocco note, scrivi la spesa e aggiungi anche il pane",
              "apri il blocco note e scrivi gli appunti della riunione di oggi", "apri il blocco note e scrivi la mia lista della spesa: latte", "Open notepad and write my shopping list: milk, bread",
              "Öffne den Editor und schreib eine Einkaufsliste", "ouvre le bloc-notes et écris une liste de courses", "abre el bloc de notas y escribe la lista de la compra", "abra o bloco de notas e escreva a lista de compras",
              "apri il blocco note e scrivi una poesia sul mare, con in cima il titolo e in fondo la firma", "Apri il blocco note e scrivi la spesa, scrivi anche la data",
              "Apri il blocco note e scrivi che ho già scritto a Marta", "Apri il blocco note e scrivi che mi servono due cose in più", "Open notepad and write that I have already started",
              "apri il blocco note e in un foglio nuovo scrivi ciao"):
    ver(V.foglio_nuovo(aperto(frase), "pc_scrivi_testo", SPESA), f"«{frase[:70]}»: roba nuova, foglio nuovo")
for frase in ("apri il blocco note e aggiungi uova alla lista", "Apri il blocco note e continua la lettera", "apri il blocco note e correggi il testo", "apri il blocco note, nella lista scrivi anche uova",
              "apri il blocco note e scrivi nella nota di ieri: chiamare Anna", "open notepad and add milk to my list", "open notepad and continue the letter", "apri il blocco note, cancella tutto e scrivi ciao",
              "apri il blocco note e scrivi in fondo: richiamare Anna", "Apri il blocco note e in fondo scrivi chiamare Luca", "Apri il blocco note, sotto a quello che c'è scrivi «chiamare Luca»",
              "Apri il blocco note e scrivi sotto l'ultima riga chiamare Luca", "Apri il blocco note e inserisci anche il numero di Marta", "Apri il blocco note e scrivi una riga in più: chiamare Luca",
              "Nel blocco note già aperto scrivi chiamare Luca", "vai sul blocco note che ho già aperto e scrivi chiamare Luca", "Open the notepad that is already open and write call Luca", "Riapri il blocco note di prima e scrivi nella lista", "Öffne den Editor und schreib in der Liste Eier", "ouvre le bloc-notes et ajoute des oeufs", "abre el bloc de notas y añade huevos a la lista", "apri il blocco note e scrivi qui il numero di Anna"):
    ver(not V.foglio_nuovo(aperto(frase), "pc_scrivi_testo", SPESA), f"«{frase[:70]}»: vuole quello che c'e'")
NUOVA = "Apri il blocco note e scrivi: aggiungi il sale alla lista"
ver(V.foglio_nuovo(aperto(NUOVA), "pc_scrivi_testo", {"testo": "aggiungi il sale alla lista"}), "le parole da scrivere non sono ordini")
s = aperto(NUOVA := "Apri il blocco note e scrivi ciao")
for come, a in (("con «sostituisci», che cancellerebbe gli appunti", {"testo": "ciao", "sostituisci": True}), ("detto il campo", {"testo": "ciao", "numero": 1, "nome": "Editor di testo"})):
    ver(V.foglio_nuovo(s, "pc_scrivi_testo", a), f"anche {come}")
ver(not V.foglio_nuovo(s, "pc_scrivi_testo", {"testo": "", "invio": True}) and not V.foglio_nuovo(s, "pc_premi_tasti", {"tasti": "ctrl+n"}) and not V.foglio_nuovo({**s, "testo_scritto": "ciao"}, "pc_scrivi_testo", {"testo": "e poi"}),
    "un Invio da solo, i tasti, o la seconda cosa che scrive: no")
V.segna(s, "p1", "schermo_clicca_elemento", {"numero": 4, "nome": "OK"}, {"ok": True, "testo": BLOCCO})
ver(V.foglio_nuovo(s, "pc_scrivi_testo", {"testo": "ciao"}), "chiuso l'avviso con «OK» vale ancora")
V.segna(s, "p1", "schermo_clicca_elemento", {"numero": 3, "nome": "conti"}, {"ok": True, "testo": BLOCCO})
ver(not V.foglio_nuovo(s, "pc_scrivi_testo", {"testo": "ciao"}), "e' andato lui in un'altra scheda: scrive li'")
s = aperto(NUOVA)
V.segna(s, "p1", "schermo_scrivi_testo", {"testo": "ciao"}, {"ok": True, "testo": "Scritto (4 caratteri)."})
ver(not V.foglio_nuovo(s, "pc_scrivi_testo", {"testo": "e poi"}), "ha gia' scritto: il resto va li' di seguito")
ver(not V.foglio_nuovo(aperto(NUOVA, "calcolatrice"), "pc_scrivi_testo", {"testo": "12*3="}) and not V.foglio_nuovo(aperto(NUOVA, "C:\\Documenti\\lista.txt"), "pc_scrivi_testo", {"testo": "uova"})
    and not V.foglio_nuovo(aperto(NUOVA, ok=False), "pc_scrivi_testo", {"testo": "ciao"}), "un altro programma, un file suo, o non si e' aperto: no")

# ---------------------------------------------------------------- «6» nel menu «Interno» e' «6 - Testa Bruno» (25/12/2026)
INTERNI = ["1 - Rossi Anna", "2 - Bassi Carla", "6 - Testa Bruno", "16 - Testa Maria", "21 - De Luca Ivo"]
for detto, campo, voluta in (("6", "Interno", "6 - Testa Bruno"), ("interno 6", "Interno", "6 - Testa Bruno"), ("1", "Interno", "1 - Rossi Anna"), ("Testa Bruno", "Interno", "6 - Testa Bruno"), ("bruno testa", "Interno", "6 - Testa Bruno"),
                             ("Testa", "Interno", ""), ("3", "Interno", ""), ("6 - Testa Bruno", "Interno", ""), ("", "Interno", ""), ("De Luca", "", "21 - De Luca Ivo"), ("interno", "Interno", "")):
    ver(V.pc_pagina.voce_detta(INTERNI, detto, campo) == voluta, f"«{detto}» nel menu: {voluta or 'non si decide da qui'}", V.pc_pagina.voce_detta(INTERNI, detto, campo))
ver(V.pc_pagina.voce_detta(["10:00", "10:30", "11:00"], "10") == "10:00" and V.pc_pagina.voce_detta(["10:30", "11:00"], "10") == "", "«10» fra 10:00 e 10:30 sono le dieci in punto; se le dieci non ci sono, non si indovina")
ver(V.pc_pagina.voce_detta(["2 persone", "12 persone", "2 bambini"], "2") == "", "«2» fra persone e bambini: non si indovina")
CONDOMINIO = ("Finestra «Condominio». Per cliccare usa pc_clicca_elemento:\n1. voce di elenco: 2 | Bassi Carla | 1231\n2. menu a tendina: Interno (contiene «1 - Rossi Anna») (si sceglie tra: 2 - Bassi Carla, 6 - Testa Bruno, 16 - Testa Maria)\n"
              "3. campo di testo: Metri cubi\n4. pulsante: Registra lettura")
s = con(CONDOMINIO, "schermo_elementi", {}, {"pc_id": "p1", "user_message": "metti le letture"})
for quale, a in (("scrive «6» nel menu", ("pc_scrivi_testo", {"nome": "Interno", "testo": "6"})), ("un clic col testo «6»", ("pc_clicca_elemento", {"nome": "Interno", "testo": "6"}))):
    r = V.intendi(s, *a)
    ver(r[0] == "pc_scrivi_testo" and r[1].get("testo") == "6 - Testa Bruno", f"{quale}: sceglie «6 - Testa Bruno»", r)
r = V.intendi(s, "pc_scrivi_testo", {"nome": "Interno", "testo": "1"})
ver(r[1].get("testo") == "1 - Rossi Anna", "e «1» e' quella che c'e' gia', che fra le altre scelte non si legge", r)
r = V.intendi(s, "pc_scrivi_testo", {"nome": "Interno", "testo": "Testa"})
ver(r[1].get("testo") == "Testa", "«Testa», che sono due: decide chi guarda il menu", r)

# ---------------------------------------------------------------- «metti Buon compleanno Pina invece di Auguri Pina»
FIORI = "Browser di Jack, mano 1: «Fiori» (https://fiori.test/ordine):\n1. area di testo: Biglietto (contiene «Auguri Pina»)\n2. campo di testo: Firma (contiene «Ada»)\n3. pulsante: Salva la consegna"
for chiesto, testo, via in (("nel biglietto metti Buon compleanno Pina invece di Auguri Pina", "Buon compleanno Pina", True), ("scrivi «Buon compleanno Pina» al posto di «Auguri Pina»", "Buon compleanno Pina", True),
                            ("cambia Auguri Pina in Buon compleanno Pina", "Buon compleanno Pina", True), ("write Happy birthday Pina instead of Auguri Pina", "Happy birthday Pina", True), ("schreib Alles Gute Pina statt Auguri Pina", "Alles Gute Pina", True),
                            ("nel biglietto aggiungi da tutti noi", "da tutti noi", False), ("nel biglietto scrivi da tutti noi", "da tutti noi", False), ("nel biglietto c'è Auguri Pina, aggiungi con affetto", "con affetto", False)):
    r = V.intendi(con(FIORI, "browser_apri", {"mano": 1}, {"pc_id": "p1", "user_message": chiesto}), "pc_browser_scrivi", {"mano": 1, "nome": "Biglietto", "testo": testo})
    ver(bool(r[1].get("sostituisci")) == via, f"«{chiesto}»: {'il testo vecchio va via' if via else 'quello che c e resta'}", r)

# ---------------------------------------------------------------- «Segna la quota come pagata», e il numero era quello di «Togli il pagamento» (26/12/2026)
QUOTE = {13: ("menu a tendina", "Mese", "Dicembre"), 14: ("pulsante", "Open", ""), 15: ("pulsante", "Segna come pagata", ""), 16: ("pulsante", "Togli il pagamento", ""), 17: ("scheda", "Condomini", ""), 18: ("scheda", "Letture acqua", ""), 19: ("scheda", "Quote", "aperta")}
SALVA = {1: ("pulsante", "Salva", ""), 2: ("pulsante", "Salva e chiudi", ""), 3: ("pulsante", "Annulla", ""), 4: ("pulsante", "Elimina", ""), 5: ("link", "Contatti", "")}
for elenco, n, spiega, vale in ((QUOTE, 16, "Segna la quota di Conti Sara come pagata per dicembre", 15), (QUOTE, 18, "Apri la scheda Quote", 19), (SALVA, 3, "Salva le modifiche", 1), (SALVA, 3, "Salva e chiudi la finestra", 2), (SALVA, 4, "Clicco su «Annulla»", 3),
                                (QUOTE, 15, "Segna la quota di Conti Sara come pagata per dicembre", 0), (QUOTE, 16, "Tolgo il pagamento di Sara", 0), (QUOTE, 16, "Correggo il pagamento segnato per sbaglio", 0), (QUOTE, 14, "Apro il menu del mese", 0),
                                (QUOTE, 14, "Segna pagata la quota", 0), (SALVA, 3, "Chiudi senza salvare", 0), (SALVA, 1, "Salva e chiudi la scheda", 0), (SALVA, 5, "Vedo i contatti", 0), (QUOTE, 13, "Segna come pagata", 0), (QUOTE, 99, "Segna come pagata", 0), (QUOTE, 16, "", 0)):
    ver(V._il_suo_numero(elenco, {"numero": n, "spiegazione": spiega}) == vale, f"«{spiega}» col {n}: {'il ' + str(vale) if vale else 'resta quello'}", V._il_suo_numero(elenco, {"numero": n, "spiegazione": spiega}))
for in_piu in ({"nome": "Togli il pagamento"}, {"testo": "x"}, {"doppio": True}):
    ver(V._il_suo_numero(QUOTE, {"numero": 16, "spiegazione": "Segna come pagata", **in_piu}) == 0, f"con {in_piu} non si cambia")
PRESA = "Adesso, finestra «Condominio Verdolini» (usa questi numeri con pc_clicca_elemento):\n1. voce di elenco: 3 | Conti Sara | Da pagare (scelta)\n2. pulsante: Segna come pagata\n3. pulsante: Togli il pagamento"
r = V.intendi(con(PRESA, "schermo_elementi", {}, {"pc_id": "p1", "user_message": "segna che Conti Sara ha pagato"}), "pc_clicca_elemento", {"numero": 3, "spiegazione": "Segna la quota di Conti Sara come pagata"})
ver(r[1].get("numero") == 2 and r[1].get("nome") == "Segna come pagata", "e prima di cliccare il numero diventa quello giusto", r)

t0 = time.time()
for lungo in ("segna " * 60, "a" * 300, "«" * 300, "clicco " * 40):
    for _ in range(20):
        V._il_suo_numero({**{i: ("pulsante", f"Segna {i} come {'x' * 40}", "") for i in range(300)}, 900: ("pulsante", "Zeta", "")}, {"numero": 900, "spiegazione": lungo})
ver(time.time() - t0 < 2, "trecento pulsanti: resta svelto", f"{time.time() - t0:.1f} s")
t0 = time.time()
for lungo in ("invece di " * 3000, "auguri pina con " * 2000, "a" * 30000, "6 - " * 5000):
    V._al_posto_di_quello({"user_message": lungo}, "Auguri Pina", "Buon compleanno"), V.pc_pagina.voce_detta(INTERNI, lungo), V.pc_pagina.voce_detta([lungo[:200] + str(i) for i in range(300)], "6")
ver(time.time() - t0 < 1.5, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")

# ---------------------------------------------------------------- un clic, da solo, su una tendina gia' scelta (26/12/2026, con un'AI vera: «Treno», ed era gia' sul treno giusto)
TRENO = ("Browser di Jack, mano 1: «Treno Storico Verdolini» (https://trenostorico-verdolini.test/prenota). Usa questi numeri con pc_browser_clicca (mano 1):\n1. link: Home\n"
         "2. menu a tendina: Treno (contiene «lunedì 29 marzo, mattina») (si sceglie tra: «Scegli», «lunedì 29 marzo, pomeriggio»)\n3. menu a tendina: Dove salite (contiene «Scegli») (si sceglie tra: Ponte Alto, Borgo Nuovo)\n"
         "4. menu a tendina: Ordina per (contiene «Prezzo»)\n5. campo di testo: Adulti\n6. pulsante: Prenota")
s = con(TRENO, "browser_apri", {"mano": 1}, {"pc_id": "p1", "user_message": "prenota il treno di Pasquetta"})
r = V.gia_li(s, "pc_browser_clicca", {"mano": 1, "numero": 2, "nome": "menu a tendina: Treno"})
ver(r.startswith("NON CLICCATO") and "«lunedì 29 marzo, mattina»" in r and "pomeriggio" in r and '"nome": "Treno"' in r and "vai avanti" in r, "«clicca Treno», ed e' gia' scelto: dice che cosa c'e', e come si cambia", r)
ver(V.gia_li(s, "pc_browser_clicca", {"numero": 2}).startswith("NON CLICCATO"), "anche col numero solo")
for chi, a in (("ancora su «Scegli»: le voci le dice il PC", {"mano": 1, "nome": "Dove salite"}), ("un menu fatto coi pulsanti: il clic lo apre", {"mano": 1, "nome": "Ordina per"}), ("un pulsante", {"mano": 1, "nome": "Prenota"}),
               ("un campo", {"mano": 1, "nome": "Adulti"}), ("una voce da scegliere", {"mano": 1, "nome": "Treno", "testo": "lunedì 29 marzo, pomeriggio"}), ("dentro una fila lo sa gia' passi_pc", {"mano": 1, "nome": "Treno", "serie": "s"}),
               ("col tasto destro", {"mano": 1, "nome": "Treno", "tasto": "destro"})):
    ver(V.gia_li(s, "pc_browser_clicca", a) == "", f"si clicca: {chi}", V.gia_li(s, "pc_browser_clicca", a))
s = con(CONDOMINIO, "schermo_elementi", {}, {"pc_id": "p1", "user_message": "metti le letture"})
ver(V.gia_li(s, "pc_clicca_elemento", {"numero": 2, "nome": "Interno"}) == "", "in un programma il clic apre la tendina: si fa")

print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
