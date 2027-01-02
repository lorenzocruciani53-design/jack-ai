"""«Compila» senza valori (26/12/2026): non e' un lavoro fatto, e la chiamata giusta ha le righe e le colonne di quel foglio. Il computer e' file_pc.py vero su una casa finta, l'AI e' finta.
Prima: «Riempimi la colonna «Dovevano esserci»», l'AI mandava i nomi e basta, l'errore portava l'esempio di un altro foglio, e coi valori vuoti il PC rispondeva «non c'era niente da cambiare», contato come fatto."""
import asyncio
import datetime
import io
import json
import time

from casa_finta import DOC, fine, jack, leggi, pulita, stato, usa, ver
from openpyxl import Workbook, load_workbook

from app import ai_router as R, foglio, pronti_fogli as G, valori_mancanti as V


def libro(*fogli):
    w = Workbook()
    w.remove(w.active)
    for nome, righe in fogli:
        f = w.create_sheet(nome)
        for r in righe:
            f.append(r)
    b = io.BytesIO()
    w.save(b)
    return b.getvalue()


def prepara(nome, righe, appunti="", foglio="Foglio1"):
    pulita()
    (DOC / nome).write_bytes(libro((foglio, righe)))
    if appunti:
        (DOC / "appunti.txt").write_text(appunti.replace("\n", "\r\n"), encoding="utf-8")


def dentro(nome):
    return [[c.value for c in r] for r in load_workbook(DOC / nome).active.iter_rows()]


def chiama(chiesto, nome, a, appunti=False):
    s = stato(chiesto)
    leggi(s, azione="leggi", file=[f"Documenti/{nome}"])
    if appunti:
        leggi(s, azione="leggi", file=["Documenti/appunti.txt"])
    return s, usa(s, "pc_foglio", file=f"Documenti/{nome}", **a)


# Un'AI vera ha rifatto la chiamata con tutte le righe, e i numeri a mente: due su quattro copiati dalla colonna accanto (26/12/2026). Se ha calcola, glielo si dice.
prepara("cassa.xlsx", [["Furgone", "Portati", "Dovevano portare"], ["Il blu", 196, None], ["Il rosso", 153.5, None]])
for nomi, atteso in (("pc_file_leggi pc_file_cambia pc_foglio calcola", "prima usa calcola, riga per riga"), ("pc_file_leggi pc_file_cambia pc_foglio", "preso dai documenti o calcolato")):
    s = stato("Riempimi la colonna «Dovevano portare» di cassa.xlsx, che sta nei Documenti", nomi_attivi=nomi)
    leggi(s, azione="leggi", file=["Documenti/cassa.xlsx"])
    r = usa(s, "pc_foglio", file="Documenti/cassa.xlsx", che="compila", righe=[{"Furgone": "Il blu"}, {"Furgone": "Il rosso"}])
    ver(r.startswith("NON SCRITTO") and atteso in r and ("calcola," in r) == ("calcola" in nomi) and '"Il rosso", "Dovevano portare": "…"' in r, f"i numeri non si fanno a mente ({nomi[-9:]})", r)


