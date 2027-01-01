"""Un foglio Excel che c'e' gia', dalla frase dell'utente al file (app/pronti_fogli.py, app/nel_foglio.py, 25/12/2026): «le torte costano 2 euro in piu', tranne quelle senza glutine»,
«riporta nell'elenco il telefono di ogni bambino», «compilami la colonna Arrivati». Con le cartelle vere (finte) di file_pc.py, senza AI."""
import datetime
import json
import os
import pathlib
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_API_KEY="", ANTHROPIC_API_KEY="", R2_ACCOUNT_ID="", JACK_PC_DATI=tempfile.mkdtemp(), JACK_SENZA_CORNICE="1")
os.environ.setdefault("SECRET_KEY", "prova")

import asyncio  # noqa: E402

import openpyxl  # noqa: E402

from app import ai_router as R, cestino, collegamento_pc, file_pc as F, fine_lavoro, pc_strumenti, pronti_fogli as P, ragionamento  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:1800]}")


# ---------------------------------------------------------------- dalle parole alla chiamata
LISTINO = "Foglio «Listino»: nomi delle colonne alla riga 1: A «Reparto», B «Prodotto», C «Prezzo», D «Note»; 13 righe di dati, dalla 2 alla 14; l'ultima: Reparto: Biscotti | Prodotto: Cantucci, 300 g | Prezzo: 8."
GITA = "Foglio «Foglio1»: nomi delle colonne alla riga 1: A «Nome», B «Telefono», C «Allergie», D «Pagato»; 9 righe di dati, dalla 2 alla 10; l'ultima: Nome: Zani Pietro."
ORDINE = "Foglio «Ordine»: nomi delle colonne alla riga 1: A «Codice», B «Articolo», C «Ordinati», D «Arrivati»; 9 righe di dati, dalla 2 alla 10; l'ultima: Codice: D019 | Articolo: Panna da montare | Ordinati: 9."
CASSA = "Foglio «Dicembre»: nomi delle colonne alla riga 3: A «Data», B «Negozio», C «Importo», D «Totale»; 9 righe di dati, dalla 4 alla 12; l'ultima: Data: 24/12/2026 | Negozio: Bar; si calcola da sola D (=D11+C12); totali alla riga 13: C «310»."


def prima(chiesto, com_e, file="Documenti/x.xlsx"):
    cc = P.chiamate(chiesto, file, com_e)
    return json.JSONDecoder().raw_decode(cc[0].split(" con ", 1)[1])[0] if cc else {}


for frase, com_e, voluta in (
        ("listino.xlsx, sul desktop. Le torte intere costano 2 euro in più, tranne quelle senza glutine. Aggiorna i prezzi, il resto non cambia.", LISTINO,
         {"che": "scrivi", "quale": "torte intere", "tutte": True, "tranne": "senza glutine", "colonna": "Prezzo", "valore": "+2"}),
        ("Metti 2 euro in più alle torte intere in listino.xlsx, tranne la caprese e la millefoglie", LISTINO, {"che": "scrivi", "quale": "torte intere", "tutte": True, "tranne": ["caprese", "millefoglie"], "colonna": "Prezzo", "valore": "+2"}),
        ("Nel listino.xlsx sul desktop fai uno sconto del 10% sui biscotti", LISTINO, {"che": "scrivi", "quale": "biscotti", "tutte": True, "colonna": "Prezzo", "valore": "-10%"}),
        ("Aumenta di 50 centesimi tutti i prezzi di listino.xlsx", LISTINO, {"che": "scrivi", "tutte": True, "colonna": "Prezzo", "valore": "+0,50"}),
        ("Aggiungi 1 euro al prezzo dei biscotti in listino.xlsx", LISTINO, {"che": "scrivi", "quale": "biscotti", "tutte": True, "colonna": "Prezzo", "valore": "+1"}),
        ("Raise all the prices in listino.xlsx by 5%", LISTINO, {"che": "scrivi", "tutte": True, "colonna": "Prezzo", "valore": "+5%"}),
        ("Nei Documenti, cartella Gita, c'è l'elenco dei bambini (elenco gita.xlsx). Dovresti riportare nell'elenco, per ogni bambino, il telefono del genitore e le allergie. Dove c'è già scritto qualcosa non toccare.", GITA,
         {"che": "compila", "righe": [{"Nome": "…", "Telefono": "…", "Allergie": "…"}], "solo_vuote": True}),
        ("Nei Documenti trovi ordine dicembre.xlsx e, nella cartella Consegne, le bolle in PDF. Compilami la colonna Arrivati con quanti pezzi sono arrivati di ogni articolo.", ORDINE,
         {"che": "compila", "righe": [{"Codice": "…", "Arrivati": "…"}], "solo_vuote": True}),
        ("Aggiungi a cassa.xlsx nei Documenti la spesa di oggi: supermercato 45,90", CASSA, {"che": "aggiungi", "righe": [{"Data": "…", "Negozio": "…", "Importo": "…"}]}),
        ("Add a row to cassa.xlsx: 25/12/2026, Bakery, 12.50", CASSA, {"che": "aggiungi", "righe": [{"Data": "…", "Negozio": "…", "Importo": "…"}]}),
        ("Ordina elenco gita.xlsx per nome", GITA, {"che": "ordina", "colonna": "Nome"}),
        ("Nel file soci.xlsx cambia il telefono di Rossi in 333 5550100", GITA, {"che": "scrivi", "quale": "Rossi", "colonna": "Telefono", "valore": "333 5550100"}),
        ("In elenco gita.xlsx metti il telefono di Amato Leo a 333 5550311", GITA, {"che": "scrivi", "quale": "Amato Leo", "colonna": "Telefono", "valore": "333 5550311"})):
    c = prima(frase, com_e)
    ver(c == {"file": ["Documenti/x.xlsx"], **voluta} and P.vuole(frase) and P.dentro(frase), f"la chiamata giusta: «{frase[:80]}»", (c, P.vuole(frase), P.dentro(frase)))
