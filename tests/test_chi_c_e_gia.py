"""Righe da aggiungere che nel foglio c'erano gia', righe scritte a pezzi, e i numeri che vengono dopo (app/foglio.py, app/pronti_fogli.py, 25/12/2026). Le chiamate sono quelle della prova andata male:
il listino della parrucchiera con due «Piega», e i soci del club con due «Longo Fabio» e le tessere coi buchi. Con le cartelle vere (finte) di file_pc.py, senza AI.

    python tests/test_chi_c_e_gia.py
"""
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

from app import ai_router as R, cestino, collegamento_pc, file_pc as F, pc_strumenti, pronti_fogli as P, ragionamento  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:1800]}", flush=True)


BASE = pathlib.Path(tempfile.mkdtemp()).resolve()
CASA = BASE / "Marta"
SC, DOC = CASA / "Desktop", CASA / "Documenti"
for x in (SC, DOC, CASA / "Download"):
    x.mkdir(parents=True)
F.Path.home = staticmethod(lambda: CASA)
pc_strumenti.Path.home = F.Path.home
vere = pc_strumenti._di_sistema
pc_strumenti._di_sistema = lambda p: p != BASE and BASE not in p.parents and vere(p)
F._VERE.update(desktop=SC, download=CASA / "Download", documenti=DOC)
cestino.WINDOWS, cestino.SU_MAC, cestino._CESTINI = False, False, []
F._nel_cestino = lambda p: p.unlink()   # mai nel Cestino vero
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


def stato(chiesto, *prima, versione="21"):
    """Come lo prepara ai_router: con i messaggi di prima, se ci sono."""
    s = {"username": "marta", "conv_id": "c1", "chi": None, "modo": "auto", "messages": [*({"role": c, "content": t} for c, t in prima), {"role": "user", "content": chiesto}], "media": [], "passi": [], "prefs": {},
         "chiesto": chiesto, "user_message": chiesto, "sul_pc": True, "quaderno": ragionamento.Quaderno(chiesto), "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": versione, "sistema": "Windows"}],
         "luogo_pc": {"pc": "pc1", "tipo": "sessione"}, "progetto_codice": None, "chieste": frozenset(), "chieste_pc": frozenset({"file"}), "nomi_attivi": "pc_foglio", "ricevute": [], "comincia": time.time()}
    if prima:
        s["detti_prima"] = list(prima)
    return s


def usa(s, nome="pc_foglio", **a):
    return asyncio.run(R._esegui_sistema(s, nome, a))




def nuovo(p, fogli, formati=None):
    """fogli: {nome: righe}. formati: {foglio: {colonna: formato}}."""
    w = openpyxl.Workbook()
    w.remove(w.active)
    for nome, righe in fogli.items():
        f = w.create_sheet(nome)
        for r in righe:
            f.append(r)
        for c, codice in (formati or {}).get(nome, {}).items():
            for casella in f[c][1:]:
                casella.number_format = codice
    w.save(p)
    domande.clear()
    chieste.clear()


def griglia(p, foglio=None):
    w = openpyxl.load_workbook(p)
    return [[c.value for c in r] for r in (w[foglio] if foglio else w.active).iter_rows()]


# ---------------------------------------------------------------- il listino: aggiornare non e' aggiungere, e una riga scritta a pezzi e' una riga
SERVIZI = [["Servizio", "Prezzo", "Con la tessera"], *([n, v, f"=B{i}*0.9"] for i, (n, v) in enumerate((("Taglio donna", 28), ("Taglio uomo", 17), ("Taglio bambino", 14), ("Piega", 20), ("Taglio e piega", 44), ("Colore", 48), ("Colore e piega", 62), ("Meches", 65), ("Barba", 10)), 2))]
PRODOTTI = [["Prodotto", "Prezzo", "Pezzi"], ["Shampoo delicato", 9.5, 14], ["Spray per la piega", 12, 6], ["Cera da uomo", 8, 9]]
EURO = '#,##0.00\\ "€"'
lis = DOC / "listino.xlsx"