# ---- una colonna da riempire, detta da persone diverse: le tre strade sbagliate, e quella giusta
CASI = (
    ("In giro.txt c'è quello che ha venduto ognuna. Riempimi la colonna «Dovevano esserci» di soldi.xlsx, che sta nei Documenti.", "soldi.xlsx", ["Macchinetta", "Trovati", "Dovevano esserci", "Note"], "Dovevano esserci",
     [["Mercato", 113.3, None, "gettoniera"], ["Ospedale", 203, None, None], ["Stazione", 138, None, None]]),
    ("Metti nella colonna Voto di compiti.xlsx i voti che ho scritto negli appunti, stanno nei Documenti", "compiti.xlsx", ["Alunno", "Compito", "Voto"], "Voto", [["Verdolini Marta", "frazioni", None], ["Bini Luca", "frazioni", None]]),
    ("completa soci.xlsx, nei Documenti, col telefono di ogni socio: li ho segnati negli appunti", "soci.xlsx", ["Socio", "Tessera", "Telefono"], "Telefono", [["Verdolini Marta", 12, None], ["Bini Luca", 13, None], ["Orsi Anna", 14, None]]),
    ("Compila la colonna Consumo di contatori.xlsx coi numeri del giro, sta tutto nei Documenti", "contatori.xlsx", ["Interno", "Condomino", "Consumo"], "Consumo", [[1, "Famiglia Verdolini", None], [2, "Famiglia Bini", None], [3, "Studio Orsi", None]]),
    ("riporta in elenco.xlsx, che sta nei Documenti, le allergie dei bambini", "elenco.xlsx", ["Bambino", "Classe", "Allergie"], "Allergie", [["Marta", "2A", None], ["Luca", "2B", None]]),
    ("Riempi la colonna Chilometri di flotta.xlsx, nei Documenti: i numeri me li hanno mandati gli autisti", "flotta.xlsx", ["Furgone", "Targa", "Chilometri"], "Chilometri", [["Il bianco", "AB123CD", None], ["Il rosso", "EF456GH", None]]),
    ("compilami la colonna Bottiglie in cantina.xlsx (Documenti), le ho contate stamattina", "cantina.xlsx", ["Vino", "Scaffale", "Bottiglie"], "Bottiglie", [["Barbera", "A1", None], ["Vermentino", "B2", None]]),
    ("Fill in the Arrived column of order.xlsx, it's in my Documents, with what the delivery notes say", "order.xlsx", ["Code", "Item", "Arrived"], "Arrived", [["CS-101", "Bowls", None], ["CS-115", "Jars", None], ["CS-120", "Lids", None]]),
    ("Füll bitte in inventar.xlsx, in meinen Dokumenten, die Spalte Menge aus", "inventar.xlsx", ["Artikel", "Regal", "Menge"], "Menge", [["Schrauben", "A", None], ["Dübel", "B", None]]),
    ("Remplis la colonne Versé de cotisations.xlsx, dans mes Documents", "cotisations.xlsx", ["Nom", "Ville", "Versé"], "Versé", [["Dupont Marie", "Lyon", None], ["Martin Luc", "Nice", None]]),
    ("Rellena la columna Pagado de cuotas.xlsx, está en Documentos", "cuotas.xlsx", ["Nombre", "Grupo", "Pagado"], "Pagado", [["García Ana", "A", None], ["Ruiz Leo", "B", None]]),
    ("Preenche a coluna Contado de estoque.xlsx, está nos Documentos", "estoque.xlsx", ["Produto", "Prateleira", "Contado"], "Contado", [["Parafuso", "A", None], ["Bucha", "B", None]]),
)
for chiesto, nome, testa, colonna, righe in CASI:
    chi = next(t for t in testa if t != colonna and (t not in ("Interno",)))
    nomi = [str(r[testa.index(chi)]) for r in righe]
    corto = nome.partition(".")[0]
    for come, voci in (("i nomi e basta", [{chi: n} for n in nomi]), ("le caselle vuote", [{chi: n, colonna: ""} for n in nomi]), ("i puntini", [{chi: n, colonna: "…"} for n in nomi]), ("«quale», e niente", [{"quale": n, colonna: None} for n in nomi]), ("nessuna riga", [])):
        prepara(nome, [testa, *righe])
        prima = dentro(nome)
        s, r = chiama(chiesto, nome, {"che": "compila", "righe": voci})
        pronte = [json.JSONDecoder().raw_decode(r, i)[0] for i in [r.find("{")] if i > 0]
        come_si_chiamano = [[str(q[c]) for q in righe] for c in range(len(testa)) if testa[c] != colonna]
        ver(r.startswith("NON SCRITTO") and "Amato" not in r and colonna in r and pronte and pronte[0].get("che") == "compila" and [next(iter(v.values())) for v in pronte[0]["righe"]] in come_si_chiamano and all(colonna in v for v in pronte[0]["righe"])
            and "foglio" not in (s.get("fatto_ai_file") or ()) and dentro(nome) == prima, f"{corto}: {come}", r)
    # e coi valori si scrive, anche se ne manca qualcuno
    prepara(nome, [testa, *righe], "\n".join(f"{n}: {40 + i}" for i, n in enumerate(nomi)))
    s, r = chiama(chiesto, nome, {"che": "compila", "righe": [{chi: n, colonna: str(40 + i) if i < len(nomi) - 1 else "…"} for i, n in enumerate(nomi)]}, True)
    colonne = [x[testa.index(colonna)] for x in dentro(nome)[1:]]
    ver("Riempit" in r and [str(v) for v in colonne[:-1]] == [str(40 + i) for i in range(len(nomi) - 1)] and colonne[-1] is None and "…" not in str(dentro(nome)) and nomi[-1] in r, f"{corto}: coi valori si scrive, e i puntini no", (r, colonne))


# ---- la richiesta vera, tutta: al primo giro l'AI ha gia' davanti la chiamata con tutte le righe; e se manda i nomi e basta torna indietro
CHIESTO = ("Ho fatto il giro delle macchinette del caffè. In giro di dicembre.txt c'è quello che ha venduto ognuna, coi prezzi; in soldi.xlsx ci sono i soldi che ci ho trovato dentro. Stanno tutti e due nei Documenti, cartella Macchinette. "
           "Riempimi la colonna «Dovevano esserci», il resto del foglio non toccarlo, e alla fine dimmi quali macchinette non tornano.")
pulita()
(DOC / "Macchinette").mkdir()
(DOC / "Macchinette" / "soldi.xlsx").write_bytes(libro(("Dicembre", [["Macchinetta", "Trovati", "Dovevano esserci", "Note"], ["Mercato", 113.3, None, None], ["Ospedale", 203, None, "piano terra"], ["Stazione", 138, None, None], ["Totale", "=SUM(B2:B4)", "=SUM(C2:C4)", None]])))
PRIMA = (DOC / "Macchinette" / "soldi.xlsx").read_bytes()
(DOC / "Macchinette" / "giro di dicembre.txt").write_text("GIRO DI DICEMBRE\r\nMercato 103,30\r\nOspedale 213\r\nStazione 138\r\n", encoding="utf-8")
F = "Documenti/Macchinette/soldi.xlsx"
r, volte = jack(CHIESTO, [("pc_foglio", {"file": F, "che": "compila", "righe": [{"Macchinetta": n} for n in ("Mercato", "Ospedale", "Stazione")]})], [("pc_foglio", {"file": F, "che": "compila", "righe": [{"Macchinetta": n, "Dovevano esserci": ""} for n in ("Mercato", "Ospedale", "Stazione")]})],
                [("pc_foglio", {"file": F, "che": "compila", "righe": [{"Macchinetta": "Mercato", "Dovevano esserci": 103.3}, {"Macchinetta": "Ospedale", "Dovevano esserci": 213}, {"Macchinetta": "Stazione", "Dovevano esserci": 138}]})],
                "Ho riempito la colonna. Non tornano il Mercato (103,30 e ne hai trovati 113,30) e l'Ospedale (213 e ne hai trovati 203).")