c = prima("Increase the cake prices in listino.xlsx by 2 euro", LISTINO)
ver(c.get("valore") == "+2" and c.get("quale", "").startswith("<"), "di chi si parla non si capisce: resta un vuoto, non tutto il listino", c)
c = prima("In listino.xlsx aggiungi una colonna col prezzo scontato del 20%", LISTINO)
ver(c.get("che") == "colonna", "una colonna nuova non e' uno sconto da fare", c)
for frase in ("Con i prezzi di listino.xlsx compila il modulo del sito", "Quanto ho speso a dicembre? Il file è cassa.xlsx", "Crea un file presenze.xlsx sul desktop con le ore di questa settimana", "Leggimi cassa.xlsx", ""):
    ver(not P.dentro(frase), f"li' dentro non c'e' niente da cambiare: «{frase[:70]}»")
for detta, voluta in (({"file": "x.xlsx", "che": "aggiungi_riga", "righe": '[{"Data": "oggi"}]'}, {"che": "aggiungi", "righe": [{"Data": "oggi"}], "file": ["x.xlsx"]}),
                      ({"file": ["x.xlsx"], "che": "modifica", "quale": "Rossi", "colonna": "Tel", "valore": ""}, {"che": "scrivi", "svuota": True}), ({"righe": {"Nome": "A"}}, {"che": "aggiungi", "file": ["Desktop/unico.xlsx"]}),
                      ({"che": "aggiungi_colonna", "colonna": "Totale", "valori": "=A*B"}, {"che": "colonna", "nome_colonna": "Totale"}), ({"che": "ordina", "colonna": "Nome", "al_contrario": "false"}, {"che": "ordina", "al_contrario": False}),
                      ({"che": "scrivi", "righe": [{"quale": "A", "Tel": "1"}]}, {"che": "compila"}), ({"azione": "leggi"}, {"che": "guarda"}), ({"valore": "+2", "tutte": "true", "colonna": "Prezzo"}, {"che": "scrivi", "tutte": True})):
    v = P.per_il_pc(detta, ["Desktop/unico.xlsx"])
    ver(v["azione"] == "foglio" and all(v.get(k) == x for k, x in voluta.items()), f"detta male, si capisce: {json.dumps(detta, ensure_ascii=False)[:90]}", v)

# ---------------------------------------------------------------- sul computer
BASE = pathlib.Path(tempfile.mkdtemp()).resolve()   # su GitHub il percorso arriva scritto corto (RUNNER~1)
CASA = BASE / "Marta"
SC, DOC = CASA / "Desktop", CASA / "Documenti"
for x in (SC, DOC / "Gita", CASA / "Download"):
    x.mkdir(parents=True)
F.Path.home = staticmethod(lambda: CASA)
pc_strumenti.Path.home = F.Path.home
vere = pc_strumenti._di_sistema
pc_strumenti._di_sistema = lambda p: p != BASE and BASE not in p.parents and vere(p)
F._VERE.update(desktop=SC, download=CASA / "Download", documenti=DOC)
cestino.WINDOWS, cestino.SU_MAC, cestino._CESTINI = False, False, []
F._nel_cestino = lambda p: p.unlink()   # mai nel Cestino vero


def crea(p, righe, foglio="Foglio1", formati=None):
    w = openpyxl.Workbook()
    f = w.active
    f.title = foglio
    for r in righe:
        f.append(r)
    for c, codice in (formati or {}).items():
        for casella in f[c][1:]:
            casella.number_format = codice
    w.save(p)


def griglia(p):
    return [[c.value for c in r] for r in openpyxl.load_workbook(p).active.iter_rows()]


domande, chieste = [], []


async def chiedi(utente, pc, azione, a=None, attesa=0, **_):
    chieste.append(dict(a or {}))
    return pc_strumenti.esegui(azione, dict(a or {}))


async def si(stato, *a, **k):
    domande.append(a)
    return ""


async def niente(*a, **k):
    return None

collegamento_pc.chiedi, R._autorizza, R._conferma_messaggio, R._al_via, collegamento_pc.consenti = chiedi, si, si, niente, niente