def listino():
    nuovo(lis, {"Servizi": SERVIZI, "Prodotti": PRODOTTI}, {"Servizi": {"B": EURO, "C": EURO}, "Prodotti": {"B": EURO}})


def con(prezzi, base=SERVIZI):
    return [[r[0], prezzi.get(r[0], r[1]), *r[2:]] for r in base]


PIEGA = "da gennaio la piega la faccio pagare 22 euro e il taglio uomo 19. aggiornami il listino.xlsx, sta nei documenti, gli altri prezzi restano quelli"
FOGLIO = {"file": "Documenti/listino.xlsx", "che": "aggiungi"}
listino()
s = stato(PIEGA)
r = usa(s, **FOGLIO, foglio="Servizi", righe=[{"Servizio": "Piega"}, {"Prezzo": "22,00 €"}, {"Con la tessera": ""}])
ver(griglia(lis) == con({"Piega": 22}) and "da «20,00 €» a «22,00 €»" in r and "c'erano gia'" in r and not domande, "«Piega» in tre pezzi: cambia il prezzo di quella che c'e', e la formula resta", (r, griglia(lis), domande))
r = usa(s, **FOGLIO, foglio="Servizi", righe=[{"Servizio": "Taglio uomo"}, {"Prezzo": "19,00 €"}, {"Con la tessera": ""}])
ver(griglia(lis) == con({"Piega": 22, "Taglio uomo": 19}) and griglia(lis, "Prodotti") == PRODOTTI, "e poi «Taglio uomo»: due prezzi cambiati, nessuna riga in piu'", (r, griglia(lis)))
for righe in ([{"Servizio": "Piega"}, {"Prezzo": "22,00 €"}, {"Servizio": "Taglio uomo"}, {"Prezzo": "19,00 €"}], [{"Servizio": "Piega", "Prezzo": 22}, {"Servizio": "taglio uomo", "Prezzo": "19"}], [["Piega", "22"], ["Taglio uomo", "19"]],
              [{"Servizio": "Piega", "Prezzo": "22", "Con la tessera": "19,80"}, {"Servizio": "Taglio uomo", "Prezzo": "19", "Con la tessera": "17,10"}], [["Piega"], ["22,00 €"], [""], ["Taglio uomo"], ["19,00 €"], [""]],
              [{"Servizio": "Piega"}, {"Prezzo": "22", "Con la tessera": ""}, {"Servizio": "Taglio uomo"}, {"Prezzo": "19", "Con la tessera": ""}]):
    listino()
    r = usa(stato(PIEGA), **FOGLIO, righe=righe)
    ver(griglia(lis) == con({"Piega": 22, "Taglio uomo": 19}), f"due insieme: {json.dumps(righe, ensure_ascii=False)[:90]}", (r, griglia(lis)))