TUTTE = '"righe": [{"Macchinetta": "Mercato", "Dovevano esserci": "…"}, {"Macchinetta": "Ospedale", "Dovevano esserci": "…"}, {"Macchinetta": "Stazione", "Dovevano esserci": "…"}]'
DOPO = (DOC / "Macchinette" / "soldi.xlsx").read_bytes()
esiti = [str(m["content"]) for m in volte[-1] if m["role"] == "tool"]
ver(sum(e.startswith("NON SCRITTO") and TUTTE in e for e in esiti) == 2, "i nomi senza valori, e i valori vuoti: tutte e due le volte la chiamata giusta", esiti)
r = r["reply"]
s = stato(CHIESTO)
(DOC / "Macchinette" / "soldi.xlsx").write_bytes(PRIMA)
asyncio.run(R._fogli_nominati(s, "pc1", CHIESTO))
davanti = G.pronte(CHIESTO, s["fogli_visti"])
ver(TUTTE in davanti and davanti.count("pc_foglio con") == 1 and "Totale" not in davanti.split("pc_foglio con")[1], "alla prima domanda l'AI ha gia' davanti la chiamata con tutte le righe, senza il Totale", davanti)
ver(TUTTE in G.manca(s, CHIESTO), "e anche se chiude senza averlo riempito", G.manca(s, CHIESTO))
letto = leggi(stato(CHIESTO), azione="leggi", file=[F])
ver(TUTTE in letto, "e quando il foglio lo apre", letto)
s = stato(x := "Riempi la colonna «Dovevano esserci» di soldi.xlsx: il Mercato 103,30. Sta nei Documenti, cartella Macchinette")
asyncio.run(R._fogli_nominati(s, "pc1", x))
ver(all(v for v in s["fogli_visti"].values()), "coi valori detti da lui", s["fogli_visti"])
(DOC / "Macchinette" / "soldi.xlsx").write_bytes(DOPO)
ver("Non tornano il Mercato" in r and "Attenzione" not in r and [x[2] for x in [[c.value for c in q] for q in load_workbook(DOC / "Macchinette" / "soldi.xlsx").active.iter_rows()]][1:4] == [103.3, 213, 138], "e alla fine il foglio e' riempito", r)


# ---- vuole svuotare: si dice come si fa davvero, e si riesce
TEL = [["Socio", "Telefono", "Note"], ["Verdolini Marta", "333 5550101", "al mattino"], ["Bini Luca", "333 5550102", None], ["Orsi Anna", "333 5550103", None]]
for chiesto, voci, quali in (
    ("Svuota la colonna Telefono di soci.xlsx, che sta nei Documenti", [{"Socio": n, "Telefono": ""} for n in ("Verdolini Marta", "Bini Luca", "Orsi Anna")], (1, 2, 3)),
    ("Togli il telefono di Bini da soci.xlsx, nei Documenti: ha cambiato numero", [{"Socio": "Bini Luca", "Telefono": ""}], (2,)),
    ("Cancella i numeri di Marta e Luca nel foglio soci.xlsx dei Documenti", [{"quale": "Verdolini Marta", "Telefono": ""}, {"quale": "Bini Luca", "Telefono": ""}], (1, 2)),
    ("In soci.xlsx (Documenti) lascia vuoto il telefono di Orsi", [{"Socio": "Orsi Anna", "Telefono": None}], (3,)),
    ("Clear Anna's phone in soci.xlsx, it's in Documents", [{"Socio": "Orsi Anna", "Telefono": ""}], (3,)),
):
    prepara("soci.xlsx", TEL)
    s, r = chiama(chiesto, "soci.xlsx", {"che": "compila", "righe": voci})
    c = json.JSONDecoder().raw_decode(r, r.find("{"))[0] if "{" in r else {}
    ver(r.startswith("NON CAMBIATO") and c.get("che") == "scrivi" and c.get("valore") == "", f"svuotare: {chiesto[:50]}", r)
    r = usa(s, "pc_foglio", **c)
    ver(r.startswith("PC1: Cambiat") and all((x[1] is None) == (i in quali) for i, x in enumerate(dentro("soci.xlsx")) if i), "e con quella chiamata si svuotano, e solo quelle", (r, dentro("soci.xlsx")))