def stato(chiesto, versione="22"):
    return {"username": "marta", "conv_id": "c1", "chi": None, "modo": "auto", "messages": [{"role": "user", "content": chiesto}], "media": [], "passi": [], "prefs": {}, "chiesto": chiesto, "user_message": chiesto,
            "sul_pc": True, "quaderno": ragionamento.Quaderno(chiesto), "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": versione, "sistema": "Windows"}],
            "luogo_pc": {"pc": "pc1", "tipo": "sessione"}, "progetto_codice": None, "chieste": frozenset(), "chieste_pc": frozenset({"file"}), "nomi_attivi": "pc_foglio", "ricevute": [], "comincia": time.time()}


def usa(s, nome="pc_foglio", **a):
    return asyncio.run(R._esegui_sistema(s, nome, a))


T = [["Reparto", "Prodotto", "Prezzo", "Note"], ["Torte intere", "Torta di mele", 22, None], ["Torte intere", "Torta di carote (senza glutine)", 25, None], ["Torte intere", "Torta caprese", 26, "senza glutine"],
     ["Torte intere", "Millefoglie", 28.5, "solo su ordinazione"], ["A fetta", "Fetta di torta di mele", 3.5, None], ["Biscotti", "Cantucci, 300 g", 8, None]]
lis = SC / "listino.xlsx"
crea(lis, T, "Listino", {"C": '#,##0.00\\ "€"'})
CHIESTO = "listino.xlsx, sul desktop. Le torte intere costano 2 euro in più, tranne quelle senza glutine. Aggiorna i prezzi, il resto non cambia."
s = stato(CHIESTO)
asyncio.run(R._fogli_nominati(s, "pc1", CHIESTO))
ver(list(s["fogli_visti"]) == ["Desktop/listino.xlsx"] and "«Prezzo»" in s["fogli_visti"]["Desktop/listino.xlsx"], "com'e' fatto il foglio si guarda prima di cominciare", s.get("fogli_visti"))
nota = P.pronte(CHIESTO, s["fogli_visti"])
ver('"tranne": "senza glutine"' in nota and "c'e' gia'" in nota, "e in fondo alla richiesta c'e' la chiamata gia' scritta", nota)
chiamata = json.JSONDecoder().raw_decode(nota.split("pc_foglio con ", 1)[1])[0]
prima_byte = lis.read_bytes()
r = usa(s, **chiamata)
ver([x[2] for x in griglia(lis)[1:]] == [24, 25, 26, 30.5, 3.5, 8] and not domande and "da 22" in r and "Lasciate com'erano 2 righe" in r, "i prezzi giusti sono cambiati, quelli senza glutine no, senza chiedere niente", (r, griglia(lis), domande))
ver(not P.manca(s, CHIESTO), "e «fatto» adesso e' vero", s.get("fatto_ai_file"))
r = usa(s, "pc_file_cambia", azione="annulla")
ver(lis.read_bytes() == prima_byte, "«annulla» lo rimette com'era, byte per byte", r)
s = stato(CHIESTO)
asyncio.run(R._fogli_nominati(s, "pc1", CHIESTO))
no = P.manca(s, CHIESTO)
ver("non e' cambiato" in no and '"valore": "+2"' in no, "ha detto «fatto» e il foglio e' com'era: glielo si dice, con la chiamata pronta", no)
ver("non e' cambiato" in fine_lavoro.manca(s, "Fatto! Ho aggiornato i prezzi delle torte intere nel listino.\n"), "e lo dice il controllo di fine lavoro", fine_lavoro.manca(stato(CHIESTO), "Fatto!"))
r = usa(s, file="Desktop/listino.xlsx", che="scrivi", quale="torte intere", tutte=True, colonna="Costo", valore="+2")
ver(r.startswith("Errore") and "«Prezzo»" in r and "Non ho cambiato niente" in r and lis.read_bytes() == prima_byte, "una colonna che non c'e': il foglio non si tocca, e gli si dice com'e' fatto", r)
r = usa(s, che="guarda", file="Desktop/listino.xlsx")
ver("Foglio «Listino»" in r and not s.get("file_provati", [])[1:], "guardare non e' cambiare", (r, s.get("file_provati")))

# «Quanto costa…?» non e' un permesso di scrivere
s = stato("Quanto costa la torta di mele nel listino.xlsx sul desktop?")
r = usa(s, file="Desktop/listino.xlsx", che="scrivi", quale="Torta di mele", colonna="Prezzo", valore="23")
ver(r.startswith("NON CAMBIATO") and lis.read_bytes() == prima_byte, "una domanda non cambia il file", r)

# quello che non ha chiesto si chiede, con davanti che cosa cambierebbe
domande.clear()
s = stato("Ordina il listino.xlsx sul desktop per prodotto")
r = usa(s, file="Desktop/listino.xlsx", che="togli", quale="Cantucci")
ver(len(domande) == 1 and "Cantucci" in str(domande[0]), "togliere una riga che non ha nominato: si chiede, e si vede quale", domande)
lis.write_bytes(prima_byte)
domande.clear()
r = usa(s, file="Desktop/listino.xlsx", che="ordina", colonna="Prodotto")
ver([x[1] for x in griglia(lis)[1:]][:2] == ["Cantucci, 300 g", "Fetta di torta di mele"] and not domande, "metterlo in ordine l'ha chiesto: si fa", (r, griglia(lis)))