listino()
r = usa(stato("Da gennaio la piega la faccio pagare 22 euro, e facciamo anche la manicure a 15 euro. Aggiornami il listino.xlsx nei Documenti"), **FOGLIO, foglio="Servizi", righe=[{"Servizio": "Piega", "Prezzo": 22}, {"Servizio": "Manicure", "Prezzo": 15}])
g = griglia(lis)
ver(g[:10] == con({"Piega": 22}) and g[10:] == [["Manicure", 15, "=B11*0.9"]] and "Aggiunta 1 riga" in r and "riga 5, Prezzo: da «20,00 €» a «22,00 €»" in r, "una c'era e una no: una cambia, l'altra si aggiunge", (r, g))
listino()
r = usa(stato("Aggiungi la manicure a 15 euro nel listino.xlsx, sta nei Documenti"), **FOGLIO, foglio="Servizi", righe=[{"Servizio": "Manicure", "Prezzo": 15}])
ver(griglia(lis)[10:] == [["Manicure", 15, "=B11*0.9"]], "una nuova si aggiunge come prima", (r, griglia(lis)))
listino()
prima = lis.read_bytes()
r = usa(stato("Metti nel listino.xlsx dei Documenti la piega a 25 euro"), **FOGLIO, foglio="Servizi", righe=[{"Servizio": "Piega", "Prezzo": 25}])
ver(lis.read_bytes() == prima and "c'e' gia'" in r and '"che": "compila"' in r and '"Prezzo": "25"' in r and "anche_doppie" in r, "non si capisce se cambiarla o metterne un'altra: si ferma, con la chiamata pronta", r)
pronta = json.JSONDecoder().raw_decode(r[r.index('{"che": "compila"'):])[0]
r = usa(stato("Metti nel listino.xlsx dei Documenti la piega a 25 euro"), file="Documenti/listino.xlsx", foglio="Servizi", **pronta)
ver(griglia(lis) == con({"Piega": 25}), "e la chiamata pronta funziona", (r, pronta))
listino()
r = usa(stato("Aggiungi un'altra piega, da 25 euro, nel listino.xlsx dei Documenti"), **FOGLIO, foglio="Servizi", righe=[{"Servizio": "Piega", "Prezzo": 25}])
ver(len(griglia(lis)) == 11 and griglia(lis)[10][:2] == ["Piega", 25], "«un'altra piega»: due righe con lo stesso nome", (r, griglia(lis)))

# ---- righe davvero diverse non si uniscono
note = DOC / "note.xlsx"
for righe, base, dopo in (([{"Nome": "Anna"}, {"Nome": "Bruno"}], [["Nome", "Telefono"], ["Carla", "333 5550101"], ["Dario", "333 5550102"]], [["Anna", None], ["Bruno", None]]), ([{"Entrate": 100}, {"Uscite": 50}], [["Entrate", "Uscite"], [10, None], [None, 20]], [[100, None], [None, 50]]),
                          ([["Anna"], ["Bruno"]], [["Nome", "Telefono"], ["Carla", "333 5550101"], ["Dario", "333 5550102"]], [["Anna", None], ["Bruno", None]]),
                          ([{"Entrate": 100}, {"Uscite": 50, "Voce": "Pane"}], [["Entrate", "Uscite", "Voce"], [10, None, "Resto"], [None, 20, "Latte"]], [[100, None, None], [None, 50, "Pane"]]),
                          ([{"Nome": "Anna"}, {"Telefono": "333 5550103"}, {"Nome": "Bruno"}, {"Telefono": "333 5550104"}], [["Nome", "Telefono"], ["Carla", "333 5550101"], ["Dario", "333 5550102"]], [["Anna", "333 5550103"], ["Bruno", "333 5550104"]]),
                          ([{"colonna": "Nome", "valore": "Anna"}, {"colonna": "Telefono", "valore": "333 5550103"}], [["Nome", "Telefono"], ["Carla", "333 5550101"], ["Dario", "333 5550102"]], [["Anna", "333 5550103"]])):
    nuovo(note, {"Foglio1": base})
    r = usa(stato("Aggiungi a note.xlsx nei Documenti queste righe"), file="Documenti/note.xlsx", che="aggiungi", righe=righe)
    ver(griglia(note)[3:] == dopo, f"{json.dumps(righe, ensure_ascii=False)[:90]}: {len(dopo)} righe", (r, griglia(note)))

# ---------------------------------------------------------------- i soci: chi c'e' gia' resta com'e', e le tessere nuove sono in fila
D = datetime.datetime
SOCI = [["Tessera", "Cognome e nome", "Data di nascita", "Telefono"], [31, "Amato Leo", D(1960, 3, 2), "333 5550301"], [32, "Bini Carlotta", D(1981, 11, 20), "333 5550302"], [34, "Conti Sara", D(1975, 6, 1), "333 5550303"], [38, "Fontana Dario", D(1968, 9, 9), "333 5550306"],
        [40, "Longo Fabio", D(1977, 8, 5), "333 5550308"], [44, "Riva Lucia", D(1972, 7, 19), "333 5550311"], [45, "Serra Nino", D(1990, 1, 30), "333 5550312"]]