# «togli i mignon e compila la colonna Prezzi»: qui i valori mancano, non si svuota niente
prepara("listino.xlsx", [["Dolce", "Prezzo", "Pezzi"], ["Mignon", 1.5, 10], ["Crostata", None, 4], ["Sacher", None, 2]])
s, r = chiama("Togli i mignon da listino.xlsx, che sta nei Documenti, e compila la colonna Prezzo coi prezzi nuovi", "listino.xlsx", {"che": "compila", "righe": [{"Dolce": "Crostata", "Prezzo": ""}, {"Dolce": "Sacher", "Prezzo": ""}]})
ver(r.startswith("NON SCRITTO") and '"valore": ""' not in r and "Crostata" in r, "togliere una riga non e' svuotare una colonna", r)
prepara("soci.xlsx", TEL)
s, r = chiama("Riempi la colonna Telefono di soci.xlsx, nei Documenti", "soci.xlsx", {"che": "compila", "righe": [{"Socio": "Bini Luca", "Telefono": ""}]})
ver(r.startswith("NON SCRITTO") and "e' gia' scritto in tutte le righe" in r and '"valore": ""' not in r, "la colonna e' gia' piena, e non ha chiesto di svuotarla", r)

# ---- righe nuove con le caselle vuote: la chiamata giusta e' «aggiungi»
PRESEPI = [["Nome", "Di che cosa è fatto", "Larghezza (cm)", "Telefono"], ["Verdolini Rosa", "sughero", 80, "333 5550131"], ["Bruni Ugo", "carta", 60, "333 5550132"]]
for chiesto in ("Per il concorso sono arrivate le domande: vanno riportate in presepi.xlsx, nei Documenti: una riga per ognuno, sotto quelli che ci sono già. Se uno c'è già lascialo com'è.", "Aggiungi quelle persone a presepi.xlsx, che sta nei Documenti"):
    prepara("presepi.xlsx", PRESEPI)
    s, r = chiama(chiesto, "presepi.xlsx", {"che": "compila", "righe": [{k: "" for k in PRESEPI[0]}] * 3})
    ver(r.startswith("NON SCRITTO") and '"che": "aggiungi"' in r and all(k in r for k in PRESEPI[0]), "righe nuove, ma vuote", r)

# ---- «non trovo»: i nomi che ci sono; e l'aggiunta automatica di chi manca resta com'era
ORDINE = [["Codice", "Articolo", "Ordinati", "Arrivati"], ["CS-101", "Ciotole", 48, None], ["CS-115", "Barattoli", 60, None], ["CS-131", "Coperchi", 30, None]]
prepara("ordine.xlsx", ORDINE, "CS-101: 30\nCS-102: 45")
s, r = chiama("Riempimi la colonna Arrivati di ordine.xlsx con quello che c'è negli appunti, è tutto nei Documenti", "ordine.xlsx", {"che": "compila", "righe": [{"Codice": "CS-102", "Arrivati": 45}]}, True)
ver("non trovo «CS-102»" in r and "In «Codice» ci sono solo: «CS-101», «CS-115», «CS-131»." in r and "non c'era niente da cambiare" in r, "un codice che non c'e': si dicono quelli che ci sono", r)
s, r = chiama("Riempimi la colonna Arrivati di ordine.xlsx con quello che c'è negli appunti, è tutto nei Documenti", "ordine.xlsx", {"che": "compila", "righe": [{"Codice": "CS-101", "Arrivati": 30}, {"Codice": "CS-102", "Arrivati": 45}]}, True)
ver("NON TROVATE nel foglio" in r and "«CS-131»" in r and dentro("ordine.xlsx")[1][3] == 30, "anche quando le altre le ha scritte", r)
s, r = chiama("Riempimi la colonna Arrivati di ordine.xlsx con quello che c'è negli appunti, è tutto nei Documenti", "ordine.xlsx", {"che": "compila", "righe": [{"Codice": "CS-101", "Arrivati": 30}]}, True)
ver("ci sono solo" not in r, "tutti trovati: niente elenco", r)
s, r = chiama("Aggiungi gli articoli che ho scritto negli appunti a ordine.xlsx, è tutto nei Documenti", "ordine.xlsx", {"che": "compila", "righe": [{"Codice": "CS-102", "Arrivati": 45}]}, True)
ver("ci sono solo" not in r and G.mai_scritte(r), "righe nuove: l'elenco non serve, le aggiunge l'app come prima", r)

# ---- una casella sola, col valore vuoto
prepara("soldi.xlsx", [["Macchinetta", "Trovati", "Dovevano esserci"], ["Mercato", 113.3, None], ["Ospedale", 203, None]])
s, r = chiama(CASI[0][0], "soldi.xlsx", {"che": "scrivi", "quale": "Mercato", "colonna": "Dovevano esserci", "valore": ""})
ver(r.startswith("NON SCRITTO") and "foglio" not in (s.get("fatto_ai_file") or ()), "scrivere niente dove non c'e' niente non e' fatto", r)
s, r = chiama("Svuota la casella del Mercato in «Dovevano esserci», nel foglio soldi.xlsx dei Documenti", "soldi.xlsx", {"che": "scrivi", "quale": "Mercato", "colonna": "Dovevano esserci", "valore": ""})
ver("non c'era niente da cambiare" in r, "voleva svuotarla, ed era gia' vuota: va bene cosi'", r)
s, r = chiama(CASI[0][0], "soldi.xlsx", {"che": "scrivi", "quale": "Mercato", "colonna": "Dovevano esserci", "valore": "…"})
ver(r.startswith("NON SCRITTO") and dentro("soldi.xlsx")[1][2] is None, "i puntini non si scrivono nemmeno in una casella sola", r)
s, r = chiama("In soldi.xlsx, nei Documenti, metti tre puntini dove non si sa quanto doveva esserci", "soldi.xlsx", {"che": "compila", "righe": [{"Macchinetta": "Mercato", "Dovevano esserci": "..."}]})
ver(dentro("soldi.xlsx")[1][2] == "...", "se i puntini li vuole lui, si scrivono", (r, dentro("soldi.xlsx")))
prepara("soci.xlsx", TEL)
s, r = chiama("Aggiungi a soci.xlsx, nei Documenti, Conti Ugo", "soci.xlsx", {"che": "aggiungi", "righe": [{"Socio": "Conti Ugo", "Telefono": "…"}]})
ver(dentro("soci.xlsx")[-1] == ["Conti Ugo", None, None] and "I puntini non sono un valore" in r, "in una riga nuova la casella coi puntini resta vuota", (r, dentro("soci.xlsx")[-1]))