# la prima nota: una riga nuova, i totali si aggiornano
cassa = DOC / "cassa.xlsx"
w = openpyxl.Workbook()
f = w.active
f.title = "Dicembre"
for riga in (["Data", "Negozio", "Importo"], [datetime.date(2026, 12, 3), "Ferramenta", 12.5], [datetime.date(2026, 12, 9), "Farmacia", 8.4], ["Totale", None, "=SUM(C2:C3)"]):
    f.append(riga)
for q in ("A2", "A3"):
    f[q].number_format = "dd/mm/yyyy"
for q in ("C2", "C3", "C4"):
    f[q].number_format = '#,##0.00\\ "€"'
w.save(cassa)
CHIESTO = "Aggiungi a cassa.xlsx nei Documenti la spesa di oggi, 25/12/2026: supermercato 45,90"
s = stato(CHIESTO)
r = usa(s, file="Documenti/cassa.xlsx", che="aggiungi", righe=[{"Data": "25/12/2026", "Negozio": "supermercato", "Importo": "45,90"}])
g = griglia(cassa)
ver(g[3][0] == datetime.datetime(2026, 12, 25) and g[3][2] == 45.9 and g[4][2] == "=SUM(C2:C4)" and "66,80" in r, "la riga nuova sta prima del totale, con data e importo veri, e il totale la conta", (g, r))

# l'elenco della gita: rifatto da capo come file nuovo, diventa quello che c'e', riempito
gita = DOC / "Gita" / "elenco gita.xlsx"
crea(gita, [["Nome", "Telefono", "Allergie", "Pagato"], ["Amato Leo", None, None, "sì"], ["Bini Carlotta", "333 5550301", None, "sì"], ["Rinaldi Bea", None, None, "no"]])
CHIESTO = ("Nei Documenti, cartella Gita, ci sono l'elenco dei bambini (elenco gita.xlsx) e i moduli. Dovresti riportare nell'elenco, per ogni bambino, il telefono del genitore e le allergie che trovi nel suo modulo. "
           "Dove nell'elenco c'è già scritto qualcosa non toccare. Se a uno manca il modulo scrivimi il nome in un file a parte, chiamalo da richiamare.")
s = stato(CHIESTO)
asyncio.run(R._fogli_nominati(s, "pc1", CHIESTO))
ver(list(s.get("fogli_visti") or {}) == ["Documenti/Gita/elenco gita.xlsx"], "il foglio si trova anche col nome capito a meta'", s.get("fogli_visti"))
risposte = []
nuovo = {"formato": "excel", "titolo": "elenco gita", "fogli": [{"nome": "Gita", "righe": [["Nome", "Telefono", "Allergie", "Pagato"], ["Amato Leo", "333 5550311", "nessuna", "sì"], ["Bini Carlotta", "333 5550399", "latte", "sì"], ["Rinaldi Bea", "", "", "no"]]}]}
suo = P.al_suo_posto(CHIESTO, nuovo["fogli"], s["fogli_visti"])
ver(suo and suo["file"] == ["Documenti/Gita/elenco gita.xlsx"] and suo["solo_vuote"], "un foglio nuovo con le stesse colonne: e' il suo da riempire", suo)
r = usa(s, **suo)
g = griglia(gita)
ver(g[1][:3] == ["Amato Leo", "333 5550311", "nessuna"] and g[2][:3] == ["Bini Carlotta", "333 5550301", "latte"] and g[3][1:3] == [None, None], "riempito, senza toccare quello che c'era gia'", (g, r))
ver("Rinaldi Bea" in r and "Restano vuote" in r and "333 5550301" in r, "e si dice chi resta senza, e che cosa non e' stato toccato", r)
ver(sorted(x.name for x in gita.parent.iterdir()) == ["elenco gita.xlsx"], "nessun file in piu'")
s = stato(CHIESTO)
asyncio.run(R._fogli_nominati(s, "pc1", CHIESTO))
crea(gita, [["Nome", "Telefono", "Allergie", "Pagato"], ["Amato Leo", None, None, "sì"], ["Bini Carlotta", "333 5550301", None, "sì"]])
r = usa(s, "pc_file_cambia", azione="scrivi", file=["Documenti/Gita/elenco gita.xlsx"], testo="Nome;Telefono;Allergie\nAmato Leo;333 5550311;nessuna\nBini Carlotta;333 5550399;latte\n", sostituisci=True)
g = griglia(gita)
ver(g[1][1] == "333 5550311" and g[2][1] == "333 5550301" and r.startswith("NON HO FATTO UN FILE NUOVO"), "anche se scrive la tabella come testo dentro all'.xlsx", (r, g))
ver(P.al_suo_posto("Fammi un nuovo foglio Excel con nome e telefono presi da elenco gita.xlsx", nuovo["fogli"], s["fogli_visti"]) is None, "un foglio nuovo chiesto davvero resta un foglio nuovo")