soci = DOC / "soci.xlsx"
SEI = [["46", "Testa Bruno", "14/02/1969", "333 5550320"], ["47", "Longo Fabio", "05/08/1977", "333 5550399"], ["48", "Haddad Samira", "03/10/1988", "333 5550321"], ["49", "Riva Lucia", "19/07/1972", "333 5550311"], ["50", "De Luca Pietro", "22/12/1959", "333 5550322"], ["51", "Neri Agata", "08/04/1994", "333 5550323"]]
CHIESTO = "Aggiungi quelle persone al foglio soci.xlsx, nei Documenti, dando a ognuna il numero di tessera che viene dopo. Chi nel foglio c'è già lascialo com'è."


def club(righe=SOCI):
    nuovo(soci, {"Soci": righe}, {"Soci": {"C": "DD/MM/YYYY"}})


def persone(*quali, senza=()):
    return [{n: v for n, v in zip(SOCI[0], r) if n not in senza} for r in SEI if not quali or r[1] in quali]


NUOVE = [[46, "Testa Bruno"], [47, "Haddad Samira"], [48, "De Luca Pietro"], [49, "Neri Agata"]]
for nome, righe in (("coi numeri dell'AI", persone()), ("coi numeri vuoti", persone(senza=("Tessera",))), ("coi numeri tutti sbagliati", [{**r, "Tessera": str(60 + i)} for i, r in enumerate(persone())]), ("nome e cognome girati", [{**r, "Cognome e nome": " ".join(reversed(r["Cognome e nome"].split())) if "Longo" in r["Cognome e nome"] else r["Cognome e nome"]} for r in persone()])):
    club()
    r = usa(stato(CHIESTO), file="Documenti/soci.xlsx", che="aggiungi", righe=righe)
    g = griglia(soci)
    ver(g[:8] == SOCI and [x[:2] for x in g[8:]] == NUOVE and not domande, f"{nome}: solo le quattro nuove, con le tessere 46, 47, 48 e 49", (r, g[8:]))
    ver("Longo Fabio (riga 6)" in r.replace("Fabio Longo", "Longo Fabio") and "Riva Lucia (riga 7)" in r and "46, 47, 48, 49" in r and "rimaste com'erano" in r, "e lo dice: chi c'era gia', e che numeri ha messo", r)
club()
r = usa(stato(CHIESTO), file="Documenti/soci.xlsx", che="compila", righe=persone())
g = griglia(soci)
ver(g[:8] == SOCI and [x[:2] for x in g[8:]] == NUOVE, "l'AI dice «compila»: sono righe nuove lo stesso, e chi c'era resta com'era", (r, g))
for testo in ("Compila la colonna Telefono di soci.xlsx nei Documenti, dove c'è già scritto lascialo com'è", "Aggiungi i telefoni che mancano a soci.xlsx nei Documenti; chi ce l'ha già lascialo com'è"):
    club([*SOCI[:5], [40, "Longo Fabio", D(1977, 8, 5), None], *SOCI[6:]])
    r = usa(stato(testo), file="Documenti/soci.xlsx", che="compila", righe=[{"Cognome e nome": "Longo Fabio", "Telefono": "333 5550399"}])
    g = griglia(soci)
    ver(len(g) == 8 and g[5][3] == "333 5550399", f"«{testo[:44]}»: qui si riempie, non si aggiunge", (r, g))