# ---- tutte le righe, senza dire quali: solo se le vuole tutte
PREZZI = [["Dolce", "Prezzo"], ["Mignon", 1.5], ["Crostata", 12], ["Sacher", 20]]
for chiesto, a, dopo in (
    ("Aumenta di 2 euro tutti i prezzi di listino.xlsx, che sta nei Documenti", {"valore": "+2"}, [3.5, 14, 22]), ("Aumenta i prezzi del 10% in listino.xlsx, nei Documenti", {"valore": "+10%"}, [1.65, 13.2, 22]),
    ("Raise all the prices in listino.xlsx by 2 euro, it's in Documents", {"valore": "+2"}, [3.5, 14, 22]), ("Svuota la colonna Prezzo di listino.xlsx, nei Documenti", {"valore": ""}, [None] * 3), ("Cancella tutta la colonna Prezzo in listino.xlsx (Documenti)", {"svuota": True}, [None] * 3),
    ("La crostata in listino.xlsx, nei Documenti, costa 2 euro in più", {"valore": "+2"}, [1.5, 12, 20]), ("In listino.xlsx, nei Documenti, segna che la sacher adesso costa 22 euro", {"valore": "22"}, [1.5, 12, 20]),
    ("Togli il prezzo della crostata da listino.xlsx, nei Documenti", {"valore": ""}, [1.5, 12, 20]),
):
    prepara("listino.xlsx", PREZZI)
    s, r = chiama(chiesto, "listino.xlsx", {"che": "scrivi", "tutte": True, "colonna": "Prezzo", **a})
    ver([x[1] for x in dentro("listino.xlsx")[1:]] == dopo, ("tutte: " if dopo != [1.5, 12, 20] else "non tutte: ") + chiesto[:60], (r, dentro("listino.xlsx")))


# ---- la chiamata pronta con tutte le righe: quando si', e quando resta quella di prima
def pronta(chiesto, *fogli):
    dati = libro(*fogli)
    cc = G.chiamate(chiesto, "Documenti/x.xlsx", foglio.racconta(dati, "x.xlsx"))
    return cc, V.tutte_le_righe(cc, dati, chiesto)


R = "Riempi la colonna Arrivati di x.xlsx"
for perche, chiesto, fogli, quante in (
    ("poche righe e colonna vuota", R, [("A", ORDINE)], 3), ("una riga sola", R, [("A", ORDINE[:2])], 1), ("quaranta righe", R, [("A", [ORDINE[0], *[[f"CS-{i}", f"Articolo {i}", i, None] for i in range(100, 140)]])], 40),
    ("piu' di quaranta", R, [("A", [ORDINE[0], *[[f"CS-{i}", f"Articolo {i}", i, None] for i in range(100, 145)]])], 0), ("gia' riempita a meta': quelle che mancano", R, [("A", [*ORDINE[:3], ["CS-131", "Coperchi", 30, 12]])], 2),
    ("solo le vuote, e lo dice lui", R + ", ma dove c'è già scritto qualcosa non toccare", [("A", [*ORDINE[:3], ["CS-131", "Coperchi", 30, 12]])], 2), ("gia' tutta piena", R, [("A", [ORDINE[0], ["CS-101", "Ciotole", 48, 1], ["CS-115", "Vasi", 4, 2]])], 0),
    ("due volte lo stesso codice: si chiamano con l'articolo", R, [("A", [ORDINE[0], ["CS-101", "Ciotole", 48, None], ["CS-101", "Vasi", 4, None]])], 2), ("due righe uguali in tutto", R, [("A", [ORDINE[0], ["CS-101", "Vasi", 48, None], ["CS-101", "Vasi", 4, None]])], 0),
    ("solo date", R, [("A", [["Data", "Arrivati"], ["01/12/2026", None], ["02/12/2026", None]])], 0), ("nessuna riga ancora", R, [("A", [ORDINE[0]])], 0),
    ("le colonne piene servono per il conto", "Riempi «Da pagare» di x.xlsx: prezzo per colli", [("A", [["Merce", "Prezzo", "Colli", "Da pagare"], ["Mele", 2, 10, None], ["Pere", 3, 4, None]])], 2),
    ("due fogli", "Riempi la colonna Arrivati di x.xlsx, foglio Marzo", [("Febbraio", ORDINE), ("Marzo", ORDINE)], 3), ("nomi con le virgolette", R, [("A", [ORDINE[0], ['Verdolini "Gigi" Marta', "x", 1, None], ["Bini «Lu» Luca", "y", 2, None]])], 2),
):
    prima, dopo = pronta(chiesto, *fogli)
    a = json.JSONDecoder().raw_decode(dopo[0], dopo[0].index("{"))[0] if dopo else {}
    righe = [v for v in a.get("righe") or [] if "…" != next(iter(v.values()))]
    ver(len(righe) == quante and (quante > 0) == (prima != dopo) and all(list(v.values())[1:] == ["…"] * (len(v) - 1) for v in righe), f"la chiamata pronta: {perche}", (prima, dopo))
    if quante:   # e quella chiamata, coi valori messi al posto dei puntini, il foglio la capisce tutta
        for v in a["righe"]:
            v.update({k: "7" for k in list(v)[1:]})
        _dati, detto = foglio.fai(libro(*fogli), "x.xlsx", {k: a[k] for k in ("che", "foglio", "righe", "solo_vuote") if k in a})
        ver(detto["quante"] == quante and not detto["non_trovate"] and not detto["ambigue"], f"e si scrivono tutte: {perche}", detto)