ver(P.pronte("Guarda nel programma del noleggio biciclette chi ha la numero 7", {"Documenti/ordine dicembre.xlsx": GITA}) == "" and P.pronte("Dimmi che cosa manca dell'ordine", {"Documenti/ordine dicembre.xlsx": GITA})
    and P.pronte("Compila la colonna Arrivati", {"Documenti/ordine dicembre.xlsx": GITA}), "una tappa che col foglio non c'entra non comincia dal foglio")
# un caffe' uguale a quello di prima: se dice «un altro», e' un altro (25/12/2026)
for detta, vuole in (("Segna un altro caffè in cassa.xlsx", True), ("Aggiungi di nuovo la riga del pane in cassa.xlsx", True), ("Add one more coffee to cassa.xlsx", True), ("Aggiungi a cassa.xlsx il caffè di oggi, 1,20", False), ("Compila la colonna Arrivati", False),
                    ("Me l'hanno consegnato in tre volte. Compila la colonna Arrivati", False), ("Sul desktop c'è un'altra cartella. Aggiungi a cassa.xlsx il pane, 3,50", False), ("Segna due volte il pane in cassa.xlsx", True)):
    ver(P.di_nuovo(detta) is vuole, f"«{detta}»: {'la vuole due volte' if vuole else 'una volta'}")
ver(P.per_il_pc({"file": "Desktop/cassa.xlsx", "che": "aggiungi", "righe": [{"Che cosa": "Caffè"}], "anche_doppie": "true"}).get("anche_doppie") is True, "e quel permesso arriva al PC")
for quale, giusto in (({"Giocatore": "Marco Grassi", "Ora": "17:00", "Note": ""}, "Giocatore: Marco Grassi | Ora: 17:00"), ({"riga": 7}, "riga 7"), ([{"Codice": "A101"}, "Rossi"], ["Codice: A101", "Rossi"]), ("Rossi", "Rossi"), (7, 7)):
    ver(P.per_il_pc({"file": "x.xlsx", "che": "togli", "quale": quale})["quale"] == giusto, f"«quale» scritto {str(quale)[:40]}: arriva come parole", P.per_il_pc({"file": "x.xlsx", "che": "togli", "quale": quale}))

# «Dove c'e' gia' scritto qualcosa non toccare»: l'AI ha rifatto la chiamata senza «solo_vuote», e un'allergia alle noci e' diventata «nessuna» (25/12/2026)
MODULI = ("Nei Documenti, cartella Gita, ci sono l'elenco dei bambini (elenco gita.xlsx) e i moduli. Dovresti riportare nell'elenco, per ogni bambino, il telefono del genitore e le allergie che trovi nel suo modulo. "
          "Dove nell'elenco c'è già scritto qualcosa non toccare, l'ho controllato io a voce. Se a uno manca il modulo, o nel modulo non c'è il telefono, scrivimi il nome in un file a parte, chiamalo da richiamare, e ci penso io.")
crea(gita, [["Nome", "Telefono", "Allergie", "Pagato"], ["Amato Leo", None, None, "sì"], ["Donati Emma", None, "noci", "sì"], ["Bini Carlotta", "333 5550301", None, "sì"]])
r = usa(stato(MODULI), file="Documenti/Gita/elenco gita.xlsx", che="compila", righe=[{"Nome": "Leo Amato", "Telefono": "333 5550311", "Allergie": "nessuna"}, {"Nome": "Emma Donati", "Telefono": "333 5550314", "Allergie": "nessuna"},
                                                                                     {"Nome": "Carlotta Bini", "Telefono": "333 5550399", "Allergie": "latte"}])
g = griglia(gita)
ver([x[1:3] for x in g[1:]] == [["333 5550311", "nessuna"], ["333 5550314", "noci"], ["333 5550301", "latte"]] and "volevi scrivere «333 5550399»" in r, "quello che c'era gia' resta, anche se l'AI non lo dice al programma", (r, g))
r = usa(stato("In elenco gita.xlsx correggi il telefono di Carlotta Bini: è già scritto ma è sbagliato, metti 333 5550399"), file="Documenti/Gita/elenco gita.xlsx", che="compila", righe=[{"Nome": "Carlotta Bini", "Telefono": "333 5550399"}])
ver(griglia(gita)[3][1] == "333 5550399", "se invece chiede di correggerlo si corregge", r)
s = stato(MODULI)
ver(usa(s, "pc_file_cambia", azione="comprimi", file=["Documenti/Gita/elenco gita.xlsx"]).startswith("NON FATTO: l'utente non ha chiesto uno zip") and not list((DOC / "Gita").glob("*.zip")), "uno zip «per vedere se c'e' qualcosa dentro» non si fa")
r = usa(s, "pc_file_cambia", azione="crea_cartella", cartella="Documenti/Gita/Mancanti")
ver(r.startswith("NON FATTO: una cartella «Mancanti»") and not (DOC / "Gita" / "Mancanti").exists(), "e nemmeno una cartella che nessuno ha chiesto", r)
r = usa(s, "pc_file_cambia", azione="scrivi", file=["Documenti/Gita/richiamare.txt"], testo="Leoni Marta: manca il modulo\nElmi Riccardo: manca il telefono")
ver((DOC / "Gita" / "da richiamare.txt").exists() and not (DOC / "Gita" / "richiamare.txt").exists() and "da richiamare.txt" in r, "«chiamalo da richiamare»: il file si chiama cosi'", (r, os.listdir(DOC / "Gita")))
r = usa(s, "pc_file_cambia", azione="scrivi", file=["Documenti/Gita/altro.txt"], testo="un altro foglietto di appunti")
ver((DOC / "Gita" / "altro.txt").exists() and "Leoni" in (DOC / "Gita" / "da richiamare.txt").read_text("utf-8"), "un secondo file non prende il posto del primo", (r, os.listdir(DOC / "Gita")))