club()
r = usa(stato("Metti Testa Bruno in soci.xlsx nei Documenti"), file="Documenti/soci.xlsx", che="compila", righe=[{"Cognome e nome": "Testa Bruno", "Telefono": "333 5550320"}])
ver(griglia(soci) == SOCI and "non trovo «Testa Bruno»" in r and "«che»: «aggiungi»" in r, "chi non c'e' non si puo' riempire: si dice come aggiungerlo", r)
club()
r = usa(stato("Aggiungi quelle persone al foglio soci.xlsx nei Documenti, chi c'è già saltalo"), file="Documenti/soci.xlsx", che="aggiungi", righe=persone())
ver([x[:2] for x in griglia(soci)[8:]] == NUOVE, "anche senza dirlo: i numeri dell'AI erano in fila, e saltando chi c'era non restano buchi", (r, griglia(soci)[8:]))
club()
r = usa(stato("Aggiungi al foglio soci.xlsx nei Documenti Testa Bruno con la tessera 60"), file="Documenti/soci.xlsx", che="aggiungi", righe=[{**persone("Testa Bruno")[0], "Tessera": "60"}])
ver(griglia(soci)[8][:2] == [60, "Testa Bruno"], "la tessera l'ha detta lui: quella", (r, griglia(soci)[8:]))
club()
r = usa(stato(CHIESTO), file="Documenti/soci.xlsx", che="aggiungi", righe=persone("Longo Fabio", "Riva Lucia"))
ver(griglia(soci) == SOCI and "Longo Fabio" in r and "non ho aggiunto doppioni" in r, "c'erano gia' tutti e due: non cambia niente, e lo dice", (r, griglia(soci)))
club()
r = usa(stato("Longo Fabio ha cambiato telefono, adesso è 333 5550399: aggiorna soci.xlsx nei Documenti"), file="Documenti/soci.xlsx", che="aggiungi", righe=persone("Longo Fabio"))
g = griglia(soci)
ver(len(g) == 8 and g[5] == [40, "Longo Fabio", D(1977, 8, 5), "333 5550399"] and "Tessera" in r and "«40»" in r, "ha cambiato telefono: cambia quello, e la tessera resta la sua", (r, g))
club()
r = usa(stato("Aggiungi Longo Fabio, nato il 5 agosto 1977, a soci.xlsx nei Documenti"), file="Documenti/soci.xlsx", che="aggiungi", righe=persone("Longo Fabio"))
ver(griglia(soci) == SOCI and "c'e' gia'" in r and "riga 6" in r, "c'e' gia', con un altro telefono: si ferma e lo dice", r)
club()
altro = {"Tessera": "46", "Cognome e nome": "Longo Fabio", "Data di nascita": "12/03/1991", "Telefono": "333 5550340"}
for chiesto in ("Aggiungi Longo Fabio, nato il 12/03/1991, a soci.xlsx nei Documenti", CHIESTO):
    club()
    r = usa(stato(chiesto), file="Documenti/soci.xlsx", che="aggiungi", righe=[altro])
    ver(griglia(soci)[8:] == [[46, "Longo Fabio", D(1991, 3, 12), "333 5550340"]], "stesso nome e un'altra data di nascita: e' un'altra persona", (r, griglia(soci)[8:]))
club([r if r[1] != "Longo Fabio" else [40, "Longo Fabio", None, "333 5550308"] for r in SOCI])
r = usa(stato(CHIESTO), file="Documenti/soci.xlsx", che="aggiungi", righe=persone())
ver(len(griglia(soci)) == 8 and "chiedilo all'utente" in r and "data di nascita" in r, "nel foglio la sua data di nascita manca: potrebbe essere un omonimo, e si chiede", (r, griglia(soci)[8:]))