GITA = [["Alunno", "Telefono", "Allergie"], ["Verdolini Marta", None, None], ["Bini Luca", "333 5550101", None], ["Orsi Anna", None, "noci"], ["Conti Ugo", "333 5550102", "nessuna"]]
_prima, dopo = pronta("Riporta in x.xlsx il telefono e le allergie di ogni alunno. Dove c'è già scritto qualcosa non toccare", ("A", GITA))
ver('"righe": [{"Alunno": "Verdolini Marta", "Telefono": "…", "Allergie": "…"}, {"Alunno": "Bini Luca", "Allergie": "…"}, {"Alunno": "Orsi Anna", "Telefono": "…"}], "solo_vuote": true' in dopo[0], "di ognuno solo le caselle ancora vuote", dopo)
ver(V.tutte_le_righe(["pc_foglio con {rotto", "altro"], b"niente", R) == ["pc_foglio con {rotto", "altro"], "una chiamata che non si capisce resta com'e'")

# ---- i conti veri che l'app aveva gia' preparato vengono prima dei puntini
prepara("soldi.xlsx", [["Macchinetta", "Trovati", "Dovevano esserci"], ["Mercato", 113.3, None], ["Ospedale", 203, None]])
s = stato(CASI[0][0])
leggi(s, azione="leggi", file=["Documenti/soldi.xlsx"])
s["da_fare_lei"] = [("pc_foglio", {"file": ["Documenti/soldi.xlsx"], "che": "compila", "righe": [{"Macchinetta": "Mercato", "Dovevano esserci": 103.3}, {"Macchinetta": "Ospedale", "Dovevano esserci": 213}]}), ("pc_foglio", {"file": ["Documenti/altro.xlsx"], "che": "compila", "righe": [{"a": "b", "c": 1}]})]
r = usa(s, "pc_foglio", file="Documenti/soldi.xlsx", che="compila", righe=[{"Macchinetta": "Mercato"}, {"Macchinetta": "Ospedale"}])
ver(r.startswith("NON SCRITTO") and "103.3" in r and "altro.xlsx" not in r, "se i valori c'erano gia', si danno quelli", r)

# ---- «73.00» in una colonna ancora vuota e' un numero, non il 73 di un mese che non c'e'. Col programma di adesso, e con quello gia' installato
di_adesso = foglio._Penna._da_solo


def di_prima(self, v, col, s):
    if isinstance(v, str) and any(x.isdigit() for x in v):
        foglio._momento(v.strip())
    return di_adesso(self, v, col, s)