# «gia'» che parla d'altro non ferma niente: «segna che Rosa ha gia' pagato, gli altri lasciali cosi'» non metteva il segno (revisione del 25/12/2026)
from app import lascia_scritte  # noqa: E402

RESTANO = ["Dove nell'elenco c'è già scritto qualcosa non toccare, l'ho controllato io a voce.", "Riporta i telefoni nell'elenco. Dove c'è già scritto qualcosa non toccare.", "Compila la colonna Telefono; quelli già scritti lasciali così.", "Riempi le allergie, chi ha già un'allergia segnata lascialo com'è",
      "Compila gli arrivi senza toccare le caselle già piene", "Completa la rubrica: non toccare quello che c'è già", "Metti i telefoni che mancano, solo le caselle vuote", "Compila tutto senza sovrascrivere", "Fill in the phones. If there is already something there, leave it.", "Fill the column but don't change the cells that already have a value",
      "Complete the list, only the empty cells", "Trag die Nummern ein, und wo schon etwas steht, nicht ändern.", "Remplis les numéros. S'il y a déjà quelque chose, ne touche pas.", "Rellena los teléfonos; donde ya hay algo escrito no toques nada.", "Preenche os telefones, onde já tem algo escrito não mexa.",
      "Dove ci sono già dei numeri lascia stare", "Nelle righe già compilate non cambiare niente", "Aggiungi i telefoni, salta le righe già compilate"]
CAMBIANO = ["In quote.xlsx, nei Documenti, segna che Rosa ha già pagato, gli altri lasciali così.", "Aggiorna in rubrica.xlsx, nei Documenti, i telefoni già scritti con quelli nuovi, lascia stare le note: Rosa 340 999, Bruno 340 888.", "Aggiorna i telefoni già scritti, gli altri lasciali vuoti",
      "In elenco gita.xlsx correggi il telefono di Carlotta Bini: è già scritto ma è sbagliato, metti 333 5550399", "Segna in quote.xlsx che Rosa ha già pagato", "Segna che Bruno è già arrivato e lascia stare gli altri", "Compila la colonna Arrivati", "Aggiorna i prezzi senza sovrascrivere il file originale: fanne una copia",
      "Mark that Rosa has already paid, leave the others as they are", "Non lasciare vuote le caselle: dove manca metti zero", "Lascia stare le note, e aggiungi il telefono a chi ha già il nome", "Rosa ha già il telefono nuovo: 340 999. Cambialo.", "Ho già scritto a Marta, lascia perdere", "", "già", "non toccare niente",
      "Rosa hat schon bezahlt, die anderen lass so", "Rosa a déjà payé, laisse les autres", "Rosa ya pagó, deja a los demás igual"]
for t in RESTANO:
    ver(lascia_scritte.resta_com_e(t), f"quelle scritte restano: «{t[:70]}»")
for t in CAMBIANO:
    ver(not lascia_scritte.resta_com_e(t), f"si puo' cambiare: «{t[:70]}»")
QUOTE = "Foglio «Sheet»: 3 righe, colonne A = Nome, B = Quota, C = Pagato"
for detta, vuole in (("In quote.xlsx segna che Rosa ha già pagato, gli altri lasciali così", None), ("In quote.xlsx segna chi ha pagato; dove c'è già scritto non toccare", True)):
    for come in ({}, {"solo_vuote": False}, {"solo_vuote": "false"}):
        a = P.per_il_pc({"file": ["quote.xlsx"], "che": "compila", "righe": [{"Nome": "Rosa", "Pagato": "sì"}], **come}, (), detta)
        ver(bool(a.get("solo_vuote")) is bool(vuole), f"«{detta[:60]}» con {come}", a)
ROBA = DOC / "quote casa.xlsx"
crea(ROBA, [["Nome", "Quota", "Pagato"], ["Rosa", 20, "no"], ["Bruno", 20, "no"]])
r = usa(stato("In quote casa.xlsx, nei Documenti, segna che Rosa ha già pagato, gli altri lasciali così"), file="Documenti/quote casa.xlsx", che="compila", righe=[{"Nome": "Rosa", "Pagato": "sì"}])
ver([x[2] for x in griglia(ROBA)[1:]] == ["sì", "no"], "il segno si mette, e solo a lei", (r, griglia(ROBA)))