# ---- altri numeri che vengono dopo: con le lettere, con l'anno, con gli zeri
for colonna, valori, voluti, chiesto in (("Protocollo", ["A-043", "A-044", "A-045"], ["A-046", "A-047"], "Registra queste due lettere in protocollo.xlsx nei Documenti, con il numero di protocollo successivo"), ("N. fattura", ["12/2026", "13/2026", "14/2026"], ["15/2026", "16/2026"], "Aggiungi queste due fatture a protocollo.xlsx nei Documenti con il prossimo numero"),
                                         ("Numero", ["007", "008", "009"], ["010", "011"], "Add these two to protocollo.xlsx, Documents folder, each with the next number"), ("N.", [7, 8, 9], [10, 11], "Aggiungi queste due a protocollo.xlsx nei Documenti, continuando la numerazione")):
    p = DOC / "protocollo.xlsx"
    nuovo(p, {"Foglio1": [[colonna, "Oggetto", "Data"], *([v, f"Lettera {i}", D(2026, 12, i + 1)] for i, v in enumerate(valori))]}, {"Foglio1": {"C": "DD/MM/YYYY"}})
    for righe in ([{colonna: "99", "Oggetto": "Bando", "Data": "25/12/2026"}, {colonna: "99", "Oggetto": "Ricorso", "Data": "25/12/2026"}], [{"Oggetto": "Bando", "Data": "25/12/2026"}, {"Oggetto": "Ricorso", "Data": "25/12/2026"}])[:1]:
        r = usa(stato(chiesto), file="Documenti/protocollo.xlsx", che="aggiungi", righe=righe)
        ver([x[0] for x in griglia(p)[4:]] == voluti, f"{colonna}: dopo {valori[-1]} vengono {voluti}", (r, griglia(p)))

# ---- una spesa, un appuntamento: lo stesso nome torna, ed e' un'altra riga
cassa = DOC / "cassa.xlsx"
CASSA = [["Data", "Negozio", "Importo"], [D(2026, 12, 3), "Ferramenta", 12.5], [D(2026, 12, 9), "Farmacia", 8.4], [D(2026, 12, 12), "Conad", 31]]
for chiesto in ("Aggiungi a cassa.xlsx nei Documenti la spesa di oggi: farmacia 5,20", "Segna in cassa.xlsx nei Documenti 5,20 euro in farmacia", "Aggiorna cassa.xlsx nei Documenti con la spesa di oggi in farmacia, 5,20"):
    nuovo(cassa, {"Dicembre": CASSA}, {"Dicembre": {"A": "DD/MM/YYYY"}})
    r = usa(stato(chiesto), file="Documenti/cassa.xlsx", che="aggiungi", righe=[{"Data": "25/12/2026", "Negozio": "Farmacia", "Importo": "5,20"}])
    fatta = griglia(cassa)[4:] == [[D(2026, 12, 25), "Farmacia", 5.2]]
    ver(fatta or chiesto.startswith("Aggiorna") and griglia(cassa) == CASSA and "anche_doppie" in r, f"la farmacia un'altra volta: «{chiesto[:50]}»", (r, griglia(cassa)))
VISITE = [["Paziente", "Giorno", "Ora"], ["Verdolini Marta", "lunedì", "9:00"], ["Bassi Carla", "martedì", "10:00"], ["Neri Ugo", "martedì", "11:00"]]
nuovo(DOC / "visite.xlsx", {"Foglio1": VISITE})
r = usa(stato("Aggiungi a visite.xlsx nei Documenti Bassi Carla giovedì alle 12"), file="Documenti/visite.xlsx", che="aggiungi", righe=[{"Paziente": "Bassi Carla", "Giorno": "giovedì", "Ora": "12:00"}])
ver(griglia(DOC / "visite.xlsx")[4:] == [["Bassi Carla", "giovedì", "12:00"]], "lo stesso paziente un altro giorno: e' un'altra visita", (r, griglia(DOC / "visite.xlsx")))
for testo in ("Aggiungi Bassi Carla a visite.xlsx nei Documenti, viene giovedì, ora alle 12", "Da giovedì Bassi Carla viene alle 12, adesso è il giorno 3: aggiungila a visite.xlsx nei Documenti"):
    nuovo(DOC / "visite.xlsx", {"Foglio1": VISITE})
    r = usa(stato(testo), file="Documenti/visite.xlsx", che="aggiungi", righe=[{"Paziente": "Bassi Carla", "Giorno": "giovedì", "Ora": "12:00"}])
    ver(griglia(DOC / "visite.xlsx") == [*VISITE, ["Bassi Carla", "giovedì", "12:00"]], f"«{testo[:50]}»: una riga in piu', e la visita di prima resta", (r, griglia(DOC / "visite.xlsx")))