CASSA = [["Macchinetta", "Trovati", "Dovevano esserci"], ["Cartiera", 112.2, None], ["Mercato", 113.3, None], ["Municipio", 73, None]]
for programma, come in (("di adesso", di_adesso), ("gia' installato", di_prima)):
    foglio._Penna._da_solo = come
    for valori, giusti in ((("112.20", "18.50", "73.00"), [112.2, 18.5, 73]), (("12.10", "8.05", "3.12"), [12.1, 8.05, 3.12]), (("112,20", "18,50", "73,00"), [112.2, 18.5, 73]), ((112.2, 18.5, 73.0), [112.2, 18.5, 73]), (("112.20 €", " 18.50", "0.70"), [112.2, 18.5, 0.7])):
        prepara("soldi.xlsx", CASSA)
        _s, r = chiama(CASI[0][0], "soldi.xlsx", {"che": "compila", "righe": [{"Macchinetta": n[0], "Dovevano esserci": v} for n, v in zip(CASSA[1:], valori)]})
        ver([x[2] for x in dentro("soldi.xlsx")[1:]] == giusti and "non esiste" not in r, f"col programma {programma}, {valori}", (r[:300], dentro("soldi.xlsx")))
    prepara("soldi.xlsx", CASSA)
    _s, r = chiama("Aggiungi in soldi.xlsx, nei Documenti, la Stazione: trovati 90, dovevano esserci 73.50", "soldi.xlsx", {"che": "aggiungi", "righe": [{"Macchinetta": "Stazione", "Trovati": "90", "Dovevano esserci": "73.50"}]})
    ver(dentro("soldi.xlsx")[-1] == ["Stazione", 90, 73.5], f"col programma {programma}, una riga nuova", (r[:300], dentro("soldi.xlsx")))
    prepara("soldi.xlsx", CASSA)
    _s, r = chiama("In soldi.xlsx, nei Documenti, alla Cartiera dovevano esserci 18.50", "soldi.xlsx", {"che": "scrivi", "quale": "Cartiera", "colonna": "Dovevano esserci", "valore": "18.50"})
    ver(dentro("soldi.xlsx")[1][2] == 18.5, f"col programma {programma}, una casella", (r[:300], dentro("soldi.xlsx")))
    prepara("gita.xlsx", [["Alunno", "Quando"], ["Verdolini Marta", datetime.date(2026, 5, 12)], ["Bini Luca", datetime.date(2026, 5, 13)], ["Orsi Anna", None]])   # dove ci vanno le date, un numero resta fuori come prima
    _s, r = chiama("Riempi la colonna Quando di gita.xlsx, nei Documenti", "gita.xlsx", {"che": "compila", "righe": [{"Alunno": "Orsi Anna", "Quando": "73.00"}]})
    ver(dentro("gita.xlsx")[3][1] is None and r.startswith(("Errore", "NON ")), f"col programma {programma}, fra le date non entra", (r[:300], dentro("gita.xlsx")))
    prepara("pezzi.xlsx", [["Pezzo", "Versione"], ["Pompa", "10.40b"], ["Valvola", "10.41"], ["Filtro", None]])   # fra i testi resta com'e' scritto
    _s, r = chiama("Riempi la colonna Versione di pezzi.xlsx, nei Documenti", "pezzi.xlsx", {"che": "compila", "righe": [{"Pezzo": "Filtro", "Versione": "10.50"}]})
    ver(dentro("pezzi.xlsx")[3][1] == "10.50", f"col programma {programma}, una versione resta scritta col punto", (r[:300], dentro("pezzi.xlsx")))
    PEZZI = [["Versione", "Pezzo", "Prezzo"], ["10.40", "Pompa", None], ["10.41", "Valvola", None], ["10.42", "Filtro", None]]   # nella stessa riga la versione resta com'e', il prezzo e' un numero
    for che, a, giusti in (("tre righe", {"che": "compila", "righe": [{"Versione": v, "Prezzo": p} for v, p in (("10.40", "0.70"), ("10.41", "12.10"), ("10.42", "73.00"))]}, [["10.40", "Pompa", 0.7], ["10.41", "Valvola", 12.1], ["10.42", "Filtro", 73]]),
                           ("una nuova", {"che": "aggiungi", "righe": [{"Versione": "10.50", "Pezzo": "Tubo", "Prezzo": "0.90"}]}, [*PEZZI[1:], ["10.50", "Tubo", 0.9]]), ("una nuova senza i nomi", {"che": "aggiungi", "righe": [["10.50", "Tubo", "0.90"]]}, [*PEZZI[1:], ["10.50", "Tubo", 0.9]]),
                           ("una colonna nuova", {"che": "colonna", "nome_colonna": "Costo", "valori": ["0.70", "12.10", "73.00"]}, [[*r, c] for r, c in zip(PEZZI[1:], (0.7, 12.1, 73))])):
        prepara("pezzi.xlsx", PEZZI)
        _s, r = chiama("Metti i prezzi in pezzi.xlsx, nei Documenti, aggiungi il Tubo 10.50 e una colonna Costo", "pezzi.xlsx", a)
        ver(dentro("pezzi.xlsx")[1:] == giusti, f"col programma {programma}, {che}: la versione col punto e il prezzo numero", (r[:300], dentro("pezzi.xlsx")))
foglio._Penna._da_solo = di_adesso
for v, giusto in (("40-42", "40-42"), ("50/50", "50/50"), ("12/05/1988", datetime.datetime(1988, 5, 12)), ("2026-12-26", datetime.datetime(2026, 12, 26)), ("73.4", 73.4), ("25 dicembre 2026", datetime.datetime(2026, 12, 25))):
    prepara("soldi.xlsx", CASSA)
    _s, r = chiama(CASI[0][0], "soldi.xlsx", {"che": "compila", "righe": [{"Macchinetta": "Mercato", "Dovevano esserci": v}]})
    ver(dentro("soldi.xlsx")[2][2] == giusto, f"in una colonna vuota, {v!r}", (r[:300], dentro("soldi.xlsx")))
prepara("soldi.xlsx", CASSA)
_s, r = chiama(CASI[0][0], "soldi.xlsx", {"che": "compila", "righe": [{"Macchinetta": "Mercato", "Dovevano esserci": "31/02/2026"}]})
ver("31/02/2026» e' una data che non esiste" in r and dentro("soldi.xlsx")[2][2] is None, "il 31 febbraio continua a non esistere", r)
domande = []


async def nessun_pc(x):
    domande.append(x)
    return {"ok": True}
for a in ({"che": "compila", "righe": [{"A": "x", "B": "112.20"}]}, {"che": "compila", "righe": [{"A": "x", "B": "12.10"}]}, {"che": "aggiungi", "righe": [["x", 73.0]]}, {"che": "scrivi", "quale": "x", "colonna": "B", "valore": "73,00"}, {"che": "aggiungi", "righe": None}, {"che": "scrivi"}):
    ver(asyncio.run(V._non_sono_date(a, nessun_pc)) is a and not domande, f"senza «73.00» non si chiede niente in piu': {a}", domande)