# un Jack di prima, un file che non e' un Excel
r = usa(stato("Ordina listino.xlsx per prezzo", "18"), file="Desktop/listino.xlsx", che="ordina", colonna="Prezzo")
ver(r.startswith("Errore: Jack su PC1 e' una versione vecchia"), "un Jack di prima non lo sa fare: si dice", r)
(SC / "spese.csv").write_text("Data;Importo\n1/12;3\n", encoding="utf-8")
r = usa(stato("Aggiungi una riga a spese.csv"), file="Desktop/spese.csv", che="aggiungi", righe=[{"Data": "2/12", "Importo": "5"}])
ver("in_fondo" in r and r.startswith("Errore"), "un CSV e' un testo: gli si dice come si fa", r)

for lungo in ("aggiungi " * 700, "nel foglio " * 600, "a" * 6000, "x.xlsx " * 900, "le torte costano 2 euro " * 260, "(" * 6000, "metti la colonna " * 350, "«" * 6000, "2 euro 3% " * 600, "in " * 2000, "cambia il x di y in z " * 280, " " * 6000):
    t0 = time.perf_counter()
    P.vuole(lungo), P.dentro(lungo), P.chiamate(lungo, "x.xlsx", LISTINO), P.l_ha_chiesto("scrivi", lungo), P.al_suo_posto(lungo, nuovo["fogli"], {"x.xlsx": GITA}), P.colonne(lungo)
    if (dt := time.perf_counter() - t0) > 0.6:
        ver(False, f"i testi enormi non rallentano: {lungo[:16]!r}", round(dt, 2))
# «me lo sistemi?» e' chiesto, «non toccare niente» no (1/1/2027)
for t in ("Mi trovi che cosa c'è che non va nel mio foglio e me lo sistemi?", "il totale non torna, aggiustalo senza toccare il resto", "rimettilo a posto, le altre cose non toccarle", "cambia il totale e non toccare nient'altro", "puoi sistemare il totale?"):
    ver(P.l_ha_chiesto("scrivi", t), f"l'ha chiesto: {t[:60]}")
for t in ("dimmi solo che cosa non va, non toccare il foglio", "come si sistema un totale che non torna?", "trova l'errore senza cambiare niente", "quanto ho speso nel sistema di irrigazione?", "controlla i conti ma non toccare il foglio"):
    ver(not P.l_ha_chiesto("scrivi", t), f"non l'ha chiesto: {t[:60]}")
ver(True, "i testi enormi non rallentano")

# ---- «una riga per ognuno, sotto quelli che ci sono già» vuol dire righe nuove (26/12/2026)
for frase, voluto in (("Vanno riportate in presepi.xlsx: una riga per ognuno, sotto quelli che ci sono già", True), ("Aggiungi i soci nuovi a soci.xlsx, in coda alle altre", True), ("Riportali in soci.xlsx, sotto le righe che ci sono", True),
                      ("Inserisci i nominativi dei moduli nel foglio soci.xlsx", True), ("Metti le spese in cassa.xlsx, dopo l'ultima", True), ("Add one row for each form to members.xlsx", True), ("Trag sie in mitglieder.xlsx ein, eine Zeile pro Person", True),
                      ("Riporta nell'elenco.xlsx il telefono di ogni bambino", False), ("Completa soci.xlsx con le email che trovi nei moduli", False), ("Fammi un foglio nuovo con una riga per ogni ricevuta", False), ("Compila la colonna Arrivati in gita.xlsx", False),
                      ("Quanto fanno le ore di Rossi in ore.xlsx?", False), ("Metti il totale sotto la tabella di cassa.xlsx", False)):
    ver(P.in_piu(frase) is voluto, f"righe nuove: «{frase[:60]}»", P.in_piu(frase))
PRESEPI = ("Vanno riportate in presepi.xlsx, che sta nella cartella Presepi: una riga per ognuno, sotto quelli che ci sono già, con il nome, di che cosa è fatto il presepe, quanti centimetri è largo e il telefono. "
           "Se uno nell'elenco c'è già lascialo com'è, anche se nella domanda ha scritto cose diverse.")
pronta = P.chiamate(PRESEPI, "Documenti/Presepi/presepi.xlsx", "Foglio «Presepi»: nomi delle colonne alla riga 1: A «Nome», B «Di che cosa è fatto», C «Larghezza (cm)», D «Telefono»; 4 righe di dati, dalla 2 alla 5; l'ultima: Nome: Piera Dossi.")
ver(len(pronta) == 1 and '"che": "aggiungi"' in pronta[0] and "Di che cosa è fatto" in pronta[0], "la chiamata pronta e' «aggiungi», coi nomi veri delle colonne", pronta)
ver(P.mai_scritte("PC1: In x.xlsx non c'era niente da cambiare: non trovo «Rosa Valli», «Ugo (c'e' solo in «Note», riga 5)», «Ada». Le colonne sono: Nome") == {"rosa valli": ("Rosa Valli", False), "ugo": ("Ugo", True), "ada": ("Ada", False)}
    and P.mai_scritte("Errore: nella formula «=A» non trovo «Prezzo»") == {} and P.mai_scritte(None) == {}, "chi il PC non ha trovato", P.mai_scritte("PC1: In x.xlsx non c'era niente da cambiare: non trovo «Rosa Valli», «Ugo (c'e' solo in «Note», riga 5)», «Ada». Le colonne sono: Nome"))