# ---- il codice al posto del nome
nuovo(DOC / "ordine.xlsx", {"Ordine": [["Codice", "Articolo", "Prezzo"], ["A101", "Caffè in grani", 12], ["A115", "Zucchero", 1.2], ["B204", "Acqua naturale", 0.8]]})
r = usa(stato("Aggiorna i prezzi in ordine.xlsx nei Documenti: B204 adesso costa 0,90 e c'è il nuovo C300, Cannucce, a 3 euro"), file="Documenti/ordine.xlsx", che="aggiungi", righe=[{"Codice": "b204", "Prezzo": "0,90"}, {"Codice": "C300", "Articolo": "Cannucce", "Prezzo": 3}])
ver(griglia(DOC / "ordine.xlsx")[3:] == [["B204", "Acqua naturale", 0.9], ["C300", "Cannucce", 3]], "il codice c'e' gia': cambia il suo prezzo", (r, griglia(DOC / "ordine.xlsx")))

# ---- cognome e nome in due colonne; il foglio grande
due = DOC / "due.xlsx"
nuovo(due, {"Foglio1": [["Cognome", "Nome", "Classe"], ["Rossi", "Anna", "3A"], ["Rossi", "Bruno", "3B"], ["Bianchi", "Anna", "3A"]]})
r = usa(stato("Aggiorna due.xlsx nei Documenti: Rossi Bruno passa in 3C, e arriva Bianchi Bruno in 3A"), file="Documenti/due.xlsx", che="aggiungi", righe=[{"Cognome": "Rossi", "Nome": "Bruno", "Classe": "3C"}, {"Cognome": "Bianchi", "Nome": "Bruno", "Classe": "3A"}])
ver(griglia(due)[1:] == [["Rossi", "Anna", "3A"], ["Rossi", "Bruno", "3C"], ["Bianchi", "Anna", "3A"], ["Bianchi", "Bruno", "3A"]], "cognome e nome insieme dicono chi e'", (r, griglia(due)))
nuovo(DOC / "grande.xlsx", {"Soci": [SOCI[0], *([i + 1, f"Verdolini{i} {('Marta', 'Paolo', 'Ugo')[i % 3]}", D(1950, 1, 1) + datetime.timedelta(i), f"333 {i:07d}"] for i in range(20000))]}, {"Soci": {"C": "DD/MM/YYYY"}})
via = time.time()
r = usa(stato("Aggiungi queste persone a grande.xlsx nei Documenti, col numero di tessera che viene dopo; chi c'è già lascialo com'è"), file="Documenti/grande.xlsx", che="aggiungi",
        righe=[{"Tessera": "", "Cognome e nome": n, "Data di nascita": d, "Telefono": "333 5550000"} for n, d in (("Verdolini777 Marta", ""), ("Nuova Persona", "01/02/1990"), ("Verdolini19999 Paolo", ""))])
quanto = time.time() - via
g = griglia(DOC / "grande.xlsx")
ver(quanto < 12 and [x[0] for x in g[20001:]][0] == 20001 and "20001" in r, f"20.000 soci: {quanto:.1f} secondi", (r[:900], quanto, g[20001:]))

print(f"\n{sum(esiti)}/{len(esiti)} superati")
sys.exit(0 if all(esiti) else 1)