a = {"che": "aggiungi", "righe": [["x", "73.00"]]}
ver(asyncio.run(V._non_sono_date(a, nessun_pc)) is a and [x["prova"] for x in domande] == [True], "e se il PC la capisce resta com'era: la prova non scrive", domande)

# ---- quello che non si tocca
for a in ({"che": "guarda"}, {"che": "ordina", "colonna": "Trovati"}, {"che": "colonna", "nome_colonna": "Esito", "valori": "…"}, {"che": "togli", "quale": "…"}):
    ver(V._senza_puntini(a, "x")[0] is a or a["che"] != "guarda", f"{a['che']} passa com'e'")
for v, si in ((0, False), (False, False), ("0", False), (" ", True), ("", True), (None, True), (0.0, False)):
    ver(V._senza_valori([{"Macchinetta": "Mercato", "Dovevano esserci": v}]) is si, f"valore {v!r}: {'manca' if si else 'c’è'}")
for strano in (None, "Mercato, Ospedale", 5, [1, 2], [[]], [{}], {}, [None], {"a": "b"}, [["Mercato", 113]]):
    ver(V._senza_valori(strano) is True, f"righe scritte cosi' non si possono scrivere: {strano!r}")
ver(V._senza_valori({"Macchinetta": "Mercato", "Dovevano esserci": 3}) is False, "una riga sola, senza la lista")

# ---- veloce, anche con un foglio grande e coi testi storti
grande = libro(("A", [["Codice", "Nome", "Arrivati"], *[[f"CS-{i}", f"Verdolini {i}", None] for i in range(3_000)]]))
t0 = time.process_time()
r = V._spiega({}, {"file": ["x.xlsx"], "righe": [{"Codice": f"CS-{i}"} for i in range(3_000)]}, grande, "x.xlsx", R)
ver(r.startswith("NON SCRITTO") and "3000" in r and len(r) < 2_000 and time.process_time() - t0 < 6, "tremila righe: le prime tre, e il messaggio resta corto", (time.process_time() - t0, r[:600]))
ver(not V._SVUOTA.search("un cartello da attaccare al cancello") and V._SVUOTA.search("cancella i telefoni") and not V._SVUOTA.search("non cancellare le note"), "il cancello non e' un verbo")
for storto in ("svuota " * 2_000, "la colonna " * 1_500, "… " * 3_000, "tutta la " * 2_000, "<" * 9_000, "lascia a b c " * 1_500, "«" * 6_000):
    t0 = time.process_time()
    V._vuole_svuotare(storto, ["Arrivati"]), V._senza_puntini({"righe": [{"a": storto}], "valore": storto}, storto), V._TUTTA.search(storto[:6000]), V.a_vuoto({"che": "scrivi", "valore": ""}, {"gia": True}, storto)
    ver(time.process_time() - t0 < 1.5, f"veloce: {storto[:14]!r}", time.process_time() - t0)

# «quale»: "11" con «=(B11-B9)/C11» e' la riga 11, non quella dove c'e' scritto 11 (AI vera, 2/1/2027)
import asyncio
for quale, valore, atteso in (("11", "=(B11-B9)/C11", "riga 11"), (11, "=(B11-B9)/C11", "riga 11"), ("2026", "=B3*2", "2026"), ("5", "=(B5-B3)/C5", "riga 5"), ("Ugo", "=B5", "Ugo"), ("11", "11", "11"), ("11", "", "11"), (["3", "Ugo"], "=C3+1", ["riga 3", "Ugo"]),
                              ("120", "=LOG10(B7)*120", "120"), ("7", "=SOMMA($B$2:$B$7)", "riga 7"), ("3", '=SE(A2="B3";1;0)', "3"), (True, "=B1", True), (None, "=B1", None), ("riga 4", "=B4", "riga 4")):
    ver(V._numero_di_riga({"che": "scrivi", "quale": quale, "valore": valore})["quale"] == atteso, f"quale {quale!r} con {valore!r}", V._numero_di_riga({"quale": quale, "valore": valore}))
async def _niente(*a, **k): return {}
for valore, male in (("=", True), (" = ", True), ("=B2", False), ("16", False)):
    no = asyncio.run(V.guarda({}, {"file": "a.xlsx", "che": "scrivi", "colonna": "X", "quale": "Ugo", "valore": valore}, "scrivi i consumi", _niente))[2]
    ver(no.startswith("NON SCRITTO: «=»") is male, f"valore {valore!r}", no)
ver(V._senza_uguali({"righe": [{"Chi": "Ugo", "X": "="}, ["a", " = ", "=B2"], "x"]})["righe"] == [{"Chi": "Ugo", "X": ""}, ["a", "", "=B2"], "x"], "nelle righe un «=» da solo e' una casella vuota")
for quale, tutte, resta in (("tutte", True, False), ("Tutte le righe", True, False), ("tutte", False, True), ("Ugo", True, True), ("tutte le sere", True, True)):
    a_ = asyncio.run(V.guarda({}, {"file": "a.xlsx", "che": "scrivi", "colonna": "X", "quale": quale, "tutte": tutte, "valore": "0"}, "metti zero a tutti", _niente))[0]
    ver(("quale" in a_) is resta, f"quale {quale!r}, tutte {tutte}", a_)
fine()