RR = [{"Nome": "Rosa Valli", "Telefono": "333 5550131"}, {"Nome": "Ugo", "Telefono": "333 5550132"}, {"Nome": "Ada", "Telefono": ""}, {"quale": "Nino", "Telefono": "1"}, "x", None]
prima = "PC1: In Documenti/x.xlsx ho compilato 1 casella\nNON TROVATE nel foglio, e quindi non scritte: «Rosa Valli», «Ugo (c'e' solo in «Note», riga 5)», «Ada», «Nino».\nRestano vuote: riga 3. (Non ho messo nel foglio Nello (manca: Telefono): l'utente ha detto cosi'.)"
nuove = P.da_aggiungere("pc_foglio", {"file": "x.xlsx", "che": "compila", "righe": RR, "solo_vuote": True}, prima, PRESEPI)
ver(nuove == {"file": "x.xlsx", "che": "aggiungi", "righe": [RR[0]]}, "si aggiungono quelle con dei dati, non quella che c'e' in un'altra colonna", nuove)
ver(P.da_aggiungere("pc_foglio", {"che": "compila", "righe": RR}, prima, "Completa x.xlsx coi telefoni") is None and P.da_aggiungere("pc_foglio", {"che": "compila", "righe": RR, "prova": True}, prima, PRESEPI) is None
    and P.da_aggiungere("pc_foglio", {"che": "compila", "righe": 5}, prima, PRESEPI) is None and P.da_aggiungere("pc_file_cambia", {"righe": RR}, prima, PRESEPI) is None, "se non le ha chieste nuove, o e' una prova: niente")
detto = P.tutto_insieme(prima, "PC1: In Documenti/x.xlsx ho aggiunto 1 riga")
ver(detto.startswith("PC1: In Documenti/x.xlsx ho aggiunto 1 riga") and "NON TROVATE" not in detto and "Restano vuote: riga 3." in detto and detto.count("Non ho messo nel foglio Nello") == 1 and P.mai_scritte(detto) == {}, "le due risposte del PC in una", detto)

# ---- l'altra cosa chiesta nella stessa frase non e' il nome delle righe da cambiare (1/1/2027)
for frase, quale in (("alza i prezzi del 10% e scrivi in alto che valgono dal 1 febbraio 2027", None), ("alza i prezzi del 10% e metti in cima la scritta «Listino 2027»", None), ("alza i prezzi del 10% e dimmi il totale", None),
                     ("aumentami i prezzi del 5% poi mandamelo", None), ("abbassa i prezzi di 2 euro e colora di rosso quelli sotto i 20", None), ("metti il 10% in più sui prezzi e fammi vedere", None), ("aumenta del 5% le sedie e cambia il titolo", "sedie"),
                     ("alza i prezzi delle torte del 5% e quelli dei gelati lasciali", "torte"), ("alza del 5% il prezzo delle sedie e dei tavoli", "sedie e dei tavoli"), ("alza del 10% le torte intere", "torte intere"), ("alza del 3% i mattoni", "mattoni"),
                     ("alza del 3% le mandorle e le prugne", "mandorle e le prugne")):
    a = json.loads(P._aumento(frase, "listino.xlsx", ["Voce", "Prezzo"]).partition(" con ")[2])
    ver(a.get("quale") == quale and a["tutte"] is True, f"i prezzi: «{frase[:60]}»", a)
# ---- una cosa che pc_foglio non conosce non vale come fatta
for a, si in (({"che": "celle", "file": "x.xlsx", "celle": {"B2": 33}}, True), ({"file": "x.xlsx", "modifiche": [{"cella": "B2", "a": 3}]}, True), ({"che": "guarda", "file": "x.xlsx"}, False), ({"file": ["x.xlsx"]}, False), ({"file": "x.xlsx", "foglio": "Marzo", "pc": "PC1"}, False),
              ({"che": "scrivi", "file": "x.xlsx", "casella": "B2", "valore": 3}, False), ({"che": "leggi", "file": "x.xlsx"}, False), ({"che": "aumenta", "file": "x.xlsx", "tutte": True, "colonna": "Prezzo", "valore": "+5%"}, False), ({"file": "x.xlsx", "righe": [{"Nome": "Ada"}]}, False)):
    ver(P.non_si_sa(a).startswith("NON CAMBIATO ANCORA") is si, f"non la conosce: {json.dumps(a, ensure_ascii=False)[:70]}", P.non_si_sa(a)[:80])

print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
